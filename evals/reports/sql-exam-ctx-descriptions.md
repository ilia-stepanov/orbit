# SQL exam: ctx-descriptions

Variant **ctx-descriptions**: schema as context, layers: names + descriptions.
Model `qwen3-8b`, prompt hash `b01c8e2718de`, split `fa1bf1219489` (44 exam questions), notes `df0397ab16dd`, commit `593a5d6` (dirty), database `orbit_p10`, made 2026-12-27T00:07:32+00:00.

| Score | Questions | 95% range |
|---|---|---|
| execution accuracy, strict | 3/44 (7%) | 0.00 to 0.14 |
| execution accuracy, lenient (extra columns forgiven) | 4/44 (9%) | 0.01 to 0.18 |
| exact match (same SQL text after sqlglot) | 0/44 (0%) | 0.00 to 0.00 |
| a query ran | 35/44 (80%) | 0.68 to 0.92 |

Tries: {1: 30, 2: 4, 3: 10}; repaired 5 (right after it: 0); failed tries stopped by {'database error': 24, 'check': 2, 'reply': 7}.
Right by result but not by text: 4. Same text but wrong result: 0.
Model seconds per question (median): 13.94; database: generated 0.1597 s, verified 0.3979 s; questions really asked now: 44; wall time 1255.2 s.

| Folder | Questions | Strict | Lenient | Exact |
|---|---|---|---|---|
| 038-window-functions-ranking | 4 | 1 | 1 | 0 |
| 039-window-functions-running-totals | 4 | 0 | 0 | 0 |
| 040-window-functions-comparing-rows-in-time | 5 | 0 | 0 | 0 |
| 042-product-metrics-active-users-retention-churn | 6 | 0 | 1 | 0 |
| 043-funnels-and-pivots | 7 | 0 | 0 | 0 |
| 044-sessions-streaks-and-overlaps | 4 | 0 | 0 | 0 |
| 045-time-dates-and-missing-days | 6 | 2 | 2 | 0 |
| 046-messy-data-in-sql | 6 | 0 | 0 | 0 |
| 047-why-did-the-number-drop | 1 | 0 | 0 | 0 |
| 048-review-the-sql-round | 1 | 0 | 0 | 0 |

| Question | Verdict | Tries |
|---|---|---|
| sellers_with_top3_order_counts_per_city | FAIL: 3 rows, the verified answer has 1100 | 1 |
| states_with_fewest_sellers | PASS: right | 1 |
| top3_sellers_by_revenue_per_city | FAIL: 1062 rows, the verified answer has 1083 | 1 |
| top_category_per_customer_state | FAIL: 46 rows, the verified answer has 27 | 1 |
| library_category_share_of_month | FAIL: no generated column has the values of 'month' | 1 |
| library_half_of_revenue | FAIL: no generated column has the values of 'day' | 1 |
| library_running_total | FAIL: 631 rows, the verified answer has 616 | 1 |
| library_year_to_date | FAIL: 258 rows, the verified answer has 616 | 1 |
| average_revenue_per_weekday | FAIL: no generated column has the values of 'weekday' | 1 |
| revenue_day_over_day | FAIL: 611 rows, the verified answer has 616 | 1 |
| revenue_month_over_month | FAIL: no result (check: the query could not be parsed: Expected AS after CAST. Line 36, Col: 143.) | 3 |
| revenue_same_day_last_week | FAIL: 30 rows, the verified answer has 616 | 1 |
| share_of_people_who_ordered_again | FAIL: no result (database error: column "customer_unique_id" does not exist) | 3 |
| customers_by_number_of_orders | pass (lenient): right, with 1 extra column | 1 |
| monthly_churn | FAIL: 121 rows, the verified answer has 3 | 1 |
| monthly_new_retained_resurrected_churned | FAIL: no SQL in the reply | 3 |
| order_cohorts_2017_repeat_months | FAIL: no result (database error: column fo.order_purchase_timestamp does not exist (hint: Perhaps you meant to re) | 3 |
| page_dwell_time_histogram | FAIL: 5 rows, the verified answer has 6 | 1 |
| retention_d1_d7_d30_by_monthly_cohort | FAIL: no result (database error: column c.event_time does not exist (hint: Perhaps you meant to reference the col) | 3 |
| events_per_month_by_step_pivot | FAIL: no generated column has the values of 'month' | 1 |
| funnel_by_channel | FAIL: 20 rows, the verified answer has 5 | 2 |
| funnel_by_device | FAIL: no result (database error: column fs2.visitor_id does not exist) | 3 |
| funnel_per_visitor_day_in_order | FAIL: 119 rows, the verified answer has 1 | 1 |
| payments_and_revenue_month_device_rollup | FAIL: no result (database error: column "device" does not exist) | 3 |
| payments_per_month_per_device_and_total | FAIL: 12 rows, the verified answer has 8 | 3 |
| visitors_per_month_and_in_all | FAIL: 118 rows, the verified answer has 5 | 1 |
| longest_streaks | FAIL: no generated column has the values of 'visitor_id' | 2 |
| peak_concurrent_sessions | FAIL: no generated column has the values of 'moment' | 1 |
| sessions_by_gap_10_30_60 | FAIL: 3 rows, the verified answer has 1 | 1 |
| visitors_with_3_day_streak | FAIL: cut at the row limit | 1 |
| attribution_first_and_last_touch_by_channel | FAIL: no result (database error: column "first_touch" does not exist) | 3 |
| daily_events_with_empty_days | FAIL: 119 rows, the verified answer has 122 | 1 |
| daily_orders_per_state_july_2018 | FAIL: 627 rows, the verified answer has 837 | 2 |
| events_on_another_date_in_utc | PASS: right | 1 |
| orders_placed_on_summer_time | FAIL: no generated column has the values of 'on_summer_time' | 1 |
| page_views_paid_within_10_minutes | PASS: right | 1 |
| contacts_per_interest | FAIL: 129 rows, the verified answer has 64 | 1 |
| median_order_value_per_category | FAIL: 71 rows, the verified answer has 74 | 1 |
| newsletter_subscribers_per_device | FAIL: 2 rows, the verified answer has 3 | 1 |
| people_you_may_know | FAIL: no result (database error: cannot cast type integer[] to jsonb) | 3 |
| price_outliers_per_category | FAIL: 67 rows, the verified answer has 74 | 2 |
| share_of_contacts_who_bought_an_interest | FAIL: no generated column has the values of 'named_one_they_bought' | 1 |
| revenue_vs_usual_weekday | FAIL: 150 rows, the verified answer has 616 | 1 |
| busiest_week_per_state_2018 | FAIL: 29 rows, the verified answer has 43 | 1 |
