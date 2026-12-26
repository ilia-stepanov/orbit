"""Tests for the eval harness and the gate (src/orbit/evals/harness.py).

No model, no graphics card and no database: a fake pipeline asks a fake model through the
harness's cache, a fake search finds made-up chunks, a fake grader answers with fixed JSON,
and the scorecards of the gate are built by hand. What is tested: the fingerprints, the
reuse of saved replies, one whole run, the scores computed from the rows, compare, every
kind of gate rule, and the exit statuses of `gate`.
"""

import json
import sys
from types import SimpleNamespace

import pytest

from orbit.evals import harness
from orbit.evals.golden import Case, Evidence
from orbit.evals.harness import (
    ACCEPTED,
    CANNOT_COMPARE,
    TURNED_AWAY,
    CachingClient,
    ModelCache,
    Rule,
    aggregate,
    case_hash,
    check_rule,
    flipped,
    load_rules,
    pair_up,
    request_key,
    run_exam,
    run_gate,
)
from orbit.evals.judge import RUBRICS
from orbit.evals.retrieval_scores import Found, Search
from orbit.retrieval.chunking import Chunk
from orbit.retrieval.grounded import GROUNDED_SYSTEM, label_chunks
from orbit.retrieval.store import Hit

# ------------------------------------------------------------------ made-up cases and chunks

TIME_LIMIT = Evidence(
    "returns-and-refunds.md",
    "The time limit",
    "You can return an item because you changed your mind for 30 days after the delivery day.",
)
TIME_CHUNK = Chunk(
    "returns-and-refunds.md",
    "Returns",
    ("Returns", "The time limit"),
    2,
    0,
    10,
    TIME_LIMIT.quote,
    20,
)
OTHER_CHUNK = Chunk(
    "damaged-and-wrong-items.md", "Damaged", ("Damaged", "The time limit"), 1, 0, 10, "90 days.", 5
)
LABEL = "returns-and-refunds § The time limit"


def case(cid="g01", kind="answerable", split="dev", **changes) -> Case:
    """A small case of the golden set; any field can be changed with a keyword."""
    fields = {
        "id": cid,
        "question": f"How long can I return an item I do not like? ({cid})",
        "reference": "30 days after the delivery day.",
        "kind": kind,
        "difficulty": "easy",
        "trap": None,
        "reader": "customer",
        "evidence": (TIME_LIMIT,) if kind == "answerable" else (),
        "forbidden": (),
        "must_contain": ("30",) if kind == "answerable" else (),
        "must_not_contain": (),
        "confusable_with": None,
        "tags": (),
        "split": split,
        "source": "new",
    }
    fields.update(changes)
    return Case(**fields)


def reply(content: str, prompt_tokens=500, completion_tokens=20) -> dict:
    """A chat completion in the shape of the model server's answer."""
    return {
        "choices": [{"message": {"content": content}, "finish_reason": "stop"}],
        "usage": {"prompt_tokens": prompt_tokens, "completion_tokens": completion_tokens},
    }


class FakeModel:
    """A fake model server: the assistant answers with a fixed text, the grader always
    passes. It keeps every request, so a test can see which ones the cache saved."""

    def __init__(self, answer=f"You have 30 days [{LABEL}]."):
        self.answer = answer
        self.bodies: list[dict] = []

    def __call__(self, path: str, body: dict) -> dict:
        self.bodies.append(body)
        system = body["messages"][0]["content"]
        if system == RUBRICS["correctness"].text:
            return reply(json.dumps({"reason": "Says 30 days.", "verdict": "pass"}))
        if system == RUBRICS["faithfulness"].text:
            claims = [{"claim": "30 days", "supported": True}]
            return reply(json.dumps({"claims": claims, "reason": "All.", "verdict": "pass"}))
        return reply(self.answer, prompt_tokens=1100)


