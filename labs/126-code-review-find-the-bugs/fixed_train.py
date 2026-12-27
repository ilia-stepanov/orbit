"""Leo's late-delivery model after the review: the same idea, with the five mistakes fixed.

The model answer of 'Code review: find the bugs'. Open it only after your own review: it
shows, step by step, what each review comment asks Leo to change. Compare it with
gym/126-code-review-find-the-bugs/buggy_train.py side by side; every change is marked FIX.

How to run it, from the project folder (~/orbit), with the database container running and the
shop loaded ('Meet the data: load the shop into Postgres'):

    uv run python labs/126-code-review-find-the-bugs/fixed_train.py

It takes about 5 seconds, only reads the database, and writes nothing.

What the script does (each step is a numbered comment in main()):
    1. Data       the delivered orders with their label `late`, the three inputs of the first
                  model and the seller of each order. FIX 1: no review score, because the
                  customer writes it after the parcel has arrived.
    2. Split      FIX 2: by time, as the model will be used: orders bought before 1 June 2018
                  to learn from, the orders of June to August 2018 as the exam
                  (split_by_time of 'Look before you model').
    3. Features   FIX 3: every statistic (the medians, the scale, the seller's late share) is
                  a step of one scikit-learn pipeline, so it is learned from the training
                  orders only. The seller's late share is computed by TargetEncoder with cross
                  fitting, as model B of 'An honest exam: validation'.
    4. Threshold  FIX 4: chosen on validation months, never on the exam: a copy of the model
                  trained on the orders before March 2018 is scored on March to May 2018, and
                  the threshold with the best F1 there is kept.
    5. Train      the pipeline on all the training orders.
    6. Report     FIX 5: F1, precision and recall of the LATE orders, next to what "always on
                  time" would get, the exam AUC, and Leo's list of the riskiest 5%.

Words used below:
    pipeline        a chain of steps (fill holes, scale, encode, model) that is fitted as one
                    object; fit() learns every step from the rows it is given, and nothing else
    TargetEncoder   scikit-learn's step that turns a category (here the seller) into a number
                    made from the labels: the seller's late share, mixed with the overall share
                    when the seller has few orders; while training, each order's value comes
                    from the other folds (cross fitting), so its own answer never enters it
    ColumnTransformer  scikit-learn's step that sends some columns through one chain of steps
                    and other columns through another, and puts the results side by side
    validation      orders from the training period, kept out of training, on which choices
                    (here the threshold) are made
    F1, precision, recall  for the late orders: precision = of the orders called late, the
                    share really late; recall = of the late orders, the share called;
                    F1 = 2·TP ÷ (2·TP + FP + FN) ('Precision and recall')
    ROC-AUC         the chance that a random late order gets a higher probability than a random
                    on-time one ('ROC-AUC by hand')
"""

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import f1_score, precision_score, recall_score, roc_auc_score
from sklearn.model_selection import StratifiedKFold
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler, TargetEncoder

from orbit.data.shop_db import connect
from orbit.models.delivery.data import load_orders
from orbit.models.delivery.features import FEATURES, add_features, load_features
from orbit.models.delivery.split import split_by_time

# FIX 1: only the seller is added; the review score is gone.
EXTRA_SQL = """
SELECT o.order_id,
       first_item.seller_id
FROM orders o
JOIN order_items first_item
  ON first_item.order_id = o.order_id AND first_item.order_item_id = 1
WHERE o.order_status = 'delivered'
  AND o.order_delivered_customer_date IS NOT NULL
"""

# The same 19 thresholds as Leo's script: 0.05, 0.10, ..., 0.95.
THRESHOLDS = np.round(np.arange(0.05, 1.0, 0.05), 2)

# FIX 4: the validation months of 'The threshold is a business decision': March to May 2018.
VALIDATION_START = pd.Timestamp("2018-03-01")

SEED = 0  # the seed of the folds of TargetEncoder's cross fitting
TOP_SHARE = 0.05  # Leo's list: the riskiest 5% of the exam ('The first model, end to end')


def load_data() -> pd.DataFrame:
    """The delivered orders with the label, the three inputs and seller_id, oldest first."""
    orders = add_features(load_orders(), load_features())
    with connect() as conn:
        cursor = conn.execute(EXTRA_SQL)
        extra = pd.DataFrame(cursor.fetchall(), columns=[c.name for c in cursor.description])
    return orders.merge(extra, on="order_id", how="left", validate="one_to_one")


