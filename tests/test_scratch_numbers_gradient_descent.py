"""Tests for scratch.numbers.gradient_descent, the walk downhill of 'Gradient descent by hand'.

The references:
    - Minima known exactly: (x − 3)² is lowest at x = 3, x² + 10y² at (0, 0), and the mean
      squared error of one number c against a list of numbers is lowest at their average
      (NumPy's mean), where its value is their variance (NumPy's var).
    - The step counts that school algebra predicts for a bowl: each step multiplies the
      distance to the bottom by (1 − 2η), so the walk creeps, zig-zags or diverges.
    - SciPy's minimize(), when SciPy is installed (it comes with scikit-learn; the test is
      skipped without it).
No test needs a graphics card, a model or a database.
"""

import itertools
import math

import numpy as np
import pytest

from scratch.numbers.gradient_descent import (
    CHANGE_SMALL,
    DIVERGED,
    GRADIENT_SMALL,
    OUT_OF_STEPS,
    gradient_descent,
    numerical_gradient_of,
    sign_changes,
)

FEES = np.array([13.08, 20.02, 20.02, 13.08, 13.08, 13.08, 13.08, 13.08, 24.98, 13.08])


def bowl(x):
    return (x - 3) ** 2


def bowl_gradient(x):
    return 2 * (x - 3)


def stretched(p):
    return p[0] ** 2 + 10 * p[1] ** 2


def stretched_gradient(p):
    return np.array([2 * p[0], 20 * p[1]])


def fee_loss(c):
    return np.mean((FEES - c) ** 2)


def fee_gradient(c):
    return -2 * np.mean(FEES - c)


def predicted_steps(rate: float, start_slope: float = 6.0, tolerance: float = 1e-6) -> int:
    """Steps until |slope| <= tolerance on (x − 3)²: the slope shrinks by |1 − 2η| per step."""
    factor = abs(1 - 2 * rate)
    return math.ceil(math.log(tolerance / start_slope) / math.log(factor))


# --- the walk itself -------------------------------------------------------------------------


def test_first_steps_of_the_page():
    result = gradient_descent(bowl, bowl_gradient, start=0.0, learning_rate=0.1, max_steps=3)
    points = [float(step.point) for step in result.path]
    assert points == pytest.approx([0.0, 0.6, 1.08, 1.464])
    assert [step.loss for step in result.path] == pytest.approx([9.0, 5.76, 3.6864, 2.359296])
    assert result.stopped_because == OUT_OF_STEPS


@pytest.mark.parametrize("rate", [0.001, 0.01, 0.1, 0.3, 0.7, 0.9, 0.99])
def test_bowl_reaches_three_in_the_predicted_number_of_steps(rate):
    result = gradient_descent(bowl, bowl_gradient, 0.0, rate)
    assert result.stopped_because == GRADIENT_SMALL
    assert result.converged
    assert float(result.point) == pytest.approx(3.0, abs=1e-6)
    assert result.steps == predicted_steps(rate)


def test_half_is_one_step_and_rates_mirror_each_other():
    assert gradient_descent(bowl, bowl_gradient, 0.0, 0.5).steps == 1
    # |1 − 2η| is the same for η and 1 − η: same number of steps, but one walk zig-zags.
    creep = gradient_descent(bowl, bowl_gradient, 0.0, 0.1)
    zigzag = gradient_descent(bowl, bowl_gradient, 0.0, 0.9)
    assert creep.steps == zigzag.steps == 70
    assert int(sign_changes(creep.path)) == 0
    assert int(sign_changes(zigzag.path)) == zigzag.steps - 1


def test_rate_one_bounces_and_above_one_diverges():
    bounce = gradient_descent(bowl, bowl_gradient, 0.0, 1.0, max_steps=100)
    assert bounce.stopped_because == OUT_OF_STEPS
    assert {float(step.point) for step in bounce.path} == {0.0, 6.0}
    for rate in [1.01, 1.1, 2.0]:
        result = gradient_descent(bowl, bowl_gradient, 0.0, rate)
        assert result.stopped_because == DIVERGED
        assert not result.converged
        losses = [step.loss for step in result.path]
        assert all(b > a for a, b in itertools.pairwise(losses))


def test_start_at_the_bottom_takes_no_step():
    result = gradient_descent(bowl, bowl_gradient, 3.0, 0.1)
    assert result.steps == 0
    assert len(result.path) == 1
    assert result.stopped_because == GRADIENT_SMALL


def test_start_is_not_changed_and_whole_numbers_are_fine():
    start = np.array([10, 1])  # whole numbers: the walk must still use decimals
    result = gradient_descent(stretched, stretched_gradient, start, 0.09)
    assert start.tolist() == [10, 1]
    assert result.point == pytest.approx([0.0, 0.0], abs=1e-6)