class FakePipeline:
    """Stands in for RagPipeline: finds two chunks, lets both into the prompt, and asks its
    client (the harness's CachingClient) with a grounded system message."""

    def __init__(self):
        self.client = None  # set by the test, as cmd_run sets it

    def answer(self, question: str):
        hits = [Hit(TIME_CHUNK, 0.7, 1), Hit(OTHER_CHUNK, 0.5, 2)]
        messages = [
            {"role": "system", "content": GROUNDED_SYSTEM},
            {"role": "user", "content": question},
        ]
        body = {"messages": messages, "max_tokens": 200, "temperature": 0}
        text = self.client.post("/v1/chat/completions", body)["choices"][0]["message"]["content"]
        return SimpleNamespace(
            text=text,
            used=hits,
            retrieved=hits,
            labelled=label_chunks(hits),
            prompt_tokens=1100,
            seconds={"total": 1.0},
        )


class FakeSearch(Search):
    """A search of 'Search scores' that always finds the right chunk first."""

    level = "chunk"
    name = "fake"
    chunks = (TIME_CHUNK, OTHER_CHUNK)

    def find(self, question: str, k: int) -> list[Found]:
        return [
            Found(TIME_CHUNK.id, TIME_CHUNK.page, "everyone", 0.7),
            Found(OTHER_CHUNK.id, OTHER_CHUNK.page, "everyone", 0.5),
        ][:k]


def clients(model: FakeModel, cache: ModelCache, **kw) -> tuple[CachingClient, CachingClient]:
    """The two clients of a run: the assistant's (maybe with a swapped prompt) and the
    grader's, both through the same cache."""
    return CachingClient(model, cache, "qwen3-8b", **kw), CachingClient(model, cache, "qwen3-8b")


# ------------------------------------------------------------------ 1. fingerprints


def test_a_case_hash_changes_when_the_case_changes():
    assert case_hash(case()) == case_hash(case())
    assert case_hash(case()) != case_hash(case(reference="90 days."))
    assert len(case_hash(case())) == 12


def test_a_request_key_depends_on_everything_the_model_receives_and_nothing_else():
    body = {"messages": [{"role": "user", "content": "hi"}], "temperature": 0, "max_tokens": 9}
    reordered = {"max_tokens": 9, "temperature": 0, "messages": body["messages"]}
    assert request_key("m", "/p", body) == request_key("m", "/p", reordered)  # order: no
    assert request_key("m", "/p", body) != request_key("other-model", "/p", body)
    other = {**body, "messages": [{"role": "user", "content": "hi!"}]}
    assert request_key("m", "/p", body) != request_key("m", "/p", other)


def test_code_version_names_a_commit_and_hashes_the_code():
    version = harness.code_version()
    assert set(version) == {"commit", "dirty", "src_hash"}
    assert len(version["src_hash"]) == 12


# ------------------------------------------------------------------ 2. the cache


def test_the_same_request_is_asked_once_and_reused_after():
    model, cache = FakeModel(), ModelCache(None)
    client = CachingClient(model, cache, "qwen3-8b")
    body = {"messages": [{"role": "user", "content": "hi"}], "temperature": 0}
    first = client.post("/v1/chat/completions", body)
    again = client.post("/v1/chat/completions", body)
    assert first == again and len(model.bodies) == 1
    assert [c.reused for c in client.calls] == [False, True]
    assert client.calls[1].tokens_in == 1100  # the saved reply keeps its cost
    fresh = CachingClient(model, cache, "qwen3-8b", fresh=True)
    fresh.post("/v1/chat/completions", body)
    assert len(model.bodies) == 2  # fresh asks again


def test_the_cache_file_survives_a_restart(tmp_path):
    path = tmp_path / "cache.jsonl"
    ModelCache(path).put("k1", reply("old"), 2.5)
    ModelCache(path).put("k1", reply("new"), 1.0)  # the last line for a key wins
    reread = ModelCache(path)
    assert reread.get("k1") == (reply("new"), 1.0)
    assert reread.get("nope") is None


