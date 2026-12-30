-- Full rebuild of a SUMMARY table: per day of the shop's clock and type of event, how many events
-- and how many different visitors. The truth for the two incremental summaries below.
-- last_loaded_at: the newest arrival among the events of that day and type.
{{ config(materialized='table') }}

with events as (
    {{ clean_events(source('lab172', 'events_landed')) }}
)

select
    event_date,
    event_type,
    count(*) as events,
    count(distinct visitor_id) as visitors,
    max(loaded_at) as last_loaded_at
from events
group by event_date, event_type
