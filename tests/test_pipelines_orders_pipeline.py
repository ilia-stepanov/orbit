"""Tests for 'A small pipeline: read, check, write': orbit.pipelines.orders_pipeline.

Every test works on tiny files written into pytest's tmp_path (a fresh empty folder for each
test), so nothing here needs the shop's database, the real Olist files or the network, and
nothing is written into data/. 'Test the pipeline' adds many more tests, for the strange inputs.
"""

import csv
import logging
from collections import Counter
from datetime import date
from pathlib import Path

import pytest

from orbit.pipelines.orders_pipeline import (
    BREAKS,
    COLUMNS,
    GOOD_COLUMNS,
    REJECTED_COLUMNS,
    PipelineError,
    drop_day,
    main,
    make_drop,
    run,
    transform,
    validate_row,
)

DAY = date(2018, 8, 1)
# One good row, as the csv module reads it: every value is text.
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


def write_drop(folder: Path, rows: list[list[str]], name: str = "orders_2018-08-01.csv") -> Path:
    """Write a small drop file: the header, then the given lines."""
    path = folder / name
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow(COLUMNS)
        writer.writerows(rows)
    return path


def line(**changes: str) -> list[str]:
    """The values of the good row, with some of them changed."""
    return [changes.get(column, GOOD[column]) for column in COLUMNS]


def read(path: Path) -> list[dict]:
    with path.open(newline="", encoding="utf-8") as file:
        return list(csv.DictReader(file))


# --- the rules for one row --------------------------------------------------------------------


def test_good_row_has_no_reasons():
    assert validate_row(dict(GOOD), DAY) == []


@pytest.mark.parametrize(
    ("changes", "reason"),
    [
        ({"price": "-149.00"}, "negative:price"),
        ({"freight_value": "-8.30"}, "negative:freight_value"),
        ({"order_purchase_timestamp": ""}, "missing:order_purchase_timestamp"),
        ({"order_purchase_timestamp": "   "}, "missing:order_purchase_timestamp"),
        ({"order_id": ""}, "missing:order_id"),
        ({"price": "149,00"}, "not_a_number:price"),
        ({"price": "NaN"}, "not_a_number:price"),
        ({"price": "Infinity"}, "not_a_number:price"),
        ({"order_purchase_timestamp": "01/08/2018 00:02:17"}, "bad_timestamp"),
        ({"order_purchase_timestamp": "2017-08-01 00:02:17"}, "wrong_day"),
        ({"order_status": "lost"}, "unknown_status"),
        ({"order_item_id": "0"}, "bad_item_number"),
        ({"order_item_id": "one"}, "bad_item_number"),
    ],
)
def test_each_rule_gives_its_reason(changes, reason):
    assert validate_row({**GOOD, **changes}, DAY) == [reason]


def test_a_row_can_break_several_rules():
    row = {**GOOD, "price": "-1", "order_status": "lost"}
    assert validate_row(row, DAY) == ["negative:price", "unknown_status"]


def test_short_and_long_lines():
    short = {**GOOD, "price": None, "freight_value": None}  # what DictReader gives a short line
    long = {**GOOD, None: ["extra"]}  # and a line with one value too many
    assert validate_row(short, DAY) == ["wrong_field_count"]
    assert validate_row(long, DAY) == ["wrong_field_count"]


def test_untidy_but_correct_values_pass_and_are_repaired():
    row = {**GOOD, "order_status": " Delivered ", "price": " 149.5 "}
    assert validate_row(row, DAY) == []
    out = transform(row, "orders_2018-08-01.csv")
    assert list(out) == list(GOOD_COLUMNS)
    assert out["order_status"] == "delivered"
    assert out["price"] == "149.50"
    assert out["item_total"] == "157.80"  # 149.50 + 8.30, exact: Decimal, not float
    assert out["source_file"] == "orders_2018-08-01.csv"


def test_drop_day():
    assert drop_day(Path("x/orders_2018-08-01.csv")) == DAY
    for name in ("orders.csv", "orders_2018-13-45.csv", "items_2018-08-01.csv"):
        with pytest.raises(PipelineError):
            drop_day(Path(name))


# --- a whole run ------------------------------------------------------------------------------


def test_run_writes_good_and_rejected_rows(tmp_path):
    rows = [line(), line(order_item_id="2"), line(price="-5.00"), line(order_purchase_timestamp="")]
    rows += [line(order_item_id=str(n)) for n in range(3, 20)]  # 19 good, 2 bad: 9.5% rejected
    source = write_drop(tmp_path, rows)
    result = run(source, lake=tmp_path / "lake")

    assert (result.rows_in, result.rows_good, result.rows_rejected) == (21, 19, 2)
    assert result.reasons == Counter({"negative:price": 1, "missing:order_purchase_timestamp": 1})
    # The day's partition ('Idempotency: safe to run twice'; before it: lake/orders/orders.csv).
    assert result.good_path == tmp_path / "lake" / "orders" / "day=2018-08-01" / "orders.csv"
    good = read(result.good_path)
    rejected = read(result.rejected_path)
    assert len(good) == 19 and list(good[0]) == list(GOOD_COLUMNS)
    assert list(rejected[0]) == list(REJECTED_COLUMNS)
    assert [(r["line"], r["reasons"]) for r in rejected] == [
        ("4", "negative:price"),
        ("5", "missing:order_purchase_timestamp"),
    ]


