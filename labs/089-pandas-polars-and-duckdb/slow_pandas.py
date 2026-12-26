"""Make slow pandas code fast: drop the loop over rows, then choose smaller column types.

Iteration 'pandas, Polars and DuckDB'. Run from the project folder (~/orbit):

    uv run python labs/089-pandas-polars-and-duckdb/slow_pandas.py               # both parts
    uv run python labs/089-pandas-polars-and-duckdb/slow_pandas.py --part loops  # part 1 only
    uv run python labs/089-pandas-polars-and-duckdb/slow_pandas.py --part types  # part 2 only

What the script does:
    1. Part 1, loops. On a slice of the rides (the first 100,000), it computes the same
       small answer five ways: the number of clean rides and their fares in cents. The ways
       go from a Python loop over the rows (iterrows, apply with axis=1, itertuples, plain
       lists) to one vectorized line. It checks that all five give the same answer and
       prints the median time of each, and what that means for the whole month.
    2. Part 2, types. It reads the whole month (18 columns), measures the memory of every
       column with memory_usage(deep=True), changes each column to a smaller type, and
       measures again. It also shows what float32 does to money, the three ways pandas
       can store the names of the zones, and how the type changes the speed of a group-by.

Words used below:
    DataFrame / Series   a table in memory / one column of it, with an index (row labels).
    vectorized           one call does the work for a whole column inside pandas' and
                         NumPy's compiled code, instead of Python running once per row.
    dtype                the type of a column: int64 (whole numbers in 8 bytes), int16
                         (2 bytes), float64 / float32 (decimal numbers in 8 / 4 bytes),
                         category (a small table of the distinct values + a short code per
                         row), str (pandas 3's text type), object (any Python object).
    deep=True            memory_usage counts the text inside object and str columns too,
                         not only the 8-byte pointers to it.
    median               the middle value after sorting several timings: one slow run
                         (other programs share this server) does not move it.
"""

import argparse
import statistics
import time
from pathlib import Path

import numpy as np
import pandas as pd

PROJECT = Path(__file__).resolve().parents[2]
RIDES = PROJECT / "data" / "raw" / "taxi" / "yellow_tripdata_2019-01.parquet"
ZONES = PROJECT / "data" / "raw" / "taxi" / "taxi_zone_lookup.csv"
START, END = pd.Timestamp("2019-01-01"), pd.Timestamp("2019-02-01")
MB = 1024 * 1024


def median_time(func, runs: int) -> tuple[float, object]:
    """Run func once untimed (warm-up), then `runs` timed runs; return (median s, result)."""
    result = func()
    times = []
    for _ in range(runs):
        t0 = time.perf_counter()
        func()
        times.append(time.perf_counter() - t0)
    return statistics.median(times), result


# ---------------------------------------------------------------------------- part 1


def ride_cents(pickup, distance, fare) -> int:
    """The rule for ONE ride: its fare in cents if the ride is clean, else 0."""
    if START <= pickup < END and fare > 0 and distance > 0:
        return round(fare * 100)
    return 0


def with_iterrows(df):
    """Loop 1: iterrows() builds a new Series (a whole little object) for every row."""
    rides = cents = 0
    for _, row in df.iterrows():
        c = ride_cents(row["tpep_pickup_datetime"], row["trip_distance"], row["fare_amount"])
        rides += c > 0
        cents += c
    return int(rides), int(cents)


def with_apply(df):
    """Loop 2: apply(..., axis=1) calls a Python function once per row (also a Series)."""
    c = df.apply(
        lambda row: ride_cents(
            row["tpep_pickup_datetime"], row["trip_distance"], row["fare_amount"]
        ),
        axis=1,  # axis=1: pass each ROW to the function (axis=0 would pass each column)
    )
    return int((c > 0).sum()), int(c.sum())


def with_itertuples(df):
    """Loop 3: itertuples() gives each row as a light tuple instead of a Series."""
    rides = cents = 0
    for row in df.itertuples(index=False):
        c = ride_cents(row.tpep_pickup_datetime, row.trip_distance, row.fare_amount)
        rides += c > 0
        cents += c
    return int(rides), int(cents)


def with_lists(df):
    """Loop 4: take the columns out as plain Python lists and zip them: no pandas per row."""
    rides = cents = 0
    for pickup, distance, fare in zip(
        df["tpep_pickup_datetime"].tolist(),
        df["trip_distance"].tolist(),
        df["fare_amount"].tolist(),
    ):
        c = ride_cents(pickup, distance, fare)
        rides += c > 0
        cents += c
    return int(rides), int(cents)


