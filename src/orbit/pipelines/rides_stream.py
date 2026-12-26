"""Orbit's rides: process a month of taxi trips that does not fit into the memory we allow.

Iteration 'Files bigger than memory' builds this module. Real yellow-taxi trips of New York
City (January 2019, 7,696,617 trips, from the NYC Taxi and Limousine Commission) stand in for
the rides of Orbit's new taxi service. How to run it, from the project folder (~/orbit):

    # 1. Once: write the month as a plain CSV file next to the Parquet file it came in
    #    (data/raw/taxi/yellow_tripdata_2019-01.csv, 702,894,041 bytes of text).
    uv run python -m orbit.pipelines.rides_stream make-csv

    # 2. The job: read the CSV piece by piece, check every ride, compute the month's totals,
    #    the busiest pickup zones and a moving average of trips per hour, and write the good
    #    rides sorted by pickup time into the lake, never holding the month in memory.
    uv run python -m orbit.pipelines.rides_stream run data/raw/taxi/yellow_tripdata_2019-01.csv

    # 3. The lake's month as Parquet, for the reports in DuckDB ('Row store or column store?'):
    #    either add --parquet to step 2, or turn the CSV file already in the lake into Parquet.
    uv run python -m orbit.pipelines.rides_stream to-parquet

Other code of Orbit uses it like this:

    from orbit.pipelines import rides_stream
    result = rides_stream.run(Path("data/raw/taxi/yellow_tripdata_2019-01.csv"))
    print(result.rows_good, result.total_cents, result.top_zones[:3], result.peak_mb)

What a run does (the function run() below), as a chain of generators, each of which hands
on one row at a time:
    1. read_rows(): read the CSV file one line at a time (csv.reader), and check its header.
    2. check_ride(): check every ride against the rules (a pickup time in the file's month, no
       negative fare, numbers that are numbers, ...). A ride that breaks a rule goes to the
       rejected file with its reasons; the run goes on.
    3. Summary.add(): every good ride adds to the running totals (trips, money), to the count
       of pickups per zone (for the top ten), and to two counts of suspicious rides that are
       kept (zero distance, out of time order).
    4. external_sort(): the good rides are cut into runs of run_size rows; each run is sorted
       in memory by pickup time and written to a temporary file. Then heapq.merge() reads all
       runs at once, one row from each, and hands out the rides in pickup-time order.
    5. hourly_counts() and MovingAverage: the time-ordered stream is counted per hour, and a
       window of the last 24 hours gives the moving average of trips per hour.
    6. The ordered rides go into data/lake/rides/rides_YYYY-MM.csv, the rejected ones into
       data/lake/rides_rejected/rides_rejected_YYYY-MM.csv. Both are written into a temporary
       folder first and moved into the lake only when the whole run has worked, so a run that
       stops leaves nothing half-written in the lake (as in 'A small pipeline: read, check,
       write'); the month's file is replaced, never added to.
    7. One log line with the counts, the seconds and the peak memory of the process.
    8. With --parquet ('Row store or column store?'): the lake's CSV file of the month is
       turned into data/lake/rides/month=YYYY-MM/rides.parquet (write_parquet), still sorted
       by pickup time, in row groups of 250,000 rides, written atomically. The reports of
       orbit.pipelines.reports read that file with DuckDB. A month already in the lake as
       CSV can be turned into Parquet alone, without running the job again: `to-parquet`.

Where things live:
    data/raw/taxi/yellow_tripdata_2019-01.parquet   the month as it came (never changed)
    data/raw/taxi/yellow_tripdata_2019-01.csv       the same month as CSV (make-csv)
    data/raw/taxi/taxi_zone_lookup.csv              zone number -> borough and zone name
    data/lake/rides/rides_2019-01.csv               the good rides, sorted by pickup time
    data/lake/rides_rejected/rides_rejected_2019-01.csv   the rejected rides, with reasons
    data/lake/rides/month=2019-01/rides.parquet     the good rides as Parquet (run --parquet
                                                    or to-parquet), sorted by pickup time
    data/tmp/                                       the sorted runs while a run works
    data/logs/rides_stream.log                      the log of every run

Words used below:
    generator      a function with "yield" in it: calling it does not run it, it hands back an
                   object that produces one value each time the next one is asked for, and
                   pauses in between. Nothing is computed before it is needed (lazy).
    iterator       anything that hands out values one at a time with next(); a generator is
                   one, an open file is one (one line at a time), csv.reader is one.
    streaming      processing data while it flows past, one piece at a time, keeping only a
                   small summary, instead of loading all of it first.
    chunk / run    a piece of the data that does fit in memory; a sorted run is a chunk that
                   was sorted and written to its own file.
    external sort  sorting data bigger than memory: sort chunks one at a time into runs on
                   disk, then merge the runs.
    heapq.merge    Python's merge of streams that are each already sorted: it keeps the front
                   row of every stream in a heap (a small structure that always knows its
                   smallest item) and hands out the smallest, again and again.
    deque          a list that is fast at both ends; with maxlen it forgets its oldest item
                   when a new one comes in: the right tool for "the last 24 hours".
    peak memory    the most memory the process held at any moment (VmHWM, "high water mark",
                   read from Linux's file /proc/self/status).
    cents          money as a whole number of cents (9.95 dollars = 995 cents), so that adding
                   7.7 million amounts is exact.
    row group      a block of rows inside a Parquet file, stored column by column, with the
                   smallest and largest value of every column noted in the file's footer
                   ('Inside a Parquet file'); a reader can skip a whole block from those notes.
"""

