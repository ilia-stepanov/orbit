"""Tests for text-to-SQL version one (src/orbit/text_to_sql/generate.py).

Run them with `uv run pytest -q tests/test_text_to_sql_generate.py`. They need no GPU and no
model: a fake client plays the model and answers from a list of prepared replies. Most need
no database either: a fake run_sql plays the safe tool. The last few use the real database
and the account orbit_reader, and are skipped when either is missing.
"""

from datetime import date

import pytest

from orbit.evals.harness import CachingClient, ModelCache
from orbit.llm.structured import NotValid
from orbit.text_to_sql import generate, safe_sql
from orbit.text_to_sql.generate import (
    SHOP_TODAY,
    Table,
    ask,
    extract_sql,
    repair_message,
    schema_text,
    short_type,
    system_prompt,
)
from orbit.text_to_sql.safe_sql import SqlResult

# A tiny schema, as read_schema() would return it.
SCHEMA = [
    Table("orders", (("order_id", "text"), ("order_purchase_timestamp", "timestamp"))),
    Table("sellers", (("seller_id", "text"), ("seller_state", "text"))),
]


class FakeModel:
    """Plays the model server: returns the prepared replies in order, and keeps every
    request it received, so that a test can read what was sent."""

    def __init__(self, *replies: str, finish_reason: str = "stop"):
        self.replies = list(replies)
        self.finish_reason = finish_reason
        self.bodies: list[dict] = []

    def post(self, path: str, body: dict) -> dict:
        assert path == "/v1/chat/completions"
        self.bodies.append(body)
        text = self.replies.pop(0)
        return {
            "choices": [{"message": {"content": text}, "finish_reason": self.finish_reason}],
            "usage": {"prompt_tokens": 100, "completion_tokens": 20},
        }


def fake_tool(errors: dict[str, tuple[str, str]]):
    """A fake run_sql: a query in `errors` fails with (layer, message); any other query
    returns one row. It records every query it was given."""
    seen: list[str] = []

    def run(sql, timeout_s=30, limit=1000, conn=None):
        seen.append(sql)
        if sql in errors:
            layer, message = errors[sql]
            return safe_sql.failed(sql, layer, message, 0.001)
        return SqlResult(True, sql, ["count"], [(42,)], 1, False, 0.002)

    run.seen = seen
    return run


def fenced(sql: str) -> str:
    return f"```sql\n{sql}\n```"


# ---------------------------------------------------------------------------------------------
# The schema and the prompt.
# ---------------------------------------------------------------------------------------------


def test_short_types():
    assert short_type("timestamp without time zone", "timestamp") == "timestamp"
    assert short_type("timestamp with time zone", "timestamptz") == "timestamptz"
    assert short_type("ARRAY", "_int4") == "int4[]"
    assert short_type("numeric", "numeric") == "numeric"


def test_schema_text_with_and_without_types():
    assert schema_text(SCHEMA).splitlines()[0] == (
        "orders(order_id text, order_purchase_timestamp timestamp)"
    )
    assert schema_text(SCHEMA, types=False).splitlines()[1] == "sellers(seller_id, seller_state)"


def test_the_prompt_names_the_dialect_today_and_the_schema():
    text = system_prompt(SCHEMA)
    assert "PostgreSQL" in text
    assert "Today is 2018-09-01" in text
    assert "```sql" in text
    assert "sellers(seller_id text, seller_state text)" in text


def test_the_switches_remove_their_parts():
    text = system_prompt(SCHEMA, types=False, dialect=False, today=None, reply_format="json")
    assert "PostgreSQL" not in text and "Today" not in text
    assert '{"sql"' in text
    assert "seller_id text" not in text


def test_the_shop_today_is_the_first_of_september_2018():
    assert SHOP_TODAY == date(2018, 9, 1)


# ---------------------------------------------------------------------------------------------
# From the reply to the SQL.
# ---------------------------------------------------------------------------------------------


@pytest.mark.parametrize(
    "reply",
    [
        "```sql\nSELECT count(*) FROM orders\n```",
        "Here is the query:\n```SQL\nSELECT count(*) FROM orders\n```\nIt counts the orders.",
        "```\nSELECT count(*) FROM orders\n```",
        "```postgresql\nSELECT count(*) FROM orders\n```",
        "SELECT count(*) FROM orders",  # no fence, but a bare query
    ],
)
def test_extract_sql_from_a_fence_or_a_bare_query(reply):
    assert extract_sql(reply) == "SELECT count(*) FROM orders"


