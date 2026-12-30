-- Staging: the payments, one row per payment (103,886). An order can be paid in parts.
select
    order_id,
    payment_sequential,
    payment_type,
    payment_installments
from {{ source('shop', 'order_payments') }}
