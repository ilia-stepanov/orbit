"""Tests for src/orbit/agent/failures.py: when tools fail.

Run:  uv run pytest tests/test_agent_failures.py

No GPU, no model, no database: the tools are tiny functions, faults are injected with a seed,
waits are recorded instead of slept, and the agent loop gets a scripted fake model (the same
kind as in tests/test_agent_limits.py).

Words used below:
    transient        a failure that may pass if you try again
    permanent        a failure that comes back every time for the same call
    idempotency key  a name for one action; the receiver does each name once
    fault injection  breaking a tool on purpose, to test what happens
"""

import json
import random
import threading
import time

import httpx
import pytest

from orbit.agent.failures import (
    EMPTY_NOTE,
    REFLECT,
    BadArguments,
    Forbidden,
    Ledger,
    NotFound,
    ToolFailure,
    ToolTimeout,
    Transient,
    classify,
    flaky,
    idempotency_key,
    idempotent,
    refund_tool,
    render,
    resilient,
)
from orbit.agent.limits import Limits
from orbit.agent.loop import run_agent
from orbit.agent.tools import call_tool, tool
from orbit.llm.client import RetryPolicy
from orbit.serving.llm_server import ChatRequest, check_tool_messages


@tool
def lookup(order_id: str) -> dict:
    """Look up an order.

    Args:
        order_id: the order's id
    """
    if order_id != "o1":
        raise NotFound(f"No order {order_id}.")
    return {"status": "delivered"}


@tool
def search(query: str) -> dict:
    """Search the handbook.

    Args:
        query: a few words
    """
    return {"pages": [{"page": "returns", "text": "30 days"}]}


@tool
def backup(query: str) -> dict:
    """Search a local copy of the handbook.

    Args:
        query: a few words
    """
    return {"pages": [{"page": "returns (copy)", "text": "30 days"}]}


def run(one_tool, **arguments):
    """Run a tool the way the loop does (call_tool): (ok, the text the model reads)."""
    return call_tool(one_tool.name, json.dumps(arguments), {one_tool.name: one_tool})


class Waits:
    """Records the waits instead of sleeping, so the tests take no time."""

    def __init__(self):
        self.seconds = []

    def __call__(self, seconds):
        self.seconds.append(seconds)


POLICY = RetryPolicy(max_attempts=3, base_delay=0.2, max_delay=2.0, deadline=10.0)

# ------------------------------------------------------------------ kinds and words


def test_classify_sorts_errors_into_kinds():
    assert classify(TimeoutError("slow")).kind == "transient"
    assert classify(ConnectionError("refused")).kind == "transient"
    assert classify(httpx.ReadTimeout("slow")).kind == "transient"
    request = httpx.Request("GET", "http://x")
    for status, kind in [(503, "transient"), (429, "transient"), (404, "not_found"),
                         (403, "forbidden"), (422, "bad_arguments")]:  # fmt: skip
        error = httpx.HTTPStatusError("x", request=request, response=httpx.Response(status))
        assert classify(error).kind == kind
    assert classify(KeyError("x")).kind == "bug"
    failure = BadArguments("wrong")
    assert classify(failure) is failure


def test_render_has_three_styles_and_reflection():
    failure = BadArguments("The range has 90 days.", fix="Split it.", code="range_too_long")
    assert render(failure, "bare") == "The call failed."
    assert render(failure, "code") == "range_too_long"
    assert render(failure, "actionable") == "The range has 90 days. Split it."
    assert render(failure, "actionable", reflect=True).endswith(REFLECT)
    assert str(failure) == "The range has 90 days. Split it."  # what call_tool sends
    with pytest.raises(ValueError):
        render(failure, "loud")
    with pytest.raises(ValueError):
        ToolFailure("weird", "x")


def test_a_tool_failure_reaches_the_model_as_written_and_other_errors_as_before():
    ok, text = run(lookup, order_id="o2")
    assert not ok
    assert json.loads(text)["error"].startswith("No order o2. Do not guess another value")

    @tool
    def broken(x: int) -> int:
        """Break.

        Args:
            x: a number
        """
        raise ValueError("bad")

    # Not a ToolError: the message of 'Function calling', unchanged.
    assert json.loads(run(broken, x=1)[1])["error"] == "broken failed: ValueError: bad"


# ------------------------------------------------------------------ retry, fallback, tell


def test_transient_failures_are_retried_with_backoff_and_then_it_works():
    waits = Waits()
    shaky = resilient(flaky(search, plan=["unavailable", "timeout"]), retry=POLICY,
                      sleep=waits, rng=random.Random(0))  # fmt: skip
    ok, text = run(shaky, query="returns")
    assert ok and "30 days" in text
    outcomes = [(a.number, a.outcome) for a in shaky.function.attempts]
    assert outcomes == [(1, "transient"), (2, "transient"), (3, "ok")]
    # Full jitter: each wait is below its limit, 0.2 s then 0.4 s.
    assert len(waits.seconds) == 2 and waits.seconds[0] <= 0.2 and waits.seconds[1] <= 0.4


