"""Fixed lexical and rank-fusion controls for the completed dense experiment."""

import gc
import hashlib
import json
import time
from pathlib import Path

import bm25s
import numpy as np
from transformers import AutoTokenizer

from .data import MODEL, MODEL_REVISION, document, prepare, sha256, write_json
from .metrics import choose_threshold, confidence_metrics, operating_point, retrieval_metrics, topk
from .study import fit_confidence


def fuse(first, second, constant=60, depth=100):
    scores = {}
    for ranking in [first[:depth], second[:depth]]:
        for rank, candidate in enumerate(ranking, 1):
            scores[candidate] = scores.get(candidate, 0.0) + 1 / (constant + rank)
    ordered = sorted(scores, key=lambda candidate: (-scores[candidate], candidate))
    return ordered, [scores[candidate] for candidate in ordered]


def record(row, ids, scores):
    return {
        **row,
        "ranked_ids": list(map(int, ids)),
        "scores": list(map(float, scores)),
        "score": float(scores[0]),
        "margin": float(scores[0] - scores[1]),
        **retrieval_metrics(ids, row["answer_ids"]),
    }


def read_rows(path):
    return [json.loads(line) for line in path.read_text().splitlines()]


def save_rows(path, rows):
    with path.open("w") as out:
        for row in rows:
            out.write(json.dumps(row, allow_nan=False) + "\n")


def dense100(root, baseline, ids, out):
    path = out / "dense100.jsonl"
    if path.exists():
        return read_rows(path)
    docs = np.load(root / "cache/full/documents.npy", mmap_mode="r")
    queries = np.load(root / "cache/full/queries.npy", mmap_mode="r")
    keys = json.loads((root / "cache/full/query-keys.json").read_text())
    assert keys == [[r["query_set"], r["query_id"]] for r in baseline]
    rows = []
    for start in range(0, len(baseline), 32):
        scores = queries[start : start + 32] @ docs.T
        for offset, values in enumerate(scores):
            row = baseline[start + offset]
            indices = topk(values, ids, 100)
            ranked = ids[indices].tolist()
            assert ranked[:20] == row["ranked_ids"]
            rows.append(record(row, ranked, values[indices]))
    save_rows(path, rows)
    return rows


def lexical(texts, queries, ids, out, name):
    path = out / f"{name}.jsonl"
    if path.exists():
        return read_rows(path)
    started = time.monotonic()
    tokens = bm25s.tokenize(texts, lower=True, stopwords="english", stemmer=None)
    model = bm25s.BM25(k1=1.5, b=0.75, method="lucene")
    model.index(tokens)
    del tokens
    gc.collect()
    rows = []
    for i, row in enumerate(queries):
        terms = bm25s.tokenize(
            row["query"],
            lower=True,
            stopwords="english",
            stemmer=None,
            return_ids=False,
            show_progress=False,
        )[0]
        score = model.get_scores(terms) if terms else np.zeros(len(ids), dtype="float32")
        indices = topk(score, ids, 100)
        rows.append(record(row, ids[indices], score[indices]))
        if (i + 1) % 1000 == 0:
            print(f"{name}: {i + 1}/{len(queries)}", flush=True)
    save_rows(path, rows)
    write_json(
        out / f"{name}-runtime.json",
        {
            "seconds": time.monotonic() - started,
            "candidate_count": len(ids),
            "bm25s": bm25s.__version__,
        },
    )
    return rows


def evaluate(rows):
    y, confidence, models = fit_confidence(rows)
    mask = {
        split: np.array([r["split"] == split for r in rows]) for split in ["val", "test", "human"]
    }
    result = {"retrieval": {}, "confidence": {}, "models": models, "thresholds": {}}
    for split, m in mask.items():
        result["retrieval"][split] = {
            metric: float(np.mean([r[metric] for r in rows if r["split"] == split]))
            for metric in ["hit1", "hit5", "recall20", "mrr20"]
        }
    for method, values in confidence.items():
        name = "raw_score" if method == "raw_cosine" else method
        thresholds = {
            str(t): choose_threshold(y[mask["val"]], values[mask["val"]], t) for t in [0.2, 0.5]
        }
        result["thresholds"][name] = thresholds
        result["confidence"][name] = {}
        for split, m in mask.items():
            result["confidence"][name][split] = {
                **confidence_metrics(y[m], values[m], method != "raw_cosine"),
                "mean_confidence": float(values[m].mean()),
                "operating_points": {
                    t: operating_point(y[m], values[m], threshold)
                    for t, threshold in thresholds.items()
                },
            }
    return result, confidence


