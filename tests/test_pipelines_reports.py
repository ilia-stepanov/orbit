"""Tests for 'Row store or column store?': the lake's Parquet files and the reports in DuckDB.

What is checked, on tiny files written into pytest's tmp_path (no database, no network, no
file of data/):
    - the orders pipeline with parquet=True writes orders.parquet next to orders.csv, with
      real types (whole numbers, times, exact decimals), the same rows, and the same bytes on
      every run (idempotent); a later run without --parquet keeps the day's Parquet file in
      step; parquet with mode "append" is refused; a crash leaves the old Parquet file;
    - the backfill: one clean drop per day of the shop's files, no made-up broken rows, both
      files per day;
    - the rides' Parquet file: the types, the order of the rows, the row groups of the size
      asked for;
    - the reports: DuckDB's answers equal sums computed by hand in Python, the partition
      filter skips the other days, the profile counts files and bytes, the command line.

How to run it, from the project folder (~/orbit):

    uv run pytest tests/test_pipelines_reports.py

Words used below:
    Parquet     a file format that stores a table column by column, with types
    DuckDB      a database that runs inside the Python process and reads Parquet files
    partition   one day (or month) of a dataset, in its own folder day=YYYY-MM-DD
    tmp_path    a fixture pytest provides: a new empty folder for each test
"""

import csv
import subprocess
import sys
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq
import pytest

from orbit.pipelines import idempotent, reports, rides_stream
from orbit.pipelines import orders_pipeline as op

DAY = date(2018, 8, 1)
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


def write_drop(folder: Path, day: date, prices: list[str]) -> Path:
    """Write a drop for `day` with one item per price (one order, items 1, 2, ...)."""
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"orders_{day.isoformat()}.csv"
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow(op.COLUMNS)
        for item, price in enumerate(prices, start=1):
            row = {**GOOD, "order_item_id": str(item), "price": price}
            row["order_purchase_timestamp"] = f"{day.isoformat()} 10:{item % 60:02d}:00"
            row["order_id"] = f"{day:%Y%m%d}" + GOOD["order_id"][8:]
            writer.writerow([row[column] for column in op.COLUMNS])
    return path


def read_csv(path: Path) -> list[dict]:
    with path.open(newline="", encoding="utf-8") as file:
        return list(csv.DictReader(file))


# --- the orders' Parquet file -------------------------------------------------------------------


def test_parquet_holds_the_same_rows_as_the_csv_with_real_types(tmp_path):
    source = write_drop(tmp_path / "drops", DAY, ["149.00", "10.5", "0.10"])
    result = op.run(source, lake=tmp_path / "lake", parquet=True)
    assert result.parquet_path == result.good_path.with_name("orders.parquet")
    table = pq.read_table(result.parquet_path)
    assert table.schema == op.orders_arrow_schema()
    assert table.schema.field("price").type == pa.decimal128(10, 2)
    assert table.schema.field("order_purchase_timestamp").type == pa.timestamp("us")
    assert "day" not in table.schema.names  # the day lives in the folder's name
    stored = read_csv(result.good_path)
    rows = table.to_pylist()
    assert len(rows) == len(stored) == 3
    assert rows[1]["price"] == Decimal("10.50")  # quantized by transform(), kept exact
    assert rows[2]["item_total"] == Decimal("8.40")  # 0.10 + 8.30, no float error
    assert rows[0]["order_item_id"] == 1
    assert rows[0]["order_purchase_timestamp"] == datetime(2018, 8, 1, 10, 1)
    assert [r["order_id"] for r in rows] == [r["order_id"] for r in stored]


def test_without_parquet_nothing_changes(tmp_path):
    """The default run writes what it wrote before this page: two CSV files, no Parquet."""
    source = write_drop(tmp_path / "drops", DAY, ["149.00"])
    result = op.run(source, lake=tmp_path / "lake")
    assert result.parquet_path is None
    assert sorted(p.name for p in result.good_path.parent.iterdir()) == ["orders.csv"]


def test_parquet_is_the_same_bytes_on_every_run(tmp_path):
    source = write_drop(tmp_path / "drops", DAY, ["149.00", "20.00"])
    lake = tmp_path / "lake"
    op.run(source, lake=lake, parquet=True)
    once = idempotent.checksums(lake)
    for _ in range(3):
        op.run(source, lake=lake, parquet=True)
    assert idempotent.checksums(lake) == once
    assert any(name.endswith("orders.parquet") for name in once)


