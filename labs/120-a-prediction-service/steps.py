"""Where the time of one request goes inside the service, and where its slowest requests come from.

From 'A prediction service'. Run (from the project folder, ~/orbit), with the shop's database
running and a champion in the registry or its local copy ('Which model is the real one? A
registry'). No service needs to run: everything happens inside this one program.

    uv run python labs/120-a-prediction-service/steps.py

It takes about a minute and a half. It only reads (the model, and the zip map from the database).

What the script does:
    1. Loads what the service loads at start: the champion (load_in_use) and the zip map.
    2. Part 1, the steps of one request. It runs each step that FastAPI and our code do for
       one POST /predict on its own, 2,000 times, and prints the median and the p99:
         a. turn the body (JSON text) into Python dicts and lists (json.loads)
         b. check it against the class Order (Pydantic)
         c. hand a function to a worker thread and get its result back (the thread pool hop;
            our /predict is async def and makes none, but FastAPI makes two for a plain def
            endpoint: one to run it, one to check the answer)
         d. item_rows: one row per item, positions looked up, promised days counted
         e. features_from_items: the training code's step from items to the three inputs
         f. the model: predict_proba of the pipeline
         g. the answer objects (Prediction, with notes and the stamp)
         h. check the answer against Prediction again and turn it into JSON text (FastAPI
            does both before sending)
       and the sum of the steps our /predict makes, to compare with the "app" time that the
       service reports in its Server-Timing header.
    3. Part 2, the slow ones. It runs the whole path (a, b, d to h; no HTTP, no thread)
       10,000 times in a row and notes for each run whether Python's garbage collector ran
       during it. It prints the p50, p99, p99.9 and the slowest, how many collections of
       each generation ran and the longest one, and how many of the 20 slowest runs had a
       collection in them: if the slowest runs are slow for another reason, few will.

Words used below:
    median, p99   the middle value of the sorted times; the value 99 out of 100 stay under
    garbage collector   the part of Python that finds objects nobody can reach any more
                 (for example two objects that point at each other) and frees their memory.
                 It runs by itself every so many new objects, and while it runs, Python
                 does nothing else
    generation   the collector sorts objects by age into three groups (0 young, 1, 2 old).
                 Young ones are checked often and quickly; a collection of generation 2
                 checks every object of the program, which can take milliseconds
    thread pool hop   handing a function to a waiting thread and waiting for its answer
"""

import asyncio
import gc
import json
import statistics
import time
from collections.abc import Callable

import anyio.to_thread
from pydantic import TypeAdapter

from orbit.models.delivery.features import features_from_items, load_zip_positions
from orbit.models.delivery.registry import load_in_use
from orbit.models.delivery.train import late_probability
from orbit.serving.delivery_service import (
    WARM_UP_ORDER,
    Order,
    Prediction,
    item_rows,
    order_features,
    score,
    zip_map,
)

# The body of one request, as a client sends it: 2.5 kg from São Paulo to Recife.
BODY = json.dumps(
    {
        "customer_zip": "50030",
        "purchase_time": "2018-06-02T10:15:00",
        "promised_date": "2018-06-17",
        "items": [{"seller_zip": "01310", "weight_g": 2500}],
    }
)
REPEATS = 2_000  # runs per step in part 1
RUNS = 10_000  # runs of the whole path in part 2


def times_ms(step: Callable[[], object], repeats: int = REPEATS) -> list[float]:
    """Run `step` `repeats` times and return each run's time in ms."""
    out = []
    for _ in range(repeats):
        start = time.perf_counter()  # a clock for short durations, in seconds
        step()
        out.append((time.perf_counter() - start) * 1000)
    return out


def p(values: list[float], share: float) -> float:
    """The nearest-rank percentile (share = 0.99 for p99) of a list of numbers."""
    ordered = sorted(values)
    return ordered[max(1, round(share * len(ordered) + 0.4999999)) - 1]


def hop_ms(repeats: int = REPEATS) -> list[float]:
    """Time the thread pool hop: anyio.to_thread.run_sync of a function that does nothing.

    This is the call FastAPI makes (through Starlette's run_in_threadpool) for a plain def
    endpoint. It needs a running event loop, so it runs inside asyncio.run().
    """

    async def measure() -> list[float]:
        out = []
        await anyio.to_thread.run_sync(lambda: None)  # the first hop imports and starts things
        for _ in range(repeats):
            start = time.perf_counter()
            await anyio.to_thread.run_sync(lambda: None)
            out.append((time.perf_counter() - start) * 1000)
        return out

    return asyncio.run(measure())


