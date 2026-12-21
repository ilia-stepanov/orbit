"""Tests for the lab of 'Prompting techniques' (labs/005-prompting-techniques/).

Run:  uv run pytest tests/test_lab_005_prompts.py

They need no GPU, no model and no server. They check the parts that decide the score: that the
decision is read out of a reply correctly, that the exam is fair (the solved examples are not
among the 20 questions, and both answers are equally common), and that every prompt really
contains the customer's message.
"""

import json
import sys
from pathlib import Path

import pytest

# The lab is a folder of scripts, not a package, so we add it to the places Python looks in.
LAB = Path(__file__).resolve().parent.parent / "labs" / "005-prompting-techniques"
sys.path.insert(0, str(LAB))

# These imports have to come after the line above, which tells Python where to find them.
from prompts import LABELS, PROMPTS
from run_prompts import build, read_label

DATA = json.loads((LAB / "cases.json").read_text())


@pytest.mark.parametrize(
    ("reply", "reasons_first", "expected"),
    [
        ("REFUND", False, ("REFUND", True)),  # exactly one word: right format
        (" NO_REFUND\n", False, ("NO_REFUND", True)),  # spaces around do not matter
        ("NO_REFUND\n\nExplanation: rule 1 ...", False, ("NO_REFUND", False)),  # extra text
        ("Rule 5 applies.\nANSWER: REFUND", True, ("REFUND", True)),
        ("Rule 5 applies, so REFUND.", True, ("REFUND", False)),  # no ANSWER line
        ("I am not sure.", False, (None, False)),  # no decision at all
    ],
)
def test_read_label(reply, reasons_first, expected):
    assert read_label(reply, reasons_first) == expected


def test_refund_inside_no_refund_is_not_read_as_refund():
    # "NO_REFUND" contains the letters "REFUND": the reader must not see two decisions in it.
    assert read_label("The answer is NO_REFUND.", False) == ("NO_REFUND", False)


def test_exam_is_fair():
    cases, examples = DATA["cases"], DATA["examples"]
    assert len(cases) == 20
    assert {case["answer"] for case in cases} <= set(LABELS)
    # Both decisions are right equally often, so that always answering one word scores 10/20.
    assert sum(case["answer"] == "REFUND" for case in cases) == 10
    # The model is never tested on an example it was shown.
    shown = {example["message"] for example in examples}
    assert not shown & {case["message"] for case in cases}


@pytest.mark.parametrize("name", list(PROMPTS))
def test_every_prompt_contains_the_ticket(name):
    case = DATA["cases"][0]
    messages = build(name, case, DATA["examples"])
    assert messages[-1]["role"] == "user"  # the model answers the last user message
    assert case["message"] in messages[-1]["content"]
