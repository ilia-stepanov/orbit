"""The ROC curve and the area under it (ROC-AUC), written by hand ('ROC-AUC by hand').

A model that gives every example a score (for the late-delivery model: a probability of
"late") can be cut at any threshold. Each threshold gives one pair of numbers:
    true positive rate  (TPR) = TP / (TP + FN)   of the late orders, the share called late
                                                 (the same number as recall)
    false positive rate (FPR) = FP / (FP + TN)   of the on-time orders, the share called late
                                                 (1 - specificity)
The ROC curve is the line through these points for every threshold, from "nothing called"
at (0, 0) to "everything called" at (1, 1). The area under it, ROC-AUC, is one number for
the whole ranking: the chance that a random late order gets a higher score than a random
on-time one, with ties counting one half. 0.5 is a coin, 1 is perfect, below 0.5 the scores
point the wrong way.

Use it from Python:

    import numpy as np
    from scratch.metrics.roc import auc_trapezoid, roc_auc_by_pairs, roc_auc_by_ranks, roc_curve

    y = np.array([1, 0, 1, 0, 1, 0, 0, 0])                          # 3 late, 5 on time
    s = np.array([0.9, 0.8, 0.7, 0.6, 0.6, 0.4, 0.3, 0.2])          # one score each
    fpr, tpr, thresholds = roc_curve(y, s)  # the curve, one point per distinct score
    print(auc_trapezoid(fpr, tpr))           # 0.8333: the area, strip by strip
    print(roc_auc_by_ranks(y, s))            # 0.8333: the same, from the ranks
    print(roc_auc_by_pairs(y, s))            # 0.8333: the same, from all 15 pairs

What this file does:
    1. roc_curve() sorts the scores from high to low, walks down the list with running counts
       of late and on-time examples, and returns one (FPR, TPR) point per distinct score.
       Equal scores are one step (they cross the threshold together): a diagonal step.
    2. auc_trapezoid() measures the area under any curve given by its points: strips of
       width "x step" and height "the mean of the two ends" (trapezoids), added up.
    3. rank_with_ties() gives each value its rank, 1 for the smallest; equal values share the
       mean of the ranks they occupy.
    4. roc_auc_by_ranks() finds the same area from the ranks, in O(n log n): the Mann-Whitney
       U = (rank sum of the positives) - n_pos (n_pos + 1) / 2 counts the won pairs, and
       AUC = U / (n_pos n_neg).
    5. roc_auc_by_pairs() counts every (positive, negative) pair directly: O(n_pos n_neg),
       the definition, for checking on small data.
    6. rates() turns one set of yes/no answers into its point (FPR, TPR), with the four boxes
       of scratch.metrics.classification; bootstrap_auc() redraws the examples to show how
       sure an AUC is (the bootstrap of 'Is the difference real?').

Words used below:
    score           a number per example; higher means "more likely positive"
    positive        the class we look for (late, 1); negative: the other (on time, 0)
    threshold       the score from which an example is called positive; this file follows
                    scikit-learn's roc_curve: "called" means score >= threshold
    TPR, FPR        true and false positive rate, defined above
    pair            one positive and one negative example; the pair is "won" when the
                    positive has the higher score, half won when the scores are equal
    rank            the place of a value in the sorted list, 1 for the smallest
    tie             two or more examples with the same score
    Mann-Whitney U  the number of won pairs (ties count one half); a classic statistic for
                    "do the values of one group tend to be larger than those of the other?"
    trapezoid       a strip with two parallel sides; its area is width x the mean of the sides
    O(n log n)      the work grows a bit faster than n: the cost of sorting n numbers
    bootstrap       drawing n examples from our n at random WITH replacement, many times,
                    and computing the score on each draw

The rule of scratch: NumPy only. tests/test_scratch_metrics_roc.py compares every function
with scikit-learn (sklearn.metrics: roc_curve with drop_intermediate=False, auc,
roc_auc_score) and with SciPy's rankdata, also with ties and on the edge cases.
"""

import numpy as np

from scratch.metrics.bootstrap import percentile_interval
from scratch.metrics.classification import confusion_counts, recall, specificity

# ---------------------------------------------------------------------------------------------
# 0. Checking the input
# ---------------------------------------------------------------------------------------------


