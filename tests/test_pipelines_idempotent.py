"""Tests for 'Idempotency: safe to run twice': a second run, or ten, must change nothing.

What is checked:
    - the pieces of orbit.pipelines.idempotent: day partitions, the atomic write (an error in
      the middle leaves the old file and no temporary file), checksums;
    - the orders pipeline as a whole: one run and ten runs leave the same bytes; a corrected
      drop replaces its day completely and touches no other day; a refused drop leaves the
      day as it was;
    - a crash halfway: the process is killed after 5 rows (in a separate process, so that
      pytest survives); with the old load (append) half a day stays and a re-run doubles it,
      with the new load (replace) the day is untouched and a re-run ends exactly as one clean
      run;
    - check_dataset(), the data test across all files of the dataset;
    - the loads into PostgreSQL (upsert, replace the day), in temporary tables, skipped when no
      database answers.

How to run it, from the project folder (~/orbit):

    uv run pytest tests/test_pipelines_idempotent.py

Words used below:
    idempotent     the same result however many times it runs
    partition      one day of a dataset, in its own folder day=YYYY-MM-DD
    fingerprint    one checksum for all the files of a folder (idempotent.fingerprint)
    tmp_path       a fixture pytest provides: a new empty folder for each test
Nothing here writes into data/, and nothing needs the network or the real Olist files.
"""

import csv
import subprocess
import sys
from datetime import date
from pathlib import Path

import pytest

from orbit.pipelines import idempotent
from orbit.pipelines import orders_pipeline as op

DAY = date(2018, 8, 1)
# One good row of a drop, as text (the same row as in the other tests of the pipeline).
GOOD = {
    "order_id": "9bd46627fb3249657cec3b1320aea004",
    "order_item_id": "1",
    "customer_id": "a35d47ce1242f49f967829e717bdade4",
    "order_status": "delivered",
    "order_purchase_timestamp": "2018-08-01 00:02:17",
    "product_id": "e7d5464b94c9a5963f7c686fc80145ad",
    "seller_id": "c60b801f2d52c7f7f91de00870882a75",
    "price": "149.00",
    "freight_value": "8.30",
}


def write_drop(folder: Path, day: date, items: int, price: str = "149.00") -> Path:
    """Write a drop of `items` good rows (one order, items 1, 2, ...) for `day` into `folder`.
    Out: the file, orders_YYYY-MM-DD.csv."""
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"orders_{day.isoformat()}.csv"
    stamp = f"{day.isoformat()} 00:02:17"
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow(op.COLUMNS)
        for item in range(1, items + 1):
            row = {**GOOD, "order_item_id": str(item), "order_purchase_timestamp": stamp}
            row["order_id"] = f"{day:%Y%m%d}" + GOOD["order_id"][8:]  # another order each day
            row["price"] = price
            writer.writerow([row[column] for column in op.COLUMNS])
    return path


def read_rows(path: Path) -> list[dict]:
    with path.open(newline="", encoding="utf-8") as file:
        return list(csv.DictReader(file))


def run_command(*args: str) -> subprocess.CompletedProcess:
    """Run the pipeline's command line in a separate Python process (needed for a crash on
    purpose: os._exit would end pytest itself). Out: the finished process, with its exit code."""
    command = [sys.executable, "-m", "orbit.pipelines.orders_pipeline", *args]
    # check=False: a non-zero exit code is what some tests expect, not an error of the test.
    return subprocess.run(command, check=False, capture_output=True, text=True, timeout=60)


# --- the pieces: partitions, the atomic write, checksums ---------------------------------------


def test_a_partition_folder_names_its_day(tmp_path):
    folder = idempotent.partition_dir(tmp_path / "orders", DAY)
    assert folder == tmp_path / "orders" / "day=2018-08-01"
    assert idempotent.partition_day(folder) == DAY
    for other in ("orders", "day=", "day=yesterday", "month=2018-08"):
        assert idempotent.partition_day(tmp_path / other) is None


def test_an_atomic_write_replaces_the_whole_file(tmp_path):
    path = tmp_path / "day=2018-08-01" / "orders.csv"  # the folder does not exist yet
    assert idempotent.write_csv_atomic(path, ("a", "b"), [{"a": 1, "b": 2}, {"a": 3, "b": 4}]) == 2
    assert idempotent.write_csv_atomic(path, ("a", "b"), [{"a": 5, "b": 6}]) == 1
    assert path.read_text(encoding="utf-8").splitlines() == ["a,b", "5,6"]  # not added: replaced
    assert idempotent.write_csv_atomic(path, ("a", "b"), []) == 0
    assert path.read_text(encoding="utf-8").splitlines() == ["a,b"]  # an empty day replaces too
    assert sorted(p.name for p in path.parent.iterdir()) == ["orders.csv"]  # nothing else left


