"""Tests against training-serving skew: one source of truth for the inputs, and a check of it.

From 'One feature, two codes: training-serving skew'. The late-delivery model must get, when it
serves, exactly the inputs it was trained on. Three kinds of test keep it so:

    the check     check_same_features() of checks.py finds every kind of difference the lab
                  of the page planted (another radius, rounding, a filled gap, missing rows)
                  and lets through the noise of the last digits
    the guard     the feature logic lives in features.py only: the service calls the training
                  functions, and no other module of src/orbit computes a distance, places a
                  zip code area on the map or counts promised days on its own
    the command   delivery_consistency.py compares both sides and exits 0 or 1 (with fakes);
                  with the shop's database (skipped without it), a sample of real orders shows
                  no skew, and a planted skew of 0.11% is caught
"""

import ast
import math
import os
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from orbit.models.delivery import features
from orbit.models.delivery.checks import check_same_features, feature_differences
from orbit.models.delivery.features import FEATURES
from orbit.serving import delivery_consistency, delivery_service
from orbit.serving.delivery_consistency import compare, requests_from_rows, sample_of
from orbit.serving.delivery_service import order_features, zip_map

# The training inputs of four made-up orders (index: order_id), one with an unknown distance.
TRAINING = pd.DataFrame(
    {
        "distance_km": [2132.351188, 357.9, 0.0, math.nan],
        "weight_kg": [2.5, 0.8, 12.0, 1.1],
        "promised_days": [15.0, 21.0, 9.0, 30.0],
    },
    index=pd.Index(["a", "b", "c", "d"], name="order_id"),
)


def served(**changes):
    """A copy of TRAINING with some columns replaced: what a (skewed) service might compute."""
    return TRAINING.assign(**changes)


# --- the check ----------------------------------------------------------------------------


def test_the_same_inputs_pass():
    assert check_same_features(TRAINING, TRAINING.copy()) == []


def test_noise_in_the_last_digits_passes():
    # Two reads of the zip map differ by about 1e-12 km: not a skew.
    noisy = served(distance_km=TRAINING["distance_km"] + 1e-12)
    assert check_same_features(TRAINING, noisy) == []


def test_another_radius_of_the_earth_is_caught():
    # 6378.137 instead of 6371 km: every distance 0.11% longer, far inside every limit.
    problems = check_same_features(TRAINING, served(distance_km=TRAINING["distance_km"] * 1.0011))
    assert len(problems) == 1
    assert problems[0].startswith("distance_km: 2 of 4 orders differ")  # 0 km stays 0 km


def test_rounding_is_caught():
    problems = check_same_features(TRAINING, served(distance_km=TRAINING["distance_km"].round()))
    assert problems and "distance_km: 2 of 4" in problems[0]


def test_a_filled_gap_is_caught_as_known_on_one_side():
    # The service puts 0 km where training left the distance unknown.
    problems = check_same_features(TRAINING, served(distance_km=TRAINING["distance_km"].fillna(0)))
    assert problems == [
        (
            "distance_km: 1 of 4 orders differ (1 known on one side only), "
            "largest difference 0 (d: training nan, served 0)"
        )
    ]


def test_both_unknown_counts_as_the_same():
    table = feature_differences(TRAINING, TRAINING.copy())
    assert table.loc["distance_km", "differ"] == 0


def test_a_shift_of_one_day_is_caught_with_an_example():
    problems = check_same_features(TRAINING, served(promised_days=TRAINING["promised_days"] - 1))
    assert problems == [
        "promised_days: 4 of 4 orders differ, largest difference 1 (a: training 15, served 14)"
    ]


def test_orders_on_one_side_only_are_reported():
    problems = check_same_features(TRAINING, TRAINING.drop(index="b"))
    assert problems == ["1 orders have training inputs but no served ones"]
    problems = check_same_features(TRAINING.drop(index="b"), TRAINING)
    assert problems == ["1 orders have served inputs but no training ones"]


def test_the_table_has_one_row_per_input():
    table = feature_differences(TRAINING, served(weight_kg=TRAINING["weight_kg"] * 1000))
    assert list(table.index) == FEATURES
    assert table.loc["weight_kg", "differ"] == 4
    assert table.loc["weight_kg", "largest"] == pytest.approx(12.0 * 999)


# --- the guard: one source of truth -------------------------------------------------------


def test_the_service_calls_the_training_functions():
    # The very same function objects, not copies: one code for both sides.
    assert delivery_service.features_from_items is features.features_from_items
    assert delivery_service.promised_days is features.promised_days
    assert delivery_service.load_zip_positions is features.load_zip_positions
    # The zip map of the service and the training query share one SQL text.
    assert features.ZIP_POSITION_SQL in features.ITEM_ROWS_SQL


