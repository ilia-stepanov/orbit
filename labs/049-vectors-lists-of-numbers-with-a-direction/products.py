"""Products as vectors of their three sizes: same shape or same size? ('Vectors: lists of numbers
with a direction').

Run from the project folder (~/orbit); it reads the shop database `orbit` and changes nothing:

    uv run python labs/049-vectors-lists-of-numbers-with-a-direction/products.py
    uv run python labs/049-vectors-lists-of-numbers-with-a-direction/products.py --product 8021eec0

It takes about 6 seconds, most of it the timings. --product takes the start of any
product_id (the default is a furniture_decor product of 30 x 10 x 27 cm).

What the script does:
    1. Reads length, height and width of every product from the `products` table, and counts
       the products with a missing size (they cannot be a vector of three numbers, so they
       are left out).
    2. Prints the three norms of the chosen product (the sum of its sides, its diagonal, its
       longest side) and how the norms spread over all products.
    3. Finds the ten products most like it twice: by cosine similarity (the same proportions,
       whatever the size) and by Euclidean distance (the same size), with the finished code of
       src/scratch/numbers/vectors.py. It checks that the slow loop gives the same ten rows,
       and counts the ties (products with exactly the same score).
    4. Times five ways to find the ten best by cosine on all products: a plain Python loop
       on lists, the loop of scratch (one NumPy call per product), NumPy with a full sort
       (np.argsort), NumPy with np.argpartition, and scratch's top_k(). Every time is the
       median of several repeats (src/scratch/complexity/measure.py).
    5. Times np.argsort against np.argpartition on one million made-up scores (random numbers
       with seed 49), where skipping the full sort starts to matter.

Words used below:
    vector             an ordered list of numbers; here [length, height, width] in cm
    norm               a way to measure how big a vector is: L1 (the sum of the sizes of its
                       numbers), L2 (the straight-line length), max (its largest number)
    cosine similarity  how alike two directions are: 1 for the same direction; for boxes,
                       the same proportions
    Euclidean distance the straight-line distance between the tips of two vectors; for
                       boxes, how different the sizes are, in cm
    median             the middle value after sorting the repeats: one slow repeat, caused by
                       another program on the shared server, does not move it
    np.argsort         the positions that would sort an array, smallest first
    np.argpartition    the positions of the k smallest values first, in no order, without
                       sorting the rest
"""

import argparse
import math

import numpy as np

from orbit.data.shop_db import connect
from scratch.complexity.measure import time_call
from scratch.numbers.vectors import (
    angle_degrees,
    l1_norm,
    length,
    max_norm,
    normalize,
    normalize_rows,
    top_k,
    top_k_loop,
)

# The product of the page: a furniture_decor product of 30 x 10 x 27 cm whose sizes no other
# product has exactly.
DEFAULT_PRODUCT = "3fd04b238d42b022434a07519d30a354"
K = 10


def load_products():
    """Read every product's sizes; return (ids, categories, sizes, how many had a gap).

    Out: ids and categories as lists, sizes as a NumPy array of shape (n, 3) with columns
    length, height, width in cm, and the number of products skipped for a missing size.
    The categories come in English from category_translation, when it has a translation.
    """
    with connect() as conn:
        missing = conn.execute(
            """
            select count(*) from products
            where product_length_cm is null or product_height_cm is null
               or product_width_cm is null
            """
        ).fetchone()[0]
        rows = conn.execute(
            """
            select p.product_id,
                   coalesce(t.product_category_name_english, p.product_category_name, '?'),
                   p.product_length_cm, p.product_height_cm, p.product_width_cm
            from products p
            left join category_translation t using (product_category_name)
            where p.product_length_cm is not null and p.product_height_cm is not null
              and p.product_width_cm is not null
            order by p.product_id   -- a fixed order, so row numbers are the same every run
            """
        ).fetchall()
    ids = [r[0] for r in rows]
    categories = [r[1] for r in rows]
    sizes = np.array([r[2:] for r in rows], dtype=np.float64)
    return ids, categories, sizes, missing


def loop_on_lists(rows: list[list[float]], query: list[float], k: int) -> list[int]:
    """The ten best by cosine with plain Python: lists, math.sqrt, one row at a time.

    In:  the sizes as a list of lists, the query as a list, k.  Out: k row numbers.
    This is the loop anyone writes first; no NumPy inside.
    """
    q_len = math.sqrt(sum(x * x for x in query))
    scored = []
    for i, row in enumerate(rows):
        dot = sum(a * b for a, b in zip(row, query))
        row_len = math.sqrt(sum(a * a for a in row))
        scored.append((dot / (row_len * q_len), i))
    scored.sort(key=lambda pair: -pair[0])  # stable: ties keep the lower row first
    return [i for _, i in scored[:k]]


def numpy_argsort(sizes: np.ndarray, query: np.ndarray, k: int) -> np.ndarray:
    """The one-line NumPy version: every cosine at once, then a full sort."""
    return np.argsort(-(normalize_rows(sizes) @ normalize(query)), kind="stable")[:k]


def numpy_argpartition(sizes: np.ndarray, query: np.ndarray, k: int) -> np.ndarray:
    """Every cosine at once, then the k best by a partition, then a sort of only those k."""
    scores = normalize_rows(sizes) @ normalize(query)
    part = np.argpartition(-scores, k - 1)[:k]  # the k best, in no order
    return part[np.argsort(-scores[part], kind="stable")]


