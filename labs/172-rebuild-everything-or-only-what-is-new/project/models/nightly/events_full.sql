-- Full rebuild: the whole table is made again from every event that has arrived, every night.
-- Simple and always right: this is the TRUTH that the incremental models are compared with.
{{ config(materialized='table') }}

{{ clean_events(source('lab172', 'events_landed')) }}
