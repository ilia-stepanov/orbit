"""Write so that running a job again changes nothing ('Idempotency: safe to run twice').

A job is idempotent when running it two, three or ten times on the same input leaves exactly
what running it once leaves. This module holds the pieces that make Orbit's pipelines so:

    1. Day partitions: every dataset in the lake is cut into one folder per day,
       data/lake/<dataset>/day=YYYY-MM-DD/, and a run REPLACES the folder of its day as a whole
       instead of adding rows to a file (partition_dir, partition_day).
    2. Atomic writes: a file is written under a temporary name in the same folder and then
       renamed onto its real name in one step, so that nobody (a reader, the next run) ever sees
       half a file, even when the job dies in the middle (atomic_path, write_csv_atomic).
    3. Fingerprints: a checksum of every file of the lake, to prove that ten runs leave the same
       bytes as one (checksums, fingerprint).
    4. A crash on purpose: stop the process hard after n rows, to see what a crash halfway
       leaves behind (crash_after). This is called fault injection.
    5. Loads into PostgreSQL that can be repeated: an upsert (INSERT ... ON CONFLICT, from
       'Duplicates and upserts', through orbit.data.table_sync) or "replace the day" (DELETE the
       day's rows and INSERT them again, in one transaction) (load_day, load_orders_day).

How to run it, from the project folder (~/orbit):

    # The checksum of every file under the lake, and one fingerprint for all of them.
    uv run python -m orbit.pipelines.idempotent checksums --lake data/lake

    # Load one day of the lake's orders into PostgreSQL, table pipeline.order_items.
    uv run python -m orbit.pipelines.idempotent load-db 2018-08-01 --how upsert
    uv run python -m orbit.pipelines.idempotent load-db 2018-08-01 --how replace
    # Undo: docker exec -it orbit-postgres psql -U orbit -c "DROP SCHEMA pipeline CASCADE"

The orders pipeline (orders_pipeline.run) uses parts 1, 2 and 4 for every run.

Words used below:
    idempotent      giving the same result however many times it is done: pressing the lift's
                    call button five times calls the lift once
    partition       one piece of a dataset, here the rows of one day, kept in its own folder so
                    that it can be replaced alone
    atomic          all or nothing: a reader sees the old file or the new one, never a mix
    rename          giving a file another name; on one file system it changes only the folder's
                    list of names, not the bytes of the file, which is why it happens in one step
    file system     the part of the operating system that keeps files on one disk (or one part
                    of a disk); every folder belongs to exactly one
    fsync           asking the operating system to put a file's bytes on the disk now, instead of
                    keeping them in memory for a while (a power cut loses what is in memory)
    checksum        a short fingerprint of a file's bytes (here SHA-256: 64 hexadecimal
                    characters); one changed byte gives a completely different checksum
    upsert          "update or insert": insert a row whose key is new, update the row whose key
                    is already there
    transaction     a group of database changes that are saved together or not at all
                    ('Transactions and isolation')
"""

import argparse
import csv
import hashlib
import logging
import os
import secrets
import sys
from collections.abc import Iterable, Iterator
from contextlib import contextmanager
from datetime import date
from pathlib import Path

from orbit.data import table_sync

# The folder of the project (~/orbit) and of the lake: the same as in orders_pipeline.
PROJECT = Path(__file__).resolve().parents[3]
LAKE = PROJECT / "data" / "lake"

# A day partition is a folder named day=YYYY-MM-DD. The form "name=value" is the habit of Hive,
# an old tool of the big-data world, and DuckDB, pyarrow and Spark all read it: they see a
# column "day" whose value is the folder's name, without the column being inside the files.
PARTITION_KEY = "day"
# The part of a temporary file's name that marks it as temporary: .orders.csv.tmp-3f9a1c2e.
# It starts with a dot (hidden in a plain `ls`) and does not end in .csv, so that a reader who
# asks for */*.csv never picks it up.
TEMP_MARK = ".tmp-"
# The exit code of a crash on purpose: 137 is what the shell shows for a program killed with
# `kill -9` (128 + signal 9), the hardest way a program can die.
CRASH_EXIT_CODE = 137

log = logging.getLogger("orbit.pipelines.idempotent")  # written out: see orders_pipeline


# ---------------------------------------------------------------------------------------------
# 1. Day partitions.
# ---------------------------------------------------------------------------------------------


def partition_dir(dataset_dir: Path, day: date) -> Path:
    """The folder of one day of a dataset.

    In:  the dataset's folder, such as data/lake/orders, and the day.
    Out: data/lake/orders/day=2018-08-01.
    """
    return dataset_dir / f"{PARTITION_KEY}={day.isoformat()}"


