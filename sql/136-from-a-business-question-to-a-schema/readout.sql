-- The readout of the experiment ads_earlier, the right way and three wrong ways
-- ('From a business question to a schema').
--
-- Run after `uv run python sql/136-from-a-business-question-to-a-schema/build.py --keep`:
--   docker exec -i orbit-postgres psql -U orbit -d orbit < sql/136-from-a-business-question-to-a-schema/readout.sql
--
-- Words used below:
--   assignment   the row "this user is in this group since this moment" (fact_assignment)
--   eligibility  who can enter the experiment: here everyone who opens the feed during it; the
--                moment of assignment is their first feed session of the experiment, BEFORE
--                the two groups see anything different
--   exposure     the first moment the groups differ for a user: position 3 on screen (an ad in
--                the treatment, a post in the control), logged in BOTH groups (fact_exposure)
--   per user     every metric is "total over the group's users / number of users", so a heavy
--                user and a light user each count once as a unit, and the group sizes cancel
--   lift         treatment / control - 1, in percent: +20% means the treatment is 1.2 times
--                the control
--   Every readout counts only events AFTER the user entered the experiment and BEFORE its end.

SET search_path = modeling;

-- query: readout_eligibility
-- The right readout: every assigned user, from the moment of assignment.
WITH x AS (SELECT * FROM dim_experiment WHERE experiment_id = 'ads_earlier'),
units AS (
    SELECT a.user_id, a.variant, a.assigned_at AS since, x.ends_at
    FROM fact_assignment AS a JOIN x USING (experiment_id)
),
per_user AS (
    SELECT u.user_id, u.variant,
           (SELECT count(*) FROM fact_ad_click AS c
             WHERE c.user_id = u.user_id AND c.is_valid
               AND c.clicked_at >= u.since AND c.clicked_at < u.ends_at) AS clicks,
           (SELECT coalesce(sum(i.cost), 0) FROM fact_ad_impression AS i
             WHERE i.user_id = u.user_id AND i.shown_at >= u.since AND i.shown_at < u.ends_at)
         + (SELECT coalesce(sum(c.cost), 0) FROM fact_ad_click AS c
             WHERE c.user_id = u.user_id AND c.clicked_at >= u.since AND c.clicked_at < u.ends_at)
           AS revenue,
           (SELECT coalesce(sum(s.positions_viewed), 0) FROM fact_feed_session AS s
             WHERE s.user_id = u.user_id AND s.started_at >= u.since AND s.started_at < u.ends_at)
           AS positions
    FROM units AS u
)
SELECT variant, count(*) AS users,
       round(avg(clicks), 4) AS clicks_per_user,
       round(avg(revenue), 4) AS revenue_per_user,
       round(avg(positions), 2) AS positions_per_user
FROM per_user
GROUP BY variant
ORDER BY variant;

-- query: readout_exposed
-- Also right, and sharper: only the users who reached position 3 (in both groups), from that
-- moment. It leaves out users the change could not touch.
WITH x AS (SELECT * FROM dim_experiment WHERE experiment_id = 'ads_earlier'),
units AS (
    SELECT e.user_id, a.variant, e.first_exposed_at AS since, x.ends_at
    FROM fact_exposure AS e
    JOIN fact_assignment AS a USING (experiment_id, user_id)
    JOIN x USING (experiment_id)
),
per_user AS (
    SELECT u.user_id, u.variant,
           (SELECT count(*) FROM fact_ad_click AS c
             WHERE c.user_id = u.user_id AND c.is_valid
               AND c.clicked_at >= u.since AND c.clicked_at < u.ends_at) AS clicks,
           (SELECT coalesce(sum(s.positions_viewed), 0) FROM fact_feed_session AS s
             WHERE s.user_id = u.user_id AND s.started_at >= u.since AND s.started_at < u.ends_at)
           AS positions
    FROM units AS u
)
SELECT variant, count(*) AS users,
       round(avg(clicks), 4) AS clicks_per_user,
       round(avg(positions), 2) AS positions_per_user
