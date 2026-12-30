-- Staging: the products (32,951), with shorter column names. category_portuguese is Olist's
-- own category name; it is empty (NULL) for 610 products.
select
    product_id,
    product_category_name as category_portuguese,
    product_weight_g as weight_g,
    product_length_cm as length_cm,
    product_height_cm as height_cm,
    product_width_cm as width_cm,
    product_photos_qty as photos
from {{ source('shop', 'products') }}
