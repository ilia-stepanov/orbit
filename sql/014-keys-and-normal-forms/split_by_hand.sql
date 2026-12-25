-- split_by_hand.sql: one messy sheet of the shop, its three anomalies, and the same data
-- split into third normal form by hand, with keys that the database checks.
--
-- How to run it, from the project folder (~/orbit), with the database container running:
--     docker exec -i orbit-postgres psql -U orbit -d orbit < sql/014-keys-and-normal-forms/split_by_hand.sql
-- It changes nothing that stays: every table here is TEMPORARY (PostgreSQL deletes it when
-- psql disconnects, at the end of the file), and every change is inside BEGIN ... ROLLBACK.
-- Two commands are refused on purpose (steps 4 and 6): the ERROR lines are expected.
--
-- What this file does:
--     1. Builds "the sheet": one wide row per order item, with the order, the customer's
--        city, the product's category in Portuguese and English, and the seller's city.
--     2. Counts how often the sheet repeats one fact: the busiest seller's city.
--     3. The update anomaly: "the seller moved" changes 2,033 rows, and a half-done change
--        leaves one seller in two cities.
--     4. The insertion and deletion anomalies: a new seller cannot be written down before
--        their first sale, and deleting a sale can delete the only copy of a seller's city.
--     5. Splits the sheet into five tables in third normal form, with primary and foreign keys.
--     6. The same changes on the split tables: one row, and a new seller is no problem.
--     7. Joins the five tables back and compares with the sheet: nothing lost, nothing new.
--
-- Words used below:
--     TEMPORARY TABLE  a table that lives only until this psql session ends
--     PRIMARY KEY      the column(s) whose value names exactly one row; refuses repeats
--     FOREIGN KEY      a column whose values must exist as the key of another table
--     BEGIN / ROLLBACK start a transaction / throw all its changes away
--     EXCEPT ALL       the rows of the first query that are not in the second, repeats counted
--     functional dependency   "A decides B": one value of A always comes with one value of B

\pset null 'NULL'

-- Step 1. The sheet: what a spreadsheet export of the shop looks like. 112,650 rows.
CREATE TEMPORARY TABLE sheet AS
SELECT i.order_id, i.order_item_id,
       o.order_status, o.order_purchase_timestamp,
       c.customer_city, c.customer_state,
       i.product_id, p.product_category_name, t.product_category_name_english,
       i.seller_id, s.seller_city, s.seller_state,
       i.price
FROM order_items i
JOIN orders o USING (order_id)
JOIN customers c USING (customer_id)
JOIN products p USING (product_id)
JOIN sellers s USING (seller_id)
LEFT JOIN category_translation t USING (product_category_name);

-- One item is named by its order and its number inside the order: the sheet's key.
ALTER TABLE sheet ADD PRIMARY KEY (order_id, order_item_id);

-- Step 2. Redundancy: the same fact written again and again. The busiest seller's city
-- stands on 2,033 rows; over the whole sheet, a seller's city is written 36 times on average.
SELECT seller_id, seller_city, seller_state, count(*) AS rows_with_this_city
FROM sheet
GROUP BY seller_id, seller_city, seller_state
ORDER BY count(*) DESC
LIMIT 3;

SELECT count(*) AS rows, count(DISTINCT seller_id) AS sellers,
       round(count(*)::numeric / count(DISTINCT seller_id), 1) AS city_copies_per_seller
FROM sheet;

-- Step 3a. The update anomaly. The busiest seller moves to Campinas: the sheet must change
-- every row that mentions them. psql prints UPDATE 2033.
BEGIN;
UPDATE sheet SET seller_city = 'campinas'
WHERE seller_id = '6560211a19b47992c3666cc44a7e94c0';
ROLLBACK;

-- Step 3b. A change made only where someone looked: here, only the rows of 2018. Now the
-- sheet says the same seller is in two cities at once, and nothing stopped it.
BEGIN;
UPDATE sheet SET seller_city = 'campinas'
WHERE seller_id = '6560211a19b47992c3666cc44a7e94c0'
  AND order_purchase_timestamp >= '2018-01-01';
SELECT seller_city, count(*) AS rows
FROM sheet
WHERE seller_id = '6560211a19b47992c3666cc44a7e94c0'
GROUP BY seller_city;
ROLLBACK;

-- Step 4a. The insertion anomaly. A new seller signs up today and has sold nothing yet.
-- The sheet has no row for them without an order item: the key (order_id, order_item_id)
-- cannot be empty. Expected: ERROR ... null value in column "order_id" ...
INSERT INTO sheet (seller_id, seller_city, seller_state)
VALUES ('a-new-seller', 'curitiba', 'PR');

-- Step 4b. The deletion anomaly. 509 sellers appear on exactly one row. Delete that one
-- sale (a mistaken order, say) and the shop forgets that the seller exists, and where.
SELECT count(*) AS sellers_on_one_row
FROM (SELECT seller_id FROM sheet GROUP BY seller_id HAVING count(*) = 1) AS once;