# Signs of feature logic: the trigonometry of a distance, a radius of the Earth, a query that
# places zip code areas on the map, the SQL that counts promised days.
FEATURE_LOGIC_NAMES = {"arcsin", "asin", "radians", "deg2rad", "hypot", "haversine_distances"}
FEATURE_LOGIC_NUMBERS = {6371, 6378.137}
FEATURE_LOGIC_TEXTS = ("from geolocation", "estimated_delivery_date::date")
SOURCE = Path(__file__).resolve().parents[1] / "src" / "orbit"
# Known lines that match the scan but compute no input of the model, each with its reason.
NOT_FEATURE_LOGIC = {
    # 'A safe SQL tool' shows its row limit on the biggest table; nothing is computed from it.
    ("text_to_sql/safe_sql.py", "from geolocation"),
    # 'Define a number once: the semantic layer' checks the late delivery rate against the
    # handbook's rule written as SQL (a report number, counted by month); no model input.
    ("pipelines/semantic.py", "estimated_delivery_date::date"),
}


def feature_logic_in(path: Path, root: Path = SOURCE) -> list[str]:
    """The lines of one Python file that look like feature logic, as "file:line: what".

    The file is named from `root` (src/orbit by default), so that a failure says where to look.
    """
    found = []
    for node in ast.walk(ast.parse(path.read_text(), filename=str(path))):
        what = ""
        if isinstance(node, ast.Attribute) and node.attr in FEATURE_LOGIC_NAMES:
            what = node.attr
        elif isinstance(node, ast.Name) and node.id in FEATURE_LOGIC_NAMES:
            what = node.id
        elif isinstance(node, ast.Constant) and not isinstance(node.value, bool):
            value = node.value
            if isinstance(value, int | float) and value in FEATURE_LOGIC_NUMBERS:
                what = repr(value)
            elif isinstance(value, str):
                text = " ".join(value.lower().split())  # one space between words
                what = next((t for t in FEATURE_LOGIC_TEXTS if t in text), "")
        if what:
            found.append(f"{path.relative_to(root)}:{node.lineno}: {what}")
    return found


def test_feature_logic_lives_only_in_features_py():
    """No module of src/orbit but features.py computes the model's inputs by itself.

    If this fails, a second code for an input has appeared: move it into features.py and call
    it from both sides ('One feature, two codes: training-serving skew').
    """
    others = [p for p in sorted(SOURCE.rglob("*.py")) if p != Path(features.__file__).resolve()]
    assert len(others) > 20  # the scan really looked at the package
    found = [line for path in others for line in feature_logic_in(path)]
    found = [
        line
        for line in found
        if (line.split(":")[0], line.split(": ", 1)[1]) not in NOT_FEATURE_LOGIC
    ]
    assert found == []


def test_the_guard_sees_a_second_code(tmp_path):
    # The guard itself must catch what it looks for: a hand-written haversine and its radius.
    second = tmp_path / "fast_path.py"
    second.write_text("import math\nR = 6371.0\nd = 2 * R * math.asin(0.1)\n")
    assert feature_logic_in(second, tmp_path) == ["fast_path.py:2: 6371.0", "fast_path.py:3: asin"]


# --- the command, with fakes --------------------------------------------------------------

# Three zip code areas with made-up positions (city centers), and the raw facts of 3 orders.
ZIPS = pd.DataFrame(
    {"lat": [-23.55, -8.05, -30.03], "lng": [-46.63, -34.88, -51.23]},
    index=pd.Index(["01310", "50030", "90010"], name="zip"),
)
RAW = pd.DataFrame(
    {
        "order_id": ["o1", "o2", "o2", "o3"],
        "customer_zip": ["50030", "90010", "90010", "99999"],
        "purchase_time": pd.to_datetime(["2018-06-02 10:15", "2018-06-03 23:59"] * 2),
        "promised": pd.to_datetime(["2018-06-17", "2018-06-20", "2018-06-20", "2018-06-25"]),
        "seller_zip": ["01310", "01310", "50030", "01310"],
        "weight_g": [2500.0, 300.0, math.nan, 1000.0],
    }
)


def test_requests_from_rows_groups_items_into_orders():
    requests = requests_from_rows(RAW)
    assert list(requests) == ["o1", "o2", "o3"]
    assert requests["o2"]["items"] == [
        {"seller_zip": "01310", "weight_g": 300.0},
        {"seller_zip": "50030", "weight_g": None},  # NULL weight: allowed, unknown
    ]
    assert str(requests["o2"]["promised_date"]) == "2018-06-20"


