"""A scheduler from scratch. Fill the three gaps marked "# YOUR CODE".

Check your lines (from the project folder, ~/orbit):

    uv run pytest gym/166-a-scheduler-from-scratch

Then run the whole file, to see Orbit's nightly job planned and run on three made-up nights:

    uv run python gym/166-a-scheduler-from-scratch/task.py

What the file does:
    1. NIGHTLY: the six steps of pipelines/nightly.sh and, for each, the steps it needs (ready).
    2. build_graph(): turns {task: [tasks it needs]} into the list of tasks, the parents of each
       task and its children (ready).
    3. topological_order(): one valid order by Kahn's algorithm. Gap 1 is the heart of its
       loop: a placed task tells each of its children that one wait is over.
    4. find_cycle(): a depth-first walk with three colors that finds a cycle. Gap 2 is the
       moment the walk meets a child: a cycle (first case), or one step deeper (second case).
    5. run(): runs the tasks one after another in dependency order; a task that raises an
       exception fails, and every task downstream of it is marked upstream_failed and never
       runs. Gap 3 is that marking. descendants() is ready.
    6. main(): plans the nightly job, shows a cycle, and runs three nights with made-up steps:
       a good night, a night whose file never came, a night with a broken file of rides.

Words used below:
    task           one step of work, such as "load the day's orders"; here its name
    dependency     "B needs A": B may start only after A has finished well. A is upstream of
                   B (its parent), B downstream of A (its child)
    DAG            directed acyclic graph: tasks joined by one-way arrows, with no way to follow
                   the arrows back to where you started
    in-degree      the number of arrows into a task: how many tasks it needs
    topological    an order of all the tasks in which each task comes after every task it needs
    order
    cycle          a loop of arrows (A needs B, B needs A): no task in it can ever start
    deque          collections.deque, a queue: append() at the back, popleft() from the front,
                   both fast (O(1)), unlike list.pop(0)
    upstream_failed  the status of a task that did not run because a task it needs (directly
                   or through others) failed; Airflow uses the same name
"""

from collections import deque

SUCCESS, FAILED, UPSTREAM_FAILED = "success", "failed", "upstream_failed"

# --- 1. Orbit's nightly job as a DAG (ready) -------------------------------------------------
# pipelines/nightly.sh runs these six steps in one fixed line. Written as "what each step
# needs", the line becomes a picture with arrows: rides needs none of the orders steps.
NIGHTLY = {
    "pickup": [],  # the partner's complete files: landing folder -> drop folder
    "expect": ["pickup"],  # the day's file must be among them (exit code 3 if not)
    "orders": ["expect"],  # load that file into the lake
    "rides": [],  # load a new month of taxi rides into the lake, if one came
    "check": ["orders"],  # the data test over every day of the orders in the lake
    "report": ["check"],  # the day's orders and revenue, from the checked lake
}


# --- 2. The graph (ready) ----------------------------------------------------------------------
def build_graph(deps):
    """Turn {task: [tasks it needs]} into (tasks, parents, children).

    In:  deps, for example {"expect": ["pickup"], "pickup": []}.
    Out: the tasks in the order they first appear; parents[task] = the tasks it needs;
         children[task] = the tasks that need it. A task only named as needed is a task too.
    """
    tasks, parents, children = [], {}, {}
    for task, needs in deps.items():
        for name in [task, *needs]:
            if name not in parents:  # first time we see this task
                tasks.append(name)
                parents[name], children[name] = [], []
        for need in dict.fromkeys(needs):  # dict.fromkeys drops repeats, keeps the order
            parents[task].append(need)
            children[need].append(task)
    return tasks, parents, children


class CycleError(ValueError):
    """No valid order: the tasks in `cycle` need each other in a loop."""

    def __init__(self, cycle):
        self.cycle = cycle
        super().__init__("the tasks are in a cycle: " + " -> ".join(map(str, cycle)))


# --- 3. Kahn's algorithm -----------------------------------------------------------------------
def topological_order(deps):
    """Return one valid order of all the tasks; raise CycleError if there is none.

    In:  deps, {task: [tasks it needs]}.
    Out: a list of every task once, each after all the tasks it needs. Ties go first-come
         first-served: NIGHTLY gives pickup, rides, expect, orders, check, report.
    """
    tasks, parents, children = build_graph(deps)
    waiting = {task: len(parents[task]) for task in tasks}  # parents still to wait for
    ready = deque(task for task in tasks if waiting[task] == 0)  # those that wait for nobody
    order = []
    while ready:
        task = ready.popleft()  # the task that became ready first
        order.append(task)  # place it: everything it needs is already placed
        for child in children[task]:
            # YOUR CODE (gap 1): the child has one parent fewer to wait for; if that was its
            # last one, put the child at the back of `ready`. (About 3 lines.)
            pass
    if len(order) < len(tasks):  # tasks in a cycle wait forever and are never placed
        raise CycleError(find_cycle(deps) or [])
    return order


