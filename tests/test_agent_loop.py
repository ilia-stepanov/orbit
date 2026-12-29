"""Tests for src/orbit/agent/loop.py: the agent loop.

Run:  uv run pytest tests/test_agent_loop.py

No GPU, no model, no database: a fake `post` function plays the model server. It answers with
prepared ("scripted") messages in the shapes of OpenAI's API, one per request, and keeps every
request it got, so a test can check what the loop sent. The tools are small fakes too.

Words used below:
    agent loop  ask the model; run the tools it asks for; send the results back; repeat until
                it answers without a tool call (the final answer)
    step        one request to the model, and the tool calls it asked for
    tool call   the model's request to run a tool: a name and arguments as JSON text
"""

import json

import pytest

from orbit.agent.loop import AgentRun, Step, run_agent
from orbit.agent.tools import tool
from orbit.serving.llm_server import ChatRequest, PromptRejected, check_tool_messages

# ------------------------------------------------------------------ fake tools


@tool
def order_status(order_id: str) -> dict:
    """Look up one order by its id.

    Args:
        order_id: the order's id
    """
    if order_id != "o1":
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

# ------------------------------------------------------------------ a fake model server


class ScriptedModel:
    """Plays the model server: gives back the prepared messages in order, keeps every body.

    Each body is also checked the way the real server checks it (ChatRequest and
    check_tool_messages), so a conversation the real server would refuse fails the test.
    """

    def __init__(self, *messages):
        self.messages = list(messages)
        self.bodies = []

    def post(self, path: str, body: dict) -> dict:
        assert path == "/v1/chat/completions"
        body = json.loads(json.dumps(body))  # a copy, as sent at this moment
        request = ChatRequest.model_validate(body)  # fields and types, as the server reads them
        check_tool_messages([m.model_dump(exclude_none=True) for m in request.messages])
        self.bodies.append(body)
        usage = {"prompt_tokens": 100 * len(self.bodies), "completion_tokens": 10}
        usage["total_tokens"] = usage["prompt_tokens"] + 10
        return {"choices": [{"message": self.messages.pop(0)}], "usage": usage}


def asks(*calls: tuple[str, dict], text: str | None = None) -> dict:
    """An assistant message that asks for the given calls: (tool name, arguments)."""
    tool_calls = [
        {
            "id": f"call_{name}_{n}",
            "type": "function",
            "function": {"name": name, "arguments": json.dumps(arguments)},
        }
        for n, (name, arguments) in enumerate(calls)
    ]
    return {"role": "assistant", "content": text, "tool_calls": tool_calls}


def says(text: str) -> dict:
    """An assistant message with text and no calls: a final answer."""
    return {"role": "assistant", "content": text}


# ------------------------------------------------------------------ the loop


def test_a_chain_of_calls_takes_several_steps():
    # The second call needs the dates that the first call gave back: one round cannot do it.
    model = ScriptedModel(
        asks(("order_status", {"order_id": "o1"})),
        asks(("days_between", {"start": "2017-12-14", "end": "2017-12-22"})),
        says("It was 8 days late."),
    )
    run = run_agent("How late was o1?", TOOLS, post=model.post, temperature=0)
    assert run.answer == "It was 8 days late."
    assert len(run.steps) == 3 and len(model.bodies) == 3
    assert [[use.name for use in step.calls] for step in run.steps] == [
        ["order_status"],
        ["days_between"],
        [],
    ]
    assert run.steps[1].calls[0].result == "8"
    assert run.steps[2].text == "It was 8 days late."
    # Every request offers the tools with "auto": the model decides at every step.
    for body in model.bodies:
        assert body["tool_choice"] == "auto" and body["temperature"] == 0
        assert [t["function"]["name"] for t in body["tools"]] == ["order_status", "days_between"]


def test_every_request_carries_the_whole_conversation():
    model = ScriptedModel(
        asks(("order_status", {"order_id": "o1"})),
        asks(("days_between", {"start": "2017-12-14", "end": "2017-12-22"})),
        says("8 days."),
    )
    run = run_agent("How late was o1?", TOOLS, post=model.post, system="Use the tools.")
    roles = [[m["role"] for m in body["messages"]] for body in model.bodies]
    assert roles == [
        ["system", "user"],
        ["system", "user", "assistant", "tool"],
        ["system", "user", "assistant", "tool", "assistant", "tool"],
    ]
    # The model's message goes back exactly as it came, and the result names its call.
    second = model.bodies[1]["messages"]
    assert second[2]["tool_calls"][0]["id"] == "call_order_status_0"
    assert second[3]["tool_call_id"] == "call_order_status_0"
    assert run.messages[-1] == {"role": "assistant", "content": "8 days."}


