# 0008: The first star schema is built by dbt models; the Python modules of phase 12 stay

**Date:** 2026-12-29 · **Status:** accepted · **Made on:** [dbt: SQL as code](../../iterations/phase-15-orchestration-dbt/171-dbt-sql-as-code.md)

## Context

The phase 'Tables built for questions' built the shop's star schema with SQL inside Python: [`src/orbit/star/build.py`](../../src/orbit/star/build.py) holds twelve steps (staging, five dimensions, the fact table, keys, statistics) as Python strings in a hand-written order, and one step, the holidays of the calendar, is Python code that writes UPDATEs. Later modules of that phase (`keys`, `scd`, `as_of`, `facts`, `bridges`) build on its tables in the schema `star`, each run by hand in the right order.

That works, but the order of the steps lives only in the tuple `STEPS` and in the head of whoever wrote it; the SQL gets no help from an editor or a reviewer, and one table cannot be rebuilt on its own.

## What changed

1. **A dbt project in [`warehouse/`](../../warehouse/)** (dbt Core 1.12.8 with the adapter dbt-postgres 1.11.0, already in `pyproject.toml`). `profiles.yml` lives in the repo and reads every connection setting from environment variables; dbt 1.12 loads the project's git-ignored `.env` from the folder it runs in, without overriding variables the shell already has, so `POSTGRES_DB=<copy>` before the command builds into another database.
2. **Sources** for the seven shop tables the star reads (schema `public`, read only), **seven staging views** (`stg_shop__*`, one per source table: pick columns, rename), **four intermediate views** (`int_payments_rolled_up_to_orders`, `int_orders_enriched` = the old temporary table `stg_orders`, `int_customers_latest_address` = `stg_customers`, `int_special_days` = the holidays and shop events), and **six marts as tables** with the same names, columns, types and rows as `build.py`'s: `dim_customer`, `dim_product`, `dim_seller`, `dim_date`, `dim_order_profile`, `fact_order_items`.
3. **Schemas:** `analytics_staging`, `analytics_intermediate` and `analytics` (dbt's default rule: target schema `analytics`, plus `_<name>` for a folder with `+schema: <name>`). Never `public`, never `star`.
4. **The calendar:** the holidays are a Jinja list in `int_special_days`, and Easter and Black Friday are macros (`warehouse/macros/brazil_calendar.sql`) that write SQL arithmetic, so the years still come from the data, as in `build.py`. A seed (a CSV file loaded by dbt) was the other option; it would have fixed the list to the years written in the file. The date key is a macro too (`date_key`), used by `dim_date` and `fact_order_items`.
5. **A check** [`src/orbit/pipelines/warehouse.py`](../../src/orbit/pipelines/warehouse.py): `compare` (columns, counts, EXCEPT ALL in both directions for the six tables) and `time` (both builds, alternating, medians).
6. Anonymous usage statistics of dbt are switched off in `dbt_project.yml`, so nothing is sent to dbt Labs and no `.user.yml` is written.

## What was measured

On a copy of the shop's database (`orbit_171`, made with `TEMPLATE orbit`), on this server:

| Check | Result |
|---|---|
| The six tables, `star.*` against `analytics.*` | same columns and types; 112,650 / 49 / 1,096 / 3,095 / 32,951 / 96,096 rows in both; 0 rows in either EXCEPT ALL |
| Fingerprint of the fact table (md5 of all rows in key order) | `4cb2673b4ef86ec517969f336ca05188` in both, the value 'A star schema for the shop' printed |
| One row changed on purpose (`shop_event` of 24 November 2017) | `compare` reported 1 and 1 for `dim_date` and exit code 1; `dbt build --select dim_date` repaired it |
| `orbit.star.build`, start to finish | median 3.74 s (3.69 to 3.82), 7 runs |
| `dbt build`, start to finish | median 6.98 s (6.83 to 7.24), 7 runs |
| of which dbt's own time for the 17 models | median 3.20 s (3.09 to 3.43) |
| `dbt build --threads 1` | median 7.18 s; models 3.34 s (7 runs): the fact table waits for its parents, so more threads save little |
| The fact table on disk | 22.6 MB (no indexes) against 31.4 MB in `star` (with its primary key) |

Commands:

```bash
POSTGRES_DB=orbit_171 uv run python -m orbit.star.build
POSTGRES_DB=orbit_171 uv run dbt build --project-dir warehouse --profiles-dir warehouse
POSTGRES_DB=orbit_171 uv run python -m orbit.pipelines.warehouse compare
POSTGRES_DB=orbit_171 uv run python -m orbit.pipelines.warehouse time --runs 7
POSTGRES_DB=orbit_171 uv run python -m orbit.pipelines.warehouse time --runs 7 --threads 1
```

## Decision

- **The dbt project owns the six tables of the first star**, in the schema `analytics`. New tables for reports are written as dbt models from now on, and later pages of the phase add to it: tests, contracts and snapshots, incremental models, CI, the semantic layer, and a step of the nightly Airflow DAG that runs `dbt build` after the load.
- **`src/orbit/star/` stays, unchanged**, with its schema `star`. The pages and tests of 'Tables built for questions' (keys, history, versions in time, kinds of fact table, bridges, the schema review) run on it, and `build.py` is now the reference that the dbt project is compared with: `compare` must say "equal" after any change to either side.
- **Accepted costs.** `dbt build` takes about 3 s longer from start to finish, almost all of it dbt starting and reading the project. The dbt tables have no primary or foreign keys and no reconciliation yet (added by 'Tests, contracts and snapshots in dbt'). Each table is swapped in whole on its own (dbt builds `<name>__dbt_tmp`, then renames), but the six are not one transaction as in `build.py`: a reader during a build can see a new dimension next to the old fact table for a moment.

## Consequences

- Two copies of the same star exist on purpose. A change to the logic of the first star is made in `warehouse/models/` first; `build.py` changes only to keep the two equal, as long as the modules of phase 12 need it.
- The shop's loader drops its tables with `CASCADE`, which also drops the staging views that read them: after a reload of the shop, run `dbt build` again.

## What would change the decision

- **The modules of phase 12 move into dbt** (the surrogate keys and the customer history are natural candidates for a dbt snapshot and incremental models): then `build.py` and the schema `star` are removed, and this record is replaced.
- **`compare` stops saying "equal"** after a change that was not meant to change the numbers: then the change is wrong, whichever side it is on.
- **dbt v2** (the rewritten engine, now the default for new installations) lists no PostgreSQL adapter today; if the database moves (the lakehouse phase) or v2 adds PostgreSQL, the move to v2 is a decision of its own.
