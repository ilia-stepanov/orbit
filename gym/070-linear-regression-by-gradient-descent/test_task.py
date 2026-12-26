"""Tests for your task of 'Linear regression by gradient descent'.

Run: uv run pytest gym/070-linear-regression-by-gradient-descent

What the tests check:
    1. mse_gradient() gives the page's (−2, −4.667), is zero at the bottom of the bowl, and
       agrees with the gradient measured by nudging (gradient_check of 'Slopes: the derivative').
    2. Standardizer.fit() and transform() agree with scikit-learn's StandardScaler, and scale
       the test rows with the TRAINING numbers.
    3. to_original_units() turns the page's scaled line 11 + 2.0412 z back into 6 + 2.5 x.
    4. fit_line() lands on the three orders' line in one step, and agrees with scikit-learn's
       LinearRegression to four decimal places on made-up data with very different columns;
       without scaling, the same walk does not get there.

Words used below:
    pytest        the tool that finds the functions whose names start with test_ and runs them;
                  a test fails when one of its assert lines is false
    assert        "this must be true": assert 2 + 2 == 4 passes, assert 2 + 2 == 5 fails
    scikit-learn  the well-known library of ready-made models, used here as the reference
    approx        pytest.approx: equal up to tiny rounding differences
"""

import numpy as np
import pytest
from sklearn.linear_model import LinearRegression
from sklearn.preprocessing import StandardScaler
from task import Standardizer, add_bias_column, fit_line, largest_rate, mse_gradient, mse_loss

from scratch.numbers.derivatives import gradient_check

X3 = np.array([[1.0], [2.0], [3.0]])  # the page's three orders, in thousands of km
Y3 = np.array([8.0, 12.0, 13.0])  # their delivery days


def made_up(rows=400, seed=70):
    """Inputs of very different sizes (like km, kg and days) on a known line plus noise."""
    rng = np.random.default_rng(seed)
    x = np.array([600.0, 2.5, 25.0]) + rng.normal(size=(rows, 3)) * np.array([600.0, 5.0, 8.0])
    y = 9.0 + x @ np.array([0.0067, 0.14, 0.26]) + rng.normal(scale=3.0, size=rows)
    return x, y


# --- gap 1: the gradient --------------------------------------------------------------------


def test_gradient_of_the_worked_example():
    xb = add_bias_column(X3)
    assert mse_gradient(xb, Y3, np.array([6.0, 2.0])) == pytest.approx([-2.0, -14 / 3])
    assert mse_gradient(xb, Y3, np.array([6.0, 2.5])) == pytest.approx([0, 0], abs=1e-12), (
        "at the bottom of the bowl (the closed formula's line) every slope is zero"
    )


def test_gradient_agrees_with_nudging():
    x, y = made_up(rows=100)
    xb = add_bias_column((x - x.mean(0)) / x.std(0))
    w = np.array([1.0, -2.0, 0.5, 3.0])
    check = gradient_check(lambda v: mse_loss(xb, y, v), lambda v: mse_gradient(xb, y, v), w)
    assert check.ok, f"relative error {check.relative_error:.2e}: check the 2 / n and the signs"


# --- gaps 2 and 3: standardizing ---------------------------------------------------------


def test_fit_learns_average_and_spread_like_scikit_learn():
    x, _ = made_up()
    ours = Standardizer().fit(x)
    ref = StandardScaler().fit(x)
    np.testing.assert_allclose(ours.mean, ref.mean_, rtol=1e-12)
    np.testing.assert_allclose(ours.scale, ref.scale_, rtol=1e-12)


def test_transform_uses_the_training_numbers():
    x, _ = made_up()
    x_test, _ = made_up(rows=50, seed=7)
    ours = Standardizer().fit(x)
    np.testing.assert_allclose(ours.transform(x), StandardScaler().fit_transform(x), atol=1e-12)
    np.testing.assert_allclose(
        ours.transform(x_test), StandardScaler().fit(x).transform(x_test), atol=1e-12
    )


# --- gap 4: back to the original units ------------------------------------------------------


def test_back_to_original_units():
    scaler = Standardizer().fit(X3)
    bias, weights = scaler.to_original_units(11.0, np.array([2.5 * np.sqrt(2 / 3)]))
    assert bias == pytest.approx(6.0), "b = b' − Σ w_j × mean_j"
    assert weights == pytest.approx([2.5]), "w_j = w'_j ÷ scale_j"


# --- everything together --------------------------------------------------------------------


def test_three_orders_in_one_step():
    bias, weights, descent = fit_line(X3, Y3, learning_rate=0.5)
    assert descent.steps == 1, "standardized, the three orders' bowl is round: one step at 0.5"
    assert bias == pytest.approx(6.0)
    assert weights == pytest.approx([2.5])


@pytest.mark.parametrize("rate", [0.1, 0.5])
def test_agrees_with_scikit_learn_to_four_decimals(rate):
    x, y = made_up()
    bias, weights, descent = fit_line(x, y, learning_rate=rate)
    ref = LinearRegression().fit(x, y)
    assert descent.stopped_because == "gradient"
    np.testing.assert_almost_equal(bias, ref.intercept_, decimal=4)
    np.testing.assert_array_almost_equal(weights, ref.coef_, decimal=4)


def test_without_scaling_the_walk_does_not_get_there():
    x, y = made_up()
    rate = 0.99 * largest_rate(add_bias_column(x))
    bias, _, descent = fit_line(x, y, rate, standardize=False)
    assert descent.stopped_because == "max_steps", "the stretched bowl: 10,000 steps crawl"
    assert abs(bias - LinearRegression().fit(x, y).intercept_) > 1.0
