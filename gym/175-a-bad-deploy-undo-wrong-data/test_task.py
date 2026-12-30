"""Tests for the drill "a bad deploy: undo wrong data". They say when your lines in task.py are right.

Run:  uv run pytest gym/175-a-bad-deploy-undo-wrong-data
      (add -k descendants, -k orphans, -k rollback, -k swap or -k audit to run one group)

What the tests check:
    1. descendants() (gap 1): a small graph shaped like the drill's (a broken model, two
       reports built from it, their tests and the dashboards that read them), a node reached
       by two paths (listed once), nearest first, a node with no children, and 300 random
       graphs compared with a slow and clearly right answer.
    2. blast_radius() (ready, but it needs gap 1): the drill's models, tests and exposures.
    3. orphans() (gap 2): the drill's rollback, and nothing left when nothing is extra.
    4. pick_rollback() (gap 3): the newest release before the bad one, skipping a release
       made past CI and releases made after the bad one; None when there is none.
    5. swap_sql() (gap 4): the example of the docstring, and a pretend catalog of schema names
       on which the statements are run: no rename may land on a name that exists, and at the
       end every staged schema has the live name and every old live one the previous name.
    6. publish() (ready): every statement runs inside one transaction.
    7. write_audit_publish() (gap 5): a failed write is never audited or published, a failed
       audit is never published, and the staged version is discarded whenever it is not
       published.

Words used below:
    pytest       the tool that finds the functions whose names start with test_ and runs them;
                 a test fails when one of its assert lines is false
    assert       "this must be true": assert 2 + 2 == 4 passes, assert 2 + 2 == 5 fails
    fake         a small stand-in for the real thing (here for a database connection) that
                 only records what was asked of it, so the tests need no database
    seed         the starting number of a random number generator: the same seed gives the same
                 "random" graphs on every run, so a failure can be repeated
"""

import random
from contextlib import contextmanager

import task

P = "orbit_warehouse"

# A manifest shaped like dbt's, with only the parts the drill reads: the graph of the drill's
# bad release (the report base with the wrong join, two reports, their tests, two dashboards).
MANIFEST = {
    "child_map": {
        f"model.{P}.dim_order_profile": [
            f"model.{P}.fact_order_items",
            f"model.{P}.rpt_item_revenue",
        ],
        f"model.{P}.fact_order_items": [f"test.{P}.star_reconciles_with_the_shop"],
        f"model.{P}.rpt_item_revenue": [
            f"model.{P}.rpt_revenue_by_month",
            f"model.{P}.rpt_revenue_by_seller_state",
        ],
        f"model.{P}.rpt_revenue_by_month": [
            f"test.{P}.not_null_rpt_revenue_by_month_revenue",
            f"exposure.{P}.board_pack",
        ],
        f"model.{P}.rpt_revenue_by_seller_state": [
            f"test.{P}.not_null_rpt_revenue_by_seller_state_revenue",
            f"exposure.{P}.sellers_dashboard",
        ],
        f"test.{P}.star_reconciles_with_the_shop": [],
        f"test.{P}.not_null_rpt_revenue_by_month_revenue": [],
        f"test.{P}.not_null_rpt_revenue_by_seller_state_revenue": [],
        f"exposure.{P}.board_pack": [],
        f"exposure.{P}.sellers_dashboard": [],
    },
    "nodes": {
        f"model.{P}.dim_order_profile": {"name": "dim_order_profile"},
        f"model.{P}.fact_order_items": {"name": "fact_order_items"},
        f"model.{P}.rpt_item_revenue": {"name": "rpt_item_revenue"},
        f"model.{P}.rpt_revenue_by_month": {"name": "rpt_revenue_by_month"},
        f"model.{P}.rpt_revenue_by_seller_state": {"name": "rpt_revenue_by_seller_state"},
        f"test.{P}.star_reconciles_with_the_shop": {"name": "star_reconciles_with_the_shop"},
        f"test.{P}.not_null_rpt_revenue_by_month_revenue": {
            "name": "not_null_rpt_revenue_by_month_revenue"
        },
        f"test.{P}.not_null_rpt_revenue_by_seller_state_revenue": {
            "name": "not_null_rpt_revenue_by_seller_state_revenue"
        },
    },
    "exposures": {
        f"exposure.{P}.board_pack": {"name": "board_pack", "owner": {"name": "Sam"}},
        f"exposure.{P}.sellers_dashboard": {
            "name": "sellers_dashboard",
            "owner": {"name": "Priya"},
        },
    },
}

