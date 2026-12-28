"""Tests for scratch.tree.boosting, the boosting of 'Boosting on stumps'.

The reference: scikit-learn's GradientBoostingRegressor with loss="squared_error", the same
learning rate, max_depth and number of trees. It starts from the mean (its init_ is a
DummyRegressor that predicts the mean), fits a DecisionTreeRegressor (criterion
"squared_error" in version 1.10) to the residuals at every stage, and adds it times the
learning rate: the same recipe as ours, so the predictions must agree stage by stage.

Two details make an exact comparison possible (as in tests/test_scratch_tree_tree.py):
- scikit-learn's trees store the inputs as float32 (about 7 digits); the tests round the inputs
  the same way first (as_float32), so that both sides see the same values.
- Ties: when two questions have exactly the same gain, scikit-learn may pick the other one. On
  continuous random inputs no tie happens in a stump, so the predictions must be equal up to
  rounding. Deeper trees can meet one in a node of very few rows (with max_depth=3 and no
  brake, a node of 3 rows was split on another column that separates the same rows, so a new
  row could land on the other side); the tests of deeper trees use min_samples_leaf=5.
  scikit-learn's GradientBoostingRegressor refuses missing values (NaN), so the tests with
  holes check our own promises instead (the additive parts still add up, holes follow the side
  each stump chose).

No test needs a graphics card, a model or a database.
"""

from itertools import pairwise

import numpy as np
import pytest
from sklearn.ensemble import GradientBoostingRegressor as SkGradientBoostingRegressor

from orbit.models.delivery.synthetic import synthetic_orders
from scratch.tree.boosting import (
    GradientBoosting,
    GradientBoostingRegressor,
    SquaredError,
    StepFunction,
    additive_parts,
)
from scratch.tree.tree import RegressionTree

FEATURES = ["distance_km", "weight_kg", "promised_days"]

# The ten made-up orders of the page: distance (km) and days of delivery.
DISTANCE10 = np.array([50, 120, 200, 300, 450, 600, 800, 1100, 1500, 2200], dtype=float)
DAYS10 = np.array([3, 6, 9, 12, 15, 18, 19, 24, 20, 24], dtype=float)


def as_float32(X) -> np.ndarray:
    """The values scikit-learn's trees see: rounded to float32, then back to float64."""
    return np.asarray(X, dtype=np.float32).astype(np.float64)


def random_table(seed: int, n: int = 300, columns: int = 3):
    """Random inputs and a number that depends on them, with an interaction and noise."""
    rng = np.random.default_rng(seed)
    X = as_float32(rng.normal(size=(n, columns)))
    y = 3.0 * np.sin(X[:, 0]) + X[:, 1] ** 2 + X[:, 0] * X[:, -1] + rng.normal(scale=0.5, size=n)
    return X, y


def sklearn_model(n_estimators: int, learning_rate: float, max_depth: int, **brakes):
    """scikit-learn's boosting with the same settings as ours."""
    return SkGradientBoostingRegressor(
        loss="squared_error",
        n_estimators=n_estimators,
        learning_rate=learning_rate,
        max_depth=max_depth,
        random_state=0,
        **brakes,
    )


# --- the page's example, by hand -----------------------------------------------------------


def test_the_ten_orders_by_hand():
    model = GradientBoostingRegressor(n_estimators=3, learning_rate=0.5).fit(
        DISTANCE10[:, None], DAYS10
    )
    assert model.init_ == 15.0  # the mean of the days
    # The three stumps of the page: the question and the mean residual on each side.
    stumps = [[t.nodes_.threshold[0], *t.nodes_.value[1:, 0]] for t in model.trees_]
    assert np.array(stumps) == pytest.approx(
        np.array([[375.0, -7.5, 5.0], [525.0, -3.5, 3.5], [160.0, -5.0, 1.25]])
    )
    expected = [7.0, 7.0, 10.125, 10.125, 16.375, 19.875, 19.875, 19.875, 19.875, 19.875]
    assert model.predict(DISTANCE10[:, None]) == pytest.approx(expected)
    assert model.train_loss_ == pytest.approx([20.075, 10.8875, 6.2])
    stages = [p[0] for p in model.staged_predict([[50.0]])]
    assert stages == pytest.approx([11.25, 9.5, 7.0])


def test_the_docstring_example():
    X = np.array([[1.0], [2.0], [3.0], [4.0], [5.0], [6.0]])
    y = np.array([3.0, 4.0, 5.0, 9.0, 10.0, 11.0])
    model = GradientBoostingRegressor(n_estimators=3, learning_rate=0.5).fit(X, y)
    assert model.init_ == 7.0
    assert model.predict([[2.0]]) == pytest.approx([4.125])
    assert [p[0] for p in model.staged_predict([[2.0]])] == pytest.approx([5.5, 4.75, 4.125])
    _, parts = additive_parts(model)
    assert parts[0]([2.0, 5.0]) == pytest.approx([-2.875, 2.5625])


