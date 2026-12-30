# 173 · Tests, contracts and snapshots in dbt

`DE` · `Build` · [Phase 15: Pipelines on a schedule](README.md) · 30 minutes

**Goal:** give Orbit's dbt project the checks that `orbit.star.build` had in Python, and more, so that they run with every build. Data tests look for bad rows after each table is built (no key twice, no empty key, every fact row belongs to a known customer, product, seller, profile and day, only known states and statuses, and the star agrees with the shop to the cent). Contracts fix the shape of the six marts (their columns and types) and let PostgreSQL enforce their keys while the rows go in. Unit tests check the logic of two models on made-up rows before anything is built. A snapshot keeps the history of every customer's address. Then break each check on purpose, see what stops and what only warns, measure what the checks cost, and compare the snapshot with the history that Python built in phase 12.

**You will learn:** what a data test is in dbt and the four generic tests (`unique`, `not_null`, `relationships`, `accepted_values`); how to write a singular test, here the reconciliation with the shop; what severity, `warn_if`, `error_if` and `store_failures` do; what a model contract is, what dbt checks before it builds, and which constraints PostgreSQL enforces; what a contract catches that a test does not, and the other way round; why the links between tables stay tests and not foreign keys; what a unit test is and when it runs; what a snapshot is, the check and timestamp strategies, and how dbt's history compares with the one we built by hand; what the checks cost in time; and what tests and contracts change for the person who reviews a change.

**Words you need first:**