import argparse
import csv
import heapq
import logging
import math
import re
import resource
import shutil
import sys
import tempfile
import time
from collections import Counter, deque
from collections.abc import Callable, Iterable, Iterator
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from pathlib import Path

from orbit.pipelines import idempotent  # the atomic write ('Idempotency: safe to run twice')
from orbit.pipelines.orders_pipeline import PipelineError, check_file, setup_logging

# The project folder (~/orbit): this file is src/orbit/pipelines/rides_stream.py.
PROJECT = Path(__file__).resolve().parents[3]
RAW_TAXI = PROJECT / "data" / "raw" / "taxi"  # the files as they were downloaded
PARQUET_FILE = RAW_TAXI / "yellow_tripdata_2019-01.parquet"  # the month as it came
CSV_FILE = RAW_TAXI / "yellow_tripdata_2019-01.csv"  # the same month as CSV (make-csv)
ZONES_FILE = RAW_TAXI / "taxi_zone_lookup.csv"  # zone number -> name
LAKE = PROJECT / "data" / "lake"  # where the pipelines write, one folder per dataset
TMP = PROJECT / "data" / "tmp"  # sorted runs live here while a run works
LOGS = PROJECT / "data" / "logs"

# The 19 columns of a trip record, in the order of the file. "tpep" is the taximeter system;
# PU / DO mean pickup / drop-off; a LocationID is one of the city's 263 taxi zones (plus 264
# "Unknown" and 265 "Outside of NYC"); amounts are in US dollars.
COLUMNS = (
    "VendorID",
    "tpep_pickup_datetime",
    "tpep_dropoff_datetime",
    "passenger_count",
    "trip_distance",
    "RatecodeID",
    "store_and_fwd_flag",
    "PULocationID",
    "DOLocationID",
    "payment_type",
    "fare_amount",
    "extra",
    "mta_tax",
    "tip_amount",
    "tolls_amount",
    "improvement_surcharge",
    "total_amount",
    "congestion_surcharge",
    "airport_fee",
)
# Where the columns we use sit in a row (a row is a list of 19 texts).
PICKUP = COLUMNS.index("tpep_pickup_datetime")
DROPOFF = COLUMNS.index("tpep_dropoff_datetime")
DISTANCE = COLUMNS.index("trip_distance")
ZONE = COLUMNS.index("PULocationID")
FARE = COLUMNS.index("fare_amount")
TOTAL = COLUMNS.index("total_amount")

REJECTED_COLUMNS = ("source_file", "line", "reasons", *COLUMNS)
MAX_REJECTED_SHARE = 0.10  # more rejected rows than this: the file itself is wrong
RUN_SIZE = 100_000  # rows per sorted run: about 70 MB of Python lists (721 bytes a row)
WINDOW_HOURS = 24  # the moving average looks at the last 24 hours
TOP = 10  # how many zones the top list keeps
# Rides per row group of the lake's Parquet file. January has about 248,000 rides a day, so
# one group holds about one day: a question about one day reads one or two groups, and the 31
# groups of a month can be read by many threads at once. (The downloaded file has ONE group of
# 7.7 million rides: no skipping, one thread per column.)
ROW_GROUP_ROWS = 250_000
FILE_NAME = re.compile(r"(\d{4})-(\d{2})\.(csv|parquet)$")  # ..._2019-01.csv -> 2019, 01

log = logging.getLogger("orbit.pipelines.rides_stream")  # written out: see orders_pipeline


# ---------------------------------------------------------------------------------------------
# Memory: how much the process holds.
# ---------------------------------------------------------------------------------------------


def peak_memory_mb() -> float:
    """The most memory this process has held so far, in megabytes (MB, 1,048,576 bytes).

    Reads VmHWM ("high water mark" of the resident set, the memory really in use) from
    /proc/self/status, a file that Linux writes for every process. Where that file does not
    exist, falls back to resource.getrusage(), whose ru_maxrss is in kilobytes on Linux.
    (ru_maxrss survives the moment uv starts Python, so it can show uv's own memory; VmHWM
    starts fresh with the Python process.)
    """
    try:
        with open("/proc/self/status", encoding="ascii") as status:
            for line in status:
                if line.startswith("VmHWM:"):  # "VmHWM:     19852 kB"
                    return int(line.split()[1]) / 1024
    except OSError:
        pass
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024


# ---------------------------------------------------------------------------------------------
# 1. Read: a generator that hands out one row at a time.
# ---------------------------------------------------------------------------------------------


