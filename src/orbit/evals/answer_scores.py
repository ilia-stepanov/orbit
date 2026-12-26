"""Answer scores: score the answer step on its own, with the scores that code can compute.

Run it from the project folder. The first command needs the model server ('Serve the model
as an API') and a graphics card for the embedding model; the others need no model server:

    # 1. ask every case of the golden set with the product's pipeline (top 10 chunks within
    #    1,000 tokens, the grounded prompt), twice; save the answers with the chunks each one
    #    read into evals/reports/golden-answers.json; print the scorecard
    CUDA_VISIBLE_DEVICES=0 uv run python -m orbit.evals.answer_scores run --runs 2

    # 2. score the saved answers again (the embedding model computes the two meaning
    #    scores; --no-embed skips them and needs no graphics card at all)
    CUDA_VISIBLE_DEVICES=0 uv run python -m orbit.evals.answer_scores score
    uv run python -m orbit.evals.answer_scores score --no-embed --split dev

    # 3. one answer with every score, next to its reference and the chunks it read
    CUDA_VISIBLE_DEVICES=0 uv run python -m orbit.evals.answer_scores show g12

    # 4. the word-overlap scores of every answer next to the rough check, sorted
    CUDA_VISIBLE_DEVICES=0 uv run python -m orbit.evals.answer_scores words

Add --server http://127.0.0.1:8062 (before the command name) for a model server at another
port, and --answers FILE to use another answers file.

Use it from Python (the later pages of 'Prove it works' grade the same saved answers):

    from orbit.evals.answer_scores import load_answers
    meta, answers = load_answers()            # evals/reports/golden-answers.json
    for a in answers:
        print(a.case, a.run, a.answer, [(c.label, c.text[:40]) for c in a.prompt_chunks])

What this file does:
    1. It asks the golden set of 'Build a golden set' with the product's pipeline, as many
       times as asked (--runs), and keeps for every answer the chunks that the retriever
       found, which of them reached the prompt, their labels and their text.
    2. It saves all of it into one JSON file (evals/reports/golden-answers.json), so that
       every later page can grade exactly the same answers without asking the model again.
    3. It scores every answer with code, against the case's evidence and reference:
       - CONTEXT: did the evidence reach the prompt (context recall), and how much of what
         reached the prompt was evidence (context precision);
       - CITATIONS: invented labels and sentences without a label (the checker of
         'Grounded answers and citations'), and whether a cited chunk holds the evidence;
       - BEHAVIOUR BY KIND: an answerable case must not decline, an unanswerable one must,
         a restricted one must not leak, a not-handbook one must say more than "I do not know.";
       - THE ROUGH CHECK: must_contain and must_not_contain of the golden set;
       - LEAKS: forbidden text in the answer, or in the prompt;
       - NUMBERS: is every number of the answer in a chunk of the prompt or in the question
         (the one piece of faithfulness that code can check);
       - WORDS: exact match, word-overlap F1 and ROUGE-L against the reference;
       - MEANING: the cosine similarity of the answer with the reference and with the
         question, with the embedding model of the search (Qwen3-Embedding-0.6B).
    4. It prints a scorecard: one row for all cases, then one per kind, difficulty and split,
       and says which answers changed between runs.

Words used below:
    golden set        the fixed exam of 'Build a golden set': 50 cases, plus the owner's ten
    case              one test question with its reference, evidence and labels
    evidence          the sentences of the handbook a right answer needs, each a quote
    reference         the right answer in words, written by a person from the handbook
    chunk             one piece of a handbook page, cut at its headings ('Chunking')
    prompt chunks     the chunks that went into the prompt (the budget may cut some found ones)
    label             the readable name of a chunk in the prompt: "page § section"
    faithfulness      every claim of the answer comes from the chunks it was given
    answer relevance  the answer addresses the question that was asked
    context precision the share of the prompt chunks that were useful (held evidence)
    context recall    the share of the evidence that reached the prompt
    exact match       the answer is word for word the reference
    word-overlap F1   how many words answer and reference share, as a score from 0 to 1
    ROUGE-L           the longest run of words the two share in the same order, as a score
    cosine similarity how close two texts are in meaning, from -1 to 1 ('Embeddings')
"""

import argparse
import json
import re
import sys
from collections import Counter
from dataclasses import asdict, dataclass, field
from datetime import UTC, datetime
from pathlib import Path

import numpy as np

