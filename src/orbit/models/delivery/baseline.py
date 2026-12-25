"""The first prediction: "every order arrives on time", and how often that guess is right.

How to run it, from the project folder (~/orbit), with the database container running and
the shop loaded ('Meet the data: load the shop into Postgres'):

    uv run python -m orbit.models.delivery.baseline

What this script does:
    1. It loads the delivered orders with their label `late` (1 = late, 0 = on time) from the
       shop's database, with load_orders() from data.py, and times the load.
    2. It makes three predictions for every order, none of which looks at the order at all:
       "on time" for every order, "late" for every order, and a random guess that says
       "late" for the same share of orders as were really late.
    3. For each prediction it prints its accuracy (the share of orders it got right) and how
       many of the late orders it caught. The first line is the baseline: the score every
       real model must beat.

Words used below:
    model           a rule that takes an example (an order) and gives a prediction; a rule
                    found by a program from examples, or, here, the simplest rule there is
    prediction      the model's answer for one example: 1 (late) or 0 (on time)
    label           the right answer of an example, known for the orders that arrived
    baseline        the simplest sensible prediction, made before any real model, to set the
                    bar: a model that does not beat it has learned nothing useful
    accuracy        right predictions divided by all predictions, from 0.0 to 1.0
    caught          a late order that the prediction called late
    seed            the starting number of a random number generator: the same seed gives
                    the same "random" numbers on every run, so the result can be repeated
"""

import time

import numpy as np
import pandas as pd

from orbit.models.delivery.data import LABEL, load_orders


def predict_on_time(orders: pd.DataFrame) -> pd.Series:
    """The baseline: predict "on time" (0) for every order, whatever the order looks like.

    In:  the orders (only how many there are matters).
    Out: a Series of zeros, one per order, with the same row labels as `orders`.
    """
    return pd.Series(0, index=orders.index, name="prediction")


def predict_late(orders: pd.DataFrame) -> pd.Series:
    """The opposite guess: predict "late" (1) for every order."""
    return pd.Series(1, index=orders.index, name="prediction")


def predict_at_random(orders: pd.DataFrame, late_share: float, seed: int = 0) -> pd.Series:
    """A random guess: say "late" for about `late_share` of the orders, picked at random.

    In:  the orders, the share to call late (0.0 to 1.0), and the seed of the random numbers.
    Out: a Series of 1s and 0s, one per order.

    rng.random(n) gives n random numbers between 0 and 1, spread evenly; a number below
    `late_share` happens for about that share of them. With late_share = 0.07, about 7 of
    every 100 orders get a 1.
    """
    rng = np.random.default_rng(seed)  # a random number generator that starts from `seed`
    guesses = (rng.random(len(orders)) < late_share).astype(int)
    return pd.Series(guesses, index=orders.index, name="prediction")


def accuracy(labels: pd.Series, predictions: pd.Series) -> float:
    """The share of predictions that equal the label: right answers / all answers.

    In:  the labels and the predictions, two Series of 0s and 1s of the same length.
    Out: a number from 0.0 (all wrong) to 1.0 (all right). Example: labels 0, 0, 1, 0 and
         predictions 0, 0, 0, 0 are right 3 times out of 4: accuracy 0.75.
    """
    if len(labels) == 0:
        raise ValueError("accuracy of zero predictions is not defined")
    # labels == predictions gives True or False per row; the mean of True/False is the share
    # of True, because Python counts True as 1 and False as 0.
    return float((labels.to_numpy() == predictions.to_numpy()).mean())


def late_caught(labels: pd.Series, predictions: pd.Series) -> int:
    """How many of the late orders (label 1) the prediction also called late (prediction 1)."""
    return int(((labels.to_numpy() == 1) & (predictions.to_numpy() == 1)).sum())


def main() -> None:
    # Step 1: load the examples, and time it. perf_counter() is a clock for measuring
    # short durations; the difference of two readings is the time in seconds.
    start = time.perf_counter()
    orders = load_orders()
    seconds = time.perf_counter() - start

    labels = orders[LABEL]
    late = int(labels.sum())  # the labels are 1 or 0, so their sum counts the late orders
    late_share = late / len(orders)
    print(f"Loaded {len(orders):,} delivered orders in {seconds:.2f} s")
    print(f"Late (delivered on a day after the promised day): {late:,} ({late_share:.2%})")
    print()

    # Step 2: three predictions that never look at an order.
    predictions = {
        "always on time (baseline)": predict_on_time(orders),
        "always late": predict_late(orders),
        f"random, {late_share:.2%} late": predict_at_random(orders, late_share),
    }

    # Step 3: score each one. The f-string codes: <28 pads the text to 28 characters, >8.2%
    # prints a share as a percentage with 2 decimals, right-aligned in 8 characters.
    print(f"{'prediction':<28}{'accuracy':>9}   late orders caught")
    for name, predicted in predictions.items():
        right = accuracy(labels, predicted)
        caught = late_caught(labels, predicted)
        print(f"{name:<28}{right:>9.2%}   {caught:>5,} of {late:,}")


if __name__ == "__main__":
    main()
