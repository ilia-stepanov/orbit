"""Tests for src/orbit/agent/tools.py: functions as tools, running tool calls, one round.

Run:  uv run pytest tests/test_agent_tools.py

No GPU, no model, no server: a fake `post` function plays the model server and answers with
the shapes of OpenAI's API. The schema that @tool reads from a function is compared with the
one that Transformers' get_json_schema() writes for the same function (the reference).

Words used below:
    tool        a Python function with a description that the model can read
    tool call   the model's request to run a tool: a name and arguments as JSON text
    schema      the JSON description of a tool's arguments: names, types, meanings
"""

import json
from typing import Literal

import pytest
from transformers.utils import get_json_schema

from orbit.agent.tools import (
    Tool,
    ask_with_tools,
    call_tool,
    check_arguments,
    json_type,
    run_tool_call,
    tool,
)


def days_between(start: str, end: str) -> int:
    """Count the days from one date to another.

    Args:
        start: the first date, as YYYY-MM-DD
        end: the second date, as YYYY-MM-DD
    """
    from datetime import date

    return (date.fromisoformat(end) - date.fromisoformat(start)).days


def find_orders(
    status: Literal["delivered", "shipped", "canceled"],
    limit: int = 10,
    min_price: float = 0.0,
    states: list[str] | None = None,
    with_reviews: bool = False,
) -> list:
    """Find orders with a given status.

    Only orders of the shop, not rides.

    Args:
        status: the status of the orders, as the shop writes it
        limit: the most orders to give back,
            counted from the newest
        min_price: the lowest price, in reais
        states: two-letter codes of Brazilian states, such as SP
        with_reviews: only orders that have a review
    """
    return []


DAYS = tool(days_between)
TOOLS = {DAYS.name: DAYS}


# ------------------------------------------------------------------ a function as a tool


@pytest.mark.parametrize("function", [days_between, find_orders])
def test_the_schema_matches_transformers(function):
    reference = get_json_schema(function)["function"]
    ours = tool(function).spec()["function"]
    assert ours["name"] == reference["name"]
    assert ours["description"] == reference["description"]
    # Transformers writes "str | None" as {"type": "array", ..., "nullable": true}; we write
    # the JSON schema form {"type": ["array", "null"]}. Every other field is the same.
    if function is find_orders:
        assert reference["parameters"]["properties"]["states"].pop("nullable") is True
        states = ours["parameters"]["properties"]["states"]
        assert states["type"] == ["array", "null"]
        states["type"] = "array"  # now the two forms say the same
    assert ours["parameters"] == reference["parameters"]


def test_spec_has_the_shape_of_a_request_tool():
    assert DAYS.spec()["type"] == "function"
    assert DAYS.spec()["function"]["parameters"]["required"] == ["start", "end"]


def test_json_types():
    assert json_type(int) == {"type": "integer"}
    assert json_type(str | None) == {"type": ["string", "null"]}
    assert json_type(Literal["a", "b"]) == {"type": "string", "enum": ["a", "b"]}
    with pytest.raises(TypeError):
        json_type(Tool)  # a class of our own has no simple JSON form


def test_a_function_without_type_hints_is_refused():
    def no_hints(x):
        """Nothing."""

    with pytest.raises(TypeError):
        tool(no_hints)


# ------------------------------------------------------------------ checking and running


def test_check_arguments_lists_every_problem():
    schema = tool(find_orders).parameters
    assert check_arguments({"status": "shipped", "limit": 3}, schema) == []
    problems = check_arguments({"limit": True, "color": "red", "status": "lost"}, schema)
    assert "missing argument 'status'" not in problems  # status is there, with a bad value
    assert any("'status' should be one of" in p for p in problems)
    assert any("'limit' should be a integer" in p for p in problems)  # True is not a number
    assert "unknown argument 'color'" in problems
    assert check_arguments({}, schema) == ["missing argument 'status'"]


def test_a_good_call_runs_the_function():
    assert call_tool("days_between", '{"start": "2018-03-01", "end": "2018-08-15"}', TOOLS) == (
        True,
        "167",
    )


