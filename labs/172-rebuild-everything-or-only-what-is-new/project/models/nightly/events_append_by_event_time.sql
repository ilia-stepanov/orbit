-- Incremental, strategy append, watermark on the time the event HAPPENED.
-- Each night: take the events whose event_time is at or after the newest event_time already in
-- the table, and add them at the end. This is the pattern of dbt's own documentation (with >=).
-- Expected trouble: an event of yesterday that arrives today is older than the watermark, so it
-- is never added; and the events exactly AT the watermark are added a second time.
{{ config(materialized='incremental', incremental_strategy='append') }}

with arrived as (
    select * from {{ source('lab172', 'events_landed') }}
    {% if is_incremental() %}
    -- this: the table the model already built (dbt writes its full name here)
    where event_time >= (select max(event_time) from {{ this }})
    {% endif %}
)

{{ clean_events('arrived') }}
