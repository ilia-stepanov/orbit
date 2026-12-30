# 171 · dbt: SQL as code

`DE` · `Evolve` · [Phase 15: Pipelines on a schedule](README.md) · 30 minutes

**Goal:** move the SQL that builds the shop's star schema out of the Python strings of `orbit.star.build` and into dbt, a tool made for exactly that. Every table becomes one SQL file; files refer to each other by name; dbt reads those names, draws the graph of which table is made from which, and builds them in the right order. Then prove that dbt's six tables are the same as the Python build's, row for row (112,650 order items, the same fingerprint), measure both builds, and write down what dbt now owns and what stays in Python.

**You will learn:** what dbt is and which problem it solves; what a model, a source and `ref()` are, and how dbt gets its graph (the lineage graph) from them; the three layers of a dbt project (staging, intermediate, marts) and the schemas they go into; what Jinja is and how a macro writes SQL for you; how to see the SQL that dbt really sends; how to prove that two builds give the same tables (EXCEPT ALL in both directions and a fingerprint); why dbt is slower here from start to finish although the database does about the same work; how dbt replaces a table while people read it; and how dbt is started from Airflow.

**Words you need first:**

- **Terminal:** the text window where you type commands. All commands on this page run in the project folder, `~/orbit`.
- **uv:** the tool that installs Python and the libraries the project needs; `uv run ...` runs a command with them ('Setup and first LLM call').
- **PostgreSQL, schema, view, table:** the database that holds the shop's tables ('Meet the data: load the shop into Postgres'). A **schema** is a named folder of tables inside one database (`public` for the shop, `star` for phase 12). A **view** is a saved query that stores no rows and runs again every time it is read; a **table** stores its rows ('CTEs, subqueries and views').
- **The star schema of the shop:** one fact table in the middle, `fact_order_items` (one row per order item), with five dimension tables around it (`dim_customer`, `dim_product`, `dim_seller`, `dim_date`, `dim_order_profile`), built by [`src/orbit/star/build.py`](../../src/orbit/star/build.py) in one transaction and checked against the shop to the cent ('A star schema for the shop').
- **DAG and dependency:** a task **depends** on another when it needs that task's result first; drawn with arrows and without loops, the tasks form a **DAG** (directed acyclic graph), and any order that follows the arrows (a **topological order**) is a valid order to run them in. 'Run it every night: cron' ran the nightly steps in an order written by hand; 'A scheduler from scratch' wrote a small scheduler that works the order out from the arrows.
- **Idempotent:** running a job twice leaves the same result as running it once ('Idempotency: safe to run twice').

> **From Maya, head of data:** The star schema that Priya's team reads every Monday is built by one 600-line Python file, and only the person who wrote it dares to change it: the SQL hides inside Python strings, and the order of the steps lives in one list that nobody else understands. I am hiring two data engineers, and every one of them will know dbt. Please move the star into dbt, one SQL file per table, so that a change is reviewed like any code and the order works itself out. And prove to me that the new tables give exactly the same numbers as the old ones before anybody switches.

## How to use this page

Everything for this iteration is on this one page. Work from top to bottom, and do not look at the answers before you have answered.

