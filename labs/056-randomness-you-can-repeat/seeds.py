"""How much does a score move when only the random seed changes? Measured on the late-delivery model.

Run (from the project folder, ~/orbit, with the database container running and the shop
loaded, as after 'Meet the data: load the shop into Postgres'):

    uv run python labs/056-randomness-you-can-repeat/seeds.py              # 30 seeds
    uv run python labs/056-randomness-you-can-repeat/seeds.py --seeds 20   # fewer, faster

It takes about half a minute with 30 seeds, only reads the database, and writes nothing.

What the script does:
    1. Same seed, same numbers: the toy generator of scratch.numbers.randomness and NumPy's
       real generator, each started twice from the same seed and once from another seed. Then
       the same million numbers added in two different orders, which gives two sums.
    2. Why n - 1: it draws 200,000 samples of 3 dice rolls and averages the variance of each
       sample, computed with n and with n - 1, against the true variance of a die (35/12).
    3. A model with no randomness: the first model of 'The first model, end to end' (fill the
       gaps, scale, logistic regression), trained twice on the same orders. Same score twice.
    4. Experiment A, a random split: the orders are shuffled and cut with a different seed
       each time (same test size, 18,603 orders, as the split by time). Only the seed changes.
    5. Experiment B, a random sample of the training orders: the split by time stays, but the
       model learns from 10,000 training orders picked at random with a different seed.
    6. Experiment C, the model's own randomness: the split and the data stay the same, but the
       logistic regression is trained by stochastic gradient descent (SGDClassifier), which
       visits the training orders in a random order; only its random_state (seed) changes.
    7. Experiment D, the same as C with average=True: SGD keeps the average of its weights over
       all its steps, instead of the weights after the last, noisy step.
       For each experiment: the score of every seed, then the mean, the standard deviation
       (sample, n - 1), the smallest and the largest score, computed with summarize() from
       src/scratch/numbers/randomness.py. And a check that seed 0 run twice gives the same score.
    8. Opens experiment C up: for the seeds with the lowest and the highest score it prints how
       many epochs SGD ran, the three weights the model learned, and its log loss on the
       training orders, next to the same numbers of the first model (printed in part 3).

The score is the one of 'The first model, end to end': sort the exam orders by the model's
probability of "late", take the riskiest 5%, and count how many of them were really late. As
a share of all late exam orders, so that experiment A (whose exam changes with the seed) can
be compared with B and C.

Words used below:
    seed             the starting number of a random number generator: the same seed gives
                     the same "random" numbers, the same split, the same sample, on every run
    random split     shuffle the rows, cut off the test set (scikit-learn: train_test_split)
    split by time    older orders train, orders from 1 June 2018 on are the exam (021)
    riskiest 5%      the 5% of exam orders with the highest predicted probability of "late"
    caught           a late order that is among the riskiest 5%
    SGD              stochastic gradient descent: learning from a few examples at a time, in a
                     random order ('Batches, noise and bumpy ground'); scikit-learn's
                     SGDClassifier(loss="log_loss") trains a logistic regression this way
    epoch            one pass of the learning over all the training examples
    mean             the average; std is the standard deviation, the typical distance of a
                     score from the mean; min and max are the smallest and largest score
    weight           the number a logistic regression learns for each input; here after
                     scaling, so the three weights can be compared with each other
    float32, float64 decimal numbers stored in 4 bytes (about 7 correct digits) and in 8 bytes
                     (about 16 correct digits)
    log loss         the loss of logistic regression, the number training makes small: the
                     average of -log(probability given to the right answer); smaller is better
"""

import argparse
import time

import numpy as np
import pandas as pd
from sklearn.impute import SimpleImputer
from sklearn.linear_model import SGDClassifier
from sklearn.metrics import log_loss
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from orbit.models.delivery.data import LABEL, load_orders
from orbit.models.delivery.features import FEATURES, add_features, load_features
from orbit.models.delivery.split import split_by_time
from orbit.models.delivery.train import TOP_SHARE, build_pipeline, caught_in_top, late_probability
from scratch.numbers.randomness import ToyGenerator, summarize

# How many training orders experiment B keeps: about one in eight of the 77,867.
SAMPLE_SIZE = 10_000


