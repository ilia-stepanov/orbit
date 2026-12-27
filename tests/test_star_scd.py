"""Tests for src/orbit/star/scd.py, the customer history (a slowly changing dimension of type 2).

The page is 'History: slowly changing dimensions'.

Most tests need no database: they play small made-up histories through the Python twins of
the SQL (versions_from_history for the full rebuild, load_batch for the day-by-day load,
load_type1 and load_type3), and they check the SQL text: the open end, the half-open
condition, the two steps close-then-open, the keys from the key map.

The last test needs the shop's database and is skipped when PostgreSQL cannot be reached. It
builds the star and its keys, loads the history day by day up to the end of March 2017,
checks it, loads a day again, rebuilds it in one go and compares, also with an empty key map;
then it throws everything away (ROLLBACK): the database is left exactly as it was.
"""

import random
from datetime import datetime, timedelta

import pytest

from orbit.star import build, keys, scd

SP = ("03533", "sao paulo", "SP")
SC = ("88371", "navegantes", "SC")
CE = ("62800", "aracati", "CE")
T1, T2, T3 = (
    datetime(2017, 5, 30, 9, 39, 34),
    datetime(2017, 9, 13, 14, 55, 27),
    datetime(2017, 11, 10, 13, 55),
)
PERSON = [("d44", T1, SP), ("d44", T2, SC), ("d44", T3, CE)]


def by_day(rows):
    """Split rows (key, moment, values) into batches, one per day, in time order."""
    days = {}
    for row in rows:
        days.setdefault(row[1].date(), []).append(row)
    return [days[d] for d in sorted(days)]


def load_all(batches):
    """Load batches one after the other into an empty type 2 table."""
    table = []
    for batch in batches:
        table, _ = scd.load_batch(table, batch)
    return table


def test_three_addresses_give_three_half_open_versions():
    versions = scd.versions_from_history(PERSON)
    assert [(v.attrs, v.valid_from, v.valid_to, v.number) for v in versions] == [
        (SP, T1, T2, 1),
        (SC, T2, T3, 2),
        (CE, T3, scd.END_OF_TIME, 3),
    ]
    # half-open: each version ends exactly where the next starts, and only the last is current
    assert [v.is_current for v in versions] == [False, False, True]


def test_an_unchanged_address_makes_no_new_version_but_going_back_does():
    rows = [("a", T1, SP), ("a", T1 + timedelta(days=1), SP), ("a", T2, SC), ("a", T3, SP)]
    versions = scd.versions_from_history(rows)
    assert [v.attrs for v in versions] == [SP, SC, SP]  # A, B, A: three versions, not two
    assert versions[0].valid_to == T2  # the second SP order did not cut the first version


def test_day_by_day_gives_the_same_table_as_a_full_rebuild():
    rng = random.Random(132)
    addresses = [SP, SC, CE]
    rows = []
    for person in range(40):
        moment = datetime(2017, 1, 1) + timedelta(hours=rng.randrange(0, 2000))
        for _ in range(rng.randrange(1, 6)):
            rows.append((f"p{person}", moment, rng.choice(addresses)))
            moment += timedelta(hours=rng.choice([0.2, 3, 30, 300]))  # some on the same day
    assert load_all(by_day(rows)) == scd.versions_from_history(rows)


def test_loading_the_same_batch_again_changes_nothing():
    batches = by_day(PERSON)
    table = load_all(batches)
    again, counts = scd.load_batch(table, batches[-1])
    assert again == table and counts == {"skipped": 0, "closed": 0, "opened": 0}
    # an OLDER batch, loaded again after newer ones: its rows are older than the current
    # version, so they are skipped
    again, counts = scd.load_batch(table, batches[0])
    assert again == table and counts == {"skipped": 1, "closed": 0, "opened": 0}


def test_two_changes_on_one_day_close_one_version_and_open_two():
    table, _ = scd.load_batch([], [("a", T1, SP)])
    day = [("a", T2, SC), ("a", T2 + timedelta(minutes=12), CE)]
    table, counts = scd.load_batch(table, day)
    assert counts == {"skipped": 0, "closed": 1, "opened": 2}
    assert [(v.attrs, v.valid_to) for v in table] == [
        (SP, T2),
        (SC, T2 + timedelta(minutes=12)),  # opened and closed in the same batch
        (CE, scd.END_OF_TIME),
    ]


def test_type_1_keeps_only_the_newest_and_type_3_one_step_back():
    assert scd.load_type1({}, PERSON) == {"d44": CE}
    type3 = scd.load_type3({}, PERSON[:2])
    assert type3 == {"d44": (SC, SP)}
    type3 = scd.load_type3(type3, PERSON[2:])
    assert type3 == {"d44": (CE, SC)}  # SP is gone for good
    assert scd.load_type3(type3, [("d44", T3, CE)]) == type3  # no change, nothing moves


