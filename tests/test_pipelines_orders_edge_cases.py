"""Tests for 'Test the pipeline': strange inputs, whole runs, and checks on what was stored.

The tests of 'A small pipeline: read, check, write' (tests/test_pipelines_orders_pipeline.py)
check each rule once. This file adds the inputs that real files bring sooner or later: dates in
other formats, huge and repeated values, files with a byte order mark or other line ends, files
in another encoding; then whole runs, from the shop's files to the lake; then data tests, which
check the rows the pipeline STORED instead of the code that stored them.

How to run it, from the project folder (~/orbit):

    uv run pytest tests/test_pipelines_orders_edge_cases.py          # all of them
    uv run pytest tests/test_pipelines_orders_edge_cases.py -k repeat  # those named "repeat"

Words used below:
    fixture        a function marked @pytest.fixture that prepares something a test needs; a
                   test asks for it by naming it as a parameter, and pytest calls it first
    tmp_path       a fixture that pytest itself provides: a new empty folder for each test
    parametrize    @pytest.mark.parametrize runs one test function once per input in a list
    edge case      an input at the border of what the code expects, where code breaks most
    integration test   a test of several parts working together (here: a whole run)
    data test      a check on the data that came out, not on the code
Nothing here needs the database, the network or the real Olist files, and nothing is written
into data/: every file lives in tmp_path.
"""

import csv
import logging
from collections import Counter
from datetime import date
from pathlib import Path

import pytest

from orbit.pipelines import orders_pipeline as op

DAY = date(2018, 8, 1)
NAME = "orders_2018-08-01.csv"
# One good row as the csv module reads it: every value is text. (The same row as in the tests
# of 'A small pipeline: read, check, write'.)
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


def values(**changes: str) -> list[str]:
    """The nine values of the good row, in the order of the header, with some changed."""
    return [changes.get(column, GOOD[column]) for column in op.COLUMNS]


def read_rows(path: Path) -> list[dict]:
    """All rows of a CSV file, as dictionaries."""
    with path.open(newline="", encoding="utf-8") as file:
        return list(csv.DictReader(file))


# --- fixtures: what many tests need, written once ---------------------------------------------


@pytest.fixture
def lake(tmp_path: Path) -> Path:
    """The lake folder of one test: inside tmp_path, so a test never touches data/lake/."""
    return tmp_path / "lake"


@pytest.fixture
def twenty_rows() -> list[list[str]]:
    """Twenty good lines of one order (items 1 to 20). With 20 rows, one rejected row is 5%,
    under the 10% limit, so a test can add one strange row and still see a normal run."""
    return [values(order_item_id=str(item)) for item in range(1, 21)]


@pytest.fixture
def write_drop(tmp_path: Path):
    """Hand the test a function that writes a drop file into tmp_path.

    A fixture can return anything, also a function: here the test still chooses the rows, the
    header, the encoding (how letters become bytes) and the line end. Out: the file's path.
    """

    def write(
        rows: list[list[str]],
        header: tuple[str, ...] = op.COLUMNS,
        encoding: str = "utf-8",
        line_end: str = "\r\n",  # what csv.writer writes unless told otherwise
        name: str = NAME,
    ) -> Path:
        path = tmp_path / name
        with path.open("w", newline="", encoding=encoding) as file:
            writer = csv.writer(file, lineterminator=line_end)
            writer.writerow(header)
            writer.writerows(rows)
        return path

    return write


@pytest.fixture
def cli():
    """Run the command line (main) in a test, and undo its logging setup afterwards.

    Everything before `yield` is the setup, the value after `yield` goes to the test, and
    everything after it runs when the test ends, even when the test failed (the teardown).
    main() connects the "orbit.pipelines" loggers to a log file; without the teardown, every
    later test would keep writing into that file.
    """
    yield op.main
    logger = logging.getLogger("orbit.pipelines")
    for handler in list(logger.handlers):
        logger.removeHandler(handler)
        handler.close()
    logger.propagate = True


# --- one row: times in other formats ----------------------------------------------------------


