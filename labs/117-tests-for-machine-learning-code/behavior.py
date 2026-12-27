"""Measure the finished late-delivery model: the numbers behind its behavior tests and floors.

From 'Tests for machine learning code'. A behavior test needs a size: "5 more promised days
lower the probability" by how much? And a floor needs a range: how low can the exam AUC fall
by luck alone? This script measures both on the real shop, so the limits in
tests/test_delivery_data_and_behavior.py and in checks.py (FLOORS) are chosen from numbers,
not guessed.

How to run it, from the project folder (~/orbit), with the database container running (it
only reads):

    uv run python labs/117-tests-for-machine-learning-code/behavior.py

It takes about 30 seconds and writes behavior_results.txt next to this file.

What this script does:
    1. It trains the model of the course (Settings()) on the real orders.
    2. Directions: for every exam order it changes one input (5 promised days more or less,
       1,000 km farther, 10 kg or 1 gram heavier) and measures how the probability moves:
       median, smallest, largest, and the share of orders that moved up.
    3. Invariances: it changes what the model must ignore (the ids, the purchase time, the
       order of columns and rows, one order alone instead of a batch) and measures the
       largest change.
    4. Floors: a bootstrap of the exam (1,000 new exams drawn from it with replacement,
       seed 0) gives the range of the AUC and of Leo's list (late orders among the riskiest
       930) that luck alone produces; then the model is trained without each input in turn,
       to see which broken models a floor would catch, and two broken pipelines of
       mutants.py (alpha 10,000, no scaling step) are measured.

Words used below:
    exam            the 18,603 orders bought from 1 June 2018 on, never seen in training
    bootstrap       drawing many new exams of the same size from the exam itself, with
                    replacement (an order can be drawn twice), to see how much a score moves
                    by luck ('Is the difference real?')
    ROC-AUC         the chance that a random late order gets a higher probability than a
                    random on-time order: 0.5 is a coin
    Leo's list      the 5% riskiest exam orders, 930, which Leo's team calls
    median          the middle value after sorting
"""

from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.pipeline import Pipeline

from orbit.models.delivery.checks import FLOORS, effect_of_change
from orbit.models.delivery.data import LABEL
from orbit.models.delivery.settings import Settings
from orbit.models.delivery.train import (
    build_pipeline,
    caught_in_top,
    late_probability,
    load_examples,
    train,
)

HERE = Path(__file__).resolve().parent
lines: list[str] = []


def say(text: str) -> None:
    """Print a line and keep it for the results file."""
    print(text, flush=True)
    lines.append(text)


def directions(model, exam: pd.DataFrame) -> None:
    """Step 2: how the probability moves when one input changes, on every exam order."""
    known = exam[exam["distance_km"].notna()]  # a missing distance stays missing when moved
    say(f"2. directions, on the {len(known):,} exam orders with a known distance")
    for column, change in [
        ("promised_days", 5),
        ("promised_days", -5),
        ("distance_km", 1_000),
        ("weight_kg", 10),
        ("weight_kg", 0.001),
    ]:
        moved = effect_of_change(model, known, column, change)
        say(
            f"   {column} {change:+g}: median {np.median(moved):+.4f}, smallest"
            f" {moved.min():+.5f}, largest {moved.max():+.4f}, moved up {np.mean(moved > 0):.1%}"
        )


def invariances(model, exam: pd.DataFrame) -> None:
    """Step 3: what must not change the answer, and the largest change seen."""
    p = late_probability(model, exam)
    other = exam.assign(order_id="x", customer_id="y", order_purchase_timestamp=pd.NaT)
    columns = exam[exam.columns[::-1]]
    shuffled = exam.sample(frac=1, random_state=0)
    again = pd.Series(late_probability(model, shuffled), index=shuffled.index)
    alone = [late_probability(model, exam.iloc[[i]])[0] for i in range(200)]
    say("3. invariances: largest change of a probability")
    say(
        f"   other ids, customer and purchase time: {np.abs(late_probability(model, other) - p).max()}"
    )
    say(f"   columns in reverse order: {np.abs(late_probability(model, columns) - p).max()}")
    say(f"   rows shuffled: {np.abs(again.reindex(exam.index).to_numpy() - p).max()}")
    say(f"   200 orders one at a time vs in a batch: {np.abs(np.array(alone) - p[:200]).max()}")


