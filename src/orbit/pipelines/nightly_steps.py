"""The six steps of the nightly job as Python functions, for Airflow ('Airflow: the first DAG').

pipelines/nightly.sh ('Run it every night: cron') runs six steps for one day of data, in one
fixed line. The Airflow DAG pipelines/dags/nightly.py runs the SAME steps as six tasks, with
arrows between them. This module is what each task calls: it starts the same modules with the
same arguments as the script does, so the script and the DAG write the same lake.

How to run one step by hand, from the project folder (~/orbit), the way a task runs it:

    uv run python -m orbit.pipelines.nightly_steps pickup 2018-08-03
    uv run python -m orbit.pipelines.nightly_steps expect 2018-08-03
    echo $?                  # the step's exit code: 0 = it worked, 3 = the day's file is missing

Other code of Orbit (the DAG file) uses it like this:

    from orbit.pipelines import nightly_steps
    settings = nightly_steps.Settings.from_env()
    day = nightly_steps.pick_day("", run_after, settings)   # "" = yesterday on the shop's clock
    day = nightly_steps.pick_day("", run_after, settings,   # the day of a backfill run
                                 interval_end=end, run_type="backfill")
    nightly_steps.run_step("expect", day, settings)         # raises StepFailed on exit code != 0

What the module does:
    1. NEEDS: the six steps and the steps each one needs (the DAG of 'A scheduler from
       scratch', written once here for the product; the DAG file draws its arrows from it).
    2. Settings.from_env(): the same settings as nightly.sh, from the same environment
       variables (ORBIT_DATA, ORBIT_PYTHON, ORBIT_TZ, ORBIT_TODAY, ORBIT_ORDERS_SOURCE,
       PARTNER_BASE_URL), with the same defaults.
    3. pick_day(): the day of data a run is for: the day given to the run; else, for a run
       started by hand with a logical date, that date's day; else the day before the END of
       the run's data interval on the shop's clock (America/Sao_Paulo); a run without a data
       interval counts from the moment it was due. A run of a backfill always takes its own
       day, even when ORBIT_TODAY is set ('Run for a date: backfill and catchup').
    4. command(): the command line of each step that is one program (pickup or fetch, expect,
       orders, check), exactly as nightly.sh writes it.
    5. run_step(): runs one step. The check gets a grace for temporary files that another
       day's run is writing at the same moment (a backfill runs several days at once). Two
       steps are more than one command, as in the script:
       rides (every month of taxi rides whose CSV file is newer than its Parquet file) and
       report (DuckDB on the lake, written under a temporary name and renamed, then the day's
       marker _SUCCESS). A step whose program ends with an exit code other than 0 raises
       StepFailed, which carries that exit code.

What 'Retries, alerts and limits' added (Airflow now runs a step again when it fails, so the
exit codes must say which failures are worth another try):
    - EXIT_REFUSED (4): the orders step asks orders_pipeline for this exit code when the day's
      file is refused as a whole (too many broken rows, wrong header): running again gives the
      same answer. Other failures of the step still end with 1. orbit.pipelines.failures turns
      (step, exit code) into "retry" or "give up".
    - pickup runs under a lock (pickup_lock): the DAG may now start a pickup from the retry of
      `expect` too (a late file is picked up again), and two pickups must never move the same
      files of the landing folder at the same moment.
    - run_step() returns, for rides, how many months it loaded, so that the DAG can mark a
      night with no new month as "skipped" instead of "success".

What 'Passing data and waiting for events' added (small values that one task hands to the next
through XCom, Airflow's store for them):
    - loaded_counts(): the day's folder in the lake and its counts of good and rejected rows,
      which the DAG's `orders` task returns; read_report() and report_path(): the numbers of
      the day's report, which the `report` task puts into the event of the asset LAKE_ORDERS
      (orbit.pipelines.assets). A path and a few numbers travel; the data stays in the lake.

What changed from nightly.sh, on purpose:
    - No run lock, no "already done?" check, no history file: Airflow keeps one run of the DAG
      at a time (max_active_runs=1 in the DAG file) and remembers every run and every task in
      its metadata database.
    - The marker data/lake/orders/day=YYYY-MM-DD/_SUCCESS is written by the report step: it
      means "the day's orders are loaded, checked and reported". The rides do not hold it back
      any more, because the report does not need them (Olu's ticket of 'A scheduler from
      scratch'). The orders step removes an old marker before it loads the day again.

Words used below:
    step / task     one piece of the nightly job; Airflow calls it a task
    exit code       the number a program gives back when it ends: 0 = success
    logical date    the day of data a run is for, not the day the run happens; Airflow's
                    logical_date is the start of the run's data interval
    data interval   the stretch of time a run is about, from data_interval_start to
                    data_interval_end; for the nightly DAG the 24 hours before the run was due
    run_after       the moment an Airflow run was due: for a run on the schedule or of a
                    backfill, the time on the schedule; for a run started by hand, the moment
                    it was started
    backfill        runs created for past days of data, on purpose ('airflow backfill create')
    subprocess      another program started by this one; subprocess.run() waits until it ends
    marker file     an empty file whose presence means something ("this day is done")
"""

