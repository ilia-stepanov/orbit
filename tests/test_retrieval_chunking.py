"""Tests for src/orbit/retrieval/chunking.py. They need no model, no graphics card and no
database: a made-up page is cut with simple_token_spans, which counts every word and every
punctuation mark as one token.

What they check:
    token_windows()       the windows of fixed-size chunking, with and without overlap
    fixed_size_chunks()   sizes, overlap, character positions, metadata
    heading path          which headings are above a chunk, as in a table of contents
    sections()            one stretch per heading; empty headings are dropped
    section_chunks()      one chunk per section; long sections split at blank lines first
    search_text()         the heading path in front of the text
And, on the real handbook, that every chunk is a true slice of its page.
"""

from itertools import pairwise

import pytest

from orbit.retrieval.chunking import (
    Chunk,
    body_start,
    chunk_pages,
    fixed_size_chunks,
    heading_marks,
    path_at,
    section_chunks,
    sections,
    simple_token_spans,
    token_windows,
)
from orbit.retrieval.handbook import load_handbook, parse_page

PAGE_TEXT = """# Returns

*Audience: everyone · Owner: Customer support · Last updated: 2026-03-02*

You can send things back.

## Change of mind

### The time limit

You can return an item for 30 days after the delivery day. Day 30 still counts.

### What a return costs

Since 1 March 2026 a return costs R$ 19.90.

## Large refunds

A refund of more than R$ 1,500 is checked by a team lead.
"""


@pytest.fixture
def page():
    return parse_page("returns.md", PAGE_TEXT)


def words_of(text):
    """The rough tokens of a text, as strings."""
    return [text[a:b] for a, b in simple_token_spans(text)]


# ------------------------------------------------------------------ counting and windows


def test_simple_token_spans_counts_words_and_marks():
    assert words_of("Day 30 still counts.") == ["Day", "30", "still", "counts", "."]
    assert words_of("R$ 19.90") == ["R", "$", "19", ".", "90"]


def test_token_windows_without_overlap():
    assert token_windows(10, 4, 0) == [(0, 4), (4, 8), (8, 10)]


def test_token_windows_with_overlap_share_tokens():
    # step = 4 - 1 = 3: token 3 is in the first and the second window, token 6 in the
    # second and the third; the last window ends at the last token
    assert token_windows(10, 4, 1) == [(0, 4), (3, 7), (6, 10)]


def test_token_windows_short_text_is_one_window():
    assert token_windows(3, 64, 10) == [(0, 3)]
    assert token_windows(0, 64, 0) == []


@pytest.mark.parametrize("size, overlap", [(0, 0), (4, 4), (4, -1), (4, 9)])
def test_token_windows_refuses_bad_settings(size, overlap):
    with pytest.raises(ValueError):
        token_windows(10, size, overlap)


# ------------------------------------------------------------------ fixed-size chunks


def test_body_skips_title_and_facts_line(page):
    assert page.text[body_start(page) :].startswith("You can send things back.")


def test_fixed_chunks_have_the_size_and_cover_the_body(page):
    chunks = fixed_size_chunks(page, size=8)
    assert all(c.tokens <= 8 for c in chunks)
    assert all(c.tokens == 8 for c in chunks[:-1])  # only the last one may be shorter
    body_tokens = words_of(page.text[body_start(page) :])
    assert sum(c.tokens for c in chunks) == len(body_tokens)  # no overlap: no token twice


def test_fixed_chunks_overlap_repeats_the_tail(page):
    chunks = fixed_size_chunks(page, size=8, overlap=3)
    for left, right in pairwise(chunks):
        assert words_of(left.text)[-3:] == words_of(right.text)[:3]


def test_overlap_keeps_a_short_cut_sentence_whole(page):
    # without overlap, some chunk boundary falls inside the fee sentence;
    # with 12 tokens of overlap, one chunk holds all of it
    sentence = "Since 1 March 2026 a return costs R$ 19.90."
    assert not any(sentence in c.text for c in fixed_size_chunks(page, size=16))
    assert any(sentence in c.text for c in fixed_size_chunks(page, size=16, overlap=12))


def test_chunk_text_is_a_slice_of_the_page(page):
    for c in fixed_size_chunks(page, size=8, overlap=2):
        assert page.text[c.start : c.end] == c.text
        assert c.text == c.text.strip()


