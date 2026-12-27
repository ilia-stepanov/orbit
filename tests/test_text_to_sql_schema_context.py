"""Tests for the schema as context (src/orbit/text_to_sql/schema_context.py and its data
dictionary, src/orbit/text_to_sql/data_dictionary.toml), and for the small additions it made
to generate.ask() and to the exam's variants.

Run them with `uv run pytest -q tests/test_text_to_sql_schema_context.py`. They need no GPU
and no model: fake runners play the safe tool and a fake client plays the model. The last
few use the real database as orbit_reader and are skipped when it is missing, or when the
made-up tables events and customer_contacts are not there yet.
"""

import pytest

from orbit.evals import sql_exam
from orbit.text_to_sql import generate, safe_sql
from orbit.text_to_sql import schema_context as sc
from orbit.text_to_sql.generate import Table, ask, schema_text, system_prompt
from orbit.text_to_sql.safe_sql import ALLOWED_TABLES, SqlResult

# A tiny schema and a tiny dictionary, as read_schema() and the TOML file would give them.
SCHEMA = [
    Table("events", (("visitor_id", "text"), ("event_type", "text"), ("email", "text"))),
    Table("orders", (("order_id", "text"), ("order_status", "text"))),
]
DICTIONARY = sc.parse_dictionary(
    {
        "shop": {"about": "a small shop", "data_range": "2018 only"},
        "tables": {
            "events": {
                "about": "one row per event",
                "columns": {
                    "visitor_id": "the person",
                    "event_type": {"about": "the step", "values": ["page_view", "payment"]},
                    "email": {"about": "an address", "personal": True},
                },
            },
            "orders": {
                "about": "one row per order",
                "columns": {
                    "order_id": "the order",
                    "order_status": {"about": "the state", "values": ["delivered", "canceled"]},
                },
            },
        },
        "definitions": [{"term": "revenue", "rule": "the sum of item prices", "source": "039"}],
    }
)
SAMPLES = {
    "events": SqlResult(
        True,
        "SELECT * FROM events LIMIT 3",
        ["visitor_id", "event_type", "email"],
        [("v001", "page_view", "ana@example.com"), ("v002", "payment", None)],
        2,
    )
}


def word_count(text: str) -> int:
    """A fake tokenizer: one token per word."""
    return len(text.split())


# ---------------------------------------------------------------------------------------------
# The dictionary.
# ---------------------------------------------------------------------------------------------


def test_parse_dictionary_reads_both_forms_of_a_column():
    events = DICTIONARY.tables["events"]
    assert events.columns["visitor_id"].about == "the person"  # the short form: a text
    assert events.columns["visitor_id"].values is None
    assert events.columns["event_type"].values == ("page_view", "payment")
    assert events.columns["email"].personal is True
    assert DICTIONARY.definitions[0].term == "revenue"


def test_the_real_dictionary_describes_exactly_the_allowed_tables():
    dictionary = sc.load_dictionary()
    assert set(dictionary.tables) == set(ALLOWED_TABLES)
    for table in dictionary.tables.values():
        assert table.about, f"{table.name} has no description"
        assert all(c.about for c in table.columns.values())


def test_the_real_dictionary_names_its_sources_and_the_shop_rules():
    dictionary = sc.load_dictionary()
    assert all(d.source for d in dictionary.definitions), "every rule says where it comes from"
    terms = {d.term for d in dictionary.definitions}
    assert {"revenue", "people and customers", "the shop's clock"} <= terms
    revenue = next(d for d in dictionary.definitions if d.term == "revenue")
    assert "order_items.price" in revenue.rule and "payment_value" in revenue.rule
    events = dictionary.tables["events"].columns
    assert events["event_type"].values == ("page_view", "add_to_cart", "checkout", "payment")
    contacts = dictionary.tables["customer_contacts"].columns
    assert contacts["email"].personal and contacts["phone"].personal


# ---------------------------------------------------------------------------------------------
# The layers.
# ---------------------------------------------------------------------------------------------


def test_names_alone_is_exactly_version_one():
    assert sc.build_context(SCHEMA, DICTIONARY, ("names",)) == schema_text(SCHEMA, types=True)
    # and so is the whole system prompt
    text = sc.build_context(SCHEMA, DICTIONARY, ("names",))
    assert system_prompt(SCHEMA, context=text) == system_prompt(SCHEMA)


def test_layers_come_in_order_and_names_is_always_in():
    assert sc.check_layers(["definitions", "values"]) == ("names", "values", "definitions")
    with pytest.raises(ValueError, match="unknown layers"):
        sc.check_layers(["names", "colors"])


