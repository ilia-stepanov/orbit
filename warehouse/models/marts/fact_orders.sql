-- Mart: one row per order (99,441), the grain of the semantic layer ('Define a number once:
-- the semantic layer'). Everything the shop's key numbers need about an order sits in one
-- row: who placed it, its status, the day it was placed, delivered and promised, whether it
-- was delivered and whether late, and the money of its items.
--
-- Words used below:
--     grain        what one row is: here one order
--     is_late      delivered on a later DAY than promised: the dates are compared, not the
--                  times of day (the handbook page "How Orbit defines its numbers")
--     item_revenue the sum of the prices of the order's items, without delivery costs; 0 for
--                  the 775 orders that have no item
with items as (
    select
        order_id,
        count(*) as items,
        sum(price) as item_revenue,
        sum(freight_value) as freight
    from {{ ref('stg_shop__order_items') }}
    group by order_id
)

select
    o.order_id,
    o.customer_unique_id,
    o.order_status,
    o.state as customer_state,
    o.order_purchase_timestamp as purchased_at,
    o.order_purchase_timestamp::date as purchase_date,
    o.order_delivered_customer_date::date as delivered_date,
    o.order_estimated_delivery_date::date as estimated_delivery_date,
    (o.order_status = 'delivered' and o.order_delivered_customer_date is not null)
        as is_delivered,
    (
        o.order_status = 'delivered'
        and o.order_delivered_customer_date is not null
        and o.order_delivered_customer_date::date > o.order_estimated_delivery_date::date
    ) as is_late,
    coalesce(i.items, 0)::integer as items,
    coalesce(i.item_revenue, 0)::numeric(12, 2) as item_revenue,
    coalesce(i.freight, 0)::numeric(12, 2) as freight
from {{ ref('int_orders_enriched') }} as o
left join items as i on i.order_id = o.order_id
