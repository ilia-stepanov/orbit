"""MADE-UP discount codes for the shop: the tables discount_codes and order_discount_codes.

The Olist data has no discount codes. The iteration 'Many-to-many and hierarchies' needs a
many-to-many relationship that a star schema must handle with care: one order can use
several codes, and one code is used by many orders. So this script makes up nine codes and
lets about one order in nine use one, two or three of them, with a fixed random seed.
EVERYTHING IN THESE TWO TABLES IS MADE UP except the order ids and their purchase days.
The prices in the shop are not changed: the codes are labels on real orders, nothing more.

How to run it, from the project folder (~/orbit), with the database container running:

    uv run python -m orbit.data.discounts              # make up the codes, write the tables
    uv run python -m orbit.data.discounts --dry-run    # make them up, print a summary only
    POSTGRES_DB=orbit_135 uv run python -m orbit.data.discounts   # into another database

To delete what it writes:

    docker exec -it orbit-postgres psql -U orbit -d orbit \
        -c "DROP TABLE order_discount_codes, discount_codes;"

What this script does:
    1. It reads every order that has at least one item (98,666 orders): its id, its purchase
       day, and the person behind it (customer_unique_id). It marks each person's first order.
    2. For each order, in the order of the order ids, it finds the codes that were valid on
       that day (a seasonal code only in its week or month; WELCOME10 only on a person's
       first order). It draws a random number: with a chance of 30% when a seasonal code is
       valid and 10% otherwise, the order uses codes. Then it draws how many (one: 80%, two:
       16%, three: 4%) and which ones (popular codes more often, never the same code twice).
    3. In ONE transaction it deletes the two tables if they exist, creates them again and
       copies the rows in. Running the script twice gives exactly the same tables.

Words used below:
    seed           the starting number of the random generator: the same seed gives the same
                   "random" choices, so everyone gets the same made-up tables
    many-to-many   a relationship in which one row on each side can have many partners on
                   the other side: one order, several codes; one code, many orders
    COPY           PostgreSQL's command for loading many rows in one go
    transaction    a group of changes that the database makes all together or not at all
"""

import argparse
import random
from collections import Counter
from dataclasses import dataclass
from datetime import date

# ---------------------------------------------------------------------------------------------
# The settings. Keep them and everyone gets exactly the same made-up tables.
# ---------------------------------------------------------------------------------------------

SEED = 135  # the starting number of the random generator
SHARE_NORMAL = 0.10  # chance that an order uses codes on a day without a seasonal code
SHARE_SEASON = 0.30  # the same on a day when a seasonal code (Black Friday ...) is valid
HOW_MANY = {1: 80, 2: 16, 3: 4}  # how many codes an order uses, and how often (weights)


@dataclass(frozen=True)
class Code:
    """One made-up discount code.

    code         what the shopper types, such as 'BLACKFRIDAY17'
    description  what it gives, in words
    kind         'percent' (a share off the price) or 'free_shipping' (no freight to pay)
    percent_off  the share off, such as 15.0 for 15%; None for free shipping
    valid_from   the first day it can be used
    valid_to     the last day it can be used
    popularity   how often it is chosen compared with the others (a weight, not a share)
    seasonal     True for a campaign of a few days or weeks: on its days more orders use codes
    """

    code: str
    description: str
    kind: str
    percent_off: float | None
    valid_from: date
    valid_to: date
    popularity: int
    seasonal: bool = False


# The nine made-up codes. Real Brazilian shops run campaigns like these (Black Friday,
# Christmas = Natal, Carnival = Carnaval, Mother's Day = Dia das Maes, the football World Cup
# = Copa); the names, dates and percentages here are invented.
CODES = (
    Code("WELCOME10", "10% off a person's first order", "percent", 10.0,
         date(2016, 9, 1), date(2018, 12, 31), 3),
    Code("FRETEGRATIS", "free shipping", "free_shipping", None,
         date(2016, 9, 1), date(2018, 12, 31), 4),
    Code("APP5", "5% off orders placed in the app", "percent", 5.0,
         date(2016, 9, 1), date(2018, 12, 31), 2),
    Code("PARCEIRO7", "7% off with a partner bank's card", "percent", 7.0,
         date(2017, 3, 1), date(2018, 8, 31), 1),
    Code("BLACKFRIDAY17", "15% off in Black Friday week 2017", "percent", 15.0,
         date(2017, 11, 20), date(2017, 11, 26), 8, True),
    Code("NATAL17", "10% off before Christmas 2017", "percent", 10.0,
         date(2017, 12, 1), date(2017, 12, 24), 5, True),
    Code("CARNAVAL18", "10% off in Carnival week 2018", "percent", 10.0,
         date(2018, 2, 8), date(2018, 2, 14), 5, True),
    Code("MAES18", "10% off before Mother's Day 2018", "percent", 10.0,
         date(2018, 4, 30), date(2018, 5, 13), 5, True),
    Code("COPA18", "8% off during the 2018 World Cup", "percent", 8.0,
         date(2018, 6, 14), date(2018, 7, 15), 5, True),
)  # fmt: skip


@dataclass(frozen=True)
class Order:
    """What the script needs to know about one real order: id, purchase day, first or not."""

    order_id: str
    day: date
    first_of_person: bool


def valid_codes(order: Order, codes=CODES) -> list[Code]:
    """The codes that this order could use: valid on its day, WELCOME10 only on a first order.

    In:  an Order (and the list of codes). Out: the codes, in the order of the list.
    """
    return [
        c
        for c in codes
        if c.valid_from <= order.day <= c.valid_to
        and (c.code != "WELCOME10" or order.first_of_person)
    ]


