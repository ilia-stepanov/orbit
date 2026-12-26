"""Vectors in general: norms, angles, shadows and the k most similar rows of a table.

This is the module of 'Vectors: lists of numbers with a direction'.

Use it from Python:

    import numpy as np
    from scratch.numbers.vectors import angle_degrees, l1_norm, max_norm, top_k

    box = np.array([30.0, 10.0, 27.0])            # a product: length, height, width in cm
    print(l1_norm(box), max_norm(box))            # 67.0 30.0: the sum of the sides, the longest
    print(angle_degrees([3, 4], [4, 3]))          # 16.26: the angle between two arrows
    table = np.array([[1.0, 0.0], [3.0, 3.0], [0.0, 2.0]])
    rows, scores = top_k(table, np.array([1.0, 1.0]), k=2)
    print(rows, scores)                           # [1 0] [1. 0.7071]: rows 0 and 2 tie

What this file does:
    1. It takes the five basic operations from scratch.search.similarity, the module of
       'Embeddings: meaning as numbers': dot, length, normalize, cosine_similarity and
       euclidean_distance. They are the same math for any vector, so they are written once,
       there, and imported here. This file adds what that page did not need.
    2. l1_norm(), max_norm() and lp_norm() are the other ways to measure how big a vector is.
       length() (the L2 norm) is lp_norm() with p = 2.
    3. manhattan_distance() is the distance that goes along the axes, like a taxi in a city
       of square blocks: the L1 norm of the difference.
    4. angle_degrees() turns the cosine of two vectors into an angle in degrees, which is
       easier to read when every cosine is 0.999-something.
    5. scalar_projection() is the dot product read as a picture: how long the shadow of one
       vector is along the direction of another.
    6. row_scores() compares one query vector with every row of a table at once (cosine, dot
       product, Euclidean or Manhattan distance), with NumPy and no Python loop.
    7. top_k_loop() finds the k rows most like the query with a plain Python loop, one row at
       a time. top_k() finds the same rows with NumPy: row_scores() and a partition instead
       of a full sort.

Words used below:
    vector       an ordered list of numbers, such as [30, 10, 27] for a box 30 cm long,
                 10 cm high and 27 cm wide
    dimension    how many numbers a vector has: 3 for a box, 1024 for a text embedding
    NumPy array  NumPy's fast list of numbers. A 1-D array is one vector; a 2-D array is a
                 table whose rows are vectors, of shape (rows, dimension)
    norm         a way to measure how big a vector is; there are several (L1, L2, max)
    query        the vector we search with; the table holds the vectors we search among
    top k        the k best rows, best first
    tie          two rows with the same score; we keep the lower row number first, the way a
                 stable sort (a sort that keeps equal items in their old order) does

The rule of scratch: NumPy only, no machine learning library.
tests/test_scratch_numbers_vectors.py compares every function with NumPy, SciPy and
scikit-learn.
"""

import math

import numpy as np

# The basic operations live in one place only. Importing them means a fix there is a fix
# here, and nobody has to wonder which of two dot products is the right one.
from scratch.search.similarity import (
    cosine_similarity,
    dot,
    euclidean_distance,
    length,
    normalize,
    normalize_rows,
)

__all__ = [
    "METRICS",
    "angle_degrees",
    "cosine_similarity",
    "dot",
    "euclidean_distance",
    "l1_norm",
    "length",
    "lp_norm",
    "manhattan_distance",
    "max_norm",
    "normalize",
    "row_scores",
    "scalar_projection",
    "top_k",
    "top_k_loop",
]

# For each way of comparing: True when a bigger number means "more alike" (a similarity),
# False when a smaller number means "more alike" (a distance).
METRICS = {"cosine": True, "dot": True, "euclidean": False, "manhattan": False}


def _as_vector(v) -> np.ndarray:
    """Turn a list or an array into a 1-D float64 NumPy array (a new name, not a copy)."""
    return np.asarray(v, dtype=np.float64)


def l1_norm(v) -> float:
    """The L1 norm: the sum of the sizes of the numbers, |v1| + |v2| + ... + |vn|.

    In:  one vector.  Out: a number >= 0.
    Example: [30, 10, 27] -> 30 + 10 + 27 = 67, the sum of the three sides of the box.
    [3, -4] -> 3 + 4 = 7: the minus sign is dropped (the absolute value), because a size
    is never negative.
    """
    return float(np.sum(np.abs(_as_vector(v))))


