"""Tests for your task of 'Logistic regression by hand'.

Run: uv run pytest gym/073-logistic-regression-by-hand

What the tests check:
    1. sigmoid() gives the page's values, equals SciPy's expit (a trusted sigmoid), and gives
       0 and 1 for scores of −1,000 and 1,000 without a warning.
    2. log_loss() equals scikit-learn's log_loss, also on probabilities of exactly 0 and 1.
    3. log_loss_gradient() gives the page's (0, −0.125) and agrees with the gradient measured
       by nudging (gradient_check of 'Slopes: the derivative').
    4. fit() lands on the four orders' bias and weight, and agrees with scikit-learn's
       LogisticRegression with its penalty switched off (alpha=0) to four decimal places.

Words used below:
    pytest        the tool that finds the functions whose names start with test_ and runs them;
                  a test fails when one of its assert lines is false
    assert        "this must be true": assert 2 + 2 == 4 passes, assert 2 + 2 == 5 fails
    scikit-learn  the well-known library of ready-made models, used here as the reference
    approx        pytest.approx: equal up to tiny rounding differences
"""

import warnings

import numpy as np
import pytest
from scipy.special import expit
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import log_loss as scikit_log_loss
from task import add_bias_column, fit, log_loss, log_loss_gradient, log_loss_of_weights, sigmoid

from scratch.numbers.derivatives import gradient_check

X4 = np.array([[0.5], [1.0], [1.5], [2.0]])  # the page's four orders, thousands of km
Y4 = np.array([0.0, 1.0, 0.0, 1.0])  # late or not


def made_up(rows=1_000, seed=73):
    """Three inputs of very different sizes (like km, kg, days) and labels from a known model."""
    rng = np.random.default_rng(seed)
    x = np.array([600.0, 2.5, 25.0]) + rng.normal(size=(rows, 3)) * np.array([600.0, 5.0, 8.0])
    p = expit(-2.0 + x @ np.array([0.001, 0.1, -0.05]))
    return x, (rng.random(rows) < p).astype(float)


# --- gap 1: the sigmoid ----------------------------------------------------------------------


def test_sigmoid_values_of_the_page():
    assert np.asarray(sigmoid(0.0)) == pytest.approx(0.5)
    assert np.asarray(sigmoid(2.0)) == pytest.approx(0.880797, abs=1e-6)
    assert np.asarray(sigmoid(-2.0)) == pytest.approx(0.119203, abs=1e-6)


def test_sigmoid_is_safe_for_huge_scores():
    z = np.linspace(-1000, 1000, 401)
    with warnings.catch_warnings():
        warnings.simplefilter("error")  # an overflow warning fails the test
        ours = sigmoid(z)
    np.testing.assert_allclose(ours, expit(z), rtol=1e-12, atol=1e-300)
    assert ours[0] == 0.0 and ours[-1] == 1.0


# --- gap 2: the log loss ---------------------------------------------------------------------


def test_log_loss_equals_scikit_learn():
    rng = np.random.default_rng(1)
    y = (rng.random(300) < 0.3).astype(float)
    p = rng.random(300)
    assert log_loss(y, p) == pytest.approx(scikit_log_loss(y, p), rel=1e-12)
    assert log_loss([1], [0.8]) == pytest.approx(0.2231, abs=1e-4)


def test_log_loss_survives_certain_answers():
    y = np.array([1.0, 0.0, 1.0, 0.0])
    p = np.array([1.0, 0.0, 0.0, 1.0])  # two certain hits and two certain mistakes
    with warnings.catch_warnings():
        warnings.simplefilter("error")  # "divide by zero in log" fails the test
        ours = log_loss(y, p)
    assert np.isfinite(ours), "clip p before taking the logarithm"
    assert ours == pytest.approx(scikit_log_loss(y, p), rel=1e-9)


# --- gap 3: the gradient ---------------------------------------------------------------------


def test_gradient_of_the_worked_example():
    xb = add_bias_column(X4)
    assert log_loss_gradient(xb, Y4, np.zeros(2)) == pytest.approx([0.0, -0.125], abs=1e-12)


def test_gradient_agrees_with_nudging():
    x, y = made_up(rows=200)
    xb = add_bias_column((x - x.mean(0)) / x.std(0))
    w = np.array([-1.0, 0.5, 0.2, -0.3])
    check = gradient_check(
        lambda v: log_loss_of_weights(xb, y, v), lambda v: log_loss_gradient(xb, y, v), w
    )
    assert np.abs(check.formula).max() > 0.01, "the gradient is all zeros: write gap 3"
    assert check.ok, f"relative error {check.relative_error:.2e}: check p - y, the ÷ n, the Xᵀ"


# --- gap 4: the training step ----------------------------------------------------------------


def test_fit_on_the_four_orders():
    bias, weights, steps = fit(X4, Y4)
    assert steps < 10_000, "the walk never reached flat ground: check the step"
    assert bias == pytest.approx(-2.2705, abs=1e-4)
    assert weights[0] == pytest.approx(1.8164, abs=1e-4)


def test_fit_agrees_with_scikit_learn():
    x, y = made_up()
    bias, weights, _ = fit(x, y, tolerance=1e-9)
    ref = LogisticRegression(alpha=0.0, tol=1e-12, max_iter=10_000).fit(x, y)  # no penalty
    np.testing.assert_almost_equal(bias, ref.intercept_[0], decimal=4)
    np.testing.assert_almost_equal(weights, ref.coef_[0], decimal=4)
