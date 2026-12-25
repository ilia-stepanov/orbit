"""Time one search written three ways, and read from the times how they grow.

Run (from the project folder, ~/orbit):

    uv run python labs/024-how-fast-is-your-code/time_search.py          # about 1 minute
    uv run python labs/024-how-fast-is-your-code/time_search.py --big    # adds about 4 minutes

No database and no graphics card: the customer ids are made up here, always the same ones (a
fixed seed). It changes nothing on disk. It uses the finished code of src/scratch/complexity/,
not your gym task, so it works before you fill your gaps.

What the script does:
    1. The search: which customers ordered more than once? Three ways (two loops, sorting,
       a set) on 1,000, 10,000 and 100,000 orders. Every time is a median. The two loops on
       100,000 orders take about 3 minutes, so they run only with --big, once; without it,
       the script predicts their time from the two smaller sizes.
    2. Reading the growth: how many times longer for ten times the items, the exponent k
       from each pair of sizes, and the best line through all three on a log-log scale.
    3. Timing correctly: the same call timed 31 times (the noise), the first call against the
       later ones (the warm-up), a very short call timed alone and many times per timing,
       and our timer next to Python's timeit.
    4. Small and large inputs: the same set search on 1 to 100,000 orders, as time per order:
       fixed costs per call matter for tiny inputs, the processor's caches for big ones.
    5. Memory: the most extra memory each way needs, on lists with no repeated id (the two
       loops only up to 10,000: traced by tracemalloc, 100,000 would take far too long).
    6. The worst case of a hash table: a set of whole numbers that all have the same hash,
       against ordinary whole numbers.

Words used below:
    median          the middle value after sorting; one slow run does not move it
    ms, µs, ns      millisecond (a thousandth of a second), microsecond (a millionth),
                    nanosecond (a billionth)
    exponent k      in "time = c times n to the power k": 1 linear, 2 quadratic
    hash            the whole number Python computes from a value to choose its slot in a set
                    or dictionary; equal values always have the same hash
    collision       two different keys whose hashes send them to the same slot
"""

import argparse
import itertools
import random
import statistics
import sys
import time
import timeit

from scratch.complexity.measure import (
    auto_number,
    exponent_from_two,
    fit_power_law,
    peak_memory,
    read_exponent,
    time_call,
)
from scratch.complexity.repeats import repeats_by_sorting, repeats_two_loops, repeats_with_set

WAYS = {
    "two loops": repeats_two_loops,
    "sorting": repeats_by_sorting,
    "a set": repeats_with_set,
}
SIZES = [1_000, 10_000, 100_000]


def make_ids(n: int, seed: int = 24, returning: float = 0.034) -> list[str]:
    """Made-up customer ids for n orders, about `returning` of them by a customer seen before.

    In:  the number of orders, the seed (start value of the random numbers: the same seed
         gives the same ids), and the share of orders by returning customers (0.034, as in
         the shop: 99,441 orders by 96,096 people, 'Meet the data: load the shop into Postgres').
    Out: a list of n ids, each 32 hexadecimal characters like the shop's customer_unique_id.
    With returning=0, every id is different: no repeats at all.
    """
    rng = random.Random(seed)
    people = n - round(n * returning)  # how many different customers
    ids = [f"{rng.getrandbits(128):032x}" for _ in range(people)]  # 128 random bits as hex
    ids += [rng.choice(ids) for _ in range(n - people)]  # the returning customers' orders
    rng.shuffle(ids)  # mix them, so repeats are not all at the end
    return ids


def fmt(seconds: float) -> str:
    """A time in the clearest unit: 0.000063 -> '63.0 µs', 1.97 -> '1,970 ms'."""
    if seconds < 1e-3:
        return f"{seconds * 1e6:.1f} µs"
    return f"{seconds * 1e3:,.1f} ms"


def timing_for(func, items, slow: bool):
    """Median time of func(items): many calls per timing if it is fast, 5 single calls if slow."""
    if slow:
        return time_call(func, items, repeats=5, number=1, warmup=1)
    number = auto_number(func, items)  # enough calls per timing for at least 0.2 s
    return time_call(func, items, repeats=7, number=number, warmup=1)


