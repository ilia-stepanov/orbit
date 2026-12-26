"""Gradient descent: small steps downhill to the lowest point of a function
('Gradient descent by hand').

Use it from Python:

    import numpy as np
    from scratch.numbers.gradient_descent import gradient_descent, numerical_gradient_of

    def bowl(x):
        return (x - 3) ** 2                       # a bowl whose lowest point is at x = 3

    def bowl_gradient(x):
        return 2 * (x - 3)                        # its slope, worked out by hand

    result = gradient_descent(bowl, bowl_gradient, start=0.0, learning_rate=0.1)
    print(result.point, result.steps, result.stopped_because)   # about 3.0, 70, 'gradient'
    print(result.path[1].point)                   # 0.6: the first step went from 0 to 0.6

    # The same walk with the slope measured by nudging ('Slopes: the derivative'):
    nudged = gradient_descent(bowl, numerical_gradient_of(bowl), start=0.0, learning_rate=0.1)
    print(nudged.steps)                           # 70 again

What this file does:
    1. gradient_descent() starts at a point and repeats one rule: measure the gradient there
       and take a step against it, of size learning rate × gradient. It writes down every
       point it visits, with its loss and its gradient, and stops for one of four reasons:
       the gradient is small enough (the bottom is reached), the loss stopped changing, the
       loss grew out of control (the walk diverged), or the steps ran out.
    2. numerical_gradient_of() turns any loss function into a gradient function by nudging
       (numerical_gradient() of 'Slopes: the derivative'), for when no formula is at hand.
    3. sign_changes() counts, for every coordinate, how often its step reversed direction:
       a walk that zig-zags across the bowl reverses on almost every step.

Words used below:
    loss function  a function that gives one number saying how bad a choice of numbers is;
                   the lower the better. Here: any function of a NumPy array that returns one
                   number, such as (x − 3)².
    point          the numbers being improved, as a NumPy array: one number for a function of
                   one input, a vector for a function of several
    gradient       the list of slopes of the loss, one per input; it points uphill, so the step
                   goes the opposite way ('Slopes: the derivative')
    learning rate  the number the gradient is multiplied by to give the step, such as 0.1;
                   written η (the Greek letter "eta") on the page
    step           one move: new point = old point − learning rate × gradient
    convergence    the walk settles at the lowest point: its steps and its gradient shrink
                   towards zero
    divergence     the walk flies away: every step overshoots more than the last, and the loss
                   grows without end
    tolerance      how small a number must be to count as "zero for our purposes", such as
                   1e-6 (0.000001)

The rule of scratch: NumPy only, no machine learning library. tests/test_scratch_numbers_gradient_descent.py
compares the results with minima known exactly and with SciPy's minimize().
"""

from collections.abc import Callable
from typing import NamedTuple

import numpy as np

# The gradient by nudging is written once, in the module of 'Slopes: the derivative'.
from scratch.numbers.derivatives import CENTRAL_STEP, numerical_gradient

# The four reasons why a walk stops (Descent.stopped_because).
GRADIENT_SMALL = "gradient"  # the slope is almost flat: we are at the bottom
CHANGE_SMALL = "change"  # the loss hardly changed in the last step
DIVERGED = "diverged"  # the loss grew out of control
OUT_OF_STEPS = "max_steps"  # the walk used all the steps it was allowed


class Step(NamedTuple):
    """One point of the walk: where it was, how bad it was there, and which way was uphill."""

    number: int  # 0 is the start, 1 the point after the first step, and so on
    point: np.ndarray  # a copy of the numbers at this point
    loss: float  # the loss at this point
    gradient: np.ndarray  # the gradient at this point


class Descent(NamedTuple):
    """The result of gradient_descent(): where the walk ended, why, and every point on the way."""

    point: np.ndarray  # the last point
    loss: float  # the loss at the last point
    steps: int  # how many steps were taken
    stopped_because: str  # "gradient", "change", "diverged" or "max_steps"
    path: list[Step]  # every point, from the start (path[0]) to the last one

    @property
    def converged(self) -> bool:
        """True when the walk stopped because it reached a flat place, not by running out or away."""
        return self.stopped_because in (GRADIENT_SMALL, CHANGE_SMALL)


def length(gradient: np.ndarray) -> float:
    """The length of an array seen as one vector: the square root of the sum of its squares.

    In:  an array of any shape, even a single number. Out: one number >= 0.
    Example: the gradient (3, 4) has length √(9 + 16) = 5.
    (np.linalg.norm gives the same; this short version also takes a single number.)
    """
    return float(np.sqrt(np.sum(np.square(gradient))))


