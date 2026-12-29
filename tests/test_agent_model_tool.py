"""Tests for src/orbit/agent/model_tool.py: the late-delivery model as the agent's third tool.

Run:  uv run pytest tests/test_agent_model_tool.py

No GPU, no model, no database, no service: httpx.MockTransport plays the prediction service
(it answers the requests in its own code, without a network), a fake runner plays run_sql,
and a scripted model plays the language model server (checked the way the real server checks
a request).

Words used below:
    MockTransport  httpx's way to answer requests with a Python function instead of a server
    scripted model a fake model server that gives back prepared answers, one per request
"""

import json
from datetime import datetime

import httpx
import pytest

from orbit.agent.data_agent import (
    MAX_TOKENS,
    MAX_TOKENS_WITH_MODEL,
    SYSTEM,
    SYSTEM_WITH_MODEL,
    DataAgent,
    with_model,
)
from orbit.agent.failures import TOOL_RETRY, ToolFailure, resilient
from orbit.agent.model_tool import (
    HOW_TO_READ,
    ORDERS_TODAY,
    DeliveryService,
    PredictionTool,
    check_numbers,
    invalid_orders,
    order_requests,
    percent,
    shares_in,
)
from orbit.agent.tools import call_tool
from orbit.serving.llm_server import ChatRequest, check_tool_messages
from orbit.text_to_sql.safe_sql import LAYER_CONNECTION, SqlResult, failed

# ------------------------------------------------------------------ fakes

A, B, C = "a" * 32, "b" * 32, "c" * 32  # three orders of the day
GONE = "d" * 32  # a canceled order without items
STAMP = {"model": "late-delivery", "version": "1", "run_id": "3ae9f5ac3f4f4182"}
CHANCES = {A: 0.31234, B: 0.0812, C: 0.1555}


def fact_rows() -> list[tuple]:
    """The rows of FACTS_SQL for the day: B has two items (one without a weight)."""
    bought, promised = datetime(2018, 8, 21, 10, 35), datetime(2018, 9, 3)
    return [
        (A, "delivered", "20040", bought, promised, "65000", 350),
        (B, "delivered", "01310", bought, promised, "01310", 2500),
        (B, "delivered", "01310", bought, promised, "13000", None),
        (C, "shipped", "50030", bought, promised, "01310", 800),
    ]


class FakeRunner:
    """Plays run_sql: the facts of the day, or the status of orders without items."""

    def __init__(self, rows=None, down: bool = False):
        self.rows, self.down, self.sql = fact_rows() if rows is None else rows, down, []

    def __call__(self, sql: str, timeout_s: float = 15.0, limit: int = 1000) -> SqlResult:
        self.sql.append(sql)
        if self.down:
            return failed(sql, LAYER_CONNECTION, "connection refused")
        if sql.startswith("SELECT order_id, order_status"):
            rows = [(GONE, "canceled")] if GONE in sql else []
            return SqlResult(True, sql, ["order_id", "order_status"], rows, len(rows))
        rows = [row for row in self.rows if "IN (" not in sql or f"'{row[0]}'" in sql]
        return SqlResult(True, sql, ["order_id"], rows, len(rows))


def service(refuse: set | None = None, status: int = 200, seen: list | None = None):
    """A DeliveryService whose answers come from a function: CHANCES by order id; orders in
    `refuse` get a 422 like FastAPI's; any other `status` is returned as an error."""

    def answer(request: httpx.Request) -> httpx.Response:
        assert request.url.path == "/predict/batch"
        orders = json.loads(request.content)["orders"]
        if seen is not None:
            seen.append([one["order_id"] for one in orders])
        if status != 200:
            return httpx.Response(status, json={"detail": "busy"})
        bad = [n for n, one in enumerate(orders) if one["order_id"] in (refuse or set())]
        if bad:
            detail = [{"loc": ["body", "orders", n, "promised_date"], "msg": "too far"}
                      for n in bad]  # fmt: skip
            return httpx.Response(422, json={"detail": detail})
        predictions = [
            {"order_id": one["order_id"], "late_probability": CHANCES[one["order_id"]],
             "inputs": {"distance_km": 2271.7, "weight_kg": 0.35, "promised_days": 13.0},
             "notes": [], "model": STAMP}
            for one in orders
        ]  # fmt: skip
        return httpx.Response(200, json={"predictions": predictions})

    return DeliveryService("http://service.test", transport=httpx.MockTransport(answer))


def run(tool_object: PredictionTool, **arguments) -> tuple[bool, dict | str]:
    """Run the tool as the loop does (call_tool), and read its result."""
    tools = {"predict_late_delivery": tool_object.tool()}
    ok, text = call_tool("predict_late_delivery", json.dumps(arguments), tools)
    return ok, json.loads(text) if text.startswith("{") else text


