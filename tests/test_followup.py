import pytest

from stark_confidence.followup import bin_error, ranking_gain


def test_ranking_gain_references_and_degenerate_sets():
    y = [1, 1, 0, 0]
    assert ranking_gain(y, [4, 3, 2, 1]) == pytest.approx(1)
    assert ranking_gain(y, [1, 1, 1, 1]) == pytest.approx(0)
    assert ranking_gain(y, [1, 2, 3, 4]) < 0
    assert ranking_gain([1, 1], [1, 2]) is None
    assert ranking_gain([0, 0], [1, 2]) is None


def test_bin_sensitivity_with_perfect_predictions():
    for bins in [5, 10, 15, 20]:
        assert bin_error([0, 1], [0.0, 1.0], bins) == 0
