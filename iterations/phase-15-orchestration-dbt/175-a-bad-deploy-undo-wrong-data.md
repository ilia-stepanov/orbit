# 175 · A bad deploy: undo wrong data

`DE` · `Drill` · [Phase 15: Pipelines on a schedule](README.md) · 30 minutes

**Goal:** practice the worst morning of a data engineer before it happens. Release a mistake on purpose: a dbt model whose join counts most items twice, so that two revenue reports show 1.8 times the real revenue. First see what stops such a mistake and what does not: the same join in the fact table is stopped by CI and by the table's contract, while in a new report it passes every check. Then respond as on a real incident: find out which tables and dashboards were touched (the blast radius) from dbt's manifest, roll the release back and time it, find the tables the rollback leaves behind, verify, and write the postmortem. Then load new data the safe way, write-audit-publish: build where nobody reads, test, and publish with one swap that readers never see half-done.

**You will learn:** what an incident, its severity, time to detect and time to recover are; why green checks mean only that the checks that exist passed, and why a grouped report hides a fan-out from every key test; how to find the blast radius from dbt's manifest (its `child_map`, a breadth-first search, and exposures, dbt's record of who reads a model); rollback and roll forward, and when each is right; what a rollback of code leaves behind in the data (orphans) and why; what write-audit-publish and blue-green deployment are, how a swap of schemas in one transaction works in PostgreSQL, and why it beats replacing tables one at a time (measured with a reader watching, and with a slow reader); versioned datasets: kept releases, kept schemas, snapshots, time travel in Delta Lake, Snowflake and BigQuery, and branches in Iceberg and lakeFS; how an incident is handled step by step, and what a blameless postmortem contains.

**Words you need first:**

- **Terminal:** the text window where you type commands. All commands on this page run in the project folder, `~/orbit`.
- **dbt, model, test, contract:** dbt is the tool that builds tables and views inside the database from SQL files called **models** ('dbt: SQL as code'). A **data test** is a query that returns bad rows, run after a table is built; a **contract** fixes a table's columns, types and keys, checked while the table is made ('Tests, contracts and snapshots in dbt'). The project is in `warehouse/` and builds the shop's star into the schema `analytics` (a **schema** is a named folder of tables inside one database).
- **Fact table, dimension, key:** a fact table holds one row per event with its numbers (`fact_order_items`: one row per item sold, with its price); a dimension describes things (`dim_order_profile`: one row per combination of order status, payment method and "paid in installments"); a **key** is the column or columns that pick out exactly one row ('Grain, facts and dimensions', 'Keys').
- **Fan-out:** a join that repeats rows, so that sums grow ('Joins and their traps').
- **CI, release, deploy:** CI (continuous integration) is `scripts/ci.sh`, the checks every change must pass; a **release** is a copy of `warehouse/` from one commit that passed CI, and to **deploy** is to make production build from it (`python -m orbit.pipelines.release deploy`, then `build`, 'CI/CD for data').
- **Transaction:** statements that take effect together or not at all, between `BEGIN` and `COMMIT` ('Transactions and isolation').

> **From Sam, finance:** Last quarter a dashboard at my old company showed sales twice as high for three days, and two managers made plans on it before anyone noticed. With finance now reading Orbit's revenue from your warehouse, I need to know what happens here when a release puts wrong numbers in front of people. How fast can you take them away, how do you know what they touched and who saw them, and what stops the next one? Please rehearse it once on purpose and write down what happened, before it happens for real.

## How to use this page

Everything for this iteration is on this one page. Work from top to bottom, and do not look at the answers before you have answered.

