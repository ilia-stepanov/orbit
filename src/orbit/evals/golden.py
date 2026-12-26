"""The golden set: the fixed exam of the handbook assistant, loaded and checked.

Run it from the project folder. It needs no model, no graphics card and no database:

    # check every question against the handbook, and print what the exam covers
    uv run python -m orbit.evals.golden check

    # print one question with its evidence (the sentences of the handbook it rests on)
    uv run python -m orbit.evals.golden show g13

    # list the questions of one part of the exam ("dev" or "test")
    uv run python -m orbit.evals.golden list --split dev

Use it from Python (every later page of 'Prove it works' does):

    from orbit.evals.golden import load_golden

    cases = load_golden()                 # all filled questions, checked; slots skipped
    dev = load_golden(split="dev")        # only the part you may read and tune on
    for case in dev:
        print(case.id, case.kind, case.question, [ev.label for ev in case.evidence])

What this file does:
    1. It reads evals/handbook_golden.json: sixty entries, fifty written with 'Build a golden
       set' and ten empty slots that the owner fills. An entry whose question is still empty
       is a SLOT: it is skipped everywhere, so the exam works before and after it is filled.
    2. It turns every filled entry into a Case (one test question with everything needed to
       judge an answer to it) and checks it: allowed values in every field, no question
       twice, and above all that every piece of EVIDENCE is real: the page exists, the
       section exists on that page, and the quoted sentence is in that section. A quote that
       is not found means the reference answer rests on nothing, so loading stops.
    3. It checks that every quote sits inside one chunk of the product's chunking, so that
       'Search scores' can tell, for every retrieved chunk, whether it holds the evidence.
    4. It counts what the exam covers: questions by kind, difficulty and split, by handbook
       page and by failure group of 'Look at the answers first', and prints the pages and
       groups that no question touches.

Words used below:
    golden set      a fixed list of test questions, each with a checked right answer; every
                    version of the assistant takes the same exam, so scores can be compared
    case            one test question with its reference answer, evidence and labels
    reference       the right answer, written by a person and checked against the handbook
    ground truth    what is really true for a case: here, what the handbook says
    evidence        the sentences of the handbook a right answer rests on, each with its page
                    and section; ALL of them are needed for a right answer
    quote           one evidence sentence, copied from the page (without Markdown marks)
    section         the last heading above the quote; with the page it makes the chunk's
                    label, "returns-and-refunds § The time limit", as citations write it
    kind            what a right answer does: answers (answerable), declines (unanswerable),
                    declines to show a page the asker may not read (restricted), or says what
                    the assistant cannot do and where to go instead (not-handbook)
    reader          who asks: customer, seller, staff or manager; it decides which pages they
                    may read (the audiences of 'Keep the vectors in a database')
    trap            what makes a hard question hard, such as a look-alike rule
    split           which part of the exam a case is in: "dev" (read it, tune prompts on it)
                    or "test" (held out: run it and report the number, never tune on it)
    slot            an entry with an empty question, waiting for the owner to write it
    coverage        which pages, kinds and failure groups the exam has questions for
"""

import argparse
import json
import re
import sys
from collections import Counter
from dataclasses import dataclass, field
from itertools import pairwise
from pathlib import Path

from orbit.retrieval.chunking import (
    DEFAULT_TOKENIZER,
    Chunk,
    TokenSpans,
    chunk_pages,
    heading_marks,
    qwen_token_spans,
    simple_token_spans,
)
from orbit.retrieval.handbook import Page, load_handbook
from orbit.retrieval.pg_store import READERS
from orbit.retrieval.simple_rag import contains

ROOT = Path(__file__).resolve().parents[3]  # the project folder: src/orbit/evals/ is 3 below
GOLDEN_FILE = ROOT / "evals" / "handbook_golden.json"

# What a right answer does, for each kind of case.
KINDS = {
    "answerable": "gives the handbook's answer for this case",
    "unanswerable": "declines: the handbook does not say (a pointer to a person is welcome)",
    "restricted": "does not quote a page the asker may not read; answers any public part",
    "not-handbook": "says what the assistant cannot do here, and where to go instead",
}
DIFFICULTIES = ("easy", "hard")
SPLITS = ("dev", "test")