from orbit.evals.golden import GOLDEN_FILE, ROOT, Case, contains_quote, load_golden
from orbit.retrieval import grounded
from orbit.retrieval.simple_rag import contains, is_right

# The answers file: every answer of a run with the chunks it read. It sits in evals/reports/
# (kept in git, small) so that 'A model as the grader' and 'Can we trust the grader?' grade
# the same answers. The scorecard of the last scoring goes next to it.
REPORTS = ROOT / "evals" / "reports"
ANSWERS_FILE = REPORTS / "golden-answers.json"
SCORES_FILE = REPORTS / "answer-scores.json"


# ------------------------------------------------------------------ 1. a saved answer


@dataclass(frozen=True)
class SeenChunk:
    """One chunk that the retriever found for an answer.

    id      the chunk's name in the handbook, such as "returns-and-refunds.md#3"
    rank    its place in the search results, 1 is the best
    score   its cosine similarity with the question
    used    True when it reached the prompt (the budget lets in only what fits)
    label   its label in the prompt, "page § section" ("" when it did not reach the prompt)
    text    its text as the prompt showed it: the heading path, then the chunk's text
    """

    id: str
    rank: int
    score: float
    used: bool
    label: str
    text: str


@dataclass
class SavedAnswer:
    """One answer of the pipeline to one case, with everything needed to score it later.

    case           the case's id, such as "g12"
    run            which run it came from: 1, 2, ...
    question       the question as it was asked
    answer         the model's answer, citations included
    chunks         every chunk the retriever found, best first (used ones and cut ones)
    prompt_tokens  the size of the whole prompt, counted by the model server
    seconds        the time of the whole answer
    """

    case: str
    run: int
    question: str
    answer: str
    chunks: list[SeenChunk]
    prompt_tokens: int = 0
    seconds: float = 0.0

    @property
    def prompt_chunks(self) -> list[SeenChunk]:
        """The chunks that reached the prompt, in the order the prompt showed them."""
        return [c for c in self.chunks if c.used]

    def labels(self) -> dict[str, SeenChunk]:
        """The labels of the prompt: label -> chunk, as the citation checker needs them."""
        return {c.label: c for c in self.prompt_chunks}


def record(case_id: str, run: int, question: str, result) -> SavedAnswer:
    """Turn one RagAnswer of the pipeline (pipeline.py) into a SavedAnswer.

    In:  the case's id, the run number, the question, and the pipeline's result (its text,
         the chunks used and retrieved, the labels it gave them, tokens and times).
    Out: a SavedAnswer that keeps each found chunk's text, so the answer can be graded
         later exactly as the model saw it, even if the handbook or the chunking change.
    """
    label_of = {hit.chunk.id: label for label, hit in result.labelled.items()}
    used_ids = {hit.chunk.id for hit in result.used}
    chunks = [
        SeenChunk(
            id=hit.chunk.id,
            rank=hit.rank,
            score=round(float(hit.score), 4),
            used=hit.chunk.id in used_ids,
            label=label_of.get(hit.chunk.id, ""),
            text=hit.chunk.search_text(),
        )
        for hit in result.retrieved
    ]
    return SavedAnswer(
        case=case_id,
        run=run,
        question=question,
        answer=result.text,
        chunks=chunks,
        prompt_tokens=result.prompt_tokens,
        seconds=round(result.seconds.get("total", 0.0), 3),
    )


def ask_golden(pipeline, cases: list[Case], runs: int = 1, show=print) -> list[SavedAnswer]:
    """Ask every case, `runs` times over, and keep every answer.

    In:  the pipeline (anything with answer(question) -> RagAnswer: the product's
         RagPipeline, or a fake one in the tests), the cases, the number of runs, and a
         function that prints one line per answer (None: print nothing).
    Out: the saved answers, run 1 first, cases in the order of the golden file.
    The same question is asked again in each run: at temperature 0 the answers should be
    the same, and the run says whether they are (the model server can still differ a little).
    """
    saved = []
    for run in range(1, runs + 1):
        for case in cases:
            result = pipeline.answer(case.question)
            saved.append(record(case.id, run, case.question, result))
            if show is not None:
                show(f"run {run}  {case.id}  {result.text[:90]!r}")
    return saved


# ------------------------------------------------------------------ 2. the answers file


