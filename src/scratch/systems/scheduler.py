"""A scheduler from scratch: work out a valid order of tasks, find cycles, run the tasks.

Iteration 'A scheduler from scratch'. Use it like this (from the project folder, ~/orbit):

    from scratch.systems.scheduler import NIGHTLY, layers, run, topological_order

    print(topological_order(NIGHTLY))  # ['pickup', 'rides', 'expect', 'orders', 'check', 'report']
    print(layers(NIGHTLY))  # [['pickup', 'rides'], ['expect'], ['orders'], ['check'], ['report']]
    result = run(NIGHTLY, {task: (lambda: None) for task in NIGHTLY}, max_workers=2)
    print(result.status)  # {'pickup': 'success', 'rides': 'success', ...}

What the module does:
    1. build_graph() reads the dependencies, written as {task: [the tasks it needs]}, the same
       shape as the standard library's graphlib.TopologicalSorter takes, and turns them into
       the list of tasks plus, for each task, its parents (what it needs) and its children
       (what needs it).
    2. topological_order() works out one valid order with Kahn's algorithm: count for every
       task how many parents it still waits for, start with the tasks that wait for nobody,
       and each time a task is placed, tell its children that one wait is over.
    3. layers() does the same round by round: each round is a layer, the tasks that could all
       run at the same time once the layers before them are done.
    4. find_cycle() looks for a cycle (A needs B, B needs A) with a depth-first walk that colors
       every task "not seen", "on the current path" or "finished"; reaching a task that is on
       the current path closes a cycle. It returns the cycle, or None.
    5. descendants() lists every task downstream of one task (its children, their children...).
    6. run() runs the tasks in dependency order, on one or more workers (threads), and records
       a status for each: success, failed, or upstream_failed (not run, because a task it
       needs, directly or through others, failed). Tasks that do not depend on the failed one
       still run.

Words used below:
    task          one step of work, such as "load the day's orders"; here any hashable value
                  (usually a name) that stands for it, plus a function to call in run()
    dependency    "B needs A": B may start only after A has finished well. A is upstream of B
                  (a parent), B is downstream of A (a child)
    DAG           directed acyclic graph: tasks (nodes) joined by arrows (edges) that point one
                  way (directed), with no way to follow the arrows back to where you started
                  (acyclic)
    in-degree     the number of arrows that point INTO a task: how many tasks it needs
    topological   an order of all the tasks in which every task comes after every task it
    order         needs; a DAG usually has many
    cycle         a loop of arrows: A needs B, B needs C, C needs A. No task in it can ever
                  start, so a cycle has no valid order
    deque         collections.deque, a queue that is fast at both ends: append() at the back,
                  popleft() from the front, both O(1)
    O(V + E)      the work grows with the number of tasks (V, vertices) plus the number of
                  arrows (E, edges): each is looked at a fixed number of times
    worker        something that runs one task at a time; here a thread of a thread pool
    hashable      a value Python can put in a set or use as a dict key (a text, a number, a
                  tuple of those); lists are not
"""

from __future__ import annotations

import time
from collections import deque
from collections.abc import Callable, Hashable, Iterable, Mapping
from concurrent.futures import FIRST_COMPLETED, Future, ThreadPoolExecutor, wait
from dataclasses import dataclass, field

# The three statuses a task can end with in run(). They are the names Airflow (the scheduler
# of the next pages) uses for the same three cases.
SUCCESS = "success"
FAILED = "failed"
UPSTREAM_FAILED = "upstream_failed"

# Orbit's nightly job (pipelines/nightly.sh, 'Run it every night: cron') as a DAG: each step
# and the steps it needs. The script runs them in one fixed line; the arrows say what each step
# really needs. `rides` (a new month of taxi rides into the lake) needs none of the orders steps.
NIGHTLY: dict[str, list[str]] = {
    "pickup": [],  # the partner's complete files: landing folder -> drop folder
    "expect": ["pickup"],  # the logical date's file must be among them
    "orders": ["expect"],  # load that file into the lake
    "rides": [],  # load each new month of rides into the lake, if one came
    "check": ["orders"],  # the data test over every day of the orders in the lake
    "report": ["check"],  # the day's orders and revenue, read from the checked lake
}


