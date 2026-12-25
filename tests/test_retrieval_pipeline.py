"""Tests for the whole RAG pipeline: store.py and pipeline.py.

No graphics card, no model, no database: a fake embedder turns each word into a fixed
random direction (texts that share words get similar vectors), a fake client stands in for
the model server, and tokens are counted with the rough tokenizer of chunking.py (every word
and punctuation mark is one token). The pages are small, made up, and written to tmp_path.
"""

import json
import zlib

import numpy as np
import pytest

from orbit.retrieval.chunking import Chunk, simple_token_spans
from orbit.retrieval.handbook import parse_page
from orbit.retrieval.pipeline import (
    RagPipeline,
    Retriever,
    answer_in_context,
    build_index,
    build_rag_messages,
    check_index,
    fingerprint,
    fit_budget,
    format_chunk,
    parse_setting,
)
from orbit.retrieval.store import FileStore, Hit, chunk_from_dict, chunk_to_dict
from orbit.retrieval.vector_search import normalize

META = "*Audience: everyone · Owner: Support · Last updated: 2026-03-01*"
RETURNS = f"""# Returns

{META}

## Change of mind

You may return an item within 30 days.

### What a return costs

Since 1 March 2026 a change of mind return costs R$ 19.90.
"""
RIDES = f"""# Rides

{META}

## Cancelling a ride

Cancelling a ride after 2 minutes costs a fee of $5.
"""


class FakeEmbedder:
    """Stands in for Embedder: a text's vector is the sum of one fixed random vector per word
    (the word's crc32 checksum seeds the generator, so every run agrees)."""

    name = "fake"

    def __init__(self):
        self.documents = []  # every text given to embed_documents, to check what is embedded

    def _one(self, text: str) -> np.ndarray:
        total = np.zeros(32)
        for word in text.lower().replace("?", " ").replace(".", " ").split():
            total += np.random.default_rng(zlib.crc32(word.encode())).standard_normal(32)
        return total

    def embed_documents(self, texts):
        self.documents.extend(texts)
        return normalize(np.array([self._one(t) for t in texts]))

    embed_queries = embed_documents


class FakeClient:
    """Stands in for ModelClient: records each request and answers with a fixed text."""

    def __init__(self, text: str = "It costs R$ 19.90."):
        self.text = text
        self.bodies = []

    def post(self, path: str, body: dict) -> dict:
        assert path == "/v1/chat/completions"
        self.bodies.append(body)
        return {
            "choices": [{"message": {"role": "assistant", "content": self.text}}],
            "usage": {"prompt_tokens": 321, "completion_tokens": 7},
        }


@pytest.fixture
def pages():
    return [parse_page("returns.md", RETURNS), parse_page("rides.md", RIDES)]


@pytest.fixture
def built(tmp_path, pages):
    """An index of the two made-up pages in a FileStore under tmp_path."""
    embedder, store = FakeEmbedder(), FileStore(tmp_path / "index.npz")
    report = build_index(pages, embedder, store, spans=simple_token_spans, size=64)
    return embedder, store, report


def make_hit(text: str, rank: int, page: str = "returns.md") -> Hit:
    chunk = Chunk(
        page, "Returns", ("Returns", "Costs"), rank, 0, len(text), text, len(text.split())
    )
    return Hit(chunk, 1.0 - rank / 10, rank)


# ------------------------------------------------------------------ the store


def test_chunk_survives_the_trip_to_json_and_back(built):
    _, store, _ = built
    chunk = store.search(np.ones(32), k=1)[0].chunk
    data = json.loads(json.dumps(chunk_to_dict(chunk)))  # through real JSON text
    assert chunk_from_dict(data) == chunk
    assert isinstance(chunk_from_dict(data).headings, tuple)


def test_build_index_writes_the_file_and_the_card(built, pages):
    embedder, store, report = built
    assert store.exists() and report.size_bytes > 0
    assert report.pages == 2 and report.chunks == 3  # two sections of returns, one of rides
    card = store.info()
    assert card["chunks"] == 3 and card["dim"] == 32
    assert card["embedding_model"] == "fake" and card["handbook"] == fingerprint(pages)
    assert set(report.seconds) == {"load tokenizer", "chunk", "embed", "write"}
    # the chunks are embedded with their heading path in front
    assert embedder.documents[0].startswith("Returns > Change of mind\n")


def test_a_new_store_reads_the_index_from_the_file(built):
    embedder, store, _ = built
    again = FileStore(store.path)  # a new program: nothing in memory
    query = embedder.embed_queries(["How much does a return cost?"])[0]
    assert [h.chunk.id for h in again.search(query, 3)] == [
        h.chunk.id for h in store.search(query, 3)
    ]


def test_a_missing_index_says_how_to_build_it(tmp_path):
    with pytest.raises(FileNotFoundError, match="index"):
        FileStore(tmp_path / "none.npz").search(np.ones(4), 1)