def partition_day(folder: Path) -> date | None:
    """The day a partition folder is for, read from its name; None for any other folder.

    In:  a folder such as data/lake/orders/day=2018-08-01. Out: date(2018, 8, 1).
    """
    key, sep, value = folder.name.partition("=")
    if key != PARTITION_KEY or not sep:
        return None
    try:
        return date.fromisoformat(value)
    except ValueError:  # day=yesterday, day=2018-13-45: not a real day
        return None


# ---------------------------------------------------------------------------------------------
# 2. Atomic writes: a temporary file in the same folder, then one rename.
# ---------------------------------------------------------------------------------------------


def leftovers(final: Path) -> list[Path]:
    """The temporary files that earlier, crashed runs left next to `final`.

    In:  the real name, such as .../day=2018-08-01/orders.csv.
    Out: the files named .orders.csv.tmp-<anything> in the same folder, sorted.
    """
    return sorted(final.parent.glob(f".{final.name}{TEMP_MARK}*"))


def _fsync(path: Path) -> None:
    """Ask the operating system to put `path` on the disk now (a file, or a folder's list of
    names). Without it, the bytes may sit in memory for some seconds, and a power cut in that
    time can leave an empty file under the new name."""
    descriptor = os.open(path, os.O_RDONLY)  # a low-level handle; works for folders on Linux
    try:
        os.fsync(descriptor)
    finally:
        os.close(descriptor)


@contextmanager
def atomic_path(final: Path, durable: bool = True) -> Iterator[Path]:
    """Hand out a temporary path to write into; when the block ends well, rename it to `final`.

    Use it with any code that writes a file:

        with atomic_path(Path("data/lake/orders/day=2018-08-01/orders.csv")) as temp:
            temp.write_text("...")        # or pyarrow, or csv, or anything that takes a path

    In:  the real name of the file; durable: also fsync the file before the rename and the
         folder after it, so that the new file survives a power cut (True for the lake).
    What happens:
        1. The folder is created if needed, and the leftovers of crashed runs are removed. (This
           assumes one run at a time per dataset; 'Run it every night: cron' adds a run lock,
           a file that stops a second run from starting while the first one works.)
        2. The block writes into a temporary file IN THE SAME FOLDER: a rename is atomic only
           inside one file system, and the same folder is surely on the same one.
        3. If the block raises, the temporary file is deleted and the real file is untouched.
        4. If not, os.replace() puts the temporary file onto the real name in one step. A
           reader that opens the real name a moment before gets the whole old file, a moment
           after the whole new one.
    A process killed in step 2 (no Python code runs any more, so step 3 cannot) leaves its
    temporary file behind: harmless, because no reader looks at it, and removed by step 1 of
    the next run.
    """
    final.parent.mkdir(parents=True, exist_ok=True)
    for old in leftovers(final):
        old.unlink(missing_ok=True)
    # A random part in the name, so that two temporary files never collide. Random names are fine
    # HERE: the temporary name never reaches the data, and the final name is always the same.
    temp = final.with_name(f".{final.name}{TEMP_MARK}{secrets.token_hex(4)}")
    try:
        yield temp
        if durable:
            _fsync(temp)  # the bytes are on the disk before the new name points at them
        # os.replace renames, and if `final` exists it is replaced in the same step. (os.rename
        # does the same on Linux but refuses on Windows when `final` exists.)
        os.replace(temp, final)
    except BaseException:  # any error, also Ctrl+C: leave the real file as it was
        temp.unlink(missing_ok=True)
        raise
    if durable:
        _fsync(final.parent)  # the folder's new list of names is on the disk too


def write_csv_atomic(
    path: Path, columns: tuple[str, ...], rows: Iterable[dict], durable: bool = True
) -> int:
    """Write a whole CSV file (header and rows) atomically, replacing the old one if any.

    In:  the file, its columns, the rows (dictionaries with those columns; any iterable, also a
         generator), and durable (see atomic_path).
    Out: the number of rows written. An error while the rows are produced or written leaves
         the old file exactly as it was, and no temporary file.
    The file is written even when there are no rows (a header only): an empty day must replace
    yesterday's version of that day too, or its old rows would stay.
    """
    # Two `with` in one line: the file is closed first (its last bytes written out), and then
    # atomic_path renames it.
    with atomic_path(path, durable) as temp, temp.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=columns)
        writer.writeheader()
        count = 0
        for row in rows:
            writer.writerow(row)
            count += 1
    return count


# ---------------------------------------------------------------------------------------------
# 3. Fingerprints of the lake.
# ---------------------------------------------------------------------------------------------


def file_checksum(path: Path) -> str:
    """The SHA-256 checksum of a file's bytes, as 64 hexadecimal characters (what the command
    `sha256sum` prints). The file is read in pieces of 1 MB, so its size does not matter."""
    digest = hashlib.sha256()
    with path.open("rb") as file:  # "rb": the raw bytes, not text
        for block in iter(lambda: file.read(1 << 20), b""):  # 1 << 20 = 1,048,576 bytes
            digest.update(block)
    return digest.hexdigest()