def test_a_run_without_parquet_keeps_an_existing_parquet_file_in_step(tmp_path):
    lake = tmp_path / "lake"
    op.run(write_drop(tmp_path / "old", DAY, ["149.00", "20.00"]), lake=lake, parquet=True)
    # A corrected drop of the same day, run WITHOUT --parquet: one item gone, one price changed.
    result = op.run(write_drop(tmp_path / "new", DAY, ["99.90"]), lake=lake)
    assert result.parquet_path is not None  # rewritten anyway, because one was there
    rows = pq.read_table(result.parquet_path).to_pylist()
    assert [r["price"] for r in rows] == [Decimal("99.90")]


def test_parquet_with_append_is_refused_before_anything_is_written(tmp_path):
    source = write_drop(tmp_path / "drops", DAY, ["149.00"])
    with pytest.raises(ValueError, match="parquet"):
        op.run(source, lake=tmp_path / "lake", mode="append", parquet=True)
    assert not (tmp_path / "lake").exists()


def test_an_error_while_writing_parquet_leaves_the_old_file(tmp_path):
    path = tmp_path / "day=2018-08-01" / "orders.parquet"
    good = op.transform({**GOOD}, "orders_2018-08-01.csv")
    op.write_orders_parquet(path, [good])
    before = path.read_bytes()
    broken = dict(good, price="not a price")  # Decimal() raises while the columns are built
    with pytest.raises(ArithmeticError):
        op.write_orders_parquet(path, [good, broken])
    assert path.read_bytes() == before
    assert sorted(p.name for p in path.parent.iterdir()) == ["orders.parquet"]


def test_a_crash_leaves_the_old_parquet_file_and_a_rerun_ends_as_one_clean_run(tmp_path):
    source = write_drop(tmp_path / "drops", DAY, [f"{n}.00" for n in range(1, 401)])
    clean, lake = tmp_path / "clean", tmp_path / "lake"
    op.run(source, lake=clean, parquet=True)
    op.run(source, lake=lake, parquet=True)
    parquet_file = lake / "orders" / "day=2018-08-01" / "orders.parquet"
    before = parquet_file.read_bytes()
    command = [sys.executable, "-m", "orbit.pipelines.orders_pipeline",
               "--log-file", str(tmp_path / "log"), "run", str(source), "--lake", str(lake)]  # fmt: skip
    crashed = subprocess.run([*command, "--crash-after", "10"], capture_output=True, check=False)
    assert crashed.returncode == idempotent.CRASH_EXIT_CODE
    assert parquet_file.read_bytes() == before
    assert subprocess.run(command, capture_output=True, check=False).returncode == 0
    assert idempotent.checksums(lake) == idempotent.checksums(clean)


# --- the backfill -------------------------------------------------------------------------------


@pytest.fixture
def tiny_shop(tmp_path: Path) -> Path:
    """The two Olist files, made up and tiny: orders on 2017-01-05 (2 orders, 3 items),
    2017-01-07 (1 order, 1 item) and 2018-08-01 (1 order, outside the backfill below)."""
    raw = tmp_path / "raw"
    raw.mkdir()
    orders = [["order_id", "customer_id", "order_status", "order_purchase_timestamp"],
              ["a" * 32, "c" * 32, "delivered", "2017-01-05 09:00:00"],
              ["b" * 32, "c" * 32, "shipped", "2017-01-05 08:00:00"],
              ["d" * 32, "c" * 32, "delivered", "2017-01-07 12:00:00"],
              ["e" * 32, "c" * 32, "delivered", "2018-08-01 12:00:00"]]  # fmt: skip
    items = [["order_id", "order_item_id", "product_id", "seller_id", "shipping_limit_date",
              "price", "freight_value"],
             ["a" * 32, "1", "p" * 32, "s" * 32, "2017-01-09 00:00:00", "10.00", "1.00"],
             ["a" * 32, "2", "p" * 32, "s" * 32, "2017-01-09 00:00:00", "20.00", "1.00"],
             ["b" * 32, "1", "p" * 32, "s" * 32, "2017-01-09 00:00:00", "5.50", "2.25"],
             ["d" * 32, "1", "p" * 32, "s" * 32, "2017-01-09 00:00:00", "7.00", "0.00"],
             ["e" * 32, "1", "p" * 32, "s" * 32, "2018-08-03 00:00:00", "9.00", "1.00"]]  # fmt: skip
    for name, rows in (
        ("olist_orders_dataset.csv", orders),
        ("olist_order_items_dataset.csv", items),
    ):
        with (raw / name).open("w", newline="", encoding="utf-8") as file:
            csv.writer(file).writerows(rows)
    return raw


