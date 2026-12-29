"""Tests of the workflow's fixed steps: no model, no database, no graphics card.

Run them from the project folder:

    uv run pytest labs/157-workflow-or-agent/test_workflow.py

What they show: every step that our code decides can be tested like ordinary code. A fake
model (`Scripted`) answers with prepared texts, a fake order lookup returns a prepared row, and
the tests check the route, the date arithmetic, the gate and the counts. The agent's steps
cannot be tested this way: they are chosen by the model, so only a run with the model shows
them ('Workflow or agent?').
"""

import json

from workflow import (
    LATE_RULES,
    answer_by_workflow,
    check_route,
    order_facts,
    route_by_model,
    route_by_rules,
)

LATE_ORDER = "001c85b5f68d2be0cb0797afc9e8ce9a"
ROW = {  # the real row of this order, written out: promised 2017-12-14, delivered 2017-12-22
    "status": "delivered",
    "bought": "2017-11-24 19:19:18",
    "promised": "2017-12-14 00:00:00",
    "delivered": "2017-12-22 18:37:40",
}


class Scripted:
    """A fake model server: answers each request with the next prepared text, and keeps the
    requests so a test can look at what was sent."""

    def __init__(self, *texts: str):
        self.texts, self.requests = list(texts), []

    def __call__(self, path: str, body: dict) -> dict:
        self.requests.append(body)
        content = self.texts.pop(0)
        return {"choices": [{"message": {"content": content}}], "usage": {"total_tokens": 100}}


def no_search(query: str) -> dict:
    raise AssertionError("the late path must not search the handbook")


def test_rules_route_by_ids_and_words():
    assert route_by_rules(f"Was order {LATE_ORDER} late?") == "late"
    assert route_by_rules(f"Where is my order {LATE_ORDER}?") == "order"
    assert route_by_rules(f"Orders {LATE_ORDER} and {'0' * 32}: which was later?") == "other"
    assert route_by_rules("How long is an Orbit gift card valid?") == "handbook"
    assert route_by_rules("What is 25% of 240?") == "none"


def test_days_late_are_computed_by_code():
    assert order_facts(LATE_ORDER, ROW)[1] == 8
    on_time = ROW | {"delivered": "2017-12-14 21:32:13"}  # late in the evening of the promised day
    assert order_facts(LATE_ORDER, on_time)[1] == 0
    assert "on time" in order_facts(LATE_ORDER, on_time)[0]
    early = ROW | {"delivered": "2017-12-05 10:00:00"}
    assert order_facts(LATE_ORDER, early)[1] == -9
    assert order_facts(LATE_ORDER, ROW | {"delivered": None})[1] is None


def test_late_path_sends_facts_and_handbook_rules():
    model = Scripted("It was 8 days late: Orbit Credit plus a R$ 20 discount code.")
    outcome = answer_by_workflow(
        f"Was order {LATE_ORDER} late?", model, {"temperature": 0}, router="rules",
        lookup=lambda order_id: ROW, search=no_search,
    )  # fmt: skip
    assert outcome.path == ["route:late", "order_status", "answer"]
    assert outcome.calls == 1 and outcome.tokens == 100  # the rules router costs no model call
    prompt = model.requests[0]["messages"][1]["content"]
    assert "the order was 8 days late" in prompt  # the number comes from code
    assert "More than 10 days" in prompt  # the rules come from the handbook


def test_the_gate_gives_one_more_try_when_the_days_are_missing():
    model = Scripted("Sorry for the delay!", "Your order was 8 days late.")
    outcome = answer_by_workflow(
        f"Was order {LATE_ORDER} late?", model, {}, router="rules", lookup=lambda order_id: ROW
    )
    assert outcome.path == ["route:late", "order_status", "answer", "gate failed: answer again"]
    assert outcome.answer == "Your order was 8 days late."
    assert "must say that the order was 8 days late" in model.requests[1]["messages"][1]["content"]


def test_unknown_order_is_answered_without_the_model():
    model = Scripted()  # no text prepared: any model call would fail
    outcome = answer_by_workflow(
        f"Where is my order {LATE_ORDER}?", model, {}, router="rules",
        lookup=lambda order_id: {"error": "No order"},
    )  # fmt: skip
    assert outcome.calls == 0 and "could not find" in outcome.answer


def test_the_plain_workflow_refuses_what_fits_no_path():
    model = Scripted()
    outcome = answer_by_workflow(f"Orders {LATE_ORDER} and {'0' * 32}?", model, {}, router="rules")
    assert outcome.path == ["route:other", "refuse"] and outcome.calls == 0


def test_model_router_reads_the_form_and_falls_back_to_other():
    assert route_by_model("Hi", Scripted(json.dumps({"route": "none"})), {}) == "none"
    assert route_by_model("Hi", Scripted('{"route": "nowhere"}'), {}) == "other"
    assert route_by_model("Hi", Scripted('{"route": "han'), {}) == "other"  # cut off


def test_late_rules_are_read_from_the_handbook():
    assert "R$ 20" in LATE_RULES and "23:59" in LATE_RULES
    assert "Delivery attempts" not in LATE_RULES  # only the two sections the path needs


def test_code_checks_the_routers_choice():
    # The model router sent a rule question with no order id to "late": code sends it to the
    # handbook instead, before the late path could fail to find an id.
    assert (
        check_route("late", "My food delivery came late. When do I get the fee back?") == "handbook"
    )
    assert check_route("order", f"Orders {LATE_ORDER} and {'0' * 32}?") == "other"
    assert check_route("late", f"Was order {LATE_ORDER} late?") == "late"
