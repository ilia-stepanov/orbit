"""Drill: metrics from a blank file. The model answer, checked, and the edge cases measured.

Run (from the project folder, ~/orbit), with the database container running:

    uv run python labs/104-drill-metrics-from-a-blank-file/blank_file.py

It takes about 20 seconds. Part 1 needs no database; the other parts read the shop's database
(only read: nothing is written). No graphics card. Every random step has a fixed seed, written
next to it, so two runs print the same numbers, except the timings.

The five functions at the top are the model answer of the iteration page ("Answers: practice"),
written out exactly as there. Your own attempt stays in gym/104-drill-metrics-from-a-blank-file/
and is not used here. scikit-learn and SciPy check every result; they are never part of the
answer.

What the script does:
    1. The model answer against scikit-learn and SciPy on made-up data with many ties
       (seed 104): the largest difference of each function.
    2. Trains the model of the phase exactly as train.py does and scores the 18,603 exam
       orders. The model answer gives the numbers of 'Precision and recall' (the threshold 0.1,
       the best F1), of 'The threshold is a business decision' (the cheapest line with the
       prices agreed with Sam and Leo) and of 'ROC-AUC by hand' (the AUC).
    3. The threshold rule: ">=" against ">" on the real probabilities, and on the same
       probabilities rounded to two decimals, as a system that stores 0.10 would.
    4. Ties in ROC-AUC: the probabilities rounded to one and two decimals; average ranks
       against ranks that break ties by the order of the rows (positives first, or last).
    5. The list trap: labels passed as a Python list to code that forgets np.asarray().
    6. How fast: one sort and running totals against one pass per threshold (every distinct
       probability, and a grid of 100), ranks against scikit-learn; lists against NumPy.
       Medians of 5 runs.
    7. The follow-up question: very unequal classes. Every on-time exam order counted 10
       times, or 1 in 5 kept (seed 3): which numbers move and which stay.

Words used below:
    positive        the class we look for: late (1); negative: on time (0)
    called          predicted positive: the probability is at or above the threshold
    TP, FP, FN, TN  caught, false alarm, missed, correctly ignored
    precision       TP / (TP + FP); recall = TP / (TP + FN); F1 = 2 TP / (2 TP + FP + FN)
    specificity     TN / (TN + FP): of the negatives, the share left alone
    accuracy        (TP + TN) / everything: the share of right answers
    ROC-AUC         the share of (late, on-time) pairs in which the late order has the higher
                    probability, a tie counting one half
    average precision (AP)  the mean precision at every recall step, scikit-learn's
                    average_precision_score ('ROC or precision-recall?')
    rank            the place of a value in the list sorted from the smallest up, from 1
    tie             two or more equal scores
    median          the middle value of a sorted list of timings
"""

import statistics
import time

import numpy as np
from scipy.stats import rankdata
from sklearn import metrics

from orbit.models.delivery.data import LABEL, load_orders
from orbit.models.delivery.features import FEATURES, add_features, load_features
from orbit.models.delivery.split import split_by_time
from orbit.models.delivery.train import build_pipeline, late_probability

# ---------------------------------------------------------------------------------------------
# The model answer (the same lines as "Answers: practice" on the iteration page)
# ---------------------------------------------------------------------------------------------


def prf_at_threshold(y_true, scores, threshold, zero_division=0.0):
    y = np.asarray(y_true).astype(int)  # a list or an array -> NumPy 0/1
    called = np.asarray(scores, dtype=float) >= threshold  # at or above: called
    tp = int(np.sum(called & (y == 1)))  # caught
    fp = int(np.sum(called & (y == 0)))  # false alarm
    fn = int(np.sum(~called & (y == 1)))  # missed
    precision = tp / (tp + fp) if tp + fp else zero_division  # nothing called: 0 / 0
    recall = tp / (tp + fn) if tp + fn else zero_division  # nothing positive: 0 / 0
    f1 = 2 * tp / (2 * tp + fp + fn) if tp + fp + fn else zero_division
    return precision, recall, f1


