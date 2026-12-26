"""Tests for scratch.linear.linear_regression_gd: the line found by gradient descent.

The references:
    - scikit-learn's LinearRegression (1.10: it centers the columns and calls SciPy's lstsq)
      and our closed formula (LinearRegression of linear_regression.py): after standardizing
      and walking downhill, the bias and the weights in the original units must agree with
      both to four decimal places, as the plan of the iteration promises (on these data they
      agree far better, which the tests also check with a relative tolerance).
    - scikit-learn's StandardScaler: our Standardizer must learn the same averages and spreads
      and give the same scaled values.
    - the gradient measured by nudging (gradient_check() of 'Slopes: the derivative'): the
      formula (2 / n) Xᵀ (X w − y) must agree with it, and with the slow loop that reads the
      formula out loud.
No database, no graphics card: made-up data and the page's three orders.
"""

import warnings

import numpy as np
import pytest
from sklearn.linear_model import LinearRegression as SkLinearRegression
from sklearn.preprocessing import StandardScaler

from scratch.linear.linear_regression import LinearRegression, add_bias_column
from scratch.linear.linear_regression_gd import (
    LinearRegressionGD,
    NotConvergedWarning,
    Standardizer,
    largest_stable_learning_rate,
    mse_gradient,
    mse_gradient_loop,
    mse_loss,
    steepness,
)
from scratch.numbers.derivatives import gradient_check

DECIMALS = 4  # the agreement the plan promises: 4 digits after the decimal point

X3 = np.array([[1.0], [2.0], [3.0]])  # the page's three orders: thousands of km
Y3 = np.array([8.0, 12.0, 13.0])  # and their delivery days


def made_up_data(rows: int = 500, columns: int = 3, seed: int = 70):
    """Inputs of very different sizes (like km, kg and days) on a known line plus noise."""
    rng = np.random.default_rng(seed)
    sizes = np.array([600.0, 5.0, 8.0, 1.0])[:columns]
    centres = np.array([600.0, 2.5, 25.0, 0.0])[:columns]
    x = centres + rng.normal(size=(rows, columns)) * sizes
    true_weights = np.array([0.0067, 0.14, 0.26, -1.5])[:columns]
    y = 9.0 + x @ true_weights + rng.normal(scale=3.0, size=rows)
    return x, y


# --- the loss and its gradient -----------------------------------------------------------


def test_loss_and_gradient_of_the_worked_example():
    xb = add_bias_column(X3)
    w = np.array([6.0, 2.0])
    assert mse_loss(xb, Y3, w) == pytest.approx(5 / 3)  # errors 0, -2, -1
    assert mse_gradient(xb, Y3, w) == pytest.approx([-2.0, -14 / 3])
    # At the closed formula's line, the bottom of the bowl, every slope is zero.
    assert mse_gradient(xb, Y3, np.array([6.0, 2.5])) == pytest.approx([0.0, 0.0], abs=1e-12)


def test_vectorized_gradient_equals_the_loop():
    x, y = made_up_data(rows=60)
    xb = add_bias_column(x)
    w = np.array([1.0, 0.01, -0.2, 0.3])
    np.testing.assert_allclose(mse_gradient(xb, y, w), mse_gradient_loop(xb, y, w), rtol=1e-12)


@pytest.mark.parametrize("seed", [1, 2, 3])
def test_gradient_formula_passes_the_gradient_check(seed):
    x, y = made_up_data(rows=200, seed=seed)
    xb = add_bias_column(Standardizer().fit_transform(x))
    w = np.random.default_rng(seed).normal(size=xb.shape[1])
    check = gradient_check(lambda v: mse_loss(xb, y, v), lambda v: mse_gradient(xb, y, v), w)
    assert check.ok, f"relative error {check.relative_error:.2e}"
    # A gradient without the factor 2 is a classic slip: the check must catch it.
    wrong = gradient_check(lambda v: mse_loss(xb, y, v), lambda v: mse_gradient(xb, y, v) / 2, w)
    assert not wrong.ok


# --- standardizing -----------------------------------------------------------------------


def test_standardizer_agrees_with_scikit_learn():
    x, _ = made_up_data()
    x_test, _ = made_up_data(rows=50, seed=7)
    ours = Standardizer().fit(x)
    ref = StandardScaler().fit(x)
    np.testing.assert_allclose(ours.mean, ref.mean_, rtol=1e-12)
    np.testing.assert_allclose(ours.scale, ref.scale_, rtol=1e-12)
    # The test rows are scaled with the TRAINING numbers, by both.
    np.testing.assert_allclose(ours.transform(x_test), ref.transform(x_test), rtol=1e-10)
    z = ours.transform(x)
    np.testing.assert_allclose(z.mean(axis=0), 0.0, atol=1e-12)
    np.testing.assert_allclose(z.std(axis=0), 1.0, rtol=1e-12)


