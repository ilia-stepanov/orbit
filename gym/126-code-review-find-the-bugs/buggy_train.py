"""Leo's late-delivery model, version 2: two more inputs and a much better score.

This is the script under review in 'Code review: find the bugs'. It was written for the drill:
it runs without an error, it prints a great score, and it holds five silent mistakes of the
kinds taught in phase 09. Read it from top to bottom; do not fix it here. Write what you find
in task.py, next to this file.

How to run it, from the project folder (~/orbit), with the database container running and the
shop loaded ('Meet the data: load the shop into Postgres'):

    uv run python gym/126-code-review-find-the-bugs/buggy_train.py

It takes about 5 seconds, only reads the database, and writes nothing.

What the script does (Leo's plan; each step is a numbered comment in main()):
    1. Data       the delivered orders with their label `late` and the three inputs of the
                  first model (distance, weight, promised days), plus two columns from the
                  database: the seller of each order and the customer's review score.
    2. Features   each seller's late share; missing values filled with the median; every
                  column put on one scale.
    3. Split      80% of the orders to learn from, 20% for the exam.
    4. Train      a logistic regression.
    5. Threshold  tries 19 thresholds (0.05, 0.10, ..., 0.95) and keeps the one with the best F1.
    6. Report     the exam AUC, and the F1 and the accuracy at that threshold.

Words used below:
    label           the right answer of an order: `late` = 1 if it arrived after the promised
                    day, 0 if not
    feature, input  a column the model reads to make its prediction
    exam            the orders kept aside to measure the model (the test set)
    review score    the stars (1 to 5) a customer gives the order in the shop's review form
    late share      of a seller's orders, the share that arrived late (the mean of `late`)
    median          the middle value of a column after sorting it
    StandardScaler  scikit-learn's step that turns each column into "how many typical spreads
                    above or below its average", so that all columns have the same size
    train_test_split  scikit-learn's function that cuts rows into two parts
    probability     a number from 0 to 1: the model's belief that an order will be late
    threshold       the probability from which an order is called late
    F1              one number for the mistakes of a yes/no prediction (the harmonic mean of
                    precision and recall, 'Precision and recall')
    ROC-AUC         the chance that a random late order gets a higher probability than a random
                    on-time one ('ROC-AUC by hand')
"""

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, f1_score, roc_auc_score
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler

from orbit.data.shop_db import connect
from orbit.models.delivery.data import load_orders
from orbit.models.delivery.features import add_features, load_features

# Two more columns per delivered order: the seller of the order's first item, and the
# customer's review score. An order can have several reviews (547 do), so the scores are
# averaged per order first: one row per order, and the merge below cannot repeat orders.
EXTRA_SQL = """
SELECT o.order_id,
       first_item.seller_id,
       stars.review_score
FROM orders o
JOIN order_items first_item
  ON first_item.order_id = o.order_id AND first_item.order_item_id = 1
LEFT JOIN (SELECT order_id, avg(review_score)::float8 AS review_score
           FROM order_reviews GROUP BY order_id) AS stars
  ON stars.order_id = o.order_id
WHERE o.order_status = 'delivered'
  AND o.order_delivered_customer_date IS NOT NULL
"""

# The inputs of the model: the three of the first model and two new ones.
INPUTS = [
    "distance_km",
    "weight_kg",
    "promised_days",
    "review_score",  # unhappy customers are a sign that something went wrong
    "seller_late_share",  # some sellers are late far more often than others
]

# The thresholds to try: 0.05, 0.10, ..., 0.95 (np.arange stops before 1.0).
THRESHOLDS = np.round(np.arange(0.05, 1.0, 0.05), 2)


def load_data() -> pd.DataFrame:
    """The delivered orders with the label, the three first inputs, seller_id and review_score.

    Out: one row per delivered order (96,470), oldest purchase first.
    """
    orders = add_features(load_orders(), load_features())
    with connect() as conn:
        cursor = conn.execute(EXTRA_SQL)
        extra = pd.DataFrame(cursor.fetchall(), columns=[c.name for c in cursor.description])
    # validate="one_to_one": stop with an error if an order appears twice on either side.
    return orders.merge(extra, on="order_id", how="left", validate="one_to_one")


def f1(y_true, called) -> float:
    """F1 of the yes/no calls against the labels.

    average="weighted" computes F1 for each class (late and on time) and averages them,
    each counted by its number of orders, so that every order counts in the score.
    """
    return f1_score(y_true, called, average="weighted")


def main() -> dict:
    """Train, choose the threshold, print the report, and return the numbers in a dict."""
    # 1. Data.
    data = load_data()

    # 2. Features, computed on all the orders, so that the numbers are as stable as possible.
    # The seller's late share: of all the seller's orders, the share that arrived late.
    data["seller_late_share"] = data.groupby("seller_id")["late"].transform("mean")
    X = data[INPUTS].fillna(data[INPUTS].median())  # holes get the median of their column
    X = StandardScaler().fit_transform(X)  # every column on the same scale
    y = data["late"].to_numpy()

    # 3. Split: 80% to learn from, 20% for the exam. random_state=42 makes the cut the
    # same on every run, so the numbers can be repeated.
    X_train, X_exam, y_train, y_exam = train_test_split(X, y, test_size=0.2, random_state=42)

    # 4. Train.
    model = LogisticRegression()
    model.fit(X_train, y_train)
    # predict_proba gives two columns, P(on time) and P(late); [:, 1] keeps P(late).
    probabilities = model.predict_proba(X_exam)[:, 1]

    # 5. Threshold: try each one and keep the one with the best F1.
    scores = {t: f1(y_exam, probabilities >= t) for t in THRESHOLDS}
    best = max(scores, key=scores.get)
    called = probabilities >= best

    # 6. Report.
    numbers = {
        "train_orders": len(y_train),
        "exam_orders": len(y_exam),
        "exam_late": int(y_exam.sum()),
        "auc": roc_auc_score(y_exam, probabilities),
        "threshold": float(best),
        "f1": f1(y_exam, called),
        "accuracy": accuracy_score(y_exam, called),
    }
    print(f"trained on {numbers['train_orders']:,} orders; exam {numbers['exam_orders']:,} orders")
    print(f"exam ROC-AUC:  {numbers['auc']:.4f}   (the first model: 0.7343)")
    print(f"best threshold: {numbers['threshold']:.2f}")
    print(f"F1:            {numbers['f1']:.4f}")
    print(f"accuracy:      {numbers['accuracy']:.2%}")
    return numbers


if __name__ == "__main__":
    main()
