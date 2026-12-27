# SQL exam: shots-random-3

Variant **shots-random-3**: product context + 3 example(s) chosen by random, as turns.
Model `qwen3-8b`, prompt hash `15747c7ebc64`, split `fa1bf1219489` (44 exam questions), notes `df0397ab16dd`, commit `593a5d6` (dirty), database `orbit_p10`, made 2026-12-27T03:58:00+00:00.

| Score | Questions | 95% range |
|---|---|---|
| execution accuracy, strict | 4/44 (9%) | 0.01 to 0.18 |
| execution accuracy, lenient (extra columns forgiven) | 5/44 (11%) | 0.02 to 0.21 |
| exact match (same SQL text after sqlglot) | 0/44 (0%) | 0.00 to 0.00 |
| a query ran | 31/44 (70%) | 0.57 to 0.84 |

Tries: {1: 25, 2: 5, 3: 14}; repaired 6 (right after it: 0); failed tries stopped by {'database error': 45, 'check': 1}.
Right by result but not by text: 5. Same text but wrong result: 0.
Model seconds per question (median): 18.02; database: generated 0.1955 s, verified 0.3979 s; questions really asked now: 28; wall time 830.1 s.

| Folder | Questions | Strict | Lenient | Exact |
|---|---|---|---|---|
| 038-window-functions-ranking | 4 | 0 | 0 | 0 |
| 039-window-functions-running-totals | 4 | 1 | 1 | 0 |
| 040-window-functions-comparing-rows-in-time | 5 | 1 | 1 | 0 |
| 042-product-metrics-active-users-retention-churn | 6 | 0 | 1 | 0 |
| 043-funnels-and-pivots | 7 | 1 | 1 | 0 |
| 044-sessions-streaks-and-overlaps | 4 | 0 | 0 | 0 |
| 045-time-dates-and-missing-days | 6 | 1 | 1 | 0 |
| 046-messy-data-in-sql | 6 | 0 | 0 | 0 |
| 047-why-did-the-number-drop | 1 | 0 | 0 | 0 |
| 048-review-the-sql-round | 1 | 0 | 0 | 0 |

| Question | Verdict | Tries |
|---|---|---|
| sellers_with_top3_order_counts_per_city | FAIL: no result (database error: column o.seller_id does not exist (hint: Perhaps you meant to reference the colu) | 3 |
| states_with_fewest_sellers | FAIL: 3 rows, the verified answer has 5 | 1 |
| top3_sellers_by_revenue_per_city | FAIL: 1062 rows, the verified answer has 1083 | 1 |
| top_category_per_customer_state | FAIL: no generated column has the values of 'category' | 1 |
| library_category_share_of_month | FAIL: 23 rows, the verified answer has 22 | 1 |
| library_half_of_revenue | PASS: right | 1 |
| library_running_total | FAIL: no result (database error: column "order_items.price" must appear in the GROUP BY clause or be used in an a) | 3 |
| library_year_to_date | FAIL: no generated column has the values of 'year_to_date' | 1 |
| average_revenue_per_weekday | FAIL: no generated column has the values of 'weekday' | 1 |
| revenue_day_over_day | FAIL: no generated column has the values of 'dod_pct' | 1 |
| revenue_month_over_month | PASS: right | 1 |
| revenue_same_day_last_week | FAIL: 603 rows, the verified answer has 616 | 2 |
| share_of_people_who_ordered_again | FAIL: no result (database error: column o1.customer_unique_id does not exist) | 3 |
| customers_by_number_of_orders | pass (lenient): right, with 1 extra column | 1 |
| monthly_churn | FAIL: no generated column has the values of 'churned_next_month' | 2 |
| monthly_new_retained_resurrected_churned | FAIL: no result (database error: column "activity.shop_day" must appear in the GROUP BY clause or be used in an a) | 3 |
| order_cohorts_2017_repeat_months | FAIL: no result (database error: column "customer_unique_id" does not exist) | 3 |
| page_dwell_time_histogram | FAIL: 5 rows, the verified answer has 6 | 1 |
| retention_d1_d7_d30_by_monthly_cohort | FAIL: no result (database error: column "event_time" does not exist) | 3 |
| events_per_month_by_step_pivot | PASS: right | 1 |
| funnel_by_channel | FAIL: 595 rows, the verified answer has 5 | 1 |
| funnel_by_device | FAIL: cut at the row limit | 1 |
| funnel_per_visitor_day_in_order | FAIL: no result (database error: column "event_type" does not exist) | 3 |
| payments_and_revenue_month_device_rollup | FAIL: no result (database error: column "i.price" must appear in the GROUP BY clause or be used in an aggregate f) | 3 |
| payments_per_month_per_device_and_total | FAIL: no result (database error: syntax error at or near "UNION") | 3 |
| visitors_per_month_and_in_all | FAIL: no generated column has the values of 'month' | 1 |
| longest_streaks | FAIL: no result (database error: operator does not exist: date % integer (hint: You might need to add explicit ty) | 3 |
| peak_concurrent_sessions | FAIL: no generated column has the values of 'moment' | 1 |
| sessions_by_gap_10_30_60 | FAIL: no generated column has the values of 'sessions_10_min' | 3 |
| visitors_with_3_day_streak | FAIL: 0 rows, the verified answer has 8980 | 2 |
| attribution_first_and_last_touch_by_channel | FAIL: 0 rows, the verified answer has 5 | 1 |
| daily_events_with_empty_days | FAIL: no generated column has the values of 'events' | 2 |
| daily_orders_per_state_july_2018 | FAIL: 580 rows, the verified answer has 837 | 1 |
| events_on_another_date_in_utc | FAIL: no generated column has the values of 'events_on_another_date' | 1 |
| orders_placed_on_summer_time | FAIL: no result (database error: invalid input syntax for type numeric: "UTC-2") | 3 |
| page_views_paid_within_10_minutes | PASS: right | 1 |
| contacts_per_interest | FAIL: 2298 rows, the verified answer has 64 | 1 |
| median_order_value_per_category | FAIL: 71 rows, the verified answer has 74 | 1 |
| newsletter_subscribers_per_device | FAIL: 2 rows, the verified answer has 3 | 1 |
| people_you_may_know | FAIL: no result (database error: cannot cast type integer to integer[]) | 3 |
| price_outliers_per_category | FAIL: no result (database error: column p.product_category_name_english does not exist) | 3 |
| share_of_contacts_who_bought_an_interest | FAIL: no generated column has the values of 'named_one_they_bought' | 1 |
| revenue_vs_usual_weekday | FAIL: 0 rows, the verified answer has 616 | 2 |
| busiest_week_per_state_2018 | FAIL: 72 rows, the verified answer has 43 | 1 |
