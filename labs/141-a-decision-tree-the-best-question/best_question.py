"""A decision tree: the best question. Which yes/no question separates late orders from on-time
orders best, how Gini and entropy compare, what happens to missing values, and what trying
every threshold costs.

Run (from the project folder, ~/orbit), with the database container running:

    OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 uv run python labs/141-a-decision-tree-the-best-question/best_question.py

It takes about a minute. Add --full-slow to also time the slow way once on all 77,469
distances (a few more minutes). Part 0 needs no database; the other parts read the shop's database
(only read: nothing is written). No graphics card. OPENBLAS_NUM_THREADS=1 and
OMP_NUM_THREADS=1 keep NumPy and scikit-learn on one thread each, so the timings do not
depend on how busy the other 79 processors of the server are. Every random step has a fixed
seed (written next to it): two runs print the same numbers, except the timings.

It uses the finished code, src/scratch/tree/split.py, not your gym task. scikit-learn's
DecisionTreeClassifier(max_depth=1) checks every best question.

What the script does:
    0. The page's two made-up examples: eight orders with every threshold scored by Gini and
       by entropy; then eight orders on which Gini and entropy choose different questions.
    1. The shop: the 77,867 training orders (bought before 1 June 2018). The impurity of all
       of them, the best question of each column and over all columns, by Gini and by
       entropy, checked against scikit-learn; how much cleaner the two sides are; what the
       question looks like on the exam orders (only looked at: nothing is chosen there), month
       by month, and on March to May for a question learned before March.
    2. Missing distances: the 398 training orders without a distance. Where they go, what
       the other side would cost, the question "is the distance known?", and two other ways
       (leave the rows out, fill the median).
    3. Gini against entropy: 1,000 random samples of 1,000 training orders, then 200 samples
       of 10,000 (seed 141). How often do the two choose another column or another
       threshold, and how much Gini gain is lost when entropy's choice is used?
    4. The cost of trying every threshold: the slow way (count both sides again for every
       threshold) against sort-once-and-running-counts, on growing samples of the distance
       column and on the whole promised-days column; scikit-learn's fit for comparison.
       Medians of 3 runs (5 for the fast ones).

Words used below:
    split, question   "is column <= threshold?"; True goes left, False goes right
    impurity          how mixed a group is: 0 when every order has the same label
    Gini impurity     1 - sum of the squared class shares: 1 - (p_on_time^2 + p_late^2)
    entropy           - sum of p log2(p), in bits
    gain              information gain: the impurity before the question minus the weighted
                      impurity of the two sides (scikit-learn: impurity decrease)
    stump             a tree with a single question (scikit-learn: max_depth=1)
    NaN               a missing value ("not a number")
    median            the middle value of a sorted list
"""

import sys
import time
from itertools import pairwise

import numpy as np
from sklearn.tree import DecisionTreeClassifier

from orbit.models.delivery.data import LABEL, load_orders
from orbit.models.delivery.features import FEATURES, add_features, load_features
from orbit.models.delivery.split import split_by_time
from scratch.tree.split import (
    best_split,
    best_split_by_trying_all,
    best_split_of_column,
    entropy,
    gini,
    information_gain,
)


def median_seconds(function, repeats: int) -> float:
    """Run function() `repeats` times and return the median time in seconds."""
    times = []
    for _ in range(repeats):
        start = time.perf_counter()
        function()
        times.append(time.perf_counter() - start)
    return float(np.median(times))


def sklearn_stump(X: np.ndarray, y: np.ndarray, criterion: str) -> tuple[int, float, float, bool]:
    """scikit-learn's best first question: (column, threshold, impurity decrease, missing left).

    DecisionTreeClassifier(max_depth=1) grows one question. tree_ holds its three nodes: node 0
    is the root, 1 the left side, 2 the right side. The decrease is computed as on the page:
    impurity of the root - weighted impurity of the two sides.
    """
    tree = DecisionTreeClassifier(max_depth=1, criterion=criterion, random_state=0).fit(X, y).tree_
    n = tree.n_node_samples
    decrease = tree.impurity[0] - (n[1] * tree.impurity[1] + n[2] * tree.impurity[2]) / n[0]
    return (
        int(tree.feature[0]),
        float(tree.threshold[0]),
        float(decrease),
        bool(tree.missing_go_to_left[0]),
    )