def max_norm(v) -> float:
    """The max norm (also called the L-infinity norm): the largest size of any number.

    In:  one vector.  Out: a number >= 0.
    Example: [30, 10, 27] -> 30, the longest side of the box. [3, -4] -> 4.
    """
    v = _as_vector(v)
    return float(np.max(np.abs(v))) if v.size else 0.0


def lp_norm(v, p: float) -> float:
    """The Lp norm: (|v1|^p + |v2|^p + ... + |vn|^p) to the power 1/p.

    In:  one vector and p >= 1 (math.inf for the max norm).
    Out: a number >= 0. p = 1 gives l1_norm(), p = 2 gives length(), p = inf gives max_norm().
    Example: [3, 4] with p = 2 -> (9 + 16) to the power 1/2 = 5; with p = 1 -> 7.
    The bigger p, the more the largest number decides, until only it counts (p = inf).
    """
    if p < 1:
        raise ValueError(f"p must be at least 1, got {p}: below 1 it is not a norm")
    if math.isinf(p):
        return max_norm(v)
    v = _as_vector(v)
    return float(np.sum(np.abs(v) ** p) ** (1.0 / p))


def manhattan_distance(a, b) -> float:
    """The distance along the axes: |a1 - b1| + |a2 - b2| + ... + |an - bn|.

    In:  two vectors of the same dimension.  Out: a number >= 0.
    Example: [1, 2] and [4, 6] -> 3 + 4 = 7 (the straight line, Euclidean, is 5).
    Named after the streets of Manhattan: a taxi cannot cut across the blocks.
    """
    a, b = _as_vector(a), _as_vector(b)
    if a.shape != b.shape:
        raise ValueError(f"the vectors have different shapes: {a.shape} and {b.shape}")
    return l1_norm(a - b)


def angle_degrees(a, b) -> float:
    """The angle between two vectors, in degrees: arccos(cosine similarity) * 180 / pi.

    In:  two vectors of the same dimension, neither of them all zeros.
    Out: a number from 0 (same direction) through 90 (a right angle) to 180 (opposite).
    Example: [3, 4] and [4, 3] have a cosine of 0.96, and arccos(0.96) = 16.26 degrees.
    np.clip keeps the cosine inside [-1, 1]: rounding can give 1.0000000000000002 for two
    vectors that point the same way, and arccos of a number above 1 is not defined.
    A zero vector has no direction, so it has no angle: we raise an error instead of
    returning the 90 degrees that its cosine of 0 would suggest.
    """
    if length(a) == 0.0 or length(b) == 0.0:
        raise ValueError("a zero vector has no direction, so it has no angle")
    cosine = float(np.clip(cosine_similarity(a, b), -1.0, 1.0))
    return math.degrees(math.acos(cosine))


def scalar_projection(a, onto) -> float:
    """How long the shadow of a is along the direction of `onto`: a . (onto / |onto|).

    In:  the vector a, and the vector `onto` that gives the direction (not all zeros).
    Out: a number; negative when a points more than 90 degrees away from `onto`.
    Example: a = [3, 4], onto = [1, 0] (the floor) -> 3: the light from straight above
    throws the arrow's shadow 3 long along the floor. onto = [10, 0] gives 3 too: only the
    direction of `onto` matters. This is what a dot product measures, once one of the two
    vectors has length 1: a . b = |a| * |b| * cos(angle) = |b| * (|a| * cos(angle)).
    """
    if length(onto) == 0.0:
        raise ValueError("a zero vector has no direction to cast a shadow on")
    return dot(a, normalize(onto))