@pytest.mark.parametrize(
    "stamp",
    [
        "2018-08-01T00:02:17",  # ISO 8601 with a T between day and time
        "2018-08-01",  # the day without the time
        "2018-08-01 00:02",  # no seconds
        "2018-08-01 00:02:17.250",  # with parts of a second
        "2018-8-1 0:2:17",  # without the leading zeros
        "2018-08-01  00:02:17",  # two spaces in the middle
        "2018-08-01 24:00:00",  # hour 24 does not exist
        "1533081737",  # seconds since 1970, as some systems write time
    ],
)
def test_a_time_in_another_format_is_rejected(stamp):
    row = {**GOOD, "order_purchase_timestamp": stamp}
    assert op.validate_row(row, DAY) == ["bad_timestamp"], f"{stamp!r} was not refused"


# --- one row: numbers at the edges ------------------------------------------------------------


@pytest.mark.parametrize(
    ("price", "reasons"),
    [
        ("0.00", []),  # a free item: possible, so allowed
        ("6735.00", []),  # the dearest real item of the shop
        ("99999999.99", []),  # the largest price the shop's database can hold
        ("100000000.00", ["too_large:price"]),  # one cent more
        ("1e30", ["too_large:price"]),  # a huge number written in scientific notation
    ],
)
def test_price_limits(price, reasons):
    assert op.validate_row({**GOOD, "price": price}, DAY) == reasons


def test_a_huge_price_is_rejected_not_a_crash(write_drop, twenty_rows, lake):
    source = write_drop([*twenty_rows, values(order_item_id="21", price="1" + "0" * 27)])
    result = op.run(source, lake=lake)
    assert (result.rows_good, result.rows_rejected) == (20, 1)
    assert result.reasons == Counter({"too_large:price": 1})


# --- repeated rows ----------------------------------------------------------------------------


def test_a_repeated_row_is_stored_once(write_drop, twenty_rows, lake):
    source = write_drop([*twenty_rows, twenty_rows[4]])  # line 6 again, as line 22
    result = op.run(source, lake=lake)
    assert (result.rows_in, result.rows_good, result.rows_rejected) == (21, 20, 1)
    assert result.reasons == Counter({"duplicate_key": 1})
    rejected = read_rows(result.rejected_path)
    assert [(r["line"], r["reasons"]) for r in rejected] == [("22", "duplicate_key")]


def test_same_key_with_other_values_keeps_the_first(write_drop, twenty_rows, lake):
    source = write_drop([*twenty_rows, values(order_item_id="5", price="99.00")])
    result = op.run(source, lake=lake)
    assert result.reasons == Counter({"duplicate_key": 1})
    stored = [r["price"] for r in read_rows(result.good_path) if r["order_item_id"] == "5"]
    assert stored == ["149.00"], "the first row of the key must be the one stored"


def test_spaces_do_not_hide_a_repeat(write_drop, twenty_rows, lake):
    copy = values(order_id=" " + GOOD["order_id"] + " ", order_item_id=" 3")
    result = op.run(write_drop([*twenty_rows, copy]), lake=lake)
    assert result.reasons == Counter({"duplicate_key": 1})


def test_a_broken_first_copy_does_not_block_a_good_second(write_drop, twenty_rows, lake):
    broken = values(order_item_id="21", price="-1")
    fixed = values(order_item_id="21")
    result = op.run(write_drop([*twenty_rows, broken, fixed]), lake=lake)
    assert (result.rows_good, result.rows_rejected) == (21, 1)
    assert result.reasons == Counter({"negative:price": 1})


# --- strange files ----------------------------------------------------------------------------


def test_a_file_with_a_byte_order_mark_is_read(write_drop, twenty_rows, lake):
    # "utf-8-sig" writes the three bytes EF BB BF first, as Excel and Notepad often do.
    source = write_drop(twenty_rows, encoding="utf-8-sig")
    assert source.read_bytes()[:3] == b"\xef\xbb\xbf"
    assert op.run(source, lake=lake).rows_good == 20