def file_month(path: Path) -> str:
    """The month a file is for, read from its name: ..._2019-01.csv -> "2019-01".

    A file whose name does not say its month cannot be checked ("is this pickup in the right
    month?"), so it stops the run with PipelineError.
    """
    match = FILE_NAME.search(path.name)
    if match is None:
        raise PipelineError(f"{path.name}: the file name does not say its month (..._YYYY-MM.csv)")
    return f"{match.group(1)}-{match.group(2)}"


def read_rows(path: Path) -> Iterator[tuple[int, list[str]]]:
    """Hand out the rows of a trip CSV file one at a time, without reading the whole file.

    In:  the path of a CSV file whose header is COLUMNS.
    Out: a generator of (line number, row) pairs; a row is the list of its texts, such as
         ["1", "2019-01-01 00:46:40", ...]. The header is line 1, so the first row is line 2.
    A missing file raises FileNotFoundError, a wrong header PipelineError, both at the first
    next(): a generator runs nothing until somebody asks for the first value.
    Memory: one line at a time, plus the file's read buffer (8 kB), whatever the file's size.
    """
    with open(path, newline="", encoding="utf-8") as file:  # the with block closes the file
        reader = csv.reader(file)  # an iterator: it reads the next line only when asked
        header = next(reader, None)
        if header is None or tuple(header) != COLUMNS:
            raise PipelineError(f"{path.name}: the header is {header}, expected {list(COLUMNS)}")
        # Hand out one (line number, row) pair at a time, and pause until the next is asked for.
        yield from enumerate(reader, start=2)


def load_zones(path: Path = ZONES_FILE) -> dict[int, str]:
    """Zone number -> "Borough: Zone" from taxi_zone_lookup.csv (265 rows, small: read whole)."""
    with open(path, newline="", encoding="utf-8") as file:
        return {
            int(row["LocationID"]): f"{row['Borough']}: {row['Zone']}"
            for row in csv.DictReader(file)
        }


# ---------------------------------------------------------------------------------------------
# 2. Check: the rules for one ride.
# ---------------------------------------------------------------------------------------------


def to_cents(text: str) -> int:
    """Dollars as text -> whole cents: "9.95" -> 995. Raises ValueError for a text that is not
    a finite number. round() repairs the tiny error of float (9.95 * 100 is 994.9999...)."""
    value = float(text)
    if not math.isfinite(value):  # float() accepts "nan" and "inf", which no amount can be
        raise ValueError(f"not a finite number: {text!r}")
    return round(value * 100)


def check_ride(row: list[str], month: str) -> list[str]:
    """The reasons why a ride must be rejected; an empty list means a good ride.

    In:  a row (19 texts) and the file's month, such as "2019-01".
    Out: reasons such as ["wrong_month"] or ["negative:fare_amount", "negative:total_amount"].
    The rules ask "can this be a real trip of this month?", not "is it unusual?":
        wrong_field_count       the line does not have 19 values
        bad_time                a pickup or drop-off time that is not a time
        wrong_month             a pickup outside the file's month (2008, 2088, December 2018 ...)
        dropoff_before_pickup   the trip ends before it starts
        not_a_number:<column>   a fare, total, distance or zone that is not a number
        negative:<column>       a negative fare or total (in this data, mostly corrections
                                of an earlier charge, not trips)
    A zero distance is NOT a reason: a trip can be cancelled after the meter started. The
    Summary counts those rides instead.
    """
    if len(row) != len(COLUMNS):
        return ["wrong_field_count"]
    reasons = []
    try:
        # fromisoformat reads "2019-01-01 00:46:40" fast (it is written in C).
        pickup = datetime.fromisoformat(row[PICKUP])
        dropoff = datetime.fromisoformat(row[DROPOFF])
    except ValueError:
        reasons.append("bad_time")
    else:
        if row[PICKUP][:7] != month:  # "2019-01-01 00:46:40"[:7] is "2019-01"
            reasons.append("wrong_month")
        if dropoff < pickup:
            reasons.append("dropoff_before_pickup")
    for column, index in (("fare_amount", FARE), ("total_amount", TOTAL)):
        try:
            if to_cents(row[index]) < 0:
                reasons.append(f"negative:{column}")
        except ValueError:
            reasons.append(f"not_a_number:{column}")
    try:
        float(row[DISTANCE])
    except ValueError:
        reasons.append("not_a_number:trip_distance")
    if not row[ZONE].isdigit():
        reasons.append("not_a_number:PULocationID")
    return reasons


# ---------------------------------------------------------------------------------------------
# 3. Summarize while streaming: totals, top ten, suspicious rides.
# ---------------------------------------------------------------------------------------------


