"""What a failed step of the nightly job means, and who hears about it ('Retries, alerts and limits').

The nightly DAG (pipelines/dags/nightly.py) runs six steps for one day of data. Since 'Retries,
alerts and limits' a failed step is tried again by Airflow, and a person is told only when a
step GIVES UP. This module holds the parts of that which need no Airflow, so that they can be
tested and run from a terminal:

How to run it, from the project folder (~/orbit):

    # Would Airflow try this failure again? (step, exit code) -> retry or give up, and why
    uv run python -m orbit.pipelines.failures classify orders 4

    # The alerts written so far (data/logs/alerts.jsonl), newest last
    uv run python -m orbit.pipelines.failures alerts --last 5

    # A stand-in for the alerting service: receives the alerts the DAG posts to
    # ORBIT_ALERT_URL=http://127.0.0.1:8086/alerts and writes them into a file
    uv run python -m orbit.pipelines.failures receive --port 8086 --out /tmp/received.jsonl

    # Every try of every task of one run, with the wait between two tries (metadata database);
    # one task over the 5 newest runs, with the median waits and time to recover
    uv run python -m orbit.pipelines.failures recoveries --task orders --last 5
    uv run python -m orbit.pipelines.failures tries                 # the newest run
    uv run python -m orbit.pipelines.failures tries --run manual__2026-12-30T08:00:00+00:00

    # Is Airflow itself alive? Asks the api-server's health page; alerts if a part is down
    uv run python -m orbit.pipelines.failures health --url http://127.0.0.1:8080

What the module does:
    1. decide(): turns a failed step's exit code into a Verdict, "retry" or "give up", with a
       reason. A file refused by the data rules (orders, exit code 4) or a problem found by the
       data test (check, exit code 1) gives up at once: running again gives the same answer.
       "The day's file has not come" (expect, exit code 3), a program killed by a signal, and
       every other exit code are worth another try.
    2. urgency(): "page" (wake someone now) when the failed step holds back the day's report,
       which finance reads in the morning; "ticket" (deal with it in working hours) when it
       does not, such as `rides`.
    3. Faults for practice: a file faults.toml in the data folder makes chosen steps fail their
       first tries, or run slowly, on purpose (fault injection), so that retries, alerts and
       deadlines can be seen and measured without breaking anything real.
    4. send(): writes every alert as one line of JSON into data/logs/alerts.jsonl, and posts the
       ones meant for a person to the address in ORBIT_ALERT_URL, if it is set. A retry is only
       written down; a step that gave up, and a run that missed its deadline, are posted.
    5. serve(): a small web server that stands in for an alerting service (PagerDuty, Opsgenie,
       a chat channel): it accepts the posts and writes them into a file. Nothing leaves the
       server.
    6. tries(): reads every try of every task of a run from Airflow's metadata database;
       recoveries(): one task over the newest runs: its tries, the waits between them, and how
       long it took to recover from its first failure.
    7. health(): reads the api-server's health page and alerts when a part of Airflow is down.

Words used below:
    retry         running a failed step again, after a pause
    exit code     the number a program gives back when it ends: 0 = it worked
    alert         a message to a person that something needs them
    page          an alert that wakes the person on call (from the old pagers, small radio
                  receivers that beeped); a "ticket" waits for working hours
    on call       the person whose turn it is to answer alerts, at night too
    runbook       the page of instructions for each kind of alert: docs/runbooks/nightly.md
    webhook       an address on a web server that accepts a message sent by another program
                  (an HTTP POST, a request that carries data)
    JSON          a text format for data: {"step": "orders", "try": 1}
    fault injection  breaking something on purpose, in a controlled way, to see what happens
    signal        a message from the operating system that stops a program (KILL, TERM); a
                  program stopped by signal 9 has the exit code -9 in Python
"""

from __future__ import annotations

import argparse
import json
import os
import statistics
import sys
import time
import tomllib
import urllib.error
import urllib.request
from dataclasses import dataclass
from datetime import UTC, datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import NamedTuple

from orbit.pipelines.nightly_steps import EXIT_REFUSED, NEEDS, PROJECT, Settings, StepFailed

