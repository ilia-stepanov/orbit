"""Tests for orbit.pipelines.rides_stream ('Files bigger than memory').

Every test writes tiny files into pytest's tmp_path (a fresh temporary folder per test), so
the tests need no network, no database and never read the real month in data/raw/taxi/.
"""

import csv
import random
from collections import Counter
from pathlib import Path

import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq
import pytest

from orbit.pipelines import rides_stream as rs
from orbit.pipelines.orders_pipeline import PipelineError


def ride(pickup="2019-01-01 00:10:00", dropoff=None, zone="237", fare="7", total="9.95", km="1.5"):
    """One row of 19 texts, like a line of the real file."""
    values = dict.fromkeys(rs.COLUMNS, "")
    values.update(
        VendorID="1",
        tpep_pickup_datetime=pickup,
        tpep_dropoff_datetime=dropoff or pickup.replace(":10:", ":20:"),
        passenger_count="1",
        trip_distance=km,
        RatecodeID="1",
        store_and_fwd_flag="N",
        PULocationID=zone,
        DOLocationID="239",
        payment_type="1",
        fare_amount=fare,
        total_amount=total,
    )
    return [values[c] for c in rs.COLUMNS]


def write_csv(path: Path, rows, header=rs.COLUMNS) -> Path:
    with open(path, "w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow(header)
        writer.writerows(rows)
    return path


def write_zones(path: Path) -> Path:
    with open(path, "w", newline="", encoding="utf-8") as file:
        file.write('"LocationID","Borough","Zone","service_zone"\n')
        file.write('236,"Manhattan","Upper East Side North","Yellow Zone"\n')
        file.write('237,"Manhattan","Upper East Side South","Yellow Zone"\n')
        file.write('132,"Queens","JFK Airport","Airports"\n')
    return path


# ------------------------------------------------------------------- reading lazily


def test_read_rows_is_lazy_and_numbers_lines(tmp_path):
    path = write_csv(tmp_path / "trips_2019-01.csv", [ride(), ride(zone="236")])
    rows = rs.read_rows(path)
    assert not isinstance(rows, list)  # a generator, nothing read yet
    first = next(rows)
    assert first[0] == 2 and first[1][rs.ZONE] == "237"
    assert [line for line, _ in rows] == [3]  # the rest of the stream


def test_read_rows_missing_file_raises_only_when_asked(tmp_path):
    rows = rs.read_rows(tmp_path / "nothing_2019-01.csv")  # no error yet: lazy
    with pytest.raises(FileNotFoundError):
        next(rows)


def test_read_rows_wrong_header(tmp_path):
    path = write_csv(tmp_path / "t_2019-01.csv", [ride()], header=("a", "b"))
    with pytest.raises(PipelineError, match="header"):
        next(rs.read_rows(path))


def test_file_month():
    assert rs.file_month(Path("yellow_tripdata_2019-01.csv")) == "2019-01"
    assert rs.file_month(Path("x_2020-12.parquet")) == "2020-12"
    with pytest.raises(PipelineError):
        rs.file_month(Path("rides.csv"))


# ------------------------------------------------------------------- the rules


def test_to_cents():
    assert rs.to_cents("9.95") == 995
    assert rs.to_cents("7") == 700
    assert rs.to_cents("-52") == -5200
    for bad in ("nan", "inf", "abc", ""):
        with pytest.raises(ValueError):
            rs.to_cents(bad)


@pytest.mark.parametrize(
    ("row", "reasons"),
    [
        (ride(), []),
        (ride(km="0"), []),  # zero distance is kept
        (ride()[:7], ["wrong_field_count"]),
        (ride(pickup="2088-01-24 00:25:39"), ["wrong_month"]),
        (ride(pickup="2018-12-31 23:10:00"), ["wrong_month"]),
        (ride(pickup="31/01/2019 10:00:00"), ["bad_time"]),
        (ride(dropoff="2019-01-01 00:05:00"), ["dropoff_before_pickup"]),
        (ride(fare="-52", total="-55.55"), ["negative:fare_amount", "negative:total_amount"]),
        (ride(fare="NaN"), ["not_a_number:fare_amount"]),
        (ride(km="far"), ["not_a_number:trip_distance"]),
        (ride(zone=""), ["not_a_number:PULocationID"]),
    ],
)
def test_check_ride(row, reasons):
    assert rs.check_ride(row, "2019-01") == reasons


# ------------------------------------------------------------------- the summary


def test_summary_totals_top_and_order():
    summary = rs.Summary()
    rows = [
        ride(pickup="2019-01-01 05:10:00", zone="237", fare="10", total="12.30"),
        ride(pickup="2019-01-01 03:10:00", zone="236", fare="5.5", total="6.80", km="0"),
        ride(pickup="2019-01-01 06:10:00", zone="237", fare="0.1", total="0.2"),
    ]
    for row in rows:
        summary.add(row)
    summary.reject(["wrong_month"])
    assert summary.trips == 3 and summary.rows_rejected == 1
    assert summary.fare_cents == 1560 and summary.total_cents == 1930
    assert summary.zero_distance == 1
    assert summary.out_of_order == 1  # 03:10 came after 05:10
    names = {237: "Manhattan: Upper East Side South"}
    assert summary.top_zones(names, 2) == [(237, names[237], 2), (236, "?", 1)]


# ------------------------------------------------------------------- external sort


def test_write_sorted_runs_cuts_and_sorts(tmp_path):
    rows = [[str(n)] for n in [5, 3, 9, 1, 7, 2, 8]]
    runs = rs.write_sorted_runs(rows, lambda r: int(r[0]), 3, tmp_path)
    assert len(runs) == 3  # 3 + 3 + 1 rows
    contents = [[int(r[0]) for r in rs.read_run(p)] for p in runs]
    assert contents == [[3, 5, 9], [1, 2, 7], [8]]


def test_merge_sorted_equals_sorted():
    streams = [[["a"], ["d"]], [["b"], ["c"], ["e"]], []]
    assert list(rs.merge_sorted(streams, lambda r: r[0])) == [[x] for x in "abcde"]


def test_external_sort_matches_sorted_and_is_stable(tmp_path):
    rng = random.Random(83)
    rows = [[f"2019-01-0{rng.randint(1, 3)} 10:00:00", str(n)] for n in range(500)]
    out = list(rs.external_sort(iter(rows), lambda r: r[0], run_size=37, folder=tmp_path))
    assert out == sorted(rows, key=lambda r: r[0])  # sorted() is stable: same order of ties


def test_external_sort_removes_its_own_folder(tmp_path, monkeypatch):
    monkeypatch.setattr(rs.tempfile, "tempdir", str(tmp_path))
    out = list(rs.external_sort([["b"], ["a"]], lambda r: r[0], run_size=1))
    assert out == [["a"], ["b"]]
    assert list(tmp_path.iterdir()) == []


# ------------------------------------------------------------------- moving average


def test_moving_average_matches_pandas():
    rng = random.Random(1)
    values = [rng.randint(0, 100) for _ in range(200)]
    ours = list(rs.moving_average(values, 24))
    reference = pd.Series(values).rolling(24).mean().dropna().tolist()
    assert ours == pytest.approx(reference)
    assert len(ours) == 200 - 24 + 1


def test_moving_average_small_cases():
    assert list(rs.moving_average([1, 2, 3, 4], 2)) == [1.5, 2.5, 3.5]
    assert list(rs.moving_average([4, 6], 1)) == [4, 6]
    assert list(rs.moving_average([1, 2], 3)) == []  # the window never fills
    with pytest.raises(ValueError):
        rs.MovingAverage(0)


def test_hourly_counts_fills_empty_hours_and_crosses_days():
    times = ["2019-01-31 22:05:00", "2019-01-31 22:59:59", "2019-02-01 01:00:00"]
    assert list(rs.hourly_counts(times)) == [
        ("2019-01-31 22", 2),
        ("2019-01-31 23", 0),
        ("2019-02-01 00", 0),
        ("2019-02-01 01", 1),
    ]
    assert list(rs.hourly_counts([])) == []


def test_hourly_counts_refuses_unsorted_times():
    with pytest.raises(ValueError, match="not sorted"):
        list(rs.hourly_counts(["2019-01-01 05:00:00", "2019-01-01 04:00:00"]))


# ------------------------------------------------------------------- the whole job


def month_rows():
    """30 good rides over 30 hours, out of order, plus 3 broken ones."""
    good = []
    for n in range(30):
        day, hour = 1 + n // 24, n % 24
        pickup = f"2019-01-{day:02d} {hour:02d}:10:00"
        good.append(ride(pickup=pickup, zone="237" if n % 3 else "132", fare="10", total="12.5"))
    random.Random(7).shuffle(good)
    bad = [
        ride(pickup="2008-12-31 23:10:00"),
        ride(fare="-52", total="-55.55"),
        ride()[:5],
    ]
    return good[:10] + bad[:1] + good[10:20] + bad[1:] + good[20:]


def test_run_end_to_end(tmp_path):
    source = write_csv(tmp_path / "yellow_tripdata_2019-01.csv", month_rows())
    zones = write_zones(tmp_path / "zones.csv")
    result = rs.run(
        source, lake=tmp_path / "lake", run_size=4, tmp=tmp_path / "tmp", zones_file=zones
    )

    assert (result.rows_in, result.rows_good, result.rows_rejected) == (33, 30, 3)
    assert result.reasons == Counter(
        {
            "wrong_month": 1,
            "negative:fare_amount": 1,
            "negative:total_amount": 1,
            "wrong_field_count": 1,
        }
    )
    assert result.runs == 8  # 30 rows in runs of 4
    assert result.fare_cents == 30 * 1000 and result.total_cents == 30 * 1250
    assert result.top_zones[0] == (237, "Manhattan: Upper East Side South", 20)
    assert result.top_zones[1] == (132, "Queens: JFK Airport", 10)
    assert result.hours == 30
    # one ride per hour: every 24-hour window averages exactly 1 trip per hour
    assert result.busiest_window[1] == 1 and result.daily_average == [("2019-01-01", 1.0)]
    assert result.peak_mb > 0

    with open(result.good_path, newline="") as file:
        lake_rows = list(csv.reader(file))
    assert tuple(lake_rows[0]) == rs.COLUMNS
    pickups = [row[rs.PICKUP] for row in lake_rows[1:]]
    assert len(pickups) == 30 and pickups == sorted(pickups)

    with open(result.rejected_path, newline="") as file:
        rejected = list(csv.DictReader(file))
    assert [r["line"] for r in rejected] == ["12", "23", "24"]
    assert rejected[0]["reasons"] == "wrong_month"
    assert list((tmp_path / "tmp").iterdir()) == []  # the runs are gone

    summary = rs.summarize(source)
    assert (summary.trips, summary.fare_cents, summary.rows_rejected) == (30, 30000, 3)


def test_run_twice_replaces_the_month(tmp_path):
    source = write_csv(tmp_path / "yellow_tripdata_2019-01.csv", month_rows())
    for _ in range(2):
        result = rs.run(source, lake=tmp_path / "lake", run_size=5, tmp=tmp_path / "tmp")
    assert len(result.good_path.read_text().splitlines()) == 31  # header + 30, not 61


def test_run_refused_writes_nothing(tmp_path):
    rows = [ride(fare="-1", total="-1")] * 3 + [ride()]
    source = write_csv(tmp_path / "yellow_tripdata_2019-01.csv", rows)
    with pytest.raises(PipelineError, match="broke the rules"):
        rs.run(source, lake=tmp_path / "lake", tmp=tmp_path / "tmp")
    assert not (tmp_path / "lake").exists()
    assert list((tmp_path / "tmp").iterdir()) == []


def test_run_missing_file_and_bad_name(tmp_path):
    with pytest.raises(FileNotFoundError):
        rs.run(tmp_path / "yellow_tripdata_2019-01.csv", lake=tmp_path / "lake")
    source = write_csv(tmp_path / "rides.csv", [ride()])
    with pytest.raises(PipelineError, match="month"):
        rs.run(source, lake=tmp_path / "lake", tmp=tmp_path / "tmp")


def test_main_exit_codes(tmp_path, capsys):
    source = write_csv(tmp_path / "yellow_tripdata_2019-01.csv", month_rows())
    log = tmp_path / "log.txt"
    lake = tmp_path / "lake"
    assert rs.main(["--log-file", str(log), "run", str(source), "--lake", str(lake)]) == 0
    assert "trips 30" in capsys.readouterr().out
    missing = str(tmp_path / "nothing_2019-01.csv")
    assert rs.main(["--log-file", str(log), "run", missing, "--lake", str(lake)]) == 1
    assert "run failed" in log.read_text()


# ------------------------------------------------------------------- make-csv


def test_make_csv_writes_whole_seconds(tmp_path):
    table = pa.table(
        {
            "VendorID": pa.array([1, 2], pa.int64()),
            "tpep_pickup_datetime": pa.array(
                pd.to_datetime(["2019-01-01 00:46:40", "2019-01-02 10:00:00"]), pa.timestamp("us")
            ),
            "fare_amount": pa.array([7.0, 9.5]),
            "airport_fee": pa.array([None, None], pa.null()),
        }
    )
    parquet = tmp_path / "t.parquet"
    pq.write_table(table, parquet)
    out = tmp_path / "t.csv"
    assert rs.make_csv(parquet, out, batch_size=1) == 2
    lines = out.read_text().splitlines()
    assert lines[0] == '"VendorID","tpep_pickup_datetime","fare_amount","airport_fee"'
    assert lines[1:] == ["1,2019-01-01 00:46:40,7,", "2,2019-01-02 10:00:00,9.5,"]


def test_peak_memory_mb_is_positive():
    assert rs.peak_memory_mb() > 1
