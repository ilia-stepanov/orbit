"""Tests for the drill "binary search without mistakes". They say when your lines in task.py are right.

Run:  uv run pytest gym/103-drill-binary-search-without-mistakes
      (add -k lower_bound, -k first_true, -k rotated or -k peak to run one group)

What the tests check:
    1. lower_bound(): the edge cases (an empty list, one value, a target smaller or bigger than
       every value, repeated values), 5,000 random small lists compared with Python's
       bisect.bisect_left(), texts (times) as well as numbers, and how many values it reads on a
       list of a million: at most 20, so a walk from the left cannot pass.
    2. The checker of the classic bugs: it catches each of the four wrong versions (these tests
       pass before you write anything, because that part of task.py is ready).
    3. first_true(): random monotone questions compared with a linear scan, how many times it
       asks the question, and the van problem compared with brute force.
    4. search_rotated(): every rotation of random lists, present and absent targets, compared with
       list.index(), and how many values it reads on a million.
    5. find_peak(): the answer is a peak, on random lists of every small size, and few reads.

Words used below:
    pytest       the tool that finds the functions whose names start with test_ and runs them;
                 a test fails when one of its assert lines is false
    assert       "this must be true": assert 2 + 2 == 4 passes, assert 2 + 2 == 5 fails
    bisect       Python's own module of binary searches, the reference here
    brute force  trying every possibility; slow but clearly right
    seed         the starting number of a random number generator: the same seed gives the same
                 "random" lists on every run, so a failure can be repeated
"""

import bisect
import math
import random

import task

# --- Helpers ---------------------------------------------------------------------------------------


class CountingList(list):
    """A list that counts how many times a value is read with values[i]. Used to check that a
    search reads about log2(n) values and not all n of them."""

    reads = 0

    def __getitem__(self, position):
        self.reads += 1
        return list.__getitem__(self, position)


def rounds_allowed(n):
    """The number of rounds a binary search needs on n values: the smallest k with 2**k > n."""
    return math.ceil(math.log2(n + 1))


# --- 1. lower_bound -------------------------------------------------------------------------------


def test_lower_bound_edge_cases():
    values = [2, 5, 5, 9]
    assert task.lower_bound([], 5) == 0, "an empty list: the target would go at position 0"
    assert task.lower_bound([7], 7) == 0
    assert task.lower_bound([7], 8) == 1, "bigger than the only value: position 1, past the end"
    assert task.lower_bound([7], 6) == 0
    assert task.lower_bound(values, 1) == 0, "smaller than every value: position 0"
    assert task.lower_bound(values, 10) == 4, "bigger than every value: len(values), not len - 1"
    assert task.lower_bound(values, 5) == 1, "repeated values: the FIRST 5 is at position 1"
    assert task.lower_bound(values, 6) == 3, "absent: where 6 would be inserted"
    assert task.lower_bound([3, 3, 3, 3], 3) == 0


def test_lower_bound_matches_bisect_on_random_lists():
    rng = random.Random(103)
    for _ in range(5_000):
        values = sorted(rng.randint(0, 9) for _ in range(rng.randint(0, 12)))
        target = rng.randint(-1, 10)
        expected = bisect.bisect_left(values, target)
        got = task.lower_bound(values, target)
        assert got == expected, (
            f"lower_bound({values}, {target}) gave {got}, bisect_left gives {expected}"
        )


def test_lower_bound_works_on_texts():
    times = [
        "2019-01-15 07:59:59",
        "2019-01-15 08:00:00",
        "2019-01-15 08:00:00",
        "2019-01-15 09:00:00",
    ]
    assert task.lower_bound(times, "2019-01-15 08:00:00") == 1
    assert task.count_between(times, "2019-01-15 08:00:00", "2019-01-15 09:00:00") == 2


def test_lower_bound_reads_about_log2_n_values():
    values = CountingList(range(0, 2_000_000, 2))  # a million even numbers
    for target in [-5, 0, 1, 777_777, 1_999_998, 1_999_999, 5_000_000]:
        expected = bisect.bisect_left(values, target)  # before counting: bisect reads values too
        values.reads = 0
        got = task.lower_bound(values, target)
        assert got == expected
        assert values.reads <= rounds_allowed(len(values)), (
            f"lower_bound read {values.reads} values of a million; a binary search reads at most 20"
        )


# --- 2. The checker catches the classic bugs (ready code: passes before you start) ----------------


def test_the_random_checker_catches_every_wrong_version():
    for wrong in task.WRONG_VERSIONS:
        assert task.smallest_failing_case(wrong) is not None, f"{wrong.__name__} was not caught"


def test_the_random_checker_accepts_the_reference():
    assert task.smallest_failing_case(task.linear_lower_bound) is None
    assert task.smallest_failing_case(bisect.bisect_left) is None


# --- 3. first_true and search on the answer -------------------------------------------------------


def test_first_true_examples():
    assert task.first_true(0, 100, lambda x: x * x >= 50) == 8
    assert task.first_true(0, 10, lambda x: False) == 10, "no x says yes: return hi"
    assert task.first_true(0, 10, lambda x: True) == 0, "every x says yes: return lo"
    assert task.first_true(5, 5, lambda x: 1 / 0) == 5, "an empty range: return hi without asking"
    assert task.first_true(-50, 50, lambda x: x >= -7) == -7, "negative numbers work too"


