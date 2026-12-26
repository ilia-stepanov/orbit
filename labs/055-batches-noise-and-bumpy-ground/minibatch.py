"""A small mini-batch training loop for a line, shared by the scripts of 'Batches, noise and
bumpy ground'.

This file is not run on its own: batches.py and bumpy.py import it. It lives in the lab, not in
src/scratch/numbers, because the list of scratch.numbers modules is fixed (one per iteration of
the phase) and this loop is a tool for the experiments of one page. The training loops that the
product keeps are written in the later phases, starting with 'Linear regression by gradient
descent'.

Use it from Python (run from the lab folder, or from a script in it):

    from minibatch import make_points, minibatch_descent, line_loss
    from scratch.numbers.randomness import spawn_generators

    data_rng, train_rng = spawn_generators(55, 2)
    x, y = make_points(data_rng)                       # 1,000 points near y = 3x + 2
    run = minibatch_descent(x, y, batch_size=10, learning_rate=0.1, epochs=5, rng=train_rng)
    print(run.params[-1])                              # near [3, 2]: [3.158, 1.882]
    print(line_loss(*run.params[-1], x, y))            # 0.9866, near the scatter no line removes

What this file does:
    1. make_points() makes the data: 1,000 points scattered around a known line, with a seeded
       generator, so that the right answer (slope 3, intercept 2) is known in advance.
    2. line_loss() and line_gradient() are the mean squared error of a line and its gradient,
       the same loss as in 'Gradient descent by hand', now with two numbers to fit.
    3. minibatch_descent() is the loop of this page: cut the points into batches, take one
       step of gradient descent per batch, and go through all the points again and again
       (epochs). batch_size=1 is stochastic gradient descent, batch_size=len(x) is full-batch
       gradient descent, anything in between is mini-batch gradient descent. It writes down the
       two numbers after every step, how many examples were looked at so far, and the clock.
    4. losses_along() turns the written-down numbers into the loss on ALL the points, after
       the run, so that measuring the loss does not slow the timed loop down.

Words used below:
    point, example  one (x, y) pair of the data; the page calls it an example when the loop
                    looks at it
    slope w         how much the line rises per unit of x; intercept b: where it crosses x = 0
    mean squared error  the average of the squared misses (w × x + b − y)² over some points
    batch           the examples one step looks at; its size is the batch size
    step            one move: new numbers = old numbers − learning rate × gradient of the batch
    epoch           one pass through all the points: 1,000 ÷ batch size steps here
    shuffle         put the points in a new random order; "order" below says when
    generator (rng) a NumPy random number generator (np.random.Generator) made from a seed:
                    the same seed gives the same shuffles, so a run can be repeated exactly
"""

import time
from typing import NamedTuple

import numpy as np

# The line hidden in the data, and how far the points scatter around it. The page needs a
# problem whose answer is known before we start: then "how close did we get" has an answer.
TRUE_SLOPE = 3.0
TRUE_INTERCEPT = 2.0
NOISE = 1.0  # the standard deviation of the scatter: the typical miss of the true line
N_POINTS = 1_000

# The three ways to order the points between epochs (the `order` setting below).
EACH_EPOCH = "shuffle each epoch"  # a new random order before every epoch: the usual way
ONCE = "shuffle once"  # one random order, the same in every epoch
AS_GIVEN = "as given"  # never shuffle: the order the data came in


class Run(NamedTuple):
    """What minibatch_descent() writes down: one row per point of the walk (row 0 is the start)."""

    params: np.ndarray  # shape (steps + 1, 2): slope and intercept after each step
    seen: np.ndarray  # shape (steps + 1,): how many examples were looked at so far
    seconds: np.ndarray  # shape (steps + 1,): seconds since the loop started, after each step


def make_points(
    rng: np.random.Generator, n: int = N_POINTS, sort: bool = False
) -> tuple[np.ndarray, np.ndarray]:
    """Make n points scattered around the line y = 3x + 2.

    In:  a NumPy generator (the seed decides the points), how many points, and whether to sort
         them by x (data often arrives sorted: by time, by price, by customer number).
    Out: two arrays of n numbers, x and y.
    x is drawn from the normal distribution with mean 0 and spread 1, so it is already on a
    small, centred scale ('Gradient descent by hand' showed why inputs of very different sizes
    stretch the bowl). y is 3x + 2 plus a normal scatter of spread 1.
    Example: x = 0.5 gives y = 3.5 plus a miss, such as 3.5 + 0.8 = 4.3.
    """
    x = rng.normal(0.0, 1.0, size=n)
    y = TRUE_SLOPE * x + TRUE_INTERCEPT + rng.normal(0.0, NOISE, size=n)
    if sort:
        order = np.argsort(x, kind="stable")  # the positions that sort x, smallest first
        x, y = x[order], y[order]
    return x, y


def line_loss(w: float, b: float, x: np.ndarray, y: np.ndarray) -> float:
    """The mean squared error of the line w × x + b on the points (x, y).

    In:  the slope w, the intercept b, and the points. Out: one number, the loss.
    Example: points (0, 1) and (1, 4), line w = 2, b = 1: the line says 1 and 3, the misses
    are 0 and −1, the squares 0 and 1, the loss (0 + 1) ÷ 2 = 0.5.
    """
    miss = w * x + b - y  # one miss per point: what the line says minus the truth
    return float(np.mean(miss * miss))


