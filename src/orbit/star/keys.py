"""Give every row of the star a key under our control: surrogate keys and unknown members.

How to run it, from the project folder (~/orbit), with the database running, AFTER the build:

    uv run python -m orbit.star.build      # the star with the source's keys ('A star schema ...')
    uv run python -m orbit.star.keys       # this file: the same star with our own keys

It takes a few seconds and prints what it did. Run it again and it does nothing: it sees that
the star already has its keys. After every new run of the build, run it again.
To undo what this file adds (the key map, then the whole star, which the build can make again):

    docker exec -it orbit-postgres psql -U orbit -d orbit -c "DROP SCHEMA star CASCADE;"

What this script does, all inside ONE transaction (all of it is saved, or nothing):
    1. The key map. It makes the table star.key_map if it is missing. The key map is the
       memory of the keys: for each dimension it lists every source id (business key) it has
       ever seen, and the number (surrogate key) it gave it. The build never deletes it, so a
       source id keeps its number from one build to the next.
    2. New ids get the next free numbers. Every business key that the map does not know yet
       gets a new number: the highest number so far, plus 1, 2, 3 ... in the order in which
       the ids first appear in the facts (ties: in alphabetical order). Known ids keep theirs.
    3. The fact rows look up their keys: each row of fact_order_items finds its customer,
       product, seller and order profile in the dimensions, and the number of each in the key
       map. A row whose dimension row is missing gets -1, the key of the "unknown" row. A
       delivery date that has not happened yet gets -2 instead of NULL.
    4. The dimensions get their keys: each of dim_customer, dim_product, dim_seller and
       dim_order_profile gets its number from the key map as its primary key; the source id
       stays as an ordinary column (with a UNIQUE rule). Each gets one extra row, key -1,
       "unknown". The calendar dim_date keeps its YYYYMMDD keys and gets two extra rows: -1
       "unknown" and -2 "not yet".
    5. The fact table is made again with only our keys (integers) instead of the source's
       32-character ids, with a foreign key to every dimension.
    6. Checks: the same items and money as the shop, to the cent; no fact row whose key has no
       dimension row; every dimension's key equal to its number in the key map. If anything
       disagrees, the transaction is rolled back and the star stays as it was.

Words used below:
    natural key     a key that comes from the source system, such as Olist's product_id
    business key    the id by which the business itself knows a thing, the one people use
                    and the one that stays when a row is copied or versioned: here the
                    person's customer_unique_id, the product_id, the seller_id. In our star
                    the natural keys are the business keys.
    surrogate key   a number that the warehouse makes up to name a row, and that means
                    nothing else: customer_key 1, 2, 3 ... Short (4 bytes), never reused.
    key map         a table that remembers which surrogate key was given to which business
                    key, so that the same id gets the same number in every build
    unknown member  one extra row of a dimension, key -1, with "unknown" in its columns. A
                    fact row that cannot find its dimension row points there instead of to
                    NULL, so that a join keeps it and the totals stay complete.
    referential integrity  every key in the fact table names a row that exists in its
                    dimension. A foreign key makes the database enforce it.
    idempotent      running it twice leaves the same result as running it once
"""

import argparse
import time
from dataclasses import dataclass

from orbit.star import build

# The key of the "unknown" row in every dimension, and the key of the calendar's "not yet"
# row (a date that has not happened yet, such as the delivery of an order on its way).
# Negative, so that they can never be a real surrogate key (those start at 1) or a real date
# key (YYYYMMDD: 20160101 and up), and so that a filter such as
# purchase_date_key BETWEEN 20170101 AND 20171231 never picks them up.
UNKNOWN = -1
NOT_YET = -2


