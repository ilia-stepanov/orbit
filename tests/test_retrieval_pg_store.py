"""Tests for the PostgreSQL store of the RAG pipeline: pg_store.py.

The first tests need no database: they check the SQL text, the filter, the fingerprints and
the plan of what to write. The last ones talk to a real PostgreSQL with pgvector, in
TEMPORARY tables that vanish when the connection closes, so they leave nothing behind. They
are skipped when no database answers, or when its database has no pgvector extension yet
(the tests never create it: run `uv run python -m orbit.retrieval.pg_pipeline setup`).
ORBIT_DB_PORT=5434 points them at another server.
"""

import zlib

import numpy as np
import pytest

from orbit.retrieval.chunking import Chunk, simple_token_spans
from orbit.retrieval.handbook import parse_page
from orbit.retrieval.pg_store import (
    READERS,
    PgVectorStore,
    chunk_from_row,
    chunk_row,
    content_hash,
    filter_sql,
    plan_write,
    schema_sql,
    search_sql,
    upsert_sql,
)
from orbit.retrieval.pipeline import Retriever, build_index, check_index
from orbit.retrieval.vector_search import VectorIndex


def make_chunk(position: int, text: str, audience: str = "everyone", page: str = "a.md") -> Chunk:
    """A small made-up chunk."""
    return Chunk(
        page=page,
        title="A page",
        headings=("A page", f"Section {position}"),
        position=position,
        start=0,
        end=len(text),
        text=text,
        tokens=len(text.split()),
        meta={"Audience": audience, "Owner": "Support"},
    )


# ------------------------------------------------------------------ no database needed


def test_schema_has_a_vector_column_kept_in_the_row():
    sql = schema_sql("handbook_chunks", 1024)
    assert "embedding    vector(1024) STORAGE PLAIN NOT NULL" in sql
    assert "id           text PRIMARY KEY" in sql
    assert "TEMPORARY" not in sql and "TEMPORARY" in schema_sql(temporary=True)


def test_upsert_updates_every_column_but_the_key():
    sql = upsert_sql("t")
    assert "ON CONFLICT (id) DO UPDATE SET" in sql
    assert "embedding = EXCLUDED.embedding" in sql and "id = EXCLUDED.id" not in sql


def test_search_orders_by_cosine_distance_and_filters_first():
    where, params = filter_sql({"audience": ["everyone", "staff"]})
    assert where == "WHERE audience = ANY(%s)" and params == [["everyone", "staff"]]
    sql = search_sql("t", where)
    assert sql.index("WHERE") < sql.index("ORDER BY embedding <=> %s") < sql.index("LIMIT")
    assert filter_sql(None) == ("", [])


def test_filter_refuses_unknown_columns():
    with pytest.raises(ValueError):
        filter_sql({"text; DROP TABLE t": ["x"]})


def test_readers_never_see_managers_pages_unless_managers():
    for reader, audiences in READERS.items():
        assert "everyone" in audiences
        assert ("managers only" in audiences) == (reader == "manager")


def test_bad_table_or_reader_is_refused():
    with pytest.raises(ValueError):
        PgVectorStore(table="chunks; DROP TABLE orders")
    with pytest.raises(ValueError):
        PgVectorStore(reader="everybody")


def test_content_hash_changes_with_text_and_model_only():
    a = make_chunk(0, "Returns cost R$ 19.90.")
    assert content_hash(a, "m") == content_hash(make_chunk(0, "Returns cost R$ 19.90."), "m")
    assert content_hash(a, "m") != content_hash(make_chunk(0, "Returns cost R$ 21.90."), "m")
    assert content_hash(a, "m") != content_hash(a, "another model")


def test_a_chunk_survives_the_trip_to_a_row_and_back():
    chunk = make_chunk(3, "Delivery is free above R$ 199.", audience="staff")
    row = chunk_row(chunk, np.ones(4), "m")
    assert row["id"] == "a.md#3" and row["audience"] == "staff"
    assert chunk_from_row(row) == chunk


def test_plan_write_finds_new_changed_unchanged_and_gone():
    plan = plan_write(stored={"a": "1", "b": "2", "c": "3"}, new={"a": "1", "b": "X", "d": "4"})
    assert plan.insert == ["d"] and plan.update == ["b"]
    assert plan.unchanged == ["a"] and plan.delete == ["c"]
    assert plan.counts() == {"inserted": 1, "updated": 1, "unchanged": 1, "deleted": 1}


# ------------------------------------------------------------------ with a database


