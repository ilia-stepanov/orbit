"""Types 1, 2 and 3 side by side, on the shop's real history of addresses, in plain Python.

How to run it, from the project folder (~/orbit), after the history (orbit.star.scd):

    uv run python sql/132-history-slowly-changing-dimensions/three_types.py

It only reads the database. It takes a few seconds.

What this script does:
    1. Reads the history of addresses: one row per order (99,441), with the person, the moment
       of purchase and the address written on the order.
    2. Plays the three orders of person d44ccec1... into a type 1, a type 2 and a type 3 table,
       one day at a time, with the functions of src/orbit/star/scd.py, and prints each table
       after each day.
    3. Plays the whole history into all three types and compares: type 1 with the build's
       dim_customer, type 2 with star.dim_customer_history (made by SQL), and counts what
       type 3 forgets.

Words used below:
    type 1    overwrite: one row per person, the newest address, no history
    type 2    one row (version) per address, with valid_from (included) and valid_to (excluded)
    type 3    one row per person with the current address and ONE previous address
    batch     the rows of one day, loaded together
"""

from collections import defaultdict

from orbit.data.shop_db import connect
from orbit.star import scd

PERSON = "d44ccec15f5f86d14d6a2cfa67da1975"

# One row per order: the person, the moment, and the address as a tuple (zip, city, state).
HISTORY_SQL = """
SELECT c.customer_unique_id, o.order_purchase_timestamp,
       c.customer_zip_code_prefix, c.customer_city, c.customer_state
FROM orders AS o JOIN customers AS c ON c.customer_id = o.customer_id
"""


def main() -> None:
    """Read the history, show the three types on one person, then compare them on everyone."""
    with connect() as conn:
        rows = [(p, t, (z, ci, s)) for p, t, z, ci, s in conn.execute(HISTORY_SQL).fetchall()]
        dim_customer = {
            p: (z, ci, s)
            for p, z, ci, s in conn.execute(
                "SELECT customer_unique_id, zip_code_prefix, city, state FROM star.dim_customer "
                "WHERE customer_key <> -1"
            ).fetchall()
        }
        history_sql = conn.execute(
            "SELECT customer_unique_id, (zip_code_prefix, city, state)::text, valid_from, "
            "valid_to, version FROM star.dim_customer_history WHERE customer_key <> -1"
        ).fetchall()

    # Step 2: one person, day by day.
    batches = defaultdict(list)  # day -> the rows of that day
    for row in rows:
        if row[0] == PERSON:
            batches[row[1].date()].append(row)
    type1, type2, type3 = {}, [], {}
    for day in sorted(batches):
        type1 = scd.load_type1(type1, batches[day])
        type2, counts = scd.load_batch(type2, batches[day])
        type3 = scd.load_type3(type3, batches[day])
        print(f"After the batch of {day}  (type 2: {counts})")
        print(f"  type 1: {type1[PERSON]}")
        current, previous = type3[PERSON]
        print(f"  type 3: current {current}, previous {previous}")
        for v in type2:
            print(f"  type 2: v{v.number} {v.attrs} {v.valid_from} -> {v.valid_to}")
    # The same day loaded again changes nothing (idempotent).
    again, counts = scd.load_batch(type2, batches[max(batches)])
    print(f"The last day again: {counts}; the table is the same: {again == type2}")

    # Step 3: everyone.
    print("\nThe whole history (99,441 orders):")
    all_type1 = scd.load_type1({}, rows)
    same = sum(all_type1[p] == dim_customer[p] for p in dim_customer)
    print(f"  type 1 = the build's dim_customer for {same:,} of {len(dim_customer):,} persons")
    all_type2 = scd.versions_from_history(rows)
    python_rows = {
        (
            v.key,
            "(" + ",".join(_quote(x) for x in v.attrs) + ")",
            v.valid_from,
            v.valid_to,
            v.number,
        )
        for v in all_type2
    }
    print(
        f"  type 2 in Python: {len(all_type2):,} versions; "
        f"identical to star.dim_customer_history: {python_rows == set(history_sql)}"
    )
    all_type3 = scd.load_type3({}, rows)
    with_previous = sum(prev is not None for _, prev in all_type3.values())
    versions = defaultdict(int)
    for v in all_type2:
        versions[v.key] += 1
    forgotten = sum(n - 2 for n in versions.values() if n > 2)
    print(
        f"  type 3: {with_previous:,} persons have a previous address; "
        f"{sum(n > 2 for n in versions.values())} persons had more than two, so "
        f"{forgotten} older addresses are gone for good"
    )


def _quote(value: str) -> str:
    """Write a value the way PostgreSQL writes it inside a row text: quoted if it has a space."""
    return f'"{value}"' if (" " in value or "," in value) else value


if __name__ == "__main__":
    main()