def test_extract_sql_refuses_a_reply_without_sql():
    with pytest.raises(NotValid, match="no SQL code block"):
        extract_sql("I cannot answer that from these tables.")
    with pytest.raises(NotValid, match="empty"):
        extract_sql("```sql\n\n```")


def test_extract_sql_from_json():
    assert extract_sql('{"sql": "SELECT 1"}', "json") == "SELECT 1"
    with pytest.raises(NotValid):
        extract_sql('{"query": "SELECT 1"}', "json")  # the wrong field


# ---------------------------------------------------------------------------------------------
# ask(): one try, the repair loop and its limits.
# ---------------------------------------------------------------------------------------------


def test_a_query_that_runs_is_one_try(monkeypatch):
    tool = fake_tool({})
    monkeypatch.setattr(generate, "run_sql", tool)
    model = FakeModel(fenced("SELECT count(*) FROM orders"))
    answer = ask("How many orders?", model, schema=SCHEMA)
    assert answer.ok and not answer.repaired
    assert len(answer.attempts) == 1
    assert answer.sql == "SELECT count(*) FROM orders"
    assert answer.result.rows == [(42,)]
    # The request: the system prompt with the schema, then the question, at temperature 0.
    body = model.bodies[0]
    assert body["messages"][1] == {"role": "user", "content": "How many orders?"}
    assert body["temperature"] == 0 and "response_format" not in body


def test_a_database_error_goes_back_to_the_model_and_is_repaired(monkeypatch):
    bad = "SELECT count(*) FROM orders WHERE order_purchase_date >= '2018-08-01'"
    good = "SELECT count(*) FROM orders WHERE order_purchase_timestamp >= '2018-08-01'"
    error = 'column "order_purchase_date" does not exist'
    tool = fake_tool({bad: (safe_sql.LAYER_DATABASE, error)})
    monkeypatch.setattr(generate, "run_sql", tool)
    model = FakeModel(fenced(bad), fenced(good))
    answer = ask("Orders since August 2018?", model, schema=SCHEMA)
    assert answer.ok and answer.repaired
    assert [a.ok for a in answer.attempts] == [False, True]
    assert answer.attempts[0].stopped_by == safe_sql.LAYER_DATABASE
    assert answer.sql == good
    # The second request carries the whole conversation: the model's own reply, then a
    # message with its query and the error word for word.
    messages = model.bodies[1]["messages"]
    assert len(messages) == 4
    assert messages[2] == {"role": "assistant", "content": fenced(bad)}
    assert bad in messages[3]["content"] and error in messages[3]["content"]


def test_a_refusal_by_the_check_is_repaired_too(monkeypatch):
    # The real check (no fake): pg_sleep is on the deny-list, so it never reaches run_sql's
    # database part. The second query is refused by nothing and runs in the fake tool.
    real_check = safe_sql.check_sql

    def tool(sql, timeout_s=30, limit=1000, conn=None):
        checked = real_check(sql)
        if not checked.ok:
            return safe_sql.failed(sql, safe_sql.LAYER_CHECK, checked.reason)
        return SqlResult(True, checked.sql, ["n"], [(1,)], 1)

    monkeypatch.setattr(generate, "run_sql", tool)
    model = FakeModel(fenced("SELECT pg_sleep(1)"), fenced("SELECT 1 AS n"))
    answer = ask("Wait a second", model, schema=SCHEMA)
    assert answer.attempts[0].stopped_by == safe_sql.LAYER_CHECK
    assert "pg_sleep" in model.bodies[1]["messages"][3]["content"]
    assert answer.ok


def test_a_reply_without_sql_is_repaired_without_touching_the_database(monkeypatch):
    tool = fake_tool({})
    monkeypatch.setattr(generate, "run_sql", tool)
    model = FakeModel("The orders table has the answer.", fenced("SELECT count(*) FROM orders"))
    answer = ask("How many orders?", model, schema=SCHEMA)
    assert answer.attempts[0].stopped_by == "reply"
    assert tool.seen == ["SELECT count(*) FROM orders"]  # only the second try ran
    assert answer.ok and answer.repaired


def test_the_loop_gives_up_after_max_tries(monkeypatch):
    bad = "SELECT nothing FROM orders"
    monkeypatch.setattr(generate, "run_sql", fake_tool({bad: ("database error", "no!")}))
    model = FakeModel(fenced(bad), fenced(bad), fenced(bad), fenced(bad))
    answer = ask("?", model, schema=SCHEMA, max_tries=3)
    assert not answer.ok
    assert len(answer.attempts) == 3 and len(model.bodies) == 3
    assert answer.sql == bad and answer.result.error == "no!"
    assert "No answer after 3 tries" in answer.as_text()