def score(model, test: pd.DataFrame) -> tuple[int, int, float]:
    """How many late exam orders the model puts among the riskiest 5% of the exam.

    In:  a trained pipeline and the exam orders (with FEATURES and the label `late`).
    Out: (caught, late, share): late orders among the riskiest 5%, all late exam orders, and
         caught / late. Uses caught_in_top() of train.py, the score of the first model.
    """
    _, caught = caught_in_top(test[LABEL], late_probability(model, test), TOP_SHARE)
    late = int(test[LABEL].sum())
    return caught, late, caught / late


def sgd_pipeline(seed: int, average: bool = False) -> Pipeline:
    """The first model's pipeline, with the logistic regression trained by SGD instead.

    In:  the seed of the SGD (random_state), and whether to average the weights.
    Out: an untrained scikit-learn Pipeline.
    SGDClassifier settings:
        loss="log_loss"    the loss of logistic regression, so it learns the same kind of model
        random_state=seed  the seed of the order in which it visits the training orders: it
                           shuffles them before every epoch (shuffle=True is the default)
        average=True       keep the average of the weights over all the steps instead of the
                           weights after the last step, which smooths out the last noisy steps
        the rest           scikit-learn's defaults: at most 1,000 epochs, stop when the loss
                           improves by less than 0.001 for 5 epochs in a row
    """
    return Pipeline(
        [
            ("fill", SimpleImputer(strategy="median")),
            ("scale", StandardScaler()),
            ("model", SGDClassifier(loss="log_loss", random_state=seed, average=average)),
        ]
    )


def run_random_split(orders: pd.DataFrame, test_size: int, seed: int) -> tuple[int, int, float]:
    """Experiment A for one seed: a random split, then the first model, then its score.

    train_test_split shuffles the rows with the seed (random_state) and cuts off test_size
    rows as the exam. The model itself has no randomness: only the split changes.
    """
    train, test = train_test_split(orders, test_size=test_size, random_state=seed)
    model = build_pipeline().fit(train[FEATURES], train[LABEL])
    return score(model, test)


def run_sample(train: pd.DataFrame, test: pd.DataFrame, seed: int) -> tuple[int, int, float]:
    """Experiment B for one seed: learn from SAMPLE_SIZE training orders picked at random.

    rng.choice(n, size, replace=False) picks `size` different row positions out of n; the exam
    stays the split by time, so only the training orders change.
    """
    rng = np.random.default_rng(seed)
    rows = rng.choice(len(train), size=SAMPLE_SIZE, replace=False)
    sample = train.iloc[rows]  # iloc: rows by position
    model = build_pipeline().fit(sample[FEATURES], sample[LABEL])
    return score(model, test)


def run_sgd(
    train: pd.DataFrame, test: pd.DataFrame, seed: int, average: bool = False
) -> tuple[int, int, float]:
    """Experiments C and D for one seed: all training orders, the split by time, SGD."""
    model = sgd_pipeline(seed, average).fit(train[FEATURES], train[LABEL])
    return score(model, test)


def describe_model(model: Pipeline, train: pd.DataFrame) -> str:
    """One line about a trained pipeline: its three weights and its loss on the training orders.

    The weights are one number per input (distance, weight, promised days) after scaling: a
    positive weight means "more of this, more risk". The log loss is the number logistic
    regression makes as small as it can on the training orders: smaller = fits them better.
    """
    weights = ", ".join(f"{w:+.2f}" for w in model["model"].coef_[0])
    loss = log_loss(train[LABEL], late_probability(model, train))
    return f"weights (distance, weight, promised days) {weights}; training log loss {loss:.4f}"