def test_history_drops_write_one_clean_file_per_day_with_orders(tmp_path, tiny_shop):
    paths = op.history_drops(date(2017, 1, 1), date(2017, 12, 31), tiny_shop, tmp_path / "h")
    assert [p.name for p in paths] == ["orders_2017-01-05.csv", "orders_2017-01-07.csv"]
    rows = read_csv(paths[0])
    assert len(rows) == 3  # no made-up broken rows
    assert [r["order_id"][0] for r in rows] == ["b", "a", "a"]  # sorted by purchase time


def test_backfill_fills_the_lake_with_both_files_per_day(tmp_path, tiny_shop):
    lake = tmp_path / "lake"
    results, failed = op.backfill(date(2017, 1, 1), date(2017, 12, 31), lake, tiny_shop,
                                  tmp_path / "h")  # fmt: skip
    assert failed == []
    assert [(r.day, r.rows_good, r.rows_rejected) for r in results] == [
        (date(2017, 1, 5), 3, 0),
        (date(2017, 1, 7), 1, 0),
    ]
    for day in ("2017-01-05", "2017-01-07"):
        folder = lake / "orders" / f"day={day}"
        assert sorted(p.name for p in folder.iterdir()) == ["orders.csv", "orders.parquet"]
    once = idempotent.checksums(lake)
    op.backfill(date(2017, 1, 1), date(2017, 12, 31), lake, tiny_shop, tmp_path / "h")
    assert idempotent.checksums(lake) == once  # a backfill is idempotent too


def test_backfill_command(tmp_path, tiny_shop):
    lake = tmp_path / "lake"
    code = op.main(["--log-file", str(tmp_path / "log"), "backfill", "2017-01-01", "2017-01-31",
                    "--lake", str(lake), "--raw", str(tiny_shop), "--drops", str(tmp_path / "h")])  # fmt: skip
    assert code == 0
    assert "backfill done" in (tmp_path / "log").read_text(encoding="utf-8")


# --- the rides' Parquet file --------------------------------------------------------------------


def write_rides_csv(path: Path, count: int) -> list[list[str]]:
    """Write `count` made-up good rides, one minute apart from 2019-01-01 00:00, sorted by
    pickup time. Out: the rows written (lists of 19 texts)."""
    rows = []
    for n in range(count):
        pickup = f"2019-01-{1 + n // 1440:02d} {n // 60 % 24:02d}:{n % 60:02d}:00"
        rows.append(["2", pickup, pickup, "1", "1.5", "1", "N", str(100 + n % 3), "7", "1",
                     f"{5 + n}.50", "0.5", "0.5", "0", "0", "0.3", f"{6 + n}.80", "", ""])  # fmt: skip
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow(rides_stream.COLUMNS)
        writer.writerows(rows)
    return rows


def test_rides_parquet_keeps_the_order_and_cuts_row_groups(tmp_path):
    source = tmp_path / "rides_2019-01.csv"
    write_rides_csv(source, 10)
    out = rides_stream.parquet_path(tmp_path / "lake", "2019-01")
    assert out == tmp_path / "lake" / "rides" / "month=2019-01" / "rides.parquet"
    assert rides_stream.write_parquet(source, out, row_group_rows=4) == 10
    meta = pq.ParquetFile(out).metadata
    assert [meta.row_group(i).num_rows for i in range(meta.num_row_groups)] == [4, 4, 2]
    table = pq.read_table(out)
    assert table.schema == rides_stream.rides_arrow_schema()
    pickups = table.column("tpep_pickup_datetime").to_pylist()
    assert pickups == sorted(pickups)
    assert table.column("total_amount").to_pylist()[3] == Decimal("9.80")
    assert table.column("airport_fee").null_count == 10  # empty in the CSV: null
    # Row groups of a sorted file cover short, separate stretches of time.
    first, second = meta.row_group(0).column(1).statistics, meta.row_group(1).column(1).statistics
    assert first.max < second.min


