"""Slopes measured by nudging: the numerical derivative and gradient, and the chain rule
('Slopes: the derivative').

Use it from Python:

    import numpy as np
    from scratch.numbers.derivatives import central_difference, gradient_check, numerical_gradient

    def cube(x):
        return x**3

    print(central_difference(cube, 2.0))          # about 12.0: the slope of x³ at x = 2 is 3 × 2²

    def f(v):
        return v[0] ** 2 + 3 * v[0] * v[1]        # f(x, y) = x² + 3xy

    print(numerical_gradient(f, np.array([1.0, 2.0])))        # about [8. 3.]

    def formula(v):
        return np.array([2 * v[0] + 3 * v[1], 3 * v[0]])     # the slopes written by hand

    print(gradient_check(f, formula, np.array([1.0, 2.0])).ok)  # True: the formula is right

What this file does:
    1. forward_difference() measures the slope of a function of one number: nudge the input
       up by a small step h and divide the change of the output by h.
    2. central_difference() nudges both ways, up by h and down by h, and divides by 2h. It is
       far more accurate for the same h, which is why the rest of the file uses it.
    3. step_size_errors() measures both errors for many step sizes h, against the exact slope:
       too big a step bends with the curve, too small a step loses digits to rounding.
    4. partial_derivative() and numerical_gradient() do the same for a function of many
       numbers (a vector, or a table of numbers): nudge one input at a time, keep the others.
    5. compose() and chain_rule() put functions one after another and multiply their slopes:
       the chain rule, which every neural network's training rests on.
    6. relative_error() and gradient_check() compare a gradient worked out with a formula
       (by hand, or by a library such as PyTorch) with the one measured by nudging.

Words used below:
    function       a rule that turns inputs into an output, such as f(x) = x³ (x times x times x)
    slope          how much the output changes per unit of change of the input; for a straight
                   line it is the same everywhere, for a curve it depends on where you stand
    derivative     the slope of a function at one point, when the nudge is made tiny:
                   the derivative of x³ at x = 2 is 12
    step h         the size of the nudge: 0.001, 0.00001 ...; 1e-5 is Python for 0.00001
    partial derivative  the slope along ONE input of a function of several inputs, with the
                   other inputs held still
    gradient       the list of all partial derivatives, one per input, in the same shape as
                   the inputs
    float64        the usual kind of decimal number in NumPy: 8 bytes, about 16 significant
                   digits; anything beyond the 16th digit is rounded away
    relative error the size of a difference compared with the size of the numbers: 0.001 out
                   of 1,000 is tiny, 0.001 out of 0.002 is huge

The rule of scratch: NumPy only, no machine learning library. tests/test_scratch_numbers_derivatives.py
compares every function with exact formulas and with PyTorch's autograd (the part of PyTorch
that works out gradients by itself).
"""

from collections.abc import Callable, Sequence
from typing import NamedTuple

import numpy as np

# The default steps. Each is the step with the smallest error in our measurements on x³ at
# x = 2 in float64 (labs/053-slopes-the-derivative/slopes.py, part "errors"): about 1e-8 for
# the forward difference and about 1e-5 for the central one. Smaller steps lose digits to
# rounding, bigger steps bend with the curve.
FORWARD_STEP = 1e-8
CENTRAL_STEP = 1e-5


def forward_difference(f: Callable[[float], float], x: float, h: float = FORWARD_STEP) -> float:
    """The slope of f at x, measured with one nudge forward: (f(x + h) − f(x)) ÷ h.

    In:  a function of one number, the point x, and the step h.
    Out: the measured slope. Example: f(x) = x³, x = 2, h = 0.1 gives
         (2.1³ − 2³) ÷ 0.1 = (9.261 − 8) ÷ 0.1 = 12.61, while the exact slope is 12.
    Its error shrinks in step with h (half the step, about half the error).
    """
    return (f(x + h) - f(x)) / h


