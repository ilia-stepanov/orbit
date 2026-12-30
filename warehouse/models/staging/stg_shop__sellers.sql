-- Staging: the sellers (3,095), with the "seller_" prefix taken off the address columns.
select
    seller_id,
    seller_zip_code_prefix as zip_code_prefix,
    seller_city as city,
    seller_state as state
from {{ source('shop', 'sellers') }}