| Step | What you do | Time |
|---|---|---|
| [Quiz before](#quiz-before) | Answer 10 questions about earlier iterations, then check them | 5 min |
| [Theory](#theory) | Read the ideas behind this iteration | 5 min |
| [Practice](#practice) | Run the drill, fill five gaps against the clock, load data the safe way, read the postmortem | 10 min |
| [Quiz after](#quiz-after) | Answer 10 questions about what you did, then check them | 5 min |
| [Interview questions](#interview-questions) | Answer two out loud, then compare with the model answers | 5 min |
| [Finish](#finish) | Write down your scores and what you measured, and save your work | 2 min |
| [Answers](#answers) | All the answers, at the end of the page | |

## Quiz before

All 10 questions come back to what earlier iterations taught. Most are about what this page builds on: the release step of 'CI/CD for data', the tests and contracts of 'Tests, contracts and snapshots in dbt', the full refresh of 'Rebuild everything or only what is new?' and the runbook of 'Retries, alerts and limits'. Two go further back: to the atomic writes of 'Idempotency: safe to run twice' and the grain of 'Grain, facts and dimensions'. Each one is marked *review* with the iteration it comes from. Write your answer on the **Your answer** line under each question, or run `uv run python scripts/quiz.py 175` to answer by clicking. Answer all 10 first, and only then check them in [Answers: quiz before](#answers-quiz-before) at the end of this page.

A few words used below: **dbt** builds tables from SQL files called **models**; **CI** (continuous integration) is the set of automatic checks a change must pass; a **schema** is a named folder of tables in one database; **Airflow** is the scheduler that runs Orbit's pipelines, and a **DAG** is one pipeline of tasks joined by arrows.

**1.** *(review: 'CI/CD for data')* `python -m orbit.pipelines.release drop-ci NAME` drops a throwaway CI schema and its siblings. What does it do with a name such as `analytics`?

- A. It drops it, because the caller asked
- B. It asks for a confirmation on the terminal
- C. It refuses: CI schemas must match `ci_` followed by letters, digits and underscores, so a mistake can never drop production's schemas
- D. It renames it to `ci_analytics` first

**Your answer:**

**2.** *(review: 'CI/CD for data')* When does `scripts/ci.sh` write the record of a pass, `data/ci/passed/<commit>.json`, which `release deploy` requires?

- A. After every run, passed or not
- B. Only when the unit tests passed, whatever else failed
- C. Only when every check passed and nothing was uncommitted: a pass on files that are not committed says nothing about the commit that will be released
- D. Only when the change touched `warehouse/`

**Your answer:**

**3.** *(review: 'CI/CD for data')* Why is the production build of dbt a DAG of its own, `warehouse`, and not a seventh task of the nightly DAG?

- A. Airflow allows at most six tasks in a DAG
- B. dbt cannot run inside the nightly DAG's pool
- C. The nightly DAG runs on another server
- D. A failed dbt test should not mark the night's load as failed, the build can be run again alone, and the two have different owners

**Your answer:**

**4.** *(review: 'Tests, contracts and snapshots in dbt')* How does dbt replace a table model that already exists in PostgreSQL?

- A. It builds the new table under a temporary name (`..._dbt_tmp`), renames the old one to `..._dbt_backup`, renames the new one to the real name, and drops the backup with `CASCADE`, which also drops whatever depended on the old table
- B. It deletes every row and inserts the new ones into the same table
- C. It updates the rows that changed and leaves the others
- D. It writes the new rows next to the old ones and keeps both

**Your answer:**

**5.** *(review: 'Tests, contracts and snapshots in dbt')* That page compared three checks with a kitchen. Which line says when each one runs?

- A. All three run before the table is built
- B. A unit test runs on made-up rows and never sees tonight's data; a contract checks the shape while the table is made; a data test sees the real rows, but only after the table exists
- C. A data test runs before the table is built; a contract after
- D. A unit test runs on the real rows of production every night

**Your answer:**

**6.** *(review: 'Tests, contracts and snapshots in dbt')* With `--store-failures`, where did dbt keep the bad rows each test found?

- A. In a file in `warehouse/target/`
- B. In tables of the schema `analytics_dbt_test__audit`, one per test, with the query to read them printed
- C. In the table that failed, marked with a flag
- D. Nowhere: the option only prints them

**Your answer:**

**7.** *(review: 'Rebuild everything or only what is new?')* Over 19 nights the incremental models drifted from the truth in different ways (missed late events, copies). What repaired every one of them?

- A. A full refresh (`--full-refresh`), which rebuilt each from zero: afterwards `EXCEPT ALL` against the full rebuild gave 0 and 0 for all eleven
- B. Running each model twice
- C. A bigger lookback window
- D. Nothing: the wrong rows stayed until the table was dropped by hand

**Your answer:**

**8.** *(review: 'Retries, alerts and limits')* What is a **runbook**, and how do Orbit's alerts lead to it?

- A. The log file of every run, which the alert attaches
- B. A list of the DAG's tasks in the order they run
- C. The page of instructions for whoever is on call, one section per kind of alert; each alert line ends with a link to its section, such as `docs/runbooks/nightly.md#orders-refused-the-file`
- D. A script that repairs the failure by itself

**Your answer:**

**9.** *(review: 'Idempotency: safe to run twice')* To replace a file atomically (all or nothing), the job writes a temporary file and renames it onto the real name. Why must the temporary file be on the same file system as the real one?

- A. Because temporary files are deleted at midnight
- B. A rename only changes a list of names, which works inside one file system; across two, `os.replace()` fails with `Invalid cross-device link`, and `shutil.move()` quietly copies and deletes, which is not atomic
- C. Because the other file system is slower
- D. It does not matter where it is

**Your answer:**

**10.** *(review: 'Grain, facts and dimensions')* A table's grain is "one item of one order". Which column may come into it, by that page's first rule of the grain ("every column must be true at the grain")?

- A. The order's total payment, copied onto every item
- B. The number of orders that day
- C. The customer's number of orders so far
- D. The item's price

**Your answer:**

**Done?** Check yourself in [Answers: quiz before](#answers-quiz-before), then come back and read the theory.

## Theory

What an incident is; the drill's two mistakes, one that the checks stop and one that they let through; the blast radius from dbt's manifest; rollback, roll forward and the tables a rollback leaves behind; write-audit-publish and blue-green deployment, measured; versioned datasets; and how to handle an incident and write the postmortem. Every number comes from a copy of the shop's database on this server: [`labs/175-a-bad-deploy-undo-wrong-data/drill.py`](../../labs/175-a-bad-deploy-undo-wrong-data/drill.py), three runs each, results in [`results.md`](../../labs/175-a-bad-deploy-undo-wrong-data/results.md).

### 1. An incident, and the clock that starts with it

An **incident** is anything that hurts the people who use the data and needs someone to act: a report with wrong numbers, a table that is late, a model that predicts nonsense. Wrong data is the worst kind for a data team, because nothing crashes: the dashboard loads, the numbers look like numbers, and people decide from them. Think of a supermarket that prints a wrong price on every label of one shelf. The till still works; the shop loses money at every sale until someone notices, and then it must find every label, take them down, and work out which customers paid the wrong price.

Three ideas describe every incident:

- **Severity:** how bad it is. Orbit's scale ([docs/incidents/README.md](../../docs/incidents/README.md)): 1 when money or customers are hurt and many people read the data, 2 when wrong data was seen by few, 3 when it was caught before anyone read it.
- **Blast radius:** everything the mistake reaches: the broken table, every table built from it, and every report, dashboard, model or person that reads them. The name comes from the area an explosion damages.
- **Time to detect** (release until someone notices) and **time to recover** (notice until the data is right again). Together they are the time people could read wrong numbers. Each part of this page shrinks one of them: tests and checks shrink the first, kept releases and swaps shrink the second.

### 2. The drill: a mistake the checks stop, and one they let through

`dim_order_profile` has one row per combination of three columns: `order_status`, `payment_types` and `paid_in_installments` (49 rows). Its key is all three together. The drill's mistake is a join on **two** of them:

```sql
join {{ ref('dim_order_profile') }} as op
    on op.order_status = o.order_status
    and op.payment_types = o.payment_types      -- paid_in_installments is missing
```

An order paid by credit card now matches two profiles (with installments and without), so its items appear twice. Written as a plain query, 112,650 items become **199,084** rows, and revenue grows from 13,591,643.70 to 24,475,345.97 reais. The ratio, read "new revenue divided by true revenue":

> 24,475,345.97 ÷ 13,591,643.70 = **1.80**

The rows grew by 199,084 ÷ 112,650 = 1.77; revenue grew a little more, because credit card orders are a little dearer than the average.

**Act 1: the mistake in the fact table.** The drill put the join into `fact_order_items.sql`, committed it on a branch of a throwaway git repository, and ran CI's dbt step (the slim build of 'CI/CD for data': only what changed, into throwaway schemas). It failed: `fact_order_items` error, its 8 tests skipped, exit status 1. The fact table's contract has a primary key on `(order_id, order_item_id)`, and the repeated items broke it while the table was being filled. Then the drill released it anyway, with `release deploy --skip-ci-check` (the emergency door that releases a commit without a record of a pass), and built production. The build failed on the same key, and **the old table stayed**: 112,650 rows before and after. 'Tests, contracts and snapshots in dbt' showed why: a constraint stops the bad table while it is inserted, before the swap. The star is well protected.

**Act 2: the same join in a new report.** Now the change is what an analyst might send for Sam's board pack: three new models in `warehouse/models/marts/reports/` ([the files](../../labs/175-a-bad-deploy-undo-wrong-data/change/models/marts/reports/)). `rpt_item_revenue` (a view: every item with its month and payment method, rebuilt from the staging tables, with the bad join), and two report tables built from it, `rpt_revenue_by_month` (month × payment method) and `rpt_revenue_by_seller_state` (seller's state × month). The change even brings tests: each report's key is unique, and revenue is never empty. And it declares two **exposures** (section 3): the board pack reads the first report, the sellers' dashboard the second.

CI's dbt step: **exit 0**, 9 nodes (3 models, 4 tests, 2 exposures). The release was built into production: exit 0, every test passed. Both reports said 24,475,345.97: **1.801 times** the fact table.

Why did every check pass?

- **The reports group their rows.** A fan-out makes more rows *before* the `group by`; after it there is still one row per month and payment method, so "the key is unique" is true. It tests the shape, not the money.
- **Counts of distinct things hide it too.** The board pack's `count(distinct order_id)` said 98,666 orders, exactly right: repeating an item does not add an order. A right number next to a wrong one makes the wrong one believable.
- **The reconciliation does not read the reports.** `star_reconciles_with_the_shop` ties the six star tables to the shop's own tables; slim CI ran only the nodes below the change, and the reconciliation is not one of them.
- **CI can only run the tests that exist.** Green means "every check someone wrote passed". The new models came with the checks their author thought of.

This is the lesson of the drill: the checks of 'CI/CD for data' work, and a new model can still walk past them. The next sections are about what to do when it happens.

### 3. The blast radius, from the manifest

Every dbt command writes `target/manifest.json`, the **manifest**: dbt's description of every node of the project (a model, a test, a snapshot), and of every arrow. Its part `child_map` lists, for each node, the nodes built from it:

```
"model.orbit_warehouse.rpt_item_revenue": ["model...rpt_revenue_by_month", "model...rpt_revenue_by_seller_state"]
"model.orbit_warehouse.rpt_revenue_by_month": ["test...unique_rpt_revenue_by_month_...", "exposure...board_pack", ...]
```

The blast radius of a broken node is everything you can reach from it by following those arrows: its children, their children, and so on. The way to walk them is a **breadth-first search** (BFS): keep a **queue** (first in, first out) of nodes still to look at, and a set of nodes already reached; take the oldest node from the queue, and add each of its children that you have not reached yet. Nearest nodes come first, and a node reached by two paths is listed once. It costs O(V + E), work that grows with the number of nodes V plus the number of arrows E, because each node and each arrow is looked at once ('A scheduler from scratch' walked the same kind of graph). You write it in the practice.

**Exposures put the readers in the graph.** dbt's docs: "Exposures make it possible to define and describe a downstream use of your dbt project, such as in a dashboard, application, or data science pipeline." An exposure has a `name`, a `type` ("one of `dashboard`, `notebook`, `analysis`, `ml`, `application`"), an `owner` ("`name` or `email` required"), the models it `depends_on`, and an optional `maturity` (`high`, `medium` or `low`). dbt never builds an exposure (it showed as `NO-OP` in our builds), but it becomes a node of the graph: `dbt ls --select rpt_item_revenue+` lists it, and the docs show `dbt run -s +exposure:...` to rebuild everything a dashboard reads. Without exposures, the manifest stops at the last table; with them, it ends at the people to tell.

The drill's blast radius of `rpt_item_revenue`, from the release's manifest: 2 models, 4 tests, and 2 exposures, `board_pack (Sam (finance))` and `sellers_dashboard (Priya (shop))`. Which models a release changed comes from the same file: dbt keeps a **checksum** (a fingerprint of the file) of every model, and comparing the release's manifest with the previous one gave the three new models. Our search agrees with dbt's own selector: for `stg_shop__orders`, `dbt ls --select stg_shop__orders+` listed 10 models (the model itself and 9 below it), 1 snapshot, 16 tests, 11 metrics and 1 semantic model, and `drill.py blast` found the same 9 + 1 + 16 + 12 (unit tests, which read made-up rows, are left out). Metrics belong in the blast radius too: 'Define a number once: the semantic layer' defines the company's numbers in the same manifest.

**Who saw it.** PostgreSQL counts every read of a table in `pg_stat_user_tables` (`seq_scan` and `idx_scan`, the full reads and the reads through an index). For a table that a release created, the counter starts at zero, so it says how many queries read the wrong rows. In the drill it said 4 and 3: the reports' own tests and the drill's checks (nobody else reads on this server). On a real warehouse, the database's query log tells who.

### 4. Rollback, roll forward, and what a rollback leaves behind

Two ways to take wrong data away:

- **Rollback:** go back to the previous release, the last version that was right. Use it when the cause is new code and the old code is still good.
- **Roll forward:** release a fix instead. Use it when going back would lose something people need (other changes in the same release, new columns that reports already read), when the cause is the data and not the code, or when the mistake had effects outside the warehouse that going back cannot undo (e-mails sent, money paid out).

**Our rollback is two steps.** The release step of 'CI/CD for data' keeps every release on disk, in `data/warehouse/releases/<commit>/`, and production builds from the link `data/warehouse/current`. `release deploy <previous commit>` switches the link: **0.029 s** (median of 3). Then `release build` rebuilds production from it: **11.49 s**, 39 nodes, every test passed. That is the **code** half of the rollback: seconds. Which release to go back to: the newest one deployed **before** the bad one **whose CI passed**. A newer release made with `--skip-ci-check` is no safe place, because nobody checked it, and an older one than needed throws away good changes. Every release folder holds a `RELEASE.json` with its commit, `deployed_at` and `ci_check` (`passed` or `skipped`), which is all the choice needs. The **data** half is the rebuild, and it grows with the warehouse: ours is small; on a warehouse whose full build takes hours, a rollback by rebuild takes hours.

**A rollback of code is not a rollback of data.** After the rollback build, the two report tables were **still there, still 1.801 times too high**. dbt builds the models of the current project; it never drops a table whose model is gone. Such leftovers are **orphans**: tables in production that the current release does not build. The dashboards kept reading them. The fix: compare the tables that exist in the production schemas with the tables the release's manifest builds, and drop the difference (`drill.py orphans`, 0.005 s for two tables). Check each one before dropping it: a table someone made by hand is an orphan too.

One more surprise: the view `rpt_item_revenue` was **gone** after the rollback build, although no step dropped it. The rollback rebuilt `dim_order_profile`, and dbt replaces a table by renaming it and dropping the old one with `CASCADE`, which drops every view that depended on it ('Tests, contracts and snapshots in dbt' saw the same with a foreign key). The views of the bad release vanished; its tables stayed. Neither is a plan.

**Verify.** The rollback build ran every data test (the reconciliation included), and `python -m orbit.pipelines.warehouse compare` found the six star tables equal to the Python build of phase 12 (6 of 6, 0.68 s). Time to recover by the machine: 0.03 + 11.49 + 0.005 + 0.68 = **12.21 s** (median of 3 runs: 12.15 to 12.31 s). In the drill, the wrong numbers were live for 11.7 s; in a real incident add the time until someone noticed, which no check of ours would have shortened.

**The fix, rolled forward.** The fixed `rpt_item_revenue` starts from the fact table, which already holds each item once with its `order_profile_key`, and joins the dimensions by their surrogate keys (one key, one match). And a new singular test, [`reports_reconcile_with_the_fact.sql`](../../labs/175-a-bad-deploy-undo-wrong-data/fix/tests/reports_reconcile_with_the_fact.sql), says that each report's total equals the fact table's. On the broken code it **failed** in CI; on the fix it passed, and both reports said 13,591,643.70. With that test, CI would have stopped the drill's release.

### 5. Write-audit-publish and blue-green deployment

A plain `dbt build` works **in place**: it replaces production's tables one at a time (each one built under a temporary name and renamed over the old one, in its own transaction) and runs each table's tests **after** that table is live. So two things can reach readers: a **mix** of new and old tables while the build runs, and a table whose test fails, which stays live.

**Write-audit-publish** (WAP) changes the order. **Write** the new version where nobody reads it. **Audit** it: run every test there. **Publish** it, only if the audit passed, in one step that readers cannot see half-done. Think of a newspaper again: the whole new edition is printed and proofread in the back room, and only then are yesterday's papers swapped for today's on every stand at once; a page with a mistake never leaves the back room.

**Blue-green deployment** is the same idea for whole environments. Martin Fowler: "you have two production environments, as identical as possible"; when the new one works, "you switch the router so that all incoming requests go to the green environment", and it "gives you a rapid way to rollback": "if anything goes wrong you switch the router back to your blue environment". For a warehouse, the two environments are two sets of schemas, and the router is their names.

**How the swap works in PostgreSQL.** dbt builds into `lab175_next`, `lab175_next_staging` and `lab175_next_intermediate` (a target whose schema is `lab175_next`); the tests run there. Then, in one transaction:

```sql
BEGIN;
ALTER SCHEMA lab175 RENAME TO lab175_prev;                    -- and the same for _staging, _intermediate
ALTER SCHEMA lab175_next RENAME TO lab175;                    -- the new version takes the name
COMMIT;
```

Renaming a schema changes one name in the **catalog** (PostgreSQL's list of what exists); no row moves, whatever the size of the tables. Other sessions see the change only at `COMMIT`, all three schemas at once. A view keeps working after the rename, because PostgreSQL stores which table a view reads by the table's internal number, not by its name. The old version stays as `lab175_prev`, ready for a way back. It is the table version of the temporary file and the rename of 'Idempotency: safe to run twice'.

**Measured, with a reader watching.** The lab copies the shop as it was on a night (the orders placed before 1, 2, 3 and 4 August 2018) into the schema `lab175_shop`, and builds it with a copy of the project into `lab175`. A reader asks two numbers from two tables every 5 ms, like a dashboard that refreshes: people in `dim_customer` and items in `fact_order_items`.

| Night, and how it was built | What the reader saw (people / items) |
|---|---|
| 2 August, plain build in place | old (89,819 / 105,401), then **a mix (90,118 / 105,401) for 0.74 s**, then new (90,118 / 105,748) |
| 3 August, write-audit-publish | old (90,118 / 105,748), then new (90,414 / 106,084): never a mix; the swap took 2.3 ms |
| 4 August loaded twice (the last day's items appended again), write-audit-publish | the build failed on the fact table's key; nothing was published; the reader kept 90,414 / 106,084, a consistent night |
| the same bad night, plain build in place | `dim_customer` was replaced (90,715 people), the fact table refused (106,084 items): **a mix that stays** until someone repairs it |

The mix lasted 0.71 to 0.79 s in three runs (about 50 answers each time); with write-audit-publish there was none in any run, and no reader got an error. A mix sounds harmless on a small star, but "customers this month" and "revenue this month" from two different nights do not add up, and a dashboard that shows both is wrong for that moment. The bad night is worse: a plain build that fails half-way leaves production half new until the next good build.

**The swap is fast, and it does not wait for readers.** 21 swaps back and forth took a median of **3.1 ms** (2.8 to 5.8 ms, three runs). Then a slow dashboard query held the live fact table for 3 s, and the two ways to replace it were timed under it:

- renaming the **schemas** (our publish): **0.002 s**, not blocked;
- renaming the **table** (what dbt does for each model): **2.53 s**, waiting for the reader to finish.

PostgreSQL's docs explain the second: "Many forms of `ALTER INDEX` and `ALTER TABLE` also acquire" an `ACCESS EXCLUSIVE` lock, and "Only an `ACCESS EXCLUSIVE` lock blocks a `SELECT`". Worse, while the rename waits, every new reader of that table queues behind it. The schema rename does not lock the tables: the slow query kept reading the old table to its end, and the next query found the new one. (A query already running when a table is swapped never sees half of each.)

**Rollback by swap.** The previous version was still there as `lab175_prev`: swapping it back took **3.5 ms** (3.4 to 3.8 ms), against **11.39 s** to rebuild. On a warehouse with a build of hours, that is the difference between seconds and a morning.

**What it costs, and why `release build` does not do it yet.**

- **Space:** two copies of every table while both versions exist. Our `analytics` held 71 MB; a warehouse of 10 TB needs 20.
- **State cannot be swapped.** A snapshot keeps history that cannot be rebuilt from the source ('Tests, contracts and snapshots in dbt'), and an incremental model adds to what is already there ('Rebuild everything or only what is new?'). Building them from zero into `_next` would lose their past. The lab left the snapshot out. A production version must copy them first, or keep them outside the swap. Warehouses with **zero-copy clones** (a copy that shares the stored data until one side changes, as in Snowflake) make this cheap; PostgreSQL has none.
- **The audit is only as good as the tests.** The drill's report mistake would have been published by write-audit-publish too: no test looked at its money. WAP protects readers from what the tests catch; the tests are still yours to write.

So write-audit-publish stays a lab for now, and the postmortem lists it as an open action item for the release step. The same pattern exists in other tools: Apache Iceberg's docs show writes on a separate `audit-branch`, a validation of that branch, and then the main branch "fast-forwarded" to it.

### 6. Versioned datasets

A **versioned dataset** is data you can name by version and go back to: "the warehouse as release 1086e12 built it", "the orders table as it was on Monday". Versions of the code alone are not enough, as section 4 showed: going back to old code does not bring old data back. The ways to keep versions of data, from what we have to what big platforms offer:

| Way | What it keeps | Going back | Here |
|---|---|---|---|
| **Kept releases** | every version of the code, never changed | switch the link, then rebuild (11.49 s) | `data/warehouse/releases/` ('CI/CD for data') |
| **Blue-green schemas** | the previous built version, whole | one swap (3.5 ms) | the lab of section 5 |
| **Immutable partitions** | one folder per day, replaced whole by a rerun | rerun the day | the lake of 'Idempotency: safe to run twice' |
| **Snapshots** | the history of rows that change | query the version valid at a time | `analytics_snapshots` ('Tests, contracts and snapshots in dbt') |
| **Time travel** | old versions of a table, for a while | read the table as it was | Delta Lake, Snowflake, BigQuery |
| **Branches and commits of data** | named versions of a whole lake | switch or merge a branch | Apache Iceberg, lakeFS |

Time travel, from the docs: Delta Lake "allows you to query an older snapshot of a Delta table", with `SELECT * FROM table_name VERSION AS OF version` or `TIMESTAMP AS OF`, and "Fixing mistakes in your data" among its uses; by default up to 30 days back. Snowflake: "The standard retention period is 1 day (24 hours)", up to 90 days on Enterprise Edition, with an `AT | BEFORE` clause in `SELECT`. BigQuery: changed or deleted data within a window that "covers the past seven days by default" (two to seven days). lakeFS brings "Git-like version control to your data lake. Branch, commit, and merge changes without copying your data." Each keeps versions for a limited time or at a storage cost, so a team chooses how far back it must be able to go.

The paper of this phase, Beauchemin's *Functional Data Engineering*, gives the reason all of these work: tasks that rebuild immutable partitions from their inputs, so that any version can be made again by running the same code on the same inputs. Our rollback is that idea: an immutable release, rebuilt.

### 7. Handling an incident, and the postmortem

The steps of a response, in order, with what the drill did at each:

1. **Detect.** An alert, a test, or a person. In the drill: comparing the reports with the fact table, which is reconciled with the shop every night. (Nothing automatic would have found it: the first action item.)
2. **Triage and tell.** How bad is it (severity), what does it reach (blast radius), and who must know. Tell the exposures' owners before they find out themselves.
3. **Mitigate.** Take the wrong data out of sight first, understand later: rollback (or a swap back), then the orphans.
4. **Verify.** The tests, the reconciliation, and the number that was wrong.
5. **Learn.** The postmortem, and the test that would have caught it.

A **postmortem** is, in the words of Google's SRE book, "a written record of an incident, its impact, the actions taken to mitigate or resolve it", with the root causes and the follow-up actions. It is **blameless**: it "must focus on identifying the contributing causes of the incident without indicting any individual or team". The reason is practical: people report and explain their mistakes honestly only when they are not punished for them, and a system that let one person's slip reach production will let the next one through. The book lists when to write one, among them "Data loss of any kind", "On-call engineer intervention (release rollback, rerouting of traffic, etc.)" and "A monitoring failure (which usually implies manual incident discovery)". The drill hit two of those three.

Orbit's template is in [docs/incidents/README.md](../../docs/incidents/README.md): summary, impact (the blast radius and who read it), timeline, root cause and contributing causes (asking "why?" until the answer is something the system can change), what went well, what went badly, where we were lucky, and action items, each with a kind (prevent, detect, recover), an owner and a status. The drill's own postmortem is [docs/incidents/2026-12-30-drill-revenue-reports-doubled.md](../../docs/incidents/2026-12-30-drill-revenue-reports-doubled.md), and the steps for the next time are in the runbook [docs/runbooks/warehouse.md](../../docs/runbooks/warehouse.md).

### Key terms

| Term | Meaning |
|---|---|
| **Incident** | Anything that hurts the people who use the data or a product and needs someone to act, such as a report with wrong numbers |
| **Severity** | How bad an incident is, on a scale; Orbit's: 1 (money or many readers), 2 (wrong data seen by few), 3 (caught before readers) |
| **Blast radius** | Everything a mistake reaches: the broken table, every table built from it, and every report, model or person that reads them |
| **Time to detect, time to recover** | From the release until someone notices; from noticing until the data is right again |
| **Exposure (dbt)** | dbt's record of a reader outside dbt (a dashboard, a notebook, an app), with an owner; never built, but a node of the graph |
| **Breadth-first search** | Walking a graph with a queue: the children of a node, then their children; nearest first, each node once |
| **Rollback** | Going back to the previous release (and rebuilding its data) |
| **Roll forward** | Taking wrong data away by releasing a fix instead of going back |
| **Orphan** | A table in production that the current release does not build; dbt never drops it, so it keeps its rows |
| **Write-audit-publish (WAP)** | Build the new version where nobody reads, test it there, and only then make it the one readers see, in one step |
| **Blue-green deployment** | Two copies, one live and one being prepared; publishing swaps them, and the old one stays for a fast way back |
| **Schema swap** | Renaming the live schemas away and the new ones onto their names, in one transaction; it changes only the catalog |
| **Versioned dataset** | Data that can be named by version and gone back to: kept schemas, snapshots, time travel, branches of data |
| **Time travel** | Reading a table as it was at an earlier moment or version, within a retention window (Delta Lake, Snowflake, BigQuery) |
| **Postmortem** | The written record of one incident: impact, timeline, causes, what was done, and the actions that will prevent the next one |
| **Blameless** | A postmortem that looks for causes in the system and never names a person as the cause |

### Common mistakes

- **Trusting green checks for a new model.** They ran the tests its author wrote. A model that reports money needs a test of its money.
- **Testing a grouped report with key tests only.** Grouping hides a fan-out: every key stays unique, every sum grows.
- **Rebuilding a link the fact table already has.** Join dimensions by their surrogate key from the fact table, never by part of a natural key.
- **Thinking the rollback is done when the build is green.** Tables of the bad release stay as orphans with their wrong rows; list them and drop them.
- **Dropping every table the manifest does not know.** A table someone made by hand is an orphan too; check before you drop.
- **Rolling back when the cause is the data.** The old code on the same bad data gives the same bad tables; fix the data, or roll forward.
- **Believing a failing data test protects readers.** In a plain build the table is already live; publish only after the audit.
- **Building in place when readers need consistent numbers.** Tables are replaced one at a time; a failed build leaves a mix that stays.
- **Swapping tables with `ALTER TABLE ... RENAME` under load.** It waits for every running reader and blocks the new ones; rename schemas.
- **Rebuilding snapshots or incremental models into the new copy from zero.** Their history is lost; copy them or keep them outside the swap.
- **Undeclared readers.** Without exposures, the blast radius ends at the tables and nobody knows whom to tell.
- **A postmortem that names a culprit.** People stop reporting, and the system that let the slip through stays as it is.

### Read more

- dbt docs, [*Exposures*](https://docs.getdbt.com/docs/build/exposures).
- PostgreSQL docs, [*Explicit Locking*](https://www.postgresql.org/docs/current/explicit-locking.html) (which statements take an `ACCESS EXCLUSIVE` lock) and [*ALTER SCHEMA*](https://www.postgresql.org/docs/current/sql-alterschema.html).
- Martin Fowler, [*BlueGreenDeployment*](https://martinfowler.com/bliki/BlueGreenDeployment.html).
- Apache Iceberg docs on [branching](https://iceberg.apache.org/docs/latest/branching/) (the audit branch); time travel in [Delta Lake](https://docs.delta.io/latest/delta-batch.html), [Snowflake](https://docs.snowflake.com/en/user-guide/data-time-travel) and [BigQuery](https://cloud.google.com/bigquery/docs/time-travel); [lakeFS](https://docs.lakefs.io/).
- Google, *Site Reliability Engineering*, chapter [*Postmortem Culture: Learning from Failure*](https://sre.google/sre-book/postmortem-culture/).
- The paper of this phase: Maxime Beauchemin, *Functional Data Engineering: a modern paradigm for batch data processing* (2018), an essay on pipelines that can always be run again: immutable inputs and code make every version of the data something you can build again.

## Practice

Everything runs in one **terminal** (the text window where you type commands), in the project folder: `cd ~/orbit`. The database container must be running; no graphics card is needed. Step 2 **rebuilds dbt's production schemas** `analytics*` of the database `orbit` five times, twice with a mistake in them, and leaves them as the release of main builds them, without the drill's report tables. It keeps its releases in a temporary folder, so `data/warehouse/` (your releases and production's manifest from 'CI/CD for data') is not touched. Step 4 creates schemas named `lab175*` and drops them at the end. Nothing changes the shop's tables in `public`. If a run is stopped half-way, undo with:

```bash
uv run python labs/175-a-bad-deploy-undo-wrong-data/drill.py cleanup
```

### 1. Read the change (1 min)

Open the three models of the drill's change in [`labs/175-a-bad-deploy-undo-wrong-data/change/models/marts/reports/`](../../labs/175-a-bad-deploy-undo-wrong-data/change/models/marts/reports/) and its YAML file `_reports.yml` (tests and two **exposures**, dbt's records of the dashboards that read a model). Find the join with two of the three columns of the key of `dim_order_profile`, and ask yourself which of the four tests in `_reports.yml` could notice it. Then compare with the fixed model and the new test in [`fix/`](../../labs/175-a-bad-deploy-undo-wrong-data/fix/).

### 2. Run the drill (2 min)

[`drill.py`](../../labs/175-a-bad-deploy-undo-wrong-data/drill.py) `timeline` plays the whole incident in about 90 seconds: it makes a throwaway git repository from today's `warehouse/`, and uses the release step of 'CI/CD for data' (`release.deploy`, the production build, `publish_state`) exactly as the DAG `warehouse` does:

```bash
uv run python labs/175-a-bad-deploy-undo-wrong-data/drill.py timeline
```

What we got (shortened):

```
=== Act 1: the mistake in fact_order_items (the contract's key is there) ===
  CI's dbt step: exit 1, {'error': 1, 'skipped': 8}, failed: ['fact_order_items']
  deployed with --skip-ci-check, production build: exit 1, ... failed: ['fact_order_items']
  analytics.fact_order_items: 112,650 rows before, 112,650 after
=== Act 2: the same join in a new report: CI passes, production doubles ===
  CI's dbt step: exit 0, 9 nodes, {'success': 3, 'no-op': 2, 'pass': 4}
=== Act 3: detect, blast radius, rollback, orphans, verify ===
    fact_order_items                  13,591,643.70   1.000 x the fact table
    rpt_revenue_by_month              24,475,345.97   1.801 x the fact table
    orders in the board pack: 98,666 (the fact table has 98,666)
  blast radius, exposures 2: board_pack (Sam (finance)), sellers_dashboard (Priya (shop))
  rollback: deploy the previous release, build
    deploy 0.026 s; build 11.62 s, exit 0, 39 nodes, {'success': 19, 'pass': 20}
  after the rollback build:
    rpt_revenue_by_month              24,475,345.97   1.801 x the fact table
  orphans (in production, unknown to the release): [('analytics', 'rpt_revenue_by_month'), ('analytics', 'rpt_revenue_by_seller_state')]
  time to recover, by the machine: deploy 0.03 + build 11.62 + orphans 0.00 + compare 0.66 = 12.31 s
=== Act 4: the test that would have caught it, then the fix ===
  broken reports + the new test, CI: exit 1, failed: ['reports_reconcile_with_the_fact']
    rpt_revenue_by_month              13,591,643.70   1.000 x the fact table
```

Read the four acts against theory parts 2 to 4. On your database the line `verify: analytics against star` is missing (the Python star of phase 12 is built only in copies), and your times will differ a little.

### 3. Fill the five gaps, against the clock (5 min)

This is the drill: you write the key lines yourself. The task is [`gym/175-a-bad-deploy-undo-wrong-data/task.py`](../../gym/175-a-bad-deploy-undo-wrong-data/task.py) with five gaps marked `# YOUR CODE`; its tests are in [`test_task.py`](../../gym/175-a-bad-deploy-undo-wrong-data/test_task.py) next to it, and need no database. Set a timer:

1. `descendants`: three lines of the **breadth-first search** over the manifest's `child_map` (the loop and the queue are there).
2. `orphans`: one line, the tables that exist but are not built.
3. `pick_rollback`: the newest release before the bad one whose CI passed (a release made with `--skip-ci-check` is no safe place to go back to).
4. `swap_sql`: the `ALTER SCHEMA ... RENAME TO ...` statements of the publish, in an order that never renames onto a name that exists.
5. `write_audit_publish`: write, audit, publish only if both succeeded, discard otherwise.

```bash
uv run pytest gym/175-a-bad-deploy-undo-wrong-data
```

**pytest** (the tool that runs tests) prints a dot for each test that passes and an `F` for each that fails. Before you write anything: `15 failed, 3 passed` (three tests happen to expect what the empty gaps return). When your lines are right: `18 passed`. One test runs your statements of gap 4 on a pretend catalog of schema names, which fails as PostgreSQL would when a rename lands on a name that exists. Then run your search on the real project's manifest (any dbt command writes it; `dbt parse` reads the files without connecting):

```bash
uv run dbt parse --project-dir warehouse --profiles-dir warehouse --quiet
uv run python gym/175-a-bad-deploy-undo-wrong-data/task.py warehouse/target/manifest.json dim_order_profile
```

`dim_order_profile` reaches 1 model (`fact_order_items`) and 9 tests, among them the reconciliation; no exposures, because main declares none yet (the first action item of the postmortem).

### 4. Load new data the safe way (1 min)

`drill.py wap` copies four nights of the shop into `lab175_shop`, builds them with a copy of the project, and lets a **reader** (a thread that asks two numbers every 5 ms, like a refreshing dashboard) watch a plain build in place, **write-audit-publish** (build into `lab175_next`, test, swap the schemas in one transaction), a bad night, a rollback by swap, and the swap under a slow reader. About 70 seconds:

```bash
uv run python labs/175-a-bad-deploy-undo-wrong-data/drill.py wap
```

```
=== Night 2018-08-02: plain dbt build, in place, a reader watching ===
      people  89,819  items  105,401   x695   for   9.35 s
      people  90,118  items  105,401   x52    for   0.74 s
      people  90,118  items  105,748   x124   for   1.83 s
=== Night 2018-08-03: write-audit-publish, a reader watching ===
  build into lab175_next: exit 0, 11.25 s; published: True; swap 3.0 ms
      people  90,118  items  105,748   x852   for  11.54 s
      people  90,414  items  106,084   x23    for   0.29 s
=== Night 2018-08-04, loaded twice (a bad night): write-audit-publish ===
  build into lab175_next: exit 1, failed: ['fact_order_items']; published: False
=== Rollback by swap: the previous version back ... ===
  (90715, 106084) -> (90118, 105748) in 3.8 ms (a rebuild took 11.39 s)
=== A slow reader (3 s) on the live fact table, and two ways to swap ===
  rename the schemas (our publish):        0.002 s
  rename the table (what dbt does per model): 2.530 s
```

`x52 for 0.74 s` is the mix: 52 answers with the new people and the old items. Write-audit-publish goes from old to new in one step.

### 5. Read the postmortem and the runbook (1 min)

Open [docs/incidents/2026-12-30-drill-revenue-reports-doubled.md](../../docs/incidents/2026-12-30-drill-revenue-reports-doubled.md), the **postmortem** (the written record of an incident) of the drill, written from the template in [docs/incidents/README.md](../../docs/incidents/README.md), and [docs/runbooks/warehouse.md](../../docs/runbooks/warehouse.md), the steps for whoever is on call when the numbers are wrong. Check one thing: every cause in the postmortem names a part of the system, none names a person.

### What you built

- [`gym/175-a-bad-deploy-undo-wrong-data/`](../../gym/175-a-bad-deploy-undo-wrong-data/): the blast radius by breadth-first search, orphans, the release to roll back to, and write-audit-publish with a schema swap (your five gaps and 18 tests)
- [`labs/175-a-bad-deploy-undo-wrong-data/drill.py`](../../labs/175-a-bad-deploy-undo-wrong-data/drill.py): `timeline`, `wap`, `blast`, `orphans`, `cleanup`; the drill's change and fix in `change/` and `fix/`; [`results.md`](../../labs/175-a-bad-deploy-undo-wrong-data/results.md)
- [`docs/incidents/`](../../docs/incidents/README.md): the postmortem template and the drill's postmortem; [`docs/runbooks/warehouse.md`](../../docs/runbooks/warehouse.md): the runbook for wrong data in the warehouse

## Quiz after

These questions are about what you did and saw. Write your answer on the **Your answer** line under each question. Answer all 10 first, and only then check them in [Answers: quiz after](#answers-quiz-after) at the end of this page.

Reminder: a **fan-out** is a join that repeats rows; the **blast radius** is everything a mistake reaches; an **exposure** is dbt's record of a reader such as a dashboard; **write-audit-publish** builds where nobody reads, tests, and publishes in one step; an **orphan** is a table in production that the current release does not build.

**1.** The join on two of the three key columns of `dim_order_profile` was put into `fact_order_items`. What did CI's dbt step do, and what did the production build do after `release deploy --skip-ci-check`?

- A. Both passed: the reconciliation does not look at keys
- B. CI failed, but the production build replaced the table with 199,084 rows
- C. CI passed; the production build failed
- D. Both failed on the primary key of the fact table's contract, and the old table stayed: 112,650 rows before and after

**Your answer:**

**2.** The same join in the new report base passed every check, while both reports showed 1.801 times the revenue. Why?

- A. CI skipped the new models
- B. The reports group their rows, so their key tests (one row per month and payment method) and not-null tests still passed; no test compared their money with anything, and the reconciliation of the star does not read them
- C. The exposures switched the tests off
- D. dbt does not run tests on new models

**Your answer:**

**3.** The board pack said 98,666 orders, exactly the fact table's number, next to 1.8 times the revenue. Why was the count right?

- A. The count came from another table
- B. The fan-out only affects months with many orders
- C. Orders are counted before the join
- D. It is a count of distinct `order_id`: repeating an item adds rows, not orders

**Your answer:**

**4.** After the rollback (deploy of the previous release, then its build), what was left in production?

- A. Nothing of the bad release: dbt drops the tables of removed models
- B. The bad release's three models, all of them still wrong
- C. The two report tables, still 1.801 times too high (orphans: dbt never drops a table whose model is gone); the view under them was gone, dropped by `CASCADE` when `dim_order_profile` was rebuilt
- D. Only the view

**Your answer:**

**5.** How did `drill.py` find the blast radius of `rpt_item_revenue`?

- A. By reading the SQL of every model and searching for the name
- B. By a breadth-first search over the manifest's `child_map` from that node: 2 models, 4 tests and 2 exposures with their owners (Sam and Priya)
- C. From PostgreSQL's list of views
- D. From the git diff of the release

**Your answer:**

**6.** On the night of 2 August, built in place with a reader asking (people in `dim_customer`, items in `fact_order_items`) every 5 ms, what did the reader see?

- A. Three different answers: the old night, then for 0.74 s new people with old items (a mix), then the new night
- B. The old night until the build ended, then the new one
- C. Errors while each table was replaced
- D. An empty fact table for a moment

**Your answer:**

**7.** The night of 4 August was loaded twice (the last day's items appended again). What happened with write-audit-publish, and with a plain build in place?

- A. Both published the doubled items
- B. Write-audit-publish published it; the plain build refused
- C. Write-audit-publish failed in `lab175_next` and published nothing, so readers kept a consistent night; the plain build replaced `dim_customer` but the fact table refused, leaving a mix that stays
- D. Both refused, and nothing changed anywhere

**Your answer:**

**8.** A slow query read the live fact table for 3 s. How long did each way of replacing the table take under it?

- A. Both waited about 2.5 s
- B. Both took 2 ms
- C. Renaming the schemas took 0.002 s; renaming the table took 2.53 s, because `ALTER TABLE` takes an `ACCESS EXCLUSIVE` lock that waits for every reader (and makes new readers wait behind it)
- D. Renaming the table took 0.002 s; renaming the schemas 2.53 s

**Your answer:**

**9.** What did a rollback by swap cost against a rollback by rebuild in the lab, and what does it need?

- A. The same time; it needs nothing
- B. It was slower, because three schemas are renamed
- C. 3.5 ms against 11.39 s, and it needs a zero-copy clone
- D. 3.5 ms against 11.39 s; it needs the previous version kept as a second copy of every table (our `analytics` held 71 MB)

**Your answer:**

**10.** Releases: `a1` (28 December, CI passed), `b2` (29 December, passed), `hotfix` (29 December at night, made with `--skip-ci-check`), `bad` (30 December), `later` (after `bad`). Which does `pick_rollback()` choose for `bad`, and why?

- A. `b2`: the newest release deployed before `bad` whose CI passed; `hotfix` is newer but nobody checked it, and `later` came after
- B. `hotfix`, because it is the newest before `bad`
- C. `a1`, because it is the oldest
- D. `later`, because it is the newest

**Your answer:**

**Done?** Check yourself in [Answers: quiz after](#answers-quiz-after).

## Interview questions

After this iteration you can answer these. Pick two, say your answer out loud in under 2 minutes, then compare with the [model answers](#answers-interview-questions) at the end of this page.

A few words appear in almost every question:

- **Deploy, release, rollback:** a release is one version of the code that production runs; to deploy is to switch production to it; a rollback goes back to the one before.
- **dbt and its manifest:** dbt builds tables from SQL files, and its manifest describes every table, test and arrow between them.
- **Write-audit-publish:** build the new data where nobody reads, test it, then publish it in one step.

**1. A deploy wrote wrong data to production. How do you roll it back?**

*Think of taking it out of sight first, the two halves (code and data), the orphans, verifying, and when to roll forward instead.*

**2. What are write-audit-publish and blue-green deployment for data?**

*Think of where the new version is built, when the tests run, the swap in one transaction, and the previous copy kept.*

**3. What are versioned datasets, and how would you get them?**

*Think of versions of the code, kept copies, snapshots, time travel and branches of data, and what each costs.*

**4. Tell me how you handle a data incident, and what goes into a postmortem.**

*Think of detect, triage and tell, mitigate, verify, learn; and blameless.*

**5. How do you find out what a bad table touched?**

*Think of the lineage graph, the manifest's child_map, exposures, and the database's statistics of reads.*

**6. Why can a change that passes every test still put wrong numbers in a report?**

*Think of tests that check shape, grouped reports, counts of distinct things, and what the reconciliation reads.*

### From the question banks

The folder [questions/](../../questions/) holds three lists of interview questions, with an estimate of how often each one is asked: **AI** (AI engineering), **DE** (data engineering) and **ML** (machine learning engineering). The number is the question's number in its list. This iteration prepares you for the questions below. Ask yourself each one. The last column says where on this page the answer is.

| Bank | Question | Where the answer is |
|---|---|---|
| DE 320 | Write-audit-publish, and blue-green deployment. | [Interview question 2](#answers-interview-questions), [Theory, part 5](#5-write-audit-publish-and-blue-green-deployment) |
| DE 330 | Rolling back a deploy that wrote wrong data. | [Interview question 1](#answers-interview-questions), [Theory, part 4](#4-rollback-roll-forward-and-what-a-rollback-leaves-behind) |
| DE 331 | Versioned datasets. | [Interview question 3](#answers-interview-questions), [Theory, part 6](#6-versioned-datasets) |
| DE 396 | Data incidents and the postmortem. | [Interview question 4](#answers-interview-questions), [Theory, parts 1 and 7](#7-handling-an-incident-and-the-postmortem) |

## Finish

1. Add a row for this iteration to the [progress table](../README.md#progress), with your two quiz scores and the date, for example:

```
| 175 | [A bad deploy: undo wrong data](phase-15-orchestration-dbt/175-a-bad-deploy-undo-wrong-data.md) | Drill | 7/10 | 9/10 | 2027-09-24 |
```

2. Add what you measured to the [scoreboard](../../docs/scoreboard.md), with your own numbers from practice steps 2 and 4 (put the next free number in the first column):

```
| N | 175 · A bad deploy: undo wrong data | A join on part of a key in new revenue reports: passed CI, reports 1.801 x revenue; rollback by release.py deploy + build, orphans dropped; write-audit-publish lab (build into _next, test, swap schemas) | Time to recover by the machine 12.21 s (deploy 0.029 s + build 11.49 s + drop orphans + compare); rollback by schema swap 3.5 ms; swap 3.1 ms (21 swaps) | Plain build in place: readers saw a mix of nights for 0.74 s, a failed night left a lasting mix; WAP: never a mix, bad night not published; under a 3 s reader: schema rename 0.002 s vs table rename 2.53 s | `uv run python labs/175-a-bad-deploy-undo-wrong-data/drill.py timeline`; `... drill.py wap` |
```

3. Update the counts in the README (how many iterations you have finished, how ready you are for each interview, how far the next milestone is):

```bash
uv run python scripts/build_roadmap.py
```

4. Save a snapshot of your work in git (the project's history) and upload it. Your filled `gym/175-*/task.py` is your own work and goes in too:

```bash
git status
git add -A
git commit -m "Iteration 175: A bad deploy: undo wrong data"
git push
```

## Answers

Open each part only after you have answered its questions.

### Answers: quiz before

**1. C.** Taught in 'CI/CD for data', model answer of interview question 6, and in `release.py`. `drop_ci_schemas()` checks the name against `^ci_[a-z0-9_]+$` before connecting, so a typo or a wrong variable can never drop `analytics`. This page drops schemas too (orphans, `lab175_next`), and the same rule holds: say exactly what may be dropped.
*Why not the others:* A: that is the danger the check exists for. B: a script in CI has nobody to ask. D: nothing is renamed.

**2. C.** Taught in 'CI/CD for data', theory part 3. A record must describe the files the commit will release. On this page the drill's own repository records a pass for each commit that passed CI's dbt step, and `release deploy` of the bad report commit was allowed for that reason: it had passed.
*Why not the others:* A: then the record would mean nothing. B: every check must pass. D: every change goes through the same script.

**3. D.** Taught in 'CI/CD for data', theory part 6. A separate DAG has its own runs, retries and alerts. It is also what this page rolls back: `release build` is exactly the task `dbt_build` of that DAG.
*Why not the others:* A: Airflow has no such limit. B: dbt needs no pool. C: both run on our one server.

**4. A.** Taught in 'Tests, contracts and snapshots in dbt', theory part 4. Each table is swapped by itself, which is why a reader can see a mix of old and new tables during a build, and why the rollback of this page dropped the bad release's view without being asked.
*Why not the others:* B: that is not how dbt's table materialization works. C: that is an incremental merge. D: that would double every row.

**5. B.** Taught in 'Tests, contracts and snapshots in dbt', theory part 1. Each check sees a different thing at a different time. This page adds a fourth moment: write-audit-publish runs the data tests after the table is built but before anyone can read it.
*Why not the others:* A: a data test needs the built table. C: the other way round. D: unit tests read made-up rows only.

**6. B.** Taught in 'Tests, contracts and snapshots in dbt', theory part 2. The bad rows are kept for the person who must repair them. In an incident they are the first evidence of the blast radius.
*Why not the others:* A: the rows are in the database. C: dbt does not change the table it tests. D: storing them is the point of the option.

**7. A.** Taught in 'Rebuild everything or only what is new?', theory part 7. Rebuilding from the source repairs whatever a table got wrong. The rollback of this page is a full rebuild from an older release for the same reason; what a rebuild cannot repair is a table no model builds any more.
*Why not the others:* B: the same mistake runs twice. C: a bigger window catches more late data but not copies. D: the full refresh repaired them.

**8. C.** Taught in 'Retries, alerts and limits', theory part 1, and `docs/runbooks/nightly.md`. A runbook lets a half-awake person act without thinking from scratch. This page adds one for wrong data in the warehouse, `docs/runbooks/warehouse.md`.
*Why not the others:* A: logs are evidence, not instructions. B: that is the DAG. D: a runbook is for a person.

**9. B.** Taught in 'Idempotency: safe to run twice', theory part 4. A rename changes names, not bytes. The schema swap of this page is the same trick inside the database: renaming schemas changes the catalog, not the rows, which is why it took 3.1 ms.
*Why not the others:* A: nothing is deleted at midnight. C: speed is not the reason. D: it matters: across file systems the rename fails or turns into a copy.

**10. D.** Taught in 'Grain, facts and dimensions', theory part 1. The price belongs to the item; the order's payment belongs to the order, and copied onto each item it is counted once per item (20.3 million instead of 16.0). The drill's report made the same kind of mistake with a join: rows that each stood for an item started to repeat.
*Why not the others:* A: that is the example of a fact at another grain. B: a count of a day is not true of one item. C: a count over many orders is not a fact of one item.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress).

Now go back up and read the [theory](#theory).

### Answers: quiz after

**1. D.** Theory part 2, practice step 2. The contract's primary key stops repeated items while the table is filled, in CI and in production alike, and dbt keeps the old table when a model fails. The star is protected even from a release that skipped CI.
*Why not the others:* A: the key failed before any test ran. B: the old table stayed. C: CI failed first.

**2. B.** Theory part 2. After `group by` there is one row per month and payment method, whatever happened before it. Tests of shape cannot see money; the new test `reports_reconcile_with_the_fact` can, and it failed on the broken code.
*Why not the others:* A: slim CI built exactly the new models and their tests. C: exposures are never built and change no test. D: their four tests ran and passed.

**3. D.** Theory part 2. Distinct counts collapse repeated rows, so they hide a fan-out. A believable number next to a wrong one is why such mistakes survive for days.
*Why not the others:* A: both came from the same rows. B: the fan-out touches every credit card order. C: the join comes first, the count after it.

**4. C.** Theory part 4. A rollback of code is not a rollback of data. The tables stay because dbt only builds what the current project has; the view went because rebuilding `dim_order_profile` dropped what depended on it.
*Why not the others:* A: dbt never drops removed models' tables. B: the view was gone. D: the tables stayed, the view went.

**5. B.** Theory part 3, practice step 3. The manifest has every arrow, and the exposures put the dashboards and their owners at the ends. It agreed with dbt's own `dbt ls --select model+`.
*Why not the others:* A: the manifest already holds the graph. C: PostgreSQL does not know the dashboards. D: the diff shows what changed, not what it reaches.

**6. A.** Theory part 5, practice step 4. dbt replaced `dim_customer` before `fact_order_items`, each in its own transaction; for 0.74 s (0.71 to 0.79 in three runs) a reader got the new people with the old items.
*Why not the others:* B: that is what write-audit-publish gave. C: no reader got an error. D: each table is swapped whole.

**7. C.** Theory part 5. Write-audit-publish discards a version that fails its audit, so readers never see it. In place, the tables built before the failure are already live.
*Why not the others:* A: the fact table's key refused the doubled items in both. B: the other way round. D: in place, `dim_customer` changed.

**8. C.** Theory part 5. PostgreSQL's docs: many forms of `ALTER TABLE` take `ACCESS EXCLUSIVE`, the only lock that blocks a `SELECT`. The schema rename locks no table, so the slow query finished on the old table and the next one read the new.
*Why not the others:* A: only the table rename waited. B: the table rename waited. D: the other way round.

**9. D.** Theory parts 5 and 6. A swap back is a rename; a rebuild runs every model again. The price is space, and state such as snapshots must be kept outside the swap.
*Why not the others:* A: 3.5 ms is not 11 s. B: renames are catalog changes. C: PostgreSQL has no zero-copy clone, and the lab needed none.

**10. A.** Practice step 3, gap 3. Roll back to a version that was checked and that existed before the mistake. A release made past CI may be the cause of the next incident.
*Why not the others:* B: it skipped CI. C: older than needed: the changes in `b2` would be lost. D: it came after the bad one.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress).

### Answers: interview questions

#### 1. A deploy wrote wrong data to production. How do you roll it back?

First take the wrong data out of sight, then understand it. I find the blast radius from the lineage: in dbt, everything below the broken model in the manifest, ending at the exposures, so I know which dashboards and owners to tell. Then I roll back in two halves. The code half: our releases are immutable copies of the dbt project kept on disk, and production builds from a link, so going back to the previous release is one switch, 0.03 s. The data half: rebuild production from that release, 11.5 s on our star and hours on a big warehouse. Then the step people forget: dbt never drops tables of models that the old release does not have. In our drill the two wrong report tables survived the rollback build, still 1.8 times too high, so I list the tables that exist but are not in the manifest and drop them after checking. I verify with the tests, the reconciliation with the source, and the number that was wrong. If production is built blue-green, the rollback is a swap back to the previous copy, 3.5 ms. I roll forward instead when the cause is the data, when other changes in the release must stay, or when effects outside the warehouse cannot be undone. Then a postmortem, and the test that would have caught it.

#### 2. What are write-audit-publish and blue-green deployment for data?

Write-audit-publish means the new data is never built where people read. Write it into a staging place, a schema `analytics_next` or an Iceberg branch. Audit it there with every test and reconciliation. Publish it only if the audit passed, in one atomic step. A plain dbt build does the opposite: it replaces tables one at a time and tests each after it is live. In our lab a reader saw a mix of two nights for 0.74 s of every build, and a bad night that failed half-way left a mix that stayed. With write-audit-publish the reader went from the old night to the new one in one step, and the bad night was never published. Blue-green is the same idea with two full copies: the live one and the next one. In PostgreSQL the publish is renaming the schemas in one transaction, 3 ms, and unlike `ALTER TABLE RENAME` it does not wait for running readers: 0.002 s against 2.5 s under a 3 s query. The old copy stays, so a rollback is a swap back. The costs: twice the space, state like snapshots and incremental tables must be kept outside the swap, and the audit only catches what the tests check.

#### 3. What are versioned datasets, and how would you get them?

Data you can name by version and return to, the warehouse as release X built it, or a table as it was on Monday. Code versions alone are not enough: rolling back code does not bring old data back. Ways, from cheap to rich. Immutable releases of the transformation code, plus idempotent rebuilds from immutable inputs, Beauchemin's functional data engineering: any version can be rebuilt. Partitions by day replaced whole, so a rerun restores a day. A kept previous copy of the published schemas, blue-green, for an instant way back. Snapshots, type 2 history, for rows that change. Table formats with time travel: Delta Lake `VERSION AS OF`, 30 days by default; Snowflake Time Travel, one day by default and up to 90 on Enterprise; BigQuery's seven-day window. Branches and commits of a whole lake with Iceberg or lakeFS. For machine learning, each training set is recorded with its version, so a model can be traced to its data. The trade-off is storage and retention: decide how far back you must be able to go, and for what.

#### 4. Tell me how you handle a data incident, and what goes into a postmortem.

Five steps. Detect: ideally an alert or a test, often a person. Triage and tell: severity, blast radius, and a message to the owners of the affected dashboards before they find out. Mitigate: take the wrong data out of sight, by rollback, swap back or roll forward, before looking for the root cause. Verify with tests and the number that was wrong. Learn: a blameless postmortem within a couple of days. Summary, impact with who read what and for how long, a timeline with time to detect and time to recover, root and contributing causes asked with "why" until they are things the system can change, what went well and badly, where we were lucky, and action items with a kind, an owner and a status. Blameless means causes are in the system, never a person, so people keep reporting. In our drill the causes were a join on part of a key, a report that re-derived what the fact table had, tests of shape and none of money, and a rollback that left orphan tables. The actions were a money test for every report, exposures for every reader, an orphan step in the runbook, and write-audit-publish for the release.

#### 5. How do you find out what a bad table touched?

Downstream through the lineage graph. dbt's manifest has a `child_map`; a breadth-first search from the broken model gives every model, snapshot and test below it, nearest first. Exposures declared for dashboards and apps, and metrics in the semantic layer, end the graph at the readers, with owners. Ours found 2 reports, 4 tests and 2 dashboards for the drill's base model, the same set as `dbt ls --select model+`. For who actually read it, PostgreSQL's `pg_stat_user_tables` counts reads per table since it was created, and the query log names the users. Upstream, a `+model` selection shows the inputs, to see whether the cause is code or source data. And in time: from the release's build until it was repaired. If readers outside dbt are not declared, the radius stops at the tables, which is why declaring exposures was our first action item.

#### 6. Why can a change that passes every test still put wrong numbers in a report?

Because CI runs the tests that exist, and they usually check shape. In our drill a report joined a dimension on two of the three columns of its key, a fan-out that made revenue 1.8 times too high. The report grouped its rows, so its unique-key test still passed. Its not-null test passed. Its count of distinct orders was exactly right, which made the wrong revenue believable. The star's reconciliation with the source never ran, because it does not read the new models. The same mistake in the fact table was stopped by the contract's primary key. The fixes: a test that ties every money report to a reconciled fact table, building reports from the fact table instead of re-deriving joins, reviewers who question any join on part of a key, and write-audit-publish so that a test that does exist stops the data before readers see it.

### Answers: practice

The five gaps of `gym/175-a-bad-deploy-undo-wrong-data/task.py`, filled:

```python
# 1. descendants (inside the loop over the children)
            seen.add(child)
            found.append(child)
            queue.append(child)


# 2. orphans
    return existing - built


# 3. pick_rollback
    bad_at = next(r["deployed_at"] for r in releases if r["release"] == bad)
    earlier = [r for r in releases if r["deployed_at"] < bad_at and r["ci_check"] == "passed"]
    if not earlier:
        return None
    return max(earlier, key=lambda r: r["deployed_at"])["release"]


# 4. swap_sql
    out = [f"ALTER SCHEMA {live}{s} RENAME TO {previous}{s}" for s in suffixes]
    out += [f"ALTER SCHEMA {staged}{s} RENAME TO {live}{s}" for s in suffixes]
    return out


# 5. write_audit_publish
    if write() and audit():
        publish()
        return True
    discard()
    return False
```

Remove the placeholder `return` lines of gaps 2 to 5. With these lines, `uv run pytest gym/175-a-bad-deploy-undo-wrong-data` says `18 passed`.

Notes:

- In 1, marking a node as seen when it is **added** to the queue, not when it is taken out, is what keeps a node reached by two paths from being queued twice. A list instead of the set `seen` gives the same answer, slower: `in` on a list looks at every item.
- In 3, ISO 8601 times of the same time zone sort as text in time order; with mixed zones, parse them with `datetime.fromisoformat` first.
- In 4, the order matters: all live schemas move out of the way before any staged one takes a name. Interleaving per suffix (live, then staged, for `""`, then for `_staging`) also never collides, but the tests accept any order that works; renaming the staged schema first fails with `schema "analytics" already exists`.
- In 5, `and` stops at the first `False`: when `write()` fails, `audit()` is never called. The function never publishes half: the publish is one transaction, in `publish()`.
- The finished versions, used by `drill.py`, are in [`labs/175-a-bad-deploy-undo-wrong-data/drill.py`](../../labs/175-a-bad-deploy-undo-wrong-data/drill.py) (`descendants`, `orphans`, `swap`, `write_audit_publish`).

<!-- nav:start -->
**Previous:** [174 · CI/CD for data](174-ci-cd-for-data.md) · **Next:** [176 · Define a number once: the semantic layer](176-define-a-number-once-the-semantic-layer.md) · [Phase 15: Pipelines on a schedule](README.md) · [Roadmap](../../ROADMAP.md)

**Next milestone:** *Your first A/B test decides which model is better.* (The first A/B test, in 36 iterations)
<!-- nav:end -->