def test_the_open_end_is_a_real_date_not_null():
    assert scd.END_OF_TIME == datetime(9999, 12, 31)
    assert "9999-12-31" in scd.END_SQL
    assert "valid_to timestamp NOT NULL" in scd.STEP_TABLES
    assert "CHECK (is_current = (valid_to = '9999-12-31'::timestamp))" in scd.STEP_TABLES


def test_the_history_is_guarded_at_the_door():
    sql = scd.STEP_TABLES
    assert "UNIQUE (customer_unique_id, valid_from)" in sql  # the business key of a version
    assert "CHECK (valid_from < valid_to)" in sql
    assert "WHERE is_current" in sql and "CREATE UNIQUE INDEX" in sql  # one current each
    assert "customer_version_key integer PRIMARY KEY" in sql
    assert f"VALUES\n    ({keys.UNKNOWN}, {keys.UNKNOWN}" in sql  # the unknown row


def test_close_with_merge_then_open_with_insert():
    close, open_ = scd.STEP_CLOSE, scd.insert_versions_sql("stg_changes")
    assert close.strip().startswith("MERGE INTO star.dim_customer_history")
    assert "WHEN MATCHED THEN\n    UPDATE SET valid_to = s.valid_from, is_current = false" in close
    assert "INSERT" not in close  # one MERGE cannot both close and insert for the same row
    assert "DISTINCT ON (customer_unique_id)" in close  # at most one source row per target row
    assert open_.strip().startswith("INSERT INTO star.dim_customer_history")


def test_changes_are_found_with_lag_and_compared_with_is_distinct_from():
    for sql in (scd.STEP_CHANGES, scd.rebuild_sql()):
        assert "lag(zip_code_prefix) OVER w" in sql
        assert "IS DISTINCT FROM (zip_code_prefix, city, state)" in sql
        assert f"lead(purchased_at, 1, {scd.END_SQL})" in sql
    assert "b.purchased_at >= c.valid_from" in scd.STEP_CHANGES  # older rows are skipped


def test_version_keys_come_from_the_key_map_and_survive_the_build():
    sql = scd.register_sql("stg_changes")
    assert f"'{scd.VERSION_DIMENSION}'" in sql and "WHERE NOT EXISTS" in sql
    assert "nextval" not in sql and "serial" not in scd.STEP_TABLES
    assert "ORDER BY n.valid_from, n.business_key" in sql  # same numbers day by day or at once
    assert "dim_customer_history" not in build.TABLES
    assert "customer_history_loads" not in build.TABLES


def test_every_check_compares_with_the_half_open_condition():
    found = {what: sql for what, sql, _ in scd.CHECKS}
    sql = found["orders whose version has another address"]
    assert "h.valid_from <= f.purchased_at AND f.purchased_at < h.valid_to" in sql
    assert "rows different from a full rebuild" in found


def shop_connection():
    """Connect to the shop's database, or skip the test if it cannot be reached."""
    psycopg = pytest.importorskip("psycopg")
    from orbit.data.shop_db import connect

    try:
        return connect(connect_timeout=2)
    except (psycopg.OperationalError, SystemExit) as error:  # SystemExit: no password in .env
        pytest.skip(f"no shop database: {error}")


def test_day_by_day_equals_rebuild_and_a_second_run_changes_nothing():
    from datetime import date

    until = date(2017, 3, 31)
    conn = shop_connection()
    try:
        # psycopg starts a transaction at the first command; nothing is committed.
        build.build(conn)
        keys.apply(conn)
        scd.prepare(conn)
        conn.execute(f"TRUNCATE {scd.HISTORY}, {scd.LOADS}")
        conn.execute(f"DELETE FROM star.key_map WHERE dimension = '{scd.VERSION_DIMENSION}'")
        conn.execute(scd.STEP_TABLES)  # the unknown row again
        loaded = scd.catch_up(conn, until)
        checks = scd.check(conn)
        print_1 = conn.execute(scd.FINGERPRINT).fetchone()[0]
        conn.execute(scd.feed_sql(only=until))
        again = scd.load_day(conn, until)
        print_2 = conn.execute(scd.FINGERPRINT).fetchone()[0]
        assert scd.catch_up(conn, until) == []  # every day is in the log already
        scd.rebuild(conn, until)
        print_3 = conn.execute(scd.FINGERPRINT).fetchone()[0]
        conn.execute(f"DELETE FROM star.key_map WHERE dimension = '{scd.VERSION_DIMENSION}'")
        scd.rebuild(conn, until)  # from an empty key map: the same numbers again
        print_4 = conn.execute(scd.FINGERPRINT).fetchone()[0]
        d44 = conn.execute(
            f"SELECT count(*) FROM {scd.HISTORY} WHERE customer_unique_id LIKE 'd44ccec1%'"
        ).fetchone()[0]
    finally:
        conn.rollback()
        conn.close()
    assert len(loaded) > 100 and sum(d["opened"] for d in loaded) > 1000
    assert all(found == expected for _, found, expected in checks)
    assert again["closed"] == 0 and again["opened"] == 0
    assert print_1 == print_2 == print_3 == print_4
    assert d44 == 0  # their first order is in May 2017, after the end of the load
