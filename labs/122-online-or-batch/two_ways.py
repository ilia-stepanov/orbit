"""The same predictions two ways: online (one order per request) and batch (all at once).

From 'Online or batch?'. Run it from the project folder (~/orbit). It reads the shop's
database (nothing is written) and starts its own copy of the prediction service on port 8122
(so it does not disturb a service you run on 8120), and stops it at the end:

    uv run python labs/122-online-or-batch/two_ways.py                    # night of 2018-06-01
    uv run python labs/122-online-or-batch/two_ways.py --day 2018-07-15 --repeats 1

Settings (all optional): --day 2018-06-01 (the logical date: orders open at the end of it),
--port 8122, --repeats 3 (each way is run this many times; the medians are printed).

What the script does:
    1. Reads the orders open at the end of the day twice: as item rows of the training query
       (what the nightly batch reads, batch.load_open_items) and as raw facts (what the shop
       would send to the service, one request per order).
    2. BATCH: scores all of them in this program in one call (batch.score: the training code's
       features_from_items, then the pipeline), and times it with two clocks: the wall clock
       and the CPU time (time.process_time: how long the processor worked for us).
    3. Starts the service (the same command as in 'A prediction service') and notes its memory.
    4. ONLINE, ONE AT A TIME: sends every order as its own POST /predict, one after another
       over one kept connection, as a checkout page would, and measures the wall time, the
       service's CPU time (read from /proc) and this script's own CPU time (the client's).
    5. ONLINE, IN CHUNKS: the same orders through POST /predict/batch, 1,000 per request.
    6. Compares the probabilities of the three ways, order by order: they must be the same
       numbers, because the same code computes them.
    7. Prints one line per way: time, predictions per second, CPU time per 1,000 predictions,
       and the memory of the service. Stops the service.

Words used below:
    online inference  a prediction made when a program asks, for the order it asks about
    batch inference   predictions made for many orders at once, ahead of time
    wall time         how long we waited, by the clock on the wall
    CPU time          how long the processor worked: user time (our code) + system time (the
                      operating system working for us: the network, the disk)
    throughput        predictions per second
    RSS               the memory a program holds right now (VmHWM: its peak so far)
"""

import argparse
import time
from datetime import date

import common
import httpx
import numpy as np
import pandas as pd

from orbit.data.shop_db import connect
from orbit.models.delivery.batch import load_open_items, score
from orbit.models.delivery.registry import load_in_use

CHUNK = 1_000  # orders per request to /predict/batch (the service allows at most 1,000)


def batch_way(items: pd.DataFrame, model) -> tuple[dict, pd.Series]:
    """Step 2: score every order in one call. Returns the times and the probabilities."""
    wall, cpu = time.perf_counter(), time.process_time()
    scored = score(items, model)
    times = {"wall": time.perf_counter() - wall, "cpu": time.process_time() - cpu}
    return times, scored["late_probability"]


def online_way(requests: dict, port: int, pid: int, chunk: int | None) -> tuple[dict, pd.Series]:
    """Steps 4 and 5: send the orders to the service; chunk=None means one per request.

    Returns the times (wall, the service's CPU, this script's CPU) and the probabilities.
    """
    url = f"http://127.0.0.1:{port}"
    bodies = list(requests.values())
    answers = {}
    with httpx.Client(base_url=url, timeout=30.0) as client:  # one kept connection
        client.get("/health")  # open the connection before the clocks start
        service_cpu = common.cpu_seconds(pid)
        wall, cpu = time.perf_counter(), time.process_time()
        if chunk is None:
            for body in bodies:  # one request per order, one after another
                answer = client.post("/predict", json=body).raise_for_status().json()
                answers[answer["order_id"]] = answer["late_probability"]
        else:
            for start in range(0, len(bodies), chunk):  # 1,000 orders per request
                part = {"orders": bodies[start : start + chunk]}
                for answer in (
                    client.post("/predict/batch", json=part)
                    .raise_for_status()
                    .json()["predictions"]
                ):
                    answers[answer["order_id"]] = answer["late_probability"]
        times = {
            "wall": time.perf_counter() - wall,
            "cpu": common.cpu_seconds(pid) - service_cpu,  # the service's CPU time
            "client_cpu": time.process_time() - cpu,  # this script's CPU time
        }
    return times, pd.Series(answers)


