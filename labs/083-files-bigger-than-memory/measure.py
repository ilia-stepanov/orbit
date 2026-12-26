"""Measure the peak memory and the time of each way to read the month of taxi rides.

Iteration 'Files bigger than memory'. Run from the project folder (~/orbit), after
`uv run python -m orbit.pipelines.rides_stream make-csv`:

    uv run python labs/083-files-bigger-than-memory/measure.py            # every way
    uv run python labs/083-files-bigger-than-memory/measure.py csv_stream # one way
    uv run python labs/083-files-bigger-than-memory/measure.py --one pandas_parquet  # inside

What the script does:
    1. For each way (the WAYS table below) it starts a FRESH Python process several times
       (`--one WAY`), because peak memory only grows during a process: two ways measured in
       the same process would mix up their peaks.
    2. Inside that process, the way reads the month and computes the same small answer
       (trips, the sum of fares, sometimes more), then prints one line of JSON (a text format
       for data, {"key": value}) with its peak memory (VmHWM from /proc/self/status) and its
       time (time.perf_counter around the work; starting Python and importing are left out).
    3. The parent prints and saves the median of the runs: the middle value after sorting, so
       one slow run (other programs share this server) does not move it.

Words used below:
    VmHWM       "high water mark": the most memory (resident set: memory pages really in RAM)
                the process has held at any moment; Linux writes it into /proc/self/status.
    baseline    the memory of Python with the libraries imported, before reading any data.
    chunk       a piece of the file read at once (pandas chunksize, pyarrow batch_size).
"""

import importlib
import json
import os
import statistics
import subprocess
import sys
import time
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT / "src"))

PARQUET = PROJECT / "data" / "raw" / "taxi" / "yellow_tripdata_2019-01.parquet"
CSV = PROJECT / "data" / "raw" / "taxi" / "yellow_tripdata_2019-01.csv"
FOUR = ["tpep_pickup_datetime", "PULocationID", "fare_amount", "total_amount"]


def vm_hwm_mb() -> float:
    """Peak memory of this process so far, in MB."""
    with open("/proc/self/status", encoding="ascii") as status:
        for line in status:
            if line.startswith("VmHWM:"):
                return int(line.split()[1]) / 1024
    raise RuntimeError("no VmHWM")


# ---------------------------------------------------------------------------- the ways
# Each function reads the month its own way and returns a small answer to print.


def pandas_parquet():
    """Load the whole Parquet month into one pandas DataFrame (a table in memory)."""
    import pandas as pd

    df = pd.read_parquet(PARQUET)
    return {"trips": len(df), "fare": round(df["fare_amount"].sum(), 2)}


def pandas_parquet_four():
    """The same, with only the four columns the answer needs."""
    import pandas as pd

    df = pd.read_parquet(PARQUET, columns=FOUR)
    return {"trips": len(df), "fare": round(df["fare_amount"].sum(), 2)}


def pandas_csv():
    """Load the whole CSV month into one DataFrame."""
    import pandas as pd

    df = pd.read_csv(CSV)
    return {"trips": len(df), "fare": round(df["fare_amount"].sum(), 2)}


def pandas_csv_sort():
    """Load the whole CSV month and sort it by pickup time, all in memory."""
    import pandas as pd

    df = pd.read_csv(CSV).sort_values("tpep_pickup_datetime", kind="stable")
    return {"trips": len(df), "first": df["tpep_pickup_datetime"].iloc[0]}


def arrow_batches():
    """pyarrow's iter_batches over the Parquet file, all 19 columns, default settings."""
    import pyarrow.compute as pc
    import pyarrow.parquet as pq

    trips, fare = 0, 0.0
    for batch in pq.ParquetFile(PARQUET).iter_batches(batch_size=100_000):
        trips += batch.num_rows
        fare += pc.sum(batch.column("fare_amount")).as_py()
    return {"trips": trips, "fare": round(fare, 2)}


