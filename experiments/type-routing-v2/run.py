"""Run the registered transfer check without writing original study artifacts."""

import argparse
import ast
import csv
import gc
import hashlib
import json
import pickle
import subprocess
import time
from collections import Counter
from pathlib import Path

import numpy as np

from scripts.type_routing import infer_type, route
from stark_confidence.data import clean_dict, document, sha256, write_json
from stark_confidence.metrics import retrieval_metrics, topk
from stark_confidence.retrieval_extension import fuse

EXP = Path(__file__).resolve().parent
ROOT = EXP.parents[1]
RUN = EXP / "runs/02"
QA = ROOT / "data/source/qa/prime"
INPUTS = [
    EXP / "PROTOCOL.md",
    ROOT / "scripts/type_routing.py",
    ROOT / "results/query-selection.json",
    ROOT / "results/rankings.jsonl",
    ROOT / "cache/full/documents.npy",
    ROOT / "cache/full/candidate_ids.npy",
    ROOT / "data/prime/processed/node_info.pkl",
    QA / "stark_qa/stark_qa.csv",
    QA / "split/train.index",
]
METHODS = ["dense", "bm25_full", "rrf_full", "typed_bm25", "typed_rrf"]


def head():
    return subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()


def hashes(paths):
    return {str(p.relative_to(ROOT)): sha256(p) for p in paths}


def check_originals():
    seal = json.loads((EXP / "baseline-seal.json").read_text())
    changed = [p for p, digest in seal["files"].items() if sha256(ROOT / p) != digest]
    if changed:
        raise ValueError(f"Original research changed: {changed}")


def register():
    if (EXP / "cohort.json").exists():
        raise ValueError("Cohort is already registered")
    check_originals()
    prior = json.loads((ROOT / "results/query-selection.json").read_text())
    keys = {(r["query_set"], r["query_id"]) for r in prior}
    keys.update(
        (r["query_set"], r["query_id"])
        for r in map(json.loads, (ROOT / "results/rankings.jsonl").read_text().splitlines())
    )

    def normalize(text):
        return " ".join(text.casefold().split())

    known_text = {normalize(r["query"]) for r in prior}
    train = set(map(int, (QA / "split/train.index").read_text().split()))
    eligible = []
    with (QA / "stark_qa/stark_qa.csv").open() as stream:
        for row in csv.DictReader(stream):
            qid = int(row["id"])
            if qid not in train or ("synthetic", qid) in keys:
                continue
            if normalize(row["query"]) in known_text:
                continue
            eligible.append(
                {
                    "id": qid,
                    "query": row["query"],
                    "gold_ids": sorted(set(ast.literal_eval(row["answer_ids"]))),
                }
            )
    eligible.sort(
        key=lambda r: (
            hashlib.sha256(f"stark-routing-v2:20261130:synthetic:{r['id']}".encode()).hexdigest(),
            r["id"],
        )
    )
    if len(eligible) < 512:
        raise ValueError(f"Only {len(eligible)} eligible questions; feasibility stop")
    cohort = sorted(eligible[:512], key=lambda row: row["id"])
    write_json(
        EXP / "cohort.json",
        {
            "status_at_registration": "UNRUN",
            "registration_commit": head(),
            "eligible_count": len(eligible),
            "count": len(cohort),
            "source_hashes": hashes(INPUTS),
            "queries": cohort,
        },
    )
    print(json.dumps({"eligible": len(eligible), "selected": len(cohort), "status": "UNRUN"}))


def candidates(ids, scores, nodes):
    return [
        {
            "id": int(node),
            "name": nodes[int(node)]["name"],
            "type": nodes[int(node)]["type"],
            "score": float(score),
        }
        for node, score in zip(ids, scores)
    ]


def summarize(rows):
    draws = np.random.default_rng(20261130).integers(0, len(rows), size=(5000, len(rows)))
    values = {
        method: {
            metric: np.array(
                [
                    retrieval_metrics([c["id"] for c in r["methods"][method]], r["gold_ids"])[
                        metric
                    ]
                    for r in rows
                ]
            )
            for metric in ["hit1", "hit5", "recall20", "mrr20"]
        }
        for method in METHODS
    }
    comparisons = {}
    for first, second in [
        ("typed_rrf", "rrf_full"),
        ("typed_rrf", "bm25_full"),
        ("typed_rrf", "typed_bm25"),
        ("typed_bm25", "bm25_full"),
    ]:
        comparisons[f"{first}-minus-{second}"] = {}
        for metric in values[first]:
            delta = values[first][metric] - values[second][metric]
            comparisons[f"{first}-minus-{second}"][metric] = {
                "difference": float(delta.mean()),
                "ci95": np.quantile(delta[draws].mean(axis=1), [0.025, 0.975]).tolist(),
                "wins": int((delta > 0).sum()),
                "losses": int((delta < 0).sum()),
                "ties": int((delta == 0).sum()),
            }
    return {
        "queries": len(rows),
        "methods": {
            method: {metric: float(v.mean()) for metric, v in metrics.items()}
            for method, metrics in values.items()
        },
        "comparisons": comparisons,
        "inferred": sum(r["target"] is not None for r in rows),
        "targets": dict(Counter(r["target"] or "abstain" for r in rows)),
        "abstention_reasons": dict(Counter(r["reason"] for r in rows if r["target"] is None)),
        "primary_gain_established": comparisons["typed_rrf-minus-rrf_full"]["hit1"]["ci95"][0] > 0,
    }


