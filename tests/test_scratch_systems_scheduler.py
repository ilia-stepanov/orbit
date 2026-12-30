"""Tests of scratch.systems.scheduler against the references: graphlib and Airflow.

Run:  uv run pytest tests/test_scratch_systems_scheduler.py

What the tests check:
    1. Against graphlib.TopologicalSorter (Python's standard library): on Orbit's nightly DAG
       and on 300 random DAGs, our order is EXACTLY graphlib's static_order(), our layers are
       exactly the groups its get_ready() hands out, and on random graphs with a cycle both
       refuse, with the same cycle.
    2. Against Airflow (apache-airflow, the scheduler of the next pages): the same DAGs built
       as Airflow DAGs of EmptyOperator tasks; Airflow's own order is valid by our rules and
       ours by its arrows, and Airflow's check_cycle() finds a cycle exactly when we do.
       Skipped if Airflow is not installed. Nothing of Airflow is started: only its classes
       are imported.
    3. run(): every task once, in a valid order; a failure marks everything downstream as
       upstream_failed and lets the other tasks run; a cycle or a missing action stops it before
       anything runs; two workers really run two tasks at the same time.
    4. The edge cases: an empty graph, a self-loop, repeated arrows, a task named only as
       needed, a chain of 100,000 tasks (no recursion limit).

Words used below:
    DAG           directed acyclic graph: tasks joined by one-way arrows with no loop
    static_order  graphlib's call that returns one valid order of all the nodes
    get_ready     graphlib's call that returns the nodes whose parents are all done
    EmptyOperator an Airflow task that does nothing; enough to give Airflow the arrows
    seed          the start of the random numbers, so every run builds the same graphs
"""

import graphlib
import itertools
import os
import random
import threading
from pathlib import Path

import pytest

from scratch.systems.scheduler import (
    FAILED,
    NIGHTLY,
    SUCCESS,
    UPSTREAM_FAILED,
    CycleError,
    build_graph,
    descendants,
    find_cycle,
    is_valid_order,
    layers,
    run,
    topological_order,
)

# --- Random graphs ---------------------------------------------------------------------------


def random_dag(rng: random.Random, n: int, p: float) -> dict[str, list[str]]:
    """A random DAG of n tasks: arrows only from earlier to later tasks of a hidden order.

    Each pair gets an arrow with chance p. The keys are shuffled, so that the order in which
    the tasks are written is not the hidden order.
    """
    names = [f"t{i}" for i in range(n)]
    hidden = names[:]
    rng.shuffle(hidden)  # the hidden order: arrows only go forward in it
    deps = {name: [] for name in names}
    for later in range(n):
        for earlier in range(later):
            if rng.random() < p:
                deps[hidden[later]].append(hidden[earlier])
    keys = list(deps)
    rng.shuffle(keys)
    return {key: deps[key] for key in keys}


def random_cyclic(rng: random.Random, n: int, p: float) -> dict[str, list[str]]:
    """A random DAG plus one arrow back along a path, which closes a cycle."""
    deps = random_dag(rng, n, p)
    order = topological_order(deps)
    first, last = sorted(rng.sample(range(n), 2))
    # Make sure a path goes from order[first] to order[last], then add the arrow back.
    deps[order[last]].append(order[first])
    deps[order[first]].append(order[last])
    return deps


def graphlib_layers(deps):
    """The groups that graphlib hands out: get_ready(), mark them done, repeat."""
    sorter = graphlib.TopologicalSorter(deps)
    sorter.prepare()
    groups = []
    while sorter.is_active():
        group = list(sorter.get_ready())
        groups.append(group)
        sorter.done(*group)
    return groups


DAGS = [
    random_dag(random.Random(seed), n=random.Random(seed).randint(1, 40), p=0.15)
    for seed in range(300)
]
CYCLIC = [
    random_cyclic(random.Random(1000 + seed), n=random.Random(seed).randint(2, 30), p=0.1)
    for seed in range(100)
]

# --- 1. Against graphlib ---------------------------------------------------------------------


def test_nightly_order_and_layers():
    assert topological_order(NIGHTLY) == ["pickup", "rides", "expect", "orders", "check", "report"]
    assert layers(NIGHTLY) == [["pickup", "rides"], ["expect"], ["orders"], ["check"], ["report"]]
    assert topological_order(NIGHTLY) == list(graphlib.TopologicalSorter(NIGHTLY).static_order())


