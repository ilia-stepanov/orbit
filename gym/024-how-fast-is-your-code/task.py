"""Your task for 'How fast is your code?': write the fast search, time it properly, read the growth.

Fill in the four places marked "# YOUR CODE". Each needs one to six lines. Then run, from the
project folder (~/orbit):

    uv run pytest gym/024-how-fast-is-your-code

The tests say which function is still wrong. When all of them pass, time your own code:

    uv run python gym/024-how-fast-is-your-code/task.py

That takes about 15 seconds. The solution is at the end of the iteration page, under
"Answers: practice". The finished version is in src/scratch/complexity/.

What this file does:
    1. make_ids() makes up customer ids, one per order, some customers ordering twice (given).
    2. repeats_two_loops() finds the customers who ordered more than once by comparing every
       pair of orders: the slow way (given).
    3. repeats_with_set() finds the same customers in one pass with a set.        (gap 1)
    4. median_seconds() times a function properly: one warm-up call, then several timed
       calls, and the median of their times.                                      (gap 2)
    5. exponent_from_two() reads from two sizes and their times how fast the time grows. (gap 3)
    6. slope_on_log_log() does the same from many sizes: the slope of the best straight line
       through the points on a log-log scale.                                    (gap 4)
    7. main() times both searches on 1,000, 10,000 and 100,000 orders with your functions,
       and prints the growth (given).

Words used below:
    set           Python's hash table of keys without values: "x in seen" takes about the same
                  time for 10 keys or 10 million, on average
    median        the middle value after sorting: of 3, 9 and 4 ms it is 4 ms
    warm-up       an untimed first call that pays one-time costs, so the timed calls are alike
    exponent k    in "time = c times n to the power k": k = 1 linear (10 times the orders, 10
                  times the time), k = 2 quadratic (10 times the orders, 100 times the time)
    log           math.log(x), the natural logarithm: the power to which e (2.718...) must be
                  raised to give x. Any base works for k, as long as both logs use the same one.
    log-log scale a chart whose two axes are log(n) and log(time); there, time = c * n**k is a
                  straight line whose slope is k
"""

import math
import random
import statistics
import time


def make_ids(n: int, seed: int = 24) -> list[str]:
    """Made-up customer ids for n orders; about 3.4% of the orders are by a customer seen before.

    In:  the number of orders, the seed (the same seed always gives the same ids).
    Out: a list of n ids of 32 hexadecimal characters, like the shop's customer_unique_id.
    """
    rng = random.Random(seed)
    people = n - round(n * 0.034)  # different customers: as in the shop, 96,096 for 99,441
    ids = [f"{rng.getrandbits(128):032x}" for _ in range(people)]
    ids += [rng.choice(ids) for _ in range(n - people)]  # orders by returning customers
    rng.shuffle(ids)
    return ids


def repeats_two_loops(ids: list[str]) -> set[str]:
    """The ids that appear more than once, by comparing every pair of positions: O(n^2) time.

    In:  a list of ids.  Out: the set of ids that appear at least twice.
    For n ids it makes n * (n - 1) / 2 comparisons: 499,500 for 1,000 ids, about 50 million
    for 10,000, about 5 billion for 100,000.
    """
    repeated = set()
    for i in range(len(ids)):
        for j in range(i + 1, len(ids)):  # every later position
            if ids[i] == ids[j]:
                repeated.add(ids[i])
    return repeated


def repeats_with_set(ids: list[str]) -> set[str]:
    """The ids that appear more than once, in one pass: O(n) time on average, O(n) memory.

    In:  a list of ids.  Out: the set of ids that appear at least twice.
    Example: ["a", "b", "a", "c", "b", "a"] -> {"a", "b"}
    """
    repeated = set()  # the ids met a second time (or more)
    # YOUR CODE (gap 1, about 6 lines): make an empty set `seen` (every id met so far). Then
    # go through the ids once: if an id is already in `seen`, add it to `repeated`;
    # otherwise add it to `seen`.

    return repeated


def median_seconds(func, items, repeats: int = 5, clock=time.perf_counter) -> float:
    """The median time, in seconds, of func(items), after one untimed warm-up call.

    In:  the function, its input, how many timed calls, and the clock (a function that gives
         the time now in seconds; time.perf_counter is Python's most precise stopwatch; the
         tests give a fake one).
    Out: the median of the `repeats` timed calls.
    """
    times = []  # the time of each timed call, in seconds
    # YOUR CODE (gap 2, about 5 lines): call func(items) once without timing it (the
    # warm-up). Then, `repeats` times: read clock(), call func(items), read clock() again,
    # and append the difference to `times`.

    return statistics.median(times)  # fails with "no median for empty data" until you do


def exponent_from_two(n1: float, t1: float, n2: float, t2: float) -> float:
    """The exponent k of "time grows like n to the power k", from two sizes and their times.

    In:  size n1 took t1 seconds, size n2 took t2 seconds.
    Out: k such that t2 / t1 = (n2 / n1) ** k.
    Example: 1,000 -> 0.02 s and 10,000 -> 2.0 s: 100 times longer for 10 times more, k = 2.
    """
    # YOUR CODE (gap 3, 1 line): solve t2 / t1 = (n2 / n1) ** k for k with math.log.
    return 0.0


def slope_on_log_log(sizes: list[float], times: list[float]) -> float:
    """The exponent k from many sizes: the slope of the best straight line through the points
    (log n, log t), the line with the smallest sum of squared vertical distances.

    In:  the sizes and the time measured for each.  Out: the slope k.
    Formula (read: "the sum over all points of ..."):
        k = sum((x - mean_x) * (y - mean_y)) / sum((x - mean_x) ** 2)
    """
    # YOUR CODE (gap 4, about 6 lines): the points of the log-log scale are
    # xs = [math.log(n) for n in sizes] and ys = [math.log(t) for t in times]. Compute them,
    # then mean_x and mean_y (the averages: sum(xs) / len(xs)), then the two sums of the
    # formula. Return the first sum divided by the second. zip(xs, ys) gives the pairs (x, y).
    return 0.0


def main() -> None:
    """Time both searches with your functions and print how their time grows."""
    print("Which customers ordered more than once? (median of the timed calls)")
    times = {"two loops": {}, "a set": {}}
    for n in (1_000, 10_000, 100_000):
        ids = make_ids(n)
        times["a set"][n] = median_seconds(repeats_with_set, ids, repeats=7)
        line = f"  {n:>7,} orders   a set {times['a set'][n] * 1000:9.3f} ms"
        if n <= 10_000:  # at 100,000 the two loops would take minutes
            times["two loops"][n] = median_seconds(repeats_two_loops, ids, repeats=3)
            line += f"   two loops {times['two loops'][n] * 1000:9.1f} ms"
        print(line)
    for way, by_size in times.items():
        sizes = sorted(by_size)
        k = slope_on_log_log(sizes, [by_size[n] for n in sizes])
        step = exponent_from_two(1_000, by_size[1_000], 10_000, by_size[10_000])
        print(
            f"{way}: k from 1,000 to 10,000 = {step:.2f}; best line through all sizes k = {k:.2f}"
        )
    # predict the two loops at 100,000 orders from 10,000: time grows by 10 ** k
    k = exponent_from_two(1_000, times["two loops"][1_000], 10_000, times["two loops"][10_000])
    predicted = times["two loops"][10_000] * math.pow(10, k)  # 10 to the power k
    print(f"two loops, predicted for 100,000 orders: {predicted:,.0f} s")


if __name__ == "__main__":
    main()
