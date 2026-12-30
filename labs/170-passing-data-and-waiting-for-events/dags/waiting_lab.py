"""Four ways to wait for a file that comes at an unknown time ('Passing data and waiting for events').

Each DAG of this file has ONE task that waits for a file named by the run's parameter `file`
in the folder ORBIT_LAB_INBOX (default /tmp/orbit-170/inbox). They differ only in HOW they
wait; labs/170-passing-data-and-waiting-for-events/waiting.py starts eight runs of one of them,
drops the eight files a minute later, and measures what the waiting cost.

The file is not in pipelines/dags/: Airflow sees it only when pipelines/airflow.sh is started
with ORBIT_LAB_DAGS set to this folder (a second "bundle" of DAG files):

    ORBIT_LAB_DAGS=labs/170-passing-data-and-waiting-for-events/dags pipelines/airflow.sh start
    uv run python labs/170-passing-data-and-waiting-for-events/waiting.py run wait_reschedule

What the file does:
    1. file_is_there(): the check, a Python function: is the file in the inbox?
    2. Four DAGs, every task in the pool lab_wait (4 slots, created by waiting.py setup):
         wait_poke        PythonSensor, mode="poke": one try that checks every 5 s and
                          sleeps in between, holding its worker slot (and pool slot) all along
         wait_reschedule  PythonSensor, mode="reschedule": each check is a short try; in
                          between, the task gives its slot back (state up_for_reschedule)
         wait_deferrable  FileSensor(deferrable=True): checks once in a worker, then hands the
                          waiting to the triggerer (state deferred) and holds no slot at all
         wait_retries     the way of 'Retries, alerts and limits': a PythonOperator that FAILS
                          when the file is missing and is retried after pauses that double
                          (4 s, 8 s, 16 s ... cut at 60 s, the practice settings of that page)
       Each sensor gives up after 600 s (timeout); the retries after 12 tries.

Words used below:
    sensor          a task whose job is to wait until something is true (a file exists)
    poke            one check of a sensor; poke_interval = the seconds between two checks
    mode            "poke": the sensor runs all the time, sleeping between checks;
                    "reschedule": it ends after each failed check and is started again later
    deferrable      a task that can hand its waiting to the triggerer (a separate Airflow
                    program that runs many small waits in one loop) and leave the worker
    timeout         how long a sensor may wait in all, counted from its first check
    pool            a named number of slots; a task in a pool runs only when it gets a slot
    worker slot     one of the 32 places where the LocalExecutor runs a task at a time
"""

import os
from datetime import timedelta
from pathlib import Path

import pendulum
from airflow.providers.standard.operators.python import PythonOperator
from airflow.providers.standard.sensors.filesystem import FileSensor
from airflow.providers.standard.sensors.python import PythonSensor
from airflow.sdk import DAG, Param

# The folder the files come into (the stand-in for the partner's landing folder).
INBOX = Path(os.environ.get("ORBIT_LAB_INBOX") or "/tmp/orbit-170/inbox")
POOL = "lab_wait"  # 4 slots: a small shared resource, so that holding slots shows
POKE = 5  # seconds between two checks
TIMEOUT = 600  # seconds a sensor may wait in all


def file_is_there(name: str) -> bool:
    """One check: True when the file INBOX/name exists (the sensor is done), else False."""
    found = (INBOX / name).exists()
    print(f"check {INBOX / name}: {'found' if found else 'not yet'}")
    return found


def file_or_fail(name: str) -> None:
    """The retries way: raise an error when the file is missing, so that Airflow retries."""
    if not file_is_there(name):
        raise FileNotFoundError(f"{INBOX / name} has not come")


def lab_dag(dag_id: str) -> DAG:
    """A DAG started only by hand, with the parameter `file` (the name to wait for)."""
    return DAG(
        dag_id=dag_id,
        schedule=None,
        start_date=pendulum.datetime(2026, 1, 1, tz="UTC"),
        catchup=False,
        max_active_runs=16,  # the eight runs of a measurement run side by side
        params={"file": Param("a.csv", type="string")},
        tags=["lab170"],
    )


# op_kwargs is a templated setting of the Python sensor and operator: "{{ params.file }}" is
# replaced by the run's parameter when the task runs.
NAME = {"name": "{{ params.file }}"}

with lab_dag("wait_poke"):
    PythonSensor(
        task_id="wait",
        python_callable=file_is_there,
        op_kwargs=NAME,
        mode="poke",  # one long try: check, sleep 5 s in the worker, check again ...
        poke_interval=POKE,
        timeout=TIMEOUT,
        pool=POOL,
    )

with lab_dag("wait_reschedule"):
    PythonSensor(
        task_id="wait",
        python_callable=file_is_there,
        op_kwargs=NAME,
        mode="reschedule",  # a short try per check; the slot is free in between
        poke_interval=POKE,
        timeout=TIMEOUT,
        pool=POOL,
    )

with lab_dag("wait_deferrable"):
    FileSensor(
        task_id="wait",
        filepath=str(INBOX) + "/{{ params.file }}",  # an absolute path: the connection's
        fs_conn_id="fs_default",  # base folder ("" here) is put in front of it
        deferrable=True,  # wait in the triggerer, with FileTrigger checking every 5 s
        poke_interval=POKE,
        timeout=TIMEOUT,
        pool=POOL,
    )

with lab_dag("wait_retries"):
    PythonOperator(
        task_id="wait",
        python_callable=file_or_fail,
        op_kwargs=NAME,
        retries=11,  # 12 tries in all
        retry_delay=timedelta(seconds=4),  # the practice settings of 'Retries, alerts and limits'
        retry_exponential_backoff=2.0,
        max_retry_delay=timedelta(seconds=60),
        pool=POOL,
    )