def test_constant_column_is_left_as_it_is():
    x = np.array([[1.0, 5.0], [2.0, 5.0], [3.0, 5.0]])
    ours = Standardizer().fit(x)
    assert ours.scale[1] == 1.0  # spread 0: scale 1, as StandardScaler
    np.testing.assert_allclose(ours.scale, StandardScaler().fit(x).scale_)


def test_back_to_original_units_on_the_worked_example():
    scaler = Standardizer().fit(X3)
    assert scaler.mean == pytest.approx([2.0])
    assert scaler.scale == pytest.approx([np.sqrt(2 / 3)])
    bias, weights = scaler.to_original_units(11.0, np.array([np.sqrt(2 / 3) * 2.5]))
    assert bias == pytest.approx(6.0)
    assert weights == pytest.approx([2.5])


def test_three_standardized_orders_need_one_step():
    # Standardized, the bowl of the three orders is perfectly round (steepness 1 both ways),
    # so the learning rate 0.5 lands on the bottom in one step, as in 'Gradient descent by hand'.
    line = LinearRegressionGD(learning_rate=0.5).fit(X3, Y3)
    assert line.steps == 1 and line.converged
    assert line.bias == pytest.approx(6.0)
    assert line.weights == pytest.approx([2.5])


# --- the line against scikit-learn and the closed formula ---------------------------------


@pytest.mark.parametrize("columns", [1, 2, 3, 4])
def test_weights_agree_with_scikit_learn_and_the_closed_formula(columns):
    x, y = made_up_data(columns=columns)
    ours = LinearRegressionGD(learning_rate=0.3).fit(x, y)
    assert ours.converged
    for ref_bias, ref_weights in [
        (SkLinearRegression().fit(x, y).intercept_, SkLinearRegression().fit(x, y).coef_),
        (LinearRegression().fit(x, y).bias, LinearRegression().fit(x, y).weights),
    ]:
        np.testing.assert_almost_equal(ours.bias, ref_bias, decimal=DECIMALS)
        np.testing.assert_array_almost_equal(ours.weights, ref_weights, decimal=DECIMALS)
        # Four decimals say little about a weight of 0.0067; check the digits as well.
        np.testing.assert_allclose(ours.weights, ref_weights, rtol=1e-5)
    x_new, _ = made_up_data(rows=40, columns=columns, seed=8)
    sk = SkLinearRegression().fit(x, y)
    np.testing.assert_array_almost_equal(ours.predict(x_new), sk.predict(x_new), DECIMALS)


def test_a_smaller_tolerance_gives_more_digits():
    x, y = made_up_data()
    ref = LinearRegression().fit(x, y)
    loose = LinearRegressionGD(learning_rate=0.3, tolerance=1e-2).fit(x, y)
    tight = LinearRegressionGD(learning_rate=0.3, tolerance=1e-10).fit(x, y)
    assert tight.steps > loose.steps
    assert abs(tight.bias - ref.bias) < abs(loose.bias - ref.bias)
    assert abs(tight.bias - ref.bias) < 1e-9


# --- without scaling: the stretched bowl --------------------------------------------------


def test_raw_columns_do_not_converge_and_warn():
    x, y = made_up_data()
    limit = largest_stable_learning_rate(add_bias_column(x))
    # Just below the limit the walk is stable but crawls: 10,000 steps are not enough.
    with pytest.warns(NotConvergedWarning, match="max_steps"):
        crawl = LinearRegressionGD(learning_rate=0.9 * limit, standardize=False).fit(x, y)
    assert crawl.stopped_because == "max_steps"
    assert abs(crawl.bias - LinearRegression().fit(x, y).bias) > 1.0
    # Just above it the walk flies away, and the warning names the limit.
    with pytest.warns(NotConvergedWarning, match="lower the learning rate"):
        wild = LinearRegressionGD(learning_rate=1.1 * limit, standardize=False).fit(x, y)
    assert wild.stopped_because == "diverged"


def test_the_predicted_limit_separates_stable_from_diverging():
    x, y = made_up_data()
    for standardize in (False, True):
        table = Standardizer().fit_transform(x) if standardize else x
        limit = largest_stable_learning_rate(add_bias_column(table))
        kwargs = {"max_steps": 3000, "standardize": standardize}
        with pytest.warns(NotConvergedWarning):
            above = LinearRegressionGD(learning_rate=1.05 * limit, **kwargs).fit(x, y)
        assert above.stopped_because == "diverged"
        with warnings.catch_warnings():  # running out of steps is fine here
            warnings.simplefilter("ignore", NotConvergedWarning)
            below = LinearRegressionGD(learning_rate=0.95 * limit, **kwargs).fit(x, y)
        assert below.stopped_because != "diverged"


def test_standardizing_makes_the_bowl_almost_round():
    x, _ = made_up_data()
    steep_raw, flat_raw = steepness(add_bias_column(x))
    steep_std, flat_std = steepness(add_bias_column(Standardizer().fit_transform(x)))
    assert steep_raw / flat_raw > 1e5  # a long, narrow valley
    assert steep_std / flat_std < 1.5  # nearly round
    assert largest_stable_learning_rate(add_bias_column(x)) == pytest.approx(1 / steep_raw)
