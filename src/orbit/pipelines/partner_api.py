"""A stand-in for a partner company's API: it hands out one day of orders, page by page.

Iteration 'Get data from an API' builds this module. In real life the orders would come from
another company's service on the internet. Here a small server on our own computer plays that
part, built from the shop's real data in data/raw/olist/ (no database needed). It behaves the
way real services do, on purpose:
    - it wants a password (an API key) in a header of every request, or it answers 401;
    - it gives the orders in pages of at most 100, and a link to the next page (a cursor);
    - it answers 429 "too many requests" when a client asks too often, with a Retry-After
      header that says how many seconds to wait;
    - when asked to, it fails at random with 503 "service unavailable", from a seeded random
      generator, so that the same run fails at the same requests every time;
    - when asked to, new orders "arrive" while a client is reading the pages, to show why page
      numbers break and cursors do not.

How to run it, from the project folder (~/orbit). The key is passed in the command line here
because it is a made-up key for a made-up partner; a real key lives in the git-ignored .env:

    PARTNER_API_KEY=demo-key-082 uv run uvicorn orbit.pipelines.partner_api:app_from_env \
        --factory --port 8000

Settings, all read from environment variables when the server starts (app_from_env below):
    PARTNER_API_KEY     the key a client must send (required: the server refuses to start
                        without one)
    PARTNER_RATE_LIMIT  requests allowed per key per second; 0 turns the limit off (default 3)
    PARTNER_FAIL_RATE   share of requests that fail with 503, such as 0.1 (default 0)
    PARTNER_SEED        the seed of the random failures (default 82)
    PARTNER_ARRIVALS    how many of the day's newest orders are held back at the start and
                        "arrive" one by one, one after each page served (default 0)

The answer of GET /v1/orders?day=2018-08-02&limit=50 looks like this (shortened):

    {"data": [{"id": "826781a8...", "status": "delivered",
               "purchased_at": "2018-08-02T23:15:49-03:00",
               "customer": {"id": "8d8e4f79...", "city": "itaquaquecetuba", "state": "SP"},
               "items": [{"line": 1, "product_id": "cd46fbff...", "seller_id": "d9bd9481...",
                          "price": 151.56, "freight": 8.32}]},
              ...],
     "next_cursor": "WyIyMDE4LTA4LTAz..."}

What this file does:
    1. load_orders() reads the orders of one day, their customers and their items from the
       Olist CSV files, and nests them: one JSON object per order, with the customer inside
       it and the list of items inside it. The newest order comes first.
    2. create_app() builds the FastAPI server: the endpoint /v1/orders with its checks (key,
       rate limit, random failures) and its two ways of paging (cursor and page number), and
       /health, which needs no key.
    3. app_from_env() reads the settings above and calls create_app(); uvicorn calls it.

Words used below:
    API            application programming interface: the requests a program may send to
                   another program, and the answers it gets back
    endpoint       one address of an API, such as /v1/orders
    API key        a long secret text that a client sends with every request to prove who it is
    header         a short note sent with a request or an answer, such as "X-API-Key: ..."
    pagination     handing out a long list in pages, one page per request
    cursor         a bookmark the server gives with each page: "send this back to get the next
                   page". It names the last row sent, so new rows cannot shift the pages
    rate limit     the most requests a client may send in a given time
    nested JSON    JSON with objects and lists inside objects: an order with its customer and
                   its list of items inside it
"""

import base64
import csv
import json
import math
import os
import random
import secrets
import threading
import time
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, date, datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from fastapi import FastAPI, Header, Query
from fastapi.responses import JSONResponse

# Reused from 'A small pipeline: read, check, write': where the shop's CSV files are, and how
# a time is written in them.
from orbit.pipelines.orders_pipeline import RAW, TIMESTAMP_FORMAT

# The Olist times are clock times of Sao Paulo. The partner writes them the way most APIs do,
# in ISO 8601 with the distance from UTC at the end, such as 2018-08-02T10:00:00-03:00
# ('Time, dates and missing days' explains time zones and offsets).
ZONE = ZoneInfo("America/Sao_Paulo")
MAX_PAGE_SIZE = 100  # the largest page the partner hands out


def _error(status: int, message: str, headers: dict | None = None) -> JSONResponse:
    """An error answer in the shape {"error": {"message": ...}}, with the given status code.

    It is the same shape as OpenAI's errors, so orbit.llm.client.error_message() reads it.
    """
    return JSONResponse(status_code=status, content={"error": {"message": message}},
                        headers=headers)  # fmt: skip


# ---------------------------------------------------------------------------------------------
# 1. The data: one day of orders, nested.
# ---------------------------------------------------------------------------------------------


def _iso(stamp: str) -> str:
    """'2018-08-02 10:00:00' (Sao Paulo clock) -> '2018-08-02T10:00:00-03:00'."""
    return datetime.strptime(stamp, TIMESTAMP_FORMAT).replace(tzinfo=ZONE).isoformat()


