"""Tests for your task of 'Drill: build a RAG from an empty file'.

Run: uv run pytest gym/036-drill-build-a-rag-from-an-empty-file

They need no graphics card, no model server and no database: a fake embedder counts words,
and a fake model answers with a fixed text. They read the real handbook in docs/handbook/.

What the tests check:
    1. split_by_headings() cuts at every heading of any level, keeps each heading line at the
       start of its section, keeps text before the first heading, loses no line; and on the
       real handbook, every chunk stays under the cap and every label is unique.
    2. normalize() gives length 1 and leaves a row of zeros alone (compared with
       scikit-learn's normalize); top_k() returns the same rows and cosines as scikit-learn's
       cosine_similarity sorted by hand, best first, also for a question vector that is not
       normalized and for k bigger than the number of rows.
    3. fit_budget() keeps the page's worked example (208, 320, 150 in 500 -> first and third),
       never passes the budget, keeps the order, and skips a big chunk but keeps a small one
       after it.
    4. SYSTEM holds the three rules (only the pieces, a [label] with §, the exact phrase), and
       build_messages() puts every kept chunk, labelled and in order, before the question.
    5. The whole chain on the real handbook with the fake embedder finds the page about the
       return fee, and its answer comes with the labels of the chunks it read.

Words used below:
    pytest   the tool that finds the functions whose names start with test_ and runs them; a
             test fails when one of its assert lines is false
    assert   "this must be true"
    approx   pytest.approx(x): equal to x up to a tiny rounding difference
    scikit-learn   a well-known machine learning library; here only the reference to compare with
"""

import numpy as np
import pytest
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.preprocessing import normalize as sk_normalize
from task import (
    CAP,
    I_DO_NOT_KNOW,
    SYSTEM,
    Chunk,
    FakeEmbedder,
    answer,
    build_index,
    build_messages,
    chunk_pages,
    count_tokens,
    fit_budget,
    format_chunk,
    load_pages,
    normalize,
    split_by_headings,
    top_k,
)

PAGE = """# Returns

*Audience: everyone*

Intro line.

## Change-of-mind returns

### The time limit

You can return an item for 30 days.

### What a return costs

Since 1 March 2026 a return costs R$ 19.90.
"""


@pytest.fixture(scope="module")
def pages():
    return load_pages()


# --- gap 1: split by headings ---------------------------------------------------------------


def test_split_cuts_at_every_heading():
    sections = split_by_headings(PAGE)
    headings = [h for h, _ in sections]
    assert headings == [
        "Returns",
        "Change-of-mind returns",
        "The time limit",
        "What a return costs",
    ]


def test_each_section_starts_with_its_heading_line_and_keeps_its_text():
    sections = dict(split_by_headings(PAGE))
    assert sections["The time limit"] == "### The time limit\n\nYou can return an item for 30 days."
    assert sections["Returns"].startswith("# Returns")
    assert "Intro line." in sections["Returns"], "the text under the title belongs to it"
    assert sections["Change-of-mind returns"] == "## Change-of-mind returns"


def test_text_before_the_first_heading_and_no_line_lost():
    text = "A line before any heading.\n# Title\nbody"
    assert split_by_headings(text) == [
        ("", "A line before any heading."),
        ("Title", "# Title\nbody"),
    ]
    kept = "\n".join(s for _, s in split_by_headings(PAGE)).split()
    assert kept == PAGE.split(), "every word of the page must land in exactly one section"


def test_a_page_without_headings_is_one_section():
    assert split_by_headings("plain text\nmore text") == [("", "plain text\nmore text")]


def test_real_handbook_chunks_are_capped_and_uniquely_labelled(pages):
    chunks = chunk_pages(pages)
    assert len(pages) == 19
    assert 90 <= len(chunks) <= 130, f"{len(chunks)} chunks: the cut at headings looks wrong"
    assert max(count_tokens(c.text) for c in chunks) <= CAP
    labels = [c.label for c in chunks]
    assert len(labels) == len(set(labels)), "two chunks share a label"
    assert "returns-and-refunds § What a return costs" in labels


# --- gap 2: normalize and top-k -------------------------------------------------------------


@pytest.fixture
def table():
    """Twelve random vectors of 64 numbers (the same ones every run: seed 36), and a question."""
    rng = np.random.default_rng(36)
    return rng.normal(size=(12, 64)), rng.normal(size=64) * 7.0


def test_normalize_gives_length_one_and_agrees_with_sklearn(table):
    vectors, _ = table
    unit = normalize(vectors)
    assert np.allclose(np.linalg.norm(unit, axis=1), 1.0, atol=1e-5)
    assert np.allclose(unit, sk_normalize(vectors), atol=1e-5)
    assert np.allclose(normalize(np.array([3.0, 4.0])), [0.6, 0.8]), "one vector works too"


