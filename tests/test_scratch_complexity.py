"""Tests for scratch.complexity, the timing and growth tools of 'How fast is your code?'.

The references:
    - numpy.polyfit (NumPy's least-squares fit of a polynomial) draws the best straight line
      through the points (log n, log t); its slope must equal our fit_power_law().k.
    - Python's timeit module: with the same fake clock, timeit.Timer.repeat() and our
      time_call() must measure exactly the same times, and timeit's autorange() and our
      auto_number() must choose the same number of calls.
    - tracemalloc and the known size of a bytearray for peak_memory().
    - collections.Counter (counting every value) for the three searches for repeated values.
No test needs a database, a graphics card or a model, and none depends on the real speed of
the server: the timing tests use a fake clock.
"""

import math
import random
import timeit
from collections import Counter

import numpy as np
import pytest

from scratch.complexity.measure import (
    PowerLaw,
    auto_number,
    exponent_from_two,
    fit_power_law,
    peak_memory,
    read_exponent,
    time_call,
)
from scratch.complexity.repeats import repeats_by_sorting, repeats_two_loops, repeats_with_set


class FakeClock:
    """A clock that moves only when the work under test says so.

    now() returns the current fake time; work() moves it forward by the next duration of a
    list (in seconds), as if the call had taken that long. So a test knows exactly which
    times a timer should see.
    """

    def __init__(self, durations):
        self.time = 0.0
        self.durations = list(durations)
        self.calls = 0

    def now(self) -> float:
        return self.time

    def work(self) -> None:
        self.time += self.durations[self.calls]
        self.calls += 1


# --- the searches ---------------------------------------------------------------------------


def counter_reference(items) -> set:
    """The values that Counter counts more than once: the reference answer."""
    return {value for value, count in Counter(items).items() if count > 1}


@pytest.mark.parametrize(
    "items",
    [
        [],
        ["a"],
        ["a", "b", "c"],
        ["a", "b", "a"],
        ["a", "a", "a", "b", "b"],
        [3, 1, 3, 2, 1, 3],
    ],
)
def test_three_searches_agree_with_counter_on_small_cases(items):
    expected = counter_reference(items)
    assert repeats_two_loops(items) == expected
    assert repeats_by_sorting(items) == expected
    assert repeats_with_set(items) == expected


def test_three_searches_agree_with_counter_on_random_ids():
    rng = random.Random(7)
    ids = [f"{rng.randrange(400):04d}" for _ in range(600)]  # many repeats
    expected = counter_reference(ids)
    assert len(expected) > 100
    assert repeats_two_loops(ids) == expected
    assert repeats_by_sorting(ids) == expected
    assert repeats_with_set(ids) == expected


def test_searches_do_not_change_the_input():
    ids = ["b", "a", "b"]
    repeats_by_sorting(ids)
    repeats_with_set(ids)
    assert ids == ["b", "a", "b"]


# --- the growth exponent --------------------------------------------------------------------


def test_exponent_from_two_reads_quadratic_and_linear():
    assert exponent_from_two(1_000, 0.02, 10_000, 2.0) == pytest.approx(2.0)
    assert exponent_from_two(1_000, 0.001, 10_000, 0.01) == pytest.approx(1.0)
    assert exponent_from_two(1_000, 0.5, 4_000, 0.5) == pytest.approx(0.0)


def test_fit_power_law_matches_numpy_polyfit():
    rng = random.Random(1)
    sizes = [1_000, 3_000, 10_000, 30_000, 100_000]
    times = [2e-9 * n**1.9 * rng.uniform(0.8, 1.25) for n in sizes]  # noisy n^1.9
    ours = fit_power_law(sizes, times)
    slope, intercept = np.polyfit(np.log(sizes), np.log(times), 1)
    assert ours.k == pytest.approx(slope, rel=1e-12)
    assert ours.c == pytest.approx(math.exp(intercept), rel=1e-9)


def test_fit_power_law_on_two_points_equals_exponent_from_two():
    fit = fit_power_law([1_000, 10_000], [0.0206, 2.85])
    assert fit.k == pytest.approx(exponent_from_two(1_000, 0.0206, 10_000, 2.85))
    assert fit.predict(1_000) == pytest.approx(0.0206)
    assert fit.predict(10_000) == pytest.approx(2.85)


