"""Orbit's first pipeline: read a daily file of orders, check every row, write the good rows.

Iteration 'A small pipeline: read, check, write' builds this module. How to run it, from the
project folder (~/orbit):

    # 1. Make the file that a partner "drops" for one day: the real items of the orders placed
    #    that day, plus a few broken rows that we MADE UP to test the checks.
    uv run python -m orbit.pipelines.orders_pipeline make-drop 2018-08-01

    # 2. Run the pipeline on it. Running it again, once or ten times, changes nothing
    #    ('Idempotency: safe to run twice').
    uv run python -m orbit.pipelines.orders_pipeline run data/drops/orders/orders_2018-08-01.csv

    # 3. Check what is stored in the lake (a data test on the output; 'Test the pipeline').
    uv run python -m orbit.pipelines.orders_pipeline check-output

Other code of Orbit uses it like this:

    from orbit.pipelines import orders_pipeline
    result = orders_pipeline.run(Path("data/drops/orders/orders_2018-08-01.csv"))
    print(result.rows_good, result.rows_rejected, result.reasons)

What a run does (the function run() below):
    1. Extract: read the CSV file of one day ("the drop") into a list of rows. A missing file,
       a file whose name does not say its day, a file that is not UTF-8 text, or a header with
       the wrong columns stops the whole run with an error.
    2. Check every row against the rules (validate_row), and that no good row repeats the key
       (order_id, order_item_id) of an earlier one. A row that breaks a rule is put aside with
       the reason, and the run goes on: one bad row must not stop the others.
    3. Transform every good row (transform): remove spaces, write the status in small
       letters, write prices with two decimals, add the item's total and the file it came from.
    4. Check the whole file (check_file): it must have rows, and at most 10% of them may be
       rejected. More means that the file itself is wrong, and the run stops before writing.
    5. Load: REPLACE the day's partition (its own folder) as a whole: the good rows go into
       data/lake/orders/day=YYYY-MM-DD/orders.csv, the rejected rows, with their reasons, into
       data/lake/orders_rejected/day=YYYY-MM-DD/orders_rejected.csv. Each file is written under
       a temporary name in its folder and renamed onto its real name in one step (an atomic
       write, module idempotent), so a crash never leaves half a file under the real name, and
       a second run on the same drop leaves the very same bytes.
    6. Log what happened: one line at the start, one at the end with the counts (rows in,
       good, rejected, the reasons), into data/logs/orders_pipeline.log and the terminal.

Where things live (the layout that the later iterations of the phase keep and grow):
    data/raw/olist/                         the shop's original CSV files (never changed)
    data/drops/orders/orders_YYYY-MM-DD.csv  the input: one file per day
    data/lake/orders/day=YYYY-MM-DD/orders.csv   the good rows of one day of the dataset
                                            "orders" (one folder per day: a partition)
    data/lake/orders_rejected/day=YYYY-MM-DD/orders_rejected.csv   the rejected rows of that
                                            day, with the reason of each
    data/lake/orders/day=YYYY-MM-DD/orders.parquet   the same good rows as Parquet, with types
                                            (run --parquet, backfill; 'Row store or column
                                            store?')
    data/drops/orders_history/orders_YYYY-MM-DD.csv  the shop's past days as clean drops, made
                                            by backfill
    data/logs/orders_pipeline.log           the log of every run (lines are ADDED: a log is
                                            the history of every attempt, not data)
data/ is listed in .gitignore, so none of it goes into git.

What 'Idempotency: safe to run twice' changed: before it, run() ADDED rows to one file,
data/lake/orders/orders.csv, so a second run on the same drop stored every row twice, and a
crash in the middle left half a day in it. Now run() replaces the day's partition atomically
(mode="replace", the default). The old way is kept as mode="append" (--mode append), only to
show the problem and to compare; nothing should use it. --crash-after N kills the process
after N good rows, to see what a crash halfway leaves (fault injection). check_dataset() and
the command check-output check every file of the dataset, across days.

What 'Row store or column store?' added: reports now run in DuckDB on Parquet files, so the
day's good rows can also be written as data/lake/orders/day=YYYY-MM-DD/orders.parquet, next to
orders.csv, with real types (whole numbers, times, exact decimals) and atomically like the CSV
file: run(..., parquet=True), or `run FILE --parquet`. Once a day has a Parquet file, every
later run of that day rewrites it too, even without --parquet, so the two files of a day never
disagree. backfill() (the command `backfill START END`) loads the shop's past days into the
lake from its original files, without made-up broken rows, both files per day; the reports of
orbit.pipelines.reports read them.

What 'Test the pipeline' added, after its tests found the gaps: the rule too_large, a strict
check of how a time is written, the reason duplicate_key, files with a byte order mark, a clear
PipelineError for a file that is not UTF-8, and check_output() with the command check-output.

What 'Retries, alerts and limits' added: `run FILE --refused-exit-code N` ends with exit code N
(instead of 1) when the file as a whole is refused, so that the nightly DAG can tell "the file
is wrong, running again will not help" apart from a failure that a retry may cure.

Words used below:
    pipeline       a program that fetches data, checks it and stores it, again and again
    extract / transform / load   read the data from its source / change it into the shape we
                   want / write it where it is kept (together: ETL)
    validation     checking data against rules before it is used
    drop           a file that another system leaves in a folder for us to pick up
    exception      Python's way to say "this cannot go on": raise starts one, try/except
                   catches it; an exception nobody catches stops the program
    logging        Python's module for writing what a program does, with a level per message
                   (DEBUG, INFO, WARNING, ERROR, CRITICAL) and handlers that say where it goes
    Decimal        Python's exact decimal number, right for money (0.1 + 0.2 is exactly 0.3)
    key            the columns that name one row: here (order_id, order_item_id), one item
    BOM            byte order mark: three bytes (EF BB BF) that some programs, such as Excel,
                   write at the start of a UTF-8 file
    data test      a check on the data a pipeline stored, instead of on its code
    partition      one piece of a dataset, here one day, in its own folder day=YYYY-MM-DD
    idempotent     the same result however many times it runs
    Parquet        a file format that stores a table column by column, with types and
                   compression ('File formats'); DuckDB and pyarrow read it
    backfill       running the job for days in the past, to fill the lake with them
"""

