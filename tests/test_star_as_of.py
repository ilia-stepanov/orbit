"""Tests for src/orbit/star/as_of.py: each order item points to the customer version of its time.

The page is 'The right version at the right time'.

Most tests need no database: they play small made-up histories through the Python twins of
the SQL (matching_versions for the range condition, latest_version for LATERAL ... LIMIT 1,
placeholders_needed for late customers), and they check the SQL text: the half-open condition,
-1 for "none found", an UPDATE that writes only what differs, placeholders filled in place.

The last test needs the shop's database and is skipped when PostgreSQL cannot be reached. It
builds the star, its keys and the history, gives every item its version key, checks, runs the
job again (0 rows), loads a made-up late order and a made-up order of an unknown customer,
then throws everything away (ROLLBACK): the database is left exactly as it was.
"""

import random
from datetime import datetime, timedelta

import pytest

from orbit.star import as_of, build, keys, scd

SP = ("03533", "sao paulo", "SP")
SC = ("88371", "navegantes", "SC")
CE = ("62800", "aracati", "CE")
T1, T2, T3 = (
    datetime(2017, 5, 30, 9, 39, 34),
    datetime(2017, 9, 13, 14, 55, 27),
    datetime(2017, 11, 10, 13, 55),
)
HISTORY = scd.versions_from_history([("d44", T1, SP), ("d44", T2, SC), ("d44", T3, CE)])


def test_the_moment_of_a_change_finds_only_the_new_version():
    found = as_of.matching_versions(HISTORY, "d44", T2)
    assert [v.attrs for v in found] == [SC]  # half-open: T2 ends SP (excluded), starts SC


def test_a_closed_range_finds_two_versions_at_the_moment_of_a_change():
    found = as_of.matching_versions(HISTORY, "d44", T2, closed_end=True)
    assert [v.attrs for v in found] == [SP, SC]  # the order would be counted twice


def test_every_moment_between_finds_exactly_one_version():
    for t, expected in [(T1, SP), (T2 - timedelta(seconds=1), SP), (T3 - timedelta(days=1), SC)]:
        assert [v.attrs for v in as_of.matching_versions(HISTORY, "d44", t)] == [expected]
    assert as_of.matching_versions(HISTORY, "d44", datetime(2030, 1, 1))[0].is_current


def test_before_the_first_version_nothing_is_found():
    before = T1 - timedelta(days=1)
    assert as_of.matching_versions(HISTORY, "d44", before) == []
    assert as_of.latest_version(HISTORY, "d44", before) is None
    assert as_of.matching_versions(HISTORY, "someone else", T2) == []


def test_lateral_rule_equals_the_range_rule_on_a_history_without_gaps():
    rng = random.Random(133)
    rows = []
    for person in range(30):
        moment = datetime(2017, 1, 1) + timedelta(hours=rng.randrange(0, 2000))
        for _ in range(rng.randrange(1, 6)):
            rows.append((f"p{person}", moment, rng.choice([SP, SC, CE])))
            moment += timedelta(hours=rng.choice([0.2, 3, 30, 300]))
    versions = scd.versions_from_history(rows)
    for key, t, _ in rows:
        for probe in (t, t + timedelta(minutes=5)):
            (by_range,) = as_of.matching_versions(versions, key, probe)
            assert as_of.latest_version(versions, key, probe) == by_range


def test_after_a_gap_lateral_returns_a_version_that_has_ended():
    # SP ends at T2, but SC starts a week later: between them the person has no version
    gap = [HISTORY[0], scd.Version("d44", SC, T2 + timedelta(days=7), T3, 2), HISTORY[2]]
    assert as_of.matching_versions(gap, "d44", T2) == []  # range: none (the fact gets -1)
    assert as_of.latest_version(gap, "d44", T2).attrs == SP  # LATERAL: SP, which has ended


def test_an_overlap_makes_the_range_join_count_a_fact_twice():
    overlap = [scd.Version("d44", SP, T1, datetime(2017, 10, 1), 1), *HISTORY[1:]]
    assert len(as_of.matching_versions(overlap, "d44", T2)) == 2  # fan-out
    assert as_of.latest_version(overlap, "d44", T2).attrs == SC  # LATERAL hides it


def test_a_late_fact_gets_the_version_of_its_own_moment_not_of_its_arrival():
    placed, arrived = datetime(2017, 11, 5, 16, 20), datetime(2017, 11, 12, 3, 0)
    (at_placing,) = as_of.matching_versions(HISTORY, "d44", placed)
    (at_arrival,) = as_of.matching_versions(HISTORY, "d44", arrived)
    assert at_placing.attrs == SC and at_arrival.attrs == CE


def test_placeholders_only_for_persons_without_any_version():
    facts = [
        ("d44", T2),
        ("new", datetime(2018, 8, 21)),
        ("new", datetime(2018, 8, 20, 10)),
        ("other", datetime(2018, 1, 1)),
    ]
    assert as_of.placeholders_needed(facts, HISTORY) == {
        "new": datetime(2018, 8, 20, 10),  # the earliest moment of the person's facts
        "other": datetime(2018, 1, 1),
    }