@dataclass
class Summary:
    """Running totals of a stream of rides. Its memory does not grow with the number of rides:
    a few numbers, one count per reason and one count per zone (at most 265)."""

    rows_rejected: int = 0  # rows that broke at least one rule
    reasons: Counter = field(default_factory=Counter)  # how often each reason was given
    trips: int = 0  # good rides
    fare_cents: int = 0  # the fares (the meter), in cents
    total_cents: int = 0  # what the riders paid in all (fare, extras, tips, tolls, taxes)
    zones: Counter = field(default_factory=Counter)  # pickups per zone number
    zero_distance: int = 0  # kept, but worth a look
    out_of_order: int = 0  # rides with an earlier pickup than the ride before them in the file
    _last_pickup: str = ""

    def reject(self, problems: list[str]) -> None:
        """Count one rejected row and its reasons."""
        self.rows_rejected += 1
        self.reasons.update(problems)

    def add(self, row: list[str]) -> None:
        """Add one good ride (already checked by check_ride)."""
        self.trips += 1
        self.fare_cents += to_cents(row[FARE])
        self.total_cents += to_cents(row[TOTAL])
        self.zones[int(row[ZONE])] += 1  # Counter: a missing key counts as 0
        if float(row[DISTANCE]) == 0:
            self.zero_distance += 1
        # Times written "YYYY-MM-DD HH:MM:SS" sort as text exactly as they sort as times.
        if row[PICKUP] < self._last_pickup:
            self.out_of_order += 1
        self._last_pickup = row[PICKUP]

    def top_zones(self, names: dict[int, str], k: int = TOP) -> list[tuple[int, str, int]]:
        """The k zones with the most pickups: [(zone number, name, pickups), ...].

        Counter.most_common(k) uses heapq.nlargest inside: it keeps only k candidates while
        it walks through the counts, O(n log k) instead of sorting all n counts.
        """
        return [(zone, names.get(zone, "?"), n) for zone, n in self.zones.most_common(k)]


def good_rides(
    rows: Iterable[tuple[int, list[str]]],
    month: str,
    summary: Summary,
    rejected,
    source_file: str,
) -> Iterator[list[str]]:
    """Hand on the good rides one at a time; reject the others on the way.

    In:  the (line number, row) pairs of read_rows(), the file's month, a Summary to update,
         a csv writer for the rejected rows, the source file's name.
    Out: a generator of good rows. Each good row is added to the summary BEFORE it is handed
         on; each rejected row is written with its line number and reasons, and counted. Nothing is kept: memory stays the same however many rows flow through.
    """
    for line_no, row in rows:
        problems = check_ride(row, month)
        if problems:
            summary.reject(problems)
            rejected.writerow([source_file, line_no, ";".join(problems), *row])
            log.debug("rejected line %d: %s", line_no, ";".join(problems))
            continue
        summary.add(row)
        yield row


def summarize(path: Path, month: str | None = None) -> Summary:
    """Stream a trip file once and return its Summary (good rides, rejected rows, reasons).

    The smallest streaming job of this module: no sorting, no files written. Memory: a few
    megabytes on top of Python itself, whatever the size of the file.
    """
    summary = Summary()
    month = month or file_month(path)
    nowhere = csv.writer(_Nowhere())  # rejected rows are counted, not kept, here
    for _ in good_rides(read_rows(path), month, summary, nowhere, path.name):
        pass  # pulling the rows through the chain is what does the work
    return summary


class _Nowhere:
    """A file that forgets everything written to it (like /dev/null)."""

    def write(self, text: str) -> int:
        return len(text)


# ---------------------------------------------------------------------------------------------
# 4. External sort: sorted runs on disk, then a merge of sorted streams.
# ---------------------------------------------------------------------------------------------


def write_sorted_runs(
    rows: Iterable[list[str]], key: Callable[[list[str]], str], run_size: int, folder: Path
) -> list[Path]:
    """Cut a stream of rows into runs of run_size rows, sort each run, write it to a file.

    In:  rows (any iterable, such as a generator), the sort key (a function row -> value),
         the number of rows per run, and a folder for the run files.
    Out: the paths of the run files, in the order they were written: run_00000.csv, ...
    Memory: one run at a time (run_size rows), never the whole stream.
    """
    runs: list[Path] = []
    chunk: list[list[str]] = []

    def flush() -> None:
        chunk.sort(key=key)  # Python's sort, in memory: O(m log m) for m rows
        path = folder / f"run_{len(runs):05d}.csv"
        with open(path, "w", newline="", encoding="utf-8") as file:
            csv.writer(file).writerows(chunk)
        runs.append(path)
        chunk.clear()  # forget the run: its memory can be used for the next one

    for row in rows:
        chunk.append(row)
        if len(chunk) == run_size:
            flush()
    if chunk:  # the last run is usually shorter
        flush()
    return runs


def read_run(path: Path) -> Iterator[list[str]]:
    """Hand out the rows of one run file, one at a time (a generator, like read_rows)."""
    with open(path, newline="", encoding="utf-8") as file:
        yield from csv.reader(file)  # "yield from": hand on every value of another iterator


def merge_sorted(
    streams: Iterable[Iterable[list[str]]], key: Callable[[list[str]], str]
) -> Iterator[list[str]]:
    """Merge streams that are each sorted by key into one sorted stream.

    heapq.merge keeps ONE row of every stream in a heap, hands out the smallest, and takes
    the next row from the stream it came from. With r streams and n rows in all: O(n log r)
    time, O(r) memory. Rows with equal keys come out in the order of the streams, so the
    merge keeps the order of equal rows (it is stable).
    """
    return heapq.merge(*streams, key=key)


