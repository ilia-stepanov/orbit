"""Tests for your task of 'Vectors: lists of numbers with a direction'.

Run: uv run pytest gym/049-vectors-lists-of-numbers-with-a-direction

What the tests check:
    1. l1_norm() gives the page's examples (67 for the box, 7 for [3, -4]) and agrees with
       NumPy's np.linalg.norm(v, ord=1).
    2. angle_degrees() gives the page's examples (16.26, 90 and 180 degrees), survives a
       cosine that rounding pushed above 1, and agrees with SciPy's cosine distance.
    3. top_k_loop() gives the toy example, keeps ties in row order, and agrees with a full
       sort by NumPy on random vectors of 1024 numbers (the size of a text embedding).
    4. top_k_numpy() gives the same rows as the loop, and the same rows as scikit-learn's
       NearestNeighbors with the cosine metric.

Words used below:
    pytest   the tool that finds the functions whose names start with test_ and runs them; a
             test fails when one of its assert lines is false
    assert   "this must be true": assert 2 + 2 == 4 passes, assert 2 + 2 == 5 fails
    approx   pytest.approx(x): equal to x up to a tiny rounding difference
    SciPy, scikit-learn   well-known libraries for science and machine learning; here only
             the references to compare with
"""

import math

import numpy as np
import pytest
from scipy.spatial import distance as sp_distance
from sklearn.neighbors import NearestNeighbors
from task import angle_degrees, l1_norm, top_k_loop, top_k_numpy

TOY = np.array([[1.0, 0.0], [3.0, 3.0], [0.0, 2.0]])


@pytest.fixture
def embeddings():
    """300 random vectors of 1024 numbers and one query (the same every run: seed 49)."""
    rng = np.random.default_rng(49)
    return rng.normal(size=(300, 1024)), rng.normal(size=1024)


# --- gap 1: the L1 norm --------------------------------------------------------------------


def test_l1_norm_of_the_box():
    assert l1_norm([30, 10, 27]) == pytest.approx(67.0), "30 + 10 + 27 = 67"


def test_l1_norm_drops_minus_signs():
    assert l1_norm([3, -4]) == pytest.approx(7.0), "|3| + |-4| = 3 + 4 = 7, not -1"


def test_l1_norm_against_numpy(embeddings):
    table, _ = embeddings
    for v in table[:10]:
        assert l1_norm(v) == pytest.approx(np.linalg.norm(v, ord=1))


# --- gap 2: the angle ----------------------------------------------------------------------


def test_angle_of_the_page_example():
    assert angle_degrees([3, 4], [4, 3]) == pytest.approx(16.26, abs=0.01)


def test_right_angle_and_opposite():
    assert angle_degrees([1, 0], [0, 5]) == pytest.approx(90.0)
    assert angle_degrees([1, 2], [-2, -4]) == pytest.approx(180.0)


def test_angle_survives_a_cosine_above_one():
    # The cosine of [1, 1, 1] and [2, 2, 2] comes out as 1.0000000000000002.
    assert angle_degrees([1, 1, 1], [2, 2, 2]) == pytest.approx(0.0, abs=1e-5)


def test_angle_against_scipy(embeddings):
    table, query = embeddings
    for row in table[:10]:
        cosine = 1.0 - sp_distance.cosine(row, query)  # SciPy gives 1 - cosine
        assert angle_degrees(row, query) == pytest.approx(math.degrees(math.acos(cosine)))


# --- gap 3: the loop -----------------------------------------------------------------------


def test_loop_on_the_toy_table():
    assert top_k_loop(TOY, [1.0, 1.0], 2) == [1, 0], "row 1 points the same way; rows 0, 2 tie"


def test_loop_keeps_ties_in_row_order():
    table = np.array([[5.0, 5.0], [1.0, 0.0], [1.0, 1.0], [2.0, 2.0]])
    # Rows 0, 2 and 3 all point the same way as the query: they tie, lower row first.
    assert top_k_loop(table, [1.0, 1.0], 3) == [0, 2, 3]


def test_loop_against_a_full_sort(embeddings):
    table, query = embeddings
    cosines = (table @ query) / (np.linalg.norm(table, axis=1) * np.linalg.norm(query))
    expected = np.argsort(-cosines, kind="stable")[:5].tolist()
    assert top_k_loop(table, query, 5) == expected


def test_loop_with_k_larger_than_the_table():
    assert sorted(top_k_loop(TOY, [1.0, 1.0], 10)) == [0, 1, 2]


# --- gap 4: one line of NumPy --------------------------------------------------------------


def test_numpy_on_the_toy_table():
    assert top_k_numpy(TOY, np.array([1.0, 1.0]), 2).tolist() == [1, 0]


def test_numpy_equals_the_loop(embeddings):
    table, query = embeddings
    rows = top_k_numpy(table, query, 10).tolist()
    assert len(rows) == 10
    assert rows == top_k_loop(table, query, 10)


def test_numpy_against_sklearn(embeddings):
    table, query = embeddings
    model = NearestNeighbors(n_neighbors=10, metric="cosine", algorithm="brute").fit(table)
    _, rows = model.kneighbors(query[None, :])  # the 10 rows with the smallest 1 - cosine
    assert top_k_numpy(table, query, 10).tolist() == rows[0].tolist()
