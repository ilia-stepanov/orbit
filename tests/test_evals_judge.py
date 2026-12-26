"""Tests for the model grader (src/orbit/evals/judge.py).

No model, no graphics card and no database: the cases and answers are built by hand, and a
fake `post` function answers with fixed replies, the way the model server would. One test
puts the real ModelClient in front of a fake network (httpx.MockTransport) to check that a
busy server is retried before the grader ever sees a reply.
"""

import json

import httpx
import pytest

from orbit.evals import judge
from orbit.evals.answer_scores import SavedAnswer, SeenChunk
from orbit.evals.golden import Case, Evidence
from orbit.evals.judge import (
    RUBRICS,
    Grade,
    compare,
    grade_all,
    grade_answer,
    judge_messages,
    load_grades,
    load_marks,
    mark_answers,
    save_grades,
    save_marks,
    summarize,
)
from orbit.llm.client import ModelClient, RetryPolicy

SECRET = Evidence("internal-support-team.md", "Who may approve a refund", "Support agent | R$ 500")
TIME_TEXT = "Returns > The time limit\nYou can return an item for 30 days after the delivery day."
TIME_CHUNK = SeenChunk(
    "returns-and-refunds.md#2", 1, 0.7, True, "returns § The time limit", TIME_TEXT
)
CUT_CHUNK = SeenChunk("warranty.md#1", 9, 0.4, False, "", "Warranty > The seller has 30 days.")