def test_rides_run_with_parquet(tmp_path):
    source = tmp_path / "yellow_2019-01.csv"
    write_rides_csv(source, 30)
    result = rides_stream.run(source, lake=tmp_path / "lake", run_size=7, tmp=tmp_path / "tmp",
                              zones_file=tmp_path / "none.csv", parquet=True)  # fmt: skip
    assert result.parquet_path == rides_stream.parquet_path(tmp_path / "lake", "2019-01")
    assert pq.read_metadata(result.parquet_path).num_rows == result.rows_good == 30


# --- the reports in DuckDB ----------------------------------------------------------------------


@pytest.fixture
def lake(tmp_path: Path) -> Path:
    """A lake with three days of orders (two in January 2017, one in February 2017, one in
    2018) as Parquet, and 3,000 rides of January 2019."""
    lake = tmp_path / "lake"
    for day, prices in (
        (date(2017, 1, 5), ["10.00", "20.00"]),
        (date(2017, 1, 9), ["5.25"]),
        (date(2017, 2, 1), ["100.00", "1.00", "2.00"]),
        (date(2018, 1, 1), ["999.00"]),
    ):
        op.run(write_drop(tmp_path / "drops", day, prices), lake=lake, parquet=True)
    rides_csv = tmp_path / "rides_2019-01.csv"
    write_rides_csv(rides_csv, 3000)
    rides_stream.write_parquet(rides_csv, rides_stream.parquet_path(lake, "2019-01"), 1000)
    return lake


def test_revenue_by_month_equals_the_sum_by_hand(lake):
    freight = Decimal("8.30")  # every item of write_drop pays 8.30 freight
    with reports.connect(lake) as con:
        answer = reports.revenue_by_month(con, 2017)
    assert answer == [
        ("2017-01", 3, Decimal("35.25") + 3 * freight),
        ("2017-02", 3, Decimal("103.00") + 3 * freight),
    ]


def test_the_day_filter_skips_the_other_files(lake):
    with reports.connect(lake) as con:
        sql = reports.REVENUE_SQL.format(first="2017-01-01", last="2017-02-01")
        measured = reports.profile(con, sql)
    assert measured["files"] == 2  # the two January days; February and 2018 never opened
    assert measured["bytes_read"] > 0
    assert measured["rows"] == 1


def test_rides_by_day_and_the_views(lake, tmp_path):
    zones = tmp_path / "zones.csv"
    zones.write_text(
        'LocationID,Borough,Zone,service_zone\n100,"Manhattan","Here","Yellow Zone"\n',
        encoding="utf-8",
    )
    with reports.connect(lake, zones_file=zones, threads=1) as con:
        days = reports.rides_by_day(con, "2019-01")
        top = reports.top_zones(con, "2019-01", n=2)
    assert [(d, n) for d, n, _ in days] == [(date(2019, 1, 1), 1440), (date(2019, 1, 2), 1440),
                                            (date(2019, 1, 3), 120)]  # fmt: skip
    # total_amount of ride n is 6.80 + n: the first day holds n = 0 .. 1439.
    assert days[0][2] == sum(Decimal("6.80") + n for n in range(1440))
    assert top == [(100, "Manhattan", "Here", 1000), (101, None, None, 1000)]


def test_a_month_must_be_written_as_a_month(lake):
    with reports.connect(lake) as con, pytest.raises(ValueError):
        reports.rides_by_day(con, "2019-01'; DROP TABLE x; --")


def test_connect_leaves_out_views_without_files(tmp_path):
    with reports.connect(tmp_path / "empty", zones_file=tmp_path / "none.csv") as con:
        names = [row[0] for row in con.sql("SELECT view_name FROM duckdb_views() "
                                          "WHERE NOT internal").fetchall()]  # fmt: skip
    assert names == []


def test_the_command_line(lake, capsys):
    assert reports.main(["revenue", "2017", "--lake", str(lake), "--profile"]) == 0
    printed = capsys.readouterr().out
    assert "2017-02" in printed and "bytes read" in printed and "2 rows" in printed
    assert reports.main(["sql", "SELECT count(*) AS rides FROM rides", "--lake", str(lake)]) == 0
    assert "3,000" in capsys.readouterr().out
    assert reports.main(["sql", "SELECT * FROM nowhere", "--lake", str(lake)]) == 1


def test_format_table_aligns_numbers():
    text = reports.format_table(["month", "items"], [("2017-01", 955), ("2017-02", 1951)])
    assert text.splitlines() == ["month    items", "-------  -----", "2017-01    955",
                                 "2017-02  1,951"]  # fmt: skip
