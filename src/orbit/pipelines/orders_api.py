"""Fetch one day of orders from the partner's API, page by page, and turn them into a drop file.

Iteration 'Get data from an API' builds this module. The partner (played by
src/orbit/pipelines/partner_api.py) hands out orders as nested JSON, in pages, and sometimes
answers 429 "too many requests" or 503 "unavailable". This client fetches every page, waits
and tries again when that may help, gives up with a clear error when it does not, keeps the
API key out of the code, and flattens the answer into the table that 'A small pipeline: read,
check, write' already knows how to check and store.

How to run it, from the project folder (~/orbit), with the partner's server running on port
8000 (see partner_api.py). The key comes from the environment variable PARTNER_API_KEY, or
from a line PARTNER_API_KEY=... in the git-ignored file .env. Here it is given on the command
line because it is a made-up demo key; a real key belongs in .env, never in the code:

    PARTNER_API_KEY=demo-key-082 uv run python -m orbit.pipelines.orders_api fetch 2018-08-02

    # the same, and then load the drop with the pipeline of 'A small pipeline'
    PARTNER_API_KEY=demo-key-082 uv run python -m orbit.pipelines.orders_api fetch 2018-08-02 --load

Other code of Orbit uses it like this:

    from orbit.pipelines import orders_api
    result = orders_api.fetch(date(2018, 8, 2))   # reads PARTNER_API_KEY (shell or .env)
    print(result.stats.pages, result.rows, result.drop_path)

What a fetch does (the function fetch() below):
    1. Read the API key from the environment variable PARTNER_API_KEY, or from the same line
       in the git-ignored file .env. No key: stop at once.
    2. Ask for the first page; then, as long as the answer carries a next_cursor, ask for the
       next page with it (or, in page-number mode, page=2, 3, ... while has_more is true).
    3. Every request has timeouts. A request that fails in a way that may pass (429, 5xx, a
       timeout, a broken connection) is sent again after a wait that grows with every try
       (exponential backoff with jitter), and never sooner than the server's Retry-After.
       After a fixed number of tries the fetch stops with ApiUnavailable. A request that fails
       in a way that will not pass (401 wrong key, 400 bad request) stops it at once.
    4. Drop an order that came twice (it can happen with page numbers, see the theory).
    5. Flatten: one row per item of each order, with the columns of the drop file of
       'A small pipeline' (orders_pipeline.COLUMNS).
    6. Only when every page has arrived, write two files:
           data/drops/orders_api/orders_YYYY-MM-DD.csv    the flat table: the drop file that
                                                          orders_pipeline.run() takes
           data/drops/orders_api/orders_YYYY-MM-DD.jsonl  the answer as it came, one order
                                                          per line, so it can be flattened
                                                          again without asking the partner
    7. With --load: run the pipeline of 'A small pipeline' on the drop, which checks the rows
       and stores the good ones in the lake: data/lake/orders/day=YYYY-MM-DD/orders.csv.

Words used below:
    API / endpoint   the requests a program may send to another program / one address of it
    pagination       handing out a long list in pages; a cursor is a bookmark for the next page
    rate limit       the most requests a client may send in a given time; over it: 429
    retry / attempt  sending a failed request again / one send of it, the first one included
    backoff, jitter  waiting longer before each retry / a random part of each wait
                     (both taught in 'A client that survives errors')
    timeout          the longest time to wait for something before giving up on it
    secret           a value that gives access, such as an API key: never in the code, the
                     log or git
    environment variable   a named value that a program gets from the shell that starts it
    flatten          turn nested JSON (lists inside objects) into a flat table of rows
"""

import argparse
import csv
import json
import logging
import os
import random
import sys
import time
from collections import Counter
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path
from zoneinfo import ZoneInfo

import httpx

# Reused from 'Meet the data: load the shop into Postgres': where .env is, and how to read it.
from orbit.data.shop_db import ENV_FILE, read_env_file

# Reused from 'A client that survives errors': which failures are worth a retry, the backoff
# with full jitter (RetryPolicy.backoff), reading Retry-After, and reading an error message.
from orbit.llm.client import (
    RETRY_ERRORS,
    RETRY_STATUS,
    RetryPolicy,
    describe,
    error_message,
    retry_after,
)