def floors(orders: pd.DataFrame, exam: pd.DataFrame, p: np.ndarray) -> None:
    """Step 4: the bootstrap range of the exam scores, and broken models against the floors."""
    y = exam[LABEL].to_numpy()
    rng = np.random.default_rng(0)
    aucs, caught = [], []
    for _ in range(1_000):
        rows = rng.integers(0, len(y), len(y))  # a new exam of the same size, with replacement
        aucs.append(roc_auc_score(y[rows], p[rows]))
        caught.append(caught_in_top(pd.Series(y[rows]), p[rows], 0.05)[1])
    a, c = np.array(aucs), np.array(caught)
    say("4. floors")
    say(
        f"   exam AUC {roc_auc_score(y, p):.4f}; bootstrap 95% range {np.percentile(a, 2.5):.4f}"
        f" to {np.percentile(a, 97.5):.4f}, lowest {a.min():.4f}; draws below the floor"
        f" {FLOORS.min_auc}: {int((a < FLOORS.min_auc).sum())} of 1,000"
    )
    say(
        f"   Leo's list {caught_in_top(exam[LABEL], p, 0.05)[1]} of 930; bootstrap 95% range"
        f" {np.percentile(c, 2.5):.0f} to {np.percentile(c, 97.5):.0f}, lowest {c.min()};"
        f" draws below the floor {FLOORS.min_caught_in_top}:"
        f" {int((c < FLOORS.min_caught_in_top).sum())} of 1,000; a random list: about"
        f" {930 * y.mean():.1f}"
    )
    for features in [
        ("distance_km", "weight_kg"),
        ("distance_km", "promised_days"),
        ("weight_kg", "promised_days"),
    ]:
        broken = train(Settings(features=features), orders)
        q = late_probability(broken.model, broken.test, features)
        lost = ({"distance_km", "weight_kg", "promised_days"} - set(features)).pop()
        auc, top = roc_auc_score(y, q), caught_in_top(exam[LABEL], q, 0.05)[1]
        verdict = "fails" if auc < FLOORS.min_auc or top < FLOORS.min_caught_in_top else "passes"
        say(f"   without {lost:<14} AUC {auc:.4f}, Leo's list {top:>3}: the floor test {verdict}")
    # Two broken pipelines of mutants.py, measured: alpha 10,000 by a typo, and no scaling.
    train_part = orders[orders["order_purchase_timestamp"] < Settings().cut_date]
    columns = ["distance_km", "weight_kg", "promised_days"]
    broken = {
        "alpha 10,000 (a typo)": build_pipeline(alpha=10_000.0),
        "no scaling step": Pipeline(
            [("fill", SimpleImputer(strategy="median")), ("model", LogisticRegression())]
        ),
    }
    for name, model in broken.items():
        model.fit(train_part[columns], train_part[LABEL])
        q = late_probability(model, exam)
        known = exam[exam["distance_km"].notna()]
        effect = np.median(effect_of_change(model, known, "promised_days", 5))
        weight = model.named_steps["model"].coef_[0][0]
        say(
            f"   {name:<22} AUC {roc_auc_score(y, q):.4f}, Leo's list"
            f" {caught_in_top(exam[LABEL], q, 0.05)[1]}, median effect of +5 days"
            f" {effect:+.4f}, weight of distance {weight:.5f}"
        )


if __name__ == "__main__":
    orders = load_examples()
    trained = train(Settings(), orders)  # 1. the model of the course
    say(f"1. trained on {len(trained.train):,} orders; exam {len(trained.test):,} orders")
    directions(trained.model, trained.test)
    invariances(trained.model, trained.test)
    floors(orders, trained.test, late_probability(trained.model, trained.test))
    (HERE / "behavior_results.txt").write_text("\n".join(lines) + "\n")
