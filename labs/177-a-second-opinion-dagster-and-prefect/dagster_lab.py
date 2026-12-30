"""Run Orbit's nightly job in Dagster and measure it next to Airflow ('A second opinion: Dagster and Prefect').

Dagster is NOT installed in the project. Every command runs with `uv run --with ...`, which
adds Dagster to the project's environment for that one command only:

    DG="uv run --with dagster==1.13.35 --with dagster-webserver==1.13.35 --with dagster-dbt==0.29.35 --with dagster-postgres==0.29.35"
    export DAGSTER_HOME=$PWD/data/dagster ORBIT_DATA=/tmp/orbit-177 ORBIT_TODAY=2018-08-11
    L=labs/177-a-second-opinion-dagster-and-prefect

    $DG python $L/dagster_lab.py setup              # database `dagster`, dagster.yaml, dbt parse, pool
    $DG python $L/dagster_lab.py setup --threads    # the same, the daemon starting 4 queued runs at once
    $DG python $L/dagster_lab.py start              # dagster dev in the background (port DAGSTER_PORT,
                                                    # default 3000); seconds until it is ready
    $DG python $L/dagster_lab.py memory             # memory of its processes (and Airflow's, if up)
    $DG python $L/dagster_lab.py peak --seconds 80  # the highest memory while something runs
    $DG python $L/dagster_lab.py runs 2018-08-03 2018-08-04 2018-08-05   # one run per day, timed
    $DG python $L/dagster_lab.py runs 2018-08-03 --job nightly_job_in_process
    $DG python $L/dagster_lab.py events last        # the story of the newest run, step by step
    $DG python $L/dagster_lab.py reexecute RUN_ID   # run again what failed in that run
    $DG python $L/dagster_lab.py sensor orders_file_arrived on           # or off
    $DG python $L/dagster_lab.py backfill 2018-08-01 2018-08-10          # an asset backfill, timed
    $DG python $L/dagster_lab.py warehouse --runs 3 # the dbt assets, timed; and plain dbt build
    $DG python $L/dagster_lab.py graph              # the asset graph, as the web page draws it
    $DG python $L/dagster_lab.py stop
    uv run python $L/dagster_lab.py loc             # lines of code: Airflow's files against ours

Settings (environment variables): DAGSTER_HOME (required), DAGSTER_DB (default `dagster`),
DAGSTER_PORT (3000), ORBIT_DATA, ORBIT_TODAY, POSTGRES_DB (the shop's database; default the
one of .env), ORBIT_WAREHOUSE_DIR (the dbt project; default warehouse/), ORBIT_RETRY_DELAY
(seconds before the first retry; 300), ORBIT_DAGSTER_EXECUTOR=in_process (every run without
its own executor runs its steps in one process), ORBIT_DAGSTER_PREPARE=1 (dbt parse in every
process, as dagster-dbt's documentation does it under `dagster dev`).

What the script does:
    1. setup: creates the PostgreSQL database for Dagster's history (DAGSTER_DB, default
       `dagster`; never the shop's `orbit`), writes $DAGSTER_HOME/dagster.yaml (that database,
       at most 10 runs at once, telemetry off, pool slots freed after a failed run), runs `dbt
       parse` so that the dbt manifest exists, and gives the pool orbit_lake 4 slots.
    2. start / stop: starts `dagster dev` (web page + daemon + code server) as a background
       process group, in DAGSTER_HOME as its working folder. Why there: Dagster loads the file
       .env of the folder it starts in, and its values WIN over the shell's variables (we saw
       POSTGRES_DB=orbit_177 become `orbit`). DAGSTER_HOME has no .env. start waits until the
       web page answers AND the code is loaded, and prints both times. stop: TERM, then KILL.
    3. memory: the memory of every process of Dagster's group, and of Airflow's four groups if
       Airflow is running, as PSS (memory shared by several processes counted in equal parts),
       with the plain sum of RSS next to it.
    4. runs: for each day, starts one run of nightly_job through the web page's GraphQL API (as
       a click would), waits for it, and reads its events from Dagster's history: how long the
       run took, how long it waited to start, the steps' own time, and the gaps between steps.
       events prints one run's story; reexecute runs again what failed in a run; sensor
       switches a sensor on or off.
    5. backfill: an ASSET backfill of the night's assets over a range of days (the daemon
       starts one run per day, at most 10 at once), and the time from the request to the last
       run's end.
    6. warehouse: runs warehouse_job (every dbt asset) and times it, then times `dbt build`
       without Dagster, the same way.
    7. graph: asks the web page's API for every asset, what it is made from, and its checks:
       the lineage that the web page draws.
    8. loc: counts the lines of code (no comments, no docstrings, no empty lines) of Airflow's
       DAG files and helpers against nightly_assets.py.

Words used below:
    GraphQL         a way to ask a web server for exactly the fields you want, in one request;
                    Dagster's web page talks to its server this way, and so can a script
    run_id          the name of one run, a random id such as 7c1f...
    event log       Dagster's record of everything that happened in a run, one event per line:
                    RUN_START, STEP_START, STEP_SUCCESS, ASSET_MATERIALIZATION, RUN_SUCCESS ...
    step            one op of a run: one asset (or one check) here
    RSS             resident set size: memory a process really holds in RAM, shared parts
                    included
    PSS             proportional set size: RSS with each shared part divided among the
                    processes that share it; the PSS of a group adds up to its real memory
    median          the middle value of the sorted values
"""

