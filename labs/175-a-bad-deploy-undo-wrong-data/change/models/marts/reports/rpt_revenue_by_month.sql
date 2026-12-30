-- Report: revenue per month of purchase and payment method, for finance's board pack.
-- One row per (year_month, payment_types).
select
    year_month,
    payment_types,
    count(distinct order_id) as orders,   -- distinct: an order with three items counts once
    sum(price) as revenue
from {{ ref('rpt_item_revenue') }}
group by year_month, payment_types