def failing_rows(good: int):
    """Rows that break down after `good` rows: a generator that raises in the middle."""
    for n in range(good):
        yield {"a": n, "b": n}
    raise OSError("No space left on device")  # what a full disk says


def test_an_error_while_writing_leaves_the_old_file_and_no_temporary_file(tmp_path):
    path = tmp_path / "orders.csv"
    idempotent.write_csv_atomic(path, ("a", "b"), [{"a": "old", "b": "file"}])
    before = path.read_bytes()
    with pytest.raises(OSError, match="No space"):
        idempotent.write_csv_atomic(path, ("a", "b"), failing_rows(5))
    assert path.read_bytes() == before
    assert list(tmp_path.iterdir()) == [path]


def test_an_error_on_the_first_write_leaves_no_file_at_all(tmp_path):
    path = tmp_path / "new" / "orders.csv"
    with pytest.raises(OSError):
        idempotent.write_csv_atomic(path, ("a", "b"), failing_rows(5))
    assert list(path.parent.iterdir()) == []


def test_the_next_write_removes_the_leftovers_of_a_killed_run(tmp_path):
    path = tmp_path / "orders.csv"
    leftover = tmp_path / f".orders.csv{idempotent.TEMP_MARK}dead1234"
    leftover.write_text("half a file", encoding="utf-8")
    other = tmp_path / f".rejected.csv{idempotent.TEMP_MARK}dead1234"  # another file's: kept
    other.write_text("not ours", encoding="utf-8")
    assert idempotent.leftovers(path) == [leftover]
    idempotent.write_csv_atomic(path, ("a",), [{"a": 1}])
    assert not leftover.exists() and other.exists()


def test_checksums_see_every_byte_and_every_file(tmp_path):
    (tmp_path / "x").mkdir()
    (tmp_path / "x" / "a.csv").write_bytes(b"a\n1\n")
    first = idempotent.checksums(tmp_path)
    assert list(first) == ["x/a.csv"] and len(first["x/a.csv"]) == 64
    print_once = idempotent.fingerprint(tmp_path)
    assert idempotent.fingerprint(tmp_path) == print_once  # the same files, the same print
    (tmp_path / "x" / "a.csv").write_bytes(b"a\n2\n")  # one byte changed
    assert idempotent.fingerprint(tmp_path) != print_once
    (tmp_path / "x" / "a.csv").write_bytes(b"a\n1\n")
    (tmp_path / ".a.csv.tmp-1").write_bytes(b"")  # an extra file, even an empty hidden one
    assert idempotent.fingerprint(tmp_path) != print_once


# --- the pipeline: run once = run ten times ------------------------------------------------------


def test_ten_runs_leave_the_same_bytes_as_one(tmp_path):
    source = write_drop(tmp_path / "drops", DAY, 20)
    lake = tmp_path / "lake"
    first = op.run(source, lake=lake)
    once = idempotent.checksums(lake)
    assert list(once) == [
        "orders/day=2018-08-01/orders.csv",
        "orders_rejected/day=2018-08-01/orders_rejected.csv",
    ]
    for _ in range(9):
        again = op.run(source, lake=lake)
    assert idempotent.checksums(lake) == once
    assert (again.rows_in, again.rows_good, again.good_path) == (20, 20, first.good_path)
    assert op.check_dataset(lake / "orders") == []


def test_the_old_load_doubles_every_row_on_a_second_run(tmp_path):
    """Why the load changed: mode="append", the load of 'A small pipeline', is not idempotent."""
    source = write_drop(tmp_path / "drops", DAY, 20)
    lake = tmp_path / "lake"
    op.run(source, lake=lake, mode="append")
    op.run(source, lake=lake, mode="append")
    assert len(read_rows(lake / "orders" / "orders.csv")) == 40
    problems = op.check_dataset(lake / "orders")
    assert [problem for _, _, problem in problems] == ["duplicate_key"] * 20


