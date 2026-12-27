# SQL exam: v1

Variant **v1**: version one as it is: names and types, PostgreSQL, today 2018-09-01, fence.
Model `qwen3-8b`, prompt hash `389530cac426`, split `fa1bf1219489` (44 exam questions), notes `df0397ab16dd`, commit `593a5d6` (dirty), database `orbit_p10`, made 2026-12-26T21:22:23+00:00.

| Score | Questions | 95% range |
|---|---|---|
| execution accuracy, strict | 1/44 (2%) | 0.00 to 0.07 |
| execution accuracy, lenient (extra columns forgiven) | 1/44 (2%) | 0.00 to 0.07 |
| exact match (same SQL text after sqlglot) | 0/44 (0%) | 0.00 to 0.00 |
| a query ran | 36/44 (82%) | 0.70 to 0.93 |

Tries: {1: 30, 2: 5, 3: 9}; repaired 6 (right after it: 0); failed tries stopped by {'database error': 28, 'reply': 3}.
Right by result but not by text: 1. Same text but wrong result: 0.
Model seconds per question (median): 12.11; database: generated 0.2213 s, verified 0.3979 s; questions really asked now: 0; wall time 0.6 s.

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
| sellers_with_top3_order_counts_per_city | FAIL: cut at the row limit | 1 |
| states_with_fewest_sellers | FAIL: 3 rows, the verified answer has 5 | 1 |
| top3_sellers_by_revenue_per_city | FAIL: 1062 rows, the verified answer has 1083 | 1 |
| top_category_per_customer_state | FAIL: no result (database error: missing FROM-clause entry for table "c") | 3 |
| library_category_share_of_month | FAIL: 0 rows, the verified answer has 22 | 1 |
| library_half_of_revenue | FAIL: no result (database error: more than one row returned by a subquery used as an expression) | 3 |
| library_running_total | FAIL: 633 rows, the verified answer has 616 | 1 |
| library_year_to_date | FAIL: 31 rows, the verified answer has 616 | 1 |
| average_revenue_per_weekday | FAIL: no generated column has the values of 'average_revenue' | 2 |
| revenue_day_over_day | FAIL: 633 rows, the verified answer has 616 | 1 |
| revenue_month_over_month | FAIL: no result (database error: column "order_purchase_timestamp" does not exist) | 3 |
| revenue_same_day_last_week | FAIL: 30 rows, the verified answer has 616 | 1 |
| share_of_people_who_ordered_again | FAIL: no result (database error: column "total_customers.total_customers" must appear in the GROUP BY clause or b) | 3 |
| customers_by_number_of_orders | FAIL: 1 rows, the verified answer has 9 | 1 |
| monthly_churn | FAIL: no result (database error: column m1.visitor_id does not exist) | 3 |
| monthly_new_retained_resurrected_churned | FAIL: 5 rows, the verified answer has 4 | 1 |
| order_cohorts_2017_repeat_months | FAIL: no SQL in the reply | 3 |
| page_dwell_time_histogram | FAIL: 5 rows, the verified answer has 6 | 1 |
| retention_d1_d7_d30_by_monthly_cohort | FAIL: 0 rows, the verified answer has 4 | 1 |
| events_per_month_by_step_pivot | FAIL: 5 rows, the verified answer has 4 | 1 |
| funnel_by_channel | FAIL: 5 columns, the verified answer has 6 | 2 |
| funnel_by_device | FAIL: 0 rows, the verified answer has 3 | 2 |
| funnel_per_visitor_day_in_order | FAIL: 0 rows, the verified answer has 1 | 1 |
| payments_and_revenue_month_device_rollup | FAIL: 15 rows, the verified answer has 17 | 2 |
| payments_per_month_per_device_and_total | FAIL: 16 rows, the verified answer has 8 | 1 |
| visitors_per_month_and_in_all | FAIL: no generated column has the values of 'month' | 1 |
| longest_streaks | FAIL: no generated column has the values of 'visitor_id' | 1 |
| peak_concurrent_sessions | FAIL: 0 rows, the verified answer has 1 | 1 |
| sessions_by_gap_10_30_60 | FAIL: 1 columns, the verified answer has 3 | 1 |
| visitors_with_3_day_streak | FAIL: no result (database error: operator does not exist: date - bigint (hint: You might need to add explicit typ) | 3 |
| attribution_first_and_last_touch_by_channel | FAIL: 0 rows, the verified answer has 5 | 1 |
| daily_events_with_empty_days | FAIL: 121 rows, the verified answer has 122 | 1 |
| daily_orders_per_state_july_2018 | FAIL: 622 rows, the verified answer has 837 | 1 |
| events_on_another_date_in_utc | FAIL: no generated column has the values of 'events_on_another_date' | 1 |
| orders_placed_on_summer_time | FAIL: no generated column has the values of 'on_summer_time' | 1 |
| page_views_paid_within_10_minutes | FAIL: no generated column has the values of 'followed_by_a_payment' | 1 |
| contacts_per_interest | FAIL: 2337 rows, the verified answer has 64 | 1 |
| median_order_value_per_category | FAIL: 71 rows, the verified answer has 74 | 1 |
| newsletter_subscribers_per_device | PASS: right | 1 |
| people_you_may_know | FAIL: no result (database error: function jsonb_array_elements(integer[]) does not exist (hint: You might need to) | 3 |
| price_outliers_per_category | FAIL: 68 rows, the verified answer has 74 | 3 |
| share_of_contacts_who_bought_an_interest | FAIL: no generated column has the values of 'named_one_they_bought' | 2 |
| revenue_vs_usual_weekday | FAIL: 31 rows, the verified answer has 616 | 1 |
| busiest_week_per_state_2018 | FAIL: cut at the row limit | 1 |
