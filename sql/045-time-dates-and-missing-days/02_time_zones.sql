-- 02_time_zones.sql: one moment, several clocks. Which day does an event belong to?
--
-- How to run it, from the project folder (~/orbit), after `uv run python -m orbit.data.visits`
-- (the table events is made by that script, 'Product metrics: active users, retention, churn'):
--
--     docker exec -i orbit-postgres psql -U orbit -d orbit \
--         < sql/045-time-dates-and-missing-days/02_time_zones.sql
--
-- The file only reads: nothing in the database changes. It takes about ten seconds.
--
-- What this file does:
--   1. Shows one event of a visitor from Manaus on three clocks: UTC, Sao Paulo, Manaus. On
--      two of them it falls on Monday, on the third on Sunday.
--   2. Counts the events per day twice: by the UTC date and by the shop's date. On UTC days,
--      the outage day 16 May is not empty, and a day appears that the shop never had.
--   3. For the visitors of the states that are 4 or 5 hours behind UTC, compares their own
--      day and hour with the shop's.
--   4. Counts one shop day two ways: by turning every event into a date, and by turning the
--      day into a range of UTC moments. Same answer; the second can use the index.
--
-- Words used below:
--   UTC              Coordinated Universal Time, the world's reference clock. Brazil's clocks
--                    are 2 to 5 hours behind it.
--   time zone        a region that keeps the same clock, named in the time zone database as
--                    Region/City: America/Sao_Paulo (the shop's clock, Brasilia time, UTC-3 in
--                    2018 winter), America/Manaus (UTC-4)
--   timestamptz      PostgreSQL's type for a moment; stored in UTC, shown on the session's
--                    clock with its offset, such as +00 or -03. event_time has this type.
--   timestamp        a date and time WITHOUT a time zone: a reading of some wall clock, but
--                    which one, the value does not say. Olist's order times have this type.
--   AT TIME ZONE     moment AT TIME ZONE 'zone' gives the wall-clock reading of that moment
--                    in that zone (a timestamp); wall_clock AT TIME ZONE 'zone' goes the other
--                    way and gives the moment (a timestamptz)
--   offset           how far a clock is from UTC, such as -03:00 (3 hours behind)
--   shop day         (event_time AT TIME ZONE 'America/Sao_Paulo')::date
--   to_char(x, 'Dy') the short name of the weekday, such as Mon

-- Show moments on the UTC clock in this session, so that what you see does not depend on
-- the settings of your computer.
SET TIME ZONE 'UTC';

\echo '=== 1. One event of a visitor from Amazonas (AM), on three clocks ==='
SELECT event_id,
       event_time                                         AS stored_moment_utc,
       event_time AT TIME ZONE 'America/Sao_Paulo'        AS shop_clock,
       to_char(event_time AT TIME ZONE 'America/Sao_Paulo', 'Dy') AS shop_weekday,
       event_time AT TIME ZONE 'America/Manaus'           AS manaus_clock,
       to_char(event_time AT TIME ZONE 'America/Manaus', 'Dy')    AS manaus_weekday
FROM events
WHERE event_id = 10017;

\echo '=== 2. Events per day: by the UTC date and by the shop date ==='
WITH by_shop_day AS (
    SELECT (event_time AT TIME ZONE 'America/Sao_Paulo')::date AS day, count(*) AS events
    FROM events
    GROUP BY 1
),
by_utc_day AS (
    SELECT (event_time AT TIME ZONE 'UTC')::date AS day, count(*) AS events
    FROM events
    GROUP BY 1
)
SELECT g.d::date                AS day,
       COALESCE(s.events, 0)    AS events_shop_day,
       COALESCE(u.events, 0)    AS events_utc_day
FROM generate_series(timestamp '2018-03-31', timestamp '2018-08-01', interval '1 day') AS g(d)
LEFT JOIN by_shop_day AS s ON s.day = g.d::date
LEFT JOIN by_utc_day  AS u ON u.day = g.d::date
WHERE g.d::date IN ('2018-03-31', '2018-04-01', '2018-05-15', '2018-05-16', '2018-05-17',
                    '2018-07-02', '2018-07-03', '2018-07-04', '2018-07-05',
                    '2018-07-31', '2018-08-01')
ORDER BY 1;

-- How many days, and how many events change their date between the two clocks?
SELECT count(DISTINCT (event_time AT TIME ZONE 'America/Sao_Paulo')::date) AS shop_days,
       count(DISTINCT (event_time AT TIME ZONE 'UTC')::date)               AS utc_days,
       count(*) FILTER (WHERE (event_time AT TIME ZONE 'UTC')::date
                          <> (event_time AT TIME ZONE 'America/Sao_Paulo')::date)
                                                                           AS events_on_another_date,
       count(*)                                                            AS events
FROM events;

\echo '=== 3. Visitors 4 or 5 hours behind UTC: their own day and hour ==='
-- The states with another clock than Sao Paulo's (the zones are those of STATE_TIME_ZONES in
-- src/orbit/data/visits.py). VALUES (...) makes a small table on the spot.
WITH zones (state, zone) AS (
    VALUES ('AM', 'America/Manaus'), ('RO', 'America/Porto_Velho'), ('RR', 'America/Boa_Vista'),
           ('MT', 'America/Cuiaba'), ('MS', 'America/Campo_Grande'), ('AC', 'America/Rio_Branco')
)
SELECT count(*) AS events,
       count(*) FILTER (WHERE (e.event_time AT TIME ZONE z.zone)::date
                          <> (e.event_time AT TIME ZONE 'America/Sao_Paulo')::date)
                AS own_date_differs_from_shop_date
FROM events AS e
JOIN zones AS z ON z.state = e.state;

-- question: At which hour of the day are the visitors from Amazonas (AM) busiest, on their
--   own clock and on the shop's clock?
-- Two small queries in brackets, glued under each other by UNION ALL; each keeps its top row.
(SELECT 'Manaus clock' AS clock,
        extract(hour FROM event_time AT TIME ZONE 'America/Manaus') AS busiest_hour,
        count(*) AS events
 FROM events WHERE state = 'AM'
 GROUP BY 1, 2
 ORDER BY events DESC LIMIT 1)
UNION ALL
(SELECT 'shop clock' AS clock,
        extract(hour FROM event_time AT TIME ZONE 'America/Sao_Paulo') AS busiest_hour,
        count(*) AS events
 FROM events WHERE state = 'AM'
 GROUP BY 1, 2
 ORDER BY events DESC LIMIT 1);

\echo '=== 4. One shop day, counted two ways ==='
-- (a) Turn every event into a shop date, then compare: the database must compute the
--     expression for all 2,254,178 rows, because the index is on event_time itself.
SELECT count(*) AS events_on_14_may
FROM events
WHERE (event_time AT TIME ZONE 'America/Sao_Paulo')::date = date '2018-05-14';
-- (b) Turn the shop day into a range of moments once: from midnight to midnight on the
--     shop's clock. event_time stands alone on one side, so the index on it can be used.
SELECT count(*) AS events_on_14_may
FROM events
WHERE event_time >= timestamp '2018-05-14 00:00' AT TIME ZONE 'America/Sao_Paulo'
  AND event_time <  timestamp '2018-05-15 00:00' AT TIME ZONE 'America/Sao_Paulo';
