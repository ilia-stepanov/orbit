"""Tests for src/orbit/agent/tracing.py: a trace of every model request and tool call of a run.

Run:  uv run pytest tests/test_agent_tracing.py

No GPU, no model, no database: a fake `post` plays the model server with prepared ("scripted")
answers in the shapes of OpenAI's API, as in tests/test_agent_loop.py, and the tools are small
fakes. The traces go to pytest's temporary folder (tmp_path) or stay in memory.

Words used below:
    trace       the record of one run: every step, in order, with its times
    span        one timed piece of a trace: the whole run (the root span), one model request
                ("chat"), one tool call ("execute_tool"), or one attempt of a tool
    attribute   one named value on a span, such as gen_ai.usage.input_tokens
"""

import json
import os
import re

import pytest

from orbit.agent.data_agent import DataAgent
from orbit.agent.failures import TOOL_RETRY, flaky, resilient
from orbit.agent.limits import Limits
from orbit.agent.loop import run_agent
from orbit.agent.tools import tool
from orbit.agent.tracing import (
    Tracer,
    as_parts,
    clip,
    load,
    mask_ids,
    prune,
    show,
    stats,
)
from orbit.retrieval.chunking import Chunk
from orbit.retrieval.store import Hit
from orbit.serving.llm_server import ChatRequest, check_tool_messages
from orbit.text_to_sql.safe_sql import SqlResult

ORDER = "3e734ad65fdbca928a1a4de48d096ce4"  # a real-looking order id (32 hexadecimal digits)

# ------------------------------------------------------------------ fakes


@tool
def order_status(order_id: str) -> dict:
    """Look up one order by its id.

    Args:
        order_id: the order's id
    """
    if order_id != ORDER:
        raise KeyError(order_id)
    return {"status": "delivered", "promised": "2017-12-14", "delivered": "2017-12-22"}


@tool
def days_between(start: str, end: str) -> int:
    """Count the days from one date to another.

    Args:
        start: the first date, as YYYY-MM-DD
        end: the second date, as YYYY-MM-DD
    """
    from datetime import date

    return (date.fromisoformat(end) - date.fromisoformat(start)).days


TOOLS = [order_status, days_between]


class ScriptedModel:
    """Plays the model server: the prepared messages in order; every body is kept and checked
    as the real server checks it. Answers carry an id and the model's name, as ours do."""

    def __init__(self, *messages):
        self.messages, self.bodies = list(messages), []

    def post(self, path: str, body: dict) -> dict:
        assert path == "/v1/chat/completions"
        body = json.loads(json.dumps(body))
        request = ChatRequest.model_validate(body)
        check_tool_messages([m.model_dump(exclude_none=True) for m in request.messages])
        self.bodies.append(body)
        message = self.messages.pop(0)
        if isinstance(message, str):  # a plain reply (the text-to-SQL pipeline asks too)
            message = {"role": "assistant", "content": message}
        usage = {"prompt_tokens": 100 * len(self.bodies), "completion_tokens": 10}
        usage["total_tokens"] = usage["prompt_tokens"] + 10
        reason = "tool_calls" if message.get("tool_calls") else "stop"
        return {
            "id": f"chatcmpl-{len(self.bodies)}",
            "model": "qwen3-8b",
            "choices": [{"message": message, "finish_reason": reason}],
            "usage": usage,
        }


def asks(*calls: tuple[str, dict]) -> dict:
    """An assistant message that asks for the given calls: (tool name, arguments)."""
    tool_calls = [
        {"id": f"call_{name}_{n}", "type": "function",
         "function": {"name": name, "arguments": json.dumps(arguments)}}
        for n, (name, arguments) in enumerate(calls)
    ]  # fmt: skip
    return {"role": "assistant", "content": None, "tool_calls": tool_calls}


def says(text: str) -> dict:
    """A final answer."""
    return {"role": "assistant", "content": text}


def chain() -> ScriptedModel:
    """Three steps: look the order up, count the days, answer."""
    return ScriptedModel(
        asks(("order_status", {"order_id": ORDER})),
        asks(("days_between", {"start": "2017-12-14", "end": "2017-12-22"})),
        says(f"Order {ORDER} was 8 days late."),
    )


def by_operation(records: list[dict], operation: str) -> list[dict]:
    """The spans of one kind: "invoke_agent", "chat" or "execute_tool"."""
    return [r for r in records if r["attributes"].get("gen_ai.operation.name") == operation]


