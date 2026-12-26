"""ROC-AUC by hand: the ROC curve of the late-delivery model, its area found three ways, and
what the number does and does not say.

Run (from the project folder, ~/orbit), with the database container running:

    uv run python labs/096-roc-auc-by-hand/roc_auc.py

It takes about 30 seconds. Part 0 needs no database; the other parts read the shop's
database (only read: nothing is written). No graphics card. Every random step has a fixed
seed (written next to it), so two runs print the same numbers, except the timings.

It uses the finished code: src/scratch/metrics/roc.py (the curve and the area),
src/scratch/metrics/classification.py (the four boxes of 'Precision and recall'),
src/scratch/metrics/bootstrap.py (the percentile interval of 'Is the difference real?') and
the late-delivery model of 'The first model, end to end' (src/orbit/models/delivery/
train.py), not your gym task. scikit-learn's sklearn.metrics checks every result.

What the script does:
    0. Eight made-up orders (3 late, 5 on time, one tie): the walk down the sorted list,
       the curve, the area by trapezoids, the ranks and the 15 pairs.
    1. Trains the model of the phase exactly as train.py does and scores the 18,603 exam
       orders. ROC-AUC three ways (trapezoids, ranks, all 12 million pairs) next to
       scikit-learn's roc_auc_score; a coin and the flipped scores; a slow pair count in
       plain Python on a sample of 500 orders.
    2. The curve as a table and as a small text picture, with the points of 'Precision and
       recall' on it: the threshold 0.5, Leo's 930 calls, the best F1, the threshold 0.1.
    3. The plain meaning: draw a million random (late, on-time) pairs and count how often
       the late order has the higher probability.
    4. AUC ignores calibration: change the probabilities without changing their order
       (halve them, raise them to the 10th power, ...): the AUC stays, the log loss and the
       average probability move.
    5. AUC can hide the top of the list: two made-up rankings with the same AUC and very
       different top two; on the exam, scikit-learn's partial AUC and the top of the curve.
    6. AUC ignores the base rate: count every on-time order ten times, or keep one in five:
       the AUC stays, the precision at a threshold moves.
    7. How sure is the AUC? The bootstrap: 1,000 redraws of the exam orders.
    8. How fast? Ranks (sorting, O(n log n)) against all pairs (O(n_pos x n_neg), with NumPy
       and with two plain-Python loops), on the exam and on made-up data of growing size;
       medians of 5 runs (3 for the slow loops).

Words used below:
    positive        the class we look for: late (1); negative: on time (0)
    TPR             true positive rate = TP / (TP + FN): of the late orders, the share called
                    late (= recall)
    FPR             false positive rate = FP / (FP + TN): of the on-time orders, the share
                    called late (= 1 - specificity)
    ROC curve       the points (FPR, TPR) for every threshold, from (0, 0) to (1, 1)
    AUC             area under the curve; ROC-AUC = the share of (late, on-time) pairs in
                    which the late order has the higher score, ties counting one half
    rank            the place of a score in the sorted list, 1 for the smallest
    log loss        the average of -log(probability given to the true answer): punishes a
                    model for being sure and wrong ('Losses: how a model is punished')
    calibration     whether "70%" really means that 7 in 10 of such orders are late
    bootstrap       drawing n examples from our n at random with replacement, many times
    median          the middle value of a sorted list
"""

import time

import numpy as np
from sklearn import metrics

from orbit.models.delivery.data import LABEL, load_orders
from orbit.models.delivery.features import FEATURES, add_features, load_features
from orbit.models.delivery.split import split_by_time
from orbit.models.delivery.train import build_pipeline, late_probability
from scratch.metrics.bootstrap import percentile_interval
from scratch.metrics.classification import at_threshold, confusion_counts, precision, top_k
from scratch.metrics.roc import (
    auc_trapezoid,
    bootstrap_auc,
    mann_whitney_u,
    rank_with_ties,
    rates,
    roc_auc_by_pairs,
    roc_auc_by_ranks,
    roc_auc_trapezoid,
    roc_curve,
)

# The eight made-up orders of the page, already sorted from the highest score down.
NAMES = list("ABCDEFGH")
Y8 = np.array([1, 0, 1, 0, 1, 0, 0, 0])  # 1 = late
S8 = np.array([0.9, 0.8, 0.7, 0.6, 0.6, 0.4, 0.3, 0.2])


def median_seconds(function, repeats: int = 5) -> float:
    """Run function() `repeats` times and return the median time in seconds.

    The median (not the mean) because the server is shared: one slow run must not decide."""
    times = []
    for _ in range(repeats):
        start = time.perf_counter()
        function()
        times.append(time.perf_counter() - start)
    return float(np.median(times))


