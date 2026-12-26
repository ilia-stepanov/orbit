"""ROC or precision-recall? Orbit Pay's fraud model judged by both curves.

Run (from the project folder, ~/orbit), after downloading the fraud data once:

    mkdir -p data/raw/creditcard
    curl -L -o data/raw/creditcard/dataset_1597.pq \\
        https://data.openml.org/datasets/0000/1597/dataset_1597.pq
    uv run python labs/097-roc-or-precision-recall/roc_or_pr.py

It takes about 30 seconds. No graphics card. Part 5 reads the shop's database (only read:
nothing is written) and is skipped when the database container is not running. Every random
step has a fixed seed (written next to it), so two runs print the same numbers, except the
training time.

It uses the finished code: src/scratch/metrics/pr.py (the PR curve and average precision of
this page), src/scratch/metrics/roc.py ('ROC-AUC by hand'), src/orbit/models/fraud/ (the
loader, the split by time and the plain model of this page) and, for part 5, the
late-delivery model of the phase (src/orbit/models/delivery/train.py). scikit-learn's
sklearn.metrics checks every result.

What the script does:
    0. Eight made-up orders (the ones of 'ROC-AUC by hand'): the walk down the sorted list
       with precision and recall at every step, average precision by hand, and the area by
       trapezoids next to it.
    1. The fraud data: size, frauds, columns, missing values, copies, time span, and the
       split by time (first 40 hours train, last 8 hours are the exam).
    2. Trains the plain model (StandardScaler + LogisticRegression, scikit-learn's default
       alpha=1.0) and scores the exam: ROC-AUC and average precision, ours and
       scikit-learn's; a coin; the same model without regularization (alpha=0); the
       training payments; how sure both numbers are (1,000 bootstrap draws).
    3. The top of the exam list, payment by payment: the walk that builds the PR curve.
    4. The two curves at the same thresholds: for each recall target, the false positive
       rate (ROC) and the precision (PR), and the false alarms per fraud caught; both
       curves as small text pictures.
    5. The same kind of model on the late-delivery exam (needs the database): ROC-AUC 0.734
       of 'ROC-AUC by hand' next to its average precision and its base rate.
    6. The base rate changes, the scores do not: keep 1 in k legitimate exam payments (or
       count each 10 times); ROC-AUC stays, average precision moves.
    7. Two groups of payments with different base rates (under 1 euro, 1 euro or more).
    8. Why not the trapezoids: the area under the PR curve with straight lines next to
       average precision, for the model's scores, its yes/no answers and a constant score.

Words used below:
    positive        the class we look for: fraud (1); negative: legitimate (0)
    recall          TP / (TP + FN): of the frauds, the share flagged (= TPR)
    precision       TP / (TP + FP): of the flagged payments, the share that are frauds
    FPR             false positive rate = FP / (FP + TN): of the legitimate payments, the
                    share flagged
    ROC curve       the points (FPR, recall) of every threshold; ROC-AUC, the area under it
    PR curve        the points (recall, precision) of every threshold
    average precision (AP)  Σ (R_k - R_(k-1)) x P_k: the gain in recall at each step of the
                    walk times the precision there, added up
    base rate       the share of frauds among the payments
    bootstrap       drawing n examples from our n at random with replacement, many times
    median          the middle value of a sorted list
"""

import time

import numpy as np
import psycopg
from sklearn import metrics

from orbit.models.fraud.data import (
    CUT_SECONDS,
    DATA_FILE,
    FEATURES,
    LABEL,
    describe,
    load_payments,
    split_by_time,
)
from orbit.models.fraud.model import build_pipeline, fraud_probability
from scratch.metrics.bootstrap import percentile_interval
from scratch.metrics.pr import (
    average_precision,
    mean_precision_at_positives,
    point_at_recall,
    pr_auc_trapezoid,
    precision_recall_curve,
    walk_counts,
)
from scratch.metrics.roc import auc_interval, roc_auc_by_ranks, roc_curve