def test_descriptions_add_the_meaning_of_tables_and_columns():
    text = sc.build_context(SCHEMA, DICTIONARY, ("names", "descriptions"))
    assert "The shop: a small shop" in text and "The data: 2018 only" in text
    assert "events: one row per event" in text
    assert "  visitor_id text: the person" in text
    assert "page_view" not in text  # values are their own layer
    assert "revenue" not in text  # definitions too


def test_values_alone_stay_under_version_ones_line():
    text = sc.build_context(SCHEMA, DICTIONARY, ("names", "values"))
    assert text.startswith("events(visitor_id text, event_type text, email text)")
    assert "  values of event_type: 'page_view', 'payment'" in text
    assert "the person" not in text  # no descriptions


def test_values_join_the_column_line_with_descriptions():
    text = sc.build_context(SCHEMA, DICTIONARY, ("names", "descriptions", "values"))
    assert "  event_type text: the step; values: 'page_view', 'payment'" in text


def test_sample_rows_hide_personal_columns():
    text = sc.build_context(SCHEMA, DICTIONARY, ("names", "samples"), SAMPLES)
    assert "v001 | page_view | <hidden>" in text
    assert "v002 | payment | NULL" in text  # a missing value stays visible as NULL
    assert "ana@example.com" not in text
    assert "orders(order_id text, order_status text)" in text  # a table without samples


def test_definitions_come_last():
    text = sc.build_context(SCHEMA, DICTIONARY, sc.LAYERS, SAMPLES)
    assert text.rstrip().endswith("- revenue: the sum of item prices")
    assert text.index("orders: one row per order") < text.index("Business definitions")


def test_cell_writes_values_short():
    assert sc.cell(None) == "NULL"
    assert sc.cell("secret@mail.com", personal=True) == sc.HIDDEN
    assert sc.cell({"device": "mobile"}) == '{"device": "mobile"}'
    long = sc.cell("x" * 100)
    assert len(long) == sc.MAX_CELL and long.endswith("...")
    assert sc.cell("two\nlines") == "two lines"


# ---------------------------------------------------------------------------------------------
# The budget, the samples and the checks, with fakes.
# ---------------------------------------------------------------------------------------------


def test_budget_adds_up_layer_by_layer():
    rows = sc.budget(SCHEMA, DICTIONARY, SAMPLES, count=word_count)
    assert [r["layer"] for r in rows] == list(sc.LAYERS)
    assert sum(r["added"] for r in rows) == rows[-1]["schema"]
    assert all(r["added"] > 0 for r in rows)
    assert all(r["prompt"] > r["schema"] for r in rows)  # the rules come on top


def fake_runner(results: dict):
    """A fake safe tool: a query in `results` returns those rows; any other query fails."""
    seen = []

    def run(sql, timeout_s=30, limit=1000, conn=None):
        seen.append((sql, limit))
        if sql not in results:
            return safe_sql.failed(sql, safe_sql.LAYER_DATABASE, "no such table")
        columns, rows = results[sql]
        return SqlResult(True, sql, columns, rows, len(rows))

    run.seen = seen
    return run


def test_read_samples_uses_the_tool_and_skips_a_table_that_fails():
    run = fake_runner({"SELECT * FROM events LIMIT 3": (["visitor_id"], [("v1",), ("v2",)])})
    samples = sc.read_samples(SCHEMA, runner=run)
    assert list(samples) == ["events"]
    assert run.seen[0] == ("SELECT * FROM events LIMIT 3", 3)


def test_check_dictionary_finds_missing_and_unknown_columns():
    schema = [
        Table("events", (("visitor_id", "text"), ("event_type", "text"), ("device", "text"))),
        Table("sellers", (("seller_id", "text"),)),
    ]
    problems = sc.check_dictionary(DICTIONARY, schema)
    assert "events.email: in the dictionary, but not in the table" in problems
    assert "events.device: a column without a description" in problems
    assert "sellers: a table without a description" in problems
    assert any(p.startswith("orders:") for p in problems)
    assert sc.check_dictionary(DICTIONARY, SCHEMA) == []


def test_check_values_finds_values_the_list_lacks_and_values_the_data_lack():
    run = fake_runner(
        {
            "SELECT DISTINCT event_type FROM events": (
                ["event_type"],
                [("page_view",), ("basket",)],
            ),
            "SELECT DISTINCT order_status FROM orders": (["s"], [("delivered",), ("canceled",)]),
        }
    )
    problems = sc.check_values(DICTIONARY, runner=run)
    assert problems == [
        "events.event_type: missing from the list: ['basket']",
        "events.event_type: listed but not in the data: ['payment']",
    ]


# ---------------------------------------------------------------------------------------------
# generate.ask() with a ready context, and the exam's layer variants.
# ---------------------------------------------------------------------------------------------