def arrow_batches_four():
    """The same with only the four columns the answer needs."""
    import pyarrow.compute as pc
    import pyarrow.parquet as pq

    trips, fare = 0, 0.0
    for batch in pq.ParquetFile(PARQUET).iter_batches(batch_size=100_000, columns=FOUR):
        trips += batch.num_rows
        fare += pc.sum(batch.column("fare_amount")).as_py()
    return {"trips": trips, "fare": round(fare, 2)}


def arrow_batches_tuned():
    """All 19 columns again, with three settings changed: pre_buffer=False (do not fetch the
    whole block of compressed data ahead), buffer_size=1 MB (read the file in 1 MB pieces),
    smaller batches, and the system's memory allocator instead of pyarrow's default one
    (mimalloc), which keeps freed memory for reuse. The allocator is chosen by the variable
    ARROW_DEFAULT_MEMORY_POOL=system, which one() sets before pyarrow is imported (choosing it
    later, with pa.set_memory_pool, did not change the reader's peak in our runs)."""
    import pyarrow.compute as pc
    import pyarrow.parquet as pq

    trips, fare = 0, 0.0
    source = pq.ParquetFile(PARQUET, pre_buffer=False, buffer_size=1 << 20)
    for batch in source.iter_batches(batch_size=10_000):
        trips += batch.num_rows
        fare += pc.sum(batch.column("fare_amount")).as_py()
    return {"trips": trips, "fare": round(fare, 2)}


def pandas_chunks():
    """pandas read_csv with chunksize: a DataFrame of 100,000 rows at a time, with the same
    rules as the job (a pickup in January 2019, no negative fare or total, drop-off not
    before pickup), the totals and the pickups per zone."""
    import pandas as pd

    trips, fare_cents, zones = 0, 0, pd.Series(dtype="int64")
    for chunk in pd.read_csv(CSV, chunksize=100_000, usecols=[*FOUR, "tpep_dropoff_datetime"]):
        good = chunk[
            chunk["tpep_pickup_datetime"].str.startswith("2019-01")
            & (chunk["fare_amount"] >= 0)
            & (chunk["total_amount"] >= 0)
            & (chunk["tpep_dropoff_datetime"] >= chunk["tpep_pickup_datetime"])
        ]
        trips += len(good)
        fare_cents += int((good["fare_amount"] * 100).round().sum())
        zones = zones.add(good["PULocationID"].value_counts(), fill_value=0)
    return {"trips": trips, "fare": fare_cents / 100, "top": int(zones.idxmax())}


def csv_stream():
    """Our streaming summary: csv module, one row at a time (rides_stream.summarize)."""
    from orbit.pipelines import rides_stream

    s = rides_stream.summarize(CSV)
    return {"trips": s.trips, "fare": s.fare_cents / 100, "rejected": s.rows_rejected}


def job(run_size=100_000):
    """The whole job (rides_stream.run): check, summarize, external sort, moving average.
    It writes into a temporary lake inside data/tmp, so the real lake is not touched."""
    import shutil
    import tempfile

    from orbit.pipelines import rides_stream

    lake = Path(tempfile.mkdtemp(prefix="lake_", dir=rides_stream.TMP))
    try:
        r = rides_stream.run(CSV, lake=lake, run_size=run_size)
    finally:
        shutil.rmtree(lake, ignore_errors=True)
    return {"trips": r.rows_good, "fare": r.fare_cents / 100, "runs": r.runs}


def job_small_runs():
    """The job with runs of 20,000 rows: less memory, more run files."""
    return job(20_000)


def job_big_runs():
    """The job with runs of 500,000 rows: more memory, fewer run files."""
    return job(500_000)


def python_sort():
    """The whole CSV month as Python lists, sorted in memory with sorted(): what the external
    sort avoids."""
    import csv

    with open(CSV, newline="", encoding="utf-8") as file:
        reader = csv.reader(file)
        next(reader)
        rows = sorted(reader, key=lambda row: row[1])
    return {"trips": len(rows), "first": rows[0][1]}