def pick_distinct(rng: random.Random, codes: list[Code], k: int) -> list[Code]:
    """Draw k different codes, popular ones more often (a draw without putting back).

    In:  the random generator, the codes to choose from, how many. Out: up to k codes.
    Each round draws one code with chances proportional to its popularity, then removes it,
    like drawing names from a hat in which a popular name is written on more slips.
    """
    left, chosen = list(codes), []
    while left and len(chosen) < k:
        # rng.choices draws one item; weights= gives each item its chance
        one = rng.choices(left, weights=[c.popularity for c in left])[0]
        chosen.append(one)
        left.remove(one)
    return chosen


def generate(orders: list[Order], seed: int = SEED) -> list[tuple[str, str]]:
    """Make up which orders used which codes.

    In:  the orders, sorted by order id (the same order every time, so the same seed gives the
         same result). Out: the pairs (order_id, code), one per use of a code.
    """
    rng = random.Random(seed)
    uses = []
    for order in orders:
        codes = valid_codes(order)
        season = any(c.seasonal for c in codes)
        if rng.random() >= (SHARE_SEASON if season else SHARE_NORMAL):
            continue  # this order uses no code (most orders)
        k = rng.choices(list(HOW_MANY), weights=list(HOW_MANY.values()))[0]
        for code in pick_distinct(rng, codes, k):
            uses.append((order.order_id, code.code))
    return uses


def summary(uses: list[tuple[str, str]], orders: int) -> str:
    """A short text: how many orders used codes, how many codes per order, uses per code."""
    per_order = Counter(order_id for order_id, _ in uses)
    lines = [
        (
            f"{orders:,} orders with items; {len(per_order):,} used at least one code "
            f"({len(per_order) / orders:.1%}); {len(uses):,} uses of a code in all."
        ),
        "Codes per order: "
        + ", ".join(f"{k}: {n:,}" for k, n in sorted(Counter(per_order.values()).items())),
        "Uses per code:",
    ]
    for code, n in Counter(code for _, code in uses).most_common():
        lines.append(f"  {code:<14} {n:>6,}")
    return "\n".join(lines)


# ---------------------------------------------------------------------------------------------
# The database part.
# ---------------------------------------------------------------------------------------------

# The orders with at least one item, with their day and person, sorted by order id.
# first_of_person: row_number() over the person's orders by time (then id, for ties) is 1.
READ_ORDERS = """
SELECT o.order_id,
       o.order_purchase_timestamp::date,
       row_number() OVER (PARTITION BY c.customer_unique_id
                          ORDER BY o.order_purchase_timestamp, o.order_id) = 1
FROM orders AS o
JOIN customers AS c ON c.customer_id = o.customer_id
WHERE EXISTS (SELECT 1 FROM order_items AS i WHERE i.order_id = o.order_id)
ORDER BY o.order_id
"""

# The two tables. discount_codes: one row per code. order_discount_codes: one row per use of
# a code on an order; this table IS the many-to-many relationship, as the source keeps it.
# The primary key (order_id, code) says: a code at most once per order.
CREATE_TABLES = """
DROP TABLE IF EXISTS order_discount_codes, discount_codes CASCADE;
CREATE TABLE discount_codes (
    code text PRIMARY KEY,
    description text NOT NULL,
    kind text NOT NULL CHECK (kind IN ('percent', 'free_shipping')),
    percent_off numeric(4, 1),            -- NULL for free shipping
    valid_from date NOT NULL,
    valid_to date NOT NULL
);
COMMENT ON TABLE discount_codes IS
    'MADE UP for the course (orbit.data.discounts): discount codes; not part of the Olist data';
CREATE TABLE order_discount_codes (
    order_id text NOT NULL REFERENCES orders (order_id),
    code text NOT NULL REFERENCES discount_codes (code),
    PRIMARY KEY (order_id, code)
);
COMMENT ON TABLE order_discount_codes IS
    'MADE UP for the course (orbit.data.discounts): which order used which codes';
"""


def write(conn, uses: list[tuple[str, str]]) -> None:
    """Create the two tables and copy the codes and their uses in (no commit here)."""
    conn.execute(CREATE_TABLES)
    with conn.cursor() as cursor:
        with cursor.copy("COPY discount_codes FROM STDIN") as copy:
            for c in CODES:
                copy.write_row(
                    (c.code, c.description, c.kind, c.percent_off, c.valid_from, c.valid_to)
                )
        with cursor.copy("COPY order_discount_codes (order_id, code) FROM STDIN") as copy:
            for row in uses:
                copy.write_row(row)
    conn.execute("ANALYZE discount_codes, order_discount_codes")


def main() -> None:
    """Read the orders, make up the codes and their uses, and write them (or only print)."""
    parser = argparse.ArgumentParser(description="Make up discount codes for the shop.")
    parser.add_argument("--dry-run", action="store_true", help="print a summary, write nothing")
    args = parser.parse_args()

    from orbit.data.shop_db import connect  # here, so that importing this file needs no database

    with connect() as conn:
        orders = [Order(*row) for row in conn.execute(READ_ORDERS).fetchall()]
        uses = generate(orders)
        print(f"MADE-UP discount codes (seed {SEED}):")
        print(summary(uses, len(orders)))
        if args.dry_run:
            print("Dry run: nothing written.")
            return
        write(conn, uses)
        conn.commit()  # both tables appear together, or not at all
    print(f"Written: discount_codes ({len(CODES)} rows), order_discount_codes ({len(uses)} rows).")


if __name__ == "__main__":
    main()
