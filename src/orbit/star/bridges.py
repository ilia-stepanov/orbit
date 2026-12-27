"""Many-to-many and hierarchies in the star: bridge tables, a closure table, flattened levels.

How to run it, from the project folder (~/orbit), with the database running, AFTER the build
and the keys, and after the two made-up source tables exist:

    docker exec -i orbit-postgres psql -U orbit -d orbit -v ON_ERROR_STOP=1 -1 \
        < sql/017-ctes-subqueries-and-views/category_tree.sql   # made-up tree ('CTEs, ...')
    uv run python -m orbit.data.discounts                     # made-up discount codes
    uv run python -m orbit.star.build                         # the star ('A star schema ...')
    uv run python -m orbit.star.keys                          # its keys ('Keys')
    uv run python -m orbit.star.bridges                       # this file

It takes about two seconds and prints what it built. Run it again at any time: it deletes and
remakes its own five tables, and nothing else. After a new build and keys, run it again.
To undo it: DROP TABLE star.bridge_order_discount, star.bridge_order_payment_type,
star.dim_discount, star.category_levels, star.category_closure;  (or DROP SCHEMA star CASCADE)

What this script does, all inside ONE transaction (all of it is saved, or nothing):
    1. It deletes its own five tables if they exist (never a table of the build or the keys).
    2. dim_discount: one row per made-up discount code, with a surrogate key from the key map
       of 'Keys' (the functions of keys.py, called, not changed), an unknown row (-1) and a
       "no code" row (-3) for orders that used no code.
    3. bridge_order_discount: the many-to-many between orders and codes. One row per order and
       code, for every order of the fact table; an order without a code gets one row that
       points to "no code". Each row has a weighting factor: the share of the order that this
       code stands for. The shares of one order add up to exactly 1.
    4. bridge_order_payment_type: a REAL many-to-many of the shop: 2,246 orders were paid
       partly by credit card and partly by voucher (or another mix). The weighting factor
       here is the share of the order's money paid that way.
    5. category_levels: the made-up category tree of 'CTEs, subqueries and views', flattened:
       one row per category of dim_product, with its department, group and subgroup in fixed
       columns.
    6. category_closure: the same tree as a closure table: one row for every pair (ancestor,
       descendant), with the number of steps between them, the pairs of a category with
       itself included.
    7. Checks: every order has bridge rows whose weights add up to exactly 1; the weighted
       revenue of each bridge equals the fact table's revenue to the cent; the closure has
       one row per (category, ancestor or itself); "revenue under home" is the same through
       the levels, the closure and a walk of the tree. If any check fails: roll back.

Words used below:
    many-to-many      one row on each side can have many partners on the other: one order,
                      several codes; one code, many orders
    bridge table      a table between a fact table and a dimension that holds the pairs of a
                      many-to-many relationship, one row per pair
    weighting factor  a number between 0 and 1 on each bridge row: the share of the fact that
                      belongs to this partner. Multiply a measure by it, and the shares of one
                      order add up to the whole order again, so nothing is counted twice.
    hierarchy         things inside things: a category inside a group inside a department
    parent-child table  a hierarchy stored as one row per item with the name of its parent
                      (the table category_tree): small, easy to change, needs a recursive walk
    closure table     a hierarchy stored as every (ancestor, descendant, depth) pair: bigger,
                      but "everything under X" is one plain join, no walk
    flattened levels  a hierarchy stored as fixed columns (department, group, subgroup) next to
                      each item: the fastest to query, but only for a fixed number of levels
"""

import argparse
import time
from decimal import Decimal

from orbit.star import keys

# Our third special key. keys.py uses -1 (unknown: the source did not say) and -2 (not yet).
# -3 means "not applicable": the order used no code. It is not unknown: we know there was none.
NO_CODE = -3

# The tables this module owns, in the order they are deleted (bridges first: they point to
# dim_discount). The build and the keys never delete them, and this module never deletes theirs.
TABLES = (
    "bridge_order_discount",
    "bridge_order_payment_type",
    "dim_discount",
    "category_closure",
    "category_levels",
)

