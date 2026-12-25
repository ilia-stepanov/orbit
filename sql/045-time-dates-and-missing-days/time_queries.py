"""Time the ways of writing this iteration's queries, and check that each pair agrees.

How to run it, from the project folder (~/orbit), after `uv run python -m orbit.data.visits`
(every query reads the table events, which that script makes):

    uv run python sql/045-time-dates-and-missing-days/time_queries.py
    uv run python sql/045-time-dates-and-missing-days/time_queries.py --runs 7 --no-stuck

It takes about two minutes: one way is stopped after 60 seconds on purpose, and one needs
about 12 seconds a run. It only reads.

What this script does:
    1. It runs each query once to warm up (the first run also brings the table from disk into
       memory), then several more times, and prints the median time and the answer.
    2. The queries come in pairs that ask the same question in two ways: one shop day found
       by turning every moment into a date or by a range of moments; "paid within ten
       minutes" with EXISTS in WHERE, inside count(*) FILTER, or with a JOIN; the join that
       forgot the visitor, with the time condition written two ways; the as-of join with
       LATERAL or with a join and DISTINCT ON. It checks that the two ways of a pair give the
       same answer.
    3. The way that hides event_time inside a sum is run with a limit of 60 seconds
       (statement_timeout), and the script reports that it was stopped.

Words used below:
    median            the middle value of the sorted times: of 12, 13 and 40 ms it is 13. One
                      slow run (another program was busy) does not move it, as it would move
                      the average. Others use this server too, so medians are the fair number.
    semi-join         a join that keeps each left row at most once, however many partners it
                      has; PostgreSQL turns EXISTS in WHERE into one
    statement_timeout a PostgreSQL setting that stops a query running longer than a limit
    LATERAL           a subquery in FROM that runs once for each row before it
"""

import argparse
import statistics
import time

from psycopg.errors import QueryCanceled

from orbit.data.shop_db import connect

# The condition "a payment of the same visitor, later than the page view v and at most ten
# minutes later", used by three of the ways below.
PAID_LATER = """
    p.visitor_id = v.visitor_id AND p.event_type = 'payment'
    AND p.event_time > v.event_time AND p.event_time <= v.event_time + interval '10 minutes'
"""

# (name, query, how many timed runs) in the order of the printout. Each query answers with
# one number, so two ways of a pair can be compared.
QUERIES = [
    (
        "shop day: every moment turned into a date",
        """SELECT count(*) FROM events
           WHERE (event_time AT TIME ZONE 'America/Sao_Paulo')::date = date '2018-05-14'""",
        None,
    ),
    (
        "shop day: the day turned into a range",
        """SELECT count(*) FROM events
           WHERE event_time >= timestamp '2018-05-14 00:00' AT TIME ZONE 'America/Sao_Paulo'
             AND event_time <  timestamp '2018-05-15 00:00' AT TIME ZONE 'America/Sao_Paulo'""",
        None,
    ),
    (
        "paid within 10 min: EXISTS in WHERE",
        f"""SELECT count(*) FROM events AS v
            WHERE v.event_type = 'page_view'
              AND EXISTS (SELECT 1 FROM events AS p WHERE {PAID_LATER})""",
        None,
    ),
    (
        "paid within 10 min: EXISTS inside FILTER",
        f"""SELECT count(*) FILTER (WHERE EXISTS (SELECT 1 FROM events AS p WHERE {PAID_LATER}))
            FROM events AS v WHERE v.event_type = 'page_view'""",
        3,
    ),
    (
        "paid within 10 min: JOIN, count DISTINCT",
        f"""SELECT count(DISTINCT v.event_id) FROM events AS v
            JOIN events AS p ON {PAID_LATER}
            WHERE v.event_type = 'page_view'""",
        None,
    ),
    (
        "visitor forgotten: v.event_time alone",
        """SELECT count(*) FROM events AS v
           JOIN events AS p ON p.event_type = 'payment'
            AND v.event_time >= p.event_time - interval '10 minutes'
            AND v.event_time <  p.event_time
           WHERE v.event_type = 'page_view'""",
        None,
    ),
    (
        "as-of: LATERAL ... ORDER BY ... LIMIT 1",
        """SELECT count(t.channel) FROM events AS p
           LEFT JOIN LATERAL (
               SELECT e.channel FROM events AS e
               WHERE e.visitor_id = p.visitor_id AND e.event_time <= p.event_time
                 AND e.channel <> 'direct'
               ORDER BY e.event_time DESC, e.event_id DESC LIMIT 1) AS t ON true
           WHERE p.event_type = 'payment'""",
        None,
    ),
    (
        "as-of: JOIN, then DISTINCT ON",
        """SELECT count(*) FROM (
               SELECT DISTINCT ON (p.event_id) p.event_id, e.channel
               FROM events AS p
               JOIN events AS e ON e.visitor_id = p.visitor_id
                AND e.event_time <= p.event_time AND e.channel <> 'direct'
               WHERE p.event_type = 'payment'
               ORDER BY p.event_id, e.event_time DESC, e.event_id DESC) AS latest""",
        None,
    ),
]