def run():
    import bm25s
    from threadpoolctl import threadpool_limits

    from stark_confidence.encode import INSTRUCTION, Encoder

    threadpool_limits(limits=4)
    check_originals()
    cohort = json.loads((EXP / "cohort.json").read_text())
    if hashes(INPUTS) != cohort["source_hashes"]:
        raise ValueError("Registered inputs changed")
    if (RUN / "results/summary.json").exists():
        raise ValueError("Completed primary run exists; do not overwrite")
    signature = hashes([*INPUTS, EXP / "cohort.json", Path(__file__)])
    seal_path = RUN / "run-seal.json"
    if seal_path.exists():
        seal = json.loads(seal_path.read_text())
        if seal["hashes"] != signature:
            raise ValueError("Implementation changed since first run; amendment required")
    else:
        seal = {
            "implementation_commit": head(),
            "registration_commit": cohort["registration_commit"],
            "hashes": signature,
        }
        write_json(seal_path, seal)
    started = time.monotonic()
    with (ROOT / "data/prime/processed/node_info.pkl").open("rb") as stream:
        nodes = clean_dict(pickle.load(stream))
    ids = np.load(ROOT / "cache/full/candidate_ids.npy")
    assert len(ids) == 129375 and ids.tolist() == sorted(nodes)
    docs = np.load(ROOT / "cache/full/documents.npy", mmap_mode="r")
    assert docs.shape == (len(ids), 384) and np.isfinite(docs).all()
    assert np.allclose(np.linalg.norm(docs, axis=1), 1, atol=2e-5)
    encoder = Encoder(RUN)
    encoder.checked_device()
    vectors = encoder.encode(
        [INSTRUCTION + r["query"] for r in cohort["queries"]], EXP / "cache/queries.npy"
    )
    timing = {"encoding_and_setup_seconds": time.monotonic() - started}
    print("New query encoding complete; indexing full corpus", flush=True)
    before = time.monotonic()
    tokens = bm25s.tokenize(
        [document(nodes[int(node)]) for node in ids], lower=True, stopwords="english", stemmer=None
    )
    lexical = bm25s.BM25(k1=1.5, b=0.75, method="lucene")
    lexical.index(tokens)
    del tokens, encoder
    gc.collect()
    timing["indexing_seconds"] = time.monotonic() - before
    raw = []
    before = time.monotonic()
    routing_seconds = 0.0
    for n, row in enumerate(cohort["queries"]):
        dense_scores = vectors[n] @ docs.T
        dense_ix = topk(dense_scores, ids, 100)
        terms = bm25s.tokenize(
            row["query"],
            lower=True,
            stopwords="english",
            stemmer=None,
            return_ids=False,
            show_progress=False,
        )[0]
        lexical_scores = lexical.get_scores(terms) if terms else np.zeros(len(ids), dtype="float32")
        lexical_ix = topk(lexical_scores, ids, 100)
        dense = candidates(ids[dense_ix], dense_scores[dense_ix], nodes)
        bm25 = candidates(ids[lexical_ix], lexical_scores[lexical_ix], nodes)
        fused_ids, fused_scores = fuse([c["id"] for c in dense], [c["id"] for c in bm25])
        fusion = candidates(fused_ids[:20], fused_scores[:20], nodes)
        route_start = time.monotonic()
        target, reason = infer_type(row["query"])
        typed_bm25, typed_rrf = route(bm25[:20], target), route(fusion, target)
        routing_seconds += time.monotonic() - route_start
        raw.append(
            {
                **row,
                "target": target,
                "reason": reason,
                "component_top100": {"dense": dense, "bm25_full": bm25},
                "methods": dict(
                    zip(METHODS, [dense[:20], bm25[:20], fusion, typed_bm25, typed_rrf])
                ),
            }
        )
        if (n + 1) % 64 == 0:
            print(f"Retrieved {n + 1}/512", flush=True)
    timing["retrieval_including_routing_seconds"] = time.monotonic() - before
    timing["routing_seconds"] = routing_seconds
    write_json(RUN / "results/raw.json", raw)
    summary = summarize(raw)
    summary.update(
        status="EVALUATED; independent validation pending",
        cohort_sha256=sha256(EXP / "cohort.json"),
        run_seal=seal,
        timing=timing,
        bm25s_version=bm25s.__version__,
    )
    write_json(RUN / "results/summary.json", summary)
    check_originals()
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("phase", choices=["register", "run"])
    args = parser.parse_args()
    register() if args.phase == "register" else run()
