"""Tests for the drill "did you mean? Edit distance". They say when your lines in task.py are right.

Run:  uv run pytest gym/114-drill-did-you-mean-edit-distance
      (add -k recursive, -k table, -k lis or -k coins to run one group)

What the tests check:
    1. edit_distance_recursive() (gap 1), with and without memo: known pairs, and random short
       words compared with a brute force that tries every chain of one-letter changes.
    2. distance_table() (gap 2): the whole table for "reveneu" and "revenue", the first row and
       column, random words compared with the recursion, and that the table version handles
       words of 300 letters that the plain recursion could never finish.
    3. did_you_mean() and osa_distance() (ready, but built on your table): the suggestions for
       the shop's names, the cut-off, and the swap that costs 1.
    4. lis_length_fast() (gap 3): random lists compared with the ready O(n²) table and with
       trying every subsequence, and a long list that the O(n²) table would be slow on.
    5. fewest_coins() (gap 4): the case where greedy fails, sums that cannot be paid, and random
       coins compared with trying every combination.
    6. If the library rapidfuzz happens to be installed (it is not one of the project's
       libraries), the edit distance is also compared with its Levenshtein distance; otherwise
       that test is skipped.

Words used below:
    pytest       the tool that finds the functions whose names start with test_ and runs them;
                 a test fails when one of its assert lines is false
    assert       "this must be true": assert 2 + 2 == 4 passes, assert 2 + 2 == 5 fails
    brute force  trying every possibility; slow but clearly right, so it is the reference
    seed         the starting number of a random number generator: the same seed gives the same
                 "random" words on every run, so a failure can be repeated
"""

import itertools
import random
from collections import deque

import pytest
import task

# --- Brute-force references -------------------------------------------------------------------------


def brute_force_distance(a: str, b: str) -> int:
    """The edit distance found the slow, obvious way: try every chain of one-letter changes.

    A breadth-first search: first every word one change away from a, then every word two
    changes away, and so on, until b appears. The first time b appears, the number of changes
    is the smallest possible. Only letters of a and b are used, and words never get longer
    than the longer of the two, because a shortest chain never needs anything else. Usable
    for words of up to about 5 letters.
    """
    letters = sorted(set(a + b))
    longest = max(len(a), len(b))
    seen, queue = {a}, deque([(a, 0)])
    while queue:
        word, steps = queue.popleft()
        if word == b:
            return steps
        neighbors = set()
        for k in range(len(word) + 1):
            if len(word) < longest:
                neighbors.update(word[:k] + c + word[k:] for c in letters)  # insert
            if k < len(word):
                neighbors.add(word[:k] + word[k + 1 :])  # delete
                neighbors.update(word[:k] + c + word[k + 1 :] for c in letters)  # replace
        for other in neighbors - seen:
            seen.add(other)
            queue.append((other, steps + 1))
    raise AssertionError("unreachable: b can always be reached")


def random_word(rng: random.Random, longest: int, letters: str = "abc") -> str:
    """A random word of 0 to `longest` letters from a small alphabet (so letters repeat often)."""
    return "".join(rng.choice(letters) for _ in range(rng.randint(0, longest)))


def brute_force_lis(values: list) -> int:
    """The longest increasing subsequence by trying every subsequence, longest first."""
    for size in range(len(values), 0, -1):
        for chosen in itertools.combinations(values, size):  # keeps the order of values
            if all(x < y for x, y in itertools.pairwise(chosen)):
                return size
    return 0


