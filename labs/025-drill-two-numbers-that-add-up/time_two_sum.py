"""Time every solution of two sum and 3Sum at growing sizes, and measure their memory.

Run (from the project folder, ~/orbit):

    uv run python labs/025-drill-two-numbers-that-add-up/time_two_sum.py

It takes about a minute, prints four parts, needs no database and no graphics card, and
changes nothing. It does not use your task.py from gym/: it has its own finished versions, so
it works before you fill your gaps.

What the script does:
    1. Two sum on lists with NO answer, so that every solution must do all its work: brute force
       (two loops), one pass with a dictionary, sorting the positions and then two pointers,
       and two pointers on a list that is already sorted. Sizes from 1,000 to 1,000,000
       numbers (brute force only up to 8,000: it would take hours at a million).
    2. Memory: how much the dictionary, the sorted positions and the two pointers take for
       1,000,000 numbers (tracemalloc, the peak of new Python objects during the call).
    3. 3Sum on random lists: brute force (three loops), sorting with two pointers, and a
       set of seen numbers for each first number. Sizes from 100 to 4,000 numbers.
    4. The variants: counting pairs with a Counter or with two loops, the closest sum, and a
       stream of a million numbers.
    Every time is the median of several runs (other programs share this server).

Words used below:
    median        the middle value after sorting: of 3, 9 and 4 ms it is 4 ms, so one slow run,
                  caused by another program, does not move it
    ms, s         millisecond (a thousandth of a second), second
    brute force   trying every possibility: every pair, or every triple
    two pointers  two positions in a sorted list, one at each end, moving towards each other
    O(n), O(n²)   "big O": how the work grows with the size n. O(n): twice the input, twice the
                  time. O(n²): twice the input, four times the time. O(n³): eight times
    tracemalloc   Python's own tool that counts the memory Python's objects take
    seed          the start value of a random number generator: the same seed, the same numbers
"""

import itertools
import random
import statistics
import time
import tracemalloc
from collections import Counter


def median_ms(work, runs: int) -> float:
    """Run work() `runs` times and return the median time in milliseconds."""
    times = []
    for _ in range(runs):
        start = time.perf_counter()  # perf_counter: the most precise stopwatch Python has
        work()
        times.append((time.perf_counter() - start) * 1000)
    return statistics.median(times)


def peak_mb(work) -> float:
    """Run work() once and return the peak memory of the new Python objects it made, in MB."""
    tracemalloc.start()
    work()
    _, peak = tracemalloc.get_traced_memory()  # (now, the highest point during the call)
    tracemalloc.stop()
    return peak / 1_000_000


# --- Two sum, four ways --------------------------------------------------------------------------


def two_sum_brute(numbers, target):
    """Every pair of positions i < j. O(n²) time, O(1) memory."""
    n = len(numbers)
    for i in range(n):
        for j in range(i + 1, n):
            if numbers[i] + numbers[j] == target:
                return (i, j)
    return None


def two_sum_dict(numbers, target):
    """One pass with a dictionary of the numbers already seen. O(n) time, O(n) memory."""
    seen = {}
    for j, number in enumerate(numbers):
        if target - number in seen:
            return (seen[target - number], j)
        seen[number] = j
    return None


def two_sum_pointers(numbers, target):
    """Two pointers on a list that is ALREADY sorted. O(n) time, O(1) memory."""
    left, right = 0, len(numbers) - 1
    while left < right:
        total = numbers[left] + numbers[right]
        if total == target:
            return (left, right)
        if total < target:
            left += 1
        else:
            right -= 1
    return None


def two_sum_sort_then_pointers(numbers, target):
    """Sort the POSITIONS by their numbers, then two pointers. O(n log n) time, O(n) memory.

    Sorting the positions (not the numbers) keeps the original positions, which the question
    asks for. key=numbers.__getitem__ means "compare position p by numbers[p]".
    """
    order = sorted(range(len(numbers)), key=numbers.__getitem__)
    left, right = 0, len(order) - 1
    while left < right:
        total = numbers[order[left]] + numbers[order[right]]
        if total == target:
            return tuple(sorted((order[left], order[right])))
        if total < target:
            left += 1
        else:
            right -= 1
    return None