# ------------------------------------------------------------------ the same run, recorded


def test_a_traced_run_is_the_same_run():
    # Without and with the tracer: the same answer, steps, tokens, and the same requests.
    plain_model, traced_model = chain(), chain()
    plain = run_agent("How late?", TOOLS, post=plain_model.post, temperature=0)
    tracer = Tracer(folder=None)
    traced = run_agent("How late?", TOOLS, post=traced_model.post, temperature=0, tracer=tracer)
    assert traced.answer == plain.answer and traced.stop_reason == plain.stop_reason
    assert traced.tokens() == plain.tokens() == 110 + 210 + 310
    assert [len(s.calls) for s in traced.steps] == [len(s.calls) for s in plain.steps]
    assert traced_model.bodies == plain_model.bodies  # the model saw exactly the same
    assert tracer.finished, "the trace is kept in memory without a folder"


def test_the_tree_one_root_three_chats_two_tools():
    tracer = Tracer(folder=None)
    run = run_agent("How late?", TOOLS, post=chain().post, temperature=0, tracer=tracer)
    records = tracer.finished
    (root,) = [r for r in records if r["parent_id"] is None]
    chats, tools = by_operation(records, "chat"), by_operation(records, "execute_tool")
    assert len(records) == 1 + 3 + 2
    assert root["name"] == "invoke_agent orbit-agent" and root["status"] == "ok"
    assert {r["trace_id"] for r in records} == {root["trace_id"]}  # one trace id for all
    assert all(r["parent_id"] == root["span_id"] for r in chats + tools)
    assert [c["name"] for c in chats] == ["chat qwen3-8b"] * 3
    assert [c["attributes"]["orbit.step"] for c in chats] == [1, 2, 3]
    assert [t["name"] for t in tools] == ["execute_tool order_status", "execute_tool days_between"]
    # Sorted by start time; each tool starts after the request that asked for it ended.
    starts = [r["start_ns"] for r in records]
    assert starts == sorted(starts)
    assert tools[0]["start_ns"] >= chats[0]["end_ns"] and chats[1]["start_ns"] >= tools[0]["end_ns"]
    # The sizes of the W3C Trace Context ids.
    assert re.fullmatch(r"[0-9a-f]{32}", root["trace_id"])
    assert all(re.fullmatch(r"[0-9a-f]{16}", r["span_id"]) for r in records)
    # The totals of the root are the sums of the chat spans, and the cost is run.cost().
    a = root["attributes"]
    assert a["gen_ai.usage.input_tokens"] == 600 and a["gen_ai.usage.output_tokens"] == 30
    assert a["orbit.cost.usd_assumed"] == pytest.approx(run.cost())
    assert a["orbit.stop_reason"] == "answer" and a["orbit.steps"] == 3
    assert a["orbit.model_requests"] == 3 and a["orbit.tool_calls"] == 2


def test_chat_spans_carry_the_gen_ai_attributes():
    tracer = Tracer(folder=None)
    run_agent("How late?", TOOLS, post=chain().post, temperature=0, max_tokens=300, tracer=tracer)
    first, *_, last = by_operation(tracer.finished, "chat")
    a = first["attributes"]
    assert first["kind"] == "CLIENT" and a["gen_ai.provider.name"] == "orbit"
    assert a["gen_ai.request.temperature"] == 0 and a["gen_ai.request.max_tokens"] == 300
    assert a["orbit.request.tool_choice"] == "auto"
    assert a["orbit.request.tools"] == ["order_status", "days_between"]
    assert a["gen_ai.response.id"] == "chatcmpl-1" and a["gen_ai.response.model"] == "qwen3-8b"
    assert a["gen_ai.response.finish_reasons"] == ["tool_calls"]
    assert a["gen_ai.usage.input_tokens"] == 100 and a["gen_ai.usage.output_tokens"] == 10
    assert a["orbit.response.tool_calls"] == ["order_status"]
    # The question is on the first request only; later requests add no user message.
    assert a["gen_ai.input.messages"] == [
        {"role": "user", "parts": [{"type": "text", "content": "How late?"}]}
    ]
    assert "gen_ai.input.messages" not in last["attributes"]
    assert last["attributes"]["gen_ai.output.messages"][0]["parts"][0]["content"].endswith("late.")