def part_1_and_2(big: bool) -> None:
    """Time the three ways at three sizes, then read the growth from the medians."""
    print("1. Which customers ordered more than once? (median time of one call)")
    print(f"   {'orders':>9}  {'repeats':>7}  " + "".join(f"{w:>14}" for w in WAYS))
    medians = {way: {} for way in WAYS}
    for n in SIZES:
        ids = make_ids(n)
        answer = repeats_with_set(ids)
        cells = []
        for way, func in WAYS.items():
            if way == "two loops" and n == 100_000:
                if not big:
                    cells.append("(--big)")
                    continue
                # about 3 minutes per call: one single run, no warm-up (it would take 3 more)
                timing = time_call(func, ids, repeats=1, number=1, warmup=0)
            else:
                timing = timing_for(func, ids, slow=(way == "two loops"))
            assert func(ids) == answer  # every way must find the same customers
            medians[way][n] = timing.median
            cells.append(fmt(timing.median))
        print(f"   {n:>9,}  {len(answer):>7,}  " + "".join(f"{c:>14}" for c in cells))

    print("\n2. Reading the growth")
    for way, by_size in medians.items():
        sizes = sorted(by_size)
        steps = []
        for small, large in itertools.pairwise(sizes):
            ratio = by_size[large] / by_size[small]
            k = exponent_from_two(small, by_size[small], large, by_size[large])
            steps.append(f"{small:,} -> {large:,}: x{ratio:,.1f}, k = {k:.2f}")
        fit = fit_power_law(sizes, [by_size[n] for n in sizes])
        print(f"   {way:<10} " + "; ".join(steps))
        print(
            f"   {'':<10} best line through {len(sizes)} sizes: k = {fit.k:.2f}, {read_exponent(fit.k)}"
        )
        if way == "two loops" and 100_000 not in by_size:
            print(
                f"   {'':<10} predicted for 100,000 orders: {fit.predict(100_000):,.0f} s (run --big to check)"
            )
        if way == "a set":
            print(f"   {'':<10} predicted for 1,000,000 orders: {fmt(fit.predict(1_000_000))}")
        if way == "two loops":
            days = fit.predict(1_000_000) / 86_400
            print(
                f"   {'':<10} predicted for 1,000,000 orders: {fit.predict(1_000_000):,.0f} s ({days:.1f} days)"
            )


def part_3() -> None:
    """The noise, the warm-up, a very short call alone and in many calls, and timeit."""
    print("\n3. Timing correctly: the set search on 10,000 orders")
    ids = make_ids(10_000)

    # (a) the same call, timed alone 31 times
    single = time_call(repeats_with_set, ids, repeats=31, number=1, warmup=1)
    spread = single.worst / single.best
    print(
        f"   31 single calls:        best {fmt(single.best)}, median {fmt(single.median)}, "
        f"worst {fmt(single.worst)} (worst / best = {spread:.1f})"
    )

    # (b) the very first call on a fresh list against the calls right after it
    firsts, laters = [], []
    for seed in range(100, 111):  # 11 fresh lists of the same size
        fresh = make_ids(10_000, seed=seed)
        start = time.perf_counter()
        repeats_with_set(fresh)
        firsts.append(time.perf_counter() - start)
        laters.append(time_call(repeats_with_set, fresh, repeats=5, warmup=0).median)
    print(
        f"   first call on a fresh list: median {fmt(statistics.median(firsts))}; "
        f"the calls after it: median {fmt(statistics.median(laters))} (11 lists)"
    )

    # (c) a very short call: one order. Reading the clock itself costs time, so a call of a
    # few hundred nanoseconds timed alone is measured too slow; many calls per timing fix it.
    gaps = [-(time.perf_counter() - time.perf_counter()) for _ in range(1001)]
    one = make_ids(1)
    alone = time_call(repeats_with_set, one, repeats=31, number=1)
    many_one = time_call(
        repeats_with_set, one, repeats=7, number=auto_number(repeats_with_set, one)
    )
    print(
        f"   one order: reading the clock costs {statistics.median(gaps) * 1e9:.0f} ns; the call "
        f"timed alone 31 times: best {alone.best * 1e9:.0f} ns, median {alone.median * 1e9:.0f} ns, "
        f"worst {alone.worst * 1e9:.0f} ns; {many_one.number:,} calls per timing: median "
        f"{many_one.median * 1e9:.0f} ns"
    )

    # (d) our timer and Python's own timeit, both with many calls per timing
    number = auto_number(repeats_with_set, ids)
    many = time_call(repeats_with_set, ids, repeats=7, number=number)
    print(
        f"   our time_call, {number} calls per timing, 7 timings: best {fmt(many.best)}, median "
        f"{fmt(many.median)}, worst {fmt(many.worst)}"
    )
    totals = timeit.repeat(lambda: repeats_with_set(ids), number=number, repeat=7)
    per_call = [t / number for t in totals]
    print(
        f"   timeit.repeat, the same:                  best {fmt(min(per_call))}, median "
        f"{fmt(statistics.median(per_call))}, worst {fmt(max(per_call))}"
    )


