"""Tests for src/orbit/star/build.py, the first build of the star schema.

The page is 'A star schema for the shop'.

Most tests need no database: they check the date keys, Easter and the holidays, the order of the
build's steps, that every table the build creates is one it also deletes, and that the
practice queries of sql/129-a-star-schema-for-the-shop/ come in pairs.

The last test needs the shop's database and is skipped when PostgreSQL cannot be reached. It
runs the whole build twice inside one transaction, checks that both runs give the same tables
(the build is idempotent) and that each business question gives the same rows from the shop's
tables and from the star, and then throws everything away (ROLLBACK): the database is left
exactly as it was.
"""

import importlib.util
import re
from datetime import date
from pathlib import Path

import pytest

from orbit.star import build

PROJECT = Path(__file__).resolve().parents[1]
FOLDER = PROJECT / "sql" / "129-a-star-schema-for-the-shop"


def load_compare():
    """Import compare.py from its folder (the folder name has hyphens, so no plain import)."""
    spec = importlib.util.spec_from_file_location("compare_129", FOLDER / "compare.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def sql_steps() -> list[str]:
    """The SQL text of every step of the build (one step is a Python function: left out)."""
    return [sql for _, sql in build.STEPS if isinstance(sql, str)]


def test_date_key_is_yyyymmdd_and_sorts_like_the_dates():
    assert build.date_key(date(2017, 11, 24)) == 20171124
    days = [date(2016, 12, 31), date(2017, 1, 1), date(2017, 2, 1), date(2017, 11, 24)]
    assert sorted(days, key=build.date_key) == days


def test_easter_and_black_friday_on_known_dates():
    # Easter Sundays from the church calendar; Black Fridays as the shop's data shows them
    assert build.easter_sunday(2016) == date(2016, 3, 27)
    assert build.easter_sunday(2017) == date(2017, 4, 16)
    assert build.easter_sunday(2018) == date(2018, 4, 1)
    assert build.easter_sunday(2024) == date(2024, 3, 31)
    assert build.black_friday(2016) == date(2016, 11, 25)
    assert build.black_friday(2017) == date(2017, 11, 24)
    assert build.black_friday(2018) == date(2018, 11, 23)


def test_the_special_days_of_2017():
    days = build.special_days(2017, 2017)
    holidays = {day: name for day, name, _ in days if name}
    events = {day: name for day, _, name in days if name}
    assert len(holidays) == 9  # 8 national holidays and Good Friday
    assert holidays[date(2017, 4, 14)] == "Good Friday"
    assert holidays[date(2017, 10, 12)] == "Our Lady of Aparecida"
    assert date(2017, 11, 20) not in holidays  # national only since 2023
    assert events == {
        date(2017, 2, 27): "Carnival",
        date(2017, 2, 28): "Carnival",
        date(2017, 11, 24): "Black Friday",
    }
    assert len(build.special_days(2016, 2018)) == 3 * 12  # 9 holidays + 3 event days a year


def test_the_steps_run_in_a_sensible_order():
    names = [name for name, _ in build.STEPS]
    assert names[0].startswith("start")
    staging = max(i for i, n in enumerate(names) if n.startswith("staging"))
    dims = [i for i, n in enumerate(names) if n.startswith("dim_")]
    fact = names.index("fact_order_items")
    assert staging < min(dims) and max(dims) < fact
    assert names.index("fact_order_items: foreign keys") == fact + 1
    assert names[-1] == "statistics"


def test_every_table_created_is_a_table_the_build_owns_and_deletes():
    created = set()
    for sql in sql_steps():
        created |= set(re.findall(r"CREATE TABLE star\.(\w+)", sql))
    assert created == set(build.TABLES)
    for table in build.TABLES:
        assert f"star.{table}" in build.STEP_START
    assert build.TABLES[0] == "fact_order_items"  # deleted first: it points to the others


def test_the_fact_table_has_a_foreign_key_to_every_dimension():
    dimensions = {t for t in build.TABLES if t.startswith("dim_")}
    referenced = set(re.findall(r"REFERENCES star\.(\w+)", build.STEP_FACT_KEYS))
    assert referenced == dimensions
    # three dates, one calendar: dim_date plays three roles
    assert build.STEP_FACT_KEYS.count("REFERENCES star.dim_date") == 3


def test_the_staging_tables_vanish_at_commit():
    for sql in sql_steps():
        for table in re.findall(r"CREATE TEMPORARY TABLE (\w+)", sql):
            assert table.startswith("stg_")
            assert f"{table} ON COMMIT DROP" in sql


def test_the_practice_queries_come_in_pairs():
    compare = load_compare()
    queries = compare.read_named_queries(FOLDER / "questions.sql")
    queries.update(compare.read_named_queries(FOLDER / "snowflake.sql"))
    for pair in ("q1", "q2", "q3", "q4"):
        assert {f"{pair}_shop", f"{pair}_star"} <= set(queries)
    assert {"q5_snowflake", "q5_star", "q4_trap"} <= set(queries)
    assert "CREATE TEMPORARY TABLE flat_product" in compare.setup_sql(FOLDER / "snowflake.sql")
    assert compare.count_joins("SELECT 1 FROM a JOIN b ON x LEFT JOIN c ON y") == 2
    assert compare.count_lines("-- note\nSELECT 1\n\nFROM t") == 2


def test_the_holidays_of_the_shop_query_are_the_holidays_of_the_build():
    queries = load_compare().read_named_queries(FOLDER / "questions.sql")
    in_query = set(re.findall(r"date '(\d{4}-\d\d-\d\d)'", queries["q3_shop"]))
    built = {day.isoformat() for day, name, _ in build.special_days(2017, 2017) if name}
    assert in_query == built


def shop_connection():
    """Connect to the shop's database, or skip the test if it cannot be reached."""
    psycopg = pytest.importorskip("psycopg")
    from orbit.data.shop_db import connect

    try:
        return connect(connect_timeout=2)
    except (psycopg.OperationalError, SystemExit) as error:  # SystemExit: no password in .env
        pytest.skip(f"no shop database: {error}")


FINGERPRINT = """
SELECT md5(string_agg(f::text, '|' ORDER BY order_id, order_item_id))
FROM star.fact_order_items AS f
"""


def test_build_twice_gives_the_same_star_and_the_same_answers():
    conn = shop_connection()
    try:
        # psycopg starts a transaction at the first command; nothing is committed.
        first = build.build(conn)
        first_print = conn.execute(FINGERPRINT).fetchone()[0]
        second = build.build(conn)
        second_print = conn.execute(FINGERPRINT).fetchone()[0]
        compare = load_compare()
        queries = compare.read_named_queries(FOLDER / "questions.sql")
        answers = {name: conn.execute(sql).fetchall() for name, sql in queries.items()}
        special = conn.execute(
            "SELECT count(*) FILTER (WHERE is_holiday), count(shop_event) FROM star.dim_date"
        ).fetchone()
    finally:
        conn.rollback()
        conn.close()
    assert first == second and first_print == second_print
    assert first["fact_order_items"] == 112650
    assert first["dim_customer"] == 96096  # people, not customer_ids (99,441)
    assert first["dim_date"] == 1096  # every day of 2016, 2017 and 2018
    assert special == (27, 9)  # 9 holidays and 3 shop event days in each of the 3 years
    for pair in ("q1", "q2", "q3", "q4"):
        assert answers[f"{pair}_shop"] == answers[f"{pair}_star"], pair
