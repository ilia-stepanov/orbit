-- Mart: the fact table, one row per order item (112,650): the order line (order_id is a
-- degenerate dimension, a key with no table of its own), a key to each dimension, and the
-- measures price and freight_value. The three dates all point to the same calendar, dim_date.
-- delivered_date_key is NULL for an order that was not delivered.
select
    i.order_id,
    i.order_item_id::smallint as order_item_id,   -- 1, 2, 3 ... inside the order
    o.customer_unique_id,
    i.product_id,
    i.seller_id,
    op.order_profile_key,
    {{ date_key('o.order_purchase_timestamp') }} as purchase_date_key,
    {{ date_key('o.order_estimated_delivery_date') }} as estimated_delivery_date_key,
    {{ date_key('o.order_delivered_customer_date') }} as delivered_date_key,
    i.price,
    i.freight_value
from {{ ref('stg_shop__order_items') }} as i
join {{ ref('int_orders_enriched') }} as o on o.order_id = i.order_id
join {{ ref('dim_order_profile') }} as op
    on op.order_status = o.order_status
    and op.payment_types = o.payment_types
    and op.paid_in_installments = o.paid_in_installments
