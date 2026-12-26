"""Check every answer of the streaming job against an exact answer computed another way.

Iteration 'Files bigger than memory'. Run from the project folder (~/orbit), after
`uv run python -m orbit.pipelines.rides_stream make-csv` (takes about two minutes):

    uv run python labs/083-files-bigger-than-memory/check_exact.py

What the script does:
    1. Runs the streaming job, rides_stream.run(), on the CSV month, into a temporary lake
       (the real lake in data/lake/ is not touched).
    2. Asks DuckDB the same questions, straight from the original Parquet file, with the same
       rules written in SQL. DuckDB is a small database that runs inside Python and reads
       Parquet files directly (added to pyproject.toml for this phase; 'Row store or column
       store?' and 'pandas, Polars and DuckDB' look at it closely). It is a completely
       different program from ours, reading a different file: if both agree, the streaming
       code is right, not only consistent with itself.
    3. Reads the whole month with pandas once (2.4 GB of memory: outside the budget, which is
       the point of the job; this server has the memory for one check) for the trips and money.
    4. Checks the lake file of the job: every pickup time is >= the one before it (streamed,
       one row at a time), and DuckDB's count, money and time sums over the lake file equal
       those over the good rows of the Parquet file.
    5. Prints one line per check: our value, the exact value, and "same" or "DIFFERENT".
       It exits with code 1 if anything differs.

Words used below:
    good ride       a ride that breaks no rule of rides_stream.check_ride()
    cents           money as whole cents; DuckDB rounds every amount * 100, like to_cents()
"""

import csv
import shutil
import sys
import tempfile
from pathlib import Path

import duckdb
import pandas as pd

from orbit.pipelines import rides_stream as rs

# The rules of check_ride(), in SQL: the rows that a good ride must NOT match.
BAD = """(
    strftime(tpep_pickup_datetime, '%Y-%m') <> '2019-01'
    OR tpep_dropoff_datetime < tpep_pickup_datetime
    OR fare_amount < 0
    OR total_amount < 0
)"""


