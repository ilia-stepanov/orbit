-- Incremental summary, strategy delete+insert on event_date, with a lookback window of 3 days.
-- Each night: compute the summary again for the newest day in the table and the 3 days before it
-- (and any newer day), from ALL events of those days; delete those days from the table and insert
-- the new rows. A day is always recomputed whole, because a count of different visitors cannot be
-- added up from pieces. unique_key='event_date' is not unique here (one row per type of event):
-- delete+insert accepts that and deletes every row of each day; merge would not.
{{ config(
    materialized='incremental',
    incremental_strategy='delete+insert',
    unique_key='event_date'
) }}

with arrived as (
    select * from {{ source('lab172', 'events_landed') }}
    {% if is_incremental() %}
    -- from midnight (shop's clock) of the newest day in the table minus 3 days
    where event_time >= (
        (select max(event_date) - 3 from {{ this }})::timestamp at time zone 'America/Sao_Paulo'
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
