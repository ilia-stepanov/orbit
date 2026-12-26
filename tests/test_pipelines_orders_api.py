"""Tests for the client of 'Get data from an API': orbit.pipelines.orders_api.

No network: httpx.MockTransport is a fake network, where a small function of the test plays
the partner's server and answers each request (429, 503, a timeout, a page). The waits are not
really slept: the client gets a `sleep` that only writes the wait down. The last test runs the
client against the real stand-in server through FastAPI's TestClient, and the drop it writes
through the pipeline of 'A small pipeline: read, check, write'. Files go into pytest's tmp_path.
"""

import csv
import json
import random
from datetime import date
from decimal import Decimal

import httpx
import pytest
from fastapi.testclient import TestClient

from orbit.llm.client import RetryPolicy
from orbit.pipelines import orders_pipeline
from orbit.pipelines.orders_api import (
    ApiError,
    ApiRefused,
    ApiUnavailable,
    OrdersApiClient,
    api_key_from_env,
    fetch,
    flatten,
    main,
)
from orbit.pipelines.partner_api import PartnerSettings, create_app

DAY = date(2018, 8, 2)
ORDER = {
    "id": "o1",
    "status": "delivered",
    "purchased_at": "2018-08-02T10:00:00-03:00",
    "customer": {"id": "c1", "city": "sao paulo", "state": "SP"},
    "items": [
        {"line": 1, "product_id": "p1", "seller_id": "s1", "price": Decimal("58.90"),
         "freight": Decimal("13.29")},
        {"line": 2, "product_id": "p2", "seller_id": "s1", "price": Decimal(5),
         "freight": Decimal("1.1")},
    ],
}  # fmt: skip


def page(orders: list[dict], cursor: str | None = None) -> httpx.Response:
    """A 200 answer with one page, the way the partner writes it."""
    return httpx.Response(200, text=json.dumps({"data": orders, "next_cursor": cursor},
                                                default=float))  # fmt: skip


def error(status: int, retry_after: str | None = None) -> httpx.Response:
    headers = {"Retry-After": retry_after} if retry_after else {}
    return httpx.Response(status, json={"error": {"message": "nope"}}, headers=headers)


def make_client(answers: list, waits: list, attempts: int = 4) -> tuple[OrdersApiClient, list]:
    """A client whose fake network gives the answers in order; `waits` collects the sleeps.

    An answer may be an httpx.Response or an exception class to raise (a timeout, say).
    Returns the client and the list of requests it sent.
    """
    sent = []

    def partner(request: httpx.Request) -> httpx.Response:
        sent.append(request)
        answer = answers.pop(0)
        if isinstance(answer, type) and issubclass(answer, Exception):
            raise answer("made-up network trouble", request=request)
        return answer

    client = OrdersApiClient(
        api_key="test-key",
        base_url="http://partner",
        retry=RetryPolicy(max_attempts=attempts, base_delay=0.5, max_delay=8.0, deadline=60.0),
        transport=httpx.MockTransport(partner),
        sleep=waits.append,  # write the wait down instead of waiting
        rng=random.Random(0),
    )
    return client, sent


def test_429_then_success_waits_at_least_retry_after():
    waits = []
    client, sent = make_client([error(429, "2"), page([ORDER])], waits)
    orders, stats = client.fetch_day(DAY)
    assert [o["id"] for o in orders] == ["o1"]
    assert len(waits) == 1 and waits[0] >= 2.0  # never sooner than the server asked
    assert stats.requests == 2 and stats.retries == 1 and stats.pages == 1
    assert stats.statuses == {429: 1, 200: 1}
    assert sent[0].headers["X-API-Key"] == "test-key"  # the key travels in the header
    assert "test-key" not in str(sent[0].url)  # and never in the address


def test_5xx_streak_gives_up_after_the_last_attempt():
    waits = []
    client, sent = make_client([error(503), error(500), error(502), error(503)], waits)
    with pytest.raises(ApiUnavailable) as caught:
        client.fetch_day(DAY)
    assert caught.value.attempts == 4 and len(sent) == 4
    assert len(waits) == 3  # a wait between attempts, none after the last
    assert "503" in str(caught.value)


