"""Tests for src/scratch/linear/logistic_regression.py ('Logistic regression by hand').

Run: uv run pytest tests/test_scratch_linear_logistic_regression.py

What the tests check, each against a reference:
    1. sigmoid() equals SciPy's expit (the sigmoid of the SciPy library) to 15 digits, from
       −1,000 to 1,000, without a single warning.
    2. log_loss() equals scikit-learn's log_loss to 12 digits, also on probabilities of
       exactly 0 and 1 (both clip them to the same limit).
    3. log_loss_gradient() gives the page's (0, −0.125), agrees with the gradient measured
       by nudging (gradient_check of 'Slopes: the derivative'), and the check rejects two
       classic wrong formulas.
    4. LogisticRegression agrees with scikit-learn's LogisticRegression with the penalty
       switched off (alpha=0): bias and weights to 4 decimal places and to a relative
       difference of 1e-4, probabilities to 6 decimal places, the yes/no answers exactly.
       scikit-learn regularizes by default (alpha=1.0), so alpha=0 is set explicitly.
    5. The decision boundary is where the probability equals the threshold; predict() uses
       "strictly above"; a perfectly separable data set gives a warning; bad labels give
       a clear error.

Words used below:
    pytest        the tool that finds the functions whose names start with test_ and runs them
    reference     a trusted library that computes the same thing: scikit-learn, SciPy
    approx        pytest.approx: equal up to tiny rounding differences
"""

import warnings

import numpy as np
import pytest
from scipy.special import expit
from sklearn.linear_model import LogisticRegression as ScikitLogisticRegression
from sklearn.metrics import log_loss as scikit_log_loss

from scratch.linear.linear_regression import add_bias_column
from scratch.linear.linear_regression_gd import NotConvergedWarning
from scratch.linear.logistic_regression import (
    EPSILON,
    LogisticRegression,
    log_loss,
    log_loss_gradient,
    log_loss_of_weights,
    sigmoid,
)
from scratch.numbers.derivatives import gradient_check

X4 = np.array([[0.5], [1.0], [1.5], [2.0]])  # the page's four orders, thousands of km
Y4 = np.array([0.0, 1.0, 0.0, 1.0])  # late or not


def made_up(rows=2_000, inputs=3, seed=73):
    """Inputs of very different sizes (like km, kg, days) and labels drawn from a known model."""
    rng = np.random.default_rng(seed)
    centre = np.array([600.0, 2.5, 25.0, 10.0])[:inputs]
    spread = np.array([600.0, 5.0, 8.0, 3.0])[:inputs]
    x = centre + rng.normal(size=(rows, inputs)) * spread
    true_weights = np.array([0.001, 0.1, -0.05, 0.2])[:inputs]
    p = expit(-2.0 + x @ true_weights)
    y = (rng.random(rows) < p).astype(float)  # 1 with probability p
    return x, y


def scikit_plain(x, y):
    """scikit-learn's logistic regression without a penalty, solved very precisely."""
    return ScikitLogisticRegression(alpha=0.0, tol=1e-12, max_iter=10_000).fit(x, y)


# --- 1. the sigmoid --------------------------------------------------------------------------


def test_sigmoid_equals_scipy_without_warnings():
    z = np.concatenate([np.linspace(-1000, 1000, 2001), [-745.0, -709.8, 0.0, 36.0, 37.0]])
    with warnings.catch_warnings():
        warnings.simplefilter("error")  # any warning (overflow, divide) fails the test
        ours = sigmoid(z)
    np.testing.assert_allclose(ours, expit(z), rtol=1e-15, atol=1e-300)  # tiny numbers
    assert np.all((ours >= 0) & (ours <= 1))


def test_sigmoid_of_one_number_and_the_page_values():
    assert sigmoid(0.0) == 0.5
    assert isinstance(sigmoid(2.0), float)
    assert sigmoid(2.0) == pytest.approx(0.880797, abs=1e-6)
    assert sigmoid(-2.0) == pytest.approx(0.119203, abs=1e-6)
    assert sigmoid(2.0) + sigmoid(-2.0) == pytest.approx(1.0)  # the curve is symmetric


# --- 2. the log loss -------------------------------------------------------------------------


