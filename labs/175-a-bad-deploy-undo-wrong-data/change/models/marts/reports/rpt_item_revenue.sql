-- Report base ('A bad deploy: undo wrong data'): every order item with the month it was bought
-- in and the payment method of its order, for the two revenue reports next to this file.
--
-- THE DELIBERATE MISTAKE OF THE DRILL is the join at the bottom. dim_order_profile has one row
-- per (order_status, payment_types, paid_in_installments): three columns make its key. The
-- join below uses only two of them, so an item whose order was paid by credit card matches
-- two profiles (with and without installments) and appears twice. Revenue grows by about 80%.
-- Nothing in the project fails: the fact table and its tests are untouched, and the reports
-- group the rows, so their own keys stay unique.
{{ config(materialized='view') }}

select
    i.order_id,
    i.order_item_id,
    i.seller_id,
    i.price,
    to_char(o.order_purchase_timestamp, 'YYYY-MM') as year_month,
    op.payment_types
from {{ ref('stg_shop__order_items') }} as i
join {{ ref('int_orders_enriched') }} as o on o.order_id = i.order_id
join {{ ref('dim_order_profile') }} as op
    on op.order_status = o.order_status
    and op.payment_types = o.payment_types
