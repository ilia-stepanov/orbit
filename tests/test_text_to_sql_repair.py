"""Tests for the repair hints of 'Where the SQL goes wrong' (src/orbit/text_to_sql/repair.py),
the hint in generate.ask's repair message, and the exam's fix variants.

Run them with `uv run pytest -q tests/test_text_to_sql_repair.py`. They need no GPU, no model
and no database: the queries are only read by sqlglot, a fake client plays the model and a
fake run_sql plays the safe tool.
"""

import json
from pathlib import Path

from orbit.evals import sql_exam
from orbit.text_to_sql import generate, repair, safe_sql
from orbit.text_to_sql.generate import Attempt, Table, ask, repair_message
from orbit.text_to_sql.repair import (
    POSTGRES_RULES,
    hint_for,
    hinter,
    query_names,
    rule_name,
    steps_missing,
)
from orbit.text_to_sql.safe_sql import SqlResult

# A small schema, as generate.read_schema() would return it.
SHOP = [
    Table("orders", (("order_id", "text"), ("customer_id", "text"), ("order_status", "text"))),
    Table("customers", (("customer_id", "text"), ("customer_state", "text"))),
    Table("events", (("visitor_id", "text"), ("event_time", "timestamptz"), ("device", "text"))),
]


# ---------------------------------------------------------------------------------------------
# Reading the query.
# ---------------------------------------------------------------------------------------------


def test_query_names_finds_aliases_ctes_and_tables():
    sql = (
        "WITH daily AS (SELECT visitor_id, event_time::date AS shop_day FROM events) "
        "SELECT d.shop_day, count(*) AS n FROM daily AS d GROUP BY 1"
    )
    names = query_names(sql)
    assert names["aliases"] == {"shop_day", "n"}
    assert names["ctes"] == {"daily": ["visitor_id", "shop_day"]}
    assert names["tables"] == {"events": "events", "d": "daily"}


def test_query_names_of_unreadable_sql_is_empty():
    assert query_names("SELEC nonsense ((") == {"aliases": set(), "ctes": {}, "tables": {}}


def test_steps_missing_finds_the_step_that_reads_the_wrong_table():
    # monthly reads events, which has no shop_day; the step daily has it.
    sql = (
        "WITH daily AS (SELECT visitor_id, event_time::date AS shop_day FROM events), "
        "monthly AS (SELECT date_trunc('month', shop_day) AS month FROM events) "
        "SELECT * FROM monthly"
    )
    shop = repair.schema_columns(SHOP)
    found = steps_missing(sql, "shop_day", shop)
    assert [part for part, _ in found] == ["the step monthly"]
    assert found[0][1][0][0] == "events"


def test_steps_missing_follows_a_qualifier():
    # f.active_day: f is the step first_seen, which has no active_day (a has it).
    sql = (
        "WITH activity AS (SELECT visitor_id, event_time::date AS active_day FROM events), "
        "first_seen AS (SELECT visitor_id, min(active_day) AS first_day FROM activity "
        "GROUP BY 1) "
        "SELECT count(*) FROM first_seen AS f JOIN activity AS a ON a.visitor_id = f.visitor_id "
        "WHERE a.active_day - f.active_day = 7"
    )
    found = steps_missing(sql, "active_day", repair.schema_columns(SHOP))
    assert [part for part, _ in found] == ["the final SELECT"]
    assert found[0][1] == [("first_seen", ["visitor_id", "first_day"])]


def test_steps_missing_says_nothing_about_a_star():
    # SELECT * gives unknown columns: no claim is made about the step that reads it.
    sql = "WITH x AS (SELECT * FROM events) SELECT shop_day FROM x"
    assert steps_missing(sql, "shop_day", repair.schema_columns(SHOP)) == []


# ---------------------------------------------------------------------------------------------
# The hints.
# ---------------------------------------------------------------------------------------------


def test_an_alias_used_in_its_own_select_gets_the_alias_rule():
    sql = "SELECT visitor_id, event_time::date - 1 AS grp, count(*) OVER (PARTITION BY grp) FROM events"
    hint = hint_for(sql, 'column "grp" does not exist', SHOP)
    assert "grp is a name this query gives with AS" in hint
    assert "CTE" in hint