import argparse
import csv
import logging
import random
import re
import sys
import time
from collections import Counter
from collections.abc import Iterable
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from decimal import Decimal, InvalidOperation
from pathlib import Path

from orbit.pipelines import idempotent

# The project folder (~/orbit): this file is src/orbit/pipelines/orders_pipeline.py.
PROJECT = Path(__file__).resolve().parents[3]
RAW = PROJECT / "data" / "raw" / "olist"  # the shop's original CSV files
DROPS = PROJECT / "data" / "drops" / "orders"  # where the daily files arrive
HISTORY_DROPS = PROJECT / "data" / "drops" / "orders_history"  # the past days, for a backfill
LAKE = PROJECT / "data" / "lake"  # where the pipeline writes, one folder per dataset
LOGS = PROJECT / "data" / "logs"  # where the log files go

# The columns of a drop file, in this order. One row is one item of an order: the order's
# fields (customer, status, when it was bought) next to the item's (product, seller, price).
COLUMNS = (
    "order_id",
    "order_item_id",
    "customer_id",
    "order_status",
    "order_purchase_timestamp",
    "product_id",
    "seller_id",
    "price",
    "freight_value",
)
# The columns of a good row after the transform: the same, plus two new ones.
GOOD_COLUMNS = (*COLUMNS, "item_total", "source_file")
# The columns of a rejected row: where it came from, why it was rejected, and the row as it was.
REJECTED_COLUMNS = ("source_file", "line", "reasons", *COLUMNS)
# The name of the day's Parquet file, next to orders.csv in the same day folder.
PARQUET_NAME = "orders.parquet"

# The statuses that an order of the shop can have (the eight that the Olist data uses).
STATUSES = frozenset(
    {"created", "approved", "invoiced", "processing", "shipped", "delivered", "canceled",
     "unavailable"}
)  # fmt: skip
# How a time is written in the files: year-month-day hours:minutes:seconds.
TIMESTAMP_FORMAT = "%Y-%m-%d %H:%M:%S"
# The exact shape of such a time: 4 digits, -, 2, -, 2, one space, 2, :, 2, :, 2. strptime alone
# is lenient: it also reads "2018-8-1 0:2:17" and two spaces in the middle.
TIMESTAMP_SHAPE = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2} [0-9]{2}:[0-9]{2}:[0-9]{2}")
# The largest price or freight the shop's database can hold: its columns are numeric(10, 2),
# ten digits of which two after the point. A larger value cannot be true at all. (Without this
# rule a price of 27 digits or more crashed transform(): Decimal's quantize keeps at most 28.)
MAX_AMOUNT = Decimal("99999999.99")
# The most rejected rows a file may have, as a share of its rows. Above it, the file itself is
# probably wrong (a changed export, a broken system), and loading its "good" rows would hide it.
MAX_REJECTED_SHARE = 0.10
# The name of a drop file: orders_ then the day, such as orders_2018-08-01.csv.
DROP_NAME = re.compile(r"^orders_(\d{4}-\d{2}-\d{2})\.csv$")

# The logger of this module. A module only writes messages to its logger; where they go (a
# file, the terminal) is decided once, by the program that runs it (setup_logging, called from
# main()). The name is written out instead of the usual logging.getLogger(__name__): when the
# file runs with "python -m", __name__ is "__main__", and the logger would fall outside
# "orbit.pipelines", the family that setup_logging connects to the log file.
log = logging.getLogger("orbit.pipelines.orders_pipeline")


class PipelineError(Exception):
    """The whole run must stop: something is wrong with the file as a whole.

    Raised for: a file name without a day, a header with the wrong columns, a file without
    rows, too many rejected rows. A problem with ONE row is never a PipelineError: that row is
    rejected and the run goes on.
    """


@dataclass
class RunResult:
    """What one run did. run() returns it; the tests and later iterations read it."""

    source: Path  # the drop file that was read
    day: date  # the day the file is for
    rows_in: int  # data rows read from the file (the header is not counted)
    rows_good: int  # rows that passed every rule and were written to the lake
    rows_rejected: int  # rows that broke at least one rule
    reasons: Counter = field(default_factory=Counter)  # how often each reason was given
    good_path: Path | None = None  # the file the good rows were written to
    rejected_path: Path | None = None  # the file the rejected rows were written to
    seconds: float = 0.0  # how long the run took
    parquet_path: Path | None = None  # the day's Parquet file, if this run wrote one


# ---------------------------------------------------------------------------------------------
# 1. Extract: read the file.
# ---------------------------------------------------------------------------------------------


def drop_day(path: Path) -> date:
    """The day a drop file is for, read from its name.

    In:  a path such as data/drops/orders/orders_2018-08-01.csv.
    Out: date(2018, 8, 1).
    Raises PipelineError when the name does not follow the pattern: without its day, the
    pipeline cannot check that the rows belong to that day.
    """
    match = DROP_NAME.match(path.name)
    if match is None:
        raise PipelineError(f"{path.name}: the name must be orders_YYYY-MM-DD.csv")
    try:
        return date.fromisoformat(match.group(1))
    except ValueError as error:  # such as orders_2018-13-45.csv: digits, but not a real day
        raise PipelineError(f"{path.name}: {error}") from error


def extract(path: Path) -> list[tuple[int, dict]]:
    """Read a drop file into a list of (line number, row) pairs.

    In:  the path of a CSV file whose first line names the columns.
    Out: one pair per record: the line where the record ends (the header is line 1) and a
         dictionary from column name to the text in that column, such as
         (2, {"order_id": "00010242...", ..., "price": "58.90", ...}).
    Raises FileNotFoundError when the file does not exist (we let Python's own error through:
    it already says exactly what is wrong), and PipelineError when the header is not COLUMNS
    or the file is not UTF-8 text.

    The whole file is read into memory: one day of orders is a few hundred rows. Files bigger
    than memory need another way ('Files bigger than memory').
    """
    # newline="" lets the csv module handle line breaks itself, so that a value in quotes may
    # contain one. UTF-8 is the encoding (how letters are stored as bytes) of the shop's files;
    # "utf-8-sig" reads UTF-8 too, and also drops a BOM at the start if there is one (without
    # it, the first column was read as "\ufefforder_id" and the header check refused the file).
    try:
        with path.open(newline="", encoding="utf-8-sig") as file:
            reader = csv.DictReader(file)
            # fieldnames is the first line, cut into column names; None for a file of 0 bytes.
            if reader.fieldnames is None or tuple(reader.fieldnames) != COLUMNS:
                raise PipelineError(
                    f"{path.name}: the header is {reader.fieldnames}, expected {list(COLUMNS)}"
                )
            # reader.line_num is the number of lines read so far: the last line of this record.
            return [(reader.line_num, row) for row in reader]
    except UnicodeDecodeError as error:  # bytes that are not UTF-8, such as an old Windows file
        raise PipelineError(f"{path.name}: not UTF-8 text ({error})") from error


