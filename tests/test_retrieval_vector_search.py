"""Tests for search by meaning: vector_search.py, the cache of embeddings.py, semantic_search.py.

No graphics card, no model and no database: a fake embedder turns each word into a fixed
random direction, so texts that share words get similar vectors. scikit-learn's brute-force
nearest neighbors is the reference that our NumPy search must agree with.
"""

import zlib

import numpy as np
import pytest
from sklearn.neighbors import NearestNeighbors

from orbit.retrieval.embeddings import Embedder, cached_embed, text_key
from orbit.retrieval.handbook import Page
from orbit.retrieval.semantic_search import build_page_index, rank_of, semantic_search
from orbit.retrieval.vector_search import VectorIndex, normalize, search, top_k


class FakeEmbedder:
    """Stands in for Embedder: the vector of a text is the sum of one fixed random vector
    per word (the word's crc32 checksum seeds the generator, so every run agrees)."""

    name = "fake"
    dim = 32

    def __init__(self):
        self.calls = 0  # how many texts were embedded, to check the cache

    def _one(self, text: str) -> np.ndarray:
        total = np.zeros(self.dim)
        for word in text.lower().replace("?", " ").replace(".", " ").split():
            total += np.random.default_rng(zlib.crc32(word.encode())).standard_normal(self.dim)
        return total

    def embed_documents(self, texts):
        self.calls += len(texts)
        return normalize(np.array([self._one(t) for t in texts]))

    embed_queries = embed_documents  # the fake uses no query prompt


@pytest.fixture
def random_unit_vectors():
    """200 random unit vectors of 16 numbers, and one random unit query."""
    rng = np.random.default_rng(7)
    return normalize(rng.standard_normal((200, 16))), normalize(rng.standard_normal(16))


# ------------------------------------------------------------------ vector_search.py


def test_normalize_gives_length_one_and_keeps_zero_rows():
    out = normalize(np.array([[3.0, 4.0], [0.0, 0.0]]))
    assert out.dtype == np.float32
    assert np.allclose(out, [[0.6, 0.8], [0.0, 0.0]])


def test_top_k_agrees_with_sorting_everything():
    scores = np.random.default_rng(1).standard_normal(1000)
    assert list(top_k(scores, 5)) == list(np.argsort(-scores)[:5])
    assert len(top_k(scores[:3], 10)) == 3  # k larger than n: every row
    assert len(top_k(scores, 0)) == 0


def test_search_agrees_with_scikit_learn(random_unit_vectors):
    matrix, query = random_unit_vectors
    rows, scores = search(matrix, query, k=5)
    reference = NearestNeighbors(n_neighbors=5, metric="cosine", algorithm="brute").fit(matrix)
    distances, ref_rows = reference.kneighbors(query[None, :])
    assert list(rows) == list(ref_rows[0])
    assert np.allclose(scores, 1 - distances[0], atol=1e-5)  # cosine distance = 1 - cosine


def test_one_nearest_neighbor_is_a_linear_layer(random_unit_vectors):
    """Euclidean 1-NN as y = W x + b: W = the stored vectors, b = -|w|²/2 per row."""
    matrix, query = random_unit_vectors
    matrix = matrix * np.random.default_rng(2).uniform(0.5, 2, (len(matrix), 1))  # any lengths
    by_loop = min(range(len(matrix)), key=lambda i: np.sum((matrix[i] - query) ** 2))
    bias = -0.5 * np.sum(matrix**2, axis=1)
    assert int(np.argmax(matrix @ query + bias)) == by_loop


def test_index_search_returns_items_best_first():
    index = VectorIndex(np.array([[1.0, 0.0], [0.0, 1.0], [1.0, 1.0]]), ["east", "north", "ne"])
    results = index.search(np.array([2.0, 0.1]), k=2)  # not unit length: normalized inside
    assert [r.item for r in results] == ["east", "ne"]
    assert results[0].score == pytest.approx(0.9988, abs=1e-3)
    assert results[0].row == 0


def test_index_rejects_wrong_shapes():
    with pytest.raises(ValueError):
        VectorIndex(np.ones((3, 2)), ["only", "two"])
    with pytest.raises(ValueError):
        VectorIndex(np.ones((2, 2)), ["a", "b"]).search(np.ones(3))


def test_index_save_and_load(tmp_path):
    items = [{"page": "a.md", "text": "São Paulo"}, {"page": "b.md", "text": "x"}]
    index = VectorIndex(np.array([[1.0, 2.0], [3.0, 1.0]]), items)
    index.save(tmp_path / "sub" / "index.npz")
    loaded = VectorIndex.load(tmp_path / "sub" / "index.npz")
    assert loaded.items == items
    assert np.allclose(loaded.matrix, index.matrix)


# ------------------------------------------------------------------ embeddings.py (no model)


def test_cache_embeds_each_text_once(tmp_path):
    fake, cache = FakeEmbedder(), tmp_path / "cache.npz"
    first = cached_embed(["a b", "c d"], fake.embed_documents, cache, "fake")
    again = cached_embed(["c d", "a b", "e"], fake.embed_documents, cache, "fake")
    assert fake.calls == 3  # "a b" and "c d" once, then only "e"
    assert np.allclose(again[1], first[0]) and np.allclose(again[0], first[1])
    cached_embed(["a b"], fake.embed_documents, cache, "another model")
    assert fake.calls == 4  # another model's vectors are never reused
    assert text_key("m", "x") != text_key("n", "x")


def test_cache_can_be_switched_off():
    fake = FakeEmbedder()
    cached_embed(["a"], fake.embed_documents, None, "fake")
    cached_embed(["a"], fake.embed_documents, None, "fake")
    assert fake.calls == 2
    assert cached_embed([], fake.embed_documents, None, "fake").shape == (0, 0)


def test_embedder_does_not_load_the_model_until_used():
    embedder = Embedder(cache_file=None)
    assert embedder.name == "Qwen3-Embedding-0.6B"


# ------------------------------------------------------------------ semantic_search.py


PAGES = [
    Page("refunds.md", "Refunds", "# Refunds\nYour money back within five days."),
    Page("rides.md", "Rides", "# Rides\nA driver picks you up in New York."),
    Page("stars.md", "Stars", "# Stars\nLoyalty points are worth money off."),
]


def test_page_search_finds_the_page_with_the_question_words():
    fake = FakeEmbedder()
    index = build_page_index(PAGES, fake)
    assert index.items == ["refunds.md", "rides.md", "stars.md"]
    results = semantic_search("when does the driver pick me up in New York?", index, fake, k=3)
    assert results[0].item == "rides.md"
    assert rank_of("stars.md", [r.item for r in results]) in (2, 3)
    assert rank_of("missing.md", ["a.md"]) is None
