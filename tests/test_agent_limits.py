"""Tests for src/orbit/agent/limits.py and the limits in loop.py: knowing when to stop.

Run:  uv run pytest tests/test_agent_limits.py

No GPU, no model, no database, no waiting: a fake `post` plays the model server with prepared
("scripted") answers, and a fake clock moves forward by a fixed number of seconds whenever it
is read, so that a time limit can be tested in a millisecond.

Words used below:
    stop reason     why a run ended: "answer", or a limit such as "step_limit"
    loop detection  noticing the same call again, two calls in turn, or steps with nothing new
    partial answer  what the user gets when the run stops without a final answer
"""

import json

import pytest

from orbit.agent.limits import (
    NOT_RUN,
    STOP_REASONS,
    WRAP_UP,
    Limits,
    call_key,
    cost,
    is_empty,
    partial_answer,
    trim_repetition,
)
from orbit.agent.loop import run_agent
from orbit.agent.tools import tool
from orbit.serving.llm_server import ChatRequest, check_tool_messages

# ------------------------------------------------------------------ fake tools


@tool
def refund_status(order_id: str) -> dict:
    """Check whether the refund of an order has been paid out.

    Args:
        order_id: the order's id
    """
    return {"status": "pending", "message": "Still processing. Call refund_status again."}


@tool
def search_tickets(query: str, page: int = 1) -> dict:
    """Search the support tickets. Results come in pages.

    Args:
        query: a few words to look for
        page: which page of results
    """
    return {"results": [], "page": page, "more_pages": True}


@tool
def seller_state(order_id: str) -> dict:
    """The state of the seller of an order.

    Args:
        order_id: the order's id
    """
    return {"seller_state": "SP"}


TOOLS = [refund_status, search_tickets, seller_state]

# ------------------------------------------------------------------ a fake model and a fake clock


class FakeClock:
    """A clock that stands still until someone moves it (the fake model moves it)."""

    def __init__(self):
        self.now = 0.0

    def __call__(self) -> float:
        return self.now


class ScriptedModel:
    """Plays the model server: gives back the prepared messages in order, keeps every body,
    and checks each body the way the real server does (ChatRequest, check_tool_messages).
    A prepared message may carry "finish_reason" (default: "tool_calls" or "stop"). With a
    fake clock, every request moves it forward by `seconds`: a request that takes time."""

    def __init__(self, *messages, clock: FakeClock | None = None, seconds: float = 0.0):
        self.messages = list(messages)
        self.bodies = []
        self.clock, self.seconds = clock, seconds  # each request moves the clock this much

    def post(self, path: str, body: dict) -> dict:
        assert path == "/v1/chat/completions"
        body = json.loads(json.dumps(body))
        request = ChatRequest.model_validate(body)
        check_tool_messages([m.model_dump(exclude_none=True) for m in request.messages])
        self.bodies.append(body)
        if self.clock is not None:
            self.clock.now += self.seconds
        message = dict(self.messages.pop(0))
        finish = message.pop("finish_reason", "tool_calls" if "tool_calls" in message else "stop")
        usage = {"prompt_tokens": 100 * len(self.bodies), "completion_tokens": 10}
        usage["total_tokens"] = usage["prompt_tokens"] + 10
        return {"choices": [{"message": message, "finish_reason": finish}], "usage": usage}


def asks(*calls: tuple[str, dict]) -> dict:
    """An assistant message that asks for the given calls: (tool name, arguments)."""
    tool_calls = [
        {
            "id": f"call_{n}_{abs(hash(json.dumps(arguments))) % 10_000}",
            "type": "function",
            "function": {"name": name, "arguments": json.dumps(arguments)},
        }
        for n, (name, arguments) in enumerate(calls)
    ]
    return {"role": "assistant", "content": None, "tool_calls": tool_calls}


def says(text: str, finish_reason: str = "stop") -> dict:
    """An assistant message with text and no calls."""
    return {"role": "assistant", "content": text, "finish_reason": finish_reason}


REFUND = ("refund_status", {"order_id": "o1"})

# ------------------------------------------------------------------ old calls behave as before


def test_without_limits_the_old_guard_is_all_and_the_reason_is_recorded():
    model = ScriptedModel(*[asks(REFUND)] * 5)
    run = run_agent("Paid?", TOOLS, post=model.post, max_steps=5)
    # No loop detection without limits: the same call runs five times, as in the old loop.
    assert run.answer is None and len(run.steps) == 5 and len(model.bodies) == 5
    assert run.stop_reason == "step_limit" and run.stop_detail == "5 of 5 steps used"
    assert run.partial.startswith("I could not finish this question")
    assert run.reply() == run.partial