def test_fit_power_law_recovers_an_exact_law_and_predicts():
    law = PowerLaw(k=2.0, c=3e-8)
    sizes = [100, 1_000, 10_000]
    fit = fit_power_law(sizes, [law.predict(n) for n in sizes])
    assert fit.k == pytest.approx(2.0)
    assert fit.predict(100_000) == pytest.approx(law.predict(100_000))


def test_fit_power_law_needs_two_points():
    with pytest.raises(ValueError):
        fit_power_law([1_000], [0.1])


@pytest.mark.parametrize(
    ("k", "word"),
    [
        (0.05, "constant"),
        (0.94, "linear"),
        (1.17, "linear"),
        (1.92, "quadratic"),
        (2.14, "quadratic"),
        (2.9, "cubic"),
    ],
)
def test_read_exponent(k, word):
    assert word in read_exponent(k)


# --- timing ---------------------------------------------------------------------------------


def test_time_call_measures_what_timeit_measures_with_the_same_clock():
    durations = [0.5, 0.010, 0.012, 0.011, 0.300, 0.010, 0.013, 0.011]  # warm-up first
    ours_clock = FakeClock(durations)
    ours = time_call(ours_clock.work, repeats=7, number=1, warmup=1, clock=ours_clock.now)

    ref_clock = FakeClock(durations)
    ref_clock.work()  # timeit has no warm-up: do it by hand
    ref = timeit.Timer(ref_clock.work, timer=ref_clock.now).repeat(repeat=7, number=1)

    assert list(ours.seconds) == pytest.approx(ref)
    assert ours.median == pytest.approx(0.011)  # the slow 0.300 does not move the median
    assert ours.best == pytest.approx(0.010)
    assert ours.worst == pytest.approx(0.300)
    assert 0.5 not in ours.seconds  # the warm-up was not timed


def test_time_call_divides_by_number_like_timeit_totals():
    durations = [0.001] * (1 + 3 * 4)
    ours_clock = FakeClock(durations)
    ours = time_call(ours_clock.work, repeats=3, number=4, clock=ours_clock.now)
    ref_clock = FakeClock(durations[1:])
    ref = timeit.Timer(ref_clock.work, timer=ref_clock.now).repeat(repeat=3, number=4)
    assert [s * 4 for s in ours.seconds] == pytest.approx(ref)  # timeit gives totals


def test_auto_number_chooses_what_timeit_autorange_chooses():
    for per_call in (0.3, 0.07, 0.003, 0.00004):
        ours_clock = FakeClock([per_call] * 100_000)
        ref_clock = FakeClock([per_call] * 100_000)
        ours = auto_number(ours_clock.work, clock=ours_clock.now)
        ref, _ = timeit.Timer(ref_clock.work, timer=ref_clock.now).autorange()
        assert ours == ref


def test_time_call_restores_the_garbage_collector():
    import gc

    assert gc.isenabled()
    time_call(lambda: None, repeats=2)
    assert gc.isenabled()


def test_time_call_with_the_real_clock_agrees_with_timeit():
    data = list(range(20_000))
    ours = time_call(sum, data, repeats=7, number=20)
    ref = [t / 20 for t in timeit.repeat(lambda: sum(data), number=20, repeat=7)]
    # a shared server is noisy: only the order of magnitude must agree
    assert 0.2 < ours.median / min(ref) < 5


# --- memory ---------------------------------------------------------------------------------


def test_peak_memory_sees_a_temporary_buffer():
    def make_and_drop():
        buffer = bytearray(1_000_000)  # one million bytes, freed before the function returns
        del buffer

    peak = peak_memory(make_and_drop)
    assert 1_000_000 <= peak < 1_100_000


def test_peak_memory_grows_with_the_set_and_not_with_the_two_loops():
    small = [f"{i:032x}" for i in range(1_000)]
    large = [f"{i:032x}" for i in range(4_000)]
    set_small, set_large = (
        peak_memory(repeats_with_set, small),
        peak_memory(repeats_with_set, large),
    )
    loops_small = peak_memory(repeats_two_loops, small[:300])
    loops_large = peak_memory(repeats_two_loops, small[:1_000])
    assert set_large > 3 * set_small  # O(n): the set of seen ids
    assert loops_large < 2_000 and loops_small < 2_000  # O(1): a few small objects
