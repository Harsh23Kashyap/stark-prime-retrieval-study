import json
from pathlib import Path

import numpy as np

root = Path(__file__).resolve().parents[1]
cache = root / "cache/full"
results = root / "results"
ids = np.load(cache / "candidate_ids.npy")
docs = np.load(cache / "documents.npy", mmap_mode="r")
queries = np.load(cache / "queries.npy", mmap_mode="r")
keys = [tuple(key) for key in json.loads((cache / "query-keys.json").read_text())]
rows = [json.loads(line) for line in (results / "rankings.jsonl").read_text().splitlines()]
assert len(ids) == len(set(ids)) == 129375
assert docs.shape == (129375, 384)
candidate_set = set(ids)
assert len(rows) == len(keys) == len(queries) and len(set(keys)) == len(keys)
assert keys == [(r["query_set"], r["query_id"]) for r in rows]
assert np.isfinite(docs).all() and np.isfinite(queries).all()
assert np.allclose(np.linalg.norm(docs, axis=1), 1, atol=2e-5)
assert np.allclose(np.linalg.norm(queries, axis=1), 1, atol=2e-5)
for split in ["train", "val", "test", "human"]:
    subset = [r for r in rows if r["split"] == split]
    assert subset
    for row in subset:
        gold = set(row["answer_ids"])
        assert len(row["ranked_ids"]) == len(set(row["ranked_ids"])) == 20
        assert all(a >= b for a, b in zip(row["scores"], row["scores"][1:]))
        assert set(row["ranked_ids"]) <= candidate_set
        ranks = [i + 1 for i, node in enumerate(row["ranked_ids"]) if node in gold]
        assert row["hit1"] == float(row["ranked_ids"][0] in gold)
        assert row["hit5"] == float(any(node in gold for node in row["ranked_ids"][:5]))
        assert row["recall20"] == len(ranks) / len(gold)
        assert row["mrr20"] == (1 / ranks[0] if ranks else 0.0)
for index in np.random.default_rng(7).choice(len(rows), 5, replace=False):
    # Float64 exhaustive scoring is independent of the float32 batched top-k path.
    score = np.einsum("ij,j->i", docs, queries[index], dtype=np.float64)
    order = np.lexsort((ids, -score))[:20]
    assert ids[order].tolist() == rows[index]["ranked_ids"]
    assert np.allclose(score[order], rows[index]["scores"], atol=2e-6)
print("Full candidate/identity/vector checks and all per-query metrics passed.")
print("Five float64 full-corpus rankings agree with the saved top twenty.")
