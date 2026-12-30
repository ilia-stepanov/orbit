-- Report: revenue per seller's state and month of purchase, for the sellers' dashboard.
-- One row per (state, year_month).
select
    s.state,
    r.year_month,
    count(distinct r.seller_id) as sellers,
    sum(r.price) as revenue
from {{ ref('rpt_item_revenue') }} as r
join {{ ref('dim_seller') }} as s on s.seller_id = r.seller_id
group by s.state, r.year_month
