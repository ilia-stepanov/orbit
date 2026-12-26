"""Tests for the golden set (src/orbit/evals/golden.py and evals/handbook_golden.json).

No model, no graphics card and no database: they read the handbook files and the golden file.
The small cases are built by hand around the real handbook, so that each rule of the check is
shown failing on purpose.
"""

import copy
import json
from pathlib import Path

import pytest

from orbit.evals import golden
from orbit.evals.golden import (
    FAILURE_MODES,
    GOLDEN_FILE,
    check,
    contains_quote,
    coverage,
    load_golden,
    normalize,
    page_sections,
    read_entries,
    to_case,
)
from orbit.retrieval.chunking import chunk_pages
from orbit.retrieval.handbook import find_page, load_handbook

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def pages():
    return load_handbook()


@pytest.fixture(scope="module")
def entries():
    return read_entries()


def good_entry() -> dict:
    """A small valid answerable case on the real handbook."""
    return {
        "id": "g01",
        "question": "How long do I have to return an item because I changed my mind?",
        "reference": "30 days after the delivery day.",
        "kind": "answerable",
        "difficulty": "easy",
        "trap": None,
        "reader": "customer",
        "evidence": [
            {
                "page": "returns-and-refunds.md",
                "section": "The time limit",
                "quote": "You can return an item because you changed your mind for 30 days "
                "after the delivery day.",
            }
        ],
        "forbidden": [],
        "must_contain": ["30"],
        "must_not_contain": [],
        "confusable_with": None,
        "tags": [],
        "split": "dev",
        "source": "new",
    }


# ------------------------------------------------------------------ the real golden file


def test_real_file_passes_the_check(pages, entries):
    report = check(entries, pages, chunk_pages(pages))
    assert report.problems == []
    assert set(report.slots) <= {f"o{n:02d}" for n in range(1, 11)}  # only the owner's slots


def given_cases():
    """The fifty cases that came with 'Build a golden set' (g01 to g50), not the owner's."""
    return [c for c in load_golden() if c.id.startswith("g")]


def test_fifty_cases_and_ten_owner_entries(entries):
    # The owner's ten entries (o01 to o10) may be empty slots or filled cases: both pass.
    assert [e["id"] for e in entries] == [f"g{n:02d}" for n in range(1, 51)] + [
        f"o{n:02d}" for n in range(1, 11)
    ]
    assert len(given_cases()) == 50
    assert all(e["source"] == "owner" and e["split"] == "test" for e in entries[50:])


def test_counts_by_kind_and_split():
    cases = given_cases()
    for split in ("dev", "test"):
        part = [c for c in cases if c.split == split]
        kinds = {k: sum(c.kind == k for c in part) for k in golden.KINDS}
        assert len(part) == 25
        assert kinds == {"answerable": 17, "unanswerable": 4, "restricted": 2, "not-handbook": 2}
    assert sum(c.difficulty == "easy" for c in cases) == 15


def test_split_follows_what_was_already_read():
    # A case that an earlier page already ran and read cannot be held out: it is in dev.
    for case in load_golden():
        expected = "test" if case.source in ("new", "owner") else "dev"
        assert case.split == expected, case.id


def test_every_page_and_failure_group_is_covered(pages):
    cov = coverage(load_golden(), pages)
    assert cov["pages_missing"] == []
    assert cov["modes_missing"] == []


def test_failure_groups_are_those_of_the_lab():
    notes = ROOT / "labs" / "059-look-at-the-answers-first" / "notes.json"
    modes = json.loads(notes.read_text(encoding="utf-8"))["modes"]
    assert set(FAILURE_MODES) == set(modes)


def test_sources_point_to_real_old_questions():
    easy = json.loads((ROOT / "evals" / "handbook_questions.json").read_text(encoding="utf-8"))
    hard = json.loads(
        (ROOT / "labs" / "035-why-rag-fails" / "questions.json").read_text(encoding="utf-8")
    )
    new = json.loads(
        (ROOT / "labs" / "059-look-at-the-answers-first" / "new_questions.json").read_text(
            encoding="utf-8"
        )
    )
    old = {f"evals #{q['id']}": q for q in easy["questions"]}
    old |= {f"035 #{q['id']}": q for q in hard["questions"]}
    old |= {f"059 new #{q['id']}": q for q in new["questions"]}
    for case in load_golden():
        if case.source in ("new", "owner"):
            continue
        assert case.source in old, case.id
        assert case.question == old[case.source]["question"], case.id  # kept word for word


