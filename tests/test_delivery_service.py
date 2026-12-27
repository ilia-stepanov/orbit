"""Tests for the prediction service of the late-delivery model: delivery_service.py.

From 'A prediction service'. No tracking server and no trained model file are needed: a small
pipeline is trained on made-up orders (synthetic.py) and handed to the service, with a zip map
of five areas. FastAPI's TestClient (a pretend client that sends requests to the service inside
the same Python program, without a network) runs the lifespan and the endpoints.

    endpoints    /health, /model, /predict and /predict/batch answer, with the stamp
    one path     the answer equals what the training code computes for the same order
    checks       wrong requests get 422 with the reason, and score() never runs for them
    real data    (needs the shop's database; skipped without it) every real delivered order
                 passes the checks, and the service computes exactly the training inputs
"""

import math
import os

import numpy as np
import pandas as pd
import pytest
from fastapi.testclient import TestClient

from orbit.models.delivery.data import LABEL
from orbit.models.delivery.features import FEATURES, distance_km, features_from_items
from orbit.models.delivery.features import promised_days as count_promised_days
from orbit.models.delivery.registry import InUse
from orbit.models.delivery.synthetic import synthetic_orders
from orbit.models.delivery.train import build_pipeline, late_probability
from orbit.serving import delivery_service
from orbit.serving.delivery_service import MAX_BATCH, MAX_ITEMS, Order, create_app

# Five zip code areas with made-up map positions (the centers of five cities).
ZIPS = pd.DataFrame(
    {
        "lat": [-23.55, -8.05, -22.91, -22.91, -30.03],
        "lng": [-46.63, -34.88, -47.06, -43.17, -51.23],
    },
    index=pd.Index(["01310", "50030", "13010", "20040", "90010"], name="zip"),
)

# One valid order: a 2.5 kg parcel from São Paulo to Recife, promised in 15 days.
TO_RECIFE = {
    "order_id": "test-1",
    "customer_zip": "50030",
    "purchase_time": "2018-06-02T10:15:00",
    "promised_date": "2018-06-17",
    "items": [{"seller_zip": "01310", "weight_g": 2500}],
}


@pytest.fixture(scope="module")
def in_use():
    """A small model trained on 2,000 made-up orders, wrapped as the registry would give it."""
    orders = synthetic_orders(2_000, seed=1)
    model = build_pipeline().fit(orders[FEATURES], orders[LABEL])
    return InUse(model, "late-delivery", "7", "champion", "run-test", "0" * 64, "test", "now")


@pytest.fixture(scope="module")
def client(in_use):
    """A TestClient of the service with the small model and the five-area zip map.

    `with` runs the lifespan, as uvicorn does at start, so load_in_use() and the database
    are never touched: both were handed in.
    """
    with TestClient(create_app(in_use, ZIPS)) as test_client:
        yield test_client


def order(**changes):
    """TO_RECIFE with some fields changed (a new dict; TO_RECIFE itself is not touched)."""
    return {**TO_RECIFE, **changes}


# --- endpoints ----------------------------------------------------------------------------


def test_health(client):
    response = client.get("/health")
    assert response.json() == {"status": "ok"}
    assert response.headers["server-timing"].startswith("app;dur=")


def test_model_says_which_version_answers(client):
    found = client.get("/model").json()
    assert (found["model"], found["version"], found["run_id"]) == ("late-delivery", "7", "run-test")
    assert found["inputs"] == FEATURES
    assert found["zip_areas"] == 5


def test_the_warm_up_judges_one_order_at_start(in_use, monkeypatch):
    calls = []
    real_score = delivery_service.score

    def counting_score(*args, **kwargs):
        calls.append(args[0])
        return real_score(*args, **kwargs)

    monkeypatch.setattr(delivery_service, "score", counting_score)
    with TestClient(create_app(in_use, ZIPS, warm_up=True)):
        assert calls == [[delivery_service.WARM_UP_ORDER]]  # before any request
    calls.clear()
    with TestClient(create_app(in_use, ZIPS, warm_up=False)):
        assert calls == []


def test_predict_answers_with_the_stamp_and_the_inputs(client):
    response = client.post("/predict", json=TO_RECIFE)
    assert response.status_code == 200
    answer = response.json()
    assert answer["order_id"] == "test-1"
    assert answer["model"] == {"model": "late-delivery", "version": "7", "run_id": "run-test"}
    assert 0 < answer["late_probability"] < 1
    assert answer["inputs"]["distance_km"] == pytest.approx(2130.4, abs=0.1)
    assert answer["inputs"]["weight_kg"] == 2.5
    assert answer["inputs"]["promised_days"] == 15
    assert answer["notes"] == []