# ---------------------------------------------------------------------------------------------
# 2. Check one row.
# ---------------------------------------------------------------------------------------------


def _decimal(text: str) -> Decimal | None:
    """Turn a text into an exact decimal number, or None when it is not a finite number.

    "58.90" gives Decimal("58.90"). "58,90" (a comma, as Brazil writes decimals) gives None.
    Decimal also accepts "NaN" ("not a number") and "Infinity", which no price can be: they
    give None too.
    """
    try:
        number = Decimal(text)
    except InvalidOperation:  # the exception Decimal raises for a text that is no number
        return None
    return number if number.is_finite() else None


def validate_row(row: dict, day: date) -> list[str]:
    """Check one row against the rules; return the reasons it breaks them.

    In:  a row as extract() gives it, and the day of the file.
    Out: a list of short reasons, such as ["negative:price"]; an empty list means "good row".
         Every rule that fails adds its reason, so a row can have several.

    The rules:
        wrong_field_count           the line has fewer or more values than the header
        missing:<column>            a value is empty (only spaces counts as empty)
        bad_item_number             order_item_id is not a whole number of 1 or more
        not_a_number:<column>       price or freight_value is not a number
        negative:<column>           price or freight_value is below 0
        too_large:<column>          price or freight_value is above MAX_AMOUNT (99999999.99)
        bad_timestamp               the purchase time is not written exactly as
                                    2018-08-01 14:03:11
        wrong_day                   the purchase time is on another day than the file's
        unknown_status              order_status is not one of the eight known statuses

    No rule raises an exception: a broken row is an expected event, not an emergency.
    """
    # A short line leaves the missing columns as None; a long line puts the extra values under
    # the key None. Either way the values cannot be trusted to be in the right columns.
    if None in row or any(value is None for value in row.values()):
        return ["wrong_field_count"]

    values = {column: row[column].strip() for column in COLUMNS}
    reasons = [f"missing:{column}" for column in COLUMNS if values[column] == ""]

    item = values["order_item_id"]
    if item and not (item.isdigit() and int(item) >= 1):
        reasons.append("bad_item_number")

    for column in ("price", "freight_value"):
        if values[column] == "":
            continue  # already reported as missing
        number = _decimal(values[column])
        if number is None:
            reasons.append(f"not_a_number:{column}")
        elif number < 0:
            reasons.append(f"negative:{column}")
        elif number > MAX_AMOUNT:
            reasons.append(f"too_large:{column}")

    stamp = values["order_purchase_timestamp"]
    if stamp:
        try:
            # First the exact shape (fullmatch: the whole text, not a part of it), then strptime
            # for a real day and time (it refuses 2018-13-45 and 24:00:00).
            if TIMESTAMP_SHAPE.fullmatch(stamp) is None:
                raise ValueError(f"not written as 2018-08-01 14:03:11: {stamp!r}")
            bought = datetime.strptime(stamp, TIMESTAMP_FORMAT)
        except ValueError:  # strptime raises ValueError for a text in another format
            reasons.append("bad_timestamp")
        else:  # runs only when the try block raised nothing
            if bought.date() != day:
                reasons.append("wrong_day")

    status = values["order_status"]
    if status and status.lower() not in STATUSES:
        reasons.append("unknown_status")

    return reasons


def row_key(row: dict) -> tuple[str, int]:
    """The key of a good row: the two values that name one item of one order.

    In:  a row that passed validate_row, such as {"order_id": " 9bd4...", "order_item_id": "1"}.
    Out: ("9bd4...", 1): spaces removed and the item number as a whole number, so that a copy
         written with a space or as "01" is still seen as the same item.
    """
    return row["order_id"].strip(), int(row["order_item_id"])


# ---------------------------------------------------------------------------------------------
# 3. Transform one good row.
# ---------------------------------------------------------------------------------------------


def transform(row: dict, source_file: str) -> dict:
    """Turn a row that passed validate_row into the row we store.

    In:  the row, and the name of the file it came from.
    Out: a new dictionary with the columns GOOD_COLUMNS: every value without spaces around it,
         the status in small letters (" Delivered " becomes "delivered"), price and freight
         with exactly two decimals, item_total = price + freight_value, and source_file, so
         that every stored row says where it came from.
    Only call it on a good row: on a broken one, Decimal() would raise.
    """
    out = {column: row[column].strip() for column in COLUMNS}
    out["order_status"] = out["order_status"].lower()
    cents = Decimal("0.01")  # quantize(cents) rounds to two decimals: 58.9 becomes 58.90
    price = Decimal(out["price"]).quantize(cents)
    freight = Decimal(out["freight_value"]).quantize(cents)
    out["price"] = str(price)
    out["freight_value"] = str(freight)
    out["item_total"] = str(price + freight)
    out["source_file"] = source_file
    return out


# ---------------------------------------------------------------------------------------------
# 4. Check the whole file.
# ---------------------------------------------------------------------------------------------


def check_file(rows_in: int, rows_rejected: int, max_rejected_share: float) -> None:
    """Rules on the file as a whole. Raise PipelineError if one fails; return None if not.

    In:  the number of data rows, the number rejected, the largest share allowed (0.10 = 10%).
    A file without rows is an error, not "a quiet day": a real day of the shop always has
    orders, so an empty file means the export broke. And when many rows are bad, the file itself
    is wrong (a renamed column, a new format), and loading its "good" rows would hide that.
    """
    if rows_in == 0:
        raise PipelineError("the file has a header but no rows")
    share = rows_rejected / rows_in
    if share > max_rejected_share:
        raise PipelineError(
            f"{rows_rejected} of {rows_in} rows ({share:.1%}) broke the rules, more than the "
            f"{max_rejected_share:.0%} allowed: the file itself looks wrong"
        )


