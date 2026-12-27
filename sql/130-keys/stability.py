"""Do our keys stay the same? Four scenes, all inside one transaction that is rolled back.

How to run it, from the project folder (~/orbit), with the database running:

    uv run python sql/130-keys/stability.py      # about one minute

It changes nothing that stays: everything, also the made-up rows it adds to the shop's tables
in scenes 2 and 3, happens inside ONE transaction, and the script ends with ROLLBACK. The
star you had before (with or without keys) is still there afterwards, unchanged.

What this script does:
    1. Same data, built twice. It runs the build and the keys (orbit.star.build, then
       orbit.star.keys), notes every key, runs both again, and compares: the key map and the
       fact table must be identical.
    2. MADE UP: a new person places a new order, with a combination of status and payment
       that the shop never had (approved, paid by boleto). It adds the order to the shop's
       tables, builds again, and counts which keys moved: in the key map (none should), in
       the build's own numbering of the order profiles (1 to 49 by alphabet), and in a
       numbering without memory (people numbered in the alphabetical order of their ids).
    3. MADE UP: the source renames a seller (a new seller_id for the same seller, as after a
       move to a new system). Built without telling the key map, the seller gets a new key;
       told first with register_alias(), the seller keeps the old one.
    4. MADE UP: back on the real data, tonight's file of sellers is late, and one seller is
       missing from the seller dimension. Its items point to the unknown row (-1) instead of disappearing, and the
       money still adds up to the cent.

Words used below:
    surrogate key   our number for a row: customer_key, product_key, seller_key ...
    business key    the source's id: customer_unique_id, product_id, seller_id
    key map         star.key_map, which remembers the number given to each business key
    unknown member  the dimension row with key -1, where a fact row whose partner is missing
                    points
    savepoint       a point inside a transaction to which it can be rolled back, without
                    rolling back what came before it
"""

from orbit.star import build, keys

# The seller of the first order of the Olist files (Mauá, SP; 53 items), used in scenes 3, 4.
SELLER = "3504c0cb71d7fa48d967e0e4c94d59d9"

# Scene 2: a made-up person, order, item and payment. The person's id is all zeros, so it
# sorts before every real id; approved + boleto + not in installments is a combination the
# real data does not have. (Several commands in one string: such a string cannot take
# parameters, so the seller's id, a constant of this file, is written into the text.)
MADE_UP_ORDER = f"""
INSERT INTO customers VALUES
    ('made-up-customer-130', '00000000000000000000000000000000', '01001', 'sao paulo', 'SP');
INSERT INTO orders VALUES
    ('made-up-order-130', 'made-up-customer-130', 'approved', '2018-09-01 10:00', '2018-09-01 10:10',
     NULL, NULL, '2018-09-20');
INSERT INTO order_items VALUES
    ('made-up-order-130', 1, '87285b34884572647811a353c7ac498a', '{SELLER}', '2018-09-05', 29.99, 8.72);
INSERT INTO order_payments VALUES ('made-up-order-130', 1, 'boleto', 1, 38.71);
"""

# Scene 3: the source renames the seller: the same seller under a new id. The shop's foreign
# keys need the new seller row first, then the items move to it, then the old row goes.
RENAME_SELLER = f"""
INSERT INTO sellers
SELECT 'made-up-new-seller-id', seller_zip_code_prefix, seller_city, seller_state
FROM sellers WHERE seller_id = '{SELLER}';
UPDATE order_items SET seller_id = 'made-up-new-seller-id' WHERE seller_id = '{SELLER}';
DELETE FROM sellers WHERE seller_id = '{SELLER}';
"""

FACT_PRINT = """
SELECT md5(string_agg(f::text, '|' ORDER BY order_id, order_item_id))
FROM star.fact_order_items AS f
"""


def rebuild(conn) -> None:
    """The build and then the keys, without commit (both check themselves)."""
    build.build(conn)
    keys.apply(conn)


def key_map(conn) -> dict[tuple[str, str], int]:
    """The whole key map: {(dimension, business key): surrogate key}."""
    rows = conn.execute("SELECT dimension, business_key, surrogate_key FROM star.key_map")
    return {(d, b): k for d, b, k in rows}


def profile_numbers(conn) -> dict[str, int]:
    """The build's own numbers of the order profiles (1, 2, 3 ... by alphabet), before keys."""
    rows = conn.execute(
        "SELECT concat_ws('|', order_status, payment_types, paid_in_installments), "
        "order_profile_key FROM star.dim_order_profile"
    )
    return dict(rows.fetchall())


def numbering_without_memory(conn) -> dict[str, int]:
    """People numbered 1, 2, 3 ... in the alphabetical order of their ids, with no key map."""
    rows = conn.execute(
        "SELECT customer_unique_id, row_number() OVER (ORDER BY customer_unique_id) "
        "FROM star.dim_customer WHERE customer_key > 0"
    )
    return dict(rows.fetchall())


def items_per(conn, column: str, table: str, key: str, label_sql: str) -> dict[str, int]:
    """How many fact rows each dimension row has, by its business key."""
    rows = conn.execute(
        f"SELECT {label_sql}, count(*) FROM star.fact_order_items AS f "
        f"JOIN star.{table} AS d ON d.{key} = f.{column} GROUP BY 1"
    )
    return dict(rows.fetchall())


def seller_key(conn) -> int:
    """The surrogate key that the items of SELLER (or of its new id) point to now."""
    return conn.execute(
        "SELECT DISTINCT f.seller_key FROM star.fact_order_items AS f "
        "JOIN star.dim_seller AS d ON d.seller_key = f.seller_key "
        "WHERE d.seller_id IN (%s, 'made-up-new-seller-id')",
        (SELLER,),
    ).fetchone()[0]


