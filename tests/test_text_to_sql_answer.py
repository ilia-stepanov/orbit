"""Tests for the trusted answer (src/orbit/text_to_sql/answer.py).

Run them with `uv run pytest -q tests/test_text_to_sql_answer.py`. They need no GPU and no
model: a fake client plays the model server and answers from a list of prepared replies,
and a fake runner plays the safe tool with prepared tables. The last tests use the real
database as orbit_reader and are skipped when it or the account is missing.
"""

import json
from datetime import date, datetime
from decimal import Decimal

import pytest

from orbit.text_to_sql import answer as A
from orbit.text_to_sql import safe_sql
from orbit.text_to_sql.safe_sql import SqlResult
from orbit.text_to_sql.schema_context import load_dictionary

TODAY = date(2018, 9, 1)


class FakeModel:
    """Plays the model server: the prepared replies in order; keeps every request body."""

    def __init__(self, *replies: str):
        self.replies = list(replies)
        self.bodies: list[dict] = []

    def post(self, path: str, body: dict) -> dict:
        assert path == "/v1/chat/completions"
        self.bodies.append(body)
        return {
            "choices": [{"message": {"content": self.replies.pop(0)}, "finish_reason": "stop"}],
            "usage": {"prompt_tokens": 100, "completion_tokens": 20},
        }


def clear_reply() -> str:
    return json.dumps({"unknown_words": [], "kind": "clear", "question_back": ""})


def table(sql: str, columns: list[str], rows: list[tuple], truncated: bool = False) -> SqlResult:
    """A result as the safe tool returns it."""
    return SqlResult(True, sql, columns, rows, len(rows), truncated, 0.01, "", "")


def fake_runner(result: SqlResult):
    """A fake run_sql that returns `result` for any query (with the query as it was sent)."""

    def run(sql, timeout_s=30, limit=1000, conn=None):
        return SqlResult(
            result.ok, sql, result.columns, result.rows, result.row_count, result.truncated, 0.01
        )

    return run


MONTHLY_SQL = (
    "SELECT date_trunc('month', o.order_purchase_timestamp)::date AS month, "
    "sum(oi.price) AS revenue FROM orders o JOIN order_items oi USING (order_id) "
    "WHERE o.order_purchase_timestamp >= '2018-01-01' AND o.order_purchase_timestamp < "
    "'2018-04-01' GROUP BY 1 ORDER BY 1"
)
MONTHLY = table(
    MONTHLY_SQL,
    ["month", "revenue"],
    [
        (date(2018, 1, 1), Decimal("950000.10")),
        (date(2018, 2, 1), Decimal("850000.20")),
        (date(2018, 3, 1), Decimal("1000000.30")),
    ],
)


# ---------------------------------------------------------------------------------------------
# 1. Clarifying questions.
# ---------------------------------------------------------------------------------------------


@pytest.mark.parametrize(
    "question, kind",
    [
        ("What was the revenue yesterday?", "period"),
        ("How many orders came in this week?", "period"),
        ("What was the revenue last week?", "period"),  # 20-26 August: the data thin out
        ("How many orders were placed in 2019?", "period"),
        ("How many visitors did we have in 2017?", "period"),  # events: April to July 2018
        ("Who are our top customers?", "no measure"),
        ("What are the biggest product categories?", "no measure"),
        ("What was our profit in 2017?", "unknown word"),
        ("How much stock do we have of each product?", "unknown word"),
    ],
)
def test_the_rules_ask_back(question, kind):
    found = A.rule_clarify(question, TODAY)
    assert found.ask and found.kind == kind and found.source == "rules"
    assert found.question


@pytest.mark.parametrize(
    "question",
    [
        "Who are the top 10 customers by money spent?",
        "Which 5 sellers had the most revenue in 2018?",
        "How many orders were placed in August 2018?",
        "What were the 10 best-selling product categories by items sold?",
        "How many visitors were active each day in May 2018?",
    ],
)
def test_the_rules_let_clear_questions_through(question):
    assert not A.rule_clarify(question, TODAY).ask


