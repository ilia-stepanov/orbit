"""Tests of the lab's tool versions and scoring: no model, no graphics card.

Run: uv run pytest labs/160-tools-the-model-uses-correctly/test_lab.py
orbit_tools.py reads the list of categories from the database when it is imported, so the
tests are skipped when PostgreSQL cannot be reached.
"""

import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
try:
    import measure
    import orbit_tools
except Exception as error:  # noqa: BLE001  (no database: skip, do not fail)
    pytest.skip(f"the database is not reachable: {error}", allow_module_level=True)


def test_all_poor_and_all_good_versions():
    poor = {tool.name: tool for tool in orbit_tools.build_tools(set())}
    good = {tool.name: tool for tool in orbit_tools.build_tools(set(orbit_tools.FACTORS))}
    assert set(poor) == {"search", "get_order", "order_info", "calc", "stats", "count", "sales"}
    assert set(good) == set(orbit_tools.REAL_NAMES)
    # The poor version: vague names, extra knobs, no required list, no enum.
    assert "required" not in poor["stats"].parameters
    assert {"period", "region", "group_by", "format"} == set(poor["stats"].parameters["properties"])
    assert "enum" not in poor["stats"].parameters["properties"]["region"]
    # The good version: real names, required list, enum of the 27 states.
    rate = good["late_delivery_rate"].parameters
    assert rate["required"] == ["month"]
    assert len(rate["properties"]["state"]["enum"]) == 27


def test_one_factor_alone():
    only_enums = {tool.name: tool for tool in orbit_tools.build_tools({"enums"})}
    status = only_enums["count"].parameters["properties"]["kind"]
    assert "canceled" in status["enum"] and status["description"] == "status"


def test_a_poor_tool_runs_the_real_function_with_renamed_arguments():
    calc = {tool.name: tool for tool in orbit_tools.build_tools(set())}["calc"]
    assert calc.function(a="2018-03-01", b="2018-08-15", unit="days") == 167


def test_scoring_exact_arguments():
    tools = {tool.name: tool for tool in orbit_tools.build_tools(set())}
    wanted = [("count_orders", {"month": "2018-01", "status": "canceled"})]
    right = [("count", json.dumps({"period": "2018-01", "kind": "canceled"}))]
    british = [("count", json.dumps({"period": "2018-01", "kind": "cancelled"}))]
    words = [("count", json.dumps({"period": "January 2018", "kind": "canceled"}))]
    assert measure.score(right, wanted, tools) == (True, True)
    assert measure.score(british, wanted, tools) == (True, False)
    assert measure.score(words, wanted, tools) == (True, False)
    assert measure.score([], wanted, tools) == (False, False)


def test_scoring_no_call_and_parallel_calls():
    tools = {tool.name: tool for tool in orbit_tools.build_tools(set(orbit_tools.FACTORS))}
    assert measure.score([], [], tools) == (True, True)  # no tool needed, none called
    one, two = "0" * 32, "f" * 32
    wanted = [("order_status", {"order_id": one}), ("order_status", {"order_id": two})]
    calls = [("order_status", json.dumps({"order_id": two})),
             ("order_status", json.dumps({"order_id": one}))]  # fmt: skip
    assert measure.score(calls, wanted, tools) == (True, True)  # any order
    assert measure.score(calls[:1], wanted, tools) == (False, False)


def test_facts():
    assert measure.has_facts("It was 13.1% in March.", [["13.1"]])
    assert not measure.has_facts("About 13%.", [["13.1"]])
