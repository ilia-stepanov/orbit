-- 03_streaks.sql: gaps and islands. Find the visitors who came on at least three days in a
-- row, and the longest streaks of days in a row.
--
-- How to run it, from the project folder (~/orbit), after `uv run python -m orbit.data.visits`:
--
--     docker exec -i orbit-postgres psql -U orbit -d orbit \
--         < sql/044-sessions-streaks-and-overlaps/03_streaks.sql
--
-- The file only reads: nothing in the database changes. It takes about fifteen seconds.
--
-- What this file does:
--   1. Shows the trick on one loyal visitor: day minus row number is the same date for every
--      day of one streak, and changes after every missing day.
--   2. Counts the visitors with a streak of at least 3 days, and the streaks themselves.
--   3. Lists the longest streaks.
--   4. Counts the same visitors with a second method, LAG over two rows, to check step 2.
--   5. A histogram of streak lengths, and the days on which the most 3-day streaks end:
--      the day before a day without events, and the last day of the data.
--
-- Words used below:
--   active day   a day (on the shop's clock, Brasilia time) on which a visitor has an event
--   streak       days in a row on which a visitor was active, with no day missing
--   gaps and islands   the name of this kind of task: the active days are islands, the
--                missing days are gaps (water) between them, and we look for the islands
--   ROW_NUMBER() OVER (PARTITION BY v ORDER BY d)   numbers the rows of each visitor 1, 2, 3
--                ... in the order of d ('Window functions: ranking')
--   date - integer   in PostgreSQL, a date minus a whole number of days is a date:
--                date '2018-05-20' - 3 is 2018-05-17
--   island       here: the date (day - row number), the same for every day of one streak
--   LAG(d, 2)    the value of d two rows back: for "three days in a row", the day two active
--                days before must be exactly two calendar days before
--   AT TIME ZONE 'America/Sao_Paulo'   reads the UTC moment on the shop's clock

\echo '=== 1. The trick on one visitor: day - row_number is constant inside a streak ==='
WITH days AS (
    SELECT DISTINCT (event_time AT TIME ZONE 'America/Sao_Paulo')::date AS d
    FROM events
    WHERE visitor_id = 'v0091220'
)
SELECT d,
       row_number() OVER (ORDER BY d)                AS rn,
       d - (row_number() OVER (ORDER BY d))::int     AS island
FROM days
WHERE d BETWEEN date '2018-05-17' AND date '2018-06-14'
ORDER BY d;

\echo '=== 2. Visitors with a streak of at least 3 days ==='
-- question: Which visitors were active on at least three days in a row? (How many?)
WITH days AS (
    -- one row per visitor and active day: DISTINCT folds many events of a day into one row
    SELECT DISTINCT visitor_id, (event_time AT TIME ZONE 'America/Sao_Paulo')::date AS d
    FROM events
),
islands AS (
    -- the same "island" date for every day of one streak of one visitor
    SELECT visitor_id, d, d - (row_number() OVER (PARTITION BY visitor_id ORDER BY d))::int AS island
    FROM days
),
streaks AS (
    -- one row per streak: its first and last day and its length in days
    SELECT visitor_id, min(d) AS first_day, max(d) AS last_day, count(*) AS days
    FROM islands
    GROUP BY visitor_id, island
)
SELECT count(*)                                            AS streaks,
       count(*) FILTER (WHERE days >= 3)                   AS streaks_of_3_or_more,
       count(DISTINCT visitor_id) FILTER (WHERE days >= 3) AS visitors_with_3_in_a_row,
       count(DISTINCT visitor_id)                          AS all_visitors
FROM streaks;

\echo '=== 3. The longest streaks ==='
-- question: Which visitors had the longest streaks of active days in a row?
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
LIMIT 6;

\echo '=== 4. Check with another method: the active day two rows back is two days back ==='
WITH days AS (
    SELECT DISTINCT visitor_id, (event_time AT TIME ZONE 'America/Sao_Paulo')::date AS d
    FROM events
),
looked_back AS (
    SELECT visitor_id, d, lag(d, 2) OVER (PARTITION BY visitor_id ORDER BY d) AS two_back
    FROM days
)
SELECT count(DISTINCT visitor_id) AS visitors_with_3_in_a_row
FROM looked_back
WHERE d - two_back = 2;   -- d, d-1 and d-2 are all active days

\echo '=== 5a. How long are the streaks? ==='
WITH days AS (
    SELECT DISTINCT visitor_id, (event_time AT TIME ZONE 'America/Sao_Paulo')::date AS d
    FROM events
),
islands AS (
    SELECT visitor_id, d, d - (row_number() OVER (PARTITION BY visitor_id ORDER BY d))::int AS island
    FROM days
),
streaks AS (
    SELECT count(*) AS days FROM islands GROUP BY visitor_id, island
)
SELECT CASE WHEN days <= 7 THEN days::text ELSE '8+' END AS days_in_a_row,
       count(*)                                          AS streaks
FROM streaks
GROUP BY 1
ORDER BY min(days);

\echo '=== 5b. The days on which the most 3-day streaks end ==='
WITH days AS (
    SELECT DISTINCT visitor_id, (event_time AT TIME ZONE 'America/Sao_Paulo')::date AS d
    FROM events
),
islands AS (
    SELECT visitor_id, d, d - (row_number() OVER (PARTITION BY visitor_id ORDER BY d))::int AS island
    FROM days
),
streaks AS (
    SELECT max(d) AS last_day, count(*) AS days FROM islands GROUP BY visitor_id, island
)
SELECT last_day, count(*) AS streaks_of_3_or_more_ending
FROM streaks
WHERE days >= 3
GROUP BY last_day
ORDER BY 2 DESC
LIMIT 5;
