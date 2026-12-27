"""Intervals and stacks on the shop's real orders, and how fast each way is.

Run (from the project folder, ~/orbit):

    uv run python labs/139-drill-intervals-and-stacks-in-python/time_intervals_and_stacks.py

It takes about a minute, needs no graphics card, and changes nothing: it opens the shop's
database (PostgreSQL) in a READ ONLY transaction, so it cannot write even by mistake. Without
the database, it skips parts 1 and 5 and runs the rest on made-up data. It does not use your
task.py from gym/: it has its own finished functions, so it works before you fill your gaps.

What the script does:
    1. Reads every delivered order as an interval, from the moment it was bought to the moment
       it was delivered (96,476 orders). With a sweep line it finds the largest number of
       orders "on the way" at the same moment, and checks the answer with the same sweep
       written in SQL. It merges the intervals to find the stretches when no order was on the
       way. Then it times the sweep against the slow way (for every order, count the orders
       open when it was bought) on the first 1,000, 2,000 and 4,000 orders.
    2. Times merge_intervals on 1,000,000 random intervals, and sorting alone, to show which
       part costs what.
    3. Times the stack check of brackets against the slow "delete every () [] {} until nothing
       changes" on deeply nested texts of 4,000, 8,000 and 16,000 characters, and the stack
       alone on a text of 1,000,000 characters.
    4. Times days_until_bigger with a stack against two loops, on a list that only goes down
       (the worst case of the two loops) and on random values (their usual case).
    5. Real days: the shop's revenue per day, and for each day how many days until a day with
       more revenue (the stack of part 4); and the runs of days without any order (the
       "missing ranges" of a sequence).

Words used below:
    interval      a stretch of time with a start and an end
    half-open     [start, end): the start belongs to it, the end does not. An order delivered at
                  10:00 is no longer on the way at 10:00.
    sweep line    walk once through all starts (+1) and ends (-1) in time order, adding them up:
                  the running sum is how many intervals are open
    median        the middle value after sorting: of 3, 9 and 4 ms it is 4 ms, so one slow run,
                  caused by another program on the server, does not move it
    exponent k    how the time grows with the size: twice the size, 2**k times the time
                  (k = 1 linear, k = 2 quadratic), from 'How fast is your code?'
    µs, ms        microsecond (a millionth of a second), millisecond (a thousandth)
"""

import itertools
import math
import random
import statistics
import time
from datetime import date

# --- The finished functions (the same as the solutions of the drill) -------------------------------


def merge_intervals(intervals):
    """Closed intervals in any order -> the fewest intervals covering the same points, sorted."""
    merged = []
    for start, end in sorted(intervals):
        if merged and start <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(merged[-1][1], end))
        else:
            merged.append((start, end))
    return merged


def peak_open(intervals):
    """Half-open intervals -> (the most open at once, the first moment it is reached)."""
    events = []
    for start, end in intervals:
        events.append((start, +1))
        events.append((end, -1))
    events.sort()  # at the same moment, -1 sorts before +1: an end is counted first
    busy = peak = 0
    peak_at = None
    for moment, change in events:
        busy += change
        if busy > peak:
            peak, peak_at = busy, moment
    return peak, peak_at


def peak_open_slow(intervals):
    """The same answer the slow way: for each start, count the intervals open at that moment.

    The peak is always reached at some start (the count only grows at a start), so trying every
    start is enough. n starts times n intervals: O(n^2).
    """
    return max((sum(s <= t < e for s, e in intervals) for t, _ in intervals), default=0)


PAIRS = {")": "(", "]": "[", "}": "{"}
OPENERS = set(PAIRS.values())


def is_balanced(text):
    """The stack check: O(n)."""
    stack = []
    for ch in text:
        if ch in OPENERS:
            stack.append(ch)
        elif ch in PAIRS:
            top = stack.pop() if stack else None
            if top != PAIRS[ch]:
                return False
    return not stack


