"""Tests for your blank file of 'Drill: metrics from a blank file'.

Run: uv run pytest gym/104-drill-metrics-from-a-blank-file
     (add -k prf, -k counts, -k cost, -k ranks, -k auc or -k fast to run one group)

They need no database and no graphics card: every list of labels and scores is made here,
from a fixed seed. If a run seems to hang on `-k fast`, your code compares every pair or
makes one pass per threshold: press Ctrl+C, and sort instead.

What the tests check (the cases an interviewer hopes to hear you name):
    1. prf_at_threshold() gives the eight examples' numbers worked out by hand, counts a
       score EQUAL to the threshold as called, equals scikit-learn on random data with many
       ties, returns zero_division for 0 / 0 (nothing called; no positive at all), and takes
       Python lists as well as NumPy arrays.
    2. counts_at_every_threshold() gives the eight examples' table, one row per distinct
       score, the same counts as a slow loop over every threshold and as scikit-learn's
       roc_curve.
    3. cheapest_threshold() gives the eight examples' answer, the same as trying every
       threshold one by one, "call nobody" and "call everybody" when the prices say so, and
       the fewest calls when two thresholds cost the same.
    4. average_ranks() equals SciPy's rankdata (method="average") and keeps the input order.
    5. roc_auc() equals scikit-learn's roc_auc_score and a count of every pair, counts a tie
       as one half, gives 1, 0 and 0.5 for perfect, flipped and all-equal scores, stays the
       same when the scores are changed without changing their order, and raises a
       ValueError for one class.
    6. counts_at_every_threshold() and roc_auc() finish 40,000 examples in a blink: O(n log n).

Words used below:
    pytest        the tool that finds the functions whose names start with test_ and runs
                  them; a test fails when one of its assert lines is false
    assert        "this must be true": assert 2 + 2 == 4 passes, assert 2 + 2 == 5 fails
    approx        pytest.approx(x): equal to x up to tiny rounding differences
    parametrize   runs one test once for each value in a list (here: random seeds)
    seed          the start value of a random number generator: the same seed, the same numbers
    scikit-learn  the well-known library of ready-made models and scores, the reference here
    brute force   a slow version that is clearly right: every threshold, or every pair, tried
"""

import time

import numpy as np
import pytest
from scipy.stats import rankdata
from sklearn import metrics
from task import (
    average_ranks,
    cheapest_threshold,
    counts_at_every_threshold,
    prf_at_threshold,
    roc_auc,
)

# The eight made-up orders of 'ROC-AUC by hand': 3 positives, 5 negatives, a tie at 0.6.
Y8 = [1, 0, 1, 0, 1, 0, 0, 0]
S8 = [0.9, 0.8, 0.7, 0.6, 0.6, 0.4, 0.3, 0.2]
PRICES = (20, 5, 80, 0)  # catch, false alarm, miss, ignored: the prices agreed with Sam and Leo


def random_case(seed: int, n: int = 400):
    """n random labels (about 15% positive) and scores rounded to one decimal: many ties."""
    rng = np.random.default_rng(seed)
    y = (rng.random(n) < 0.15).astype(int)
    y[:2] = [0, 1]  # both classes present
    scores = np.round(rng.random(n) + 0.4 * y, 1)  # positives score a little higher
    return y, scores


def slow_counts(y, s, threshold):
    """Brute force for one threshold: (tp, fp) of the examples with score >= threshold."""
    tp = sum(1 for label, score in zip(y, s) if score >= threshold and label == 1)
    fp = sum(1 for label, score in zip(y, s) if score >= threshold and label == 0)
    return tp, fp


def slow_auc(y, s):
    """Brute force: every (positive, negative) pair, a tie counting one half."""
    pos = [score for label, score in zip(y, s) if label == 1]
    neg = [score for label, score in zip(y, s) if label == 0]
    won = sum(1.0 if p > q else 0.5 if p == q else 0.0 for p in pos for q in neg)
    return won / (len(pos) * len(neg))


# ----------------------------------------------------------------- 1. prf_at_threshold


def test_prf_on_the_eight_orders():
    assert prf_at_threshold(Y8, S8, 0.6) == pytest.approx((0.6, 1.0, 0.75)), (
        "at 0.6 five examples are called (the two 0.6 included: score >= threshold), "
        "three of them positive"
    )
    assert prf_at_threshold(Y8, S8, 0.65) == pytest.approx((2 / 3, 2 / 3, 2 / 3))
    assert prf_at_threshold(Y8, S8, 0.9) == pytest.approx((1.0, 1 / 3, 0.5)), (
        "a score equal to the threshold is called: 0.9 >= 0.9"
    )


@pytest.mark.parametrize("seed", range(5))
def test_prf_like_scikit_learn(seed):
    y, s = random_case(seed)
    for threshold in [0.0, 0.3, 0.5, 0.7, 1.0, 1.3]:  # most of them equal to some scores
        y_pred = (s >= threshold).astype(int)
        p, r, f, _ = metrics.precision_recall_fscore_support(
            y, y_pred, average="binary", zero_division=0.0
        )
        assert prf_at_threshold(y, s, threshold) == pytest.approx((p, r, f)), threshold