def checksums(folder: Path) -> dict[str, str]:
    """The checksum of every file under `folder`, temporary leftovers included.

    In:  a folder, such as data/lake. Out: {path inside the folder: checksum}, sorted by path,
         such as {"orders/day=2018-08-01/orders.csv": "5be2...", ...}.
    Two lakes with the same dictionary hold the same files with the same bytes.
    """
    return {
        path.relative_to(folder).as_posix(): file_checksum(path)
        for path in sorted(folder.rglob("*"))  # rglob("*"): everything, in every sub-folder
        if path.is_file()
    }


def fingerprint(folder: Path) -> str:
    """One checksum for a whole folder: the SHA-256 of its sorted "checksum  path" lines.

    In:  a folder. Out: 64 hexadecimal characters. A file added, removed, renamed or changed
    anywhere under the folder changes it.
    """
    lines = "".join(f"{digest}  {name}\n" for name, digest in checksums(folder).items())
    return hashlib.sha256(lines.encode("utf-8")).hexdigest()


# ---------------------------------------------------------------------------------------------
# 4. A crash on purpose (fault injection).
# ---------------------------------------------------------------------------------------------


# [T] says "any type T": the rows come out as the same kind of thing they went in as.
def crash_after[T](rows: Iterable[T], n: int | None) -> Iterator[T]:
    """Hand on the rows one by one, and kill the process when the writer asks for row n + 1.

    In:  the rows, and n: how many rows may pass (None: all of them, no crash).
    Out: the same rows, as a generator (they are handed on only when the writer asks).
    The crash is os._exit(CRASH_EXIT_CODE): the process stops at once, as with `kill -9` or a
    power cut. No `except`, no `finally`, no `with` block gets to clean up, and Python does not
    even write out what it still keeps in memory for an open file. That is the point: a test
    of a crash must not let the code tidy up first. Only the command line uses it (--crash-after);
    tests start it in a separate process, so that pytest itself survives.
    """
    for count, row in enumerate(rows):
        if n is not None and count == n:
            # One line in the log first, so that a person reading it knows the crash was on
            # purpose. (A real crash writes nothing.) The handlers write each line at once.
            log.critical("simulated crash after %d rows (exit code %d)", n, CRASH_EXIT_CODE)
            os._exit(CRASH_EXIT_CODE)
        yield row


# ---------------------------------------------------------------------------------------------
# 5. Loads into PostgreSQL that can be repeated.
# ---------------------------------------------------------------------------------------------

# The table the orders pipeline can load into: one row per item, the key (order_id,
# order_item_id) as primary key (the conflict target of the upsert), and the day of the
# partition the row came from, so that "replace the day" knows which rows are the day's.
ORDERS_TABLE = "pipeline.order_items"
ORDERS_KEY = ["order_id", "order_item_id"]
ORDERS_TABLE_SQL = """
CREATE SCHEMA IF NOT EXISTS pipeline;
CREATE TABLE IF NOT EXISTS pipeline.order_items (
    order_id                 text          NOT NULL,
    order_item_id            integer       NOT NULL,
    customer_id              text          NOT NULL,
    order_status             text          NOT NULL,
    order_purchase_timestamp timestamp     NOT NULL,
    product_id               text          NOT NULL,
    seller_id                text          NOT NULL,
    price                    numeric(10,2) NOT NULL,
    freight_value            numeric(10,2) NOT NULL,
    item_total               numeric(10,2) NOT NULL,
    source_file              text          NOT NULL,
    day                      date          NOT NULL,
    PRIMARY KEY (order_id, order_item_id)
);
CREATE INDEX IF NOT EXISTS order_items_day ON pipeline.order_items (day);
"""
# The temporary table that holds the day's rows during one load. ON COMMIT DROP: PostgreSQL
# deletes it by itself when the transaction ends.
BATCH = "order_batch"


