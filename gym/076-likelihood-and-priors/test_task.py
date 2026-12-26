"""Tests for your task of 'Likelihood and priors'.

Run: uv run pytest gym/076-likelihood-and-priors

What the tests check:
    1. log_likelihood() gives the page's three heads, equals the sum of SciPy's
       bernoulli.logpmf, and is −n × scikit-learn's log loss.
    2. coin_map() gives the page's numbers (7/11, 0.8, 1.0), is the peak of prior × likelihood
       on a fine grid (SciPy's beta and binom), and comes close to the MLE with many flips.
    3. negative_log_posterior() equals −(the sums of SciPy's norm.logpdf for the errors and for
       the weights); map_fit(), which walks on it, equals scikit-learn's Ridge with
       alpha = σ² ÷ τ² and the ridge formula with λ = σ² ÷ (n τ²).

Words used below:
    pytest        the tool that finds the functions whose names start with test_ and runs them;
                  a test fails when one of its assert lines is false
    assert        "this must be true": assert 2 + 2 == 4 passes, assert 2 + 2 == 5 fails
    SciPy         the library of scientific functions; scipy.stats has every common
                  distribution (bernoulli, binom, beta, norm) with its logpdf / logpmf
    scikit-learn  the well-known library of ready-made models, used here as the reference
    approx        pytest.approx: equal up to tiny rounding differences
"""

import numpy as np
import pytest
from scipy import stats
from sklearn.linear_model import Ridge
from sklearn.metrics import log_loss
from task import coin_map, log_likelihood, map_fit, negative_log_posterior, ridge_formula


def made_up(rows=300, seed=76):
    """Three standardized inputs and a noisy straight line (noise spread 2)."""
    rng = np.random.default_rng(seed)
    x = rng.normal(size=(rows, 3))
    x = (x - x.mean(axis=0)) / x.std(axis=0)
    y = 5.0 + x @ np.array([1.0, -2.0, 0.3]) + rng.normal(scale=2.0, size=rows)
    return x, y


# --- gap 1: the log-likelihood ----------------------------------------------------------------


def test_three_heads():
    assert log_likelihood([1, 1, 1], 0.8) == pytest.approx(3 * np.log(0.8))  # −0.6694
    assert log_likelihood([1, 1, 1], 0.5) == pytest.approx(np.log(0.125))
    assert log_likelihood([1, 0, 1], 0.5) == pytest.approx(np.log(0.125))


def test_log_likelihood_equals_scipy_and_the_log_loss():
    rng = np.random.default_rng(1)
    y = (rng.random(200) < 0.3).astype(float)
    p = rng.uniform(0.05, 0.95, size=200)  # a model's chance of 1 for every row
    assert log_likelihood(y, p) == pytest.approx(stats.bernoulli.logpmf(y, p).sum())
    assert -log_likelihood(y, p) / len(y) == pytest.approx(log_loss(y, p))


# --- gap 2: the Beta posterior and its peak ---------------------------------------------------


def test_coin_of_the_page():
    assert coin_map(3, 3, 5, 5) == pytest.approx(7 / 11)  # 0.636, not 1.0
    assert coin_map(3, 3, 2, 2) == pytest.approx(0.8)
    assert coin_map(16, 30, 5, 5) == pytest.approx(20 / 38)


@pytest.mark.parametrize(
    ("heads", "flips", "a", "b"), [(3, 3, 5, 5), (2, 10, 3, 2), (40, 50, 2, 8)]
)
def test_coin_map_is_the_peak_of_prior_times_likelihood(heads, flips, a, b):
    grid = np.linspace(0.0, 1.0, 200_001)
    posterior = stats.beta.pdf(grid, a, b) * stats.binom.pmf(heads, flips, grid)
    assert coin_map(heads, flips, a, b) == pytest.approx(grid[np.argmax(posterior)], abs=1e-5)


def test_the_belief_matters_less_with_more_flips():
    assert abs(coin_map(146, 300, 5, 5) - 146 / 300) < 0.001
    assert abs(coin_map(3, 3, 5, 5) - 1.0) > 0.3


# --- gap 3: the negative log-posterior of ridge -----------------------------------------------


def test_negative_log_posterior_of_the_docstring():
    value = negative_log_posterior([[1.0, 1.0]], [3.0], [1.0, 1.0], 1.0, 1.0)
    assert value == pytest.approx(1.0 + np.log(2 * np.pi))  # 2.8379


def test_negative_log_posterior_equals_scipy():
    x, y = made_up()
    xb = np.column_stack([np.ones(len(x)), x])
    rng = np.random.default_rng(2)
    for sigma, tau in ((2.0, 0.5), (1.0, 3.0)):
        w = rng.normal(size=4)
        errors = y - xb @ w
        expected = -(
            stats.norm.logpdf(errors, 0, sigma).sum() + stats.norm.logpdf(w[1:], 0, tau).sum()
        )
        assert negative_log_posterior(xb, y, w, sigma, tau) == pytest.approx(expected)


@pytest.mark.parametrize("tau", [0.05, 0.3, 3.0])
def test_map_is_ridge(tau):
    x, y = made_up()
    sigma = 2.0
    w = map_fit(x, y, sigma, tau)
    reference = Ridge(alpha=sigma**2 / tau**2).fit(x, y)  # alpha = n λ = σ² ÷ τ²
    np.testing.assert_allclose(w[1:], reference.coef_, atol=1e-6)
    assert w[0] == pytest.approx(reference.intercept_, abs=1e-6)
    lam = sigma**2 / (len(y) * tau**2)
    np.testing.assert_allclose(w, ridge_formula(x, y, lam), atol=1e-6)