def test_a_relative_period_with_data_is_read_and_shown():
    found = A.rule_clarify("What was the revenue last month?", TODAY)
    assert not found.ask
    assert found.assumptions[0].startswith("'last month' = 2018-08-01 to 2018-08-31")
    assert "little or no data" in found.assumptions[0]  # its last days are thin
    last_year = A.rule_clarify("What was the revenue last year?", TODAY)
    assert last_year.assumptions == [
        "'last year' = 2017-01-01 to 2017-12-31 on the shop's calendar"
    ]


def test_a_period_is_moved_back_into_the_data():
    end_ok = A.THIN_FROM
    # last week moves by a week, this month by whole months
    assert A.moved_back(date(2018, 8, 20), date(2018, 8, 27), end_ok) == "2018-08-13 to 2018-08-19"
    assert A.moved_back(date(2018, 9, 1), date(2018, 10, 1), end_ok) == "2018-07-01 to 2018-07-31"


def test_period_coverage():
    assert (
        A.period_coverage(date(2018, 1, 1), date(2018, 1, 11), date(2018, 1, 1), date(2018, 1, 6))
        == 0.5
    )
    assert A.period_coverage(date(2019, 1, 1), date(2019, 2, 1), date(2016, 9, 4), A.THIN_FROM) == 0


def test_the_model_clarifier_reads_its_form():
    model = FakeModel(
        json.dumps(
            {
                "unknown_words": ["lifetime value"],
                "kind": "unknown word",
                "question_back": "What is it?",
            }
        )
    )
    found = A.model_clarify("What is the customer lifetime value?", model, "tables...", TODAY)
    assert found.ask and found.source == "model" and found.kind == "unknown word"
    assert found.options == ["unknown: lifetime value"]
    body = model.bodies[0]
    assert body["response_format"]["type"] == "json_schema"  # the server enforces the form
    assert "tables..." in body["messages"][0]["content"]  # the model sees the context


def test_a_broken_clarifier_does_not_stop_the_assistant():
    model = FakeModel("no json", "still none", "never")
    assert not A.model_clarify("How many orders?", model, "", TODAY).ask


def test_modes_of_clarify():
    no_measure = json.dumps(
        {"unknown_words": [], "kind": "no measure", "question_back": "By what?"}
    )
    question = "Who are the top 10 customers by money spent?"
    assert A.clarify(question, FakeModel(no_measure), "", "union").ask  # the false alarm
    assert not A.clarify(question, FakeModel(no_measure), "", "both").ask  # left to the rules
    # the rules decide first: no model call at all when they ask
    silent = FakeModel()
    assert A.clarify("Who are our top customers?", silent, "", "both").source == "rules"
    assert silent.bodies == []
    assert not A.clarify("Who are our top customers?", silent, "", "off").ask
    vague = json.dumps({"unknown_words": [], "kind": "vague", "question_back": "What?"})
    assert A.clarify("How is the shop doing?", FakeModel(vague), "", "both").ask


# ---------------------------------------------------------------------------------------------
# 2. Provenance.
# ---------------------------------------------------------------------------------------------


def test_provenance_reads_period_filters_and_grouping():
    sql = (
        "SELECT o.order_status, count(*) AS n FROM orders o WHERE o.order_purchase_timestamp "
        ">= '2018-08-01' AND o.order_purchase_timestamp < DATE '2018-09-01' AND "
        "o.order_status <> 'canceled' GROUP BY 1 ORDER BY 2 DESC LIMIT 5"
    )
    found = A.provenance(sql, "How many orders were placed last month?", load_dictionary())
    assert found.tables == ["orders"]
    assert (found.first, found.end) == (date(2018, 8, 1), date(2018, 9, 1))
    assert len(found.period) == 2
    assert found.filters == ["o.order_status <> 'canceled'"]
    assert found.grouping == ["grouped by order_status", "sorted by n DESC", "limit 5"]
    assert not found.real_clock