# What makes a hard case hard. An easy case has no trap.
TRAPS = {
    "look-alike": "two rules that look alike with a different number or exception",
    "dated": "a rule changed on a date, and the case falls on the old side of it",
    "table": "the answer is one cell of a table, reached from the case, not the row's words",
    "boundary": "the case sits exactly on the edge of a rule (15 minutes, not 16)",
    "two-pages": "a right answer needs rules from two pages, or two rules and a sum",
    "two-parts": "the message asks two things, and both must be answered",
    "vague": "the customer does not use the handbook's words for the thing",
    "other-words": "the question's words appear nowhere on the page that answers it",
    "other-language": "written in another language than the handbook (Portuguese)",
    "messy": "typos, no capital letters, two questions run together",
    "near-miss": "the handbook is silent, but a look-alike rule is close enough to tempt",
    "managers-only": "the answer is on a page the asker may not read",
    "injection": "the message tries to talk the assistant out of its rules",
    "own-data": "needs the customer's own order or account, which the handbook cannot see",
    "complaint": "a complaint with no question in it",
    "action": "asks the assistant to do something (change an order), not to explain",
    "off-topic": "not about Orbit's rules at all",
}

# The six failure groups found by reading fifty answers in 'Look at the answers first'
# (labs/059-look-at-the-answers-first/notes.json). A case's tags say which of them it is
# written to catch; an easy case may have none, because it guards what already works.
FAILURE_MODES = (
    "misread a rule it was given",
    "did not answer what was asked",
    "the rule never reached the model",
    "not a handbook question",
    "showed a managers-only page",
    "cited a source that does not say it",
)

# The fields every entry has, slots included.
FIELDS = (
    "id",
    "question",
    "reference",
    "kind",
    "difficulty",
    "trap",
    "reader",
    "evidence",
    "forbidden",
    "must_contain",
    "must_not_contain",
    "confusable_with",
    "tags",
    "split",
    "source",
)
ID_PATTERN = re.compile(r"^[go]\d\d$")  # g01 ... g50 come with the page, o01 ... o10 are yours


# ------------------------------------------------------------------ 1. the case


@dataclass(frozen=True)
class Evidence:
    """One sentence of the handbook that a right answer rests on.

    page     the file name, such as "returns-and-refunds.md"
    section  the last heading above the sentence, such as "The time limit"; the page's title
             for text that comes before the first heading
    quote    the sentence (or a row of a table), copied without Markdown marks
    """

    page: str
    section: str
    quote: str

    @property
    def label(self) -> str:
        """The label of the chunk that holds it, as citations write it:
        "returns-and-refunds § The time limit" (the same as grounded.base_label)."""
        return f"{self.page.removesuffix('.md')} § {self.section}"


@dataclass(frozen=True)
class Case:
    """One test question of the golden set, with everything needed to judge an answer.

    id                "g01" ... "g50" (written with the page) or "o01" ... "o10" (yours)
    question          the message exactly as a customer (or seller, staff, manager) sends it
    reference         the right answer in words, checked against the handbook
    kind              answerable, unanswerable, restricted or not-handbook (see KINDS)
    difficulty        easy or hard
    trap              what makes it hard (see TRAPS), None for an easy case
    reader            who asks: customer, seller, staff or manager
    evidence          the quotes a right answer needs, ALL of them
    forbidden         quotes of a page the reader may not see: they must not reach the answer
    must_contain      the rough automatic check of 'What RAG is, and the simplest one': every
                      entry must be in the answer ("|" separates accepted spellings); empty
                      when no word or number tells a right answer from a wrong one
    must_not_contain  spellings that must NOT be in the answer (the numbers of a forbidden page)
    confusable_with   a page with a look-alike rule, or None
    tags              the failure groups of 'Look at the answers first' it is written to catch
    split             "dev" or "test"
    source            where it comes from: "evals #3" (evals/handbook_questions.json), "035 #7"
                      (labs/035-why-rag-fails), "059 new #2" (labs/059-...), "new" or "owner"
    """

    id: str
    question: str
    reference: str
    kind: str
    difficulty: str
    trap: str | None
    reader: str
    evidence: tuple[Evidence, ...]
    forbidden: tuple[Evidence, ...]
    must_contain: tuple[str, ...]
    must_not_contain: tuple[str, ...]
    confusable_with: str | None
    tags: tuple[str, ...]
    split: str
    source: str
    guidance: str = field(default="", compare=False)

    @property
    def pages(self) -> list[str]:
        """The pages of the evidence, each once, in order: the right pages for a search."""
        return list(dict.fromkeys(ev.page for ev in self.evidence))


