"""Tests for your task of 'ROC-AUC by hand'.

Run: uv run pytest gym/096-roc-auc-by-hand

What the tests check:
    1. auc_by_pairs() gives the page's 0.8333 on the eight orders (a tie counts one half)
       and equals scikit-learn's roc_auc_score on random scores with many ties.
    2. auc_by_ranks() gives U = 12.5 pairs of 15 on the eight orders, and equals
       scikit-learn's roc_auc_score.
    3. roc_points() gives the page's curve and the same points as scikit-learn's roc_curve
       (with drop_intermediate=False, which keeps every point), and its area is the AUC.
    4. The edge cases: a perfect ranking gives 1, a flipped one 0, all scores equal 0.5.

Words used below:
    pytest        the tool that finds the functions whose names start with test_ and runs
                  them; a test fails when one of its assert lines is false
    assert        "this must be true": assert 2 + 2 == 4 passes, assert 2 + 2 == 5 fails
    scikit-learn  the well-known library of ready-made models and scores, the reference here
    approx        pytest.approx: equal up to tiny rounding differences
    parametrize   runs one test once for each value in a list (here: random seeds)
"""

import numpy as np
import pytest
from sklearn import metrics
from task import auc_by_pairs, auc_by_ranks, auc_trapezoid, roc_points

Y8 = [1, 0, 1, 0, 1, 0, 0, 0]
S8 = [0.9, 0.8, 0.7, 0.6, 0.6, 0.4, 0.3, 0.2]


def random_case(seed: int):
    """300 random labels (about 20% late) and rounded scores (many ties), from a seed."""
    rng = np.random.default_rng(seed)
    y = (rng.random(300) < 0.2).astype(int)
    y[:2] = [0, 1]  # both classes present
    return y, np.round(rng.random(300) + 0.3 * y, 1)


def test_pairs_on_the_eight_orders():
    assert auc_by_pairs(Y8, S8) == pytest.approx(12.5 / 15)


def test_pairs_count_a_tie_as_one_half():
    assert auc_by_pairs([1, 0], [0.5, 0.5]) == 0.5
    assert auc_by_pairs([1, 0, 0], [0.5, 0.5, 0.1]) == 0.75


@pytest.mark.parametrize("seed", range(5))
def test_pairs_like_scikit_learn(seed):
    y, s = random_case(seed)
    assert auc_by_pairs(y, s) == pytest.approx(metrics.roc_auc_score(y, s))


def test_ranks_on_the_eight_orders():
    assert auc_by_ranks(Y8, S8) == pytest.approx(12.5 / 15)


@pytest.mark.parametrize("seed", range(5))
def test_ranks_like_scikit_learn(seed):
    y, s = random_case(seed)
    assert auc_by_ranks(y, s) == pytest.approx(metrics.roc_auc_score(y, s))


def test_curve_of_the_eight_orders():
    fpr, tpr = roc_points(Y8, S8)
    assert fpr.tolist() == pytest.approx([0, 0, 0.2, 0.2, 0.4, 0.6, 0.8, 1])
    assert tpr.tolist() == pytest.approx([0, 1 / 3, 1 / 3, 2 / 3, 1, 1, 1, 1])
    assert auc_trapezoid(fpr, tpr) == pytest.approx(12.5 / 15)


@pytest.mark.parametrize("seed", range(5))
def test_curve_like_scikit_learn(seed):
    y, s = random_case(seed)
    fpr, tpr = roc_points(y, s)
    f_ref, t_ref, _ = metrics.roc_curve(y, s, drop_intermediate=False)
    np.testing.assert_allclose(fpr, f_ref)
    np.testing.assert_allclose(tpr, t_ref)
    assert auc_trapezoid(fpr, tpr) == pytest.approx(metrics.roc_auc_score(y, s))


def test_perfect_flipped_and_all_equal():
    y = [0, 0, 1, 1]
    for auc in (auc_by_pairs, auc_by_ranks):
        assert auc(y, [0.1, 0.2, 0.8, 0.9]) == 1.0  # every late order above every on-time
        assert auc(y, [0.9, 0.8, 0.2, 0.1]) == 0.0  # flipped: every pair lost
        assert auc(y, [0.5, 0.5, 0.5, 0.5]) == 0.5  # all tied: a coin
    fpr, tpr = roc_points(y, [0.5] * 4)
    assert auc_trapezoid(fpr, tpr) == 0.5  # one diagonal step from (0, 0) to (1, 1)
