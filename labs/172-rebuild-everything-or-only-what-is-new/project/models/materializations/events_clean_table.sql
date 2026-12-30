-- The cleaned events as a TABLE: dbt runs the query once per build and stores the rows.
-- The same SELECT is in three files, so that only the materialization differs.
{{ config(materialized='table') }}

{{ clean_events(source('lab172', 'events_landed')) }}