class FakeModel:
    """Plays the model server: answers every request with one query, and keeps the bodies."""

    def __init__(self):
        self.bodies = []

    def post(self, path, body):
        self.bodies.append(body)
        reply = "```sql\nSELECT 1\n```"
        return {"choices": [{"message": {"content": reply}, "finish_reason": "stop"}]}


def one_row(sql, timeout_s=30, limit=1000, conn=None):
    return SqlResult(True, sql, ["x"], [(1,)], 1)


def test_ask_puts_the_context_in_the_prompt_and_reads_no_schema(monkeypatch):
    def no_database(*args, **kwargs):
        raise AssertionError("read_schema must not be called when a context is given")

    monkeypatch.setattr(generate, "read_schema", no_database)
    model = FakeModel()
    answer = ask("How many orders?", model, context="orders: one row per order", runner=one_row)
    assert answer.ok
    system = model.bodies[0]["messages"][0]["content"]
    assert system.endswith("Tables, with their columns:\norders: one row per order")


def test_ask_without_context_sends_version_ones_prompt():
    model = FakeModel()
    ask("How many orders?", model, schema=SCHEMA, runner=one_row)
    assert model.bodies[0]["messages"][0]["content"] == system_prompt(SCHEMA)


def test_the_layer_variants_are_registered():
    for name in ("ctx-names", "ctx-descriptions", "ctx-samples", "ctx-values", "ctx-full"):
        assert name in sql_exam.VARIANTS
    assert sql_exam.SCHEMA_LAYER_VARIANTS["ctx-full"] == sc.LAYERS
    assert sql_exam.SCHEMA_LAYER_VARIANTS["only-definitions"] == ("names", "definitions")
    # the product's default (all but the sample rows) is measured as its own variant
    assert sql_exam.SCHEMA_LAYER_VARIANTS["ctx-no-samples"] == sc.DEFAULT_LAYERS
    assert "samples" not in sc.DEFAULT_LAYERS


def test_a_layer_variant_sends_the_layered_schema(monkeypatch):
    monkeypatch.setattr(sc, "load_dictionary", lambda: DICTIONARY)
    model = FakeModel()
    ctx = sql_exam.Context(model, None, SCHEMA, one_row, examples=[])
    sql_exam.VARIANTS["only-values"].answer(ctx, "How many payments?")
    system = model.bodies[0]["messages"][0]["content"]
    assert "values of event_type: 'page_view', 'payment'" in system
    sql_exam.VARIANTS["ctx-names"].answer(ctx, "How many payments?")
    assert model.bodies[1]["messages"][0]["content"] == system_prompt(SCHEMA)


def test_compare_refuses_reports_of_two_halves():
    def report(half):
        split = {"hash": "abc", "exam": 1, "half": half}
        return {"name": half, "version": {"split": split}, "rows": [], "scores": {}}

    assert "CANNOT COMPARE" in sql_exam.compare_text(report("exam"), report("examples"))


# ---------------------------------------------------------------------------------------------
# With the real database (skipped when it, the reader account or the made-up tables are missing).
# ---------------------------------------------------------------------------------------------


@pytest.fixture
def reader():
    """A connection as orbit_reader to a database with every allowed table, or skip."""
    psycopg = pytest.importorskip("psycopg")
    try:
        conn = safe_sql.reader_connect(connect_timeout=2)
    except (psycopg.OperationalError, SystemExit) as error:  # SystemExit: no password set
        pytest.skip(f"no reader account: {error}")
    tables = {t.name for t in generate.read_schema(conn)}
    if tables != set(ALLOWED_TABLES):
        conn.close()
        pytest.skip(f"tables missing (run the generators of 'A safe SQL tool'): "
                    f"{sorted(set(ALLOWED_TABLES) - tables)}")  # fmt: skip
    yield conn
    conn.close()


def test_the_dictionary_matches_the_database(reader):
    dictionary = sc.load_dictionary()
    assert sc.check_dictionary(dictionary, generate.read_schema(reader)) == []
    assert sc.check_values(dictionary, conn=reader) == []


def test_samples_are_read_for_every_table_and_hide_personal_data(reader):
    schema = generate.read_schema(reader)
    samples = sc.read_samples(schema, conn=reader)
    assert set(samples) == set(ALLOWED_TABLES)
    assert all(result.row_count == sc.SAMPLE_ROWS for result in samples.values())
    text = sc.build_context(schema, sc.load_dictionary(), sc.LAYERS, samples)
    emails = [row[2] for row in samples["customer_contacts"].rows if row[2]]
    assert emails and not any(email in text for email in emails)
