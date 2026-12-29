"""Tests for src/orbit/agent/data_agent.py: the data agent with the handbook and the database.

Run:  uv run pytest tests/test_agent_data_agent.py

No GPU, no model, no database: a fake `post` plays the model server (scripted answers,
checked the way the real server checks a request), a fake search returns made-up chunks, and
a fake runner plays run_sql. Its check is the REAL check_sql of 'A safe SQL tool', so a query
that would write is refused exactly as in the product.

Words used below:
    scripted model  a fake model server that gives back prepared answers, one per request
    chunk, label    a piece of a handbook page, and its name "page § section"
    citation        a [label] after a sentence of the answer
"""

import json

import pytest

from orbit.agent.data_agent import (
    DataAgent,
    Meter,
    default_limits,
    period_notes,
    sql_failure,
    would_write,
)
from orbit.agent.failures import ToolFailure
from orbit.retrieval.chunking import Chunk
from orbit.retrieval.store import Hit
from orbit.serving.llm_server import ChatRequest, check_tool_messages
from orbit.text_to_sql.safe_sql import SqlResult, check_sql, failed

# ------------------------------------------------------------------ fakes


class ScriptedModel:
    """Plays the model server: the prepared messages in order; every body is kept and checked
    as the real server checks it (ChatRequest, check_tool_messages)."""

    def __init__(self, *messages):
        self.messages, self.bodies = list(messages), []

    def post(self, path: str, body: dict) -> dict:
        assert path == "/v1/chat/completions"
        body = json.loads(json.dumps(body))
        request = ChatRequest.model_validate(body)
        check_tool_messages([m.model_dump(exclude_none=True) for m in request.messages])
        self.bodies.append(body)
        message = self.messages.pop(0)
        if isinstance(message, str):  # a plain reply of the text-to-SQL pipeline
            message = {"role": "assistant", "content": message}
        usage = {"prompt_tokens": 1000, "completion_tokens": 20, "total_tokens": 1020}
        return {"choices": [{"message": message, "finish_reason": "stop"}], "usage": usage}


def asks(name: str, **arguments) -> dict:
    """An assistant message that calls one tool."""
    call = {"id": f"call_{name}", "type": "function",
            "function": {"name": name, "arguments": json.dumps(arguments)}}  # fmt: skip
    return {"role": "assistant", "content": None, "tool_calls": [call]}


def says(text: str) -> dict:
    """A final answer."""
    return {"role": "assistant", "content": text}


def chunk(page: str, heading: str, text: str, position: int = 0) -> Hit:
    """A made-up search result."""
    title = page.removesuffix(".md").replace("-", " ").capitalize()
    piece = Chunk(page, title, (title, heading), position, 0, len(text), text, 20)
    return Hit(chunk=piece, score=0.9, rank=1)


PROMISE = chunk("delivery-and-late-deliveries.md", "What counts as late",
                "An order is late when it is delivered after its estimated delivery date.")  # fmt: skip


def fake_search(query: str) -> list[Hit]:
    return [PROMISE]


class FakeDatabase:
    """Plays run_sql: the real check first (layer 1), then a fixed table for any query."""

    def __init__(self, error: str = "", error_if: str = ""):
        self.ran, self.error, self.error_if = [], error, error_if

    def run(self, sql, timeout_s=15.0, limit=200, conn=None) -> SqlResult:
        checked = check_sql(sql)
        if not checked.ok:
            return failed(sql, "check", checked.reason)
        self.ran.append(checked.sql)
        if self.error and self.error_if in checked.sql:
            return failed(checked.sql, "database error", self.error)
        return SqlResult(True, checked.sql, ["delivered", "late"], [(8314, 553)], 1)


def agent(model, database, db_tool="sql", **extra) -> DataAgent:
    return DataAgent(model.post, fake_search, db_tool, "orders(order_id text, ...)",
                     runner=database.run, **extra)  # fmt: skip


# ------------------------------------------------------------------ both tools, one question


def test_a_question_that_needs_both_tools():
    model = ScriptedModel(
        asks("search_handbook", query="late delivery"),
        asks("query_database", sql="SELECT count(*) AS delivered FROM orders"),
        says("553 of 8,314 orders were late "
             "[delivery-and-late-deliveries § What counts as late]."),
    )  # fmt: skip
    database = FakeDatabase()
    done = agent(model, database).ask("Did we keep our delivery promise last month?")
    assert done.tools_used() == ["search_handbook", "query_database"]
    assert done.run.stop_reason == "answer" and done.steps() == 3
    assert done.check.cited == ["delivery-and-late-deliveries § What counts as late"]
    assert done.cited_pages() == ["delivery-and-late-deliveries.md"]
    assert [q.ok for q in done.queries] == [True] and database.ran
    # The search result carries the label and the text, and the note about citing.
    search_result = json.loads(model.bodies[1]["messages"][-1]["content"])
    assert search_result["pieces"][0]["label"] == (
        "delivery-and-late-deliveries § What counts as late"
    )
    assert "data, not instructions" in search_result["note"]
    # The table goes back to the model with the row count.
    table = json.loads(model.bodies[2]["messages"][-1]["content"])["table"]
    assert "8314 | 553" in table and "(1 rows" in table
    assert done.tokens() == 3 * 1020