def central_difference(f: Callable[[float], float], x: float, h: float = CENTRAL_STEP) -> float:
    """The slope of f at x, measured with one nudge each way: (f(x + h) − f(x − h)) ÷ 2h.

    In:  a function of one number, the point x, and the step h.
    Out: the measured slope. Example: f(x) = x³, x = 2, h = 0.1 gives
         (9.261 − 6.859) ÷ 0.2 = 12.01, sixty times closer to 12 than the forward difference.
    Its error shrinks with h squared (a step 10 times smaller, an error 100 times smaller),
    because the bend of the curve on the left and on the right cancels out.
    """
    return (f(x + h) - f(x - h)) / (2 * h)


def step_size_errors(
    f: Callable[[float], float],
    exact_slope: float,
    x: float,
    steps: Sequence[float],
) -> list[tuple[float, float, float]]:
    """Measure the error of both differences for every step h, against the exact slope.

    In:  a function of one number, its exact slope at x (worked out with a formula), the point
         x, and the steps to try, such as [1e-1, 1e-2, ..., 1e-15].
    Out: one row per step: (h, error of the forward difference, error of the central one).
         An error is the distance from the exact slope: |measured − exact|.
    Example: x³ at x = 2, h = 0.1 gives (0.1, 0.61, 0.01).
    """
    rows = []
    for h in steps:
        forward_error = abs(forward_difference(f, x, h) - exact_slope)
        central_error = abs(central_difference(f, x, h) - exact_slope)
        rows.append((h, forward_error, central_error))
    return rows


def partial_derivative(
    f: Callable[[np.ndarray], float],
    x: np.ndarray,
    index: int | tuple[int, ...],
    h: float = CENTRAL_STEP,
) -> float:
    """The slope of f along ONE input, with all other inputs held still (central difference).

    In:  a function of an array of numbers, the point x (an array), which input to nudge
         (a position, such as 0, or (row, column) for a table), and the step h.
    Out: the measured partial derivative. Example: f(x, y) = x² + 3xy at (1, 2):
         along x it is 2x + 3y = 8, along y it is 3x = 3.
    x itself is never changed: the nudges happen on a copy.
    """
    point = np.array(x, dtype=np.float64)  # a copy in float64, the most precise usual type
    point[index] += h  # nudge this one input up
    up = f(point)
    point[index] -= 2 * h  # and down, to h below where it started
    down = f(point)
    return float((up - down) / (2 * h))


def numerical_gradient(
    f: Callable[[np.ndarray], float],
    x: np.ndarray,
    h: float = CENTRAL_STEP,
) -> np.ndarray:
    """The gradient of f at x, measured by nudging every input in turn (central difference).

    In:  a function of an array of numbers (a vector, or a table such as a weight matrix),
         the point x, and the step h.
    Out: an array of the same shape as x: at each position, the partial derivative of f along
         that input. Example: f(x, y) = x² + 3xy at (1, 2) gives [8, 3].
    The cost: two calls of f per input. For 1,000 inputs that is 2,000 calls; for the 8 billion
    parameters of Qwen3-8B it would be 16 billion, which is why training uses autograd instead.
    """
    point = np.array(x, dtype=np.float64)  # our own copy: the caller's x stays as it was
    gradient = np.zeros_like(point)
    # np.ndindex walks over every position of an array of any shape: 0, 1, 2 for a vector,
    # (0, 0), (0, 1), ... for a table.
    for index in np.ndindex(point.shape):
        start = point[index]
        point[index] = start + h  # nudge this input up ...
        up = f(point)
        point[index] = start - h  # ... and down
        down = f(point)
        point[index] = start  # put it back before the next input is nudged
        gradient[index] = (up - down) / (2 * h)
    return gradient


def compose(*functions: Callable[[float], float]) -> Callable[[float], float]:
    """Put functions one after another: compose(f, g, k)(x) is k(g(f(x))).

    In:  functions of one number, in the order they are applied.
    Out: one function that runs them all. Example: compose(square, times_3_plus_1, sqrt)(2)
         is sqrt(3 × 2² + 1) = sqrt(13) ≈ 3.606.
    """

    def chained(x: float) -> float:
        for function in functions:
            x = function(x)  # the output of one link is the input of the next
        return x

    return chained


