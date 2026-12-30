-- The cleaned events (one row per event, with its day on the shop's clock) as a VIEW: dbt saves
-- the query, no rows are stored, and the query runs again every time someone reads the view.
-- The same SELECT is in three files, so that only the materialization differs.
{{ config(materialized='view') }}

{{ clean_events(source('lab172', 'events_landed')) }}
