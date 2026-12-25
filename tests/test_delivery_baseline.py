"""Tests for the late-delivery model's data and baseline (src/orbit/models/delivery/).

Most tests need no database: they build a few made-up orders by hand and check the label, the
loader (with a fake connection) and the scores of the simple predictions. The last test runs
the loader against the real database, and is skipped when PostgreSQL cannot be reached.
"""

from datetime import datetime

import pandas as pd
import pytest

from orbit.models.delivery.baseline import (
    accuracy,
    late_caught,
    predict_at_random,
    predict_late,
    predict_on_time,
)
from orbit.models.delivery.data import (
    DATE_COLUMNS,
    LABEL,
    LABELED_ORDERS_SQL,
    add_late_label,
    load_orders,
    rows_to_frame,
)

COLUMNS = [
    "order_id",
    "customer_id",
    "order_status",
    "order_purchase_timestamp",
    "order_approved_at",
    "order_delivered_carrier_date",
    "order_delivered_customer_date",
    "order_estimated_delivery_date",
]


def order(order_id, delivered, promised, approved=datetime(2018, 3, 1, 12, 0)):
    """One made-up delivered order as a database row: only the dates that matter vary."""
    bought = datetime(2018, 3, 1, 10, 0)
    carrier = datetime(2018, 3, 2, 9, 0)
    return (order_id, "c-" + order_id, "delivered", bought, approved, carrier, delivered, promised)


# Four orders, one per case of the label:
ROWS = [
    order("early", datetime(2018, 3, 5, 18, 30), datetime(2018, 3, 9)),  # 4 days early
    order("same-day", datetime(2018, 3, 9, 15, 0), datetime(2018, 3, 9)),  # 15:00, promised day
    order("one-day", datetime(2018, 3, 10, 0, 5), datetime(2018, 3, 9)),  # next day, 00:05
    order("no-approval", datetime(2018, 3, 7, 8, 0), datetime(2018, 3, 9), approved=None),
]


# --- The label ---------------------------------------------------------------------------------


def test_label_compares_days_not_minutes():
    frame = add_late_label(rows_to_frame(COLUMNS, ROWS))
    late = dict(zip(frame["order_id"], frame[LABEL]))
    # Delivered at 15:00 on the promised day: on time, although 15:00 is after 00:00.
    assert late == {"early": 0, "same-day": 0, "one-day": 1, "no-approval": 0}


def test_label_is_whole_numbers_and_input_is_not_changed():
    frame = rows_to_frame(COLUMNS, ROWS)
    labeled = add_late_label(frame)
    assert labeled[LABEL].dtype.kind == "i"  # i: whole numbers (integers)
    assert LABEL not in frame.columns  # the function works on a copy


def test_dates_become_datetimes_even_when_a_column_is_all_empty():
    rows = [row[:4] + (None,) + row[5:] for row in ROWS]  # no approval date anywhere
    frame = rows_to_frame(COLUMNS, rows)
    for column in DATE_COLUMNS:
        assert pd.api.types.is_datetime64_any_dtype(frame[column]), column
    assert frame["order_approved_at"].isna().all()  # NULL became NaT ("not a time")


def test_sql_keeps_only_delivered_orders_with_a_date_in_a_fixed_order():
    sql = " ".join(line.split("--")[0] for line in LABELED_ORDERS_SQL.splitlines())
    assert "order_status = 'delivered'" in sql
    assert "order_delivered_customer_date IS NOT NULL" in sql
    assert "ORDER BY order_purchase_timestamp, order_id" in sql


# --- The loader, with a fake connection -----------------------------------------------------------


class FakeColumn:
    """Stands in for psycopg's description of one column: it has a .name."""

    def __init__(self, name):
        self.name = name


class FakeConnection:
    """Stands in for a database connection: remembers the SQL, answers with ROWS."""

    def __init__(self):
        self.sent = []

    def execute(self, sql):
        self.sent.append(sql)
        return self

    @property
    def description(self):
        return [FakeColumn(name) for name in COLUMNS]

    def fetchall(self):
        return ROWS


def test_load_orders_returns_every_column_and_the_label():
    conn = FakeConnection()
    orders = load_orders(conn)
    assert conn.sent == [LABELED_ORDERS_SQL]
    assert list(orders.columns) == COLUMNS + [LABEL]
    assert len(orders) == 4 and orders[LABEL].sum() == 1


# --- The predictions and their scores -------------------------------------------------------------


def test_accuracy_counts_the_share_of_right_answers():
    labels = pd.Series([0, 0, 1, 0])
    assert accuracy(labels, pd.Series([0, 0, 0, 0])) == 0.75
    assert accuracy(labels, pd.Series([1, 1, 1, 1])) == 0.25
    assert accuracy(labels, labels) == 1.0
    with pytest.raises(ValueError):
        accuracy(pd.Series([], dtype=int), pd.Series([], dtype=int))


def test_always_on_time_scores_the_on_time_share_and_catches_nothing():
    # 93 on-time orders and 7 late ones: the lazy guess is right 93 times out of 100.
    orders = pd.DataFrame({LABEL: [0] * 93 + [1] * 7})
    on_time = predict_on_time(orders)
    assert accuracy(orders[LABEL], on_time) == pytest.approx(0.93)
    assert late_caught(orders[LABEL], on_time) == 0
    late = predict_late(orders)
    assert accuracy(orders[LABEL], late) == pytest.approx(0.07)
    assert late_caught(orders[LABEL], late) == 7


def test_random_guess_is_repeatable_and_has_the_asked_share():
    orders = pd.DataFrame({LABEL: [0] * 10_000})
    first = predict_at_random(orders, 0.07, seed=0)
    assert first.equals(predict_at_random(orders, 0.07, seed=0))  # same seed, same guesses
    assert 0.06 < first.mean() < 0.08


def test_baseline_agrees_with_scikit_learn():
    # scikit-learn's DummyClassifier(strategy="most_frequent") is the library's own baseline:
    # it always answers the most common label. Our accuracy() must agree with its score.
    from sklearn.dummy import DummyClassifier
    from sklearn.metrics import accuracy_score

    orders = pd.DataFrame({LABEL: [0] * 93 + [1] * 7, "anything": range(100)})
    dummy = DummyClassifier(strategy="most_frequent").fit(orders[["anything"]], orders[LABEL])
    theirs = pd.Series(dummy.predict(orders[["anything"]]))
    ours = predict_on_time(orders)
    assert theirs.tolist() == ours.tolist()
    assert accuracy(orders[LABEL], ours) == pytest.approx(accuracy_score(orders[LABEL], theirs))


# --- Against the real database (skipped without one) ----------------------------------------------


def test_load_orders_on_the_real_database():
    psycopg = pytest.importorskip("psycopg")
    from orbit.data.shop_db import connect

    try:
        conn = connect(connect_timeout=2)
    except (psycopg.Error, SystemExit) as error:  # no server, or no .env with a password
        pytest.skip(f"PostgreSQL is not reachable: {error}")
    with conn:
        orders = load_orders(conn)
    assert len(orders) == 96470
    assert orders[LABEL].sum() == 6534
    assert orders["order_purchase_timestamp"].is_monotonic_increasing
    assert accuracy(orders[LABEL], predict_on_time(orders)) == pytest.approx(0.9323, abs=1e-4)