# Reused from 'A small pipeline: read, check, write': the columns of a drop file, how a time
# is written in it, the folders, and the logging set-up.
from orbit.pipelines import orders_pipeline
from orbit.pipelines.orders_pipeline import COLUMNS, LOGS, PROJECT, TIMESTAMP_FORMAT

KEY_VARIABLE = "PARTNER_API_KEY"  # the environment variable that holds the API key
BASE_URL = "http://127.0.0.1:8000"  # where the partner's server listens
DROPS = PROJECT / "data" / "drops" / "orders_api"  # one folder per source of drops
PAGE_SIZE = 50  # orders per page; the partner allows at most 100
ZONE = ZoneInfo("America/Sao_Paulo")  # the shop's clock, in which the drop files write times

# The timeouts of one request, in seconds (httpx's four, as in 'A client that survives
# errors'): connect = making the connection, read = the longest silence while the answer
# arrives, write = sending the request, pool = waiting for a free connection. A page of 50
# orders comes back in a few milliseconds, so 10 s of silence means something is wrong.
TIMEOUT = httpx.Timeout(connect=3.0, read=10.0, write=5.0, pool=5.0)
# At most 5 attempts per page; waits drawn below 0.5, 1, 2, 4 s (doubling, at most 8 s); the
# whole fetch of one page may take at most 60 s.
RETRY = RetryPolicy(max_attempts=5, base_delay=0.5, max_delay=8.0, deadline=60.0)
MAX_PAGES = 10_000  # a guard: a server that never says "last page" cannot keep us forever

# The logger of this module, in the family "orbit.pipelines" that setup_logging() connects to
# a file and the terminal (the name is written out for the reason given in orders_pipeline).
log = logging.getLogger("orbit.pipelines.orders_api")


class ApiError(Exception):
    """The fetch must stop. The message says why; it never contains the API key."""


class ApiRefused(ApiError):
    """The partner said no, and asking again will not help: 401 (wrong key), 400, 404, 422."""

    def __init__(self, status: int, message: str):
        super().__init__(f"the partner refused the request: {status} {message}")
        self.status = status


class ApiUnavailable(ApiError):
    """Every attempt at one page failed, or its deadline passed."""

    def __init__(self, attempts: int, last_error: str):
        super().__init__(f"gave up after {attempts} attempt(s); last error: {last_error}")
        self.attempts = attempts
        self.last_error = last_error


@dataclass
class FetchStats:
    """What one fetch met on the way. fetch_day() fills it in; the page prints it."""

    pages: int = 0  # pages received
    orders: int = 0  # orders kept (after dropping repeats)
    requests: int = 0  # requests sent, retries included
    retries: int = 0  # requests that were a second (third, ...) try
    statuses: Counter = field(default_factory=Counter)  # answers by status code or error name
    waited: float = 0.0  # seconds spent waiting before retries
    repeats: int = 0  # orders that came twice and were dropped
    seconds: float = 0.0  # how long the whole fetch took


def api_key_from_env(environ: Mapping[str, str] | None = None, env_file: Path = ENV_FILE) -> str:
    """The API key: the environment variable PARTNER_API_KEY, or the same line in .env.

    In:  the environment (None = os.environ, the variables the program was started with; the
         tests pass a small dictionary), and the file of settings (.env in the project
         folder). As in orbit.data.shop_db.connect(), a variable set in the shell wins over
         the file.
    Out: the key. Raises ApiError when it is in neither; the message names the variable,
         never a value.
    """
    settings = {**read_env_file(env_file), **(os.environ if environ is None else environ)}
    key = settings.get(KEY_VARIABLE, "").strip()
    if not key:
        raise ApiError(f"set {KEY_VARIABLE} (in the shell or in .env) to the partner's API key")
    return key


