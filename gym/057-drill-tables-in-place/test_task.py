"""Tests for the drill "tables in place". They say when your lines in task.py are right.

Run:  uv run pytest gym/057-drill-tables-in-place

What the tests check:
    1. transpose_in_place(): the same result as NumPy's transpose, in the same list.
    2. rotate_clockwise() and rotate_counter_clockwise(): the same result as np.rot90 (NumPy's
       ready-made turn) on square grids of size 0 to 7; the grid stays the same list with the
       same row lists inside (that is what "in place" means); almost no extra memory on a grid
       of 300 x 300; four turns bring the grid back.
    3. rotate_layers_clockwise(): the same checks, on even and odd sizes.
    4. spiral_order(): hand-made cases (one row, one column, not square, empty), and 300
       random grids compared with a second, different way of reading a spiral; the grid itself
       is not changed.

Words used below:
    pytest       the tool that finds the functions whose names start with test_ and runs them;
                 a test fails when one of its assert lines is false
    assert       "this must be true": assert 2 + 2 == 4 passes, assert 2 + 2 == 5 fails
    np.rot90     NumPy's turn by ninety degrees: np.rot90(a) turns counter-clockwise,
                 np.rot90(a, k=-1) clockwise. It returns a VIEW (the same numbers read in another
                 order), not a turned copy and not a change of `a`
    id()         the number that names an object while it lives; the same id means the same
                 object, not a copy
    tracemalloc  Python's own tool that counts the memory Python's objects take
"""

import random

import numpy as np
import task

from scratch.complexity.measure import peak_memory


def random_grid(rows, cols, rng):
    """A grid of random whole numbers from -50 to 50 (repeats allowed)."""
    return [[rng.randint(-50, 50) for _ in range(cols)] for _ in range(rows)]


def snapshot(grid):
    """The id of the grid and the ids of its rows (in any order): if they are the same afterwards,
    no list was replaced by a new one. The rows may change places: that is still in place."""
    return id(grid), sorted(id(row) for row in grid)


def check_turn(func, k, sizes):
    """Turn random square grids with func and compare with np.rot90(grid, k), in place."""
    rng = random.Random(57)
    for n in sizes:
        grid = random_grid(n, n, rng)
        expected = np.rot90(np.array(grid, dtype=int).reshape(n, n), k).tolist()
        ids = snapshot(grid)
        func(grid)
        assert grid == expected, (
            f"{func.__name__} on a {n} x {n} grid: got {grid}, expected {expected}"
        )
        assert snapshot(grid) == ids, (
            f"{func.__name__} replaced the grid or one of its rows by a new list: in place means "
            "the same lists, changed (use row.reverse() and grid.reverse(), not row[::-1])"
        )


def check_small_memory(func):
    """func on a 300 x 300 grid may take only a few kilobytes: a second grid would take 700 kB."""
    grid = task.make_grid(300, 300)
    extra = peak_memory(func, grid)
    assert extra < 20_000, f"{func.__name__} took {extra:,} bytes: it builds a copy, not in place"


# --- 1. transpose_in_place ------------------------------------------------------------------------


def test_transpose_small():
    grid = [[1, 2], [3, 4]]
    task.transpose_in_place(grid)
    assert grid == [[1, 3], [2, 4]]


def test_transpose_against_numpy():
    rng = random.Random(1)
    for n in range(8):
        grid = random_grid(n, n, rng)
        expected = np.array(grid, dtype=int).reshape(n, n).T.tolist()
        ids = snapshot(grid)
        task.transpose_in_place(grid)
        assert grid == expected, f"{n} x {n}: got {grid}, expected {expected}"
        assert snapshot(grid) == ids, "the transpose must change the same lists, not make new ones"


# --- 2. Two flips ---------------------------------------------------------------------------------


def test_rotate_clockwise_4x4():
    grid = task.make_grid(4, 4)
    task.rotate_clockwise(grid)
    assert grid == [[13, 9, 5, 1], [14, 10, 6, 2], [15, 11, 7, 3], [16, 12, 8, 4]]


