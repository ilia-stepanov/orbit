# 172 · Rebuild everything or only what is new?

`DE` · `Lab` · [Phase 15: Pipelines on a schedule](README.md) · 30 minutes

**Goal:** find out, with measurements, when a table should be rebuilt from zero every night and when only its new rows should be added. Take the 2.25 million visit events of the shop, let them arrive night by night the way a phone app sends them (most on time, some one, two or five nights late, a few twice), and build the same table thirteen ways with dbt: a full rebuild, four incremental strategies, two kinds of watermark, a lookback window, microbatches, summary tables, and two models tuned for a large table. Over 19 simulated nights, time every model and compare every one with the full rebuild, row by row. Then measure view against table against ephemeral, what a full refresh costs, what happens when the table is ten times larger, and decide whether the product's own tables in `warehouse/` should change.

**You will learn:** what a materialization is, and what dbt's five materializations (view, table, incremental, ephemeral, materialized view) cost to build, to read and to store; how an incremental model works inside dbt (`is_incremental()`, `{{ this }}`, the temporary table, the strategy that writes it into the table); the four strategies of dbt on PostgreSQL (append, merge, delete+insert, microbatch) and the SQL each one sends; what late-arriving data is, why a watermark on the time an event happened misses it, how a lookback window catches part of it and a watermark on arrival time catches all of it; why a summary table must recompute whole days; how to choose a lookback window and what it costs, with a formula; what a full refresh fixes and what it costs; how to check an incremental model against a full rebuild; and when incremental is not worth it.

**Words you need first:**