def counts_at_every_threshold(y_true, scores):
    y = np.asarray(y_true).astype(int)
    s = np.asarray(scores, dtype=float)
    order = np.argsort(-s, kind="stable")  # highest score first: O(n log n)
    s, y = s[order], y[order]
    tp = np.cumsum(y)  # positives among the top 1, 2, ..., n
    fp = np.cumsum(1 - y)  # negatives among them
    last = np.r_[s[1:] != s[:-1], True]  # the last row of each run of equal scores
    return np.r_[np.inf, s[last]], np.r_[0, tp[last]], np.r_[0, fp[last]]


def cheapest_threshold(y_true, scores, cost_tp, cost_fp, cost_fn, cost_tn):
    thresholds, tp, fp = counts_at_every_threshold(y_true, scores)
    n_pos, n_neg = tp[-1], fp[-1]  # the last row calls everybody
    cost = cost_tp * tp + cost_fp * fp + cost_fn * (n_pos - tp) + cost_tn * (n_neg - fp)
    i = int(np.argmin(cost))  # the first of equal costs: the fewest calls
    return float(thresholds[i]), float(cost[i])


def average_ranks(values):
    v = np.asarray(values, dtype=float)
    order = np.argsort(v, kind="stable")  # smallest first
    v_sorted = v[order]
    starts = np.r_[0, np.flatnonzero(v_sorted[1:] != v_sorted[:-1]) + 1]  # each run's start
    ends = np.r_[starts[1:], len(v)]  # one past each run's end
    ranks = np.empty(len(v))
    ranks[order] = np.repeat((starts + 1 + ends) / 2, ends - starts)  # mean of the places
    return ranks


def roc_auc(y_true, scores):
    y = np.asarray(y_true).astype(int)
    n_pos = int(y.sum())
    n_neg = len(y) - n_pos
    if n_pos == 0 or n_neg == 0:
        raise ValueError("ROC-AUC needs at least one positive and one negative")
    rank_sum = average_ranks(scores)[y == 1].sum()
    u = rank_sum - n_pos * (n_pos + 1) / 2  # pairs won, ties counting one half
    return float(u / (n_pos * n_neg))


# ---------------------------------------------------------------------------------------------
# Helpers of this lab (not part of the answer)
# ---------------------------------------------------------------------------------------------

PRICES = (20, 5, 80, 0)  # R$ per order: caught, false alarm, missed, ignored ('The threshold...')


def median_ms(function, *args, repeats: int = 5) -> float:
    """Run function(*args) `repeats` times; return the median time in milliseconds."""
    function(*args)  # one run first, untimed: warms up caches
    times = []
    for _ in range(repeats):
        start = time.perf_counter()
        function(*args)
        times.append(time.perf_counter() - start)
    return statistics.median(times) * 1000


def counts_one_pass_per_threshold(y, s, thresholds):
    """The slow way: for every threshold, one pass over all the rows. O(n × t)."""
    tp = np.array([np.sum((s >= t) & (y == 1)) for t in thresholds])
    fp = np.array([np.sum((s >= t) & (y == 0)) for t in thresholds])
    return tp, fp


def ordinal_auc(y, s, positives_first: bool) -> float:
    """A WRONG AUC for teaching: ranks 1..n with ties broken by the order of the rows.

    The rows are first put in an order where the late orders come before (or after) the
    on-time orders, then a stable sort by score gives each row its own place: equal scores no
    longer share their mean rank.
    """
    rows = np.argsort(-y if positives_first else y, kind="stable")  # late first, or last
    by_score = rows[np.argsort(s[rows], kind="stable")]  # smallest score first, ties as above
    ranks = np.empty(len(s))
    ranks[by_score] = np.arange(1, len(s) + 1)
    n_pos = int(y.sum())
    # Placed first in the input, a late order gets the LOWER place among equal scores.
    return float((ranks[y == 1].sum() - n_pos * (n_pos + 1) / 2) / (n_pos * (len(y) - n_pos)))


