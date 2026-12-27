"""Tests for gym/128-grain-facts-and-dimensions/task.py.

Run them from the project folder: uv run pytest gym/128-grain-facts-and-dimensions

Where a well-known tool can give the same answer, the test asks it: pandas (a library for
tables in Python) computes the true average from all the rows, the true total from one row
per order, and the ISO week of a day, and your functions must agree with it.
"""

import random
from datetime import date, timedelta

import pandas as pd
import pytest
import task  # the file next to this one, with your lines

# --- Gap 1 -----------------------------------------------------------------------------------------

EXPECTED_KINDS = {
    "price": task.ADDITIVE,
    "freight_value": task.ADDITIVE,
    "payment_value": task.ADDITIVE,
    "product_category_name": task.DIMENSION,
    "customer_state": task.DIMENSION,
    "purchase_date": task.DIMENSION,
    "seller_id": task.DIMENSION,
    "units_in_stock": task.SEMI_ADDITIVE,
    "orders_on_the_way": task.SEMI_ADDITIVE,
    "review_score": task.NON_ADDITIVE,
    "late_delivery_rate": task.NON_ADDITIVE,
    "distinct_customers": task.NON_ADDITIVE,
}


def test_every_column_has_a_kind():
    assert set(task.KINDS) == set(task.COLUMNS)
    allowed = {task.DIMENSION, task.ADDITIVE, task.SEMI_ADDITIVE, task.NON_ADDITIVE}
    assert all(kind in allowed for kind in task.KINDS.values()), "use the four constants"


def test_kinds_are_right():
    wrong = {c: k for c, k in task.KINDS.items() if k != EXPECTED_KINDS[c]}
    assert not wrong, f"look again at: {sorted(wrong)}"


# --- Gap 2 -----------------------------------------------------------------------------------------


def test_total_paid_counts_each_order_once():
    assert task.total_paid(task.MIXED_ROWS) == pytest.approx(211.84)
    assert task.total_paid([]) == 0


def test_total_paid_agrees_with_pandas_on_random_orders():
    rng = random.Random(128)
    rows = []
    for order in range(300):
        paid = round(rng.uniform(10, 500), 2)
        for item in range(rng.randint(1, 5)):  # 1 to 5 items, each row repeats the order's payment
            rows.append({"order_id": f"o{order}", "item": item + 1, "order_paid": paid})
    rng.shuffle(rows)  # the rows of one order need not be next to each other
    truth = pd.DataFrame(rows).groupby("order_id")["order_paid"].first().sum()
    assert task.total_paid(rows) == pytest.approx(truth)


# --- Gap 3 -----------------------------------------------------------------------------------------


def test_roll_up_average_weights_by_count():
    assert task.roll_up_average([(25.0, 3), (100.0, 1)]) == pytest.approx(43.75)
    assert task.roll_up_average([(5.0, 2)]) == pytest.approx(5.0)
    assert task.roll_up_average([]) == 0.0
    assert task.roll_up_average([(7.0, 0)]) == 0.0


def test_roll_up_average_agrees_with_pandas_on_all_rows():
    rng = random.Random(7)
    df = pd.DataFrame(
        {
            "group": [rng.choice("abcde") for _ in range(1000)],
            "price": [rng.uniform(1, 900) for _ in range(1000)],
        }
    )
    per_group = df.groupby("group")["price"].agg(["mean", "count"])
    groups = list(zip(per_group["mean"], per_group["count"]))
    assert task.roll_up_average(groups) == pytest.approx(df["price"].mean())


# --- Gaps 4 and 5 ----------------------------------------------------------------------------------


def test_stock_at_end_is_the_last_day():
    assert task.stock_at_end(task.STOCK) == 9
    assert task.stock_at_end([]) == 0
    rows_out_of_order = list(reversed(task.STOCK))  # the last day is found by date, not by position
    assert task.stock_at_end(rows_out_of_order) == 9


def test_average_stock_divides_by_days():
    assert task.average_stock(task.STOCK) == pytest.approx(34 / 3)
    assert task.average_stock([]) == 0.0
    one_product = [("2018-03-01", "mug", 10), ("2018-03-02", "mug", 20)]
    assert task.average_stock(one_product) == pytest.approx(15.0)


# --- Gap 6 -----------------------------------------------------------------------------------------


def test_date_row_end_of_year():
    row = task.date_row(date(2018, 12, 31))
    assert row["year"] == 2018
    assert (row["iso_year"], row["iso_week"]) == (2019, 1)
    assert row["weekday_number"] == 1
    assert row["is_weekend"] is False
    assert row["holiday"] is None and row["shop_event"] is None


def test_date_row_names_holidays_and_events():
    assert task.date_row(date(2017, 12, 25))["holiday"] == "Christmas"
    black_friday = task.date_row(date(2017, 11, 24))
    assert black_friday["shop_event"] == "Black Friday"
    assert black_friday["weekday_number"] == 5
    assert task.date_row(date(2017, 1, 1))["is_weekend"] is True  # a Sunday


def test_date_row_agrees_with_pandas_for_three_years():
    days = [date(2016, 9, 1) + timedelta(n) for n in range(852)]
    iso = pd.to_datetime(pd.Series(days)).dt.isocalendar()  # columns year, week, day
    for day, (year, week, weekday) in zip(days, iso.itertuples(index=False)):
        row = task.date_row(day)
        assert (row["iso_year"], row["iso_week"], row["weekday_number"]) == (year, week, weekday)
        assert row["is_weekend"] == (weekday >= 6)
        assert row["year"] == day.year
