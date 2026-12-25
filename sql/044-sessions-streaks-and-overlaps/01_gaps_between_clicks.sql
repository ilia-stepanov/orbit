-- 01_gaps_between_clicks.sql: before we cut clicks into visits, look at the quiet time
-- between two clicks of the same visitor. The shape of these gaps tells us where to cut.
--
-- How to run it, from the project folder (~/orbit), after `uv run python -m orbit.data.visits`
-- (the script of 'Product metrics: active users, retention, churn' that writes the table
-- events):
--
--     docker exec -i orbit-postgres psql -U orbit -d orbit \
--         < sql/044-sessions-streaks-and-overlaps/01_gaps_between_clicks.sql
--
-- The file only reads: nothing in the database changes. It takes about three seconds.
--
-- What this file does:
--   1. Shows the 9 events of one visitor from the state of Parana (PR), with the gap to the
--      visitor's event before each one.
--   2. Counts all gaps between two events of the same visitor, in buckets (ranges): the same
--      second, under a minute, 1-10 minutes, 10-30 minutes, 30-60 minutes, and longer.
--
-- Words used below:
--   event        one row of the table events: one thing a visitor did at one moment
--   gap          the time between an event and the same visitor's event before it
--   LAG(x) OVER (PARTITION BY v ORDER BY t)   a window function: the value of x in the row
--                BEFORE, among the rows of the same visitor v, in time order. On a visitor's
--                first event there is no row before, and LAG gives NULL ("no value").
--                'Window functions: comparing rows in time' teaches it.
--   interval     PostgreSQL's type for a length of time, such as '00:35:32' (35 min 32 s);
--                one timestamptz minus another gives an interval
--   bucket       one range of a histogram, such as "10 to 30 minutes"
--   SET TIME ZONE   tells psql to show moments on this clock; event_time is stored in UTC
--                (the world's reference clock), the shop's clock is Brasilia time (UTC-3)

SET TIME ZONE 'America/Sao_Paulo';

\echo '=== 1. One visitor, nine clicks, and the gap before each ==='
SELECT event_time,
       event_type,
       device,
       -- the time since this visitor's event before; NULL on the first one
       event_time - lag(event_time) OVER (ORDER BY event_time, event_id) AS gap
FROM events
WHERE visitor_id = '0627ce0efe3310e23f89dece5347fd7c'
ORDER BY event_time, event_id;

\echo '=== 2. All gaps between two events of the same visitor, in buckets ==='
WITH gaps AS (
    -- one row per event that has an event before it (the first event of a visitor has none)
    SELECT event_time - lag(event_time) OVER (PARTITION BY visitor_id
                                              ORDER BY event_time, event_id) AS gap
    FROM events
)
SELECT CASE
           WHEN gap = interval '0'           THEN '0. the same second'
           WHEN gap < interval '1 minute'    THEN '1. under 1 minute'
           WHEN gap <= interval '10 minutes' THEN '2. 1 to 10 minutes'
           WHEN gap <= interval '30 minutes' THEN '3. 10 to 30 minutes'
           WHEN gap <= interval '60 minutes' THEN '4. 30 to 60 minutes'
           WHEN gap <= interval '1 day'      THEN '5. 1 hour to 1 day'
           ELSE                                   '6. more than 1 day'
       END                                                 AS bucket,
       count(*)                                            AS gaps,
       round(100.0 * count(*) / sum(count(*)) OVER (), 2)  AS pct
FROM gaps
WHERE gap IS NOT NULL
GROUP BY 1
ORDER BY 1;