def test_a_corrected_drop_replaces_its_day_and_no_other(tmp_path):
    lake = tmp_path / "lake"
    other_day = date(2018, 8, 2)
    op.run(write_drop(tmp_path / "drops", other_day, 10), lake=lake)
    other = idempotent.checksums(lake / "orders" / "day=2018-08-02")
    # The first drop of 1 August has 20 good rows and one rejected (a negative price).
    source = write_drop(tmp_path / "drops", DAY, 20)
    with source.open("a", newline="", encoding="utf-8") as file:
        csv.writer(file).writerow(["fake" + "0" * 28, *list(GOOD.values())[1:7], "-1", "8.30"])
    assert op.run(source, lake=lake).rows_rejected == 1
    # The corrected drop: 15 rows, other prices, nothing rejected.
    fixed = write_drop(tmp_path / "fixed", DAY, 15, price="99.90")
    result = op.run(fixed, lake=lake)
    good = read_rows(result.good_path)
    assert len(good) == 15 and {row["price"] for row in good} == {"99.90"}
    assert read_rows(result.rejected_path) == []  # the old rejected row is gone too
    assert idempotent.checksums(lake / "orders" / "day=2018-08-02") == other  # untouched
    assert op.check_dataset(lake / "orders") == []


def test_a_refused_drop_leaves_the_day_as_it_was(tmp_path):
    lake = tmp_path / "lake"
    op.run(write_drop(tmp_path / "drops", DAY, 20), lake=lake)
    before = idempotent.checksums(lake)
    bad = write_drop(tmp_path / "bad", DAY, 0)  # a header and no rows: the file is refused
    with pytest.raises(op.PipelineError):
        op.run(bad, lake=lake)
    assert idempotent.checksums(lake) == before


def test_an_unknown_mode_fails_before_anything_is_written(tmp_path):
    source = write_drop(tmp_path / "drops", DAY, 3)
    with pytest.raises(ValueError, match="unknown mode"):
        op.run(source, lake=tmp_path / "lake", mode="overwrite")
    assert not (tmp_path / "lake").exists()


# --- a crash halfway, then a re-run -------------------------------------------------------------


def test_a_crash_with_the_old_load_leaves_half_a_day_and_a_rerun_doubles_it(tmp_path):
    source = write_drop(tmp_path / "drops", DAY, 400)  # big enough to pass Python's file buffer
    lake, log = tmp_path / "lake", tmp_path / "pipeline.log"
    common = ["--log-file", str(log), "run", str(source), "--lake", str(lake), "--mode", "append"]
    crashed = run_command(*common, "--crash-after", "200")
    assert crashed.returncode == idempotent.CRASH_EXIT_CODE
    stored = read_rows(lake / "orders" / "orders.csv")
    # Some rows reached the disk, not all of them: the rest were still in Python's memory.
    assert 0 < len(stored) <= 200
    assert op.check_dataset(lake / "orders") == []  # and the half day looks perfectly valid
    assert run_command(*common).returncode == 0
    assert len(read_rows(lake / "orders" / "orders.csv")) == len(stored) + 400


def test_a_crash_with_the_new_load_changes_nothing_and_a_rerun_ends_as_one_clean_run(tmp_path):
    source = write_drop(tmp_path / "drops", DAY, 400)
    clean = tmp_path / "clean"
    op.run(source, lake=clean)
    lake, log = tmp_path / "lake", tmp_path / "pipeline.log"
    common = ["--log-file", str(log), "run", str(source), "--lake", str(lake)]

    # 1. A crash on the very first run: no file under the real name, only a temporary one.
    assert run_command(*common, "--crash-after", "200").returncode == idempotent.CRASH_EXIT_CODE
    day = lake / "orders" / "day=2018-08-01"
    assert not (day / "orders.csv").exists()
    assert [path.name.startswith(".orders.csv.tmp-") for path in day.iterdir()] == [True]
    assert "simulated crash after 200 rows" in log.read_text(encoding="utf-8")

    # 2. The re-run: exactly the files and bytes of one clean run, the leftover removed.
    assert run_command(*common).returncode == 0
    assert idempotent.checksums(lake) == idempotent.checksums(clean)

    # 3. A crash when the day is already there: the stored day stays exactly as it was.
    before = (day / "orders.csv").read_bytes()
    assert run_command(*common, "--crash-after", "10").returncode == idempotent.CRASH_EXIT_CODE
    assert (day / "orders.csv").read_bytes() == before
    problems = op.check_dataset(lake / "orders")
    assert [problem for _, _, problem in problems] == ["leftover_temp_file"]
    assert run_command(*common).returncode == 0
    assert idempotent.checksums(lake) == idempotent.checksums(clean)


