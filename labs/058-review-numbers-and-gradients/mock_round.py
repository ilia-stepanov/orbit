"""The mock ML coding round of 'Review: numbers and gradients': model answers, checked and timed.

Do not open this file before your round is over: it holds the answers.

Run it from the project folder (~/orbit). No graphics card and no database are needed; the
whole script takes about half a minute, most of it the slow loop of task 1:

    uv run python labs/058-review-numbers-and-gradients/mock_round.py            # every part
    uv run python labs/058-review-numbers-and-gradients/mock_round.py descent    # one part only

What the script does, part by part (each can be run alone):
    shares   Task 1. A made-up year of rides, 8,760 hours × 400 zones, with five empty hours.
             The loop and the vectorized version give the same shares; both are timed. Then
             the two traps: on a square table (24 × 24) the wrong axis runs without an error,
             and np.where(...) still divides 0 by 0 and warns.
    topk     Task 2. 200 queries against a made-up table of 50,000 rows of 64 numbers. Three
             ways to the 10 most similar rows of every query (a loop over the queries, one
             matrix product with a full sort, one matrix product with a partition) give the
             same rows as scikit-learn; all three are timed.
    descent  Task 3. Gradient descent on f(x, y) = x² + x·y + y² − 3x: the gradient checked by
             nudging (and a wrong one caught), the walk with seven learning rates, and the
             steepness of the two lines through the bottom that explains them.

Words used below:
    vectorized    written as operations on whole arrays, with no Python loop over the numbers
    median        the middle value after sorting; on a shared server it is the honest time
    cosine similarity   the dot product of two vectors divided by both lengths: 1 = the same
                  direction, 0 = a right angle, −1 = opposite
    gradient      the slopes of a function, one per input; it points uphill
    learning rate the number the gradient is multiplied by in one step (η, "eta")
    relative error     |a − b| ÷ max(|a|, |b|): a difference compared with the size of the numbers
"""

import argparse
import sys
import warnings
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]  # the project folder
sys.path.insert(0, str(ROOT / "src"))  # so that the imports below work without installing

# These imports must come after the line above.
from scratch.complexity.measure import time_call  # medians of repeated timings ('How fast ...')
from scratch.numbers.derivatives import gradient_check  # formula against nudging ('Slopes ...')

SEED = 58  # every made-up table starts from this seed, so every run sees the same numbers


# ============================================================================ the model answers


def row_shares_loop(counts):
    """The given loop of task 1: each count divided by the total of its row (0 for an empty row)."""
    counts = np.asarray(counts)
    hours, zones = counts.shape
    out = np.zeros((hours, zones))
    for i in range(hours):
        total = 0
        for j in range(zones):
            total += counts[i, j]
        for j in range(zones):
            out[i, j] = counts[i, j] / total if total > 0 else 0.0
    return out


def row_shares(counts):
    """Task 1, the model answer: the same shares with no Python loop.

    In: counts (hours, zones). Out: a new float64 array (hours, zones), rows adding up to 1.
    """
    counts = np.asarray(counts, dtype=np.float64)  # (h, z): a new array of decimals, not a view
    totals = counts.sum(axis=1, keepdims=True)  # (h, 1): one total per hour, kept as a column
    safe = np.where(totals == 0, 1.0, totals)  # an empty hour divides by 1, and 0 / 1 = 0
    return counts / safe  # (h, z) / (h, 1) -> (h, z): each row by its own total


def unit_rows(a):
    """Every row divided by its own length; a row of zeros stays zeros (its cosine is then 0)."""
    lengths = np.linalg.norm(a, axis=1, keepdims=True)  # (rows, 1)
    return a / np.where(lengths == 0, 1.0, lengths)


