-- Incremental summary, strategy delete+insert on event_date, driven by ARRIVALS.
-- Each night: find the oldest day that received any new row since the last run (rows whose
-- loaded_at is newer than the newest last_loaded_at in the table), and compute the summary again
-- for that day and every day after it, from all events of those days. However late an event is,
-- its day is recomputed. Costs more on a night with a very late event (more days to recompute).
{{ config(
    materialized='incremental',
    incremental_strategy='delete+insert',
    unique_key='event_date'
) }}

with arrived as (
    select * from {{ source('lab172', 'events_landed') }}
    {% if is_incremental() %}
    where event_time >= (
        -- midnight (shop's clock) of the day of the oldest event that arrived since the last run
        select date_trunc('day', min(event_time) at time zone 'America/Sao_Paulo')
            at time zone 'America/Sao_Paulo'
        from {{ source('lab172', 'events_landed') }}
        where loaded_at > (select max(last_loaded_at) from {{ this }})
    )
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
