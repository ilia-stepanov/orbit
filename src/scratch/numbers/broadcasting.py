"""Math on whole tables without loops ('Broadcasting: math without loops').

Use it from Python:

    import numpy as np
    from scratch.numbers.broadcasting import broadcast_shape, pairwise_sq_dists_dot

    print(broadcast_shape((5000, 1), (1, 5000)))     # (5000, 5000)
    a = np.array([[0.0, 0.0], [3.0, 4.0]])
    print(pairwise_sq_dists_dot(a, a))               # [[ 0. 25.] [25.  0.]]

What this file does:
    1. broadcast_shape() writes NumPy's broadcasting rule by hand: which shape two or more
       arrays get when they are combined, or an error when they do not fit.
    2. pairwise_sq_dists_loop() measures the squared straight-line distance between every row
       of a and every row of b with plain Python loops: the slow way, kept to compare with.
    3. pairwise_sq_dists_broadcast() does the same with one broadcast subtraction: a as shape
       (n, 1, d), b as shape (1, m, d), so the difference has shape (n, m, d).
    4. pairwise_sq_dists_dot() does the same with the trick |a - b|^2 = |a|^2 + |b|^2 - 2 a.b:
       one matrix product, and no array of shape (n, m, d).
    5. pairwise_distances() takes the square root, row block by row block, so that the memory
       for the work in between stays small; this is the version to use on big tables.
    6. haversine_loop() and haversine_matrix() give the distance in kilometres along the
       Earth's surface between every pair of map positions: with two loops, and with
       broadcasting.
    7. center_columns() subtracts from every column of a table its own mean (axis=0), and
       returns a new table: the caller's table is never changed.

Words used below:
    array        NumPy's table of numbers, all of one type, stored in one block of memory
    shape        the sizes of an array along each direction: (5000, 2) is 5,000 rows of 2
                 numbers; (5000,) is one row of 5,000 numbers
    broadcasting NumPy's rule for combining arrays of different shapes: line the shapes up
                 from the right; two sizes fit when they are equal or one of them is 1; a size
                 of 1 is used again and again along that direction, without being copied
    axis         a direction of an array: axis 0 goes down the rows, axis 1 across the
                 columns. sum(axis=0) adds down each column and removes the rows.
    keepdims     keepdims=True keeps the direction that was summed away as a size of 1, so the
                 answer still lines up with the table: a (5, 3) table gives (1, 3), not (3,)
    view / copy  a view is a second name for the same memory (slicing gives one; writing into
                 it changes the original); a copy is new memory
    pairwise     for every pair: row i of a with row j of b, for all i and all j
    haversine    the formula for the distance between two places on a ball, from their
                 latitude and longitude ('Features from time and place' explains why it works)

Why not scratch.search.similarity.euclidean_matrix? That function, from 'Embeddings: meaning
as numbers', is the broadcast line of step 3 for embeddings, and the search code keeps using
it. This file is the general version for any table of numbers: the three ways side by side,
the trick, the safe square root, and a version that works in blocks to save memory.

The rule of scratch: NumPy and the standard library only, no machine learning library.
tests/test_scratch_numbers_broadcasting.py compares every function with NumPy, scikit-learn
and SciPy.
"""

import math

import numpy as np

EARTH_RADIUS_KM = 6371.0  # the mean radius of the Earth, the same as Orbit's delivery features


def broadcast_shape(*shapes: tuple[int, ...]) -> tuple[int, ...]:
    """The shape that arrays of these shapes get when NumPy combines them (+, -, *, ...).

    In:  two or more shapes, such as (5000, 1) and (1, 5000).
    Out: the shape of the result, such as (5000, 5000).
    Raises ValueError when two sizes in the same place differ and neither is 1.

    The rule, in three steps:
        1. Line the shapes up from the right.
        2. Where a shape is shorter, pretend it has sizes of 1 on its left.
        3. In each place, the sizes must be equal or one of them must be 1; the result takes
           the larger one. A size of 1 is used again for every position of the other.
    Example: (3, 1) and (4,) -> (3, 1) and (1, 4) -> (3, 4).
    numpy.broadcast_shapes() is the reference; the test compares the two.
    """
    longest = max(len(shape) for shape in shapes)
    # Step 2: put 1s on the left of each shorter shape, so all have the same length.
    padded = [(1,) * (longest - len(shape)) + tuple(shape) for shape in shapes]
    result = []
    for sizes in zip(*padded):  # one place at a time, from left to right
        bigger = [size for size in sizes if size != 1]
        if len(set(bigger)) > 1:  # two different sizes, and neither is 1: they do not fit
            raise ValueError(f"shapes {shapes} do not broadcast: sizes {sizes} in one place")
        result.append(bigger[0] if bigger else 1)  # step 3: the size that is not 1, if any
    return tuple(result)


