{#
    clean_events(relation): the SELECT that every events model of the lab shares.

    In:  the name of a table, view or CTE with the columns of lab172.events_landed.
    Out: SQL text: one row per event_id (an event that arrived twice is kept once, the copy
         that arrived LAST), with the day of the event on the shop's clock added (event_date).

    DISTINCT ON (event_id) ... ORDER BY event_id, loaded_at DESC is PostgreSQL's way of saying
    "for each event_id, keep only the first row in this order", here the latest arrival.
#}
{% macro clean_events(relation) -%}
select distinct on (event_id)
    event_id,
    visitor_id,
    event_time,
    (event_time at time zone 'America/Sao_Paulo')::date as event_date,
    event_type,
    device,
    channel,
    state,
    product_id,
    order_id,
    loaded_at
from {{ relation }}
order by event_id, loaded_at desc
{%- endmacro %}
