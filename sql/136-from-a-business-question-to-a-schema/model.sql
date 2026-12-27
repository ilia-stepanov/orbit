-- The physical model of Orbit's feed, ads and experiments ('From a business question to a schema').
--
-- build.py runs this file inside one transaction, in a schema of its own, `modeling`, and fills
-- it with the made-up rows of world.py. Read it from the top: dimensions first, then one fact
-- table per business process, each with its grain written in its COMMENT. The COMMENT ON lines
-- are the data dictionary: `uv run python -m orbit.star.review --dictionary modeling` prints them.
--
-- Words used below:
--   bigint, smallint      whole numbers (bigint up to about 9 * 10^18, smallint up to 32,767)
--   numeric(12, 6)        an exact decimal number with 12 digits, 6 after the point: money
--                         that is never rounded by the computer, unlike real or double
--   timestamptz           a moment in time, stored in UTC (the world's reference clock)
--   PRIMARY KEY           the column(s) whose value names one row: unique and never NULL
--   REFERENCES            a foreign key: the value must exist in the other table
--   NOT NULL              the column must always have a value
--   CHECK                 a rule every row must follow, checked by the database on insert
--   UNIQUE                no two rows may have the same value

CREATE SCHEMA modeling;
COMMENT ON SCHEMA modeling IS 'Made-up feed, ads and one experiment of Orbit, modeled from the questions (page 136)';

-- ---------------------------------------------------------------------------------------------
-- Dimensions: the things that take part in events (who, what, when).
-- ---------------------------------------------------------------------------------------------

CREATE TABLE modeling.dim_date (
    date_key     integer  PRIMARY KEY,               -- YYYYMMDD, such as 20261116
    full_date    date     NOT NULL UNIQUE,
    iso_week     smallint NOT NULL,
    iso_weekday  smallint NOT NULL CHECK (iso_weekday BETWEEN 1 AND 7),
    is_weekend   boolean  NOT NULL
);
COMMENT ON TABLE modeling.dim_date IS 'Calendar. Grain: one row per day (UTC) of the four weeks of data.';
COMMENT ON COLUMN modeling.dim_date.date_key IS 'The day as the number YYYYMMDD, such as 20261116';
COMMENT ON COLUMN modeling.dim_date.full_date IS 'The day as a date';
COMMENT ON COLUMN modeling.dim_date.iso_week IS 'ISO 8601 week number (weeks run Monday to Sunday)';
COMMENT ON COLUMN modeling.dim_date.iso_weekday IS '1 = Monday ... 7 = Sunday';
COMMENT ON COLUMN modeling.dim_date.is_weekend IS 'True on Saturday and Sunday';

CREATE TABLE modeling.dim_user (
    user_id      bigint PRIMARY KEY,
    signup_date  date   NOT NULL,
    platform     text   NOT NULL CHECK (platform IN ('android', 'ios', 'web'))
);
COMMENT ON TABLE modeling.dim_user IS 'People who use the feed. Grain: one row per user.';
COMMENT ON COLUMN modeling.dim_user.user_id IS 'Orbit''s user id; never reused for another person';
COMMENT ON COLUMN modeling.dim_user.signup_date IS 'Day the account was created';
COMMENT ON COLUMN modeling.dim_user.platform IS 'Main app the user opens the feed in: android, ios or web';

CREATE TABLE modeling.dim_advertiser (
    advertiser_id  integer PRIMARY KEY,
    name           text    NOT NULL,
    industry       text    NOT NULL
);
COMMENT ON TABLE modeling.dim_advertiser IS 'Companies that buy ads. Grain: one row per advertiser.';
COMMENT ON COLUMN modeling.dim_advertiser.advertiser_id IS 'Orbit''s advertiser id';
COMMENT ON COLUMN modeling.dim_advertiser.name IS 'Name of the advertiser (made up)';
COMMENT ON COLUMN modeling.dim_advertiser.industry IS 'What the advertiser sells: home, fashion, electronics, groceries';

CREATE TABLE modeling.dim_campaign (
    campaign_id    integer       PRIMARY KEY,
    advertiser_id  integer       NOT NULL REFERENCES modeling.dim_advertiser,
    name           text          NOT NULL,
    objective      text          NOT NULL CHECK (objective IN ('sales', 'awareness', 'leads')),
    billing        text          NOT NULL CHECK (billing IN ('CPC', 'CPM')),
    bid            numeric(10, 2) NOT NULL CHECK (bid > 0),
    first_day      date          NOT NULL,
    last_day       date          NOT NULL,
    CHECK (first_day <= last_day)
);
COMMENT ON TABLE modeling.dim_campaign IS 'Ad campaigns. Grain: one row per campaign. Campaign ids are never reused.';
COMMENT ON COLUMN modeling.dim_campaign.campaign_id IS 'Orbit''s campaign id';
COMMENT ON COLUMN modeling.dim_campaign.advertiser_id IS 'The advertiser who pays for the campaign';
COMMENT ON COLUMN modeling.dim_campaign.name IS 'Name the advertiser gave the campaign; may change, the id does not';
COMMENT ON COLUMN modeling.dim_campaign.objective IS 'What the advertiser wants: sales, awareness or leads';
COMMENT ON COLUMN modeling.dim_campaign.billing IS 'CPC: charged per valid click; CPM: charged per thousand impressions';
COMMENT ON COLUMN modeling.dim_campaign.bid IS 'Price in reais: per click (CPC) or per thousand impressions (CPM)';
COMMENT ON COLUMN modeling.dim_campaign.first_day IS 'First day the campaign may be shown';
COMMENT ON COLUMN modeling.dim_campaign.last_day IS 'Last day the campaign may be shown (included)';

CREATE TABLE modeling.dim_ad (
    ad_id        integer PRIMARY KEY,
    campaign_id  integer NOT NULL REFERENCES modeling.dim_campaign,
    format       text    NOT NULL CHECK (format IN ('image', 'video', 'carousel'))
);
COMMENT ON TABLE modeling.dim_ad IS 'Ads (creatives). Grain: one row per ad; every ad belongs to one campaign.';
COMMENT ON COLUMN modeling.dim_ad.ad_id IS 'Orbit''s ad id';
COMMENT ON COLUMN modeling.dim_ad.campaign_id IS 'The campaign the ad belongs to';
COMMENT ON COLUMN modeling.dim_ad.format IS 'image, video or carousel';

CREATE TABLE modeling.dim_experiment (
    experiment_id     text        PRIMARY KEY,
    hypothesis        text        NOT NULL,
    unit              text        NOT NULL,
    eligibility       text        NOT NULL,
    exposure          text        NOT NULL,
    starts_at         timestamptz NOT NULL,
    ends_at           timestamptz NOT NULL,
    primary_metric    text        NOT NULL,
    guardrail_metric  text        NOT NULL,
    CHECK (starts_at < ends_at)
);
COMMENT ON TABLE modeling.dim_experiment IS 'A/B tests, written down before they start. Grain: one row per experiment.';
COMMENT ON COLUMN modeling.dim_experiment.experiment_id IS 'Short name of the experiment, such as ads_earlier';
COMMENT ON COLUMN modeling.dim_experiment.hypothesis IS 'What we expect to change, and why';
COMMENT ON COLUMN modeling.dim_experiment.unit IS 'What is split at random: here a user';
COMMENT ON COLUMN modeling.dim_experiment.eligibility IS 'Who can enter, and the moment of assignment';
COMMENT ON COLUMN modeling.dim_experiment.exposure IS 'The first moment the groups differ for a user, logged in every group';
COMMENT ON COLUMN modeling.dim_experiment.starts_at IS 'Start of the experiment (included)';
COMMENT ON COLUMN modeling.dim_experiment.ends_at IS 'End of the experiment (excluded)';
COMMENT ON COLUMN modeling.dim_experiment.primary_metric IS 'The one number that decides';
COMMENT ON COLUMN modeling.dim_experiment.guardrail_metric IS 'A number that must not get worse';

CREATE TABLE modeling.dim_variant (
    experiment_id  text         NOT NULL REFERENCES modeling.dim_experiment,
    variant        text         NOT NULL,
    share          numeric(5, 2) NOT NULL CHECK (share > 0 AND share <= 100),
    description    text         NOT NULL,
    PRIMARY KEY (experiment_id, variant)
);
COMMENT ON TABLE modeling.dim_variant IS 'The groups of each experiment. Grain: one row per experiment and group.';
COMMENT ON COLUMN modeling.dim_variant.experiment_id IS 'The experiment';
COMMENT ON COLUMN modeling.dim_variant.variant IS 'Name of the group: control or treatment';
COMMENT ON COLUMN modeling.dim_variant.share IS 'Planned share of the units, in percent';
COMMENT ON COLUMN modeling.dim_variant.description IS 'What this group sees';

-- ---------------------------------------------------------------------------------------------
-- Facts: one table per business process, each at its own grain.
-- ---------------------------------------------------------------------------------------------

CREATE TABLE modeling.fact_feed_session (
    session_id        bigint      PRIMARY KEY,
    user_id           bigint      NOT NULL REFERENCES modeling.dim_user,
    date_key          integer     NOT NULL REFERENCES modeling.dim_date,
    started_at        timestamptz NOT NULL,
    positions_viewed  integer     NOT NULL CHECK (positions_viewed >= 1)
);
COMMENT ON TABLE modeling.fact_feed_session IS 'Process: using the feed. Grain: one row per feed session (open to leave).';
COMMENT ON COLUMN modeling.fact_feed_session.session_id IS 'Id of the session';
COMMENT ON COLUMN modeling.fact_feed_session.user_id IS 'Who opened the feed';
COMMENT ON COLUMN modeling.fact_feed_session.date_key IS 'Day the session started (UTC)';
COMMENT ON COLUMN modeling.fact_feed_session.started_at IS 'Moment the feed was opened';
COMMENT ON COLUMN modeling.fact_feed_session.positions_viewed IS 'How far down the user scrolled: posts and ads seen. Additive.';

CREATE TABLE modeling.fact_ad_impression (
    impression_id  bigint         PRIMARY KEY,
    session_id     bigint         NOT NULL REFERENCES modeling.fact_feed_session,
    user_id        bigint         NOT NULL REFERENCES modeling.dim_user,
    ad_id          integer        NOT NULL REFERENCES modeling.dim_ad,
    date_key       integer        NOT NULL REFERENCES modeling.dim_date,
    shown_at       timestamptz    NOT NULL,
    position       integer        NOT NULL CHECK (position >= 1),
    cost           numeric(12, 6) NOT NULL DEFAULT 0 CHECK (cost >= 0)
);
COMMENT ON TABLE modeling.fact_ad_impression IS 'Process: showing ads. Grain: one row per ad shown on a screen.';
COMMENT ON COLUMN modeling.fact_ad_impression.impression_id IS 'Id of the impression, given by the ad server';
COMMENT ON COLUMN modeling.fact_ad_impression.session_id IS 'The feed session it was shown in';
COMMENT ON COLUMN modeling.fact_ad_impression.user_id IS 'Who saw it';
COMMENT ON COLUMN modeling.fact_ad_impression.ad_id IS 'Which ad';
COMMENT ON COLUMN modeling.fact_ad_impression.date_key IS 'Day it was shown (UTC)';
COMMENT ON COLUMN modeling.fact_ad_impression.shown_at IS 'Moment it came on screen';
COMMENT ON COLUMN modeling.fact_ad_impression.position IS 'Place in the feed, from the top';
COMMENT ON COLUMN modeling.fact_ad_impression.cost IS 'What the advertiser is charged for this impression, reais (CPM campaigns; 0 for CPC). Additive.';

CREATE TABLE modeling.fact_ad_click (
    click_id       bigint         PRIMARY KEY,
    impression_id  bigint         NOT NULL UNIQUE REFERENCES modeling.fact_ad_impression,
    user_id        bigint         NOT NULL REFERENCES modeling.dim_user,
    ad_id          integer        NOT NULL REFERENCES modeling.dim_ad,
    date_key       integer        NOT NULL REFERENCES modeling.dim_date,
    clicked_at     timestamptz    NOT NULL,
    is_valid       boolean        NOT NULL,
    cost           numeric(12, 6) NOT NULL DEFAULT 0 CHECK (cost >= 0),
    CHECK (is_valid OR cost = 0)
);
COMMENT ON TABLE modeling.fact_ad_click IS 'Process: clicking ads. Grain: one row per click; at most one click per impression.';
COMMENT ON COLUMN modeling.fact_ad_click.click_id IS 'Id of the click';
COMMENT ON COLUMN modeling.fact_ad_click.impression_id IS 'The impression that was clicked';
COMMENT ON COLUMN modeling.fact_ad_click.user_id IS 'Who clicked (copied from the impression, so the table can be read alone)';
COMMENT ON COLUMN modeling.fact_ad_click.ad_id IS 'Which ad (copied from the impression)';
COMMENT ON COLUMN modeling.fact_ad_click.date_key IS 'Day of the click (UTC)';
COMMENT ON COLUMN modeling.fact_ad_click.clicked_at IS 'Moment of the click';
COMMENT ON COLUMN modeling.fact_ad_click.is_valid IS 'False when the fraud filter threw the click out; such clicks are never charged';
COMMENT ON COLUMN modeling.fact_ad_click.cost IS 'What the advertiser is charged for this click, reais (valid clicks of CPC campaigns). Additive.';

CREATE TABLE modeling.fact_conversion (
    conversion_id  bigint         PRIMARY KEY,
    user_id        bigint         NOT NULL REFERENCES modeling.dim_user,
    advertiser_id  integer        NOT NULL REFERENCES modeling.dim_advertiser,
    date_key       integer        NOT NULL REFERENCES modeling.dim_date,
    converted_at   timestamptz    NOT NULL,
    value          numeric(12, 2) NOT NULL CHECK (value >= 0)
);
COMMENT ON TABLE modeling.fact_conversion IS 'Process: buying at an advertiser (reported by the advertiser). Grain: one row per purchase. Knows nothing about ads.';
COMMENT ON COLUMN modeling.fact_conversion.conversion_id IS 'Id of the purchase';
COMMENT ON COLUMN modeling.fact_conversion.user_id IS 'Who bought';
COMMENT ON COLUMN modeling.fact_conversion.advertiser_id IS 'Where';
COMMENT ON COLUMN modeling.fact_conversion.date_key IS 'Day of the purchase (UTC)';
COMMENT ON COLUMN modeling.fact_conversion.converted_at IS 'Moment of the purchase';
COMMENT ON COLUMN modeling.fact_conversion.value IS 'What the user paid, reais. Additive.';

CREATE TABLE modeling.fact_conversion_credit (
    conversion_id  bigint  NOT NULL REFERENCES modeling.fact_conversion,
    rule           text    NOT NULL CHECK (rule IN ('last_click')),
    window_days    integer NOT NULL CHECK (window_days > 0),
    click_id       bigint  NOT NULL REFERENCES modeling.fact_ad_click,
    PRIMARY KEY (conversion_id, rule, window_days)
);
COMMENT ON TABLE modeling.fact_conversion_credit IS 'Derived: which click gets the credit for a purchase. Grain: one row per purchase, rule and window; purchases with no click in the window have no row.';
COMMENT ON COLUMN modeling.fact_conversion_credit.conversion_id IS 'The purchase';
COMMENT ON COLUMN modeling.fact_conversion_credit.rule IS 'Attribution rule: last_click = the latest valid click on the same advertiser before the purchase';
COMMENT ON COLUMN modeling.fact_conversion_credit.window_days IS 'Attribution window: the click must be at most this many days before the purchase';
COMMENT ON COLUMN modeling.fact_conversion_credit.click_id IS 'The click that gets the credit';

CREATE TABLE modeling.fact_assignment (
    experiment_id  text        NOT NULL,
    user_id        bigint      NOT NULL REFERENCES modeling.dim_user,
    variant        text        NOT NULL,
    assigned_at    timestamptz NOT NULL,
    PRIMARY KEY (experiment_id, user_id),
    FOREIGN KEY (experiment_id, variant) REFERENCES modeling.dim_variant
);
COMMENT ON TABLE modeling.fact_assignment IS 'Process: putting users into groups. Grain: one row per experiment and user; a user is in exactly one group.';
COMMENT ON COLUMN modeling.fact_assignment.experiment_id IS 'The experiment';
COMMENT ON COLUMN modeling.fact_assignment.user_id IS 'The user (the unit of the experiment)';
COMMENT ON COLUMN modeling.fact_assignment.variant IS 'The group the user is in, for the whole experiment';
COMMENT ON COLUMN modeling.fact_assignment.assigned_at IS 'Moment of assignment: the first feed session of the experiment (eligibility). Only events after it count.';

CREATE TABLE modeling.fact_exposure (
    experiment_id     text        NOT NULL,
    user_id           bigint      NOT NULL,
    first_exposed_at  timestamptz NOT NULL,
    PRIMARY KEY (experiment_id, user_id),
    FOREIGN KEY (experiment_id, user_id) REFERENCES modeling.fact_assignment
);
COMMENT ON TABLE modeling.fact_exposure IS 'Process: reaching the changed part of the product. Grain: one row per experiment and assigned user, the first time only; logged in every group.';
COMMENT ON COLUMN modeling.fact_exposure.experiment_id IS 'The experiment';
COMMENT ON COLUMN modeling.fact_exposure.user_id IS 'The assigned user';
COMMENT ON COLUMN modeling.fact_exposure.first_exposed_at IS 'First moment position 3 came on screen, where the groups differ (an ad in treatment, a post in control)';

-- ---------------------------------------------------------------------------------------------
-- The source we reconcile with: the ad server's billing, what advertisers were charged.
-- ---------------------------------------------------------------------------------------------

CREATE TABLE modeling.source_billing_daily (
    campaign_id    integer        NOT NULL REFERENCES modeling.dim_campaign,
    day            date           NOT NULL,
    impressions    integer        NOT NULL CHECK (impressions >= 0),
    valid_clicks   integer        NOT NULL CHECK (valid_clicks >= 0),
    spend          numeric(12, 2) NOT NULL CHECK (spend >= 0),
    PRIMARY KEY (campaign_id, day)
);
COMMENT ON TABLE modeling.source_billing_daily IS 'Copy of the ad server''s billing, the source of truth for money. Grain: one row per campaign per day (UTC).';
COMMENT ON COLUMN modeling.source_billing_daily.campaign_id IS 'The campaign charged';
COMMENT ON COLUMN modeling.source_billing_daily.day IS 'The day (UTC)';
COMMENT ON COLUMN modeling.source_billing_daily.impressions IS 'Impressions the ad server counted';
COMMENT ON COLUMN modeling.source_billing_daily.valid_clicks IS 'Valid clicks the ad server counted';
COMMENT ON COLUMN modeling.source_billing_daily.spend IS 'What the campaign was charged that day, reais';

-- Indexes for the joins the questions make most (a primary key already has its own index).
CREATE INDEX ON modeling.fact_ad_click (user_id, clicked_at);
CREATE INDEX ON modeling.fact_conversion (user_id, converted_at);
CREATE INDEX ON modeling.fact_feed_session (user_id, started_at);
CREATE INDEX ON modeling.fact_ad_impression (user_id, shown_at);