@dataclass
class OrdersApiClient:
    """Fetches pages of orders, with timeouts and polite retries.

    Settings (all but the key can be left out):
        api_key    the key, sent in the header X-API-Key of every request
        base_url   where the partner's server is
        timeout    the timeouts of ONE request
        retry      the RetryPolicy of 'A client that survives errors': attempts and waits
        transport  for the tests: a fake network (httpx.MockTransport); None = the real one
        sleep      for the tests: the function that waits (time.sleep in real use)
        rng        the random number generator of the jitter (a fixed seed in tests)
    """

    api_key: str
    base_url: str = BASE_URL
    timeout: httpx.Timeout | float = field(default_factory=lambda: TIMEOUT)
    retry: RetryPolicy = field(default_factory=lambda: RETRY)
    transport: httpx.BaseTransport | None = None
    sleep: Callable[[float], None] = time.sleep
    rng: random.Random = field(default_factory=random.Random)

    def get_page(self, http: httpx.Client, params: dict, stats: FetchStats) -> dict:
        """Ask for one page; retry what may pass; return the page's JSON.

        In:  an open httpx.Client, the query parameters (day, limit, cursor or page), and the
             stats to count into.
        Out: the answer as a dictionary. Numbers with a decimal point are read as Decimal, not
             float, so that 58.90 stays exactly 58.90.
        Raises ApiRefused (no retry) or ApiUnavailable (after the last attempt).
        The loop is the one of ModelClient.post() in src/orbit/llm/client.py, for GET.
        """
        headers = {"X-API-Key": self.api_key}  # the key travels in a header, never in the URL
        started = time.monotonic()
        last_error = "none"
        for attempt in range(1, self.retry.max_attempts + 1):
            stats.requests += 1
            try:
                response = http.get(f"{self.base_url}/v1/orders", params=params, headers=headers)
            except RETRY_ERRORS as error:
                # No answer at all: a timeout or a broken connection. Worth a retry.
                last_error, asked = describe(error), None
                stats.statuses[last_error] += 1
            else:
                stats.statuses[response.status_code] += 1
                if response.status_code < 400:
                    return response.json(parse_float=Decimal)  # success
                if response.status_code not in RETRY_STATUS:
                    # 401, 400, 404, 422: the same request will get the same "no".
                    raise ApiRefused(response.status_code, error_message(response))
                last_error = f"{response.status_code} {error_message(response)}"
                asked = retry_after(response)  # the server's "come back in N seconds", or None
            delay = self.next_delay(attempt, asked, started)
            if delay is None:
                break  # no attempts or no time left
            stats.retries += 1
            stats.waited += delay
            log.info("attempt %d failed (%s); retrying in %.2f s", attempt, last_error, delay)
            self.sleep(delay)
        raise ApiUnavailable(attempt, last_error)

    def next_delay(self, attempt: int, asked: float | None, started: float) -> float | None:
        """How long to wait before the next attempt, or None when there is none.

        The same rule as ModelClient.next_delay(): the backoff (a random wait below
        min(max_delay, base_delay × 2^(attempt-1)), "full jitter"), or the server's
        Retry-After if that is longer; None when the attempts are used up or the wait would
        end after the deadline.
        """
        if attempt >= self.retry.max_attempts:
            return None
        delay = self.retry.backoff(attempt, self.rng)
        if asked is not None:
            delay = max(delay, asked)  # never come back sooner than the server asked
        if time.monotonic() - started + delay > self.retry.deadline:
            return None
        return delay

    def fetch_day(
        self,
        day: date,
        page_size: int = PAGE_SIZE,
        mode: str = "cursor",
        http: httpx.Client | None = None,
    ) -> tuple[list[dict], FetchStats]:
        """Fetch every page of the orders of one day.

        In:  the day; orders per page; "cursor" (follow next_cursor) or "page" (page=1, 2, ...);
             an open httpx.Client to use (the tests pass FastAPI's TestClient, which is one),
             or None to open one here.
        Out: the orders (nested dictionaries, as the partner sent them, without repeats) and
             the stats of the fetch.
        """
        if http is None:
            # "with" closes the connection at the end, even when something goes wrong.
            with httpx.Client(timeout=self.timeout, transport=self.transport) as own:
                return self.fetch_day(day, page_size, mode, own)
        if mode not in ("cursor", "page"):
            raise ValueError(f"mode must be 'cursor' or 'page', not {mode!r}")
        started = time.perf_counter()
        stats = FetchStats()
        orders, seen = [], set()
        params: dict = {"day": day.isoformat(), "limit": page_size}
        if mode == "page":
            params["page"] = 1
        while True:
            body = self.get_page(http, params, stats)
            stats.pages += 1
            for order in body.get("data", []):
                if order.get("id") in seen:
                    stats.repeats += 1  # the same order on two pages: keep the first
                    continue
                seen.add(order.get("id"))
                orders.append(order)
            log.debug("page %d: %d orders", stats.pages, len(body.get("data", [])))
            # Is there a next page? Cursor mode: a next_cursor; page mode: has_more.
            if mode == "cursor":
                cursor = body.get("next_cursor")
                if not cursor:
                    break  # the last page
                if cursor == params.get("cursor"):
                    raise ApiError("the partner sent the same cursor twice: it would loop")
                params["cursor"] = cursor
            else:
                if not body.get("has_more"):
                    break
                params["page"] += 1
            if stats.pages >= MAX_PAGES:
                raise ApiError(f"more than {MAX_PAGES} pages: stopping, something is wrong")
        stats.orders = len(orders)
        stats.seconds = time.perf_counter() - started
        return orders, stats