@dataclass(frozen=True)
class Dimension:
    """How one dimension of the star gets its surrogate key.

    name           the dimension's name in the key map, such as 'customer'
    table          its table in the schema star, such as 'dim_customer'
    key            the name of the surrogate key column, such as 'customer_key'
    key_type       its SQL type: integer (4 bytes), or smallint (2 bytes) for small tables
    business_key   the column(s) of the dimension that hold the source's id
    fact_join      how a row f of the old fact table finds its row d in the dimension
    unknown        the values of the "unknown" row, column by column (other columns: NULL)
    nullable       columns that must allow NULL for the "unknown" row
    """

    name: str
    table: str
    key: str
    key_type: str
    business_key: tuple[str, ...]
    fact_join: str
    unknown: dict[str, str]
    nullable: tuple[str, ...] = ()

    def business_key_sql(self, alias: str = "d") -> str:
        """The business key as ONE text, the form in which the key map stores it.

        One column: the column itself. Several columns (the order profile): their values
        glued with '|', such as 'delivered|credit_card+voucher|f' (f: false). No value of these
        columns contains '|', so two different combinations can never give the same text.
        """
        columns = [f"{alias}.{c}" for c in self.business_key]
        if len(columns) == 1:
            return columns[0]
        return "concat_ws('|', " + ", ".join(columns) + ")"


# The four dimensions that get surrogate keys. The calendar dim_date is not here: it keeps its
# date keys (YYYYMMDD), the one "smart" key we keep on purpose (the page explains why).
DIMENSIONS = (
    Dimension(
        name="customer",
        table="dim_customer",
        key="customer_key",
        key_type="integer",
        business_key=("customer_unique_id",),
        fact_join="d.customer_unique_id = f.customer_unique_id",
        unknown={"zip_code_prefix": "unknown", "city": "unknown", "state": "unknown"},
    ),
    Dimension(
        name="product",
        table="dim_product",
        key="product_key",
        key_type="integer",
        business_key=("product_id",),
        fact_join="d.product_id = f.product_id",
        unknown={"category": "unknown"},
    ),
    Dimension(
        name="seller",
        table="dim_seller",
        key="seller_key",
        key_type="integer",
        business_key=("seller_id",),
        fact_join="d.seller_id = f.seller_id",
        unknown={"zip_code_prefix": "unknown", "city": "unknown", "state": "unknown"},
    ),
    Dimension(
        name="order_profile",
        table="dim_order_profile",
        key="order_profile_key",
        key_type="smallint",
        business_key=("order_status", "payment_types", "paid_in_installments"),
        # The build numbered the profiles 1 to 49; the old fact table points to those numbers.
        fact_join="d.order_profile_key = f.order_profile_key",
        unknown={"order_status": "unknown", "payment_types": "unknown"},
        nullable=("paid_in_installments",),
    ),
)

# The three date roles of the fact table, and the special row each takes when its date is
# missing: the delivery of an order on its way has not happened yet (-2); the other two
# dates always exist in the shop, so a missing one would be "unknown" (-1).
DATE_ROLES = (
    ("purchase_date_key", UNKNOWN),
    ("estimated_delivery_date_key", UNKNOWN),
    ("delivered_date_key", NOT_YET),
)

# ---------------------------------------------------------------------------------------------
# The SQL, step by step, in the order of STEPS at the end.
# ---------------------------------------------------------------------------------------------

# Step 1: the key map. CREATE TABLE IF NOT EXISTS: made once, then kept. It is not one of the
# build's tables (build.TABLES), so the build's DROP never touches it.
# - The primary key (dimension, business_key): one number per source id and dimension.
# - Two ids may share one number on purpose: when the source renames an id, register_alias()
#   below gives the new id the old number. So there is no UNIQUE rule on (dimension, key).
# LOCK ... IN EXCLUSIVE MODE: other connections can still read the map, but a second run of
# this file waits until the first one commits, so two runs cannot hand out the same number.
STEP_KEY_MAP = """
CREATE TABLE IF NOT EXISTS star.key_map (
    dimension text NOT NULL,               -- customer, product, seller, order_profile
    business_key text NOT NULL,            -- the source's id, such as a customer_unique_id
    surrogate_key integer NOT NULL,        -- our number for it: 1, 2, 3 ...
    PRIMARY KEY (dimension, business_key)
);
LOCK TABLE star.key_map IN EXCLUSIVE MODE;
"""


