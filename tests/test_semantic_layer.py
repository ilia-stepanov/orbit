"""Tests for the semantic layer ('Define a number once: the semantic layer').

The file warehouse/models/marts/_semantic_layer.yml defines Orbit's key numbers once;
src/orbit/pipelines/semantic.py reads it and writes the SQL; the SQL assistant's definitions
of numbers come from it (orbit.text_to_sql.schema_context.choose_numbers).

Most tests need no database: they read the file, compile SQL and compare texts. One runs
`dbt parse` (which never connects) and checks that our reading of the file is dbt's reading.
The last test needs the shop's database with the dbt tables built, and is skipped without it:
it computes every metric of semantic.CHECKS and compares it with the verified queries of the
question library and the handbook's rules on the shop's own tables.
"""

import json
import os
import subprocess
from datetime import date
from decimal import Decimal

import pytest

from orbit.pipelines import semantic, warehouse
from orbit.text_to_sql import schema_context as sc


@pytest.fixture(scope="module")
def layer() -> semantic.Layer:
    return semantic.load_layer()


def test_the_file_defines_the_key_numbers_on_one_table(layer):
    assert set(layer.models) == {"fact_orders"}
    model = layer.models["fact_orders"]
    assert model.primary_entity == "order"
    assert model.entities == {"order": "order_id", "customer": "customer_unique_id"}
    assert model.agg_time_dimension == "purchase_date"
    kinds = {name: m.kind for name, m in layer.metrics.items()}
    assert kinds == {
        "orders": "simple",
        "revenue": "simple",
        "gmv": "simple",
        "orders_not_canceled": "simple",
        "customers": "simple",
        "customers_not_canceled": "simple",
        "delivered_orders": "simple",
        "late_deliveries": "simple",
        "late_delivery_rate": "ratio",
        "average_order_value": "ratio",
        "active_customers": "cumulative",
    }
    # the delivery numbers are counted on the day of the delivery (decision 0006)
    assert layer.metrics["late_deliveries"].time == "delivered_date"
    assert layer.metrics["delivered_orders"].time == "delivered_date"
    assert layer.metrics["revenue"].time == "purchase_date"
    assert layer.metrics["active_customers"].window_days == 90
    for metric in layer.metrics.values():  # every number says what it is, for people
        assert metric.label and len(metric.description) > 40, metric.name


def test_our_reading_of_the_file_is_dbts_reading(layer, tmp_path):
    env = {**os.environ, "POSTGRES_PASSWORD": "not-used-by-parse"}
    env["DBT_SEND_ANONYMOUS_USAGE_STATS"] = "false"
    command = warehouse.dbt_command(
        "parse", "--target-path", str(tmp_path / "target"), "--log-path", str(tmp_path / "logs")
    )
    done = subprocess.run(
        command, check=False, env=env, cwd=tmp_path, capture_output=True, text=True
    )
    assert done.returncode == 0, done.stdout + done.stderr
    manifest = json.loads((tmp_path / "target" / "semantic_manifest.json").read_text())
    assert [m["name"] for m in manifest["semantic_models"]] == ["fact_orders"]
    by_name = {m["name"]: m for m in manifest["metrics"]}
    assert set(by_name) == set(layer.metrics)
    for name, ours in layer.metrics.items():
        theirs = by_name[name]
        assert theirs["type"] == ours.kind, name
        params = theirs["type_params"]
        if ours.kind == "simple":
            agg = params["metric_aggregation_params"]
            assert (agg["agg"], params["expr"]) == (ours.agg, ours.expr), name
            assert agg["agg_time_dimension"] == ours.time, name
            filters = (theirs.get("filter") or {}).get("where_filters", [])
            assert [f["where_sql_template"] for f in filters] == (
                [ours.filter] if ours.filter else []
            )
        elif ours.kind == "ratio":
            assert params["numerator"]["name"] == ours.numerator
            assert params["denominator"]["name"] == ours.denominator
        else:
            cumulative = params["cumulative_type_params"]
            assert cumulative["metric"]["name"] == ours.input_metric
            assert cumulative["window"] == {"count": ours.window_days, "granularity": "day"}
    # the calendar is the time spine MetricFlow needs for the 90-day window
    spines = manifest["project_configuration"]["time_spines"]
    assert [s["primary_column"]["name"] for s in spines] == ["full_date"]


def test_a_filter_becomes_sql_on_the_tables_columns(layer):
    model = layer.models["fact_orders"]
    template = "{{ Dimension('order__order_status') }} <> 'canceled'"
    assert semantic.render_filter(template, model) == "order_status <> 'canceled'"
    assert semantic.render_filter(template, model, alias="t") == "t.order_status <> 'canceled'"
    with pytest.raises(ValueError, match="no dimension"):
        semantic.render_filter("{{ Dimension('order__price') }} > 1", model)
    with pytest.raises(ValueError, match="no dimension"):  # no joins to other models
        semantic.render_filter("{{ Dimension('customer__order_status') }} = 'x'", model)


