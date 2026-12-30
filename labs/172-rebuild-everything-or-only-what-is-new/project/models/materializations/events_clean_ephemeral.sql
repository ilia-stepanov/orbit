-- The cleaned events as an EPHEMERAL model: dbt builds nothing in the database. A model that
-- refs it gets this SELECT pasted in as a CTE (a named subquery, "with ... as (...)") called
-- __dbt__cte__events_clean_ephemeral. Nobody can query it on its own.
-- The same SELECT is in three files, so that only the materialization differs.
{{ config(materialized='ephemeral') }}

{{ clean_events(source('lab172', 'events_landed')) }}
