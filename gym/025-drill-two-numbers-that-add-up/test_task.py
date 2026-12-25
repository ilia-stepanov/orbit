"""Tests for the drill "two numbers that add up". They say when your lines in task.py are right.

Run:  uv run pytest gym/025-drill-two-numbers-that-add-up

What the tests check:
    1. Your test cases (MY_CASES): every expected answer is right, there are at least seven
       cases, and they catch each of six broken versions of two sum written below. A broken
       version is "caught" when at least one of your cases gets a wrong answer from it, or makes
       it crash.
    2. two_sum_sorted(): a right pair or None, on hand-made lists and on 2,000 random sorted
       lists compared with brute force; and almost no extra memory on 200,000 numbers.
    3. three_sum(): the same triples as brute force on 300 random small lists, no triple twice,
       and fast enough on 1,500 numbers (brute force would try about 560 million triples there).
    4. count_pairs(), closest_pair_sum() and PairStream: the same answers as brute force.

Words used below:
    pytest       the tool that finds the functions whose names start with test_ and runs them;
                 a test fails when one of its assert lines is false
    assert       "this must be true": assert 2 + 2 == 4 passes, assert 2 + 2 == 5 fails
    brute force  trying every possibility; slow but clearly right, so it is the reference here
    tracemalloc  Python's own tool that counts the memory Python's objects take
"""

import itertools
import random
import time
import tracemalloc
from collections import Counter

import task

# --- Helpers: the slow and obviously right answers ------------------------------------------------


def brute_has_pair(numbers, target):
    """True if two different positions add up to target (every pair is tried)."""
    return any(a + b == target for a, b in itertools.combinations(numbers, 2))


def is_right(numbers, target, has_pair, answer):
    """True if `answer` is a right answer of two sum for this case."""
    if not has_pair:
        return answer is None
    if not isinstance(answer, tuple) or len(answer) != 2:
        return False
    i, j = answer
    return 0 <= i < j < len(numbers) and numbers[i] + numbers[j] == target


def check_pair(numbers, target, answer):
    """assert that answer is right for this list and target (None only when no pair exists)."""
    has_pair = brute_has_pair(numbers, target)
    assert is_right(numbers, target, has_pair, answer), (
        f"numbers={numbers}, target={target}: got {answer}, "
        + ("but a pair exists" if has_pair else "but no pair exists, expected None")
    )


# --- 1. Six broken versions of two sum: your cases must catch each of them -----------------------
# Each one is right on ordinary lists and wrong on one kind of edge case.


def reads_first_item(numbers, target):
    """Starts the dictionary with numbers[0]: crashes (IndexError) on an empty list."""
    seen = {numbers[0]: 0}
    for j in range(1, len(numbers)):
        partner = target - numbers[j]
        if partner in seen:
            return (seen[partner], j)
        seen[numbers[j]] = j
    return None


def uses_itself(numbers, target):
    """Stores the number BEFORE looking for its partner: one 5 "pairs" with itself for 10."""
    seen = {}
    for j, number in enumerate(numbers):
        seen[number] = j
        if target - number in seen:
            return (seen[target - number], j)
    return None


def skips_equal_values(numbers, target):
    """Forbids a partner with the same VALUE (instead of the same position): misses [5, 5]."""
    position = {number: j for j, number in enumerate(numbers)}
    for i, number in enumerate(numbers):
        partner = target - number
        if partner != number and partner in position:
            j = position[partner]
            return (min(i, j), max(i, j))
    return None


def forgets_position_zero(numbers, target):
    """Writes `if seen.get(partner):`, but position 0 counts as False in Python."""
    seen = {}
    for j, number in enumerate(numbers):
        if seen.get(target - number):
            return (seen[target - number], j)
        seen[number] = j
    return None


def assumes_positive(numbers, target):
    """Skips every number bigger than target, as if no number could be negative."""
    seen = {}
    for j, number in enumerate(numbers):
        if number > target:
            continue
        if target - number in seen:
            return (seen[target - number], j)
        seen[number] = j
    return None


