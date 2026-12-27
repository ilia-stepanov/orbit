"""Three ways to store a hierarchy, compared: speed, size, and what happens when the tree changes.

How to run it, from the project folder (~/orbit), with the database running and after
`uv run python -m orbit.star.bridges` (which needs the build, the keys, the made-up category
tree and the made-up discount codes; the page lists the commands):

    uv run python sql/135-many-to-many-and-hierarchies/compare.py      # about half a minute

It changes nothing that stays: part 2 moves a category inside a transaction that is rolled
back, and part 3 works in temporary tables, which disappear when the script ends.

What this script does:
    1. Speed on the shop. It asks "revenue of everything under 'home'" in the three ways of
       orbit.star.bridges (flattened levels, a recursive walk of the parent-child table, the
       closure table), in turns, 15 times each, and prints the median time. It does the same
       for the hierarchy part alone ("which categories are under 'home'?"), 201 times each.
    2. A change of the tree (MADE UP): the group 'appliances' moves from 'kitchen' (in 'home')
       to the department 'tech'. It counts the rows each way must change, checks that the
       closure table changed step by step equals one built again from scratch, and asks the
       revenue question again, three ways. Then ROLLBACK.
    3. A big made-up tree (temporary tables): 168,421 nodes, five levels, 20 children each.
       It builds its closure table, compares sizes, and times "everything under one node" as
       a walk and as a closure lookup.

Words used below:
    median        the middle value of the sorted times: one slow run (another program busy on
                  the same server) hardly moves it
    closure table every (ancestor, descendant, depth) pair of a tree
    parent-child  one row per item with the name of its parent
"""

import statistics
import time

from orbit.data.shop_db import connect
from orbit.star import bridges

# The three ways for the whole question (revenue under a category), from the module itself,
# so that the page, the module and this script use the same SQL.
FULL = {
    "flattened levels": bridges.UNDER_LEVELS,
    "parent-child + recursive walk": bridges.UNDER_WALK,
    "closure table": bridges.UNDER_CLOSURE,
}

# The hierarchy part alone: the list of categories under 'home'.
TREE_ONLY = {
    "flattened levels": "SELECT category FROM star.category_levels WHERE department = %(top)s",
    "parent-child + recursive walk": """
        WITH RECURSIVE below AS (
            SELECT category FROM category_tree WHERE category = %(top)s
            UNION
            SELECT c.category FROM category_tree AS c JOIN below AS b ON c.parent = b.category
        )
        SELECT category FROM below""",
    "closure table": "SELECT descendant FROM star.category_closure WHERE ancestor = %(top)s",
}


def medians(conn, queries: dict[str, str], params: dict, runs: int) -> dict[str, float]:
    """Run each query once to warm up, then `runs` times in turns; return the medians in ms.

    In turns (A, B, C, A, B, C, ...) and not all A first: if the server gets busier halfway,
    every way suffers equally.
    """
    times = {name: [] for name in queries}
    for sql in queries.values():
        conn.execute(sql, params).fetchall()  # warm-up: the tables are now in memory
    for _ in range(runs):
        for name, sql in queries.items():
            started = time.perf_counter()
            conn.execute(sql, params).fetchall()
            times[name].append((time.perf_counter() - started) * 1000)
    return {name: statistics.median(t) for name, t in times.items()}


def answers(conn, top: str) -> dict[str, object]:
    """The revenue under `top`, three ways (the flattened one only works for a department)."""
    return {name: conn.execute(sql, {"top": top}).fetchone()[0] for name, sql in FULL.items()}


# Part 2: moving the group 'appliances' (with its 5 categories) from 'kitchen' to 'tech'.
MOVED, NEW_PARENT = "appliances", "tech"

# The closure table, changed step by step (the classic two statements):
# 1. delete every pair that links the moved part to an ancestor OUTSIDE it;
# 2. insert (each ancestor of the new parent, and the new parent) x (each item of the moved
#    part), with depth = steps up to the new parent + 1 + steps down to the item.
CLOSURE_DELETE = """
DELETE FROM star.category_closure AS c
WHERE c.descendant IN (SELECT descendant FROM star.category_closure WHERE ancestor = %(moved)s)
  AND c.ancestor NOT IN (SELECT descendant FROM star.category_closure WHERE ancestor = %(moved)s)
"""
CLOSURE_INSERT = """
INSERT INTO star.category_closure (ancestor, descendant, depth)
SELECT up.ancestor, down.descendant, up.depth + 1 + down.depth
FROM star.category_closure AS up
CROSS JOIN star.category_closure AS down
WHERE up.descendant = %(new_parent)s AND down.ancestor = %(moved)s
"""
# The closure table as it should be, built from scratch from the (changed) tree.
CLOSURE_FRESH = bridges.WALK + (
    " SELECT a.name, w.category, cardinality(w.path) - a.position FROM walk AS w"
    " CROSS JOIN LATERAL unnest(w.path) WITH ORDINALITY AS a (name, position)"
)
LEVELS = (
    "SELECT category, department, category_group, category_subgroup"
    " FROM star.category_levels ORDER BY 1"
)


