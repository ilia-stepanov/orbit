"""Measure the numbers of 'Duplicates and upserts' on the real sizes of the shop.

How to run it, from the project folder (~/orbit), right after make_feed.sql (practice_3 deletes
the copies of the feed, which changes the numbers of step 1):

    uv run python sql/041-duplicates-and-upserts/measure_upserts.py            # everything
    uv run python sql/041-duplicates-and-upserts/measure_upserts.py --runs 3   # faster
    uv run python sql/041-duplicates-and-upserts/measure_upserts.py --only two-writers

It takes about three minutes with 5 runs, one minute with --runs 1. It reads sync041.order_feed
(made by make_feed.sql) and the shop's orders, and writes only tables whose names start with
m_ in the schema sync041, which it deletes at the end. If you stop it in the middle (Ctrl+C), run make_feed.sql again,
or delete them by hand with DROP TABLE sync041.m_... .

What this script does:
    1. dedup:  times four ways of keeping the newest version of every order in the feed
               (400,624 messages), first on a copy without an index, then with an index on
               (order_id, version).
    2. upsert: builds the warehouse table "as it was" on three dates, then loads today's
               99,441 orders into it in five ways: delete everything and load again, TRUNCATE
               and load again, upsert every row, upsert only changed rows, MERGE only changed
               rows. For each: the time, the rows written, the WAL written (the database's
               log of changes, see below) and the size of the table afterwards.
    3. diff:   times three ways of listing what changed between 1 August and today: column by
               column, with row hashes, and with two EXCEPTs.
    4. hash:   checks that the row hash computed in Python (orbit.data.table_sync.row_hash)
               equals the one computed in the database, for all 99,441 orders.
    5. two-writers: two connections load the same new order at the same moment, once with
               INSERT ... ON CONFLICT and once with MERGE, and prints what the second one got.

Words used below:
    median      the middle value of the sorted times: of 12, 13 and 40 ms it is 13. One slow
                run (another program was busy) does not move it, as it would move the average.
    WAL         write-ahead log: the file in which PostgreSQL notes every change before making
                it ('Transactions and isolation'). Every new row version is written there too,
                and copies of the database (replicas, backups) are fed from it, so fewer WAL
                bytes mean less disk work and less to send.
    row version an UPDATE in PostgreSQL never overwrites a row: it writes a new version and
                leaves the old one for VACUUM to clean up ('Transactions and isolation')
    autocommit  a mode in which every command is saved at once; VACUUM needs it
    thread      a second line of work inside the same program; used so that one connection can
                wait for a lock while the other one goes on
"""

import argparse
import statistics
import threading
import time

import psycopg

from orbit.data import table_sync
from orbit.data.shop_db import connect

# The columns of the shop's orders table, in their order. order_id is the key.
ORDER_COLUMNS = [
    "order_id",
    "customer_id",
    "order_status",
    "order_purchase_timestamp",
    "order_approved_at",
    "order_delivered_carrier_date",
    "order_delivered_customer_date",
    "order_estimated_delivery_date",
]
KEY = ["order_id"]
FEED = "sync041.order_feed"
LATEST = "sync041.m_latest"  # today's batch: the newest version of every order
TARGET = "sync041.m_target"  # the warehouse table that each upsert run changes
# The dates of "yesterday". The last one comes after every message: then nothing changed.
AS_OF_DATES = ["2018-06-01", "2018-08-01", "2018-08-20", "2018-10-18"]
COLUMNS = ", ".join(ORDER_COLUMNS)

# The four ways of keeping the newest version, each wrapped in count(*) so that only one
# number travels back to Python: we time the database's work, not the transfer of rows.
DEDUP_QUERIES = {
    "DISTINCT ON": table_sync.latest_rows_sql(
        FEED, KEY, ["version DESC", "feed_id DESC"], ORDER_COLUMNS
    ),
    "ROW_NUMBER": f"""
        SELECT {COLUMNS} FROM (
            SELECT *, row_number() OVER (PARTITION BY order_id
                                         ORDER BY version DESC, feed_id DESC) AS rn
            FROM {FEED}) AS numbered
        WHERE rn = 1""",
    "NOT EXISTS": f"""
        SELECT {COLUMNS} FROM {FEED} AS f
        WHERE NOT EXISTS (SELECT 1 FROM {FEED} AS newer
                          WHERE newer.order_id = f.order_id
                            AND (newer.version, newer.feed_id) > (f.version, f.feed_id))""",
    "GROUP BY max + join": f"""
        SELECT DISTINCT ON (f.order_id) {", ".join("f." + c for c in ORDER_COLUMNS)}
        FROM {FEED} AS f
        JOIN (SELECT order_id, max(version) AS version FROM {FEED} GROUP BY order_id) AS m
          ON m.order_id = f.order_id AND m.version = f.version
        ORDER BY f.order_id, f.feed_id DESC""",
}