def external_sort(
    rows: Iterable[list[str]],
    key: Callable[[list[str]], str],
    run_size: int = RUN_SIZE,
    folder: Path | None = None,
) -> Iterator[list[str]]:
    """Sort a stream that does not fit in memory: sorted runs on disk, then one merge.

    In:  rows, the sort key, the rows per run, a folder for the run files (a fresh temporary
         folder if None; it is deleted when the sorted stream has been read to its end).
    Out: a generator of the rows in key order.
    Cost: every row is read twice and written once (two passes over the data); the in-memory
    sorts cost O(n log m) together, the merge O(n log r), r = n / m runs of m rows. Memory:
    one run while sorting, one row per run while merging.
    """
    own = folder is None
    folder = Path(tempfile.mkdtemp(prefix="sort_")) if own else folder
    try:
        runs = write_sorted_runs(rows, key, run_size, folder)
        yield from merge_sorted([read_run(path) for path in runs], key)
    finally:
        if own:
            shutil.rmtree(folder, ignore_errors=True)


def pickup_time(row: list[str]) -> str:
    """The sort key of a ride: its pickup time as text ("2019-01-01 00:46:40")."""
    return row[PICKUP]


# ---------------------------------------------------------------------------------------------
# 5. Moving average over a time-ordered stream.
# ---------------------------------------------------------------------------------------------


def hourly_counts(times: Iterable[str]) -> Iterator[tuple[str, int]]:
    """Count events per hour in a stream of times that is sorted.

    In:  times as text, "YYYY-MM-DD HH:MM:SS", in order (raises ValueError if one goes back).
    Out: a generator of (hour, count) pairs, such as ("2019-01-01 00", 7943), for EVERY hour
         from the first to the last, hours without events included with count 0 (a moving
         average that skipped empty hours would average the wrong 24 hours).
    Memory: one hour's count at a time.
    """
    hour, count = None, 0
    for stamp in times:
        this = stamp[:13]  # "2019-01-01 00:46:40"[:13] is "2019-01-01 00"
        if hour is None:
            hour = this
        if this < hour:
            raise ValueError(f"the times are not sorted: {stamp} after hour {hour}")
        while this > hour:  # the stream moved on: hand out the finished hour, and empty ones
            yield hour, count
            hour, count = _next_hour(hour), 0
        count += 1
    if hour is not None:
        yield hour, count


def _next_hour(hour: str) -> str:
    """ "2019-01-31 23" -> "2019-02-01 00"."""
    return (datetime.strptime(hour, "%Y-%m-%d %H") + timedelta(hours=1)).strftime("%Y-%m-%d %H")


class MovingAverage:
    """The average of the last `window` values of a stream.

    It keeps the values of the window in a deque and their running sum: each new value is
    added to the sum, the value that falls out of the window is subtracted. One step costs
    O(1), whatever the window; memory is O(window). With whole numbers (counts) the running
    sum stays exact; with floats, add and subtract errors pile up slowly, so a long stream of
    floats is better re-summed now and then (math.fsum of the window).
    """

    def __init__(self, window: int) -> None:
        if window < 1:
            raise ValueError("the window must hold at least one value")
        self.window = window
        self.values: deque = deque(maxlen=window)  # forgets the oldest value by itself
        self.total = 0

    def add(self, value: float) -> float | None:
        """Add a value; return the average of the last `window` values, or None while fewer
        than `window` values have arrived (like pandas' rolling(window).mean())."""
        if len(self.values) == self.window:
            self.total -= self.values[0]  # the oldest value is about to fall out
        self.values.append(value)
        self.total += value
        return self.total / self.window if len(self.values) == self.window else None


def moving_average(values: Iterable[float], window: int) -> Iterator[float]:
    """A generator of the moving averages of a stream: one per value, once the window is full."""
    average = MovingAverage(window)
    for value in values:
        result = average.add(value)
        if result is not None:
            yield result


# ---------------------------------------------------------------------------------------------
# 6. The whole job.
# ---------------------------------------------------------------------------------------------


@dataclass
class RunResult:
    """What one run did. run() returns it; the tests and later iterations read it."""

    source: Path
    month: str
    rows_in: int = 0
    rows_good: int = 0
    rows_rejected: int = 0
    reasons: Counter = field(default_factory=Counter)
    fare_cents: int = 0
    total_cents: int = 0
    zero_distance: int = 0
    out_of_order: int = 0
    top_zones: list = field(default_factory=list)  # [(zone, name, pickups), ...]
    hours: int = 0  # hours counted from the first to the last pickup
    busiest_window: tuple = ("", 0.0)  # (last hour of the window, trips per hour)
    quietest_window: tuple = ("", 0.0)
    daily_average: list = field(default_factory=list)  # [(day, 24-hour average at 23:00)]
    runs: int = 0  # sorted runs written by the external sort
    good_path: Path | None = None
    rejected_path: Path | None = None
    seconds: float = 0.0
    peak_mb: float = 0.0  # peak memory of the process when the run ended
    parquet_path: Path | None = None  # the month's Parquet file, if this run wrote one


