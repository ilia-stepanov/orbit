"""Tests for scratch.search.similarity, the measures of closeness of 'Embeddings: meaning as numbers'.

The references:
    - NumPy: numpy.dot (the dot product) and numpy.linalg.norm (the length of a vector).
    - scikit-learn: sklearn.preprocessing.normalize (rows divided by their length),
      sklearn.metrics.pairwise.cosine_similarity and euclidean_distances (every pair of rows).
    - sentence-transformers, the library that runs our embedding model: util.cos_sim and
      util.dot_score, the functions behind model.similarity().
The same input goes into our function and into the reference, and the answers must agree.
No test needs a graphics card, a model or a database.
"""

import numpy as np
import pytest
import torch
from sentence_transformers import util
from sklearn.metrics.pairwise import cosine_similarity as sk_cosine
from sklearn.metrics.pairwise import euclidean_distances
from sklearn.preprocessing import normalize as sk_normalize

from scratch.search.similarity import (
    cosine_matrix,
    cosine_similarity,
    dot,
    euclidean_distance,
    euclidean_matrix,
    length,
    normalize,
    normalize_rows,
)


@pytest.fixture
def vectors():
    """Twelve random vectors of dimension 1024, the size of Qwen3-Embedding-0.6B's vectors."""
    rng = np.random.default_rng(29)
    return rng.normal(size=(12, 1024))


# --- the worked examples of the page, with small numbers ----------------------------------


def test_worked_examples_of_the_page():
    assert dot([1, 2, 3], [4, 5, 6]) == 32.0
    assert length([3, 4]) == 5.0
    assert np.allclose(normalize([3, 4]), [0.6, 0.8])
    assert cosine_similarity([3, 4], [4, 3]) == pytest.approx(0.96)
    assert cosine_similarity([3, 4], [6, 8]) == pytest.approx(1.0)  # longer, same direction
    assert cosine_similarity([1, 0], [0, 1]) == pytest.approx(0.0)  # a right angle
    assert cosine_similarity([1, 2], [-1, -2]) == pytest.approx(-1.0)  # opposite
    assert euclidean_distance([1, 2], [4, 6]) == pytest.approx(5.0)


def test_different_shapes_are_refused():
    with pytest.raises(ValueError):
        dot([1, 2, 3], [1, 2])


# --- against NumPy -------------------------------------------------------------------------


def test_dot_and_length_agree_with_numpy(vectors):
    a, b = vectors[0], vectors[1]
    assert dot(a, b) == pytest.approx(np.dot(a, b))
    assert length(a) == pytest.approx(np.linalg.norm(a))
    assert euclidean_distance(a, b) == pytest.approx(np.linalg.norm(a - b))


# --- against scikit-learn ------------------------------------------------------------------


def test_normalize_agrees_with_sklearn(vectors):
    expected = sk_normalize(vectors)  # every row divided by its length (norm="l2")
    assert np.allclose(normalize_rows(vectors), expected)
    assert np.allclose(normalize(vectors[3]), expected[3])
    assert length(normalize(vectors[3])) == pytest.approx(1.0)


def test_zero_vector_is_left_as_it_is_like_sklearn():
    table = np.array([[0.0, 0.0, 0.0], [1.0, 2.0, 2.0]])
    assert np.allclose(normalize_rows(table), sk_normalize(table))
    assert np.allclose(normalize([0.0, 0.0]), [0.0, 0.0])
    assert cosine_similarity([0.0, 0.0, 0.0], [1.0, 2.0, 2.0]) == sk_cosine(table)[0, 1] == 0.0


def test_cosine_agrees_with_sklearn(vectors):
    expected = sk_cosine(vectors[:5], vectors[5:])
    assert np.allclose(cosine_matrix(vectors[:5], vectors[5:]), expected)
    assert cosine_similarity(vectors[0], vectors[7]) == pytest.approx(expected[0, 2])


def test_euclidean_agrees_with_sklearn(vectors):
    expected = euclidean_distances(vectors[:5], vectors[5:])
    assert np.allclose(euclidean_matrix(vectors[:5], vectors[5:]), expected)


# --- against sentence-transformers ---------------------------------------------------------


def test_cosine_and_dot_agree_with_sentence_transformers(vectors):
    a, b = vectors[:4], vectors[4:]
    expected_cos = util.cos_sim(torch.tensor(a), torch.tensor(b)).numpy()
    expected_dot = util.dot_score(torch.tensor(a), torch.tensor(b)).numpy()
    assert np.allclose(cosine_matrix(a, b), expected_cos)
    assert dot(a[0], b[0]) == pytest.approx(expected_dot[0, 0])


# --- the facts the page teaches -----------------------------------------------------------


def test_cosine_ignores_length_and_dot_does_not(vectors):
    a, b = vectors[0], vectors[1]
    assert cosine_similarity(10 * a, b) == pytest.approx(cosine_similarity(a, b))
    assert dot(10 * a, b) == pytest.approx(10 * dot(a, b))


def test_for_unit_vectors_dot_is_cosine_and_distance_follows(vectors):
    a, b = normalize(vectors[0]), normalize(vectors[1])
    cos = cosine_similarity(a, b)
    assert dot(a, b) == pytest.approx(cos)
    assert euclidean_distance(a, b) ** 2 == pytest.approx(2 - 2 * cos)


def test_unit_vectors_rank_the_same_by_all_three(vectors):
    units = normalize_rows(vectors)
    query, others = units[0], units[1:]
    by_cosine = np.argsort([-cosine_similarity(query, v) for v in others])
    by_dot = np.argsort([-dot(query, v) for v in others])
    by_distance = np.argsort([euclidean_distance(query, v) for v in others])
    assert list(by_cosine) == list(by_dot) == list(by_distance)