def median_time(conn, sql: str, runs: int) -> float:
    """Run `sql` once to warm up, then `runs` times; return the median time in seconds.

    The warm-up run loads the table's pages into memory, so that every timed run starts alike.
    """
    conn.execute(sql).fetchall()
    times = []
    for _ in range(runs):
        started = time.perf_counter()
        conn.execute(sql).fetchall()
        times.append(time.perf_counter() - started)
    return statistics.median(times)


def measure_dedup(conn, runs: int) -> None:
    """Step 1: time the four ways of keeping the newest version, without and with an index.

    The timed queries read a temporary copy of the feed, so that the index of practice 3 (if
    you ran it) does not change the first table. A temporary table disappears at the end of
    the session.
    """
    conn.execute(f"CREATE TEMP TABLE m_feed AS TABLE {FEED}")
    conn.execute("ANALYZE m_feed")
    print(f"\n1. Keep the newest version of each order ({count(conn, 'm_feed'):,} messages)")
    print(f"   {'way':<22}{'rows':>9}{'no index':>12}{'with index':>12}")
    results = {}
    for label, sql in DEDUP_QUERIES.items():
        query = f"SELECT count(*) FROM ({sql.replace(FEED, 'm_feed')}) AS q"
        rows = conn.execute(query).fetchone()[0]
        results[label] = (rows, median_time(conn, query, runs))
    # An index on (order_id, version, feed_id): sorted by order, then version, then arrival.
    conn.execute("CREATE INDEX ON m_feed (order_id, version, feed_id)")
    conn.execute("ANALYZE m_feed")
    for label, sql in DEDUP_QUERIES.items():
        query = f"SELECT count(*) FROM ({sql.replace(FEED, 'm_feed')}) AS q"
        rows, without = results[label]
        with_index = median_time(conn, query, runs)
        print(f"   {label:<22}{rows:>9,}{without * 1000:>10.0f} ms{with_index * 1000:>9.0f} ms")
    conn.execute("DROP TABLE m_feed")


def count(conn, table: str) -> int:
    """The number of rows of `table`."""
    return conn.execute(f"SELECT count(*) FROM {table}").fetchone()[0]


def build_snapshots(conn) -> None:
    """Make today's batch (m_latest) and the warehouse as it was on each date (m_asof_...)."""
    conn.execute(f"DROP TABLE IF EXISTS {LATEST}")
    conn.execute(f"CREATE TABLE {LATEST} (LIKE orders INCLUDING ALL)")
    latest = table_sync.latest_rows_sql(FEED, KEY, ["version DESC", "feed_id DESC"], ORDER_COLUMNS)
    conn.execute(f"INSERT INTO {LATEST} {latest}")
    for day in AS_OF_DATES:
        table = asof_table(day)
        conn.execute(f"DROP TABLE IF EXISTS {table}")
        conn.execute(f"CREATE TABLE {table} (LIKE orders INCLUDING ALL)")
        # the newest version among the messages sent before that day
        conn.execute(
            f"INSERT INTO {table} SELECT DISTINCT ON (order_id) {COLUMNS} FROM {FEED} "
            f"WHERE sent_at < %s ORDER BY order_id, version DESC, feed_id DESC",
            [day],
        )
        conn.execute(f"ANALYZE {table}")
    conn.execute(f"ANALYZE {LATEST}")


def asof_table(day: str) -> str:
    """The name of the snapshot table of one date: 2018-08-01 -> sync041.m_asof_20180801."""
    return "sync041.m_asof_" + day.replace("-", "")


def upsert_methods() -> dict[str, list[str]]:
    """The five ways of loading today's batch into the target, as lists of SQL commands.

    RETURNING is left out everywhere, so that no method pays for sending rows back; the number
    of rows each command wrote comes from the cursor's rowcount instead.
    """
    reload_insert = f"INSERT INTO {TARGET} SELECT {COLUMNS} FROM {LATEST}"
    return {
        "delete + reload": [f"DELETE FROM {TARGET}", reload_insert],
        "truncate + reload": [f"TRUNCATE {TARGET}", reload_insert],
        "upsert every row": [
            table_sync.upsert_sql(
                TARGET, LATEST, KEY, ORDER_COLUMNS, only_changed=False, returning=False
            )
        ],
        "upsert changed rows": [
            table_sync.upsert_sql(TARGET, LATEST, KEY, ORDER_COLUMNS, returning=False)
        ],
        "MERGE changed rows": [
            table_sync.merge_sql(TARGET, LATEST, KEY, ORDER_COLUMNS, returning=False)
        ],
    }