def load_orders(day: date, raw: Path = RAW) -> list[dict]:
    """Read the orders placed on one day and nest each with its customer and its items.

    In:  the day, and the folder of the Olist CSV files.
    Out: a list of orders, newest first (by purchase time, then by id), each a dictionary
         like the example at the top of this file. An order without items has "items": [].
    Prices and freights are numbers (float), as JSON sends them.
    """
    wanted = day.isoformat()  # "2018-08-02"
    orders = {}
    with (raw / "olist_orders_dataset.csv").open(newline="", encoding="utf-8") as file:
        for row in csv.DictReader(file):
            if row["order_purchase_timestamp"][:10] == wanted:
                orders[row["order_id"]] = row

    # The customers of those orders: the partner sends who bought, inside each order.
    wanted_customers = {row["customer_id"] for row in orders.values()}
    customers = {}
    with (raw / "olist_customers_dataset.csv").open(newline="", encoding="utf-8") as file:
        for row in csv.DictReader(file):
            if row["customer_id"] in wanted_customers:
                customers[row["customer_id"]] = row

    # The items of those orders, grouped by order.
    items: dict[str, list[dict]] = {order_id: [] for order_id in orders}
    with (raw / "olist_order_items_dataset.csv").open(newline="", encoding="utf-8") as file:
        for row in csv.DictReader(file):
            if row["order_id"] in items:
                items[row["order_id"]].append(
                    {
                        "line": int(row["order_item_id"]),  # the partner's name for the item no.
                        "product_id": row["product_id"],
                        "seller_id": row["seller_id"],
                        "price": float(row["price"]),
                        "freight": float(row["freight_value"]),
                    }
                )

    nested = []
    for order_id, row in orders.items():
        customer = customers.get(row["customer_id"], {})
        nested.append(
            {
                "id": order_id,
                "status": row["order_status"],
                "purchased_at": _iso(row["order_purchase_timestamp"]),
                "customer": {
                    "id": row["customer_id"],
                    "city": customer.get("customer_city"),
                    "state": customer.get("customer_state"),
                },
                "items": sorted(items[order_id], key=lambda item: item["line"]),
            }
        )
    # Newest first: the usual order of an API that hands out "the newest orders".
    nested.sort(key=sort_key, reverse=True)
    return nested


def sort_key(order: dict) -> tuple[str, str]:
    """The order in which the partner lists orders: purchase time, then id (a tie-breaker, so
    that two orders bought in the same second always come in the same order).

    The time is turned into UTC first, so that two times with different offsets (summer time
    changes the offset of Sao Paulo) still sort by the real moment: ('2018-08-03T02:15:49+00:00',
    '826781a8...').
    """
    moment = datetime.fromisoformat(order["purchased_at"]).astimezone(UTC)
    return (moment.isoformat(), order["id"])


# ---------------------------------------------------------------------------------------------
# 2. Cursors: a bookmark that names the last order of a page.
# ---------------------------------------------------------------------------------------------


def encode_cursor(order: dict) -> str:
    """The cursor that points right after this order: its sort key, packed as base64 text.

    Base64 turns any bytes into letters, digits, - and _, safe inside an address. The client
    must treat the cursor as an opaque text (a text whose inside it does not read): only the
    server knows what it means, and may change it.
    """
    packed = json.dumps(list(sort_key(order))).encode()
    return base64.urlsafe_b64encode(packed).decode()


def decode_cursor(cursor: str) -> tuple[str, str]:
    """The sort key inside a cursor. Raises ValueError for a text that is not one of ours."""
    try:
        stamp, order_id = json.loads(base64.urlsafe_b64decode(cursor.encode()))
    # binascii.Error (broken base64) and json's error are kinds of ValueError; unpacking
    # something that is not two values raises ValueError or TypeError.
    except (ValueError, TypeError) as error:
        raise ValueError(f"not a valid cursor: {cursor[:40]}") from error
    return (str(stamp), str(order_id))


# ---------------------------------------------------------------------------------------------
# 3. The server.
# ---------------------------------------------------------------------------------------------


@dataclass
class PartnerSettings:
    """How the stand-in partner behaves. Each setting is explained at the top of the file."""

    api_key: str
    rate_limit: int = 3  # requests per key per window; 0 = no limit
    window: float = 1.0  # the length of a rate-limit window, in seconds
    fail_rate: float = 0.0  # share of requests that fail with 503
    seed: int = 82  # seed of the random failures
    arrivals: int = 0  # newest orders held back at the start, one revealed per page served