def test_provenance_between_equal_and_real_clock():
    between = A.provenance(
        "SELECT count(*) FROM orders WHERE order_purchase_timestamp::date BETWEEN '2018-01-01' AND '2018-01-31'"
    )
    assert (between.first, between.end) == (date(2018, 1, 1), date(2018, 2, 1))
    one_day = A.provenance(
        "SELECT count(*) FROM orders WHERE order_purchase_timestamp::date = '2018-05-16'"
    )
    assert (one_day.first, one_day.end) == (date(2018, 5, 16), date(2018, 5, 17))
    clock = A.provenance(
        "SELECT count(*) FROM orders WHERE order_purchase_timestamp > CURRENT_DATE - INTERVAL '7 days'"
    )
    assert clock.real_clock and clock.filters == []


def test_definitions_touched_by_the_question():
    dictionary = load_dictionary()
    terms = [
        d.split(":")[0] for d in A.touched_definitions("Revenue of late deliveries", dictionary)
    ]
    assert "revenue" in terms and "delivery and late" in terms
    assert "order value" not in terms  # "order" alone matches nothing


# ---------------------------------------------------------------------------------------------
# 3. Column kinds and facts.
# ---------------------------------------------------------------------------------------------


def test_column_kinds_from_values_sql_and_names():
    sql = (
        "WITH m AS (SELECT seller_state, sum(price) AS takings, count(*) AS c, avg(price) AS p "
        "FROM order_items JOIN sellers USING (seller_id) GROUP BY 1) "
        "SELECT seller_state, takings, c, p, round(100.0 * c / 10, 1) AS pct_items FROM m"
    )
    result = table(
        sql,
        ["seller_state", "takings", "c", "p", "pct_items"],
        [("SP", Decimal("10.5"), 3, Decimal("3.5"), Decimal("30.0"))],
    )
    assert A.column_kinds(result) == {
        "seller_state": "text",
        "takings": "sum",  # followed through the CTE to SUM
        "c": "count",
        "p": "average",
        "pct_items": "share",
    }
    dates = table("SELECT 1", ["month", "year"], [("2018-08", 2018)])
    assert A.column_kinds(dates) == {"month": "date", "year": "key"}


def test_facts_of_a_time_series_are_exact():
    facts = {f.label: f for f in A.compute_facts(MONTHLY)}
    total = facts["total of revenue over the 3 rows"]
    assert total.value == Decimal("2800000.60") and total.text == "2,800,000.60"
    assert facts["largest revenue: 2018-03-01"].text == "1,000,000.30"
    share = facts["share of 2018-03-01 in the total of revenue"]
    assert share.text == "35.7%" and "× 100" in share.how
    change = facts["change from 2018-02-01 to 2018-03-01"]
    assert change.value == Decimal("150000.10")
    assert facts["change from 2018-02-01 to 2018-03-01 in percent"].text == "17.6%"


def test_no_total_for_averages_cut_tables_or_one_row():
    averages = table(
        "SELECT s, avg(x) AS a FROM t GROUP BY 1", ["s", "a"], [("x", 1.5), ("y", 2.5)]
    )
    labels = [f.label for f in A.compute_facts(averages)]
    assert not any(label.startswith("total") for label in labels)  # an average is not added up
    cut = table(MONTHLY_SQL, MONTHLY.columns, MONTHLY.rows, truncated=True)
    assert A.compute_facts(cut) == []
    assert A.compute_facts(table("SELECT count(*) AS n", ["n"], [(5,)])) == []


def test_fmt():
    assert A.fmt(Decimal("13591643.70")) == "13,591,643.70"
    assert A.fmt(99441) == "99,441"
    assert A.fmt(Decimal("0.45230")) == "0.4523"
    assert A.fmt(12.5) == "12.5"
    assert A.fmt(None) == "NULL"
    assert A.fmt(date(2018, 8, 1)) == "2018-08-01"
    assert A.fmt(datetime(2018, 8, 1, 10, 30)) == "2018-08-01 10:30:00"


