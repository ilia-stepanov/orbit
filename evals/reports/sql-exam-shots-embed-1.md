# SQL exam: shots-embed-1

Variant **shots-embed-1**: product context + 1 example(s) chosen by meaning, as turns.
Model `qwen3-8b`, prompt hash `15747c7ebc64`, split `fa1bf1219489` (44 exam questions), notes `df0397ab16dd`, commit `593a5d6` (dirty), database `orbit_p10`, made 2026-12-27T04:35:49+00:00.

| Score | Questions | 95% range |
|---|---|---|
| execution accuracy, strict | 4/44 (9%) | 0.01 to 0.18 |
| execution accuracy, lenient (extra columns forgiven) | 4/44 (9%) | 0.01 to 0.18 |
| exact match (same SQL text after sqlglot) | 1/44 (2%) | 0.00 to 0.07 |
| a query ran | 32/44 (73%) | 0.60 to 0.86 |

Tries: {1: 27, 2: 3, 3: 14}; repaired 5 (right after it: 0); failed tries stopped by {'database error': 39, 'reply': 2, 'check': 2}.
Right by result but not by text: 3. Same text but wrong result: 0.
Model seconds per question (median): 18.92; database: generated 0.1498 s, verified 0.3979 s; questions really asked now: 44; wall time 1168.5 s.

| Folder | Questions | Strict | Lenient | Exact |
|---|---|---|---|---|
| 038-window-functions-ranking | 4 | 1 | 1 | 1 |
| 039-window-functions-running-totals | 4 | 1 | 1 | 0 |
| 040-window-functions-comparing-rows-in-time | 5 | 0 | 0 | 0 |
| 042-product-metrics-active-users-retention-churn | 6 | 0 | 0 | 0 |
| 043-funnels-and-pivots | 7 | 1 | 1 | 0 |
| 044-sessions-streaks-and-overlaps | 4 | 0 | 0 | 0 |
| 045-time-dates-and-missing-days | 6 | 1 | 1 | 0 |
| 046-messy-data-in-sql | 6 | 0 | 0 | 0 |
| 047-why-did-the-number-drop | 1 | 0 | 0 | 0 |
| 048-review-the-sql-round | 1 | 0 | 0 | 0 |

| Question | Verdict | Tries |
|---|---|---|
| sellers_with_top3_order_counts_per_city | FAIL: 1095 rows, the verified answer has 1100 | 1 |
| states_with_fewest_sellers | FAIL: 3 rows, the verified answer has 5 | 1 |
| top3_sellers_by_revenue_per_city | PASS: right | 1 |
| top_category_per_customer_state | FAIL: 1355 rows, the verified answer has 27 | 3 |
| library_category_share_of_month | FAIL: no result (database error: column "i.price" must appear in the GROUP BY clause or be used in an aggregate f) | 3 |
| library_half_of_revenue | PASS: right | 1 |
| library_running_total | FAIL: no result (database error: column "order_items.price" must appear in the GROUP BY clause or be used in an a) | 3 |
| library_year_to_date | FAIL: 242 rows, the verified answer has 616 | 1 |
| average_revenue_per_weekday | FAIL: no generated column has the values of 'weekday' | 1 |
| revenue_day_over_day | FAIL: no generated column has the values of 'dod_pct' | 1 |
| revenue_month_over_month | FAIL: no generated column has the values of 'mom_pct' | 1 |
| revenue_same_day_last_week | FAIL: 145 rows, the verified answer has 616 | 1 |
| share_of_people_who_ordered_again | FAIL: no result (database error: missing FROM-clause entry for table "c") | 3 |
| customers_by_number_of_orders | FAIL: 1 rows, the verified answer has 9 | 1 |
| monthly_churn | FAIL: 4 rows, the verified answer has 3 | 1 |
| monthly_new_retained_resurrected_churned | FAIL: no result (check: the query could not be parsed: Expecting ). Line 49, Col: 12.) | 3 |
| order_cohorts_2017_repeat_months | FAIL: 22 rows, the verified answer has 12 | 1 |
| page_dwell_time_histogram | FAIL: no result (database error: column "dwell_times.dwell_seconds" must appear in the GROUP BY clause or be used) | 3 |
| retention_d1_d7_d30_by_monthly_cohort | FAIL: no generated column has the values of 'd1_pct' | 1 |
| events_per_month_by_step_pivot | PASS: right | 1 |
| funnel_by_channel | FAIL: no result (database error: aggregate functions are not allowed in GROUP BY) | 3 |
| funnel_by_device | FAIL: no generated column has the values of 'add_to_cart' | 1 |
| funnel_per_visitor_day_in_order | FAIL: 119 rows, the verified answer has 1 | 1 |
| payments_and_revenue_month_device_rollup | FAIL: 16 rows, the verified answer has 17 | 1 |
| payments_per_month_per_device_and_total | FAIL: 12 rows, the verified answer has 8 | 1 |
| visitors_per_month_and_in_all | FAIL: no result (database error: syntax error at or near "UNION") | 3 |
| longest_streaks | FAIL: no generated column has the values of 'visitor_id' | 1 |
| peak_concurrent_sessions | FAIL: no generated column has the values of 'moment' | 1 |
| sessions_by_gap_10_30_60 | FAIL: no generated column has the values of 'sessions_10_min' | 1 |
| visitors_with_3_day_streak | FAIL: no result (database error: column "end_day" does not exist) | 3 |
| attribution_first_and_last_touch_by_channel | FAIL: no result (database error: column o.customer_unique_id does not exist) | 3 |
| daily_events_with_empty_days | FAIL: 119 rows, the verified answer has 122 | 1 |
| daily_orders_per_state_july_2018 | FAIL: 619 rows, the verified answer has 837 | 3 |
| events_on_another_date_in_utc | FAIL: no generated column has the values of 'events_on_another_date' | 2 |
| orders_placed_on_summer_time | FAIL: no generated column has the values of 'on_summer_time' | 2 |
| page_views_paid_within_10_minutes | PASS: right | 1 |
| contacts_per_interest | FAIL: 2260 rows, the verified answer has 64 | 2 |
| median_order_value_per_category | FAIL: 71 rows, the verified answer has 74 | 1 |
| newsletter_subscribers_per_device | FAIL: 2 rows, the verified answer has 3 | 1 |
| people_you_may_know | FAIL: no result (database error: operator does not exist: integer[] @> text (hint: You might need to add explicit) | 3 |
| price_outliers_per_category | FAIL: no result (database error: column reference "category" is ambiguous) | 3 |
| share_of_contacts_who_bought_an_interest | FAIL: no generated column has the values of 'named_one_they_bought' | 1 |
| revenue_vs_usual_weekday | FAIL: no result (database error: function round(double precision, integer) does not exist (hint: You might need t) | 3 |
| busiest_week_per_state_2018 | FAIL: 57 rows, the verified answer has 43 | 1 |