# --- 1. descendants (gap 1) -----------------------------------------------------------------------


def test_descendants_of_the_example_in_the_docstring():
    assert task.descendants({"a": ["b", "c"], "b": ["d"], "c": ["d"]}, "a") == ["b", "c", "d"]


def test_descendants_of_the_report_base():
    found = task.descendants(MANIFEST["child_map"], f"model.{P}.rpt_item_revenue")
    assert set(found) == {
        f"model.{P}.rpt_revenue_by_month",
        f"model.{P}.rpt_revenue_by_seller_state",
        f"test.{P}.not_null_rpt_revenue_by_month_revenue",
        f"exposure.{P}.board_pack",
        f"test.{P}.not_null_rpt_revenue_by_seller_state_revenue",
        f"exposure.{P}.sellers_dashboard",
    }
    # Nearest first: the two reports (one step away) come before their tests and readers.
    assert set(found[:2]) == {
        f"model.{P}.rpt_revenue_by_month",
        f"model.{P}.rpt_revenue_by_seller_state",
    }


def test_descendants_lists_each_node_once_and_never_the_start():
    found = task.descendants(MANIFEST["child_map"], f"model.{P}.dim_order_profile")
    assert len(found) == len(set(found)) == 9
    assert f"model.{P}.dim_order_profile" not in found


def test_descendants_of_a_leaf_or_an_unknown_node_is_empty():
    assert task.descendants(MANIFEST["child_map"], f"exposure.{P}.board_pack") == []
    assert task.descendants({"a": ["b"]}, "b") == []  # b has no entry at all


def slow_descendants(child_map, start):
    """A slow and clearly right answer: grow the set until nothing new is reachable."""
    reach = set(child_map.get(start, []))
    while True:
        bigger = reach | {c for n in reach for c in child_map.get(n, [])}
        if bigger == reach:
            return reach - {start}
        reach = bigger


def test_descendants_of_random_graphs():
    rng = random.Random(175)
    for _ in range(300):
        n = rng.randint(1, 30)
        # Arrows only from a smaller number to a bigger one: a graph without cycles, as dbt's.
        child_map = {
            str(i): [str(j) for j in range(i + 1, n) if rng.random() < 0.15] for i in range(n)
        }
        start = str(rng.randrange(n))
        found = task.descendants(child_map, start)
        assert len(found) == len(set(found))
        assert set(found) == slow_descendants(child_map, start)


# --- 2. blast_radius (ready, uses gap 1) ----------------------------------------------------------


def test_blast_radius_of_the_report_base():
    radius = task.blast_radius(MANIFEST, f"model.{P}.rpt_item_revenue")
    assert sorted(radius["models"]) == ["rpt_revenue_by_month", "rpt_revenue_by_seller_state"]
    assert len(radius["tests"]) == 2
    assert sorted(radius["exposures"]) == ["board_pack (Sam)", "sellers_dashboard (Priya)"]


# --- 3. orphans (gap 2) ---------------------------------------------------------------------------


def test_orphans_after_the_rollback():
    built = {("analytics", "dim_seller"), ("analytics", "fact_order_items")}
    existing = built | {
        ("analytics", "rpt_revenue_by_month"),
        ("analytics", "rpt_revenue_by_seller_state"),
    }
    assert task.orphans(built, existing) == {
        ("analytics", "rpt_revenue_by_month"),
        ("analytics", "rpt_revenue_by_seller_state"),
    }


def test_no_orphans_when_nothing_is_extra():
    built = {("analytics", "dim_seller"), ("analytics", "fact_order_items")}
    assert (
        task.orphans(built, {("analytics", "dim_seller")}) == set()
    )  # a missing table is no orphan
    assert task.orphans(built, built) == set()


# --- 4. pick_rollback (gap 3) ---------------------------------------------------------------------

RELEASES = [
    {"release": "a1", "deployed_at": "2026-12-28T04:00:00+00:00", "ci_check": "passed"},
    {"release": "bad", "deployed_at": "2026-12-30T09:23:30+00:00", "ci_check": "passed"},
    {"release": "b2", "deployed_at": "2026-12-29T04:00:00+00:00", "ci_check": "passed"},
    {"release": "hotfix", "deployed_at": "2026-12-29T23:10:00+00:00", "ci_check": "skipped"},
    {"release": "later", "deployed_at": "2026-12-30T10:00:00+00:00", "ci_check": "passed"},
]


