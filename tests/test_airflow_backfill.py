"""Tests of runs that belong to a day of data ('Run for a date: backfill and catchup').

Run:  uv run pytest tests/test_airflow_backfill.py

Nothing of Airflow is started and no database is needed: Airflow's own timetable classes are
asked which runs they create, the way the scheduler and `airflow backfill create` ask them.

What the tests check:
    1. The window of a backfill: the days of data 2018-01-01 to 2018-03-31 become the moments
       Airflow compares with run_after (the day after, on the shop's clock, with the offset of
       that date: -02:00 in summer time, -03:00 after it).
    2. The plan of that backfill, from the DAG's own timetable: 90 runs, one per day, in order;
       the night summer time ended (17 to 18 February 2018) is 25 hours long, and the run moves
       from 04:00 to 05:00 UTC while staying at 02:00 on the shop's clock.
    3. For the 02:00 schedule, the day the tasks compute (the day before the end of the data
       interval) equals the logical date's day on the shop's clock, on every night from 2016 to
       2027; for a midnight schedule it does not, on 15 October 2017 (the midnight that never
       happened in Sao Paulo), which is why the tasks count from the end. Our fixed 24-hour
       intervals overlap by an hour on 14 October 2017 and leave a gap of an hour on 17
       February 2018; a CronDataIntervalTimetable's intervals always touch.
    4. pick_day(): a backfill run ignores ORBIT_TODAY; a run started by hand with a logical date
       takes that date's day; without one, the moment it was started.
    5. Catchup: with catchup=False the scheduler starts one run for the missed nights, with
       catchup=True one per night since start_date.
    6. The DAG: one pickup at a time over all runs (the throttle on the source), a data interval
       of one day.
    7. Several days at once: the data test does not take another day's temporary file, still
       being written, for the leftover of a crash; the nightly check passes that grace.
    8. pipelines/airflow.sh backfill refuses a missing last day before it starts anything.

Words used below:
    timetable      the part of a DAG that says when runs are due and what each one covers
    data interval  the stretch of time a run is about; logical date = its start
    run_after      the moment a run is due; for scheduled and backfill runs, the interval's end
    fixture        a function whose result pytest hands to the tests that name it
"""

import os
import subprocess
import sys
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import pytest

from orbit.pipelines import backfill, nightly_steps
from orbit.pipelines import orders_pipeline as op

PROJECT = Path(__file__).resolve().parents[1]
SHOP = ZoneInfo("America/Sao_Paulo")


@pytest.fixture(scope="module")
def timetable():
    """The nightly DAG's timetable, in the form the scheduler uses."""
    pytest.importorskip("airflow")
    return backfill.nightly_timetable()


def settings(**changes) -> nightly_steps.Settings:
    """Settings that only pick_day() reads (no folder is written)."""
    return nightly_steps.Settings(data=Path("."), python=("python",), **changes)


# --- 1. The window ------------------------------------------------------------------------------


def test_window_is_the_day_after_on_the_shops_clock():
    start, end = backfill.window(date(2018, 1, 1), date(2018, 3, 31))
    assert start.isoformat() == "2018-01-02T00:00:00-02:00"  # summer time
    assert end.isoformat() == "2018-04-01T23:59:59-03:00"  # after summer time
    with pytest.raises(ValueError):
        backfill.window(date(2018, 3, 31), date(2018, 1, 1))


def test_window_cli_prints_two_moments(capsys):
    assert backfill.main(["window", "2018-01-01", "2018-03-31"]) == 0
    assert capsys.readouterr().out.split() == [
        "2018-01-02T00:00:00-02:00",
        "2018-04-01T23:59:59-03:00",
    ]


# --- 2. The plan of a backfill ------------------------------------------------------------------


def test_plan_of_the_first_quarter_has_one_run_per_day(timetable):
    rows = backfill.plan(date(2018, 1, 1), date(2018, 3, 31), timetable)
    days = [row["day"] for row in rows]
    expected = [(date(2018, 1, 1) + timedelta(days=i)).isoformat() for i in range(90)]
    assert days == expected
    assert all(row["due_shop"].hour == 2 for row in rows)  # always 02:00 on the shop's clock


def test_plan_across_the_end_of_summer_time(timetable):
    rows = {r["day"]: r for r in backfill.plan(date(2018, 2, 15), date(2018, 2, 19), timetable)}
    assert rows["2018-02-16"]["due_utc"].hour == 4  # 02:00 at UTC-2
    assert rows["2018-02-17"]["due_utc"].hour == 5  # 02:00 at UTC-3: the clocks went back
    assert rows["2018-02-17"]["hours"] == 25  # the 17th lasted 25 hours on the shop's clock
    assert rows["2018-02-18"]["hours"] == 24
    # The logical date is 24 hours (in UTC) before the run: 03:00 of the 17th on the shop's clock.
    assert rows["2018-02-17"]["logical_shop"].hour == 3


