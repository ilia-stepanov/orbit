"""Tests for scratch.numbers.vectors ('Vectors: lists of numbers with a direction').

Every function is compared with a reference library on the same input:
    NumPy        np.linalg.norm (the norms), np.argsort (the order of the rows)
    SciPy        scipy.spatial.distance: cityblock (Manhattan), cosine (1 - cosine similarity)
    scikit-learn sklearn.metrics.pairwise: cosine_similarity, euclidean_distances,
                 manhattan_distances; sklearn.neighbors.NearestNeighbors (the k nearest rows)

No database, no graphics card. Words used below: a "fixture" is a function whose result
pytest hands to every test that names it; "approx" means equal up to a tiny rounding error.
"""

import math

import numpy as np
import pytest
from scipy.spatial import distance as sp_distance
from sklearn.metrics.pairwise import cosine_similarity as sk_cosine
from sklearn.metrics.pairwise import euclidean_distances, manhattan_distances
from sklearn.neighbors import NearestNeighbors

from scratch.numbers import vectors
from scratch.numbers.vectors import (
    angle_degrees,
    l1_norm,
    length,
    lp_norm,
    manhattan_distance,
    max_norm,
    row_scores,
    scalar_projection,
    top_k,
    top_k_loop,
)
from scratch.search import similarity


@pytest.fixture
def table():
    """500 random vectors of 8 numbers (seed 49): no two rows have the same score."""
    return np.random.default_rng(49).normal(size=(500, 8))


@pytest.fixture
def query():
    return np.random.default_rng(4949).normal(size=8)


# --- one source for the basic operations ----------------------------------------------------


def test_basic_operations_are_imported_not_copied():
    # The page's decision: dot, length, normalize, cosine live in scratch.search.similarity.
    for name in ("dot", "length", "normalize", "cosine_similarity", "euclidean_distance"):
        assert getattr(vectors, name) is getattr(similarity, name)


# --- norms ----------------------------------------------------------------------------------


def test_the_three_norms_of_a_box():
    box = [30, 10, 27]
    assert l1_norm(box) == 67.0  # the sum of the sides
    assert max_norm(box) == 30.0  # the longest side
    assert length(box) == pytest.approx(math.sqrt(900 + 100 + 729))  # the diagonal


def test_norms_against_numpy(table):
    for v in table[:20]:
        assert l1_norm(v) == pytest.approx(np.linalg.norm(v, ord=1))
        assert max_norm(v) == pytest.approx(np.linalg.norm(v, ord=np.inf))
        for p in (1, 1.5, 2, 3, math.inf):
            assert lp_norm(v, p) == pytest.approx(np.linalg.norm(v, ord=p))


def test_lp_norm_refuses_p_below_one():
    with pytest.raises(ValueError):
        lp_norm([1, 2], 0.5)


def test_norm_order_l_inf_le_l2_le_l1(table):
    # For every vector: the longest number <= the straight length <= the sum of sizes.
    for v in table:
        assert max_norm(v) <= length(v) + 1e-12 <= l1_norm(v) + 2e-12


# --- distances, angle, shadow ---------------------------------------------------------------


def test_manhattan_against_scipy_and_sklearn(table):
    assert manhattan_distance([1, 2], [4, 6]) == 7.0
    for a, b in zip(table[:20], table[20:40]):
        assert manhattan_distance(a, b) == pytest.approx(sp_distance.cityblock(a, b))
    assert manhattan_distance(table[0], table[1]) == pytest.approx(
        manhattan_distances(table[:1], table[1:2])[0, 0]
    )


def test_manhattan_refuses_different_shapes():
    with pytest.raises(ValueError):
        manhattan_distance([1, 2], [1, 2, 3])


def test_angle_of_page_examples():
    assert angle_degrees([3, 4], [4, 3]) == pytest.approx(16.2602, abs=1e-4)
    assert angle_degrees([1, 0], [0, 5]) == pytest.approx(90.0)
    assert angle_degrees([1, 2], [-2, -4]) == pytest.approx(180.0)
    # Same direction, different length: 0 degrees, up to rounding. arccos is touchy near 1:
    # a cosine off by 2e-16 (the last digit a float64 keeps) gives about 0.000001 degrees.
    assert angle_degrees([20, 20, 20], [40, 40, 40]) == pytest.approx(0.0, abs=1e-5)


def test_angle_against_scipy(table):
    for a, b in zip(table[:20], table[20:40]):
        cos = 1.0 - sp_distance.cosine(a, b)  # SciPy gives the cosine distance, 1 - cosine
        assert angle_degrees(a, b) == pytest.approx(math.degrees(math.acos(cos)))