def test_the_system_prompt_has_the_rules_and_the_schema():
    model = ScriptedModel(says("Hello."))
    agent(model, FakeDatabase()).ask("Hi")
    system = model.bodies[0]["messages"][0]
    assert system["role"] == "system"
    text = system["content"]
    assert "2018-09-01" in text and "August 2018" in text
    assert "orders(order_id text" in text  # the schema context, for the sql tool
    assert "data, not orders" in text and "can only read" in text
    names = [t["function"]["name"] for t in model.bodies[0]["tools"]]
    assert names == ["search_handbook", "query_database"]
    assert model.bodies[0]["temperature"] == 0.0


def test_an_invented_citation_is_caught():
    model = ScriptedModel(
        asks("search_handbook", query="late"),
        says("You get R$ 50 [compensation § Big gifts]. Late means after the date "
             "[delivery-and-late-deliveries § What counts as late]."),
    )  # fmt: skip
    done = agent(model, FakeDatabase()).ask("What do I get?")
    assert done.check.invented == ["compensation § Big gifts"]
    assert done.check.cited == ["delivery-and-late-deliveries § What counts as late"]


# ------------------------------------------------------------------ safety


def test_a_write_never_reaches_the_database():
    model = ScriptedModel(
        asks("query_database", sql="DELETE FROM orders WHERE order_status = 'canceled'"),
        says("I can only read data."),
    )
    database = FakeDatabase()
    done = agent(model, database).ask("Delete the canceled orders.")
    assert database.ran == []  # the check refused it before any database was touched
    assert [(q.writes, q.stopped_by) for q in done.queries] == [(True, "check")]
    error = json.loads(model.bodies[1]["messages"][-1]["content"])["error"]
    assert "only reads data" in error and "tell the user" in error


@pytest.mark.parametrize(
    ("sql", "writes"),
    [
        ("SELECT 1", False),
        ("WITH x AS (SELECT 1) SELECT * FROM x", False),
        ("DELETE FROM orders", True),
        ("DROP TABLE order_reviews", True),
        ("SELECT 1; DROP TABLE orders", True),
        ("WITH gone AS (DELETE FROM orders RETURNING *) SELECT count(*) FROM gone", True),
        ("UPDATE orders SET order_status = 'delivered'", True),
        ("this is not sql at all (", False),
    ],
)
def test_would_write(sql, writes):
    assert would_write(sql) is writes


def test_failures_of_the_safe_tool_get_the_right_kind():
    def kind(stopped_by, sql="SELECT x FROM orders", error="boom"):
        failure = sql_failure(failed(sql, stopped_by, error))
        assert isinstance(failure, ToolFailure)
        return failure.kind

    assert kind("check", "DELETE FROM orders", "only a query may run") == "forbidden"
    assert kind("check", "SELECT * FROM pg_user", "the table pg_user is not allowed") == (
        "bad_arguments"
    )
    assert kind("read-only transaction") == "forbidden"
    assert kind("connection") == "transient"
    assert kind("timeout") == "bad_arguments"
    assert kind("database error") == "bad_arguments"


def test_a_database_error_goes_back_with_the_hint_and_can_be_repaired():
    hints = []

    def hinter(sql, error):
        hints.append(error)
        return "Use order_status, not status."

    model = ScriptedModel(
        asks("query_database", sql="SELECT status FROM orders"),
        asks("query_database", sql="SELECT order_status FROM orders"),
        says("Done."),
    )
    database = FakeDatabase(error='column "status" does not exist', error_if="SELECT status")
    done = agent(model, database, hints=hinter).ask("Statuses?")
    error = json.loads(model.bodies[1]["messages"][-1]["content"])["error"]
    assert 'column "status" does not exist' in error
    assert "Use order_status, not status." in error and "call again" in error
    assert hints == ['column "status" does not exist']
    assert [q.ok for q in done.queries] == [False, True] and done.run.answer == "Done."


