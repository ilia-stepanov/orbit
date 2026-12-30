# 2026-12-30 · Drill: the revenue reports showed 1.8 times the revenue

**Status:** reviewed. **Severity:** 2 (wrong data in production; in a drill, so nobody acted on it). **Author:** the course, from the run of [`labs/175-a-bad-deploy-undo-wrong-data/drill.py timeline`](../../labs/175-a-bad-deploy-undo-wrong-data/drill.py) (page 'A bad deploy: undo wrong data'). **Reviewed by:** the owner, when doing the page.

This was a **drill**: the mistake was released on purpose, in a copy of the shop's database, to practice the response. Every number below comes from that run; the full results are in [`labs/175-a-bad-deploy-undo-wrong-data/results.md`](../../labs/175-a-bad-deploy-undo-wrong-data/results.md). The template is in [README.md](README.md).

## Summary

A release added two revenue reports for the board pack and the sellers' dashboard. Their shared base model joined the order profiles on two of the three columns of the profiles' key, so most items were counted twice: both reports showed 24,475,345.97 reais of revenue instead of 13,591,643.70 (1.80 times). Every automatic check passed. The wrong numbers were found by comparing the reports with the fact table, the release was rolled back (12.2 s of machine time), the report tables that the rollback left behind were dropped by hand, and a fixed version with a new test was released.

## Impact

- **Wrong:** `analytics.rpt_revenue_by_month` and `analytics.rpt_revenue_by_seller_state` (every row; revenue 1.80 times too high in total, more for months and states with many credit card orders). The view `analytics.rpt_item_revenue` under them.
- **Readers (blast radius, from the release's manifest):** the exposures `board_pack` (owner Sam, finance) and `sellers_dashboard` (owner Priya, shop). No other model, test or metric reads the reports.
- **Not affected:** the six tables of the star and their tests. The reports' counts of orders were right (98,666), which made the wrong revenue look believable.
- **Duration:** 11.8 s of this run, from the end of the release's build to the moment the orphan tables were dropped. In production nobody would have noticed until a person compared the board pack with the books: no check looks at the reports' money.
- **Reads while wrong:** 4 and 3 reads by `pg_stat_user_tables` (the reports' own tests and the drill's queries); in production this counter tells how many queries saw the wrong rows.

## Timeline

One run (run 1). In the drill the script checked right after the build, so detection took no time; the steps marked "next" were not timed. The rows with + give the seconds each step took.

| Time | What happened |
|---|---|
| before | The change "revenue reports for the board pack" passed CI's dbt step (9 nodes, exit 0) and was released (`release deploy`, commit recorded as passed). |
| 0.0 s | The production build ended with exit 0 (22 models and the snapshot, 24 tests passed). The reports are live. |
| next | Detected: the reports' total is 1.801 times the fact table's `sum(price)`, which the reconciliation ties to the shop on every build. |
| next | Blast radius from the manifest: changed models `rpt_item_revenue`, `rpt_revenue_by_month`, `rpt_revenue_by_seller_state`; below the base model 2 models, 4 tests, 2 exposures. |
| +0.03 s | Rollback: `release deploy` of the previous release (the link `current` switched). |
| +11.6 s | The production build of the previous release ended (exit 0, 39 nodes). **The two report tables were still there, still wrong**: dbt does not drop a table whose model is gone. The view was gone (dropped by `CASCADE` when `dim_order_profile` was rebuilt). |
| +0.005 s | The two orphan tables dropped. Wrong data out of sight: 11.8 s after it appeared. |
| +0.7 s | Verified: the six star tables equal the Python build (`compare`, 6 of 6). |
| later | Fix released: the base model starts from the fact table, and a new test ties both reports to it (the test failed on the broken code in CI, passed on the fix). |

Time to recover, by the machine: deploy 0.03 s + build 11.62 s + drop 0.005 s + verify 0.66 s = 12.31 s (median of three runs 12.21 s).

## Root cause and contributing causes

1. **The join used part of a key.** `dim_order_profile` is unique on (order_status, payment_types, paid_in_installments); the report base joined on the first two. An order paid by credit card matches the profile with installments and the one without.
2. **The report re-derived what the fact table already had.** `fact_order_items` holds each item once with its `order_profile_key` and is reconciled with the shop on every build. The report rebuilt the link from the staging tables instead.
3. **The new models had tests of their shape, not of their money.** A unique key per report row and not-null revenue both passed: the reports group their rows, so a fan-out (a join that repeats rows) makes every sum bigger and every key still unique.
4. **CI can only run the tests that exist.** Slim CI built exactly the changed models and their tests, and all passed. The reconciliation of the star never ran on them because it does not read them.
5. **A rollback of code is not a rollback of data.** The previous release does not know the reports, so its build left them in place with their wrong rows.

## What went well

- The release step made going back cheap: the previous release was still on disk, and switching to it took 0.03 s.
- The manifest gave the blast radius at once, including the readers, because the change declared its exposures.
- The star itself was protected: in act 1 of the drill the same wrong join in the fact table was stopped by CI and, released past CI with `--skip-ci-check`, by the contract's primary key in the production build; the old table stayed.

## What went badly

- Nothing automatic found the wrong numbers.
- The rollback build alone did not take the wrong data away; the orphans had to be found and dropped by hand.
- Production was rebuilt in place: dbt replaces the tables one at a time, so readers can see some new tables next to old ones (in the lab, a reader saw such a mix for 0.74 s of a night's build).

## Where we were lucky

- The exposures named the owners, so we knew whom to tell. Without them, the manifest would have shown the models but not the dashboards.
- The wrong models were new. Had the mistake changed an existing report, the rollback would have restored its old rows, but only after a full rebuild.

## Action items

| Action | Kind | Owner | Status |
|---|---|---|---|
| Every model that reports money gets a test that ties its total to the fact table (`tests/reports_reconcile_with_the_fact.sql` of the fix is the pattern) | prevent | data team | done in the drill's fix; open for future reports |
| Report models start from the facts and join dimensions by their surrogate key, never by a part of the natural key; reviewers ask for it | prevent | reviewers | open |
| Every dashboard, export and app that reads `analytics` is declared as an exposure with its owner | detect | data team | open |
| After a rollback, list and drop the orphans (`drill.py orphans --manifest ...`); add it to the runbook | recover | on call | done: [docs/runbooks/warehouse.md](../runbooks/warehouse.md) |
| Build production write-audit-publish: into `analytics_next`, test, swap the schemas in one transaction, keep the previous version for a rollback by swap (3.5 ms against an 11.5 s rebuild in the lab) | recover | data platform | open: measured in the lab, not yet in `release build` (the snapshot needs its history kept outside the swap) |

## Lessons

- Green checks mean that the checks that exist passed. A new model arrives with the checks its author thought of.
- A grouped report hides a fan-out from key tests; only a test of the money finds it.
- A rollback has two halves: the code (seconds, with releases kept on disk) and the data (a rebuild, plus whatever the old code does not know about).
