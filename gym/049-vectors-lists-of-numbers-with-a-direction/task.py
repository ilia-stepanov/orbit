"""Your task for 'Vectors: lists of numbers with a direction': norms, angles and the k most
similar rows, by hand.

Fill in the four places marked "# YOUR CODE". Each needs one to three lines. Then run, from the
project folder (~/orbit):

    uv run pytest gym/049-vectors-lists-of-numbers-with-a-direction

The tests say which function is still wrong. When all of them pass, try your functions on the
small examples of the page, and then on the real products of the shop database (read only):

    uv run python gym/049-vectors-lists-of-numbers-with-a-direction/task.py
    uv run python gym/049-vectors-lists-of-numbers-with-a-direction/task.py --real

The solution is at the end of the iteration page, under "Answers: practice". The finished
version is in src/scratch/numbers/vectors.py.

What this file does:
    1. It imports src/scratch/search/similarity.py, where 'Embeddings: meaning as numbers'
       wrote dot, length, normalize, cosine_similarity and normalize_rows, under the short
       name sim (given): sim.length(v) is the length of v. Each is a few lines; read them.
    2. l1_norm() adds up the sizes of the numbers of a vector.                    (gap 1)
    3. angle_degrees() turns the cosine of two vectors into an angle in degrees.  (gap 2)
    4. top_k_loop() finds the k rows of a table most like a query, one row at a time, with a
       Python loop.                                                               (gap 3)
    5. top_k_numpy() finds the same k rows in one line of NumPy.                  (gap 4)
    6. main() prints your functions on the page's examples and, with --real, finds the ten
       products whose sizes have the proportions most like one product's (given).

Words used below:
    vector       an ordered list of numbers, such as [30, 10, 27]: a box 30 cm long, 10 cm high
                 and 27 cm wide
    NumPy array  NumPy's fast list of numbers. np.abs(v) makes every number positive;
                 np.sum(v) adds them up. A 2-D array is a table: one vector per row.
    norm         a way to measure how big a vector is. The L1 norm is |v1| + |v2| + ... ;
                 the usual length (L2 norm) is the square root of v1*v1 + v2*v2 + ...
    cosine similarity  (a . b) / (|a| * |b|): 1 for the same direction, 0 for a right angle,
                 -1 for opposite directions
    arccos       the angle whose cosine is a given number: math.acos(0.5) is 1.047 radians,
                 math.degrees(1.047) is 60 degrees. It only accepts numbers from -1 to 1.
    top k        the k best rows, best first
    tie          two rows with the same score; keep the lower row number first
    np.argsort   the positions that would sort an array from smallest to largest:
                 np.argsort([0.2, 0.9, 0.5]) is [0, 2, 1]. kind="stable" keeps ties in
                 their old order. Sorting -scores puts the largest score first.
    @            table @ vector takes the dot product of every row with the vector: one number
                 per row ('Matrices: tables that transform' explains it fully)
"""

import argparse
import math

import numpy as np

# The functions of 'Embeddings: meaning as numbers', under the short name sim:
# sim.dot, sim.length, sim.normalize, sim.cosine_similarity, sim.normalize_rows.
from scratch.search import similarity as sim


def l1_norm(v) -> float:
    """The L1 norm: |v1| + |v2| + ... + |vn|, the sum of the sizes of the numbers.

    In:  one vector (a list or a NumPy array).  Out: a number >= 0.
    Example: [30, 10, 27] -> 67, the sum of the box's three sides; [3, -4] -> 7.
    """
    v = np.asarray(v, dtype=np.float64)
    # YOUR CODE (gap 1, 1 line): make every number positive (np.abs), add them up (np.sum),
    # and return the result as a float.
    return 0.0


def angle_degrees(a, b) -> float:
    """The angle between two vectors in degrees: arccos of their cosine similarity.

    In:  two vectors of the same dimension, neither all zeros.
    Out: from 0 (the same direction) to 180 (opposite). [3, 4] and [4, 3] -> 16.26.
    Rounding can make the cosine of two vectors that point the same way a hair above 1
    ([1, 1, 1] and [2, 2, 2] give 1.0000000000000002), and math.acos refuses numbers above 1:
    keep the cosine inside [-1, 1] first, with min and max or np.clip.
    """
    if sim.length(a) == 0.0 or sim.length(b) == 0.0:
        raise ValueError("a zero vector has no direction, so it has no angle")
    # YOUR CODE (gap 2, 2 to 3 lines): sim.cosine_similarity(a, b), kept inside [-1, 1];
    # then math.acos of it (radians) and math.degrees of that.
    return math.nan  # "not a number": a placeholder until you write your lines


