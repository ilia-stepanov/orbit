-- library.sql: the questions of 'Sessions, streaks and overlaps', each with its verified query.
--
-- This file is part of the question library of the phase "Questions in SQL": every question
-- of the shop, in plain English, next to the SQL that answers it and the number of rows that
-- the answer has. Later the assistant learns from these pairs, and is tested on them.
--
-- Every entry reads the table events, which holds MADE-UP visits: run
-- `uv run python -m orbit.data.visits` first (it makes the same table every time, from the
-- seed 42). Until then the entries fail with: relation "events" does not exist.
--
-- How to check every query of the library (it runs each one, read-only, and compares the
-- number of rows):
--
--     uv run python -m orbit.data.question_library
--
-- The format of one entry (src/orbit/data/question_library.py reads it):
--     -- name: a_short_name_with_underscores      (unique in the whole library)
--     -- question: the question in plain English  (may go on over the next comment lines)
--     -- rows: the number of rows of the answer, checked by hand once
--     the query, ending with a semicolon
--
-- Words used below: a session is one sitting of a visitor, and a new one starts after MORE
-- than 30 quiet minutes (the shop's rule; exactly 30 minutes is still the same session); a
-- session starts at its first event and ends at its last one; an active day is a day of the
-- shop's clock, Brasilia time, with at least one event, which is why the queries read
-- event_time AT TIME ZONE 'America/Sao_Paulo' (event_time is stored in UTC); a streak is
-- active days in a row; "open at the same moment" counts sessions whose start is at or before
-- that moment and whose end is at or after it; a busy period is a stretch of time in which at
-- least one session is open, and a quiet gap is the time between two busy periods.

-- name: sessions_by_gap_10_30_60
-- question: How many sessions are there if a new session starts after more than 10, 30 or
--   60 quiet minutes?
-- rows: 1
WITH marked AS (
    -- the gap to the same visitor's event before; NULL on the visitor's first event
    SELECT event_time - lag(event_time) OVER (PARTITION BY visitor_id
                                              ORDER BY event_time, event_id) AS gap
    FROM events
)
SELECT count(*) FILTER (WHERE gap IS NULL OR gap > interval '10 minutes') AS sessions_10_min,
       count(*) FILTER (WHERE gap IS NULL OR gap > interval '30 minutes') AS sessions_30_min,
       count(*) FILTER (WHERE gap IS NULL OR gap > interval '60 minutes') AS sessions_60_min
FROM marked;

-- name: session_summary_30_min
-- question: How many sessions are there, how many events does a session have, and how long
--   does it last (median and longest)?
-- rows: 1
WITH marked AS (
    SELECT visitor_id, event_id, event_time,
           CASE WHEN event_time - lag(event_time) OVER w <= interval '30 minutes'
                THEN 0 ELSE 1 END AS is_new
    FROM events
    WINDOW w AS (PARTITION BY visitor_id ORDER BY event_time, event_id)
),
numbered AS (
    -- a running sum of the "new session" marks numbers each visitor's sessions 1, 2, 3 ...
    SELECT visitor_id, event_time,
           sum(is_new) OVER (PARTITION BY visitor_id ORDER BY event_time, event_id) AS session_no
    FROM marked
),
sessions AS (
    SELECT visitor_id, session_no, min(event_time) AS started_at, max(event_time) AS ended_at,
           count(*) AS events
    FROM numbered
    GROUP BY visitor_id, session_no
)
SELECT count(*)                                                           AS sessions,
       round(avg(events), 2)                                              AS avg_events,
       count(*) FILTER (WHERE events = 1)                                 AS one_event_sessions,
       percentile_cont(0.5) WITHIN GROUP (ORDER BY ended_at - started_at) AS median_length,
       max(ended_at - started_at)                                         AS longest
FROM sessions;

-- name: sessions_by_device
-- question: For each device (the device of a session's first event), how many sessions are
--   there, with how many events on average, and how long is the median session?
-- rows: 3
WITH marked AS (
    SELECT visitor_id, event_id, event_time, device,
           CASE WHEN event_time - lag(event_time) OVER w <= interval '30 minutes'
                THEN 0 ELSE 1 END AS is_new
    FROM events
    WINDOW w AS (PARTITION BY visitor_id ORDER BY event_time, event_id)
),
numbered AS (
    SELECT *, sum(is_new) OVER (PARTITION BY visitor_id ORDER BY event_time, event_id) AS session_no
    FROM marked
),
sessions AS (
    SELECT (array_agg(device ORDER BY event_time, event_id))[1] AS device,
           count(*) AS events, max(event_time) - min(event_time) AS length
    FROM numbered
    GROUP BY visitor_id, session_no
)
SELECT device,
       count(*)                                             AS sessions,
       round(avg(events), 2)                                AS avg_events,
       percentile_cont(0.5) WITHIN GROUP (ORDER BY length)  AS median_length
FROM sessions
GROUP BY device
ORDER BY sessions DESC;

-- name: visitors_with_3_day_streak
-- question: Which visitors were active on at least three days in a row, and what was the
--   longest streak of each?
-- rows: 8980
WITH days AS (
    -- one row per visitor and active day
    SELECT DISTINCT visitor_id, (event_time AT TIME ZONE 'America/Sao_Paulo')::date AS d
    FROM events
),
islands AS (
    -- day minus row number: the same date for every day of one streak (gaps and islands)
    SELECT visitor_id, d, d - (row_number() OVER (PARTITION BY visitor_id ORDER BY d))::int AS island
    FROM days
),
streaks AS (
    SELECT visitor_id, count(*) AS days FROM islands GROUP BY visitor_id, island
)
SELECT visitor_id, max(days) AS longest_streak
FROM streaks
GROUP BY visitor_id
HAVING max(days) >= 3
ORDER BY longest_streak DESC, visitor_id;

-- name: longest_streaks
-- question: Which ten streaks of active days in a row were the longest, whose were they, and
--   when did they start and end?
-- rows: 10
WITH days AS (
    SELECT DISTINCT visitor_id, (event_time AT TIME ZONE 'America/Sao_Paulo')::date AS d
    FROM events
),
islands AS (
    SELECT visitor_id, d, d - (row_number() OVER (PARTITION BY visitor_id ORDER BY d))::int AS island
    FROM days
)
SELECT visitor_id, min(d) AS first_day, max(d) AS last_day, count(*) AS days
FROM islands
GROUP BY visitor_id, island
ORDER BY days DESC, first_day, visitor_id
LIMIT 10;

-- name: peak_concurrent_sessions
-- question: What was the largest number of sessions open at the same moment, and when was it
--   first reached?
-- rows: 1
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
),
sessions AS (
    SELECT min(event_time) AS started_at, max(event_time) AS ended_at
    FROM numbered
    GROUP BY visitor_id, session_no
),
changes AS (
    -- the event sweep: +1 when a session starts, -1 when it ends
    SELECT started_at AS t, +1 AS change FROM sessions
    UNION ALL
    SELECT ended_at, -1 FROM sessions
),
running AS (
    -- at the same moment, starts (+1) go before ends (-1): the sessions are closed intervals
    SELECT t, sum(change) OVER (ORDER BY t, change DESC ROWS UNBOUNDED PRECEDING) AS open_sessions
    FROM changes
)
SELECT t AS moment, t AT TIME ZONE 'America/Sao_Paulo' AS shop_time, open_sessions
FROM running
ORDER BY open_sessions DESC, t
LIMIT 1;

-- name: daily_peak_concurrent_sessions
-- question: On each day, what was the largest number of sessions open at the same moment?
-- rows: 119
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
),
sessions AS (
    SELECT min(event_time) AS started_at, max(event_time) AS ended_at
    FROM numbered
    GROUP BY visitor_id, session_no
),
changes AS (
    SELECT started_at AS t, +1 AS change FROM sessions
    UNION ALL
    SELECT ended_at, -1 FROM sessions
),
running AS (
    SELECT t, sum(change) OVER (ORDER BY t, change DESC ROWS UNBOUNDED PRECEDING) AS open_sessions
    FROM changes
)
SELECT (t AT TIME ZONE 'America/Sao_Paulo')::date AS shop_day, max(open_sessions) AS peak
FROM running
GROUP BY 1
ORDER BY 1;

