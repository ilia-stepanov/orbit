"""Measure the point-in-time join: three ways to write it, three kinds of index, three sizes.

How to run it, from the project folder (~/orbit), after build, keys, scd and as_of:

    uv run python sql/133-the-right-version-at-the-right-time/measure.py

It takes about two minutes. Everything happens inside ONE transaction that is rolled back at
the end (also the extension btree_gist, if it was not installed): the database is left as it was.
Other people may use the server at the same time, so every time is the median of several runs.

What this script does:
    1. Copies: items_t (every order item with its person's durable key and its moment) and
       hist (the customer history), temporary tables, so the real tables keep their indexes.
    2. For each kind of index on hist (none; a B-tree on (customer_key, valid_from); a GiST
       index on (customer_key, tsrange(valid_from, valid_to))), for each way of writing the
       join (range condition; LATERAL ... ORDER BY valid_from DESC LIMIT 1; range type @>),
       and for three sizes (one order; one day, Black Friday 2017; all 112,650 items), it
       times the query and prints the kind of join PostgreSQL chose. (LATERAL with no index
       over all items is skipped: one day already takes seconds.)
    3. The size of each index.
    4. An exclusion constraint: the GiST index can also forbid two versions of one person that
       overlap in time. It is added to the copy, and an overlapping version is refused.
    5. The first fill of the new column, on a copy of the fact table: ADD COLUMN plus UPDATE
       of every row, and the size of the copy before and after (the UPDATE writes a new copy
       of every row and leaves the old one behind as a dead row). Then the time of
       orbit.star.as_of's whole job run again on the real table (it updates nothing).

Words used below:
    B-tree      PostgreSQL's usual index: a sorted list of values that points to the rows; on
                (customer_key, valid_from) it is sorted by person, then by start, so it can
                jump to one person and walk their versions backwards from a moment
    GiST        an index for shapes and ranges: it can answer "which ranges contain this
                moment" or "which ranges overlap this one"
    tsrange     PostgreSQL's range of timestamps; tsrange(a, b) includes a and excludes b by
                default, [a, b), the same half-open rule as our versions
    @>          "contains": tsrange(valid_from, valid_to) @> t is true when t is in the range
    btree_gist  an extension (an add-on shipped with PostgreSQL) that lets a GiST index hold
                ordinary columns such as customer_key next to the range
    hash join   PostgreSQL reads one side into a lookup table in memory (by person here) and
                looks every row of the other side up in it
    nested loop for each row of one side, look the other side up, here through an index
"""

import statistics
import time

import psycopg

from orbit.data.shop_db import connect
from orbit.star import as_of

# The three ways of writing the join. {where} picks the size: one order, one day, or all.
FORMS = {
    "range": """SELECT count(*), sum(h.customer_version_key)
        FROM (SELECT * FROM items_t {where}) AS i
        LEFT JOIN hist AS h ON h.customer_key = i.customer_key
         AND h.valid_from <= i.t AND i.t < h.valid_to""",
    "lateral": """SELECT count(*), sum(h.customer_version_key)
        FROM (SELECT * FROM items_t {where}) AS i
        LEFT JOIN LATERAL (SELECT customer_version_key FROM hist AS h
                           WHERE h.customer_key = i.customer_key AND h.valid_from <= i.t
                           ORDER BY h.valid_from DESC LIMIT 1) AS h ON true""",
    "tsrange @>": """SELECT count(*), sum(h.customer_version_key)
        FROM (SELECT * FROM items_t {where}) AS i
        LEFT JOIN hist AS h ON h.customer_key = i.customer_key
         AND tsrange(h.valid_from, h.valid_to) @> i.t""",
}

# The three kinds of index on the copy of the history.
INDEXES = {
    "no index": None,
    "B-tree (customer_key, valid_from)": "CREATE INDEX hist_idx ON hist (customer_key, valid_from)",
    "GiST (customer_key, tsrange)": (
        "CREATE INDEX hist_idx ON hist USING gist (customer_key, tsrange(valid_from, valid_to))"
    ),
}


def median_ms(conn, sql: str, runs: int) -> tuple[float, tuple]:
    """Run `sql` `runs` times. Out: the median time in milliseconds, and the answer."""
    times, answer = [], None
    for _ in range(runs):
        started = time.perf_counter()
        answer = conn.execute(sql).fetchone()
        times.append(time.perf_counter() - started)
    return 1000 * statistics.median(times), answer


def join_kind(conn, sql: str) -> str:
    """The kind of join PostgreSQL chose for `sql`, read from EXPLAIN (the plan, not run)."""
    plan = [row[0] for row in conn.execute("EXPLAIN (COSTS OFF) " + sql).fetchall()]
    for line in plan:
        if "Hash" in line and "Join" in line:
            return "hash join"
        if "Nested Loop" in line:
            index = next((p for p in plan if "Index Scan" in p and "hist" in p), "")
            return "nested loop + " + ("index" if index else "full read of hist")
    return "?"


