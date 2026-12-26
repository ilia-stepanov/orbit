"""Tests for your mock round of 'Review: numbers and gradients'.

Run: uv run pytest gym/058-review-numbers-and-gradients
     (add -k row_shares, -k top_k or -k descent to run one task's tests)

They need no database and no graphics card: every table is made here, from a fixed seed.

What the tests check:
    1. row_shares() gives the same numbers as the loop on tables with empty hours, also on a
       square table (where a wrong axis gives no error), warns about nothing, leaves the
       caller's table alone, and returns decimal numbers.
    2. top_k_cosine() gives the same rows as scikit-learn's cosine_similarity sorted by hand,
       for many queries at once; keeps the lower row first on ties; treats vectors of zeros as
       cosine 0; works when k is bigger than the table; leaves the inputs alone.
    3. f() and gradient_f() give the values worked out by hand, the gradient agrees with the
       slope measured by nudging (the central difference), and gradient_descent() finds the
       bottom (2, −1), counts its steps as the page does, reports a walk that flies away and a
       walk that bounces for ever, and leaves the caller's start alone.

Words used below:
    pytest   the tool that finds the functions whose names start with test_ and runs them; a
             test fails when one of its assert lines is false
    assert   "this must be true": assert 2 + 2 == 4 passes, assert 2 + 2 == 5 fails
    approx   pytest.approx(x, abs=...): equal to x up to the given difference
    allclose np.allclose(a, b): every number of a equals the one of b up to a tiny rounding
    seed     the start value of a random number generator: the same seed, the same numbers
"""

import warnings

import numpy as np
import pytest
from sklearn.metrics.pairwise import cosine_similarity
from task import f, gradient_descent, gradient_f, row_shares, row_shares_loop, top_k_cosine

RNG_SEED = 58


def ride_counts(hours, zones, seed=RNG_SEED, empty_hours=(1,)):
    """A made-up table of rides per hour and zone, with some hours that had no ride at all."""
    rng = np.random.default_rng(seed)
    counts = rng.poisson(lam=3.0, size=(hours, zones))  # whole numbers 0, 1, 2, ... about 3
    for h in empty_hours:
        counts[h, :] = 0  # the app was down: nothing in any zone
    return counts


# --- task 1: row_shares ----------------------------------------------------------------------


def test_row_shares_matches_the_loop():
    counts = ride_counts(30, 7, empty_hours=(0, 13))
    got = row_shares(counts)
    assert np.asarray(got).shape == (30, 7), f"the shape should stay (30, 7), got {np.shape(got)}"
    assert np.allclose(got, row_shares_loop(counts)), "some shares differ from the loop's"


def test_row_shares_on_a_square_table():
    # 24 hours and 24 zones: dividing by a (24,) array of totals runs without an error here,
    # but divides each cell by the total of the wrong hour.
    counts = ride_counts(24, 24, seed=7, empty_hours=(3,))
    assert np.allclose(row_shares(counts), row_shares_loop(counts)), (
        "on a square table your shares differ from the loop's: is each count divided by the "
        "total of its own row? A (24,) array of totals lines up with the columns; "
        "keepdims=True or [:, None] makes it a column"
    )


def test_row_shares_rows_add_up_to_one_or_zero():
    counts = ride_counts(10, 5, empty_hours=(4,))
    sums = np.asarray(row_shares(counts)).sum(axis=1)
    expected = np.where(counts.sum(axis=1) > 0, 1.0, 0.0)
    assert np.allclose(sums, expected), f"rows should add up to 1 (or 0 when empty), got {sums}"


def test_row_shares_page_example():
    assert np.allclose(row_shares(np.array([[1, 3], [0, 0]])), [[0.25, 0.75], [0.0, 0.0]])


def test_row_shares_gives_no_warning_on_empty_hours():
    counts = ride_counts(6, 4, empty_hours=(2, 5))
    with warnings.catch_warnings():
        warnings.simplefilter("error")  # turn every warning into a failure
        try:
            row_shares(counts)
        except RuntimeWarning as warning:
            pytest.fail(
                f"NumPy warned: {warning}. np.where(...) computes both of its answers, "
                "so 0 / 0 is still computed; divide by a total in which 0 is replaced by 1, "
                "or use np.divide(..., where=...)"
            )


