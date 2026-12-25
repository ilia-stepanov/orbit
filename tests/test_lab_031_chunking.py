"""Tests for the lab of iteration 031 (chunking). They need no model and no graphics card.

They check the small functions of labs/031-chunking/chunk_lab.py on a made-up page:
    overlap_for()       15% of the chunk size
    rule_spans()        the sentences that answer a question on their own
    rule_kept_whole()   whether a chunk boundary cut every such sentence
    keyword_ranking()   the keyword search of 'What RAG is, and the simplest one', on chunks
    answer_found()      a chunk of the right page that holds the answer is in the top k
"""

import sys
from pathlib import Path

LAB = Path(__file__).parent.parent / "labs" / "031-chunking"
sys.path.insert(0, str(LAB))  # so that "import chunk_lab" finds the lab's file

# This import must come after the line above.
import chunk_lab

from orbit.retrieval.chunking import fixed_size_chunks, section_chunks
from orbit.retrieval.handbook import parse_page

TEXT = """# Returns

*Audience: everyone · Owner: Customer support · Last updated: 2026-03-02*

You can return an item for 30 days. Day 30 still counts.

## What a return costs

Since 1 March 2026 a return costs R$ 19.90. Gold members return for free.
"""

PAGE = parse_page("returns.md", TEXT)
QUESTION = {"id": 1, "question": "What does a return cost?", "page": "returns.md"}
QUESTION["must_contain"] = ["19.90"]


def test_overlap_is_15_percent():
    assert [chunk_lab.overlap_for(s) for s in (64, 128, 256, 512)] == [10, 19, 38, 77]


def test_rule_spans_finds_the_answer_sentence():
    spans = chunk_lab.rule_spans(PAGE, ["19.90"])
    assert [PAGE.text[a:b] for a, b in spans] == ["Since 1 March 2026 a return costs R$ 19.90."]


def test_rule_kept_whole_sees_a_cut():
    cut = fixed_size_chunks(PAGE, size=16)  # a boundary falls inside the fee sentence
    whole = section_chunks(PAGE, max_tokens=64)
    assert not chunk_lab.rule_kept_whole(cut, PAGE, QUESTION)
    assert chunk_lab.rule_kept_whole(whole, PAGE, QUESTION)


def test_keyword_ranking_and_answer_found():
    chunks = section_chunks(PAGE, max_tokens=64)
    ranking = chunk_lab.keyword_ranking(QUESTION["question"], chunks, headings=True)
    assert chunks[ranking[0]].headings[-1] == "What a return costs"
    assert chunk_lab.answer_found(ranking, chunks, QUESTION, k=1)
    assert not chunk_lab.answer_found(ranking[1:], chunks, QUESTION, k=1)