def row_scores(table, query, metric: str = "cosine") -> np.ndarray:
    """Compare the query with every row of the table at once, without a Python loop.

    In:  table of shape (n, d), one vector per row; query of shape (d,); metric, one of
         "cosine", "dot", "euclidean", "manhattan".
    Out: n numbers, one per row. For cosine and dot, bigger is more alike; for the two
         distances, smaller is more alike (see METRICS).
    How:
      - dot:       table @ query. With a table on the left and a vector on the right, @ takes
                   the dot product of every row with the vector ('Matrices: tables that
                   transform' explains this product).
      - cosine:    the same with every row and the query divided by their lengths first
                   (normalize_rows from scratch.search.similarity; zero rows stay zero and
                   get a cosine of 0).
      - euclidean: table - query subtracts the query from every row (NumPy repeats the query
                   for each row: 'Broadcasting: math without loops' explains the rule), then
                   the length of each row of differences.
      - manhattan: the same differences, then the sum of their sizes along each row.
    axis=1 means "along each row": one answer per row.
    """
    if metric not in METRICS:
        raise ValueError(f"unknown metric {metric!r}; choose one of {sorted(METRICS)}")
    table = np.asarray(table, dtype=np.float64)
    query = _as_vector(query)
    if table.ndim != 2 or table.shape[1] != query.shape[0]:
        raise ValueError(f"table {table.shape} and query {query.shape} do not fit")
    if metric == "dot":
        return table @ query
    if metric == "cosine":
        return normalize_rows(table) @ normalize(query)
    differences = table - query
    if metric == "euclidean":
        return np.sqrt(np.sum(differences * differences, axis=1))
    return np.sum(np.abs(differences), axis=1)


def _one_score(row, query, metric: str) -> float:
    """The score of one row, with the functions for two vectors (used by top_k_loop)."""
    if metric == "cosine":
        return cosine_similarity(row, query)
    if metric == "dot":
        return dot(row, query)
    if metric == "euclidean":
        return euclidean_distance(row, query)
    return manhattan_distance(row, query)


def top_k_loop(table, query, k: int, metric: str = "cosine", exclude: int | None = None):
    """The k rows most like the query, with a plain Python loop: one row at a time.

    In:  table (n, d), query (d,), k, metric (see row_scores), exclude (a row number to skip,
         for example the query's own row when the query is one of the rows).
    Out: (rows, scores): two lists of length min(k, rows left), best first; ties keep the
         lower row number first.
    It is the slow way, kept to check the fast one and to time it: one Python step per row.
    """
    if metric not in METRICS:
        raise ValueError(f"unknown metric {metric!r}; choose one of {sorted(METRICS)}")
    bigger_is_better = METRICS[metric]
    scored = []
    for i, row in enumerate(table):  # one row (one product) at a time
        if i == exclude:
            continue
        scored.append((_one_score(row, query, metric), i))
    # Sort by score, best first. Python's sort is stable, and the rows went in in order,
    # so equal scores keep the lower row number first.
    scored.sort(key=lambda pair: -pair[0] if bigger_is_better else pair[0])
    best = scored[: max(k, 0)]
    return [i for _, i in best], [score for score, _ in best]


def top_k(table, query, k: int, metric: str = "cosine", exclude: int | None = None):
    """The k rows most like the query, with NumPy: no Python loop over the rows.

    In and out: the same as top_k_loop(), but NumPy arrays instead of lists.
    How:
      1. row_scores() gives one score per row. For distances we flip the sign, so that bigger
         is always better below.
      2. np.partition(-better, k - 1) puts the k best scores first, in no particular order,
         in about n steps (a quickselect: split around one value, then continue only in the
         side that holds place k) instead of the n log n steps of a full sort. Its place k - 1
         holds the k-th best score itself. (np.argpartition does the same and returns the
         positions; the page uses it in its one-line version.)
      3. Ties at the edge: if several rows share the k-th best score, a partition may keep
         any of them. To get the same rows as a full stable sort (and as top_k_loop), we keep
         every row strictly better than the k-th score, then fill up with the tied rows in
         row order. Both steps read the scores once: about n steps each.
      4. Only those k rows are sorted (stable, so ties keep the lower row first).
    """
    if metric not in METRICS:
        raise ValueError(f"unknown metric {metric!r}; choose one of {sorted(METRICS)}")
    scores = row_scores(table, query, metric)
    better = scores if METRICS[metric] else -scores  # bigger is better from here on
    if exclude is not None:
        better = better.copy()  # do not write into the caller's numbers
        better[exclude] = -np.inf  # the excluded row loses to every other row
    n_left = len(better) - (exclude is not None)
    k = min(max(k, 0), n_left)
    if k == 0:
        return np.empty(0, dtype=np.int64), np.empty(0, dtype=np.float64)
    kth_best = -np.partition(-better, k - 1)[k - 1]  # the k-th best score itself
    strictly = np.flatnonzero(better > kth_best)  # every row that beats it, in row order
    tied = np.flatnonzero(better == kth_best)[: k - len(strictly)]  # fill up, in row order
    rows = np.concatenate([strictly, tied])
    rows = rows[np.argsort(-better[rows], kind="stable")]  # sort only these k
    return rows, scores[rows]