# ---------------------------------------------------------------------------------------------
# Flatten: from nested orders to the rows of a drop file.
# ---------------------------------------------------------------------------------------------


def _local_time(text: str) -> str:
    """'2018-08-02T10:00:00-03:00' -> '2018-08-02 10:00:00', the shop's clock, as drop files
    write it. A text that is not such a time is returned unchanged, so that the pipeline's
    rule bad_timestamp rejects the row (the checks live in one place: orders_pipeline)."""
    try:
        moment = datetime.fromisoformat(text)
    except (TypeError, ValueError):
        return text or ""
    if moment.tzinfo is not None:
        moment = moment.astimezone(ZONE)  # the same moment, on the Sao Paulo clock
    return moment.strftime(TIMESTAMP_FORMAT)


def _text(value) -> str:
    """A value as text for the CSV file: None becomes "" (an empty cell, which the pipeline
    reports as missing), Decimal("58.9") becomes "58.9"."""
    return "" if value is None else str(value)


def flatten(order: dict) -> list[dict]:
    """Turn one nested order into rows of a drop file: one row per item.

    In:  an order as the partner sends it: {"id", "status", "purchased_at", "customer": {...},
         "items": [{...}, ...]}.
    Out: one dictionary per item, with exactly the columns orders_pipeline.COLUMNS. The fields
         of the order and of its customer are repeated on every item row. An order without
         items gives no rows (the caller counts those).

    The mapping from the partner's names to ours:
        id -> order_id              items[].line -> order_item_id
        customer.id -> customer_id  items[].product_id -> product_id
        status -> order_status      items[].seller_id -> seller_id
        purchased_at -> order_purchase_timestamp (ISO 8601 with offset -> shop clock)
        items[].price -> price      items[].freight -> freight_value
    customer.city and customer.state are not columns of the drop: they stay in the .jsonl file.

    A missing field becomes an empty cell instead of an error: flatten does not judge the
    data, the rules of orders_pipeline.validate_row() do (missing:<column>).
    """
    customer = order.get("customer") or {}
    shared = {
        "order_id": _text(order.get("id")),
        "customer_id": _text(customer.get("id")),
        "order_status": _text(order.get("status")),
        "order_purchase_timestamp": _local_time(order.get("purchased_at")),
    }
    rows = []
    for item in order.get("items") or []:
        row = {
            **shared,
            "order_item_id": _text(item.get("line")),
            "product_id": _text(item.get("product_id")),
            "seller_id": _text(item.get("seller_id")),
            "price": _text(item.get("price")),
            "freight_value": _text(item.get("freight")),
        }
        rows.append({column: row[column] for column in COLUMNS})  # our columns, in our order
    return rows


# ---------------------------------------------------------------------------------------------
# The whole fetch.
# ---------------------------------------------------------------------------------------------


@dataclass
class FetchResult:
    """What fetch() did: the stats, the counts and the two files written."""

    day: date
    stats: FetchStats
    rows: int  # rows in the drop file (one per item)
    without_items: int  # orders with no items: in the .jsonl file, not in the drop
    drop_path: Path
    raw_path: Path


def write_drop(rows: list[dict], path: Path) -> None:
    """Write the rows as a CSV drop file with the header COLUMNS (the folder is created)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=COLUMNS)
        writer.writeheader()
        writer.writerows(rows)


def write_raw(orders: list[dict], path: Path) -> None:
    """Write the orders as JSON Lines: one order per line, as the partner sent it.

    json cannot write a Decimal itself; default=float turns each one back into the JSON
    number it came as (Decimal("58.9") is written 58.9).
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as file:
        for order in orders:
            file.write(json.dumps(order, default=float) + "\n")


