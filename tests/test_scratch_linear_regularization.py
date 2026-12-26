"""Tests for src/scratch/linear/regularization.py ('Regularization: L1 and L2').

Run: uv run pytest tests/test_scratch_linear_regularization.py

What the tests check, each against a reference:
    1. Ridge (all three methods: one formula, gradient descent, coordinate descent) equals
       scikit-learn's Ridge with alpha = n × λ: weights and bias to 1e-8 (gradient descent to
       1e-6), with and without standardizing; the bias pays no price.
    2. soft_threshold() gives the page's values.
    3. Lasso equals scikit-learn's Lasso with alpha = λ ÷ 2, and ElasticNet equals
       scikit-learn's ElasticNet with alpha = l1 ÷ 2 + l2 and l1_ratio = (l1 ÷ 2) ÷ alpha, to
       1e-8; the lasso's zeros are exactly 0.0, and plain gradient descent does not give them.
    4. lambda_max() is the smallest price with every weight 0, and regularization_path()
       equals scikit-learn's lasso_path and a ridge path built from scikit-learn's Ridge.
    5. information_criteria() follows its formula, and BIC charges more per weight than AIC.
    6. PenalizedLogisticRegression equals scikit-learn's LogisticRegression with
       alpha = n × l1 + 2 × n × l2 and l1_ratio = n × l1 ÷ alpha, to 1e-5, for L2, L1 and both;
       an L2 price gives separable data a finite weight.
    scikit-learn's three linear models scale their losses differently from ours (and from each
    other): the mapping of each price is written next to each comparison.

Words used below:
    pytest        the tool that finds the functions whose names start with test_ and runs them
    reference     a trusted library that computes the same thing: scikit-learn
    approx        pytest.approx: equal up to tiny rounding differences
"""

import warnings

import numpy as np
import pytest
from sklearn.linear_model import ElasticNet as ScikitElasticNet
from sklearn.linear_model import Lasso as ScikitLasso
from sklearn.linear_model import LogisticRegression as ScikitLogisticRegression
from sklearn.linear_model import Ridge as ScikitRidge
from sklearn.linear_model import lasso_path
from sklearn.preprocessing import StandardScaler

from scratch.linear.linear_regression import LinearRegression, add_bias_column
from scratch.linear.linear_regression_gd import NotConvergedWarning
from scratch.linear.regularization import (
    ElasticNet,
    Lasso,
    PenalizedLogisticRegression,
    Ridge,
    coordinate_descent,
    information_criteria,
    lambda_max,
    lasso_by_subgradient,
    regularization_path,
    ridge_loss,
    ridge_normal_equation,
    soft_threshold,
)

X3 = np.array([[1.0], [2.0], [3.0]])  # the page's three orders, thousands of km
Y3 = np.array([8.0, 12.0, 13.0])  # their delivery days


def made_up(rows=500, seed=75):
    """Six inputs of very different sizes: three that matter, three of pure noise."""
    rng = np.random.default_rng(seed)
    centre = np.array([600.0, 2.5, 25.0, 0.0, 10.0, -3.0])
    spread = np.array([600.0, 5.0, 8.0, 1.0, 0.1, 30.0])
    x = centre + rng.normal(size=(rows, 6)) * spread
    y = 4.0 + x[:, :3] @ np.array([0.006, 0.15, 0.3]) + rng.normal(scale=2.0, size=rows)
    return x, y


def scaled(x):
    """The inputs standardized with scikit-learn's StandardScaler (the same as ours)."""
    return StandardScaler().fit_transform(x)


# --- 1. Ridge ---------------------------------------------------------------------------------


def test_ridge_three_orders():
    w = ridge_normal_equation(add_bias_column(X3), Y3, 1 / 3)
    np.testing.assert_allclose(w, [23 / 3, 5 / 3])  # (7.667, 1.667)
    line = Ridge(1 / 3, standardize=False).fit(X3, Y3)
    assert line.bias == pytest.approx(23 / 3)
    assert ridge_loss(add_bias_column(X3), Y3, np.array([6.0, 2.5]), 1 / 3) == pytest.approx(
        0.5 + 6.25 / 3
    )


@pytest.mark.parametrize("lam", [0.001, 0.05, 1.0])
def test_ridge_equals_scikit_learn_raw(lam):
    x, y = made_up()
    reference = ScikitRidge(alpha=len(y) * lam).fit(x, y)  # their sum of squares = n × our MSE
    for method in ("solve", "cd"):
        line = Ridge(lam, method=method, standardize=False).fit(x, y)
        np.testing.assert_allclose(line.weights, reference.coef_, rtol=1e-7, atol=1e-10)
        assert line.bias == pytest.approx(reference.intercept_, abs=1e-7)


@pytest.mark.parametrize("lam", [0.001, 0.05, 1.0])
def test_ridge_equals_scikit_learn_standardized(lam):
    x, y = made_up()
    reference = ScikitRidge(alpha=len(y) * lam).fit(scaled(x), y)
    for method in ("solve", "gd", "cd"):
        line = Ridge(lam, method=method).fit(x, y)
        tolerance = 1e-6 if method == "gd" else 1e-8
        np.testing.assert_allclose(line.scaled_weights, reference.coef_, atol=tolerance)
        assert line.scaled_bias == pytest.approx(reference.intercept_, abs=tolerance)
        # The same line in the original units predicts the same as the scaled one.
        np.testing.assert_allclose(line.predict(x), reference.predict(scaled(x)), atol=1e-5)