# The exit code of `expect` when the day's file is not there: the same number as
# orbit.pipelines.landing.EXIT_MISSING (a test checks). Written here so that this module, which
# the DAG file imports, does not import the landing module and the libraries behind it.
EXIT_MISSING = 3

# The two verdicts.
RETRY = "retry"
GIVE_UP = "give up"

# The runbook: the page whoever is on call reads first. Each alert names its section.
RUNBOOK = "docs/runbooks/nightly.md"


class Verdict(NamedTuple):
    """What to do after a failed try: action is RETRY or GIVE_UP; reason says why, in words."""

    action: str
    reason: str
    runbook: str  # the section of the runbook for this failure, such as "#orders-refused"


# --- 1. Retry or give up --------------------------------------------------------------------

# Failures that running the step again cannot cure: give up at the first try.
GIVE_UP_AT_ONCE = {
    ("orders", EXIT_REFUSED): (
        (
            "the day's file was refused by the data rules (too many broken rows, or a wrong "
            "header); running again gives the same answer"
        ),
        "#orders-refused-the-file",
    ),
    ("check", 1): (
        "the data test found a problem in the lake; running again finds it again",
        "#check-found-a-problem",
    ),
}

# Failures worth another try, with a reason that says why.
RETRY_REASONS = {
    ("expect", EXIT_MISSING): (
        "the day's file has not come yet; the partner may still send it",
        "#expect-the-file-has-not-come",
    ),
}


def decide(step: str, code: int) -> Verdict:
    """Retry or give up, for a step that ended with exit code `code`.

    In:  the step's name (a key of NEEDS) and its exit code (negative: killed by that signal).
    Out: a Verdict. Unknown failures are retried: a passing problem (a busy source, a network
         hiccup, a full disk that someone cleans) is the usual cause, and retries are capped,
         so a failure that does not pass still ends with an alert.
    """
    if code < 0:
        return Verdict(
            RETRY,
            f"the program was stopped by signal {-code} (killed, out of memory, a timeout)",
            "#a-step-failed-for-another-reason",
        )
    if (step, code) in GIVE_UP_AT_ONCE:
        reason, section = GIVE_UP_AT_ONCE[(step, code)]
        return Verdict(GIVE_UP, reason, section)
    if (step, code) in RETRY_REASONS:
        reason, section = RETRY_REASONS[(step, code)]
        return Verdict(RETRY, reason, section)
    return Verdict(
        RETRY,
        f"exit code {code}: the cause may pass (a busy source, the network, a full disk)",
        "#rides-failed" if step == "rides" else "#a-step-failed-for-another-reason",
    )


# --- 2. How urgent ----------------------------------------------------------------------------


def holds_back(step: str) -> set[str]:
    """The step and every step below it in NEEDS: what does not run when `step` fails."""
    below, todo = {step}, [step]
    while todo:
        current = todo.pop()
        for other, needs in NEEDS.items():
            if current in needs and other not in below:
                below.add(other)
                todo.append(other)
    return below


def urgency(step: str | None) -> str:
    """ "page" when a failure of `step` leaves the day without its report, else "ticket".

    The report (and its marker _SUCCESS) is what finance and the jobs after ours read in the
    morning: a step on its path is worth waking someone. `rides` is on no path to the report:
    the report is written anyway, so its failure can wait for working hours. A failure that
    belongs to no step (a missed deadline) is a page.
    """
    if step is None or step not in NEEDS:
        return "page"
    return "page" if "report" in holds_back(step) else "ticket"


# --- 3. Faults for practice -------------------------------------------------------------------

# The file of faults, in the data folder (ORBIT_DATA). An example, to make `orders` fail its
# first two tries with exit code 1, and `report` wait 40 seconds before it starts:
#
#     [orders]
#     fail_tries = 2      # tries 1 and 2 fail, try 3 runs normally
#     code = 1            # the exit code of a failed try
#     days = ["2018-08-05"]   # only on these days (leave it out: every day)
#
#     [report]
#     sleep = 40          # seconds to wait before the step runs: a slow run
FAULTS_FILE = "faults.toml"