def test_backoff_grows_within_its_limits():
    waits = []
    client, _ = make_client([error(503)] * 4, waits)
    with pytest.raises(ApiUnavailable):
        client.fetch_day(DAY)
    for retry, wait in enumerate(waits, start=1):
        assert 0 <= wait <= min(8.0, 0.5 * 2 ** (retry - 1))  # full jitter below the limit


def test_timeouts_and_broken_connections_are_retried():
    waits = []
    client, _ = make_client([httpx.ReadTimeout, httpx.ConnectError, page([ORDER])], waits)
    orders, stats = client.fetch_day(DAY)
    assert len(orders) == 1 and stats.retries == 2
    assert stats.statuses == {"ReadTimeout": 1, "ConnectError": 1, 200: 1}


@pytest.mark.parametrize("status", [400, 401, 404])
def test_a_refusal_is_not_retried(status):
    waits = []
    client, sent = make_client([error(status)], waits)
    with pytest.raises(ApiRefused) as caught:
        client.fetch_day(DAY)
    assert caught.value.status == status and len(sent) == 1 and waits == []


def test_follows_cursors_to_the_last_page_and_drops_repeats():
    second = dict(ORDER, id="o2")
    client, sent = make_client([page([ORDER], "c1"), page([second, ORDER], "c2"), page([])], [])
    orders, stats = client.fetch_day(DAY, page_size=2)
    assert [o["id"] for o in orders] == ["o1", "o2"]
    assert stats.pages == 3 and stats.repeats == 1
    assert "cursor" not in sent[0].url.params  # the first page has no cursor
    assert sent[1].url.params["cursor"] == "c1" and sent[2].url.params["cursor"] == "c2"


def test_page_mode_stops_when_has_more_is_false():
    answers = [
        httpx.Response(200, json={"data": [{"id": "a"}], "page": 1, "has_more": True}),
        httpx.Response(200, json={"data": [{"id": "b"}], "page": 2, "has_more": False}),
    ]
    client, sent = make_client(answers, [])  # fmt: skip
    orders, _ = client.fetch_day(DAY, mode="page")
    assert [o["id"] for o in orders] == ["a", "b"]
    assert [r.url.params["page"] for r in sent] == ["1", "2"]


def test_a_cursor_that_does_not_move_stops_the_fetch():
    client, _ = make_client([page([ORDER], "same"), page([ORDER], "same")], [])
    with pytest.raises(ApiError, match="same cursor"):
        client.fetch_day(DAY)


def test_prices_are_read_as_decimal():
    client, _ = make_client([httpx.Response(200, text='{"data": [{"id": "o1", "items": '
                                                      '[{"price": 0.1}]}], "next_cursor": null}')],
                            [])  # fmt: skip
    orders, _ = client.fetch_day(DAY)
    assert orders[0]["items"][0]["price"] == Decimal("0.1")


def test_flatten_gives_one_row_per_item_with_the_pipeline_columns():
    rows = flatten(ORDER)
    assert len(rows) == 2
    assert all(tuple(row) == orders_pipeline.COLUMNS for row in rows)
    assert rows[0] == {
        "order_id": "o1", "order_item_id": "1", "customer_id": "c1",
        "order_status": "delivered", "order_purchase_timestamp": "2018-08-02 10:00:00",
        "product_id": "p1", "seller_id": "s1", "price": "58.90", "freight_value": "13.29",
    }  # fmt: skip
    assert rows[1]["order_purchase_timestamp"] == "2018-08-02 10:00:00"  # repeated per item
    assert flatten(dict(ORDER, items=[])) == []  # an order without items gives no rows


def test_flatten_converts_another_offset_to_the_shop_clock():
    rows = flatten(dict(ORDER, purchased_at="2018-08-02T13:00:00Z"))  # Z means UTC
    assert rows[0]["order_purchase_timestamp"] == "2018-08-02 10:00:00"


