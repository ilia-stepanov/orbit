"""Tests for scratch.linear.linear_regression: our closed-form line against scikit-learn.

The same made-up data goes into our LinearRegression and into scikit-learn's
LinearRegression (scikit-learn 1.10: it centers the columns and calls SciPy's lstsq). The
bias and the weights must agree to 8 decimal places, the predictions too, and our mean
squared error must equal scikit-learn's mean_squared_error. No database, no graphics card.
"""

import numpy as np
import pytest
from sklearn.linear_model import LinearRegression as SkLinearRegression
from sklearn.metrics import mean_squared_error as sk_mse

from scratch.linear.linear_regression import (
    LinearRegression,
    add_bias_column,
    condition_number,
    least_squares,
    mean_squared_error,
    normal_equation,
    root_mean_squared_error,
)

DECIMALS = 8  # the agreement the page promises: 8 digits after the decimal point


def made_up_data(rows: int = 500, columns: int = 4, seed: int = 69):
    """Inputs of different sizes (like km and kg) and answers on a known line plus noise."""
    rng = np.random.default_rng(seed)
    x = rng.normal(size=(rows, columns)) * np.array([600.0, 5.0, 8.0, 1.0][:columns])
    true_weights = np.array([0.0067, 0.14, 0.26, -1.5][:columns])
    y = 9.0 + x @ true_weights + rng.normal(scale=3.0, size=rows)
    return x, y


def test_the_worked_example_of_the_page():
    line = LinearRegression().fit([1.0, 2.0, 3.0], [8.0, 12.0, 13.0])
    assert line.bias == pytest.approx(6.0)
    assert line.weights == pytest.approx([2.5])
    assert line.predict([[1.0], [2.0], [3.0]]) == pytest.approx([8.5, 11.0, 13.5])
    assert mean_squared_error([8, 12, 13], [8.5, 11, 13.5]) == pytest.approx(0.5)


@pytest.mark.parametrize("method", ["solve", "lstsq"])
@pytest.mark.parametrize("columns", [1, 2, 4])
def test_weights_agree_with_scikit_learn(method, columns):
    x, y = made_up_data(columns=columns)
    ours = LinearRegression(method=method).fit(x, y)
    ref = SkLinearRegression().fit(x, y)
    np.testing.assert_almost_equal(ours.bias, ref.intercept_, decimal=DECIMALS)
    np.testing.assert_array_almost_equal(ours.weights, ref.coef_, decimal=DECIMALS)
    x_new, _ = made_up_data(rows=50, columns=columns, seed=7)
    np.testing.assert_array_almost_equal(ours.predict(x_new), ref.predict(x_new), decimal=DECIMALS)


def test_mse_agrees_with_scikit_learn():
    x, y = made_up_data()
    pred = LinearRegression().fit(x, y).predict(x)
    assert mean_squared_error(y, pred) == pytest.approx(sk_mse(y, pred), rel=1e-12)
    assert root_mean_squared_error(y, pred) == pytest.approx(np.sqrt(sk_mse(y, pred)))


def test_the_errors_are_at_right_angles_to_every_column():
    # The normal equation says Xᵀ (y - X w) = 0: the errors add up to 0 (bias column) and
    # have a dot product of 0 with every input column.
    x, y = made_up_data()
    xb = add_bias_column(x)
    errors = y - xb @ normal_equation(xb, y)
    np.testing.assert_allclose(xb.T @ errors, 0.0, atol=1e-6)


def test_bias_column_is_ones_in_front():
    assert add_bias_column([[2.0], [5.0]]).tolist() == [[1.0, 2.0], [1.0, 5.0]]
    assert add_bias_column([2.0, 5.0]).shape == (2, 2), "a 1-D list is one input column"


def test_an_exact_copy_of_a_column_lstsq_agrees_with_scikit_learn():
    # The second column is the first one times 2: Xᵀ X has no single solution. lstsq (and
    # scikit-learn, which also uses lstsq) give the solution with the smallest weights.
    rng = np.random.default_rng(1)
    first = rng.normal(size=200)
    x = np.column_stack([first, 2 * first])
    y = 1.0 + 3.0 * first + rng.normal(scale=0.1, size=200)
    ours = LinearRegression(method="lstsq").fit(x, y)
    ref = SkLinearRegression().fit(x, y)
    np.testing.assert_array_almost_equal(ours.weights, ref.coef_, decimal=DECIMALS)
    np.testing.assert_almost_equal(ours.bias, ref.intercept_, decimal=DECIMALS)
    # every split with w1 + 2 w2 = 3 fits equally well; the smallest one is (0.6, 1.2)
    assert ours.weights == pytest.approx([0.6, 1.2], abs=0.01)


def test_least_squares_equals_normal_equation_on_healthy_data():
    x, y = made_up_data()
    xb = add_bias_column(x)
    np.testing.assert_allclose(normal_equation(xb, y), least_squares(xb, y), rtol=1e-9)


def test_condition_number_of_gram_is_the_square():
    x, _ = made_up_data()
    xb = add_bias_column(x)
    assert condition_number(xb.T @ xb) == pytest.approx(condition_number(xb) ** 2, rel=1e-6)
    assert condition_number(np.eye(3)) == pytest.approx(1.0)


def test_bad_input_is_refused():
    with pytest.raises(ValueError, match="rows of inputs"):
        LinearRegression().fit([[1.0], [2.0]], [1.0, 2.0, 3.0])
    with pytest.raises(ValueError, match="NaN"):
        LinearRegression().fit([[1.0], [np.nan], [3.0]], [1.0, 2.0, 3.0])
    with pytest.raises(RuntimeError, match="fit"):
        LinearRegression().predict([[1.0]])
    with pytest.raises(ValueError, match="method"):
        LinearRegression(method="inverse")