class CycleError(ValueError):
    """The dependencies contain a cycle, so no valid order exists.

    `cycle` holds the tasks of one cycle, each one needed by the next, with the first task
    repeated at the end to show that it closes: ['orders', 'check', 'report', 'orders'] means
    check needs orders, report needs check, and orders needs report. (graphlib.CycleError gives
    the same list as its second argument.)
    """

    def __init__(self, cycle: list[Hashable]):
        self.cycle = cycle
        super().__init__("the tasks are in a cycle: " + " -> ".join(map(str, cycle)))


def build_graph(
    deps: Mapping[Hashable, Iterable[Hashable]],
) -> tuple[list[Hashable], dict[Hashable, list[Hashable]], dict[Hashable, list[Hashable]]]:
    """Turn {task: [tasks it needs]} into (tasks, parents, children).

    In:  deps, for example {"expect": ["pickup"], "pickup": []}. A task that is only named as
         needed ("pickup" in {"expect": ["pickup"]}) is a task too, with no needs of its own.
    Out: tasks in the order they first appear (each key, then the tasks it needs), the parents
         of each task (the tasks it needs) and its children (the tasks that need it). The same
         arrow written twice counts once.

    This order of first appearance is also the order graphlib.TopologicalSorter keeps, which
    is why our orders come out exactly like its orders (the tests check it).
    """
    tasks: list[Hashable] = []
    parents: dict[Hashable, list[Hashable]] = {}
    children: dict[Hashable, list[Hashable]] = {}

    def add(task: Hashable) -> None:
        # A task seen for the first time gets an empty list of parents and of children.
        if task not in parents:
            tasks.append(task)
            parents[task] = []
            children[task] = []

    for task, needs in deps.items():
        add(task)
        # dict.fromkeys() drops repeats and keeps the order: ["a", "b", "a"] -> a, b.
        for need in dict.fromkeys(needs):
            add(need)
            parents[task].append(need)  # the arrow need -> task, seen from the task
            children[need].append(task)  # the same arrow, seen from the task it starts at
    return tasks, parents, children


def topological_order(deps: Mapping[Hashable, Iterable[Hashable]]) -> list[Hashable]:
    """Return one valid order of all the tasks (Kahn's algorithm, 1962). O(V + E).

    In:  deps, {task: [tasks it needs]}.
    Out: every task once, each one after all the tasks it needs. Raises CycleError (with the
         cycle) when there is none.

    Ties (several tasks ready at once) go in the order the tasks became ready, first-come
    first-served, which gives exactly the order of graphlib.TopologicalSorter.static_order().
    """
    tasks, parents, children = build_graph(deps)
    # How many parents each task still waits for: at the start, all of them (its in-degree).
    waiting = {task: len(parents[task]) for task in tasks}
    # The tasks that wait for nobody can go first. A queue keeps them first-come first-served.
    ready = deque(task for task in tasks if waiting[task] == 0)
    order = []
    while ready:
        task = ready.popleft()  # the task that became ready first
        order.append(task)  # place it: everything it needs is already placed
        for child in children[task]:
            waiting[child] -= 1  # one parent fewer to wait for
            if waiting[child] == 0:  # that was the last one: the child is ready
                ready.append(child)
    # Tasks in a cycle (and the tasks downstream of one) wait forever and are never placed.
    if len(order) < len(tasks):
        raise CycleError(find_cycle(deps) or [])
    return order


def layers(deps: Mapping[Hashable, Iterable[Hashable]]) -> list[list[Hashable]]:
    """Return the tasks in layers: each layer can run at the same time, after the ones before.

    In:  deps, {task: [tasks it needs]}.
    Out: a list of layers, each a list of tasks; layer 0 holds the tasks that need nothing,
         layer k the tasks whose last parent is in layer k - 1. Raises CycleError.

    The same as graphlib's loop of get_ready() and done(): the groups of tasks it hands out
    are these layers. The number of layers is the length of the longest chain of arrows plus
    one: with enough workers, the night takes that many rounds.
    """
    tasks, parents, children = build_graph(deps)
    waiting = {task: len(parents[task]) for task in tasks}
    current = [task for task in tasks if waiting[task] == 0]
    result = []
    while current:
        result.append(current)
        upcoming = []  # the tasks whose last wait ends in this layer
        for task in current:
            for child in children[task]:
                waiting[child] -= 1
                if waiting[child] == 0:
                    upcoming.append(child)
        current = upcoming
    if sum(len(layer) for layer in result) < len(tasks):
        raise CycleError(find_cycle(deps) or [])
    return result