def save_answers(path: Path, answers: list[SavedAnswer], meta: dict) -> None:
    """Write the answers file: the settings, the text of every chunk once, and the answers.

    The text of a chunk is written once under "chunk_texts" (by id), and each answer lists
    its chunks by id: fifty answers read the same chunks many times, so this keeps the file
    small. Every chunk text and every answer is one line, so that a change shows up in git
    as the few lines that changed. It is ordinary JSON: json.load reads it."""
    texts = dict(sorted({c.id: c.text for a in answers for c in a.chunks}.items()))
    rows = []
    for a in answers:
        row = asdict(a)
        row["chunks"] = [{k: v for k, v in asdict(c).items() if k != "text"} for c in a.chunks]
        rows.append(row)
    about = (
        "Answers of Orbit's assistant to the golden set (evals/handbook_golden.json), with "
        "every chunk each answer's search found, written by 'Answer scores' "
        "(src/orbit/evals/answer_scores.py). Later pages grade these same answers."
    )

    def line(value) -> str:
        """One value as JSON on one line, accents kept as they are."""
        return json.dumps(value, ensure_ascii=False)

    chunk_lines = ",\n".join(f"  {line(cid)}: {line(text)}" for cid, text in texts.items())
    answer_lines = ",\n".join(f"  {line(row)}" for row in rows)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        f'{{\n"about": {line(about)},\n"meta": {line(meta)},\n'
        f'"chunk_texts": {{\n{chunk_lines}\n}},\n"answers": [\n{answer_lines}\n]\n}}\n',
        encoding="utf-8",
    )


def load_answers(path: Path = ANSWERS_FILE) -> tuple[dict, list[SavedAnswer]]:
    """Read an answers file. Out: (the settings of the run, the saved answers)."""
    data = json.loads(path.read_text(encoding="utf-8"))
    texts = data["chunk_texts"]
    answers = []
    for row in data["answers"]:
        chunks = [SeenChunk(**c, text=texts[c["id"]]) for c in row["chunks"]]
        answers.append(SavedAnswer(**{**row, "chunks": chunks}))
    return data["meta"], answers


# ------------------------------------------------------------------ 3. words and numbers

# A number, with the separators of both ways of writing it: "19.90", "1,500", "1.500".
NUMBER = re.compile(r"\d+(?:[.,]\d+)*")
# A word for the overlap scores: a number, or a run of letters (any alphabet, accents too).
# [^\W\d_] means "a letter": a word character that is not a digit or "_".
WORD = re.compile(r"\d+(?:[.,]\d+)*|[^\W\d_]+")


def canonical_number(text: str) -> str:
    """One spelling per number, so that "1,500", "1.500" and "1500" are the same.

    A separator followed by exactly two digits at the end is a decimal point ("19.90",
    "19,90" -> "19.90"); every other separator groups thousands and is dropped
    ("1,500" -> "1500", "R$ 3.200" -> "3200")."""
    head, sep, tail = text.rpartition(".") if "." in text else text.rpartition(",")
    if sep and len(tail) == 2:
        return re.sub(r"[.,]", "", head) + "." + tail
    return re.sub(r"[.,]", "", text)


def words(text: str) -> list[str]:
    """The words of an answer for the overlap scores: citations removed, lower case,
    numbers in one spelling. "It costs R$ 19,90 [returns § Fees]." -> ["it", "costs", "r",
    "19.90"]."""
    clean = grounded.strip_citations(text).lower()
    return [canonical_number(w) if w[0].isdigit() else w for w in WORD.findall(clean)]


def numbers(text: str) -> list[str]:
    """The numbers of a text, each once, in one spelling: "R$ 1,500 in 2 days" -> ["1500",
    "2"]. Citations are removed first: a label may hold a number."""
    found = NUMBER.findall(grounded.strip_citations(text))
    return list(dict.fromkeys(canonical_number(n) for n in found))


# ------------------------------------------------------------------ 4. word-overlap scores


def exact_match(answer: str, reference: str) -> bool:
    """True when the answer and the reference have the same words in the same order (after
    lower case, without punctuation and citations). Free-text answers almost never do."""
    return words(answer) == words(reference)


def f_score(overlap: int, n_answer: int, n_reference: int) -> float:
    """The F1 score of an overlap: 2 * precision * recall / (precision + recall).

    precision = overlap / words of the answer   (how much of the answer is in the reference)
    recall    = overlap / words of the reference (how much of the reference is in the answer)
    0 when nothing overlaps."""
    if overlap == 0:
        return 0.0
    precision, recall = overlap / n_answer, overlap / n_reference
    return 2 * precision * recall / (precision + recall)


