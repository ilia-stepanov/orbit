"""Your task for 'Matrices: tables that transform': multiply matrices by hand, and check shapes.

Fill in the four places marked "# YOUR CODE". Each needs one to six lines. Then run, from the
project folder (~/orbit):

    uv run pytest gym/050-matrices-tables-that-transform

The tests say which function is still wrong. When all of them pass, run your code on the
order of the shop, on points of a plane, on a shape bug, and against NumPy's clock:

    uv run python gym/050-matrices-tables-that-transform/task.py

That takes about 5 seconds. The solution is at the end of the iteration page, under
"Answers: practice". The finished version is in src/scratch/numbers/matrices.py.

What this file does:
    1. shape() says how many rows and columns a matrix has (given).
    2. check_shapes() checks that (n x m) times (m x p) fits and gives (n x p), or raises
       an error that says which numbers do not match.                              (gap 1)
    3. matvec() multiplies a matrix by a vector: one dot product per row.          (gap 2)
    4. matmul() multiplies two matrices with three loops.                          (gap 3)
    5. transpose() turns rows into columns.                                        (gap 4)
    6. identity() makes the matrix that changes nothing (given).
    7. main() runs your functions on the examples of the page and times your matmul()
       against NumPy's `@` (given).

Words used below:
    matrix       a table of numbers, here a list of rows: [[1, 2, 3], [4, 5, 6]] has 2 rows and
                 3 columns, shape (2, 3). m[i][j] is the number in row i, column j, from 0.
    vector       a list of numbers, such as [5, 6] ('Vectors: lists of numbers with a direction')
    dot product  multiply two lists number by number and add up: [1, 2] . [5, 6] = 5 + 12 = 17
    shape rule   (n x m) times (m x p) gives (n x p): the columns of the left matrix must
                 equal the rows of the right one
    transpose    the same numbers with rows and columns swapped: (2 x 3) becomes (3 x 2)
    raise        stop the function with an error: raise ValueError("message")
"""

import time

import numpy as np


def shape(m: list[list[float]]) -> tuple[int, int]:
    """The shape (rows, columns) of a matrix given as a list of rows.

    In:  a matrix, such as [[1, 2, 3], [4, 5, 6]].  Out: (rows, columns), here (2, 3).
    Raises ValueError if the rows have different lengths.
    """
    lengths = {len(row) for row in m}  # the set of row lengths: one value if all are equal
    if len(lengths) != 1:
        raise ValueError(f"every row must have the same length, got {sorted(lengths)}")
    return len(m), lengths.pop()


def check_shapes(left: tuple[int, int], right: tuple[int, int]) -> tuple[int, int]:
    """The shape of left times right, or an error that says which numbers do not match.

    In:  two shapes, such as (2, 3) and (3, 4).  Out: the shape of the product, here (2, 4).
    Example of the error, for (3, 3) and (2, 3):
        ValueError: cannot multiply: the left matrix has 3 columns but the right one has 2 rows
    """
    # YOUR CODE (gap 1, about 6 lines): unpack the two shapes, n, m_left = left and
    # m_right, p = right. If m_left differs from m_right, raise a ValueError with exactly the
    # message of the example above (put the two numbers in it with an f-string). Otherwise
    # return the shape of the product: (n, p).
    return (0, 0)


def matvec(m: list[list[float]], v: list[float]) -> list[float]:
    """A matrix times a vector: number i of the result is row i of m dotted with v.

    In:  an n x k matrix and a vector of k numbers.  Out: a list of n numbers.
    Example: [[1, 2], [3, 4]] times [5, 6] = [1*5 + 2*6, 3*5 + 4*6] = [17, 39].
    """
    check_shapes(shape(m), (len(v), 1))  # a vector of k numbers is a k x 1 matrix
    result = []
    # YOUR CODE (gap 2, about 5 lines): for every row of m, add up row[j] * v[j] over all
    # positions j, and append the total to result. Use loops, not NumPy.
    return result


