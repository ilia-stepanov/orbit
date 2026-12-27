"""Time the three ways to compute the edit distance, and the relatives, on this server.

Run (from the project folder, ~/orbit):

    uv run python labs/114-drill-did-you-mean-edit-distance/time_edit_distance.py

It takes about half a minute, needs no graphics card, and changes nothing. It does not use your
task.py from gym/: it has its own finished functions, so it works before you fill your gaps.
Part 6 reads the database `orbit` in a READ ONLY transaction (it cannot change anything); if the
database is not running, that part is skipped.

What the script does:
    1. Plain recursion: counts the calls and times the edit distance of two words of n letters,
       n = 1 to 10. The number of calls does not depend on the letters, only on n.
    2. Recursion with memo and the table: the same distance for words of 10 to 800 letters,
       with the number of cells computed, and the time (the median of several runs). It also
       finds how long the words can be before the recursion with memo hits Python's limit on
       nested calls (1,000 by default), which the table never hits.
    3. Did you mean?: the time of one search over the 54 names of the shop, and our suggestions
       next to those of difflib.get_close_matches, the "did you mean" of Python's standard
       library (it scores by matching blocks of letters, not by edit distance).
    4. The longest increasing subsequence: the O(n²) table against bisect, on 1,000 to 4,000
       random numbers.
    5. The fewest coins: on which sums greedy (the biggest coin first) is wrong, for three sets
       of coins, checked against the table for every sum up to a limit.
    6. The database: checks that the names in the database are the names in SHOP_TABLES, and
       prints the hint that PostgreSQL itself gives for the same names typed wrong.

Words used below:
    median        the middle value after sorting: of 3, 9 and 4 ms it is 4 ms, so one slow run,
                  caused by another program on the server, does not move it
    µs, ms        microsecond (a millionth of a second), millisecond (a thousandth)
    memo          a dictionary of answers already computed: (i, j) -> distance
    cell          one answer of the table: the distance between two prefixes
    recursion     a function that calls itself; every call that has not returned yet waits on
                  a stack, and Python stops with RecursionError when the stack gets too deep
"""

import bisect
import difflib
import math
import random
import statistics
import sys
import time

import psycopg

from orbit.data.shop_db import SHOP_TABLES, connect

RNG = random.Random(114)  # a fixed seed: the same random words on every run


def random_word(n: int) -> str:
    """n random small letters."""
    return "".join(RNG.choice("abcdefghijklmnopqrstuvwxyz") for _ in range(n))


def median_time(function, runs: int) -> float:
    """Run function() `runs` times and return the median time of one run, in seconds."""
    times = []
    for _ in range(runs):
        start = time.perf_counter()
        function()
        times.append(time.perf_counter() - start)
    return statistics.median(times)


# --- The three versions, each counting its work -----------------------------------------------


def distance_plain(a: str, b: str) -> tuple[int, int]:
    """Plain recursion. Returns (distance, number of calls)."""
    calls = 0

    def d(i: int, j: int) -> int:
        nonlocal calls
        calls += 1
        if i == 0:
            return j
        if j == 0:
            return i
        cost = 0 if a[i - 1] == b[j - 1] else 1
        return min(d(i - 1, j) + 1, d(i, j - 1) + 1, d(i - 1, j - 1) + cost)

    return d(len(a), len(b)), calls


def distance_memo(a: str, b: str) -> tuple[int, int]:
    """Recursion with a memo (a dictionary of answers). Returns (distance, cells computed)."""
    memo: dict[tuple[int, int], int] = {}

    def d(i: int, j: int) -> int:
        if (i, j) in memo:  # computed before: answer from the dictionary
            return memo[(i, j)]
        if i == 0:
            result = j
        elif j == 0:
            result = i
        else:
            cost = 0 if a[i - 1] == b[j - 1] else 1
            result = min(d(i - 1, j) + 1, d(i, j - 1) + 1, d(i - 1, j - 1) + cost)
        memo[(i, j)] = result
        return result

    return d(len(a), len(b)), len(memo)


def distance_table(a: str, b: str) -> tuple[int, int]:
    """The table, filled row by row; only two rows are kept. Returns (distance, cells filled)."""
    previous = list(range(len(b) + 1))  # row 0: j inserts
    for i in range(1, len(a) + 1):
        current = [i] + [0] * len(b)  # column 0: i deletes
        for j in range(1, len(b) + 1):
            cost = 0 if a[i - 1] == b[j - 1] else 1
            current[j] = min(previous[j] + 1, current[j - 1] + 1, previous[j - 1] + cost)
        previous = current
    return previous[len(b)], (len(a) + 1) * (len(b) + 1)


