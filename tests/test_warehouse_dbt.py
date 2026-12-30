"""Tests for the dbt project in warehouse/ and src/orbit/pipelines/warehouse.py.

The pages are 'dbt: SQL as code' and 'Tests, contracts and snapshots in dbt' (the tests,
contracts, snapshot and replay at the end of the first group).

The first tests need no database: `dbt parse` reads the project (it never connects, so a
made-up password is enough) and writes its manifest (target/manifest.json, dbt's description
of every model and of what each one reads); the tests check that the project has the layers,
the schemas and the references the page describes. Others render the Easter macro with Jinja
and compare its arithmetic with the Python of src/orbit/star/build.py.

The last two tests need the shop's database and are skipped when PostgreSQL cannot be reached.
One runs the macros' SQL for 300 years and compares with build.py; the other checks that
compare_table() sees equal tables, a changed row and a changed type, on two small schemas made
inside a transaction that is rolled back: the database is left exactly as it was.
"""

import json
import os
import re
import subprocess
import sys
from datetime import date, datetime
from pathlib import Path

import jinja2
import pytest

from orbit.pipelines import warehouse
from orbit.star import build, scd

PROJECT = Path(__file__).resolve().parents[1]
DBT_PROJECT = PROJECT / "warehouse"

MARTS = {"dim_customer", "dim_product", "dim_seller", "dim_date", "dim_order_profile"}
MARTS |= {"fact_order_items"}
# One more mart, not part of the star: the table of the semantic layer ('Define a number once:
# the semantic layer'), one row per order, which the key numbers are counted from.
SEMANTIC_MARTS = {"fact_orders"}
EPHEMERAL = "int_customer_addresses_as_of"  # never built; pasted into the snapshot's query


@pytest.fixture(scope="module")
def manifest(tmp_path_factory) -> dict:
    """Run `dbt parse` into a temporary folder and return the manifest it writes, as a dict."""
    out = tmp_path_factory.mktemp("dbt")
    env = {
        **os.environ,
        "POSTGRES_PASSWORD": "not-used-by-parse",  # parse never connects
        "DBT_SEND_ANONYMOUS_USAGE_STATS": "false",
    }
    command = warehouse.dbt_command(
        "parse", "--target-path", str(out / "target"), "--log-path", str(out / "logs")
    )
    done = subprocess.run(command, check=False, env=env, cwd=out, capture_output=True, text=True)
    assert done.returncode == 0, done.stdout + done.stderr
    return json.loads((out / "target" / "manifest.json").read_text())


def models(manifest: dict) -> dict[str, dict]:
    """The models of the manifest by their name."""
    return {n["name"]: n for n in manifest["nodes"].values() if n["resource_type"] == "model"}


def parents(manifest: dict, name: str) -> set[str]:
    """The names of what a model reads: other models (ref) and sources (source)."""
    node = models(manifest)[name]
    return {p.split(".")[-1] for p in manifest["parent_map"][node["unique_id"]]}


def test_the_project_has_three_layers_and_the_six_tables_of_the_star(manifest):
    by_name = models(manifest)
    layers = {n: node["fqn"][1] for n, node in by_name.items()}  # fqn: project, folder, name
    assert {n for n, layer in layers.items() if layer == "marts"} == MARTS | SEMANTIC_MARTS
    assert sum(layer == "staging" for layer in layers.values()) == 7
    # 4 views, and the ephemeral model that the snapshot reads
    assert sum(layer == "intermediate" for layer in layers.values()) == 5
    # the marts are exactly the tables of the Python build
    assert MARTS == set(build.TABLES) == set(warehouse.TABLES)


def test_each_layer_builds_into_its_own_schema_never_public_or_star(manifest):
    expected = {"staging": "analytics_staging", "intermediate": "analytics_intermediate"}
    expected["marts"] = "analytics"
    for node in models(manifest).values():
        assert node["schema"] == expected[node["fqn"][1]]
        kind = node["config"]["materialized"]
        if node["name"] == EPHEMERAL:
            assert kind == "ephemeral"
        else:
            assert kind == ("table" if node["fqn"][1] == "marts" else "view")


def test_only_staging_reads_the_sources_one_table_each(manifest):
    sources = {s["name"] for s in manifest["sources"].values()}
    assert len(sources) == 7
    for name, node in models(manifest).items():
        read = parents(manifest, name)
        if node["fqn"][1] == "staging":
            assert len(read) == 1 and read <= sources, name
        else:
            assert not read & sources, f"{name} reads a source directly"


