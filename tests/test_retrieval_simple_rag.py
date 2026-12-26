"""Tests for the handbook, the keyword search and the simplest RAG, in src/orbit/retrieval/.

Run:  uv run pytest tests/test_retrieval_simple_rag.py

The tests need no server, no GPU and no model. Where a model would answer, a fake client
answers instead and writes down what it received, so the tests can check what was sent.
"""

import re

import pytest

from orbit.retrieval.handbook import (
    HANDBOOK_DIR,
    Page,
    find_page,
    load_handbook,
    parse_meta,
    parse_page,
    whole_handbook,
)
from orbit.retrieval.keyword_search import keyword_search, words
from orbit.retrieval.simple_rag import (
    MODES,
    ask,
    build_messages,
    contains,
    context_for,
    is_right,
    load_questions,
)

# ------------------------------------------------------------------ the handbook


def test_every_handbook_page_has_a_title_and_metadata():
    pages = load_handbook()
    assert 15 <= len(pages) <= 25
    for page in pages:
        assert page.title != page.name, f"{page.name} has no '# ' title"
        assert {"Audience", "Owner", "Last updated"} <= page.meta.keys(), page.name


def test_the_index_page_is_left_out_unless_asked_for():
    names = [page.name for page in load_handbook()]
    assert "README.md" not in names
    assert "README.md" in [page.name for page in load_handbook(include_index=True)]


def test_the_index_says_the_handbook_is_invented():
    index = (HANDBOOK_DIR / "README.md").read_text(encoding="utf-8")
    assert "invented for the course" in index


def test_links_between_handbook_pages_point_to_real_pages():
    names = {page.name for page in load_handbook(include_index=True)}
    for page in load_handbook(include_index=True):
        for target in re.findall(r"\]\(([\w-]+\.md)\)", page.text):
            assert target in names, f"{page.name} links to missing {target}"


def test_parse_meta_and_parse_page():
    meta = parse_meta("*Audience: everyone · Owner: Support · Last updated: 2026-03-02*")
    assert meta == {"Audience": "everyone", "Owner": "Support", "Last updated": "2026-03-02"}
    page = parse_page("x.md", "# Title here\n\n*Audience: staff · Owner: Data*\n\nText.")
    assert page.title == "Title here"
    assert page.meta == {"Audience": "staff", "Owner": "Data"}
    assert parse_page("y.md", "no title").title == "y.md"


def test_find_page_and_whole_handbook():
    pages = [Page("a.md", "A", "# A\nalpha"), Page("b.md", "B", "# B\nbeta")]
    assert find_page(pages, "b.md").title == "B"
    with pytest.raises(KeyError):
        find_page(pages, "c.md")
    text = whole_handbook(pages)
    assert text.startswith('<page name="a.md">') and text.endswith("</page>")
    assert text.count("<page ") == 2


# ------------------------------------------------------------------ the keyword search


def test_words_lowercases_drops_stop_words_and_a_final_s():
    assert words("How many Days for Refunds?") == ["many", "day", "refund"]
    assert words("São Paulo, R$ 19.90") == ["são", "paulo", "r", "19", "90"]
    assert words("was it") == []  # both are stop words


def test_search_ranks_by_matched_words_with_the_title_counting_twice():
    pages = [
        Page("gift.md", "Gift cards", "Gift cards are valid for 24 months."),
        Page("stars.md", "Orbit Stars", "Stars expire after 12 months. Gift cards earn none."),
        Page("rides.md", "Rides", "A driver picks you up."),
    ]
    hits = keyword_search("How long is a gift card valid?", pages)
    assert [hit.page.name for hit in hits] == ["gift.md", "stars.md"]  # rides.md: score 0
    # gift.md: "gift", "card" and "valid" are in the text ("long" is not), and "gift" and
    # "card" are in the title too, so they count twice: 3 + 2
    assert hits[0].matched == ("card", "gift", "valid")
    assert hits[0].score == 3 + 2
    assert hits[1].score == 2  # "gift" and "card" in the text, nothing in the title


def test_search_returns_nothing_when_no_word_is_shared():
    pages = [Page("a.md", "A", "apples and pears")]
    assert keyword_search("trains?", pages) == []


