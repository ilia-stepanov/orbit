"""The smallest search engine by meaning: one table of vectors, one multiplication, the best k.

Use it from Python (031 'Chunking' and 032 'The whole RAG pipeline' do):

    from orbit.retrieval.vector_search import VectorIndex

    index = VectorIndex(vectors, items)        # vectors: one row per item, shape (n, dim)
    for result in index.search(query_vector, k=5):
        print(result.score, result.item)

    index.save("data/handbook_pages.npz")       # the "NumPy file in memory" of the plan
    index = VectorIndex.load("data/handbook_pages.npz")

Measure how fast it is, without any model (a table of random vectors):

    uv run python -m orbit.retrieval.vector_search bench                 # 20 and 1,000,000 rows
    uv run python -m orbit.retrieval.vector_search bench --sizes 20,10000 --dim 1024

What this file does:
    1. normalize() makes every vector one unit long, so that a dot product of two of them
       is their cosine similarity (how close their directions are, from -1 to 1).
    2. search() compares the question's vector with EVERY stored vector in one step: a
       matrix-vector product, one dot product per row (brute-force search). Then it keeps
       the k highest scores with np.argpartition, without sorting all of them.
    3. VectorIndex keeps the table of vectors and the items they stand for (page names,
       or pieces of text with their facts), searches it, and saves it to a file and back.
    4. The "bench" command times the search on tables of random vectors: NumPy against a
       Python loop, and finding the best k against sorting everything.

Words used below:
    vector        a list of numbers; here, the embedding of a text (its meaning as numbers)
    matrix        a table of numbers; here, one row per stored vector, shape (n, dim)
    dim           the dimension: how many numbers each vector has (1024 for our model)
    dot product   multiply two vectors number by number and add up the products
    cosine        the dot product of two vectors divided by both lengths; for vectors of
                  length 1 it IS the dot product ('Embeddings: meaning as numbers')
    brute force   compare with every stored item, no shortcut: exact, and O(n) per question
    top-k         the k results with the highest scores
    vectorization doing one operation on a whole array at once (in fast compiled code)
                  instead of a Python loop over its elements
    NumPy         the Python library for fast math on arrays (tables) of numbers
"""

import argparse
import json
import statistics
import time
from dataclasses import dataclass
from pathlib import Path

import numpy as np

# ------------------------------------------------------------------ the core (about 20 lines)


def normalize(vectors: np.ndarray) -> np.ndarray:
    """Scale every vector (every row) to length 1, as float32.

    In:  one vector of shape (dim,) or a matrix of shape (n, dim).
    Out: the same shape, each row divided by its length sqrt(x1² + x2² + ...). A row of
         zeros has no direction and stays zeros (instead of a division by zero).
    keepdims=True keeps the lengths as a column of shape (n, 1), so that dividing the
    (n, dim) matrix by it divides each row by its own length (NumPy "broadcasting").
    """
    vectors = np.asarray(vectors, dtype=np.float32)
    lengths = np.linalg.norm(vectors, axis=-1, keepdims=True)
    return vectors / np.where(lengths == 0, 1, lengths)


def top_k(scores: np.ndarray, k: int) -> np.ndarray:
    """The positions of the k highest scores, best first.

    In:  a 1-D array of scores, one per stored vector, and k.
    Out: an array of at most k row numbers.
    np.argpartition(-scores, k - 1) moves the k smallest values of -scores (the k highest
    scores) into the first k places, in no particular order, in O(n) steps, like a
    quickselect. Then only those k are sorted: O(k log k) instead of O(n log n).
    kind="stable": equal scores keep their row order, so the result is the same every run.
    """
    k = min(k, len(scores))
    if k <= 0:
        return np.empty(0, dtype=np.int64)
    best = np.argpartition(-scores, k - 1)[:k]
    return best[np.argsort(-scores[best], kind="stable")]


