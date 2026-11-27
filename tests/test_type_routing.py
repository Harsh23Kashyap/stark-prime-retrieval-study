import json
from pathlib import Path

from scripts.type_routing import infer_type, route

ROOT = Path(__file__).resolve().parents[1]


def test_question_phrase_does_not_use_context_mentions_as_target():
    assert (
        infer_type("Hermansky-Pudlak syndrome is associated with what protein?")[0]
        == "gene/protein"
    )
    assert infer_type("I took a drug and feel tired. Any idea?")[0] is None
    assert infer_type("Which drug treats which disease?")[0] is None


def test_routing_preserves_membership_and_relative_orders():
    candidates = [
        {"id": 1, "type": "disease"},
        {"id": 2, "type": "gene/protein"},
        {"id": 3, "type": "disease"},
        {"id": 4, "type": "gene/protein"},
    ]
    assert [r["id"] for r in route(candidates, "gene/protein")] == [2, 4, 1, 3]
    assert route(candidates, None) == candidates
    assert [r["id"] for r in candidates] == [1, 2, 3, 4]


def test_saved_extension_is_consistent_with_original_candidates_and_gold():
    original = json.loads((ROOT / "website/dist/research-data.json").read_text())
    extension = json.loads((ROOT / "results/type-routing.json").read_text())
    source = {r["id"]: r for r in original["cases"]}
    for row in extension["rows"]:
        case = source[row["id"]]
        gold = {r["id"] for r in case["gold"]}
        assert row["before"] == case["methods"]["rrf_full"]["rankings"]
        assert {r["id"] for r in row["before"]} == {r["id"] for r in row["after"]}
        assert row["after_correct"] == (row["after"][0]["id"] in gold)
        assert row["before_correct"] == case["methods"]["rrf_full"]["correct"]
    assert (
        sum(r["after_correct"] for r in extension["rows"]) == extension["summary"]["after_correct"]
    )