def part_4() -> None:
    """Time per order from 1 to 100,000 orders: fixed costs at the start, caches at the end."""
    print("\n4. Small and large inputs: the set search (median of 7 timings of many calls)")
    sizes = [1, 10, 100, 1_000, 10_000, 100_000]
    medians = []
    for n in sizes:
        ids = make_ids(n)
        medians.append(timing_for(repeats_with_set, ids, slow=False).median)
        per_item = medians[-1] / n * 1e9
        print(f"   {n:>7,} orders  {fmt(medians[-1]):>10}  {per_item:6.0f} ns per order")
    for (n1, t1), (n2, t2) in itertools.pairwise(zip(sizes, medians)):
        print(f"   k from {n1:,} to {n2:,}: {exponent_from_two(n1, t1, n2, t2):.2f}")


def part_5() -> None:
    """The most extra memory each way needs, on lists where every id is different."""
    print("\n5. Memory: the peak of extra memory during one call (no id repeats)")
    print(f"   {'orders':>9}  " + "".join(f"{w:>14}" for w in WAYS) + f"{'the list itself':>18}")
    for n in SIZES:
        ids = make_ids(n, returning=0)
        cells = []
        for way, func in WAYS.items():
            if way == "two loops" and n == 100_000:
                cells.append("(skipped)")  # traced, it would run for many minutes
                continue
            cells.append(f"{peak_memory(func, ids) / 1024:,.1f} kB")
        # what the list of ids takes: the list's pointers plus every text object
        size = sys.getsizeof(ids) + sum(sys.getsizeof(i) for i in ids)
        print(f"   {n:>9,}  " + "".join(f"{c:>14}" for c in cells) + f"{size / 1024:>15,.1f} kB")


def build_set(keys: list[int]) -> set:
    """Put the keys into a set one by one (what repeats_with_set does with `seen`)."""
    seen = set()
    for key in keys:
        seen.add(key)
    return seen


def part_6() -> None:
    """A set whose keys all have the same hash, against ordinary keys."""
    modulus = sys.hash_info.modulus  # 2**61 - 1 on a 64-bit computer
    print("\n6. The worst case: keys that all collide")
    print(
        f"   hash(0) = {hash(0)}, hash({modulus:,}) = {hash(modulus)}, hash(2 x that) = {hash(2 * modulus)}"
    )
    print(
        f"   {'keys':>7}  {'ordinary: build':>16}  {'colliding: build':>17}  {'missing key, ordinary':>22}  {'colliding':>10}"
    )
    sizes = [1_000, 2_000, 4_000, 8_000]
    builds = {"ordinary": [], "colliding": []}
    for n in sizes:
        ordinary = list(range(n))  # hashes 0, 1, 2, ...: all different
        colliding = [i * modulus for i in range(n)]  # all have the hash 0
        row = []
        for name, keys in (("ordinary", ordinary), ("colliding", colliding)):
            slow = name == "colliding"
            timing = time_call(build_set, keys, repeats=5, number=1 if slow else 20)
            builds[name].append(timing.median)
            row.append(timing.median)
        # one lookup of a key that is not there, with the same hash as the keys (or not)
        s_ord, s_col = build_set(ordinary), build_set(colliding)
        missing_ord, missing_col = -5, n * modulus  # not in the sets; the second has hash 0
        look_ord = time_call(set.__contains__, s_ord, missing_ord, repeats=7, number=10_000)
        look_col = time_call(set.__contains__, s_col, missing_col, repeats=7, number=100)
        print(
            f"   {n:>7,}  {fmt(row[0]):>16}  {fmt(row[1]):>17}  "
            f"{look_ord.median * 1e9:>19.0f} ns  {fmt(look_col.median):>10}"
        )
    for name, times in builds.items():
        fit = fit_power_law(sizes, times)
        print(f"   building, {name}: k = {fit.k:.2f}, {read_exponent(fit.k)}")


def main() -> None:
    """Read the options and run the six parts."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--big", action="store_true", help="also run the two loops on 100,000 orders (minutes)"
    )
    args = parser.parse_args()
    part_1_and_2(args.big)
    part_3()
    part_4()
    part_5()
    part_6()


if __name__ == "__main__":
    main()
