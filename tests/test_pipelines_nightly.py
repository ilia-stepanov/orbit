"""Tests for the nightly shell script and its crontab line ('Run it every night: cron').

The script pipelines/nightly.sh is run for real, as a separate process, on a tiny data folder
in tmp_path (ORBIT_DATA), with this test's own Python (ORBIT_PYTHON) instead of `uv run`.

What is checked:
    - a day whose file came: exit code 0, the day in the lake, the report, the marker
      _SUCCESS, one "ok" line in the history; a second run stops at once ("skipped");
    - a day whose file has not come: exit code 3 at the step expect, one line on stderr (what
      cron would mail), no marker; after the late file lands, the next run of the day works;
    - a step that fails (every row broken): the step's own exit code 1, no marker;
    - the run lock: while another process holds it, the script exits with 75 at once;
    - a wrong argument: exit code 2; the default day is "yesterday" on the shop's clock;
    - pipelines/crontab.txt: five valid time fields, a command that exists, no bare %, a
      newline at the end, and the install/remove commands give back the crontab as it was.

How to run it, from the project folder (~/orbit):

    uv run pytest tests/test_pipelines_nightly.py

Words used below:
    exit code    the number a program gives back when it ends: 0 = success
    run lock     a file that one process at a time can lock (flock); here held with fcntl, the
                 Python module for the same lock
    tmp_path     a fixture pytest provides: a new empty folder for each test
Each run of the script takes about a second (it starts Python five times). Nothing here
writes into data/, and nothing needs the network, the database or the real Olist files.
"""

import fcntl
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

from orbit.pipelines import orders_pipeline as op

PROJECT = Path(__file__).resolve().parents[1]
SCRIPT = PROJECT / "pipelines" / "nightly.sh"
CRONTAB = PROJECT / "pipelines" / "crontab.txt"
HEADER = ",".join(op.COLUMNS)


def drop_text(day: str, items: int = 3, price: str = "149.00") -> str:
    """A tiny drop for `day`: one order with `items` good items (or broken ones, by price)."""
    rows = [
        f"9bd46627fb3249657cec3b1320aea004,{n},a35d47ce1242f49f967829e717bdade4,delivered,"
        f"{day} 00:02:17,e7d5464b94c9a5963f7c686fc80145ad,c60b801f2d52c7f7f91de00870882a75,"
        f"{price},8.30"
        for n in range(1, items + 1)
    ]
    return "\n".join([HEADER, *rows]) + "\n"


def land(data: Path, day: str, text: str | None = None) -> None:
    """Play the partner: put the day's file into the landing folder (complete at once)."""
    incoming = data / "landing" / "orders" / "incoming"
    incoming.mkdir(parents=True, exist_ok=True)
    (incoming / f"orders_{day}.csv").write_text(text or drop_text(day), encoding="utf-8")


def nightly(data: Path, *args: str, **env: str) -> subprocess.CompletedProcess:
    """Run pipelines/nightly.sh with ORBIT_DATA=data and this Python; return the result."""
    environment = {
        "HOME": os.environ.get("HOME", "/tmp"),
        "PATH": "/usr/bin:/bin",  # as short as cron's: the script must set its own
        "ORBIT_DATA": str(data),
        "ORBIT_PYTHON": sys.executable,
        **env,
    }
    # check=False: a non-zero exit code is not an error here, several tests expect one.
    return subprocess.run(
        [str(SCRIPT), *args],
        check=False,
        capture_output=True,
        text=True,
        env=environment,
        timeout=120,
    )


def history(data: Path) -> list[str]:
    """The lines of data/logs/nightly.log, one per run."""
    return (data / "logs" / "nightly.log").read_text().splitlines()


def test_a_day_that_came_is_loaded_reported_and_marked(tmp_path: Path) -> None:
    land(tmp_path, "2018-08-03")
    first = nightly(tmp_path, "2018-08-03")
    assert first.returncode == 0, first.stderr
    assert first.stdout == first.stderr == ""  # under cron: nothing printed, nothing mailed
    day = tmp_path / "lake" / "orders" / "day=2018-08-03"
    assert (day / "orders.parquet").exists() and (day / "_SUCCESS").exists()
    assert (
        "2018-08-03       1      3" in (tmp_path / "reports" / "orders_2018-08-03.txt").read_text()
    )
    assert " day=2018-08-03 status=ok exit=0 step=done " in history(tmp_path)[-1]
    second = nightly(tmp_path, "2018-08-03")
    assert second.returncode == 0
    assert " status=skipped exit=0 " in history(tmp_path)[-1]