def register_sql(dim: Dimension) -> str:
    """The SQL that gives every new business key of one dimension the next free numbers.

    In:  a Dimension. Out: one INSERT ... SELECT.
    - first_day: the first purchase day on which the id appears in the facts; an id with no
      fact row (676 people whose orders have no items) gets NULL, sorted after all days.
    - The new numbers: the highest number of this dimension so far (0 for an empty map), plus
      row_number() (1, 2, 3 ...) in the order first_day, then the id itself, so that two runs
      on the same data always give the same numbers.
    - WHERE NOT EXISTS keeps only the ids the map does not know (an anti-join). We do not use
      a sequence or an identity column: a sequence also hands out numbers in a transaction that
      is rolled back, and INSERT ... ON CONFLICT DO NOTHING takes a number for every row it
      tries, even the rows it skips. Both leave holes, and then the same data built in two
      databases gets different keys. The page measures it.
    """
    return f"""
INSERT INTO star.key_map (dimension, business_key, surrogate_key)
SELECT '{dim.name}',
       new.business_key,
       (SELECT COALESCE(max(surrogate_key), 0) FROM star.key_map WHERE dimension = '{dim.name}')
         + row_number() OVER (ORDER BY new.first_day NULLS LAST, new.business_key)
FROM (
    SELECT {dim.business_key_sql()} AS business_key, min(f.purchase_date_key) AS first_day
    FROM star.{dim.table} AS d
    LEFT JOIN star.fact_order_items AS f ON {dim.fact_join}
    GROUP BY 1
) AS new
WHERE NOT EXISTS (
    SELECT 1 FROM star.key_map AS m
    WHERE m.dimension = '{dim.name}' AND m.business_key = new.business_key
);
"""


def fact_lookup_sql() -> str:
    """The SQL that finds the surrogate keys of every fact row (a staging table).

    Out: CREATE TEMPORARY TABLE stg_fact_keys, one row per order item, with our keys instead
    of the source's ids. For each dimension: LEFT JOIN the dimension by the source id (the old
    fact table still has it), then LEFT JOIN the key map by the business key. LEFT JOIN keeps
    a fact row whose dimension row is missing; COALESCE(x, -1) then gives it the unknown key.
    Dates: the same YYYYMMDD number if the calendar has that day; -2 for a delivery that has
    not happened (NULL in the old table); -1 for a day the calendar lacks.
    """
    picked, joins = [], []  # the SELECT list and the joins, built up dimension by dimension
    for i, dim in enumerate(DIMENSIONS):
        # each dimension gets its own short names in the query: d0, m0 for the first, ...
        # (fact_join is written with the name d, which is replaced by d0, d1, ... here)
        d, m = f"d{i}", f"m{i}"
        picked.append(f"COALESCE({m}.surrogate_key, {UNKNOWN})::{dim.key_type} AS {dim.key}")
        joins.append(f"LEFT JOIN star.{dim.table} AS {d} ON {dim.fact_join.replace('d.', d + '.')}")
        joins.append(
            f"LEFT JOIN star.key_map AS {m} ON {m}.dimension = '{dim.name}'"
            f" AND {m}.business_key = {dim.business_key_sql(d)}"
        )
    for i, (role, when_null) in enumerate(DATE_ROLES):
        c = f"c{i}"
        picked.append(
            f"CASE WHEN f.{role} IS NULL THEN {when_null}"
            f" ELSE COALESCE({c}.date_key, {UNKNOWN}) END AS {role}"
        )
        joins.append(f"LEFT JOIN star.dim_date AS {c} ON {c}.date_key = f.{role}")
    columns = ",\n       ".join(["f.order_id", "f.order_item_id", *picked])
    return (
        "DROP TABLE IF EXISTS stg_fact_keys;\n"
        "CREATE TEMPORARY TABLE stg_fact_keys ON COMMIT DROP AS\n"
        f"SELECT {columns},\n       f.price,\n       f.freight_value\n"
        "FROM star.fact_order_items AS f\n" + "\n".join(joins) + ";\n"
        # The old fact table goes; its foreign keys to the dimensions go with it, which frees
        # the dimensions' old primary keys for the next step.
        "DROP TABLE star.fact_order_items;\n"
    )


