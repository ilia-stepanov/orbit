"""Precision and recall: the four boxes of the late-delivery model, and the scores built from them.

Run (from the project folder, ~/orbit), with the database container running:

    uv run python labs/094-precision-and-recall/four_boxes.py

It takes about 10 seconds. Part 0 needs no database; parts 1 to 7 read the shop's database
(only read: nothing is written). No graphics card.

It uses the finished code: src/scratch/metrics/classification.py (the four boxes and the
scores), src/scratch/metrics/bootstrap.py (the standard error of 'Is the difference real?'),
src/scratch/linear/softmax.py (the ten-category model of 'Many classes: softmax') and the
late-delivery model of 'The first model, end to end' (src/orbit/models/delivery/train.py),
not your gym task. scikit-learn's sklearn.metrics checks every count and score.

What the script does:
    0. Ten made-up orders: the four boxes, the confusion matrix, precision, recall, F1,
       accuracy and specificity, worked by hand; and two made-up models with the same
       accuracy and the same F1 but opposite mistakes.
    1. Trains the first late-delivery model exactly as train.py does (the same pipeline, the
       same 77,867 training orders) and gives a probability of "late" to each of the 18,603
       exam orders.
    2. The four boxes on the exam at three operating points: the threshold 0.5, Leo's list
       (the 930 riskiest orders, 5%) and the threshold 0.1; the confusion matrix next to
       scikit-learn's.
    3. Accuracy again: "always on time" on all 96,470 orders and on the exam; "always late";
       the plain mean against the harmonic mean (F1) for "always late".
    4. The threshold moves orders between the boxes: precision, recall, F1, F2, F0.5,
       accuracy and specificity at nine thresholds, and the threshold with the best F1.
    5. One number hides the kind of mistake: two thresholds with almost the same F1.
    6. How sure are Leo's precision and recall? The standard error and the 95% range.
    7. Many classes: the ten categories of 'Many classes: softmax', precision, recall and F1
       per category, and the macro, micro and weighted averages next to scikit-learn's.
    8. The edge cases: nothing called late, nothing late; ours next to scikit-learn's.

Words used below:
    positive        the answer we look for: "late" (1); negative: "on time" (0)
    TP, FP, FN, TN  true positive (caught), false positive (false alarm), false negative
                    (missed), true negative (correctly ignored)
    threshold       the probability above which an order is called late
    precision       TP / (TP + FP): of the orders called late, the share really late
    recall          TP / (TP + FN): of the late orders, the share called late
    F1              2TP / (2TP + FP + FN): the harmonic mean of precision and recall
    F2, F0.5        F-beta with beta 2 (recall counts more) and 0.5 (precision counts more)
    specificity     TN / (TN + FP): of the on-time orders, the share left alone
    accuracy        (TP + TN) / all: the share of right answers
    macro, micro, weighted  three ways to average the scores of many classes
    support         the number of examples truly of a class
    zero_division   what a score returns when it would divide 0 by 0
"""

import warnings

import numpy as np
import pandas as pd
from sklearn import metrics

from orbit.data.shop_db import connect
from orbit.models.delivery.data import LABEL, load_orders
from orbit.models.delivery.features import FEATURES, add_features, load_features
from orbit.models.delivery.split import split_by_time
from orbit.models.delivery.train import TOP_SHARE, build_pipeline, late_probability
from scratch.linear.linear_regression_gd import NotConvergedWarning
from scratch.linear.softmax import SoftmaxRegression
from scratch.metrics.bootstrap import normal_interval, standard_error
from scratch.metrics.classification import (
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
    specificity,
    top_k,
)

# The ten made-up orders of the page: 3 late; the model flags 4, of them 2 late.
TRUTH = np.array([1, 1, 1, 0, 0, 0, 0, 0, 0, 0])
FLAGGED = np.array([1, 1, 0, 1, 1, 0, 0, 0, 0, 0])

# The thresholds of the table of part 4, from strict to generous.
THRESHOLDS = [0.5, 0.3, 0.2, 0.15, 0.12, 0.1, 0.08, 0.05, 0.03]