from __future__ import annotations

import argparse
import io
import os
import signal
import statistics
import subprocess
import sys
import time
import tokenize
import urllib.request
from pathlib import Path

LAB = Path(__file__).resolve().parent
PROJECT = LAB.parents[1]  # ~/orbit
DEFS = LAB / "nightly_assets.py"
LOCATION = DEFS.name  # Dagster names the code location after the file
FORBIDDEN = {"orbit", "postgres", "template0", "template1"}

# The packages that `uv run --with` adds for Dagster, at the versions this lab measured.
WITH = [
    "dagster==1.13.35",
    "dagster-webserver==1.13.35",
    "dagster-dbt==0.29.35",
    "dagster-postgres==0.29.35",
]


def home() -> Path:
    """DAGSTER_HOME, Dagster's folder (dagster.yaml, the pid file of `start`, logs)."""
    path = os.environ.get("DAGSTER_HOME")
    if not path:
        raise SystemExit("set DAGSTER_HOME first (for example data/dagster)")
    return Path(path)


def port() -> int:
    """The port of the web page: DAGSTER_PORT, or 3000 (Dagster's default)."""
    return int(os.environ.get("DAGSTER_PORT") or 3000)


# --- 1. setup ----------------------------------------------------------------------------------

DAGSTER_YAML = """\
# Dagster's settings for this lab ('A second opinion: Dagster and Prefect'), written by
# dagster_lab.py setup. Dagster reads this file from DAGSTER_HOME.
storage:                    # runs, events and schedules: PostgreSQL, like Airflow's history
  postgres:
    postgres_db:
      username: {env: POSTGRES_USER}
      password: {env: POSTGRES_PASSWORD}
      hostname: 127.0.0.1
      db_name: %(db)s
      port: 5432
run_coordinator:            # the queue of runs, emptied by the daemon
  module: dagster.core.run_coordinator
  class: QueuedRunCoordinator
  config:
    max_concurrent_runs: 10 # at most 10 runs at once; the others wait in the queue
    dequeue_use_threads: %(threads)s   # start several queued runs at the same moment
    dequeue_num_workers: 4
run_monitoring:
  enabled: true
  free_slots_after_run_end_seconds: 60   # give back pool slots held by a run that died
telemetry:
  enabled: false            # send nothing to Dagster's makers
"""


def setup(threads: bool = False) -> None:
    """Create Dagster's database, write dagster.yaml, make the dbt manifest, size the pool.

    threads=True (--threads) lets the daemon start up to 4 queued runs at the same moment;
    by default it starts them one after the other, as Dagster does out of the box.
    """
    import psycopg
    from psycopg import sql

    from orbit.data.shop_db import connection_settings

    db = os.environ.get("DAGSTER_DB") or "dagster"
    if db in FORBIDDEN:
        raise SystemExit(f"DAGSTER_DB={db}: Dagster's tables must not go into that database")
    # `postgres`: the database that always exists; CREATE DATABASE cannot run in a transaction.
    settings = {**connection_settings(), "dbname": "postgres"}
    with psycopg.connect(**settings, autocommit=True) as conn:
        if not conn.execute("SELECT 1 FROM pg_database WHERE datname = %s", (db,)).fetchone():
            conn.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(db)))
            print(f"created database {db}")
    home().mkdir(parents=True, exist_ok=True)
    yaml = DAGSTER_YAML % {"db": db, "threads": "true" if threads else "false"}
    (home() / "dagster.yaml").write_text(yaml)
    print(f"wrote {home() / 'dagster.yaml'}")
    dbt_parse()
    # The pool of the lake's steps: 4 slots, as Airflow's pool orbit_lake.
    dagster(["instance", "concurrency", "set", "orbit_lake", "4"])


