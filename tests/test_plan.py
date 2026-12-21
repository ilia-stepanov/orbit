"""Test that the plan of the course is consistent and that the generated pages are up to date.

Run:  uv run pytest tests/test_plan.py

The plan lives in roadmap/ as data, and scripts/build_roadmap.py builds the pages from it. This
test starts that script in its "--check" mode, in which it writes nothing. The script fails when

    - a question of one of the three question banks is covered by no iteration,
    - two iterations share a title, or the evolution log names an iteration that does not exist,
    - a phase needs a phase that comes after it,
    - a generated page (ROADMAP.md, a phase page, a coverage page) no longer matches the plan.
"""

import subprocess
import sys
from pathlib import Path

# The folder of the repo: this file is tests/test_plan.py, so the repo is two levels up.
ROOT = Path(__file__).resolve().parent.parent


def test_plan_is_consistent_and_pages_are_up_to_date():
    # sys.executable is the Python that runs this test, so the script uses the same one.
    # capture_output=True collects what the script prints, to show it if the check fails.
    # check=False means: do not stop with an error here if the script fails. We look at its
    # answer ourselves in the next step, so that the failure message can show what it printed.
    result = subprocess.run(
        [sys.executable, "scripts/build_roadmap.py", "--check"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    # A program returns 0 when all went well. Anything else is a failure, and the text the
    # script printed says what is wrong.
    assert result.returncode == 0, result.stdout + result.stderr