def test_ridge_with_no_price_is_the_plain_line():
    x, y = made_up()
    plain = LinearRegression().fit(x, y)
    line = Ridge(0.0).fit(x, y)
    np.testing.assert_allclose(line.weights, plain.weights, rtol=1e-8)


def test_ridge_leaves_the_bias_free_and_solves_twins():
    x, y = made_up()
    line = Ridge(1e6).fit(x, y)
    assert np.abs(line.scaled_weights).max() < 1e-4
    assert line.bias == pytest.approx(y.mean(), abs=1e-3)
    twins = np.column_stack([x[:, 0], x[:, 0], x[:, 1:]])  # an exact copy of column 0
    shared = Ridge(0.01).fit(twins, y).scaled_weights
    assert np.isfinite(shared).all()
    assert shared[0] == pytest.approx(shared[1])  # L2 shares the weight between the twins


# --- 2. The soft threshold --------------------------------------------------------------------


def test_soft_threshold():
    assert soft_threshold(0.30, 0.1) == pytest.approx(0.20)
    assert soft_threshold(-0.30, 0.1) == pytest.approx(-0.20)
    assert soft_threshold(0.06, 0.1) == 0.0
    np.testing.assert_allclose(soft_threshold(np.array([2.0, -0.4, 0.0]), 0.5), [1.5, 0, 0])


# --- 3. Lasso and elastic net -----------------------------------------------------------------


def test_lasso_three_orders():
    assert Lasso(1.0, standardize=False).fit(X3, Y3).weights[0] == pytest.approx(1.75)
    assert Lasso(4.0, standardize=False).fit(X3, Y3).weights[0] == 0.0
    assert lambda_max(X3, Y3) == pytest.approx(10 / 3)  # 2 × ρ = 2 × 5/3


@pytest.mark.parametrize("lam", [0.001, 0.05, 0.5, 2.0])
def test_lasso_equals_scikit_learn(lam):
    x, y = made_up()
    xs = scaled(x)
    reference = ScikitLasso(alpha=lam / 2, tol=1e-12, max_iter=100_000).fit(xs, y)  # half MSE
    line = Lasso(lam).fit(x, y)
    np.testing.assert_allclose(line.scaled_weights, reference.coef_, atol=1e-8)
    assert line.scaled_bias == pytest.approx(reference.intercept_, abs=1e-8)
    assert np.array_equal(line.scaled_weights == 0, reference.coef_ == 0)  # the same zeros
    raw = Lasso(lam, standardize=False).fit(x, y)
    raw_reference = ScikitLasso(alpha=lam / 2, tol=1e-14, max_iter=1_000_000).fit(x, y)
    np.testing.assert_allclose(raw.weights, raw_reference.coef_, rtol=1e-6, atol=1e-9)


@pytest.mark.parametrize(("l1", "l2"), [(0.1, 0.1), (0.5, 0.01), (0.01, 1.0)])
def test_elastic_net_equals_scikit_learn(l1, l2):
    x, y = made_up()
    alpha = l1 / 2 + l2
    reference = ScikitElasticNet(
        alpha=alpha, l1_ratio=(l1 / 2) / alpha, tol=1e-12, max_iter=100_000
    ).fit(scaled(x), y)
    line = ElasticNet(l1, l2).fit(x, y)
    np.testing.assert_allclose(line.scaled_weights, reference.coef_, atol=1e-8)
    assert line.scaled_bias == pytest.approx(reference.intercept_, abs=1e-8)


def test_lasso_zeros_are_exact_but_subgradient_zeros_are_not():
    x, y = made_up()
    xs = scaled(x)
    line = Lasso(0.5).fit(x, y)
    assert np.all(line.scaled_weights[3:] == 0.0)  # the three noise columns: exactly 0.0
    assert np.all(line.scaled_weights[:3] != 0.0)
    _, rattling = lasso_by_subgradient(xs, y, 0.5, learning_rate=0.1, steps=2_000)
    np.testing.assert_allclose(rattling[:3], line.scaled_weights[:3], atol=0.05)
    assert np.all(rattling[3:] != 0.0)  # near zero, never exactly zero
    assert np.abs(rattling[3:]).max() < 0.1


def test_lasso_picks_one_twin_and_ridge_shares():
    rng = np.random.default_rng(1)
    x, y = made_up()
    twin = x[:, 0] + rng.normal(scale=30.0, size=len(y))  # almost the same column (r 0.999)
    both = np.column_stack([x[:, 0], twin, x[:, 1:3]])
    lasso = Lasso(0.5).fit(both, y).scaled_weights
    assert (lasso[0] == 0.0) != (lasso[1] == 0.0)  # exactly one of the twins is switched off
    ridge = Ridge(0.5).fit(both, y).scaled_weights
    assert ridge[0] == pytest.approx(ridge[1], rel=0.02)  # ridge shares between the twins


