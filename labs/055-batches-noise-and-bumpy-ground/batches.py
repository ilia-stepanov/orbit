"""Fit a line to 1,000 points in three ways (all points per step, one point, a handful), and
print every number of the first half of the page 'Batches, noise and bumpy ground'.

Run it from the project folder (~/orbit). No graphics card and no database are needed:

    uv run python labs/055-batches-noise-and-bumpy-ground/batches.py            # every part, ~30 s
    uv run python labs/055-batches-noise-and-bumpy-ground/batches.py compare    # one part only

The parts (each can be run alone):
    check    The data (1,000 points around y = 3x + 2, made with a seed), the best line that
             exists for them, and two checks of our tools: the fast loss agrees with the plain
             one, and our loop with a full batch walks exactly like gradient_descent() of
             'Gradient descent by hand'.
    compare  The three ways at the same learning rate, 0.1, over 20 epochs and 10 seeds: the
             loss after 10, 100, 1,000 and 10,000 examples looked at, how much each way still
             wobbles at the end, and the clock.
    big      The same question with 1,000,000 points, where one full-batch step costs a lot.
    shuffle  The points sorted (by x, then by y) and fed in that order, shuffled once, or
             shuffled before every epoch.
    noise    Stochastic gradient descent near the bottom: how far it wobbles with five
             learning rates, with batches of 1 and of 10.

Words used below:
    example         one point (x, y) when the loop looks at it
    batch           the examples one step looks at; batch size 1 is stochastic gradient descent
                    (SGD), 1,000 (all the points) is full-batch gradient descent, in between is
                    mini-batch gradient descent
    epoch           one pass through all the points
    learning rate   η: each step is −η × the gradient of the batch
    best loss       the lowest loss any line can reach on these points (0.9737): the scatter
                    that no line removes
    extra loss      the loss of a line minus the best loss; 0 means "the best line there is".
                    The page counts a line as good when its extra loss is at most 0.01
    seed            the starting number of a random number generator; the same seed gives the
                    same points and the same shuffles on every run
    median          the middle value after sorting: one slow run does not move it
    µs              a microsecond, a millionth of a second; ms, a millisecond, a thousandth
"""

import argparse
import statistics
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent  # this lab's folder, where minibatch.py is
ROOT = HERE.parents[1]  # the project folder
sys.path.insert(0, str(ROOT / "src"))  # so that the scratch imports work without installing
sys.path.insert(0, str(HERE))  # so that `import minibatch` finds the file next to this one

# These imports must come after the lines above.
from minibatch import (  # the loop and the loss, shared with bumpy.py
    AS_GIVEN,
    EACH_EPOCH,
    ONCE,
    Run,
    line_gradient,
    line_loss,
    losses_along,
    make_points,
    minibatch_descent,
)

from scratch.complexity.measure import time_call  # 'How fast is your code?'
from scratch.numbers.gradient_descent import gradient_descent  # 'Gradient descent by hand'
from scratch.numbers.randomness import spawn_generators  # 'Randomness you can repeat'

DATA_SEED = 55  # makes the 1,000 points; the same seed, the same points on every run
TRAIN_SEED = 550  # makes the shuffles: one independent generator per training run
RUNS = 10  # training runs per setting, each with its own shuffles; we report medians
GOOD = 0.01  # a line is "good" when its extra loss is at most this
BATCH_SIZES = (1, 10, 50, 100, 1000)  # all divide 1,000, so every batch is full


def the_points(n: int = 1000, sort_by: str | None = None) -> tuple[np.ndarray, np.ndarray]:
    """The data of the page: n points around y = 3x + 2, made from DATA_SEED.

    In:  how many points, and None, "x" or "y" to sort them by that column.
    Out: the arrays x and y.
    """
    (data_rng,) = spawn_generators(DATA_SEED, 1)  # one generator, only for the data
    x, y = make_points(data_rng, n=n)
    if sort_by is not None:
        order = np.argsort(x if sort_by == "x" else y, kind="stable")
        x, y = x[order], y[order]
    return x, y


def best_line(x: np.ndarray, y: np.ndarray) -> tuple[float, float, float]:
    """The best line for the points, and its loss: the bottom of the bowl, known exactly.

    In: the points. Out: (slope, intercept, loss).
    NumPy's polyfit(x, y, 1) fits a polynomial of degree 1, a line, with the least squared
    misses; how it does that without walking is 'Linear regression in one formula'. Here it
    is only the answer key that our walks are scored against.
    """
    slope, intercept = np.polyfit(x, y, 1)
    return float(slope), float(intercept), line_loss(slope, intercept, x, y)


