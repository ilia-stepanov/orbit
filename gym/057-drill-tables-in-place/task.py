"""Drill: tables in place. Fill the four gaps marked "# YOUR CODE".

Check your lines (from the project folder, ~/orbit):

    uv run pytest gym/057-drill-tables-in-place

Then run the whole file: Priya's photo with a black frame, then the measurements:

    uv run python gym/057-drill-tables-in-place/task.py

What the file does:
    1. Ready helpers: make a grid of numbers, print it, and turn it by ninety degrees the easy
       way, into a NEW grid. The easy way is the reference that the tests compare with.
    2. Turn a square grid in place with two flips: first the transpose (gap 1), then reverse
       every row for a clockwise turn, or reverse the order of the rows for a counter-clockwise
       turn (gap 2).
    3. Turn a square grid in place layer by layer, moving four numbers at a time (gap 3). The
       counter-clockwise version is ready, as an example to read.
    4. Read a grid of any shape in a spiral: along the top, down the right side, back along the
       bottom, up the left side, then the next ring inside (gap 4). The check for a black frame
       around a photo is ready: it reads only the outer ring.
    5. main() turns a small made-up photo, checks its frame, then measures time and memory on a
       photo of 1,000 x 1,000 pixels: a new grid, the two in-place ways, and NumPy; and the
       memory once more on a photo of 2,000 x 2,000.

Words used below:
    grid          a table of numbers stored as a list of rows; each row is a list.
                  grid[r][c] is the number in row r, column c, both counted from 0.
                  In math this table is a matrix ('Matrices: tables that transform').
    square        as many rows as columns: n x n
    in place      the function changes the grid it was given and builds no second grid;
                  the extra memory is a few variables, whatever the size: O(1) extra memory
    transpose     the grid mirrored over its main diagonal (the line from the top-left corner
                  to the bottom-right one): row r becomes column r
    layer (ring)  the numbers at the same distance from the edge: layer 0 is the outer frame,
                  layer 1 the frame just inside it, and so on
    boundary      in the spiral, the first and last row and column not yet read:
                  top, bottom, left, right
    pixel         one dot of a photo; here one whole number from 0 (black) to 255 (white)
"""

import random

import numpy as np

from scratch.complexity.measure import peak_memory, time_call

# --- 1. Helpers (ready) ---------------------------------------------------------------------------


def make_grid(rows: int, cols: int) -> list[list[int]]:
    """A grid with the numbers 1, 2, 3, ... written row by row.

    In:  the number of rows and of columns.
    Out: a list of `rows` lists. Example: make_grid(2, 3) gives [[1, 2, 3], [4, 5, 6]].
    """
    return [[r * cols + c + 1 for c in range(cols)] for r in range(rows)]


def show(grid: list[list[int]]) -> None:
    """Print a grid, one row per line, each number in a column 4 characters wide."""
    for row in grid:
        print("".join(f"{value:4d}" for value in row))


def rotate_copy_clockwise(grid: list[list[int]]) -> list[list[int]]:
    """Turn a square grid clockwise into a NEW grid. Time O(n²), extra memory O(n²).

    In:  a square grid (n x n). It is not changed.
    Out: a new n x n grid. The rule: the number in row r, column c moves to row c, column
         n - 1 - r. Example: [[1, 2], [3, 4]] gives [[3, 1], [4, 2]].
    """
    n = len(grid)
    turned = [[0] * n for _ in range(n)]  # the second grid: exactly what "in place" avoids
    for r in range(n):
        for c in range(n):
            turned[c][n - 1 - r] = grid[r][c]
    return turned


# --- 2. Turn in place with two flips ------------------------------------------------------------


def transpose_in_place(grid: list[list[int]]) -> None:
    """Mirror a square grid over its main diagonal, in place: grid[r][c] swaps with grid[c][r].

    In:  a square grid. It is changed; nothing is returned (Python's own in-place methods,
         such as list.sort() and list.reverse(), also return None).
    Example: [[1, 2], [3, 4]] becomes [[1, 3], [2, 4]].
    """
    # YOUR CODE (4 lines): n = len(grid). For every row r, and every column c to the RIGHT of
    #   the diagonal (c from r + 1 to n - 1), swap the two cells in one line:
    #   grid[r][c], grid[c][r] = grid[c][r], grid[r][c]
    #   Why only c > r: if c went over all columns, each pair would swap twice, and swapping
    #   twice puts everything back where it was.


def rotate_clockwise(grid: list[list[int]]) -> None:
    """Turn a square grid by ninety degrees clockwise, in place: transpose, then reverse each row.

    Example: [[1, 2], [3, 4]] becomes [[3, 1], [4, 2]].
    """
    # YOUR CODE (3 lines): transpose the grid with transpose_in_place(), then reverse every row
    #   with row.reverse() (it turns the same list around). Not row = row[::-1] or
    #   grid[r] = grid[r][::-1]: those build a new row, and a test checks that every row is
    #   still the same list.