def no_answer_list(n: int, seed: int = 1) -> list[int]:
    """n different odd numbers in random order. Two odd numbers always make an even sum, so an
    odd target such as 3 is never reached, and every solution must do all of its work."""
    numbers = list(range(1, 2 * n, 2))
    random.Random(seed).shuffle(numbers)
    return numbers


# --- 3Sum, three ways ----------------------------------------------------------------------------


def three_sum_brute(numbers, target=0):
    """Every triple of positions, repeats removed with a set. O(n³) time."""
    found = set()
    for triple in itertools.combinations(numbers, 3):  # every triple of positions, once
        if sum(triple) == target:
            found.add(tuple(sorted(triple)))
    return sorted(found)


def three_sum_pointers(numbers, target=0):
    """Sort, then for each first number a two-pointer walk on the rest. O(n²) time."""
    nums = sorted(numbers)
    found = []
    for i in range(len(nums) - 2):
        if i > 0 and nums[i] == nums[i - 1]:
            continue  # the same first value again: skip it
        need = target - nums[i]
        left, right = i + 1, len(nums) - 1
        while left < right:
            total = nums[left] + nums[right]
            if total < need:
                left += 1
            elif total > need:
                right -= 1
            else:
                found.append((nums[i], nums[left], nums[right]))
                left += 1
                right -= 1
                while left < right and nums[left] == nums[left - 1]:
                    left += 1  # the same second value again: skip it
    return found


def three_sum_sets(numbers, target=0):
    """For each first number, one pass with a set of seen numbers (two sum with a set).
    O(n²) time, O(n) memory, and a set of results to remove repeats."""
    nums = sorted(numbers)
    found = set()
    for i in range(len(nums) - 2):
        if i > 0 and nums[i] == nums[i - 1]:
            continue
        need = target - nums[i]
        seen = set()
        for number in nums[i + 1 :]:
            if need - number in seen:
                found.add((nums[i], need - number, number))
            seen.add(number)
    return sorted(found)


# --- Variants ------------------------------------------------------------------------------------


def count_pairs_counter(numbers, target):
    """Pairs i < j with the sum target, with a Counter of the numbers seen so far. O(n)."""
    seen = Counter()
    pairs = 0
    for number in numbers:
        pairs += seen[target - number]
        seen[number] += 1
    return pairs


def count_pairs_loops(numbers, target):
    """The same with two loops. O(n²)."""
    n = len(numbers)
    return sum(numbers[i] + numbers[j] == target for i in range(n) for j in range(i + 1, n))


def closest_pair_sum(numbers, target):
    """The sum of two numbers closest to target: sort, then two pointers. O(n log n)."""
    nums = sorted(numbers)
    left, right = 0, len(nums) - 1
    best = nums[left] + nums[right]
    while left < right:
        total = nums[left] + nums[right]
        if (abs(total - target), total) < (abs(best - target), best):
            best = total
        if total == target:
            return total
        if total < target:
            left += 1
        else:
            right -= 1
    return best


