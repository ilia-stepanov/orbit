"""Tests for the split by time of the late-delivery model (src/orbit/models/delivery/split.py).

All but the last test need no database: they build a few made-up orders by hand. The last test
splits the real shop and checks the sizes that 'Look before you model' reports; it is skipped
when PostgreSQL cannot be reached.
"""

import pandas as pd
import pytest

from orbit.models.delivery.data import LABEL
from orbit.models.delivery.split import CUT_DATE, describe, split_by_time

# Six made-up orders around the cut of 1 June 2018, oldest first, as load_orders() sorts them.
ORDERS = pd.DataFrame(
    {
        "order_id": ["a", "b", "c", "d", "e", "f"],
        "order_purchase_timestamp": pd.to_datetime(
            [
                "2017-12-24 10:00:00",
                "2018-05-31 23:59:59",  # one second before the cut: training
                "2018-06-01 00:00:00",  # exactly the cut: test
                "2018-06-01 00:00:01",
                "2018-07-15 08:30:00",
                "2018-08-29 15:00:00",
            ]
        ),
        LABEL: [1, 0, 0, 1, 0, 0],
    }
)


def test_the_cut_is_first_of_june_2018():
    assert CUT_DATE == pd.Timestamp("2018-06-01 00:00:00")


def test_before_the_cut_trains_and_from_the_cut_on_tests():
    train, test = split_by_time(ORDERS)
    assert list(train["order_id"]) == ["a", "b"]
    assert list(test["order_id"]) == ["c", "d", "e", "f"]  # the cut itself belongs to the test


def test_every_row_lands_in_exactly_one_part_and_keeps_its_index():
    train, test = split_by_time(ORDERS)
    assert len(train) + len(test) == len(ORDERS)
    assert set(train.index).isdisjoint(test.index)
    assert sorted([*train.index, *test.index]) == list(ORDERS.index)
    assert list(train.columns) == list(ORDERS.columns)  # no column is lost or added


def test_every_training_order_is_older_than_every_test_order():
    train, test = split_by_time(ORDERS)
    assert train["order_purchase_timestamp"].max() < test["order_purchase_timestamp"].min()


def test_another_cut_as_text():
    train, test = split_by_time(ORDERS, cut="2018-07-01")
    assert list(train["order_id"]) == ["a", "b", "c", "d"]
    assert list(test["order_id"]) == ["e", "f"]


def test_the_input_is_not_changed():
    before = ORDERS.copy()
    split_by_time(ORDERS)
    pd.testing.assert_frame_equal(ORDERS, before)


def test_a_missing_time_is_refused():
    orders = ORDERS.copy()
    orders.loc[2, "order_purchase_timestamp"] = pd.NaT  # NaT: "not a time", a missing date
    with pytest.raises(ValueError, match="no order_purchase_timestamp"):
        split_by_time(orders)


def test_a_cut_outside_the_data_is_refused():
    with pytest.raises(ValueError, match="empty"):
        split_by_time(ORDERS, cut="2030-01-01")
    with pytest.raises(ValueError, match="empty"):
        split_by_time(ORDERS, cut="2010-01-01")


def test_describe():
    train, test = split_by_time(ORDERS)
    assert describe(train) == "2 orders, 2017-12-24 to 2018-05-31, 1 late (50.00%)"
    assert describe(test) == "4 orders, 2018-06-01 to 2018-08-29, 1 late (25.00%)"


# --- Against the real database (skipped without one) ----------------------------------------------


def test_split_of_the_real_shop():
    psycopg = pytest.importorskip("psycopg")
    from orbit.data.shop_db import connect
    from orbit.models.delivery.data import load_orders

    try:
        conn = connect(connect_timeout=2)
    except (psycopg.Error, SystemExit) as error:  # no server, or no .env with a password
        pytest.skip(f"PostgreSQL is not reachable: {error}")
    with conn:
        orders = load_orders(conn)
    train, test = split_by_time(orders)
    assert (len(train), int(train[LABEL].sum())) == (77867, 5862)
    assert (len(test), int(test[LABEL].sum())) == (18603, 672)