from __future__ import annotations

import argparse
import fcntl
import os
import shlex
import subprocess
import sys
from contextlib import contextmanager
from csv import reader as csv_reader
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

# The project folder (~/orbit): every module is started from here, like nightly.sh does.
PROJECT = Path(__file__).resolve().parents[3]

# 1. The six steps and what each one needs: the arrows of the nightly DAG.
NEEDS: dict[str, list[str]] = {
    "pickup": [],  # the partner's complete files: landing folder -> drop folder
    "expect": ["pickup"],  # the day's file must be among them (exit code 3 if not)
    "orders": ["expect"],  # load that file into the lake, CSV and Parquet
    "rides": [],  # load a new month of taxi rides, if one came
    "check": ["orders"],  # the data test over every day of the orders in the lake
    "report": ["check"],  # the day's orders and revenue, then the day's marker _SUCCESS
}


# Seconds after which a temporary file in the lake counts as left over by a crash (step check).
# Writing one day's files takes well under a second; a minute leaves room for a busy server.
CHECK_TEMP_GRACE = 60

# The exit code of the orders step when the day's file is refused as a whole by the data rules
# (more than 10% broken rows, a wrong header...): orders_pipeline run --refused-exit-code 4.
# 1 stays "something else went wrong"; 3 is landing's "the day's file has not come".
EXIT_REFUSED = 4


class StepFailed(RuntimeError):
    """A step's program ended with an exit code other than 0.

    `code` is that exit code (3 = the day's file has not come), so that the task's log in
    Airflow says the same thing as nightly.sh's exit code did.
    """

    def __init__(self, step: str, code: int):
        super().__init__(f"step {step} failed with exit code {code}")
        self.step = step
        self.code = code


# --- 2. Settings ----------------------------------------------------------------------------


@dataclass(frozen=True)
class Settings:
    """Where the data is and how to start Python: the settings of nightly.sh.

    data       the folder with landing/, drops/, lake/, logs/, reports/ (ORBIT_DATA)
    python     the command that starts the project's Python, as a list of words (ORBIT_PYTHON;
               by default the Python that runs this code, which under Airflow is the
               project's own, the one `uv run` started)
    tz         the shop's clock, on which "yesterday" is taken (ORBIT_TZ)
    today      pretend that today is this day, YYYY-MM-DD, for practice (ORBIT_TODAY)
    source     where orders come from: "landing" (files) or "api" (ORBIT_ORDERS_SOURCE)
    partner    the partner's API, for source "api" (PARTNER_BASE_URL)
    """

    data: Path
    python: tuple[str, ...]
    tz: str = "America/Sao_Paulo"
    today: str = ""
    source: str = "landing"
    partner: str = "http://127.0.0.1:8000"

    @classmethod
    def from_env(cls, env: dict[str, str] | None = None) -> Settings:
        """Read the settings from environment variables (os.environ unless `env` is given)."""
        env = os.environ if env is None else env
        python = env.get("ORBIT_PYTHON", "")
        return cls(
            data=Path(env.get("ORBIT_DATA") or PROJECT / "data"),
            # shlex.split cuts "uv run python" into words, the way bash's `read -a` does.
            python=tuple(shlex.split(python)) if python else (sys.executable,),
            tz=env.get("ORBIT_TZ") or "America/Sao_Paulo",
            today=env.get("ORBIT_TODAY", ""),
            source=env.get("ORBIT_ORDERS_SOURCE") or "landing",
            partner=env.get("PARTNER_BASE_URL") or "http://127.0.0.1:8000",
        )

    # The folders inside `data`, with the same names as in nightly.sh.
    @property
    def lake(self) -> Path:
        return self.data / "lake"

    @property
    def logs(self) -> Path:
        return self.data / "logs"

    @property
    def drops(self) -> Path:
        name = "orders_api" if self.source == "api" else "orders"
        return self.data / "drops" / name

    def marker(self, day: str) -> Path:
        """The file whose presence means "the orders of this day are done"."""
        return self.lake / "orders" / f"day={day}" / "_SUCCESS"


