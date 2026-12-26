"""Measure slopes by nudging, and print every number of the page 'Slopes: the derivative'.

Run it from the project folder (~/orbit). No graphics card is needed:

    uv run python labs/053-slopes-the-derivative/slopes.py            # every part
    uv run python labs/053-slopes-the-derivative/slopes.py errors     # one part only

The parts (each can be run alone):
    errors    The slope of x³ at x = 2 (exactly 12), measured with the forward and the central
              difference for steps h from 0.1 down to 0.000000000000001, in float64 and in
              float32: the error first shrinks with h, then grows again because of rounding.
    gradient  The gradient of f(x, y) = x² + 3xy at (1, 2), measured by nudging, and the slope
              of f in eight directions around the point: the steepest one is the gradient's.
    chain     The chain x → x² → 3u + 1 → √v at x = 2: the product of the three slopes against
              the slope of the whole chain measured by nudging.
    autograd  The same gradients from PyTorch's autograd (on the processor), and the time of a
              gradient of n numbers by nudging against autograd, for n from 10 to 10,000.
    fee       A real slope from the shop: how much the delivery fee grows per extra 100 km,
              from every order item whose seller and customer have a known map position.
              Needs the database (read only); skipped with a message when it is not running.

Words used below:
    slope          how much the output changes per unit of change of the input
    derivative     the slope at one point, measured with a tiny nudge h
    forward / central difference   (f(x + h) − f(x)) ÷ h  /  (f(x + h) − f(x − h)) ÷ 2h
    float64 / float32   decimal numbers of 8 bytes (about 16 significant digits) / 4 bytes
                   (about 7); NumPy uses float64 unless told otherwise, PyTorch float32
    gradient       the list of slopes of a function of several inputs, one per input
    autograd       the part of PyTorch that works out gradients by itself, with the chain rule
    median         the middle value after sorting; one slow run moves it very little
"""

import argparse
import itertools
import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]  # the project folder
sys.path.insert(0, str(ROOT / "src"))  # so that the imports below work without installing

# These imports must come after the line above.
from scratch.complexity.measure import exponent_from_two, time_call
from scratch.numbers.derivatives import (
    central_difference,
    chain_rule,
    compose,
    forward_difference,
    gradient_check,
    numerical_gradient,
    step_size_errors,
)


def cube(x):
    """f(x) = x³. Its exact slope (derivative) is 3x², so 12 at x = 2."""
    return x**3


def f_xy(v):
    """f(x, y) = x² + 3xy, written for a vector v = (x, y). Works on NumPy and PyTorch arrays."""
    return v[0] ** 2 + 3 * v[0] * v[1]


def f_xy_gradient(v):
    """The gradient of f_xy worked out by hand: (2x + 3y, 3x)."""
    return np.array([2 * v[0] + 3 * v[1], 3 * v[0]])


def part_errors() -> None:
    """Print the error of both differences for many steps h, in float64 and float32."""
    print("== errors: the slope of x³ at x = 2 (exactly 12) ==")
    steps = [10.0**-k for k in range(1, 16)]  # 0.1, 0.01, ..., 1e-15
    print("float64 (NumPy's usual numbers, about 16 digits)")
    print("      h    forward: slope       error    central: slope       error")
    for h, forward_error, central_error in step_size_errors(cube, 12.0, 2.0, steps):
        fwd = forward_difference(cube, 2.0, h)
        cen = central_difference(cube, 2.0, h)
        print(f"  {h:.0e}  {fwd:17.12f}  {forward_error:9.1e}  {cen:17.12f}  {central_error:9.1e}")

    # The same in float32, PyTorch's usual numbers: every value and every step is rounded to
    # 7 digits. np.float32(...) makes a 4-byte number; arithmetic between float32 numbers
    # stays in float32.
    print("float32 (PyTorch's usual numbers, about 7 digits)")
    print("      h  forward error  central error")
    x = np.float32(2.0)
    for k in range(1, 9):
        h = np.float32(10.0**-k)
        fwd = (cube(x + h) - cube(x)) / h
        cen = (cube(x + h) - cube(x - h)) / (np.float32(2.0) * h)
        print(f"  {h:.0e}  {abs(fwd - 12):13.1e}  {abs(cen - 12):13.1e}")
    # Why the smallest steps fail: the numbers next to 8 that float64 can store are this far
    # apart; any rounding in f(x) is about this big, and dividing by h magnifies it.
    print(f"gap between float64 numbers next to 8: {np.spacing(8.0):.2e}")
    print(f"gap between float32 numbers next to 8: {np.spacing(np.float32(8.0)):.2e}")
    rounds_away = np.float32(2.0) + np.float32(1e-8) == np.float32(2.0)
    print(f"float32: is 2 + 1e-8 equal to 2? {rounds_away}")


