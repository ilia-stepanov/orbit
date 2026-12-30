-- Staging: the items of the orders, one row per item (112,650).
select
    order_id,
    order_item_id,
    product_id,
    seller_id,
    price,
    freight_value
from {{ source('shop', 'order_items') }}
