"""Point every order item to the version of its customer that was valid when the order was placed.

How to run it, from the project folder (~/orbit), with the database running, AFTER the history:

    uv run python -m orbit.star.build      # the star ('A star schema for the shop')
    uv run python -m orbit.star.keys       # our own keys and the key map ('Keys')
    uv run python -m orbit.star.scd        # every address a person had ('History: slowly ...')
    uv run python -m orbit.star.as_of      # this file: each item gets the key of its version

It takes a few seconds and prints what it did, its checks and the report "revenue per customer
state". Run it again and it changes nothing (0 rows updated): the key of every item is computed
again and written only where it differs. After every new run of the build and the keys, run
the history (if needed) and this file again: the build makes the fact table without the column.
To undo what this file adds (the column and the table of placeholders):

    docker exec -it orbit-postgres psql -U orbit -d orbit -c "ALTER TABLE star.fact_order_items DROP COLUMN customer_version_key; DROP TABLE star.customer_inferred_members;"

What this script does, all inside ONE transaction (all of it is saved, or nothing):
    1. Checks what it needs: the star with our keys, and the customer history loaded at least
       up to the last day of the facts (otherwise an order of a later day would meet an old
       address that may have changed since).
    2. A new column. It adds customer_version_key to star.fact_order_items if it is missing,
       and the small table star.customer_inferred_members (the placeholders, step 4).
    3. The moments. A staging table gets, for every fact row, its person (customer_unique_id,
       from dim_customer) and its moment of purchase (orders.order_purchase_timestamp, found
       by the order_id that the fact row keeps). The moment, not the day: 14 times a person
       ordered from two addresses on the same day.
    4. Placeholders. A fact row whose person has NO version at all (the customer's record has
       not arrived yet) gets a placeholder: a new version, with keys from the key map and
       "not yet known" as the address, filled in later when the record arrives. In the shop's
       real data this never happens (0 placeholders); the page shows it with made-up rows.
    5. The lookup: the point-in-time join. Each fact row finds the version of its person with
       valid_from <= moment < valid_to (half-open). None found: -1, the unknown row.
    6. The write. An UPDATE writes the version key where it differs from what the column holds
       (all rows on the first run, none on the next), then the column becomes NOT NULL.
    7. Checks: every item has a version, the version belongs to the item's person, its address
       is the address written on the order, the same keys come out of a second way of writing
       the lookup (LATERAL ... ORDER BY valid_from DESC LIMIT 1), and the money adds up.
    After the commit, if the column was new, VACUUM FULL rewrites the fact table compactly: the
    first UPDATE wrote a new copy of every row and left the old copies behind as dead rows.

Words used below:
    version           one row of star.dim_customer_history: one address of one person, valid
                      from valid_from (included) to valid_to (excluded)
    point-in-time join  a join that finds, for each fact row, the version valid at the fact's
                      moment: valid_from <= t AND t < valid_to. Also called an as-of join.
    durable key       customer_key: one number per person, the same in all their versions
    version key       customer_version_key: one number per version (one address of one person)
    late-arriving fact  a fact that reaches the warehouse days after it happened; it must
                      still get the version valid at ITS moment, not the version of today
    late-arriving dimension  a fact whose customer record has not reached the warehouse yet
    placeholder row   (inferred member) a dimension row made for such a customer, with the key
                      known and the description "not yet known", filled in when the record
                      arrives, so that the fact keeps its key
    idempotent        running it twice leaves the same result as running it once
"""

import argparse
import time
from datetime import datetime

from orbit.star import keys, scd
from orbit.star.scd import Version

FACT = "star.fact_order_items"
HISTORY = scd.HISTORY  # star.dim_customer_history, made by scd.py
PLACEHOLDERS = "star.customer_inferred_members"
COLUMN = "customer_version_key"
UNKNOWN = keys.UNKNOWN  # -1: the unknown row of every dimension, also of the history

# What a placeholder says until the customer's record arrives. A label, not NULL: a report
# grouped by state shows a group "not yet known" and the money in it, instead of a blank.
NOT_YET_KNOWN = "not yet known"


# ---------------------------------------------------------------------------------------------
# Part 1: the rules in plain Python, on small lists. The tests run them without a database.
# ---------------------------------------------------------------------------------------------