def part_gradient() -> None:
    """Print the gradient of f(x, y) = x² + 3xy at (1, 2) and the slope in eight directions."""
    print("\n== gradient: f(x, y) = x² + 3xy at (1, 2) ==")
    point = np.array([1.0, 2.0])
    grad = numerical_gradient(f_xy, point)
    print(f"f(1, 2) = {f_xy(point):.1f}")
    print(f"measured gradient: {np.round(grad, 6)}   by hand: {f_xy_gradient(point)}")
    print(f"length of the gradient: {np.linalg.norm(grad):.3f}")
    # Walk a tiny distance (0.001) in eight directions around the point, every 45 degrees,
    # plus the gradient's own direction, and see how fast f rises per unit walked.
    step = 1e-3
    angle_of_gradient = math.degrees(math.atan2(grad[1], grad[0]))
    print(f"direction of the gradient: {angle_of_gradient:.1f} degrees from the x axis")
    print("  direction (degrees)  rise of f per unit walked")
    for angle in [0, 45, 90, 135, 180, 225, 270, 315, angle_of_gradient]:
        rad = math.radians(angle)
        direction = np.array([math.cos(rad), math.sin(rad)])  # an arrow of length 1
        rise = (f_xy(point + step * direction) - f_xy(point - step * direction)) / (2 * step)
        label = "  <- the gradient's direction" if angle == angle_of_gradient else ""
        print(f"  {angle:19.1f}  {rise:9.3f}{label}")
    right = gradient_check(f_xy, f_xy_gradient, point)
    wrong = gradient_check(f_xy, lambda v: np.array([2 * v[0], 3 * v[0]]), point)
    print(f"gradient check, right formula (2x + 3y, 3x): error {right.relative_error:.1e}", end="")
    print(f", ok {right.ok}")
    print(f"gradient check, wrong formula (2x, 3x):      error {wrong.relative_error:.1e}", end="")
    print(f", ok {wrong.ok}")


def part_chain() -> None:
    """Print the chain rule on x → x² → 3u + 1 → √v at x = 2, against nudging."""
    print("\n== chain: x → u = x² → v = 3u + 1 → y = √v, at x = 2 ==")
    functions = [lambda x: x * x, lambda u: 3 * u + 1, math.sqrt]
    slopes = [lambda x: 2 * x, lambda u: 3.0, lambda v: 1 / (2 * math.sqrt(v))]
    value = 2.0
    for name, function, slope in zip(["x²", "3u + 1", "√v"], functions, slopes, strict=True):
        out = function(value)
        print(f"  link {name:7}: in {value:7.4f}  out {out:7.4f}  slope there {slope(value):.6f}")
        value = out
    product = chain_rule(functions, slopes, 2.0)
    nudged = central_difference(compose(*functions), 2.0)
    print(f"product of the slopes: {product:.10f}")
    print(f"nudging the chain:     {nudged:.10f}")
    print(f"exact, 6 / √13:        {6 / math.sqrt(13):.10f}")


