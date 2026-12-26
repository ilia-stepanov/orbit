"""Gradient descent on bumpy ground: many dips, a saddle, and noise that helps. Prints every
number of the second half of the page 'Batches, noise and bumpy ground'.

Run it from the project folder (~/orbit). No graphics card and no database are needed:

    uv run python labs/055-batches-noise-and-bumpy-ground/bumpy.py            # every part, ~15 s
    uv run python labs/055-batches-noise-and-bumpy-ground/bumpy.py starts     # one part only

The parts (each can be run alone):
    convex   The string test of convexity, on 100,000 random pairs of points, for the loss of
             the line (a bowl) and for the three bumpy functions below.
    starts   The wavy function x²/10 + sin(3x), which has several dips, walked downhill from
             101 starting points between −5 and 5: where does each walk end?
    saddle   The saddle x² − y² (with y⁴/2 added, so that the ground rises again far away),
             walked from a grid of 441 starting points, and from points closer and closer to
             the ridge: how long the walk lingers, and when the stopping rule is fooled.
    escape   A shallow dip next to a deep valley. The full gradient stops in the shallow dip
             every time; the noisy gradient of small batches climbs out of it. Counted over
             100 runs for six batch sizes.

Words used below:
    convex          bowl-shaped everywhere: a straight string stretched between any two points
                    of the curve never passes below the curve
    local minimum   the bottom of a dip: every small step from there goes up, but somewhere
                    else the ground is lower; the global minimum is the lowest point of all
    saddle point    a flat point that is a bottom in one direction and a top in another, like
                    the middle of a horse's saddle, or a pass between two mountains
    gradient        the slopes of the function, one per input; it points uphill
    learning rate   η: each step is −η × gradient
    batch           the examples one step looks at; its size is the batch size
    tilt            in the part "escape", how much one example pushes the ground's slope to the
                    left or to the right; the tilts of all examples add up to zero
    seed            the starting number of a random number generator: the same seed gives the
                    same numbers on every run
"""

import argparse
import math
import statistics
import sys
import time
from collections import Counter
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent  # this lab's folder
ROOT = HERE.parents[1]  # the project folder
sys.path.insert(0, str(ROOT / "src"))  # so that the scratch imports work without installing
sys.path.insert(0, str(HERE))  # so that `import minibatch` finds the file next to this one

# These imports must come after the lines above.
from minibatch import line_loss, make_points  # the line of batches.py, for the convex test

from scratch.numbers.gradient_descent import (  # 'Gradient descent by hand'
    gradient_descent,
    numerical_gradient_of,
)
from scratch.numbers.randomness import spawn_generators  # 'Randomness you can repeat'

SEED = 5500  # the seed of every random choice in this file


# ---------------------------------------------------------------------------------------------
# The functions. Each takes a NumPy array (one number, or two) and returns one number.
# ---------------------------------------------------------------------------------------------


def wavy(p: np.ndarray) -> float:
    """f(x) = x²/10 + sin(3x): a wide bowl with a wave on it, so it has several dips.

    In: an array holding x. Out: the height. Example: f(0) = 0 + sin(0) = 0.
    sin(3x) is a wave between −1 and 1 that repeats every 2.09 units of x (2π ÷ 3).
    """
    x = float(np.asarray(p).ravel()[0])
    return x * x / 10 + math.sin(3 * x)


def saddle(p: np.ndarray) -> float:
    """f(x, y) = x² − y² + y⁴/2: a saddle at (0, 0) and two valleys at (0, 1) and (0, −1).

    In: an array (x, y). Out: the height.
    Near (0, 0) the y⁴/2 is tiny and the ground is the classic saddle x² − y²: up along x,
    down along y. Far away y⁴/2 wins and the ground rises again, so a walk cannot fall for
    ever. Example: f(0, 1) = 0 − 1 + 0.5 = −0.5, the bottom of both valleys.
    """
    x, y = float(p[0]), float(p[1])
    return x * x - y * y + y**4 / 2


