"""The four boxes of a yes/no model and the scores built from them: precision, recall, F1
('Precision and recall').

Every prediction of a yes/no model lands in one of four boxes. "Positive" is the answer we
look for (an order that is late), not a good thing:
    caught             true positive (TP)   the model said yes, and the truth is yes
    missed             false negative (FN)  the model said no, and the truth is yes
    false alarm        false positive (FP)  the model said yes, and the truth is no
    correctly ignored  true negative (TN)   the model said no, and the truth is no
The scores of this file are all fractions of these four counts.

Use it from Python:

    import numpy as np
    from scratch.metrics.classification import (
        at_threshold, confusion_counts, precision, recall, f1, binary_scores, averaged,
    )

    truth = np.array([1, 1, 1, 0, 0, 0, 0, 0, 0, 0])        # 3 late orders of 10
    flagged = np.array([1, 1, 0, 1, 1, 0, 0, 0, 0, 0])      # the model flags 4
    c = confusion_counts(truth, flagged)                    # Counts(tp=2, fp=2, fn=1, tn=5)
    print(precision(c.tp, c.fp), recall(c.tp, c.fn))       # 0.5 0.6667
    print(f1(c.tp, c.fp, c.fn))                             # 0.5714
    print(binary_scores(truth, at_threshold(np.linspace(0.9, 0, 10), 0.5)))
    print(averaged(["a", "b", "b"], ["a", "a", "b"], average="macro"))

What this file does:
    1. at_threshold() and top_k() turn probabilities into yes/no answers: above a threshold,
       or the k highest (a list of fixed length, such as Leo's 930 calls).
    2. confusion_counts() sorts the predictions of a yes/no model into the four boxes, and
       confusion_matrix() builds the table of counts for any number of classes, with the
       truth on the rows and the prediction on the columns, as scikit-learn does.
    3. precision(), recall(), f1(), fbeta(), accuracy() and specificity() compute the scores
       from the counts; harmonic_mean() is the mean that F1 uses.
    4. binary_scores() and scores_at_threshold() give all of them at once for one model.
    5. per_class() and averaged() do the same for many classes: one precision, recall and F
       per class, and their macro, micro and weighted averages.

Words used below:
    label           the true answer of an example: 1 (yes, late) or 0 (no, on time)
    prediction      the model's answer for the example, 1 or 0
    threshold       the probability above which the answer is 1
    precision       TP / (TP + FP): of the examples called yes, the share that really were
    recall          TP / (TP + FN): of the examples that really were yes, the share found
    specificity     TN / (TN + FP): of the examples that really were no, the share left alone
    accuracy        (TP + TN) / all: the share of answers that are right
    harmonic mean   2ab / (a + b): a mean pulled towards the smaller of the two numbers
    F1              the harmonic mean of precision and recall = 2TP / (2TP + FP + FN)
    F-beta          a mean of precision and recall in which recall counts beta times as much
    zero_division   the number returned when a score would divide 0 by 0 (no example was
                    called yes, or no example is yes); scikit-learn's default "warn" returns
                    0 with a warning, and also accepts 0.0, 1.0 and NaN
    NaN             "not a number": numpy's mark for a missing or undefined value
    support         the number of examples whose true class is this class
    macro average   the plain mean of the per-class scores: every class counts the same
    micro average   the score of the summed counts of all classes: every example counts the
                    same (for one label per example, micro precision = micro recall = accuracy)
    weighted average  the mean of the per-class scores weighted by their support

The rule of scratch: NumPy only. tests/test_scratch_metrics_classification.py compares every
function with scikit-learn (sklearn.metrics: confusion_matrix, precision_score, recall_score,
f1_score, fbeta_score, accuracy_score, precision_recall_fscore_support), also on the edge
cases with nothing to divide.
"""

from typing import NamedTuple

import numpy as np


class Counts(NamedTuple):
    """The four boxes of a yes/no model: how many examples landed in each."""

    tp: int  # caught: said yes, truth yes
    fp: int  # false alarm: said yes, truth no
    fn: int  # missed: said no, truth yes
    tn: int  # correctly ignored: said no, truth no

    @property
    def total(self) -> int:
        """All the examples: the four boxes together."""
        return self.tp + self.fp + self.fn + self.tn


class PerClass(NamedTuple):
    """One precision, recall, F-score and support per class, in the order of `labels`."""

    labels: np.ndarray
    precision: np.ndarray
    recall: np.ndarray
    fscore: np.ndarray
    support: np.ndarray