def test_predict_reports_its_steps_in_server_timing(client):
    header = client.post("/predict", json=TO_RECIFE).headers["server-timing"]
    steps = dict(part.split(";dur=") for part in header.split(", "))
    assert set(steps) == {"features", "model", "answer", "app"}
    # "app" (the middleware: everything FastAPI did) includes our three steps.
    ours = float(steps["features"]) + float(steps["model"]) + float(steps["answer"])
    assert float(steps["app"]) >= ours
    assert all(float(ms) >= 0 for ms in steps.values())


def test_batch_gives_the_same_answers_as_one_by_one(client):
    orders = [
        TO_RECIFE,
        order(order_id="near", customer_zip="13010"),
        order(order_id="two items", items=[*TO_RECIFE["items"], {"seller_zip": "90010", "weight_g": 500}]),
    ]  # fmt: skip
    batch = client.post("/predict/batch", json={"orders": orders}).json()["predictions"]
    alone = [client.post("/predict", json=one).json() for one in orders]
    assert [a["order_id"] for a in batch] == ["test-1", "near", "two items"]
    for together, single in zip(batch, alone, strict=True):
        assert together["late_probability"] == pytest.approx(single["late_probability"], abs=1e-12)
        assert together["inputs"] == single["inputs"]


# --- one path: the service computes what training computes -----------------------------------


def test_the_answer_equals_the_training_code_on_the_same_order(client, in_use):
    """The same items, through features_from_items() and late_probability() by hand."""
    items = pd.DataFrame(
        {
            "order_id": ["x", "x"],
            "promised_days": [15, 15],
            "weight_g": [2500.0, 500.0],
            "customer_lat": [-8.05, -8.05],
            "customer_lng": [-34.88, -34.88],
            "seller_lat": [-23.55, -30.03],
            "seller_lng": [-46.63, -51.23],
        }
    )
    expected = late_probability(in_use.model, features_from_items(items))[0]
    two_items = order(items=[*TO_RECIFE["items"], {"seller_zip": "90010", "weight_g": 500}])
    answer = client.post("/predict", json=two_items).json()
    assert answer["late_probability"] == pytest.approx(expected, abs=1e-12)
    # The distance is to the FARTHEST seller (Porto Alegre), as in training.
    assert answer["inputs"]["distance_km"] == pytest.approx(
        distance_km(-30.03, -51.23, -8.05, -34.88)
    )
    assert answer["inputs"]["weight_kg"] == 3.0


def test_farther_means_more_likely_late(client):
    far = client.post("/predict", json=TO_RECIFE).json()["late_probability"]
    near = client.post("/predict", json=order(customer_zip="13010")).json()["late_probability"]
    assert far > near


def test_an_unknown_zip_area_leaves_the_distance_unknown(client, in_use):
    answer = client.post("/predict", json=order(customer_zip="99999")).json()
    assert answer["inputs"]["distance_km"] is None
    assert "distance_km is unknown" in answer["notes"][0]
    # The pipeline fills the gap with the training median, as for the 476 real orders.
    unknown = pd.DataFrame({"distance_km": [np.nan], "weight_kg": [2.5], "promised_days": [15.0]})
    assert answer["late_probability"] == pytest.approx(late_probability(in_use.model, unknown)[0])


def test_an_unknown_weight_is_null_not_zero(client):
    answer = client.post("/predict", json=order(items=[{"seller_zip": "01310", "weight_g": None}]))
    assert answer.json()["inputs"]["weight_kg"] is None
    assert "weight_kg is unknown" in answer.json()["notes"][0]


def test_a_time_with_a_time_zone_becomes_shop_time(client):
    # 01:30 in London time (UTC) on 3 June is 22:30 on 2 June in São Paulo: 15 days, not 14.
    answer = client.post("/predict", json=order(purchase_time="2018-06-03T01:30:00+00:00"))
    assert answer.json()["inputs"]["promised_days"] == 15


def test_promised_days_drops_the_time_of_day():
    assert count_promised_days("2018-06-01 23:59", "2018-06-15") == 14
    assert count_promised_days("2018-06-01 00:00", "2018-06-15") == 14


# --- checks: wrong requests get 422 --------------------------------------------------------