def dimension_key_sql(dim: Dimension, columns: list[tuple[str, str, bool]]) -> str:
    """The SQL that makes one dimension again, with its surrogate key first and an unknown row.

    In:  a Dimension, and the columns of the build's table as (name, SQL type, NOT NULL?), in
         their order (dimension_columns() reads them from PostgreSQL's catalog).
    Out: the SQL. Why a new table and not ALTER TABLE ... ADD COLUMN plus UPDATE? An UPDATE
         writes a new version of every row and leaves the old one behind as a dead row
         ('Transactions and isolation'): dim_customer more than doubled when we tried it.
         A new table is written once, compact, and has the key as its first column.
    1. The build's table is renamed to ..._old; its primary key (on the source id) is dropped.
    2. CREATE TABLE: the key column, then the build's columns with their types. They keep
       NOT NULL, except the columns that the unknown row leaves empty: the source id (the
       unknown row has none) and dim.nullable.
       dim_order_profile already has a column order_profile_key (the build's numbers 1 to
       49): it is left out, and the key map's numbers take its place.
    3. INSERT ... SELECT: every row, with the number the key map holds for its source id.
    4. The old table is dropped; the key becomes the primary key; the source id gets a UNIQUE
       rule (still one row per id); the unknown row goes in: key -1, labels, NULL elsewhere.
    """
    t, old = f"star.{dim.table}", f"star.{dim.table}_old"
    kept = [(name, sql_type, not_null) for name, sql_type, not_null in columns if name != dim.key]
    # the columns that the unknown row leaves empty (NULL) cannot keep their NOT NULL rule
    no_null_rule = {*dim.business_key, *dim.nullable} - set(dim.unknown)
    definitions = [f"{dim.key} {dim.key_type} NOT NULL"] + [
        f"{name} {sql_type}" + (" NOT NULL" if not_null and name not in no_null_rule else "")
        for name, sql_type, not_null in kept
    ]
    body = ",\n    ".join(definitions)
    names = ", ".join(name for name, _, _ in kept)
    picked = ", ".join(f"d.{name}" for name, _, _ in kept)
    unknown_columns = ", ".join([dim.key, *dim.unknown])
    unknown_values = ", ".join([str(UNKNOWN), *(f"'{v}'" for v in dim.unknown.values())])
    return f"""
ALTER TABLE {t} RENAME TO {dim.table}_old;
ALTER TABLE {old} DROP CONSTRAINT {dim.table}_pkey;
CREATE TABLE {t} (
    {body}
);
INSERT INTO {t} ({dim.key}, {names})
SELECT m.surrogate_key, {picked}
FROM {old} AS d
JOIN star.key_map AS m
  ON m.dimension = '{dim.name}' AND m.business_key = {dim.business_key_sql()}
ORDER BY m.surrogate_key;
DROP TABLE {old};
ALTER TABLE {t} ADD PRIMARY KEY ({dim.key});
ALTER TABLE {t} ADD UNIQUE ({", ".join(dim.business_key)});
INSERT INTO {t} ({unknown_columns}) VALUES ({unknown_values});
"""


def dimension_columns(conn, table: str) -> list[tuple[str, str, bool]]:
    """The columns of a table of the schema star, from PostgreSQL's catalog.

    In:  a connection and a table name, such as 'dim_customer'.
    Out: [(name, SQL type, NOT NULL?), ...] in the table's order, such as
         ('zip_code_prefix', 'text', True). pg_attribute lists the columns of every table;
         attnum > 0 skips the hidden system columns, NOT attisdropped skips deleted ones, and
         format_type() writes the type as SQL would, such as numeric(10,2).
    """
    return conn.execute(
        """
        SELECT a.attname, format_type(a.atttypid, a.atttypmod), a.attnotnull
        FROM pg_attribute AS a
        WHERE a.attrelid = %s::regclass AND a.attnum > 0 AND NOT a.attisdropped
        ORDER BY a.attnum
        """,
        (f"star.{table}",),
    ).fetchall()


