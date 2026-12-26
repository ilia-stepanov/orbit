"""The precision-recall curve and average precision, written by hand ('ROC or precision-recall?').

A model that gives every example a score (for Orbit Pay: a probability of "fraud") can be cut
at any threshold. Each threshold gives one pair of numbers, both from the four boxes of
'Precision and recall':
    recall    = TP / (TP + FN)   of the frauds, the share flagged (the same as the TPR of
                                 the ROC curve)
    precision = TP / (TP + FP)   of the flagged payments, the share that are frauds
The precision-recall curve (PR curve) is the line through these points for every threshold.
It comes from the same walk down the sorted scores as the ROC curve of 'ROC-AUC by hand';
only the second number differs: precision instead of the false positive rate. Precision
mixes the two classes, so the PR curve, unlike the ROC curve, moves when the positives
become rarer. Its floor is the base rate (the share of positives): a model that knows
nothing has a precision equal to the base rate at every recall.

Average precision (AP) is the one number that scikit-learn gives for the PR curve:
    AP = Σ (R_k - R_(k-1)) x P_k
"for every threshold k from the top down, the gain in recall times the precision there,
added up". It is NOT the area under the curve measured with trapezoids (straight lines
between the points): where two points of a PR curve lie far apart (a big tie, yes/no answers
instead of scores, the start point at recall 0), the straight line between them promises
precisions that no threshold reaches, so the trapezoid area can be far too optimistic.

Use it from Python:

    import numpy as np
    from scratch.metrics.pr import average_precision, point_at_recall, precision_recall_curve

    y = np.array([1, 0, 1, 0, 1, 0, 0, 0])                          # 3 positives, 5 negatives
    s = np.array([0.9, 0.8, 0.7, 0.6, 0.6, 0.4, 0.3, 0.2])          # one score each
    precision, recall, thresholds = precision_recall_curve(y, s)    # scikit-learn's layout
    print(average_precision(y, s))          # 0.7556 = 1/3 x 1 + 1/3 x 2/3 + 1/3 x 3/5
    print(point_at_recall(y, s, 0.8))       # the first threshold that catches 80%: 0.6

What this file does:
    1. walk_counts() sorts the scores from high to low and walks down the list with running
       counts of positives (TP) and negatives (FP) passed, one row per distinct score (equal
       scores cross the threshold together): the walk of 'ROC-AUC by hand'.
    2. precision_recall_curve() turns the counts into precision and recall, in the same
       layout as scikit-learn's precision_recall_curve (lowest threshold first, and the
       extra end point precision 1, recall 0).
    3. average_precision() adds up "gain in recall x precision" over the walk: scikit-learn's
       average_precision_score. mean_precision_at_positives() gets the same number another
       way: the mean, over the positives, of the precision at the place where each is found.
    4. pr_auc_trapezoid() measures the area under the PR curve with trapezoids instead, to
       show how much higher (too optimistic) that is.
    5. point_at_recall() finds the operating point for a recall target ("catch 80% of the
       frauds"): its threshold, its counts and its precision, from which the false alarms
       per fraud caught follow (FP / TP).

Words used below:
    score           a number per example; higher means "more likely positive"
    positive        the class we look for (fraud, 1); negative: the other (legitimate, 0)
    threshold       the score from which an example is flagged; as in scikit-learn's
                    precision_recall_curve and roc_curve, "flagged" means score >= threshold
    TP, FP, FN      caught positives, false alarms, missed positives
    base rate       the share of positives among all examples (n_pos / n)
    walk            going down the list sorted by score, one example at a time, counting
    tie             two or more examples with the same score: one step of the walk
    trapezoid       a strip with two parallel sides; area = width x the mean of the sides

The rule of scratch: NumPy only. tests/test_scratch_metrics_pr.py compares every function
with scikit-learn (sklearn.metrics: precision_recall_curve, average_precision_score, auc),
also with ties and on the edge cases.
"""

from typing import NamedTuple

import numpy as np

from scratch.metrics.roc import auc_trapezoid


class PRPoint(NamedTuple):
    """One operating point of the PR curve: a threshold and what it gives."""

    threshold: float  # flag every example with score >= threshold
    tp: int  # positives flagged (caught)
    fp: int  # negatives flagged (false alarms)
    precision: float  # tp / (tp + fp)
    recall: float  # tp / all positives

    @property
    def false_alarms_per_catch(self) -> float:
        """FP / TP: how many negatives are flagged for every positive caught."""
        return self.fp / self.tp if self.tp else float("inf")