def is_balanced_slow(text):
    """Delete every (), [] and {} until nothing changes. Each pass is O(n), and a text nested
    n / 2 deep needs n / 2 passes, so O(n^2)."""
    while True:
        shorter = text.replace("()", "").replace("[]", "").replace("{}", "")
        if shorter == text:
            return text == ""
        text = shorter


def days_until_bigger(values):
    """The monotonic stack: O(n), each position pushed once and popped at most once."""
    answer = [0] * len(values)
    stack = []
    for i, value in enumerate(values):
        while stack and values[stack[-1]] < value:
            j = stack.pop()
            answer[j] = i - j
        stack.append(i)
    return answer


def days_until_bigger_slow(values):
    """Two loops: for each position, walk right to the first bigger value. O(n^2) at worst."""
    answer = []
    for i, value in enumerate(values):
        wait = 0
        for j in range(i + 1, len(values)):
            if values[j] > value:
                wait = j - i
                break
        answer.append(wait)
    return answer


def missing_ranges(numbers, lo, hi):
    """Sorted whole numbers (repeats allowed) -> the (first, last) runs from lo to hi missing."""
    gaps, expected = [], lo
    for x in numbers:
        if x > expected:
            gaps.append((expected, x - 1))
        expected = max(expected, x + 1)
    if expected <= hi:
        gaps.append((expected, hi))
    return gaps


# --- Timing helpers ---------------------------------------------------------------------------------


def median_time(function, *args, runs=5):
    """Run function(*args) `runs` times and return (its last answer, the median seconds)."""
    times = []
    for _ in range(runs):
        started = time.perf_counter()
        answer = function(*args)
        times.append(time.perf_counter() - started)
    return answer, statistics.median(times)


def exponent(t1, t2, n1, n2):
    """k = log(t2 / t1) / log(n2 / n1): how the time grows with the size."""
    return math.log(t2 / t1) / math.log(n2 / n1)


def show(seconds):
    """A time as a short text in ms or µs."""
    return f"{seconds * 1e3:10.2f} ms" if seconds >= 1e-3 else f"{seconds * 1e6:10.2f} µs"


# --- 1 and 5: the real orders (read only) -------------------------------------------------------------

ORDERS_SQL = """
SELECT order_purchase_timestamp, order_delivered_customer_date
FROM orders
WHERE order_delivered_customer_date IS NOT NULL
ORDER BY order_purchase_timestamp, order_id
"""

# The same sweep in SQL: every order becomes +1 at its purchase and -1 at its delivery; at the
# same moment the -1 goes first (half-open); a running sum counts the orders on the way.
PEAK_SQL = """
WITH changes AS (
    SELECT order_purchase_timestamp AS t, 1 AS change FROM orders
    WHERE order_delivered_customer_date IS NOT NULL
    UNION ALL
    SELECT order_delivered_customer_date, -1 FROM orders
    WHERE order_delivered_customer_date IS NOT NULL
), running AS (
    SELECT t, sum(change) OVER (ORDER BY t, change ROWS UNBOUNDED PRECEDING) AS on_the_way
    FROM changes
)
SELECT on_the_way, t FROM running ORDER BY on_the_way DESC, t LIMIT 1
"""

# Revenue per day of purchase (the shop's clock): the sum of the payments of the day's orders.
DAILY_SQL = """
SELECT o.order_purchase_timestamp::date AS day, sum(p.payment_value) AS revenue
FROM orders AS o JOIN order_payments AS p USING (order_id)
GROUP BY 1 ORDER BY 1
"""


def read_from_database():
    """Return (orders as (bought, delivered) pairs, the SQL peak, daily revenue, all order days),
    or None if the database cannot be reached. Everything runs in one READ ONLY transaction."""
    import psycopg

    from orbit.data.shop_db import connect

    try:
        conn = connect()
    except (SystemExit, psycopg.Error) as error:  # no password in .env, or no server
        print(f"   (no database: {type(error).__name__}; parts 1 and 5 are skipped)")
        return None
    with conn:
        conn.read_only = True  # the server refuses any write in this session
        orders = conn.execute(ORDERS_SQL).fetchall()
        sql_peak = conn.execute(PEAK_SQL).fetchone()
        daily = conn.execute(DAILY_SQL).fetchall()
        days = [
            row[0]
            for row in conn.execute(
                "SELECT DISTINCT order_purchase_timestamp::date FROM orders ORDER BY 1"
            )
        ]
    return orders, sql_peak, daily, days