def matching_versions(
    versions: list[Version], key: str, t: datetime, closed_end: bool = False
) -> list[Version]:
    """Every version of `key` that the range condition finds for moment t.

    In:  the versions of a type 2 table (scd.Version), a business key, a moment;
         closed_end=True includes valid_to too (the mistake: BETWEEN valid_from AND valid_to).
    Out: the versions found. With the half-open rule valid_from <= t < valid_to and versions
         that follow each other without gap or overlap, always exactly one (or none, before
         the first version). With closed_end=True, a moment that is exactly a change finds TWO.
    """
    found = []
    for v in versions:
        ends_after = t <= v.valid_to if closed_end else t < v.valid_to
        if v.key == key and v.valid_from <= t and ends_after:
            found.append(v)
    return found


def latest_version(versions: list[Version], key: str, t: datetime) -> Version | None:
    """The LATERAL rule: the version of `key` that started last, at or before t.

    In:  versions, a business key, a moment. Out: that version, or None if none started yet.
    This is `ORDER BY valid_from DESC LIMIT 1` with only `valid_from <= t`. It ignores valid_to,
    so it gives the same answer as the range condition only when versions have no gaps: after
    a gap it returns a version that has already ended.
    """
    started = [v for v in versions if v.key == key and v.valid_from <= t]
    return max(started, key=lambda v: v.valid_from, default=None)


def placeholders_needed(
    facts: list[tuple[str, datetime]], versions: list[Version]
) -> dict[str, datetime]:
    """Which persons need a placeholder, and from which moment.

    In:  facts as (business key, moment), the versions known so far.
    Out: {business key: earliest moment} for every person of the facts with NO version at all.
         (A person who has versions keeps them; only a person never seen gets a placeholder.)
    """
    known = {v.key for v in versions}
    needed: dict[str, datetime] = {}
    for key, t in facts:
        if key not in known:
            needed[key] = min(t, needed.get(key, t))
    return needed


# ---------------------------------------------------------------------------------------------
# Part 2: the SQL, step by step.
# ---------------------------------------------------------------------------------------------

# Step 2: the table of placeholders. One row per placeholder version: when it was made, for
# which first order, and when its customer's record arrived (filled_at; NULL while waiting).
# Kept apart from the history, so the history's own columns stay as scd.py made them.
STEP_TABLES = f"""
CREATE TABLE IF NOT EXISTS {PLACEHOLDERS} (
    customer_version_key integer PRIMARY KEY,  -- the placeholder's version key
    customer_unique_id text NOT NULL,          -- the person whose record had not arrived
    first_seen_at timestamp NOT NULL,          -- the moment of the first order seen for them
    created_at timestamptz NOT NULL,           -- when the placeholder was made
    filled_at timestamptz                      -- when the record arrived (NULL: not yet)
);
"""

# Step 3: the moments of the fact rows. The fact table keeps the order_id (a degenerate
# dimension) and the person's durable key; the person's id comes from dim_customer, the moment
# from the shop's orders. TEMPORARY + ON COMMIT DROP: only this connection sees it, and it is
# gone at the end of the transaction.
STEP_MOMENTS = f"""
DROP TABLE IF EXISTS stg_fact_moments;
CREATE TEMPORARY TABLE stg_fact_moments ON COMMIT DROP AS
SELECT f.order_id, f.order_item_id, d.customer_unique_id,
       o.order_purchase_timestamp AS purchased_at
FROM {FACT} AS f
JOIN star.dim_customer AS d ON d.customer_key = f.customer_key
JOIN orders AS o ON o.order_id = f.order_id;
ANALYZE stg_fact_moments;
"""