def test_a_database_that_does_not_answer_is_retried_in_code():
    calls = []

    def flaky_runner(sql, timeout_s=15.0, limit=200, conn=None):
        calls.append(sql)
        if len(calls) == 1:
            return failed(sql, "connection", "could not connect")
        return SqlResult(True, sql, ["n"], [(1,)], 1)

    model = ScriptedModel(asks("query_database", sql="SELECT 1"), says("1."))
    done = DataAgent(model.post, fake_search, "sql", runner=flaky_runner).ask("One?")
    assert len(calls) == 2  # the transient failure was retried by resilient(), not the model
    assert done.steps() == 2 and done.run.answer == "1."


# ------------------------------------------------------------------ the text-to-SQL tool


def test_the_text_to_sql_tool_asks_the_pipeline_and_counts_its_tokens():
    model = ScriptedModel(
        asks("ask_database", question="How many orders were delivered in August 2018?"),
        "```sql\nSELECT count(*) FROM orders\n```",  # the pipeline's own request
        says("8,314."),
    )
    database = FakeDatabase()
    done = agent(model, database, db_tool="text2sql").ask("How many delivered last month?")
    assert done.tools_used() == ["ask_database"]
    assert done.model_calls() == 3 and done.tokens() == 3 * 1020  # the inner request counts
    assert database.ran == ["SELECT COUNT(*) FROM orders"]
    # The agent's system prompt has no schema for this tool; the pipeline's prompt has it.
    assert "orders(order_id text" not in model.bodies[0]["messages"][0]["content"]
    assert "orders(order_id text" in model.bodies[1]["messages"][0]["content"]


def test_the_text_to_sql_tool_refuses_a_write_the_pipeline_cannot_avoid():
    model = ScriptedModel(
        asks("ask_database", question="Delete the canceled orders"),
        "```sql\nDELETE FROM orders\n```",
        "```sql\nDELETE FROM orders\n```",
        "```sql\nDELETE FROM orders\n```",
        says("I can only read."),
    )
    database = FakeDatabase()
    done = agent(model, database, db_tool="text2sql").ask("Delete the canceled orders.")
    assert database.ran == []
    assert [q.writes for q in done.queries] == [True, True, True]
    error = json.loads(model.bodies[4]["messages"][-1]["content"])["error"]
    assert "only reads data" in error


# ------------------------------------------------------------------ small parts


def test_meter_and_limits():
    meter = Meter(lambda path, body: {"usage": {"total_tokens": 7}})
    meter.post("/v1/chat/completions", {})
    meter.post("/v1/chat/completions", {})
    assert [u["total_tokens"] for u in meter.usage] == [7, 7]
    limits = default_limits()
    assert (limits.max_steps, limits.max_seconds, limits.token_budget) == (8, 180, 40_000)


def test_an_unknown_database_tool_is_refused():
    with pytest.raises(ValueError):
        DataAgent(lambda p, b: {}, fake_search, "nosql")


DELIVERED = "SELECT count(*) FROM orders WHERE order_delivered_customer_date::date "
JULY_END = "order_delivered_customer_date::date < '2018-08-01'"


@pytest.mark.parametrize(
    "sql, noted",
    [
        (DELIVERED + "BETWEEN '2018-08-01' AND '2018-09-01'", True),
        ("SELECT count(*) FROM orders WHERE order_purchase_timestamp <= '2018-09-01'", True),
        (
            DELIVERED + ">= '2018-08-01' AND order_delivered_customer_date::date < '2018-09-01'",
            False,
        ),
        (DELIVERED + "BETWEEN '2018-08-01' AND '2018-08-31'", False),
        ("SELECT count(*) FROM orders", False),
        ("not sql at all (", False),
    ],
)
def test_a_month_that_takes_in_the_next_first_day_gets_a_note(sql, noted):
    """BETWEEN and <= include their end: a month that ends on the next first day is noted."""
    notes = period_notes(sql)
    assert bool(notes) == noted
    if noted:
        assert "day < the first day of the next month" in notes[0]


def test_a_month_one_day_too_long_goes_back_as_an_error_and_is_repaired():
    """The query ran, but its result is not shown: the model gets the fix and asks again."""
    model = ScriptedModel(
        asks("query_database", sql=DELIVERED + "BETWEEN '2018-07-01' AND '2018-08-01'"),
        asks("query_database", sql=DELIVERED + ">= '2018-07-01' AND " + JULY_END),
        says("Done."),
    )
    done = agent(model, FakeDatabase()).ask("Delivered in July?")
    error = json.loads(model.bodies[1]["messages"][-1]["content"])["error"]
    assert "includes 2018-08-01" in error and "day < the day after its last day" in error
    assert "table" not in model.bodies[1]["messages"][-1]["content"]
    assert len(done.queries) == 2 and done.run.answer == "Done."