def _labels_and_scores(y_true, scores) -> tuple[np.ndarray, np.ndarray]:
    """The labels as 0/1 integers and the scores as floats, after checking them.

    Raises ValueError when the labels are not 0/1, when the lengths differ, or when only one
    class is present: with no negative (or no positive) example there is no pair to compare,
    and the ROC curve has nothing to divide by. (scikit-learn 1.10 returns NaN with a warning
    in that case; we stop, so that a NaN cannot slip quietly into a report.)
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
    n_pos = int(y.sum())
    if n_pos == 0 or n_pos == len(y):
        raise ValueError("ROC-AUC needs both classes: y_true holds only one of 0 and 1")
    return y.astype(np.int64), s


# ---------------------------------------------------------------------------------------------
# 1. The curve: sort, walk down, count
# ---------------------------------------------------------------------------------------------


def roc_curve(y_true, scores) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """The ROC curve: one point (FPR, TPR) per distinct score, from (0, 0) to (1, 1).

    In:  y_true, 0 or 1 per example; scores, one number per example (higher = more likely 1).
    Out: fpr, tpr, thresholds, three arrays of the same length. thresholds[0] is +infinity
         (nothing called: the point (0, 0)); then every distinct score from high to low, and
         point i is what you get when every example with score >= thresholds[i] is called
         positive. Equal to scikit-learn's roc_curve(..., drop_intermediate=False).
    Example: y [1, 0, 1, 0], scores [0.9, 0.8, 0.7, 0.1] ->
             fpr [0, 0, 0.5, 0.5, 1], tpr [0, 0.5, 0.5, 1, 1].
    """
    y, s = _labels_and_scores(y_true, scores)
    # 1. Sort from the highest score down. kind="stable" keeps equal scores in their
    #    original order, so the result does not depend on chance.
    order = np.argsort(-s, kind="stable")
    s_sorted, y_sorted = s[order], y[order]
    # 2. Walk down the list: after k examples, how many positives and negatives were passed?
    #    cumsum adds up as it goes: cumsum([1, 0, 1]) = [1, 1, 2].
    tp = np.cumsum(y_sorted)
    fp = np.cumsum(1 - y_sorted)
    # 3. Equal scores cross the threshold together, so keep only the LAST position of each
    #    run of equal scores (where the next score is different, or the list ends).
    last_of_run = np.r_[np.diff(s_sorted) != 0, True]
    tp, fp, thresholds = tp[last_of_run], fp[last_of_run], s_sorted[last_of_run]
    # 4. Put the starting point (0, 0) in front, at a threshold no score reaches.
    tp, fp = np.r_[0, tp], np.r_[0, fp]
    thresholds = np.r_[np.inf, thresholds]
    # 5. Counts to rates: divide by all positives and by all negatives.
    return fp / fp[-1], tp / tp[-1], thresholds


def auc_trapezoid(x, y) -> float:
    """The area under a curve given by its points, as a sum of trapezoids.

    In:  x, the points' positions from left to right (for ROC: the FPR, which never goes
         down); y, their heights (the TPR).
    Out: the area. Each strip between two neighbouring points has the width x[i+1] - x[i]
         and the height (y[i] + y[i+1]) / 2: a flat step is a rectangle, a diagonal step a
         rectangle plus a triangle. Equal to scikit-learn's auc(x, y) for x that only grows.
    Example: x [0, 0.5, 1], y [0, 1, 1] -> 0.5 x 0.5 + 0.5 x 1 = 0.75.
    """
    x, y = np.asarray(x, dtype=np.float64), np.asarray(y, dtype=np.float64)
    if x.shape != y.shape or len(x) < 2:
        raise ValueError("x and y need the same length, at least two points")
    if np.any(np.diff(x) < 0):
        raise ValueError("x must not go down (sort the points from left to right)")
    widths = np.diff(x)  # x[1] - x[0], x[2] - x[1], ...
    heights = (y[:-1] + y[1:]) / 2  # the mean of the left and the right end of each strip
    return float(np.sum(widths * heights))


def roc_auc_trapezoid(y_true, scores) -> float:
    """ROC-AUC the first way: build the curve, then measure the area under it."""
    fpr, tpr, _ = roc_curve(y_true, scores)
    return auc_trapezoid(fpr, tpr)


# ---------------------------------------------------------------------------------------------
# 2. The same number from ranks, and from all the pairs
# ---------------------------------------------------------------------------------------------


def rank_with_ties(values) -> np.ndarray:
    """The rank of every value, 1 for the smallest; equal values share their mean rank.

    In:  a list of numbers.
    Out: a float array of ranks in the original order. Values that tie take the mean of the
         places they occupy: [0.2, 0.6, 0.6, 0.9] -> [1, 2.5, 2.5, 4] (the two 0.6 fill places
         2 and 3). Equal to scipy.stats.rankdata(values, method="average").
    """
    v = np.asarray(values, dtype=np.float64)
    n = len(v)
    order = np.argsort(v, kind="stable")  # positions from the smallest value up
    v_sorted = v[order]
    # Where does each run of equal values start and end in the sorted list?
    starts = np.r_[0, np.flatnonzero(np.diff(v_sorted) != 0) + 1]
    ends = np.r_[starts[1:], n]  # one past the last place of each run
    # The places of a run are start+1 .. end (ranks count from 1); their mean is
    # (start + 1 + end) / 2.
    mean_rank = (starts + 1 + ends) / 2
    run_length = ends - starts
    ranks = np.empty(n, dtype=np.float64)
    ranks[order] = np.repeat(mean_rank, run_length)  # give each value its run's rank
    return ranks


def mann_whitney_u(y_true, scores) -> float:
    """The number of won (positive, negative) pairs, ties counting one half.

    U = (sum of the ranks of the positives) - n_pos (n_pos + 1) / 2. Why: if every positive
    were below every negative, the positives would hold ranks 1..n_pos, whose sum is
    n_pos (n_pos + 1) / 2, and U would be 0. Each negative that a positive beats lifts that
    positive's rank by 1, and a tie lifts it by one half.
    """
    y, s = _labels_and_scores(y_true, scores)
    n_pos = int(y.sum())
    rank_sum = float(np.sum(rank_with_ties(s)[y == 1]))
    return rank_sum - n_pos * (n_pos + 1) / 2


def roc_auc_by_ranks(y_true, scores) -> float:
    """ROC-AUC the second way: U / (n_pos x n_neg), the share of pairs won. O(n log n).

    Example: y [1, 0, 1, 0, 1, 0, 0, 0], scores [0.9, 0.8, 0.7, 0.6, 0.6, 0.4, 0.3, 0.2]:
             the late ranks are 8, 6 and 4.5, their sum 18.5, U = 18.5 - 6 = 12.5 of 15 pairs,
             AUC = 0.8333.
    """
    y, _ = _labels_and_scores(y_true, scores)
    n_pos = int(y.sum())
    n_neg = len(y) - n_pos
    return mann_whitney_u(y_true, scores) / (n_pos * n_neg)


def roc_auc_by_pairs(y_true, scores, chunk: int = 2_000) -> float:
    """ROC-AUC by its definition: look at every (positive, negative) pair. O(n_pos x n_neg).

    In:  labels and scores; chunk, how many positives to compare at once (memory: chunk x
         n_neg booleans at a time).
    Out: (pairs where the positive is higher + 0.5 x pairs that tie) / all pairs.
    Slow on big data on purpose: it is the definition, used to check the fast ways.
    """
    y, s = _labels_and_scores(y_true, scores)
    pos, neg = s[y == 1], s[y == 0]
    won = 0.0
    for start in range(0, len(pos), chunk):
        p = pos[start : start + chunk, None]  # a column of positives: compared with every neg
        won += np.sum(p > neg) + 0.5 * np.sum(p == neg)
    return float(won / (len(pos) * len(neg)))


# ---------------------------------------------------------------------------------------------
# 3. One point of the curve, and how sure the area is
# ---------------------------------------------------------------------------------------------


def rates(y_true, y_pred) -> tuple[float, float]:
    """The point (FPR, TPR) of one set of yes/no answers, from the four boxes.

    In:  y_true and y_pred, 0 or 1 per example (for example at_threshold(p, 0.5) or
         top_k(p, 930) of scratch.metrics.classification).
    Out: (FPR, TPR) = (1 - specificity, recall). Leo's 930 calls: (0.0476, 0.1131).
    """
    c = confusion_counts(y_true, y_pred)
    return 1.0 - specificity(c.tn, c.fp), recall(c.tp, c.fn)


def bootstrap_auc(y_true, scores, draws: int = 1_000, seed: int = 0) -> np.ndarray:
    """ROC-AUC on `draws` bootstrap samples of the examples.

    In:  labels and scores; how many draws; the seed of the random generator.
    Out: an array of AUCs, one per draw. Each draw picks n examples from the n we have, at
         random with replacement, keeping each label with its score. A draw that happens to
         hold only one class (possible on tiny data) is skipped, so the array can be shorter
         than `draws`. Use percentile_interval() of scratch.metrics.bootstrap on the result.
    """
    y, s = _labels_and_scores(y_true, scores)
    rng = np.random.default_rng(seed)
    aucs = []
    for _ in range(draws):
        rows = rng.integers(0, len(y), size=len(y))  # n positions, a position can repeat
        y_draw = y[rows]
        n_pos = int(y_draw.sum())
        if n_pos == 0 or n_pos == len(y_draw):
            continue  # one class only: no pair to compare
        aucs.append(roc_auc_by_ranks(y_draw, s[rows]))
    return np.asarray(aucs)


def auc_interval(
    y_true, scores, draws: int = 1_000, confidence: float = 0.95, seed: int = 0
) -> tuple[float, float]:
    """The percentile bootstrap interval of ROC-AUC: the middle 95% of the bootstrap AUCs."""
    return percentile_interval(bootstrap_auc(y_true, scores, draws, seed), confidence)