# ---------------------------------------------------------------------------------------------
# 5. Load: write the rows.
# ---------------------------------------------------------------------------------------------


def append_csv(path: Path, columns: tuple[str, ...], rows: Iterable[dict]) -> int:
    """Add rows to the end of a CSV file; write the header first if the file is new or empty.

    In:  the file, its columns, and the rows (dictionaries with those columns; a list or any
         other iterable).
    Out: the number of rows written. Creates the folders on the way if they do not exist.
    The load of mode="append" only: adding is what makes a second run store every row twice.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    new_file = not path.exists() or path.stat().st_size == 0
    # "a" opens the file for appending: new lines go after the old ones.
    with path.open("a", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=columns)
        if new_file:
            writer.writeheader()
        count = 0
        for row in rows:
            writer.writerow(row)
            count += 1
    return count


# The two ways to load: replace the day's partition (idempotent), or add to one file (not).
MODES = ("replace", "append")


def output_paths(lake: Path, day: date, mode: str = "replace") -> tuple[Path, Path]:
    """Where a run writes its good rows and its rejected rows.

    In:  the lake folder, the day of the drop, and the mode.
    Out: (good file, rejected file). For "replace", the day's partition files:
         lake/orders/day=2018-08-01/orders.csv and
         lake/orders_rejected/day=2018-08-01/orders_rejected.csv.
         For "append", the one file per dataset of 'A small pipeline': lake/orders/orders.csv
         and lake/orders_rejected/orders_rejected.csv.
    """
    if mode == "replace":
        return (
            idempotent.partition_dir(lake / "orders", day) / "orders.csv",
            idempotent.partition_dir(lake / "orders_rejected", day) / "orders_rejected.csv",
        )
    if mode == "append":
        return lake / "orders" / "orders.csv", lake / "orders_rejected" / "orders_rejected.csv"
    raise ValueError(f"unknown mode {mode!r}: use one of {MODES}")


def orders_arrow_schema():
    """The columns and types of the day's Parquet file (a pyarrow schema).

    The CSV file keeps every value as text; the Parquet file keeps what each value IS, so that
    a reader such as DuckDB gets numbers and times without parsing text again:
        order_item_id              int32: a whole number (4 bytes)
        order_purchase_timestamp   timestamp in microseconds, without a time zone (as the shop
                                   stores it in PostgreSQL)
        price, freight_value, item_total   decimal128(10, 2): exact decimals with 10 digits, 2
                                   of them after the point, like numeric(10, 2) in PostgreSQL;
                                   money is never stored as a float (0.1 + 0.2 != 0.3)
        everything else            string (text)
    The day is NOT a column of the file: it is in the folder's name, day=YYYY-MM-DD, and
    DuckDB adds it as a column when it reads the folders (hive_partitioning).
    """
    import pyarrow as pa  # imported here: a run without Parquet does not pay for the import

    money = pa.decimal128(10, 2)
    types = {
        "order_item_id": pa.int32(),
        "order_purchase_timestamp": pa.timestamp("us"),
        "price": money,
        "freight_value": money,
        "item_total": money,
    }
    return pa.schema([(column, types.get(column, pa.string())) for column in GOOD_COLUMNS])


def write_orders_parquet(path: Path, rows: list[dict], durable: bool = True) -> int:
    """Write good rows (as transform() makes them, values as text) into one Parquet file,
    atomically, replacing the old file if any.

    In:  the file, such as data/lake/orders/day=2018-08-01/orders.parquet; the good rows;
         durable (fsync, see idempotent.atomic_path).
    Out: the number of rows written. Like write_csv_atomic(), an error leaves the old file
         as it was, and a day without good rows still gets a file (with no rows).
    The file is the same, byte for byte, every time for the same rows (pyarrow writes no
    clock time into it), so a second run leaves the same checksum.
    """
    import pyarrow as pa
    import pyarrow.parquet as pq

    schema = orders_arrow_schema()
    # Turn each column of text into its type: one Python list per column, then one Arrow array.
    convert = {
        "order_item_id": int,
        "order_purchase_timestamp": lambda text: datetime.strptime(text, TIMESTAMP_FORMAT),
        "price": Decimal,
        "freight_value": Decimal,
        "item_total": Decimal,
    }
    arrays = []
    for column in schema.names:
        make = convert.get(column, str)
        arrays.append(pa.array([make(row[column]) for row in rows], type=schema.field(column).type))
    table = pa.Table.from_arrays(arrays, schema=schema)
    with idempotent.atomic_path(path, durable) as temp:
        # zstd: the compression 'File formats' recommended for the lake (14.7 MB for a million
        # rides, against 103.7 MB of CSV). One day is one small row group.
        pq.write_table(table, temp, compression="zstd")
    return table.num_rows


# ---------------------------------------------------------------------------------------------
# The whole run.
# ---------------------------------------------------------------------------------------------


def run(
    source: Path,
    lake: Path = LAKE,
    max_rejected_share: float = MAX_REJECTED_SHARE,
    mode: str = "replace",
    crash_after: int | None = None,
    parquet: bool = False,
) -> RunResult:
    """Read, check, transform and write one drop file. The steps are listed at the top.

    In:  the drop file; the lake folder (data/lake/ unless a test gives another one); the
         largest share of rejected rows allowed; the mode: "replace" (replace the day's
         partition atomically: running again changes nothing) or "append" (the old way: add
         to one file, so running again stores every row again); crash_after: for practice,
         kill the process after that many good rows are written (None: no crash); parquet:
         also write the good rows as orders.parquet in the day's folder (mode "replace"
         only). If the day already has a Parquet file, it is rewritten in any case, so that
         it never holds older rows than orders.csv.
    Out: a RunResult with the counts.
    Raises FileNotFoundError or PipelineError when the run must stop. Then NOTHING is written:
    all checks happen before the first write, and the day's old partition stays as it was.
    """
    if mode not in MODES:  # a typo must fail before anything is read or written
        raise ValueError(f"unknown mode {mode!r}: use one of {MODES}")
    if parquet and mode != "replace":  # a Parquet file cannot be added to, only replaced
        raise ValueError("parquet=True needs mode 'replace'")
    started = time.perf_counter()  # a clock for measuring durations
    log.info("run start: file=%s", source)

    day = drop_day(source)
    rows = extract(source)

    good, rejected = [], []
    # The ": Counter[str]" parts are type hints: notes for people and type checkers, which
    # Python itself does not check ('Test the pipeline').
    reasons: Counter[str] = Counter()  # a dictionary that counts: reasons["negative:price"] += 1
    keys: set[tuple[str, int]] = set()  # the keys of the good rows so far, to find a repeat
    for line, row in rows:
        problems = validate_row(row, day)
        if not problems:
            # A good row whose item is already stored from this file is a repeat: the first
            # one is kept, the later one rejected. (A broken row never takes a key.)
            key = row_key(row)
            if key in keys:
                problems = ["duplicate_key"]
            keys.add(key)
        if problems:
            reasons.update(problems)  # add 1 for each reason of this row
            record = {column: row.get(column) for column in COLUMNS}
            record.update(source_file=source.name, line=line, reasons=";".join(problems))
            rejected.append(record)
            # DEBUG: one line per rejected row, written only when the level is DEBUG.
            log.debug("rejected line %d: %s", line, ";".join(problems))
        else:
            good.append(transform(row, source.name))

    check_file(len(rows), len(rejected), max_rejected_share)

    good_path, rejected_path = output_paths(lake, day, mode)
    # "replace": each file is written whole under a temporary name and renamed onto its real
    # name. The rejected file is written even when no row was rejected (a header only), so
    # that a corrected drop also replaces the day's old rejected rows.
    write = idempotent.write_csv_atomic if mode == "replace" else append_csv
    # crash_after hands the rows on one by one and kills the process at row crash_after + 1.
    write(good_path, GOOD_COLUMNS, idempotent.crash_after(good, crash_after))
    write(rejected_path, REJECTED_COLUMNS, rejected)
    # The Parquet file last: a crash above leaves it as it was, like orders.csv. It is written
    # when asked, and also when the day already has one, so that a run without --parquet
    # never leaves an older Parquet file next to a newer orders.csv.
    parquet_file = good_path.with_name(PARQUET_NAME)
    if mode == "replace" and (parquet or parquet_file.exists()):
        write_orders_parquet(parquet_file, good)
        log.info("parquet written: %s rows=%d", parquet_file, len(good))
    else:
        parquet_file = None

    result = RunResult(
        source=source,
        day=day,
        rows_in=len(rows),
        rows_good=len(good),
        rows_rejected=len(rejected),
        reasons=reasons,
        good_path=good_path,
        rejected_path=rejected_path,
        seconds=time.perf_counter() - started,
        parquet_path=parquet_file,
    )
    # A good log line says what was read, what came out, and how long it took, with numbers
    # that a person (or a program) can compare from one night to the next.
    log.info(
        "run done: file=%s day=%s in=%d good=%d rejected=%d seconds=%.3f mode=%s",
        source.name, day, result.rows_in, result.rows_good, result.rows_rejected, result.seconds,
        mode,
    )  # fmt: skip
    if rejected:
        # WARNING: something a person should look at, but the run still succeeded.
        by_reason = ", ".join(f"{reason}={count}" for reason, count in sorted(reasons.items()))
        log.warning("rejected %d rows: %s", len(rejected), by_reason)
    return result


# ---------------------------------------------------------------------------------------------
# A data test: check what the lake holds, not the code that wrote it.
# ---------------------------------------------------------------------------------------------


def check_output(good_path: Path) -> list[tuple[int, str]]:
    """Check every stored row of the lake's orders file; return the problems found.

    In:  the file of good rows, such as data/lake/orders/orders.csv.
    Out: a list of (line, problem) pairs, such as [(349, "duplicate_key")]; an empty list means
         that every row passed. The header is line 1. Raises FileNotFoundError if the file
         does not exist.

    The unit tests check the code on small made-up inputs. This checks the data itself, after
    every run and on every file, so it also catches what no test thought of: a second run that
    appended every row again, a row written by an older version of the code, a file edited by
    hand. The checks (one problem per row, the first that fails):
        wrong_header              the first line is not GOOD_COLUMNS (the only problem then)
        wrong_field_count         a line has fewer or more values than the header
        missing:<column>          a value is empty
        bad_number:<column>       price, freight_value or item_total is not written with
                                  exactly two decimals, such as 8.30
        negative:<column>         price or freight_value is below 0
        wrong_total               item_total is not price + freight_value
        bad_timestamp             the purchase time is not written as 2018-08-01 14:03:11
        unknown_status            the status is not one of the eight, in small letters
        duplicate_key             the same (order_id, order_item_id) is on an earlier line
    """
    problems = []
    seen: set[tuple[str, str]] = set()  # the keys met so far
    with good_path.open(newline="", encoding="utf-8") as file:
        reader = csv.DictReader(file)
        if tuple(reader.fieldnames or ()) != GOOD_COLUMNS:
            return [(1, "wrong_header")]
        for row in reader:
            problem = _stored_row_problem(row, seen)
            if problem:
                problems.append((reader.line_num, problem))
    return problems


def _stored_row_problem(row: dict, seen: set[tuple[str, str]]) -> str | None:
    """The first problem of one stored row, or None. Adds the row's key to `seen`."""
    if None in row or any(value is None for value in row.values()):
        return "wrong_field_count"
    for column in GOOD_COLUMNS:
        if row[column] == "":
            return f"missing:{column}"
    amounts = {}
    for column in ("price", "freight_value", "item_total"):
        number = _decimal(row[column])
        # A stored amount is written by transform() with exactly two decimals: "8.30", not "8.3".
        if number is None or row[column] != str(number.quantize(Decimal("0.01"))):
            return f"bad_number:{column}"
        amounts[column] = number
    for column in ("price", "freight_value"):
        if amounts[column] < 0:
            return f"negative:{column}"
    if amounts["item_total"] != amounts["price"] + amounts["freight_value"]:
        return "wrong_total"
    stamp = row["order_purchase_timestamp"]
    try:
        if TIMESTAMP_SHAPE.fullmatch(stamp) is None:
            return "bad_timestamp"
        datetime.strptime(stamp, TIMESTAMP_FORMAT)  # a real day and time
    except ValueError:
        return "bad_timestamp"
    if row["order_status"] not in STATUSES:
        return "unknown_status"
    key = (row["order_id"], row["order_item_id"])
    if key in seen:
        return "duplicate_key"
    seen.add(key)
    return None