def part_2(conn) -> None:
    """Move 'appliances' to 'tech' in all three structures, compare, then roll back."""
    params = {"moved": MOVED, "new_parent": NEW_PARENT}
    print(f"\n2. MADE UP: '{MOVED}' moves from 'kitchen' (in home) to '{NEW_PARENT}'")
    before = {top: answers(conn, top) for top in ("home", "tech")}
    old_levels = conn.execute(LEVELS).fetchall()

    # Parent-child: one row.
    changed = conn.execute(
        "UPDATE category_tree SET parent = %(new_parent)s WHERE category = %(moved)s", params
    ).rowcount
    print(f"  parent-child table: {changed} row updated")

    # Closure table: step by step, then compared with a fresh build from the changed tree.
    deleted = conn.execute(CLOSURE_DELETE, params).rowcount
    inserted = conn.execute(CLOSURE_INSERT, params).rowcount
    print(f"  closure table: {deleted} rows deleted, {inserted} rows inserted")
    now = set(conn.execute("SELECT ancestor, descendant, depth FROM star.category_closure"))
    fresh = set(conn.execute(CLOSURE_FRESH))
    print(f"  closure changed step by step = closure built again: {now == fresh}")

    # Flattened levels: built again with the module's own SQL, then compared row by row.
    conn.execute("DROP TABLE star.category_levels")
    conn.execute(bridges.STEP_LEVELS)
    new_levels = conn.execute(LEVELS).fetchall()
    diff = [(o, n) for o, n in zip(old_levels, new_levels) if o != n]
    print(f"  flattened levels: {len(diff)} of {len(old_levels)} rows changed, for example")
    print(f"    before {diff[0][0]}")
    print(f"    after  {diff[0][1]}")

    after = {top: answers(conn, top) for top in ("home", "tech")}
    for top in ("home", "tech"):
        # one number per moment if the three ways agree (they must), else all three
        old, new = (set(d[top].values()) for d in (before, after))
        old, new = (f"{min(v):,}" if len(v) == 1 else str(v) for v in (old, new))
        print(f"  revenue under {top}, the same in all three ways: {old} -> {new}")
    conn.rollback()
    print("  ROLLBACK: the tree, the closure and the levels are as they were.")


# Part 3: a big made-up tree in temporary tables. generate_series(1, n) gives 1 ... n.
# Node 1 is the root; the children of node k are 20 numbers in a row, so the parent of node
# m (m > 1) is (m - 2) / 20 + 1 in whole-number division. Five levels: 1 + 20 + 400 + 8,000
# + 160,000 = 168,421 nodes.
BIG_TREE = """
CREATE TEMPORARY TABLE big_tree AS
SELECT n AS node, CASE WHEN n = 1 THEN NULL ELSE (n - 2) / 20 + 1 END AS parent
FROM generate_series(1, 168421) AS n;
ALTER TABLE big_tree ADD PRIMARY KEY (node);
CREATE INDEX ON big_tree (parent);
CREATE TEMPORARY TABLE big_closure AS
WITH RECURSIVE up AS (
    SELECT node AS descendant, node AS ancestor, 0 AS depth FROM big_tree
    UNION ALL
    SELECT u.descendant, t.parent, u.depth + 1
    FROM up AS u JOIN big_tree AS t ON t.node = u.ancestor
    WHERE t.parent IS NOT NULL
)
SELECT ancestor, descendant, depth FROM up;
ALTER TABLE big_closure ADD PRIMARY KEY (ancestor, descendant);
ANALYZE big_tree, big_closure;
"""
BIG_QUERIES = {
    "parent-child + recursive walk": """
        WITH RECURSIVE below AS (
            SELECT node FROM big_tree WHERE node = %(top)s
            UNION ALL
            SELECT t.node FROM big_tree AS t JOIN below AS b ON t.parent = b.node
        )
        SELECT count(*) FROM below""",
    "closure table": "SELECT count(*) FROM big_closure WHERE ancestor = %(top)s",
}


def part_3(conn) -> None:
    """Build the big made-up tree and its closure, compare sizes and the time of one question."""
    print("\n3. MADE UP: a big tree of 168,421 nodes (5 levels, 20 children each)")
    started = time.perf_counter()
    conn.execute(BIG_TREE)
    print(f"  built the tree and its closure table in {time.perf_counter() - started:.1f} s")
    for table in ("big_tree", "big_closure"):
        rows = conn.execute(f"SELECT count(*) FROM {table}").fetchone()[0]
        size = conn.execute(f"SELECT pg_total_relation_size('{table}')").fetchone()[0]
        print(f"  {table:<12} {rows:>9,} rows {size / 1e6:6.1f} MB (with indexes)")
    # node 2 is the first child of the root: 1 + 20 + 400 + 8,000 = 8,421 nodes under it
    counts = {n: conn.execute(q, {"top": 2}).fetchone()[0] for n, q in BIG_QUERIES.items()}
    print(f"  nodes under node 2: {counts}")
    for name, ms in medians(conn, BIG_QUERIES, {"top": 2}, runs=31).items():
        print(f"  everything under node 2, {name:<31} {ms:8.2f} ms (median of 31)")


def main() -> None:
    """Run the three parts and print what they find."""
    with connect() as conn:
        print("1. Revenue of everything under 'home', three ways")
        for name, value in answers(conn, "home").items():
            print(f"  {name:<31} {value:,}")
        for name, ms in medians(conn, FULL, {"top": "home"}, runs=15).items():
            print(f"  whole question, {name:<31} {ms:8.2f} ms (median of 15)")
        for name, ms in medians(conn, TREE_ONLY, {"top": "home"}, runs=201).items():
            print(f"  tree part only, {name:<31} {ms:8.3f} ms (median of 201)")
        part_2(conn)
        part_3(conn)
        conn.rollback()  # nothing of this script stays


if __name__ == "__main__":
    main()
