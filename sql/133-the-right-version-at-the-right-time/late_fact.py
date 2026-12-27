"""A late-arriving fact: an order that reaches the warehouse a week after it was placed.

How to run it, from the project folder (~/orbit), after build, keys, scd and as_of:

    uv run python sql/133-the-right-version-at-the-right-time/late_fact.py

Everything happens inside ONE transaction that is rolled back at the end: the database is
left exactly as it was. The order is MADE UP (labeled 'made-up-late-order-133'); the person and
their three addresses are real.

What this script does:
    1. Person d44ccec1... lived in Navegantes (SC) from 13 September 2017 14:55:27 and in
       Aracati (CE) from 10 November 2017 13:55:00. A made-up order of 59.90 reais, placed on
       5 November 2017 at 16:20 (while the person was in SC), reaches us on 12 November, a
       week late: by then the history already holds the move to CE.
    2. It asks three questions about that order: which version is current today, which
       version was valid when the order ARRIVED (12 November), and which version was valid
       when the order was PLACED (5 November): the point-in-time lookup of orbit.star.as_of.
    3. It loads the late order into fact_order_items the way a nightly load would: with the
       version key that the lookup found at the moment of the order.
    4. It shows the person's orders and states, and loads the same late order again: the
       lookup finds the same key, and nothing is updated (0 rows).
    5. ROLLBACK.

Words used below:
    late-arriving fact  a fact that reaches the warehouse after it happened
    version       one row of star.dim_customer_history: one address of one person, valid from
                  valid_from (included) to valid_to (excluded)
    point-in-time lookup  find the version with valid_from <= moment < valid_to
"""

from datetime import datetime

from orbit.data.shop_db import connect
from orbit.star import as_of

PERSON = "d44ccec15f5f86d14d6a2cfa67da1975"
ORDER_ID = "made-up-late-order-133"  # MADE UP: no such order exists in the shop
PLACED = datetime(2017, 11, 5, 16, 20)  # when the customer clicked "buy"
ARRIVED = datetime(2017, 11, 12, 3, 0)  # when the nightly load first saw it, a week later
PRICE = 59.90


def version_at(conn, moment: datetime) -> tuple:
    """The person's version valid at `moment`: (key, city, state), by the half-open rule."""
    return conn.execute(
        f"""SELECT customer_version_key, city, state FROM {as_of.HISTORY}
            WHERE customer_unique_id = %s AND valid_from <= %s AND %s < valid_to""",
        (PERSON, moment, moment),
    ).fetchone()


def main() -> None:
    """Load one made-up late order for a real person, show which version it gets, roll back."""
    with connect() as conn:
        try:
            # Step 2: three candidate versions for the late order
            current = conn.execute(
                f"SELECT customer_version_key, city, state FROM {as_of.HISTORY} "
                "WHERE customer_unique_id = %s AND is_current",
                (PERSON,),
            ).fetchone()
            print("A made-up order of person d44ccec1..., placed 2017-11-05 16:20, arriving")
            print("a week late, on 2017-11-12. Which version of the person should it point to?")
            print(f"  the current version (today):             {current}")
            print(f"  the version valid when it ARRIVED:       {version_at(conn, ARRIVED)}")
            print(f"  the version valid when it was PLACED:    {version_at(conn, PLACED)}")

            # Step 3: the nightly load. The staging table holds the late row with its moment;
            # the fact row copies its other keys from the person's real order of 13 September
            # (same product, seller and order profile: only the money and the dates matter).
            conn.execute(
                "CREATE TEMPORARY TABLE stg_late ON COMMIT DROP AS "
                "SELECT %s::text AS order_id, 1::smallint AS order_item_id, "
                "%s::text AS customer_unique_id, %s::timestamp AS purchased_at",
                (ORDER_ID, PERSON, PLACED),
            )
            conn.execute(as_of.lookup_sql("stg_late"))
            key = conn.execute("SELECT customer_version_key FROM stg_version_keys").fetchone()[0]
            conn.execute(
                f"""INSERT INTO {as_of.FACT}
                    SELECT %s, 1, f.customer_key, f.product_key, f.seller_key,
                           f.order_profile_key, 20171105, 20171201, -2, %s, 15.00, %s
                    FROM {as_of.FACT} AS f
                    WHERE f.order_id = 'adfb144a67fa41dcd8a2b7685e40605b'""",
                (ORDER_ID, PRICE, key),
            )
            print(f"\nLoaded into fact_order_items with customer_version_key = {key}.")

            # Step 4: the person's orders, and the state each one counts in
            rows = conn.execute(
                f"""SELECT f.order_id, f.price, f.customer_version_key, h.city, h.state
                    FROM {as_of.FACT} AS f
                    JOIN {as_of.HISTORY} AS h ON h.customer_version_key = f.customer_version_key
                    WHERE h.customer_unique_id = %s
                    ORDER BY h.valid_from, f.order_id""",
                (PERSON,),
            ).fetchall()
            print("The person's items now (order, price, version key, city, state):")
            for row in rows:
                print(f"  {row[0][:24]:<24} {row[1]:>7} {row[2]:>6}  {row[3]:<11} {row[4]}")
            by_state = conn.execute(
                f"""SELECT h.state, sum(f.price) FROM {as_of.FACT} AS f
                    JOIN {as_of.HISTORY} AS h ON h.customer_version_key = f.customer_version_key
                    WHERE h.customer_unique_id = %s GROUP BY 1 ORDER BY 1""",
                (PERSON,),
            ).fetchall()
            print(f"Revenue of the person per state at the time: {by_state}")

            # Step 4b: the same late row loaded again: same key, nothing to update
            again = as_of.assign(conn, "stg_late")
            print(f"Loaded again: {again}")
        finally:
            conn.rollback()  # step 5: the made-up order disappears
    print("Rolled back: the database is as it was.")


if __name__ == "__main__":
    main()