# ---------------------------------------------------------------------------------------------
# 1. From probabilities to yes/no answers
# ---------------------------------------------------------------------------------------------


def at_threshold(scores, threshold: float = 0.5) -> np.ndarray:
    """1 where the score is strictly above the threshold, 0 elsewhere.

    In:  scores (probabilities or any numbers), one per example; a threshold.
    Out: an array of 0s and 1s. "Strictly above", as scikit-learn's predict(): at the
         threshold 0.5 a probability of exactly 0.5 gives 0.
    Example: at_threshold([0.9, 0.5, 0.2], 0.4) -> [1, 1, 0].
    """
    return (np.asarray(scores, dtype=np.float64) > threshold).astype(np.int64)


def top_k(scores, k: int) -> np.ndarray:
    """1 for the k examples with the highest scores, 0 for the others.

    In:  scores, one per example; k, how many to flag (a list of fixed length, such as the
         930 customers Leo's team can call).
    Out: an array of 0s and 1s with exactly k ones. Ties are broken by position (the stable
         sort keeps the earlier example first), so the result is the same on every run.
    Example: top_k([0.2, 0.9, 0.5], 2) -> [0, 1, 1].
    """
    scores = np.asarray(scores, dtype=np.float64)
    flagged = np.zeros(len(scores), dtype=np.int64)
    # argsort of -scores lists the positions from the highest score down.
    flagged[np.argsort(-scores, kind="stable")[:k]] = 1
    return flagged


# ---------------------------------------------------------------------------------------------
# 2. The four boxes, and the table of counts
# ---------------------------------------------------------------------------------------------


def _as_binary(values, name: str) -> np.ndarray:
    """The values as an array of 0s and 1s; a ValueError if anything else is in it."""
    array = np.asarray(values)
    if array.dtype == bool:
        array = array.astype(np.int64)
    if not np.isin(array, [0, 1]).all():
        raise ValueError(f"{name} must hold only 0 and 1 (1 = the positive class)")
    return array


def confusion_counts(y_true, y_pred) -> Counts:
    """Sort the predictions of a yes/no model into the four boxes, and count each box.

    In:  y_true, the true labels; y_pred, the model's answers; both 0 or 1 (or True/False),
         one per example, in the same order.
    Out: Counts(tp, fp, fn, tn).
    Example: truth [1, 1, 0, 0], answers [1, 0, 1, 0] -> Counts(tp=1, fp=1, fn=1, tn=1).
    """
    y_true, y_pred = _as_binary(y_true, "y_true"), _as_binary(y_pred, "y_pred")
    if y_true.shape != y_pred.shape:
        raise ValueError("y_true and y_pred must have one value per example each")
    # Each line is a mask (True where both conditions hold), and the sum counts the Trues.
    tp = int(np.sum((y_true == 1) & (y_pred == 1)))
    fp = int(np.sum((y_true == 0) & (y_pred == 1)))
    fn = int(np.sum((y_true == 1) & (y_pred == 0)))
    tn = int(np.sum((y_true == 0) & (y_pred == 0)))
    return Counts(tp, fp, fn, tn)


def confusion_matrix(y_true, y_pred, labels=None) -> np.ndarray:
    """The table of counts: row i, column j = examples of true class i predicted as class j.

    In:  y_true and y_pred, one label per example (numbers or texts); labels, the classes in
         the order of the rows and columns (by default every label that appears, sorted).
    Out: a K × K array of whole numbers. The truth is on the ROWS and the prediction on the
         COLUMNS, as in scikit-learn. For labels 0 and 1 that gives
             [[TN, FP],
              [FN, TP]]
         with the negative class first. Examples whose label is not in `labels` are left out.
    """
    y_true, y_pred = np.asarray(y_true), np.asarray(y_pred)
    if labels is None:
        labels = np.unique(np.concatenate([y_true, y_pred]))
    labels = np.asarray(labels)
    index = {label: i for i, label in enumerate(labels.tolist())}
    # The row and column number of every example; -1 for a label outside `labels`.
    rows = np.array([index.get(v, -1) for v in y_true.tolist()], dtype=np.int64)
    cols = np.array([index.get(v, -1) for v in y_pred.tolist()], dtype=np.int64)
    keep = (rows >= 0) & (cols >= 0)
    matrix = np.zeros((len(labels), len(labels)), dtype=np.int64)
    # np.add.at adds 1 at each (row, col) pair, also when the same pair comes many times.
    np.add.at(matrix, (rows[keep], cols[keep]), 1)
    return matrix