def key_dimension_step(dim: Dimension):
    """A step of the build written in Python: read the dimension's columns, then run its SQL.

    In:  a Dimension. Out: a function that takes the connection, as run_steps expects.
    """

    def step(conn) -> None:
        conn.execute(dimension_key_sql(dim, dimension_columns(conn, dim.table)))

    return step


# Step 4b: the calendar keeps its YYYYMMDD keys and gets two special rows. They have no date,
# so the date columns must allow NULL; the text columns get a label, so that a report grouped
# by month shows "not yet" or "unknown" instead of a blank.
DATE_NULLABLE = (
    "full_date",
    "year",
    "quarter",
    "month",
    "day_of_month",
    "iso_year",
    "iso_week",
    "iso_weekday",
    "is_weekend",
)
STEP_DIM_DATE = (
    "".join(f"ALTER TABLE star.dim_date ALTER COLUMN {c} DROP NOT NULL;\n" for c in DATE_NULLABLE)
    + f"""INSERT INTO star.dim_date (date_key, month_name, year_month, weekday_name)
VALUES ({UNKNOWN}, 'unknown', 'unknown', 'unknown'),
       ({NOT_YET}, 'not yet', 'not yet', 'not yet');
"""
)

# Step 5: the fact table again, with our keys. Every key is NOT NULL now: a missing partner is
# -1 or -2, never NULL. The rows go in sorted by the primary key, the order the build used.
STEP_FACT = """
CREATE TABLE star.fact_order_items (
    order_id text NOT NULL,                -- degenerate dimension: still the source's id
    order_item_id smallint NOT NULL,
    customer_key integer NOT NULL,         -- our keys: 4 bytes each instead of 33
    product_key integer NOT NULL,
    seller_key integer NOT NULL,
    order_profile_key smallint NOT NULL,
    purchase_date_key integer NOT NULL,    -- YYYYMMDD, or -1 unknown
    estimated_delivery_date_key integer NOT NULL,
    delivered_date_key integer NOT NULL,   -- YYYYMMDD, or -2 not delivered yet
    price numeric(10, 2) NOT NULL,
    freight_value numeric(10, 2) NOT NULL,
    PRIMARY KEY (order_id, order_item_id)
);
INSERT INTO star.fact_order_items
SELECT * FROM stg_fact_keys ORDER BY order_id, order_item_id;
"""

# Step 5b: referential integrity, enforced. As in the build, the foreign keys come after the
# insert, so that PostgreSQL checks each one in a single pass.
STEP_FACT_KEYS = (
    "ALTER TABLE star.fact_order_items\n    "
    + ",\n    ".join(
        [f"ADD FOREIGN KEY ({d.key}) REFERENCES star.{d.table}" for d in DIMENSIONS]
        + [f"ADD FOREIGN KEY ({role}) REFERENCES star.dim_date" for role, _ in DATE_ROLES]
    )
    + ";\n"
)

STEP_ANALYZE = (
    "ANALYZE star.key_map, star.dim_date, star.fact_order_items, "
    + ", ".join(f"star.{d.table}" for d in DIMENSIONS)
    + ";"
)

STEPS = (
    ("key map: made if missing, locked", STEP_KEY_MAP),
    *((f"key map: new {d.name} ids", register_sql(d)) for d in DIMENSIONS),
    ("fact rows: look up our keys", fact_lookup_sql()),
    *((f"{d.table}: surrogate key, unknown row", key_dimension_step(d)) for d in DIMENSIONS),
    ("dim_date: rows -1 unknown, -2 not yet", STEP_DIM_DATE),
    ("fact_order_items with our keys", STEP_FACT),
    ("fact_order_items: foreign keys", STEP_FACT_KEYS),
    ("statistics", STEP_ANALYZE),
)


# ---------------------------------------------------------------------------------------------
# Checks: (what, the star's number, the number it must equal).
# ---------------------------------------------------------------------------------------------