# The ten categories of 'Many classes: softmax': the same query, inputs and split as
# labs/077-many-classes-softmax/ten_categories.py (copied here, because a lab folder is not
# a package that Python can import from).
CUT_DATE = pd.Timestamp("2018-06-01")
INPUTS = [
    "product_weight_g",
    "product_length_cm",
    "product_height_cm",
    "product_width_cm",
    "product_photos_qty",
    "product_name_lenght",
    "product_description_lenght",
]
SQL = """
WITH first_sale AS (
    SELECT oi.product_id, min(o.order_purchase_timestamp) AS first_sold
    FROM order_items AS oi
    JOIN orders AS o USING (order_id)
    GROUP BY oi.product_id
),
top AS (
    SELECT product_category_name
    FROM products
    WHERE product_category_name IS NOT NULL
    GROUP BY product_category_name
    ORDER BY count(*) DESC
    LIMIT 10
)
SELECT p.product_id, t.product_category_name_english AS category, f.first_sold,
       p.product_weight_g, p.product_length_cm, p.product_height_cm, p.product_width_cm,
       p.product_photos_qty, p.product_name_lenght, p.product_description_lenght
FROM products AS p
JOIN top USING (product_category_name)
JOIN category_translation AS t USING (product_category_name)
JOIN first_sale AS f USING (product_id)
ORDER BY p.product_id
"""


def line(name: str, s: dict) -> str:
    """One row of scores: the four counts, then precision, recall, F1, accuracy, specificity."""
    return (
        f"   {name:22} TP {s['tp']:5,}  FP {s['fp']:6,}  FN {s['fn']:4,}  TN {s['tn']:6,} |"
        f" precision {s['precision']:.4f}  recall {s['recall']:.4f}  F1 {s['f1']:.4f}"
        f"  accuracy {s['accuracy']:.4f}  specificity {s['specificity']:.4f}"
    )


def check(y_true, y_pred, s: dict) -> bool:
    """True when scikit-learn gives the same four counts and scores as ours."""
    tn, fp, fn, tp = metrics.confusion_matrix(y_true, y_pred, labels=[0, 1]).ravel()
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")  # scikit-learn warns on 0 / 0; compared below anyway
        theirs = [
            metrics.precision_score(y_true, y_pred, zero_division=0.0),
            metrics.recall_score(y_true, y_pred),
            metrics.f1_score(y_true, y_pred),
            metrics.accuracy_score(y_true, y_pred),
        ]
    ours = [s["precision"], s["recall"], s["f1"], s["accuracy"]]
    return (tp, fp, fn, tn) == (s["tp"], s["fp"], s["fn"], s["tn"]) and np.allclose(ours, theirs)


def part0_made_up() -> None:
    print("0. Ten made-up orders: 3 late, the model flags 4")
    print(f"   truth   {TRUTH.tolist()}")
    print(f"   flagged {FLAGGED.tolist()}")
    c = confusion_counts(TRUTH, FLAGGED)
    print(f"   boxes: caught TP {c.tp}, false alarm FP {c.fp}, missed FN {c.fn}, ignored TN {c.tn}")
    print(
        f"   confusion matrix (rows = truth 0, 1; columns = prediction 0, 1):"
        f" {confusion_matrix(TRUTH, FLAGGED).tolist()}"
    )
    p, r = precision(c.tp, c.fp), recall(c.tp, c.fn)
    print(
        f"   precision {c.tp}/{c.tp + c.fp} = {p:.4f}, recall {c.tp}/{c.tp + c.fn} = {r:.4f},"
        f" F1 = 2·{c.tp}/(2·{c.tp}+{c.fp}+{c.fn}) = {f1(c.tp, c.fp, c.fn):.4f}"
        f" (harmonic mean {harmonic_mean(p, r):.4f}, plain mean {(p + r) / 2:.4f})"
    )
    print(
        f"   accuracy ({c.tp}+{c.tn})/10 = {accuracy(*c):.4f},"
        f" specificity {c.tn}/{c.tn + c.fp} = {specificity(c.tn, c.fp):.4f}"
    )
    print("   two made-up models on 100 orders, 12 of them late:")
    for name, (tp, fp, fn) in (("model A (careful)", (6, 2, 6)), ("model B (eager)", (6, 6, 2))):
        tn = 100 - tp - fp - fn
        print(
            f"   {name:18} TP {tp}  FP {fp}  FN {fn}  TN {tn} | accuracy {accuracy(tp, fp, fn, tn):.2f}"
            f"  precision {precision(tp, fp):.2f}  recall {recall(tp, fn):.2f}"
            f"  F1 {f1(tp, fp, fn):.2f}  F2 {fbeta(tp, fp, fn, 2):.3f}"
            f"  F0.5 {fbeta(tp, fp, fn, 0.5):.3f}"
        )
    print()


