"""Drill: running totals. Fill the four gaps marked "# YOUR CODE".

Check your lines (from the project folder, ~/orbit):

    uv run pytest gym/052-drill-running-totals

Then run the whole file on Tomás's made-up month of one zone:

    uv run python gym/052-drill-running-totals/task.py

What the file does:
    1. Prefix sums: the running total of a list, with a 0 in front (gap 1), and the sum of any
       stretch of the list from two prefix sums (ready).
    2. Count the stretches whose sum is k: brute force with two loops (ready, the reference),
       a sliding window that is right only when every number is positive (ready, to see it
       fail), and one pass with a hash map of prefix sums (gap 2).
    3. The product of all numbers except the current one, without division (gap 3).
    4. A parallel scan: prefix sums in about log2(n) rounds, each round one NumPy line over the
       whole array (gap 4); the same rounds for the running product of matrices (ready).
    5. main() runs everything on a made-up month of one zone: how the number of free drivers
       changed, minute by minute.

Words used below:
    stretch       a run of numbers that sit next to each other in the list, such as [4, 7, 2]
                  inside [3, 4, 7, 2, -3]; interview puzzles call it a "subarray"
    prefix sum    the sum of the first i numbers of the list: for [3, 4, 7] the prefix sums are
                  0, 3, 7, 14 (the 0 is the sum of no numbers at all)
    running total another name for the prefix sums: the total so far, as on a car's odometer
    hash map      a table of key -> value pairs in which the key itself says where it is stored,
                  so a lookup takes about the same short time with 10 keys or a million;
                  Python's dictionary and Counter are hash maps
    Counter       a dictionary made for counting: a key that is not there counts as 0
    brute force   trying every possibility, here every stretch; slow, but clearly right, so it
                  is the reference that the fast versions are compared with
    NumPy         the Python library for fast math on whole arrays (tables) of numbers at once
    scan          the general name of "running total": a running sum, a running product, a
                  running maximum; "inclusive" counts the current number, "exclusive" does not
    matrix        a table of numbers; "@" multiplies two matrices, and the order matters:
                  A @ B is usually not B @ A
"""

import random
from collections import Counter

import numpy as np

# --- 1. Prefix sums -----------------------------------------------------------------------------


def prefix_sums(numbers: list[int]) -> list[int]:
    """The running totals of the list, with 0 in front.

    In:  a list of n whole numbers.
    Out: a list of n + 1 numbers: sums[i] is the sum of the first i numbers.
         Example: prefix_sums([3, 4, 7]) gives [0, 3, 7, 14]; prefix_sums([]) gives [0].
    """
    sums = [0]  # the sum of no numbers at all
    # YOUR CODE (2 lines): for each number, append the last sum plus this number.
    #   One pass over the list: O(n), not a new sum() for every position, which is O(n²).
    return sums


def range_sum(sums: list[int], i: int, j: int) -> int:
    """The sum of numbers[i] + ... + numbers[j - 1] (positions i up to j, j not included). Ready.

    In:  sums from prefix_sums(numbers), and 0 <= i <= j <= n.
    Out: sums[j] - sums[i]: everything up to j, minus everything before i. O(1), however long
         the stretch. Example: for [3, 4, 7, 2], sums = [0, 3, 7, 14, 16], and range_sum(sums,
         1, 3) = 14 - 3 = 11 = 4 + 7.
    """
    return sums[j] - sums[i]


# --- 2. Count the stretches whose sum is k --------------------------------------------------------


def count_subarrays_brute(numbers: list[int], k: int) -> int:
    """Brute force: every start i, every end j, with a running total. O(n²) time. Ready.

    In:  a list of whole numbers (negative numbers and zeros allowed) and the sum k.
    Out: how many stretches numbers[i..j] (at least one number) add up to k.
         Example: count_subarrays_brute([1, 1, 1], 2) gives 2: [1, 1] at 0..1 and at 1..2.
    Writing sum(numbers[i : j + 1]) inside the two loops would add the stretch again for every
    pair: O(n³). Keeping a running total for each start makes it O(n²).
    """
    count = 0
    for i in range(len(numbers)):
        total = 0
        for j in range(i, len(numbers)):
            total += numbers[j]  # the sum of numbers[i..j], from the sum of numbers[i..j-1]
            if total == k:
                count += 1
    return count