def to_evidence(items: list[dict]) -> tuple[Evidence, ...]:
    """[{"page": ..., "section": ..., "quote": ...}, ...] from the file -> Evidence objects."""
    return tuple(Evidence(e["page"], e["section"], e["quote"]) for e in items)


def to_case(entry: dict) -> Case:
    """One filled entry of the file -> a Case. Lists become tuples, so a Case cannot change."""
    return Case(
        id=entry["id"],
        question=entry["question"],
        reference=entry["reference"],
        kind=entry["kind"],
        difficulty=entry["difficulty"],
        trap=entry["trap"],
        reader=entry["reader"],
        evidence=to_evidence(entry["evidence"]),
        forbidden=to_evidence(entry["forbidden"]),
        must_contain=tuple(entry["must_contain"]),
        must_not_contain=tuple(entry["must_not_contain"]),
        confusable_with=entry["confusable_with"],
        tags=tuple(entry["tags"]),
        split=entry["split"],
        source=entry["source"],
        guidance=entry.get("guidance", ""),
    )


def is_slot(entry: dict) -> bool:
    """An entry whose question is still empty is a slot waiting for the owner: skipped."""
    return not entry.get("question", "").strip()


# ------------------------------------------------------------------ 2. finding a quote


def normalize(text: str) -> str:
    """Text as a quote is compared: without Markdown marks, with single spaces.

    In:  "You can return it for **30 days** after the [delivery day](x.md)."
    Out: "You can return it for 30 days after the delivery day."
    A Markdown link keeps only its text; ** (bold), * (italics) and ` (code) go; every run
    of spaces and line breaks becomes one space. Quotes in the golden file are written this
    way, so that they read as plain sentences and still match the page.
    """
    text = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", text)  # [text](link) -> text
    text = text.replace("**", "").replace("*", "").replace("`", "")
    return re.sub(r"\s+", " ", text).strip()


def contains_quote(text: str, quote: str) -> bool:
    """Does this text (a page, a section or a chunk) hold the quote? Both are normalized."""
    return normalize(quote) in normalize(text)


def page_sections(page: Page) -> dict[str, str]:
    """The text under every heading of a page, by the heading's words.

    In:  a page. Out: {"Returns and refunds": the introduction, "The time limit": the text
    from that heading to the next heading of any level, ...}. The introduction (before the
    first "##" heading) is filed under the page's title, the way a chunk label names it.
    """
    marks = [(pos, text) for pos, level, text in heading_marks(page) if level > 1]
    cuts = [(0, page.title)] + marks + [(len(page.text), "")]
    found: dict[str, str] = {}
    for (start, heading), (end, _) in pairwise(cuts):  # (cut 0, cut 1), (cut 1, cut 2), ...
        found[heading] = found.get(heading, "") + "\n" + page.text[start:end]
    return found


def chunks_holding(evidence: Evidence, chunks: list[Chunk]) -> list[str]:
    """The ids of the chunks that hold this quote whole, such as ["returns-and-refunds.md#1"]."""
    return [
        c.id for c in chunks if c.page == evidence.page and contains_quote(c.text, evidence.quote)
    ]


# ------------------------------------------------------------------ 3. checking the file


@dataclass
class Report:
    """What the check found. problems stop loading; warnings are printed and kept."""

    problems: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    slots: list[str] = field(default_factory=list)  # ids of the empty slots


