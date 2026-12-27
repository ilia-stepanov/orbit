"""Tests for src/orbit/star/bridges.py (bridge tables and hierarchies) and the made-up discount
codes of src/orbit/data/discounts.py.

The page is 'Many-to-many and hierarchies'.

Most tests need no database. They check, on small examples in Python, that the weighting
factors of an order add up to exactly 1 and stop a report from counting an order twice; that
the closure table of a tree has one row per (item, ancestor or itself), and that moving a
part of the tree step by step gives the same closure as building it again; that the
flattened levels follow the rule for a ragged tree; that the made-up codes are always the
same; and that the module only deletes its own tables and gets its keys from the key map.

The last test needs the shop's database and is skipped when PostgreSQL cannot be reached. It
builds the star, its keys, the made-up codes (and the made-up tree if it is missing) and the
bridges inside one transaction, checks the numbers of the page, and throws everything away
(ROLLBACK): the database is left exactly as it was.
"""

import re
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path

import pytest

from orbit.data import discounts
from orbit.star import bridges, build, keys

PROJECT = Path(__file__).resolve().parents[1]
TREE_SQL = PROJECT / "sql" / "017-ctes-subqueries-and-views" / "category_tree.sql"

# One row of the INSERT in category_tree.sql: ('child', 'parent') or ('all', NULL).
PAIR = re.compile(r"^\s*\('([a-z0-9_]+)', (?:NULL|'([a-z0-9_]+)')\)[,;]")


def tree() -> dict[str, str | None]:
    """Read the made-up tree of 'CTEs, subqueries and views': {category: parent}."""
    pairs = {}
    for line in TREE_SQL.read_text().splitlines():
        match = PAIR.match(line)
        if match:
            pairs[match.group(1)] = match.group(2)
    return pairs


# --- weighting factors -----------------------------------------------------------------------


def test_equal_weights_add_up_to_exactly_one():
    assert bridges.equal_weights(1) == [Decimal(1)]
    assert bridges.equal_weights(3) == [Decimal("0.333333")] * 2 + [Decimal("0.333334")]
    for n in range(1, 10):
        weights = bridges.equal_weights(n)
        assert len(weights) == n and sum(weights) == 1
        assert all(Decimal(0) < w <= 1 for w in weights)


def test_the_sql_gives_the_last_row_what_is_left():
    sql = bridges.weights_sql("1.0 / n")
    assert "round(1.0 / n, 6)" in sql
    assert "1 - (sum(round(1.0 / n, 6)) OVER w" in sql  # the remainder, not a rounded share


def test_weighted_report_adds_up_and_the_naive_one_does_not():
    # two orders: A (100 reais) used codes X and Y, B (50 reais) used X only
    revenue = {"A": Decimal(100), "B": Decimal(50)}
    plain = [("A", "X", 1), ("A", "Y", 1), ("B", "X", 1)]  # a join without weights
    weighted = [("A", "X", Decimal("0.5")), ("A", "Y", Decimal("0.5")), ("B", "X", Decimal(1))]
    naive = bridges.allocate(revenue, plain)
    right = bridges.allocate(revenue, weighted)
    assert sum(naive.values()) == 250  # order A counted twice: 100 too much
    assert right == {"X": 100, "Y": 50}
    assert sum(right.values()) == sum(revenue.values()) == 150
    # the "impact" report is the naive one, read per code: X reached 150 reais of orders,
    # Y reached 100; true per code, but the two may never be added up
    assert naive == {"X": 150, "Y": 100}


# --- hierarchies -----------------------------------------------------------------------------

SMALL = {"all": None, "home": "all", "kitchen": "home", "pans": "kitchen", "auto": "all"}


def test_closure_of_a_small_tree():
    pairs = bridges.closure(SMALL)
    # one row per item and each of its ancestors, itself included: 1 + 2 + 3 + 4 + 2
    assert len(pairs) == 12
    assert ("all", "pans", 3) in pairs and ("pans", "pans", 0) in pairs
    assert {d for a, d, _ in pairs if a == "home"} == {"home", "kitchen", "pans"}


def test_closure_refuses_a_loop():
    with pytest.raises(ValueError, match="loop"):
        bridges.closure({"a": "b", "b": "a"})


def test_closure_of_the_made_up_tree():
    pairs = bridges.closure(tree())
    assert len(pairs) == 355  # 1x1 + 6x2 + 23x3 + 62x4 + 5x5, the depths of the walk
    assert ("home", "small_appliances", 3) in pairs
    leaves_under_home = {d for a, d, _ in pairs if a == "home"} - set(tree().values())
    assert len(leaves_under_home) == 24  # the 24 real categories of the department "home"


def test_moving_a_part_of_the_tree_step_by_step_equals_building_again():
    parents = tree()
    moved = {**parents, "appliances": "tech"}
    new, deleted, inserted = bridges.move_in_closure(bridges.closure(parents), "appliances", "tech")
    assert new == bridges.closure(moved)
    # 6 items move (appliances and its 5 categories); they lose 3 ancestors outside the
    # moved part (kitchen, home, all) and gain 2 (tech, all): 6 x 3 out, 6 x 2 in
    assert (deleted, inserted) == (18, 12)