@pytest.mark.parametrize("index", range(len(DAGS)))
def test_order_equals_graphlib(index):
    deps = DAGS[index]
    ours = topological_order(deps)
    assert is_valid_order(deps, ours)
    assert ours == list(graphlib.TopologicalSorter(deps).static_order())
    assert layers(deps) == graphlib_layers(deps)
    assert find_cycle(deps) is None


@pytest.mark.parametrize("index", range(len(CYCLIC)))
def test_cycles_like_graphlib(index):
    deps = CYCLIC[index]
    with pytest.raises(graphlib.CycleError) as theirs:
        list(graphlib.TopologicalSorter(deps).static_order())
    with pytest.raises(CycleError) as ours:
        topological_order(deps)
    with pytest.raises(CycleError):
        layers(deps)
    cycle = ours.value.cycle
    # A real cycle: it closes, and each task is needed by the next one.
    assert cycle[0] == cycle[-1] and len(cycle) >= 2
    _, parents, _ = build_graph(deps)
    assert all(a in parents[b] for a, b in itertools.pairwise(cycle))
    # The same walk as graphlib's, so the same cycle.
    assert cycle == theirs.value.args[1]
    assert find_cycle(deps) == cycle


def test_course_schedule():
    # LeetCode 207 'Course Schedule': [a, b] means "to take course a, first take course b".
    def can_finish(n, prerequisites):
        deps = {course: [] for course in range(n)}
        for course, before in prerequisites:
            deps[course].append(before)
        return find_cycle(deps) is None

    assert can_finish(2, [[1, 0]]) is True
    assert can_finish(2, [[1, 0], [0, 1]]) is False
    assert topological_order({1: [0], 0: []}) == [0, 1]


# --- 2. Against Airflow ----------------------------------------------------------------------


@pytest.fixture(scope="module")
def airflow_dag():
    """A function that builds an Airflow DAG of EmptyOperator tasks from our deps."""
    # Importing Airflow creates a logs/ folder in AIRFLOW_HOME (by default ~/airflow). Point it
    # at the project's git-ignored data/airflow, the owner's Airflow folder, unless it is set.
    os.environ.setdefault(
        "AIRFLOW_HOME", str(Path(__file__).resolve().parents[1] / "data" / "airflow")
    )
    pytest.importorskip("airflow")
    from airflow.providers.standard.operators.empty import EmptyOperator
    from airflow.sdk import DAG

    def build(deps, dag_id="test_scheduler"):
        tasks, parents, _ = build_graph(deps)
        with DAG(dag_id, schedule=None) as dag:
            ops = {task: EmptyOperator(task_id=str(task)) for task in tasks}
            for task in tasks:
                for need in parents[task]:
                    ops[need] >> ops[task]  # Airflow's arrow: need runs before task
        return dag

    return build


def test_airflow_nightly(airflow_dag):
    dag = airflow_dag(NIGHTLY)
    theirs = [task.task_id for task in dag.task_group.topological_sort()]
    assert is_valid_order(NIGHTLY, theirs)
    assert sorted(task.task_id for task in dag.roots) == ["pickup", "rides"]
    assert sorted(task.task_id for task in dag.leaves) == ["report", "rides"]
    dag.check_cycle()  # no cycle: no exception


@pytest.mark.parametrize("index", range(0, len(DAGS), 10))
def test_airflow_same_valid_orders(airflow_dag, index):
    deps = DAGS[index]
    dag = airflow_dag(deps)
    theirs = [task.task_id for task in dag.task_group.topological_sort()]
    assert is_valid_order(deps, theirs)
    ours = topological_order(deps)
    # Ours respects Airflow's arrows: every upstream task of each task comes before it.
    position = {task: i for i, task in enumerate(ours)}
    for task in dag.tasks:
        assert all(position[up] < position[task.task_id] for up in task.upstream_task_ids)
    dag.check_cycle()


@pytest.mark.parametrize("index", range(0, len(CYCLIC), 5))
def test_airflow_finds_the_same_cycles(airflow_dag, index):
    from airflow.sdk.exceptions import AirflowDagCycleException

    deps = CYCLIC[index]
    dag = airflow_dag(deps)  # Airflow accepts the arrows one by one...
    with pytest.raises(AirflowDagCycleException):
        dag.check_cycle()  # ...and finds the cycle when it checks the whole DAG
    assert find_cycle(deps) is not None