def test_the_refs_draw_the_graph_of_the_page(manifest):
    assert parents(manifest, "fact_order_items") == {
        "stg_shop__order_items",
        "int_orders_enriched",
        "dim_order_profile",
    }
    assert parents(manifest, "dim_date") == {"int_orders_enriched", "int_special_days"}
    assert parents(manifest, "int_orders_enriched") == {
        "stg_shop__orders",
        "stg_shop__customers",
        "int_payments_rolled_up_to_orders",
    }
    # dim_product: the category rule needs the translation
    assert "stg_shop__category_translation" in parents(manifest, "dim_product")


def test_the_two_macros_are_used_where_the_page_says(manifest):
    macros = {
        m["name"] for m in manifest["macros"].values() if m["package_name"] == "orbit_warehouse"
    }
    assert {"date_key", "easter_sunday", "black_friday"} <= macros
    depends = {name: node["depends_on"]["macros"] for name, node in models(manifest).items()}
    assert "macro.orbit_warehouse.date_key" in depends["fact_order_items"]
    assert "macro.orbit_warehouse.date_key" in depends["dim_date"]
    assert "macro.orbit_warehouse.easter_sunday" in depends["int_special_days"]


# ---------------------------------------------------------------------------------------------
# Tests, contracts and the snapshot ('Tests, contracts and snapshots in dbt'), from the manifest
# ---------------------------------------------------------------------------------------------


def data_tests(manifest: dict) -> list[dict]:
    """Every data test of the manifest (generic and singular)."""
    return [n for n in manifest["nodes"].values() if n["resource_type"] == "test"]


def test_every_mart_has_an_enforced_contract_with_a_type_for_every_column(manifest):
    for name in MARTS | SEMANTIC_MARTS:
        node = models(manifest)[name]
        assert node["config"]["contract"]["enforced"], name
        assert node["columns"], name
        for column in node["columns"].values():
            assert column["data_type"], f"{name}.{column['name']} has no data_type"
    # the money keeps the type of build.py, numeric(10, 2)
    fact = models(manifest)["fact_order_items"]["columns"]
    assert fact["price"]["data_type"] == fact["freight_value"]["data_type"] == "numeric(10, 2)"


def test_the_keys_of_build_py_are_constraints(manifest):
    by_name = models(manifest)

    def column_constraints(model: str, column: str) -> set[str]:
        return {c["type"] for c in by_name[model]["columns"][column]["constraints"]}

    keys = {
        "dim_customer": "customer_unique_id",
        "dim_product": "product_id",
        "dim_seller": "seller_id",
        "dim_date": "date_key",
        "dim_order_profile": "order_profile_key",
    }
    for model, key in keys.items():
        assert "primary_key" in column_constraints(model, key), model
    fact_level = by_name["fact_order_items"]["constraints"]
    assert {"type": "primary_key", "columns": ["order_id", "order_item_id"]}.items() <= (
        fact_level[0].items()
    )
    profile = by_name["dim_order_profile"]["constraints"][0]
    assert profile["type"] == "unique"
    assert profile["columns"] == ["order_status", "payment_types", "paid_in_installments"]
    # NULL only where build.py allows it: the delivery date of an undelivered order
    fact = by_name["fact_order_items"]["columns"]
    nullable = {c for c in fact if "not_null" not in column_constraints("fact_order_items", c)}
    assert nullable == {"delivered_date_key"}
    # no foreign key constraint: rebuilding a dimension alone would drop it (see the page)
    for node in by_name.values():
        every = node["constraints"] + [
            c for col in node["columns"].values() for c in col["constraints"]
        ]
        assert all(c["type"] != "foreign_key" for c in every), node["name"]


def test_each_foreign_key_of_build_py_is_a_relationships_test(manifest):
    # build.py: ADD FOREIGN KEY (column) REFERENCES star.table
    expected = set(
        re.findall(r"FOREIGN KEY \((\w+)\) REFERENCES star\.(\w+)", build.STEP_FACT_KEYS)
    )
    assert len(expected) == 7
    found = set()
    for test in data_tests(manifest):
        meta = test.get("test_metadata") or {}
        if meta.get("name") == "relationships":
            assert test["attached_node"] == "model.orbit_warehouse.fact_order_items"
            to = re.fullmatch(r"ref\('(\w+)'\)", meta["kwargs"]["to"]).group(1)
            found.add((test["column_name"], to))
    assert found == expected


