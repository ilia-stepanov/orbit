"""Matrices written by hand: tables of numbers that turn one vector into another
('Matrices: tables that transform').

Use it from Python:

    from scratch.numbers.matrices import matmul, matvec, transpose

    prices = [[47.99, 71.00, 70.00],   # one row per total we want: price of one unit (R$)
              [14.36, 13.52, 6.76],    # freight of one unit (R$)
              [7.85, 5.30, 5.30]]      # weight of one unit (kg)
    basket = [2, 2, 1]                 # how many units of each of the three products
    print(matvec(prices, basket))      # [307.98  62.52  31.6 ]: price, freight, weight
    print(matmul([[1, 2], [3, 4]], [[5, 6], [7, 8]]))   # [[19. 22.] [43. 50.]]

What this file does:
    1. shape() says how many rows and columns a table has, and refuses tables that are not
       rectangular (rows of different lengths).
    2. matmul_shape() checks that two shapes can be multiplied, (n x m) times (m x p), and
       gives the shape of the result, (n x p). If they cannot, it raises an error that says
       which numbers do not match, in plain words.
    3. matvec() multiplies a matrix by a vector with two loops: one dot product per row.
    4. matmul() multiplies two matrices with three loops: one dot product per pair of
       (row of the left matrix, column of the right matrix).
    5. transpose() turns rows into columns; identity() makes the matrix that changes nothing.
    6. count_operations() says how many multiplications and additions matmul() does.
    7. rotation_2d() and scaling_2d() make the matrices that turn and stretch points of a
       plane: the classic example of a linear transformation.

Words used below:
    vector        an ordered list of numbers, such as [2, 2, 1] ('Vectors: lists of numbers
                  with a direction')
    matrix        a table of numbers with n rows and m columns; a list of n rows of m numbers
    shape         (rows, columns): (3, 2) is 3 rows of 2 numbers. NumPy writes it as a tuple.
    dot product   multiply two vectors number by number and add the products up:
                  [1, 2] . [3, 4] = 1*3 + 2*4 = 11
    m[i][j]       the number in row i, column j, counting from 0
    transpose     the same numbers with rows and columns swapped: row i becomes column i
    identity      the square matrix with 1 on the diagonal (top left to bottom right) and 0
                  everywhere else; multiplying by it changes nothing, like multiplying by 1

Why loops, when NumPy's `@` does the same thousands of times faster? To see every
multiplication that a matrix product makes, and to count and time them. The dot product of
two vectors, vectorized, is in scratch.search.similarity ('Embeddings: meaning as numbers');
here the inner loop is written out on purpose, so that the count n x m x p can be seen.

The rule of scratch: NumPy only, no machine learning library.
tests/test_scratch_numbers_matrices.py compares every function with NumPy (and the rotation
with SciPy).
"""

import math

import numpy as np


def shape(m) -> tuple[int, int]:
    """The shape (rows, columns) of a matrix given as a list of rows or a 2-D NumPy array.

    In:  a matrix, for example [[1, 2, 3], [4, 5, 6]].
    Out: (rows, columns), here (2, 3).
    Raises ValueError if it has no rows, if a row is not a list of numbers, or if the rows
    have different lengths (a "ragged" table is not a matrix).
    """
    if isinstance(m, np.ndarray) and m.ndim != 2:  # a NumPy array knows its own dimensions
        raise ValueError(f"a matrix has 2 dimensions (rows, columns), got shape {m.shape}")
    rows = list(m)
    if not rows:
        raise ValueError("a matrix needs at least one row")
    try:
        lengths = {len(row) for row in rows}  # the length of every row, without repeats
    except TypeError:  # a row that is a single number has no length: this was a vector
        raise ValueError("a matrix is a list of rows; this looks like a vector") from None
    if len(lengths) != 1:
        raise ValueError(f"every row of a matrix must have the same length, got {sorted(lengths)}")
    return len(rows), lengths.pop()


def matmul_shape(left: tuple[int, int], right: tuple[int, int]) -> tuple[int, int]:
    """The shape of left times right, or a clear error if they cannot be multiplied.

    In:  the two shapes, for example (2, 3) and (3, 4).
    Out: the shape of the product: (n x m) times (m x p) gives (n x p), here (2, 4).
    The rule: the columns of the left matrix (m) must equal the rows of the right one (m),
    because each number of the result is the dot product of a row of the left matrix (m
    numbers) and a column of the right one (m numbers).
    """
    n, m_left = left
    m_right, p = right
    if m_left != m_right:
        raise ValueError(
            f"cannot multiply a {n}x{m_left} matrix by a {m_right}x{p} matrix: "
            f"the left one has {m_left} columns but the right one has {m_right} rows. "
            f"(n x m) times (m x p) gives (n x p): the two inner numbers must be equal. "
            f"Is one of them stored the other way round (try a transpose)?"
        )
    return n, p


