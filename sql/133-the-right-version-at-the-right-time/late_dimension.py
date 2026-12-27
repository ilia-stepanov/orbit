"""A late-arriving dimension: an order for a customer whose record has not arrived yet.

How to run it, from the project folder (~/orbit), after build, keys, scd and as_of:

    uv run python sql/133-the-right-version-at-the-right-time/late_dimension.py

Everything happens inside ONE transaction that is rolled back at the end: the database is
left exactly as it was. The person, their orders and their addresses are MADE UP (labeled
'made-up-...'); the functions are the real ones of orbit.star.as_of and orbit.star.scd.

What this script does, step by step (it prints each table after each step):
    1. Tonight's load brings an order of 99.90 reais, placed on 20 August 2018 at 10:00, for
       the person 'made-up-person-133'. The customer file has no record of that person yet.
    2. A placeholder (inferred member): the person gets a durable key and the placeholder a
       version key from the key map; dim_customer and the history get a row with the address
       "not yet known"; star.customer_inferred_members records it. The fact row is loaded
       with both keys. The report per state shows 99.90 under "not yet known".
    3. Two nights later the record arrives: zip 01310, Sao Paulo, SP. The placeholder is filled
       in place. The fact row is NOT touched: same keys, and now it counts in SP.
    4. Run again: the fill finds nothing waiting (0), the lookup writes nothing (0).
    5. On 1 September the person orders from Rio de Janeiro. The ordinary nightly load of the
       history (scd.load_day) closes the filled version and opens a new one: the filled
       placeholder has become an ordinary version.
    6. ROLLBACK.

Words used below:
    late-arriving dimension  a fact whose dimension record (here: the customer) reaches the
                  warehouse after the fact
    placeholder row  (inferred member) a dimension row made from the business key alone, with
                  "not yet known" as its description, filled in when the record arrives
    durable key   customer_key: one number per person, the same in all their versions
    version key   customer_version_key: one number per version of the person
"""

from datetime import date, datetime

from orbit.data.shop_db import connect
from orbit.star import as_of, scd

PERSON = "made-up-person-133"  # MADE UP: not in the shop's customers
ORDER_ID = "made-up-early-order-133"  # MADE UP
PLACED = datetime(2018, 8, 20, 10, 0)
SECOND_ORDER = "made-up-second-order-133"  # MADE UP: the person's next order, from Rio
SECOND_PLACED = datetime(2018, 9, 1, 12, 0)


def show(conn, title: str) -> None:
    """Print the person's rows in the history, the fact row and the person's money per state."""
    print(f"\n{title}")
    for row in conn.execute(
        f"""SELECT customer_version_key, customer_key, version, zip_code_prefix, city, state,
                   valid_from, valid_to, is_current
            FROM {as_of.HISTORY} WHERE customer_unique_id = %s ORDER BY valid_from""",
        (PERSON,),
    ).fetchall():
        print("  history: " + " | ".join(str(v) for v in row))
    for row in conn.execute(
        f"""SELECT f.order_id, f.customer_key, f.customer_version_key, f.price, h.state
            FROM {as_of.FACT} AS f
            JOIN {as_of.HISTORY} AS h ON h.customer_version_key = f.customer_version_key
            WHERE f.order_id = %s""",
        (ORDER_ID,),
    ).fetchall():
        print("  fact:    " + " | ".join(str(v) for v in row))
    waiting = conn.execute(
        f"SELECT customer_version_key, first_seen_at, filled_at IS NOT NULL AS filled "
        f"FROM {as_of.PLACEHOLDERS} WHERE customer_unique_id = %s",
        (PERSON,),
    ).fetchall()
    for row in waiting:
        print("  placeholder: " + " | ".join(str(v) for v in row))