# ---------------------------------------------------------------------------------------------
# 4. Sanity checks.
# ---------------------------------------------------------------------------------------------


def levels(result, question="", sql=None):
    found = A.provenance(sql or result.sql)
    return [
        (c.level, c.text) for c in A.sanity_checks(result, A.column_kinds(result), found, question)
    ]


def test_impossible_numbers_stop_the_answer():
    share = table("SELECT 150.2 AS share_late", ["share_late"], [(Decimal("150.2"),)])
    assert levels(share)[0][0] == "stop"
    negative = table("SELECT s, count(*) AS n FROM t GROUP BY 1", ["s", "n"], [("a", 3), ("b", -1)])
    assert any(level == "stop" and "negative" in text for level, text in levels(negative))
    clock = table(
        "SELECT count(*) AS n FROM orders WHERE order_purchase_timestamp > now()", ["n"], [(0,)]
    )
    assert levels(clock)[0] == ("stop", levels(clock)[0][1]) and "real date" in levels(clock)[0][1]


def test_warnings():
    empty = table("SELECT order_id FROM orders WHERE order_status = 'Delivered'", ["order_id"], [])
    assert any("no rows" in text for _, text in levels(empty))
    cut = table("SELECT order_id FROM orders", ["order_id"], [("a",)], truncated=True)
    assert any("cut at" in text for _, text in levels(cut))
    zero = table("SELECT count(*) AS n FROM orders", ["n"], [(0,)])
    assert any("0 or empty" in text for _, text in levels(zero))
    round_number = table("SELECT count(*) AS n FROM orders", ["n"], [(5000,)])
    assert any("round" in text for _, text in levels(round_number))
    outside = table(
        "SELECT d, count(*) AS n FROM t GROUP BY 1",
        ["d", "n"],
        [(date(2020, 1, 1), 1), (date(2018, 1, 1), 2)],
    )
    assert any("outside the data" in text for _, text in levels(outside))
    thin = table(
        "SELECT count(*) AS n FROM orders WHERE order_purchase_timestamp >= '2018-08-20' AND order_purchase_timestamp < '2018-08-27'",
        ["n"],
        [(1071,)],
    )
    assert any("thin out" in text for _, text in levels(thin))
    assert levels(MONTHLY, "Revenue per month, January to March 2018?") == []  # nothing to say
    added = levels(MONTHLY, "Revenue per month?")  # the question names no period
    assert added[0][0] == "warn" and "the model added it" in added[0][1]


# ---------------------------------------------------------------------------------------------
# 5. The numbers of the explanation.
# ---------------------------------------------------------------------------------------------


def test_find_numbers_skips_dates_ids_ordinals_and_times():
    numbers, dates = A.find_numbers(
        "In August 2018 (2018-08-01), seller 3442f8959a84dea7ee197c632cb2df15 ranked 1st "
        "at 21:00 with R$ 13.6 million, 42% and about 41,700 orders."
    )
    assert [(n.raw, n.scale, n.percent, n.hedged) for n in numbers] == [
        ("13.6 million", 1_000_000, False, False),
        ("42%", 1, True, False),
        ("41,700", 1, False, True),
    ]
    assert dates == [(2018, 8, 1), (2018, 8, None)]


def test_number_matches_by_rounding_percent_and_year():
    allowed = A.Allowed(
        numbers=[Decimal("13591643.70"), Decimal("0.4231"), Decimal(41746)],
        fractions=[Decimal("0.4231")],
    )
    allowed.add_day(date(2018, 8, 1))

    def ok(text):
        numbers, _ = A.find_numbers(text)
        return A.number_matches(numbers[0], allowed)

    assert ok("13,591,643.70") and ok("13.59 million") and ok("13.6 million")
    assert not ok("13.7 million")
    assert ok("42.3%") and not ok("43%")  # a share as a fraction, written as a percent
    assert ok("about 41,700") and not ok("41,700")  # rounding only after "about"
    assert ok("in 2018") and not ok("in 2017")


