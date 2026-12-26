"""Tests for scratch.metrics.bootstrap, the ranges and pass@k of 'Is the difference real?'.

The references:
    - SciPy: scipy.stats.norm (the z of an interval), scipy.stats.bootstrap (the percentile
      bootstrap, alone and paired), scipy.stats.binomtest (the exact sign test).
    - Brute force: pass@k and pass^k checked by trying every way to pick k of n tries.
    - The worked examples of the page (29 of 50, the sample sizes, pass@k with n = 10).
No test needs a graphics card, a model or a database.
"""

import itertools
import math

import numpy as np
import pytest
from scipy import stats

from scratch.metrics.bootstrap import (
    bootstrap_interval,
    bootstrap_means,
    cases_for_margin,
    cases_needed_paired,
    cases_needed_unpaired,
    flips,
    normal_interval,
    paired_bootstrap_interval,
    paired_differences,
    paired_standard_error,
    pass_at_k,
    pass_hat_k,
    sign_test_p,
    standard_error,
    unpaired_bootstrap_interval,
    z_value,
)

BASELINE = np.array([1] * 29 + [0] * 21)  # correctness of the baseline: 29 of 50 passed


@pytest.mark.parametrize("confidence", [0.8, 0.9, 0.95, 0.99])
def test_z_value_matches_scipy(confidence):
    """z leaves (1 - confidence) / 2 in each tail of the bell curve: SciPy's norm.ppf."""
    assert z_value(confidence) == pytest.approx(stats.norm.ppf(1 - (1 - confidence) / 2))


def test_standard_error_worked_example():
    """29 of 50: sqrt(0.58 * 0.42 / 50) = 0.0698 (the page's example)."""
    assert standard_error(29, 50) == pytest.approx(math.sqrt(0.58 * 0.42 / 50))
    assert round(standard_error(29, 50), 4) == 0.0698
    # the same as the standard deviation of the 1s and 0s (divide by n) over sqrt(n)
    assert standard_error(29, 50) == pytest.approx(np.std(BASELINE) / math.sqrt(50))


def test_standard_error_shrinks_with_the_square_root_of_n():
    """Four times the cases, half the standard error."""
    assert standard_error(116, 200) == pytest.approx(standard_error(29, 50) / 2)


def test_normal_interval_worked_example_and_scipy():
    """0.58 +- 1.96 * 0.0698 = 0.443 to 0.717; SciPy's norm.interval gives the same."""
    low, high = normal_interval(29, 50)
    assert (round(low, 3), round(high, 3)) == (0.443, 0.717)
    ref = stats.norm.interval(0.95, loc=0.58, scale=standard_error(29, 50))
    assert (low, high) == pytest.approx(ref)


def test_bootstrap_means_repeat_with_a_seed_and_stay_inside_the_data():
    """Same seed, same draws; every draw's mean lies between the smallest and largest value."""
    a = bootstrap_means(BASELINE, draws=500, seed=3)
    b = bootstrap_means(BASELINE, draws=500, seed=3)
    assert np.array_equal(a, b)
    assert a.shape == (500,)
    assert a.min() >= 0 and a.max() <= 1
    assert a.mean() == pytest.approx(0.58, abs=0.01)  # centred on the measured score


@pytest.mark.parametrize("seed", [0, 1, 2])
def test_bootstrap_interval_matches_scipy(seed):
    """Our percentile interval and SciPy's (method='percentile') on the same data agree to
    about one case of 50 (both are random; 20,000 draws each)."""
    rng = np.random.default_rng(seed)
    values = rng.integers(0, 2, size=50)
    ours = bootstrap_interval(values, draws=20_000, seed=seed)
    ref = stats.bootstrap(
        (values,), np.mean, n_resamples=20_000, method="percentile", rng=np.random.default_rng(seed)
    ).confidence_interval
    assert ours == pytest.approx((ref.low, ref.high), abs=0.021)


def test_bootstrap_interval_close_to_the_normal_interval_for_29_of_50():
    """With 50 cases and p = 0.58 the two recipes give nearly the same range."""
    low, high = bootstrap_interval(BASELINE, draws=20_000, seed=67)
    n_low, n_high = normal_interval(29, 50)
    assert low == pytest.approx(n_low, abs=0.025)
    assert high == pytest.approx(n_high, abs=0.025)


def test_bootstrap_of_all_passes_has_no_width():
    """50 of 50: every draw is 50 of 50, so the bootstrap says 1.0 to 1.0; the normal
    interval also has width 0 (SE = 0): both are overconfident at the edge."""
    assert bootstrap_interval(np.ones(50), draws=100) == (1.0, 1.0)
    assert normal_interval(50, 50) == (1.0, 1.0)


def test_paired_differences_use_the_same_cases_for_both():
    """If b is a copy of a, every paired difference is exactly 0."""
    d = paired_differences(BASELINE, BASELINE.copy(), draws=200, seed=1)
    assert np.all(d == 0)


def test_paired_rejects_different_lengths():
    with pytest.raises(ValueError):
        paired_differences([1, 0, 1], [1, 0])


