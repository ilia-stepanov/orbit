-- Give each purchase's credit to one click: the latest valid click on the same advertiser
-- within the attribution window before the purchase ('From a business question to a schema').
--
-- build.py runs this after loading the facts. It fills modeling.fact_conversion_credit with one
-- row per purchase, rule and window: three windows (1, 7 and 28 days), the same rule. Storing the
-- window as a column, instead of overwriting one answer, lets a report compare windows and lets
-- the rule change later without losing the old numbers.
--
-- Words used below:
--   CROSS JOIN (VALUES ...)  pairs every purchase with each of the three windows
--   CROSS JOIN LATERAL       runs the subquery once per row on its left, and may use that row's
--                            columns (here: this purchase's user, advertiser, moment, window).
--                            Rows for which the subquery finds nothing are dropped.
--   make_interval(days => n) the length "n days"
--   the window               (purchase - n days, purchase]: a click exactly n days before does
--                            not count; a click at the same second as the purchase does

INSERT INTO modeling.fact_conversion_credit (conversion_id, rule, window_days, click_id)
SELECT cv.conversion_id, 'last_click', w.window_days, last_click.click_id
FROM modeling.fact_conversion AS cv
CROSS JOIN (VALUES (1), (7), (28)) AS w (window_days)
CROSS JOIN LATERAL (
    SELECT c.click_id
    FROM modeling.fact_ad_click AS c
    JOIN modeling.dim_ad AS a USING (ad_id)
    JOIN modeling.dim_campaign AS cp USING (campaign_id)
    WHERE c.user_id = cv.user_id                     -- the same person
      AND cp.advertiser_id = cv.advertiser_id        -- an ad of the shop they bought at
      AND c.is_valid                                 -- robots get no credit
      AND c.clicked_at <= cv.converted_at            -- before the purchase
      AND c.clicked_at > cv.converted_at - make_interval(days => w.window_days)
    ORDER BY c.clicked_at DESC, c.click_id DESC      -- the latest click wins
    LIMIT 1
) AS last_click;
