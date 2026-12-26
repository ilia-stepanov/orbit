"""Tests for your task of 'Linear regression in one formula'.

Run: uv run pytest gym/069-linear-regression-in-one-formula

What the tests check:
    1. add_bias_column() puts a column of ones in front.
    2. fit() finds the page's line (bias 6, weight 2.5) and agrees with scikit-learn's
       LinearRegression to 8 decimal places on made-up data with one and with three inputs.
    3. predict() gives one prediction per row, the same as scikit-learn's.
    4. mean_squared_error() gives the page's 0.5 and agrees with scikit-learn.
    5. The errors of the fitted line add up to 0 and are at a right angle to every input
       column: what the normal equation says.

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
from sklearn.metrics import mean_squared_error as sk_mse
from task import LinearLine, add_bias_column, mean_squared_error


def made_up(rows=300, columns=3, seed=69):
    """Inputs of different sizes (like km, kg and days) and answers on a line plus noise."""
    rng = np.random.default_rng(seed)
    x = rng.normal(size=(rows, columns)) * np.array([600.0, 5.0, 8.0])[:columns]
    y = 9.0 + x @ np.array([0.0067, 0.14, 0.26])[:columns] + rng.normal(scale=3.0, size=rows)
    return x, y


# --- gap 1: the column of ones -------------------------------------------------------------


def test_bias_column_is_ones_in_front():
    out = add_bias_column(np.array([[2.0], [5.0]]))
    assert out.tolist() == [[1.0, 2.0], [1.0, 5.0]], "a column of ones, then the inputs"


# --- gap 2: the normal equation --------------------------------------------------------------


def test_fit_finds_the_line_of_the_page():
    line = LinearLine().fit(np.array([[1.0], [2.0], [3.0]]), np.array([8.0, 12.0, 13.0]))
    assert line.bias == pytest.approx(6.0), "bias: days at 0 km"
    assert line.weights == pytest.approx([2.5]), "weight: days per thousand km"


@pytest.mark.parametrize("columns", [1, 3])
def test_fit_agrees_with_scikit_learn(columns):
    x, y = made_up(columns=columns)
    ours = LinearLine().fit(x, y)
    ref = LinearRegression().fit(x, y)
    np.testing.assert_almost_equal(ours.bias, ref.intercept_, decimal=8)
    np.testing.assert_array_almost_equal(ours.weights, ref.coef_, decimal=8)


# --- gap 3: predictions ---------------------------------------------------------------------


def test_predict_gives_one_number_per_row():
    line = LinearLine().fit(np.array([[1.0], [2.0], [3.0]]), np.array([8.0, 12.0, 13.0]))
    assert line.predict(np.array([[1.0], [2.0], [3.0]])) == pytest.approx([8.5, 11.0, 13.5])
    assert line.predict(np.array([[0.0]])) == pytest.approx([6.0]), "at 0 km: the bias"


def test_predict_agrees_with_scikit_learn():
    x, y = made_up()
    x_new, _ = made_up(rows=40, seed=7)
    ours = LinearLine().fit(x, y).predict(x_new)
    np.testing.assert_array_almost_equal(ours, LinearRegression().fit(x, y).predict(x_new), 8)


# --- gap 4: the mean squared error ---------------------------------------------------------


def test_mse_of_the_page():
    assert mean_squared_error(np.array([8, 12, 13]), np.array([8.5, 11, 13.5])) == pytest.approx(
        0.5
    )


def test_mse_agrees_with_scikit_learn():
    rng = np.random.default_rng(3)
    a, b = rng.normal(size=100), rng.normal(size=100)
    assert mean_squared_error(a, b) == pytest.approx(sk_mse(a, b))


# --- what the normal equation means -----------------------------------------------------------


def test_errors_add_up_to_zero_and_are_at_right_angles_to_the_inputs():
    x, y = made_up()
    line = LinearLine().fit(x, y)
    errors = y - line.predict(x)
    assert abs(errors.sum()) < 1e-6, "the column of ones: the errors add up to 0"
    assert np.abs(x.T @ errors).max() < 1e-4, "every input column: dot product 0"