def misses_last(numbers, target):
    """Off by one: the loop stops before the last number."""
    for i in range(len(numbers)):
        for j in range(i + 1, len(numbers) - 1):
            if numbers[i] + numbers[j] == target:
                return (i, j)
    return None


BROKEN = [
    (reads_first_item, "an empty list"),
    (uses_itself, "one number that would need itself, such as [5] with target 10"),
    (skips_equal_values, "the same value twice, such as [5, 5] with target 10"),
    (forgets_position_zero, "a pair that uses the number at position 0"),
    (assumes_positive, "a pair with a negative number, such as [-3, 8] with target 5"),
    (misses_last, "a pair that needs the last number of the list"),
]


def catches(broken, cases):
    """True if at least one case gets a wrong answer from `broken`, or makes it crash."""
    for numbers, target, has_pair in cases:
        try:
            answer = broken(list(numbers), target)
        except (IndexError, KeyError, TypeError, ValueError):  # a crash is a failed test too
            return True
        if not is_right(numbers, target, has_pair, answer):
            return True
    return False


def test_my_cases_expected_answers_are_right():
    assert len(task.MY_CASES) >= 7, "write at least six cases of your own below the example"
    for numbers, target, has_pair in task.MY_CASES:
        right = brute_has_pair(numbers, target)
        assert has_pair == right, f"case ({numbers}, {target}): has_pair should be {right}"
    flags = {has_pair for _, _, has_pair in task.MY_CASES}
    assert flags == {True, False}, "write cases with a pair and cases without one"


def test_my_cases_pass_on_the_right_versions():
    # A good test passes on right code: the two ready versions get every case right.
    for numbers, target, has_pair in task.MY_CASES:
        assert is_right(numbers, target, has_pair, task.two_sum(numbers, target))
        assert is_right(numbers, target, has_pair, task.two_sum_brute(numbers, target))


def test_my_cases_catch_every_broken_version():
    missed = [hint for broken, hint in BROKEN if not catches(broken, task.MY_CASES)]
    assert not missed, "your cases do not catch the versions that break on: " + "; ".join(missed)


# --- 2. two_sum_sorted ---------------------------------------------------------------------------


def test_two_sum_sorted_examples():
    assert task.two_sum_sorted([1, 3, 4, 6, 9], 10) == (0, 4)
    check_pair([1, 3, 4, 6, 9], 7, task.two_sum_sorted([1, 3, 4, 6, 9], 7))
    check_pair([-5, -2, 0, 3, 8], -2, task.two_sum_sorted([-5, -2, 0, 3, 8], -2))
    check_pair([5, 5], 10, task.two_sum_sorted([5, 5], 10))
    assert task.two_sum_sorted([], 10) is None
    assert task.two_sum_sorted([5], 10) is None
    assert task.two_sum_sorted([1, 2, 3], 100) is None


def test_two_sum_sorted_random():
    rng = random.Random(7)
    for _ in range(2000):
        numbers = sorted(rng.randrange(-20, 21) for _ in range(rng.randrange(0, 12)))
        target = rng.randrange(-40, 41)
        check_pair(numbers, target, task.two_sum_sorted(numbers, target))


def test_two_sum_sorted_uses_almost_no_memory():
    # 200,000 odd numbers never add up to an odd target: the walk crosses the whole list.
    # A dictionary or a sorted copy of them would take several megabytes; two pointers take
    # a few bytes. tracemalloc measures the peak memory of new objects during the call.
    numbers = list(range(1, 400_000, 2))
    tracemalloc.start()
    answer = task.two_sum_sorted(numbers, 99_999)
    _, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    assert answer is None
    assert peak < 100_000, f"used {peak:,} bytes: no dictionary, set or copy, only two positions"


# --- 3. three_sum --------------------------------------------------------------------------------