def test_a_final_answer_has_the_reason_answer():
    model = ScriptedModel(says("Hello!"))
    run = run_agent("Hi", TOOLS, post=model.post)
    assert run.answer == "Hello!" and run.stop_reason == "answer" and run.partial is None
    assert run.reply() == "Hello!"


def test_without_limits_an_error_of_the_server_still_raises():
    def broken(path, body):
        raise TimeoutError("read timed out")

    with pytest.raises(TimeoutError):
        run_agent("Hi", TOOLS, post=broken)


# ------------------------------------------------------------------ loop detection


def test_the_same_call_a_third_time_stops_the_run_before_it_runs():
    model = ScriptedModel(*[asks(REFUND)] * 5)
    run = run_agent("Paid?", TOOLS, post=model.post, limits=Limits())
    assert run.stop_reason == "repeated_call" and len(run.steps) == 3
    assert "3rd time" in run.stop_detail
    first, second, third = (step.calls[0] for step in run.steps)
    assert first.ok and second.ok
    assert not third.ok and third.result == NOT_RUN.format(reason="repeated_call")
    # The call that was not run still has its tool message: the conversation stays valid.
    assert run.messages[-1]["role"] == "tool"
    assert '"status": "pending"' in run.partial  # what was found is in the partial answer


def test_the_same_arguments_in_another_order_are_the_same_call():
    assert call_key("f", '{"b": 1, "a": 2}') == call_key("f", '{"a":2,"b":1}')
    assert call_key("f", "not json") == "f(not json)"


def test_two_calls_in_turn_are_a_ping_pong():
    a, b = REFUND, ("seller_state", {"order_id": "o1"})
    model = ScriptedModel(asks(a), asks(b), asks(a), asks(b), asks(a))
    run = run_agent("Rule?", TOOLS, post=model.post, limits=Limits(max_idle_steps=None))
    assert run.stop_reason == "ping_pong" and len(run.steps) == 4
    assert not run.steps[3].calls[0].ok  # the fourth step's call was not run


def test_steps_with_only_empty_results_are_no_progress():
    # A different page each time, so no call repeats; but every page is empty.
    pages = [asks(("search_tickets", {"query": "late", "page": n})) for n in range(1, 9)]
    model = ScriptedModel(*pages)
    run = run_agent("Complaints?", TOOLS, post=model.post, limits=Limits())
    assert run.stop_reason == "no_progress" and len(run.steps) == 3
    assert "None of my lookups found anything useful" in run.partial


def test_a_new_result_resets_the_count_of_idle_steps():
    model = ScriptedModel(
        asks(("search_tickets", {"query": "a"})),
        asks(("search_tickets", {"query": "b"})),
        asks(("seller_state", {"order_id": "o1"})),  # something new
        asks(("search_tickets", {"query": "c"})),
        says("SP."),
    )
    run = run_agent("?", TOOLS, post=model.post, limits=Limits())
    assert run.stop_reason == "answer" and run.answer == "SP."


def test_empty_results():
    assert is_empty('{"results": [], "page": 2, "more_pages": true}')
    assert is_empty("[]") and is_empty("") and is_empty("null") and is_empty("{}")
    assert not is_empty('{"results": [1]}') and not is_empty("8") and not is_empty("pending")


# ------------------------------------------------------------------ time and budget


def test_the_time_limit_stops_before_a_step_that_would_cross_it():
    # Every request takes 10 s on the fake clock; the tools take no time.
    clock = FakeClock()
    pages = [asks(("search_tickets", {"query": str(n)})) for n in range(9)]
    model = ScriptedModel(*pages, clock=clock, seconds=10)
    limits = Limits(max_seconds=25, clock=clock, max_idle_steps=None)
    run = run_agent("?", TOOLS, post=model.post, limits=limits)
    # After 2 steps, 20 s are used; a third step of about 10 s would end at 30 s > 25 s.
    assert run.stop_reason == "time_limit" and len(run.steps) == 2
    assert (
        run.stop_detail == "20.0 s used, the next step needs about 10.0 s more, the limit is 25 s"
    )
    assert [step.seconds for step in run.steps] == [10, 10]


def test_the_token_budget_counts_the_next_step_before_sending_it():
    # The fake model reads 100 × (request number) tokens and writes 10: 110, 210, 310, ...
    model = ScriptedModel(*[asks(("search_tickets", {"query": str(n)})) for n in range(9)])
    run = run_agent(
        "?", TOOLS, post=model.post, limits=Limits(token_budget=500, max_idle_steps=None)
    )
    # After 2 steps: 320 spent; the next reads at least 210 + 10 = 220; 540 > 500: stop.
    assert run.stop_reason == "budget" and len(run.steps) == 2 and run.tokens() == 320
    assert "320 tokens used" in run.stop_detail