# The discount dimension, described for the functions of keys.py (register_sql and
# key_dimension_step), so that it gets its surrogate keys exactly as the other dimensions do.
# fact_join: how a fact row f "has" the code d. The fact table has no code column; the order's
# codes are in the made-up source table. keys.register_sql uses it to find the first day each
# code appears in the facts, so that codes are numbered in the order they were first used.
DISCOUNT = keys.Dimension(
    name="discount",
    table="dim_discount",
    key="discount_key",
    key_type="integer",
    business_key=("code",),
    fact_join=(
        "EXISTS (SELECT 1 FROM order_discount_codes AS u"
        " WHERE u.code = d.code AND u.order_id = f.order_id)"
    ),
    unknown={"description": "unknown", "kind": "unknown"},
    nullable=("valid_from", "valid_to"),
)

# ---------------------------------------------------------------------------------------------
# The SQL, step by step, in the order of STEPS at the end.
# ---------------------------------------------------------------------------------------------

# Step 1: start from the same place every time; only our own tables.
STEP_START = f"DROP TABLE IF EXISTS {', '.join('star.' + t for t in TABLES)} CASCADE;\n"

# Step 2a: the discount dimension, first keyed by the code (the business key), as the build
# makes its dimensions. keys.register_sql then gives each code a number in the key map, and
# keys.key_dimension_step remakes the table with that number as its first column.
STEP_DIM_DISCOUNT = """
CREATE TABLE star.dim_discount (
    code text PRIMARY KEY,               -- the business key: what the shopper types
    description text NOT NULL,
    kind text NOT NULL,                  -- percent, free_shipping
    percent_off numeric(4, 1),           -- NULL for free shipping
    valid_from date NOT NULL,
    valid_to date NOT NULL
);
INSERT INTO star.dim_discount
SELECT code, description, kind, percent_off, valid_from, valid_to FROM discount_codes;
"""

# Step 2c: the "no code" row. A plain JOIN from the bridge to dim_discount must find a row for
# every bridge row, also for the orders that used no code.
STEP_NO_CODE = f"""
INSERT INTO star.dim_discount (discount_key, description, kind)
VALUES ({NO_CODE}, 'no code', 'none');
"""


def weights_sql(share: str) -> str:
    """The SQL expression of a weighting factor whose shares add up to exactly 1 per order.

    In:  `share`, an SQL expression for the exact share of a row, such as 1.0 / n.
    Out: an expression that needs the columns i (the row's position in its order, 1, 2, ...)
         and n (the number of rows of its order), and the window `w` (PARTITION BY order_id).
    Every row but the last gets its share rounded to 6 decimals; the last row gets what is
    left: 1 minus the rounded shares of the others. Worked example, an order with three codes:
    0.333333 + 0.333333 + 0.333334 = 1 exactly. Without that, 3 x 0.333333 = 0.999999, and the
    order would lose a millionth of its revenue in every report.
    """
    rounded = f"round({share}, 6)"
    return f"CASE WHEN i < n THEN {rounded} ELSE 1 - (sum({rounded}) OVER w - {rounded}) END"


