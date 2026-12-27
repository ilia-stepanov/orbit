"""Measure what a key costs: four kinds of key for the same fact table, and a counter's holes.

How to run it, from the project folder (~/orbit), after the build and the keys:

    uv run python -m orbit.star.build
    uv run python -m orbit.star.keys
    uv run python sql/130-keys/measure.py              # about one minute
    uv run python sql/130-keys/measure.py --runs 15    # more runs per query

It writes only into a schema of its own, lab130, which it deletes again at the end (and at
the start, if an earlier run was stopped halfway). If it is ever left behind:
    docker exec -it orbit-postgres psql -U orbit -d orbit -c "DROP SCHEMA lab130 CASCADE;"

What this script does:
    1. It copies the star's fact table and three of its dimensions (customer, product, seller)
       four times into lab130, each time with another kind of key in the key columns:
         text     the source's id itself, 32 characters (the natural key, as the build had it)
         uuid     md5 of the source's id, stored in 16 bytes (a hash key, as Data Vault does)
         bigint   a 64-bit hash of the source's id, 8 bytes (hashtextextended)
         integer  our surrogate key from the key map, 4 bytes
    2. Each copy gets the same indexes: its primary key, and one index on each of the three
       key columns, as a row store usually has for joins and for deleting a dimension row.
    3. It prints the size of each fact table, of its indexes, and of the three dimensions.
    4. It times two queries on each copy: a report (revenue per customer state, seller state
       and category: three joins and a GROUP BY), and the same three joins with only a count
       and a sum. One warm-up run, then --runs runs in turns (text, uuid, bigint, integer,
       text, ...), so that a busy moment of the server hits all four alike. It prints the
       median and checks that the four copies give identical answers.
    5. It checks the hash keys for collisions (two ids, one hash).
    6. It shows how a counter (an identity column, which uses a sequence) leaves holes, inside
       a transaction that is rolled back at the end: INSERT ... ON CONFLICT DO NOTHING takes a
       number for every row it tries, and a rolled-back insert keeps its numbers used up.

Words used below:
    surrogate key   a number the warehouse makes up to name a row (customer_key 1, 2, 3 ...)
    hash key        a key computed from the source's id by a hash function: the same id always
                    gives the same hash, so no lookup table is needed
    md5             a hash function: any text in, 128 bits (16 bytes) out, written as 32
                    hexadecimal characters; '::uuid' stores those 16 bytes as the type uuid
    index           a sorted copy of a column with pointers to the rows ('Indexes and query
                    plans'); its size grows with the width of the key
    median          the middle value of the sorted times: one slow run does not move it
    sequence        PostgreSQL's counter: nextval() gives 1, 2, 3 ... and never gives a number
                    back, not even when the transaction that took it is rolled back
"""

import argparse
import statistics
import time

# The four kinds of key: the name, the SQL type, and the SQL that computes the key of a
# dimension row d from its business key d.bk or its surrogate key d.sk.
KINDS = (
    ("text", "text", "d.bk"),
    ("uuid", "uuid", "md5(d.bk)::uuid"),
    ("bigint", "bigint", "hashtextextended(d.bk, 0)"),
    ("integer", "integer", "d.sk"),
)

# The three dimensions: short name, table in star, business key column, surrogate key column,
# and the one descriptive column the report needs.
DIMS = (
    ("customer", "dim_customer", "customer_unique_id", "customer_key", "state"),
    ("product", "dim_product", "product_id", "product_key", "category"),
    ("seller", "dim_seller", "seller_id", "seller_key", "state"),
)

REPORT = """
SELECT c.label AS customer_state, s.label AS seller_state, p.label AS category,
       sum(f.price) AS revenue, count(*) AS items
FROM lab130.fact_{kind} AS f
JOIN lab130.customer_{kind} AS c ON c.k = f.customer_k
JOIN lab130.product_{kind} AS p ON p.k = f.product_k
JOIN lab130.seller_{kind} AS s ON s.k = f.seller_k
GROUP BY 1, 2, 3
ORDER BY 1, 2, 3
"""

# The same three joins without the grouping: here the joins are almost all the work, so the
# width of the key shows more clearly.
JOINS_ONLY = """
SELECT count(*) AS items, sum(f.price) AS revenue
FROM lab130.fact_{kind} AS f
JOIN lab130.customer_{kind} AS c ON c.k = f.customer_k
JOIN lab130.product_{kind} AS p ON p.k = f.product_k
JOIN lab130.seller_{kind} AS s ON s.k = f.seller_k
"""


