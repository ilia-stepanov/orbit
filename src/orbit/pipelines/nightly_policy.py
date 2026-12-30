"""The nightly DAG's rules for failure, in Airflow's own terms ('Retries, alerts and limits').

pipelines/dags/nightly.py imports this module. It turns the decisions of
orbit.pipelines.failures (which needs no Airflow) into the objects Airflow asks for:

    from orbit.pipelines import nightly_policy
    DAG(..., default_args=nightly_policy.task_defaults(), deadline=nightly_policy.run_deadline())

What the module does:
    1. Settings from the environment (with their defaults for the real night): how many
       retries, the first pause and its cap, the time limit of one try, the deadline of a run,
       the pool of the tasks that work on the lake. Practice runs shorten them.
    2. NightlyRetryPolicy: Airflow 3.4.1 asks a task's retry_policy, in the worker, what to do
       with the error that ended the try. Ours reads the step's exit code from StepFailed
       and answers with failures.decide(): RetryDecision.fail() (give up now, whatever retries
       are left) or RetryDecision.retry() (try again after the usual pause). An error of our
       own code (a ValueError: a day that is not a day) gives up too; anything else, such as a
       try stopped by its time limit, keeps Airflow's own rule (retry while retries are left).
    3. OnCallNotifier: a notifier (Airflow's class for "tell someone") used as two callbacks.
       on_retry_callback writes a line into data/logs/alerts.jsonl and tells nobody;
       on_failure_callback, which Airflow calls only when a task has failed for good (no retry
       left, or the policy gave up), posts the alert to ORBIT_ALERT_URL too.
    4. deadline_missed(): the callback of the run's Deadline Alert, the Airflow 3 way to notice
       a slow run (SLAs were removed in Airflow 3.0). The triggerer calls it when a run has not
       finished ORBIT_RUN_DEADLINE seconds after it was queued.
    5. task_defaults() and run_deadline(): the settings above, ready for the DAG.

What 'Passing data and waiting for events' changed: `expect` no longer waits for a late file
by failing and being retried 5 times (ORBIT_EXPECT_RETRIES is gone). It is a SENSOR now, which
checks every ORBIT_WAIT_POKE seconds and gives its worker back between checks, for at most
ORBIT_WAIT_TIMEOUT seconds; then it fails with AirflowSensorTimeout, which Airflow never
retries, and the alert says that the file has not come. The timeout (3 h) ends before the
run's deadline (4 h), so that a missing file pages once, as a missing file, with an hour left.

Words used below:
    retry policy     an object that decides, from the error itself, whether a failed try is
                     tried again; without one Airflow retries every error the same way
    exponential backoff  each pause twice as long as the one before (with
                     retry_exponential_backoff=2.0), up to max_retry_delay
    callback         a function that Airflow calls when something happens to a task (it
                     failed, it will be retried); it gets the task's context
    context          a dictionary Airflow hands to callbacks: the task instance (ti), the run
                     (dag_run), the error (exception), the run's parameters (params)...
    notifier         Airflow's class for sending a message; an instance can be a callback
    deadline alert   a time by which a run must have finished, and what to call if it has not
    triggerer        the Airflow program that waits for events; it runs deadline callbacks
    pool             a named number of slots; a task in a pool runs only when it gets a slot
    execution_timeout  the longest one try may run; then Airflow stops it and the try fails
    sensor           a task that waits until something is true, checking now and then
"""

from __future__ import annotations

import asyncio
import os
from datetime import timedelta

from airflow.sdk import (
    AsyncCallback,
    BaseNotifier,
    DeadlineAlert,
    DeadlineReference,
    RetryDecision,
    RetryPolicy,
)

from orbit.pipelines import failures, nightly_steps

# --- 1. Settings ------------------------------------------------------------------------------

# The pool of `orders` and `check`, the tasks that read and write the lake. pipelines/airflow.sh
# init creates it with ORBIT_LAKE_SLOTS slots (4 by default).
LAKE_POOL = "orbit_lake"


def _number(name: str, default: float, env: dict[str, str] | None = None) -> float:
    """The environment variable `name` as a number, or `default` when it is not set."""
    env = os.environ if env is None else env
    return float(env.get(name) or default)


