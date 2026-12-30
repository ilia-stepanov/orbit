"""Lab of 'A scheduler from scratch': our scheduler next to graphlib and Airflow, then real nights.

How to run it, from the project folder (~/orbit). No graphics card and no database are needed:

    uv run python labs/166-a-scheduler-from-scratch/scheduler_lab.py
    uv run python labs/166-a-scheduler-from-scratch/scheduler_lab.py --data /tmp/orbit-166 --skip-speed

The real nights of part 5 write into the practice folder given by --data (default
/tmp/orbit-166, a fresh folder: the script deletes and recreates it), never into data/.

What the script does:
    1. The nightly job as a DAG: our order and layers, graphlib's, and Airflow's order, roots and
       leaves; then every one of the 720 orderings of the six steps is checked, to count the
       valid ones.
    2. A cycle ("orders needs report"): what ours, graphlib and Airflow each say.
    3. Speed: a valid order of random DAGs of 10,000, 100,000 and 1,000,000 tasks (3 parents
       each, on average), ours against graphlib, median of 5 runs; and Airflow on 1,000 and
       5,000 tasks.
    4. Workers: the six steps made up as pauses of known length, run with 1 and with 2 workers,
       median of 3 runs: what running at the same time saves.
    5. Real nights: the real steps of pipelines/nightly.sh (the same commands), run by our
       scheduler in the practice folder: a good night, a night whose file never came, and a
       night with a broken file of rides; then nightly.sh itself on a night with the same
       broken file, to compare.

Words used below:
    DAG           directed acyclic graph: tasks joined by one-way arrows, with no loop
    graphlib      Python's standard module for topological sorting (TopologicalSorter)
    Airflow       the scheduler most companies use (apache-airflow, installed by the lead);
                  here only its classes are imported to build DAGs in memory: nothing of
                  Airflow is started. Importing it creates a logs/ folder in AIRFLOW_HOME, which
                  this script sets to the project's git-ignored data/airflow unless it is set
    EmptyOperator an Airflow task that does nothing: enough to give Airflow the arrows
    median        the middle value of several runs sorted by size: one slow run (the server is
                  shared) does not move it
    subprocess    Python's module for starting another program and waiting for its exit code
"""

import argparse
import graphlib
import itertools
import os
import random
import shutil
import statistics
import subprocess
import sys
import time
import warnings
from pathlib import Path

from scratch.systems.scheduler import (
    NIGHTLY,
    CycleError,
    find_cycle,
    is_valid_order,
    layers,
    run,
    topological_order,
)

PROJECT = Path(__file__).resolve().parents[2]
# Airflow writes its logs/ folder into AIRFLOW_HOME when it is imported: keep it in the
# project's git-ignored data/airflow (the owner's Airflow folder), not in ~/airflow.
os.environ.setdefault("AIRFLOW_HOME", str(PROJECT / "data" / "airflow"))


def airflow_dag(deps, dag_id):
    """Build an Airflow DAG of EmptyOperator tasks with our arrows; return it."""
    from airflow.providers.standard.operators.empty import EmptyOperator
    from airflow.sdk import DAG

    with DAG(dag_id, schedule=None) as dag:  # schedule=None: no timetable, built in memory
        ops = {task: EmptyOperator(task_id=str(task)) for task in deps}
        for task, needs in deps.items():
            for need in needs:
                if need not in ops:
                    ops[need] = EmptyOperator(task_id=str(need))
                ops[need] >> ops[task]  # Airflow's arrow: `need` runs before `task`
    return dag


def median_ms(function, repeats):
    """Run function() `repeats` times; return the median time in milliseconds."""
    times = []
    for _ in range(repeats):
        began = time.perf_counter()
        function()
        times.append((time.perf_counter() - began) * 1000)
    return statistics.median(times)