def test_prf_when_nothing_is_called():
    y, s = [1, 0, 1, 0], [0.2, 0.1, 0.3, 0.4]
    for zero_division in (0.0, 1.0):
        precision, recall, f1 = prf_at_threshold(y, s, 0.9, zero_division=zero_division)
        assert precision == zero_division, "nothing called: precision is 0 / 0"
        assert recall == 0.0, "two positives exist and none was caught: recall is 0 / 2"
        assert f1 == 0.0, "F1 = 2 TP / (2 TP + FP + FN) = 0 / 2: defined, not 0 / 0"
    precision, _, f1 = prf_at_threshold(y, s, 0.9, zero_division=np.nan)
    assert np.isnan(precision)
    assert f1 == 0.0, "compute F1 from the counts: from precision and recall it inherits NaN"


def test_prf_when_nothing_is_positive():
    y = [0, 0, 0, 0]  # all one class: no positive at all
    precision, recall, f1 = prf_at_threshold(y, [0.2, 0.6, 0.7, 0.1], 0.5, zero_division=1.0)
    assert precision == 0.0, "two called, none positive: 0 / 2"
    assert recall == 1.0, "no positive: recall is 0 / 0, so zero_division"
    assert f1 == 0.0, "F1 = 0 / (0 + 2 + 0)"
    assert prf_at_threshold(y, [0.2, 0.3, 0.1, 0.0], 0.5, zero_division=1.0) == (1.0, 1.0, 1.0)


def test_prf_takes_lists_and_arrays():
    expected = prf_at_threshold(np.array(Y8), np.array(S8), 0.6)
    assert prf_at_threshold(Y8, S8, 0.6) == pytest.approx(expected), (
        "with Python lists, `y_true == 1` is ONE False for the whole list: convert with "
        "np.asarray first"
    )
    assert prf_at_threshold([True, False, True], [0.9, 0.8, 0.1], 0.5) == pytest.approx(
        (0.5, 0.5, 0.5)
    )
    assert all(isinstance(v, float) for v in prf_at_threshold(Y8, S8, 0.6))


# -------------------------------------------------------- 2. counts_at_every_threshold


def test_counts_on_the_eight_orders():
    thresholds, tp, fp = counts_at_every_threshold(Y8, S8)
    assert np.asarray(thresholds).tolist() == [np.inf, 0.9, 0.8, 0.7, 0.6, 0.4, 0.3, 0.2]
    assert np.asarray(tp).tolist() == [0, 1, 1, 2, 3, 3, 3, 3]
    assert np.asarray(fp).tolist() == [0, 0, 1, 1, 2, 3, 4, 5], (
        "the two 0.6 cross the line together: one row, not two"
    )


@pytest.mark.parametrize("seed", range(5))
def test_counts_like_a_slow_loop(seed):
    y, s = random_case(seed)
    thresholds, tp, fp = counts_at_every_threshold(y.tolist(), s.tolist())
    assert len(thresholds) == len(np.unique(s)) + 1, "one row per distinct score, plus inf"
    assert thresholds[0] == np.inf and np.all(np.diff(thresholds[1:]) < 0)
    for t, a, b in zip(thresholds, tp, fp):
        assert (a, b) == slow_counts(y, s, t), t
    assert tp[-1] == y.sum() and fp[-1] == len(y) - y.sum(), "the last row calls everybody"


@pytest.mark.parametrize("seed", range(5))
def test_counts_like_scikit_learn(seed):
    y, s = random_case(seed)
    fpr, tpr, sk_thresholds = metrics.roc_curve(y, s, drop_intermediate=False)
    thresholds, tp, fp = counts_at_every_threshold(y, s)
    np.testing.assert_allclose(thresholds, sk_thresholds)
    np.testing.assert_allclose(tp, tpr * y.sum())
    np.testing.assert_allclose(fp, fpr * (len(y) - y.sum()))


# --------------------------------------------------------------- 3. cheapest_threshold


def test_cost_on_the_eight_orders():
    threshold, cost = cheapest_threshold(Y8, S8, *PRICES)
    assert (threshold, cost) == pytest.approx((0.6, 70.0)), "3 × 20 + 2 × 5 at 0.6"


@pytest.mark.parametrize("seed", range(5))
@pytest.mark.parametrize("prices", [PRICES, (0, 1, 3, 0), (2, 7, 4, 1)])
def test_cost_like_trying_every_threshold(seed, prices):
    c_tp, c_fp, c_fn, c_tn = prices
    y, s = random_case(seed)
    n_pos, n_neg = int(y.sum()), int(len(y) - y.sum())
    best = None
    for t in [np.inf, *sorted(set(s.tolist()), reverse=True)]:  # fewest calls first
        tp, fp = slow_counts(y, s, t)
        cost = c_tp * tp + c_fp * fp + c_fn * (n_pos - tp) + c_tn * (n_neg - fp)
        if best is None or cost < best[1]:  # strictly cheaper: a tie keeps fewer calls
            best = (t, cost)
    assert cheapest_threshold(y, s, *prices) == pytest.approx(best)


