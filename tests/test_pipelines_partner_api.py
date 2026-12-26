"""Tests for the stand-in partner API of 'Get data from an API': orbit.pipelines.partner_api.

No network and no database: FastAPI's TestClient (a pretend client that sends requests to the
server inside the same Python program) talks to the app directly, and the orders are a few
made-up ones, or read from tiny CSV files written into pytest's tmp_path. A fake clock lets
the rate-limit tests move time forward without waiting.
"""

from datetime import date

import pytest
from fastapi.testclient import TestClient

from orbit.pipelines.partner_api import (
    PartnerSettings,
    create_app,
    decode_cursor,
    encode_cursor,
    load_orders,
)

DAY = "2018-08-02"
KEY = {"X-API-Key": "test-key"}


def made_up_orders(count: int) -> list[dict]:
    """`count` made-up orders of DAY, newest first, like load_orders() gives them."""
    orders = []
    for n in range(count):
        minute = f"{n // 60:02d}:{n % 60:02d}"
        orders.append(
            {
                "id": f"order{n:03d}",
                "status": "delivered",
                "purchased_at": f"{DAY}T10:{minute}-03:00",
                "customer": {"id": f"customer{n:03d}", "city": "sao paulo", "state": "SP"},
                "items": [{"line": 1, "product_id": "p1", "seller_id": "s1", "price": 10.5,
                           "freight": 2.25}],
            }
        )  # fmt: skip
    return sorted(orders, key=lambda o: (o["purchased_at"], o["id"]), reverse=True)


class FakeClock:
    """A clock the test moves by hand: clock() gives the time, clock.now += 1 moves it."""

    def __init__(self):
        self.now = 1000.0

    def __call__(self) -> float:
        return self.now


def client_for(count: int = 7, **settings) -> TestClient:
    """A TestClient for a partner with `count` made-up orders; no rate limit unless asked."""
    settings.setdefault("rate_limit", 0)
    clock = settings.pop("clock", None) or FakeClock()
    app = create_app(PartnerSettings(api_key="test-key", **settings), {DAY: made_up_orders(count)},
                     clock=clock)  # fmt: skip
    return TestClient(app)


def fetch_ids(client: TestClient, mode: str, limit: int = 3) -> list[str]:
    """Read every page the plain way (no retries) and return the ids in the order received."""
    ids, params = [], {"day": DAY, "limit": limit}
    if mode == "page":
        params["page"] = 1
    while True:
        body = client.get("/v1/orders", params=params, headers=KEY).json()
        ids += [order["id"] for order in body["data"]]
        if mode == "page":
            if not body["has_more"]:
                return ids
            params["page"] += 1
        else:
            if body["next_cursor"] is None:
                return ids
            params["cursor"] = body["next_cursor"]


def test_health_needs_no_key():
    assert client_for().get("/health").json() == {"status": "ok"}


@pytest.mark.parametrize("headers", [{}, {"X-API-Key": "wrong"}])
def test_missing_or_wrong_key_gives_401(headers):
    answer = client_for().get("/v1/orders", params={"day": DAY}, headers=headers)
    assert answer.status_code == 401
    assert "API key" in answer.json()["error"]["message"]


def test_cursor_pages_cover_every_order_once_and_the_last_page_has_no_cursor():
    client = client_for(7)
    ids = fetch_ids(client, "cursor", limit=3)  # pages of 3, 3 and 1
    assert ids == [order["id"] for order in made_up_orders(7)]
    first = client.get("/v1/orders", params={"day": DAY, "limit": 3}, headers=KEY).json()
    assert len(first["data"]) == 3 and first["next_cursor"]


def test_exactly_full_last_page_still_ends():
    # 6 orders in pages of 3: the second page is full AND the last one.
    assert len(fetch_ids(client_for(6), "cursor", limit=3)) == 6


def test_page_numbers_cover_every_order_when_nothing_moves():
    assert fetch_ids(client_for(7), "page", limit=3) == [o["id"] for o in made_up_orders(7)]


