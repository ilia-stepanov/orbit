# SQL exam: dev-ctx-no-samples

Variant **ctx-no-samples**: schema as context, layers: names + descriptions + values + definitions.
Model `qwen3-8b`, prompt hash `15747c7ebc64`, split `fa1bf1219489` (43 examples questions), notes `df0397ab16dd`, commit `593a5d6` (dirty), database `orbit_p10`, made 2026-12-27T02:12:55+00:00.

| Score | Questions | 95% range |
|---|---|---|
| execution accuracy, strict | 1/43 (2%) | 0.00 to 0.07 |
| execution accuracy, lenient (extra columns forgiven) | 2/43 (5%) | 0.00 to 0.11 |
| exact match (same SQL text after sqlglot) | 0/43 (0%) | 0.00 to 0.00 |
| a query ran | 29/43 (67%) | 0.53 to 0.81 |

Tries: {1: 24, 2: 4, 3: 15}; repaired 5 (right after it: 0); failed tries stopped by {'database error': 40, 'timeout': 1, 'reply': 4, 'check': 3}.
Right by result but not by text: 2. Same text but wrong result: 0.
Model seconds per question (median): 18.5; database: generated 0.2177 s, verified 0.3761 s; questions really asked now: 43; wall time 1216.1 s.

| Folder | Questions | Strict | Lenient | Exact |
|---|---|---|---|---|
| 038-window-functions-ranking | 4 | 0 | 1 | 0 |
| 039-window-functions-running-totals | 4 | 0 | 0 | 0 |
| 040-window-functions-comparing-rows-in-time | 5 | 0 | 0 | 0 |
| 042-product-metrics-active-users-retention-churn | 6 | 1 | 1 | 0 |
| 043-funnels-and-pivots | 6 | 0 | 0 | 0 |
| 044-sessions-streaks-and-overlaps | 4 | 0 | 0 | 0 |
| 045-time-dates-and-missing-days | 6 | 0 | 0 | 0 |
| 046-messy-data-in-sql | 6 | 0 | 0 | 0 |
| 047-why-did-the-number-drop | 2 | 0 | 0 | 0 |

| Question | Verdict | Tries |
|---|---|---|
| exactly_three_sellers_per_city_by_orders | FAIL: 1062 rows, the verified answer has 1083 | 2 |
| second_highest_seller_revenue | FAIL: no generated column has the values of 'second_highest_revenue' | 1 |
| second_highest_seller_revenue_per_state | pass (lenient): right, with 1 extra column | 1 |
| top3_sellers_by_orders_per_city | FAIL: 1068 rows, the verified answer has 1095 | 3 |
| library_first_and_last_day | FAIL: 46 rows, the verified answer has 24 | 2 |
| library_moving_average | FAIL: 614 rows, the verified answer has 616 | 1 |
| library_state_shares | FAIL: 28 rows, the verified answer has 27 | 1 |
| library_states_for_80_percent | FAIL: no result (database error: column "percentile.percent" must appear in the GROUP BY clause or be used in an ) | 3 |
| compound_monthly_revenue_growth | FAIL: no generated column has the values of 'compound_pct_per_month' | 1 |
| median_wait_before_second_order | FAIL: no result (database error: column "customer_unique_id" does not exist) | 3 |
| revenue_feb_to_jul_2018_vs_2017 | FAIL: 1 columns, the verified answer has 3 | 1 |
| revenue_year_over_year | FAIL: 12 rows, the verified answer has 24 | 1 |
| second_order_per_person | FAIL: 0 rows, the verified answer has 2997 | 1 |
| daily_active_users | PASS: right | 1 |
| dau_mau_stickiness_per_month | FAIL: no result (database error: column "shop_day" does not exist) | 3 |
| retention_d7_by_weekly_cohort | FAIL: no result (timeout: canceling statement due to statement timeout) | 3 |
| retention_on_day_7_or_later_april | FAIL: no result (database error: cannot cast type record to date) | 3 |
| visitors_and_buyers | FAIL: no result (database error: column o.customer_unique_id does not exist) | 3 |
| visitors_by_active_days_histogram | FAIL: 1 rows, the verified answer has 7 | 1 |
| cancellation_rate_per_day_without_banned_sellers | FAIL: 3 columns, the verified answer has 5 | 1 |
| conversion_device_channel_cube | FAIL: no result (database error: column "event_type" does not exist) | 3 |
| conversion_per_month_average_vs_total | FAIL: 119 rows, the verified answer has 6 | 1 |
| funnel_per_visitor_day | FAIL: 119 rows, the verified answer has 1 | 1 |
| funnel_per_visitor_four_months | FAIL: no generated column has the values of 'page_view' | 1 |
| payments_per_month_by_device_pivot | FAIL: 12 rows, the verified answer has 4 | 1 |
| busy_periods_and_quiet_gaps | FAIL: no result (database error: syntax error at or near "end") | 3 |
| daily_peak_concurrent_sessions | FAIL: no result (database error: window function calls cannot be nested) | 3 |
| session_summary_30_min | FAIL: no result (check: the query could not be parsed: Expecting ). Line 30, Col: 30.) | 3 |
| sessions_by_device | FAIL: 1 rows, the verified answer has 3 | 2 |
| busiest_hour_amazonas_two_clocks | FAIL: 1 rows, the verified answer has 2 | 1 |
| daily_orders_including_days_without | FAIL: no result (database error: syntax error at or near "UNION") | 3 |
| last_non_direct_touch_per_payment | FAIL: 4 rows, the verified answer has 5 | 1 |
| payments_with_a_page_view_10_minutes_before | FAIL: 1 columns, the verified answer has 2 | 1 |
| sao_paulo_clock_changes_2016_2026 | FAIL: 119 rows, the verified answer has 7 | 2 |
| shop_days_not_24_hours | FAIL: no result (database error: column "orders.order_purchase_timestamp" must appear in the GROUP BY clause or b) | 3 |
| contacts_per_mail_provider | FAIL: 1841 rows, the verified answer has 10 | 1 |
| contacts_with_broken_email | FAIL: 4327 rows, the verified answer has 143 | 1 |
| item_price_percentiles | FAIL: no generated column has the values of 'p25_p50_p75_p90_p99' | 1 |
| median_delivery_days_per_state | FAIL: 3 columns, the verified answer has 4 | 1 |
| orders_in_the_10pct_hash_sample | FAIL: no result (database error: invalid input syntax for type integer: "adce139aab62d13a79123e4ea3b7366c") | 3 |
| unusual_revenue_days | FAIL: 6 rows, the verified answer has 10 | 1 |
| days_ten_percent_below_usual | FAIL: 0 rows, the verified answer has 143 | 1 |
| revenue_change_by_state_2018_05_23 | FAIL: no result (database error: column "customer_state" does not exist) | 3 |
