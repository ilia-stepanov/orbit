"""Walk downhill by hand, and print every number of the page 'Gradient descent by hand'.

Run it from the project folder (~/orbit). No graphics card and no database are needed, and
every part takes well under a second:

    uv run python labs/054-gradient-descent-by-hand/descent.py            # every part
    uv run python labs/054-gradient-descent-by-hand/descent.py bowl       # one part only

The parts (each can be run alone):
    bowl       The bowl f(x) = (x − 3)², whose lowest point is at x = 3, walked from x = 0
               with eleven learning rates from 0.001 to 1.1: how many steps each one needs,
               whether it zig-zags, and where it flies out of the bowl.
    sketch     The first steps of three of those walks drawn as text: one that creeps, one
               that zig-zags and one that diverges. Then the first steps as a table.
    stretched  A bowl that is ten times steeper in one direction, f(x, y) = x² + 10y², walked
               from (10, 1): one learning rate is too big for y while it is too small for x.
               Then the same bowl made round, for comparison.
    stopping   The two stopping rules side by side: "the gradient is small enough" and "the
               loss hardly changed in the last step", and how the second can stop too early.
    fee        Orbit: the one delivery fee that fits ten real orders best, found by walking
               downhill on the mean squared error, and checked against the average.
    check      The same walks with the gradient measured by nudging instead of a formula, and
               the lowest points found by SciPy's minimize() for comparison.

Words used below:
    loss           one number that says how bad a choice is; we look for the choice with the
                   lowest loss
    gradient       the slopes of the loss, one per input; it points uphill
    learning rate  η (the Greek letter "eta"): each step is −η × gradient
    converge       settle at the lowest point; diverge: fly away, with a loss that keeps growing
    zig-zag        a walk that jumps over the lowest point on every step, from one wall of the
                   bowl to the other
    tolerance      how small a number must be to count as zero for us: 1e-6 is 0.000001
"""

import argparse
import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]  # the project folder
sys.path.insert(0, str(ROOT / "src"))  # so that the imports below work without installing

# These imports must come after the line above.
from scratch.numbers.gradient_descent import (
    gradient_descent,
    numerical_gradient_of,
    sign_changes,
)

# The ten delivery fees (Olist's freight_value, in Brazilian reais) of the first ten items
# sold of the shop's best-selling product (527 items in all), in the order they were bought.
# They were read once from the shop's database with this query (read only):
#
#   SELECT i.freight_value
#   FROM order_items i JOIN orders o USING (order_id)
#   WHERE i.product_id = 'aca2eb7d00ea1a7b8ebd4e68314663af'
#   ORDER BY o.order_purchase_timestamp, i.order_id, i.order_item_id
#   LIMIT 10;
#
# They are written here so that this script needs no database.
FEES = np.array([13.08, 20.02, 20.02, 13.08, 13.08, 13.08, 13.08, 13.08, 24.98, 13.08])


# --- the functions we walk on --------------------------------------------------------------


def bowl(x):
    """f(x) = (x − 3)²: a bowl with its lowest point, 0, at x = 3."""
    return (x - 3) ** 2


def bowl_gradient(x):
    """The slope of the bowl, worked out by hand: 2 × (x − 3)."""
    return 2 * (x - 3)


def stretched(p):
    """f(x, y) = x² + 10y²: lowest point 0 at (0, 0), ten times steeper along y than along x."""
    return p[0] ** 2 + 10 * p[1] ** 2


def stretched_gradient(p):
    """The gradient of the stretched bowl: (2x, 20y)."""
    return np.array([2 * p[0], 20 * p[1]])


def round_bowl(p):
    """f(x, z) = x² + z²: the stretched bowl with y measured in a different unit, z = √10 × y."""
    return p[0] ** 2 + p[1] ** 2


def round_gradient(p):
    """The gradient of the round bowl: (2x, 2z)."""
    return np.array([2 * p[0], 2 * p[1]])


def fee_loss(c):
    """The mean squared error of one fee c for all ten orders: the average of (fee − c)²."""
    return np.mean((FEES - c) ** 2)


def fee_gradient(c):
    """The slope of the mean squared error with respect to c: −2 × the average of (fee − c)."""
    return -2 * np.mean(FEES - c)


# --- the parts -----------------------------------------------------------------------------


