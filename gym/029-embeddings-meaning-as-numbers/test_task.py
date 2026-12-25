"""Tests for your task of 'Embeddings: meaning as numbers'.

Run: uv run pytest gym/029-embeddings-meaning-as-numbers

What the tests check:
    1. length() gives 5 for [3, 4] and agrees with numpy.linalg.norm (NumPy's length).
    2. normalize() gives [0.6, 0.8] for [3, 4], keeps the direction, gives length 1, leaves a
       zero vector as it is, and agrees with sklearn.preprocessing.normalize.
    3. cosine_similarity() gives the page's examples (0.96, 1, 0, -1), does not change when a
       vector gets longer, gives 0 for a zero vector, and agrees with scikit-learn's
       cosine_similarity on random vectors of 1024 numbers, the size of our model's vectors.
    4. For unit vectors, the dot product equals the cosine, and distance squared = 2 - 2 * cos.

Words used below:
    pytest   the tool that finds the functions whose names start with test_ and runs them; a
             test fails when one of its assert lines is false
    assert   "this must be true": assert 2 + 2 == 4 passes, assert 2 + 2 == 5 fails
    approx   pytest.approx(x): equal to x up to a tiny rounding difference
    scikit-learn   a well-known machine learning library; here only the reference to compare with
"""

import numpy as np
import pytest
from sklearn.metrics.pairwise import cosine_similarity as sk_cosine
from sklearn.preprocessing import normalize as sk_normalize
from task import cosine_similarity, dot, euclidean_distance, length, normalize


@pytest.fixture
def vectors():
    """Six random vectors of 1024 numbers each (the same ones every run: seed 29)."""
    return np.random.default_rng(29).normal(size=(6, 1024))


# --- gap 1: the length ---------------------------------------------------------------------


def test_length_of_the_page_example():
    assert length([3, 4]) == pytest.approx(5.0), "sqrt(3*3 + 4*4) = sqrt(25) = 5"


def test_length_agrees_with_numpy(vectors):
    assert length(vectors[0]) == pytest.approx(np.linalg.norm(vectors[0]))


# --- gap 2: normalization ------------------------------------------------------------------


def test_normalize_the_page_example():
    assert np.allclose(normalize([3, 4]), [0.6, 0.8]), f"got {normalize([3, 4])}"


def test_normalized_vector_has_length_one_and_same_direction(vectors):
    unit = normalize(vectors[1])
    assert length(unit) == pytest.approx(1.0)
    assert np.allclose(unit * length(vectors[1]), vectors[1]), "the direction must not change"


def test_normalize_agrees_with_sklearn(vectors):
    assert np.allclose(normalize(vectors[2]), sk_normalize(vectors[2:3])[0])


def test_normalize_leaves_a_zero_vector_alone():
    assert np.allclose(normalize([0.0, 0.0, 0.0]), [0.0, 0.0, 0.0])


# --- gap 3: cosine similarity --------------------------------------------------------------


@pytest.mark.parametrize(
    ("a", "b", "expected"),
    [
        ([3, 4], [4, 3], 0.96),  # 24 / (5 * 5)
        ([3, 4], [6, 8], 1.0),  # the same direction, twice as long
        ([1, 0], [0, 1], 0.0),  # a right angle
        ([1, 2], [-1, -2], -1.0),  # opposite directions
    ],
)
def test_cosine_of_the_page_examples(a, b, expected):
    assert cosine_similarity(a, b) == pytest.approx(expected), f"for {a} and {b}"


def test_cosine_does_not_care_about_length(vectors):
    a, b = vectors[0], vectors[1]
    assert cosine_similarity(10 * a, b) == pytest.approx(cosine_similarity(a, b))
    assert cosine_similarity(a, b) != 0.0


def test_cosine_with_a_zero_vector_is_zero():
    assert cosine_similarity([0, 0], [3, 4]) == 0.0


def test_cosine_agrees_with_sklearn(vectors):
    expected = sk_cosine(vectors)  # every pair of rows at once
    for i, j in [(0, 1), (2, 5), (3, 4)]:
        assert cosine_similarity(vectors[i], vectors[j]) == pytest.approx(expected[i, j])


# --- all three together --------------------------------------------------------------------


def test_for_unit_vectors_dot_cosine_and_distance_agree(vectors):
    a, b = normalize(vectors[0]), normalize(vectors[1])
    cos = cosine_similarity(a, b)
    assert dot(a, b) == pytest.approx(cos)
    assert euclidean_distance(a, b) ** 2 == pytest.approx(2 - 2 * cos)