def search(matrix: np.ndarray, query: np.ndarray, k: int = 5) -> tuple[np.ndarray, np.ndarray]:
    """Brute-force search by cosine similarity.

    In:  the matrix of stored vectors (n, dim), already normalized; the question's vector
         (dim,), already normalized; and k.
    Out: (rows, scores): the row numbers of the k closest vectors, best first, and their
         cosine similarities.
    matrix @ query is a matrix-vector product: row i of the result is the dot product of
    stored vector i with the question, so all n cosines come out of ONE line of NumPy.
    """
    scores = matrix @ query
    rows = top_k(scores, k)
    return rows, scores[rows]


# ------------------------------------------------------------------ the index


@dataclass(frozen=True)
class Result:
    """One search result: the stored item, its cosine similarity, and its row number."""

    item: object
    score: float
    row: int


class VectorIndex:
    """A table of vectors and the items they stand for, searched by brute force.

    items can be anything that can be written as JSON (the format of web data: text,
    numbers, lists, dicts): page names, or dicts such as {"page": ..., "text": ...}.
    Row i of the matrix is the vector of items[i].
    """

    def __init__(self, vectors: np.ndarray, items: list):
        """In: vectors (n, dim) and a list of n items. The vectors are normalized here, so
        a caller cannot forget it; normalizing a vector of length 1 changes nothing."""
        vectors = np.asarray(vectors, dtype=np.float32)
        if vectors.ndim != 2 or len(vectors) != len(items):
            raise ValueError(f"need one row per item: {vectors.shape} vectors, {len(items)} items")
        self.matrix = normalize(vectors)
        self.items = list(items)

    def __len__(self) -> int:
        """How many items the index holds."""
        return len(self.items)

    @property
    def dim(self) -> int:
        """How many numbers each stored vector has."""
        return self.matrix.shape[1]

    def search(self, query_vector: np.ndarray, k: int = 5) -> list[Result]:
        """The k items closest in meaning to the question's vector, best first.

        In:  the question's vector (dim,) from the same embedding model (it is normalized
             here too), and k.
        Out: a list of at most k Results.
        """
        query = normalize(query_vector)
        if query.shape != (self.dim,):
            raise ValueError(f"query has shape {query.shape}, the index holds {self.dim} dims")
        rows, scores = search(self.matrix, query, k)
        return [Result(self.items[r], float(s), int(r)) for r, s in zip(rows, scores)]

    def save(self, path: str | Path) -> None:
        """Write the index to one .npz file (NumPy's zip of arrays): the matrix, and the
        items as one JSON text. The file is written next to the target and then renamed,
        so a reader never sees half a file."""
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_name(path.name + ".tmp")
        with open(tmp, "wb") as f:  # a file handle, so that NumPy adds no second ".npz"
            np.savez(f, matrix=self.matrix, items=np.array(json.dumps(self.items)))
        tmp.replace(path)

    @classmethod
    def load(cls, path: str | Path) -> "VectorIndex":
        """Read an index written by save(). allow_pickle=False: the file may only hold
        plain arrays, never Python objects that could run code when loaded."""
        with np.load(Path(path), allow_pickle=False) as data:
            return cls(data["matrix"], json.loads(str(data["items"])))


# ------------------------------------------------------------------ the benchmark


def median_seconds(fn, repeats: int) -> float:
    """Run fn() `repeats` times and return the median time of one run, in seconds.
    The median, because other programs share the server and make some runs slow."""
    times = []
    for _ in range(repeats):
        started = time.perf_counter()  # a precise clock for measuring durations
        fn()
        times.append(time.perf_counter() - started)
    return statistics.median(times)


def python_loop_scores(rows: list[list[float]], query: list[float]) -> list[float]:
    """The same scores as matrix @ query, with plain Python: two loops, one multiplication
    and one addition at a time. Each step goes through the Python interpreter."""
    scores = []
    for row in rows:
        total = 0.0
        for a, b in zip(row, query):
            total += a * b
        scores.append(total)
    return scores


