"""Export saved benchmark evidence for the review queue."""

import hashlib
import json
import pickle
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXP = ROOT / "experiments/type-routing-v2"
RUN = EXP / "runs/02"
OUT = ROOT / "website/dist"


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


validation = json.loads((RUN / "results/independent-validation.json").read_text())
assert validation["status"] == "PASS"
assert validation["raw_sha256"] == digest(RUN / "results/raw.json")
assert validation["summary_sha256"] == digest(RUN / "results/summary.json")
known = json.loads((ROOT / "results/type-routing.json").read_text())
new = json.loads((RUN / "results/raw.json").read_text())
cases = []
for row in known["rows"]:
    cases.append(
        dict(
            source="human",
            id=row["id"],
            query=row["query"],
            target=row["target"],
            reason=row["reason"],
            before=row["before"],
            goldIds=[g["id"] for g in row["gold"]],
        )
    )
for row in new:
    cases.append(
        dict(
            source="unused",
            id=row["id"],
            query=row["query"],
            target=row["target"],
            reason=row["reason"],
            before=row["methods"]["rrf_full"],
            goldIds=row["gold_ids"],
        )
    )
provenance = {
    "dataset_revision": "88269e23e90587f99476c5dd74e235a0877e69be",
    "human_scope": "Previously inspected human queries; exploratory replay",
    "unused_scope": "512 prospectively selected, previously unused synthetic training queries; not official test data",
    "hashes": {
        str(p.relative_to(ROOT)): digest(p)
        for p in [
            ROOT / "results/type-routing.json",
            EXP / "PROTOCOL.md",
            EXP / "cohort.json",
            RUN / "results/raw.json",
            RUN / "results/summary.json",
            RUN / "results/independent-validation.json",
        ]
    },
}
source_hashes = {
    "human": digest(ROOT / "results/type-routing.json"),
    "unused": digest(RUN / "results/raw.json"),
}
for item in cases:
    item["sourceSha"] = source_hashes[item["source"]]
(OUT / "review-data.json").write_text(
    json.dumps(dict(schema=1, provenance=provenance, cases=cases), separators=(",", ":"))
)
with (ROOT / "data/prime/processed/node_info.pkl").open("rb") as stream:
    nodes = pickle.load(stream)
shards = defaultdict(dict)
ids = {c["id"] for r in cases for c in r["before"]}
for node_id in ids:
    node = nodes[node_id]
    details = node.get("details", {})
    preferred = [
        key for key in ["summary", "description", "indication", "definition"] if key in details
    ]
    keys = preferred + [
        key
        for key in details
        if key not in preferred and key not in ["query", "name", "genomic_pos"]
    ]
    text = "\n".join(
        f"{k}: {v}"
        for k in keys
        for v in [details[k]]
        if not k.startswith("_") and "_id" not in k and str(v) not in ["", "nan"]
    )
    shards[node_id // 1000][node_id] = dict(
        name=node["name"], type=node["type"], source=node["source"], excerpt=text[:1400]
    )
(OUT / "review-nodes").mkdir(exist_ok=True)
for key, value in shards.items():
    (OUT / "review-nodes" / f"{key}.json").write_text(json.dumps(value, separators=(",", ":")))
print(f"Exported {len(cases)} saved queries and {len(ids)} source excerpts in {len(shards)} shards")
