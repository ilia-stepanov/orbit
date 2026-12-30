"""Orbit's nightly job as a Prefect flow: a small real run of the third tool ('A second opinion: Dagster and Prefect').

Prefect is task-centric, like Airflow: a FLOW is a Python function, and the TASKS it calls are
the steps. There is no DAG file to describe first: the order comes from the function's own code
(which task waits for which). Every task calls the same functions of
orbit.pipelines.nightly_steps as the Airflow tasks and the Dagster assets. Prefect is NOT
installed in the project; this lab adds it for one command:

    export PREFECT_HOME=/tmp/prefect-177          # Prefect's folder (never ~/.prefect here)
    export PREFECT_SERVER_ANALYTICS_ENABLED=false # send no anonymous usage data to Prefect
                                                  # (the script also sets it, before importing)
    export ORBIT_DATA=/tmp/orbit-177-prefect ORBIT_TODAY=2018-08-11
    uv run --with prefect==3.9.9 python labs/177-a-second-opinion-dagster-and-prefect/prefect_flow.py 2018-08-06 2018-08-07

What the script does:
    1. step(): one Prefect task that runs one step of the nightly job for one day, with 3
       retries 3 seconds apart (ORBIT_RETRY_DELAY), except for failures that another try
       cannot cure (orbit.pipelines.failures.decide), which it lets fail at once.
    2. nightly(): the flow: `rides` starts at once, side by side with the chain pickup ->
       expect -> orders -> check -> report (each waits for the one before: wait_for).
    3. main(): runs the flow once per day given, one after the other, and prints, from
       Prefect's own records, how long each run took, the tasks' own time and the gaps
       between the end of a task and the start of the next. Without a server address
       (PREFECT_API_URL), Prefect starts a temporary server of its own for this process,
       with a SQLite database in PREFECT_HOME, and stops it at the end.

Words used below:
    flow        a Python function decorated with @flow: one run of it is a flow run
    task        a Python function decorated with @task, called inside a flow: a task run
    submit()    start a task without waiting for it; it returns a "future" (a handle to the
                result that will exist later); wait_for=[...] makes it wait for other futures
    deployment  (not used here) a flow registered on a server with a schedule, so that a
                WORKER (a program that polls a work pool) starts its runs
"""

import os
import statistics
import sys
import time

# Prefect's local server sends anonymous usage data to Prefect by default
# (server.analytics_enabled is True in 3.9.9). Switch it off before Prefect is imported, unless
# the person running the script chose otherwise; nothing of this lab leaves the computer.
os.environ.setdefault("PREFECT_SERVER_ANALYTICS_ENABLED", "false")

from prefect import flow, task
from prefect.client.orchestration import get_client
from prefect.client.schemas.filters import FlowRunFilter, FlowRunFilterId

from orbit.pipelines import failures, nightly_steps

RETRY_DELAY = float(os.environ.get("ORBIT_RETRY_DELAY") or 300)


def worth_retrying(task, task_run, state) -> bool:
    """Prefect's retry_condition_fn: try again only if failures.decide says "retry"."""
    try:
        state.result()  # raises the task's own exception
    except nightly_steps.StepFailed as failed:
        return failures.decide(failed.step, failed.code).action == failures.RETRY
    except Exception:  # noqa: BLE001 (any other error is worth another try)
        return True
    return False


@task(retries=3, retry_delay_seconds=RETRY_DELAY, retry_condition_fn=worth_retrying)
def step(name: str, day: str):
    """Run one step of the nightly job for one day (the same code as the Airflow task)."""
    return nightly_steps.run_step(name, day, nightly_steps.Settings.from_env())


@flow(name="nightly", log_prints=True)
def nightly(day: str):
    """The night of one day: rides beside the chain of the five orders steps."""
    rides = step.submit("rides", day)
    pickup = step.submit("pickup", day)
    expect = step.submit("expect", day, wait_for=[pickup])
    orders = step.submit("orders", day, wait_for=[expect])
    check = step.submit("check", day, wait_for=[orders])
    report = step.submit("report", day, wait_for=[check])
    report.result()  # raise here if the chain failed
    rides.wait()


async def timings(flow_run_id) -> dict:
    """The run's duration, its tasks' own time, and the median gap between tasks, in seconds."""
    async with get_client() as client:
        run = await client.read_flow_run(flow_run_id)
        tasks = await client.read_task_runs(
            flow_run_filter=FlowRunFilter(id=FlowRunFilterId(any_=[flow_run_id]))
        )
    spans = sorted((t.start_time, t.end_time) for t in tasks if t.start_time and t.end_time)
    gaps = []
    for start, _ in spans:
        before = [end for _, end in spans if end <= start]
        if before:
            gaps.append((start - max(before)).total_seconds())
    return {
        "run": (run.end_time - run.start_time).total_seconds(),
        "tasks": sum((e - s).total_seconds() for s, e in spans),
        "gap": statistics.median(gaps) if gaps else 0.0,
    }


def main(days: list[str]) -> int:
    """Run the flow for each day, then print the timings and their medians."""
    import asyncio

    rows = []
    began = time.perf_counter()
    for day in days:
        state = nightly(day, return_state=True)  # the run's final state, not its result
        row = asyncio.run(timings(state.state_details.flow_run_id))
        rows.append(row)
        print(
            f"{day} {state.type.value}: run {row['run']:.2f} s, tasks {row['tasks']:.2f} s, "
            f"gap {row['gap']:.2f} s"
        )
    print(f"all {len(days)} runs, with the temporary server: {time.perf_counter() - began:.1f} s")
    for key in ("run", "tasks", "gap"):
        print(f"median {key}: {statistics.median(r[key] for r in rows):.2f} s")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
