# SQL exam: dev-ctx-names

Variant **ctx-names**: schema as context, layers: names.
Model `qwen3-8b`, prompt hash `389530cac426`, split `fa1bf1219489` (43 examples questions), notes `df0397ab16dd`, commit `593a5d6` (dirty), database `orbit_p10`, made 2026-12-26T22:17:07+00:00.

| Score | Questions | 95% range |
|---|---|---|
| execution accuracy, strict | 0/43 (0%) | 0.00 to 0.00 |
| execution accuracy, lenient (extra columns forgiven) | 0/43 (0%) | 0.00 to 0.00 |
| exact match (same SQL text after sqlglot) | 0/43 (0%) | 0.00 to 0.00 |
| a query ran | 36/43 (84%) | 0.73 to 0.95 |

Tries: {1: 28, 2: 7, 3: 8}; repaired 8 (right after it: 0); failed tries stopped by {'database error': 23, 'check': 4, 'timeout': 3}.
Right by result but not by text: 0. Same text but wrong result: 0.
Model seconds per question (median): 12.93; database: generated 0.3455 s, verified 0.3761 s; questions really asked now: 43; wall time 918.9 s.

| Folder | Questions | Strict | Lenient | Exact |
|---|---|---|---|---|
| 038-window-functions-ranking | 4 | 0 | 0 | 0 |
| 039-window-functions-running-totals | 4 | 0 | 0 | 0 |
| 040-window-functions-comparing-rows-in-time | 5 | 0 | 0 | 0 |
| 042-product-metrics-active-users-retention-churn | 6 | 0 | 0 | 0 |
| 043-funnels-and-pivots | 6 | 0 | 0 | 0 |
| 044-sessions-streaks-and-overlaps | 4 | 0 | 0 | 0 |
| 045-time-dates-and-missing-days | 6 | 0 | 0 | 0 |
| 046-messy-data-in-sql | 6 | 0 | 0 | 0 |
| 047-why-did-the-number-drop | 2 | 0 | 0 | 0 |

| Question | Verdict | Tries |
|---|---|---|
| exactly_three_sellers_per_city_by_orders | FAIL: 1062 rows, the verified answer has 1083 | 2 |
| second_highest_seller_revenue | FAIL: no result (database error: column "seller_id" does not exist) | 3 |
| second_highest_seller_revenue_per_state | FAIL: 0 rows, the verified answer has 18 | 1 |
| top3_sellers_by_orders_per_city | FAIL: no result (database error: column orders.seller_id does not exist) | 3 |
| library_first_and_last_day | FAIL: 8 rows, the verified answer has 24 | 1 |
| library_moving_average | FAIL: 29 rows, the verified answer has 616 | 1 |
| library_state_shares | FAIL: 3 columns, the verified answer has 4 | 1 |
| library_states_for_80_percent | FAIL: no generated column has the values of 'states_needed' | 2 |
| compound_monthly_revenue_growth | FAIL: no generated column has the values of 'compound_pct_per_month' | 1 |
| median_wait_before_second_order | FAIL: no generated column has the values of 'people' | 2 |
| revenue_feb_to_jul_2018_vs_2017 | FAIL: 1 columns, the verified answer has 3 | 1 |
| revenue_year_over_year | FAIL: 12 rows, the verified answer has 24 | 1 |
| second_order_per_person | FAIL: 0 rows, the verified answer has 2997 | 1 |
| daily_active_users | FAIL: 122 rows, the verified answer has 119 | 1 |
| dau_mau_stickiness_per_month | FAIL: 5 rows, the verified answer has 4 | 1 |
| retention_d7_by_weekly_cohort | FAIL: 0 rows, the verified answer has 17 | 1 |
| retention_on_day_7_or_later_april | FAIL: 2 columns, the verified answer has 3 | 2 |
| visitors_and_buyers | FAIL: no generated column has the values of 'made_up_visitors' | 1 |
| visitors_by_active_days_histogram | FAIL: 1 rows, the verified answer has 7 | 1 |
| cancellation_rate_per_day_without_banned_sellers | FAIL: no result (database error: column "seller_id" does not exist) | 3 |
| conversion_device_channel_cube | FAIL: 1 rows, the verified answer has 24 | 3 |
| conversion_per_month_average_vs_total | FAIL: 0 rows, the verified answer has 6 | 2 |
| funnel_per_visitor_day | FAIL: 279 rows, the verified answer has 1 | 1 |
| funnel_per_visitor_four_months | FAIL: 4 rows, the verified answer has 1 | 1 |
| payments_per_month_by_device_pivot | FAIL: 5 rows, the verified answer has 4 | 1 |
| busy_periods_and_quiet_gaps | FAIL: 1 rows, the verified answer has 10 | 2 |
| daily_peak_concurrent_sessions | FAIL: 31 rows, the verified answer has 119 | 1 |
| session_summary_30_min | FAIL: no result (check: the query could not be parsed: Expecting ). Line 21, Col: 30.) | 3 |
| sessions_by_device | FAIL: no result (timeout: canceling statement due to statement timeout) | 3 |
| busiest_hour_amazonas_two_clocks | FAIL: 0 rows, the verified answer has 2 | 1 |
| daily_orders_including_days_without | FAIL: 634 rows, the verified answer has 774 | 1 |
| last_non_direct_touch_per_payment | FAIL: 0 rows, the verified answer has 5 | 1 |
| payments_with_a_page_view_10_minutes_before | FAIL: 1 columns, the verified answer has 2 | 1 |
| sao_paulo_clock_changes_2016_2026 | FAIL: no result (database error: syntax error at or near "ZONE") | 3 |
| shop_days_not_24_hours | FAIL: no result (database error: syntax error at or near "EXCEPT") | 3 |
| contacts_per_mail_provider | FAIL: 3847 rows, the verified answer has 10 | 1 |
| contacts_with_broken_email | FAIL: 0 rows, the verified answer has 143 | 1 |
| item_price_percentiles | FAIL: no generated column has the values of 'p25_p50_p75_p90_p99' | 1 |
| median_delivery_days_per_state | FAIL: 3 columns, the verified answer has 4 | 1 |
| orders_in_the_10pct_hash_sample | FAIL: 6253 rows, the verified answer has 10063 | 1 |
| unusual_revenue_days | FAIL: 8 rows, the verified answer has 10 | 1 |
| days_ten_percent_below_usual | FAIL: 218 rows, the verified answer has 143 | 2 |
| revenue_change_by_state_2018_05_23 | FAIL: 13 rows, the verified answer has 25 | 1 |
