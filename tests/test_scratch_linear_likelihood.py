"""Tests for src/scratch/linear/likelihood.py ('Likelihood and priors').

Run: uv run pytest tests/test_scratch_linear_likelihood.py

What the tests check, each against a reference:
    1. bernoulli_log_likelihood() equals the sum of SciPy's bernoulli.logpmf, and −n × the
       log loss of scikit-learn and of 'Logistic regression by hand'; the likelihood of the
       four orders of 'What the weights mean' is 0.0956.
    2. coin_mle() is the peak of SciPy's binom.pmf; binomial_log_pmf() equals binom.logpmf.
    3. beta_log_pdf(), beta_mean() and beta_variance() equal SciPy's beta; the posterior
       Beta(a + heads, b + tails) equals prior × likelihood scaled to area 1 on a fine grid;
       beta_mode() is the peak of that curve; the page's coin numbers (7/11, 8/13).
    4. gaussian_log_likelihood() equals the sum of SciPy's norm.logpdf; its best weights are the
       least-squares line of scikit-learn, and its best σ is the RMSE.
    5. gaussian_log_prior() and laplace_log_prior() equal SciPy's norm and laplace logpdf; the
       negative log-posterior × 2σ² ÷ n equals the ridge (or lasso) loss plus a constant.
    6. linear_map(), found by walking downhill on −ln(posterior), equals our Ridge with
       λ = σ² ÷ (n τ²) and scikit-learn's Ridge with alpha = σ² ÷ τ², to 1e-8; the Laplace
       MAP is our Lasso with λ = 2σ² ÷ (n b), checked by nudging each weight.
    7. logistic_map() equals scikit-learn's LogisticRegression(alpha = 1 ÷ τ²) and our
       PenalizedLogisticRegression(l2 = 1 ÷ (2 n τ²)), to 1e-5, also on separable data.

Words used below:
    pytest        the tool that finds the functions whose names start with test_ and runs them
    reference     a trusted library that computes the same thing: SciPy, scikit-learn
    approx        pytest.approx: equal up to tiny rounding differences
    logpdf        SciPy's ln of a density (for numbers that can take any value); logpmf, of a
                  probability (for counts)
"""

import math

import numpy as np
import pytest
from scipy import stats
from sklearn.linear_model import LinearRegression as ScikitLinearRegression
from sklearn.linear_model import LogisticRegression as ScikitLogisticRegression
from sklearn.linear_model import Ridge as ScikitRidge
from sklearn.metrics import log_loss as scikit_log_loss

from scratch.linear.likelihood import (
    bernoulli_likelihood,
    bernoulli_log_likelihood,
    beta_log_pdf,
    beta_mean,
    beta_mode,
    beta_posterior,
    beta_variance,
    binomial_log_pmf,
    coin_estimates,
    coin_mle,
    gaussian_log_likelihood,
    gaussian_log_prior,
    laplace_log_prior,
    lasso_lambda_from_prior,
    linear_map,
    linear_negative_log_posterior,
    logistic_map,
    logistic_negative_log_posterior,
    noise_sigma_mle,
    prior_tau_from_ridge_lambda,
    ridge_lambda_from_prior,
)
from scratch.linear.linear_regression import add_bias_column
from scratch.linear.logistic_regression import log_loss
from scratch.linear.regularization import Lasso, PenalizedLogisticRegression, Ridge, ridge_loss

GRID = np.linspace(0.0005, 0.9995, 2_000)  # chances of heads, for checks on a grid


def made_up(rows=400, seed=76):
    """Three standardized inputs and a noisy straight line (noise spread 2)."""
    rng = np.random.default_rng(seed)
    x = rng.normal(size=(rows, 3))
    x = (x - x.mean(axis=0)) / x.std(axis=0)
    y = 5.0 + x @ np.array([1.0, -2.0, 0.3]) + rng.normal(scale=2.0, size=rows)
    return x, y


def made_up_labels(rows=400, seed=76):
    """Two standardized inputs and yes/no labels drawn from a logistic model."""
    rng = np.random.default_rng(seed)
    x = rng.normal(size=(rows, 2))
    p = 1.0 / (1.0 + np.exp(-(-0.5 + x @ np.array([1.5, -0.7]))))
    return x, (rng.random(rows) < p).astype(float)


# --- 1. The likelihood of yes/no outcomes -----------------------------------------------------


