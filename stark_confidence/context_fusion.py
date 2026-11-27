"""Full-text counterpart to the span-matched fusion control; exploratory addendum."""

import json
from pathlib import Path

import numpy as np

from .data import write_json
from .retrieval_extension import evaluate, fuse, read_rows, record, save_rows


def main():
    root = Path.cwd()
    out = root / "results/retrieval-extension"
    dense = read_rows(out / "dense100.jsonl")
    full = read_rows(out / "bm25_full.jsonl")
    original = read_rows(root / "results/rankings.jsonl")
    fused = []
    for row, a, b in zip(original, dense, full):
        assert (
            (row["query_set"], row["query_id"])
            == (a["query_set"], a["query_id"])
            == (b["query_set"], b["query_id"])
        )
        ids, scores = fuse(a["ranked_ids"], b["ranked_ids"])
        fused.append(record(row, ids[:100], scores[:100]))
    save_rows(out / "rrf_full.jsonl", fused)
    summary, confidence = evaluate(fused)
    summary["status"] = "Exploratory full-context fusion; see CONTEXT_FUSION_ADDENDUM.md"
    summary["paired_comparisons"] = {}
    samples = []
    for split in ["test", "human"]:
        summary["paired_comparisons"][split] = {}
        count = sum(r["split"] == split for r in fused)
        draws = np.random.default_rng(91).integers(0, count, size=(2000, count))
        for name, baseline in [("dense", original), ("bm25_full", full)]:
            comparison = {}
            for metric in ["hit1", "recall20"]:
                delta = np.array(
                    [a[metric] - b[metric] for a, b in zip(fused, baseline) if a["split"] == split]
                )
                values = delta[draws].mean(axis=1)
                comparison[metric] = {
                    "difference": float(delta.mean()),
                    "ci95": np.quantile(values, [0.025, 0.975]).tolist(),
                    "wins": int((delta > 0).sum()),
                    "losses": int((delta < 0).sum()),
                    "ties": int((delta == 0).sum()),
                }
                samples.extend(
                    {
                        "split": split,
                        "comparison": "rrf_full-minus-" + name,
                        "metric": metric,
                        "replicate": i,
                        "difference": float(v),
                    }
                    for i, v in enumerate(values)
                )
            summary["paired_comparisons"][split]["rrf_full-minus-" + name] = comparison
    save_rows(
        out / "rrf_full-confidence.jsonl",
        [
            {
                "query_set": r["query_set"],
                "query_id": r["query_id"],
                "split": r["split"],
                "correct": r["hit1"],
                "confidence": {
                    ("raw_score" if k == "raw_cosine" else k): float(v[i])
                    for k, v in confidence.items()
                },
            }
            for i, r in enumerate(fused)
        ],
    )
    save_rows(out / "rrf_full-bootstrap.jsonl", samples)
    write_json(out / "rrf_full-summary.json", summary)
    print(json.dumps(summary["retrieval"], indent=2))


if __name__ == "__main__":
    main()