@pytest.mark.parametrize("line_end", ["\r\n", "\n"], ids=["windows", "unix"])
def test_both_kinds_of_line_end_give_the_same_result(write_drop, twenty_rows, lake, line_end):
    rows = [*twenty_rows, values(order_item_id="21", price="-1")]
    result = op.run(write_drop(rows, line_end=line_end), lake=lake)
    assert (result.rows_good, result.rows_rejected) == (20, 1)
    assert read_rows(result.rejected_path)[0]["line"] == "22"


def test_a_file_in_another_encoding_stops_the_run(write_drop, twenty_rows, lake):
    # cp1252 (an old Windows encoding) writes "í" as one byte that is not valid UTF-8.
    rows = [*twenty_rows, values(order_item_id="21", order_status="concluído")]
    source = write_drop(rows, encoding="cp1252")
    with pytest.raises(op.PipelineError, match="UTF-8"):
        op.run(source, lake=lake)
    assert not lake.exists(), "a refused file must leave nothing in the lake"


@pytest.mark.parametrize(
    "header",
    [
        (*op.COLUMNS, "coupon_code"),  # one column more
        (*op.COLUMNS[:-2], "freight_value", "price"),  # the last two columns swapped
        tuple(column.upper() for column in op.COLUMNS),  # the names in capitals
    ],
    ids=["extra-column", "swapped-columns", "capitals"],
)
def test_a_changed_header_stops_the_run(write_drop, twenty_rows, lake, header):
    rows = [[*row, "x"] for row in twenty_rows] if len(header) > 9 else twenty_rows
    with pytest.raises(op.PipelineError, match="header"):
        op.run(write_drop(rows, header=header), lake=lake)
    assert not lake.exists()


def test_blank_lines_are_skipped_and_line_numbers_stay_true(tmp_path, lake):
    text = ",".join(op.COLUMNS) + "\n" + ",".join(values()) + "\n\n\n"
    text += ",".join(values(order_item_id="2", price="-1")) + "\n"
    text += "".join(",".join(values(order_item_id=str(n))) + "\n" for n in range(3, 13))
    source = tmp_path / NAME
    source.write_text(text, encoding="utf-8")
    result = op.run(source, lake=lake)
    assert (result.rows_in, result.rows_good, result.rows_rejected) == (12, 11, 1)
    assert read_rows(result.rejected_path)[0]["line"] == "5"  # header 1, row 2, blanks 3 and 4


def test_a_second_header_in_the_middle_is_one_rejected_row(write_drop, twenty_rows, lake):
    # Two drops glued together with `cat` repeat the header line in the middle.
    result = op.run(write_drop([*twenty_rows, list(op.COLUMNS)]), lake=lake)
    assert (result.rows_good, result.rows_rejected) == (20, 1)
    assert "unknown_status" in read_rows(result.rejected_path)[0]["reasons"]


# --- whole runs (integration tests) -----------------------------------------------------------


@pytest.fixture
def tiny_shop(tmp_path: Path) -> Path:
    """The two Olist files that make_drop reads, made up and tiny: 100 orders of one item each
    on DAY, and one order on the next day. Out: the folder that holds them."""
    raw = tmp_path / "raw"
    raw.mkdir()
    orders = [["order_id", "customer_id", "order_status", "order_purchase_timestamp"]]
    items = [["order_id", "order_item_id", "product_id", "seller_id", "shipping_limit_date",
              "price", "freight_value"]]  # fmt: skip
    for n in range(101):
        order_id = f"{n:032x}"  # 32 hexadecimal digits, like a real id
        day = "2018-08-01" if n < 100 else "2018-08-02"
        orders.append([order_id, "c" * 32, "delivered", f"{day} {n % 24:02d}:{n % 60:02d}:00"])
        items.append([order_id, "1", "p" * 32, "s" * 32, "2018-08-05 00:00:00",
                      f"{10 + n}.50", "7.25"])  # fmt: skip
    for name, rows in (
        ("olist_orders_dataset.csv", orders),
        ("olist_order_items_dataset.csv", items),
    ):
        with (raw / name).open("w", newline="", encoding="utf-8") as file:
            csv.writer(file).writerows(rows)
    return raw