def test_the_lookup_is_half_open_and_never_null():
    sql = as_of.lookup_sql("src")
    assert "h.valid_from <= s.purchased_at" in sql and "s.purchased_at < h.valid_to" in sql
    assert "LEFT JOIN" in sql and f"COALESCE(h.customer_version_key, {keys.UNKNOWN})" in sql
    assert "BETWEEN" not in sql


def test_the_lateral_lookup_takes_the_latest_start_at_or_before_the_moment():
    sql = as_of.lateral_lookup_sql("src")
    assert "LEFT JOIN LATERAL" in sql and "ORDER BY h.valid_from DESC" in sql
    assert "LIMIT 1" in sql and "ON true" in sql


def test_the_write_touches_only_rows_whose_key_differs():
    assert "IS DISTINCT FROM k.customer_version_key" in as_of.STEP_WRITE
    assert as_of.STEP_NOT_NULL.endswith("SET NOT NULL")


def test_placeholders_get_keys_from_the_key_map_and_are_filled_in_place():
    made = as_of.placeholders_sql("src")
    assert "WHERE NOT EXISTS" in made  # only persons with no version at all
    assert scd.register_sql("stg_inferred") in made  # the key map's rule, also for versions
    assert f"'{as_of.NOT_YET_KNOWN}'" in made and as_of.PLACEHOLDERS in made
    fill = as_of.fill_placeholders_sql("arrived")
    assert fill.count("UPDATE") == 3 and "p.filled_at IS NULL" in fill
    assert "customer_version_key =" in fill  # the version keeps its key: facts stay as they are


def test_the_checks_cover_the_points_of_the_page():
    names = [what for what, _, _ in as_of.CHECKS]
    assert "keys different from the LATERAL lookup" in names
    assert "items whose version has another address" in names
    assert "versions of another person than the item's" in names


def shop_connection():
    """Connect to the shop's database, or skip the test if it cannot be reached."""
    psycopg = pytest.importorskip("psycopg")
    from orbit.data.shop_db import connect

    try:
        return connect(connect_timeout=2)
    except (psycopg.OperationalError, SystemExit) as error:  # SystemExit: no password in .env
        pytest.skip(f"no shop database: {error}")


def test_every_item_gets_its_version_and_a_second_run_changes_nothing():
    conn = shop_connection()
    try:
        # psycopg starts a transaction at the first command; nothing is committed.
        build.build(conn)
        keys.apply(conn)
        scd.prepare(conn)
        scd.rebuild(conn)  # the whole history in one go (a few seconds)
        first = as_of.apply(conn)
        checks = as_of.check(conn)
        print_1 = conn.execute(as_of.FINGERPRINT).fetchone()[0]
        second = as_of.apply(conn)
        print_2 = conn.execute(as_of.FINGERPRINT).fetchone()[0]
        moved = sum(max(r[3], 0) for r in as_of.report(conn))

        # a late fact: made up, placed 5 November 2017 for d44ccec1..., who moved on 10 November
        conn.execute(
            "CREATE TEMPORARY TABLE stg_t ON COMMIT DROP AS SELECT 'late'::text AS order_id, "
            "1::smallint AS order_item_id, "
            "'d44ccec15f5f86d14d6a2cfa67da1975'::text AS customer_unique_id, "
            "'2017-11-05 16:20'::timestamp AS purchased_at"
        )
        conn.execute(as_of.lookup_sql("stg_t"))
        late_state = conn.execute(
            f"SELECT h.state FROM stg_version_keys AS k JOIN {as_of.HISTORY} AS h "
            "USING (customer_version_key)"
        ).fetchone()[0]

        # a late customer: made up, no record yet; then the record arrives
        conn.execute("UPDATE stg_t SET customer_unique_id = 'made-up-person', order_id = 'early'")
        made = as_of.add_placeholders(conn, "stg_t")
        conn.execute(as_of.lookup_sql("stg_t"))
        key = conn.execute("SELECT customer_version_key FROM stg_version_keys").fetchone()[0]
        conn.execute(
            "CREATE TEMPORARY TABLE stg_a ON COMMIT DROP AS SELECT 'made-up-person'::text AS "
            "customer_unique_id, '01310'::text AS zip_code_prefix, 'sao paulo'::text AS city, "
            "'SP'::text AS state"
        )
        filled = as_of.fill_placeholders(conn, "stg_a")
        filled_again = as_of.fill_placeholders(conn, "stg_a")
        conn.execute(as_of.lookup_sql("stg_t"))
        key_after = conn.execute("SELECT customer_version_key FROM stg_version_keys").fetchone()[0]
        state_after = conn.execute(
            f"SELECT state FROM {as_of.HISTORY} WHERE customer_version_key = %s", (key,)
        ).fetchone()[0]
    finally:
        conn.rollback()
        conn.close()
    assert first["added"] and first["updated"] == 112_650 and first["unknown"] == 0
    assert first["placeholders"] == 0  # every real customer has a history
    assert all(found == expected for _, found, expected in checks)
    assert second["updated"] == 0 and print_1 == print_2
    assert f"{moved:.2f}" == "3450.96"  # the money in another state today (18 states)
    assert late_state == "SC"
    assert made == 1 and key > 0 and filled == 1 and filled_again == 0
    assert key_after == key and state_after == "SP"
