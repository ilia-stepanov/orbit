"""Why exact-output tests break on a model, and how seeds and tolerances keep tests steady.

From 'Tests for machine learning code'. Five small experiments behind the numbers of the page:

    1. exact   train the model of the course with changes that break nothing (the exam cut
               one day earlier, no penalty instead of alpha 1.0) and compare the numbers an exact-output test would pin
    2. order   the same rows in another order: how far apart the weights are
    3. noise   the exam AUC of a model that learned nothing (shuffled labels), for 300 seeds
               on 2,000 and on 20,000 made-up orders: how often a band around 0.5 fails
    4. clock   how long fit() takes, 30 times: why a test on time fails now and then
    5. made-up the numbers behind the training-code tests: what the model learns from the
               made-up rule, from shuffled labels and from labels that ignore the inputs

How to run it, from the project folder (~/orbit), with the database container running (it
only reads):

    uv run python labs/117-tests-for-machine-learning-code/flaky.py

It takes about half a minute and writes flaky_results.txt next to this file.

Words used below:
    exact-output test   a test that compares an output with one fixed value, as in
                        'Test the pipeline' (21 rows in, 20 good, 1 rejected)
    flaky test          a test that passes and fails on the same code, depending on luck:
                        a random draw, the clock, the order of rows, the load of the server
    tolerance           how far a value may be from the expected one and still pass
    seed                the starting number of a random generator: same seed, same numbers
    ROC-AUC             the chance that a random late order gets a higher probability than a
                        random on-time order: 0.5 is a coin
"""

import time
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score
from threadpoolctl import threadpool_limits

from orbit.models.delivery.data import LABEL
from orbit.models.delivery.settings import Settings
from orbit.models.delivery.synthetic import synthetic_orders
from orbit.models.delivery.train import late_probability, load_examples, made_up_orders, train

HERE = Path(__file__).resolve().parent
lines: list[str] = []


def say(text: str) -> None:
    """Print a line and keep it for the results file."""
    print(text, flush=True)
    lines.append(text)


def exact(orders: pd.DataFrame) -> None:
    """Experiment 1: harmless changes, and the numbers an exact test would have pinned."""
    base = train(Settings(), orders)
    exam = base.test  # the same 18,603 exam orders for every variant
    variants = {
        "the model of the course": Settings(),
        "exam cut one day earlier": Settings(cut_date=pd.Timestamp("2018-05-31")),
        "alpha 0 instead of 1.0": Settings(alpha=0.0),
    }
    p0 = late_probability(base.model, exam)
    say("1. exact: harmless changes, scored on the same exam")
    for name, settings in variants.items():
        model = train(settings, orders).model
        p = late_probability(model, exam)
        recife = late_probability(model, made_up_orders())[0]
        say(
            f"   {name:<26} AUC {roc_auc_score(exam[LABEL], p):.6f}  Recife {recife:.4f}"
            f" (shown as {recife:.3f})  largest change of a probability {np.abs(p - p0).max():.6f}"
        )


def order(orders: pd.DataFrame) -> None:
    """Experiment 2: the same rows in another order."""
    first = train(Settings(), orders).model.named_steps["model"].coef_
    again = train(Settings(), orders).model.named_steps["model"].coef_
    with threadpool_limits(1):  # let the math libraries (OpenBLAS, OpenMP) use one thread
        one_thread = train(Settings(), orders).model.named_steps["model"].coef_
    shuffled = orders.sample(frac=1, random_state=1)
    other = train(Settings(), shuffled).model.named_steps["model"].coef_
    say(
        "2. order: same rows, same order: weights identical bit for bit: "
        + str(bool(np.array_equal(first, again)))
    )
    say(f"   same rows, one thread instead of all: identical: {np.array_equal(first, one_thread)}")
    say(
        f"   same rows, another order: largest difference of a weight {np.abs(other - first).max():.1e}"
    )


def noise() -> None:
    """Experiment 3: the AUC of a model that learned nothing, for 300 seeds."""
    say("3. noise: exam AUC with shuffled labels, 300 seeds each")
    for n in (2_000, 20_000):
        aucs = []
        for seed in range(300):
            made_up = synthetic_orders(n=n, seed=seed)
            rng = np.random.default_rng(seed)
            made_up[LABEL] = rng.permutation(made_up[LABEL].to_numpy())
            trained = train(Settings(), made_up)
            aucs.append(
                roc_auc_score(trained.test[LABEL], late_probability(trained.model, trained.test))
            )
        a = np.array(aucs)
        outside = {band: int((np.abs(a - 0.5) > band).sum()) for band in (0.02, 0.05, 0.10)}
        say(
            f"   {n:>6,} orders: spread (standard deviation) {a.std():.4f}, lowest {a.min():.3f},"
            f" highest {a.max():.3f}; seeds outside 0.5 +- 0.02: {outside[0.02]}, +- 0.05:"
            f" {outside[0.05]}, +- 0.10: {outside[0.10]} (of 300)"
        )


def clock(orders: pd.DataFrame) -> None:
    """Experiment 4: the time of fit(), 30 runs."""
    times = []
    for _ in range(30):
        start = time.perf_counter()
        train(Settings(), orders)
        times.append((time.perf_counter() - start) * 1000)
    t = np.array(times)
    say(
        f"4. clock: split + fit of the real model, 30 runs: fastest {t.min():.0f} ms, median"
        f" {np.median(t):.0f} ms, slowest {t.max():.0f} ms; runs above 1.5 x the median:"
        f" {int((t > 1.5 * np.median(t)).sum())}"
    )


def made_up_world() -> None:
    """Experiment 5: the numbers behind the training-code tests, with their seeds."""
    from orbit.models.delivery.synthetic import true_probability

    trained = train(Settings(), synthetic_orders(n=20_000, seed=1, holes=0))
    test = trained.test
    best = roc_auc_score(test[LABEL], true_probability(test["distance_km"], test["promised_days"]))
    weights = trained.model.named_steps["model"].coef_[0]
    say(
        f"5. made-up world (seed 1): {len(trained.train):,} train, {len(test):,} exam,"
        f" {int(test[LABEL].sum())} late; model AUC"
        f" {roc_auc_score(test[LABEL], late_probability(trained.model, test)):.4f}, the rule"
        f" itself {best:.4f}; weights {weights.round(3).tolist()}"
    )
    shuffled = synthetic_orders(n=20_000, seed=2)
    shuffled[LABEL] = np.random.default_rng(2).permutation(shuffled[LABEL].to_numpy())
    noise_only = synthetic_orders(n=20_000, seed=3, signal=False)
    for name, orders in [
        ("shuffled labels (seed 2)", shuffled),
        ("no signal (seed 3)", noise_only),
    ]:
        t = train(Settings(), orders)
        auc = roc_auc_score(t.test[LABEL], late_probability(t.model, t.test))
        say(f"   {name}: exam AUC {auc:.4f}")
    small = synthetic_orders(n=2_000, seed=5)
    sums = [
        np.abs(train(Settings(alpha=a), small).model.named_steps["model"].coef_).sum()
        for a in (1.0, 1_000.0)
    ]
    say(f"   sum of the weights (seed 5): alpha 1.0 {sums[0]:.2f}, alpha 1,000 {sums[1]:.2f}")


if __name__ == "__main__":
    real = load_examples()  # the 96,470 real orders, read once
    exact(real)
    order(real)
    noise()
    clock(real)
    made_up_world()
    (HERE / "flaky_results.txt").write_text("\n".join(lines) + "\n")