# The way that hides v.event_time inside a sum: the index can answer only one end of the
# range. It is not expected to finish within the limit.
STUCK = """SELECT count(*) FROM events AS v
           JOIN events AS p ON p.event_type = 'payment'
            AND p.event_time > v.event_time
            AND p.event_time <= v.event_time + interval '10 minutes'
           WHERE v.event_type = 'page_view'"""


def median_ms(conn, sql: str, runs: int) -> tuple[float, int]:
    """Run `sql` once to warm up, then `runs` times.

    In:  an open connection, a query that answers with one number, and how many timed runs.
    Out: the median time in milliseconds, and the number the query answered.
    """
    times = []
    for run in range(runs + 1):
        start = time.perf_counter()  # a clock for measuring short times precisely
        answer = conn.execute(sql).fetchone()[0]
        if run > 0:  # run 0 is the warm-up run, not counted
            times.append((time.perf_counter() - start) * 1000)
    return statistics.median(times), answer


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--runs", type=int, default=5, help="timed runs of each query")
    parser.add_argument("--no-stuck", action="store_true", help="skip the 60-second query")
    args = parser.parse_args()

    # autocommit=True: every statement is its own transaction, as when you type it in psql.
    with connect(autocommit=True) as conn:
        # Steps 1 and 2: time every way and print its answer.
        print(f"Medians of {args.runs} runs (fewer where marked), after one warm-up run:")
        answers = []
        for name, sql, runs in QUERIES:
            n = runs or args.runs
            ms, answer = median_ms(conn, sql, n)
            answers.append(answer)
            mark = f"  ({n} runs)" if runs else ""
            print(f"  {name:<44} {ms:9.1f} ms   answer {answer:,}{mark}")
        # The pairs that must agree: shop day (0, 1), paid within (2, 3, 4), as-of (6, 7).
        assert answers[0] == answers[1], "the two ways of the shop day disagree"
        assert answers[2] == answers[3] == answers[4], "the ways of 'paid within' disagree"
        assert answers[6] == answers[7], "the two as-of ways disagree"
        print("The ways of each pair give the same answer.")

        # Step 3: the stuck way, stopped by the database after 60 seconds.
        if not args.no_stuck:
            conn.execute("SET statement_timeout = '60s'")
            start = time.perf_counter()
            try:
                conn.execute(STUCK).fetchone()
                print(f"  hidden event_time finished in {time.perf_counter() - start:.1f} s")
            except QueryCanceled as error:  # what psycopg raises when the limit is hit
                seconds = time.perf_counter() - start
                print(
                    f"  {'visitor forgotten: v.event_time inside a sum':<44} stopped after "
                    f"{seconds:.1f} s ({type(error).__name__})"
                )
            conn.execute("RESET statement_timeout")


if __name__ == "__main__":
    main()