def test_chunks_keep_metadata(page):
    chunks = fixed_size_chunks(page, size=8)
    first = chunks[0]
    assert first.page == "returns.md" and first.title == "Returns"
    assert first.meta["Audience"] == "everyone"
    assert first.meta["Last updated"] == "2026-03-02"
    assert [c.position for c in chunks] == list(range(len(chunks)))
    assert first.id == "returns.md#0"


def test_meta_is_copied_per_chunk(page):
    a, b = fixed_size_chunks(page, size=8)[:2]
    a.meta["Audience"] = "changed"
    assert b.meta["Audience"] == "everyone"
    assert page.meta["Audience"] == "everyone"


# ------------------------------------------------------------------ headings


def test_heading_path_follows_the_table_of_contents(page):
    marks = heading_marks(page)
    at = page.text.index("Since 1 March")
    assert path_at(marks, at, page.title) == ("Returns", "Change of mind", "What a return costs")
    at = page.text.index("A refund of more")
    assert path_at(marks, at, page.title) == ("Returns", "Large refunds")  # "###" dropped
    assert path_at(marks, 0, page.title) == ("Returns",)


def test_hash_inside_code_is_not_a_heading():
    text = "# T\n\n```\n# not a heading\n```\n\n## Real\n\ntext\n"
    names = [name for _, _, name in heading_marks(parse_page("x.md", text))]
    assert names == ["T", "Real"]


# ------------------------------------------------------------------ structure-aware chunks


def test_sections_drop_headings_without_text(page):
    texts = [page.text[a:b].strip() for a, b in sections(page)]
    assert texts[0] == "You can send things back."  # the introduction
    assert not any(t == "## Change of mind" for t in texts)
    assert len(texts) == 4  # intro, time limit, cost, large refunds


def test_section_chunks_are_one_per_section(page):
    chunks = section_chunks(page, max_tokens=256)
    assert [c.headings[-1] for c in chunks] == [
        "Returns",
        "The time limit",
        "What a return costs",
        "Large refunds",
    ]
    assert chunks[2].text.startswith("### What a return costs")
    assert "19.90" in chunks[2].text and "30 days" not in chunks[2].text


def test_long_section_splits_at_blank_lines_first():
    paragraphs = ["First rule has five words.", "Second rule has five words.", "Third one."]
    page = parse_page("p.md", "# P\n\n## Rules\n\n" + "\n\n".join(paragraphs) + "\n")
    chunks = section_chunks(page, max_tokens=12)
    assert all(c.tokens <= 12 for c in chunks)
    # no chunk starts or ends in the middle of a paragraph
    for c in chunks:
        assert all(p in c.text or p not in page.text[c.start : c.end + 1] for p in paragraphs)
    assert any(c.text.endswith("five words.") for c in chunks)


def test_one_long_line_is_cut_by_tokens():
    page = parse_page("p.md", "# P\n\n" + " ".join(f"w{i}" for i in range(30)) + "\n")
    chunks = section_chunks(page, max_tokens=10)
    assert [c.tokens for c in chunks] == [10, 10, 10]


def test_search_text_puts_the_heading_path_first(page):
    chunk = section_chunks(page)[2]
    assert chunk.search_text().startswith("Returns > Change of mind > What a return costs\n")
    assert chunk.search_text(with_headings=False) == chunk.text


def test_chunk_pages_knows_two_strategies(page):
    assert len(chunk_pages([page], "sections", 256)) == 4
    assert all(isinstance(c, Chunk) for c in chunk_pages([page], "fixed", 8, 2))
    with pytest.raises(ValueError):
        chunk_pages([page], "sentences")


# ------------------------------------------------------------------ the real handbook


@pytest.mark.parametrize("strategy, size, overlap", [("fixed", 64, 10), ("sections", 256, 0)])
def test_real_handbook_chunks_are_true_slices(strategy, size, overlap):
    pages = {p.name: p for p in load_handbook()}
    chunks = chunk_pages(list(pages.values()), strategy, size, overlap)
    assert {c.page for c in chunks} == set(pages)  # every page has chunks
    for c in chunks:
        assert pages[c.page].text[c.start : c.end] == c.text
        assert c.headings[0] == pages[c.page].title
        assert c.meta == pages[c.page].meta
        if strategy == "sections":
            assert c.tokens <= size