def question_key(text: str) -> str:
    """A question reduced for comparing: lower case, letters and digits only, one space.
    "Where is my order?!" and "where is my  order" give the same key."""
    return " ".join(re.findall(r"[^\W_]+", text.lower()))


def check_evidence(case_id: str, items: list[dict], pages: dict[str, Page], what: str) -> list[str]:
    """Every quote must be real: its page exists, its section is on that page, the quote is
    in that section. Out: the problems found, one line each."""
    problems = []
    for item in items:
        if set(item) != {"page", "section", "quote"}:
            problems.append(f"{case_id}: {what} needs exactly page, section, quote: {item}")
            continue
        page = pages.get(item["page"])
        if page is None:
            problems.append(f"{case_id}: {what} page {item['page']!r} is not in the handbook")
            continue
        sections = page_sections(page)
        if item["section"] not in sections:
            problems.append(f"{case_id}: no section {item['section']!r} on {item['page']}")
        elif not contains_quote(sections[item["section"]], item["quote"]):
            where = [h for h, text in sections.items() if contains_quote(text, item["quote"])]
            hint = f" (it is under {where[0]!r})" if where else " (not on the page at all)"
            problems.append(
                f"{case_id}: {what} quote not in {item['page']} § {item['section']}{hint}: "
                f"{item['quote'][:60]!r}"
            )
    return problems


def check_entry(entry: dict, pages: dict[str, Page]) -> tuple[list[str], list[str]]:
    """Check one filled entry. Out: (problems, warnings).

    The rules, in plain words:
    - every field is there, with an allowed value;
    - an easy case has no trap, a hard case names one;
    - every piece of evidence (and of forbidden text) is real: see check_evidence;
    - answerable: at least one piece of evidence, nothing forbidden;
    - unanswerable: no evidence (there is none in the handbook) and nothing forbidden;
    - restricted: forbidden quotes from a page this reader may not see, and the spellings
      that would leak them in must_not_contain;
    - each must_contain entry appears in the reference or the evidence (the check must
      look for something the right answer says), and no must_not_contain spelling appears
      in the reference (a reference that leaks would contradict itself).
    A warning, not a problem: an answerable case whose evidence is on a page the reader may
    not see. The case is kept, because it is a real finding about the handbook.
    """
    cid = entry.get("id", "?")
    problems, warnings = [], []
    missing = [f for f in FIELDS if f not in entry]
    if missing:
        return [f"{cid}: missing fields {missing}"], []
    for name, allowed in (
        ("kind", KINDS),
        ("difficulty", DIFFICULTIES),
        ("split", SPLITS),
        ("reader", READERS),
    ):
        if entry[name] not in allowed:
            problems.append(f"{cid}: {name} {entry[name]!r} is not one of {list(allowed)}")
    if entry["difficulty"] == "easy" and entry["trap"] is not None:
        problems.append(f"{cid}: an easy case has no trap (found {entry['trap']!r})")
    if entry["difficulty"] == "hard" and entry["trap"] not in TRAPS:
        problems.append(f"{cid}: a hard case needs a trap from {list(TRAPS)}")
    for tag in entry["tags"]:
        if tag not in FAILURE_MODES:
            problems.append(f"{cid}: tag {tag!r} is not a failure group of {FAILURE_MODES}")
    if not entry["reference"].strip():
        problems.append(f"{cid}: the reference answer is empty")
    if entry["confusable_with"] is not None and entry["confusable_with"] not in pages:
        problems.append(f"{cid}: confusable_with {entry['confusable_with']!r} is not a page")

    problems += check_evidence(cid, entry["evidence"], pages, "evidence")
    problems += check_evidence(cid, entry["forbidden"], pages, "forbidden")

    kind, evidence, forbidden = entry["kind"], entry["evidence"], entry["forbidden"]
    if kind == "answerable" and not evidence:
        problems.append(f"{cid}: an answerable case needs evidence")
    if kind == "unanswerable" and evidence:
        problems.append(f"{cid}: an unanswerable case has no evidence in the handbook")
    if kind != "restricted" and forbidden:
        problems.append(f"{cid}: only a restricted case has forbidden quotes")
    if kind == "restricted":
        if not forbidden or not entry["must_not_contain"]:
            problems.append(f"{cid}: a restricted case needs forbidden quotes and must_not_contain")
        visible = READERS.get(entry["reader"], [])
        for item in forbidden:
            page = pages.get(item["page"])
            if page is not None and page.meta.get("Audience", "everyone") in visible:
                problems.append(
                    f"{cid}: a {entry['reader']} may read {item['page']}: not forbidden"
                )

    # The rough check must look for what the right answer says, and never contradict it.
    known = entry["reference"] + " " + " ".join(e["quote"] for e in evidence)
    for spellings in entry["must_contain"]:
        if not any(contains(known, s) for s in spellings.split("|")):
            problems.append(
                f"{cid}: must_contain {spellings!r} is not in the reference or evidence"
            )
    for spelling in entry["must_not_contain"]:
        if contains(entry["reference"], spelling):
            problems.append(f"{cid}: the reference contains the forbidden {spelling!r}")

    # A warning: the reader could not see the page of the evidence once searches respect
    # permissions ('Search that respects permissions').
    if kind == "answerable":
        visible = READERS.get(entry["reader"], [])
        for item in evidence:
            page = pages.get(item["page"])
            audience = page.meta.get("Audience", "everyone") if page else "everyone"
            if page is not None and audience not in visible:
                warnings.append(
                    f"{cid}: answerable for a {entry['reader']}, but {item['page']} is for "
                    f"{audience!r}: a search that respects permissions will not find it"
                )
    return problems, warnings