def run(
    source: Path,
    lake: Path = LAKE,
    run_size: int = RUN_SIZE,
    tmp: Path = TMP,
    zones_file: Path = ZONES_FILE,
    max_rejected_share: float = MAX_REJECTED_SHARE,
    parquet: bool = False,
) -> RunResult:
    """Stream a month of rides: check, summarize, sort by pickup time, write into the lake.

    In:  the CSV file of one month, the lake folder, the rows per sorted run, the folder for
         temporary files, the zone list, the largest share of rejected rows allowed; parquet:
         also write the good rides as lake/rides/month=YYYY-MM/rides.parquet (write_parquet).
    Out: a RunResult. Raises FileNotFoundError (no file) or PipelineError (wrong name or
         header, no rows, too many rejected rows); then nothing is written into the lake.
    Memory: one sorted run (run_size rows) at most, plus small summaries.
    """
    start = time.perf_counter()
    if not source.exists():
        raise FileNotFoundError(f"no such file: {source}")
    month = file_month(source)
    result = RunResult(source=source, month=month)
    names = load_zones(zones_file) if zones_file.exists() else {}
    summary = Summary()
    tmp.mkdir(parents=True, exist_ok=True)
    work = Path(tempfile.mkdtemp(prefix="rides_", dir=tmp))  # deleted at the end, in finally
    try:
        good_tmp, rejected_tmp = work / "good.csv", work / "rejected.csv"
        with (
            open(rejected_tmp, "w", newline="", encoding="utf-8") as rejected_file,
            open(good_tmp, "w", newline="", encoding="utf-8") as good_file,
        ):
            rejected = csv.writer(rejected_file)
            rejected.writerow(REJECTED_COLUMNS)
            # Pass 1: read -> check -> summarize -> sorted runs. Nothing moves until
            # write_sorted_runs pulls rows through the chain of generators.
            good = good_rides(read_rows(source), month, summary, rejected, source.name)
            runs = write_sorted_runs(good, pickup_time, run_size, work)
            result.runs = len(runs)
            result.rows_good, result.rows_rejected = summary.trips, summary.rows_rejected
            result.reasons = summary.reasons
            result.rows_in = result.rows_good + result.rows_rejected
            check_file(result.rows_in, result.rows_rejected, max_rejected_share)

            # Pass 2: merge the runs -> write the lake file -> hourly counts -> moving average.
            writer = csv.writer(good_file)
            writer.writerow(COLUMNS)

            def written(rows: Iterable[list[str]]) -> Iterator[str]:
                for row in rows:  # write each ride, hand on its pickup time
                    writer.writerow(row)
                    yield row[PICKUP]

            ordered = merge_sorted([read_run(path) for path in runs], pickup_time)
            _rolling(hourly_counts(written(ordered)), result)
        for path in runs:
            path.unlink()

        # Everything worked: move the two files into the lake (a rename, not a copy).
        result.good_path = lake / "rides" / f"rides_{month}.csv"
        result.rejected_path = lake / "rides_rejected" / f"rides_rejected_{month}.csv"
        for made, final in ((good_tmp, result.good_path), (rejected_tmp, result.rejected_path)):
            final.parent.mkdir(parents=True, exist_ok=True)
            made.replace(final)
    finally:
        shutil.rmtree(work, ignore_errors=True)
    if parquet:  # step 8: the same rides, sorted, as Parquet for the reports
        result.parquet_path = parquet_path(lake, month)
        write_parquet(result.good_path, result.parquet_path)

    result.fare_cents, result.total_cents = summary.fare_cents, summary.total_cents
    result.zero_distance, result.out_of_order = summary.zero_distance, summary.out_of_order
    result.top_zones = summary.top_zones(names)
    result.seconds = time.perf_counter() - start
    result.peak_mb = peak_memory_mb()
    _log_result(result)
    return result


def _rolling(hours: Iterable[tuple[str, int]], result: RunResult) -> None:
    """Feed the hourly counts into a 24-hour moving average; keep the busiest and quietest
    windows and the value at the last hour of every day."""
    average = MovingAverage(WINDOW_HOURS)
    busiest, quietest = ("", float("-inf")), ("", float("inf"))
    for hour, count in hours:
        result.hours += 1
        value = average.add(count)
        if value is None:
            continue
        if value > busiest[1]:
            busiest = (hour, value)
        if value < quietest[1]:
            quietest = (hour, value)
        if hour.endswith(" 23"):  # the window of a whole calendar day
            result.daily_average.append((hour[:10], value))
    result.busiest_window, result.quietest_window = busiest, quietest


def _log_result(result: RunResult) -> None:
    """One INFO line with the counts, one WARNING line with the reasons of the rejected rows."""
    log.info(
        "run done: file=%s month=%s in=%d good=%d rejected=%d runs=%d "
        "fare=%.2f total=%.2f seconds=%.1f peak_mb=%.0f",
        result.source.name, result.month, result.rows_in, result.rows_good,
        result.rows_rejected, result.runs, result.fare_cents / 100, result.total_cents / 100,
        result.seconds, result.peak_mb,
    )  # fmt: skip
    if result.reasons:
        reasons = ", ".join(f"{reason}={n}" for reason, n in sorted(result.reasons.items()))
        log.warning("rejected %d rows: %s", result.rows_rejected, reasons)


