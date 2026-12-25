-- 04_range_join.sql: did the visitor pay within ten minutes of the click?
--
-- How to run it, from the project folder (~/orbit), after `uv run python -m orbit.data.visits`
-- (the table events is made by that script, 'Product metrics: active users, retention, churn'):
--
--     docker exec -i orbit-postgres psql -U orbit -d orbit \
--         < sql/045-time-dates-and-missing-days/04_range_join.sql
--
-- The file only reads: nothing in the database changes. It takes a few seconds. The slow
-- ways are only EXPLAINed here (planned, not run); time_queries.py in this folder times them.
--
-- What this file does:
--   1. Shows one buyer: which of their page views were followed by a payment within ten
--      minutes.
--   2. Answers the question for all 2,094,359 page views with EXISTS (a semi-join): each page
--      view is counted once.
--   3. Answers it with a JOIN instead, and shows the fan-out: a page view followed by two
--      payments becomes two rows.
--   4. Forgets the condition "the same visitor": every page view of anyone meets every
--      payment of anyone in the ten minutes after it. 52,471 pairs become 4,280,787.
--   5. Shows, with EXPLAIN, why the way the time condition is written decides whether the
--      index can help.
--   6. Asks the question the other way round: which payments had a page view in the ten
--      minutes before?
--
-- Words used below:
--   click          here a page view: the visitor clicked to open a product's page
--   range join     a join whose condition is a range ("between this moment and ten minutes
--                  later") instead of "equal"
--   the window     (click, click + 10 minutes]: strictly after the click, and at most ten
--                  minutes after it. Say which ends are included: a payment at exactly
--                  10:00 minutes counts here, one at the same second as the click does not.
--   EXISTS (...)   true if the subquery finds at least one row; the database stops at the
--                  first one. Used in WHERE, PostgreSQL turns it into a semi-join: each row
--                  of the left side is kept at most once, however many partners it has.
--   fan-out        a row repeated once for every partner it has in a join
--                  ('Joins and their traps')
--   interval '10 minutes'   a length of time that can be added to a moment
--   EXPLAIN        prints the plan the database would use, without running the query
--                  ('Indexes and query plans'); "rows=" is its estimate of the rows of a step
--   index          events has an index on (visitor_id, event_time) and one on event_time:
--                  sorted lists that find a range of rows without reading the whole table

SET TIME ZONE 'America/Sao_Paulo';

\echo '=== 1. One buyer: which page views were followed by a payment within 10 minutes? ==='
SELECT v.event_id,
       v.event_time,
       v.event_type,
       EXISTS (SELECT 1 FROM events AS p
               WHERE p.visitor_id = v.visitor_id
                 AND p.event_type = 'payment'
                 AND p.event_time >  v.event_time
                 AND p.event_time <= v.event_time + interval '10 minutes') AS paid_within_10_min
FROM events AS v
WHERE v.visitor_id = '0034c76b7e6a17d738375b99afc2f01e' AND v.event_type = 'page_view'
ORDER BY v.event_time;

\echo '=== 2. All page views, with EXISTS: each page view counted once ==='
-- question: How many page views were followed by a payment of the same visitor within ten
--   minutes?
SELECT count(*) AS page_views_followed_by_a_payment
FROM events AS v
WHERE v.event_type = 'page_view'
  AND EXISTS (SELECT 1 FROM events AS p
              WHERE p.visitor_id = v.visitor_id
                AND p.event_type = 'payment'
                AND p.event_time >  v.event_time
                AND p.event_time <= v.event_time + interval '10 minutes');
SELECT count(*) AS all_page_views FROM events WHERE event_type = 'page_view';

\echo '=== 3. The same with a JOIN: pairs, not page views ==='
SELECT count(*)                   AS pairs,
       count(DISTINCT v.event_id) AS page_views,
       count(DISTINCT p.event_id) AS payments
FROM events AS v
JOIN events AS p
  ON p.visitor_id = v.visitor_id
 AND p.event_type = 'payment'
 AND p.event_time >  v.event_time
 AND p.event_time <= v.event_time + interval '10 minutes'
WHERE v.event_type = 'page_view';
-- Where do the extra pairs come from? One visitor paid two orders at the same second (Olist
-- splits a basket with two sellers into two orders), so each page view before it meets two
-- payments.
SELECT event_id, event_time, event_type, left(order_id, 8) AS order_id
FROM events
WHERE visitor_id = 'f55f5b958b01f7040f6f42c0abaca6f4'
  AND event_time >= timestamptz '2018-04-03 18:20-03' AND event_time < timestamptz '2018-04-03 18:30-03'
ORDER BY event_time, event_id;

\echo '=== 4. Forgetting "the same visitor": the join blows up ==='
-- The time condition is written with v.event_time alone on one side (see part 5).
SELECT count(*) AS pairs_of_anyone_with_anyone
FROM events AS v
JOIN events AS p
  ON p.event_type = 'payment'
 AND v.event_time >= p.event_time - interval '10 minutes'
 AND v.event_time <  p.event_time
WHERE v.event_type = 'page_view';

\echo '=== 5. The same condition, written two ways: EXPLAIN only ==='
-- Both plans take each payment and look up page views through the index on event_time; the
-- planner's guess of the rows (about 2.3 billion) is poor in both. Read "Index Cond", the
-- part of the condition the index itself answers.
-- (a) "p.event_time <= v.event_time + interval '10 minutes'": v.event_time is hidden inside a
--     sum, so the index can answer only "before the payment", one end of the range. For each
--     of the 25,442 payments it reads every earlier event of the table and checks the rest
--     in "Filter". It ran for minutes on our server before we stopped it.
EXPLAIN
SELECT count(*)
FROM events AS v
JOIN events AS p
  ON p.event_type = 'payment'
 AND p.event_time >  v.event_time
 AND p.event_time <= v.event_time + interval '10 minutes'
WHERE v.event_type = 'page_view';
-- (b) "v.event_time >= p.event_time - interval '10 minutes'": the indexed column stands
--     alone, so the index finds exactly the ten minutes before each payment (both ends in
--     "Index Cond"). Part 4 ran it in well under a second.
EXPLAIN
SELECT count(*)
FROM events AS v
JOIN events AS p
  ON p.event_type = 'payment'
 AND v.event_time >= p.event_time - interval '10 minutes'
 AND v.event_time <  p.event_time
WHERE v.event_type = 'page_view';

\echo '=== 6. The other way round: payments with a page view in the 10 minutes before ==='
-- question: How many payments had a page view of the same visitor in the ten minutes before
--   them?
SELECT count(*) AS payments,
       count(*) FILTER (WHERE EXISTS (
           SELECT 1 FROM events AS v
           WHERE v.visitor_id = p.visitor_id
             AND v.event_type = 'page_view'
             AND v.event_time >= p.event_time - interval '10 minutes'
             AND v.event_time <  p.event_time)) AS with_a_page_view_in_the_10_minutes_before
FROM events AS p
WHERE p.event_type = 'payment';
