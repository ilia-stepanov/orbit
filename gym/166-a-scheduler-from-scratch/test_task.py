"""Tests for "a scheduler from scratch". They say when your lines in task.py are right.

Run:  uv run pytest gym/166-a-scheduler-from-scratch
      (add -k order, -k cycle or -k run to run one group)

What the tests check:
    1. topological_order() (gap 1): the nightly job's order; every order is valid (each task
       after the tasks it needs); on 200 random DAGs the order is exactly the one of
       graphlib.TopologicalSorter, the reference in Python's standard library.
    2. find_cycle() (gap 2): None on DAGs, including a "diamond" (two arrows into one task);
       a self-loop; the nightly job with "orders needs report"; on 100 random graphs with a
       cycle, exactly the cycle that graphlib reports; LeetCode's 'Course Schedule'.
    3. run() (gap 3): a failed task marks everything downstream as upstream_failed and nothing
       of it runs; tasks that do not depend on it still run.

Words used below:
    pytest       the tool that finds the functions whose names start with test_ and runs them;
                 a test fails when one of its assert lines is false
    graphlib     Python's standard module for topological sorting: TopologicalSorter(deps)
                 takes the same {task: [tasks it needs]} and static_order() gives an order
    seed         the start of the random numbers: the same graphs on every run
"""

import graphlib
import random

import pytest
import task


def random_dag(seed, cyclic=False):
    """A random graph of 2 to 30 tasks; arrows go forward in a hidden order (no cycle).

    With cyclic=True, a path from one task to another plus the arrow back closes a cycle.
    """
    rng = random.Random(seed)
    n = rng.randint(2, 30)
    hidden = [f"t{i}" for i in range(n)]
    rng.shuffle(hidden)
    deps = {name: [] for name in rng.sample(hidden, n)}  # keys written in a random order
    for later in range(n):
        for earlier in range(later):
            if rng.random() < 0.15:
                deps[hidden[later]].append(hidden[earlier])
    if cyclic:
        first, last = sorted(rng.sample(range(n), 2))
        deps[hidden[last]].append(hidden[first])
        deps[hidden[first]].append(hidden[last])
    return deps


def valid(deps, order):
    """Every task once, and each after all the tasks it needs."""
    tasks, parents, _ = task.build_graph(deps)
    if sorted(order) != sorted(tasks):
        return False
    position = {name: i for i, name in enumerate(order)}
    return all(position[need] < position[name] for name in tasks for need in parents[name])


# --- 1. The order (gap 1) ----------------------------------------------------------------------


def test_order_nightly():
    assert task.topological_order(task.NIGHTLY) == [
        "pickup",
        "rides",
        "expect",
        "orders",
        "check",
        "report",
    ]


def test_order_small():
    assert task.topological_order({"b": ["a"]}) == ["a", "b"]
    assert task.topological_order({"a": []}) == ["a"]
    assert task.topological_order({}) == []
    diamond = {"d": ["b", "c"], "b": ["a"], "c": ["a"]}
    assert task.topological_order(diamond) == ["a", "b", "c", "d"]


@pytest.mark.parametrize("seed", range(200))
def test_order_like_graphlib(seed):
    deps = random_dag(seed)
    ours = task.topological_order(deps)
    assert valid(deps, ours)
    assert ours == list(graphlib.TopologicalSorter(deps).static_order())


# --- 2. Cycles (gap 2) -------------------------------------------------------------------------


def test_cycle_none_on_dags():
    assert task.find_cycle(task.NIGHTLY) is None
    assert task.find_cycle({"d": ["b", "c"], "b": ["a"], "c": ["a"]}) is None  # a diamond


def test_cycle_small():
    assert task.find_cycle({"a": ["a"]}) == ["a", "a"]
    assert task.find_cycle({"a": ["b"], "b": ["a"]}) == ["a", "b", "a"]
    broken = {**task.NIGHTLY, "orders": ["expect", "report"]}
    assert task.find_cycle(broken) == ["orders", "check", "report", "orders"]
    with pytest.raises(task.CycleError):
        task.topological_order(broken)


@pytest.mark.parametrize("seed", range(100))
def test_cycle_like_graphlib(seed):
    deps = random_dag(1000 + seed, cyclic=True)
    with pytest.raises(graphlib.CycleError) as theirs:
        list(graphlib.TopologicalSorter(deps).static_order())
    assert task.find_cycle(deps) == theirs.value.args[1]


def test_cycle_course_schedule():
    # LeetCode 207: [a, b] means "to take course a you must first take course b".
    def can_finish(n, prerequisites):
        deps = {course: [] for course in range(n)}
        for course, before in prerequisites:
            deps[course].append(before)
        return task.find_cycle(deps) is None

    assert can_finish(2, [[1, 0]])
    assert not can_finish(2, [[1, 0], [0, 1]])
    assert not can_finish(4, [[1, 0], [2, 1], [3, 2], [1, 3]])


# --- 3. Running (gap 3) ------------------------------------------------------------------------


def actions_that(fail=()):
    """Actions that write down the order they ran in; the tasks in `fail` raise."""
    log = []

    def make(name):
        def action():
            log.append(name)
            if name in fail:
                raise RuntimeError(f"{name} broke")

        return action

    return log, {name: make(name) for name in task.NIGHTLY}


def test_run_good_night():
    log, actions = actions_that()
    status, ran = task.run(task.NIGHTLY, actions)
    assert set(status.values()) == {task.SUCCESS}
    assert log == ran == ["pickup", "rides", "expect", "orders", "check", "report"]


def test_run_missing_file():
    log, actions = actions_that(fail={"expect"})
    status, ran = task.run(task.NIGHTLY, actions)
    assert status == {
        "pickup": "success",
        "expect": "failed",
        "orders": "upstream_failed",
        "rides": "success",
        "check": "upstream_failed",
        "report": "upstream_failed",
    }
    assert log == ran == ["pickup", "rides", "expect"]


def test_run_broken_rides():
    log, actions = actions_that(fail={"rides"})
    status, _ = task.run(task.NIGHTLY, actions)
    assert status["rides"] == "failed"
    assert status["report"] == "success"  # the report does not need the rides
    assert sorted(log) == sorted(task.NIGHTLY)


def test_run_refuses_a_cycle():
    log, actions = actions_that()
    with pytest.raises(task.CycleError):
        task.run({**task.NIGHTLY, "pickup": ["report"]}, actions)
    assert log == []  # nothing ran
