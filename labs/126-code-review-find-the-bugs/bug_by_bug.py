"""What each of the five mistakes in Leo's script is worth: the score, one fix at a time.

The lab of 'Code review: find the bugs'. Run it after your own review: its output names the
five mistakes. It trains Leo's model with any set of the five mistakes switched on, so that the
price of each one can be seen.

How to run it, from the project folder (~/orbit), with the database container running and the
shop loaded ('Meet the data: load the shop into Postgres'):

    uv run python labs/126-code-review-find-the-bugs/bug_by_bug.py

It takes about 20 seconds, only reads the database, and writes nothing.

What the script does:
    1. It loads the orders once, with Leo's load_data() (the three inputs, the seller and the
       review score), and checks the switches: all five mistakes on must give exactly the
       numbers of buggy_train.py, all five off exactly those of fixed_train.py.
    2. The fixes in review order (data, split, features, threshold, report): Leo's script,
       then one more mistake fixed per line, down to the honest script.
    3. Each mistake alone, added to the honest script: what it does on its own.
    4. The honest script without the seller's late share (the first model, for comparison).
    5. The facts quoted in the review comments: the stars of late and on-time orders, when the
       review form is created (with known_after() of src/orbit/models/leakage.py), what
       "call nobody" scores with a weighted F1, what ROC-AUC says when it is given yes/no
       calls instead of probabilities, and what Leo's random split shares with its exam
       (sellers on both sides, training orders newer than the exam order).

The five switches (the names of the kinds in gym/126-code-review-find-the-bugs/task.py):
    known_too_late   the review score is an input (the customer writes it after delivery)
    random_split     a random 80/20 split instead of the split by time
    fit_on_all_rows  the seller's late share, the medians and the scale are computed on all
                     the orders before the split (exam answers included)
    chosen_on_exam   the threshold is chosen on the exam
    majority_metric  F1 is averaged over both classes, weighted by their size

Words used below:
    exam            the orders kept aside to measure the model: the random 20% (19,294 orders,
                    6.75% late) in Leo's split, June to August 2018 (18,603 orders, 3.61% late)
                    in the split by time; scores on two different exams cannot be compared
    reported F1     the F1 the script prints: weighted when majority_metric is on, the F1 of the
                    late orders when it is off
    F1 (late)       F1 of the late orders only: 2·TP ÷ (2·TP + FP + FN)
    accuracy        the share of all exam orders called right; "always on time" gets the share
                    of on-time orders
    list            Leo's list: the riskiest 5% of the exam, and how many of them were late
"""

import contextlib
import importlib
import io
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, f1_score, roc_auc_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from orbit.data.shop_db import connect
from orbit.models import leakage
from orbit.models.delivery.features import FEATURES
from orbit.models.delivery.train import build_pipeline

HERE = Path(__file__).resolve().parent
GYM = HERE.parents[1] / "gym" / "126-code-review-find-the-bugs"
sys.path.insert(0, str(HERE))  # so that Python finds fixed_train.py
sys.path.insert(0, str(GYM))  # and buggy_train.py
buggy_train = importlib.import_module("buggy_train")  # Leo's script, as a module
fixed_train = importlib.import_module("fixed_train")  # the model answer, as a module

MISTAKES = [
    "known_too_late",
    "random_split",
    "fit_on_all_rows",
    "chosen_on_exam",
    "majority_metric",
]
CUT = pd.Timestamp("2018-06-01")  # the cut of split_by_time
TOP_SHARE = 0.05


