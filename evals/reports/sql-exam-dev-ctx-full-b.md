# SQL exam: dev-ctx-full-b

Variant **ctx-full**: schema as context, layers: names + descriptions + samples + values + definitions.
Model `qwen3-8b`, prompt hash `a3b3d507346d`, split `fa1bf1219489` (43 examples questions), notes `df0397ab16dd`, commit `593a5d6` (dirty), database `orbit_p10`, made 2026-12-26T22:42:33+00:00.

| Score | Questions | 95% range |
|---|---|---|
| execution accuracy, strict | 0/43 (0%) | 0.00 to 0.00 |
| execution accuracy, lenient (extra columns forgiven) | 1/43 (2%) | 0.00 to 0.07 |
| exact match (same SQL text after sqlglot) | 0/43 (0%) | 0.00 to 0.00 |
| a query ran | 30/43 (70%) | 0.56 to 0.83 |

Tries: {1: 22, 2: 5, 3: 16}; repaired 8 (right after it: 1); failed tries stopped by {'database error': 44, 'timeout': 2, 'reply': 2, 'check': 2}.
Right by result but not by text: 1. Same text but wrong result: 0.
Model seconds per question (median): 22.46; database: generated 0.2453 s, verified 0.3761 s; questions really asked now: 43; wall time 1524.6 s.

| Folder | Questions | Strict | Lenient | Exact |
|---|---|---|---|---|
| 038-window-functions-ranking | 4 | 0 | 1 | 0 |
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
| exactly_three_sellers_per_city_by_orders | FAIL: no result (database error: column reference "seller_id" is ambiguous) | 3 |
| second_highest_seller_revenue | FAIL: no generated column has the values of 'second_highest_revenue' | 1 |
| second_highest_seller_revenue_per_state | pass (lenient): right, with 1 extra column | 2 |
| top3_sellers_by_orders_per_city | FAIL: 1074 rows, the verified answer has 1095 | 3 |
| library_first_and_last_day | FAIL: 23 rows, the verified answer has 24 | 2 |
| library_moving_average | FAIL: 613 rows, the verified answer has 616 | 1 |
| library_state_shares | FAIL: 28 rows, the verified answer has 27 | 1 |
| library_states_for_80_percent | FAIL: no result (database error: column "sub.price" must appear in the GROUP BY clause or be used in an aggregate) | 3 |
| compound_monthly_revenue_growth | FAIL: no generated column has the values of 'compound_pct_per_month' | 1 |
| median_wait_before_second_order | FAIL: no result (database error: column "customer_unique_id" does not exist) | 3 |
| revenue_feb_to_jul_2018_vs_2017 | FAIL: 1 columns, the verified answer has 3 | 1 |
| revenue_year_over_year | FAIL: 0 rows, the verified answer has 24 | 1 |
| second_order_per_person | FAIL: 0 rows, the verified answer has 2997 | 1 |
| daily_active_users | FAIL: no generated column has the values of 'dau' | 1 |
| dau_mau_stickiness_per_month | FAIL: no result (database error: column "day" does not exist) | 3 |
| retention_d7_by_weekly_cohort | FAIL: no result (timeout: canceling statement due to statement timeout) | 3 |
| retention_on_day_7_or_later_april | FAIL: no result (database error: column "event_time" does not exist) | 3 |
| visitors_and_buyers | FAIL: no result (database error: aggregate functions are not allowed in GROUP BY) | 3 |
| visitors_by_active_days_histogram | FAIL: 1 rows, the verified answer has 7 | 1 |
| cancellation_rate_per_day_without_banned_sellers | FAIL: 3 columns, the verified answer has 5 | 3 |
| conversion_device_channel_cube | FAIL: no generated column has the values of 'device' | 2 |
| conversion_per_month_average_vs_total | FAIL: 119 rows, the verified answer has 6 | 1 |
| funnel_per_visitor_day | FAIL: no result (database error: column curr.visitor_id does not exist (hint: Perhaps you meant to reference the ) | 3 |
| funnel_per_visitor_four_months | FAIL: no result (database error: column "paid" does not exist) | 3 |
| payments_per_month_by_device_pivot | FAIL: 12 rows, the verified answer has 4 | 1 |
| busy_periods_and_quiet_gaps | FAIL: no result (database error: window function calls cannot be nested) | 3 |
| daily_peak_concurrent_sessions | FAIL: 1 rows, the verified answer has 119 | 3 |
| session_summary_30_min | FAIL: 4 columns, the verified answer has 5 | 1 |
| sessions_by_device | FAIL: 1 rows, the verified answer has 3 | 2 |
| busiest_hour_amazonas_two_clocks | FAIL: 738 rows, the verified answer has 2 | 1 |
| daily_orders_including_days_without | FAIL: no result (database error: syntax error at or near "UNION") | 3 |
| last_non_direct_touch_per_payment | FAIL: 4 rows, the verified answer has 5 | 1 |
| payments_with_a_page_view_10_minutes_before | FAIL: 1 columns, the verified answer has 2 | 1 |
| sao_paulo_clock_changes_2016_2026 | FAIL: 122 rows, the verified answer has 7 | 1 |
| shop_days_not_24_hours | FAIL: no result (check: the query could not be parsed: Expecting ). Line 5, Col: 11.) | 3 |
| contacts_per_mail_provider | FAIL: 3847 rows, the verified answer has 10 | 1 |
| contacts_with_broken_email | FAIL: 4326 rows, the verified answer has 143 | 1 |
| item_price_percentiles | FAIL: no generated column has the values of 'p25_p50_p75_p90_p99' | 1 |
| median_delivery_days_per_state | FAIL: 3 columns, the verified answer has 4 | 1 |
| orders_in_the_10pct_hash_sample | FAIL: no result (database error: invalid input syntax for type integer: "adce139aab62d13a79123e4ea3b7366c") | 3 |
| unusual_revenue_days | FAIL: 0 rows, the verified answer has 10 | 1 |
| days_ten_percent_below_usual | FAIL: 40 rows, the verified answer has 143 | 1 |
| revenue_change_by_state_2018_05_23 | FAIL: 14 rows, the verified answer has 25 | 2 |