def line_gradient(w: float, b: float, x: np.ndarray, y: np.ndarray) -> tuple[float, float]:
    """The gradient of line_loss(): the slope of the loss along w and along b.

    In:  the slope w, the intercept b, and the points (all of them, or one batch).
    Out: (slope along w, slope along b) = (2 × mean(miss × x), 2 × mean(miss)).
    Why: by the chain rule of 'Slopes: the derivative', the slope of (w × x + b − y)² along w
    is 2 × miss × x, and along b it is 2 × miss × 1. The loss averages over the points, so
    the slopes are averaged too.
    Example: the two points above with w = 2, b = 1: misses 0 and −1, so the slope along w is
    2 × (0 × 0 + (−1) × 1) ÷ 2 = −1 and along b 2 × (0 + (−1)) ÷ 2 = −1: both numbers should
    grow, which makes sense, since the line passes below the point (1, 4).
    """
    miss = w * x + b - y
    return 2.0 * float(np.mean(miss * x)), 2.0 * float(np.mean(miss))


def minibatch_descent(
    x: np.ndarray,
    y: np.ndarray,
    batch_size: int,
    learning_rate: float,
    epochs: int,
    rng: np.random.Generator,
    order: str = EACH_EPOCH,
    start: tuple[float, float] = (0.0, 0.0),
) -> Run:
    """Fit a line by gradient descent on batches: one step per batch, `epochs` passes in all.

    In:
        x, y           the points
        batch_size     how many points each step looks at: 1 is stochastic gradient descent
                       (SGD), len(x) is full-batch gradient descent, in between is mini-batch
        learning_rate  η: each step is −η × the gradient of the batch
        epochs         how many times to go through all the points
        rng            the generator that makes the shuffles (unused when order is AS_GIVEN)
        order          EACH_EPOCH, ONCE or AS_GIVEN (see the top of the file)
        start          the slope and intercept to start from; (0, 0) is a flat line at 0
    Out: a Run with the numbers after every step, the examples seen, and the clock.
    Example: 1,000 points, batch_size=10, epochs=5 gives 5 × 100 = 500 steps; run.seen ends at
    5,000 examples looked at.
    The last batch of an epoch is smaller when batch_size does not divide the number of points
    (the page uses sizes that divide 1,000, so every batch is full).
    """
    n = len(x)
    steps_per_epoch = -(-n // batch_size)  # n ÷ batch_size, rounded up
    total = epochs * steps_per_epoch
    # Room for every step, made before the loop starts, so that writing down a step costs
    # almost nothing and the clock measures the training, not the bookkeeping.
    params = np.empty((total + 1, 2))
    seen = np.zeros(total + 1, dtype=np.int64)
    seconds = np.zeros(total + 1)

    w, b = float(start[0]), float(start[1])  # Python numbers: cheaper than arrays of one number
    params[0] = (w, b)
    step = 0
    order_now = np.arange(n)  # the order of the points; AS_GIVEN keeps 0, 1, 2, ...
    if order == ONCE:
        order_now = rng.permutation(n)  # one random order, kept for every epoch
    elif order not in (EACH_EPOCH, AS_GIVEN):
        raise ValueError(f"unknown order {order!r}")

    # A full batch looks at every point at every step, so the order cannot change anything:
    # no shuffling, and no copy of the data per epoch, which would only cost time.
    full_batch = batch_size >= n

    began = time.perf_counter()  # the clock starts here
    for _ in range(epochs):
        if order == EACH_EPOCH and not full_batch:
            order_now = rng.permutation(n)  # a new random order of 0 .. n − 1 for this epoch
        # The points in this epoch's order, copied once per epoch. Then every batch below is a
        # slice, a view that copies nothing ('Broadcasting: math without loops').
        xs, ys = (x, y) if full_batch else (x[order_now], y[order_now])
        for first in range(0, n, batch_size):
            xb = xs[first : first + batch_size]  # this step's batch
            yb = ys[first : first + batch_size]
            # The gradient on the batch only: line_gradient() written out here, because a
            # function call per step would add to the time of the small batches.
            miss = w * xb + b - yb
            gw = 2.0 * float(np.mean(miss * xb))
            gb = 2.0 * float(np.mean(miss))
            # The step of 'Gradient descent by hand': against the gradient, times η.
            w -= learning_rate * gw
            b -= learning_rate * gb
            step += 1
            params[step] = (w, b)
            seen[step] = seen[step - 1] + len(xb)
            seconds[step] = time.perf_counter() - began
    return Run(params, seen, seconds)


def losses_along(run: Run, x: np.ndarray, y: np.ndarray) -> np.ndarray:
    """The loss on ALL the points after every step of a run, computed after the run.

    In:  a Run and the points. Out: one loss per row of run.params.
    Why after the run: computing the loss on all the points inside the loop would cost more
    than the step itself for small batches, and spoil the timing.
    How, fast: multiply out the square. (w x + b − y)² = w²x² + 2wbx + b² − 2wxy − 2by + y²,
    so its average over the points needs only five averages of the data, computed once:
    mean(x²), mean(x), mean(xy), mean(y), mean(y²). Then the loss of any line costs a few
    multiplications, however many points there are. (It agrees with line_loss() to about
    1e-15: batches.py checks it.)
    """
    xx, x1, xy = float(np.mean(x * x)), float(np.mean(x)), float(np.mean(x * y))
    y1, yy = float(np.mean(y)), float(np.mean(y * y))
    w, b = run.params[:, 0], run.params[:, 1]  # all the slopes, all the intercepts
    return w * w * xx + 2 * w * b * x1 + b * b - 2 * w * xy - 2 * b * y1 + yy