# ---------------------------------------------------------------------------------------------
# 0. Checking the input
# ---------------------------------------------------------------------------------------------


def _labels_and_scores(y_true, scores) -> tuple[np.ndarray, np.ndarray]:
    """The labels as 0/1 integers and the scores as floats, after checking them.

    Raises ValueError when the labels are not 0/1, when the lengths differ, when a score is
    NaN, or when there is no positive at all: recall = TP / (TP + FN) would divide by zero.
    (A list with no negative is allowed: every precision is then 1.)
    """
    y = np.asarray(y_true)
    if y.dtype == bool:
        y = y.astype(np.int64)
    s = np.asarray(scores, dtype=np.float64)
    if y.shape != s.shape or y.ndim != 1:
        raise ValueError("y_true and scores must be two flat lists of the same length")
    if not np.isin(y, [0, 1]).all():
        raise ValueError("y_true must hold only 0 and 1 (1 = the positive class)")
    if np.isnan(s).any():
        raise ValueError("scores must not contain NaN")
    if y.sum() == 0:
        raise ValueError("the PR curve needs at least one positive: recall divides by them")
    return y.astype(np.int64), s


# ---------------------------------------------------------------------------------------------
# 1. The walk down the sorted scores
# ---------------------------------------------------------------------------------------------