def main() -> None:
    """Run the four parts and print the tables."""
    print("1. Two sum with no answer (median of 7 runs; brute force: median of 3)")
    print(f"{'n':>11} {'brute force':>12} {'dictionary':>11} {'sort+pointers':>14} {'pointers':>9}")
    for n in (1_000, 2_000, 4_000, 8_000, 10_000, 100_000, 1_000_000):
        numbers = no_answer_list(n)
        ordered = sorted(numbers)  # for the version that is given a sorted list
        # "lambda numbers=numbers: ..." is a small function without a name that remembers the
        # list of THIS size (a lambda that only names the loop's variable would see its later
        # value: harmless here, but a classic trap that ruff, the checker of our code, flags).
        brute = (
            f"{median_ms(lambda numbers=numbers: two_sum_brute(numbers, 3), 3):9.1f} ms"
            if n <= 8_000
            else ""
        )
        d = median_ms(lambda numbers=numbers: two_sum_dict(numbers, 3), 7)
        s = median_ms(lambda numbers=numbers: two_sum_sort_then_pointers(numbers, 3), 7)
        p = median_ms(lambda ordered=ordered: two_sum_pointers(ordered, 3), 7)
        print(f"{n:>11,} {brute:>12} {d:8.2f} ms {s:11.2f} ms {p:6.2f} ms")

    print("\n2. Memory for 1,000,000 numbers (peak of new Python objects)")
    numbers = no_answer_list(1_000_000)
    ordered = sorted(numbers)
    print(f"   dictionary of seen numbers      {peak_mb(lambda: two_sum_dict(numbers, 3)):7.1f} MB")
    mb = peak_mb(lambda: two_sum_sort_then_pointers(numbers, 3))
    print(f"   sorted positions + pointers     {mb:7.1f} MB")
    mb = peak_mb(lambda: two_sum_pointers(ordered, 3)) * 1_000_000
    print(f"   two pointers on a sorted list   {mb:7.0f} bytes")

    print("\n3. 3Sum on random numbers from -10,000 to 10,000, target 0 (median of 3 runs)")
    print(f"{'n':>7} {'triples':>9} {'brute force':>12} {'sort+pointers':>14} {'sets':>10}")
    for n in (100, 200, 400, 1_000, 2_000, 4_000):
        rng = random.Random(n)
        numbers = [rng.randrange(-10_000, 10_001) for _ in range(n)]
        triples = three_sum_pointers(numbers)
        brute = ""
        if n <= 400:
            assert three_sum_brute(numbers) == triples  # all three ways give the same triples
            brute = f"{median_ms(lambda numbers=numbers: three_sum_brute(numbers), 3):9.1f} ms"
        assert three_sum_sets(numbers) == triples
        p = median_ms(lambda numbers=numbers: three_sum_pointers(numbers), 3)
        s = median_ms(lambda numbers=numbers: three_sum_sets(numbers), 3)
        print(f"{n:>7,} {len(triples):>9,} {brute:>12} {p:11.1f} ms {s:7.1f} ms")

    print("\n4. Variants (median of 5 runs)")
    rng = random.Random(4)
    small = [rng.randrange(0, 1_000) for _ in range(4_000)]
    big = [rng.randrange(0, 1_000_000) for _ in range(1_000_000)]
    loops = median_ms(lambda: count_pairs_loops(small, 1_000), 5)
    counter = median_ms(lambda: count_pairs_counter(small, 1_000), 5)
    print(
        f"   count pairs, 4,000 numbers:     two loops {loops:8.1f} ms   Counter {counter:6.2f} ms"
    )
    counter = median_ms(lambda: count_pairs_counter(big, 1_000_000), 5)
    print(f"   count pairs, 1,000,000 numbers: Counter {counter:8.1f} ms")
    closest = median_ms(lambda: closest_pair_sum(big, 1_234_567), 5)
    print(f"   closest sum, 1,000,000 numbers: sort + pointers {closest:8.1f} ms")

    def stream():
        counts = Counter()
        for number in big:  # a million numbers arrive one at a time: add() each
            counts[number] += 1
        return counts

    added = median_ms(stream, 5)
    counts = stream()
    print(f"   stream: add 1,000,000 numbers   {added:8.1f} ms ({len(counts):,} different values)")

    def ask():
        for value, times in counts.items():  # has_pair(): walk the different values once
            partner = -1 - value  # the target -1 is never reached: all numbers are 0 or more,
            if partner in counts and (partner != value or times >= 2):
                return True
        return False  # so the walk goes through every different value (the worst case)

    print(f"   stream: one has_pair() question {median_ms(ask, 5):8.1f} ms")


if __name__ == "__main__":
    main()
