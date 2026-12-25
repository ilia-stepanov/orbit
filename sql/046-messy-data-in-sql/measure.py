"""Measure two things of 'Messy data in SQL': ways of sampling a table, and LATERAL against a join.

How to run it, from the project folder (~/orbit), with the database running and the made-up
contacts written (uv run python -m orbit.data.contacts):

    uv run python sql/046-messy-data-in-sql/measure.py
    uv run python sql/046-messy-data-in-sql/measure.py --runs 7

It takes about a minute. It changes nothing: the indexes of step 3 are built inside a
transaction that is thrown away (rolled back) at the end.

What this script does:
    1. Sampling: it takes about 1% of the table geolocation (1,000,163 rows) in five ways and
       prints the median time of each: TABLESAMPLE SYSTEM, TABLESAMPLE BERNOULLI,
       WHERE random() < 0.01, ORDER BY random() LIMIT 10000, and a hash of the zip code
       prefix and the row's position. A full count of the table is the yardstick.
    2. How random is each sample: it takes 20 samples with SYSTEM and 20 with BERNOULLI (seeds
       1 to 20) and prints how much their average latitude jumps from sample to sample (the
       standard deviation of the 20 averages). A sample whose average jumps more is less
       trustworthy.
    3. LATERAL against a join: for the first 500 made-up contacts, the category each person
       bought most often, found (a) with LEFT JOIN LATERAL, which runs a subquery once per
       contact, (b) with one join and ROW_NUMBER for all 500 at once, and (c) with LATERAL
       again after two indexes are built, on customers(customer_unique_id) and
       orders(customer_id). It checks that all
       three give the same answer.

Words used below:
    TABLESAMPLE SYSTEM (1)     keeps each 8 kB page of the table with a chance of 1%, with all
                               its rows; it reads only the pages it keeps
    TABLESAMPLE BERNOULLI (1)  keeps each row with a chance of 1%; it reads every row
    REPEATABLE (seed)          the same seed gives the same sample while the table is unchanged
    LATERAL                    a subquery in FROM that may use the columns of the tables to its
                               left; it runs once for each row on the left
    ROW_NUMBER                 a window function that numbers the rows of each group: 1, 2, 3
    index                      a sorted list of a column's values with the rows they are in,
                               so that the database finds rows without reading the whole table
    median                     the middle value of the sorted times: one slow run (another
                               program was busy) does not move it, as it would move the average
"""

import argparse
import statistics
import time

from orbit.data.shop_db import connect

# Step 1: about 1% of geolocation in five ways, and the full count as the yardstick. Each query
# returns the number of rows and the average latitude of its sample.
SAMPLES = {
    "full count (yardstick)": "SELECT count(*), avg(geolocation_lat) FROM geolocation",
    "TABLESAMPLE SYSTEM (1)": (
        "SELECT count(*), avg(geolocation_lat) FROM geolocation"
        " TABLESAMPLE SYSTEM (1) REPEATABLE (46)"
    ),
    "TABLESAMPLE BERNOULLI (1)": (
        "SELECT count(*), avg(geolocation_lat) FROM geolocation"
        " TABLESAMPLE BERNOULLI (1) REPEATABLE (46)"
    ),
    "WHERE random() < 0.01": (
        "SELECT count(*), avg(geolocation_lat) FROM geolocation WHERE random() < 0.01"
    ),
    "ORDER BY random() LIMIT 10000": (
        "SELECT count(*), avg(geolocation_lat) FROM"
        " (SELECT geolocation_lat FROM geolocation ORDER BY random() LIMIT 10000) AS s"
    ),
    # geolocation has no key, so the hash is taken of the zip prefix and the row's physical
    # position (ctid); for a table with a key, hash the key, as 6_sampling.sql does.
    "hash bucket < 1 (of 100)": (
        "SELECT count(*), avg(geolocation_lat) FROM geolocation"
        " WHERE ('x' || left(md5(geolocation_zip_code_prefix || ctid::text), 8))"
        "::bit(32)::bigint % 100 < 1"
    ),
}

# Step 2: one sample with a given method and seed; returns its average latitude.
SAMPLE_AVERAGE = (
    "SELECT avg(geolocation_lat) FROM geolocation TABLESAMPLE {method} (1) REPEATABLE ({seed})"
)