def part_bowl() -> None:
    """Walk the bowl (x − 3)² from x = 0 with eleven learning rates, and print the results."""
    print("== bowl: f(x) = (x − 3)², from x = 0, stop when |slope| <= 1e-6 or after 10,000 ==")
    print("    rate   steps  why it stopped   last x           reversals  shrink factor 1 − 2η")
    for rate in [0.001, 0.01, 0.1, 0.3, 0.5, 0.7, 0.9, 0.99, 1.0, 1.01, 1.1]:
        result = gradient_descent(bowl, bowl_gradient, start=0.0, learning_rate=rate)
        reversals = int(sign_changes(result.path))  # steps that went the other way
        print(
            f"{rate:8.3f} {result.steps:7,d}  {result.stopped_because:15s} "
            f"{float(result.point):<16.7f} {reversals:7,d}    {1 - 2 * rate:+.2f}"
        )


def draw_walk(points: list[float], low: float, high: float, width: int = 61) -> list[str]:
    """Draw each point of a walk as a '*' on a line of text from `low` to `high`.

    In:  the x of every point, the ends of the line, and its width in characters.
    Out: one line of text per point; ':' marks x = 3, the lowest point of the bowl.
    """
    lines = []
    bottom = round((3 - low) / (high - low) * (width - 1))  # where x = 3 falls on the line
    for number, x in enumerate(points):
        row = [" "] * width
        row[bottom] = ":"
        column = round((x - low) / (high - low) * (width - 1))
        if 0 <= column < width:
            row[column] = "*"
        lines.append(f"  step {number}  |{''.join(row)}|  x = {x:8.3f}")
    return lines


def part_sketch() -> None:
    """Draw the first steps of a creeping, a zig-zagging and a diverging walk on the bowl."""
    print("== sketch: the first 7 steps on (x − 3)², from x = 0; ':' is the bottom, x = 3 ==")
    print("  the line runs from x = −6 (left end) to x = 14 (right end)")
    for rate in [0.1, 0.7, 1.1]:
        result = gradient_descent(bowl, bowl_gradient, 0.0, rate, max_steps=7)
        print(f"learning rate {rate}:")
        for line in draw_walk([float(s.point) for s in result.path], low=-6.0, high=14.0):
            print(line)
    print("the first three steps of the walk with learning rate 0.1, as a table:")
    print("  step       x   loss (x − 3)²   slope 2(x − 3)   step = −0.1 × slope")
    result = gradient_descent(bowl, bowl_gradient, 0.0, 0.1, max_steps=3)
    for s in result.path:
        x, slope = float(s.point), float(s.gradient)
        print(f"  {s.number:4d} {x:7.3f} {s.loss:12.4f} {slope:14.3f} {-0.1 * slope:+16.3f}")


def part_stretched() -> None:
    """Walk the stretched bowl x² + 10y² with several rates, then the round bowl x² + z²."""
    print("== stretched: f(x, y) = x² + 10y², from (10, 1), stop at |gradient| <= 1e-6 ==")
    print("    rate   steps  why it stopped   last (x, y)                reversals x, y")
    for rate in [0.01, 0.03, 0.05, 0.07, 0.09, 0.0909, 0.095, 0.1, 0.105]:
        result = gradient_descent(stretched, stretched_gradient, [10.0, 1.0], rate)
        rx, ry = sign_changes(result.path)
        x, y = result.point
        print(
            f"{rate:8.4f} {result.steps:7,d}  {result.stopped_because:15s} "
            f"({x:10.2e}, {y:10.2e})   {rx:5,d} {ry:6,d}"
        )
    print("the first steps with rate 0.09: y jumps across 0 every step, x crawls towards 0")
    print("  step        x          y      loss")
    result = gradient_descent(stretched, stretched_gradient, [10.0, 1.0], 0.09, max_steps=6)
    for s in result.path:
        print(f"  {s.number:4d} {s.point[0]:9.4f} {s.point[1]:10.4f} {s.loss:9.3f}")
    start_z = math.sqrt(10)  # y = 1 in the new unit: z = √10 × 1
    print(f"== round: f(x, z) = x² + z² (z = √10 × y), from (10, {start_z:.4f}) ==")
    print("    rate   steps  why it stopped")
    for rate in [0.09, 0.3, 0.5, 0.9]:
        result = gradient_descent(round_bowl, round_gradient, [10.0, start_z], rate)
        print(f"{rate:8.2f} {result.steps:7,d}  {result.stopped_because}")


