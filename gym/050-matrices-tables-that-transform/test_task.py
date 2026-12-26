"""Tests for your task of 'Matrices: tables that transform'.

Run: uv run pytest gym/050-matrices-tables-that-transform

What the tests check:
    1. check_shapes() gives (n, p) for (n x m) and (m x p), and raises a ValueError that names
       the columns and the rows when they do not fit.
    2. matvec() gives the page's examples (the order of the shop) and agrees with NumPy's @.
    3. matmul() gives the page's example, agrees with NumPy's @ for many shapes (square and
       not), refuses shapes that do not fit, and shows that the order of a product matters.
    4. transpose() swaps rows and columns, agrees with NumPy's .T, and two transposes give
       the matrix back.
    5. The identity matrix changes nothing.

Words used below:
    pytest        the tool that finds the functions whose names start with test_ and runs them;
                  a test fails when one of its assert lines is false
    assert        "this must be true": assert 2 + 2 == 4 passes, assert 2 + 2 == 5 fails
    np.allclose   True when two arrays are equal up to tiny rounding differences
    pytest.raises "the code inside must raise this error"; match= checks the error's message
"""

import numpy as np
import pytest
from task import check_shapes, identity, matmul, matvec, transpose


@pytest.fixture
def rng():
    """A random number generator that gives the same numbers every run (seed 50)."""
    return np.random.default_rng(50)


# --- gap 1: the shapes -------------------------------------------------------------------


def test_check_shapes_gives_the_shape_of_the_product():
    assert check_shapes((2, 3), (3, 4)) == (2, 4), "(n x m) times (m x p) gives (n x p)"
    assert check_shapes((3, 1), (1, 3)) == (3, 3)
    assert check_shapes((1, 5), (5, 1)) == (1, 1)


def test_check_shapes_names_the_numbers_that_do_not_match():
    with pytest.raises(ValueError, match="left matrix has 3 columns but the right one has 2 rows"):
        check_shapes((3, 3), (2, 3))


# --- gap 2: matrix times vector -----------------------------------------------------------


def test_matvec_of_the_page():
    assert np.allclose(matvec([[1, 2], [3, 4]], [5, 6]), [17, 39])
    per_unit = [[47.99, 71.00, 70.00], [14.36, 13.52, 6.76], [7.85, 5.30, 5.30]]
    assert np.allclose(matvec(per_unit, [2, 2, 1]), [307.98, 62.52, 31.60])


def test_matvec_agrees_with_numpy(rng):
    m, v = rng.normal(size=(6, 4)), rng.normal(size=4)
    ours = matvec(m.tolist(), v.tolist())
    assert len(ours) == 6, "one number per row of the matrix"
    assert np.allclose(ours, m @ v)


# --- gap 3: matrix times matrix -----------------------------------------------------------


def test_matmul_of_the_page():
    assert np.allclose(matmul([[1, 2], [3, 4]], [[5, 6], [7, 8]]), [[19, 22], [43, 50]])


@pytest.mark.parametrize(("n", "m", "p"), [(1, 1, 1), (2, 3, 4), (4, 3, 2), (5, 1, 3), (3, 6, 1)])
def test_matmul_agrees_with_numpy(rng, n, m, p):
    a, b = rng.normal(size=(n, m)), rng.normal(size=(m, p))
    ours = np.array(matmul(a.tolist(), b.tolist()))
    assert ours.shape == (n, p), f"expected shape {(n, p)}, got {ours.shape}"
    assert np.allclose(ours, a @ b)


def test_matmul_refuses_shapes_that_do_not_fit():
    with pytest.raises(ValueError, match="3 columns but the right one has 2 rows"):
        matmul([[1, 2, 3], [4, 5, 6], [7, 8, 9]], [[1, 2, 3], [4, 5, 6]])


def test_the_order_of_a_product_matters():
    turn, stretch = [[0, -1], [1, 0]], [[2, 0], [0, 1]]
    assert np.allclose(matvec(matmul(turn, stretch), [1, 0]), [0, 2]), "stretch, then turn"
    assert np.allclose(matvec(matmul(stretch, turn), [1, 0]), [0, 1]), "turn, then stretch"


# --- gap 4: transpose ----------------------------------------------------------------------


def test_transpose_of_the_page():
    assert np.allclose(transpose([[1, 2, 3], [4, 5, 6]]), [[1, 4], [2, 5], [3, 6]])


def test_transpose_agrees_with_numpy(rng):
    m = rng.normal(size=(3, 5))
    assert np.allclose(transpose(m.tolist()), m.T)
    assert np.allclose(transpose(transpose(m.tolist())), m), "two transposes give m back"


def test_orders_as_rows_need_a_transpose():
    per_unit = [[47.99, 71.00, 70.00], [14.36, 13.52, 6.76], [7.85, 5.30, 5.30]]
    orders_as_rows = [[2, 2, 1], [1, 0, 3]]
    totals = matmul(orders_as_rows, transpose(per_unit))
    assert np.allclose(totals, [[307.98, 62.52, 31.60], [257.99, 34.64, 23.75]])


# --- given: the identity -------------------------------------------------------------------


def test_identity_changes_nothing(rng):
    a = rng.normal(size=(3, 4)).tolist()
    assert np.allclose(matmul(identity(3), a), a)
    assert np.allclose(matmul(a, identity(4)), a)