# The three colors of the depth-first walk in find_cycle().
_NEW, _ON_PATH, _DONE = 0, 1, 2
_END = object()  # what next() returns when a task has no children left to look at


def find_cycle(deps: Mapping[Hashable, Iterable[Hashable]]) -> list[Hashable] | None:
    """Return one cycle of the dependencies, or None if there is none. O(V + E).

    In:  deps, {task: [tasks it needs]}.
    Out: a list of tasks such as ['a', 'b', 'a'] (b needs a, a needs b), each task needed by
         the next, the first repeated at the end; None for a DAG.

    The walk follows the arrows downstream (from a task to the tasks that need it) and gives
    every task one of three colors: new (not seen yet), on the path (we are inside it: the walk
    went through it and has not come back), done (it and everything downstream of it have been
    looked at, and no cycle was found there). Meeting a task that is ON THE PATH means the
    arrows lead back to where we already are: a cycle. Meeting a DONE task is fine: two arrows
    can lead to the same task (a diamond) without any loop.

    The walk keeps its own stack (the list `path`) instead of calling itself, so that a chain
    of a million tasks does not hit Python's recursion limit of 1,000 calls.
    """
    tasks, _, children = build_graph(deps)
    color = dict.fromkeys(tasks, _NEW)
    for start in tasks:
        if color[start] != _NEW:
            continue  # already looked at from an earlier start
        path = [start]  # the tasks we are inside, from start to the current one
        todo = [iter(children[start])]  # for each task on the path: its children not seen yet
        color[start] = _ON_PATH
        while path:
            child = next(todo[-1], _END)  # the next child of the task at the end of the path
            if child is _END:
                # Every child of this task is finished: so is the task. Step back.
                color[path.pop()] = _DONE
                todo.pop()
            elif color[child] == _ON_PATH:
                # The arrow leads back into the path: from `child` along the path to here,
                # and the arrow back to `child`, is a cycle.
                return path[path.index(child) :] + [child]
            elif color[child] == _NEW:
                # Go deeper: the child joins the path.
                color[child] = _ON_PATH
                path.append(child)
                todo.append(iter(children[child]))
            # A child that is _DONE is skipped: nothing downstream of it loops.
    return None


def descendants(deps: Mapping[Hashable, Iterable[Hashable]], task: Hashable) -> list[Hashable]:
    """Return every task downstream of `task` (children, their children, ...), nearest first.

    In:  deps, and one task of it.
    Out: the downstream tasks in breadth-first order, each once, without `task` itself.
    """
    _, _, children = build_graph(deps)
    return _descendants(children, task)


def _descendants(children: Mapping[Hashable, list[Hashable]], task: Hashable) -> list[Hashable]:
    # A breadth-first walk with a queue, as in 'Drill: trees level by level', plus a set of the
    # tasks already found, because in a DAG two arrows can reach the same task.
    found: dict[Hashable, None] = {}  # a dict keeps the order in which tasks were found
    queue = deque(children[task])
    while queue:
        child = queue.popleft()
        if child not in found:
            found[child] = None
            queue.extend(children[child])
    return list(found)


def is_valid_order(deps: Mapping[Hashable, Iterable[Hashable]], order: Iterable[Hashable]) -> bool:
    """True if `order` holds every task exactly once and each after all the tasks it needs."""
    tasks, parents, _ = build_graph(deps)
    order = list(order)
    if len(order) != len(tasks) or set(order) != set(tasks):
        return False
    position = {task: i for i, task in enumerate(order)}
    return all(position[need] < position[task] for task in tasks for need in parents[task])