def part1(in_use, zips) -> None:
    """The steps of one request, each on its own."""
    order = Order.model_validate(json.loads(BODY))
    items = item_rows([order], zips)
    features = order_features([order], zips)
    used = list(in_use.model.feature_names_in_)
    answers, _ = score([order], in_use, zips)
    adapter = TypeAdapter(Prediction)  # what FastAPI uses to check and dump the answer

    def answer_objects() -> None:
        # score() as a whole; it also returns its own timings, and "answer" is step g.
        answer_times.append(score([order], in_use, zips)[1]["answer"])

    answer_times: list[float] = []
    steps = {
        "a. JSON text to dicts (json.loads)": times_ms(lambda: json.loads(BODY)),
        "b. check against Order (Pydantic)": times_ms(
            lambda: Order.model_validate(json.loads(BODY))
        ),
        "c. one thread pool hop": hop_ms(),
        "d. item_rows (positions, promised days)": times_ms(lambda: item_rows([order], zips)),
        "e. features_from_items (training code)": times_ms(
            lambda: features_from_items(items).reindex(range(1))
        ),
        "f. the model (predict_proba)": times_ms(
            lambda: late_probability(in_use.model, features, used)
        ),
        "h. check the answer again, to JSON text": times_ms(
            lambda: json.dumps(
                adapter.dump_python(adapter.validate_python(answers[0]), mode="json")
            )
        ),
    }
    whole = times_ms(answer_objects)
    steps["g. the answer objects (notes, stamp)"] = answer_times
    print(f"part 1: the steps of one request, each run {REPEATS:,} times (ms)")
    print(f"  {'step':<46}{'median':>8}{'p99':>8}")
    total = 0.0
    for name in sorted(steps):
        values = steps[name]
        median = statistics.median(values)
        # The sum is what one POST /predict costs in our service: b (which includes a), and
        # d to h. c is not in it: /predict is async def and makes no hop; a plain def
        # endpoint would add two hops (one to run it, one to check its answer).
        if not name.startswith(("a.", "c.")):
            total += median
        p99 = f"{p(values, 0.99):8.3f}" if len(values) > 1 else f"{'':>8}"
        print(f"  {name:<46}{median:8.3f}{p99}")
    print(f"  sum of b and d to h (b includes a; no hop for async def): {total:.3f} ms")
    print(f"  score() as a whole: median {statistics.median(whole):.3f} ms")


def whole_path(in_use, zips, adapter: TypeAdapter) -> None:
    """One request without HTTP: body to Order, score, answer to JSON."""
    order = Order.model_validate(json.loads(BODY))
    answers, _ = score([order], in_use, zips)
    json.dumps(adapter.dump_python(adapter.validate_python(answers[0]), mode="json"))


def part2(in_use, zips) -> None:
    """RUNS runs of the whole path; did the slowest ones meet the garbage collector?"""
    adapter = TypeAdapter(Prediction)
    collected: list[tuple[int, float, float]] = []  # (generation, start, end) of collections
    began: dict[str, float] = {}

    def callback(phase: str, info: dict) -> None:
        """Called by Python at the start and at the end of every collection."""
        if phase == "start":
            began["t"] = time.perf_counter()
        else:
            collected.append((info["generation"], began["t"], time.perf_counter()))

    gc.callbacks.append(callback)
    runs = []  # (start, end) of each run
    for _ in range(RUNS):
        start = time.perf_counter()
        whole_path(in_use, zips, adapter)
        runs.append((start, time.perf_counter()))
    gc.callbacks.remove(callback)
    durations = [(end - start) * 1000 for start, end in runs]
    slowest = sorted(range(RUNS), key=lambda i: durations[i], reverse=True)[:20]

    def collections_in(i: int) -> list[int]:
        """The generations of the collections that ran during run i."""
        start, end = runs[i]
        return [g for g, s, e in collected if s >= start and e <= end]

    counts = {g: sum(1 for c in collected if c[0] == g) for g in (0, 1, 2)}
    longest = max(((e - s) * 1000 for _, s, e in collected), default=0.0)
    met = sum(bool(collections_in(i)) for i in slowest)
    print(
        f"  p50 {p(durations, 0.5):.2f}  p99 {p(durations, 0.99):.2f}  "
        f"p99.9 {p(durations, 0.999):.2f}  max {max(durations):.2f}"
    )
    print(
        f"  collections by generation {counts}, the longest {longest:.2f} ms; "
        f"{met} of the 20 slowest runs had a collection in them"
    )
    print("  the 5 slowest: " + ", ".join(f"{durations[i]:.2f}" for i in slowest[:5]))


def main() -> None:
    """Load what the service loads, then run both parts."""
    in_use = load_in_use()
    zips = zip_map(load_zip_positions())
    print(f"model {in_use.name} version {in_use.version} from the {in_use.source}")
    score([WARM_UP_ORDER], in_use, zips)  # the warm-up, as the service does at start
    part1(in_use, zips)
    print(f"part 2: the whole path {RUNS:,} times in a row, without HTTP (ms)", flush=True)
    part2(in_use, zips)


if __name__ == "__main__":
    main()
