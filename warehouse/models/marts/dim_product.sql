-- Mart: the product dimension, one row per product (32,951). The category name is decided
-- here, once, for every report: the English name when the translation has it; the Portuguese
-- name for the 2 categories it lacks (13 products); 'unknown' for the 610 products without a
-- category, so that a report grouped by category shows a row named 'unknown', not a blank.
select
    p.product_id,
    coalesce(t.category_english, p.category_portuguese, 'unknown') as category,
    p.category_portuguese,
    p.weight_g,
    p.length_cm,
    p.height_cm,
    p.width_cm,
    p.photos
from {{ ref('stg_shop__products') }} as p
left join {{ ref('stg_shop__category_translation') }} as t
    on t.category_portuguese = p.category_portuguese
