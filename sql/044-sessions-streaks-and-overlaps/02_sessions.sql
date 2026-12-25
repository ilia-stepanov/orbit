-- 02_sessions.sql: sessionization. Cut every visitor's clicks into sessions (visits): a new
-- session starts when the visitor was quiet for more than 30 minutes.
--
-- How to run it, from the project folder (~/orbit), after `uv run python -m orbit.data.visits`:
--
--     docker exec -i orbit-postgres psql -U orbit -d orbit \
--         < sql/044-sessions-streaks-and-overlaps/02_sessions.sql
--
-- The file only reads: nothing in the database changes. It takes about twenty seconds.
--
-- What this file does:
--   1. Numbers the sessions of the visitor from Parana under three rules: a new session after
--      10, 30 or 60 quiet minutes. The same nine clicks give 4, 3 and 2 sessions.
--   2. Counts the sessions of all visitors under the three rules. The 30-minute count must be
--      606,021: the number the generator printed.
--   3. Checks the count another way: sessions = visitors + gaps longer than 30 minutes.
--   4. Describes the sessions: how many events, how long, how many have one event only.
--
-- Words used below:
--   session      one sitting of a visitor: their events with no quiet time longer than the
--                gap rule (here 30 minutes) between two of them
--   sessionization   cutting a stream of clicks into sessions
--   gap          the time between an event and the same visitor's event before it
--   LAG(x) OVER w    the value of x in the row before, in the window w; NULL on the first row
--   SUM(x) OVER (PARTITION BY v ORDER BY t)   a running total: for each row, the sum of x
--                over this row and every earlier row of the same visitor ('Window functions:
--                running totals'). Summing a 1 for every "new session" row numbers them.
--   WINDOW w AS (...)   gives a window a name, so that several functions can share it
--   FILTER (WHERE ...)  makes an aggregate count only the rows for which the condition holds
--   percentile_cont(0.5) WITHIN GROUP (ORDER BY x)   the median of x: half below, half above
--   interval     PostgreSQL's type for a length of time

SET TIME ZONE 'America/Sao_Paulo';

\echo '=== 1. Nine clicks, three rules: the session number of each click ==='
-- question: Number the sessions of one visitor under the 10, 30 and 60 minute rules.
WITH marked AS (
    SELECT event_time,
           event_type,
           -- the gap to the click before; NULL on the visitor's first click
           event_time - lag(event_time) OVER (ORDER BY event_time, event_id) AS gap
    FROM events
    WHERE visitor_id = '0627ce0efe3310e23f89dece5347fd7c'
)
SELECT event_time,
       event_type,
       gap,
       -- step 2: a running sum of the "new session" flags gives the session number.
       -- step 1 is inside it: the flag is 1 on the first click or after a long gap, else 0.
       sum(CASE WHEN gap IS NULL OR gap > interval '10 minutes' THEN 1 ELSE 0 END)
           OVER (ORDER BY event_time) AS s10,
       sum(CASE WHEN gap IS NULL OR gap > interval '30 minutes' THEN 1 ELSE 0 END)
           OVER (ORDER BY event_time) AS s30,
       sum(CASE WHEN gap IS NULL OR gap > interval '60 minutes' THEN 1 ELSE 0 END)
           OVER (ORDER BY event_time) AS s60
FROM marked
ORDER BY event_time;

\echo '=== 2. All sessions under three rules (30 minutes must give 606,021) ==='
-- question: How many sessions are there if a new session starts after 10, 30 or 60 quiet
--   minutes?
WITH marked AS (
    SELECT event_time - lag(event_time) OVER (PARTITION BY visitor_id
                                              ORDER BY event_time, event_id) AS gap
    FROM events
)
-- a session starts on every visitor's first event (gap is NULL) and after every long gap
SELECT count(*) FILTER (WHERE gap IS NULL OR gap > interval '10 minutes') AS sessions_10_min,
       count(*) FILTER (WHERE gap IS NULL OR gap > interval '30 minutes') AS sessions_30_min,
       count(*) FILTER (WHERE gap IS NULL OR gap > interval '60 minutes') AS sessions_60_min
FROM marked;

\echo '=== 3. The same count another way: visitors + gaps longer than 30 minutes ==='
WITH marked AS (
    SELECT event_time - lag(event_time) OVER (PARTITION BY visitor_id
                                              ORDER BY event_time, event_id) AS gap
    FROM events
)
SELECT count(*) FILTER (WHERE gap IS NULL)                  AS visitors,
       count(*) FILTER (WHERE gap > interval '30 minutes')  AS long_gaps,
       count(*) FILTER (WHERE gap IS NULL OR gap > interval '30 minutes') AS sessions
FROM marked;

\echo '=== 4. What a session looks like (30-minute rule) ==='
-- question: How many events does a session have, and how long does it last?
WITH marked AS (
    SELECT visitor_id, event_id, event_time,
           CASE WHEN event_time - lag(event_time) OVER w <= interval '30 minutes'
                THEN 0 ELSE 1 END AS is_new   -- also 1 when LAG is NULL: the first event
    FROM events
    WINDOW w AS (PARTITION BY visitor_id ORDER BY event_time, event_id)
),
numbered AS (
    -- the running sum of is_new numbers the sessions of each visitor: 1, 2, 3 ...
    SELECT visitor_id, event_time,
           sum(is_new) OVER (PARTITION BY visitor_id ORDER BY event_time, event_id) AS session_no
    FROM marked
),
sessions AS (
    -- one row per session: its first and last moment and its number of events
    SELECT visitor_id, session_no,
           min(event_time) AS started_at, max(event_time) AS ended_at, count(*) AS events
    FROM numbered
    GROUP BY visitor_id, session_no
)
SELECT count(*)                                                         AS sessions,
       round(avg(events), 2)                                            AS avg_events,
       percentile_cont(0.5) WITHIN GROUP (ORDER BY events)              AS median_events,
       max(events)                                                      AS most_events,
       count(*) FILTER (WHERE events = 1)                               AS one_event_sessions,
       percentile_cont(0.5) WITHIN GROUP (ORDER BY ended_at - started_at) AS median_length,
       max(ended_at - started_at)                                       AS longest,
       max(session_no)                                                  AS most_sessions_of_one_visitor
FROM sessions;