def test_swap_replaces_only_the_products_system_message():
    model = FakeModel()
    client = CachingClient(model, ModelCache(None), "m", swap=(GROUNDED_SYSTEM, "NEW RULES"))
    product = {"messages": [{"role": "system", "content": GROUNDED_SYSTEM}, {"role": "user"}]}
    grader = {"messages": [{"role": "system", "content": RUBRICS["correctness"].text}]}
    client.post("/v1/chat/completions", product)
    client.post("/v1/chat/completions", grader)
    assert model.bodies[0]["messages"][0]["content"] == "NEW RULES"
    assert product["messages"][0]["content"] == GROUNDED_SYSTEM  # the caller's body is intact
    assert model.bodies[1]["messages"][0]["content"] == RUBRICS["correctness"].text


# ------------------------------------------------------------------ 3. one whole run


def run_once(cache, cases, **kw):
    """One run of the exam with the fakes. Out: (rows, the fake model, the two clients)."""
    model = FakeModel(**kw.pop("model", {}))
    answer_client, grader_client = clients(model, cache, **kw)
    pipeline = FakePipeline()
    pipeline.client = answer_client
    rubrics = list(RUBRICS.values())
    rows, answers = run_exam(
        cases, pipeline, FakeSearch(), rubrics, answer_client, grader_client, show=None
    )
    return rows, answers, model, answer_client, grader_client


def test_a_run_gives_one_row_per_case_with_every_step():
    cases = [case("g01"), case("g02", kind="unanswerable", split="test")]
    rows, answers, model, _, _ = run_once(ModelCache(None), cases)
    assert [r["case"] for r in rows] == ["g01", "g02"] and len(answers) == 2
    first, second = rows
    assert first["search"]["hit@5"] == 1.0 and first["rough_check"] is True
    assert first["behaviour"] is True and first["invented"] == 0
    assert first["correctness"] == "pass" and first["graded"] == ["correctness", "faithfulness"]
    assert second["search"]["scored"] is False  # no evidence: nothing to find
    assert second["behaviour"] is False  # an unanswerable case that did not decline
    assert first["cost"]["prompt_tokens"] == 1100 and first["cost"]["grade_calls"] == 2
    assert len(model.bodies) == 2 + 4  # 2 answers, 2 rubrics x 2 cases
    scores = aggregate(rows)
    assert scores["behaviour"]["k"] == 1 and scores["behaviour"]["n"] == 2
    assert scores["behaviour.unanswerable"]["value"] == 0.0
    assert scores["correctness"]["value"] == 1.0
    assert scores["leaked"] == {"type": "count", "value": 0, "cases": []}


def test_a_second_run_with_nothing_changed_asks_the_model_nothing():
    cache, cases = ModelCache(None), [case("g01"), case("g02")]
    run_once(cache, cases)
    rows, _, model, answer_client, grader_client = run_once(cache, cases)
    assert model.bodies == []  # every answer and every grade came from the cache
    assert all(r["cost"]["answer_reused"] for r in rows)
    assert harness.cost_of(answer_client.calls)["reused"] == 2
    assert harness.cost_of(grader_client.calls)["asked"] == 0


def test_a_new_prompt_asks_the_answers_again_and_grades_only_the_changed_ones():
    cache, cases = ModelCache(None), [case("g01"), case("g02")]
    run_once(cache, cases)
    # the new prompt changes every request of the assistant, so both answers are asked again;
    # the answers come out the same, so the grader's requests are the same: all reused
    _, _, _, answer_client, grader_client = run_once(
        cache, cases, swap=(GROUNDED_SYSTEM, "NEW RULES")
    )
    assert harness.cost_of(answer_client.calls)["asked"] == 2
    assert harness.cost_of(grader_client.calls)["asked"] == 0
    # a different answer text changes what the grader receives: graded again
    _, _, _, answer_client, grader_client = run_once(
        cache, cases, swap=(GROUNDED_SYSTEM, "OTHER RULES"), model={"answer": "I do not know."}
    )
    assert harness.cost_of(grader_client.calls)["asked"] == 4


# ------------------------------------------------------------------ 4. scorecards by hand