def placeholders_sql(source: str) -> str:
    """The SQL that makes a placeholder for every person of `source` with no version at all.

    In:  a table with the columns customer_unique_id and purchased_at (one row per fact row).
    Out: SQL that
         1. collects the new persons and their earliest moment (stg_inferred);
         2. gives them keys in the key map with scd.register_sql: the person a new
            'customer' number (the durable key), the placeholder a new 'customer_version'
            number, named "person id|moment" as every version is;
         3. adds the person to dim_customer and the placeholder version to the history, both
            with the address "not yet known", valid from that moment, open, current;
         4. records the placeholder in star.customer_inferred_members.
         A person who already has a version gets nothing here (WHERE NOT EXISTS).
    """
    labels = f"'{NOT_YET_KNOWN}', '{NOT_YET_KNOWN}', '{NOT_YET_KNOWN}'"
    return f"""
DROP TABLE IF EXISTS stg_inferred;
CREATE TEMPORARY TABLE stg_inferred ON COMMIT DROP AS
SELECT s.customer_unique_id, min(s.purchased_at) AS valid_from
FROM {source} AS s
WHERE NOT EXISTS (SELECT 1 FROM {HISTORY} AS h
                  WHERE h.customer_unique_id = s.customer_unique_id)
GROUP BY s.customer_unique_id;
{scd.register_sql("stg_inferred")}
INSERT INTO star.dim_customer (customer_key, customer_unique_id, zip_code_prefix, city, state)
SELECT mc.surrogate_key, i.customer_unique_id, {labels}
FROM stg_inferred AS i
JOIN star.key_map AS mc ON mc.dimension = 'customer' AND mc.business_key = i.customer_unique_id
ON CONFLICT DO NOTHING;
INSERT INTO {HISTORY}
SELECT mv.surrogate_key, mc.surrogate_key, i.customer_unique_id, 1, {labels},
       i.valid_from, {scd.END_SQL}, true
FROM stg_inferred AS i
JOIN star.key_map AS mv
  ON mv.dimension = '{scd.VERSION_DIMENSION}' AND mv.business_key = {scd.version_business_key("i")}
JOIN star.key_map AS mc ON mc.dimension = 'customer' AND mc.business_key = i.customer_unique_id;
INSERT INTO {PLACEHOLDERS}
SELECT mv.surrogate_key, i.customer_unique_id, i.valid_from, now(), NULL
FROM stg_inferred AS i
JOIN star.key_map AS mv
  ON mv.dimension = '{scd.VERSION_DIMENSION}' AND mv.business_key = {scd.version_business_key("i")};
"""


def lookup_sql(source: str) -> str:
    """The point-in-time join: the version valid at each fact row's moment.

    In:  a table with order_id, order_item_id, customer_unique_id, purchased_at.
    Out: SQL for the staging table stg_version_keys (order_id, order_item_id,
         customer_version_key). The condition is half-open, read out loud "valid_from is at or
         before the moment, and the moment is before valid_to": the moment of a change belongs
         to the new version only, so every moment finds exactly one version. LEFT JOIN keeps a
         row that finds none, and COALESCE gives it -1, the unknown row (never NULL).
         On all 112,650 rows PostgreSQL answers this with a hash join (it puts the history into
         a lookup table by person and checks the two times within each person); no index is
         needed for that. The page measures the other ways.
    """
    return f"""
DROP TABLE IF EXISTS stg_version_keys;
CREATE TEMPORARY TABLE stg_version_keys ON COMMIT DROP AS
SELECT s.order_id, s.order_item_id,
       COALESCE(h.customer_version_key, {UNKNOWN}) AS customer_version_key
FROM {source} AS s
LEFT JOIN {HISTORY} AS h
  ON h.customer_unique_id = s.customer_unique_id
 AND h.valid_from <= s.purchased_at
 AND s.purchased_at < h.valid_to;
"""


def lateral_lookup_sql(source: str) -> str:
    """The same lookup written the other way: LATERAL ... ORDER BY valid_from DESC LIMIT 1.

    In:  the same source as lookup_sql. Out: a SELECT of (order_id, order_item_id, key).
    For each fact row, the subquery after LATERAL (which may use the row's columns) walks the
    person's versions from the newest start backwards, from the moment on, and keeps the first:
    the latest version that started at or before the moment. The index of the history's
    UNIQUE rule on (customer_unique_id, valid_from) serves exactly this walk. The checks use it
    to confirm the range join; it is faster for a few rows, slower for all of them.
    """
    return f"""
SELECT s.order_id, s.order_item_id, COALESCE(v.customer_version_key, {UNKNOWN})
FROM {source} AS s
LEFT JOIN LATERAL (
    SELECT h.customer_version_key
    FROM {HISTORY} AS h
    WHERE h.customer_unique_id = s.customer_unique_id
      AND h.valid_from <= s.purchased_at
    ORDER BY h.valid_from DESC
    LIMIT 1
) AS v ON true
"""