def saddle_gradient(p: np.ndarray) -> np.ndarray:
    """The gradient of saddle(): (2x, −2y + 2y³), worked out by hand.

    Example: at (1, 0.5) it is (2, −1 + 0.25) = (2, −0.75).
    """
    x, y = float(p[0]), float(p[1])
    return np.array([2 * x, -2 * y + 2 * y**3])


def double_dip(t: float) -> float:
    """f(t) = t⁴ − 3t² + 2t: a shallow dip at t = 1 and a deep valley at t = −1.366.

    In: a number t. Out: the height. f(1) = 1 − 3 + 2 = 0 (the shallow dip),
    f(0.366) = 0.348 (the hump between them), f(−1.366) = −4.848 (the deep valley).
    """
    return t**4 - 3 * t**2 + 2 * t


def double_dip_slope(t: float) -> float:
    """The slope of double_dip(): 4t³ − 6t + 2. It is 0 at t = 1, 0.366 and −1.366."""
    return 4 * t**3 - 6 * t + 2


HUMP = (math.sqrt(3) - 1) / 2  # 0.366: the top of the hump between the two dips
SHALLOW, DEEP = 1.0, -(math.sqrt(3) + 1) / 2  # the bottoms: 1 and −1.366


# ---------------------------------------------------------------------------------------------
# The parts.
# ---------------------------------------------------------------------------------------------


def string_test(f, low: float, high: float, dims: int, pairs: int, rng) -> float:
    """The share of random pairs of points where the string passes BELOW the curve.

    In:  a function of an array, the box [low, high] in every direction, how many inputs the
         function takes, how many pairs to try, and a NumPy generator.
    Out: the share of pairs (a, b) where f(middle) > (f(a) + f(b)) ÷ 2, that is, where the
         middle of the string is below the curve. A convex function gives 0.
    The middle of the string between (a, f(a)) and (b, f(b)) is at the point (a + b) ÷ 2,
    at the height (f(a) + f(b)) ÷ 2. A tiny allowance (1e-9) keeps rounding from counting.
    """
    a = rng.uniform(low, high, size=(pairs, dims))
    b = rng.uniform(low, high, size=(pairs, dims))
    below = 0
    for pa, pb in zip(a, b):
        if f((pa + pb) / 2) > (f(pa) + f(pb)) / 2 + 1e-9:
            below += 1
    return below / pairs


def part_convex() -> None:
    """The string test on the loss of the line and on the three bumpy functions."""
    print("=== convex: the string test on 100,000 random pairs ===")
    print("x² between 0 and 2: middle of the string at height (0 + 4) / 2 = 2, curve at 1: above")
    left, right = -0.512, 1.537  # two dips of the wavy function (found in the part "starts")
    middle = (left + right) / 2
    print(
        f"wavy between {left} and {right}: string middle at "
        f"{(wavy(np.array([left])) + wavy(np.array([right]))) / 2:.3f}, "
        f"curve at x = {middle:.4f} is {wavy(np.array([middle])):.3f}: the string is below"
    )
    x, y = make_points(spawn_generators(55, 1)[0])  # the 1,000 points of batches.py

    def line(p: np.ndarray) -> float:
        return line_loss(p[0], p[1], x, y)  # the loss of the line w = p[0], b = p[1]

    rng = spawn_generators(SEED, 1)[0]
    tests = [
        ("loss of the line, (w, b) in [-10, 10]²", line, -10, 10, 2),
        ("wavy x²/10 + sin(3x), x in [-5, 5]", wavy, -5, 5, 1),
        ("saddle x² − y² + y⁴/2, in [-2, 2]²", saddle, -2, 2, 2),
        ("double dip t⁴ − 3t² + 2t, t in [-2, 2]", lambda p: double_dip(float(p[0])), -2, 2, 1),
    ]
    for name, f, low, high, dims in tests:
        share = string_test(f, low, high, dims, 100_000, rng)
        print(f"  {name:<42} string below the curve in {share:7.2%} of the pairs")
    print()