def load_day(
    conn,
    table: str,
    columns: list[str],
    key: list[str],
    day: date,
    rows: Iterable[dict],
    how: str = "upsert",
) -> table_sync.UpsertResult:
    """Load the rows of one day into `table`, so that loading the same day again changes nothing.

    In:  an open psycopg connection; the table (it must have a column "day" and a primary key
         on `key`); all columns to load except "day"; the key; the day; the rows (dictionaries
         with those columns, values as text, as in the lake's CSV files); and how:
           "upsert"   INSERT ... ON CONFLICT DO UPDATE, only for rows that changed
                      ('Duplicates and upserts'): new keys are inserted, changed rows updated,
                      equal rows not touched. A row that is no longer in the day's data STAYS.
           "replace"  DELETE every row of the day, then INSERT the day's rows: the partition
                      overwrite of the lake, done inside the table. Rows gone from the day's
                      data go from the table too.
    Out: an UpsertResult (inserted, updated, deleted). For "replace", every row counts as
         deleted and inserted again.
    Nothing is committed here: the caller commits, so the whole load (batch, delete, insert)
    is one transaction, and a crash in the middle leaves the table as it was.
    """
    if how not in ("upsert", "replace"):
        raise ValueError(f"unknown way {how!r}: use 'upsert' or 'replace'")
    names = [table_sync.name(column) for column in [*columns, "day"]]  # refuse odd names
    listed = ", ".join(names)
    # 1. A temporary table with the same columns, filled with COPY (the fast bulk load of 'Meet
    #    the data'). The text values are turned into numbers and times by PostgreSQL itself.
    #    (A batch left by an earlier load in the same transaction is dropped first; pg_temp.
    #    names the session's own temporary tables, so a real table can never be dropped here.)
    conn.execute(f"DROP TABLE IF EXISTS pg_temp.{table_sync.name(BATCH)}")
    conn.execute(
        f"CREATE TEMP TABLE {table_sync.name(BATCH)} "
        f"(LIKE {table_sync.name(table)} INCLUDING DEFAULTS) ON COMMIT DROP"
    )
    copy_sql = f"COPY {BATCH} ({listed}) FROM STDIN"
    with conn.cursor() as cursor, cursor.copy(copy_sql) as copy:
        for row in rows:
            copy.write_row([*(row[column] for column in columns), day])
    # 2. Move the batch into the table.
    if how == "upsert":
        # The upsert of 'Duplicates and upserts': ON CONFLICT on the key, and an update only
        # where a value IS DISTINCT FROM the stored one.
        return table_sync.upsert(conn, table, BATCH, key, names)
    deleted = conn.execute(f"DELETE FROM {table_sync.name(table)} WHERE day = %s", (day,)).rowcount
    inserted = conn.execute(f"INSERT INTO {table} ({listed}) SELECT {listed} FROM {BATCH}").rowcount
    return table_sync.UpsertResult(inserted=inserted, updated=0, deleted=deleted)


def load_orders_day(conn, lake: Path, day: date, how: str = "upsert") -> table_sync.UpsertResult:
    """Load the lake's orders of one day (orders/day=YYYY-MM-DD/orders.csv) into
    pipeline.order_items, creating the table if needed. Does not commit (see load_day)."""
    # Imported here, not at the top: orders_pipeline imports this module, and two modules that
    # import each other at the top can meet each other half-loaded.
    from orbit.pipelines.orders_pipeline import GOOD_COLUMNS

    path = partition_dir(lake / "orders", day) / "orders.csv"
    with path.open(newline="", encoding="utf-8") as file:
        rows = list(csv.DictReader(file))
    conn.execute(ORDERS_TABLE_SQL)
    return load_day(conn, ORDERS_TABLE, list(GOOD_COLUMNS), ORDERS_KEY, day, rows, how)


# ---------------------------------------------------------------------------------------------
# The terminal.
# ---------------------------------------------------------------------------------------------


def main(argv: list[str] | None = None) -> int:
    """The command line: checksums, or load-db DAY. Returns the exit code (0: it worked)."""
    parser = argparse.ArgumentParser(description="Idempotent writes of Orbit's pipelines.")
    commands = parser.add_subparsers(dest="command", required=True)
    sums = commands.add_parser("checksums", help="the checksum of every file under the lake")
    sums.add_argument("--lake", type=Path, default=LAKE)
    db = commands.add_parser("load-db", help="load one day of orders into PostgreSQL")
    db.add_argument("day", type=date.fromisoformat, help="such as 2018-08-01")
    db.add_argument("--lake", type=Path, default=LAKE)
    db.add_argument("--how", choices=["upsert", "replace"], default="upsert")
    args = parser.parse_args(argv)

    if args.command == "checksums":
        if not args.lake.is_dir():
            print(f"no such folder: {args.lake}", file=sys.stderr)
            return 1
        for name, digest in checksums(args.lake).items():
            print(f"{digest}  {name}")  # the same form as the command sha256sum
        print(f"fingerprint of the whole lake: {fingerprint(args.lake)}")
        return 0

    from orbit.data.shop_db import connect  # needs psycopg and the database: only here

    # The `with` block commits at its end, if nothing raised: the whole load is one transaction.
    with connect() as conn:
        result = load_orders_day(conn, args.lake, args.day, args.how)
        total = conn.execute(
            f"SELECT count(*) FROM {ORDERS_TABLE} WHERE day = %s", (args.day,)
        ).fetchone()[0]
    print(
        f"load-db {args.day} how={args.how}: inserted={result.inserted} "
        f"updated={result.updated} deleted={result.deleted} rows of the day now={total}"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
