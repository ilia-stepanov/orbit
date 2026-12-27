"""Send orders to the prediction service at a fixed rate, the way real shoppers arrive.

From 'Review: ship the first model'. Start the service first, in a terminal of its own, with as
many worker processes as you want to test (here 2):

    OPENBLAS_NUM_THREADS=1 uv run uvicorn orbit.serving.delivery_service:app --port 8120 --workers 2

Then, from a second terminal (from the project folder, ~/orbit):

    uv run python labs/127-review-ship-the-first-model/at_a_rate.py --rate 100
    uv run python labs/127-review-ship-the-first-model/at_a_rate.py --rate 130 --seconds 30

Settings (all optional): --url http://127.0.0.1:8120, --rate 100 (requests per second, on
average), --seconds 20 (how long to send), --skip 100 (the first requests left out of the
percentiles: the service and this script are still waking up), --even (send at exactly equal
gaps instead of at random moments), --new-connections (open a new connection for every request
instead of reusing open ones), --seed 127 (which orders and which moments).

Why another load script? The load script of 'A prediction service' sends the next request only
when the previous answer is back (a "closed loop"): it measures how many requests per second
the service can take at most. Shoppers do not wait for each other. They arrive when they arrive,
whether the service is busy or not (an "open loop"). This script sends at planned moments, and
so it shows what a given rate does to the waiting time: a service that can take 150 requests per
second does not answer 130 per second as fast as 50 per second.

What the script does:
    1. Makes up the orders with the same function as the load script of 'A prediction
       service' (15 big cities, random weights, one to three items, 5 to 40 promised days).
    2. Plans the moment of every request. By default the gaps between requests are random
       (an exponential distribution with mean 1 / rate: the gaps of people who arrive
       independently of each other, a "Poisson process"), so that some requests come in
       little crowds, as in real life. With --even, every gap is exactly 1 / rate.
    3. Sends each request at its planned moment, without waiting for earlier answers
       (asyncio: one thread, each request a task that waits for its own answer).
    4. Times each request FROM ITS PLANNED MOMENT, not from the moment it really left. If this
       script itself falls behind, that delay counts too: otherwise a slow client would hide a
       slow service (the mistake called "coordinated omission").
    5. Prints the rate really sent, the p50, p90, p99 and the slowest answer, how many answers
       took longer than 50 ms, the median of the service's own time (Server-Timing "app"),
       how late this script was at its worst, and how busy this script kept its processor (if
       it was near 1.0, the client was the bottleneck, not the service).

Words used below:
    rate          requests per second sent on average; 100 means one every 10 ms on average
    open loop     requests leave at their planned moments, whatever happened to earlier ones
    latency       the time from the planned moment of a request to its whole answer
    p50, p99      the latency that 50 and 99 out of 100 requests stay under (nearest rank)
    app           the service's own time for a request, from its Server-Timing header; the
                  rest of the latency is the wait in line, the network, uvicorn and the client
    cores busy    the processor time this script used divided by the clock time
"""

import argparse
import asyncio
import statistics
import sys
import time
from pathlib import Path

import httpx
import numpy as np

# The load script of 'A prediction service' lives in a lab folder, not in a package, so its
# folder is added to the places Python looks for modules, and three of its functions are reused.
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "120-a-prediction-service"))
from load_test import made_up_orders, parse_server_timing, percentile


def planned_moments(n: int, rate: float, even: bool, seed: int) -> np.ndarray:
    """The second (after the start) at which each of the n requests should leave.

    In:  n requests, rate per second, even (equal gaps) or random gaps, a seed.
    Out: n increasing numbers. Random gaps: rng.exponential(1 / rate) draws gaps whose mean is
         1 / rate; for rate 100 the mean gap is 10 ms, but some gaps are 1 ms and some 30 ms.
    """
    if even:
        return np.arange(n) / rate
    rng = np.random.default_rng(seed)  # the same moments for the same seed
    return np.cumsum(rng.exponential(1 / rate, n))  # cumsum: each moment = the sum of the gaps


