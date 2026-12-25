"""Tests for the lab of iteration 021 (look before you model). They need no database.

They check the small functions of labs/021-look-before-you-model/look.py on orders made up by
hand:
    missing_table()             counts the holes of every column
    late_by_month()             the late share per month of purchase
    share_newer_in_training()   how much of the training set lies in a test order's future
    week_rule()                 "late if the order's week was a bad week in training"
    score()                     accuracy, late orders caught, orders called late
    distance_km()               the distance between two map positions
    orders_from_items()         from one row per item back to one row per order
    late_by_quarter()           the late share for each quarter of a column's values
"""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

LAB = Path(__file__).parent.parent / "labs" / "021-look-before-you-model"
sys.path.insert(0, str(LAB))  # so that "import look" finds the lab's file

# This import must come after the line above.
import look


def orders(times, late):
    """Made-up orders: only the purchase time and the label matter here."""
    return pd.DataFrame(
        {"order_purchase_timestamp": pd.to_datetime(times, format="ISO8601"), "late": late},
    )


def test_missing_table_counts_nan_nat_and_none():
    frame = pd.DataFrame(
        {
            "a": [1.0, np.nan, 3.0, 4.0],
            "b": pd.to_datetime(["2018-01-01", None, None, "2018-01-04"]),
            "c": ["x", "y", None, "z"],
        }
    )
    table = look.missing_table(frame)
    assert table["missing"].to_dict() == {"a": 1, "b": 2, "c": 1}
    assert table.loc["b", "share"] == pytest.approx(0.5)


def test_late_by_month():
    frame = orders(["2018-02-01", "2018-02-28 23:00", "2018-03-01", "2018-03-02"], [1, 0, 1, 1])
    months = look.late_by_month(frame)
    assert list(months.index.astype(str)) == ["2018-02", "2018-03"]
    assert list(months["orders"]) == [2, 2]
    assert list(months["late_share"]) == [0.5, 1.0]


def test_share_newer_in_training():
    train = orders(["2018-01-01", "2018-01-02", "2018-01-03", "2018-01-04"], [0, 0, 0, 0])
    # Bought after all four training orders: none of them is newer.
    assert look.share_newer_in_training(train, orders(["2018-02-01"], [0])) == 0.0
    # Bought between the 2nd and the 3rd: 2 of 4 training orders are newer.
    assert look.share_newer_in_training(train, orders(["2018-01-02 12:00"], [0])) == 0.5


def test_week_rule_uses_the_week_of_purchase_and_gives_on_time_for_unseen_weeks():
    # Week of 5 March 2018: 2 of 3 training orders late. Week of 12 March: none late.
    train = orders(
        ["2018-03-05", "2018-03-06", "2018-03-07", "2018-03-12", "2018-03-13"], [1, 1, 0, 0, 0]
    )
    test = orders(["2018-03-08", "2018-03-14", "2018-06-01"], [1, 0, 1])
    predictions = look.week_rule(train, test, threshold=0.5)
    assert list(predictions) == [1, 0, 0]  # bad week, good week, a week never seen
    assert list(predictions.index) == list(test.index)


def test_score():
    labels = pd.Series([1, 0, 1, 0])
    result = look.score(labels, pd.Series([1, 1, 0, 0]))
    assert result == {"accuracy": 0.5, "caught": 1, "late": 2, "flagged": 2}


def test_distance_km():
    # São Paulo to Rio de Janeiro: about 360 km in a straight line.
    assert look.distance_km(-23.55, -46.63, -22.91, -43.17) == pytest.approx(361, abs=5)
    assert look.distance_km(-23.55, -46.63, -23.55, -46.63) == pytest.approx(0)
    assert np.isnan(look.distance_km(np.nan, -46.63, -22.91, -43.17))


def test_orders_from_items_goes_back_to_one_row_per_order():
    sp, rio = (-23.55, -46.63), (-22.91, -43.17)
    items = pd.DataFrame(
        {
            "order_id": ["o1", "o1", "o2", "o3"],
            "seller_id": ["s1", "s2", "s1", "s1"],
            "price": [10.0, 20.0, 5.0, 7.0],
            "freight": [1.0, 2.0, 3.0, 4.0],
            "weight_g": [500.0, 1500.0, np.nan, 250.0],
            "customer_lat": [sp[0], sp[0], sp[0], np.nan],
            "customer_lng": [sp[1], sp[1], sp[1], np.nan],
            "seller_lat": [sp[0], rio[0], rio[0], rio[0]],
            "seller_lng": [sp[1], rio[1], rio[1], rio[1]],
        }
    )
    frame = look.orders_from_items(items)
    assert list(frame.index) == ["o1", "o2", "o3"]
    assert frame.loc["o1", ["items", "sellers"]].tolist() == [2, 2]
    assert frame.loc["o1", ["price", "freight"]].tolist() == [30.0, 3.0]
    assert frame.loc["o1", "weight_kg"] == pytest.approx(2.0)
    assert np.isnan(frame.loc["o2", "weight_kg"])  # one item without weight: total unknown
    assert frame.loc["o1", "distance_km"] == pytest.approx(361, abs=5)  # the farthest seller
    assert np.isnan(frame.loc["o3", "distance_km"])  # customer position unknown


def test_late_by_quarter_leaves_out_missing_values():
    frame = pd.DataFrame(
        {"x": [1, 2, 3, 4, 5, 6, 7, 8, np.nan], "late": [0, 0, 0, 1, 0, 1, 1, 1, 1]}
    )
    quarters = look.late_by_quarter(frame, "x")
    assert list(quarters["orders"]) == [2, 2, 2, 2]  # the row with NaN is in no quarter
    assert list(quarters["late_share"]) == [0.0, 0.5, 0.5, 1.0]
