-- 03_daylight_saving.sql: Brazil's summer time in the Olist years, and what it does to the data.
--
-- How to run it, from the project folder (~/orbit). It reads only the real Olist orders, so
-- it works without the table events:
--
--     docker exec -i orbit-postgres psql -U orbit -d orbit \
--         < sql/045-time-dates-and-missing-days/03_daylight_saving.sql
--
-- The file only reads: nothing in the database changes. It takes a few seconds.
--
-- What this file does:
--   1. Shows the clocks of Sao Paulo and Manaus at the same moment in January 2018, in July
--      2018 and in January 2026: 2 hours apart, then 1 hour, then 1 hour.
--   2. Lists every change of Sao Paulo's clock from 2016 to 2026, as the time zone database
--      of this server knows them: the last one is in February 2019.
--   3. Counts the Olist orders placed during summer time, and what a fixed offset of
--      3 hours does to them.
--   4. Shows the sign trap: '-03:00' written as a time zone NAME means 3 hours AHEAD of UTC.
--   5. Looks at the two odd nights: the hour that did not exist (15 October 2017) and the hour
--      that happened twice (17 February 2018).
--   6. Builds a spine of shop days as ranges of moments: a day of 23 hours and a day of 25,
--      and a trap of generate_series with a time zone.
--
-- Words used below:
--   UTC              the world's reference clock; it never moves for summer
--   daylight saving time (DST), or summer time   moving the clocks one hour forward in summer
--                    and back in autumn. Brazil's south and southeast did it every year
--                    until 2019: in summer Sao Paulo was UTC-2, in winter UTC-3. Manaus has
--                    not done it since 1994. A decree of 25 April 2019 (No. 9,772) ended it.
--   offset           how far a clock is from UTC, such as -03:00
--   time zone database (tz database)   the public list of every clock change of every
--                    region since 1970 and before, kept by IANA. PostgreSQL and Python read a
--                    copy of it from the operating system; on our server it is version 2026f.
--   timestamp        a wall-clock reading without a time zone; Olist's order times. We read
--                    them as Brasilia time, the clock of Sao Paulo (an assumption: Olist does
--                    not say; the generator of the events makes the same one)
--   timestamptz      a moment, stored in UTC
--   wall AT TIME ZONE 'zone'     a wall-clock reading in that zone -> the moment (timestamptz)
--   moment AT TIME ZONE 'zone'   a moment -> the wall-clock reading in that zone (timestamp)
--   interval         a length of time, such as interval '1 hour'

SET TIME ZONE 'UTC';

\echo '=== 1. Sao Paulo and Manaus at the same moment (15:00 UTC) ==='
SELECT m.moment,
       m.moment AT TIME ZONE 'America/Sao_Paulo' AS sao_paulo_clock,
       m.moment AT TIME ZONE 'America/Manaus'    AS manaus_clock,
       (m.moment AT TIME ZONE 'America/Sao_Paulo') - (m.moment AT TIME ZONE 'America/Manaus')
                                                 AS sao_paulo_ahead_by
FROM (VALUES (timestamptz '2018-01-15 15:00+00'),
             (timestamptz '2018-07-15 15:00+00'),
             (timestamptz '2026-01-15 15:00+00')) AS m(moment);

\echo '=== 2. Every change of Sao Paulo clock, 2016 to 2026 ==='
-- One row per hour (about 96,000 hours), the offset of each hour, and LAG to find the hours
-- where the offset is different from the hour before.
WITH hours AS (
    SELECT g.t AS moment,
           (g.t AT TIME ZONE 'America/Sao_Paulo') - (g.t AT TIME ZONE 'UTC') AS utc_offset
    FROM generate_series(timestamptz '2016-01-01 00:00+00', timestamptz '2027-01-01 00:00+00',
                         interval '1 hour') AS g(t)
),
changes AS (
    SELECT moment, utc_offset, lag(utc_offset) OVER (ORDER BY moment) AS offset_before
    FROM hours
)
SELECT moment                                   AS change_at_utc,
       moment AT TIME ZONE 'America/Sao_Paulo'  AS new_wall_clock,
       offset_before,
       utc_offset                               AS offset_after
FROM changes
WHERE utc_offset <> offset_before
ORDER BY moment;

\echo '=== 3. Olist orders placed on summer time, and a fixed offset of 3 hours ==='
-- Right: read each order time on Sao Paulo's clock with the NAMED zone; the database looks up
-- the offset that held on that date. Wrong: add 3 hours to every order (a fixed offset).
WITH o AS (
    SELECT order_purchase_timestamp                                   AS wall_clock,
           order_purchase_timestamp AT TIME ZONE 'America/Sao_Paulo'  AS named_zone,
           order_purchase_timestamp + interval '3 hours'              AS fixed_offset_utc
    FROM orders
)
SELECT count(*)                                                        AS orders,
       count(*) FILTER (WHERE named_zone <> fixed_offset_utc AT TIME ZONE 'UTC')
                                                                       AS one_hour_off,
       count(*) FILTER (WHERE (named_zone AT TIME ZONE 'UTC')::date <> fixed_offset_utc::date)
                                                                       AS on_another_utc_date
FROM o;