def test_bernoulli_equals_scipy_and_the_log_loss():
    x, y = made_up_labels()
    p = 1.0 / (1.0 + np.exp(-(0.3 * x[:, 0] - 0.2)))  # some model's prediction for every row
    ours = bernoulli_log_likelihood(y, p)
    assert ours == pytest.approx(stats.bernoulli.logpmf(y, p).sum(), rel=1e-12)
    assert -ours / len(y) == pytest.approx(scikit_log_loss(y, p), rel=1e-12)
    assert -ours / len(y) == pytest.approx(log_loss(y, p), rel=1e-12)


def test_three_heads_and_the_four_orders():
    assert bernoulli_likelihood([1, 1, 1], 0.5) == pytest.approx(0.125)
    assert bernoulli_likelihood([1, 1, 1], 0.8) == pytest.approx(0.512)
    assert bernoulli_likelihood([1, 1, 1], 1.0) == pytest.approx(1.0)
    assert bernoulli_likelihood([1, 1, 0], 1.0) == 0.0  # a tail is impossible at p = 1
    # 'What the weights mean': the trained model gave late = 0, 1, 0, 1 these chances of 1.
    p = [1 - 0.7961, 0.3884, 1 - 0.3884, 0.7961]
    assert bernoulli_likelihood([0, 1, 0, 1], p) == pytest.approx(0.0956, abs=5e-5)
    assert -bernoulli_log_likelihood([0, 1, 0, 1], p) / 4 == pytest.approx(0.5869, abs=5e-5)


# --- 2. The MLE of a coin ---------------------------------------------------------------------


@pytest.mark.parametrize(("heads", "flips"), [(3, 3), (0, 5), (7, 10), (152, 300)])
def test_coin_mle_is_the_peak_of_the_binomial(heads, flips):
    grid = np.linspace(0.0, 1.0, 100_001)
    peak = grid[np.argmax(stats.binom.pmf(heads, flips, grid))]
    assert coin_mle(heads, flips) == pytest.approx(peak, abs=1e-5)


@pytest.mark.parametrize(("heads", "flips", "p"), [(3, 3, 0.5), (2, 3, 0.8), (152, 300, 0.4)])
def test_binomial_log_pmf_equals_scipy(heads, flips, p):
    assert binomial_log_pmf(heads, flips, p) == pytest.approx(
        stats.binom.logpmf(heads, flips, p), rel=1e-12
    )


def test_coin_mle_rejects_impossible_counts():
    with pytest.raises(ValueError):
        coin_mle(4, 3)


# --- 3. The Beta belief -----------------------------------------------------------------------


@pytest.mark.parametrize(("a", "b"), [(1, 1), (2, 2), (5, 5), (8, 5), (0.5, 3), (40.5, 260.5)])
def test_beta_equals_scipy(a, b):
    np.testing.assert_allclose(beta_log_pdf(GRID, a, b), stats.beta.logpdf(GRID, a, b), rtol=1e-10)
    assert beta_mean(a, b) == pytest.approx(stats.beta.mean(a, b), rel=1e-12)
    assert beta_variance(a, b) == pytest.approx(stats.beta.var(a, b), rel=1e-12)


@pytest.mark.parametrize(("a", "b", "heads", "tails"), [(5, 5, 3, 0), (2, 2, 14, 16), (1, 1, 3, 0)])
def test_posterior_is_prior_times_likelihood(a, b, heads, tails):
    # Bayes' rule on a grid: prior × likelihood, then scaled so the area under it is 1.
    unscaled = stats.beta.pdf(GRID, a, b) * stats.binom.pmf(heads, heads + tails, GRID)
    step = GRID[1] - GRID[0]
    by_hand = unscaled / (unscaled.sum() * step)
    post_a, post_b = beta_posterior(a, b, heads, tails)
    np.testing.assert_allclose(by_hand, stats.beta.pdf(GRID, post_a, post_b), rtol=3e-3, atol=1e-6)
    if post_a > 1 and post_b > 1:  # the peak of the curve is the MAP
        assert beta_mode(post_a, post_b) == pytest.approx(GRID[np.argmax(by_hand)], abs=1e-3)