def extra_loss(run: Run, x: np.ndarray, y: np.ndarray, best: float) -> np.ndarray:
    """The extra loss after every step of a run: its loss on all the points minus the best loss.

    In: a Run, the points, and the best loss. Out: one number >= 0 per row of run.params.
    The best line's own loss can come out a hair (about 1e-15) below `best` by rounding; such
    tiny negative values are set to 0, so that no table prints "-0.0000".
    """
    return np.maximum(losses_along(run, x, y) - best, 0.0)


def first_good(run: Run, extra: np.ndarray) -> tuple[float, float]:
    """When a run first reached a good line: (examples looked at, seconds), or (inf, inf).

    In:  a Run and its extra loss after every step.
    Out: the examples seen and the seconds on the clock at the first step whose extra loss
         was at most GOOD. Noisy runs can wobble out again afterwards: wobble() measures that.
    """
    hits = np.nonzero(extra <= GOOD)[0]
    if len(hits) == 0:
        return float("inf"), float("inf")
    return float(run.seen[hits[0]]), float(run.seconds[hits[0]])


def wobble(extra: np.ndarray, steps_per_epoch: int) -> float:
    """How much a run still wobbles at the end: the average extra loss over its last epoch."""
    return float(np.mean(extra[-steps_per_epoch:]))


def after(run: Run, extra: np.ndarray, examples: int) -> float:
    """The extra loss after a given number of examples looked at (the last step within it)."""
    last = np.searchsorted(run.seen, examples, side="right") - 1  # last row with seen <= examples
    return float(extra[last])


def show(value: float, digits: int = 4) -> str:
    """A number for the tables: 'never' for infinity, otherwise rounded."""
    return "never" if value == float("inf") else f"{value:,.{digits}f}"


def part_check() -> None:
    """The data, the best line, and two checks of our tools."""
    print("=== check: the data, the best line, our tools ===")
    x, y = the_points()
    slope, intercept, loss = best_line(x, y)
    print(f"{len(x):,} points made with seed {DATA_SEED} around the line y = 3x + 2, scatter 1")
    print(f"x from {x.min():.2f} to {x.max():.2f}, average {x.mean():.3f}")
    print(f"best line (np.polyfit): slope {slope:.4f}, intercept {intercept:.4f}, loss {loss:.4f}")
    print(f"the true line y = 3x + 2 has loss {line_loss(3.0, 2.0, x, y):.4f} on these points")
    print(f"the start, the flat line y = 0 (w = 0, b = 0), has loss {line_loss(0, 0, x, y):.4f}")
    gw, gb = line_gradient(0.0, 0.0, x, y)
    print(f"gradient at the start: along w {gw:.4f}, along b {gb:.4f}")
    # One step of SGD by hand: the first point of a shuffle made with seed 0, and the step
    # that the loop takes on that one point alone.
    picked = int(np.random.default_rng(0).permutation(len(x))[0])  # the same first shuffle
    print(f"first point of the shuffle: x = {x[picked]:.4f}, y = {y[picked]:.4f}")
    first = minibatch_descent(x, y, 1, 0.1, 1, np.random.default_rng(0))
    print(
        f"first SGD step from (0, 0) with η = 0.1 went to w = {first.params[1, 0]:.4f}, "
        f"b = {first.params[1, 1]:.4f}"
    )

    # Check 1: the fast loss of losses_along() against the plain mean of squared misses.
    probe = Run(np.array([[0.0, 0.0], [1.0, 2.0], [3.05, 1.93]]), np.zeros(3), np.zeros(3))
    plain = np.array([line_loss(w, b, x, y) for w, b in probe.params])
    gap = np.max(np.abs(losses_along(probe, x, y) - plain))
    print(f"fast loss against plain loss on three lines: largest gap {gap:.1e}")

    # Check 2: our loop with one batch of all 1,000 points is plain gradient descent, so it
    # must walk exactly like gradient_descent() of 'Gradient descent by hand' with the same
    # gradient. gradient_tolerance=0 switches the "flat enough" rule off: both take 20 steps.
    ours = minibatch_descent(x, y, 1000, 0.1, 20, np.random.default_rng(0))
    theirs = gradient_descent(
        loss=lambda p: line_loss(p[0], p[1], x, y),
        gradient=lambda p: np.array(line_gradient(p[0], p[1], x, y)),
        start=np.array([0.0, 0.0]),
        learning_rate=0.1,
        max_steps=20,
        gradient_tolerance=0.0,
    )
    path = np.array([step.point for step in theirs.path])
    print(
        f"full batch (20 steps) against gradient_descent(): largest gap "
        f"{np.max(np.abs(path - ours.params)):.1e}, both end at w = {ours.params[-1, 0]:.4f}, "
        f"b = {ours.params[-1, 1]:.4f}"
    )
    print()


