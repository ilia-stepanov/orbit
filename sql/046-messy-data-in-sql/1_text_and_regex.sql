-- 1_text_and_regex.sql: cut text apart with string functions and regular expressions.
--
-- How to run it, from the project folder (~/orbit), after the made-up contacts exist
-- (uv run python -m orbit.data.contacts):
--
--     docker exec -i orbit-postgres psql -U orbit -d orbit < sql/046-messy-data-in-sql/1_text_and_regex.sql
--
-- It only reads. What it does:
--   1. Shows a few raw rows of the MADE-UP table customer_contacts.
--   2. Sorts the e-mail addresses into four kinds (NULL, empty, broken, looks like an address)
--      and shows the trap of trim(): it removes spaces, but not tabs.
--   3. Cuts the provider out of three test strings in three ways and compares them.
--   4. Counts the addresses per provider before repairing typos, and finds the "+tags".
--   5. Keeps only the digits of the phone numbers, and counts how many digits are left.
--   6. Looks at real untidy text in the shop: the city names of the table geolocation.
--
-- Words used below:
--   regular expression  a pattern for text. In it: ^ the start, $ the end, . any character,
--                       [a-z] one character from a to z, \d a digit, \D anything but a digit,
--                       \s a space or a tab, + "one or more of the thing before", * "zero or
--                       more", {2,} "two or more", ( ) a group that can be cut out
--   ~  and  ~*          "matches the pattern" (~* ignores capital letters); !~ "does not match"
--   split_part(t, '@', 2)          the second piece of t cut at every @
--   substring(t from 'pattern')    the part of t that the group ( ) of the pattern matches
--   regexp_match(t, 'pattern')     an array of all the groups of the first match, or NULL
--   regexp_replace(t, 'p', 'r', 'g')   replaces every ('g' = global) match of p by r

-- 1. Raw rows ---------------------------------------------------------------------------------
-- question: What do the first rows of the made-up contacts look like?
SELECT contact_id, email, phone, interests
FROM customer_contacts
ORDER BY contact_id
LIMIT 8;

-- 2. Four kinds of e-mail, and the trap of trim() ----------------------------------------------
-- question: How many contacts have no e-mail, an empty one, a broken one, or one that looks
--   like an address?
SELECT CASE
           WHEN email IS NULL THEN '1 NULL'
           WHEN email = '' THEN '2 empty text'
           WHEN lower(regexp_replace(email, '^\s+|\s+$', '', 'g'))
                ~ '^[a-z0-9._%+-]+@[a-z0-9.-]+\.[a-z]{2,}$' THEN '4 looks like an address'
           ELSE '3 broken'
       END AS kind,
       count(*) AS contacts
FROM customer_contacts
GROUP BY 1
ORDER BY 1;

-- question: How many addresses pass the pattern after trim(), and after removing every space
--   and tab at both ends with a regular expression?
SELECT count(*) FILTER (WHERE lower(trim(email)) ~ '^[a-z0-9._%+-]+@[a-z0-9.-]+\.[a-z]{2,}$')
           AS ok_after_trim,
       count(*) FILTER (WHERE lower(regexp_replace(email, '^\s+|\s+$', '', 'g'))
                              ~ '^[a-z0-9._%+-]+@[a-z0-9.-]+\.[a-z]{2,}$') AS ok_after_regexp,
       count(*) FILTER (WHERE email ~ '\t') AS with_a_tab
FROM customer_contacts;

-- question: What do the broken addresses look like?
SELECT email
FROM customer_contacts
WHERE email <> ''
  AND lower(regexp_replace(email, '^\s+|\s+$', '', 'g'))
      !~ '^[a-z0-9._%+-]+@[a-z0-9.-]+\.[a-z]{2,}$'
ORDER BY contact_id
LIMIT 8;

-- 3. Three ways to cut out the provider --------------------------------------------------------
-- question: What do split_part, substring and regexp_match give for a good address, an address
--   with two @ and an address with no @?
SELECT t AS email,
       split_part(t, '@', 2)                 AS split_part,
       substring(t from '@(.+)$')            AS substring,
       (regexp_match(t, '^([^@]+)@(.+)$'))[2] AS regexp_match_2
FROM (VALUES ('ana.silva@gmail.com'), ('ana.silva@@gmail.com'), ('ana.silva at gmail.com'))
     AS test (t);

-- 4. Providers before repair, and +tags ---------------------------------------------------------
-- question: How many good addresses does each provider have, before mistyped providers are
--   repaired?
SELECT split_part(e, '@', 2) AS provider, count(*) AS addresses
FROM customer_contacts
CROSS JOIN LATERAL (SELECT lower(regexp_replace(email, '^\s+|\s+$', '', 'g')) AS e) AS clean
WHERE e ~ '^[a-z0-9._%+-]+@[a-z0-9.-]+\.[a-z]{2,}$'
GROUP BY 1
ORDER BY 2 DESC, 1;

-- question: How many addresses carry a +tag before the @, and what are they without it?
SELECT email,
       regexp_replace(email, '\+[^@]*@', '@') AS without_tag
FROM customer_contacts
WHERE email ~ '\+[^@]*@'
ORDER BY contact_id
LIMIT 5;
SELECT count(*) AS addresses_with_a_tag FROM customer_contacts WHERE email ~ '\+[^@]*@';

-- 5. Phones: keep the digits -------------------------------------------------------------------
-- question: How is the same kind of phone number written, and what is left of it after
--   removing everything that is not a digit?
SELECT DISTINCT ON (regexp_replace(phone, '\d', '#', 'g'))
       regexp_replace(phone, '\d', '#', 'g') AS shape,   -- every digit shown as #
       phone,
       regexp_replace(phone, '\D', '', 'g')  AS digits,
       right(regexp_replace(phone, '\D', '', 'g'), 11) AS last_11
FROM customer_contacts
WHERE phone IS NOT NULL
ORDER BY regexp_replace(phone, '\d', '#', 'g'), contact_id;

-- question: How many digits do the phone numbers have once everything else is removed?
SELECT length(regexp_replace(phone, '\D', '', 'g')) AS digits, count(*) AS contacts
FROM customer_contacts
GROUP BY 1
ORDER BY 1;

-- 6. Real untidy text: city names in geolocation ------------------------------------------------
-- question: How is Sao Paulo written in the table geolocation?
SELECT geolocation_city, count(*) AS rows
FROM geolocation
WHERE geolocation_city ~* '^(s(a|ã)o paulo|sp)$'
GROUP BY 1
ORDER BY 2 DESC;

-- question: How many different city names does geolocation have, and how many are left
--   after the accents are removed?
SELECT count(DISTINCT geolocation_city) AS city_names,
       count(DISTINCT translate(geolocation_city, 'áàâãäéèêëíìîïóòôõöúùûüç',
                                                  'aaaaaeeeeiiiiooooouuuuc')) AS without_accents
FROM geolocation;

-- question: Which city names contain characters that a city name should not have?
SELECT geolocation_city
FROM (SELECT DISTINCT geolocation_city FROM geolocation) AS names
WHERE geolocation_city !~ '^[a-zà-ü '' -]+$'
ORDER BY 1
LIMIT 12;