def part0() -> None:
    """The two made-up examples of the theory."""
    print("0. Eight made-up orders, sorted by distance (1 = late)")
    distance = np.array([80, 150, 230, 400, 520, 700, 1100, 1900], dtype=float)
    late = np.array([0, 0, 0, 1, 0, 1, 1, 0])
    print(
        f"   all eight: 5 on time, 3 late  Gini {gini([5, 3]):.4f}  entropy {entropy([5, 3]):.4f}"
    )
    print("   threshold | left (on time, late) right | Gini L  Gini R  gain     | entropy gain")
    for low, high in pairwise(distance):  # each two neighboring distances
        t = low / 2 + high / 2
        left = distance <= t
        cl = (int(np.sum(late[left] == 0)), int(np.sum(late[left] == 1)))
        cr = (int(np.sum(late[~left] == 0)), int(np.sum(late[~left] == 1)))
        print(
            f"   <= {t:6.0f}  | {cl!s:8} {cr!s:8}             | {gini(cl):.4f}  {gini(cr):.4f}  "
            f"{information_gain(late, left):.5f}  | {information_gain(late, left, 'entropy'):.5f}"
        )
    s = best_split(distance[:, None], late)
    print(f"   best_split: {s.describe(['distance'])}")

    print(
        "\n   Gini and entropy disagree: eight orders sorted by one input, labels 0 0 0 0 1 0 0 1"
    )
    x = np.arange(1, 9, dtype=float)
    y = np.array([0, 0, 0, 0, 1, 0, 0, 1])
    for criterion in ("gini", "entropy"):
        s = best_split_of_column(x, y, criterion)
        print(
            f"   {criterion:8} chooses <= {s.threshold}: left {s.counts_left}, right {s.counts_right}, "
            f"gain {s.gain:.4f}"
        )
    for t in (4.5, 7.5):
        print(
            f"   at <= {t}: Gini gain {information_gain(y, x <= t):.4f}, "
            f"entropy gain {information_gain(y, x <= t, 'entropy'):.4f}"
        )


def part1(X: np.ndarray, y: np.ndarray, X_exam: np.ndarray, y_exam: np.ndarray, orders) -> None:
    """The best first question for the shop's training orders."""
    n, n_late = len(y), int(y.sum())
    print(f"\n1. The shop: {n:,} training orders, {n_late:,} late ({n_late / n:.2%})")
    print(
        f"   impurity of all of them: Gini {gini([n - n_late, n_late]):.6f}, entropy {entropy([n - n_late, n_late]):.6f} bits"
    )
    for criterion in ("gini", "entropy"):
        print(f"   {criterion}: the best question of each column (ours | scikit-learn)")
        for j, name in enumerate(FEATURES):
            ours = best_split_of_column(X[:, j], y, criterion, column=j)
            _, sk_t, sk_gain, sk_left = sklearn_stump(X[:, [j]], y, criterion)
            print(f"     {ours.describe(FEATURES)}")
            share_left = ours.counts_left[1] / ours.n_left  # late share on each side
            share_right = ours.counts_right[1] / ours.n_right
            print(f"       late share: left {share_left:.2%}, right {share_right:.2%}")
            print(
                f"       scikit-learn: <= {sk_t:.10g}, decrease {sk_gain:.6g}, missing left {sk_left}"
            )
        best = best_split(X, y, criterion)
        sk = sklearn_stump(X, y, criterion)
        same = (
            best.column == sk[0]
            and abs(best.threshold - sk[1]) < 1e-3
            and abs(best.gain - sk[2]) < 1e-9
        )
        print(f"   {criterion} overall: {best.describe(FEATURES)}")
        print(
            f"     ours threshold {best.threshold:.10g}; scikit-learn {sk[1]:.10g} (column {FEATURES[sk[0]]}); same: {same}"
        )

    best = best_split(X, y)
    print("   how much cleaner (Gini):")
    for side, counts in (("left ", best.counts_left), ("right", best.counts_right)):
        print(
            f"     {side} {sum(counts):6,} orders, {counts[1]:5,} late = {counts[1] / sum(counts):.2%}"
        )
    print(
        f"     weighted Gini of the two sides {best.impurity - best.gain:.6f} against {best.impurity:.6f}: "
        f"{best.gain / best.impurity:.2%} lower"
    )
    print(
        f"     entropy: {best_split(X, y, 'entropy').gain / entropy([n - n_late, n_late]):.2%} lower"
    )
    left = best.goes_left(X_exam)
    print(
        f"   the same question on the {len(y_exam):,} exam orders ({int(y_exam.sum())} late, {y_exam.mean():.2%}):"
    )
    print(f"     left  {int(left.sum()):6,} orders, late {y_exam[left].mean():.2%}")
    print(f"     right {int((~left).sum()):6,} orders, late {y_exam[~left].mean():.2%}")
    # Month by month: the late share of the near and the far orders (the same question).
    month = orders["order_purchase_timestamp"].dt.strftime("%Y-%m")
    near = best.goes_left(orders[FEATURES].to_numpy(dtype=np.float64))
    late = orders[LABEL].to_numpy().astype(int)
    print("   late share by month of purchase, near (left) | far (right):")
    for m in ("2018-02", "2018-03", "2018-04", "2018-05", "2018-06", "2018-07", "2018-08"):
        rows = (month == m).to_numpy()
        print(
            f"     {m}: near {late[rows & near].mean():6.2%} | far {late[rows & ~near].mean():6.2%}"
        )
    # The honest check of 'Track every experiment': learn the question on the orders before
    # 1 March 2018 and look at March to May, months the exam never touches.
    when = orders["order_purchase_timestamp"]
    early = (when < "2018-03-01").to_numpy()
    spring = ((when >= "2018-03-01") & (when < "2018-06-01")).to_numpy()
    X_all = orders[FEATURES].to_numpy(dtype=np.float64)
    q = best_split(X_all[early], late[early])
    left = q.goes_left(X_all[spring])
    print(f"   learned before 1 March 2018: {q.describe(FEATURES)}")
    print(
        f"     on March to May ({int(spring.sum()):,} orders): left late {late[spring][left].mean():.2%}, "
        f"right late {late[spring][~left].mean():.2%}"
    )


