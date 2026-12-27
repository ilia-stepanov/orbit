"""Drill: did you mean? Edit distance. Fill the four gaps marked "# YOUR CODE".

Check your lines (from the project folder, ~/orbit):

    uv run pytest gym/114-drill-did-you-mean-edit-distance

Then run the whole file, to see the table for "reveneu" and "revenue", the suggestions for
names of the shop typed wrong, and the two relatives (the longest rising list, the fewest coins):

    uv run python gym/114-drill-did-you-mean-edit-distance/task.py

What the file does:
    1. edit_distance_recursive(): the edit distance written as a function that calls itself
       (gap 1). With memo=True, the same function remembers every answer it has computed, so
       that it never computes one twice.
    2. distance_table(): the same answers, filled into a table row by row, with no recursion
       at all (gap 2). edit_distance(), format_table() and edit_steps() read the table (ready).
       osa_distance() is the variant in which swapping two neighboring letters costs 1 (ready).
    3. did_you_mean(): the names of the shop's tables and columns closest to a word typed
       wrong, with a cut-off that refuses names that are too far (ready, built on your table).
    4. The longest increasing subsequence: the O(n²) table (ready) and the O(n log n) version
       that keeps a sorted list and uses bisect (gap 3).
    5. The fewest coins for a sum: the greedy way (ready, and sometimes wrong) and the table
       (gap 4).
    6. main() runs everything on the cases of the page.

Words used below:
    edit distance   the smallest number of one-letter changes (insert a letter, delete a
                    letter, replace a letter by another) that turn one word into another.
                    "reveneu" -> "revenue" needs 2. Also called the Levenshtein distance
    prefix          the first letters of a word: the prefixes of "rev" are "", "r", "re", "rev"
    subproblem      a smaller question of the same kind, whose answer helps answer the big one:
                    the distance between two prefixes
    recursion       a function that calls itself on a smaller input
    memoization     remembering the answer of every call in a dictionary (the "memo"), so that
                    the same call is never computed twice
    table           here a list of lists: table[i][j] is the answer for the first i letters of
                    a and the first j letters of b
    dynamic         solving a big problem from the stored answers of its subproblems, each
    programming     computed once
    subsequence     some items of a list, kept in their order, with gaps allowed: [1, 5, 9] is a
                    subsequence of [1, 4, 5, 2, 9]
"""

import bisect
import functools
import math

from orbit.data.shop_db import SHOP_TABLES  # the shop's nine tables, with their column names

# --- 1. Edit distance as a function that calls itself ----------------------------------------------


def edit_distance_recursive(a: str, b: str, memo: bool = False) -> int:
    """The edit distance between a and b, computed by recursion.

    In:  two words a and b; memo=True to remember every answer (memoization).
    Out: the smallest number of inserts, deletes and replacements of one letter that turn a
         into b. edit_distance_recursive("reveneu", "revenue") == 2.
    Without memo the work grows exponentially with the length: fine for words of 6 letters,
    hopeless for 15. With memo it is (len(a) + 1) * (len(b) + 1) calls at most.
    """

    def d(i: int, j: int) -> int:
        """The distance between the first i letters of a and the first j letters of b."""
        # YOUR CODE (gap 1, about 5 lines). The smallest cases first:
        #   if i == 0, a's prefix is empty: j inserts make b's prefix, so the answer is j.
        #   if j == 0, b's prefix is empty: i deletes, so the answer is i.
        # Otherwise look at the LAST letters, a[i - 1] and b[j - 1]. The answer is the
        # smallest of three:
        #   d(i - 1, j) + 1         delete a's last letter
        #   d(i, j - 1) + 1         insert b's last letter at the end
        #   d(i - 1, j - 1) + cost  keep the last letter (cost 0 if a[i - 1] == b[j - 1])
        #                           or replace it by b's (cost 1)
        return 0

    if memo:
        # functools.cache wraps d in a dictionary of answers: (i, j) -> distance. The calls
        # inside d look up the name d when they run, so they go through the cache too.
        # It is the same as writing @functools.cache above def d.
        d = functools.cache(d)
    return d(len(a), len(b))


# --- 2. The same answers, as a table filled row by row ---------------------------------------------


