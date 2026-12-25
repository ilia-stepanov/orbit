"""Sessions, streaks and overlaps: Orbit's one definition of a visit, checked and timed.

The table `events` (made up by orbit.data.visits) holds single clicks. This module turns them
into the three things the shop asks about: sessions (visits), streaks of days in a row, and
the number of sessions open at the same moment. The SQL that does it in the database is in
sql/044-sessions-streaks-and-overlaps/; this module holds the same calculations in plain
Python, and a command that runs the SQL, times it, and checks it against the Python.

How to run it, from the project folder (~/orbit), with the database running and the table
events written (`uv run python -m orbit.data.visits`):

    uv run python -m orbit.data.sessions                 # time the queries, check the answers
    uv run python -m orbit.data.sessions --runs 5        # more runs per timing
    uv run python -m orbit.data.sessions --no-self-join  # skip the slow self-join timings
    POSTGRES_DB=orbit_044 uv run python -m orbit.data.sessions   # another database

What the command does:
    1. It takes the queries of this iteration from the question library
       (sql/044-sessions-streaks-and-overlaps/library.sql) and runs each one several times,
       read-only, and prints the answer and the median time.
    2. It times the peak of open sessions two ways on a temporary table of sessions: the
       event sweep over all four months, and the self-join over 1, 2 and 4 days, to show how
       fast the self-join grows.
    3. It reads every (visitor, moment) pair of the table, about 2.25 million, and computes
       the same answers in Python: the sessions with count_sessions() of the generator and
       with split_sessions() below, the streaks, the peak and the busy periods.
    4. It prints SQL and Python side by side and says whether they agree. It exits with
       code 1 if any answer differs.

Nothing in the database changes: the temporary table of step 2 disappears with the connection.

Words used below:
    session         one sitting of a visitor: their events with no quiet time longer than the
                    gap (30 minutes) between two of them. A new session starts after MORE than
                    30 quiet minutes; exactly 30 minutes still belongs to the same session.
    sessionization  cutting a stream of clicks into sessions
    streak          days in a row on which a visitor was active (had at least one event)
    gaps and islands    the kind of task that finds streaks: active days are islands, missing
                    days are the gaps between them
    interval        a stretch of time with a start and an end, here one session
    concurrent      open at the same moment; two closed intervals [a, b] and [c, d] overlap
                    when a <= d and c <= b
    event sweep     walking through all starts and ends in time order: +1 at a start, -1 at
                    an end; the running total is the number of intervals open
    merge intervals replacing overlapping intervals by one interval that covers them
    median          the middle value: half the runs were faster, half slower
    timedelta       Python's length of time, such as timedelta(minutes=30)
"""

import argparse
import statistics
import sys
import time
from collections.abc import Iterable, Sequence
from datetime import date, datetime, timedelta
from itertools import groupby
from typing import NamedTuple
from zoneinfo import ZoneInfo

from orbit.data.visits import SESSION_GAP, SHOP_TIME_ZONE, count_sessions

SHOP = ZoneInfo(SHOP_TIME_ZONE)  # the shop's clock, Brasilia time: days are days on it
GAPS_MINUTES = (10, 30, 60)  # the three session rules this iteration compares
STREAK_DAYS = 3  # "three days in a row"

# The library entries this command times and checks, by name (library.sql of this folder).
LIBRARY_FOLDER = "044-sessions-streaks-and-overlaps"
TIMED_ENTRIES = (
    "sessions_by_gap_10_30_60",
    "session_summary_30_min",
    "visitors_with_3_day_streak",
    "longest_streaks",
    "peak_concurrent_sessions",
    "busy_periods_and_quiet_gaps",
)


# ---------------------------------------------------------------------------------------------
# The calculations, in plain Python. The tests check them on small made-up examples, and the
# command checks the SQL against them on the whole table.
# ---------------------------------------------------------------------------------------------


class Click(NamedTuple):
    """One event, with only what sessions need: who, and when (a UTC moment)."""

    visitor_id: str
    event_time: datetime


class Session(NamedTuple):
    """One session: when it started and ended (its first and last event), and its events."""

    started_at: datetime
    ended_at: datetime
    events: int