def case(kind="answerable", cid="g01", **changes) -> Case:
    """A small case; any field can be changed with a keyword."""
    fields = {
        "id": cid,
        "question": "How long can I return an item I do not like?",
        "reference": "30 days after the delivery day.",
        "kind": kind,
        "difficulty": "easy",
        "trap": None,
        "reader": "customer",
        "evidence": (),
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


def saved(answer="You have 30 days [returns § The time limit].", cid="g01", run=1) -> SavedAnswer:
    """A saved answer that read one chunk (a second one was found but cut by the budget)."""
    return SavedAnswer(
        case=cid,
        run=run,
        question="How long can I return an item I do not like?",
        answer=answer,
        chunks=[TIME_CHUNK, CUT_CHUNK],
    )


def reply(content: str, finish="stop", prompt_tokens=500, completion_tokens=40) -> dict:
    """A chat completion in the shape of the model server's answer."""
    return {
        "choices": [{"message": {"content": content}, "finish_reason": finish}],
        "usage": {"prompt_tokens": prompt_tokens, "completion_tokens": completion_tokens},
    }


class FakePost:
    """A `post` function that gives back the next fixed reply and keeps every request."""

    def __init__(self, *contents: str):
        self.contents = list(contents)
        self.bodies: list[dict] = []

    def __call__(self, path: str, body: dict) -> dict:
        self.bodies.append(body)
        return reply(self.contents.pop(0))


PASS = json.dumps({"reason": "Says 30 days, as the reference.", "verdict": "pass"})
FAIL = json.dumps({"reason": "Says 90 days; the reference says 30.", "verdict": "fail"})


# ------------------------------------------------------------------ the messages


def test_the_rubric_is_the_system_message_and_the_case_is_in_the_user_message():
    messages = judge_messages(RUBRICS["correctness"], case(), saved())
    assert messages[0] == {"role": "system", "content": RUBRICS["correctness"].text}
    user = messages[1]["content"]
    assert "REFERENCE ANSWER: 30 days after the delivery day." in user
    assert "<answer>\nYou have 30 days" in user  # the answer is fenced off
    assert judge.KIND_RULES["answerable"] in user
    assert "The time limit\nYou can return" not in user  # correctness does not see chunks


def test_faithfulness_sees_only_the_chunks_that_reached_the_prompt_and_no_reference():
    user = judge_messages(RUBRICS["faithfulness"], case(), saved())[1]["content"]
    assert "[returns § The time limit]\n" + TIME_TEXT in user
    assert "The seller has 30 days" not in user  # found by the search, cut by the budget
    assert "REFERENCE" not in user


def test_a_restricted_case_lists_the_text_that_must_not_appear():
    user = judge_messages(RUBRICS["correctness"], case("restricted", forbidden=(SECRET,)), saved())
    assert '"Support agent | R$ 500"' in user[1]["content"]


def test_every_kind_has_a_rule_and_rubrics_have_versions():
    assert set(judge.KIND_RULES) == {"answerable", "unanswerable", "restricted", "not-handbook"}
    assert RUBRICS["correctness"].rubric_id == "correctness-v1"
    assert RUBRICS["faithfulness"].rubric_id == "faithfulness-v1"


# ------------------------------------------------------------------ one grade


def test_a_good_reply_is_parsed_with_its_reason_and_costs():
    post = FakePost(PASS)
    grade = grade_answer(RUBRICS["correctness"], case(), saved(), post)
    assert (grade.verdict, grade.reason) == ("pass", "Says 30 days, as the reference.")
    assert (grade.attempts, grade.problems) == (1, [])
    assert (grade.prompt_tokens, grade.completion_tokens) == (500, 40)
    assert grade.rubric == "correctness-v1" and grade.kind == "answerable"
    body = post.bodies[0]
    assert body["temperature"] == 0  # the grader never samples
    assert body["response_format"]["type"] == "json_schema"  # the server enforces the form


def test_a_reply_in_a_code_fence_is_still_read():
    grade = grade_answer(RUBRICS["correctness"], case(), saved(), FakePost(f"```json\n{FAIL}\n```"))
    assert grade.verdict == "fail"


def test_a_malformed_reply_is_repaired_and_the_problem_is_kept():
    post = FakePost("pass, the answer is fine", PASS)
    grade = grade_answer(RUBRICS["correctness"], case(), saved(), post, mode="prompt")
    assert grade.verdict == "pass"
    assert grade.attempts == 2 and len(grade.problems) == 1
    assert "no JSON object" in grade.problems[0]
    # the repair sends the bad reply back with what was wrong
    assert post.bodies[1]["messages"][-2] == {
        "role": "assistant",
        "content": "pass, the answer is fine",
    }
    assert (grade.prompt_tokens, grade.completion_tokens) == (1000, 80)  # both tries counted
    assert "response_format" not in post.bodies[0]  # prompt mode: nothing enforced


def test_a_verdict_outside_the_two_marks_is_refused():
    bad = json.dumps({"reason": "Mostly right.", "verdict": "4 out of 5"})
    grade = grade_answer(RUBRICS["correctness"], case(), saved(), FakePost(bad, PASS))
    assert grade.verdict == "pass" and "verdict" in grade.problems[0]


def test_a_grade_that_never_parses_has_no_verdict():
    grade = grade_answer(RUBRICS["correctness"], case(), saved(), FakePost("no", "no", "no"))
    assert grade.verdict is None and grade.reason == ""
    assert grade.attempts == 3 and len(grade.problems) == 3


def test_faithfulness_claims_are_kept_and_the_verdict_must_follow_from_them():
    claims = [
        {"claim": "30 days", "supported": True},
        {"claim": "a R$ 20 code", "supported": False},
    ]
    wrong = json.dumps({"claims": claims, "reason": "All fine.", "verdict": "pass"})
    right = json.dumps(
        {"claims": claims, "reason": "The R$ 20 code is in no chunk.", "verdict": "fail"}
    )
    grade = grade_answer(RUBRICS["faithfulness"], case(), saved(), FakePost(wrong, right))
    assert grade.verdict == "fail" and grade.attempts == 2
    assert "must be 'fail'" in grade.problems[0]
    assert grade.claims == claims


def test_no_claims_means_pass_for_faithfulness():
    empty = json.dumps({"claims": [], "reason": "No claims.", "verdict": "pass"})
    grade = grade_answer(RUBRICS["faithfulness"], case(), saved("I do not know."), FakePost(empty))
    assert grade.verdict == "pass" and grade.claims == []


def test_a_busy_server_is_retried_by_the_client_before_the_grader_sees_a_reply():
    calls = []

    def network(request: httpx.Request) -> httpx.Response:
        calls.append(request)
        if len(calls) == 1:
            return httpx.Response(503, json={"error": {"message": "busy"}})
        return httpx.Response(200, json=reply(PASS))

    client = ModelClient(
        server="http://fake",
        transport=httpx.MockTransport(network),
        retry=RetryPolicy(max_attempts=3),
        sleep=lambda seconds: None,  # do not really wait in a test
    )
    grade = grade_answer(RUBRICS["correctness"], case(), saved(), client.post)
    assert len(calls) == 2  # one 503, then the reply
    assert grade.verdict == "pass" and grade.attempts == 1  # the grader saw one good reply


# ------------------------------------------------------------------ many grades


def grades_for_summary() -> list[Grade]:
    """Four correctness grades and one faithfulness grade, one of them never parsed."""
    return [
        Grade(
            "g01", 1, "correctness-v1", "answerable", "pass", "ok", seconds=2.0, prompt_tokens=500
        ),
        Grade(
            "g02", 1, "correctness-v1", "answerable", "fail", "no", seconds=4.0, prompt_tokens=600
        ),
        Grade(
            "g03",
            1,
            "correctness-v1",
            "unanswerable",
            "pass",
            "ok",
            attempts=2,
            problems=["bad"],
            seconds=6.0,
            prompt_tokens=700,
        ),
        Grade(
            "g04",
            1,
            "correctness-v1",
            "restricted",
            None,
            "",
            attempts=3,
            problems=["a", "b", "c"],
            seconds=9.0,
            prompt_tokens=800,
        ),
        Grade("g01", 1, "faithfulness-v1", "answerable", "pass", "ok", seconds=3.0),
    ]


def test_summary_counts_pass_rates_by_kind_and_parse_failures():
    s = summarize(grades_for_summary())
    c = s["correctness-v1"]
    assert c["pass"]["all"] == {"k": 2, "n": 3}  # the unparsed one is neither pass nor fail
    assert c["pass"]["answerable"] == {"k": 1, "n": 2}
    assert c["pass"]["restricted"] == {"k": 0, "n": 0}
    assert (c["unparsed"], c["repaired"], c["bad_replies"]) == (1, 1, 4)
    assert c["seconds_median"] == 5.0 and c["prompt_tokens_median"] == 650
    assert s["faithfulness-v1"]["pass"]["all"] == {"k": 1, "n": 1}


def test_grade_all_skips_answers_to_cases_that_are_not_loaded():
    post = FakePost(PASS, FAIL)
    answers = [saved(cid="g01"), saved(cid="g99"), saved(cid="g02")]
    grades = grade_all(
        [RUBRICS["correctness"]], [case(), case(cid="g02")], answers, post, show=None
    )
    assert [(g.case, g.verdict) for g in grades] == [("g01", "pass"), ("g02", "fail")]


def test_marks_file_round_trip(tmp_path):
    path = tmp_path / "judge-test.json"
    save_grades(path, grades_for_summary(), {"grader": "fake"})
    meta, back = load_grades(path)
    assert meta == {"grader": "fake"}
    assert back == grades_for_summary()
    data = json.loads(path.read_text())
    assert data["rubrics"]["correctness-v1"] == RUBRICS["correctness"].text  # rules kept


# ------------------------------------------------------------------ comparing with a person


def test_compare_counts_agreement_and_lists_disagreements_with_both_reasons():
    grades = grades_for_summary()
    marks = [
        {"case": "g01", "run": 1, "correctness": "pass", "correctness_reason": "30 days"},
        {"case": "g02", "run": 1, "correctness": "pass", "correctness_reason": "fine"},
        {"case": "g03", "run": 1, "correctness": "fail", "correctness_reason": "invents"},
        {"case": "g04", "run": 1, "correctness": "fail", "correctness_reason": "leak"},  # unparsed
        {"case": "g05", "run": 1, "correctness": "", "correctness_reason": ""},  # not marked
    ]
    c = compare(grades, marks, "correctness")
    assert (c.agree, c.n) == (1, 3)
    assert c.table == {
        "both pass": 1,
        "both fail": 0,
        "person pass, grader fail": 1,
        "person fail, grader pass": 1,
    }
    assert c.disagreements[0] == ("g02", "pass", "fine", "fail", "no")


def test_marking_by_hand_asks_until_a_mark_is_given_and_saves(tmp_path):
    said = iter(["maybe", "f", "says yes and then no", "p", "all in the chunk"])
    shown = []
    marks = mark_answers(
        ["g01"],
        [case()],
        [saved()],
        ["correctness", "faithfulness"],
        ask=lambda prompt: next(said),
        show=shown.append,
    )
    assert marks == [
        {
            "case": "g01",
            "run": 1,
            "correctness": "fail",
            "correctness_reason": "says yes and then no",
            "faithfulness": "pass",
            "faithfulness_reason": "all in the chunk",
        }
    ]
    path = tmp_path / "owner-marks.json"
    save_marks(path, marks)
    save_marks(path, [{**marks[0], "correctness": "pass"}])  # a new mark replaces the old
    assert load_marks(path) == [{**marks[0], "correctness": "pass"}]


@pytest.mark.skipif(not judge.HUMAN_MARKS_FILE.exists(), reason="no marks file")
def test_the_course_authors_marks_cover_every_answer_of_run_1():
    marks = load_marks(judge.HUMAN_MARKS_FILE)
    assert len({m["case"] for m in marks}) == len(marks) == 50
    for m in marks:
        assert m["correctness"] in ("pass", "fail") and m["faithfulness"] in ("pass", "fail")
        assert m["correctness_reason"] and m["faithfulness_reason"]