def test_change_rule_stops_earlier_and_farther_from_the_bottom():
    by_slope = gradient_descent(bowl, bowl_gradient, 0.0, 0.01)
    by_change = gradient_descent(
        bowl, bowl_gradient, 0.0, 0.01, gradient_tolerance=0.0, change_tolerance=1e-6
    )
    assert by_change.stopped_because == CHANGE_SMALL
    assert by_change.converged
    assert by_change.steps < by_slope.steps
    assert abs(float(by_change.point) - 3) > abs(float(by_slope.point) - 3)


# --- the stretched bowl ------------------------------------------------------------------------


def test_stretched_bowl_zigzags_in_y_and_diverges_above_a_tenth():
    calm = gradient_descent(stretched, stretched_gradient, [10.0, 1.0], 0.03)
    assert sign_changes(calm.path).tolist() == [0, 0]
    zigzag = gradient_descent(stretched, stretched_gradient, [10.0, 1.0], 0.09)
    rx, ry = sign_changes(zigzag.path)
    assert rx == 0 and ry == zigzag.steps - 1  # y reverses every step, x never
    assert zigzag.point == pytest.approx([0.0, 0.0], abs=1e-6)
    flies = gradient_descent(stretched, stretched_gradient, [10.0, 1.0], 0.105)
    assert flies.stopped_because == DIVERGED
    assert abs(flies.point[1]) > 1000 and abs(flies.point[0]) < 1e-6  # only y flew away


def test_small_rates_are_slow_because_of_the_flat_direction():
    steps = [
        gradient_descent(stretched, stretched_gradient, [10.0, 1.0], rate).steps
        for rate in [0.01, 0.03, 0.05, 0.07, 0.09]
    ]
    assert steps == sorted(steps, reverse=True)  # bigger rate (still safe): fewer steps
    assert steps[0] > 800 and steps[-1] < 100


# --- the gradient by nudging -----------------------------------------------------------------


@pytest.mark.parametrize(
    ("loss", "gradient", "start", "rate"),
    [
        (bowl, bowl_gradient, 0.0, 0.1),
        (stretched, stretched_gradient, [10.0, 1.0], 0.09),
        (fee_loss, fee_gradient, 0.0, 0.1),
    ],
)
def test_nudged_gradient_walks_the_same_path(loss, gradient, start, rate):
    exact = gradient_descent(loss, gradient, start, rate)
    nudged = gradient_descent(loss, numerical_gradient_of(loss), start, rate)
    assert nudged.steps == exact.steps
    for a, b in zip(exact.path, nudged.path, strict=True):
        assert np.allclose(a.point, b.point, atol=1e-8)


# --- Orbit's fee: the answer is the average --------------------------------------------------


@pytest.mark.parametrize("rate", [0.1, 0.5, 0.9])
def test_fee_walk_finds_the_average_and_the_variance(rate):
    result = gradient_descent(fee_loss, fee_gradient, 0.0, rate)
    assert float(result.point) == pytest.approx(np.mean(FEES), abs=1e-6)
    assert result.loss == pytest.approx(np.var(FEES), abs=1e-9)


# --- SciPy, the reference library ------------------------------------------------------------


@pytest.mark.parametrize(
    ("loss", "gradient", "start", "rate"),
    [
        (lambda v: bowl(v[0]), lambda v: np.array([bowl_gradient(v[0])]), [0.0], 0.1),
        (stretched, stretched_gradient, [10.0, 1.0], 0.09),
        (lambda v: fee_loss(v[0]), lambda v: np.array([fee_gradient(v[0])]), [0.0], 0.1),
        # A bowl that is not round and not along the axes: (x + y − 1)² + 3(x − 2y)².
        (
            lambda v: (v[0] + v[1] - 1) ** 2 + 3 * (v[0] - 2 * v[1]) ** 2,
            lambda v: np.array(
                [
                    2 * (v[0] + v[1] - 1) + 6 * (v[0] - 2 * v[1]),
                    2 * (v[0] + v[1] - 1) - 12 * (v[0] - 2 * v[1]),
                ]
            ),
            [4.0, -3.0],
            0.05,
        ),
    ],
)
def test_same_lowest_point_as_scipy(loss, gradient, start, rate):
    optimize = pytest.importorskip("scipy.optimize")
    ours = gradient_descent(loss, gradient, start, rate)
    theirs = optimize.minimize(loss, np.array(start))
    assert ours.converged
    assert ours.point == pytest.approx(theirs.x, abs=1e-5)
    assert ours.loss == pytest.approx(theirs.fun, abs=1e-8)