- **Terminal:** the text window where you type commands. All commands on this page run in the project folder, `~/orbit`.
- **PostgreSQL, schema, view, table, index:** the database that holds the shop ('Meet the data: load the shop into Postgres'). A **schema** is a named folder of tables inside one database. A **view** is a saved query that stores no rows and runs again every time it is read; a **table** stores its rows ('CTEs, subqueries and views'). An **index** is a sorted list of a column's values that finds rows without reading the whole table ('Indexes and query plans').
- **dbt, model, `ref`, `source`:** dbt is the tool that builds views and tables inside the database from SQL files, in the right order. A **model** is one `.sql` file with one SELECT; `{{ ref('x') }}` names another model and `{{ source('shop', 'orders') }}` a table dbt only reads ('dbt: SQL as code'). dbt's project of the product lives in `warehouse/`.
- **The visit events:** the table `events` made by `orbit.data.visits` ('Product metrics: active users, retention, churn'): 2,254,178 made-up visits to the shop from 1 April to 31 July 2018 (page views, baskets, checkouts and the real payments), one row per event, with `event_id`, `visitor_id`, `event_time` (the moment, stored in UTC, the world's reference clock) and more.
- **MERGE, upsert, row version:** `MERGE` compares a batch with a table and inserts new keys and updates existing ones; an **upsert** does the same with `INSERT ... ON CONFLICT`; in PostgreSQL an update writes a whole new **row version** and leaves the old one for VACUUM (the cleaner) ('Duplicates and upserts').
- **Idempotent, high-water mark:** a job is idempotent when running it twice leaves what running it once leaves ('Idempotency: safe to run twice'); a **high-water mark** is the newest value already loaded, and the next run asks only for what is newer ('Get data from an API', 'Review: a daily batch pipeline').

> **From Sam, finance:** Every night the warehouse rebuilds every table from zero, even the visits table that grows by twenty-five thousand rows a day, and a vendor told me "incremental models" would cut that work to almost nothing. Before we switch, I want to know what it really saves and what it can break: Priya says the visit numbers of a day still change for days afterwards, because phones send their events when they get a signal. Show me both with numbers, and tell me which of our tables should change.

## How to use this page

Everything for this iteration is on this one page. Work from top to bottom, and do not look at the answers before you have answered.

| Step | What you do | Time |
|---|---|---|
| [Quiz before](#quiz-before) | Answer 10 questions about earlier iterations, then check them | 5 min |
| [Theory](#theory) | Read the ideas and the measurements | 5 min |
| [Practice](#practice) | Run the lab: five nights, a full refresh, view against table, the shop | 10 min |
| [Quiz after](#quiz-after) | Answer 10 questions about what you did, then check them | 5 min |
| [Interview questions](#interview-questions) | Answer two out loud, then compare with the model answers | 5 min |
| [Finish](#finish) | Write down your scores and what you measured, and save your work | 2 min |
| [Answers](#answers) | All the answers, at the end of the page | |

## Quiz before

All 10 questions come back to what earlier iterations taught. Most are about what this page builds on: the dbt project of 'dbt: SQL as code', the cures of 'Idempotency: safe to run twice', the row versions of 'Duplicates and upserts' and the incremental copy of 'Review: a daily batch pipeline'. Others go to 'A scheduler from scratch', the rollup of 'One big table or a star?' and the accumulating snapshot of 'Kinds of fact table'. Each one is marked *review* with the iteration it comes from. Write your answer on the **Your answer** line under each question, or run `uv run python scripts/quiz.py 172` to answer by clicking. Answer all 10 first, and only then check them in [Answers: quiz before](#answers-quiz-before) at the end of this page.

A few words used below: **dbt** builds views and tables from SQL files called **models**; a **view** stores no rows and runs its query each time it is read; a **table** stores its rows.

**1.** *(review: 'dbt: SQL as code')* In Orbit's dbt project, which layers are built as views and which as tables, and why?

- A. Everything is a table, because views are slow
- B. Everything is a view, so that nothing is stored twice
- C. Staging is a table and the marts are views, because the marts are small
- D. Staging and intermediate are views (they cost 0.1 to 0.3 s each to "build", the time to save the query, and are computed when a mart reads them); the marts are tables, because people read them often

**Your answer:**

**2.** *(review: 'dbt: SQL as code')* What does `dbt compile` do?

- A. It runs the Jinja of each model (the parts in curly brackets) and writes the plain SQL into `target/compiled/`, without running anything in the database
- B. It turns the models into a Python program
- C. It builds every model, like `dbt build`, but faster
- D. It checks that the tables in the database have no duplicate rows

**Your answer:**

**3.** *(review: 'Idempotency: safe to run twice')* That page gave a cure for each place data goes (replace a day's files, upsert by key, replace the day in a table, swap a whole table). What does every one of those cures need?

- A. A **key** (what makes two rows the same thing) or a **partition** (the piece of data a run is responsible for, such as one day); without either, "the same result" has no meaning
- B. A primary key on every column
- C. A second database to compare with
- D. A run lock, so that two runs never meet

**Your answer:**

**4.** *(review: 'A scheduler from scratch')* On the night of 4 August the day's file never came, and the step `expect` failed with exit code 3. What did our scheduler do with the other steps?

- A. It stopped everything, like `nightly.sh`
- B. `orders`, `check` and `report`, which depend on `expect`, were marked `upstream_failed` and never started; `rides`, which does not depend on it, ran and succeeded
- C. It ran every step anyway, and they all failed
- D. It ran `expect` again until the file came

**Your answer:**

**5.** *(review: 'Duplicates and upserts')* Upserting every row of the batch (with no `WHERE` to skip unchanged rows) wrote the most WAL (PostgreSQL's journal of changes) of all five ways, and doubled the table's size. Why?

- A. The upsert wrote each row twice into the same table
- B. PostgreSQL logs every SELECT
- C. In PostgreSQL an update writes a whole new row version, even when the new values equal the old ones, and the old version stays until VACUUM frees its space
- D. The upsert dropped and created the table

**Your answer:**

**6.** *(review: 'One big table or a star?')* Summing the column `people` of the rollup `daily_sales` (one row per day, category and state) gave 98,853, but the shop has 95,420 different buyers. Why?

- A. The rollup had a bug in its JOIN
- B. Some buyers were deleted from the star
- C. The rollup was refreshed twice
- D. A count of different people cannot be added up across rows: a person who bought in two categories, or on two days, is counted in each row

**Your answer:**

**7.** *(review: 'Kinds of fact table')* What happens to a row of the **accumulating snapshot** (one row per order, with a date for each milestone such as approved, handed to the carrier, delivered)?

- A. It is written once and never changes
- B. A new row is added at each milestone
- C. The same row is updated each time the order reaches the next milestone, so an old order's row can change long after it was first written
- D. It is deleted when the order is delivered

**Your answer:**

**8.** *(review: 'dbt: SQL as code')* After one row of `analytics.dim_date` was broken on purpose, `dbt build --select dim_date` was run. What did it do?

- A. It rebuilt that one table from its SQL, in about half a second, and `compare` said "equal" again
- B. It repaired the one broken row with an UPDATE
- C. It rebuilt all 17 models
- D. It refused, because the table had changed

**Your answer:**

**9.** *(review: 'dbt: SQL as code')* Someone reloads the shop's tables with the loader, which drops them with `DROP TABLE ... CASCADE` before loading. What happens to dbt's project?

- A. Nothing: dbt's tables are in other schemas
- B. The staging views, which read the shop's tables, are dropped with them, so `dbt build` must run again
- C. dbt reloads the shop by itself
- D. The marts are emptied but the views stay

**Your answer:**

**10.** *(review: 'Review: a daily batch pipeline')* How did that page say to copy a big table from a production database every night?

- A. Copy the whole table every night, whatever its size
- B. Copy only the rows whose id is larger than yesterday's largest id
- C. Ask the database administrators for a file once a month
- D. Incrementally: the rows whose `updated_at` is after the high-water mark minus an overlap, deduplicated by key, with the mark moved only after the load worked; a small table can be copied whole

**Your answer:**

**Done?** Check yourself in [Answers: quiz before](#answers-quiz-before), then come back and read the theory.

## Theory

What a materialization is and what each kind costs, how an incremental model works, the experiment, what each strategy got right and wrong over 19 nights, late data and the lookback window, the full refresh, a table ten times larger, and the decision for the product. Every number comes from a copy of the shop's database on this server, with the command of the practice; times are medians, because other programs share the server.

### 1. The question: rebuild or add?

Think of a teacher who keeps the class average of every pupil. Every Friday she can add up **all** the marks of the year again from the first page of her notebook (slow, but always right), or take last Friday's totals and add **only this week's marks** (fast). The second way has two traps. A mark that a pupil hands in late, for an exam three weeks ago, is not "this week's" mark, so it may never be added. And a test that a pupil handed in twice may be counted twice.

A warehouse has the same choice every night:

- **Full rebuild:** make the whole table again from all the data. This is what `orbit.star.build` and every model of 'dbt: SQL as code' do. It is simple, it is **idempotent** by construction (the same input gives the same table), and it repairs any mistake of yesterday. It costs time in proportion to the **whole** table, and the table grows every day.
- **Incremental:** keep the table, and each night change only the part that is new. It costs time in proportion to the **new** rows. It is right only if "what is new" is found correctly, every night, forever.

dbt Labs' own advice is to start simple: "Generally start with views for your models, and only change to another materialization when you notice performance problems", and for incremental models: "don't start with incremental models", use them "when your `dbt run`s are becoming too slow". This page measures where that point is.

### 2. Materializations: what dbt makes of a model

A **materialization** is what dbt makes of a model in the database. The SELECT is the same; the materialization decides whether rows are stored, and how they are kept up to date. dbt has five; its default is `view`. Ours were measured on the same SELECT, `clean_events` (one row per event, an event that arrived twice kept once, plus the day of the event on the shop's clock), over the 2,260,940 arrivals of the lab, with a summary table on top (events and different visitors per day and type), 5 builds each:

| Materialization | What dbt runs | Build | Reading one day | Reading July (distinct visitors per day) | Space |
|---|---|---|---|---|---|
| **view** | `create view ... as <SELECT>` | **0.08 s** | 1,495 ms | 2,987 ms | 0 MB |
| **table** | `create table ... as <SELECT>`, then swap it in | 4.19 s | **101 ms** | **1,570 ms** | 339.9 MB |
| **ephemeral** | nothing: the SELECT is pasted into every model that refs it | none | cannot be read | cannot be read | 0 MB |
| **incremental** | the first time a table; afterwards only new rows (parts 3 to 7) | | like a table | like a table | like a table |
| **materialized view** | PostgreSQL's `create materialized view`, refreshed whole by `refresh materialized view` | | like a table | like a table | like a table |

And the summary table built on top of each:

| Summary built from | Build of the summary | Plus the build of what it reads |
|---|---|---|
| the view | 7.53 s | 0.08 s: total 7.61 s |
| the table | **3.13 s** | 4.19 s: total 7.32 s |
| the ephemeral model | 7.64 s | none: total 7.64 s |

What the numbers say:

- **A view moves the work to the reader.** It is almost free to build (0.08 s, the time to save a query), but every read runs the whole SELECT again: 1.49 s to count one day's events, against 0.10 s from the table, about 15 times slower. A view is right when its SELECT is light (rename and recast columns, as our staging views do) or when it is read rarely; it is also always up to date, because it reads the source at the moment of the query.
- **A table moves the work to the build.** 4.19 s once a night, 340 MB of disk, and every reader is fast. It is right for what people and dashboards read often, and for a slow step that several models read: the summary built from the table took 3.13 s instead of 7.53 s. Its data is as old as its last build.
- **An ephemeral model is a named piece of SQL, not an object.** dbt pastes its SELECT into the models that `ref` it as a CTE (a named subquery, `with __dbt__cte__events_clean_ephemeral as (...)`); we found that name in the compiled SQL of the summary. Nothing exists in the database (`to_regclass` gave NULL), so nobody can query it, and the summary built from it cost about the same as from the view (7.64 s against 7.53 s): the same work, done inside the summary's query. dbt suggests it for light steps early in the graph that one or two models use and nobody needs to query.
- **A materialized view** (dbt supports it on PostgreSQL) stores the rows like a table, but `REFRESH MATERIALIZED VIEW` runs the whole query again: on PostgreSQL it is a full rebuild with another name ('One big table or a star?' measured its refresh: 0.42 to 0.55 s for its rollup). We did not measure it here.

So "should this model be materialized?" is a trade between three things: **build time** (paid once per run), **read time** (paid by every reader, every time) and **freshness** (how old the answer may be). A model read a hundred times a day by a dashboard should be a table; a model read once a night by one other model can stay a view or be ephemeral.

### 3. How an incremental model works

An **incremental model** is a model with `materialized='incremental'`. Its SQL holds a filter that applies only when the table already exists. Here is `events_merge_by_arrival.sql` from the lab (`clean_events` is our macro, a function that writes the shared SELECT):

```sql
{{ config(
    materialized='incremental',
    incremental_strategy='merge',
    unique_key='event_id',
    indexes=[{'columns': ['event_id'], 'unique': True}]
) }}

with arrived as (
    select * from {{ source('lab172', 'events_landed') }}
    {% if is_incremental() %}
    where loaded_at > (select max(loaded_at) from {{ this }})
    {% endif %}
)

{{ clean_events('arrived') }}
```

- **`is_incremental()`** is true only when the table already exists as a table, the run was not started with `--full-refresh`, and the model is incremental. On the very first run it is false, the `where` disappears, and dbt builds the whole table from all rows, exactly like a table model.
- **`{{ this }}`** is the full name of the table the model already built. `select max(loaded_at) from {{ this }}` is the **watermark**: the newest value already in the table (the high-water mark of 'Get data from an API'). The next run takes the rows after it.
- On an incremental run dbt first runs the SELECT into a **temporary table** (`events_merge_lookback__dbt_tmp...`, visible only to dbt's connection), then the **strategy** writes the temporary table into the real table, inside one transaction.
- **`unique_key`** names the column (or columns) that make a row the same thing: here `event_id`. With it, a row that arrives again replaces the old one instead of being added twice.
- **`indexes`** asks dbt-postgres to create an index. Reading dbt's code (the materialization `incremental.sql`), indexes are created only when the table is created or fully refreshed, never on an incremental run.
- **`--full-refresh`** makes dbt drop the table and build it again from all rows. The config `full_refresh: false` forbids that for a model whose rebuild would be too costly.
- **`on_schema_change`** decides what happens when the SELECT gains or loses a column; the default, `ignore`, quietly leaves a new column out of the table.

**The four strategies on PostgreSQL** (from dbt-postgres's documentation, and the SQL we read in dbt's log):

| Strategy | What it sends | Duplicates? | Default when |
|---|---|---|---|
| **append** | `insert into t select * from tmp` | added again: append never looks at the table | no `unique_key` |
| **merge** | `merge into t using tmp on (tmp.event_id = t.event_id) when matched then update set ... when not matched then insert ...` | replaced by key | |
| **delete+insert** | `delete from t where (event_id) in (select distinct event_id from tmp); insert into t select * from tmp` | replaced by key; the key need not be unique in the table | a `unique_key` is set |
| **microbatch** | one query per batch of time (here, one day), each merged on `unique_key` | replaced by key | |

**Microbatch** (dbt 1.9 and later, supported on PostgreSQL) cuts time into batches (`batch_size='day'`) and builds each one as its own query, each one atomic and idempotent: "Each batch is independent and idempotent", says dbt's documentation. The model needs `event_time` (the column that says when a row happened), `begin` (the first day) and, on PostgreSQL, a `unique_key`, because dbt-postgres writes each batch with `merge`. The model's SQL has no filter of its own: the source declares its `event_time`, and dbt adds `event_time >= '<day>' and event_time < '<next day>'` to it for each batch. `lookback=3` means a normal run builds today's batch and the 3 before it. A failed batch can be built again alone with `dbt retry`, and old days are rebuilt with `--event-time-start` and `--event-time-end`. Its batches are counted back **from the clock** (the moment the run starts), not from the data; that matters in part 5.

### 4. The experiment: events that arrive late

**Why this table.** The shop's own tables are small and finished: the biggest, 112,650 order items, builds in about 1.2 s ('dbt: SQL as code'). The visit events are the shape that incremental models are made for, "event-style data" in dbt's words: many rows, a few thousand new ones each day, old rows that never change. The events are made up (seed 42) by `orbit.data.visits`, 2,254,178 rows; 'Product metrics: active users, retention, churn' describes what is real (the payments) and what is not.

**How the events arrive.** A phone app collects events and sends them when it has a signal; a phone in a tunnel or switched off sends them days later. The lab gives every event a night when it reaches the warehouse, a column `loaded_at`, with a fixed rule (no randomness): the last three digits of `event_id × 7919` decide how late it is, those of `event_id × 104729` whether it is sent a second time.

| How it arrives | Events | Share |
|---|---|---|
| the night after it happened | 2,118,928 | 94% |
| one night late | 90,167 | 4% |
| two nights late | 33,813 | 1.5% |
| five nights late | 11,270 | 0.5% |
| sent a second time, one night after the first | 6,762 | 0.3% |

That is **late-arriving data**: a row that reaches the warehouse after rows that happened later. Night N lands at 03:00 (shop's clock) of day N the events of day N−1, plus the late ones. Everything that arrived up to the night of 18 July (1,909,583 rows) was there before the experiment; then 19 nights, 19 July to 6 August, each with about 25,000 rows (1,300 to 1,620 of them late, 61 to 85 sent again), until the last late events of 31 July had landed.

**The thirteen models** (all in `labs/172-rebuild-everything-or-only-what-is-new/project/`):

| Model | Strategy | What each night takes |
|---|---|---|
| `events_full` | table (full rebuild) | everything: **the truth** the others are compared with |
| `events_append_by_event_time` | append | `event_time >= max(event_time)` in the table (dbt's documentation example) |
| `events_append_by_arrival` | append | `loaded_at > max(loaded_at)` in the table |
| `events_merge_lookback` | merge on `event_id`, with an index | `event_time >= max(event_time) − 3 days`: a **lookback window** |
| `events_merge_lookback_noindex` | the same without the index | the same |
| `events_delete_insert_lookback` | delete+insert on `event_id` | the same |
| `events_merge_by_arrival` | merge on `event_id` | `loaded_at > max(loaded_at)` |
| `events_merge_by_arrival_fast` | the same, tuned for a large table (part 7) | the same, with the watermark read first |
| `events_microbatch` | microbatch, one day per batch, `lookback=3` | the last 3 days and today, by the clock |
| `daily_full` | table | events and different visitors per day and type: the truth for summaries |
| `daily_delete_insert_lookback` | delete+insert on `event_date` | the newest day in the table and the 3 before it, recomputed whole |
| `daily_by_arrival` | delete+insert on `event_date` | every day from the oldest day that received a new row, recomputed whole |
| `daily_by_arrival_fast` | the same, tuned for a large table (part 7) | the same days, found first |

Every night the script lands the rows, runs the models one at a time (so that they do not slow each other down) and checks each against the truth: rows of the truth whose `event_id` is missing, `event_id`s stored twice, and wrong rows of the summaries.

**One detail about microbatch.** Its batches count back from the clock, and our data is from 2018, while the clock says 2026. So for night N the script gives the window by hand, `--event-time-start` N−3 and `--event-time-end` the load moment, which are the batches a run at that moment would build.

### 5. Nineteen nights: what each strategy cost and what it got wrong

Medians over the 19 nights of dbt's own time for each model (without dbt's start-up), and the state after the last night:

| Model | Per night | Rows written per night | Missing | Stored twice | Right? |
|---|---|---|---|---|---|
| `events_full` | 3.44 s (3.13 to 3.82) | 2,151,559 (all) | | | the truth |
| `events_append_by_event_time` | **0.26 s** | 22,413 | **23,285** | 21 | no |
| `events_append_by_arrival` | **0.27 s** | 23,862 | 0 | **1,122** | no |
| `events_merge_lookback` | 1.66 s | 93,222 | **1,928** | 0 | no |
| `events_merge_lookback_noindex` | 1.39 s | 93,222 | 1,928 | 0 | no |
| `events_delete_insert_lookback` | 0.98 s | 93,222 | 1,928 | 0 | no |
| `events_merge_by_arrival` | **0.40 s** | 23,862 | **0** | **0** | **yes** |
| `events_merge_by_arrival_fast` | **0.26 s** | 23,862 | **0** | **0** | **yes** |
| `events_microbatch` | 1.15 s | (4 batches) | **2,323** | 0 | no |
| `daily_full` | 7.27 s (6.80 to 7.70) | 460 rows | | | the truth |
| `daily_delete_insert_lookback` | 0.52 s | 20 rows (5 days) | **54 wrong rows** | | no |
| `daily_by_arrival` | 1.22 s | 24 rows (6 days) | 0 wrong | | **yes** |
| `daily_by_arrival_fast` | 0.60 s | 24 rows (6 days) | 0 wrong | | **yes** |

Each mistake has a cause you can point at:

- **Append with a watermark on `event_time`** missed every late event: 23,285 rows. An event of 20 July that lands on the night of 23 July is older than the newest event already in the table, so `event_time >= max(event_time)` never selects it, and nothing ever will. It also stored 21 events twice: `>=` selects again the events whose time equals the watermark. (With `>` instead, an event with exactly that time that lands later would be missed. Either way the watermark is the wrong one.) This is the example of dbt's documentation; it is fine only for data that never arrives late.
- **Append with a watermark on `loaded_at`** caught every late event: whatever day it happened, it arrives tonight, after the newest arrival. But the 1,122 events sent a second time during the nights were stored twice, because append never looks at what the table holds. Here `>` is right and `>=` would be wrong: all rows of one night share one `loaded_at`, so `>=` would add last night again.
- **Merge with a lookback window of 3 days** stored nothing twice (merge on `event_id` replaces a copy) and caught the events one and two nights late, because they fall inside the window. It missed the 1,928 events that arrived five nights late during the nights: they are older than the window. delete+insert gave exactly the same rows.
- **Merge with a watermark on `loaded_at`** was right on every night: nothing missing, nothing twice, at 0.40 s against 3.44 s for the full rebuild. It needs a column that records when each row arrived, written once by the loader. Its tuned copy (`_fast`, explained in part 7) gave the same rows at 0.26 s.
- **Microbatch with `lookback=3`** missed the same 1,928 rows as the other lookback models, and 395 more on the last three nights. After 31 July no new events happened; on the nights of 4 to 6 August only the five-nights-late events of 30 July to 1 August landed. The models with a lookback on `max(event_time)` count back from the newest event in the table, which stayed at 31 July, so they still caught them. Microbatch counts back from the clock: on 4 August its window was 1 to 4 August, and an event of 30 July was outside. Each kind of window has its own trap: a window counted from the data jumps forward when one row with a wrong future date arrives (everything older than "that date minus 3 days" is then skipped), and a window counted from the clock misses data that is late after a pause.
- **The summary with a lookback window** recomputed the last 5 days each night and was fast (0.52 s), but 54 of its rows were wrong after the nights: the days that received five-nights-late events were never recomputed. **The summary driven by arrivals** finds the oldest day that received any new row since the last run and recomputes that day and every day after it; it was right every night, at 1.22 s against 7.27 s (its tuned copy: 0.60 s).

**Why summaries recompute whole days.** A summary cannot add tonight's late events to yesterday's numbers: a count of different visitors cannot be added up from pieces (a visitor who came in the morning and again in a late event would be counted twice, the problem of the rollup in 'One big table or a star?'). So the incremental summaries delete every row of the affected days and compute those days again from all their events. That is also why `unique_key='event_date'` works with delete+insert and not with merge: a day has four rows (one per type of event), so the key is not unique, and delete+insert deletes all rows of each day before inserting; merge would try to update one row with several.

**Why the lookback models are slower than you might expect.** The merge with a lookback wrote about 93,000 rows each night to add about 24,000 new ones: every event of the window is merged again, even when it did not change, and in PostgreSQL every updated row is a new row version ('Duplicates and upserts'). We measured delete+insert faster than merge with the same index (0.98 s against 1.66 s), and merge without an index slightly faster than merge with one (1.39 s against 1.66 s): with 93,000 keys to look up out of 2.2 million, PostgreSQL can match them in one pass over the table, and the index adds work on every write. The models with a watermark on `loaded_at` touched only the new rows and were about 4 times faster (0.40 s against 1.66 s). The price shows in the sizes after the nights (table and indexes): the merge with a lookback 478.8 MB with 390,204 dead row versions waiting for VACUUM, delete+insert 481.4 MB with 532,992, against 390.0 MB and 1,095 for the merge by arrival and 339.9 MB for the full rebuild.

### 6. Late data: choosing a lookback window, and what it costs

A **lookback window** re-reads the last L days on every run, so that rows up to L days late are caught. Its cost and its reach both grow with L.

**What it costs.** The rows a run reads and writes are about

  rows per run ≈ (L + 1) × rows per day

Read it out loud: "the rows of a run are the days of the window plus today, times the rows of one day". Here L = 3 and a day has about 25,000 events: (3 + 1) × 25,000 = 100,000 rows; we measured a median of 93,222 (a day of events falls into one more shop day at its edges, and some days are quieter). With L = 7 the same table would rewrite about 8 × 25,000 = 200,000 rows a night, still far fewer than the 2.15 million of a full rebuild, but each night's run would take longer and write more versions.

**What it reaches.** Choose L from how late the data really is, measured on your own data. Ours: 94% on time, 98% within one night late, 99.5% within two, and the last 0.5% five nights late. A window of 3 days catches 99.5% and misses 0.5%. To catch everything, L must be at least 5, and the next delay you have not seen yet would still get through. So a lookback window comes with three companions:

1. **Count what arrives later than the window.** Each night, count the landed rows older than the window; above a threshold, a person is told.
2. **Run a full refresh now and then** (for example every weekend), or rebuild only the affected days (for microbatch, `--event-time-start` and `--event-time-end`). This catches whatever the window missed.
3. **Prefer an arrival watermark when the source has one.** A column `loaded_at`, written once by the loader when the row lands, makes "what is new" exact, however late a row is. That is not the culprit "`loaded_at = now()`" of 'Idempotency: safe to run twice': there, every run of the job wrote a new time into the data; here the time is part of the landed input and never changes when a model runs again.

**Is an incremental run idempotent?** Running the same night twice: with merge or delete+insert on a key, the second run rewrites the same rows with the same values, and the table is unchanged. With an arrival watermark and append, the second run finds nothing newer than the watermark and adds nothing. With append on `event_time >= max(event_time)`, every run adds the boundary rows again (our 21 copies). So the safe default for events is a `unique_key`.

**Late data upstream of a summary.** A late event changes not only its own row, but also every summary of its day. A model on top of an incremental table must also recompute the affected days, which is why `daily_by_arrival` keeps `last_loaded_at` per day and starts from the oldest day that received a new row.

### 7. The full refresh, a ten times larger table, and the decision

**The full refresh** (`--full-refresh`) rebuilt each incremental model from zero: 3.49 to 5.16 s for the event models, 7.32 to 7.56 s for the summaries, and **29.79 s for the microbatch model**, which builds one query per day: 128 batches from 1 April to 6 August. Afterwards every model equaled the full rebuild exactly: `EXCEPT ALL` in both directions (the rows of one table missing from the other, counting copies) gave 0 and 0 for all eleven. Before the refresh, the same check showed how each was wrong: 24,407 and 1,143 rows for the append on `event_time` (the 23,285 missing events, the 1,122 events kept with their first `loaded_at` where the truth keeps the latest, and the 21 copies), 0 and 1,122 for the append on arrival, 1,928 and 0 for the lookback models, 2,323 and 0 for microbatch, 54 and 54 for the summary with a lookback. A full refresh is the repair for everything an incremental model gets wrong, and its cost is the cost of the table model.

**A table ten times larger.** At 2.25 million rows, the full rebuild costs 3.4 s, about as much as dbt's own start-up of 3.8 s ('dbt: SQL as code'): saving 3 s a night is not worth the risks of part 5. Tables grow by **history**, not by the number of rows a night brings, so the lab made a copy with ten times the history (`--scale 10`: ten copies of the four months, each moved 122 days further back, 22.6 million rows), with the same 25,000 new rows a night, and ran 5 nights:

| Model | 2.26 M arrivals: per night (19 nights) | 22.6 M arrivals: per night (5 nights) | 22.6 M: first build | 22.6 M: full refresh |
|---|---|---|---|---|
| `events_full` (table) | 3.44 s | **39.16 s** | 42.60 s | (it is rebuilt every night) |
| `events_append_by_arrival` | 0.27 s | 2.00 s | 36.66 s | 38.87 s |
| `events_merge_lookback` | 1.66 s | 2.55 s | 50.30 s | 49.41 s |
| `events_merge_by_arrival` | 0.40 s | 2.18 s | 50.46 s | 50.62 s |
| `events_merge_by_arrival_fast` | 0.26 s | **0.30 s** | 58.88 s | 68.43 s |
| `daily_full` (table) | 7.27 s | **73.54 s** | 74.62 s | (it is rebuilt every night) |
| `daily_by_arrival` | 1.22 s | 24.65 s | 73.35 s | 69.34 s |
| `daily_by_arrival_fast` | 0.60 s | **0.64 s** | 75.30 s | 69.83 s |

(The first build and the full refresh are one run each; the nights are medians. Commands: `incremental_lab.py setup --scale 10`, then `nights --nights 5 --scale 10`, then `refresh --scale 10`; together they need about 25 GB of disk.) The checks gave the same answers as on the small copy: after 5 nights, 363 copies for the append on arrival, 585 missing for the lookback, 0 and 0 for both merges by arrival and both summaries by arrival, and after the full refresh `EXCEPT ALL` gave 0 and 0 for all six.

What the numbers say:

- **The full rebuilds grew with the history**, about ten times: 3.44 s to 39.16 s for the events, 7.27 s to 73.54 s for the summary. Every night pays for more than three years of events to add one day.
- **The tuned incremental models stayed flat**: 0.26 s to 0.30 s, and 0.60 s to 0.64 s. Their work follows the rows that arrive, not the rows already stored. Here incremental saves 39 s and 73 s a night, and the saving grows every day.
- **The plain incremental models did not stay flat**: the merge by arrival went from 0.40 s to 2.18 s, the summary by arrival from 1.22 s to 24.65 s, with the same 25,000 new rows. Two traps, both found with `EXPLAIN` (PostgreSQL's command that shows the plan it chose for a query):
  1. `where loaded_at > (select max(loaded_at) from {{ this }})`. The subquery is planned before its value is known, so PostgreSQL guessed that a third of the 22.4 million rows would match (it estimated 7,462,020) and chose to read the whole source (a "Seq Scan") instead of its index on `loaded_at`. And `max(loaded_at)` itself read every row of the 22-million-row table, which has no index on that column. The tuned model adds that index, and reads the watermark **first** with `run_query` (dbt's function that runs a query while it writes the SQL), so the filter holds a plain value, `loaded_at > '2018-07-23 06:00:00+00'`, for which the plan is an index scan.
  2. The summary asks for `min(event_time)` of the rows with `loaded_at` after the watermark. PostgreSQL walked the index on `event_time` from the oldest event, hoping to meet a new row early; the new rows are all at the end, so it passed 22,166,179 old rows before it met the first new one: **21.4 s**. Written as `with new as materialized (...)`, which makes it collect the new rows first through the index on `loaded_at`, the same answer took **7 ms**.
- **An incremental model is cheap only if every query in it finds the new rows through an index.** On 2.26 million rows reading the whole table hid inside a fraction of a second; on 22.6 million it did not. Check the plan of an incremental model on a table of the size you expect, not the size you have.
- **The first build and the full refresh cost what a table costs**, a little more for the models that create two indexes (68.43 s for the tuned merge). So the repair of part 7 is affordable on a weekend, and expensive every night.

**The decision for the product.** Nothing in `warehouse/` changes; the six tables of the star stay tables, and the lab's project stays in `labs/`. Two measurements decide it:

- **The star is small and builds fast.** Its largest table, `fact_order_items`, builds in about 1.2 s, less than dbt's start-up; the whole star in 3.2 s of model time.
- **The star's rows keep changing long after they appear.** An order's row changes when it is delivered (its status and its delivery date). Of 96,476 delivered orders, the median was delivered 10.2 days after purchase, 99% within 46.0 days, the slowest after 209.6 days, and 4,553 more than 30 days later. An incremental fact table keyed on the purchase time would need a lookback of about seven months, which means rewriting most of the table every night anyway. (The accumulating snapshot of 'Kinds of fact table' handles this with an upsert of the orders that reached a milestone since the last load; that is the arrival watermark of part 6, applied to orders.)

When the visit events (or the rides) become models of the product, they are the candidates: rows that never change after they land, a few thousand new rows a day, a history that grows forever. The design this lab supports: **merge on the event's id with a watermark on `loaded_at`**, a summary that recomputes every day that received a new row, a count of rows that land later than expected, and a full refresh at the weekend.

### Key terms

| Term | Meaning |
|---|---|
| **Materialization** | What dbt makes of a model in the database: view, table, incremental, ephemeral or materialized view |
| **View (materialization)** | A saved query; nothing stored, almost free to build, slow to read when its query is heavy, always fresh |
| **Table (materialization)** | The rows stored by `create table as`, rebuilt whole on every run; fast to read, as fresh as its last build |
| **Ephemeral model** | A model that dbt never builds; its SELECT is pasted as a CTE into the models that `ref` it, so nobody can query it |
| **Materialized view** | A query whose result the database stores; on PostgreSQL `REFRESH` computes it all again |
| **Full rebuild** | Making a whole table again from all the data on every run |
| **Incremental model** | A model that keeps its table and changes only part of it each run (`materialized='incremental'`) |
| **is_incremental()** | dbt's test that is true when the table exists, the model is incremental and `--full-refresh` was not given |
| **Watermark** | The newest value already in the table (newest `event_time` or `loaded_at`); the next run takes the rows after it |
| **Incremental strategy** | How dbt writes the new rows into the table: append, merge, delete+insert or microbatch (on PostgreSQL) |
| **unique_key** | The column or columns that make a row the same thing; with it, a row that arrives again replaces the old one |
| **Microbatch** | dbt's strategy that builds time in batches (a day, an hour) as separate queries, each atomic, counted back from the clock |
| **Full refresh** | `dbt run --full-refresh`: drop an incremental model's table and build it again from all the data |
| **Late-arriving data** | Rows that reach the warehouse after rows that happened later, such as a phone's events sent days later |
| **Lookback window** | Re-reading the last L days on every run, so that rows up to L days late are caught; costs about (L + 1) days of rows per run |
| **Arrival watermark** | A watermark on the time a row reached the warehouse (`loaded_at`), which catches late rows however late they are |

### Common mistakes

- **Starting with incremental.** It is an optimization with risks; a table that builds in seconds does not need it. Measure the full rebuild first.
- **A watermark on the time an event happened, with append.** Every late row is lost for good, quietly; our lab lost 23,285 rows in 19 nights.
- **Append without a `unique_key`** when the source can send a row twice: the copies pile up (1,122 here).
- **`>=` or `>` chosen without thinking.** On a timestamp, `>=` repeats the boundary rows and `>` can skip rows with the same time; on a load time shared by a whole night, `>=` reloads the whole last night.
- **A lookback window chosen by guess.** Measure how late your data is, count what comes later than the window, and repair it with a scheduled full refresh.
- **Adding late rows to a summary.** Counts of different things do not add up; recompute every affected day whole.
- **Merge with a key that is not unique** (`event_date` for a summary with several rows per day): use delete+insert, which deletes all rows of the key.
- **Forgetting the index** on the `unique_key` and expecting dbt to add one later: dbt-postgres creates `indexes` only when the table is created or fully refreshed.
- **Timing an incremental model only on today's table.** A filter with a subquery, or a watermark without an index, hides inside a fraction of a second at 2 million rows and costs 2 to 25 s at 22 million; read the plan with `EXPLAIN` on a table of the size you expect.
- **Believing an incremental model because it ran without errors.** Compare it with a full rebuild (counts, missing keys, copies, `EXCEPT ALL` both ways) now and then.
- **Taking microbatch's lookback for a data window.** It counts back from the clock: after a pause in the data, rows of the days before the pause fall outside.
- **Making everything a table.** A view that a mart reads once a night costs nothing to build and stores nothing; tables are for what is read often.

### Read more

- dbt docs, [*Materializations*](https://docs.getdbt.com/docs/build/materializations): view, table, incremental, ephemeral and materialized view, with their pros, cons and advice ("start with views").
- dbt docs, [*Configure incremental models*](https://docs.getdbt.com/docs/build/incremental-models): `is_incremental()`, `{{ this }}`, `unique_key`, `--full-refresh`, `on_schema_change`.
- dbt docs, [*About incremental strategy*](https://docs.getdbt.com/docs/build/incremental-strategy): append, merge, delete+insert, insert_overwrite and microbatch, and which databases support each.
- dbt docs, [*About microbatch incremental models*](https://docs.getdbt.com/docs/build/incremental-microbatch): `event_time`, `begin`, `batch_size`, `lookback`, backfills and `dbt retry`.
- dbt docs, [*Postgres configurations*](https://docs.getdbt.com/reference/resource-configs/postgres-configs): the strategies of dbt-postgres and their defaults, `indexes`, unlogged tables, materialized views.
- The paper of this phase: Maxime Beauchemin, *Functional Data Engineering: a modern paradigm for batch data processing* (2018), an essay (on Medium; search for the title) on tasks that overwrite whole partitions instead of adding rows, which is what our summaries do with whole days.

## Practice

Everything runs in one **terminal** (the text window where you type commands), in the project folder: `cd ~/orbit`. No graphics card and no network are needed; the database container must be running. The lab reads the table `events` of 'Product metrics: active users, retention, churn'; if it is missing, make it first with `uv run python -m orbit.data.visits` (about 45 s). The lab creates two schemas in the shop's database, `lab172` (the events with their arrival nights, about 0.7 GB) and `analytics_lab172` (what dbt builds, about 3.5 GB), and the folder `data/labs/172-rebuild-everything-or-only-what-is-new/` (dbt's compiled SQL and logs, and `results.json` with every number). It never changes the shop's tables, the product's schemas or `warehouse/`. To undo everything at the end:

```bash
docker exec -it orbit-postgres psql -U orbit -d orbit -c "DROP SCHEMA lab172, analytics_lab172 CASCADE;"
rm -r data/labs/172-rebuild-everything-or-only-what-is-new
```

### 1. Look at the lab's dbt project (1 min)

The lab has its own small **dbt project** (a folder with a `dbt_project.yml` and models), so that the experiments never touch the product's models. It reuses the product's connection settings, `warehouse/profiles.yml`. List its files:

```bash
find labs/172-rebuild-everything-or-only-what-is-new -type f | sort
```

Open three of them: [`project/macros/clean_events.sql`](../../labs/172-rebuild-everything-or-only-what-is-new/project/macros/clean_events.sql) (the SELECT that all models share: one row per event, the latest arrival kept), [`project/models/nightly/events_append_by_event_time.sql`](../../labs/172-rebuild-everything-or-only-what-is-new/project/models/nightly/events_append_by_event_time.sql) and [`project/models/nightly/events_merge_by_arrival.sql`](../../labs/172-rebuild-everything-or-only-what-is-new/project/models/nightly/events_merge_by_arrival.sql). They differ in two lines: the strategy in `config(...)`, and the column of the watermark in `where ... > (select max(...) from {{ this }})`.

### 2. The events and the first build (2 min)

The script [`incremental_lab.py`](../../labs/172-rebuild-everything-or-only-what-is-new/incremental_lab.py) runs everything. `setup` copies the events into `lab172`, gives each one its arrival night, lands everything up to the night of 18 July, and builds all thirteen nightly models for the first time:

```bash
uv run python labs/172-rebuild-everything-or-only-what-is-new/incremental_lab.py setup
```

What we got (shortened; it took 110 s):

```
setup: 2,260,940 arrivals in lab172.events_all (19.6 s)
  0 night(s) late          2,118,928
  1 night(s) late             90,167
  2 night(s) late             33,813
  5 night(s) late             11,270
  sent a second time           6,762
  landed up to the night of 2018-07-18: 1,909,583

first build (dbt commands 90.3 s), seconds per model:
  events_full                        3.59 s
  events_append_by_event_time        3.39 s
  ...
  events_microbatch                 26.28 s
  daily_full                         6.93 s
```

On the first build every incremental model is built whole, like a table (`is_incremental()` is false), so they all take about as long as `events_full`. The microbatch model took 26.28 s: one query per day, 109 days.

### 3. Five nights (3 min)

`nights` lands one night at a time, runs the nightly models one at a time, and checks each against the full rebuild. Each night took us about 25 s of dbt commands, so five nights take a little over two minutes:

```bash
uv run python labs/172-rebuild-everything-or-only-what-is-new/incremental_lab.py nights --nights 5
```

Watch the `missing:` numbers grow night after night. After 5 nights we had: `append_by_event_time` 7,332 missing and 6 twice; `append_by_arrival` 0 missing and 363 twice; the lookback models and microbatch 585 missing; `merge_by_arrival` 0 and 0; the summary with a lookback 18 wrong rows, the one by arrival 0. The medians at the end come out close to the table of theory part 5 (that table is the run of all 19 nights, `incremental_lab.py all`).

Now read the SQL that dbt really sent on the last night for the merge with a lookback window (merge: update the rows whose key is already in the table, insert the others): dbt's log holds every statement. (`grep -n` prints the matching lines with their numbers; `-A 6` adds the 6 lines after each.)

```bash
grep -n -A 6 'merge into ".*events_merge_lookback"' data/labs/172-rebuild-everything-or-only-what-is-new/logs/dbt.log | tail -8
```

You see `merge into ... using "events_merge_lookback__dbt_tmp..." on ((DBT_INTERNAL_SOURCE.event_id = DBT_INTERNAL_DEST.event_id)) when matched then update set ...`, and a few lines below it, `SQL status: MERGE` with the number of rows of the window (about 93,000 to add about 24,000).

### 4. The full refresh, and the proof (2 min)

`refresh` checks every incremental model against the full rebuild with `EXCEPT ALL` in both directions (the rows of one table that the other lacks, counting copies), rebuilds them all from zero with `--full-refresh`, and checks again:

```bash
uv run python labs/172-rebuild-everything-or-only-what-is-new/incremental_lab.py refresh
```

The "before" numbers depend on how many nights you ran; the "after" numbers must all be `0 / 0`, and the microbatch model's refresh is the slowest by far, because it builds one query per day.

### 5. View, table, ephemeral; and the shop (2 min)

`materializations` builds the same SELECT as a view, a table and an ephemeral model, with a summary on top of each (`--runs 3`: three builds, to keep it short), and reads the view and the table; `shop` measures how long an order keeps changing after its purchase:

```bash
uv run python labs/172-rebuild-everything-or-only-what-is-new/incremental_lab.py materializations --runs 3
uv run python labs/172-rebuild-everything-or-only-what-is-new/incremental_lab.py shop
```

What we got after all 19 nights, with 5 builds (shortened; after 5 nights the table holds fewer events, so yours will be a little smaller and faster):

```
  events_clean_view          0.08 s
  events_clean_table         4.19 s
  events_clean_ephemeral: no such object in the database (to_regclass gives NULL)
reading, median of 7 runs:
  events_clean_view / one day          1494.7 ms
  events_clean_table / one day          101.1 ms
...
daily_from_ephemeral's compiled SQL holds __dbt__cte__events_clean_ephemeral: True
shop: days from purchase to delivery (the last change of an order's row)
  delivered orders 96,476; median 10.2 days, 99% within 46.0, longest 209.6
```

Then remove what the lab built (the commands at the top of this practice): it holds about 4 GB.

### What you built

- The lab [`labs/172-rebuild-everything-or-only-what-is-new/`](../../labs/172-rebuild-everything-or-only-what-is-new/): its own dbt project (`project/`: one source, the macro `clean_events`, 13 nightly models and 6 models of materializations), the script `incremental_lab.py` (`setup`, `nights`, `refresh`, `materializations`, `shop`, `all`, `--scale`) and [`results.md`](../../labs/172-rebuild-everything-or-only-what-is-new/results.md) with every number of this page and the command that produced it
- No change to `warehouse/` or to the product: the measurement said the star should stay as it is

**For the assistant:** public names after this iteration. Lab only, nothing in `src/` or `warehouse/` changed. `labs/172-rebuild-everything-or-only-what-is-new/project/`: dbt project `orbit_lab172` (profile `orbit` of `warehouse/profiles.yml`, schema `analytics_lab172`, tags `nightly` and `materializations`), source `lab172.events_landed` (with `event_time` config), macro `clean_events(relation)`, models `events_full`, `events_append_by_event_time`, `events_append_by_arrival`, `events_merge_lookback`, `events_merge_lookback_noindex`, `events_delete_insert_lookback`, `events_merge_by_arrival`, `events_merge_by_arrival_fast`, `events_microbatch`, `daily_full`, `daily_delete_insert_lookback`, `daily_by_arrival`, `daily_by_arrival_fast`, `events_clean_{view,table,ephemeral}`, `daily_from_{view,table,ephemeral}`. Script `incremental_lab.py {all,setup,nights,refresh,materializations,shop} [--nights N] [--runs N] [--scale K]`, writing `data/labs/172-rebuild-everything-or-only-what-is-new/results.json`; schemas `lab172` (`events_all`, `events_landed`) and `analytics_lab172`.

## Quiz after

These questions are about what you built and saw. Write your answer on the **Your answer** line under each question. Answer all 10 first, and only then check them in [Answers: quiz after](#answers-quiz-after) at the end of this page.

Reminder: a **materialization** is what dbt makes of a model (view, table, incremental, ephemeral); an **incremental model** keeps its table and changes only part of it each run; a **watermark** is the newest value already in the table; a **lookback window** re-reads the last few days; **late-arriving data** reaches the warehouse after rows that happened later.

**1.** On the very first `dbt run` of an incremental model, what does it do?

- A. Nothing: an incremental model needs a table made by hand first
- B. It builds only the last day
- C. `is_incremental()` is false because the table does not exist yet, so the filter disappears and dbt builds the whole table from all rows, like a table model (3 to 5 s for each of ours)
- D. It copies the table of the full rebuild

**Your answer:**

**2.** After 19 nights, `events_append_by_event_time` missed 23,285 events. Why?

- A. The append strategy deletes old rows
- B. The source table lost them
- C. dbt skipped those nights
- D. Its watermark is the newest `event_time` in the table, and a late event happened before that, so `event_time >= max(event_time)` never selects it, on that night or any later one

**Your answer:**

**3.** On the copy with ten times the history, each night still brought about 25,000 rows, yet `events_merge_by_arrival` took 2.18 s a night instead of 0.40 s, while `events_merge_by_arrival_fast` took 0.30 s. Why?

- A. MERGE is slower on PostgreSQL than on other databases
- B. Its watermark, `select max(loaded_at) from {{ this }}`, read every row of the 22-million-row table (no index on `loaded_at`), and PostgreSQL planned the filter on the source before it knew the watermark's value; the fast version has an index on `loaded_at` and reads the watermark first with `run_query`, so its filter holds a plain value that the source's index can use
- C. The ten-times table had ten times as many new rows each night
- D. dbt runs slower when there are more models

**Your answer:**

**4.** The merge with a lookback window of 3 days missed 1,928 events. Which ones?

- A. The events sent a second time
- B. The events of the first night
- C. The events that arrived five nights late: they happened before the window of "the newest event minus 3 days"
- D. Random ones, because MERGE is not reliable

**Your answer:**

**5.** `daily_by_arrival` uses `unique_key='event_date'` with delete+insert, although each day has four rows (one per type of event). Why does that work?

- A. dbt makes the key unique by itself
- B. delete+insert deletes every row of each day that the new rows contain, then inserts the recomputed rows, so the key does not need to be unique; merge would try to update one row with several
- C. It does not work: the table has duplicates
- D. PostgreSQL ignores the key

**Your answer:**

**6.** The same SELECT built as a view took 0.08 s and as a table 4.19 s; counting one day's events took 1,495 ms from the view and 101 ms from the table. When is the view the better choice?

- A. When the SELECT is light or the model is read rarely (for example once a night by one other model): the view stores nothing and is always fresh, and nobody pays its read time often
- B. Always, because it builds 50 times faster
- C. Never: a table is always better
- D. When the table would be larger than 1 GB

**Your answer:**

**7.** What is an ephemeral model, as the lab saw it?

- A. A table that is deleted after one day
- B. A view in a temporary schema
- C. A model that dbt never builds: its SELECT is pasted as a CTE (`__dbt__cte__events_clean_ephemeral`) into the models that ref it; nothing exists in the database, and the summary built from it cost about the same as from the view (7.64 s against 7.53 s)
- D. A model that is built only when someone queries it

**Your answer:**

**8.** On the last three nights, microbatch with `lookback=3` missed 395 events that the lookback models caught. Why?

- A. Microbatch does not support late data
- B. The batches were too small
- C. Microbatch needs an index
- D. Microbatch counts its window back from the clock (the run's moment), while the lookback models count back from the newest event in the table; after 31 July no new events came, so the clock's window moved on to August and the five-nights-late events of 30 July to 1 August fell outside it

**Your answer:**

**9.** The merge with a lookback of 3 days wrote about 93,000 rows each night to add about 24,000. About how many rows would a lookback of 7 days write, with about 25,000 events a day?

- A. About 25,000
- B. About 93,000, the window does not matter
- C. About 2.2 million, the whole table
- D. About (7 + 1) × 25,000 = 200,000: the rows of a run grow with the days of the window plus today

**Your answer:**

**10.** Why does `fact_order_items` in `warehouse/` stay a table?

- A. It builds in about 1.2 s, less than dbt's own start-up, and an order's row changes until its delivery, up to 209.6 days after purchase (4,553 orders more than 30 days), so an incremental version would need a window of about seven months and rewrite most of the table anyway
- B. dbt cannot make a fact table incremental
- C. Incremental models do not work on PostgreSQL
- D. The fact table has no key

**Your answer:**

**Done?** Check yourself in [Answers: quiz after](#answers-quiz-after).

## Interview questions

After this iteration you can answer these. Pick two, say your answer out loud in under 2 minutes, then compare with the [model answers](#answers-interview-questions) at the end of this page.

A few words appear in almost every question:

- **Materialization:** what dbt makes of a model: a view (a saved query), a table (stored rows, rebuilt each run), an incremental table (only new rows each run), an ephemeral model (pasted into others as a CTE), or a materialized view.
- **Incremental model, watermark:** a table that keeps its rows and adds or changes only new ones each run; the watermark is the newest value already in it, from which the next run starts.
- **Late-arriving data, lookback window:** rows that come after rows that happened later; a lookback window re-reads the last few days to catch them.

**1. How does an incremental model handle data that arrives late?**

*Think of the two watermarks, a lookback window with a key, what it costs, what it misses, and the full refresh.*

**2. What materializations does dbt have, and how do you choose one?**

*Think of build time, read time, freshness and space; start with views.*

**3. When would you not materialize a model as a table?**

*Think of light SELECTs, models read once a night, and ephemeral models.*

**4. What is the difference between append, merge, delete+insert and microbatch?**

*Think of duplicates, keys that are not unique, and batches counted from the clock.*

**5. How do you choose a lookback window, and what do you do about rows later than it?**

*Think of measured lateness, (L + 1) days per run, a count of late rows, and a refresh.*

**6. An incremental table has drifted away from its source. How do you find out, and how do you fix it?**

*Think of a full rebuild to compare with, missing keys, copies, EXCEPT ALL, and `--full-refresh`.*

### From the question banks

The folder [questions/](../../questions/) holds three lists of interview questions, with an estimate of how often each one is asked: **AI** (AI engineering), **DE** (data engineering) and **ML** (machine learning engineering). The number is the question's number in its list. This iteration prepares you for the questions below. Ask yourself each one. The last column says where on this page the answer is.

| Bank | Question | Where the answer is |
|---|---|---|
| DE 256 | Late data in an incremental batch pipeline. | [Interview questions 1 and 5](#answers-interview-questions), [Theory, parts 5 and 6](#5-nineteen-nights-what-each-strategy-cost-and-what-it-got-wrong) |
| DE 307 | dbt materializations. | [Interview question 2](#answers-interview-questions), [Theory, part 2](#2-materializations-what-dbt-makes-of-a-model) |
| DE 308 | dbt incremental models and late data. | [Interview questions 1 and 4](#answers-interview-questions), [Theory, parts 3 and 5](#3-how-an-incremental-model-works) |
| DE 406 | To materialize or not. | [Interview question 3](#answers-interview-questions), [Theory, parts 2 and 7](#2-materializations-what-dbt-makes-of-a-model) |

## Finish

1. Add a row for this iteration to the [progress table](../README.md#progress), with your two quiz scores and the date, for example:

```
| 172 | [Rebuild everything or only what is new?](phase-15-orchestration-dbt/172-rebuild-everything-or-only-what-is-new.md) | Lab | 7/10 | 9/10 | 2027-09-21 |
```

2. Add what you measured to the [scoreboard](../../docs/scoreboard.md), with your own numbers (put the next free number in the first column):

```
| N | 172 · Rebuild everything or only what is new? | 2.26M visit-event arrivals landing night by night (4% one night late, 1.5% two, 0.5% five, 0.3% twice), 19 nights, dbt 1.12 on PostgreSQL; full rebuild vs incremental strategies, each checked against the full rebuild; then 10x the history (22.6M), 5 nights | merge on event_id with a loaded_at watermark: 0.40 s a night (0.26 s tuned), 0 missing, 0 twice; at 10x 0.30 s tuned vs 39.16 s full rebuild | full rebuild 3.44 s; append on event_time 0.26 s, 23,285 missing; append on arrival 0.27 s, 1,122 twice; merge with 3-day lookback 1.66 s, 1,928 missing; microbatch 1.15 s, 2,323 missing; summary 7.27 s full vs 1.22 s by arrival (0 wrong); at 10x untuned merge by arrival 2.18 s, summary 24.65 s (tuned 0.64 s) | `uv run python labs/172-rebuild-everything-or-only-what-is-new/incremental_lab.py all`; `... setup --scale 10`, `... nights --nights 5 --scale 10`, `... refresh --scale 10` |
```

3. Update the counts in the README (how many iterations you have finished, how ready you are for each interview, how far the next milestone is):

```bash
uv run python scripts/build_roadmap.py
```

4. Remove what the lab built (top of the practice), then save a snapshot of your work in git (the project's history) and upload it. `git status` first: nothing under `data/` may be in the list (it is in `.gitignore`):

```bash
git status
git add -A
git commit -m "Iteration 172: Rebuild everything or only what is new?"
git push
```

## Answers

Open each part only after you have answered its questions.

### Answers: quiz before

**1. D.** Taught in 'dbt: SQL as code', theory part 4. A view is a saved query: dbt "builds" it in a fraction of a second and the work happens when a mart reads it. The marts are read by people and dashboards, so they store their rows. This page measures that choice on a bigger table: 0.08 s to build the view, 4.19 s the table, and 1,495 ms against 101 ms to read one day.
*Why not the others:* A: staging as tables would store a second copy of every shop table for nothing. B: the marts would then run the whole chain of views at every read. C: it is the other way round.

**2. A.** Taught in 'dbt: SQL as code', theory part 5 and practice step 4. `dbt compile` shows the SQL that dbt would send. On this page we read what dbt actually sent, from its log: the `merge into ... using ..._dbt_tmp` of an incremental run.
*Why not the others:* B: dbt writes SQL, not Python. C: compile builds nothing. D: that is a test, a later page.

**3. A.** Taught in 'Idempotency: safe to run twice', theory part 5. Incremental models need the same two things: a `unique_key` (so a row that arrives again replaces itself) or a partition that is recomputed whole (our summaries recompute whole days).
*Why not the others:* B: a key is one column or a few, not all. C: a comparison is a check, not a cure. D: a lock stops two runs at once; it does not make one run safe to repeat.

**4. B.** Taught in 'A scheduler from scratch', theory part 7. A failed task holds back only its descendants. dbt does the same: when a model fails, the models built from it are skipped, the others run.
*Why not the others:* A: that is what `nightly.sh` did, and why Olu wanted a scheduler. C: a task whose parent failed never starts. D: trying again is a setting of 'Retries, alerts and limits', not what the scheduler did.

**5. C.** Taught in 'Duplicates and upserts', theory part 6. The merge with a lookback window on this page does exactly that: it merges about 93,000 rows each night to add about 24,000, and every matched row becomes a new row version, even when nothing changed.
*Why not the others:* A: each row was written once, as a new version. B: reads are not written to the WAL. D: the table stayed; it grew because of the old versions.

**6. D.** Taught in 'One big table or a star?', theory part 5. That is why the summaries on this page recompute whole days from all their events instead of adding tonight's late events to yesterday's count of visitors.
*Why not the others:* A: the revenue added up exactly; only the distinct counts did not. B: nobody was deleted. C: a refresh replaces the rows; it does not add to them.

**7. C.** Taught in 'Kinds of fact table', theory part 4. Rows that change long after they were written are the hard case for incremental models: the shop's orders change until delivery, up to 209.6 days after purchase, which is one reason the product's fact table stays a table.
*Why not the others:* A: that is the transaction fact table. B: one row per milestone would be a table of events. D: delivered orders stay, with all their dates.

**8. A.** Taught in 'dbt: SQL as code', practice step 5. A table model is rebuilt whole from its SELECT, the full rebuild of this page. That is also the repair for an incremental model that went wrong: `--full-refresh` rebuilds it whole.
*Why not the others:* B: dbt never patches single rows of a table model. C: `--select dim_date` picks one model. D: dbt does not check what changed in the table.

**9. B.** Taught in 'dbt: SQL as code', common mistakes. Views depend on the tables they read, and `CASCADE` drops them too ('CTEs, subqueries and views'). The view `events_clean_view` of this page's lab depends on its source in the same way.
*Why not the others:* A: the views of staging read the shop's tables, so they are dropped with them. C: dbt never loads data. D: the marts are tables and stay; the views go.

**10. D.** Taught in 'Review: a daily batch pipeline', interview answer 3. "Minus an overlap" is a lookback window, and "deduplicated by key" is the `unique_key`: the same two ideas that this page measures inside dbt.
*Why not the others:* A: that page allows it only for a small table. B: an id larger than yesterday's misses rows that changed. C: a monthly file is not a nightly copy.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress).

Now go back up and read the [theory](#theory).

### Answers: quiz after

**1. C.** Theory part 3 and practice step 2. The first build of every incremental model took about as long as the full rebuild (2.98 to 4.86 s, against 3.59 s), and microbatch longer (26.28 s, one query per day).
*Why not the others:* A: dbt creates the table itself. B: without a table there is no watermark to start from. D: each model builds from its own SELECT.

**2. D.** Theory part 5. A watermark on the time an event happened assumes events arrive in the order they happened; phones break that. The 21 copies come from `>=` repeating the boundary rows.
*Why not the others:* A: append never deletes. B: the rows are in the source, and the full rebuild has them. C: the model ran every night; its filter excluded them. (The append on `loaded_at` caught them all, but stored the 1,122 events that were sent again a second time: append never looks at the table.)

**3. B.** Theory part 7. An incremental model is cheap only if every query in it finds the new rows through an index. On 2.25 million rows, reading the whole table hid inside 0.40 s; on 22.6 million it did not.
*Why not the others:* A: the fast version runs the same MERGE in 0.30 s. C: the copy added history, not new rows: each night landed the same rows as before. D: each model's own time was measured, without dbt's start-up.

**4. C.** Theory parts 5 and 6. A window of 3 days reaches events up to about 3 days late; the five-nights-late ones are older. Microbatch, with the same window, missed the same ones and 395 more.
*Why not the others:* A: merge on `event_id` replaced every copy. B: the first night's events were caught. D: the missing rows are exactly the five-nights-late ones.

**5. B.** Theory part 5. delete+insert sends `delete from t where (event_date) in (select distinct event_date from tmp)`, then the insert; four rows per day are deleted and four new ones inserted.
*Why not the others:* A: dbt does not change keys. C: the summary was right on every night (0 wrong rows). D: the key is used in the delete.

**6. A.** Theory part 2. Build time is paid once per run, read time by every reader, every time; a view that is read once a night costs almost nothing.
*Why not the others:* B: a dashboard reading the view would wait 15 times longer at every read. C: a table costs a build and 340 MB for a model nobody may read. D: size alone does not decide it.

**7. C.** Theory part 2 and practice step 5. Ephemeral is a way to name and reuse a piece of SQL; it saves no work.
*Why not the others:* A: there is no table at all. B: there is no view; `to_regclass` gave NULL. D: nothing is ever built.

**8. D.** Theory part 5. A window counted from the clock is safe from a row with a wrong future date, but misses data that comes late after a pause; a window counted from the data is the opposite.
*Why not the others:* A: microbatch caught the one- and two-nights-late events with its lookback. B: the batch size does not change where the window starts. C: the index affects speed, not which rows are read.

**9. D.** Theory part 6: rows per run ≈ (L + 1) × rows per day. With L = 3, (3 + 1) × 25,000 = 100,000, and we measured 93,222; with L = 7, about 200,000.
*Why not the others:* A: that is one day, the arrival watermark. B: the window decides how many days are read again. C: that is the full rebuild.

**10. A.** Theory part 7, practice step 5, and 'dbt: SQL as code' for the 1.2 s. Incremental saves time in proportion to the rows not touched; when most rows can change, little is left to save.
*Why not the others:* B: any model can be incremental. C: we ran four strategies on PostgreSQL. D: its key is (`order_id`, `order_item_id`).

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress).

### Answers: interview questions

#### 1. How does an incremental model handle data that arrives late?

It depends on what "new" means in its filter. With a watermark on the time the event happened, `event_time > max(event_time)`, a late row is older than the watermark and is lost for good: in our lab, 23,285 events in 19 nights. There are three fixes. First, a **lookback window**: re-read the last L days on every run and merge them on a `unique_key`, so rows up to L days late are caught and copies replace themselves. It costs about (L + 1) days of rows per run, and it misses anything later than L (our 3-day window missed the 0.5% that came five nights late). Second, better when the source has it, a **watermark on arrival time**: `loaded_at > max(loaded_at)`, merged on the key. It catches every late row however late, and only touches new rows: 0 errors and 0.40 s a night against 3.44 s for the full rebuild; on a copy with ten times the history, 0.30 s against 39.16 s, once the watermark was read through an index. Third, summaries on top must recompute every day that received a late row, not add to it. And because no filter is perfect: count rows that land later than the window, compare with a full rebuild now and then, and schedule a full refresh or a backfill of the affected days.

#### 2. What materializations does dbt have, and how do you choose one?

Five. A **view** stores nothing and runs its SELECT at every read: free to build, always fresh, slow to read when heavy. A **table** is rebuilt whole by `create table as` on every run: fast to read, as fresh as the last build, costs disk. An **incremental** model keeps its table and writes only new rows with a strategy (append, merge, delete+insert, microbatch on PostgreSQL). An **ephemeral** model is never built: dbt pastes it as a CTE into the models that use it. A **materialized view** is stored and refreshed by the database. Choose by build time, read time, freshness and space. Our numbers on 2.26 million events: a view built in 0.08 s but took 1,495 ms to count one day; the table took 4.19 s to build and 101 ms to read, with 340 MB on disk. dbt's advice: start with views, switch to tables for what is read often or slow, and to incremental only when the table builds get too slow.

#### 3. When would you not materialize a model as a table?

When its SELECT is light, such as renaming and recasting columns of a source: a view costs nothing and is always fresh, as our staging views are. When it is read once a night by one other model, the reader's cost is paid once: a view or an ephemeral model avoids storing a copy. Ephemeral suits small steps early in the graph that one or two models use and nobody needs to query. It is not free, though: the summary built from our ephemeral model took about as long as from the view (7.64 s against 7.53 s). When freshness matters more than speed, a view shows the data of now. And when a table would be rebuilt in seconds anyway, there is no reason to go further, to incremental. Materialize as a table what dashboards and many models read, or what is slow to compute.

#### 4. What is the difference between append, merge, delete+insert and microbatch?

**Append** inserts whatever the SELECT returns and never looks at the table: cheapest, but any row that comes twice is stored twice (1,122 copies in our lab). **Merge** joins the new rows to the table on the `unique_key`, updates the matches and inserts the rest; no copies, but every matched row is rewritten. **delete+insert** deletes every row whose key is among the new ones, then inserts them all: the same result as merge, and it works when the key is not unique, for example a day of a summary with several rows; on PostgreSQL it is the default when a `unique_key` is set, and it was faster than merge in our runs (0.98 s against 1.66 s). **Microbatch** cuts time into batches, say days, builds each as its own atomic query (merged on the key on PostgreSQL), lets you retry or backfill single days, and counts its lookback back from the clock, which after a pause in the data missed 395 late rows that a window counted from the data caught.

#### 5. How do you choose a lookback window, and what do you do about rows later than it?

Measure how late the data really arrives. Ours: 94% the next night, 98% within one night late, 99.5% within two, 0.5% five nights late; a 3-day window catches 99.5%. Then weigh the cost: rows per run ≈ (L + 1) × rows per day, so 3 days rewrote about 93,000 rows a night to add 24,000, and 7 days would rewrite about 200,000. Pick the window that catches nearly everything at a cost you accept. For the rest: count every night the landed rows older than the window and alert above a threshold; run a full refresh on a schedule, or rebuild only the affected days (microbatch's `--event-time-start` and `--event-time-end`). And if the source records when each row arrived, use that as the watermark instead, and the window problem disappears.

#### 6. An incremental table has drifted away from its source. How do you find out, and how do you fix it?

Find out by comparing it with a full rebuild of the same SELECT, which is the truth: row counts, keys present in the rebuild but missing from the table, keys stored more than once, and `EXCEPT ALL` in both directions over all columns, which also finds rows whose values differ. In our lab that check gave, for example, 1,928 missing rows for the 3-day lookback and 1,122 copies for the append on arrival, and for the append on event time it also found 1,122 rows that kept an old `loaded_at`. The cause usually shows in the numbers: missing rows mean late data outside the filter, copies mean a missing or wrong `unique_key`. Fix the data with `dbt run --full-refresh --select model+` (the model and everything built from it), which made all eleven models equal again (0 and 0), and fix the cause in the filter or the key, so that it does not drift again. Schedule the comparison, so that drift is found by a check and not by a dashboard.

<!-- nav:start -->
**Previous:** [171 · dbt: SQL as code](171-dbt-sql-as-code.md) · **Next:** [173 · Tests, contracts and snapshots in dbt](173-tests-contracts-and-snapshots-in-dbt.md) · [Phase 15: Pipelines on a schedule](README.md) · [Roadmap](../../ROADMAP.md)

**Next milestone:** *Your first A/B test decides which model is better.* (The first A/B test, in 39 iterations)
<!-- nav:end -->
