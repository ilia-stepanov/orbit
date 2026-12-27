"""Data tests of the late-delivery model, on made-up orders: does each rule catch its problem?

From 'Tests for machine learning code'. The rules live in src/orbit/models/delivery/checks.py
and run on the real shop in tests/test_delivery_data_and_behavior.py. Here they run on
made-up orders (synthetic.py), first clean (no problem may be reported: a rule that cries
wolf gets switched off), then with one problem planted at a time (the rule must say so). No
database; the whole file runs in well under a second.
"""

from dataclasses import replace

import numpy as np
import pandas as pd
import pytest

from orbit.models.delivery.checks import (
    FLOORS,
    LIMITS,
    check_examples,
    check_split,
    effect_of_change,
)
from orbit.models.delivery.data import LABEL
from orbit.models.delivery.split import split_by_time
from orbit.models.delivery.synthetic import synthetic_orders
from orbit.models.delivery.train import build_pipeline

# The made-up table has 2,000 orders, not 90,000: lower that one limit, keep all the others.
SMALL = replace(LIMITS, min_orders=1_000)


def clean():
    """2,000 made-up orders in the form of the real examples (seed 7: the same every time)."""
    return synthetic_orders(n=2_000, seed=7)


def test_clean_made_up_orders_raise_no_alarm():
    assert check_examples(clean(), SMALL) == []


# Each planted problem: a name, a function that breaks a copy of the clean table, and a word
# that must appear in the report. The comments say which real bug each one stands for.
def _repeat_rows(o):  # a join that repeats orders (one row per item instead of per order)
    return pd.concat([o, o.head(5)], ignore_index=True)


def _label_two(o):  # a label made by adding two flags instead of comparing days
    o.loc[o.index[:3], LABEL] = 2
    return o


def _label_flipped(o):  # 1 means "on time" by mistake: 93% "late"
    o[LABEL] = 1 - o[LABEL]
    return o


def _grams(o):  # weight_g / 1000 forgotten: the parcels weigh grams, read as kilograms
    o["weight_kg"] = o["weight_kg"] * 1000
    return o


def _degrees(o):  # haversine on degrees instead of radians gives distances of 10,000 km
    o["distance_km"] = o["distance_km"] * 30
    return o


def _promised_backwards(o):  # purchase - promised instead of promised - purchase
    o["promised_days"] = -o["promised_days"]
    return o


def _holes(o):  # a LEFT JOIN that lost its key: distance missing for most orders
    o.loc[o.index[::2], "distance_km"] = np.nan
    return o


def _text_dates(o):  # dates left as text, so date arithmetic would fail later
    o["order_purchase_timestamp"] = o["order_purchase_timestamp"].astype(str)
    return o


def _lost_column(o):  # a refactoring renamed a column
    return o.rename(columns={"promised_days": "promised"})


def _promised_before_purchase(o):  # dates swapped while loading
    o.loc[o.index[:4], "order_estimated_delivery_date"] = pd.Timestamp("2017-01-01")
    return o


def _too_few(o):  # a WHERE clause that keeps one month only
    return o.head(500)


PLANTED = [
    ("repeated orders", _repeat_rows, "more than once"),
    ("a label of 2", _label_two, "0 or 1"),
    ("flipped labels", _label_flipped, "late share"),
    ("grams read as kilograms", _grams, "weight_kg"),
    ("distance on degrees", _degrees, "distance_km"),
    ("promised days backwards", _promised_backwards, "promised_days"),
    ("half the distances missing", _holes, "missing"),
    ("dates as text", _text_dates, "time values"),
    ("a renamed column", _lost_column, "missing columns"),
    ("a promise before the purchase", _promised_before_purchase, "before the purchase"),
    ("too few orders", _too_few, "only 500 orders"),
]


@pytest.mark.parametrize(("breaks", "word"), [p[1:] for p in PLANTED], ids=[p[0] for p in PLANTED])
def test_each_planted_problem_is_reported(breaks, word):
    problems = check_examples(breaks(clean()), SMALL)
    assert any(word in problem for problem in problems), problems


def test_a_few_known_oddities_pass_and_more_fail():
    # The real shop has 4 impossible distances in 96,470 orders. The rule allows 0.01%.
    orders = synthetic_orders(n=20_000, seed=7)
    orders.loc[orders.index[:2], "distance_km"] = 8_678.0  # 2 of 20,000 = 0.01%: allowed
    assert check_examples(orders, SMALL) == []
    orders.loc[orders.index[:3], "distance_km"] = 8_678.0  # 3 of 20,000: too many
    assert check_examples(orders, SMALL) == [
        "distance_km: 3 orders outside 0 to 4500 (0.015%, more than 0.01%)"
    ]


def test_the_split_by_time_passes_its_checks():
    orders = clean()
    train, test = split_by_time(orders)
    assert check_split(orders, train, test) == []


def test_a_random_split_is_caught():
    orders = clean()
    shuffled = orders.sample(frac=1, random_state=0)  # random rows, not by time
    train, test = shuffled.iloc[:1_200], shuffled.iloc[1_200:]
    newest = train["order_purchase_timestamp"].max()
    expected = f"a training order ({newest}) is not older than the exam's first"
    assert check_split(orders, train, test) == [expected]


def test_an_order_in_both_parts_and_a_lost_order_are_caught():
    orders = clean()
    train, test = split_by_time(orders)
    overlap = pd.concat([train, test.head(1)])  # the first exam order also trains
    problems = check_split(orders, overlap, test)
    assert "1 orders are in both the training set and the exam" in problems
    assert any("is not all" in p for p in check_split(orders, train, test.iloc[1:]))


def test_effect_of_change_measures_the_move_and_leaves_the_orders_alone():
    orders = clean()
    model = build_pipeline().fit(
        orders[["distance_km", "weight_kg", "promised_days"]], orders[LABEL]
    )
    before = orders.copy()
    moved = effect_of_change(model, orders, "promised_days", 5)
    assert moved.shape == (len(orders),)
    assert (moved < 0).all()  # the made-up rule: more promised days, fewer late orders
    pd.testing.assert_frame_equal(orders, before)  # the caller's table is unchanged


def test_the_floors_sit_below_the_measured_range_and_above_a_coin():
    # The measured exam: AUC 0.7343 (bootstrap 0.7178 to 0.7509); a coin scores 0.5.
    assert 0.5 < FLOORS.min_auc < 0.7178
    # Leo's list: 76 of 930 (bootstrap 60 to 92); a random list catches 33.6.
    assert 33.6 < FLOORS.min_caught_in_top < 60