class Streak(NamedTuple):
    """One streak of days in a row: its first and last day, and its length in days."""

    first_day: date
    last_day: date
    days: int


def split_sessions(times: Iterable[datetime], gap: timedelta = SESSION_GAP) -> list[Session]:
    """Cut ONE visitor's event moments into sessions.

    In:  the moments of the visitor's events (any order), and the gap rule.
    Out: the sessions in time order. A new session starts when the time since the event
         before is MORE than `gap`, the same rule as `gap > interval '30 minutes'` in SQL.
    Example with a 30-minute gap: 10:00, 10:05, 10:50 -> two sessions, (10:00-10:05, 2 events)
    and (10:50-10:50, 1 event), because 45 quiet minutes are more than 30.
    """
    sessions: list[Session] = []
    for moment in sorted(times):
        if sessions and moment - sessions[-1].ended_at <= gap:
            # Close enough to the last event: the same session goes on, one event longer.
            last = sessions[-1]
            sessions[-1] = Session(last.started_at, moment, last.events + 1)
        else:
            # The first event, or a long silence before it: a new session starts.
            sessions.append(Session(moment, moment, 1))
    return sessions


def find_streaks(days: Iterable[date]) -> list[Streak]:
    """Find the streaks of days in a row in ONE visitor's active days (gaps and islands).

    In:  the visitor's active days, any order, repeats allowed.
    Out: every streak in time order; a lone day is a streak of 1 day.
    The trick is the one of the SQL: number the different days 0, 1, 2 ... in order and take
    day minus number. Inside a streak both grow by one each step, so the difference stays the
    same; after a missing day the day jumps by two while the number grows by one, so the
    difference changes. Example: 18, 19, 23, 24, 25 May minus 0, 1, 2, 3, 4 days gives
    18, 18, 21, 21, 21 May: two streaks, of 2 and 3 days.
    """
    ordered = sorted(set(days))
    streaks = []
    for _, group in groupby(enumerate(ordered), key=lambda pair: pair[1] - timedelta(pair[0])):
        members = [day for _, day in group]
        streaks.append(Streak(members[0], members[-1], len(members)))
    return streaks


def peak_concurrency(intervals: Iterable[Sequence]) -> tuple[int, object]:
    """Find the largest number of intervals open at the same moment, with an event sweep.

    In:  intervals as (start, end) pairs (or longer tuples whose first two values are those),
         with start <= end; any comparable values work: moments, numbers.
    Out: (the peak, the first moment it is reached), or (0, None) for no intervals.
    Each interval is closed, [start, end]: it is open at its start and at its end. So at the
    same moment the starts are counted before the ends, and an interval that starts exactly
    when another ends overlaps it. Example: (1, 3), (3, 5), (4, 6) -> peak 2, first at 3.
    """
    changes = []
    for interval in intervals:
        start, end = interval[0], interval[1]
        changes.append((start, 0, +1))  # 0 sorts before 1: at a tie, starts go first
        changes.append((end, 1, -1))
    changes.sort()
    open_now, peak, peak_at = 0, 0, None
    for moment, _, change in changes:
        open_now += change
        if open_now > peak:
            peak, peak_at = open_now, moment
    return peak, peak_at


def merge_intervals(intervals: Iterable[Sequence]) -> list[tuple]:
    """Merge overlapping intervals into the fewest intervals that cover the same moments.

    In:  (start, end) pairs (or longer tuples), any order. Out: (start, end) pairs, sorted.
    Two intervals that touch (one ends exactly when the next starts) are merged, as in the
    SQL (`started_at <= reach`). Example: (1, 3), (2, 4), (4, 5), (7, 8) -> (1, 5), (7, 8).
    """
    merged: list[list] = []
    for interval in sorted((i[0], i[1]) for i in intervals):
        start, end = interval
        if merged and start <= merged[-1][1]:
            merged[-1][1] = max(merged[-1][1], end)  # overlaps the last one: stretch it
        else:
            merged.append([start, end])  # starts after everything so far ended: a new one
    return [tuple(pair) for pair in merged]


def by_visitor(clicks: list[Click]) -> dict[str, list[datetime]]:
    """Group clicks by visitor. In: clicks. Out: {visitor_id: [moments]}."""
    moments: dict[str, list[datetime]] = {}
    for click in clicks:
        moments.setdefault(click.visitor_id, []).append(click.event_time)
    return moments


