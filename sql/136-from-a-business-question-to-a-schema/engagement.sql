-- Engagement of the feed, week by week, from one fact table ('From a business question to a schema').
--
-- Run after `uv run python sql/136-from-a-business-question-to-a-schema/build.py --keep`:
--   docker exec -i orbit-postgres psql -U orbit -d orbit < sql/136-from-a-business-question-to-a-schema/engagement.sql
--
-- Words used below:
--   active user     a user with at least one feed session in the week (weekly active users)
--   engaged user    a user active on at least 3 different days of the week: the north-star
--                   candidate of the page, "weekly engaged users"
--   ad load         ads per 100 positions viewed: a guardrail, the share of the feed that is ads
--   Weeks are ISO weeks (Monday to Sunday) from the calendar table dim_date. The experiment
--   ads_earlier runs in weeks 47 and 48 for the users it assigned.

SET search_path = modeling;

-- query: engagement_weekly
WITH user_week AS (                     -- grain: one user in one week
    SELECT d.iso_week, s.user_id,
           count(*) AS sessions,
           count(DISTINCT s.date_key) AS active_days,
           sum(s.positions_viewed) AS positions
    FROM fact_feed_session AS s JOIN dim_date AS d USING (date_key)
    GROUP BY d.iso_week, s.user_id
),
ads AS (                                -- grain: one week
    SELECT d.iso_week, count(*) AS impressions
    FROM fact_ad_impression AS i JOIN dim_date AS d USING (date_key)
    GROUP BY d.iso_week
)
SELECT w.iso_week,
       count(*) AS active_users,
       count(*) FILTER (WHERE w.active_days >= 3) AS engaged_users,
       round(sum(w.sessions)::numeric / count(*), 2) AS sessions_per_active_user,
       round(sum(w.positions)::numeric / sum(w.sessions), 2) AS positions_per_session,
       round(100.0 * a.impressions / sum(w.positions), 2) AS ad_load_pct
FROM user_week AS w JOIN ads AS a USING (iso_week)
GROUP BY w.iso_week, a.impressions
ORDER BY w.iso_week;