# ------------------------------------------------------------------ the tool


def test_a_day_comes_back_from_the_highest_chance_with_the_stamp_and_the_limit():
    seen = []
    predicting = PredictionTool(service(seen=seen), FakeRunner())
    ok, result = run(predicting, bought_on="2018-08-21", top=2)
    assert ok
    assert result["model"] == "late-delivery version 1 (run 3ae9f5ac)"
    assert result["orders_scored"] == 3
    assert [one["order_id"] for one in result["riskiest_orders"]] == [A, C]  # top 2 only
    assert result["riskiest_orders"][0]["chance_late"] == "31.2%"
    assert result["riskiest_orders"][0]["promised_date"] == "2018-09-03"
    assert result["summary"].startswith("0 of 3 orders have a chance of being late above 50%")
    assert "business decision" in result["call_limit"]
    assert result["how_to_read"] == HOW_TO_READ
    # what the model was shown, for the check of the answer
    assert predicting.calls[-1].shown == {A: 0.31234, C: 0.1555}
    assert predicting.calls[-1].stamp == STAMP
    assert seen == [[A, B, C]]  # all three orders went to the service in ONE request


def test_the_request_is_built_from_the_database_not_from_the_model():
    requests = order_requests(fact_rows())
    assert requests[B] == {
        "order_id": B,
        "customer_zip": "01310",
        "purchase_time": "2018-08-21T10:35:00",
        "promised_date": "2018-09-03",
        "items": [{"seller_zip": "01310", "weight_g": 2500.0},
                  {"seller_zip": "13000", "weight_g": None}],  # an unknown weight stays null
    }  # fmt: skip


def test_order_ids_unknown_and_canceled_orders_are_named():
    predicting = PredictionTool(service(), FakeRunner())
    ok, result = run(predicting, order_ids=[B.upper(), GONE, "e" * 32])
    assert ok
    assert [one["order_id"] for one in result["orders"]] == [B]  # ids are read in lower case
    assert result["unknown_ids"] == ["e" * 32]
    assert result["not_scored"] == {GONE: "canceled or unavailable"}


def test_only_canceled_orders_is_not_found():
    ok, result = run(PredictionTool(service(), FakeRunner()), order_ids=[GONE])
    assert not ok and "Canceled or unavailable" in result["error"]


@pytest.mark.parametrize(
    ("arguments", "words"),
    [
        ({}, "either order_ids or bought_on"),
        ({"order_ids": [A], "bought_on": "2018-08-21"}, "either order_ids or bought_on"),
        ({"order_ids": ["3e734ad6"]}, "exactly 32 characters"),
        ({"bought_on": "yesterday"}, "is not a day"),
        ({"bought_on": "2018-08-21", "top": 50}, "it must be from 1 to 10"),
    ],
)
def test_wrong_arguments_say_how_to_fix_them(arguments, words):
    runner = FakeRunner()
    ok, result = run(PredictionTool(service(), runner), **arguments)
    assert not ok and words in result["error"]
    assert runner.sql == []  # nothing was looked up


def test_a_day_without_orders_points_to_todays_orders():
    ok, result = run(PredictionTool(service(), FakeRunner(rows=[])), bought_on="2018-09-01")
    assert not ok
    assert ORDERS_TODAY.isoformat() in result["error"]


def test_an_order_the_service_refuses_is_left_out_and_named():
    seen = []
    ok, result = run(PredictionTool(service(refuse={C}, seen=seen), FakeRunner()),
                     bought_on="2018-08-21")  # fmt: skip
    assert ok
    assert seen == [[A, B, C], [A, B]]  # refused, then sent again without C
    assert result["orders_scored"] == 2
    assert result["not_scored"] == {C: "promised_date: too far"}


def test_invalid_orders_reads_fastapis_422():
    body = {"detail": [{"loc": ["body", "orders", 1, "items", 0, "weight_g"], "msg": "bad"},
                       {"loc": ["body"], "msg": "other"}]}  # fmt: skip
    assert invalid_orders(body, 3) == {1: "items.0.weight_g: bad"}


def test_a_service_that_is_down_is_retried_then_unavailable():
    def refuse(request):
        raise httpx.ConnectError("connection refused", request=request)

    down = DeliveryService("http://service.test", transport=httpx.MockTransport(refuse))
    predicting = PredictionTool(down, FakeRunner())
    tool = resilient(predicting.tool(), retry=TOOL_RETRY, sleep=lambda seconds: None)
    ok, text = call_tool("predict_late_delivery", '{"bought_on": "2018-08-21"}', {tool.name: tool})
    assert not ok
    message = json.loads(text)["error"]
    assert "not available right now (3 attempts failed" in message
    assert "do not guess" in message
    assert [a.outcome for a in tool.function.attempts] == ["transient"] * 3
    assert predicting.calls[-1].shown == {} and not predicting.calls[-1].ok