def time_one_size(matrix: np.ndarray, query: np.ndarray, k: int) -> dict[str, float]:
    """Time the ways of searching one table, in seconds (medians).

    In:  a normalized matrix (n, dim), a normalized query (dim,), and k.
    Out: a dict from the name of each way to its median time.
    """
    scores = matrix @ query
    repeats = 50 if len(matrix) <= 100_000 else 7  # big tables take long: fewer runs
    return {
        "NumPy search (product + top-k)": median_seconds(lambda: search(matrix, query, k), repeats),
        "  the product alone": median_seconds(lambda: matrix @ query, repeats),
        "  top-k by argpartition": median_seconds(lambda: top_k(scores, k), repeats),
        "  top-k by sorting everything": median_seconds(lambda: np.argsort(-scores)[:k], repeats),
        # a Python loop over the rows, with NumPy's dot product for each row
        "Python loop, np.dot per row": median_seconds(
            lambda: [np.dot(row, query) for row in matrix], 3
        ),
        # Euclidean distances by broadcasting: matrix - query subtracts the (dim,) query from
        # every row of the (n, dim) matrix, which builds a whole new (n, dim) array first
        "Euclidean by broadcasting": median_seconds(lambda: ((matrix - query) ** 2).sum(axis=1), 3),
    }


def bench(sizes: list[int], dim: int, k: int, python_rows: int, seed: int = 0) -> None:
    """Time brute-force search on tables of random unit vectors and print a table.

    In:  the numbers of rows to try, the dimension, k, and how many rows the pure Python
         loop gets (it is thousands of times slower, so it gets a smaller table, and the
         page says so).
    For each size it times the ways of time_one_size(). Random vectors are enough: the
    time does not depend on the numbers in the vectors, only on how many there are.
    """
    rng = np.random.default_rng(seed)  # a seeded generator: the same numbers every run
    print(f"dim {dim}, k {k}, float32; medians of several runs\n")
    for n in sizes:
        matrix = normalize(rng.standard_normal((n, dim), dtype=np.float32))
        query = normalize(rng.standard_normal(dim, dtype=np.float32))
        print(f"rows {n:>9,}   matrix {matrix.nbytes / 1e6:9.1f} MB")
        for name, seconds in time_one_size(matrix, query, k).items():
            print(f"  {name:32}{seconds * 1e3:10.3f} ms")
    # Pure Python on a smaller table: the same work per row, without any NumPy.
    matrix = normalize(rng.standard_normal((python_rows, dim), dtype=np.float32))
    query = normalize(rng.standard_normal(dim, dtype=np.float32))
    rows, q = matrix.tolist(), query.tolist()  # plain Python lists of floats
    t_python = median_seconds(lambda: python_loop_scores(rows, q), 3)
    t_numpy = median_seconds(lambda: matrix @ query, 50)
    # check that both ways give the same scores (up to rounding)
    assert np.allclose(python_loop_scores(rows, q), matrix @ query, atol=1e-4)
    print(f"\nrows {python_rows:>9,}   pure Python loops {t_python * 1e3:10.1f} ms")
    print(f"                 NumPy product     {t_numpy * 1e3:10.3f} ms")
    print(f"                 Python is {t_python / t_numpy:,.0f} times slower")


def main() -> None:
    """Read the command line and run the benchmark."""
    parser = argparse.ArgumentParser(description="Brute-force vector search in NumPy.")
    commands = parser.add_subparsers(dest="command", required=True)
    b = commands.add_parser("bench", help="time the search on random vectors")
    b.add_argument("--sizes", default="20,1000000", help="numbers of rows, e.g. 20,10000")
    b.add_argument("--dim", type=int, default=1024, help="numbers per vector")
    b.add_argument("--k", type=int, default=5, help="how many results to keep")
    b.add_argument("--python-rows", type=int, default=10_000, help="rows for pure Python")
    args = parser.parse_args()
    sizes = [int(s) for s in args.sizes.split(",")]
    bench(sizes, args.dim, args.k, args.python_rows)


if __name__ == "__main__":
    main()