def test_the_coin_of_the_page():
    three = coin_estimates(3, 3, a=5, b=5)
    assert three.mle == 1.0
    assert three.map == pytest.approx(7 / 11)  # 0.636
    assert three.mean == pytest.approx(8 / 13)  # 0.615
    assert three.sd == pytest.approx(stats.beta.std(8, 5))
    assert coin_estimates(3, 3).map == 1.0  # a flat prior adds nothing: MAP = MLE
    assert coin_estimates(3, 3, a=2, b=2).map == pytest.approx(0.8)  # add one head, one tail
    # More flips: the prior's pull shrinks.
    gaps = [abs(coin_estimates(k, n, 5, 5).map - k / n) for k, n in ((3, 3), (21, 30), (210, 300))]
    assert gaps[0] > gaps[1] > gaps[2]


def test_beta_mode_edges():
    assert beta_mode(1, 3) == 0.0
    assert beta_mode(3, 0.5) == 1.0
    with pytest.raises(ValueError):
        beta_mode(1, 1)  # flat: no single peak


# --- 4. Bell-curve noise ----------------------------------------------------------------------


def test_gaussian_log_likelihood_equals_scipy():
    errors = np.array([1.0, -1.0, 2.0, 0.5, -3.0])
    for sigma in (0.5, 1.0, 9.0):
        assert gaussian_log_likelihood(errors, sigma) == pytest.approx(
            stats.norm.logpdf(errors, 0.0, sigma).sum(), rel=1e-12
        )
    assert gaussian_log_likelihood([1.0, -1.0, 2.0], 1.0) == pytest.approx(-5.7568, abs=1e-4)


def test_least_squares_is_the_gaussian_mle():
    x, y = made_up()
    line = ScikitLinearRegression().fit(x, y)
    errors = y - line.predict(x)
    sigma = noise_sigma_mle(errors)
    assert sigma == pytest.approx(np.sqrt(np.mean(errors**2)))
    best = gaussian_log_likelihood(errors, sigma)
    rng = np.random.default_rng(0)
    xb = add_bias_column(x)
    w = np.concatenate([[line.intercept_], line.coef_])
    for _ in range(20):  # any other line has a smaller likelihood ...
        other = w + rng.normal(scale=0.05, size=w.size)
        assert gaussian_log_likelihood(y - xb @ other, sigma) < best
    for other_sigma in (0.9 * sigma, 1.1 * sigma):  # ... and so has any other noise spread
        assert gaussian_log_likelihood(errors, other_sigma) < best


# --- 5. Beliefs about the weights, and their prices -------------------------------------------


def test_priors_equal_scipy():
    w = np.array([1.0, -2.0, 0.3, 0.0])
    for scale in (0.1, 1.0, 4.0):
        assert gaussian_log_prior(w, scale) == pytest.approx(
            stats.norm.logpdf(w, 0.0, scale).sum(), rel=1e-12
        )
        assert laplace_log_prior(w, scale) == pytest.approx(
            stats.laplace.logpdf(w, 0.0, scale).sum(), rel=1e-12
        )


def test_negative_log_posterior_is_the_ridge_or_lasso_loss_rescaled():
    x, y = made_up()
    xb = add_bias_column(x)
    n, sigma, scale = len(y), 2.0, 0.3
    lam2 = ridge_lambda_from_prior(sigma, scale, n)
    lam1 = lasso_lambda_from_prior(sigma, scale, n)
    rng = np.random.default_rng(1)
    gaps_ridge, gaps_lasso = [], []
    for _ in range(10):  # for any w, the two differ by the same number
        w = rng.normal(size=4)
        mse = float(np.mean((y - xb @ w) ** 2))
        ridge = linear_negative_log_posterior(xb, y, w, sigma, scale) * 2 * sigma**2 / n
        lasso = linear_negative_log_posterior(xb, y, w, sigma, scale, "laplace") * 2 * sigma**2 / n
        gaps_ridge.append(ridge - ridge_loss(xb, y, w, lam2))
        gaps_lasso.append(lasso - (mse + lam1 * np.sum(np.abs(w[1:]))))
    np.testing.assert_allclose(gaps_ridge, gaps_ridge[0], atol=1e-10)
    np.testing.assert_allclose(gaps_lasso, gaps_lasso[0], atol=1e-10)


def test_prices_from_priors():
    assert ridge_lambda_from_prior(9.0, 1.0, 77_453) == pytest.approx(81 / 77_453)
    assert prior_tau_from_ridge_lambda(81 / 77_453, 9.0, 77_453) == pytest.approx(1.0)
    assert lasso_lambda_from_prior(9.0, 1.0, 77_453) == pytest.approx(162 / 77_453)


# --- 6. MAP of a straight line = ridge ---------------------------------------------------------


