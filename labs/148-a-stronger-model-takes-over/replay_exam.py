"""Replay the exam's orders through the running service as if they were live, then compare the
champion with the challenger that scored them in the shadow.

From 'A stronger model takes over'. Real shadow traffic takes weeks: the orders arrive one by
one, and whether each was late is known only after its delivery. To see the whole loop in a
few minutes, this script plays the 18,603 orders of the exam (June to August 2018) to the
service as new orders, one request each, from their raw facts (zip code areas, purchase
time, promised date, items), exactly as a checkout page would send them. The service answers
with the champion and logs the challenger's answer too. Then the outcomes, which the
database already knows, are joined to the log.

Run it in two terminals (from the project folder, ~/orbit), with the database container and
the tracking server running (MLflow on port 5050, as on the page):

    # terminal 1: the service, with the challenger in the shadow and a fresh log
    ORBIT_SHADOW_ALIAS=challenger ORBIT_SHADOW_LOG=data/shadow/exam-replay.jsonl \\
        MLFLOW_TRACKING_URI=http://127.0.0.1:5050 \\
        uv run uvicorn orbit.serving.delivery_service:app --port 8120

    # terminal 2: the replay (about three minutes), then the comparison
    uv run python labs/148-a-stronger-model-takes-over/replay_exam.py \\
        --log data/shadow/exam-replay.jsonl

Settings (all optional): --url http://127.0.0.1:8120, --log (the service's shadow log; it
must be the file named in ORBIT_SHADOW_LOG), --limit N (send only the first N orders).

What the script does:
    1. Reads the raw facts of every delivered order (load_requests() of
       serving/delivery_consistency.py; only reads) and keeps the orders bought on or after
       1 June 2018: the exam.
    2. Sends them to POST /predict one at a time, oldest first, each with its real order id,
       over one open connection; counts the answers that were not 200 OK.
    3. Checks that the answers are the champion's: every answer's stamp names the champion.
    4. Reads the shadow log, joins the outcome of each order (the label `late` of
       load_orders()), and prints the comparison of delivery_shadow.py.

Words used below:
    replay      sending recorded past requests again, in their order, as if they were new
    shadow log  the JSON-lines file in which the service writes both answers for every order
    outcome     late (1) or on time (0): known only after the delivery
    stamp       the name, version and run of the model that answered, in every answer
"""

import argparse
import time
from pathlib import Path

import httpx
import pandas as pd

from orbit.models.delivery.data import LABEL, load_orders
from orbit.models.delivery.split import CUT_DATE
from orbit.serving.delivery_consistency import load_requests
from orbit.serving.delivery_shadow import compare, read_log, report_lines


def exam_requests() -> dict[str, dict]:
    """Step 1: the exam's orders as JSON-ready requests, {order_id: request}, oldest first."""
    found = {}
    for order_id, request in load_requests().items():
        bought = pd.Timestamp(request["purchase_time"])
        if bought < CUT_DATE:
            continue
        found[order_id] = {
            **request,
            "order_id": order_id,  # the real id comes back in the shadow log
            "purchase_time": bought.isoformat(),  # JSON has no time type: text
            "promised_date": request["promised_date"].isoformat(),
        }
    return dict(sorted(found.items(), key=lambda item: item[1]["purchase_time"]))


def main() -> None:
    parser = argparse.ArgumentParser(description="Replay the exam through the service.")
    parser.add_argument("--url", default="http://127.0.0.1:8120")
    parser.add_argument("--log", type=Path, required=True, help="the service's shadow log")
    parser.add_argument("--limit", type=int, default=None, help="send only the first N")
    args = parser.parse_args()

    print("1. The exam's orders, from their raw facts")
    requests = list(exam_requests().values())[: args.limit]
    print(f"   {len(requests):,} orders bought on or after {CUT_DATE.date()}")

    print("2. Replay, one request per order")
    refused, versions = 0, set()
    start = time.perf_counter()
    with httpx.Client(base_url=args.url, timeout=10) as client:  # one connection, kept open
        served = client.get("/model").json()
        if served.get("shadow") is None:
            raise SystemExit("the service has no shadow model: start it with ORBIT_SHADOW_ALIAS")
        for request in requests:
            response = client.post("/predict", json=request)
            if response.status_code != 200:
                refused += 1
                continue
            versions.add(response.json()["model"]["version"])
        after = client.get("/model").json()["shadow"]
    seconds = time.perf_counter() - start
    print(
        f"   sent {len(requests):,} in {seconds:.0f} s ({len(requests) / seconds:.0f} per second);"
        f" not 200: {refused}"
    )
    print(
        f"   answered by version(s) {sorted(versions)} (champion {served['version']}); "
        f"shadow version {after['version']} wrote {after['written']:,} lines, "
        f"failed {after['failed']}"
    )

    print("3. The shadow log against the outcomes")
    outcomes = load_orders().set_index("order_id")[LABEL]
    print("\n".join(report_lines(compare(read_log(args.log), outcomes))))


if __name__ == "__main__":
    main()
