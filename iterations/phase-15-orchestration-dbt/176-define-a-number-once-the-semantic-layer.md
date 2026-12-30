# 176 · Define a number once: the semantic layer

`DE` · `Build` · [Phase 15: Pipelines on a schedule](README.md) · 30 minutes

**Goal:** write each of Orbit's key numbers (orders, revenue, GMV, customers, active customers, delivered and late orders, the late delivery rate, the average order value) **once**, in a file next to the dbt models, in dbt's own format for a semantic layer. A small compiler turns "this number, per month, by state, in this period" into SQL; a check proves that every number equals what Orbit already trusted (the verified queries of the question library and the rules of the handbook); MetricFlow, dbt's own engine for metrics, gives the same numbers. Then the change: the SQL assistant reads its definitions of numbers from this file, and its exam runs again. Last, a new console tab, *Numbers*, shows the key numbers, each computed from its one definition.

**You will learn:** why two teams can report two different "active customers" and both be right; what a semantic layer is, and what measures, dimensions, entities and metrics are; what a single source of truth and a metrics store mean; how dbt 1.12 writes a semantic layer (semantic models, simple, ratio and cumulative metrics, the time spine); how a metric becomes SQL, with a half-open period and a moving window; how to prove that a new definition gives the old trusted numbers; what MetricFlow is and why the product uses a smaller compiler for now; what happened to the assistant's exam when its definitions came from the semantic layer; and what to do when two teams disagree about a number.

**Words you need first:**

- **Terminal:** the text window where you type commands. All commands on this page run in the project folder, `~/orbit`.
- **dbt, model, mart, contract:** dbt is the tool that builds tables and views inside the database from SQL files called **models**, in the right order ('dbt: SQL as code'). The **marts** are the finished tables people read, in the schema (a named folder of tables) `analytics`. A **contract** fixes a table's columns and types, and PostgreSQL enforces its keys ('Tests, contracts and snapshots in dbt').
- **The SQL assistant:** the part of Orbit that turns a question in plain English into SQL, runs it safely and shows the table ('Ask the data'). Its **data dictionary**, `src/orbit/text_to_sql/data_dictionary.toml`, describes every table and column and holds **business definitions** (what "revenue" or "late" means), which go into the prompt with every question ('The schema as context').
- **The exam:** 44 questions of the question library with verified SQL; a generated query passes when its result equals the verified result. **Strict** wants the same columns, **lenient** forgives extra columns. The **sign test** looks only at the questions that flipped and asks how likely such a split is if both versions were equally good ('An exam made of your own queries').
- **Half-open range:** a period written as start <= day < end, so every day belongs to exactly one period; a month is day >= its first day AND day < the first day of the next month (decision 0006, 'Time, dates and missing days').
- **The console:** Orbit's internal web page, one tab per part of the system ('The Orbit console').

> **From Priya, head of the shop:** At Monday's meeting my team showed 6,154 active customers and Sam's finance deck showed 18,288, and we argued for half an hour about whose number was wrong. Neither was: my team counts everybody who ordered in the last 30 days, Sam counts orders that were not canceled in the last 90 days, as the handbook says. Then someone asked the data assistant, and it wrote a query of its own. Please write each important number down once, in one place, so that my report, Sam's deck and the assistant all count it the same way, and show me the numbers on one page.

## How to use this page

Everything for this iteration is on this one page. Work from top to bottom, and do not look at the answers before you have answered.

