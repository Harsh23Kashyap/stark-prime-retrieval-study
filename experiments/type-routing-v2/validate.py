"""Independently check the saved pilot against its registered inputs."""

import ast
import csv
import hashlib
import json
import math
import re
import subprocess
from collections import Counter, defaultdict
from copy import deepcopy
from pathlib import Path

import numpy as np

EXP = Path(__file__).resolve().parent
ROOT = EXP.parents[1]
RUN = EXP / "runs/02"


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def measure(candidates, gold):
    positions = [n for n, item in enumerate(candidates[:20], 1) if item["id"] in gold]
    return {
        "hit1": float(1 in positions),
        "hit5": float(any(p <= 5 for p in positions)),
        "recall20": len(positions) / len(gold),
        "mrr20": 1 / min(positions) if positions else 0.0,
    }


def check_case(row, patterns, candidate_ids):
    found = [
        (kind, m.group())
        for kind, regex in patterns
        for m in re.finditer(regex, row["query"].lower())
    ]
    types = {kind for kind, _ in found}
    target, reason = (
        found[0]
        if len(types) == 1
        else (
            None,
            "conflicting explicit types" if types else "no explicit supported question phrase",
        )
    )
    assert (target, reason) == (row["target"], row["reason"])
    for method, entries in row["methods"].items():
        assert len(entries) == 20 and len({e["id"] for e in entries}) == 20, method
        assert all(e["id"] in candidate_ids and math.isfinite(e["score"]) for e in entries)
    for method, entries in row["component_top100"].items():
        assert len(entries) == 100 and len({e["id"] for e in entries}) == 100
        assert entries == sorted(entries, key=lambda c: (-c["score"], c["id"]))
        assert row["methods"][method] == entries[:20]
    weights = defaultdict(float)
    for entries in row["component_top100"].values():
        for rank, item in enumerate(entries, 1):
            weights[item["id"]] += 1 / (60 + rank)
    fused = sorted(weights, key=lambda key: (-weights[key], key))[:20]
    assert [c["id"] for c in row["methods"]["rrf_full"]] == fused
    assert all(
        math.isclose(c["score"], weights[c["id"]], abs_tol=1e-15)
        for c in row["methods"]["rrf_full"]
    )
    for base, typed in [("bm25_full", "typed_bm25"), ("rrf_full", "typed_rrf")]:
        before = row["methods"][base]
        after = (
            (
                [c for c in before if c["type"] == target]
                + [c for c in before if c["type"] != target]
            )
            if target
            else before
        )
        assert row["methods"][typed] == after
        assert (
            measure(after, row["gold_ids"])["recall20"]
            == measure(before, row["gold_ids"])["recall20"]
        )


