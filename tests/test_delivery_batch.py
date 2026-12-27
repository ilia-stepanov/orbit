"""Tests for the nightly batch of the late-delivery model: batch.py.

From 'Online or batch?'. Most tests need no database and no trained model file: a small
pipeline is trained on made-up orders (synthetic.py). Three tests use the shop's database and
are skipped when PostgreSQL is unreachable (ORBIT_REQUIRE_DB=1 makes that an error); the one
that writes does it inside a transaction that is rolled back at the end, so nothing stays.

    the query    the batch reads exactly the training query, with only the WHERE part changed
    one answer   the batch gives every order the same probability as the online service
    the table    writing a day twice gives the same rows; a crash mid-write changes nothing
"""

import math
import os
from datetime import date, datetime

import numpy as np
import pandas as pd
import pytest

from orbit.models.delivery import batch
from orbit.models.delivery.data import LABEL
from orbit.models.delivery.features import FEATURES, ITEM_ROWS_SQL, features_from_items
from orbit.models.delivery.registry import InUse
from orbit.models.delivery.synthetic import synthetic_orders
from orbit.models.delivery.train import build_pipeline, late_probability
from orbit.serving import delivery_service

# Five zip code areas with made-up map positions (the centers of five cities).
ZIPS = {
    "01310": (-23.55, -46.63),
    "50030": (-8.05, -34.88),
    "13010": (-22.91, -47.06),
    "20040": (-22.91, -43.17),
    "90010": (-30.03, -51.23),
}


@pytest.fixture(scope="module")
def in_use():
    """A small model trained on 2,000 made-up orders, wrapped as the registry would give it."""
    orders = synthetic_orders(2_000, seed=1)
    model = build_pipeline().fit(orders[FEATURES], orders[LABEL])
    return InUse(model, "late-delivery", "7", "champion", "run-test", "0" * 64, "test", "now")


def made_up_orders() -> list[delivery_service.Order]:
    """Six orders as the service receives them: several items, an unknown area, no weight."""
    raw = [
        ("50030", [("01310", 2500)]),
        ("90010", [("01310", 800), ("20040", 1200)]),
        ("13010", [("13010", 300)]),
        ("99999", [("01310", 1000)]),  # an area the zip map does not know
        ("20040", [("50030", None)]),  # a weight the shop does not know
        ("01310", [("90010", 15000), ("50030", 200), ("13010", 50)]),
    ]
    return [
        delivery_service.Order(
            order_id=f"o{number}",
            customer_zip=customer,
            purchase_time=datetime(2018, 6, 1, 9 + number, 30),
            promised_date=date(2018, 6, 10 + 2 * number),
            items=[delivery_service.Item(seller_zip=s, weight_g=w) for s, w in items],
        )
        for number, (customer, items) in enumerate(raw)
    ]


# --- the query ------------------------------------------------------------------------------


def test_the_open_query_is_the_training_query_with_another_where():
    sql = batch.open_items_sql()
    head = ITEM_ROWS_SQL.partition("\nWHERE ")[0]
    assert sql.startswith(head)  # the zip positions, columns, joins: exactly training's
    assert sql.rstrip().endswith("ORDER BY o.order_id")
    assert "order_status = 'delivered'" not in sql
    assert "%(as_of)s" in sql
    assert sql.count("\nWHERE ") == 1


def test_the_open_query_refuses_a_query_it_cannot_understand():
    with pytest.raises(ValueError, match="exactly one WHERE"):
        batch.open_items_sql("SELECT 1\nWHERE a\nWHERE b\nORDER BY 1")
    with pytest.raises(ValueError, match="exactly one WHERE"):
        batch.open_items_sql("SELECT 1\nWHERE a")


def test_as_of_is_midnight_after_the_logical_date():
    assert batch.as_of(date(2018, 6, 1)) == datetime(2018, 6, 2, 0, 0)


# --- one answer, two ways -------------------------------------------------------------------


def test_batch_gives_the_same_probability_as_the_online_service(in_use):
    orders = made_up_orders()
    online, _ = delivery_service.score(orders, in_use, ZIPS)  # one request with six orders
    one_by_one = [delivery_service.score([o], in_use, ZIPS)[0][0] for o in orders]
    items = delivery_service.item_rows(orders, ZIPS)  # the rows the training query would give
    scored = batch.score(items, in_use.model)
    assert list(scored.index) == list(range(len(orders)))
    np.testing.assert_allclose(
        scored["late_probability"], [p.late_probability for p in online], rtol=0, atol=1e-12
    )
    np.testing.assert_allclose(
        scored["late_probability"], [p.late_probability for p in one_by_one], rtol=0, atol=1e-12
    )
    assert math.isnan(scored.loc[3, "distance_km"])  # unknown area: missing, not invented
    assert math.isnan(scored.loc[4, "weight_kg"])  # unknown weight: missing