def pairwise_sq_dists_loop(a, b) -> np.ndarray:
    """The squared distance between every row of a and every row of b, with Python loops.

    In:  a of shape (n, d) and b of shape (m, d): n and m points of d numbers each.
    Out: shape (n, m); the number in row i, column j is
         (a[i,0] - b[j,0])^2 + (a[i,1] - b[j,1])^2 + ... + (a[i,d-1] - b[j,d-1])^2.
    Example: a = [[0, 0]], b = [[3, 4]] -> [[25.0]], because 3*3 + 4*4 = 25.
    This is the slow way: n * m * d steps, each run one by one by the Python interpreter.
    """
    rows_a = np.asarray(a, dtype=np.float64).tolist()  # plain Python lists of floats
    rows_b = np.asarray(b, dtype=np.float64).tolist()
    out = []
    for p in rows_a:  # every point of a ...
        out_row = []
        for q in rows_b:  # ... against every point of b
            total = 0.0
            for x, y in zip(p, q):  # every coordinate
                total += (x - y) * (x - y)
            out_row.append(total)
        out.append(out_row)
    return np.array(out, dtype=np.float64).reshape(len(rows_a), len(rows_b))


def pairwise_sq_dists_broadcast(a, b) -> np.ndarray:
    """The same squared distances with one broadcast subtraction: no Python loop.

    In:  a of shape (n, d) and b of shape (m, d).
    Out: shape (n, m).
    How: a[:, None, :] has shape (n, 1, d) and b[None, :, :] has shape (1, m, d). The rule
    gives (n, m, d): every point of a minus every point of b. Square, then add along the last
    axis (the d coordinates). Cost: an array of n * m * d numbers in between, 8 bytes each.
    """
    a, b = np.asarray(a, dtype=np.float64), np.asarray(b, dtype=np.float64)
    differences = a[:, None, :] - b[None, :, :]  # shape (n, m, d): the big temporary array
    return np.sum(differences * differences, axis=2)  # add the d squares: shape (n, m)


def pairwise_sq_dists_dot(a, b) -> np.ndarray:
    """The same squared distances with the trick |a - b|^2 = |a|^2 + |b|^2 - 2 a.b.

    In:  a of shape (n, d) and b of shape (m, d).
    Out: shape (n, m), never below 0.
    How: the squared length of every row of a, as a column (n, 1); of every row of b, as a
    row (1, m); and every dot product at once, a @ b.T, shape (n, m). Broadcasting adds the
    column and the row to the table. No array of shape (n, m, d) is made.
    Why the clip: the three numbers are rounded before they are subtracted, so two points
    very close together can come out as -0.0000001 instead of 0, and the square root of a
    negative number is NaN (not a number). np.maximum(..., 0) sets those to 0.
    """
    a, b = np.asarray(a, dtype=np.float64), np.asarray(b, dtype=np.float64)
    sq_a = np.sum(a * a, axis=1, keepdims=True)  # shape (n, 1): |a_i|^2 for every row i
    sq_b = np.sum(b * b, axis=1)[None, :]  # shape (1, m): |b_j|^2 for every row j
    return np.maximum(sq_a + sq_b - 2.0 * (a @ b.T), 0.0)  # (n, 1) + (1, m) - (n, m)