def test_check_index_sees_a_changed_handbook_and_another_model(built, pages):
    embedder, store, _ = built
    assert check_index(store, pages, embedder) == []
    changed = [parse_page("returns.md", RETURNS.replace("19.90", "24.90")), pages[1]]
    assert any("handbook changed" in w for w in check_index(store, changed, embedder))
    other = FakeEmbedder()
    other.name = "another-model"
    assert any("another-model" in w for w in check_index(store, pages, other))


# ------------------------------------------------------------------ the retriever


def test_retriever_finds_the_chunk_that_shares_the_meaning(built):
    embedder, store, _ = built
    hits, seconds = Retriever(embedder, store).retrieve("cancelling a ride fee", k=2)
    assert hits[0].chunk.page == "rides.md"
    assert [h.rank for h in hits] == [1, 2]
    assert hits[0].score >= hits[1].score
    assert set(seconds) == {"embed question", "search"}


# ------------------------------------------------------------------ the context budget


def test_format_chunk_labels_the_page_and_the_heading_path():
    text = format_chunk(make_hit("It costs R$ 19.90.", 1).chunk)
    assert text.startswith('<chunk id="returns.md#1" page="returns.md">\nReturns > Costs\n')
    assert text.endswith("It costs R$ 19.90.\n</chunk>")


def test_no_budget_keeps_every_chunk_in_search_order():
    hits = [make_hit("a b c", r) for r in (1, 2, 3)]
    kept, used = fit_budget(hits, None, simple_token_spans)
    assert kept == hits and used > 0


def test_budget_is_never_exceeded_and_order_is_kept():
    hits = [make_hit("word " * n, r) for r, n in ((1, 10), (2, 50), (3, 5))]
    costs = [len(simple_token_spans(format_chunk(h.chunk))) + 2 for h in hits]
    budget = costs[0] + costs[2]  # room for the first and the third, not the second
    kept, used = fit_budget(hits, budget, simple_token_spans)
    assert [h.rank for h in kept] == [1, 3]  # the big second chunk is skipped, the third fits
    assert used == budget


def test_a_budget_too_small_for_any_chunk_keeps_none():
    kept, used = fit_budget([make_hit("a b c d e", 1)], 3, simple_token_spans)
    assert kept == [] and used == 0


def test_parse_setting():
    assert parse_setting("5") == (5, None)
    assert parse_setting("10/500") == (10, 500)


# ------------------------------------------------------------------ the generator and the whole


def test_prompt_holds_the_chunks_before_the_question():
    messages = build_rag_messages("How much?", [make_hit("It costs R$ 19.90.", 1)])
    assert messages[0]["role"] == "system"
    user = messages[1]["content"]
    assert user.index('<chunk id="returns.md#1"') < user.index("Question: How much?")
    assert build_rag_messages("How much?", [])[1]["content"] == "How much?"


def test_answer_returns_the_text_the_chunks_and_the_times(built, tmp_path):
    embedder, store, _ = built
    client, log = FakeClient(), tmp_path / "log.jsonl"
    pipeline = RagPipeline(
        Retriever(embedder, store), client, simple_token_spans, k=3, budget=None, log_file=log
    )
    result = pipeline.answer("What does a change of mind return cost?")
    assert result.text == "It costs R$ 19.90."
    assert result.prompt_tokens == 321
    assert len(result.used) == 3 and result.used == result.retrieved
    assert set(result.seconds) == {"embed question", "search", "budget", "generate", "total"}
    assert client.bodies[0]["temperature"] == 0  # greedy decoding, as in every measurement
    assert "R$ 19.90" in client.bodies[0]["messages"][1]["content"]
    assert result.sources()[0].startswith(result.used[0].chunk.page + " · ")
    # one log line, with every retrieved chunk and whether it was used
    record = json.loads(log.read_text().splitlines()[0])
    assert record["question"].startswith("What does")
    assert [r["id"] for r in record["retrieved"]] == [h.chunk.id for h in result.retrieved]
    assert all(r["used"] for r in record["retrieved"])


def test_budget_in_the_pipeline_drops_chunks_but_logs_them(built, tmp_path):
    embedder, store, _ = built
    log = tmp_path / "log.jsonl"
    pipeline = RagPipeline(
        Retriever(embedder, store), FakeClient(), simple_token_spans, k=3, budget=40, log_file=log
    )
    result = pipeline.answer("What does a change of mind return cost?")
    assert result.context_tokens <= 40
    assert len(result.used) < len(result.retrieved)
    record = json.loads(log.read_text())
    assert [r["used"] for r in record["retrieved"]].count(False) == len(result.retrieved) - len(
        result.used
    )


def test_answer_in_context_needs_the_right_page_and_the_answer():
    question = {"page": "returns.md", "must_contain": ["19.90"]}
    assert answer_in_context([make_hit("It costs R$ 19.90.", 1)], question)
    assert not answer_in_context([make_hit("It is free.", 1)], question)
    assert not answer_in_context([make_hit("It costs R$ 19.90.", 1, page="rides.md")], question)
