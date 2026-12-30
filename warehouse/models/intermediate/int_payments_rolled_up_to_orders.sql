-- Intermediate: the payments of each order brought to ONE row per order (99,440 orders that
-- have a payment). An order can be paid in parts, so joining payments straight onto the items
-- would repeat each item once per payment (fan-out, 'Joins and their traps'). After this step
-- the payments can no longer multiply anything.
-- - payment_types: the kinds of payment in one text, in alphabetical order, joined with '+',
--   such as 'credit_card+voucher'.
-- - paid_in_installments: true when any payment is split into more than one monthly part.
select
    order_id,
    string_agg(distinct payment_type, '+' order by payment_type) as payment_types,
    max(payment_installments) > 1 as paid_in_installments
from {{ ref('stg_shop__order_payments') }}
group by order_id