def test_the_reconciliation_has_the_seven_checks_of_build_py(manifest):
    singular = [t for t in data_tests(manifest) if t["name"] == "star_reconciles_with_the_shop"]
    assert len(singular) == 1
    test = singular[0]
    for what, _, _ in build.CHECKS:
        assert f"'{what}'" in test["raw_code"], what
    assert test["config"]["severity"].lower() == "error"
    read = {p.split(".")[-1] for p in test["depends_on"]["nodes"]}
    assert {"fact_order_items", "dim_customer", "dim_product", "dim_seller"} <= read
    # the shop's side reads the sources themselves, not the staging views
    assert {"order_items", "customers", "products", "sellers"} <= read
    assert not any(name.startswith("stg_") for name in read)


def test_allowed_values_and_the_warn_threshold(manifest):
    by_test = {t["name"]: t for t in data_tests(manifest)}
    states = by_test["dim_customer_state_is_a_brazilian_state"]["test_metadata"]["kwargs"]
    assert len(states["values"]) == 27
    sellers = by_test["dim_seller_state_is_a_brazilian_state"]["test_metadata"]["kwargs"]
    assert sellers["values"] == states["values"]
    statuses = by_test["dim_order_profile_order_status_is_known"]["test_metadata"]["kwargs"]
    assert len(statuses["values"]) == 8
    category = by_test["not_null_dim_product_category_portuguese"]["config"]
    assert (category["warn_if"], category["error_if"]) == (">700", ">3000")
    # the fan-out guard: one row per order where three marts read it
    assert "unique_int_orders_enriched_order_id" in by_test


def test_the_snapshot_keeps_the_addresses_like_scd_py(manifest):
    snapshots = [n for n in manifest["nodes"].values() if n["resource_type"] == "snapshot"]
    assert [s["name"] for s in snapshots] == ["customer_addresses_snapshot"]
    config = snapshots[0]["config"]
    assert config["strategy"] == "check"
    assert config["unique_key"] == "customer_unique_id"
    assert tuple(config["check_cols"]) == scd.TRACKED  # the type 2 columns of scd.py
    assert config["updated_at"] == "address_since"
    assert "9999-12-31" in config["dbt_valid_to_current"]  # scd.py's open end
    assert snapshots[0]["schema"] == "analytics_snapshots"  # not the replay's schema
    assert snapshots[0]["depends_on"]["nodes"] == [f"model.orbit_warehouse.{EPHEMERAL}"]


def test_the_unit_tests_check_two_models(manifest):
    tested = {u["model"] for u in manifest["unit_tests"].values()}
    assert tested == {"int_payments_rolled_up_to_orders", EPHEMERAL}


def test_replay_nights_end_after_the_last_order():
    first, last = date(2016, 9, 4), date(2016, 9, 10)
    assert warehouse.replay_nights(first, last, 3) == [
        date(2016, 9, 5),
        date(2016, 9, 8),
        date(2016, 9, 11),
    ]
    nightly = warehouse.replay_nights(first, last, 1)
    assert len(nightly) == 7 and nightly[-1] == date(2016, 9, 11)
    assert warehouse.replay_nights(first, last, 30) == [date(2016, 9, 5), date(2016, 9, 11)]


def test_compare_history_counts_the_versions_a_snapshot_missed():
    t = [datetime(2017, m, 1) for m in range(1, 5)]
    a, b = ("01001", "sao paulo", "SP"), ("20000", "rio de janeiro", "RJ")
    # scd.py sees every order: p lives at a, moves to b, comes back to a; q never moves
    feed = [("p", t[0], a), ("p", t[1], b), ("p", t[2], a), ("q", t[0], b)]
    reference = scd.versions_from_history(feed)
    end = scd.END_OF_TIME
    # a nightly snapshot saw everything
    nightly = [("p", *a, t[0], t[1]), ("p", *b, t[1], t[2]), ("p", *a, t[2], end)]
    nightly.append(("q", *b, t[0], end))
    same = warehouse.compare_history(nightly, reference)
    assert (same.both, same.only_reference, same.only_snapshot) == (4, 0, 0)
    # a snapshot that ran before t[1] and after t[2] never saw b: p looks as if never moved
    sparse = [("p", *a, t[0], end), ("q", *b, t[0], end)]
    missed = warehouse.compare_history(sparse, reference)
    assert (missed.both, missed.only_reference, missed.only_snapshot) == (1, 3, 1)
    assert (missed.people_changed, missed.people_missed) == (1, 1)


