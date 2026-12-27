# SQL exam: shots-embed-5

Variant **shots-embed-5**: product context + 5 example(s) chosen by meaning, as turns.
Model `qwen3-8b`, prompt hash `15747c7ebc64`, split `fa1bf1219489` (44 exam questions), notes `df0397ab16dd`, commit `593a5d6` (dirty), database `orbit_p10`, made 2026-12-27T04:59:02+00:00.

| Score | Questions | 95% range |
|---|---|---|
| execution accuracy, strict | 7/44 (16%) | 0.05 to 0.27 |
| execution accuracy, lenient (extra columns forgiven) | 9/44 (20%) | 0.09 to 0.32 |
| exact match (same SQL text after sqlglot) | 1/44 (2%) | 0.00 to 0.07 |
| a query ran | 27/44 (61%) | 0.47 to 0.76 |

Tries: {1: 24, 2: 1, 3: 19}; repaired 3 (right after it: 1); failed tries stopped by {'check': 1, 'database error': 48, 'reply': 4, 'timeout': 3}.
Right by result but not by text: 8. Same text but wrong result: 0.
Model seconds per question (median): 22.39; database: generated 0.1267 s, verified 0.3979 s; questions really asked now: 44; wall time 1392.9 s.

| Folder | Questions | Strict | Lenient | Exact |
|---|---|---|---|---|
| 038-window-functions-ranking | 4 | 1 | 1 | 1 |
| 039-window-functions-running-totals | 4 | 1 | 2 | 0 |
| 040-window-functions-comparing-rows-in-time | 5 | 1 | 1 | 0 |
| 042-product-metrics-active-users-retention-churn | 6 | 0 | 1 | 0 |
| 043-funnels-and-pivots | 7 | 1 | 1 | 0 |
| 044-sessions-streaks-and-overlaps | 4 | 1 | 1 | 0 |
| 045-time-dates-and-missing-days | 6 | 2 | 2 | 0 |
| 046-messy-data-in-sql | 6 | 0 | 0 | 0 |
| 047-why-did-the-number-drop | 1 | 0 | 0 | 0 |
| 048-review-the-sql-round | 1 | 0 | 0 | 0 |

| Question | Verdict | Tries |
|---|---|---|
| sellers_with_top3_order_counts_per_city | FAIL: 1071 rows, the verified answer has 1100 | 2 |
| states_with_fewest_sellers | FAIL: 3 rows, the verified answer has 5 | 1 |
| top3_sellers_by_revenue_per_city | PASS: right | 1 |
| top_category_per_customer_state | FAIL: 0 rows, the verified answer has 27 | 1 |
| library_category_share_of_month | pass (lenient): right, with 1 extra column | 1 |
| library_half_of_revenue | FAIL: no result (database error: column "prev_cumulative" does not exist) | 3 |
| library_running_total | PASS: right | 1 |
| library_year_to_date | FAIL: no generated column has the values of 'year_to_date' | 1 |
| average_revenue_per_weekday | FAIL: no generated column has the values of 'average_revenue' | 3 |
| revenue_day_over_day | FAIL: no generated column has the values of 'dod_pct' | 1 |
| revenue_month_over_month | FAIL: no generated column has the values of 'mom_pct' | 1 |
| revenue_same_day_last_week | FAIL: 0 rows, the verified answer has 616 | 1 |
| share_of_people_who_ordered_again | PASS: right | 3 |
| customers_by_number_of_orders | pass (lenient): right, with 1 extra column | 1 |
| monthly_churn | FAIL: 4 rows, the verified answer has 3 | 1 |
| monthly_new_retained_resurrected_churned | FAIL: no result (database error: column "shop_day" does not exist) | 3 |
| order_cohorts_2017_repeat_months | FAIL: no result (database error: operator does not exist: integer = interval (hint: You might need to add explici) | 3 |
| page_dwell_time_histogram | FAIL: no result (database error: column s.event_type does not exist (hint: Perhaps you meant to reference the col) | 3 |
| retention_d1_d7_d30_by_monthly_cohort | FAIL: no result (database error: column "back_d1" does not exist) | 3 |
| events_per_month_by_step_pivot | PASS: right | 1 |
| funnel_by_channel | FAIL: no generated column has the values of 'add_to_cart' | 1 |
| funnel_by_device | FAIL: no generated column has the values of 'add_to_cart' | 1 |
| funnel_per_visitor_day_in_order | FAIL: no generated column has the values of 'page_view' | 1 |
| payments_and_revenue_month_device_rollup | FAIL: no SQL in the reply | 3 |
| payments_per_month_per_device_and_total | FAIL: 4 rows, the verified answer has 8 | 1 |
| visitors_per_month_and_in_all | FAIL: no result (database error: syntax error at or near "UNION") | 3 |
| longest_streaks | FAIL: no result (database error: operator does not exist: timestamp without time zone % interval (hint: You might) | 3 |
| peak_concurrent_sessions | PASS: right | 1 |
| sessions_by_gap_10_30_60 | FAIL: no generated column has the values of 'sessions_10_min' | 1 |
| visitors_with_3_day_streak | FAIL: no result (database error: column "event_day" does not exist (hint: Perhaps you meant to reference the colu) | 3 |
| attribution_first_and_last_touch_by_channel | FAIL: no result (timeout: canceling statement due to statement timeout) | 3 |
| daily_events_with_empty_days | FAIL: 119 rows, the verified answer has 122 | 1 |
| daily_orders_per_state_july_2018 | FAIL: 619 rows, the verified answer has 837 | 1 |
| events_on_another_date_in_utc | PASS: right | 1 |
| orders_placed_on_summer_time | FAIL: no result (database error: column "ordered_at" does not exist) | 3 |
| page_views_paid_within_10_minutes | PASS: right | 1 |
| contacts_per_interest | FAIL: no result (database error: function string_to_array(text) does not exist) | 3 |
| median_order_value_per_category | FAIL: 71 rows, the verified answer has 74 | 1 |
| newsletter_subscribers_per_device | FAIL: no result (database error: column "device" does not exist) | 3 |
| people_you_may_know | FAIL: no result (database error: operator does not exist: integer = integer[] (hint: You might need to add explic) | 3 |
| price_outliers_per_category | FAIL: no result (database error: column p.price does not exist) | 3 |
| share_of_contacts_who_bought_an_interest | FAIL: no result (database error: argument of AND must be type boolean, not type text) | 3 |
| revenue_vs_usual_weekday | FAIL: no result (database error: function round(double precision, integer) does not exist (hint: You might need t) | 3 |
| busiest_week_per_state_2018 | FAIL: 0 rows, the verified answer has 43 | 1 |
