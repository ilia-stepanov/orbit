# SQL exam: shots-words-3

Variant **shots-words-3**: product context + 3 example(s) chosen by words, as turns.
Model `qwen3-8b`, prompt hash `15747c7ebc64`, split `fa1bf1219489` (44 exam questions), notes `df0397ab16dd`, commit `593a5d6` (dirty), database `orbit_p10`, made 2026-12-27T04:16:20+00:00.

| Score | Questions | 95% range |
|---|---|---|
| execution accuracy, strict | 8/44 (18%) | 0.07 to 0.30 |
| execution accuracy, lenient (extra columns forgiven) | 10/44 (23%) | 0.10 to 0.35 |
| exact match (same SQL text after sqlglot) | 1/44 (2%) | 0.00 to 0.07 |
| a query ran | 33/44 (75%) | 0.62 to 0.88 |

Tries: {1: 30, 2: 3, 3: 11}; repaired 3 (right after it: 1); failed tries stopped by {'check': 1, 'database error': 31, 'timeout': 1, 'reply': 3}.
Right by result but not by text: 9. Same text but wrong result: 0.
Model seconds per question (median): 17.26; database: generated 0.2098 s, verified 0.3979 s; questions really asked now: 40; wall time 1099.3 s.

| Folder | Questions | Strict | Lenient | Exact |
|---|---|---|---|---|
| 038-window-functions-ranking | 4 | 2 | 2 | 1 |
| 039-window-functions-running-totals | 4 | 1 | 2 | 0 |
| 040-window-functions-comparing-rows-in-time | 5 | 1 | 2 | 0 |
| 042-product-metrics-active-users-retention-churn | 6 | 0 | 0 | 0 |
| 043-funnels-and-pivots | 7 | 1 | 1 | 0 |
| 044-sessions-streaks-and-overlaps | 4 | 0 | 0 | 0 |
| 045-time-dates-and-missing-days | 6 | 2 | 2 | 0 |
| 046-messy-data-in-sql | 6 | 0 | 0 | 0 |
| 047-why-did-the-number-drop | 1 | 1 | 1 | 0 |
| 048-review-the-sql-round | 1 | 0 | 0 | 0 |

| Question | Verdict | Tries |
|---|---|---|
| sellers_with_top3_order_counts_per_city | PASS: right | 2 |
| states_with_fewest_sellers | FAIL: 3 rows, the verified answer has 5 | 1 |
| top3_sellers_by_revenue_per_city | PASS: right | 1 |
| top_category_per_customer_state | FAIL: no result (database error: column i.product_category_name does not exist (hint: Perhaps you meant to refere) | 3 |
| library_category_share_of_month | pass (lenient): right, with 1 extra column | 1 |
| library_half_of_revenue | FAIL: no result (database error: column "orders.order_purchase_timestamp" must appear in the GROUP BY clause or b) | 3 |
| library_running_total | PASS: right | 1 |
| library_year_to_date | FAIL: no generated column has the values of 'year_to_date' | 1 |
| average_revenue_per_weekday | PASS: right | 1 |
| revenue_day_over_day | FAIL: no generated column has the values of 'dod_pct' | 1 |
| revenue_month_over_month | FAIL: no result (database error: column "daily.day" must appear in the GROUP BY clause or be used in an aggregate) | 3 |
| revenue_same_day_last_week | pass (lenient): right, with 1 extra column | 1 |
| share_of_people_who_ordered_again | FAIL: no result (timeout: canceling statement due to statement timeout) | 3 |
| customers_by_number_of_orders | FAIL: 1 rows, the verified answer has 9 | 1 |
| monthly_churn | FAIL: no result (database error: column m1.month does not exist) | 3 |
| monthly_new_retained_resurrected_churned | FAIL: no result (database error: column "visitor_id" does not exist) | 3 |
| order_cohorts_2017_repeat_months | FAIL: no result (database error: operator does not exist: integer = interval (hint: You might need to add explici) | 3 |
| page_dwell_time_histogram | FAIL: 5 rows, the verified answer has 6 | 1 |
| retention_d1_d7_d30_by_monthly_cohort | FAIL: no generated column has the values of 'd1_pct' | 1 |
| events_per_month_by_step_pivot | PASS: right | 1 |
| funnel_by_channel | FAIL: no generated column has the values of 'add_to_cart' | 1 |
| funnel_by_device | FAIL: no generated column has the values of 'add_to_cart' | 1 |
| funnel_per_visitor_day_in_order | FAIL: no generated column has the values of 'page_view' | 1 |
| payments_and_revenue_month_device_rollup | FAIL: 4 rows, the verified answer has 17 | 2 |
| payments_per_month_per_device_and_total | FAIL: 12 rows, the verified answer has 8 | 1 |
| visitors_per_month_and_in_all | FAIL: no result (database error: syntax error at or near "UNION") | 3 |
| longest_streaks | FAIL: no generated column has the values of 'visitor_id' | 1 |
| peak_concurrent_sessions | FAIL: no generated column has the values of 'moment' | 1 |
| sessions_by_gap_10_30_60 | FAIL: no generated column has the values of 'sessions_10_min' | 1 |
| visitors_with_3_day_streak | FAIL: 8143 rows, the verified answer has 8980 | 1 |
| attribution_first_and_last_touch_by_channel | FAIL: no result (database error: column o.customer_unique_id does not exist) | 3 |
| daily_events_with_empty_days | FAIL: 119 rows, the verified answer has 122 | 1 |
| daily_orders_per_state_july_2018 | FAIL: no SQL in the reply | 3 |
| events_on_another_date_in_utc | PASS: right | 1 |
| orders_placed_on_summer_time | FAIL: no generated column has the values of 'on_summer_time' | 1 |
| page_views_paid_within_10_minutes | PASS: right | 1 |
| contacts_per_interest | FAIL: 1 rows, the verified answer has 64 | 1 |
| median_order_value_per_category | FAIL: 71 rows, the verified answer has 74 | 1 |
| newsletter_subscribers_per_device | FAIL: 2 rows, the verified answer has 3 | 1 |
| people_you_may_know | FAIL: cut at the row limit | 1 |
| price_outliers_per_category | FAIL: no result (database error: column "price" does not exist) | 3 |
| share_of_contacts_who_bought_an_interest | FAIL: no generated column has the values of 'named_one_they_bought' | 1 |
| revenue_vs_usual_weekday | PASS: right | 1 |
| busiest_week_per_state_2018 | FAIL: 0 rows, the verified answer has 43 | 2 |
