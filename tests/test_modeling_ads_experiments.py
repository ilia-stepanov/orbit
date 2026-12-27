"""Tests for the ads and experiment model of 'From a business question to a schema'
(folder sql/136-from-a-business-question-to-a-schema).

Most tests need no database. They make a small made-up world (500 users instead of 10,000, so
the tests are fast) and check its grains and rules: one row per impression, at most one click
per impression, a purchase never before the click that gets its credit, every user in one group
only, exposure never before assignment, and the billing equal to the event log plus what the
outage lost. Others read the SQL files as text: every table and column of the model has a
description (the data dictionary), and every query the page names exists.

The last test needs the shop's database and is skipped when PostgreSQL cannot be reached. It
builds and fills the whole model and the bad schema inside one transaction, runs every query,
checks the automatic review and the reconciliation, and throws everything away (ROLLBACK).
"""

import importlib.util
import re
import sys
from collections import Counter
from pathlib import Path

import pytest

PROJECT = Path(__file__).resolve().parents[1]
FOLDER = PROJECT / "sql" / "136-from-a-business-question-to-a-schema"
# A column line of a CREATE TABLE: its name, then its type.
COLUMN_LINE = re.compile(
    r"\s+([a-z_]+)\s+(bigint|integer|smallint|text|date|boolean|numeric|timestamptz)"
)


