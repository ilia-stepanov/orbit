"""Send many requests to the prediction service and measure how long each answer takes.

From 'A prediction service'. Start the service first, in a terminal of its own:

    uv run uvicorn orbit.serving.delivery_service:app --port 8120

Then, from a second terminal (from the project folder, ~/orbit):

    uv run python labs/120-a-prediction-service/load_test.py                  # 2,000 orders
    uv run python labs/120-a-prediction-service/load_test.py --concurrency 8  # 8 at once
    uv run python labs/120-a-prediction-service/load_test.py --new-connections
    uv run python labs/120-a-prediction-service/load_test.py --path /health   # no model
    uv run python labs/120-a-prediction-service/load_test.py --path /health --stdlib
    uv run python labs/120-a-prediction-service/load_test.py --requests 500 --pause 20

Settings (all optional): --url http://127.0.0.1:8120, --requests 2000, --concurrency 1 (how
many requests are on their way at the same time), --new-connections (open a new connection
for every request instead of keeping one open; with httpx this also makes a new client each
time), --path /predict (or /health: the same trip with no work in our code), --stdlib (send
with Python's own small http.client instead of httpx, one at a time: how much of the time is
the client library?), --pause 20 (wait 20 ms before each request, one at a time: a service
that is not kept busy), --seed 120 (which made-up orders), --csv FILE (every request's times,
one line each).

What the script does:
    1. Makes up --requests orders from 15 real zip code areas (big Brazilian cities), with a
       random weight, one to three items and 5 to 40 promised days. The seed fixes them, so
       every run sends the same orders.
    2. Sends them to the service: one after another (--concurrency 1), or from several threads
       at once. For each request it notes the time from sending to the full answer (the
       latency, as the client sees it), the Server-Timing header (the service's own times:
       features, model and answer inside score(), and "app" for everything inside the
       service), and how long this script's own garbage collector ran meanwhile.
    3. Prints the first request apart (it may meet a cold service), then the p50, p90, p99
       and the slowest of the others, the requests per second, and the median of each part
       of a request:
           our code   features + model + answer
           FastAPI    app - our code: reading and checking the body, the JSON answer
           outside    the client's time - app: the network, uvicorn reading and writing
                      HTTP, and the client library itself
    4. Lists the five slowest requests with their parts, so that you can see WHERE they were
       slow: in our code, in FastAPI, or outside (and whether this script's own garbage
       collector was the reason).

Words used below:
    latency      the time one request takes, from sending it to receiving the whole answer
    percentile   the value that p out of 100 requests stay under: p50 (the median), p90, p99.
                 Here the nearest-rank method of 'Serve the model as an API': sort the n
                 latencies, and take the one at place ceil(p/100 x n), counting from 1
    concurrency  how many requests are on their way at the same moment
    throughput   how many requests are answered per second, all together
    connection   the open line between client and server (TCP). Opening one costs a few round
                 trips; keeping it open for the next request ("keep-alive") saves them
    garbage collector   the part of Python that frees objects nobody can reach any more; it
                 runs by itself now and then, and the program pauses while it runs
    ms           a millisecond, a thousandth of a second
"""

import argparse
import csv
import gc
import http.client
import json
import math
import statistics
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path

import httpx
import numpy as np

# 15 zip code areas of big cities, all with a map position in the shop's geolocation table:
# São Paulo, Rio de Janeiro, Recife, Campinas, Belo Horizonte, Salvador, Curitiba, Porto Alegre,
# Manaus, Belém, Brasília, Fortaleza, Florianópolis, Teresina, Cuiabá.
ZIPS = [
    "01310", "20040", "50030", "13010", "30130", "40020", "80010", "90010",
    "69005", "66010", "70040", "60060", "88010", "64000", "78005",
]  # fmt: skip


@dataclass
class Timed:
    """One request: its number, status, the client's time and the service's own steps.

    The service's Server-Timing header gives four numbers (in ms): features, model and answer
    (our code, measured in score()) and app (everything from the moment the request reached
    the app to the moment the answer started to leave). From them, three parts:
        ours      features + model + answer
        fastapi   app - ours: reading the body, checking it, the thread pool, the JSON answer
        outside   client - app: the network, uvicorn reading and writing HTTP, the client
    """

    number: int
    status: int
    client_ms: float
    steps: dict[str, float]  # from Server-Timing: {"features": 3.9, "model": 1.7, ...}
    client_gc_ms: float = 0.0  # how long THIS script's garbage collector ran meanwhile

    @property
    def ours_ms(self) -> float:
        return sum(ms for name, ms in self.steps.items() if name != "app")

    @property
    def fastapi_ms(self) -> float:
        return self.steps.get("app", 0.0) - self.ours_ms

    @property
    def outside_ms(self) -> float:
        return self.client_ms - self.steps.get("app", 0.0)

    def parts(self) -> str:
        """The three parts in one line, for the report."""
        ours = ", ".join(f"{n} {ms:.2f}" for n, ms in self.steps.items() if n != "app")
        return (
            f"ours {self.ours_ms:5.2f} ({ours or '-'}) | FastAPI {self.fastapi_ms:5.2f} "
            f"| outside {self.outside_ms:5.2f}"
            + (
                f" (of it, the client's garbage collector {self.client_gc_ms:.2f})"
                if self.client_gc_ms > 0.5
                else ""
            )
        )


