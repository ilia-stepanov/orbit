# Results: A bad deploy, undo wrong data

Measured on 2026-12-30 on the course server (DGX-1, PostgreSQL 19 in the container `orbit-postgres`, dbt-core 1.12.8 with dbt-postgres 1.11.0), in a copy of the shop's database, with the dbt project as it was that day (19 models, 20 data tests, 1 snapshot, 2 unit tests). Three runs of each command; the medians are given, with the range. The server is shared, so single timings vary by about 5%.

The commands, from the project folder (`~/orbit`):

```bash
uv run python labs/175-a-bad-deploy-undo-wrong-data/drill.py timeline   # acts 1 to 4, about 90 s
uv run python labs/175-a-bad-deploy-undo-wrong-data/drill.py wap        # write-audit-publish, about 70 s
```

`timeline` rebuilds `analytics*` (and leaves them as the release of main builds them); `wap` works in `lab175*` schemas and drops them. Neither changes the shop's tables in `public`.

## Act 1: the fan-out in `fact_order_items` (the contract is there)

The join to `dim_order_profile` without `paid_in_installments` (two of the three columns of its key).

| What | Result (same in all 3 runs) |
|---|---|
| CI's dbt step (slim, `state:modified+ --defer`) | exit 1: `fact_order_items` error (the primary key of the contract), its 8 tests skipped |
| deployed with `--skip-ci-check`, production build | exit 1: `fact_order_items` error, 8 skipped, 18 other models and 12 tests built as before |
| `analytics.fact_order_items` | 112,650 rows before and after: the old table stayed |

The same join written as a query, without a key to stop it, gives 199,084 rows and 24,475,345.97 of revenue instead of 112,650 and 13,591,643.70: 1.80 times.

## Act 2: the same join in a new report (no contract, no money test)

| What | Result |
|---|---|
| CI's dbt step | exit 0, 9 nodes: 3 models, 4 tests (unique report key, not-null revenue), 2 exposures (no-op) |
| production build of the release | exit 0: 22 models and snapshot, 24 tests passed, 2 exposures |
| `rpt_revenue_by_month`, sum of revenue | 24,475,345.97 = 1.801 × the fact table's 13,591,643.70 |
| `rpt_revenue_by_seller_state`, sum of revenue | 24,475,345.97 (the same 1.801) |
| orders in the board pack | 98,666 = the fact table's 98,666 (a count of distinct orders does not show a fan-out) |

## Act 3: the response

| What | Run 1 | Run 2 | Run 3 | Median |
|---|---|---|---|---|
| models the release changed (manifest checksums) | 3 | 3 | 3 | rpt_item_revenue, rpt_revenue_by_month, rpt_revenue_by_seller_state |
| blast radius of `rpt_item_revenue` | 2 models, 4 tests, 2 exposures (board_pack: Sam; sellers_dashboard: Priya) | same | same | |
| reads counted by `pg_stat_user_tables` while live | 4 and 3 | 4 and 3 | 4 and 3 | the 4 tests and the drill's own queries; nobody else reads on this server |
| rollback: deploy the previous release | 0.026 s | 0.031 s | 0.029 s | **0.029 s** |
| rollback: production build | 11.62 s | 11.49 s | 11.38 s | **11.49 s** (39 nodes) |
| after the build: report tables still there, still 1.801 × | yes | yes | yes | the orphans |
| the report base view `rpt_item_revenue` after the build | gone | gone | gone | dropped by CASCADE when `dim_order_profile` was replaced |
| drop the 2 orphan tables | 0.005 s | 0.00 s | 0.00 s | |
| verify: `compare` analytics against star | 6 of 6 equal, 0.66 s | 0.68 s | 0.74 s | 0.68 s |
| time to recover, by the machine (deploy + build + drop + compare) | 12.31 s | 12.21 s | 12.15 s | **12.21 s** |
| wrong numbers live (release built → orphans dropped) | 11.8 s | 11.7 s | 11.6 s | 11.7 s |

## Act 4: the fix

| What | Result |
|---|---|
| broken reports + the new test `reports_reconcile_with_the_fact` in CI | exit 1, the test fails |
| fixed report base (starts from the fact table) + the test in CI | exit 0: 3 models, 5 tests, 2 exposures |
| production build of the fix | exit 0; both reports 13,591,643.70 = 1.000 × the fact table |

## wap: plain build in place against write-audit-publish

Nights of the shop: the orders placed before 2018-08-01, -02, -03, -04 copied into `lab175_shop`; the copy of the project builds into `lab175` (snapshot and unit tests left out). A reader asks `(people in dim_customer, items in fact_order_items)` every 5 ms.

| What | Run 1 | Run 2 | Run 3 | Median |
|---|---|---|---|---|
| first build (night 08-01) | 11.39 s | 10.81 s | 11.50 s | 11.39 s |
| plain build, night 08-02: answers seen | 3: old (89,819 / 105,401), **mixed (90,118 / 105,401)**, new (90,118 / 105,748) | 3, same | 3, same | |
| how long the mixed answer was seen | 0.74 s (52 answers) | 0.79 s (52) | 0.71 s (48) | **0.74 s** |
| write-audit-publish, night 08-03: answers seen | 2: old, new (90,414 / 106,084) | 2 | 2 | never a mix |
| the swap inside it | 3.0 ms | 2.3 ms | 1.8 ms | 2.3 ms |
| bad night 08-04 (last day's items loaded twice), WAP | build exit 1 (`fact_order_items`, primary key); not published; readers kept 90,414 / 106,084 | same | same | |
| the same bad night, plain build | exit 1; `dim_customer` replaced (90,715 people), fact kept (106,084 items): a mix that **stays** | same | same | |
| reader errors, all phases | 0 | 0 | 0 | |
| slowest reader answer | 52, 29, 34, 68 ms | similar | similar | |
| rollback by swap (the previous version back) | 3.8 ms | 3.5 ms | 3.4 ms | **3.5 ms**, against a rebuild of 11.39 s |
| 21 swaps back and forth, nobody reading | median 3.6 ms (3.1–5.0) | 3.1 ms (2.8–5.8) | 3.0 ms (2.8–3.4) | **3.1 ms** |
| slow reader (3 s) on the live fact table: rename the schemas | 0.002 s | 0.002 s | 0.002 s | not blocked |
| slow reader (3 s): rename the table (what dbt does per model) | 2.530 s | 2.526 s | 2.529 s | **waits for the reader** |

Size: the production schema `analytics` held 71 MB of tables and indexes; blue-green keeps a second copy, so about twice that while both versions exist.

The ad hoc check of the lock behavior with `psql` (before the script): a schema swap under a running 3 s query took 0.17 s including `docker exec`; a table rename under the same query 2.64 s.
