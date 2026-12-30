-- Mart: the seller dimension, one row per seller (3,095).
select
    seller_id,
    zip_code_prefix,
    city,
    state
from {{ ref('stg_shop__sellers') }}
