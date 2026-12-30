-- Intermediate: one row per order (99,441) with everything the marts need to know about it:
-- the PERSON behind it, its status, how it was paid, its three dates and the address written
-- on it. Three marts read it: dim_date (its first and last day), dim_order_profile and
-- fact_order_items. In src/orbit/star/build.py this was the temporary table stg_orders.
-- The one order without a payment row gets 'none' and false instead of NULL (coalesce takes
-- the first value that is not NULL), so it still finds its row in dim_order_profile.
select
    o.order_id,
    c.customer_unique_id,
    o.order_status,
    coalesce(p.payment_types, 'none') as payment_types,
    coalesce(p.paid_in_installments, false) as paid_in_installments,
    o.order_purchase_timestamp,
    o.order_delivered_customer_date,
    o.order_estimated_delivery_date,
    c.zip_code_prefix,
    c.city,
    c.state
from {{ ref('stg_shop__orders') }} as o
join {{ ref('stg_shop__customers') }} as c on c.customer_id = o.customer_id
left join {{ ref('int_payments_rolled_up_to_orders') }} as p on p.order_id = o.order_id