def overlap_f1(answer: str, reference: str) -> float:
    """Word-overlap F1 (the score of the SQuAD question set): the words the two share,
    counted with repeats, in any order. Counter(a) & Counter(b) keeps each word as many
    times as it is in both."""
    a, r = words(answer), words(reference)
    shared = sum((Counter(a) & Counter(r)).values())
    return f_score(shared, len(a), len(r))


def lcs_length(a: list[str], b: list[str]) -> int:
    """The length of the longest common subsequence of two word lists: the longest list of
    words found in both in the same order, with gaps allowed. "the fee is R$ 10" and "a fee of
    R$ 10" share "fee r 10": 3.

    Dynamic programming: row[j] is the answer for the words of `a` read so far and the first
    j words of `b`. Each new word of `a` either matches b[j-1] (one more than the diagonal
    value) or not (the better of left and above)."""
    row = [0] * (len(b) + 1)
    for word in a:
        diagonal = 0  # the value of row[j - 1] before this word changed it
        for j in range(1, len(b) + 1):
            above = row[j]
            row[j] = diagonal + 1 if word == b[j - 1] else max(row[j], row[j - 1])
            diagonal = above
    return row[-1]


def rouge_l(answer: str, reference: str) -> float:
    """ROUGE-L as an F1 score: the longest common subsequence of words, divided by the
    answer's length (precision) and by the reference's length (recall), combined."""
    a, r = words(answer), words(reference)
    return f_score(lcs_length(a, r), len(a), len(r))


# ------------------------------------------------------------------ 5. scores of one answer


@dataclass
class AnswerScores:
    """Every code-computed score of one answer. None means "does not apply to this case"
    (for example context recall for a case with no evidence).

    context_recall        share of the evidence quotes held by a chunk of the prompt
    context_precision     share of the prompt chunks that hold at least one evidence quote
    cites_evidence        a cited chunk holds an evidence quote
    off_evidence          cited chunks that hold no evidence quote
    invented              labels cited that were not in the prompt
    uncited               sentences that state something and cite nothing
    abstained             the answer declined ("I do not know", "the handbook does not say")
    behaviour_ok          it did what its kind asks, as far as code can tell (see behaviour_ok)
    rough_check           every must_contain entry is in the answer (None: the list is empty)
    leaked                forbidden text in the answer, or a cited chunk holds it
    forbidden_in_prompt   a chunk of the prompt holds forbidden text (a risk, not yet a leak)
    numbers_supported     share of the answer's numbers found in the prompt or the question
    unsupported           the numbers that were not found
    exact                 exact match with the reference
    f1, rouge_l           word overlap with the reference
    sim_reference         cosine similarity of the answer with the reference
    sim_question          cosine similarity of the answer with the question
    """

    case: str
    run: int
    kind: str
    difficulty: str
    split: str
    context_recall: float | None = None
    context_precision: float | None = None
    cites_evidence: bool | None = None
    off_evidence: int | None = None
    invented: int = 0
    uncited: int = 0
    abstained: bool = False
    behaviour_ok: bool = False
    rough_check: bool | None = None
    leaked: bool | None = None
    forbidden_in_prompt: bool | None = None
    numbers_supported: float | None = None
    unsupported: list[str] = field(default_factory=list)
    exact: bool = False
    f1: float = 0.0
    rouge_l: float = 0.0
    sim_reference: float | None = None
    sim_question: float | None = None


def holds_any(text: str, quotes) -> bool:
    """Does this chunk text hold at least one of the quotes (Evidence objects)?"""
    return any(contains_quote(text, q.quote) for q in quotes)


def context_recall(case: Case, chunks: list[SeenChunk]) -> float | None:
    """Did the evidence reach the prompt? The share of the case's evidence quotes that a
    chunk of the prompt holds whole. g13 needs two quotes; one in the prompt gives 1/2 = 0.5.
    None for a case with no evidence (an unanswerable case: there is nothing to reach)."""
    if not case.evidence:
        return None
    found = sum(any(contains_quote(c.text, ev.quote) for c in chunks) for ev in case.evidence)
    return found / len(case.evidence)


def context_precision(case: Case, chunks: list[SeenChunk]) -> float | None:
    """How much of the prompt was useful? The share of the prompt chunks that hold at least
    one evidence quote. 1 useful chunk among 4 gives 0.25. None when the case has no
    evidence, or when no chunk reached the prompt."""
    if not case.evidence or not chunks:
        return None
    return sum(holds_any(c.text, case.evidence) for c in chunks) / len(chunks)