def prf_forgetting_asarray(y_true, scores, threshold, zero_division=0.0):
    """The model answer with ONE bug: the labels are used as they come, without np.asarray."""
    y = y_true  # BUG: if y_true is a list, `y == 1` is one False, not a mask
    called = np.asarray(scores, dtype=float) >= threshold
    tp = int(np.sum(called & (y == 1)))
    fp = int(np.sum(called & (y == 0)))
    fn = int(np.sum(~called & (y == 1)))
    precision = tp / (tp + fp) if tp + fp else zero_division
    recall = tp / (tp + fn) if tp + fn else zero_division
    f1 = 2 * tp / (2 * tp + fp + fn) if tp + fp + fn else zero_division
    return precision, recall, f1


def prf_plain_python(y_list, s_list, threshold):
    """Precision, recall, F1 with a plain Python loop over two lists (no NumPy)."""
    tp = fp = fn = 0
    for label, score in zip(y_list, s_list):
        if score >= threshold:
            tp += label == 1
            fp += label == 0
        else:
            fn += label == 1
    return tp / (tp + fp), tp / (tp + fn), 2 * tp / (2 * tp + fp + fn)


def boxes(y, s, threshold, strictly: bool = False):
    """TP, FP, FN, TN at a threshold, with >= (default) or > (strictly=True)."""
    called = s > threshold if strictly else s >= threshold
    return (
        int(np.sum(called & (y == 1))),
        int(np.sum(called & (y == 0))),
        int(np.sum(~called & (y == 1))),
        int(np.sum(~called & (y == 0))),
    )


# ---------------------------------------------------------------------------------------------
# The parts
# ---------------------------------------------------------------------------------------------


def part1_against_the_references() -> None:
    print("1. The model answer against scikit-learn and SciPy, made-up data with ties")
    rng = np.random.default_rng(104)  # seed 104: the made-up labels and scores
    worst = {"prf": 0.0, "counts": 0.0, "cost": 0.0, "ranks": 0.0, "auc": 0.0}
    for _ in range(200):  # 200 made-up cases
        n = int(rng.integers(20, 400))
        y = (rng.random(n) < rng.uniform(0.02, 0.5)).astype(int)
        y[:2] = [0, 1]  # both classes present
        s = np.round(rng.random(n) + 0.5 * y, int(rng.integers(1, 3)))  # 1 or 2 decimals
        t = float(rng.choice(s))  # a threshold equal to one of the scores: a tie at the line
        p, r, f, _ = metrics.precision_recall_fscore_support(
            y, (s >= t).astype(int), average="binary", zero_division=0.0
        )
        worst["prf"] = max(worst["prf"], *np.abs(np.subtract(prf_at_threshold(y, s, t), (p, r, f))))
        fpr, tpr, sk_t = metrics.roc_curve(y, s, drop_intermediate=False)
        thresholds, tp, fp = counts_at_every_threshold(y, s)
        worst["counts"] = max(
            worst["counts"],
            np.max(np.abs(tp - tpr * y.sum())),
            np.max(np.abs(fp - fpr * (n - y.sum()))),
            np.max(np.abs(thresholds[1:] - sk_t[1:])),
        )
        # The cheapest line by brute force: every threshold tried with a fresh pass.
        costs = [
            20 * a + 5 * b + 80 * c + 0 * d
            for a, b, c, d in (boxes(y, s, th) for th in [np.inf, *thresholds[1:]])
        ]
        worst["cost"] = max(worst["cost"], abs(cheapest_threshold(y, s, *PRICES)[1] - min(costs)))
        worst["ranks"] = max(worst["ranks"], np.max(np.abs(average_ranks(s) - rankdata(s))))
        worst["auc"] = max(worst["auc"], abs(roc_auc(y, s) - metrics.roc_auc_score(y, s)))
    print("   200 made-up cases (seed 104), 20 to 400 rows, scores with 1 or 2 decimals")
    for name, value in worst.items():
        print(f"   {name:7s} largest difference from the reference: {value:.1e}")
    print()