def matvec(m, v) -> np.ndarray:
    """A matrix times a vector, with two loops: one dot product per row.

    In:  an n x m matrix and a vector of m numbers.
    Out: a NumPy array of n numbers; number i is row i of m dotted with v.
    Example: [[1, 2], [3, 4]] times [5, 6] = [1*5 + 2*6, 3*5 + 4*6] = [17, 39].
    """
    vector = np.asarray(v, dtype=np.float64)
    if vector.ndim != 1:
        raise ValueError(f"v must be a vector (1-D), got shape {vector.shape}")
    n, _ = matmul_shape(shape(m), (len(vector), 1))  # a vector of m numbers is m x 1
    rows = np.asarray(m, dtype=np.float64).tolist()  # plain Python floats, as in matmul()
    vector = vector.tolist()
    result = [0.0] * n
    for i in range(n):  # every row of the matrix ...
        total = 0.0
        for j in range(len(vector)):  # ... dotted with the vector
            total += rows[i][j] * vector[j]
        result[i] = total
    return np.array(result)


def matmul(a, b) -> np.ndarray:
    """A matrix times a matrix, with three loops: the textbook way.

    In:  an n x m matrix a and an m x p matrix b (lists of rows or 2-D NumPy arrays).
    Out: the n x p product as a NumPy array: c[i][j] = a[i][0]*b[0][j] + ... + a[i][m-1]*b[m-1][j],
         row i of a dotted with column j of b.
    Example: [[1, 2], [3, 4]] times [[5, 6], [7, 8]] = [[19, 22], [43, 50]]; the top left
    number is 1*5 + 2*7 = 19.
    It makes n x m x p multiplications. The loops run over plain Python lists, because
    reading a NumPy array one number at a time is even slower (each read makes a new object).
    """
    n, p = matmul_shape(shape(a), shape(b))  # raises a clear error if they do not fit
    left = np.asarray(a, dtype=np.float64).tolist()  # plain Python floats
    right = np.asarray(b, dtype=np.float64).tolist()
    m = len(right)  # the inner size: columns of a = rows of b
    c = [[0.0] * p for _ in range(n)]  # n rows of p zeros, a new list for each row
    for i in range(n):  # every row of a ...
        for j in range(p):  # ... with every column of b ...
            total = 0.0
            for k in range(m):  # ... multiplied number by number and added up
                total += left[i][k] * right[k][j]
            c[i][j] = total
    return np.array(c)


def transpose(m) -> np.ndarray:
    """The matrix with rows and columns swapped: the number at (i, j) moves to (j, i).

    In:  an n x m matrix.  Out: its m x n transpose as a NumPy array.
    Example: [[1, 2, 3], [4, 5, 6]] (2 x 3) -> [[1, 4], [2, 5], [3, 6]] (3 x 2).
    """
    n, cols = shape(m)
    rows = np.asarray(m, dtype=np.float64).tolist()
    return np.array([[rows[i][j] for i in range(n)] for j in range(cols)])  # column j -> row j


def identity(n: int) -> np.ndarray:
    """The n x n identity matrix: 1 on the diagonal, 0 elsewhere. I times v is v.

    In:  the size n (at least 1).  Out: a NumPy array. Example: identity(2) = [[1, 0], [0, 1]].
    """
    if n < 1:
        raise ValueError(f"the size must be at least 1, got {n}")
    return np.array([[1.0 if i == j else 0.0 for j in range(n)] for i in range(n)])


def count_operations(n: int, m: int, p: int) -> tuple[int, int]:
    """How many multiplications and additions matmul() makes for (n x m) times (m x p).

    In:  the three sizes.  Out: (multiplications, additions).
    Each of the n x p numbers of the result is a dot product of m pairs: m multiplications
    and m - 1 additions. So n*m*p multiplications and n*p*(m - 1) additions, about 2*n*m*p
    operations in all. For two square 1,000 x 1,000 matrices: a billion multiplications.
    """
    return n * m * p, n * p * (m - 1)


def rotation_2d(degrees: float) -> np.ndarray:
    """The 2 x 2 matrix that turns points of a plane around (0, 0), counterclockwise.

    In:  the angle in degrees.  Out: [[cos a, -sin a], [sin a, cos a]].
    Example: rotation_2d(90) is [[0, -1], [1, 0]]; it sends the point (1, 0) to (0, 1).
    The first column is where (1, 0) lands, the second where (0, 1) lands.
    """
    a = math.radians(degrees)  # cos and sin take the angle in radians: 90 degrees = pi / 2
    return np.array([[math.cos(a), -math.sin(a)], [math.sin(a), math.cos(a)]])


def scaling_2d(sx: float, sy: float) -> np.ndarray:
    """The 2 x 2 matrix that stretches points: x times sx, y times sy.

    In:  the two stretch factors.  Out: [[sx, 0], [0, sy]].
    Example: scaling_2d(2, 1) sends (1, 1) to (2, 1): twice as wide, as tall as before.
    """
    return np.array([[float(sx), 0.0], [0.0, float(sy)]])
