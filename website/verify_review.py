"""Check the public review export against the preserved study outputs."""

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "website/dist"
EXP = ROOT / "experiments/type-routing-v2"
RUN = EXP / "runs/02/results"

data = json.loads((OUT / "review-data.json").read_text())
assert data["schema"] == 1 and len(data["cases"]) == 610
assert len({(row["source"], row["id"]) for row in data["cases"]}) == 610
for name, expected in data["provenance"]["hashes"].items():
    assert hashlib.sha256((ROOT / name).read_bytes()).hexdigest() == expected, name
known = json.loads((ROOT / "results/type-routing.json").read_text())["rows"]
new = json.loads((RUN / "raw.json").read_text())
sources = {("human", row["id"]): row for row in known}
sources.update({("unused", row["id"]): row for row in new})
source_hashes = {
    "human": hashlib.sha256((ROOT / "results/type-routing.json").read_bytes()).hexdigest(),
    "unused": hashlib.sha256((RUN / "raw.json").read_bytes()).hexdigest(),
}
shards = {}
for row in data["cases"]:
    raw = sources[(row["source"], row["id"])]
    assert row["query"] == raw["query"]
    assert (row["target"], row["reason"]) == (raw["target"], raw["reason"])
    before = raw["before"] if row["source"] == "human" else raw["methods"]["rrf_full"]
    assert row["before"] == before
    expected_gold = [g["id"] for g in raw["gold"]] if row["source"] == "human" else raw["gold_ids"]
    assert row["goldIds"] == expected_gold
    assert row["sourceSha"] == source_hashes[row["source"]]
    for candidate in before:
        bucket = candidate["id"] // 1000
        if bucket not in shards:
            shards[bucket] = json.loads((OUT / "review-nodes" / f"{bucket}.json").read_text())
        shard = shards[bucket]
        assert shard[str(candidate["id"])]["name"] == candidate["name"]
        assert shard[str(candidate["id"])]["type"] == candidate["type"]
summary = json.loads((RUN / "summary.json").read_text())
for method in summary["methods"]:
    measured = sum(row["methods"][method][0]["id"] in row["gold_ids"] for row in new) / 512
    assert measured == summary["methods"][method]["hit1"]
assert json.loads((RUN / "independent-validation.json").read_text())["status"] == "PASS"
print(
    "Review export matches all 610 saved questions, candidate pools, source identities and study hashes"
)