def report(name: str, results: list[tuple[int, int, float]], again: tuple[int, int, float]) -> None:
    """Print the scores of one experiment and their summary (mean, std, min, max)."""
    caught = [r[0] for r in results]
    shares = [100 * r[2] for r in results]  # in percent
    print(f"caught per seed: {caught}")
    late = sorted({r[1] for r in results})
    print(f"late exam orders per seed: {late[0]:,} to {late[-1]:,}")
    for label, values, unit in [("caught", caught, ""), ("share caught", shares, "%")]:
        s = summarize(values)
        print(
            f"{label:>12}: mean {s['mean']:.2f}{unit}, std {s['std']:.2f}{unit},"
            f" min {s['min']:.2f}{unit}, max {s['max']:.2f}{unit}  ({int(s['n'])} seeds)"
        )
    same = again == results[0]
    print(f"seed 0 run a second time: {again[0]} caught, the same as the first time: {same}")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--seeds", type=int, default=30, help="how many seeds per experiment")
    args = parser.parse_args()
    seeds = range(args.seeds)  # the seeds 0, 1, 2, ...
    start_all = time.perf_counter()

    # 1. Same seed, same numbers.
    print("=== Part 1: same seed, same numbers ===")
    for seed in (7, 7, 8):
        toy = ToyGenerator(seed=seed, multiplier=5, increment=3, modulus=16)
        print(f"toy generator, seed {seed}: {[toy.next_int() for _ in range(8)]}")
    for seed in (56, 56, 57):
        print(f"np.random.default_rng({seed}).random(3): {np.random.default_rng(seed).random(3)}")
    # The same million numbers added in two orders: the result changes in its last digits,
    # because every addition of decimal numbers rounds. A graphics card that adds in parallel
    # does not always add in the same order, which is one reason why GPU runs can differ.
    numbers = np.random.default_rng(1).random(1_000_000, dtype=np.float32)  # 4-byte numbers
    shuffled = numbers[np.random.default_rng(2).permutation(len(numbers))]  # same, reordered
    exact = float(np.sum(numbers, dtype=np.float64))  # added with 8-byte numbers, for reference
    print(
        f"sum of the same 1,000,000 float32 numbers: in order {numbers.sum():.2f},"
        f" shuffled {shuffled.sum():.2f}, in float64 {exact:.4f}"
    )

    # 2. Why n - 1: many small samples of dice rolls.
    print("\n=== Part 2: why the sample variance divides by n - 1 ===")
    rolls = np.random.default_rng(12).integers(1, 7, size=(200_000, 3))  # 200,000 x 3 rolls
    print("true variance of one die: 35/12 = 2.9167")
    for ddof, words in [(0, "divide by n = 3    "), (1, "divide by n - 1 = 2")]:
        average = np.var(rolls, axis=1, ddof=ddof).mean()  # one variance per row, then average
        print(f"average of 200,000 sample variances, {words}: {average:.4f}")

    # Load the orders once: labels, the three inputs, and the split by time.
    orders = add_features(load_orders(), load_features())
    train, test = split_by_time(orders)
    print(f"\norders {len(orders):,}; split by time: train {len(train):,}, exam {len(test):,}")

    # 3. A model with no randomness, trained twice.
    print("\n=== Part 3: the first model, no randomness, trained twice ===")
    for run in (1, 2):
        model = build_pipeline().fit(train[FEATURES], train[LABEL])
        caught, late, share = score(model, test)
        print(f"run {run}: caught {caught} of {late} late exam orders ({share:.2%})")
    print(describe_model(model, train))

    experiments = [
        (
            "A: random split, seed of train_test_split",
            lambda s: run_random_split(orders, len(test), s),
        ),
        (
            f"B: split by time, {SAMPLE_SIZE:,} training orders picked with the seed",
            lambda s: run_sample(train, test, s),
        ),
        (
            "C: split by time, all training orders, SGD with the seed",
            lambda s: run_sgd(train, test, s),
        ),
        (
            "D: as C, with average=True (the average of the weights over all steps)",
            lambda s: run_sgd(train, test, s, average=True),
        ),
    ]
    for part, (name, run) in enumerate(experiments, start=4):
        print(f"\n=== Part {part}: experiment {name} ===")
        start = time.perf_counter()
        results = [run(seed) for seed in seeds]
        again = run(0)  # the first seed once more: it must give exactly the same score
        report(name, results, again)
        print(f"time: {time.perf_counter() - start:.1f} s")
        if name.startswith("C"):
            sgd_results = results  # kept for part 8

    # 8. Why did experiment C move so much? Look inside its worst and best seed.
    print("\n=== Part 8: experiment C, the seeds with the lowest and the highest score ===")
    caught = [r[0] for r in sgd_results]
    for seed in (int(np.argmin(caught)), int(np.argmax(caught))):
        model = sgd_pipeline(seed).fit(train[FEATURES], train[LABEL])
        epochs = model["model"].n_iter_  # how many passes over the training orders it made
        print(f"seed {seed}: caught {caught[seed]}, stopped after {epochs} epochs")
        print("  " + describe_model(model, train))

    print(f"\ntotal time: {time.perf_counter() - start_all:.1f} s")


if __name__ == "__main__":
    main()
