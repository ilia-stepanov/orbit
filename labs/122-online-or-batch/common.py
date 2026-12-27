"""Helpers shared by the scripts of the lab 'Online or batch?'. Not run on its own.

The other scripts of this folder import it (`import common`): Python finds it because it sits
in the same folder as the script that runs.

What it holds:
    1. raw_requests(): orders from the shop's database as the prediction service wants them
       (raw facts: zip code areas, purchase time, promised date, items with weights), either
       the orders open at the end of a day (the batch's list) or the orders placed during a day
       (the orders a nightly list cannot know yet).
    2. start_service() / stop_service(): run the prediction service of 'A prediction service'
       as a separate program on a port of its own, and stop it again.
    3. cpu_seconds() and memory_mb(): how much processor time and memory a running program
       has used so far, read from Linux's /proc folder.
    4. median(): the middle value of a few runs.

Words used below:
    raw facts       what the shop knows about an order when it is placed, before any feature
                    is computed ('A prediction service': the service computes the inputs itself)
    process         a running program, with its own memory; it has a number, the PID
    /proc           a folder that Linux fills with live facts about every process:
                    /proc/<PID>/stat (times) and /proc/<PID>/status (memory)
    CPU time        how long the processor worked for a program (user + system time), as
                    opposed to the wall time, how long we waited for it
    clock tick      the unit of CPU time in /proc/<PID>/stat: 1/100 of a second on Linux
    RSS             resident set size: the memory a process holds right now; VmHWM is the
                    largest it has held since it started (its peak)
"""

import math
import os
import statistics
import subprocess
import sys
import time
from datetime import date, datetime, timedelta
from typing import Any

import httpx

from orbit.models.delivery.batch import OPEN_ORDERS_WHERE, as_of

# The raw facts of one or more orders, one row per item, in the order of the items. The WHERE
# part is filled in below: the open orders of a night, or the orders placed during a day.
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
{where}
ORDER BY o.order_id, i.order_item_id
"""
# The orders placed during one day (from midnight to midnight, shop time), whatever happened
# to them later, except canceled and unavailable ones, as for the open orders.
PLACED_DURING_WHERE = """
WHERE o.order_status NOT IN ('canceled', 'unavailable')
  AND o.order_purchase_timestamp >= %(start)s
  AND o.order_purchase_timestamp < %(end)s
"""


def raw_requests(conn: Any, day: date, which: str = "open") -> dict[str, dict[str, Any]]:
    """Orders as requests for POST /predict, by order id.

    In:  an open connection to the shop; the day; which = "open" (orders open at the end of
         the day: exactly the batch's list) or "placed" (orders placed during the day).
    Out: {order_id: {"customer_zip": ..., "purchase_time": "2018-06-01T10:15:00",
         "promised_date": "2018-06-17", "items": [{"seller_zip": ..., "weight_g": ...}]}}
    """
    if which == "open":
        sql, params = RAW_ITEMS_SQL.format(where=OPEN_ORDERS_WHERE), {"as_of": as_of(day)}
    else:
        start = datetime.combine(day, datetime.min.time())
        params = {"start": start, "end": start + timedelta(days=1)}
        sql = RAW_ITEMS_SQL.format(where=PLACED_DURING_WHERE)
    requests: dict[str, dict[str, Any]] = {}
    for order_id, customer, bought, promised, seller, grams in conn.execute(sql, params):
        if order_id not in requests:  # rows are sorted by order: a new id starts a new order
            requests[order_id] = {
                "order_id": order_id,
                "customer_zip": customer,
                "purchase_time": bought.isoformat(),
                "promised_date": promised.date().isoformat(),
                "items": [],
            }
        weight = None if grams is None or math.isnan(grams) else grams  # unknown weight: null
        requests[order_id]["items"].append({"seller_zip": seller, "weight_g": weight})
    return requests


def start_service(port: int, wait_s: float = 60.0) -> subprocess.Popen:
    """Start the prediction service of 'A prediction service' as its own program on `port`.

    The same command as on that page (uvicorn), started from Python. It inherits this
    program's environment, so MLFLOW_TRACKING_URI and POSTGRES_DB reach it. Returns once
    GET /health answers (the model and the zip map are loaded and the warm-up is done).
    """
    service = subprocess.Popen(
        [
            sys.executable,  # the Python of the project, the one running this script
            "-m",
            "uvicorn",
            "orbit.serving.delivery_service:app",
            "--port",
            str(port),
            "--log-level",
            "warning",  # only problems, not one line per request
        ],
    )
    deadline = time.monotonic() + wait_s
    while time.monotonic() < deadline:
        try:
            if httpx.get(f"http://127.0.0.1:{port}/health", timeout=1.0).status_code == 200:
                return service
        except httpx.HTTPError:
            pass  # not listening yet
        if service.poll() is not None:
            raise RuntimeError(f"the service stopped with exit code {service.returncode}")
        time.sleep(0.2)
    service.terminate()
    raise RuntimeError(f"the service did not answer on port {port} within {wait_s:.0f} s")


def stop_service(service: subprocess.Popen) -> None:
    """Ask the service to stop (Ctrl+C does the same), and wait until it has."""
    service.terminate()
    try:
        service.wait(timeout=10)
    except subprocess.TimeoutExpired:
        service.kill()
        service.wait()


def cpu_seconds(pid: int) -> float:
    """The CPU time (user + system) that process `pid` has used since it started, in seconds.

    /proc/<pid>/stat is one line; after the program's name in brackets, field 14 is the user
    time and field 15 the system time, both in clock ticks.
    """
    with open(f"/proc/{pid}/stat") as file:
        after_name = file.read().rpartition(")")[2].split()
    ticks = int(after_name[11]) + int(after_name[12])  # fields 14 and 15 of the whole line
    return ticks / os.sysconf("SC_CLK_TCK")


def memory_mb(pid: int, field: str = "VmRSS") -> float:
    """Memory of process `pid` in MB: VmRSS (now) or VmHWM (the peak so far)."""
    with open(f"/proc/{pid}/status") as file:
        for line in file:
            if line.startswith(field + ":"):
                return int(line.split()[1]) / 1024  # the file gives kB
    raise ValueError(f"no {field} in /proc/{pid}/status")


def median(values: list[float]) -> float:
    """The middle value (for an even count, the mean of the two middle ones)."""
    return statistics.median(values)
