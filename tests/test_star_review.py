"""Tests for the schema review and the data dictionary, src/orbit/star/review.py
('From a business question to a schema').

Most tests need no database: they build small made-up tables in Python and check that each
rule fires where it should and stays quiet where it should not.

The last test needs the shop's database and is skipped when PostgreSQL cannot be reached. It
creates a small schema with one good and one bad table inside a transaction, reads it back from
the catalog, checks the findings, and throws everything away (ROLLBACK).
"""

import pytest

from orbit.star import review
from orbit.star.review import Column, Table


def good_table() -> Table:
    """A fact table with every rule respected: keys declared, NOT NULL, typed, described."""
    return Table(
        "fact_ad_click",
        columns=[
            Column("click_id", "bigint", False, "Id of the click"),
            Column("user_id", "bigint", False, "Who clicked"),
            Column("date_key", "integer", False, "Day of the click"),
            Column("clicked_at", "timestamp with time zone", False, "Moment of the click"),
            Column("cost", "numeric", False, "Charge in reais"),
        ],
        primary_key=("click_id",),
        foreign_keys={"user_id", "date_key"},
        comment="Grain: one row per click.",
    )


def rules_of(findings, column=None) -> set[str]:
    """The names of the rules found, for one column (or for the whole list)."""
    return {f.rule for f in findings if column is None or f.column == column}


def test_a_good_table_has_no_findings():
    assert review.find_problems([good_table()]) == []


def test_every_rule_fires_on_a_bad_table():
    bad = Table(
        "campaign_report",
        columns=[
            Column("day", "text", True),
            Column("user_id", "bigint", True),
            Column("created", "timestamp without time zone", True),
            Column("payload", "jsonb", True),
            Column("spend", "double precision", True),
            Column("ctr", "numeric", True),
        ],
    )
    findings = review.find_problems([bad])
    assert rules_of(findings) == set(review.RULES)  # every rule at least once
    assert {"no_primary_key", "no_table_comment"} <= rules_of(findings, "")
    assert "date_as_text" in rules_of(findings, "day")
    assert {"key_without_foreign_key", "nullable_foreign_key"} <= rules_of(findings, "user_id")
    assert "timestamp_without_time_zone" in rules_of(findings, "created")
    assert "json_column" in rules_of(findings, "payload")
    assert "money_as_float" in rules_of(findings, "spend")
    assert "stored_ratio" in rules_of(findings, "ctr")


def test_a_column_of_the_own_primary_key_is_not_a_missing_foreign_key():
    table = good_table()
    findings = review.find_problems([table])
    assert "key_without_foreign_key" not in rules_of(findings, "click_id")


def test_a_declared_but_nullable_foreign_key_is_found():
    table = good_table()
    table.columns[1] = Column("user_id", "bigint", True, "Who clicked")
    assert rules_of(review.find_problems([table])) == {"nullable_foreign_key"}


def test_names_that_only_look_alike_are_left_alone():
    # "today" is not a date column, "paid" is not a key, a date typed as date is fine
    table = Table(
        "t",
        columns=[
            Column("today_count", "integer", False, "x"),
            Column("paid", "boolean", False, "x"),
            Column("first_day", "date", False, "x"),
            Column("bid", "numeric", False, "x"),
        ],
        primary_key=("today_count",),
        comment="x",
    )
    assert review.find_problems([table]) == []


def test_the_data_dictionary_lists_every_column_with_its_keys():
    text = review.data_dictionary([good_table()])
    assert text.startswith("### fact_ad_click\n\nGrain: one row per click.")
    assert "| click_id | bigint | no | PK | Id of the click |" in text
    assert "| user_id | bigint | no | FK | Who clicked |" in text
    assert text.count("\n| ") == 1 + 5  # the header and the five columns


def test_the_findings_end_with_a_count_per_rule():
    text = review.format_findings(review.find_problems([Table("x", [Column("ctr", "real", True)])]))
    assert text.splitlines()[0].startswith("x.*: no_primary_key:")
    assert "4 findings" in text
    assert text.splitlines()[-1].split() == ["1", "stored_ratio"]


def shop_connection():
    """Connect to the shop's database, or skip the test if it cannot be reached."""
    psycopg = pytest.importorskip("psycopg")
    from orbit.data.shop_db import connect

    try:
        return connect(connect_timeout=2)
    except (psycopg.OperationalError, SystemExit) as error:  # SystemExit: no password in .env
        pytest.skip(f"no shop database: {error}")


def test_read_schema_from_the_catalog():
    conn = shop_connection()
    try:
        conn.execute(
            """
            CREATE SCHEMA review_test;
            CREATE TABLE review_test.dim_user (user_id bigint PRIMARY KEY);
            COMMENT ON TABLE review_test.dim_user IS 'One row per user';
            COMMENT ON COLUMN review_test.dim_user.user_id IS 'Id';
            CREATE TABLE review_test.events (user_id bigint REFERENCES review_test.dim_user,
                                             payload jsonb);
            """
        )
        tables = review.read_schema(conn, "review_test")
    finally:
        conn.rollback()
        conn.close()
    assert [t.name for t in tables] == ["dim_user", "events"]
    assert tables[0].primary_key == ("user_id",) and tables[0].comment == "One row per user"
    assert tables[1].foreign_keys == {"user_id"}
    findings = review.find_problems(tables)
    assert rules_of(findings, "user_id") == {"no_column_comment", "nullable_foreign_key"}
    assert not [f for f in findings if f.table == "dim_user"]