# --- 3. The day of a run, every night, and the trap of a midnight schedule ----------------------


def test_day_from_interval_end_equals_logical_day_every_night(timetable):
    start = datetime(2016, 1, 1, tzinfo=UTC)
    end = datetime(2027, 12, 31, tzinfo=UTC)
    nights = 0
    for info in backfill._infos(timetable, start, end):
        by_end = nightly_steps.pick_day(
            "", info.run_after, settings(), interval_end=info.data_interval.end, run_type="backfill"
        )
        assert by_end == info.logical_date.astimezone(SHOP).date().isoformat(), info
        nights += 1
    assert nights > 4300  # 12 years of nights, with the last seven summer-time changes (to 2019)


def test_midnight_schedule_puts_the_logical_date_on_the_wrong_day():
    pytest.importorskip("airflow")
    from airflow.timetables.trigger import CronTriggerTimetable

    midnight = CronTriggerTimetable(
        "0 0 * * *", timezone="America/Sao_Paulo", interval=timedelta(days=1)
    )
    infos = list(
        backfill._infos(
            midnight, datetime(2017, 10, 15, 12, tzinfo=UTC), datetime(2017, 10, 16, 12, tzinfo=UTC)
        )
    )
    run = infos[0]  # due at midnight of 16 October (summer time): about 15 October
    assert run.run_after.astimezone(SHOP).isoformat() == "2017-10-16T00:00:00-02:00"
    # 24 hours earlier is 23:00 of the 14th: 15 October had only 23 hours.
    assert run.logical_date.astimezone(SHOP).isoformat() == "2017-10-14T23:00:00-03:00"
    day = nightly_steps.pick_day(
        "", run.run_after, settings(), interval_end=run.data_interval.end, run_type="backfill"
    )
    assert day == "2017-10-15"  # the calendar day before the end: right


def test_data_intervals_leave_a_gap_and_an_overlap_on_the_summer_time_nights(timetable):
    # Our timetable: a fixed 24 hours before each tick. On the 23-hour day the interval of
    # 14 October 2017 overlaps the one before by an hour; on the 25-hour day the interval of
    # 17 February 2018 starts an hour after the one before ended.
    ours = backfill.plan(date(2017, 10, 12), date(2018, 2, 20), timetable)
    assert {r["day"]: r["gap"] for r in ours if r["gap"]} == {
        "2017-10-14": -1.0,
        "2018-02-17": 1.0,
    }
    # CronDataIntervalTimetable, tick to tick: the intervals always touch, same days of data.
    theirs = backfill.plan(date(2017, 10, 12), date(2018, 2, 20), data_intervals=True)
    assert not any(r["gap"] for r in theirs)
    assert [r["day"] for r in theirs] == [r["day"] for r in ours]


# --- 4. pick_day() ------------------------------------------------------------------------------


def test_backfill_run_ignores_orbit_today():
    due = datetime(2018, 2, 18, 5, tzinfo=UTC)  # 02:00 on the shop's clock, 18 February
    practice = settings(today="2018-08-11")
    assert nightly_steps.pick_day("", due, practice, interval_end=due, run_type="backfill") == (
        "2018-02-17"
    )
    # A scheduled run still obeys ORBIT_TODAY, as in 'Airflow: the first DAG'.
    assert nightly_steps.pick_day("", due, practice, interval_end=due, run_type="scheduled") == (
        "2018-08-10"
    )
    # The parameter `day` wins over everything.
    assert nightly_steps.pick_day("2018-01-05", due, practice, run_type="backfill") == "2018-01-05"


def test_manual_run_with_and_without_logical_date():
    clicked = datetime(2026, 12, 29, 12, 37, tzinfo=UTC)
    # With a logical date, Airflow ends the data interval at the click: the logical date counts.
    day = nightly_steps.pick_day(
        "",
        clicked,
        settings(),
        interval_end=clicked,
        run_type="manual",
        logical_date=datetime(2018, 8, 3, 5, tzinfo=UTC),
    )
    assert day == "2018-08-03"
    # Without one, Airflow gives no interval: the day before the click, on the shop's clock.
    assert nightly_steps.pick_day("", clicked, settings(), run_type="manual") == "2026-12-28"


# --- 5. Catchup ---------------------------------------------------------------------------------