# ---------------------------------------------------------------------------------------------
# 3. The scores, from the counts
# ---------------------------------------------------------------------------------------------


def _divide(top: float, bottom: float, zero_division: float) -> float:
    """top / bottom, or zero_division when bottom is 0 (a score that is not defined)."""
    return float(zero_division) if bottom == 0 else float(top / bottom)


def precision(tp: int, fp: int, zero_division: float = 0.0) -> float:
    """TP / (TP + FP): of the examples the model called yes, the share that really were yes.

    Undefined when the model called nothing yes (TP + FP = 0): then zero_division is
    returned. Example: 76 caught among 930 calls (854 false alarms) -> 76 / 930 = 0.0817.
    """
    return _divide(tp, tp + fp, zero_division)


def recall(tp: int, fn: int, zero_division: float = 0.0) -> float:
    """TP / (TP + FN): of the examples that really were yes, the share the model found.

    Undefined when no example is yes (TP + FN = 0): then zero_division is returned.
    Example: 76 caught of 672 late orders (596 missed) -> 76 / 672 = 0.1131.
    """
    return _divide(tp, tp + fn, zero_division)


def specificity(tn: int, fp: int, zero_division: float = 0.0) -> float:
    """TN / (TN + FP): of the examples that really were no, the share the model left alone.

    Also called the true negative rate: recall of the negative class.
    Example: 17,077 left alone of 17,931 on-time orders -> 0.9524.
    """
    return _divide(tn, tn + fp, zero_division)


def accuracy(tp: int, fp: int, fn: int, tn: int) -> float:
    """(TP + TN) / all: the share of answers that are right. 0.0 for no examples at all."""
    return _divide(tp + tn, tp + fp + fn + tn, 0.0)


def harmonic_mean(a: float, b: float) -> float:
    """2ab / (a + b): the mean F1 uses, pulled towards the smaller number; 0 if both are 0.

    Example: harmonic_mean(1.0, 0.0361) = 0.0697, while the plain mean is 0.518.
    """
    return _divide(2 * a * b, a + b, 0.0)


def fbeta(tp: int, fp: int, fn: int, beta: float, zero_division: float = 0.0) -> float:
    """The F-beta score: (1 + β²) TP / ((1 + β²) TP + β² FN + FP).

    The same number as (1 + β²) P R / (β² P + R) for precision P and recall R, written with
    the counts so that it stays defined when only one of P and R is. beta = 1 gives F1;
    beta = 2 counts recall twice as much as precision, beta = 0.5 half as much. Undefined
    (zero_division) only when TP, FP and FN are all 0, as in scikit-learn.
    """
    b2 = beta * beta
    return _divide((1 + b2) * tp, (1 + b2) * tp + b2 * fn + fp, zero_division)


def f1(tp: int, fp: int, fn: int, zero_division: float = 0.0) -> float:
    """F1 = 2TP / (2TP + FP + FN): the harmonic mean of precision and recall.

    Example: 2 caught, 2 false alarms, 1 missed -> 4 / 7 = 0.5714, the harmonic mean of
    precision 0.5 and recall 0.6667.
    """
    return _divide(2 * tp, 2 * tp + fp + fn, zero_division)


# ---------------------------------------------------------------------------------------------
# 4. All the scores of one yes/no model at once
# ---------------------------------------------------------------------------------------------


def binary_scores(y_true, y_pred, beta: float = 1.0, zero_division: float = 0.0) -> dict:
    """The four counts and every score of this file for one yes/no model.

    Out: a dict with tp, fp, fn, tn, precision, recall, f1, fbeta (with the given beta),
         accuracy and specificity.
    """
    c = confusion_counts(y_true, y_pred)
    return {
        **c._asdict(),
        "precision": precision(c.tp, c.fp, zero_division),
        "recall": recall(c.tp, c.fn, zero_division),
        "f1": f1(c.tp, c.fp, c.fn, zero_division),
        "fbeta": fbeta(c.tp, c.fp, c.fn, beta, zero_division),
        "accuracy": accuracy(*c),
        "specificity": specificity(c.tn, c.fp, zero_division),
    }


def scores_at_threshold(
    y_true, scores, threshold: float = 0.5, beta: float = 1.0, zero_division: float = 0.0
) -> dict:
    """binary_scores() of the answers "yes when the score is above the threshold"."""
    return binary_scores(y_true, at_threshold(scores, threshold), beta, zero_division)