def test_missing_file_stops_the_run_and_writes_nothing(tmp_path):
    with pytest.raises(FileNotFoundError):
        run(tmp_path / "orders_2018-08-01.csv", lake=tmp_path / "lake")
    assert not (tmp_path / "lake").exists()


@pytest.mark.parametrize(
    "content",
    [
        "",  # an empty file: no header at all
        ",".join(COLUMNS) + "\n",  # a header but no rows
        ",".join(COLUMNS).replace("price", "item_price") + "\n" + ",".join(line()) + "\n",
    ],
)
def test_a_wrong_file_stops_the_run_and_writes_nothing(tmp_path, content):
    source = tmp_path / "orders_2018-08-01.csv"
    source.write_text(content, encoding="utf-8")
    with pytest.raises(PipelineError):
        run(source, lake=tmp_path / "lake")
    assert not (tmp_path / "lake").exists()


def test_too_many_rejected_rows_stop_the_run(tmp_path):
    source = write_drop(tmp_path, [line(), line(price="-1"), line(price="x")])  # 2 of 3 bad
    with pytest.raises(PipelineError, match="2 of 3 rows"):
        run(source, lake=tmp_path / "lake")
    assert not (tmp_path / "lake").exists()
    # With a higher limit the same file passes.
    assert run(source, lake=tmp_path / "lake", max_rejected_share=0.7).rows_good == 1


# --- the drop file made from the shop's data --------------------------------------------------


def write_tiny_olist(raw: Path) -> None:
    """Two orders on DAY and one on another day, with their items, in Olist's two files."""
    raw.mkdir()
    orders = [
        ["order_id", "customer_id", "order_status", "order_purchase_timestamp"],
        ["a" * 32, "c" * 32, "delivered", "2018-08-01 10:00:00"],
        ["b" * 32, "d" * 32, "shipped", "2018-08-01 11:30:00"],
        ["e" * 32, "f" * 32, "delivered", "2018-08-02 09:00:00"],
    ]
    items = [
        ["order_id", "order_item_id", "product_id", "seller_id", "shipping_limit_date",
         "price", "freight_value"],
        ["a" * 32, "1", "p" * 32, "s" * 32, "2018-08-03 10:00:00", "58.90", "13.29"],
        ["a" * 32, "2", "q" * 32, "s" * 32, "2018-08-03 10:00:00", "10.00", "5.00"],
        ["b" * 32, "1", "p" * 32, "t" * 32, "2018-08-03 11:30:00", "239.90", "19.93"],
        ["e" * 32, "1", "p" * 32, "t" * 32, "2018-08-04 09:00:00", "99.00", "9.00"],
    ]  # fmt: skip
    for name, rows in (
        ("olist_orders_dataset.csv", orders),
        ("olist_order_items_dataset.csv", items),
    ):
        with (raw / name).open("w", newline="", encoding="utf-8") as file:
            csv.writer(file).writerows(rows)


def test_make_drop_adds_the_broken_rows_and_run_finds_each_one(tmp_path):
    write_tiny_olist(tmp_path / "raw")
    path = make_drop(DAY, raw=tmp_path / "raw", drops=tmp_path / "drops")
    assert path == tmp_path / "drops" / "orders_2018-08-01.csv"
    first = path.read_bytes()
    assert make_drop(DAY, raw=tmp_path / "raw", drops=tmp_path / "drops").read_bytes() == first

    # 3 real items + 11 broken rows: far above the 10% limit, so allow everything here.
    result = run(path, lake=tmp_path / "lake", max_rejected_share=1.0)
    assert (result.rows_in, result.rows_good, result.rows_rejected) == (3 + len(BREAKS), 3, 11)
    assert result.reasons == Counter(reason for _, reason in BREAKS)
    good = read(result.good_path)
    assert {row["order_id"][0] for row in good} == {"a", "b"}  # the order of 2 August is out
    assert all(not row["order_id"].startswith("fake") for row in good)


# --- logging and the command line -------------------------------------------------------------


def test_log_file_has_the_counts_and_main_fails_on_a_missing_file(tmp_path):
    log_file = tmp_path / "logs" / "orders_pipeline.log"
    source = write_drop(tmp_path, [line()] + [line(order_item_id=str(n)) for n in range(2, 11)])
    try:
        assert main(["--log-file", str(log_file), "run", str(source), "--lake", str(tmp_path)]) == 0
        missing = str(tmp_path / "orders_2018-08-02.csv")
        assert main(["--log-file", str(log_file), "run", missing]) == 1
    finally:
        # Undo what main() set up, so that other tests log as before.
        logger = logging.getLogger("orbit.pipelines")
        for handler in list(logger.handlers):
            logger.removeHandler(handler)
            handler.close()
        logger.propagate = True
    text = log_file.read_text(encoding="utf-8")
    assert "INFO orbit.pipelines.orders_pipeline run done:" in text
    assert "in=10 good=10 rejected=0" in text
    assert "ERROR orbit.pipelines.orders_pipeline run failed:" in text