def log_loss(y: np.ndarray, p: np.ndarray) -> float:
    """The average of -log(probability of the true answer), by hand. p is clipped away from
    0 and 1 so that log(0) cannot appear."""
    p = np.clip(p, 1e-15, 1 - 1e-15)
    return float(-np.mean(y * np.log(p) + (1 - y) * np.log(1 - p)))


def pairs_in_plain_python(y, s) -> float:
    """The definition with two loops and no NumPy: for every late order, for every on-time
    order, 1 if the late one is higher, 0.5 if equal. Very slow; for a small sample only."""
    late = [v for v, label in zip(s, y) if label == 1]
    on_time = [v for v, label in zip(s, y) if label == 0]
    won = 0.0
    for a in late:
        for b in on_time:
            won += 1.0 if a > b else 0.5 if a == b else 0.0
    return won / (len(late) * len(on_time))


def part0_made_up() -> None:
    print("0. Eight made-up orders: 3 late, 5 on time, sorted from the highest score down")
    fpr, tpr, _ = roc_curve(Y8, S8)
    print("   order  score  truth    | threshold  TP  FP  TPR     FPR")
    tp = fp = 0
    for name, label, score in zip(NAMES, Y8, S8):
        tp, fp = tp + label, fp + (1 - label)
        print(
            f"   {name}      {score:.1f}    {'late   ' if label else 'on time'}  |"
            f" >= {score:.1f}     {tp}   {fp}   {tp}/3={tp / 3:.3f} {fp}/5={fp / 5:.1f}"
        )
    print("   (D and E tie at 0.6: they cross together, so the curve keeps only the second row)")
    print(f"   curve FPR {np.round(fpr, 3).tolist()}")
    print(f"   curve TPR {np.round(tpr, 3).tolist()}")
    strips = np.diff(fpr) * (tpr[:-1] + tpr[1:]) / 2
    print(f"   strips {np.round(strips, 4).tolist()}  -> area {auc_trapezoid(fpr, tpr):.4f}")
    ranks = rank_with_ties(S8)
    print(f"   ranks (1 = lowest): {dict(zip(NAMES, ranks.tolist()))}")
    late_ranks = ranks[Y8 == 1]
    print(
        f"   late ranks {late_ranks.tolist()}, sum {late_ranks.sum()}; U = {late_ranks.sum()}"
        f" - 3·4/2 = {mann_whitney_u(Y8, S8)}; AUC = U / (3·5) = {roc_auc_by_ranks(Y8, S8):.4f}"
    )
    won = []
    for i in np.flatnonzero(Y8 == 1):
        row = [
            1.0 if S8[i] > S8[j] else 0.5 if S8[i] == S8[j] else 0.0
            for j in np.flatnonzero(Y8 == 0)
        ]
        won.append(sum(row))
        print(f"   late {NAMES[i]} ({S8[i]}) against B, D, F, G, H: {row} -> {sum(row)}")
    print(
        f"   pairs won {sum(won)} of 15 -> {roc_auc_by_pairs(Y8, S8):.4f};"
        f" scikit-learn roc_auc_score {metrics.roc_auc_score(Y8, S8):.4f}"
    )
    print()


