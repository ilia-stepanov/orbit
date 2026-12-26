"""Tests for the lab of iteration 072 (losses: how a model is punished). They need no database.

They check the losses and the fitting loop of labs/072-losses-how-a-model-is-punished/losses.py
on numbers worked by hand and against scikit-learn:
    squared_loss(), absolute_loss(), huber_loss(), pinball_loss()   the page's worked numbers
    the four slopes          against the slope measured by nudging ('Slopes: the derivative')
    loss_gradient()          against the gradient measured by nudging
    best_constant()          MSE -> the mean, MAE -> the median of the ten fees
    fit_line()               MSE: the closed formula; Huber: HuberRegressor; quantile:
                             QuantileRegressor (both with alpha=0) and its coverage
"""

import sys
from pathlib import Path

import numpy as np
import pytest
from sklearn.linear_model import HuberRegressor, QuantileRegressor
from sklearn.metrics import mean_pinball_loss

LAB = Path(__file__).parent.parent / "labs" / "072-losses-how-a-model-is-punished"
sys.path.insert(0, str(LAB))  # so that "import losses" finds the lab's file

# This import must come after the line above.
import losses

from scratch.linear.linear_regression import LinearRegression, add_bias_column
from scratch.numbers.derivatives import central_difference, numerical_gradient


def test_worked_numbers_of_the_page():
    e = np.array([3.0, -3.0, 0.5])
    np.testing.assert_allclose(losses.squared_loss(e), [9, 9, 0.25])
    np.testing.assert_allclose(losses.absolute_loss(e), [3, 3, 0.5])
    np.testing.assert_allclose(losses.huber_loss(e, 1.0), [2.5, 2.5, 0.125])
    np.testing.assert_allclose(losses.pinball_loss(e, 0.9), [2.7, 0.3, 0.45])
    np.testing.assert_allclose(losses.squared_slope(e), [-6, 6, -1])
    np.testing.assert_allclose(losses.absolute_slope(e), [-1, 1, -1])
    np.testing.assert_allclose(losses.huber_slope(e, 1.0), [-1, 1, -0.5])
    np.testing.assert_allclose(losses.pinball_slope(e, 0.9), [-0.9, 0.1, -0.9])


def test_huber_is_square_inside_and_line_outside_and_meets():
    delta = 2.0
    np.testing.assert_allclose(losses.huber_loss(np.array([1.0]), delta), [0.5])  # ½ × 1²
    np.testing.assert_allclose(losses.huber_loss(np.array([5.0]), delta), [8.0])  # 2 × 5 − 2
    # The two pieces meet at |e| = δ with the same height, δ²/2.
    np.testing.assert_allclose(losses.huber_loss(np.array([delta]), delta), [delta**2 / 2])


@pytest.mark.parametrize(
    "loss",
    [losses.mse(), losses.mae(), losses.huber(1.0), losses.quantile(0.9), losses.quantile(0.1)],
    ids=lambda loss: loss.name,
)
def test_slopes_match_nudging(loss):
    # The slope is with respect to the prediction ŷ, for a row whose truth is y = 10.
    # Points away from the corners (e = 0, and e = ±δ for Huber), where nudging is exact enough.
    for prediction in (4.0, 9.3, 10.6, 13.0, 25.0):
        measured = central_difference(lambda p: float(loss.per_row(np.array(10.0 - p))), prediction)
        formula = float(loss.slope(np.array(10.0 - prediction)))
        assert measured == pytest.approx(formula, abs=1e-6)


@pytest.mark.parametrize(
    "loss",
    [losses.mse(), losses.mae(), losses.huber(0.7), losses.quantile(0.9)],
    ids=lambda loss: loss.name,
)
def test_loss_gradient_matches_nudging(loss):
    rng = np.random.default_rng(0)
    z = add_bias_column(rng.normal(size=(50, 2)))
    y = rng.normal(size=50) * 3
    w = np.array([0.3, -0.2, 0.5])
    measured = numerical_gradient(lambda v: losses.mean_loss(loss, z, y, v), w)
    np.testing.assert_allclose(losses.loss_gradient(loss, z, y, w), measured, atol=1e-7)


def test_best_constant_is_mean_for_mse_and_median_for_mae():
    assert losses.best_constant(losses.FEES, losses.mse()) == pytest.approx(
        np.mean(losses.FEES), abs=1e-3
    )
    assert losses.best_constant(losses.FEES, losses.mae()) == pytest.approx(
        np.median(losses.FEES), abs=1e-3
    )
    wild = losses.FEES + [200.0]
    assert losses.best_constant(wild, losses.mae()) == pytest.approx(
        13.08, abs=1e-3
    )  # the median stays


def test_mse_line_equals_the_closed_formula():
    x, y, _ = losses.made_up(np.random.default_rng(72))
    ours = losses.fit_line(x, y, losses.mse())
    closed = LinearRegression().fit(x.reshape(-1, 1), y)
    assert ours.bias == pytest.approx(closed.bias, abs=1e-6)
    assert ours.weights[0] == pytest.approx(closed.weights[0], abs=1e-6)


def test_huber_line_equals_huber_regressor():
    # HuberRegressor's loss for its fitted scale σ is ours with δ = epsilon × σ (see the lab).
    x, y, _ = losses.made_up(np.random.default_rng(72))
    sk = HuberRegressor(epsilon=1.35, alpha=0.0, max_iter=1000, tol=1e-10).fit(x.reshape(-1, 1), y)
    ours = losses.fit_line(x, y, losses.huber(1.35 * sk.scale_), steps_per_round=2000)
    assert ours.bias == pytest.approx(sk.intercept_, abs=1e-4)
    assert ours.weights[0] == pytest.approx(sk.coef_[0], abs=1e-4)


@pytest.mark.parametrize("tau", [0.5, 0.9])
def test_quantile_line_equals_quantile_regressor(tau):
    rng = np.random.default_rng(1)
    x = rng.uniform(0, 10, size=(2000, 2))
    y = 3 + x @ np.array([1.0, 0.5]) + rng.exponential(1 + x[:, 0], size=2000)  # a long right tail
    ours = losses.fit_line(x, y, losses.quantile(tau))
    sk = QuantileRegressor(quantile=tau, alpha=0.0, solver="highs").fit(x, y)
    ours_loss = mean_pinball_loss(y, ours.predict(x), alpha=tau)
    sk_loss = mean_pinball_loss(y, sk.predict(x), alpha=tau)
    assert ours_loss == pytest.approx(sk_loss, rel=1e-5)  # the same height of the bowl
    np.testing.assert_allclose(ours.weights, sk.coef_, atol=2e-3)
    assert ours.bias == pytest.approx(sk.intercept_, abs=1e-2)
    assert losses.coverage(y, ours.predict(x)) == pytest.approx(tau, abs=0.005)