def part2(X: np.ndarray, y: np.ndarray) -> None:
    """Missing distances."""
    d = X[:, 0]
    missing = np.isnan(d)
    print(
        f"\n2. Missing distances: {int(missing.sum())} training orders, {int(y[missing].sum())} late ({y[missing].mean():.2%})"
    )
    best = best_split_of_column(d, y)
    t = best.threshold
    print(f"   chosen: {best.describe(FEATURES)}")
    present = ~missing
    for side in ("right", "left"):
        go_left = np.where(missing, side == "left", d <= t)
        print(f"   missing go {side:5} at <= {t:.6g}: gain {information_gain(y, go_left):.8f}")
    print(
        f"   'is the distance known?' (known left, missing right): gain {information_gain(y, present):.8f}"
    )
    without = best_split_of_column(d[present], y[present])
    print(
        f"   rows without a distance left out ({int(present.sum()):,} orders): {without.describe(FEATURES)}"
    )
    median = float(np.nanmedian(d))
    filled = best_split_of_column(np.where(missing, median, d), y)
    print(f"   holes filled with the training median {median:.2f} km: {filled.describe(FEATURES)}")


def part3(X: np.ndarray, y: np.ndarray, samples: int = 1_000, size: int = 1_000) -> None:
    """Gini against entropy on many random samples of the training orders (seed 141)."""
    rng = np.random.default_rng(141)
    other_column = other_threshold = 0
    lost = []
    for _ in range(samples):
        rows = rng.choice(len(y), size=size, replace=False)
        Xs, ys = X[rows], y[rows]
        g, e = best_split(Xs, ys, "gini"), best_split(Xs, ys, "entropy")
        if g.column != e.column:
            other_column += 1
        elif g.threshold != e.threshold:
            other_threshold += 1
        if (g.column, g.threshold) != (e.column, e.threshold):
            # The Gini gain of entropy's question, as a share of the best Gini gain.
            lost.append(1 - information_gain(ys, e.goes_left(Xs)) / g.gain)
    differ = other_column + other_threshold
    print(
        f"\n3. Gini against entropy: {samples:,} random samples of {size:,} training orders (seed 141)"
    )
    print(f"   (all {len(y):,} training orders: both choose {best_split(X, y).describe(FEATURES)})")
    print(
        f"   same question in {samples - differ} samples; another column in {other_column}, same column but another threshold in {other_threshold}"
    )
    if lost:
        print(
            f"   when they differ, entropy's question has {np.median(lost):.1%} less Gini gain (median; largest {np.max(lost):.1%})"
        )