def top_k_cosine(table, queries, k):
    """Task 2, the model answer: for every query, the k most similar rows, best first.

    In: table (n, d), queries (m, d), k >= 1. Out: row numbers, shape (m, min(k, n)).
    Ties keep the lower row first, because the sort is stable. Cost: O(m × n × d) for the
    product, O(m × n log n) for the sorts; memory m × n for the scores.
    """
    table = np.asarray(table, dtype=np.float64)  # (n, d)
    queries = np.asarray(queries, dtype=np.float64)  # (m, d)
    scores = unit_rows(queries) @ unit_rows(table).T  # (m, d) @ (d, n) -> (m, n): every cosine
    k = min(k, table.shape[0])  # k may be bigger than the table
    return np.argsort(-scores, axis=1, kind="stable")[:, :k]  # biggest first, ties in row order


def top_k_cosine_partition(table, queries, k):
    """Task 2, the faster follow-up: a partition instead of a full sort, with the same ties.

    For each query: find the k-th best score with np.partition (about n steps), keep every row
    strictly better than it, fill up with the rows equal to it in row order, then sort only
    those k. The same rule as top_k() of 'Vectors: lists of numbers with a direction', for
    many queries. The fill-up loop runs once per query (m times), not once per row.
    """
    table = np.asarray(table, dtype=np.float64)
    queries = np.asarray(queries, dtype=np.float64)
    scores = unit_rows(queries) @ unit_rows(table).T  # (m, n)
    k = min(k, table.shape[0])
    kth = -np.partition(-scores, k - 1, axis=1)[:, k - 1 : k]  # (m, 1): each k-th best score
    out = np.empty((len(queries), k), dtype=np.int64)
    for i in range(len(queries)):
        strictly = np.flatnonzero(scores[i] > kth[i, 0])  # better than the k-th, in row order
        tied = np.flatnonzero(scores[i] == kth[i, 0])[: k - len(strictly)]  # fill, row order
        rows = np.concatenate([strictly, tied])
        out[i] = rows[np.argsort(-scores[i, rows], kind="stable")]  # sort only these k
    return out


def top_k_loop_over_queries(table, queries, k):
    """Task 2, the first idea: one query at a time, each with a full stable sort."""
    t_unit = unit_rows(np.asarray(table, dtype=np.float64))
    k = min(k, len(t_unit))
    out = []
    for q in np.asarray(queries, dtype=np.float64):  # one Python step per query
        length = np.linalg.norm(q)
        q_unit = q / length if length > 0 else q
        out.append(np.argsort(-(t_unit @ q_unit), kind="stable")[:k])
    return np.array(out)


def f(p):
    """Task 3: f(x, y) = x² + x·y + y² − 3x. Its lowest point is (2, −1), where f = −3."""
    x, y = p
    return x**2 + x * y + y**2 - 3 * x


def gradient_f(p):
    """Task 3: the gradient by hand. ∂f/∂x = 2x + y − 3 (y held still), ∂f/∂y = x + 2y."""
    x, y = p
    return np.array([2 * x + y - 3, x + 2 * y], dtype=np.float64)


def wrong_gradient_f(p):
    """A classic mistake, for the check: the x·y term forgotten in both slopes."""
    x, y = p
    return np.array([2 * x - 3, 2 * y], dtype=np.float64)


def gradient_descent(gradient, start, lr=0.1, tol=1e-6, max_steps=10_000):
    """Task 3, the model answer: walk downhill; return (point, steps, reason)."""
    x = np.array(start, dtype=np.float64)  # our own copy: the caller's start never changes
    first = None  # the gradient's length at the start, to recognise a walk that flies away
    for step in range(max_steps):  # never loop for ever
        g = np.asarray(gradient(x), dtype=np.float64)  # the slopes here: they point uphill
        size = np.linalg.norm(g)  # how steep: the length of the gradient
        if first is None:
            first = size
        if not np.isfinite(size) or size > 1e6 * first:  # no longer a number, or exploding
            return x, step, "diverged"
        if size <= tol:  # flat enough: we are at the bottom
            return x, step, "converged"
        x = x - lr * g  # one step against the gradient; a new array, not written in place
    return x, max_steps, "max_steps"  # out of steps: say so, it is not convergence