@dataclass(frozen=True)
class Fault:
    """A failure made on purpose for one step (see FAULTS_FILE)."""

    fail_tries: int = 0  # the first this-many tries fail
    code: int = 1  # with this exit code
    sleep: float = 0.0  # seconds to wait first (every try)
    days: tuple[str, ...] = ()  # only on these days; empty = every day


def load_faults(settings: Settings) -> dict[str, Fault]:
    """The faults of the data folder's faults.toml, by step; {} when there is no such file."""
    path = settings.data / FAULTS_FILE
    if not path.exists():
        return {}
    found = {}
    for step, values in tomllib.loads(path.read_text()).items():
        if step not in NEEDS:
            raise ValueError(f"{path}: {step} is not a step (the steps are {', '.join(NEEDS)})")
        found[step] = Fault(
            fail_tries=int(values.get("fail_tries", 0)),
            code=int(values.get("code", 1)),
            sleep=float(values.get("sleep", 0.0)),
            days=tuple(values.get("days", ())),
        )
    return found


def apply_fault(step: str, day: str, settings: Settings, try_number: int) -> None:
    """Make this try of `step` slow or failed if faults.toml says so; else do nothing.

    In:  the step, the day of data, the settings (for the data folder), the try (1 = first).
    Out: nothing, or StepFailed(step, fault.code) for a try that must fail. Called by the DAG
         before the real step, so a failed try never touches the data.
    """
    fault = load_faults(settings).get(step)
    if fault is None or (fault.days and day not in fault.days):
        return
    if fault.sleep:
        print(f"fault: {step} waits {fault.sleep:g} s first (faults.toml)", flush=True)
        time.sleep(fault.sleep)
    if try_number <= fault.fail_tries:
        print(f"fault: try {try_number} of {step} fails with exit code {fault.code}", flush=True)
        raise StepFailed(step, fault.code)


# --- 4. Alerts --------------------------------------------------------------------------------


def alerts_path(settings: Settings) -> Path:
    """The file every alert is written to: data/logs/alerts.jsonl (one JSON object a line)."""
    return settings.logs / "alerts.jsonl"


def alert_url(env: dict[str, str] | None = None) -> str:
    """Where alerts for a person are posted: ORBIT_ALERT_URL, or "" (only the file)."""
    env = os.environ if env is None else env
    return env.get("ORBIT_ALERT_URL", "")


def alert_text(alert: dict) -> str:
    """The alert in one line, the way a person reads it on a phone at 3 a.m.

    Example: "[PAGE] nightly: orders gave up after 1 of 4 tries, day 2018-01-01: the day's
    file was refused by the data rules ... Runbook: docs/runbooks/nightly.md#orders-refused..."
    """
    tries = f" after {alert['try']} of {alert['tries']} tries" if alert.get("tries") else ""
    what = {
        "gave_up": f"{alert.get('task')} gave up{tries}",
        "retry": f"{alert.get('task')} failed try {alert.get('try')}, will retry",
        "deadline_missed": "run is late",
        "airflow_unhealthy": "Airflow is not healthy",
    }.get(alert.get("kind"), str(alert.get("kind")))
    day = f", day {alert['day']}" if alert.get("day") else ""
    return (
        f"[{alert.get('urgency', 'page').upper()}] {alert.get('dag', 'nightly')}: {what}{day}: "
        f"{alert.get('reason', '')}. Runbook: {RUNBOOK}{alert.get('runbook', '')}"
    )


