"""Measure how much a filter on time reads from a Parquet file, with and without skipping.

Run (from the project folder, ~/orbit; no database, no graphics card, no internet):

    uv run python labs/087-inside-a-parquet-file/skipping.py              # the page's numbers
    uv run python labs/087-inside-a-parquet-file/skipping.py --runs 3     # quicker

It takes about 30 seconds, needs about 3.6 GB of memory at its peak, and writes four copies of
the January rides (104 to 168 MB each, about 0.5 GB in all) into
data/labs/087-inside-a-parquet-file/ (git-ignored, like all of data/). Delete them when you are
done: rm -r data/labs/087-inside-a-parquet-file

What the script does:
    1. Reads all 7,696,617 rides of January 2019 (the downloaded file has ONE row group).
    2. Writes the same rides four times, all with the codec zstd:
         a. in the downloaded order, in one row group (like the downloaded file);
         b. in the downloaded order, cut into row groups of 250,000 rides;
         c. shuffled into a random order, in row groups of 250,000 rides;
         d. sorted by pickup time, in row groups of 250,000 rides.
    3. For each copy, looks at the min and max pickup time of every row group (the statistics
       in the footer) and counts the groups that may hold a ride of 15 January 2019.
    4. Asks each copy for the rides of 15 January (pickup time and fare), with the filter
       given to the reader, so that it can skip row groups. It counts the row groups pyarrow
       keeps, the bytes it reads, and the time (median of several runs).
    5. Reads the same two columns WITHOUT giving the filter to the reader (read everything,
       filter afterwards), to see what skipping saves.
    6. Reads all 19 columns instead of two, to see what projection saves.
    7. Prints the results as tables, ready to paste into results.md.

Words used below:
    row group        a block of rows inside a Parquet file, stored column by column; the footer
                     keeps the min and max of every column for every row group
    statistics       those min and max values (and the number of nulls)
    predicate        a condition on the rows, here "pickup time on 15 January 2019"
    predicate pushdown  giving the predicate to the file reader, so that it can skip the row
                     groups whose min and max say "no row here can match"
    projection       reading only the columns you name
    pyarrow.dataset  the part of pyarrow that reads files with a filter; pq.read_table(...,
                     filters=...) uses it underneath
    rchar            a counter that Linux keeps for every program (in /proc/self/io): how many
                     bytes it has asked to read so far. Its growth during a read is what the
                     reader really took from the file.
    median           the middle value of several timings after sorting them; a slow run caused
                     by another program on the shared server does not move it
"""

import argparse
import datetime
import statistics
import time
from pathlib import Path

import numpy as np
import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.dataset as ds
import pyarrow.parquet as pq

RIDES = Path("data/raw/taxi/yellow_tripdata_2019-01.parquet")
OUT = Path("data/labs/087-inside-a-parquet-file")
TIME = "tpep_pickup_datetime"
GROUP_ROWS = 250_000  # rides per row group in copies b, c and d: 31 groups for the month
DAY = datetime.datetime(2019, 1, 15)  # the day we ask for
NEXT_DAY = DAY + datetime.timedelta(days=1)


def rchar():
    """How many bytes this program has asked the operating system to read so far."""
    for line in Path("/proc/self/io").read_text().splitlines():
        if line.startswith("rchar:"):
            return int(line.split()[1])
    raise RuntimeError("no rchar in /proc/self/io (this needs Linux)")


def measure(read, runs):
    """Run read() once untimed (warm-up), then `runs` times timed.

    In:  a function without arguments that reads something and returns a pyarrow Table, and the
         number of timed runs.
    Out: (median time in ms, bytes read in one run, the Table of the last run).
    The warm-up brings the file into the operating system's memory (its page cache), so all
    timed runs read from memory and compare the work of the reader, not the disk.
    """
    read()
    times, table = [], None
    for _ in range(runs):
        before, start = rchar(), time.perf_counter()
        table = read()
        times.append((time.perf_counter() - start) * 1000)
        bytes_read = rchar() - before
    return statistics.median(times), bytes_read, table