# --- 1. The nightly job as a DAG ---------------------------------------------------------------
def part1():
    print("1. The nightly job as a DAG (pipelines/nightly.sh)")
    for task, needs in NIGHTLY.items():
        print(f"   {task:7s} needs {', '.join(needs) or 'nothing'}")
    print("   ours,     topological_order:", topological_order(NIGHTLY))
    print(
        "   graphlib, static_order:     ", list(graphlib.TopologicalSorter(NIGHTLY).static_order())
    )
    print("   ours,     layers:           ", layers(NIGHTLY))
    dag = airflow_dag(NIGHTLY, "nightly_lab")
    order = [t.task_id for t in dag.task_group.topological_sort()]
    print(
        "   Airflow,  topological_sort: ",
        order,
        "valid by our rules:",
        is_valid_order(NIGHTLY, order),
    )
    print(
        "   Airflow,  roots:",
        sorted(t.task_id for t in dag.roots),
        " leaves:",
        sorted(t.task_id for t in dag.leaves),
    )
    # Every ordering of the six steps (6! = 720), and how many respect every arrow.
    valid = [p for p in itertools.permutations(NIGHTLY) if is_valid_order(NIGHTLY, p)]
    print(f"   valid orders among all {len(list(itertools.permutations(NIGHTLY)))}: {len(valid)}")
    for p in valid:
        print("     ", " -> ".join(p))


# --- 2. A cycle --------------------------------------------------------------------------------
def part2():
    print("\n2. A cycle: someone adds 'orders needs report'")
    broken = {**NIGHTLY, "orders": ["expect", "report"]}
    try:
        topological_order(broken)
    except CycleError as error:
        print("   ours:     CycleError,", error.cycle)
    try:
        list(graphlib.TopologicalSorter(broken).static_order())
    except graphlib.CycleError as error:
        print("   graphlib: CycleError,", error.args[1])
    from airflow.sdk.exceptions import AirflowDagCycleException

    dag = airflow_dag(broken, "nightly_cycle")  # every arrow is accepted, one by one
    print("   Airflow:  the arrow report >> orders was accepted")
    print(
        "             topological_sort() still returns:",
        [t.task_id for t in dag.task_group.topological_sort()],
    )
    try:
        dag.check_cycle()  # what Airflow runs on every DAG file it reads
    except AirflowDagCycleException as error:
        print("             check_cycle():", error)


# --- 3. Speed ----------------------------------------------------------------------------------
def random_dag(n, parents, seed):
    """n tasks t0..t(n-1); each task after the first needs up to `parents` earlier ones."""
    rng = random.Random(seed)
    deps = {}
    for i in range(n):
        deps[i] = list({rng.randrange(i) for _ in range(parents)}) if i else []
    keys = list(deps)
    rng.shuffle(keys)  # written in a random order, so the order of the keys does not help
    return {key: deps[key] for key in keys}


def part3():
    print("\n3. Speed: one valid order of a random DAG (median of 5 runs, milliseconds)")
    print(
        "   tasks       arrows      ours: order   ours: find_cycle   graphlib: static_order   same order"
    )
    for n in (10_000, 100_000, 1_000_000):
        deps = random_dag(n, 3, seed=n)
        arrows = sum(len(v) for v in deps.values())
        ours = median_ms(lambda d=deps: topological_order(d), 5)
        cycle = median_ms(lambda d=deps: find_cycle(d), 5)
        theirs = median_ms(lambda d=deps: list(graphlib.TopologicalSorter(d).static_order()), 5)
        same = topological_order(deps) == list(graphlib.TopologicalSorter(deps).static_order())
        print(
            f"   {n:>9,}   {arrows:>9,}   {ours:>11.1f}   {cycle:>16.1f}   {theirs:>22.1f}   {same}"
        )
    print("   Airflow (EmptyOperator tasks; median of 3 runs, milliseconds)")
    print("   tasks   arrows   build the DAG   topological_sort   check_cycle   ours: order")
    for n in (1_000, 5_000):
        deps = {f"t{k}": [f"t{v}" for v in vs] for k, vs in random_dag(n, 3, seed=n).items()}
        arrows = sum(len(v) for v in deps.values())
        build = median_ms(lambda d=deps: airflow_dag(d, "speed"), 3)
        dag = airflow_dag(deps, "speed")
        topo = median_ms(lambda g=dag: g.task_group.topological_sort(), 3)
        check = median_ms(dag.check_cycle, 3)
        ours = median_ms(lambda d=deps: topological_order(d), 3)
        valid = is_valid_order(deps, [t.task_id for t in dag.task_group.topological_sort()])
        print(
            f"   {n:>5,}   {arrows:>6,}   {build:>13.1f}   {topo:>16.1f}   {check:>11.1f}   {ours:>11.1f}   valid: {valid}"
        )


