-- The same model as events_merge_by_arrival (merge on event_id, watermark on loaded_at), made to
-- stay fast when the table is large. Two changes:
-- 1. An index on loaded_at in the table, so that "the newest loaded_at" is read from the end of
--    the index instead of from every row of the table.
-- 2. The watermark is read FIRST, with run_query (dbt's function that runs a query while it
--    writes the SQL), and written into the SQL as a plain value. With a subquery instead,
--    PostgreSQL must plan the query before it knows the value, and may decide to read the whole
--    source; with the value written in, it uses the source's index on loaded_at.
-- execute: false while dbt only reads the project (parse), when no query may run.
{{ config(
    materialized='incremental',
    incremental_strategy='merge',
    unique_key='event_id',
    indexes=[
        {'columns': ['event_id'], 'unique': True},
        {'columns': ['loaded_at']},
    ]
) }}

{%- set watermark = none %}
{%- if execute and is_incremental() %}
    {%- set watermark = run_query('select max(loaded_at) from ' ~ this).columns[0].values()[0] %}
{%- endif %}

with arrived as (
    select * from {{ source('lab172', 'events_landed') }}
    {% if watermark is not none %}
    where loaded_at > '{{ watermark }}'
    {% endif %}
)

{{ clean_events('arrived') }}