def test_a_connection_error_is_not_repaired(monkeypatch):
    sql = "SELECT 1"
    tool = fake_tool({sql: (safe_sql.LAYER_CONNECTION, "password authentication failed")})
    monkeypatch.setattr(generate, "run_sql", tool)
    model = FakeModel(fenced(sql), fenced(sql))
    answer = ask("?", model, schema=SCHEMA)
    assert len(answer.attempts) == 1 and not answer.ok


def test_a_reply_cut_off_at_max_tokens_counts_as_no_sql(monkeypatch):
    monkeypatch.setattr(generate, "run_sql", fake_tool({}))
    model = FakeModel(fenced("SELECT 1"), finish_reason="length")
    answer = ask("?", model, schema=SCHEMA, max_tries=1)
    assert answer.attempts[0].stopped_by == "reply" and "cut off" in answer.attempts[0].error


def test_json_format_asks_the_server_for_the_form(monkeypatch):
    monkeypatch.setattr(generate, "run_sql", fake_tool({}))
    model = FakeModel('{"sql": "SELECT count(*) FROM orders"}')
    answer = ask("How many orders?", model, schema=SCHEMA, reply_format="json")
    assert answer.ok
    form = model.bodies[0]["response_format"]
    assert form["type"] == "json_schema"
    assert form["json_schema"]["schema"]["required"] == ["sql"]


def test_repair_message_for_a_reply_without_sql():
    attempt = generate.Attempt("no sql here", "", "Your answer contains no SQL", "reply")
    text = repair_message(attempt, "fence")
    assert text.startswith("Your answer could not be used") and "```sql" in text


def test_the_cache_answers_a_repeated_question_without_the_model(monkeypatch):
    monkeypatch.setattr(generate, "run_sql", fake_tool({}))
    model = FakeModel(fenced("SELECT count(*) FROM orders"))  # only ONE reply prepared
    client = CachingClient(model.post, ModelCache(None), "qwen3-8b")
    first = ask("How many orders?", client, schema=SCHEMA)
    second = ask("How many orders?", client, schema=SCHEMA)  # the same request again
    assert len(model.bodies) == 1  # the model was asked once
    assert not first.attempts[0].cached and second.attempts[0].cached
    assert second.sql == first.sql
    # A changed prompt is a new request, so a new key: the fake model has nothing left.
    with pytest.raises(IndexError):
        ask("How many orders?", client, schema=SCHEMA, types=False)


# ---------------------------------------------------------------------------------------------
# With the real database (skipped when it or the reader account is missing).
# ---------------------------------------------------------------------------------------------


@pytest.fixture
def reader():
    """A connection as orbit_reader, or skip when there is none or it cannot read."""
    psycopg = pytest.importorskip("psycopg")
    try:
        conn = safe_sql.reader_connect(connect_timeout=2)
    except (psycopg.OperationalError, SystemExit) as error:  # SystemExit: no password set
        pytest.skip(f"no reader account: {error}")
    can_read = conn.execute("SELECT has_table_privilege('orders', 'SELECT')").fetchone()[0]
    conn.rollback()
    if not can_read:
        conn.close()
        pytest.skip("orbit_reader cannot read this database: run setup-role first")
    yield conn
    conn.close()


def test_read_schema_reads_the_allowed_tables(reader):
    tables = {t.name: dict(t.columns) for t in generate.read_schema(reader)}
    assert set(tables) <= safe_sql.ALLOWED_TABLES
    assert {"orders", "order_items", "customers", "sellers", "products"} <= set(tables)
    assert tables["orders"]["order_purchase_timestamp"] == "timestamp"
    assert tables["order_items"]["price"] == "numeric"


def test_a_real_database_error_is_repaired(reader):
    model = FakeModel(
        fenced("SELECT count(*) FROM orders WHERE order_purchase_date >= '2018-08-01'"),
        fenced(
            "SELECT count(*) FROM orders WHERE order_purchase_timestamp >= '2018-08-01' "
            "AND order_purchase_timestamp < '2018-09-01'"
        ),
    )
    answer = ask("How many orders last month?", model, schema=SCHEMA, conn=reader)
    assert answer.attempts[0].stopped_by == safe_sql.LAYER_DATABASE
    assert "order_purchase_date" in answer.attempts[0].error
    assert answer.ok and answer.result.rows == [(6512,)]
