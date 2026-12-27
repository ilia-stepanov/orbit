"""Time the two ways of making the customer history: day by day (incremental) and all at once.

How to run it, from the project folder (~/orbit), after the history (orbit.star.scd):

    uv run python sql/132-history-slowly-changing-dimensions/measure.py

It takes about two minutes. Every run happens inside a transaction that is rolled back at
the end, so the history you built stays exactly as it was.

What this script does:
    1. Full rebuild: empties the history and makes it again from the shop's 99,441 orders in
       one go (orbit.star.scd's rebuild), 5 times; prints the median time and the fingerprint.
    2. Incremental load: empties the history (and the versions' keys) and loads the 634 days
       one by one in time order, 3 times; prints the total, the median per day, and the
       fingerprint, which must equal the rebuild's. Before each run, VACUUM removes the dead
       rows that the rolled-back runs before it left in the key map.
    3. A day loaded again: Black Friday 2017 (the busiest day) and the last day, 5 times each;
       it must change nothing.

Words used below:
    median        the middle value of the sorted times: one slow run (another program busy on
                  the server) does not move it
    fingerprint   md5 of all the rows of the history in key order; equal fingerprints mean
                  equal tables
"""

import statistics
import time
from datetime import date

from orbit.data.shop_db import connect
from orbit.star import scd

EMPTY = f"""
TRUNCATE {scd.HISTORY}, {scd.LOADS};
DELETE FROM star.key_map WHERE dimension = '{scd.VERSION_DIMENSION}';
"""


def timed(conn, work) -> tuple[float, str, object]:
    """Run work(conn) inside a transaction, then roll back.

    Out: (seconds, fingerprint of the history before the rollback, what work returned).
    """
    started = time.perf_counter()
    result = work(conn)
    seconds = time.perf_counter() - started
    fingerprint = conn.execute(scd.FINGERPRINT).fetchone()[0]
    conn.rollback()
    return seconds, fingerprint, result


def full_rebuild(conn) -> None:
    """Empty the history and the versions' keys, then rebuild in one go."""
    conn.execute(EMPTY)
    scd.rebuild(conn)


def vacuum(conn) -> None:
    """Clean the key map and the history of dead rows, and refresh their statistics.

    Every run here inserts about 96,000 rows into the key map and then rolls back; the rolled
    back rows stay in the table as dead rows until VACUUM removes them ('Transactions and
    isolation'). Without this, each run is slower than the one before (we saw 40, 56 and 71 s).
    VACUUM cannot run inside a transaction, so the connection commits each command by itself
    for a moment (autocommit).
    """
    conn.autocommit = True
    conn.execute("VACUUM ANALYZE star.key_map")
    conn.execute(f"VACUUM ANALYZE {scd.HISTORY}")
    conn.autocommit = False


def day_by_day(conn) -> list[float]:
    """Empty the history and the versions' keys, then load all days in order; times per day."""
    conn.execute(EMPTY)
    conn.execute(scd.STEP_TABLES)
    conn.execute(scd.feed_sql())
    per_day = []
    for day in scd.days_to_load(conn):
        started = time.perf_counter()
        scd.load_day(conn, day)
        per_day.append(time.perf_counter() - started)
    return per_day


def main() -> None:
    """Run the four measurements and print them."""
    with connect() as conn:
        print("1. Full rebuild from the shop (5 runs):")
        vacuum(conn)
        runs = [timed(conn, full_rebuild) for _ in range(5)]
        median = statistics.median(seconds for seconds, _, _ in runs)
        print(f"   median {median:.2f} s; fingerprints {sorted({f for _, f, _ in runs})}")

        print("2. Day by day, in time order (3 runs):")
        for _ in range(3):
            vacuum(conn)
            seconds, fingerprint, days = timed(conn, day_by_day)
            print(
                f"   {len(days)} days in {seconds:.1f} s, median "
                f"{1000 * statistics.median(days):.1f} ms a day, slowest "
                f"{1000 * max(days):.0f} ms; fingerprint {fingerprint}"
            )

        print("3. A day loaded again (5 runs each):")
        last = conn.execute(f"SELECT max(batch_day) FROM {scd.LOADS}").fetchone()[0]
        for day in (date(2017, 11, 24), last):
            times, results = [], []
            for _ in range(5):
                conn.execute(scd.feed_sql(only=day))
                started = time.perf_counter()
                results.append(scd.load_day(conn, day))
                times.append(time.perf_counter() - started)
                conn.rollback()
            print(f"   {day}: median {1000 * statistics.median(times):.1f} ms; {results[0]}")


if __name__ == "__main__":
    main()
