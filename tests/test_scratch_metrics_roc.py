"""Tests for scratch.metrics.roc, the ROC curve and ROC-AUC of 'ROC-AUC by hand'.

The reference: scikit-learn's sklearn.metrics (roc_curve with drop_intermediate=False, auc,
roc_auc_score) and SciPy's scipy.stats.rankdata, on random scores with and without ties,
plus the worked examples of the page and the edge cases (one class only, a perfect and a
flipped ranking, every score equal). No test needs a graphics card, a model or a database.
"""

import numpy as np
import pytest
from scipy.stats import rankdata
from sklearn import metrics

from scratch.metrics.classification import at_threshold, confusion_counts
from scratch.metrics.roc import (
    auc_interval,
    auc_trapezoid,
    bootstrap_auc,
    mann_whitney_u,
    rank_with_ties,
    rates,
    roc_auc_by_pairs,
    roc_auc_by_ranks,
    roc_auc_trapezoid,
    roc_curve,
)

# The page's eight made-up orders: 3 late, 5 on time, one tie (0.6) between a late and an
# on-time order.
Y8 = np.array([1, 0, 1, 0, 1, 0, 0, 0])
S8 = np.array([0.9, 0.8, 0.7, 0.6, 0.6, 0.4, 0.3, 0.2])


def random_case(seed: int, n: int = 400, decimals: int | None = None):
    """Random labels (about 15% positive) and scores that lean towards the positives.

    With `decimals`, the scores are rounded, which makes many ties."""
    rng = np.random.default_rng(seed)
    y = (rng.random(n) < 0.15).astype(int)
    y[:2] = [0, 1]  # both classes always present
    s = rng.random(n) + 0.4 * y
    if decimals is not None:
        s = np.round(s, decimals)
    return y, s


# ------------------------------------------------------------------ the worked example


def test_the_eight_orders_of_the_page():
    fpr, tpr, thresholds = roc_curve(Y8, S8)
    assert fpr.tolist() == pytest.approx([0, 0, 0.2, 0.2, 0.4, 0.6, 0.8, 1])
    assert tpr.tolist() == pytest.approx([0, 1 / 3, 1 / 3, 2 / 3, 1, 1, 1, 1])
    assert thresholds[0] == np.inf
    assert mann_whitney_u(Y8, S8) == 12.5  # 12.5 of 15 pairs won
    for auc in (roc_auc_trapezoid(Y8, S8), roc_auc_by_ranks(Y8, S8), roc_auc_by_pairs(Y8, S8)):
        assert auc == pytest.approx(12.5 / 15)


def test_ranks_of_the_page():
    assert rank_with_ties(S8).tolist() == [8, 7, 6, 4.5, 4.5, 3, 2, 1]


# ------------------------------------------------------------------ against scikit-learn


@pytest.mark.parametrize("decimals", [None, 1, 2])
@pytest.mark.parametrize("seed", range(6))
def test_roc_curve_like_scikit_learn(seed, decimals):
    y, s = random_case(seed, decimals=decimals)
    fpr, tpr, thresholds = roc_curve(y, s)
    f_ref, t_ref, th_ref = metrics.roc_curve(y, s, drop_intermediate=False)
    np.testing.assert_allclose(fpr, f_ref)
    np.testing.assert_allclose(tpr, t_ref)
    np.testing.assert_array_equal(thresholds, th_ref)


@pytest.mark.parametrize("decimals", [None, 1, 2])
@pytest.mark.parametrize("seed", range(6))
def test_three_ways_give_scikit_learns_auc(seed, decimals):
    y, s = random_case(seed, decimals=decimals)
    reference = metrics.roc_auc_score(y, s)
    assert roc_auc_trapezoid(y, s) == pytest.approx(reference)
    assert roc_auc_by_ranks(y, s) == pytest.approx(reference)
    assert roc_auc_by_pairs(y, s, chunk=7) == pytest.approx(reference)  # small chunks too


@pytest.mark.parametrize("seed", range(6))
def test_auc_trapezoid_like_scikit_learn(seed):
    rng = np.random.default_rng(seed)
    x = np.sort(rng.random(20))
    x[5] = x[4]  # a vertical step
    y = rng.random(20)
    assert auc_trapezoid(x, y) == pytest.approx(metrics.auc(x, y))


@pytest.mark.parametrize("decimals", [None, 1])
@pytest.mark.parametrize("seed", range(4))
def test_rank_with_ties_like_scipy(seed, decimals):
    _, s = random_case(seed, decimals=decimals)
    np.testing.assert_allclose(rank_with_ties(s), rankdata(s, method="average"))