def ms(seconds: float) -> str:
    """A time in milliseconds, with three significant digits."""
    return f"{seconds * 1000:.3g} ms"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--product", default=DEFAULT_PRODUCT, help="start of a product_id")
    args = parser.parse_args()

    # Step 1: the products as vectors.
    ids, categories, sizes, missing = load_products()
    print(f"Products with all three sizes: {len(ids):,} (left out for a missing size: {missing})")
    distinct = len({tuple(row) for row in sizes})
    print(f"Different size vectors among them: {distinct:,}")
    matches = [i for i, pid in enumerate(ids) if pid.startswith(args.product)]
    if len(matches) != 1:
        raise SystemExit(f"--product {args.product!r} matches {len(matches)} products")
    me = matches[0]
    query = sizes[me]
    same_size = int(np.sum(np.all(sizes == query, axis=1))) - 1
    print(f"\nThe product: {ids[me]} ({categories[me]}), row {me}")
    print(f"  sizes [length, height, width] = {query.astype(int).tolist()} cm")
    print(f"  other products with exactly these sizes: {same_size}")

    # Step 2: three norms of the product, and over all products.
    print(f"  L1 norm (sum of the sides):   {l1_norm(query):.1f} cm")
    print(f"  L2 norm (the diagonal):       {length(query):.1f} cm")
    print(f"  max norm (the longest side):  {max_norm(query):.1f} cm")
    l1_all = np.abs(sizes).sum(axis=1)
    l2_all = np.linalg.norm(sizes, axis=1)
    max_all = np.abs(sizes).max(axis=1)
    print("Over all products (smallest / median / largest):")
    for name, values in (("L1", l1_all), ("L2", l2_all), ("max", max_all)):
        print(
            f"  {name:<4} {values.min():6.1f} / {np.median(values):6.1f} / {values.max():6.1f} cm"
        )
    every_cos = normalize_rows(sizes) @ normalize(query)
    angles = np.degrees(np.arccos(np.clip(every_cos, -1.0, 1.0)))
    print(
        f"Angle from the product to every other product: smallest {np.sort(angles)[1]:.2f}, "
        f"median {np.median(angles):.1f}, largest {angles.max():.1f} degrees"
    )

    # Step 3: the ten most like it, by shape and by size.
    for metric, title in (("cosine", "same proportions"), ("euclidean", "same size")):
        rows, values = top_k(sizes, query, K, metric, exclude=me)
        loop_rows, _ = top_k_loop(sizes, query, K, metric, exclude=me)
        same = "the same ten rows" if rows.tolist() == loop_rows else "DIFFERENT rows"
        print(f"\nTop {K} by {metric} ({title}); the loop of scratch gives {same}:")
        for i, value in zip(rows, values):
            size = "x".join(str(int(x)) for x in sizes[i])
            angle = angle_degrees(sizes[i], query)
            dist = length(sizes[i] - query)
            print(
                f"  row {i:>5}  {size:>9} cm  angle {angle:5.2f} deg  distance {dist:5.1f} cm"
                f"  cosine {every_cos[i]:.6f}  {categories[i]}"
            )
        # Ties: rows outside the top k with exactly the k-th score.
        scores = every_cos if metric == "cosine" else np.linalg.norm(sizes - query, axis=1)
        kth = values[-1]
        tied_outside = int(np.sum(scores == kth)) - int(np.sum(values == kth))
        print(f"  products left out with exactly the 10th score: {tied_outside}")

    # Step 4: five ways to the ten best by cosine, timed.
    print(f"\nTiming the ten best by cosine among {len(ids):,} products (median of repeats):")
    as_lists = sizes.tolist()
    q_list = query.tolist()
    # First check that the ways agree. Each finds K + 1 rows: the product itself comes first.
    reference = numpy_argsort(sizes, query, K + 1)
    from_loop = loop_on_lists(as_lists, q_list, K + 1)
    from_part = numpy_argpartition(sizes, query, K + 1)
    from_scratch, _ = top_k(sizes, query, K + 1)
    print(f"  the product itself comes first: {reference[0] == me}")
    print(
        f"  plain loop and argsort, same rows in the same order: {from_loop == reference.tolist()}"
    )
    print(f"  scratch top_k and argsort, same order: {from_scratch.tolist() == reference.tolist()}")
    same_set = set(from_part.tolist()) == set(reference.tolist())
    same_order = from_part.tolist() == reference.tolist()
    same_scores = np.array_equal(every_cos[from_part], every_cos[reference])
    print(
        f"  argpartition and argsort: same rows {same_set}, same order {same_order}, "
        f"same scores in order {same_scores}"
    )
    candidates = [
        ("plain Python loop on lists", loop_on_lists, (as_lists, q_list, K), 7),
        ("scratch top_k_loop (NumPy per row)", top_k_loop, (sizes, query, K), 3),
        ("NumPy, one line with argsort", numpy_argsort, (sizes, query, K), 21),
        ("NumPy with argpartition", numpy_argpartition, (sizes, query, K), 21),
        ("scratch top_k", top_k, (sizes, query, K), 21),
    ]
    medians = {}
    for name, func, call_args, repeats in candidates:
        timing = time_call(func, *call_args, repeats=repeats)
        medians[name] = timing.median
        print(f"  {name:<36} {ms(timing.median):>10}   ({repeats} repeats)")
    loop = medians["plain Python loop on lists"]
    fast = medians["NumPy with argpartition"]
    print(f"  the plain loop takes {loop / fast:.0f} times as long as NumPy with argpartition")

    # Step 5: a full sort against a partition on one million made-up scores.
    scores = np.random.default_rng(49).random(1_000_000)
    sort_t = time_call(lambda: np.argsort(-scores)[:K], repeats=11).median
    part_t = time_call(lambda: np.argpartition(-scores, K - 1)[:K], repeats=11).median
    print("\nOne million random scores (seed 49), the ten best (median of 11):")
    print(f"  np.argsort, then the first ten:      {ms(sort_t)}")
    print(f"  np.argpartition, then the first ten: {ms(part_t)}")


if __name__ == "__main__":
    main()
