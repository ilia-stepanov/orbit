-- 2_lists_and_json.sql: unpack lists packed into one cell, use arrays, and read JSON.
--
-- How to run it, from the project folder (~/orbit), after the made-up contacts exist
-- (uv run python -m orbit.data.contacts):
--
--     docker exec -i orbit-postgres psql -U orbit -d orbit < sql/046-messy-data-in-sql/2_lists_and_json.sql
--
-- It only reads. What it does:
--   1. Cuts the typed list of interests of three contacts into an array, then into rows.
--   2. Counts the most common interests over all contacts, before and after tidying them.
--   3. Uses the array of friends: its length, "contains", "overlaps", "is one of".
--   4. Reads the JSON profile: one key, a path, the type of a value, the elements of a list.
--   5. Shows the trap of a value with two types: newsletter true/false and "yes"/"no".
--
-- Words used below:
--   array               a list of values of one type in one cell, written {a,b,c}
--   string_to_array(t, ',')        cuts text at every comma into an array
--   regexp_split_to_array(t, p)    cuts text wherever the pattern p matches
--   unnest(array)       turns an array into rows, one row per element
--   WITH ORDINALITY     adds the position of each element: 1, 2, 3, ...
--   array_agg(x)        the opposite of unnest: collects the values of a group into an array
--   cardinality(a)      the number of elements of an array
--   a @> b              a contains every element of b;  a && b  a and b share an element
--   x = ANY(a)          x is one of the elements of a
--   JSON, jsonb         a text format for nested data; jsonb is PostgreSQL's parsed, binary form
--   ->  and  ->>        take a key out of JSON: -> gives JSON, ->> gives text
--   #>>                 takes the value at a path, such as '{address,city}', as text
--   ?                   does the JSON have this key?
--   jsonb_typeof(j)     the type of a JSON value: object, array, string, number, boolean, null
--   jsonb_array_elements_text(j)   turns a JSON list into rows of text

-- 1. A typed list: text -> array -> rows ---------------------------------------------------------
-- question: What do the interests of contacts 2 and 7 look like as text, as an array and as
--   rows?
SELECT contact_id,
       interests                                  AS typed,
       string_to_array(interests, ',')            AS cut_at_commas,
       regexp_split_to_array(interests, '[,;/]')  AS cut_at_any_separator
FROM customer_contacts
WHERE contact_id IN (2, 7);

SELECT c.contact_id, item.position, item.raw,
       regexp_replace(lower(trim(item.raw)), '\s+', '_', 'g') AS tidy
FROM customer_contacts AS c
CROSS JOIN unnest(regexp_split_to_array(c.interests, '[,;/]'))
     WITH ORDINALITY AS item (raw, position)
WHERE c.contact_id = 7
ORDER BY item.position;

-- 2. The most common interests --------------------------------------------------------------
-- question: Which interests are named most often, if the typed pieces are counted as they are?
SELECT trim(raw) AS interest_as_typed, count(*) AS contacts
FROM customer_contacts
CROSS JOIN unnest(regexp_split_to_array(interests, '[,;/]')) AS raw
GROUP BY 1
ORDER BY 2 DESC
LIMIT 5;
SELECT count(DISTINCT trim(raw)) AS different_as_typed,
       count(DISTINCT regexp_replace(lower(trim(raw)), '\s+', '_', 'g')) AS different_tidy
FROM customer_contacts
CROSS JOIN unnest(regexp_split_to_array(interests, '[,;/]')) AS raw
WHERE trim(raw) <> '';

-- question: Which interests do the most contacts name, after tidying (small letters, no spaces
--   around, spaces inside turned into underscores, each interest counted once per contact)?
SELECT interest, count(*) AS contacts
FROM contacts_clean
CROSS JOIN unnest(interests) AS interest
GROUP BY 1
ORDER BY 2 DESC, 1
LIMIT 8;

-- 3. The array of friends -------------------------------------------------------------------
-- question: How many friends do the contacts have?
SELECT cardinality(friends) AS friends, count(*) AS contacts
FROM customer_contacts
GROUP BY 1
ORDER BY 1;

-- question: What do @>, && and = ANY say about the friends of contact 1?
SELECT friends,
       friends @> ARRAY[877, 1652]  AS has_both_877_and_1652,
       friends && ARRAY[1652, 9999] AS shares_one_with_1652_9999,
       3045 = ANY (friends)          AS knows_3045
FROM customer_contacts
WHERE contact_id = 1;

-- 4. Reading the JSON profile -------------------------------------------------------------------
-- question: What do ->, ->>, #>> and jsonb_typeof give on the profile of contact 1?
SELECT profile -> 'address'               AS address_as_json,
       profile -> 'address' ->> 'city'    AS city_as_text,
       profile #>> '{address,state}'      AS state_by_path,
       profile -> 'channels'              AS channels_as_json,
       jsonb_typeof(profile -> 'channels') AS type_of_channels,
       profile ? 'newsletter'             AS has_newsletter_key
FROM customer_contacts
WHERE contact_id = 1;

-- question: How many contacts can be reached by each channel listed in their profile?
SELECT channel, count(*) AS contacts
FROM customer_contacts
CROSS JOIN jsonb_array_elements_text(profile -> 'channels') AS channel
GROUP BY 1
ORDER BY 2 DESC;

-- question: How many contacts use a mobile device, found with the "contains" operator @>?
SELECT count(*) AS mobile FROM customer_contacts WHERE profile @> '{"device": "mobile"}';

-- 5. One key, two types -----------------------------------------------------------------------
-- question: Which types and values does the key "newsletter" have?
SELECT jsonb_typeof(profile -> 'newsletter') AS json_type,
       profile ->> 'newsletter'              AS as_text,
       count(*)                              AS contacts
FROM customer_contacts
GROUP BY 1, 2
ORDER BY 1, 2;

-- question: How many contacts want the newsletter, counted naively (only true) and counted
--   with "yes" read as true?
SELECT count(*) FILTER (WHERE profile -> 'newsletter' = 'true') AS naive_true,
       count(*) FILTER (WHERE newsletter)                        AS with_yes
FROM customer_contacts
JOIN contacts_clean USING (contact_id);