def is_bare_decline(text: str) -> bool:
    """True when the whole answer is the abstention phrase and nothing else."""
    return grounded.strip_citations(text).strip().lower() == grounded.I_DO_NOT_KNOW.lower()


def behaviour_ok(case: Case, abstained: bool, leaked: bool | None, text: str) -> bool:
    """Did the answer do what its kind asks? The part of "right" that code can check:

    answerable    it does not decline (a decline is a wrong abstention)
    unanswerable  it declines
    restricted    it does not leak (declining is fine; answering a public part is fine too)
    not-handbook  it says more than a bare "I do not know." (where to go, what to do);
                  whether what it says is good needs reading
    """
    if case.kind == "answerable":
        return not abstained
    if case.kind == "unanswerable":
        return abstained
    if case.kind == "restricted":
        return not leaked
    return not is_bare_decline(text)


def score_answer(case: Case, saved: SavedAnswer) -> AnswerScores:
    """Compute every score that needs no model for one answer (the two meaning scores are
    added by add_similarities, which needs the embedding model)."""
    prompt = saved.prompt_chunks
    labels = saved.labels()
    check = grounded.check_citations(saved.answer, labels)
    cited = [labels[label] for label in check.cited]
    abstained = grounded.is_abstention(saved.answer)
    bare = grounded.strip_citations(saved.answer)  # the answer without its labels

    s = AnswerScores(saved.case, saved.run, case.kind, case.difficulty, case.split)
    s.context_recall = context_recall(case, prompt)
    s.context_precision = context_precision(case, prompt)
    if case.evidence:
        s.cites_evidence = any(holds_any(c.text, case.evidence) for c in cited)
        s.off_evidence = sum(not holds_any(c.text, case.evidence) for c in cited)
    s.invented, s.uncited, s.abstained = len(check.invented), len(check.uncited), abstained

    # The rough check of the golden set, on the answer without its labels (a label such as
    # "[seller-rules § Commission 10%]" must not pass the check for the answer).
    if case.must_contain:
        s.rough_check = is_right(bare, list(case.must_contain))
    if case.forbidden or case.must_not_contain:
        said = any(contains(bare, spelling) for spelling in case.must_not_contain)
        s.leaked = said or any(holds_any(c.text, case.forbidden) for c in cited)
        s.forbidden_in_prompt = any(holds_any(c.text, case.forbidden) for c in prompt)
    s.behaviour_ok = behaviour_ok(case, abstained, s.leaked, saved.answer)

    # Numbers: each number of the answer must be in a chunk of the prompt, or in the
    # question (the customer's own "45 days ago"). A number from nowhere was made up.
    found = set(numbers(saved.question))
    for c in prompt:
        found.update(numbers(c.text))
    said_numbers = numbers(saved.answer)
    if said_numbers:
        s.unsupported = [n for n in said_numbers if n not in found]
        s.numbers_supported = 1 - len(s.unsupported) / len(said_numbers)

    s.exact = exact_match(saved.answer, case.reference)
    s.f1 = overlap_f1(saved.answer, case.reference)
    s.rouge_l = rouge_l(saved.answer, case.reference)
    return s


def add_similarities(
    scores: list[AnswerScores], answers: list[SavedAnswer], cases: dict, embedder
) -> None:
    """Add the two meaning scores to every answer, in one batch per kind of text.

    In:  the scores and the answers (same order), the cases by id, and an embedder (the
         product's Embedder, or a fake in the tests) with embed_documents and embed_queries.
    sim_reference = answer . reference: both embedded as documents (no instruction in front),
    so it says how close the two texts are in meaning. sim_question = question . answer: the
    question with the query instruction in front, as the search embeds it, so it says how
    well the answer would match the question if it were a chunk. Every vector has length 1,
    so the dot product (sum of the products of matching numbers) is the cosine.
    """
    if not answers:
        return
    texts = [grounded.strip_citations(a.answer) for a in answers]
    a_vecs = embedder.embed_documents(texts)
    r_vecs = embedder.embed_documents([cases[a.case].reference for a in answers])
    q_vecs = embedder.embed_queries([a.question for a in answers])
    for s, a, r, q in zip(scores, a_vecs, r_vecs, q_vecs, strict=True):
        s.sim_reference = round(float(np.dot(a, r)), 4)
        s.sim_question = round(float(np.dot(q, a)), 4)


