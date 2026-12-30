-- Intermediate: Brazil's holidays and the shop's big days, one row per special day, for every
-- year of the calendar (2016 to 2018: 27 holidays, 9 shop events, 36 days).
-- The same list as src/orbit/star/build.py (special_days()), with the same sources:
-- - eight national holidays with a fixed date (Lei 662/1949 as rewritten by Lei 10.607/2002,
--   and Lei 6.802/1980 for 12 October); 20 November became national only in December 2023;
-- - Good Friday, two days before Easter (a city holiday almost everywhere, Lei 9.093/1995);
-- - shop events that are not holidays: Carnival Monday and Tuesday (48 and 47 days before
--   Easter) and Black Friday.
-- Jinja (the parts in curly brackets) runs BEFORE the SQL: the for-loop below writes one line per
-- fixed holiday, and the macros easter_sunday() and black_friday() write the date arithmetic.
-- Run `dbt compile` and open target/compiled/... to see the SQL that PostgreSQL receives.

{%- set national_holidays = [
    (1, 1, "New Year's Day"),
    (4, 21, "Tiradentes Day"),
    (5, 1, "Labor Day"),
    (9, 7, "Independence Day"),
    (10, 12, "Our Lady of Aparecida"),
    (11, 2, "All Souls' Day"),
    (11, 15, "Republic Day"),
    (12, 25, "Christmas Day"),
] %}

-- The years of the calendar, from the first purchase to the last date of any kind, as in
-- dim_date.
with years as (
    select generate_series(
        extract(year from min(order_purchase_timestamp))::int,
        extract(year from greatest(max(order_purchase_timestamp),
                                   max(order_delivered_customer_date),
                                   max(order_estimated_delivery_date)))::int
    ) as year
    from {{ ref('int_orders_enriched') }}
),

-- The fixed holidays: one VALUES line per holiday, written by the Jinja loop. A ' inside a
-- name is doubled ('') so that SQL reads it as a letter, not as the end of the text.
fixed as (
    select * from (values
    {%- for month, day, name in national_holidays %}
        ({{ month }}, {{ day }}, '{{ name | replace("'", "''") }}'){{ "," if not loop.last }}
    {%- endfor %}
    ) as h(month, day, holiday_name)
),

easter as (
    select year, {{ easter_sunday('year') }} as easter_sunday from years
),

special_days as (
    select make_date(y.year, f.month, f.day) as full_date, f.holiday_name, null as shop_event
    from years as y cross join fixed as f
    union all
    select easter_sunday - 2, 'Good Friday', null from easter
    union all
    select easter_sunday - 48, null, 'Carnival' from easter
    union all
    select easter_sunday - 47, null, 'Carnival' from easter
    union all
    select {{ black_friday('year') }}, null, 'Black Friday' from years
)

-- One row per day. No day of 2016 to 2018 is both a holiday and a shop event; max() keeps
-- the one name a day has, and would keep both columns if a day ever had both.
select
    full_date,
    max(holiday_name) as holiday_name,
    max(shop_event) as shop_event
from special_days
group by full_date