def test_a_column_of_another_table_names_that_table():
    sql = "SELECT customer_state, count(*) FROM orders GROUP BY 1"
    hint = hint_for(sql, 'column "customer_state" does not exist', SHOP)
    assert "customers" in hint and "join" in hint


def test_a_column_that_exists_nowhere():
    hint = hint_for("SELECT revenue FROM orders", 'column "revenue" does not exist', SHOP)
    assert "No table of the shop and no step of this query has a column revenue" in hint


def test_a_column_of_a_step_names_the_step_and_what_the_failing_step_reads():
    sql = (
        "WITH daily AS (SELECT visitor_id, event_time::date AS shop_day FROM events), "
        "monthly AS (SELECT date_trunc('month', shop_day) AS month FROM events) "
        "SELECT * FROM monthly"
    )
    hint = hint_for(sql, 'column "shop_day" does not exist', SHOP)
    assert hint.startswith("The step monthly uses shop_day")
    assert "daily" in hint


def test_a_column_used_as_a_table_is_explained():
    sql = (
        "WITH t AS (SELECT sum(1) AS total FROM orders) "
        "SELECT 100.0 / total.revenue FROM orders CROSS JOIN t"
    )
    hint = hint_for(sql, 'missing FROM-clause entry for table "total"', SHOP)
    assert "total is not a table of this query" in hint and "step(s) t" in hint


def test_a_missing_alias_gets_the_from_rule():
    hint = hint_for("SELECT p.x FROM orders", 'missing FROM-clause entry for table "p"', SHOP)
    assert "p is used in a SELECT" in hint


def test_the_other_rules_each_give_their_hint():
    cases = {
        'column "o.order_status" must appear in the GROUP BY clause or be used in an '
        "aggregate function": "GROUP BY",
        "window functions are not allowed in WHERE": "window function",
        "operator does not exist: interval > integer": "types",
        "function pg_catalog.extract(unknown, integer) does not exist": "types",
        'syntax error at or near "end"': "syntax",
        'syntax error at or near "UNION"': "syntax",
        'column reference "order_id" is ambiguous': "ambiguous column",
        "canceling statement due to statement timeout": "timeout",
    }
    for error, name in cases.items():
        assert rule_name("SELECT 1", error, SHOP) == name, error
        assert hint_for("SELECT 1", error, SHOP)


def test_a_reserved_word_and_a_union_get_different_hints():
    assert '"end" is a reserved word' in hint_for("SELECT 1", 'syntax error at or near "end"')
    assert "In a UNION" in hint_for("SELECT 1", 'syntax error at or near "UNION"')


def test_no_rule_no_hint():
    assert hint_for("SELECT 1", "division by zero", SHOP) == ""
    assert hint_for("SELECT 1", "", SHOP) == ""
    assert rule_name("SELECT 1", "division by zero", SHOP) == ""


def test_hinter_fills_in_the_tables():
    hints = hinter(SHOP)
    assert "customers" in hints("SELECT customer_state FROM orders", 'column "customer_state" does not exist')  # fmt: skip


def test_the_rules_for_the_prompt_are_short():
    # Six rules and a title: every line costs tokens at every question.
    lines = [line for line in POSTGRES_RULES.splitlines() if line.strip()]
    assert len(lines) == 7 and all(line.startswith("- ") for line in lines[1:])


# ---------------------------------------------------------------------------------------------
# The hint in the repair loop.
# ---------------------------------------------------------------------------------------------


def test_repair_message_without_a_hint_is_the_old_message():
    attempt = Attempt(
        "reply", "SELECT x FROM t", 'column "x" does not exist', "database error", 1, 0
    )
    old = (
        'The query failed.\nQuery: SELECT x FROM t\nError (database error): column "x" does '
        "not exist\nWrite the corrected query. " + generate.REPLY_LINES["fence"]
    )
    assert repair_message(attempt, "fence") == old
    assert repair_message(attempt, "fence", "") == old
    with_hint = repair_message(attempt, "fence", "x is nowhere.")
    assert with_hint == old.replace("\nWrite", "\nHint: x is nowhere.\nWrite")