def report(result: RunResult) -> str:
    """The run as a few lines of text for a person."""
    lines = [
        (
            f"trips {result.rows_good:,}, fares ${result.fare_cents / 100:,.2f}, "
            f"paid in all ${result.total_cents / 100:,.2f}"
        ),
        f"rejected {result.rows_rejected:,} of {result.rows_in:,}: "
        + ", ".join(f"{r}={n}" for r, n in result.reasons.most_common()),
        (
            f"kept but suspicious: zero distance {result.zero_distance:,}; "
            f"out of time order in the file {result.out_of_order:,}"
        ),
        (
            f"trips per hour, 24-hour moving average: busiest window ends "
            f"{result.busiest_window[0]}h ({result.busiest_window[1]:,.0f}), quietest ends "
            f"{result.quietest_window[0]}h ({result.quietest_window[1]:,.0f})"
        ),
        "busiest pickup zones:",
    ]
    for rank, (zone, name, n) in enumerate(result.top_zones, start=1):
        lines.append(f"  {rank:2d}. {name} (zone {zone}): {n:,}")
    return "\n".join(lines)


# ---------------------------------------------------------------------------------------------
# The month as Parquet, for the reports ('Row store or column store?').
# ---------------------------------------------------------------------------------------------


def parquet_path(lake: Path, month: str) -> Path:
    """Where the month's Parquet file goes: lake/rides/month=2019-01/rides.parquet.

    month=2019-01 is a Hive-style folder name, like day=2018-08-01 of the orders: DuckDB reads
    it as a column "month" when it reads lake/rides/month=*/rides.parquet.
    """
    return lake / "rides" / f"month={month}" / "rides.parquet"


def rides_arrow_schema():
    """The columns and types of the lake's Parquet file of rides (a pyarrow schema).

    The same 19 columns as the CSV file, each with the type of what it holds:
        VendorID, passenger_count, RatecodeID, PULocationID, DOLocationID, payment_type
                                 int32 (whole numbers; empty in the CSV means null, "unknown")
        the two times            timestamp in microseconds
        trip_distance            float64 (miles; a measurement, so a float is fine)
        store_and_fwd_flag       string ("Y" or "N")
        the nine money columns   decimal128(10, 2): exact dollars and cents, so that DuckDB's
                                 sums are exact, like the cents of Summary
    (The downloaded file stores money as float64 and airport_fee as type "null", because that
    column is empty in 2019.)
    """
    import pyarrow as pa  # imported here: the streaming job itself needs no pyarrow

    whole = ("VendorID", "passenger_count", "RatecodeID", "PULocationID", "DOLocationID",
             "payment_type")  # fmt: skip
    types = {name: pa.int32() for name in whole}
    types["tpep_pickup_datetime"] = types["tpep_dropoff_datetime"] = pa.timestamp("us")
    types["trip_distance"] = pa.float64()
    types["store_and_fwd_flag"] = pa.string()
    money = pa.decimal128(10, 2)
    return pa.schema([(name, types.get(name, money)) for name in COLUMNS])


def write_parquet(
    csv_path: Path, out: Path, row_group_rows: int = ROW_GROUP_ROWS, durable: bool = True
) -> int:
    """Turn a CSV file of rides into one Parquet file, piece by piece, atomically.

    In:  the CSV file (header COLUMNS; the lake's sorted month); the Parquet file to write;
         the rides per row group; durable (fsync, see idempotent.atomic_path).
    Out: the number of rides written.
    How: pyarrow's CSV reader hands out the file in batches (about 1 MB of text each) already
    turned into the types of rides_arrow_schema(); the batches are gathered until there are
    row_group_rows rides, and each full set is written as one row group. So the memory used is
    about one row group, not the month, and every group but the last has exactly
    row_group_rows rides. The order of the rows is kept: a CSV sorted by pickup time gives a
    Parquet file sorted by pickup time, whose row groups each cover a short stretch of time.
    The file is written under a temporary name and renamed at the end, like the orders.
    """
    import pyarrow as pa
    import pyarrow.csv as pa_csv
    import pyarrow.parquet as pq

    schema = rides_arrow_schema()
    reader = pa_csv.open_csv(
        csv_path,
        # Batches of about 1 MB of text (block_size), read by one thread: with use_threads=True
        # pyarrow reads several batches ahead, and the peak memory of the process went from
        # 266 MB to 451 MB for no gain in speed (the writer's compression takes the time).
        read_options=pa_csv.ReadOptions(block_size=1 << 20, use_threads=False),
        # column_types: the type of every column, instead of letting pyarrow guess from the
        # first rows (a guess can be wrong, as airport_fee shows: empty in every row).
        convert_options=pa_csv.ConvertOptions(column_types=schema),
    )
    rows = 0
    with (
        idempotent.atomic_path(out, durable) as temp,
        pq.ParquetWriter(temp, schema, compression="zstd") as writer,
    ):
        pending: list = []  # batches not written yet
        pending_rows = 0
        for batch in reader:
            pending.append(batch)
            pending_rows += batch.num_rows
            while pending_rows >= row_group_rows:  # a full row group is ready
                table = pa.Table.from_batches(pending, schema=schema)
                # write_table with row_group_size: this slice becomes exactly one row group.
                writer.write_table(table.slice(0, row_group_rows), row_group_size=row_group_rows)
                rest = table.slice(row_group_rows)  # the rides after the group
                pending, pending_rows = rest.to_batches(), rest.num_rows
                rows += row_group_rows
        if pending_rows:  # the last, smaller group
            writer.write_table(pa.Table.from_batches(pending, schema=schema))
            rows += pending_rows
    return rows


