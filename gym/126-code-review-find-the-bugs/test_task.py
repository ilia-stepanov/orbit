"""Tests for your review in task.py: did you find the five mistakes of buggy_train.py?

Run them from the project folder (~/orbit); no database is needed:

    uv run pytest gym/126-code-review-find-the-bugs

What the tests do:
    1. They read buggy_train.py line by line.
    2. For each of the five mistakes they keep its kind, the step of the script it is in, and
       the fingerprints of the lines where it happens. A fingerprint is the first 12 characters
       of the SHA-256 hash of the line's text (a hash is a short code computed from a text;
       the same text always gives the same code, and the code does not give the text back).
       So these tests know where the mistakes are without showing you.
    3. A mistake counts as found when one of your findings has its kind and points to one of
       its lines. If the line is right but the kind is not, the message says so.
    4. Two more tests: every kind is one of the eight names of KINDS, and every comment is a
       real comment (at least 12 words). A finding that matches none of the five is not an
       error, but pytest shows a warning, so that you look at it again.

Words used below:
    fixture   a pytest helper whose result is handed to every test that names it
    parametrize  run the same test once for each value in a list (here once per mistake)
"""

import hashlib
import warnings
from pathlib import Path

import pytest
import task  # task.py next to this file (pytest puts this folder on Python's path)

HERE = Path(__file__).parent  # the folder of this file, where buggy_train.py is

# The five mistakes: (the step of the script, the kind, the fingerprints of its lines).
MISTAKES = [
    ("1. data", "known_too_late", {"0564ae79102e", "622d3098ad49", "ec51fc2a8a0b", "e7caa315f344"}),
    ("3. split", "random_split", {"d7ab13351dcf", "57e02f28a8b1", "fb52c4ccba14", "2c2f6a0671da"}),
    (
        "2. features",
        "fit_on_all_rows",
        {"9b63edb01223", "33115d579467", "94494cd8b8b5", "8c941f29f2a3", "3829e91fd93c"},
    ),
    ("5. threshold", "chosen_on_exam", {"c361a75011d2", "fb8b6979da2e", "7d96f3fcad02"}),
    (
        "6. report (and the helper it uses)",
        "majority_metric",
        {
            "45c293e46742",
            "eb0f91fb4a9d",
            "096dfe78f477",
            "b1495e8ddcc1",
            "8eec1e12ec0b",
            "d891fa3b1c6f",
            "e1b0de37041c",
            "8270b2531e45",
            "6f556141b9db",
        },
    ),
]


def fingerprint(text: str) -> str:
    """The first 12 characters of the SHA-256 hash of a line, without its outer spaces."""
    return hashlib.sha256(text.strip().encode()).hexdigest()[:12]


@pytest.fixture(scope="module")
def lines() -> list[str]:
    """The lines of buggy_train.py (lines[0] is line 1)."""
    return (HERE / "buggy_train.py").read_text().splitlines()


def line_print(lines: list[str], number: int) -> str:
    """The fingerprint of line `number` (counted from 1), or '' if there is no such line."""
    return fingerprint(lines[number - 1]) if 1 <= number <= len(lines) else ""


def test_findings_have_the_right_form(lines):
    """FINDINGS is not empty, and each finding is a Finding with a known kind and a real line."""
    assert task.FINDINGS, "FINDINGS is empty: add one Finding per mistake (five in all)"
    for finding in task.FINDINGS:
        assert isinstance(finding, task.Finding), (
            f"use Finding(line=..., kind=..., comment=...): {finding!r}"
        )
        assert finding.kind in task.KINDS, f"{finding.kind!r} is not one of the names in KINDS"
        assert 1 <= finding.line <= len(lines), (
            f"line {finding.line}: buggy_train.py has lines 1 to {len(lines)}"
        )


def test_comments_are_real_comments():
    """Every comment has at least 12 words: a line number alone helps nobody."""
    for finding in task.FINDINGS:
        words = len(finding.comment.split())
        assert words >= 12, (
            f"the comment on line {finding.line} has {words} words: say what you see, why it "
            "matters, a suggestion, and ask a question (at least 12 words)"
        )


@pytest.mark.parametrize("number", range(1, len(MISTAKES) + 1))
def test_mistake_found(lines, number):
    """Mistake `number` is found: one finding has its kind and points to one of its lines."""
    step, kind, prints = MISTAKES[number - 1]
    for finding in task.FINDINGS:
        if finding.kind == kind and line_print(lines, finding.line) in prints:
            return  # found
    for finding in task.FINDINGS:
        if line_print(lines, finding.line) in prints:
            pytest.fail(
                f"mistake {number} of 5: line {finding.line} is one of its lines, but the kind "
                f"you gave, {finding.kind!r}, is not its kind; read KINDS again"
            )
    pytest.fail(f"mistake {number} of 5, in the step '{step}' of the script, is not found yet")


def test_extra_findings_are_worth_a_second_look(lines):
    """A warning (not a failure) for each finding that points to none of the five mistakes."""
    known = set().union(*(prints for _, _, prints in MISTAKES))
    for finding in task.FINDINGS:
        if line_print(lines, finding.line) not in known:
            warnings.warn(
                f"line {finding.line} ({finding.kind}) matches none of the five mistakes: keep it "
                "if it is a real problem, drop it if not (every comment costs the author time)",
                stacklevel=1,
            )