def test_compare_finds_no_skew_on_the_one_path_and_a_skew_on_another():
    requests = requests_from_rows(RAW)
    zips = zip_map(ZIPS)
    ids, orders, refused = delivery_consistency.valid_orders(requests)
    assert refused == {}
    training = delivery_consistency.served_inputs(ids, orders, zips)  # the one path
    result = compare(requests, training, zips)
    assert result.problems == [] and result.compared == 3

    def in_miles(orders, zips):
        """A skewed path: the one path, with the distance in miles."""
        out = order_features(orders, zips)
        return out.assign(distance_km=out["distance_km"] * 0.621371)

    result = compare(requests, training, zips, path=in_miles)
    assert len(result.problems) == 1 and result.problems[0].startswith("distance_km: 2 of 3")


def test_a_real_order_the_service_refuses_is_a_problem():
    requests = requests_from_rows(RAW)
    requests["o1"]["customer_zip"] = "5003"  # four digits: refused with 422
    zips = zip_map(ZIPS)
    result = compare(requests, TRAINING.iloc[:0], zips)
    assert result.refused == {"o1": "String should match pattern '^[0-9]{5}$'"}
    assert result.problems[0].startswith("the service refuses 1 real orders")


def test_main_exits_0_without_skew_and_1_with_it(monkeypatch, capsys):
    requests = requests_from_rows(RAW)
    zips = zip_map(ZIPS)
    ids, orders, _ = delivery_consistency.valid_orders(requests)
    training = delivery_consistency.served_inputs(ids, orders, zips)

    class FakeConnection:  # what `with connect() as conn` needs, and nothing else
        def __enter__(self):
            return self

        def __exit__(self, *exc):
            return False

    monkeypatch.setattr("orbit.data.shop_db.connect", lambda: FakeConnection())
    monkeypatch.setattr(delivery_consistency, "load_requests", lambda conn: requests)
    monkeypatch.setattr(features, "load_zip_positions", lambda conn: ZIPS)
    monkeypatch.setattr(features, "load_features", lambda conn: training)
    assert delivery_consistency.main([]) == 0
    assert capsys.readouterr().out.rstrip().endswith("no skew")
    skewed = training.assign(promised_days=training["promised_days"] + 1)
    monkeypatch.setattr(features, "load_features", lambda conn: skewed)
    assert delivery_consistency.main([]) == 1
    assert "promised_days: 3 of 3 orders differ" in capsys.readouterr().out


def test_a_sample_is_repeatable():
    requests = {str(i): {} for i in range(100)}
    first, second = sample_of(requests, 10, seed=0), sample_of(requests, 10, seed=0)
    assert list(first) == list(second) and len(first) == 10
    assert sample_of(requests, None, seed=0) is requests


# --- the command on the real shop (needs the database; skipped without it) ------------------


@pytest.fixture(scope="module")
def shop():
    """A random 3,000 real orders as requests, the training inputs and the zip map."""
    psycopg = pytest.importorskip("psycopg")
    from orbit.data.shop_db import connect

    try:
        conn = connect(connect_timeout=2)
    except (psycopg.Error, SystemExit) as error:  # no server, or no .env with a password
        if os.environ.get("ORBIT_REQUIRE_DB") == "1":
            pytest.fail(f"ORBIT_REQUIRE_DB=1 but PostgreSQL is not reachable: {error}")
        pytest.skip(f"PostgreSQL is not reachable: {error}")
    with conn:
        requests = sample_of(delivery_consistency.load_requests(conn), 3_000, seed=0)
        return requests, features.load_features(conn), zip_map(features.load_zip_positions(conn))


def test_real_orders_show_no_skew(shop):
    requests, training, zips = shop
    result = compare(requests, training, zips)
    assert result.compared == 3_000
    assert result.problems == []


def test_a_planted_skew_of_a_tenth_of_a_percent_is_caught(shop):
    requests, training, zips = shop

    def other_radius(orders, zips):
        """The one path with the Earth's radius at the equator: distances 0.11% longer."""
        out = order_features(orders, zips)
        return out.assign(distance_km=out["distance_km"] * (6378.137 / 6371.0))

    result = compare(requests, training, zips, path=other_radius)
    assert len(result.problems) == 1 and result.problems[0].startswith("distance_km:")
    assert result.table.loc["distance_km", "differ"] > 2_900  # all but a few
    np.testing.assert_array_equal(result.table.loc[["weight_kg", "promised_days"], "differ"], 0)