def test_log_loss_equals_scikit_learn():
    rng = np.random.default_rng(1)
    y = (rng.random(500) < 0.3).astype(float)
    p = rng.random(500)
    assert log_loss(y, p) == pytest.approx(scikit_log_loss(y, p), rel=1e-12)


def test_log_loss_clips_certain_mistakes_and_certain_hits():
    y = np.array([1.0, 0.0, 1.0, 0.0])
    p = np.array([1.0, 0.0, 0.0, 1.0])  # two certain hits, two certain mistakes
    with warnings.catch_warnings():
        warnings.simplefilter("error")  # no "divide by zero in log"
        ours = log_loss(y, p)
    assert np.isfinite(ours)
    assert ours == pytest.approx(scikit_log_loss(y, p), rel=1e-12)
    assert ours == pytest.approx(-np.log(EPSILON) / 2, rel=1e-6)  # two rows cost 36.04 each


def test_log_loss_of_the_page_rows():
    assert log_loss([1], [0.8]) == pytest.approx(0.2231, abs=1e-4)
    assert log_loss([1], [0.1]) == pytest.approx(2.3026, abs=1e-4)
    assert log_loss([0], [0.8]) == pytest.approx(1.6094, abs=1e-4)
    assert log_loss_of_weights(add_bias_column(X4), Y4, np.zeros(2)) == pytest.approx(np.log(2))


# --- 3. the gradient -------------------------------------------------------------------------


def test_gradient_of_the_worked_example():
    xb = add_bias_column(X4)
    assert log_loss_gradient(xb, Y4, np.zeros(2)) == pytest.approx([0.0, -0.125], abs=1e-12)
    assert log_loss_gradient(xb, Y4, np.array([-1.0, 1.0])) == pytest.approx(
        [0.057765, 0.021144], abs=1e-6
    )


@pytest.mark.parametrize("seed", [0, 1, 2])
def test_gradient_agrees_with_nudging(seed):
    x, y = made_up(rows=300, seed=seed)
    xb = add_bias_column((x - x.mean(0)) / x.std(0))
    w = np.random.default_rng(seed).normal(size=4)
    check = gradient_check(
        lambda v: log_loss_of_weights(xb, y, v), lambda v: log_loss_gradient(xb, y, v), w
    )
    assert check.ok, f"relative error {check.relative_error:.2e}"


def test_the_check_rejects_wrong_gradients():
    x, y = made_up(rows=300)
    xb = add_bias_column((x - x.mean(0)) / x.std(0))
    w = np.array([-1.0, 0.5, 0.2, -0.3])

    def loss(v):
        return log_loss_of_weights(xb, y, v)

    def without_the_n(v):  # forgets to divide by n
        return xb.T @ (sigmoid(xb @ v) - y)

    def with_the_sigmoid_slope(v):  # keeps the p (1 − p) that cancels
        p = sigmoid(xb @ v)
        return xb.T @ ((p - y) * p * (1 - p)) / len(y)

    assert not gradient_check(loss, without_the_n, w).ok
    assert not gradient_check(loss, with_the_sigmoid_slope, w).ok


# --- 4. the model against scikit-learn -------------------------------------------------------


@pytest.mark.parametrize("inputs", [1, 2, 3, 4])
def test_model_agrees_with_scikit_learn(inputs):
    x, y = made_up(inputs=inputs, seed=10 + inputs)
    ours = LogisticRegression(learning_rate=4.0, tolerance=1e-9).fit(x, y)
    ref = scikit_plain(x, y)
    assert ours.converged
    np.testing.assert_almost_equal(ours.bias, ref.intercept_[0], decimal=4)
    np.testing.assert_almost_equal(ours.weights, ref.coef_[0], decimal=4)
    np.testing.assert_allclose(ours.weights, ref.coef_[0], rtol=1e-4)
    np.testing.assert_almost_equal(ours.predict_proba(x), ref.predict_proba(x)[:, 1], decimal=6)
    np.testing.assert_array_equal(ours.predict(x), ref.predict(x))
    np.testing.assert_allclose(ours.decision_function(x), ref.decision_function(x), atol=1e-4)


