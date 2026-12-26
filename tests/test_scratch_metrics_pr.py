"""Tests for scratch.metrics.pr, the precision-recall curve and average precision of
'ROC or precision-recall?'.

The reference: scikit-learn's sklearn.metrics (precision_recall_curve, average_precision_score,
auc), on random scores with and without ties, plus the worked examples of the page and the
edge cases (no positive, no negative, every score equal, a perfect ranking). No test needs a
graphics card, a model, a database or the fraud data.
"""

import numpy as np
import pytest
from sklearn import metrics

from scratch.metrics.pr import (
    PRPoint,
    average_precision,
    mean_precision_at_positives,
    point_at_recall,
    pr_auc_trapezoid,
    precision_recall_curve,
    walk_counts,
)
from scratch.metrics.roc import roc_auc_by_ranks

# The eight made-up orders of 'ROC-AUC by hand', reused on the page: 3 positives, 5
# negatives, one tie (0.6) between a positive and a negative.
Y8 = np.array([1, 0, 1, 0, 1, 0, 0, 0])
S8 = np.array([0.9, 0.8, 0.7, 0.6, 0.6, 0.4, 0.3, 0.2])


def random_case(seed: int, n: int = 500, share: float = 0.05, decimals: int | None = None):
    """Random labels (about `share` positive) and scores that lean towards the positives.

    With `decimals`, the scores are rounded, which makes many ties."""
    rng = np.random.default_rng(seed)
    y = (rng.random(n) < share).astype(int)
    y[:2] = [0, 1]  # both classes always present
    s = rng.random(n) + 0.5 * y
    if decimals is not None:
        s = np.round(s, decimals)
    return y, s


# ------------------------------------------------------------------ the worked examples


def test_the_walk_of_the_eight_orders():
    tp, fp, thresholds = walk_counts(Y8, S8)
    assert tp.tolist() == [1, 1, 2, 3, 3, 3, 3]  # the tie at 0.6 is one step
    assert fp.tolist() == [0, 1, 1, 2, 3, 4, 5]
    assert thresholds.tolist() == [0.9, 0.8, 0.7, 0.6, 0.4, 0.3, 0.2]


def test_average_precision_of_the_eight_orders():
    expected = (1 + 2 / 3 + 3 / 5) / 3  # 0.7556
    assert average_precision(Y8, S8) == pytest.approx(expected)
    assert mean_precision_at_positives(Y8, S8) == pytest.approx(expected)
    assert metrics.average_precision_score(Y8, S8) == pytest.approx(expected)


def test_the_example_of_the_scikit_learn_documentation():
    precision, recall, thresholds = precision_recall_curve([0, 0, 1, 1], [0.1, 0.4, 0.35, 0.8])
    assert precision.tolist() == pytest.approx([0.5, 2 / 3, 0.5, 1, 1])
    assert recall.tolist() == pytest.approx([1, 1, 0.5, 0.5, 0])
    assert thresholds.tolist() == pytest.approx([0.1, 0.35, 0.4, 0.8])


def test_point_at_recall_of_the_eight_orders():
    point = point_at_recall(Y8, S8, 0.8)
    assert point == PRPoint(threshold=0.6, tp=3, fp=2, precision=0.6, recall=1.0)
    assert point.false_alarms_per_catch == pytest.approx(2 / 3)
    assert point_at_recall(Y8, S8, 1 / 3).threshold == 0.9  # the first positive is enough
    assert point_at_recall(Y8, S8, 0.5).threshold == 0.7


def test_the_straight_line_is_too_optimistic():
    # A score that knows nothing: the same score for everybody, 1 positive in 1,000. The
    # curve has one real point, (recall 1, precision 0.001), and scikit-learn's start point
    # (recall 0, precision 1). The trapezoid draws a straight line between them and claims
    # about 0.5; no threshold has a precision above 0.001.
    y = np.r_[1, np.zeros(999, dtype=int)]
    s = np.full(len(y), 0.3)
    assert average_precision(y, s) == pytest.approx(0.001)
    assert pr_auc_trapezoid(y, s) == pytest.approx((1 + 0.001) / 2)
    # Yes/no answers instead of scores (two distinct values): the line from (0, 1) to the one
    # middle point again promises precisions nobody reaches.
    y = np.array([1, 0, 0, 0, 1, 0, 0, 0, 0, 0])
    yes_no = np.array([1, 1, 1, 1, 0, 0, 0, 0, 0, 0])  # 4 flagged, 1 of them a positive
    ap, trapezoid = average_precision(y, yes_no), pr_auc_trapezoid(y, yes_no)
    assert ap == pytest.approx(0.5 * 0.25 + 0.5 * 0.2)
    assert trapezoid == pytest.approx(0.5 * (1 + 0.25) / 2 + 0.5 * (0.25 + 0.2) / 2)
    assert trapezoid > ap


# ------------------------------------------------------------------ against scikit-learn


