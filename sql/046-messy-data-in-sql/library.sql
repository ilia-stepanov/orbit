-- library.sql: the questions of 'Messy data in SQL', each with its verified query.
--
-- This file is part of the question library of the phase "Questions in SQL": every question
-- of the shop, in plain English, next to the SQL that answers it and the number of rows that
-- the answer has. Later the assistant learns from these pairs, and is tested on them.
--
-- How to check every query of the library (it runs each one, read-only, and compares the
-- number of rows):
--
--     uv run python -m orbit.data.question_library
--
-- The entries about contacts read the table customer_contacts, which is MADE UP: run
-- `uv run python -m orbit.data.contacts` first, or they fail with "relation does not exist".
-- They use only the table itself, not the views of clean_views.sql.
--
-- The format of one entry (src/orbit/data/question_library.py reads it):
--     -- name: a_short_name_with_underscores      (unique in the whole library)
--     -- question: the question in plain English  (may go on over the next comment lines)
--     -- rows: the number of rows of the answer, checked by hand once
--     the query, ending with a semicolon
--
-- Words used below: the order value of a category is the sum of the prices of an order's
-- items in that category; the median is the middle value (percentile_cont(0.5)); Tukey's
-- upper fence is Q3 + 1.5 * (Q3 - Q1), with Q1 and Q3 the 25th and 75th percentiles; an
-- unusual day has a revenue more than 3 standard deviations away from the average of the 28
-- days before it; a hash bucket is ('x' || left(md5(key), 8))::bit(32)::bigint % 100.

-- name: median_order_value_per_category
-- question: What is the median order value in each product category, counting for each order
--   only its items in that category?
-- rows: 74
WITH order_category AS (
    SELECT coalesce(t.product_category_name_english, p.product_category_name, '(none)')
               AS category,
           i.order_id,
           sum(i.price) AS order_value
    FROM order_items AS i
    JOIN products AS p ON p.product_id = i.product_id
    LEFT JOIN category_translation AS t ON t.product_category_name = p.product_category_name
    GROUP BY 1, 2
)
SELECT category,
       count(*) AS orders,
       round(percentile_cont(0.5) WITHIN GROUP (ORDER BY order_value)::numeric, 2) AS median,
       round(avg(order_value), 2) AS average
FROM order_category
GROUP BY category
ORDER BY orders DESC, category;

-- name: item_price_percentiles
-- question: What are the 25th, 50th, 75th, 90th and 99th percentiles of the item prices, next
--   to their average?
-- rows: 1
SELECT round(avg(price), 2) AS average,
       percentile_cont(ARRAY[0.25, 0.5, 0.75, 0.9, 0.99]) WITHIN GROUP (ORDER BY price)
           AS p25_p50_p75_p90_p99
FROM order_items;

-- name: price_outliers_per_category
-- question: In each category, how many items cost more than the category's own upper Tukey
--   fence?
-- rows: 74
WITH items AS (
    SELECT coalesce(t.product_category_name_english, p.product_category_name, '(none)')
               AS category,
           i.price
    FROM order_items AS i
    JOIN products AS p ON p.product_id = i.product_id
    LEFT JOIN category_translation AS t ON t.product_category_name = p.product_category_name
),
fences AS (
    SELECT category,
           percentile_cont(0.75) WITHIN GROUP (ORDER BY price)
           + 1.5 * (percentile_cont(0.75) WITHIN GROUP (ORDER BY price)
                    - percentile_cont(0.25) WITHIN GROUP (ORDER BY price)) AS upper_fence
    FROM items
    GROUP BY category
)
SELECT f.category,
       round(f.upper_fence::numeric, 2) AS upper_fence,
       count(*) FILTER (WHERE i.price > f.upper_fence) AS outliers,
       count(*) AS items
FROM items AS i
JOIN fences AS f ON f.category = i.category
GROUP BY f.category, f.upper_fence
ORDER BY outliers DESC, f.category;

-- name: unusual_revenue_days
-- question: On which days was the revenue more than 3 standard deviations away from the
--   average of the 28 days before (with at least 20 of those days having sales)?
-- rows: 10
WITH daily AS (
    SELECT o.order_purchase_timestamp::date AS day, sum(i.price) AS revenue
    FROM orders AS o
    JOIN order_items AS i ON i.order_id = o.order_id
    GROUP BY 1
),
baseline AS (
    SELECT day, revenue,
           count(*) OVER w AS days_before,
           avg(revenue) OVER w AS mean_before,
           stddev_samp(revenue) OVER w AS sd_before
    FROM daily
    WINDOW w AS (ORDER BY day RANGE BETWEEN INTERVAL '28 days' PRECEDING
                                    AND INTERVAL '1 day' PRECEDING)
)
SELECT day, revenue, round(mean_before, 2) AS mean_before,
       round((revenue - mean_before) / sd_before, 2) AS z
FROM baseline
WHERE days_before >= 20 AND abs(revenue - mean_before) > 3 * sd_before
ORDER BY day;

-- name: median_delivery_days_per_state
-- question: For delivered orders, what is the median and the 90th percentile of the days from
--   purchase to delivery, per customer state?
-- rows: 27
SELECT c.customer_state AS state,
       count(*) AS delivered,
       round(percentile_cont(0.5) WITHIN GROUP (ORDER BY extract(epoch FROM
             o.order_delivered_customer_date - o.order_purchase_timestamp) / 86400)::numeric, 1)
           AS median_days,
       round(percentile_cont(0.9) WITHIN GROUP (ORDER BY extract(epoch FROM
             o.order_delivered_customer_date - o.order_purchase_timestamp) / 86400)::numeric, 1)
           AS p90_days