def matmul(a: list[list[float]], b: list[list[float]]) -> list[list[float]]:
    """A matrix times a matrix, with three loops.

    In:  an n x m matrix a and an m x p matrix b.  Out: the n x p product, a list of rows.
    c[i][j] = a[i][0] * b[0][j] + a[i][1] * b[1][j] + ... : row i of a dotted with column j of b.
    Example: [[1, 2], [3, 4]] times [[5, 6], [7, 8]] = [[19, 22], [43, 50]] (1*5 + 2*7 = 19).
    """
    n, p = check_shapes(shape(a), shape(b))
    c = [[0.0] * p for _ in range(n)]  # n rows of p zeros
    # YOUR CODE (gap 3, about 7 lines): m = len(b) is the inner size (columns of a = rows of
    # b). Three loops: i over the n rows of a, j over the p columns of b, k over the m inner
    # positions. Add up a[i][k] * b[k][j] over k and put the total into c[i][j].
    return c


def transpose(m: list[list[float]]) -> list[list[float]]:
    """The matrix with rows and columns swapped: the number at (i, j) moves to (j, i).

    In:  an n x k matrix.  Out: its k x n transpose.
    Example: [[1, 2, 3], [4, 5, 6]] -> [[1, 4], [2, 5], [3, 6]].
    """
    shape(m)  # stops with an error if the rows have different lengths
    # YOUR CODE (gap 4, 2 lines): take n, k = shape(m). Return a list of k rows; row j holds
    # m[0][j], m[1][j], ..., m[n-1][j] (column j of m).
    return []


def identity(n: int) -> list[list[float]]:
    """The n x n identity matrix: 1 on the diagonal, 0 elsewhere. I times v is v.

    Example: identity(2) = [[1.0, 0.0], [0.0, 1.0]].
    """
    return [[1.0 if i == j else 0.0 for j in range(n)] for i in range(n)]


def main() -> None:
    """Run your functions on the page's examples, then time matmul() against NumPy (given)."""
    # 1. The order of the shop: rows = price (R$), freight (R$), weight (kg) of ONE unit;
    #    columns = the three products; the basket = how many units of each.
    per_unit = [[47.99, 71.00, 70.00], [14.36, 13.52, 6.76], [7.85, 5.30, 5.30]]
    print("order totals (price, freight, kg):", [round(x, 2) for x in matvec(per_unit, [2, 2, 1])])
    print("            (page: [307.98, 62.52, 31.6])")

    # 2. Points of a plane: turn by 90 degrees, then stretch twice as wide.
    turn = [[0, -1], [1, 0]]  # sends (1, 0) to (0, 1)
    stretch = [[2, 0], [0, 1]]  # doubles x
    print("turn (1, 0):", matvec(turn, [1, 0]), " stretch (1, 1):", matvec(stretch, [1, 1]))
    print("stretch, then turn, (1, 0):", matvec(matmul(turn, stretch), [1, 0]), "(page: [0, 2])")
    print("turn, then stretch, (1, 0):", matvec(matmul(stretch, turn), [1, 0]), "(page: [0, 1])")

    # 3. A shape bug: two orders stored as rows (2 x 3) put on the right of a 3 x 3 table.
    orders_as_rows = [[2, 2, 1], [1, 0, 3]]
    try:
        matmul(per_unit, orders_as_rows)
    except ValueError as error:
        print("matmul(per_unit, orders_as_rows) ->", error)
    totals = matmul(orders_as_rows, transpose(per_unit))  # (2 x 3) times (3 x 3) = (2 x 3)
    print("with a transpose:", [[round(x, 2) for x in row] for row in totals])

    # 4. Your three loops against NumPy's @ on random n x n matrices (median of 3 timings).
    #    A single timing of a very short call is noisy: the lab script of the page times better.
    rng = np.random.default_rng(50)
    for n in (50, 100, 150):
        a, b = rng.normal(size=(n, n)), rng.normal(size=(n, n))
        a_list, b_list = a.tolist(), b.tolist()
        yours, theirs = [], []
        a @ b  # a warm-up call of NumPy, not timed: it wakes up its threads
        for _ in range(3):
            start = time.perf_counter()
            matmul(a_list, b_list)
            yours.append(time.perf_counter() - start)
            start = time.perf_counter()
            a @ b
            theirs.append(time.perf_counter() - start)
        y, t = sorted(yours)[1], sorted(theirs)[1]  # the middle of three: the median
        print(
            f"n = {n:3}: {n**3:>9,} multiplications, yours {y * 1000:8.1f} ms, NumPy {t * 1000:6.3f} ms"
        )


if __name__ == "__main__":
    main()
