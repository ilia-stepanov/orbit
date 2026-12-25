"""Tests for your task of 'How fast is your code?'. Run: uv run pytest gym/024-how-fast-is-your-code

What the tests check:
    1. repeats_with_set() finds the same ids as the slow two loops, on hand-made lists and on
       2,000 random ids, and handles 200,000 ids in well under a second (the two loops would
       take about 20 minutes there).
    2. median_seconds() makes one untimed warm-up call, times the rest with the clock it is
       given, and returns their median. A fake clock makes the times exact.
    3. exponent_from_two() reads 2 for "10 times more, 100 times longer" and 1 for "10 times
       more, 10 times longer".
    4. slope_on_log_log() gives the same slope as numpy.polyfit, NumPy's ready-made fit of the
       best straight line.

Words used below:
    pytest   the tool that finds the functions whose names start with test_ and runs them; a
             test fails when one of its assert lines is false
    assert   "this must be true": assert 2 + 2 == 4 passes, assert 2 + 2 == 5 fails
    approx   pytest.approx(x): equal to x up to a tiny rounding difference
"""

import math
import random
import time

import numpy as np
import pytest
from task import (
    exponent_from_two,
    make_ids,
    median_seconds,
    repeats_two_loops,
    repeats_with_set,
    slope_on_log_log,
)

# --- gap 1: the search with a set -----------------------------------------------------------


@pytest.mark.parametrize(
    ("ids", "expected"),
    [
        (["a", "b", "a", "c", "b", "a"], {"a", "b"}),
        (["x", "x"], {"x"}),
        (["a", "b", "c"], set()),
        ([], set()),
    ],
)
def test_set_search_on_small_lists(ids, expected):
    assert repeats_with_set(ids) == expected, f"for {ids}"


def test_set_search_agrees_with_two_loops():
    rng = random.Random(3)
    ids = [f"c{rng.randrange(1_500):04d}" for _ in range(2_000)]  # many repeats
    expected = repeats_two_loops(ids)
    assert len(expected) > 300
    assert repeats_with_set(ids) == expected


def test_set_search_is_fast_on_200_000_ids():
    ids = make_ids(200_000)
    start = time.perf_counter()
    answer = repeats_with_set(ids)
    seconds = time.perf_counter() - start
    assert len(answer) > 6_000, "200,000 made-up orders have about 6,700 returning customers"
    assert seconds < 1.0, f"took {seconds:.2f} s: is there a loop inside the loop?"


# --- gap 2: timing --------------------------------------------------------------------------


class FakeClock:
    """A clock that moves only when the fake work says so: each call takes the next duration."""

    def __init__(self, durations):
        self.time = 0.0
        self.durations = list(durations)
        self.calls = 0

    def now(self) -> float:
        return self.time

    def work(self, items) -> None:
        self.time += self.durations[self.calls]
        self.calls += 1


def test_median_seconds_warms_up_and_takes_the_median():
    clock = FakeClock([9.0, 1.0, 2.0, 100.0, 3.0, 4.0])  # the warm-up first, then 5 calls
    result = median_seconds(clock.work, None, repeats=5, clock=clock.now)
    assert clock.calls == 6, f"func was called {clock.calls} times: 1 warm-up + 5 timed"
    assert result == pytest.approx(3.0), (
        f"got {result}: the median of 1, 2, 100, 3, 4 is 3 (the warm-up's 9 is not counted, "
        "and the slow 100 does not move the median)"
    )


def test_median_seconds_with_the_real_clock():
    result = median_seconds(time.sleep, 0.01, repeats=3)
    assert 0.009 < result < 0.1, f"time.sleep(0.01) measured as {result} s"


# --- gaps 3 and 4: the exponent -------------------------------------------------------------


def test_exponent_from_two():
    assert exponent_from_two(1_000, 0.02, 10_000, 2.0) == pytest.approx(2.0)
    assert exponent_from_two(1_000, 0.001, 10_000, 0.01) == pytest.approx(1.0)
    assert exponent_from_two(1_000, 0.001, 4_000, 0.016) == pytest.approx(2.0)


def test_slope_matches_numpy_polyfit():
    sizes = [1_000, 3_000, 10_000, 30_000, 100_000]
    rng = random.Random(5)
    times = [3e-9 * n**1.9 * rng.uniform(0.8, 1.25) for n in sizes]  # noisy n to the 1.9
    slope, _ = np.polyfit(np.log(sizes), np.log(times), 1)
    assert slope_on_log_log(sizes, times) == pytest.approx(slope)


def test_slope_through_two_points_is_the_exponent_from_two():
    k = slope_on_log_log([1_000, 10_000], [0.0206, 2.85])
    assert k == pytest.approx(math.log(2.85 / 0.0206) / math.log(10))