def dataset_files(dataset_dir: Path) -> list[Path]:
    """The files of good rows in the lake's orders folder: the one file of mode "append"
    (orders.csv), if it is there, then the file of every day partition, oldest day first."""
    old = dataset_dir / "orders.csv"
    days = sorted(dataset_dir.glob(f"{idempotent.PARTITION_KEY}=*/orders.csv"))
    return ([old] if old.is_file() else []) + days


def check_dataset(dataset_dir: Path, temp_grace: float = 0.0) -> list[tuple[str, int, str]]:
    """Check every stored row of the whole dataset, across all its files; return the problems.

    In:  the dataset's folder, such as data/lake/orders; temp_grace: a temporary file changed
         less than this many seconds ago is not counted as left over, because a writer may
         still be at work on it (another day's run, when several days run at once:
         'Run for a date: backfill and catchup'). 0 = count every temporary file.
    Out: a list of (file, line, problem), the file written inside the folder, such as
         [("day=2018-08-02/orders.csv", 5, "duplicate_key")]; an empty list means that every
         row passed. Raises FileNotFoundError when the folder holds no file of rows at all.

    The checks of check_output() run on each file, with one set of keys for ALL files, so an
    item stored on two days is caught too. Two more checks belong to the partitions:
        wrong_partition       a row in day=2018-08-01/ was bought on another day: the day's
                              replace would then miss it, or delete it with the wrong day
        leftover_temp_file    a temporary file (.orders.csv.tmp-...) of a run that was killed
                              while writing (line 0: the problem is the file, not a row); the
                              next run of that day removes it
    """
    files = dataset_files(dataset_dir)
    if not files:
        raise FileNotFoundError(f"no file of rows in {dataset_dir}")
    problems: list[tuple[str, int, str]] = []
    seen: set[tuple[str, str]] = set()  # the keys met so far, in all files
    for path in files:
        name = path.relative_to(dataset_dir).as_posix()
        day = idempotent.partition_day(path.parent)  # None for the old orders.csv
        with path.open(newline="", encoding="utf-8") as file:
            reader = csv.DictReader(file)
            if tuple(reader.fieldnames or ()) != GOOD_COLUMNS:
                problems.append((name, 1, "wrong_header"))
                continue
            for row in reader:
                problem = _stored_row_problem(row, seen)
                bought = row["order_purchase_timestamp"][:10]  # the day part, 2018-08-01
                if problem is None and day is not None and bought != day.isoformat():
                    problem = "wrong_partition"
                if problem:
                    problems.append((name, reader.line_num, problem))
    now = time.time()
    for path in sorted(dataset_dir.rglob(f".*{idempotent.TEMP_MARK}*")):
        try:
            age = now - path.stat().st_mtime  # seconds since the file was last written
        except FileNotFoundError:
            continue  # renamed into place (or removed) by its writer a moment ago: not left over
        if age >= temp_grace:
            problems.append((path.relative_to(dataset_dir).as_posix(), 0, "leftover_temp_file"))
    return problems