def build_pipeline(number_columns: list[str] = FEATURES) -> Pipeline:
    """FIX 3: the untrained model, with every statistic inside it.

    In:  the number columns to read (by default the three inputs of the first model; the
         lab bug_by_bug.py passes one more to measure a mistake).
    Out: a Pipeline of two steps:
        prepare  the three numbers: holes filled with the median, then scaled; the seller:
                 its late share by TargetEncoder (target_type="binary": the label is yes/no;
                 cv: the 5 stratified folds of the cross fitting, seed 0), then scaled
        model    LogisticRegression() with scikit-learn's default settings, as before
    fit() learns the medians, the scales and the seller shares from the rows it is given, so
    the exam's rows and answers never enter them. (This is model B of 'An honest exam:
    validation'.)
    """
    numbers = Pipeline([("fill", SimpleImputer(strategy="median")), ("scale", StandardScaler())])
    seller = Pipeline(
        [
            (
                "share",
                TargetEncoder(
                    target_type="binary", cv=StratifiedKFold(5, shuffle=True, random_state=SEED)
                ),
            ),
            ("scale", StandardScaler()),
        ]
    )
    prepare = ColumnTransformer(
        [("numbers", numbers, number_columns), ("seller", seller, ["seller_id"])]
    )
    return Pipeline([("prepare", prepare), ("model", LogisticRegression())])


INPUTS = FEATURES + ["seller_id"]  # the columns the pipeline reads


def late_probability(model: Pipeline, orders: pd.DataFrame) -> np.ndarray:
    """P(late) for each order: the second column of predict_proba (the first is P(on time))."""
    return model.predict_proba(orders[INPUTS])[:, 1]


def choose_threshold(train: pd.DataFrame) -> tuple[float, float]:
    """FIX 4: choose the threshold on the validation months, inside the training period.

    In:  the training orders (bought before 1 June 2018).
    Out: (threshold, F1 of the late orders at that threshold on validation).
    A copy of the model learns from the orders bought before March 2018 and is scored on
    March to May 2018; the exam is not touched.
    """
    before = train["order_purchase_timestamp"] < VALIDATION_START
    fit_part, validation = train[before], train[~before]
    copy = build_pipeline().fit(fit_part[INPUTS], fit_part["late"])
    p = late_probability(copy, validation)
    scores = {t: f1_score(validation["late"], p >= t) for t in THRESHOLDS}
    best = max(scores, key=scores.get)  # the first of equal scores: the lowest threshold
    return float(best), scores[best]


def main() -> dict:
    """Train honestly, print the report, and return the numbers in a dict."""
    # 1. Data (FIX 1: no review score).
    data = load_data()

    # 2. Split (FIX 2): by time, before anything is learned from the data.
    train, exam = split_by_time(data)

    # 3. Features (FIX 3): inside the pipeline, fitted below on the training rows only.
    # 4. Threshold (FIX 4): chosen on March to May 2018 with a copy of the model.
    threshold, validation_f1 = choose_threshold(train)

    # 5. Train on all the training orders.
    model = build_pipeline().fit(train[INPUTS], train["late"])
    probabilities = late_probability(model, exam)
    y_exam = exam["late"].to_numpy()
    called = probabilities >= threshold

    # 6. Report (FIX 5): the late orders' own scores, and what doing nothing would get.
    top = np.argsort(-probabilities, kind="stable")[: round(TOP_SHARE * len(exam))]
    numbers = {
        "train_orders": len(train),
        "exam_orders": len(exam),
        "exam_late": int(y_exam.sum()),
        "auc": roc_auc_score(y_exam, probabilities),
        "threshold": threshold,
        "validation_f1": validation_f1,
        "called": int(called.sum()),
        "caught": int((called & (y_exam == 1)).sum()),
        "f1": f1_score(y_exam, called),  # average="binary" (the default): the late orders
        "precision": precision_score(y_exam, called),
        "recall": recall_score(y_exam, called),
        "always_on_time_accuracy": 1 - y_exam.mean(),
        "list_size": len(top),
        "list_caught": int(y_exam[top].sum()),
    }
    print(
        f"trained on {numbers['train_orders']:,} orders bought before 1 June 2018;"
        f" exam {numbers['exam_orders']:,} orders of June to August 2018,"
        f" {numbers['exam_late']} late ({y_exam.mean():.2%})"
    )
    print(f"exam ROC-AUC:  {numbers['auc']:.4f}   (the first model on the same exam: 0.7343)")
    print(f"threshold {threshold:.2f}, chosen on March to May 2018 (F1 there {validation_f1:.4f})")
    print(
        f"late orders at that threshold: {numbers['called']:,} called, {numbers['caught']} of"
        f" {numbers['exam_late']} caught; precision {numbers['precision']:.4f},"
        f" recall {numbers['recall']:.4f}, F1 {numbers['f1']:.4f}"
    )
    print(
        f"for comparison: 'always on time' is right on {numbers['always_on_time_accuracy']:.2%}"
        f" of the exam and catches no late order"
    )
    print(
        f"Leo's list, the riskiest {TOP_SHARE:.0%} ({numbers['list_size']} orders):"
        f" {numbers['list_caught']} late"
    )
    return numbers


if __name__ == "__main__":
    main()
