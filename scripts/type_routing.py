"""A frozen text rule and stable candidate reorder for saved retrieval results."""

import hashlib
import json
import re
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

# These rules require a question phrase; entity mentions elsewhere do not supply a target.
RULES = [
    (
        "gene/protein",
        r"\b(?:what|which)\s+(?:(?:is|are)\s+(?:an?\s+)?(?:example\s+of\s+)?)?(?:an?\s+)?(?:gene|protein)(?:s)?\b",
    ),
    ("gene/protein", r"\bwhat(?:\s+is)?\s+(?:an?\s+)?example\s+of\s+(?:an?\s+)?gene\b"),
    (
        "drug",
        r"\b(?:what|which)\s+(?:(?:is|are)\s+)?(?:an?\s+)?(?:drug|compound|medication|antibiotic)(?:s)?\b",
    ),
    (
        "disease",
        r"\b(?:what|which)\s+(?:(?:is|are)\s+)?(?:an?\s+)?(?:skin\s+)?(?:disease|syndrome|disorder)(?:s)?\b",
    ),
    (
        "pathway",
        r"\b(?:what|which)\s+(?:(?:is|are)\s+)?(?:an?\s+)?(?:signaling\s+|biochemical\s+|biological\s+)?pathway(?:s)?\b",
    ),
]


def infer_type(question):
    matches = [
        (kind, m.group(0))
        for kind, pattern in RULES
        for m in re.finditer(pattern, question.lower())
    ]
    types = {kind for kind, _ in matches}
    return (
        matches[0]
        if len(types) == 1
        else (
            None,
            "conflicting explicit types" if types else "no explicit supported question phrase",
        )
    )


def route(ranking, target):
    return (
        sorted(ranking, key=lambda candidate: candidate["type"] != target)
        if target
        else list(ranking)
    )


def main():
    source = ROOT / "website/dist/research-data.json"
    data = json.loads(source.read_text())
    rows = []
    for item in data["cases"]:
        original = item["methods"]["rrf_full"]["rankings"]
        target, reason = infer_type(item["query"])
        reranked = route(original, target)
        gold = {g["id"] for g in item["gold"]}
        assert {c["id"] for c in original} == {c["id"] for c in reranked}
        before, after = original[0]["id"] in gold, reranked[0]["id"] in gold
        rows.append(
            {
                "id": item["id"],
                "query": item["query"],
                "gold": item["gold"],
                "target": target,
                "reason": reason,
                "before": original,
                "after": reranked,
                "before_correct": before,
                "after_correct": after,
                "outcome": "fixed"
                if after and not before
                else "regressed"
                if before and not after
                else "unchanged",
            }
        )
    summary = {
        "queries": len(rows),
        "inferred": sum(r["target"] is not None for r in rows),
        "before_correct": sum(r["before_correct"] for r in rows),
        "after_correct": sum(r["after_correct"] for r in rows),
        "outcomes": dict(Counter(r["outcome"] for r in rows)),
        "targets": dict(Counter(r["target"] or "unspecified" for r in rows)),
        "recall20_membership_preserved": True,
    }
    out = {
        "date": "2026-11-28",
        "scope": "Exploratory routing on the previously inspected 98 human questions; not unseen-test evidence",
        "summary": summary,
        "rows": rows,
        "source_hashes": {
            str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in [source, ROOT / "TYPE_ROUTING_PROTOCOL.md", Path(__file__).resolve()]
        },
    }
    (ROOT / "results/type-routing.json").write_text(json.dumps(out, indent=2) + "\n")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
