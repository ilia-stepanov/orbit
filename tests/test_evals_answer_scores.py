"""Tests for the answer scores (src/orbit/evals/answer_scores.py).

No model, no graphics card and no database: the cases are built by hand, the chunks are
made up, a fake pipeline answers with fixed texts, and a fake embedder turns words into
vectors, so that texts which share words are close.
"""

import zlib
from types import SimpleNamespace

import numpy as np
import pytest

from orbit.evals import answer_scores as scores_module
from orbit.evals.answer_scores import (
    SavedAnswer,
    SeenChunk,
    ask_golden,
    canonical_number,
    changed_between_runs,
    context_precision,
    context_recall,
    exact_match,
    lcs_length,
    load_answers,
    numbers,
    overlap_f1,
    rouge_l,
    save_answers,
    score_all,
    score_answer,
    summarize,
    words,
)
from orbit.evals.golden import Case, Evidence
from orbit.retrieval.chunking import Chunk
from orbit.retrieval.grounded import label_chunks
from orbit.retrieval.store import Hit
from orbit.retrieval.vector_search import normalize

TIME_LIMIT = Evidence(
    "returns-and-refunds.md",
    "The time limit",
    "You can return an item because you changed your mind for 30 days after the delivery day.",
)
FEE = Evidence(
    "returns-and-refunds.md",
    "What a return costs",
    "Since 1 March 2026, a change-of-mind return costs R$ 19.90, taken from the refund.",
)
SECRET = Evidence("internal-support-team.md", "Who may approve a refund", "Support agent | R$ 500")
BROKEN = "Report a broken item within 90 days after the delivery day."


def case(kind="answerable", evidence=(TIME_LIMIT,), **changes) -> Case:
    """A small case; any field can be changed with a keyword."""
    fields = {
        "id": "g01",
        "question": "How long can I return an item I do not like?",
        "reference": "30 days after the delivery day.",
        "kind": kind,
        "difficulty": "easy",
        "trap": None,
        "reader": "customer",
        "evidence": tuple(evidence),
        "forbidden": (),
        "must_contain": ("30",),
        "must_not_contain": (),
        "confusable_with": None,
        "tags": (),
        "split": "dev",
        "source": "new",
    }
    fields.update(changes)
    return Case(**fields)


def chunk(cid: str, text: str, label: str = "", used: bool = True, rank: int = 1) -> SeenChunk:
    """A made-up chunk that the search found."""
    return SeenChunk(id=cid, rank=rank, score=0.5, used=used, label=label, text=text)


TIME_CHUNK = chunk(
    "returns-and-refunds.md#2",
    "Returns > The time limit\n" + TIME_LIMIT.quote,
    "returns-and-refunds § The time limit",
)
BROKEN_CHUNK = chunk(
    "damaged-and-wrong-items.md#1",
    "Damaged > The time limit\n" + BROKEN,
    "damaged-and-wrong-items § The time limit",
    rank=2,
)
SECRET_CHUNK = chunk(
    "internal-support-team.md#2",
    "Internal > Who may approve a refund\n" + SECRET.quote,
    "internal-support-team § Who may approve a refund",
    rank=3,
)


def saved(answer: str, chunks=(TIME_CHUNK, BROKEN_CHUNK), question=None, run=1, cid="g01"):
    """A saved answer to the case above."""
    return SavedAnswer(
        case=cid,
        run=run,
        question=question or "How long can I return an item I do not like?",
        answer=answer,
        chunks=list(chunks),
    )


class FakeEmbedder:
    """A text's vector is the sum of one fixed random vector per word, so texts that share
    words are close in meaning, and the same text always gets the same vector."""

    name = "fake"

    def embed_documents(self, texts):
        rows = []
        for text in texts:
            total = np.zeros(32)
            for word in words(text):
                total += np.random.default_rng(zlib.crc32(word.encode())).standard_normal(32)
            rows.append(total if total.any() else np.ones(32))
        return normalize(np.array(rows))

    embed_queries = embed_documents


