"""Tests for the settings and the evaluation of the late-delivery model.

From 'Python that other people can read': settings.py (Settings) and evaluate.py
(calibration_error, Evaluation, evaluate). No database and no model: made-up labels and
probabilities, checked against scikit-learn, against the hand-written calibration error of
src/scratch/metrics/calibration.py, and against caught_in_top() and threshold.py.
"""

import dataclasses

import numpy as np
import pandas as pd
import pytest
from sklearn.metrics import brier_score_loss, roc_auc_score

from orbit.models.delivery.evaluate import calibration_error, evaluate
from orbit.models.delivery.features import FEATURES
from orbit.models.delivery.settings import DEFAULTS, MODEL_FILE, Settings
from orbit.models.delivery.split import CUT_DATE
from orbit.models.delivery.threshold import CALL_SHARE, PRICES, best_threshold, total_cost
from orbit.models.delivery.train import TOP_SHARE, caught_in_top
from scratch.metrics.calibration import expected_calibration_error

# --- Settings ------------------------------------------------------------------------------


def test_the_defaults_are_the_model_of_the_course():
    settings = Settings()
    assert settings == DEFAULTS  # dataclasses compare field by field
    assert list(settings.features) == FEATURES
    assert settings.cut_date == CUT_DATE
    assert (settings.alpha, settings.threshold, settings.calibration_bins) == (1.0, 0.5, 10)
    assert settings.call_share == CALL_SHARE == TOP_SHARE == 0.05  # one number, one source
    assert settings.model_file == MODEL_FILE


def test_settings_are_frozen_and_replace_makes_a_new_one():
    settings = Settings()
    with pytest.raises(dataclasses.FrozenInstanceError):
        settings.alpha = 3.0  # type: ignore[misc]
    stronger = dataclasses.replace(settings, alpha=10.0)
    assert stronger.alpha == 10.0 and settings.alpha == 1.0  # the old one is unchanged


@pytest.mark.parametrize(
    "bad",
    [
        {"features": ()},
        {"alpha": -1.0},
        {"threshold": 1.5},
        {"call_share": 0.0},
        {"calibration_bins": 0},
    ],
)
def test_settings_refuse_values_that_make_no_sense(bad):
    with pytest.raises(ValueError):
        Settings(**bad)


# --- The calibration error ------------------------------------------------------------------


def made_up(seed, n=2_000, ties=False):
    """Labels (about 8% late) and probabilities that lean towards the late orders."""
    rng = np.random.default_rng(seed)
    y = (rng.random(n) < 0.08).astype(int)
    p = np.clip(rng.normal(0.08 + 0.06 * y, 0.04), 0.001, 0.999)
    if ties:
        p = np.round(p, 2)  # many equal probabilities: some bins stay empty
    return y, p


def test_the_worked_example_of_the_docstring():
    y = np.array([0, 0, 0, 0, 1, 1, 1, 1, 0, 0])
    p = np.array([0.1] * 5 + [0.5] * 5)
    assert calibration_error(y, p, 2) == pytest.approx(0.1)


@pytest.mark.parametrize("seed", [0, 1, 2])
@pytest.mark.parametrize("ties", [False, True])
@pytest.mark.parametrize("n_bins", [1, 5, 10, 20])
def test_calibration_error_equals_the_hand_written_one(seed, ties, n_bins):
    y, p = made_up(seed, ties=ties)
    ours = calibration_error(y, p, n_bins)
    assert ours == pytest.approx(expected_calibration_error(y, p, n_bins, "quantile"))


# --- evaluate() -----------------------------------------------------------------------------


def test_evaluate_on_ten_orders():
    labels = np.array([1, 0, 0, 1, 0, 0, 0, 0, 0, 0])
    probabilities = np.array([0.9, 0.6, 0.3, 0.2, 0.1, 0.1, 0.1, 0.05, 0.05, 0.01])
    result = evaluate(labels, probabilities, Settings(call_share=0.2, calibration_bins=2))
    assert (result.orders, result.late) == (10, 2)
    assert (result.called, result.caught, result.right) == (2, 1, 8)  # 0.9 and 0.6 called
    assert (result.flagged, result.caught_in_top) == (2, 1)
    # Leo's list of 2: TP 1, FP 1, FN 1, TN 7 -> 20 + 5 + 80 = 105; nobody: 2 x 80 = 160.
    assert (result.cost_of_list, result.cost_of_nobody, result.saving) == (105, 160, 55)
    assert result.accuracy == pytest.approx(0.8)
    assert result.baseline_accuracy == pytest.approx(0.8)


@pytest.mark.parametrize("seed", [0, 1])
def test_evaluate_agrees_with_the_libraries_and_the_older_helpers(seed):
    y, p = made_up(seed, ties=True)
    settings = Settings()
    result = evaluate(y, p, settings)
    assert result.auc == pytest.approx(roc_auc_score(y, p))
    assert result.brier == pytest.approx(brier_score_loss(y, p))
    assert result.mean_probability == pytest.approx(p.mean())
    assert result.calibration_error == pytest.approx(
        expected_calibration_error(y, p, 10, "quantile")
    )
    # Leo's list is caught_in_top() of train.py with the ties shared fairly (since 'A stronger
    # model takes over'; these made-up probabilities have ties on purpose).
    flagged, caught = caught_in_top(pd.Series(y), p, settings.call_share, ties="fair")
    assert (result.flagged, result.caught_in_top) == (flagged, pytest.approx(caught))
    # At the threshold: the rule of predict(), "above 0.5".
    assert result.called == int((p > 0.5).sum())
    # Its cost is total_cost() of threshold.py on the four boxes.
    fp = flagged - caught
    expected = total_cost(caught, fp, y.sum() - caught, len(y) - y.sum() - fp, PRICES)
    assert result.cost_of_list == pytest.approx(expected)


def test_the_list_costs_no_less_than_the_cheapest_line_of_the_same_length():
    y, p = made_up(3)
    result = evaluate(y, p)
    cheapest = best_threshold(y, p, PRICES, max_called=result.flagged)
    assert cheapest.cost <= result.cost_of_list


def test_evaluate_refuses_arrays_that_do_not_fit():
    with pytest.raises(ValueError):
        evaluate(np.array([1, 0, 1]), np.array([0.5, 0.5]))
    with pytest.raises(ValueError):
        evaluate(np.array([]), np.array([]))