def test_tool_spans_carry_the_call_id_arguments_and_result():
    tracer = Tracer(folder=None)
    run_agent("How late?", TOOLS, post=chain().post, tracer=tracer)
    lookup, count = by_operation(tracer.finished, "execute_tool")
    assert lookup["attributes"]["gen_ai.tool.call.id"] == "call_order_status_0"  # the model's id
    assert lookup["attributes"]["gen_ai.tool.call.arguments"] == {"order_id": ORDER}
    assert json.loads(lookup["attributes"]["gen_ai.tool.call.result"])["status"] == "delivered"
    assert count["attributes"]["gen_ai.tool.call.result"] == "8"
    assert count["attributes"]["orbit.result.chars"] == 1 and count["status"] == "ok"


def test_a_failing_tool_is_an_error_span_and_the_run_goes_on():
    model = ScriptedModel(asks(("order_status", {"order_id": "nope"})), says("Not found."))
    tracer = Tracer(folder=None)
    run = run_agent("Status of nope?", TOOLS, post=model.post, tracer=tracer)
    assert run.answer == "Not found."
    (span,) = by_operation(tracer.finished, "execute_tool")
    assert span["status"] == "error" and span["attributes"]["error.type"] == "KeyError"
    # The result on the span is the text the model read.
    assert span["attributes"]["gen_ai.tool.call.result"] == run.steps[0].calls[0].result


def test_calls_that_never_ran_get_a_span_of_zero_length():
    # An unknown tool and wrong arguments never reach a function: the tracer adds their spans
    # from the tool messages the model read.
    model = ScriptedModel(
        asks(("refund", {"order_id": ORDER}), ("days_between", {"start": "2017-12-14"})),
        says("Sorry."),
    )
    tracer = Tracer(folder=None)
    run_agent("Refund?", TOOLS, post=model.post, tracer=tracer)
    spans = by_operation(tracer.finished, "execute_tool")
    assert [s["name"] for s in spans] == ["execute_tool refund", "execute_tool days_between"]
    for span in spans:
        assert span["attributes"]["orbit.not_run"] is True and span["status"] == "error"
        assert span["duration_ms"] == 0
    assert "There is no tool 'refund'" in spans[0]["message"]
    assert "missing argument 'end'" in spans[1]["attributes"]["gen_ai.tool.call.result"]


def test_a_call_blocked_by_a_stop_rule_is_seen_in_the_trace():
    # The same call three times: Limits(max_same_call=2) blocks the third before it runs.
    model = ScriptedModel(*[asks(("order_status", {"order_id": ORDER}))] * 3)
    tracer = Tracer(folder=None)
    run = run_agent("Status?", TOOLS, post=model.post, limits=Limits(), tracer=tracer)
    assert run.stop_reason == "repeated_call"
    spans = by_operation(tracer.finished, "execute_tool")
    assert [s["attributes"].get("orbit.not_run", False) for s in spans] == [False, False, True]
    (root,) = by_operation(tracer.finished, "invoke_agent")
    assert root["status"] == "error" and "repeated_call" in root["message"]
    assert root["attributes"]["orbit.stop_reason"] == "repeated_call"


def test_retries_of_a_resilient_tool_become_attempt_spans():
    # The first two attempts fail with "unavailable" (transient): resilient() retries.
    breaking = flaky(order_status, plan=["unavailable", "unavailable"])
    sturdy = resilient(breaking, retry=TOOL_RETRY, sleep=lambda seconds: None)
    model = ScriptedModel(asks(("order_status", {"order_id": ORDER})), says("Delivered."))
    tracer = Tracer(folder=None)
    run_agent("Status?", [sturdy], post=model.post, tracer=tracer)
    (span,) = by_operation(tracer.finished, "execute_tool")
    assert span["attributes"]["orbit.attempts"] == 3 and span["status"] == "ok"
    assert span["attributes"]["orbit.attempt.outcomes"] == ["transient", "transient", "ok"]
    attempts = [r for r in tracer.finished if r["parent_id"] == span["span_id"]]
    assert [r["name"] for r in attempts] == [f"attempt {n} order_status" for n in (1, 2, 3)]
    assert [r["status"] for r in attempts] == ["error", "error", "ok"]