def create_app(
    settings: PartnerSettings,
    orders: dict[str, list[dict]] | None = None,
    raw: Path = RAW,
    clock: Callable[[], float] = time.monotonic,
) -> FastAPI:
    """Build the stand-in partner's server.

    In:  the settings; the orders per day as load_orders() gives them (the tests pass a few
         made-up ones; None = read each day from the Olist files the first time it is asked
         for); the folder of those files; the clock that measures the rate-limit windows
         (the tests pass a fake clock, so they need not wait).
    Out: a FastAPI app, ready for uvicorn or for FastAPI's TestClient.
    """
    app = FastAPI(title="Stand-in partner API: orders")
    # The orders of each day asked for so far, newest first (sorted here too, in case the
    # caller's list is not).
    days = {day: sorted(day_orders, key=sort_key, reverse=True)
            for day, day_orders in (orders or {}).items()}  # fmt: skip
    rng = random.Random(settings.seed)  # the random failures, repeatable from the seed
    windows: dict[str, tuple[float, int]] = {}  # per key: (when its window began, requests)
    revealed = {"count": 0}  # how many held-back orders have "arrived" so far
    lock = threading.Lock()  # FastAPI may run two requests at once in two threads

    def visible(day: str) -> list[dict]:
        """The orders of the day that exist "now": all but the newest still held back."""
        if day not in days:
            days[day] = load_orders(date.fromisoformat(day), raw)
        hidden = max(0, settings.arrivals - revealed["count"])
        return days[day][hidden:]  # newest first, so the held-back ones are at the front

    def over_limit(key: str) -> float | None:
        """Count this request; return the seconds to wait if the key is over its limit.

        A fixed window: each key may send rate_limit requests per window. The first request
        opens a window; when it is full, the answer is 429 until the window ends.
        """
        if settings.rate_limit <= 0:
            return None
        now = clock()
        started, count = windows.get(key, (now, 0))
        if now - started >= settings.window:  # the old window is over: open a new one
            started, count = now, 0
        if count >= settings.rate_limit:
            return started + settings.window - now  # seconds until this window ends
        windows[key] = (started, count + 1)
        return None

    @app.get("/health")
    def health() -> dict:
        """Is the server up? Needs no key, so a monitor can ask it."""
        return {"status": "ok"}

    @app.get("/v1/orders")
    def list_orders(
        day: date,
        limit: int = Query(50, ge=1, le=MAX_PAGE_SIZE),  # Query: checked by FastAPI, else 422
        cursor: str | None = None,
        page: int | None = Query(None, ge=1),
        x_api_key: str | None = Header(None),  # the header X-API-Key (FastAPI maps the name)
    ):
        """One page of the orders of one day, newest first.

        Two ways of paging, so that both can be tried:
            cursor: leave it out for the first page; then send the next_cursor of each answer
                    to get the next page. next_cursor is null on the last page.
            page:   page=1, page=2, ...: the page number. has_more is false on the last page.
        """
        # (1) Who is asking? compare_digest compares in a time that does not depend on how
        # many first letters match, so that a stranger cannot guess the key letter by letter.
        if x_api_key is None or not secrets.compare_digest(x_api_key, settings.api_key):
            return _error(401, "missing or wrong API key (send it in the X-API-Key header)")
        with lock:
            # (2) Too many requests from this key?
            wait = over_limit(x_api_key)
            if wait is not None:
                # Retry-After holds whole seconds, so round up: never ask for less than needed.
                seconds = max(1, math.ceil(wait))
                return _error(429, f"rate limit: at most {settings.rate_limit} requests per "
                              f"{settings.window:g} s", {"Retry-After": str(seconds)})  # fmt: skip
            # (3) A random failure, as real services have now and then.
            if settings.fail_rate > 0 and rng.random() < settings.fail_rate:
                return _error(503, "temporarily unavailable, try again")
            if cursor is not None and page is not None:
                return _error(400, "send cursor or page, not both")
            # (4) The page itself.
            orders = visible(day.isoformat())
            if page is not None:
                start = (page - 1) * limit  # the offset: how many orders to skip
                body = {"data": orders[start : start + limit], "page": page,
                        "has_more": start + limit < len(orders)}  # fmt: skip
            else:
                if cursor is not None:
                    try:
                        after = decode_cursor(cursor)
                    except ValueError as error:
                        return _error(400, str(error))
                    # Newest first, so "after the bookmark" means "older than it".
                    orders = [order for order in orders if sort_key(order) < after]
                data = orders[:limit]
                more = len(orders) > limit
                body = {"data": data, "next_cursor": encode_cursor(data[-1]) if more else None}
            # (5) One more held-back order "arrives" after each page served.
            if revealed["count"] < settings.arrivals:
                revealed["count"] += 1
        return body

    return app


def app_from_env() -> FastAPI:
    """Build the app from the environment variables listed at the top. uvicorn calls this
    when started with --factory. Raises RuntimeError when PARTNER_API_KEY is not set."""
    key = os.environ.get("PARTNER_API_KEY")
    if not key:
        raise RuntimeError("set PARTNER_API_KEY: the key clients must send")
    settings = PartnerSettings(
        api_key=key,
        rate_limit=int(os.environ.get("PARTNER_RATE_LIMIT", "3")),
        fail_rate=float(os.environ.get("PARTNER_FAIL_RATE", "0")),
        seed=int(os.environ.get("PARTNER_SEED", "82")),
        arrivals=int(os.environ.get("PARTNER_ARRIVALS", "0")),
    )
    return create_app(settings)