def test_pick_rollback_takes_the_newest_checked_release_before_the_bad_one():
    # b2 is newer than a1; hotfix is newer still but was released past CI; later came after.
    assert task.pick_rollback(RELEASES, "bad") == "b2"


def test_pick_rollback_when_nothing_came_before():
    assert task.pick_rollback(RELEASES, "a1") is None


def test_pick_rollback_does_not_depend_on_the_order_of_the_list():
    assert task.pick_rollback(list(reversed(RELEASES)), "bad") == "b2"
    assert task.pick_rollback(RELEASES, "later") == "bad"


# --- 5. swap_sql (gap 4) --------------------------------------------------------------------------

SUFFIXES = ("", "_staging", "_intermediate")


def test_swap_sql_of_the_example_in_the_docstring():
    assert task.swap_sql("a", "a_next", "a_prev", ("",)) == [
        "ALTER SCHEMA a RENAME TO a_prev",
        "ALTER SCHEMA a_next RENAME TO a",
    ]


def run_on_catalog(statements, catalog):
    """Run ALTER SCHEMA ... RENAME TO ... on a pretend catalog {schema name: what it holds}.
    A rename of a missing schema, or onto a name that exists, fails as in PostgreSQL."""
    for statement in statements:
        words = statement.split()
        assert words[:2] == ["ALTER", "SCHEMA"] and words[3:5] == ["RENAME", "TO"], statement
        old, new = words[2], words[5]
        assert old in catalog, f'schema "{old}" does not exist ({statement})'
        assert new not in catalog, f'schema "{new}" already exists ({statement})'
        catalog[new] = catalog.pop(old)
    return catalog


def test_swap_sql_publishes_every_schema_and_keeps_the_old_ones():
    catalog = {f"analytics{s}": f"old{s}" for s in SUFFIXES}
    catalog |= {f"analytics_next{s}": f"new{s}" for s in SUFFIXES}
    statements = task.swap_sql("analytics", "analytics_next", "analytics_prev", SUFFIXES)
    assert len(statements) == 6
    after = run_on_catalog(statements, catalog)
    assert after == {f"analytics{s}": f"new{s}" for s in SUFFIXES} | {
        f"analytics_prev{s}": f"old{s}" for s in SUFFIXES
    }


def test_swap_sql_twice_is_a_rollback():
    # Swapping the previous version back in with the same function puts the old tables back.
    catalog = {"live": "new", "prev": "old"}
    after = run_on_catalog(task.swap_sql("live", "prev", "tmp", ("",)), catalog)
    assert after == {"live": "old", "tmp": "new"}


# --- 6. publish (ready, uses gap 4) ---------------------------------------------------------------


class FakeConnection:
    """Records each statement, and whether it ran inside a transaction."""

    def __init__(self):
        self.statements = []
        self.depth = 0  # how many transactions are open now
        self.transactions = 0

    @contextmanager
    def transaction(self):
        self.depth += 1
        self.transactions += 1
        try:
            yield self
        finally:
            self.depth -= 1

    def execute(self, sql):
        self.statements.append((sql, self.depth))


def test_publish_runs_every_rename_in_one_transaction():
    conn = FakeConnection()
    task.publish(conn, "analytics", "analytics_next", "analytics_prev", SUFFIXES)
    assert conn.transactions == 1
    assert len(conn.statements) == 6
    assert all(depth == 1 for _, depth in conn.statements)


# --- 7. write_audit_publish (gap 5) ---------------------------------------------------------------


def run_wap(write_ok, audit_ok):
    """Run write_audit_publish with fakes that record what was called. Out: (result, calls)."""
    calls = []

    def step(name, ok=True):
        def fn():
            calls.append(name)
            return ok

        return fn

    result = task.write_audit_publish(
        step("write", write_ok), step("audit", audit_ok), step("publish"), step("discard")
    )
    return result, calls


def test_audit_passes_then_publish():
    assert run_wap(True, True) == (True, ["write", "audit", "publish"])


def test_audit_fails_then_readers_keep_the_old_version():
    assert run_wap(True, False) == (False, ["write", "audit", "discard"])


def test_write_fails_then_no_audit_and_no_publish():
    assert run_wap(False, True) == (False, ["write", "discard"])
