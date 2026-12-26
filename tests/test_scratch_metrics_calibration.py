"""Tests for scratch.metrics.calibration against scikit-learn ('Is 70% really 70%? Calibration').

Run: uv run pytest tests/test_scratch_metrics_calibration.py

What the tests check:
    1. The bins: equal-width and equal-count edges, and the rule for a probability that falls
       exactly on an edge (it goes into the lower bin), as sklearn.calibration.calibration_curve.
    2. The reliability table and calibration_curve() equal scikit-learn's calibration_curve on
       random data, with and without many probabilities on the edges; the page's ten forecasts.
    3. ECE and MCE against a slow loop over the bins built on scikit-learn's curve, and on the
       page's examples; a calibrated forecast gives 0.
    4. brier_score() equals scikit-learn's brier_score_loss; the split into reliability,
       resolution and uncertainty adds up, and is exact when each bin holds one value.
    5. Platt scaling equals scikit-learn's CalibratedClassifierCV(method="sigmoid") on a frozen
       model, and a plain logistic regression on the log-odds with targets="labels"; it keeps
       the order of the examples, so the ROC-AUC does not move.
    6. Pool-adjacent-violators equals scikit-learn's isotonic_regression (also with weights);
       IsotonicRegression equals scikit-learn's IsotonicRegression(out_of_bounds="clip") and
       CalibratedClassifierCV(method="isotonic"), also on new values outside the fitted range.
    7. Bad inputs stop with a clear error.

Words used below:
    pytest        the tool that runs the functions whose names start with test_
    approx        pytest.approx: equal up to tiny rounding differences
    parametrize   runs one test once for each value in a list (here: random seeds)
    frozen model  scikit-learn's FrozenEstimator: a model that CalibratedClassifierCV may use
                  but not train again (the replacement of the old cv="prefit")
"""

import numpy as np
import pytest
from sklearn.base import BaseEstimator, ClassifierMixin
from sklearn.calibration import CalibratedClassifierCV
from sklearn.calibration import calibration_curve as sk_calibration_curve
from sklearn.frozen import FrozenEstimator
from sklearn.isotonic import IsotonicRegression as SkIsotonic
from sklearn.isotonic import isotonic_regression
from sklearn.linear_model import LogisticRegression as SkLogisticRegression
from sklearn.metrics import brier_score_loss, roc_auc_score

from scratch.linear.logistic_regression import sigmoid
from scratch.metrics.calibration import (
    IsotonicRegression,
    PlattScaling,
    assign_bins,
    bin_edges,
    brier_decomposition,
    brier_score,
    calibration_curve,
    expected_calibration_error,
    logit,
    maximum_calibration_error,
    pool_adjacent_violators,
    reliability_table,
)

# The page's ten made-up forecasts of rain (1 = it rained).
Y10 = np.array([0, 0, 1, 0, 1, 1, 0, 1, 1, 1])
P10 = np.array([0.1, 0.1, 0.3, 0.3, 0.6, 0.6, 0.8, 0.8, 0.9, 0.9])


def random_case(seed: int, n: int = 3_000, decimals: int | None = None):
    """Labels and probabilities from a seed: the probabilities lean towards 0, and the labels
    come true a bit more often than the probabilities say (so that there is something to
    calibrate). With `decimals`, the probabilities are rounded: many ties and values on edges."""
    rng = np.random.default_rng(seed)
    p = rng.random(n) ** 2
    if decimals is not None:
        p = np.round(p, decimals)
    y = (rng.random(n) < np.sqrt(p) * 0.8).astype(int)
    y[:2] = [0, 1]  # both classes present
    return y, p


class PassThrough(ClassifierMixin, BaseEstimator):
    """A 'model' whose probability of 1 is the first column of its input: lets scikit-learn's
    CalibratedClassifierCV calibrate any list of probabilities."""

    def fit(self, x, y):
        self.classes_ = np.array([0, 1])
        return self

    def predict_proba(self, x):
        p = np.asarray(x, dtype=float)[:, 0]
        return np.column_stack([1 - p, p])

    def predict(self, x):
        return (np.asarray(x, dtype=float)[:, 0] > 0.5).astype(int)


