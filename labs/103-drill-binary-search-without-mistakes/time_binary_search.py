"""Time binary search against a scan, count its rounds, and use it on the month of rides.

Run (from the project folder, ~/orbit):

    uv run python labs/103-drill-binary-search-without-mistakes/time_binary_search.py

It takes about half a minute, needs no database and no graphics card, and changes nothing. It
does not use your task.py from gym/: it has its own finished lower_bound, so it works before you
fill your gaps.

What the script does:
    1. Makes a sorted list of 1,000,000 random whole numbers (seed 103) and finds 1,000 random
       targets in it three ways: Python's bisect.bisect_left (written in C), our lower_bound
       (the same binary search, written in Python), and a linear scan (walk from the left to the
       first value >= target, in Python). It checks that all three agree, and prints the time of
       one search for each (the median of several runs).
    2. Times sorting the million numbers once, and says after how many searches sorting first
       and then binary searching beats scanning every time.
    3. Counts the rounds of the loop of lower_bound on 1,000,000 and on 7,688,947 values (the
       good rides of January 2019), for many targets, and compares the worst with the formula
       "the smallest k with 2 to the power k greater than n".
    4. If the lake file of 'Files bigger than memory' is there (data/lake/rides/rides_2019-01.csv,
       the month's rides sorted by pickup time), reads its pickup times, checks that they are
       sorted, and counts the rides of one hour (15 January 2019, from 08:00 up to 09:00) two
       ways: two binary searches, and a scan of all 7.7 million times with NumPy (in C).

Words used below:
    median        the middle value after sorting: of 3, 9 and 4 ms it is 4 ms, so one slow run,
                  caused by another program on the server, does not move it
    µs, ms        microsecond (a millionth of a second), millisecond (a thousandth)
    lower_bound   the first position whose value is >= the target (len(values) if none)
    linear scan   reading the values one by one from the left: O(n)
    binary search halving the undecided part of a sorted list at every step: O(log n)
    NumPy         Python's library for big arrays of numbers; its operations run in C
"""

import bisect
import math
import random
import statistics
import time
from pathlib import Path

import numpy as np
import pandas as pd

LAKE_FILE = Path("data/lake/rides/rides_2019-01.csv")  # written by 'Files bigger than memory'


def lower_bound(values, target) -> int:
    """The first position i with values[i] >= target, or len(values). Half-open range [lo, hi)."""
    lo, hi = 0, len(values)
    while lo < hi:
        mid = lo + (hi - lo) // 2
        if values[mid] < target:
            lo = mid + 1
        else:
            hi = mid
    return lo


def lower_bound_rounds(values, target) -> int:
    """The same loop as lower_bound, but returns how many rounds it ran instead of the answer."""
    lo, hi, rounds = 0, len(values), 0
    while lo < hi:
        rounds += 1
        mid = lo + (hi - lo) // 2
        if values[mid] < target:
            lo = mid + 1
        else:
            hi = mid
    return rounds


def linear_lower_bound(values, target) -> int:
    """The slow and clearly right version: walk from the left to the first value >= target."""
    for i, value in enumerate(values):
        if value >= target:
            return i
    return len(values)


def median_seconds(work, runs: int) -> float:
    """Run work() `runs` times and return the median time of one run, in seconds."""
    times = []
    for _ in range(runs):
        start = time.perf_counter()  # perf_counter: the most precise stopwatch Python has
        work()
        times.append(time.perf_counter() - start)
    return statistics.median(times)


