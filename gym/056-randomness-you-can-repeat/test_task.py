"""Tests for your task of 'Randomness you can repeat'.

Run: uv run pytest gym/056-randomness-you-can-repeat

What the tests check:
    1. mean() gives 5.0 for the page's scores and agrees with np.mean on random numbers.
    2. variance() gives 4.0 (divide by n) and 32 / 7 (divide by n - 1) for the page's scores,
       and agrees with np.var(..., ddof=0) and np.var(..., ddof=1) on random numbers; so does
       standard_deviation() with np.std.
    3. ToyGenerator.next_int() gives the page's list 6, 1, 8, 11, ... for seed 7, comes back to
       the start after 16 numbers, follows the formula with the full-size numbers, and gives the
       same list for the same seed and another list for another seed.

Words used below:
    pytest   the tool that finds the functions whose names start with test_ and runs them; a
             test fails when one of its assert lines is false
    assert   "this must be true": assert 2 + 2 == 4 passes, assert 2 + 2 == 5 fails
    approx   pytest.approx(x): equal to x up to a tiny rounding difference
    ddof     NumPy's name for what is taken from n before dividing: 0 or 1
"""

import numpy as np
import pytest
from task import ToyGenerator, mean, standard_deviation, variance

SCORES = [2, 4, 4, 4, 5, 5, 7, 9]  # the worked example of the page


@pytest.fixture
def numbers():
    """Three lists of random numbers (the same ones every run: seed 56)."""
    rng = np.random.default_rng(56)
    return [rng.normal(loc=50, scale=8, size=size) for size in (2, 30, 1000)]


# --- gap 1: the mean -----------------------------------------------------------------------


def test_mean_of_the_page_example():
    assert mean(SCORES) == pytest.approx(5.0), "(2 + 4 + 4 + 4 + 5 + 5 + 7 + 9) / 8 = 40 / 8"


def test_mean_agrees_with_numpy(numbers):
    for values in numbers:
        assert mean(values) == pytest.approx(np.mean(values))


# --- gap 2: the variance -------------------------------------------------------------------


def test_variance_of_the_page_example():
    assert variance(SCORES) == pytest.approx(4.0), "32 / 8: divide by n"
    assert variance(SCORES, ddof=1) == pytest.approx(32 / 7), "32 / 7: divide by n - 1"


@pytest.mark.parametrize("ddof", [0, 1])
def test_variance_and_std_agree_with_numpy(numbers, ddof):
    for values in numbers:
        assert variance(values, ddof=ddof) == pytest.approx(np.var(values, ddof=ddof))
        assert standard_deviation(values, ddof=ddof) == pytest.approx(np.std(values, ddof=ddof))


def test_variance_ignores_a_shift():
    assert variance([102, 104, 104, 104, 105, 105, 107, 109]) == pytest.approx(4.0)


# --- gap 3: the toy generator --------------------------------------------------------------


def test_toy_generator_page_example():
    toy = ToyGenerator(seed=7, multiplier=5, increment=3, modulus=16)
    got = [toy.next_int() for _ in range(5)]
    assert got == [6, 1, 8, 11, 10], f"got {got}; (5 * 7 + 3) % 16 = 38 % 16 = 6 comes first"


def test_toy_generator_comes_back_after_16_numbers():
    toy = ToyGenerator(seed=7, multiplier=5, increment=3, modulus=16)
    numbers = [toy.next_int() for _ in range(16)]
    assert sorted(numbers) == list(range(16)), "each of 0..15 exactly once"
    assert numbers[-1] == 7, "the 16th number is the seed again: the list goes round"


def test_toy_generator_full_size_formula():
    toy = ToyGenerator(seed=0)
    assert toy.next_int() == 1_013_904_223
    assert toy.next_int() == (1_664_525 * 1_013_904_223 + 1_013_904_223) % 2**32
    assert toy.state == (1_664_525 * 1_013_904_223 + 1_013_904_223) % 2**32, "store the state"


def test_same_seed_same_list_other_seed_other_list():
    a, b, c = ToyGenerator(2026), ToyGenerator(2026), ToyGenerator(2027)
    list_a = [a.random() for _ in range(50)]
    assert list_a == [b.random() for _ in range(50)]
    assert list_a != [c.random() for _ in range(50)]
    assert all(0.0 <= x < 1.0 for x in list_a)