def settings(env: dict[str, str] | None = None) -> dict:
    """The failure settings of the nightly DAG, from the environment of pipelines/airflow.sh.

    ORBIT_RETRIES          retries of a task after its first try            (default 3)
    ORBIT_WAIT_POKE        seconds between two checks of `expect` for the   (default 300)
                           day's file
    ORBIT_WAIT_TIMEOUT     seconds `expect` waits for the file in all,      (default 10800:
                           counted from its first check                       02:00 + 3 h)
    ORBIT_RETRY_DELAY      seconds of the first pause                       (default 300)
    ORBIT_MAX_RETRY_DELAY  the longest pause, in seconds                    (default 3600)
    ORBIT_TASK_TIMEOUT     seconds one try may run before it is stopped     (default 1800)
    ORBIT_RUN_DEADLINE     seconds after a run was queued by which it must  (default 14400:
                           have finished, or a person is told                 02:00 + 4 h)
    lake_pool is always LAKE_POOL; its size is set by pipelines/airflow.sh init.
    """
    return {
        "retries": int(_number("ORBIT_RETRIES", 3, env)),
        "wait_poke": timedelta(seconds=_number("ORBIT_WAIT_POKE", 300, env)),
        "wait_timeout": timedelta(seconds=_number("ORBIT_WAIT_TIMEOUT", 10800, env)),
        "retry_delay": timedelta(seconds=_number("ORBIT_RETRY_DELAY", 300, env)),
        "max_retry_delay": timedelta(seconds=_number("ORBIT_MAX_RETRY_DELAY", 3600, env)),
        "timeout": timedelta(seconds=_number("ORBIT_TASK_TIMEOUT", 1800, env)),
        "deadline": timedelta(seconds=_number("ORBIT_RUN_DEADLINE", 14400, env)),
        "lake_pool": LAKE_POOL,
    }


def day_of(params, dag_run) -> str:
    """The day of data of a run: nightly_steps.pick_day() with the run's own dates.

    In:  the run's parameters (params) and the run (dag_run), as Airflow hands them to a task.
    Out: the day, YYYY-MM-DD ('Run for a date: backfill and catchup' explains the order).
    """
    run_type = getattr(dag_run.run_type, "value", dag_run.run_type)  # "backfill", "manual"...
    return nightly_steps.pick_day(
        (params or {}).get("day"),
        dag_run.run_after,
        nightly_steps.Settings.from_env(),
        interval_end=dag_run.data_interval_end,  # None for a run without a data interval
        run_type=str(run_type),
        logical_date=dag_run.logical_date,  # None for a run started by hand without one
    )


# --- 2. The retry policy ----------------------------------------------------------------------


class NightlyRetryPolicy(RetryPolicy):
    """Retry or give up, from the failed step's exit code (failures.decide)."""

    def evaluate(self, exception, try_number, max_tries, context=None):
        """Airflow's question after a failed try: what now?

        In:  the error that ended the try; the try's number (1 = first); the most tries the
             task may have; the task's context.
        Out: RetryDecision.fail(reason): give up now, even if retries are left;
             RetryDecision.retry(reason=...): try again after the task's usual pause (and
             only while retries are left: a policy can stop retries early, never add some);
             RetryDecision.default(): Airflow's own rule.
        """
        if isinstance(exception, nightly_steps.StepFailed):
            verdict = failures.decide(exception.step, exception.code)
            if verdict.action == failures.GIVE_UP:
                return RetryDecision.fail(reason=verdict.reason)
            return RetryDecision.retry(reason=verdict.reason)
        if isinstance(exception, ValueError):  # our own refusal: a bad day, an unknown step
            return RetryDecision.fail(reason=f"a mistake in the run's settings: {exception}")
        return RetryDecision.default()  # a time limit, a crash in Airflow: the usual retries

    def serialize(self) -> dict:
        """What Airflow stores about the policy: only its name (it is rebuilt from this file)."""
        return {"__type": "NightlyRetryPolicy"}


# --- 3. Callbacks: who hears about a failure --------------------------------------------------


def alert_from_context(context, kind: str) -> dict:
    """Build the alert of `kind` ("retry" or "gave_up") from a task's context.

    In:  Airflow's context of the failed try; the kind of alert.
    Out: a dictionary for failures.send(): which DAG, run, task, try, day, the exit code and
         the reason, the urgency (page or ticket), the runbook's section, and "notify" (True
         only for a task that gave up: a retry tells nobody).
    """
    ti = context["ti"]
    error = context.get("exception")
    step = ti.task_id
    code = getattr(error, "code", None)  # StepFailed carries the exit code
    if code is not None:
        verdict = failures.decide(step, code)
        reason, section = verdict.reason, verdict.runbook
    elif type(error).__name__ == "AirflowSensorTimeout":  # `expect` waited in vain
        reason = "the day's file has not come within the wait (the sensor's timeout)"
        section = "#expect-the-file-has-not-come"
    elif type(error).__name__ == "AirflowTaskTimeout":  # stopped by execution_timeout
        reason = "the try ran longer than its time limit (execution_timeout) and was stopped"
        section = "#a-step-is-too-slow"
    else:
        reason = f"{type(error).__name__}: {error}" if error else "unknown error"
        section = "#a-step-failed-for-another-reason"
    try:
        day = day_of(context.get("params"), context["dag_run"])
    except (KeyError, AttributeError, ValueError):
        day = None  # an alert without its day is better than no alert
    return {
        "kind": kind,
        "dag": ti.dag_id,
        "run": ti.run_id,
        "task": step,
        "try": ti.try_number,
        "tries": ti.max_tries + 1 if ti.max_tries is not None else None,
        "day": day,
        "exit_code": code,
        "reason": reason,
        "urgency": failures.urgency(step) if kind == "gave_up" else "info",
        "runbook": section,
        "notify": kind == "gave_up",
    }