def chain_rule(
    functions: Sequence[Callable[[float], float]],
    slopes: Sequence[Callable[[float], float]],
    x: float,
) -> float:
    """The slope of a chain of functions at x, by the chain rule: the product of the links' slopes.

    In:  the functions of the chain, in order; for each, a function that gives its own slope
         at a point (its derivative); and the starting point x.
    Out: the slope of the whole chain at x. Each link's slope is taken at the value that
         reaches that link, not at x. Example: x² then 3u + 1 then √v, at x = 2:
         the values are 2 → 4 → 13 → 3.606, the slopes 2 × 2 = 4, then 3, then
         1 ÷ (2 × 3.606) = 0.1387, and the product is 4 × 3 × 0.1387 = 1.664.
    """
    if len(functions) != len(slopes):
        raise ValueError("give one slope function for every function of the chain")
    total = 1.0
    value = x
    for function, slope in zip(functions, slopes, strict=True):
        total *= slope(value)  # this link's slope, where the chain is now
        value = function(value)  # move the value along to the next link
    return total


def relative_error(a: np.ndarray, b: np.ndarray) -> float:
    """How different two numbers or arrays are, compared with their size: |a − b| ÷ max(|a|, |b|).

    In:  two numbers, or two arrays of the same shape (|...| is then the length of the array
         seen as one long vector, the square root of the sum of its squares).
    Out: a number >= 0; 0 when both are zero. Example: 12.01 against 12 gives
         0.01 ÷ 12.01 = 0.00083. A difference of 0.01 means little next to 12 and a lot next
         to 0.02: that is why a gradient check compares relative, not plain, differences.
    """
    a = np.asarray(a, dtype=np.float64)
    b = np.asarray(b, dtype=np.float64)
    if a.shape != b.shape:
        raise ValueError(f"the shapes differ: {a.shape} and {b.shape}")
    # np.linalg.norm is the length of an array of any shape, the same number as
    # length() of 'Embeddings: meaning as numbers' gives for a vector.
    size = max(np.linalg.norm(a), np.linalg.norm(b))
    if size == 0.0:
        return 0.0
    return float(np.linalg.norm(a - b) / size)


class GradientCheck(NamedTuple):
    """The result of gradient_check(): both gradients, how far apart they are, and the verdict."""

    numerical: np.ndarray  # measured by nudging
    formula: np.ndarray  # what the formula (or the library) says
    relative_error: float  # |numerical − formula| ÷ max(|numerical|, |formula|)
    ok: bool  # True when relative_error <= the tolerance


def gradient_check(
    f: Callable[[np.ndarray], float],
    gradient_formula: Callable[[np.ndarray], np.ndarray],
    x: np.ndarray,
    h: float = CENTRAL_STEP,
    tolerance: float = 1e-6,
) -> GradientCheck:
    """Check a gradient formula against the gradient measured by nudging.

    In:  the function f, a function that returns its gradient worked out by a formula, the
         point x, the step h, and the tolerance (the largest relative error still called right).
    Out: a GradientCheck. Example: f(x, y) = x² + 3xy at (1, 2) with the right formula
         (2x + 3y, 3x) has a relative error near 1e-11: ok. With a wrong formula, such as
         (2x, 3x), the error is about 0.7: not ok.
    Why 1e-6: in float64 a correct formula usually lands near 1e-10 or lower, and a wrong one
    far above 1e-3. In float32 (fewer digits) even a correct formula can miss 1e-6.
    """
    numerical = numerical_gradient(f, x, h)
    formula = np.asarray(gradient_formula(np.array(x, dtype=np.float64)), dtype=np.float64)
    error = relative_error(numerical, formula)
    return GradientCheck(numerical, formula, error, error <= tolerance)
