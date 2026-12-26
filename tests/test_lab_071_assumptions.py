"""Tests for the lab of iteration 071 (what a straight line assumes). They need no database.

They check the small tools of labs/071-what-a-straight-line-assumes/assumptions.py on numbers
worked by hand and against scikit-learn:
    residuals_of()            truth minus prediction
    binned()                  equal-count bins with the mean and spread of the residuals
    sketch(), bar()           the text pictures
    lag1_correlation()        residual i against residual i + 1
    durbin_watson()           the page's worked example, 7 / 11
    r_squared()               against scikit-learn's r2_score
    vif()                     by hand, against the inverse of the correlations and scikit-learn
    weighted_fit()            against scikit-learn's LinearRegression with sample_weight
    slope_standard_error()    against σ² (Xᵀ X)⁻¹ for a line with one input
    ar1()                     a long series has a lag-1 correlation close to phi
"""

import sys
from pathlib import Path

import numpy as np
import pytest
from sklearn.linear_model import LinearRegression as SkLinearRegression
from sklearn.metrics import r2_score

LAB = Path(__file__).parent.parent / "labs" / "071-what-a-straight-line-assumes"
sys.path.insert(0, str(LAB))  # so that "import assumptions" finds the lab's file

# This import must come after the line above.
import assumptions

from scratch.linear.linear_regression import LinearRegression


def test_residuals_are_truth_minus_prediction():
    x = np.array([[1.0], [2.0], [3.0]])
    y = np.array([8.0, 12.0, 13.0])
    line = LinearRegression().fit(x, y)  # 6 + 2.5 x: predictions 8.5, 11, 13.5
    np.testing.assert_allclose(assumptions.residuals_of(line, x, y), [-0.5, 1.0, -0.5])


def test_binned_counts_means_and_spreads():
    values = np.arange(8.0)  # 0..7: two bins of four
    residuals = np.array([1.0, 3.0, 1.0, 3.0, -2.0, 2.0, -2.0, 2.0])
    table = assumptions.binned(values, residuals, bins=2)
    assert table["rows"].tolist() == [4, 4]
    assert table["low"].tolist() == [0.0, 4.0]
    assert table["high"].tolist() == [3.0, 7.0]
    np.testing.assert_allclose(table["mean"], [2.0, 0.0])
    np.testing.assert_allclose(table["spread"], [1.0, 2.0])


def test_sketch_and_bar():
    assert assumptions.sketch(0.0, 1.0, width=3) == "   *   "  # the star covers the zero mark
    assert assumptions.sketch(1.0, 1.0, width=3) == "   |  *"
    assert assumptions.sketch(-0.5, 1.0, width=4) == "  * |    "
    assert assumptions.bar(5.0, 10.0, width=20) == "#" * 10
    assert assumptions.bar(0.0, 10.0) == "#"  # never empty


def test_lag1_correlation():
    e = np.array([1.0, 2.0, 1.0, -1.0, -2.0])
    expected = np.corrcoef([1, 2, 1, -1], [2, 1, -1, -2])[0, 1]
    assert assumptions.lag1_correlation(e) == pytest.approx(expected)
    assert assumptions.lag1_correlation(np.array([1.0, -1.0] * 50)) == pytest.approx(-1.0)


def test_durbin_watson_worked_example():
    # The page: differences 1, -1, -2, -1 -> 7; squares of the residuals -> 11.
    assert assumptions.durbin_watson([1.0, 2.0, 1.0, -1.0, -2.0]) == pytest.approx(7 / 11)
    # Independent noise gives about 2.
    noise = np.random.default_rng(0).normal(size=20_000)
    assert assumptions.durbin_watson(noise) == pytest.approx(2.0, abs=0.05)


def test_r_squared_matches_scikit_learn():
    rng = np.random.default_rng(1)
    y = rng.normal(size=200)
    pred = y + rng.normal(scale=0.5, size=200)
    assert assumptions.r_squared(y, pred) == pytest.approx(r2_score(y, pred), abs=1e-12)


def test_vif_three_ways():
    rng = np.random.default_rng(2)
    x1 = rng.normal(size=500)
    table = np.column_stack(
        [x1, x1 + rng.normal(scale=0.3, size=500), rng.normal(size=500), rng.normal(size=500)]
    )
    by_hand = assumptions.vif(table)
    np.testing.assert_allclose(by_hand, assumptions.vif_from_correlations(table), rtol=1e-9)
    for j in range(table.shape[1]):
        others = np.delete(table, j, axis=1)
        r2 = SkLinearRegression().fit(others, table[:, j]).score(others, table[:, j])
        assert by_hand[j] == pytest.approx(1 / (1 - r2), rel=1e-9)
    assert by_hand[0] > 10 and by_hand[1] > 10  # the near-copies
    assert by_hand[2] < 1.1 and by_hand[3] < 1.1  # the unrelated columns


def test_weighted_fit_matches_scikit_learn():
    rng = np.random.default_rng(3)
    x = rng.uniform(0, 10, size=(300, 2))
    y = 2 + x @ np.array([0.5, -1.0]) + rng.normal(size=300) * (0.2 + 0.3 * x[:, 0])
    weights = 1 / (0.2 + 0.3 * x[:, 0]) ** 2
    w = assumptions.weighted_fit(x, y, weights)
    ref = SkLinearRegression().fit(x, y, sample_weight=weights)
    assert w[0] == pytest.approx(ref.intercept_, abs=1e-8)
    np.testing.assert_allclose(w[1:], ref.coef_, atol=1e-8)
    # Equal weights give the ordinary line.
    plain = LinearRegression().fit(x, y)
    np.testing.assert_allclose(assumptions.weighted_fit(x, y, np.ones(300))[1:], plain.weights)


def test_slope_standard_error_is_the_textbook_formula():
    rng = np.random.default_rng(4)
    x = rng.uniform(0, 10, size=400)
    y = 1 + 0.5 * x + rng.normal(size=400)
    line = LinearRegression().fit(x, y)
    res = assumptions.residuals_of(line, x, y)
    xb = np.column_stack([np.ones(400), x])
    sigma2 = np.mean(res**2)  # the RMSE squared, as the lab uses
    expected = np.sqrt(sigma2 * np.linalg.inv(xb.T @ xb)[1, 1])
    assert assumptions.slope_standard_error(res, x) == pytest.approx(expected, rel=1e-10)


def test_ar1_series_keeps_phi_of_the_previous_value():
    rng = np.random.default_rng(5)
    series = assumptions.ar1(rng, 50_000, 0.9)
    assert assumptions.lag1_correlation(series) == pytest.approx(0.9, abs=0.01)
    assert np.std(series) == pytest.approx(1.0, abs=0.05)
    flat = assumptions.ar1(rng, 50_000, 0.0)
    assert abs(assumptions.lag1_correlation(flat)) < 0.02
