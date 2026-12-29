"""Tests for the two designs of 'Think first or act first?', with a fake model.

Run:  uv run pytest labs/161-think-first-or-act-first/test_agents.py

No graphics card, no model and no database: a scripted fake model answers each request by
looking at what kind of request it is (a plan, one step of the executor, or the answer), and
the tools are small fakes. The tests check our code: the order of the steps, the retry and the
replanning, the switch that gives thinking to the planner only, the counting, and the
stand-in of small_model.py that replaces the planner by a saved plan.

Words used below:
    fake      a stand-in that behaves like the real thing in a fixed, simple way
    planner, executor, replanning: see agents.py
"""

import json
import sys
from pathlib import Path

LAB = Path(__file__).resolve().parent
sys.path.insert(0, str(LAB))

from agents import THINK_ON, fill, plan_and_execute, plan_and_fill, react
from question_set import Item, chain_question, date_spellings, is_right
from small_model import with_saved_plan

from orbit.agent.tools import ToolError, tool


@tool
def lookup(order_id: str) -> dict:
    """Look up an order.

    Args:
        order_id: the order's id
    """
    if order_id == "missing":
        return {}  # nothing found: an empty result
    return {"bought": "2018-01-01", "delivered": "2018-01-09"}


@tool
def count(start: str, end: str) -> int:
    """Count days.

    Args:
        start: the first date
        end: the second date
    """
    if " " in start:
        raise ToolError("Dates must be YYYY-MM-DD.")
    return 8


TOOLS = [lookup, count]


class Model:
    """A fake model server. plans: the plans to give, in order (a list of steps, or "cut" for a
    plan cut off at max_tokens); calls: the arguments to write for each executor request."""

    def __init__(self, plans, calls):
        self.plans, self.calls, self.seen = list(plans), list(calls), []

    def __call__(self, path, body):
        self.seen.append(body)
        usage = {"prompt_tokens": 10, "completion_tokens": 5, "total_tokens": 15}
        if body.get("response_format"):  # the planner
            plan = self.plans.pop(0)
            if body.get("chat_template_kwargs"):
                usage["completion_tokens_details"] = {"reasoning_tokens": 4}
            if plan == "cut":
                return reply({"role": "assistant", "content": '{"steps": ['}, usage, "length")
            return reply({"role": "assistant", "content": json.dumps({"steps": plan})}, usage)
        if isinstance(body.get("tool_choice"), dict):  # the executor: one named call
            name = body["tool_choice"]["function"]["name"]
            call = {"id": "call_1", "type": "function",
                    "function": {"name": name, "arguments": json.dumps(self.calls.pop(0))}}  # fmt: skip
            return reply({"role": "assistant", "content": None, "tool_calls": [call]}, usage)
        return reply({"role": "assistant", "content": "It took 8 days."}, usage)  # the answer


def reply(message, usage, finish="stop"):
    return {"choices": [{"message": message, "finish_reason": finish}], "usage": usage}


STEPS = [
    {"tool": "lookup", "task": "look up order a"},
    {"tool": "count", "task": "days from step 1's purchase to its delivery"},
]
GOOD_CALLS = [{"order_id": "a"}, {"start": "2018-01-01", "end": "2018-01-09"}]


def test_the_plan_runs_in_order_and_the_answer_sees_every_result():
    model = Model([STEPS], GOOD_CALLS)
    outcome = plan_and_execute("How long did order a take?", model, tools=TOOLS)
    assert outcome.path == ["lookup", "count"] and outcome.replans == 0
    assert outcome.answer == "It took 8 days."
    assert outcome.calls == 4 and outcome.tokens == 60  # plan, 2 steps, answer
    final = model.seen[-1]["messages"][1]["content"]
    assert "2018-01-09" in final and ": 8" in final


def test_a_failed_step_is_retried_once_with_the_error_before_any_replan():
    model = Model([STEPS], [{"order_id": "a"}, {"start": "2018-01-01 10:00", "end": "x"},
                            {"start": "2018-01-01", "end": "2018-01-09"}])  # fmt: skip
    outcome = plan_and_execute("How long?", model, tools=TOOLS)
    assert outcome.failed == 1 and outcome.replans == 0
    retry = model.seen[3]["messages"][1]["content"]
    assert "failed" in retry and "YYYY-MM-DD" in retry  # the error went back to the model


def test_an_empty_result_asks_the_planner_again_at_most_twice():
    again = [{"tool": "lookup", "task": "look up order missing"}]
    model = Model([again, again, again], [{"order_id": "missing"}] * 3)
    outcome = plan_and_execute("How long did order missing take?", model, tools=TOOLS)
    assert outcome.replans == 2 and len(outcome.plans) == 3
    assert outcome.path == ["lookup"] * 3
    assert "went wrong: the tool returned nothing" in model.seen[2]["messages"][1]["content"]


def test_no_tool_needed_means_plan_then_answer():
    model = Model([[]], [])
    outcome = plan_and_execute("Hello!", model, tools=TOOLS)
    assert outcome.calls == 2 and outcome.path == []
    assert "(no tool was needed)" in model.seen[-1]["messages"][1]["content"]


