"""Time every solution of the running-totals drill at growing sizes.

Run (from the project folder, ~/orbit):

    uv run python labs/052-drill-running-totals/time_running_totals.py
    uv run python labs/052-drill-running-totals/time_running_totals.py --with-month

It takes about a minute (two with --with-month), prints five parts, needs no database and no graphics card, and
changes nothing. It does not use your task.py from gym/: it has its own finished versions, so
it works before you fill your gaps.

What the script does:
    1. Count the stretches whose sum is k, three ways: three loops (a new sum for every
       stretch), two loops (a running total for each start), and one pass with a hash map of
       prefix sums. Sizes from 100 to 1,000,000 numbers; the slow ways only at small sizes.
    2. Tomás's month (43,200 minutes): the hash map, and what the best line through the sizes
       1,000 to 8,000 predicts for two loops (fit_power_law() from 'How fast is your code?').
       With --with-month it also runs the two loops on the month ONCE (about a minute).
    3. The product of all numbers except the current one: two loops, two passes (left and
       right), one pass with a division, and NumPy.
    4. Prefix sums of 1,000,000 numbers four ways: a Python loop, itertools.accumulate, NumPy's
       cumsum, and the parallel scan in rounds (on this processor it runs its rounds one after
       another, so it shows the cost of the extra work, not the gain of many workers).
    5. Running products of rotation matrices: one by one in a Python loop, and in rounds with
       NumPy, checked against the exact answer.
    Every time is the median of several runs (other programs share this server).

Words used below:
    stretch       numbers that sit next to each other in a list ("subarray" in puzzles)
    prefix sum    the sum of the first i numbers of a list; "running total" is another name
    hash map      a table of key -> value pairs with lookups in about the same time, however
                  many keys it holds; Python's Counter is one, made for counting
    median        the middle value after sorting: of 3, 9 and 4 ms it is 4 ms, so one slow run,
                  caused by another program, does not move it
    ms, s         millisecond (a thousandth of a second), second
    exponent k    in "time grows like n to the power k": k = 1 linear (twice the numbers, twice
                  the time), k = 2 quadratic (four times), k = 3 cubic (eight times)
    seed          the start value of a random number generator: the same seed, the same numbers
"""

import argparse
import itertools
import math
import random
import time
from collections import Counter

import numpy as np

from scratch.complexity.measure import fit_power_law, time_call

# --- The solutions (finished copies of the gym task) ---------------------------------------------


def count_three_loops(numbers, k):
    """Every stretch i..j, each added up again from scratch with sum(). O(n³)."""
    n = len(numbers)
    return sum(1 for i in range(n) for j in range(i, n) if sum(numbers[i : j + 1]) == k)


def count_two_loops(numbers, k):
    """Every start i, with a running total over the ends j. O(n²)."""
    count = 0
    for i in range(len(numbers)):
        total = 0
        for j in range(i, len(numbers)):
            total += numbers[j]
            if total == k:
                count += 1
    return count


def count_hash_map(numbers, k):
    """One pass: how many EARLIER prefix sums equal the current one minus k. O(n)."""
    seen = Counter({0: 1})  # the empty start has the prefix sum 0
    total = count = 0
    for number in numbers:
        total += number
        count += seen[total - k]
        seen[total] += 1
    return count


def product_two_loops(numbers):
    """For each position, multiply all the others. O(n²)."""
    out = []
    for i in range(len(numbers)):
        product = 1
        for j, number in enumerate(numbers):
            if j != i:
                product *= number
        out.append(product)
    return out


def product_two_passes(numbers):
    """The product from the left times the product from the right. O(n), no division."""
    n = len(numbers)
    out = [1] * n
    left = 1
    for i in range(n):
        out[i] = left
        left *= numbers[i]
    right = 1
    for i in range(n - 1, -1, -1):
        out[i] *= right
        right *= numbers[i]
    return out


