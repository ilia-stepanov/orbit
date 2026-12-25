"""Tests for the lab of iteration 016 (indexes and query plans). They need no database.

They check the small functions that read a query plan, with plans written by hand in the shape
that PostgreSQL's EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) gives, and the cost formula:
    walk()           goes through every node of a plan tree
    shape()          writes the node types from top to bottom
    facts()          pulls rows, pages and time out of one result
    seq_scan_cost()  the planner's cost of reading a whole table
"""

import sys
from pathlib import Path

LAB = Path(__file__).parent.parent / "labs" / "016-indexes-and-query-plans"
sys.path.insert(0, str(LAB))  # so that "import plans" finds the lab's file

# This import must come after the line above.
import plans

# A parallel plan before the index, as our server printed it (numbers shortened to the ones
# the functions read). Per-node numbers are averages per loop: 3 loops = 3 processes.
BEFORE = {
    "Plan": {
        "Node Type": "Aggregate",
        "Shared Hit Blocks": 3367,
        "Shared Read Blocks": 5280,
        "Plans": [
            {
                "Node Type": "Gather",
                "Plans": [
                    {
                        "Node Type": "Aggregate",
                        "Plans": [
                            {
                                "Node Type": "Seq Scan",
                                "Parallel Aware": True,
                                "Relation Name": "geolocation",
                                "Plan Rows": 32,
                                "Actual Rows": 8.67,
                                "Actual Loops": 3,
                                "Rows Removed by Filter": 333379,
                            }
                        ],
                    }
                ],
            }
        ],
    },
    "Execution Time": 32.9,
}

# The same query through the covering index: one process, no table pages.
AFTER = {
    "Plan": {
        "Node Type": "Aggregate",
        "Shared Hit Blocks": 4,
        "Plans": [
            {
                "Node Type": "Index Only Scan",
                "Index Name": "lab016_geo_zip_cover",
                "Relation Name": "geolocation",
                "Plan Rows": 76,
                "Actual Rows": 26.0,
                "Actual Loops": 1,
                "Heap Fetches": 0,
            }
        ],
    },
    "Execution Time": 0.032,
}


def test_walk_visits_every_node_top_first():
    kinds = [node["Node Type"] for node in plans.walk(BEFORE["Plan"])]
    assert kinds == ["Aggregate", "Gather", "Aggregate", "Seq Scan"]


def test_shape_skips_gather_and_names_parallel_and_index():
    assert plans.shape(BEFORE["Plan"]) == "Aggregate > Parallel Seq Scan"
    assert plans.shape(AFTER["Plan"]) == "Aggregate > Index Only Scan (lab016_geo_zip_cover)"


def test_facts_of_a_parallel_scan_multiply_by_the_loops():
    f = plans.facts(BEFORE)
    assert f["rows"] == 26  # 8.67 rows per process x 3 processes
    assert f["removed"] == 1_000_137  # 333,379 x 3: every other row of the table
    assert f["pages"] == 8647  # hit + read: the whole table
    assert f["processes"] == 3
    assert f["estimated"] == 32  # the planner's estimate is per process


def test_facts_of_an_index_only_scan():
    f = plans.facts(AFTER)
    assert (f["rows"], f["removed"], f["pages"], f["heap"]) == (26, 0, 4, 0)
    assert f["ms"] == 0.032


def test_seq_scan_cost_matches_what_the_planner_printed():
    # 8,647 pages and 1,000,163 rows with the default settings: the planner printed 21,149.04.
    cost = plans.seq_scan_cost(8647, 1_000_163, 1.0, 0.01, 0.0025)
    assert round(cost, 2) == 21149.04


def test_every_lab_index_is_named_lab016_so_cleaning_up_finds_it():
    for name, sql in plans.INDEXES.items():
        assert name.startswith("lab016_")
        assert sql.startswith(f"CREATE INDEX {name} ON geolocation ")


def test_drop_lab_indexes_drops_each_one_if_it_exists():
    class FakeConnection:
        """Records the SQL it is given instead of sending it to a database."""

        def __init__(self):
            self.sent = []

        def execute(self, sql, params=()):
            self.sent.append(sql)

    conn = FakeConnection()
    plans.drop_lab_indexes(conn)
    assert conn.sent == [f"DROP INDEX IF EXISTS {name}" for name in plans.INDEXES]