def test_check_numbers_removes_the_sentence_with_an_unknown_number():
    allowed = A.allowed_values(MONTHLY, A.compute_facts(MONTHLY), "Revenue per month in 2018?")
    text = (
        "March 2018 had the highest revenue, 1,000,000.30. "
        "Revenue grew by 17.6% from February. "
        "The average month brought 933,333.53."  # the model's own arithmetic: not a fact
    )
    check = A.check_numbers(text, allowed)
    assert check.removed == ["The average month brought 933,333.53."]
    assert check.unknown == ["933,333.53"]
    assert check.text.startswith("March 2018 had") and "17.6%" in check.text
    assert check.checked == 4  # March 2018, 1,000,000.30, 17.6%, 933,333.53
    wrong_month = A.check_numbers("In May 2018 revenue was 850,000.20.", allowed)
    assert wrong_month.unknown == ["2018-5"]


# ---------------------------------------------------------------------------------------------
# 6. The chart.
# ---------------------------------------------------------------------------------------------


def test_chart_specs_follow_the_columns():
    kinds = A.column_kinds(MONTHLY)
    spec = A.chart_spec(MONTHLY, kinds, "Revenue per month")
    assert (spec.type, spec.x, spec.y, spec.series) == ("line", "month", "revenue", None)
    states = table("SELECT s, count(*) AS n FROM t GROUP BY 1", ["s", "n"], [("SP", 10), ("RJ", 5)])
    assert A.chart_spec(states, A.column_kinds(states)).type == "bar"
    one = table("SELECT count(*) AS n", ["n"], [(5,)])
    assert A.chart_spec(one, A.column_kinds(one)).type == "number"
    many = table(
        "SELECT s, count(*) AS n FROM t GROUP BY 1", ["s", "n"], [(str(i), i) for i in range(40)]
    )
    assert A.chart_spec(many, A.column_kinds(many)).type == "table"
    ids = table("SELECT order_id FROM orders", ["order_id"], [("a",), ("b",)])
    assert A.chart_spec(ids, A.column_kinds(ids)).type == "table"


def test_the_chart_is_filled_from_the_table_and_drawn():
    states = table(
        "SELECT s, count(*) AS n FROM t GROUP BY 1", ["s", "n"], [("SP", 40), ("RJ", 10)]
    )
    spec = A.chart_spec(states, A.column_kinds(states), "Customers")
    points = A.fill_chart(spec, states)
    assert points == [("SP", None, 40), ("RJ", None, 10)]
    lines = A.render_chart(spec, points).splitlines()
    assert lines[1] == "  SP " + "█" * A.CHART_WIDTH + " 40"
    assert lines[2] == "  RJ " + "█" * 10 + " 10"
    long = table("SELECT d, n", ["d", "n"], [(date(2018, 1, 1 + i % 28), i) for i in range(100)])
    drawn = A.render_chart(
        A.chart_spec(long, A.column_kinds(long)),
        A.fill_chart(A.chart_spec(long, A.column_kinds(long)), long),
    )
    assert (
        "lowest" in drawn
        and len(A.sparkline([Decimal(i) for i in range(100)])) == A.SPARK_MAX_POINTS
    )


# ---------------------------------------------------------------------------------------------
# 7. The whole answer, with a fake model and a fake safe tool.
# ---------------------------------------------------------------------------------------------