def test_a_simple_metric_by_month_in_a_half_open_period(layer):
    sql = semantic.compile_sql(
        layer, "gmv", "month", ["customer_state"], date(2018, 1, 1), date(2018, 9, 1)
    )
    assert sql == (
        "SELECT date_trunc('month', purchase_date)::date AS month,\n"
        "       customer_state,\n"
        "       sum(item_revenue) AS gmv\n"
        "FROM analytics.fact_orders\n"
        "WHERE order_status <> 'canceled'\n"
        "  AND purchase_date >= DATE '2018-01-01'\n"
        "  AND purchase_date < DATE '2018-09-01'\n"
        "GROUP BY 1, 2\n"
        "ORDER BY 1, 2"
    )
    one = semantic.compile_sql(layer, "customers", schema="ci_abc")
    assert one == "SELECT count(DISTINCT customer_unique_id) AS customers\nFROM ci_abc.fact_orders"


def test_a_ratio_is_one_pass_with_filters_and_no_division_by_zero(layer):
    sql = semantic.compile_sql(
        layer,
        "late_delivery_rate",
        "month",
        (),
        date(2018, 8, 1),
        date(2018, 9, 1),
        with_parts=True,
    )
    assert "date_trunc('month', delivered_date)::date AS month" in sql
    assert "(count(order_id) FILTER (WHERE is_late))::numeric" in sql
    assert "NULLIF(count(order_id) FILTER (WHERE is_delivered), 0)" in sql
    assert "AS late_deliveries" in sql and "AS delivered_orders" in sql
    assert "delivered_date >= DATE '2018-08-01'" in sql
    assert "AS late_deliveries" not in semantic.compile_sql(layer, "late_delivery_rate")


def test_a_cumulative_metric_counts_the_window_that_ends_with_each_day(layer):
    one = semantic.compile_sql(layer, "active_customers", end=date(2018, 9, 1))
    # 90 days before 2018-09-01 is 2018-06-03: the window is 2018-06-03 ... 2018-08-31
    assert "purchase_date >= DATE '2018-06-03'" in one
    assert "purchase_date < DATE '2018-09-01'" in one
    daily = semantic.compile_sql(
        layer, "active_customers", "day", (), date(2018, 8, 1), date(2018, 9, 1)
    )
    assert "generate_series(DATE '2018-08-01', DATE '2018-09-01' - 1" in daily
    assert "t.purchase_date > s.day::date - 90 AND t.purchase_date <= s.day::date" in daily
    assert "WHERE t.order_status <> 'canceled'" in daily


def test_requests_a_metric_cannot_answer_are_refused(layer):
    with pytest.raises(ValueError, match="needs an end day"):
        semantic.compile_sql(layer, "active_customers")
    with pytest.raises(ValueError, match="per day"):
        semantic.compile_sql(
            layer, "active_customers", "month", (), date(2018, 1, 1), date(2018, 9, 1)
        )
    with pytest.raises(ValueError, match="not a dimension"):
        semantic.compile_sql(layer, "revenue", group_by=["price"])
    with pytest.raises(ValueError, match="unknown grain"):
        semantic.compile_sql(layer, "revenue", grain="hour")
    with pytest.raises(KeyError):
        semantic.compile_sql(layer, "profit")


def test_rows_are_compared_with_days_of_zero_left_out():
    ours = [(date(2018, 1, 1), 5), (date(2018, 1, 2), 0)]
    theirs = [(date(2018, 1, 1), 5), (date(2018, 1, 3), 0)]
    equal, message = semantic.compare_rows(ours, theirs)
    assert equal and "1 ours, 1 reference" in message
    assert not semantic.compare_rows([(date(2018, 1, 1), 5)], [(date(2018, 1, 1), 6)])[0]
    assert semantic.compare_rows([(0.06651431,)], [(0.066514312,)])[0]  # rounded to 6 places


def test_the_scorecard_asks_each_key_number_for_two_months():
    asked = []

    def run(sql):
        asked.append(sql)
        return [(Decimal("0.0665") if "is_late" in sql else Decimal(1000),)]

    card = semantic.scorecard(run, today=date(2018, 9, 1))
    assert len(asked) == 2 * len(semantic.KEY_NUMBERS)
    by_name = {n["metric"]: n for n in card["numbers"]}
    assert by_name["late_delivery_rate"]["shown"] == "6.65%"
    assert by_name["revenue"]["shown"] == "1,000.00 BRL" and by_name["orders"]["shown"] == "1,000"
    # active customers: the 90-day window that ends with each month's last day
    active = [q for q in asked if "count(DISTINCT customer_unique_id)" in q and "canceled" in q]
    assert "purchase_date >= DATE '2018-06-03'" in active[0]
    assert "purchase_date >= DATE '2018-05-03'" in active[1]
    assert semantic.change_text("late_delivery_rate", 0.0665, 0.0134) == "+5.31 points"
    assert semantic.change_text("orders", 6512, 6292) == "+3.5%"
    assert semantic.shown("gmv", None) == "none"


