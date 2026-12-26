"""Tests for scratch.numbers.randomness, the seeds and spreads of 'Randomness you can repeat'.

The references:
    - NumPy: np.mean, np.var and np.std, with ddof=0 (divide by n) and ddof=1 (divide by n - 1).
    - Python's statistics module: pvariance and pstdev (population), variance and stdev (sample).
    - Python's random module and NumPy's generators, for the helpers of repeatable runs.
The toy generator has no library to compare with: it is checked against its formula, the worked
example of the page, and the facts the page states about it.
No test needs a graphics card, a model or a database.
"""

import random
import statistics

import numpy as np
import pytest

from scratch.numbers.randomness import (
    ToyGenerator,
    mean,
    seed_everything,
    spawn_generators,
    standard_deviation,
    summarize,
    variance,
)

PAGE_SCORES = [2, 4, 4, 4, 5, 5, 7, 9]  # the worked example of the page


@pytest.fixture
def samples():
    """Five lists of random numbers of different sizes and scales (always the same: seed 56)."""
    rng = np.random.default_rng(56)
    return [
        rng.normal(loc=10 * i, scale=i + 1, size=size)
        for i, size in enumerate([2, 3, 10, 101, 5000])
    ]


# --- the worked example of the page ----------------------------------------------------------


def test_page_example():
    assert mean(PAGE_SCORES) == 5.0
    assert variance(PAGE_SCORES) == 4.0  # 32 / 8
    assert variance(PAGE_SCORES, ddof=1) == pytest.approx(32 / 7)
    assert standard_deviation(PAGE_SCORES) == 2.0
    assert standard_deviation(PAGE_SCORES, ddof=1) == pytest.approx((32 / 7) ** 0.5)


# --- against NumPy and the statistics module -------------------------------------------------


def test_mean_agrees_with_numpy_and_statistics(samples):
    for values in samples:
        assert mean(values) == pytest.approx(np.mean(values))
        assert mean(values) == pytest.approx(statistics.fmean(values))


@pytest.mark.parametrize("ddof", [0, 1])
def test_variance_and_std_agree_with_numpy(samples, ddof):
    for values in samples:
        assert variance(values, ddof=ddof) == pytest.approx(np.var(values, ddof=ddof))
        assert standard_deviation(values, ddof=ddof) == pytest.approx(np.std(values, ddof=ddof))


def test_variance_and_std_agree_with_statistics(samples):
    for values in samples:
        data = values.tolist()
        assert variance(values) == pytest.approx(statistics.pvariance(data))
        assert variance(values, ddof=1) == pytest.approx(statistics.variance(data))
        assert standard_deviation(values) == pytest.approx(statistics.pstdev(data))
        assert standard_deviation(values, ddof=1) == pytest.approx(statistics.stdev(data))


def test_sample_variance_is_the_population_variance_times_n_over_n_minus_1(samples):
    for values in samples:
        n = len(values)
        assert variance(values, ddof=1) == pytest.approx(variance(values) * n / (n - 1))


def test_shifting_changes_the_mean_but_not_the_spread(samples):
    values = samples[3]
    assert mean(values + 100) == pytest.approx(mean(values) + 100)
    assert variance(values + 100) == pytest.approx(variance(values))
    assert standard_deviation(values * 3) == pytest.approx(3 * standard_deviation(values))


def test_two_pass_variance_keeps_its_digits_on_large_numbers():
    # Four numbers near one billion: the one-pass shortcut mean(x**2) - mean(x)**2 loses the
    # answer in rounding, the two-pass formula does not.
    values = np.array([1e9 + 4, 1e9 + 7, 1e9 + 13, 1e9 + 16])
    assert variance(values) == pytest.approx(22.5)
    assert variance(values) == pytest.approx(np.var(values))
    shortcut = np.mean(values**2) - np.mean(values) ** 2  # on this server: -128.0
    assert shortcut != pytest.approx(22.5), "the one-pass shortcut loses its digits here"


def test_a_constant_list_has_no_spread():
    assert variance([3, 3, 3]) == 0.0 and standard_deviation([3, 3, 3], ddof=1) == 0.0