# ---------------------------------------------------------------------------------------------
# 5. Many classes: one score per class, and three ways to average them
# ---------------------------------------------------------------------------------------------


def _divide_arrays(top: np.ndarray, bottom: np.ndarray, zero_division: float) -> np.ndarray:
    """top / bottom element by element, with zero_division where bottom is 0."""
    out = np.full(top.shape, float(zero_division))
    np.divide(top, bottom, out=out, where=bottom != 0)
    return out


def _class_counts(y_true, y_pred, labels):
    """For every class k of labels: (labels, TP, TP + FP, TP + FN) as float arrays.

    TP of class k counts the examples of class k predicted as k (the diagonal cell of the
    confusion matrix); TP + FP counts every example predicted as k (its COLUMN); TP + FN
    counts every example truly of class k (its ROW, the support). Each class is counted on
    its own, so an example whose other label is outside `labels` still counts for its class.
    """
    y_true, y_pred = np.asarray(y_true), np.asarray(y_pred)
    if labels is None:
        labels = np.unique(np.concatenate([y_true, y_pred]))
    labels = np.asarray(labels)
    tp = np.array([np.sum((y_true == k) & (y_pred == k)) for k in labels], dtype=np.float64)
    predicted = np.array([np.sum(y_pred == k) for k in labels], dtype=np.float64)
    true = np.array([np.sum(y_true == k) for k in labels], dtype=np.float64)
    return labels, tp, predicted, true


def per_class(
    y_true, y_pred, labels=None, beta: float = 1.0, zero_division: float = 0.0
) -> PerClass:
    """Precision, recall and F-beta of every class, each class in turn taken as "the yes".

    In:  y_true and y_pred, one label per example; labels as in confusion_matrix().
    Out: PerClass(labels, precision, recall, fscore, support), one value per class.
    Precision of class k = its diagonal cell ÷ its column sum; recall = diagonal ÷ row sum.
    """
    labels, tp, predicted, true = _class_counts(y_true, y_pred, labels)
    b2 = beta * beta
    return PerClass(
        labels=labels,
        precision=_divide_arrays(tp, predicted, zero_division),
        recall=_divide_arrays(tp, true, zero_division),
        # (1 + β²) TP / ((1 + β²) TP + β² FN + FP) = (1 + β²) TP / (β² (TP + FN) + (TP + FP))
        fscore=_divide_arrays((1 + b2) * tp, b2 * true + predicted, zero_division),
        support=true.astype(np.int64),
    )


def averaged(
    y_true,
    y_pred,
    average: str = "macro",
    labels=None,
    beta: float = 1.0,
    zero_division: float = 0.0,
) -> tuple[float, float, float]:
    """One precision, recall and F-beta for a model with many classes.

    average:
        "macro"     the plain mean of the per-class scores: a rare class counts as much as a
                    common one
        "weighted"  the mean of the per-class scores weighted by support (the number of
                    examples of each class): common classes count more
        "micro"     add up TP, FP and FN over all classes first, then compute the scores once:
                    every example counts the same; with one label per example, micro
                    precision = micro recall = micro F = accuracy
    A per-class score that is undefined and set to NaN by zero_division is left out of the
    macro and weighted means, as scikit-learn does.
    Out: (precision, recall, fscore).
    """
    scores = per_class(y_true, y_pred, labels, beta, zero_division)
    if average == "micro":
        # Add up the counts of all the classes, then compute each score once.
        _, tp, predicted, true = _class_counts(y_true, y_pred, labels)
        tp, predicted, true = tp.sum(), predicted.sum(), true.sum()
        b2 = beta * beta
        return (
            _divide(tp, predicted, zero_division),
            _divide(tp, true, zero_division),
            _divide((1 + b2) * tp, b2 * true + predicted, zero_division),
        )
    if average == "macro":
        weights = np.ones(len(scores.labels))
    elif average == "weighted":
        weights = scores.support.astype(np.float64)
    else:
        raise ValueError('average must be "macro", "micro" or "weighted"')

    def mean(values: np.ndarray) -> float:
        keep = ~np.isnan(values)  # leave out the scores set to NaN
        if not keep.any() or weights[keep].sum() == 0:
            return float(zero_division)
        return float(np.average(values[keep], weights=weights[keep]))

    return mean(scores.precision), mean(scores.recall), mean(scores.fscore)
