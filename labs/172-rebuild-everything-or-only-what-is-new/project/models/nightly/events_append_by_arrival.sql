-- Incremental, strategy append, watermark on the time the event ARRIVED (loaded_at).
-- Each night: take the rows that arrived after the newest arrival already in the table. Late
-- events are caught, because they arrive tonight whatever day they happened. Expected trouble:
-- append never looks at what is already there, so an event sent a second time is added twice.
-- Here > and not >=: all rows of one night share one loaded_at, so >= would add last night again.
{{ config(materialized='incremental', incremental_strategy='append') }}

with arrived as (
    select * from {{ source('lab172', 'events_landed') }}
    {% if is_incremental() %}
    where loaded_at > (select max(loaded_at) from {{ this }})
    {% endif %}
)

{{ clean_events('arrived') }}
