"""Tests for the lab of iteration 008 (thinking on or off). They need no GPU and no model.

They check the two small functions that read the model's reply, and the list of questions:
    find_answer()     finds the number on the last "Answer: ..." line
    split_thinking()  cuts the reply's tokens into the thinking and the answer
"""

import sys
from pathlib import Path

LAB = Path(__file__).parent.parent / "labs" / "008-thinking-models-and-choosing-a-model"
sys.path.insert(0, str(LAB))  # so that "import think_or_not" finds the lab's files

# These two imports must come after the line above.
import think_or_not

from questions import QUESTIONS

END = think_or_not.END_OF_THINKING


def test_find_answer_takes_the_last_answer_line():
    reply = "First I thought Answer: 80, but no.\nThe price falls to 60, then rises.\nAnswer: 75"
    assert think_or_not.find_answer(reply) == 75


def test_find_answer_reads_dollars_commas_decimals_and_bold():
    assert think_or_not.find_answer("Answer: $153.85") == 153.85
    assert think_or_not.find_answer("Answer: 1,000") == 1000
    assert think_or_not.find_answer("**Answer:** 47") == 47


def test_find_answer_without_an_answer_line():
    assert think_or_not.find_answer("The answer is seven.") is None


def test_split_thinking_cuts_after_the_last_end_of_thinking():
    thinking, answer = think_or_not.split_thinking([1, 2, END, 3, 4], "on")
    assert thinking == [1, 2, END]
    assert answer == [3, 4]


def test_split_thinking_with_thinking_off():
    assert think_or_not.split_thinking([5, 6], "off") == ([], [5, 6])


def test_split_thinking_that_never_ended_has_no_answer():
    # Cut off by max_tokens before "</think>": all of it is thinking.
    assert think_or_not.split_thinking([5, 6], "on") == ([5, 6], [])


def test_questions_are_complete():
    ids = [q["id"] for q in QUESTIONS]
    assert len(ids) == len(set(ids)) == 16  # 16 questions with different names
    assert sum(q["group"] == "easy" for q in QUESTIONS) == 8
    assert all(isinstance(q["answer"], int | float) for q in QUESTIONS)
