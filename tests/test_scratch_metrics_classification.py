"""Tests for scratch.metrics.classification, the four boxes and scores of 'Precision and recall'.

The reference: scikit-learn's sklearn.metrics (confusion_matrix, precision_score,
recall_score, f1_score, fbeta_score, accuracy_score, precision_recall_fscore_support), on
random labels and on the edge cases where a score divides 0 by 0, plus the worked examples
of the page (ten made-up orders, Leo's 930 calls). No test needs a graphics card, a model or
a database.
"""

import warnings

import numpy as np
import pytest
from sklearn import metrics
from sklearn.exceptions import UndefinedMetricWarning

from scratch.metrics.classification import (
    Counts,
    accuracy,
    at_threshold,
    averaged,
    binary_scores,
    confusion_counts,
    confusion_matrix,
    f1,
    fbeta,
    harmonic_mean,
    per_class,
    precision,
    recall,
    scores_at_threshold,
    specificity,
    top_k,
)

# The page's ten made-up orders: 3 late, the model flags 4, 2 of them late.
TRUTH = np.array([1, 1, 1, 0, 0, 0, 0, 0, 0, 0])
FLAGGED = np.array([1, 1, 0, 1, 1, 0, 0, 0, 0, 0])


def random_binary(seed: int, n: int = 500, positive_share: float = 0.1):
    """Random labels and random answers of a weak model, from a fixed seed."""
    rng = np.random.default_rng(seed)
    y_true = (rng.random(n) < positive_share).astype(int)
    y_pred = (rng.random(n) < 0.15).astype(int)
    return y_true, y_pred


def test_the_page_example_of_ten_orders():
    c = confusion_counts(TRUTH, FLAGGED)
    assert c == Counts(tp=2, fp=2, fn=1, tn=5)
    assert c.total == 10
    assert precision(c.tp, c.fp) == 0.5
    assert recall(c.tp, c.fn) == pytest.approx(2 / 3)
    assert f1(c.tp, c.fp, c.fn) == pytest.approx(4 / 7)
    assert accuracy(*c) == 0.7
    assert specificity(c.tn, c.fp) == pytest.approx(5 / 7)


def test_leos_930_calls_from_the_page():
    # 76 caught, 854 false alarms, 596 missed, 17,077 correctly ignored.
    assert precision(76, 854) == pytest.approx(0.08172, abs=1e-5)
    assert recall(76, 596) == pytest.approx(0.11310, abs=1e-5)
    assert f1(76, 854, 596) == pytest.approx(152 / 1602)
    assert accuracy(76, 854, 596, 17_077) == pytest.approx(17_153 / 18_603)


def test_f1_is_the_harmonic_mean_not_the_plain_mean():
    # "Always late" on the exam: precision 672 / 18,603, recall 1.
    p, r = 672 / 18_603, 1.0
    assert harmonic_mean(p, r) == pytest.approx(f1(672, 18_603 - 672, 0))
    assert harmonic_mean(p, r) < 0.07 < (p + r) / 2
    assert harmonic_mean(0.0, 0.0) == 0.0


@pytest.mark.parametrize("seed", range(10))
def test_counts_and_scores_equal_scikit_learn(seed):
    y_true, y_pred = random_binary(seed)
    tn, fp, fn, tp = metrics.confusion_matrix(y_true, y_pred, labels=[0, 1]).ravel()
    assert confusion_counts(y_true, y_pred) == Counts(tp, fp, fn, tn)
    c = confusion_counts(y_true, y_pred)
    assert precision(c.tp, c.fp) == pytest.approx(metrics.precision_score(y_true, y_pred))
    assert recall(c.tp, c.fn) == pytest.approx(metrics.recall_score(y_true, y_pred))
    assert f1(c.tp, c.fp, c.fn) == pytest.approx(metrics.f1_score(y_true, y_pred))
    assert accuracy(*c) == pytest.approx(metrics.accuracy_score(y_true, y_pred))
    # Specificity is the recall of the negative class.
    assert specificity(c.tn, c.fp) == pytest.approx(
        metrics.recall_score(y_true, y_pred, pos_label=0)
    )
    for beta in (0.5, 2.0, 3.0):
        assert fbeta(c.tp, c.fp, c.fn, beta) == pytest.approx(
            metrics.fbeta_score(y_true, y_pred, beta=beta)
        )


