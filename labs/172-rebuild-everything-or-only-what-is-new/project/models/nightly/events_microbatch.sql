-- Incremental, strategy microbatch: dbt cuts time into batches of one day and builds each day as
-- its own query. The model's SQL has no filter of its own: because the source declares
-- event_time (see _lab172__sources.yml), dbt adds "event_time >= <day> and event_time < <next
-- day>" to the source for each batch. lookback=3: a normal run builds today's batch and the 3
-- before it, to catch late events. begin: the first day, used by the first build and by a full
-- refresh. On PostgreSQL each batch is MERGEd on unique_key, which is why it is required here.
-- The batches are days of UTC (the world's reference clock), not of the shop's clock.
{{ config(
    materialized='incremental',
    incremental_strategy='microbatch',
    event_time='event_time',
    batch_size='day',
    lookback=3,
    begin='2018-04-01',
    unique_key='event_id',
    indexes=[{'columns': ['event_id'], 'unique': True}]
) }}

{{ clean_events(source('lab172', 'events_landed')) }}