def test_score_uses_the_training_code(in_use):
    items = delivery_service.item_rows(made_up_orders(), ZIPS)
    expected = features_from_items(items)
    expected["late_probability"] = late_probability(in_use.model, expected)
    pd.testing.assert_frame_equal(batch.score(items, in_use.model), expected)


def test_score_of_no_orders_is_an_empty_table(in_use):
    empty = pd.DataFrame(columns=delivery_service.ITEM_COLUMNS)
    scored = batch.score(empty, in_use.model)
    assert scored.empty
    assert list(scored.columns) == [*FEATURES, "late_probability"]


def test_rows_for_the_table_carry_the_stamp_and_turn_nan_into_null(in_use):
    scored = batch.score(delivery_service.item_rows(made_up_orders(), ZIPS), in_use.model)
    when = datetime(2018, 6, 2, 2, 0)
    rows = batch.rows_for_table(scored, date(2018, 6, 1), in_use.stamp(), when)
    assert len(rows) == 6
    assert all(len(row) == len(batch.COLUMNS) for row in rows)
    first = dict(zip(batch.COLUMNS, rows[0], strict=True))
    assert first["day"] == date(2018, 6, 1)
    assert (first["model"], first["model_version"], first["run_id"]) == (
        "late-delivery",
        "7",
        "run-test",
    )
    assert first["scored_at"] == when
    assert dict(zip(batch.COLUMNS, rows[3], strict=True))["distance_km"] is None


def test_report_lines_say_what_the_run_did(in_use):
    scored = batch.score(delivery_service.item_rows(made_up_orders(), ZIPS), in_use.model)
    result = batch.NightRun(date(2018, 6, 1), 6, 9, in_use.stamp(), "test", {"score": 0.01})
    result.scored = scored
    lines = batch.report_lines(result, show=2)
    assert lines[0].startswith("day 2018-06-01 (orders open at 2018-06-02 00:00")
    assert "dry run: nothing written" in lines
    assert lines[-3] == "the 2 likeliest to be late:"


# --- the real database ----------------------------------------------------------------------


@pytest.fixture
def conn():
    """A connection to the shop, or a skip when PostgreSQL is unreachable.

    Not in autocommit mode: everything a test does stays inside one transaction, which is
    rolled back at the end, so the test leaves nothing behind (not even the schema ml).
    """
    psycopg = pytest.importorskip("psycopg")
    from orbit.data.shop_db import connect

    try:
        connection = connect(connect_timeout=2)
    except (psycopg.Error, SystemExit) as error:  # no server, or no .env with a password
        if os.environ.get("ORBIT_REQUIRE_DB") == "1":
            pytest.fail(f"ORBIT_REQUIRE_DB=1 but PostgreSQL is not reachable: {error}")
        pytest.skip(f"PostgreSQL is not reachable: {error}")
    try:
        yield connection
    finally:
        connection.rollback()
        connection.close()


def test_the_open_orders_of_a_real_night(conn):
    items = batch.load_open_items(date(2018, 6, 1), conn)
    assert items["order_id"].nunique() == 2_604  # measured on the page
    assert list(items.columns) == delivery_service.ITEM_COLUMNS
    assert items["promised_days"].between(1, 200).all()


def test_writing_a_day_twice_gives_the_same_rows_and_a_crash_changes_nothing(conn, in_use):
    day = date(2018, 6, 1)
    items = batch.load_open_items(day, conn).head(300)  # a few orders are enough
    scored = batch.score(items, in_use.model)
    rows = batch.rows_for_table(scored, day, in_use.stamp(), datetime(2018, 6, 2, 2, 0))
    count_sql = f"SELECT count(*), sum(late_probability) FROM {batch.TABLE} WHERE day = %s"

    assert batch.write_predictions(conn, rows, day)[1] == len(rows)
    first = conn.execute(count_sql, (day,)).fetchone()
    assert batch.write_predictions(conn, rows, day) == (len(rows), len(rows))  # replaced
    assert conn.execute(count_sql, (day,)).fetchone() == first
    with pytest.raises(batch.SimulatedCrash):
        batch.write_predictions(conn, rows[:10], day, crash_after=5)
    assert conn.execute(count_sql, (day,)).fetchone() == first  # the crash was rolled back


def test_latest_prediction_takes_the_newest_day(conn, in_use):
    items = batch.load_open_items(date(2018, 6, 1), conn).head(20)
    scored = batch.score(items, in_use.model)
    order_id = scored.index[0]
    for day in (date(2018, 6, 1), date(2018, 6, 2)):
        rows = batch.rows_for_table(scored, day, in_use.stamp(), datetime(2018, 6, 3))
        batch.write_predictions(conn, rows, day)
    found = batch.latest_prediction(conn, order_id)
    assert found["day"] == date(2018, 6, 2)
    assert found["model_version"] == "7"
    assert batch.latest_prediction(conn, "no-such-order") is None