@dataclass
class RunResult:
    """What run() did.

    status    task -> SUCCESS, FAILED or UPSTREAM_FAILED, for every task
    started   the tasks in the order they were started (the failed ones included)
    errors    task -> the exception it raised, for the failed tasks
    seconds   task -> how long it ran, for the tasks that ran
    """

    status: dict[Hashable, str] = field(default_factory=dict)
    started: list[Hashable] = field(default_factory=list)
    errors: dict[Hashable, BaseException] = field(default_factory=dict)
    seconds: dict[Hashable, float] = field(default_factory=dict)

    @property
    def ok(self) -> bool:
        """True if every task succeeded."""
        return all(status == SUCCESS for status in self.status.values())


def run(
    deps: Mapping[Hashable, Iterable[Hashable]],
    actions: Mapping[Hashable, Callable[[], object]],
    max_workers: int = 1,
) -> RunResult:
    """Run every task once, each after the tasks it needs, on up to `max_workers` at once.

    In:  deps, {task: [tasks it needs]}; actions, {task: a function with no arguments that does
         the work}; a task fails when its function raises an exception. max_workers: how many
         tasks may run at the same time (1 = one after another, in topological order).
    Out: a RunResult. A failed task does not stop the run: every task downstream of it is marked
         UPSTREAM_FAILED and never started, and the tasks that do not depend on it go on.
         (Airflow does the same with its default rule for starting a task, "all_success".)
    Raises CycleError before anything runs if the dependencies contain a cycle, and KeyError if
    a task has no action.

    The loop is Kahn's algorithm with a pool of workers in the middle: start ready tasks while
    a worker is free, wait until one finishes, and only then tell its children (on success)
    or mark everything downstream as UPSTREAM_FAILED (on failure).
    """
    tasks, parents, children = build_graph(deps)
    missing = [task for task in tasks if task not in actions]
    if missing:
        raise KeyError(f"no action for the tasks {missing}")
    cycle = find_cycle(deps)
    if cycle:
        raise CycleError(cycle)  # check first: never run half a night that cannot finish
    if max_workers < 1:
        raise ValueError("max_workers must be at least 1")

    result = RunResult()
    waiting = {task: len(parents[task]) for task in tasks}
    ready = deque(task for task in tasks if waiting[task] == 0)

    def timed(task: Hashable) -> None:
        # Runs on a worker: the task's own function, with a stopwatch around it.
        began = time.perf_counter()
        try:
            actions[task]()
        finally:
            result.seconds[task] = time.perf_counter() - began

    with ThreadPoolExecutor(max_workers=max_workers) as pool:
        running: dict[Future, Hashable] = {}  # each started task, by its "future" (its handle)
        number: dict[Hashable, int] = {}  # task -> 0, 1, 2 ... in the order it was started
        while ready or running:
            # 1. Start ready tasks while a worker is free.
            while ready and len(running) < max_workers:
                task = ready.popleft()
                number[task] = len(result.started)
                result.started.append(task)
                running[pool.submit(timed, task)] = task
            # 2. Wait until at least one running task has finished.
            finished, _ = wait(running, return_when=FIRST_COMPLETED)
            # Handle them in the order they were started, so that the result does not depend
            # on the order a set happens to give.
            for future in sorted(finished, key=lambda f: number[running[f]]):
                task = running.pop(future)
                error = future.exception()  # None if the function returned normally
                if error is None:
                    # 3a. Success: one wait fewer for each child; a child with none left starts.
                    result.status[task] = SUCCESS
                    for child in children[task]:
                        waiting[child] -= 1
                        if waiting[child] == 0:
                            ready.append(child)
                else:
                    # 3b. Failure: its children never get their last "go", so they and
                    # everything below them never start. Mark them all as upstream_failed.
                    result.status[task] = FAILED
                    result.errors[task] = error
                    for below in _descendants(children, task):
                        result.status.setdefault(below, UPSTREAM_FAILED)
    # Report every task in the order of `tasks`, the order they were written in.
    result.status = {task: result.status[task] for task in tasks}
    return result
