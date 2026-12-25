"""Tests for the first late-delivery model: its three inputs (features.py) and its life (train.py).

All but the last test need no database: they build a few made-up items and orders by hand,
train the pipeline on a tiny table, and save and load it in a temporary folder. The last test
builds the inputs from the real shop; it is skipped when PostgreSQL cannot be reached.
"""

import math

import numpy as np
import pandas as pd
import pytest

from orbit.models.delivery.data import LABEL
from orbit.models.delivery.features import (
    FEATURES,
    add_features,
    distance_km,
    features_from_items,
    load_features,
)
from orbit.models.delivery.train import (
    build_pipeline,
    caught_in_top,
    late_probability,
    load_model,
    made_up_orders,
    save_model,
)

SAO_PAULO = (-23.55, -46.63)
RIO = (-22.91, -43.17)

# --- The distance helper ------------------------------------------------------------------------


def test_sao_paulo_to_rio_is_about_360_km():
    assert distance_km(*SAO_PAULO, *RIO) == pytest.approx(360, abs=10)


def test_the_same_place_is_zero_km_and_a_missing_position_gives_nan():
    assert distance_km(*SAO_PAULO, *SAO_PAULO) == pytest.approx(0)
    assert math.isnan(distance_km(np.nan, -46.63, *RIO))


def test_distance_works_on_whole_columns():
    lat = pd.Series([SAO_PAULO[0], RIO[0]])
    lng = pd.Series([SAO_PAULO[1], RIO[1]])
    km = distance_km(lat, lng, pd.Series([RIO[0]] * 2), pd.Series([RIO[1]] * 2))
    assert km.tolist() == pytest.approx([360, 0], abs=10)


# --- From items to one row per order ------------------------------------------------------------

# Made-up items, the rows ITEM_ROWS_SQL returns. Order "a" has two items from two sellers (Rio
# and São Paulo) to a customer in São Paulo; "b" has an item without a weight; "c" has one
# seller without a map position and one with; "d" has a customer without a map position.
ITEMS = pd.DataFrame(
    {
        "order_id": ["a", "a", "b", "b", "c", "c", "d"],
        "promised_days": [20, 20, 10, 10, 30, 30, 5],
        "weight_g": [1500.0, 500.0, 300.0, np.nan, 100.0, 100.0, 800.0],
        "customer_lat": [SAO_PAULO[0]] * 6 + [np.nan],
        "customer_lng": [SAO_PAULO[1]] * 6 + [np.nan],
        "seller_lat": [RIO[0], SAO_PAULO[0], RIO[0], RIO[0], np.nan, RIO[0], RIO[0]],
        "seller_lng": [RIO[1], SAO_PAULO[1], RIO[1], RIO[1], np.nan, RIO[1], RIO[1]],
    }
)


def test_one_row_per_order_with_the_three_inputs():
    features = features_from_items(ITEMS)
    assert list(features.index) == ["a", "b", "c", "d"]
    assert list(features.columns) == FEATURES


def test_distance_is_to_the_farthest_seller():
    features = features_from_items(ITEMS)
    assert features.loc["a", "distance_km"] == pytest.approx(360, abs=10)  # Rio, not São Paulo
    assert features.loc["c", "distance_km"] == pytest.approx(360, abs=10)  # the known seller
    assert math.isnan(features.loc["d", "distance_km"])  # no customer position: missing


def test_weight_is_the_sum_and_missing_if_any_item_has_none():
    features = features_from_items(ITEMS)
    assert features.loc["a", "weight_kg"] == pytest.approx(2.0)  # 1500 g + 500 g
    assert math.isnan(features.loc["b", "weight_kg"])  # not 0.3 kg: that would look lighter
    assert features.loc["a", "promised_days"] == 20


class FakeColumn:
    """One column description, like psycopg's: only the name is used."""

    def __init__(self, name):
        self.name = name


class FakeConnection:
    """A stand-in for a database connection that answers ITEM_ROWS_SQL with two items.

    The database sends a missing number as None; load_features() must turn it into NaN.
    """

    def execute(self, sql):
        assert "geolocation" in sql and "order_items" in sql
        return self

    @property
    def description(self):
        return [FakeColumn(name) for name in ITEMS.columns]

    def fetchall(self):
        return [
            ("x", 12, 400.0, SAO_PAULO[0], SAO_PAULO[1], RIO[0], RIO[1]),
            ("y", 8, None, SAO_PAULO[0], SAO_PAULO[1], None, None),
        ]


