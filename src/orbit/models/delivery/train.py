"""The first late-delivery model, end to end: train, score, save, load, predict.

How to run it, from the project folder (~/orbit), with the database container running and
the shop loaded ('Meet the data: load the shop into Postgres'):

    uv run python -m orbit.models.delivery.train

It takes about 3 seconds, only reads the database, and writes one file:
models/delivery/first_model.joblib (the folder models/ at the top of the project is
git-ignored: model files are rebuilt from code and data, not stored in git).

What this script does (the life of a model, one step per numbered comment in main()):
    1. Data      loads the delivered orders with their label `late` (load_orders) and puts
                 the three inputs next to them (load_features): the distance from the seller
                 to the customer, the weight of the parcel, and the promised number of days.
    2. Split     sets the newest orders aside as the exam (split_by_time, cut 1 June 2018).
    3. Pipeline  builds a scikit-learn pipeline of three steps: fill the missing values,
                 put the three columns on the same scale, and a logistic regression.
    4. Train     fits the pipeline on the training orders (scikit-learn calls it `fit`).
    5. Score     predicts the test orders, which the model has never seen: the accuracy next
                 to the baseline "always on time", and how many late orders are among the 5%
                 of orders with the highest probability of being late.
    6. Save      writes the trained pipeline to a model file with joblib.
    7. Load      reads the file back, as another program would, and checks that it gives the
                 same answers.
    8. Predict   gives the probability of being late for two brand-new, made-up orders
                 (scikit-learn calls it `predict`; the general word is inference).
It also prints three measurements: how long training took, how big the file is, and how long
one prediction takes.

Words used below:
    model             a rule that takes an example (an order) and gives a prediction
    feature           a column the model uses as an input, known at the moment of prediction
    training (fit)    letting the model find its rule in the training orders and their labels
    inference         using a trained model on new examples; scikit-learn's word is `predict`
    probability       a number from 0 to 1 that says how likely something is: 0.08 = 8 in 100
    logistic regression  a small ready-made model that gives a probability for a yes/no
                      question; used here as a closed box ('Logistic regression by hand'
                      opens it later)
    pipeline          a chain of steps that is trained and used as one object
    model file        the trained pipeline written to disk, so that another program can use
                      it without training again
    joblib            a library that writes Python objects to a file and reads them back
    threshold         the probability above which an order is called late; predict() uses 0.5
"""

import time
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from orbit.models.delivery.baseline import accuracy, late_caught
from orbit.models.delivery.data import LABEL, load_orders
from orbit.models.delivery.features import FEATURES, add_features, distance_km, load_features
from orbit.models.delivery.split import split_by_time

# Where the trained model goes: models/delivery/ at the top of the project. This file is
# src/orbit/models/delivery/train.py, so the project folder is four levels up.
PROJECT = Path(__file__).resolve().parents[4]
MODEL_FILE = PROJECT / "models" / "delivery" / "first_model.joblib"

# The share of the riskiest orders that Leo's team could warn: 5%, one order in twenty.
TOP_SHARE = 0.05


def build_pipeline() -> Pipeline:
    """The untrained model: three steps that are trained together and used together.

    Out: a scikit-learn Pipeline. Its steps, in order:
        fill   SimpleImputer(strategy="median") replaces a missing value with the median (the
               middle value) of its column; fit() learns the three medians from the
               training orders, and every later prediction reuses them
        scale  StandardScaler() turns each column into "how many typical spreads above or
               below its average", so that kilometres (hundreds) and kilograms (ones) become
               numbers of the same size; fit() learns each column's average and spread
        model  LogisticRegression() with scikit-learn's default settings; fit() learns one
               weight per column and one starting number, and predict_proba() turns them into
               a probability of "late"
    """
    return Pipeline(
        [
            ("fill", SimpleImputer(strategy="median")),
            ("scale", StandardScaler()),
            ("model", LogisticRegression()),
        ]
    )


def late_probability(model: Pipeline, orders: pd.DataFrame) -> np.ndarray:
    """The model's probability that each order will be late.

    In:  a trained pipeline, and orders with the columns of FEATURES.
    Out: one number from 0 to 1 per order. predict_proba() gives two columns, the probability
         of class 0 (on time) and of class 1 (late), which add up to 1; [:, 1] keeps the second.
    """
    return model.predict_proba(orders[FEATURES])[:, 1]


def caught_in_top(labels: pd.Series, probabilities: np.ndarray, share: float) -> tuple[int, int]:
    """How many late orders are among the `share` of orders with the highest probability.

    In:  the labels (1 = late), the model's probabilities (same order), and a share such as
         0.05 for "the riskiest 5%".
    Out: (flagged, caught): how many orders are in that top group, and how many of them were
         really late. Example: probabilities 0.9, 0.1, 0.5, 0.2 with labels 1, 0, 0, 1 and
         share 0.5: the top two are the 0.9 (late) and the 0.5 (on time), so (2, 1).
    """
    flagged = round(share * len(labels))
    # argsort sorts positions from the smallest probability to the largest; on -probabilities
    # it gives the largest first. "stable" keeps ties in their original order, so the result
    # is the same on every run.
    riskiest = np.argsort(-probabilities, kind="stable")[:flagged]
    return flagged, int(labels.to_numpy()[riskiest].sum())