def load(name: str):
    """Import a .py file of the folder (its name has hyphens, so no plain import)."""
    spec = importlib.util.spec_from_file_location(f"{name}_136", FOLDER / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[f"{name}_136"] = module  # dataclasses need the module to be registered
    spec.loader.exec_module(module)
    return module


world_module = load("world")
build_module = load("build")


@pytest.fixture(scope="module")
def small_world():
    """A made-up world with 500 users (the module's USERS is changed for this test only)."""
    saved = world_module.USERS
    world_module.USERS = 500
    try:
        return world_module.make_world()
    finally:
        world_module.USERS = saved


def test_the_world_is_the_same_every_time():
    saved = world_module.USERS
    world_module.USERS = 200
    try:
        first, second = world_module.make_world(), world_module.make_world()
        other_seed = world_module.make_world(seed=1)
    finally:
        world_module.USERS = saved
    assert first == second  # the same seed gives the same rows
    assert first.sessions != other_seed.sessions  # another seed gives other rows


def test_groups_are_stable_and_close_to_half():
    groups = [world_module.variant_of(u) for u in range(1, 10_001)]
    assert groups == [world_module.variant_of(u) for u in range(1, 10_001)]  # same every time
    share = groups.count("treatment") / len(groups)
    assert 0.48 < share < 0.52
    # another experiment shuffles the users differently
    other = [world_module.variant_of(u, "another_test") for u in range(1, 10_001)]
    assert sum(a != b for a, b in zip(groups, other, strict=True)) > 4_000


def test_ad_positions_follow_the_two_layouts():
    assert world_module.ad_positions(10, treated=True) == [3, 9]
    assert world_module.ad_positions(10, treated=False) == [6]
    assert world_module.ad_positions(2, treated=True) == []
    assert world_module.ad_positions(6, treated=False) == [6]  # position 6 seen: ad shown


def test_every_fact_has_its_grain(small_world):
    w = small_world
    assert len({r[0] for r in w.impressions}) == len(w.impressions)  # one row per impression
    clicked = [r[1] for r in w.clicks]
    assert len(set(clicked)) == len(clicked)  # at most one click per impression
    shown = {r[0]: r for r in w.impressions}
    for click in w.clicks:
        impression = shown[click[1]]
        assert click[2] == impression[2] and click[3] == impression[3]  # same user, same ad
        assert click[4] > impression[4]  # the click comes after the impression
        assert click[5] or click[6] == 0  # an invalid click is never charged
    assert all(r[3] < world_module.END for r in w.conversions)
    assert [r[0] for r in w.conversions] == list(range(1, len(w.conversions) + 1))


def test_one_group_per_user_and_exposure_after_assignment(small_world):
    w = small_world
    users = Counter(r[1] for r in w.assignments)
    assert max(users.values()) == 1  # nobody is assigned twice
    assigned = {r[1]: r for r in w.assignments}
    for experiment, user, at in w.exposures:
        assert experiment == world_module.EXPERIMENT_ID
        assert at >= assigned[user][3]  # exposure never comes before assignment
    for _experiment, user, variant, at in w.assignments:
        assert at >= world_module.EXPERIMENT_START
        assert variant == world_module.variant_of(user)
        first = min(
            s[2] for s in w.sessions if s[1] == user and s[2] >= world_module.EXPERIMENT_START
        )
        assert at == first  # assigned at the first session of the experiment (eligibility)


def test_billing_is_the_log_plus_what_the_outage_lost(small_world):
    w = small_world
    billed = sum(r[2] for r in w.billing)
    assert billed == len(w.impressions) + w.lost_impressions
    assert sum(r[3] for r in w.billing) >= sum(1 for c in w.clicks if c[5])


def test_every_table_and_column_of_the_model_has_a_description():
    sql = (FOLDER / "model.sql").read_text()
    for table, body in re.findall(r"CREATE TABLE modeling\.(\w+) \((.*?)\n\);", sql, re.DOTALL):
        described = re.search(rf"COMMENT ON TABLE modeling\.{table} IS '(.*?)';", sql)
        assert described and "Grain:" in described.group(1), table  # the grain, written down
        for line in body.splitlines():
            column = COLUMN_LINE.match(line)
            if column:
                assert f"COMMENT ON COLUMN modeling.{table}.{column.group(1)} IS" in sql


def test_the_bad_schema_numbers_its_eleven_faults():
    sql = (FOLDER / "bad_schema.sql").read_text()
    numbers = {int(n) for n in re.findall(r"FAULT (\d+)", sql)}
    assert numbers == set(range(1, 12))


def test_every_query_the_page_uses_exists():
    names = set()
    for file in build_module.QUERY_FILES:
        names |= set(build_module.read_named_queries(FOLDER / file))
    assert {
        "campaign_metrics",
        "attribution_windows",
        "conversion_lag",
        "engagement_weekly",
        "reconcile_totals",
        "reconcile_mismatches",
        "readout_eligibility",
        "readout_exposed",
        "readout_first_ad",
        "readout_four_weeks",
        "readout_exposed_vs_all",
        "bad_mixed_grain",
        "bad_stored_ctr",
        "bad_names_and_text_dates",
        "bad_conversion_window",
        "bad_events",
    } <= names


def shop_connection():
    """Connect to the shop's database, or skip the test if it cannot be reached."""
    psycopg = pytest.importorskip("psycopg")
    from orbit.data.shop_db import connect

    try:
        return connect(connect_timeout=2)
    except (psycopg.OperationalError, SystemExit) as error:  # SystemExit: no password in .env
        pytest.skip(f"no shop database: {error}")


def test_the_whole_model_builds_and_answers(small_world):
    from orbit.star import review

    conn = shop_connection()
    try:
        # psycopg starts a transaction at the first command; nothing is committed.
        conn.execute("DROP SCHEMA IF EXISTS modeling_bad CASCADE")
        conn.execute("DROP SCHEMA IF EXISTS modeling CASCADE")
        conn.execute((FOLDER / "model.sql").read_text())
        build_module.load(conn, world_module, small_world)
        build_module.check(conn, small_world)
        conn.execute((FOLDER / "bad_schema.sql").read_text())
        conn.execute("SET search_path = modeling, public")
        answers = {}
        for file in build_module.QUERY_FILES:
            for name, query in build_module.read_named_queries(FOLDER / file).items():
                answers[name] = conn.execute(query).fetchall()
        good = review.find_problems(review.read_schema(conn, "modeling"))
        bad = review.find_problems(review.read_schema(conn, "modeling_bad"))
    finally:
        conn.rollback()
        conn.close()
    assert good == []
    assert {f.rule for f in bad} == set(review.RULES)
    # every credited purchase is one of the purchases, and a longer window credits more
    windows = {row[0]: row[1] for row in answers["attribution_windows"]}
    assert windows[1] <= windows[7] <= windows[28] <= len(small_world.conversions)
    # the reconciliation finds exactly the outage, or nothing if no impression was lost
    mismatches = answers["reconcile_mismatches"]
    assert len(mismatches) == (1 if small_world.lost_impressions else 0)
    # the right readout keeps every assigned user
    assert sum(row[1] for row in answers["readout_eligibility"]) == len(small_world.assignments)
