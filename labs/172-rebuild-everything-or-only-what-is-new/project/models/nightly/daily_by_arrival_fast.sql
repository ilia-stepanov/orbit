-- The same summary as daily_by_arrival (recompute every day from the oldest day that received a
-- new row), made to stay fast when the source is large. The watermark and then the first day to
-- recompute are found FIRST, with run_query, and written into the SQL as plain values (see
-- events_merge_by_arrival_fast for why). One more trap, found on the copy with ten times the
-- history: for "min(event_time) of the rows with loaded_at > X", PostgreSQL may walk the index on
-- event_time from the OLDEST event, hoping to meet a new row early; the new rows are all at the
-- end, so it read 22 million rows (21.4 s). "with new as materialized (...)" makes it find the new
-- rows first, through the index on loaded_at (7 ms). Both plans are in ../../../results.md.
{{ config(
    materialized='incremental',
    incremental_strategy='delete+insert',
    unique_key='event_date'
) }}

{%- set first_day = none %}
{%- if execute and is_incremental() %}
    {#- first the watermark of this table, then the oldest event that arrived after it #}
    {%- set watermark = run_query('select max(last_loaded_at) from ' ~ this).columns[0].values()[0] %}
    {%- set first_day = run_query(
        "with new as materialized (select event_time from " ~ source('lab172', 'events_landed')
        ~ " where loaded_at > '" ~ watermark ~ "') "
        ~ "select date_trunc('day', min(event_time) at time zone 'America/Sao_Paulo') "
        ~ "at time zone 'America/Sao_Paulo' from new"
    ).columns[0].values()[0] %}
{%- endif %}

with arrived as (
    select * from {{ source('lab172', 'events_landed') }}
    {% if is_incremental() %}
    -- no new rows since the last run: first_day is empty, and nothing is recomputed
    where {{ "event_time >= '" ~ first_day ~ "'" if first_day is not none else "false" }}
    {% endif %}
),

events as (
    {{ clean_events('arrived') }}
)

select
    event_date,
    event_type,
    count(*) as events,
    count(distinct visitor_id) as visitors,
    max(loaded_at) as last_loaded_at
from events
group by event_date, event_type