def part_1(orders, sql_peak):
    """Orders on the way at the same moment, and the stretches with none."""
    print(f"1. Orders on the way: {len(orders):,} delivered orders, from purchase to delivery")
    (peak, peak_at), sweep_time = median_time(peak_open, orders)
    print(f"   most on the way at once (Python sweep): {peak:,}, first at {peak_at}")
    print(f"   the same sweep in SQL:                  {sql_peak[0]:,}, first at {sql_peak[1]}")
    merged, merge_time = median_time(merge_intervals, orders)
    holes = [(a[1], b[0]) for a, b in itertools.pairwise(merged)]  # end -> next start
    holes.sort(key=lambda hole: hole[1] - hole[0], reverse=True)
    print(f"   merged into {len(merged)} stretch(es) with at least one order on the way;")
    for start, end in holes[:3]:
        print(f"     nothing on the way from {start} to {end} ({end - start})")
    print(f"   sweep of all orders {show(sweep_time)}; merge of all orders {show(merge_time)}")
    print("   sweep against the slow way (every start against every order), median of 3 runs:")
    timings = []
    for n in [1_000, 2_000, 4_000]:
        sample = orders[:n]
        slow, slow_time = median_time(peak_open_slow, sample, runs=3)
        fast, fast_time = median_time(peak_open, sample, runs=3)
        assert slow == fast[0]
        timings.append((n, slow_time, fast_time))
        print(f"     n = {n:>5,}: slow {show(slow_time)}   sweep {show(fast_time)}   peak {slow}")
    (n1, s1, f1), (n2, s2, f2) = timings[0], timings[-1]
    print(
        f"   exponent from 1,000 to 4,000: slow k = {exponent(s1, s2, n1, n2):.2f}, "
        f"sweep k = {exponent(f1, f2, n1, n2):.2f}"
    )


def part_2():
    """Merge a million random intervals: how much of the time is the sort?"""
    rng = random.Random(139)
    intervals = []
    for _ in range(1_000_000):
        start = rng.randint(0, 100_000_000)
        intervals.append((start, start + rng.randint(0, 200)))
    _, sort_time = median_time(sorted, intervals)
    merged, merge_time = median_time(merge_intervals, intervals)
    print("2. merge_intervals on 1,000,000 random intervals (median of 5 runs)")
    print(f"   sorted() alone              {show(sort_time)}")
    print(f"   merge_intervals (sort + sweep) {show(merge_time)}  -> {len(merged):,} intervals")
    print(f"   the sort is {sort_time / merge_time:.0%} of the time")