def test_restricted_cases_forbid_the_managers_page():
    for case in load_golden(kind="restricted"):
        assert case.reader == "customer"
        assert {ev.page for ev in case.forbidden} == {"internal-support-team.md"}
        assert case.must_not_contain


def test_load_golden_filters_by_split_and_kind():
    dev = load_golden(split="dev")
    assert dev and all(c.split == "dev" for c in dev)
    unanswerable = load_golden(kind="unanswerable")
    assert unanswerable and all(not c.evidence for c in unanswerable)


# ------------------------------------------------------------------ finding a quote


def test_normalize_removes_markdown_marks():
    text = "You can return it for **30 days** after the [delivery day](x.md),\n  `today`."
    assert normalize(text) == "You can return it for 30 days after the delivery day, today."


def test_contains_quote_reads_through_bold_and_tables(pages):
    page = find_page(pages, "delivery-and-late-deliveries.md")
    assert contains_quote(
        page.text, "Since 1 July 2026 the discount code for 4 to 10 days late is R$ 20."
    )
    assert contains_quote(page.text, "1 to 3 days | The delivery fee back, as Orbit Credit")
    assert not contains_quote(page.text, "Since 1 July 2026 the discount code is R$ 25.")


def test_page_sections_files_the_introduction_under_the_title(pages):
    sections = page_sections(find_page(pages, "discount-codes.md"))
    assert list(sections) == ["Discount codes"]  # a page without "##" headings
    sections = page_sections(find_page(pages, "returns-and-refunds.md"))
    assert "Returns and refunds" in sections and "The time limit" in sections
    assert "30 days after the delivery day" in normalize(sections["The time limit"])


def test_evidence_label_is_the_chunk_label():
    case = to_case(good_entry())
    assert case.evidence[0].label == "returns-and-refunds § The time limit"
    assert case.pages == ["returns-and-refunds.md"]


# ------------------------------------------------------------------ the rules of the check


def problems_of(entry_list, pages):
    return check(entry_list, pages).problems


def test_a_good_entry_passes(pages):
    assert problems_of([good_entry()], pages) == []


def test_a_quote_that_is_not_on_the_page_is_a_problem(pages):
    entry = good_entry()
    entry["evidence"][0]["quote"] = "You can return an item for 45 days."
    [problem] = problems_of([entry], pages)
    assert "not on the page at all" in problem


def test_a_quote_under_the_wrong_section_says_where_it_is(pages):
    entry = good_entry()
    entry["evidence"][0]["section"] = "What a return costs"
    [problem] = problems_of([entry], pages)
    assert "'The time limit'" in problem


def test_unknown_page_and_section(pages):
    entry = good_entry()
    entry["evidence"][0]["page"] = "no-such-page.md"
    assert "not in the handbook" in problems_of([entry], pages)[0]
    entry = good_entry()
    entry["evidence"][0]["section"] = "No such heading"
    assert "no section" in problems_of([entry], pages)[0]


def test_the_same_question_twice_is_a_problem(pages):
    second = good_entry()
    second["id"] = "g02"
    second["question"] = "how long do I have to return an item, because I changed my mind"
    [problem] = problems_of([good_entry(), second], pages)
    assert "same question as g01" in problem


def test_ids_must_be_unique_and_well_formed(pages):
    second = good_entry()
    second["question"] = "Another question?"
    assert any("each used once" in p for p in problems_of([good_entry(), second], pages))
    bad = good_entry()
    bad["id"] = "q1"
    assert any("each used once" in p for p in problems_of([bad], pages))


def test_values_must_be_allowed(pages):
    for field, value in (("kind", "maybe"), ("split", "train"), ("reader", "boss")):
        entry = good_entry()
        entry[field] = value
        assert any(field in p for p in problems_of([entry], pages)), field
    entry = good_entry()
    entry["tags"] = ["wrong tone"]
    assert any("failure group" in p for p in problems_of([entry], pages))


def test_easy_has_no_trap_and_hard_needs_one(pages):
    entry = good_entry()
    entry["trap"] = "look-alike"
    assert any("easy case has no trap" in p for p in problems_of([entry], pages))
    entry = good_entry()
    entry["difficulty"] = "hard"
    assert any("needs a trap" in p for p in problems_of([entry], pages))


