"""Tests for your task of 'Gradient descent by hand'.

Run: uv run pytest gym/054-gradient-descent-by-hand

What the tests check:
    1. gradient_descent() takes the page's first steps on the bowl (x − 3)² (0, 0.6, 1.08,
       1.464), reaches 3 in 70 steps with learning rate 0.1, takes no step when it starts at
       the bottom, zig-zags with 0.9, bounces for ever with 1.0 and flies away with 1.1.
    2. It works for a point of two numbers too: the stretched bowl x² + 10y².
    3. mse_gradient() agrees with the slope measured by nudging, is 0 at the average of the
       fees, and the walk on mse_loss() finds that average.

Words used below:
    pytest   the tool that finds the functions whose names start with test_ and runs them; a
             test fails when one of its assert lines is false
    assert   "this must be true": assert 2 + 2 == 4 passes, assert 2 + 2 == 5 fails
    approx   pytest.approx(x, abs=...): equal to x up to the given difference
"""

import numpy as np
import pytest
from task import FEES, gradient_descent, mse_gradient, mse_loss


def bowl(x):
    return (x - 3) ** 2


def bowl_gradient(x):
    return 2 * (x - 3)


# --- gaps 1 and 2: the walk ------------------------------------------------------------------


def test_first_steps_of_the_page():
    _, path, _ = gradient_descent(bowl, bowl_gradient, 0.0, 0.1, max_steps=3)
    xs = [float(p) for p, _ in path]
    assert xs == pytest.approx([0.0, 0.6, 1.08, 1.464]), (
        f"from 0 the steps should go 0 → 0.6 → 1.08 → 1.464, got {xs}"
    )


def test_reaches_three_in_70_steps():
    point, path, reason = gradient_descent(bowl, bowl_gradient, 0.0, 0.1)
    assert reason == "gradient", f"the walk should stop because the slope is flat, got {reason}"
    assert float(point) == pytest.approx(3.0, abs=1e-6)
    assert len(path) - 1 == 70, f"expected 70 steps, got {len(path) - 1}"


def test_no_step_at_the_bottom():
    _, path, reason = gradient_descent(bowl, bowl_gradient, 3.0, 0.1)
    assert reason == "gradient" and len(path) == 1, "starting at x = 3, no step should be taken"


def test_zigzag_bounce_and_divergence():
    _, path, reason = gradient_descent(bowl, bowl_gradient, 0.0, 0.9)
    assert reason == "gradient" and len(path) - 1 == 70  # as many steps as 0.1, but zig-zag
    assert float(path[1][0]) == pytest.approx(5.4)  # jumped over 3 on the first step
    _, path, reason = gradient_descent(bowl, bowl_gradient, 0.0, 1.0, max_steps=50)
    assert reason == "max_steps"
    assert {round(float(p), 9) for p, _ in path} == {0.0, 6.0}  # bounces between 0 and 6
    _, path, reason = gradient_descent(bowl, bowl_gradient, 0.0, 1.1)
    assert reason == "diverged"


def test_two_numbers_stretched_bowl():
    def stretched(p):
        return p[0] ** 2 + 10 * p[1] ** 2

    def stretched_gradient(p):
        return np.array([2 * p[0], 20 * p[1]])

    point, path, reason = gradient_descent(stretched, stretched_gradient, [10.0, 1.0], 0.09)
    assert reason == "gradient"
    assert point == pytest.approx([0.0, 0.0], abs=1e-6)
    assert len(path) - 1 == 85
    _, _, reason = gradient_descent(stretched, stretched_gradient, [10.0, 1.0], 0.105)
    assert reason == "diverged"


# --- gap 3: the slope of the mean squared error ----------------------------------------------


@pytest.mark.parametrize("c", [0.0, 11.0, 15.658, 30.0])
def test_mse_gradient_agrees_with_nudging(c):
    h = 1e-5
    nudged = (mse_loss(c + h) - mse_loss(c - h)) / (2 * h)
    got = mse_gradient(c)
    assert got == pytest.approx(nudged, abs=1e-6), f"at c = {c}: nudging gives {nudged}, got {got}"


def test_mse_gradient_small_example_and_zero_at_the_average():
    assert mse_gradient(11.0, np.array([10.0, 14.0])) == pytest.approx(-2.0)
    assert mse_gradient(FEES.mean()) == pytest.approx(0.0, abs=1e-12)


def test_the_walk_finds_the_average_fee():
    point, path, reason = gradient_descent(mse_loss, mse_gradient, 0.0, 0.1)
    assert reason == "gradient"
    assert float(point) == pytest.approx(15.658, abs=1e-6)
    assert path[-1][1] == pytest.approx(np.var(FEES))