def save_model(model: Pipeline, path: Path = MODEL_FILE) -> int:
    """Write the trained pipeline to a model file and return the file's size in bytes.

    joblib.dump() turns the Python object (the three steps with everything they learned)
    into bytes and writes them to `path`. The folder is created if it does not exist.
    """
    path.parent.mkdir(parents=True, exist_ok=True)  # parents=True: create missing folders too
    joblib.dump(model, path)
    return path.stat().st_size


def load_model(path: Path = MODEL_FILE) -> Pipeline:
    """Read a model file written by save_model() and return the trained pipeline.

    Load only files you made or trust: reading such a file can run code hidden in it. Load
    it with the same scikit-learn version that saved it (uv.lock pins it for this project).
    """
    return joblib.load(path)


def made_up_orders() -> pd.DataFrame:
    """Two brand-new orders that are in no table: the same parcel, sent far and sent near.

    Both come from a seller in São Paulo, weigh 2.5 kg and were promised in 15 days. One goes
    to a customer in Recife, in the north-east; the other to a customer in Campinas, about
    84 km away. The distances come from the same helper that made the training inputs.
    """
    sao_paulo, recife, campinas = (-23.55, -46.63), (-8.05, -34.88), (-22.91, -47.06)
    return pd.DataFrame(
        {
            "distance_km": [distance_km(*sao_paulo, *recife), distance_km(*sao_paulo, *campinas)],
            "weight_kg": [2.5, 2.5],
            "promised_days": [15.0, 15.0],
        },
        index=["to Recife", "to Campinas"],
    )


def time_one_order(model: Pipeline, order: pd.DataFrame, repeats: int = 100) -> float:
    """How long one prediction for one order takes, in seconds: the median of `repeats` runs.

    One order alone is how a live service would ask (one customer at a time), and most of its
    time is checking the input, not arithmetic. The median (the middle value after sorting)
    ignores the few runs that the computer slowed down for other work.
    """
    times = []
    for _ in range(repeats):
        start = time.perf_counter()
        late_probability(model, order)
        times.append(time.perf_counter() - start)
    return float(np.median(times))


def main() -> None:
    # 1. Data: the examples with their label, and the three inputs next to them.
    orders = add_features(load_orders(), load_features())
    # 2. Split: learn from the past, take the exam on the newest three months.
    train, test = split_by_time(orders)
    # 3. Pipeline: fill the gaps, put the columns on one scale, a logistic regression.
    model = build_pipeline()
    # 4. Train (fit): the pipeline learns medians, averages, spreads and weights.
    start = time.perf_counter()  # a clock for short durations, in seconds
    model.fit(train[FEATURES], train[LABEL])
    fit_seconds = time.perf_counter() - start
    # 5. Score on the exam, which the model has never seen.
    start = time.perf_counter()
    probabilities = late_probability(model, test)
    per_order = (time.perf_counter() - start) / len(test)
    called = pd.Series(model.predict(test[FEATURES]), index=test.index)  # threshold 0.5
    flagged, caught = caught_in_top(test[LABEL], probabilities, TOP_SHARE)
    late = int(test[LABEL].sum())
    # 6. Save the trained pipeline to a file.
    size = save_model(model)
    # 7. Load it again, as a different program would, and check it answers the same.
    loaded = load_model()
    same = np.allclose(late_probability(loaded, test), probabilities)
    # 8. Predict for brand-new orders that no table holds.
    new = made_up_orders()
    new["late probability"] = late_probability(loaded, new)
    one_order = time_one_order(loaded, new.iloc[[0]])

    print(f"trained on {len(train):,} orders in {fit_seconds * 1000:.0f} ms")
    print(f"exam: {len(test):,} orders, {late} late ({late / len(test):.2%})")
    right = round(accuracy(test[LABEL], called) * len(test))
    print(
        f"accuracy at threshold 0.5: {right:,} of {len(test):,} right ({right / len(test):.2%});"
        f" baseline 'always on time': {len(test) - late:,} ({1 - late / len(test):.2%})"
    )
    print(
        f"called late: {int(called.sum())}, of them really late: {late_caught(test[LABEL], called)}"
    )
    print(
        f"riskiest {TOP_SHARE:.0%} ({flagged} orders): {caught} of {late} late orders"
        f"  (random pick of {flagged}: about {TOP_SHARE * late:.1f})"
    )
    print(f"average probability on the exam: {probabilities.mean():.2%}")
    print(
        f"model file: {MODEL_FILE.relative_to(PROJECT)}, {size:,} bytes; loaded, same answers: {same}"
    )
    print(
        f"prediction time: {per_order * 1e6:.2f} µs per order in a batch,"
        f" {one_order * 1000:.2f} ms for one order alone (median of 100)"
    )
    print(new.round(3).to_string())


if __name__ == "__main__":
    main()