def fetch(
    day: date,
    client: OrdersApiClient | None = None,
    drops: Path = DROPS,
    page_size: int = PAGE_SIZE,
    mode: str = "cursor",
    http: httpx.Client | None = None,
) -> FetchResult:
    """Fetch one day, flatten it, write the drop file and the raw file. Steps at the top.

    In:  the day; a client (None = one with the key from PARTNER_API_KEY and the defaults);
         the folder for the files; the page size; the paging mode; an open httpx.Client (tests).
    Out: a FetchResult. Raises ApiError when the fetch must stop (also when no order at all
         came back); then NOTHING is written.
    """
    client = client or OrdersApiClient(api_key=api_key_from_env())
    log.info("fetch start: day=%s base_url=%s mode=%s", day, client.base_url, mode)
    orders, stats = client.fetch_day(day, page_size, mode, http)
    if not orders:
        # As in 'A small pipeline': the shop always has orders, so "0 orders, success" would
        # hide a broken partner (or a wrong day). Stop instead of writing an empty drop.
        raise ApiError(f"the partner returned no orders for {day}")

    rows = [row for order in orders for row in flatten(order)]
    without_items = sum(1 for order in orders if not order.get("items"))

    # Write only now, when every page has arrived: a fetch that stopped leaves no half file.
    drop_path = drops / f"orders_{day.isoformat()}.csv"
    raw_path = drops / f"orders_{day.isoformat()}.jsonl"
    write_drop(rows, drop_path)
    write_raw(orders, raw_path)

    answers = ", ".join(f"{status}={count}" for status, count in sorted(stats.statuses.items(),
                                                                         key=str))  # fmt: skip
    log.info(
        "fetch done: day=%s pages=%d orders=%d rows=%d without_items=%d repeats=%d "
        "requests=%d retries=%d answers=[%s] waited=%.2f seconds=%.2f",
        day, stats.pages, stats.orders, len(rows), without_items, stats.repeats,
        stats.requests, stats.retries, answers, stats.waited, stats.seconds,
    )  # fmt: skip
    if stats.repeats:
        log.warning("dropped %d orders that came twice (page numbers on a moving list?)",
                    stats.repeats)  # fmt: skip
    return FetchResult(day, stats, len(rows), without_items, drop_path, raw_path)


def main(argv: list[str] | None = None) -> int:
    """The command line: fetch DAY [--load]. Returns 0 on success, 1 on failure (the exit code)."""
    parser = argparse.ArgumentParser(description="Fetch a day of orders from the partner's API.")
    parser.add_argument("--log-file", type=Path, default=LOGS / "orders_api.log")
    parser.add_argument("--debug", action="store_true", help="also log every page")
    parser.add_argument("--env-file", type=Path, default=ENV_FILE, help="the file of secrets")
    commands = parser.add_subparsers(dest="command", required=True)
    go = commands.add_parser("fetch", help="fetch every page of one day and write a drop file")
    go.add_argument("day", type=date.fromisoformat, help="such as 2018-08-02")
    go.add_argument("--base-url", default=BASE_URL)
    go.add_argument("--page-size", type=int, default=PAGE_SIZE)
    go.add_argument("--mode", choices=("cursor", "page"), default="cursor")
    go.add_argument("--drops", type=Path, default=DROPS)
    go.add_argument("--load", action="store_true", help="then run orders_pipeline on the drop")
    go.add_argument("--lake", type=Path, default=orders_pipeline.LAKE)
    args = parser.parse_args(argv)

    orders_pipeline.setup_logging(args.log_file, logging.DEBUG if args.debug else logging.INFO)
    try:
        key = api_key_from_env(env_file=args.env_file)
        client = OrdersApiClient(api_key=key, base_url=args.base_url)
        result = fetch(args.day, client, args.drops, args.page_size, args.mode)
        if args.load:
            orders_pipeline.run(result.drop_path, args.lake)
    except (ApiError, orders_pipeline.PipelineError, FileNotFoundError) as error:
        # The failures we expect: say what, and fail with exit code 1.
        log.error("fetch failed: %s", error)
        return 1
    except Exception:
        # Anything else is a bug: log it with its traceback and fail loudly.
        log.exception("fetch failed with an unexpected error")
        raise
    log.info("drop written: %s", result.drop_path)
    return 0


if __name__ == "__main__":
    sys.exit(main())