def part4(X: np.ndarray, y: np.ndarray, full_slow: bool) -> None:
    """The cost of trying every threshold."""
    print(
        "\n4. The cost of trying every threshold (one thread; medians of 3 runs, 5 for the fast ones)"
    )
    rng = np.random.default_rng(4)
    d_all = X[:, 0]
    keep = ~np.isnan(d_all)
    d, yd = d_all[keep], y[keep]
    print("   distance column, random samples (seed 4), rows with a distance only")
    print("   rows    | thresholds | slow way    | sorted + running counts | same answer")
    for size in (1_000, 2_000, 4_000, 8_000):
        rows = rng.choice(len(d), size=size, replace=False)
        xs, ys = d[rows], yd[rows]
        slow = median_seconds(lambda xs=xs, ys=ys: best_split_by_trying_all(xs, ys), 3)
        fast = median_seconds(lambda xs=xs, ys=ys: best_split_of_column(xs, ys), 5)
        t_slow, g_slow = best_split_by_trying_all(xs, ys)
        f = best_split_of_column(xs, ys)
        same = abs(t_slow - f.threshold) < 1e-9 and abs(g_slow - f.gain) < 1e-12
        print(
            f"   {size:7,} | {len(np.unique(xs)) - 1:10,} | {slow * 1000:8.1f} ms | {fast * 1000:10.2f} ms            | {same}"
        )
    full_fast = median_seconds(lambda: best_split_of_column(d, yd), 5)
    if full_slow:  # one run only: it takes minutes
        start = time.perf_counter()
        answer = best_split_by_trying_all(d, yd)
        slow_full = time.perf_counter() - start
        print(
            f"   {len(d):7,} | {len(np.unique(d)) - 1:10,} | {slow_full:8.1f} s  | {full_fast * 1000:10.2f} ms            | {abs(answer[0] - best_split_of_column(d, yd).threshold) < 1e-9}"
        )
    else:
        print(
            f"   {len(d):7,} | {len(np.unique(d)) - 1:10,} | (--full-slow) | {full_fast * 1000:8.2f} ms"
        )
    p = X[:, 2]
    slow_p = median_seconds(lambda: best_split_by_trying_all(p, y), 3)
    fast_p = median_seconds(lambda: best_split_of_column(p, y), 5)
    print(
        f"   promised days, all {len(p):,} rows, {len(np.unique(p)) - 1} thresholds: slow {slow_p * 1000:.1f} ms, "
        f"sorted {fast_p * 1000:.2f} ms; answers {best_split_by_trying_all(p, y)[0]} and {best_split_of_column(p, y).threshold}"
    )
    ours_all = median_seconds(lambda: best_split(X, y), 5)
    ours_entropy = median_seconds(lambda: best_split(X, y, "entropy"), 5)
    sk_one = median_seconds(lambda: DecisionTreeClassifier(max_depth=1).fit(X[:, [0]], y), 5)
    sk_all = median_seconds(lambda: DecisionTreeClassifier(max_depth=1).fit(X, y), 5)
    sk_entropy = median_seconds(
        lambda: DecisionTreeClassifier(max_depth=1, criterion="entropy").fit(X, y), 5
    )
    print(
        f"   all three columns, {len(y):,} rows: ours Gini {ours_all * 1000:.1f} ms, entropy {ours_entropy * 1000:.1f} ms; "
        f"scikit-learn fit Gini {sk_all * 1000:.1f} ms, entropy {sk_entropy * 1000:.1f} ms (distance only {sk_one * 1000:.1f} ms)"
    )


def main() -> None:
    full_slow = "--full-slow" in sys.argv  # also time the slow way on every distance, once
    part0()
    orders = add_features(load_orders(), load_features())  # one query; only reads
    train, test = split_by_time(orders)  # before 1 June 2018 / June to August 2018
    X = train[FEATURES].to_numpy(dtype=np.float64)
    y = train[LABEL].to_numpy().astype(int)
    X_exam = test[FEATURES].to_numpy(dtype=np.float64)
    y_exam = test[LABEL].to_numpy().astype(int)
    part1(X, y, X_exam, y_exam, orders)
    part2(X, y)
    part3(X, y)
    part3(X, y, samples=200, size=10_000)
    part4(X, y, full_slow)


if __name__ == "__main__":
    main()
