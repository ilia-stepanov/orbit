-- clean_views.sql: the product of 'Messy data in SQL'. Two views that the rest of Orbit reads.
--
-- How to run it, from the project folder (~/orbit), after the made-up contacts exist
-- (uv run python -m orbit.data.contacts):
--
--     docker exec -i orbit-postgres psql -U orbit -d orbit -v ON_ERROR_STOP=1 -1 \
--         < sql/046-messy-data-in-sql/clean_views.sql
--
-- (-v ON_ERROR_STOP=1 stops at the first error; -1 runs the whole file as one transaction.)
-- Running it twice is safe: CREATE OR REPLACE VIEW replaces a view with the same columns.
-- To remove both: DROP VIEW contacts_clean, unusual_days;
--
-- What it does:
--   1. contacts_clean: one tidy row for each row of the made-up table customer_contacts.
--      The e-mail is cut out of its spaces and tabs and written in small letters; a regular
--      expression says whether it looks like an address; the provider is the part after the
--      @, with mistyped providers repaired; the phone keeps only its digits; the interests
--      become an array without repeats; the newsletter choice, device, channels, city, state
--      and signup day come out of the JSON profile, with "yes" and "no" read as true and
--      false.
--   2. unusual_days: the revenue of every day with sales, the average and the standard
--      deviation of the 28 days before it, the z-score (how many standard deviations the
--      day is away from that average), and a flag for the days more than 3 away.
--
-- Words used below:
--   regular expression   a pattern for text: '^\s+' means "one or more spaces or tabs at
--                        the start"; ~ tests a pattern, regexp_replace replaces what matches
--   LATERAL              a subquery in FROM that may use the columns of the tables to its
--                        left, once per row; here it gives a cleaned value a name
--   ->  and  ->>         take a key out of JSON: -> gives JSON, ->> gives text
--   #>>                  takes a value at a path, such as '{address,city}', as text
--   unnest               turns an array into rows, one per element
--   standard deviation   how far, typically, the values are from their average
--   z-score              (value - average) / standard deviation

-- 1. contacts_clean ---------------------------------------------------------------------------
CREATE OR REPLACE VIEW contacts_clean AS
WITH typos (wrong, fixed) AS (
    -- Mistyped providers and what they should be (the same list as TYPOS in
    -- src/orbit/data/contacts.py).
    VALUES ('gmial.com', 'gmail.com'), ('gmail.con', 'gmail.com'), ('gamil.com', 'gmail.com'),
           ('hotmial.com', 'hotmail.com'), ('hotmail.co', 'hotmail.com'),
           ('yaho.com.br', 'yahoo.com.br'), ('outlok.com', 'outlook.com')
)
SELECT c.contact_id,
       c.person,
       e.email_clean,
       e.email_ok,
       -- The provider: the part after the @ of a good address, repaired if mistyped.
       CASE WHEN e.email_ok THEN coalesce(t.fixed, split_part(e.email_clean, '@', 2)) END
           AS provider,
       -- The phone: digits only; a full Brazilian mobile number is the last 11 of them
       -- (area code + 9 digits). Fewer than 11 digits: the area code is missing.
       CASE WHEN length(p.digits) >= 11 THEN right(p.digits, 11) END AS phone,
       -- The interests: cut at commas, semicolons and slashes, tidied, without repeats.
       i.interests,
       -- The newsletter choice: true/false, or the text "yes"/"no", or not there (NULL).
       CASE jsonb_typeof(c.profile -> 'newsletter')
           WHEN 'boolean' THEN (c.profile ->> 'newsletter')::boolean
           WHEN 'string' THEN lower(c.profile ->> 'newsletter') IN ('yes', 'true')
       END AS newsletter,
       c.profile ->> 'device' AS device,
       ARRAY(SELECT jsonb_array_elements_text(c.profile -> 'channels')) AS channels,
       c.profile #>> '{address,city}' AS city,
       c.profile -> 'address' ->> 'state' AS state,
       (c.profile ->> 'signup')::date AS signup_day,
       c.friends
FROM customer_contacts AS c
-- LATERAL: compute the cleaned address once per row and give it a name.
CROSS JOIN LATERAL (
    SELECT lower(regexp_replace(c.email, '^\s+|\s+$', '', 'g')) AS email_clean
) AS e0
CROSS JOIN LATERAL (
    SELECT e0.email_clean,
           coalesce(e0.email_clean ~ '^[a-z0-9._%+-]+@[a-z0-9.-]+\.[a-z]{2,}$', false) AS email_ok
) AS e
CROSS JOIN LATERAL (SELECT regexp_replace(c.phone, '\D', '', 'g') AS digits) AS p
CROSS JOIN LATERAL (
    -- NULL or '' interests give an empty array, not NULL.
    SELECT coalesce(array_agg(DISTINCT x ORDER BY x), '{}') AS interests
    FROM unnest(regexp_split_to_array(c.interests, '[,;/]')) AS raw (item)
    CROSS JOIN LATERAL (
        -- trim, small letters, spaces inside become underscores: ' Health Beauty' -> health_beauty
        SELECT regexp_replace(lower(trim(raw.item)), '\s+', '_', 'g') AS x
    ) AS tidy
    WHERE tidy.x <> ''
) AS i
LEFT JOIN typos AS t ON t.wrong = split_part(e.email_clean, '@', 2);

COMMENT ON VIEW contacts_clean IS
    'Tidy version of the MADE-UP table customer_contacts (Messy data in SQL)';

-- 2. unusual_days -----------------------------------------------------------------------------
CREATE OR REPLACE VIEW unusual_days AS
WITH daily AS (
    -- Revenue of each day with sales: item prices, all order statuses, no delivery costs.
    SELECT o.order_purchase_timestamp::date AS day, sum(i.price) AS revenue
    FROM orders AS o
    JOIN order_items AS i ON i.order_id = o.order_id
    GROUP BY 1
),
baseline AS (
    -- The 28 calendar days before each day (RANGE counts days, not rows, so a gap in the
    -- data does not stretch the window), without the day itself.
    SELECT day,
           revenue,
           count(*) OVER w AS days_before,
           avg(revenue) OVER w AS mean_before,
           stddev_samp(revenue) OVER w AS sd_before
    FROM daily
    WINDOW w AS (ORDER BY day RANGE BETWEEN INTERVAL '28 days' PRECEDING
                                    AND INTERVAL '1 day' PRECEDING)
)
SELECT day,
       revenue,
       days_before,
       round(mean_before, 2) AS mean_before,
       round(sd_before, 2) AS sd_before,
       round((revenue - mean_before) / NULLIF(sd_before, 0), 2) AS z,
       -- Unusual: at least 20 days of history, and more than 3 standard deviations away.
       coalesce(days_before >= 20
                AND abs(revenue - mean_before) > 3 * sd_before, false) AS is_unusual
FROM baseline;

COMMENT ON VIEW unusual_days IS
    'Daily revenue against the 28 days before it; is_unusual = more than 3 standard deviations away';