# ---------------------------------------------------------------------------------------------
# Once: the month as CSV.
# ---------------------------------------------------------------------------------------------


def make_csv(parquet: Path = PARQUET_FILE, out: Path = CSV_FILE, batch_size: int = 65_536) -> int:
    """Write a Parquet file of trips as a CSV file, batch by batch. Returns the rows written.

    pyarrow (the library that reads and writes Parquet; added to pyproject.toml for this
    phase) reads the file in batches of batch_size rows; each batch is written at once by
    pyarrow's own CSV writer, which is much faster than Python's csv module. Times are cut to
    whole seconds ("2019-01-01 00:46:40" instead of "...40.000000"; the data has no fractions
    of seconds, and cast() would refuse to cut a non-zero fraction).
    """
    import pyarrow as pa  # imported here: the rest of the module needs no pyarrow
    import pyarrow.csv as pa_csv
    import pyarrow.parquet as pq

    source = pq.ParquetFile(parquet)
    # The same columns, with every timestamp column in whole seconds.
    schema = pa.schema(
        [
            pa.field(f.name, pa.timestamp("s")) if pa.types.is_timestamp(f.type) else f
            for f in source.schema_arrow
        ]
    )
    rows = 0
    out.parent.mkdir(parents=True, exist_ok=True)
    with pa_csv.CSVWriter(out, schema) as writer:
        for batch in source.iter_batches(batch_size=batch_size):  # one batch in memory
            writer.write_batch(batch.cast(schema))
            rows += batch.num_rows
    return rows


# ---------------------------------------------------------------------------------------------
# The terminal.
# ---------------------------------------------------------------------------------------------


def main(argv: list[str] | None = None) -> int:
    """The command line: make-csv, run FILE, or to-parquet [FILE]. Returns 0 on success, 1 on
    failure."""
    parser = argparse.ArgumentParser(description="Orbit's rides: a month bigger than memory.")
    parser.add_argument("--log-file", type=Path, default=LOGS / "rides_stream.log")
    parser.add_argument("--debug", action="store_true", help="also log every rejected row")
    commands = parser.add_subparsers(dest="command", required=True)
    make = commands.add_parser("make-csv", help="write the Parquet month as a CSV file")
    make.add_argument("--parquet", type=Path, default=PARQUET_FILE)
    make.add_argument("--out", type=Path, default=CSV_FILE)
    go = commands.add_parser("run", help="stream one month: check, summarize, sort")
    go.add_argument("source", type=Path, nargs="?", default=CSV_FILE)
    go.add_argument("--lake", type=Path, default=LAKE)
    go.add_argument("--run-size", type=int, default=RUN_SIZE, help="rows per sorted run")
    go.add_argument("--parquet", action="store_true", help="also write the month as Parquet")
    to = commands.add_parser("to-parquet", help="turn the lake's CSV month into Parquet")
    to.add_argument("source", type=Path, nargs="?", default=LAKE / "rides" / "rides_2019-01.csv")
    to.add_argument("--lake", type=Path, default=LAKE)
    to.add_argument("--row-group-rows", type=int, default=ROW_GROUP_ROWS)
    args = parser.parse_args(argv)

    setup_logging(args.log_file, logging.DEBUG if args.debug else logging.INFO)
    if args.command == "make-csv":
        rows = make_csv(args.parquet, args.out)
        log.info(
            "csv written: %s rows=%d bytes=%d peak_mb=%.0f",
            args.out, rows, args.out.stat().st_size, peak_memory_mb(),
        )  # fmt: skip
        return 0
    if args.command == "to-parquet":
        try:
            out = parquet_path(args.lake, file_month(args.source))
            started = time.perf_counter()
            rows = write_parquet(args.source, out, args.row_group_rows)
        except (FileNotFoundError, PipelineError) as error:
            log.error("to-parquet failed: %s", error)
            return 1
        log.info(
            "parquet written: %s rows=%d bytes=%d seconds=%.1f peak_mb=%.0f",
            out, rows, out.stat().st_size, time.perf_counter() - started, peak_memory_mb(),
        )  # fmt: skip
        return 0
    try:
        result = run(args.source, args.lake, args.run_size, parquet=args.parquet)
    except (FileNotFoundError, PipelineError) as error:
        log.error("run failed: %s", error)
        return 1
    print(report(result))
    return 0


if __name__ == "__main__":
    sys.exit(main())