def sklearn_calibrated(p_fit, y_fit, p_new, method: str) -> np.ndarray:
    """scikit-learn's calibrated probabilities of 1 for p_new, learned on (p_fit, y_fit)."""
    frozen = FrozenEstimator(PassThrough().fit(p_fit[:, None], y_fit))
    model = CalibratedClassifierCV(frozen, method=method).fit(p_fit[:, None], y_fit)
    return model.predict_proba(np.asarray(p_new)[:, None])[:, 1]


# --- 1. The bins --------------------------------------------------------------------------------


def test_uniform_edges():
    assert bin_edges([0.3], 4, "uniform") == pytest.approx([0, 0.25, 0.5, 0.75, 1])


def test_quantile_edges_hold_the_same_number():
    _, p = random_case(0)
    ids = assign_bins(p, bin_edges(p, 10, "quantile"))
    assert np.bincount(ids).tolist() == [300] * 10


def test_a_value_on_an_edge_goes_into_the_lower_bin():
    assert assign_bins([0.0, 0.2, 0.5, 0.7, 1.0], [0, 0.5, 1]).tolist() == [0, 0, 0, 1, 1]


# --- 2. The reliability table -------------------------------------------------------------------


def test_the_ten_forecasts():
    t = reliability_table(Y10, P10, n_bins=5)
    assert t.count.tolist() == [2, 2, 2, 2, 2]
    assert t.mean_predicted == pytest.approx([0.1, 0.3, 0.6, 0.8, 0.9])
    assert t.fraction_positive == pytest.approx([0, 0.5, 1, 0.5, 1])


def test_empty_bins_are_kept_with_nan():
    t = reliability_table([0, 1], [0.05, 0.15], n_bins=10)
    assert t.count.sum() == 2 and t.count[5] == 0
    assert np.isnan(t.mean_predicted[5]) and np.isnan(t.fraction_positive[5])


@pytest.mark.parametrize("decimals", [None, 1, 2])
@pytest.mark.parametrize("strategy", ["uniform", "quantile"])
@pytest.mark.parametrize("n_bins", [3, 5, 10, 20])
def test_curve_like_scikit_learn(decimals, strategy, n_bins):
    y, p = random_case(n_bins, decimals=decimals)
    frac, mean = calibration_curve(y, p, n_bins, strategy)
    frac_sk, mean_sk = sk_calibration_curve(y, p, n_bins=n_bins, strategy=strategy)
    assert frac == pytest.approx(frac_sk) and mean == pytest.approx(mean_sk)


def test_own_edges():
    t = reliability_table(Y10, P10, edges=[0, 0.5, 1])
    assert t.count.tolist() == [4, 6]
    assert t.fraction_positive == pytest.approx([0.25, 5 / 6])


# --- 3. ECE and MCE -----------------------------------------------------------------------------


def slow_ece_mce(y, p, n_bins, strategy):
    """ECE and MCE by a loop over the bins, with scikit-learn's curve for the two columns and
    the counts taken bin by bin (lower < p <= upper, the first bin from its lower edge)."""
    frac, mean = sk_calibration_curve(y, p, n_bins=n_bins, strategy=strategy)
    edges = bin_edges(p, n_bins, strategy)
    counts = []
    for i in range(n_bins):
        lo, hi = edges[i], edges[i + 1]
        if i == 0:
            inside = p <= hi
        elif i == n_bins - 1:
            inside = p > lo
        else:
            inside = (p > lo) & (p <= hi)
        counts.append(int(inside.sum()))
    counts = np.array([c for c in counts if c > 0])
    gaps = np.abs(frac - mean)
    return float(np.sum(counts / len(y) * gaps)), float(gaps.max())


def test_ece_and_mce_of_the_ten_forecasts():
    assert expected_calibration_error(Y10, P10, 5) == pytest.approx(0.22)
    assert maximum_calibration_error(Y10, P10, 5) == pytest.approx(0.4)


@pytest.mark.parametrize("strategy", ["uniform", "quantile"])
@pytest.mark.parametrize("seed", range(4))
def test_ece_and_mce_against_a_slow_loop(strategy, seed):
    y, p = random_case(seed, decimals=2)
    ece, mce = slow_ece_mce(y, p, 10, strategy)
    assert expected_calibration_error(y, p, 10, strategy) == pytest.approx(ece)
    assert maximum_calibration_error(y, p, 10, strategy) == pytest.approx(mce)