def rotate_counter_clockwise(grid: list[list[int]]) -> None:
    """Turn a square grid by ninety degrees counter-clockwise, in place.

    Example: [[1, 2], [3, 4]] becomes [[2, 4], [1, 3]].
    """
    # YOUR CODE (2 lines): transpose, then reverse the ORDER of the rows: the last row comes
    #   first. grid.reverse() does it in place: it moves the rows, it does not copy them.


# --- 3. Turn in place layer by layer ------------------------------------------------------------


def rotate_layers_clockwise(grid: list[list[int]]) -> None:
    """Turn a square grid clockwise, in place, layer by layer, four numbers at a time.

    For each layer i (0 is the outer frame) and each position j along its top side, four
    cells form a cycle; each number moves one corner on, clockwise:
        top    (i, j)              -> right  (j, n - 1 - i)
        right  (j, n - 1 - i)      -> bottom (n - 1 - i, n - 1 - j)
        bottom (n - 1 - i, n - 1 - j) -> left (n - 1 - j, i)
        left   (n - 1 - j, i)      -> top    (i, j)
    One saved number (`keep`) is all the extra memory.
    """
    # YOUR CODE (8 lines): n = len(grid); for i in range(n // 2) (the layers), and inside it
    #   for j in range(i, n - 1 - i) (the top side of layer i, without its last corner, which is
    #   the first corner of the right side): save keep = grid[i][j], then fill the four cells
    #   of the table above, going BACKWARDS around the cycle, so that each cell is read before
    #   it is overwritten:
    #   top <- left, left <- bottom, bottom <- right, and last right <- keep.
    #   rotate_layers_counter_clockwise() below does the same in the other direction: read it.


