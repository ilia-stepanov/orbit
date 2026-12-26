"""Your task for 'Broadcasting: math without loops': distances between every pair, without loops.

Fill in the four places marked "# YOUR CODE". Each needs one to six lines. Then run, from the
project folder (~/orbit):

    uv run pytest gym/051-broadcasting-math-without-loops

The tests say which function is still wrong. When all of them pass, run the file to see your
functions on the small examples of the page and race your loop-free version against the loops:

    uv run python gym/051-broadcasting-math-without-loops/task.py

The solution is at the end of the iteration page, under "Answers: practice". The finished
version is in src/scratch/numbers/broadcasting.py.

What this file does:
    1. broadcast_shape() works out the shape two arrays get when NumPy combines them.  (gap 1)
    2. sq_dists_loop() measures the squared distance of every pair with loops (given).
    3. sq_dists_broadcast() does the same with one broadcast subtraction.             (gap 2)
    4. sq_dists_dot() does the same with |a - b|^2 = |a|^2 + |b|^2 - 2 a.b.             (gap 3)
    5. center_columns() subtracts from each column its own mean, without changing the
       caller's table.                                                                (gap 4)
    6. main() prints your functions on the page's examples and times them (given).

Words used below:
    shape        the sizes of an array along each direction: (5000, 2) is 5,000 rows of 2
                 numbers, (5000,) one row of 5,000 numbers, (5000, 1) one column
    broadcasting NumPy's rule for combining arrays of different shapes: line the shapes up
                 from the right; in each place the two sizes must be equal or one must be 1;
                 the result takes the larger size, and a size of 1 is reused without copying
    None in []   a[:, None, :] adds a direction of size 1: shape (n, d) becomes (n, 1, d)
    axis         a direction: axis 0 goes down the rows, axis 1 across the columns, axis 2 is
                 the third direction. np.sum(x, axis=2) adds along the third direction.
    keepdims     keepdims=True keeps the summed direction as a size of 1: (n, d) summed over
                 axis 1 gives (n, 1) instead of (n,)
    a @ b.T      the matrix product of a with b turned on its side ('Matrices: tables that
                 transform'): row i, column j is the dot product of a[i] and b[j]
    view         a second name for the same memory, such as a slice a[:10]; writing into it
                 changes the original. x -= y writes into x; x = x - y makes a new array.
"""

import time

import numpy as np


def broadcast_shape(shape_a: tuple, shape_b: tuple) -> tuple:
    """The shape of the result when arrays of shape_a and shape_b are combined (+, -, *, ...).

    In:  two shapes, such as (5000, 1) and (1, 5000).
    Out: the shape of the result, such as (5000, 5000).
    Raises ValueError when they do not fit, such as (5000,) and (3,).
    Examples: (4, 3) and (3,) -> (4, 3); (3, 1) and (4,) -> (3, 4).
    """
    longest = max(len(shape_a), len(shape_b))
    # Steps 1 and 2 of the rule (given): put 1s on the left of the shorter shape.
    a = (1,) * (longest - len(shape_a)) + tuple(shape_a)
    b = (1,) * (longest - len(shape_b)) + tuple(shape_b)
    result = []
    for x, y in zip(a, b):  # the two sizes in the same place, from left to right
        # YOUR CODE (gap 1, about 6 lines): step 3 of the rule. If x == y, or y == 1, the
        # result takes x; else if x == 1, it takes y; otherwise raise ValueError with a short
        # message. Append the size to result.
        pass
    return tuple(result)


def sq_dists_loop(a, b) -> np.ndarray:
    """The squared distance between every row of a and every row of b, with Python loops.

    In:  a of shape (n, d), b of shape (m, d).  Out: shape (n, m).
    Example: a = [[0, 0]], b = [[3, 4]] -> [[25.0]], because 3*3 + 4*4 = 25.
    """
    a, b = np.asarray(a, dtype=np.float64), np.asarray(b, dtype=np.float64)
    out = np.zeros((len(a), len(b)))
    for i in range(len(a)):
        for j in range(len(b)):
            out[i, j] = sum((x - y) ** 2 for x, y in zip(a[i], b[j]))
    return out


def sq_dists_broadcast(a, b) -> np.ndarray:
    """The same squared distances with one broadcast subtraction and no loop.

    In:  a of shape (n, d), b of shape (m, d).  Out: shape (n, m).
    """
    a, b = np.asarray(a, dtype=np.float64), np.asarray(b, dtype=np.float64)
    # YOUR CODE (gap 2, 1 or 2 lines): make a (n, 1, d) and b (1, m, d) with None, subtract,
    # square, and add along axis 2. Return the (n, m) result.
    return np.zeros((len(a), len(b)))


def sq_dists_dot(a, b) -> np.ndarray:
    """The same squared distances with the trick |a - b|^2 = |a|^2 + |b|^2 - 2 a.b.

    In:  a of shape (n, d), b of shape (m, d).  Out: shape (n, m), never below 0.
    """
    a, b = np.asarray(a, dtype=np.float64), np.asarray(b, dtype=np.float64)
    # YOUR CODE (gap 3, about 4 lines): the squared length of every row of a as a column
    # (n, 1) (np.sum with axis=1 and keepdims=True); of every row of b as a row (1, m); then
    # column + row - 2 * (a @ b.T). Clip at 0 with np.maximum(..., 0.0): rounding can make
    # a tiny negative number.
    return np.zeros((len(a), len(b)))


def center_columns(table) -> np.ndarray:
    """Every column minus its own mean, as a NEW table; the caller's table stays as it was.

    In:  shape (n, d).  Out: shape (n, d), every column with mean 0.
    Example: [[1, 10], [3, 30]] -> [[-1, -10], [1, 10]] (the column means are 2 and 20).
    """
    table = np.asarray(table, dtype=np.float64)
    # YOUR CODE (gap 4, 1 line): return table minus the mean of each column (axis=0, with
    # keepdims=True so it has shape (1, d)). Do not use -=: the table may be a view of the
    # caller's array, and -= would change it.
    return table


def main() -> None:
    """Print your functions on the page's examples, then time the three ways."""
    print("broadcast_shape((5000, 1), (1, 5000)) =", broadcast_shape((5000, 1), (1, 5000)))
    print("broadcast_shape((4, 3), (3,))         =", broadcast_shape((4, 3), (3,)))
    a = np.array([[0.0, 0.0], [3.0, 4.0]])
    print("squared distances of [[0, 0], [3, 4]] =", sq_dists_dot(a, a).tolist(), "(page: 25)")
    print("center_columns([[1, 10], [3, 30]])    =", center_columns([[1, 10], [3, 30]]).tolist())
    # 1,000 made-up points of 2 numbers (the same every run: seed 51), against themselves.
    points = np.random.default_rng(51).uniform(0, 100, size=(1_000, 2))
    for name, func in [
        ("loops", sq_dists_loop),
        ("broadcast", sq_dists_broadcast),
        ("trick", sq_dists_dot),
    ]:
        start = time.perf_counter()
        func(points, points)
        print(f"{name:>10}: {(time.perf_counter() - start) * 1000:9.1f} ms for 1,000,000 pairs")


if __name__ == "__main__":
    main()