def compare(methods):
    result = {}
    samples = []
    comparisons = [("bm25_full", "bm25_span"), ("rrf", "dense"), ("rrf", "bm25_span")]
    for split in ["test", "human"]:
        arrays = {
            name: {
                metric: np.array([r[metric] for r in rows if r["split"] == split])
                for metric in ["hit1", "recall20"]
            }
            for name, rows in methods.items()
        }
        count = len(arrays["dense"]["hit1"])
        draws = np.random.default_rng(91).integers(0, count, size=(2000, count))
        result[split] = {}
        for first, second in comparisons:
            pair = first + "-minus-" + second
            result[split][pair] = {}
            for metric in ["hit1", "recall20"]:
                delta = arrays[first][metric] - arrays[second][metric]
                values = delta[draws].mean(axis=1)
                result[split][pair][metric] = {
                    "difference": float(delta.mean()),
                    "ci95": np.quantile(values, [0.025, 0.975]).tolist(),
                    "wins": int((delta > 0).sum()),
                    "losses": int((delta < 0).sum()),
                    "ties": int((delta == 0).sum()),
                }
                samples.extend(
                    {
                        "split": split,
                        "comparison": pair,
                        "metric": metric,
                        "replicate": i,
                        "difference": float(value),
                    }
                    for i, value in enumerate(values)
                )
    return result, samples


def visible_spans(texts, tokenizer):
    spans = []
    for start in range(0, len(texts), 512):
        batch = texts[start : start + 512]
        encoded = tokenizer(batch, truncation=True, max_length=512, return_offsets_mapping=True)
        for text, offsets in zip(batch, encoded["offset_mapping"]):
            end = max(stop for _, stop in offsets)
            spans.append(text[:end])
    return spans


def main():
    from threadpoolctl import threadpool_limits

    threadpool_limits(limits=8)
    root = Path.cwd()
    out = root / "results/retrieval-extension"
    out.mkdir(exist_ok=True)
    baseline = read_rows(root / "results/rankings.jsonl")
    signature = hashlib.sha256()
    for path in [
        root / "RETRIEVAL_PROTOCOL.md",
        root / "results/rankings.jsonl",
        root / "cache/full/manifest.json",
        Path(__file__),
    ]:
        signature.update(path.read_bytes())
    stamp = out / "inputs.sha256"
    fingerprint = signature.hexdigest()
    if stamp.exists() and stamp.read_text() != fingerprint:
        raise ValueError(
            "Extension inputs changed; archive results/retrieval-extension before rerunning"
        )
    stamp.write_text(fingerprint)
    nodes, _ = prepare(root)
    ids = np.array(sorted(nodes), dtype="int64")
    dense = dense100(root, baseline, ids, out)
    texts = [document(nodes[int(node)]) for node in ids]
    full = lexical(texts, baseline, ids, out, "bm25_full")
    tokenizer = AutoTokenizer.from_pretrained(MODEL, revision=MODEL_REVISION, local_files_only=True)
    spans = visible_spans(texts, tokenizer)
    del texts
    span = lexical(spans, baseline, ids, out, "bm25_span")
    rrf = []
    for original, a, b in zip(baseline, dense, span):
        ranked, scores = fuse(a["ranked_ids"], b["ranked_ids"])
        rrf.append(record(original, ranked[:100], scores[:100]))
    save_rows(out / "rrf.jsonl", rrf)
    methods = {"dense": baseline, "bm25_full": full, "bm25_span": span, "rrf": rrf}
    summary = {
        "status": "Exploratory controls; exact-prefix correction documented in protocol.",
        "methods": {},
        "counts": {
            s: sum(r["split"] == s for r in baseline) for s in ["train", "val", "test", "human"]
        },
    }
    for name, rows in methods.items():
        summary["methods"][name], confidence = evaluate(rows)
        confidence_rows = [
            {
                "query_set": r["query_set"],
                "query_id": r["query_id"],
                "split": r["split"],
                "correct": r["hit1"],
                "confidence": {
                    ("raw_score" if m == "raw_cosine" else m): float(p[i])
                    for m, p in confidence.items()
                },
            }
            for i, r in enumerate(rows)
        ]
        save_rows(out / f"{name}-confidence.jsonl", confidence_rows)
    summary["paired_comparisons"], samples = compare(methods)
    write_json(out / "summary.json", summary)
    save_rows(out / "bootstrap.jsonl", samples)
    write_json(
        out / "manifest.json",
        {
            "protocol_sha256": sha256(root / "RETRIEVAL_PROTOCOL.md"),
            "files": {p.name: sha256(p) for p in out.glob("*.jsonl")},
        },
    )
    print(json.dumps({n: s["retrieval"] for n, s in summary["methods"].items()}, indent=2))


if __name__ == "__main__":
    main()