# --- 3. The day of data ---------------------------------------------------------------------


def check_day(text: str) -> str:
    """Return `text` if it is a real day written YYYY-MM-DD; raise ValueError if not.

    date.fromisoformat refuses 2018-02-30, as `date -d` does in nightly.sh.
    """
    if len(text) != 10 or date.fromisoformat(text).isoformat() != text:
        raise ValueError(f"not a day: {text!r} (write it as YYYY-MM-DD)")
    return text


def pick_day(
    given: str | None,
    run_after: datetime,
    settings: Settings,
    *,
    interval_end: datetime | None = None,
    run_type: str | None = None,
    logical_date: datetime | None = None,
) -> str:
    """The day of data a run is for, as YYYY-MM-DD.

    In:  given: the day handed to the run ("" or None: none was given); run_after: the moment
         the run was due (a time with its time zone); settings: for ORBIT_TODAY and ORBIT_TZ;
         interval_end: the end of the run's data interval (None for a run without one);
         run_type: Airflow's kind of run ("scheduled", "manual", "backfill", ...);
         logical_date: the run's logical date (None for a run started by hand without one).
    Out, in this order of preference:
         1. `given`, if there is one (the parameter `day`);
         2. a run started by hand WITH a logical date (`dags trigger -l ...`): the day of that
            logical date on the shop's clock. Airflow gives such a run a data interval that
            ends at the click, not at the logical date, so the interval says nothing here
            (and a manual run whose logical date is before the DAG's start_date gets no
            tasks at all in Airflow 3.4.1: for past days, use a backfill or the parameter);
         3. a run of a backfill: the day before interval_end on the shop's clock. A backfill
            run names its own day, so ORBIT_TODAY (practice: "pretend today is ...") must not
            move it, or 90 runs would all load the same day;
         4. the day before ORBIT_TODAY, if that is set;
         5. the day before interval_end (or run_after, when the run has no data interval),
            read on the shop's clock.
    Why the END of the interval and not its start (the logical date) in 3 and 5: the end is
    the moment the run was due, a time that exists on the shop's clock. On a night when the
    clocks jumped at midnight (15 October 2017 in Sao Paulo), "24 hours before" a midnight run
    lands at 23:00 of the wrong day; "the calendar day before the end" never does. For the
    nightly DAG at 02:00 both give the same day on every night (a test checks 2016 to 2027).
    """
    zone = ZoneInfo(settings.tz)
    if given:
        return check_day(given)
    if run_type == "manual" and logical_date is not None:
        return logical_date.astimezone(zone).date().isoformat()
    if settings.today and run_type != "backfill":
        today = date.fromisoformat(check_day(settings.today))
    else:
        today = (interval_end or run_after).astimezone(zone).date()
    return (today - timedelta(days=1)).isoformat()


# --- 4. The commands ------------------------------------------------------------------------


def command(step: str, day: str, settings: Settings) -> list[str]:
    """The command line of a one-program step, word by word, as nightly.sh writes it."""
    py = [*settings.python, "-m"]
    logs = settings.logs
    drops = settings.drops
    if step == "pickup" and settings.source == "api":
        # With ORBIT_ORDERS_SOURCE=api the first step fetches the day from the partner's API.
        return [
            *py,
            "orbit.pipelines.orders_api",
            "--log-file",
            str(logs / "orders_api.log"),
            "fetch",
            day,
            "--base-url",
            settings.partner,
            "--drops",
            str(drops),
        ]
    if step == "pickup":
        return [
            *py,
            "orbit.pipelines.landing",
            "--log-file",
            str(logs / "landing.log"),
            "pickup",
            "--landing",
            str(settings.data / "landing" / "orders"),
            "--drops",
            str(drops),
        ]
    if step == "expect":
        return [
            *py,
            "orbit.pipelines.landing",
            "--log-file",
            str(logs / "landing.log"),
            "expect",
            day,
            "--drops",
            str(drops),
        ]
    if step == "orders":
        return [
            *py,
            "orbit.pipelines.orders_pipeline",
            "--log-file",
            str(logs / "orders_pipeline.log"),
            "run",
            str(drops / f"orders_{day}.csv"),
            "--lake",
            str(settings.lake),
            "--parquet",
        ]
    if step == "check":
        return [
            *py,
            "orbit.pipelines.orders_pipeline",
            "--log-file",
            str(logs / "orders_pipeline.log"),
            "check-output",
            "--lake",
            str(settings.lake),
        ]
    raise ValueError(f"{step} is not a one-program step")