def env() -> dict[str, str]:
    """The environment for Dagster's commands: ours, plus the database settings of .env.

    POSTGRES_USER and POSTGRES_PASSWORD come from the project's .env unless the shell set them
    (dagster.yaml reads them); POSTGRES_DB is NOT taken from .env, so a shell that names a copy
    keeps it. Nothing is printed.
    """
    from orbit.data.shop_db import read_env_file

    out = dict(os.environ)
    for name, value in read_env_file(PROJECT / ".env").items():
        if name in ("POSTGRES_USER", "POSTGRES_PASSWORD"):
            out.setdefault(name, value)
    return out


def dagster(args: list[str], **kwargs) -> subprocess.CompletedProcess:
    """Run `dagster ARGS` with this Python's environment, in DAGSTER_HOME (no .env there)."""
    dagster_cli = Path(sys.executable).parent / "dagster"
    return subprocess.run([str(dagster_cli), *args], cwd=home(), env=env(), check=True, **kwargs)


def warehouse_dir() -> Path:
    """The dbt project the lab builds: ORBIT_WAREHOUSE_DIR, or warehouse/."""
    return Path(os.environ.get("ORBIT_WAREHOUSE_DIR") or PROJECT / "warehouse")


def dbt_target() -> Path:
    """Where dbt writes its manifest for Dagster: $ORBIT_DATA/dagster/dbt-target."""
    data = Path(os.environ.get("ORBIT_DATA") or PROJECT / "data")
    return data / "dagster" / "dbt-target"


def dbt_parse() -> None:
    """`dbt parse` of the warehouse into dbt_target(): the manifest nightly_assets.py reads."""
    dbt = Path(sys.executable).parent / "dbt"
    project = warehouse_dir()
    subprocess.run(
        [str(dbt), "parse", "--project-dir", str(project), "--profiles-dir", str(project),
         "--target-path", str(dbt_target()), "--quiet"],
        cwd=PROJECT, env=env(), check=True,
    )  # fmt: skip
    print(f"dbt manifest: {dbt_target() / 'manifest.json'}")


# --- 2. start / stop ---------------------------------------------------------------------------


