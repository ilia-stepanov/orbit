-- A singular test ('A bad deploy: undo wrong data'): the revenue reports must add up to the
-- same money as the fact table, which the reconciliation (star_reconciles_with_the_shop)
-- already ties to the shop. A dbt test passes when its query returns NO rows, so the query
-- returns the reports whose total disagrees, with both numbers and the difference.
-- Without this test the drill's mistake passed every check: the reports' keys were unique,
-- only their money was wrong.
with pairs (report, report_revenue, fact_revenue) as (
    select 'rpt_revenue_by_month',
           (select sum(revenue) from {{ ref('rpt_revenue_by_month') }}),
           (select sum(price) from {{ ref('fact_order_items') }})
    union all
    select 'rpt_revenue_by_seller_state',
           (select sum(revenue) from {{ ref('rpt_revenue_by_seller_state') }}),
           (select sum(price) from {{ ref('fact_order_items') }})
)

select report, report_revenue, fact_revenue, report_revenue - fact_revenue as difference
from pairs
where report_revenue is distinct from fact_revenue
