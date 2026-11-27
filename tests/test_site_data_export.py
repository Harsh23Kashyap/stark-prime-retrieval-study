import json
from pathlib import Path

import pytest

from scripts.export_site_data import excerpt


def test_excerpt_uses_released_description_without_metadata_noise():
    node = {
        "name": "X",
        "type": "gene/protein",
        "details": {"_id": "secret", "summary": "<p>RNA binding &amp; processing.</p>"},
    }
    assert excerpt(node) == "RNA binding & processing."
    assert "secret" not in excerpt(node)
    assert "No descriptive text" in excerpt({"details": {}})


def test_excerpt_is_bounded():
    text = excerpt({"details": {"summary": "long description " * 100}})
    assert len(text) <= 600 and text.endswith("…")


def test_export_has_complete_human_coverage_and_verified_featured_edges():
    folder = Path(__file__).resolve().parents[1] / "website/dist"
    if not (folder / "research-data.json").exists():
        pytest.skip("Run the site exporter before checking generated artifacts")
    data = json.loads((folder / "research-data.json").read_text())
    details = json.loads((folder / "node-data.json").read_text())
    assert [c["id"] for c in data["cases"]] == list(range(98))
    assert data["meta"]["outcomes"] == {
        "fixed": 5,
        "regressed": 1,
        "both_wrong": 76,
        "both_right": 16,
    }
    for case in data["cases"]:
        gold = {n["id"] for n in case["gold"]}
        assert len(case["methods"]) == 5
        for result in case["methods"].values():
            assert len(result["rankings"]) == 20
            assert result["correct"] == (result["rankings"][0]["id"] in gold)
            for ranked in result["rankings"]:
                assert ranked["correct"] == (ranked["id"] in gold)
                assert str(ranked["id"]) in details
                assert "excerpt" not in data["nodes"][str(ranked["id"])]
    for source, target, relation in [
        (2257, 55462, "interacts with"),
        (7437, 27618, "associated with"),
    ]:
        assert any(
            n["id"] == target and n["relation"] == relation
            for n in data["context"][str(source)]["neighbors"]
        )
