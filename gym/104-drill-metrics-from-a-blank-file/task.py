"""Your blank file for 'Drill: metrics from a blank file'.

This file is empty on purpose. It holds only what an interviewer would give you: the names of
the functions, what goes in, what comes out, and the rules. Every body below is
`raise NotImplementedError` ("not written yet"): replace it with your code, against a clock of
fifteen minutes. Close every other page first. Only NumPy: no scikit-learn, no SciPy, and no
import from src/scratch/ or src/orbit/.

When the timer rings (or whenever you want to check a part), run, from the project folder
(~/orbit):

    uv run pytest gym/104-drill-metrics-from-a-blank-file

The tests compare your answers with numbers worked out by hand, with a slow version that
tries every threshold or every pair, and with scikit-learn. Run one group alone with -k:
`-k prf`, `-k counts`, `-k cost`, `-k ranks`, `-k auc` or `-k fast`. The model answer is at
the end of the iteration page, under "Answers: practice".

What you write (minutes on the clock in brackets):
    1. prf_at_threshold(): precision, recall and F1 at one threshold (3).
    2. counts_at_every_threshold(): the caught and the false alarms at every threshold at
       once, with one sort and running totals (4).
    3. cheapest_threshold(): the threshold whose four boxes cost least, for given prices (2).
    4. average_ranks(): the rank of every score, equal scores sharing their mean rank (3).
    5. roc_auc(): ROC-AUC from the ranks (2).

THE RULE OF THIS FILE: an example is CALLED (predicted positive) when its score is AT OR
ABOVE the threshold: score >= threshold.

Words used below:
    y_true      the true labels, one per example: 1 (positive, the thing we look for) or 0
    scores      one number per example from the model; higher means "more likely 1"
    threshold   the line: examples with a score at or above it are called positive
    TP          caught: positive and called            FP  false alarm: negative and called
    FN          missed: positive and not called         TN  correctly ignored
    precision   TP / (TP + FP): of the called, the share that are positive
    recall      TP / (TP + FN): of the positives, the share called
    F1          2 TP / (2 TP + FP + FN): the harmonic mean of precision and recall
    zero_division  the number returned when a score would be 0 / 0
    rank        the place of a value in the list sorted from the smallest up, from 1
    ROC-AUC     the share of (positive, negative) pairs in which the positive has the higher
                score, a tie counting one half
    inf         float("inf") or np.inf: infinity, a number above every score

Inputs may come as Python lists or as NumPy arrays, of whole numbers or of floats.
The file imports nothing yet: your first line is `import numpy as np`.
"""

# ------------------------------------------------------------------ 1. one threshold (3 min)


def prf_at_threshold(y_true, scores, threshold, zero_division=0.0):
    """Precision, recall and F1 when every example with score >= threshold is called.

    In:  y_true, n labels (0 or 1); scores, n numbers; threshold, one number;
         zero_division, what to return for a score that would be 0 / 0.
    Out: a tuple of three floats (precision, recall, f1).
    Rules: no Python loop over the examples. Precision is 0 / 0 when nothing is called,
         recall when no example is positive, F1 only when TP, FP and FN are all 0.
    Example: y_true = [1, 0, 1, 0, 1, 0, 0, 0], scores = [0.9, 0.8, 0.7, 0.6, 0.6, 0.4, 0.3,
         0.2], threshold 0.6 calls five examples, three of them positive: (0.6, 1.0, 0.75).
    """
    raise NotImplementedError("1: write prf_at_threshold()")


# -------------------------------------------------------------- 2. every threshold (4 min)


def counts_at_every_threshold(y_true, scores):
    """TP and FP at every threshold worth trying, in one sort and one pass.

    In:  y_true, n labels (0 or 1); scores, n numbers.
    Out: three NumPy arrays of the same length (thresholds, tp, fp):
         thresholds  inf first (nobody is called), then every DISTINCT score from the
                     highest down;
         tp[i]       the positives with a score >= thresholds[i];
         fp[i]       the negatives with a score >= thresholds[i].
         So tp[0] = fp[0] = 0, and the last row calls everybody.
    Rules: O(n log n) time: sort once and keep running totals, never one pass per threshold.
         Equal scores cross the line together: the output has one row per distinct score.
    Example: the eight examples above give thresholds [inf, 0.9, 0.8, 0.7, 0.6, 0.4, 0.3,
         0.2], tp [0, 1, 1, 2, 3, 3, 3, 3], fp [0, 0, 1, 1, 2, 3, 4, 5].
    """
    raise NotImplementedError("2: write counts_at_every_threshold()")


# ------------------------------------------------------------- 3. the cheapest line (2 min)


def cheapest_threshold(y_true, scores, cost_tp, cost_fp, cost_fn, cost_tn):
    """The threshold whose four boxes cost least, and that cost.

    In:  y_true, scores; the price of one example in each box (cost_tp for a catch, cost_fp
         for a false alarm, cost_fn for a miss, cost_tn for a correctly ignored example).
    Out: a tuple (threshold, total_cost) of two floats. The threshold is one of the outputs
         of counts_at_every_threshold(): inf means "call nobody".
         total_cost = cost_tp × TP + cost_fp × FP + cost_fn × FN + cost_tn × TN.
    Rules: try every threshold of counts_at_every_threshold(), "call nobody" included. When
         two thresholds cost the same, return the one that calls fewer examples.
    Example: the eight examples with the prices 20, 5, 80, 0 give (0.6, 70.0): three catches
         and two false alarms, 3 × 20 + 2 × 5.
    """
    raise NotImplementedError("3: write cheapest_threshold()")


# -------------------------------------------------------------------- 4. ranks (3 min)


def average_ranks(values):
    """The rank of every value: 1 for the smallest, n for the largest; equal values share
    the mean of the places they fill.

    In:  values, n numbers.
    Out: a NumPy array of n floats, in the ORIGINAL order of the values.
    Rules: O(n log n) time.
    Example: [0.2, 0.6, 0.6, 0.9] gives [1.0, 2.5, 2.5, 4.0] (the two 0.6 fill places 2 and
         3); [0.9, 0.2] gives [2.0, 1.0].
    """
    raise NotImplementedError("4: write average_ranks()")


# --------------------------------------------------------------------- 5. ROC-AUC (2 min)


def roc_auc(y_true, scores):
    """ROC-AUC: the share of (positive, negative) pairs that the positive wins.

    In:  y_true, n labels (0 or 1); scores, n numbers.
    Out: one float from 0 to 1. A pair in which the two scores are equal counts one half.
    Rules: O(n log n) time: from the ranks, not by comparing every pair. A ValueError when
         y_true holds only one class (there is no pair to compare).
    Example: the eight examples above give 12.5 pairs won of 3 × 5 = 15: 0.8333.
    """
    raise NotImplementedError("5: write roc_auc()")