def test_f1_equals_the_harmonic_mean_of_precision_and_recall():
    y_true, y_pred = random_binary(3)
    c = confusion_counts(y_true, y_pred)
    p, r = precision(c.tp, c.fp), recall(c.tp, c.fn)
    assert f1(c.tp, c.fp, c.fn) == pytest.approx(harmonic_mean(p, r))
    assert fbeta(c.tp, c.fp, c.fn, 1.0) == pytest.approx(f1(c.tp, c.fp, c.fn))
    assert fbeta(c.tp, c.fp, c.fn, 2.0) == pytest.approx(5 * p * r / (4 * p + r))


def test_booleans_are_accepted_and_other_labels_refused():
    assert confusion_counts(TRUTH == 1, FLAGGED == 1) == Counts(2, 2, 1, 5)
    with pytest.raises(ValueError):
        confusion_counts([0, 2], [0, 1])
    with pytest.raises(ValueError):
        confusion_counts([0, 1, 1], [0, 1])


@pytest.mark.parametrize("zero_division", [0.0, 1.0, np.nan])
def test_no_predicted_positives_like_scikit_learn(zero_division):
    # The model calls nothing late: precision is 0 / 0.
    y_true, y_pred = [1, 0, 1, 0], [0, 0, 0, 0]
    c = confusion_counts(y_true, y_pred)
    ours = [precision(c.tp, c.fp, zero_division), f1(c.tp, c.fp, c.fn, zero_division)]
    theirs = [
        metrics.precision_score(y_true, y_pred, zero_division=zero_division),
        metrics.f1_score(y_true, y_pred, zero_division=zero_division),
    ]
    np.testing.assert_equal(ours, theirs)  # NaN equals NaN here
    assert f1(c.tp, c.fp, c.fn, zero_division) == 0.0  # 2·0 / (0 + 0 + 2) is defined


@pytest.mark.parametrize("zero_division", [0.0, 1.0, np.nan])
def test_no_positives_like_scikit_learn(zero_division):
    for y_pred in ([0, 1, 0, 0], [0, 0, 0, 0]):
        y_true = [0, 0, 0, 0]
        c = confusion_counts(y_true, y_pred)
        ours = [
            precision(c.tp, c.fp, zero_division),
            recall(c.tp, c.fn, zero_division),
            f1(c.tp, c.fp, c.fn, zero_division),
        ]
        theirs = [
            metrics.precision_score(y_true, y_pred, zero_division=zero_division),
            metrics.recall_score(y_true, y_pred, zero_division=zero_division),
            metrics.f1_score(y_true, y_pred, zero_division=zero_division),
        ]
        np.testing.assert_equal(ours, theirs)


def test_scikit_learn_warns_where_ours_returns_zero_division_quietly():
    with pytest.warns(UndefinedMetricWarning):
        assert metrics.precision_score([1, 0], [0, 0]) == 0.0
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        assert precision(0, 0) == 0.0


def test_at_threshold_is_strictly_above_and_top_k_is_stable():
    assert at_threshold([0.9, 0.5, 0.2], 0.4).tolist() == [1, 1, 0]
    assert at_threshold([0.5, 0.50001], 0.5).tolist() == [0, 1]
    assert top_k([0.2, 0.9, 0.5], 2).tolist() == [0, 1, 1]
    assert top_k([0.3, 0.3, 0.3], 2).tolist() == [1, 1, 0]
    assert top_k([0.3, 0.1], 0).tolist() == [0, 0]


def test_scores_at_threshold_and_binary_scores():
    probabilities = np.array([0.9, 0.8, 0.3, 0.7, 0.6, 0.2, 0.1, 0.1, 0.05, 0.0])
    out = scores_at_threshold(TRUTH, probabilities, 0.5, beta=2.0)
    assert out == binary_scores(TRUTH, FLAGGED, beta=2.0)
    assert (out["tp"], out["fp"], out["fn"], out["tn"]) == (2, 2, 1, 5)
    assert out["fbeta"] == pytest.approx(metrics.fbeta_score(TRUTH, FLAGGED, beta=2.0))


