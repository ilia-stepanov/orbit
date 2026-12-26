"""Your task for 'Slopes: the derivative': measure slopes by nudging, by hand.

Fill in the three places marked "# YOUR CODE". Each needs one to five lines. Then run, from the
project folder (~/orbit):

    uv run pytest gym/053-slopes-the-derivative

The tests say which function is still wrong. When all of them pass, print your functions on
the examples of the page:

    uv run python gym/053-slopes-the-derivative/task.py

The solution is at the end of the iteration page, under "Answers: practice". The finished
version is in src/scratch/numbers/derivatives.py.

What this file does:
    1. forward_difference() measures a slope with one nudge forward (given).
    2. central_difference() measures it with one nudge each way.                 (gap 1)
    3. numerical_gradient() nudges every input of a function of many numbers in turn, and
       keeps one slope per input.                                                 (gap 2)
    4. chain_rule() walks along a chain of functions and multiplies their slopes. (gap 3)
    5. compose(), relative_error() and gradient_check() are given: they join functions into
       a chain, and compare a gradient formula with the gradient measured by nudging.
    6. main() prints your functions on the examples of the page (given).

Words used below:
    function     a rule that turns inputs into an output: f(x) = x³ turns 2 into 8
    slope        how much the output changes per unit of change of the input
    derivative   the slope at one point, measured with a tiny nudge
    h            the size of the nudge (the step): 1e-5 is Python for 0.00001
    gradient     the slopes of a function of several inputs, one per input, in an array of the
                 same shape as the inputs: for f(x, y) = x² + 3xy at (1, 2) it is [8, 3]
    NumPy array  NumPy's fast list (or table) of numbers; point[i] reads or changes position i
    np.ndindex(shape)  every position of an array of that shape, one after the other: 0, 1, 2
                 for a vector of three numbers; (0, 0), (0, 1), ... for a table
    chain        functions one after another, the output of each the input of the next
"""

import math

import numpy as np


def forward_difference(f, x: float, h: float = 1e-8) -> float:
    """The slope of f at x with one nudge forward: (f(x + h) − f(x)) ÷ h.

    In:  a function of one number, the point x, the step h.
    Out: the measured slope. Example: x³ at x = 2 with h = 0.1 gives (9.261 − 8) ÷ 0.1 = 12.61.
    """
    return (f(x + h) - f(x)) / h


def central_difference(f, x: float, h: float = 1e-5) -> float:
    """The slope of f at x with one nudge each way: (f(x + h) − f(x − h)) ÷ (2 × h).

    In:  a function of one number, the point x, the step h.
    Out: the measured slope. Example: x³ at x = 2 with h = 0.1 gives
         (9.261 − 6.859) ÷ 0.2 = 12.01.
    """
    # YOUR CODE (gap 1, 1 line): return f at x + h, minus f at x − h, divided by 2 × h.
    # Mind the brackets: (a - b) / (2 * h), not a - b / 2 * h.
    return 0.0


def numerical_gradient(f, x, h: float = 1e-5) -> np.ndarray:
    """The gradient of f at x: nudge each input up and down in turn, the others held still.

    In:  a function of an array of numbers, the point x (an array), the step h.
    Out: an array of the same shape as x, holding at each position the slope of f along that
         input. Example: f(x, y) = x² + 3xy at (1, 2) gives [8, 3].
    The caller's x must not change: we work on our own copy, `point`.
    """
    point = np.array(x, dtype=np.float64)  # our own copy, in float64 (about 16 digits)
    gradient = np.zeros_like(point)  # an array of zeros of the same shape, to fill in
    for index in np.ndindex(point.shape):
        start = point[index]  # the value of this input before we nudge it
        # YOUR CODE (gap 2, 5 lines):
        #   set point[index] to start + h, and call f(point): that is f one step up (`up`);
        #   set point[index] to start - h, and call f(point): that is f one step down (`down`);
        #   store (up - down) / (2 * h) in gradient[index].
        point[index] = start  # put the input back: the next one is nudged from the real point
    return gradient