def wal_bytes(conn) -> int:
    """How many WAL bytes this connection has written so far.

    PostgreSQL 18+ keeps this count per connection. The numbers are passed on in batches, so
    pg_stat_force_next_flush() first asks for them to be passed on at the end of that command.
    """
    conn.execute("SELECT pg_stat_force_next_flush()")
    row = conn.execute("SELECT wal_bytes FROM pg_stat_get_backend_wal(pg_backend_pid())").fetchone()
    return int(row[0])


def one_upsert_run(conn, day: str, commands: list[str]) -> tuple[float, int, int, int]:
    """Prepare a fresh target as it was on `day`, run the commands in one transaction, measure.

    In:  an autocommit connection; the date; the SQL commands of one method.
    Out: (seconds, rows written, WAL bytes, size of the table and its index in bytes after).
    """
    # A fresh copy of the snapshot. autovacuum is switched off for this table, so that the
    # cleaning job does not start in the middle of a run and blur the times.
    conn.execute(f"DROP TABLE IF EXISTS {TARGET}")
    conn.execute(
        f"CREATE TABLE {TARGET} (LIKE orders INCLUDING ALL) WITH (autovacuum_enabled = false)"
    )
    conn.execute(f"INSERT INTO {TARGET} TABLE {asof_table(day)}")
    # A clean start: no dead row versions, fresh statistics.
    conn.execute(f"VACUUM ANALYZE {TARGET}")
    before = wal_bytes(conn)
    started = time.perf_counter()
    rows = 0
    with conn.transaction():  # BEGIN ... COMMIT around the commands, as a real load would do
        for sql in commands:
            cur = conn.execute(sql)
            rows += max(cur.rowcount, 0)  # TRUNCATE reports -1: it writes no rows
    seconds = time.perf_counter() - started
    wal = wal_bytes(conn) - before
    size = conn.execute(f"SELECT pg_total_relation_size('{TARGET}')").fetchone()[0]
    return seconds, rows, wal, size


def measure_upserts(conn, runs: int) -> None:
    """Step 2: every method on every date, `runs` times; print the medians."""
    print("\n2. Load today's batch into the warehouse table as it was on a date")
    for day in AS_OF_DATES:
        diff = table_sync.diff_tables(conn, asof_table(day), LATEST, KEY, ORDER_COLUMNS)
        before = count(conn, asof_table(day))
        share = (diff.added + diff.changed) / count(conn, LATEST)
        print(
            f"\n   as of {day}: table has {before:,} orders; batch {count(conn, LATEST):,}: "
            f"{diff.added:,} new, {diff.changed:,} changed, {diff.removed:,} removed "
            f"({share:.1%} of the batch need a write)"
        )
        print(f"   {'method':<22}{'seconds':>9}{'rows written':>14}{'WAL':>10}{'size after':>12}")
        for label, commands in upsert_methods().items():
            one_upsert_run(conn, day, commands)  # warm-up run, not counted
            results = [one_upsert_run(conn, day, commands) for _ in range(runs)]
            seconds = statistics.median(r[0] for r in results)
            rows, wal, size = results[-1][1:]  # the same in every run
            print(
                f"   {label:<22}{seconds:>9.2f}{rows:>14,}{wal / 1e6:>7.1f} MB{size / 1e6:>9.1f} MB"
            )
    conn.execute(f"DROP TABLE IF EXISTS {TARGET}")


def measure_diff(conn, runs: int) -> None:
    """Step 3: three ways of finding what changed between 1 August and today."""
    old, new = asof_table("2018-08-01"), LATEST
    others = ", ".join(ORDER_COLUMNS)
    queries = {
        "FULL JOIN, columns": table_sync.diff_sql(old, new, KEY, ORDER_COLUMNS, compare="columns"),
        "FULL JOIN, row hash": table_sync.diff_sql(old, new, KEY, ORDER_COLUMNS, compare="hash"),
        # Rows of the new table not in the old one (added or changed), and the other way round.
        "EXCEPT both ways": (
            f"(SELECT 'new' AS side, * FROM (SELECT {others} FROM {new} EXCEPT SELECT {others} FROM {old}) AS a)"
            f" UNION ALL "
            f"(SELECT 'old', * FROM (SELECT {others} FROM {old} EXCEPT SELECT {others} FROM {new}) AS b)"
        ),
    }
    print("\n3. What changed between 2018-08-01 and today (92,909 against 99,441 orders)")
    print(f"   {'way':<22}{'rows':>7}{'time':>10}")
    for label, sql in queries.items():
        rows = len(conn.execute(sql).fetchall())
        print(f"   {label:<22}{rows:>7,}{median_time(conn, sql, runs) * 1000:>7.0f} ms")
    print("   (EXCEPT lists a changed order twice, old row and new row, and names no columns)")