-- name: busy_periods_and_quiet_gaps
-- question: Merge all overlapping sessions into busy periods, in which at least one session is
--   open. How many busy periods are there, and which ten quiet gaps between them were the
--   longest?
-- rows: 10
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
),
sessions AS (
    SELECT min(event_time) AS started_at, max(event_time) AS ended_at
    FROM numbered
    GROUP BY visitor_id, session_no
),
reached AS (
    -- reach: the latest end among all sessions that started earlier (in this order)
    SELECT started_at, ended_at,
           max(ended_at) OVER (ORDER BY started_at, ended_at
                               ROWS BETWEEN UNBOUNDED PRECEDING AND 1 PRECEDING) AS reach
    FROM sessions
),
periods_numbered AS (
    -- a new busy period starts when a session begins after everything earlier has ended
    SELECT started_at, ended_at,
           sum(CASE WHEN started_at <= reach THEN 0 ELSE 1 END)
               OVER (ORDER BY started_at, ended_at ROWS UNBOUNDED PRECEDING) AS period
    FROM reached
),
periods AS (
    SELECT min(started_at) AS busy_from, max(ended_at) AS busy_to
    FROM periods_numbered
    GROUP BY period
),
quiet AS (
    SELECT busy_to AS quiet_from, lead(busy_from) OVER (ORDER BY busy_from) AS quiet_to
    FROM periods
)
SELECT quiet_from AT TIME ZONE 'America/Sao_Paulo' AS quiet_from_shop_time,
       quiet_to   AT TIME ZONE 'America/Sao_Paulo' AS quiet_to_shop_time,
       quiet_to - quiet_from                       AS quiet_for,
       (SELECT count(*) FROM periods)              AS busy_periods
FROM quiet
WHERE quiet_to IS NOT NULL
ORDER BY quiet_for DESC
LIMIT 10;