def sketch(f, low: float, high: float, width: int = 61, height: int = 11) -> list[str]:
    """Draw a function of one number as text: one column per x, a `*` at its height.

    In: the function, the range of x, and the size of the picture in characters.
    Out: the lines of the picture, top line first.
    """
    xs = np.linspace(low, high, width)
    ys = np.array([f(np.array([v])) for v in xs])
    rows = np.round((ys - ys.min()) / (ys.max() - ys.min()) * (height - 1)).astype(int)
    lines = []
    for level in range(height - 1, -1, -1):  # from the top line down
        lines.append("".join("*" if r == level else " " for r in rows))
    return lines


def part_starts() -> None:
    """The wavy function walked downhill from 101 starting points."""
    print("=== starts: x²/10 + sin(3x) from 101 starting points ===")
    print("the function from x = −6 (left) to x = 6 (right):")
    for line in sketch(wavy, -6, 6):
        print("  |" + line + "|")
    # The gradient is measured by nudging: numerical_gradient_of() of 'Gradient descent by
    # hand' turns the function into its gradient, so no formula is needed. η = 0.05 is safe:
    # the steepest bend of this function allows up to about 0.2.
    gradient = numerical_gradient_of(wavy)
    ends = Counter()
    for start in np.linspace(-5, 5, 101):  # −5, −4.9, ..., 5
        walk = gradient_descent(wavy, gradient, np.array([start]), learning_rate=0.05)
        assert walk.converged, walk.stopped_because  # every walk reached flat ground
        ends[round(float(walk.point[0]), 3)] += 1
    lowest = min(ends, key=lambda v: wavy(np.array([v])))
    print(f"{'dip at x':>9} {'height':>8} {'walks that end there':>21}")
    for where in sorted(ends):
        mark = "  <- the lowest point" if where == lowest else ""
        print(f"{where:>9.3f} {wavy(np.array([where])):>8.3f} {ends[where]:>21}{mark}")
    print(f"{sum(ends.values())} walks; {len(ends)} different end points")
    print()


def part_saddle() -> None:
    """The saddle: where walks from a grid end, and how long they linger near the ridge."""
    print("=== saddle: x² − y² + y⁴/2 ===")
    for p in ((0.5, 0.0), (-0.5, 0.0), (0.0, 0.5), (0.0, -0.5)):
        print(f"  f{p} = {saddle(np.array(p)):+.4f}", end="")
    print(f"\n  gradient at (0, 0): {saddle_gradient(np.array([0.0, 0.0]))}")

    ends = Counter()
    grid = np.linspace(-2, 2, 21)  # −2, −1.8, ..., 2 in both directions: 441 starts
    for sx in grid:
        for sy in grid:
            walk = gradient_descent(saddle, saddle_gradient, np.array([sx, sy]), 0.1)
            end = tuple(round(float(v), 3) + 0.0 for v in walk.point)  # + 0.0 turns −0 into 0
            ends[(end, walk.stopped_because)] += 1
    print("441 starts on a grid from −2 to 2, η = 0.1, stop when the gradient is at most 1e-6:")
    for (end, why), count in sorted(ends.items()):
        print(f"  end at {end}: {count} walks (stopped because: {why})")

    print("from (1, y) with y closer and closer to the ridge y = 0, η = 0.1:")
    print(f"{'start y':>9} {'steps':>6} {'stopped':>9} {'end point':>20} {'steps near saddle':>18}")
    for start_y in (0.1, 1e-3, 1e-6, 1e-9, 1e-12, 0.0):
        walk = gradient_descent(saddle, saddle_gradient, np.array([1.0, start_y]), 0.1)
        # "near the saddle": within 0.1 of (0, 0)
        near = sum(1 for step in walk.path if np.hypot(*step.point) < 0.1)
        end = f"({walk.point[0]:.3f}, {walk.point[1]:.3f})"
        print(f"{start_y:>9.0e} {walk.steps:>6} {walk.stopped_because:>9} {end:>20} {near:>18}")
    print()