# --- 4. Workers --------------------------------------------------------------------------------
PAUSES = {"pickup": 0.2, "expect": 0.1, "orders": 0.5, "rides": 0.6, "check": 0.1, "report": 0.2}


def part4():
    print("\n4. Workers: the six steps as pauses of known length (seconds)")
    print("   ", PAUSES)
    print(
        f"   one after another (the sum): {sum(PAUSES.values()):.1f} s;"
        f" longest chain pickup-expect-orders-check-report: {0.2 + 0.1 + 0.5 + 0.1 + 0.2:.1f} s"
    )
    actions = {task: (lambda s=s: time.sleep(s)) for task, s in PAUSES.items()}
    for workers in (1, 2):
        runs = []
        for _ in range(3):
            began = time.perf_counter()
            result = run(NIGHTLY, actions, max_workers=workers)
            runs.append(time.perf_counter() - began)
        print(
            f"   max_workers={workers}: median {statistics.median(runs):.3f} s over 3 runs,"
            f" started in the order {result.started}"
        )


# --- 5. Real nights ----------------------------------------------------------------------------
def real_actions(data: Path, day: str):
    """The steps of pipelines/nightly.sh for one day, as Python functions (same commands).

    Each one starts the same module with the same arguments as the script does, and raises
    CalledProcessError (a failure) when the module's exit code is not 0.
    """
    py = [sys.executable, "-m"]  # the project's Python, the one `uv run` started
    logs, lake, drops = data / "logs", data / "lake", data / "drops" / "orders"

    def sh(*args):
        # check=True: raise if the exit code is not 0; the output goes to the step's log file
        with (logs / "lab_steps.log").open("a") as log:
            subprocess.run(
                [*py, *args], check=True, stdout=log, stderr=subprocess.STDOUT, cwd=PROJECT
            )

    def rides():
        # Each month whose CSV is newer than its Parquet file in the lake, or has none.
        for csv in sorted((data / "raw" / "taxi").glob("yellow_tripdata_????-??.csv")):
            month = csv.stem.rsplit("_", 1)[1]
            parquet = lake / "rides" / f"month={month}" / "rides.parquet"
            if not parquet.exists() or csv.stat().st_mtime > parquet.stat().st_mtime:
                sh(
                    "orbit.pipelines.rides_stream",
                    "--log-file",
                    str(logs / "rides_stream.log"),
                    "run",
                    str(csv),
                    "--lake",
                    str(lake),
                    "--parquet",
                )

    def report():
        out = data / "reports" / f"orders_{day}.txt"
        out.parent.mkdir(parents=True, exist_ok=True)
        sql = (
            "SELECT day, count(DISTINCT order_id) AS orders, count(*) AS items, "
            f"sum(item_total) AS revenue FROM orders WHERE day = DATE '{day}' GROUP BY day"
        )
        with open(f"{out}.tmp", "w") as tmp:
            subprocess.run(
                [*py, "orbit.pipelines.reports", "sql", sql, "--lake", str(lake)],
                check=True,
                stdout=tmp,
                cwd=PROJECT,
            )
        os.replace(f"{out}.tmp", out)  # a rename: a reader never sees half a report

    landing_log = ["--log-file", str(logs / "landing.log")]
    return {
        "pickup": lambda: sh(
            "orbit.pipelines.landing",
            *landing_log,
            "pickup",
            "--landing",
            str(data / "landing" / "orders"),
            "--drops",
            str(drops),
        ),
        "expect": lambda: sh(
            "orbit.pipelines.landing", *landing_log, "expect", day, "--drops", str(drops)
        ),
        "orders": lambda: sh(
            "orbit.pipelines.orders_pipeline",
            "--log-file",
            str(logs / "orders_pipeline.log"),
            "run",
            str(drops / f"orders_{day}.csv"),
            "--lake",
            str(lake),
            "--parquet",
        ),
        "rides": rides,
        "check": lambda: sh(
            "orbit.pipelines.orders_pipeline",
            "--log-file",
            str(logs / "orders_pipeline.log"),
            "check-output",
            "--lake",
            str(lake),
        ),
        "report": report,
    }


