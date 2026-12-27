# SQL exam: ctx-samples

Variant **ctx-samples**: schema as context, layers: names + descriptions + samples.
Model `qwen3-8b`, prompt hash `0e02d6f24e37`, split `fa1bf1219489` (44 exam questions), notes `df0397ab16dd`, commit `593a5d6` (dirty), database `orbit_p10`, made 2026-12-27T01:12:50+00:00.

| Score | Questions | 95% range |
|---|---|---|
| execution accuracy, strict | 1/44 (2%) | 0.00 to 0.07 |
| execution accuracy, lenient (extra columns forgiven) | 1/44 (2%) | 0.00 to 0.07 |
| exact match (same SQL text after sqlglot) | 0/44 (0%) | 0.00 to 0.00 |
| a query ran | 34/44 (77%) | 0.65 to 0.90 |

Tries: {1: 27, 2: 6, 3: 11}; repaired 7 (right after it: 0); failed tries stopped by {'database error': 32, 'reply': 3, 'timeout': 3}.
Right by result but not by text: 1. Same text but wrong result: 0.
Model seconds per question (median): 18.38; database: generated 0.2825 s, verified 0.3979 s; questions really asked now: 44; wall time 1359.7 s.

| Folder | Questions | Strict | Lenient | Exact |
|---|---|---|---|---|
| 038-window-functions-ranking | 4 | 0 | 0 | 0 |
| 039-window-functions-running-totals | 4 | 0 | 0 | 0 |
| 040-window-functions-comparing-rows-in-time | 5 | 0 | 0 | 0 |
| 042-product-metrics-active-users-retention-churn | 6 | 0 | 0 | 0 |
| 043-funnels-and-pivots | 7 | 0 | 0 | 0 |
| 044-sessions-streaks-and-overlaps | 4 | 0 | 0 | 0 |
| 045-time-dates-and-missing-days | 6 | 1 | 1 | 0 |
| 046-messy-data-in-sql | 6 | 0 | 0 | 0 |
| 047-why-did-the-number-drop | 1 | 0 | 0 | 0 |
| 048-review-the-sql-round | 1 | 0 | 0 | 0 |

| Question | Verdict | Tries |
|---|---|---|
| sellers_with_top3_order_counts_per_city | FAIL: no result (database error: column "seller_id" does not exist) | 3 |
| states_with_fewest_sellers | FAIL: 1 rows, the verified answer has 5 | 1 |
| top3_sellers_by_revenue_per_city | FAIL: 893 rows, the verified answer has 1083 | 2 |
| top_category_per_customer_state | FAIL: 28 rows, the verified answer has 27 | 1 |
| library_category_share_of_month | FAIL: 24 rows, the verified answer has 22 | 2 |
| library_half_of_revenue | FAIL: no generated column has the values of 'day' | 1 |
| library_running_total | FAIL: 614 rows, the verified answer has 616 | 1 |
| library_year_to_date | FAIL: 242 rows, the verified answer has 616 | 1 |
| average_revenue_per_weekday | FAIL: no result (database error: function pg_catalog.extract(unknown, numeric) does not exist (hint: You might ne) | 3 |
| revenue_day_over_day | FAIL: 613 rows, the verified answer has 616 | 1 |
| revenue_month_over_month | FAIL: 23 rows, the verified answer has 24 | 1 |
| revenue_same_day_last_week | FAIL: 22 rows, the verified answer has 616 | 1 |
| share_of_people_who_ordered_again | FAIL: no generated column has the values of 'ordered_again' | 1 |
| customers_by_number_of_orders | FAIL: no result (database error: column "customer_unique_id" does not exist) | 3 |
| monthly_churn | FAIL: 121 rows, the verified answer has 3 | 1 |
| monthly_new_retained_resurrected_churned | FAIL: no result (database error: column "visit_date" does not exist) | 3 |
| order_cohorts_2017_repeat_months | FAIL: no SQL in the reply | 3 |
| page_dwell_time_histogram | FAIL: 5 rows, the verified answer has 6 | 1 |
| retention_d1_d7_d30_by_monthly_cohort | FAIL: no result (database error: column "first_visit_date" does not exist) | 3 |
| events_per_month_by_step_pivot | FAIL: no generated column has the values of 'page_views' | 1 |
| funnel_by_channel | FAIL: no generated column has the values of 'page_view' | 2 |
| funnel_by_device | FAIL: no result (database error: column f2.event_id does not exist) | 3 |
| funnel_per_visitor_day_in_order | FAIL: 119 rows, the verified answer has 1 | 1 |
| payments_and_revenue_month_device_rollup | FAIL: 16 rows, the verified answer has 17 | 2 |
| payments_per_month_per_device_and_total | FAIL: 4 rows, the verified answer has 8 | 2 |
| visitors_per_month_and_in_all | FAIL: no result (database error: syntax error at or near "UNION") | 3 |
| longest_streaks | FAIL: 1 rows, the verified answer has 10 | 2 |
| peak_concurrent_sessions | FAIL: no generated column has the values of 'moment' | 1 |
| sessions_by_gap_10_30_60 | FAIL: 1 columns, the verified answer has 3 | 1 |
| visitors_with_3_day_streak | FAIL: cut at the row limit | 1 |
| attribution_first_and_last_touch_by_channel | FAIL: no result (timeout: canceling statement due to statement timeout) | 3 |
| daily_events_with_empty_days | FAIL: 119 rows, the verified answer has 122 | 1 |
| daily_orders_per_state_july_2018 | FAIL: 580 rows, the verified answer has 837 | 1 |
| events_on_another_date_in_utc | PASS: right | 1 |
| orders_placed_on_summer_time | FAIL: no generated column has the values of 'on_summer_time' | 1 |
| page_views_paid_within_10_minutes | FAIL: no generated column has the values of 'followed_by_a_payment' | 1 |
| contacts_per_interest | FAIL: 3689 rows, the verified answer has 64 | 1 |
| median_order_value_per_category | FAIL: 0 rows, the verified answer has 74 | 1 |
| newsletter_subscribers_per_device | FAIL: 2 rows, the verified answer has 3 | 1 |
| people_you_may_know | FAIL: no result (database error: operator does not exist: integer[] @> integer (hint: You might need to add expli) | 3 |
| price_outliers_per_category | FAIL: 71 rows, the verified answer has 74 | 3 |
| share_of_contacts_who_bought_an_interest | FAIL: no generated column has the values of 'named_one_they_bought' | 1 |
| revenue_vs_usual_weekday | FAIL: 151 rows, the verified answer has 616 | 1 |
| busiest_week_per_state_2018 | FAIL: 28 rows, the verified answer has 43 | 1 |
