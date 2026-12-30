-- Incremental, strategy delete+insert, with the same lookback window of 3 days.
-- Each night: take the events of the window, DELETE from the table every row whose event_id is
-- among them, then INSERT them all. The same result as merge, done in two statements; PostgreSQL's
-- dbt uses it by default when a model has a unique_key and names no strategy.
{{ config(
    materialized='incremental',
    incremental_strategy='delete+insert',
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