def part_compare() -> None:
    """The three ways at the same learning rate, by examples looked at and by the clock."""
    print("=== compare: batch size 1, 10, 50, 100, 1,000 at learning rate 0.1, 20 epochs ===")
    x, y = the_points()
    best = best_line(x, y)[2]
    lr, epochs = 0.1, 20
    print(f"{RUNS} runs per batch size, each with its own shuffles; medians of the runs")
    print(
        "extra loss = loss − best loss; it starts at "
        f"{line_loss(0, 0, x, y) - best:.4f} (the flat line y = 0)"
    )
    print()
    header = (
        f"{'batch':>6} {'steps/epoch':>11} {'after 10':>9} {'after 100':>9} "
        f"{'after 1k':>9} {'after 10k':>9} {'wobble':>8} {'first good':>10}"
    )
    print("extra loss after so many examples looked at; wobble = average over the last epoch;")
    print("first good = examples looked at when the extra loss first reached 0.01 or less")
    print(header)
    clock_rows = []
    for size in BATCH_SIZES:
        steps_per_epoch = 1000 // size
        rows, times, good_times = [], [], []
        for rng in spawn_generators(TRAIN_SEED + size, RUNS):
            run = minibatch_descent(x, y, size, lr, epochs, rng)
            extra = extra_loss(run, x, y, best)
            seen_good, seconds_good = first_good(run, extra)
            rows.append(
                [after(run, extra, n) for n in (10, 100, 1_000, 10_000)]
                + [wobble(extra, steps_per_epoch), seen_good]
            )
            times.append(run.seconds[-1])
            good_times.append(seconds_good)
        med = [statistics.median(column) for column in zip(*rows)]
        print(
            f"{size:>6} {steps_per_epoch:>11} {med[0]:>9.4f} {med[1]:>9.4f} {med[2]:>9.4f} "
            f"{med[3]:>9.4f} {med[4]:>8.4f} {show(med[5], 0):>10}"
        )
        total = statistics.median(times)
        clock_rows.append(
            (size, total, total / (epochs * steps_per_epoch), statistics.median(good_times))
        )
    print()
    print("the clock (median of the runs): 20 epochs = 20,000 examples for every batch size")
    print(
        f"{'batch':>6} {'20 epochs':>10} {'per step':>10} {'per example':>12} {'to first good':>14}"
    )
    for size, total, per_step, to_good in clock_rows:
        print(
            f"{size:>6} {total * 1000:>8.2f}ms {per_step * 1e6:>8.2f}µs "
            f"{total / 20_000 * 1e6:>10.3f}µs {show(to_good * 1000, 3):>12}ms"
        )
    print()
    # The full batch at a larger learning rate: the bowl of this loss is almost round, with a
    # curvature near 2 in both directions, so η = 0.5 is the "one step to the bottom" rate of
    # 'Gradient descent by hand'.
    for lr_big in (0.3, 0.5):
        extra = extra_loss(minibatch_descent(x, y, 1000, lr_big, 20, None), x, y, best)
        steps_good = int(np.nonzero(extra <= GOOD)[0][0])
        print(
            f"full batch at η = {lr_big}: first good after {steps_good} steps "
            f"({steps_good * 1000:,} examples), extra loss after 20 steps {extra[-1]:.6f}"
        )
    print()


def part_big() -> None:
    """The same line with 1,000,000 points: where a full-batch step becomes expensive."""
    print("=== big: 1,000,000 points ===")
    n = 1_000_000
    x, y = the_points(n)
    slope, intercept, best = best_line(x, y)
    print(f"best line: slope {slope:.4f}, intercept {intercept:.4f}, loss {best:.4f}")
    # Mini-batches get one epoch, the full batch 20 steps (20 epochs): enough for each to
    # reach a good line. Three runs each, medians.
    settings = [(100, 0.1, 1), (1000, 0.1, 1), (n, 0.1, 20), (n, 0.5, 20)]
    print(
        f"{'batch':>9} {'η':>4} {'steps':>6} {'first good: examples':>21} {'its time':>10} "
        f"{'extra at end':>13} {'whole run':>10}"
    )
    for size, lr, epochs in settings:
        rows = []
        for rng in spawn_generators(TRAIN_SEED + 7, 3):
            run = minibatch_descent(x, y, size, lr, epochs, rng)
            extra = extra_loss(run, x, y, best)
            seen_good, seconds_good = first_good(run, extra)
            rows.append((seen_good, seconds_good, extra[-1], run.seconds[-1]))
        med = [statistics.median(column) for column in zip(*rows)]
        print(
            f"{size:>9,} {lr:>4} {len(run.params) - 1:>6,} {show(med[0], 0):>21} "
            f"{show(med[1] * 1000, 2):>8}ms {med[2]:>13.5f} {med[3] * 1000:>8.1f}ms"
        )
    print()

    # Where the time goes: each piece timed alone with time_call() of 'How fast is your
    # code?' (one untimed warm-up call, then 7 timings; we print the median).
    rng = np.random.default_rng(0)
    order = rng.permutation(n)
    # Each piece with how many calls go into one timing: one call for the slow pieces, 1,000
    # for the fast ones, because a clock cannot time a few microseconds well alone.
    pieces = [
        ("shuffle: a random order of 1,000,000 positions", lambda: rng.permutation(n), 1),
        ("copy the 1,000,000 points into that order", lambda: (x[order], y[order]), 1),
        ("one full-batch gradient, 1,000,000 points", lambda: line_gradient(3, 2, x, y), 1),
        ("one batch gradient, 1,000 points", lambda: line_gradient(3, 2, x[:1000], y[:1000]), 1000),
        ("one batch gradient, 100 points", lambda: line_gradient(3, 2, x[:100], y[:100]), 1000),
    ]
    print("where the time goes (median of 7 timings):")
    for name, piece, number in pieces:
        timing = time_call(piece, repeats=7, number=number)
        print(f"  {name:<50} {timing.median * 1000:>9.3f} ms")
    print()