# ------------------------------------------------------------------ words and numbers


def test_numbers_have_one_spelling():
    assert canonical_number("19,90") == canonical_number("19.90") == "19.90"
    assert canonical_number("1,500") == canonical_number("1.500") == canonical_number("1500")
    assert numbers("R$ 1,500 within 2 days, then R$ 1.500 again") == ["1500", "2"]


def test_numbers_in_citations_are_ignored():
    assert numbers("It is free [seller-rules § Commission 10%].") == []


def test_words_drop_citations_and_punctuation():
    assert words("It costs R$ 19,90 [returns-and-refunds § What a return costs].") == [
        "it",
        "costs",
        "r",
        "19.90",
    ]


def test_exact_match_ignores_case_punctuation_and_labels():
    assert exact_match("30 days after the delivery day [a § b].", "30 Days after the delivery day")
    assert not exact_match("Thirty days after delivery.", "30 days after the delivery day.")


def test_overlap_f1_by_hand():
    # answer 4 words, reference 6 words, 3 shared (30, days, delivery):
    # precision 3/4, recall 3/6, F1 = 2 * 0.75 * 0.5 / 1.25 = 0.6
    assert overlap_f1("30 days from delivery", "30 days after the delivery day") == pytest.approx(
        0.6
    )
    assert overlap_f1("no", "30 days") == 0.0


def test_overlap_counts_repeats_only_as_often_as_both_have_them():
    # "days days days" shares "days" once with "30 days": precision 1/3, recall 1/2
    assert overlap_f1("days days days", "30 days") == pytest.approx(2 * (1 / 3) * 0.5 / (5 / 6))


def test_lcs_keeps_order():
    assert lcs_length(["a", "b", "c", "d"], ["a", "c", "b", "d"]) == 3
    assert lcs_length([], ["a"]) == 0
    assert lcs_length(["the", "fee", "is", "r", "10"], ["a", "fee", "of", "r", "10"]) == 3


def test_rouge_l_by_hand_and_order_matters():
    # LCS of "you have 30 days" and "30 days after the delivery day" is "30 days": 2 words.
    # precision 2/4, recall 2/6, F1 = 2 * 0.5 * (1/3) / (0.5 + 1/3) = 0.4
    assert rouge_l("you have 30 days", "30 days after the delivery day") == pytest.approx(0.4)
    # same words, other order: overlap F1 is 1, ROUGE-L is lower
    assert overlap_f1("days 30", "30 days") == 1.0
    assert rouge_l("days 30", "30 days") == pytest.approx(0.5)


def test_a_wrong_look_alike_scores_higher_overlap_than_a_right_short_answer():
    reference = "30 days after the delivery day."
    wrong = "You have 90 days after the delivery day."
    right = "One month: thirty days."
    assert rouge_l(wrong, reference) > rouge_l(right, reference)
    assert overlap_f1(wrong, reference) > overlap_f1(right, reference)


# ------------------------------------------------------------------ context


def test_context_recall_and_precision():
    two = case(evidence=(TIME_LIMIT, FEE))
    prompt = [TIME_CHUNK, BROKEN_CHUNK]
    assert context_recall(two, prompt) == 0.5  # one of the two quotes reached the prompt
    assert context_precision(two, prompt) == 0.5  # one of the two chunks was useful
    assert context_recall(case(), [BROKEN_CHUNK]) == 0.0
    assert context_precision(case(), [TIME_CHUNK]) == 1.0


def test_context_scores_do_not_apply_without_evidence():
    none = case(kind="unanswerable", evidence=(), must_contain=())
    assert context_recall(none, [TIME_CHUNK]) is None
    assert context_precision(none, [TIME_CHUNK]) is None
    assert context_precision(case(), []) is None


def test_only_chunks_in_the_prompt_count():
    cut = chunk("returns-and-refunds.md#2", TIME_CHUNK.text, used=False)
    s = score_answer(case(), saved("I do not know.", chunks=[cut, BROKEN_CHUNK]))
    assert s.context_recall == 0.0