def gradient_descent(
    loss: Callable[[np.ndarray], float],
    gradient: Callable[[np.ndarray], np.ndarray],
    start: float | np.ndarray,
    learning_rate: float,
    max_steps: int = 10_000,
    gradient_tolerance: float = 1e-6,
    change_tolerance: float | None = None,
    divergence_factor: float = 1e6,
) -> Descent:
    """Walk downhill from `start`: step against the gradient until a stopping rule says stop.

    In:
        loss               the function to make small: takes a point, returns one number
        gradient           a function that returns the gradient at a point, in the same shape
                           as the point: a formula, or numerical_gradient_of(loss)
        start              where the walk begins: a number, or an array of numbers
        learning_rate      η: each step is −η × gradient
        max_steps          the most steps allowed (10,000 by default)
        gradient_tolerance stop when the length of the gradient is at most this: the ground
                           is flat enough to call it the bottom (1e-6 by default)
        change_tolerance   if given, also stop when one step changed the loss by at most this
                           much; None (the default) switches this rule off
        divergence_factor  stop and call it divergence when the loss grows above this many
                           times the starting loss (plus 1, so that a start at 0 works too),
                           or stops being a number at all; 1e6 by default
    Out: a Descent with the last point, its loss, the number of steps, the reason for
         stopping, and the whole path.
    Example: the bowl (x − 3)² from x = 0 with η = 0.1: the slope at 0 is 2 × (0 − 3) = −6,
    the step is −0.1 × −6 = +0.6, so path[1] is at 0.6; after 70 steps the slope is below
    1e-6 and the walk stops at 2.9999998.
    """
    # Our own copy in float64 (8-byte decimal numbers, about 16 digits): the caller's start
    # never changes, and a whole-number start such as 0 does not turn every step into a whole
    # number.
    point = np.array(start, dtype=np.float64)
    current_loss = float(loss(point))
    current_gradient = np.asarray(gradient(point), dtype=np.float64)
    path = [Step(0, point.copy(), current_loss, current_gradient.copy())]

    # Above this loss the walk is flying away. Without the check the numbers would grow until
    # they overflow into "infinity" and NumPy filled the path with warnings.
    blow_up = divergence_factor * (abs(current_loss) + 1.0)

    steps = 0
    while True:
        # Rule 1: the ground is flat enough. Checked before every step, so a walk that starts
        # at the bottom takes no step at all.
        if length(current_gradient) <= gradient_tolerance:
            reason = GRADIENT_SMALL
            break
        # Rule 2: the steps ran out.
        if steps == max_steps:
            reason = OUT_OF_STEPS
            break

        # The step itself, the whole idea of the algorithm in one line: go against the
        # gradient (the minus sign), by learning_rate times its size.
        point = point - learning_rate * current_gradient
        steps += 1

        new_loss = float(loss(point))
        current_gradient = np.asarray(gradient(point), dtype=np.float64)
        path.append(Step(steps, point.copy(), new_loss, current_gradient.copy()))

        # Rule 3: the loss is no longer a number, or has grown out of control.
        if not np.isfinite(new_loss) or new_loss > blow_up:
            current_loss = new_loss
            reason = DIVERGED
            break
        # Rule 4 (only when asked for): the loss hardly changed in this step.
        loss_change = abs(current_loss - new_loss)
        current_loss = new_loss
        if change_tolerance is not None and loss_change <= change_tolerance:
            reason = CHANGE_SMALL
            break

    return Descent(point, current_loss, steps, reason, path)


def numerical_gradient_of(
    loss: Callable[[np.ndarray], float], h: float = CENTRAL_STEP
) -> Callable[[np.ndarray], np.ndarray]:
    """Make a gradient function for `loss` that measures the gradient by nudging.

    In:  the loss function, and the step h of the nudge (1e-5 by default, the best step for
         the central difference in float64, measured in 'Slopes: the derivative').
    Out: a function that takes a point and returns numerical_gradient(loss, point, h).
    Example: gradient_descent(bowl, numerical_gradient_of(bowl), 0.0, 0.1) walks the same
    path as with the formula 2(x − 3), up to about 1e-10. It costs two calls of the loss per
    input at every step, so it suits checks and small examples, not real models.
    """

    def gradient(point: np.ndarray) -> np.ndarray:
        return numerical_gradient(loss, point, h)

    return gradient


def sign_changes(path: list[Step]) -> np.ndarray:
    """Count, for every coordinate, how many times its step reversed direction.

    In:  the path of a Descent.
    Out: an array of the same shape as the points: for each coordinate, the number of steps
         that moved it the opposite way from the step before.
    Example: on the bowl (x − 3)² from 0 with η = 0.7 the walk goes 0 → 4.2 → 2.52 → 3.67 ...:
    right, left, right, so every step after the first reverses. With η = 0.1 it goes
    0 → 0.6 → 1.08 ...: always right, 0 reversals.
    """
    points = np.array([step.point for step in path])  # one row per point of the walk
    if len(points) < 3:  # fewer than two steps: nothing can reverse yet
        return np.zeros(points.shape[1:], dtype=int)
    moves = np.diff(points, axis=0)  # each step: the next point minus this one
    # A reversal is a step whose move has the opposite sign of the move before it: their
    # product is negative. (A move of exactly 0 is not counted as a reversal.)
    reversed_moves = moves[1:] * moves[:-1] < 0
    return reversed_moves.sum(axis=0)