def text_plot(fpr, tpr, marks: dict, width: int = 50, height: int = 20) -> list[str]:
    """A small picture of the curve in characters: '*' the curve, '.' the diagonal of a coin,
    letters the marked points. FPR goes right, TPR goes up."""
    grid = [[" "] * (width + 1) for _ in range(height + 1)]
    for i in range(width + 1):  # the coin's diagonal TPR = FPR
        grid[height - round(i / width * height)][i] = "."
    for x in np.linspace(0, 1, 4 * width):  # the curve, read at many FPR values
        y = np.interp(x, fpr, tpr)
        grid[height - round(y * height)][round(x * width)] = "*"
    for letter, (x, y) in marks.items():
        grid[height - round(y * height)][round(x * width)] = letter
    lines = []
    for r, row in enumerate(grid):
        label = f"{1 - r / height:4.2f} |" if r % 5 == 0 else "     |"
        lines.append("   " + label + "".join(row))
    lines.append("        " + "-" * (width + 1))
    lines.append("        0" + " " * (width // 2 - 4) + "FPR 0.5" + " " * (width // 2 - 5) + "1")
    return lines


def main() -> None:
    part0_made_up()

    print("1. The model of the phase on its exam")
    orders = add_features(load_orders(), load_features())
    train, test = split_by_time(orders)
    model = build_pipeline().fit(train[FEATURES], train[LABEL])
    p = late_probability(model, test)  # one probability of "late" per exam order
    y = test[LABEL].to_numpy().astype(int)
    n_pos, n_neg = int(y.sum()), int(len(y) - y.sum())
    print(
        f"   exam {len(y):,} orders: {n_pos} late, {n_neg:,} on time;"
        f" {n_pos * n_neg:,} (late, on-time) pairs; {len(np.unique(p)):,} distinct probabilities"
    )
    auc = roc_auc_by_ranks(y, p)
    print(f"   by trapezoids  {roc_auc_trapezoid(y, p):.6f}")
    print(f"   by ranks       {auc:.6f}   (U = {mann_whitney_u(y, p):,.1f} pairs won)")
    print(f"   by all pairs   {roc_auc_by_pairs(y, p):.6f}")
    print(f"   scikit-learn   {metrics.roc_auc_score(y, p):.6f}")
    coin = np.random.default_rng(0).random(len(y))  # seed 0: a score that knows nothing
    print(
        f"   a coin (random scores, seed 0): {roc_auc_by_ranks(y, coin):.4f};"
        f" the flipped scores (-p): {roc_auc_by_ranks(y, -p):.4f} = 1 - {auc:.4f}"
    )
    rng = np.random.default_rng(1)  # seed 1: which 500 orders go into the small sample
    sample = rng.choice(len(y), size=500, replace=False)
    ys, ps = y[sample], p[sample]
    start = time.perf_counter()
    slow = pairs_in_plain_python(ys.tolist(), ps.tolist())
    seconds = time.perf_counter() - start
    print(
        f"   sample of 500 orders (seed 1, {ys.sum()} late): plain-Python pairs {slow:.6f}"
        f" in {seconds * 1000:.1f} ms; ranks {roc_auc_by_ranks(ys, ps):.6f};"
        f" scikit-learn {metrics.roc_auc_score(ys, ps):.6f}"
    )
    print()

    print("2. The curve, and the points of 'Precision and recall' on it")
    fpr, tpr, thresholds = roc_curve(y, p)
    f_ref, t_ref, _ = metrics.roc_curve(y, p, drop_intermediate=False)
    print(
        f"   {len(fpr):,} points (one per distinct probability, plus (0, 0));"
        f" same as scikit-learn: {np.allclose(fpr, f_ref) and np.allclose(tpr, t_ref)}"
    )
    print("   TPR read at a few FPR values (the curve between its points is a straight line):")
    for x in (0.01, 0.05, 0.1, 0.2, 0.3, 0.5, 0.7):
        i = int(np.searchsorted(fpr, x, side="right") - 1)  # last point with FPR <= x
        print(
            f"     FPR {x:4.2f}: TPR {np.interp(x, fpr, tpr):.4f}"
            f"   (last point before it: threshold {thresholds[i]:.4f})"
        )
    order = np.argsort(-p, kind="stable")
    best_k = 4_640  # the best F1 of 'Precision and recall': the top 4,640
    points = {
        "threshold 0.5": at_threshold(p, 0.5),
        "Leo's 930 calls": top_k(p, 930),
        "best F1 (top 4,640)": top_k(p, best_k),
        "threshold 0.1": at_threshold(p, 0.1),
    }
    marks = {}
    for letter, (name, called) in zip("HLFT", points.items()):
        x, t = rates(y, called)
        c = confusion_counts(y, called)
        marks[letter] = (x, t)
        print(
            f"   {letter} {name:20} TP {c.tp:4}  FP {c.fp:5,} -> TPR {t:.4f}, FPR {x:.4f}"
            f"  (precision {precision(c.tp, c.fp):.4f})"
        )
    print(f"   (the 4,640th probability: {p[order][best_k - 1]:.4f})")
    for line in text_plot(fpr, tpr, marks):
        print(line)
    print("   H = threshold 0.5, L = Leo's 930, F = best F1, T = threshold 0.1; '.' = a coin")
    print()

    print("3. The plain meaning: a million random (late, on-time) pairs")
    rng = np.random.default_rng(2)  # seed 2
    late_p, on_time_p = p[y == 1], p[y == 0]
    a = late_p[rng.integers(0, n_pos, 1_000_000)]
    b = on_time_p[rng.integers(0, n_neg, 1_000_000)]
    share = np.mean(a > b) + 0.5 * np.mean(a == b)
    print(
        f"   late order higher in {share:.4f} of the pairs (ties {np.mean(a == b):.5f});"
        f" AUC {auc:.4f}"
    )
    print()

    print("4. AUC ignores calibration: same order, other numbers")
    print(f"   share of late orders on the exam: {y.mean():.4f}")
    for name, q in (
        ("the model's probabilities", p),
        ("halved (p / 2)", p / 2),
        ("p to the 10th power", p**10),
        ("pushed towards 0.5: (p + 1) / 3", (p + 1) / 3),
    ):
        print(
            f"   {name:33} AUC {roc_auc_by_ranks(y, q):.6f}  average probability"
            f" {q.mean():.4f}  log loss {log_loss(y, q):.4f}"
        )
    print(
        f"   logit log(p / (1 - p)), not a probability: AUC {roc_auc_by_ranks(y, np.log(p / (1 - p))):.6f}"
    )
    print(f"   only the ranks 1..n: AUC {roc_auc_by_ranks(y, rank_with_ties(p)):.6f}")
    print()

    print("5. AUC can hide the top of the list")
    for name, ranking in (("A", "--++++----"), ("B", "++--+----+")):
        labels = np.array([1 if c == "+" else 0 for c in ranking])
        scores = np.linspace(1, 0.1, len(labels))  # from the top of the list down
        print(
            f"   list {name} {ranking} (top first): AUC {roc_auc_by_ranks(labels, scores):.4f},"
            f" late in the top 2: {labels[:2].sum()}"
        )
    partial = metrics.roc_auc_score(y, p, max_fpr=0.05)
    print(
        f"   exam: TPR at FPR 0.05 = {np.interp(0.05, fpr, tpr):.4f};"
        f" scikit-learn's partial AUC up to FPR 0.05 (rescaled, max_fpr=0.05): {partial:.4f}"
    )
    print()

    print("6. AUC ignores the base rate")
    neg = y == 0
    y10 = np.r_[y, np.zeros(9 * n_neg, dtype=int)]
    p10 = np.r_[p, np.tile(p[neg], 9)]  # every on-time order ten times
    keep = (y == 1) | (np.random.default_rng(3).random(len(y)) < 0.2)  # seed 3: 1 in 5
    for name, yy, pp in (
        ("the exam", y, p),
        ("every on-time order x10", y10, p10),
        ("1 in 5 on-time orders kept", y[keep], p[keep]),
    ):
        c = confusion_counts(yy, at_threshold(pp, 0.1))
        print(
            f"   {name:27} late share {yy.mean():.4f}  AUC {roc_auc_by_ranks(yy, pp):.4f}"
            f"  at 0.1: TPR {c.tp / (c.tp + c.fn):.4f}, FPR {c.fp / (c.fp + c.tn):.4f},"
            f" precision {precision(c.tp, c.fp):.4f}"
        )
    print()

    print("7. How sure is the AUC? 1,000 bootstrap draws of the 18,603 exam orders (seed 0)")
    start = time.perf_counter()
    aucs = bootstrap_auc(y, p, draws=1_000, seed=0)
    seconds = time.perf_counter() - start
    low, high = percentile_interval(aucs)
    print(
        f"   AUC {auc:.4f}, 95% interval {low:.4f} to {high:.4f}, bootstrap standard deviation"
        f" {aucs.std(ddof=1):.4f}; {len(aucs)} draws in {seconds:.1f} s"
    )
    print()

    print("8. How fast? Ranks against all pairs (median of 5 runs)")
    t_ranks = median_seconds(lambda: roc_auc_by_ranks(y, p))
    t_pairs = median_seconds(lambda: roc_auc_by_pairs(y, p))
    t_sk = median_seconds(lambda: metrics.roc_auc_score(y, p))
    y_list, p_list = y.tolist(), p.tolist()  # plain Python lists for the two loops
    t_loops = median_seconds(lambda: pairs_in_plain_python(y_list, p_list), repeats=3)
    print(
        f"   exam: ranks {t_ranks * 1000:.2f} ms, pairs with NumPy {t_pairs * 1000:.1f} ms,"
        f" pairs with two plain-Python loops {t_loops:.2f} s (median of 3),"
        f" scikit-learn {t_sk * 1000:.2f} ms"
    )
    rng = np.random.default_rng(4)  # seed 4: made-up data, 10% positive
    print("   made-up data, 10% positive:")
    for n in (10_000, 20_000, 40_000, 80_000):
        yy = (rng.random(n) < 0.1).astype(int)
        ss = rng.random(n) + 0.5 * yy
        # yy=yy, ss=ss fixes this round's data inside the small function (lambda), so that
        # each timing uses the arrays of its own size.
        tr = median_seconds(lambda yy=yy, ss=ss: roc_auc_by_ranks(yy, ss))
        tp_ = median_seconds(lambda yy=yy, ss=ss: roc_auc_by_pairs(yy, ss))
        print(f"     n {n:6,}: ranks {tr * 1000:7.2f} ms   pairs {tp_ * 1000:8.1f} ms")


if __name__ == "__main__":
    main()