def test_rotate_clockwise_against_numpy():
    check_turn(task.rotate_clockwise, -1, range(8))


def test_rotate_counter_clockwise_against_numpy():
    check_turn(task.rotate_counter_clockwise, 1, range(8))


def test_two_flips_take_almost_no_memory():
    check_small_memory(task.rotate_clockwise)
    check_small_memory(task.rotate_counter_clockwise)


def test_four_turns_and_back():
    grid = task.make_grid(5, 5)
    for _ in range(4):
        task.rotate_clockwise(grid)
    assert grid == task.make_grid(5, 5), "four clockwise turns must give the grid back"
    task.rotate_clockwise(grid)
    task.rotate_counter_clockwise(grid)
    assert grid == task.make_grid(5, 5), "a turn and a turn back must give the grid back"


# --- 3. Layer by layer ----------------------------------------------------------------------------


def test_rotate_layers_against_numpy():
    check_turn(task.rotate_layers_clockwise, -1, range(10))


def test_rotate_layers_matches_the_copy():
    grid = task.make_grid(6, 6)
    expected = task.rotate_copy_clockwise(grid)
    task.rotate_layers_clockwise(grid)
    assert grid == expected


def test_rotate_layers_takes_almost_no_memory():
    check_small_memory(task.rotate_layers_clockwise)


def test_ready_counter_clockwise_layers():
    check_turn(task.rotate_layers_counter_clockwise, 1, range(10))


# --- 4. Spiral ------------------------------------------------------------------------------------


def spiral_by_peeling(grid):
    """A second way to read a spiral: take the top row, turn the rest counter-clockwise, repeat.

    Slow and memory-hungry, but written differently from yours, so the two rarely share a mistake.
    """
    out = []
    a = np.array(grid, dtype=int).reshape(len(grid), len(grid[0]) if grid else 0)
    while a.size:
        out += a[0].tolist()  # the top row, left to right
        a = np.rot90(a[1:])  # the rest, turned so that its right column becomes the top row
    return out


def test_spiral_hand_made_cases():
    assert task.spiral_order(task.make_grid(3, 3)) == [1, 2, 3, 6, 9, 8, 7, 4, 5]
    assert task.spiral_order(task.make_grid(3, 4)) == [1, 2, 3, 4, 8, 12, 11, 10, 9, 5, 6, 7]
    assert task.spiral_order(task.make_grid(4, 3)) == [1, 2, 3, 6, 9, 12, 11, 10, 7, 4, 5, 8]
    assert task.spiral_order(task.make_grid(1, 4)) == [1, 2, 3, 4], (
        "one row: read it once, left to right"
    )
    assert task.spiral_order(task.make_grid(4, 1)) == [1, 2, 3, 4], (
        "one column: read it once, downwards"
    )
    assert task.spiral_order([[7]]) == [7]
    assert task.spiral_order(task.make_grid(2, 2)) == [1, 2, 4, 3]


def test_spiral_empty():
    assert task.spiral_order([]) == [], "no rows: an empty list"
    assert task.spiral_order([[]]) == [], "one row with nothing in it: an empty list"


def test_spiral_against_peeling():
    rng = random.Random(7)
    for _ in range(300):
        rows, cols = rng.randint(1, 7), rng.randint(1, 7)
        grid = random_grid(rows, cols, rng)
        copy = [row[:] for row in grid]
        got = task.spiral_order(grid)
        assert got == spiral_by_peeling(grid), f"{rows} x {cols} grid {grid}: got {got}"
        assert grid == copy, "spiral_order must only read the grid, not change it"


def test_ready_outer_ring_is_the_start_of_the_spiral():
    for rows in range(1, 6):
        for cols in range(1, 6):
            grid = task.make_grid(rows, cols)
            ring = task.outer_ring(grid)
            assert ring == spiral_by_peeling(grid)[: len(ring)]
            assert len(ring) == (rows * cols if min(rows, cols) <= 2 else 2 * (rows + cols) - 4)