def test_default_settings_match_to_four_decimals_on_the_four_orders():
    ours = LogisticRegression().fit(X4, Y4)  # learning rate 1, tolerance 1e-6
    ref = scikit_plain(X4, Y4)
    assert ours.converged
    np.testing.assert_almost_equal(ours.bias, ref.intercept_[0], decimal=4)
    np.testing.assert_almost_equal(ours.weights, ref.coef_[0], decimal=4)
    assert ours.bias == pytest.approx(-2.2705, abs=1e-4)
    assert ours.weights[0] == pytest.approx(1.8164, abs=1e-4)


def test_without_standardizing_on_small_inputs():
    x, y = made_up(inputs=2, seed=5)
    x = (x - x.mean(0)) / x.std(0) * np.array([1.0, 0.5])  # columns of similar size
    ours = LogisticRegression(learning_rate=4.0, tolerance=1e-9, standardize=False).fit(x, y)
    ref = scikit_plain(x, y)
    np.testing.assert_almost_equal(ours.weights, ref.coef_[0], decimal=4)
    assert ours.scaler is None


def test_scikit_learn_default_is_regularized():
    """Its default (alpha=1.0) gives other weights: the reason every comparison sets alpha=0."""
    x, y = made_up(rows=200, inputs=2, seed=3)
    plain = scikit_plain(x, y).coef_[0]
    default = ScikitLogisticRegression().fit(x, y).coef_[0]
    assert np.max(np.abs(plain - default)) > 1e-4


# --- 5. boundary, threshold, warnings, errors ------------------------------------------------


@pytest.mark.parametrize("threshold", [0.5, 0.2, 0.9])
def test_points_on_the_boundary_have_the_threshold_probability(threshold):
    x, y = made_up(inputs=2, seed=8)
    model = LogisticRegression(learning_rate=4.0).fit(x, y)
    first = np.array([-500.0, 0.0, 600.0, 2_000.0])
    second = model.decision_boundary(first, threshold)
    on_line = np.column_stack([first, second])
    np.testing.assert_allclose(model.predict_proba(on_line), threshold, atol=1e-12)


def test_the_boundary_of_the_four_orders_is_halfway():
    model = LogisticRegression().fit(X4, Y4)
    # One input: the boundary is the point where the score is 0, −bias ÷ weight.
    assert -model.bias / model.weights[0] == pytest.approx(1.25, abs=1e-5)
    assert model.predict([[1.2], [1.3]]).tolist() == [0, 1]


def test_predict_uses_strictly_above_and_any_threshold():
    model = LogisticRegression().fit(X4, Y4)
    p = model.predict_proba(X4)  # about 0.20, 0.39, 0.61, 0.80
    assert model.predict(X4).tolist() == [0, 0, 1, 1]
    assert model.predict(X4, threshold=0.3).tolist() == [0, 1, 1, 1]
    assert model.predict(X4, threshold=float(p[2])).tolist() == [0, 0, 0, 1]
    assert LogisticRegression(threshold=0.7).fit(X4, Y4).predict(X4).tolist() == [0, 0, 0, 1]


def test_separable_data_warns_and_the_weight_keeps_growing():
    y = np.array([0.0, 0.0, 1.0, 1.0])
    with pytest.warns(NotConvergedWarning, match="separates"):
        short = LogisticRegression(learning_rate=4.0, max_steps=1_000).fit(X4, y)
    with pytest.warns(NotConvergedWarning):
        long = LogisticRegression(learning_rate=4.0, max_steps=10_000).fit(X4, y)
    assert long.weights[0] > short.weights[0] + 5


def test_clear_errors():
    with pytest.raises(ValueError, match="0 or 1"):
        LogisticRegression().fit(X4, [0, 1, 2, 1])
    with pytest.raises(ValueError, match="all the same"):
        LogisticRegression().fit(X4, [1, 1, 1, 1])
    with pytest.raises(ValueError, match="NaN"):
        LogisticRegression().fit([[1.0], [np.nan], [2.0], [3.0]], [0, 1, 0, 1])
    with pytest.raises(RuntimeError):
        LogisticRegression().predict_proba(X4)
    with pytest.raises(ValueError, match="exactly two"):
        LogisticRegression().fit(X4, Y4).decision_boundary([1.0])
    with pytest.raises(ValueError):
        LogisticRegression(threshold=1.0)