def test_a_calibrated_forecast_has_no_gap():
    # In each bin the forecast equals the share of rain: 1 in 4 at 0.25, 3 in 4 at 0.75.
    y = [1, 0, 0, 0, 1, 1, 1, 0]
    p = [0.25] * 4 + [0.75] * 4
    assert expected_calibration_error(y, p, 2) == 0.0


def test_one_sided_gaps_add_up_to_the_gap_of_the_means():
    # When every bin errs the same way (here: every forecast twice the truth, as the exam's
    # probabilities are too high everywhere), the ECE is |mean probability - share of positives|.
    rng = np.random.default_rng(7)
    truth = rng.random(20_000) * 0.3
    y = (rng.random(20_000) < truth).astype(int)
    p = 2 * truth
    t = reliability_table(y, p, 10, "quantile")
    assert np.all(t.mean_predicted > t.fraction_positive)
    assert expected_calibration_error(y, p, 10, "quantile") == pytest.approx(p.mean() - y.mean())


# --- 4. Brier -----------------------------------------------------------------------------------


def test_brier_of_the_ten_forecasts():
    assert brier_score(Y10, P10) == pytest.approx(0.162)


@pytest.mark.parametrize("seed", range(4))
def test_brier_like_scikit_learn(seed):
    y, p = random_case(seed)
    assert brier_score(y, p) == pytest.approx(brier_score_loss(y, p))


def test_brier_of_constant_forecasts():
    y = np.array([1, 0, 0, 0, 0, 0, 0, 0, 0, 0])
    assert brier_score(y, np.full(10, 0.5)) == pytest.approx(0.25)
    assert brier_score(y, np.full(10, 0.1)) == pytest.approx(0.1 * 0.9)


def test_brier_parts_are_exact_when_each_bin_holds_one_value():
    parts = brier_decomposition(Y10, P10, 5)
    assert parts.within_bin == pytest.approx(0, abs=1e-12)
    assert parts.reliability - parts.resolution + parts.uncertainty == pytest.approx(0.162)
    assert parts.uncertainty == pytest.approx(0.6 * 0.4)


@pytest.mark.parametrize("seed", range(3))
def test_brier_parts_add_up(seed):
    y, p = random_case(seed)
    parts = brier_decomposition(y, p, 10, "quantile")
    total = parts.reliability - parts.resolution + parts.uncertainty + parts.within_bin
    assert total == pytest.approx(brier_score_loss(y, p))
    assert parts.reliability >= 0 and parts.resolution >= 0


# --- 5. Platt scaling ---------------------------------------------------------------------------


def test_logit_undoes_the_sigmoid_and_stays_finite():
    z = np.array([-5.0, -0.3, 0.0, 2.0])
    assert logit(sigmoid(z)) == pytest.approx(z)
    assert np.isfinite(logit([0.0, 1.0])).all()


@pytest.mark.parametrize("seed", range(4))
def test_platt_like_scikit_learn(seed):
    y, p = random_case(seed)
    new = np.linspace(0, 1, 101)
    ours = PlattScaling().fit(p, y).predict(new)
    assert ours == pytest.approx(sklearn_calibrated(p, y, new, "sigmoid"), abs=1e-7)


def test_platt_with_plain_labels_is_a_logistic_regression_on_the_log_odds():
    y, p = random_case(5)
    ours = PlattScaling(targets="labels").fit(p, y)
    sk = SkLogisticRegression(alpha=0, tol=1e-10, max_iter=10_000).fit(logit(p)[:, None], y)
    assert ours.a == pytest.approx(sk.coef_[0, 0], rel=1e-5)
    assert ours.b == pytest.approx(sk.intercept_[0], rel=1e-5)


def test_platt_on_scores():
    y, p = random_case(6)
    on_scores = PlattScaling(input="score").fit(logit(p), y)
    on_probs = PlattScaling().fit(p, y)
    assert on_scores.a == pytest.approx(on_probs.a) and on_scores.b == pytest.approx(on_probs.b)