def vectorized(df):
    """No loop: compare whole columns at once; the loop runs inside compiled code."""
    pickup = df["tpep_pickup_datetime"]
    clean = (pickup >= START) & (pickup < END) & (df["fare_amount"] > 0) & (df["trip_distance"] > 0)
    cents = (df.loc[clean, "fare_amount"] * 100).round().astype("int64")
    return int(clean.sum()), int(cents.sum())


def part_loops(rows: int, runs: int):
    """Time the five ways on the first `rows` rides; print time per way and per million."""
    month = pd.read_parquet(RIDES, columns=["tpep_pickup_datetime", "trip_distance", "fare_amount"])
    df = month.head(rows)
    print(
        f"=== Part 1: a loop over rows against one vectorized line ({rows:,} rides, "
        f"median of {runs} runs after a warm-up) ==="
    )
    ways = [
        ("iterrows", with_iterrows),
        ("apply(axis=1)", with_apply),
        ("itertuples", with_itertuples),
        ("lists + zip", with_lists),
        ("vectorized", vectorized),
    ]
    results, times = {}, {}
    for name, func in ways:
        times[name], results[name] = median_time(lambda f=func: f(df), runs)
    assert len(set(results.values())) == 1, results  # every way: the same answer
    rides, cents = results["vectorized"]
    fast = times["vectorized"]
    print(f"  answer of every way: {rides:,} clean rides, {cents:,} cents of fares")
    print(f"  {'way':<15}{'time':>11}{'vs vectorized':>15}{'month (7.7 M rows), estimated':>32}")
    for name, _ in ways:
        month_s = times[name] * len(month) / rows  # the same time per row, for every row
        print(
            f"  {name:<15}{times[name] * 1000:>9.1f} ms{times[name] / fast:>14.0f}x"
            f"{month_s:>30.1f} s"
        )
    # The vectorized line on the whole month, measured rather than estimated:
    whole, _ = median_time(lambda: vectorized(month), runs)
    print(f"  vectorized on the whole month, measured: {whole:.2f} s")


# ---------------------------------------------------------------------------- part 2


def smaller_types(df):
    """Return a copy of the month with smaller column types, and say why for each one."""
    return df.astype(
        {
            # Whole numbers with few values: 1 or 2 bytes instead of 8.
            "VendorID": "int8",  # 1, 2, 4, 5
            "payment_type": "int8",  # 0 to 4
            "PULocationID": "int16",  # 1 to 265; int8 stops at 127
            "DOLocationID": "int16",
            # Whole numbers with missing values: "Int8" (capital I) is pandas' nullable
            # integer, 1 byte per value plus 1 byte that says "missing or not".
            "passenger_count": "Int8",
            "RatecodeID": "Int8",
            # Two different texts ("N" and "Y") in 7.7 million rows: category stores
            # them once and keeps a 1-byte code per row.
            "store_and_fwd_flag": "category",
            # Decimal numbers that are not money: float32 has about 7 significant digits,
            # plenty for miles. Money stays float64 (see the float32 check below).
            "trip_distance": "float32",
        }
    )


def column_table(before, after):
    """Print the memory of every column before and after, from memory_usage(deep=True)."""
    mem_before = before.memory_usage(deep=True, index=False)
    mem_after = after.memory_usage(deep=True, index=False)
    print(f"  {'column':<24}{'type before':>15}{'MB':>8}{'type after':>16}{'MB':>8}")
    for col in before.columns:
        print(
            f"  {col:<24}{before[col].dtype!s:>15}{mem_before[col] / MB:>8.1f}"
            f"{after[col].dtype!s:>16}{mem_after[col] / MB:>8.1f}"
        )
    total_b, total_a = mem_before.sum() / MB, mem_after.sum() / MB
    print(
        f"  {'all columns':<24}{'':>15}{total_b:>8.1f}{'':>16}{total_a:>8.1f}"
        f"   ({total_b / total_a:.1f} times smaller)"
    )