- **Terminal:** the text window where you type commands. All commands on this page run in the project folder, `~/orbit`.
- **dbt, model, `ref`, `source`, macro:** dbt is the tool that builds views and tables inside the database from SQL files, in the right order. A **model** is one `.sql` file with one SELECT; `{{ ref('x') }}` names another model and records an arrow in the graph, `{{ source('shop', 'orders') }}` names a table dbt only reads; a **macro** is a small function that writes SQL ('dbt: SQL as code'). The project of the product lives in `warehouse/` and builds into the schemas `analytics_staging`, `analytics_intermediate` and `analytics`.
- **The star schema of the shop:** one fact table, `fact_order_items` (one row per order item, 112,650 rows), with five dimension tables around it (`dim_customer`, `dim_product`, `dim_seller`, `dim_date`, `dim_order_profile`). `src/orbit/star/build.py` builds it in Python with keys and seven checks against the shop; the dbt project builds the same six tables ('A star schema for the shop').
- **Primary key, foreign key, constraint:** a **primary key** is a column (or set of columns) whose value names exactly one row, never empty and never twice; a **foreign key** makes the database refuse a row whose key is missing from another table; both are **constraints**, rules the database itself enforces on every row it stores ('Keys and normal forms').
- **Fan-out:** a join that repeats rows, for example items joined to payments, so that sums grow ('Joins and their traps').
- **Slowly changing dimension, type 2:** a dimension whose descriptions change now and then (a customer's address), kept as one row per **version**, with the moments it started and stopped being true; `src/orbit/star/scd.py` builds it from every order ('History: slowly changing dimensions').

> **From Noor, chief executive:** The revenue I showed the board last quarter was wrong for a week: a change to one SQL file had counted some orders twice, and we found out by accident. The old Python build stopped by itself when the star did not match the shop to the cent; Maya tells me the new dbt build checks nothing, and more people will change it now. I want every build to check itself, to stop before a wrong number reaches a report, and to say exactly which rows are wrong. And keep where our customers lived over time: when someone moves, last year's revenue per state must not move with them.

## How to use this page

Everything for this iteration is on this one page. Work from top to bottom, and do not look at the answers before you have answered.

| Step | What you do | Time |
|---|---|---|
| [Quiz before](#quiz-before) | Answer 10 questions about earlier iterations, then check them | 5 min |
| [Theory](#theory) | Read the ideas behind this iteration | 5 min |
| [Practice](#practice) | Build with the checks, break the data and the code on purpose, replay the snapshot, time the checks | 10 min |
| [Quiz after](#quiz-after) | Answer 10 questions about what you did, then check them | 5 min |
| [Interview questions](#interview-questions) | Answer two out loud, then compare with the model answers | 5 min |
| [Finish](#finish) | Write down your scores and what you measured, and save your work | 2 min |
| [Answers](#answers) | All the answers, at the end of the page | |

## Quiz before

All 10 questions come back to what earlier iterations taught. Most are about what this page builds on: the dbt project of 'dbt: SQL as code', the incremental models of 'Rebuild everything or only what is new?' and the customer history of 'History: slowly changing dimensions'. Three go further back: to the measured limits of 'Tests for machine learning code', the silent bugs of 'Code review: find the bugs' and the DAG file of 'Airflow: the first DAG'. Each one is marked *review* with the iteration it comes from. Write your answer on the **Your answer** line under each question, or run `uv run python scripts/quiz.py 173` to answer by clicking. Answer all 10 first, and only then check them in [Answers: quiz before](#answers-quiz-before) at the end of this page.

A few words used below: **dbt** builds views and tables from SQL files called **models**; a **view** stores no rows and runs its query each time it is read; a **table** stores its rows; a **reconciliation** compares numbers of a built table with the same numbers computed from the source.

**1.** *(review: 'dbt: SQL as code')* That page listed what `orbit.star.build` did that the first dbt project did not do yet. What was on the list?

- A. Building the views of the staging layer
- B. Primary and foreign keys, and the reconciliation with the shop that stops a wrong build; also one transaction for all six tables
- C. Computing the holidays of the calendar
- D. Reading the password from `.env`

**Your answer:**

**2.** *(review: 'dbt: SQL as code')* What does `POSTGRES_DB=orbit_copy uv run dbt build --project-dir warehouse --profiles-dir warehouse` do?

- A. It builds the project into the database `orbit_copy`: `profiles.yml` reads the database's name with `env_var('POSTGRES_DB', 'orbit')`, and a variable set in the shell wins over the `.env` file
- B. It copies the database `orbit` into `orbit_copy`, then builds
- C. It builds into `orbit` and writes a copy of the SQL into `orbit_copy`
- D. Nothing: dbt ignores environment variables

**Your answer:**

**3.** *(review: 'Rebuild everything or only what is new?')* For events that arrive late (a phone sends them days afterwards), which design did the lab recommend when those events become models of the product?

- A. Append the rows whose `event_time` is newer than the newest one in the table
- B. A merge with a lookback window of 3 days, and nothing else
- C. A merge on the event's id with a watermark on `loaded_at` (the moment each row landed, written once by the loader), a summary that recomputes every day that received a new row, a count of rows that land later than expected, and a full refresh at the weekend
- D. A view, because it is always up to date

**Your answer:**

**4.** *(review: 'Rebuild everything or only what is new?')* An incremental model has the default setting `on_schema_change: ignore`. Someone adds a column to its SELECT. What happens on the next incremental run?

- A. The new column is quietly left out of the table, which already exists
- B. dbt stops with an error
- C. dbt drops the table and builds it again with the new column
- D. The new column is added and filled for all old rows

**Your answer:**

**5.** *(review: 'History: slowly changing dimensions')* The current version of each person in the customer history ends at 9999-12-31, not at NULL (empty). Why?

- A. With NULL, the rule `valid_from <= t AND t < valid_to` is "unknown" for every current version and drops it: on a copy with NULL ends it found a version for 276 of the 99,441 orders; with a real far date the rule works unchanged on every row
- B. PostgreSQL cannot store NULL in a timestamp column
- C. 9999-12-31 takes less space on disk
- D. NULL would make the table's primary key fail

**Your answer:**

**6.** *(review: 'History: slowly changing dimensions')* A person's address changed at 13 September 2017, 14:55:27, so one version ends and the next starts at exactly that moment. Which version does an order placed at exactly that moment belong to?

- A. Both: it is counted twice
- B. Neither: it falls between the two
- C. The new one only: a version is true from `valid_from` included to `valid_to` excluded (a half-open range), so every moment has exactly one version
- D. The old one only, because it was there first

**Your answer:**

**7.** *(review: 'dbt: SQL as code')* The command `compare` of `orbit.pipelines.warehouse` checks the dbt tables against the Python ones with `EXCEPT ALL` in both directions. Why `EXCEPT ALL` and not `EXCEPT`?

- A. `EXCEPT` is not supported by PostgreSQL
- B. `EXCEPT ALL` is faster
- C. `EXCEPT ALL` also compares the column types
- D. `EXCEPT` removes duplicates first, so a table with a row twice and a table with it once would look equal; `EXCEPT ALL` counts copies

**Your answer:**

**8.** *(review: 'Tests for machine learning code')* 4 of the 96,470 orders are farther than the 4,500 km a parcel can travel inside Brazil. Why did the data test allow "at most 0.01% of the orders outside the limits" instead of "no order outside the limits"?

- A. Because the far orders are right
- B. "No order outside" would fail from the first day on data a test cannot fix, and a test that is red from the first day is ignored; "anything goes" would miss the day a bug makes thousands of distances impossible, so the limit allows a small measured share
- C. Because 0.01% is the standard limit of every data test
- D. Because the test was too slow on all orders

**Your answer:**

**9.** *(review: 'Code review: find the bugs')* What is a **silent bug**, and why does it matter most in a review?

- A. A bug that makes the program crash at night, when nobody watches
- B. A bug that makes no noise: the program runs to the end, every line does what it says, and the number it prints is wrong; nothing goes red, so a reader has to find it
- C. A bug in a comment
- D. A bug that a test has already found

**Your answer:**

**10.** *(review: 'Airflow: the first DAG')* `pipelines/dags/nightly.py` imports only Airflow and Orbit's small module of steps at its top, not pandas or DuckDB. Why?

- A. Airflow forbids pandas in DAG files
- B. pandas does not work inside Airflow tasks
- C. The tasks run faster without pandas
- D. The dag-processor reads every DAG file again every 30 seconds: with the light imports a read took 22.0 ms, with `duckdb`, `pandas` and `pyarrow` at the top 476.7 ms, and it pays that every time

**Your answer:**

**Done?** Check yourself in [Answers: quiz before](#answers-quiz-before), then come back and read the theory.

## Theory

What can go wrong in a build, and the three kinds of check that catch it; data tests and what they print; contracts and constraints, and what each catches; why the links between tables are tests; unit tests; snapshots, compared with the history of phase 12; what the checks cost; and what they change for a reviewer. Every number comes from a copy of the shop's database on this server, with the commands of the practice.

### 1. What can go wrong, and three kinds of check

A build can go wrong in three different ways, and each needs its own check. Think of a bakery that sends cakes to a café every morning:

| What goes wrong | In the bakery | In our dbt project | The check | When dbt runs it |
|---|---|---|---|---|
| **The recipe is wrong** | the new recipe forgets the sugar | a model's SQL has a mistake in its logic, such as a payment type counted twice in `credit_card+voucher+voucher` | **unit test**: bake the recipe with a few weighed ingredients and compare with the cake you expect | before the model is built |
| **The cake has the wrong shape** | it comes out square, and the café's boxes are round | a column renamed, dropped or given another type, a key that repeats | **contract**, with its **constraints**: the tin fixes the shape | before and while the table is built |
| **Today's ingredients are bad** | the eggs were off | the data of the night: an order whose customer is missing, money that no longer adds up to the shop's | **data test**: taste every batch before it leaves | after the table is built |

Each check is cheap where it belongs and blind elsewhere. A unit test uses made-up rows, so it never sees tonight's data. A contract knows the shape, not the values. A data test sees the real rows, but only after the table exists.

All three live in the `.yml` files next to the models, and `dbt build` runs them in the order of the graph: for each model, its unit tests, then the model (with its contract), then its data tests; a model whose check fails stops everything built from it. Our project after this page:

| What | How many | Where |
|---|---|---|
| models | 18 (one more: the ephemeral model of the snapshot, part 6) | `models/` |
| data tests | 20: 7 relationships, 4 accepted values, 8 unique and not-null, 1 reconciliation | `models/marts/_marts.yml`, `models/intermediate/_intermediate.yml`, `tests/` |
| contracts | 6: every mart | `models/marts/_marts.yml` |
| unit tests | 2 | `models/intermediate/_intermediate.yml` |
| snapshots | 1: the customers' addresses | `snapshots/customer_addresses_snapshot.yml` |

`dbt build` now runs 40 **nodes** (dbt's word for each thing it runs: a model, a test, a snapshot) instead of 17: `Found 18 models, 20 data tests, 1 snapshot, 7 sources, 483 macros, 2 unit tests`.

### 2. Data tests: a query that looks for bad rows

A **data test** in dbt is a SELECT that returns the **bad rows**. The test passes when the query returns nothing. That is the whole idea; everything else is convenience.

**Generic tests** are tests written once and used by name on any column. dbt comes with four:

| Test | It fails when | Ours |
|---|---|---|
| `unique` | a value appears twice | `order_id` in `int_orders_enriched` and `int_payments_rolled_up_to_orders`, `customer_unique_id` in `int_customers_latest_address` |
| `not_null` | a value is empty | the same columns, `customer_unique_id` of the orders, and `category_portuguese` with a threshold (below) |
| `relationships` | a value is missing from a column of another table | the 7 keys of the fact table: customer, product, seller, profile and three dates |
| `accepted_values` | a value is not in a given list | the 27 states of Brazil (customers and sellers), the 8 order statuses, the weekdays 1 to 7 |

In YAML a test is one line under a column. Since dbt 1.10.5 the inputs of a test go under `arguments:` (the form the docs ask for):

```yaml
- name: seller_id
  data_type: text
  constraints: [{type: not_null}]
  data_tests:
    - relationships:
        arguments: {to: ref('dim_seller'), field: seller_id}
```

What dbt sends to PostgreSQL for it (from `target/compiled/`): the fact rows whose seller has no partner in `dim_seller`.

```sql
with child as (
    select seller_id as from_field
    from "orbit"."analytics"."fact_order_items"
    where seller_id is not null
),
parent as (
    select seller_id as to_field
    from "orbit"."analytics"."dim_seller"
)
select from_field
from child
left join parent on child.from_field = parent.to_field
where parent.to_field is null
```

Note `where seller_id is not null`: a relationships test skips empty values, as a foreign key does. That is why `delivered_date_key`, empty for the 2,454 items never delivered, passes its test. Where empty is wrong, add `not_null` (or a constraint, part 3).

**A singular test** is one `.sql` file in `tests/` with any SELECT you like; it fails when the SELECT returns rows. Ours, [`star_reconciles_with_the_shop.sql`](../../warehouse/tests/star_reconciles_with_the_shop.sql), is the reconciliation of `build.py`: the same seven pairs (items, revenue, freight, orders with items, people, products, sellers), and it returns the pairs that **disagree**, with both numbers. The shop's side reads the sources directly, not the staging views, so that a mistake in a staging model cannot hide itself by changing both sides.

**What a failing test looks like.** In a copy of the database we deleted the busiest seller (2,033 items) from `analytics.dim_seller` and ran `dbt test`:

```
7 of 8 FAIL 2033 relationships_fact_order_items_seller_id__seller_id__ref_dim_seller_  [FAIL 2033 in 0.23s]
8 of 8 FAIL 1 star_reconciles_with_the_shop .................................... [FAIL 1 in 0.45s]
Done. PASS=6 WARN=0 ERROR=2 SKIP=0 NO-OP=0 REUSED=0 TOTAL=8
```

The number after FAIL is the count of bad rows: 2,033 fact rows point to a seller that is gone, and one pair of the reconciliation disagrees. `dbt test` ended with exit code 1 (the number a program returns: 0 means success), so a scheduler such as Airflow sees the failure.

**Keeping the bad rows: `store_failures`.** With `--store-failures` (or `+store_failures: true` in the project), dbt saves each test's bad rows in a table of the schema `analytics_dbt_test__audit` and prints the query to read them. The reconciliation's table said exactly what was wrong:

```
  what   | star | shop | difference
---------+------+------+------------
 sellers | 3094 | 3095 |         -1
```

It made one table per test it ran (8 tables, 6 of them empty), and replaces them on every run. We leave it off in the project and use it when a test fails: the tables cost a write per test on every build.

**Severity: stop or warn.** Every test has a **severity**. `error` (the default) makes the node fail: `dbt build` reports an error, skips everything built from that table, and ends with exit code 1. `warn` prints a warning and goes on, with exit code 0. Two thresholds refine it: `warn_if` and `error_if` compare the number of bad rows with a condition (the default for both is `!= 0`, "any bad row"). Our only threshold is on `dim_product.category_portuguese`: 610 products have no category today, and that is normal; many more means that the shop's product feed lost its categories:

```yaml
- not_null:
    config:
      severity: error
      warn_if: ">700"
      error_if: ">3000"
```

We emptied the category of 200 more products in a copy, then of 3,000 more:

```
1 of 3 WARN 810 not_null_dim_product_category_portuguese .... [WARN 810 in 0.14s]
  Got 810 results, configured to warn if >700          (exit code 0)
1 of 3 FAIL 3810 not_null_dim_product_category_portuguese ... [FAIL 3810 in 0.23s]
  Got 3810 results, configured to fail if >3000        (exit code 1)
```

Choose the limits from what you measured, as 'Tests for machine learning code' did: a test that is red from the first day gets ignored, and one that allows anything protects nothing. (`dbt build --warn-error` turns every warning into an error, for a check that must be strict.)

**Repairing.** `dbt build --select dim_seller+` rebuilt `dim_seller` and ran everything that depends on it, here its own test, the relationships test of the fact table and the reconciliation (4 nodes, 1.17 s), and all passed again. A test that reads two tables depends on both, so `+` after a dimension's name brings in the tests that compare the fact table with it.

### 3. Contracts and constraints: the shape of a table

A **model contract** is a promise about the **shape** of a model: these columns, with these names and these types. dbt's docs compare it with the structure of an API's answer (an API is the way one program asks another for data), the part that other programs build on. With `contract: {enforced: true}`, every column must be listed with a `data_type`, and dbt changes how it builds the table:

1. **The preflight check.** Before building, dbt runs the model's SELECT with `where false limit 0` (no rows, only the column types) and compares the columns with the contract: the names and the types, in any order. A difference stops the model with an error, **before anything is created**.
2. **The table is made from the contract**: `create table ... (customer_unique_id text primary key, zip_code_prefix text not null, ...)` with the columns in the contract's order, then `insert into ... select ...`. That is why our build log now says `INSERT 0 96096` where it said `SELECT 96096`.

A **constraint** is a rule in that `create table` that PostgreSQL enforces on every row it stores. dbt's docs list `not_null`, `unique`, `primary_key`, `foreign_key` and `check`, and say that PostgreSQL enforces all five ("most platforms only enforce `not_null`", in the words of the docs). Constraints work only on tables (and incremental models), never on views. Ours repeat the keys of `build.py`: a primary key on each dimension's key, the key of two columns `(order_id, order_item_id)` on the fact table (written at the level of the model, because it spans two columns), `not null` exactly where `build.py` has it, `unique (full_date)` on the calendar and `unique (order_status, payment_types, paid_in_installments)` on the profiles. `compare` still says all six tables are equal to `star`'s, row for row and type for type.

**What a constraint does that a test cannot: stop the bad table before readers see it.** We put a fan-out into a copy of the project: `fact_order_items.sql` joined the payments themselves instead of the rolled-up view (`join stg_shop__order_payments as pay on pay.order_id = i.order_id`). With the contract:

```
1 of 9 ERROR creating sql table model analytics.fact_order_items .... [ERROR in 0.35s]
2 of 9 SKIP test relationships_fact_order_items_customer_unique_id ... [SKIP]
...
  duplicate key value violates unique constraint "fact_order_items__dbt_tmp_pkey"
  DETAIL:  Key (order_id, order_item_id)=(00bd50cdd31bd22e9081e6e2d5b3577b, 1) already exists.
Done. PASS=0 WARN=0 ERROR=1 SKIP=8
```

The INSERT failed inside the transaction, so the new table was never swapped in: `analytics.fact_order_items` still had its 112,650 rows. The same bug with the contract switched off (`enforced: false`, so no constraints):

```
1 of 9 OK created sql table model analytics.fact_order_items .... [SELECT 117601 in 1.83s]
... 7 relationships tests: PASS
9 of 9 FAIL 4 star_reconciles_with_the_shop ...................... [FAIL 4 in 0.54s]
```

| what | star | shop | difference |
|---|---|---|---|
| items | 117,601 | 112,650 | 4,951 |
| revenue (sum of price) | 14,209,115.34 | 13,591,643.70 | 617,471.64 |
| freight (sum of freight_value) | 2,357,428.51 | 2,251,909.54 | 105,518.97 |
| orders with items | 98,665 | 98,666 | −1 |

The test found it, with the size of the damage, but **after** the wrong table had replaced the right one: a report reading at that moment would show 617,471.64 reais too much. (The −1 is the one order without a payment, lost by the inner join.) The seven relationships tests passed: every key still pointed to a real row. Only the key constraint and the reconciliation can see a fan-out.

**What a contract catches that tests do not: a change of shape.** In another copy, `price` became `i.price::float` and `freight_value` was renamed `freight`. The build stopped before creating anything:

```
This model has an enforced contract that failed.
| column_name   | definition_type | contract_type | mismatch_reason       |
| ------------- | --------------- | ------------- | --------------------- |
| freight       | DECIMAL         |               | missing in contract   |
| freight_value |                 | DECIMAL       | missing in definition |
| price         | FLOAT           | DECIMAL       | data type mismatch    |
```

No data test is about the name or the type of a column: a float `price` keeps the same values, and a renamed column breaks only the reports that read it, next Monday.

**What a contract does not check.** dbt compares families of types, not their details. Its docs say it "will not compare granular details such as size, precision, or scale". We read how dbt-postgres names the types: `smallint` and `integer` are both `INTEGER` to it, `text` and `varchar` both `STRING`, while `bigint` is `LONGINTEGER` and `float` is `FLOAT`. Two experiments showed what that means:

- `order_item_id` without its `::smallint` (an `integer`): the contract passed, and the table still got `smallint`, because it is created from the contract.
- `i.price * 1.004 as price`: a `numeric` like the contract's `numeric(10, 2)`, so the contract passed; the column kept its `(10, 2)` and the values were rounded into it. The reconciliation caught it: revenue 13,646,079.97 against 13,591,643.70, a difference of 54,436.27.

So, side by side:

| A mistake | Contract and constraints | Data tests |
|---|---|---|
| a column renamed or dropped, a type of another family | **stops it before building** | nothing, until a report breaks |
| a key twice, an empty key (a fan-out, a bad join) | **stops it while inserting**; the old table stays | finds it after the swap, with the number of bad rows |
| a fact row whose customer is missing from `dim_customer` | only with a foreign key (part 4) | **relationships test** |
| a value outside a list (a state `XX`) | only with a `check` constraint | **accepted values** |
| money that no longer adds up to the shop's, a precision lost | nothing | **reconciliation** |
| "a few empty categories are fine, thousands are not" | nothing (a constraint is all or nothing) | **thresholds** with `warn_if`, `error_if` |

The rule we follow: **what PostgreSQL can enforce on one table goes into the contract; what needs another table, a sum or a threshold is a test.** dbt's docs say the same: a constraint guarantees the rule at build time and "probably requires less compute" than the test it replaces, if the database enforces it and the model is a table with a full contract.

Two smaller facts. The constraint names carry `__dbt_tmp` (`dim_customer__dbt_tmp_pkey`), because the table is created under its temporary name and renamed; PostgreSQL picks another name (`..._pkey1`) on the next build when the old one is still taken. Do not give constraints fixed names: the old and the new table would both need it at the moment of the swap. And a contract is not checked on views; ours are tables.

### 4. Why the links between tables are tests, not foreign keys

PostgreSQL enforces foreign keys, and dbt 1.9 and later can write them (`type: foreign_key`, `to: ref('dim_customer')`, `to_columns: [customer_unique_id]`); dbt even adds the arrow from `dim_customer` to the fact table. So why are our seven links relationships tests? We tried one in a copy of the project and found two costs:

1. **Rebuilding a dimension alone drops the key from the fact table, without a word.** dbt replaces a table by renaming the old one to `dim_customer__dbt_backup` and then running `drop table ... cascade`. CASCADE also drops whatever depends on the old table, and the fact table's foreign key depends on it. After `dbt run --select dim_customer` the fact table had no foreign key left, and the run said `PASS=1`. The guarantee disappeared on the first partial build.
2. **It is checked row by row while the fact table is filled.** The fact table took 2.69 s with the key against 2.06 s without (one run each); 'A star schema for the shop' measured the same effect for seven keys (3.5 to 3.8 s against 1.2 to 1.3 s) and added its keys after the insert, which dbt's contract cannot do.

A relationships test checks the same rule every time the fact table or the dimension is built, cannot be dropped by a cascade, and says how many rows are orphans and which ones. The price: it runs after the swap. For a star rebuilt whole every night, and checked by the reconciliation too, we take that price. (`build.py` keeps its foreign keys: it builds all six tables in one transaction and adds the keys at the end.)

### 5. Unit tests: the logic, on made-up rows

A **unit test** in dbt (dbt 1.8 and later) gives one model a few made-up input rows, runs its SQL on them, and compares the output with the rows you expect. It checks **logic**, not data: the same idea as the unit tests of 'Test the pipeline', applied to a SELECT. dbt replaces each `ref()` of the model with the made-up rows, so the real data is never read; its docs only ask that the model's direct parents exist in the database (for their column types).

Ours check two rules that real data might not show on a given night:

```yaml
unit_tests:
  - name: payments_roll_up_into_one_row_per_order
    model: int_payments_rolled_up_to_orders
    given:
      - input: ref('stg_shop__order_payments')
        rows:
          - {order_id: a, payment_sequential: 1, payment_type: voucher, payment_installments: 1}
          - {order_id: a, payment_sequential: 2, payment_type: credit_card, payment_installments: 3}
          - {order_id: a, payment_sequential: 3, payment_type: voucher, payment_installments: 1}
          - {order_id: b, payment_sequential: 1, payment_type: boleto, payment_installments: 1}
    expect:
      rows:
        - {order_id: a, payment_types: credit_card+voucher, paid_in_installments: true}
        - {order_id: b, payment_types: boleto, paid_in_installments: false}
```

The second, `address_since_is_the_start_of_the_latest_version`, checks the history rule of part 6 on a person who moved from São Paulo to Rio and back (an ephemeral model's input must be written as SQL, `format: sql`, a rule of dbt's).

**A unit test failing.** In a copy, `string_agg(distinct payment_type, ...)` lost its `distinct`:

```
1 of 29 FAIL 1 int_payments_rolled_up_to_orders::payments_roll_up_into_one_row_per_order  [FAIL 1 in 0.18s]
2 of 29 SKIP relation analytics_intermediate.int_payments_rolled_up_to_orders .. [SKIP]
...
actual differs from expected:
@@ ,order_id ,payment_types                                  ,paid_in_installments
→  ,a        ,credit_card+voucher→credit_card+voucher+voucher ,True
Done. PASS=0 WARN=0 ERROR=1 SKIP=28
```

It ran **before** the model, in 0.18 s, and nothing downstream was built: the 28 other nodes were skipped. A unit test is the cheapest check of all and the earliest, and it never sees the data, so it cannot replace the data tests. dbt's docs recommend running unit tests only in development and in CI (the automatic checks of a proposed change, 'CI/CD for data'), because their inputs never change: a production build can leave them out with `--exclude-resource-type unit_test`.

### 6. Snapshots: dbt keeps the history

`dim_customer` keeps one address per person, the latest; when someone moves, the old address is overwritten (type 1). 'History: slowly changing dimensions' kept every address with Python (`orbit.star.scd`). dbt has a tool for this, the **snapshot**: a table in which dbt keeps the history of rows that change. Each run (`dbt snapshot`, or `dbt build`, which includes snapshots) compares today's rows with the table it keeps:

- a new person gets a row;
- a person whose tracked columns changed gets a **new row**, and the old row is **closed** (its `dbt_valid_to` is set);
- a person who did not change is left alone.

That is a slowly changing dimension of type 2, kept by dbt. Ours, [`customer_addresses_snapshot.yml`](../../warehouse/snapshots/customer_addresses_snapshot.yml):

```yaml
snapshots:
  - name: customer_addresses_snapshot
    relation: ref('int_customer_addresses_as_of')
    config:
      schema: "{{ var('snapshot_schema', 'snapshots') }}"   # analytics_snapshots
      unique_key: customer_unique_id
      strategy: check
      check_cols: [zip_code_prefix, city, state]
      updated_at: address_since
      dbt_valid_to_current: "'9999-12-31'::timestamp"
      hard_deletes: ignore
```

What each line means:

- **`relation`**: what to copy. Ours is a small **ephemeral** model (dbt never builds it; it pastes its SELECT into the snapshot's query as a CTE, a named sub-query): one row per person with the address of the latest order and `address_since`, the moment that address started, by the rule of `scd.py` (an order whose address differs from the person's order before it starts a version).
- **`unique_key`**: what names one thing whose history we keep: the person. dbt's docs warn that it must really be unique.
- **`strategy`**: how dbt sees that a row changed. **check** compares the columns of `check_cols` with the stored current row. **timestamp** trusts a column `updated_at` that the source changes on every edit, and treats a newer value as a change. We chose check: our rows have no column that moves only when the address moves (the time of the latest order moves with every order, even from the same address), and the tracked columns are the three of `scd.TRACKED`.
- **`updated_at`** with check: the column that gives the moment of a change, so that `dbt_valid_from` is the moment the address started and not the moment the snapshot happened to run.
- **`dbt_valid_to_current`**: what the current row has in `dbt_valid_to`. dbt's default is NULL; we chose 9999-12-31, the open end of `scd.py`, so that the same half-open rule `dbt_valid_from <= t AND t < dbt_valid_to` works on every row.
- **`hard_deletes`**: what to do when a person disappears from the relation: `ignore` (the default, keep the row open), `invalidate` (close it) or `new_record` (add a row marked `dbt_is_deleted`). People do not disappear from the shop's orders.

dbt adds four columns: `dbt_scd_id` (a key for each version), `dbt_updated_at`, `dbt_valid_from` and `dbt_valid_to`. A snapshot is **never rebuilt**: `--full-refresh` leaves it alone, and the history exists only in this table. Drop its schema, and the past is gone for good, which is why it has a schema of its own.

**The first run knows no past.** Built once over all the orders, the snapshot had 96,096 rows, one per person, each with the address the person has now. The 259 earlier addresses of the 252 people who moved are not there: a snapshot records what it **sees**, from the day it starts. Start snapshots early.

**A replay of every night since the shop opened.** To see what a snapshot running every night would have kept, `orbit.pipelines.warehouse replay` runs `dbt snapshot` once per night, from 5 September 2016 to 18 October 2018, each time with the variable `as_of` set to that night: the ephemeral model then sees only the orders placed before it, as the shop looked then. (This is why the relation is ephemeral: a view would keep the SQL of its last build, with no `as_of`.) The replay writes into `analytics_replay`, never into the real history, and then compares with the history `scd.py` builds from every order:

| | every night (774 runs) | every 30 days (27 runs) |
|---|---|---|
| versions in the snapshot | 96,341 | 96,314 |
| versions from `scd.py` (every order) | 96,355 | 96,355 |
| equal in both: person, address, from, to | 96,341 | 96,313 |
| only from `scd.py`: missed by the snapshot | 14 | 42 |
| only in the snapshot | 0 | 1 |
| people who moved / whose history differs | 252 / 14 | 252 / 40 |
| time of one `dbt snapshot` run (median) | 3.53 s | 1.82 s |

Every night, the snapshot kept 96,341 versions, and every one of them is equal to a version of `scd.py`: same person, same address, same start, same end. Nothing exists only in the snapshot. It missed 14 versions of 14 people, and these are the 14 same-day moves of 'History: slowly changing dimensions': a person who ordered from two addresses on one day. A snapshot that runs once a night sees only the last address of each day, and 96,341 is exactly the number that page predicted for a daily snapshot. The nightly replay took 2,864 s for 774 runs (one run reads more orders each night, so the later runs are slower; median 3.53 s, from 1.39 to 6.74 s), with `uv run python -m orbit.pipelines.warehouse replay --every 1`.

The difference is in what each one reads. `scd.py` reads a **feed**: every order, with its moment, so it sees every address, even one that lasted an hour. A snapshot reads a **state**: the table as it is when the snapshot runs. Whatever changed twice between two runs, it sees once. Run every 30 days, it lost 42 versions of 40 people: addresses that began and ended between two runs. One row exists only in the snapshot: a person who moved away and came back between two runs looks as if never moved, so the snapshot holds one long version where `scd.py` holds three.

| | `orbit.star.scd` (phase 12) | dbt snapshot |
|---|---|---|
| reads | every order (a feed of changes) | the current rows (a state), when it runs |
| misses | nothing in the feed | changes that come and go between two runs |
| code, comments included | 777 lines of Python and SQL (MERGE, then INSERT) | 44 lines of YAML and a 54-line model; 15 and 25 lines without comments |
| keys | surrogate key per version and a durable key, from the key map of 'Keys' | `dbt_scd_id` (a hash); no durable key |
| can be rebuilt | yes, from the orders (`--rebuild`) | no: the history is the table |
| checks | one current version per person, no gap or overlap, every order in its version | none of its own: add tests |

When the source has a full history (a log of changes, or every order as here), building the versions from it is more complete. When the source overwrites its rows and keeps no history (a customers table updated in place, a product's price), a snapshot is the only way to keep the past, and it should run at least as often as the rows change.

### 7. What the checks cost

`orbit.pipelines.warehouse cost` runs four dbt commands in turns, 7 times each, and reports the medians from start to finish and dbt's own time (without its start-up):

| what runs | start to finish: median (range) | dbt's own time: median (range) |
|---|---|---|
| `dbt run`: the models only | 7.39 s (6.96 to 8.33) | 4.33 s (4.17 to 4.77) |
| `dbt build` without tests: the models and the snapshot | 7.25 s (7.10 to 7.89) | 4.31 s (4.14 to 4.75) |
| `dbt build`: everything, with 20 data tests and 2 unit tests | 10.03 s (9.55 to 10.54) | 6.83 s (6.38 to 7.58) |
| `dbt test`: the data tests and unit tests alone | 5.38 s (4.94 to 5.87) | 2.28 s (1.99 to 2.52) |

The tests add about 2.5 s of dbt's own time to the build (6.83 s against 4.31 s, 58% more) and 2.8 s from start to finish (38% more). So on our star the tests are about a third of the build's own time. Each command also spends about 3 s starting up (reading the project, connecting to the database), which is why `dbt test` alone takes 5.38 s for 2.28 s of work.

Where the test time goes: `target/run_results.json` (the file where dbt writes how long each node of the last command took) of one `dbt build` says the 20 data tests took 5.28 s added together, the 2 unit tests 1.04 s, and the slowest test, the reconciliation, 0.69 s (it reads four marts and four shop tables). dbt runs 4 queries at once (4 threads), so 5.28 s of tests cost only about 2.5 s of the build.

Contracts cost something too. In a copy of the project with every contract switched off (`sed -i 's/enforced: true/enforced: false/'` on `_marts.yml`, which also drops the constraints), we ran `dbt run` on the two projects in turns, 7 times each, and read `elapsed_time` in `run_results.json`: 3.22 s (3.08 to 3.63) without contracts against 4.26 s (3.81 to 4.45) with them. Nearly all of the difference is the fact table, 1.28 s (1.22 to 1.35) against 2.22 s (1.87 to 2.30): with a contract dbt first creates the empty table with its columns and keys and then inserts the rows, and PostgreSQL checks the primary key of each of the 112,650 rows as it fills the index. One second per build buys a fan-out stopped before a single wrong row reaches the table (part 3).

**At five hundred models.** A project of 500 models owned by several teams needs more than tests:

- **Not every test on every build.** Select by tags (labels you put on models, such as `finance`) or folders (`dbt build --select tag:finance`), and in CI only what a change touches and everything downstream (`state:modified+`, "modified compared with production, and its descendants", 'CI/CD for data'). Unit tests only in development and CI.
- **Tests that mean something.** A unique and a not-null test on each mart's key (or a primary key), a relationships test on each foreign key, a reconciliation for each table that holds money, a threshold where some bad rows are normal. A test that has failed for weeks without anyone fixing it should be fixed or deleted: an ignored red test teaches people to ignore red.
- **Contracts on the models other teams read**, so that a change of shape fails in the producer's build and not in the consumer's report. dbt adds **groups** (models with one owner) and **access** (`private`: only its group may `ref` it; `protected`, the default: the whole project; `public`: other projects too). We tried it: a model marked `private` to a group `finance` made `dbt parse` refuse `int_orders_enriched`'s `ref` to it, "not allowed because the referenced node is private to the 'finance' group". And **model versions** (`ref('dim_customer', v=2)`) let a breaking change of a contracted model live next to the old version while its readers move over.
- **The cost grows with the tests.** Each data test is one more query; on a big warehouse, a test reading a billion-row table is a real bill. Put the expensive ones (reconciliations over everything) on the nightly build, cheap ones on every change, and use `where` (a test config that tests only some rows, such as yesterday's).

### 8. What tests and contracts change for the reviewer

**Code review** is the moment a colleague reads a change before it joins the shared code, usually as a pull request with its diff ('Code review: find the bugs'). Without checks, the reviewer of a dbt change must answer every question by reading SQL: does this join repeat rows? did a column disappear? does revenue still add up? A reviewer who reads 40 lines of SQL in five minutes can miss a fan-out that `build.py`'s reconciliation would have caught in half a second.

With tests and contracts, the machine answers the questions it can, on every change, and the review moves to what only a person can judge:

| The reviewer used to check by reading | Now checked by | The reviewer now asks |
|---|---|---|
| no key repeated, no empty key | constraints, unique and not-null tests | does a new model have its key declared? |
| no column renamed or dropped by accident | the contract | if the contract changed in the diff: is it on purpose, and who reads that column? (a new version?) |
| every fact row has its dimension rows | relationships tests | is a new key column covered by a test? |
| the money still adds up | the reconciliation | did the change touch money? then the reconciliation must cover it |
| the logic of a tricky rule | unit tests | is the new rule's edge case (an empty value, a tie, a return to an old value) in a unit test? |
| — | — | is the grain (what one row means) still what the name says? is the name clear? is the SQL readable? does a test's threshold come from a measurement? |

Two things become visible in the diff that were invisible before. A change of shape shows up as a change of the contract in YAML, so it cannot slip in unnoticed. A weaker check shows up too: a deleted test, `severity: warn` where it was `error`, a raised `error_if`. Those lines deserve the reviewer's first question. The checks do not run themselves on a proposed change yet: 'CI/CD for data' builds every proposed change into a throwaway copy and runs them there before anyone reviews it.

### Key terms

| Term | Meaning |
|---|---|
| **Data test** | A query that returns the bad rows of a built table; it passes when it returns none. dbt runs it after the model is built |
| **Generic test** | A data test written once and used by name on any column: `unique`, `not_null`, `relationships`, `accepted_values` |
| **Singular test** | A data test written as one `.sql` file in `tests/`, for a check no generic test covers (our reconciliation) |
| **Unique and not-null tests** | Fail when a column holds a value twice, or an empty value |
| **Relationships test** | Fails when a column holds a value that is missing from a column of another table: a foreign key checked by a query; empty values are skipped |
| **Accepted-values test** | Fails when a column holds a value outside a given list |
| **Severity** | What a failing test does: `error` (fail the node, skip what depends on it, exit code 1) or `warn` (print a warning and go on) |
| **warn_if, error_if** | Conditions on the number of bad rows that decide between pass, warn and error (`">700"`) |
| **store_failures** | Saves each test's bad rows in a table of the schema `analytics_dbt_test__audit`, to read them later |
| **Model contract** | A promise about a model's shape (its columns, names and types), checked by dbt before it builds the table, with `contract: {enforced: true}` |
| **Preflight check** | dbt's run of a model's SELECT with no rows (`where false limit 0`) to compare its columns with the contract before building |
| **Constraint** | A rule the database enforces on every row it stores: not null, unique, primary key, foreign key, check |
| **Unit test** | Runs one model's SQL on made-up input rows and compares the output with the expected rows, before the model is built |
| **Snapshot** | A table in which dbt keeps the history of changing rows: a new row for every change, the old row closed (a type 2 slowly changing dimension) |
| **Check strategy** | A snapshot's way to see a change: compare the listed columns with the stored current row |
| **Timestamp strategy** | A snapshot's way to see a change: a newer value of an `updated_at` column that the source sets on every edit |
| **dbt_valid_from, dbt_valid_to** | The moments a snapshot row started and stopped being true; the current row has NULL, or the value of `dbt_valid_to_current` |
| **Hard delete** | A row that disappears from the source; `hard_deletes` says whether the snapshot ignores it, closes its row, or adds a deleted row |
| **Code review** | A colleague reads a proposed change (a pull request and its diff) before it joins the shared code |
| **Model access, group** | A group gives models one owner; access (`private`, `protected`, `public`) says who may `ref` a model |
| **Model version** | A second version of a contracted model (`ref('m', v=2)`) that lives next to the old one during a breaking change |

### Common mistakes

- **Trusting a green run without tests.** "It ran" says nothing about the numbers. The fan-out of part 3 built without one error; only a key and a reconciliation saw it.
- **Testing only the marts' keys.** A fan-out makes no key empty and breaks no link: our seven relationships tests passed on 117,601 rows. Compare the money with the source.
- **Thinking a failing test protects the readers.** A data test runs after the table is swapped in. To keep a wrong table out, use a constraint, or build somewhere else first and publish after the tests ('A bad deploy: undo wrong data').
- **Expecting the contract to check precision.** `numeric` matches `numeric(10, 2)`, `integer` matches `smallint`. Test the values.
- **Foreign key constraints on tables that dbt rebuilds one at a time.** `drop ... cascade` of the old dimension removes the key from the fact table, silently.
- **Naming constraints.** The new table and the old one need the name at the same time during the swap.
- **A threshold or severity chosen by feeling.** Measure the normal count first (610 empty categories), then set the limits around it.
- **`relationships` without `not_null` where empty is wrong.** The relationships test skips empty values.
- **Running unit tests in production.** Their inputs never change; run them in development and CI.
- **Starting a snapshot late, or running it rarely.** It sees only what exists when it runs: no past before its first run, and nothing that changed twice between two runs.
- **A `unique_key` that is not unique in a snapshot.** dbt matches stored rows to today's rows by that key; its docs say "it's extremely important to make sure this key is actually unique!". Test the relation's key (ours is unique by construction: one row per person).
- **Dropping the snapshot's schema to "clean up".** A snapshot cannot be rebuilt; its history exists nowhere else.
- **A reviewer who skims the YAML.** A removed test or a contract change is the most important line of a dbt diff.

### Read more

- dbt docs, [*Add data tests to your DAG*](https://docs.getdbt.com/docs/build/data-tests) and [*About data tests property*](https://docs.getdbt.com/reference/resource-properties/data-tests): generic and singular tests, the `arguments:` form.
- dbt docs, [*severity*](https://docs.getdbt.com/reference/resource-configs/severity) and [*store_failures*](https://docs.getdbt.com/reference/resource-configs/store_failures).
- dbt docs, [*Model contracts*](https://docs.getdbt.com/docs/mesh/govern/model-contracts) (with "How are contracts different from tests?"), [*contract*](https://docs.getdbt.com/reference/resource-configs/contract) and [*constraints*](https://docs.getdbt.com/reference/resource-properties/constraints).
- dbt docs, [*Unit tests*](https://docs.getdbt.com/docs/build/unit-tests).
- dbt docs, [*Add snapshots to your DAG*](https://docs.getdbt.com/docs/build/snapshots): strategies, `dbt_valid_to_current`, `hard_deletes`.
- dbt docs, [*Model access*](https://docs.getdbt.com/docs/mesh/govern/model-access) and [*Model versions*](https://docs.getdbt.com/docs/mesh/govern/model-versions): groups, access and versions for big projects.
- The paper of this phase: Maxime Beauchemin, *Functional Data Engineering: a modern paradigm for batch data processing* (2018), an essay on pipelines that can always be run again. On slowly changing dimensions it proposes another tool than a type 2 table changed in place: a full copy of each dimension in a new partition every day, because storage is cheaper than engineers' time. Compare it with the snapshot of part 6: both keep the past; the daily copy is simpler and safe to run again for any day, the snapshot is much smaller (one row per change instead of one row per person per day).

## Practice

Everything runs in one **terminal** (the text window where you type commands), in the project folder: `cd ~/orbit`. No graphics card and no network are needed; the database container must be running, and the dbt project must have been built once ('dbt: SQL as code'). **dbt** is the tool that builds tables from SQL files; its project is in `warehouse/`. This practice changes only dbt's schemas in the shop's database: it rebuilds `analytics` (and breaks and repairs two of its tables on purpose), and creates `analytics_snapshots` (the history of addresses), `analytics_replay` (the replayed history of step 6) and `analytics_dbt_test__audit` (the stored failures of step 2). It never changes the shop's tables in `public`. The broken copies of the project go into `/tmp`. To undo the new schemas at the end:

```bash
docker exec -it orbit-postgres psql -U orbit -d orbit -c "DROP SCHEMA IF EXISTS analytics_snapshots, analytics_replay, analytics_dbt_test__audit CASCADE;"
rm -rf /tmp/orbit-173-fanout /tmp/orbit-173-shape
```

### 1. Build with the checks (2 min)

Open [`warehouse/models/marts/_marts.yml`](../../warehouse/models/marts/_marts.yml) (the contracts, constraints and tests of the six marts), [`warehouse/tests/star_reconciles_with_the_shop.sql`](../../warehouse/tests/star_reconciles_with_the_shop.sql) (the reconciliation) and [`warehouse/models/intermediate/_intermediate.yml`](../../warehouse/models/intermediate/_intermediate.yml) (tests of the views and the two unit tests). A **contract** is the promise of a table's columns and types, with keys that PostgreSQL enforces; a **data test** is a query that returns bad rows; a **unit test** runs a model on made-up rows. Then build: `dbt build` runs the unit tests, the models, the data tests and the snapshot, in the order of the graph. `--project-dir` says where the project is, `--profiles-dir` where the connection settings are; the password comes from your `.env`:

```bash
uv run dbt build --project-dir warehouse --profiles-dir warehouse
uv run python -m orbit.pipelines.warehouse compare
```

What we got (shortened):

```
Found 18 models, 20 data tests, 1 snapshot, 7 sources, 483 macros, 2 unit tests
8 of 40 PASS int_payments_rolled_up_to_orders::payments_roll_up_into_one_row_per_order  [PASS in 0.63s]
11 of 40 OK created sql view model analytics_intermediate.int_payments_rolled_up_to_orders  [CREATE VIEW in 0.22s]
19 of 40 PASS unique_int_orders_enriched_order_id .............................. [PASS in 0.22s]
27 of 40 OK snapshotted analytics_snapshots.customer_addresses_snapshot ........ [SELECT 96096 in 0.80s]
...
40 of 40 PASS star_reconciles_with_the_shop .................................... [PASS in 0.59s]
Finished running 1 snapshot, 6 table models, 20 data tests, 2 unit tests, 11 view models in 0 hours 0 minutes and 6.78 seconds (6.78s).
Done. PASS=40 WARN=0 ERROR=0 SKIP=0 NO-OP=0 REUSED=0 TOTAL=40
...
All six tables are equal, row for row.
```

Read the order: the unit test of a model before the model, the data tests of a model right after it, the reconciliation last, because it reads four marts. The tables say `INSERT 0 ...` now: with a contract, dbt creates each table from the contract (with its keys) and then inserts the rows. `compare` still finds the six tables equal to the Python build's, with the same types. To see the keys PostgreSQL now enforces:

```bash
docker exec orbit-postgres psql -U orbit -d orbit -c "\d analytics.fact_order_items"
```

### 2. Break a mart, read the failures, repair it (2 min)

A **data test** is a query that returns bad rows. Delete the busiest seller from dbt's seller table (only dbt's copy in `analytics`, which dbt rebuilds anyway), run the tests of the fact table, and keep their bad rows with `--store-failures`:

```bash
docker exec orbit-postgres psql -U orbit -d orbit -c "DELETE FROM analytics.dim_seller WHERE seller_id = '6560211a19b47992c3666cc44a7e94c0'"
uv run dbt test --project-dir warehouse --profiles-dir warehouse --select fact_order_items --store-failures
echo "exit code: $?"
docker exec orbit-postgres psql -U orbit -d orbit -c "SELECT * FROM analytics_dbt_test__audit.star_reconciles_with_the_shop"
```

`--select fact_order_items` with `dbt test` picks the 8 tests attached to the fact table (the 7 relationships tests and the reconciliation, which reads it). You should see `FAIL 2033` for the seller's relationships test, `FAIL 1` for the reconciliation, `exit code: 1`, and the stored row `sellers | 3094 | 3095 | -1`. Each failing test also prints the query that reads its stored rows; run the one of the relationships test to see the 2,033 orphan seller ids. Now repair: `dim_seller+` means the seller table and everything that depends on it, its tests included:

```bash
uv run dbt build --project-dir warehouse --profiles-dir warehouse --select dim_seller+
```

```
1 of 4 OK created sql table model analytics.dim_seller ......................... [INSERT 0 3095 in 0.19s]
3 of 4 PASS relationships_fact_order_items_seller_id__seller_id__ref_dim_seller_  [PASS in 0.44s]
2 of 4 PASS dim_seller_state_is_a_brazilian_state .............................. [PASS in 0.46s]
4 of 4 PASS star_reconciles_with_the_shop ...................................... [PASS in 0.71s]
```

### 3. Stop or warn (1 min)

The **severity** of a test decides whether it stops the build (error) or only warns. The test on `category_portuguese` warns above 700 empty values and fails above 3,000; today 610 are empty. Empty 200 more, test, then 3,000 more, test, then rebuild the table:

```bash
docker exec orbit-postgres psql -U orbit -d orbit -c "UPDATE analytics.dim_product SET category_portuguese = NULL WHERE product_id IN (SELECT product_id FROM analytics.dim_product WHERE category_portuguese IS NOT NULL ORDER BY product_id LIMIT 200)"
uv run dbt test --project-dir warehouse --profiles-dir warehouse --select dim_product; echo "exit code: $?"
docker exec orbit-postgres psql -U orbit -d orbit -c "UPDATE analytics.dim_product SET category_portuguese = NULL WHERE product_id IN (SELECT product_id FROM analytics.dim_product WHERE category_portuguese IS NOT NULL ORDER BY product_id LIMIT 3000)"
uv run dbt test --project-dir warehouse --profiles-dir warehouse --select dim_product; echo "exit code: $?"
uv run dbt build --project-dir warehouse --profiles-dir warehouse --select dim_product
```

First `WARN 810 ... Got 810 results, configured to warn if >700` with exit code 0, then `FAIL 3810 ... configured to fail if >3000` with exit code 1, then the rebuilt table passes again.

### 4. A bug in the code: the key stops it, the test only reports it (2 min)

Now a mistake in a model, the kind a pull request (a proposed change to the code) brings. Copy the project to `/tmp` (so the real files stay as they are) and make `fact_order_items` join the payments themselves, a fan-out (a join that repeats rows: an item paid in two parts appears twice) (`sed -i` edits a file in place; `/a` appends the line after the matching one):

```bash
cp -r warehouse /tmp/orbit-173-fanout
sed -i "/^join {{ ref('int_orders_enriched') }}/a join {{ ref('stg_shop__order_payments') }} as pay on pay.order_id = i.order_id" /tmp/orbit-173-fanout/models/marts/fact_order_items.sql
diff warehouse/models/marts/fact_order_items.sql /tmp/orbit-173-fanout/models/marts/fact_order_items.sql
uv run dbt build --project-dir /tmp/orbit-173-fanout --profiles-dir warehouse --select fact_order_items+
docker exec orbit-postgres psql -U orbit -d orbit -c "SELECT count(*) FROM analytics.fact_order_items"
```

The primary key stops the insert: `duplicate key value violates unique constraint "fact_order_items__dbt_tmp_pkey"` (or `..._pkey1`, see part 3), `ERROR=1 SKIP=8`, and the table readers see still has **112,650** rows. Now switch the fact table's contract off in the copy (its constraints go with it) and build again; `0,/.../s//.../` changes only the first match in the file, which is the fact table's:

```bash
sed -i '0,/enforced: true/s//enforced: false/' /tmp/orbit-173-fanout/models/marts/_marts.yml
uv run dbt build --project-dir /tmp/orbit-173-fanout --profiles-dir warehouse --select fact_order_items+ --store-failures
docker exec orbit-postgres psql -U orbit -d orbit -c "SELECT * FROM analytics_dbt_test__audit.star_reconciles_with_the_shop"
```

This time the table is replaced with 117,601 rows (`SELECT 117601`), the seven relationships tests pass, and only the reconciliation fails, with 4 rows: 4,951 items, 617,471.64 reais of revenue and 105,518.97 of freight too many, and one order lost. Put the right table back with the real project:

```bash
uv run dbt build --project-dir warehouse --profiles-dir warehouse --select fact_order_items+
```

### 5. The contract checks the shape; the unit test checks the logic (1 min)

A second copy. Turn `price` into a float and rename `freight_value`, then, in the same copy, remove the `distinct` that the payment rule needs:

```bash
cp -r warehouse /tmp/orbit-173-shape
sed -i 's/^    i.price,$/    i.price::float as price,/; s/^    i.freight_value$/    i.freight_value as freight/' /tmp/orbit-173-shape/models/marts/fact_order_items.sql
uv run dbt build --project-dir /tmp/orbit-173-shape --profiles-dir warehouse --select fact_order_items
sed -i 's/string_agg(distinct payment_type/string_agg(payment_type/' /tmp/orbit-173-shape/models/intermediate/int_payments_rolled_up_to_orders.sql
uv run dbt build --project-dir /tmp/orbit-173-shape --profiles-dir warehouse --select int_payments_rolled_up_to_orders
```

The first build stops with `This model has an enforced contract that failed` and the table of part 3: `freight` missing in the contract, `freight_value` missing in the definition, `price` FLOAT against DECIMAL. Nothing was created. The second stops at the unit test, `credit_card+voucher→credit_card+voucher+voucher`, and skips the model itself: the view was not even replaced.

### 6. The snapshot, and a replay of every night (2 min)

A **snapshot** is the table where dbt keeps the history of changing rows. Step 1 created it, once, over all orders: one row per person. Then replay it: `replay --every 30` runs `dbt snapshot` once every 30 days from September 2016 to October 2018, each run seeing only the orders placed before its night, into the schema `analytics_replay`, and compares the result with the history of `orbit.star.scd` (27 runs; about 50 s on our server):

```bash
docker exec orbit-postgres psql -U orbit -d orbit -c "SELECT count(*), count(DISTINCT customer_unique_id), max(dbt_valid_to) FROM analytics_snapshots.customer_addresses_snapshot"
uv run python -m orbit.pipelines.warehouse replay --every 30
```

```
 count | count |        max
-------+-------+---------------------
 96096 | 96096 | 9999-12-31 00:00:00
...
27 runs of dbt snapshot (every 30 days): 50 s in all, median  1.82 s   range  1.26 to  3.23 s per run
versions in the snapshot     96,314
versions from scd.py         96,355
  equal in both              96,313
  only from scd.py (missed)      42
  only in the snapshot            1
people who moved                252
  whose history differs          40
```

Look at one person who moved, in the replayed history:

```bash
docker exec orbit-postgres psql -U orbit -d orbit -c "SELECT zip_code_prefix, city, state, dbt_valid_from, dbt_valid_to FROM analytics_replay.customer_addresses_snapshot WHERE customer_unique_id = '47c1a3033b8b77b3ab6e109eb4d5fdf3' ORDER BY dbt_valid_from"
```

```
 zip_code_prefix |  city   | state |   dbt_valid_from    |    dbt_valid_to
-----------------+---------+-------+---------------------+---------------------
 06624           | jandira | SP    | 2017-08-22 10:14:07 | 2017-09-27 17:59:26
 06634           | jandira | SP    | 2017-09-27 17:59:26 | 9999-12-31 00:00:00
(2 rows)
```

`scd.py`, and the replay of every night, have three versions for this person: 06634 from 2017-08-07 14:14:22 to 2017-08-22 10:14:07, then 06624 until 2017-09-27 17:59:26, then 06634 again, still open. The replay ran on 1 August and on 31 August 2017. On 31 August the person's latest order was already from 06624, so the snapshot never saw the first address: it lasted 15 days, all between two runs. The two versions it did see start at the right moments, because `updated_at: address_since` gives the moment the address started, not the night of the run. Try `d44ccec15f5f86d14d6a2cfa67da1975` too: São Paulo, Navegantes, Aracati, each lasting longer than 30 days, and all three are there.

### 7. What the checks cost, and the tests (1 min)

`cost` runs `dbt run` (models only), `dbt build` without tests, the whole `dbt build` and `dbt test`, in turns, N times each, and prints medians; then the project's tests:

```bash
uv run python -m orbit.pipelines.warehouse cost --runs 7
uv run pytest -q tests/test_warehouse_dbt.py
```

```
dbt run (models only)  start to finish median  7.39 s   range  6.96 to  8.33 s
                       dbt's own time  median  4.33 s   range  4.17 to  4.77 s   (7 runs)
dbt build, no tests    start to finish median  7.25 s   range  7.10 to  7.89 s
                       dbt's own time  median  4.31 s   range  4.14 to  4.75 s   (7 runs)
dbt build (all)        start to finish median 10.03 s   range  9.55 to 10.54 s
                       dbt's own time  median  6.83 s   range  6.38 to  7.58 s   (7 runs)
dbt test (tests only)  start to finish median  5.38 s   range  4.94 to  5.87 s
                       dbt's own time  median  2.28 s   range  1.99 to  2.52 s   (7 runs)
...
20 passed
```

The tests run `dbt parse` (it reads the project without the database) and check that every mart has an enforced contract with a type for every column, that the keys of `build.py` are constraints and no foreign key constraint slipped in, that each of the seven foreign keys of `build.py` is a relationships test, that the reconciliation names the seven checks of `build.py` and reads the sources, the thresholds, the snapshot's settings against `scd.TRACKED`, the two unit tests, and the replay's nights and comparison on small made-up histories.

### What you built

- In [`warehouse/`](../../warehouse/): contracts with keys on the six marts and 12 data tests in [`models/marts/_marts.yml`](../../warehouse/models/marts/_marts.yml); 7 tests and 2 unit tests in [`models/intermediate/_intermediate.yml`](../../warehouse/models/intermediate/_intermediate.yml); the reconciliation [`tests/star_reconciles_with_the_shop.sql`](../../warehouse/tests/star_reconciles_with_the_shop.sql); the ephemeral model [`int_customer_addresses_as_of.sql`](../../warehouse/models/intermediate/int_customer_addresses_as_of.sql) and the snapshot [`snapshots/customer_addresses_snapshot.yml`](../../warehouse/snapshots/customer_addresses_snapshot.yml)
- In [`src/orbit/pipelines/warehouse.py`](../../src/orbit/pipelines/warehouse.py): the commands `cost` and `replay`
- 9 more tests in [`tests/test_warehouse_dbt.py`](../../tests/test_warehouse_dbt.py) (20 in all)

**For the assistant:** public names after this iteration. dbt project `orbit_warehouse` (see 'dbt: SQL as code'), now with `test-paths: ["tests"]`, `snapshot-paths: ["snapshots"]`; marts with `contract: {enforced: true}`, primary keys (fact: `(order_id, order_item_id)`), not-null as `build.py`, `unique (full_date)`, `unique (order_status, payment_types, paid_in_installments)`, no foreign key constraints; data tests: relationships on the 7 fact keys, `dim_customer_state_is_a_brazilian_state`, `dim_seller_state_is_a_brazilian_state`, `dim_date_iso_weekday_is_1_to_7`, `dim_order_profile_order_status_is_known`, `not_null_dim_product_category_portuguese` (warn_if `>700`, error_if `>3000`), unique/not_null on `int_orders_enriched.order_id`, `int_payments_rolled_up_to_orders.order_id`, `int_customers_latest_address.customer_unique_id`, not_null on `int_orders_enriched.customer_unique_id`, singular `star_reconciles_with_the_shop`; unit tests `payments_roll_up_into_one_row_per_order`, `address_since_is_the_start_of_the_latest_version`; ephemeral model `int_customer_addresses_as_of` (var `as_of`); snapshot `customer_addresses_snapshot` (check on zip_code_prefix, city, state; updated_at `address_since`; valid_to current 9999-12-31; schema from var `snapshot_schema`, default `snapshots` → `analytics_snapshots`). `orbit.pipelines.warehouse`: `COST_COMMANDS`, `dbt_elapsed()`, `summary(values)`, `REPLAY_SCHEMA`, `SNAPSHOT`, `replay_nights(first, last, every)`, `HistoryComparison`, `compare_history(snapshot_rows, reference)`, `replay(conn, every)`, CLI `cost [--runs N]`, `replay [--every N]`.

## Quiz after

These questions are about what you built and saw. Write your answer on the **Your answer** line under each question. Answer all 10 first, and only then check them in [Answers: quiz after](#answers-quiz-after) at the end of this page.

Reminder: a **data test** is a query that returns bad rows and passes when it returns none; a **contract** fixes a table's columns and types, checked before the build; a **constraint** is a rule PostgreSQL enforces on every row; a **unit test** runs a model on made-up rows; a **snapshot** keeps the history of changing rows.

**1.** You deleted the busiest seller from `analytics.dim_seller` and ran `dbt test --select fact_order_items`. What did the relationships test on `seller_id` report?

- A. Nothing: relationships tests only run when the fact table is rebuilt
- B. `FAIL 1`: one seller is missing
- C. An error, because the seller's rows were deleted from the fact table too
- D. `FAIL 2033`: the 2,033 fact rows whose seller is no longer in `dim_seller`; the reconciliation failed too, with sellers 3,094 against 3,095

**Your answer:**

**2.** In a copy of the project, `fact_order_items` joined the payments themselves (a fan-out). With the contract enforced, what happened?

- A. The table was replaced with 117,601 rows, and a test reported it afterwards
- B. The INSERT failed on the primary key `(order_id, order_item_id)`, the new table was never swapped in, readers still saw 112,650 rows, and the 8 tests of the fact table were skipped
- C. dbt removed the duplicate rows by itself
- D. The contract's preflight check refused the SQL before it ran

**Your answer:**

**3.** The same fan-out with the contract switched off. Which checks noticed it?

- A. All seven relationships tests
- B. None: the build said PASS everywhere
- C. The unit tests
- D. Only the reconciliation, with 4 rows (4,951 items and 617,471.64 reais too many, one order lost), after the wrong table had already replaced the right one; the seven relationships tests passed

**Your answer:**

**4.** In another copy, `price` became a float and `freight_value` was renamed `freight`. What did dbt do?

- A. It stopped before creating anything: the preflight check (the SELECT run with no rows) found `freight` missing in the contract, `freight_value` missing in the definition, and FLOAT against DECIMAL for `price`
- B. It built the table, and the reconciliation failed
- C. It renamed the column back by itself
- D. It built the table with a float column and printed a warning

**Your answer:**

**5.** `i.price * 1.004 as price` passed the contract, whose type is `numeric(10, 2)`. Why, and what caught it?

- A. dbt compares families of types, not their size or scale: `numeric` matches `numeric(10, 2)`; the table kept `(10, 2)`, the values were rounded into it, and the reconciliation found revenue 54,436.27 too high
- B. The contract was switched off for that model
- C. dbt rounds every number to two decimals before comparing
- D. Nothing caught it

**Your answer:**

**6.** PostgreSQL enforces foreign keys, and dbt can write them. Why are the seven links of the fact table relationships tests instead?

- A. Foreign keys make the fact table larger
- B. dbt-postgres cannot write foreign keys
- C. dbt replaces a dimension by renaming the old table and dropping it with CASCADE, which also drops the fact table's foreign key: after `dbt run --select dim_customer` the key was gone and the run said PASS; and the key was checked row by row while the fact table filled (2.69 s against 2.06 s)
- D. Relationships tests run before the model is built

**Your answer:**

**7.** 810 products had no Portuguese category, and the test has `warn_if: ">700"` and `error_if: ">3000"`. What did `dbt test` do?

- A. It failed, because any empty value is an error
- B. It passed, because 810 is below 3,000
- C. It fixed the 200 products
- D. It printed `WARN 810` and ended with exit code 0: a warning, and the build goes on

**Your answer:**

**8.** The copy whose payment rule lost its `distinct` was built with `--select int_payments_rolled_up_to_orders`. What happened?

- A. The view was replaced, then a data test failed
- B. The unit test ran first, failed (`credit_card+voucher` became `credit_card+voucher+voucher`), and the model itself and everything after it were skipped
- C. The contract caught it
- D. Nothing: the real data has no voucher paid twice

**Your answer:**

**9.** The snapshot replayed every 30 days kept 96,314 versions, `scd.py` 96,355. Why does the snapshot miss versions?

- A. dbt snapshots keep only one version per person
- B. The check strategy ignores the city
- C. A snapshot reads the state of the rows when it runs, so an address that began and ended between two runs is never seen; `scd.py` reads every order
- D. The replay deleted old rows

**Your answer:**

**10.** Why is the snapshot's relation an ephemeral model, `int_customer_addresses_as_of`, and not a view?

- A. Snapshots cannot read views
- B. An ephemeral model is pasted into the snapshot's query when the snapshot runs, so the variable `as_of` of that run takes effect; a view keeps the SQL of its last build
- C. Ephemeral models are faster to store
- D. A view would need a contract

**Your answer:**

**Done?** Check yourself in [Answers: quiz after](#answers-quiz-after).

## Interview questions

After this iteration you can answer these. Pick two, say your answer out loud in under 2 minutes, then compare with the [model answers](#answers-interview-questions) at the end of this page.

A few words appear in almost every question:

- **dbt:** a tool that builds views and tables inside the warehouse from SQL files (models), in the order their references require.
- **Data test, unit test, contract:** a data test is a query that returns the bad rows of a built table; a unit test runs one model on made-up rows; a contract fixes a table's columns and types and lets the database enforce its keys.
- **Snapshot:** a table in which dbt keeps the history of rows that change.

**1. How do you test data transformations?**

*Think of three kinds of mistake (logic, shape, data), where each check runs, and a reconciliation with the source.*

**2. What is the difference between a dbt test and a model contract? When is a constraint better than a test?**

*Think of before and after the swap, shape and values, what PostgreSQL enforces.*

**3. What is a dbt snapshot, and how does it work?**

*Think of type 2, check against timestamp, what a snapshot cannot see, and why it cannot be rebuilt.*

**4. How do you run dbt with 500 or more models?**

*Think of selection, cheap and expensive tests, contracts between teams, groups and versions.*

**5. How do you review a SQL or dbt pull request?**

*Think of the grain, the joins, what the checks already prove, and the YAML lines that weaken them.*

**6. Would you use foreign key constraints in a warehouse that dbt builds?**

*Think of how dbt replaces a table, and of the cost of checking while loading.*

### From the question banks

The folder [questions/](../../questions/) holds three lists of interview questions, with an estimate of how often each one is asked: **AI** (AI engineering), **DE** (data engineering) and **ML** (machine learning engineering). The number is the question's number in its list. This iteration prepares you for the questions below. Ask yourself each one. The last column says where on this page the answer is.

| Bank | Question | Where the answer is |
|---|---|---|
| DE 309 | Tests and contracts in dbt. | [Interview questions 1, 2 and 6](#answers-interview-questions), [Theory, parts 2 to 5](#2-data-tests-a-query-that-looks-for-bad-rows) |
| DE 310 | Snapshots in dbt. | [Interview question 3](#answers-interview-questions), [Theory, part 6](#6-snapshots-dbt-keeps-the-history) |
| DE 328 | Running dbt with 500 or more models. | [Interview question 4](#answers-interview-questions), [Theory, part 7](#7-what-the-checks-cost) |
| DE 329 | Reviewing SQL and dbt code. | [Interview question 5](#answers-interview-questions), [Theory, part 8](#8-what-tests-and-contracts-change-for-the-reviewer) |

## Finish

1. Add a row for this iteration to the [progress table](../README.md#progress), with your two quiz scores and the date, for example:

```
| 173 | [Tests, contracts and snapshots in dbt](phase-15-orchestration-dbt/173-tests-contracts-and-snapshots-in-dbt.md) | Build | 7/10 | 9/10 | 2027-09-22 |
```

2. Add what you measured to the [scoreboard](../../docs/scoreboard.md), with your own numbers from practice steps 4, 6 and 7 (put the next free number in the first column):

```
| N | 173 · Tests, contracts and snapshots in dbt | The dbt project of 171 with enforced contracts on the 6 marts, 20 data tests, 2 unit tests and a snapshot of addresses; 7 runs each, in turns; the snapshot replayed night by night against orbit.star.scd | dbt build with tests: 10.03 s start to finish (9.55-10.54), 6.83 s dbt time; snapshot every night (774 runs): 96,341 versions, all equal to scd.py's, 14 missed; a fan-out stopped by the fact's primary key | dbt build without tests: 7.25 s (7.10-7.89), 4.31 s dbt time; snapshot every 30 days (27 runs): 96,313 equal, 42 missed; orbit.star.scd: 96,355 versions; without the contract the fan-out lands (117,601 rows) and only the reconciliation fails | `uv run python -m orbit.pipelines.warehouse cost --runs 7`; `uv run python -m orbit.pipelines.warehouse replay --every 30` (`--every 1` for every night) |
```

3. Update the counts in the README (how many iterations you have finished, how ready you are for each interview, how far the next milestone is):

```bash
uv run python scripts/build_roadmap.py
```

4. Remove what the practice added (the command at the top of the practice), then save a snapshot of your work in git (the project's history) and upload it. `git status` first: nothing under `warehouse/target/` or `warehouse/logs/` may be in the list (they are in `.gitignore`):

```bash
git status
git add -A
git commit -m "Iteration 173: Tests, contracts and snapshots in dbt"
git push
```

## Answers

Open each part only after you have answered its questions.

### Answers: quiz before

**1. B.** Taught in 'dbt: SQL as code', theory part 6. The first dbt project built the same rows, but nothing in it stopped a wrong build: no keys, no reconciliation, and each table swapped in on its own. This page adds the keys as constraints and the reconciliation as a test; the single transaction stays with `build.py`.
*Why not the others:* A: the staging views were built from the start. C: the macros `easter_sunday` and `black_friday` computed the holidays. D: `profiles.yml` reads every setting from the environment and `.env`.

**2. A.** Taught in 'dbt: SQL as code', theory part 2. `env_var('POSTGRES_DB', 'orbit')` reads the variable, with `orbit` as the default; dbt 1.12 reads `.env` without overriding what the shell already has. This page's numbers were measured that way, in a copy.
*Why not the others:* B: dbt never copies databases. C: the SQL goes to one database, the one in the profile. D: the whole profile is made of environment variables.

**3. C.** Taught in 'Rebuild everything or only what is new?', theory part 7. The watermark on arrival made "what is new" exact (0 missing, 0 twice over 19 nights), and the count and the weekend refresh cover what nobody foresaw. Tests of this page would guard such a model too: a unique test on the event's id catches the copies that append made.
*Why not the others:* A: it missed 23,285 late events. B: it missed the 1,928 events five nights late. D: a view is always fresh but makes every reader pay the whole query.

**4. A.** Taught in 'Rebuild everything or only what is new?', theory part 3. The table already exists, and `ignore` leaves its columns as they are. With a contract, an incremental model must use `append_new_columns` or `fail`, so that a change of shape is never silent.
*Why not the others:* B: that is `on_schema_change: fail`. C: only `--full-refresh` rebuilds the table. D: `append_new_columns` adds the column, but leaves it empty in the old rows.

**5. A.** Taught in 'History: slowly changing dimensions', theory part 3. A comparison with NULL is "unknown", and "unknown" drops the row. Our dbt snapshot sets `dbt_valid_to_current` to the same 9999-12-31 for that reason; dbt's own default is NULL.
*Why not the others:* B: a timestamp column can hold NULL. C: the space is the same. D: `valid_to` is not part of the primary key.

**6. C.** Taught in 'History: slowly changing dimensions', theory part 3. Half-open ranges leave no gap and no overlap. A dbt snapshot closes the old row at the new row's `dbt_valid_from`, which makes its ranges half-open too.
*Why not the others:* A: that happens with closed ranges, both ends included. B: the new version includes its start. D: the old version excludes its end.

**7. D.** Taught in 'dbt: SQL as code', theory part 6. `EXCEPT ALL` counts copies, so 0 rows in both directions means the same rows, each as many times. A fan-out adds copies; `compare` would see them, and on this page the primary key and the reconciliation see them during every build.
*Why not the others:* A: PostgreSQL has both. B: speed was not the reason. C: the types are compared separately, from the catalog.

**8. B.** Taught in 'Tests for machine learning code', theory part 3. A measured limit sits between "red every day" and "never red". The threshold of this page on empty categories is the same idea: 610 today, a warning above 700, an error above 3,000.
*Why not the others:* A: they are wrong, but cannot be fixed in a test. C: there is no standard; the share came from a measurement. D: the test reads 96,470 rows in a moment.

**9. B.** Taught in 'Code review: find the bugs', theory part 1. A silent bug prints a wrong number with a straight face. The fan-out of this page is one: with the contract off, the build created the table with 117,601 rows and no error; only the reconciliation said that the money was wrong.
*Why not the others:* A: a crash is noisy. C: a comment does not change what the code does. D: then it is already found.

**10. D.** Taught in 'Airflow: the first DAG', theory part 5. Top-level code of a DAG file runs on every read, not only when the task runs. The same habit holds for dbt's files: they are read on every command, which is part of dbt's start-up time measured on this page.
*Why not the others:* A: Airflow allows any import. B: the tasks run the steps as their own programs, which import what they need. C: the speed of the tasks did not change.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress).

Now go back up and read the [theory](#theory).

### Answers: quiz after

**1. D.** Theory part 2 and practice step 2. The relationships test returns every fact row whose key has no partner, so the count is the number of orphan rows, and `--store-failures` keeps them in a table. The reconciliation reports the pair that disagrees, with both numbers.
*Why not the others:* A: `dbt test` reads the tables as they are. B: the test counts rows of the fact table, not missing sellers. C: the fact table was not touched.

**2. B.** Theory part 3 and practice step 4. The contract made dbt create the table with its primary key and then insert: the 4,951 repeated keys made the INSERT fail, and the swap never happened. A constraint protects the readers; a test only reports.
*Why not the others:* A: that is what happened without the contract. C: dbt never removes rows. D: the preflight compares columns and types, which were right; the duplicates appeared while inserting.

**3. D.** Theory part 3 and practice step 4. A fan-out repeats rows whose keys are all valid, so tests about links cannot see it; only a test of the totals can. It ran after the swap, so the wrong table was live for a moment.
*Why not the others:* A: they passed: every key pointed to a real row. B: the reconciliation failed. C: the unit tests test other models' logic.

**4. A.** Theory part 3 and practice step 5. The preflight check needs no rows and no time to speak of, and it names each column that differs. No data test looks at names or types.
*Why not the others:* B: nothing was built. C: dbt never edits your SQL. D: a contract failure is an error, not a warning.

**5. A.** Theory part 3. dbt-postgres gives `numeric` and `numeric(10, 2)` the same family name, DECIMAL; its docs say it does not compare size, precision or scale. A test of the values is the only guard.
*Why not the others:* B: the contract was enforced. C: dbt compares types, not values. D: the reconciliation caught it.

**6. C.** Theory part 4. CASCADE removes objects that depend on the dropped table, and a foreign key of another table is one of them. A relationships test checks the same rule every time either table is built, and cannot be dropped.
*Why not the others:* A: a foreign key adds no column and no index to the fact table. B: dbt 1.9 and later writes them, and we tried one. D: data tests run after the model.

**7. D.** Theory part 2 and practice step 3. With `severity: error`, dbt checks `error_if` first (810 > 3,000? no), then `warn_if` (810 > 700? yes): a warning. At 3,810 it failed with exit code 1.
*Why not the others:* A: the thresholds replace "any bad row". B: 810 is above the warning limit. C: tests never change data.

**8. B.** Theory part 5 and practice step 5. Unit tests run before their model in `dbt build`, on made-up rows, so a wrong rule is caught before it touches a table. The real data has 800 orders paid with two or more vouchers, and no data test looks at the text of `payment_types`.
*Why not the others:* A: the model was skipped. C: the columns and types did not change. D: the unit test's own rows have a voucher twice.

**9. C.** Theory part 6. The replay every 30 days lost 42 versions of 40 people, and one person who went away and came back looks as if never moved. A feed with every change, as `scd.py` reads, is complete; a snapshot is only as good as how often it runs.
*Why not the others:* A: it keeps a version per change it sees. B: the city is one of `check_cols`. D: snapshots never delete rows.

**10. B.** Theory part 6. dbt compiles the ephemeral model into the snapshot's own query on every run, so `--vars '{as_of: ...}'` changes what it sees. A view is a saved query from the last `dbt run`.
*Why not the others:* A: a snapshot can read a view or a table. C: an ephemeral model is not stored at all. D: contracts are optional.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress).

### Answers: interview questions

#### 1. How do you test data transformations?

I separate three kinds of mistake, because each needs its own check. Logic: unit tests run one model on a few made-up rows and compare with expected rows. In dbt they run before the model is built, so a broken rule never reaches a table. Ours caught a missing `distinct` in 0.18 s and skipped everything downstream. Shape: a model contract fixes the columns and types of the tables other people read, and lets the database enforce keys and not-null while the rows go in. Data: data tests run after each build on the real rows. Unique and not-null on keys, relationships for every foreign key, accepted values for statuses and codes, and a reconciliation with the source: the same item count and the same money to the cent. That last one is the test I would never drop. A fan-out passed all seven relationships tests and was caught only by the reconciliation (617,471.64 reais too many) and by the primary key. Each test gets a severity and, where some bad rows are normal, a threshold measured from today's data. And I break every check once on purpose, to see that it can fail.

#### 2. What is the difference between a dbt test and a model contract? When is a constraint better than a test?

A contract is about shape: names and types of the columns, checked before the build. dbt runs the SELECT with no rows, compares, and stops with a table of mismatches. Then it creates the table from the contract, with constraints the database enforces while inserting. A data test is about values, checked after the table is built: any query that returns bad rows. So a contract catches a renamed column or a float where money was numeric, which no data test sees. A test catches orphan keys, values outside a list, wrong totals and thresholds, which no contract can express. Timing matters too: a failing constraint keeps the old table, because the swap never happens; a failing test reports a table that readers already see. So I put into constraints whatever the database enforces on one table (primary keys, not-null, unique) and keep tests for what needs another table or a sum. Two limits of contracts: dbt compares type families, not precision (`numeric` passes for `numeric(10, 2)`), and most warehouses other than PostgreSQL enforce only not-null.

#### 3. What is a dbt snapshot, and how does it work?

A snapshot is dbt's way to keep a type 2 slowly changing dimension of a table that overwrites its rows. On each run, dbt compares the current rows with the stored history by a `unique_key`. A new key gets a row; a changed key gets a new row, and its old row gets `dbt_valid_to`; an unchanged key is left alone. Two strategies decide what "changed" means. Timestamp trusts an `updated_at` column that the source bumps on every edit. Check compares the listed columns, and can take `updated_at` only for the moments. I used check on zip, city and state, with the moment the address started as `updated_at`, and the current rows ending at 9999-12-31 instead of NULL. Three limits. A snapshot sees only states, so changes between runs are lost: replayed every 30 days, ours missed 42 of 96,355 versions. It knows nothing before its first run. And it cannot be rebuilt, so it needs its own schema and care. When the source has a full history of changes, building the versions from it is more complete.

#### 4. How do you run dbt with 500 or more models?

Organization first: layers and folders, owners per domain with groups, and access levels, so other teams can only `ref` the models meant for them. dbt Core enforces this at parse time. Contracts go on every public model, so a breaking change fails in the producer's build, and model versions let a breaking change live next to the old one while readers migrate. For tests: every model gets its key tests or constraints, every foreign key a relationships test, every money table a reconciliation, with severities and thresholds that mean something. A test that is always red gets fixed or deleted. For speed and cost: never run everything on every change. CI builds only modified models and their children (`state:modified+`) in a throwaway schema, unit tests run in CI only, and expensive full-table tests run nightly or with a `where` limited to recent rows. Tags and selectors give each team its own builds. Measure what tests cost. On our small star they were about a third of the build's own time (2.5 s of 6.83 s); on billion-row tables each test is a real query bill.

#### 5. How do you review a SQL or dbt pull request?

I read it in an order. First the claim: what is supposed to change, and in which tables. Then the grain of every model touched: what one row means, and whether a new join can repeat rows (a fan-out) or drop them (an inner join where a left join was needed; our fan-out also lost the one order without payments). Then the YAML, which I read before the SQL: a deleted test, `severity: warn` where it was `error`, a raised `error_if`, or a changed contract are the most important lines of the diff. A contract change means somebody downstream breaks; it needs a reason and maybe a new model version. Then coverage: does a new key have a unique test or constraint, a new foreign key a relationships test, a new money column the reconciliation, a tricky rule a unit test? The checks already prove keys, links, totals and shape on every build, so I spend my time on what they cannot judge: names, readability, whether the logic matches the business definition, and whether a threshold came from a measurement. Finally, the CI run must be green on a build of the change.

#### 6. Would you use foreign key constraints in a warehouse that dbt builds?

Usually not as enforced constraints, but always as tests. PostgreSQL enforces foreign keys, and dbt 1.9 can write them in a contract, but two things work against it. dbt replaces a table by renaming the old one and dropping it with CASCADE, which also drops other tables' foreign keys that point to it. When we rebuilt `dim_customer` alone, the fact table lost its key and dbt reported PASS. And a key declared in `create table` is checked row by row while the fact table fills: 2.69 s against 2.06 s here for one key, and 3.5 to 3.8 s against 1.2 to 1.3 s for seven in 'A star schema for the shop'. A relationships test checks the same rule every time either table is built, says how many rows are orphans, and cannot vanish. And dbt's docs note that most platforms other than PostgreSQL enforce only not-null: there a foreign key is a label, not a guard. Where a foreign key matters at load time, as in `build.py`'s single transaction, add it after the load, all at once.

<!-- nav:start -->
**Previous:** [172 · Rebuild everything or only what is new?](172-rebuild-everything-or-only-what-is-new.md) · **Next:** [174 · CI/CD for data](174-ci-cd-for-data.md) · [Phase 15: Pipelines on a schedule](README.md) · [Roadmap](../../ROADMAP.md)

**Next milestone:** *Your first A/B test decides which model is better.* (The first A/B test, in 38 iterations)
<!-- nav:end -->
