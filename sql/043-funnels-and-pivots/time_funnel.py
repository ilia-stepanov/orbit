"""Time three ways to count the funnel: one pass with CASE WHEN, one pass with FILTER, and one
query per step.

How to run it, from the project folder (~/orbit), after `uv run python -m orbit.data.visits`:

    uv run python sql/043-funnels-and-pivots/time_funnel.py

What this script does:
    1. It connects to the shop's database (orbit.data.shop_db.connect()).
    2. For each of the three ways, it runs the query once to warm up (so that the table is in
       memory, as it would be on a busy server), then five more times, and keeps the median
       (the middle time of the five), which a single slow run cannot pull up.
    3. It checks that the three ways give the same four numbers, and prints the times.

Words used below:
    one pass          the database reads the 2.25 million events once and fills all four
                      counts at the same time (conditional aggregation)
    one query per step   four separate queries, one per step, each reading the events again
    median            the middle value of the sorted times
    perf_counter      Python's most precise clock for measuring short times
"""

import statistics
import time

from orbit.data.shop_db import connect

DAY = "(event_time AT TIME ZONE 'America/Sao_Paulo')::date"  # the shop's day of an event

# 1. One pass, CASE WHEN: one row per visitor-day with 1 or 0 per step, then add up the 1s.
CASE_WHEN = f"""
WITH units AS (
    SELECT visitor_id, {DAY} AS shop_day,
           max(CASE WHEN event_type = 'page_view'   THEN 1 ELSE 0 END) AS viewed,
           max(CASE WHEN event_type = 'add_to_cart' THEN 1 ELSE 0 END) AS carted,
           max(CASE WHEN event_type = 'checkout'    THEN 1 ELSE 0 END) AS checked_out,
           max(CASE WHEN event_type = 'payment'     THEN 1 ELSE 0 END) AS paid
    FROM events GROUP BY 1, 2
)
SELECT sum(viewed), sum(carted), sum(checked_out), sum(paid) FROM units"""

# 2. One pass, FILTER: the same counts written with PostgreSQL's FILTER and bool_or.
FILTER = f"""
WITH units AS (
    SELECT visitor_id, {DAY} AS shop_day,
           bool_or(event_type = 'page_view')   AS viewed,
           bool_or(event_type = 'add_to_cart') AS carted,
           bool_or(event_type = 'checkout')    AS checked_out,
           bool_or(event_type = 'payment')     AS paid
    FROM events GROUP BY 1, 2
)
SELECT count(*) FILTER (WHERE viewed), count(*) FILTER (WHERE carted),
       count(*) FILTER (WHERE checked_out), count(*) FILTER (WHERE paid)
FROM units"""

# 3. One query per step: the different visitor-days that have an event of that step.
PER_STEP = [
    f"""SELECT count(*) FROM (SELECT DISTINCT visitor_id, {DAY}
                              FROM events WHERE event_type = '{step}') AS d"""
    for step in ("page_view", "add_to_cart", "checkout", "payment")
]


def run(conn, queries: list[str]) -> tuple[int, ...]:
    """Run one or more queries and return all their numbers as one tuple."""
    numbers: list[int] = []
    for sql in queries:
        numbers.extend(int(n) for n in conn.execute(sql).fetchone())
    return tuple(numbers)


def median_ms(conn, queries: list[str], runs: int = 5) -> tuple[float, tuple[int, ...]]:
    """Warm up once, then time `runs` runs; return the median in milliseconds and the answer."""
    answer = run(conn, queries)  # the warm-up run
    times = []
    for _ in range(runs):
        start = time.perf_counter()
        run(conn, queries)
        times.append((time.perf_counter() - start) * 1000)
    return statistics.median(times), answer


def main() -> None:
    """Time the three ways and print one line for each."""
    with connect() as conn:
        results = {
            "one pass, CASE WHEN": median_ms(conn, [CASE_WHEN]),
            "one pass, FILTER": median_ms(conn, [FILTER]),
            "one query per step": median_ms(conn, PER_STEP),
        }
    answers = {answer for _, answer in results.values()}
    assert len(answers) == 1, f"the three ways disagree: {answers}"
    print(f"funnel {answers.pop()} (page view, basket, checkout, payment), median of 5 runs:")
    for name, (ms, _) in results.items():
        print(f"  {name:<22} {ms:8.0f} ms")


if __name__ == "__main__":
    main()