class FakeModel:
    """Plays the model server: the prepared replies in order; keeps every request."""

    def __init__(self, *replies: str):
        self.replies = list(replies)
        self.bodies: list[dict] = []

    def post(self, path: str, body: dict) -> dict:
        self.bodies.append(body)
        return {
            "choices": [{"message": {"content": self.replies.pop(0)}, "finish_reason": "stop"}],
            "usage": {"prompt_tokens": 100, "completion_tokens": 20},
        }


def fenced(sql: str) -> str:
    return f"```sql\n{sql}\n```"


def test_ask_puts_the_hint_into_the_repair_message(monkeypatch):
    bad = "SELECT customer_state, count(*) FROM orders GROUP BY 1"
    good = "SELECT c.customer_state, count(*) FROM orders o JOIN customers c USING (customer_id) GROUP BY 1"  # fmt: skip
    error = 'column "customer_state" does not exist'

    def run(sql, timeout_s=30, limit=1000, conn=None):
        if sql == bad:
            return safe_sql.failed(sql, safe_sql.LAYER_DATABASE, error, 0.001)
        return SqlResult(True, sql, ["n"], [(1,)], 1, False, 0.001)

    monkeypatch.setattr(generate, "run_sql", run)
    model = FakeModel(fenced(bad), fenced(good))
    answer = ask("Orders per state?", model, schema=SHOP, repair_hints=hinter(SHOP))
    assert answer.ok and answer.repaired
    repair_text = model.bodies[1]["messages"][-1]["content"]
    assert "\nHint: " in repair_text
    assert "customer_state is a column of the table(s) customers" in repair_text


def test_ask_without_hints_sends_exactly_the_old_messages(monkeypatch):
    bad, good = "SELECT x FROM orders", "SELECT order_id FROM orders"

    def run(sql, timeout_s=30, limit=1000, conn=None):
        if sql == bad:
            return safe_sql.failed(sql, safe_sql.LAYER_DATABASE, 'column "x" does not exist', 0)
        return SqlResult(True, sql, ["order_id"], [("a",)], 1, False, 0.001)

    monkeypatch.setattr(generate, "run_sql", run)
    old, new = FakeModel(fenced(bad), fenced(good)), FakeModel(fenced(bad), fenced(good))
    ask("Orders?", old, schema=SHOP)
    ask("Orders?", new, schema=SHOP, repair_hints=None)
    assert old.bodies == new.bodies
    assert "Hint:" not in old.bodies[1]["messages"][-1]["content"]


def test_the_first_try_is_the_same_with_and_without_hints(monkeypatch):
    # Hints change only repair messages: a question that runs at once sends the same request.
    monkeypatch.setattr(
        generate, "run_sql", lambda sql, **kw: SqlResult(True, sql, ["n"], [(1,)], 1, False, 0)
    )
    a, b = FakeModel(fenced("SELECT 1")), FakeModel(fenced("SELECT 1"))
    ask("One?", a, schema=SHOP)
    ask("One?", b, schema=SHOP, repair_hints=hinter(SHOP))
    assert a.bodies == b.bodies


# ---------------------------------------------------------------------------------------------
# The exam's fix variants and the sorting file.
# ---------------------------------------------------------------------------------------------


def test_the_fix_variants_are_registered():
    names = ("shots-embed-3-hints", "shots-embed-3-rules", "shots-embed-3-rules-hints")
    for name in (*names, "shots-embed-3-hints-5"):
        assert name in sql_exam.VARIANTS
    assert sql_exam.FIX_VARIANTS["shots-embed-3-hints"] == (True, False, 3)
    assert sql_exam.FIX_VARIANTS["shots-embed-3-hints-5"] == (True, False, 5)


def test_the_sorting_file_uses_only_written_kinds():
    path = Path(__file__).resolve().parents[1] / "evals" / "sql_failures.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    assert set(data["order"]) == set(data["kinds"])
    names = [(e["report"], e["name"]) for e in data["entries"]]
    assert len(names) == len(set(names))  # every failure sorted once
    for entry in data["entries"]:
        assert entry["kinds"] and set(entry["kinds"]) <= set(data["kinds"])
