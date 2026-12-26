"""Tests for your task of 'Regularization: L1 and L2'.

Run: uv run pytest gym/075-regularization-l1-and-l2

What the tests check:
    1. ridge_fit() gives the page's three-order line (7.667, 1.667), equals scikit-learn's
       Ridge with alpha = n × λ, leaves the bias free (a huge price leaves the average), and
       solves a table with an exact copy of a column, which the plain formula cannot.
    2. soft_threshold() gives the page's values, on single numbers and on arrays.
    3. lasso_fit() gives the page's three-order weights (1.75, then exactly 0), equals
       scikit-learn's Lasso with alpha = λ ÷ 2, and sets useless columns to exactly 0.0.

Words used below:
    pytest        the tool that finds the functions whose names start with test_ and runs them;
                  a test fails when one of its assert lines is false
    assert        "this must be true": assert 2 + 2 == 4 passes, assert 2 + 2 == 5 fails
    scikit-learn  the well-known library of ready-made models, used here as the reference
    approx        pytest.approx: equal up to tiny rounding differences
"""

import numpy as np
import pytest
from sklearn.linear_model import Lasso, Ridge
from task import lasso_fit, ridge_fit, soft_threshold, standardize

X3 = np.array([[1.0], [2.0], [3.0]])  # the page's three orders, thousands of km
Y3 = np.array([8.0, 12.0, 13.0])  # their delivery days


def made_up(rows=400, seed=75):
    """Six standardized inputs: three that matter, three of pure noise."""
    rng = np.random.default_rng(seed)
    x = rng.normal(size=(rows, 6)) * np.array([3.0, 0.5, 10.0, 1.0, 1.0, 1.0])
    y = 5.0 + x[:, :3] @ np.array([1.0, -2.0, 0.3]) + rng.normal(size=rows)
    xs, _, _ = standardize(x)
    return xs, y


# --- gap 1: ridge in one formula -------------------------------------------------------------


def test_ridge_three_orders():
    bias, weights = ridge_fit(X3, Y3, 1 / 3)
    assert bias == pytest.approx(23 / 3)  # 7.667
    assert weights[0] == pytest.approx(5 / 3)  # 1.667: shrunk from 2.5


def test_ridge_equals_scikit_learn():
    x, y = made_up()
    for lam in (0.01, 0.3, 3.0):
        bias, weights = ridge_fit(x, y, lam)
        reference = Ridge(alpha=len(y) * lam).fit(x, y)  # their sum of squares = n × our MSE
        np.testing.assert_allclose(weights, reference.coef_, atol=1e-8)
        assert bias == pytest.approx(reference.intercept_, abs=1e-8)


def test_ridge_leaves_the_bias_free():
    x, y = made_up()
    bias, weights = ridge_fit(x, y, 1e6)  # a huge price: every weight near 0 ...
    assert np.abs(weights).max() < 1e-4
    assert bias == pytest.approx(y.mean(), abs=1e-6)  # ... but the bias is still the average


def test_ridge_solves_an_exact_copy():
    x, y = made_up()
    twins = np.column_stack([x[:, 0], x[:, 0], x[:, 1:]])  # column 0 twice
    _, weights = ridge_fit(twins, y, 0.01)
    assert np.isfinite(weights).all()
    assert weights[0] > 1.0  # the column matters (about 3 days per spread) ...
    assert weights[0] == pytest.approx(weights[1])  # ... and the twins share it equally


# --- gap 2: the soft threshold ---------------------------------------------------------------


def test_soft_threshold_values_of_the_page():
    assert float(soft_threshold(0.30, 0.1)) == pytest.approx(0.20)
    assert float(soft_threshold(-0.30, 0.1)) == pytest.approx(-0.20)
    assert float(soft_threshold(0.06, 0.1)) == 0.0
    assert float(soft_threshold(-0.06, 0.1)) == 0.0


def test_soft_threshold_on_an_array():
    out = soft_threshold(np.array([2.0, -0.5, 0.25, 0.0, -3.0]), 0.5)
    np.testing.assert_allclose(out, [1.5, 0.0, 0.0, 0.0, -2.5])


# --- gap 3: one coordinate update, inside lasso_fit ------------------------------------------


def test_lasso_three_orders():
    _, weights = lasso_fit(X3, Y3, 1.0)
    assert weights[0] == pytest.approx(1.75)  # S(5/3, 0.5) ÷ (2/3)
    _, weights = lasso_fit(X3, Y3, 4.0)
    assert weights[0] == 0.0  # the pull 5/3 is weaker than the price 4 ÷ 2


def test_lasso_equals_scikit_learn():
    x, y = made_up()
    for lam in (0.01, 0.1, 1.0):
        bias, weights = lasso_fit(x, y, lam)
        reference = Lasso(alpha=lam / 2, tol=1e-12, max_iter=100_000).fit(x, y)
        np.testing.assert_allclose(weights, reference.coef_, atol=1e-7)
        assert bias == pytest.approx(reference.intercept_, abs=1e-7)


def test_lasso_switches_useless_columns_off_exactly():
    x, y = made_up()
    _, weights = lasso_fit(x, y, 0.3)
    assert np.all(weights[3:] == 0.0)  # the three noise columns: exactly 0.0, not 1e-9
    assert np.all(weights[:3] != 0.0)  # the three that matter survive