\echo '=== 4. The sign trap of a time zone written as a number ==='
-- The same wall-clock reading, 12:00 on 15 July 2018, read on three "clocks". Only the named
-- zone and the interval give 15:00 UTC; the strings are POSIX-style names, whose sign means
-- the opposite: '-03:00' as a name is 3 hours EAST of UTC.
SELECT timestamp '2018-07-15 12:00' AT TIME ZONE 'America/Sao_Paulo'  AS named_zone,
       timestamp '2018-07-15 12:00' AT TIME ZONE INTERVAL '-03:00'    AS interval_minus_3,
       timestamp '2018-07-15 12:00' AT TIME ZONE '-03:00'             AS string_minus_3,
       timestamp '2018-07-15 12:00' AT TIME ZONE 'UTC-3'              AS string_utc_minus_3;

\echo '=== 5. The hour that did not exist, and the hour that happened twice ==='
-- On Sunday 15 October 2017 the clocks of Sao Paulo jumped from 00:00 to 01:00. Orders per
-- hour of that night: there is no row for 00:00.
SELECT date_trunc('hour', order_purchase_timestamp) AS hour, count(*) AS orders
FROM orders
WHERE order_purchase_timestamp >= '2017-10-14 21:00' AND order_purchase_timestamp < '2017-10-15 04:00'
GROUP BY 1 ORDER BY 1;
-- Is an empty hour rare at that time of night? Count the nights from September to November
-- 2017 on which nobody ordered between 00:00 and 01:00.
SELECT count(*) AS nights,
       count(*) FILTER (WHERE n = 0) AS nights_without_an_order_from_0_to_1
FROM (SELECT g.d,
             (SELECT count(*) FROM orders
              WHERE order_purchase_timestamp >= g.d
                AND order_purchase_timestamp <  g.d + interval '1 hour') AS n
      FROM generate_series(timestamp '2017-09-01', timestamp '2017-11-30', interval '1 day') AS g(d)
     ) AS nights;
-- On Sunday 18 February 2018 at 00:00 the clocks went back to 23:00 on Saturday the 17th: the
-- hour from 23:00 to 24:00 happened twice. Its orders, and the moment PostgreSQL gives them.
SELECT order_purchase_timestamp                                   AS wall_clock,
       order_purchase_timestamp AT TIME ZONE 'America/Sao_Paulo'  AS moment_postgresql_picks
FROM orders
WHERE order_purchase_timestamp >= '2018-02-17 23:00' AND order_purchase_timestamp < '2018-02-18 00:00'
ORDER BY 1 LIMIT 3;
SELECT count(*) AS orders_in_the_doubled_hour
FROM orders
WHERE (order_purchase_timestamp >= '2018-02-17 23:00' AND order_purchase_timestamp < '2018-02-18 00:00')
   OR (order_purchase_timestamp >= '2017-02-18 23:00' AND order_purchase_timestamp < '2017-02-19 00:00');

\echo '=== 6. A spine of shop days as ranges of moments, around the two clock changes ==='
-- Step 1: a spine of local dates (timestamps at 00:00, no time zone). Step 2: each local
-- midnight AT TIME ZONE the shop's zone gives the moment the day starts, and the next
-- midnight gives the moment it ends. A day is the range [start, end): its length is not
-- always 24 hours. Brazil moved its clocks AT midnight, so on 15 October 2017 there was no
-- 00:00: PostgreSQL reads it with the offset from before the jump (-03), which is 03:00 UTC,
-- the moment the clocks jumped to 01:00.
SELECT g.d::date                                                       AS shop_day,
       g.d AT TIME ZONE 'America/Sao_Paulo'                            AS starts_at_utc,
       (g.d + interval '1 day') AT TIME ZONE 'America/Sao_Paulo'       AS ends_at_utc,
       round(extract(epoch FROM ((g.d + interval '1 day') AT TIME ZONE 'America/Sao_Paulo')
                        - (g.d AT TIME ZONE 'America/Sao_Paulo')) / 3600, 1) AS hours
FROM generate_series(timestamp '2017-10-14', timestamp '2017-10-16', interval '1 day') AS g(d)
UNION ALL
SELECT g.d::date,
       g.d AT TIME ZONE 'America/Sao_Paulo',
       (g.d + interval '1 day') AT TIME ZONE 'America/Sao_Paulo',
       round(extract(epoch FROM ((g.d + interval '1 day') AT TIME ZONE 'America/Sao_Paulo')
                        - (g.d AT TIME ZONE 'America/Sao_Paulo')) / 3600, 1)
FROM generate_series(timestamp '2018-02-16', timestamp '2018-02-18', interval '1 day') AS g(d)
ORDER BY 1;

-- The other way: generate_series over moments with a fourth argument, the zone (PostgreSQL
-- 16 and newer), steps one day on the clock of that zone. It works across the February
-- change, but after the missing midnight of 15 October 2017 it lands on 01:00 and STAYS
-- there: from then on every row is 01:00 on the shop's clock, not midnight.
SELECT g.t                                   AS moment,
       g.t AT TIME ZONE 'America/Sao_Paulo'  AS shop_clock
FROM generate_series(timestamptz '2017-10-13 00:00-03', timestamptz '2017-10-17 12:00-02',
                     interval '1 day', 'America/Sao_Paulo') AS g(t);