def test_coordinate_descent_warns_when_out_of_sweeps():
    x, y = made_up()
    with pytest.warns(NotConvergedWarning):
        coordinate_descent(scaled(x), y, 0.0, 0.0, max_sweeps=1)


# --- 4. The path ------------------------------------------------------------------------------


def test_lambda_max_is_where_every_weight_becomes_zero():
    x, y = made_up()
    top = lambda_max(scaled(x), y)
    assert np.all(Lasso(top).fit(x, y).scaled_weights == 0.0)
    assert np.any(Lasso(0.99 * top).fit(x, y).scaled_weights != 0.0)


def test_lasso_path_equals_scikit_learn():
    x, y = made_up()
    xs = scaled(x)
    grid = lambda_max(xs, y) * np.logspace(0, -3, 12)
    lambdas, weights = regularization_path(x, y, grid)
    _, coefs, _ = lasso_path(xs, y - y.mean(), alphas=lambdas / 2, tol=1e-12, max_iter=100_000)
    np.testing.assert_allclose(weights, coefs.T, atol=1e-8)
    assert np.all(np.diff(lambdas) < 0)  # largest price first
    assert np.all(weights[0] == 0.0)  # at λ_max every weight is 0


def test_ridge_path_equals_scikit_learn():
    x, y = made_up()
    xs = scaled(x)
    lambdas, weights = regularization_path(x, y, [1.0, 0.1, 0.01], mix=0.0)
    for lam, row in zip(lambdas, weights, strict=True):
        np.testing.assert_allclose(row, ScikitRidge(alpha=len(y) * lam).fit(xs, y).coef_, atol=1e-8)


# --- 5. AIC and BIC ---------------------------------------------------------------------------


def test_information_criteria():
    y = np.array([1.0, 2.0, 3.0, 4.0])
    prediction = np.array([1.5, 2.0, 2.5, 4.0])  # errors 0.5, 0, 0.5, 0: RSS 0.5
    aic, bic = information_criteria(y, prediction, 2)
    assert aic == pytest.approx(4 * np.log(0.5 / 4) + 4)
    assert bic == pytest.approx(4 * np.log(0.5 / 4) + np.log(4) * 2)
    aic3, bic3 = information_criteria(y, prediction, 3)
    assert aic3 - aic == pytest.approx(2)  # one more weight costs 2 in AIC ...
    assert bic3 - bic == pytest.approx(np.log(4))  # ... and ln(n) in BIC


# --- 6. Logistic regression with a price ------------------------------------------------------


def made_up_labels(rows=600, seed=73):
    """Inputs of very different sizes and labels drawn from a known model; two are noise."""
    rng = np.random.default_rng(seed)
    x = np.array([600.0, 2.5, 25.0, 0.0, 5.0]) + rng.normal(size=(rows, 5)) * np.array(
        [600.0, 5.0, 8.0, 1.0, 2.0]
    )
    p = 1.0 / (1.0 + np.exp(-(-2.0 + x[:, :3] @ np.array([0.001, 0.1, -0.05]))))
    return x, (rng.random(rows) < p).astype(float)


@pytest.mark.parametrize(("l1", "l2"), [(0.0, 0.01), (0.01, 0.0), (0.005, 0.005)])
def test_penalized_logistic_equals_scikit_learn(l1, l2):
    x, y = made_up_labels()
    n = len(y)
    alpha = n * l1 + 2 * n * l2  # their price is divided by n, and the L2 part halved
    reference = ScikitLogisticRegression(
        alpha=alpha, l1_ratio=n * l1 / alpha, tol=1e-12, max_iter=100_000
    ).fit(scaled(x), y)
    model = PenalizedLogisticRegression(l1=l1, l2=l2, tolerance=1e-10).fit(x, y)
    np.testing.assert_allclose(model.scaled_weights, reference.coef_[0], atol=1e-5)
    assert model.scaled_bias == pytest.approx(reference.intercept_[0], abs=1e-5)
    np.testing.assert_allclose(
        model.predict_proba(x), reference.predict_proba(scaled(x))[:, 1], atol=1e-5
    )
    if l1 > 0:  # the L1 price switches weights off exactly, in both
        assert np.array_equal(model.scaled_weights == 0, reference.coef_[0] == 0)


def test_l2_price_gives_separable_data_a_finite_weight():
    x = np.array([[0.5], [1.0], [1.5], [2.0]])
    y = np.array([0.0, 0.0, 1.0, 1.0])  # a line at 1.25 separates them perfectly
    with warnings.catch_warnings():
        warnings.simplefilter("error")  # any NotConvergedWarning fails the test
        model = PenalizedLogisticRegression(l2=0.01, standardize=False).fit(x, y)
    reference = ScikitLogisticRegression(alpha=2 * 4 * 0.01, tol=1e-12).fit(x, y)
    assert model.weights[0] == pytest.approx(reference.coef_[0, 0], abs=1e-5)
    assert 1 < model.weights[0] < 20  # finite: the price gave the loss a bottom