def part2_the_exam(y, p) -> None:
    print("2. The model answer on the 18,603 exam orders of the late-delivery model")
    n_pos, n_neg = int(y.sum()), int(len(y) - y.sum())
    print(
        f"   {len(y):,} orders, {n_pos} late, {n_neg:,} on time;"
        f" {len(np.unique(p)):,} distinct probabilities"
    )
    pr, rc, f1 = prf_at_threshold(y, p, 0.1)
    tp, fp, fn, tn = boxes(y, p, 0.1)
    print(
        f"   threshold 0.1: TP {tp}, FP {fp:,}, FN {fn}, TN {tn:,};"
        f" precision {pr:.4f}, recall {rc:.4f}, F1 {f1:.4f}"
    )
    thresholds, tps, fps = counts_at_every_threshold(y, p)
    f1s = 2 * tps / np.maximum(2 * tps + fps + (n_pos - tps), 1)  # F1 at every threshold
    i = int(np.argmax(f1s))
    print(
        f"   best F1 from the sweep: {f1s[i]:.4f} at p >= {thresholds[i]:.4f}"
        f" ({tps[i] + fps[i]:,} called, TP {tps[i]}); {len(thresholds):,} rows in the sweep"
    )
    t, cost = cheapest_threshold(y, p, *PRICES)
    called = int(np.sum(p >= t))
    print(
        f"   cheapest line, prices 20 / 5 / 80 / 0: p >= {t:.4f}, {called:,} called,"
        f" R$ {cost:,.0f}; calling nobody R$ {80 * n_pos:,}; saving R$ {80 * n_pos - cost:,.0f}"
    )
    print(f"   ROC-AUC: ours {roc_auc(y, p):.6f}, scikit-learn {metrics.roc_auc_score(y, p):.6f}")
    print()


def part3_the_threshold_rule(y, p) -> None:
    print("3. The threshold rule: >= against >")
    for label, scores in (("real probabilities", p), ("rounded to 2 decimals", np.round(p, 2))):
        print(f"   {label}: {len(np.unique(scores)):,} distinct values")
        for t in (0.1, 0.15, 0.2):
            ge = boxes(y, scores, t)
            gt = boxes(y, scores, t, strictly=True)
            on_line = int(np.sum(scores == t))
            print(
                f"      t = {t:.2f}: {on_line:5,} orders exactly on the line;"
                f" >= calls {ge[0] + ge[1]:6,} (TP {ge[0]:3}), > calls {gt[0] + gt[1]:6,}"
                f" (TP {gt[0]:3}); precision {ge[0] / (ge[0] + ge[1]):.4f} against"
                f" {gt[0] / (gt[0] + gt[1]):.4f}"
            )
    print()


def part4_ties_in_auc(y, p) -> None:
    print("4. Ties in ROC-AUC: average ranks against ranks that break ties by row order")
    for decimals in (None, 2, 1):
        s = p if decimals is None else np.round(p, decimals)
        label = "real probabilities" if decimals is None else f"rounded to {decimals} decimal(s)"
        print(
            f"   {label:24s} distinct {len(np.unique(s)):6,}:"
            f" average ranks {roc_auc(y, s):.4f} (scikit-learn {metrics.roc_auc_score(y, s):.4f});"
            f" ties broken late-first {ordinal_auc(y, s, True):.4f},"
            f" late-last {ordinal_auc(y, s, False):.4f}"
        )
    print()


def part5_the_list_trap(y, p) -> None:
    print("5. The list trap: labels given as a Python list")
    y_list, p_list = y.tolist(), p.tolist()
    print(
        f"   [1, 0, 1] == 1 gives {[1, 0, 1] == 1!r}; np.asarray([1, 0, 1]) == 1 gives "
        f"{(np.asarray([1, 0, 1]) == 1).tolist()}"
    )
    for t in (0.1, 0.2):
        right = prf_at_threshold(y_list, p_list, t)
        wrong = prf_forgetting_asarray(y_list, p_list, t)
        print(
            f"   threshold {t}: with np.asarray {tuple(round(v, 4) for v in right)};"
            f" without it {tuple(round(v, 4) for v in wrong)} (no error)"
        )
    print()