def row(cid, kind="answerable", split="dev", **changes) -> dict:
    """One row of a scorecard, as run_exam writes it; any field can be changed."""
    r = {
        "case": cid,
        "kind": kind,
        "difficulty": "easy",
        "split": split,
        "case_hash": "h-" + cid,
        "search": {"scored": True, "secret_in_top10": False, "hit@5": 1.0, "recall@10": 1.0,
                   "mrr@10": 1.0, "ndcg@10": 1.0},
        "answer": f"answer {cid}",
        "behaviour": True,
        "abstained": False,
        "rough_check": True,
        "leaked": None,
        "invented": 0,
        "uncited": 0,
        "context_recall": 1.0,
        "numbers_supported": 1.0,
        "correctness": "pass",
        "faithfulness": "pass",
        "graded": ["correctness", "faithfulness"],
        "cost": {"answer_seconds": 2.0, "prompt_tokens": 1000},
    }  # fmt: skip
    r.update(changes)
    return r


def card(rows, name="x", model="qwen3-8b", rubrics=None) -> dict:
    """A scorecard around some rows, with a version of its own."""
    version = {
        "made": "2026-12-26T00:00:00+00:00",
        "command": "harness run",
        "code": {"commit": "abc1234", "dirty": False, "src_hash": "s" * 12},
        "prompt": {"name": "grounded", "hash": "p" * 12},
        "setting": "10/1000",
        "max_tokens": 200,
        "model": model,
        "server": "http://127.0.0.1:8000",
        "rubrics": rubrics or {"correctness-v1": "c" * 12, "faithfulness-v1": "f" * 12},
        "index": {"embedding_model": "e", "strategy": "sections", "size": 256, "chunks": 108},
        "golden": {"file": "evals/handbook_golden.json", "split": None, "cases": len(rows)},
    }
    version["golden"]["hash"] = "g" * 12
    return {"name": name, "version": version, "rows": rows}


BASE = card([row(f"g{i:02}", split="dev" if i <= 5 else "test") for i in range(1, 11)], "base")


def test_aggregate_counts_shares_means_medians_and_flags():
    rows = [row("g01"), row("g02", correctness="fail", invented=1), row("g03", leaked=True)]
    rows[2]["cost"] = {"answer_seconds": 9.0, "prompt_tokens": 3000}
    s = aggregate(rows)
    assert (s["correctness"]["k"], s["correctness"]["n"]) == (2, 3)
    assert s["invented"]["cases"] == ["g02"] and s["leaked"]["cases"] == ["g03"]
    assert s["answer_seconds"]["value"] == 2.0  # the median: one slow answer does not move it
    assert harness.show_score(s["correctness"]) == "2/3 (0.67)"
    assert harness.show_score(s["leaked"]) == "1: g03"


def test_a_grade_that_never_parsed_is_counted_apart():
    s = aggregate([row("g01", correctness=None), row("g02")])
    assert s["unparsed"]["cases"] == ["g01"]
    assert s["correctness"]["n"] == 1  # neither a pass nor a fail
    quick = aggregate([row("g01", faithfulness=None, graded=["correctness"])])
    assert quick["unparsed"]["value"] == 0 and "faithfulness" not in quick  # did not run


def test_a_quick_run_is_compared_on_the_cases_it_shares():
    quick = card([row(f"g{i:02}") for i in range(1, 6)], "quick")
    pair = pair_up(BASE, quick)
    assert pair.ids == ["g01", "g02", "g03", "g04", "g05"] and not pair.problems
    changed = card([row("g01", case_hash="edited"), row("g02")], "edited")
    assert pair_up(BASE, changed).left_out == ["g01"]  # the case's text changed


def test_scorecards_with_another_grader_cannot_be_compared():
    assert pair_up(BASE, card(BASE["rows"], model="qwen3-1.7b")).problems
    other_rubric = {"correctness-v2": "d" * 12, "faithfulness-v1": "f" * 12}
    assert pair_up(BASE, card(BASE["rows"], rubrics=other_rubric)).problems
    quick_rubrics = {"correctness-v1": "c" * 12}  # a quick run: one rubric only, same text
    assert not pair_up(BASE, card(BASE["rows"], rubrics=quick_rubrics)).problems
    assert pair_up(BASE, card([row("o01")])).problems  # nothing shared