def test_normalize_leaves_a_zero_row_alone():
    out = normalize(np.array([[0.0, 0.0], [3.0, 4.0]]))
    assert np.allclose(out, [[0.0, 0.0], [0.6, 0.8]]) and not np.isnan(out).any()


def test_top_k_agrees_with_sklearn_cosine(table):
    vectors, query = table
    expected = cosine_similarity(vectors, query[None, :])[:, 0]
    order = sorted(range(len(vectors)), key=lambda i: -expected[i])[:5]
    found = top_k(normalize(vectors), query, 5)  # the question is NOT normalized here
    assert [i for i, _ in found] == order, "not the 5 most similar rows, best first"
    assert [s for _, s in found] == pytest.approx([expected[i] for i in order], abs=1e-5)


def test_top_k_with_k_bigger_than_n(table):
    vectors, query = table
    found = top_k(normalize(vectors), query, 50)
    assert len(found) == len(vectors)
    scores = [s for _, s in found]
    assert scores == sorted(scores, reverse=True)
    assert all(isinstance(i, int) for i, _ in found), "row numbers as plain Python ints"


# --- gap 3: the context budget --------------------------------------------------------------


def costs(values):
    """Made-up chunks whose cost is given by hand: chunk number i costs values[i]."""
    chunks = [Chunk("p.md", "P", f"h{i}", "x") for i in range(len(values))]
    table = {c.heading: v for c, v in zip(chunks, values, strict=True)}
    return chunks, lambda c: table[c.heading]


def test_budget_worked_example():
    chunks, cost = costs([208, 320, 150])
    kept = fit_budget(chunks, 500, cost)
    assert [c.heading for c in kept] == ["h0", "h2"], "208 fits, 208+320 does not, 208+150 does"


def test_budget_never_passed_and_order_kept():
    rng = np.random.default_rng(7)
    for _ in range(200):
        values = [int(v) for v in rng.integers(20, 300, size=10)]
        chunks, cost = costs(values)
        budget = int(rng.integers(0, 1500))
        kept = fit_budget(chunks, budget, cost)
        assert sum(cost(c) for c in kept) <= budget
        positions = [chunks.index(c) for c in kept]
        assert positions == sorted(positions), "keep the order of the search"


def test_budget_exactly_full_and_empty():
    chunks, cost = costs([100, 200, 300])
    assert len(fit_budget(chunks, 600, cost)) == 3, "used + cost <= budget: equal still fits"
    assert fit_budget(chunks, 50, cost) == []


# --- gap 4: the grounded prompt -------------------------------------------------------------


def test_system_message_has_the_three_rules():
    assert I_DO_NOT_KNOW in SYSTEM, "rule 3: the exact phrase for an abstention"
    assert "only" in SYSTEM.lower(), "rule 1: answer only from the pieces"
    assert "[" in SYSTEM and "§" in SYSTEM, "rule 2: an example of a [page § section] citation"


def test_messages_hold_the_labelled_chunks_before_the_question():
    kept = [
        Chunk(
            "returns-and-refunds.md",
            "Returns",
            "What a return costs",
            "### What a return costs\nR$ 19.90",
        ),
        Chunk("orbit-stars.md", "Orbit Stars", "Levels", "## Levels\nGold"),
    ]
    messages = build_messages("How much is a return?", kept)
    assert [m["role"] for m in messages] == ["system", "user"]
    assert messages[0]["content"] == SYSTEM
    user = messages[1]["content"]
    first, second = (user.index(format_chunk(c)) for c in kept)
    assert first < second, "the chunks in their order, best first"
    assert user.rstrip().endswith("Question: How much is a return?"), "the question comes last"
    assert '<chunk label="returns-and-refunds § What a return costs">' in user


def test_messages_without_chunks_say_so():
    user = build_messages("Anything?", [])[1]["content"]
    assert "none were found" in user and user.rstrip().endswith("Question: Anything?")


# --- everything together ----------------------------------------------------------------------


def test_the_whole_chain_on_the_handbook(pages):
    embedder = FakeEmbedder()
    index, _ = build_index(pages, embedder)
    assert np.allclose(np.linalg.norm(index.vectors, axis=1), 1.0, atol=1e-5)
    seen = {}

    def fake_model(messages):
        seen["messages"] = messages
        return {"text": "R$ 19.90 [returns-and-refunds § What a return costs].", "prompt_tokens": 9}

    result = answer("What does a change-of-mind return cost?", index, embedder, fake_model)
    assert "returns-and-refunds § What a return costs" in result["sources"][:3]
    assert (
        sum(count_tokens(format_chunk(c)) + 2 for c in index.chunks if c.label in result["sources"])
        <= 1000
    )
    assert seen["messages"][1]["content"].endswith("What does a change-of-mind return cost?")
    assert set(result["seconds"]) == {"retrieve", "budget+prompt", "generate"}