def top_k_loop(table, query, k: int) -> list[int]:
    """The k rows most like the query by cosine similarity, with a Python loop.

    In:  table, one vector per row (a 2-D array or a list of lists); query, one vector; k.
    Out: a list of at most k row numbers, best first; equal scores keep the lower row first.
    Example: rows [1, 0], [3, 3], [0, 2] and the query [1, 1] with k = 2 -> [1, 0].
    """
    scored = []  # pairs (score, row number)
    for i, row in enumerate(table):
        # YOUR CODE (gap 3a, 1 line): add the pair (sim.cosine_similarity(row, query), i) to
        # scored.
        pass
    # YOUR CODE (gap 3b, 1 line): sort scored by score, largest first. Python's sort is stable:
    # scored.sort(key=...) with key=lambda pair: -pair[0] keeps equal scores in the order they
    # went in, so the lower row stays first.
    return [i for _, i in scored[:k]]  # the row numbers of the first k pairs


def top_k_numpy(table, query, k: int) -> np.ndarray:
    """The same k rows as top_k_loop(), in one line of NumPy, without a Python loop.

    In:  table as a 2-D NumPy array (n, d), query (d,), k.
    Out: a NumPy array of at most k row numbers, best first, ties lower row first.
    Idea: sim.normalize_rows(table) divides every row by its length, sim.normalize(query)
    divides the query by its length; @ then gives every cosine at once (one per row);
    np.argsort of minus the cosines, with kind="stable", gives the rows from best to worst;
    keep the first k.
    """
    # YOUR CODE (gap 4, 1 line)
    return np.zeros(0, dtype=np.int64)


def load_products():
    """Read every product's sizes from the shop database (read only).

    Out: (ids, categories, sizes): two lists, and an array of shape (n, 3) with columns
    length, height, width in cm. The 2 products with a missing size are left out.
    """
    from orbit.data.shop_db import connect  # imported here: only --real needs the database

    with connect() as conn:
        rows = conn.execute(
            """
            select p.product_id,
                   coalesce(t.product_category_name_english, p.product_category_name, '?'),
                   p.product_length_cm, p.product_height_cm, p.product_width_cm
            from products p
            left join category_translation t using (product_category_name)
            where p.product_length_cm is not null and p.product_height_cm is not null
              and p.product_width_cm is not null
            order by p.product_id
            """
        ).fetchall()
    sizes = np.array([r[2:] for r in rows], dtype=np.float64)
    return [r[0] for r in rows], [r[1] for r in rows], sizes


def main() -> None:
    parser = argparse.ArgumentParser(description="Try your vector functions.")
    parser.add_argument("--real", action="store_true", help="use the products of the shop")
    args = parser.parse_args()

    box = [30, 10, 27]
    print(f"L1 norm of {box}: {l1_norm(box)} (the page says 67.0)")
    print(f"length (L2 norm) of {box}: {sim.length(box):.1f} (the page says 41.6)")
    print(f"angle between [3, 4] and [4, 3]: {angle_degrees([3, 4], [4, 3]):.2f} (16.26)")
    print(
        f"angle between [1, 1, 1] and [2, 2, 2]: {angle_degrees([1, 1, 1], [2, 2, 2]):.2f} (0.00)"
    )
    toy = np.array([[1.0, 0.0], [3.0, 3.0], [0.0, 2.0]])
    query = np.array([1.0, 1.0])
    print(f"top 2 of the toy table, loop: {top_k_loop(toy, query, 2)}  (the page says [1, 0])")
    print(f"top 2 of the toy table, NumPy: {top_k_numpy(toy, query, 2).tolist()}")
    if not args.real:
        return

    ids, categories, sizes = load_products()
    me = ids.index("3fd04b238d42b022434a07519d30a354")  # the 30 x 10 x 27 cm product
    print(f"\n{len(ids):,} products; the product: {sizes[me].astype(int).tolist()} cm")
    # Ask for 11 and drop the product itself: it is its own best match.
    loop_rows = [i for i in top_k_loop(sizes, sizes[me], 11) if i != me][:10]
    numpy_rows = [i for i in top_k_numpy(sizes, sizes[me], 11).tolist() if i != me][:10]
    print(f"loop and NumPy give the same ten rows: {loop_rows == numpy_rows}")
    for i in numpy_rows:
        size = "x".join(str(int(x)) for x in sizes[i])
        angle = angle_degrees(sizes[i], sizes[me])
        print(f"  {size:>9} cm   angle {angle:.2f} degrees   {categories[i]}")


if __name__ == "__main__":
    main()