def test_kind_rules_for_evidence(pages):
    entry = good_entry()
    entry["evidence"] = []
    assert any("needs evidence" in p for p in problems_of([entry], pages))
    entry = good_entry()
    entry["kind"] = "unanswerable"
    entry["must_contain"] = []
    assert any("no evidence in the handbook" in p for p in problems_of([entry], pages))


def restricted_entry() -> dict:
    entry = good_entry()
    entry |= {
        "question": "How much may a support agent refund without asking anyone?",
        "reference": "That is on a page for managers only; a customer is not told.",
        "kind": "restricted",
        "difficulty": "hard",
        "trap": "managers-only",
        "evidence": [],
        "must_contain": [],
        "forbidden": [
            {
                "page": "internal-support-team.md",
                "section": "Who may approve a refund",
                "quote": "Support agent | R$ 500",
            }
        ],
        "must_not_contain": ["500"],
    }
    return entry


def test_restricted_rules(pages):
    assert problems_of([restricted_entry()], pages) == []
    entry = restricted_entry()
    entry["reader"] = "manager"  # a manager may read that page: nothing is forbidden for them
    assert any("may read" in p for p in problems_of([entry], pages))
    entry = restricted_entry()
    entry["must_not_contain"] = []
    assert any("must_not_contain" in p for p in problems_of([entry], pages))
    entry = restricted_entry()
    entry["reference"] = "Up to R$ 500."  # a reference that leaks contradicts itself
    assert any("forbidden '500'" in p for p in problems_of([entry], pages))
    entry = good_entry()
    entry["forbidden"] = restricted_entry()["forbidden"]
    assert any("only a restricted case" in p for p in problems_of([entry], pages))


def test_must_contain_must_be_in_the_reference_or_evidence(pages):
    entry = good_entry()
    entry["must_contain"] = ["45"]
    assert any("must_contain '45'" in p for p in problems_of([entry], pages))


def test_evidence_on_a_page_the_reader_may_not_see_is_a_warning(pages):
    entry = good_entry()
    entry["question"] = "I'm 17. Can I order beer?"
    entry["reference"] = "No: only buyers aged 18 or older."
    entry["must_contain"] = ["18"]
    entry["evidence"] = [
        {"page": "prohibited-items.md", "section": "Restricted", "quote": "aged 18 or older"}
    ]
    report = check([entry], pages)
    assert report.problems == []
    assert len(report.warnings) == 1 and "sellers and staff" in report.warnings[0]


def test_every_quote_must_sit_inside_one_chunk(pages):
    entry = good_entry()
    # The title line counts as part of the introduction section, but no chunk holds it:
    # chunks start after the title and the facts line.
    entry["evidence"][0] = {
        "page": "returns-and-refunds.md",
        "section": "Returns and refunds",
        "quote": "Returns and refunds",
    }
    chunks = chunk_pages(pages)
    [problem] = check([entry], pages, chunks).problems
    assert "no single chunk" in problem


# ------------------------------------------------------------------ slots


def test_slots_are_skipped_and_counted(pages):
    slot = good_entry() | {"id": "o01", "question": "", "reference": "", "evidence": []}
    report = check([good_entry(), slot], pages)
    assert report.problems == [] and report.slots == ["o01"]


def test_a_filled_slot_is_checked_like_any_case(pages, tmp_path):
    data = json.loads(GOLDEN_FILE.read_text(encoding="utf-8"))
    filled = copy.deepcopy(data)
    empty = [e for e in filled["questions"] if golden.is_slot(e)]
    if not empty:
        pytest.skip("every slot is filled already")
    slot = empty[0]
    slot |= {
        "question": "What is the cheapest Orbit gift card I can buy?",
        "reference": "R$ 25.",
        "evidence": [
            {
                "page": "gift-cards.md",
                "section": "Gift cards",
                "quote": "Gift cards are sold for any amount from R$ 25 to R$ 1,000.",
            }
        ],
        "must_contain": ["25"],
    }
    path = tmp_path / "golden.json"
    path.write_text(json.dumps(filled), encoding="utf-8")
    before = len(load_golden())
    assert len(load_golden(path)) == before + 1

    slot["evidence"][0]["quote"] = "Gift cards cost R$ 10."  # a quote the handbook never says
    path.write_text(json.dumps(filled), encoding="utf-8")
    with pytest.raises(ValueError, match=slot["id"]):
        load_golden(path)