def render_macro(name: str, *args: str) -> str:
    """Render one macro of warehouse/macros/brazil_calendar.sql with plain Jinja, as dbt would."""
    source = (DBT_PROJECT / "macros" / "brazil_calendar.sql").read_text()
    template = jinja2.Environment().from_string(source)
    return str(getattr(template.module, name)(*args)).strip()


def test_the_easter_macro_does_the_arithmetic_of_build_py():
    # The SQL is make_date(year, n / 31, n % 31 + 1) with whole numbers that are never
    # negative, so Python's // gives the same results as PostgreSQL's /.
    def make_date(year, month, day):
        return date(year, month, day)

    for year in range(1700, 2300):
        sql = render_macro("easter_sunday", str(year))
        assert sql.startswith("make_date(")
        python = sql.replace("/", "//")
        assert eval(python, {"make_date": make_date}) == build.easter_sunday(year), year


def test_the_list_of_tables_matches_the_python_build():
    assert warehouse.TABLES == build.TABLES


def test_dbt_command_points_to_the_project():
    command = warehouse.dbt_command("build", "--select", "+dim_date")
    assert command[1:4] == ["build", "--select", "+dim_date"]
    assert command[-4:] == ["--project-dir", str(DBT_PROJECT), "--profiles-dir", str(DBT_PROJECT)]
    assert Path(command[0]).parent == Path(sys.executable).parent


def test_a_comparison_is_equal_only_when_everything_agrees():
    assert warehouse.Comparison("t", True, 5, 5, 0, 0).equal
    assert not warehouse.Comparison("t", True, 5, 5, 1, 1).equal  # one row changed
    assert not warehouse.Comparison("t", True, 5, 6, 0, 1).equal  # one row more
    assert not warehouse.Comparison("t", False, 5, 5, -1, -1).equal  # other columns


# ---------------------------------------------------------------------------------------------
# With the database (skipped when PostgreSQL cannot be reached).
# ---------------------------------------------------------------------------------------------


def shop_connection():
    """Connect to the shop's database, or skip the test if it cannot be reached."""
    psycopg = pytest.importorskip("psycopg")
    from orbit.data.shop_db import connect

    try:
        return connect(connect_timeout=2)
    except (psycopg.OperationalError, SystemExit) as error:  # SystemExit: no password in .env
        pytest.skip(f"no shop database: {error}")


def test_the_calendar_macros_give_the_dates_of_build_py_in_postgresql():
    sql = (
        f"SELECT y, {render_macro('easter_sunday', 'y')}, {render_macro('black_friday', 'y')} "
        "FROM generate_series(1900, 2199) AS y"
    )
    with shop_connection() as conn:
        rows = conn.execute(sql).fetchall()
    assert len(rows) == 300
    for year, easter, black_friday in rows:
        assert easter == build.easter_sunday(year), year
        assert black_friday == build.black_friday(year), year


def test_compare_table_sees_equal_rows_a_changed_row_and_a_changed_type():
    conn = shop_connection()
    try:
        # Two tiny schemas inside the open transaction; ROLLBACK below removes them.
        conn.execute("CREATE SCHEMA test_left; CREATE SCHEMA test_right;")
        for schema in ("test_left", "test_right"):
            conn.execute(
                f"CREATE TABLE {schema}.dim_seller AS "
                "SELECT * FROM (VALUES ('a', 1), ('b', 2), ('b', 2)) AS t(seller_id, n)"
            )
        same = warehouse.compare_table(conn, "dim_seller", "test_left", "test_right")
        assert same.equal and same.left_rows == 3

        # One copy of the duplicated row changes: EXCEPT ALL counts copies, so it is seen.
        conn.execute(
            "UPDATE test_right.dim_seller SET n = 3 WHERE ctid = "
            "(SELECT min(ctid) FROM test_right.dim_seller WHERE seller_id = 'b')"
        )
        changed = warehouse.compare_table(conn, "dim_seller", "test_left", "test_right")
        assert (changed.only_left, changed.only_right, changed.equal) == (1, 1, False)

        # Same values, other type: the columns differ, and the tables are not equal.
        conn.execute("ALTER TABLE test_right.dim_seller ALTER COLUMN n TYPE bigint")
        retyped = warehouse.compare_table(conn, "dim_seller", "test_left", "test_right")
        assert not retyped.same_columns and not retyped.equal
    finally:
        conn.rollback()
        conn.close()
