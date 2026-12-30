-- Incremental, strategy merge, with a LOOKBACK WINDOW of 3 days on event_time.
-- Each night: take every event that happened in the 3 days before the newest event_time already
-- in the table (and after it), and MERGE them on event_id: a row whose event_id is already in the
-- table replaces the old row, a new event_id is inserted. Events up to about 3 days late are
-- caught and duplicates are impossible; an event that arrives later than the window is missed.
-- indexes: dbt creates this index when it creates the table. Without an index on event_id the
-- MERGE must look through the whole table to find each key (see events_merge_lookback_noindex).
{{ config(
    materialized='incremental',
    incremental_strategy='merge',
    unique_key='event_id',
    indexes=[{'columns': ['event_id'], 'unique': True}]
) }}

with arrived as (
    select * from {{ source('lab172', 'events_landed') }}
    {% if is_incremental() %}
    where event_time >= (select max(event_time) - interval '3 days' from {{ this }})
    {% endif %}
)

{{ clean_events('arrived') }}