def test_a_busy_service_and_a_database_that_does_not_answer_are_transient():
    busy = PredictionTool(service(status=503), FakeRunner())
    with pytest.raises(httpx.HTTPStatusError):
        busy.predict(bought_on="2018-08-21")
    no_database = PredictionTool(service(), FakeRunner(down=True))
    with pytest.raises(ToolFailure) as caught:
        no_database.predict(bought_on="2018-08-21")
    assert caught.value.kind == "transient"


# ------------------------------------------------------------------ the check of the answer


def test_shares_are_read_with_their_precision():
    assert shares_in("a 31.2% chance, 4 percent, 0.312, and 2018-09-03") == [
        (31.2, 1),
        (4.0, 0),
        (31.2, 1),
    ]
    assert percent(0.31234) == "31.2%"


def test_a_share_no_tool_gave_is_invented():
    tool_texts = ['{"call_limit": "the riskiest 5% of a day\'s orders"}']
    answer = "Order A has a 31.2% chance (about 31%, or 0.31); Leo calls 5%; B has 40%."
    check = check_numbers(answer, tool_texts, [0.31234, 0.0812])
    assert check.invented == ["40%"]
    assert check.traced == ["31.2%", "31%", "5%", "31%"]  # percentages first, then decimals
    # a share the user wrote in the question is not invented
    assert check_numbers("Yes, 40% is high.", [], [], "Is 40% high?").invented == []


# ------------------------------------------------------------------ the data agent with the model


class ScriptedModel:
    """Plays the model server: prepared messages in order; every body checked like the real
    server checks it."""

    def __init__(self, *messages):
        self.messages, self.bodies = list(messages), []

    def post(self, path: str, body: dict) -> dict:
        body = json.loads(json.dumps(body))
        request = ChatRequest.model_validate(body)
        check_tool_messages([m.model_dump(exclude_none=True) for m in request.messages])
        self.bodies.append(body)
        usage = {"prompt_tokens": 1000, "completion_tokens": 20, "total_tokens": 1020}
        message = self.messages.pop(0)
        return {"choices": [{"message": message, "finish_reason": "stop"}], "usage": usage}


def asks(name: str, **arguments) -> dict:
    call = {"id": f"call_{name}", "type": "function",
            "function": {"name": name, "arguments": json.dumps(arguments)}}  # fmt: skip
    return {"role": "assistant", "content": None, "tool_calls": [call]}


def says(text: str) -> dict:
    return {"role": "assistant", "content": text}


def test_the_agent_with_a_predictor_has_three_tools_and_records_the_chances():
    model = ScriptedModel(
        asks("predict_late_delivery", bought_on="2018-08-21", top=2),
        says("No order is probably late. The riskiest, order aaaaaaaa, has a 31.2% chance "
             "(late-delivery version 1); another has 55%."),
    )  # fmt: skip
    agent = DataAgent(model.post, lambda query: [], "sql", "", runner=FakeRunner(),
                      predictor=service())  # fmt: skip
    done = agent.ask("Which of today's orders will probably arrive late?")
    first = model.bodies[0]
    assert [t["function"]["name"] for t in first["tools"]] == [
        "search_handbook",
        "query_database",
        "predict_late_delivery",
    ]
    assert first["max_tokens"] == MAX_TOKENS_WITH_MODEL
    system = first["messages"][0]["content"]
    assert "with three tools." in system and "2018-08-21" in system
    assert "never guess a chance" in system
    assert done.probabilities() == {A: 0.31234, C: 0.1555}
    assert done.numbers.traced == ["31.2%"]
    assert done.numbers.invented == ["55%"]  # caught by code


def test_without_a_predictor_nothing_changes():
    model = ScriptedModel(says("Hello."))
    agent = DataAgent(model.post, lambda query: [], "sql", "", runner=FakeRunner())
    agent.ask("Hi")
    body = model.bodies[0]
    assert [t["function"]["name"] for t in body["tools"]] == ["search_handbook", "query_database"]
    assert body["max_tokens"] == MAX_TOKENS
    assert "with two tools." in body["messages"][0]["content"]
    assert "predict_late_delivery" not in body["messages"][0]["content"]


def test_the_model_prompt_is_made_from_the_two_tool_prompt():
    assert SYSTEM_WITH_MODEL == with_model(SYSTEM)
    assert SYSTEM_WITH_MODEL.startswith(SYSTEM.split(" with two tools.")[0])
    with pytest.raises(ValueError):
        with_model("a prompt without the marks")