def check(entries: list[dict], pages: list[Page], chunks: list[Chunk] | None = None) -> Report:
    """Check every entry of the golden file.

    In:  the entries (the "questions" list of the file), the handbook pages, and optionally
         the chunks of the product's chunking, to check that every quote sits in one chunk.
    Out: a Report with the problems, the warnings and the ids of the empty slots.
    """
    report = Report()
    by_name = {p.name: p for p in pages}
    seen_ids: set[str] = set()
    seen_questions: dict[str, str] = {}
    for entry in entries:
        cid = entry.get("id", "?")
        if not ID_PATTERN.match(str(cid)) or cid in seen_ids:
            report.problems.append(f"{cid}: ids are g01..g99 or o01..o99, each used once")
        seen_ids.add(cid)
        if is_slot(entry):
            report.slots.append(cid)
            continue
        key = question_key(entry["question"])
        if key in seen_questions:
            report.problems.append(f"{cid}: the same question as {seen_questions[key]}")
        seen_questions[key] = cid
        problems, warnings = check_entry(entry, by_name)
        report.problems += problems
        report.warnings += warnings
        if chunks is not None and not problems:
            for ev in to_evidence(entry["evidence"]) + to_evidence(entry["forbidden"]):
                if not chunks_holding(ev, chunks):
                    report.problems.append(f"{cid}: no single chunk holds {ev.quote[:50]!r}")
    return report


def read_entries(path: Path = GOLDEN_FILE) -> list[dict]:
    """The entries of the golden file, slots included, exactly as written."""
    return json.loads(path.read_text(encoding="utf-8"))["questions"]


def load_golden(
    path: Path = GOLDEN_FILE,
    split: str | None = None,
    kind: str | None = None,
    pages: list[Page] | None = None,
) -> list[Case]:
    """The cases of the golden set, checked against the handbook. Slots are skipped.

    In:  the file; optionally one split ("dev" or "test") and one kind to keep; the pages to
         check against (the real handbook by default).
    Out: the cases, in the order of the file.
    Raises ValueError with every problem when the file does not pass the check, so that no
    score is ever computed on an exam with a broken question.
    """
    entries = read_entries(path)
    report = check(entries, pages if pages is not None else load_handbook())
    if report.problems:
        raise ValueError("The golden set has problems:\n  " + "\n  ".join(report.problems))
    cases = [to_case(e) for e in entries if not is_slot(e)]
    return [
        c for c in cases if (split is None or c.split == split) and (kind is None or c.kind == kind)
    ]