FROM orders AS o
JOIN customers AS c ON c.customer_id = o.customer_id
WHERE o.order_status = 'delivered' AND o.order_delivered_customer_date IS NOT NULL
GROUP BY 1
ORDER BY median_days DESC, state;

-- name: orders_in_the_10pct_hash_sample
-- question: Which orders belong to the reproducible 10% sample, the orders whose id falls into
--   hash buckets 0 to 9?
-- rows: 10063
SELECT order_id, order_status, order_purchase_timestamp
FROM orders
WHERE ('x' || left(md5(order_id), 8))::bit(32)::bigint % 100 < 10
ORDER BY order_id;

-- name: contacts_per_mail_provider
-- question: How many contacts have a valid e-mail address at each mail provider, after removing
--   spaces and tabs, writing it in small letters and repairing mistyped providers?
-- rows: 10
WITH typos (wrong, fixed) AS (
    VALUES ('gmial.com', 'gmail.com'), ('gmail.con', 'gmail.com'), ('gamil.com', 'gmail.com'),
           ('hotmial.com', 'hotmail.com'), ('hotmail.co', 'hotmail.com'),
           ('yaho.com.br', 'yahoo.com.br'), ('outlok.com', 'outlook.com')
),
clean AS (
    SELECT lower(regexp_replace(email, '^\s+|\s+$', '', 'g')) AS email
    FROM customer_contacts
)
SELECT coalesce(t.fixed, split_part(c.email, '@', 2)) AS provider, count(*) AS contacts
FROM clean AS c
LEFT JOIN typos AS t ON t.wrong = split_part(c.email, '@', 2)
WHERE c.email ~ '^[a-z0-9._%+-]+@[a-z0-9.-]+\.[a-z]{2,}$'
GROUP BY 1
ORDER BY contacts DESC, provider;

-- name: contacts_with_broken_email
-- question: Which contacts typed something in the e-mail field that is not a valid address,
--   even after removing spaces and tabs around it?
-- rows: 143
SELECT contact_id, email
FROM customer_contacts
WHERE email <> ''
  AND lower(regexp_replace(email, '^\s+|\s+$', '', 'g'))
      !~ '^[a-z0-9._%+-]+@[a-z0-9.-]+\.[a-z]{2,}$'
ORDER BY contact_id;

-- name: contacts_per_interest
-- question: How many contacts name each interest, after cutting the typed lists at commas,
--   semicolons and slashes and tidying each piece?
-- rows: 64
SELECT interest, count(DISTINCT c.contact_id) AS contacts
FROM customer_contacts AS c
CROSS JOIN unnest(regexp_split_to_array(c.interests, '[,;/]')) AS raw
CROSS JOIN LATERAL (SELECT regexp_replace(lower(trim(raw)), '\s+', '_', 'g') AS interest) AS t
WHERE interest <> ''
GROUP BY interest
ORDER BY contacts DESC, interest;

-- name: newsletter_subscribers_per_device
-- question: Per device in the profile, how many contacts want the newsletter, reading both
--   true and the text "yes" as a yes?
-- rows: 3
SELECT profile ->> 'device' AS device,
       count(*) AS contacts,
       count(*) FILTER (WHERE profile -> 'newsletter' IN ('true', '"yes"')) AS want_newsletter
FROM customer_contacts
GROUP BY 1
ORDER BY contacts DESC;

-- name: people_you_may_know
-- question: For each contact with friends, who is the one person they are not friends with yet
--   who shares the most mutual friends with them (the smallest id among equals)?
-- rows: 4488
WITH edges AS (
    SELECT c.contact_id AS person, friend
    FROM customer_contacts AS c
    CROSS JOIN unnest(c.friends) AS friend
),
candidates AS (
    SELECT a.person, b.person AS other, count(*) AS mutual_friends
    FROM edges AS a
    JOIN edges AS b ON b.friend = a.friend AND b.person <> a.person
    WHERE NOT EXISTS (SELECT 1 FROM edges AS e WHERE e.person = a.person AND e.friend = b.person)
    GROUP BY 1, 2
)
SELECT DISTINCT ON (person) person, other, mutual_friends
FROM candidates
ORDER BY person, mutual_friends DESC, other;

-- name: share_of_contacts_who_bought_an_interest
-- question: Of the contacts who named interests, how many named at least one category they
--   really bought?
-- rows: 1
WITH bought AS (
    SELECT DISTINCT cu.customer_unique_id AS person, t.product_category_name_english AS category
    FROM customers AS cu
    JOIN orders AS o ON o.customer_id = cu.customer_id
    JOIN order_items AS i ON i.order_id = o.order_id
    JOIN products AS p ON p.product_id = i.product_id
    JOIN category_translation AS t ON t.product_category_name = p.product_category_name
),
named AS (
    SELECT DISTINCT c.contact_id, c.person,
           regexp_replace(lower(trim(raw)), '\s+', '_', 'g') AS interest
    FROM customer_contacts AS c
    CROSS JOIN unnest(regexp_split_to_array(c.interests, '[,;/]')) AS raw
    WHERE trim(raw) <> ''
)
SELECT count(DISTINCT n.contact_id) AS contacts_with_interests,
       count(DISTINCT n.contact_id) FILTER (WHERE b.person IS NOT NULL) AS named_one_they_bought
FROM named AS n
LEFT JOIN bought AS b ON b.person = n.person AND b.category = n.interest;
