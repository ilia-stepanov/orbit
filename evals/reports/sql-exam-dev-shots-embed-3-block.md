# SQL exam: dev-shots-embed-3-block

Variant **shots-embed-3-block**: product context + 3 example(s) chosen by meaning, as block.
Model `qwen3-8b`, prompt hash `93b4c76f687c`, split `fa1bf1219489` (43 examples questions), notes `df0397ab16dd`, commit `593a5d6` (dirty), database `orbit_p10`, made 2026-12-27T02:49:42+00:00.

| Score | Questions | 95% range |
|---|---|---|
| execution accuracy, strict | 4/43 (9%) | 0.01 to 0.18 |
| execution accuracy, lenient (extra columns forgiven) | 4/43 (9%) | 0.01 to 0.18 |
| exact match (same SQL text after sqlglot) | 0/43 (0%) | 0.00 to 0.00 |
| a query ran | 31/43 (72%) | 0.59 to 0.85 |

Tries: {1: 25, 2: 4, 3: 14}; repaired 6 (right after it: 2); failed tries stopped by {'database error': 41, 'timeout': 3}.
Right by result but not by text: 4. Same text but wrong result: 0.
Model seconds per question (median): 15.83; database: generated 0.2228 s, verified 0.3761 s; questions really asked now: 43; wall time 1205.2 s.

| Folder | Questions | Strict | Lenient | Exact |
|---|---|---|---|---|
| 038-window-functions-ranking | 4 | 2 | 2 | 0 |
| 039-window-functions-running-totals | 4 | 0 | 0 | 0 |
| 040-window-functions-comparing-rows-in-time | 5 | 1 | 1 | 0 |
| 042-product-metrics-active-users-retention-churn | 6 | 1 | 1 | 0 |
| 043-funnels-and-pivots | 6 | 0 | 0 | 0 |
| 044-sessions-streaks-and-overlaps | 4 | 0 | 0 | 0 |
| 045-time-dates-and-missing-days | 6 | 0 | 0 | 0 |
| 046-messy-data-in-sql | 6 | 0 | 0 | 0 |
| 047-why-did-the-number-drop | 2 | 0 | 0 | 0 |

| Question | Verdict | Tries |
|---|---|---|
| exactly_three_sellers_per_city_by_orders | FAIL: 3 columns, the verified answer has 6 | 1 |
| second_highest_seller_revenue | PASS: right | 1 |
| second_highest_seller_revenue_per_state | PASS: right | 2 |
| top3_sellers_by_orders_per_city | FAIL: 3095 rows, the verified answer has 1095 | 1 |
| library_first_and_last_day | FAIL: 3 columns, the verified answer has 5 | 1 |
| library_moving_average | FAIL: 2 columns, the verified answer has 4 | 1 |
| library_state_shares | FAIL: no result (database error: column "total" does not exist) | 3 |
| library_states_for_80_percent | FAIL: no result (database error: column "ordered_revenue.cumulative" must appear in the GROUP BY clause or be use) | 3 |
| compound_monthly_revenue_growth | FAIL: 17 rows, the verified answer has 1 | 1 |
| median_wait_before_second_order | PASS: right | 3 |
| revenue_feb_to_jul_2018_vs_2017 | FAIL: 1 columns, the verified answer has 3 | 1 |
| revenue_year_over_year | FAIL: 9 rows, the verified answer has 24 | 1 |
| second_order_per_person | FAIL: 4 columns, the verified answer has 5 | 3 |
| daily_active_users | PASS: right | 1 |
| dau_mau_stickiness_per_month | FAIL: no result (database error: aggregate functions are not allowed in GROUP BY) | 3 |
| retention_d7_by_weekly_cohort | FAIL: no result (timeout: canceling statement due to statement timeout) | 3 |
| retention_on_day_7_or_later_april | FAIL: 2 columns, the verified answer has 3 | 1 |
| visitors_and_buyers | FAIL: no generated column has the values of 'buyers' | 1 |
| visitors_by_active_days_histogram | FAIL: 1 rows, the verified answer has 7 | 1 |
| cancellation_rate_per_day_without_banned_sellers | FAIL: 3 columns, the verified answer has 5 | 2 |
| conversion_device_channel_cube | FAIL: no result (database error: column "conversion_data.channel" must appear in the GROUP BY clause or be used i) | 3 |
| conversion_per_month_average_vs_total | FAIL: 4 rows, the verified answer has 6 | 1 |
| funnel_per_visitor_day | FAIL: 119 rows, the verified answer has 1 | 1 |
| funnel_per_visitor_four_months | FAIL: no generated column has the values of 'page_view' | 1 |
| payments_per_month_by_device_pivot | FAIL: 4 columns, the verified answer has 5 | 1 |
| busy_periods_and_quiet_gaps | FAIL: no result (database error: window functions are not allowed in WHERE) | 3 |
| daily_peak_concurrent_sessions | FAIL: no result (database error: window function calls cannot be nested) | 3 |
| session_summary_30_min | FAIL: no result (database error: column "device" does not exist) | 3 |
| sessions_by_device | FAIL: no result (database error: column "session_no" does not exist) | 3 |
| busiest_hour_amazonas_two_clocks | FAIL: 3262 rows, the verified answer has 2 | 1 |
| daily_orders_including_days_without | FAIL: no generated column has the values of 'orders' | 1 |
| last_non_direct_touch_per_payment | FAIL: no result (database error: column p.visitor_id does not exist (hint: Perhaps you meant to reference the col) | 3 |
| payments_with_a_page_view_10_minutes_before | FAIL: 1 columns, the verified answer has 2 | 2 |
| sao_paulo_clock_changes_2016_2026 | FAIL: 2856 rows, the verified answer has 7 | 2 |
| shop_days_not_24_hours | FAIL: no result (database error: column "day_length" does not exist) | 3 |
| contacts_per_mail_provider | FAIL: 4073 rows, the verified answer has 10 | 1 |
| contacts_with_broken_email | FAIL: 1044 rows, the verified answer has 143 | 1 |
| item_price_percentiles | FAIL: no generated column has the values of 'p25_p50_p75_p90_p99' | 1 |
| median_delivery_days_per_state | FAIL: 3 columns, the verified answer has 4 | 1 |
| orders_in_the_10pct_hash_sample | FAIL: no result (database error: invalid input syntax for type integer: "adce139aab62d13a79123e4ea3b7366c") | 3 |
| unusual_revenue_days | FAIL: 9 rows, the verified answer has 10 | 1 |
| days_ten_percent_below_usual | FAIL: 0 rows, the verified answer has 143 | 1 |
| revenue_change_by_state_2018_05_23 | FAIL: 1 rows, the verified answer has 25 | 1 |