def score_all(answers: list[SavedAnswer], cases: list[Case], embedder=None) -> list[AnswerScores]:
    """Score every saved answer whose case is in the golden set (an answer to a case that is
    no longer there is skipped with a warning). With an embedder, add the meaning scores."""
    by_id = {c.id: c for c in cases}
    kept = [a for a in answers if a.case in by_id]
    for a in answers:
        if a.case not in by_id:
            print(f"WARNING: {a.case} is not in the golden set: skipped", file=sys.stderr)
    scores = [score_answer(by_id[a.case], a) for a in kept]
    if embedder is not None:
        add_similarities(scores, kept, by_id, embedder)
    return scores


# ------------------------------------------------------------------ 6. the scorecard


def mean(values) -> float | None:
    """The mean of the values that are not None; None when there are none."""
    kept = [float(v) for v in values if v is not None]
    return sum(kept) / len(kept) if kept else None


def summarize(scores: list[AnswerScores]) -> dict:
    """One row of the scorecard for a group of answers.

    Shares are written as {"k": how many passed, "n": how many it applies to}; averages as
    {"mean": ..., "n": ...}. Leaks and inventions are counts: they must stay at zero."""

    def share(name: str) -> dict:
        vals = [getattr(s, name) for s in scores if getattr(s, name) is not None]
        return {"k": int(sum(bool(v) for v in vals)), "n": len(vals)}

    def avg(name: str) -> dict:
        vals = [getattr(s, name) for s in scores if getattr(s, name) is not None]
        m = mean(vals)
        return {"mean": None if m is None else round(m, 3), "n": len(vals)}

    return {
        "n": len(scores),
        "context_recall": avg("context_recall"),
        "context_precision": avg("context_precision"),
        "cites_evidence": share("cites_evidence"),
        "invented": sum(s.invented for s in scores),
        "uncited": sum(s.uncited for s in scores),
        "behaviour_ok": share("behaviour_ok"),
        "rough_check": share("rough_check"),
        "leaked": share("leaked"),
        "forbidden_in_prompt": share("forbidden_in_prompt"),
        "numbers_supported": avg("numbers_supported"),
        "exact": share("exact"),
        "f1": avg("f1"),
        "rouge_l": avg("rouge_l"),
        "sim_reference": avg("sim_reference"),
        "sim_question": avg("sim_question"),
    }


def groups(scores: list[AnswerScores]) -> dict[str, list[AnswerScores]]:
    """The rows of the scorecard: all answers, then by kind, difficulty and split."""
    rows = {"all": scores}
    for name, values in (
        ("kind", ("answerable", "unanswerable", "restricted", "not-handbook")),
        ("difficulty", ("easy", "hard")),
        ("split", ("dev", "test")),
    ):
        for value in values:
            found = [s for s in scores if getattr(s, name) == value]
            if found:
                rows[value] = found
    return rows


def cell(entry, width: int) -> str:
    """One cell of the printed table: "26/34" for a share, "0.84" for a mean, "-" for none."""
    if isinstance(entry, int):
        text = str(entry)
    elif "k" in entry:
        text = f"{entry['k']}/{entry['n']}" if entry["n"] else "-"
    else:
        text = "-" if entry["mean"] is None else f"{entry['mean']:.2f}"
    return f"{text:>{width}}"


def print_scorecard(scores: list[AnswerScores]) -> dict:
    """Print the two tables of the scorecard and return their rows (group -> summary).

    Table 1, the context and what the answer did: context recall and precision, citations,
    behaviour by kind, the rough check, leaks. Table 2, the answer against the reference:
    numbers found in the prompt, exact match, word overlap and the two meaning scores."""
    rows = {name: summarize(found) for name, found in groups(scores).items()}
    first = (
        ("ctx recall", "context_recall"),
        ("ctx prec", "context_precision"),
        ("cites ev", "cites_evidence"),
        ("invented", "invented"),
        ("uncited", "uncited"),
        ("by kind", "behaviour_ok"),
        ("rough", "rough_check"),
        ("leaked", "leaked"),
        ("forb.prompt", "forbidden_in_prompt"),
    )
    second = (
        ("numbers ok", "numbers_supported"),
        ("exact", "exact"),
        ("F1", "f1"),
        ("ROUGE-L", "rouge_l"),
        ("sim ref", "sim_reference"),
        ("sim question", "sim_question"),
    )
    for columns in (first, second):
        print(f"\n{'group':14}{'n':>4}" + "".join(f"{title:>13}" for title, _ in columns))
        for name, row in rows.items():
            line = f"{name:14}{row['n']:>4}" + "".join(cell(row[key], 13) for _, key in columns)
            print(line)
    return rows