# ---------------------------------------------------------------------------------------------
# The input: a made-up "drop" built from the shop's real data.
# ---------------------------------------------------------------------------------------------

# The broken rows that make_drop adds, MADE UP to test the checks. Each one starts as a copy of
# a real row of the day, gets a made-up order id that starts with "fake" (so that nobody mixes
# it up with a real order), and then has one thing broken. The reason validate_row must give
# is next to each.
BREAKS = (
    ("a negative price", "negative:price"),
    ("a second negative price", "negative:price"),
    ("no purchase time", "missing:order_purchase_timestamp"),
    ("a second row without a purchase time", "missing:order_purchase_timestamp"),
    ("a price written with a comma, 58,90", "not_a_number:price"),
    ("a negative delivery cost", "negative:freight_value"),
    ("a purchase time written day first, 01/08/2018 14:03:11", "bad_timestamp"),
    ("a purchase time from the year before", "wrong_day"),
    ("an unknown status, lost", "unknown_status"),
    ("no order id", "missing:order_id"),
    ("a line cut short after seven values", "wrong_field_count"),
)


def _break(row: dict, number: int) -> list[str]:
    """Break a copy of a real row in the way BREAKS[number] describes; return its values.

    In:  a real row (a dictionary with the columns COLUMNS) and the number of the break.
    Out: the list of values to write as one line of the file (shorter for the cut line).
    """
    broken = dict(row, order_id=f"fake{number + 1:028d}")  # 32 characters, like a real id
    stamp = broken["order_purchase_timestamp"]
    match number:
        case 0 | 1:
            broken["price"] = "-" + broken["price"]
        case 2 | 3:
            broken["order_purchase_timestamp"] = ""
        case 4:
            broken["price"] = broken["price"].replace(".", ",")
        case 5:
            broken["freight_value"] = "-" + broken["freight_value"]
        case 6:  # 2018-08-01 14:03:11 becomes 01/08/2018 14:03:11
            when = datetime.strptime(stamp, TIMESTAMP_FORMAT)
            broken["order_purchase_timestamp"] = when.strftime("%d/%m/%Y %H:%M:%S")
        case 7:
            when = datetime.strptime(stamp, TIMESTAMP_FORMAT)
            broken["order_purchase_timestamp"] = (when - timedelta(days=365)).strftime(
                TIMESTAMP_FORMAT
            )
        case 8:
            broken["order_status"] = "lost"
        case 9:
            broken["order_id"] = ""
        case 10:
            return [broken[column] for column in COLUMNS][:7]
    return [broken[column] for column in COLUMNS]