def make_copies(conn) -> None:
    """Step 1 and 2: the four copies of the fact table and its three dimensions, in lab130."""
    conn.execute("DROP SCHEMA IF EXISTS lab130 CASCADE; CREATE SCHEMA lab130")
    for kind, sql_type, key_sql in KINDS:
        for name, table, bk, sk, label in DIMS:
            # One row per real dimension row (the unknown row -1 has no business key: left out;
            # no fact row points to it in the real data).
            conn.execute(f"""
                CREATE TABLE lab130.{name}_{kind} AS
                SELECT {key_sql}::{sql_type} AS k, d.label
                FROM (SELECT {bk} AS bk, {sk} AS sk, {label} AS label
                      FROM star.{table} WHERE {sk} > 0) AS d;
                ALTER TABLE lab130.{name}_{kind} ADD PRIMARY KEY (k);
            """)
        # The fact table: the same rows in the same order, only the three keys differ. The
        # other columns are copied as they are (order_id stays text in all four).
        keys = {}
        joins = []
        for name, table, bk, sk, _ in DIMS:
            keys[name] = key_sql.replace("d.bk", f"{name}.{bk}").replace("d.sk", f"{name}.{sk}")
            joins.append(f"JOIN star.{table} AS {name} ON {name}.{sk} = f.{sk}")
        conn.execute(f"""
            CREATE TABLE lab130.fact_{kind} AS
            SELECT f.order_id, f.order_item_id,
                   {keys["customer"]}::{sql_type} AS customer_k,
                   {keys["product"]}::{sql_type} AS product_k,
                   {keys["seller"]}::{sql_type} AS seller_k,
                   f.order_profile_key, f.purchase_date_key, f.estimated_delivery_date_key,
                   f.delivered_date_key, f.price, f.freight_value
            FROM star.fact_order_items AS f
            {" ".join(joins)}
            ORDER BY f.order_id, f.order_item_id;
            ALTER TABLE lab130.fact_{kind} ADD PRIMARY KEY (order_id, order_item_id);
            CREATE INDEX ON lab130.fact_{kind} (customer_k);
            CREATE INDEX ON lab130.fact_{kind} (product_k);
            CREATE INDEX ON lab130.fact_{kind} (seller_k);
        """)
    # fresh statistics for every new table of lab130, so that the planner plans all four alike
    tables = conn.execute("SELECT tablename FROM pg_tables WHERE schemaname = 'lab130'").fetchall()
    for (table,) in tables:
        conn.execute(f"ANALYZE lab130.{table}")
    conn.commit()


def sizes(conn) -> None:
    """Step 3: print the sizes of each copy, in MB (1 MB = 1,000,000 bytes)."""
    print("kind      fact rows  fact indexes  key indexes  bytes/row  dims (with indexes)")
    for kind, _, _ in KINDS:
        heap, indexes, rows = conn.execute(
            f"SELECT pg_relation_size('lab130.fact_{kind}'), "
            f"pg_indexes_size('lab130.fact_{kind}'), count(*) FROM lab130.fact_{kind}"
        ).fetchone()
        # the three indexes on the key columns alone (without the primary key)
        key_indexes = conn.execute(
            "SELECT sum(pg_relation_size(indexrelid))::bigint FROM pg_index "
            "WHERE indrelid = %s::regclass AND NOT indisprimary",
            (f"lab130.fact_{kind}",),
        ).fetchone()[0]
        dims = sum(
            conn.execute(f"SELECT pg_total_relation_size('lab130.{name}_{kind}')").fetchone()[0]
            for name, *_ in DIMS
        )
        print(
            f"{kind:<8} {heap / 1e6:7.1f} MB {indexes / 1e6:10.1f} MB {key_indexes / 1e6:9.1f} MB"
            f" {heap / rows:9.0f}  {dims / 1e6:8.1f} MB"
        )


def timings(conn, runs: int) -> None:
    """Step 4: time both queries on each copy, in turns, and compare the answers."""
    for title, query in (("report, grouped", REPORT), ("joins only", JOINS_ONLY)):
        answers = {kind: conn.execute(query.format(kind=kind)).fetchall() for kind, _, _ in KINDS}
        times: dict[str, list[float]] = {kind: [] for kind, _, _ in KINDS}
        for _ in range(runs):
            for kind, _, _ in KINDS:  # in turns: text, uuid, bigint, integer, text, ...
                started = time.perf_counter()
                conn.execute(query.format(kind=kind)).fetchall()
                times[kind].append((time.perf_counter() - started) * 1000)
        same = all(a == answers["text"] for a in answers.values())
        rows = len(answers["text"])
        print(f"\n{title}: three joins, {rows} rows; identical answers in all four: {same}")
        for kind, _, _ in KINDS:
            t = sorted(times[kind])
            median = statistics.median(t)
            print(f"  {kind:<8} median {median:6.1f} ms  (fastest {t[0]:.1f}, slowest {t[-1]:.1f})")