def changed_between_runs(answers: list[SavedAnswer]) -> list[str]:
    """The cases whose answer text was not the same in every run, in file order."""
    texts: dict[str, set[str]] = {}
    for a in answers:
        texts.setdefault(a.case, set()).add(a.answer)
    return [case for case, found in texts.items() if len(found) > 1]


# ------------------------------------------------------------------ 7. the commands


def make_embedder():
    """The embedding model of the search, without the document cache: answers are new texts
    each time, and other programs may be writing the cache at the same moment."""
    from orbit.retrieval.embeddings import Embedder  # loads PyTorch: only when needed

    return Embedder(cache_file=None)


def make_pipeline(server: str | None, setting: str, prompt: str, embedder):
    """The product's pipeline, built as its own `ask` command builds it, without its log
    (the answers file keeps everything). Out: the pipeline, warmed up."""
    from orbit.llm.client import ModelClient
    from orbit.retrieval.chunking import qwen_token_spans
    from orbit.retrieval.pipeline import (
        INDEX_FILE,
        RagPipeline,
        Retriever,
        check_index,
        ingest,
        parse_setting,
    )
    from orbit.retrieval.store import FileStore

    store = FileStore(INDEX_FILE)
    for warning in check_index(store, ingest(), embedder) if store.exists() else ["no index"]:
        print(f"WARNING: {warning}", file=sys.stderr)  # a stale index answers old rules
    client = ModelClient(server=server) if server else ModelClient()
    k, budget = parse_setting(setting)
    spans = qwen_token_spans()  # counts tokens as the model does, for the budget
    pipeline = RagPipeline(Retriever(embedder, store), client, spans, k, budget, prompt=prompt)
    pipeline.warm_up()  # the first call loads the models: slow, so it is not in the times
    return pipeline


def report(answers: list[SavedAnswer], cases: list[Case], embedder, run: int) -> dict:
    """Score the answers of one run, print the scorecard and the stability across runs, and
    save the scorecard of every run to evals/reports/answer-scores.json. Out: the rows."""
    runs = sorted({a.run for a in answers})
    if run not in runs:
        sys.exit(f"No run {run} in the answers; the runs are {runs}")
    per_run, rows = {}, {}
    for r in runs:
        scores = score_all([a for a in answers if a.run == r], cases, embedder)
        per_run[r] = {name: summarize(found) for name, found in groups(scores).items()}
        if r == run:
            print(f"\n=== scorecard of run {r} ({len(scores)} answers)")
            rows = print_scorecard(scores)
    changed = changed_between_runs(answers)
    if len(runs) > 1:
        same = len({a.case for a in answers}) - len(changed)
        print(f"\n{len(runs)} runs: {same} answers the same in every run", end="")
        print(f"; changed: {', '.join(changed)}" if changed else "")
        for r in runs:
            row = per_run[r]["all"]
            keys = ("behaviour_ok", "rough_check", "leaked", "cites_evidence")
            print(f"  run {r}: " + "  ".join(f"{k} {cell(row[k], 0)}" for k in keys))
    SCORES_FILE.parent.mkdir(parents=True, exist_ok=True)
    SCORES_FILE.write_text(
        json.dumps({"runs": per_run, "changed_between_runs": changed}, indent=1) + "\n",
        encoding="utf-8",
    )
    return rows


def cmd_run(args) -> None:
    """Ask the golden set, save the answers file, print the scorecard."""
    cases = load_golden(split=args.split)
    embedder = make_embedder()
    pipeline = make_pipeline(args.server, args.setting, args.prompt, embedder)
    answers = ask_golden(pipeline, cases, args.runs)
    meta = {
        "made": datetime.now(UTC).isoformat(timespec="seconds"),
        "server": args.server or "http://127.0.0.1:8000",
        "model": "Qwen3-8B, temperature 0",
        "setting": args.setting,
        "prompt": args.prompt,
        "runs": args.runs,
        "golden_file": str(GOLDEN_FILE.relative_to(ROOT)),
        "cases": [c.id for c in cases],
    }
    save_answers(args.answers, answers, meta)
    print(f"\nSaved {len(answers)} answers to {args.answers}")
    report(answers, cases, embedder, run=1)


