"""Tests for your task of 'Broadcasting: math without loops'.

Run: uv run pytest gym/051-broadcasting-math-without-loops

What the tests check:
    1. broadcast_shape() gives the same shape as numpy.broadcast_shapes, and refuses the
       shapes NumPy refuses.
    2. sq_dists_broadcast() and sq_dists_dot() give 25 for the page's example, agree with
       SciPy's cdist on random points, and never return a negative number.
    3. sq_dists_broadcast() and sq_dists_dot() contain no Python loop: on 2,000 x 2,000 pairs
       they must finish in under a second (the loops of sq_dists_loop need about 8 seconds).
    4. center_columns() agrees with scikit-learn's StandardScaler(with_std=False), and leaves
       the caller's table as it was, even when it gets a view of it.

Words used below:
    pytest   the tool that finds the functions whose names start with test_ and runs them; a
             test fails when one of its assert lines is false
    assert   "this must be true": assert 2 + 2 == 4 passes, assert 2 + 2 == 5 fails
    cdist    SciPy's function for the distance between every pair of rows of two tables
    scikit-learn   a well-known machine learning library; here only the reference
"""

import time

import numpy as np
import pytest
from scipy.spatial.distance import cdist
from sklearn.preprocessing import StandardScaler
from task import broadcast_shape, center_columns, sq_dists_broadcast, sq_dists_dot


@pytest.fixture
def points():
    """Two tables of random points, 40 x 3 and 25 x 3 (the same every run: seed 51)."""
    rng = np.random.default_rng(51)
    return rng.normal(size=(40, 3)) * 10, rng.normal(size=(25, 3)) * 10


# --- gap 1: the rule -----------------------------------------------------------------------


@pytest.mark.parametrize(
    ("shape_a", "shape_b"),
    [
        ((5000, 1), (1, 5000)),
        ((4, 3), (3,)),
        ((3, 1), (4,)),
        ((5000, 1, 2), (1, 5000, 2)),
        ((2, 3), (2, 3)),
    ],
)
def test_broadcast_shape_agrees_with_numpy(shape_a, shape_b):
    expected = np.broadcast_shapes(shape_a, shape_b)
    assert broadcast_shape(shape_a, shape_b) == expected, f"{shape_a} and {shape_b} give {expected}"


@pytest.mark.parametrize(
    ("shape_a", "shape_b"), [((5000,), (3,)), ((4, 3), (4,)), ((2, 3), (3, 2))]
)
def test_broadcast_shape_refuses_shapes_that_do_not_fit(shape_a, shape_b):
    with pytest.raises(ValueError):
        broadcast_shape(shape_a, shape_b)


# --- gaps 2 and 3: squared distances -------------------------------------------------------


@pytest.mark.parametrize("func", [sq_dists_broadcast, sq_dists_dot])
def test_the_page_example(func):
    a = np.array([[0.0, 0.0], [3.0, 4.0]])
    assert np.allclose(func(a, a), [[0.0, 25.0], [25.0, 0.0]]), f"got {func(a, a).tolist()}"


@pytest.mark.parametrize("func", [sq_dists_broadcast, sq_dists_dot])
def test_agrees_with_scipy(points, func):
    a, b = points
    result = func(a, b)
    assert result.shape == (40, 25), f"the shape must be (40, 25), got {result.shape}"
    assert np.allclose(result, cdist(a, b, "sqeuclidean"))


def test_the_trick_is_clipped_at_zero():
    a = np.random.default_rng(0).normal(size=(300, 3)) * 1000 + 1e5  # far from 0: rounding bites
    assert (sq_dists_dot(a, a) >= 0).all(), "use np.maximum(..., 0.0)"


@pytest.mark.parametrize("func", [sq_dists_broadcast, sq_dists_dot])
def test_no_python_loop(func):
    a = np.random.default_rng(1).normal(size=(2000, 2))
    start = time.perf_counter()
    func(a, a)
    assert time.perf_counter() - start < 1.0, "too slow: is there a Python loop left?"


# --- gap 4: centering, and the view trap ---------------------------------------------------


def test_center_columns_agrees_with_sklearn(points):
    a, _ = points
    assert np.allclose(center_columns(a), StandardScaler(with_std=False).fit_transform(a))


def test_center_columns_leaves_the_callers_table_alone(points):
    a, _ = points
    before = a.copy()
    center_columns(a[:10])  # a slice is a view of a
    assert np.array_equal(a, before), "the caller's table changed: did you use -= ?"
