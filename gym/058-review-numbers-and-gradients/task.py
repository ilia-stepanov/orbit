"""Your mock ML coding round for 'Review: numbers and gradients': three tasks from a blank file.

This file is empty on purpose. A blank-file exercise gives you only what an interviewer would
give you: the names of the functions, what goes in, what comes out, and the rules. Every body
below is `raise NotImplementedError`: replace it with your code, against the clock of the
iteration page (5 + 6 + 9 minutes). Only NumPy, no scikit-learn, no SciPy, no PyTorch.

When the timer rings (or when you want to check a task), run, from the project folder (~/orbit):

    uv run pytest gym/058-review-numbers-and-gradients

The tests compare your answers with the slow loop, with scikit-learn and with answers worked
out by hand. Run one task's tests alone with -k: `-k row_shares`, `-k top_k` or `-k descent`.
The model answers are at the end of the iteration page, under "Answers: practice".

The three tasks:
    1. row_shares(): the loop row_shares_loop() (given) as NumPy code without a Python loop.
    2. top_k_cosine(): for every query, the k rows of a table most similar to it.
    3. f(), gradient_f() and gradient_descent(): the lowest point of a new function.

Words used below:
    NumPy array   NumPy's table of numbers; its shape (n, m) says n rows and m columns
    share         a part of a whole: 3 rides of 12 in one hour is a share of 3 / 12 = 0.25
    cosine similarity   how alike two directions are: the dot product (multiply number by
                  number, add up) divided by both lengths; 1 = the same direction, 0 = a
                  right angle; for a vector of zeros we use 0, as scikit-learn does
    top k         the k best, best first
    gradient      the slopes of a function, one per input; it points uphill
    learning rate the number the gradient is multiplied by in one step, such as 0.1
    tolerance     how small the gradient's length must be to count as zero: 1e-6 is 0.000001
"""

import numpy as np

# ---------------------------------------------------------------------------- task 1 (5 min)


def row_shares_loop(counts):
    """GIVEN, do not change: the slow version that task 1 asks you to rewrite.

    In:  counts, a table of whole numbers of shape (hours, zones): the rides that started in
         each zone in each hour.
    Out: a new table of decimal numbers, the same shape: each count divided by the total of
         its row (its hour), so that every row adds up to 1. An hour with no rides at all
         gets a row of zeros.
    Example: [[1, 3], [0, 0]] gives [[0.25, 0.75], [0.0, 0.0]].
    """
    counts = np.asarray(counts)
    hours, zones = counts.shape
    out = np.zeros((hours, zones))
    for i in range(hours):  # every hour ...
        total = 0
        for j in range(zones):  # ... add up its rides
            total += counts[i, j]
        for j in range(zones):  # ... then divide each zone's rides by the hour's total
            out[i, j] = counts[i, j] / total if total > 0 else 0.0
    return out


def row_shares(counts):
    """Task 1: the same answer as row_shares_loop(), with no Python loop.

    In:  counts, shape (hours, zones), whole numbers that are 0 or more.
    Out: a new array of float64, shape (hours, zones). The caller's table must not change, and
         a row of zeros must give zeros without any warning from NumPy.
    """
    raise NotImplementedError("task 1: write row_shares()")


# ---------------------------------------------------------------------------- task 2 (6 min)


def top_k_cosine(table, queries, k):
    """Task 2: for every query, the k rows of the table with the highest cosine similarity.

    In:  table, shape (n, d): n rows of d numbers; queries, shape (m, d): m questions of the
         same d numbers; k, a whole number of at least 1.
    Out: a NumPy array of whole numbers, shape (m, min(k, n)): row i holds the row numbers of
         the table most similar to query i, best first.
    Rules: a vector of zeros (in the table or among the queries) has cosine 0 with everything;
         equal cosines keep the lower row number first; the inputs must not change.
    Example: table [[1, 0], [0, 1], [1, 1]], queries [[1, 0.1]], k = 2 gives [[0, 2]].
    """
    raise NotImplementedError("task 2: write top_k_cosine()")


# ---------------------------------------------------------------------------- task 3 (9 min)


def f(p):
    """Task 3, part 1: the function f(x, y) = x² + x·y + y² − 3x.

    In:  p, a point (x, y): a list or array of two numbers.
    Out: f at that point, one float. Example: f((1, 1)) = 1 + 1 + 1 − 3 = 0.
    """
    raise NotImplementedError("task 3: write f()")


def gradient_f(p):
    """Task 3, part 2: the gradient of f, worked out by hand: (∂f/∂x, ∂f/∂y).

    In:  p, a point (x, y).
    Out: a NumPy array of two floats.
    """
    raise NotImplementedError("task 3: write gradient_f()")


def gradient_descent(gradient, start, lr=0.1, tol=1e-6, max_steps=10_000):
    """Task 3, part 3: walk downhill from `start` with steps against the gradient.

    In:  gradient, a function that takes a point (a NumPy array) and returns the gradient
         there, an array of the same shape; start, the first point (a list or array, of any
         length); lr, the learning rate; tol, the tolerance; max_steps, the most steps.
    Out: (point, steps, reason).
         point   the last point, a new NumPy array of float64 (the caller's start must not
                 change)
         steps   how many steps (updates of the point) were made
         reason  "converged" when the gradient's length was at most tol (checked before each
                 step, so a start at the bottom gives 0 steps); "diverged" as soon as the
                 gradient's length is not a finite number or is more than 1e6 times its length
                 at the start; "max_steps" when max_steps steps were made without either
    Example: for the bowl (x − 3)², gradient 2(x − 3), from [0.0] with lr = 0.1, the walk
         ends at about 3 after 70 steps, reason "converged".
    """
    raise NotImplementedError("task 3: write gradient_descent()")
