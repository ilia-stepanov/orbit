-- category_tree.sql: a MADE-UP tree of product categories for the shop.
--
-- How to run it, from the project folder (~/orbit), with the database running:
--
--     docker exec -i orbit-postgres psql -U orbit -d orbit -v ON_ERROR_STOP=1 -1 \
--         < sql/017-ctes-subqueries-and-views/category_tree.sql
--
--     -i                  pass the file from this computer into psql inside the container
--     -v ON_ERROR_STOP=1  stop at the first error instead of going on
--     -1                  run the whole file as ONE transaction: all of it, or nothing
--
-- Why this table exists: the Olist shop has 71 product categories, and they are flat (no
-- category sits inside another). Real shops have a tree: "Home" holds "Kitchen", which holds
-- "Appliances", which holds "small_appliances". The iteration 'CTEs, subqueries and views'
-- needs such a tree to practice queries that walk it, so we invented one. The 71 leaves are the
-- real English category names of the table category_translation; everything above them (the
-- departments and groups) is made up by us and is NOT part of the Olist data.
--
-- What this file does:
--   1. It deletes the table category_tree if it exists (so the file can be run again).
--   2. It creates the table: one row per category, with the name of the category it sits in.
--   3. It inserts 97 rows: 1 root ("all"), 6 departments, 19 groups and the 71 real categories.
--
-- Words used below:
--   tree         categories that sit inside other categories, like folders inside folders.
--                Every category has exactly one parent, except the top one, the root.
--   parent       the category that a category sits in directly: the parent of
--                "small_appliances" is "appliances".
--   leaf         a category with nothing inside it: here, the 71 real Olist categories.
--   root         the one category with no parent: "all".
--
-- This table does not depend on the shop's nine tables, so reloading the shop with
-- `uv run python -m orbit.data.shop_db` keeps it. To delete it: DROP TABLE category_tree CASCADE;
-- (CASCADE also deletes the views that read it, from shop_views.sql.)

-- Step 1: start from nothing. CASCADE: also delete views built on this table.
DROP TABLE IF EXISTS category_tree CASCADE;

-- Step 2: the table. The parent of a category must itself be a category of this table (a
-- foreign key that points into its own table). The root has no parent, so parent may be NULL.
CREATE TABLE category_tree (
    category text PRIMARY KEY,
    parent text REFERENCES category_tree (category)
);

-- Step 3: the rows, as (category, parent). The database checks the foreign key at the end of
-- the whole INSERT, so a child may come before its parent in the list.
-- Keep one pair per line: tests/test_category_tree.py reads this file line by line.
INSERT INTO category_tree (category, parent) VALUES
    -- the root and the six made-up departments
    ('all', NULL),
    ('home', 'all'),
    ('tech', 'all'),
    ('style', 'all'),
    ('leisure', 'all'),
    ('family', 'all'),
    ('business', 'all'),
    -- the 19 made-up groups inside the departments ("appliances" sits inside a group)
    ('furniture', 'home'),
    ('kitchen', 'home'),
    ('appliances', 'kitchen'),
    ('comfort', 'home'),
    ('building', 'home'),
    ('garden', 'home'),
    ('computing', 'tech'),
    ('phones', 'tech'),
    ('audio_video', 'tech'),
    ('clothing', 'style'),
    ('accessories', 'style'),
    ('beauty', 'style'),
    ('media', 'leisure'),
    ('hobbies', 'leisure'),
    ('play', 'leisure'),
    ('celebrations', 'leisure'),
    ('food_and_drink', 'family'),
    ('trade', 'business'),
    ('security', 'business'),
    -- the 71 real Olist categories (English names), department "home": 24
    ('furniture_bedroom', 'furniture'),
    ('furniture_decor', 'furniture'),
    ('furniture_living_room', 'furniture'),
    ('furniture_mattress_and_upholstery', 'furniture'),
    ('office_furniture', 'furniture'),
    ('kitchen_dining_laundry_garden_furniture', 'furniture'),
    ('housewares', 'kitchen'),
    ('la_cuisine', 'kitchen'),
    ('home_appliances', 'appliances'),
    ('home_appliances_2', 'appliances'),
    ('small_appliances', 'appliances'),
    ('small_appliances_home_oven_and_coffee', 'appliances'),
    ('air_conditioning', 'appliances'),
    ('bed_bath_table', 'comfort'),
    ('home_confort', 'comfort'),
    ('home_comfort_2', 'comfort'),
    ('construction_tools_construction', 'building'),
    ('construction_tools_lights', 'building'),
    ('construction_tools_safety', 'building'),
    ('costruction_tools_tools', 'building'),
    ('home_construction', 'building'),
    ('costruction_tools_garden', 'garden'),
    ('garden_tools', 'garden'),
    ('flowers', 'garden'),
    -- department "tech": 8
    ('computers', 'computing'),
    ('computers_accessories', 'computing'),
    ('tablets_printing_image', 'computing'),
    ('telephony', 'phones'),
    ('fixed_telephony', 'phones'),
    ('audio', 'audio_video'),
    ('electronics', 'audio_video'),
    ('cine_photo', 'audio_video'),
    -- department "style": 11
    ('fashio_female_clothing', 'clothing'),
    ('fashion_male_clothing', 'clothing'),
    ('fashion_childrens_clothes', 'clothing'),
    ('fashion_underwear_beach', 'clothing'),
    ('fashion_sport', 'clothing'),
    ('fashion_shoes', 'clothing'),
    ('fashion_bags_accessories', 'accessories'),
    ('luggage_accessories', 'accessories'),
    ('watches_gifts', 'accessories'),
    ('health_beauty', 'beauty'),
    ('perfumery', 'beauty'),
    -- department "leisure": 16 ("sports_leisure" sits directly in the department)
    ('books_general_interest', 'media'),
    ('books_imported', 'media'),
    ('books_technical', 'media'),
    ('cds_dvds_musicals', 'media'),
    ('dvds_blu_ray', 'media'),
    ('music', 'media'),
    ('art', 'hobbies'),
    ('arts_and_craftmanship', 'hobbies'),
    ('musical_instruments', 'hobbies'),
    ('stationery', 'hobbies'),
    ('toys', 'play'),
    ('consoles_games', 'play'),
    ('cool_stuff', 'play'),
    ('sports_leisure', 'leisure'),
    ('christmas_supplies', 'celebrations'),
    ('party_supplies', 'celebrations'),
    -- department "family": 6 (three categories sit directly in the department)
    ('baby', 'family'),
    ('diapers_and_hygiene', 'family'),
    ('pet_shop', 'family'),
    ('food', 'food_and_drink'),
    ('drinks', 'food_and_drink'),
    ('food_drink', 'food_and_drink'),
    -- department "business": 6 ("auto" sits directly in the department)
    ('auto', 'business'),
    ('agro_industry_and_commerce', 'trade'),
    ('industry_commerce_and_business', 'trade'),
    ('market_place', 'trade'),
    ('signaling_and_security', 'security'),
    ('security_and_services', 'security');