def line(name: str, n: int, times: dict) -> str:
    """One row of the summary: wall time, per second, CPU per 1,000 predictions."""
    per_thousand = times["cpu"] / n * 1000 * 1000  # seconds -> ms, per 1,000 predictions
    client = (
        f", client CPU {times['client_cpu'] / n * 1_000_000:7.1f} ms"
        if "client_cpu" in times
        else ""
    )
    return (
        f"  {name:<26} {times['wall']:8.3f} s  {n / times['wall']:9,.0f} per s  "
        f"CPU {per_thousand:7.1f} ms per 1,000{client}"
    )


def main() -> None:
    """Run the three ways --repeats times each, print the medians and the comparison."""
    parser = argparse.ArgumentParser(description="The same predictions online and in batch.")
    parser.add_argument("--day", type=date.fromisoformat, default=date(2018, 6, 1))
    parser.add_argument("--port", type=int, default=8122)
    parser.add_argument("--repeats", type=int, default=3)
    args = parser.parse_args()

    # Step 1: the night's open orders, twice (item rows for the batch, requests for the service).
    with connect() as conn:
        items = load_open_items(args.day, conn)
        requests = common.raw_requests(conn, args.day, "open")
    n = len(requests)
    print(f"orders open at the end of {args.day}: {n:,} ({len(items):,} items)")

    model = load_in_use().model  # the champion, as the service will load it
    runs: dict[str, list[dict]] = {"batch": [], "online": [], "chunks": []}
    probabilities = {}
    for _ in range(args.repeats):  # step 2, several times
        times, probabilities["batch"] = batch_way(items, model)
        runs["batch"].append(times)

    service = common.start_service(args.port)  # step 3
    try:
        ready_mb = common.memory_mb(service.pid)
        for _ in range(args.repeats):  # steps 4 and 5, taking turns
            times, probabilities["online"] = online_way(requests, args.port, service.pid, None)
            runs["online"].append(times)
            times, probabilities["chunks"] = online_way(requests, args.port, service.pid, CHUNK)
            runs["chunks"].append(times)
        after_mb = common.memory_mb(service.pid)
        peak_mb = common.memory_mb(service.pid, "VmHWM")
    finally:
        common.stop_service(service)

    # Step 7: medians of the runs.
    names = {
        "batch": "batch, one call",
        "online": "online, one per request",
        "chunks": f"online, {CHUNK:,} per request",
    }
    print(f"medians of {args.repeats} runs:")
    for way, name in names.items():
        middle = {key: common.median([r[key] for r in runs[way]]) for key in runs[way][0]}
        print(line(name, n, middle))
        # Every run's wall time: the first batch run is slower (scikit-learn's first
        # predict_proba in a fresh program imports more of itself: the cold start).
        print("      runs (s): " + ", ".join(f"{r['wall']:.3f}" for r in runs[way]))
    print(
        f"  the service's memory: {ready_mb:.0f} MB when ready, {after_mb:.0f} MB after, "
        f"peak {peak_mb:.0f} MB"
    )
    # Step 6: the same numbers? (pandas lines the three up by order id.)
    batch = probabilities["batch"]
    for way in ("online", "chunks"):
        other = probabilities[way].reindex(batch.index)
        print(
            f"  {names[way]} vs batch: {other.notna().sum():,} of {n:,} orders compared, "
            f"largest difference {np.nanmax(np.abs(other - batch)):.1e}"
        )


if __name__ == "__main__":
    main()