def main():
    cohort = json.loads((EXP / "cohort.json").read_text())
    rows = json.loads((RUN / "results/raw.json").read_text())
    summary = json.loads((RUN / "results/summary.json").read_text())
    seal = json.loads((RUN / "run-seal.json").read_text())
    original = json.loads((EXP / "baseline-seal.json").read_text())
    for path, expected in {
        **original["files"],
        **cohort["source_hashes"],
        **seal["hashes"],
    }.items():
        assert digest(ROOT / path) == expected, path
    for path, expected in original["files"].items():
        assert digest(ROOT / path) == expected, path
    registered = subprocess.check_output(
        [
            "git",
            "show",
            f"{cohort['registration_commit']}:experiments/type-routing-v2/PROTOCOL.md",
        ],
        cwd=ROOT,
    )
    assert registered == (EXP / "PROTOCOL.md").read_bytes()
    prior = json.loads((ROOT / "results/query-selection.json").read_text())
    previous_ids = {r["query_id"] for r in prior if r["query_set"] == "synthetic"}
    previous_ids.update(
        r["query_id"]
        for r in map(json.loads, (ROOT / "results/rankings.jsonl").read_text().splitlines())
        if r["query_set"] == "synthetic"
    )
    normalized = {" ".join(r["query"].casefold().split()) for r in prior}
    train = set(map(int, (ROOT / "data/source/qa/prime/split/train.index").read_text().split()))
    with (ROOT / "data/source/qa/prime/stark_qa/stark_qa.csv").open() as stream:
        original_queries = {int(r["id"]): r for r in csv.DictReader(stream)}
    eligible = [
        qid
        for qid in train - previous_ids
        if " ".join(original_queries[qid]["query"].casefold().split()) not in normalized
    ]
    chosen = sorted(
        sorted(
            eligible,
            key=lambda qid: (
                hashlib.sha256(f"stark-routing-v2:20261130:synthetic:{qid}".encode()).hexdigest(),
                qid,
            ),
        )[:512]
    )
    assert [r["id"] for r in rows] == chosen == [r["id"] for r in cohort["queries"]]
    assert len(rows) == len({r["id"] for r in rows}) == 512
    tree = ast.parse((ROOT / "scripts/type_routing.py").read_text())
    patterns = next(
        ast.literal_eval(n.value)
        for n in tree.body
        if isinstance(n, ast.Assign)
        and any(isinstance(t, ast.Name) and t.id == "RULES" for t in n.targets)
    )
    candidate_ids = set(map(int, np.load(ROOT / "cache/full/candidate_ids.npy")))
    for row, registered_row in zip(rows, cohort["queries"]):
        source = original_queries[row["id"]]
        assert row["query"] == registered_row["query"] == source["query"]
        assert (
            row["gold_ids"]
            == registered_row["gold_ids"]
            == sorted(set(ast.literal_eval(source["answer_ids"])))
        )
        check_case(row, patterns, candidate_ids)
    values = {
        method: {
            metric: np.array([measure(r["methods"][method], r["gold_ids"])[metric] for r in rows])
            for metric in ["hit1", "hit5", "recall20", "mrr20"]
        }
        for method in summary["methods"]
    }
    draws = np.random.default_rng(20261130).integers(0, 512, size=(5000, 512))
    for method, metrics in values.items():
        for metric, observations in metrics.items():
            assert math.isclose(
                observations.mean(), summary["methods"][method][metric], abs_tol=1e-14
            )
    for pair, reported in summary["comparisons"].items():
        first, second = pair.split("-minus-")
        for metric, actual in reported.items():
            delta = values[first][metric] - values[second][metric]
            assert math.isclose(delta.mean(), actual["difference"], abs_tol=1e-14)
            assert np.allclose(
                np.quantile(delta[draws].mean(axis=1), [0.025, 0.975]),
                actual["ci95"],
                atol=1e-14,
                rtol=0,
            )
            assert (int((delta > 0).sum()), int((delta < 0).sum()), int((delta == 0).sum())) == (
                actual["wins"],
                actual["losses"],
                actual["ties"],
            )
    assert summary["targets"] == dict(Counter(r["target"] or "abstain" for r in rows))
    assert summary["inferred"] == sum(r["target"] is not None for r in rows)
    corruptions_rejected = []
    for name in ["routing_order", "rrf_score", "candidate_membership"]:
        corrupt = deepcopy(next(r for r in rows if r["target"]))
        if name == "routing_order":
            corrupt["methods"]["typed_rrf"].reverse()
        elif name == "rrf_score":
            corrupt["methods"]["rrf_full"][0]["score"] += 0.1
        else:
            corrupt["methods"]["dense"][0]["id"] = -1
        try:
            check_case(corrupt, patterns, candidate_ids)
        except AssertionError:
            corruptions_rejected.append(name)
        else:
            raise AssertionError(f"Validator accepted corruption: {name}")
    primary = summary["comparisons"]["typed_rrf-minus-rrf_full"]["hit1"]
    discordant = primary["wins"] + primary["losses"]
    exact_p = (
        min(
            1.0,
            2
            * sum(
                math.comb(discordant, k) for k in range(min(primary["wins"], primary["losses"]) + 1)
            )
            / 2**discordant,
        )
        if discordant
        else 1.0
    )
    output = {
        "status": "PASS",
        "queries_checked": len(rows),
        "original_files_preserved": len(original["files"]),
        "raw_sha256": digest(RUN / "results/raw.json"),
        "summary_sha256": digest(RUN / "results/summary.json"),
        "validator_sha256": digest(Path(__file__)),
        "corruptions_rejected": corruptions_rejected,
        "posthoc_exact_discordant_sign_p_two_sided": exact_p,
        "limits": "Checks saved rank algebra, routing, cohort, hashes and all reported statistics. Does not independently regenerate full-corpus BM25 or dense encodings. Exact sign diagnostic was added after inspecting four discordant pairs; it is not the registered primary decision rule.",
    }
    (RUN / "results/independent-validation.json").write_text(json.dumps(output, indent=2) + "\n")
    print(json.dumps(output, indent=2))


if __name__ == "__main__":
    main()