@pytest.mark.parametrize("seed", [0, 1])
def test_paired_interval_matches_scipy_paired_bootstrap(seed):
    """SciPy's bootstrap with paired=True draws the same positions for both arrays."""
    rng = np.random.default_rng(seed)
    a = rng.integers(0, 2, size=50)
    b = a.copy()
    flip = rng.choice(50, size=8, replace=False)
    b[flip] = 1 - b[flip]  # 8 cases change outcome
    ours = paired_bootstrap_interval(a, b, draws=20_000, seed=seed)
    ref = stats.bootstrap(
        (a, b),
        lambda x, y, axis=-1: np.mean(y, axis=axis) - np.mean(x, axis=axis),
        paired=True,
        n_resamples=20_000,
        method="percentile",
        rng=np.random.default_rng(seed),
    ).confidence_interval
    assert ours == pytest.approx((ref.low, ref.high), abs=0.021)


def test_paired_is_narrower_than_unpaired_when_few_cases_flip():
    """example-label against the baseline: 29 -> 29 with 2 flips each way. Paired: about
    -0.08 to +0.08; unpaired: about -0.2 to +0.2."""
    a = BASELINE.copy()
    b = BASELINE.copy()
    b[[0, 1]] = 0  # two passes lost
    b[[40, 41]] = 1  # two passes gained
    p_low, p_high = paired_bootstrap_interval(a, b, seed=67)
    u_low, u_high = unpaired_bootstrap_interval(a, b, seed=67)
    assert p_high - p_low < (u_high - u_low) / 2
    assert p_low < 0 < p_high and u_low < 0 < u_high


def test_paired_standard_error_formula():
    """sd(b - a) / sqrt(n), with the sample standard deviation (n - 1)."""
    a = np.array([1, 1, 0, 0, 1, 0])
    b = np.array([1, 0, 1, 1, 1, 0])
    d = b - a
    assert paired_standard_error(a, b) == pytest.approx(stats.sem(d))


def test_flips_counts_both_ways():
    assert flips([1, 1, 0, 0, 1], [0, 1, 1, 1, 1]) == (1, 2)


@pytest.mark.parametrize("worse,better", [(2, 2), (3, 6), (5, 4), (0, 6), (1, 9), (0, 0), (7, 0)])
def test_sign_test_matches_scipy_binomtest(worse, better):
    """The sign test is a two-sided binomial test with p = 1/2 on the flipped cases."""
    expected = 1.0 if worse + better == 0 else stats.binomtest(better, worse + better, 0.5).pvalue
    assert sign_test_p(worse, better) == pytest.approx(expected)


def test_sign_test_worked_example():
    """0 worse, 6 better: 2 * (1/2)^6 = 0.03125."""
    assert sign_test_p(0, 6) == pytest.approx(0.03125)


def test_sample_sizes_worked_examples():
    """The numbers read out loud on the page."""
    assert cases_for_margin(0.58, 0.02) == 2340
    assert cases_needed_unpaired(0.58, 0.60) == 9490
    assert cases_needed_paired(0.02, 0.08) == 1562
    with pytest.raises(ValueError):
        cases_needed_paired(0.1, 0.05)


def test_cases_for_margin_inverts_the_standard_error():
    """With the n it returns, the normal interval is at most +-margin wide."""
    n = cases_for_margin(0.58, 0.05)
    k = round(0.58 * n)
    assert z_value() * standard_error(k, n) <= 0.05 + 1e-3


def brute_force_at_least_one(results: list[int], k: int) -> float:
    """pass@k by trying every way to pick k of the tries: the share of picks with a pass."""
    picks = list(itertools.combinations(results, k))
    return sum(any(p) for p in picks) / len(picks)


def brute_force_all(results: list[int], k: int) -> float:
    """pass^k by trying every way to pick k of the tries: the share of picks that all pass."""
    picks = list(itertools.combinations(results, k))
    return sum(all(p) for p in picks) / len(picks)


@pytest.mark.parametrize("n", [1, 2, 5, 10])
def test_pass_at_k_and_pass_hat_k_match_brute_force(n):
    for c in range(n + 1):
        results = [1] * c + [0] * (n - c)
        for k in range(1, n + 1):
            assert pass_at_k(n, c, k) == pytest.approx(brute_force_at_least_one(results, k))
            assert pass_hat_k(n, c, k) == pytest.approx(brute_force_all(results, k))


def test_pass_at_k_worked_examples():
    """n = 10, c = 3, k = 5: 1 - 21/252 = 0.917; n = 10, c = 8, k = 3: 56/120 = 0.467."""
    assert pass_at_k(10, 3, 5) == pytest.approx(1 - 21 / 252)
    assert pass_hat_k(10, 8, 3) == pytest.approx(56 / 120)
    assert pass_at_k(10, 3, 1) == pytest.approx(0.3)  # pass@1 is the plain pass rate
    assert pass_hat_k(10, 3, 1) == pytest.approx(0.3)
    assert pass_at_k(10, 3, 8) == 1.0  # only 7 failures: any 8 tries hold a pass


def test_pass_at_k_is_unbiased_where_the_naive_formula_is_not():
    """Averaged over many simulated cases, the formula's estimate equals the true
    1 - (1 - p)^k; the naive 1 - (1 - c/n)^k is too low."""
    rng = np.random.default_rng(0)
    p, n, k = 0.3, 10, 5
    cs = rng.binomial(n, p, size=200_000)
    unbiased = np.mean([pass_at_k(n, int(c), k) for c in cs])
    naive = np.mean(1 - (1 - cs / n) ** k)
    truth = 1 - (1 - p) ** k
    assert unbiased == pytest.approx(truth, abs=0.003)
    assert naive < truth - 0.02


def test_pass_at_k_rejects_bad_counts():
    with pytest.raises(ValueError):
        pass_at_k(5, 6, 1)
    with pytest.raises(ValueError):
        pass_hat_k(5, 2, 6)
