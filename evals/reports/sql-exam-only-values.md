# SQL exam: only-values

Variant **only-values**: schema as context, layers: names + values.
Model `qwen3-8b`, prompt hash `ded674eb3f72`, split `fa1bf1219489` (44 exam questions), notes `df0397ab16dd`, commit `593a5d6` (dirty), database `orbit_p10`, made 2026-12-26T23:01:00+00:00.

| Score | Questions | 95% range |
|---|---|---|
| execution accuracy, strict | 1/44 (2%) | 0.00 to 0.07 |
| execution accuracy, lenient (extra columns forgiven) | 1/44 (2%) | 0.00 to 0.07 |
| exact match (same SQL text after sqlglot) | 0/44 (0%) | 0.00 to 0.00 |
| a query ran | 35/44 (80%) | 0.68 to 0.92 |

Tries: {1: 32, 2: 3, 3: 9}; repaired 3 (right after it: 0); failed tries stopped by {'database error': 24, 'reply': 6}.
Right by result but not by text: 1. Same text but wrong result: 0.
Model seconds per question (median): 11.37; database: generated 0.1935 s, verified 0.3979 s; questions really asked now: 44; wall time 1097.5 s.

| Folder | Questions | Strict | Lenient | Exact |
|---|---|---|---|---|
| 038-window-functions-ranking | 4 | 0 | 0 | 0 |
| 039-window-functions-running-totals | 4 | 0 | 0 | 0 |
| 040-window-functions-comparing-rows-in-time | 5 | 0 | 0 | 0 |
| 042-product-metrics-active-users-retention-churn | 6 | 0 | 0 | 0 |
| 043-funnels-and-pivots | 7 | 0 | 0 | 0 |
| 044-sessions-streaks-and-overlaps | 4 | 0 | 0 | 0 |
| 045-time-dates-and-missing-days | 6 | 0 | 0 | 0 |
| 046-messy-data-in-sql | 6 | 1 | 1 | 0 |
| 047-why-did-the-number-drop | 1 | 0 | 0 | 0 |
| 048-review-the-sql-round | 1 | 0 | 0 | 0 |

| Question | Verdict | Tries |
|---|---|---|
| sellers_with_top3_order_counts_per_city | FAIL: 3 rows, the verified answer has 1100 | 1 |
| states_with_fewest_sellers | FAIL: 3 rows, the verified answer has 5 | 1 |
| top3_sellers_by_revenue_per_city | FAIL: 0 rows, the verified answer has 1083 | 1 |
| top_category_per_customer_state | FAIL: no result (database error: column oi.seller_id does not exist (hint: Perhaps you meant to reference the col) | 3 |
| library_category_share_of_month | FAIL: 0 rows, the verified answer has 22 | 1 |
| library_half_of_revenue | FAIL: no generated column has the values of 'day' | 2 |
| library_running_total | FAIL: no generated column has the values of 'revenue' | 1 |
| library_year_to_date | FAIL: 31 rows, the verified answer has 616 | 1 |
| average_revenue_per_weekday | FAIL: no result (database error: function pg_catalog.extract(unknown, integer) does not exist (hint: You might ne) | 3 |
| revenue_day_over_day | FAIL: 610 rows, the verified answer has 616 | 1 |
| revenue_month_over_month | FAIL: 25 rows, the verified answer has 24 | 1 |
| revenue_same_day_last_week | FAIL: 0 rows, the verified answer has 616 | 1 |
| share_of_people_who_ordered_again | FAIL: no generated column has the values of 'ordered_again' | 1 |
| customers_by_number_of_orders | FAIL: 1 rows, the verified answer has 9 | 1 |
| monthly_churn | FAIL: 5 rows, the verified answer has 3 | 1 |
| monthly_new_retained_resurrected_churned | FAIL: no SQL in the reply | 3 |
| order_cohorts_2017_repeat_months | FAIL: no SQL in the reply | 3 |
| page_dwell_time_histogram | FAIL: 4 rows, the verified answer has 6 | 1 |
| retention_d1_d7_d30_by_monthly_cohort | FAIL: no result (database error: column "events.event_time" must appear in the GROUP BY clause or be used in an a) | 3 |
| events_per_month_by_step_pivot | FAIL: 5 rows, the verified answer has 4 | 1 |
| funnel_by_channel | FAIL: no result (database error: aggregate functions are not allowed in JOIN conditions) | 3 |
| funnel_by_device | FAIL: 12 rows, the verified answer has 3 | 1 |
| funnel_per_visitor_day_in_order | FAIL: 4 rows, the verified answer has 1 | 1 |
| payments_and_revenue_month_device_rollup | FAIL: no result (database error: syntax error at or near "UNION") | 3 |
| payments_per_month_per_device_and_total | FAIL: 18 rows, the verified answer has 8 | 1 |
| visitors_per_month_and_in_all | FAIL: no generated column has the values of 'month' | 1 |
| longest_streaks | FAIL: 2 rows, the verified answer has 10 | 2 |
| peak_concurrent_sessions | FAIL: no generated column has the values of 'moment' | 1 |
| sessions_by_gap_10_30_60 | FAIL: 1 columns, the verified answer has 3 | 1 |
| visitors_with_3_day_streak | FAIL: cut at the row limit | 1 |
| attribution_first_and_last_touch_by_channel | FAIL: 0 rows, the verified answer has 5 | 1 |
| daily_events_with_empty_days | FAIL: 121 rows, the verified answer has 122 | 1 |
| daily_orders_per_state_july_2018 | FAIL: 619 rows, the verified answer has 837 | 1 |
| events_on_another_date_in_utc | FAIL: no generated column has the values of 'events_on_another_date' | 1 |
| orders_placed_on_summer_time | FAIL: no generated column has the values of 'on_summer_time' | 1 |
| page_views_paid_within_10_minutes | FAIL: no generated column has the values of 'followed_by_a_payment' | 1 |
| contacts_per_interest | FAIL: 4504 rows, the verified answer has 64 | 1 |
| median_order_value_per_category | FAIL: 71 rows, the verified answer has 74 | 1 |
| newsletter_subscribers_per_device | PASS: right | 1 |
| people_you_may_know | FAIL: no result (database error: function jsonb_array_elements(integer[]) does not exist (hint: You might need to) | 3 |
| price_outliers_per_category | FAIL: 68 rows, the verified answer has 74 | 2 |
| share_of_contacts_who_bought_an_interest | FAIL: no result (database error: operator does not exist: integer = text (hint: You might need to add explicit ty) | 3 |
| revenue_vs_usual_weekday | FAIL: 29 rows, the verified answer has 616 | 1 |
| busiest_week_per_state_2018 | FAIL: 29 rows, the verified answer has 43 | 1 |