def test_permanent_failures_are_not_retried():
    waits = Waits()
    sure = resilient(lookup, retry=POLICY, sleep=waits)
    ok, text = run(sure, order_id="o9")
    assert not ok and "No order o9" in text
    assert len(sure.function.attempts) == 1 and waits.seconds == []


def test_a_tool_that_stays_down_says_so_once_and_asks_for_graceful_degradation():
    sure = resilient(flaky(search, rate=1.0), retry=POLICY, sleep=Waits())
    ok, text = run(sure, query="returns")
    message = json.loads(text)["error"]
    assert not ok and "search is not available right now (3 attempts failed" in message
    assert "Do not call search again" in message and "tell the user" in message


def test_the_fallback_answers_when_the_main_tool_is_down_and_says_so():
    sure = resilient(flaky(search, rate=1.0), retry=POLICY, fallback=backup, sleep=Waits())
    ok, text = run(sure, query="returns")
    result = json.loads(text)
    assert ok and result["pages"][0]["page"] == "returns (copy)"
    assert "backup backup" in result["note"]
    assert sure.function.attempts[-1].outcome == "fallback"


def test_bare_and_code_styles_hide_the_advice():
    down = resilient(flaky(search, rate=1.0), retry=POLICY, sleep=Waits(), style="bare")
    assert json.loads(run(down, query="x")[1])["error"] == "The call failed."
    coded = resilient(lookup, style="code")
    assert json.loads(run(coded, order_id="o9")[1])["error"] == "not_found"


def test_an_empty_result_gets_a_note_and_still_counts_as_empty():
    from orbit.agent.limits import is_empty

    empty = resilient(flaky(search, plan=["empty"]))
    ok, text = run(empty, query="xyz")
    assert ok and json.loads(text) == {"results": [], "note": EMPTY_NOTE}
    assert is_empty(text)  # 'Knowing when to stop' still sees no progress here


def test_a_time_limit_ends_the_waiting_but_not_the_work():
    finished = threading.Event()

    @tool
    def slow(x: int) -> int:
        """Slow.

        Args:
            x: a number
        """
        time.sleep(0.3)
        finished.set()
        return x

    sure = resilient(slow, timeout=0.05)
    ok, text = run(sure, x=1)
    assert not ok and "No answer within 0.05 s" in text
    assert not finished.is_set()
    assert finished.wait(2.0)  # the work went on after we stopped waiting


def test_the_deadline_stops_retries():
    clock = iter([0.0, 0.0, 10.0, 10.0, 10.0, 10.0]).__next__
    sure = resilient(flaky(search, rate=1.0), retry=POLICY, sleep=Waits(), clock=clock,
                     rng=random.Random(1))  # fmt: skip
    run(sure, query="x")
    assert len(sure.function.attempts) == 1  # the wait would end after 10 s: no retry


# ------------------------------------------------------------------ never act twice


def test_the_key_is_the_same_for_the_same_call_and_differs_otherwise():
    a = idempotency_key("run-1", "issue_refund", {"order_id": "o1", "amount": 10})
    b = idempotency_key("run-1", "issue_refund", {"amount": 10, "order_id": "o1"})
    assert a == b and len(a) == 32
    assert a != idempotency_key("run-2", "issue_refund", {"order_id": "o1", "amount": 10})
    assert a != idempotency_key("run-1", "issue_refund", {"order_id": "o1", "amount": 11})


def test_without_a_key_a_retry_after_a_lost_answer_pays_twice(tmp_path):
    ledger = Ledger(tmp_path / "refunds.jsonl")
    pay = resilient(flaky(refund_tool(ledger), plan=["after"]), retry=POLICY, sleep=Waits())
    ok, _ = run(pay, order_id="o1", amount=35.9, reason="broken")
    assert ok and len(ledger.entries()) == 2  # the double refund


def test_with_a_key_the_retry_gets_the_first_refund_back(tmp_path):
    ledger = Ledger(tmp_path / "refunds.jsonl")
    keyed = idempotent(flaky(refund_tool(ledger), plan=["after"]), scope="run-1")
    pay = resilient(keyed, retry=POLICY, sleep=Waits())
    ok, text = run(pay, order_id="o1", amount=35.9, reason="broken")
    assert ok and len(ledger.entries()) == 1
    assert json.loads(text)["repeat"] is True and json.loads(text)["refund_id"] == "rf_1"
    # The model asks again in a later step: the same key, still one refund.
    run(pay, order_id="o1", amount=35.9, reason="broken")
    assert len(ledger.entries()) == 1


def test_an_action_that_timed_out_without_a_key_is_not_retried_and_called_unknown(tmp_path):
    ledger = Ledger(tmp_path / "refunds.jsonl")
    pay = resilient(flaky(refund_tool(ledger), plan=["after"]), retry=POLICY, acts=True,
                    sleep=Waits())  # fmt: skip
    ok, text = run(pay, order_id="o1", amount=35.9, reason="broken")
    message = json.loads(text)["error"]
    assert not ok and "may or may not have happened" in message
    assert "Do not call issue_refund again" in message
    assert len(ledger.entries()) == 1 and len(pay.function.attempts) == 1  # paid once, no retry


