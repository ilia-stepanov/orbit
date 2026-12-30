-- Mart: the date dimension, a calendar made by us: one row for every day from 1 January of
-- the first year in the data to 31 December of the last (2016 to 2018: 1,096 days), with the
-- holidays and shop events of int_special_days. The columns and their order are those of
-- star.dim_date in src/orbit/star/build.py, and so are their types (::smallint).
-- - generate_series(first, last, interval '1 day') gives one row per day; the ends are of type
--   timestamp without time zone: the shop's times are already on Brasilia's clock.
-- - 'FMMonth' and 'FMDay' give the English names; FM ("fill mode") removes the padding spaces.
-- - isodow numbers the weekdays Monday 1 ... Sunday 7; isoyear and week give the ISO week
--   (31 December 2018 is in week 1 of 2019).
with bounds as (
    select
        date_trunc('year', min(order_purchase_timestamp)) as first_day,
        date_trunc('year', greatest(max(order_purchase_timestamp),
                                    max(order_delivered_customer_date),
                                    max(order_estimated_delivery_date)))
            + interval '1 year' - interval '1 day' as last_day
    from {{ ref('int_orders_enriched') }}
),

days as (
    select g.day::date as d
    from bounds, generate_series(bounds.first_day, bounds.last_day, interval '1 day') as g(day)
)

select
    {{ date_key('d') }} as date_key,              -- 20171124
    d as full_date,                               -- 2017-11-24
    extract(year from d)::smallint as year,
    extract(quarter from d)::smallint as quarter,
    extract(month from d)::smallint as month,
    to_char(d, 'FMMonth') as month_name,          -- November
    to_char(d, 'YYYY-MM') as year_month,          -- 2017-11, sorts in time order as text
    extract(day from d)::smallint as day_of_month,
    extract(isoyear from d)::smallint as iso_year,
    extract(week from d)::smallint as iso_week,
    extract(isodow from d)::smallint as iso_weekday,
    to_char(d, 'FMDay') as weekday_name,          -- Friday
    extract(isodow from d) in (6, 7) as is_weekend,
    s.holiday_name,                               -- NULL on an ordinary day
    s.holiday_name is not null as is_holiday,
    s.shop_event                                  -- Carnival, Black Friday; NULL on other days
from days
left join {{ ref('int_special_days') }} as s on s.full_date = days.d