def test_the_table_variant_puts_the_dbt_models_in_front_of_the_query():
    steps = semantic.shop_steps()
    assert [name for name, _ in steps][-1] == "fact_orders"
    names = [name for name, _ in steps]
    assert names.index("int_orders_enriched") < names.index("fact_orders")
    assert names.index("stg_shop__orders") < names.index("int_orders_enriched")
    for _, body in steps:  # only the shop's tables are left: no Jinja, no other schema
        assert "{{" not in body and "analytics" not in body
    query = semantic.with_shop_tables("SELECT count(*) FROM fact_orders", steps)
    assert query.startswith("WITH stg_shop__order_items AS (") and query.endswith("fact_orders")
    merged = semantic.with_shop_tables("with m as (select 1) select * from fact_orders, m", steps)
    assert ",\nm as (select 1) select" in merged and merged.count("WITH ") == 1
    assert semantic.with_shop_tables("SELECT 1 FROM orders", steps) == "SELECT 1 FROM orders"
    from orbit.text_to_sql.safe_sql import check_sql

    assert check_sql(query).ok  # the fence accepts it: it reads only tables of public
    block = semantic.table_block()
    assert "- late_delivery_rate = late_deliveries::numeric / NULLIF(delivered_orders, 0)" in block
    assert "  is_late boolean: delivered on a later DAY than promised" in block


# --- the SQL assistant reads its definitions of numbers from here ----------------------------


def test_the_assistant_reads_the_numbers_from_the_semantic_layer(layer):
    defined = semantic.definitions(layer)
    assert [d["term"] for d in defined][:3] == ["orders", "revenue", "GMV"]
    rate = next(d for d in defined if d["term"] == "late delivery rate")
    assert "month of the delivery" in rate["rule"]  # the rule of decision 0006 is kept
    assert rate["source"].endswith("_semantic_layer.yml, metric late_delivery_rate")
    assert sc.PRODUCT_NUMBERS == "semantic"
    product = sc.load_dictionary(numbers=sc.PRODUCT_NUMBERS)  # what the product reads
    terms = [d.term for d in product.definitions]
    assert "delivery and late" not in terms and "days between two times" in terms
    assert terms.index("orders") == 0  # where "revenue" stood, first in the dictionary
    assert "months and weeks" in terms  # the half-open month stays a convention
    revenue = next(d for d in product.definitions if d.term == "revenue")
    assert "order_payments.payment_value" in revenue.rule


def test_the_old_definitions_stay_word_for_word_for_the_old_variants():
    old = sc.load_dictionary()  # the default: every caller written before gets the old text
    terms = [d.term for d in old.definitions]
    assert terms[:2] == ["revenue", "order value"]
    assert "delivery and late" in terms and "days between two times" not in terms
    assert len(terms) == 14
    with pytest.raises(ValueError, match="numbers must be"):
        sc.load_dictionary(numbers="both")


def test_choose_numbers_puts_the_metrics_where_the_first_replaced_one_stood():
    dictionary = sc.parse_dictionary(
        {
            "definitions": [
                {"term": "clock", "rule": "Brasilia time"},
                {"term": "revenue", "rule": "old", "replaced_by": ["revenue"]},
                {"term": "late", "rule": "old", "replaced_by": ["late_delivery_rate"]},
                {"term": "durations", "rule": "fractions", "added_with": "the semantic layer"},
            ]
        }
    )
    metrics = [{"term": "revenue", "rule": "new", "source": "layer"}]
    new = sc.choose_numbers(dictionary, "semantic", metrics)
    assert [(d.term, d.rule) for d in new.definitions] == [
        ("clock", "Brasilia time"),
        ("revenue", "new"),
        ("durations", "fractions"),
    ]
    old = sc.choose_numbers(dictionary, "dictionary", metrics)
    assert [d.rule for d in old.definitions] == ["Brasilia time", "old", "old"]


# --- with the database (skipped when PostgreSQL or the dbt tables are missing) ---------------


def test_every_metric_gives_the_numbers_orbit_already_trusted(layer):
    psycopg = pytest.importorskip("psycopg")
    from orbit.data.shop_db import connect

    try:
        conn = connect(connect_timeout=2)
    except (psycopg.OperationalError, SystemExit) as error:
        pytest.skip(f"no shop database: {error}")
    with conn:
        conn.read_only = True
        built = conn.execute("SELECT to_regclass('analytics.fact_orders')").fetchone()[0]
        if built is None:
            pytest.skip("the dbt tables are not built in this database")
        results = semantic.run_checks(conn, layer)
    assert len(results) == len(semantic.CHECKS)
    for result in results:
        assert result["equal"], f"{result['what']}: {result['message']}"