def new_ride_months(settings: Settings) -> list[Path]:
    """The CSV files of taxi rides that the lake does not have yet, oldest month first.

    A month is new when data/raw/taxi/yellow_tripdata_YYYY-MM.csv exists and the lake has no
    data/lake/rides/month=YYYY-MM/rides.parquet, or an older one (nightly.sh's test -nt,
    "newer than", by the time each file was last changed).
    """
    new = []
    for csv in sorted((settings.data / "raw" / "taxi").glob("yellow_tripdata_????-??.csv")):
        month = csv.stem.rsplit("_", 1)[1]  # yellow_tripdata_2019-01 -> 2019-01
        parquet = settings.lake / "rides" / f"month={month}" / "rides.parquet"
        if not parquet.exists() or csv.stat().st_mtime > parquet.stat().st_mtime:
            new.append(csv)
    return new


def report_sql(day: str) -> str:
    """The SQL of the day's report: orders, items and revenue of one day, as in nightly.sh."""
    return (
        "SELECT day, count(DISTINCT order_id) AS orders, count(*) AS items, "
        f"sum(item_total) AS revenue FROM orders WHERE day = DATE '{day}' GROUP BY day"
    )


def report_path(day: str, settings: Settings) -> Path:
    """The file of the day's report, data/reports/orders_YYYY-MM-DD.txt."""
    return settings.data / "reports" / f"orders_{day}.txt"


def read_report(day: str, settings: Settings) -> dict | None:
    """The numbers of the day's report: {"orders": 314, "items": 347, "revenue": 49517.58}.

    In:  the day and the settings. Out: the three numbers, or None when there is no report
         (or no row in it: a day without orders). The report is DuckDB's table of three lines,
         a header, a line of dashes and the day's row: "2018-08-03  314  347  49,517.58".
    Small facts like these travel to the next task through XCom ('Passing data and waiting
    for events'); the report itself stays a file.
    """
    path = report_path(day, settings)
    if not path.exists():
        return None
    for line in path.read_text().splitlines():
        words = line.split()
        if len(words) == 4 and words[0] == day:
            return {
                "orders": int(words[1].replace(",", "")),
                "items": int(words[2].replace(",", "")),
                "revenue": float(words[3].replace(",", "")),
            }
    return None


def loaded_counts(day: str, settings: Settings) -> dict:
    """What the orders step left in the lake for one day, as a small dictionary for XCom.

    In:  the day and the settings.
    Out: {"day", "partition": the day's folder in the lake (a path, as text), "rows": good
         rows in it, "rejected": rows set aside}. A path and two counts, never the rows: the
         next task that needs the data reads it from the folder.
    """
    partition = settings.lake / "orders" / f"day={day}"

    def rows(path: Path) -> int:
        if not path.exists():
            return 0
        with path.open(newline="") as handle:
            return max(sum(1 for _ in csv_reader(handle)) - 1, 0)  # minus the header

    rejected = settings.lake / "orders_rejected" / f"day={day}" / "orders_rejected.csv"
    return {
        "day": day,
        "partition": str(partition),
        "rows": rows(partition / "orders.csv"),
        "rejected": rows(rejected),
    }


# --- 5. Running a step ----------------------------------------------------------------------


def _run(step: str, args: list[str], stdout=None) -> None:
    """Start one program from the project folder; raise StepFailed if it does not end with 0.

    Its output goes where ours goes (under Airflow: into the task's log), unless `stdout`
    names an open file. check=False: we read the exit code ourselves, to keep it.
    """
    print("$", shlex.join(args), flush=True)  # the command, first line of the task's log
    done = subprocess.run(args, cwd=PROJECT, stdout=stdout, check=False)
    if done.returncode != 0:
        raise StepFailed(step, done.returncode)