# --- 4. Cycle detection: a depth-first walk with three colors --------------------------------
NEW, ON_PATH, DONE = "new", "on the path", "done"
END = object()  # what next() gives back when a task has no children left


def find_cycle(deps):
    """Return one cycle as a list such as ['a', 'b', 'a'] (b needs a, a needs b), or None.

    The walk follows the arrows downstream, from a task to the tasks that need it. `path` is
    the chain of tasks we are inside right now; `todo[i]` hands out the children of path[i]
    one at a time. A task is NEW (not seen), ON_PATH (on the current chain) or DONE (it and
    everything below it were looked at: no cycle there).
    """
    tasks, _, children = build_graph(deps)
    color = dict.fromkeys(tasks, NEW)
    for start in tasks:
        if color[start] != NEW:
            continue
        path, todo = [start], [iter(children[start])]
        color[start] = ON_PATH
        while path:
            child = next(todo[-1], END)  # the next child of the last task on the path
            if child is END:  # all its children are finished: so is it; step back
                color[path.pop()] = DONE
                todo.pop()
            elif color[child] == ON_PATH:
                # YOUR CODE (gap 2, first case): the arrows lead back into the chain. Return
                # the cycle: the part of `path` from that child to the end, plus the child
                # again. (1 line.)
                return []  # replace this line
            elif color[child] == NEW:
                # YOUR CODE (gap 2, second case): go deeper. Color the child ON_PATH, add it
                # to `path`, and add iter(children[child]) to `todo`. (3 lines.)
                pass
            # A child that is DONE is skipped: two arrows into one task are not a loop.
    return None


# --- 5. Run the tasks --------------------------------------------------------------------------
def descendants(children, task):
    """Every task downstream of `task` (children, their children...), nearest first. (Ready.)"""
    found, queue = [], deque(children[task])
    while queue:
        child = queue.popleft()
        if child not in found:
            found.append(child)
            queue.extend(children[child])
    return found


def run(deps, actions):
    """Run every task once, in dependency order, one after another.

    In:  deps, {task: [tasks it needs]}; actions, {task: a function with no arguments}. A task
         fails when its function raises a RuntimeError (any exception, in the finished version).
    Out: (status, ran): status[task] is SUCCESS, FAILED or UPSTREAM_FAILED for every task;
         ran is the list of tasks that were started, in order.
    """
    tasks, parents, children = build_graph(deps)
    cycle = find_cycle(deps)
    if cycle:
        raise CycleError(cycle)  # refuse before anything runs
    waiting = {task: len(parents[task]) for task in tasks}
    ready = deque(task for task in tasks if waiting[task] == 0)
    status, ran = {}, []
    while ready:
        task = ready.popleft()
        ran.append(task)
        try:
            actions[task]()
        except RuntimeError as error:  # the task failed (the made-up steps raise RuntimeError;
            # the finished scheduler, src/scratch/systems/scheduler.py, catches any error)
            status[task] = FAILED
            print(f"    {task}: FAILED ({error})")
            # YOUR CODE (gap 3): mark every task downstream of this one as UPSTREAM_FAILED
            # (use descendants()). Their waits never reach zero, so they never start.
            # (About 2 lines.)
            continue
        status[task] = SUCCESS
        for child in children[task]:  # the same as in Kahn's algorithm
            waiting[child] -= 1
            if waiting[child] == 0:
                ready.append(child)
    return {task: status.get(task, "?") for task in tasks}, ran


# --- 6. Three made-up nights -------------------------------------------------------------------
def main():
    print("the nightly job as a DAG:")
    for task, needs in NIGHTLY.items():
        print(f"  {task:7s} needs {needs or 'nothing'}")
    print("one valid order:", topological_order(NIGHTLY))

    # Someone adds "orders needs report" (to compare with the report's total): a cycle.
    broken = {**NIGHTLY, "orders": ["expect", "report"]}
    try:
        topological_order(broken)
    except CycleError as error:
        print("with 'orders needs report':", error)

    def step(name):
        return lambda: print(f"    {name}: ok")

    def fails(message):
        def action():
            raise RuntimeError(message)

        return action

    nights = {
        "a good night": {},
        "the day's file never came": {"expect": fails("no file for the day: exit code 3")},
        "a broken file of rides": {"rides": fails("wrong header in the rides file")},
    }
    for night, breaks in nights.items():
        print(f"\n{night}:")
        actions = {task: breaks.get(task, step(task)) for task in NIGHTLY}
        status, _ = run(NIGHTLY, actions)
        print("  status:", status)


if __name__ == "__main__":
    main()
