"""The first request after a start: how slow, why, and what the warm-up changes.

From 'A prediction service'. Run (from the project folder, ~/orbit), with the shop's database
running and a champion in the registry or its local copy ('Which model is the real one? A
registry'):

    uv run python labs/120-a-prediction-service/cold_start.py

It takes about half a minute. It starts the service six times in fresh Python programs, on
port 8122 (another one: --port 8200), three times without the warm-up and three times with it,
and stops each one again. Nothing is written anywhere.

What the script does:
    1. For each start, a new Python program (a "child") is started, so that nothing is
       imported or prepared yet, as after a real restart. The child:
         a. notes the time, imports the service, and starts uvicorn inside itself, with
            create_app(warm_up=False) or create_app(warm_up=True);
         b. waits until the service is ready, and notes how long the start took (imports,
            the model from the registry or its local copy, the zip map from the database,
            and the warm-up if any);
         c. sends GET /health once, then the same order to POST /predict three times, and
            notes for each the client's time, the service's own times (Server-Timing) and
            how many Python modules were imported while the request ran.
    2. The parent prints one line per start, then the medians.

Words used below:
    cold start   the first requests after a program starts, which pay for work done only
                 once: importing code, preparing caches, starting threads
    warm-up      sending one made-up request before real users come, so that this once-only
                 work is done by then
    module       one Python file of a library; Python imports some only when first needed
    child        a program started by another program (the parent)
"""

import argparse
import json
import statistics
import subprocess
import sys
import time

# The order every request sends: 2.5 kg from São Paulo to Recife, promised in 15 days.
ORDER = {
    "customer_zip": "50030",
    "purchase_time": "2018-06-02T10:15:00",
    "promised_date": "2018-06-17",
    "items": [{"seller_zip": "01310", "weight_g": 2500}],
}


def child(port: int, warm_up: bool) -> None:
    """One fresh start: run the service inside this program and time its first requests.

    Prints one line of JSON for the parent: the start time and, per request, the client's
    time in ms, the service's Server-Timing and the number of newly imported modules.
    """
    started = time.perf_counter()  # before anything of the service is imported
    import http.client
    import threading

    import uvicorn

    from orbit.serving.delivery_service import create_app

    config = uvicorn.Config(create_app(warm_up=warm_up), port=port, log_level="warning")
    server = uvicorn.Server(config)
    # server.run() blocks while the service runs, so it gets a thread of its own; daemon=True:
    # the thread does not keep the program alive at the end.
    threading.Thread(target=server.run, daemon=True).start()
    while not server.started:  # set by uvicorn once the lifespan is done and the port open
        time.sleep(0.005)
    ready_s = time.perf_counter() - started
    # http.client: Python's own small HTTP client, so that the client adds little time.
    connection = http.client.HTTPConnection("127.0.0.1", port)
    body = json.dumps(ORDER)
    requests = []
    for path in ["/health", "/predict", "/predict", "/predict"]:
        before = set(sys.modules)  # every module imported so far
        start = time.perf_counter()
        if path == "/health":
            connection.request("GET", path)
        else:
            connection.request("POST", path, body, {"Content-Type": "application/json"})
        response = connection.getresponse()
        response.read()
        requests.append(
            {
                "path": path,
                "ms": (time.perf_counter() - start) * 1000,
                "timing": response.getheader("server-timing"),
                "new_modules": len(set(sys.modules) - before),
            }
        )
    server.should_exit = True  # ask uvicorn to stop
    print(json.dumps({"warm_up": warm_up, "ready_s": ready_s, "requests": requests}))


def app_ms(timing: str | None) -> float:
    """The "app" part of a Server-Timing header, in ms (everything inside the service)."""
    for part in (timing or "").split(","):
        name, _, duration = part.strip().partition(";dur=")
        if name == "app":
            return float(duration)
    return float("nan")


def main() -> None:
    """Start the service six times (three without the warm-up, three with), print the times."""
    parser = argparse.ArgumentParser(description="Time the first requests after a start.")
    parser.add_argument("--port", type=int, default=8122)
    parser.add_argument("--starts", type=int, default=3, help="starts per way")
    parser.add_argument("--child", choices=["cold", "warm"], help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.child:  # this program is a child: do one start and stop
        child(args.port, warm_up=args.child == "warm")
        return
    results: dict[str, list[dict]] = {"cold": [], "warm": []}
    for _ in range(args.starts):
        for way in ("cold", "warm"):
            # sys.executable: the same Python; the child runs this same file with --child.
            out = subprocess.run(
                [sys.executable, __file__, "--child", way, "--port", str(args.port)],
                capture_output=True,
                text=True,
                check=True,
            )
            result = json.loads(out.stdout.strip().splitlines()[-1])
            results[way].append(result)
            first, second = result["requests"][1], result["requests"][2]
            print(
                f"{'without' if way == 'cold' else 'with':>7} warm-up: ready in "
                f"{result['ready_s']:.2f} s; first /predict {first['ms']:6.2f} ms "
                f"(inside {app_ms(first['timing']):6.2f}, +{first['new_modules']} modules), "
                f"second {second['ms']:5.2f} ms (inside {app_ms(second['timing']):5.2f})"
            )
            print(f"         first: {first['timing']}")
    print("medians:")
    for way, runs in results.items():
        firsts = [r["requests"][1]["ms"] for r in runs]
        seconds = [r["requests"][2]["ms"] for r in runs]
        ready = [r["ready_s"] for r in runs]
        print(
            f"  {'without' if way == 'cold' else 'with'} warm-up: ready in "
            f"{statistics.median(ready):.2f} s, first /predict {statistics.median(firsts):.2f} ms, "
            f"second {statistics.median(seconds):.2f} ms"
        )


if __name__ == "__main__":
    main()
