"""Tests for your task of 'Is 70% really 70%? Calibration'.

Run: uv run pytest gym/099-is-70-really-70-calibration

What the tests check:
    1. brier() gives the page's 0.162 on the ten forecasts, 0.25 for "always 0.5", and equals
       scikit-learn's brier_score_loss on random data.
    2. ece() gives the page's 0.22 on the ten forecasts and 0 for a calibrated forecast, and
       equals the ECE built from scikit-learn's calibration_curve on random data, with bins
       of equal width and with bins of equal count, also with empty bins and values on edges.
    3. pav() gives the page's examples and equals scikit-learn's isotonic_regression, and its
       result never goes down.

Words used below:
    pytest        the tool that finds the functions whose names start with test_ and runs
                  them; a test fails when one of its assert lines is false
    assert        "this must be true": assert 2 + 2 == 4 passes, assert 2 + 2 == 5 fails
    scikit-learn  the well-known library of ready-made models and scores, the reference here
    approx        pytest.approx: equal up to tiny rounding differences
    parametrize   runs one test once for each value in a list (here: random seeds)
"""

import numpy as np
import pytest
from sklearn.calibration import calibration_curve
from sklearn.isotonic import isotonic_regression
from sklearn.metrics import brier_score_loss
from task import brier, ece, pav, quantile_edges, staircase

Y10 = [0, 0, 1, 0, 1, 1, 0, 1, 1, 1]
P10 = [0.1, 0.1, 0.3, 0.3, 0.6, 0.6, 0.8, 0.8, 0.9, 0.9]


def random_case(seed: int, decimals: int | None = None):
    """2,000 random labels and probabilities from a seed; rounded probabilities land on edges."""
    rng = np.random.default_rng(seed)
    p = rng.random(2_000) ** 2
    if decimals is not None:
        p = np.round(p, decimals)
    y = (rng.random(2_000) < np.sqrt(p) * 0.8).astype(int)
    return y, p


def reference_ece(y, p, n_bins: int, strategy: str) -> float:
    """The ECE from scikit-learn's calibration_curve, with the counts per bin found the same
    way scikit-learn finds them (np.searchsorted on the inner edges)."""
    frac, mean = calibration_curve(y, p, n_bins=n_bins, strategy=strategy)
    if strategy == "uniform":
        edges = np.linspace(0, 1, n_bins + 1)
    else:
        edges = quantile_edges(p, n_bins)
    counts = np.bincount(np.searchsorted(edges[1:-1], p), minlength=n_bins)
    counts = counts[counts > 0]
    return float(np.sum(counts / len(y) * np.abs(frac - mean)))


def test_brier_of_the_ten_forecasts():
    assert brier(Y10, P10) == pytest.approx(0.162)


def test_brier_of_always_one_half():
    assert brier([0, 1, 1, 0], [0.5] * 4) == pytest.approx(0.25)


@pytest.mark.parametrize("seed", range(3))
def test_brier_like_scikit_learn(seed):
    y, p = random_case(seed)
    assert brier(y, p) == pytest.approx(brier_score_loss(y, p))


def test_ece_of_the_ten_forecasts():
    assert ece(Y10, P10, np.linspace(0, 1, 6)) == pytest.approx(0.22)


def test_ece_of_a_calibrated_forecast():
    # In each bin the forecast equals the share late: 1 in 4 at 0.25, 3 in 4 at 0.75.
    assert ece([1, 0, 0, 0, 1, 1, 1, 0], [0.25] * 4 + [0.75] * 4, [0, 0.5, 1]) == 0.0


def test_ece_skips_empty_bins():
    # Ten bins, only two hold orders: 0.05 (on time) and 0.95 (late): gaps 0.05 and 0.05.
    assert ece([0, 1], [0.05, 0.95], np.linspace(0, 1, 11)) == pytest.approx(0.05)


@pytest.mark.parametrize("decimals", [None, 1])
@pytest.mark.parametrize("strategy", ["uniform", "quantile"])
@pytest.mark.parametrize("seed", range(3))
def test_ece_like_scikit_learn(decimals, strategy, seed):
    y, p = random_case(seed, decimals)
    edges = np.linspace(0, 1, 11) if strategy == "uniform" else quantile_edges(p, 10)
    assert ece(y, p, edges) == pytest.approx(reference_ece(y, p, 10, strategy))


def test_pav_examples():
    assert pav([1, 3, 2, 4]) == pytest.approx([1, 2.5, 2.5, 4])
    assert pav([0, 1, 0, 0]) == pytest.approx([0, 1 / 3, 1 / 3, 1 / 3])
    assert pav([0, 1, 0, 0, 1, 0, 1, 1]) == pytest.approx([0, 1 / 3, 1 / 3, 1 / 3, 0.5, 0.5, 1, 1])
    assert pav([3, 2, 1]) == pytest.approx([2, 2, 2])
    assert pav([1, 2, 3]) == pytest.approx([1, 2, 3])


@pytest.mark.parametrize("seed", range(3))
def test_pav_like_scikit_learn(seed):
    rng = np.random.default_rng(seed)
    v = (rng.random(300) < np.linspace(0.05, 0.6, 300)).astype(float)  # labels sorted by p
    fitted = pav(v)
    assert fitted == pytest.approx(isotonic_regression(v))
    assert np.all(np.diff(fitted) >= 0)


def test_staircase_keeps_the_share_of_positives():
    y, p = random_case(4)
    assert staircase(p, y).mean() == pytest.approx(y.mean())
