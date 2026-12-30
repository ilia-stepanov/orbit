-- A summary built on top of events_clean_table: events and different visitors per day and type.
-- Always a table; what differs is what it reads (a table).
{{ config(materialized='table') }}

select
    event_date,
    event_type,
    count(*) as events,
    count(distinct visitor_id) as visitors
from {{ ref('events_clean_table') }}
group by event_date, event_type