# Step 6: write the keys. Only rows whose key differs are updated: on the first run all of
# them (the column is new and empty, NULL), on a second run none. IS DISTINCT FROM, not <>:
# NULL <> 5 is "unknown", not true, and would skip the empty rows.
STEP_WRITE = f"""
UPDATE {FACT} AS f
SET {COLUMN} = k.customer_version_key
FROM stg_version_keys AS k
WHERE f.order_id = k.order_id AND f.order_item_id = k.order_item_id
  AND f.{COLUMN} IS DISTINCT FROM k.customer_version_key
"""

# After the write, no row may be without a version key: -1 is the answer for "none found".
STEP_NOT_NULL = f"ALTER TABLE {FACT} ALTER COLUMN {COLUMN} SET NOT NULL"


def fill_placeholders_sql(source: str) -> str:
    """The SQL that fills in placeholders when their customers' records arrive.

    In:  a table of arrived records: customer_unique_id, zip_code_prefix, city, state.
    Out: three UPDATEs. Only placeholders still waiting (filled_at IS NULL) are touched:
         1. the placeholder version in the history gets the real address, in place (the
            placeholder never described anything real, so overwriting it loses nothing);
         2. the person's row in dim_customer (type 1, the address of today) gets it too;
         3. the placeholder is marked as filled.
         The version key does not change, so the fact rows that point to it stay as they are
         and now show the real address. Run again, it finds nothing waiting: 0 rows.
    """
    waiting = f"""(SELECT p.customer_version_key, p.customer_unique_id, a.zip_code_prefix,
                a.city, a.state
         FROM {PLACEHOLDERS} AS p JOIN {source} AS a USING (customer_unique_id)
         WHERE p.filled_at IS NULL)"""
    return f"""
UPDATE {HISTORY} AS h
SET zip_code_prefix = w.zip_code_prefix, city = w.city, state = w.state
FROM {waiting} AS w
WHERE h.customer_version_key = w.customer_version_key;
UPDATE star.dim_customer AS d
SET zip_code_prefix = w.zip_code_prefix, city = w.city, state = w.state
FROM {waiting} AS w
WHERE d.customer_unique_id = w.customer_unique_id;
UPDATE {PLACEHOLDERS} AS p
SET filled_at = now()
FROM {source} AS a
WHERE a.customer_unique_id = p.customer_unique_id AND p.filled_at IS NULL;
"""


# ---------------------------------------------------------------------------------------------
# Part 3: running it.
# ---------------------------------------------------------------------------------------------


def has_column(conn) -> bool:
    """True when fact_order_items already has the column customer_version_key."""
    return (
        conn.execute(
            "SELECT 1 FROM information_schema.columns WHERE table_schema = 'star' "
            "AND table_name = 'fact_order_items' AND column_name = %s",
            (COLUMN,),
        ).fetchone()
        is not None
    )


def prepare(conn) -> bool:
    """Check what this file needs, then make its column and table if they are missing.

    In:  a connection. Out: True if the column was added now (its first fill).
    Raises an error with the command to run if the keys or the history are missing, or if the
    history is loaded only up to a day before the last order of the facts.
    """
    if not keys.is_keyed(conn):
        raise RuntimeError("no keyed star: run orbit.star.build, then orbit.star.keys")
    if conn.execute(f"SELECT to_regclass('{scd.LOADS}')").fetchone()[0] is None:
        raise RuntimeError("no customer history: run `uv run python -m orbit.star.scd` first")
    loaded, needed = conn.execute(f"""
        SELECT (SELECT max(batch_day) FROM {scd.LOADS}),
               (SELECT max(o.order_purchase_timestamp)::date
                FROM {FACT} AS f JOIN orders AS o ON o.order_id = f.order_id)
    """).fetchone()
    if loaded is None or loaded < needed:
        raise RuntimeError(
            f"the history is loaded up to {loaded}, the facts go to {needed}: "
            "run `uv run python -m orbit.star.scd` first"
        )
    added = not has_column(conn)
    if added:
        conn.execute(f"ALTER TABLE {FACT} ADD COLUMN {COLUMN} integer")
    conn.execute(STEP_TABLES)
    return added