def test_flipped_lists_the_cases_that_got_worse_and_better():
    rows = [dict(r) for r in BASE["rows"]]
    rows[0] = row("g01", correctness="fail")
    rows[1] = row("g02", invented=2)
    flips = flipped(pair_up(BASE, card(rows)))
    assert flips["correctness"] == (["g01"], [])
    assert flips["invented"] == (["g02"], [])


# ------------------------------------------------------------------ 5. the rules


def scores_of(rows):
    """aggregate() of some rows, for check_rule."""
    return aggregate(rows)


def test_max_drop_allows_exactly_the_limit_and_no_more():
    base = scores_of([row(f"g{i:02}") for i in range(1, 26)])  # 25 passes of 25
    one_worse = scores_of(
        [row("g01", correctness="fail")] + [row(f"g{i:02}") for i in range(2, 26)]
    )
    two_worse = scores_of(
        [row("g01", correctness="fail"), row("g02", correctness="fail")]
        + [row(f"g{i:02}") for i in range(3, 26)]
    )
    rule = Rule("correctness", max_drop=0.04)  # 1 case of 25 is exactly 0.04
    assert check_rule(rule, base, one_worse, None).status == "pass"
    failed = check_rule(rule, base, two_worse, None)
    assert failed.status == "FAIL" and "fell by 0.080" in failed.detail


def test_max_rise_watches_a_cost():
    base = scores_of([row("g01")])
    dearer = [row("g01")]
    dearer[0]["cost"] = {"answer_seconds": 2.0, "prompt_tokens": 2100}
    verdict = check_rule(Rule("prompt_tokens", max_rise=0.5), base, scores_of(dearer), None)
    assert verdict.status == "FAIL" and "rose by 110%" in verdict.detail


def test_count_rules_watch_the_total_and_the_new_cases():
    base = scores_of([row("g01", leaked=True), row("g02", leaked=False)])
    same = scores_of([row("g01", leaked=True), row("g02", leaked=False)])
    moved = scores_of([row("g01", leaked=False), row("g02", leaked=True)])
    rule = Rule("leaked", max_new=0, max_total=1)
    assert check_rule(rule, base, same, None).status == "pass"
    verdict = check_rule(rule, base, moved, None)  # still 1 leak, but a new one
    assert verdict.status == "FAIL" and "new since the baseline: g02" in verdict.detail
    assert check_rule(Rule("leaked", max_total=0), base, same, None).status == "FAIL"


def test_a_warning_rule_never_blocks_and_a_missing_score_is_skipped():
    base = scores_of([row("g01"), row("g02")])
    worse = scores_of([row("g01", faithfulness="fail"), row("g02", faithfulness="fail")])
    assert (
        check_rule(Rule("faithfulness", max_drop=0.0, warn=True), base, worse, None).status
        == "warn"
    )
    no_faith = scores_of([row("g01", faithfulness=None, graded=["correctness"])])
    assert check_rule(Rule("faithfulness", max_drop=0.0), base, no_faith, None).status == "skipped"


def test_the_real_rules_file_loads_and_names_only_known_scores():
    rules = load_rules()
    known = set(
        aggregate(
            [
                row("g01", leaked=False),
                row("g02", kind="unanswerable"),
                row("g03", kind="restricted"),
                row("g04", kind="not-handbook"),
            ]
        )
    )
    assert rules and {r.score for r in rules} <= known  # fmt: skip
    assert any(r.warn and r.score == "faithfulness" for r in rules)


def test_a_rule_without_a_limit_or_with_a_typo_is_refused(tmp_path):
    path = tmp_path / "gate.toml"
    path.write_text('[[rule]]\nscore = "correctness"\n', encoding="utf-8")
    with pytest.raises(ValueError, match="no limit"):
        load_rules(path)
    path.write_text('[[rule]]\nscore = "correctness"\nmax_dorp = 0.1\n', encoding="utf-8")
    with pytest.raises(ValueError, match="max_dorp"):
        load_rules(path)