def test_angle_refuses_zero_vector():
    with pytest.raises(ValueError):
        angle_degrees([0, 0], [1, 2])


def test_scalar_projection_is_a_shadow():
    assert scalar_projection([3, 4], [1, 0]) == pytest.approx(3.0)
    assert scalar_projection([3, 4], [10, 0]) == pytest.approx(3.0)  # only the direction counts
    assert scalar_projection([-3, 4], [1, 0]) == pytest.approx(-3.0)  # more than 90 degrees
    with pytest.raises(ValueError):
        scalar_projection([1, 2], [0, 0])


# --- one query against every row ------------------------------------------------------------


def test_row_scores_against_sklearn(table, query):
    q = query[None, :]  # scikit-learn wants a table of queries: one row
    assert np.allclose(row_scores(table, query, "cosine"), sk_cosine(table, q)[:, 0])
    assert np.allclose(row_scores(table, query, "dot"), table @ query)
    assert np.allclose(row_scores(table, query, "euclidean"), euclidean_distances(table, q)[:, 0])
    assert np.allclose(row_scores(table, query, "manhattan"), manhattan_distances(table, q)[:, 0])


def test_row_scores_refuses_bad_input(table):
    with pytest.raises(ValueError):
        row_scores(table, np.ones(3))
    with pytest.raises(ValueError):
        row_scores(table, np.ones(8), "hamming")


# --- the k most similar rows ----------------------------------------------------------------


@pytest.mark.parametrize("metric", ["cosine", "dot", "euclidean", "manhattan"])
def test_top_k_matches_full_sort_and_loop(table, query, metric):
    scores = row_scores(table, query, metric)
    order = np.argsort(-scores if vectors.METRICS[metric] else scores, kind="stable")
    rows, values = top_k(table, query, 10, metric)
    loop_rows, loop_values = top_k_loop(table, query, 10, metric)
    assert rows.tolist() == order[:10].tolist() == loop_rows
    assert np.allclose(values, loop_values)


@pytest.mark.parametrize("metric", ["euclidean", "manhattan", "cosine"])
def test_top_k_against_sklearn_nearest_neighbors(table, query, metric):
    model = NearestNeighbors(n_neighbors=10, metric=metric, algorithm="brute").fit(table)
    distances, rows = model.kneighbors(query[None, :])
    ours, values = top_k(table, query, 10, metric)
    assert ours.tolist() == rows[0].tolist()
    expected = 1.0 - distances[0] if metric == "cosine" else distances[0]  # cosine distance
    assert np.allclose(values, expected)


def test_ties_keep_the_lower_row_first():
    # Rows 1, 2 and 4 point the same way as the query: a three-way tie for first place.
    # Exact multiples of [1, 1] and the query itself give cosines of exactly 1.0.
    table = np.array([[1.0, 0.0], [1.0, 1.0], [2.0, 2.0], [0.0, 1.0], [5.0, 5.0], [1.0, 0.5]])
    rows, values = top_k(table, np.array([1.0, 1.0]), 2)
    assert rows.tolist() == [1, 2]
    assert top_k_loop(table, np.array([1.0, 1.0]), 2)[0] == [1, 2]
    assert np.allclose(values, 1.0)


def test_exclude_skips_the_query_row(table):
    rows, _ = top_k(table, table[7], 5, "euclidean", exclude=7)
    loop_rows, _ = top_k_loop(table, table[7], 5, "euclidean", exclude=7)
    assert 7 not in rows.tolist()
    assert rows.tolist() == loop_rows


def test_k_larger_than_the_table_and_k_zero(table, query):
    assert len(top_k(table[:3], query, 10)[0]) == 3
    assert len(top_k(table[:3], query, 10, exclude=0)[0]) == 2
    assert len(top_k(table, query, 0)[0]) == 0
    assert top_k_loop(table, query, 0) == ([], [])


def test_top_k_does_not_change_its_input(table, query):
    before = table.copy()
    top_k(table, query, 5, "cosine", exclude=3)
    assert np.array_equal(table, before)


def test_cosine_sees_shape_and_euclidean_sees_size():
    # The page's idea on three boxes: B is A made three times bigger, C is A's size but flat.
    boxes = np.array([[30.0, 10.0, 27.0], [90.0, 30.0, 81.0], [33.0, 3.0, 31.0]])
    a = boxes[0]
    assert top_k(boxes, a, 1, "cosine", exclude=0)[0].tolist() == [1]  # same proportions
    assert top_k(boxes, a, 1, "euclidean", exclude=0)[0].tolist() == [2]  # same size