| Step | What you do | Time |
|---|---|---|
| [Quiz before](#quiz-before) | Answer 10 questions about earlier iterations, then check them | 5 min |
| [Theory](#theory) | Read the ideas behind this iteration | 5 min |
| [Practice](#practice) | Build the star with dbt, look at its graph and its SQL, prove it equals the old build, time both | 10 min |
| [Quiz after](#quiz-after) | Answer 10 questions about what you did, then check them | 5 min |
| [Interview questions](#interview-questions) | Answer two out loud, then compare with the model answers | 5 min |
| [Finish](#finish) | Write down your scores and what you measured, and save your work | 2 min |
| [Answers](#answers) | All the answers, at the end of the page | |

## Quiz before

All 10 questions come back to what earlier iterations taught. Most are about what this page moves into dbt: the star of 'A star schema for the shop', its keys ('Keys'), its data dictionary ('From a business question to a schema') and the schools of 'Kimball, Inmon and Data Vault', plus the safe rebuild of 'Idempotency: safe to run twice'. Three go further back: to the nightly job of 'Run it every night: cron', the reviews of 'Code review: find the bugs' and the dictionary file of 'The schema as context'. Each one is marked *review* with the iteration it comes from. Write your answer on the **Your answer** line under each question, or run `uv run python scripts/quiz.py 171` to answer by clicking. Answer all 10 first, and only then check them in [Answers: quiz before](#answers-quiz-before) at the end of this page.

A few words used below: a **fact table** holds events with numbers to add up; a **dimension table** holds the descriptions that reports filter and group by; a **key** is a column whose value names one row; a **transaction** is a group of changes that is saved whole or not at all.

**1.** *(review: 'A star schema for the shop')* In the shop's star, 610 products have no category, and 13 products have a Portuguese category name that the translation table lacks. Where is the name that reports show for them decided?

- A. Once, in the build of `dim_product`: the English name, else the Portuguese name, else the label `unknown`, so every report that uses the star gets the same rule
- B. In each report, with its own COALESCE (the SQL function that takes the first value that is not empty)
- C. In the shop's table `products`, which the build updates
- D. Nowhere: those products are left out of the star

**Your answer:**

**2.** *(review: 'A star schema for the shop')* At its end, `orbit.star.build` compares numbers of the star with numbers of the shop's own tables (a **reconciliation**). What does it compare, and what happens when one pair differs?

- A. Only the number of tables; a difference prints a warning, and the build commits anyway
- B. The types of the columns; a difference deletes the shop's tables
- C. The time each step took; a slow step runs again
- D. The items, the revenue and the freight to the cent, the orders with items, the people, products and sellers; a difference raises an error before the commit, so the old tables stay as they were

**Your answer:**

**3.** *(review: 'Keys')* In the first build, `delivered_date_key` was NULL (empty) for the 2,454 items that were never delivered, and "revenue per month of delivery" with a plain JOIN to the calendar lost 370,748.59 reais. Why, and what did 'Keys' do about it?

- A. The calendar had no days of 2018; 'Keys' added them
- B. NULL equals nothing, so the plain JOIN dropped those rows; 'Keys' points them to a calendar row with key -2, "not yet", so the report keeps them
- C. The prices of those items were NULL; 'Keys' set them to 0
- D. The JOIN counted those items twice; 'Keys' added DISTINCT

**Your answer:**

**4.** *(review: 'Run it every night: cron')* The nightly job `pipelines/nightly.sh` runs its steps (pickup, expect, orders, rides, check, report) one after another. Who knows that `report` must wait for `orders`?

- A. Only the script, which runs the steps in the order they are written and stops at the first that fails; cron (the program that starts commands at fixed times) knows nothing but when to start one command
- B. cron, which reads the order of the steps from the crontab line
- C. PostgreSQL, which waits until the orders table is ready
- D. Nobody: the steps run at the same time, and the slowest one decides

**Your answer:**

**5.** *(review: 'Kimball, Inmon and Data Vault')* In Ralph Kimball's school, what is a **data mart**, and what holds the marts together?

- A. A copy of the source system's tables, held together by its foreign keys
- B. One huge table with every column of the company
- C. The set of tables one group of users queries (such as the sales star); the marts are built one at a time, bottom-up, and held together by conformed dimensions that several fact tables share
- D. A store of raw files, held together by the names of their folders

**Your answer:**

**6.** *(review: 'From a business question to a schema')* Why did that page keep the model's **data dictionary** (the meaning of every table and column) inside the database, written with `COMMENT ON`, and not in a separate document?

- A. PostgreSQL refuses tables without comments
- B. A document cannot hold a table of columns
- C. Comments make queries faster
- D. A separate document drifts away from the tables within months; inside the database, the descriptions live next to the tables, and `orbit.star.review --dictionary` reads them back from the catalog

**Your answer:**

**7.** *(review: 'Idempotency: safe to run twice')* That page gave a cure for each place data can go. Which cure did it give for **a whole small table** that is rebuilt every time?

- A. An upsert by key, row by row
- B. Append the new rows and delete the duplicates later
- C. Delete all rows, then insert the new ones, in two separate transactions
- D. Load a new table, then swap the names in one transaction: the table version of "temporary file, then rename"

**Your answer:**

**8.** *(review: 'Code review: find the bugs')* What are a **pull request** and its **diff**?

- A. A request to a database for rows, and the rows it returned
- B. A request to pull your change into the main version of the project, and the lines removed and added, side by side, which the reviewer reads
- C. A test that pulls data from production, and its differences from yesterday
- D. A ticket from a colleague, and its due date

**Your answer:**

**9.** *(review: 'A star schema for the shop')* In `fact_order_items`, `order_id` is a column with no table of its own. What did that page call it, and why has it no table?

- A. A junk dimension, because it holds the leftovers of the order
- B. A surrogate key, because the build made the number up
- C. A degenerate dimension: everything else about the order (customer, dates, status, payment) went into other dimensions, so a table `dim_order` would hold only the id
- D. A role-playing dimension, because it plays three roles

**Your answer:**

**10.** *(review: 'The schema as context')* The SQL assistant's data dictionary is a file in the code, `data_dictionary.toml`, with a command `check`. What does keeping it that way give?

- A. The model answers faster
- B. Nothing: a file is the same as a page in a wiki
- C. A change to it can be reviewed like a change to code, and `check` compares it with the database (every table and column it names exists, every value list matches the data), so it cannot drift away unseen
- D. The descriptions are encrypted

**Your answer:**

**Done?** Check yourself in [Answers: quiz before](#answers-quiz-before), then come back and read the theory.

## Theory

Why SQL inside Python strings becomes a problem, what dbt does about it, how dbt finds the order of the tables, the layers and the schemas of our project, how Jinja and macros write SQL, the proof that nothing changed, the times, and what the product looks like after this page. Every number comes from a copy of the shop's database on this server, with the commands of the practice.

### 1. The problem: SQL that hides inside Python

[`src/orbit/star/build.py`](../../src/orbit/star/build.py) builds the star with twelve steps. Each step is a Python string of SQL (or, for the holidays, a Python function), and the order of the steps is one tuple, `STEPS`, written by hand. It works, and it was the right first version. Its costs show up when more people touch it:

- **The order lives in one person's head.** `dim_order_profile` must be built before `fact_order_items`, because the fact table looks up its keys there. Nothing in the code says so except the position in the tuple. Move one line, and the build fails, or worse, reads an old table.
- **SQL in a string gets no help.** No editor colors it, no formatter tidies it, and a reviewer reads `"""` blocks inside Python. The SQL is the heart of the work and gets the worst tools.
- **All or nothing.** To rebuild one table, you run all twelve steps.
- **Nobody sees the map.** "Which tables use `stg_orders`?" is answered by reading the whole file.

Think of a recipe book in which every recipe says "now take the sauce" without saying which recipe makes the sauce: the cook who wrote it knows; a new cook burns the kitchen. A better book says, inside each recipe, "take the sauce of page 12". Then anyone can work out the order of cooking.

### 2. What dbt is

**dbt** (from "data build tool") is a program that turns a folder of SQL files into tables and views inside your database, in the right order. It is open source under the Apache 2.0 license and made by the company dbt Labs. It does not move data and does not compute anything itself: it **writes SQL and sends it to the database**, which does all the work. That is the "T" of **ELT** (extract, load, transform): the data is first copied into the warehouse as it is (extract and load; for us, the shop's nine tables), and then **transformed** there, with SQL, into tables shaped for questions. (In the older ETL, the transforming happens in a separate program before the load.)

The unit of dbt is the **model**: one `.sql` file that holds **one SELECT**. The file's name is the name of the table or view it becomes. dbt wraps the SELECT in the statement that makes the object: for a view, roughly `CREATE VIEW analytics.dim_seller AS <your SELECT>`; for a table, `CREATE TABLE ... AS <your SELECT>`. You never write CREATE, DROP or INSERT. Our `dim_seller` is, in full:

```sql
select
    seller_id,
    zip_code_prefix,
    city,
    state
from {{ ref('stg_shop__sellers') }}
```

The part in double curly brackets is the only thing that is not plain SQL; it is explained in part 3.

Which versions we use. **dbt Core 1.12.8**, the Python program, with the **adapter** (the plug-in that knows one database's dialect and how to connect to it) **dbt-postgres 1.11.0**. The lead already ran `uv add apache-airflow dbt-core dbt-postgres`, so `uv run dbt ...` works. When it starts, dbt 1.12 prints a line saying that "dbt v2 is available": dbt Labs has rewritten the engine in Rust, and v2 is what new installations get by default. Its list of supported databases does not include PostgreSQL today, and dbt Labs says v1 "remains fully supported", so the course stays on v1. The models are the same SQL either way.

Two more files make a project: **`dbt_project.yml`** (the project's name and settings, for example which folders become views and which become tables) and **`profiles.yml`** (how to connect: host, port, user, password, database, and the schema to build into). Ours is in the repo, in [`warehouse/`](../../warehouse/), and holds no secret: every value comes from an environment variable (a named setting of the shell), such as `{{ env_var('POSTGRES_DB', 'orbit') }}`, "the value of POSTGRES_DB, or `orbit` when it is not set". dbt 1.12 reads the project's git-ignored `.env` file from the folder you run it in, the same file `shop_db.connect()` reads, and a variable already set in the shell wins over it. So `POSTGRES_DB=orbit_copy uv run dbt build ...` builds into a copy, and without it dbt uses the `orbit` of `.env`. (We switched off dbt's anonymous usage statistics in `dbt_project.yml`, so nothing is sent to dbt Labs.)

The commands used on this page: `dbt build` (build every model in order; later pages add tests to the same command), `dbt ls` (list what a selection picks), `dbt compile` (write the final SQL without running it), `dbt parse` (read the project and check it, without the database) and `dbt docs generate` / `dbt docs serve` (a website of the project).

### 3. `source` and `ref`: the graph comes from the SQL itself

Two functions replace every table name you would write by hand:

- **`{{ source('shop', 'orders') }}`** names a table that dbt reads but never builds, a **source**. Our sources are the shop's tables in the schema `public`, declared once in [`_shop__sources.yml`](../../warehouse/models/staging/_shop__sources.yml). dbt replaces the call with `"orbit"."public"."orders"`.
- **`{{ ref('int_orders_enriched') }}`** names another **model**. dbt replaces it with the full name of the object it builds, here `"orbit"."analytics_intermediate"."int_orders_enriched"`, and, the important part, **records an arrow**: this model needs that one first.

From those calls alone dbt draws the **DAG** of the project: models and sources as points, one arrow per `ref` or `source`, no loops allowed. Then it builds in a **topological order** (any order in which every model comes after all the models it reads), exactly what our hand-written tuple did, but worked out from the code instead of remembered. A loop (`a` reads `b`, `b` reads `a`) is refused before anything runs. The same picture, read by people, is called the **lineage graph**: for every table, where its data comes from and where it goes. Ours has 7 sources and 17 models; here are its arrows, model by model (practice step 3 draws it in a browser):

| Model | Made from (its `ref` and `source` calls) |
|---|---|
| `stg_shop__orders`, `stg_shop__customers`, ... (7 staging views) | one shop table each: `source('shop', 'orders')`, ... |
| `int_payments_rolled_up_to_orders` | `stg_shop__order_payments` |
| `int_orders_enriched` | `stg_shop__orders`, `stg_shop__customers`, `int_payments_rolled_up_to_orders` |
| `int_customers_latest_address` | `int_orders_enriched` |
| `int_special_days` | `int_orders_enriched` (for the years of the calendar) |
| `dim_customer` | `int_customers_latest_address` |
| `dim_product` | `stg_shop__products`, `stg_shop__category_translation` |
| `dim_seller` | `stg_shop__sellers` |
| `dim_date` | `int_orders_enriched`, `int_special_days` |
| `dim_order_profile` | `int_orders_enriched` |
| `fact_order_items` | `stg_shop__order_items`, `int_orders_enriched`, `dim_order_profile` |

The longest chain of arrows, the one that decides when the build can finish:

```
shop.order_payments → stg_shop__order_payments → int_payments_rolled_up_to_orders
                    → int_orders_enriched → dim_order_profile → fact_order_items
```

**Selecting part of the graph.** Because dbt knows the arrows, it can build a piece: `--select dim_date` builds one model, `--select +fact_order_items` that model and everything it is made from (the `+` in front means "and its ancestors"), `--select int_orders_enriched+` that model and everything made from it ("and its descendants"). `dbt ls --select +fact_order_items` lists 8 models and 4 sources (practice step 3). When a source changes, `source_name+` tells you which tables to rebuild; when a mart is wrong, `+mart` tells you where to look.

**Building at the same time.** `threads: 4` in `profiles.yml` lets dbt build up to four models at once when none waits for another: the seven staging views start four at a time. It saved little here: dbt's own time for the 17 models was 3.20 s with 4 threads and 3.34 s with 1 (medians of 7 runs), because the slowest model, the fact table (1.2 s), must wait for `dim_order_profile`, which waits for `int_orders_enriched`. The longest chain of arrows, not the number of threads, sets the time.

**What `ref` gives you besides order.** The schema is not written in any model. The same files build into `analytics` on your laptop, into a throwaway copy for a check, or into production, depending only on the profile: 'CI/CD for data' uses that to build a change in a copy before it reaches real tables.

### 4. Three layers: staging, intermediate, marts

dbt Labs' guide to structuring a project (Read more) puts models into three folders, and we follow it:

| Layer | What it does | Naming | Ours | Built as |
|---|---|---|---|---|
| **Staging** | One model per source table: pick the columns, give them clear names, fix types. The only layer that calls `source()`. | `stg_<source>__<entity>` (two underscores between the source and the thing) | 7: `stg_shop__orders`, `stg_shop__customers`, ... | views, in `analytics_staging` |
| **Intermediate** | In-between steps that several marts share, or that make a mart readable. Not for people to query. | `int_<entity>_<verb>` | 4: `int_orders_enriched`, `int_payments_rolled_up_to_orders`, `int_customers_latest_address`, `int_special_days` | views, in `analytics_intermediate` |
| **Marts** | The finished tables that reports and people read: here, the star. | named for what they hold | 6: `fact_order_items` and the five dimensions, with the names of `build.py` | tables, in `analytics` |

Why staging first? It is the single door to each source. If Olist renamed `customer_city`, one staging file changes, and nothing downstream notices. Our staging also gives the marts their short names: `stg_shop__customers` turns `customer_city` into `city`, `stg_shop__products` turns `product_photos_qty` into `photos`. The **mart** is the word of 'Kimball, Inmon and Data Vault': the set of tables one group of users queries.

How `build.py`'s steps map onto the models:

| `build.py` step | dbt model |
|---|---|
| (read `orders`, `customers`, ... directly) | the seven `stg_shop__*` views |
| the CTE `payments` inside `stg_orders` | `int_payments_rolled_up_to_orders` |
| temporary table `stg_orders` | `int_orders_enriched` |
| temporary table `stg_customers` | `int_customers_latest_address` |
| `special_days()` and `mark_special_days()` (Python) | `int_special_days` (Jinja and macros, part 5) |
| `STEP_DIM_*`, `STEP_FACT` | the six marts |
| `STEP_START` (drop and create), the order in `STEPS` | done by dbt |
| foreign keys, `ANALYZE`, the reconciliation | not yet (part 6) |

**Where each layer goes.** `profiles.yml` names the **target schema** `analytics`. In `dbt_project.yml` the staging folder says `+schema: staging`, and dbt's default rule joins the two names with an underscore: `analytics_staging`. The marts name no schema, so they go into `analytics` itself. Our models never write into `public` (the shop's tables, read only) or `star` (the Python build, which stays).

**View or table?** Staging and intermediate are views: they store no rows, cost almost nothing to "build" (0.1 to 0.3 s each, the time to save the query) and are computed when a mart reads them. The marts are tables, because people read them often. dbt calls this choice the **materialization**; what each kind costs, and the kinds that add only new rows, are the subject of 'Rebuild everything or only what is new?'.

### 5. Jinja and macros: SQL that writes SQL

The curly brackets come from **Jinja**, a template language for Python. dbt runs Jinja **first**, on the text of each file, and sends the result, plain SQL, to the database. Jinja has three kinds of brackets:

- `{{ ... }}` prints a value into the text: `{{ ref('stg_shop__sellers') }}` becomes a table name.
- `{% ... %}` runs a statement: `set` (give a value a name), `for` (repeat), `if` (choose). It prints nothing itself.
- `{# ... #}` is a comment that Jinja removes.

An example from [`int_special_days.sql`](../../warehouse/models/intermediate/int_special_days.sql): Brazil's eight fixed holidays are a Jinja list, and a `for` loop writes one line of SQL per holiday:

```sql
{%- set national_holidays = [(1, 1, "New Year's Day"), (4, 21, "Tiradentes Day"), ...] %}
...
    select * from (values
    {%- for month, day, name in national_holidays %}
        ({{ month }}, {{ day }}, '{{ name | replace("'", "''") }}'){{ "," if not loop.last }}
    {%- endfor %}
    ) as h(month, day, holiday_name)
```

What PostgreSQL receives (`dbt compile` writes it into `warehouse/target/compiled/`):

```sql
    select * from (values
        (1, 1, 'New Year''s Day'),
        (4, 21, 'Tiradentes Day'),
        ...
        (12, 25, 'Christmas Day')
    ) as h(month, day, holiday_name)
```

`replace("'", "''")` doubles the apostrophe, which is how SQL writes a `'` inside a text, and `loop.last` is Jinja's "this is the last round", so the last line gets no comma. (The `-` in `{%-` removes the spaces and line break before the bracket, to keep the output tidy.)

**A trap we fell into.** Jinja runs before SQL, so it also reads SQL comments. Our first version had a comment `-- Jinja (the {% %} parts) ...`, and dbt stopped with `Compilation Error ... tag name expected`: Jinja saw `{%` and wanted a statement. In a model, write about brackets without typing them.

A **macro** is a function written in Jinja: it takes arguments and returns text, usually a piece of SQL. Macros live in `macros/` and can be used in every model. Ours, in [`date_key.sql`](../../warehouse/macros/date_key.sql):

```sql
{% macro date_key(column) -%}
    to_char({{ column }}, 'YYYYMMDD')::int
{%- endmacro %}
```

`{{ date_key('o.order_purchase_timestamp') }}` in `fact_order_items` becomes `to_char(o.order_purchase_timestamp, 'YYYYMMDD')::int`, the date key 20171124 for 24 November 2017. `dim_date` uses the same macro, so the rule for a date key is written once; in `build.py` it was written four times in SQL and once in Python.

The calendar needs Easter (Good Friday is two days before it, Carnival 48 and 47 days before) and Black Friday. `build.py` computed them in Python; we made two macros, `easter_sunday(year)` and `black_friday(year)` in [`brazil_calendar.sql`](../../warehouse/macros/brazil_calendar.sql), that **write the same arithmetic as SQL**, so the years still come from the data, as in `build.py`. The Python lines `a = year % 19`, `b, c = divmod(year, 100)` ... become `set` lines that glue pieces of SQL text together. The macro's source is 17 readable lines; what it writes for `easter_sunday('year')` is one SQL expression of **1,557 characters**, which nobody would type by hand. That is what macros are for: one readable definition, used where needed. They have a price, too: a reader must open the macro (or the compiled SQL) to see what a model does, so a macro earns its place only when the same logic is needed in several places or is too long to repeat. A test checks the macro against `build.py` for every year from 1700 to 2299 in Python and from 1900 to 2199 in PostgreSQL.

Why not a seed? dbt can also load a small CSV file from the project as a table (a **seed**). A seed of the 36 special days of 2016 to 2018 would have been simpler, but it would stop at 2018, while the macros follow the data into any year.

### 6. The proof: the same tables, row for row, and the time

A move like this is only done when the new tables are shown to be **the same** as the old ones. The new module [`src/orbit/pipelines/warehouse.py`](../../src/orbit/pipelines/warehouse.py) compares the six tables of `star` and `analytics` in three ways:

1. **The columns**: same names, same order, same types (read from the database's catalog). Our models cast to the types of `build.py`, for example `extract(year from d)::smallint`, because `extract` alone gives a decimal number.
2. **The counts** of rows.
3. **`EXCEPT ALL` in both directions.** `SELECT * FROM star.t EXCEPT ALL SELECT * FROM analytics.t` returns the rows of the first table that the second lacks, counting copies (a row twice on the left and once on the right leaves one). 0 rows both ways means: the same rows, each as many times, whatever their order.

What we got (practice step 5):

| Table | star rows | dbt rows | only in star | only in dbt |
|---|---|---|---|---|
| fact_order_items | 112,650 | 112,650 | 0 | 0 |
| dim_order_profile | 49 | 49 | 0 | 0 |
| dim_date | 1,096 | 1,096 | 0 | 0 |
| dim_seller | 3,095 | 3,095 | 0 | 0 |
| dim_product | 32,951 | 32,951 | 0 | 0 |
| dim_customer | 96,096 | 96,096 | 0 | 0 |

The fingerprint of 'A star schema for the shop' agrees too: an `md5` (a function that turns any text into 32 characters, which change completely when one character changes) of all fact rows in key order is `4cb2673b4ef86ec517969f336ca05188` in both schemas, the value that page printed. And the check can fail: we cleared the shop event of one day in `analytics.dim_date` (Black Friday 2017), and `compare` reported `1` and `1` for `dim_date`, "NOT equal", and exit code 1; `dbt build --select dim_date` rebuilt that one table and the check said "equal" again.

**The time.** Both builds, started as you would start them, one after the other in turns, 7 times each (practice step 6):

| Build | Median, start to finish | Range |
|---|---|---|
| `python -m orbit.star.build` | **3.74 s** | 3.69 to 3.82 s |
| `dbt build` | **6.98 s** | 6.83 to 7.24 s |
| of which dbt's own time for the 17 models | 3.20 s | 3.09 to 3.43 s |

So the database does about the same work, and dbt adds about **3.8 s** to start Python, load its own code and read the project (6.98 − 3.20 = 3.78). Read it as "dbt costs a few seconds per run, whatever the size of the tables". On tables of billions of rows that is nothing; on our small shop it doubles the time. And `build.py` does more in its 3.74 s: seven foreign keys, primary keys with their indexes, `ANALYZE` and the reconciliation. The dbt tables are smaller for that reason (the fact table 22.6 MB without indexes against 31.4 MB in `star`).

**What `build.py` does that our dbt project does not do yet**, said plainly:

- **One transaction for everything.** `build.py` commits all six tables at one moment. dbt replaces **each table whole, on its own**: it builds `fact_order_items__dbt_tmp`, renames the old table to `__dbt_backup`, renames the new one into place and commits, then drops the backup (we read it in dbt's log). That is the "load a new table, then swap names in one transaction" of 'Idempotency: safe to run twice', table by table. A reader in the middle of a build never sees half a table, but can see the new `dim_date` next to the old fact table for a second. How to publish many tables at once is part of 'A bad deploy: undo wrong data'.
- **Keys and checks.** No primary or foreign keys, and no reconciliation that stops a wrong build. Those come with 'Tests, contracts and snapshots in dbt'.

Like `build.py`, the dbt build is **idempotent**: every run rebuilds the same tables from the same source, and the fingerprint was the same after the many builds of the measurements.

### 7. The change: what dbt owns now, and what stays in Python

**The six tables of the first star are now built by dbt, in the schema `analytics`.** The record of the decision is [docs/decisions/0008](../../docs/decisions/0008-the-star-is-built-by-dbt.md). What stays:

- **`src/orbit/star/` stays as it is**, with its schema `star`. The modules of 'Tables built for questions' (surrogate keys, customer history, versions in time, kinds of fact table, bridges, the schema review) and their tests run on it. `build.py` becomes the **reference**: after any change to either side, `compare` must still say "equal".
- **New tables for reports are dbt models from now on.** The later pages of this phase extend this project: tests, contracts and snapshots; incremental models; slim CI in a throwaway copy; the definitions of numbers.

**Running dbt on a schedule.** dbt builds when someone types `dbt build`; it has no clock. Airflow, the scheduler this phase brings in, starts it after the night's load. Two common ways:

- **One task that runs the command** (a BashOperator, Airflow's task that runs a shell command): `dbt build --project-dir warehouse --profiles-dir warehouse`. Simple; Airflow sees one box, and dbt itself orders the models inside it. 'CI/CD for data' adds this step to the nightly pipeline.
- **One Airflow task per model**, with a library such as **Astronomer Cosmos** (open source, Apache 2.0, maintained by Astronomer). It reads the dbt project and turns each model into its own task (or group of tasks) "complete with retries, alerting", and can run a model's tests right after the model. You see and retry each table in Airflow, at the price of many more tasks to schedule.

### Key terms

| Term | Meaning |
|---|---|
| **dbt** | "Data build tool": turns a folder of SQL files (models) into views and tables inside the database, in the order their references require; the database does the work |
| **ELT** | Extract, load, transform: copy the data into the warehouse as it is, then transform it there with SQL (dbt is the T) |
| **Model** | One `.sql` file with one SELECT; dbt makes it into a view or a table of the same name |
| **Source** | A table that dbt reads but never builds, declared in a `.yml` file and read with `{{ source('shop', 'orders') }}` |
| **ref** | `{{ ref('model') }}`: becomes the full name of another model's table or view, and records that this model depends on it |
| **Lineage graph** | The DAG of a project read by people: for every table, which tables it is made from and which are made from it |
| **Staging layer** | One model per source table that picks, renames and types columns; the only layer that reads sources (`stg_shop__orders`) |
| **Intermediate layer** | Models for in-between steps that several marts share; not for people to query (`int_orders_enriched`) |
| **Mart layer** | The finished tables that reports and people read (`fact_order_items`, `dim_date`) |
| **Jinja** | A template language that dbt runs on each file before the SQL: `{{ }}` prints, `{% %}` runs `set`, `for`, `if` |
| **Macro** | A function written in Jinja that returns text, usually a piece of SQL, usable in every model (`date_key`, `easter_sunday`) |
| **Compiled SQL** | The plain SQL that dbt sends after Jinja ran, written into `target/compiled/` by `dbt compile` |
| **Adapter** | The plug-in that connects dbt to one kind of database and speaks its dialect (dbt-postgres) |
| **profiles.yml** | dbt's file of connection settings: host, user, password, database, the target schema, threads |
| **Target schema** | The schema a profile builds into (`analytics`); a folder with `+schema: staging` goes into `analytics_staging` |
| **Seed** | A small CSV file in a dbt project that dbt loads as a table |
| **Astronomer Cosmos** | An open-source library that runs a dbt project in Airflow with one task per model |

### Common mistakes

- **Writing a table name by hand** (`from analytics.dim_order_profile`) instead of `{{ ref('dim_order_profile') }}`: dbt does not see the arrow, may build the model too early, and the model cannot be built into another schema.
- **Reading a source outside staging.** When the source changes, every model that reads it must change; with staging, one file does.
- **Putting `{%` or `{{` inside an SQL comment.** Jinja reads comments too and stops with a compilation error.
- **A macro for everything.** Logic that one model needs once is clearer as plain SQL in that model; a macro should save repetition, not hide the query.
- **Calling a move done without a comparison.** "It ran without errors" says nothing about the numbers. Compare columns, counts and EXCEPT ALL both ways, before and after.
- **Comparing with `EXCEPT` instead of `EXCEPT ALL`.** `EXCEPT` removes duplicates first, so a table with a row twice and one with it once look equal.
- **Expecting dbt to be faster.** It adds seconds of start-up to every run; it pays back in order, review and selection, not in speed.
- **Reloading the shop and forgetting dbt.** The loader drops the shop's tables with `CASCADE`, which also drops the staging views that read them ('CTEs, subqueries and views'): run `dbt build` again.
- **A password in `profiles.yml`.** It goes into git with the file; read it with `env_var()`.

### Read more

- dbt docs, [*About ref function*](https://docs.getdbt.com/reference/dbt-jinja-functions/ref) and [*About source function*](https://docs.getdbt.com/reference/dbt-jinja-functions/source): what each call compiles to, and the dependency it creates.
- dbt docs, [*How we structure our dbt projects*](https://docs.getdbt.com/best-practices/how-we-structure/1-guide-overview): staging, intermediate and marts, the naming, and why staging models are views.
- dbt docs, [*Jinja and macros*](https://docs.getdbt.com/docs/build/jinja-macros), and the [Jinja template designer documentation](https://jinja.palletsprojects.com/en/stable/templates/).
- dbt docs, [*Custom schemas*](https://docs.getdbt.com/docs/build/custom-schemas): the rule that makes `analytics_staging` from `analytics` and `staging`.
- dbt docs, [*Graph operators*](https://docs.getdbt.com/reference/node-selection/graph-operators): `+model`, `model+` and friends.
- [Astronomer Cosmos](https://astronomer.github.io/astronomer-cosmos/): a dbt project as Airflow DAGs and task groups.
- The paper of this phase: Maxime Beauchemin, *Functional Data Engineering: a modern paradigm for batch data processing* (2018), an essay on pipelines that can always be run again; a dbt model that rebuilds its table from its sources is one.

## Practice

Everything runs in one **terminal** (the text window where you type commands), in the project folder: `cd ~/orbit`. No graphics card and no network are needed; the database container must be running. This practice creates three schemas in the shop's database, `analytics`, `analytics_staging` and `analytics_intermediate` (6 tables and 11 views), and step 5 rebuilds the schema `star` of 'A star schema for the shop'. It never changes the shop's tables in `public`. To undo the dbt part at the end:

```bash
docker exec -it orbit-postgres psql -U orbit -d orbit -c "DROP SCHEMA analytics, analytics_intermediate, analytics_staging CASCADE;"
```

### 1. Look at the project (1 min)

**dbt** is the tool that builds tables from SQL files; its project lives in [`warehouse/`](../../warehouse/). List its files:

```bash
find warehouse -name "*.sql" -o -name "*.yml" | sort
```

```
warehouse/dbt_project.yml
warehouse/macros/brazil_calendar.sql
warehouse/macros/date_key.sql
warehouse/models/intermediate/int_customers_latest_address.sql
warehouse/models/intermediate/int_orders_enriched.sql
warehouse/models/intermediate/int_payments_rolled_up_to_orders.sql
warehouse/models/intermediate/int_special_days.sql
warehouse/models/marts/dim_customer.sql
warehouse/models/marts/dim_date.sql
warehouse/models/marts/dim_order_profile.sql
warehouse/models/marts/dim_product.sql
warehouse/models/marts/dim_seller.sql
warehouse/models/marts/fact_order_items.sql
warehouse/models/marts/_marts.yml
warehouse/models/staging/_shop__sources.yml
warehouse/models/staging/stg_shop__category_translation.sql
...
warehouse/models/staging/stg_shop__sellers.sql
warehouse/profiles.yml
```

Open three files: [`dbt_project.yml`](../../warehouse/dbt_project.yml) (the settings: staging and intermediate as views, marts as tables, each in its schema), [`profiles.yml`](../../warehouse/profiles.yml) (the connection, all from environment variables) and [`fact_order_items.sql`](../../warehouse/models/marts/fact_order_items.sql). Put the last one next to `STEP_FACT` in `build.py`: the same SELECT, with `{{ ref(...) }}` where `build.py` wrote table names, and `{{ date_key(...) }}` where it wrote `to_char(..., 'YYYYMMDD')::int`.

### 2. Build it (2 min)

`dbt build` reads the project, works out the order from the references, and builds every model. `--project-dir` says where `dbt_project.yml` is, `--profiles-dir` where `profiles.yml` is; the password comes from your `.env`:

```bash
uv run dbt build --project-dir warehouse --profiles-dir warehouse
```

What we got (times and the start shortened):

```
Found 17 models, 7 sources, 483 macros
Concurrency: 4 threads (target='dev')
1 of 17 START sql view model analytics_staging.stg_shop__category_translation .. [RUN]
...
9 of 17 OK created sql view model analytics_intermediate.int_orders_enriched ... [CREATE VIEW in 0.20s]
11 of 17 OK created sql table model analytics.dim_seller ....................... [SELECT 3095 in 0.38s]
10 of 17 OK created sql table model analytics.dim_product ...................... [SELECT 32951 in 0.38s]
16 of 17 OK created sql table model analytics.dim_date ......................... [SELECT 1096 in 0.20s]
15 of 17 OK created sql table model analytics.dim_customer ..................... [SELECT 96096 in 0.39s]
12 of 17 OK created sql table model analytics.dim_order_profile ................ [SELECT 49 in 0.69s]
17 of 17 START sql table model analytics.fact_order_items ...................... [RUN]
17 of 17 OK created sql table model analytics.fact_order_items ................. [SELECT 112650 in 1.25s]
Finished running 6 table models, 11 view models in 0 hours 0 minutes and 3.40 seconds (3.40s).
Done. PASS=17 WARN=0 ERROR=0 SKIP=0 NO-OP=0 REUSED=0 TOTAL=17
```

Read the order: the views of staging first, several at once (4 threads); `fact_order_items` last, alone, because it waits for `dim_order_profile`. The row counts are those of 'A star schema for the shop'. (The `483 macros` are almost all dbt's own; three are ours.) Run the command again: it rebuilds the same tables.

### 3. The lineage graph (2 min)

`dbt ls` lists what a selection picks, without building. `--quiet` hides the log lines. The `+` in front of a name means "and everything it is made from"; after the name, "and everything made from it":

```bash
uv run dbt ls --project-dir warehouse --profiles-dir warehouse --quiet --select +fact_order_items
uv run dbt ls --project-dir warehouse --profiles-dir warehouse --quiet --select int_orders_enriched+
```

```
orbit_warehouse.marts.dim_order_profile
orbit_warehouse.marts.fact_order_items
orbit_warehouse.intermediate.int_orders_enriched
orbit_warehouse.intermediate.int_payments_rolled_up_to_orders
orbit_warehouse.staging.stg_shop__customers
orbit_warehouse.staging.stg_shop__order_items
orbit_warehouse.staging.stg_shop__order_payments
orbit_warehouse.staging.stg_shop__orders
source:orbit_warehouse.shop.customers
source:orbit_warehouse.shop.order_items
source:orbit_warehouse.shop.order_payments
source:orbit_warehouse.shop.orders
---
orbit_warehouse.marts.dim_customer
orbit_warehouse.marts.dim_date
orbit_warehouse.marts.dim_order_profile
orbit_warehouse.marts.fact_order_items
orbit_warehouse.intermediate.int_customers_latest_address
orbit_warehouse.intermediate.int_orders_enriched
orbit_warehouse.intermediate.int_special_days
```

The fact table is made from 8 models and 4 of the 7 shop tables; products, sellers and categories reach it only through the dimensions' keys. Four marts depend on `int_orders_enriched`: change it, and those are the tables to check.

Now the picture. `dbt docs generate` writes a small website of the project into `warehouse/target/` (`index.html`, with `manifest.json`, dbt's description of every model and arrow, and `catalog.json`, the columns read from the database); `dbt docs serve` shows it on a local web server, on port 8080 unless you give `--port` (we take 8081, to leave 8080 free for other servers), and `--no-browser` stops it from trying to open a browser on the server:

```bash
uv run dbt docs generate --project-dir warehouse --profiles-dir warehouse
uv run dbt docs serve --project-dir warehouse --profiles-dir warehouse --port 8081 --no-browser
```

Open `http://localhost:8081` in a browser (if you work on the server over SSH, the remote login program, connect with `ssh -L 8081:localhost:8081 <server>` so that the port reaches your computer), click `fact_order_items`, then the round button **View Lineage Graph** at the bottom right. Stop the server with `Ctrl+C`.

### 4. See what Jinja wrote (1 min)

**Jinja** is the template language of the curly brackets; `dbt compile` runs it and writes the plain SQL without running anything in the database:

```bash
uv run dbt compile --project-dir warehouse --profiles-dir warehouse --select int_special_days --quiet > /dev/null
less warehouse/target/compiled/orbit_warehouse/models/intermediate/int_special_days.sql
```

(`> /dev/null` throws away what the command prints; `less` shows a file page by page, `q` quits.) Find the eight `VALUES` lines the `for` loop wrote, `'New Year''s Day'` with its doubled apostrophe, the 1,557-character expression that `easter_sunday('year')` became, and `"orbit"."analytics_intermediate"."int_orders_enriched"` where the model said `{{ ref('int_orders_enriched') }}`.

### 5. Prove it equals the old build (2 min)

Build the old star too (the command of 'A star schema for the shop'; it replaces the schema `star`'s six tables, so run the modules of phase 12 again afterwards if you use them), then compare:

```bash
uv run python -m orbit.star.build
uv run python -m orbit.pipelines.warehouse compare
```

```
table                columns   star rows   dbt rows  only star  only dbt
fact_order_items     same        112,650    112,650          0         0
dim_order_profile    same             49         49          0         0
dim_date             same          1,096      1,096          0         0
dim_seller           same          3,095      3,095          0         0
dim_product          same         32,951     32,951          0         0
dim_customer         same         96,096     96,096          0         0

All six tables are equal, row for row.
```

Now see that the check can fail. Break one row of dbt's calendar, compare, and repair it by rebuilding only that model:

```bash
docker exec orbit-postgres psql -U orbit -d orbit -c "UPDATE analytics.dim_date SET shop_event = NULL WHERE date_key = 20171124"
uv run python -m orbit.pipelines.warehouse compare
uv run dbt build --project-dir warehouse --profiles-dir warehouse --select dim_date
uv run python -m orbit.pipelines.warehouse compare
```

The first compare shows `dim_date  same  1,096  1,096  1  1` and `NOT equal.` (exit code 1); the dbt command rebuilds one table in about half a second (`Finished running 1 table model ... (0.49s)`), and the last compare says equal again.

### 6. Time both builds, and the tests (2 min)

`time` runs both builds in turns, 7 times each, and prints medians (it takes a little over a minute):

```bash
uv run python -m orbit.pipelines.warehouse time --runs 7
uv run python -m orbit.pipelines.warehouse time --runs 7 --threads 1
uv run pytest -q tests/test_warehouse_dbt.py
```

```
orbit.star.build   median  3.74 s   range  3.69 to  3.82 s   (7 runs)
dbt build          median  6.98 s   range  6.83 to  7.24 s   (7 runs)
  of which models  median  3.20 s   range  3.09 to  3.43 s   (7 runs)
...
dbt build          median  7.18 s   range  6.83 to  7.44 s   (7 runs)
  of which models  median  3.34 s   range  3.23 to  3.45 s   (7 runs)
...
11 passed
```

The tests run `dbt parse` (which reads the project without the database) and check the layers, the schemas, that only staging reads sources, the arrows of the graph and where the macros are used; they compare the Easter macro with `build.py`; and, when the database is reachable, they run the calendar macros in PostgreSQL for 300 years and check `compare` on two tiny schemas inside a transaction that is rolled back.

### What you built

- The dbt project [`warehouse/`](../../warehouse/): `dbt_project.yml`, `profiles.yml` (from environment variables), 7 sources, 7 staging views, 4 intermediate views, 6 mart tables equal to `orbit.star.build`'s, and 3 macros (`date_key`, `easter_sunday`, `black_friday`)
- [`src/orbit/pipelines/warehouse.py`](../../src/orbit/pipelines/warehouse.py): `compare` and `time`
- 11 tests, [`tests/test_warehouse_dbt.py`](../../tests/test_warehouse_dbt.py), and the decision record [0008](../../docs/decisions/0008-the-star-is-built-by-dbt.md)

**For the assistant:** public names after this iteration. dbt project `orbit_warehouse` in `warehouse/`, profile `orbit`, target `dev`, target schema `analytics` (`analytics_staging`, `analytics_intermediate`), threads 4, anonymous statistics off; sources `shop.{orders, order_items, order_payments, customers, products, category_translation, sellers}`; models `stg_shop__*` (7), `int_payments_rolled_up_to_orders`, `int_orders_enriched`, `int_customers_latest_address`, `int_special_days`, marts `dim_customer`, `dim_product`, `dim_seller`, `dim_date`, `dim_order_profile`, `fact_order_items`; macros `date_key(column)`, `easter_sunday(year)`, `black_friday(year)`. Run: `uv run dbt build --project-dir warehouse --profiles-dir warehouse` (POSTGRES_DB selects the database). `orbit.pipelines.warehouse`: `PROJECT`, `DBT_PROJECT`, `TABLES`, `COLUMNS_SQL`, `Comparison(table, same_columns, left_rows, right_rows, only_left, only_right).equal`, `dbt_command(*args)`, `columns(conn, schema, table)`, `compare_table(conn, table, left="star", right="analytics")`, `compare(conn, left, right)`, `time_command(command, runs)`, CLI `compare` (exit 1 when not equal), `time [--runs N] [--threads N]`.

## Quiz after

These questions are about what you built and saw. Write your answer on the **Your answer** line under each question. Answer all 10 first, and only then check them in [Answers: quiz after](#answers-quiz-after) at the end of this page.

Reminder: **dbt** builds views and tables from SQL files called **models** (one SELECT each); a **source** is a table dbt only reads; **`ref()`** names another model; **Jinja** is the template language of the curly brackets, run before the SQL; a **macro** is a Jinja function that writes SQL; the **lineage graph** shows which table is made from which.

**1.** What does `{{ ref('int_orders_enriched') }}` inside a model do?

- A. It copies the rows of `int_orders_enriched` into the model's table
- B. It becomes the full name of that model's view (`"orbit"."analytics_intermediate"."int_orders_enriched"`) and records an arrow, so dbt builds `int_orders_enriched` first
- C. It runs `int_orders_enriched` again every time the model is read
- D. It checks that `int_orders_enriched` has no duplicate rows

**Your answer:**

**2.** In our project, which models call `source()`, and why?

- A. Only the staging models, one source table each: they are the single door to each shop table, so a change in the source touches one file
- B. Every model, so that each reads the freshest data
- C. Only the marts, because people read them
- D. None: dbt reads the shop's tables by itself

**Your answer:**

**3.** `profiles.yml` names the target schema `analytics`, and `dbt_project.yml` gives the staging folder `+schema: staging`. Where do the staging views go?

- A. Into `staging`
- B. Into `public`, next to the shop's tables
- C. Into `star`
- D. Into `analytics_staging`: dbt's default rule joins the target schema and the folder's schema with an underscore

**Your answer:**

**4.** The first version of `int_special_days.sql` had the comment `-- Jinja (the {% %} parts) runs BEFORE the SQL`, and dbt stopped with `tag name expected`. Why?

- A. Jinja runs on the whole text before the SQL, comments included, so it read `{%` as the start of a statement and found none
- B. PostgreSQL does not allow comments in views
- C. dbt forbids comments longer than one line
- D. The word "Jinja" is reserved in SQL

**Your answer:**

**5.** After the UPDATE that cleared Black Friday 2017 in `analytics.dim_date`, `compare` printed `dim_date  same  1,096  1,096  1  1`. What does that line say?

- A. One column has another type
- B. dim_date has one row more in each schema
- C. The two tables are equal, but in another order
- D. Same columns and the same number of rows, but one row of `star` is missing from `analytics` and one row of `analytics` is missing from `star`: one row differs; the other 1,095 agree

**Your answer:**

**6.** `dbt build` took 6.98 s (median), `orbit.star.build` 3.74 s, and dbt's own time for the 17 models was 3.20 s. What explains most of the difference?

- A. dbt's SQL is slower than `build.py`'s
- B. dbt writes the tables twice
- C. dbt needs about 3.8 s to start Python, load its own code and read the project, on every run; the database does about the same work in both
- D. dbt adds foreign keys that `build.py` does not

**Your answer:**

**7.** With `--threads 1` dbt's time for the models was 3.34 s, with 4 threads 3.20 s. Why so little gain?

- A. PostgreSQL can run only one query at a time
- B. The slowest model, the fact table, must wait for `dim_order_profile`, which waits for `int_orders_enriched`: the longest chain of arrows, not the number of threads, sets the time
- C. dbt ignores the threads setting on PostgreSQL
- D. The views are built twice with 4 threads

**Your answer:**

**8.** Someone reads the marts in the middle of a `dbt build`. What can they see, compared with a reader during `orbit.star.build`?

- A. Half-filled tables in both cases
- B. Nothing at all in both cases: the tables are locked for the whole build
- C. Exactly the same in both cases: the whole star changes at one moment
- D. With dbt, each table is replaced whole on its own (built as `__dbt_tmp`, then renamed into place), so they may see a new `dim_date` next to the old fact table for a moment; `build.py` commits all six tables at one moment

**Your answer:**

**9.** What does `dbt ls --select +fact_order_items` list?

- A. `fact_order_items` and everything it is made from: 8 models and 4 sources
- B. Everything made from `fact_order_items`
- C. Only `fact_order_items`
- D. Every model of the project with more than one parent

**Your answer:**

**10.** After this page, what builds the six tables of the first star, and what happens to `src/orbit/star/`?

- A. Python only; the dbt project is a copy for practice
- B. dbt only; `src/orbit/star/` is deleted
- C. dbt builds them in `analytics`; `src/orbit/star/` stays unchanged in `star`, because the modules and tests of phase 12 run on it, and `build.py` is the reference that `compare` checks the dbt tables against
- D. Airflow builds them without SQL

**Your answer:**

**Done?** Check yourself in [Answers: quiz after](#answers-quiz-after).

## Interview questions

After this iteration you can answer these. Pick two, say your answer out loud in under 2 minutes, then compare with the [model answers](#answers-interview-questions) at the end of this page.

A few words appear in almost every question:

- **dbt:** a tool that builds views and tables inside the warehouse from SQL files (models), in the order their references require.
- **Model, source, ref:** a model is one SELECT in one file; a source is a table dbt only reads; `ref()` names another model and creates a dependency.
- **Jinja, macro:** the template language that dbt runs before the SQL; a macro is a Jinja function that writes SQL.

**1. What is dbt, and what problem does it solve?**

*Think of SQL hidden in scripts, the order of steps, review, selection, and that the database does the work.*

**2. How do you structure a dbt project? What are staging, intermediate and marts?**

*Think of one door per source, in-between steps, the tables people read, names and schemas.*

**3. What do `ref` and `source` do, and why not write table names by hand?**

*Think of the arrows of the graph, the order, and building the same code into another schema.*

**4. What are Jinja and macros in dbt? When would you not write a macro?**

*Think of SQL that writes SQL, the compiled file, and readability.*

**5. How do you run dbt from Airflow?**

*Think of one task with `dbt build` against one task per model.*

**6. You move a pipeline from Python scripts to dbt. How do you prove nothing changed?**

*Think of columns, counts, EXCEPT ALL in both directions, a fingerprint, and a test that the check can fail.*

### From the question banks

The folder [questions/](../../questions/) holds three lists of interview questions, with an estimate of how often each one is asked: **AI** (AI engineering), **DE** (data engineering) and **ML** (machine learning engineering). The number is the question's number in its list. This iteration prepares you for the questions below. Ask yourself each one. The last column says where on this page the answer is.

| Bank | Question | Where the answer is |
|---|---|---|
| DE 114 | The layers of a dbt project: staging and marts. | [Interview question 2](#answers-interview-questions), [Theory, part 4](#4-three-layers-staging-intermediate-marts) |
| DE 306 | dbt: models, `ref` and sources. | [Interview questions 1 and 3](#answers-interview-questions), [Theory, parts 2 and 3](#2-what-dbt-is) |
| DE 321 | Running dbt from Airflow (for example with Cosmos). | [Interview question 5](#answers-interview-questions), [Theory, part 7](#7-the-change-what-dbt-owns-now-and-what-stays-in-python) |
| DE 326 | SQL with Jinja templates. | [Interview question 4](#answers-interview-questions), [Theory, part 5](#5-jinja-and-macros-sql-that-writes-sql), [Practice, step 4](#4-see-what-jinja-wrote-1-min) |
| DE 327 | dbt macros. | [Interview question 4](#answers-interview-questions), [Theory, part 5](#5-jinja-and-macros-sql-that-writes-sql) |

## Finish

1. Add a row for this iteration to the [progress table](../README.md#progress), with your two quiz scores and the date, for example:

```
| 171 | [dbt: SQL as code](phase-15-orchestration-dbt/171-dbt-sql-as-code.md) | Evolve | 7/10 | 9/10 | 2027-09-20 |
```

2. Add what you measured to the [scoreboard](../../docs/scoreboard.md), with your own numbers from practice steps 5 and 6 (put the next free number in the first column):

```
| N | 171 · dbt: SQL as code | The shop's star (6 tables, 112,650 fact rows) built by dbt (17 models, 4 threads) against orbit.star.build; 7 runs each, in turns | dbt build: 6.98 s start to finish (6.83-7.24), 3.20 s for the models; all 6 tables equal (EXCEPT ALL 0 both ways, fact fingerprint 4cb2673b...) | orbit.star.build: 3.74 s (3.69-3.82); dbt with 1 thread: 7.18 s, models 3.34 s | `uv run python -m orbit.pipelines.warehouse compare`; `uv run python -m orbit.pipelines.warehouse time --runs 7 [--threads 1]` |
```

3. Update the counts in the README (how many iterations you have finished, how ready you are for each interview, how far the next milestone is):

```bash
uv run python scripts/build_roadmap.py
```

4. Save a snapshot of your work in git (the project's history) and upload it. `git status` first: nothing under `warehouse/target/` or `warehouse/logs/` may be in the list (they are in `.gitignore`):

```bash
git status
git add -A
git commit -m "Iteration 171: dbt: SQL as code"
git push
```

## Answers

Open each part only after you have answered its questions.

### Answers: quiz before

**1. A.** Taught in 'A star schema for the shop', theory part 3. The build writes `COALESCE(english, portuguese, 'unknown')` once, and every report inherits it without knowing. On this page the same rule sits in the model `dim_product.sql`, and the comparison found the 32,951 rows identical.
*Why not the others:* B: that is what the star was built to stop: every analyst's own rule. C: the build only reads the shop's tables. D: all 32,951 products are in `dim_product`.

**2. D.** Taught in 'A star schema for the shop', theory part 7. Seven pairs of numbers must agree, and an error before the commit rolls everything back. The dbt project of this page has no such check yet: 'Tests, contracts and snapshots in dbt' adds it as tests that run with every `dbt build`.
*Why not the others:* A: it compares much more, and a difference stops the commit. B: the build never touches the shop's tables. C: times are printed, not compared.

**3. B.** Taught in 'Keys', theory part 5. A JOIN keeps a row only where the keys are equal, and NULL is equal to nothing, so 2,454 items and their 370,748.59 reais vanished. 'Keys' gave the calendar two special rows, -1 "unknown" and -2 "not yet". This page's dbt marts reproduce the first build, with the NULL, because that is what `build.py` builds.
*Why not the others:* A: the calendar covers 2016 to 2018. C: the prices are all there. D: the rows were lost, not doubled.

**4. A.** Taught in 'Run it every night: cron', theory parts 4 and 5. cron starts one command at a time of day; the order and the stop at the first failure live in `nightly.sh` (`set -e` and exit codes). dbt does the same for tables, but works the order out from `ref()` instead of the order of lines.
*Why not the others:* B: a crontab line holds a time and one command, no dependencies. C: PostgreSQL does not know about the job's steps. D: the script runs them one after another.

**5. C.** Taught in 'Kimball, Inmon and Data Vault', theory part 3. A mart is what one group queries, and Kimball's marts are the warehouse, joined by conformed dimensions. dbt borrowed the word: the folder `models/marts/` holds the tables people read.
*Why not the others:* A: copying the source's tables is staging, not a mart. B: that is a one big table, a different shape ('One big table or a star?'). D: raw files are a lake's bronze layer.

**6. D.** Taught in 'From a business question to a schema', theory part 7. A description that lives apart from the tables goes stale. dbt applies the same idea: the descriptions in `_marts.yml` sit next to the models, in the same review, and `dbt docs generate` shows them with the lineage graph.
*Why not the others:* A: comments are optional. B: a document can hold anything; the problem is that it drifts. C: comments do not change speed.

**7. D.** Taught in 'Idempotency: safe to run twice', theory part 5. Readers see the old table until the moment of the swap, then the new one. dbt's table materialization does exactly this: it builds `fact_order_items__dbt_tmp`, then renames it into place and commits.
*Why not the others:* A: an upsert suits tables where rows are added or changed by key, not a full rebuild. B: duplicates would be visible in between. C: between the two transactions the table is empty.

**8. B.** Taught in 'Code review: find the bugs', theory part 1. A reviewer reads the diff and approves or asks for changes. With dbt, a change to a table is a diff of one small SQL file, which is why Maya wants it.
*Why not the others:* A: that is a query and its result. C: nothing of the kind is called a pull request. D: a ticket is not a change to code.

**9. C.** Taught in 'A star schema for the shop', theory part 5. A dimension key with no dimension table; `count(DISTINCT order_id)` still counts orders. It stays in `fact_order_items.sql` the same way.
*Why not the others:* A: the junk dimension is `dim_order_profile`, the combinations of status and payment. B: `order_id` comes from Olist, it is a natural key. D: the role-playing dimension is the calendar, used by three date keys.

**10. C.** Taught in 'The schema as context', theory part 2. A file in the repo gets the tools of code: review, history, a check against reality. dbt gives the same tools to the SQL that builds tables, and this page's `compare` is the check against reality.
*Why not the others:* A: where the file lives does not change the model's speed. B: a wiki page has no `check` and no review of each change. D: TOML is plain text.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress).

Now go back up and read the [theory](#theory).

### Answers: quiz after

**1. B.** Theory part 3. `ref` does two things: it writes the full name (so the same code can build into any schema) and it adds an arrow to the graph (so the order works itself out). The view itself stores nothing; reading it runs its SELECT.
*Why not the others:* A: no rows are copied; the reference is a name. C: a view runs its query when it is read, but that is the view, not `ref`. D: that would be a test, a later page.

**2. A.** Theory part 4, and the test `test_only_staging_reads_the_sources_one_table_each`. If Olist renamed a column, `stg_shop__customers` would change and nothing downstream.
*Why not the others:* B: a model reads the same data through staging views, which are always current. C: the marts read only models. D: dbt reads a table only where a model names it.

**3. D.** Theory part 4. The rule is "target schema, underscore, custom schema", and the marts, which name none, go into `analytics` itself. The test checks all 17 models.
*Why not the others:* A: that would need a changed `generate_schema_name` macro. B and C: our project never builds into `public` or `star`.

**4. A.** Theory part 5. Jinja sees the text, not the SQL, so `--` means nothing to it. We rewrote the comment as "the parts in curly brackets".
*Why not the others:* B: views keep comments fine; the error came from Jinja before PostgreSQL saw anything. C: our models have many multi-line comments. D: there is no such reserved word.

**5. D.** Theory part 6. EXCEPT ALL in both directions found the changed row once in each direction: the old version in `star`, the new one in `analytics`. `dbt build --select dim_date` rebuilt only that table.
*Why not the others:* A: the column says `same`. B: both counts are 1,096. C: order does not matter to EXCEPT ALL; equal tables give 0 and 0.

**6. C.** Theory part 6: 6.98 − 3.20 = 3.78 s of start-up and reading. A cost per run, the same for a small or a huge table.
*Why not the others:* A: 3.20 s for dbt's models against 3.74 s for the whole Python build. B: each table is built once, then renamed. D: dbt adds no keys; `build.py` does, and is still faster.

**7. B.** Theory part 3. The staging views start four at a time, but the 1.2 s of the fact table come after its chain of parents, whatever the number of threads.
*Why not the others:* A: PostgreSQL ran four models at once (the log shows it). C: the log says `Concurrency: 4 threads`. D: each model is built once.

**8. D.** Theory part 6, from dbt's log. Each swap is atomic, the six together are not. That is one of the costs written in decision 0008.
*Why not the others:* A: a table is renamed into place only when it is complete. B: readers are not locked out; they read the old table until the rename. C: only `build.py` has one transaction for all six.

**9. A.** Practice step 3. `+` in front of a name means "and its ancestors": the fact table, the 7 models it is made from, and the 4 shop tables at the start of those chains. Products, sellers and categories are not in the list, because the fact table carries only their ids.
*Why not the others:* B: that is `fact_order_items+`, which is the fact table alone, since nothing is built from it. C: that is `--select fact_order_items`. D: there is no such selector here.

**10. C.** Theory part 7 and decision 0008. Two copies on purpose, the Python one as the reference, until the modules of phase 12 move into dbt.
*Why not the others:* A: dbt is the product's builder from now on. B: the modules and tests of phase 12 need `star`. D: Airflow starts `dbt build`; dbt writes the SQL.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress).

### Answers: interview questions

#### 1. What is dbt, and what problem does it solve?

dbt is the T of ELT: a tool that turns a folder of SQL files into views and tables inside the warehouse. Each file is a model, one SELECT; dbt wraps it in the CREATE statement and sends it to the database, which does the work. Before dbt, the SQL that builds tables lives in scripts or stored procedures, and the order of the steps is written by hand. Ours was a 600-line Python file with twelve steps in one tuple. dbt fixes four things. Models refer to each other with `ref()`, so dbt works out the order and draws the lineage graph. Each table is one small file, reviewed in a pull request like any code. You can build one model or a part of the graph (`--select +fact_order_items`). The same code builds into a dev, CI or production schema. Later it adds tests, documentation and incremental builds. It is not faster: on our shop it added about 3.8 s of start-up per run (6.98 s against 3.74 s). What it buys is order, review and safety.

#### 2. How do you structure a dbt project? What are staging, intermediate and marts?

Three layers, following dbt Labs' guide. **Staging**: one model per source table, named `stg_<source>__<entity>`, the only models that call `source()`. They pick columns, rename and cast, and nothing else, usually as views; when a source changes, one file changes. **Intermediate**: `int_` models for steps that several marts share or that make a mart readable, such as our `int_orders_enriched` (one row per order with its person, payments and dates, read by three marts). They are not exposed to users. **Marts**: the finished tables people query, here the star (`fact_order_items` and five dimensions), built as tables. Each layer goes into its own schema: `analytics_staging`, `analytics_intermediate`, `analytics`, from dbt's rule "target schema plus `_` plus the folder's schema". The arrows always point forward: sources, then staging, then intermediate, then marts.

#### 3. What do `ref` and `source` do, and why not write table names by hand?

`source('shop', 'orders')` names a table that dbt only reads, declared once in YAML. `ref('dim_order_profile')` names another model. Both compile to the full name of the object, and both add an arrow to the project's DAG. dbt builds in topological order from those arrows, refuses cycles, and can select parts of the graph (`+model`, `model+`). A hand-written name breaks all of that. The arrow is missing, so dbt may build the model before its parent. The name is fixed, so the model cannot be built into a CI copy or a developer's schema. And the lineage graph no longer shows where the data comes from.

#### 4. What are Jinja and macros in dbt? When would you not write a macro?

Jinja is a template language that dbt runs on each file before the SQL. `{{ }}` prints a value, `{% %}` runs `set`, `for` and `if`, and `{# #}` is a comment. `ref` and `source` are Jinja calls. A macro is a Jinja function in `macros/` that returns SQL text. Ours: `date_key(column)` becomes `to_char(column, 'YYYYMMDD')::int` in two models, and `easter_sunday(year)` writes the Easter arithmetic as one 1,557-character SQL expression from 17 readable lines. `dbt compile` shows the SQL in `target/compiled/`; read it when in doubt. Two traps. Jinja also reads SQL comments, so `{%` inside `--` breaks the build. And a macro hides logic: if only one model needs it once, plain SQL is clearer. Write a macro to remove repetition or to generate what nobody should type by hand.

#### 5. How do you run dbt from Airflow?

The simple way is one task that runs the command, for example a BashOperator with `dbt build --project-dir warehouse --profiles-dir warehouse`, placed after the load tasks. dbt orders the models inside that task, and Airflow sees one box: if one model fails, you rerun the task, or `dbt build --select` the failed part. The other way is a library such as Astronomer Cosmos (open source, from Astronomer). It reads the dbt project and turns each model into its own Airflow task or task group, with retries and alerts per model, and can run a model's tests right after it. You gain visibility and a retry of one table, and you pay with many more tasks for the scheduler. With a few dozen models, one task is often enough; with hundreds, owned by several teams, per-model tasks help. Either way, the connection settings come from the environment, never from a password in a file.

#### 6. You move a pipeline from Python scripts to dbt. How do you prove nothing changed?

Build both into the same database, side by side, and compare every output table in three ways. First, the columns: names, order and types from the catalog. Second, the row counts. Third, `EXCEPT ALL` in both directions, where 0 rows both ways means the same rows with the same number of copies; plain `EXCEPT` would hide duplicates. Add a fingerprint, an md5 of all rows in key order, as a quick check later. Ours: six tables, 112,650 fact rows, 0 differences, fingerprint `4cb2673b...` in both. Then prove that the check can fail: change one row on purpose and watch it report 1 and 1. Keep the old build as a reference until nothing depends on it, and run the comparison after every change to either side. Write the differences you accept (no foreign keys yet, one transaction per table instead of one for all) into the decision record.

<!-- nav:start -->
**Previous:** [170 · Passing data and waiting for events](170-passing-data-and-waiting-for-events.md) · **Next:** [172 · Rebuild everything or only what is new?](172-rebuild-everything-or-only-what-is-new.md) · [Phase 15: Pipelines on a schedule](README.md) · [Roadmap](../../ROADMAP.md)

**Next milestone:** *Your first A/B test decides which model is better.* (The first A/B test, in 40 iterations)
<!-- nav:end -->
