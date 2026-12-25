-- 04_overlaps.sql: overlapping intervals. How many sessions were open at the same moment at
-- the busiest time? And when was nobody on the site at all?
--
-- How to run it, from the project folder (~/orbit), after `uv run python -m orbit.data.visits`:
--
--     docker exec -i orbit-postgres psql -U orbit -d orbit \
--         < sql/044-sessions-streaks-and-overlaps/04_overlaps.sql
--
-- Nothing in the database changes for good: the file creates a TEMPORARY table, which exists
-- only while this psql session runs and disappears when it ends. It takes about 15 seconds.
--
-- What this file does:
--   1. Saves the 30-minute sessionization as a temporary table `sessions`: one row per
--      session with the moment it started and the moment it ended (its first and last event).
--      Every later step reads it, so the sessions are computed only once.
--   2. The event sweep: turns every session into two changes, +1 when it starts and -1 when
--      it ends, sorts all changes by time, and keeps a running sum: the number of sessions
--      open at that moment. The largest running sum is the peak.
--   3. The busiest days, by their peak.
--   4. Checks the peak of the busiest day the slow way: for every session start, count the
--      sessions that are open at that moment (a self-join).
--   5. Merges the overlapping sessions into busy periods (someone is on the site) and lists
--      the quiet gaps between them (nobody is): the longest ones, and at which hours of the
--      night the quiet gaps of 5 minutes or more fall.
--
-- Words used below:
--   interval     here: a stretch of time with a start and an end, such as one session from
--                21:02:15 to 21:04:18
--   overlap      two intervals overlap if they share at least one moment:
--                a.start <= b.end AND b.start <= a.end
--   concurrent sessions   sessions open at the same moment
--   event sweep  walking through all starts and ends in time order, adding 1 at each start
--                and taking 1 away at each end, like a door counter at a shop
--   UNION ALL    puts the rows of two queries one under the other (keeping repeats)
--   ROWS UNBOUNDED PRECEDING   the window frame "from the first row up to this row", counted
--                in rows, so that rows with the same time are added one by one
--                ('Window functions: running totals' explains frames)
--   self-join    a table joined with itself, here: every session with every other session
--   merge intervals   replace overlapping intervals by one interval that covers them all
--   TEMP TABLE   a table that only this psql session can see, dropped when the session ends

SET TIME ZONE 'America/Sao_Paulo';
\timing on

-- 1. One row per session, under the 30-minute rule (02_sessions.sql explains each step).
CREATE TEMP TABLE sessions AS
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
SELECT visitor_id, session_no, min(event_time) AS started_at, max(event_time) AS ended_at,
       count(*) AS events
FROM numbered
GROUP BY visitor_id, session_no;
ANALYZE sessions;   -- statistics about the new table, so that the planner chooses good plans

\echo '=== 2. The peak: the most sessions open at the same moment ==='
-- question: What was the largest number of sessions open at the same moment, and when?
WITH changes AS (
    SELECT started_at AS t, +1 AS change FROM sessions   -- a session opens
    UNION ALL
    SELECT ended_at   AS t, -1 AS change FROM sessions   -- a session closes
),
running AS (
    -- the running sum, in time order, is the number of sessions open after each change.
    -- At the same moment the +1 goes first (change DESC): a session that starts exactly when
    -- another ends overlaps it for that moment, and a one-event session (start = end) counts.
    SELECT t, sum(change) OVER (ORDER BY t, change DESC ROWS UNBOUNDED PRECEDING) AS open_sessions
    FROM changes
)
SELECT t AS moment, open_sessions
FROM running
ORDER BY open_sessions DESC, t
LIMIT 3;

\echo '=== 3. The busiest days, by their peak ==='
WITH changes AS (
    SELECT started_at AS t, +1 AS change FROM sessions
    UNION ALL
    SELECT ended_at   AS t, -1 AS change FROM sessions
),
running AS (
    SELECT t, sum(change) OVER (ORDER BY t, change DESC ROWS UNBOUNDED PRECEDING) AS open_sessions
    FROM changes
)
SELECT t::date AS shop_day, to_char(t, 'Dy') AS weekday, max(open_sessions) AS peak
FROM running
GROUP BY 1, 2
ORDER BY peak DESC, shop_day
LIMIT 5;

\echo '=== 4. Check the peak of 20 July the slow way: a self-join ==='
WITH day AS (
    SELECT * FROM sessions
    WHERE started_at::date = date '2018-07-20' OR ended_at::date = date '2018-07-20'
)
-- the peak always falls on the start of some session: count, for each start, the sessions
-- that started at or before it and had not ended yet
SELECT max(open_sessions) AS peak_by_self_join
FROM (
    SELECT a.started_at, count(*) AS open_sessions
    FROM day AS a
    JOIN day AS b ON b.started_at <= a.started_at AND b.ended_at >= a.started_at
    GROUP BY a.visitor_id, a.session_no, a.started_at
) AS per_start;

\echo '=== 5a. Busy periods: overlapping sessions merged into one ==='
-- question: Merge all overlapping sessions into busy periods (someone on the site). How many
--   are there, and which were the longest quiet gaps between them?
WITH ordered AS (
    -- reach: the latest end among all sessions that started before this one
    SELECT started_at, ended_at,
           max(ended_at) OVER (ORDER BY started_at, ended_at
                               ROWS BETWEEN UNBOUNDED PRECEDING AND 1 PRECEDING) AS reach
    FROM sessions
),
marked AS (
    -- a new busy period starts when this session begins after everything before has ended
    SELECT *, CASE WHEN started_at <= reach THEN 0 ELSE 1 END AS is_new
    FROM ordered
),
numbered AS (
    SELECT *, sum(is_new) OVER (ORDER BY started_at, ended_at ROWS UNBOUNDED PRECEDING) AS period
    FROM marked
),
periods AS (
    SELECT period, min(started_at) AS busy_from, max(ended_at) AS busy_to, count(*) AS sessions
    FROM numbered
    GROUP BY period
),
quiet AS (
    -- the quiet gap after each busy period: until the next one starts
    SELECT busy_to AS quiet_from, lead(busy_from) OVER (ORDER BY busy_from) AS quiet_to
    FROM periods
)
SELECT quiet_from, quiet_to, quiet_to - quiet_from AS quiet_for,
       (SELECT count(*) FROM periods) AS busy_periods
FROM quiet
WHERE quiet_to IS NOT NULL
ORDER BY quiet_for DESC
LIMIT 6;

\echo '=== 5b. At which hour do the quiet gaps of 5 minutes or more start? ==='
WITH ordered AS (
    SELECT started_at, ended_at,
           max(ended_at) OVER (ORDER BY started_at, ended_at
                               ROWS BETWEEN UNBOUNDED PRECEDING AND 1 PRECEDING) AS reach
    FROM sessions
),
numbered AS (
    SELECT *, sum(CASE WHEN started_at <= reach THEN 0 ELSE 1 END)
                  OVER (ORDER BY started_at, ended_at ROWS UNBOUNDED PRECEDING) AS period
    FROM ordered
),
periods AS (
    SELECT min(started_at) AS busy_from, max(ended_at) AS busy_to FROM numbered GROUP BY period
),
quiet AS (
    SELECT busy_to AS quiet_from, lead(busy_from) OVER (ORDER BY busy_from) - busy_to AS quiet_for
    FROM periods
)
SELECT extract(hour FROM quiet_from) AS hour, count(*) AS quiet_gaps_of_5_min_or_more
FROM quiet
WHERE quiet_for >= interval '5 minutes' AND quiet_for < interval '1 day'   -- not the outages
GROUP BY 1
ORDER BY 1;