def test_an_action_with_a_key_is_retried_after_a_timeout(tmp_path):
    ledger = Ledger(tmp_path / "refunds.jsonl")
    keyed = idempotent(flaky(refund_tool(ledger), plan=["after"]), scope="t-1")
    pay = resilient(keyed, retry=POLICY, acts=True, sleep=Waits())
    ok, text = run(pay, order_id="o1", amount=35.9, reason="broken")
    assert ok and json.loads(text)["repeat"] is True and len(ledger.entries()) == 1


def test_overlapping_attempts_with_one_key_pay_once(tmp_path):
    # A slow bank: the first attempt times out while it is still paying; the retry finds the
    # key "in progress" (transient), waits, and then gets the finished refund.
    ledger = Ledger(tmp_path / "refunds.jsonl", seconds=0.3)
    pay = resilient(idempotent(refund_tool(ledger), scope="run-1"), timeout=0.1,
                    retry=RetryPolicy(max_attempts=6, base_delay=0.2, max_delay=0.2))  # fmt: skip
    ok, text = run(pay, order_id="o1", amount=35.9, reason="broken")
    time.sleep(0.4)
    assert ok and json.loads(text)["repeat"] is True
    assert len(ledger.entries()) == 1


def test_the_refund_tool_refuses_what_it_must(tmp_path):
    pay = refund_tool(Ledger(tmp_path / "refunds.jsonl"))
    assert "more than 0" in run(pay, order_id="o1", amount=0, reason="x")[1]
    assert "team lead" in run(pay, order_id="o1", amount=2000, reason="x")[1]
    assert set(pay.parameters["properties"]) == {"order_id", "amount", "reason"}  # no key


# ------------------------------------------------------------------ fault injection


def test_flaky_repeats_with_the_same_seed_and_knows_its_faults():
    one = flaky(search, rate=0.5, seed=7)
    two = flaky(search, rate=0.5, seed=7)
    for broken in (one, two):
        for _ in range(20):
            run(broken, query="x")
    assert one.function.history == two.function.history
    assert 0 < one.function.history.count("unavailable") < 20
    with pytest.raises(ValueError):
        flaky(search, plan=["explode"])


def test_the_kinds_of_injected_faults():
    broken = flaky(search, plan=["unavailable", "timeout", "error", "empty"])
    texts = [run(broken, query="x")[1] for _ in range(5)]
    assert "busy (503)" in texts[0] and "time limit" in texts[1]
    assert "RuntimeError" in texts[2] and json.loads(texts[3]) == {"results": []}
    assert "30 days" in texts[4]  # after the plan, rate 0: it works
    assert isinstance(ToolTimeout(), Transient) and Forbidden("x").kind == "forbidden"


# ------------------------------------------------------------------ inside the agent loop


class ScriptedModel:
    """Plays the model server with prepared messages; checks each body like the server."""

    def __init__(self, *messages):
        self.messages, self.bodies = list(messages), []

    def post(self, path, body):
        body = json.loads(json.dumps(body))
        request = ChatRequest.model_validate(body)
        check_tool_messages([m.model_dump(exclude_none=True) for m in request.messages])
        self.bodies.append(body)
        message = dict(self.messages.pop(0))
        finish = "tool_calls" if "tool_calls" in message else "stop"
        usage = {"prompt_tokens": 100, "completion_tokens": 10, "total_tokens": 110}
        return {"choices": [{"message": message, "finish_reason": finish}], "usage": usage}


def asks(name, arguments, n=0):
    call = {"id": f"call_{n}", "type": "function",
            "function": {"name": name, "arguments": json.dumps(arguments)}}  # fmt: skip
    return {"role": "assistant", "content": None, "tool_calls": [call]}


def test_in_the_loop_the_model_reads_the_actionable_error_and_fixes_its_call():
    model = ScriptedModel(
        asks("lookup", {"order_id": "O1"}, 0),
        asks("lookup", {"order_id": "o1"}, 1),
        {"role": "assistant", "content": "Order o1 was delivered."},
    )
    run_ = run_agent("Status of O1?", [resilient(lookup)], post=model.post, limits=Limits())
    assert run_.answer == "Order o1 was delivered." and run_.stop_reason == "answer"
    tool_message = model.bodies[1]["messages"][-1]
    assert tool_message["role"] == "tool" and "No order O1" in tool_message["content"]


def test_in_the_loop_a_tool_that_stays_down_ends_with_no_progress_after_three_steps():
    down = resilient(flaky(search, rate=1.0), retry=POLICY, sleep=Waits())
    model = ScriptedModel(*[asks("search", {"query": f"q{n}"}, n) for n in range(5)])
    result = run_agent("Rules?", [down], post=model.post, limits=Limits())
    # 'Knowing when to stop' is unchanged: three steps of errors are no progress.
    assert result.stop_reason == "no_progress" and len(result.steps) == 3
