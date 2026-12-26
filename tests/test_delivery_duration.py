"""Tests for the delivery time in days (src/orbit/models/delivery/duration.py).

All but the last test need no database: they build four made-up orders and their inputs by
hand. The last test loads the real shop and checks the counts that 'Linear regression in one
formula' reports; it is skipped when PostgreSQL cannot be reached.
"""

import numpy as np
import pandas as pd
import pytest

from orbit.models.delivery.duration import (
    INPUTS,
    TARGET,
    add_delivery_days,
    build_delivery_times,
    split_delivery_times,
    to_arrays,
)
from orbit.models.delivery.features import FEATURES

# Four made-up delivered orders, oldest purchase first, as load_orders() sorts them.
ORDERS = pd.DataFrame(
    {
        "order_id": ["a", "b", "c", "d"],
        "order_purchase_timestamp": pd.to_datetime(
            ["2018-03-01 10:00", "2018-04-02 08:00", "2018-06-01 00:00", "2018-07-10 12:00"]
        ),
        "order_delivered_customer_date": pd.to_datetime(
            ["2018-03-07 22:00", "2018-04-12 08:00", "2018-06-09 06:00", "2018-07-11 00:00"]
        ),
    }
)

# Their inputs, as load_features() returns them (index: order_id). Order "b" has no distance.
FEATURE_ROWS = pd.DataFrame(
    {
        "distance_km": [400.0, np.nan, 1200.0, 30.0],
        "weight_kg": [2.0, 0.5, 10.0, 1.0],
        "promised_days": [20.0, 15.0, 25.0, 8.0],
    },
    index=pd.Index(["a", "b", "c", "d"], name="order_id"),
)


def test_delivery_days_keep_the_fraction_of_a_day():
    days = add_delivery_days(ORDERS)[TARGET]
    # a: 6 days and 12 hours; b: 10 days; c: 8 days and 6 hours; d: 12 hours
    assert days.tolist() == pytest.approx([6.5, 10.0, 8.25, 0.5])
    assert TARGET not in ORDERS.columns, "the caller's table must not change"


def test_rows_with_a_missing_input_are_left_out_and_counted():
    times, left_out = build_delivery_times(ORDERS, FEATURE_ROWS)
    assert left_out == 1
    assert list(times["order_id"]) == ["a", "c", "d"], "same order as the orders, b dropped"
    assert set(FEATURES + [TARGET]) <= set(times.columns)


def test_only_the_chosen_inputs_must_be_known():
    times, left_out = build_delivery_times(ORDERS, FEATURE_ROWS, inputs=["weight_kg"])
    assert left_out == 0, "the missing distance does not matter when distance is not used"
    assert len(times) == 4


def test_an_unknown_input_name_is_refused():
    with pytest.raises(ValueError, match="unknown input"):
        build_delivery_times(ORDERS, FEATURE_ROWS, inputs=["distance"])


def test_split_uses_the_cut_of_the_course():
    times, _ = build_delivery_times(ORDERS, FEATURE_ROWS)
    train, test = split_delivery_times(times)
    assert list(train["order_id"]) == ["a"]  # bought before 1 June 2018
    assert list(test["order_id"]) == ["c", "d"]  # 1 June 2018 00:00 belongs to the test


def test_to_arrays_gives_inputs_and_target_in_order():
    times, _ = build_delivery_times(ORDERS, FEATURE_ROWS)
    x, y = to_arrays(times)
    assert x.shape == (3, len(INPUTS)) and y.shape == (3,)
    assert x[:, 0].tolist() == [400.0, 1200.0, 30.0]  # distance_km is the first column
    assert y.tolist() == pytest.approx([6.5, 8.25, 0.5])


def test_to_arrays_refuses_holes():
    timed = add_delivery_days(ORDERS.join(FEATURE_ROWS, on="order_id"))
    with pytest.raises(ValueError, match="missing"):
        to_arrays(timed)


# --- Against the real database (skipped without one) ----------------------------------------------


def test_delivery_times_of_the_real_shop():
    psycopg = pytest.importorskip("psycopg")
    from orbit.data.shop_db import connect
    from orbit.models.delivery.data import load_orders
    from orbit.models.delivery.features import load_features

    try:
        conn = connect(connect_timeout=2)
    except (psycopg.Error, SystemExit) as error:  # no server, or no .env with a password
        pytest.skip(f"PostgreSQL is not reachable: {error}")
    with conn:
        times, left_out = build_delivery_times(load_orders(conn), load_features(conn))
    train, test = split_delivery_times(times)
    assert (len(times), left_out) == (95978, 492)
    assert (len(train), len(test)) == (77453, 18525)
    assert times[TARGET].min() > 0, "every parcel arrives after it was bought"