def brute_force_coins(coins: list[int], amount: int) -> int:
    """The fewest coins by trying 1 coin, then every combination of 2, of 3, ... (-1 if none)."""
    if amount == 0:
        return 0
    for count in range(1, amount // min(coins) + 1):
        for chosen in itertools.combinations_with_replacement(coins, count):
            if sum(chosen) == amount:
                return count
    return -1


# --- 1. The recursion (gap 1) -------------------------------------------------------------------


KNOWN_PAIRS = [
    ("", "", 0),
    ("", "abc", 3),  # three inserts
    ("abc", "", 3),  # three deletes
    ("same", "same", 0),
    ("reveneu", "revenue", 2),  # two letters swapped: two replacements
    ("kitten", "sitting", 3),  # k->s, e->i, insert g
    ("flaw", "lawn", 2),  # delete f, insert n
    ("oders", "orders", 1),
    ("lenght", "length", 2),
]


@pytest.mark.parametrize("memo", [False, True])
def test_recursive_known_pairs(memo):
    for a, b, expected in KNOWN_PAIRS:
        got = task.edit_distance_recursive(a, b, memo=memo)
        assert got == expected, (
            f"edit_distance_recursive({a!r}, {b!r}, memo={memo}) gave {got}, expected {expected}"
        )


def test_recursive_matches_brute_force_on_random_words():
    rng = random.Random(114)
    for _ in range(300):
        a, b = random_word(rng, 4), random_word(rng, 4)
        expected = brute_force_distance(a, b)
        assert task.edit_distance_recursive(a, b) == expected, (
            f"{a!r} -> {b!r} should be {expected}"
        )
        assert task.edit_distance_recursive(a, b, memo=True) == expected


def test_recursive_with_memo_handles_longer_words():
    # 40 + 40 letters: without memo this would take longer than the age of the universe.
    a = "order_purchase_timestamp_order_purchase_"
    b = "order_approved_at_review_order_approved_"
    assert task.edit_distance_recursive(a, b, memo=True) == 22


# --- 2. The table (gap 2) ------------------------------------------------------------------------


def test_table_for_reveneu_and_revenue():
    table = task.distance_table("reveneu", "revenue")
    assert len(table) == 8 and all(len(row) == 8 for row in table), (
        "8 rows of 8: one more than the letters"
    )
    assert table[0] == [0, 1, 2, 3, 4, 5, 6, 7], "row 0: the empty prefix of a needs j inserts"
    assert [row[0] for row in table] == [0, 1, 2, 3, 4, 5, 6, 7], "column 0: i deletes"
    assert [table[i][i] for i in range(6)] == [0, 0, 0, 0, 0, 0], (
        "'reven' is shared: zeros on the diagonal"
    )
    assert table[6][6] == 1 and table[6][7] == 1 and table[7][6] == 1
    assert table[7][7] == 2, "the answer is the bottom-right cell"


def test_table_rows_are_separate_lists():
    table = task.distance_table("ab", "abc")
    assert len({id(row) for row in table}) == len(table), "each row must be its own list"
    assert table == [[0, 1, 2, 3], [1, 0, 1, 2], [2, 1, 0, 1]]


def test_table_matches_recursion_on_random_words():
    assert task.edit_distance("kitten", "sitting") == 3
    rng = random.Random(7)
    for _ in range(500):
        a, b = random_word(rng, 7), random_word(rng, 7)
        assert task.edit_distance(a, b) == task.edit_distance_recursive(a, b, memo=True), (
            f"{a!r} -> {b!r}"
        )


def test_table_properties_on_random_words():
    rng = random.Random(11)
    for _ in range(300):
        a, b, c = (random_word(rng, 8, "abcd") for _ in range(3))
        d = task.edit_distance(a, b)
        assert d == task.edit_distance(b, a), "the same distance both ways"
        assert abs(len(a) - len(b)) <= d <= max(len(a), len(b)), (
            "between the length difference and the longer length"
        )
        assert task.edit_distance(a, c) <= d + task.edit_distance(b, c), (
            "never longer than a detour through c"
        )


def test_table_handles_long_words():
    rng = random.Random(300)
    a = "".join(rng.choice("abcdefgh") for _ in range(300))
    b = a[:100] + "x" + a[100:200] + a[201:]  # one letter inserted, one deleted
    assert task.edit_distance(a, b) == 2


# --- 3. Did you mean? and the swap (ready, built on your table) ----------------------------------


def test_did_you_mean_on_shop_names():
    names = task.shop_names()
    assert len(names) == 54, "9 tables and 45 different column names"
    assert task.did_you_mean("oders", names) == ["orders"]
    assert task.did_you_mean("custmer_state", names) == ["customer_state"]
    assert task.did_you_mean("product_name_length", names) == ["product_name_lenght"]
    assert task.did_you_mean("order_item", names)[0] == "order_items"
    assert task.did_you_mean("ORDERS ", names) == ["orders"], "capitals and spaces do not count"


def test_did_you_mean_refuses_far_names():
    names = task.shop_names()
    assert task.did_you_mean("reveneu", names) == [], (
        "revenue is not a column: nothing is close enough"
    )
    assert task.did_you_mean("xy", names) == [], "a word of 2 letters may be 1 change away at most"
    assert task.max_typos("oders") == 2 and task.max_typos("order_purchse_timestamp") == 3


def test_osa_counts_a_swap_as_one():
    assert task.osa_distance("reveneu", "revenue") == 1
    assert task.osa_distance("lenght", "length") == 1
    assert task.osa_distance("ca", "abc") == 3, "OSA may not edit the swapped letters again"
    rng = random.Random(5)
    for _ in range(200):
        a, b = random_word(rng, 6), random_word(rng, 6)
        assert task.osa_distance(a, b) <= task.edit_distance(a, b), "a swap can only help"


# --- 4. The longest increasing subsequence (gap 3) -----------------------------------------------


def test_lis_known_lists():
    assert task.lis_length_fast([]) == 0
    assert task.lis_length_fast([5]) == 1
    assert task.lis_length_fast([10, 9, 2, 5, 3, 7, 101, 18]) == 4  # 2, 3, 7, 18
    assert task.lis_length_fast([7, 7, 7, 7]) == 1, "strictly increasing: equal values do not count"
    assert task.lis_length_fast([1, 2, 3, 4]) == 4
    assert task.lis_length_fast([4, 3, 2, 1]) == 1
    assert task.lis_length_fast(task.ORDERS_PER_MONTH) == 11


def test_lis_matches_quadratic_and_brute_force():
    rng = random.Random(42)
    for _ in range(1_000):
        values = [rng.randint(0, 6) for _ in range(rng.randint(0, 9))]
        expected = brute_force_lis(values)
        assert task.lis_length_quadratic(values) == expected
        assert task.lis_length_fast(values) == expected, (
            f"lis_length_fast({values}) should be {expected}"
        )
        assert len(task.lis_one_example(values)) == expected


def test_lis_fast_on_a_long_list():
    rng = random.Random(1)
    values = [rng.random() for _ in range(200_000)]  # the O(n²) table would need 20 billion steps
    assert 800 < task.lis_length_fast(values) < 1_000  # about 2 * sqrt(n) for random values


# --- 5. The fewest coins (gap 4) -----------------------------------------------------------------


def test_coins_where_greedy_fails():
    assert task.coins_greedy([1, 3, 4], 6) == [4, 1, 1], "greedy takes the 4 first: 3 coins"
    assert task.fewest_coins([1, 3, 4], 6) == 2, "3 + 3"
    assert task.fewest_coins([1, 10, 25], 30) == 3, "10 + 10 + 10, not 25 + 1 + 1 + 1 + 1 + 1"


def test_coins_edges():
    assert task.fewest_coins([1, 2, 5], 0) == 0, "the sum 0 needs no coin"
    assert task.fewest_coins([2, 4], 3) == -1, "an odd sum from even coins is impossible"
    assert task.fewest_coins([7], 14) == 2
    assert isinstance(task.fewest_coins([1, 3, 4], 6), int), "return a whole number, not a float"
    assert (
        task.fewest_coins([1, 5, 10, 25, 50, 100], 9_999) == 99 + 8
    )  # 99 x 100, 50, 25, 10, 10, 1, 1, 1, 1


def test_coins_match_brute_force():
    rng = random.Random(43)
    for _ in range(300):
        coins = sorted(rng.sample(range(1, 9), rng.randint(1, 3)))
        amount = rng.randint(0, 20)
        expected = brute_force_coins(coins, amount)
        assert task.fewest_coins(coins, amount) == expected, (
            f"coins {coins}, sum {amount}: {expected}"
        )


# --- 6. A library, only if it is installed ------------------------------------------------------


def test_matches_rapidfuzz_if_installed():
    rapidfuzz = pytest.importorskip(
        "rapidfuzz", reason="rapidfuzz is not installed; the brute force is the reference"
    )
    rng = random.Random(99)
    for _ in range(1_000):
        a, b = random_word(rng, 12, "abcde"), random_word(rng, 12, "abcde")
        assert task.edit_distance(a, b) == rapidfuzz.distance.Levenshtein.distance(a, b)