def test_a_plan_cut_off_is_no_plan():
    model = Model(["cut"], [])
    outcome = plan_and_execute("How long?", model, tools=TOOLS)
    assert outcome.plans == [None] and outcome.path == []
    assert "no plan" in model.seen[-1]["messages"][1]["content"]


def test_thinking_goes_to_the_planner_only():
    model = Model([STEPS], GOOD_CALLS)
    outcome = plan_and_execute("How long?", model, think_plan=True, tools=TOOLS, temperature=0)
    planner, *others = model.seen
    assert planner["chat_template_kwargs"] == THINK_ON and "temperature" not in planner
    assert planner["max_tokens"] == 4096  # the thinking counts against max_tokens
    assert all("chat_template_kwargs" not in body for body in others)
    assert all(body["temperature"] == 0 for body in others)
    assert outcome.thinking == 4 and outcome.roles["plan"]["thinking"] == 4


def test_the_plan_may_only_name_our_tools():
    model = Model([STEPS], GOOD_CALLS)
    plan_and_execute("How long?", model, tools=TOOLS)
    schema = model.seen[0]["response_format"]["json_schema"]["schema"]
    step = schema["properties"]["steps"]["items"]
    assert step["properties"]["tool"]["enum"] == ["lookup", "count"]
    assert model.seen[0]["tool_choice"] == "none"  # tools described, no call allowed


def test_react_asks_for_a_thought_and_can_think_on_every_request():
    def answer_at_once(path, body):
        seen.append(body)
        usage = {"total_tokens": 7}
        return reply({"role": "assistant", "content": "Hello!"}, usage)

    seen = []
    outcome = react("Hi", answer_at_once, thought=True, temperature=0)
    assert "Thought:" in seen[0]["messages"][0]["content"] and outcome.answer == "Hello!"
    seen.clear()
    react("Hi", answer_at_once, think=True, temperature=0)
    assert seen[0]["chat_template_kwargs"] == THINK_ON and "temperature" not in seen[0]


def test_the_chain_truth_and_the_check():
    from datetime import date

    text, truth = chain_question([("a" * 32, date(2018, 1, 1), date(2018, 1, 9)),
                                  ("b" * 32, date(2018, 2, 1), date(2018, 2, 4))])  # fmt: skip
    assert truth == ["2018-01-09", "2018-01-12"] and "a" * 32 in text
    item = Item("chain2-1", "hard", text, [date_spellings(truth[-1])], truth=truth)
    assert is_right("The final date is **January 12, 2018**.", item)
    assert not is_right("The final date is 2018-01-13.", item)


def test_fill_puts_earlier_results_into_the_arguments():
    results = [{"bought": "2018-01-01 10:21:00", "delivered": "2018-01-09 08:00:00"}, 8]
    assert fill("#E1.bought", results) == "2018-01-01"  # a timestamp becomes its date
    assert fill("#E2", results) == 8  # a whole placeholder keeps the number a number
    assert fill("#E2.days", results) == 8  # a plain value has no fields: the value itself
    assert fill("from #E1.delivered on", results) == "from 2018-01-09 on"
    assert fill("#E9", results) == "#E9"  # unknown: left for the tool's own check to report
    assert fill(5, results) == 5


def test_plan_and_fill_runs_the_plan_with_no_model_request_per_step():
    plan = [
        {"tool": "lookup", "arguments": {"order_id": "a"}},
        {"tool": "count", "arguments": {"start": "#E1.bought", "end": "#E1.delivered"}},
    ]
    model = Model([plan], [])
    outcome = plan_and_fill("How long did order a take?", model, tools=TOOLS)
    assert outcome.path == ["lookup", "count"] and outcome.failed == 0
    assert outcome.calls == 2  # the plan and the answer: the steps need no model
    assert ": 8" in model.seen[-1]["messages"][1]["content"]


def test_the_saved_plan_replaces_the_planner_and_the_rest_goes_to_the_model():
    model = Model([], GOOD_CALLS)  # no plan of its own: a planner request would fail
    routed = with_saved_plan(STEPS, model)
    outcome = plan_and_execute("How long did order a take?", routed, tools=TOOLS)
    assert outcome.path == ["lookup", "count"] and outcome.answer == "It took 8 days."
    assert len(model.seen) == 3  # two steps and the answer reached the model; the plan did not
    assert not any(body.get("response_format") for body in model.seen)


def test_a_replan_with_a_saved_plan_gets_the_rest_of_that_plan():
    model = Model([], [{"order_id": "missing"}, {"start": "2018-01-01", "end": "2018-01-09"}])
    saved = [{"tool": "lookup", "task": "look up order missing"}, STEPS[1]]
    outcome = plan_and_execute("How long?", with_saved_plan(saved, model), tools=TOOLS)
    assert outcome.replans == 1 and outcome.plans[1] == [STEPS[1]]  # the rest, from step 2
    assert outcome.path == ["lookup", "count"]