def test_platt_keeps_the_ranking():
    y, p = random_case(8, decimals=2)
    q = PlattScaling().fit(p, y).predict(p)
    assert roc_auc_score(y, q) == pytest.approx(roc_auc_score(y, p))


def test_platt_repairs_a_model_that_is_too_sure():
    # Truth: sigmoid(z); the model says sigmoid(3 z): far too sure. Platt finds a near 1/3.
    rng = np.random.default_rng(9)
    z = rng.normal(-1, 1.5, 20_000)
    y = (rng.random(20_000) < sigmoid(z)).astype(int)
    platt = PlattScaling(targets="labels").fit(sigmoid(3 * z), y)
    assert platt.a == pytest.approx(1 / 3, abs=0.02)
    assert platt.b == pytest.approx(0, abs=0.05)


# --- 6. Isotonic regression ---------------------------------------------------------------------


def test_pav_examples():
    assert pool_adjacent_violators([1, 3, 2, 4]) == pytest.approx([1, 2.5, 2.5, 4])
    assert pool_adjacent_violators([0, 1, 0, 0, 1, 0, 1, 1]) == pytest.approx(
        [0, 1 / 3, 1 / 3, 1 / 3, 0.5, 0.5, 1, 1]
    )
    assert pool_adjacent_violators([3, 2, 1]) == pytest.approx([2, 2, 2])


@pytest.mark.parametrize("seed", range(4))
def test_pav_like_scikit_learn(seed):
    rng = np.random.default_rng(seed)
    v = rng.normal(size=200).cumsum() * 0.1 + rng.normal(size=200)
    w = rng.random(200) + 0.1
    assert pool_adjacent_violators(v) == pytest.approx(isotonic_regression(v))
    assert pool_adjacent_violators(v, w) == pytest.approx(isotonic_regression(v, sample_weight=w))
    assert np.all(np.diff(pool_adjacent_violators(v)) >= -1e-12)


@pytest.mark.parametrize("decimals", [None, 2])
@pytest.mark.parametrize("seed", range(3))
def test_isotonic_like_scikit_learn(decimals, seed):
    y, p = random_case(seed, decimals=decimals)
    p = p * 0.8 + 0.1  # fit on 0.1 to 0.9, then predict on -0.1 to 1.1 (outside: clipped)
    new = np.linspace(-0.1, 1.1, 241)
    ours = IsotonicRegression().fit(p, y)
    sk = SkIsotonic(out_of_bounds="clip").fit(p, y)
    assert ours.predict(new) == pytest.approx(sk.predict(new), abs=1e-12)
    assert ours.x_knots == pytest.approx(sk.X_thresholds_)
    assert ours.predict(new) == pytest.approx(
        sklearn_calibrated(p, y, np.clip(new, 0, 1), "isotonic"), abs=1e-12
    )


def test_isotonic_never_goes_down_and_keeps_the_average():
    y, p = random_case(4)
    iso = IsotonicRegression().fit(p, y)
    fitted = iso.predict(p)
    assert np.all(np.diff(iso.y_knots) >= 0)
    assert fitted.mean() == pytest.approx(np.mean(y))  # each step is the mean of its labels


# --- 7. Bad inputs ------------------------------------------------------------------------------


def test_bad_inputs():
    with pytest.raises(ValueError):
        reliability_table([0, 1], [0.2])  # lengths differ
    with pytest.raises(ValueError):
        reliability_table([0, 2], [0.2, 0.4])  # a label that is not 0 or 1
    with pytest.raises(ValueError):
        brier_score([0, 1], [0.2, 1.4])  # a probability above 1
    with pytest.raises(ValueError):
        bin_edges([0.2], 10, "even")  # unknown strategy
    with pytest.raises(ValueError):
        PlattScaling().fit([0.2, 0.4], [1, 1])  # one class only
    with pytest.raises(RuntimeError):
        PlattScaling().predict([0.2])  # not fitted
    with pytest.raises(RuntimeError):
        IsotonicRegression().predict([0.2])
    with pytest.raises(ValueError):
        pool_adjacent_violators([1, 2], [1, 0])  # a weight of 0
