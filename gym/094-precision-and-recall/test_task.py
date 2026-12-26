"""Tests for your task of 'Precision and recall'.

Run: uv run pytest gym/094-precision-and-recall

What the tests check:
    1. confusion_counts() gives the page's ten orders (TP 2, FP 2, FN 1, TN 5) and the same
       four counts as scikit-learn's confusion_matrix on random labels.
    2. precision() and recall() give the page's numbers (0.5, 0.6667; Leo's 0.0817, 0.1131),
       equal scikit-learn's precision_score and recall_score, and return zero_division when
       there is nothing to divide.
    3. f1() gives 4 / 7, equals the harmonic mean of precision and recall and scikit-learn's
       f1_score, and stays defined (0) when only one of precision and recall is 0 / 0.

Words used below:
    pytest        the tool that finds the functions whose names start with test_ and runs them;
                  a test fails when one of its assert lines is false
    assert        "this must be true": assert 2 + 2 == 4 passes, assert 2 + 2 == 5 fails
    scikit-learn  the well-known library of ready-made models and scores, the reference here;
                  sklearn.metrics holds its scores
    approx        pytest.approx: equal up to tiny rounding differences
    parametrize   runs one test once for each value in a list (here: ten random seeds)
"""

import math

import numpy as np
import pytest
from sklearn import metrics
from task import Counts, confusion_counts, f1, precision, recall

TRUTH = [1, 1, 1, 0, 0, 0, 0, 0, 0, 0]
FLAGGED = [1, 1, 0, 1, 1, 0, 0, 0, 0, 0]


def random_labels(seed: int):
    """500 random labels (about 10% late) and a weak model's answers, from a fixed seed."""
    rng = np.random.default_rng(seed)
    return (rng.random(500) < 0.1).astype(int), (rng.random(500) < 0.15).astype(int)


def test_confusion_counts_of_the_ten_orders():
    assert confusion_counts(TRUTH, FLAGGED) == Counts(tp=2, fp=2, fn=1, tn=5)


@pytest.mark.parametrize("seed", range(10))
def test_confusion_counts_like_scikit_learn(seed):
    y_true, y_pred = random_labels(seed)
    tn, fp, fn, tp = metrics.confusion_matrix(y_true, y_pred, labels=[0, 1]).ravel()
    assert confusion_counts(y_true, y_pred) == Counts(tp, fp, fn, tn)


def test_precision_and_recall_of_the_page():
    assert precision(2, 2) == 0.5
    assert recall(2, 1) == pytest.approx(2 / 3)
    assert precision(76, 854) == pytest.approx(0.0817, abs=1e-4)  # Leo's 930 calls
    assert recall(76, 596) == pytest.approx(0.1131, abs=1e-4)


@pytest.mark.parametrize("seed", range(10))
def test_scores_like_scikit_learn(seed):
    y_true, y_pred = random_labels(seed)
    _tn, fp, fn, tp = metrics.confusion_matrix(y_true, y_pred, labels=[0, 1]).ravel()
    assert precision(tp, fp) == pytest.approx(metrics.precision_score(y_true, y_pred))
    assert recall(tp, fn) == pytest.approx(metrics.recall_score(y_true, y_pred))
    assert f1(tp, fp, fn) == pytest.approx(metrics.f1_score(y_true, y_pred))


def test_nothing_to_divide_returns_zero_division():
    assert precision(0, 0) == 0.0  # the model called nothing late
    assert precision(0, 0, zero_division=1.0) == 1.0
    assert math.isnan(precision(0, 0, zero_division=float("nan")))
    assert recall(0, 0, zero_division=1.0) == 1.0  # no order was late
    assert precision(0, 3) == 0.0  # three false alarms: defined, and 0
    assert f1(0, 0, 0, zero_division=1.0) == 1.0  # nothing late, nothing called


def test_f1_is_the_harmonic_mean():
    assert f1(2, 2, 1) == pytest.approx(4 / 7)
    p, r = precision(2, 2), recall(2, 1)
    assert f1(2, 2, 1) == pytest.approx(2 * p * r / (p + r))
    # "Always late" on the exam: the plain mean would be 0.518, F1 is 0.0697.
    assert f1(672, 17_931, 0) == pytest.approx(0.0697, abs=1e-4)
    # Nothing called late, but 2 late orders missed: precision is 0 / 0, F1 is still 0.
    assert f1(0, 0, 2, zero_division=1.0) == 0.0