@contextmanager
def pickup_lock(settings: Settings):
    """Hold the pickup lock while the block inside `with pickup_lock(settings):` runs.

    landing.pick_up() assumes one pickup at a time (two would move the same files at once).
    The DAG keeps one `pickup` task at a time, and the retry of `expect` may start a pickup
    too; this lock, a file in the logs folder locked with flock (the same tool as nightly.sh's
    run lock), makes the second one wait until the first has finished. The operating system
    releases the lock when the process ends, even after a crash.
    """
    settings.logs.mkdir(parents=True, exist_ok=True)
    with open(settings.logs / "pickup.lock", "w") as handle:
        fcntl.flock(handle, fcntl.LOCK_EX)  # wait until no one else holds it
        try:
            yield
        finally:
            fcntl.flock(handle, fcntl.LOCK_UN)


def run_step(step: str, day: str, settings: Settings) -> int | None:
    """Run one step of the nightly job for one day. Raises StepFailed when it fails.

    In:  the step's name (a key of NEEDS), the day YYYY-MM-DD, the settings.
    Out: for rides, the number of months it loaded (0 = there was nothing to do); None for the
         other steps. Each step writes into settings.data, like nightly.sh's step does.
    """
    check_day(day)
    settings.logs.mkdir(parents=True, exist_ok=True)  # the modules write their logs there
    if step == "pickup":
        with pickup_lock(settings):  # one pickup at a time, whoever started it
            _run(step, command(step, day, settings))
    elif step == "expect":
        _run(step, command(step, day, settings))
    elif step == "check":
        # The words of nightly.sh, plus a grace for temporary files: under Airflow several days
        # may run at once (a backfill), and another day's orders step may be writing its
        # temporary file at this very moment. Only one older than CHECK_TEMP_GRACE seconds is
        # the leftover of a crash ('Run for a date: backfill and catchup').
        _run(step, [*command(step, day, settings), "--temp-grace", str(CHECK_TEMP_GRACE)])
    elif step == "orders":
        # From here on the day counts as not done, until the report step writes the marker.
        settings.marker(day).unlink(missing_ok=True)
        # --refused-exit-code: a file refused as a whole ends with EXIT_REFUSED, not 1, so that
        # Airflow does not retry it ('Retries, alerts and limits'). Added here, not in
        # command(), so that command() keeps the exact words of nightly.sh.
        _run(step, [*command(step, day, settings), "--refused-exit-code", str(EXIT_REFUSED)])
    elif step == "rides":
        months = new_ride_months(settings)
        if not months:
            print("rides: no new month, nothing to do")
        for csv in months:
            _run(
                step,
                [
                    *settings.python,
                    "-m",
                    "orbit.pipelines.rides_stream",
                    "--log-file",
                    str(settings.logs / "rides_stream.log"),
                    "run",
                    str(csv),
                    "--lake",
                    str(settings.lake),
                    "--parquet",
                ],
            )
        return len(months)
    elif step == "report":
        out = report_path(day, settings)
        out.parent.mkdir(parents=True, exist_ok=True)
        tmp = out.with_name(out.name + ".tmp")
        args = [
            *settings.python,
            "-m",
            "orbit.pipelines.reports",
            "sql",
            report_sql(day),
            "--lake",
            str(settings.lake),
        ]
        with tmp.open("w") as file:
            _run(step, args, stdout=file)
        os.replace(tmp, out)  # a rename: a reader never sees half a report
        print(out.read_text(), end="")  # into the task's log too
        settings.marker(day).touch()  # the day is done: later jobs may read it
        print(f"day {day} done: marker {settings.marker(day)}")
    else:
        raise ValueError(f"unknown step: {step} (the steps are {', '.join(NEEDS)})")


def main(argv: list[str] | None = None) -> int:
    """Run one step from the terminal: python -m orbit.pipelines.nightly_steps STEP DAY."""
    parser = argparse.ArgumentParser(description="Run one step of the nightly job.")
    parser.add_argument("step", choices=list(NEEDS))
    parser.add_argument("day", help="the day of data, YYYY-MM-DD")
    args = parser.parse_args(argv)
    try:
        run_step(args.step, args.day, Settings.from_env())
    except StepFailed as failed:
        print(failed, file=sys.stderr)
        return failed.code  # the step's own exit code, as nightly.sh ends with it
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
