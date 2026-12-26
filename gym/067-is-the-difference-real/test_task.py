"""Tests for your task of 'Is the difference real?'.

Run: uv run pytest gym/067-is-the-difference-real

What the tests check:
    1. standard_error() gives 0.0698 for 29 of 50 and agrees with the standard deviation of the
       1s and 0s divided by the square root of n.
    2. bootstrap_means() repeats with the same seed, keeps every score between 0 and 1, centres
       on the measured score, and gives an interval close to SciPy's bootstrap.
    3. paired_differences() gives exactly 0 when both versions are the same, and an interval
       close to SciPy's paired bootstrap; it is narrower than drawing the versions apart.
    4. pass_at_k() gives 0.917 for 3 passes in 10 tries with k = 5, the plain pass rate for
       k = 1, and agrees with trying every way to pick k of the n tries.

Words used below:
    pytest   the tool that finds the functions whose names start with test_ and runs them; a
             test fails when one of its assert lines is false
    assert   "this must be true": assert 2 + 2 == 4 passes, assert 2 + 2 == 5 fails
    approx   pytest.approx(x): equal to x up to a small difference (abs= says how small)
    SciPy    a library of scientific tools; scipy.stats.bootstrap is its bootstrap
"""

import itertools

import numpy as np
import pytest
from scipy import stats
from task import bootstrap_means, paired_differences, pass_at_k, percentile_interval, standard_error

BASELINE = np.array([1] * 29 + [0] * 21)  # 29 of 50 passed, as the baseline's correctness


def test_standard_error():
    assert round(standard_error(29, 50), 4) == 0.0698
    assert standard_error(29, 50) == pytest.approx(np.std(BASELINE) / np.sqrt(50))
    assert standard_error(50, 50) == 0.0  # every case passed: no spread at all


def test_bootstrap_means_basics():
    a = bootstrap_means(BASELINE, draws=2000, seed=5)
    assert np.array_equal(a, bootstrap_means(BASELINE, draws=2000, seed=5))  # same seed
    assert a.min() >= 0 and a.max() <= 1
    assert len(set(a.round(4))) > 5  # the draws differ from each other
    assert a.mean() == pytest.approx(0.58, abs=0.01)


def test_bootstrap_interval_close_to_scipy():
    ours = percentile_interval(bootstrap_means(BASELINE, draws=10_000, seed=1))
    ref = stats.bootstrap(
        (BASELINE,), np.mean, n_resamples=10_000, method="percentile", rng=np.random.default_rng(1)
    ).confidence_interval
    assert ours == pytest.approx((ref.low, ref.high), abs=0.025)


def test_paired_differences_same_version_is_zero():
    d = paired_differences(BASELINE, BASELINE.copy(), draws=500, seed=2)
    assert np.all(d == 0)


def test_paired_differences_close_to_scipy_and_narrower_than_unpaired():
    a = BASELINE.copy()
    b = BASELINE.copy()
    b[[0, 1]] = 0  # two cases got worse
    b[[40, 41]] = 1  # two cases got better
    ours = percentile_interval(paired_differences(a, b, draws=10_000, seed=3))
    ref = stats.bootstrap(
        (a, b),
        lambda x, y, axis=-1: np.mean(y, axis=axis) - np.mean(x, axis=axis),
        paired=True,
        n_resamples=10_000,
        method="percentile",
        rng=np.random.default_rng(3),
    ).confidence_interval
    assert ours == pytest.approx((ref.low, ref.high), abs=0.025)
    # drawn apart, the range is far wider (about -0.2 to +0.2)
    apart = bootstrap_means(b, 10_000, seed=4) - bootstrap_means(a, 10_000, seed=5)
    low, high = percentile_interval(apart)
    assert ours[1] - ours[0] < (high - low) / 2


def test_pass_at_k_examples():
    assert pass_at_k(10, 3, 5) == pytest.approx(1 - 21 / 252)
    assert pass_at_k(10, 3, 1) == pytest.approx(0.3)
    assert pass_at_k(10, 0, 4) == 0.0
    assert pass_at_k(10, 3, 8) == 1.0


def test_pass_at_k_brute_force():
    for n in (1, 3, 6):
        for c in range(n + 1):
            tries = [1] * c + [0] * (n - c)
            for k in range(1, n + 1):
                picks = list(itertools.combinations(tries, k))
                expected = sum(any(p) for p in picks) / len(picks)
                assert pass_at_k(n, c, k) == pytest.approx(expected)
