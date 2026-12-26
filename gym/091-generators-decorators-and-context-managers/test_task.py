"""Tests for "Generators, decorators and context managers". They say when task.py is right.

Run:  uv run pytest gym/091-generators-decorators-and-context-managers

What the tests check:
    1. batched(): the same batches as Python's own itertools.batched (which gives tuples) on
       hand-made cases and on 500 random ones; it is a generator; it takes from its input
       only what the current batch needs, so it works on an endless stream; a batch handed
       out earlier does not change later; a size below 1 raises ValueError.
    2. timed(): the wrapped function returns the same result; its name and docstring are
       kept (functools.wraps); every call writes one INFO line "NAME took X.X ms" with a
       time that fits; a call that raises still writes its line, and the exception comes
       through.
    3. scratch_folder(): inside the block the folder exists and is new and empty; after the
       block it is gone with everything in it; after a block that raised it is gone too, and
       the exception comes through (not swallowed).

Words used below:
    pytest          the tool that finds the functions whose names start with test_ and runs
                    them; a test fails when one of its assert lines is false
    assert          "this must be true": assert 2 + 2 == 4 passes, assert 2 + 2 == 5 fails
    pytest.raises   `with pytest.raises(ValueError):` passes only if the block raises that kind
    caplog          a pytest fixture (a helper that pytest hands to a test that names it) that
                    catches the log lines written during the test
    tmp_path        a pytest fixture: a new empty folder for each test, deleted later by pytest
    itertools       Python's module of iterator tools; itertools.batched is new in Python 3.12
"""

import inspect
import itertools
import logging
import random
import re
import time

import pytest
import task

# --- 1. batched() ---------------------------------------------------------------------------------


def reference(items, size):
    """The right answer, from Python's own itertools.batched, with lists instead of tuples."""
    return [list(batch) for batch in itertools.batched(items, size)]


@pytest.mark.parametrize(
    ("items", "size"),
    [
        (list(range(10)), 4),  # 4, 4 and a last batch of 2
        (list(range(8)), 4),  # two full batches, no short one
        (list(range(3)), 5),  # fewer items than one batch
        ([], 3),  # no items: no batch at all
        (list("abcde"), 1),  # batches of one
    ],
)
def test_batched_matches_itertools_on_hand_made_cases(items, size):
    assert list(task.batched(items, size)) == reference(items, size)


def test_batched_matches_itertools_on_random_cases():
    rng = random.Random(91)
    for _ in range(500):
        items = [rng.randint(0, 99) for _ in range(rng.randint(0, 40))]
        size = rng.randint(1, 9)
        assert list(task.batched(items, size)) == reference(items, size), (items, size)


def test_batched_is_a_generator():
    assert inspect.isgeneratorfunction(task.batched), "batched must use yield"


class Counting:
    """An endless iterator 0, 1, 2, ... that counts how many items were taken from it."""

    def __init__(self):
        self.taken = 0

    def __iter__(self):
        return self

    def __next__(self):
        self.taken += 1
        return self.taken - 1


def test_batched_takes_only_what_the_batch_needs_from_an_endless_stream():
    stream = Counting()
    batches = task.batched(stream, 3)
    assert stream.taken == 0, "nothing may be read before the first batch is asked for"
    assert next(batches) == [0, 1, 2]
    assert stream.taken == 3, "the first batch must take exactly 3 items"
    assert next(batches) == [3, 4, 5]
    assert stream.taken == 6


def test_a_batch_handed_out_does_not_change_later():
    batches = task.batched(range(7), 3)
    first = next(batches)
    rest = list(batches)
    assert first == [0, 1, 2], "the first batch changed: was the same list reused or cleared?"
    assert rest == [[3, 4, 5], [6]]


def test_batched_refuses_a_size_below_one():
    with pytest.raises(ValueError):
        next(task.batched([1, 2, 3], 0))  # a generator raises at its first next()


# --- 2. timed() ------------------------------------------------------------------------------------


@task.timed
def slow_sum(numbers, pause=0.03):
    """Add up the numbers after a short pause."""
    time.sleep(pause)
    return sum(numbers)


@task.timed
def broken_step():
    """A step that always fails."""
    time.sleep(0.01)
    raise KeyError("order_id")


LINE = re.compile(r"^(\w+) took (\d+\.\d) ms$")  # "slow_sum took 30.1 ms"


def lines_of(caplog):
    """The log lines of logger orbit.gym.timed caught during the test, as (level, text)."""
    return [(r.levelno, r.getMessage()) for r in caplog.records if r.name == "orbit.gym.timed"]


def test_timed_returns_the_result_and_passes_every_argument(caplog):
    caplog.set_level(logging.INFO, logger="orbit.gym.timed")
    assert slow_sum([1, 2, 3]) == 6
    assert slow_sum(numbers=[4, 5], pause=0.0) == 9


def test_timed_keeps_the_name_and_the_docstring():
    assert slow_sum.__name__ == "slow_sum", "use @functools.wraps(func) on the wrapper"
    assert slow_sum.__doc__ == "Add up the numbers after a short pause."
    assert getattr(slow_sum, "__wrapped__", None) is not None, "functools.wraps sets __wrapped__"


def test_timed_logs_one_info_line_with_the_time(caplog):
    caplog.set_level(logging.INFO, logger="orbit.gym.timed")
    slow_sum([1, 2, 3], pause=0.03)
    lines = lines_of(caplog)
    assert len(lines) == 1, f"expected one log line per call, got {lines}"
    level, text = lines[0]
    assert level == logging.INFO
    match = LINE.match(text)
    assert match, f'the line must read "slow_sum took 30.1 ms", got {text!r}'
    assert match.group(1) == "slow_sum"
    assert 25.0 <= float(match.group(2)) < 2000.0, "the time must be in milliseconds"


def test_timed_logs_even_when_the_function_raises(caplog):
    caplog.set_level(logging.INFO, logger="orbit.gym.timed")
    with pytest.raises(KeyError):  # the exception must come through, not be swallowed
        broken_step()
    lines = lines_of(caplog)
    assert len(lines) == 1, "a failing call must be timed too: use try/finally"
    assert LINE.match(lines[0][1]) and lines[0][1].startswith("broken_step took ")


# --- 3. scratch_folder() ---------------------------------------------------------------------------


def test_scratch_folder_exists_inside_and_is_gone_after(tmp_path):
    with task.scratch_folder(tmp_path) as folder:
        assert folder.is_dir() and folder.parent == tmp_path
        assert list(folder.iterdir()) == [], "the folder must start empty"
        (folder / "sub").mkdir()
        (folder / "sub" / "part-0.csv").write_text("ride,fare\n", encoding="utf-8")
    assert not folder.exists(), "the folder and everything in it must be deleted"
    assert list(tmp_path.iterdir()) == []


def test_two_scratch_folders_are_different(tmp_path):
    with task.scratch_folder(tmp_path) as first, task.scratch_folder(tmp_path) as second:
        assert first != second
    assert list(tmp_path.iterdir()) == []


def test_scratch_folder_is_deleted_when_the_block_raises(tmp_path):
    # Two context managers in one with: pytest.raises (outside) checks that the RuntimeError
    # comes through scratch_folder (inside), which must not swallow it.
    with pytest.raises(RuntimeError, match="halfway"), task.scratch_folder(tmp_path) as folder:
        (folder / "part-0.csv").write_text("ride,fare\n", encoding="utf-8")
        raise RuntimeError("the job failed halfway")
    assert not folder.exists(), "a block that raised must not leave its folder: try/finally"
    assert list(tmp_path.iterdir()) == []