def main() -> int:
    checks: list[tuple[str, object, object]] = []  # (what, ours, exact)
    lake = Path(tempfile.mkdtemp(prefix="check_", dir=rs.TMP))
    try:
        # 1. Our streaming job.
        ours = rs.run(rs.CSV_FILE, lake=lake)

        # 2. DuckDB on the Parquet file.
        db = duckdb.connect()
        db.execute(f"CREATE VIEW trips AS SELECT * FROM read_parquet('{rs.PARQUET_FILE}')")
        db.execute(f"CREATE VIEW good AS SELECT * FROM trips WHERE NOT {BAD}")
        n_in, n_good, fare, total, zero, wrong_month, neg_fare, neg_total, back = db.sql(
            f"""
            SELECT count(*),
                   count(*) FILTER (WHERE NOT {BAD}),
                   sum(round(fare_amount * 100)) FILTER (WHERE NOT {BAD})::BIGINT,
                   sum(round(total_amount * 100)) FILTER (WHERE NOT {BAD})::BIGINT,
                   count(*) FILTER (WHERE NOT {BAD} AND trip_distance = 0),
                   count(*) FILTER (WHERE strftime(tpep_pickup_datetime, '%Y-%m') <> '2019-01'),
                   count(*) FILTER (WHERE fare_amount < 0),
                   count(*) FILTER (WHERE total_amount < 0),
                   count(*) FILTER (WHERE tpep_dropoff_datetime < tpep_pickup_datetime)
            FROM trips
            """
        ).fetchall()[0]
        checks += [
            ("rows in", ours.rows_in, n_in),
            ("good rides", ours.rows_good, n_good),
            ("rejected rows", ours.rows_rejected, n_in - n_good),
            ("reason wrong_month", ours.reasons["wrong_month"], wrong_month),
            ("reason negative:fare_amount", ours.reasons["negative:fare_amount"], neg_fare),
            ("reason negative:total_amount", ours.reasons["negative:total_amount"], neg_total),
            ("reason dropoff_before_pickup", ours.reasons["dropoff_before_pickup"], back),
            ("fares, cents", ours.fare_cents, fare),
            ("paid in all, cents", ours.total_cents, total),
            ("zero distance (kept)", ours.zero_distance, zero),
        ]
        top = db.sql(
            "SELECT PULocationID, count(*) AS n FROM good GROUP BY 1 ORDER BY n DESC LIMIT 10"
        ).fetchall()
        checks.append(("top ten zones", [(z, n) for z, _name, n in ours.top_zones], top))

        # Trips per hour for every hour of January (empty hours as 0), then the average of
        # each window of 24 hours ending at that hour.
        windows = db.sql(
            """
            WITH per_hour AS (
                SELECT date_trunc('hour', tpep_pickup_datetime) AS hour, count(*) AS n
                FROM good GROUP BY 1
            ),
            every_hour AS (
                SELECT range AS hour
                FROM range(TIMESTAMP '2019-01-01', TIMESTAMP '2019-02-01', INTERVAL 1 HOUR)
            ),
            filled AS (
                SELECT e.hour, coalesce(p.n, 0) AS n
                FROM every_hour e LEFT JOIN per_hour p USING (hour)
            )
            SELECT strftime(hour, '%Y-%m-%d %H') AS hour,
                   avg(n) OVER (ORDER BY hour ROWS BETWEEN 23 PRECEDING AND CURRENT ROW) AS a,
                   row_number() OVER (ORDER BY hour) AS k
            FROM filled ORDER BY hour
            """
        ).fetchall()
        full = [(hour, a) for hour, a, k in windows if k >= 24]  # only full windows
        busiest = max(full, key=lambda w: w[1])
        quietest = min(full, key=lambda w: w[1])
        daily = [(hour[:10], a) for hour, a in full if hour.endswith(" 23")]
        checks += [
            ("hours counted", ours.hours, len(windows)),
            ("busiest 24-hour window", _round(ours.busiest_window), _round(busiest)),
            ("quietest 24-hour window", _round(ours.quietest_window), _round(quietest)),
            ("24-hour average at 23:00, 31 days", [_round(d) for d in ours.daily_average],
             [_round(d) for d in daily]),
        ]  # fmt: skip

        # 3. pandas, the whole month at once.
        df = pd.read_parquet(rs.PARQUET_FILE)
        ok = (
            df["tpep_pickup_datetime"].dt.strftime("%Y-%m").eq("2019-01")
            & (df["tpep_dropoff_datetime"] >= df["tpep_pickup_datetime"])
            & (df["fare_amount"] >= 0)
            & (df["total_amount"] >= 0)
        )
        checks += [
            ("good rides (pandas)", ours.rows_good, int(ok.sum())),
            ("fares, cents (pandas)", ours.fare_cents,
             int((df.loc[ok, "fare_amount"] * 100).round().sum())),
        ]  # fmt: skip
        del df

        # 4. The lake file: sorted, and the same rides as the good rows of the Parquet file.
        checks.append(("lake file rows out of order", _out_of_order(ours.good_path), 0))
        lake_sums = db.sql(
            f"""
            SELECT count(*), sum(round(fare_amount * 100))::BIGINT,
                   sum(epoch(tpep_pickup_datetime)::BIGINT), sum(PULocationID)
            FROM read_csv('{ours.good_path}', header = true)
            """
        ).fetchall()[0]
        parquet_sums = db.sql(
            """
            SELECT count(*), sum(round(fare_amount * 100))::BIGINT,
                   sum(epoch(tpep_pickup_datetime)::BIGINT), sum(PULocationID)
            FROM good
            """
        ).fetchall()[0]
        checks.append(("lake file: count, fares, pickup times, zones", lake_sums, parquet_sums))
    finally:
        shutil.rmtree(lake, ignore_errors=True)

    # 5. The report.
    failed = 0
    for what, mine, exact in checks:
        same = mine == exact
        failed += not same
        shown = mine if len(str(mine)) < 70 else str(mine)[:67] + "..."
        print(f"{'same' if same else 'DIFFERENT':9} {what}: {shown}")
        if not same:
            print(f"          exact: {exact}")
    print(f"{len(checks) - failed} of {len(checks)} checks agree")
    return 1 if failed else 0


def _round(pair: tuple[str, float]) -> tuple[str, float]:
    """(hour, average) with the average rounded to 6 decimals, so that float noise of two
    different ways of adding (our running sum, DuckDB's window) does not count as a difference."""
    return pair[0], round(pair[1], 6)


def _out_of_order(path: Path) -> int:
    """Rows of a CSV file whose pickup time is earlier than the row before (streamed)."""
    bad, last = 0, ""
    with open(path, newline="", encoding="utf-8") as file:
        reader = csv.reader(file)
        next(reader)
        for row in reader:
            bad += row[rs.PICKUP] < last
            last = row[rs.PICKUP]
    return bad


if __name__ == "__main__":
    sys.exit(main())