def test_equal_scores_are_ordered_by_name():
    pages = [Page("b.md", "B", "refund"), Page("a.md", "A", "refund")]
    assert [h.page.name for h in keyword_search("refund", pages)] == ["a.md", "b.md"]


# ------------------------------------------------------------------ the question set


def test_every_question_points_to_a_real_page_and_can_be_checked():
    names = {page.name for page in load_handbook()}
    questions = load_questions(kind=None)
    assert len({q["id"] for q in questions}) == len(questions)  # ids are unique
    for q in questions:
        if q["kind"] == "answerable":
            assert q["page"] in names, q
            assert q["must_contain"], q
            # the right answer written in the set passes its own check
            assert is_right(q["answer"], q["must_contain"]), q
        else:
            assert q["kind"] == "unanswerable" and q["page"] is None, q
        if q["confusable_with"] is not None:
            assert q["confusable_with"] in names, q


def test_the_required_facts_are_on_the_right_page():
    """Every number a question checks for is written on the page the question names."""
    pages = load_handbook()
    for q in load_questions():
        text = find_page(pages, q["page"]).text
        for entry in q["must_contain"]:
            assert any(contains(text, s) for s in entry.split("|")), (q["id"], entry)


def test_contains_matches_whole_numbers_only():
    assert contains("within 3 days", "3")
    assert not contains("within 30 days", "3")
    assert not contains("13 days", "3")
    assert contains("It costs R$ 19.90.", "19.90")
    assert contains("You get 5% extra", "5%")
    assert is_right("From 8:00 to 22:00", ["8:00|8 am", "22:00|10 pm"])
    assert not is_right("From 8:00 to 20:00", ["8:00|8 am", "22:00|10 pm"])


def test_contains_does_not_find_a_number_inside_a_longer_number():
    # the bug found in 'Hallucinations: measure and reduce': "500" was found in "R$ 1,500"
    assert not contains("A refund of more than R$ 1,500 is checked", "500")
    assert not contains("more than R$ 1.500", "500")
    assert not contains("R$ 500.75", "500")
    assert contains("Refunds up to R$ 500, then a manager", "500")
    assert contains("It is R$ 500.", "500")
    assert contains("from 1,500 up", "1,500")


# ------------------------------------------------------------------ the prompt and the model


def test_build_messages_without_and_with_pages():
    bare = build_messages("Q?")
    assert [m["role"] for m in bare] == ["system", "user"]
    assert bare[1]["content"] == "Q?"
    page = Page("returns-and-refunds.md", "Returns", "# Returns\n30 days.")
    grounded = build_messages("Q?", [page])[1]["content"]
    assert '<page name="returns-and-refunds.md">' in grounded
    assert grounded.index("30 days.") < grounded.index("Question: Q?")  # pages first


def test_context_for_each_mode():
    pages = load_handbook()
    item = {"question": "How long is an Orbit gift card valid?", "page": "warranty.md"}
    assert context_for("none", item, pages) == []
    assert [p.name for p in context_for("page", item, pages)] == ["warranty.md"]
    assert [p.name for p in context_for("search", item, pages)] == ["gift-cards.md"]
    assert len(context_for("all", item, pages)) == len(pages)
    with pytest.raises(ValueError):
        context_for("everything", item, pages)
    assert set(MODES) == {"none", "page", "search", "all"}


class FakeClient:
    """Stands in for ModelClient: records each body and answers with a fixed text."""

    def __init__(self, text: str = "  You have 90 days.  "):
        self.text = text
        self.bodies = []

    def post(self, path: str, body: dict) -> dict:
        assert path == "/v1/chat/completions"
        self.bodies.append(body)
        return {
            "choices": [{"message": {"role": "assistant", "content": self.text}}],
            "usage": {"prompt_tokens": 123, "completion_tokens": 5},
        }


def test_ask_sends_greedy_requests_and_returns_the_numbers():
    client = FakeClient()
    answer = ask(client, build_messages("Q?"), max_tokens=50)
    assert answer.text == "You have 90 days."  # spaces around it removed
    assert answer.prompt_tokens == 123
    assert answer.seconds >= 0
    assert client.bodies[0]["temperature"] == 0
    assert client.bodies[0]["max_tokens"] == 50