def part_1_and_2() -> None:
    """A million sorted numbers: bisect, our lower_bound, a linear scan; then the cost of sorting."""
    rng = random.Random(103)  # a private random number generator with a fixed seed
    n = 1_000_000
    unsorted = [rng.randrange(1_000_000_000) for _ in range(n)]
    values = sorted(unsorted)
    targets = [rng.randrange(1_000_000_000) for _ in range(1_000)]
    few = targets[:20]  # the linear scan is slow: 20 targets are enough to time it

    # First prove that the three ways agree, then time them.
    assert [bisect.bisect_left(values, t) for t in targets] == [
        lower_bound(values, t) for t in targets
    ]
    assert [bisect.bisect_left(values, t) for t in few] == [
        linear_lower_bound(values, t) for t in few
    ]

    per_bisect = median_seconds(lambda: [bisect.bisect_left(values, t) for t in targets], 15) / len(
        targets
    )
    per_ours = median_seconds(lambda: [lower_bound(values, t) for t in targets], 15) / len(targets)
    per_scan = median_seconds(lambda: [linear_lower_bound(values, t) for t in few], 5) / len(few)
    print("1. One search in a sorted list of 1,000,000 numbers (median of 15 runs; the scan of 5)")
    print(f"   bisect.bisect_left (C)          {per_bisect * 1e6:10.2f} µs")
    print(f"   our lower_bound (Python)        {per_ours * 1e6:10.2f} µs")
    print(f"   linear scan (Python)            {per_scan * 1e6:10.2f} µs")
    print(
        f"   the scan is {per_scan / per_ours:,.0f} times slower than our lower_bound, "
        f"{per_scan / per_bisect:,.0f} times slower than bisect"
    )

    sort_time = median_seconds(lambda: sorted(unsorted), 5)
    # Sorting once and then k binary searches costs sort + k × bisect; k scans cost k × scan.
    # Sorting pays from the k where sort + k × bisect < k × scan, so k > sort / (scan - bisect).
    break_even = math.ceil(sort_time / (per_scan - per_bisect))
    print("2. Sorting first: is it worth it? (median of 5 runs)")
    print(f"   sorted() of 1,000,000 random numbers  {sort_time * 1000:8.1f} ms")
    print(f"   sorting pays for itself after {break_even} searches (sort / (scan - bisect))")


def part_3() -> None:
    """Count the rounds of the loop on a million and on 7,688,947 values, worst case and formula."""
    rng = random.Random(23)
    print("3. Rounds of the loop of lower_bound (a range stands in for the sorted values)")
    for n in [1_000_000, 7_688_947]:
        values = range(n)  # range(n) behaves like the sorted list [0, 1, ..., n - 1], in no memory
        targets = [-1, 0, n - 1, n, n + 5] + [rng.randrange(-10, n + 10) for _ in range(20_000)]
        rounds = [lower_bound_rounds(values, t) for t in targets]
        formula = math.ceil(math.log2(n + 1))  # the smallest k with 2**k > n
        print(
            f"   n = {n:>9,}: fewest {min(rounds)}, most {max(rounds)} rounds; "
            f"formula ceil(log2(n + 1)) = {formula}; a scan reads up to {n:,} values"
        )


def part_4() -> None:
    """The rides of one hour in the sorted lake file: two binary searches against a full scan."""
    print("4. The month's rides, sorted by pickup time (the lake of 'Files bigger than memory')")
    if not LAKE_FILE.exists():
        print(
            f"   {LAKE_FILE} is not there: run the practice of 'Files bigger than memory' first. Skipped."
        )
        return
    start = time.perf_counter()
    # Read only the pickup column. engine="pyarrow" reads the CSV with several threads.
    column = pd.read_csv(LAKE_FILE, usecols=["tpep_pickup_datetime"], engine="pyarrow")
    # Turn each time into whole seconds since 1970 (int64), one number per ride, in a NumPy array.
    times = (
        pd.to_datetime(column["tpep_pickup_datetime"])
        .to_numpy()
        .astype("datetime64[s]")
        .astype(np.int64)
    )
    print(f"   read {len(times):,} pickup times in {time.perf_counter() - start:.1f} s")
    print(f"   sorted, never going down: {bool(np.all(times[1:] >= times[:-1]))}")

    low = int(np.datetime64("2019-01-15T08:00:00", "s").astype(np.int64))
    high = int(np.datetime64("2019-01-15T09:00:00", "s").astype(np.int64))
    by_search = bisect.bisect_left(times, high) - bisect.bisect_left(times, low)  # 2 searches
    by_scan = int(((times >= low) & (times < high)).sum())  # look at every one of the 7.7 million
    print(
        f"   rides from 08:00 up to 09:00 on 15 January: {by_search:,} by two searches, {by_scan:,} by a scan"
    )

    t_search = median_seconds(
        lambda: bisect.bisect_left(times, high) - bisect.bisect_left(times, low), 51
    )
    t_searchsorted = median_seconds(lambda: np.searchsorted(times, [low, high]), 51)
    t_scan = median_seconds(lambda: ((times >= low) & (times < high)).sum(), 11)
    print("   time of one count (median of 51 runs; the scan of 11):")
    print(f"     two bisect_left on the NumPy array  {t_search * 1e6:10.1f} µs")
    print(f"     np.searchsorted (binary search in C) {t_searchsorted * 1e6:9.1f} µs")
    print(f"     NumPy scan of all the times (C)      {t_scan * 1e6:9.1f} µs")


if __name__ == "__main__":
    part_1_and_2()
    part_3()
    part_4()
