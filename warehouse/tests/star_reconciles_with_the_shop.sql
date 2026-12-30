-- A singular test (one SQL file in tests/): the reconciliation of 'A star schema for the shop'.
--
-- src/orbit/star/build.py ends with seven checks (CHECKS): the star must have as many items,
-- the same money to the cent, as many orders, people, products and sellers as the shop's own
-- tables. Here are the same seven pairs, as one query. A test in dbt passes when its query
-- returns NO rows, so the query returns the pairs that DISAGREE, with both numbers: when it
-- fails, the output says at once what is wrong.
--
-- The shop's side reads the sources directly, not the staging views: a mistake in a staging
-- model must not be able to hide itself by changing both sides of the comparison.
-- It runs after every mart it names is built (dbt sees the ref() calls), and its severity is
-- error, the default: a build whose star disagrees with the shop fails.
--
-- Words used below:
--     ref()       the full name of one of our models, and an arrow in the graph
--     source()    the full name of one of the shop's own tables (schema public)
--     ::numeric   turns a count into the same type as the sums, so that all pairs fit in one
--                 pair of columns; 112,650 stays 112,650
with pairs (what, star, shop) as (
    select 'items', (select count(*) from {{ ref('fact_order_items') }})::numeric,
                    (select count(*) from {{ source('shop', 'order_items') }})::numeric
    union all
    select 'revenue (sum of price)',
           (select sum(price) from {{ ref('fact_order_items') }}),
           (select sum(price) from {{ source('shop', 'order_items') }})
    union all
    select 'freight (sum of freight_value)',
           (select sum(freight_value) from {{ ref('fact_order_items') }}),
           (select sum(freight_value) from {{ source('shop', 'order_items') }})
    union all
    select 'orders with items',
           (select count(distinct order_id) from {{ ref('fact_order_items') }}),
           (select count(distinct order_id) from {{ source('shop', 'order_items') }})
    union all
    select 'people',
           (select count(*) from {{ ref('dim_customer') }}),
           (select count(distinct customer_unique_id) from {{ source('shop', 'customers') }})
    union all
    select 'products',
           (select count(*) from {{ ref('dim_product') }}),
           (select count(*) from {{ source('shop', 'products') }})
    union all
    select 'sellers',
           (select count(*) from {{ ref('dim_seller') }}),
           (select count(*) from {{ source('shop', 'sellers') }})
)

-- "is distinct from" is "<>" that also treats NULL as a value: an empty table, whose sum is
-- NULL, counts as a difference instead of slipping through.
select what, star, shop, star - shop as difference
from pairs
where star is distinct from shop