# Step 3: the bridge between orders and codes. Every order of the fact table gets rows:
# - an order with codes: one row per code; a code that dim_discount does not know points to
#   the unknown row (-1), never to nothing;
# - an order without a code: one row pointing to "no code" (-3), weight 1.
# The weighting factor splits the order equally among its codes: 1, or 1/2 each, or 1/3 each.
# (Why equally? The made-up source does not say how much each code saved. With such numbers,
# the share of each code's saving would be the better weight, as the payment bridge does.)
# The bridge is keyed by order_id, the degenerate dimension that the fact table already holds,
# so the fact table needs no new column.
STEP_BRIDGE_DISCOUNT = f"""
CREATE TABLE star.bridge_order_discount (
    order_id text NOT NULL,              -- joins fact_order_items.order_id
    discount_key integer NOT NULL REFERENCES star.dim_discount (discount_key),
    weighting_factor numeric(7, 6) NOT NULL CHECK (weighting_factor BETWEEN 0 AND 1),
    PRIMARY KEY (order_id, discount_key)
);
INSERT INTO star.bridge_order_discount
WITH orders AS (
    SELECT DISTINCT order_id FROM star.fact_order_items
),
uses AS (
    SELECT o.order_id,
           CASE WHEN u.code IS NULL THEN {NO_CODE}
                ELSE COALESCE(d.discount_key, {keys.UNKNOWN}) END AS discount_key
    FROM orders AS o
    LEFT JOIN order_discount_codes AS u ON u.order_id = o.order_id
    LEFT JOIN star.dim_discount AS d ON d.code = u.code
),
numbered AS (
    SELECT order_id, discount_key,
           row_number() OVER (PARTITION BY order_id ORDER BY discount_key) AS i,
           count(*) OVER (PARTITION BY order_id) AS n
    FROM uses
)
SELECT order_id, discount_key, {weights_sql("1.0 / n")}
FROM numbered
WINDOW w AS (PARTITION BY order_id)
ORDER BY order_id, discount_key;
CREATE INDEX ON star.bridge_order_discount (discount_key);
"""

# Step 4: the bridge between orders and payment types, from the shop's real order_payments.
# The weighting factor is the share of the order's money paid with that type, such as
# 0.873...: credit card, 0.126...: voucher. One order (with items) has no payment row: it gets
# the type 'none' with weight 1. An order whose payments add up to 0 would split equally.
# payment_type stays a short text (5 fixed labels) instead of a key to a dimension of its own:
# the payment process belongs to 'Kinds of fact table', which can give it a dimension later.
STEP_BRIDGE_PAYMENT = f"""
CREATE TABLE star.bridge_order_payment_type (
    order_id text NOT NULL,              -- joins fact_order_items.order_id
    payment_type text NOT NULL,          -- credit_card, boleto, voucher, debit_card, none
    payment_value numeric(10, 2) NOT NULL,
    weighting_factor numeric(7, 6) NOT NULL CHECK (weighting_factor BETWEEN 0 AND 1),
    PRIMARY KEY (order_id, payment_type)
);
INSERT INTO star.bridge_order_payment_type
WITH orders AS (
    SELECT DISTINCT order_id FROM star.fact_order_items
),
per_type AS (
    SELECT o.order_id,
           COALESCE(p.payment_type, 'none') AS payment_type,
           COALESCE(sum(p.payment_value), 0) AS payment_value
    FROM orders AS o
    LEFT JOIN order_payments AS p ON p.order_id = o.order_id
    GROUP BY 1, 2
),
numbered AS (
    SELECT order_id, payment_type, payment_value,
           sum(payment_value) OVER (PARTITION BY order_id) AS paid,
           row_number() OVER (PARTITION BY order_id ORDER BY payment_type) AS i,
           count(*) OVER (PARTITION BY order_id) AS n
    FROM per_type
)
SELECT order_id, payment_type, payment_value,
       {weights_sql("CASE WHEN paid = 0 THEN 1.0 / n ELSE payment_value / paid END")}
FROM numbered
WINDOW w AS (PARTITION BY order_id)
ORDER BY order_id, payment_type;
"""

# The walk down the made-up tree, from the root: every category with its path of names from
# the root, such as {all,home,kitchen,appliances,small_appliances}. Used by steps 5 and 6.
# CYCLE ... : the protection of 'CTEs, subqueries and views' against a loop in bad data.
WALK = """
WITH RECURSIVE walk AS (
    SELECT category, ARRAY[category] AS path
    FROM category_tree WHERE parent IS NULL
    UNION ALL
    SELECT c.category, w.path || c.category
    FROM category_tree AS c JOIN walk AS w ON c.parent = w.category
) CYCLE category SET is_cycle USING visited
"""