FROM per_user
GROUP BY variant
ORDER BY variant;

-- query: readout_first_ad
-- WRONG: as if users were assigned when they first saw an ad. The treatment shows its first ad
-- at position 3, the control at position 6, so the change itself decides who gets a row.
WITH x AS (SELECT * FROM dim_experiment WHERE experiment_id = 'ads_earlier'),
first_ad AS (
    SELECT i.user_id, min(i.shown_at) AS since
    FROM fact_ad_impression AS i, x
    WHERE i.shown_at >= x.starts_at AND i.shown_at < x.ends_at
    GROUP BY i.user_id
),
units AS (
    SELECT f.user_id, a.variant, f.since, x.ends_at
    FROM first_ad AS f
    JOIN fact_assignment AS a ON a.user_id = f.user_id AND a.experiment_id = 'ads_earlier'
    CROSS JOIN x
),
per_user AS (
    SELECT u.user_id, u.variant,
           (SELECT count(*) FROM fact_ad_click AS c
             WHERE c.user_id = u.user_id AND c.is_valid
               AND c.clicked_at >= u.since AND c.clicked_at < u.ends_at) AS clicks,
           (SELECT coalesce(sum(s.positions_viewed), 0) FROM fact_feed_session AS s
             WHERE s.user_id = u.user_id AND s.started_at >= u.since AND s.started_at < u.ends_at)
           AS positions
    FROM units AS u
)
SELECT variant, count(*) AS users,
       round(avg(clicks), 4) AS clicks_per_user,
       round(avg(positions), 2) AS positions_per_user
FROM per_user
GROUP BY variant
ORDER BY variant;

-- query: readout_four_weeks
-- WRONG: the assigned users, but their events of all four weeks, also the two weeks before the
-- experiment, when both groups saw the same feed.
WITH units AS (
    SELECT a.user_id, a.variant FROM fact_assignment AS a WHERE a.experiment_id = 'ads_earlier'
),
per_user AS (
    SELECT u.user_id, u.variant,
           (SELECT count(*) FROM fact_ad_click AS c
             WHERE c.user_id = u.user_id AND c.is_valid) AS clicks,
           (SELECT coalesce(sum(s.positions_viewed), 0) FROM fact_feed_session AS s
             WHERE s.user_id = u.user_id) AS positions
    FROM units AS u
)
SELECT variant, count(*) AS users,
       round(avg(clicks), 4) AS clicks_per_user,
       round(avg(positions), 2) AS positions_per_user
FROM per_user
GROUP BY variant
ORDER BY variant;

-- query: readout_exposed_vs_all
-- WRONG: the treatment's exposed users against ALL control users. Exposed users are the ones
-- who scroll, so they click more anyway: the comparison is not like with like.
WITH x AS (SELECT * FROM dim_experiment WHERE experiment_id = 'ads_earlier'),
units AS (
    SELECT a.user_id, a.variant,
           CASE WHEN a.variant = 'treatment' THEN e.first_exposed_at ELSE a.assigned_at END AS since,
           x.ends_at
    FROM fact_assignment AS a
    JOIN x USING (experiment_id)
    LEFT JOIN fact_exposure AS e USING (experiment_id, user_id)
    WHERE a.variant = 'control' OR e.user_id IS NOT NULL
),
per_user AS (
    SELECT u.user_id, u.variant,
           (SELECT count(*) FROM fact_ad_click AS c
             WHERE c.user_id = u.user_id AND c.is_valid
               AND c.clicked_at >= u.since AND c.clicked_at < u.ends_at) AS clicks,
           (SELECT coalesce(sum(s.positions_viewed), 0) FROM fact_feed_session AS s
             WHERE s.user_id = u.user_id AND s.started_at >= u.since AND s.started_at < u.ends_at)
           AS positions
    FROM units AS u
)
SELECT variant, count(*) AS users,
       round(avg(clicks), 4) AS clicks_per_user,
       round(avg(positions), 2) AS positions_per_user
FROM per_user
GROUP BY variant
ORDER BY variant;