# Step 3: the most bought category of each of the first 500 contacts, three ways. Each query
# returns one checksum row: how many contacts got a category, and a hash of all the answers.
LATERAL_SQL = """
SELECT count(category), md5(string_agg(c.contact_id || ':' || category, ',' ORDER BY c.contact_id))
FROM customer_contacts AS c
LEFT JOIN LATERAL (
    SELECT t.product_category_name_english AS category
    FROM customers AS cu
    JOIN orders AS o ON o.customer_id = cu.customer_id
    JOIN order_items AS i ON i.order_id = o.order_id
    JOIN products AS p ON p.product_id = i.product_id
    JOIN category_translation AS t ON t.product_category_name = p.product_category_name
    WHERE cu.customer_unique_id = c.person
    GROUP BY 1
    ORDER BY count(*) DESC, 1
    LIMIT 1
) AS top ON true
WHERE c.contact_id <= 500
"""

JOIN_SQL = """
WITH counted AS (
    SELECT c.contact_id, t.product_category_name_english AS category, count(*) AS items
    FROM customer_contacts AS c
    JOIN customers AS cu ON cu.customer_unique_id = c.person
    JOIN orders AS o ON o.customer_id = cu.customer_id
    JOIN order_items AS i ON i.order_id = o.order_id
    JOIN products AS p ON p.product_id = i.product_id
    JOIN category_translation AS t ON t.product_category_name = p.product_category_name
    WHERE c.contact_id <= 500
    GROUP BY 1, 2
),
ranked AS (
    SELECT *, row_number() OVER (PARTITION BY contact_id ORDER BY items DESC, category) AS n
    FROM counted
)
SELECT count(category), md5(string_agg(contact_id || ':' || category, ',' ORDER BY contact_id))
FROM ranked
WHERE n = 1
"""

# Two indexes that let the subquery of LATERAL find one person's orders without reading the
# whole tables: customers by person, and orders by customer_id. (order_items is already
# found by order_id through its primary key.)
INDEX_SQL = (
    "CREATE INDEX customers_person_tmp ON customers (customer_unique_id);"
    " CREATE INDEX orders_customer_tmp ON orders (customer_id)"
)


def median_ms(conn, sql: str, runs: int) -> tuple[float, tuple]:
    """Run `sql` once to warm up, then `runs` times.

    Out: the median time in milliseconds, and the answer (one row) of the last run.
    """
    conn.execute(sql).fetchone()  # warm-up: the table's pages come into memory
    times, answer = [], None
    for _ in range(runs):
        start = time.perf_counter()
        answer = conn.execute(sql).fetchone()
        times.append((time.perf_counter() - start) * 1000)
    return statistics.median(times), answer


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--runs", type=int, default=7, help="timed runs per query (default 7)")
    args = parser.parse_args()

    with connect() as conn:
        # Step 1: the five ways of sampling, and the yardstick.
        print(f"About 1% of geolocation, medians of {args.runs} runs:")
        for name, sql in SAMPLES.items():
            ms, (rows, lat) = median_ms(conn, sql, args.runs)
            print(f"  {name:<32} {ms:8.1f} ms   {rows:>9,} rows   average latitude {lat:.3f}")
        conn.rollback()

        # Step 2: how much the average latitude of a 1% sample jumps between seeds.
        print("\nAverage latitude of 20 samples of 1% (seeds 1 to 20):")
        for method in ("SYSTEM", "BERNOULLI"):
            averages = [
                conn.execute(SAMPLE_AVERAGE.format(method=method, seed=seed)).fetchone()[0]
                for seed in range(1, 21)
            ]
            spread = statistics.stdev(averages)  # the sample standard deviation of the 20
            print(
                f"  {method:<10} from {min(averages):.3f} to {max(averages):.3f},"
                f" standard deviation {spread:.3f}"
            )
        conn.rollback()

        # Step 3: LATERAL against one join, then LATERAL with indexes (thrown away at the end).
        runs = max(3, args.runs // 2)  # the LATERAL version is slow: fewer runs
        print(f"\nMost bought category of 500 contacts, medians of {runs} runs:")
        lateral_ms, lateral = median_ms(conn, LATERAL_SQL, runs)
        join_ms, joined = median_ms(conn, JOIN_SQL, runs)
        try:
            conn.execute(INDEX_SQL)  # inside the open transaction: rolled back below
            indexed_ms, indexed = median_ms(conn, LATERAL_SQL, runs)
        finally:
            conn.rollback()  # the indexes disappear again
        print(f"  LATERAL, once per contact       {lateral_ms:8.1f} ms")
        print(f"  one join + ROW_NUMBER           {join_ms:8.1f} ms")
        print(f"  LATERAL with two indexes        {indexed_ms:8.1f} ms")
        print(
            f"  same answer: {lateral == joined == indexed} ({lateral[0]} contacts with a category)"
        )


if __name__ == "__main__":
    main()
