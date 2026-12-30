-- Mart: the junk dimension, one row per combination of status, payment types and installments
-- that really occurs (49 of the 8 x 8 x 2 = 128 possible). order_profile_key is a small
-- number made up here, in alphabetical order of the combination; a new combination next month
-- would renumber the rows after it (the page 'Keys' deals with keys that must never change).
select
    (row_number() over (order by order_status, payment_types, paid_in_installments))::smallint
        as order_profile_key,
    order_status,
    payment_types,
    paid_in_installments
from (
    select distinct order_status, payment_types, paid_in_installments
    from {{ ref('int_orders_enriched') }}
) as combos