def edit_distance(a: str, b: str) -> int:
    """The edit distance (the table version)."""
    return distance_table(a, b)[0]


# --- 1 and 2. Recursion, memo, table ----------------------------------------------------------


def part_1_plain_recursion() -> None:
    print("1. Plain recursion: two random words of n letters (median of 3 runs)")
    previous_calls = None
    for n in range(1, 11):
        a, b = random_word(n), random_word(n)
        calls = distance_plain(a, b)[1]  # the number of calls; the distance is not needed
        seconds = median_time(lambda a=a, b=b: distance_plain(a, b), runs=3)
        growth = f"x{calls / previous_calls:.2f}" if previous_calls else ""
        print(
            f"   n = {n:2}: {calls:>12,} calls {growth:>6}   {seconds * 1000:10.2f} ms   (table: {(n + 1) ** 2:3} cells)"
        )
        previous_calls = calls


def part_2_memo_and_table() -> None:
    print("2. Recursion with memo against the table (median of 5 runs)")
    for n in [10, 100, 200, 400]:
        a, b = random_word(n), random_word(n)
        d_memo, cells_memo = distance_memo(a, b)
        d_table, cells_table = distance_table(a, b)
        assert d_memo == d_table
        t_memo = median_time(lambda a=a, b=b: distance_memo(a, b), runs=5)
        t_table = median_time(lambda a=a, b=b: distance_table(a, b), runs=5)
        print(
            f"   n = {n:3}: memo {cells_memo:>7,} cells {t_memo * 1000:8.2f} ms   "
            f"table {cells_table:>7,} cells {t_table * 1000:8.2f} ms   distance {d_table}"
        )
    a, b = random_word(800), random_word(800)
    t_table = median_time(lambda: distance_table(a, b), runs=5)
    print(f"   n = 800: table {t_table * 1000:.1f} ms (four times the cells of n = 400)")
    # How long can the words be before the memo version runs out of nested calls?
    limit = sys.getrecursionlimit()
    longest_ok = 0
    for n in range(100, 1_001, 50):
        try:
            distance_memo(random_word(n), random_word(n))
            longest_ok = n
        except RecursionError:
            print(
                f"   memo with Python's limit of {limit} nested calls: works for {longest_ok} letters, RecursionError at {n}"
            )
            break
    print(
        f"   the table on 2,000 letters: distance {edit_distance(random_word(2_000), random_word(2_000))}, no recursion"
    )


# --- 3. Did you mean? -----------------------------------------------------------------------------


def shop_names() -> list[str]:
    """The 9 table names and the different column names of the shop."""
    names = {table.name for table in SHOP_TABLES}
    names |= {column for table in SHOP_TABLES for column in table.column_names}
    return sorted(names)