def test_load_features_with_a_fake_connection():
    features = load_features(FakeConnection())
    assert features.loc["x", "distance_km"] == pytest.approx(360, abs=10)
    assert features.loc["x", "weight_kg"] == pytest.approx(0.4)
    assert features.loc["y"].isna().tolist() == [True, True, False]  # no seller, no weight


def test_add_features_keeps_the_orders_and_their_order():
    orders = pd.DataFrame({"order_id": ["c", "zzz", "a"], LABEL: [0, 1, 0]}, index=[7, 8, 9])
    joined = add_features(orders, features_from_items(ITEMS))
    assert list(joined.index) == [7, 8, 9]
    assert list(joined["order_id"]) == ["c", "zzz", "a"]
    assert joined.loc[8, FEATURES].isna().all()  # an order without items gets NaN, not 0


# --- The pipeline: train, score, save, load -----------------------------------------------------

# A tiny training table: in it, far orders are late and near ones are on time. One distance is
# missing, so the fill step has something to do.
TINY = pd.DataFrame(
    {
        "distance_km": [50.0, 80.0, 120.0, np.nan, 1500.0, 2000.0, 2500.0, 3000.0],
        "weight_kg": [1.0, 2.0, 0.5, 1.0, 1.0, 3.0, 2.0, 0.5],
        "promised_days": [20.0, 25.0, 22.0, 24.0, 21.0, 23.0, 20.0, 26.0],
        LABEL: [0, 0, 0, 0, 1, 1, 1, 1],
    }
)


def trained_on_tiny():
    model = build_pipeline()
    return model.fit(TINY[FEATURES], TINY[LABEL])


def test_the_pipeline_has_three_named_steps():
    assert list(build_pipeline().named_steps) == ["fill", "scale", "model"]


def test_fit_learns_the_fill_value_and_probabilities_follow_the_examples():
    model = trained_on_tiny()
    # The median of the seven known distances: 50, 80, 120, 1500, 2000, 2500, 3000 -> 1500.
    assert model.named_steps["fill"].statistics_[0] == pytest.approx(1500)
    probabilities = late_probability(model, made_up_orders())
    assert ((probabilities > 0) & (probabilities < 1)).all()
    assert probabilities[0] > probabilities[1]  # the far order is riskier than the near one


def test_caught_in_top_counts_late_orders_among_the_riskiest():
    labels = pd.Series([1, 0, 0, 1])
    probabilities = np.array([0.9, 0.1, 0.5, 0.2])
    assert caught_in_top(labels, probabilities, 0.5) == (2, 1)  # 0.9 (late) and 0.5 (not)
    assert caught_in_top(labels, probabilities, 1.0) == (4, 2)  # everyone: every late order


def test_save_and_load_give_the_same_answers(tmp_path):
    model = trained_on_tiny()
    path = tmp_path / "models" / "first_model.joblib"  # a folder that does not exist yet
    size = save_model(model, path)
    assert path.exists() and size == path.stat().st_size > 0
    loaded = load_model(path)
    new = made_up_orders()
    assert late_probability(loaded, new) == pytest.approx(late_probability(model, new))


def test_the_made_up_orders_use_the_distance_helper():
    new = made_up_orders()
    assert list(new.columns) == FEATURES
    assert new.loc["to Recife", "distance_km"] == pytest.approx(2130, abs=20)
    assert new.loc["to Campinas", "distance_km"] < 100


# --- Against the real database (skipped without one) ----------------------------------------------


def test_load_features_on_the_real_database():
    psycopg = pytest.importorskip("psycopg")
    from orbit.data.shop_db import connect

    try:
        conn = connect(connect_timeout=2)
    except (psycopg.Error, SystemExit) as error:  # no server, or no .env with a password
        pytest.skip(f"PostgreSQL is not reachable: {error}")
    with conn:
        features = load_features(conn)
    assert len(features) == 96470
    assert features.isna().sum().to_dict() == {
        "distance_km": 476,
        "weight_kg": 16,
        "promised_days": 0,
    }
