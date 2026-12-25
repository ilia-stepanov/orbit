"""How close two embeddings are, written by hand ('Embeddings: meaning as numbers').

Use it from Python:

    import numpy as np
    from scratch.search.similarity import cosine_similarity, normalize

    a = np.array([3.0, 4.0])
    b = np.array([4.0, 3.0])
    print(normalize(a))               # [0.6 0.8]
    print(cosine_similarity(a, b))    # 0.96

What this file does:
    1. dot() multiplies two vectors number by number and adds the products up.
    2. length() measures how long a vector is: the square root of its dot product with itself.
    3. normalize() divides a vector by its length, so it keeps its direction and gets length 1.
    4. cosine_similarity() compares the directions of two vectors: their dot product divided by
       both lengths. 1 means the same direction, 0 a right angle, -1 opposite directions.
    5. euclidean_distance() measures the straight-line distance between the tips of two vectors.
    6. normalize_rows(), cosine_matrix() and euclidean_matrix() do the same for every row of a
       table at once, the way the reference libraries (scikit-learn, sentence-transformers) take
       their inputs.

Words used below:
    vector       an ordered list of numbers, such as [3, 4]; an embedding is a vector
    dimension    how many numbers a vector has: 2 for [3, 4], 1024 for Qwen3-Embedding-0.6B
    NumPy array  NumPy's fast list of numbers; a 1-D array is one vector, a 2-D array is a table
                 whose rows are vectors
    unit vector  a vector of length 1
    zero vector  a vector of only zeros; it has no direction, so it cannot be normalized.
                 Like scikit-learn, we leave it as it is, and its cosine with anything is 0.

The rule of scratch: NumPy only, no machine learning library. tests/test_scratch_similarity.py
compares every function with NumPy, scikit-learn and sentence-transformers.
"""

import numpy as np


def dot(a: np.ndarray, b: np.ndarray) -> float:
    """The dot product: a1*b1 + a2*b2 + ... + an*bn.

    In:  two vectors of the same dimension.
    Out: one number. Example: [1, 2, 3] and [4, 5, 6] give 1*4 + 2*5 + 3*6 = 32.
    """
    a, b = np.asarray(a, dtype=np.float64), np.asarray(b, dtype=np.float64)
    if a.shape != b.shape:
        raise ValueError(f"the vectors have different shapes: {a.shape} and {b.shape}")
    # Multiply number by number (a * b is a new vector of the products), then add them up.
    return float(np.sum(a * b))


def length(v: np.ndarray) -> float:
    """The length (also called the norm, or L2 norm) of a vector: the square root of v . v.

    In:  one vector.  Out: a number >= 0. Example: [3, 4] -> sqrt(9 + 16) = 5.
    It is Pythagoras' rule: the long side of a right triangle with sides 3 and 4 is 5.
    """
    return float(np.sqrt(dot(v, v)))


def normalize(v: np.ndarray) -> np.ndarray:
    """The vector divided by its length: same direction, length 1.

    In:  one vector.  Out: a new vector. Example: [3, 4] -> [3/5, 4/5] = [0.6, 0.8].
    A zero vector has no direction and is returned unchanged (a copy), as scikit-learn does.
    """
    v = np.asarray(v, dtype=np.float64)
    size = length(v)
    if size == 0.0:
        return v.copy()
    return v / size


def cosine_similarity(a: np.ndarray, b: np.ndarray) -> float:
    """How alike the directions of two vectors are: (a . b) / (|a| * |b|).

    In:  two vectors of the same dimension.
    Out: a number from -1 to 1. Example: [3, 4] and [4, 3] give 24 / (5 * 5) = 0.96.
    It does not change when a vector is made longer or shorter: [6, 8] gives the same 0.96.
    If either vector is the zero vector the answer is 0, as in scikit-learn.
    """
    size_a, size_b = length(a), length(b)
    if size_a == 0.0 or size_b == 0.0:
        return 0.0
    return dot(a, b) / (size_a * size_b)


def euclidean_distance(a: np.ndarray, b: np.ndarray) -> float:
    """The straight-line distance between the tips of two vectors: |a - b|.

    In:  two vectors of the same dimension.
    Out: a number >= 0. Example: [1, 2] and [4, 6] give sqrt(3*3 + 4*4) = 5.
    For two unit vectors it is tied to the cosine: distance squared = 2 - 2 * cosine.
    """
    a, b = np.asarray(a, dtype=np.float64), np.asarray(b, dtype=np.float64)
    return length(a - b)


def normalize_rows(matrix: np.ndarray) -> np.ndarray:
    """Every row of a table divided by its own length (rows of zeros stay zeros).

    In:  a 2-D array, one vector per row, shape (n, d).
    Out: a new array of the same shape whose rows have length 1.
    """
    matrix = np.asarray(matrix, dtype=np.float64)
    # The length of every row at once: square every number, add along each row, square root.
    # keepdims=True keeps the answer as a column of shape (n, 1), so that the division below
    # divides each row by its own length.
    sizes = np.sqrt(np.sum(matrix * matrix, axis=1, keepdims=True))
    sizes[sizes == 0.0] = 1.0  # a row of zeros is divided by 1, so it stays zeros
    return matrix / sizes


def cosine_matrix(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    """The cosine similarity of every row of a with every row of b.

    In:  a of shape (n, d) and b of shape (m, d).
    Out: shape (n, m); the number in row i, column j is cosine_similarity(a[i], b[j]).
    Normalize the rows first; then one matrix product (@) gives all the dot products at once,
    and the dot product of two unit vectors is their cosine.
    """
    return normalize_rows(a) @ normalize_rows(b).T


def euclidean_matrix(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    """The Euclidean distance of every row of a to every row of b, shape (n, m).

    The difference of every pair is made with broadcasting (NumPy repeats a and b to a common
    shape (n, m, d) without copying by hand); fine for the small tables of this iteration.
    """
    a, b = np.asarray(a, dtype=np.float64), np.asarray(b, dtype=np.float64)
    differences = a[:, None, :] - b[None, :, :]  # shape (n, m, d)
    return np.sqrt(np.sum(differences * differences, axis=2))
