"""Tests for your task of 'Boosting on stumps'.

Run: uv run pytest gym/145-boosting-on-stumps

What the tests check:
    1. fit() and predict() give the page's ten orders: start 15.0, the three stumps, the
       predictions after three rounds (7.0 for the nearest order, 19.875 for the farthest).
    2. Your predictions are the same as scikit-learn's GradientBoostingRegressor with
       max_depth=1 (stumps), loss="squared_error" and the same learning rate and number of
       stumps, on random data with one input and with three inputs.
    3. staged_rmse() gives the page's errors by stage, and the square roots of scikit-learn's
       train_score_ (its training error after each stage).
    4. input_function() gives the page's -8.0 at 50 km, and the parts of all inputs add up to
       the prediction: a model of stumps is a sum of one function per input.

Words used below:
    pytest        the tool that finds the functions whose names start with test_ and runs
                  them; a test fails when one of its assert lines is false
    assert        "this must be true": assert 2 + 2 == 4 passes, assert 2 + 2 == 5 fails
    scikit-learn  the well-known library of ready-made models, the reference here
    float32       a number with about 7 digits; scikit-learn's trees store the inputs this
                  way, so the tests round the inputs to it first, for both sides
    approx        pytest.approx: equal up to tiny rounding differences
    parametrize   runs one test once for each value in a list (here: random seeds)
"""

import numpy as np
import pytest
from sklearn.ensemble import GradientBoostingRegressor
from task import Boosted, input_function, staged_rmse

DISTANCE10 = np.array([50, 120, 200, 300, 450, 600, 800, 1100, 1500, 2200], dtype=float)
DAYS10 = np.array([3, 6, 9, 12, 15, 18, 19, 24, 20, 24], dtype=float)


def random_data(seed: int, columns: int, n: int = 250):
    """Random inputs (rounded to float32) and a number that depends on them, with noise."""
    rng = np.random.default_rng(seed)
    X = rng.normal(size=(n, columns)).astype(np.float32).astype(np.float64)
    y = 2.0 * np.sin(X[:, 0]) + X[:, -1] ** 2 + rng.normal(scale=0.4, size=n)
    return X, y


def reference(X, y, n_stumps: int, learning_rate: float) -> GradientBoostingRegressor:
    """scikit-learn's boosting on stumps with the same settings."""
    return GradientBoostingRegressor(
        loss="squared_error",
        n_estimators=n_stumps,
        learning_rate=learning_rate,
        max_depth=1,
        random_state=0,
    ).fit(X, y)


def test_the_ten_orders_of_the_page():
    model = Boosted(n_stumps=3, learning_rate=0.5).fit(DISTANCE10[:, None], DAYS10)
    assert model.init == 15.0
    thresholds = [s.nodes_.threshold[0] for s in model.stumps]
    assert thresholds == pytest.approx([375.0, 525.0, 160.0])
    expected = [7.0, 7.0, 10.125, 10.125, 16.375, 19.875, 19.875, 19.875, 19.875, 19.875]
    assert model.predict(DISTANCE10[:, None]) == pytest.approx(expected)


@pytest.mark.parametrize("learning_rate", [0.1, 0.5, 1.0])
@pytest.mark.parametrize("columns", [1, 3])
@pytest.mark.parametrize("seed", range(3))
def test_predictions_like_scikit_learn(seed, columns, learning_rate):
    X, y = random_data(seed, columns)
    X_new, _ = random_data(seed + 10, columns, n=100)
    ours = Boosted(n_stumps=40, learning_rate=learning_rate).fit(X, y)
    sk = reference(X, y, 40, learning_rate)
    assert ours.predict(X_new) == pytest.approx(sk.predict(X_new), abs=1e-9)


def test_staged_rmse_of_the_page():
    model = Boosted(n_stumps=3, learning_rate=0.5).fit(DISTANCE10[:, None], DAYS10)
    expected = np.sqrt([48.2, 20.075, 10.8875, 6.2])
    assert staged_rmse(model, DISTANCE10[:, None], DAYS10) == pytest.approx(expected)


@pytest.mark.parametrize("seed", range(3))
def test_staged_rmse_like_scikit_learns_train_score(seed):
    X, y = random_data(seed, 3)
    ours = Boosted(n_stumps=30, learning_rate=0.2).fit(X, y)
    errors = staged_rmse(ours, X, y)
    assert len(errors) == 31
    assert errors[0] == pytest.approx(float(np.std(y)))  # the mean alone
    assert errors[1:] == pytest.approx(np.sqrt(reference(X, y, 30, 0.2).train_score_))


def test_input_function_of_the_page():
    model = Boosted(n_stumps=3, learning_rate=0.5).fit(DISTANCE10[:, None], DAYS10)
    assert input_function(model, 0, [50.0, 2200.0]) == pytest.approx([-8.0, 4.875])


@pytest.mark.parametrize("seed", range(3))
def test_the_input_functions_add_up_to_the_prediction(seed):
    X, y = random_data(seed, 3)
    model = Boosted(n_stumps=80, learning_rate=0.3).fit(X, y)
    total = model.init + sum(input_function(model, j, X[:, j]) for j in range(3))
    assert np.ptp(total) > 1.0  # the parts are not all zero: the stumps learned something
    assert total == pytest.approx(model.predict(X))