def make_drop(day: date, raw: Path = RAW, drops: Path = DROPS, seed: int = 81) -> Path:
    """Write the drop file of one day: real rows of the shop plus the made-up broken rows.

    In:  the day; the folder of the Olist CSV files; the folder for drops; a seed (the start of
         the random numbers, so that the same day always gives the same file).
    Out: the path of the file written, drops/orders_YYYY-MM-DD.csv.

    Steps: (1) read the orders placed that day from olist_orders_dataset.csv; (2) read their
    items from olist_order_items_dataset.csv and join them into rows with the columns COLUMNS,
    sorted by purchase time; (3) write the status of one real delivered row as " Delivered "
    (with spaces and a capital: untidy but correct, so the transform repairs it and nothing is
    rejected); (4) add the broken rows of BREAKS at random places; (5) write the file.
    """
    wanted = day.isoformat()  # "2018-08-01"
    orders = {}
    with (raw / "olist_orders_dataset.csv").open(newline="", encoding="utf-8") as file:
        for order in csv.DictReader(file):
            if order["order_purchase_timestamp"][:10] == wanted:
                orders[order["order_id"]] = order
    if not orders:
        raise PipelineError(f"the shop has no orders on {wanted}")

    rows = []
    with (raw / "olist_order_items_dataset.csv").open(newline="", encoding="utf-8") as file:
        for item in csv.DictReader(file):
            its_order = orders.get(item["order_id"])  # None if the order is of another day
            if its_order is not None:
                joined = {**its_order, **item}  # the order's fields and the item's, together
                rows.append({column: joined[column] for column in COLUMNS})  # ours, in order
    rows.sort(key=lambda r: (r["order_purchase_timestamp"], r["order_id"], int(r["order_item_id"])))

    rng = random.Random(seed * 100_000 + day.toordinal())  # the same day gives the same file
    delivered = [row for row in rows if row["order_status"] == "delivered"]
    if delivered:
        rng.choice(delivered)["order_status"] = " Delivered "
    lines = [[row[column] for column in COLUMNS] for row in rows]
    for number in range(len(BREAKS)):
        template = rng.choice(rows)
        lines.insert(rng.randrange(len(lines) + 1), _break(template, number))

    drops.mkdir(parents=True, exist_ok=True)
    path = drops / f"orders_{wanted}.csv"
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow(COLUMNS)
        writer.writerows(lines)
    return path


# ---------------------------------------------------------------------------------------------
# A backfill: the shop's past days, loaded into the lake ('Row store or column store?').
# ---------------------------------------------------------------------------------------------


def history_drops(
    start: date, end: date, raw: Path = RAW, drops: Path = HISTORY_DROPS
) -> list[Path]:
    """Write one drop file per day of the shop's past, from start to end (both included).

    In:  the first and the last day; the folder of the Olist CSV files; the folder for the
         drops (data/drops/orders_history/, apart from the daily drops of make_drop).
    Out: the files written, oldest day first, one per day that has orders (a day without
         orders gets no file).
    The rows are the same as make_drop() writes (the real items of the orders bought that day,
    joined with their order, sorted by purchase time), but WITHOUT the made-up broken rows:
    this is the shop's real history, not a test of the checks. The two big files are read once
    for all days, not once per day.
    """
    first, last = start.isoformat(), end.isoformat()
    orders = {}
    with (raw / "olist_orders_dataset.csv").open(newline="", encoding="utf-8") as file:
        for order in csv.DictReader(file):
            if first <= order["order_purchase_timestamp"][:10] <= last:  # text compares as dates
                orders[order["order_id"]] = order
    by_day: dict[str, list[dict]] = {}  # "2017-01-05" -> the rows of that day
    with (raw / "olist_order_items_dataset.csv").open(newline="", encoding="utf-8") as file:
        for item in csv.DictReader(file):
            its_order = orders.get(item["order_id"])
            if its_order is not None:
                joined = {**its_order, **item}
                row = {column: joined[column] for column in COLUMNS}
                by_day.setdefault(row["order_purchase_timestamp"][:10], []).append(row)
    drops.mkdir(parents=True, exist_ok=True)
    paths = []
    for day in sorted(by_day):
        rows = by_day[day]
        rows.sort(
            key=lambda r: (r["order_purchase_timestamp"], r["order_id"], int(r["order_item_id"]))
        )
        path = drops / f"orders_{day}.csv"
        with path.open("w", newline="", encoding="utf-8") as file:
            writer = csv.writer(file)
            writer.writerow(COLUMNS)
            writer.writerows([row[column] for column in COLUMNS] for row in rows)
        paths.append(path)
    return paths


def backfill(
    start: date, end: date, lake: Path = LAKE, raw: Path = RAW, drops: Path = HISTORY_DROPS
) -> tuple[list[RunResult], list[tuple[Path, str]]]:
    """Load every past day from start to end into the lake: make its drop, run the pipeline.

    In:  the first and last day, the lake, the Olist folder, the folder for the drops.
    Out: (the results of the runs that worked, [(drop, error) for the drops that were refused]).
    Every day is a normal run with parquet=True: checked, partition replaced atomically, CSV
    and Parquet. So a backfill is idempotent too: running it again leaves the same lake. The
    "run start" and "run done" lines of each day are not logged (hundreds of them); warnings
    (rejected rows) and errors are.
    """
    results, failed = [], []
    quiet = logging.getLogger("orbit.pipelines.orders_pipeline")
    level = quiet.level
    quiet.setLevel(logging.WARNING)  # only for the runs below; restored in finally
    try:
        for path in history_drops(start, end, raw, drops):
            try:
                results.append(run(path, lake=lake, parquet=True))
            except PipelineError as error:  # one refused day must not stop the others
                log.error("backfill: %s refused: %s", path.name, error)
                failed.append((path, str(error)))
    finally:
        quiet.setLevel(level)
    return results, failed


# ---------------------------------------------------------------------------------------------
# Logging and the terminal.
# ---------------------------------------------------------------------------------------------


