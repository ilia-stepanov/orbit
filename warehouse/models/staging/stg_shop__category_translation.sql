-- Staging: the English name of each Portuguese category name (71 rows).
select
    product_category_name as category_portuguese,
    product_category_name_english as category_english
from {{ source('shop', 'category_translation') }}