| Step | What you do | Time |
|---|---|---|
| [Quiz before](#quiz-before) | Answer 10 questions about earlier iterations, then check them | 5 min |
| [Theory](#theory) | Read the ideas behind this iteration | 5 min |
| [Practice](#practice) | Count two "active customers", build the table of the numbers, ask the semantic layer and MetricFlow, run the proof, read the exam, open the tab | 10 min |
| [Quiz after](#quiz-after) | Answer 10 questions about what you did, then check them | 5 min |
| [Interview questions](#interview-questions) | Answer two out loud, then compare with the model answers | 5 min |
| [Finish](#finish) | Write down your scores and what you measured, and save your work | 2 min |
| [Answers](#answers) | All the answers, at the end of the page | |

## Quiz before

All 10 questions come back to what earlier iterations taught. Most are about what this page builds on: the dbt project of 'dbt: SQL as code' and 'Tests, contracts and snapshots in dbt', the checks of 'CI/CD for data', the lab 'Rebuild everything or only what is new?' and the late-delivery answer of 'The data agent, version one'. Three go further back: to the budget of 'The schema as context', the sign test of 'An exam made of your own queries' and the tabs of 'The Orbit console'. Each one is marked *review* with the iteration it comes from. Write your answer on the **Your answer** line under each question, or run `uv run python scripts/quiz.py 176` to answer by clicking. Answer all 10 first, and only then check them in [Answers: quiz before](#answers-quiz-before) at the end of this page.

A few words used below: **dbt** builds views and tables from SQL files called **models**; a **mart** is a finished table people read; a **view** stores no rows and runs its query each time it is read; a **prompt** is the text sent to the language model.

**1.** *(review: 'dbt: SQL as code')* `dbt parse` and `dbt docs generate` write a file `target/manifest.json`. What is in it?

- A. The rows of every table, as a backup
- B. The passwords of `profiles.yml`
- C. dbt's description of the whole project: every model, source and test, and every arrow between them
- D. The log of every query PostgreSQL ran today

**Your answer:**

**2.** *(review: 'dbt: SQL as code')* `orbit.star.build` wrote the rule for a date key (`to_char(day, 'YYYYMMDD')::int`) four times in SQL and once in Python. What did the dbt project do with it, and why?

- A. It copied the rule into every model, so each model can be read alone
- B. It dropped date keys and joined on dates
- C. One macro, `date_key(column)`, used by `fact_order_items` and `dim_date`: the rule is written once, so the two cannot disagree
- D. It asked PostgreSQL to compute the keys with a trigger

**Your answer:**

**3.** *(review: 'Tests, contracts and snapshots in dbt')* Someone multiplied `price` by 1.004 in `fact_order_items.sql`. Which check caught it?

- A. The enforced contract, because the type changed
- B. The reconciliation with the shop: the revenue no longer added up to the shop's (13,646,079.97 against 13,591,643.70); the contract passed, because `numeric` stayed `numeric`
- C. The relationships tests, because a key was missing
- D. Nothing: such a change cannot be caught

**Your answer:**

**4.** *(review: 'Tests, contracts and snapshots in dbt')* Why are the seven links from the fact table to the dimensions relationships tests, and not foreign keys?

- A. PostgreSQL cannot enforce foreign keys
- B. dbt cannot write foreign keys at all
- C. Foreign keys make reports wrong
- D. When dbt rebuilds a dimension alone, it drops the old table with CASCADE, which silently drops the fact table's foreign key too; a test cannot be dropped that way, and it counts the orphan rows

**Your answer:**

**5.** *(review: 'CI/CD for data')* A pull request changes only `dim_seller.sql`. What does slim CI build, and where does it read the models it did not build?

- A. `dim_seller` and what is built from it (4 nodes in our measurement), in a throwaway `ci_` schema; with `--defer`, the unchanged models it needs are read from production's tables in `analytics`
- B. All 40 nodes, in `analytics`
- C. Nothing: a change to one mart needs no check
- D. `dim_seller` only, in a copy of the whole database

**Your answer:**

**6.** *(review: 'Rebuild everything or only what is new?')* In the lab, reading one day from the view took 1,495 ms and from the table 101 ms. What does that say about the materializations of a project?

- A. Views are always the better choice, because they take no disk
- B. A view runs its whole query at every read, a table pays once when it is built; so the tables that people and reports read often are built as tables, the in-between steps as views
- C. Tables are slower to build, so they should never be used
- D. The difference comes from the network, not from the materialization

**Your answer:**

**7.** *(review: 'The data agent, version one')* The agent answered "Did we keep our delivery promise last month?" with 393 late of 6,351 delivered; the handbook's count is 553 of 8,314. The handbook said "counted in the month of the delivery", and the data dictionary in every prompt said "the day of an order is `order_purchase_timestamp::date`". Which description won, and what did the page say the fix was?

- A. The dictionary, read at every step, won over the handbook, read once in a tool result; the fix is one definition of each number written the same way everywhere, not one more rule in the prompt
- B. The handbook won, and the fix was a bigger model
- C. Neither: the model made up the numbers
- D. The dictionary won, and the fix was to delete the handbook

**Your answer:**

**8.** *(review: 'The schema as context')* What is the **context budget**, and why does it matter for the definitions in the data dictionary?

- A. How many tokens (small pieces of text) the context may use, and what each part costs of it: the definitions go into the prompt with every question, so every token of them is paid for at every question
- B. The money a team may spend on graphics cards each month
- C. The number of tables the model may read
- D. The time limit of a query in the safe tool

**Your answer:**

**9.** *(review: 'An exam made of your own queries')* A new variant of the assistant got 2 exam questions right that the old one got wrong, and 1 wrong that the old one got right. What does the sign test look at?

- A. The share of right answers of each variant, over all 44 questions
- B. The time each variant took
- C. Only the length of the prompts
- D. Only the 3 questions that flipped: how likely a split of 2 better and 1 worse is when both variants are equally good (here likely, so no real difference)

**Your answer:**

**10.** *(review: 'The Orbit console')* How is a tab of the console made?

- A. One separate program per tab, each on its own port
- B. A page written by the language model for each visitor
- C. The front end (the page, its script and its style in `ui/console/`) asks the back end (`src/orbit/console/app.py`) with JSON requests, one endpoint per tab; the script puts everything from the server into the page as text, never as HTML
- D. Static pictures of charts, made once a day

**Your answer:**

**Done?** Check yourself in [Answers: quiz before](#answers-quiz-before), then come back and read the theory.

## Theory

Two definitions of one number, what a semantic layer is and the words it uses, our file in dbt's format, how a metric becomes SQL, the proof, MetricFlow, the change to the SQL assistant and its exam, the console tab, and what to do when two teams disagree. Every number comes from a copy of the shop's database on this server, with the commands of the practice.

### 1. One word, two numbers

"Active customers" sounds like one number. Here are the two queries behind Priya's meeting, on the shop's own tables (the shop's "today" is 2018-09-01, because the data end in August 2018):

```sql
-- Priya's team: people who placed any order in the last 30 days
SELECT count(DISTINCT c.customer_unique_id)
FROM orders AS o JOIN customers AS c ON c.customer_id = o.customer_id
WHERE o.order_purchase_timestamp >= DATE '2018-09-01' - 30
  AND o.order_purchase_timestamp <  DATE '2018-09-01';          -- 6,154

-- Sam's deck, the handbook's rule: people with an order NOT canceled in the last 90 days
SELECT count(DISTINCT c.customer_unique_id)
FROM orders AS o JOIN customers AS c ON c.customer_id = o.customer_id
WHERE o.order_status <> 'canceled'
  AND o.order_purchase_timestamp >= DATE '2018-09-01' - 90
  AND o.order_purchase_timestamp <  DATE '2018-09-01';          -- 18,288
```

Both are correct SQL. They answer two different questions, and the word "active" hides which. Taking the difference apart: with any status, 90 days give 18,404 people, so the **window** (30 or 90 days) explains 12,250 of the gap; leaving out people whose only orders were canceled removes 116 more. And a third team that counts `customer_id` instead of the person gets 18,502, because the shop gives every order a new `customer_id` ('Meet the data').

Neither the SQL nor the database can say which number is "right". That is a decision about the business, and the handbook page *How Orbit defines its numbers* (`docs/handbook/definitions-of-numbers.md`) has made it: "a customer (a `customer_unique_id`) with at least one order that was not cancelled in the last 90 days". The real problem is that the decision lived in a page that people read, while the numbers came from SQL that each team wrote again. 'The data agent, version one' found the same disease in the assistant: the handbook said "the month of the delivery", the data dictionary in every prompt said nothing about it, and the agent counted by the month of the purchase (393 of 6,351 instead of 553 of 8,314). Decision 0006 fixed that one sentence by copying the rule into the dictionary. Copies drift; this page removes them.

Think of a bakery with three shops. If every shop keeps its own recipe for the house cake in someone's head, the cakes differ, and nobody can say which is the real one. The cure is one recipe card in one book, and every shop bakes from it.

### 2. The semantic layer, and the words it uses

A **semantic layer** is that recipe book for numbers: one agreed definition, in code, of each business number, which every report, dashboard and the assistant **ask for by name** instead of writing the SQL again. "Semantic" means "about meaning": the layer stores what a number means, and code turns the meaning into SQL. It sits between the tables and everybody who reads numbers:

```
tables built by dbt  →  semantic layer (one definition per number)  →  reports, the console, the assistant
```

Its words, with the shop as the example:

| Word | What it is | In the shop |
|---|---|---|
| **Entity** | a column that names a thing; the **primary** entity names the row itself, a **foreign** entity another thing | `order_id` (the order), `customer_unique_id` (the customer) |
| **Dimension** | a column to group or filter by: **categorical** (a status, a state) or **time** (a day, with its **granularity**, the finest unit it holds) | `order_status`, `customer_state`, `purchase_date`, `delivered_date` |
| **Measure** | an aggregation of one column: what is added up or counted | sum of `item_revenue`, count of `order_id`, count of distinct `customer_unique_id` |
| **Metric** | a named number made from measures, with its filter and the day it is counted on | `revenue`, `gmv`, `late_delivery_rate`, `active_customers` |

A **metric definition** is everything needed to compute the number and nothing about one particular report: the measure, the filter, the day it belongs to, how it combines with others. The report adds only the **request**: which grain (per day, per month), which dimensions (by state), which period. "Revenue by state for August 2018" and "revenue per month since 2016" are two requests for one metric.

A **single source of truth** is the place whose answer wins when two answers differ. For our numbers that is now the semantic layer's file: if a slide and the file disagree, the slide is wrong. A **metrics store** is a service that keeps those definitions and answers requests for metrics, often with an API (a way for programs to ask) and a cache, so that every tool gets numbers from one place. Our console tab and the `value` command are a small metrics store; dbt Labs sells a hosted one, the dbt Semantic Layer, built on MetricFlow (part 5).

### 3. Our file, in dbt's format

The definitions live in [`warehouse/models/marts/_semantic_layer.yml`](../../warehouse/models/marts/_semantic_layer.yml), next to the models, in the format of **dbt 1.12**: a model gets `semantic_model: {enabled: true}`, each column says whether it is an entity or a dimension, and the metrics are listed under the model (simple ones) or at the top of the file (the ones made of other metrics). dbt changed this format in version 1.12: a measure is now written as a **simple metric** (`agg` plus `expr`), where older versions had a separate list of `measures`. `dbt parse` checks the file: an unknown dimension in a filter, or a ratio of a metric that does not exist, stops the parse.

All numbers are counted from one new mart, [`fact_orders`](../../warehouse/models/marts/fact_orders.sql): **one row per order** (99,441), with the person, the status, the state, three days (purchase, delivery, promise), `is_delivered`, `is_late` and `item_revenue` (the sum of the item prices, 0 for the 775 orders without an item). Why a new table and not the star's `fact_order_items`? The star's dates are integer keys such as 20180801, while a time dimension must be a date; and every key number of the shop is about orders, so one row per order makes every metric one aggregation of one table. It has an enforced contract like the other marts, with `order_id` as its primary key, so a join that repeated an order would stop the build ('Tests, contracts and snapshots in dbt').

The eleven metrics:

| Metric | Type | Counted on | How |
|---|---|---|---|
| `orders` | simple | purchase day | count of `order_id`, every status |
| `revenue` | simple | purchase day | sum of `item_revenue`, every status |
| `gmv` | simple | purchase day | sum of `item_revenue` where `order_status <> 'canceled'` |
| `orders_not_canceled` | simple | purchase day | count of `order_id`, not canceled |
| `customers` | simple | purchase day | count of distinct `customer_unique_id` |
| `customers_not_canceled` | simple | purchase day | the same, not canceled |
| `delivered_orders` | simple | **delivery day** | count where `is_delivered` |
| `late_deliveries` | simple | **delivery day** | count where `is_late` |
| `late_delivery_rate` | ratio | delivery day | `late_deliveries / delivered_orders` |
| `average_order_value` | ratio | purchase day | `gmv / orders_not_canceled` |
| `active_customers` | cumulative | purchase day | `customers_not_canceled` over the 90 days that end with the day |

Three things to read in the file. First, the **agg time dimension**: the model says `agg_time_dimension: purchase_date`, the day every metric is counted on, and the two delivery metrics override it with `agg_time_dimension: delivered_date`. That is decision 0006 (the month of the delivery) written into the definition itself, so no query can forget it. Second, a **filter** is written in dbt's template form, `"{{ Dimension('order__order_status') }} <> 'canceled'"`: `order__order_status` means "the dimension `order_status` of the model whose primary entity is `order`". Third, each metric has a `label` (the name people read) and a `description`, the rule in plain words. The descriptions name the shop's own tables and columns ("the sum of `order_items.price` ..."), because the SQL assistant reads them, and it reads the shop's tables (part 6).

**The time spine.** The first `dbt parse` with metrics stopped: "The semantic layer requires a time spine model with granularity DAY or smaller in the project, but none was found." A **time spine** is a table with one row per day. MetricFlow needs it to compute a number over a window of days, such as the 90 days of `active_customers`, for days that have no orders. Our calendar `dim_date` already is one (1,096 days, one row each), so `_marts.yml` names it: `time_spine: {standard_granularity_column: full_date}`.

dbt 1.12 also writes `target/osi_document.json`, the definitions in the format of the **Open Semantic Interchange** (OSI), an open standard started in 2025 by Snowflake, dbt Labs, Salesforce and others to move such definitions between tools (now Apache Ossie, in the Apache incubator). It warned that it cannot express our 90-day window yet: "Metric 'active_customers' was included in the OSI document, but its cumulative window and grain semantics cannot be represented."

### 4. From a definition to SQL

[`src/orbit/pipelines/semantic.py`](../../src/orbit/pipelines/semantic.py) reads the file and writes the SQL for a request. The request is the metric, a **grain** (day, week, month, quarter, year, or none for one number per group), the categorical dimensions to group by, and a period as a half-open range on the metric's own day. Each kind of metric has its pattern:

- **Simple**: `SELECT grain, dimensions, AGG(expr) FROM analytics.fact_orders WHERE filter AND period GROUP BY ...`.
- **Ratio**: both parts in one pass, each with its own filter. `count(order_id) FILTER (WHERE is_late)` counts only the rows where the condition holds, inside one aggregate. The division is written `(numerator)::numeric / NULLIF(denominator, 0)`: `::numeric` because 553 / 8314 between two integers is 0 in integer arithmetic, and `NULLIF(x, 0)` turns a zero denominator into NULL (empty) instead of an error.
- **Cumulative**: the input metric over a window of days. As one number with the end day `end`, the window is the `days` days before it: `purchase_date >= end - 90 AND purchase_date < end`. Per day, each day `d` of the period counts the orders with `d - 90 < purchase_date <= d` (the day and the 89 before it).

What it wrote for "the late delivery rate per month, July and August 2018, with its two parts":

```sql
SELECT date_trunc('month', delivered_date)::date AS month,
       (count(order_id) FILTER (WHERE is_late))::numeric / NULLIF(count(order_id) FILTER (WHERE is_delivered), 0) AS late_delivery_rate,
       count(order_id) FILTER (WHERE is_late) AS late_deliveries,
       count(order_id) FILTER (WHERE is_delivered) AS delivered_orders
FROM analytics.fact_orders
WHERE delivered_date >= DATE '2018-07-01'
  AND delivered_date < DATE '2018-09-01'
GROUP BY 1
ORDER BY 1
```

```
month       late_delivery_rate      late_deliveries  delivered_orders
2018-07-01  0.01335845178969001541  78               5839
2018-08-01  0.06651431320663940342  553              8314
```

Read the rate out loud: "the late delivery rate of a month is the number of late deliveries divided by the number of delivered orders, both among the orders delivered that month". Worked example for August: 553 ÷ 8,314 = 0.0665, so 6.65% of the orders delivered in August came on a later day than promised. Nobody wrote "by the delivery date" in this query: the definition did.

And the 90-day window. "Active customers now", on 2018-09-01: the 90 days before it run from 2018-06-03 to 2018-08-31, so the SQL says `purchase_date >= DATE '2018-06-03' AND purchase_date < DATE '2018-09-01'`, and the answer is **18,288**, Sam's number, now with a name and one definition. Per day it moves slowly: 18,606 on 2018-08-29, 18,427 on 2018-08-30, 18,288 on 2018-08-31.

This compiler is small on purpose (reading the file and writing the SQL take about 300 lines with their comments; the whole file, with the proof, the scorecard and the commands, about 870) and says what it cannot do: a ratio of two metrics from different tables or counted on different days, a filter on another table's dimension, a cumulative metric per month. It refuses such a request with a message instead of writing wrong SQL.

### 5. The proof, and a second opinion from MetricFlow

A new definition is only done when it gives the numbers Orbit already trusted. `semantic check` computes eight requests and compares each with a **reference** query on the shop's own tables: four verified queries of the question library, and four rules of the handbook written as SQL. Rows are compared after rounding to six decimals; rows whose number is 0 are left out on both sides first, because a day without any sale has no row in one answer and a row with 0 in the other, and both say the same.

| Check | Reference | Result |
|---|---|---|
| revenue per day, every day | library `library_running_total` | 616 rows equal |
| revenue per month | library `revenue_month_over_month` | 24 rows equal |
| orders per day, every day | library `daily_orders_including_days_without` | 634 rows equal (140 days with 0 orders only in the library) |
| people who ever ordered | library `share_of_people_who_ordered_again` | 96,096 = 96,096 |
| late delivery rate, July and August 2018 | the handbook's rule (decision 0006) | 78 / 5,839 and 553 / 8,314 |
| GMV of August 2018 | the handbook's rule | 848,860.10 |
| average order value of August 2018 | the handbook's rule | 132.06 |
| active customers on 2018-09-01 | the handbook's rule | 18,288 |

All eight are equal. (Revenue: 18 days and one month have orders without any item, so the semantic layer gives them a row with 0, and the library, which joins `order_items`, gives none.)

**MetricFlow** is dbt Labs' engine that reads the same YAML and writes the SQL itself: open source under the Apache 2.0 license, the engine behind the hosted dbt Semantic Layer, and given to the OSI as its reference. Its library came with dbt-core 1.12 (`metricflow 0.214.0` is already installed, because dbt uses it to check the file); its command line, `mf`, is the package `dbt-metricflow`, which the project has not added. It runs without installing anything into the project, through `uv run --with dbt-metricflow==0.16.0` (uv puts it into a temporary environment), and it works with our dbt-core 1.12.8 and dbt-postgres 1.11.0. Its answers:

| Request | MetricFlow | Ours |
|---|---|---|
| late delivery rate, July and August 2018 | 78 of 5,839 (0.0133585), 553 of 8,314 (0.0665143) | the same |
| August 2018: orders, revenue, GMV, customers, average order value | 6,512, 854,686, 848,860, 6,460, 132.057 | the same |
| active customers on 2018-08-31 | 18,288 | the same (ours: the window that ends before 2018-09-01) |

The SQL it writes is longer: for the 90-day window it joins the time spine `dim_date` to `fact_orders` with `subq_6.metric_time__day <= subq_7.metric_time__day AND ... > ... - MAKE_INTERVAL(days => 90)`, the same window as ours. A request took **3.16 s** with MetricFlow (median of 5; most of it starting Python and reading the project) and **0.27 s** with ours (median of 5), and `dbt-metricflow` brings 64 packages into its environment.

So why not let MetricFlow write the product's SQL? It is the better engine: it joins semantic models along their entities, offsets periods, and computes conversion metrics. Orbit needs none of that yet: one table, eleven metrics. The product uses the small compiler, which adds no dependency and answers in a tenth of the time, and MetricFlow is the reference it is checked against, the way `scratch` is checked against libraries. When the layer grows a second table that must be joined, the decision changes: the lead adds `dbt-metricflow` to the project, and the compiler goes. Because the file is dbt's own format, nothing has to be rewritten for that.

### 6. The change: the assistant reads the numbers from the semantic layer

Until this page, the SQL assistant read the definitions of revenue and of late deliveries from its own data dictionary, words written apart from every report. Now `schema_context.load_dictionary(numbers="semantic")` takes them from the semantic layer: one definition per metric, its label and its description. The dictionary keeps what is not a number of the warehouse: the conventions every query follows (the shop's clock, half-open months, people are `customer_unique_id`, missing days) and the numbers of the visits table (active visitors, retention, sessions, the funnel), which the warehouse does not hold yet. The two old definitions, "revenue" and "delivery and late", carry `replaced_by = [...]` with the metrics that replaced them, and the last sentence of "delivery and late" (days between two times count with fractions) became a definition of its own. Decision 0006's two rules are kept: the delivery month is now in the metrics' descriptions and in their counted-on day; the half-open month stays a convention of the dictionary.

How the old variants stay exactly as they were: `load_dictionary()` without arguments still gives the old definitions word for word, and every exam variant made before this page calls it that way. Run again, the product's old variant `shots-embed-3-hints` reused all 79 cached replies (0 new model calls), with the same prompt hash `2d5c4b8340de` and the same 10 of 44. The product (`answer.py`, the console's data tab, the data agent) asks for `PRODUCT_NUMBERS`, which is `"semantic"`.

The cost: the definitions block grew from 911 to 1,281 tokens (Qwen3's tokenizer, `schema_context.qwen_counter()`), because eleven metrics say more than two paragraphs did, and it is sent with every question.

**The exam, run again.** The product's variant with the new definitions, `shots-embed-3-hints-semantic`, took the 44 questions on a copy of the shop's database with Qwen3-8B on one graphics card (76 model calls, 18 minutes), and `compare` put it next to the product's variant after decision 0006, `shots-embed-3-hints-delivery-month`:

| | after decision 0006 | definitions from the semantic layer | the same, plus the table |
|---|---|---|---|
| strict | 10/44 | 10/44 | 9/44 |
| lenient | 12/44 | 12/44 | 10/44 |
| ran without an error | 37/44 | 34/44 | 37/44 |
| better / worse than after 0006 (strict) | | 1 / 1, sign test p = 1.000 | 2 / 3, p = 1.000 |

No difference. The two questions that flipped (a streak of visits lost, newsletter subscribers per device won) do not touch a single changed definition: a longer prompt moves a few unrelated answers either way, which is noise. The honest reason is in the exam itself: 12 of its 44 questions read item prices (revenue questions), none asks for a delivery rate or active customers, and on those 12 the scores were the same (3 strict, 5 lenient), with the same SQL on 6. The assistant already knew what revenue was; this exam cannot see the rest. So the change is kept for what it removes, a second copy of each definition, not for a score; and the next exam question about a key number has its verified answer ready in `semantic check`.

**Asking for the metric instead of writing it.** A second variant, `shots-embed-3-hints-semantic-table`, also gives the model the table `fact_orders` and the formula of each metric on it (488 more tokens), so that "revenue per month" can be one line of SQL. The table is not in the safe tool's allow-list (the shop's tables in `public` only), so before the query runs, the dbt models behind `fact_orders` are put in front of it as CTEs (named steps of one query, `WITH fact_orders AS (...)`): it runs on the shop's own tables, through the same guard. The result: 9 of 44 strict, and in its 44 queries the model **never used `fact_orders`**. Its three worked examples, chosen from the question library for each question, all read the shop's tables, and the model copies its examples. A table in the prompt is not a way to ask for a metric; a tool that returns the metric's SQL by name is the next thing to try, and it needs an exam with questions about the key numbers to be measured.

**The data agent** answers through the same product context. "Did we keep our delivery promise last month?" gave 553 late of 8,314 delivered (6.65%), the handbook's count. "How many active customers do we have?" gave no number: it joined `customer_unique_id` to `customer_id` and used `CURRENT_DATE` (the real today, years after the data end), got 0, and said it did not know. The definition was in its prompt, word for word. A definition in text guides a model; it does not make it compute the number. That is the case for asking the layer by name.

### 7. The tab *Numbers*, and when two teams disagree

The console's new tab (its endpoint is `GET /api/numbers`, which returns JSON that `console.js` draws as text) shows the company's key numbers for the last whole month and the month before, each computed by `semantic.scorecard()` from its one definition, with the definition in words and the SQL that ran under each row. On the shop's copy:

| Number | August 2018 | July 2018 | Change |
|---|---|---|---|
| Orders | 6,512 | 6,292 | +3.5% |
| Revenue | 854,686.33 BRL | 895,507.22 BRL | -4.6% |
| GMV | 848,860.10 BRL | 878,044.27 BRL | -3.3% |
| Average order value | 132.06 BRL | 140.46 BRL | -6.0% |
| Customers | 6,460 | 6,230 | +3.7% |
| Active customers (90 days up to the month's last day) | 18,288 | 18,472 | -1.0% |
| Delivered orders | 8,314 | 5,839 | +42.4% |
| Late delivery rate | 6.65% | 1.34% | +5.32 points |

A rate's change is given in **points** (6.65% − 1.34% = 5.31, shown as 5.32 from the unrounded rates): "+396%" would be true and misleading. The tab reads `analytics.fact_orders` on a READ ONLY connection; when dbt has not built it, the tab says so, with the command to build it.

**When two teams disagree about a number**, the semantic layer is where the disagreement ends, but people end it, not code. What worked for Priya and Sam:

1. **Put both definitions side by side, with their numbers** (part 1): 6,154 against 18,288, and what each counts. Most arguments are two definitions under one word, not a mistake.
2. **Ask what each number is for.** Priya wants to know who buys right now (her weekly report); Sam wants to know how many customers Orbit keeps (the deck for the board).
3. **Let the owner decide, and write the decision down.** The handbook names the data team as the owner of the definitions; "active customers" stays the 90-day rule, now in the semantic layer.
4. **Give a different question a different name.** Priya's number is a real number too: "the people who ordered this month" is the metric `customers` per month (6,460 in August). Two names, two definitions, no argument.
5. **Remove the copies.** Reports, the console and the assistant ask the layer by name; a number that is not in the layer is not an official number.

One disagreement is still open, and the page says so: the handbook defines **Revenue** as the money Orbit keeps (commissions and fees), which the shop's data do not hold, while the data dictionary, the question library and every report so far call the sum of item prices "revenue". The semantic layer keeps the library's meaning under the name `revenue` and defines the handbook's **GMV** (the item prices of orders not canceled) as its own metric; decision 0009 records the conflict for the handbook's owner.

### Key terms

| Term | Meaning |
|---|---|
| **Semantic layer** | One agreed definition, in code, of each business number, which every report and the assistant ask for by name instead of writing the SQL again |
| **Metric definition** | Everything needed to compute a number (measure, filter, the day it is counted on, how it combines), and nothing about one report |
| **Measure** | An aggregation of one column: the sum of `item_revenue`, the count of `order_id`; written as a simple metric in dbt 1.12 |
| **Dimension** | A column to group or filter by: categorical (`order_status`, `customer_state`) or time (`purchase_date`), with a granularity |
| **Entity** | A column that names a thing: the primary entity names the row (`order_id`), a foreign one another thing (`customer_unique_id`) |
| **Semantic model** | A table described for metrics: its entities, dimensions and the day its metrics are counted on (`fact_orders`) |
| **Simple, ratio, cumulative metric** | One aggregation (maybe filtered); one metric divided by another; a metric over a moving window of days |
| **Agg time dimension** | The day a metric is counted on: the purchase day by default, the delivery day for the delivery metrics |
| **Time spine** | A table with one row per day, which MetricFlow needs for windows of days; ours is `dim_date` |
| **Single source of truth** | The one place whose answer wins when two answers differ: for Orbit's numbers, the semantic layer's file |
| **Metrics store** | A service that keeps metric definitions and answers requests for metrics, so every tool gets numbers from one place |
| **MetricFlow** | dbt Labs' open-source engine (Apache 2.0) that turns a semantic layer's YAML into SQL; the reference for our compiler |
| **Open Semantic Interchange (OSI)** | An open standard, started in 2025, for moving semantic definitions between tools; now Apache Ossie (incubating) |
| **Grain (of a request)** | The unit of time the numbers are given per: one row per day, per month, or one number |

### Common mistakes

- **One word for two numbers.** "Active customers" over 30 days of any order and over 90 days of orders not canceled are two metrics; give them two names, or they will be compared.
- **Copying a definition instead of pointing to it.** Decision 0006 copied the handbook's rule into the dictionary; a copy is right on the day it is made and drifts afterwards.
- **Counting a delivery metric on the purchase day.** Put the day into the definition (`agg_time_dimension: delivered_date`), not into each query.
- **Adding up a distinct count.** The customers of four weeks are not the sum of four weekly counts: one person can buy every week. The layer counts again for every grain.
- **Dividing integers.** `553 / 8314` is 0 in PostgreSQL; cast one side to `numeric`, and guard the denominator with `NULLIF(x, 0)`.
- **A closed period.** `BETWEEN '2018-08-01' AND '2018-09-01'` includes 1 September; write `>= first day AND < next first day`.
- **Trusting a new definition without the old numbers.** Compare it with the verified answers first (`semantic check`), and show that the check can fail.
- **Treating the tool as the cure.** A semantic layer stores a decision; somebody still has to make it, and own it.

### Read more

- dbt docs, [*Semantic models*](https://docs.getdbt.com/docs/build/semantic-models) (the spec of dbt 1.12: entities, dimensions and metrics on the model) and [*Creating metrics*](https://docs.getdbt.com/docs/build/metrics-overview) (simple, ratio, cumulative and derived metrics, and the filter templates).
- dbt docs, [*MetricFlow time spine*](https://docs.getdbt.com/docs/build/metricflow-time-spine): why MetricFlow needs one, and how to declare it.
- dbt docs, [*About MetricFlow*](https://docs.getdbt.com/docs/build/about-metricflow): how the engine joins semantic models and writes the SQL.
- Apache Ossie, [*Ossie enters the Apache incubator*](https://ossie.apache.org/updates/ossie-enters-apache-incubator/): the Open Semantic Interchange under its new name.
- The handbook page [*How Orbit defines its numbers*](../../docs/handbook/definitions-of-numbers.md), and decision [0006](../../docs/decisions/0006-late-delivery-rate-by-the-month-of-delivery.md), which this page's decision [0009](../../docs/decisions/0009-the-numbers-come-from-the-semantic-layer.md) builds on.
- The paper of this phase: Maxime Beauchemin, *Functional Data Engineering: a modern paradigm for batch data processing* (2018). A metric that is a pure function of its tables, computed the same way every time, is the same idea as his pure tasks.

## Practice

Everything runs in one **terminal** (the text window where you type commands), in the project folder: `cd ~/orbit`. Steps 1 to 6 need the database container and no graphics card; step 7 shows the exam, which needs the model server. This practice builds one more table in the shop's database, `analytics.fact_orders` (and the staging and intermediate views it reads, if 'dbt: SQL as code' has not built them yet); it never changes the shop's tables in `public`. To undo it:

```bash
docker exec -it orbit-postgres psql -U orbit -d orbit -c "DROP TABLE IF EXISTS analytics.fact_orders;"
```

### 1. Two numbers for one word (1 min)

Run the two queries of theory part 1. `psql` is PostgreSQL's terminal program; `-c` runs one statement:

```bash
docker exec orbit-postgres psql -U orbit -d orbit -c "
SELECT count(DISTINCT c.customer_unique_id) FILTER (WHERE o.order_purchase_timestamp >= DATE '2018-09-01' - 30) AS any_order_30_days,
       count(DISTINCT c.customer_unique_id) FILTER (WHERE o.order_status <> 'canceled') AS not_canceled_90_days,
       count(DISTINCT c.customer_unique_id) AS any_order_90_days,
       count(DISTINCT c.customer_id) FILTER (WHERE o.order_status <> 'canceled') AS customer_ids_90_days
FROM orders AS o JOIN customers AS c ON c.customer_id = o.customer_id
WHERE o.order_purchase_timestamp >= DATE '2018-09-01' - 90 AND o.order_purchase_timestamp < DATE '2018-09-01';"
```

```
 any_order_30_days | not_canceled_90_days | any_order_90_days | customer_ids_90_days
-------------------+----------------------+-------------------+----------------------
              6154 |                18288 |             18404 |                18502
```

Four plausible "active customers". Only one is the handbook's.

### 2. Build the table of the numbers (2 min)

**dbt** builds the new mart `fact_orders` and everything it reads (`+` in front of a name means "and its ancestors"). `dbt parse` runs first inside `build`, and checks the semantic layer's file:

```bash
uv run dbt build --project-dir warehouse --profiles-dir warehouse --select +fact_orders
```

```
[WARNING]: Metric 'active_customers' was included in the OSI document, but its cumulative window and grain semantics cannot be represented.
Found 19 models, 20 data tests, 1 snapshot, 7 sources, 11 metrics, 483 macros, 1 semantic model, 2 unit tests
...
13 of 14 OK created sql table model analytics.fact_orders ...................... [INSERT 0 99441 in 1.14s]
Done. PASS=14 WARN=0 ERROR=0 SKIP=0 NO-OP=0 REUSED=0 TOTAL=14
```

(The warning is printed twice, once when the project is read and once at the end; theory part 3 says what it means.)

`11 metrics` and `1 semantic model` are the file of theory part 3. `INSERT 0 99441` (not `SELECT`) shows the enforced contract: the table is created from the contract, then filled. Open [`_semantic_layer.yml`](../../warehouse/models/marts/_semantic_layer.yml) and find `agg_time_dimension: delivered_date` under `late_deliveries`.

### 3. Ask the semantic layer (2 min)

`orbit.pipelines.semantic` is Orbit's small compiler for that file. `list` shows the metrics; `sql` writes the query for a request without running it; `value` runs it on a READ ONLY connection (nothing can be written). `--by` is the grain, `--from` the first day, `--to` the end day (not included):

```bash
uv run python -m orbit.pipelines.semantic list
uv run python -m orbit.pipelines.semantic sql late_delivery_rate --by month --from 2018-07-01 --to 2018-09-01 --parts
uv run python -m orbit.pipelines.semantic value late_delivery_rate --by month --from 2018-07-01 --to 2018-09-01 --parts
uv run python -m orbit.pipelines.semantic value active_customers --to 2018-09-01
uv run python -m orbit.pipelines.semantic value revenue --by month --group-by customer_state --from 2018-08-01 --to 2018-09-01
```

The second command prints the SQL of theory part 4, the third its two rows (78 of 5,839 and 553 of 8,314), the fourth `18288`. The last gives one row per state for August: the same definition, another request. Try `--group-by price`: it is refused with `ValueError: price is not a dimension to group by; the dimensions are ['customer_state', 'is_delivered', 'is_late', 'order_status']`, because a request may only use what the layer defines.

### 4. The proof (1 min)

`check` computes the eight requests of theory part 5 and compares each with its reference on the shop's own tables:

```bash
uv run python -m orbit.pipelines.semantic check
```

```
equal      revenue per day, every day                                     616 rows equal (rows with 0 left out: 18 ours, 0 reference)  [the question library (verified)]
equal      revenue per month                                              24 rows equal (rows with 0 left out: 1 ours, 0 reference)  [the question library (verified)]
equal      orders per day, every day                                      634 rows equal (rows with 0 left out: 0 ours, 140 reference)  [the question library (verified)]
equal      people who ever ordered                                        1 rows equal  [the question library (verified)]
equal      late delivery rate, July and August 2018                       2 rows equal  [the handbook's rule (decision 0006: 553 of 8,314 in August)]
equal      GMV of August 2018                                             1 rows equal  [the handbook's rule]
equal      average order value of August 2018                             1 rows equal  [the handbook's rule]
equal      active customers on 2018-09-01 (the 90 days up to 2018-08-31)  1 rows equal  [the handbook's rule]
8 of 8 checks equal
```

See that it can fail: in your editor, change `window: 90 days` to `window: 30 days` in `_semantic_layer.yml`, run `check` again (the last check turns `DIFFERENT` with "first difference: (6082,) against (18288,)", the summary says `7 of 8 checks equal`, and the command ends with exit code 1), then put 90 back.

### 5. A second opinion: MetricFlow (2 min)

**MetricFlow** is dbt's own engine for the same file. `uv run --with dbt-metricflow==0.16.0` runs its command `mf` from a temporary environment, without adding it to the project. `mf` runs inside the dbt project folder and reads the connection from the environment, so the three lines first load `.env` into the shell (`set -a` exports every variable it reads) and say where `profiles.yml` is:

```bash
cd warehouse
set -a; . ../.env; set +a; export DBT_PROFILES_DIR=.
uv run --with dbt-metricflow==0.16.0 mf query --metrics late_delivery_rate,late_deliveries,delivered_orders --group-by metric_time__month --start-time 2018-07-01 --end-time 2018-08-31
uv run --with dbt-metricflow==0.16.0 mf query --metrics active_customers --group-by metric_time__day --start-time 2018-08-31 --end-time 2018-08-31 --explain
cd ..
```

```
metric_time__month      late_delivery_rate    late_deliveries    delivered_orders
--------------------  --------------------  -----------------  ------------------
2018-08-01T00:00:00              0.0665143                553                8314
2018-07-01T00:00:00              0.0133585                 78                5839
```

`metric_time` is MetricFlow's name for "the day each metric is counted on": the delivery day for these three, with no word about it in the request. `--explain` prints the SQL instead of the numbers: find the join to `dim_date` and the 90-day window. (`mf` writes into `warehouse/target/` and `warehouse/logs/`, which git ignores.)

### 6. What the assistant reads now (1 min)

`definitions` prints the definitions of numbers that the SQL assistant reads in every prompt; the tests check the file, the compiler, the old and the new dictionary, and the tab without a database:

```bash
uv run python -m orbit.pipelines.semantic definitions | head -3
uv run pytest -q tests/test_semantic_layer.py tests/test_console.py tests/test_warehouse_dbt.py
```

```
- orders: Orders placed in the period: count the orders (orders.order_id) of every status, dated by the day of the purchase (orders.order_purchase_timestamp::date).
- revenue: Revenue is the sum of order_items.price of the orders placed in the period: without freight_value, with orders of every status, dated by orders.order_purchase_timestamp. It is never order_payments.payment_value (what customers paid, freight included).
- GMV: GMV (gross merchandise value) is the sum of order_items.price of the orders placed in the period that were NOT canceled (orders.order_status <> 'canceled'), without freight_value, dated by the purchase.
...
63 passed
```

### 7. The exam, and the tab (2 min)

The exam needs the model server of 'Serve the model as an API' on GPU 0 in a second terminal (`CUDA_VISIBLE_DEVICES=0 uv run uvicorn orbit.serving.llm_server:app --port 8000`, the setting `CUDA_VISIBLE_DEVICES=0` lets it see only that card). A fresh run took 1,095 s (18 minutes) on our server, so read our three reports first; `compare` needs no model:

```bash
uv run python -m orbit.evals.sql_exam compare shots-embed-3-hints-delivery-month shots-embed-3-hints-semantic
uv run python -m orbit.evals.sql_exam compare shots-embed-3-hints-delivery-month shots-embed-3-hints-semantic-table
```

```
score                 A            B
strict         10/44        10/44
lenient        12/44        12/44
exact           2/44         2/44
ran            37/44        34/44

strict: better in B 1, worse in B 1, sign test p = 1.000
  better: newsletter_subscribers_per_device
  worse:  longest_streaks
```

To run it yourself (it writes over our reports in `evals/reports/`, which git shows as changed):

```bash
uv run python -m orbit.evals.sql_exam run --name shots-embed-3-hints-semantic --variant shots-embed-3-hints-semantic
```

The tab: start the console as 'The Orbit console' showed (it needs the model server only for the two assistants), open `http://127.0.0.1:8080/#numbers` and press **Show the key numbers**. Open a row: the definition in words, then the SQL that ran. The table of theory part 7 is what it shows.

### What you built

- The semantic layer [`warehouse/models/marts/_semantic_layer.yml`](../../warehouse/models/marts/_semantic_layer.yml): one semantic model and eleven metrics in dbt 1.12's format, on the new mart [`fact_orders`](../../warehouse/models/marts/fact_orders.sql) (one row per order, enforced contract); `dim_date` is its time spine
- [`src/orbit/pipelines/semantic.py`](../../src/orbit/pipelines/semantic.py): the compiler (`list`, `sql`, `value`, `check`, `definitions`, `numbers`), the proof against the library and the handbook, the scorecard of the tab
- The SQL assistant's definitions of numbers from the semantic layer (`schema_context.PRODUCT_NUMBERS`), the exam variants `shots-embed-3-hints-semantic` and `shots-embed-3-hints-semantic-table`, the console tab *Numbers* (`GET /api/numbers`)
- Tests in [`tests/test_semantic_layer.py`](../../tests/test_semantic_layer.py) and [`tests/test_console.py`](../../tests/test_console.py), and the decision record [0009](../../docs/decisions/0009-the-numbers-come-from-the-semantic-layer.md)

**For the assistant:** public names after this iteration. dbt: mart `fact_orders` (order_id PK, customer_unique_id, order_status, customer_state, purchased_at, purchase_date, delivered_date, estimated_delivery_date, is_delivered, is_late, items, item_revenue numeric(12,2), freight), semantic model `fact_orders` (entities order, customer; agg_time_dimension purchase_date), metrics `orders`, `revenue`, `gmv`, `orders_not_canceled`, `customers`, `customers_not_canceled`, `delivered_orders`, `late_deliveries` (delivered_date), `late_delivery_rate` (ratio), `average_order_value` (ratio), `active_customers` (cumulative, 90 days); `dim_date` is the time spine (full_date). `orbit.pipelines.semantic`: `LAYER_FILE`, `SCHEMA`, `GRAINS`, `Layer`, `SemanticModel`, `Metric`, `load_layer()`, `parse_layer()`, `render_filter(template, model, alias)`, `compile_sql(layer, name, grain, group_by, start, end, schema, with_parts)`, `definitions(layer)`, `shop_steps(model)`, `with_shop_tables(sql, steps)`, `table_block()`, `CHECKS`, `run_checks(conn)`, `compare_rows()`, `KEY_NUMBERS`, `scorecard(run, layer, today)`, CLI `list | sql | value | check | definitions | numbers`. `orbit.text_to_sql.schema_context`: `NUMBERS`, `PRODUCT_NUMBERS = "semantic"`, `choose_numbers(dictionary, numbers, metrics)`, `load_dictionary(path, numbers="dictionary")`; `Definition.replaced_by`, `Definition.added_with`. `orbit.evals.sql_exam`: `schema_layers_text(ctx, layers, numbers="dictionary")`. Console: `numbers_from_database()`, `create_app(..., numbers=...)`, `GET /api/numbers`.

## Quiz after

These questions are about what you built and saw. Write your answer on the **Your answer** line under each question. Answer all 10 first, and only then check them in [Answers: quiz after](#answers-quiz-after) at the end of this page.

Reminder: a **semantic layer** holds one definition of each business number; a **measure** is an aggregation of one column, a **dimension** a column to group or filter by, a **metric** a named number; the **agg time dimension** is the day a metric is counted on; a **half-open** period is start <= day < end.

**1.** In the semantic model `fact_orders`, what is `customer_state`?

- A. A measure: it is added up
- B. A metric: a named number
- C. The primary entity: it names the row
- D. A categorical dimension: a column to group or filter by ("revenue by state")

**Your answer:**

**2.** The first `dbt parse` with metrics stopped with "The semantic layer requires a time spine model with granularity DAY or smaller". What fixed it, and why is it needed?

- A. Installing MetricFlow, which brings its own calendar
- B. Declaring the calendar `dim_date` as the time spine in `_marts.yml` (`standard_granularity_column: full_date`): a table with one row per day, needed to compute a number over a window of days, also for days without orders
- C. Changing every time dimension to a timestamp
- D. Deleting the cumulative metric `active_customers`

**Your answer:**

**3.** Priya's team counted 6,154 active customers, Sam's deck 18,288. With any status and 90 days the count is 18,404. What explains most of the gap?

- A. A bug in one of the two queries
- B. Canceled orders: they explain 12,134 of the gap
- C. The window: 30 days against 90 explains 12,250; leaving out people with only canceled orders removes 116 more
- D. Counting `customer_id` instead of `customer_unique_id`

**Your answer:**

**4.** The SQL of a ratio metric divides `(count(order_id) FILTER (WHERE is_late))::numeric / NULLIF(count(order_id) FILTER (WHERE is_delivered), 0)`. What do `::numeric` and `NULLIF` do?

- A. `::numeric` rounds to two decimals, `NULLIF` removes the canceled orders
- B. Both make the query faster
- C. `::numeric` turns NULL into 0, `NULLIF` counts the empty days
- D. `::numeric` stops integer division (553 / 8314 would be 0); `NULLIF(x, 0)` turns a zero denominator into NULL instead of an error

**Your answer:**

**5.** `semantic value active_customers --to 2018-09-01` gave 18,288. Which purchase days did it count?

- A. 2018-06-02 to 2018-09-01, both included
- B. 2018-08-02 to 2018-08-31
- C. 2018-06-03 to 2018-08-31: `purchase_date >= DATE '2018-06-03' AND purchase_date < DATE '2018-09-01'`, the 90 days before the end day, which is not included
- D. Every day since the shop opened

**Your answer:**

**6.** MetricFlow gave the same numbers as Orbit's compiler from the same file. Why does the product still use the small compiler?

- A. MetricFlow cannot read dbt 1.12's format
- B. Orbit's layer is one table with eleven metrics, which the compiler covers; it adds no dependency and answered in 0.27 s against 3.16 s, and MetricFlow checks it; when a metric needs a join of two tables, MetricFlow is added and the compiler goes
- C. MetricFlow is not open source
- D. MetricFlow gave different numbers for the late delivery rate

**Your answer:**

**7.** The dictionary's old definitions "revenue" and "delivery and late" were not deleted: they carry `replaced_by = [...]`. Why?

- A. So `load_dictionary()` without arguments still returns the old definitions word for word: every exam variant made before this page gets the same prompt (the old product variant ran again with 0 new model calls and 10/44)
- B. Because the semantic layer cannot describe revenue
- C. Because the console still shows them in the tab *Numbers*
- D. Because dbt reads the data dictionary

**Your answer:**

**8.** The product variant with the definitions from the semantic layer took the exam. What happened?

- A. It got 6 more questions right, a clear gain (p = 0.031)
- B. 10/44 strict, as before; 1 better and 1 worse, sign test p = 1.000; neither flip was about the changed definitions, and the 12 questions about prices scored the same: kept because it removes a copy, not because it scored
- C. It got worse on every revenue question
- D. It could not run, because the prompt was too long

**Your answer:**

**9.** Where do the numbers in the console's tab *Numbers* come from?

- A. From `semantic.scorecard()`: each number is computed from its one definition, on a READ ONLY connection to `analytics.fact_orders`, with the definition and the SQL shown under each row
- B. From the language model, which writes a summary of the month
- C. From numbers typed into `index.html`
- D. From the scoreboard in `docs/scoreboard.md`

**Your answer:**

**10.** `semantic check` compared "orders per day" with the library's verified query: 634 rows equal, "140 days with 0 orders only in the library". Why are rows with 0 left out on both sides?

- A. A day without orders has no row in the semantic layer's answer and a row with 0 in the library's date series; both say the same thing, so the rows with 0 are dropped first and counted, and the rest must be equal
- B. Because zeros are always errors in the data
- C. Because the library's query is wrong on those days
- D. To make the check faster

**Your answer:**

**Done?** Check yourself in [Answers: quiz after](#answers-quiz-after).

## Interview questions

After this iteration you can answer these. Pick two, say your answer out loud in under 2 minutes, then compare with the [model answers](#answers-interview-questions) at the end of this page.

A few words appear in almost every question:

- **Semantic layer:** one agreed definition, in code, of each business number, which every report and the AI assistant ask for by name.
- **Measure, dimension, metric:** what is added up or counted; what you group or filter by; the named number made from measures.
- **dbt, MetricFlow:** dbt builds the tables from SQL files; MetricFlow is dbt's engine that turns metric definitions into SQL.

**1. What is a semantic layer (a metrics layer), and why would a company want one?**

*Think of one word with two numbers, definitions in code next to the models, asking by name, and who reads the numbers (reports, dashboards, an AI assistant).*

**2. Two teams disagree about the definition of a metric. What do you do?**

*Think of putting both numbers side by side, what each is for, an owner who decides, two names for two questions, and removing the copies.*

**3. Explain measures, dimensions, entities and metrics with an example.**

*Think of `item_revenue`, `order_status`, `order_id`, and revenue, GMV and the late delivery rate.*

**4. Should an AI assistant write the SQL for key business metrics itself, or ask a semantic layer?**

*Think of one definition read in every prompt, a ready table or a metric by name, what the exam measured, and the questions a layer cannot answer.*

**5. How do you know that a metric definition is right?**

*Think of reference queries that were already verified, rows compared after rounding, empty days, and a check that can fail.*

**6. Build or buy: would you write your own metric compiler, or use MetricFlow or a BI tool's semantic model?**

*Think of how many tables must be joined, start-up time and dependencies, the format of the file, and when the decision would change.*

### From the question banks

The folder [questions/](../../questions/) holds three lists of interview questions, with an estimate of how often each one is asked: **AI** (AI engineering), **DE** (data engineering) and **ML** (machine learning engineering). The number is the question's number in its list. This iteration prepares you for the questions below. Ask yourself each one. The last column says where on this page the answer is.

| Bank | Question | Where the answer is |
|---|---|---|
| DE 98 | The semantic layer (metrics layer): what it is and how to build one. | [Interview questions 1, 3 and 6](#answers-interview-questions), [Theory, parts 2 to 5](#2-the-semantic-layer-and-the-words-it-uses) |
| DE 250 | A dispute about the definition of a metric. | [Interview question 2](#answers-interview-questions), [Theory, parts 1 and 7](#7-the-tab-numbers-and-when-two-teams-disagree) |

## Finish

1. Add a row for this iteration to the [progress table](../README.md#progress), with your two quiz scores and the date, for example:

```
| 176 | [Define a number once: the semantic layer](phase-15-orchestration-dbt/176-define-a-number-once-the-semantic-layer.md) | Build | 7/10 | 9/10 | 2027-09-26 |
```

2. Add what you measured to the [scoreboard](../../docs/scoreboard.md), with your own numbers (put the next free number in the first column):

```
| N | 176 · Define a number once: the semantic layer | Eleven metrics defined once in dbt 1.12's semantic layer (`fact_orders`), compiled by `orbit.pipelines.semantic`; checked against 4 verified library queries and 4 handbook rules, and against MetricFlow; the SQL assistant's definitions of numbers from the layer, on the 44-question exam (Qwen3-8B, temperature 0, 1 run) | `semantic check` 8 of 8 equal; exam strict 10/44, lenient 12/44 (variant shots-embed-3-hints-semantic); one request 0.27 s (median of 5) | after decision 0006: 10/44, 12/44 (1 better, 1 worse, p = 1.000); with the table too: 9/44 (fact_orders used in 0 of 44 queries); MetricFlow: the same numbers, 3.16 s per request; definitions block 1,281 tokens vs 911 | uv run python -m orbit.pipelines.semantic check; uv run python -m orbit.evals.sql_exam run --name shots-embed-3-hints-semantic --variant shots-embed-3-hints-semantic; uv run python -m orbit.evals.sql_exam compare shots-embed-3-hints-delivery-month shots-embed-3-hints-semantic |
```

3. Update the counts in the README (how many iterations you have finished, how ready you are for each interview, how far the next milestone is):

```bash
uv run python scripts/build_roadmap.py
```

4. Save a snapshot of your work in git (the project's history) and upload it. `git status` first: nothing under `warehouse/target/` or `data/` may be in the list (they are in `.gitignore`):

```bash
git status
git add -A
git commit -m "Iteration 176: Define a number once: the semantic layer"
git push
```

## Answers

Open each part only after you have answered its questions.

### Answers: quiz before

**1. C.** Taught in 'dbt: SQL as code', practice step 3. The manifest is the project as dbt understood it: models, sources, tests and the arrows of the lineage graph; 'CI/CD for data' compares the manifest of a change with production's to find what changed. This page's `dbt parse` writes a second file next to it, `semantic_manifest.json`, the semantic layer as dbt read it, and a test compares our compiler's reading with it.
*Why not the others:* A: dbt never copies rows into its files. B: `profiles.yml` reads the password from the environment, and the manifest holds no secret. D: dbt does not read PostgreSQL's logs.

**2. C.** Taught in 'dbt: SQL as code', theory part 5. One definition, used where needed: if the rule changed, one line would change. A semantic layer does for business numbers what that macro did for a date key.
*Why not the others:* A: copies are what the macro replaced; they drift. B: the star kept its date keys. D: the project has no triggers.

**3. B.** Taught in 'Tests, contracts and snapshots in dbt', theory part 3. A contract compares families of types, not values; only a check against the shop's own numbers sees money that no longer adds up. This page's `semantic check` is the same kind of check for the metrics.
*Why not the others:* A: `numeric` stayed `numeric`, so the contract passed. C: every key still pointed to a real row. D: the reconciliation caught it, with the size of the difference.

**4. D.** Taught in 'Tests, contracts and snapshots in dbt', theory part 4. The guarantee disappeared on the first partial build, and the run said PASS. `fact_orders` follows the same rule: a primary key in its contract, no foreign key.
*Why not the others:* A: PostgreSQL enforces all five kinds of constraint. B: dbt 1.9 and later can write them; the page tried one. C: a foreign key cannot change a number.

**5. A.** Taught in 'CI/CD for data', theory part 4. Slim CI builds `state:modified+` and defers the rest to production. A change to `_semantic_layer.yml` alone builds no table: dbt's parse in CI is what checks it, and `tests/test_semantic_layer.py` runs in the unit tests.
*Why not the others:* B: that is the full build, and CI never builds into `analytics`. C: every change is checked. D: the page rejected database copies (deferral cannot read across databases).

**6. B.** Taught in 'Rebuild everything or only what is new?', theory and results. The read cost is paid at every read of a view. `fact_orders` is a mart, so a table: the console's eight numbers read it sixteen times.
*Why not the others:* A: a view is cheap on disk and expensive at every read. C: the marts are tables for the readers' sake. D: both reads ran on the same server, in the same database.

**7. A.** Taught in 'The data agent, version one', theory part 6. The page said the fix was "one definition of each number, written the same way in both places"; decision 0006 copied the rule into the dictionary, and this page makes the semantic layer the one place both read.
*Why not the others:* B: the handbook lost. C: the numbers came from a real query, with the wrong month. D: the handbook is the owner's definition; nobody deleted it.

**8. A.** Taught in 'The schema as context', theory part 7. A token of the system prompt costs at every question. The definitions block grew from 911 to 1,281 tokens on this page: the price of eleven precise definitions.
*Why not the others:* B: that is a money budget, not a context budget. C: the allow-list decides the tables. D: the time limit is a setting of the safe tool.

**9. D.** Taught in 'An exam made of your own queries', theory parts 8 and 9. Questions both variants got right or wrong say nothing about which is better; with 2 against 1, p = 1.000. This page's exam comparison reads the same way.
*Why not the others:* A: that compares the scores, not the flips. B: time is reported apart. C: the prompt's length is not part of the test.

**10. C.** Taught in 'The Orbit console', theory parts 3 and 7. The tab *Numbers* is built the same way: a section of `index.html`, a function in `console.js` that draws the JSON as text, and `GET /api/numbers` in `app.py`, tested with a stand-in for the database.
*Why not the others:* A: one program serves the page and every tab. B: the page is three fixed files. D: the tabs ask the back end live.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress).

Now go back up and read the [theory](#theory).

### Answers: quiz after

**1. D.** Theory part 2. A dimension is what you group or filter by; `customer_state` is categorical (a state, not a time), so "revenue by state for August" is one request with `--group-by customer_state`.
*Why not the others:* A: a measure is an aggregation, such as the sum of `item_revenue`; nobody adds up states. B: a metric is a named number such as `gmv`. C: the primary entity is `order_id`, one per row.

**2. B.** Theory part 3. A window of 90 days must have a value for every day, also days with no orders, so MetricFlow joins a table with one row per day. Our calendar already had 1,096 rows, one per day, so naming it was enough.
*Why not the others:* A: MetricFlow needs the spine from the project; it brings none. C: a time dimension is a date with a granularity; the error was about the missing spine. D: the parse asks for a spine as soon as there are metrics, cumulative or not.

**3. C.** Theory part 1. 18,404 − 6,154 = 12,250 comes from the window alone; 18,404 − 18,288 = 116 from the status. Both queries were right; they answered two questions under one word.
*Why not the others:* A: both queries are correct SQL. B: canceled orders explain only 116 people. D: counting `customer_id` gives 18,502, a third number, not the gap between the two teams.

**4. D.** Theory part 4. PostgreSQL divides two integers as integers, so 553 / 8314 is 0; casting one side gives 0.0665. A month without deliveries would make the denominator 0, and `NULLIF` gives an empty answer instead of the error "division by zero".
*Why not the others:* A: nothing is rounded, and the filter on canceled orders is in the metric, not in `NULLIF`. B: neither is about speed. C: `::numeric` changes the type, not NULLs, and `NULLIF` counts nothing.

**5. C.** Theory part 4. The end day is not included (a half-open range), and the window is the 90 days before it: 2018-09-01 − 90 days = 2018-06-03. That is the handbook's "last 90 days" seen on the shop's "today".
*Why not the others:* A: 1 September is the end, not included, and 2 June is the 91st day. B: that is 30 days. D: that is "ever", the check "people who ever ordered" (96,096).

**6. B.** Theory part 5. The better engine is not needed yet: every request is one aggregation of one table. The file is dbt's own format, so moving to MetricFlow later costs no rewrite.
*Why not the others:* A: it read the same file and gave the same numbers. C: MetricFlow is Apache 2.0. D: it gave 78 / 5,839 and 553 / 8,314, the same as ours.

**7. A.** Theory part 6. An old variant must stay reproducible, or its old score cannot be compared with a new one: the flag lets the semantic mode skip the old definitions while the dictionary mode keeps them.
*Why not the others:* B: the layer defines `revenue`, word for word the old rule. C: the tab reads the semantic layer only. D: dbt reads only the warehouse project.

**8. B.** Theory part 6. A score that does not move is a result too: the exam has 12 questions about prices and none about deliveries, and on those 12 nothing changed. The change stays because one definition is better than two copies.
*Why not the others:* A: no question was gained overall. C: the 12 questions that read prices scored the same. D: it ran: 34 of 44 queries ran without an error.

**9. A.** Theory part 7. The tab is the semantic layer seen by people: the same definitions as `semantic numbers`, and the API endpoint `GET /api/numbers` returns them as JSON for the page to draw as text.
*Why not the others:* B: no model is used for the numbers. C: the page has no numbers of its own. D: the scoreboard holds measurements of the course, not the shop's numbers.

**10. A.** Theory part 5. "No row" and "a row with 0" are two ways to write "nothing happened". The counts of left-out rows are printed, so nothing is hidden: 140 days in the library's date series, 18 days of revenue 0 in ours.
*Why not the others:* B: a day without orders is real. C: the library's query is verified, and its zeros are right. D: speed has nothing to do with it.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress).

### Answers: interview questions

#### 1. What is a semantic layer (a metrics layer), and why would a company want one?

A semantic layer is one agreed definition, in code, of each business number, and the machinery that turns a request for that number into SQL. Without it, every report, notebook and dashboard writes its own SQL, and the same word gets several numbers. At Orbit, "active customers" was 6,154 in one deck and 18,288 in another: 30 days of any order against 90 days of orders not canceled. The layer describes tables in terms of entities (what a row is), dimensions (what you group and filter by), measures (what you add up) and metrics (named numbers with their filter and the day they are counted on). Reports and tools ask by name: "late delivery rate, per month, July and August". The benefits: one number per word, definitions reviewed like code, a change made once, and an AI assistant that reads the same definitions as the people. Ours lives next to the dbt models in dbt 1.12's format, on one table `fact_orders`, with eleven metrics, checked by `dbt parse` and by comparisons with verified queries. The cost: someone must own the definitions, and a request the layer does not model still needs SQL.

#### 2. Two teams disagree about the definition of a metric. What do you do?

First, find out whether they really disagree or count two things with one word. I put both queries and both numbers side by side: at Orbit, 6,154 (anyone who ordered in 30 days) against 18,288 (an order not canceled in 90 days), and I split the gap: the window explained 12,250, the status 116. Then I ask what each number is for: the shop team wanted who buys right now, finance wanted how many customers we keep. The owner of the definitions decides; at Orbit the handbook names the data team, and its rule stayed. The other question gets its own name and definition, so both can exist without being compared: "customers who ordered this month" is its own metric. The decision is written down (a decision record), the definition goes into the semantic layer, and the copies are removed, so reports and the assistant ask the layer by name. I keep the conversation about the use of the number, not about who was wrong. In a behavioral interview, I tell it as a story: the situation, the two numbers, what I did to make the difference visible, the decision, and the result, one number on the board's slide.

#### 3. Explain measures, dimensions, entities and metrics with an example.

Take one row per order. Entities name things: `order_id` names the row (the primary entity), `customer_unique_id` names the person (a foreign entity), and the layer can join tables along them. Dimensions are what you group or filter by: categorical ones such as `order_status` and `customer_state`, and time ones such as `purchase_date` and `delivered_date`, with a granularity. A measure is an aggregation of a column: the sum of `item_revenue`, the count of `order_id`, the count of distinct customers. A metric is the named number people use: `revenue` is the sum of `item_revenue` counted on the purchase day; `gmv` is the same with a filter on canceled orders; `late_delivery_rate` is a ratio of two metrics counted on the delivery day; `active_customers` is a cumulative metric, the distinct customers over 90 days. A request then picks a grain and dimensions: revenue per month by state. One detail matters: distinct counts cannot be added across periods, so the layer computes them again for each grain.

#### 4. Should an AI assistant write the SQL for key business metrics itself, or ask a semantic layer?

For the key numbers, it should not invent the definition. There are three levels. The assistant can read the definitions as text in its prompt; it then still writes the SQL and can still get it wrong. It can get a ready table that already holds the definitions (one row per order with `is_late` and `item_revenue`), and the formulas on it. Or it can call a tool that asks the layer for a metric by name, with a grain and filters, and gets the SQL or the numbers back. At Orbit, giving the model the semantic definitions as text left the exam where it was (10 of 44 both times, 1 better and 1 worse), because the exam's questions about money already worked and none asked for a delivery rate; giving it the ready table was not better (9 of 44), and the model never used the table, because its worked examples read the raw tables. And the data agent, with the definition of active customers in its prompt, still wrote a wrong query. Text guides the model; it does not make it compute the number. My conclusion: the definitions belong in one place in every case; for questions that are exactly a metric by a grain, a tool call is the most reliable; for the long tail (running totals, funnels, sessions) the model still writes SQL, and that part is measured by the exam.

#### 5. How do you know that a metric definition is right?

Right means "the number the business already trusts", so I compare the new definition with references computed in another way. Ours: four verified queries of the question library (revenue per day and per month, orders per day, people who ever ordered) and four rules of the handbook written as plain SQL on the shop's tables (the late delivery rate in July and August, GMV, average order value, active customers). Rows are compared as sorted lists, numbers rounded to six decimals, and rows with 0 are left out on both sides, because one side has no row for an empty day and the other has a row with 0. All eight were equal. Then I show that the check can fail: a 30-day window instead of 90 gave 6,082 against 18,288 and exit code 1. I also compare with a second engine: MetricFlow gave the same numbers from the same file. The check runs in the tests whenever the database is there, so a change to a definition that moves a trusted number is caught before release.

#### 6. Build or buy: would you write your own metric compiler, or use MetricFlow or a BI tool's semantic model?

It depends on how much of the problem you have. MetricFlow is open source, reads dbt's YAML, joins semantic models along entities, handles windows, period offsets and conversion metrics, and is the engine of the hosted dbt Semantic Layer; a BI tool's semantic model works well if everybody reads numbers in that one tool, and badly for an AI assistant or a notebook. At Orbit, the layer has one table and eleven metrics, and every request is one aggregation of that table. A compiler of about 300 lines (with comments) answered in 0.27 s, MetricFlow in 3.16 s (mostly start-up), and MetricFlow's command line would add a package with 64 dependencies. So the product uses the small compiler, writes the file in dbt's own format, and checks every number against MetricFlow. The decision changes the day a metric needs two tables joined, or a period offset: then MetricFlow is added and the compiler goes, and the file stays as it is. Whatever you choose, keep the definitions in an open format next to the models, not inside one tool.

<!-- nav:start -->
**Previous:** [175 · A bad deploy: undo wrong data](175-a-bad-deploy-undo-wrong-data.md) · **Next:** [177 · A second opinion: Dagster and Prefect](177-a-second-opinion-dagster-and-prefect.md) · [Phase 15: Pipelines on a schedule](README.md) · [Roadmap](../../ROADMAP.md)

**Next milestone:** *Your first A/B test decides which model is better.* (The first A/B test, in 35 iterations)
<!-- nav:end -->
