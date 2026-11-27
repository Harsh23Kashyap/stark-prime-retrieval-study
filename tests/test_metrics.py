import numpy as np
import pytest

from stark_confidence.metrics import (
    calibration_bins,
    choose_threshold,
    confidence_metrics,
    ece,
    operating_point,
    retrieval_metrics,
    risk_curve,
    topk,
)
from stark_confidence.study import fit_confidence, select_queries


def test_multiple_gold_answers_and_missing():
    result = retrieval_metrics([10, 20, 30, 40], [20, 40, 99])
    assert result == {"hit1": 0.0, "hit5": 1.0, "recall20": 2 / 3, "mrr20": 0.5}
    assert retrieval_metrics([10], [99]) == {
        "hit1": 0.0,
        "hit5": 0.0,
        "recall20": 0.0,
        "mrr20": 0.0,
    }


def test_mrr_is_truncated_at_twenty():
    assert retrieval_metrics(list(range(21)), [20])["mrr20"] == 0


def test_deterministic_ties_at_topk_boundary():
    ids = np.array([9, 2, 7, 1])
    scores = np.array([1.0, 1.0, 0.5, 1.0])
    assert ids[topk(scores, ids, 2)].tolist() == [1, 2]


def test_nonfinite_scores_fail():
    with pytest.raises(ValueError):
        topk([np.nan, 1], [1, 2])


def test_batched_retrieval_matches_brute_force():
    rng = np.random.default_rng(3)
    docs = rng.normal(size=(61, 12)).astype("float32")
    queries = rng.normal(size=(4, 12)).astype("float32")
    ids = np.arange(len(docs))
    batch = queries @ docs.T
    for i, q in enumerate(queries):
        expected = np.lexsort((ids, -np.array([q @ d for d in docs])))[:20]
        assert np.array_equal(topk(batch[i], ids), expected)


def test_calibration_hand_calculation_and_bin_endpoints():
    y = np.array([0.0, 1.0])
    p = np.array([0.25, 0.75])
    result = confidence_metrics(y, p, probability=True)
    assert result["brier"] == 0.0625
    assert result["ece10"] == 0.25
    bins = calibration_bins(y, np.array([0.0, 1.0]))
    assert bins[0]["count"] == bins[-1]["count"] == 1
    assert ece(y, np.array([0.0, 1.0])) == 0


def test_risk_curve_ties_do_not_use_label_order():
    c, r, area = risk_curve([1, 0, 1], [0.9, 0.8, 0.7])
    assert np.allclose(c, [1 / 3, 2 / 3, 1])
    assert np.allclose(r, [0, 0.5, 1 / 3])
    assert area == pytest.approx(5 / 18)
    for y in [[1, 0, 1], [0, 1, 1]]:
        c, r, area = risk_curve(y, [1, 1, 1])
        assert c.tolist() == [1.0]
        assert area == pytest.approx(1 / 3)


def test_threshold_no_acceptance_and_targets():
    assert choose_threshold(np.zeros(40), np.linspace(0, 1, 40), 0.2) is None
    assert operating_point([1, 0], [0.2, 0.3], None) == {
        "accepted": 0,
        "coverage": 0.0,
        "error_rate": None,
    }
    assert operating_point([1, 0], [0.2, 0.3], 0.9)["error_rate"] is None
    y = np.r_[np.zeros(30), np.ones(30)]
    p = np.r_[np.full(30, 0.1), np.full(30, 0.9)]
    assert choose_threshold(y, p, 0.2) == 0.9
    assert choose_threshold(y, p, 0.5) == 0.1


def rows_for_fit():
    return [
        dict(
            split="train",
            query_set="synthetic",
            query_id=i,
            score=i / 30,
            margin=i / 300,
            hit1=float(i % 3 == 0),
        )
        for i in range(30)
    ] + [
        dict(
            split=split,
            query_set="human" if split == "human" else "synthetic",
            query_id=0,
            score=0.7,
            margin=0.05,
            hit1=0.0,
        )
        for split in ["val", "test", "human"]
    ]


def test_calibration_does_not_fit_test_human_or_validation_labels():
    rows = rows_for_fit()
    _, first, params = fit_confidence(rows)
    for r in rows[30:]:
        r["hit1"] = 1.0
    _, second, changed = fit_confidence(rows)
    assert params == changed
    for method in first:
        assert np.array_equal(first[method], second[method])


def test_single_class_training_uses_constant():
    rows = rows_for_fit()
    for row in rows:
        row["hit1"] = 0.0
    _, confidence, models = fit_confidence(rows)
    assert set(confidence) == {"constant", "raw_cosine"}
    assert not models["score_logistic"]["available"]


def test_query_selection_preserves_namespace_and_test_sets():
    rows = [dict(split="train", query_set="synthetic", query_id=i) for i in range(2100)]
    rows += [dict(split="human", query_set="human", query_id=0)]
    a, b = select_queries(rows), select_queries(rows)
    assert a == b and len(a) == 2001
    assert a[-1]["query_set"] == "human" and a[-1]["query_id"] == 0