@pytest.mark.parametrize("decimals", [None, 1, 2])
@pytest.mark.parametrize("seed", range(5))
def test_curve_equals_scikit_learn(seed, decimals):
    y, s = random_case(seed, decimals=decimals)
    precision, recall, thresholds = precision_recall_curve(y, s)
    p_ref, r_ref, t_ref = metrics.precision_recall_curve(y, s)
    np.testing.assert_allclose(precision, p_ref)
    np.testing.assert_allclose(recall, r_ref)
    np.testing.assert_allclose(thresholds, t_ref)


@pytest.mark.parametrize("decimals", [None, 1, 2])
@pytest.mark.parametrize("seed", range(5))
def test_average_precision_equals_scikit_learn(seed, decimals):
    y, s = random_case(seed, decimals=decimals)
    reference = metrics.average_precision_score(y, s)
    assert average_precision(y, s) == pytest.approx(reference, abs=1e-12)
    assert mean_precision_at_positives(y, s) == pytest.approx(reference, abs=1e-12)


@pytest.mark.parametrize("decimals", [None, 1])
@pytest.mark.parametrize("seed", range(3))
def test_trapezoid_equals_scikit_learn_auc_of_the_curve(seed, decimals):
    y, s = random_case(seed, decimals=decimals)
    p_ref, r_ref, _ = metrics.precision_recall_curve(y, s)
    assert pr_auc_trapezoid(y, s) == pytest.approx(metrics.auc(r_ref, p_ref), abs=1e-12)


@pytest.mark.parametrize("target", [0.1, 0.5, 0.8, 0.9, 1.0])
def test_point_at_recall_is_the_highest_threshold_that_reaches_the_target(target):
    y, s = random_case(7, decimals=2)
    point = point_at_recall(y, s, target)
    p_ref, r_ref, t_ref = metrics.precision_recall_curve(y, s)
    reach = r_ref[:-1] >= target - 1e-12  # the end point has no threshold
    best = t_ref[reach].max()
    assert point.threshold == pytest.approx(best)
    flagged = s >= point.threshold
    assert point.tp == int((flagged & (y == 1)).sum())
    assert point.fp == int((flagged & (y == 0)).sum())
    assert point.precision == pytest.approx(p_ref[:-1][t_ref == best][0])


# ------------------------------------------------------------------ what moves and what not


def test_random_scores_give_about_the_base_rate():
    rng = np.random.default_rng(11)
    y = (rng.random(200_000) < 0.01).astype(int)
    ap = average_precision(y, rng.random(len(y)))
    assert ap == pytest.approx(y.mean(), abs=0.002)  # the floor of the PR curve


def test_more_negatives_lower_ap_but_not_roc_auc():
    y, s = random_case(3, n=2_000, share=0.1)
    neg = y == 0
    y10 = np.r_[y, np.zeros(9 * neg.sum(), dtype=int)]  # every negative 10 times
    s10 = np.r_[s, np.tile(s[neg], 9)]
    assert roc_auc_by_ranks(y10, s10) == pytest.approx(roc_auc_by_ranks(y, s))
    assert average_precision(y10, s10) < average_precision(y, s) - 0.1
    assert average_precision(y10, s10) == pytest.approx(metrics.average_precision_score(y10, s10))


# ------------------------------------------------------------------ edge cases


def test_a_perfect_ranking_gives_one():
    y = np.array([1, 1, 0, 0, 0])
    s = np.array([0.9, 0.8, 0.3, 0.2, 0.1])
    assert average_precision(y, s) == 1.0
    assert point_at_recall(y, s, 1.0).fp == 0


def test_all_scores_equal_give_the_base_rate():
    y = np.array([1, 0, 0, 0])
    s = np.full(4, 0.5)
    assert average_precision(y, s) == pytest.approx(0.25)
    assert metrics.average_precision_score(y, s) == pytest.approx(0.25)


def test_no_negative_gives_precision_one():
    y = np.ones(4, dtype=int)
    s = np.array([0.4, 0.3, 0.2, 0.1])
    precision, _, _ = precision_recall_curve(y, s)
    assert np.all(precision == 1.0)
    assert average_precision(y, s) == 1.0


def test_no_positive_stops_with_an_error():
    with pytest.raises(ValueError, match="at least one positive"):
        average_precision([0, 0, 0], [0.1, 0.2, 0.3])


def test_bad_input_stops_with_an_error():
    with pytest.raises(ValueError):
        average_precision([0, 1, 2], [0.1, 0.2, 0.3])  # not 0/1
    with pytest.raises(ValueError):
        average_precision([0, 1], [0.1, 0.2, 0.3])  # lengths differ
    with pytest.raises(ValueError):
        average_precision([0, 1], [0.1, np.nan])
    with pytest.raises(ValueError):
        point_at_recall(Y8, S8, 1.5)


def test_booleans_are_accepted_as_labels():
    assert average_precision(Y8.astype(bool), S8) == pytest.approx(average_precision(Y8, S8))