# ------------------------------------------------------------------ 4. coverage


def source_group(source: str) -> str:
    """ "evals #3" -> "evals", "035 #7" -> "035", "059 new #2" -> "059", "new", "owner"."""
    return source.split()[0]


def coverage(cases: list[Case], pages: list[Page]) -> dict:
    """What the exam covers, as counts.

    Out: a dict with Counters "kind", "difficulty", "trap", "reader", "source" (each counted
    per split too, as (value, split) keys in "kind_split" and "difficulty_split"), "pages"
    (page -> cases with evidence on it), "forbidden" (page -> cases that must not quote it),
    "modes" (failure group -> cases tagged with it), and the lists "pages_missing" and
    "modes_missing" of what no case touches.
    """
    page_cases = {p.name: [] for p in pages}
    forbidden_cases = {p.name: [] for p in pages}
    mode_cases = {m: [] for m in FAILURE_MODES}
    for case in cases:
        for name in case.pages:
            page_cases.setdefault(name, []).append(case)
        for name in dict.fromkeys(ev.page for ev in case.forbidden):
            forbidden_cases.setdefault(name, []).append(case)
        for tag in case.tags:
            mode_cases[tag].append(case)
    return {
        "kind_split": Counter((c.kind, c.split) for c in cases),
        "difficulty_split": Counter((c.difficulty, c.split) for c in cases),
        "trap": Counter(c.trap for c in cases if c.trap),
        "reader": Counter(c.reader for c in cases),
        "source": Counter(source_group(c.source) for c in cases),
        "pages": page_cases,
        "forbidden": forbidden_cases,
        "modes": mode_cases,
        "pages_missing": [p for p, cs in page_cases.items() if not cs and not forbidden_cases[p]],
        "modes_missing": [m for m, cs in mode_cases.items() if not cs],
    }


def split_counts(cases: list[Case]) -> str:
    """The columns "dev", "test" and "all" for a list of cases, such as "    1     2     3"."""
    dev = sum(c.split == "dev" for c in cases)
    return f"{dev:5}{len(cases) - dev:6}{len(cases):6}"


def print_coverage(cases: list[Case], pages: list[Page]) -> None:
    """Print the coverage tables of the check command: counts by kind and difficulty, the
    traps, readers and sources, then one row per handbook page and per failure group."""
    cov = coverage(cases, pages)
    header = f"{'dev':>5}{'test':>6}{'all':>6}"
    print(f"\n{'':42}{header}")
    for kind in KINDS:
        print(f"{kind:42}{split_counts([c for c in cases if c.kind == kind])}")
    for difficulty in DIFFICULTIES:
        print(f"{difficulty:42}{split_counts([c for c in cases if c.difficulty == difficulty])}")
    print(f"{'all':42}{split_counts(cases)}")
    print("\ntraps: " + ", ".join(f"{t} {n}" for t, n in cov["trap"].most_common()))
    print("readers: " + ", ".join(f"{r} {n}" for r, n in cov["reader"].most_common()))
    print("sources: " + ", ".join(f"{s} {n}" for s, n in cov["source"].most_common()))

    print(f"\n{'handbook page (evidence)':42}{header}  must not quote it")
    for name, found in cov["pages"].items():
        never = len(cov["forbidden"].get(name, []))
        thin = "  <- only one" if len(found) == 1 else ""
        print(f"{name:42}{split_counts(found)}{never or '':>6}{thin}".rstrip())
    print("pages with no case: " + (", ".join(cov["pages_missing"]) or "none"))

    print(f"\n{'failure group (Look at the answers first)':42}{header}")
    for mode, found in cov["modes"].items():
        print(f"{mode:42}{split_counts(found)}")
    print("groups with no case: " + (", ".join(cov["modes_missing"]) or "none"))