def test_a_model_server_that_fails():
    def broken(path, body):
        raise TimeoutError("no answer in 2 s")

    # With limits: the run stops with model_error, and the chat span says why.
    tracer = Tracer(folder=None)
    run = run_agent("Hello?", TOOLS, post=broken, limits=Limits(), tracer=tracer)
    assert run.stop_reason == "model_error"
    (chat,) = by_operation(tracer.finished, "chat")
    assert chat["status"] == "error" and chat["attributes"]["error.type"] == "TimeoutError"
    # Without limits the loop raises, as before; the trace is still ended and kept.
    tracer = Tracer(folder=None)
    with pytest.raises(TimeoutError):
        run_agent("Hello?", TOOLS, post=broken, tracer=tracer)
    (root,) = by_operation(tracer.finished, "invoke_agent")
    assert root["status"] == "error" and tracer.root is None


# ------------------------------------------------------------------ what a trace may hold


def test_content_false_keeps_no_text():
    tracer = Tracer(folder=None, content=False)
    run_agent(f"How late is {ORDER}?", TOOLS, post=chain().post, system="Be brief.", tracer=tracer)
    text = json.dumps(tracer.finished)
    assert ORDER not in text and "How late" not in text and "Be brief" not in text
    # Sizes, tokens and names stay: enough to see where the time and the money went.
    (root,) = by_operation(tracer.finished, "invoke_agent")
    assert root["attributes"]["orbit.system.chars"] == len("Be brief.")
    assert root["attributes"]["gen_ai.usage.input_tokens"] == 600
    assert by_operation(tracer.finished, "execute_tool")[0]["attributes"]["orbit.result.chars"] > 0


def test_redaction_masks_every_order_id_the_same_way():
    tracer = Tracer(folder=None, redact=mask_ids)
    run_agent(f"How late is {ORDER}?", TOOLS, post=chain().post, tracer=tracer)
    text = json.dumps(tracer.finished)
    assert ORDER not in text
    assert text.count(mask_ids(ORDER)) >= 3  # question, arguments, answer: one order followed
    assert mask_ids(ORDER) == mask_ids(ORDER) != mask_ids("0" * 32)


def test_long_texts_are_cut_and_say_so():
    assert clip("abcdef", 4) == "abcd ... [cut: 2 more characters]"
    assert clip("abc", 4) == "abc"
    tracer = Tracer(folder=None, max_chars=10)
    run_agent("How late?", TOOLS, post=chain().post, system="x" * 50, tracer=tracer)
    (root,) = by_operation(tracer.finished, "invoke_agent")
    assert root["attributes"]["gen_ai.system_instructions"].endswith("[cut: 40 more characters]")


def test_messages_in_the_shape_of_the_convention():
    call = {"id": "c1", "type": "function", "function": {"name": "f", "arguments": "{}"}}
    assert as_parts({"role": "assistant", "content": None, "tool_calls": [call]}) == {
        "role": "assistant",
        "parts": [{"type": "tool_call", "id": "c1", "name": "f", "arguments": "{}"}],
    }
    assert as_parts({"role": "tool", "tool_call_id": "c1", "content": "8"})["parts"] == [
        {"type": "tool_call_response", "id": "c1", "response": "8"}
    ]


# ------------------------------------------------------------------ files, viewer, wrappers


def test_one_jsonl_file_per_run(tmp_path):
    tracer = Tracer(folder=tmp_path)
    run_agent("How late?", TOOLS, post=chain().post, tracer=tracer)
    first = tracer.last_path
    run_agent("How late?", TOOLS, post=chain().post, tracer=tracer)
    assert first != tracer.last_path and len(list(tmp_path.glob("*.jsonl"))) == 2
    lines = first.read_text().splitlines()
    assert len(lines) == 6 and all(json.loads(line)["span_id"] for line in lines)
    assert load(first)[0]["parent_id"] is None  # sorted by start: the root first


def test_show_stats_and_prune(tmp_path, capsys):
    tracer = Tracer(folder=tmp_path)
    run_agent("How late?", TOOLS, post=chain().post, tracer=tracer)
    show(tracer.last_path)
    out = capsys.readouterr().out
    assert "question: How late?" in out and "stop reason: answer" in out
    assert "  chat qwen3-8b" in out and "    execute_tool order_status" not in out
    assert "  execute_tool order_status" in out and "asks order_status" in out
    summary = stats(tmp_path)
    assert summary["runs"] == 1 and summary["median_tokens"] == 630
    assert summary["tools"] == {"order_status": (1, 0), "days_between": (1, 0)}
    assert 0 <= summary["share_model"] + summary["share_tools"] <= 1
    old = tracer.last_path
    os.utime(old, (0, 0))  # pretend the file is from 1970
    assert prune(tmp_path, days=30) == 1 and not old.exists()