def test_a_text_answer_at_once_is_one_step():
    model = ScriptedModel(says("Hello!"))
    run = run_agent("Hi", TOOLS, post=model.post)
    assert run.answer == "Hello!" and len(run.steps) == 1 and run.steps[0].calls == []


def test_parallel_calls_are_answered_in_their_order():
    model = ScriptedModel(
        asks(
            ("days_between", {"start": "2018-01-01", "end": "2018-03-01"}),
            ("days_between", {"start": "2018-03-01", "end": "2018-05-01"}),
        ),
        says("59 and 61 days."),
    )
    run = run_agent("Two spans?", TOOLS, post=model.post)
    tool_messages = [m for m in model.bodies[1]["messages"] if m["role"] == "tool"]
    assert [m["content"] for m in tool_messages] == ["59", "61"]
    assert len(run.steps) == 2 and len(run.steps[0].calls) == 2


def test_a_failed_call_goes_back_to_the_model_and_the_loop_goes_on():
    # Wrong arguments, then a tool that raises: both come back as error messages the model
    # can read, and the model corrects itself on the next step. Nothing crashes.
    model = ScriptedModel(
        asks(("days_between", {"start": "2017-12-14"})),
        asks(("order_status", {"order_id": "nope"})),
        asks(("days_between", {"start": "2017-12-14", "end": "2017-12-22"})),
        says("8 days."),
    )
    run = run_agent("How late?", TOOLS, post=model.post)
    first, second, third = (step.calls[0] for step in run.steps[:3])
    assert not first.ok and "missing argument 'end'" in first.result
    assert not second.ok and "order_status failed: KeyError" in second.result
    assert third.ok and third.result == "8"
    assert run.answer == "8 days."


def test_text_next_to_the_calls_is_kept_in_the_step():
    model = ScriptedModel(
        asks(("order_status", {"order_id": "o1"}), text="First I look the order up."),
        says("Delivered."),
    )
    run = run_agent("Where is o1?", TOOLS, post=model.post)
    assert run.steps[0].text == "First I look the order up."
    assert model.bodies[1]["messages"][1]["content"] == "First I look the order up."


def test_the_guard_stops_after_max_steps_without_an_answer():
    model = ScriptedModel(*[asks(("order_status", {"order_id": "o1"}))] * 3)
    run = run_agent("Loop forever", TOOLS, post=model.post, max_steps=3)
    assert run.answer is None
    assert len(run.steps) == 3 and len(model.bodies) == 3


def test_tokens_and_seconds_are_added_up():
    model = ScriptedModel(asks(("order_status", {"order_id": "o1"})), says("Delivered."))
    run = run_agent("Where is o1?", TOOLS, post=model.post)
    # The fake counts 100 prompt tokens per request number, plus 10 written: 110 + 210.
    assert [step.usage["total_tokens"] for step in run.steps] == [110, 210]
    assert run.tokens() == 320
    assert run.seconds() >= 0 and all(step.seconds >= 0 for step in run.steps)


def test_without_tools_it_is_a_plain_chat_request():
    model = ScriptedModel(says("Hi"))
    run = run_agent("Hi", [], post=model.post)
    assert "tools" not in model.bodies[0] and "tool_choice" not in model.bodies[0]
    assert run.answer == "Hi"


def test_the_fake_server_refuses_what_the_real_one_refuses():
    # A guard for the test itself: a tool message that answers no call must be refused.
    model = ScriptedModel(says("x"))
    with pytest.raises(PromptRejected):
        model.post(
            "/v1/chat/completions",
            {
                "messages": [
                    {"role": "user", "content": "Hi"},
                    {"role": "tool", "tool_call_id": "c", "content": "1"},
                ]
            },
        )


def test_an_empty_run_counts_zero():
    run = AgentRun(answer=None, steps=[Step(text=None)])
    assert run.tokens() == 0 and run.seconds() == 0