# --- the data test across the whole dataset -----------------------------------------------------


def test_check_dataset_finds_problems_across_days(tmp_path):
    lake = tmp_path / "lake"
    op.run(write_drop(tmp_path / "drops", DAY, 3), lake=lake)
    dataset = lake / "orders"
    # A row of 1 August copied by hand into the folder of 2 August: a key on two days, and a
    # row in the wrong day's folder (it breaks two rules; check_dataset gives the first).
    row = read_rows(dataset / "day=2018-08-01" / "orders.csv")[0]
    wrong = idempotent.partition_dir(dataset, date(2018, 8, 2)) / "orders.csv"
    idempotent.write_csv_atomic(wrong, op.GOOD_COLUMNS, [row, {**row, "order_item_id": "9"}])
    assert op.check_dataset(dataset) == [
        ("day=2018-08-02/orders.csv", 2, "duplicate_key"),
        ("day=2018-08-02/orders.csv", 3, "wrong_partition"),
    ]


def test_check_dataset_without_files_raises(tmp_path):
    with pytest.raises(FileNotFoundError):
        op.check_dataset(tmp_path)


# --- PostgreSQL: upsert and "replace the day" (skipped without a database) ----------------------


def database_answers() -> bool:
    """Is there a PostgreSQL that answers, with the password in .env?"""
    import psycopg

    from orbit.data.shop_db import connect

    try:
        with connect(connect_timeout=3) as conn:
            conn.execute("SELECT 1")
        return True
    except (psycopg.Error, OSError, SystemExit):  # no server, no password in .env ...
        return False


needs_db = pytest.mark.skipif(not database_answers(), reason="no PostgreSQL reachable")


@pytest.fixture
def conn():
    """A connection whose changes are all thrown away: TEMPORARY tables, and a rollback."""
    from orbit.data.shop_db import connect

    with connect() as connection:
        connection.execute(
            "CREATE TEMP TABLE test_items (order_id text, order_item_id integer, "
            "price numeric(10,2), day date NOT NULL, PRIMARY KEY (order_id, order_item_id))"
        )
        yield connection
        connection.rollback()


def items(*prices: str) -> list[dict]:
    return [{"order_id": "o1", "order_item_id": str(n), "price": p} for n, p in enumerate(prices)]


@needs_db
@pytest.mark.parametrize("how", ["upsert", "replace"])
def test_loading_the_same_day_twice_leaves_the_same_table(conn, how):
    columns, key = ["order_id", "order_item_id", "price"], ["order_id", "order_item_id"]

    def load(rows):
        result = idempotent.load_day(conn, "test_items", columns, key, DAY, rows, how)
        table = conn.execute("SELECT order_item_id, price::text FROM test_items ORDER BY 1")
        return result, table.fetchall()

    first, table = load(items("1.00", "2.00", "3.00"))
    assert (first.inserted, first.updated, first.deleted) == (3, 0, 0)
    second, again = load(items("1.00", "2.00", "3.00"))
    assert again == table == [(0, "1.00"), (1, "2.00"), (2, "3.00")]
    # The upsert touches nothing on a second load; "replace" deletes and inserts the day again.
    assert (second.inserted, second.deleted) == ((0, 0) if how == "upsert" else (3, 3))


@needs_db
def test_an_upsert_keeps_a_row_that_left_the_day_and_replace_removes_it(conn):
    columns, key = ["order_id", "order_item_id", "price"], ["order_id", "order_item_id"]
    idempotent.load_day(conn, "test_items", columns, key, DAY, items("1.00", "2.00"), "upsert")
    corrected = items("1.50")  # item 1 is gone from the day, item 0 has a new price
    result = idempotent.load_day(conn, "test_items", columns, key, DAY, corrected, "upsert")
    assert (result.inserted, result.updated, result.deleted) == (0, 1, 0)
    assert conn.execute("SELECT count(*) FROM test_items").fetchone()[0] == 2  # item 1 stayed
    result = idempotent.load_day(conn, "test_items", columns, key, DAY, corrected, "replace")
    assert (result.inserted, result.deleted) == (1, 2)
    assert conn.execute("SELECT count(*) FROM test_items").fetchone()[0] == 1


def test_an_unknown_way_to_load_is_refused():
    with pytest.raises(ValueError, match="unknown way"):
        idempotent.load_day(None, "t", ["a"], ["a"], DAY, [], how="merge")