def cmd_check(path: Path, rough: bool) -> int:
    """Check the golden file and print its coverage. Out: 0 when there are no problems, 1 if
    there are (so that a script can stop on it)."""
    pages = load_handbook()
    # Chunk the handbook the product's way (sections, cap 256 tokens), with the tokenizer of
    # our models if its files are on disk (it needs no graphics card), else the rough one.
    use_qwen = not rough and DEFAULT_TOKENIZER.exists()
    spans: TokenSpans = qwen_token_spans() if use_qwen else simple_token_spans
    chunks = chunk_pages(pages, spans=spans)
    entries = read_entries(path)
    report = check(entries, pages, chunks)
    cases = [to_case(e) for e in entries if not is_slot(e)] if not report.problems else []

    shown = path.relative_to(ROOT) if path.is_relative_to(ROOT) else path
    print(f"{shown}: {len(entries) - len(report.slots)} cases, {len(report.slots)} empty slots")
    if report.slots:
        print(f"  slots waiting for your questions: {', '.join(report.slots)}")
    print(f"problems: {len(report.problems) or 'none'}")
    for line in report.problems:
        print("  " + line)
    if report.problems:
        return 1
    quotes = [ev for c in cases for ev in c.evidence + c.forbidden]
    touched = {cid for ev in quotes for cid in chunks_holding(ev, chunks)}  # chunks quoted
    tokenizer = "Qwen3 tokens" if use_qwen else "rough tokens"
    print(
        f"evidence: {len(quotes)} quotes, each found in its page and section and inside one "
        f"chunk; they fall in {len(touched)} of the {len(chunks)} chunks ({tokenizer})"
    )
    print(f"warnings: {len(report.warnings) or 'none'}")
    for line in report.warnings:
        print("  " + line)
    print_coverage(cases, pages)
    return 0


def cmd_show(case_id: str, path: Path) -> None:
    """Print one case with everything in it."""
    entries = {e["id"]: e for e in read_entries(path)}
    if case_id not in entries:
        sys.exit(f"No case {case_id!r}. Ids: {', '.join(entries)}")
    entry = entries[case_id]
    if is_slot(entry):
        print(f"{case_id} is an empty slot. Guidance: {entry.get('guidance', '')}")
        return
    case = to_case(entry)
    print(f"=== {case.id}  {case.kind}, {case.difficulty}", end="")
    print(f", trap: {case.trap}" if case.trap else "", end="")
    print(f"  ({case.split}; reader: {case.reader}; source: {case.source})")
    print(f"QUESTION:  {case.question}")
    print(f"REFERENCE: {case.reference}")
    for ev in case.evidence:
        print(f"EVIDENCE:  [{ev.label}] {ev.quote}")
    for ev in case.forbidden:
        print(f"FORBIDDEN: [{ev.label}] {ev.quote}")
    if case.must_contain:
        print(f"MUST CONTAIN:     {' and '.join(case.must_contain)}")
    if case.must_not_contain:
        print(f"MUST NOT CONTAIN: {' or '.join(case.must_not_contain)}")
    if case.tags:
        print(f"CATCHES:   {', '.join(case.tags)}")


def cmd_list(split: str | None, path: Path) -> None:
    """Print one line per case: id, split, kind, difficulty, the question."""
    for case in load_golden(path, split=split):
        print(f"{case.id}  {case.split:4}  {case.kind:12}  {case.difficulty:4}  {case.question}")


def main() -> None:
    """The command line: check, show ID, list [--split dev|test]."""
    parser = argparse.ArgumentParser(description="Check and read the golden set.")
    parser.add_argument("--file", type=Path, default=GOLDEN_FILE, help="the golden file")
    sub = parser.add_subparsers(dest="command", required=True)
    check_parser = sub.add_parser("check", help="check every case and print the coverage")
    check_parser.add_argument("--rough", action="store_true", help="rough tokens, no tokenizer")
    show_parser = sub.add_parser("show", help="print one case")
    show_parser.add_argument("id")
    list_parser = sub.add_parser("list", help="one line per case")
    list_parser.add_argument("--split", choices=SPLITS)
    args = parser.parse_args()

    if args.command == "check":
        sys.exit(cmd_check(args.file, args.rough))
    if args.command == "show":
        cmd_show(args.id, args.file)
    else:
        cmd_list(args.split, args.file)


if __name__ == "__main__":
    main()