def chain_rule(functions, slopes, x: float) -> float:
    """The slope of a chain of functions at x: the product of the slopes of its links.

    In:  the functions of the chain in order; for each one, a function that gives its slope at
         a point; the starting point x.
    Out: the slope of the whole chain at x. Each link's slope is taken at the value that
         reaches that link. Example: x² then 3u + 1 then √v at x = 2: the values are
         2 → 4 → 13 → 3.606, the slopes 4, 3 and 0.1387, the product 1.664.
    """
    total = 1.0  # the product so far (1 changes nothing in a product)
    value = x  # the value that reaches the current link
    for function, slope in zip(functions, slopes, strict=True):
        # YOUR CODE (gap 3, 1 line): multiply total by this link's slope, taken at `value`
        # (the value that reaches this link). It must come before the next line.
        value = function(value)  # move along the chain: this link's output feeds the next
    return total


def compose(*functions):
    """One function that runs the given functions in order: compose(f, g)(x) is g(f(x))."""

    def chained(x):
        for function in functions:
            x = function(x)
        return x

    return chained


def relative_error(a, b) -> float:
    """|a − b| ÷ max(|a|, |b|): the difference compared with the size; 0 when both are zero.

    For arrays, |...| is the length of the array seen as one vector (np.linalg.norm).
    Example: 12.01 against 12 gives 0.01 ÷ 12.01 = 0.00083.
    """
    a, b = np.asarray(a, dtype=np.float64), np.asarray(b, dtype=np.float64)
    size = max(np.linalg.norm(a), np.linalg.norm(b))
    return 0.0 if size == 0.0 else float(np.linalg.norm(a - b) / size)


def gradient_check(f, gradient_formula, x, tolerance: float = 1e-6) -> tuple[bool, float]:
    """Compare a gradient formula with your numerical_gradient().

    Out: (right?, relative error). The formula passes when the relative error is at most the
    tolerance, 1e-6.
    """
    error = relative_error(numerical_gradient(f, x), gradient_formula(np.asarray(x, float)))
    return error <= tolerance, error


def main() -> None:
    """Print your functions on the examples of the page."""

    def cube(x):
        return x**3

    print("forward_difference(x³, 2, h=0.1) =", round(forward_difference(cube, 2.0, 0.1), 6))
    print("central_difference(x³, 2, h=0.1) =", round(central_difference(cube, 2.0, 0.1), 6))
    print("central_difference(x³, 2)        =", central_difference(cube, 2.0), "(exact: 12)")

    def f(v):
        return v[0] ** 2 + 3 * v[0] * v[1]  # f(x, y) = x² + 3xy

    point = np.array([1.0, 2.0])
    print("gradient of x² + 3xy at (1, 2)   =", numerical_gradient(f, point), "(page: [8 3])")
    right = gradient_check(f, lambda v: np.array([2 * v[0] + 3 * v[1], 3 * v[0]]), point)
    wrong = gradient_check(f, lambda v: np.array([2 * v[0], 3 * v[0]]), point)
    print("check of (2x + 3y, 3x):", right[0], f"(relative error {right[1]:.1e})")
    print("check of (2x, 3x):     ", wrong[0], f"(relative error {wrong[1]:.1e})")

    functions = [lambda x: x * x, lambda u: 3 * u + 1, math.sqrt]
    slopes = [lambda x: 2 * x, lambda u: 3.0, lambda v: 1 / (2 * math.sqrt(v))]
    print("chain rule, x² → 3u + 1 → √v at 2 =", round(chain_rule(functions, slopes, 2.0), 6))
    nudged = central_difference(compose(*functions), 2.0)
    print("nudging the whole chain           =", round(nudged, 6))


if __name__ == "__main__":
    main()