def test_page_numbers_repeat_orders_when_new_ones_arrive_but_cursors_do_not():
    # 3 newest orders held back; one "arrives" after each page served.
    by_page = fetch_ids(client_for(10, arrivals=3), "page", limit=3)
    assert len(by_page) > len(set(by_page))  # some orders came twice: the trap
    by_cursor = fetch_ids(client_for(10, arrivals=3), "cursor", limit=3)
    assert len(by_cursor) == len(set(by_cursor))  # no repeats
    assert set(by_cursor) == set(by_page)  # the same orders, the 7 visible at the start


def test_rate_limit_answers_429_with_retry_after_until_the_window_ends():
    clock = FakeClock()
    client = client_for(rate_limit=2, clock=clock)
    params = {"day": DAY, "limit": 3}
    assert [client.get("/v1/orders", params=params, headers=KEY).status_code
            for _ in range(2)] == [200, 200]  # fmt: skip
    clock.now += 0.25
    refused = client.get("/v1/orders", params=params, headers=KEY)
    assert refused.status_code == 429
    assert refused.headers["Retry-After"] == "1"  # 0.75 s left, rounded up to whole seconds
    clock.now += 0.75  # the window is over
    assert client.get("/v1/orders", params=params, headers=KEY).status_code == 200


def test_random_failures_are_repeatable_from_the_seed():
    def statuses(seed):
        client = client_for(fail_rate=0.5, seed=seed)
        return [client.get("/v1/orders", params={"day": DAY}, headers=KEY).status_code
                for _ in range(20)]  # fmt: skip

    first = statuses(82)
    assert first == statuses(82)  # same seed, same failures
    assert set(first) == {200, 503}


def test_bad_requests_give_400_or_422():
    client = client_for()
    both = client.get("/v1/orders", params={"day": DAY, "page": 1, "cursor": "x"}, headers=KEY)
    assert both.status_code == 400
    broken = client.get("/v1/orders", params={"day": DAY, "cursor": "not-a-cursor"}, headers=KEY)
    assert broken.status_code == 400
    too_big = client.get("/v1/orders", params={"day": DAY, "limit": 500}, headers=KEY)
    assert too_big.status_code == 422  # FastAPI's own check of limit <= 100


def test_cursor_round_trip():
    order = made_up_orders(1)[0]
    assert decode_cursor(encode_cursor(order)) == ("2018-08-02T13:00:00+00:00", "order000")
    with pytest.raises(ValueError):
        decode_cursor("bm90IGpzb24=")  # base64 of "not json"


def test_load_orders_nests_customer_and_items_from_csv_files(tmp_path):
    (tmp_path / "olist_orders_dataset.csv").write_text(
        "order_id,customer_id,order_status,order_purchase_timestamp\n"
        "o1,c1,delivered,2018-08-02 10:00:00\n"
        "o2,c2,canceled,2018-08-02 11:30:00\n"
        "o3,c3,delivered,2018-08-03 09:00:00\n"  # another day: left out
    )
    (tmp_path / "olist_customers_dataset.csv").write_text(
        "customer_id,customer_unique_id,customer_zip_code_prefix,customer_city,customer_state\n"
        "c1,u1,01000,sao paulo,SP\nc2,u2,20000,rio de janeiro,RJ\n"
    )
    (tmp_path / "olist_order_items_dataset.csv").write_text(
        "order_id,order_item_id,product_id,seller_id,shipping_limit_date,price,freight_value\n"
        "o1,2,p2,s1,2018-08-06 10:00:00,5.00,1.10\n"
        "o1,1,p1,s1,2018-08-06 10:00:00,58.90,13.29\n"
    )
    orders = load_orders(date(2018, 8, 2), tmp_path)
    assert [o["id"] for o in orders] == ["o2", "o1"]  # newest first
    o2, o1 = orders
    assert o2["items"] == []  # an order without items
    assert o1["purchased_at"] == "2018-08-02T10:00:00-03:00"
    assert o1["customer"] == {"id": "c1", "city": "sao paulo", "state": "SP"}
    assert [item["line"] for item in o1["items"]] == [1, 2]
    assert o1["items"][0]["price"] == 58.9 and o1["items"][0]["freight"] == 13.29