def test_wrappers_do_not_count_twice_and_record_nothing_outside_a_trace():
    tracer = Tracer(folder=None)
    model = chain()
    wrapped = tracer.wrap_post(model.post)
    assert tracer.wrap_post(wrapped) is wrapped
    reply = wrapped("/v1/chat/completions", {"messages": [{"role": "user", "content": "hi"}]})
    assert reply["id"] == "chatcmpl-1" and tracer.finished == [] and tracer.root is None
    (traced,) = tracer.wrap_tools([days_between])
    assert traced.function(start="2018-01-01", end="2018-01-03") == 2
    assert tracer.wrap_tools([traced])[0].function is traced.function


# ------------------------------------------------------------------ the data agent


PROMISE = Hit(
    chunk=Chunk("definitions-of-numbers.md", "Definitions", ("Definitions", "Late delivery"), 0,
                0, 60, "A late delivery is counted in the month of the delivery.", 12),
    score=0.9, rank=1,
)  # fmt: skip


class FakeDatabase:
    """Plays run_sql: one fixed table for any query."""

    def __init__(self):
        self.ran = []

    def run(self, sql, timeout_s=15.0, limit=200, conn=None) -> SqlResult:
        self.ran.append(sql)
        return SqlResult(True, sql, ["delivered", "late"], [(8314, 553)], 1)


def test_the_data_agent_writes_one_trace_with_its_checks(tmp_path):
    model = ScriptedModel(
        asks(("search_handbook", {"query": "late delivery"})),
        asks(("query_database", {"sql": "SELECT count(*) FROM orders"})),
        says("553 of 8,314 were late [definitions-of-numbers § Made Up]."),
    )
    tracer = Tracer(folder=tmp_path, agent="orbit-data-agent")
    agent = DataAgent(model.post, lambda q: [PROMISE], "sql", "orders(...)",
                      runner=FakeDatabase().run, tracer=tracer)  # fmt: skip
    done = agent.ask("Did we keep our promise?")
    assert done.run.stop_reason == "answer"
    records = load(tracer.last_path)
    (root,) = by_operation(records, "invoke_agent")
    a = root["attributes"]
    assert root["name"] == "invoke_agent orbit-data-agent"
    assert a["orbit.db_tool"] == "sql" and a["orbit.queries"] == 1
    assert a["orbit.citations.invented"] == ["definitions-of-numbers § Made Up"]
    assert a["orbit.citations.invented_count"] == 1 and a["orbit.numbers.invented_count"] == 0
    assert a["orbit.system.fingerprint"] and a["orbit.system.chars"] == len(agent.system_prompt())
    tools = by_operation(records, "execute_tool")
    assert [t["attributes"]["gen_ai.tool.name"] for t in tools] == [
        "search_handbook",
        "query_database",
    ]
    assert tools[1]["attributes"]["orbit.attempts"] == 1  # resilient(), one attempt
    assert len(by_operation(records, "chat")) == 3


def test_requests_inside_a_tool_are_nested_under_it(tmp_path):
    # The text-to-SQL tool asks the model itself: its request is a chat span INSIDE the
    # tool's span, and its tokens count in the run's total.
    model = ScriptedModel(
        asks(("ask_database", {"question": "How many late deliveries in August 2018?"})),
        "SELECT count(*) AS late FROM orders",  # the pipeline's own request
        says("553 were late."),
    )
    tracer = Tracer(folder=tmp_path)
    agent = DataAgent(model.post, lambda q: [PROMISE], "text2sql", "orders(...)",
                      runner=FakeDatabase().run, tracer=tracer)  # fmt: skip
    done = agent.ask("How many late?")
    records = load(tracer.last_path)
    (tool_span,) = by_operation(records, "execute_tool")
    inner = [c for c in by_operation(records, "chat") if c["parent_id"] == tool_span["span_id"]]
    assert len(inner) == 1 and "orbit.step" not in inner[0]["attributes"]
    (root,) = by_operation(records, "invoke_agent")
    total = (
        root["attributes"]["gen_ai.usage.input_tokens"]
        + root["attributes"]["gen_ai.usage.output_tokens"]
    )
    assert total == done.tokens()  # the loop's steps plus the request inside the tool