def database_with_pgvector() -> bool:
    """Is there a database that answers and has the vector extension?"""
    import psycopg

    from orbit.retrieval.pg_store import default_connect

    try:
        with default_connect() as conn:
            found = conn.execute("SELECT 1 FROM pg_extension WHERE extname = 'vector'")
            return found.fetchone() is not None
    except (psycopg.Error, OSError, SystemExit):  # no server, no password in .env ...
        return False


needs_db = pytest.mark.skipif(
    not database_with_pgvector(), reason="no PostgreSQL with pgvector reachable"
)


@pytest.fixture
def store():
    """A store in temporary tables, closed (and so emptied) after the test."""
    s = PgVectorStore(table="test_chunks", dim=8, temporary=True)
    yield s
    s.close()


def vectors_for(n: int, seed: int = 0) -> np.ndarray:
    return np.random.default_rng(seed).standard_normal((n, 8)).astype(np.float32)


@needs_db
def test_search_gives_the_same_order_as_numpy(store):
    chunks = [make_chunk(i, f"chunk {i}") for i in range(20)]
    vectors = vectors_for(20)
    store.write(chunks, vectors, {"embedding_model": "m"})
    query = vectors_for(1, seed=1)[0]
    expected = VectorIndex(vectors, [c.id for c in chunks]).search(query, 5)
    hits = store.search(query, 5)
    assert [h.chunk.id for h in hits] == [r.item for r in expected]
    assert [h.rank for h in hits] == [1, 2, 3, 4, 5]
    assert np.allclose([h.score for h in hits], [r.score for r in expected], atol=1e-5)
    assert hits[0].chunk == chunks[int(hits[0].chunk.position)]


@needs_db
def test_write_upserts_only_what_changed_and_deletes_what_is_gone(store):
    chunks = [make_chunk(i, f"chunk {i}") for i in range(5)]
    vectors = vectors_for(5)
    store.write(chunks, vectors, {"embedding_model": "m"})
    assert store.last_write["inserted"] == 5 and store.count() == 5
    store.write(chunks, vectors, {"embedding_model": "m"})
    assert store.last_write == {"inserted": 0, "updated": 0, "unchanged": 5, "deleted": 0}
    edited = chunks[:3] + [make_chunk(3, "chunk 3, changed")]
    store.write(edited, vectors[:4], {"embedding_model": "m"})
    assert store.last_write == {"inserted": 0, "updated": 1, "unchanged": 3, "deleted": 1}
    assert store.count() == 4
    assert store.info()["chunks"] == 4 and store.info()["dim"] == 8


@needs_db
def test_the_reader_filter_works_inside_the_search(store):
    chunks = [make_chunk(i, f"c{i}", "managers only" if i < 3 else "everyone") for i in range(6)]
    vectors = vectors_for(6)
    store.write(chunks, vectors, {"embedding_model": "m"})
    store.reader = "customer"
    hits = store.search(vectors[0], 3)  # the closest chunk is a managers' one: filtered out
    assert len(hits) == 3
    assert all(h.chunk.meta["Audience"] == "everyone" for h in hits)
    store.reader = None
    assert store.search(vectors[0], 1)[0].chunk.id == "a.md#0"
    assert [h.chunk.id for h in store.search(vectors[0], 5, where={"page": ["b.md"]})] == []


class FakeEmbedder:
    """Stands in for Embedder: a text's vector is the sum of one fixed random vector per word
    (the word's crc32 checksum seeds the generator), so texts that share words are close."""

    name = "fake"

    def embed_documents(self, texts):
        rows = []
        for text in texts:
            total = np.zeros(8)
            for word in text.lower().replace("?", " ").replace(".", " ").split():
                seed = zlib.crc32(word.encode())
                total += np.random.default_rng(seed).standard_normal(8)
            rows.append(total)
        return np.array(rows, dtype=np.float32)

    embed_queries = embed_documents


PAGES = {
    "returns.md": "# Returns\n\n*Audience: everyone*\n\n## Change of mind\n\n"
    "A change of mind return costs R$ 19.90.\n",
    "rides.md": "# Rides\n\n*Audience: everyone*\n\n## Cancelling\n\n"
    "Cancelling a ride after 2 minutes costs $5.\n",
}


@needs_db
def test_the_pipeline_works_with_the_database_store(store):
    pages = [parse_page(name, text) for name, text in PAGES.items()]
    embedder = FakeEmbedder()
    report = build_index(pages, embedder, store, spans=simple_token_spans)
    assert report.chunks == store.count() == 2
    assert check_index(store, pages, embedder) == []
    hits, _ = Retriever(embedder, store).retrieve("What does a change of mind return cost?", 2)
    assert hits[0].chunk.page == "returns.md" and len(hits) == 2