def upload(data: Path, day: str):
    """Play the partner: put the day's file into the landing folder."""
    subprocess.run(
        [
            sys.executable,
            "-m",
            "orbit.pipelines.landing",
            "--log-file",
            str(data / "logs" / "landing.log"),
            "upload",
            day,
            "--landing",
            str(data / "landing" / "orders"),
        ],
        check=True,
        cwd=PROJECT,
        capture_output=True,
    )


def night(data: Path, day: str, title: str):
    print(f"   {title} ({day}):")
    result = run(NIGHTLY, real_actions(data, day))
    for task, status in result.status.items():
        took = f"{result.seconds[task]:.2f} s" if task in result.seconds else "not started"
        extra = ""
        if task in result.errors:
            error = result.errors[task]
            extra = (
                f"  exit code {error.returncode}" if hasattr(error, "returncode") else f"  {error}"
            )
        print(f"     {task:7s} {status:16s} {took}{extra}")
    print("     started in the order:", " -> ".join(result.started))
    report = data / "reports" / f"orders_{day}.txt"
    # The report's row of numbers is the line that starts with the day.
    rows = (
        [line for line in report.read_text().splitlines() if line.startswith(day)]
        if report.exists()
        else []
    )
    print("     report:", rows[0] if rows else "none")


def part5(data: Path):
    print(f"\n5. Real nights: the steps of pipelines/nightly.sh run by our scheduler, in {data}")
    shutil.rmtree(data, ignore_errors=True)  # a fresh practice folder
    (data / "logs").mkdir(parents=True)
    upload(data, "2018-08-03")
    night(data, "2018-08-03", "a good night")
    night(data, "2018-08-04", "the file of the day never came")
    # A month of rides arrives with a wrong header (the provider changed its columns).
    taxi = data / "raw" / "taxi"
    taxi.mkdir(parents=True)
    (taxi / "yellow_tripdata_2019-01.csv").write_text("hello,world\n1,2\n")
    upload(data, "2018-08-05")
    night(data, "2018-08-05", "a broken file of rides")
    # The same broken file under nightly.sh, for the next day.
    upload(data, "2018-08-06")
    env = {**os.environ, "ORBIT_DATA": str(data), "ORBIT_PYTHON": sys.executable}
    done = subprocess.run(
        [str(PROJECT / "pipelines" / "nightly.sh"), "2018-08-06"],
        check=False,  # a failure is what we want to see: read the exit code ourselves
        env=env,
        capture_output=True,
        text=True,
    )
    print("   pipelines/nightly.sh on the same broken file (2018-08-06):")
    print(f"     exit code {done.returncode}; stderr: {done.stderr.strip()}")
    history = (data / "logs" / "nightly.log").read_text().strip().splitlines()[-1]
    print(
        "     history:",
        " ".join(
            w for w in history.split() if w.split("=")[0] in ("day", "status", "exit", "step")
        ),
    )
    report = data / "reports" / "orders_2018-08-06.txt"
    print("     report:", "written" if report.exists() else "none (check and report never ran)")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--data",
        type=Path,
        default=Path("/tmp/orbit-166"),
        help="the practice folder for the real nights (deleted and recreated)",
    )
    parser.add_argument("--skip-speed", action="store_true", help="leave out part 3")
    args = parser.parse_args(argv)
    warnings.simplefilter("ignore")  # Airflow's deprecation notes would hide the results
    print(f"Python {sys.version.split()[0]}; AIRFLOW_HOME={os.environ['AIRFLOW_HOME']}")
    import airflow

    print(f"apache-airflow {airflow.__version__}\n")
    part1()
    part2()
    if not args.skip_speed:
        part3()
    part4()
    part5(args.data)


if __name__ == "__main__":
    main()