def main() -> None:
    part0_made_up()

    print("1. The first late-delivery model ('The first model, end to end'), trained again")
    orders = add_features(load_orders(), load_features())
    train, test = split_by_time(orders)
    model = build_pipeline().fit(train[FEATURES], train[LABEL])
    p = late_probability(model, test)
    y = test[LABEL].to_numpy()
    n, late = len(y), int(y.sum())
    k = round(TOP_SHARE * n)
    ranked = np.sort(p)[::-1]
    print(
        f"   training {len(train):,} orders; exam {n:,} orders, {late} late ({late / n:.2%}),"
        f" {n - late:,} on time"
    )
    print(
        f"   probabilities on the exam: highest {ranked[0]:.4f}, {k}th highest {ranked[k - 1]:.4f},"
        f" {k + 1}st {ranked[k]:.4f}, median {np.median(p):.4f}"
    )
    print()

    print("2. The four boxes at three operating points (ours; 'same' = scikit-learn agrees)")
    points = {
        "threshold 0.5": at_threshold(p, 0.5),
        f"Leo's list, top {k}": top_k(p, k),
        "threshold 0.1": at_threshold(p, 0.1),
    }
    for name, called in points.items():
        s = binary_scores(y, called)
        print(line(name, s) + f"  same: {check(y, called, s)}")
    leo = points[f"Leo's list, top {k}"]
    ours = confusion_matrix(y, leo)
    theirs = metrics.confusion_matrix(y, leo)
    print(
        f"   Leo's list as a confusion matrix [[TN, FP], [FN, TP]]: ours {ours.tolist()},"
        f" scikit-learn {theirs.tolist()}"
    )
    s = binary_scores(y, leo)
    print(
        f"   called late {s['tp'] + s['fp']} = precision@{k} {s['precision']:.4f};"
        f" recall@{k} {s['recall']:.4f}; a random list of {k} would hold {late * k / n:.1f}"
        f" late orders, precision {late / n:.4f} (the base rate)"
    )
    print(f"   lift: precision ÷ base rate = {s['precision'] / (late / n):.2f}")
    print()

    print("3. Accuracy again")
    everything = orders[LABEL].to_numpy()
    print(
        f"   'always on time' on all {len(everything):,} orders: accuracy"
        f" {binary_scores(everything, np.zeros_like(everything))['accuracy']:.4f}, recall 0"
    )
    for name, called in (
        ("always on time (exam)", np.zeros(n, dtype=int)),
        ("always late (exam)", np.ones(n, dtype=int)),
    ):
        print(line(name, binary_scores(y, called)))
    pa, ra = late / n, 1.0
    print(
        f"   always late: plain mean of precision and recall {(pa + ra) / 2:.4f},"
        f" harmonic mean (F1) {harmonic_mean(pa, ra):.4f}"
    )
    print()

    print("4. Moving the threshold (called late = probability strictly above it)")
    print(
        "   threshold | called  TP   FP      FN  | precision recall  F1      F2      F0.5   "
        " accuracy specificity"
    )
    for t in THRESHOLDS:
        s = binary_scores(y, at_threshold(p, t))
        print(
            f"   {t:9} | {s['tp'] + s['fp']:6,} {s['tp']:4} {s['fp']:6,} {s['fn']:4}  |"
            f" {s['precision']:.4f}    {s['recall']:.4f}  {s['f1']:.4f}"
            f"  {fbeta(s['tp'], s['fp'], s['fn'], 2):.4f}  {fbeta(s['tp'], s['fp'], s['fn'], 0.5):.4f}"
            f"  {s['accuracy']:.4f}   {s['specificity']:.4f}"
        )
    # Every possible list: the top 1, the top 2, ... (sorted from the riskiest order down).
    order = np.argsort(-p, kind="stable")
    caught = np.cumsum(y[order])
    called = np.arange(1, n + 1)
    f1_all = 2 * caught / (called + late)  # 2TP / (2TP + FP + FN) = 2TP / (called + late)
    best = int(np.argmax(f1_all))
    print(
        f"   best F1 over every threshold: {f1_all[best]:.4f} when the top {best + 1:,} are called"
        f" (probability {p[order][best]:.4f} or more): TP {caught[best]}, FP"
        f" {best + 1 - caught[best]:,}, FN {late - caught[best]}"
    )
    print()

    print("5. Same F1, different mistakes")
    for t in (0.2, 0.05):
        s = binary_scores(y, at_threshold(p, t), beta=2.0)
        print(
            line(f"threshold {t}", s)
            + f"  F2 {s['fbeta']:.4f}  F0.5 {fbeta(s['tp'], s['fp'], s['fn'], 0.5):.4f}"
        )
    print()

    print("6. How sure are Leo's numbers? (the standard error of 'Is the difference real?')")
    s = binary_scores(y, leo)
    for name, hits, out_of in (("precision", s["tp"], k), ("recall", s["tp"], late)):
        low, high = normal_interval(hits, out_of)
        print(
            f"   {name:9} {hits}/{out_of} = {hits / out_of:.4f}, standard error"
            f" {standard_error(hits, out_of):.4f}, 95% range {low:.4f} to {high:.4f}"
        )
    print()

    print("7. Many classes: the ten categories of 'Many classes: softmax'")
    with connect() as conn:
        cursor = conn.execute(SQL)
        columns = [d.name for d in cursor.description]
        products = pd.DataFrame(cursor.fetchall(), columns=columns).dropna(subset=INPUTS)
    train_p = products[products.first_sold < CUT_DATE]
    test_p = products[products.first_sold >= CUT_DATE]
    x_train = np.log1p(train_p[INPUTS].to_numpy(dtype=np.float64))
    x_test = np.log1p(test_p[INPUTS].to_numpy(dtype=np.float64))
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", NotConvergedWarning)
        softmax = SoftmaxRegression(learning_rate=4.0).fit(x_train, train_p.category.to_numpy())
    truth, guess = test_p.category.to_numpy(), softmax.predict(x_test)
    print(
        f"   {len(train_p):,} training products, {len(test_p):,} test products;"
        f" accuracy {np.mean(truth == guess):.4f} ({softmax.steps} steps)"
    )
    scores = per_class(truth, guess)
    sk = metrics.precision_recall_fscore_support(truth, guess, average=None, zero_division=0.0)
    print("   category                predicted  support  precision  recall   F1")
    predicted_counts = pd.Series(guess).value_counts()
    for i in np.argsort(-scores.support, kind="stable"):
        name = scores.labels[i]
        print(
            f"   {name:24} {int(predicted_counts.get(name, 0)):6,}  {scores.support[i]:7,}"
            f"   {scores.precision[i]:.4f}     {scores.recall[i]:.4f}  {scores.fscore[i]:.4f}"
        )
    same = all(np.allclose(a, b) for a, b in zip(scores[1:4], sk[:3], strict=True))
    print(f"   per category, scikit-learn agrees: {same}")
    for average in ("macro", "weighted", "micro"):
        ours_avg = averaged(truth, guess, average)
        theirs_avg = metrics.precision_recall_fscore_support(
            truth, guess, average=average, zero_division=0.0
        )[:3]
        print(
            f"   {average:8} precision {ours_avg[0]:.4f}  recall {ours_avg[1]:.4f}"
            f"  F1 {ours_avg[2]:.4f}  (scikit-learn agrees: {np.allclose(ours_avg, theirs_avg)})"
        )
    print()

    print("8. Edge cases: a score that divides 0 by 0")
    cases = (
        ("nothing called late", [1, 0, 1, 0], [0, 0, 0, 0]),
        ("nothing late, one false alarm", [0, 0, 0, 0], [0, 1, 0, 0]),
        ("nothing late, nothing called", [0, 0, 0, 0], [0, 0, 0, 0]),
    )
    for name, yt, yp in cases:
        c = confusion_counts(yt, yp)
        for zd in (0.0, 1.0, np.nan):
            ours_e = [
                precision(c.tp, c.fp, zd),
                recall(c.tp, c.fn, zd),
                f1(c.tp, c.fp, c.fn, zd),
            ]
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")  # the warnings are listed once below
                theirs_e = [
                    metrics.precision_score(yt, yp, zero_division=zd),
                    metrics.recall_score(yt, yp, zero_division=zd),
                    metrics.f1_score(yt, yp, zero_division=zd),
                ]
            print(
                f"   {name:30} zero_division={zd!s:4} ours P, R, F1 {ours_e}"
                f"  scikit-learn {theirs_e}"
            )
        with warnings.catch_warnings(record=True) as caught_warnings:
            warnings.simplefilter("always")
            default = [
                metrics.precision_score(yt, yp),
                metrics.recall_score(yt, yp),
                metrics.f1_score(yt, yp),
            ]
        kinds = sorted({str(w.message).split(" is ")[0] for w in caught_warnings})
        print(f"   {'':30} scikit-learn's default ('warn'): {default}, warnings about {kinds}")


if __name__ == "__main__":
    main()
