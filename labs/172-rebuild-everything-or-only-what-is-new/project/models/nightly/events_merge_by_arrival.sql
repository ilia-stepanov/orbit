-- Incremental, strategy merge, watermark on the time the event ARRIVED (loaded_at).
-- Each night: take every row that arrived after the newest arrival in the table, whatever day it
-- happened, and merge it on event_id. Late events are caught however late they are, and an event
-- sent twice replaces itself. This needs a source that records when each row arrived.
{{ config(
    materialized='incremental',
    incremental_strategy='merge',
    unique_key='event_id',
    indexes=[{'columns': ['event_id'], 'unique': True}]
) }}

with arrived as (
    select * from {{ source('lab172', 'events_landed') }}
    {% if is_incremental() %}
    where loaded_at > (select max(loaded_at) from {{ this }})
    {% endif %}
)

{{ clean_events('arrived') }}