def python_answers(clicks: list[Click]) -> dict[str, object]:
    """Compute, in Python, every answer that the command also gets from SQL.

    In:  all clicks of the table. Out: a dictionary of named answers, such as
         {"sessions_30": 606021, "peak": 68, ...}.
    """
    answers: dict[str, object] = {}
    # Sessions by three rules, counted by the generator's own function...
    for minutes in GAPS_MINUTES:
        answers[f"sessions_{minutes}"] = count_sessions(clicks, timedelta(minutes=minutes))
    # ... and cut into real sessions with start and end by split_sessions().
    per_visitor = by_visitor(clicks)
    sessions = [s for times in per_visitor.values() for s in split_sessions(times)]
    answers["sessions_30_split"] = len(sessions)
    # Streaks: each visitor's active days on the shop's clock, then gaps and islands.
    streaks = {
        visitor: find_streaks(t.astimezone(SHOP).date() for t in times)
        for visitor, times in per_visitor.items()
    }
    answers["visitors_with_3_day_streak"] = sum(
        any(s.days >= STREAK_DAYS for s in found) for found in streaks.values()
    )
    answers["longest_streak"] = max(s.days for found in streaks.values() for s in found)
    # Overlaps: the peak of open sessions, and the busy periods after merging.
    answers["peak"], answers["peak_at"] = peak_concurrency(sessions)
    answers["busy_periods"] = len(merge_intervals(sessions))
    return answers


# ---------------------------------------------------------------------------------------------
# The database side: run the queries, time them, read the clicks.
# ---------------------------------------------------------------------------------------------

# The sessions of the 30-minute rule, as a temporary table for the timings of step 2.
TEMP_SESSIONS_SQL = """
CREATE TEMP TABLE timed_sessions AS
WITH marked AS (
    SELECT visitor_id, event_id, event_time,
           CASE WHEN event_time - lag(event_time) OVER w <= interval '30 minutes'
                THEN 0 ELSE 1 END AS is_new
    FROM events
    WINDOW w AS (PARTITION BY visitor_id ORDER BY event_time, event_id)
),
numbered AS (
    SELECT visitor_id, event_time,
           sum(is_new) OVER (PARTITION BY visitor_id ORDER BY event_time, event_id) AS session_no
    FROM marked
)
SELECT visitor_id, session_no, min(event_time) AS started_at, max(event_time) AS ended_at
FROM numbered
GROUP BY visitor_id, session_no
"""

# The peak by the event sweep, over all sessions of the temporary table.
SWEEP_SQL = """
WITH changes AS (
    SELECT started_at AS t, +1 AS change FROM timed_sessions
    UNION ALL
    SELECT ended_at, -1 FROM timed_sessions
)
SELECT max(open_sessions)
FROM (SELECT sum(change) OVER (ORDER BY t, change DESC ROWS UNBOUNDED PRECEDING)
             AS open_sessions
      FROM changes) AS running
"""

# The peak by a self-join, over the sessions that start in a few days from 16 July 2018.
# For each session start, count the sessions open at that moment. %(first)s and %(last)s are
# the first and the last moment of the days; the sessions of the day before are added, as one
# of them may still be open after midnight.
SELF_JOIN_SQL = """
SELECT max(open_sessions)
FROM (SELECT count(*) AS open_sessions
      FROM timed_sessions AS a
      JOIN timed_sessions AS b
        ON b.started_at <= a.started_at AND b.ended_at >= a.started_at
      WHERE a.started_at >= %(first)s AND a.started_at < %(last)s
        AND b.started_at >= %(first)s - interval '1 day' AND b.started_at < %(last)s
      GROUP BY a.visitor_id, a.session_no) AS per_start
"""
SELF_JOIN_FIRST_DAY = date(2018, 7, 16)


def timed(conn, sql: str, runs: int, params: dict | None = None) -> tuple[list, float]:
    """Run one query `runs` times and return (its rows, the median time in seconds)."""
    seconds = []
    rows: list = []
    for _ in range(runs):
        start = time.perf_counter()  # a precise clock for short times
        rows = conn.execute(sql, params).fetchall()
        seconds.append(time.perf_counter() - start)
    return rows, statistics.median(seconds)