def groups_that_may_match(path):
    """Count the row groups whose min/max pickup time overlaps 15 January, from the footer.

    In:  the path of a Parquet file. Out: (groups that may match, all groups).
    A group can be skipped when its max is before the day starts, or its min is on or after
    the next day: then no ride in it can be on the 15th.
    """
    meta = pq.ParquetFile(path).metadata
    j = meta.schema.names.index(TIME)
    keep = 0
    for i in range(meta.num_row_groups):
        st = meta.row_group(i).column(j).statistics
        if not (st.max < DAY or st.min >= NEXT_DAY):
            keep += 1
    return keep, meta.num_row_groups


def groups_pyarrow_keeps(path, expression):
    """Ask pyarrow which row groups it would read for the filter, using only the statistics.

    split_by_row_group(filter) cuts a file into one piece per row group and drops the pieces
    whose statistics prove that no row can pass the filter. Out: the number of pieces left.
    """
    (fragment,) = ds.dataset(path).get_fragments()
    return len(fragment.split_by_row_group(filter=expression))


def write_copies(table):
    """Write the four copies of the month. Out: a dict name -> (path, seconds, MB)."""
    rng = np.random.default_rng(87)  # a fixed seed: the same shuffle every run
    shuffled = table.take(rng.permutation(table.num_rows))
    by_time = table.take(pc.sort_indices(table, sort_keys=[(TIME, "ascending")]))
    plans = [
        ("a. downloaded order, 1 row group", table, table.num_rows, {}),
        ("b. downloaded order, 31 row groups", table, GROUP_ROWS, {}),
        ("c. shuffled, 31 row groups", shuffled, GROUP_ROWS, {}),
        # sorting_columns only writes a note "sorted by column 1" into the footer; the writer
        # does not sort, we sorted above.
        (
            "d. sorted by pickup time, 31 row groups",
            by_time,
            GROUP_ROWS,
            {"sorting_columns": [pq.SortingColumn(1)]},
        ),
    ]
    copies = {}
    for k, (name, data, group_rows, extra) in enumerate(plans):
        path = OUT / f"rides_{'abcd'[k]}.parquet"
        start = time.perf_counter()
        # row_group_size: the most rows per row group. compression="zstd": the codec that
        # 'File formats' chose for the lake.
        pq.write_table(data, path, row_group_size=group_rows, compression="zstd", **extra)
        copies[name] = (path, time.perf_counter() - start, path.stat().st_size / 1e6)
    return copies


def show(headers, rows):
    """Print a Markdown table. In: column names and a list of rows."""
    print("| " + " | ".join(headers) + " |")
    print("|" + "---|" * len(headers))
    for row in rows:
        print("| " + " | ".join(str(cell) for cell in row) + " |")
    print()


