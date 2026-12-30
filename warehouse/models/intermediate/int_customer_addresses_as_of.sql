-- Intermediate, EPHEMERAL: one row per person with the address of the person's latest order,
-- and the moment that address started (address_since). The snapshot customer_addresses_snapshot
-- (in snapshots/) reads it every night and keeps every address a person ever had.
--
-- Why ephemeral: dbt never builds it in the database; it pastes this SELECT into the query of
-- whoever reads it, as a CTE (a named sub-query). So the variable as_of below takes effect at
-- the moment the snapshot runs. (A view would keep the SQL of its last build.)
--
-- The variable as_of replays the past: `dbt snapshot --vars '{as_of: "2017-06-01"}'` sees only
-- the orders placed before that moment, as the shop looked then. Without it, all orders count.
-- Only the replay of 'Tests, contracts and snapshots in dbt' (orbit.pipelines.warehouse
-- replay) uses it; a nightly run never sets it.
--
-- The rule for address_since is that of src/orbit/star/scd.py ('History: slowly changing
-- dimensions'): sort each person's orders by time; an order whose address differs from the
-- order before it starts a new version; the current address started at the LAST such order.
--
-- Words used below:
--     var('as_of', none)   dbt's function that reads a variable given with --vars; none when
--                          it is not given, and then the if-block below writes nothing
--     lag(x) over (...)    the value of x in the row before, inside the same person's rows
--                          ('Window functions'); NULL for a person's first order
--     is distinct from     "<>" that treats NULL as a value, so the first order (lag is NULL)
--                          also starts a version
{{ config(materialized='ephemeral') }}

with orders as (
    select order_id, customer_unique_id, order_purchase_timestamp, zip_code_prefix, city, state
    from {{ ref('int_orders_enriched') }}
    {%- if var('as_of', none) %}
    where order_purchase_timestamp < '{{ var("as_of") }}'::timestamp
    {%- endif %}
),

marked as (
    select
        *,
        row(zip_code_prefix, city, state) is distinct from lag(row(zip_code_prefix, city, state))
            over (partition by customer_unique_id order by order_purchase_timestamp, order_id)
            as starts_version
    from orders
)

-- distinct on keeps the newest order of each person (the same order as dim_customer picks);
-- the window max() looks at all of the person's rows and finds the newest start.
select distinct on (customer_unique_id)
    customer_unique_id,
    zip_code_prefix,
    city,
    state,
    max(order_purchase_timestamp) filter (where starts_version)
        over (partition by customer_unique_id) as address_since
from marked
order by customer_unique_id, order_purchase_timestamp desc, order_id desc