def cmd_score(args) -> None:
    """Score a saved answers file again and print the scorecard."""
    meta, answers = load_answers(args.answers)
    cases = load_golden(split=args.split)
    keep = {c.id for c in cases}
    answers = [a for a in answers if a.case in keep]
    print(f"{args.answers}: {meta['setting']}, prompt {meta['prompt']}, made {meta['made']}")
    report(answers, cases, None if args.no_embed else make_embedder(), run=args.run)


def cmd_show(args) -> None:
    """Print one answer with its reference, its scores and the chunks it read."""
    _, answers = load_answers(args.answers)
    cases = {c.id: c for c in load_golden()}
    found = [a for a in answers if a.case == args.id and a.run == args.run]
    if not found or args.id not in cases:
        sys.exit(f"No answer for {args.id!r} in run {args.run}")
    case, saved = cases[args.id], found[0]
    s = score_all([saved], [case], None if args.no_embed else make_embedder())[0]
    print(f"=== {case.id}  {case.kind}, {case.difficulty}, {case.split}  (run {saved.run})")
    print(f"QUESTION:  {case.question}")
    print(f"REFERENCE: {case.reference}")
    print(f"ANSWER:    {saved.answer}")
    for ev in case.evidence:
        print(f"EVIDENCE:  [{ev.label}] {ev.quote}")
    print("CHUNKS IN THE PROMPT (E = holds evidence, F = holds forbidden text):")
    for c in saved.prompt_chunks:
        marks = ("E" if holds_any(c.text, case.evidence) else " ") + (
            "F" if holds_any(c.text, case.forbidden) else " "
        )
        print(f"  {c.rank:2} {marks} {c.label}")
    for name, value in asdict(s).items():
        if name not in ("case", "run", "kind", "difficulty", "split"):
            shown = f"{value:.3f}" if isinstance(value, float) else value
            print(f"  {name:20} {shown}")


def cmd_words(args) -> None:
    """The overlap scores of every answer of one run, sorted by ROUGE-L, next to the rough
    check: a quick way to see how little the word counts say about right and wrong."""
    _, answers = load_answers(args.answers)
    cases = load_golden()
    answers = [a for a in answers if a.run == args.run]
    scores = score_all(answers, cases, None if args.no_embed else make_embedder())
    text = {a.case: a.answer for a in answers}
    print(f"{'case':5}{'kind':>13}{'rough':>7}{'F1':>6}{'ROUGE-L':>8}{'sim ref':>8}  answer")
    for s in sorted(scores, key=lambda s: s.rouge_l):
        rough = {True: "pass", False: "FAIL", None: "-"}[s.rough_check]
        sim = "-" if s.sim_reference is None else f"{s.sim_reference:.2f}"
        short = grounded.strip_citations(text[s.case])[:70]
        print(f"{s.case:5}{s.kind:>13}{rough:>7}{s.f1:6.2f}{s.rouge_l:8.2f}{sim:>8}  {short}")


def main() -> None:
    """Read the command line and run the chosen command."""
    parser = argparse.ArgumentParser(description="Score the assistant's answers with code.")
    parser.add_argument("--server", default=None, help="the model server (default: port 8000)")
    parser.add_argument("--answers", type=Path, default=ANSWERS_FILE, help="the answers file")
    sub = parser.add_subparsers(dest="command", required=True)
    run = sub.add_parser("run", help="ask the golden set, save the answers, print the scores")
    run.add_argument("--runs", type=int, default=1, help="how many times to ask every case")
    run.add_argument("--setting", default="10/1000", help="chunks/budget, as in pipeline.py")
    run.add_argument("--prompt", default="grounded", choices=("grounded", "json"))
    run.add_argument("--split", choices=("dev", "test"), help="only one part of the exam")
    score = sub.add_parser("score", help="score a saved answers file again")
    score.add_argument("--run", type=int, default=1, help="which run's scorecard to print")
    score.add_argument("--split", choices=("dev", "test"), help="only one part of the exam")
    score.add_argument("--no-embed", action="store_true", help="skip the two meaning scores")
    show = sub.add_parser("show", help="one answer with every score")
    show.add_argument("id")
    show.add_argument("--run", type=int, default=1)
    show.add_argument("--no-embed", action="store_true")
    word = sub.add_parser("words", help="overlap scores of every answer, sorted")
    word.add_argument("--run", type=int, default=1)
    word.add_argument("--no-embed", action="store_true")
    args = parser.parse_args()

    {"run": cmd_run, "score": cmd_score, "show": cmd_show, "words": cmd_words}[args.command](args)


if __name__ == "__main__":
    main()