def test_row_shares_leaves_the_input_alone_and_gives_decimals():
    counts = ride_counts(5, 3)
    before = counts.copy()
    got = np.asarray(row_shares(counts))
    assert np.array_equal(counts, before), "row_shares() changed the caller's table"
    assert got.dtype == np.float64, f"shares are decimal numbers: float64, got {got.dtype}"


# --- task 2: top_k_cosine --------------------------------------------------------------------


def reference_top_k(table, queries, k):
    """The answer key: scikit-learn's cosines, then a full stable sort of each row."""
    scores = cosine_similarity(queries, table)  # (m, n); a vector of zeros gives 0
    return np.argsort(-scores, axis=1, kind="stable")[:, :k]


def test_top_k_matches_scikit_learn_for_many_queries():
    rng = np.random.default_rng(RNG_SEED)
    table = rng.normal(size=(500, 16))
    queries = rng.normal(size=(20, 16))
    got = np.asarray(top_k_cosine(table, queries, 5))
    assert got.shape == (20, 5), f"one row of 5 per query: shape (20, 5), got {got.shape}"
    assert np.array_equal(got, reference_top_k(table, queries, 5)), (
        "some rows differ from scikit-learn's: are the rows and the queries both divided by "
        "their lengths, and is each query's row sorted from the biggest cosine down?"
    )


def test_top_k_page_example():
    table = np.array([[1.0, 0.0], [0.0, 1.0], [1.0, 1.0]])
    got = np.asarray(top_k_cosine(table, np.array([[1.0, 0.1]]), 2))
    assert got.tolist() == [[0, 2]]


def test_top_k_ties_keep_the_lower_row_first():
    # rows 1, 3 and 4 all point the same way as the query: the same cosine, 1
    table = np.array([[0.0, 1.0], [2.0, 2.0], [1.0, 0.0], [5.0, 5.0], [1.0, 1.0]])
    got = np.asarray(top_k_cosine(table, np.array([[3.0, 3.0]]), 2))
    assert got.tolist() == [[1, 3]], f"equal cosines keep the lower row first: [[1, 3]], got {got}"
    # 40 rows tied for the best cosine: the top 5 must be the first five of them, in order
    many = np.vstack([np.tile([0.0, 1.0], (3, 1)), np.tile([1.0, 1.0], (40, 1))])
    got = np.asarray(top_k_cosine(many, np.array([[2.0, 2.0]]), 5))
    assert got.tolist() == [[3, 4, 5, 6, 7]], (
        f"40 rows tie for the best cosine; the lower rows come first: [[3, 4, 5, 6, 7]], got "
        f"{got.tolist()}. np.argpartition keeps the k best in no order, and a stable sort of "
        "equal values keeps that order"
    )


def test_top_k_zero_vectors_have_cosine_zero():
    table = np.array([[0.0, 0.0], [1.0, 0.0], [-1.0, 0.0]])
    queries = np.array([[1.0, 0.0], [0.0, 0.0]])
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        got = np.asarray(top_k_cosine(table, queries, 3))
    # query 0: row 1 (cosine 1), row 0 (0, the zero row), row 2 (−1)
    # query 1: a zero query has cosine 0 with every row, so the rows stay in order
    assert got.tolist() == [[1, 0, 2], [0, 1, 2]], f"got {got.tolist()}"


def test_top_k_with_k_bigger_than_the_table():
    rng = np.random.default_rng(1)
    table, queries = rng.normal(size=(4, 3)), rng.normal(size=(2, 3))
    got = np.asarray(top_k_cosine(table, queries, 10))
    assert got.shape == (2, 4), f"k = 10 on 4 rows gives all 4: shape (2, 4), got {got.shape}"
    assert np.array_equal(got, reference_top_k(table, queries, 4))


