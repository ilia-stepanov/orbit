"""How big may an XCom be? ('Passing data and waiting for events').

One DAG, xcom_sizes, written with TaskFlow (`@task`): `sizes` returns a list of sizes; `push`
is MAPPED over it (one copy per size) and returns a text of that many characters, which Airflow
stores as the copy's XCom; `pull` is mapped over the copies' XComs and measures how long
reading one took. labs/170-passing-data-and-waiting-for-events/xcom.py starts it and reads,
from the metadata database, how many bytes each XCom row takes and how long each copy ran.

What the file does:
    1. sizes(): the sizes to try, in characters (one character = one byte here): 1 KB, 100 KB,
       1 MB, 10 MB and 50 MB, or the run's parameter `sizes`.
    2. push(size): builds a text of random characters (letters, digits, + and /), random so
       that PostgreSQL cannot compress it (a text of one letter repeated would shrink to
       almost nothing and hide the real cost), and returns it. TaskFlow pushes a return value by itself, under the
       key "return_value": the copy's work is "make a text"; the time on top of that is
       Airflow sending it to the api-server, which writes it into the database.
    3. pull(value): receives the text (Airflow reads the XCom and hands it in as the argument)
       and returns only its length and the seconds since the task started.

Words used below:
    XCom        a small value one task hands to another, kept in the metadata database (the
                table xcom_v2 in Airflow 3.4, column value, type JSONB: PostgreSQL's binary
                JSON)
    TaskFlow    tasks written as Python functions with @task; passing one task's result to
                another draws the arrow and moves the value through XCom
    mapped task one task copied at run time, once per item of a list (`.expand(...)`)
"""

import base64
import os
import time

import pendulum
from airflow.sdk import DAG, Param, task

with DAG(
    dag_id="xcom_sizes",
    schedule=None,
    start_date=pendulum.datetime(2026, 1, 1, tz="UTC"),
    catchup=False,
    params={"sizes": Param([1_000, 100_000, 1_000_000, 10_000_000, 50_000_000], type="array")},
    tags=["lab170"],
):

    @task
    def sizes(params=None) -> list[int]:
        """The sizes to try, from the run's parameter."""
        return [int(n) for n in params["sizes"]]

    @task(retries=0)
    def push(size: int) -> str:
        """Return a random text of `size` characters: Airflow stores it as this copy's XCom."""
        return base64.b64encode(os.urandom(size))[:size].decode()  # 4 characters per 3 bytes

    @task(retries=0)
    def pull(value: str) -> dict:
        """Receive one text through XCom; hand on only its length (a small XCom)."""
        started = time.perf_counter()
        length = len(value)
        return {"chars": length, "seconds_in_task": round(time.perf_counter() - started, 4)}

    pull.expand(value=push.expand(size=sizes()))