def orphans_sql(column: str, table: str, key: str) -> str:
    """Count the fact rows whose key in `column` finds no row in the dimension (orphans).

    A LEFT JOIN keeps every fact row; where the dimension has no partner, its key is NULL. The
    foreign keys already forbid orphans; this query is the check that works in any database,
    also in a warehouse that does not enforce foreign keys (most column stores do not).
    """
    return (
        f"SELECT count(*) FROM star.fact_order_items AS f "
        f"LEFT JOIN star.{table} AS d ON d.{key} = f.{column} WHERE d.{key} IS NULL"
    )


def mismatch_sql(dim: Dimension) -> str:
    """Count the dimension rows whose key differs from their number in the key map."""
    return (
        f"SELECT count(*) FROM star.{dim.table} AS d JOIN star.key_map AS m "
        f"ON m.dimension = '{dim.name}' AND m.business_key = {dim.business_key_sql()} "
        f"WHERE m.surrogate_key <> d.{dim.key}"
    )


CHECKS = (
    # the first four checks of the build look only at the fact table: they still hold
    *build.CHECKS[:4],
    (
        "people (without the unknown row)",
        f"SELECT count(*) FROM star.dim_customer WHERE customer_key <> {UNKNOWN}",
        "SELECT count(DISTINCT customer_unique_id) FROM customers",
    ),
    (
        "products (without the unknown row)",
        f"SELECT count(*) FROM star.dim_product WHERE product_key <> {UNKNOWN}",
        "SELECT count(*) FROM products",
    ),
    (
        "sellers (without the unknown row)",
        f"SELECT count(*) FROM star.dim_seller WHERE seller_key <> {UNKNOWN}",
        "SELECT count(*) FROM sellers",
    ),
    *((f"orphans in {d.key}", orphans_sql(d.key, d.table, d.key), "SELECT 0") for d in DIMENSIONS),
    *(
        (f"orphans in {role}", orphans_sql(role, "dim_date", "date_key"), "SELECT 0")
        for role, _ in DATE_ROLES
    ),
    *((f"{d.table} keys = key map", mismatch_sql(d), "SELECT 0") for d in DIMENSIONS),
)


def assign_keys(existing: dict[str, int], seen: list[tuple[object, str]]) -> dict[str, int]:
    """The rule of register_sql(), in plain Python (the tests compare the two).

    In:  existing: the key map so far, {business key: surrogate key};
         seen: (first day or None, business key) for every id in the dimension now.
    Out: the new entries only, {business key: surrogate key}. Known ids are left alone; new
         ids get max + 1, max + 2, ... in the order (first day, id), None after every day.
    """
    start = max(existing.values(), default=0)
    new = sorted(
        ((day is None, day or 0, key) for day, key in seen if key not in existing),
    )
    return {key: start + i for i, (_, _, key) in enumerate(new, start=1)}


def register_alias(conn, dimension: str, old_id: str, new_id: str) -> int:
    """Tell the key map that the source renamed an id, so that the new id keeps the old number.

    In:  a connection, the dimension ('seller'), the old and the new business key.
    Out: the surrogate key both ids share now. Run it BEFORE the next build sees the new id;
         afterwards the new id already has a number of its own.
    """
    row = conn.execute(
        "SELECT surrogate_key FROM star.key_map WHERE dimension = %s AND business_key = %s",
        (dimension, old_id),
    ).fetchone()
    if row is None:
        raise ValueError(f"the key map does not know the {dimension} id {old_id}")
    conn.execute(
        "INSERT INTO star.key_map VALUES (%s, %s, %s) ON CONFLICT DO NOTHING",
        (dimension, new_id, row[0]),
    )
    return row[0]


def is_keyed(conn) -> bool:
    """True when the star already has our keys (its fact table has the column customer_key)."""
    return (
        conn.execute(
            "SELECT 1 FROM information_schema.columns WHERE table_schema = 'star' "
            "AND table_name = 'fact_order_items' AND column_name = 'customer_key'"
        ).fetchone()
        is not None
    )


