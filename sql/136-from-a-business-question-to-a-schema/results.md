# Results of build.py on our server

The output of `uv run python sql/136-from-a-business-question-to-a-schema/build.py`, run on our server on 2026-12-27 (on a copy of the database). Every number below is a count or a sum of made-up rows from a fixed seed, so your run prints exactly the same, except the times in seconds: three runs took 8.4, 8.4 and 8.3 s in total.

```text
made up the world in 2.6 s; impressions lost in the outage: 88
built and filled in 7.5 s

| table_name | row_count |
|---|---|
| dim_ad | 24 |
| dim_advertiser | 4 |
| dim_campaign | 8 |
| dim_date | 28 |
| dim_experiment | 1 |
| dim_user | 10000 |
| dim_variant | 2 |
| fact_ad_click | 4182 |
| fact_ad_impression | 161421 |
| fact_assignment | 9371 |
| fact_conversion | 960 |
| fact_conversion_credit | 1207 |
| fact_exposure | 8506 |
| fact_feed_session | 185871 |
| source_billing_daily | 196 |

=== ads_metrics.sql ===

#### campaign_metrics

| campaign_id | name | billing | impressions | valid_clicks | invalid_clicks | ctr_pct | spend | cpc | purchases_7d | cvr_pct | cpa | roas |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | Lamps for winter | CPC | 27137 | 679 | 26 | 2.50 | 2037.00 | 3.00 | 70 | 10.3 | 29.10 | 4.92 |
| 2 | Lumen brand week | CPM | 7806 | 153 | 5 | 1.96 | 156.12 | 1.02 | 4 | 2.6 | 39.03 | 3.31 |
| 3 | Running season | CPC | 27099 | 697 | 18 | 2.57 | 3136.50 | 4.50 | 62 | 8.9 | 50.59 | 4.47 |
| 4 | New trail collection | CPM | 14124 | 283 | 12 | 2.00 | 459.03 | 1.62 | 32 | 11.3 | 14.34 | 11.12 |
| 5 | Pixel 12 launch | CPC | 18084 | 611 | 16 | 3.38 | 3666.00 | 6.00 | 36 | 5.9 | 101.83 | 10.65 |
| 6 | Trade in your phone | CPC | 12510 | 384 | 9 | 3.07 | 1536.00 | 4.00 | 49 | 12.8 | 31.35 | 27.36 |
| 7 | Fresh every day | CPM | 27648 | 562 | 21 | 2.03 | 414.72 | 0.74 | 87 | 15.5 | 4.77 | 11.60 |
| 8 | First order free delivery | CPC | 27013 | 687 | 19 | 2.54 | 1374.00 | 2.00 | 136 | 19.8 | 10.10 | 5.68 |

#### attribution_windows

| window_days | credited_purchases | pct_of_all_purchases | credited_value |
|---|---|---|---|
| 1 | 239 | 24.9 | 60471.51 |
| 7 | 476 | 49.6 | 123358.07 |
| 28 | 492 | 51.3 | 129536.61 |

#### conversion_lag

| click_week | week_starts | valid_clicks | purchases_7d | cvr_7d_pct | window_still_open |
|---|---|---|---|---|---|
| 45 | 2026-11-02 | 942 | 126 | 13.4 | False |
| 46 | 2026-11-09 | 897 | 110 | 12.3 | False |
| 47 | 2026-11-16 | 1128 | 134 | 11.9 | False |
| 48 | 2026-11-23 | 1098 | 106 | 9.7 | True |

=== engagement.sql ===

#### engagement_weekly

| iso_week | active_users | engaged_users | sessions_per_active_user | positions_per_session | ad_load_pct |
|---|---|---|---|---|---|
| 45 | 8525 | 4845 | 5.46 | 7.16 | 11.12 |
| 46 | 8471 | 4744 | 5.46 | 7.07 | 11.07 |
| 47 | 8491 | 4782 | 5.48 | 6.74 | 14.01 |
| 48 | 8507 | 4756 | 5.47 | 6.76 | 14.06 |

=== reconcile.sql ===

#### reconcile_totals

| side | impressions | valid_clicks | spend |
|---|---|---|---|
| billing (source) | 161509 | 4058 | 12788.43 |
| model | 161421 | 4056 | 12779.37 |

#### reconcile_mismatches

| campaign_id | day | billed_impressions | model_impressions | billed_clicks | model_clicks | billed_spend | model_spend |
|---|---|---|---|---|---|---|---|
| 3 | 2026-11-10 | 707 | 619 | 21 | 19 | 94.50 | 85.50 |

=== readout.sql ===

#### readout_eligibility

| variant | users | clicks_per_user | revenue_per_user | positions_per_user |
|---|---|---|---|---|
| control | 4726 | 0.1947 | 0.6232 | 68.86 |
| treatment | 4645 | 0.2799 | 0.9036 | 65.18 |

lift: clicks_per_user +43.8%, revenue_per_user +45.0%, positions_per_user -5.3%; treatment share of users 49.6%

#### readout_exposed

| variant | users | clicks_per_user | positions_per_user |
|---|---|---|---|
| control | 4325 | 0.2127 | 67.30 |
| treatment | 4181 | 0.3109 | 64.42 |

lift: clicks_per_user +46.2%, positions_per_user -4.3%; treatment share of users 49.2%

#### readout_first_ad

| variant | users | clicks_per_user | positions_per_user |
|---|---|---|---|
| control | 3469 | 0.2652 | 77.42 |
| treatment | 4181 | 0.3109 | 64.42 |

lift: clicks_per_user +17.2%, positions_per_user -16.8%; treatment share of users 54.7%

#### readout_four_weeks

| variant | users | clicks_per_user | positions_per_user |
|---|---|---|---|
| control | 4726 | 0.3891 | 137.58 |
| treatment | 4645 | 0.4760 | 136.72 |

lift: clicks_per_user +22.3%, positions_per_user -0.6%; treatment share of users 49.6%

#### readout_exposed_vs_all

| variant | users | clicks_per_user | positions_per_user |
|---|---|---|---|
| control | 4726 | 0.1947 | 68.86 |
| treatment | 4181 | 0.3109 | 64.42 |

lift: clicks_per_user +59.7%, positions_per_user -6.4%; treatment share of users 46.9%

=== bad_review.sql ===

#### bad_mixed_grain

| report_sum_all_rows | report_sum_daily_rows | model_impressions | campaign_days_twice |
|---|---|---|---|
| 329071 | 167650 | 161421 | 7 |

#### bad_stored_ctr

| daily_rows | daily_rows_ctr_disagrees | average_of_daily_ctr | ctr_of_the_sums |
|---|---|---|---|
| 203 | 38 | 2.637 | 2.570 |

#### bad_names_and_text_dates

| campaign_names | campaigns | latest_day_as_text | december_sorts_before_november |
|---|---|---|---|
| 9 | 8 | TOTAL | True |

#### bad_conversion_window

| period | clicks | conversions | conversions_per_100_clicks |
|---|---|---|---|
| 1: until 15/11 | 1886 | 236 | 12.51 |
| 2: from 16/11 | 2423 | 139 | 5.74 |

#### bad_events

| ids_used_by_two_kinds | spellings_of_type | events_without_user | users_in_both_groups | costs_stored_as_text | clicks_before_their_impression |
|---|---|---|---|---|---|
| 4180 | 4 | 342 | 151 | 4182 | 4182 |

=== review of modeling ===
0 findings

=== review of modeling_bad ===
campaign_report.*: no_primary_key: add a primary key that states the grain: it names one row and stops duplicates
campaign_report.*: no_table_comment: describe the table and its grain with COMMENT ON TABLE
campaign_report.campaign: no_column_comment: describe the column (meaning, unit) with COMMENT ON COLUMN
campaign_report.day: no_column_comment: describe the column (meaning, unit) with COMMENT ON COLUMN
campaign_report.day: date_as_text: store days as date and moments as timestamptz, not as text
campaign_report.impressions: no_column_comment: describe the column (meaning, unit) with COMMENT ON COLUMN
campaign_report.clicks: no_column_comment: describe the column (meaning, unit) with COMMENT ON COLUMN
campaign_report.ctr: no_column_comment: describe the column (meaning, unit) with COMMENT ON COLUMN
campaign_report.ctr: stored_ratio: store the top and the bottom of the ratio and divide in the query
campaign_report.spend: no_column_comment: describe the column (meaning, unit) with COMMENT ON COLUMN
campaign_report.spend: money_as_float: store money as numeric (exact decimals), never real or double precision
campaign_report.conversions: no_column_comment: describe the column (meaning, unit) with COMMENT ON COLUMN
campaign_report.cpa: no_column_comment: describe the column (meaning, unit) with COMMENT ON COLUMN
campaign_report.cpa: money_as_float: store money as numeric (exact decimals), never real or double precision
campaign_report.cpa: stored_ratio: store the top and the bottom of the ratio and divide in the query
events.*: no_primary_key: add a primary key that states the grain: it names one row and stops duplicates
events.*: no_table_comment: describe the table and its grain with COMMENT ON TABLE
events.id: no_column_comment: describe the column (meaning, unit) with COMMENT ON COLUMN
events.type: no_column_comment: describe the column (meaning, unit) with COMMENT ON COLUMN
events.user_id: no_column_comment: describe the column (meaning, unit) with COMMENT ON COLUMN
events.user_id: key_without_foreign_key: add a foreign key (REFERENCES), or rename it if it is not a key
events.user_id: nullable_foreign_key: make it NOT NULL and point unknown values to an 'unknown' row
events.campaign_id: no_column_comment: describe the column (meaning, unit) with COMMENT ON COLUMN
events.campaign_id: key_without_foreign_key: add a foreign key (REFERENCES), or rename it if it is not a key
events.campaign_id: nullable_foreign_key: make it NOT NULL and point unknown values to an 'unknown' row
events.variant: no_column_comment: describe the column (meaning, unit) with COMMENT ON COLUMN
events.payload: no_column_comment: describe the column (meaning, unit) with COMMENT ON COLUMN
events.payload: json_column: move the facts out of JSON into typed columns; keep JSON only for raw copies
events.created: no_column_comment: describe the column (meaning, unit) with COMMENT ON COLUMN
events.created: timestamp_without_time_zone: use timestamptz, so every moment is stored on one clock (UTC)
30 findings
     2 no_primary_key
     2 no_table_comment
    15 no_column_comment
     1 date_as_text
     2 stored_ratio
     2 money_as_float
     2 key_without_foreign_key
     2 nullable_foreign_key
     1 json_column
     1 timestamp_without_time_zone

rolled back: the database is as it was
total 8.4 s
```