def send(alert: dict, settings: Settings, url: str | None = None, timeout: float = 5.0) -> dict:
    """Write one alert into the alerts file, and post it to `url` if it is meant for a person.

    In:  the alert (a dictionary; its key "notify" says whether a person must hear about it);
         the settings (for the data folder); the address to post to (None = alert_url());
         how many seconds to wait for the receiver.
    Out: the alert as written, with the moment ("at"), its text, and "delivered": True when
         the receiver accepted it, False when posting failed, None when it was not posted.
    An alert that cannot be posted is still in the file, and the failure to post is printed
    into the task's log: a broken alerting service must never fail the pipeline itself.
    """
    url = alert_url() if url is None else url
    alert = {"at": datetime.now(UTC).isoformat(timespec="milliseconds"), **alert}
    alert["text"] = alert_text(alert)
    alert["delivered"] = None
    if alert.get("notify") and url:
        body = json.dumps(alert, default=str).encode()
        request = urllib.request.Request(
            url, data=body, headers={"Content-Type": "application/json"}, method="POST"
        )
        try:
            with urllib.request.urlopen(request, timeout=timeout):
                alert["delivered"] = True
        except (urllib.error.URLError, OSError) as error:
            alert["delivered"] = False
            print(f"alert not delivered to {url}: {error}", file=sys.stderr)
    path = alerts_path(settings)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a") as file:  # "a": append; one short line is written in one piece
        file.write(json.dumps(alert, default=str) + "\n")
    print(alert["text"], flush=True)  # into the task's log too
    return alert


def read_alerts(path: Path) -> list[dict]:
    """Every alert of an alerts file, oldest first ([] when there is no file yet)."""
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


# --- 5. A stand-in alert receiver -------------------------------------------------------------