def main() -> None:
    """Play the late-arriving customer step by step on made-up rows, then roll back."""
    with connect() as conn:
        try:
            # Step 1: tonight's row, staged with its person and its moment
            conn.execute(
                "CREATE TEMPORARY TABLE stg_tonight ON COMMIT DROP AS "
                "SELECT %s::text AS order_id, 1::smallint AS order_item_id, "
                "%s::text AS customer_unique_id, %s::timestamp AS purchased_at",
                (ORDER_ID, PERSON, PLACED),
            )
            known = conn.execute(
                "SELECT count(*) FROM star.dim_customer WHERE customer_unique_id = %s", (PERSON,)
            ).fetchone()[0]
            print(
                f"Step 1. An order of 99.90 for {PERSON}; rows of that person in dim_customer: {known}"
            )

            # Step 2: placeholder, lookup, and the fact row with both keys
            made = as_of.add_placeholders(conn, "stg_tonight")
            conn.execute(as_of.lookup_sql("stg_tonight"))
            version_key = conn.execute(
                "SELECT customer_version_key FROM stg_version_keys"
            ).fetchone()[0]
            customer_key = conn.execute(
                "SELECT surrogate_key FROM star.key_map "
                "WHERE dimension = 'customer' AND business_key = %s",
                (PERSON,),
            ).fetchone()[0]
            # the other keys: any real product, seller and profile; -2: not delivered yet
            conn.execute(
                f"""INSERT INTO {as_of.FACT}
                    SELECT %s, 1, %s, f.product_key, f.seller_key, f.order_profile_key,
                           20180820, 20180910, -2, 99.90, 20.00, %s
                    FROM {as_of.FACT} AS f
                    WHERE f.order_id = 'adfb144a67fa41dcd8a2b7685e40605b'""",
                (ORDER_ID, customer_key, version_key),
            )
            show(conn, f"Step 2. {made} placeholder made; the fact row is loaded with its keys:")
            not_yet = conn.execute(
                f"""SELECT sum(f.price) FROM {as_of.FACT} AS f
                    JOIN {as_of.HISTORY} AS h ON h.customer_version_key = f.customer_version_key
                    WHERE h.state = %s""",
                (as_of.NOT_YET_KNOWN,),
            ).fetchone()[0]
            print(f"  revenue in the group '{as_of.NOT_YET_KNOWN}': {not_yet}")
            name = conn.execute(
                "SELECT business_key FROM star.key_map "
                "WHERE dimension = 'customer_version' AND surrogate_key = %s",
                (version_key,),
            ).fetchone()[0]
            print(f"  the placeholder's name in the key map: {name!r}")

            # Step 3: the record arrives two nights later
            conn.execute(
                "CREATE TEMPORARY TABLE stg_arrived ON COMMIT DROP AS "
                "SELECT %s::text AS customer_unique_id, '01310'::text AS zip_code_prefix, "
                "'sao paulo'::text AS city, 'SP'::text AS state",
                (PERSON,),
            )
            filled = as_of.fill_placeholders(conn, "stg_arrived")
            show(conn, f"Step 3. The record arrives: {filled} placeholder filled in place.")
            today = conn.execute(
                "SELECT city, state FROM star.dim_customer WHERE customer_unique_id = %s",
                (PERSON,),
            ).fetchone()
            print(f"  dim_customer (the address of today): {today}")

            # Step 4: everything again: nothing left to do
            print("\nStep 4. Run again:")
            print(f"  fill again: {as_of.fill_placeholders(conn, 'stg_arrived')} filled")
            print(f"  lookup and write again: {as_of.assign(conn, 'stg_tonight')}")

            # Step 5: the person's next order, from Rio, through the ordinary nightly load of
            # the history. stg_feed is the day's batch of scd.py; the made-up row is added.
            day = date(2018, 9, 1)
            conn.execute(scd.feed_sql(only=day))
            conn.execute(
                "INSERT INTO stg_feed VALUES (%s, %s, %s, %s, '22041', 'rio de janeiro', 'RJ')",
                (PERSON, SECOND_ORDER, SECOND_PLACED, day),
            )
            result = scd.load_day(conn, day)
            show(conn, f"Step 5. The history's nightly load of {day}: {result}")
        finally:
            conn.rollback()  # step 6: every made-up row disappears
    print("\nRolled back: the database is as it was.")


if __name__ == "__main__":
    main()