def part_types(runs: int):
    """Measure the month's memory before and after smaller types; zone names; group-by."""
    print("\n=== Part 2: smaller column types (the whole month, 7,696,617 rides) ===")
    # airport_fee is empty in every row of 2019: leave it out.
    df = pd.read_parquet(RIDES).drop(columns="airport_fee")
    small = smaller_types(df)
    column_table(df, small)

    # float32 and money: each value is rounded to the nearest number float32 can hold.
    total64 = df["total_amount"].sum()
    total32 = df["total_amount"].astype("float32").astype("float64").sum()
    as32 = df["total_amount"].astype("float32").astype("float64")
    worst = (as32 - df["total_amount"]).abs().idxmax()  # the row with the biggest error
    print(
        f"  total_amount as float64: {total64:,.2f}; stored as float32: {total32:,.2f} "
        f"(off by {total32 - total64:+.2f}); 9.95 as float32 = "
        f"{float(np.float32(9.95))!r}; the worst single value: "
        f"{df['total_amount'][worst]:,.2f} became {as32[worst]:,.4f}"
    )

    # Money without float32's rounding: whole cents in int32 (4 bytes, up to about
    # 21 million dollars per value; the biggest total here is 623,261.66).
    # The money columns: those that smaller_types() left as float64 (fare, tip, total ...).
    money = [c for c in small.columns if small[c].dtype == "float64"]
    cents = small.copy()
    for c in money:
        # "Int32" (capital I, nullable) where the column has missing values
        # (congestion_surcharge is empty in 4,884,887 rides), else plain int32.
        kind = "Int32" if df[c].isna().any() else "int32"
        cents[c] = (df[c] * 100).round().astype(kind)
    mem_start = df.memory_usage(deep=True, index=False).sum()
    mem_cents = cents.memory_usage(deep=True, index=False).sum()
    # astype("int64") before the sum: int32 could overflow (the month sums to 12 billion cents).
    exact = int(cents["total_amount"].astype("int64").sum()) == round(total64 * 100)
    print(
        f"  and the {len(money)} money columns as whole cents in int32: all columns "
        f"{mem_cents / MB:.1f} MB ({mem_start / mem_cents:.1f} times smaller than at the "
        f"start); the sum of total_amount in cents is exact: {exact}"
    )

    # The zone name of every ride: three ways to keep 7.7 million short texts.
    zones = pd.read_csv(ZONES, keep_default_na=False, na_values=[""])
    names = df[["PULocationID"]].merge(
        zones, how="left", left_on="PULocationID", right_on="LocationID"
    )["Zone"]
    as_object = names.astype(object)  # one Python text object per row (pandas 1 and 2)
    as_category = names.astype("category")  # 260 names once + a 2-byte code per row
    print(
        f"  zone names, one per ride: str (pandas 3 default) "
        f"{names.memory_usage(deep=True) / MB:.1f} MB, object "
        f"{as_object.memory_usage(deep=True) / MB:.1f} MB, category "
        f"{as_category.memory_usage(deep=True) / MB:.1f} MB "
        f"({as_category.cat.categories.size} names, codes of type "
        f"{as_category.cat.codes.dtype})"
    )
    # A trap: a few zones share one name (three ids are called "Governor's Island/Ellis
    # Island/Liberty Island"), so grouping by the name merges zones. Group by the id.
    shared = zones.groupby("Zone")["LocationID"].agg(list)
    print(f"  zone names used by more than one zone id: {dict(shared[shared.str.len() > 1])}")

    # A group-by on each: rides per zone. observed=True: only names that occur.
    fare = df["fare_amount"]
    print(f"  mean fare per pickup zone, median of {runs} runs:")
    for label, key in [
        ("zone name, object", as_object),
        ("zone name, str", names),
        ("zone name, category", as_category),
        ("zone id, int64", df["PULocationID"]),
        ("zone id, int16", small["PULocationID"]),
    ]:
        seconds, result = median_time(lambda k=key: fare.groupby(k, observed=True).mean(), runs)
        print(f"    by {label:<22}{seconds * 1000:>8.0f} ms   ({len(result)} groups)")


def main(argv=None):
    """Parse the command line and run the parts."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--part", choices=["loops", "types", "both"], default="both")
    parser.add_argument("--rows", type=int, default=100_000, help="rows for part 1")
    parser.add_argument("--runs", type=int, default=5, help="timed runs per number")
    args = parser.parse_args(argv)
    print(f"pandas {pd.__version__}, NumPy {np.__version__}")
    if args.part in ("loops", "both"):
        part_loops(args.rows, args.runs)
    if args.part in ("types", "both"):
        part_types(args.runs)


if __name__ == "__main__":
    main()
