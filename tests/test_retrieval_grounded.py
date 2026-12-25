"""Tests for grounded answers and citations: grounded.py and its use in pipeline.py.

No graphics card, no model, no database: chunks are made up, a fake client answers with a
fixed text (or a fixed JSON object), and the pipeline runs on the fake embedder and the
made-up pages of tests/test_retrieval_pipeline.py.
"""

import json
import zlib

import numpy as np
import pytest

from orbit.retrieval import grounded
from orbit.retrieval.chunking import Chunk, simple_token_spans
from orbit.retrieval.handbook import parse_page
from orbit.retrieval.pipeline import (
    RagPipeline,
    Retriever,
    build_index,
    evaluate,
    fit_budget,
    labelled_chunk,
)
from orbit.retrieval.store import FileStore, Hit
from orbit.retrieval.vector_search import normalize

FEE = "Since 1 March 2026 a change of mind return costs R$ 19.90."
META = "*Audience: everyone · Owner: Support · Last updated: 2026-03-01*"
RETURNS = f"# Returns\n\n{META}\n\n## Change of mind\n\nYou may return an item within 30 days.\n\n"
RETURNS += f"## What a return costs\n\n{FEE}\n"
RIDES = f"# Rides\n\n{META}\n\n## Cancelling a ride\n\nCancelling after 2 minutes costs $5.\n"


class FakeEmbedder:
    """Stands in for Embedder: a text's vector is the sum of one fixed random vector per
    word (as in tests/test_retrieval_pipeline.py), so texts that share words are close."""

    name = "fake"

    def embed_documents(self, texts):
        rows = []
        for text in texts:
            total = np.zeros(32)
            for word in text.lower().replace("?", " ").replace(".", " ").split():
                total += np.random.default_rng(zlib.crc32(word.encode())).standard_normal(32)
            rows.append(total)
        return normalize(np.array(rows))

    embed_queries = embed_documents


class FakeClient:
    """Stands in for ModelClient: records each request and answers with a fixed text."""

    def __init__(self, text: str = "It costs R$ 19.90."):
        self.text = text
        self.bodies = []

    def post(self, path: str, body: dict) -> dict:
        self.bodies.append(body)
        return {
            "choices": [{"message": {"content": self.text}, "finish_reason": "stop"}],
            "usage": {"prompt_tokens": 321, "completion_tokens": 7},
        }


@pytest.fixture
def built(tmp_path):
    """An index of two made-up pages in a FileStore under tmp_path."""
    pages = [parse_page("returns.md", RETURNS), parse_page("rides.md", RIDES)]
    embedder, store = FakeEmbedder(), FileStore(tmp_path / "index.npz")
    build_index(pages, embedder, store, spans=simple_token_spans, size=64)
    return embedder, store


def hit(page: str, headings: tuple, position: int, text: str, rank: int = 1) -> Hit:
    """A made-up search result: one chunk with its page, heading path and position."""
    chunk = Chunk(page, headings[0], headings, position, 0, len(text), text, len(text.split()))
    return Hit(chunk, 0.9, rank)


@pytest.fixture
def two_chunks():
    return [
        hit("returns.md", ("Returns", "What a return costs"), 2, FEE, 1),
        hit("rides.md", ("Rides",), 0, "Cancelling a ride after 2 minutes costs $5.", 2),
    ]


# ------------------------------------------------------------------ labels and the prompt


def test_label_is_page_and_last_heading(two_chunks):
    labels = list(grounded.label_chunks(two_chunks))
    assert labels == ["returns § What a return costs", "rides § Rides"]


def test_two_parts_of_one_section_get_different_labels():
    first = hit("regions.md", ("Regions", "Times and fees"), 1, "part one", 2)
    second = hit("regions.md", ("Regions", "Times and fees"), 2, "part two", 1)
    labelled = grounded.label_chunks([second, first])  # search order: part two came first
    assert labelled["regions § Times and fees"] is first  # page order decides the numbers
    assert labelled["regions § Times and fees (part 2)"] is second
    assert list(labelled.values()) == [second, first]  # the search order is kept