def test_too_few_numbers_raise():
    with pytest.raises(ValueError):
        mean([])
    with pytest.raises(ValueError):
        variance([5.0], ddof=1)  # one number has no sample spread: n - 1 = 0


def test_summarize():
    summary = summarize([74, 76, 79])
    assert summary["n"] == 3 and summary["min"] == 74 and summary["max"] == 79
    assert summary["mean"] == pytest.approx(np.mean([74, 76, 79]))
    assert summary["std"] == pytest.approx(np.std([74, 76, 79], ddof=1))


def test_n_minus_1_is_right_on_average():
    # Draw 200,000 samples of 3 dice rolls. The true variance of one die is 35/12 = 2.9167.
    # The sample formula averages to it; the population formula to 2/3 of it.
    rolls = np.random.default_rng(12).integers(1, 7, size=(200_000, 3))
    assert np.mean(np.var(rolls, axis=1, ddof=1)) == pytest.approx(35 / 12, rel=0.01)
    assert np.mean(np.var(rolls, axis=1, ddof=0)) == pytest.approx(35 / 12 * 2 / 3, rel=0.01)
    # and our function on one of these samples agrees with NumPy's
    assert variance(rolls[0], ddof=1) == pytest.approx(np.var(rolls[0], ddof=1))


# --- the toy generator -----------------------------------------------------------------------


def test_toy_generator_page_example_goes_round_in_16_steps():
    toy = ToyGenerator(seed=7, multiplier=5, increment=3, modulus=16)
    numbers = [toy.next_int() for _ in range(16)]
    assert numbers == [6, 1, 8, 11, 10, 5, 12, 15, 14, 9, 0, 3, 2, 13, 4, 7]
    assert sorted(numbers) == list(range(16)), "every value 0..15 once, then it repeats"
    assert toy.next_int() == 6, "after 16 numbers the list starts again"


def test_toy_generator_follows_its_formula():
    toy = ToyGenerator(seed=0)
    first = toy.next_int()
    assert first == 1_013_904_223  # (1,664,525 * 0 + 1,013,904,223) mod 2**32
    assert toy.next_int() == (1_664_525 * first + 1_013_904_223) % 2**32


def test_same_seed_same_numbers_other_seed_other_numbers():
    a, b, c = ToyGenerator(42), ToyGenerator(42), ToyGenerator(43)
    list_a = [a.random() for _ in range(100)]
    assert list_a == [b.random() for _ in range(100)]
    assert list_a != [c.random() for _ in range(100)]


def test_toy_random_looks_uniform_on_average():
    toy = ToyGenerator(2026)
    draws = np.array([toy.random() for _ in range(100_000)])
    assert draws.min() >= 0.0 and draws.max() < 1.0
    # A uniform number from 0 to 1 has mean 1/2 and variance 1/12.
    assert mean(draws) == pytest.approx(0.5, abs=0.01)
    assert variance(draws) == pytest.approx(1 / 12, abs=0.005)
    picks = [toy.randrange(6) for _ in range(6_000)]
    assert set(picks) == set(range(6))


def test_toy_lowest_bit_alternates_the_known_weakness():
    toy = ToyGenerator(seed=1)
    bits = [toy.next_int() % 2 for _ in range(10)]
    assert bits == [0, 1, 0, 1, 0, 1, 0, 1, 0, 1]


# --- the helpers of repeatable runs ----------------------------------------------------------


def test_seed_everything_repeats_python_and_numpy():
    rng = seed_everything(5)
    first = (random.random(), np.random.rand(), rng.random())
    rng = seed_everything(5)
    assert (random.random(), np.random.rand(), rng.random()) == first
    assert rng.random() == np.random.default_rng(5).random(2)[1]


def test_spawn_generators_are_repeatable_and_different():
    first = [g.random(3).tolist() for g in spawn_generators(7, 3)]
    again = [g.random(3).tolist() for g in spawn_generators(7, 3)]
    assert first == again
    assert first[0] != first[1] != first[2]