def test_a_missing_file_stops_with_3_and_a_late_file_is_loaded_next_time(tmp_path: Path) -> None:
    early = nightly(tmp_path, "2018-08-03")
    assert early.returncode == 3
    assert early.stderr.startswith("nightly FAILED: day=2018-08-03 step=expect exit=3 log=")
    assert not (tmp_path / "lake" / "orders" / "day=2018-08-03").exists()
    assert " status=failed exit=3 step=expect " in history(tmp_path)[-1]
    land(tmp_path, "2018-08-03")  # the file lands late
    late = nightly(tmp_path, "2018-08-03")
    assert late.returncode == 0, late.stderr
    assert (tmp_path / "lake" / "orders" / "day=2018-08-03" / "_SUCCESS").exists()


def test_a_failing_step_passes_its_exit_code_on(tmp_path: Path) -> None:
    land(tmp_path, "2018-08-03", drop_text("2018-08-03", price="149,00"))  # every row broken
    result = nightly(tmp_path, "2018-08-03")
    assert result.returncode == 1
    assert "step=orders exit=1" in result.stderr
    assert not (tmp_path / "lake" / "orders" / "day=2018-08-03" / "_SUCCESS").exists()
    run_log = Path(result.stderr.split("log=")[1].strip()).read_text()
    assert "more than the 10% allowed" in run_log and "step orders: FAILED" in run_log


def test_a_second_run_exits_with_75_while_the_lock_is_held(tmp_path: Path) -> None:
    lock_file = tmp_path / "run" / "nightly.lock"
    lock_file.parent.mkdir(parents=True)
    with lock_file.open("w") as held:
        fcntl.flock(held, fcntl.LOCK_EX)  # the same lock flock(1) takes: "a run is going"
        result = nightly(tmp_path, "2018-08-03")
    assert result.returncode == 75
    assert "another run still holds the lock" in result.stderr
    assert " status=locked exit=75 " in history(tmp_path)[-1]


@pytest.mark.parametrize("argument", ["2018-02-30", "yesterday", "--fast"])
def test_a_wrong_argument_exits_with_2(tmp_path: Path, argument: str) -> None:
    assert nightly(tmp_path, argument).returncode == 2


def test_the_default_day_is_yesterday_on_the_shops_clock(tmp_path: Path) -> None:
    nightly(tmp_path, ORBIT_TODAY="2018-08-04")  # no file: fails, but says which day it took
    assert " day=2018-08-03 status=failed exit=3 " in history(tmp_path)[-1]


def crontab_lines() -> list[str]:
    """The active lines of pipelines/crontab.txt (not comments, not empty)."""
    return [line for line in CRONTAB.read_text().splitlines() if line and not line.startswith("#")]


def test_the_crontab_line_is_valid() -> None:
    text = CRONTAB.read_text()
    assert text.endswith("\n")  # cron ignores a last line without a newline
    [line] = crontab_lines()
    fields = line.split()
    minute, hour, day, month, weekday, command = *fields[:5], " ".join(fields[5:])
    limits = [(minute, 0, 59), (hour, 0, 23), (day, 1, 31), (month, 1, 12), (weekday, 0, 7)]
    for field, low, high in limits:
        for part in field.split(","):
            assert part == "*" or low <= int(part) <= high, field
    assert "%" not in command  # cron turns a bare % into a new line
    script = Path(command.split()[0].replace("$HOME/orbit", str(PROJECT)))
    assert script == SCRIPT and os.access(script, os.X_OK)


def test_install_and_remove_give_back_the_crontab(tmp_path: Path) -> None:
    before = "MAILTO=me\n30 1 * * * /usr/bin/true\n"
    # The two commands of the page, on text instead of the real crontab:
    installed = before + CRONTAB.read_text()  # ( crontab -l; cat crontab.txt ) | crontab -
    removed = subprocess.run(  # crontab -l | grep -v -x -F -f crontab.txt | crontab -
        ["grep", "-v", "-x", "-F", "-f", str(CRONTAB)],
        input=installed,
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    assert removed == before
    assert re.search(r"^0 5,7,9 \* \* \* ", installed, re.MULTILINE)