# --- 3. run() --------------------------------------------------------------------------------


def recorder(deps, fail=()):
    """Actions that write down the order they ran in; the tasks in `fail` raise."""
    ran = []
    lock = threading.Lock()

    def make(task):
        def action():
            with lock:
                ran.append(task)
            if task in fail:
                raise RuntimeError(f"{task} broke")

        return action

    tasks, _, _ = build_graph(deps)
    return ran, {task: make(task) for task in tasks}


@pytest.mark.parametrize("workers", [1, 4])
@pytest.mark.parametrize("index", range(0, len(DAGS), 7))
def test_run_all_in_a_valid_order(index, workers):
    deps = DAGS[index]
    ran, actions = recorder(deps)
    result = run(deps, actions, max_workers=workers)
    assert result.ok and is_valid_order(deps, ran)
    if workers == 1:
        assert ran == topological_order(deps) == result.started


def test_run_failure_skips_only_downstream():
    ran, actions = recorder(NIGHTLY, fail={"expect"})
    result = run(NIGHTLY, actions)
    assert result.status == {
        "pickup": SUCCESS,
        "expect": FAILED,
        "orders": UPSTREAM_FAILED,
        "rides": SUCCESS,
        "check": UPSTREAM_FAILED,
        "report": UPSTREAM_FAILED,
    }
    assert ran == ["pickup", "rides", "expect"]
    assert str(result.errors["expect"]) == "expect broke"
    assert not result.ok

    ran, actions = recorder(NIGHTLY, fail={"rides"})
    result = run(NIGHTLY, actions)
    assert result.status["report"] == SUCCESS and result.status["rides"] == FAILED
    assert sorted(ran) == sorted(NIGHTLY)


@pytest.mark.parametrize("index", range(0, len(DAGS), 11))
def test_run_failure_random(index):
    deps = DAGS[index]
    tasks = topological_order(deps)
    broken = set(random.Random(index).sample(tasks, min(2, len(tasks))))
    ran, actions = recorder(deps, fail=broken)
    result = run(deps, actions, max_workers=3)
    below = {d for b in broken for d in descendants(deps, b)}
    for task in tasks:
        if task in below:
            assert result.status[task] == UPSTREAM_FAILED and task not in ran
        elif task in broken:
            assert result.status[task] == FAILED
        else:
            assert result.status[task] == SUCCESS


def test_run_refuses_cycles_and_missing_actions():
    ran, actions = recorder({"a": ["b"], "b": ["a"]})
    with pytest.raises(CycleError):
        run({"a": ["b"], "b": ["a"]}, actions)
    assert ran == []  # nothing ran
    with pytest.raises(KeyError):
        run(NIGHTLY, {"pickup": lambda: None})


def test_two_workers_run_at_the_same_time():
    # rides and pickup wait for each other's signal: only possible if both run at once.
    seen = {name: threading.Event() for name in ("pickup", "rides")}

    def meet(me, other):
        def action():
            seen[me].set()
            if not seen[other].wait(timeout=5):
                raise TimeoutError(f"{me} never saw {other}")

        return action

    actions = {task: (lambda: None) for task in NIGHTLY}
    actions["pickup"] = meet("pickup", "rides")
    actions["rides"] = meet("rides", "pickup")
    assert run(NIGHTLY, actions, max_workers=2).ok


# --- 4. Edge cases -----------------------------------------------------------------------------


def test_edge_cases():
    assert topological_order({}) == [] and layers({}) == [] and find_cycle({}) is None
    assert find_cycle({"a": ["a"]}) == ["a", "a"]
    with pytest.raises(CycleError):
        topological_order({"a": ["a"]})
    # Repeated arrows count once; a task named only as needed is a task.
    assert topological_order({"b": ["a", "a"]}) == ["a", "b"]
    assert descendants({"b": ["a"], "c": ["a", "b"]}, "a") == ["b", "c"]
    assert not is_valid_order(NIGHTLY, ["pickup"])
    assert not is_valid_order({"b": ["a"]}, ["b", "a"])


def test_long_chain_no_recursion_limit():
    n = 100_000
    chain = {i: [i - 1] if i else [] for i in range(n)}
    assert topological_order(chain) == list(range(n))
    assert find_cycle(chain) is None
    chain[0] = [n - 1]  # close the chain into one big loop
    assert len(find_cycle(chain)) == n + 1