# Step 5: the flattened hierarchy. One row per category name used in dim_product (71 tree
# categories, 2 without an English name, and 'unknown'). The levels come from the category's
# path WITHOUT the category itself: its ancestors. path[1] is the root 'all', path[2] the
# department, path[3] the group, path[4] the subgroup, and the last element is the category.
# The tree is ragged: a category may sit 2, 3 or 4 steps below the root. A missing level
# repeats the level above it: path[least(k, n - 1)] takes level k, or the deepest ancestor
# when the path is shorter (n = the number of names on the path). Worked examples:
#     small_appliances  all > home > kitchen > appliances > it   ->  home, kitchen, appliances
#     housewares        all > home > kitchen > it                ->  home, kitchen, kitchen
#     auto              all > business > it                      ->  business, business, business
# so every column is filled, and a report by group still has a row for auto. Categories
# outside the tree get 'unknown' at every level.
STEP_LEVELS = (
    """
CREATE TABLE star.category_levels (
    category text PRIMARY KEY,           -- joins dim_product.category
    department text NOT NULL,            -- level 1 below the root
    category_group text NOT NULL,        -- level 2, or the level above when there is none
    category_subgroup text NOT NULL,     -- level 3, or the level above when there is none
    depth smallint,                      -- steps from the root to the category; NULL outside
    path text NOT NULL                   -- such as all > home > kitchen > housewares
);
INSERT INTO star.category_levels
"""
    + WALK
    + """,
paths AS (
    SELECT category, path, cardinality(path) AS n FROM walk WHERE NOT is_cycle
)
SELECT p.category,
       COALESCE(t.path[2], 'unknown'),
       COALESCE(t.path[least(3, t.n - 1)], 'unknown'),
       COALESCE(t.path[least(4, t.n - 1)], 'unknown'),
       t.n - 1,
       COALESCE(array_to_string(t.path, ' > '), 'unknown')
FROM (SELECT DISTINCT category FROM star.dim_product) AS p
LEFT JOIN paths AS t ON t.category = p.category
ORDER BY p.category;
"""
)

# Step 6: the closure table. For each category of the walk, unnest(path) WITH ORDINALITY gives
# every name on its path with its position: those are its ancestors, and itself. depth is the
# number of steps from the ancestor down to the category: 0 for itself, 1 for its parent ...
# Worked example: small_appliances has the path all, home, kitchen, appliances,
# small_appliances, so it gets 5 rows: (all, 4), (home, 3), (kitchen, 2), (appliances, 1),
# (small_appliances, 0).
STEP_CLOSURE = (
    """
CREATE TABLE star.category_closure (
    ancestor text NOT NULL,              -- the category above (or the category itself)
    descendant text NOT NULL,            -- the category below; joins dim_product.category
    depth smallint NOT NULL CHECK (depth >= 0),  -- steps from ancestor down to descendant
    PRIMARY KEY (ancestor, descendant)
);
INSERT INTO star.category_closure
"""
    + WALK
    + """
SELECT a.name, w.category, cardinality(w.path) - a.position
FROM walk AS w
CROSS JOIN LATERAL unnest(w.path) WITH ORDINALITY AS a (name, position)
WHERE NOT w.is_cycle
ORDER BY 1, 2;
CREATE INDEX ON star.category_closure (descendant);
"""
)

STEP_ANALYZE = "ANALYZE " + ", ".join("star." + t for t in TABLES) + ";"

STEPS = (
    ("delete this module's tables", STEP_START),
    ("dim_discount: the codes", STEP_DIM_DISCOUNT),
    ("dim_discount: key map", keys.register_sql(DISCOUNT)),
    ("dim_discount: surrogate key, unknown row", keys.key_dimension_step(DISCOUNT)),
    ("dim_discount: the 'no code' row (-3)", STEP_NO_CODE),
    ("bridge_order_discount", STEP_BRIDGE_DISCOUNT),
    ("bridge_order_payment_type", STEP_BRIDGE_PAYMENT),
    ("category_levels (flattened)", STEP_LEVELS),
    ("category_closure", STEP_CLOSURE),
    ("statistics", STEP_ANALYZE),
)

