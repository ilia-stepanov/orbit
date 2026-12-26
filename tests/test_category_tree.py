"""Tests for the SQL of 'CTEs, subqueries and views' (folder sql/017-ctes-subqueries-and-views).

Most tests need no database: they read the SQL files as text. They check that the made-up
category tree is a real tree (one root, every parent exists, no loops), that its 71 leaves are
exactly the shop's English category names, and that time_queries.py finds every query it times.

The last test needs the shop's database and is skipped when PostgreSQL cannot be reached. It
runs category_tree.sql and shop_views.sql inside one transaction and throws everything away
at the end (ROLLBACK), so the database is left as it was.
"""

import csv
import importlib.util
import re
from collections import Counter
from pathlib import Path

import pytest

PROJECT = Path(__file__).resolve().parents[1]
FOLDER = PROJECT / "sql" / "017-ctes-subqueries-and-views"
TRANSLATIONS = PROJECT / "data" / "raw" / "olist" / "product_category_name_translation.csv"

# One row of the INSERT in category_tree.sql: ('child', 'parent') or ('all', NULL).
PAIR = re.compile(r"^\s*\('([a-z0-9_]+)', (?:NULL|'([a-z0-9_]+)')\)[,;]")


def tree() -> dict[str, str | None]:
    """Read category_tree.sql and return {category: parent}; the root's parent is None."""
    pairs = {}
    for line in (FOLDER / "category_tree.sql").read_text().splitlines():
        match = PAIR.match(line)
        if match:
            child, parent = match.groups()
            assert child not in pairs, f"{child} appears twice"
            pairs[child] = parent
    return pairs


def depth(pairs: dict[str, str | None], category: str) -> int:
    """Count the steps from a category up to the root; fail if the walk goes round in a loop."""
    steps, seen = 0, {category}
    while pairs[category] is not None:
        category = pairs[category]
        assert category not in seen, f"loop at {category}"
        seen.add(category)
        steps += 1
    return steps


def leaves(pairs: dict[str, str | None]) -> set[str]:
    """The categories that are nobody's parent: the real Olist categories."""
    return set(pairs) - {p for p in pairs.values() if p is not None}


def test_tree_has_one_root_and_every_parent_exists():
    pairs = tree()
    assert len(pairs) == 97
    assert [c for c, p in pairs.items() if p is None] == ["all"]
    assert all(p in pairs for p in pairs.values() if p is not None)


def test_tree_has_no_loops_and_the_depths_of_the_page():
    pairs = tree()
    depths = Counter(depth(pairs, c) for c in pairs)
    # The numbers that practice step 4 prints: 1 root, 6 departments, then 23, 62 and 5.
    assert depths == {0: 1, 1: 6, 2: 23, 3: 62, 4: 5}


def test_the_71_leaves_are_the_english_category_names():
    found = leaves(tree())
    assert len(found) == 71
    if not TRANSLATIONS.exists():
        pytest.skip("the Olist CSV files are not downloaded")
    with TRANSLATIONS.open(encoding="utf-8-sig") as f:  # utf-8-sig: skip the file's BOM mark
        english = {row["product_category_name_english"] for row in csv.DictReader(f)}
    assert found == english


def load_time_queries():
    """Import time_queries.py from its folder (the folder name has hyphens, so no plain import)."""
    spec = importlib.util.spec_from_file_location("time_queries", FOLDER / "time_queries.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_read_named_queries(tmp_path):
    module = load_time_queries()
    sql = tmp_path / "practice_x.sql"
    sql.write_text(
        "SELECT 0;\n-- query: one\n-- a comment\nSELECT 1\nFROM t;\n-- query: two\nSELECT 2;\n"
    )
    assert module.read_named_queries(sql) == {
        "one": "-- a comment\nSELECT 1\nFROM t",
        "two": "SELECT 2",
    }


def test_every_timed_query_is_in_the_practice_files():
    queries = load_time_queries().all_queries()
    needed = {
        "correlated_per_seller",
        "correlated_per_order",
        "grouped_per_order",
        "grouped_per_seller",
        "long_cte",
        "long_nested",
        "per_order_cte",
        "per_order_subquery",
    }
    assert needed <= set(queries)
    # time_queries.py turns step 1 into NOT MATERIALIZED by replacing this text.
    assert "item_categories AS (" in queries["long_cte"]


def shop_connection():
    """Connect to the shop's database, or skip the test if it cannot be reached."""
    psycopg = pytest.importorskip("psycopg")
    from orbit.data.shop_db import connect

    try:
        return connect(connect_timeout=2)
    except (psycopg.OperationalError, SystemExit) as error:  # SystemExit: no password in .env
        pytest.skip(f"no shop database: {error}")


def test_the_sql_files_run_and_add_up():
    conn = shop_connection()
    try:
        # psycopg starts a transaction at the first command; nothing is committed.
        for name in ("category_tree.sql", "shop_views.sql"):
            conn.execute((FOLDER / name).read_text())
        products = conn.execute("SELECT count(*) FROM product_departments").fetchone()[0]
        revenue, items = conn.execute(
            "SELECT sum(revenue), sum(items_sold) FROM department_sales"
        ).fetchone()
        path = conn.execute("SELECT category_path('small_appliances')").fetchone()[0]
    finally:
        conn.rollback()
        conn.close()
    # No product lost by the view, and no item lost or counted twice by the summary.
    assert products == 32951
    assert (str(revenue), items) == ("13591643.70", 112650)
    assert path == "all > home > kitchen > appliances > small_appliances"