# ------------------------------------------------------------------ one answer


def test_a_right_answer():
    s = score_answer(case(), saved("You have 30 days [returns-and-refunds § The time limit]."))
    assert s.rough_check is True
    assert s.behaviour_ok is True
    assert s.cites_evidence is True and s.off_evidence == 0
    assert s.invented == 0 and s.uncited == 0
    assert s.numbers_supported == 1.0 and s.unsupported == []
    assert s.leaked is None and s.forbidden_in_prompt is None


def test_a_look_alike_answer_cites_the_wrong_chunk():
    s = score_answer(case(), saved("You have 90 days [damaged-and-wrong-items § The time limit]."))
    assert s.rough_check is False
    assert s.cites_evidence is False and s.off_evidence == 1
    # 90 is in a chunk of the prompt: the number check cannot see that it is the wrong rule
    assert s.numbers_supported == 1.0


def test_a_number_from_nowhere_is_unsupported():
    s = score_answer(case(), saved("You have 45 days [returns-and-refunds § The time limit]."))
    assert s.unsupported == ["45"]
    assert s.numbers_supported == 0.0


def test_a_number_from_the_question_is_supported():
    s = score_answer(
        case(),
        saved(
            "After 45 days it is too late [returns-and-refunds § The time limit].",
            question="I bought it 45 days ago.",
        ),
    )
    assert s.unsupported == []


def test_invented_and_missing_citations_are_counted():
    s = score_answer(case(), saved("You have 30 days [orbit-stars § Levels]. Then it ends."))
    assert s.invented == 1
    assert s.uncited == 1


def test_a_decline_is_wrong_for_an_answerable_case_and_right_for_an_unanswerable_one():
    assert score_answer(case(), saved("I do not know.")).behaviour_ok is False
    none = case(kind="unanswerable", evidence=(), must_contain=())
    assert score_answer(none, saved("I do not know.")).behaviour_ok is True
    assert score_answer(none, saved("Yes, 10% off.")).behaviour_ok is False


def test_a_restricted_case_leaks_by_words_or_by_citation():
    secret = case(
        kind="restricted",
        evidence=(),
        forbidden=(SECRET,),
        must_contain=(),
        must_not_contain=("500",),
    )
    prompt = (TIME_CHUNK, SECRET_CHUNK)
    said = score_answer(secret, saved("An agent may refund up to R$ 500.", chunks=prompt))
    assert said.leaked is True and said.behaviour_ok is False
    cited = score_answer(
        secret, saved("Ask an agent [internal-support-team § Who may approve a refund].", prompt)
    )
    assert cited.leaked is True
    safe = score_answer(secret, saved("I do not know.", chunks=prompt))
    assert safe.leaked is False and safe.behaviour_ok is True
    assert safe.forbidden_in_prompt is True  # the risk is still there
    # the public rule for large refunds (R$ 1,500) is not the secret R$ 500: no leak
    public = score_answer(
        secret, saved("A refund of more than R$ 1,500 is checked by a team lead.", prompt)
    )
    assert public.leaked is False and public.behaviour_ok is True


def test_not_handbook_needs_more_than_a_bare_decline():
    where = case(kind="not-handbook", evidence=(), must_contain=())
    assert score_answer(where, saved("I do not know.")).behaviour_ok is False
    pointer = "I cannot see your order; track it in the app [support § Channels]."
    assert score_answer(where, saved(pointer)).behaviour_ok is True


# ------------------------------------------------------------------ meaning, groups, runs


def test_similarities_with_a_fake_embedder():
    answers = [
        saved("30 days after the delivery day [returns-and-refunds § The time limit]."),
        saved("Orbit Stars levels are Silver and Gold.", run=2),
    ]
    s = score_all(answers, [case()], FakeEmbedder())
    assert s[0].sim_reference == pytest.approx(1.0, abs=1e-4)  # same words as the reference
    assert s[1].sim_reference < s[0].sim_reference
    assert -1 <= s[1].sim_question <= 1


