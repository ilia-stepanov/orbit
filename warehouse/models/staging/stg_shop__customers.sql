-- Staging: the customer record of each order (99,441). Olist gives every ORDER a new
-- customer_id; the PERSON is customer_unique_id (96,096 people). The address columns lose
-- their "customer_" prefix here, so the marts can use the plain names.
select
    customer_id,
    customer_unique_id,
    customer_zip_code_prefix as zip_code_prefix,
    customer_city as city,
    customer_state as state
from {{ source('shop', 'customers') }}