def run(data: pd.DataFrame, mistakes: set[str], seller: bool = True) -> dict:
    """Train and score Leo's model with the given mistakes switched on.

    In:  the orders of buggy_train.load_data(); the set of mistakes (names of MISTAKES);
         seller=False drops the seller's late share (only for part 4).
    Out: a dict with the exam, its late share, the AUC, the threshold, the reported F1, the
         F1 of the late orders, the accuracy, the calls, and the late orders in Leo's list.
    """
    numbers_in = FEATURES + (["review_score"] if "known_too_late" in mistakes else [])
    y = data["late"].to_numpy()

    # Features: either Leo's way (on all rows, before the split) or inside the pipeline.
    if "fit_on_all_rows" in mistakes:
        table = data.copy()
        table["seller_late_share"] = table.groupby("seller_id")["late"].transform("mean")
        columns = numbers_in + (["seller_late_share"] if seller else [])
        X = table[columns].fillna(table[columns].median())
        X = pd.DataFrame(StandardScaler().fit_transform(X), index=data.index)

        def new_model():  # Leo's way: the features are ready, only the model is fitted
            return LogisticRegression()
    else:
        X = data[numbers_in + (["seller_id"] if seller else [])]

        def new_model():  # the honest way: every statistic is a step of the pipeline
            if seller:
                return fixed_train.build_pipeline(numbers_in)
            return first_model(numbers_in)

    # Split: random 80/20 with seed 42 (Leo), or by time (the rows are oldest first).
    rows = np.arange(len(data))
    times = data["order_purchase_timestamp"]
    if "random_split" in mistakes:
        train, exam = train_test_split(rows, test_size=0.2, random_state=42)
        fit_part, validation = train_test_split(train, test_size=0.2, random_state=42)
    else:
        train, exam = rows[(times < CUT).to_numpy()], rows[(times >= CUT).to_numpy()]
        before_march = (times < fixed_train.VALIDATION_START).to_numpy()
        fit_part, validation = rows[before_march], rows[~before_march & (times < CUT).to_numpy()]

    average = "weighted" if "majority_metric" in mistakes else "binary"

    def f1(labels, called):  # the F1 the script reports: weighted, or of the late orders
        return f1_score(labels, called, average=average)

    model = new_model().fit(X.iloc[train], y[train])
    p = model.predict_proba(X.iloc[exam])[:, 1]

    # Threshold: on the exam (Leo), or on validation with a copy of the model.
    if "chosen_on_exam" in mistakes:
        scores = {t: f1(y[exam], p >= t) for t in fixed_train.THRESHOLDS}
    else:
        copy = new_model().fit(X.iloc[fit_part], y[fit_part])
        p_val = copy.predict_proba(X.iloc[validation])[:, 1]
        scores = {t: f1(y[validation], p_val >= t) for t in fixed_train.THRESHOLDS}
    threshold = max(scores, key=scores.get)

    y_exam = y[exam]
    called = p >= threshold
    top = np.argsort(-p, kind="stable")[: round(TOP_SHARE * len(exam))]
    return {
        "exam": "random" if "random_split" in mistakes else "by time",
        "exam_orders": len(exam),
        "late_share": y_exam.mean(),
        "auc": roc_auc_score(y_exam, p),
        "threshold": float(threshold),
        "f1": f1(y_exam, called),
        "f1_late": f1_score(y_exam, called),
        "accuracy": accuracy_score(y_exam, called),
        "always_on_time": 1 - y_exam.mean(),
        "called": int(called.sum()),
        "caught": int((called & (y_exam == 1)).sum()),
        "list_caught": int(y_exam[top].sum()),
        "list_size": len(top),
    }


def first_model(numbers_in: list[str]) -> Pipeline:
    """The first model's pipeline (median, scale, logistic regression) on the given columns."""
    pick = ColumnTransformer([("inputs", "passthrough", numbers_in)])
    return Pipeline([("pick", pick), ("model", build_pipeline())])


def line(name: str, r: dict) -> str:
    """One row of the tables below."""
    return (
        f"   {name:<34} {r['exam']:<8} {r['late_share']:6.2%}  AUC {r['auc']:.4f}"
        f"  t {r['threshold']:.2f}  reported F1 {r['f1']:.4f}  F1 (late) {r['f1_late']:.4f}"
        f"  accuracy {r['accuracy']:.2%} (always on time {r['always_on_time']:.2%})"
        f"  called {r['called']:>5,}, caught {r['caught']:>4}  list {r['list_caught']:>3}"
        f" of {r['list_size']}"
    )


def quietly(function):
    """Run a function without letting it print, and return its result."""
    with contextlib.redirect_stdout(io.StringIO()):
        return function()


def same(ours: dict, theirs: dict) -> bool:
    """True if every number that both dicts hold is equal (to 1e-12)."""
    keys = [k for k in ("auc", "threshold", "f1", "accuracy", "exam_orders") if k in theirs]
    return all(abs(float(ours[k]) - float(theirs[k])) < 1e-12 for k in keys)


# When each order's first review form was created (one row per reviewed order).
REVIEW_TIME_SQL = """
SELECT order_id, min(review_creation_date) AS review_created
FROM order_reviews GROUP BY order_id
"""


