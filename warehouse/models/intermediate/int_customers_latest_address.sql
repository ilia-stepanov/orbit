-- Intermediate: one row per person (96,096) with the address of the person's LATEST order.
-- A dimension of people holds one address per person, and 39 people ordered from more than
-- one state; we keep the newest address and say so ('A star schema for the shop'). Keeping
-- every version with its dates is the job of 'History: slowly changing dimensions'.
-- distinct on (customer_unique_id) keeps the first row of each person in the ORDER BY: the
-- newest purchase; order_id desc breaks a tie between two orders of the same second, so that
-- every build picks the same row.
select distinct on (customer_unique_id)
    customer_unique_id,
    zip_code_prefix,
    city,
    state
from {{ ref('int_orders_enriched') }}
order by customer_unique_id, order_purchase_timestamp desc, order_id desc