def serve(port: int, out: Path) -> None:
    """Accept alerts posted to http://127.0.0.1:PORT/... and append each one to `out`.

    Stands in for an alerting service, which would route the alert to the person on call (a
    phone call, an app, a chat channel). Runs until Ctrl+C. Listens on this computer only.
    """
    out.parent.mkdir(parents=True, exist_ok=True)

    class Receiver(BaseHTTPRequestHandler):
        def do_POST(self):  # the name do_POST is fixed by http.server
            length = int(self.headers.get("Content-Length") or 0)
            alert = json.loads(self.rfile.read(length) or b"{}")
            alert["received"] = datetime.now(UTC).isoformat(timespec="milliseconds")
            with out.open("a") as file:
                file.write(json.dumps(alert) + "\n")
            print(alert.get("text", alert), flush=True)
            self.send_response(204)  # 204: accepted, nothing to send back
            self.end_headers()

        def log_message(self, *args):  # no access log line per request: the alert is printed
            pass

    server = ThreadingHTTPServer(("127.0.0.1", port), Receiver)
    print(f"receiving alerts on http://127.0.0.1:{port}/alerts, writing them to {out}", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


# --- 6. Every try of a run, from the metadata database ----------------------------------------

# Airflow 3.4.1 keeps one row per TRY in task_instance (working_set is true only for the newest
# try of each task). LAG() looks at the row before in the same task: the wait between two tries
# is the start of this try minus the end of the try before.
TRIES_SQL = """
SELECT task_id, try_number, state, start_date, end_date, duration, retry_reason,
       EXTRACT(EPOCH FROM start_date - LAG(end_date) OVER w) AS waited
FROM task_instance
WHERE dag_id = %(dag)s AND run_id = %(run)s
WINDOW w AS (PARTITION BY task_id ORDER BY try_number)
ORDER BY start_date NULLS LAST, task_id, try_number
"""


def tries(run_id: str | None = None, dag: str = "nightly") -> tuple[str, list[dict]]:
    """Every try of every task of one run: (the run's id, one dictionary per try).

    In:  the run's id (None = the newest run of the DAG); the DAG's id.
    Out: keys task_id, try_number, state, start_date, end_date, duration (seconds),
         retry_reason (what the retry policy said), waited (seconds since the try before
         ended; None for a first try).
    """
    from orbit.pipelines import airflow_setup

    with airflow_setup._connect(airflow_setup.database_name()) as conn:
        if run_id is None:
            row = conn.execute(
                "SELECT run_id FROM dag_run WHERE dag_id = %s ORDER BY id DESC LIMIT 1", (dag,)
            ).fetchone()
            if row is None:
                raise SystemExit(f"no run of {dag} in the metadata database yet")
            run_id = row[0]
        cursor = conn.execute(TRIES_SQL, {"dag": dag, "run": run_id})
        names = [c.name for c in cursor.description]
        return run_id, [dict(zip(names, r, strict=True)) for r in cursor.fetchall()]


def print_tries(run_id: str, rows: list[dict]) -> None:
    """Print the tries as a table, in the order they started."""
    print(f"run {run_id}")
    print(f"{'task':8s} {'try':>3s}  {'state':15s} {'started':12s} {'seconds':>7s}  waited  reason")
    for r in rows:
        start = "-" if r["start_date"] is None else f"{r['start_date']:%H:%M:%S.%f}"[:12]
        secs = "-" if r["duration"] is None else f"{r['duration']:.2f}"
        waited = "" if r["waited"] is None else f"{float(r['waited']):6.1f}"
        print(
            f"{r['task_id']:8s} {r['try_number']:3d}  {r['state'] or '-':15s} {start:12s}"
            f" {secs:>7s}  {waited:>6s}  {(r['retry_reason'] or '')[:70]}"
        )


# One task over the newest runs of a DAG: how many tries it took, the waits between them, and
# the time to recover: from the end of its first failed try to the end of the try that
# succeeded (None when it never failed, or never succeeded). array_agg(... ORDER BY ...)
# gathers the waits of one run into a list, in the order of the tries.
RECOVERIES_SQL = """
WITH runs AS (
    SELECT run_id FROM dag_run WHERE dag_id = %(dag)s ORDER BY id DESC LIMIT %(last)s
),
t AS (
    SELECT t.run_id, t.try_number, t.state, t.start_date, t.end_date,
           EXTRACT(EPOCH FROM t.start_date - LAG(t.end_date) OVER w) AS waited
    FROM task_instance t JOIN runs USING (run_id)
    WHERE t.dag_id = %(dag)s AND t.task_id = %(task)s AND t.start_date IS NOT NULL
    WINDOW w AS (PARTITION BY t.run_id ORDER BY t.try_number)
)
SELECT run_id, count(*) AS tries,
       bool_or(state = 'success') AS succeeded,
       array_agg(round(waited::numeric, 1) ORDER BY try_number)
           FILTER (WHERE waited IS NOT NULL) AS waits,
       EXTRACT(EPOCH FROM max(end_date) FILTER (WHERE state = 'success')
                        - min(end_date) FILTER (WHERE state <> 'success')) AS recovered_after
FROM t GROUP BY run_id ORDER BY run_id
"""


def recoveries(task: str, last: int = 5, dag: str = "nightly") -> list[dict]:
    """One row per run (the newest `last` runs): tries of `task`, waits, time to recover."""
    from orbit.pipelines import airflow_setup

    with airflow_setup._connect(airflow_setup.database_name()) as conn:
        cursor = conn.execute(RECOVERIES_SQL, {"dag": dag, "task": task, "last": last})
        names = [c.name for c in cursor.description]
        return [dict(zip(names, r, strict=True)) for r in cursor.fetchall()]


def print_recoveries(task: str, rows: list[dict]) -> None:
    """Print the runs, then the medians of the waits after try 1, after try 2... and of recovery."""
    print(f"{'run':42s} tries  ok     waits (s)            recovered after (s)")
    for r in rows:
        waits = ", ".join(str(w) for w in (r["waits"] or []))
        rec = "" if r["recovered_after"] is None else f"{float(r['recovered_after']):.1f}"
        print(f"{r['run_id']:42s} {r['tries']:5d}  {r['succeeded']!s:5s}  {waits:20s} {rec}")
    by_try: dict[int, list[float]] = {}
    for r in rows:
        for n, wait in enumerate(r["waits"] or [], start=1):
            by_try.setdefault(n, []).append(float(wait))
    for n, waits in sorted(by_try.items()):
        print(f"median wait after try {n}: {statistics.median(waits):.1f} s ({len(waits)} runs)")
    done = [float(r["recovered_after"]) for r in rows if r["recovered_after"] is not None]
    if done:
        print(
            f"median time to recover ({task}): {statistics.median(done):.1f} s ({len(done)} runs)"
        )


# --- 7. Is Airflow itself alive? ---------------------------------------------------------------


def health(url: str, settings: Settings, notify_url: str | None = None) -> int:
    """Ask the api-server's health page; alert and return 1 if any part is not healthy.

    In:  the api-server's address (http://127.0.0.1:8080); the settings (for the alerts file);
         where to post the alert (None = ORBIT_ALERT_URL).
    Out: 0 when the metadata database, the scheduler, the triggerer and the dag-processor all
         say "healthy"; 1 otherwise, after an alert. If the api-server does not answer at all,
         that is an alert too. Meant to be run from OUTSIDE Airflow (a timer on another
         machine): an alert system cannot report its own death.
    """
    try:
        with urllib.request.urlopen(f"{url}/api/v2/monitor/health", timeout=10) as answer:
            report = json.load(answer)
    except (urllib.error.URLError, OSError, ValueError) as error:
        report = {"api-server": {"status": f"no answer ({error})"}}
    sick = {
        part: info.get("status")
        for part, info in report.items()
        if isinstance(info, dict) and info.get("status") != "healthy"
    }
    for part, info in report.items():
        if isinstance(info, dict):
            beat = (
                info.get("latest_scheduler_heartbeat")
                or info.get("latest_triggerer_heartbeat")
                or info.get("latest_dag_processor_heartbeat")
                or ""
            )
            print(f"{part:14s} {info.get('status')}  {beat}")
    if not sick:
        return 0
    send(
        {
            "kind": "airflow_unhealthy",
            "urgency": "page",
            "notify": True,
            "reason": ", ".join(f"{p} ({s})" for p, s in sick.items()),
            "runbook": "#airflow-itself-is-down",
        },
        settings,
        notify_url,
    )
    return 1


# --- The terminal -----------------------------------------------------------------------------


def main(argv: list[str] | None = None) -> int:
    """The command line: classify, alerts, receive, tries, health."""
    parser = argparse.ArgumentParser(description="Failures of the nightly job, and alerts.")
    sub = parser.add_subparsers(dest="command", required=True)
    c = sub.add_parser("classify", help="retry or give up, for a step and its exit code")
    c.add_argument("step", choices=list(NEEDS))
    c.add_argument("code", type=int)
    a = sub.add_parser("alerts", help="the alerts written so far")
    a.add_argument("--last", type=int, default=10, help="how many, newest last")
    a.add_argument("--file", type=Path, help="another alerts file (default: data/logs/...)")
    r = sub.add_parser("receive", help="a stand-in alert receiver on this computer")
    r.add_argument("--port", type=int, default=8086)
    r.add_argument("--out", type=Path, default=PROJECT / "data" / "logs" / "received.jsonl")
    t = sub.add_parser("tries", help="every try of every task of one run")
    t.add_argument("--run", help="the run's id (default: the newest run)")
    t.add_argument("--dag", default="nightly")
    v = sub.add_parser("recoveries", help="one task over the newest runs: tries, waits")
    v.add_argument("--task", default="orders")
    v.add_argument("--last", type=int, default=5, help="how many of the newest runs")
    v.add_argument("--dag", default="nightly")
    h = sub.add_parser("health", help="is every part of Airflow healthy?")
    h.add_argument("--url", default="http://127.0.0.1:8080", help="the api-server")
    args = parser.parse_args(argv)
    settings = Settings.from_env()

    if args.command == "classify":
        verdict = decide(args.step, args.code)
        print(f"{verdict.action}: {verdict.reason} (runbook {RUNBOOK}{verdict.runbook})")
        print(f"urgency if it gives up: {urgency(args.step)}")
    elif args.command == "alerts":
        for alert in read_alerts(args.file or alerts_path(settings))[-args.last :]:
            sent = {True: "posted", False: "NOT posted", None: "file only"}[alert["delivered"]]
            print(f"{alert['at']}  {sent:10s}  {alert['text']}")
    elif args.command == "receive":
        serve(args.port, args.out)
    elif args.command == "tries":
        print_tries(*tries(args.run, args.dag))
    elif args.command == "recoveries":
        print_recoveries(args.task, recoveries(args.task, args.last, args.dag))
    else:
        return health(args.url, settings)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