def count_subarrays_window(numbers: list[int], k: int) -> int:
    """A sliding window: right ONLY when every number is positive. O(n) time. Ready.

    In and out: as count_subarrays_brute().
    How: grow the window to the right; while its sum is bigger than k, drop numbers from the
    left. With positive numbers only, dropping a number always makes the sum smaller, so for
    each right end at most one window has the sum k. A zero or a negative number breaks this:
    for [1, -1, 1] and k = 1 it finds 2 stretches, but there are 3 ([1], [1], [1, -1, 1]).
    """
    count = 0
    total = 0  # the sum of numbers[left..right]
    left = 0
    for right, number in enumerate(numbers):
        total += number
        while total > k and left <= right:
            total -= numbers[left]  # the leftmost number leaves the window
            left += 1
        if total == k:
            count += 1
    return count


def count_subarrays_k(numbers: list[int], k: int) -> int:
    """One pass with a hash map of the prefix sums seen so far. O(n) time, O(n) memory.

    In and out: as count_subarrays_brute(), for any whole numbers, negative ones and zeros too.
    Idea: the stretch from position i to position j adds up to k exactly when
        (prefix sum up to j) - (prefix sum before i) = k,
    that is, when an EARLIER prefix sum equals (the current prefix sum) - k. So walk once,
    keep the current prefix sum, and count how many earlier prefix sums equal it minus k.
    """
    count = 0
    # YOUR CODE (6 lines): seen = Counter({0: 1}) (prefix sum -> how often it appeared so far;
    #   the empty start, before the first number, has the prefix sum 0 and counts once) and
    #   total = 0 (the current prefix sum). For each number: add it to total; add
    #   seen[total - k] to count (each earlier prefix sum equal to total - k starts one stretch
    #   that ends here); then count total in seen. The order matters: look up BEFORE you
    #   store, as in two sum.
    return count


# --- 3. The product of all numbers except the current one ---------------------------------------


def product_except_self_brute(numbers: list[int]) -> list[int]:
    """Brute force: for each position, multiply all the others. O(n²) time. Ready."""
    out = []
    for i in range(len(numbers)):
        product = 1
        for j, number in enumerate(numbers):
            if j != i:
                product *= number
        out.append(product)
    return out


def product_except_self(numbers: list[int]) -> list[int]:
    """For each position, the product of all the OTHER numbers, without any division. O(n).

    In:  a list of whole numbers (zeros and negative numbers allowed).
    Out: a list of the same length: out[i] = the product of every number except numbers[i].
         Example: product_except_self([1, 2, 3, 4]) gives [24, 12, 8, 6].
    Idea: out[i] = (the product of everything LEFT of i) * (the product of everything RIGHT
    of i). Both are running products: one pass from the left, one from the right.
    """
    n = len(numbers)
    out = [1] * n
    # YOUR CODE (8 lines):
    #   Pass 1, left to right: keep left = the product of the numbers before position i
    #     (start at 1, the product of no numbers); set out[i] = left, then left *= numbers[i].
    #   Pass 2, right to left (for i in range(n - 1, -1, -1)): keep right = the product of the
    #     numbers after position i (start at 1); out[i] *= right, then right *= numbers[i].
    #   No "/" and no "//": a test reads your code and fails if it divides.
    return out


# --- 4. A parallel scan: prefix sums in log2(n) rounds -------------------------------------------