def run_steps(conn, verbose: bool = False) -> bool:
    """Run the steps on an open connection, without the commit.

    In:  a psycopg connection on which the build's star exists.
    Out: True if the steps ran; False if the star already had our keys (then nothing is done,
         which makes a second run harmless).
    """
    exists = conn.execute("SELECT to_regclass('star.fact_order_items')").fetchone()[0]
    if exists is None:
        raise RuntimeError("no star schema: run `uv run python -m orbit.star.build` first")
    if is_keyed(conn):
        return False
    for name, sql in STEPS:
        started = time.perf_counter()
        if callable(sql):
            sql(conn)  # a step written in Python (the dimensions: it reads their columns first)
        else:
            conn.execute(sql)
        if verbose:
            print(f"  {name:<46} {time.perf_counter() - started:6.2f} s")
    return True


def check(conn) -> list[tuple[str, object, object]]:
    """Run every check, and raise an error if any pair of numbers differs.

    In:  a connection on which run_steps has run. Out: the list of (what, star, expected).
    """
    results = []
    for what, star_sql, expected_sql in CHECKS:
        results.append(
            (what, conn.execute(star_sql).fetchone()[0], conn.execute(expected_sql).fetchone()[0])
        )
    wrong = [r for r in results if r[1] != r[2]]
    if wrong:
        raise RuntimeError(f"the keyed star does not pass its checks: {wrong}")
    return results


def unknown_counts(conn) -> dict[str, int]:
    """How many fact rows point to a special row (-1 or -2), per key column."""
    columns = [d.key for d in DIMENSIONS] + [role for role, _ in DATE_ROLES]
    sql = "SELECT " + ", ".join(f"count(*) FILTER (WHERE {c} < 0)" for c in columns)
    return dict(zip(columns, conn.execute(sql + " FROM star.fact_order_items").fetchone()))


def apply(conn, verbose: bool = False) -> bool:
    """The whole step on an open connection, WITHOUT the commit: run_steps, then check.

    Out: True if the keys were added, False if the star already had them.
    """
    changed = run_steps(conn, verbose=verbose)
    check(conn)
    return changed


def main() -> None:
    """Give the star our own keys in the shop's database, commit, and print what was done."""
    parser = argparse.ArgumentParser(description="Give the star schema surrogate keys.")
    parser.parse_args()  # no options; --help explains what the command does

    from orbit.data.shop_db import connect  # here, so that importing this file needs no database

    started = time.perf_counter()
    with connect() as conn:
        print("Surrogate keys for the star (one transaction):")
        if not run_steps(conn, verbose=True):
            print("  the star already has its keys: nothing to do.")
            print("  (After a new run of orbit.star.build, run this again.)")
            return
        for what, star_value, expected in check(conn):
            print(f"  check {what:<40} star {star_value:>14,}  expected {expected:>14,}  ok")
        counts = unknown_counts(conn)
        built = build.table_sizes(conn)
        sizes = {t: built[t] for t in reversed(build.TABLES)}  # dimensions first, as the build
        key_map_size = "SELECT pg_total_relation_size('star.key_map')"
        sizes["key_map"] = conn.execute(key_map_size).fetchone()[0]
        known = conn.execute(
            "SELECT dimension, count(*), max(surrogate_key) FROM star.key_map "
            "GROUP BY dimension ORDER BY dimension"
        ).fetchall()
        conn.commit()  # the moment the new keys become visible to everyone
    print(f"\nCommitted in {time.perf_counter() - started:.1f} s.")
    print("Key map (business keys known, highest surrogate key):")
    for dimension, n, highest in known:
        print(f"  {dimension:<14} {n:>8,} ids  up to {highest:>8,}")
    print("Fact rows that point to a special row (-1 unknown, -2 not yet):")
    for column, n in counts.items():
        print(f"  {column:<28} {n:>8,}")
    print("Size on disk, with indexes:")
    for table, size in sizes.items():
        print(f"  star.{table:<20} {size / 1e6:8.1f} MB")
    print("\nAfter every new run of orbit.star.build, run this again; the keys stay the same.")


if __name__ == "__main__":
    main()
