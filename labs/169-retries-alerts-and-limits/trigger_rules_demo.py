"""Trigger rules on a tiny DAG: which tasks run after a failure, and is the run red or green?

'Retries, alerts and limits' uses this file to show what a trigger rule changes. It is NOT in
pipelines/dags/, so the real Airflow never schedules it: it is run once, by hand, in one
process, with `airflow dags test` and the option -f (read the DAG from this file):

    pipelines/airflow.sh dags test trigger_rules_plain -f labs/169-retries-alerts-and-limits/trigger_rules_demo.py
    pipelines/airflow.sh dags test trigger_rules_teardown -f labs/169-retries-alerts-and-limits/trigger_rules_demo.py

The last line of each says the run's state (state=failed or state=success).

What the file does:
    1. fail() and work(): a task that always fails, and one that prints a line.
    2. build(dag_id, teardown): the same six tasks in two DAGs:
           load (always fails) -> report (all_success) -> cleanup (all_done)
           load -> alert (one_failed: runs only when something above it failed)
           load -> fallback (all_failed), and fallback -> after_fallback (none_failed)
       In trigger_rules_plain, cleanup is an ordinary task with trigger_rule all_done; in
       trigger_rules_teardown it is a teardown task (as_teardown()), which Airflow leaves out
       when it decides the state of the run.

Words used below:
    trigger rule     when a task may start, from the final states of the tasks it needs:
                     all_success (all succeeded, the default), all_done (all finished, in any
                     state), one_failed (at least one failed), all_failed, none_failed (none
                     failed: success or skipped)...
    leaf             a task that no other task needs (the end of an arrow chain)
    run state        Airflow marks a run failed if a leaf failed or was upstream_failed, and
                     success when every leaf succeeded or was skipped
    teardown task    a cleaning task that runs after the work even when it failed, and does
                     not count when Airflow decides whether the run failed
"""

import pendulum
from airflow.providers.standard.operators.python import PythonOperator
from airflow.sdk import DAG, TriggerRule


def fail():
    """A task that always fails (like a load whose file was refused)."""
    raise RuntimeError("load failed on purpose")


def work(name):
    """A task that only says it ran."""
    print(f"{name} ran")


def build(dag_id, teardown):
    """One demo DAG; teardown=True makes `cleanup` a teardown task instead of all_done."""
    with DAG(
        dag_id=dag_id,
        schedule=None,  # never on a schedule: only by hand
        start_date=pendulum.datetime(2026, 1, 1, tz="UTC"),
        catchup=False,
    ) as dag:
        load = PythonOperator(task_id="load", python_callable=fail, retries=0)

        def task(task_id, rule):
            return PythonOperator(
                task_id=task_id, python_callable=work, op_args=[task_id], trigger_rule=rule
            )

        report = task("report", TriggerRule.ALL_SUCCESS)
        cleanup = task("cleanup", TriggerRule.ALL_DONE)
        alert = task("alert", TriggerRule.ONE_FAILED)
        fallback = task("fallback", TriggerRule.ALL_FAILED)
        after_fallback = task("after_fallback", TriggerRule.NONE_FAILED)
        if teardown:
            cleanup = cleanup.as_teardown()  # left out of the run's state
        load >> report >> cleanup
        load >> alert
        load >> fallback >> after_fallback
    return dag


plain = build("trigger_rules_plain", teardown=False)
teardown = build("trigger_rules_teardown", teardown=True)