def main() -> None:
    """Time the join in every combination, then the first fill; roll everything back."""
    with connect() as conn:
        try:
            # Step 1: the copies, with indexes on items_t so that picking the size is cheap
            conn.execute("CREATE EXTENSION IF NOT EXISTS btree_gist")
            conn.execute(f"""
                CREATE TEMPORARY TABLE items_t AS
                SELECT f.order_id, f.order_item_id, f.customer_key,
                       o.order_purchase_timestamp AS t
                FROM {as_of.FACT} AS f JOIN orders AS o ON o.order_id = f.order_id;
                CREATE INDEX ON items_t (order_id);
                CREATE INDEX ON items_t (t);
                CREATE TEMPORARY TABLE hist AS SELECT * FROM {as_of.HISTORY};
                ANALYZE items_t;
            """)
            sizes = {
                "one order": "WHERE order_id = 'adfb144a67fa41dcd8a2b7685e40605b'",
                "one day": "WHERE t >= '2017-11-24' AND t < '2017-11-25'",
                "all items": "",
            }
            # Step 2: every combination
            print(f"{'index':<34} {'way':<11} {'size':<10} {'median':>11}  rows  join")
            index_sizes = {}
            for index_name, index_sql in INDEXES.items():
                conn.execute("DROP INDEX IF EXISTS hist_idx")
                if index_sql:
                    conn.execute(index_sql)
                    size = conn.execute("SELECT pg_relation_size('hist_idx')").fetchone()[0]
                    index_sizes[index_name] = size
                conn.execute("ANALYZE hist")
                for form, template in FORMS.items():
                    for size_name, where in sizes.items():
                        sql = template.format(where=where)
                        if index_sql is None and form == "lateral" and size_name == "all items":
                            print(f"{index_name:<34} {form:<11} {size_name:<10} {'skipped':>11}")
                            continue
                        slow = index_sql is None and form == "lateral"
                        runs = 3 if (size_name == "all items" or slow) else 7
                        ms, answer = median_ms(conn, sql, runs)
                        print(
                            f"{index_name:<34} {form:<11} {size_name:<10} {ms:9.2f} ms "
                            f"{answer[0]:>6}  {join_kind(conn, sql)}"
                        )
            # Step 3: the size of each index (the history itself: for comparison)
            print("\nSizes:")
            table = conn.execute("SELECT pg_relation_size('hist')").fetchone()[0]
            print(f"  the copy of the history (table only)   {table / 1e6:6.1f} MB")
            for name, size in index_sizes.items():
                print(f"  {name:<38} {size / 1e6:6.1f} MB")

            # Step 4: an exclusion constraint on the copy: no two versions of one person may
            # overlap (&&: "overlaps"). Adding it checks every pair of the person's versions.
            started = time.perf_counter()
            conn.execute(
                "ALTER TABLE hist ADD CONSTRAINT no_overlap EXCLUDE USING gist "
                "(customer_key WITH =, tsrange(valid_from, valid_to) WITH &&)"
            )
            print(f"\nExclusion constraint added in {time.perf_counter() - started:.2f} s.")
            conn.execute("SAVEPOINT before_bad_row")  # so that the error below undoes only it
            try:
                conn.execute("""
                    INSERT INTO hist
                    SELECT -999, customer_key, customer_unique_id, 9, zip_code_prefix, city,
                           state, valid_from + interval '1 day', '2017-12-31', false
                    FROM hist WHERE customer_version_key = 11218""")
                print("  an overlapping version was accepted (unexpected)")
            except psycopg.errors.ExclusionViolation as error:  # the rule said no
                conn.execute("ROLLBACK TO SAVEPOINT before_bad_row")
                print(f"  an overlapping version is refused: {type(error).__name__}")

            # Step 5: the first fill of the column, on a copy of the fact table (an UPDATE that
            # is rolled back still leaves its new row copies behind as dead rows, so the real
            # table is not used for this), then orbit.star.as_of's job on the real table: its
            # second run, which updates nothing.
            print("\nThe first fill of the column, on a copy of the fact table:")
            fills, grown = [], None
            for _ in range(3):
                conn.execute("DROP TABLE IF EXISTS fact_copy")
                columns = [
                    r[0]
                    for r in conn.execute(
                        "SELECT column_name FROM information_schema.columns "
                        "WHERE table_schema = 'star' AND table_name = 'fact_order_items' "
                        "AND column_name <> %s ORDER BY ordinal_position",
                        (as_of.COLUMN,),
                    ).fetchall()
                ]
                conn.execute(
                    f"CREATE TEMPORARY TABLE fact_copy AS SELECT {', '.join(columns)} "
                    f"FROM {as_of.FACT} ORDER BY order_id, order_item_id"
                )
                conn.execute("ALTER TABLE fact_copy ADD PRIMARY KEY (order_id, order_item_id)")
                before = conn.execute("SELECT pg_relation_size('fact_copy')").fetchone()[0]
                started = time.perf_counter()
                conn.execute(as_of.STEP_MOMENTS)
                conn.execute(as_of.lookup_sql("stg_fact_moments"))
                conn.execute(f"ALTER TABLE fact_copy ADD COLUMN {as_of.COLUMN} integer")
                updated = conn.execute(as_of.STEP_WRITE.replace(as_of.FACT, "fact_copy")).rowcount
                fills.append(time.perf_counter() - started)
                grown = conn.execute("SELECT pg_relation_size('fact_copy')").fetchone()[0]
            print(
                f"  moments + lookup + ADD COLUMN + UPDATE: {updated:,} rows, "
                f"median {statistics.median(fills):.2f} s"
            )
            print(
                f"  the copy (table only): {before / 1e6:.1f} MB before, "
                f"{grown / 1e6:.1f} MB right after the UPDATE"
            )
            seconds = []
            for _ in range(5):
                started = time.perf_counter()
                second = as_of.apply(conn)
                seconds.append(time.perf_counter() - started)
            print(
                f"  orbit.star.as_of's job again on the real table: {second['updated']} rows "
                f"updated, median {statistics.median(seconds):.2f} s"
            )
        finally:
            conn.rollback()
    print("\nRolled back: the database is as it was.")


if __name__ == "__main__":
    main()
