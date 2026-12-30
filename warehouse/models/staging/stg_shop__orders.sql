-- Staging: the shop's orders, one row per order (99,441).
-- A staging model is the only place that reads a source table: it picks the columns the
-- project needs and gives them clear names. Everything else reads this model through ref().
select
    order_id,
    customer_id,
    order_status,
    order_purchase_timestamp,
    order_delivered_customer_date,
    order_estimated_delivery_date
from {{ source('shop', 'orders') }}