# The eight made-up orders of 'ROC-AUC by hand', sorted from the highest score down.
NAMES = list("ABCDEFGH")
Y8 = np.array([1, 0, 1, 0, 1, 0, 0, 0])  # 1 = positive
S8 = np.array([0.9, 0.8, 0.7, 0.6, 0.6, 0.4, 0.3, 0.2])

# The recall targets of part 4: "catch half of the frauds", ..., "catch all of them".
TARGETS = (0.5, 0.6, 0.7, 0.8, 0.85, 0.9, 0.95, 1.0)


def bootstrap_ap(y: np.ndarray, s: np.ndarray, draws: int = 1_000, seed: int = 0) -> np.ndarray:
    """Average precision on `draws` bootstrap samples of the examples.

    Each draw picks n examples from the n at random with replacement (keeping each label
    with its score) and computes AP; a draw without any positive is skipped (AP needs one).
    """
    rng = np.random.default_rng(seed)
    aps = []
    for _ in range(draws):
        rows = rng.integers(0, len(y), size=len(y))  # n positions; a position can repeat
        if y[rows].sum() == 0:
            continue
        aps.append(average_precision(y[rows], s[rows]))
    return np.asarray(aps)


def text_plot(x, y, xlabel: str, width: int = 50, height: int = 16) -> list[str]:
    """A small picture of a curve in characters: '*' marks the curve. x goes right, y up.

    The curve is read at many x positions; between two points we draw the step the curve
    really takes (the y of the next point), not a straight line."""
    order = np.argsort(x, kind="stable")
    x, y = np.asarray(x)[order], np.asarray(y)[order]
    grid = [[" "] * (width + 1) for _ in range(height + 1)]
    for col in range(width + 1):
        at = col / width
        i = min(int(np.searchsorted(x, at, side="left")), len(x) - 1)  # first point at x >= at
        grid[height - round(float(y[i]) * height)][col] = "*"
    lines = []
    for r, row in enumerate(grid):
        label = f"{1 - r / height:4.2f} |" if r % 4 == 0 else "     |"
        lines.append("   " + label + "".join(row))
    lines.append("        " + "-" * (width + 1))
    lines.append("        0" + " " * (width // 2 - 4) + xlabel + " " * (width // 2 - 8) + "1")
    return lines


def part0_made_up() -> None:
    print("0. Eight made-up orders: 3 positives, 5 negatives, sorted from the highest score down")
    tp, fp, thresholds = walk_counts(Y8, S8)
    print(
        "   threshold  TP  FP  precision TP/(TP+FP)  recall TP/3  gain in recall  gain x precision"
    )
    recall_before = 0.0
    for t, a, b in zip(thresholds, tp, fp):
        prec, rec = a / (a + b), a / 3
        gain = rec - recall_before
        print(
            f"   >= {t:.1f}     {a}   {b}   {a}/{a + b} = {prec:.3f}           {rec:.3f}"
            f"        {gain:.3f}           {gain * prec:.4f}"
        )
        recall_before = rec
    print("   (D and E tie at 0.6: one step, which catches E and passes D together)")
    ap = average_precision(Y8, S8)
    print(
        f"   AP = 1/3 x 1 + 1/3 x 0.667 + 1/3 x 0.6 = {ap:.4f};"
        f" mean precision at the positives {mean_precision_at_positives(Y8, S8):.4f};"
        f" scikit-learn average_precision_score {metrics.average_precision_score(Y8, S8):.4f}"
    )
    precision, recall, _ = precision_recall_curve(Y8, S8)
    p_ref, r_ref, _ = metrics.precision_recall_curve(Y8, S8)
    print(
        f"   curve equal to scikit-learn's precision_recall_curve:"
        f" {np.allclose(precision, p_ref) and np.allclose(recall, r_ref)}"
    )
    print(
        f"   trapezoids under the PR curve {pr_auc_trapezoid(Y8, S8):.4f}"
        f" (scikit-learn auc(recall, precision) {metrics.auc(r_ref, p_ref):.4f});"
        f" ROC-AUC {roc_auc_by_ranks(Y8, S8):.4f}; base rate 3/8 = 0.375"
    )
    print()


def main() -> None:
    part0_made_up()

    print("1. The fraud data")
    payments = load_payments()
    size_mb = DATA_FILE.stat().st_size / 1e6
    print(
        f"   file {DATA_FILE.name}: {DATA_FILE.stat().st_size:,} bytes ({size_mb:.1f} MB);"
        f" {len(payments):,} payments x {payments.shape[1]} columns"
    )
    print(
        f"   missing values {int(payments.isna().sum().sum())};"
        f" rows that copy an earlier row {int(payments.duplicated().sum()):,};"
        f" Amount {payments['Amount'].min():.2f} to {payments['Amount'].max():,.2f}"
    )
    train, exam = split_by_time(payments)
    for name, part in (("all", payments), ("training", train), ("exam", exam)):
        d = describe(part)
        print(
            f"   {name:9} {d['payments']:>8,} payments  {d['frauds']:>4} frauds"
            f"  base rate {d['base_rate']:.5f} (one in {d['one_in']:.0f})"
            f"  hours {d['first_hour']:.1f} to {d['last_hour']:.1f}"
        )
    print(
        f"   cut at {CUT_SECONDS:,} s = hour {CUT_SECONDS / 3600:.0f}; training share {len(train) / len(payments):.3f}"
    )
    print()

    print("2. The plain model: StandardScaler + LogisticRegression (alpha=1.0, max_iter=1000)")
    times = []
    for _ in range(3):  # three fits; the median time, because the server is shared
        start = time.perf_counter()
        model = build_pipeline().fit(train[FEATURES], train[LABEL])
        times.append(time.perf_counter() - start)
    print(
        f"   trained on {len(train):,} payments in {np.median(times):.2f} s (median of 3),"
        f" {int(model[-1].n_iter_[0])} solver rounds"
    )
    p = fraud_probability(model, exam)  # one probability of fraud per exam payment
    y = exam[LABEL].to_numpy()
    n_pos, n_neg = int(y.sum()), int(len(y) - y.sum())
    roc = roc_auc_by_ranks(y, p)
    ap = average_precision(y, p)
    print(
        f"   exam {len(y):,} payments: {n_pos} frauds, {n_neg:,} legitimate; {len(np.unique(p)):,} distinct probabilities"
    )
    print(
        f"   ROC-AUC            ours {roc:.4f}   scikit-learn roc_auc_score {metrics.roc_auc_score(y, p):.4f}"
    )
    print(
        f"   average precision  ours {ap:.4f}   (mean precision at the frauds"
        f" {mean_precision_at_positives(y, p):.4f})   scikit-learn average_precision_score"
        f" {metrics.average_precision_score(y, p):.4f}"
    )
    coin = np.random.default_rng(0).random(len(y))  # seed 0: a score that knows nothing
    print(
        f"   a coin (random scores, seed 0): ROC-AUC {roc_auc_by_ranks(y, coin):.4f},"
        f" average precision {average_precision(y, coin):.5f}; base rate {y.mean():.5f}"
    )
    print(f"   above the floor: AP / base rate = {ap / y.mean():.0f} times")
    plain = build_pipeline(alpha=0.0).fit(train[FEATURES], train[LABEL])
    p0 = fraud_probability(plain, exam)
    print(
        f"   without regularization (alpha=0): ROC-AUC {roc_auc_by_ranks(y, p0):.4f},"
        f" average precision {average_precision(y, p0):.4f}"
    )
    y_tr = train[LABEL].to_numpy()
    p_tr = fraud_probability(model, train)
    print(
        f"   on its own training payments: ROC-AUC {roc_auc_by_ranks(y_tr, p_tr):.4f},"
        f" average precision {average_precision(y_tr, p_tr):.4f} (base rate {y_tr.mean():.5f})"
    )
    print(
        f"   threshold 0.5 (predict()): {int((p > 0.5).sum())} flagged,"
        f" {int(y[p > 0.5].sum())} of them frauds"
    )
    start = time.perf_counter()
    aps = bootstrap_ap(y, p, draws=1_000, seed=0)  # seed 0
    roc_low, roc_high = auc_interval(y, p, draws=1_000, seed=0)  # seed 0, the same draws
    ap_low, ap_high = percentile_interval(aps)
    print(
        f"   1,000 bootstrap draws of the exam (seed 0, {time.perf_counter() - start:.1f} s):"
        f" ROC-AUC 95% interval {roc_low:.4f} to {roc_high:.4f};"
        f" average precision {ap_low:.4f} to {ap_high:.4f}"
    )
    print()

    print("3. The top of the exam list: the walk that builds the PR curve")
    tp, fp, thresholds = walk_counts(y, p)
    print("   step  probability  fraud?  TP  FP  precision  recall")
    order = np.argsort(-p, kind="stable")
    tp_run = fp_run = 0
    for step, i in enumerate(order[:12], start=1):
        tp_run, fp_run = tp_run + y[i], fp_run + (1 - y[i])
        print(
            f"   {step:4}  {p[i]:.6f}     {'yes' if y[i] else 'no '}    {tp_run:2}  {fp_run:2}"
            f"  {tp_run / (tp_run + fp_run):.3f}      {tp_run / n_pos:.4f}"
        )
    print(
        f"   ... {len(thresholds):,} steps in all; the last: TP {tp[-1]}, FP {fp[-1]:,}, precision {tp[-1] / (tp[-1] + fp[-1]):.5f}"
    )
    print()

    print("4. The two curves at the same thresholds")
    print(
        "   recall target  threshold   TP  FP      FPR (ROC)  precision (PR)"
        "  false alarms per fraud caught"
    )
    for target in TARGETS:
        pt = point_at_recall(y, p, target)
        print(
            f"   {target:4.2f}           {pt.threshold:.6f}  {pt.tp:3} {pt.fp:6,}  {pt.fp / n_neg:.5f}"
            f"    {pt.precision:.4f}          {pt.false_alarms_per_catch:7.2f}"
        )
    fpr, tpr, _ = roc_curve(y, p)
    precision, recall, _ = precision_recall_curve(y, p)
    print("   the ROC curve (x = FPR, y = recall):")
    for line in text_plot(fpr, tpr, "FPR 0.5"):
        print(line)
    print("   the PR curve (x = recall, y = precision):")
    for line in text_plot(recall, precision, "recall 0.5"):
        print(line)
    print()

    print("5. The same kind of model on the late-delivery exam")
    try:
        from orbit.models.delivery.data import LABEL as LATE
        from orbit.models.delivery.data import load_orders
        from orbit.models.delivery.features import FEATURES as DELIVERY_FEATURES
        from orbit.models.delivery.features import add_features, load_features
        from orbit.models.delivery.split import split_by_time as split_orders
        from orbit.models.delivery.train import build_pipeline as delivery_pipeline
        from orbit.models.delivery.train import late_probability

        orders = add_features(load_orders(), load_features())
    except psycopg.Error as error:  # no database: skip this part, keep the others
        print(f"   skipped: the shop's database could not be read ({type(error).__name__})")
    else:
        o_train, o_test = split_orders(orders)
        late_model = delivery_pipeline().fit(o_train[DELIVERY_FEATURES], o_train[LATE])
        q = late_probability(late_model, o_test)
        yd = o_test[LATE].to_numpy().astype(int)
        coin_d = np.random.default_rng(0).random(len(yd))  # seed 0
        print(
            "   model              examples  positives  base rate  ROC-AUC  AP      AP / base rate  coin AP"
        )
        for name, yy, ss, cc in (
            ("fraud (Orbit Pay)", y, p, coin),
            ("late delivery", yd, q, coin_d),
        ):
            print(
                f"   {name:18} {len(yy):>8,}  {int(yy.sum()):>9}  {yy.mean():.5f}    {roc_auc_by_ranks(yy, ss):.4f}"
                f"   {average_precision(yy, ss):.4f}  {average_precision(yy, ss) / yy.mean():>8.1f}"
                f"       {average_precision(yy, cc):.5f}"
            )
        pt = point_at_recall(yd, q, 0.8)
        print(
            f"   late delivery, recall 0.8: threshold {pt.threshold:.4f}, TP {pt.tp}, FP {pt.fp:,},"
            f" precision {pt.precision:.4f}, {pt.false_alarms_per_catch:.1f} needless calls per late order caught"
        )
    print()

    print("6. The base rate changes, the scores do not (the fraud exam)")
    print(
        "   exam version                    payments  frauds  base rate   ROC-AUC  AP      coin AP   at recall 0.8: precision, false alarms per catch"
    )
    neg = y == 0
    versions = [
        (
            "every legitimate payment x10",
            np.r_[y, np.zeros(9 * n_neg, dtype=int)],
            np.r_[p, np.tile(p[neg], 9)],
        )
    ]
    versions.append(("as it is", y, p))
    rng = np.random.default_rng(6)  # seed 6: which legitimate payments are kept
    draw = rng.random(len(y))
    for k in (10, 100, 778):
        keep = (y == 1) | (draw < 1 / k)  # every fraud, and each legitimate one with chance 1/k
        versions.append((f"1 in {k} legitimate kept", y[keep], p[keep]))
    for name, yy, ss in versions:
        pt = point_at_recall(yy, ss, 0.8)
        coin_v = np.random.default_rng(0).random(len(yy))  # seed 0
        print(
            f"   {name:30} {len(yy):>9,}  {int(yy.sum()):>6}  {yy.mean():.5f}   {roc_auc_by_ranks(yy, ss):.4f}"
            f"   {average_precision(yy, ss):.4f}  {average_precision(yy, coin_v):.5f}"
            f"   {pt.precision:.4f}, {pt.false_alarms_per_catch:.3f}"
        )
    print()

    print("7. Two groups with different base rates (the fraud exam, one model)")
    small = exam["Amount"].to_numpy() < 1.0
    print("   group                   payments  frauds  base rate  ROC-AUC  AP      AP / base rate")
    for name, mask in (
        ("under 1 euro", small),
        ("1 euro or more", ~small),
        ("all", np.ones_like(small)),
    ):
        yy, ss = y[mask], p[mask]
        print(
            f"   {name:22} {int(mask.sum()):>9,}  {int(yy.sum()):>6}  {yy.mean():.5f}    {roc_auc_by_ranks(yy, ss):.4f}"
            f"   {average_precision(yy, ss):.4f}  {average_precision(yy, ss) / yy.mean():>8.0f}"
        )
    print()

    print("8. Why not trapezoids: the area under the PR curve with straight lines")
    yes_no = (p > 0.5).astype(int)  # the model's yes/no answers: predict() at 0.5
    constant = np.full(len(y), 0.3)  # the same score for every payment
    print(
        "   scores                          AP      trapezoids  (scikit-learn auc(recall, precision))"
    )
    for name, ss in (
        ("the model's probabilities", p),
        ("its yes/no answers at 0.5", yes_no),
        ("one score for everybody", constant),
    ):
        p_ref, r_ref, _ = metrics.precision_recall_curve(y, ss)
        print(
            f"   {name:30}  {average_precision(y, ss):.4f}  {pr_auc_trapezoid(y, ss):.4f}"
            f"      ({metrics.auc(r_ref, p_ref):.4f})"
        )


if __name__ == "__main__":
    main()