def distance_table(a: str, b: str) -> list[list[int]]:
    """The whole table of the edit distance between a and b (the Wagner-Fischer algorithm).

    In:  two words a (the rows) and b (the columns).
    Out: a list of len(a) + 1 rows, each of len(b) + 1 numbers. table[i][j] is the distance
         between the first i letters of a and the first j letters of b, so the answer for the
         whole words is the bottom-right number, table[len(a)][len(b)].
    Time O(len(a) * len(b)): one cell after another, each from three cells already filled.
    """
    rows, cols = len(a) + 1, len(b) + 1
    # A new list for each row. NOT [[0] * cols] * rows: that repeats ONE row, and writing a
    # cell would change it in every row ('Python traps that interviewers love').
    table = [[0] * cols for _ in range(rows)]
    # YOUR CODE (gap 2, about 8 lines).
    #   Row 0 and column 0 are the empty prefixes: table[0][j] = j (j inserts) and
    #   table[i][0] = i (i deletes).
    #   Then for i from 1 to len(a), and inside it j from 1 to len(b), fill table[i][j] with
    #   the same three choices as gap 1, read from cells already filled:
    #   above + 1 (delete), left + 1 (insert), diagonal + cost (keep or replace).
    return table


def edit_distance(a: str, b: str) -> int:
    """The edit distance: the bottom-right cell of the table. (Ready.)"""
    return distance_table(a, b)[len(a)][len(b)]


def format_table(a: str, b: str) -> str:
    """The table as text, with the letters of b on top and the letters of a on the left. (Ready.)

    The first row and column stand for the empty prefix, so they have no letter.
    """
    table = distance_table(a, b)
    lines = ["      " + "".join(f"{letter:>3}" for letter in " " + b)]
    for i, row in enumerate(table):
        letter = " " if i == 0 else a[i - 1]
        lines.append(f"   {letter:>3}" + "".join(f"{value:>3}" for value in row))
    return "\n".join(lines)


def edit_steps(a: str, b: str) -> list[str]:
    """One shortest list of changes from a to b, read backwards from the table. (Ready.)

    Start at the bottom-right cell and ask which of the three choices produced its number:
    the diagonal (keep or replace), the cell above (delete), the cell on the left (insert).
    Step there, and repeat until the top-left cell. Several lists can be equally short; this
    one prefers the diagonal.
    """
    table = distance_table(a, b)
    i, j, steps = len(a), len(b), []
    while i > 0 or j > 0:
        if i > 0 and j > 0:
            cost = 0 if a[i - 1] == b[j - 1] else 1
            if table[i][j] == table[i - 1][j - 1] + cost:
                steps.append(
                    f"keep {a[i - 1]}" if cost == 0 else f"replace {a[i - 1]} by {b[j - 1]}"
                )
                i, j = i - 1, j - 1
                continue
        if i > 0 and table[i][j] == table[i - 1][j] + 1:
            steps.append(f"delete {a[i - 1]}")
            i -= 1
        else:
            steps.append(f"insert {b[j - 1]}")
            j -= 1
    return steps[::-1]  # we walked from the end to the start; turn the list around


def osa_distance(a: str, b: str) -> int:
    """Edit distance in which swapping two neighboring letters also costs 1. (Ready.)

    This is the "optimal string alignment" distance, the usual way to add Damerau's swap to
    the table: one more choice per cell, two rows and two columns back. "reveneu" ->
    "revenue" costs 1 here (swap "eu"), and 2 for the plain edit distance. It may not edit
    the same letters twice, so osa_distance("ca", "abc") is 3, while the full Damerau-
    Levenshtein distance is 2 (swap to "ac", then insert "b").
    """
    table = [[0] * (len(b) + 1) for _ in range(len(a) + 1)]
    for i in range(len(a) + 1):
        table[i][0] = i
    for j in range(len(b) + 1):
        table[0][j] = j
    for i in range(1, len(a) + 1):
        for j in range(1, len(b) + 1):
            cost = 0 if a[i - 1] == b[j - 1] else 1
            table[i][j] = min(table[i - 1][j] + 1, table[i][j - 1] + 1, table[i - 1][j - 1] + cost)
            if i > 1 and j > 1 and a[i - 1] == b[j - 2] and a[i - 2] == b[j - 1]:
                table[i][j] = min(table[i][j], table[i - 2][j - 2] + 1)  # swap the two letters
    return table[len(a)][len(b)]


# --- 3. Did you mean? -------------------------------------------------------------------------------


def shop_names() -> list[str]:
    """The names a user may type: the 9 tables and their columns, each name once. (Ready.)

    They come from SHOP_TABLES in src/orbit/data/shop_db.py, the list from which the loader
    creates the tables, so they are exactly the names in the database.
    """
    names = {table.name for table in SHOP_TABLES}
    names |= {column for table in SHOP_TABLES for column in table.column_names}
    return sorted(names)