class OnCallNotifier(BaseNotifier):
    """Write (and for a task that gave up, post) an alert. Used as a task callback.

    OnCallNotifier("retry") for on_retry_callback, OnCallNotifier("gave_up") for
    on_failure_callback. Airflow calls the instance with the task's context, and the call
    ends in notify().
    """

    def __init__(self, kind: str):
        super().__init__()
        self.kind = kind

    def notify(self, context):
        """Send the alert built from the context (see alert_from_context)."""
        failures.send(alert_from_context(context, self.kind), nightly_steps.Settings.from_env())


# --- 4. The deadline of a run -----------------------------------------------------------------


def deadline_alert(context: dict | None, seconds) -> dict:
    """The alert for a missed deadline, from the context Airflow hands the callback.

    In:  context: {"dag_run": the run as a dictionary (dag_id, run_id, state, conf ...),
         "deadline": {"deadline_time": ...}}; seconds: the deadline, for the message.
    Out: a dictionary for failures.send(). A run that already FAILED also misses its deadline
         (Airflow removes the deadline only of a run that succeeded in time), but its task has
         already sent "gave up": that alert is only written down, not sent a second time.
    """
    run = (context or {}).get("dag_run") or {}
    conf = run.get("conf") or {}
    failed = run.get("state") == "failed"
    reason = f"the run has not finished {seconds} s after it was queued"
    if failed:
        reason = f"the run failed, and its report is missing {seconds} s after it was queued"
    return {
        "kind": "deadline_missed",
        "dag": run.get("dag_id", "nightly"),
        "run": run.get("run_id"),
        "task": None,
        "day": conf.get("day") if isinstance(conf, dict) else None,
        "reason": reason,
        "urgency": "page",
        "runbook": "#a-run-is-late",
        "notify": not failed,  # a failed run has paged already, through its task
    }


async def deadline_missed(context=None, **kwargs):
    """Called by the triggerer when a run of the nightly DAG has passed its deadline.

    In:  context: Airflow's description of the run and its deadline (see deadline_alert);
         kwargs: what run_deadline() put into the callback (the deadline in seconds).
    Out: nothing; the alert goes to the file and, unless the run had already failed, to
         ORBIT_ALERT_URL. The triggerer runs many waits at once in one loop, so the slow part
         (writing, posting) runs in a thread (asyncio.to_thread) instead of holding the loop.
    """
    alert = deadline_alert(context, kwargs.get("seconds", "?"))
    await asyncio.to_thread(failures.send, alert, nightly_steps.Settings.from_env())


# --- 5. Ready for the DAG ---------------------------------------------------------------------


def task_defaults(env: dict[str, str] | None = None) -> dict:
    """The default_args of the nightly DAG: every task gets these unless it sets its own.

    retries, retry_delay, retry_exponential_backoff=2.0 (each pause about twice the one
    before), max_retry_delay (the cap), execution_timeout (the time limit of one try), the
    retry policy, and the two callbacks.
    """
    s = settings(env)
    return {
        "retries": s["retries"],
        "retry_delay": s["retry_delay"],
        "retry_exponential_backoff": 2.0,
        "max_retry_delay": s["max_retry_delay"],
        "execution_timeout": s["timeout"],
        "retry_policy": NightlyRetryPolicy(),
        "on_retry_callback": OnCallNotifier("retry"),
        "on_failure_callback": OnCallNotifier("gave_up"),
    }


def run_deadline(env: dict[str, str] | None = None) -> DeadlineAlert:
    """The Deadline Alert of a nightly run: finished within ORBIT_RUN_DEADLINE of being queued."""
    seconds = settings(env)["deadline"].total_seconds()
    return DeadlineAlert(
        reference=DeadlineReference.DAGRUN_QUEUED_AT,  # counted from the moment it was queued
        interval=timedelta(seconds=seconds),
        callback=AsyncCallback(deadline_missed, kwargs={"seconds": int(seconds)}),
        name="nightly_report_on_time",
    )