def product_division(numbers):
    """The product of all, divided by each number; zeros need their own rules. O(n).

    No zero: total // x. One zero: only the zero's place gets the product of the others.
    Two zeros or more: everything is 0. (Whole numbers only: "//" is exact here, because x
    divides the total.)
    """
    zeros = numbers.count(0)
    if zeros > 1:
        return [0] * len(numbers)
    total = math.prod(x for x in numbers if x != 0)  # the product of the numbers that are not 0
    if zeros == 1:
        return [total if x == 0 else 0 for x in numbers]
    return [total // x for x in numbers]


def product_numpy(values):
    """The same two passes with NumPy: an exclusive running product from each side."""
    left = np.concatenate(([1], np.cumprod(values[:-1])))  # product of everything before i
    right = np.concatenate((np.cumprod(values[::-1][:-1])[::-1], [1]))  # everything after i
    return left * right


def prefix_python_loop(numbers):
    """Prefix sums with a plain Python loop, 0 in front."""
    sums = [0]
    for number in numbers:
        sums.append(sums[-1] + number)
    return sums


def scan_sums(values):
    """Inclusive prefix sums in rounds: in the round with step s, x[i] += x[i - s]."""
    x = values.copy()
    step = 1
    rounds = 0
    while step < len(x):
        x[step:] = x[step:] + x[:-step]
        step *= 2
        rounds += 1
    return x, rounds


def matrix_products_loop(matrices):
    """Running products M0 @ M1 @ ... @ Mi, one matrix at a time."""
    out = np.empty_like(matrices)
    running = np.eye(matrices.shape[1])
    for i, m in enumerate(matrices):
        running = running @ m
        out[i] = running
    return out


def matrix_products_scan(matrices):
    """The same running products in log2(n) rounds of one stacked matrix product each."""
    p = matrices.copy()
    step = 1
    while step < len(p):
        p[step:] = p[:-step] @ p[step:]  # the part from the left comes first
        step *= 2
    return p


def rotations(angles):
    """2 x 2 rotation matrices: each one turns a point around 0 by its angle (in radians)."""
    c, s = np.cos(angles), np.sin(angles)
    return np.stack([np.stack([c, -s], -1), np.stack([s, c], -1)], -2)


# --- Helpers -------------------------------------------------------------------------------------


def changes(n, seed=52):
    """n whole numbers from -3 to 3, as Tomás's minutes (the same seed as the gym task)."""
    rng = random.Random(seed)
    return [rng.randint(-3, 3) for _ in range(n)]


def ms(func, *args, repeats=5, warmup=1):
    """The median time of one call of func(*args), in milliseconds."""
    return time_call(func, *args, repeats=repeats, warmup=warmup).median * 1000


def show(value):
    """A time in ms as text, or blank for a size that was not run."""
    return f"{value:12.2f}" if value is not None else " " * 12


def main() -> None:
    """Run the five parts and print the tables."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--with-month", action="store_true", help="also run two loops on the month (a minute)"
    )
    args = parser.parse_args()
    k = 10

    # 1. Counting, three ways, at growing sizes.
    print("1. Count the stretches with sum k = 10, numbers from -3 to 3 (median ms)")
    print("          n  three loops    two loops     hash map")
    sizes = [100, 200, 400, 1_000, 2_000, 4_000, 8_000, 100_000, 1_000_000]
    two_loop_times = {}
    for n in sizes:
        numbers = changes(n)
        answer = count_hash_map(numbers, k)
        three = two = None
        if n <= 400:
            assert count_three_loops(numbers, k) == answer
            three = ms(count_three_loops, numbers, k, repeats=3)
        if n <= 8_000:
            assert count_two_loops(numbers, k) == answer
            two = ms(count_two_loops, numbers, k, repeats=5 if n < 8_000 else 3, warmup=0)
            if n >= 1_000:
                two_loop_times[n] = two
        fast = ms(count_hash_map, numbers, k, repeats=7)
        print(f"  {n:9,} {show(three)} {show(two)} {show(fast)}   ({answer:,} stretches)")

    # 2. Tomás's month: the prediction from the small sizes, then one real run.
    month = changes(30 * 24 * 60)
    line = fit_power_law(list(two_loop_times), list(two_loop_times.values()))  # time = c * n^k
    predicted = line.predict(len(month)) / 1000  # ms -> s
    print(f"\n2. Tomás's month, {len(month):,} minutes, k = 10")
    print(f"   hash map:   {ms(count_hash_map, month, k, repeats=7):.1f} ms (median of 7)")
    sizes_used = ", ".join(f"{n:,}" for n in two_loop_times)
    print(f"   two loops:  predicted {predicted:.0f} s from the sizes {sizes_used}")
    print(f"               (best line: exponent k = {line.k:.2f})")
    if args.with_month:
        start = time.perf_counter()
        slow_answer = count_two_loops(month, k)
        print(f"   two loops:  measured {time.perf_counter() - start:.0f} s (one run)")
        same = slow_answer == count_hash_map(month, k)
        print(f"   both found {slow_answer:,} stretches: {same}")

    # 3. Product except self.
    print("\n3. Product of all numbers except the current one, numbers -1 and 1 (median ms)")
    print("          n    two loops   two passes     division")
    rng = random.Random(3)
    for n in [1_000, 2_000, 4_000, 8_000, 100_000, 1_000_000]:
        numbers = [rng.choice([-1, 1]) for _ in range(n)]
        answer = product_two_passes(numbers)
        assert product_division(numbers) == answer
        two = None
        if n <= 8_000:
            assert product_two_loops(numbers) == answer
            two = ms(product_two_loops, numbers, repeats=3, warmup=0)
        passes = ms(product_two_passes, numbers, repeats=7)
        division = ms(product_division, numbers, repeats=7)
        print(f"  {n:9,} {show(two)} {show(passes)} {show(division)}")
    values = np.array(numbers)
    assert product_numpy(values).tolist() == answer
    print(f"  NumPy, 1,000,000 numbers: {ms(product_numpy, values, repeats=7):.2f} ms")

    # 4. Prefix sums of a million numbers, four ways.
    numbers = changes(1_000_000)
    values = np.array(numbers)
    sums, rounds = scan_sums(values)
    assert np.array_equal(sums, np.cumsum(values))
    assert prefix_python_loop(numbers)[1:] == sums.tolist()
    print("\n4. Prefix sums of 1,000,000 numbers (median of 7, ms)")
    print(f"   Python loop                  {ms(prefix_python_loop, numbers, repeats=7):8.2f}")
    accumulate = ms(lambda: list(itertools.accumulate(numbers)), repeats=7)
    print(f"   itertools.accumulate         {accumulate:8.2f}")
    print(f"   np.cumsum                    {ms(np.cumsum, values, repeats=7):8.2f}")
    print(f"   scan in {rounds} rounds (NumPy)    {ms(scan_sums, values, repeats=7):8.2f}")

    # 5. Running products of rotation matrices.
    print("\n5. Running products of 2 x 2 rotation matrices (median of 5, ms)")
    print("          n  rounds  Python loop  scan in rounds  largest error")
    angle_rng = np.random.default_rng(5)
    for n in [1_000, 10_000, 100_000]:
        angles = angle_rng.uniform(-0.1, 0.1, size=n)
        mats = rotations(angles)
        exact = rotations(np.cumsum(angles))  # turning by a, then by b = turning by a + b
        scanned = matrix_products_scan(mats)
        error = np.abs(scanned - exact).max()
        assert np.allclose(matrix_products_loop(mats), exact)
        loop = ms(matrix_products_loop, mats, repeats=5)
        scan = ms(matrix_products_scan, mats, repeats=5)
        rounds = math.ceil(math.log2(n))
        print(f"  {n:9,} {rounds:7} {loop:12.2f} {scan:15.2f}  {error:13.1e}")


if __name__ == "__main__":
    main()