def test_grounded_prompt_has_the_rules_the_labels_and_the_question(two_chunks):
    system, user = grounded.build_grounded_messages("How much?", two_chunks)
    assert system["role"] == "system" and "I do not know." in system["content"]
    assert "do not guess" in system["content"]
    assert '<chunk label="returns § What a return costs">' in user["content"]
    assert user["content"].index("<chunk") < user["content"].index("Question: How much?")


def test_grounded_prompt_without_chunks_says_so():
    user = grounded.build_grounded_messages("How much?", [])[1]["content"]
    assert "no handbook pieces" in user and "Question: How much?" in user


# ------------------------------------------------------------------ the citation checker


def test_checker_accepts_given_labels_and_flags_invented_ones():
    given = ["returns § What a return costs", "rides § Rides"]
    text = (
        "A return costs R$ 19.90 [returns § What a return costs]. "
        "Gold members pay nothing [orbit-stars § Levels]."
    )
    check = grounded.check_citations(text, given)
    assert check.cited == ["returns § What a return costs"]
    assert check.invented == ["orbit-stars § Levels"]
    assert not check.ok


def test_checker_finds_sentences_without_a_citation():
    given = ["returns § What a return costs"]
    text = "A return costs R$ 19.90 [returns § What a return costs]. It is taken from the refund."
    assert grounded.check_citations(text, given).uncited == ["It is taken from the refund."]


def test_a_label_after_the_full_stop_still_counts():
    given = ["returns § What a return costs"]
    text = "A return costs R$ 19.90. [returns § What a return costs]"
    check = grounded.check_citations(text, given)
    assert check.ok and check.cited == given


def test_two_labels_in_one_pair_of_brackets():
    given = ["returns § What a return costs", "rides § Rides"]
    text = "Both have fees [returns § What a return costs; rides § Rides]."
    assert grounded.check_citations(text, given).cited == given


def test_i_do_not_know_needs_no_citation():
    check = grounded.check_citations("I do not know.", ["rides § Rides"])
    assert check.ok and check.cited == []


def test_a_markdown_link_is_not_a_citation():
    text = "See [Orbit Stars](orbit-stars.md) for the levels [rides § Rides]."
    check = grounded.check_citations(text, ["rides § Rides"])
    assert check.cited == ["rides § Rides"] and check.invented == []


def test_strip_citations_removes_labels_but_keeps_the_answer():
    text = "It costs R$ 19.90 [returns § What a return costs]."
    assert grounded.strip_citations(text) == "It costs R$ 19.90."


@pytest.mark.parametrize(
    ("text", "declined"),
    [
        ("I do not know.", True),
        ("I don’t know.", True),  # a curly apostrophe
        ("The handbook does not specify a student discount.", True),
        ("The provided handbook pieces do not mention the number of warehouses.", True),
        ("A return costs R$ 19.90.", False),
        ("The refund does not include the delivery fee.", False),  # a fact, not a decline
    ],
)
def test_is_abstention(text, declined):
    assert grounded.is_abstention(text) is declined


# ------------------------------------------------------------------ grading


def test_grade_an_answer_that_cites_the_chunk_with_the_answer(two_chunks):
    labelled = grounded.label_chunks(two_chunks)
    question = {"kind": "answerable", "page": "returns.md", "must_contain": ["19.90"]}
    g = grounded.grade("It costs R$ 19.90 [returns § What a return costs].", labelled, question)
    assert g.right and g.cited and g.right_page and g.answer_chunk and not g.abstained


def test_a_number_inside_a_label_does_not_make_an_answer_right():
    chunk = hit("seller.md", ("Seller", "Commission 10%"), 1, "Books pay 10%.")
    labelled = grounded.label_chunks([chunk])
    question = {"kind": "answerable", "page": "seller.md", "must_contain": ["10%"]}
    g = grounded.grade("It depends [seller § Commission 10%].", labelled, question)
    assert not g.right and g.cited


def test_brackets_of_the_plain_prompt_are_not_counted_as_citations(two_chunks):
    question = {"kind": "unanswerable", "page": None, "must_contain": []}
    g = grounded.grade("Yes [see the handbook].", {}, question, cites=False)
    assert g.invented == [] and not g.cited