def test_the_money_budget_at_assumed_prices():
    model = ScriptedModel(*[asks(("search_tickets", {"query": str(n)})) for n in range(9)])
    # 1,000,000 tokens would cost $0.50 read and $2.00 written; the budget is a tiny $0.0004.
    run = run_agent(
        "?", TOOLS, post=model.post, limits=Limits(money_budget=0.0004, max_idle_steps=None)
    )
    assert run.stop_reason == "budget" and "ASSUMED" in run.stop_detail
    assert run.cost() <= 0.0004
    assert run.cost() == pytest.approx(cost([step.usage for step in run.steps]))


def test_cost_reads_prompt_and_completion_at_their_prices():
    usages = [{"prompt_tokens": 1_000_000, "completion_tokens": 500_000}]
    assert cost(usages) == pytest.approx(0.50 + 1.00)
    assert cost(usages, {"prompt": 1.0, "completion": 1.0}) == pytest.approx(1.5)


# ------------------------------------------------------------------ cut off, errors, wrap-up

TOUCHDOWNS = "Let me calculate the days between these dates." + "\n touchdowns\n" * 150


def test_an_answer_cut_at_max_tokens_is_not_a_final_answer_with_limits():
    model = ScriptedModel(says(TOUCHDOWNS, finish_reason="length"))
    run = run_agent("How late?", TOOLS, post=model.post, limits=Limits())
    assert run.answer is None and run.stop_reason == "cut_off"
    assert "touchdowns" not in run.partial and "cut off" in run.partial
    assert run.partial.startswith("Let me calculate the days between these dates.")


def test_without_limits_a_cut_answer_is_kept_but_marked():
    model = ScriptedModel(says(TOUCHDOWNS, finish_reason="length"))
    run = run_agent("How late?", TOOLS, post=model.post)
    assert run.answer == TOUCHDOWNS and run.stop_reason == "cut_off"


def test_a_broken_call_cut_at_max_tokens_is_not_shown_to_the_user():
    broken = (
        '<tool_call>\n{"name": "search_tickets", "arguments": {"query": "a and b' + " and c" * 80
    )
    model = ScriptedModel(asks(REFUND), says(broken, finish_reason="length"))
    run = run_agent("Paid?", TOOLS, post=model.post, limits=Limits())
    assert run.stop_reason == "cut_off" and "<tool_call>" not in run.partial
    assert run.partial.startswith("I could not finish") and "pending" in run.partial


def test_a_timeout_of_the_model_server_becomes_a_stop_reason():
    def slow(path, body):
        raise TimeoutError("read timed out")

    run = run_agent("Hi", TOOLS, post=slow, limits=Limits())
    assert run.stop_reason == "model_error" and "TimeoutError" in run.stop_detail
    assert run.answer is None and run.reply().startswith("I could not finish")


def test_the_wrap_up_asks_once_more_without_tools():
    model = ScriptedModel(
        asks(REFUND), says("The refund is still pending; I could not see it paid.")
    )
    run = run_agent("Paid?", TOOLS, post=model.post, limits=Limits(max_steps=1, wrap_up=True))
    assert run.stop_reason == "step_limit" and run.answer is None
    last = model.bodies[-1]
    assert last["tool_choice"] == "none" and last["max_tokens"] == 400
    assert last["messages"][-1] == {"role": "user", "content": WRAP_UP}
    assert run.partial.startswith("The refund is still pending") and "stopped early" in run.partial
    assert run.tokens() == 110 + 210  # the wrap-up request is counted


def test_a_wrap_up_that_degenerates_falls_back_to_our_own_summary():
    model = ScriptedModel(asks(REFUND), says(TOUCHDOWNS, finish_reason="length"))
    run = run_agent("Paid?", TOOLS, post=model.post, limits=Limits(max_steps=1, wrap_up=True))
    assert run.wrap_up is not None and run.wrap_up.finish_reason == "length"
    assert run.partial.startswith("I could not finish") and "touchdowns" not in run.partial


def test_trim_repetition():
    text, cut = trim_repetition(TOUCHDOWNS)
    assert cut and text == "Let me calculate the days between these dates."
    text, cut = trim_repetition("It was 8 days late. " + "I am sorry about that. " * 6)
    assert cut and text == "It was 8 days late."
    normal = "The order was promised for 2017-12-14 and delivered on 2017-12-22: 8 days late."
    assert trim_repetition(normal) == (normal, False)


def test_every_reason_has_words_for_the_user():
    for reason in STOP_REASONS:
        assert partial_answer("Q?", reason, "detail", []).startswith("I could not finish")
