"""Tests for choosing the threshold by cost (src/orbit/models/delivery/threshold.py).

No database and no model: made-up labels and scores. The sweep is compared with a slow
loop that tries every threshold one by one and counts the boxes with scikit-learn's
confusion_matrix, and with scikit-learn's TunedThresholdClassifierCV-style rule (score at or
above the threshold).
"""

import numpy as np
import pytest
from sklearn.metrics import confusion_matrix

from orbit.models.delivery.threshold import (
    PRICES,
    CostMatrix,
    best_threshold,
    break_even,
    cost_curve,
    expected_cost,
    total_cost,
)


def slow_costs(y, s, prices):
    """For every candidate threshold (infinity and each distinct score): its cost, counted
    with scikit-learn's confusion_matrix. Returns (thresholds, called, costs)."""
    thresholds = np.r_[np.inf, np.unique(s)[::-1]]
    called, costs = [], []
    for t in thresholds:
        pred = (s >= t).astype(int)
        tn, fp, fn, tp = confusion_matrix(y, pred, labels=[0, 1]).ravel()
        called.append(int(pred.sum()))
        costs.append(total_cost(tp, fp, fn, tn, prices))
    return thresholds, np.array(called), np.array(costs)


def random_case(seed, n=300, ties=False):
    """Made-up labels (about 10% late) and scores that lean towards the late ones."""
    rng = np.random.default_rng(seed)
    y = (rng.random(n) < 0.1).astype(int)
    s = np.clip(rng.normal(0.1 + 0.1 * y, 0.05), 0, 1)
    if ties:
        s = np.round(s, 2)  # many equal scores
    return y, s


def test_the_page_prices_and_the_formula():
    assert PRICES == CostMatrix(tp=20.0, fp=5.0, fn=80.0, tn=0.0)
    assert break_even(PRICES) == pytest.approx(5 / 65)  # 0.0769
    # Leo's list of 930 calls on the exam: TP 76, FP 854, FN 596, TN 17,077
    assert total_cost(76, 854, 596, 17077, PRICES) == 53_470
    # when the right answers cost nothing, the formula is C_FP / (C_FP + C_FN)
    assert break_even(CostMatrix(0, 5, 60, 0)) == pytest.approx(5 / 65)
    assert break_even(CostMatrix(0, 1, 9, 0)) == pytest.approx(0.1)


def test_the_formula_is_where_calling_and_not_calling_cost_the_same():
    p = break_even(PRICES)
    call = p * PRICES.tp + (1 - p) * PRICES.fp
    wait = p * PRICES.fn + (1 - p) * PRICES.tn
    assert call == pytest.approx(wait)


def test_break_even_refuses_prices_where_a_mistake_is_cheaper():
    with pytest.raises(ValueError):
        break_even(CostMatrix(tp=90, fp=5, fn=80, tn=0))


@pytest.mark.parametrize("ties", [False, True])
@pytest.mark.parametrize("seed", range(5))
def test_the_sweep_equals_the_slow_loop(seed, ties):
    y, s = random_case(seed, ties=ties)
    curve = cost_curve(y, s, PRICES)
    thresholds, called, costs = slow_costs(y, s, PRICES)
    assert np.array_equal(curve.thresholds, thresholds)
    assert np.array_equal(curve.called, called)
    assert np.allclose(curve.cost, costs)
    assert np.all(curve.tp + curve.fp + curve.fn + curve.tn == len(y))


@pytest.mark.parametrize("seed", range(5))
def test_best_threshold_is_the_cheapest_of_all(seed):
    y, s = random_case(seed, ties=seed % 2 == 0)
    point = best_threshold(y, s, PRICES)
    _, _, costs = slow_costs(y, s, PRICES)
    assert point.cost == pytest.approx(costs.min())
    assert expected_cost(y, s, point.threshold, PRICES) == pytest.approx(point.cost / len(y))
    assert point.cost_per_order == pytest.approx(point.cost / len(y))


@pytest.mark.parametrize("cap", [0, 1, 5, 20])
def test_the_limit_on_calls_is_kept(cap):
    y, s = random_case(7)
    point = best_threshold(y, s, PRICES, max_called=cap)
    _, called, costs = slow_costs(y, s, PRICES)
    assert point.called <= cap
    assert point.cost == pytest.approx(costs[called <= cap].min())


def test_regret_prices_choose_the_same_threshold():
    y, s = random_case(3)
    a = best_threshold(y, s, PRICES)
    b = best_threshold(y, s, PRICES.regret())
    assert a.threshold == b.threshold
    # the totals differ by late × C_TP + on time × C_TN, the same for every threshold
    assert a.cost - b.cost == pytest.approx(y.sum() * PRICES.tp + (len(y) - y.sum()) * PRICES.tn)


def test_a_small_case_by_hand():
    y = np.array([1, 0, 1, 0, 0])
    s = np.array([0.9, 0.6, 0.3, 0.2, 0.1])
    curve = cost_curve(y, s, PRICES)
    # nobody: 2 missed = 160; top 1: 20 + 80 = 100; top 2: 20 + 5 + 80 = 105;
    # top 3: 20 + 5 + 20 = 45; top 4: 50; everybody: 55
    assert curve.cost.tolist() == [160, 100, 105, 45, 50, 55]
    point = best_threshold(y, s, PRICES)
    assert (point.threshold, point.called, point.tp, point.fp) == (0.3, 3, 2, 1)
    assert best_threshold(y, s, PRICES, max_called=2).called == 1


def test_equal_costs_prefer_fewer_calls_and_equal_scores_go_together():
    y = np.array([1, 0, 0, 0])
    s = np.array([0.5, 0.5, 0.1, 0.1])
    curve = cost_curve(y, s, CostMatrix(0, 1, 1, 0))
    assert curve.called.tolist() == [0, 2, 4]  # a line cannot split two equal scores
    assert best_threshold(y, s, CostMatrix(0, 1, 1, 0)).called == 0  # 1 = 1: fewer calls win


def test_bad_inputs_are_refused():
    with pytest.raises(ValueError):
        cost_curve([0, 1, 2], [0.1, 0.2, 0.3], PRICES)
    with pytest.raises(ValueError):
        cost_curve([0, 1], [0.1], PRICES)
    with pytest.raises(ValueError):
        cost_curve([0, 1], [0.1, np.nan], PRICES)