def add_placeholders(conn, source: str) -> int:
    """Make placeholders for the persons of `source` that have no version. Out: how many."""
    conn.execute(placeholders_sql(source))
    return conn.execute("SELECT count(*) FROM stg_inferred").fetchone()[0]


def fill_placeholders(conn, source: str) -> int:
    """Fill in the waiting placeholders of the persons in `source` (arrived records).

    Out: how many placeholder versions got their real address (0 on a second run).
    """
    sql = fill_placeholders_sql(source)
    first, rest = sql.split(";", 1)  # the first UPDATE is the one whose rows we count
    filled = conn.execute(first).rowcount
    conn.execute(rest)
    return filled


def assign(conn, source: str = "stg_fact_moments") -> dict[str, int]:
    """Placeholders, lookup and write for the fact rows in `source`, WITHOUT the commit.

    In:  a connection; source: a table of (order_id, order_item_id, customer_unique_id,
         purchased_at) for fact rows that exist in fact_order_items.
    Out: {'placeholders', 'updated', 'unknown'}: placeholders made, fact rows whose key was
         written, rows that found no version (-1).
    """
    placeholders = add_placeholders(conn, source)
    conn.execute(lookup_sql(source))
    conn.execute("ANALYZE stg_version_keys")  # statistics, so the UPDATE joins it well
    updated = conn.execute(STEP_WRITE).rowcount
    unknown = conn.execute(
        f"SELECT count(*) FROM stg_version_keys WHERE customer_version_key = {UNKNOWN}"
    ).fetchone()[0]
    return {"placeholders": placeholders, "updated": updated, "unknown": unknown}


def apply(conn) -> dict[str, object]:
    """The whole job on an open connection, WITHOUT the commit: prepare, moments, assign.

    Out: what assign() returns, plus 'added': whether the column was new.
    """
    added = prepare(conn)
    conn.execute(STEP_MOMENTS)
    result = assign(conn)
    conn.execute(STEP_NOT_NULL)
    return {"added": added, **result}


# The checks: (what, the number found, the number it must be). They read stg_fact_moments,
# so they run in the same transaction as apply().
CHECKS = (
    (
        "fact rows with a version key",
        f"SELECT count({COLUMN}) FROM {FACT}",
        f"SELECT count(*) FROM {FACT}",
    ),
    (
        "fact rows on the unknown version (-1)",
        f"SELECT count(*) FROM {FACT} WHERE {COLUMN} = {UNKNOWN}",
        "SELECT 0",
    ),
    (
        "version keys missing from the history",
        f"""SELECT count(*) FROM {FACT} AS f
            LEFT JOIN {HISTORY} AS h ON h.customer_version_key = f.{COLUMN}
            WHERE h.customer_version_key IS NULL""",
        "SELECT 0",
    ),
    (
        "versions of another person than the item's",
        f"""SELECT count(*) FROM {FACT} AS f
            JOIN {HISTORY} AS h ON h.customer_version_key = f.{COLUMN}
            WHERE h.customer_key <> f.customer_key""",
        "SELECT 0",
    ),
    (
        "items whose version has another address",
        f"""SELECT count(*) FROM {FACT} AS f
            JOIN {HISTORY} AS h ON h.customer_version_key = f.{COLUMN}
            JOIN orders AS o ON o.order_id = f.order_id
            JOIN customers AS c ON c.customer_id = o.customer_id
            WHERE (h.zip_code_prefix, h.city, h.state)
                  IS DISTINCT FROM (c.customer_zip_code_prefix, c.customer_city,
                                    c.customer_state)""",
        "SELECT 0",
    ),
    (
        "keys different from the LATERAL lookup",
        f"""SELECT count(*) FROM ({lateral_lookup_sql("stg_fact_moments")}) AS l (o, i, k)
            JOIN {FACT} AS f ON f.order_id = l.o AND f.order_item_id = l.i
            WHERE f.{COLUMN} IS DISTINCT FROM l.k""",
        "SELECT 0",
    ),
    (
        "revenue through the versions (cents)",
        f"""SELECT (100 * sum(f.price))::bigint FROM {FACT} AS f
            JOIN {HISTORY} AS h ON h.customer_version_key = f.{COLUMN}""",
        "SELECT (100 * sum(price))::bigint FROM order_items",
    ),
)