def brute_three_sum(numbers, target=0):
    """Every triple of positions, values sorted inside each triple, repeats removed."""
    triples = {tuple(sorted(t)) for t in itertools.combinations(numbers, 3) if sum(t) == target}
    return sorted(triples)


def test_three_sum_example():
    assert task.three_sum([-1, 0, 1, 2, -1, -4]) == [(-1, -1, 2), (-1, 0, 1)]
    assert task.three_sum([0, 0, 0, 0]) == [(0, 0, 0)]  # four zeros, one triple of values
    assert task.three_sum([0, 0]) == []
    assert task.three_sum([]) == []
    assert task.three_sum([1, 2, 3, 4], 9) == [(2, 3, 4)]  # a target other than 0


def test_three_sum_does_not_change_the_input():
    numbers = [3, -1, 2, -2, 0]
    task.three_sum(numbers)
    assert numbers == [3, -1, 2, -2, 0]


def test_three_sum_random():
    rng = random.Random(3)
    for _ in range(300):
        numbers = [rng.randrange(-8, 9) for _ in range(rng.randrange(0, 14))]
        target = rng.randrange(-4, 5)
        assert task.three_sum(numbers, target) == brute_three_sum(numbers, target), (
            f"three_sum({numbers}, {target})"
        )


def test_three_sum_is_fast():
    rng = random.Random(11)
    numbers = [rng.randrange(-3000, 3001) for _ in range(1500)]
    start = time.perf_counter()
    result = task.three_sum(numbers)
    seconds = time.perf_counter() - start
    assert len(result) == len(set(result)), "a triple appears twice"
    assert all(a + b + c == 0 and a <= b <= c for a, b, c in result)
    assert len(result) > 1000  # this list has many triples (the walk must find them all)
    assert seconds < 3.0, f"took {seconds:.1f} s: sort once and walk two pointers, O(n²)"


# --- 4. Variants ---------------------------------------------------------------------------------


def test_count_pairs():
    assert task.count_pairs([5, 5, 5], 10) == 3
    assert task.count_pairs([1, 9, 1, 9], 10) == 4
    assert task.count_pairs([], 10) == 0
    assert task.count_pairs([5], 10) == 0
    rng = random.Random(5)
    for _ in range(300):
        numbers = [rng.randrange(-6, 7) for _ in range(rng.randrange(0, 15))]
        target = rng.randrange(-6, 7)
        expected = sum(a + b == target for a, b in itertools.combinations(numbers, 2))
        assert task.count_pairs(numbers, target) == expected, f"count_pairs({numbers}, {target})"


def test_count_pairs_is_fast():
    numbers = [7] * 20_000  # every pair adds up to 14: 20,000 × 19,999 / 2 pairs
    start = time.perf_counter()
    assert task.count_pairs(numbers, 14) == 20_000 * 19_999 // 2
    assert time.perf_counter() - start < 1.0, "too slow: count with a Counter, not two loops"


def test_closest_pair_sum():
    assert task.closest_pair_sum([1, 4, 9, 12], 15) == 16
    assert task.closest_pair_sum([5], 3) is None
    rng = random.Random(9)
    for _ in range(300):
        numbers = [rng.randrange(-30, 31) for _ in range(rng.randrange(2, 10))]
        target = rng.randrange(-60, 61)
        sums = [a + b for a, b in itertools.combinations(numbers, 2)]
        expected = min(sums, key=lambda s: (abs(s - target), s))
        assert task.closest_pair_sum(numbers, target) == expected


def test_pair_stream():
    stream = task.PairStream()
    assert not stream.has_pair(10)
    stream.add(5)
    assert not stream.has_pair(10)  # one 5 cannot be used twice
    stream.add(5)
    assert stream.has_pair(10)
    stream.add(-3)
    assert stream.has_pair(2) and not stream.has_pair(4)
    assert stream.counts == Counter({5: 2, -3: 1})