def test_flattened_levels_fill_a_missing_level_from_above():
    assert bridges.levels_of(["all", "home", "kitchen", "appliances", "small_appliances"]) == (
        "home",
        "kitchen",
        "appliances",
    )
    assert bridges.levels_of(["all", "home", "kitchen", "housewares"]) == (
        "home",
        "kitchen",
        "kitchen",
    )
    assert bridges.levels_of(["all", "business", "auto"]) == ("business",) * 3


# --- the module's SQL ------------------------------------------------------------------------


def test_the_module_deletes_only_its_own_tables():
    assert not set(bridges.TABLES) & set(build.TABLES)
    assert "key_map" not in bridges.STEP_START
    for table in build.TABLES:
        assert f"star.{table}" not in bridges.STEP_START


def test_discount_keys_come_from_the_key_map_and_special_keys_differ():
    step = dict(bridges.STEPS)["dim_discount: key map"]
    assert step == keys.register_sql(bridges.DISCOUNT)
    assert "INSERT INTO star.key_map" in step and "nextval" not in step
    assert bridges.NO_CODE < 0 and bridges.NO_CODE not in (keys.UNKNOWN, keys.NOT_YET)


def test_the_three_hierarchy_queries_take_the_same_parameter():
    for sql in (bridges.UNDER_LEVELS, bridges.UNDER_WALK, bridges.UNDER_CLOSURE):
        assert "%(top)s" in sql and "sum(f.price)" in sql
    assert "WITH RECURSIVE" in bridges.UNDER_WALK
    assert "category_closure" in bridges.UNDER_CLOSURE


# --- the made-up discount codes --------------------------------------------------------------


def test_codes_are_valid_only_in_their_window_and_welcome_only_first():
    first = discounts.Order("a", date(2017, 11, 24), True)
    later = discounts.Order("b", date(2017, 11, 24), False)
    summer = discounts.Order("c", date(2017, 7, 1), False)
    first_codes = {c.code for c in discounts.valid_codes(first)}
    assert "BLACKFRIDAY17" in first_codes and "WELCOME10" in first_codes
    assert "WELCOME10" not in {c.code for c in discounts.valid_codes(later)}
    assert not any(c.seasonal for c in discounts.valid_codes(summer))


def test_the_made_up_uses_are_always_the_same_and_never_repeat_a_code():
    # 2,000 made-up orders on the 40 days from 1 November 2017 (Black Friday week inside)
    days = [date(2017, 11, 1) + timedelta(days=i % 40) for i in range(2000)]
    orders = [discounts.Order(f"order-{i:05d}", day, i % 3 == 0) for i, day in enumerate(days)]
    one, two = discounts.generate(orders), discounts.generate(orders)
    assert one == two and one  # same seed, same orders: same uses
    assert len(one) == len(set(one))  # a code at most once per order
    assert discounts.generate(orders, seed=1) != one


# --- with the database -----------------------------------------------------------------------


def shop_connection():
    """Connect to the shop's database, or skip the test if it cannot be reached."""
    psycopg = pytest.importorskip("psycopg")
    from orbit.data.shop_db import connect

    try:
        return connect(connect_timeout=2)
    except (psycopg.OperationalError, SystemExit) as error:  # SystemExit: no password in .env
        pytest.skip(f"no shop database: {error}")


def test_bridges_on_the_shop():
    conn = shop_connection()
    try:
        # psycopg starts a transaction at the first command; nothing is committed.
        if conn.execute("SELECT to_regclass('category_tree')").fetchone()[0] is None:
            conn.execute(TREE_SQL.read_text())
        orders = [discounts.Order(*r) for r in conn.execute(discounts.READ_ORDERS).fetchall()]
        discounts.write(conn, discounts.generate(orders))
        build.build(conn)
        keys.apply(conn)
        counts = bridges.apply(conn)  # also runs every check of the module
        home = {
            name: conn.execute(sql, {"top": "home"}).fetchone()[0]
            for name, sql in (
                ("levels", bridges.UNDER_LEVELS),
                ("walk", bridges.UNDER_WALK),
                ("closure", bridges.UNDER_CLOSURE),
            )
        }
        naive, weighted = conn.execute(
            "SELECT sum(f.price), sum(f.price * b.weighting_factor)"
            " FROM star.fact_order_items AS f"
            " JOIN star.bridge_order_discount AS b ON b.order_id = f.order_id"
        ).fetchone()
        special = conn.execute(
            "SELECT array_agg(discount_key ORDER BY discount_key) FROM star.dim_discount"
            " WHERE discount_key < 0"
        ).fetchone()[0]
        bridges.apply(conn)  # a second run in the same transaction: the same tables
        again = {t: conn.execute(f"SELECT count(*) FROM star.{t}").fetchone()[0] for t in counts}
    finally:
        conn.rollback()
        conn.close()
    assert len(orders) == 98666
    assert counts["dim_discount"] == len(discounts.CODES) + 2  # + unknown and "no code"
    assert counts["category_closure"] == 355
    assert counts["category_levels"] == 74
    assert set(home.values()) == {Decimal("4197974.71")}
    assert weighted == Decimal("13591643.70")
    assert naive > weighted  # the plain join counts orders with several codes again
    assert special == [bridges.NO_CODE, keys.UNKNOWN]
    assert again == counts