def test_a_whole_answer():
    explanation = (
        "March 2018 had the highest revenue, 1,000,000.30, 35.7% of the total. "
        "Revenue doubled in March."  # no number: kept
    )
    model = FakeModel(clear_reply(), f"```sql\n{MONTHLY_SQL}\n```", explanation)
    done = A.answer(
        "What was the revenue of each month in the first quarter of 2018?",
        model,
        context="tables...",
        runner=fake_runner(MONTHLY),
    )
    assert done.status == "answered"
    assert done.explanation == explanation
    assert done.numbers.unknown == []
    assert done.chart.type == "line" and done.facts
    # the explanation's request holds the result and the facts, never the SQL
    message = model.bodies[2]["messages"][1]["content"]
    assert "1,000,000.30" in message and "Facts computed by code" in message
    assert "SELECT" not in message
    text = done.as_text()
    for part in (
        "Table:",
        "Computed by code:",
        "Where the numbers come from:",
        "(3 rows)",
        "period: 2018-01-01 to 2018-03-31",
    ):
        assert part in text
    data = done.as_dict()
    assert data["row_count"] == 3 and data["chart"]["type"] == "line"
    json.dumps(data)  # plain data only


def test_an_unclear_question_runs_nothing():
    model = FakeModel()  # no reply prepared: any model call would fail
    done = A.answer("Who are our top customers?", model, context="tables...", runner=None)
    assert done.status == "asked back" and done.generated is None
    assert "by what measure" in done.as_text()


def test_a_stop_check_means_no_explanation():
    bad = table("SELECT 150.2 AS share_late", ["share_late"], [(Decimal("150.2"),)])
    model = FakeModel(clear_reply(), "```sql\nSELECT 150.2 AS share_late\n```")
    done = A.answer("What share of orders were late?", model, context="t", runner=fake_runner(bad))
    assert done.status == "check first" and done.explanation == ""
    assert len(model.bodies) == 2  # no explanation was asked for
    assert "CHECK FIRST" in done.as_text()


def test_an_explanation_with_a_wrong_number_loses_that_sentence():
    model = FakeModel(clear_reply(), f"```sql\n{MONTHLY_SQL}\n```", "Revenue was 4 million in all.")
    done = A.answer("Revenue per month?", model, context="t", runner=fake_runner(MONTHLY))
    assert done.numbers.unknown == ["4 million"]
    assert done.explanation == "(No explanation: its numbers did not match the table.)"
    assert "sentence(s) removed" in done.as_text()


def test_no_query_ran():
    def broken(sql, timeout_s=30, limit=1000, conn=None):
        return safe_sql.failed(sql, safe_sql.LAYER_DATABASE, 'column "x" does not exist')

    fence = "```sql\nSELECT x FROM orders\n```"
    model = FakeModel(clear_reply(), fence, fence, fence)
    done = A.answer("How many orders?", model, context="t", runner=broken)
    assert done.status == "no answer" and "column" in done.as_text()


def test_zero_rows_need_no_model_for_the_explanation():
    empty = table("SELECT order_id FROM orders WHERE order_status = 'x'", ["order_id"], [])
    model = FakeModel(
        clear_reply(), "```sql\nSELECT order_id FROM orders WHERE order_status = 'x'\n```"
    )
    done = A.answer("Which orders have status x?", model, context="t", runner=fake_runner(empty))
    assert done.explanation == "The query returned no rows."
    assert len(model.bodies) == 2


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


def test_the_data_range_constants_match_the_data(reader):
    result = safe_sql.run_sql(
        "SELECT min(order_purchase_timestamp)::date, max(order_purchase_timestamp)::date FROM orders",
        conn=reader,
    )
    assert result.rows[0] == (A.DATA_FIRST_DAY, A.DATA_LAST_DAY)
    weeks = safe_sql.run_sql(
        "SELECT date_trunc('week', order_purchase_timestamp)::date AS w, count(*) AS n FROM orders "
        "WHERE order_purchase_timestamp >= '2018-07-30' AND order_purchase_timestamp < '2018-09-03' "
        "GROUP BY 1 ORDER BY 1",
        conn=reader,
    )
    counts = dict(weeks.rows)
    # the weeks before THIN_FROM are full, the week starting there is not
    assert counts[A.THIN_FROM] < 0.6 * counts[date(2018, 8, 13)]


