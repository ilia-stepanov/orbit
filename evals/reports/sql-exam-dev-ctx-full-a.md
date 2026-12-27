# SQL exam: dev-ctx-full-a

Variant **ctx-full**: schema as context, layers: names + descriptions + samples + values + definitions.
Model `qwen3-8b`, prompt hash `d66fa1fff5c8`, split `fa1bf1219489` (43 examples questions), notes `df0397ab16dd`, commit `593a5d6` (dirty), database `orbit_p10`, made 2026-12-26T22:01:47+00:00.

| Score | Questions | 95% range |
|---|---|---|
| execution accuracy, strict | 2/43 (5%) | 0.00 to 0.11 |
| execution accuracy, lenient (extra columns forgiven) | 3/43 (7%) | 0.00 to 0.15 |
| exact match (same SQL text after sqlglot) | 0/43 (0%) | 0.00 to 0.00 |
| a query ran | 27/43 (63%) | 0.48 to 0.77 |

Tries: {1: 19, 2: 8, 3: 16}; repaired 8 (right after it: 2); failed tries stopped by {'database error': 41, 'check': 8, 'reply': 5, 'timeout': 2}.
Right by result but not by text: 3. Same text but wrong result: 0.
Model seconds per question (median): 20.91; database: generated 0.1808 s, verified 0.3761 s; questions really asked now: 43; wall time 1582.6 s.

| Folder | Questions | Strict | Lenient | Exact |
|---|---|---|---|---|
| 038-window-functions-ranking | 4 | 0 | 1 | 0 |
| 039-window-functions-running-totals | 4 | 0 | 0 | 0 |
| 040-window-functions-comparing-rows-in-time | 5 | 0 | 0 | 0 |
| 042-product-metrics-active-users-retention-churn | 6 | 1 | 1 | 0 |
| 043-funnels-and-pivots | 6 | 1 | 1 | 0 |
| 044-sessions-streaks-and-overlaps | 4 | 0 | 0 | 0 |
| 045-time-dates-and-missing-days | 6 | 0 | 0 | 0 |
| 046-messy-data-in-sql | 6 | 0 | 0 | 0 |
| 047-why-did-the-number-drop | 2 | 0 | 0 | 0 |

| Question | Verdict | Tries |
|---|---|---|
| exactly_three_sellers_per_city_by_orders | FAIL: no result (database error: column "seller_city" does not exist (hint: Perhaps you meant to reference the co) | 3 |
| second_highest_seller_revenue | FAIL: no generated column has the values of 'second_highest_revenue' | 1 |
| second_highest_seller_revenue_per_state | pass (lenient): right, with 1 extra column | 2 |
| top3_sellers_by_orders_per_city | FAIL: no result (database error: column orders.seller_id does not exist) | 3 |
| library_first_and_last_day | FAIL: 23 rows, the verified answer has 24 | 2 |
| library_moving_average | FAIL: 119 rows, the verified answer has 616 | 2 |
| library_state_shares | FAIL: 28 rows, the verified answer has 27 | 1 |
| library_states_for_80_percent | FAIL: no result (database error: column "ranked_states.cumulative_revenue" must appear in the GROUP BY clause or ) | 3 |
| compound_monthly_revenue_growth | FAIL: no generated column has the values of 'compound_pct_per_month' | 1 |
| median_wait_before_second_order | FAIL: no result (database error: column "customer_unique_id" does not exist) | 3 |
| revenue_feb_to_jul_2018_vs_2017 | FAIL: 1 columns, the verified answer has 3 | 1 |
| revenue_year_over_year | FAIL: 0 rows, the verified answer has 24 | 1 |
| second_order_per_person | FAIL: 0 rows, the verified answer has 2997 | 1 |
| daily_active_users | FAIL: no generated column has the values of 'dau' | 1 |
| dau_mau_stickiness_per_month | FAIL: no result (database error: column "day" does not exist) | 3 |
| retention_d7_by_weekly_cohort | FAIL: 19 rows, the verified answer has 17 | 2 |
| retention_on_day_7_or_later_april | FAIL: no result (database error: function pg_catalog.extract(unknown, integer) does not exist (hint: You might ne) | 3 |
| visitors_and_buyers | PASS: right | 1 |
| visitors_by_active_days_histogram | FAIL: 1 rows, the verified answer has 7 | 1 |
| cancellation_rate_per_day_without_banned_sellers | FAIL: no result (database error: column "seller_id" does not exist) | 3 |
| conversion_device_channel_cube | FAIL: 18 rows, the verified answer has 24 | 2 |
| conversion_per_month_average_vs_total | FAIL: 119 rows, the verified answer has 6 | 1 |
| funnel_per_visitor_day | FAIL: no result (database error: column curr.visitor_id does not exist (hint: Perhaps you meant to reference the ) | 3 |
| funnel_per_visitor_four_months | PASS: right | 2 |
| payments_per_month_by_device_pivot | FAIL: 12 rows, the verified answer has 4 | 1 |
| busy_periods_and_quiet_gaps | FAIL: no SQL in the reply | 3 |
| daily_peak_concurrent_sessions | FAIL: no result (timeout: canceling statement due to statement timeout) | 3 |
| session_summary_30_min | FAIL: no result (check: the query could not be parsed: Expecting ). Line 23, Col: 30.) | 3 |
| sessions_by_device | FAIL: no generated column has the values of 'sessions' | 1 |
| busiest_hour_amazonas_two_clocks | FAIL: 24 rows, the verified answer has 2 | 2 |
| daily_orders_including_days_without | FAIL: no result (check: the query could not be parsed: Invalid expression / Unexpected token. Line 4, Co) | 3 |
| last_non_direct_touch_per_payment | FAIL: no result (database error: missing FROM-clause entry for table "e") | 3 |
| payments_with_a_page_view_10_minutes_before | FAIL: 1 columns, the verified answer has 2 | 1 |
| sao_paulo_clock_changes_2016_2026 | FAIL: no result (database error: syntax error at or near "ZONE") | 3 |
| shop_days_not_24_hours | FAIL: no result (database error: column "events.event_time" must appear in the GROUP BY clause or be used in an a) | 3 |
| contacts_per_mail_provider | FAIL: 3847 rows, the verified answer has 10 | 1 |
| contacts_with_broken_email | FAIL: 4326 rows, the verified answer has 143 | 1 |
| item_price_percentiles | FAIL: no generated column has the values of 'p25_p50_p75_p90_p99' | 1 |
| median_delivery_days_per_state | FAIL: 3 columns, the verified answer has 4 | 1 |
| orders_in_the_10pct_hash_sample | FAIL: no result (database error: "a" is not a valid binary digit) | 3 |
| unusual_revenue_days | FAIL: 0 rows, the verified answer has 10 | 1 |
| days_ten_percent_below_usual | FAIL: 40 rows, the verified answer has 143 | 1 |
| revenue_change_by_state_2018_05_23 | FAIL: 13 rows, the verified answer has 25 | 2 |