def scan_sums(values: np.ndarray) -> tuple[np.ndarray, int]:
    """Inclusive prefix sums in rounds (the Hillis-Steele scan), each round one NumPy line.

    In:  a 1-D NumPy array of n numbers.
    Out: (sums, rounds): sums[i] = values[0] + ... + values[i] (the same as np.cumsum), and the
         number of rounds it took, which is log2(n) rounded up (0 for n <= 1).
         Example: [1, 2, 3, 4, 5, 6, 7, 8] -> [1, 3, 6, 10, 15, 21, 28, 36] in 3 rounds.
    How: in the round with step s (s = 1, 2, 4, 8, ...), every position i >= s adds the value
    that sits s places to its left. After the round with step s, each position holds the sum
    of the last 2*s values up to it (or of all values, near the start). All positions of a round
    can be done at the same time: on a graphics card, by thousands of workers at once.
    """
    x = values.copy()  # a copy: the caller's array stays as it was
    step = 1
    rounds = 0
    while step < len(x):
        # YOUR CODE (3 lines): add to x[step:] the values x[:-step] (one NumPy line: the right
        #   side is computed in full before it is written, so no value is used after it has
        #   changed), then double the step and count the round.
        break  # remove this line when you write yours
    return x, rounds


def matrix_prefix_products(matrices: np.ndarray) -> tuple[np.ndarray, int]:
    """Running products of a list of square matrices, in log2(n) rounds. Ready.

    In:  an array of shape (n, d, d): n matrices of d rows and d columns.
    Out: (products, rounds): products[i] = matrices[0] @ matrices[1] @ ... @ matrices[i].
    The same rounds as scan_sums(), with "@" instead of "+". Matrix multiplication can be
    grouped in any way, (A @ B) @ C = A @ (B @ C), which is what the rounds need; but its order
    cannot change, A @ B is usually not B @ A: so the part from the LEFT always comes first.
    np.matmul (the "@" sign) multiplies a whole stack of matrices pair by pair in one call.
    """
    p = matrices.copy()
    step = 1
    rounds = 0
    while step < len(p):
        p[step:] = p[:-step] @ p[step:]  # left part first: the order of the product is kept
        step *= 2
        rounds += 1
    return p, rounds


# --- 5. Tomás's zone -----------------------------------------------------------------------------


def make_zone_changes(minutes: int = 30 * 24 * 60, seed: int = 52) -> list[int]:
    """How the number of free drivers in one zone changed, minute by minute. Made up.

    In:  the number of minutes (a 30-day month by default) and the seed (the start value of the
         random number generator: the same seed, the same list on every run).
    Out: one whole number per minute, from -3 (three drivers took a ride) to +3 (three finished
         one), zero included.
    """
    rng = random.Random(seed)
    return [rng.randint(-3, 3) for _ in range(minutes)]


def main() -> None:
    """Count the stretches of time in which the zone gained exactly 10 free drivers."""
    changes = make_zone_changes()
    k = 10  # gained exactly ten free drivers: ten drivers waiting with nothing to do
    day = changes[: 24 * 60]  # the first day: 1,440 minutes
    print(f"{len(changes):,} minutes; how often each change happened:")
    print(
        "  "
        + ", ".join(f"{change:+d}: {times:,}" for change, times in sorted(Counter(changes).items()))
    )
    print(f"first day, brute force:     {count_subarrays_brute(day, k):,} stretches")
    print(f"first day, hash map:        {count_subarrays_k(day, k):,} stretches")
    print(f"first day, sliding window:  {count_subarrays_window(day, k):,} (wrong: negatives)")
    print(f"whole month, hash map:      {count_subarrays_k(changes, k):,} stretches")

    sums = prefix_sums(changes)
    if len(sums) == len(changes) + 1:  # only once gap 1 is filled
        print(f"free drivers gained in the second week: {range_sum(sums, 7 * 1440, 14 * 1440)}")

    print(f"product except self of [1, 2, 3, 4]: {product_except_self([1, 2, 3, 4])}")
    scanned, rounds = scan_sums(np.arange(1, 9))
    print(f"scan of 1..8: {scanned.tolist()} in {rounds} rounds")


if __name__ == "__main__":
    main()
