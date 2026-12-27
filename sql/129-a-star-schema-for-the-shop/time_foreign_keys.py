"""Time two ways of filling the fact table: foreign keys declared first, or added after the rows.

How to run it, from the project folder (~/orbit):

    uv run python sql/129-a-star-schema-for-the-shop/time_foreign_keys.py

It changes nothing that stays: everything runs inside one transaction that is rolled back at
the end. It takes about half a minute.

What this script does:
    1. It runs the build of orbit.star.build up to the dimensions (staging and the five
       dimension tables), inside a transaction that is never committed.
    2. Way A: it creates the fact table WITH its seven foreign keys in CREATE TABLE, then
       inserts the 112,650 rows. PostgreSQL checks the seven keys for every row as it arrives.
    3. Way B: it creates the fact table WITHOUT foreign keys, inserts the rows, and adds the
       seven foreign keys afterwards (what orbit.star.build does). PostgreSQL then checks each
       key once, for all rows together.
    4. Each way runs --runs times (each time undone with a savepoint); it prints the medians.

Words used below:
    foreign key   a rule that a column's values must exist as the key of another table
                  ('Meet the data: load the shop into Postgres')
    savepoint     a mark inside a transaction; ROLLBACK TO SAVEPOINT undoes everything after
                  the mark and keeps what came before (here: the dimensions)
    median        the middle value of the sorted times; one slow run does not move it
"""

import argparse
import re
import statistics
import time

from orbit.star import build


def main() -> None:
    parser = argparse.ArgumentParser(description="Time foreign keys first or after the rows.")
    parser.add_argument("--runs", type=int, default=5, help="runs of each way (default 5)")
    args = parser.parse_args()

    from orbit.data.shop_db import connect

    # Way A's table: the build's CREATE TABLE with a REFERENCES after each key column.
    references = {
        "customer_unique_id text NOT NULL": "star.dim_customer",
        "product_id text NOT NULL": "star.dim_product",
        "seller_id text NOT NULL": "star.dim_seller",
        "order_profile_key smallint NOT NULL": "star.dim_order_profile",
        "purchase_date_key integer NOT NULL": "star.dim_date",
        "estimated_delivery_date_key integer NOT NULL": "star.dim_date",
        "delivered_date_key integer": "star.dim_date",
    }
    keys_first = build.STEP_FACT
    for column, table in references.items():
        keys_first = re.sub(rf"\b{column},", f"{column} REFERENCES {table},", keys_first)
    assert keys_first.count("REFERENCES") == 7, "the build's CREATE TABLE has changed"

    ways = {
        "A: keys in CREATE TABLE, then insert": [keys_first],
        "B: insert, then add the keys": [build.STEP_FACT, build.STEP_FACT_KEYS],
    }
    with connect() as conn:
        # Step 1: everything before the fact table (start, staging, dimensions).
        fact_step = [name for name, _ in build.STEPS].index("fact_order_items")
        for _, sql in build.STEPS[:fact_step]:
            if callable(sql):
                sql(conn)  # the one step written in Python (the holidays)
            else:
                conn.execute(sql)
        times: dict[str, list[float]] = {way: [] for way in ways}
        for _ in range(args.runs):
            for way, statements in ways.items():
                conn.execute("SAVEPOINT before_fact")
                started = time.perf_counter()
                for sql in statements:
                    conn.execute(sql)
                times[way].append(time.perf_counter() - started)
                conn.execute("ROLLBACK TO SAVEPOINT before_fact")  # undo this way's table
        conn.rollback()  # undo everything: the database is as it was
    for way, seconds in times.items():
        print(f"{way:<40} median {statistics.median(seconds):.2f} s over {args.runs} runs")


if __name__ == "__main__":
    main()