# The client's own pauses. Python's garbage collector (the part that frees objects nobody
# can reach any more) runs now and then by itself, and while it runs, this script does
# nothing else: a request that is on its way then looks slower than it was. gc.callbacks
# lets Python tell us when each collection starts and ends; GC_MS[0] adds up their time.
GC_MS = [0.0]
_gc_started = [0.0]


def note_gc(phase: str, info: dict) -> None:
    """Called by Python at the start and the end of every garbage collection."""
    if phase == "start":
        _gc_started[0] = time.perf_counter()
    else:
        GC_MS[0] += (time.perf_counter() - _gc_started[0]) * 1000


gc.callbacks.append(note_gc)


def made_up_orders(n: int, seed: int) -> list[dict]:
    """n made-up orders as JSON-ready dicts, the same ones for the same seed."""
    rng = np.random.default_rng(seed)  # every random number below comes from this generator
    orders = []
    for i in range(n):
        day = int(rng.integers(1, 28))
        orders.append(
            {
                "order_id": f"load-{i}",
                "customer_zip": str(rng.choice(ZIPS)),
                "purchase_time": f"2018-06-{day:02d}T{int(rng.integers(0, 24)):02d}:30:00",
                "promised_date": str(np.datetime64(f"2018-06-{day:02d}") + rng.integers(5, 41)),
                "items": [
                    {
                        "seller_zip": str(rng.choice(ZIPS)),
                        # lognormal: most parcels light, a few heavy (median about 800 g)
                        "weight_g": round(float(rng.lognormal(np.log(800), 1.0)), 1),
                    }
                    for _ in range(int(rng.integers(1, 4)))
                ],
            }
        )
    return orders


def parse_server_timing(header: str | None) -> dict[str, float]:
    """ "features;dur=3.912, model;dur=1.704" -> {"features": 3.912, "model": 1.704}."""
    if not header:
        return {}
    steps = {}
    for part in header.split(","):
        name, _, duration = part.strip().partition(";dur=")
        steps[name] = float(duration)
    return steps


def send_all(args: argparse.Namespace, orders: list[dict]) -> tuple[list[Timed], float]:
    """Send every order (or GET --path for /health) and time each one.

    Out: the timed requests in the order they were numbered, and the wall time of the whole
    run in seconds.
    """
    url = args.url.rstrip("/") + args.path
    # One client shared by all threads (httpx.Client is safe to share), with as many open
    # connections as requests on their way, so that no thread waits for a free connection.
    limits = httpx.Limits(
        max_connections=args.concurrency, max_keepalive_connections=args.concurrency
    )
    client = httpx.Client(limits=limits, timeout=30)
    lock = threading.Lock()  # guards the list below: several threads append to it
    timed: list[Timed] = []

    # --stdlib: Python's own small HTTP client (http.client), one connection, one thread, to
    # see how much of "outside" is the client library itself.
    if args.stdlib:
        if args.concurrency != 1 or args.new_connections:
            raise SystemExit("--stdlib works with one request at a time over one connection")
        connection = http.client.HTTPConnection(httpx.URL(url).host, httpx.URL(url).port)

    def send(number: int) -> tuple[int, str | None]:
        """Send request `number` with the chosen client; return its status and Server-Timing."""
        body = orders[number]
        if args.stdlib:
            if args.path == "/health":
                connection.request("GET", args.path)
            else:
                connection.request(
                    "POST", args.path, json.dumps(body), {"Content-Type": "application/json"}
                )
            answer = connection.getresponse()
            answer.read()  # the whole body, as httpx reads it
            return answer.status, answer.getheader("server-timing")
        if args.path == "/health":
            response = httpx.get(url) if args.new_connections else client.get(url)
        elif args.new_connections:  # a new client and connection for this request only
            response = httpx.post(url, json=body, timeout=30)
        else:
            response = client.post(url, json=body)
        return response.status_code, response.headers.get("server-timing")

    def one(number: int) -> None:
        """Send request `number`, note its times."""
        gc_before = GC_MS[0]
        start = time.perf_counter()  # a clock for short durations, in seconds
        status, timing = send(number)
        client_ms = (time.perf_counter() - start) * 1000
        record = Timed(number, status, client_ms, parse_server_timing(timing), GC_MS[0] - gc_before)
        with lock:
            timed.append(record)

    wall_start = time.perf_counter()
    if args.concurrency == 1:
        for number in range(args.requests):
            if args.pause:  # wait before each request, as when orders come now and then
                time.sleep(args.pause / 1000)
            one(number)
    else:
        with ThreadPoolExecutor(max_workers=args.concurrency) as pool:
            list(pool.map(one, range(args.requests)))  # list(): wait for all, raise errors
    wall = time.perf_counter() - wall_start
    client.close()
    return sorted(timed, key=lambda t: t.number), wall