def max_typos(word: str) -> int:
    """The cut-off: how many changes a suggestion may need at most. (Ready.)

    The rule of PostgreSQL's own hint "Perhaps you meant to reference the column ...": at
    most 3 changes, and at most half the length of the typed word (rounded down). A word of
    4 letters may be 2 changes away from a suggestion; a word of 2 letters only 1.
    """
    return min(3, len(word) // 2)


def nearest_names(word: str, names: list[str], k: int = 3) -> list[tuple[int, str]]:
    """The k names closest to word, as (distance, name), with no cut-off. (Ready.)"""
    word = word.strip().lower()  # names in the shop are in small letters
    return sorted((edit_distance(word, name), name) for name in names)[:k]


def did_you_mean(word: str, names: list[str], limit: int = 3) -> list[str]:
    """Up to `limit` names close enough to word, the closest first. (Ready.)

    In:  the word as the user (or the model) typed it, and the names that exist.
    Out: the names whose edit distance is at most max_typos(word), sorted by distance and
         then alphabetically. A name that exists comes back alone. An empty list means
         "nothing is close: do not guess".
    """
    word = word.strip().lower()  # names in the shop are in small letters
    if word in names:
        return [word]  # not a typo: the name exists
    cutoff = max_typos(word)
    return [name for distance, name in nearest_names(word, names, k=limit) if distance <= cutoff]


# --- 4. The longest increasing subsequence -----------------------------------------------------------


def lis_length_quadratic(values: list) -> int:
    """The length of the longest strictly increasing subsequence, with an O(n²) table. (Ready.)

    best[i] is the length of the longest increasing subsequence that ENDS at values[i]: either
    values[i] alone (1), or values[i] added after a longer one that ends at a smaller value
    before it. The answer is the largest best[i].
    """
    best = [1] * len(values)
    for i in range(len(values)):
        for j in range(i):
            if values[j] < values[i] and best[j] + 1 > best[i]:
                best[i] = best[j] + 1
    return max(best, default=0)


def lis_one_example(values: list) -> list:
    """One longest increasing subsequence itself, not only its length. (Ready.)

    The same O(n²) table, plus came_from[i]: the position before i in the best subsequence
    that ends at i. Walk back from the end of the best one.
    """
    if not values:
        return []
    best, came_from = [1] * len(values), [-1] * len(values)
    for i in range(len(values)):
        for j in range(i):
            if values[j] < values[i] and best[j] + 1 > best[i]:
                best[i], came_from[i] = best[j] + 1, j
    i = max(range(len(values)), key=best.__getitem__)  # where the longest one ends
    found = []
    while i != -1:
        found.append(values[i])
        i = came_from[i]
    return found[::-1]


def lower_bound(values: list, target) -> int:
    """The first position whose value is >= target, or len(values). (Ready.)

    The lower_bound of 'Drill: binary search without mistakes'. Here it is Python's own
    bisect.bisect_left(), the same binary search written in C. O(log n).
    """
    return bisect.bisect_left(values, target)


def lis_length_fast(values: list) -> int:
    """The same length in O(n log n), with a sorted list and binary search.

    tails[k] is the smallest value that can END an increasing subsequence of length k + 1
    among the values seen so far. tails is always sorted, so binary search works on it.
    """
    tails: list = []
    # YOUR CODE (gap 3, about 6 lines). For each value v of values, in order:
    #   i = lower_bound(tails, v): the first tail that is >= v. Every tail before position i
    #   is smaller than v, so v can come after it.
    #   If i == len(tails), v is bigger than every tail: it makes a subsequence one longer
    #   than any so far, so append v to tails.
    #   Otherwise v is a smaller end than tails[i] for a subsequence of length i + 1:
    #   replace tails[i] by v.
    # The answer: the number of tails is the length of the longest subsequence.
    return len(tails)


# --- 5. The fewest coins for a sum ------------------------------------------------------------------


def coins_greedy(coins: list[int], amount: int) -> list[int] | None:
    """Pay `amount` by always taking the biggest coin that still fits. (Ready.)

    Out: the coins used, or None if it gets stuck. Fast, and right for coins such as the
    Brazilian 5, 10, 25, 50 and 100 centavos, but WRONG for coins 1, 3 and 4 and the sum 6:
    it pays 4 + 1 + 1 (3 coins), while 3 + 3 needs 2.
    """
    used = []
    for coin in sorted(coins, reverse=True):
        while amount >= coin:
            amount -= coin
            used.append(coin)
    return used if amount == 0 else None


def fewest_coins(coins: list[int], amount: int) -> int:
    """The smallest number of coins that add up to amount (any coin as often as you like).

    In:  the coin values (whole numbers above 0) and the amount (a whole number, 0 or more).
    Out: the number of coins, or -1 if the amount cannot be paid (coins 2 and 4 cannot pay 3).
    best[s] is the fewest coins for the sum s: the last coin is some c, and before it the
    sum s - c was paid the best way. Time O(amount * number of coins).
    """
    # best[0] = 0: the sum 0 needs no coin. Every other sum starts as "not possible yet":
    # math.inf ("infinity") is a number bigger than every other number.
    best = [0] + [math.inf] * amount
    # YOUR CODE (gap 4, about 4 lines).
    #   For s from 1 to amount, and for every coin c that is not bigger than s: paying s
    #   with c as the last coin costs best[s - c] + 1 coins. Keep the smallest:
    #       best[s] = min(best[s], best[s - c] + 1)
    # Still "infinity": no mix of coins makes this sum.
    return -1 if best[amount] == math.inf else int(best[amount])


# --- 6. Everything on the cases of the page -------------------------------------------------------

# Orders per month in the shop, from January 2017 to August 2018 (the months with full data).
# Counted with this query on the database `orbit`, in a read-only transaction:
#   SELECT to_char(date_trunc('month', order_purchase_timestamp), 'YYYY-MM'), count(*)
#   FROM orders GROUP BY 1 ORDER BY 1;
MONTHS = [f"2017-{m:02d}" for m in range(1, 13)] + [f"2018-{m:02d}" for m in range(1, 9)]
ORDERS_PER_MONTH = [800, 1780, 2682, 2404, 3700, 3245, 4026, 4331, 4285, 4631, 7544, 5673]
ORDERS_PER_MONTH += [7269, 6728, 7211, 6939, 6873, 6167, 6292, 6512]

# Names typed wrong, as a person or a model might type them.
TYPOS = [
    "oders",
    "order_item",
    "custmer_state",
    "order_purchse_timestamp",
    "prodcut_category_name",
    "product_name_length",
    "payment_vaule",
    "selers",
    "reveneu",
]


def main() -> None:
    print('The table for "reveneu" (rows) and "revenue" (columns):')
    print(format_table("reveneu", "revenue"))
    print("  steps:", ", ".join(edit_steps("reveneu", "revenue")))
    for a, b in [
        ("reveneu", "revenue"),
        ("kitten", "sitting"),
        ("ca", "abc"),
        ("lenght", "length"),
    ]:
        print(
            f"  {a!r:>10} -> {b!r:<10} recursion {edit_distance_recursive(a, b)}, "
            f"memo {edit_distance_recursive(a, b, memo=True)}, table {edit_distance(a, b)}, "
            f"with swaps (OSA) {osa_distance(a, b)}"
        )

    names = shop_names()
    print(f"\nDid you mean? Over the {len(names)} names of the shop's tables and columns")
    for word in TYPOS:
        nearest = ", ".join(f"{name} ({distance})" for distance, name in nearest_names(word, names))
        print(
            f"  {word!r:26} cut-off {max_typos(word)}: {did_you_mean(word, names) or 'nothing close'}"
        )
        print(f"  {'':26} nearest: {nearest}")

    print("\nThe longest increasing subsequence of the orders per month, 2017-01 to 2018-08")
    print(
        f"  O(n²) table: {lis_length_quadratic(ORDERS_PER_MONTH)}, with bisect: {lis_length_fast(ORDERS_PER_MONTH)}"
    )
    chain = lis_one_example(ORDERS_PER_MONTH)
    print(
        "  one of them:", ", ".join(f"{MONTHS[ORDERS_PER_MONTH.index(v)]} ({v:,})" for v in chain)
    )

    print("\nThe fewest coins")
    for coins, amount in [
        ([1, 3, 4], 6),
        ([1, 10, 25], 30),
        ([5, 10, 25, 50, 100], 185),
        ([2, 4], 3),
    ]:
        print(
            f"  coins {coins}, sum {amount}: greedy {coins_greedy(coins, amount)}, fewest {fewest_coins(coins, amount)}"
        )


if __name__ == "__main__":
    main()