@pytest.mark.parametrize(
    ("name", "arguments", "says"),
    [
        ("teleport", "{}", "There is no tool 'teleport'"),
        ("days_between", '{"start": "2018-03-01"', "not valid JSON"),
        ("days_between", "[1, 2]", "must be a JSON object"),
        ("days_between", '{"start": "2018-03-01"}', "missing argument 'end'"),
        ("days_between", '{"start": "2018-03-01", "end": "soon"}', "days_between failed"),
    ],
)
def test_every_failure_becomes_an_error_message(name, arguments, says):
    ok, content = call_tool(name, arguments, TOOLS)
    assert ok is False
    assert says in json.loads(content)["error"]


def test_run_tool_call_makes_the_tool_message():
    call = {
        "id": "call_7",
        "type": "function",
        "function": {
            "name": "days_between",
            "arguments": '{"start": "2018-01-01", "end": "2018-03-01"}',
        },
    }
    assert run_tool_call(call, TOOLS) == {"role": "tool", "tool_call_id": "call_7", "content": "59"}


# ------------------------------------------------------------------ one round, fake server


class FakeServer:
    """Plays the model server: gives back the prepared answers in order, keeps every body."""

    def __init__(self, *messages):
        self.messages = list(messages)
        self.bodies = []

    def post(self, path: str, body: dict) -> dict:
        assert path == "/v1/chat/completions"
        self.bodies.append(json.loads(json.dumps(body)))  # a copy, as sent at this moment
        usage = {"prompt_tokens": 100, "completion_tokens": 10, "total_tokens": 110}
        return {"choices": [{"message": self.messages.pop(0)}], "usage": usage}


def calling(*arguments: str) -> dict:
    """An assistant message that asks for days_between once per arguments text."""
    calls = [
        {
            "id": f"call_{n}",
            "type": "function",
            "function": {"name": "days_between", "arguments": a},
        }
        for n, a in enumerate(arguments)
    ]
    return {"role": "assistant", "content": None, "tool_calls": calls}


def test_a_round_with_one_call():
    server = FakeServer(
        calling('{"start": "2018-03-01", "end": "2018-08-15"}'),
        {"role": "assistant", "content": "167 days."},
    )
    result = ask_with_tools("How many days?", [DAYS], post=server.post, temperature=0)
    assert result.answer == "167 days."
    assert [(c.name, c.ok, c.result) for c in result.calls] == [("days_between", True, "167")]
    first, second = server.bodies
    assert first["tool_choice"] == "auto" and first["tools"] == [DAYS.spec()]
    assert first["temperature"] == 0
    # The second request carries everything: question, the model's call, the result...
    assert [m["role"] for m in second["messages"]] == ["user", "assistant", "tool"]
    assert second["messages"][2] == {"role": "tool", "tool_call_id": "call_0", "content": "167"}
    # ...and must be answered in text: one round only.
    assert second["tool_choice"] == "none"
    assert len(result.seconds) == len(result.usage) == 2


def test_two_calls_are_answered_in_their_order():
    server = FakeServer(
        calling(
            '{"start": "2018-01-01", "end": "2018-03-01"}',
            '{"start": "2018-03-01", "end": "2018-05-01"}',
        ),
        {"role": "assistant", "content": "59 and 61 days."},
    )
    result = ask_with_tools("Two spans?", [DAYS], post=server.post)
    tool_messages = [m for m in server.bodies[1]["messages"] if m["role"] == "tool"]
    assert [(m["tool_call_id"], m["content"]) for m in tool_messages] == [
        ("call_0", "59"),
        ("call_1", "61"),
    ]
    assert result.answer == "59 and 61 days."


def test_a_text_answer_ends_the_round_at_once():
    server = FakeServer({"role": "assistant", "content": "Hello!"})
    result = ask_with_tools("Hi", [DAYS], post=server.post, system="Be brief.")
    assert result.answer == "Hello!" and result.calls == [] and len(server.bodies) == 1
    assert server.bodies[0]["messages"][0] == {"role": "system", "content": "Be brief."}


def test_a_bad_call_is_answered_with_an_error_not_a_crash():
    server = FakeServer(
        calling('{"start": "2018-03-01"}'), {"role": "assistant", "content": "Sorry."}
    )
    result = ask_with_tools("How many days?", [DAYS], post=server.post)
    assert result.calls[0].ok is False
    assert "missing argument 'end'" in result.calls[0].result


def test_without_tools_it_is_a_plain_chat_request():
    server = FakeServer({"role": "assistant", "content": "Hi"})
    ask_with_tools("Hi", [], post=server.post)
    assert "tools" not in server.bodies[0] and "tool_choice" not in server.bodies[0]