# ---------------------------------------------------------------------------------------------
# The three ways to ask "revenue of everything under one category" (the page compares them).
# Each takes the category as the parameter %(top)s.
# ---------------------------------------------------------------------------------------------

# 1. Flattened levels: a plain filter, but you must know on which LEVEL the category sits.
#    This one is for a department ('home'); a group would need category_group = ...
UNDER_LEVELS = """
SELECT sum(f.price)
FROM star.fact_order_items AS f
JOIN star.dim_product AS p ON p.product_key = f.product_key
JOIN star.category_levels AS l ON l.category = p.category
WHERE l.department = %(top)s
"""

# 2. Parent-child table: walk down from the category with a recursive CTE, then join.
UNDER_WALK = """
WITH RECURSIVE below AS (
    SELECT category FROM category_tree WHERE category = %(top)s
    UNION
    SELECT c.category FROM category_tree AS c JOIN below AS b ON c.parent = b.category
)
SELECT sum(f.price)
FROM star.fact_order_items AS f
JOIN star.dim_product AS p ON p.product_key = f.product_key
WHERE p.category IN (SELECT category FROM below)
"""

# 3. Closure table: one join, at any level, no walk.
UNDER_CLOSURE = """
SELECT sum(f.price)
FROM star.fact_order_items AS f
JOIN star.dim_product AS p ON p.product_key = f.product_key
JOIN star.category_closure AS c ON c.descendant = p.category
WHERE c.ancestor = %(top)s
"""

# ---------------------------------------------------------------------------------------------
# Checks: (what, the number we got, the number it must equal).
# ---------------------------------------------------------------------------------------------


def bridge_checks(table: str) -> tuple[tuple[str, str, str], ...]:
    """The checks of one bridge table: orders covered, weights adding up, revenue to the cent."""
    return (
        (
            f"{table}: orders",
            f"SELECT count(DISTINCT order_id) FROM star.{table}",
            "SELECT count(DISTINCT order_id) FROM star.fact_order_items",
        ),
        (
            f"{table}: orders whose weights are not 1",
            (
                f"SELECT count(*) FROM (SELECT order_id FROM star.{table} GROUP BY order_id"
                " HAVING sum(weighting_factor) <> 1) AS bad"
            ),
            "SELECT 0",
        ),
        (
            f"{table}: weighted revenue",
            (
                "SELECT sum(f.price * b.weighting_factor) FROM star.fact_order_items AS f"
                f" JOIN star.{table} AS b ON b.order_id = f.order_id"
            ),
            "SELECT sum(price) FROM star.fact_order_items",
        ),
    )


CHECKS = (
    *bridge_checks("bridge_order_discount"),
    (
        "bridge_order_discount: uses of a code",
        f"SELECT count(*) FROM star.bridge_order_discount WHERE discount_key <> {NO_CODE}",
        (
            "SELECT count(*) FROM order_discount_codes AS u WHERE EXISTS"
            " (SELECT 1 FROM star.fact_order_items AS f WHERE f.order_id = u.order_id)"
        ),
    ),
    *bridge_checks("bridge_order_payment_type"),
    (
        "category_levels: categories of dim_product",
        "SELECT count(*) FROM star.category_levels",
        "SELECT count(DISTINCT category) FROM star.dim_product",
    ),
    (
        "category_closure: pairs (each category x its ancestors and itself)",
        "SELECT count(*) FROM star.category_closure",
        "SELECT sum(cardinality(path)) FROM (" + WALK + " SELECT path FROM walk) AS w",
    ),
    (
        "revenue under home: closure = levels",
        UNDER_CLOSURE.replace("%(top)s", "'home'"),
        UNDER_LEVELS.replace("%(top)s", "'home'"),
    ),
    (
        "revenue under home: closure = walk of the tree",
        UNDER_CLOSURE.replace("%(top)s", "'home'"),
        UNDER_WALK.replace("%(top)s", "'home'"),
    ),
)


