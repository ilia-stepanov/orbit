"""What a nightly batch run costs: time, CPU time and memory, for three sizes of the shop.

From 'Online or batch?'. Run it from the project folder (~/orbit). The size "night" WRITES the
night's predictions into the table ml.late_delivery_predictions of the database it connects to
(as `python -m orbit.models.delivery.batch` does); to remove it afterwards, in psql:
DROP SCHEMA ml CASCADE; The other two sizes only read.

    uv run python labs/122-online-or-batch/nightly_cost.py              # about 1 minute
    uv run python labs/122-online-or-batch/nightly_cost.py --repeats 1

Settings (all optional): --day 2018-06-01 (the night), --repeats 3, --sizes night,all,ten,
--one-thread (start the children with OPENBLAS_NUM_THREADS=1 and OMP_NUM_THREADS=1: the math
libraries then use one thread instead of one per processor core; see the page, theory part 3).

What the script does:
    1. Runs every size in a FRESH Python program (a child process), as cron would start the
       job, so that each one's memory peak is its own and the start of Python and the imports
       are part of the cost. Three sizes:
           night   the orders open at the end of --day (the real nightly job): load the
                   champion, one query, features, model, write the table
           all     every delivered order of the shop's history (96,470), with the training
                   query itself: what a backfill of all predictions would cost
           ten     the same orders ten times over, in memory (964,700 orders with new ids):
                   what a shop ten times bigger would cost, without the database
    2. Inside the child, every step is timed with two clocks, the wall clock and the CPU time,
       and the memory peak is read at the end (getrusage's ru_maxrss).
    3. The parent prints, per size, the medians of --repeats runs: the whole run from start to
       end, each step, the predictions per second of the scoring steps, the CPU time per 1,000
       predictions, and the memory peak.

Words used below:
    batch inference   predictions for many orders at once, ahead of time, stored for later
    child process     a separate program started by this one; it has its own memory
    wall time         how long we waited, by the clock on the wall
    CPU time          how long the processor worked for the program (time.process_time)
    OpenBLAS          the library that does NumPy's and SciPy's matrix math; by default it starts
                      one helper thread per processor core (64 here) when it is imported
    ru_maxrss         the largest memory the process ever held, from the operating system
                      (getrusage), in kB on Linux; here shown in MB (1 MB = 1,024 kB)
    vectorized        working on whole columns at once (pandas, NumPy), not row by row
"""

import argparse
import json
import os
import resource
import subprocess
import sys
import time
from datetime import date


def child(size: str, day: date) -> None:
    """One run of one size, in this fresh program. Prints one line of JSON for the parent."""
    steps: dict[str, dict[str, float]] = {}
    started_cpu = time.process_time()

    def timed(name: str, work):
        """Run work(), note its wall time and CPU time under `name`, return its result."""
        wall, cpu = time.perf_counter(), time.process_time()
        result = work()
        steps[name] = {"wall": time.perf_counter() - wall, "cpu": time.process_time() - cpu}
        return result

    # The imports count too: a nightly job starts a fresh Python every night.
    wall, cpu = time.perf_counter(), time.process_time()
    import pandas as pd

    from orbit.data.shop_db import connect
    from orbit.models.delivery import batch
    from orbit.models.delivery.features import ITEM_ROWS_SQL, features_from_items
    from orbit.models.delivery.registry import load_in_use
    from orbit.models.delivery.train import late_probability

    steps["imports"] = {"wall": time.perf_counter() - wall, "cpu": time.process_time() - cpu}

    def all_items(conn) -> pd.DataFrame:
        """Every item of every delivered order: the training query, as load_features reads it."""
        cursor = conn.execute(ITEM_ROWS_SQL)
        items = pd.DataFrame(cursor.fetchall(), columns=[c.name for c in cursor.description])
        numbers = [c for c in items.columns if c != "order_id"]
        items[numbers] = items[numbers].apply(pd.to_numeric)
        return items

    in_use = timed("load model", load_in_use)  # step 1 of the batch job
    with connect(autocommit=True) as conn:
        if size == "night":
            items = timed("query", lambda: batch.load_open_items(day, conn))
        else:
            items = timed("query", lambda: all_items(conn))
        if size == "ten":  # ten copies of every order, each copy with its own order id
            items = timed(
                "copy x10",
                lambda: pd.concat(
                    [items.assign(order_id=items["order_id"] + f"-{k}") for k in range(10)],
                    ignore_index=True,
                ),
            )
        # The two steps of batch.score(), timed one by one.
        features = timed("features", lambda: features_from_items(items))
        used = list(in_use.model.feature_names_in_)
        probabilities = timed("model", lambda: late_probability(in_use.model, features, used))
        if size == "night":
            features["late_probability"] = probabilities
            rows = batch.rows_for_table(
                features, day, in_use.stamp(), pd.Timestamp.now(tz=batch.SHOP_TIME)
            )
            timed("write", lambda: batch.write_predictions(conn, rows, day))
    print(
        json.dumps(
            {
                "orders": len(features),
                "items": len(items),
                "steps": steps,
                "cpu_total": time.process_time() - started_cpu,
                "peak_mb": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024,
            }
        )
    )