@pytest.mark.parametrize(
    ("changes", "where"),
    [
        ({"customer_zip": "1310"}, ["body", "customer_zip"]),  # four digits
        ({"customer_zip": 50030}, ["body", "customer_zip"]),  # a number, not text
        ({"purchase_time": "yesterday"}, ["body", "purchase_time"]),
        ({"items": []}, ["body", "items"]),  # no item at all
        ({"items": [{"seller_zip": "01310", "weight_g": -5}]}, ["body", "items", 0, "weight_g"]),
        (
            {"items": [{"seller_zip": "01310", "weight_g": "2500"}]},
            ["body", "items", 0, "weight_g"],
        ),
        ({"items": [{"seller_zip": "01310"}]}, ["body", "items", 0, "weight_g"]),  # missing
        ({"items": [{"seller_zip": "01310", "weight": 2500}]}, ["body", "items", 0, "weight"]),
        ({"color": "red"}, ["body", "color"]),  # a field the service does not know
        ({"promised_date": "2018-06-01"}, ["body"]),  # before the purchase
        ({"promised_date": "2019-06-01"}, ["body"]),  # 364 days: more than 200
        ({"items": [{"seller_zip": "01310", "weight_g": 200_000}] * 2}, ["body"]),  # 400 kg
        ({"items": [{"seller_zip": "01310", "weight_g": 1}] * (MAX_ITEMS + 1)}, ["body", "items"]),
    ],
)
def test_a_wrong_request_gets_422_and_says_where(client, monkeypatch, changes, where):
    def must_not_run(*args, **kwargs):
        raise AssertionError("score() ran for an invalid request")

    monkeypatch.setattr(delivery_service, "score", must_not_run)
    response = client.post("/predict", json=order(**changes))
    assert response.status_code == 422
    assert where in [problem["loc"] for problem in response.json()["detail"]]


def test_a_batch_has_a_limit(client):
    response = client.post("/predict/batch", json={"orders": [TO_RECIFE] * (MAX_BATCH + 1)})
    assert response.status_code == 422


def test_not_json_at_all(client):
    response = client.post(
        "/predict", content=b"not json", headers={"content-type": "application/json"}
    )
    assert response.status_code == 422


# --- real data: every real order, through the service's path -------------------------------

# The raw facts of every delivered order, as a checkout would know them: one row per item.
RAW_ITEMS_SQL = """
SELECT o.order_id, c.customer_zip_code_prefix AS customer_zip,
       o.order_purchase_timestamp AS purchase_time,
       o.order_estimated_delivery_date AS promised,
       s.seller_zip_code_prefix AS seller_zip, p.product_weight_g::float8 AS weight_g
FROM orders o
JOIN customers c   USING (customer_id)
JOIN order_items i USING (order_id)
JOIN products p    USING (product_id)
JOIN sellers s     USING (seller_id)
WHERE o.order_status = 'delivered' AND o.order_delivered_customer_date IS NOT NULL
ORDER BY o.order_id, i.order_item_id
"""


@pytest.fixture(scope="module")
def shop():
    """The raw items, the zip map and the training inputs, read once from the real database."""
    psycopg = pytest.importorskip("psycopg")
    from orbit.data.shop_db import connect
    from orbit.models.delivery.features import load_features, load_zip_positions

    try:
        conn = connect(connect_timeout=2)
    except (psycopg.Error, SystemExit) as error:  # no server, or no .env with a password
        if os.environ.get("ORBIT_REQUIRE_DB") == "1":
            pytest.fail(f"ORBIT_REQUIRE_DB=1 but PostgreSQL is not reachable: {error}")
        pytest.skip(f"PostgreSQL is not reachable: {error}")
    with conn:
        cursor = conn.execute(RAW_ITEMS_SQL)
        raw = pd.DataFrame(cursor.fetchall(), columns=[c.name for c in cursor.description])
        return raw, load_zip_positions(conn), load_features(conn)


def test_every_real_order_passes_the_checks_and_gets_the_training_inputs(shop):
    """96,470 real orders as requests: none refused, and the inputs equal training's.

    The distances may differ in their last digits: PostgreSQL averages the map points with
    parallel workers, so two reads of the zip map can differ by about 1e-12 km ('Which model
    is the real one? A registry'). The weights and promised days must be equal.
    """
    raw, zips, training = shop
    # One request per order: the rows are sorted by order, so a new order_id starts a new one.
    requests: dict[str, dict] = {}
    for row in raw.itertuples(index=False):
        if row.order_id not in requests:
            requests[row.order_id] = {
                "customer_zip": row.customer_zip,
                "purchase_time": row.purchase_time,
                "promised_date": row.promised.date(),
                "items": [],
            }
        weight = None if math.isnan(row.weight_g) else row.weight_g
        requests[row.order_id]["items"].append({"seller_zip": row.seller_zip, "weight_g": weight})
    ids = list(requests)
    orders = [Order.model_validate(request) for request in requests.values()]  # the checks
    served = delivery_service.order_features(orders, delivery_service.zip_map(zips))
    served.index = pd.Index(ids, name="order_id")
    expected = training.loc[ids]
    assert len(served) == len(training) == 96_470
    np.testing.assert_allclose(served["distance_km"], expected["distance_km"], rtol=1e-9)
    np.testing.assert_array_equal(served["weight_kg"], expected["weight_kg"])
    np.testing.assert_array_equal(served["promised_days"], expected["promised_days"])