def read_clicks(conn) -> list[Click]:
    """Read every (visitor_id, event_time) of the table events, as Click tuples."""
    rows = conn.execute("SELECT visitor_id, event_time FROM events").fetchall()
    return [Click(visitor, moment) for visitor, moment in rows]


def library_entries() -> dict:
    """The entries of this iteration's library.sql, by name."""
    from orbit.data.question_library import load_library

    return {e.name: e for e in load_library() if LIBRARY_FOLDER in e.source}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--runs", type=int, default=3, help="runs per timing (default 3)")
    parser.add_argument("--no-self-join", action="store_true", help="skip the slow self-join")
    args = parser.parse_args()

    from orbit.data.question_library import run_entry
    from orbit.data.shop_db import connect

    entries = library_entries()
    sql_answers: dict[str, object] = {}
    with connect() as conn:
        # Step 1: the library queries, read-only, each run several times.
        print(f"Step 1: the library queries, median of {args.runs} runs")
        for name in TIMED_ENTRIES:
            seconds = []
            for _ in range(args.runs):
                start = time.perf_counter()
                columns, rows = run_entry(conn, entries[name])
                seconds.append(time.perf_counter() - start)
            first = dict(zip(columns, rows[0], strict=True)) if rows else {}
            print(f"  {name:<30} {statistics.median(seconds):6.2f} s  {len(rows):>5} rows")
            print(f"      first row: {first}")
            if name == "sessions_by_gap_10_30_60":
                for minutes in GAPS_MINUTES:
                    sql_answers[f"sessions_{minutes}"] = first[f"sessions_{minutes}_min"]
            elif name == "visitors_with_3_day_streak":
                sql_answers["visitors_with_3_day_streak"] = len(rows)
            elif name == "longest_streaks":
                sql_answers["longest_streak"] = first["days"]
            elif name == "peak_concurrent_sessions":
                sql_answers["peak"] = first["open_sessions"]
                sql_answers["peak_at"] = first["moment"]
            elif name == "busy_periods_and_quiet_gaps":
                sql_answers["busy_periods"] = first["busy_periods"]

        # Step 2: the sweep against the self-join, on a temporary table of the sessions.
        print(f"\nStep 2: the peak two ways, median of {args.runs} runs")
        conn.execute(TEMP_SESSIONS_SQL)
        conn.execute("ANALYZE timed_sessions")  # statistics, so that the planner chooses well
        rows, seconds = timed(conn, SWEEP_SQL, args.runs)
        print(f"  event sweep, all 4 months      {seconds:6.2f} s  peak {rows[0][0]}")
        if not args.no_self_join:
            for days in (1, 2, 4):
                first = datetime.combine(SELF_JOIN_FIRST_DAY, datetime.min.time(), SHOP)
                params = {"first": first, "last": first + timedelta(days=days)}
                rows, seconds = timed(conn, SELF_JOIN_SQL, args.runs, params)
                label = f"self-join, {days} day{'s' if days > 1 else ''}"
                print(f"  {label:<30} {seconds:6.2f} s  peak {rows[0][0]}")
        conn.rollback()  # throws the temporary table away

        # Step 3: the same answers in Python, from the raw clicks.
        print("\nStep 3: the same answers in Python")
        start = time.perf_counter()
        clicks = read_clicks(conn)
        print(f"  read {len(clicks):,} clicks in {time.perf_counter() - start:.1f} s")
        start = time.perf_counter()
        py_answers = python_answers(clicks)
        print(f"  computed in {time.perf_counter() - start:.1f} s")

    # Step 4: side by side.
    print("\nStep 4: SQL against Python")
    sql_answers["sessions_30_split"] = sql_answers["sessions_30"]
    differ = 0
    for key, py_value in py_answers.items():
        sql_value = sql_answers.get(key)
        same = sql_value == py_value
        differ += not same
        print(f"  {'same' if same else 'DIFF'}  {key:<28} SQL {sql_value!s:<28} Python {py_value}")
    print("All answers agree." if not differ else f"{differ} answers differ.")
    sys.exit(1 if differ else 0)


if __name__ == "__main__":
    main()