def graphql(query: str, variables: dict | None = None) -> dict:
    """Send one GraphQL request to the web page's server and return its "data"."""
    import json

    body = json.dumps({"query": query, "variables": variables or {}}).encode()
    request = urllib.request.Request(
        f"http://127.0.0.1:{port()}/graphql",
        data=body,
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(request, timeout=60) as response:
        answer = json.loads(response.read())
    if answer.get("errors"):
        raise RuntimeError(answer["errors"])
    return answer["data"]


LOCATION_STATUS = """
{ workspaceOrError { ... on Workspace { locationEntries { name loadStatus
    locationOrLoadError { __typename ... on PythonError { message } } } } } }
"""


def start(timeout: float = 180.0) -> None:
    """Start `dagster dev` in the background and wait until the web page and the code are up."""
    pidfile = home() / "dev.pid"
    log = home() / "dev.log"
    # `uv run --with ...` again, for this program alone: the environment that uv made for THIS
    # script is deleted when the script ends, and Dagster starts new Python processes from its
    # environment for every run, long after this script has ended.
    uv_with = [word for package in WITH for word in ("--with", package)]
    began = time.perf_counter()
    # setsid: a process group of its own, so that stop reaches every process it starts.
    process = subprocess.Popen(
        ["setsid", "uv", "run", "--quiet", "--project", str(PROJECT), *uv_with,
         "dagster", "dev", "-f", str(DEFS), "-p", str(port()), "-h", "127.0.0.1"],
        cwd=home(), env=env(), stdout=log.open("w"), stderr=subprocess.STDOUT,
    )  # fmt: skip
    pidfile.write_text(str(process.pid))
    answered = loaded = None
    while time.perf_counter() - began < timeout:
        try:
            urllib.request.urlopen(f"http://127.0.0.1:{port()}/server_info", timeout=2)
            answered = answered or time.perf_counter() - began
            entries = graphql(LOCATION_STATUS)["workspaceOrError"]["locationEntries"]
            entry = next(e for e in entries if e["name"] == LOCATION)
            if entry["loadStatus"] == "LOADED":
                if entry["locationOrLoadError"]["__typename"] == "PythonError":
                    raise SystemExit(entry["locationOrLoadError"]["message"])
                loaded = time.perf_counter() - began
                break
        except (OSError, RuntimeError, StopIteration, KeyError):
            pass
        time.sleep(0.25)
    print(f"web page answers after {answered:.1f} s; code loaded after {loaded:.1f} s")
    print(f"http://127.0.0.1:{port()}   (pid {process.pid}, output in {log})")


def stop() -> None:
    """Send TERM to the process group of `dagster dev`, wait up to 30 s, then KILL."""
    pidfile = home() / "dev.pid"
    if not pidfile.exists():
        print("not running")
        return
    pid = int(pidfile.read_text())
    try:
        os.killpg(pid, signal.SIGTERM)
        for _ in range(60):
            os.killpg(pid, 0)  # raises ProcessLookupError when the group is gone
            time.sleep(0.5)
        os.killpg(pid, signal.SIGKILL)
        print("killed")
    except ProcessLookupError:
        print("stopped")
    pidfile.unlink()


# --- 3. memory ---------------------------------------------------------------------------------


def pss_mb(pid: int) -> float:
    """The PSS of one process in MB, from /proc/PID/smaps_rollup (0 if it has ended).

    PSS (proportional set size) counts memory that several processes share in equal parts:
    Airflow's 32 workers are copies of the scheduler (forked) and share most of their memory,
    so adding their RSS would count the same memory 32 times. PSS adds up to the real total.
    """
    try:
        for line in Path(f"/proc/{pid}/smaps_rollup").read_text().splitlines():
            if line.startswith("Pss:"):
                return int(line.split()[1]) / 1024  # the file gives kB
    except OSError:
        pass
    return 0.0


def group_memory(pgid: int) -> list[tuple[float, float, str]]:
    """Every process of the process group `pgid`: (PSS in MB, RSS in MB, command line)."""
    out = subprocess.run(
        ["ps", "-o", "pid=,rss=,args=", "-g", str(pgid)],
        capture_output=True,
        text=True,
        check=False,  # ps ends with 1 when the group has no process left: then no rows
    ).stdout
    rows = []
    for line in out.splitlines():
        pid, rss, args = line.split(None, 2)
        rows.append((pss_mb(int(pid)), int(rss) / 1024, args[:200]))
    return rows


def name_of(args: str) -> str:
    """A short name for a process of Dagster or Airflow, from its command line."""
    names = [
        ("uv run", "uv"),  # the uv process that started the group and waits for it
        ("dagster_webserver", "webserver"),
        ("dagster._daemon", "daemon"),
        ("code-server start", "code server"),
        ("api grpc", "code server (grpc)"),
        ("resource_tracker", "helper"),
        ("api execute_run", "run worker"),
        ("dagster dev", "dagster dev"),
        ("api-server", "api-server"),
        ("dag-processor", "dag-processor"),
        ("triggerer", "triggerer"),
        ("worker", "worker"),
        ("serve-logs", "serve-logs"),
        ("scheduler", "scheduler"),
    ]
    for word, name in names:
        if word in args:
            return name
    return args.split()[0].rsplit("/", 1)[-1]


def peak(seconds: float) -> None:
    """Sample the memory of every group every 0.5 s for `seconds`; print each group's peak.

    Start it, then start a backfill in another terminal: the peak is what the work costs.
    """
    groups = groups_running()
    best: dict[str, tuple[float, int]] = {}
    end = time.time() + seconds
    while time.time() < end:
        for group, pgid in groups.items():
            rows = group_memory(pgid)
            total = sum(r[0] for r in rows)
            if total > best.get(group, (0.0, 0))[0]:
                best[group] = (total, len(rows))
        time.sleep(0.5)
    for group, (total, count) in best.items():
        print(f"{group}: peak PSS {total:.0f} MB, {count} processes at that moment")


def groups_running() -> dict[str, int]:
    """The process groups to measure: Dagster's (dev.pid) and Airflow's four, if running."""
    groups = {}
    if (home() / "dev.pid").exists():
        groups["dagster dev"] = int((home() / "dev.pid").read_text())
    airflow_run = Path(os.environ.get("AIRFLOW_HOME") or PROJECT / "data/airflow") / "run"
    for pidfile in sorted(airflow_run.glob("*.pid")):
        groups[f"airflow {pidfile.stem}"] = int(pidfile.read_text())
    return groups


def memory() -> None:
    """Print the memory of Dagster's processes, and of Airflow's if its pid files exist."""
    for group, pgid in groups_running().items():
        rows = group_memory(pgid)
        by_name: dict[str, list[float]] = {}
        for pss, _, args in rows:
            by_name.setdefault(name_of(args), []).append(pss)
        parts = ", ".join(f"{n} {sum(v):.0f} ({len(v)})" for n, v in sorted(by_name.items()))
        print(
            f"{group}: PSS {sum(r[0] for r in rows):.0f} MB (RSS added up "
            f"{sum(r[1] for r in rows):.0f} MB) in {len(rows)} processes: {parts}"
        )


# --- 4. runs and their timings -----------------------------------------------------------------


def instance():
    """Dagster's instance (its history), as dagster.yaml in DAGSTER_HOME describes it."""
    os.environ.update({k: v for k, v in env().items() if k.startswith("POSTGRES_")})
    from dagster import DagsterInstance

    return DagsterInstance.get()


LAUNCH = """
mutation($params: ExecutionParams!) { launchRun(executionParams: $params) {
  __typename ... on LaunchRunSuccess { run { runId } } ... on PythonError { message }
  ... on RunConfigValidationInvalid { errors { message } } } }
"""


def launch(job: str, day: str | None = None) -> str:
    """Ask the web page's server for a run of `job` (for one day, if given); return its id."""
    params = {
        "selector": {
            "repositoryLocationName": LOCATION,
            "repositoryName": "__repository__",
            "jobName": job,
        },
        "executionMetadata": {"tags": [{"key": "dagster/partition", "value": day}] if day else []},
    }
    answer = graphql(LAUNCH, {"params": params})["launchRun"]
    if answer["__typename"] != "LaunchRunSuccess":
        raise RuntimeError(answer)
    return answer["run"]["runId"]


def wait(run_ids: list[str], timeout: float = 1800.0) -> None:
    """Wait until every run of `run_ids` has finished (success, failure or canceled)."""
    from dagster import DagsterRunStatus

    done = {DagsterRunStatus.SUCCESS, DagsterRunStatus.FAILURE, DagsterRunStatus.CANCELED}
    began = time.time()
    while time.time() - began < timeout:
        runs = [instance().get_run_by_id(r) for r in run_ids]
        if all(r is not None and r.status in done for r in runs):
            return
        time.sleep(0.5)
    raise TimeoutError(run_ids)


def timings(run_id: str) -> dict:
    """The times of one run, from its event log, in seconds.

    Out: {"status", "day", "queued": from the request to the run's start (RUN_START),
          "run": from RUN_START to its end, "total": from the request to the end, "steps": the steps' own time added up (STEP_START
          to STEP_SUCCESS or STEP_FAILURE), "gap": the median wait from the end of the step
          that finished last before a step started to that step's start, "first": from the
          run's start to its first step's start, "steps_n": how many steps ran}
    """
    from dagster import DagsterEventType as E

    inst = instance()
    run = inst.get_run_by_id(run_id)
    record = inst.get_run_record_by_id(run_id)
    events = [e for e in inst.all_logs(run_id) if e.dagster_event is not None]
    t = {}  # (event type, step) -> time of the first such event
    starts, ends = [], []
    for e in events:
        kind = e.dagster_event.event_type
        t.setdefault((kind, e.step_key), e.timestamp)
        if kind == E.STEP_START:
            starts.append(e.timestamp)
        if kind in (E.STEP_SUCCESS, E.STEP_FAILURE):
            ends.append(e.timestamp)
    run_start = t.get((E.RUN_START, None))
    run_end = t.get((E.RUN_SUCCESS, None)) or t.get((E.RUN_FAILURE, None))
    gaps = []
    for s in starts:
        before = [x for x in ends if x <= s]
        if before:
            gaps.append(s - max(before))
    steps = sum(
        (t.get((E.STEP_SUCCESS, k)) or t.get((E.STEP_FAILURE, k))) - v
        for (kind, k), v in t.items()
        if kind == E.STEP_START and ((E.STEP_SUCCESS, k) in t or (E.STEP_FAILURE, k) in t)
    )
    created = record.create_timestamp.timestamp()
    return {
        "status": run.status.value,
        "day": run.tags.get("dagster/partition", ""),
        "queued": (run_start - created) if run_start else None,
        "run": (run_end - run_start) if run_start and run_end else None,
        "total": (run_end - created) if run_end else None,
        "steps": steps,
        "gap": statistics.median(gaps) if gaps else None,
        "first": (min(starts) - run_start) if starts and run_start else None,
        "steps_n": len(starts),
    }


def show(rows: list[dict]) -> None:
    """Print the timings of several runs, then the medians of the successful ones."""

    def f(x):
        return "-" if x is None else f"{x:.2f}"

    print(f"{'day':<12} {'status':<8} {'queued s':>8} {'run s':>7} {'steps s':>8} {'gap s':>6}")
    for r in rows:
        print(
            f"{r['day']:<12} {r['status']:<8} {f(r['queued']):>8} {f(r['run']):>7} "
            f"{f(r['steps']):>8} {f(r['gap']):>6}"
        )
    ok = [r for r in rows if r["status"] == "SUCCESS"]
    if ok:
        print(f"medians over {len(ok)} successful runs:")
        for key, words in [
            ("total", "from the request to the run's end"),
            ("run", "a run, start to end"),
            ("queued", "from the request to the run's start"),
            ("first", "from the run's start to its first step's start"),
            ("gap", "from a step's end to the start of the next step"),
            ("steps", "the steps' own time, added up"),
        ]:
            print(f"  {words}: {statistics.median(r[key] for r in ok):.2f} s")


def runs(days: list[str], job: str = "nightly_job") -> None:
    """One run of `job` per day, one after the other, then their timings."""
    rows = []
    for day in days:
        run_id = launch(job, day)
        wait([run_id])
        rows.append(timings(run_id))
        print(f"{day}: run {run_id} {rows[-1]['status']}")
    show(rows)


def events(run_id: str) -> None:
    """Print the step events of one run ("last": the newest), with seconds since it started."""
    from dagster import DagsterEventType as E

    wanted = {
        E.RUN_START, E.STEP_START, E.STEP_SUCCESS, E.STEP_FAILURE, E.STEP_UP_FOR_RETRY,
        E.STEP_RESTARTED, E.STEP_SKIPPED, E.ASSET_MATERIALIZATION, E.ASSET_CHECK_EVALUATION,
        E.RUN_SUCCESS, E.RUN_FAILURE,
    }  # fmt: skip
    if run_id == "last":  # the newest run
        run_id = instance().get_runs(limit=1)[0].run_id
    print(f"run {run_id}")
    logs = [e for e in instance().all_logs(run_id) if e.dagster_event is not None]
    start = next((e.timestamp for e in logs if e.dagster_event.event_type == E.RUN_START), None)
    for e in logs:
        kind = e.dagster_event.event_type
        if kind in wanted:
            since = e.timestamp - start if start else 0.0
            text = (e.dagster_event.message or "").splitlines()[0][:110]
            print(f"{since:7.2f} s  {kind.value:<24} {e.step_key or '':<45} {text}")


SENSOR = """
mutation($s: SensorSelector!) { %s(sensorSelector: $s) { __typename } }
"""


def sensor(name: str, on: bool) -> None:
    """Switch a sensor on or off (sensors start "stopped" unless their code says otherwise)."""
    selector = {
        "repositoryLocationName": LOCATION,
        "repositoryName": "__repository__",
        "sensorName": name,
    }
    if on:
        print(graphql(SENSOR % "startSensor", {"s": selector}))
    else:
        query = SENSOR.replace("$s: SensorSelector!", "$id: String!").replace(
            "%s(sensorSelector: $s)", "stopSensor(id: $id)"
        )
        state = graphql(
            "query($s: SensorSelector!) { sensorOrError(sensorSelector: $s) "
            "{ ... on Sensor { sensorState { id } } } }",
            {"s": selector},
        )["sensorOrError"]["sensorState"]["id"]
        print(graphql(query, {"id": state}))


REEXECUTE = """
mutation($p: ReexecutionParams!) { launchRunReexecution(reexecutionParams: $p) {
  __typename ... on LaunchRunSuccess { run { runId } } ... on PythonError { message } } }
"""


def reexecute(run_id: str) -> None:
    """Run again only what failed (and what it holds back) in run `run_id`, then time it."""
    answer = graphql(REEXECUTE, {"p": {"parentRunId": run_id, "strategy": "FROM_FAILURE"}})
    answer = answer["launchRunReexecution"]
    if answer["__typename"] != "LaunchRunSuccess":
        raise RuntimeError(answer)
    new = answer["run"]["runId"]
    wait([new])
    show([timings(new)])
    events(new)


# --- 5. backfill -------------------------------------------------------------------------------

BACKFILL = """
mutation($params: LaunchBackfillParams!) { launchPartitionBackfill(backfillParams: $params) {
  __typename ... on LaunchBackfillSuccess { backfillId } ... on PythonError { message } } }
"""


def days_between(first: str, last: str) -> list[str]:
    """Every day from `first` to `last`, both included, as YYYY-MM-DD."""
    from datetime import date, timedelta

    a, b = date.fromisoformat(first), date.fromisoformat(last)
    return [(a + timedelta(n)).isoformat() for n in range((b - a).days + 1)]


def backfill(first: str, last: str) -> None:
    """An asset backfill of the night's assets for every day from first to last, timed."""
    from dagster import RunsFilter
    from dagster._core.execution.backfill import BulkActionStatus  # not in the public API

    params = {
        "assetSelection": [{"path": [k]} for k in ("orders_drop", "lake_orders", "orders_report")],
        "partitionNames": days_between(first, last),
    }
    began = time.time()
    answer = graphql(BACKFILL, {"params": params})["launchPartitionBackfill"]
    if answer["__typename"] != "LaunchBackfillSuccess":
        raise RuntimeError(answer)
    backfill_id = answer["backfillId"]
    print(f"backfill {backfill_id} of {len(params['partitionNames'])} days")
    while True:
        job = instance().get_backfill(backfill_id)
        if job.status != BulkActionStatus.REQUESTED:
            break
        time.sleep(1.0)
    found = instance().get_runs(filters=RunsFilter(tags={"dagster/backfill": backfill_id}))
    wait([r.run_id for r in found])
    ends = [timings(r.run_id) for r in found]
    last_end = max((instance().get_run_record_by_id(r.run_id).end_time or 0) for r in found)
    print(f"status {job.status.value}; {len(found)} runs: "
          f"{sum(e['status'] == 'SUCCESS' for e in ends)} succeeded, "
          f"{sum(e['status'] == 'FAILURE' for e in ends)} failed")  # fmt: skip
    records = [instance().get_run_record_by_id(r.run_id) for r in found]
    created = sorted(r.create_timestamp.timestamp() - began for r in records)
    started = sorted((r.start_time or began) - began for r in records)
    print(f"runs created from {created[0]:.2f} s to {created[-1]:.2f} s after the request; "
          f"started from {started[0]:.2f} s to {started[-1]:.2f} s")  # fmt: skip
    print(f"from the request to the end of the last run: {last_end - began:.2f} s")
    print(f"median run {statistics.median(e['run'] for e in ends if e['run']):.2f} s")


# --- 6. warehouse ------------------------------------------------------------------------------


def warehouse(n: int) -> None:
    """warehouse_job n times through Dagster, then `dbt build` n times without it, timed."""
    rows = []
    for _ in range(n):
        run_id = launch("warehouse_job")
        wait([run_id])
        rows.append(timings(run_id))
    for r in rows:
        print(f"warehouse_job {r['status']}: run {r['run']:.2f} s, queued {r['queued']:.2f} s")
    dbt = Path(sys.executable).parent / "dbt"
    project = warehouse_dir()
    plain = []
    for _ in range(n):
        began = time.perf_counter()
        subprocess.run(
            [str(dbt), "build", "--project-dir", str(project), "--profiles-dir", str(project),
             "--target-path", str(dbt_target().parent / "dbt-plain"), "--quiet",
             "--exclude", "resource_type:unit_test"],
            cwd=PROJECT, env=env(), check=False,
        )  # fmt: skip
        plain.append(time.perf_counter() - began)
    ok = [r["run"] for r in rows if r["status"] == "SUCCESS"]
    if ok:
        print(f"median: through Dagster {statistics.median(ok):.2f} s, "
              f"dbt build alone {statistics.median(plain):.2f} s")  # fmt: skip


# --- 7. graph ----------------------------------------------------------------------------------

ASSETS = """
{ assetNodes { assetKey { path } groupName isPartitioned kinds
    dependencyKeys { path } assetChecksOrError { ... on AssetChecks { checks { name } } } } }
"""


PARTITIONS = "{ assetNodes { assetKey { path } partitionStats { numMaterialized numFailed numPartitions } } }"


def graph() -> None:
    """Print every asset, its group, what it is made from, its checks, and the days made."""
    nodes = graphql(ASSETS)["assetNodes"]
    checks = 0
    for node in sorted(nodes, key=lambda n: (n["groupName"] or "", n["assetKey"]["path"])):
        key = "/".join(node["assetKey"]["path"])
        deps = ", ".join("/".join(d["path"]) for d in node["dependencyKeys"]) or "-"
        names = [c["name"] for c in node["assetChecksOrError"].get("checks", [])]
        checks += len(names)
        part = " [daily]" if node["isPartitioned"] else ""
        print(
            f"{node['groupName']:<10} {key}{part} <- {deps}"
            + (f"  checks: {len(names)}" if names else "")
        )
    print(f"{len(nodes)} assets, {checks} asset checks")
    # The partitions of the night's assets, as the web page's bar of days colors them.
    for node in graphql(PARTITIONS)["assetNodes"]:
        if node["partitionStats"]:
            stats = node["partitionStats"]
            print(
                f"{'/'.join(node['assetKey']['path'])}: {stats['numMaterialized']} of "
                f"{stats['numPartitions']} days made, {stats['numFailed']} failed"
            )


# --- 8. lines of code --------------------------------------------------------------------------


def code_lines(path: Path) -> int:
    """Lines that hold code: not empty, not only a comment, not part of a docstring.

    A docstring is a string that stands alone as a statement (the text under a def or at the
    top of a file); tokenize finds them: a STRING token that starts a logical line.
    """
    source = path.read_text()
    docstring_lines: set[int] = set()
    previous = tokenize.NEWLINE
    for tok in tokenize.generate_tokens(io.StringIO(source).readline):
        if tok.type == tokenize.STRING and previous in (
            tokenize.NEWLINE,
            tokenize.INDENT,
            tokenize.DEDENT,
            tokenize.NL,
        ):
            docstring_lines.update(range(tok.start[0], tok.end[0] + 1))
        if tok.type not in (tokenize.COMMENT, tokenize.NL):
            previous = tok.type
    count = 0
    for number, line in enumerate(source.splitlines(), start=1):
        text = line.strip()
        if text and not text.startswith("#") and number not in docstring_lines:
            count += 1
    return count


def loc() -> None:
    """Lines of code of the Airflow side and of the Dagster side, file by file."""
    sides = {
        "Airflow": [
            "pipelines/dags/nightly.py",
            "pipelines/dags/warehouse.py",
            "src/orbit/pipelines/assets.py",
            "src/orbit/pipelines/nightly_policy.py",
        ],
        "Dagster": [str(DEFS.relative_to(PROJECT))],
    }
    for side, files in sides.items():
        total = 0
        for name in files:
            path = PROJECT / name
            n = code_lines(path)
            total += n
            print(
                f"{side:<8} {name:<60} {n:>4} lines of code ({len(path.read_text().splitlines())} in all)"
            )
        print(f"{side:<8} {'total':<60} {total:>4}")


def main(argv: list[str] | None = None) -> int:
    """The command line: one sub-command per part of the lab (see the top of the file)."""
    parser = argparse.ArgumentParser(description="Dagster next to Airflow, measured.")
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("start", "stop", "memory", "graph", "loc"):
        sub.add_parser(name)
    p = sub.add_parser("setup")
    p.add_argument("--threads", action="store_true", help="start queued runs side by side")
    p = sub.add_parser("peak")
    p.add_argument("--seconds", type=float, default=90)
    p = sub.add_parser("runs")
    p.add_argument("days", nargs="+")
    p.add_argument("--job", default="nightly_job", help="or nightly_job_in_process")
    p = sub.add_parser("backfill")
    p.add_argument("first")
    p.add_argument("last")
    p = sub.add_parser("warehouse")
    p.add_argument("--runs", type=int, default=3)
    p = sub.add_parser("timings")
    p.add_argument("run_ids", nargs="+")
    p = sub.add_parser("events")
    p.add_argument("run_id")
    p = sub.add_parser("reexecute")
    p.add_argument("run_id")
    p = sub.add_parser("sensor")
    p.add_argument("name")
    p.add_argument("state", choices=["on", "off"])
    args = parser.parse_args(argv)
    if args.command == "setup":
        setup(args.threads)
    elif args.command == "start":
        start()
    elif args.command == "stop":
        stop()
    elif args.command == "memory":
        memory()
    elif args.command == "peak":
        peak(args.seconds)
    elif args.command == "runs":
        runs(args.days, args.job)
    elif args.command == "backfill":
        backfill(args.first, args.last)
    elif args.command == "warehouse":
        warehouse(args.runs)
    elif args.command == "graph":
        graph()
    elif args.command == "loc":
        loc()
    elif args.command == "timings":
        show([timings(r) for r in args.run_ids])
    elif args.command == "events":
        events(args.run_id)
    elif args.command == "reexecute":
        reexecute(args.run_id)
    elif args.command == "sensor":
        sensor(args.name, args.state == "on")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