def list_sum():
    """The sum of all fares, from a LIST of 7.7 million floats built first."""
    import csv

    with open(CSV, newline="", encoding="utf-8") as file:
        reader = csv.reader(file)
        next(reader)
        fares = [float(row[10]) for row in reader]  # square brackets: a list
    return {"fare": round(sum(fares), 2)}


def gen_sum():
    """The same sum from a GENERATOR expression: one float at a time."""
    import csv

    with open(CSV, newline="", encoding="utf-8") as file:
        reader = csv.reader(file)
        next(reader)
        fare = sum(float(row[10]) for row in reader)  # round brackets: a generator
    return {"fare": round(fare, 2)}


# name -> (function, how many runs)
WAYS = {
    "pandas_parquet": (pandas_parquet, 5),
    "pandas_parquet_four": (pandas_parquet_four, 5),
    "pandas_csv": (pandas_csv, 5),
    "pandas_csv_sort": (pandas_csv_sort, 3),
    "arrow_batches": (arrow_batches, 5),
    "arrow_batches_four": (arrow_batches_four, 5),
    "arrow_batches_tuned": (arrow_batches_tuned, 5),
    "pandas_chunks": (pandas_chunks, 3),
    "csv_stream": (csv_stream, 3),
    "job": (job, 3),
    "job_small_runs": (job_small_runs, 1),
    "job_big_runs": (job_big_runs, 1),
    "python_sort": (python_sort, 1),
    "list_sum": (list_sum, 3),
    "gen_sum": (gen_sum, 3),
}
# The modules each kind of way imports before the baseline is read.
IMPORTS = {
    "pandas": ["pandas"],
    "pyarrow": ["pyarrow.parquet", "pyarrow.compute"],
    "ours": ["orbit.pipelines.rides_stream"],
}


def one(name: str) -> None:
    """Inside a fresh process: run one way once and print its numbers as JSON."""
    func = WAYS[name][0]
    if name.endswith("_tuned"):  # must happen before pyarrow is imported
        os.environ["ARROW_DEFAULT_MEMORY_POOL"] = "system"
    # Import first, so that the baseline (Python plus the library) is known.
    for module in IMPORTS["pandas" if name.startswith("pandas") else
                          "pyarrow" if name.startswith("arrow") else "ours"]:  # fmt: skip
        importlib.import_module(module)
    baseline = vm_hwm_mb()
    start = time.perf_counter()
    answer = func()
    seconds = time.perf_counter() - start
    print(json.dumps({"way": name, "baseline_mb": baseline, "peak_mb": vm_hwm_mb(),
                      "seconds": seconds, "answer": answer}, default=str))  # fmt: skip


def measure(names: list[str]) -> None:
    """Run each way in fresh processes, print the medians, append them to runs.jsonl."""
    out = Path(__file__).with_name("runs.jsonl")
    for name in names:
        results = []
        for _ in range(WAYS[name][1]):
            done = subprocess.run(
                [sys.executable, __file__, "--one", name],
                capture_output=True, text=True, check=True, cwd=PROJECT,
            )  # fmt: skip
            results.append(json.loads(done.stdout.strip().splitlines()[-1]))
        peaks = [r["peak_mb"] for r in results]
        times = [r["seconds"] for r in results]
        row = {
            "way": name,
            "runs": len(results),
            "baseline_mb": round(statistics.median(r["baseline_mb"] for r in results)),
            "peak_mb": round(statistics.median(r["peak_mb"] for r in results)),
            "peak_range_mb": [round(min(peaks)), round(max(peaks))],
            "seconds": round(statistics.median(r["seconds"] for r in results), 2),
            "seconds_range": [round(min(times), 2), round(max(times), 2)],
            "answer": results[0]["answer"],
        }
        print(json.dumps(row), flush=True)
        with open(out, "a", encoding="utf-8") as file:
            file.write(json.dumps(row) + "\n")


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--one":
        one(sys.argv[2])
    else:
        measure(sys.argv[1:] or list(WAYS))