-- Step 5. The split into third normal form. One table per thing the sheet talks about,
-- each fact in exactly one place, linked by keys:
--     part_order_items  (order_id, order_item_id) -> product_id, seller_id, price
--     part_orders       order_id -> status, date, customer's city and state
--     part_products     product_id -> category
--     part_categories   category -> English name
--     part_sellers      seller_id -> city and state
-- SELECT DISTINCT writes each fact once. The tables that are pointed to come first.
CREATE TEMPORARY TABLE part_sellers AS
SELECT DISTINCT seller_id, seller_city, seller_state FROM sheet;
ALTER TABLE part_sellers ADD PRIMARY KEY (seller_id);

-- "No category" is not a category, so it gets no row here: a primary key cannot be NULL.
-- The 2 categories without an English name do get a row, with a NULL English name.
CREATE TEMPORARY TABLE part_categories AS
SELECT DISTINCT product_category_name, product_category_name_english
FROM sheet
WHERE product_category_name IS NOT NULL;
ALTER TABLE part_categories ADD PRIMARY KEY (product_category_name);

-- A product without a category keeps NULL here; a foreign key allows NULL ("points nowhere").
CREATE TEMPORARY TABLE part_products AS
SELECT DISTINCT product_id, product_category_name FROM sheet;
ALTER TABLE part_products ADD PRIMARY KEY (product_id);
ALTER TABLE part_products ADD FOREIGN KEY (product_category_name)
    REFERENCES part_categories (product_category_name);

CREATE TEMPORARY TABLE part_orders AS
SELECT DISTINCT order_id, order_status, order_purchase_timestamp, customer_city, customer_state
FROM sheet;
ALTER TABLE part_orders ADD PRIMARY KEY (order_id);

CREATE TEMPORARY TABLE part_order_items AS
SELECT order_id, order_item_id, product_id, seller_id, price FROM sheet;
ALTER TABLE part_order_items ADD PRIMARY KEY (order_id, order_item_id);
ALTER TABLE part_order_items ADD FOREIGN KEY (order_id) REFERENCES part_orders (order_id);
ALTER TABLE part_order_items ADD FOREIGN KEY (product_id) REFERENCES part_products (product_id);
ALTER TABLE part_order_items ADD FOREIGN KEY (seller_id) REFERENCES part_sellers (seller_id);

-- How many rows each table got: every fact once.
SELECT 'part_order_items' AS part, count(*) AS rows FROM part_order_items
UNION ALL SELECT 'part_orders', count(*) FROM part_orders
UNION ALL SELECT 'part_products', count(*) FROM part_products
UNION ALL SELECT 'part_categories', count(*) FROM part_categories
UNION ALL SELECT 'part_sellers', count(*) FROM part_sellers;

-- Step 6. The same changes, on the split tables. "The seller moved": UPDATE 1. Every one of
-- their 2,033 items now shows Campinas, because they all read the one row. A half-done
-- change is impossible: there is nothing else to change.
BEGIN;
UPDATE part_sellers SET seller_city = 'campinas'
WHERE seller_id = '6560211a19b47992c3666cc44a7e94c0';
SELECT s.seller_city, count(*) AS items
FROM part_order_items i JOIN part_sellers s ON s.seller_id = i.seller_id
WHERE i.seller_id = '6560211a19b47992c3666cc44a7e94c0'
GROUP BY s.seller_city;
-- The new seller, before any sale: INSERT 0 1.
INSERT INTO part_sellers VALUES ('a-new-seller', 'curitiba', 'PR');
ROLLBACK;

-- And the keys now guard the facts: an item sold by a seller who does not exist is refused.
-- (The order and the product are real ones, copied from the first item.)
-- Expected: ERROR ... violates foreign key constraint "part_order_items_seller_id_fkey"
INSERT INTO part_order_items
SELECT order_id, 99, product_id, 'nobody', 10.00 FROM part_order_items LIMIT 1;

-- Step 7. Join the five tables back. LEFT JOIN for the category, so that the products
-- without one (NULL) stay. Compare with the sheet both ways: 0 rows missing, 0 rows new.
CREATE TEMPORARY VIEW joined_back AS
SELECT i.order_id, i.order_item_id,
       o.order_status, o.order_purchase_timestamp, o.customer_city, o.customer_state,
       i.product_id, p.product_category_name, c.product_category_name_english,
       i.seller_id, s.seller_city, s.seller_state,
       i.price
FROM part_order_items i
JOIN part_orders o ON o.order_id = i.order_id
JOIN part_products p ON p.product_id = i.product_id
LEFT JOIN part_categories c ON c.product_category_name = p.product_category_name
JOIN part_sellers s ON s.seller_id = i.seller_id;

SELECT (SELECT count(*) FROM joined_back) AS rows_joined_back,
       (SELECT count(*) FROM (TABLE sheet EXCEPT ALL TABLE joined_back) AS x) AS missing,
       (SELECT count(*) FROM (TABLE joined_back EXCEPT ALL TABLE sheet) AS x) AS invented;

-- The same join with a plain JOIN for the category loses the 1,603 items of products that
-- have no category: a NULL never equals anything ('NULL: the value that is not there').
SELECT count(*) AS rows_with_plain_join
FROM part_order_items i
JOIN part_products p ON p.product_id = i.product_id
JOIN part_categories c ON c.product_category_name = p.product_category_name;