def test_from_the_shop_files_to_the_lake(tmp_path, tiny_shop, lake, cli):
    """The whole way, through the command line: make the drop, run it, check the output."""
    log_file = tmp_path / "logs" / "orders_pipeline.log"
    drops = tmp_path / "drops"
    common = ["--log-file", str(log_file)]
    assert cli([*common, "make-drop", "2018-08-01", "--raw", str(tiny_shop),
                "--drops", str(drops)]) == 0  # fmt: skip
    source = drops / NAME
    assert cli([*common, "run", str(source), "--lake", str(lake)]) == 0

    # The day's partitions ('Idempotency: safe to run twice'; before it: one file per dataset).
    good_path = lake / "orders" / "day=2018-08-01" / "orders.csv"
    good = read_rows(good_path)
    rejected = read_rows(lake / "orders_rejected" / "day=2018-08-01" / "orders_rejected.csv")
    # Data tests on what was stored:
    lines_in = len(read_rows(source))
    assert lines_in == len(good) + len(rejected) == 111, "rows in must equal good + rejected"
    assert len(good) == 100 and len(rejected) == len(op.BREAKS)
    assert not any(row["order_id"].startswith("fake") for row in good)
    assert op.check_output(good_path) == []
    assert cli([*common, "check-output", "--lake", str(lake)]) == 0
    assert "in=111 good=100 rejected=11" in log_file.read_text(encoding="utf-8")


def test_an_empty_drop_fails_the_command_and_writes_nothing(tmp_path, lake, cli):
    source = tmp_path / NAME
    source.write_bytes(b"")  # 0 bytes: not even a header
    log_file = tmp_path / "pipeline.log"
    assert cli(["--log-file", str(log_file), "run", str(source), "--lake", str(lake)]) == 1
    assert not lake.exists()
    assert "ERROR" in log_file.read_text(encoding="utf-8")


def test_the_data_test_catches_a_second_run(write_drop, twenty_rows, lake):
    """Running twice on the same drop with the old load, which appends, stores every row again
    ('Idempotency: safe to run twice' made "replace" the default and kept "append" to show
    this). The unit tests cannot see that; a check on the output can."""
    source = write_drop(twenty_rows)
    op.run(source, lake=lake, mode="append")
    assert op.check_output(lake / "orders" / "orders.csv") == []
    op.run(source, lake=lake, mode="append")
    problems = op.check_output(lake / "orders" / "orders.csv")
    assert Counter(problem for _, problem in problems) == Counter({"duplicate_key": 20})
    assert problems[0] == (22, "duplicate_key")  # the first row of the second run


# --- data tests: each check on the output finds its problem -----------------------------------


def stored_row(**changes: str) -> dict:
    """One row as the pipeline stores it, with some values changed."""
    row = op.transform(dict(GOOD), NAME)
    row.update(changes)
    return row


@pytest.mark.parametrize(
    ("changes", "problem"),
    [
        ({"price": "-149.00", "item_total": "-140.70"}, "negative:price"),
        ({"freight_value": "8.3"}, "bad_number:freight_value"),
        ({"item_total": "157.31"}, "wrong_total"),
        ({"order_status": "Delivered"}, "unknown_status"),
        ({"order_purchase_timestamp": "01/08/2018 00:02:17"}, "bad_timestamp"),
        ({"customer_id": ""}, "missing:customer_id"),
    ],
)
def test_check_output_finds_each_problem(tmp_path, changes, problem):
    path = tmp_path / "orders.csv"
    op.append_csv(path, op.GOOD_COLUMNS, [stored_row(order_item_id="1"), stored_row(**changes)])
    assert op.check_output(path) == [(3, problem)]


def test_check_output_finds_a_repeated_key_and_a_wrong_header(tmp_path):
    path = tmp_path / "orders.csv"
    other_price = stored_row(price="1.00", item_total="9.30")  # same key, another version
    op.append_csv(path, op.GOOD_COLUMNS, [stored_row(), other_price])
    assert op.check_output(path) == [(3, "duplicate_key")]
    other = tmp_path / "other.csv"
    op.append_csv(other, op.COLUMNS, [dict(GOOD)])  # the drop's columns, not the lake's
    assert op.check_output(other) == [(1, "wrong_header")]