def part_3():
    """The stack check of brackets against the slow delete-pairs check."""
    print("3. Balanced brackets, nested texts like '([{([{...}])}])' (median of 5 runs)")
    timings = []
    for n in [4_000, 8_000, 16_000]:
        text = "([{" * (n // 6) + "}])" * (n // 6)  # n characters, nested n / 2 deep
        slow, slow_time = median_time(is_balanced_slow, text)
        fast, fast_time = median_time(is_balanced, text)
        assert slow is fast is True
        timings.append((n, slow_time, fast_time))
        print(f"   n = {n:>5,}: delete pairs {show(slow_time)}   stack {show(fast_time)}")
    (n1, s1, f1), (n2, s2, f2) = timings[0], timings[-1]
    print(
        f"   exponent from 4,000 to 16,000: delete pairs k = {exponent(s1, s2, n1, n2):.2f}, "
        f"stack k = {exponent(f1, f2, n1, n2):.2f}"
    )
    rng = random.Random(158)
    pieces = []
    while sum(map(len, pieces)) < 1_000_000:  # a long balanced text: many small nested groups
        depth = rng.randint(1, 20)
        pieces.append("(" * depth + "x" + ")" * depth)
    text = "".join(pieces)
    answer, stack_time = median_time(is_balanced, text)
    print(f"   stack on {len(text):,} characters: {show(stack_time)} (balanced: {answer})")


def part_4():
    """days_until_bigger with a monotonic stack against two loops."""
    print("4. Days until a bigger value (median of 3 runs)")
    rng = random.Random(7)
    for label, make in [
        ("only going down (worst case of two loops)", lambda n: list(range(n, 0, -1))),
        ("random values 0 to 999", lambda n: [rng.randint(0, 999) for _ in range(n)]),
    ]:
        print(f"   {label}:")
        timings = []
        for n in [1_000, 2_000, 4_000]:
            values = make(n)
            slow, slow_time = median_time(days_until_bigger_slow, values, runs=3)
            fast, fast_time = median_time(days_until_bigger, values, runs=3)
            assert slow == fast
            timings.append((n, slow_time, fast_time))
            print(f"     n = {n:>5,}: two loops {show(slow_time)}   stack {show(fast_time)}")
        (n1, s1, f1), (n2, s2, f2) = timings[0], timings[-1]
        print(
            f"     exponent from 1,000 to 4,000: two loops k = {exponent(s1, s2, n1, n2):.2f}, "
            f"stack k = {exponent(f1, f2, n1, n2):.2f}"
        )
    values = [rng.randint(0, 999) for _ in range(1_000_000)]
    _, stack_time = median_time(days_until_bigger, values)
    print(f"   stack on 1,000,000 random values: {show(stack_time)}")


def part_5(daily, days):
    """Real days: waiting for a bigger day of revenue, and the runs of days without orders."""
    first, last = days[0], days[-1]
    # A date spine: every calendar day from the first to the last order, 0 where nothing was
    # sold ('Time, dates and missing days'), so that a wait is counted in calendar days.
    by_day = {day: float(revenue) for day, revenue in daily}
    spine = [date.fromordinal(n) for n in range(first.toordinal(), last.toordinal() + 1)]
    revenue = [by_day.get(day, 0.0) for day in spine]
    print(f"5. The shop's days: revenue per day on a spine of {len(spine)} calendar days")
    waits = days_until_bigger(revenue)
    best = max(range(len(spine)), key=lambda i: revenue[i])
    print(f"   the best day: {spine[best]}, {revenue[best]:,.2f} BRL, never beaten (wait 0)")
    longest = max(range(len(spine)), key=lambda i: waits[i])
    target = longest + waits[longest]
    print(
        f"   the longest wait: {spine[longest]} ({revenue[longest]:,.2f} BRL) waited "
        f"{waits[longest]} days for a bigger one, {spine[target]} ({revenue[target]:,.2f} BRL)"
    )
    print(f"   days never beaten later (wait 0): {sum(1 for w in waits if w == 0)}")
    numbers = [d.toordinal() for d in days]  # each date as a whole number of days
    gaps = missing_ranges(numbers, first.toordinal(), last.toordinal())
    missing = sum(b - a + 1 for a, b in gaps)
    print(
        f"   from {first} to {last}: {last.toordinal() - first.toordinal() + 1} days, "
        f"{len(days)} with orders, {missing} without, in {len(gaps)} runs"
    )
    gaps.sort(key=lambda g: g[1] - g[0], reverse=True)
    for a, b in gaps[:3]:
        print(
            f"     no order from {date.fromordinal(a)} to {date.fromordinal(b)} ({b - a + 1} days)"
        )


def main() -> None:
    """Run the five parts, the database parts only if the database answers."""
    real = read_from_database()
    if real:
        orders, sql_peak, daily, days = real
        part_1(orders, sql_peak)
    part_2()
    part_3()
    part_4()
    if real:
        part_5(daily, days)


if __name__ == "__main__":
    main()
