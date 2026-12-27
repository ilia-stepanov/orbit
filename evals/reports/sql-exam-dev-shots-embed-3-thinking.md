# SQL exam: dev-shots-embed-3-thinking

Variant **shots-embed-3**: product context + 3 example(s) chosen by meaning, as turns.
Model `qwen3-8b-thinking`, prompt hash `15747c7ebc64`, split `fa1bf1219489` (9 examples questions), notes `df0397ab16dd`, commit `593a5d6` (dirty), database `orbit_p10`, made 2026-12-27T07:24:13+00:00.

| Score | Questions | 95% range |
|---|---|---|
| execution accuracy, strict | 0/9 (0%) | 0.00 to 0.00 |
| execution accuracy, lenient (extra columns forgiven) | 0/9 (0%) | 0.00 to 0.00 |
| exact match (same SQL text after sqlglot) | 0/9 (0%) | 0.00 to 0.00 |
| a query ran | 5/9 (56%) | 0.23 to 0.88 |

Tries: {1: 1, 2: 1, 3: 7}; repaired 4 (right after it: 0); failed tries stopped by {'database error': 15, 'reply': 4}.
Right by result but not by text: 0. Same text but wrong result: 0.
Model seconds per question (median): 395.02; database: generated 0.2301 s, verified 2.362 s; questions really asked now: 9; wall time 4078.8 s.

| Folder | Questions | Strict | Lenient | Exact |
|---|---|---|---|---|
| 039-window-functions-running-totals | 2 | 0 | 0 | 0 |
| 042-product-metrics-active-users-retention-churn | 3 | 0 | 0 | 0 |
| 044-sessions-streaks-and-overlaps | 3 | 0 | 0 | 0 |
| 046-messy-data-in-sql | 1 | 0 | 0 | 0 |

| Question | Verdict | Tries |
|---|---|---|
| library_state_shares | FAIL: 3 columns, the verified answer has 4 | 3 |
| library_states_for_80_percent | FAIL: no generated column has the values of 'states_needed' | 1 |
| dau_mau_stickiness_per_month | FAIL: 4 columns, the verified answer has 5 | 2 |
| retention_d7_by_weekly_cohort | FAIL: 18 rows, the verified answer has 17 | 3 |
| visitors_by_active_days_histogram | FAIL: no result (database error: column "day_range" does not exist) | 3 |
| busy_periods_and_quiet_gaps | FAIL: no result (database error: syntax error at or near "LIMIT") | 3 |
| daily_peak_concurrent_sessions | FAIL: no generated column has the values of 'peak' | 3 |
| sessions_by_device | FAIL: no result (database error: column n.is_new does not exist) | 3 |
| orders_in_the_10pct_hash_sample | FAIL: no result (database error: invalid input syntax for type integer: "adce139a") | 3 |
