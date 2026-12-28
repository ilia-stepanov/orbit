"""Tests for your task of 'Gradient boosting for any loss'.

Run: uv run pytest gym/146-gradient-boosting-for-any-loss

What the tests check:
    1. start_value(), pseudo_residuals() and newton_leaf_values() on small examples of the
       page (0.0 for three late orders of six, -2.0 and +1.0 for the two leaves).
    2. The page's six orders: the probabilities after one and after two stumps.
    3. Your probabilities are the same as scikit-learn's GradientBoostingClassifier with the
       same settings (loss="log_loss", learning rate, depth, min_samples_leaf, number of
       trees), stage by stage, on random data.
    4. Row sampling: every tree learns from int(subsample x n) rows, the same seed gives the
       same model, and the held-out AUC is close to scikit-learn's with subsample=0.5.

Words used below:
    pytest        the tool that finds the functions whose names start with test_ and runs
                  them; a test fails when one of its assert lines is false
    assert        "this must be true": assert 2 + 2 == 4 passes, assert 2 + 2 == 5 fails
    scikit-learn  the well-known library of ready-made models, the reference here
    float32       a number with about 7 digits; scikit-learn's trees store the inputs this
                  way, so the tests round the inputs to it first, for both sides
    approx        pytest.approx: equal up to tiny rounding differences
    parametrize   runs one test once for each value in a list (here: random seeds)
    AUC           the chance that a random 1 gets a higher score than a random 0
"""

import numpy as np
import pytest
from sklearn.ensemble import GradientBoostingClassifier
from sklearn.metrics import roc_auc_score
from task import (
    BoostedClassifier,
    newton_leaf_values,
    pseudo_residuals,
    sigmoid,
    start_value,
)

X6 = np.array([[100.0], [200.0], [300.0], [400.0], [500.0], [600.0]])
LATE6 = np.array([0, 0, 1, 0, 1, 1])


def random_data(seed: int, n: int = 400):
    """Random inputs (rounded to float32) and a 0/1 label drawn from a chance that depends
    on them."""
    rng = np.random.default_rng(seed)
    X = rng.normal(size=(n, 3)).astype(np.float32).astype(np.float64)
    chance = sigmoid(1.2 * X[:, 0] + X[:, 1] * X[:, 2] - 1.0)
    return X, (rng.random(n) < chance).astype(int)


def reference(X, y, **settings) -> GradientBoostingClassifier:
    """scikit-learn's boosting with the log loss and the same settings."""
    return GradientBoostingClassifier(loss="log_loss", random_state=0, **settings).fit(X, y)


def test_start_value():
    assert start_value(LATE6) == pytest.approx(0.0)
    assert start_value(np.array([1, 0, 0, 0])) == pytest.approx(np.log(1 / 3))
    assert np.isfinite(start_value(np.zeros(10)))
    assert sigmoid(start_value(np.array([1, 0, 0, 0, 0]))) == pytest.approx(0.2)


def test_pseudo_residuals():
    y = np.array([1.0, 0.0, 1.0])
    raw = np.array([0.0, np.log(0.25), np.log(4.0)])  # p = 0.5, 0.2, 0.8
    assert pseudo_residuals(y, raw) == pytest.approx([0.5, -0.2, 0.2])


def test_newton_leaf_values_of_the_page():
    leaf_of_row = np.array([1, 1, 2, 2, 2, 2])  # node 0 is the question, 1 and 2 the leaves
    values = newton_leaf_values(leaf_of_row, LATE6.astype(float), np.full(6, 0.5), 3)
    assert values == pytest.approx([0.0, -2.0, 1.0])
    # A leaf whose rows all have p = 1 exactly has no curvature: 0.
    flat = newton_leaf_values(np.array([0, 0]), np.ones(2), np.ones(2), 1)
    assert flat == pytest.approx([0.0])


def test_the_six_orders_of_the_page():
    one = BoostedClassifier(n_trees=1, learning_rate=1.0, max_depth=1).fit(X6, LATE6)
    assert one.start == pytest.approx(0.0)
    assert one.predict_proba(X6) == pytest.approx([0.1192, 0.1192] + [0.7311] * 4, abs=1e-4)
    two = BoostedClassifier(n_trees=2, learning_rate=1.0, max_depth=1).fit(X6, LATE6)
    expected = [0.0406, 0.0406, 0.4598, 0.4598, 0.9143, 0.9143]
    assert two.predict_proba(X6) == pytest.approx(expected, abs=1e-4)


@pytest.mark.parametrize("learning_rate", [0.1, 0.5])
@pytest.mark.parametrize("seed", range(3))
def test_stumps_like_scikit_learn(seed, learning_rate):
    X, y = random_data(seed)
    X_new, _ = random_data(seed + 100, n=200)
    ours = BoostedClassifier(n_trees=40, learning_rate=learning_rate, max_depth=1).fit(X, y)
    sk = reference(X, y, n_estimators=40, learning_rate=learning_rate, max_depth=1)
    prior = float(sk.init_.class_prior_[1])  # scikit-learn's start: the share of 1s
    assert ours.start == pytest.approx(np.log(prior / (1 - prior)))
    assert ours.predict_proba(X_new) == pytest.approx(sk.predict_proba(X_new)[:, 1], abs=1e-10)


@pytest.mark.parametrize("seed", range(3))
def test_depth_three_trees_like_scikit_learn(seed):
    # min_samples_leaf=20 keeps tiny nodes away, where two questions can tie and
    # scikit-learn may take the other one.
    X, y = random_data(seed)
    X_new, _ = random_data(seed + 100, n=200)
    ours = BoostedClassifier(n_trees=30, max_depth=3, min_samples_leaf=20).fit(X, y)
    sk = reference(X, y, n_estimators=30, max_depth=3, min_samples_leaf=20)
    assert ours.predict_proba(X_new) == pytest.approx(sk.predict_proba(X_new)[:, 1], abs=1e-10)


def test_row_sampling():
    X, y = random_data(1, n=500)
    a = BoostedClassifier(n_trees=20, subsample=0.5, seed=3).fit(X, y)
    b = BoostedClassifier(n_trees=20, subsample=0.5, seed=3).fit(X, y)
    assert a.predict_proba(X) == pytest.approx(b.predict_proba(X))
    assert {int(tree.nodes_.n_samples[0]) for tree in a.trees} == {250}
    ours, theirs = [], []
    for seed in range(4):
        X, y = random_data(seed, n=1_400)
        model = BoostedClassifier(n_trees=60, max_depth=2, subsample=0.5, seed=seed)
        model.fit(X[:1_000], y[:1_000])
        sk = GradientBoostingClassifier(
            n_estimators=60, max_depth=2, subsample=0.5, random_state=seed
        ).fit(X[:1_000], y[:1_000])
        ours.append(roc_auc_score(y[1_000:], model.predict_proba(X[1_000:])))
        theirs.append(roc_auc_score(y[1_000:], sk.predict_proba(X[1_000:])[:, 1]))
    assert np.mean(ours) > 0.6
    assert abs(np.mean(ours) - np.mean(theirs)) < 0.02