def test_the_ten_orders_like_scikit_learn():
    X = DISTANCE10[:, None]
    ours = GradientBoostingRegressor(n_estimators=20, learning_rate=0.5).fit(X, DAYS10)
    sk = sklearn_model(20, 0.5, 1).fit(X, DAYS10)
    assert ours.predict(X) == pytest.approx(sk.predict(X), abs=1e-10)
    assert ours.train_loss_ == pytest.approx(sk.train_score_)


# --- against scikit-learn -------------------------------------------------------------------


@pytest.mark.parametrize("learning_rate", [0.05, 0.1, 0.5, 1.0])
@pytest.mark.parametrize("seed", range(4))
def test_stumps_like_scikit_learn_stage_by_stage(seed, learning_rate):
    X, y = random_table(seed)
    X_new, _ = random_table(seed + 100, n=200)
    ours = GradientBoostingRegressor(n_estimators=60, learning_rate=learning_rate).fit(X, y)
    sk = sklearn_model(60, learning_rate, 1).fit(X, y)
    assert ours.init_ == pytest.approx(float(sk.init_.constant_[0, 0]))
    for a, b in zip(ours.staged_predict(X_new), sk.staged_predict(X_new), strict=True):
        assert a == pytest.approx(b, abs=1e-9)
    assert ours.train_loss_ == pytest.approx(sk.train_score_)
    # Each stump asks the same question as scikit-learn's tree of the same stage.
    for tree, sk_tree in zip(ours.trees_, sk.estimators_[:, 0], strict=True):
        assert tree.nodes_.column[0] == sk_tree.tree_.feature[0]
        assert tree.nodes_.threshold[0] == pytest.approx(sk_tree.tree_.threshold[0])


@pytest.mark.parametrize(
    "settings",
    [
        {"max_depth": 2},
        {"max_depth": 3, "min_samples_leaf": 5},
        {"max_depth": 1, "min_samples_leaf": 20},
        {"max_depth": 3, "min_samples_split": 40},
    ],
)
@pytest.mark.parametrize("seed", range(3))
def test_deeper_trees_and_brakes_like_scikit_learn(seed, settings):
    X, y = random_table(seed)
    X_new, _ = random_table(seed + 100, n=200)
    depth = settings["max_depth"]
    brakes = {k: v for k, v in settings.items() if k != "max_depth"}
    ours = GradientBoostingRegressor(n_estimators=40, **settings).fit(X, y)
    sk = sklearn_model(40, 0.1, depth, **brakes).fit(X, y)
    assert ours.predict(X_new) == pytest.approx(sk.predict(X_new), abs=1e-9)
    assert ours.train_loss_ == pytest.approx(sk.train_score_)


@pytest.mark.parametrize("seed", range(3))
def test_made_up_orders_like_scikit_learn(seed):
    # Orders shaped like the shop's (long-tailed distances and weights, whole promised days),
    # with the number to predict made from them; no holes, because scikit-learn refuses them.
    orders = synthetic_orders(n=800, seed=seed, holes=0.0)
    X = as_float32(orders[FEATURES].to_numpy(float))
    rng = np.random.default_rng(seed)
    days = 2 + X[:, 0] / 150 + 0.3 * X[:, 2] + rng.gamma(2.0, 2.0, size=len(X))
    ours = GradientBoostingRegressor(n_estimators=100).fit(X, days)
    sk = sklearn_model(100, 0.1, 1).fit(X, days)
    assert ours.predict(X) == pytest.approx(sk.predict(X), abs=1e-9)


# --- what boosting promises -----------------------------------------------------------------


def test_one_stump_with_rate_one_is_the_mean_plus_a_regression_tree_of_the_residuals():
    X, y = random_table(7)
    model = GradientBoostingRegressor(n_estimators=1, learning_rate=1.0).fit(X, y)
    stump = RegressionTree(max_depth=1).fit(X, y - y.mean())
    assert model.predict(X) == pytest.approx(y.mean() + stump.predict(X))
    # And it is the same as a stump fit to y itself: a tree's leaves are means.
    assert model.predict(X) == pytest.approx(RegressionTree(max_depth=1).fit(X, y).predict(X))


@pytest.mark.parametrize("learning_rate", [0.1, 0.5, 1.0])
def test_the_training_error_never_goes_up(learning_rate):
    X, y = random_table(3)
    model = GradientBoostingRegressor(n_estimators=80, learning_rate=learning_rate).fit(X, y)
    losses = [float(np.var(y))] + model.train_loss_  # stage 0: the mean, its MSE is the variance
    assert all(b <= a + 1e-12 for a, b in pairwise(losses))
    # The last stage of staged_predict() is predict(), and train_loss_ is its error.
    *_, last = model.staged_predict(X)
    assert last == pytest.approx(model.predict(X))
    assert model.train_loss_[-1] == pytest.approx(float(np.mean((y - last) ** 2)))


def test_smaller_steps_need_more_stumps_for_the_same_training_error():
    X, y = random_table(5)
    fast = GradientBoostingRegressor(n_estimators=20, learning_rate=0.5).fit(X, y)
    slow = GradientBoostingRegressor(n_estimators=20, learning_rate=0.05).fit(X, y)
    assert fast.train_loss_[-1] < slow.train_loss_[-1]
    slow_long = GradientBoostingRegressor(n_estimators=400, learning_rate=0.05).fit(X, y)
    assert slow_long.train_loss_[-1] < fast.train_loss_[-1]