def test_catchup_off_starts_one_run_and_on_starts_one_per_night(timetable):
    start = datetime(2026, 12, 1, tzinfo=SHOP)
    now = datetime(2026, 12, 29, 12, tzinfo=UTC)
    off = backfill.scheduled_runs(timetable, start, now, catchup=False)
    on = backfill.scheduled_runs(timetable, start, now, catchup=True)
    assert [r.isoformat() for r in off] == ["2026-12-29T05:00:00+00:00"]
    assert len(on) == 29  # 1 to 29 December, each at 05:00 UTC (02:00 in Sao Paulo)
    assert on[0].isoformat() == "2026-12-01T05:00:00+00:00"


# --- 6. The DAG ---------------------------------------------------------------------------------


@pytest.fixture(scope="module")
def dag():
    pytest.importorskip("airflow")
    from airflow.dag_processing.dagbag import DagBag

    return DagBag(dag_folder=str(PROJECT / "pipelines" / "dags")).dags["nightly"]


def test_dag_throttles_the_source_and_has_a_one_day_interval(dag):
    assert dag.get_task("pickup").max_active_tis_per_dag == 1
    assert dag.get_task("orders").max_active_tis_per_dag is None  # the rest may run side by side
    assert dag.timetable.interval == timedelta(days=1)
    assert dag.catchup is False


def test_source_slots_come_from_the_environment():
    code = (
        "import runpy, sys; d = runpy.run_path(sys.argv[1])['dag'];"
        "print(d.get_task('pickup').max_active_tis_per_dag)"
    )
    done = subprocess.run(
        [sys.executable, "-c", code, str(PROJECT / "pipelines" / "dags" / "nightly.py")],
        env={**os.environ, "ORBIT_SOURCE_SLOTS": "4"},
        capture_output=True,
        text=True,
        check=False,
        cwd=PROJECT,
    )
    assert done.returncode == 0, done.stderr
    assert done.stdout.strip().splitlines()[-1] == "4"


# --- 7. Several days at once --------------------------------------------------------------------


def _lake_with_one_good_day(lake: Path) -> Path:
    """A lake with one stored day, as the orders step writes it; returns its folder."""
    folder = lake / "orders" / "day=2018-02-17"
    folder.mkdir(parents=True)
    header = ",".join(op.GOOD_COLUMNS)
    (folder / "orders.csv").write_text(header + "\n")
    return folder


def test_young_temp_file_is_not_a_leftover_but_an_old_one_is(tmp_path):
    folder = _lake_with_one_good_day(tmp_path)
    temp = folder / ".orders.csv.tmp-1a2b3c4d"
    temp.write_text("half a file")
    assert op.check_dataset(tmp_path / "orders") == [
        ("day=2018-02-17/.orders.csv.tmp-1a2b3c4d", 0, "leftover_temp_file")
    ]
    # Another day's writer may be at work on it: with a grace of 60 s it is not counted.
    assert op.check_dataset(tmp_path / "orders", temp_grace=60) == []
    # Ten minutes old: a crash left it.
    old = datetime.now().timestamp() - 600
    os.utime(temp, (old, old))
    assert len(op.check_dataset(tmp_path / "orders", temp_grace=60)) == 1


def test_nightly_check_passes_the_grace(tmp_path):
    folder = tmp_path / "fake"
    folder.mkdir()
    script = folder / "python.py"
    script.write_text(
        "import sys, pathlib\n"
        "(pathlib.Path(__file__).parent / 'calls.txt').write_text(' '.join(sys.argv[1:]))\n"
    )
    s = nightly_steps.Settings(data=tmp_path, python=(sys.executable, str(script)))
    nightly_steps.run_step("check", "2018-02-17", s)
    call = (folder / "calls.txt").read_text().split()
    assert call[-2:] == ["--temp-grace", str(nightly_steps.CHECK_TEMP_GRACE)]
    assert "check-output" in call


# --- 8. pipelines/airflow.sh backfill -----------------------------------------------------------


def test_airflow_sh_backfill_needs_two_days():
    env = {k: v for k, v in os.environ.items() if not k.startswith("AIRFLOW__")}
    env["AIRFLOW__DATABASE__SQL_ALCHEMY_CONN"] = "sqlite://"  # no password, no uv needed
    env["AIRFLOW_HOME"] = str(PROJECT / "data" / "airflow")
    done = subprocess.run(
        ["bash", str(PROJECT / "pipelines" / "airflow.sh"), "backfill", "2018-01-01"],
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    assert done.returncode == 2
    assert "usage" in done.stderr