def facts(data: pd.DataFrame) -> None:
    """Part 5: the numbers quoted in the review comments of the model answer."""
    stars = data.groupby("late")["review_score"].mean()
    print(f"   average stars: late orders {stars[1]:.2f}, on-time orders {stars[0]:.2f}")
    with connect() as conn:
        cursor = conn.execute(REVIEW_TIME_SQL)
        review = pd.DataFrame(cursor.fetchall(), columns=["order_id", "review_created"])
    times = data[["order_id", "order_purchase_timestamp", "order_delivered_customer_date"]]
    times = times.merge(review, on="order_id", how="left", validate="one_to_one")
    timeline = leakage.known_after(
        times["order_purchase_timestamp"], {"review_score": times["review_created"]}
    )
    after = timeline.loc["review_score"]
    print(
        f"   review form created after the purchase: {after['after']:.2%} of reviewed orders,"
        f" median {after['median_days']:.2f} days after it"
    )
    # The form's date has no time of day (always midnight), so compare it with the DAY of
    # delivery: .dt.normalize() sets the delivery time to midnight of the same day.
    delivered_day = times["order_delivered_customer_date"].dt.normalize()
    to_delivery = (times["review_created"] - delivered_day).dt.days
    print(
        "   review form created on or after the day of delivery:"
        f" {(to_delivery >= 0).sum() / to_delivery.notna().sum():.2%}"
    )
    rows = np.arange(len(data))
    late = data["late"].to_numpy()
    by_time = (data["order_purchase_timestamp"] >= CUT).to_numpy()
    nobody = np.zeros(by_time.sum(), dtype=bool)
    print(
        "   'call nobody' on the exam by time: weighted F1"
        f" {f1_score(late[by_time], nobody, average='weighted'):.4f},"
        f" F1 of the late orders {f1_score(late[by_time], nobody, zero_division=0):.4f},"
        f" accuracy {accuracy_score(late[by_time], nobody):.2%}"
    )
    # ROC-AUC fed with yes/no calls (predict(), threshold 0.5) instead of probabilities.
    first = first_model(FEATURES).fit(data.loc[~by_time, FEATURES], late[~by_time])
    calls = first.predict(data.loc[by_time, FEATURES])
    probabilities = first.predict_proba(data.loc[by_time, FEATURES])[:, 1]
    print(
        "   the first model on the exam by time: ROC-AUC from probabilities"
        f" {roc_auc_score(late[by_time], probabilities):.4f}, from predict()'s yes/no calls"
        f" {roc_auc_score(late[by_time], calls):.4f} ({int(calls.sum())} orders called late)"
    )
    train, exam = train_test_split(rows, test_size=0.2, random_state=42)
    overlap = leakage.group_overlap(data["seller_id"].iloc[train], data["seller_id"].iloc[exam])
    print(
        f"   Leo's random split: exam orders whose seller is also in training {overlap.test_rows_seen:.2%}"
    )
    bought = data["order_purchase_timestamp"].to_numpy()
    newer = np.searchsorted(np.sort(bought[train]), bought[exam], side="right")
    share_newer = 1 - newer / len(train)
    print(
        "   Leo's random split: training orders bought after the exam order,"
        f" {np.median(share_newer):.1%} for the middle exam order"
    )


def main() -> None:
    """Load the orders once, then print parts 1 to 5 (see the top of this file)."""
    data = buggy_train.load_data()  # Leo's loader: it also brings the review score

    print("1. The switches against the two scripts")
    leo, honest = run(data, set(MISTAKES)), run(data, set())
    print(f"   all five on  = buggy_train.py: {same(leo, quietly(buggy_train.main))}")
    print(f"   all five off = fixed_train.py: {same(honest, quietly(fixed_train.main))}")

    print("\n2. The fixes in review order (each line fixes one more mistake)")
    print(line("Leo's script (all five)", leo))
    on = set(MISTAKES)
    for mistake in MISTAKES:
        on = on - {mistake}
        print(line(f"+ fixed {mistake}", run(data, on)))

    print("\n3. Each mistake alone, added to the honest script")
    print(line("honest script (none)", honest))
    for mistake in MISTAKES:
        print(line(f"only {mistake}", run(data, {mistake})))

    print("\n4. For comparison: the honest script without the seller's late share")
    print(line("first model's three inputs", run(data, set(), seller=False)))

    print("\n5. Facts quoted in the review comments")
    facts(data)


if __name__ == "__main__":
    main()