def test_top_k_leaves_the_inputs_alone():
    rng = np.random.default_rng(2)
    table, queries = rng.normal(size=(50, 4)), rng.normal(size=(3, 4))
    table_before, queries_before = table.copy(), queries.copy()
    top_k_cosine(table, queries, 3)
    assert np.array_equal(table, table_before), "top_k_cosine() changed the table"
    assert np.array_equal(queries, queries_before), "top_k_cosine() changed the queries"


# --- task 3: f, gradient_f, gradient_descent -------------------------------------------------


def central_gradient(func, p, h=1e-5):
    """The gradient measured by nudging each input up and down by h ('Slopes: the derivative')."""
    p = np.asarray(p, dtype=np.float64)
    g = np.zeros_like(p)
    for i in range(len(p)):
        up, down = p.copy(), p.copy()
        up[i] += h
        down[i] -= h
        g[i] = (func(up) - func(down)) / (2 * h)
    return g


def test_descent_f_values_worked_out_by_hand():
    assert float(f((1.0, 1.0))) == pytest.approx(0.0)  # 1 + 1 + 1 − 3
    assert float(f((2.0, -1.0))) == pytest.approx(-3.0)  # 4 − 2 + 1 − 6, the bottom
    assert float(f((0.0, 0.0))) == pytest.approx(0.0)
    assert float(f(np.array([3.0, 2.0]))) == pytest.approx(10.0)  # 9 + 6 + 4 − 9


def test_descent_gradient_agrees_with_nudging():
    rng = np.random.default_rng(RNG_SEED)
    for p in [np.array([0.0, 0.0]), np.array([2.0, -1.0]), *rng.normal(scale=3, size=(5, 2))]:
        formula = np.asarray(gradient_f(p), dtype=np.float64)
        nudged = central_gradient(f, p)
        assert formula.shape == (2,), f"the gradient has two numbers, got shape {formula.shape}"
        assert np.allclose(formula, nudged, atol=1e-6), (
            f"at {p} your gradient is {formula}, nudging measures {nudged}: "
            "work out ∂f/∂x with y held still, and ∂f/∂y with x held still"
        )


def test_descent_finds_the_bottom():
    point, steps, reason = gradient_descent(gradient_f, [0.0, 0.0], lr=0.1)
    assert reason == "converged", f"the walk should converge, it stopped with {reason!r}"
    assert np.allclose(point, [2.0, -1.0], atol=1e-5), f"the bottom is (2, −1), got {point}"
    assert 0 < steps < 10_000


def test_descent_counts_steps_like_the_page():
    # 'Gradient descent by hand': the bowl (x − 3)² from 0 with learning rate 0.1: 70 steps
    point, steps, reason = gradient_descent(lambda x: 2 * (x - 3), [0.0], lr=0.1)
    assert reason == "converged"
    assert steps == 70, f"the page's walk takes 70 steps, yours counted {steps}"
    assert float(point[0]) == pytest.approx(3.0, abs=1e-6)


def test_descent_start_at_the_bottom_takes_no_step():
    point, steps, reason = gradient_descent(gradient_f, [2.0, -1.0])
    assert (steps, reason) == (0, "converged")
    assert np.allclose(point, [2.0, -1.0])


def test_descent_reports_divergence():
    _, steps, reason = gradient_descent(gradient_f, [0.0, 0.0], lr=0.7)
    assert reason == "diverged", f"with lr = 0.7 the walk flies away, got {reason!r}"
    assert steps < 10_000, "a walk that flies away should stop early, not run out of steps"


def test_descent_reports_running_out_of_steps():
    # learning rate 1.0 on (x − 3)²: the walk bounces between 0 and 6 for ever
    _, steps, reason = gradient_descent(lambda x: 2 * (x - 3), [0.0], lr=1.0, max_steps=500)
    assert (steps, reason) == (500, "max_steps"), f"got {(steps, reason)}"


def test_descent_leaves_the_start_alone():
    start = np.array([0.0, 0.0])
    point, _, _ = gradient_descent(gradient_f, start, lr=0.1)
    assert np.array_equal(start, [0.0, 0.0]), "gradient_descent() changed the caller's start"
    assert isinstance(point, np.ndarray) and point.dtype == np.float64