@pytest.mark.parametrize("seed", range(5))
def test_confusion_matrix_equals_scikit_learn(seed):
    rng = np.random.default_rng(seed)
    y_true = rng.integers(0, 4, size=300)
    y_pred = rng.integers(0, 4, size=300)
    np.testing.assert_array_equal(
        confusion_matrix(y_true, y_pred), metrics.confusion_matrix(y_true, y_pred)
    )
    # Given labels in another order, and a label that never appears.
    labels = [3, 0, 2, 1, 7]
    np.testing.assert_array_equal(
        confusion_matrix(y_true, y_pred, labels),
        metrics.confusion_matrix(y_true, y_pred, labels=labels),
    )
    # A subset of the labels: examples outside them are left out.
    np.testing.assert_array_equal(
        confusion_matrix(y_true, y_pred, [0, 2]),
        metrics.confusion_matrix(y_true, y_pred, labels=[0, 2]),
    )


def test_binary_confusion_matrix_has_truth_on_rows_negatives_first():
    matrix = confusion_matrix(TRUTH, FLAGGED)
    assert matrix.tolist() == [[5, 2], [1, 2]]  # [[TN, FP], [FN, TP]]
    assert confusion_matrix(["b", "a", "b"], ["b", "b", "a"]).tolist() == [[0, 1], [1, 1]]


def random_classes(seed: int, n: int = 400):
    """Text labels of five classes of different sizes, and a weak model's answers."""
    rng = np.random.default_rng(seed)
    names = np.array(["auto", "bed", "sports", "toys", "watches"])
    y_true = names[rng.choice(5, size=n, p=[0.4, 0.25, 0.2, 0.1, 0.05])]
    right = rng.random(n) < 0.5
    y_pred = np.where(right, y_true, names[rng.choice(5, size=n, p=[0.5, 0.3, 0.2, 0.0, 0.0])])
    return y_true, y_pred


@pytest.mark.parametrize("seed", range(5))
def test_per_class_and_averages_equal_scikit_learn(seed):
    y_true, y_pred = random_classes(seed)
    ours = per_class(y_true, y_pred)
    p, r, f, s = metrics.precision_recall_fscore_support(
        y_true, y_pred, average=None, zero_division=0.0
    )
    np.testing.assert_allclose(ours.precision, p)
    np.testing.assert_allclose(ours.recall, r)
    np.testing.assert_allclose(ours.fscore, f)
    np.testing.assert_array_equal(ours.support, s)
    for average in ("macro", "micro", "weighted"):
        for beta in (1.0, 2.0):
            theirs = metrics.precision_recall_fscore_support(
                y_true, y_pred, average=average, beta=beta, zero_division=0.0
            )[:3]
            np.testing.assert_allclose(
                averaged(y_true, y_pred, average, beta=beta), theirs, err_msg=average
            )


def test_micro_average_equals_accuracy_for_one_label_per_example():
    y_true, y_pred = random_classes(1)
    p, r, f = averaged(y_true, y_pred, "micro")
    assert p == r == f == pytest.approx(metrics.accuracy_score(y_true, y_pred))


@pytest.mark.parametrize("zero_division", [0.0, 1.0, np.nan])
def test_classes_never_predicted_or_never_true(zero_division):
    # "toys" and "watches" are never predicted; "pens" is predicted but never true.
    y_true = ["auto", "auto", "toys", "watches", "bed", "bed"]
    y_pred = ["auto", "bed", "auto", "pens", "bed", "bed"]
    ours = per_class(y_true, y_pred, zero_division=zero_division)
    theirs = metrics.precision_recall_fscore_support(
        y_true, y_pred, average=None, zero_division=zero_division
    )
    for a, b in zip(ours[1:4], theirs[:3], strict=True):
        np.testing.assert_allclose(a, b)
    for average in ("macro", "micro", "weighted"):
        theirs = metrics.precision_recall_fscore_support(
            y_true, y_pred, average=average, zero_division=zero_division
        )[:3]
        np.testing.assert_allclose(
            averaged(y_true, y_pred, average, zero_division=zero_division), theirs
        )


def test_a_subset_of_labels_like_scikit_learn():
    y_true, y_pred = random_classes(2)
    labels = ["bed", "toys"]
    for average in ("macro", "micro", "weighted"):
        theirs = metrics.precision_recall_fscore_support(
            y_true, y_pred, labels=labels, average=average, zero_division=0.0
        )[:3]
        np.testing.assert_allclose(averaged(y_true, y_pred, average, labels=labels), theirs)


def test_unknown_average_is_refused():
    with pytest.raises(ValueError):
        averaged([0, 1], [0, 1], average="samples")