def part6_how_fast(y, p) -> None:
    print("6. How fast (medians of 5 runs; the server is shared)")
    thresholds = np.r_[np.inf, np.unique(p)[::-1]]
    grid = np.linspace(p.min(), p.max(), 100)
    print(f"   all {len(thresholds):,} thresholds of the exam:")
    print(f"      one sort + running totals   {median_ms(counts_at_every_threshold, y, p):9.2f} ms")
    slow = median_ms(counts_one_pass_per_threshold, y, p, thresholds, repeats=3)
    print(f"      one pass per threshold      {slow:9.2f} ms   (median of 3)")
    print(
        f"      a grid of 100, one pass each{median_ms(counts_one_pass_per_threshold, y, p, grid):9.2f}"
        " ms   (and it sees only 100 of the thresholds)"
    )
    print("   ROC-AUC on the exam:")
    print(f"      ranks (the model answer)    {median_ms(roc_auc, y, p):9.2f} ms")
    print(f"      scikit-learn roc_auc_score  {median_ms(metrics.roc_auc_score, y, p):9.2f} ms")
    rng = np.random.default_rng(6)  # seed 6: made-up data of growing size, 10% positive
    print("   made-up data, 10% positive (seed 6): the sweep, and ROC-AUC by ranks")
    for n in (100_000, 200_000, 400_000, 800_000):
        ym = (rng.random(n) < 0.1).astype(int)
        sm = rng.random(n) + 0.3 * ym
        print(
            f"      n = {n:7,}: sweep {median_ms(counts_at_every_threshold, ym, sm):7.1f} ms,"
            f" ROC-AUC {median_ms(roc_auc, ym, sm):7.1f} ms"
        )
    y_list, p_list = y.tolist(), p.tolist()
    print("   precision, recall and F1 at 0.1, from Python lists or NumPy arrays:")
    print(
        f"      plain Python loop over lists {median_ms(prf_plain_python, y_list, p_list, 0.1):8.2f} ms"
    )
    print(
        f"      model answer, lists in       {median_ms(prf_at_threshold, y_list, p_list, 0.1):8.2f} ms"
    )
    print(f"      model answer, arrays in      {median_ms(prf_at_threshold, y, p, 0.1):8.2f} ms")
    print()


def scores_row(name, y, p, threshold=0.1):
    """One line of part 7: the base rate and every score at the threshold, plus the curves."""
    tp, fp, fn, tn = boxes(y, p, threshold)
    nobody = (tn + fp) / len(y)  # the accuracy of "call nobody": the share of on-time orders
    print(
        f"   {name:22s} late {y.mean():.4f}  accuracy {(tp + tn) / len(y):.4f}"
        f" (nobody {nobody:.4f})  specificity {tn / (tn + fp):.4f}"
        f"  recall {tp / (tp + fn):.4f}  precision {tp / (tp + fp):.4f}"
        f"  F1 {2 * tp / (2 * tp + fp + fn):.4f}  ROC-AUC {roc_auc(y, p):.4f}"
        f"  AP {metrics.average_precision_score(y, p):.4f}"
    )


def part7_unequal_classes(y, p) -> None:
    print("7. Very unequal classes: the same scores, another share of late orders (threshold 0.1)")
    late, on_time = y == 1, y == 0
    scores_row("the exam as it is", y, p)
    y10 = np.r_[y[late], np.repeat(y[on_time], 10)]  # every on-time order counted 10 times
    p10 = np.r_[p[late], np.repeat(p[on_time], 10)]
    scores_row("on-time orders x 10", y10, p10)
    keep = np.random.default_rng(3).random(len(y)) < 0.2  # seed 3: keep 1 in 5 on-time orders
    mask = late | (on_time & keep)
    scores_row("1 in 5 on-time kept", y[mask], p[mask])
    print()


def main() -> None:
    part1_against_the_references()
    orders = add_features(load_orders(), load_features())
    train, test = split_by_time(orders)
    model = build_pipeline().fit(train[FEATURES], train[LABEL])
    p = late_probability(model, test)  # one probability of "late" per exam order
    y = test[LABEL].to_numpy().astype(int)
    part2_the_exam(y, p)
    part3_the_threshold_rule(y, p)
    part4_ties_in_auc(y, p)
    part5_the_list_trap(y, p)
    part6_how_fast(y, p)
    part7_unequal_classes(y, p)


if __name__ == "__main__":
    main()
