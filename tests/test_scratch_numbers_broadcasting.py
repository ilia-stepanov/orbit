"""Tests for scratch.numbers.broadcasting, the math without loops of 'Broadcasting: math without loops'.

The references:
    - NumPy: numpy.broadcast_shapes (the broadcasting rule) and numpy.mean.
    - scikit-learn: sklearn.metrics.pairwise_distances (the distance between every pair of
      rows), sklearn.metrics.pairwise.haversine_distances (the same on a ball, in radians) and
      sklearn.preprocessing.StandardScaler(with_std=False) (centering the columns).
    - SciPy: scipy.spatial.distance.cdist with "sqeuclidean" (every squared distance).
    - Orbit's own distance_km() of the delivery model, for one pair at a time.
The same input goes into our function and into the reference, and the answers must agree.
No test needs a graphics card, a model or a database.
"""

import numpy as np
import pytest
from scipy.spatial.distance import cdist
from sklearn.metrics import pairwise_distances as sk_pairwise_distances
from sklearn.metrics.pairwise import haversine_distances
from sklearn.preprocessing import StandardScaler

from orbit.models.delivery.features import distance_km
from scratch.numbers.broadcasting import (
    EARTH_RADIUS_KM,
    broadcast_shape,
    center_columns,
    haversine_loop,
    haversine_matrix,
    pairwise_distances,
    pairwise_sq_dists_broadcast,
    pairwise_sq_dists_dot,
    pairwise_sq_dists_loop,
)


@pytest.fixture
def points():
    """Two tables of random points: 30 and 20 points of 3 numbers (the same every run)."""
    rng = np.random.default_rng(51)
    return rng.normal(size=(30, 3)) * 100, rng.normal(size=(20, 3)) * 100


@pytest.fixture
def places():
    """25 random map positions inside Brazil's box of latitudes and longitudes, in degrees."""
    rng = np.random.default_rng(51)
    return rng.uniform(-33.7, 5.2, size=25), rng.uniform(-73.9, -34.8, size=25)


# --- the broadcasting rule -----------------------------------------------------------------


@pytest.mark.parametrize(
    "shapes",
    [
        [(5000, 1), (1, 5000)],
        [(5000, 1, 2), (1, 5000, 2)],
        [(4, 3), (3,)],
        [(3, 1), (4,)],
        [(8, 1, 6, 1), (7, 1, 5)],
        [(5,), ()],
        [(2, 1), (1, 3), (1,)],
    ],
)
def test_broadcast_shape_agrees_with_numpy(shapes):
    assert broadcast_shape(*shapes) == np.broadcast_shapes(*shapes)


@pytest.mark.parametrize("shapes", [[(5000,), (3,)], [(4, 3), (4,)], [(2, 3), (3, 2)]])
def test_broadcast_shape_refuses_what_numpy_refuses(shapes):
    with pytest.raises(ValueError):
        np.broadcast_shapes(*shapes)
    with pytest.raises(ValueError):
        broadcast_shape(*shapes)


def test_the_silent_trap_of_a_row_and_a_column():
    """(n,) minus (n, 1) is not an error: it is a whole (n, n) table."""
    y_true = np.array([1.0, 2.0, 3.0])
    y_pred = y_true.reshape(3, 1)  # the same numbers, as a column
    assert broadcast_shape(y_true.shape, y_pred.shape) == (3, 3)
    assert (y_true - y_pred).shape == (3, 3)
    assert np.mean((y_true - y_pred) ** 2) == pytest.approx(12 / 9)  # not 0


# --- squared distances, three ways ---------------------------------------------------------


def test_the_page_example():
    a = np.array([[0.0, 0.0], [3.0, 4.0]])
    expected = np.array([[0.0, 25.0], [25.0, 0.0]])
    for func in (pairwise_sq_dists_loop, pairwise_sq_dists_broadcast, pairwise_sq_dists_dot):
        assert np.allclose(func(a, a), expected), func.__name__


@pytest.mark.parametrize(
    "func", [pairwise_sq_dists_loop, pairwise_sq_dists_broadcast, pairwise_sq_dists_dot]
)
def test_squared_distances_agree_with_scipy(points, func):
    a, b = points
    result = func(a, b)
    assert result.shape == (30, 20)
    assert np.allclose(result, cdist(a, b, "sqeuclidean"))


def test_the_trick_never_goes_below_zero():
    """Points far from 0: without the clip, rounding gives small negative squared distances."""
    a = np.random.default_rng(0).normal(size=(500, 3)) * 1000 + 1e5
    sq = np.sum(a * a, axis=1, keepdims=True)
    unclipped = sq + sq.T - 2 * (a @ a.T)
    assert (unclipped < 0).any(), "the formula without the clip goes below 0 here"
    assert (pairwise_sq_dists_dot(a, a) >= 0).all()


def test_distances_agree_with_sklearn(points):
    a, b = points
    assert np.allclose(pairwise_distances(a, b), sk_pairwise_distances(a, b))
    # Small blocks of rows must give the same answer as one big block.
    assert np.allclose(pairwise_distances(a, b, block_rows=7), sk_pairwise_distances(a, b))
    # Compared with itself: the diagonal is exactly 0 and the table is symmetric.
    self_distances = pairwise_distances(a, block_rows=4)
    assert (np.diag(self_distances) == 0).all()
    assert np.allclose(self_distances, self_distances.T)
    assert np.allclose(self_distances, sk_pairwise_distances(a))


# --- distances on the Earth ----------------------------------------------------------------


def test_sao_paulo_to_rio():
    km = haversine_matrix([-23.55], [-46.63], [-22.91], [-43.17])[0, 0]
    assert km == pytest.approx(361, abs=2)


def test_haversine_agrees_with_sklearn(places):
    lat, lng = places
    radians = np.radians(np.column_stack([lat, lng]))  # scikit-learn wants (latitude, longitude)
    expected = haversine_distances(radians) * EARTH_RADIUS_KM  # its answer is for a radius of 1
    assert np.allclose(haversine_matrix(lat, lng), expected)
    assert np.allclose(haversine_loop(lat, lng), expected)


def test_haversine_agrees_with_orbits_distance_km(places):
    lat, lng = places
    table = haversine_matrix(lat[:10], lng[:10], lat[10:], lng[10:])
    for i in range(10):
        for j in range(15):
            assert table[i, j] == pytest.approx(
                distance_km(lat[i], lng[i], lat[10 + j], lng[10 + j])
            )


def test_opposite_sides_of_the_earth_give_half_the_circle():
    km = haversine_matrix([10.0], [20.0], [-10.0], [-160.0])[0, 0]
    assert km == pytest.approx(np.pi * EARTH_RADIUS_KM)
    assert not np.isnan(km)


# --- centering columns, and the view trap --------------------------------------------------


def test_center_columns_agrees_with_sklearn(points):
    a, _ = points
    expected = StandardScaler(with_std=False).fit_transform(a)
    assert np.allclose(center_columns(a), expected)
    assert np.allclose(center_columns(a).mean(axis=0), 0.0)


def test_center_columns_does_not_change_the_callers_table(points):
    a, _ = points
    original = a.copy()
    view = a[:10]  # a view: the same memory as the first 10 rows of a
    assert np.shares_memory(view, a)
    result = center_columns(view)
    assert np.array_equal(a, original), "the caller's table must stay as it was"
    assert not np.shares_memory(result, a)