def median(values: list[float]) -> float:
    """The middle value of a few runs."""
    values = sorted(values)
    middle = len(values) // 2
    return values[middle] if len(values) % 2 else (values[middle - 1] + values[middle]) / 2


def main() -> None:
    """Start the children, collect their JSON lines, print the medians."""
    parser = argparse.ArgumentParser(description="The cost of a nightly batch run.")
    parser.add_argument("--day", type=date.fromisoformat, default=date(2018, 6, 1))
    parser.add_argument("--repeats", type=int, default=3)
    parser.add_argument("--sizes", default="night,all,ten")
    parser.add_argument("--one-thread", action="store_true", help="one thread for the math")
    parser.add_argument("--child", help=argparse.SUPPRESS)  # set when this program is a child
    args = parser.parse_args()
    if args.child:
        child(args.child, args.day)
        return
    env = dict(os.environ)  # the children get this program's environment...
    if args.one_thread:  # ...with one thread for OpenBLAS and for OpenMP (scikit-learn's)
        env.update(OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="1")
    for size in args.sizes.split(","):
        runs = []
        for _ in range(args.repeats):
            start = time.perf_counter()
            out = subprocess.run(
                [sys.executable, __file__, "--child", size, "--day", args.day.isoformat()],
                capture_output=True,
                text=True,
                check=True,
                env=env,
            )
            result = json.loads(out.stdout.strip().splitlines()[-1])
            result["whole"] = time.perf_counter() - start  # Python start to end, as cron sees it
            runs.append(result)
        n = runs[0]["orders"]
        scoring = [r["steps"]["features"]["cpu"] + r["steps"]["model"]["cpu"] for r in runs]
        scoring_wall = [r["steps"]["features"]["wall"] + r["steps"]["model"]["wall"] for r in runs]
        print(f"{size}: {n:,} orders ({runs[0]['items']:,} items), medians of {len(runs)} runs")
        print(
            f"  whole run {median([r['whole'] for r in runs]):.2f} s "
            f"(CPU {median([r['cpu_total'] for r in runs]):.2f} s), "
            f"memory peak {median([r['peak_mb'] for r in runs]):.0f} MB"
        )
        print(
            "  steps (s): "
            + ", ".join(
                f"{name} {median([r['steps'][name]['wall'] for r in runs]):.3f}"
                for name in runs[0]["steps"]
            )
        )
        print(
            "  CPU (s):   "
            + ", ".join(
                f"{name} {median([r['steps'][name]['cpu'] for r in runs]):.3f}"
                for name in runs[0]["steps"]
            )
        )
        print(
            f"  scoring (features + model): {n / median(scoring_wall):,.0f} per s, "
            f"CPU {median(scoring) / n * 1_000_000:.1f} ms per 1,000"
        )


if __name__ == "__main__":
    main()
