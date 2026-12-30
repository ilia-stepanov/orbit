-- A summary built on top of events_clean_ephemeral: events and different visitors per day
-- and type.
-- Always a table; what differs is what it reads (an ephemeral model, pasted in as a CTE).
{{ config(materialized='table') }}

select
    event_date,
    event_type,
    count(*) as events,
    count(distinct visitor_id) as visitors
from {{ ref('events_clean_ephemeral') }}
group by event_date, event_type