def test_flatten_leaves_judging_to_the_pipeline_rules():
    broken = {"id": "o9", "status": "delivered", "purchased_at": "yesterday",
              "items": [{"line": 1, "product_id": "p1", "price": Decimal(-3)}]}  # fmt: skip
    (row,) = flatten(broken)
    reasons = orders_pipeline.validate_row(row, DAY)
    assert set(reasons) == {"missing:customer_id", "missing:seller_id",
                            "missing:freight_value", "negative:price", "bad_timestamp"}  # fmt: skip


def test_the_key_comes_from_the_environment_or_the_env_file(tmp_path):
    missing = tmp_path / "no.env"
    assert api_key_from_env({"PARTNER_API_KEY": " k-123 "}, missing) == "k-123"
    env_file = tmp_path / ".env"
    env_file.write_text("# secrets\nPARTNER_API_KEY='from-file'\n")
    assert api_key_from_env({}, env_file) == "from-file"
    assert api_key_from_env({"PARTNER_API_KEY": "shell"}, env_file) == "shell"  # shell wins
    with pytest.raises(ApiError) as caught:
        api_key_from_env({}, missing)
    assert "PARTNER_API_KEY" in str(caught.value)


def test_main_without_a_key_fails_with_exit_code_1(tmp_path, monkeypatch):
    monkeypatch.delenv("PARTNER_API_KEY", raising=False)
    argv = ["--log-file", str(tmp_path / "log"), "--env-file", str(tmp_path / "no.env"),
            "fetch", "2018-08-02", "--drops", str(tmp_path / "drops")]  # fmt: skip
    assert main(argv) == 1
    assert "PARTNER_API_KEY" in (tmp_path / "log").read_text()
    assert not (tmp_path / "drops").exists()


def test_a_failed_fetch_writes_nothing(tmp_path):
    client, _ = make_client([page([ORDER], "c1"), error(503), error(503)], [], attempts=2)
    with pytest.raises(ApiUnavailable):
        fetch(DAY, client, tmp_path)
    assert list(tmp_path.iterdir()) == []


def test_no_orders_at_all_is_an_error(tmp_path):
    client, _ = make_client([page([])], [])
    with pytest.raises(ApiError, match="no orders"):
        fetch(DAY, client, tmp_path)


def test_end_to_end_through_the_stand_in_server_and_the_pipeline(tmp_path):
    orders = [dict(ORDER, id=f"o{n}", purchased_at=f"2018-08-02T1{n}:00:00-03:00")
              for n in range(5)] + [dict(ORDER, id="empty", items=[])]  # fmt: skip
    orders = json.loads(json.dumps(orders, default=float))  # as the server holds them
    app = create_app(PartnerSettings(api_key="test-key", rate_limit=0, fail_rate=0.3, seed=1),
                     {DAY.isoformat(): orders})  # fmt: skip
    client = OrdersApiClient(api_key="test-key", base_url="http://testserver",
                             sleep=lambda seconds: None, rng=random.Random(0))  # fmt: skip
    with TestClient(app) as http:
        result = fetch(DAY, client, tmp_path / "drops", page_size=2, http=http)
    assert result.stats.orders == 6 and result.rows == 10 and result.without_items == 1
    assert result.stats.statuses[503] >= 1  # the seeded failures happened, and were survived
    assert result.drop_path.name == "orders_2018-08-02.csv"
    with result.raw_path.open() as file:
        assert len(file.readlines()) == 6  # every order as it came, the empty one included
    with result.drop_path.open(newline="") as file:
        assert tuple(csv.DictReader(file).fieldnames) == orders_pipeline.COLUMNS

    loaded = orders_pipeline.run(result.drop_path, lake=tmp_path / "lake")
    assert (loaded.rows_in, loaded.rows_good, loaded.rows_rejected) == (10, 10, 0)