def test_labels_as_booleans_and_lists():
    assert roc_auc_by_ranks([True, False, True], [0.9, 0.1, 0.2]) == 1.0
    assert roc_auc_by_ranks([1, 0, 1], [0.9, 0.1, 0.2]) == metrics.roc_auc_score(
        [1, 0, 1], [0.9, 0.1, 0.2]
    )


# ------------------------------------------------------------------ edge cases


def test_perfect_flipped_and_coin():
    y = np.array([0, 0, 1, 1])
    assert roc_auc_by_ranks(y, [0.1, 0.2, 0.8, 0.9]) == 1.0  # every late above every on time
    assert roc_auc_by_ranks(y, [0.9, 0.8, 0.2, 0.1]) == 0.0  # flipped: every pair lost
    assert roc_auc_trapezoid(y, [0.5, 0.5, 0.5, 0.5]) == 0.5  # all tied: one diagonal step
    assert roc_auc_by_pairs(y, [0.5, 0.5, 0.5, 0.5]) == 0.5
    assert metrics.roc_auc_score(y, [0.5] * 4) == 0.5


@pytest.mark.parametrize(
    "function", [roc_curve, roc_auc_trapezoid, roc_auc_by_ranks, roc_auc_by_pairs]
)
def test_one_class_only_is_an_error(function):
    # scikit-learn 1.10 returns NaN with a warning here; ours stops with a clear error.
    with pytest.raises(ValueError, match="both classes"):
        function([1, 1, 1], [0.2, 0.5, 0.9])
    with pytest.raises(ValueError, match="both classes"):
        function([0, 0], [0.2, 0.5])


def test_bad_input_is_an_error():
    with pytest.raises(ValueError):
        roc_auc_by_ranks([0, 1, 2], [0.1, 0.2, 0.3])  # not 0/1
    with pytest.raises(ValueError):
        roc_auc_by_ranks([0, 1], [0.1, 0.2, 0.3])  # lengths differ
    with pytest.raises(ValueError):
        roc_auc_by_ranks([0, 1], [0.1, np.nan])  # a missing score
    with pytest.raises(ValueError):
        auc_trapezoid([0, 1, 0.5], [0, 1, 1])  # x goes down


def test_monotone_transform_leaves_auc_unchanged():
    y, s = random_case(3)
    p = 1 / (1 + np.exp(-(s - 0.7) * 3))  # probabilities between 0 and 1
    base = roc_auc_by_ranks(y, p)
    for changed in (p / 2, p**10, np.log(p / (1 - p)), rank_with_ties(p)):
        assert roc_auc_by_ranks(y, changed) == pytest.approx(base)
    assert roc_auc_by_ranks(y, -p) == pytest.approx(1 - base)  # reversing flips it


def test_more_negatives_of_the_same_kind_leave_auc_unchanged():
    y, s = random_case(4)
    neg = y == 0
    y10 = np.r_[y, np.zeros(9 * neg.sum(), dtype=int)]
    s10 = np.r_[s, np.tile(s[neg], 9)]  # every negative ten times
    assert roc_auc_by_ranks(y10, s10) == pytest.approx(roc_auc_by_ranks(y, s))


# ------------------------------------------------------------------ one point, and how sure


def test_rates_are_one_point_of_the_curve():
    y, s = random_case(5)
    fpr, tpr, thresholds = roc_curve(y, s)
    i = len(thresholds) // 2
    called = (s >= thresholds[i]).astype(int)  # the curve's rule: score >= threshold
    assert rates(y, called) == pytest.approx((fpr[i], tpr[i]))
    c = confusion_counts(y, at_threshold(s, 0.6))
    assert rates(y, at_threshold(s, 0.6)) == pytest.approx(
        (c.fp / (c.fp + c.tn), c.tp / (c.tp + c.fn))
    )


def test_bootstrap_auc_is_repeatable_and_centred():
    y, s = random_case(6, n=600)
    a = bootstrap_auc(y, s, draws=300, seed=1)
    b = bootstrap_auc(y, s, draws=300, seed=1)
    np.testing.assert_array_equal(a, b)  # the same seed gives the same draws
    low, high = auc_interval(y, s, draws=300, seed=1)
    assert low < roc_auc_by_ranks(y, s) < high


def test_bootstrap_skips_draws_with_one_class():
    # one positive among three: some draws hold no positive at all and are skipped
    aucs = bootstrap_auc([1, 0, 0], [0.9, 0.1, 0.2], draws=200, seed=0)
    assert 0 < len(aucs) < 200
    assert np.all(aucs == 1.0)