def test_provenance_and_facts_of_a_real_result(reader):
    result = safe_sql.run_sql(MONTHLY_SQL, conn=reader)
    kinds = A.column_kinds(result)
    assert kinds == {"month": "date", "revenue": "sum"}
    facts = A.compute_facts(result, kinds)
    total = safe_sql.run_sql(
        "SELECT sum(oi.price) FROM orders o JOIN order_items oi USING (order_id) "
        "WHERE o.order_purchase_timestamp >= '2018-01-01' AND o.order_purchase_timestamp < '2018-04-01'",
        conn=reader,
    )
    assert facts[0].value == total.rows[0][0]  # code's total = the database's total, exactly


def test_distinct_counts_flags_and_the_measure_the_question_names():
    sql = (
        "SELECT d, count(DISTINCT visitor_id) AS dau, count(*) AS events, true AS full_day "
        "FROM events GROUP BY 1"
    )
    result = table(
        sql,
        ["d", "dau", "events", "full_day"],
        [(date(2018, 4, 1), 5, 9, True), (date(2018, 4, 2), 4, 7, True)],
    )
    kinds = A.column_kinds(result)
    assert kinds == {"d": "date", "dau": "distinct count", "events": "count", "full_day": "flag"}
    assert A.main_measure(kinds) == "events"  # a count may be added up, a distinct count not
    assert A.main_measure(kinds, "How many visitors (dau) each day?") == "dau"
    labels = [f.label for f in A.compute_facts(result, kinds, "dau per day")]
    assert not any(label.startswith("total") for label in labels)


def test_an_explanation_cut_at_the_token_limit_keeps_its_finished_sentences():
    class CutModel(FakeModel):
        def post(self, path, body):
            reply = super().post(path, body)
            reply["choices"][0]["finish_reason"] = "length"
            return reply

    model = CutModel("March had 1,000,000.30. The months were 950,000.10, 850,000.2")
    text, _ = A.explain("Revenue per month?", MONTHLY, [], model)
    assert text == "March had 1,000,000.30."


def test_a_percent_column_cannot_pass_as_a_fraction():
    # The share is ALREADY in percent (0.6285% of orders were canceled): "62.85%" is wrong.
    sql = "SELECT count(*) FILTER (WHERE order_status = 'canceled') * 100.0 / count(*) AS canceled FROM orders"
    percent = table(sql, ["canceled"], [(Decimal("0.6285"),)])
    allowed = A.allowed_values(percent, [], "What share of orders were canceled?")
    assert A.check_numbers("62.85% of orders were canceled.", allowed).unknown == ["62.85%"]
    assert A.check_numbers("0.63% of orders were canceled.", allowed).unknown == []
    fraction = table(
        "SELECT avg((order_status = 'canceled')::int) AS share FROM orders",
        ["share"],
        [(Decimal("0.0063"),)],
    )
    allowed = A.allowed_values(fraction, [], "What share of orders were canceled?")
    assert A.check_numbers("0.63% of orders were canceled.", allowed).unknown == []


def test_the_query_must_use_the_period_of_the_question():
    asked = A.rule_clarify("What was the revenue last month?", TODAY).periods
    assert asked == [(date(2018, 8, 1), date(2018, 9, 1), "last month")]
    july = table(
        "SELECT sum(price) AS revenue FROM order_items JOIN orders USING (order_id) WHERE "
        "order_purchase_timestamp >= '2018-07-01' AND order_purchase_timestamp < '2018-08-01'",
        ["revenue"],
        [(Decimal("895507.22"),)],
    )
    found = A.provenance(july.sql)
    checks = A.sanity_checks(july, A.column_kinds(july), found, "revenue last month", asked)
    assert checks[0].level == "stop"
    assert (
        "'last month' is 2018-08-01 to 2018-08-31, but the query used 2018-07-01 to 2018-07-31"
        in checks[0].text
    )