# ---------------------------------------------------------------------------------------------
# The same ideas in plain Python, on small examples (the tests use them; no database needed).
# ---------------------------------------------------------------------------------------------


def equal_weights(n: int) -> list:
    """The weighting factors of an order with n partners, as weights_sql() makes them.

    In:  n >= 1. Out: n Decimal numbers with 6 decimals that add up to exactly 1, such as
         [0.333333, 0.333333, 0.333334] for n = 3.
    """
    from decimal import ROUND_HALF_UP

    one_share = (Decimal(1) / n).quantize(Decimal("0.000001"), rounding=ROUND_HALF_UP)
    return [one_share] * (n - 1) + [Decimal(1) - one_share * (n - 1)]


def levels_of(path: list[str]) -> tuple[str, str, str]:
    """The flattened levels of one category, by the rule of STEP_LEVELS, in Python.

    In:  the category's path from the root, such as ['all', 'business', 'auto'].
    Out: (department, group, subgroup). Level k is path[k] (counting the root as 0) if it is
         an ancestor, else the deepest ancestor: ('business', 'business', 'business') here.
    """
    ancestors = path[:-1]  # the path without the category itself
    return tuple(ancestors[min(k, len(ancestors) - 1)] for k in (1, 2, 3))


def closure(parents: dict[str, str | None]) -> set[tuple[str, str, int]]:
    """The closure table of a tree, in Python: every (ancestor, descendant, depth).

    In:  {item: its parent}, the root's parent None. Out: the set of triples, the pairs of an
         item with itself (depth 0) included. Walks up from every item to the root, counting
         steps; stops with an error if the walk comes back to an item (a loop).
    """
    pairs = set()
    for item in parents:
        node, steps, seen = item, 0, set()
        while node is not None:
            if node in seen:
                raise ValueError(f"loop at {node}")
            seen.add(node)
            pairs.add((node, item, steps))
            node, steps = parents[node], steps + 1
    return pairs


def move_in_closure(
    pairs: set[tuple[str, str, int]], item: str, new_parent: str
) -> tuple[set[tuple[str, str, int]], int, int]:
    """Move `item` and everything under it to `new_parent`, in a closure table.

    In:  the triples, the item to move, its new parent.
    Out: (the new triples, rows deleted, rows inserted). The two classic steps:
         1. delete every pair that links the moved part to an ancestor outside it;
         2. insert every (ancestor of the new parent, or the new parent) x (item of the moved
            part), with depth = steps up to the new parent + 1 + steps down from the item.
    The pairs inside the moved part stay as they are.
    """
    subtree = {(d, depth) for a, d, depth in pairs if a == item}  # the moved part, with depth
    inside = {d for d, _ in subtree}
    old = {(a, d, k) for a, d, k in pairs if d in inside and a not in inside}
    above = {(a, k) for a, d, k in pairs if d == new_parent}  # the new parent and its ancestors
    new = {(a, d, k_up + 1 + k_down) for a, k_up in above for d, k_down in subtree}
    return (pairs - old) | new, len(old), len(new)


def allocate(revenue: dict[str, object], bridge: list[tuple[str, str, object]]) -> dict:
    """Revenue per partner through a weighted bridge, in Python.

    In:  {order: revenue}; the bridge as (order, partner, weighting factor).
    Out: {partner: sum of revenue x weight}. Its values add up to the sum of `revenue` when
         every order's weights add up to 1.
    """
    out: dict[str, object] = {}
    for order, partner, weight in bridge:
        out[partner] = out.get(partner, 0) + revenue[order] * weight
    return out