def test_first_true_matches_a_linear_scan_and_asks_few_times():
    rng = random.Random(7)
    for _ in range(3_000):
        lo = rng.randint(-20, 20)
        hi = lo + rng.randint(0, 40)
        turn = rng.randint(lo - 2, hi + 2)  # where the answers turn from False to True
        asked = []

        def ok(x, turn=turn, asked=asked):
            asked.append(x)
            return x >= turn

        expected = next((x for x in range(lo, hi) if x >= turn), hi)
        got = task.first_true(lo, hi, ok)
        assert got == expected, (
            f"first_true({lo}, {hi}, x >= {turn}) gave {got}, expected {expected}"
        )
        assert all(lo <= x < hi for x in asked), f"ok was asked about {asked}, outside [{lo}, {hi})"
        assert len(asked) <= rounds_allowed(hi - lo), (
            f"ok was asked {len(asked)} times for {hi - lo} numbers"
        )


def test_smallest_capacity_matches_brute_force():
    assert task.smallest_capacity([1, 2, 3, 4, 5, 6, 7, 8, 9, 10], 5) == 15  # the classic example
    assert task.smallest_capacity([3, 2, 2, 4, 1, 4], 3) == 6
    rng = random.Random(11)
    for _ in range(500):
        parcels = [rng.randint(1, 9) for _ in range(rng.randint(1, 8))]
        days = rng.randint(1, len(parcels))
        brute = next(
            c for c in range(max(parcels), sum(parcels) + 1) if task.days_needed(parcels, c) <= days
        )
        assert task.smallest_capacity(parcels, days) == brute, f"parcels {parcels}, {days} days"


def test_lowest_threshold_flags_at_most_the_limit():
    rng = random.Random(5)
    for _ in range(300):
        scores = sorted(
            rng.choice([0.1, 0.2, 0.3, 0.5, 0.8, 0.9]) for _ in range(rng.randint(1, 15))
        )
        limit = rng.randint(0, len(scores))
        good = [t for t in scores if sum(s >= t for s in scores) <= limit]
        expected = min(good) if good else None
        assert task.lowest_threshold(scores, limit) == expected, f"scores {scores}, limit {limit}"


# --- 4. search_rotated ----------------------------------------------------------------------------


def test_search_rotated_edge_cases():
    assert task.search_rotated([], 3) == -1, "an empty list holds nothing"
    assert task.search_rotated([3], 3) == 0
    assert task.search_rotated([3], 4) == -1
    assert task.search_rotated([40, 50, 10, 20, 30], 20) == 3
    assert task.search_rotated([40, 50, 10, 20, 30], 40) == 0
    assert task.search_rotated([40, 50, 10, 20, 30], 30) == 4
    assert task.search_rotated([40, 50, 10, 20, 30], 35) == -1
    assert task.search_rotated([10, 20, 30, 40, 50], 50) == 4, "not rotated at all"
    assert task.search_rotated([2, 1], 1) == 1


def test_search_rotated_matches_index_on_every_rotation():
    rng = random.Random(31)
    for _ in range(400):
        base = sorted(rng.sample(range(0, 60, 2), rng.randint(1, 12)))  # different even numbers
        for cut in range(len(base)):
            values = base[cut:] + base[:cut]
            for target in range(-1, 62):
                expected = values.index(target) if target in values else -1
                got = task.search_rotated(values, target)
                assert got == expected, (
                    f"search_rotated({values}, {target}) gave {got}, expected {expected}"
                )


def test_search_rotated_reads_few_values():
    n = 1_000_000
    values = CountingList(list(range(700_000, n)) + list(range(700_000)))
    for target in [0, 1, 699_999, 700_000, 999_999, 123_456, -3, n]:
        expected = values.index(target) if 0 <= target < n else -1  # index() does not count reads
        values.reads = 0
        assert task.search_rotated(values, target) == expected
        # a round reads values[mid], values[lo] and values[hi], some of them twice: at most 6
        assert values.reads <= 6 * rounds_allowed(n), f"read {values.reads} values of a million"


# --- 5. find_peak ---------------------------------------------------------------------------------


def is_peak(values, i):
    """True if values[i] is bigger than both neighbours (outside the list counts as -infinity)."""
    left = values[i - 1] if i > 0 else -math.inf
    right = values[i + 1] if i + 1 < len(values) else -math.inf
    return values[i] > left and values[i] > right


def test_find_peak_examples():
    assert task.find_peak([5]) == 0
    assert task.find_peak([1, 2, 3]) == 2, "rising all the way: the last item is the peak"
    assert task.find_peak([3, 2, 1]) == 0, "falling all the way: the first item is the peak"
    assert task.find_peak([1, 3, 2, 5, 4]) in (1, 3)


def test_find_peak_returns_a_peak_on_random_lists():
    rng = random.Random(162)
    for _ in range(5_000):
        n = rng.randint(1, 20)
        values = [rng.randint(0, 5)]
        while len(values) < n:  # neighbours must differ
            nxt = rng.randint(0, 5)
            if nxt != values[-1]:
                values.append(nxt)
        i = task.find_peak(values)
        assert 0 <= i < n and is_peak(values, i), f"find_peak({values}) gave {i}, not a peak"


def test_find_peak_reads_few_values():
    n = 1_000_000
    values = CountingList(list(range(n // 3)) + list(range(n - n // 3, 0, -1)))  # up, then down
    i = task.find_peak(values)
    assert is_peak(values, i)
    values.reads = 0
    task.find_peak(values)
    assert values.reads <= 2 * rounds_allowed(n), f"read {values.reads} values of a million"