def rotate_layers_counter_clockwise(grid: list[list[int]]) -> None:
    """Turn a square grid counter-clockwise, in place, layer by layer. (Ready: read it.)

    The same four cells as in rotate_layers_clockwise(), but each number moves one corner
    the other way: top -> left -> bottom -> right -> top.
    """
    n = len(grid)
    for i in range(n // 2):
        for j in range(i, n - 1 - i):
            keep = grid[i][j]  # save the top number
            grid[i][j] = grid[j][n - 1 - i]  # right -> top
            grid[j][n - 1 - i] = grid[n - 1 - i][n - 1 - j]  # bottom -> right
            grid[n - 1 - i][n - 1 - j] = grid[n - 1 - j][i]  # left -> bottom
            grid[n - 1 - j][i] = keep  # the saved top -> left


# --- 4. Read in a spiral -------------------------------------------------------------------------


def spiral_order(grid: list[list[int]]) -> list[int]:
    """All the numbers of a grid of any shape, read in a clockwise spiral from the top-left.

    In:  a grid with any number of rows and columns, also none ([] or [[]]). It is not changed.
    Out: a list of every number once. Example: make_grid(3, 4), that is
             1  2  3  4
             5  6  7  8
             9 10 11 12
         gives [1, 2, 3, 4, 8, 12, 11, 10, 9, 5, 6, 7].
    """
    if not grid or not grid[0]:
        return []  # no rows, or rows with nothing in them
    out = []
    # YOUR CODE (17 lines): the four boundaries, the first and last row and column not yet read:
    #   top, bottom = 0, len(grid) - 1 and left, right = 0, len(grid[0]) - 1.
    #   Then, while top <= bottom and left <= right, walk one ring:
    #   1. the top row, columns left .. right, then top += 1 (that row is read);
    #   2. the right column, rows top .. bottom, then right -= 1;
    #   3. only if top <= bottom still: the bottom row, columns right .. left (backwards:
    #      range(right, left - 1, -1)), then bottom -= 1;
    #   4. only if left <= right still: the left column, rows bottom .. top (backwards), then
    #      left += 1.
    #   Without the two "only if" checks, a grid with one row or one column left in the middle
    #   is read twice: forwards, then backwards.
    return out


def outer_ring(grid: list[list[int]]) -> list[int]:
    """The numbers of the outer frame only, in the same order as the start of the spiral.

    In:  a grid of any shape. Out: the frame, clockwise from the top-left corner. It reads only
    the frame (about 2 x (rows + cols) numbers), not the whole grid. (Ready.)
    """
    if not grid or not grid[0]:
        return []
    rows, cols = len(grid), len(grid[0])
    ring = list(grid[0])  # the top row
    ring += [grid[r][cols - 1] for r in range(1, rows)]  # the right column, below the corner
    if rows > 1 and cols > 1:
        ring += grid[rows - 1][cols - 2 :: -1]  # the bottom row, right to left, no corner
    if cols > 1:
        ring += [grid[r][0] for r in range(rows - 2, 0, -1)]  # the left column, upwards
    return ring


def has_black_frame(photo: list[list[int]], darkest: int = 30) -> bool:
    """True if every pixel of the outer frame is darker than `darkest` (0 is black). (Ready.)"""
    return all(value < darkest for value in outer_ring(photo))


# --- 5. Priya's photo, and the measurements -------------------------------------------------------


def make_photo(n: int, seed: int = 57) -> list[list[int]]:
    """A made-up square photo: random grey levels 40 to 255, with a black frame of width 1.

    seed is the start value of the random number generator: the same seed, the same photo.
    """
    rng = random.Random(seed)
    photo = [[rng.randrange(40, 256) for _ in range(n)] for _ in range(n)]
    for k in range(n):  # paint the frame black: first and last row, first and last column
        photo[0][k] = photo[n - 1][k] = photo[k][0] = photo[k][n - 1] = 0
    return photo


def main() -> None:
    """Turn a small photo both ways, check its frame, then time and measure every way."""
    # 1. A 4 x 4 grid, turned clockwise in place, and the same object afterwards.
    grid = make_grid(4, 4)
    before = id(grid)  # id(): the number that names an object while it lives
    rotate_clockwise(grid)
    print("make_grid(4, 4) turned clockwise in place:")
    show(grid)
    print(f"same list as before: {id(grid) == before}")

    # 2. Priya's photo: a 6 x 6 picture with a black frame, and one without.
    photo = make_photo(6)
    print(f"\n6 x 6 photo: black frame? {has_black_frame(photo)}")
    photo[0][3] = 200  # one bright pixel on the frame
    print(f"after one bright pixel on the frame: {has_black_frame(photo)}")
    print(f"spiral of make_grid(3, 4): {spiral_order(make_grid(3, 4))}")

    # 3. Time and memory on a 1,000 x 1,000 photo stored as a list of lists.
    n = 1_000
    big = make_photo(n)
    rows_before = [id(row) for row in big]
    print(
        f"\n{n:,} x {n:,} photo as a list of lists (median of 7 runs; memory: peak of new objects)"
    )
    ways = [
        ("new grid (rotate_copy_clockwise)", rotate_copy_clockwise),
        ("transpose + reverse rows", rotate_clockwise),
        ("layer by layer", rotate_layers_clockwise),
    ]
    for name, func in ways:
        seconds = time_call(func, big, repeats=7).median  # the in-place ways turn `big` each run
        extra = peak_memory(func, big)
        print(f"   {name:34s} {seconds * 1000:8.1f} ms   {extra:>12,} bytes")
    same_rows = [id(row) for row in big] == rows_before
    print(f"   after all the in-place turns: still the same {n:,} row lists? {same_rows}")
    bigger = make_photo(2 * n)  # twice the side: four times the pixels
    copy_bytes = peak_memory(rotate_copy_clockwise, bigger)
    in_place_bytes = peak_memory(rotate_clockwise, bigger)
    print(
        f"   memory at {2 * n:,} x {2 * n:,}: new grid {copy_bytes:,} bytes, in place {in_place_bytes:,} bytes"
    )
    seconds = time_call(spiral_order, big, repeats=7).median
    print(f"   {'spiral_order (reads every pixel)':34s} {seconds * 1000:8.1f} ms")
    seconds = time_call(outer_ring, big, repeats=7).median
    print(f"   {'outer_ring (reads the frame only)':34s} {seconds * 1000:8.3f} ms")

    # 4. The same photo as a NumPy array of bytes (uint8: one byte per pixel).
    array = np.array(big, dtype=np.uint8)
    print(f"\nthe same photo as a NumPy array of {array.nbytes:,} bytes")
    view = np.rot90(array, k=-1)  # k=-1: one turn clockwise; the default k=1 is counter-clockwise
    print(f"   np.rot90 shares memory with the photo: {np.shares_memory(view, array)}")
    print(f"   it agrees with our clockwise turn: {view.tolist() == rotate_copy_clockwise(big)}")

    def assign_back(a: np.ndarray) -> None:
        a[:] = np.rot90(a, k=-1)  # write the turned picture into the same array

    numpy_ways = [
        ("np.rot90 (a view)", lambda a: np.rot90(a, k=-1)),
        ("np.rot90(...).copy() (a new array)", lambda a: np.rot90(a, k=-1).copy()),
        ("a[:] = np.rot90(a, k=-1)", assign_back),
    ]
    for name, func in numpy_ways:
        seconds = time_call(func, array, repeats=7, number=10).median
        extra = peak_memory(func, array)
        print(f"   {name:34s} {seconds * 1000:8.3f} ms   {extra:>12,} bytes")


if __name__ == "__main__":
    main()
