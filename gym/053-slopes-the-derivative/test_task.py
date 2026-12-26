"""Tests for your task of 'Slopes: the derivative'.

Run: uv run pytest gym/053-slopes-the-derivative

What the tests check:
    1. central_difference() gives 12.01 for x³ at x = 2 with h = 0.1, is far closer to the
       exact slope than forward_difference() with the same step, and is right for other
       functions whose slope we know exactly.
    2. numerical_gradient() gives [8, 3] for x² + 3xy at (1, 2), keeps the shape of a table of
       inputs, leaves the caller's array unchanged, and agrees with exact formulas.
    3. chain_rule() gives the slope of the page's chain (6 ÷ √13 ≈ 1.664), takes each slope at
       the value that reaches its link, and agrees with nudging the whole chain.
    4. gradient_check() passes a right formula and catches a wrong one.

Words used below:
    pytest   the tool that finds the functions whose names start with test_ and runs them; a
             test fails when one of its assert lines is false
    assert   "this must be true": assert 2 + 2 == 4 passes, assert 2 + 2 == 5 fails
    approx   pytest.approx(x, abs=...): equal to x up to the given difference
"""

import math

import numpy as np
import pytest
from task import (
    central_difference,
    chain_rule,
    compose,
    forward_difference,
    gradient_check,
    numerical_gradient,
)


def cube(x):
    return x**3


def f_xy(v):
    return v[0] ** 2 + 3 * v[0] * v[1]  # f(x, y) = x² + 3xy


# --- gap 1: the central difference -----------------------------------------------------------


def test_central_difference_of_the_page_example():
    got = central_difference(cube, 2.0, 0.1)
    assert got == pytest.approx(12.01, abs=1e-9), f"(9.261 - 6.859) / 0.2 = 12.01, got {got}"


def test_central_difference_is_closer_than_forward():
    forward_error = abs(forward_difference(cube, 2.0, 0.1) - 12)  # 0.61
    central_error = abs(central_difference(cube, 2.0, 0.1) - 12)  # 0.01
    assert central_error < forward_error / 50


@pytest.mark.parametrize(
    ("f", "x", "exact"),
    [
        (cube, 2.0, 12.0),  # 3x²
        (lambda x: 5 * x + 7, 3.0, 5.0),  # a straight line has the same slope everywhere
        (math.sqrt, 4.0, 0.25),  # 1 / (2 √x)
        (math.exp, 1.0, math.e),  # e to the x is its own slope
    ],
)
def test_central_difference_agrees_with_exact_slopes(f, x, exact):
    assert central_difference(f, x) == pytest.approx(exact, rel=1e-8)


# --- gap 2: the gradient -----------------------------------------------------------------


def test_gradient_of_the_page_example():
    got = numerical_gradient(f_xy, np.array([1.0, 2.0]))
    assert np.allclose(got, [8.0, 3.0], atol=1e-7), f"(2x + 3y, 3x) = (8, 3), got {got}"


def test_gradient_leaves_the_input_unchanged():
    x = np.array([1.0, 2.0])
    numerical_gradient(f_xy, x)
    assert x.tolist() == [1.0, 2.0], "nudge a copy, and put every input back"


def test_gradient_of_a_table_keeps_its_shape():
    # f(W) = the sum of the squares of a 2 x 3 table; its slope along each number w is 2w.
    w = np.arange(6.0).reshape(2, 3)
    got = numerical_gradient(lambda a: float(np.sum(a**2)), w)
    assert got.shape == (2, 3)
    assert np.allclose(got, 2 * w, atol=1e-6)


def test_gradient_agrees_with_exact_formula_on_many_inputs():
    # f(v) = v1³ + v2³ + ... + v8³: the slope along each input is 3 v².
    v = np.random.default_rng(53).normal(size=8)
    got = numerical_gradient(lambda a: float(np.sum(a**3)), v)
    assert np.allclose(got, 3 * v**2, atol=1e-6)


# --- gap 3: the chain rule ---------------------------------------------------------------

FUNCTIONS = [lambda x: x * x, lambda u: 3 * u + 1, math.sqrt]
SLOPES = [lambda x: 2 * x, lambda u: 3.0, lambda v: 1 / (2 * math.sqrt(v))]


def test_chain_rule_of_the_page_example():
    got = chain_rule(FUNCTIONS, SLOPES, 2.0)
    assert got == pytest.approx(6 / math.sqrt(13)), f"4 x 3 x 0.1387 = 1.664, got {got}"


def test_chain_rule_takes_each_slope_where_the_chain_is():
    # x -> 2x -> u²: the slope of u² must be taken at u = 2x = 6, not at x = 3.
    got = chain_rule([lambda x: 2 * x, lambda u: u * u], [lambda x: 2.0, lambda u: 2 * u], 3.0)
    assert got == pytest.approx(24.0), "2 (first link) x 2 x 6 (second link, at u = 6) = 24"


def test_chain_rule_agrees_with_nudging():
    for x in [0.5, 1.0, 3.0]:
        measured = central_difference(compose(*FUNCTIONS), x)
        assert chain_rule(FUNCTIONS, SLOPES, x) == pytest.approx(measured, rel=1e-8)


# --- all together: a gradient check ------------------------------------------------------


def test_gradient_check_passes_right_and_catches_wrong():
    point = np.array([1.0, 2.0])
    ok, error = gradient_check(f_xy, lambda v: np.array([2 * v[0] + 3 * v[1], 3 * v[0]]), point)
    assert ok and error < 1e-8
    ok, error = gradient_check(f_xy, lambda v: np.array([2 * v[0], 3 * v[0]]), point)
    assert not ok and error > 0.5