# ================================================================================== the parts


def ms(seconds):
    """Seconds as milliseconds, for printing: 1,440 ms, 92.2 ms, 0.123 ms (three digits or more)."""
    value = seconds * 1000
    if value >= 100:
        return f"{value:,.0f} ms"
    return f"{value:.3g} ms"


def part_shares():
    print("=== task 1: row shares, the loop against NumPy")
    rng = np.random.default_rng(SEED)
    counts = rng.poisson(lam=3.0, size=(8760, 400))  # a year of hours × 400 zones, about 3 each
    empty = [100, 101, 102, 5000, 8000]  # five hours when the app was down
    counts[empty, :] = 0
    print(f"table: {counts.shape[0]:,} hours × {counts.shape[1]} zones = {counts.size:,} cells")

    slow = row_shares_loop(counts)
    fast = row_shares(counts)
    print(
        f"same answer: {np.allclose(slow, fast)}; "
        f"largest difference {np.abs(slow - fast).max():.1e}"
    )
    sums = fast.sum(axis=1)
    print(
        f"rows adding up to 1: {int(np.isclose(sums, 1).sum()):,}; empty rows (all 0): "
        f"{int((sums == 0).sum())}"
    )

    t_loop = time_call(row_shares_loop, counts, repeats=3, warmup=0)
    t_fast = time_call(row_shares, counts, repeats=21)
    print(
        f"loop:       median {ms(t_loop.median)}  "
        f"(3 repeats, {ms(t_loop.best)} to {ms(t_loop.worst)})"
    )
    print(
        f"vectorized: median {ms(t_fast.median)}  "
        f"(21 repeats, {ms(t_fast.best)} to {ms(t_fast.worst)})"
    )
    print(f"vectorized is {t_loop.median / t_fast.median:,.0f} times faster")

    print("--- trap 1: the wrong axis on a square table, 24 hours × 24 zones")
    square = np.random.default_rng(7).poisson(lam=3.0, size=(24, 24))
    wrong = square / square.sum(axis=1)  # (24, 24) / (24,): lined up with the COLUMNS
    right = row_shares(square)
    bad = ~np.isclose(wrong, right)
    print(
        f"no error raised; cells wrong: {int(bad.sum())} of {bad.size}; "
        f"largest difference {np.abs(wrong - right).max():.3f}"
    )
    print(
        f"row sums of the wrong answer: from {wrong.sum(axis=1).min():.3f} "
        f"to {wrong.sum(axis=1).max():.3f}"
    )
    try:
        counts[:3, :5] / counts[:3, :5].sum(axis=1)  # (3, 5) / (3,): not square
    except ValueError as error:
        print(f"on a 3 × 5 table it fails loudly: {error}")

    print("--- trap 2: np.where computes both answers, so 0 / 0 still happens")
    small = np.array([[1, 3], [0, 0]])
    totals = small.sum(axis=1, keepdims=True)
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        result = np.where(totals > 0, small / totals, 0.0)
    print(f"result {result.tolist()} (right), warnings: {[str(w.message) for w in caught]}")