def test_cost_call_nobody_or_everybody():
    y, s = [0, 1, 1, 0, 0], [0.9, 0.8, 0.7, 0.2, 0.1]  # the top score is a negative
    assert cheapest_threshold(y, s, 0, 100, 1, 0) == (np.inf, 2.0), (
        "false alarms cost 100, misses 1: call nobody, threshold inf, cost 2 misses"
    )
    assert cheapest_threshold(y, s, 0, 0, 1, 0) == pytest.approx((0.7, 0.0)), (
        "false alarms are free: a line that catches both positives costs 0; of the free "
        "lines, 0.7 calls the fewest"
    )
    assert cheapest_threshold(y, s, 0, 0, 0, 0) == (np.inf, 0.0), (
        "everything is free: every line costs 0, and the fewest calls wins"
    )


# -------------------------------------------------------------------- 4. average_ranks


def test_ranks_by_hand():
    assert np.asarray(average_ranks([0.2, 0.6, 0.6, 0.9])).tolist() == [1.0, 2.5, 2.5, 4.0]
    assert np.asarray(average_ranks([0.9, 0.2])).tolist() == [2.0, 1.0], "the input order"
    assert np.asarray(average_ranks([0.5, 0.5, 0.5])).tolist() == [2.0, 2.0, 2.0]


@pytest.mark.parametrize("seed", range(5))
def test_ranks_like_scipy(seed):
    _, s = random_case(seed)
    np.testing.assert_allclose(average_ranks(s.tolist()), rankdata(s, method="average"))


# -------------------------------------------------------------------------- 5. roc_auc


def test_auc_on_the_eight_orders():
    assert roc_auc(Y8, S8) == pytest.approx(12.5 / 15)


def test_auc_ties_are_one_half():
    assert roc_auc([1, 0], [0.5, 0.5]) == pytest.approx(0.5)
    assert roc_auc([1, 0, 0], [0.5, 0.5, 0.1]) == pytest.approx(0.75)


@pytest.mark.parametrize("seed", range(5))
def test_auc_like_scikit_learn_and_every_pair(seed):
    y, s = random_case(seed)
    assert roc_auc(y, s) == pytest.approx(metrics.roc_auc_score(y, s))
    assert roc_auc(y.tolist(), s.tolist()) == pytest.approx(slow_auc(y, s))


def test_auc_perfect_flipped_all_equal_and_transformed():
    y = [0, 0, 1, 1]
    assert roc_auc(y, [0.1, 0.2, 0.8, 0.9]) == pytest.approx(1.0)
    assert roc_auc(y, [0.9, 0.8, 0.2, 0.1]) == pytest.approx(0.0)
    assert roc_auc(y, [0.5, 0.5, 0.5, 0.5]) == pytest.approx(0.5), "all tied: a coin"
    yr, sr = random_case(7)
    assert roc_auc(yr, sr**3 - 5) == pytest.approx(roc_auc(yr, sr)), (
        "a change that keeps the order of the scores keeps every pair, so the AUC"
    )


def test_auc_one_class_raises():
    with pytest.raises(ValueError):
        roc_auc([1, 1, 1], [0.2, 0.5, 0.9])
    with pytest.raises(ValueError):
        roc_auc([0, 0], [0.2, 0.5])


# ------------------------------------------------------------------------ 6. O(n log n)


def best_of_three(function, *args):
    """The shortest of three runs of function(*args), in seconds (one run if it is slow)."""
    times = []
    for _ in range(3):
        start = time.perf_counter()
        function(*args)
        times.append(time.perf_counter() - start)
        if times[-1] > 1.0:  # far too slow already: no need to wait for two more runs
            break
    return min(times)


def test_fast_on_many_examples():
    rng = np.random.default_rng(104)
    y = (rng.random(40_000) < 0.1).astype(int)  # 4,000 positives, 36,000 negatives
    s = rng.random(40_000) + 0.3 * y  # 40,000 different scores: 40,000 thresholds
    seconds = best_of_three(counts_at_every_threshold, y, s)
    assert seconds < 0.1, (
        f"counts_at_every_threshold took {seconds:.2f} s on 40,000 examples: one pass per "
        "threshold is O(n × t); sort once and keep running totals (a few milliseconds)"
    )
    seconds = best_of_three(roc_auc, y, s)
    assert seconds < 0.1, (
        f"roc_auc took {seconds:.2f} s on 40,000 examples: 144 million pairs is "
        "O(n_pos × n_neg); use the ranks (a few milliseconds)"
    )