def main() -> None:
    from orbit.data.shop_db import connect

    with connect() as conn:
        try:
            # Scene 1: same data, built twice.
            build.build(conn)
            first_numbers = profile_numbers(conn)  # the build's 1 to 49, before the keys
            keys.apply(conn)
            map_1, print_1 = key_map(conn), conn.execute(FACT_PRINT).fetchone()[0]
            memoryless_1 = numbering_without_memory(conn)
            rebuild(conn)
            map_2, print_2 = key_map(conn), conn.execute(FACT_PRINT).fetchone()[0]
            print("Scene 1: the same data, built twice")
            print(f"  key map identical: {map_1 == map_2} ({len(map_1):,} business keys)")
            print(f"  fact table identical: {print_1 == print_2} (fingerprint {print_1[:8]}...)")

            # Back to this point before scene 4, so that the made-up rows of scenes 2 and 3 go.
            conn.execute("SAVEPOINT real_data")

            # Scene 2: MADE UP: a new person, a new order, a new combination of status and payment.
            conn.execute(MADE_UP_ORDER)
            build.build(conn)
            second_numbers = profile_numbers(conn)
            keys.apply(conn)
            map_3 = key_map(conn)
            moved = sum(1 for k, v in map_1.items() if map_3[k] != v)
            new = {k: v for k, v in map_3.items() if k not in map_1}
            profile_items = items_per(
                conn,
                "order_profile_key",
                "dim_order_profile",
                "order_profile_key",
                "concat_ws('|', d.order_status, d.payment_types, d.paid_in_installments)",
            )
            renumbered = [p for p, n in first_numbers.items() if second_numbers[p] != n]
            memoryless_2 = numbering_without_memory(conn)
            shifted = [c for c, n in memoryless_1.items() if memoryless_2[c] != n]
            person_items = items_per(
                conn, "customer_key", "dim_customer", "customer_key", "d.customer_unique_id"
            )
            print("\nScene 2 (made up): a new person orders, with a new status-and-payment mix")
            print(f"  key map: {moved} of {len(map_1):,} old keys moved; new: {new}")
            print(
                f"  the build's numbers 1 to 49: {len(renumbered)} of {len(first_numbers)} "
                f"profiles got another number; their fact rows: "
                f"{sum(profile_items.get(p, 0) for p in renumbered):,}"
            )
            print(
                f"  people numbered by the order of their ids, no memory: {len(shifted):,} "
                f"of {len(memoryless_1):,} people got another number; their fact rows: "
                f"{sum(person_items.get(c, 0) for c in shifted):,}"
            )

            # Scene 3: MADE UP: the source renames a seller.
            old_key = seller_key(conn)
            conn.execute("SAVEPOINT before_rename")
            conn.execute(RENAME_SELLER)
            rebuild(conn)
            without_alias = seller_key(conn)
            conn.execute("ROLLBACK TO SAVEPOINT before_rename")
            shared = keys.register_alias(conn, "seller", SELLER, "made-up-new-seller-id")
            conn.execute(RENAME_SELLER)
            rebuild(conn)
            with_alias = seller_key(conn)
            print("\nScene 3 (made up): the source gives seller 3504c0cb... a new id")
            print(f"  key before: {old_key}; built without telling the key map: {without_alias}")
            print(f"  told first with register_alias(): {with_alias} (shared key {shared})")

            # Scene 4: MADE UP: the seller is missing from tonight's dimension. First back to the
            # real data (the made-up order and the renamed seller go), then the build.
            conn.execute("ROLLBACK TO SAVEPOINT real_data")
            build.build(conn)
            missing_id = SELLER
            items, revenue = conn.execute(
                "SELECT count(*), sum(price) FROM star.fact_order_items WHERE seller_id = %s",
                (missing_id,),
            ).fetchone()
            conn.execute(
                "ALTER TABLE star.fact_order_items DROP CONSTRAINT fact_order_items_seller_id_fkey"
            )
            conn.execute("DELETE FROM star.dim_seller WHERE seller_id = %s", (missing_id,))
            keys.run_steps(conn)  # no reconciliation: the seller count is short on purpose
            unknown_items, unknown_revenue = conn.execute(
                "SELECT count(*), sum(price) FROM star.fact_order_items "
                f"WHERE seller_key = {keys.UNKNOWN}"
            ).fetchone()
            total_star, total_shop = conn.execute(
                "SELECT (SELECT sum(f.price) FROM star.fact_order_items AS f "
                "        JOIN star.dim_seller AS s ON s.seller_key = f.seller_key), "
                "       (SELECT sum(price) FROM order_items)"
            ).fetchone()
            orphans = conn.execute(
                keys.orphans_sql("seller_key", "dim_seller", "seller_key")
            ).fetchone()[0]
            print("\nScene 4 (made up): that seller is missing from tonight's seller dimension")
            print(f"  its items: {items} ({revenue} reais)")
            print(
                f"  fact rows pointing to the unknown seller (-1): {unknown_items} ({unknown_revenue} reais)"
            )
            print(
                f"  revenue through a plain JOIN to dim_seller: {total_star:,}; shop: {total_shop:,}"
            )
            print(f"  orphans (keys without a dimension row): {orphans}")
            print(
                f"  with NULL instead of -1, that JOIN would have lost {items} items, {revenue} reais"
            )
        finally:
            conn.rollback()  # nothing of the four scenes stays
    print("\nRolled back: the database is as it was before the script.")


if __name__ == "__main__":
    main()