def part_stopping() -> None:
    """Compare the two stopping rules on the bowl (x − 3)², from x = 0."""
    print("== stopping: (x − 3)² from x = 0, two rules ==")
    print("    rate   rule                                   steps   last x       distance to 3")
    for rate in [0.001, 0.01, 0.1]:
        by_slope = gradient_descent(bowl, bowl_gradient, 0.0, rate)
        by_change = gradient_descent(
            bowl, bowl_gradient, 0.0, rate, gradient_tolerance=0.0, change_tolerance=1e-6
        )
        for name, result in [("|slope| <= 1e-6", by_slope), ("loss changed by <= 1e-6", by_change)]:
            x = float(result.point)
            print(f"{rate:8.3f}   {name:36s} {result.steps:7,d}   {x:<12.7f} {abs(x - 3):.2e}")


def part_fee() -> None:
    """Find the one delivery fee closest to ten real fees, by walking downhill."""
    print("== fee: the one fee c that fits ten real fees best ==")
    print("fees (reais):", ", ".join(f"{fee:.2f}" for fee in FEES))
    for rate in [0.1, 0.5, 0.9, 1.1]:
        result = gradient_descent(fee_loss, fee_gradient, start=0.0, learning_rate=rate)
        c = float(result.point)
        print(
            f"rate {rate}: {result.steps:3d} steps, {result.stopped_because:8s}  c = {c:.6f}, "
            f"loss = {result.loss:.4f}"
        )
    print("the first steps with rate 0.1:")
    print("  step        c   loss (mean squared error)   slope")
    result = gradient_descent(fee_loss, fee_gradient, 0.0, 0.1)
    for s in result.path[:4] + result.path[-1:]:
        print(f"  {s.number:4d} {float(s.point):8.4f} {s.loss:16.4f} {float(s.gradient):16.4f}")
    print(f"the average of the ten fees:  {FEES.mean():.6f}")
    print(f"the loss at the average:      {fee_loss(FEES.mean()):.4f} (the variance of the fees)")
    print(f"its square root, in reais:    {math.sqrt(fee_loss(FEES.mean())):.4f}")
    print(f"the loss of a fee of 13.08:   {fee_loss(13.08):.4f} (the most common fee)")


def part_check() -> None:
    """Compare walks with a formula and with nudging, and the lowest points with SciPy."""
    print("== check: the gradient by formula against the gradient by nudging ==")
    walks = [
        ("(x − 3)², rate 0.1", bowl, bowl_gradient, 0.0, 0.1),
        ("x² + 10y², rate 0.09", stretched, stretched_gradient, [10.0, 1.0], 0.09),
        ("fee, rate 0.1", fee_loss, fee_gradient, 0.0, 0.1),
    ]
    for name, loss, gradient, start, rate in walks:
        exact = gradient_descent(loss, gradient, start, rate)
        nudged = gradient_descent(loss, numerical_gradient_of(loss), start, rate)
        same_length = min(len(exact.path), len(nudged.path))
        gap = max(
            float(np.max(np.abs(exact.path[i].point - nudged.path[i].point)))
            for i in range(same_length)
        )
        print(
            f"{name:22s} formula {exact.steps:3d} steps, nudging {nudged.steps:3d} steps, "
            f"largest gap between the two paths {gap:.1e}"
        )
    try:
        from scipy.optimize import minimize  # SciPy: a well-known library of math tools
    except ImportError:
        print("SciPy is not installed: skipped the comparison with minimize()")
        return
    print("SciPy's minimize() (its default method, BFGS) on the same functions:")
    for name, loss, start, answer in [
        ("(x − 3)²", lambda v: bowl(v[0]), [0.0], "3"),
        ("x² + 10y²", stretched, [10.0, 1.0], "(0, 0)"),
        ("fee", lambda v: fee_loss(v[0]), [0.0], f"{FEES.mean():.3f}, the average"),
    ]:
        found = minimize(loss, np.array(start))
        point = ", ".join(f"{v:.6f}" for v in found.x)
        print(f"  {name:10s} lowest point ({point}), exact {answer}, {found.nit} rounds")


PARTS = {
    "bowl": part_bowl,
    "sketch": part_sketch,
    "stretched": part_stretched,
    "stopping": part_stopping,
    "fee": part_fee,
    "check": part_check,
}


def main() -> None:
    """Run the part named on the command line, or every part."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("part", nargs="?", choices=list(PARTS), help="run only this part")
    args = parser.parse_args()
    for name, run in PARTS.items():
        if args.part in (None, name):
            run()
            print()


if __name__ == "__main__":
    main()