def part_autograd() -> None:
    """Compare with PyTorch's autograd, and time nudging against autograd."""
    import torch

    torch.set_num_threads(1)  # one processor core, for a fair comparison with NumPy
    print("\n== autograd: PyTorch on the processor (one core) ==")
    v = torch.tensor([1.0, 2.0], dtype=torch.float64, requires_grad=True)
    f_xy(v).backward()  # autograd: walk back through the calculation, chain rule at each step
    print(f"autograd gradient of x² + 3xy at (1, 2): {v.grad.tolist()}")
    x = torch.tensor(2.0, dtype=torch.float64, requires_grad=True)
    torch.sqrt(3 * x * x + 1).backward()
    print(f"autograd slope of the chain at x = 2: {x.grad.item():.10f}")

    def nudge(w):
        return numerical_gradient(lambda a: float(np.sum(a**3)), w)

    def autograd(w):
        t = torch.tensor(w, requires_grad=True)
        (t**3).sum().backward()
        return t.grad

    print("time of one gradient of f(w) = w1³ + w2³ + ... + wn³ (median of 5)")
    print("        n   by nudging    autograd")
    times = {}
    rng = np.random.default_rng(53)
    for n in [10, 100, 1_000, 10_000]:
        w = rng.normal(size=n)
        assert np.allclose(nudge(w), autograd(w).numpy(), rtol=1e-6), "the two must agree"
        t_nudge = time_call(nudge, w, repeats=5).median
        t_auto = time_call(autograd, w, repeats=5).median
        times[n] = (t_nudge, t_auto)
        print(f"  {n:7,}  {t_nudge * 1000:9.2f} ms  {t_auto * 1000:7.3f} ms")
    k = exponent_from_two(1_000, times[1_000][0], 10_000, times[10_000][0])
    print(f"nudging, from 1,000 to 10,000 numbers: time grows like n to the power {k:.2f}")


def part_fee() -> None:
    """A real slope from the shop: the average delivery fee per distance band."""
    import psycopg  # the library that talks to PostgreSQL

    from orbit.data.shop_db import connect
    from orbit.models.delivery.features import distance_km

    print("\n== fee: the delivery fee against the distance, from the shop ==")
    try:
        # One row per order item: its delivery fee (freight_value) and the map positions of
        # its customer and its seller. zip_position averages the many map points of each zip
        # code area first, so that the join does not repeat items (as in features.py).
        sql = """
        WITH zip_position AS (
            SELECT geolocation_zip_code_prefix AS zip,
                   avg(geolocation_lat) AS lat, avg(geolocation_lng) AS lng
            FROM geolocation GROUP BY geolocation_zip_code_prefix
        )
        SELECT i.freight_value::float8, cz.lat, cz.lng, sz.lat, sz.lng
        FROM order_items i
        JOIN orders o    USING (order_id)
        JOIN customers c USING (customer_id)
        JOIN sellers s   USING (seller_id)
        JOIN zip_position cz ON cz.zip = c.customer_zip_code_prefix
        JOIN zip_position sz ON sz.zip = s.seller_zip_code_prefix
        """
        with connect() as conn:
            rows = np.array(conn.execute(sql).fetchall(), dtype=np.float64)
    except (psycopg.OperationalError, SystemExit) as error:  # no database, or no password
        print(f"skipped, the database is not reachable: {type(error).__name__}")
        return
    fee = rows[:, 0]
    km = distance_km(rows[:, 1], rows[:, 2], rows[:, 3], rows[:, 4])
    print(f"{len(fee):,} order items with both map positions known")
    edges = [0, 100, 250, 500, 750, 1000, 1500, 2000, 9000]  # the distance bands, in km
    bands = []
    for low, high in itertools.pairwise(edges):  # (0, 100), (100, 250), ...
        inside = (km >= low) & (km < high)
        bands.append((low, high, int(inside.sum()), km[inside].mean(), fee[inside].mean()))
    print("  band (km)     items   average km   average fee   slope to the next band")
    for i, (low, high, n, avg_km, avg_fee) in enumerate(bands):
        slope = ""
        if i + 1 < len(bands):
            next_km, next_fee = bands[i + 1][3], bands[i + 1][4]
            per_100_km = (next_fee - avg_fee) / (next_km - avg_km) * 100
            slope = f"{per_100_km:5.2f} reais per 100 km"
        print(f"  {low:5}-{high:<5} {n:8,}  {avg_km:10.1f}  {avg_fee:11.2f}   {slope}")


PARTS = {
    "errors": part_errors,
    "gradient": part_gradient,
    "chain": part_chain,
    "autograd": part_autograd,
    "fee": part_fee,
}


def main() -> None:
    """Run the part named on the command line, or all of them."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("part", nargs="?", choices=list(PARTS), help="run only this part")
    args = parser.parse_args()
    for name, part in PARTS.items():
        if args.part in (None, name):
            part()


if __name__ == "__main__":
    main()