def part_shuffle() -> None:
    """Sorted points, fed as given, shuffled once, or shuffled before every epoch."""
    print("=== shuffle: sorted points, batch size 10, learning rate 0.1, 20 epochs ===")
    x_plain, y_plain = the_points()
    best = best_line(x_plain, y_plain)[2]
    print(f"{RUNS} runs each (the 'as given' runs are all identical: nothing random is left)")
    print(
        f"{'sorted by':>9} {'order':>19} {'wobble':>8} {'worst in last epoch':>20} "
        f"{'extra at end':>13} {'slope':>7} {'intercept':>9}"
    )
    for sort_by in ("x", "y"):
        x, y = the_points(sort_by=sort_by)
        for order in (AS_GIVEN, ONCE, EACH_EPOCH):
            rows = []
            for rng in spawn_generators(TRAIN_SEED + 3, RUNS):
                run = minibatch_descent(x, y, 10, 0.1, 20, rng, order=order)
                extra = extra_loss(run, x, y, best)
                rows.append(
                    (
                        wobble(extra, 100),
                        float(np.max(extra[-100:])),
                        extra[-1],
                        run.params[-1, 0],
                        run.params[-1, 1],
                    )
                )
            med = [statistics.median(column) for column in zip(*rows)]
            print(
                f"{sort_by:>9} {order:>19} {med[0]:>8.4f} {med[1]:>20.4f} {med[2]:>13.4f} "
                f"{med[3]:>7.3f} {med[4]:>9.3f}"
            )
    print()


def part_noise() -> None:
    """How far SGD wobbles near the bottom, for five learning rates and two batch sizes."""
    print("=== noise: near the bottom, 20 epochs ===")
    x, y = the_points()
    slope, _, best = best_line(x, y)
    print(f"{RUNS} runs each; best slope {slope:.4f}")
    print(f"{'batch':>6} {'η':>6} {'wobble':>9} {'spread of slope':>16} {'first good':>11}")
    for size in (1, 10):
        for lr in (0.1, 0.03, 0.01, 0.003, 0.001):
            rows = []
            for rng in spawn_generators(TRAIN_SEED + 11, RUNS):
                run = minibatch_descent(x, y, size, lr, 20, rng)
                extra = extra_loss(run, x, y, best)
                last_epoch = run.params[-(1000 // size) :, 0]  # the slopes of the last epoch
                # the spread: the standard deviation of those slopes (np.std, divide by n)
                rows.append(
                    (
                        wobble(extra, 1000 // size),
                        float(np.std(last_epoch)),
                        first_good(run, extra)[0],
                    )
                )
            med = [statistics.median(column) for column in zip(*rows)]
            print(f"{size:>6} {lr:>6} {med[0]:>9.5f} {med[1]:>16.4f} {show(med[2], 0):>11}")
    print()


PARTS = {
    "check": part_check,
    "compare": part_compare,
    "big": part_big,
    "shuffle": part_shuffle,
    "noise": part_noise,
}


def main() -> None:
    """Read which part to run from the command line, run it, and print the total time."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("part", nargs="?", choices=[*PARTS, "all"], default="all")
    args = parser.parse_args()
    began = time.perf_counter()
    for name, part in PARTS.items():
        if args.part in (name, "all"):
            part()
    print(f"total time {time.perf_counter() - began:.1f} s")


if __name__ == "__main__":
    main()