# A fingerprint of the column: md5 of every fact row's (order, item, version key), in key
# order. Two runs that give the same fingerprint wrote the same keys.
FINGERPRINT = f"""
SELECT md5(string_agg(order_id || '/' || order_item_id || '/' || {COLUMN}, '|'
                      ORDER BY order_id, order_item_id))
FROM {FACT}
"""

# The report of the page: revenue per customer state, at the time of the order (through the
# version key) and today (through the durable key and dim_customer, the type 1 address).
REPORT = f"""
WITH then_ AS (
    SELECT h.state, sum(f.price) AS revenue
    FROM {FACT} AS f JOIN {HISTORY} AS h ON h.customer_version_key = f.{COLUMN}
    GROUP BY 1
),
today AS (
    SELECT d.state, sum(f.price) AS revenue
    FROM {FACT} AS f JOIN star.dim_customer AS d ON d.customer_key = f.customer_key
    GROUP BY 1
)
SELECT COALESCE(t.state, n.state) AS state,
       COALESCE(t.revenue, 0) AS at_the_time,
       COALESCE(n.revenue, 0) AS today,
       COALESCE(n.revenue, 0) - COALESCE(t.revenue, 0) AS difference
FROM then_ AS t FULL JOIN today AS n ON n.state = t.state
ORDER BY abs(COALESCE(n.revenue, 0) - COALESCE(t.revenue, 0)) DESC, 1
"""


def check(conn) -> list[tuple[str, object, object]]:
    """Run every check and raise an error if one fails. Out: [(what, found, expected), ...]."""
    results = []
    for what, found_sql, expected_sql in CHECKS:
        found = conn.execute(found_sql).fetchone()[0]
        results.append((what, found, conn.execute(expected_sql).fetchone()[0]))
    wrong = [r for r in results if r[1] != r[2]]
    if wrong:
        raise RuntimeError(f"the version keys do not pass their checks: {wrong}")
    return results


def report(conn) -> list[tuple]:
    """Revenue per state at the time of the order and today: [(state, then, today, diff)]."""
    return conn.execute(REPORT).fetchall()


def main() -> None:
    """Give every fact row its customer version key, check, commit, and print the report."""
    parser = argparse.ArgumentParser(description="Point every order item to its customer version.")
    parser.parse_args()  # no options; --help explains what the command does

    from orbit.data.shop_db import connect  # here, so that importing this file needs no database

    started = time.perf_counter()
    with connect() as conn:
        print("The version of the customer at the moment of each order (one transaction):")
        result = apply(conn)
        print(
            f"  column {COLUMN} {'added' if result['added'] else 'already there'}; "
            f"{result['placeholders']} placeholders made; "
            f"{result['updated']:,} fact rows updated; {result['unknown']} on the unknown row"
        )
        print("Checks:")
        for what, found, expected in check(conn):
            print(f"  {what:<45} {found:>14,}  expected {expected:>14,}  ok")
        rows = report(conn)
        fingerprint = conn.execute(FINGERPRINT).fetchone()[0]
        conn.commit()  # the moment the new keys become visible to everyone
        seconds = time.perf_counter() - started
        if result["added"]:
            # VACUUM cannot run inside a transaction: autocommit runs each command on its own.
            # FULL writes the table again without the dead copies the first UPDATE left.
            conn.autocommit = True
            conn.execute(f"VACUUM (FULL, ANALYZE) {FACT}")
        size = conn.execute(f"SELECT pg_total_relation_size('{FACT}')").fetchone()[0]
    moved = [r for r in rows if r[3] != 0]
    print(f"\nCommitted in {seconds:.1f} s. {FACT}: {size / 1e6:.1f} MB with its index.")
    print(f"  fingerprint of the version keys  {fingerprint}")
    print("Revenue per customer state: at the time of the order, and by today's address")
    print(f"  {'state':<6} {'at the time':>14} {'today':>14} {'difference':>11}")
    for state, then_, today, diff in moved[:5]:
        print(f"  {state:<6} {then_:>14,} {today:>14,} {diff:>11,}")
    print(
        f"  ... {len(moved)} states differ; money in another state today: "
        f"{sum(r[3] for r in moved if r[3] > 0):,} reais; "
        f"total {sum(r[1] for r in rows):,} both ways"
    )
    print(f"Done in {time.perf_counter() - started:.1f} s.")


if __name__ == "__main__":
    main()