@pytest.mark.parametrize("tau", [0.05, 0.3, 3.0])
def test_linear_map_is_ridge(tau):
    x, y = made_up()
    n, sigma = len(y), 2.0
    w, steps = linear_map(add_bias_column(x), y, sigma, tau, tolerance=1e-9)
    ours = Ridge(ridge_lambda_from_prior(sigma, tau, n), standardize=False).fit(x, y)
    np.testing.assert_allclose(w[1:], ours.weights, atol=1e-8)
    assert w[0] == pytest.approx(ours.bias, abs=1e-8)
    reference = ScikitRidge(alpha=sigma**2 / tau**2).fit(x, y)  # alpha = n λ = σ² ÷ τ²
    np.testing.assert_allclose(w[1:], reference.coef_, atol=1e-8)
    assert w[0] == pytest.approx(reference.intercept_, abs=1e-8)
    assert steps > 0


def test_a_wide_belief_gives_least_squares_and_a_narrow_one_shrinks():
    x, y = made_up()
    plain = ScikitLinearRegression().fit(x, y)
    wide, _ = linear_map(add_bias_column(x), y, 2.0, 1e4)
    np.testing.assert_allclose(wide[1:], plain.coef_, atol=1e-6)
    narrow, _ = linear_map(add_bias_column(x), y, 2.0, 0.01)
    assert np.abs(narrow[1:]).max() < 0.1 * np.abs(plain.coef_).max()
    assert narrow[0] == pytest.approx(y.mean(), abs=1e-6)  # the bias has no belief


def test_laplace_map_is_the_lasso():
    x, y = made_up()
    n, sigma, b = len(y), 2.0, 0.02  # a narrow Laplace belief: some weights become exactly 0
    line = Lasso(lasso_lambda_from_prior(sigma, b, n), standardize=False).fit(x, y)
    assert (line.weights == 0.0).any()
    w = np.concatenate([[line.bias], line.weights])
    xb = add_bias_column(x)
    best = linear_negative_log_posterior(xb, y, w, sigma, b, "laplace")
    for j in range(4):  # nudging any one number either way makes −ln(posterior) larger
        for nudge in (-1e-4, 1e-4):
            other = w.copy()
            other[j] += nudge
            assert linear_negative_log_posterior(xb, y, other, sigma, b, "laplace") > best


# --- 7. MAP of the yes/no model = logistic regression with an L2 price ------------------------


@pytest.mark.parametrize("tau", [0.1, 1.0, 5.0])
def test_logistic_map_equals_scikit_learn_and_ours(tau):
    x, y = made_up_labels()
    w, _ = logistic_map(add_bias_column(x), y, tau)
    reference = ScikitLogisticRegression(alpha=1 / tau**2, tol=1e-12, max_iter=10_000).fit(x, y)
    np.testing.assert_allclose(w[1:], reference.coef_[0], atol=1e-5)
    assert w[0] == pytest.approx(reference.intercept_[0], abs=1e-5)
    ours = PenalizedLogisticRegression(l2=1 / (2 * len(y) * tau**2), standardize=False).fit(x, y)
    np.testing.assert_allclose(w[1:], ours.weights, atol=1e-5)


def test_logistic_map_has_a_bottom_on_separable_data():
    x = np.array([[0.5], [1.0], [1.5], [2.0]])
    y = np.array([0.0, 0.0, 1.0, 1.0])  # a line at 1.25 separates them perfectly
    w, _ = logistic_map(add_bias_column(x), y, tau=1.0)
    assert np.isfinite(w).all() and 0 < w[1] < 10
    reference = ScikitLogisticRegression(alpha=1.0, tol=1e-12, max_iter=10_000).fit(x, y)
    assert w[1] == pytest.approx(reference.coef_[0, 0], abs=1e-5)


def test_logistic_negative_log_posterior_is_n_log_loss_plus_the_price():
    x, y = made_up_labels()
    xb = add_bias_column(x)
    tau, n = 0.7, len(y)
    w = np.array([0.2, -0.4, 1.1])
    p = 1.0 / (1.0 + np.exp(-(xb @ w)))
    expected = (
        n * log_loss(y, p) + np.sum(w[1:] ** 2) / (2 * tau**2) + math.log(2 * math.pi * tau**2)
    )
    assert logistic_negative_log_posterior(xb, y, w, tau) == pytest.approx(expected, rel=1e-12)
