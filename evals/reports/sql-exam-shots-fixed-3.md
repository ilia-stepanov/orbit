# SQL exam: shots-fixed-3

Variant **shots-fixed-3**: product context + 3 example(s) chosen by fixed, as turns.
Model `qwen3-8b`, prompt hash `15747c7ebc64`, split `fa1bf1219489` (44 exam questions), notes `df0397ab16dd`, commit `593a5d6` (dirty), database `orbit_p10`, made 2026-12-27T03:32:34+00:00.

| Score | Questions | 95% range |
|---|---|---|
| execution accuracy, strict | 5/44 (11%) | 0.02 to 0.21 |
| execution accuracy, lenient (extra columns forgiven) | 6/44 (14%) | 0.04 to 0.24 |
| exact match (same SQL text after sqlglot) | 0/44 (0%) | 0.00 to 0.00 |
| a query ran | 30/44 (68%) | 0.54 to 0.82 |

Tries: {1: 23, 2: 4, 3: 17}; repaired 7 (right after it: 0); failed tries stopped by {'database error': 48, 'reply': 3, 'check': 1}.
Right by result but not by text: 6. Same text but wrong result: 0.
Model seconds per question (median): 17.66; database: generated 0.1888 s, verified 0.3979 s; questions really asked now: 44; wall time 1400.2 s.

| Folder | Questions | Strict | Lenient | Exact |
|---|---|---|---|---|
| 038-window-functions-ranking | 4 | 0 | 0 | 0 |
| 039-window-functions-running-totals | 4 | 2 | 3 | 0 |
| 040-window-functions-comparing-rows-in-time | 5 | 1 | 1 | 0 |
| 042-product-metrics-active-users-retention-churn | 6 | 0 | 0 | 0 |
| 043-funnels-and-pivots | 7 | 1 | 1 | 0 |
| 044-sessions-streaks-and-overlaps | 4 | 0 | 0 | 0 |
| 045-time-dates-and-missing-days | 6 | 1 | 1 | 0 |
| 046-messy-data-in-sql | 6 | 0 | 0 | 0 |
| 047-why-did-the-number-drop | 1 | 0 | 0 | 0 |
| 048-review-the-sql-round | 1 | 0 | 0 | 0 |

| Question | Verdict | Tries |
|---|---|---|
| sellers_with_top3_order_counts_per_city | FAIL: 1062 rows, the verified answer has 1100 | 1 |
| states_with_fewest_sellers | FAIL: 3 rows, the verified answer has 5 | 1 |
| top3_sellers_by_revenue_per_city | FAIL: no result (database error: column "seller_city" does not exist (hint: Perhaps you meant to reference the co) | 3 |
| top_category_per_customer_state | FAIL: 1382 rows, the verified answer has 27 | 1 |
| library_category_share_of_month | pass (lenient): right, with 1 extra column | 1 |
| library_half_of_revenue | PASS: right | 1 |
| library_running_total | PASS: right | 1 |
| library_year_to_date | FAIL: 242 rows, the verified answer has 616 | 1 |
| average_revenue_per_weekday | FAIL: no generated column has the values of 'weekday' | 2 |
| revenue_day_over_day | FAIL: no generated column has the values of 'dod_pct' | 1 |
| revenue_month_over_month | FAIL: no result (database error: column "o.order_purchase_timestamp" must appear in the GROUP BY clause or be use) | 3 |
| revenue_same_day_last_week | PASS: right | 1 |
| share_of_people_who_ordered_again | FAIL: no result (database error: missing FROM-clause entry for table "c2") | 3 |
| customers_by_number_of_orders | FAIL: 1 rows, the verified answer has 9 | 1 |
| monthly_churn | FAIL: 4 rows, the verified answer has 3 | 2 |
| monthly_new_retained_resurrected_churned | FAIL: no SQL in the reply | 3 |
| order_cohorts_2017_repeat_months | FAIL: no result (database error: column "customer_unique_id" does not exist) | 3 |
| page_dwell_time_histogram | FAIL: 5 rows, the verified answer has 6 | 1 |
| retention_d1_d7_d30_by_monthly_cohort | FAIL: no result (database error: column "events.event_time" must appear in the GROUP BY clause or be used in an a) | 3 |
| events_per_month_by_step_pivot | PASS: right | 1 |
| funnel_by_channel | FAIL: no result (database error: column "visitor_id" does not exist) | 3 |
| funnel_by_device | FAIL: 357 rows, the verified answer has 3 | 3 |
| funnel_per_visitor_day_in_order | FAIL: 119 rows, the verified answer has 1 | 3 |
| payments_and_revenue_month_device_rollup | FAIL: no result (database error: column "i.price" must appear in the GROUP BY clause or be used in an aggregate f) | 3 |
| payments_per_month_per_device_and_total | FAIL: no result (database error: column p.device does not exist) | 3 |
| visitors_per_month_and_in_all | FAIL: no result (database error: UNION types date and text cannot be matched) | 3 |
| longest_streaks | FAIL: no result (database error: operator does not exist: interval <= integer (hint: You might need to add explic) | 3 |
| peak_concurrent_sessions | FAIL: no generated column has the values of 'moment' | 1 |
| sessions_by_gap_10_30_60 | FAIL: no generated column has the values of 'sessions_10_min' | 2 |
| visitors_with_3_day_streak | FAIL: no result (database error: operator does not exist: date - bigint (hint: You might need to add explicit typ) | 3 |
| attribution_first_and_last_touch_by_channel | FAIL: 0 rows, the verified answer has 5 | 1 |
| daily_events_with_empty_days | FAIL: 119 rows, the verified answer has 122 | 1 |
| daily_orders_per_state_july_2018 | FAIL: 619 rows, the verified answer has 837 | 1 |
| events_on_another_date_in_utc | PASS: right | 1 |
| orders_placed_on_summer_time | FAIL: no generated column has the values of 'on_summer_time' | 1 |
| page_views_paid_within_10_minutes | FAIL: no generated column has the values of 'followed_by_a_payment' | 1 |
| contacts_per_interest | FAIL: 2260 rows, the verified answer has 64 | 1 |
| median_order_value_per_category | FAIL: 71 rows, the verified answer has 74 | 1 |
| newsletter_subscribers_per_device | FAIL: 2 rows, the verified answer has 3 | 1 |
| people_you_may_know | FAIL: 10532 rows, the verified answer has 4488 | 2 |
| price_outliers_per_category | FAIL: 68 rows, the verified answer has 74 | 3 |
| share_of_contacts_who_bought_an_interest | FAIL: no generated column has the values of 'named_one_they_bought' | 1 |
| revenue_vs_usual_weekday | FAIL: no result (database error: function round(double precision, integer) does not exist (hint: You might need t) | 3 |
| busiest_week_per_state_2018 | FAIL: no result (database error: column d.orders does not exist) | 3 |