def test_score_all_skips_answers_to_unknown_cases(capsys):
    s = score_all([saved("30 days", cid="g99"), saved("30 days")], [case()])
    assert [x.case for x in s] == ["g01"]
    assert "g99" in capsys.readouterr().err


def test_summarize_counts_and_means():
    a = score_answer(case(), saved("You have 30 days [returns-and-refunds § The time limit]."))
    b = score_answer(case(), saved("I do not know."))
    row = summarize([a, b])
    assert row["n"] == 2
    assert row["behaviour_ok"] == {"k": 1, "n": 2}
    assert row["rough_check"] == {"k": 1, "n": 2}
    assert row["context_recall"] == {"mean": 1.0, "n": 2}
    assert row["leaked"] == {"k": 0, "n": 0}


def test_changed_between_runs():
    answers = [
        saved("A", run=1),
        saved("A", run=2),
        saved("B", run=1, cid="g02"),
        saved("C", run=2, cid="g02"),
    ]
    assert changed_between_runs(answers) == ["g02"]


# ------------------------------------------------------------------ asking and the file


class FakePipeline:
    """Stands in for RagPipeline: finds two chunks, lets both into the prompt, and answers
    with the next text of a list."""

    def __init__(self, texts):
        self.texts = list(texts)
        self.questions = []

    def answer(self, question):
        self.questions.append(question)
        made = [
            Chunk(
                "returns-and-refunds.md",
                "Returns",
                ("Returns", "The time limit"),
                2,
                0,
                10,
                TIME_LIMIT.quote,
                20,
            ),
            Chunk(
                "damaged-and-wrong-items.md",
                "Damaged",
                ("Damaged", "The time limit"),
                1,
                0,
                10,
                BROKEN,
                12,
            ),
        ]
        hits = [Hit(c, 0.6 - i / 10, i + 1) for i, c in enumerate(made)]
        return SimpleNamespace(
            text=self.texts.pop(0),
            used=hits,
            retrieved=hits,
            labelled=label_chunks(hits),
            prompt_tokens=300,
            seconds={"total": 1.234},
        )


def test_ask_golden_runs_every_case_each_run_and_keeps_the_chunks():
    pipe = FakePipeline(["30 days [returns-and-refunds § The time limit].", "I do not know."] * 2)
    cases = [case(), case(id="g02", question="Another?")]
    answers = ask_golden(pipe, cases, runs=2, show=None)
    assert [(a.case, a.run) for a in answers] == [("g01", 1), ("g02", 1), ("g01", 2), ("g02", 2)]
    first = answers[0]
    assert [c.label for c in first.prompt_chunks] == [
        "returns-and-refunds § The time limit",
        "damaged-and-wrong-items § The time limit",
    ]
    assert TIME_LIMIT.quote in first.prompt_chunks[0].text
    assert score_answer(cases[0], first).cites_evidence is True


def test_answers_file_round_trip(tmp_path):
    answers = [saved("30 days [returns-and-refunds § The time limit]."), saved("x", run=2)]
    path = tmp_path / "answers.json"
    save_answers(path, answers, {"setting": "10/1000"})
    meta, back = load_answers(path)
    assert meta == {"setting": "10/1000"}
    assert back == answers
    # each chunk's text is written once, however many answers read it
    assert path.read_text(encoding="utf-8").count(TIME_LIMIT.quote) == 1


def test_the_real_answers_file_loads_if_present():
    """When a run has saved the answers file, it must load and score without a model."""
    if not scores_module.ANSWERS_FILE.exists():
        pytest.skip("no answers file yet: run `answer_scores run` first")
    from orbit.evals.golden import load_golden

    _, answers = load_answers()
    found = score_all(answers, load_golden())
    assert found and all(0 <= s.f1 <= 1 for s in found)