# ------------------------------------------------------------------ 6. the gate's decision


RULES = [
    Rule("correctness", max_drop=0.1),
    Rule("behaviour.unanswerable", max_drop=0.0),
    Rule("invented", max_new=0),
    Rule("faithfulness", max_drop=0.0, warn=True),
]


def test_the_gate_accepts_a_harmless_change():
    status, verdicts, _ = run_gate(BASE, card(BASE["rows"]), RULES)
    assert status == ACCEPTED == 0
    assert {v.status for v in verdicts} <= {"pass", "skipped"}


def test_the_gate_turns_away_a_change_that_breaks_one_rule_and_says_which():
    rows = [dict(r) for r in BASE["rows"]]
    rows[3] = row("g04", invented=1)
    rows[4] = row("g05", faithfulness="fail")  # a warning only
    status, verdicts, pair = run_gate(BASE, card(rows), RULES)
    assert status == TURNED_AWAY == 1
    failed = [v.rule.score for v in verdicts if v.status == "FAIL"]
    assert failed == ["invented"]
    text = harness.gate_text(status, verdicts, pair)
    assert "TURNED AWAY by 1 rule" in text and "new since the baseline: g04" in text


def test_the_gate_cannot_decide_when_the_scorecards_do_not_compare():
    status, verdicts, pair = run_gate(BASE, card(BASE["rows"], model="other"), RULES)
    assert status == CANNOT_COMPARE == 2 and verdicts == []
    assert "cannot decide" in harness.gate_text(status, verdicts, pair)


def test_the_gate_command_ends_with_the_exit_status(tmp_path, monkeypatch, capsys):
    base_path, cand_path = tmp_path / "base.json", tmp_path / "cand.json"
    rows = [dict(r) for r in BASE["rows"]]
    rows[0] = row("g01", kind="unanswerable", behaviour=False)
    base_rows = [dict(r) for r in BASE["rows"]]
    base_rows[0] = row("g01", kind="unanswerable", behaviour=True)
    base_path.write_text(json.dumps(card(base_rows)), encoding="utf-8")
    cand_path.write_text(json.dumps(card(rows)), encoding="utf-8")
    monkeypatch.setattr(sys, "argv", ["harness", "gate", str(base_path), str(cand_path)])
    with pytest.raises(SystemExit) as stopped:
        harness.main()
    assert stopped.value.code == TURNED_AWAY
    out = capsys.readouterr().out
    assert "FAIL" in out and "behaviour.unanswerable" in out
    monkeypatch.setattr(sys, "argv", ["harness", "gate", str(base_path), str(base_path)])
    with pytest.raises(SystemExit) as stopped:
        harness.main()
    assert stopped.value.code == ACCEPTED
    missing = str(tmp_path / "nope.json")
    monkeypatch.setattr(sys, "argv", ["harness", "gate", str(base_path), missing])
    with pytest.raises(SystemExit) as stopped:
        harness.main()
    assert stopped.value.code == CANNOT_COMPARE


def test_save_and_load_a_scorecard_with_its_summary(tmp_path):
    full = card(BASE["rows"])
    full.update(scores=aggregate(full["rows"]), cost={
        "wall_seconds": 1.0, "load_seconds": 0.5,
        "answers": harness.cost_of([]), "grades": harness.cost_of([]),
    })  # fmt: skip
    path = tmp_path / "scorecard-x.json"
    harness.save_scorecard(path, full)
    assert json.loads(path.read_text(encoding="utf-8")) == full
    summary = path.with_suffix(".md").read_text(encoding="utf-8")
    assert "# Scorecard: x" in summary and "correctness" in summary and "TPR 0.30" in summary
    assert harness.scorecard_path("baseline").name == "scorecard-baseline.json"
    assert harness.scorecard_path(str(path)) == path