def main():
    """Run the steps of the docstring and print the tables."""
    global OUT  # --out replaces the folder that write_copies() writes into
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--runs", type=int, default=7, help="timed runs per number (default 7)")
    parser.add_argument("--out", type=Path, default=OUT, help="folder for the four copies")
    args = parser.parse_args()
    OUT = args.out
    OUT.mkdir(parents=True, exist_ok=True)
    # One core for every pyarrow reader and writer, so that the numbers depend less on what the
    # other programs of the shared server are doing.
    pa.set_cpu_count(1)
    pa.set_io_thread_count(1)

    # Step 1: the whole month in memory (about 1.1 GB as an Arrow table).
    table = pq.read_table(RIDES)
    print(
        f"{table.num_rows:,} rides, {table.num_columns} columns, {table.nbytes / 1e6:.0f} MB in memory\n"
    )

    # Step 2: the four copies.
    copies = write_copies(table)

    # The filter, written two ways: as a pyarrow expression (for the dataset part of pyarrow)
    # and as a list of (column, operator, value) for pq.read_table.
    expression = (pc.field(TIME) >= pa.scalar(DAY, pa.timestamp("us"))) & (
        pc.field(TIME) < pa.scalar(NEXT_DAY, pa.timestamp("us"))
    )
    filters = [(TIME, ">=", DAY), (TIME, "<", NEXT_DAY)]
    two_columns = [TIME, "fare_amount"]

    # Step 3: the min and max of the row groups of copy d, the first and last three.
    path_d = copies["d. sorted by pickup time, 31 row groups"][0]
    meta = pq.ParquetFile(path_d).metadata
    j = meta.schema.names.index(TIME)
    print("Copy d, sorted: min and max pickup time of some row groups (from the footer)")
    rows = []
    for i in (
        list(range(3))
        + list(range(13, 16))
        + list(range(meta.num_row_groups - 2, meta.num_row_groups))
    ):
        st = meta.row_group(i).column(j).statistics
        rows.append((i, f"{meta.row_group(i).num_rows:,}", st.min, st.max))
    show(["row group", "rides", "min pickup", "max pickup"], rows)
    print(f"sorting_columns noted in the footer of copy d: {meta.row_group(0).sorting_columns}\n")

    # Steps 4 and 5: the same question to every copy.
    rows = []
    answer = None
    for name, (path, write_s, size_mb) in copies.items():
        may, total = groups_that_may_match(path)
        kept = groups_pyarrow_keeps(path, expression)
        ms, nbytes, result = measure(
            lambda p=path: pq.read_table(p, columns=two_columns, filters=filters), args.runs
        )
        summary = (result.num_rows, round(pc.sum(result["fare_amount"]).as_py(), 2))
        answer = answer or summary
        assert summary == answer, "every copy must give the same rides"
        rows.append(
            (
                name,
                f"{size_mb:.1f}",
                f"{write_s:.1f}",
                f"{may} of {total}",
                kept,
                f"{nbytes / 1e6:.1f}",
                f"{ms:.1f}",
            )
        )

    # The downloaded file itself (gzip, one row group), for comparison.
    ms, nbytes, _ = measure(
        lambda: pq.read_table(RIDES, columns=two_columns, filters=filters), args.runs
    )
    may, total = groups_that_may_match(RIDES)
    rows.append(
        (
            "the downloaded file (gzip, 1 row group)",
            f"{RIDES.stat().st_size / 1e6:.1f}",
            "-",
            f"{may} of {total}",
            groups_pyarrow_keeps(RIDES, expression),
            f"{nbytes / 1e6:.1f}",
            f"{ms:.1f}",
        )
    )

    # Step 5: no pushdown. Read the two columns of copy d whole, then filter in memory.
    def read_then_filter():
        whole = pq.read_table(path_d, columns=two_columns)
        return whole.filter(expression)

    ms, nbytes, result = measure(read_then_filter, args.runs)
    assert (result.num_rows, round(pc.sum(result["fare_amount"]).as_py(), 2)) == answer
    rows.append(
        (
            "d, but read whole and filter afterwards",
            "-",
            "-",
            "-",
            "31 (all)",
            f"{nbytes / 1e6:.1f}",
            f"{ms:.1f}",
        )
    )

    print(f"The question: pickup time and fare of the rides of {DAY:%Y-%m-%d}")
    print(
        f"The answer (the same from every copy): {answer[0]:,} rides, fares adding up to {answer[1]:,}\n"
    )
    show(
        [
            "copy",
            "MB",
            "write (s)",
            "row groups that may match (footer)",
            "row groups pyarrow reads",
            "MB read",
            f"time (ms, median of {args.runs})",
        ],
        rows,
    )

    # Step 6: projection. The same filter on copy d, all 19 columns against two.
    rows = []
    for label, columns in [
        ("2 columns (pickup time, fare)", two_columns),
        ("all 19 columns", None),
    ]:
        ms, nbytes, result = measure(
            lambda c=columns: pq.read_table(path_d, columns=c, filters=filters), args.runs
        )
        rows.append((label, result.num_columns, f"{nbytes / 1e6:.1f}", f"{ms:.1f}"))
    print("Projection: the rides of the 15th from copy d, with two columns or all of them")
    show(
        ["columns asked for", "columns returned", "MB read", f"time (ms, median of {args.runs})"],
        rows,
    )


if __name__ == "__main__":
    main()
