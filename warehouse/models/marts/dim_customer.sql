-- Mart: the customer dimension, one row per PERSON (96,096), keyed by customer_unique_id,
-- with the address of the person's latest order.
select
    customer_unique_id,
    zip_code_prefix,   -- text, so that 01037 keeps its leading zero
    city,
    state              -- two letters, such as SP
from {{ ref('int_customers_latest_address') }}