@pytest.mark.parametrize("seed", range(3))
def test_stumps_add_up_to_one_function_per_input(seed):
    X, y = random_table(seed)
    X_new, _ = random_table(seed + 50, n=100)
    model = GradientBoostingRegressor(n_estimators=150, learning_rate=0.2).fit(X, y)
    constant, parts = additive_parts(model)
    total = constant + sum(parts[j](X_new[:, j]) for j in parts)
    assert total == pytest.approx(model.predict(X_new), abs=1e-9)
    # Each part is a staircase: its levels are the function between its cut points.
    for part in parts.values():
        cuts, levels = part.steps()
        assert len(levels) == len(cuts) + 1
        assert part(cuts) == pytest.approx(levels[:-1])  # a cut belongs to the stretch below it
        assert part([cuts[-1] + 10.0]) == pytest.approx(levels[-1:])


def test_missing_values_follow_the_side_of_each_stump():
    orders = synthetic_orders(n=1_500, seed=1, holes=0.05)
    X = orders[FEATURES].to_numpy(float)
    assert np.isnan(X).any()
    days = 3 + np.nan_to_num(X[:, 0], nan=500.0) / 200 + 0.2 * X[:, 2]
    model = GradientBoostingRegressor(n_estimators=60, learning_rate=0.3).fit(X, days)
    assert np.isfinite(model.predict(X)).all()
    constant, parts = additive_parts(model)
    total = constant + sum(parts[j](X[:, j]) for j in parts)
    assert total == pytest.approx(model.predict(X), abs=1e-9)
    # The first stump sends a missing value where its tree says, and the model agrees.
    first = model.trees_[0]
    row = np.array([[np.nan, 1.0, 20.0]])
    assert next(model.staged_predict(row))[0] == pytest.approx(
        model.init_ + 0.3 * first.predict(row)[0]
    )


def test_a_constant_target_gives_single_leaves_and_the_mean():
    X = np.arange(10.0)[:, None]
    model = GradientBoostingRegressor(n_estimators=5).fit(X, np.full(10, 4.0))
    assert all(t.nodes_.n_nodes == 1 for t in model.trees_)
    assert model.predict(X) == pytest.approx(np.full(10, 4.0))
    constant, parts = additive_parts(model)
    assert constant == pytest.approx(4.0) and parts == {}


def test_additive_parts_needs_stumps():
    X, y = random_table(1)
    deep = GradientBoostingRegressor(n_estimators=3, max_depth=2).fit(X, y)
    with pytest.raises(ValueError, match="stumps"):
        additive_parts(deep)
    with pytest.raises(RuntimeError):
        additive_parts(GradientBoostingRegressor())


def test_a_step_function_by_hand():
    # Two stumps on one column: +1 / -1 at 0.5 (missing: yes side), +2 / 0 at 2.0 (missing: no).
    part = StepFunction(
        column=0,
        thresholds=np.array([0.5, 2.0]),
        left=np.array([1.0, 2.0]),
        right=np.array([-1.0, 0.0]),
        missing_left=np.array([True, False]),
    )
    assert part([0.0, 1.0, 3.0, np.nan]) == pytest.approx([3.0, 1.0, -1.0, 1.0])
    cuts, levels = part.steps()
    assert cuts == pytest.approx([0.5, 2.0]) and levels == pytest.approx([3.0, 1.0, -1.0])


def test_the_loss_object():
    loss = SquaredError()
    y, raw = np.array([1.0, 2.0, 6.0]), np.array([2.0, 2.0, 2.0])
    assert loss.initial_value(y) == 3.0
    assert loss.loss(y, raw) == pytest.approx((1 + 0 + 16) / 3)
    assert loss.negative_gradient(y, raw) == pytest.approx([-1.0, 0.0, 4.0])
    # The base class takes any loss object with the same four functions.
    model = GradientBoosting(loss=loss, n_estimators=2).fit(np.arange(3.0)[:, None], y)
    assert model.loss is loss and len(model.trees_) == 2


def test_bad_input_and_settings_stop_with_a_clear_error():
    with pytest.raises(ValueError):
        GradientBoostingRegressor(n_estimators=0)
    with pytest.raises(ValueError):
        GradientBoostingRegressor(learning_rate=0.0)
    with pytest.raises(ValueError):
        GradientBoostingRegressor().fit(np.zeros((3, 2)), [1.0, 2.0])
    with pytest.raises(ValueError):
        GradientBoostingRegressor().fit(np.zeros((2, 1)), [1.0, np.nan])
    with pytest.raises(RuntimeError):
        GradientBoostingRegressor().predict(np.zeros((2, 1)))
    model = GradientBoostingRegressor(n_estimators=2).fit(np.arange(6.0).reshape(3, 2), [1, 2, 3])
    with pytest.raises(ValueError):
        model.predict(np.zeros((2, 3)))
    assert "learning_rate=0.1" in repr(model)