def pairwise_distances(a, b=None, block_rows: int = 1024) -> np.ndarray:
    """The straight-line (Euclidean) distance between every row of a and every row of b.

    In:  a of shape (n, d); b of shape (m, d), or None to compare a with itself;
         block_rows, how many rows of a to work on at a time.
    Out: shape (n, m), the same as sklearn.metrics.pairwise_distances(a, b).
    How: the trick of pairwise_sq_dists_dot(), then the square root, for block_rows rows of a
    at a time. The answer itself needs n * m * 8 bytes; the work in between needs only about
    block_rows * m * 8 bytes more, whatever n is.
    """
    a = np.asarray(a, dtype=np.float64)
    b = a if b is None else np.asarray(b, dtype=np.float64)
    out = np.empty((a.shape[0], b.shape[0]), dtype=np.float64)  # the answer, filled below
    for start in range(0, a.shape[0], block_rows):
        block = slice(start, start + block_rows)  # rows start, start + 1, ..., one block
        out[block] = np.sqrt(pairwise_sq_dists_dot(a[block], b))
    if b is a:
        np.fill_diagonal(out, 0.0)  # a point is at distance 0 from itself, without rounding
    return out


def haversine_loop(lat, lng) -> np.ndarray:
    """The distance in km along the Earth's surface between every pair of places, with loops.

    In:  lat and lng, the latitude and longitude of n places in degrees (lists or arrays).
    Out: shape (n, n); row i, column j is the distance from place i to place j.
    The formula, for one pair (phi is the latitude and lambda the longitude, in radians):
        h = sin^2((phi2 - phi1) / 2) + cos(phi1) * cos(phi2) * sin^2((lambda2 - lambda1) / 2)
        distance = 2 * R * arcsin(sqrt(h)), with R = 6,371 km
    Example: Sao Paulo (-23.55, -46.63) to Rio de Janeiro (-22.91, -43.17): about 361 km.
    """
    phis = [math.radians(x) for x in lat]  # math.sin and math.cos need radians
    lams = [math.radians(x) for x in lng]
    cosines = [math.cos(p) for p in phis]  # computed once per place, not once per pair
    out = []
    for i in range(len(phis)):  # every place ...
        out_row = []
        for j in range(len(phis)):  # ... against every place
            h = (
                math.sin((phis[j] - phis[i]) / 2) ** 2
                + cosines[i] * cosines[j] * math.sin((lams[j] - lams[i]) / 2) ** 2
            )
            out_row.append(2 * EARTH_RADIUS_KM * math.asin(math.sqrt(min(h, 1.0))))
        out.append(out_row)
    return np.array(out, dtype=np.float64).reshape(len(phis), len(phis))


def haversine_matrix(lat1, lng1, lat2=None, lng2=None) -> np.ndarray:
    """The same distances with broadcasting: a column of places against a row of places.

    In:  lat1, lng1 for n places; lat2, lng2 for m places (or None: the same n places), all in
         degrees.
    Out: shape (n, m) in km.
    How: the first places become a column, shape (n, 1); the second a row, shape (1, m). Every
    step of the formula then works on (n, 1) and (1, m) and gives (n, m): every pair at once.
    """
    phi1 = np.radians(np.asarray(lat1, dtype=np.float64))[:, None]  # column (n, 1)
    lam1 = np.radians(np.asarray(lng1, dtype=np.float64))[:, None]
    if lat2 is None:
        lat2, lng2 = lat1, lng1
    phi2 = np.radians(np.asarray(lat2, dtype=np.float64))[None, :]  # row (1, m)
    lam2 = np.radians(np.asarray(lng2, dtype=np.float64))[None, :]
    h = (
        np.sin((phi2 - phi1) / 2) ** 2
        + np.cos(phi1) * np.cos(phi2) * np.sin((lam2 - lam1) / 2) ** 2
    )  # (1, m) - (n, 1) -> (n, m), and so on for every step
    # h can be a hair above 1 for two places on opposite sides of the Earth, after rounding;
    # arcsin of a number above 1 is NaN, so cap it at 1.
    return 2 * EARTH_RADIUS_KM * np.arcsin(np.sqrt(np.minimum(h, 1.0)))


def center_columns(table) -> np.ndarray:
    """Every column of a table minus its own mean: the columns then have mean 0.

    In:  a table of shape (n, d), such as 4 sizes (weight, length, height, width) of n
         products.
    Out: a NEW table of shape (n, d). The caller's table is not changed, even when it is a
         view of a bigger array.
    How: table.mean(axis=0, keepdims=True) adds down each column and divides by n, shape
    (1, d); broadcasting subtracts that row from each of the n rows.
    The trap it avoids: `table -= table.mean(axis=0)` writes into the caller's memory.
    """
    table = np.asarray(table, dtype=np.float64)
    return table - table.mean(axis=0, keepdims=True)  # (n, d) - (1, d): a new array
