# Runbook: wrong data in the warehouse

A **runbook** is the page of instructions for whoever is **on call**: the person whose turn it is to answer alerts. This one is for wrong numbers in dbt's production schemas (`analytics`, `analytics_staging`, `analytics_intermediate`, `analytics_snapshots`), which the Airflow DAG `warehouse` ([`pipelines/dags/warehouse.py`](../../pipelines/dags/warehouse.py)) builds after each night's load from the current release (`data/warehouse/current`, made by [`src/orbit/pipelines/release.py`](../../src/orbit/pipelines/release.py), 'CI/CD for data'). Written in 'A bad deploy: undo wrong data'; the drill it comes from is [docs/incidents/2026-12-30-drill-revenue-reports-doubled.md](../incidents/2026-12-30-drill-revenue-reports-doubled.md).

All commands run in the project folder, `~/orbit`.

## 1. Is it real, and what is wrong?

Compare the suspicious number with a number you trust. The fact table is reconciled with the shop's own tables on every build (the test `star_reconciles_with_the_shop`), so start there:

```bash
docker exec orbit-postgres psql -U orbit -d orbit -c "SELECT sum(price) FROM analytics.fact_order_items"
```

Note the time, the table, the wrong value and the right one. Open a postmortem file from [docs/incidents/README.md](../incidents/README.md) now and write as you go.

## 2. What did it touch? (blast radius)

Which release is live, and what changed in it:

```bash
uv run python -m orbit.pipelines.release status
ls -lt data/warehouse/releases/
```

Everything below the broken model, with the dashboards (exposures) and their owners, from the release's manifest:

```bash
uv run python labs/175-a-bad-deploy-undo-wrong-data/drill.py blast --manifest data/warehouse/current/target/manifest.json --node MODEL_NAME
```

Tell the owners of the exposures it lists, before they tell you: what is wrong, since when, and that a fix is under way.

## 3. Take the wrong data away

**Rollback** (go back to the previous release) when the cause is new code; **roll forward** (release a fix) when going back would lose something people need, or when the cause is the data and not the code.

Rollback:

```bash
uv run python -m orbit.pipelines.release deploy PREVIOUS_COMMIT   # a commit that passed CI
uv run python -m orbit.pipelines.release build
uv run python -m orbit.pipelines.release publish-state
```

Then the **orphans**: tables the bad release built and the previous one does not know. dbt does not drop them, and they keep their wrong rows:

```bash
uv run python labs/175-a-bad-deploy-undo-wrong-data/drill.py orphans --manifest data/warehouse/current/target/manifest.json
```

Drop each one it lists after checking that it is not someone's own table (`DROP TABLE analytics.NAME;`).

## 4. Verify

The build ran every data test (exit 0 means all passed). Check the number of step 1 again, and if the Python star exists, compare the six star tables with it:

```bash
uv run python -m orbit.pipelines.warehouse compare
```

## 5. Afterwards

Finish the postmortem within two working days: timeline, blast radius, causes (in the system, never a person), action items with owners. Add the test that would have caught it, so that CI stops the same mistake next time.
