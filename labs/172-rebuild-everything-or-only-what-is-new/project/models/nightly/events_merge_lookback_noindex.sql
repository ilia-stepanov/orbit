-- The same model as events_merge_lookback (merge on event_id, lookback window of 3 days), but
-- WITHOUT an index on event_id. It is here only to measure what the index saves: to find which
-- rows of the table match the new ones, PostgreSQL must now read the whole table every night.
{{ config(
    materialized='incremental',
    incremental_strategy='merge',
    unique_key='event_id'
) }}

with arrived as (
    select * from {{ source('lab172', 'events_landed') }}
    {% if is_incremental() %}
    where event_time >= (select max(event_time) - interval '3 days' from {{ this }})
    {% endif %}
)

{{ clean_events('arrived') }}