def part_topk():
    print("=== task 2: the 10 most similar rows for 200 queries")
    from sklearn.neighbors import NearestNeighbors  # only here: the answer key

    rng = np.random.default_rng(SEED)
    table = rng.normal(size=(50_000, 64))
    queries = rng.normal(size=(200, 64))
    k = 10
    print(
        f"table {table.shape}, queries {queries.shape}, k = {k}; scores: "
        f"{queries.shape[0]} × {table.shape[0]:,} × 8 bytes = "
        f"{queries.shape[0] * table.shape[0] * 8 / 1e6:.0f} MB"
    )

    a = top_k_loop_over_queries(table, queries, k)
    b = top_k_cosine(table, queries, k)
    c = top_k_cosine_partition(table, queries, k)
    nn = NearestNeighbors(n_neighbors=k, metric="cosine", algorithm="brute").fit(table)
    _, ref = nn.kneighbors(queries)  # scikit-learn: the k smallest cosine distances (1 − cosine)
    print(
        f"loop = product+sort: {np.array_equal(a, b)}; product+partition = product+sort: "
        f"{np.array_equal(b, c)}; = scikit-learn: {np.array_equal(b, ref)}"
    )

    for name, func in [
        ("loop over queries, full sort each", top_k_loop_over_queries),
        ("one product, full sort (model answer)", top_k_cosine),
        ("one product, partition", top_k_cosine_partition),
    ]:
        t = time_call(func, table, queries, k, repeats=7)
        print(f"{name:40s} median {ms(t.median)}  ({ms(t.best)} to {ms(t.worst)})")

    print("--- ties: 40 rows point the same way as the query")
    many = np.vstack([np.tile([0.0, 1.0], (3, 1)), np.tile([1.0, 1.0], (40, 1))])
    q = np.array([[2.0, 2.0]])
    scores = unit_rows(q) @ unit_rows(many).T
    part = np.argpartition(-scores, 4, axis=1)[:, :5]
    print(
        f"stable sort: {top_k_cosine(many, q, 5).tolist()}; partition with the tie rule: "
        f"{top_k_cosine_partition(many, q, 5).tolist()}; bare argpartition: {part.tolist()}"
    )


def part_descent():
    print("=== task 3: gradient descent on f(x, y) = x² + x·y + y² − 3x")
    print(f"f(2, -1) = {f((2.0, -1.0))}; gradient there {gradient_f((2.0, -1.0)).tolist()}")

    point = np.array([0.7, -1.3])  # any point away from the bottom
    right = gradient_check(f, gradient_f, point)
    wrong = gradient_check(f, wrong_gradient_f, point)
    print(
        f"gradient check at {point.tolist()}: "
        f"right formula relative error {right.relative_error:.1e} "
        f"(ok: {right.ok}); x·y forgotten {wrong.relative_error:.2f} (ok: {wrong.ok})"
    )
    p, s, r = gradient_descent(wrong_gradient_f, [0.0, 0.0], lr=0.1)
    print(
        f"the walk with the wrong gradient: {r} after {s} steps at ({p[0]:.4f}, {p[1]:.4f}), "
        f"where f = {f(p):.4f} (the true bottom: f = -3)"
    )

    print("learning rate | steps | reason    | last point")
    for lr in [0.01, 0.1, 0.3, 0.5, 0.6, 0.66, 0.7]:
        p, s, r = gradient_descent(gradient_f, [0.0, 0.0], lr=lr)
        print(
            f"{lr:13} | {s:5} | {r:9} | ({p[0]:.7f}, {p[1]:.7f})"
            if r != "diverged"
            else f"{lr:13} | {s:5} | {r:9} | ({p[0]:.3g}, {p[1]:.3g})"
        )

    print("--- why: the two lines through the bottom")
    for name, direction in [("x and y up together", (1.0, 1.0)), ("x up, y down", (1.0, -1.0))]:
        s = 0.5  # a small distance from the bottom along the line, in each coordinate
        g = gradient_f((2.0 + s * direction[0], -1.0 + s * direction[1]))
        print(
            f"{name}: at s = {s}, gradient {g.tolist()} = {g[0] / s:.0f} × s per coordinate; "
            f"one step multiplies s by 1 − {abs(g[0] / s):.0f}η"
        )


PARTS = {"shares": part_shares, "topk": part_topk, "descent": part_descent}


def main():
    parser = argparse.ArgumentParser(
        description="The mock round's model answers, checked and timed."
    )
    parser.add_argument("part", nargs="?", choices=sorted(PARTS), help="run one part only")
    args = parser.parse_args()
    for name, part in PARTS.items():
        if args.part in (None, name):
            part()
            print()


if __name__ == "__main__":
    main()