def did_you_mean(word: str, names: list[str], limit: int = 3) -> list[str]:
    """Names within min(3, len(word) // 2) changes, the closest first (the rule of task.py)."""
    word = word.strip().lower()
    if word in names:
        return [word]
    cutoff = min(3, len(word) // 2)
    scored = sorted((edit_distance(word, name), name) for name in names)
    return [name for distance, name in scored[:limit] if distance <= cutoff]


TYPOS = [
    ("oders", None),
    ("order_item", None),
    ("selers", None),
    ("custmer_state", "customers"),
    ("order_purchse_timestamp", "orders"),
    ("prodcut_category_name", "products"),
    ("product_name_length", "products"),
    ("payment_vaule", "order_payments"),
    ("reveneu", "order_items"),
]  # (the word typed, the table it is a column of; None for a table name)


def part_3_did_you_mean() -> list[str]:
    names = shop_names()
    seconds = median_time(lambda: did_you_mean("order_purchse_timestamp", names), runs=21)
    print(
        f"3. Did you mean? Over {len(names)} names: one search took {seconds * 1000:.2f} ms (median of 21 runs)"
    )
    print(
        f"   {'typed':26} {'ours (edit distance)':40} difflib.get_close_matches (n=3, cutoff=0.6)"
    )
    for word, _ in TYPOS:
        ours = ", ".join(did_you_mean(word, names)) or "nothing close"
        theirs = ", ".join(difflib.get_close_matches(word, names)) or "nothing close"
        print(f"   {word:26} {ours:40} {theirs}")
    return names


# --- 4. The longest increasing subsequence --------------------------------------------------


def lis_quadratic(values: list) -> int:
    best = [1] * len(values)
    for i in range(len(values)):
        for j in range(i):
            if values[j] < values[i] and best[j] + 1 > best[i]:
                best[i] = best[j] + 1
    return max(best, default=0)


def lis_fast(values: list) -> int:
    tails: list = []
    for v in values:
        i = bisect.bisect_left(tails, v)
        if i == len(tails):
            tails.append(v)
        else:
            tails[i] = v
    return len(tails)


def part_4_lis() -> None:
    print("4. Longest increasing subsequence of n random numbers (median of 3 runs)")
    for n in [1_000, 2_000, 4_000]:
        values = [RNG.random() for _ in range(n)]
        assert lis_quadratic(values) == lis_fast(values)
        t_slow = median_time(lambda v=values: lis_quadratic(v), runs=3)
        t_fast = median_time(lambda v=values: lis_fast(v), runs=3)
        print(
            f"   n = {n:5,}: length {lis_fast(values):3}   O(n²) table {t_slow * 1000:8.1f} ms   bisect {t_fast * 1000:6.2f} ms"
        )
    values = [RNG.random() for _ in range(1_000_000)]
    t_fast = median_time(lambda: lis_fast(values), runs=3)
    print(
        f"   n = 1,000,000: length {lis_fast(values):,}, bisect {t_fast * 1000:.0f} ms; 2 x sqrt(n) = {2 * math.sqrt(1_000_000):,.0f}"
    )


# --- 5. The fewest coins --------------------------------------------------------------------


def coins_greedy(coins: list[int], amount: int) -> int:
    count = 0
    for coin in sorted(coins, reverse=True):
        count += amount // coin
        amount %= coin
    return count if amount == 0 else -1


def fewest_coins_all(coins: list[int], limit: int) -> list[float]:
    """best[s] for every sum s from 0 to limit (math.inf when s cannot be paid)."""
    best = [0] + [math.inf] * limit
    for s in range(1, limit + 1):
        for c in coins:
            if c <= s and best[s - c] + 1 < best[s]:
                best[s] = best[s - c] + 1
    return best


def part_5_coins() -> None:
    print("5. Greedy against the table, for every sum from 1 to the limit")
    for coins, limit, step in [
        ([1, 3, 4], 100, 1),
        ([1, 10, 25], 100, 1),
        ([5, 10, 25, 50, 100], 10_000, 5),
    ]:
        best = fewest_coins_all(coins, limit)
        sums = range(step, limit + 1, step)
        wrong = [s for s in sums if coins_greedy(coins, s) != best[s]]
        first = (
            f"first at {wrong[0]}: greedy {coins_greedy(coins, wrong[0])} coins, table {best[wrong[0]]}"
            if wrong
            else ""
        )
        print(
            f"   coins {coins!s:22} sums up to {limit:6,}: greedy wrong on {len(wrong):3} of {len(sums):,}  {first}"
        )
    seconds = median_time(lambda: fewest_coins_all([5, 10, 25, 50, 100], 10_000), runs=5)
    print(
        f"   the table for every sum up to 10,000 with 5 coins: {seconds * 1000:.1f} ms (median of 5 runs)"
    )


# --- 6. The database ----------------------------------------------------------------------


def part_6_database(names: list[str]) -> None:
    print("6. The database `orbit` (read-only transaction)")
    try:
        conn = connect()
    except (psycopg.OperationalError, SystemExit) as error:  # no database running, or no .env
        print(f"   skipped: {type(error).__name__}: {error}")
        return
    with conn:
        conn.read_only = True  # every transaction of this connection is READ ONLY
        rows = conn.execute(
            "SELECT table_name, column_name FROM information_schema.columns "
            "WHERE table_schema = 'public' AND table_name = ANY(%s)",
            ([table.name for table in SHOP_TABLES],),
        ).fetchall()
        conn.rollback()
        in_database = sorted({t for t, _ in rows} | {c for _, c in rows})
        print(
            f"   {len(rows)} columns in {len({t for t, _ in rows})} tables; same names as SHOP_TABLES: {in_database == names}"
        )
        for word, table in TYPOS:
            sql = f"SELECT {word} FROM {table}" if table else f"SELECT * FROM {word}"
            try:
                with conn.transaction():
                    conn.execute(sql)
                print(f"   {sql:48} ran without an error")
            except psycopg.Error as error:
                hint = error.diag.message_hint or "(no hint)"
                print(f"   {sql:48} {hint}")


def main() -> None:
    print(f"Python {sys.version.split()[0]}\n")
    part_1_plain_recursion()
    part_2_memo_and_table()
    names = part_3_did_you_mean()
    part_4_lis()
    part_5_coins()
    part_6_database(names)


if __name__ == "__main__":
    main()