async def send_all(args: argparse.Namespace) -> tuple[list[dict], float, float, float]:
    """Send every request at its planned moment; time each one.

    Out: one dict per request (number, status, latency_ms, lag_ms, app_ms), the wall time of
         the whole run, the processor time this script used, and the rate really sent.
    """
    n = int(args.rate * args.seconds)
    orders = made_up_orders(n, args.seed)
    moments = planned_moments(n, args.rate, args.even, args.seed)
    url = args.url.rstrip("/") + "/predict"
    results: list[dict] = []
    # One client for all requests. Up to 500 connections may be open at once, so that no
    # request waits for a free connection in this script (that would be the client's queue,
    # not the service's). Connections are kept open and reused between requests, unless
    # --new-connections asks for a new one per request (as many different shoppers would
    # open): with several worker processes, the operating system hands each NEW connection
    # to one worker, and a kept connection stays with its worker.
    keep = 0 if args.new_connections else 500
    limits = httpx.Limits(max_connections=500, max_keepalive_connections=keep)
    loop = asyncio.get_running_loop()

    async def one(number: int, planned: float, client: httpx.AsyncClient) -> None:
        """Send request `number`, planned for loop time `planned`; note its times."""
        left = loop.time()  # when it really left (later than planned if this script lagged)
        response = await client.post(url, json=orders[number])
        done = loop.time()
        steps = parse_server_timing(response.headers.get("server-timing"))
        results.append(
            {
                "number": number,
                "status": response.status_code,
                "latency_ms": (done - planned) * 1000,  # from the PLANNED moment (step 4)
                "lag_ms": (left - planned) * 1000,  # how late this script sent it
                "app_ms": steps.get("app", float("nan")),
            }
        )

    async with httpx.AsyncClient(limits=limits, timeout=30) as client:
        cpu_start, wall_start = time.process_time(), time.perf_counter()
        start = loop.time() + 0.1  # a tenth of a second to set up before the first request
        tasks = []
        for number, moment in enumerate(moments):
            planned = start + float(moment)
            delay = planned - loop.time()
            if delay > 0:
                await asyncio.sleep(delay)  # wait for the planned moment; others run meanwhile
            tasks.append(asyncio.create_task(one(number, planned, client)))
        sent_rate = n / (loop.time() - start)  # the rate this script really managed to send
        await asyncio.gather(*tasks)  # wait for the last answers
        wall = time.perf_counter() - wall_start
        cpu = time.process_time() - cpu_start
    return sorted(results, key=lambda r: r["number"]), wall, cpu, sent_rate


def report(
    results: list[dict], wall: float, cpu: float, sent_rate: float, args: argparse.Namespace
) -> None:
    """Print the rate, the percentiles, the slow share, the service's own time and the client."""
    kept = results[args.skip :]  # leave out the first requests (waking up)
    latencies = [r["latency_ms"] for r in kept]
    bad = sum(r["status"] != 200 for r in results)
    slow = sum(ms > 50 for ms in latencies)
    gaps = "equal gaps" if args.even else "random gaps"
    print(
        f"{len(results):,} requests to /predict at {args.rate:g} per second ({gaps}), {args.seconds:g} s"
    )
    print(f"  sent at {sent_rate:.1f} per second; status not 200: {bad}")
    print(
        f"  after the first {args.skip}: p50 {percentile(latencies, 50):.2f} ms, "
        f"p90 {percentile(latencies, 90):.2f} ms, p99 {percentile(latencies, 99):.2f} ms, "
        f"max {max(latencies):.2f} ms (mean {statistics.fmean(latencies):.2f} ms)"
    )
    print(
        f"  answers slower than 50 ms: {slow:,} of {len(latencies):,} ({slow / len(latencies):.1%})"
    )
    print(
        f"  the service's own time (app), median: {statistics.median(r['app_ms'] for r in kept):.2f} ms"
    )
    print(
        f"  this script: lag p99 {percentile([r['lag_ms'] for r in results], 99):.2f} ms, "
        f"worst {max(r['lag_ms'] for r in results):.2f} ms, "
        f"cores busy {cpu / wall:.2f} (near 1.0 would mean the client is the bottleneck)"
    )


def main() -> None:
    """Read the settings, send at the rate, print what was measured."""
    parser = argparse.ArgumentParser(description="Send requests at a fixed rate (open loop).")
    parser.add_argument("--url", default="http://127.0.0.1:8120")
    parser.add_argument("--rate", type=float, default=100.0, help="requests per second")
    parser.add_argument("--seconds", type=float, default=20.0, help="how long to send")
    parser.add_argument("--skip", type=int, default=100, help="first requests left out")
    parser.add_argument("--even", action="store_true", help="equal gaps instead of random")
    parser.add_argument("--new-connections", action="store_true", help="a new one per request")
    parser.add_argument("--seed", type=int, default=127)
    args = parser.parse_args()
    results, wall, cpu, sent_rate = asyncio.run(send_all(args))
    report(results, wall, cpu, sent_rate, args)


if __name__ == "__main__":
    main()