def percentile(values: list[float], p: float) -> float:
    """The nearest-rank percentile: the value at place ceil(p/100 x n) of the sorted list."""
    ordered = sorted(values)
    return ordered[max(1, math.ceil(p / 100 * len(ordered))) - 1]


def report(timed: list[Timed], wall: float, args: argparse.Namespace) -> None:
    """Print the summary, the steps inside the service, and the five slowest requests."""
    statuses = statistics.multimode([t.status for t in timed])
    bad = sum(t.status != 200 for t in timed)
    first, rest = timed[0], timed[1:]
    latencies = [t.client_ms for t in rest]
    print(
        f"{len(timed):,} requests to {args.path}, {args.concurrency} at a time, "
        f"{'a new connection each' if args.new_connections else 'connections kept open'}"
    )
    print(f"  status: {statuses} ({bad} not 200)")
    print(f"  first request: {first.client_ms:.2f} ms = {first.parts()}")
    print(
        f"  the other {len(rest):,}: p50 {percentile(latencies, 50):.2f} ms, "
        f"p90 {percentile(latencies, 90):.2f} ms, p99 {percentile(latencies, 99):.2f} ms, "
        f"max {max(latencies):.2f} ms (mean {statistics.fmean(latencies):.2f} ms)"
    )
    print(f"  throughput: {len(timed) / wall:,.0f} requests per second ({wall:.2f} s in all)")
    # The median of each part over the requests after the first.
    names = [name for name in rest[0].steps if name != "app"]
    medians = {name: statistics.median(t.steps.get(name, 0.0) for t in rest) for name in names}
    print("  medians of the parts (ms):")
    for name, ms in medians.items():
        print(f"    {name:<10}{ms:6.2f}   our code")
    print(
        f"    {'fastapi':<10}{statistics.median(t.fastapi_ms for t in rest):6.2f}   FastAPI's own work"
    )
    print(
        f"    {'outside':<10}{statistics.median(t.outside_ms for t in rest):6.2f}   network, uvicorn, client"
    )
    print("  the five slowest (after the first), in ms:")
    for t in sorted(rest, key=lambda t: t.client_ms, reverse=True)[:5]:
        print(f"    #{t.number:<5} {t.client_ms:7.2f} = {t.parts()}")


def write_csv(timed: list[Timed], path: Path) -> None:
    """Every request on one line: number, status, client ms, each step, FastAPI, outside."""
    names = list(timed[-1].steps)
    with path.open("w", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(["number", "status", "client_ms", *names, "fastapi_ms", "outside_ms"])
        for t in timed:
            steps = [f"{t.steps.get(name, float('nan')):.3f}" for name in names]
            parts = [f"{t.fastapi_ms:.3f}", f"{t.outside_ms:.3f}"]
            writer.writerow([t.number, t.status, f"{t.client_ms:.3f}", *steps, *parts])


def main() -> None:
    """Read the settings, send the requests, print what was measured."""
    parser = argparse.ArgumentParser(description="Measure the latency of the prediction service.")
    parser.add_argument("--url", default="http://127.0.0.1:8120")
    parser.add_argument("--requests", type=int, default=2_000)
    parser.add_argument("--concurrency", type=int, default=1)
    parser.add_argument("--new-connections", action="store_true")
    parser.add_argument("--path", default="/predict", help="/predict, /health, ...")
    parser.add_argument("--seed", type=int, default=120)
    parser.add_argument("--csv", type=Path)
    parser.add_argument("--stdlib", action="store_true", help="http.client instead of httpx")
    parser.add_argument("--pause", type=float, default=0, help="ms to wait before each request")
    args = parser.parse_args()
    timed, wall = send_all(args, made_up_orders(args.requests, args.seed))
    report(timed, wall, args)
    if args.csv:
        write_csv(timed, args.csv)


if __name__ == "__main__":
    main()