def collisions(conn) -> None:
    """Step 5: do two different ids ever get the same hash? Count distinct ids and hashes."""
    print("\nhash collisions (ids, distinct md5, distinct 64-bit hash):")
    for name, table, bk, sk, _ in DIMS:
        ids, md5s, h64 = conn.execute(
            f"SELECT count(DISTINCT {bk}), count(DISTINCT md5({bk})), "
            f"count(DISTINCT hashtextextended({bk}, 0)) FROM star.{table} WHERE {sk} > 0"
        ).fetchone()
        print(f"  {name:<9} {ids:>7,} {md5s:>7,} {h64:>7,}")


def counter_holes(conn) -> None:
    """Step 6: the holes a sequence leaves. Everything here is rolled back at the end."""
    print("\na counter (identity column) and its holes:")
    conn.execute("""
        CREATE TEMPORARY TABLE ids_with_counter (
            k integer GENERATED ALWAYS AS IDENTITY,   -- numbered by a sequence: 1, 2, 3 ...
            bk text PRIMARY KEY
        )
    """)
    people = "SELECT customer_unique_id FROM star.dim_customer WHERE customer_key > 0"
    conn.execute(f"INSERT INTO ids_with_counter (bk) {people} ORDER BY customer_key")
    last = conn.execute("SELECT max(k) FROM ids_with_counter").fetchone()[0]
    print(f"  first load: {last:,} people, keys 1 to {last:,}")
    # The same people again, as a nightly job would send them: all are skipped...
    inserted = conn.execute(
        f"INSERT INTO ids_with_counter (bk) {people} ON CONFLICT (bk) DO NOTHING"
    ).rowcount
    # ...and then one new person arrives.
    conn.execute("INSERT INTO ids_with_counter (bk) VALUES ('new person 1')")
    k1 = conn.execute("SELECT k FROM ids_with_counter WHERE bk = 'new person 1'").fetchone()[0]
    print(f"  same people again with ON CONFLICT DO NOTHING: {inserted} inserted;")
    print(f"  the next new person gets key {k1:,} (not {last + 1:,})")
    # A load that fails and is rolled back (a SAVEPOINT is a point to roll back to, inside
    # the transaction) still uses up its numbers.
    conn.execute("SAVEPOINT failed_load")
    conn.execute(
        "INSERT INTO ids_with_counter (bk) SELECT 'failed ' || g FROM generate_series(1, 1000) g"
    )
    conn.execute("ROLLBACK TO SAVEPOINT failed_load")
    conn.execute("INSERT INTO ids_with_counter (bk) VALUES ('new person 2')")
    k2 = conn.execute("SELECT k FROM ids_with_counter WHERE bk = 'new person 2'").fetchone()[0]
    print(f"  after a rolled-back load of 1,000 rows, the next new person gets key {k2:,}")
    print(f"  (not {k1 + 1:,}): the counter never gives numbers back")
    # The key map's way, max + row_number(), on the same situation: no holes.
    top = conn.execute(
        "SELECT max(surrogate_key) FROM star.key_map WHERE dimension = 'customer'"
    ).fetchone()[0]
    print(f"  the key map's rule (highest key + 1) would give {top + 1:,} both times")
    conn.rollback()


def main() -> None:
    """Make the copies, measure, and delete lab130 again, whatever happens."""
    parser = argparse.ArgumentParser(description="Measure four kinds of key on the star.")
    parser.add_argument("--runs", type=int, default=9, help="timed runs per query (default 9)")
    args = parser.parse_args()

    from orbit.data.shop_db import connect

    with connect() as conn:
        try:
            started = time.perf_counter()
            make_copies(conn)
            print(f"copies made in {time.perf_counter() - started:.1f} s\n")
            sizes(conn)
            timings(conn, args.runs)
            collisions(conn)
            conn.commit()
            counter_holes(conn)
        finally:
            conn.rollback()
            conn.execute("DROP SCHEMA IF EXISTS lab130 CASCADE")
            conn.commit()


if __name__ == "__main__":
    main()
