"""Tests for scratch.numbers.matrices, the matrices of 'Matrices: tables that transform'.

The references:
    - NumPy: the `@` operator (numpy.matmul), numpy.transpose, numpy.eye (the identity
      matrix), and the error NumPy raises when two shapes do not fit.
    - SciPy: scipy.spatial.transform.Rotation, a well-known library's rotation matrices.
The same input goes into our function and into the reference, and the answers must agree.
No test needs a graphics card, a model or a database, and none depends on the server's speed.
"""

import numpy as np
import pytest
from scipy.spatial.transform import Rotation

from scratch.numbers.matrices import (
    count_operations,
    identity,
    matmul,
    matmul_shape,
    matvec,
    rotation_2d,
    scaling_2d,
    shape,
    transpose,
)


@pytest.fixture
def rng():
    """A random number generator that gives the same numbers on every run (seed 50)."""
    return np.random.default_rng(50)


# --- the worked examples of the page, with small numbers ----------------------------------


def test_worked_examples_of_the_page():
    assert np.allclose(matvec([[1, 2], [3, 4]], [5, 6]), [17, 39])
    assert np.allclose(matmul([[1, 2], [3, 4]], [[5, 6], [7, 8]]), [[19, 22], [43, 50]])
    assert np.allclose(transpose([[1, 2, 3], [4, 5, 6]]), [[1, 4], [2, 5], [3, 6]])
    assert np.allclose(identity(2), [[1, 0], [0, 1]])


def test_the_order_of_the_shop():
    # Order 168d3552... of the shop: 2 + 2 + 1 units of three housewares products.
    per_unit = [[47.99, 71.00, 70.00], [14.36, 13.52, 6.76], [7.85, 5.30, 5.30]]
    totals = matvec(per_unit, [2, 2, 1])
    assert np.allclose(totals, [307.98, 62.52, 31.60]), "price, freight, weight in kg"


# --- against NumPy -------------------------------------------------------------------------


@pytest.mark.parametrize(("n", "m", "p"), [(1, 1, 1), (2, 3, 4), (5, 1, 3), (7, 6, 1), (16, 9, 12)])
def test_matmul_agrees_with_numpy(rng, n, m, p):
    a, b = rng.normal(size=(n, m)), rng.normal(size=(m, p))
    ours = matmul(a, b)
    assert ours.shape == (n, p), "(n x m) times (m x p) gives (n x p)"
    assert np.allclose(ours, a @ b)


def test_matmul_takes_lists_and_whole_numbers():
    assert np.array_equal(matmul([[2]], [[3]]), np.array([[6.0]]))
    assert matmul([[1, 2, 3]], [[1], [1], [1]]).shape == (1, 1)  # a row times a column
    assert matmul([[1], [1]], [[1, 2, 3]]).shape == (2, 3)  # a column times a row


def test_matvec_agrees_with_numpy(rng):
    m, v = rng.normal(size=(8, 5)), rng.normal(size=5)
    ours = matvec(m, v)
    assert ours.shape == (8,)
    assert np.allclose(ours, m @ v)


def test_transpose_agrees_with_numpy(rng):
    m = rng.normal(size=(3, 7))
    assert np.array_equal(transpose(m), np.transpose(m))
    assert np.array_equal(transpose(transpose(m)), m), "two transposes give the matrix back"


def test_transpose_of_a_product_reverses_the_order(rng):
    a, b = rng.normal(size=(3, 4)), rng.normal(size=(4, 2))
    assert np.allclose(transpose(matmul(a, b)), matmul(transpose(b), transpose(a)))


def test_identity_agrees_with_numpy_and_changes_nothing(rng):
    for n in (1, 2, 5):
        assert np.array_equal(identity(n), np.eye(n))
    a = rng.normal(size=(4, 3))
    assert np.allclose(matmul(identity(4), a), a)
    assert np.allclose(matmul(a, identity(3)), a)


def test_order_of_a_product_matters():
    a, b = [[1, 2], [3, 4]], [[0, 1], [1, 0]]
    assert not np.allclose(matmul(a, b), matmul(b, a))


# --- shapes and their errors -----------------------------------------------------------------


def test_shape_and_matmul_shape():
    assert shape([[1, 2, 3], [4, 5, 6]]) == (2, 3)
    assert shape(np.zeros((4, 1))) == (4, 1)
    assert matmul_shape((2, 3), (3, 4)) == (2, 4)


def test_a_shape_mismatch_gives_a_clear_error_where_numpy_also_refuses():
    orders_as_rows = np.ones((2, 3))  # 2 orders, one per row, 3 products
    per_unit = np.ones((3, 3))
    with pytest.raises(ValueError, match="mismatch"):  # NumPy refuses too, in its own words
        per_unit @ orders_as_rows
    with pytest.raises(ValueError, match=r"3 columns but the right one has 2 rows"):
        matmul(per_unit, orders_as_rows)
    with pytest.raises(ValueError, match="transpose"):
        matmul(per_unit, orders_as_rows)
    assert np.allclose(matmul(per_unit, transpose(orders_as_rows)), per_unit @ orders_as_rows.T)


def test_matvec_refuses_a_vector_of_the_wrong_length():
    with pytest.raises(ValueError, match="2 columns but the right one has 3 rows"):
        matvec([[1, 2], [3, 4]], [1, 2, 3])
    with pytest.raises(ValueError, match="1-D"):
        matvec([[1, 2], [3, 4]], [[1, 2]])


def test_tables_that_are_not_matrices_are_refused():
    with pytest.raises(ValueError, match="same length"):
        matmul([[1, 2], [3]], [[1], [2]])
    with pytest.raises(ValueError, match="vector"):
        shape([1, 2, 3])
    with pytest.raises(ValueError, match="at least one row"):
        shape([])
    with pytest.raises(ValueError, match="2 dimensions"):
        shape(np.zeros((2, 2, 2)))
    with pytest.raises(ValueError):
        identity(0)


# --- counting the work -------------------------------------------------------------------------


def test_count_operations():
    assert count_operations(2, 3, 4) == (24, 16)  # 8 results, each 3 products and 2 sums
    assert count_operations(1000, 1000, 1000) == (1_000_000_000, 999_000_000)


# --- turning and stretching points -----------------------------------------------------------


@pytest.mark.parametrize("degrees", [0, 30, 90, 180, 270, -45])
def test_rotation_agrees_with_scipy(degrees):
    reference = Rotation.from_euler("z", degrees, degrees=True).as_matrix()[:2, :2]
    assert np.allclose(rotation_2d(degrees), reference)


def test_rotation_and_scaling_move_points_as_the_page_says():
    assert np.allclose(rotation_2d(90) @ [1, 0], [0, 1])
    assert np.allclose(scaling_2d(2, 1) @ [1, 1], [2, 1])
    turn, stretch = rotation_2d(90), scaling_2d(2, 1)
    # Stretch first, then turn: (1, 0) -> (2, 0) -> (0, 2). Turn first: (1, 0) -> (0, 1) -> (0, 1).
    assert np.allclose(matmul(turn, stretch) @ [1, 0], [0, 2])
    assert np.allclose(matmul(stretch, turn) @ [1, 0], [0, 1])
    # A rotation keeps lengths: the length of every point stays the same.
    points = np.array([[3.0, 4.0], [1.0, -2.0], [0.5, 0.5]])
    turned = points @ transpose(rotation_2d(30))  # points as rows: multiply by the transpose
    assert np.allclose(np.linalg.norm(turned, axis=1), np.linalg.norm(points, axis=1))
