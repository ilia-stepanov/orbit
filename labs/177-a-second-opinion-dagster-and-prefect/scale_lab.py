"""A thousand pipelines: how long Airflow and Dagster take to READ them ('A second opinion: Dagster and Prefect').

A company with a thousand pipelines pays, in every tool, for reading their descriptions again
and again: Airflow's dag-processor reads every DAG file every 30 seconds; Dagster's code server
loads the definitions once at start, and every run and every step loads them again. This lab
makes 1,000 pipelines of 6 steps each (the shape of Orbit's nightly job, steps that do nothing)
and times the reading.

How to run it, from the project folder (~/orbit):

    export AIRFLOW_HOME=/tmp/airflow-scale         # never ~/airflow: importing Airflow writes here
    uv run python labs/177-a-second-opinion-dagster-and-prefect/scale_lab.py airflow --n 1000
    DG="uv run --with dagster==1.13.35"
    $DG python labs/177-a-second-opinion-dagster-and-prefect/scale_lab.py dagster --n 1000

What the script does:
    1. airflow: writes N DAG files (one DAG of 6 EmptyOperator tasks each) into a temporary
       folder, and one more folder with ONE file that makes the N DAGs in a loop (a "DAG
       factory"). For each folder, it reads it with Airflow's DagBag (what the dag-processor
       and `airflow dags report` use) three times and prints the median.
    2. dagster: builds Definitions with N groups of 6 assets (daily partitions, a chain of
       arrows) and asks Dagster to resolve them (the asset graph, the jobs), three times, and
       prints the median; then the same with N = 1.

Words used below:
    DagBag      Airflow's object that reads a folder of DAG files and holds the DAGs it found
    DAG factory one Python file whose loop creates many DAGs from a list
    Definitions Dagster's object with every asset, job, schedule and sensor of a code location
    median      the middle value of the sorted values
"""

import argparse
import statistics
import sys
import tempfile
import time
from pathlib import Path

STEPS = ["pickup", "expect", "orders", "rides", "check", "report"]

ONE_DAG = """
import pendulum
from airflow.providers.standard.operators.empty import EmptyOperator
from airflow.sdk import DAG

with DAG(dag_id="pipeline_{i}", schedule="0 2 * * *",
         start_date=pendulum.datetime(2026, 12, 1, tz="America/Sao_Paulo"), catchup=False):
    t = {{s: EmptyOperator(task_id=s) for s in {steps!r}}}
    t["pickup"] >> t["expect"] >> t["orders"] >> t["check"] >> t["report"]
"""

FACTORY = """
import pendulum
from airflow.providers.standard.operators.empty import EmptyOperator
from airflow.sdk import DAG

for i in range({n}):
    with DAG(dag_id=f"pipeline_{{i}}", schedule="0 2 * * *",
             start_date=pendulum.datetime(2026, 12, 1, tz="America/Sao_Paulo"), catchup=False):
        t = {{s: EmptyOperator(task_id=s) for s in {steps!r}}}
        t["pickup"] >> t["expect"] >> t["orders"] >> t["check"] >> t["report"]
"""


def time_dagbag(folder: Path, runs: int = 3) -> tuple[float, int]:
    """Read `folder` with a DagBag `runs` times; return (median seconds, DAGs found)."""
    from airflow.dag_processing.dagbag import DagBag

    times, found = [], 0
    for _ in range(runs):
        began = time.perf_counter()
        bag = DagBag(dag_folder=str(folder))  # LOAD_EXAMPLES=False is set in main()
        times.append(time.perf_counter() - began)
        found = len(bag.dags)
        assert not bag.import_errors, bag.import_errors
    return statistics.median(times), found


def airflow(n: int) -> None:
    """Time the reading of N DAG files, and of one file that makes N DAGs."""
    with tempfile.TemporaryDirectory() as tmp:
        files, factory = Path(tmp) / "files", Path(tmp) / "factory"
        files.mkdir()
        factory.mkdir()
        for i in range(n):
            (files / f"pipeline_{i}.py").write_text(ONE_DAG.format(i=i, steps=STEPS))
        (factory / "factory.py").write_text(FACTORY.format(n=n, steps=STEPS))
        for name, folder in (("one file per DAG", files), ("one factory file", factory)):
            seconds, found = time_dagbag(folder)
            print(f"airflow, {name}: {found} DAGs read in {seconds:.2f} s (median of 3)")


def dagster(n: int) -> None:
    """Time building and resolving Definitions with N chains of 6 daily-partitioned assets."""
    import dagster as dg

    days = dg.DailyPartitionsDefinition(start_date="2018-01-01", timezone="America/Sao_Paulo")

    def build(count: int) -> dg.Definitions:
        assets = []
        for i in range(count):
            before = None
            for s in STEPS:
                deps = [before] if before is not None and s != "rides" else []

                @dg.asset(
                    name=f"p{i}_{s}", group_name=f"pipeline_{i}", partitions_def=days, deps=deps
                )
                def _asset() -> None:
                    return None

                assets.append(_asset)
                if s != "rides":
                    before = _asset
        return dg.Definitions(assets=assets)

    for count in (1, n):
        times = []
        for _ in range(3):
            began = time.perf_counter()
            defs = build(count)
            repo = defs.get_repository_def()  # resolves the asset graph and the implicit jobs
            repo.asset_graph  # noqa: B018 (touch it: the graph is built lazily)
            times.append(time.perf_counter() - began)
        print(
            f"dagster, {count} pipelines ({count * 6} assets): {statistics.median(times):.2f} s (median of 3)"
        )


def main(argv: list[str] | None = None) -> int:
    """The command line: airflow or dagster, with --n pipelines."""
    parser = argparse.ArgumentParser(description="Reading a thousand pipelines.")
    parser.add_argument("tool", choices=["airflow", "dagster"])
    parser.add_argument("--n", type=int, default=1000)
    args = parser.parse_args(argv)
    if args.tool == "airflow":
        import os

        os.environ["AIRFLOW__CORE__LOAD_EXAMPLES"] = "False"  # only our files, no examples
        airflow(args.n)
    else:
        dagster(args.n)
    return 0


if __name__ == "__main__":
    sys.exit(main())