def test_grade_an_unanswerable_question(two_chunks):
    labelled = grounded.label_chunks(two_chunks)
    question = {"kind": "unanswerable", "page": None, "must_contain": []}
    assert grounded.grade("I do not know.", labelled, question).right
    guess = grounded.grade("Yes, 10% off [student § Discounts].", labelled, question)
    assert not guess.right and guess.invented == ["student § Discounts"]


# ------------------------------------------------------------------ the structured variant


def test_answer_form_allows_only_the_given_labels():
    schema = grounded.answer_form(["a § A", "b § B"]).model_json_schema()
    assert list(schema["properties"]) == ["citations", "answer"]  # evidence first
    assert schema["properties"]["citations"]["items"] == {"enum": ["a § A", "b § B"]}
    assert schema["properties"]["citations"]["maxItems"] == 2
    empty = grounded.answer_form([]).model_json_schema()
    assert empty["properties"]["citations"]["maxItems"] == 0


def test_ask_json_sends_the_schema_and_writes_citations_after_the_answer(two_chunks):
    reply = {"citations": ["returns § What a return costs"], "answer": "It costs R$ 19.90."}
    client = FakeClient(json.dumps(reply))
    answer = grounded.ask_json(client, "How much?", two_chunks)
    assert answer.text == "It costs R$ 19.90. [returns § What a return costs]"
    body = client.bodies[0]
    assert body["response_format"]["type"] == "json_schema"
    assert body["temperature"] == 0


# ------------------------------------------------------------------ in the pipeline


def test_budget_counts_the_labelled_chunk(two_chunks):
    _, used = fit_budget(two_chunks, None, simple_token_spans, labelled_chunk)
    expected = sum(len(simple_token_spans(labelled_chunk(h.chunk))) + 2 for h in two_chunks)
    assert used == expected


def test_pipeline_checks_the_citations_and_logs_them(built, tmp_path):
    embedder, store = built
    log = tmp_path / "log.jsonl"
    client = FakeClient("It costs R$ 19.90 [returns § What a return costs] [made-up § Page].")
    pipeline = RagPipeline(
        Retriever(embedder, store), client, simple_token_spans, k=3, budget=None, log_file=log
    )
    assert pipeline.prompt == "grounded"  # the default since 'Grounded answers and citations'
    result = pipeline.answer("What does a change of mind return cost?")
    assert result.check.cited == ["returns § What a return costs"]
    assert result.check.invented == ["made-up § Page"]
    assert (
        '<chunk label="returns § What a return costs">'
        in (client.bodies[0]["messages"][1]["content"])
    )
    record = json.loads(log.read_text())
    assert record["prompt"] == "grounded" and record["invented"] == ["made-up § Page"]
    assert record["cited"] == {"returns § What a return costs": "returns.md#1"}


def test_plain_prompt_still_works_as_before(built):
    embedder, store = built
    client = FakeClient()
    pipeline = RagPipeline(
        Retriever(embedder, store), client, simple_token_spans, k=3, budget=None, prompt="plain"
    )
    result = pipeline.answer("What does a change of mind return cost?")
    assert result.check is None and result.labelled == {}
    assert '<chunk id="returns.md#' in client.bodies[0]["messages"][1]["content"]


def test_unknown_prompt_is_refused(built):
    embedder, store = built
    with pytest.raises(ValueError, match="prompt"):
        RagPipeline(Retriever(embedder, store), FakeClient(), simple_token_spans, prompt="x")


def test_evaluate_counts_abstentions_and_invented_citations(built):
    embedder, store = built
    questions = [
        {"id": 1, "question": "What does a return cost?", "kind": "answerable"}
        | {"page": "returns.md", "must_contain": ["19.90"]},
        {"id": 2, "question": "Is there a student discount?", "kind": "unanswerable"}
        | {"page": None, "must_contain": []},
    ]
    pipeline = RagPipeline(
        Retriever(embedder, store), FakeClient("I do not know."), simple_token_spans, k=3
    )
    s = evaluate(pipeline, questions, verbose=False)
    assert (s["n"], s["right"], s["wrong_abstain"]) == (1, 0, 1)
    assert (s["n_unanswerable"], s["abstained"], s["invented"]) == (1, 1, 0)