def check_hash(conn) -> None:
    """Step 4: the row hash in Python against the row hash in the database, for every order."""
    sql = f"SELECT {COLUMNS}, {table_sync.row_hash_sql(ORDER_COLUMNS)} FROM orders"
    started = time.perf_counter()
    rows = conn.execute(sql).fetchall()
    same = sum(table_sync.row_hash(row[:-1]) == row[-1] for row in rows)
    seconds = time.perf_counter() - started
    print(f"\n4. Row hash: Python and PostgreSQL agree on {same:,} of {len(rows):,} orders")
    print(f"   (fetching and hashing every order took {seconds:.1f} s)")


def two_writers(method: str) -> None:
    """Step 5: A and B load the same new order at the same moment; what does B get?

    A sends its upsert and keeps its transaction open for 1 second. B sends the same upsert
    in a thread; B has to wait, because A's new row holds the unique key. Then A commits.
    """
    table = "sync041.m_two"
    with connect(autocommit=True) as admin:
        admin.execute(f"DROP TABLE IF EXISTS {table}")
        admin.execute(
            f"CREATE TABLE {table} (order_id text PRIMARY KEY, order_status text NOT NULL)"
        )
    if method == "on_conflict":
        sql = (
            f"INSERT INTO {table} AS t VALUES ('new-order', %s) ON CONFLICT (order_id) "
            f"DO UPDATE SET order_status = EXCLUDED.order_status RETURNING (old.order_id IS NULL) AS inserted"
        )
    else:
        sql = (
            f"MERGE INTO {table} AS t USING (VALUES ('new-order', %s)) AS s(order_id, order_status) "
            f"ON t.order_id = s.order_id WHEN MATCHED THEN UPDATE SET order_status = s.order_status "
            f"WHEN NOT MATCHED THEN INSERT VALUES (s.order_id, s.order_status) RETURNING merge_action()"
        )
    a, b = connect(), connect()  # two connections, each with its own transaction
    outcome = {}

    def run_b():
        started = time.perf_counter()
        try:
            outcome["result"] = b.execute(sql, ["approved"]).fetchone()[0]
            b.commit()
        except psycopg.Error as error:  # what PostgreSQL refused, with its SQLSTATE code
            outcome["result"] = f"ERROR {error.sqlstate} {str(error).splitlines()[0]}"
            b.rollback()
        outcome["waited"] = time.perf_counter() - started

    first = a.execute(sql, ["created"]).fetchone()[0]
    thread = threading.Thread(target=run_b)
    thread.start()
    time.sleep(1.0)  # A keeps its transaction open; B is waiting meanwhile
    a.commit()
    thread.join()
    final = a.execute(f"SELECT order_status FROM {table}").fetchone()[0]
    a.commit()
    a.close()
    b.close()
    print(
        f"   {method}: A got {first}; B waited {outcome['waited']:.2f} s and got {outcome['result']}"
    )
    print(f"   {'':<{len(method)}}  the row ends as {final!r}")
    with connect(autocommit=True) as admin:
        admin.execute(f"DROP TABLE {table}")


def main() -> None:
    """Read the options, run the chosen steps, and delete the m_ tables at the end."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--runs", type=int, default=5, help="timed runs per measurement (default 5)"
    )
    parser.add_argument(
        "--only", choices=["dedup", "upsert", "diff", "hash", "two-writers"], help="run one step"
    )
    args = parser.parse_args()
    steps = [args.only] if args.only else ["dedup", "upsert", "diff", "hash", "two-writers"]

    with connect(autocommit=True) as conn:
        if "dedup" in steps:
            measure_dedup(conn, args.runs)
        if {"upsert", "diff"} & set(steps):
            build_snapshots(conn)
        if "upsert" in steps:
            measure_upserts(conn, args.runs)
        if "diff" in steps:
            measure_diff(conn, args.runs)
        if "hash" in steps:
            check_hash(conn)
    if "two-writers" in steps:
        print("\n5. Two connections load the same new order at the same moment")
        two_writers("on_conflict")
        two_writers("merge")
    with connect(autocommit=True) as conn:  # clean up every m_ table of this script
        for (table,) in conn.execute(
            "SELECT tablename FROM pg_tables WHERE schemaname = 'sync041' AND tablename LIKE 'm\\_%'"
        ).fetchall():
            conn.execute(f"DROP TABLE sync041.{table}")


if __name__ == "__main__":
    main()
