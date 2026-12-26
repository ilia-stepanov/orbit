"""Tests for "Inside a Parquet file". They say when your lines in task.py are right.

Run:  uv run pytest gym/087-inside-a-parquet-file

What the tests check:
    1. rle_encode() and rle_decode(): hand-made cases, and the same runs as pyarrow's own
       run-end encoding (pyarrow.compute.run_end_encode) on random lists; decoding gives back
       the list.
    2. dictionary_encode() and dictionary_decode(): the same dictionary and codes as pyarrow's
       pyarrow.compute.dictionary_encode, and back again.
    3. definition_levels(): hand-made cases, a tip of 0.0 kept as a value, and the same number
       of nulls as pyarrow counts.
    4. groups_to_read(): hand-made cases at the edges (low is included, high is not), and on
       real Parquet files written into a temporary folder: the same row groups that pyarrow
       keeps when it skips by statistics (pyarrow.dataset's split_by_row_group).

Words used below:
    pytest        the tool that finds the functions whose names start with test_ and runs them;
                  a test fails when one of its assert lines is false
    tmp_path      a fresh empty folder that pytest makes for one test, and removes later
    run end       pyarrow stores runs as (value, where the run ends): ends [3, 5] mean the first
                  run covers rows 0..2 and the second rows 3..4; the length of a run is its end
                  minus the end before it
    parametrize   runs one test several times, once for each set of inputs in its list
"""

import random

import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.dataset as ds
import pyarrow.parquet as pq
import pytest
import task

# --- 1. Run-length encoding ---------------------------------------------------------------------


@pytest.mark.parametrize(
    ("values", "runs"),
    [
        ([], []),
        ([7], [(7, 1)]),
        ([2, 2, 2, 1, 1, 2], [(2, 3), (1, 2), (2, 1)]),
        (["N", "N", "Y"], [("N", 2), ("Y", 1)]),
        ([0.5] * 1000, [(0.5, 1000)]),
    ],
)
def test_rle_by_hand(values, runs):
    assert task.rle_encode(values) == runs
    assert task.rle_decode(runs) == values


def pyarrow_runs(values):
    """The runs of a list as pyarrow finds them: (value, run length) pairs."""
    encoded = pc.run_end_encode(pa.array(values))
    ends = encoded.run_ends.to_pylist()
    starts = [0] + ends[:-1]
    return list(zip(encoded.values.to_pylist(), [e - s for s, e in zip(starts, ends)], strict=True))


def test_rle_matches_pyarrow_on_random_lists():
    rng = random.Random(87)
    for _ in range(200):
        values = [rng.choice([1, 2, 5]) for _ in range(rng.randint(1, 60))]
        assert task.rle_encode(values) == pyarrow_runs(values)
        assert task.rle_decode(task.rle_encode(values)) == values


# --- 2. Dictionary encoding ---------------------------------------------------------------------


def test_dictionary_by_hand():
    assert task.dictionary_encode(["N", "Y", "N", "N"]) == (["N", "Y"], [0, 1, 0, 0])
    assert task.dictionary_encode([]) == ([], [])
    assert task.dictionary_decode(["N", "Y"], [0, 1, 0]) == ["N", "Y", "N"]


def test_dictionary_matches_pyarrow():
    rng = random.Random(870)
    for _ in range(100):
        values = [rng.choice([7.0, 52.0, 14.5, 6.5, 9.0]) for _ in range(rng.randint(1, 80))]
        dictionary, codes = task.dictionary_encode(values)
        reference = pc.dictionary_encode(pa.array(values))
        assert dictionary == reference.dictionary.to_pylist()
        assert codes == reference.indices.to_pylist()
        assert task.dictionary_decode(dictionary, codes) == values


# --- 3. Definition levels -----------------------------------------------------------------------


def test_definition_levels_by_hand():
    assert task.definition_levels([1.65, None, 0.0, None]) == ([1, 0, 1, 0], [1.65, 0.0])
    assert task.definition_levels([]) == ([], [])
    assert task.definition_levels([None, None]) == ([0, 0], [])


def test_definition_levels_keep_zero_and_match_pyarrow():
    values = [0.0, None, 2.0, 0.0, None, None, 3.5]
    levels, present = task.definition_levels(values)
    assert present == [0.0, 2.0, 0.0, 3.5], "a tip of 0.0 is a value, not a null"
    assert levels.count(0) == pa.array(values).null_count
    assert len(levels) == len(values)


# --- 4. Which row groups to read ----------------------------------------------------------------


@pytest.mark.parametrize(
    ("low", "high", "expected"),
    [
        (5, 7, [0, 1]),  # 5 is the max of group 0: it may hold 5
        (5.5, 6, []),  # between groups 0 and 1: nothing to read
        (9, 10, [1]),  # high is not included: group 2 starts at 10, so it is skipped
        (0, 100, [0, 1, 2]),
        (21, 30, []),
    ],
)
def test_groups_by_hand(low, high, expected):
    assert task.groups_to_read([(1, 5), (6, 9), (10, 20)], low, high) == expected


def write_groups(path, values, rows_per_group):
    """Write one column 'x' into a Parquet file with the given number of rows per row group."""
    pq.write_table(pa.table({"x": values}), path, row_group_size=rows_per_group)


@pytest.mark.parametrize("shuffle", [False, True])
def test_groups_match_pyarrow(tmp_path, shuffle):
    rng = random.Random(8787)
    values = list(range(1000))
    if shuffle:
        rng.shuffle(values)  # unsorted: every group's range is wide, little can be skipped
    path = tmp_path / "x.parquet"
    write_groups(path, values, 100)
    min_max = task.read_min_max(path, "x")
    (fragment,) = ds.dataset(path).get_fragments()
    for _ in range(50):
        low = rng.randint(-50, 1000)
        high = low + rng.randint(1, 300)
        expression = (pc.field("x") >= low) & (pc.field("x") < high)
        kept = [piece.row_groups[0].id for piece in fragment.split_by_row_group(filter=expression)]
        assert task.groups_to_read(min_max, low, high) == kept, f"filter {low} <= x < {high}"
