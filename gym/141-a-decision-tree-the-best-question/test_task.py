"""Tests for your task of 'A decision tree: the best question'.

Run: uv run pytest gym/141-a-decision-tree-the-best-question

What the tests check:
    1. gini() and entropy() give the page's numbers ([3, 1] -> 0.375 and 0.8113; a pure
       group 0; two equal halves 0.5 and 1 bit), also for many groups at once.
    2. best_threshold() finds the page's question on the eight orders (distance <= 315,
       gain 0.16875), and the page's disagreement (Gini <= 7.5, entropy <= 4.5).
    3. best_threshold() and best_question() choose the same column and threshold as
       scikit-learn's DecisionTreeClassifier(max_depth=1), a tree with one question, with
       the same gain (scikit-learn: the impurity decrease), on random tables.

Words used below:
    pytest        the tool that finds the functions whose names start with test_ and runs
                  them; a test fails when one of its assert lines is false
    assert        "this must be true": assert 2 + 2 == 4 passes, assert 2 + 2 == 5 fails
    scikit-learn  the well-known library of ready-made models, the reference here
    tree_         the inside of a fitted scikit-learn tree: node 0 holds all the rows, node 1
                  the left side, node 2 the right side
    float32       a number with about 7 digits; scikit-learn's trees store the inputs this
                  way, so the tests round the inputs to it first, for both sides
    approx        pytest.approx: equal up to tiny rounding differences
    parametrize   runs one test once for each value in a list (here: random seeds)
"""

import numpy as np
import pytest
from sklearn.tree import DecisionTreeClassifier
from task import best_question, best_threshold, entropy, gini

DISTANCE8 = [80, 150, 230, 400, 520, 700, 1100, 1900]
LATE8 = [0, 0, 0, 1, 0, 1, 1, 0]


def random_table(seed: int, n: int = 300):
    """Random inputs rounded to 1 decimal (many equal values) and 0/1 labels that depend on
    the first two columns; rounded to float32, the values scikit-learn's trees see."""
    rng = np.random.default_rng(seed)
    X = np.round(rng.normal(size=(n, 3)) * 10, 1)
    y = (X[:, 0] + 0.5 * X[:, 1] + rng.normal(scale=8, size=n) > 5).astype(int)
    return X.astype(np.float32).astype(np.float64), y


def sklearn_question(X, y, criterion):
    """scikit-learn's one question: (column, threshold, impurity decrease)."""
    t = DecisionTreeClassifier(max_depth=1, criterion=criterion, random_state=0).fit(X, y).tree_
    n = t.n_node_samples
    decrease = t.impurity[0] - (n[1] * t.impurity[1] + n[2] * t.impurity[2]) / n[0]
    return int(t.feature[0]), float(t.threshold[0]), float(decrease)


def test_gini_by_hand():
    assert gini([3, 1]) == pytest.approx(0.375)
    assert gini([5, 5]) == pytest.approx(0.5)
    assert gini([4, 0]) == pytest.approx(0.0)
    np.testing.assert_allclose(gini([[3, 1], [5, 5], [4, 0]]), [0.375, 0.5, 0.0])


def test_entropy_by_hand():
    assert entropy([3, 1]) == pytest.approx(0.811278, abs=1e-6)
    assert entropy([5, 5]) == pytest.approx(1.0)
    assert entropy([4, 0]) == pytest.approx(0.0)  # p = 0 adds 0, not NaN
    np.testing.assert_allclose(entropy([[3, 1], [5, 5], [4, 0]]), [0.811278, 1.0, 0.0], atol=1e-6)


def test_the_eight_orders_of_the_page():
    threshold, gain, left, right = best_threshold(DISTANCE8, LATE8)
    assert threshold == 315.0
    assert gain == pytest.approx(0.16875)
    assert left.tolist() == [3, 0] and right.tolist() == [2, 3]
    threshold, gain, _, _ = best_threshold(DISTANCE8, LATE8, entropy)
    assert threshold == 315.0
    assert gain == pytest.approx(0.347590, abs=1e-6)


def test_gini_and_entropy_can_disagree():
    x, y = np.arange(1, 9), [0, 0, 0, 0, 1, 0, 0, 1]
    assert best_threshold(x, y, gini)[:2] == pytest.approx((7.5, 0.160714), abs=1e-6)
    assert best_threshold(x, y, entropy)[:2] == pytest.approx((4.5, 0.311278), abs=1e-6)


def test_equal_values_give_no_question():
    threshold, gain, _, _ = best_threshold([3, 3, 3], [0, 1, 0])
    assert np.isnan(threshold) and gain == 0.0


@pytest.mark.parametrize("criterion", ["gini", "entropy"])
@pytest.mark.parametrize("seed", range(5))
def test_each_column_like_scikit_learn(seed, criterion):
    X, y = random_table(seed)
    impurity = gini if criterion == "gini" else entropy
    for j in range(X.shape[1]):
        _, sk_threshold, sk_decrease = sklearn_question(X[:, [j]], y, criterion)
        threshold, gain, left, right = best_threshold(X[:, j], y, impurity)
        assert left.sum() + right.sum() == len(y)
        assert threshold == pytest.approx(sk_threshold, abs=1e-9)
        assert gain == pytest.approx(sk_decrease, rel=1e-7, abs=1e-12)


@pytest.mark.parametrize("criterion", ["gini", "entropy"])
@pytest.mark.parametrize("seed", range(5))
def test_best_question_like_scikit_learn(seed, criterion):
    X, y = random_table(seed + 100)
    impurity = gini if criterion == "gini" else entropy
    column, threshold, gain = best_question(X, y, impurity)
    sk_column, sk_threshold, sk_decrease = sklearn_question(X, y, criterion)
    assert column == sk_column
    assert threshold == pytest.approx(sk_threshold, abs=1e-9)
    assert gain == pytest.approx(sk_decrease, rel=1e-7, abs=1e-12)