# ---------------------------------------------------------------------------------------------
# Running it.
# ---------------------------------------------------------------------------------------------


def missing_sources(conn) -> list[str]:
    """What must exist before this module can run, and does not: a list of instructions."""
    missing = []
    for table, how in (
        ("category_tree", "the made-up tree: sql/017-ctes-subqueries-and-views/category_tree.sql"),
        ("discount_codes", "the made-up codes: uv run python -m orbit.data.discounts"),
        ("order_discount_codes", "the made-up codes: uv run python -m orbit.data.discounts"),
        ("star.fact_order_items", "the star: uv run python -m orbit.star.build"),
    ):
        if conn.execute("SELECT to_regclass(%s)", (table,)).fetchone()[0] is None:
            missing.append(f"{table} is missing; create {how}")
    if not missing and not keys.is_keyed(conn):
        missing.append("the star has no surrogate keys yet: uv run python -m orbit.star.keys")
    return missing


def run_steps(conn, verbose: bool = False) -> None:
    """Run the steps on an open connection, without the commit.

    In:  a psycopg connection on which the keyed star and the sources exist.
    Out: nothing; raises RuntimeError if a source is missing.
    """
    missing = missing_sources(conn)
    if missing:
        raise RuntimeError("cannot build the bridges:\n  " + "\n  ".join(missing))
    for name, sql in STEPS:
        started = time.perf_counter()
        if callable(sql):
            sql(conn)  # a step written in Python (keys.key_dimension_step reads the columns)
        else:
            conn.execute(sql)
        if verbose:
            print(f"  {name:<44} {time.perf_counter() - started:6.2f} s")


def check(conn) -> list[tuple[str, object, object]]:
    """Run every check; raise an error if any pair of numbers differs. Out: (what, got, must)."""
    results = []
    for what, got_sql, must_sql in CHECKS:
        got = conn.execute(got_sql).fetchone()[0]
        must = conn.execute(must_sql).fetchone()[0]
        results.append((what, got, must))
    wrong = [r for r in results if r[1] != r[2]]
    if wrong:
        raise RuntimeError(f"the bridges and hierarchies do not pass their checks: {wrong}")
    return results


def apply(conn, verbose: bool = False) -> dict[str, int]:
    """The whole module on an open connection, WITHOUT the commit. Out: {table: rows}."""
    run_steps(conn, verbose=verbose)
    check(conn)
    return {t: conn.execute(f"SELECT count(*) FROM star.{t}").fetchone()[0] for t in TABLES}


def main() -> None:
    """Build the bridges and hierarchy tables in the shop's database, commit, print them."""
    parser = argparse.ArgumentParser(description="Bridge tables and hierarchies for the star.")
    parser.parse_args()  # no options; --help explains what the command does

    from orbit.data.shop_db import connect  # here, so that importing this file needs no database

    started = time.perf_counter()
    with connect() as conn:
        print("Bridges and hierarchies for the star (one transaction):")
        run_steps(conn, verbose=True)
        for what, got, must in check(conn):
            # money (a Decimal with many decimals after the multiplication) with 2 decimals
            shown = f"{got:,.2f}" if isinstance(got, Decimal) else f"{got:,}"
            print(f"  check {what:<66} {shown:>14}  ok")
        counts = {t: conn.execute(f"SELECT count(*) FROM star.{t}").fetchone()[0] for t in TABLES}
        sizes = {
            t: conn.execute(f"SELECT pg_total_relation_size('star.{t}')").fetchone()[0]
            for t in TABLES
        }
        conn.commit()  # the moment the new tables become visible to everyone
    print(f"\nCommitted in {time.perf_counter() - started:.1f} s. Rows and size on disk:")
    for table in reversed(TABLES):
        print(f"  star.{table:<28} {counts[table]:>8,} rows {sizes[table] / 1e6:7.2f} MB")
    print("\nAfter a new run of orbit.star.build and orbit.star.keys, run this again.")


if __name__ == "__main__":
    main()
