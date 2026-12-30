-- Report base ('A bad deploy: undo wrong data'), FIXED: every order item with the month it was
-- bought in and the payment method of its order.
--
-- The broken version rebuilt the payment profile from the staging tables and joined
-- dim_order_profile on two of the three columns of its key, which repeated most items. This
-- version starts from the fact table, which already holds each item once with its
-- order_profile_key, and is reconciled with the shop on every build; one key, one match.
{{ config(materialized='view') }}

select
    f.order_id,
    f.order_item_id,
    f.seller_id,
    f.price,
    d.year_month,
    op.payment_types
from {{ ref('fact_order_items') }} as f
join {{ ref('dim_date') }} as d on d.date_key = f.purchase_date_key
join {{ ref('dim_order_profile') }} as op on op.order_profile_key = f.order_profile_key