def setup_logging(log_file: Path = LOGS / "orders_pipeline.log", level: int = logging.INFO) -> None:
    """Send the messages of every logger under "orbit.pipelines" to a file and to the terminal.

    In:  the log file (its folder is created), and the lowest level to write: logging.INFO
         writes INFO, WARNING, ERROR and CRITICAL; logging.DEBUG writes everything.
    Each line looks like:
        2026-12-26 14:03:11,512 INFO orbit.pipelines.orders_pipeline run done: file=... in=358
    Called by main(); a module that is only imported never sets up logging itself, so that the
    program using it decides where its messages go.
    """
    logger = logging.getLogger("orbit.pipelines")  # the parent of this module's logger
    logger.setLevel(level)
    for handler in list(logger.handlers):  # calling it twice must not write every line twice
        logger.removeHandler(handler)
        handler.close()
    log_file.parent.mkdir(parents=True, exist_ok=True)
    formatter = logging.Formatter("%(asctime)s %(levelname)s %(name)s %(message)s")
    # A handler sends messages somewhere: FileHandler adds them to the end of a file,
    # StreamHandler writes them to the terminal (to stderr, the stream meant for messages).
    for handler in (logging.FileHandler(log_file, encoding="utf-8"), logging.StreamHandler()):
        handler.setFormatter(formatter)
        logger.addHandler(handler)
    logger.propagate = False  # do not also pass the messages up to Python's root logger


def main(argv: list[str] | None = None) -> int:
    """The command line: make-drop DAY, run FILE, check-output, or backfill START END. Returns
    0 on success, 1 on failure (for check-output: 1 when the lake's orders file has a problem
    or is missing; for backfill: 1 when a day was refused; for run: the number given with
    --refused-exit-code, 1 by default, when the file as a whole is refused).

    The number returned becomes the program's exit code, which tells whoever started it
    (a person, a script, a scheduler) whether the run worked.
    """
    parser = argparse.ArgumentParser(description="Orbit's first pipeline: orders.")
    parser.add_argument("--log-file", type=Path, default=LOGS / "orders_pipeline.log")
    parser.add_argument("--debug", action="store_true", help="also log every rejected row")
    commands = parser.add_subparsers(dest="command", required=True)
    make = commands.add_parser("make-drop", help="write the drop file of one day")
    make.add_argument("day", type=date.fromisoformat, help="such as 2018-08-01")
    make.add_argument("--raw", type=Path, default=RAW)
    make.add_argument("--drops", type=Path, default=DROPS)
    go = commands.add_parser("run", help="run the pipeline on one drop file")
    go.add_argument("source", type=Path)
    go.add_argument("--lake", type=Path, default=LAKE)
    go.add_argument(
        "--max-rejected-share", type=float, default=MAX_REJECTED_SHARE,
        help="the largest share of rejected rows allowed, such as 0.10 for 10%%",
    )  # fmt: skip
    go.add_argument(
        "--mode", choices=MODES, default="replace",
        help="replace: replace the day's partition (safe to run again); append: the old way",
    )  # fmt: skip
    go.add_argument(
        "--crash-after", type=int, metavar="N",
        help="for practice: kill the process after writing N good rows",
    )  # fmt: skip
    go.add_argument(
        "--parquet", action="store_true",
        help="also write the good rows as orders.parquet in the day's folder",
    )  # fmt: skip
    go.add_argument(
        "--refused-exit-code", type=int, default=1, metavar="N",
        help="exit code when the file as a whole is refused (default 1, like any failure)",
    )  # fmt: skip
    back = commands.add_parser("backfill", help="load the shop's past days into the lake")
    back.add_argument("start", type=date.fromisoformat, help="first day, such as 2017-01-01")
    back.add_argument("end", type=date.fromisoformat, help="last day, such as 2017-12-31")
    back.add_argument("--lake", type=Path, default=LAKE)
    back.add_argument("--raw", type=Path, default=RAW)
    back.add_argument("--drops", type=Path, default=HISTORY_DROPS)
    check = commands.add_parser("check-output", help="check the rows stored in the lake")
    check.add_argument("--lake", type=Path, default=LAKE)
    check.add_argument(
        "--temp-grace",
        type=float,
        default=0.0,
        help="seconds: a temporary file younger than this is still being written, not left over",
    )
    args = parser.parse_args(argv)

    setup_logging(args.log_file, logging.DEBUG if args.debug else logging.INFO)

    if args.command == "make-drop":
        path = make_drop(args.day, args.raw, args.drops)
        log.info("drop written: %s (with %d made-up broken rows)", path, len(BREAKS))
        return 0

    if args.command == "check-output":
        dataset_dir = args.lake / "orders"
        try:
            problems = check_dataset(dataset_dir, args.temp_grace)
        except FileNotFoundError as error:
            log.error("output check failed: %s", error)
            return 1
        files = len(dataset_files(dataset_dir))
        if not problems:
            log.info("output check passed: folder=%s files=%d problems=0", dataset_dir, files)
            return 0
        counts = Counter(problem for _, _, problem in problems)
        by_problem = ", ".join(f"{problem}={count}" for problem, count in sorted(counts.items()))
        first = ", ".join(f"{name}:{line}" for name, line, _ in problems[:3])
        log.error(
            "output check failed: folder=%s files=%d %s (first: %s)",
            dataset_dir, files, by_problem, first,
        )  # fmt: skip
        return 1

    if args.command == "backfill":
        started = time.perf_counter()
        results, failed = backfill(args.start, args.end, args.lake, args.raw, args.drops)
        log.info(
            "backfill done: %s to %s days=%d refused=%d good=%d rejected=%d seconds=%.1f",
            args.start, args.end, len(results), len(failed),
            sum(r.rows_good for r in results), sum(r.rows_rejected for r in results),
            time.perf_counter() - started,
        )  # fmt: skip
        return 1 if failed else 0

    try:
        run(
            args.source, args.lake, args.max_rejected_share, args.mode, args.crash_after,
            parquet=args.parquet,
        )  # fmt: skip
    except PipelineError as error:
        # The file is wrong as a whole (name, encoding, header, too many broken rows). Running
        # again gives the same answer, so a scheduler may want to tell this apart from other
        # failures: --refused-exit-code ('Retries, alerts and limits'); 1 by default.
        log.error("run failed: %s", error)
        return args.refused_exit_code
    except FileNotFoundError as error:
        # The failures we expect: the file is missing. Say what, and fail.
        log.error("run failed: %s", error)
        return 1
    except Exception:
        # Anything else is a bug in the pipeline. log.exception writes the message AND the
        # traceback (the list of calls that led to the error) into the log, then we raise it
        # again, so that the program still stops with an error instead of hiding it.
        log.exception("run failed with an unexpected error")
        raise
    return 0


if __name__ == "__main__":
    sys.exit(main())