def walk_counts(y_true, scores) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Running counts of positives and negatives passed, one row per distinct score.

    In:  y_true, 0 or 1 per example; scores, one number per example.
    Out: tp, fp, thresholds: three arrays of the same length, from the HIGHEST score down.
         Row i: flagging every example with score >= thresholds[i] catches tp[i] positives
         and raises fp[i] false alarms. Equal scores are one row (they cross together).
    Example: y [1, 0, 1, 0], scores [0.9, 0.8, 0.7, 0.1] ->
             tp [1, 1, 2, 2], fp [0, 1, 1, 2], thresholds [0.9, 0.8, 0.7, 0.1].
    """
    y, s = _labels_and_scores(y_true, scores)
    # 1. Sort from the highest score down; "stable" keeps equal scores in their original
    #    order, so the result never depends on chance.
    order = np.argsort(-s, kind="stable")
    s_sorted, y_sorted = s[order], y[order]
    # 2. Running totals: positives passed so far, negatives passed so far.
    tp = np.cumsum(y_sorted)
    fp = np.cumsum(1 - y_sorted)
    # 3. Keep the LAST position of each run of equal scores: a threshold cannot split a tie.
    last_of_run = np.r_[np.diff(s_sorted) != 0, True]
    return tp[last_of_run], fp[last_of_run], s_sorted[last_of_run]


# ---------------------------------------------------------------------------------------------
# 2. The curve
# ---------------------------------------------------------------------------------------------


def precision_recall_curve(y_true, scores) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """The PR curve in scikit-learn's layout: precision, recall, thresholds.

    In:  y_true, 0 or 1 per example; scores, one number per example.
    Out: precision and recall (one value per distinct score, plus one end point) and
         thresholds (the distinct scores), ordered from the LOWEST threshold up, as
         scikit-learn's precision_recall_curve returns them:
           precision[i], recall[i]  flag every example with score >= thresholds[i]
           precision[0]             the base rate (everything flagged), recall[0] = 1
           precision[-1] = 1, recall[-1] = 0, with no threshold: the curve's start on the
                                    recall-0 axis ("nothing flagged" has no precision, and
                                    scikit-learn writes 1 there by convention)
    Example: y [0, 0, 1, 1], scores [0.1, 0.4, 0.35, 0.8] ->
             precision [0.5, 0.667, 0.5, 1, 1], recall [1, 1, 0.5, 0.5, 0],
             thresholds [0.1, 0.35, 0.4, 0.8].
    """
    tp, fp, thresholds = walk_counts(y_true, scores)
    precision = tp / (tp + fp)  # never 0/0: each row has flagged at least one example
    recall = tp / tp[-1]  # tp[-1] = every positive (the whole list is flagged)
    # Walk order is from the highest threshold down; scikit-learn lists from the lowest up,
    # then appends the end point (precision 1, recall 0).
    return (
        np.r_[precision[::-1], 1.0],
        np.r_[recall[::-1], 0.0],
        thresholds[::-1],
    )


# ---------------------------------------------------------------------------------------------
# 3. One number for the curve: average precision, two ways
# ---------------------------------------------------------------------------------------------


def average_precision(y_true, scores) -> float:
    """Average precision: AP = Σ (R_k - R_(k-1)) x P_k over the walk, R_0 = 0.

    In:  labels and scores.
    Out: a number from 0 to 1: for each step of the walk, the recall it adds times the
         precision at that step, added up. Steps that add no positive add nothing. Equal to
         scikit-learn's average_precision_score (no interpolation, no trapezoids).
    Example: y [1, 0, 1, 0, 1, 0, 0, 0], scores [0.9, 0.8, 0.7, 0.6, 0.6, 0.4, 0.3, 0.2]:
             the recall rises by 1/3 at 0.9 (precision 1), at 0.7 (2/3) and at the tied 0.6
             (3/5): AP = (1 + 0.667 + 0.6) / 3 = 0.7556.
    """
    tp, fp, _ = walk_counts(y_true, scores)
    precision = tp / (tp + fp)
    recall = tp / tp[-1]
    gains = np.diff(np.r_[0.0, recall])  # R_k - R_(k-1), with R_0 = 0
    return float(np.sum(gains * precision))


def mean_precision_at_positives(y_true, scores) -> float:
    """The same AP read another way: the mean, over the positives, of the precision at the
    step of the walk where each positive is caught.

    Why it is the same: a step that catches m positives adds m / n_pos to the recall, so
    "gain x precision" gives each of those m positives the weight 1 / n_pos and the
    precision of that step. A tied group shares the precision at its end.
    """
    tp, fp, _ = walk_counts(y_true, scores)
    caught_here = np.diff(np.r_[0, tp])  # positives caught at each step (0 for most steps)
    precision = tp / (tp + fp)
    # np.repeat lists each step's precision once per positive caught there.
    return float(np.mean(np.repeat(precision, caught_here)))


def pr_auc_trapezoid(y_true, scores) -> float:
    """The area under the PR curve measured with trapezoids (straight lines between points).

    Shown to compare, not to use: the straight line between two distant points is too
    optimistic (see the module text): for a score equal for everybody it gives about
    (1 + base rate) / 2, while the average precision is the base rate. Equal to scikit-learn's auc(recall, precision) on the output of
    precision_recall_curve, including the start point (recall 0, precision 1).
    """
    precision, recall, _ = precision_recall_curve(y_true, scores)
    # auc_trapezoid needs x that never goes down: recall falls in this layout, so reverse.
    return auc_trapezoid(recall[::-1], precision[::-1])


# ---------------------------------------------------------------------------------------------
# 4. An operating point for a recall target
# ---------------------------------------------------------------------------------------------


def point_at_recall(y_true, scores, target: float) -> PRPoint:
    """The highest threshold that reaches at least `target` recall, and what it gives.

    In:  labels, scores, and a recall target from 0 to 1 (0.8 = "catch 80% of the frauds").
    Out: a PRPoint(threshold, tp, fp, precision, recall). The highest such threshold flags
         the fewest examples, so it raises the fewest false alarms for that recall.
         point.false_alarms_per_catch = fp / tp.
    Example: y [1, 0, 1, 0, 1, 0, 0, 0], scores [0.9, 0.8, 0.7, 0.6, 0.6, 0.4, 0.3, 0.2],
             target 0.8 -> threshold 0.6, tp 3, fp 2, precision 0.6, recall 1.0.
    """
    if not 0.0 <= target <= 1.0:
        raise ValueError("target must be a recall from 0 to 1")
    tp, fp, thresholds = walk_counts(y_true, scores)
    recall = tp / tp[-1]
    # recall never falls along the walk, so the first row that reaches the target is the
    # highest threshold that does. searchsorted finds it by binary search: the first place
    # where target fits without passing a smaller value ('Drill: binary search without
    # mistakes'). A tiny tolerance keeps 0.8 from missing 4/5 = 0.8000000000000002.
    i = int(np.searchsorted(recall, target - 1e-12, side="left"))
    return PRPoint(
        threshold=float(thresholds[i]),
        tp=int(tp[i]),
        fp=int(fp[i]),
        precision=float(tp[i] / (tp[i] + fp[i])),
        recall=float(recall[i]),
    )