def noisy_descent(tilts: np.ndarray, batch_size: int, rng, steps: int = 2000, lr: float = 0.03):
    """Walk double_dip from t = 2 with the gradient of one batch of examples per step.

    In:  the tilts of all the examples (their mean is 0), the batch size, a NumPy generator
         for the shuffles, the number of steps and the learning rate.
    Out: (the last t, the step at which t first crossed the hump, or None).
    Example i's own slope at t is double_dip_slope(t) + tilts[i]: the ground of that example
    is tilted a little. The slope of a batch is the average over its examples:
    double_dip_slope(t) + the average tilt of the batch. Averaged over all the examples the
    tilts cancel, so the full batch walks the plain double_dip, without noise.
    """
    n = len(tilts)
    t, step, crossed = 2.0, 0, None
    while step < steps:
        # A new random order every epoch, as in minibatch.py; the full batch needs none.
        order = rng.permutation(n) if batch_size < n else np.arange(n)
        shuffled = tilts[order]
        for first in range(0, n, batch_size):
            tilt = float(np.mean(shuffled[first : first + batch_size]))
            t -= lr * (double_dip_slope(t) + tilt)  # the step of 'Gradient descent by hand'
            step += 1
            if crossed is None and t < HUMP:
                crossed = step
            if step == steps:
                break
    return t, crossed


def part_escape() -> None:
    """A shallow dip next to a deep valley: does the noise of small batches get out?"""
    print("=== escape: t⁴ − 3t² + 2t, start at t = 2, η = 0.03, 2,000 steps, 100 runs each ===")
    print(
        f"shallow dip t = {SHALLOW:.3f} (height {double_dip(SHALLOW):.3f}), hump t = {HUMP:.3f} "
        f"(height {double_dip(HUMP):.3f}), deep valley t = {DEEP:.3f} "
        f"(height {double_dip(DEEP):.3f})"
    )
    data_rng, *_ = spawn_generators(SEED + 1, 1)
    tilts = data_rng.normal(0.0, 6.0, size=1000)  # 1,000 examples, tilts with a spread of 6
    tilts -= tilts.mean()  # make them cancel exactly: the full batch has no noise at all
    print(f"1,000 tilts: mean {tilts.mean():+.1e}, spread (standard deviation) {tilts.std():.3f}")
    print("crossed = runs that went over the hump at least once; step out = the step of the first")
    print(
        "crossing (median of the runs that crossed); end t = where the runs stood after 2,000 steps"
    )
    print(
        f"{'batch':>6} {'spread of batch tilt':>21} {'crossed':>8} {'ended in deep valley':>21} "
        f"{'step out':>9} {'end t (median)':>15}"
    )
    for size in (1, 2, 5, 10, 50, 1000):
        results = [noisy_descent(tilts, size, rng) for rng in spawn_generators(SEED + size, 100)]
        deep = sum(1 for t, _ in results if t < HUMP)
        out_steps = [c for _, c in results if c is not None]
        median_out = f"{statistics.median(out_steps):.0f}" if out_steps else "-"
        # the noise of one step: the spread of the batch's average tilt, measured on 10,000
        # random batches of this size (drawn without putting examples back, as an epoch does)
        rng = spawn_generators(SEED + 99, 1)[0]
        batch_tilts = [tilts[rng.choice(1000, size, replace=False)].mean() for _ in range(10_000)]
        print(
            f"{size:>6} {np.std(batch_tilts):>21.3f} {len(out_steps):>8} {deep:>17}/100 "
            f"{median_out:>9} "
            f"{statistics.median(t for t, _ in results):>15.3f}"
        )
    print()


PARTS = {"convex": part_convex, "starts": part_starts, "saddle": part_saddle, "escape": part_escape}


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
