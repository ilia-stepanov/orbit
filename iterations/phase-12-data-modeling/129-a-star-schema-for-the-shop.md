# 129 · A star schema for the shop

`DE` · `Build` · [Phase 12: Tables built for questions](README.md) · 30 minutes

**Goal:** build the shop's first analytical model in its own schema of the PostgreSQL database, next to the shop's tables: one table of order items in the middle (112,650 rows), with tables for customers, products, sellers, dates and the order's status and payment around it. Build it with one command that can be run again at any time, inside one transaction, with checks that the model agrees with the shop to the cent. Then ask four business questions twice, once of the shop's tables and once of the new ones, check that the answers are identical, and compare the length of the queries, their joins and their speed. Finally, see the "snowflake" version of the product table and why the star keeps it flat.

**You will learn:** what a data warehouse and dimensional modeling are; what a star schema is and how it differs from the shop's tidy tables; why the customer table of a model is one row per person in the Olist data; why a model has a calendar table, the date dimension, and how to fill it with real holidays; what a degenerate dimension and a junk dimension are; what a snowflake schema is and why a star flattens it; what staging tables are for; how to build a model so that a second run changes nothing and a failed run leaves nothing behind; why foreign keys are added after a big insert; and how to prove that two queries give the same answer.

**Words you need first:**

- **Terminal:** the text window where you type commands. All commands on this page run in the project folder, `~/orbit`.
- **uv:** the tool that installs Python and the libraries the project needs; `uv run ...` runs a command with them ('Setup and first LLM call').
- **The shop's database:** PostgreSQL in a container, with the nine tables of the Olist shop (`orders`, `order_items`, `customers`, `products`, ...), loaded in 'Meet the data: load the shop into Postgres'. `connect()` in [`src/orbit/data/shop_db.py`](../../src/orbit/data/shop_db.py) opens a connection to it.
- **Join, fan-out:** a join puts rows of two tables side by side by a key; fan-out is a row meeting several partners and appearing several times, so that a sum counts it several times ('Joins and their traps').
- **Normal forms, OLTP and OLAP:** the shop's tables are split so that every fact is stored once (third normal form), which suits OLTP, many small changes all day; OLAP is few large questions over many rows ('Keys and normal forms').
- **Grain, fact table, dimension table:** the grain is what one row stands for; a fact table holds events with numbers to add up; a dimension table holds the descriptions you filter and group by. 'Grain, facts and dimensions' chose the grain of our model: **one row per order item**.

> **From Priya, head of the shop:** Every Monday my team asks the same few things: what sold, month by month; where our buyers live; whether holidays change anything. Each analyst writes their own five-table query for it, with their own rules for products without a category and for people who ordered twice, and last month two reports gave me two different numbers of customers. Please build tables shaped for these questions, with the rules decided once, so that a question takes a short query and everyone gets the same answer.

## How to use this page

Everything for this iteration is on this one page. Work from top to bottom, and do not look at the answers before you have answered.

| Step | What you do | Time |
|---|---|---|
| [Quiz before](#quiz-before) | Answer 10 questions about earlier iterations, then check them | 5 min |
| [Theory](#theory) | Read the ideas behind this iteration | 5 min |
| [Practice](#practice) | Build the star, look inside, ask four questions two ways, see the snowflake | 10 min |
| [Quiz after](#quiz-after) | Answer 10 questions about what you did, then check them | 5 min |
| [Interview questions](#interview-questions) | Answer two out loud, then compare with the model answers | 5 min |
| [Finish](#finish) | Write down your scores and what you measured, and save your work | 2 min |
| [Answers](#answers) | All the answers, at the end of the page | |

## Quiz before

All 10 questions come back to what earlier iterations taught. Most are about the SQL this page builds on: the shop's tables and why they are split ('Keys and normal forms', 'Joins and their traps'), named steps, temporary tables and trees ('CTEs, subqueries and views'), dates ('Time, dates and missing days') and query plans ('Indexes and query plans'); two go further back, to 'Idempotency: safe to run twice' and 'Row store or column store?'. Each one is marked *review* with the iteration it comes from. Write your answer on the **Your answer** line under each question, or run `uv run python scripts/quiz.py 129` to answer by clicking. Answer all 10 first, and only then check them in [Answers: quiz before](#answers-quiz-before) at the end of this page.

A few words used below: a **table** holds rows (records) and columns (kinds of values); a **key** is a column whose value names one row; a **query** is a question written in SQL, the language of databases.

**1.** *(review: 'Keys and normal forms')* The shop's database is kept in third normal form: every fact stored once. Which kind of work is that design made for, and what did that page say about tables for reports?

- A. For reports: normalized tables are always the fastest to read
- B. For OLTP, many small changes all day, where a fact must be right after every change; tables for reading (OLAP) are often denormalized on purpose, built from the normalized source of truth
- C. For saving disk: the split made the shop's data smaller
- D. For neither: normal forms are only a theory, real databases ignore them

**Your answer:**

**2.** *(review: 'Joins and their traps')* One order has 3 items and was paid in 2 parts. You join `order_items` with `order_payments` on `order_id` and add up the item prices. What happens to this order's prices?

- A. Each price is counted once: the join keeps one row per item
- B. Each item meets both payments and appears twice, so its price is added twice: the join changed the grain to "one pair of item and payment"
- C. The join fails, because `order_id` is not unique in either table
- D. Each price is divided by 2 automatically

**Your answer:**

**3.** *(review: 'CTEs, subqueries and views')* A long piece of work computes one in-between result and then uses it in several later queries. Why did that page suggest a **temporary table** for it, and not a CTE (a named step inside one query)?

- A. A temporary table is visible to every connection, so others can use the result too
- B. A CTE cannot hold more than 10,000 rows
- C. A temporary table survives a restart of the database
- D. A CTE lives only inside its one query; a temporary table keeps its rows for the whole connection, can get an index, and should get ANALYZE, so several queries can use one computed result

**Your answer:**

**4.** *(review: 'Time, dates and missing days')* Olist's `order_purchase_timestamp` is of type `timestamp` (without time zone), a wall-clock reading on Brasília's clock. How do you get the shop's day of an order?

- A. `(order_purchase_timestamp AT TIME ZONE 'UTC')::date`
- B. You cannot: a timestamp without time zone has no day
- C. `order_purchase_timestamp::date`: the reading is already on the shop's clock, so cutting off the time of day gives the shop's day
- D. `extract(day FROM order_purchase_timestamp)`

**Your answer:**

**5.** *(review: 'Indexes and query plans')* What does `EXPLAIN ANALYZE` show that `EXPLAIN` alone does not?

- A. The SQL text, formatted more neatly
- B. Which indexes exist on the table
- C. The plan the planner would choose, without running the query
- D. It really runs the query and shows, next to the planner's guesses, the real time and the real number of rows of every step

**Your answer:**

**6.** *(review: 'Meet the data: load the shop into Postgres')* The shop's loader deletes the nine tables, creates them, copies the files in and checks the counts, all inside one transaction. The copy of one file fails in the middle. What does the database hold afterwards?

- A. Exactly what it held before the run: nothing of the failed run was committed
- B. The tables that were loaded before the failure, and empty tables for the rest
- C. Nothing at all: the old tables were already deleted
- D. Half of the failed file

**Your answer:**

**7.** *(review: 'Idempotency: safe to run twice')* A nightly job writes a column `loaded_at = now()` (the time of the run) into every row it loads. Why did that page call this a culprit?

- A. `now()` is slow to compute
- B. It makes the rows too wide for PostgreSQL
- C. Every run writes other bytes, so you can never compare two runs to prove that a second run changed nothing; keep the run's time in the log instead
- D. Two runs in the same second would collide

**Your answer:**

**8.** *(review: 'Row store or column store?')* What is a **data warehouse**, as that page used the word, and what kind of storage do the big ones use?

- A. A database for the shop's checkout, built as a row store
- B. A database for analysis that a company keeps apart from its live systems, usually a column store, such as BigQuery, Snowflake or Redshift
- C. A folder of CSV files on a shared disk
- D. A key-value store that answers in under a millisecond

**Your answer:**

**9.** *(review: 'Keys and normal forms')* In the wide sheet of order items, `product_id → product_category_name → product_category_name_english`. What is this kind of rule called, and what did the split do with it?

- A. A partial dependency; it was left in the sheet
- B. A many-to-many relationship; it needed a third table
- C. A candidate key; it became the primary key of the sheet
- D. A transitive dependency (the English name depends on the key only through the category); the split gave products and categories tables of their own

**Your answer:**

**10.** *(review: 'CTEs, subqueries and views')* The made-up category tree has real categories at different depths: `auto` two steps below the root, `small_appliances` four. Why does "which department is this category in?" need a **recursive CTE** (a named step that calls itself)?

- A. A fixed number of joins cannot follow a path whose length differs from row to row; the recursive step repeats until a round finds nothing new
- B. Because the tree is stored as JSON
- C. Because PostgreSQL forbids joining a table to itself
- D. It does not: one GROUP BY is enough

**Your answer:**

**Done?** Check yourself in [Answers: quiz before](#answers-quiz-before), then come back and read the theory.

## Theory

What a model built for questions looks like, the choices inside the shop's star, the snowflake that a star avoids, how the model is built safely, and what we measured when the same questions were asked of both. Every new word is explained the first time it appears. Every number comes from our copy of the shop on this server, from the commands of the practice.

### 1. Tables for taking orders, tables for answering questions

The shop's nine tables were designed for **taking orders**: every fact stored once, so that a change touches one row and the data never contradicts itself ('Keys and normal forms'). That is right for the checkout. It is awkward for Priya's questions. "Revenue per category per month" needs four of those tables (`order_items`, `orders`, `products`, `category_translation`), a rule for the 610 products without a category, and a decision about which date counts. Every analyst writes that again, slightly differently, and the answers drift apart.

A **data warehouse** is a database for analysis that a company keeps apart from its live systems: data is copied into it from the live tables by a pipeline, reshaped for questions, and read by reports and dashboards ('Row store or column store?'). Like the stockroom of a shop compared with its counter: the counter is arranged for serving one customer quickly, the stockroom for finding and counting everything.

**Dimensional modeling** is the most used way of designing the tables of a warehouse, made popular by Ralph Kimball (the book of this phase: Kimball and Ross, *The Data Warehouse Toolkit*, third edition, 2013). It sorts everything into two kinds of table:

- **Facts**: things that happened, with numbers to add up. One item sold, at a price, with a freight cost. A **fact table** has one row per event. Its numbers are called **measures**.
- **Dimensions**: the descriptions of those events, which questions filter and group by. Who bought (the customer), what (the product), from whom (the seller), when (the date). A **dimension table** has one row per thing described.

The book's chapter 3 designs a model in four steps: choose the **business process** (here: selling items), declare the **grain** (what one fact row stands for: 'Grain, facts and dimensions' chose **one order item**), choose the **dimensions**, and choose the **facts** (the measures). This page carries out the last two steps and builds the result.

### 2. The star schema of the shop

A **star schema** is a fact table in the middle with dimension tables around it, each joined to the fact table by one key. Drawn, it looks like a star. Ours lives in its own **schema** of the database (in PostgreSQL, a schema is a named group of tables, like a drawer: the shop's tables are in `public`, ours in `star`, so a table is called `star.dim_customer`):

```
                      dim_date (1,096 days)
                      ▲      ▲      ▲
         purchase_date_key   │   delivered_date_key
                 estimated_delivery_date_key
                             │
dim_customer ◄──── fact_order_items ────► dim_product
(96,096 people)    (112,650 items)        (32,951 products)
                   │              │
                   ▼              ▼
             dim_seller     dim_order_profile
             (3,095)        (49 combinations)
```

The fact table, `star.fact_order_items`, has three kinds of columns:

| Kind | Columns | Example (the first order of the Olist files) |
|---|---|---|
| Which order line | `order_id`, `order_item_id` | e481f51c..., item 1 |
| Keys to the dimensions | `customer_unique_id`, `product_id`, `seller_id`, `order_profile_key`, `purchase_date_key`, `estimated_delivery_date_key`, `delivered_date_key` | 7c396fd4..., 87285b34..., 3504c0cb..., 17, 20171002, 20171018, 20171010 |
| Measures | `price`, `freight_value` | 29.99, 8.72 |

Every question then has the same shape: start at the fact table, join the dimensions the question names, filter and group by their columns, add up the measures. "Revenue per category per month" joins two dimensions; "per customer state" joins one.

Notice the proportions, typical of a star: the fact table is **long and narrow** (many rows, mostly keys and numbers), the dimensions **short and wide** (few rows, many descriptive columns). In a big company the fact table may have billions of rows and the customer dimension millions.

### 3. What one row of a dimension stands for

Each dimension needs its own small "grain" decision, and the shop's data decides some of them for us.

**The customer is a person.** In the shop's tables, `customers` has 99,441 rows, exactly one per order, because Olist gives a new `customer_id` to every order. The person is `customer_unique_id`: **96,096 people**. A customer dimension keyed by `customer_id` would be a copy of the orders, not a table of customers: "how many customers bought twice?" would answer zero, and Priya's two reports would keep disagreeing. So `dim_customer` has one row per `customer_unique_id`, and the fact table carries that key.

That raises a real question. **2,997 people** placed more than one order, and one person's orders can carry different addresses: 250 people used more than one zip code, 122 more than one city, **39 more than one state**. Person `d44ccec1...` ordered from São Paulo (SP) in May 2017, from Navegantes (SC) in September and from Aracati (CE) in November. One row per person can hold one address. Our rule, written in the build: **the address of the person's latest order**. So `dim_customer` says Aracati, CE, and all three orders count for CE. This is a choice, and it moves money: asked per customer state, the per-order addresses and our rule disagree in 18 states, and 3,450.96 reais move from one state to another. Keeping every address with the dates it was valid, so that the May order stays in SP, is the job of 'History: slowly changing dimensions'.

**The product carries its category name, decided once.** `dim_product` has one row per product (32,951), with the English category name already in it. The rule for the awkward cases is written once in the build: the 13 products of the 2 categories that `category_translation` lacks keep their Portuguese name, and the 610 products without a category get the label `unknown` instead of NULL ('NULL: the value that is not there'), so that a report grouped by category shows a row called `unknown` rather than a blank. Every report that uses the star gets the same rule without knowing it exists.

**The seller** is one row per seller (3,095), with zip code, city and state.

### 4. The date dimension: a calendar made by us

`dim_date` is not read from the shop at all. It is a **calendar** that the build generates: one row for every day from 1 January of the first year in the data to 31 December of the last, 2016 to 2018, **1,096 days** (2016 was a leap year: 366 + 365 + 365). It includes the days on which nothing was sold, like the date spine of 'Time, dates and missing days'. 'Grain, facts and dimensions' gave the reasons for such a table (some facts about a day no function knows, one definition for everyone, every day present); this page builds the shop's, with the columns that page asked for:

| date_key | full_date | year | month_name | year_month | iso_year | iso_week | iso_weekday | weekday_name | is_weekend | holiday_name | is_holiday | shop_event |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 20171002 | 2017-10-02 | 2017 | October | 2017-10 | 2017 | 40 | 1 | Monday | false | | false | |
| 20171012 | 2017-10-12 | 2017 | October | 2017-10 | 2017 | 41 | 4 | Thursday | false | Our Lady of Aparecida | true | |
| 20171124 | 2017-11-24 | 2017 | November | 2017-11 | 2017 | 47 | 5 | Friday | false | | false | Black Friday |

(The table also has `quarter` and `day_of_month`.) Most columns come from PostgreSQL's date functions, computed once in the build. Two need knowledge that no function has, and the build writes them from sources:

- **Holidays.** Brazil's national holidays with a fixed date in 2016 to 2018 come from federal law: Lei 662/1949 as rewritten by Lei 10.607/2002 lists 1 January, 21 April (Tiradentes), 1 May, 7 September (Independence), 2 November, 15 November (Republic) and 25 December; Lei 6.802/1980 adds 12 October (Our Lady of Aparecida). That makes eight. We add **Good Friday**, two days before Easter: it is not national, but Lei 9.093/1995 lets each city declare up to four religious holidays "including Good Friday", and most do. Not in the list: 20 November, which Lei 14.759 made a national holiday only in December 2023, after the data ends. So 9 holidays a year, 27 in the calendar.
- **Shop events**, days that change sales without being holidays: **Carnival** Monday and Tuesday (48 and 47 days before Easter; by law not a national holiday, but most of the country stops) and **Black Friday** (the day after the fourth Thursday of November, copied from the United States). In the week of 20 to 26 November 2017 the shop had about 200 to 280 orders a day, and **1,166** on Black Friday.

Good Friday and Carnival move with Easter, so the build computes Easter Sunday for each year with a well-known formula of whole-number arithmetic (the "anonymous Gregorian algorithm", in `easter_sunday()`; the tests check it against known dates: 16 April 2017, 1 April 2018). Without the calendar, the query of question 3 below carries its own list of the nine holiday dates of 2017, and a second analyst's copy may forget one. With it, the list lives in one place, and a report writes `WHERE is_holiday`.

**The date key.** The key of a day is the whole number **YYYYMMDD**: 24 November 2017 is 20171124. Read it as "year, month, day, written together". It is readable by a person, it sorts in the order of time (20171124 < 20171201), and it is the same number in every build. Whether the fact table should point to the date this way, or with another key, is decided for good in 'Keys'.

**One calendar, three roles.** The fact table has three dates: when the order was bought, when delivery was promised, and when it arrived. All three keys point to the same `dim_date`. A dimension used in several roles like this is called a **role-playing dimension**. The arrival date is empty (NULL) for the 2,454 items of the 2,190 orders that were never delivered; what to do with a key that points to nothing is a topic of 'Keys'.

### 5. A key with no table, and a table of leftovers

**Degenerate dimension.** After the customer, the dates and the order's status went into their dimensions, nothing about the order is left to describe: a table `dim_order` would hold only `order_id`. So `order_id` stays in the fact table as a plain column, with no table of its own. Kimball calls that a **degenerate dimension**: a dimension key without a dimension table. It is still useful: `count(DISTINCT order_id)` counts orders, and "items per order" needs it. Receipt numbers, invoice numbers and ticket numbers are the usual examples.

**Junk dimension.** Three small descriptions of an order are left over: its **status** (8 values: delivered, shipped, canceled, ...), its **payment types** (how it was paid, in one text: `credit_card`, `boleto` (a Brazilian payment slip), `credit_card+voucher`, ... 7 values plus `none` for the one order without a payment row) and whether it was **paid in installments** (true or false). Three choices:

- Three text columns on every fact row: 112,650 copies of strings like `credit_card+voucher`, and three more things for every report to get right.
- Three tiny dimension tables: three more keys and three more joins for almost nothing.
- **One table of the combinations that really occur**, with one small key on the fact row. That is a **junk dimension** (Kimball's name; such a table is also called a **transaction profile**). Ours, `dim_order_profile`, could have 8 × 8 × 2 = 128 combinations; only **49** occur. Kimball's advice is the same: keep only the combinations found in the data.

So the fact row of the first order carries `order_profile_key = 17`, and row 17 of `dim_order_profile` says: delivered, `credit_card+voucher`, not in installments. The numbers 1 to 49 are made up by the build, in alphabetical order of the combinations, so a new combination next month would renumber the rows after it. Keys that never change are the subject of 'Keys'.

A trap the junk dimension removes: payments belong to the **order**, items to the order's lines. Joining `order_payments` straight onto `order_items` fans out ('Joins and their traps'): the revenue of delivered orders becomes **13,813,828.71** on 115,035 rows instead of **13,221,498.11** on 110,197. The build brings the payments to one row per order once, in its staging step, and the star cannot make that mistake again.

### 6. The snowflake, and why a star stays flat

A **snowflake schema** is a star whose dimensions are themselves normalized: split into a chain of tables, each linked to the next by a key, so the drawing branches out like a snowflake. Our product dimension, snowflaked:

```
fact_order_items ──► sf_product ──► sf_category ──► category_tree (parent ──► parent ──► ...)
                     product_id     Portuguese and  the made-up tree of 'CTEs, subqueries
                     category key   English name    and views': group, then department
```

"Revenue per department" then needs three joins from the fact table, and, because the tree's depth differs from category to category (`auto` sits right below a department, `small_appliances` three levels deeper), a recursive walk up the tree **inside every query**. The star does that work **once, in the build**: the product table gets the category and the department as plain columns, so the question needs one join and one `GROUP BY department`. Putting the columns of the outer tables into the dimension itself is called **flattening** it; it is denormalization on purpose ('Keys and normal forms'). The price: the department name is written again on every product row (11,295 rows say `home`), and if a category moves to another department, the build must rewrite those rows. Since the build rewrites the whole star anyway, that price is small.

Why a star flattens:

- **Shorter, simpler queries.** Every question is "fact table plus the dimensions it names", one join each. People and the tools that write SQL for them get it right more often. Kimball's own advice is to avoid snowflakes, because business users find them hard to understand and navigate.
- **Fewer joins**, so less work per query and fewer ways for a join to lose or repeat rows.
- **Repetition is cheap here.** Dimensions are small next to the fact table: all product rows together take 6.4 MB, the fact table 31.4 MB.

When a snowflake is still fine: a dimension that is huge, with large repeated groups of columns; a hierarchy that several dimensions share and that must change in one place; a tool that expects it. Warehouses that store by column ('Row store or column store?') compress repeated names well, which makes flattening cheaper still. One more trap: **Snowflake** is also the name of a company that sells a cloud data warehouse. A "snowflake schema" has nothing to do with it; you can build a star in Snowflake and a snowflake in PostgreSQL.

### 7. From the shop's tables to the star: the build

[`src/orbit/star/build.py`](../../src/orbit/star/build.py) builds the star with SQL run from Python (a later phase, 'dbt: SQL as code', moves the same SQL into a tool made for it). Its steps, all inside **one transaction**:

1. **Start from the same place.** `CREATE SCHEMA IF NOT EXISTS star`, then `DROP TABLE IF EXISTS` on this module's six tables. Later modules of this phase add their own tables to `star` and are run after this one.
2. **Staging.** A **staging table** is a table where source data is gathered and cleaned on its way into the model. `stg_orders` holds one row per order (99,441) with the person behind it, the status, the payments brought to one row and the three dates; `stg_customers` one row per person with the address of the latest order. Why tables and not CTEs? `stg_orders` is read by three later steps (the calendar's range, the junk dimension and the fact table), a temporary table keeps its rows for all of them, and it gets `ANALYZE` so that PostgreSQL plans the later joins well ('CTEs, subqueries and views'). They are created `TEMPORARY ... ON COMMIT DROP`: only this connection sees them, and they disappear at the commit, so the schema `star` holds only the finished model. (Big warehouses usually keep staging tables in a schema of their own and leave them there for inspection; at our size, rebuilding them takes under a second.)
3. **The dimensions**: `dim_customer`, `dim_product`, `dim_seller`, `dim_date`, `dim_order_profile`.
4. **The fact table**, first without foreign keys; then the seven **foreign keys** are added (each key column must exist in its dimension, so no fact row can point to nothing). Adding them **after** the insert lets PostgreSQL check each key once for all rows; declared in `CREATE TABLE`, each of the 112,650 rows is checked against seven dimensions as it arrives. We measured both: **3.5 to 3.8 s** with the keys declared first, **1.2 to 1.3 s** with the keys added after (medians of 5 runs, three runs of the script; PostgreSQL's documentation on loading data, "Populating a Database", gives the same advice). Then `ANALYZE` on the new tables.
5. **Checks.** The star must agree with the shop: as many items (112,650), the same revenue (13,591,643.70) and freight (2,251,909.54) to the cent, the same number of orders with items (98,666), one row per person (96,096), product and seller. Such a comparison of a model with its source is called a **reconciliation**. If any number differs, the build raises an error before the commit, the transaction is rolled back, and the old tables stay as they were.
6. **Commit**, then print the counts and sizes.

**Idempotent.** A second run deletes this module's tables and builds the same ones again from the same source, so running once or ten times leaves the same star ('Idempotency: safe to run twice'). Nothing in it depends on the clock or on chance. The proof: a fingerprint of the whole fact table was `4cb2673b...` after each run (`md5` is a function that turns any text into 32 characters, and one changed character changes them completely; here the text is all the fact rows in order). And because of the one transaction, someone who reads the star during a rebuild waits and then sees the new tables, never half of them ('Meet the data: load the shop into Postgres'). **Undo:** `DROP SCHEMA star CASCADE;` deletes the whole schema, with whatever later modules added; the shop's tables are never touched.

**Keys, for now.** The dimensions use the source's own identifiers as keys (`customer_unique_id`, `product_id`, `seller_id`): **natural keys** (keys that come from the source system). It keeps this first build short, and it has two costs that the next page, 'Keys', removes: we depend on Olist never changing or reusing an identifier, and every key is a 32-character text, which is why the fact table (31.4 MB) is bigger than `order_items` itself (25.7 MB), although it has no text besides the keys.

### 8. The same questions, asked of both

The practice asks four questions twice, of the shop's tables and of the star, and a fifth of the snowflake and the flat product table. Every pair gave **exactly the same rows** (compared row by row by `compare.py`). Medians of 7 runs, the range over 3 runs of the script:

| Question | Shop: joins, lines, ms | Star: joins, lines, ms |
|---|---|---|
| 1. Revenue per category per month (1,283 rows) | 3, 10, 294 to 298 | 2, 9, 75 to 87 |
| 2. Revenue and people per customer state (27 rows) | 4, 15, 557 to 571 | 1, 7, 317 to 323 |
| 3. Working days, weekends, holidays of 2017 (3 rows) | 2, 23, 165 to 169 | 1, 13, 118 to 120 |
| 4. Delivered orders by payment (9 rows) | 2, 17, 655 to 657 | 1, 9, 342 to 344 |
| 5. Revenue per department (7 rows): snowflake / flat | 4, 16, 65 | 1, 7, 49 to 50 |

What the numbers say:

- **Shorter and with fewer joins**, every time. The biggest gains are where the shop's version must repeat a rule: the person's latest state (question 2: a `DISTINCT ON` step, which keeps one row per person, and 4 joins against 1 join), the payments brought to one row per order (question 4), the list of holidays (question 3).
- **The same meaning is the real gain.** The shop's version of question 2 is only right because it repeats the build's rule. Written the natural way, with each order's own address, it gives other numbers: SP 5,202,955.05 reais and 39,981 people instead of 5,205,024.43 and 39,975, and 38 people counted in two states. Neither is wrong; they answer different questions. The star makes everyone answer the same one.
- **Faster, here by about 1.3 to 4 times**, for a reason you can see in the plan. `EXPLAIN (ANALYZE, BUFFERS)` of question 1 ('Indexes and query plans'): the shop's version joins the 99,441 orders to get a date (PostgreSQL builds a **hash table**, a lookup table in memory, from one side of a join; this one was too big and went to disk in 2 batches), then cannot estimate how many month-and-category groups `to_char(...)` makes, chooses to sort all 112,650 rows, and the sort spills to disk ("external merge, Disk: 4232kB"); it read 4,597 **pages** (the 8 kB blocks a table is stored in). The star's version joins a calendar of 1,096 rows instead, groups in memory (a **hash aggregate**: one running total per group, kept in a lookup table, here 721 kB) and read 3,222 pages. At this size speed is the smaller gain: every query finished in under a second either way. 'One big table or a star?' measures the speed question properly, against a single wide table.
- **The snowflake is a little slower and much longer.** 16 lines with a recursive CTE against 7 lines; 65 ms against 49 to 50 ms. Here the cost of snowflaking is in the writing, not in the waiting.

### Key terms

| Term | Meaning |
|---|---|
| **Data warehouse** | A database for analysis, kept apart from the live systems; data is copied in by a pipeline and reshaped for questions |
| **Dimensional modeling** | Designing a warehouse as facts (events with numbers) and dimensions (their descriptions), in four steps: business process, grain, dimensions, facts |
| **Star schema** | A fact table in the middle with dimension tables around it, each joined to it by one key |
| **Snowflake schema** | A star whose dimensions are normalized into chains of tables, such as product, then category, then department |
| **Flattening** | Copying the columns of outer tables into the dimension itself, so one join reaches them, such as the department on every product row |
| **Schema (PostgreSQL)** | A named group of tables inside one database, such as public for the shop and star for the model |
| **Staging table** | A table where source data is gathered and cleaned on its way into the model, used by several later steps |
| **Degenerate dimension** | A dimension key kept in the fact table without a table of its own, such as order_id |
| **Junk dimension** | One small table of the combinations of several small flags and codes that really occur, such as status, payment types and installments (49 rows) |
| **Date key** | The day written as the whole number YYYYMMDD, such as 20171124: readable, sortable, stable |
| **Role-playing dimension** | One dimension used in several roles by the same fact table, such as dim_date for the purchase, promised and delivered dates |
| **Reconciliation** | Comparing a model with its source (row counts, sums to the cent) to prove that nothing was lost or counted twice |
| **Natural key** | A key that comes from the source system, such as Olist's product_id |

### Common mistakes

- Keying the customer dimension by Olist's `customer_id`: it is new for every order, so the "customer" table becomes a copy of the orders (99,441 rows for 96,096 people).
- Picking "the" address of a person who moved without saying which one. Write the rule down (here: the latest order's address) and know what it does to the numbers (3,450.96 reais move between 18 states).
- Leaving NULL in a dimension's descriptive columns: reports then show a blank group. Use a label such as `unknown`, decided once in the build.
- Computing holidays, weekdays and months inside every query instead of keeping a calendar table; and a calendar that starts at the first sale instead of covering whole years, so that days without sales are missing.
- Copying a holiday list from memory. Brazil's 20 November became national only in 2023; a list made today would mark it in 2017. And Good Friday and Carnival move every year with Easter.
- Joining `order_payments` onto `order_items` directly: revenue grows from 13,221,498.11 to 13,813,828.71. Bring payments to one row per order first, or keep them in a junk dimension.
- Making a tiny dimension table for every flag, or a junk dimension of every possible combination instead of the ones that occur.
- Snowflaking a dimension "to be tidy" and paying for it in every query; or, the other way round, flattening a dimension of millions of rows with large repeated groups.
- Confusing a snowflake schema with Snowflake, the company.
- A build that appends instead of rebuilding, commits table by table, or never compares its totals with the source.
- Declaring the foreign keys before a big insert: 3.5 to 3.8 s instead of 1.2 to 1.3 s here, and on very large loads it can run out of memory.

### Read more

- Kimball Group, [*Dimensional modeling techniques*](https://www.kimballgroup.com/data-warehouse-business-intelligence-resources/kimball-techniques/dimensional-modeling-techniques/): one short page per technique, including the [degenerate dimension](https://www.kimballgroup.com/data-warehouse-business-intelligence-resources/kimball-techniques/dimensional-modeling-techniques/degenerate-dimension/), the [junk dimension](https://www.kimballgroup.com/data-warehouse-business-intelligence-resources/kimball-techniques/dimensional-modeling-techniques/junk-dimension/), the [calendar date dimension](https://www.kimballgroup.com/data-warehouse-business-intelligence-resources/kimball-techniques/dimensional-modeling-techniques/calendar-date-dimension/) and the [snowflaked dimension](https://www.kimballgroup.com/data-warehouse-business-intelligence-resources/kimball-techniques/dimensional-modeling-techniques/snowflake-dimension/).
- Wikipedia, [*Star schema*](https://en.wikipedia.org/wiki/Star_schema) and [*Snowflake schema*](https://en.wikipedia.org/wiki/Snowflake_schema): drawings of both and their trade-offs.
- PostgreSQL docs, [*Populating a Database*](https://www.postgresql.org/docs/current/populate.html): why foreign keys are better added after a big load, and `ANALYZE` afterwards.
- PostgreSQL docs, [*CREATE TABLE*](https://www.postgresql.org/docs/current/sql-createtable.html): `TEMPORARY` and `ON COMMIT DROP`, used for our staging tables.
- Wikipedia, [*Public holidays in Brazil*](https://en.wikipedia.org/wiki/Public_holidays_in_Brazil), and the laws themselves on the Brazilian government's site planalto.gov.br: Lei 10.607/2002, Lei 6.802/1980 and Lei 14.759/2023.
- The book of this phase: Ralph Kimball and Margy Ross, *The Data Warehouse Toolkit* (third edition, Wiley, 2013), chapter 3, which designs a retail sales star with the four steps, a date dimension and a degenerate transaction number.

## Practice

Everything runs in one **terminal** (the text window where you type commands), in the project folder: `cd ~/orbit`. No graphics card is needed. The shop's database must be running: `docker compose -f infra/docker-compose.yml ps` should show `orbit-postgres` as `healthy`. This practice adds one thing that stays: the schema `star` with six tables. The shop's own tables are only read. **To undo:** `docker exec -it orbit-postgres psql -U orbit -d orbit -c "DROP SCHEMA star CASCADE;"`.

Everything this page needs, built from an empty `star` schema, is one command (step 1). Step 4 also needs the made-up category tree of 'CTEs, subqueries and views'.

Words again, briefly: the **fact table** holds one row per order item with the numbers to add up (price, freight); the **dimension tables** describe them (customer, product, seller, date); a **star schema** is the fact table with the dimensions around it; a **staging table** gathers source data on its way into the model; a **degenerate dimension** is a key with no table of its own (`order_id`); a **junk dimension** is one small table of the combinations of small codes that occur (status, payment types, installments); a **reconciliation** compares the model's counts and sums with the shop's.

### 1. Build the star (2 min)

```bash
uv run python -m orbit.star.build
```

`python -m orbit.star.build` runs the file [`src/orbit/star/build.py`](../../src/orbit/star/build.py) as a program. Open it while it runs: the top lists its six steps, and each step's SQL sits in a constant with a comment above it (`STEP_STAGE_ORDERS`, `STEP_DIM_DATE`, `STEP_FACT`, ...). What our server printed:

```
Building the star schema (one transaction):
  start: schema star, old tables deleted       0.01 s
  staging: one row per order                   0.71 s
  staging: one row per person                  0.23 s
  dim_customer                                 0.26 s
  dim_product                                  0.14 s
  dim_seller                                   0.01 s
  dim_date                                     0.03 s
  dim_date: holidays and shop events           0.00 s
  dim_order_profile                            0.03 s
  fact_order_items                             1.04 s
  fact_order_items: foreign keys               0.14 s
  statistics                                   0.44 s
  check items                            star        112,650  shop        112,650  ok
  check revenue (sum of price)           star  13,591,643.70  shop  13,591,643.70  ok
  check freight (sum of freight_value)   star   2,251,909.54  shop   2,251,909.54  ok
  check orders with items                star         98,666  shop         98,666  ok
  check people                           star         96,096  shop         96,096  ok
  check products                         star         32,951  shop         32,951  ok
  check sellers                          star          3,095  shop          3,095  ok

Committed in 3.5 s. Rows and size on disk:
  star.dim_customer            96,096 rows     14.0 MB
  star.dim_product             32,951 rows      6.4 MB
  star.dim_seller               3,095 rows      0.6 MB
  star.dim_date                 1,096 rows      0.2 MB
  star.dim_order_profile           49 rows      0.0 MB
  star.fact_order_items       112,650 rows     31.4 MB
```

- **3.4 to 3.7 s** for the whole build (four runs). The holidays and shop events are the one step written in Python (`mark_special_days`), because Easter needs a calculation. The slowest steps are the fact table (it joins 112,650 items to the staged orders and to the junk dimension) and the staging of the orders (it gathers four tables into one row per order).
- **The checks** are the reconciliation: each line compares a number of the star with the same number computed from the shop. The build commits only if every pair agrees.
- **52.6 MB** for the six tables together. `dim_customer` (14.0 MB) is large for four columns because its key is a 32-character text with an index on it; 'Keys' shrinks that.

**Run the command a second time.** Same counts, same checks: the build is idempotent.

### 2. Look inside (2 min)

```bash
docker exec -i orbit-postgres psql -U orbit -d orbit < sql/129-a-star-schema-for-the-shop/look.sql
```

(`docker exec -i orbit-postgres psql ...` runs psql, PostgreSQL's own tool for typing SQL, inside the container; `< file` feeds it the file [`look.sql`](../../sql/129-a-star-schema-for-the-shop/look.sql), which only reads.) What to look at in the output:

- **Part 2**, one fact row and its dimensions: the first order of the Olist files is item 1, 29.99 reais plus 8.72 freight, bought on `20171002` (a Monday, in `dim_date`), a `housewares` product (`utilidades_domesticas` in Portuguese), from a seller in Mauá, SP, by a person in São Paulo. Its `order_profile_key` is 17.
- **Part 3**, the calendar: the week of Black Friday (1,166 orders on Friday 24 November 2017, about 200 to 280 on the other weekdays), then the 12 special days of 2017: 9 holidays (Good Friday on 14 April) and 3 shop event days (Carnival on 27 and 28 February, Black Friday), each with its weekday.
- **Part 4**, the junk dimension: 49 rows, from `1 | approved | credit_card | f` to `49 | unavailable | voucher | f`. Row 17 is `delivered | credit_card+voucher | f`. Row 20 is the one delivered order without any payment row (`none`).
- **Part 5**, why the customer dimension is by person: person `d44ccec1...` with three `customer_id` values, in SP, SC and CE, and the one row `dim_customer` keeps: Aracati, CE, the latest.
- **Part 6**, a fingerprint of the whole fact table (`md5`: 32 characters computed from all its rows; one changed value changes them completely). Ours was `4cb2673b4ef86ec517969f336ca05188`, after the first build and after the second. Run step 1 again and this file again: the fingerprint must not change.

### 3. The same questions, two ways (3 min)

The four questions are in [`sql/129-a-star-schema-for-the-shop/questions.sql`](../../sql/129-a-star-schema-for-the-shop/questions.sql), each written twice: `q1_shop` against the shop's tables and `q1_star` against the star. Open it and read one pair side by side, for example question 3, where the shop's version carries its own list of the nine holiday dates of 2017. Then let the script run them all:

```bash
uv run python sql/129-a-star-schema-for-the-shop/compare.py
```

[`compare.py`](../../sql/129-a-star-schema-for-the-shop/compare.py) runs each query once to warm up and 7 more times, prints the median, counts joins and lines, and checks that both queries of a pair return exactly the same rows. Ours (one of three runs):

```
query           rows  joins  lines  median ms   same answer?
q1_shop         1283      3     10      293.9
q1_star         1283      2      9       76.7   True
q2_shop           27      4     15      571.2
q2_star           27      1      7      322.5   True
q3_shop            3      2     23      168.8
q3_star            3      1     13      119.7   True
q4_shop            9      2     17      655.1
q4_star            9      1      9      342.5   True
q5_snowflake       7      4     16       65.1
q5_star            7      1      7       49.7   True

q4 with order_payments joined directly: revenue 13,813,828.71 on 115,035 rows
```

The last line is the fan-out trap of theory part 5: the true revenue of delivered orders is 13,221,498.11. To see the answers themselves, run the SQL file in psql (it prints every pair):

```bash
docker exec -i orbit-postgres psql -U orbit -d orbit < sql/129-a-star-schema-for-the-shop/questions.sql | less
```

(`| less` shows the long output one screen at a time: space for the next screen, `q` to quit.) Question 3, for 2017:

```
 kind_of_day | days | orders | orders_per_day | items_per_order | revenue_per_order
-------------+------+--------+----------------+-----------------+-------------------
 holiday     |    8 |    870 |          108.8 |           1.140 |            138.17
 weekend     |  104 |  10433 |          100.3 |           1.127 |            136.02
 working day |  249 |  33276 |          133.6 |           1.145 |            138.73
```

Holidays sit between weekends and working days in orders per day, and baskets hardly change. Eight holidays, not nine: the shop had no order on 1 January 2017, and the query counts only days that had orders. (The `CASE` checks holidays first, so a holiday on a weekend counts as a holiday.) Then look at the plans of question 1:

```bash
uv run python sql/129-a-star-schema-for-the-shop/compare.py --explain q1
```

In `q1_shop`, find `Sort Method: external merge  Disk: 4232kB` (the sort spilled to disk) and `Buffers: shared hit=4 read=4597` at the top (pages read); in `q1_star`, `HashAggregate ... Memory Usage: 721kB` and `read=3222`. Theory part 8 explains both.

### 4. The snowflake (2 min)

The snowflake uses the made-up category tree of 'CTEs, subqueries and views'. The first command (re)creates it (safe to run again: it deletes and rebuilds only that table); the second builds the snowflake and the flat product table as temporary tables (gone when psql ends) and asks "revenue per department" of both:

```bash
docker exec -i orbit-postgres psql -U orbit -d orbit -v ON_ERROR_STOP=1 -1 < sql/017-ctes-subqueries-and-views/category_tree.sql
docker exec -i orbit-postgres psql -U orbit -d orbit < sql/129-a-star-schema-for-the-shop/snowflake.sql
```

(`-v ON_ERROR_STOP=1` stops at the first error; `-1` runs the file as one transaction.) Open [`snowflake.sql`](../../sql/129-a-star-schema-for-the-shop/snowflake.sql) next to the output. The snowflake query walks the tree with a recursive CTE (a named step that calls itself) **every time it runs**; the flat table did that walk **once**, when it was built, and the question becomes one join. Both print the same seven rows, `home` first. The last table shows the price of flattening: the department name repeated on every product row (11,295 rows say `home`). `compare.py` from step 3 timed this pair as `q5`.

### 5. The tests (1 min)

```bash
uv run pytest tests/test_star_build.py
```

[`tests/test_star_build.py`](../../tests/test_star_build.py): nine tests need no database. They check the date key, Easter and Black Friday on known dates, the holidays and events of 2017, the order of the build's steps, that every table the build creates is one it also deletes, that the fact table has a foreign key to every dimension, that the staging tables vanish at commit, that the practice queries come in pairs, and that question 3's list of holidays is the build's list. The tenth needs the database (it is skipped when PostgreSQL cannot be reached): it runs the whole build **twice inside one transaction**, checks that both runs give the same counts and the same fingerprint, checks the 27 holidays and 9 shop event days of the calendar, asks the four questions of both sides, and then rolls everything back. 10 tests, about 10 s on our server.

### What you built

- The shop's star schema in the schema `star`: `fact_order_items` (112,650 order items: price, freight, order_id as a degenerate dimension) with `dim_customer` (96,096 people), `dim_product` (32,951, English category names), `dim_seller` (3,095), `dim_date` (1,096 days with weekdays, ISO weeks, Brazil's holidays and the shop's big days) and `dim_order_profile` (a junk dimension of 49 combinations)
- The build: [`src/orbit/star/build.py`](../../src/orbit/star/build.py), `uv run python -m orbit.star.build`: staging, dimensions, facts, foreign keys added after the load, reconciliation checks, one transaction, safe to run again
- The questions and the comparison: [`sql/129-a-star-schema-for-the-shop/`](../../sql/129-a-star-schema-for-the-shop/) (`questions.sql`, `snowflake.sql`, `look.sql`, `compare.py`, and `time_foreign_keys.py` for the two ways of adding foreign keys)
- Tests: [`tests/test_star_build.py`](../../tests/test_star_build.py)

**For the assistant:** the shop's analytical model lives in the schema `star` and is built by `uv run python -m orbit.star.build`, which owns the six tables listed in `orbit.star.build.TABLES` and deletes and rebuilds only those. Later modules of this phase add their own tables and are run after it. Analytical questions about the shop should read the star (fact table plus the dimensions they name), not the shop's tables.

## Quiz after

These questions are about what you built and saw. Write your answer on the **Your answer** line under each question. Answer all 10 first, and only then check them in [Answers: quiz after](#answers-quiz-after) at the end of this page.

Reminder: a **fact table** holds events with numbers to add up (ours: one row per order item); a **dimension table** describes them (customer, product, seller, date); a **star schema** is a fact table with dimension tables around it; a **staging table** gathers source data on its way into the model.

**1.** Which description fits the star schema we built?

- A. One wide table with every column of the shop's nine tables
- B. The shop's nine tables, copied into a second schema
- C. A chain of tables, each pointing to the next: items to orders, orders to customers, customers to cities
- D. One table of order items in the middle, with price and freight and a key to each of the tables around it (customers, products, sellers, dates, order profile), each joined to the middle by one key

**Your answer:**

**2.** Why is `dim_customer` one row per `customer_unique_id` (96,096 rows) and not one row per `customer_id` (99,441)?

- A. To save disk space
- B. Olist gives a new `customer_id` to every order; the person is `customer_unique_id`, and a dimension of customers must describe people, or "customers who bought twice" would be zero
- C. Because `customer_id` contains NULLs
- D. Because PostgreSQL limits a primary key to 96,096 values

**Your answer:**

**3.** The fact table has a column `order_id`, but there is no table `dim_order`. What is `order_id` here?

- A. A mistake: every key needs its dimension table
- B. A degenerate dimension: a dimension key without a table, because everything else about the order already went into other dimensions; it still counts orders and groups items into orders
- C. A measure, to be added up
- D. A foreign key to the shop's `orders` table

**Your answer:**

**4.** `dim_order_profile` has 49 rows. What are they?

- A. The 49 sellers with the most orders
- B. One row for every possible combination of status, payment types and installments
- C. The combinations of status, payment types and installments that really occur in the data, each with one small key that the fact row carries: a junk dimension
- D. One row per payment of the order

**Your answer:**

**5.** Why does the star have a calendar table, `dim_date`, instead of computing everything from the purchase timestamp in each query?

- A. Because PostgreSQL cannot compute a weekday
- B. Some facts about a day cannot be computed by a date function, such as Brazil's holidays and the shop's big days; the calendar keeps them, and the weekday and month, in one place, for every day of 2016 to 2018 (1,096 rows), also the days without orders
- C. Because the purchase timestamp is stored as text
- D. To make the fact table wider

**Your answer:**

**6.** In `snowflake.sql`, revenue per department needs a recursive CTE in the snowflake version and one join in the flat version. What did the flat version do differently?

- A. It used an index on the department
- B. It ignored the products without a category
- C. It joined the tree in a fixed number of steps
- D. It walked the tree once, when the flat product table was built, and stored the department as a plain column of every product row; the snowflake walks it in every query

**Your answer:**

**7.** The build gathers one row per order into the staging table `stg_orders`, created `TEMPORARY ... ON COMMIT DROP`. Why a staging table here, and why that kind?

- A. Because CTEs are not allowed in a transaction
- B. To keep the data after the build, for later debugging
- C. To make the build slower but safer
- D. Three later steps read it (the calendar's range, the junk dimension, the fact table), so it is computed once and analyzed; ON COMMIT DROP deletes it at the commit, so the schema `star` holds only the finished model

**Your answer:**

**8.** You run `uv run python -m orbit.star.build` twice. The fingerprint of the fact table (an `md5` of all its rows: 32 characters that change completely if one value changes) was `4cb2673b...` both times. What makes the build idempotent?

- A. Each run deletes this module's tables and builds them again from the same source, in one transaction, with nothing from the clock or from chance in the data
- B. The second run notices that the tables exist and does nothing
- C. PostgreSQL ignores rows it has seen before
- D. The second run only adds the rows that changed

**Your answer:**

**9.** Filling the fact table took about 3.7 s with the foreign keys in `CREATE TABLE`, and about 1.3 s with the keys added after the insert. Why?

- A. Foreign keys added later are not checked at all
- B. The second way inserts fewer rows
- C. Declared first, every arriving row is checked against seven dimensions one by one; added after, PostgreSQL checks each key once for all rows together
- D. The second way skips the primary key

**Your answer:**

**10.** Question 1 (revenue per category per month) took about 295 ms on the shop's tables and 75 to 87 ms on the star, with identical answers. What did `EXPLAIN (ANALYZE, BUFFERS)` show as the main reason?

- A. The shop's version joined 99,441 orders to get a date and sorted all 112,650 rows, spilling to disk; the star's version joined a calendar of 1,096 days and grouped in memory, reading fewer pages
- B. The star's tables have more indexes
- C. The star is a column store
- D. The shop's version returned more rows

**Your answer:**

**Done?** Check yourself in [Answers: quiz after](#answers-quiz-after).

## Interview questions

After this iteration you can answer these. Pick two, say your answer out loud in under 2 minutes, then compare with the [model answers](#answers-interview-questions) at the end of this page.

A few words appear in almost every question:

- **Fact table:** a table of events with numbers to add up, such as one row per item sold with its price.
- **Dimension table:** a table that describes the events, such as customers, products and dates; reports filter and group by its columns.
- **Star schema:** a fact table in the middle with dimension tables around it, each joined by one key.
- **OLTP database:** the live database of an application, with many small changes all day, usually normalized (every fact stored once).

### Data engineering

**1. Design a star schema for an online shop.**

*Start with the four steps: the business process, the grain, the dimensions, the facts. Then name the tables, their keys and a few columns, and say how one question would be answered.*

**2. Star schema or snowflake schema: what is the difference, and which do you choose?**

*Think of a product with a category inside a department: where does the department live in each design, and what does each cost in queries and in storage?*

**3. What are a degenerate dimension and a junk dimension? Give an example of each.**

*Think of the order number on an order line, and of the small flags of an order: status, payment type, installments.*

**4. You have an OLTP database in third normal form. How do you turn it into a warehouse model?**

*Think of the steps: choose the questions and the grain, stage the source, build dimensions and facts, decide the rules for awkward data, and prove that nothing was lost.*

**5. Why does a warehouse have a date dimension? What goes into it?**

*Think of what you cannot compute from a timestamp, the days without sales, and one table used for several dates.*

**6. How do you know that a new warehouse table is right?**

*Think of comparing counts and sums with the source, checking that every key finds its dimension, and running the same question both ways.*

### From the question banks

The folder [questions/](../../questions/) holds three lists of interview questions, with an estimate of how often each one is asked: **AI** (AI engineering), **DE** (data engineering) and **ML** (machine learning engineering). The number is the question's number in its list. This iteration prepares you for the questions below. Ask yourself each one. The last column says where on this page the answer is.

| Bank | Question | Where the answer is |
|---|---|---|
| DE 71 | Design a star schema for an e-commerce shop. | [Interview question 1](#answers-interview-questions), [Theory, parts 2 to 5](#2-the-star-schema-of-the-shop) and [Practice, steps 1 and 2](#1-build-the-star-2-min) |
| DE 77 | Star schema or snowflake schema? | [Interview question 2](#answers-interview-questions), [Theory, part 6](#6-the-snowflake-and-why-a-star-stays-flat) and [Practice, step 4](#4-the-snowflake-2-min) |
| DE 90 | What are degenerate and junk dimensions? | [Interview question 3](#answers-interview-questions), [Theory, part 5](#5-a-key-with-no-table-and-a-table-of-leftovers) |
| DE 99 | How do you go from an OLTP database in third normal form to a warehouse? | [Interview question 4](#answers-interview-questions), [Theory, parts 1, 7 and 8](#7-from-the-shops-tables-to-the-star-the-build) |

## Finish

1. Add a row for this iteration to the [progress table](../README.md#progress), with your two quiz scores and the date, for example:

```
| 129 | [A star schema for the shop](phase-12-data-modeling/129-a-star-schema-for-the-shop.md) | Build | 6/10 | 9/10 | 2027-04-12 |
```

2. Add what you measured to the [scoreboard](../../docs/scoreboard.md), with your own numbers from practice steps 1 and 3 (put the next free number in the first column):

```
| N | 129 · A star schema for the shop | Star schema of the shop (6 tables, 112,650 fact rows) built in one transaction with reconciliation checks; 4 business questions, median of 7 runs, 3 runs of the script | build 3.4-3.7 s, 52.6 MB; star 75-87 / 317-323 / 118-120 / 342-344 ms, 1-2 joins | the shop's tables: 294-298 / 557-571 / 165-169 / 655-657 ms, 2-4 joins; identical answers | `uv run python -m orbit.star.build`; `uv run python sql/129-a-star-schema-for-the-shop/compare.py` |
```

3. Update the counts in the README (how many iterations you have finished, how ready you are for each interview, how far the next milestone is):

```bash
uv run python scripts/build_roadmap.py
```

4. Save a snapshot of your work in git (the project's history) and upload it. `git status` first: nothing under `data/` and no `.env` may be in the list (they are in `.gitignore`):

```bash
git status
git add -A
git commit -m "Iteration 129: A star schema for the shop"
git push
```

## Answers

Open each part only after you have answered its questions.

### Answers: quiz before

**1. B.** Taught in 'Keys and normal forms', theory part 9. Normalization keeps every fact in one place, so the many small changes of OLTP (an order placed, a status changed) cannot make the data contradict itself. For reading large amounts (OLAP), wide denormalized tables are normal, built from the normalized source of truth and rebuilt rather than edited. This page builds exactly such a copy: the star.
*Why not the others:* A: that page measured the opposite: its report took about 105 ms on the five split tables and 43 ms on the wide sheet. C: the split made the data bigger (32.9 MB to 45.4 MB); it bought correctness. D: the shop's database keeps them, and its keys refused wrong data in the practice of 'Meet the data: load the shop into Postgres'.

**2. B.** Taught in 'Joins and their traps', theory parts 4 and 5. Each of the 3 items finds both payments, so the join gives 3 × 2 = 6 rows, and every price is added twice. A number may only be added up at its own grain. This page meets the same trap: joining payments onto items raised the revenue of delivered orders from 13,221,498.11 to 13,813,828.71.
*Why not the others:* A: a join keeps one row per matching pair, not per item. C: joins do not need unique keys; that is exactly why fan-out happens. D: SQL never divides anything by itself.

**3. D.** Taught in 'CTEs, subqueries and views', theory part 5. A CTE exists only while its query runs. A temporary table keeps its rows for the connection, can be indexed, and needs a manual `ANALYZE` because the automatic cleaner never visits temporary tables. The build of this page uses that for its staging tables.
*Why not the others:* A: only the connection that made it sees a temporary table. B: a CTE has no such limit. C: it is deleted when the connection ends, long before any restart.

**4. C.** Taught in 'Time, dates and missing days', theory part 2. A `timestamp` without time zone is a wall-clock reading; Olist's readings are on Brasília's clock, the shop's clock, so `::date` gives the shop's day. The build makes the date keys the same way: `to_char(order_purchase_timestamp, 'YYYYMMDD')`.
*Why not the others:* A: that treats the reading as a reading on the UTC clock and converts it to a moment, whose date then depends on the session's clock; it can move orders to another day. B: it has a date and a time of day, only no zone. D: that gives the day of the month (1 to 31), not the date.

**5. D.** Taught in 'Indexes and query plans', theory part 3. `EXPLAIN` shows the plan and the planner's estimates without running the query; `EXPLAIN ANALYZE` runs it and adds the real times and rows of every step, so you see where estimates and reality part. This page uses it, with `BUFFERS`, to explain why question 1 is faster on the star.
*Why not the others:* A: neither reformats SQL. B: `\d table` in psql lists the indexes. C: that is `EXPLAIN` alone.

**6. A.** Taught in 'Meet the data: load the shop into Postgres', theory part 6. Inside a transaction, nothing counts until the commit; a failure rolls everything back, the deletes included, so the old nine tables are still there. The star's build works the same way: its checks raise an error before the commit, and the old star stays.
*Why not the others:* B: the tables loaded before the failure belong to the same uncommitted transaction. C: the DROP is undone too. D: COPY loads all of a file or nothing.

**7. C.** Taught in 'Idempotency: safe to run twice', theory part 6. The proof of idempotency is "run once, fingerprint, run again, compare". A column filled from the clock makes every run's bytes different, so the comparison can never pass. Keep the run's time in the log. The star's build has no such column, which is why its fingerprint is the same after every run.
*Why not the others:* A: `now()` costs almost nothing. B: one timestamp is 8 bytes. D: `now()` is the same for a whole transaction, and colliding is not the problem; comparing is.

**8. B.** Taught in 'Row store or column store?', theory part 4. A data warehouse is a database for analysis kept apart from the live systems; the big cloud ones (BigQuery, Snowflake, Redshift) store data by column, because analysis reads few columns of many rows. This page builds a warehouse-shaped model inside PostgreSQL, a row store, next to the shop.
*Why not the others:* A: that is the OLTP database. C: files on a disk are a lake at best; a warehouse is a database. D: that is a key-value store, such as Redis.

**9. D.** Taught in 'Keys and normal forms', theory part 6. The key decides the category, and the category decides its English name, so the English name depends on the key only through a column that is not a key: a transitive dependency, which breaks 3NF. The split moved it into a table of categories. A snowflake schema keeps that split inside a dimension; this page's star puts the English name back into the product table on purpose.
*Why not the others:* A: a partial dependency is on part of a composite key, such as `order_id → order_status` in a table keyed by order and item. B: each product has one category; nothing here is many-to-many. C: a candidate key decides every column of the table; `product_id` alone does not decide the order or the price.

**10. A.** Taught in 'CTEs, subqueries and views', theory part 4. Each join climbs one level; with leaves at depths 2 to 4, no fixed number of joins fits every category. The recursive CTE repeats its step until nothing new is found (rounds of 1, 6, 23, 62 and 5 rows). On this page, the snowflake query needs that walk every time, and the flat table does it once.
*Why not the others:* B: `category_tree` is a plain table of (category, parent). C: a self-join is allowed; the recursive step is one. D: GROUP BY groups rows; it cannot follow a chain of parents.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress).

Now go back up and read the [theory](#theory).

### Answers: quiz after

**1. D.** A star schema is a fact table in the middle (ours: `fact_order_items`, one row per order item, with the measures price and freight) and dimension tables around it, each joined by one key. Every question starts at the fact table and joins only the dimensions it names.
*Why not the others:* A: that is one big table, measured in 'One big table or a star?'. B: a copy of the nine tables would keep their shape, built for taking orders. C: a chain of tables is the shape of the shop's tables, or of a snowflake.

**2. B.** Olist gives every order a new `customer_id`, so 99,441 ids describe 96,096 people. A dimension keyed by `customer_id` would be one row per order, and every question about people (how many customers, who came back) would be wrong. The person's key, `customer_unique_id`, gives one row per person; the rule for a person with several addresses is "the latest order's".
*Why not the others:* A: space is not the reason; the meaning is. C: `customer_id` is never NULL; it is the primary key of `customers`. D: PostgreSQL has no such limit.

**3. B.** Everything that describes an order already lives in other dimensions: the person in `dim_customer`, the dates in `dim_date`, the status and payment in `dim_order_profile`. A `dim_order` table would hold only the key. So `order_id` stays in the fact table alone: a degenerate dimension. `count(DISTINCT order_id)` still counts 98,666 orders, and question 3 uses it for items per order.
*Why not the others:* A: Kimball names this case on purpose; a table with only a key adds a join for nothing. C: adding up order ids means nothing. D: the star does not point into the shop's tables; it is built from them and stands alone.

**4. C.** Status (8 values), payment types (8, counting `none`) and installments (2) could make 128 combinations; the build keeps only the 49 that occur, numbered 1 to 49, and each fact row carries one small key, such as 17 for "delivered, credit_card+voucher, not in installments". That is a junk dimension, also called a transaction profile.
*Why not the others:* A: sellers are in `dim_seller` (3,095 rows). B: every possible combination would be 128 rows, and Kimball advises keeping only those found in the data. D: payments are one row per payment in the shop's `order_payments`; the profile describes the order.

**5. B.** No date function knows a holiday: the eight national ones come from Brazilian law, Good Friday and Carnival move with Easter, Black Friday is a shop's custom. They live in `dim_date`, next to the weekday, month and ISO week. The calendar covers every day of 2016 to 2018 (366 + 365 + 365 = 1,096 rows), also days without orders. Question 3's shop version had to carry its own copy of the nine holiday dates of 2017.
*Why not the others:* A: `extract(isodow ...)` does compute it; the shop's version of question 3 uses it. C: the timestamp is of type `timestamp`. D: the calendar keeps the fact table narrow: one 4-byte key per date instead of many columns.

**6. D.** Flattening: the build of `flat_product` ran the recursive walk once and wrote each product's department into its row, so the query is one join and a `GROUP BY department`. The snowflake keeps product, category and tree in separate tables, and every query has to walk up again. Same seven rows either way.
*Why not the others:* A: the difference is in what the tables hold, not in an index. B: both versions keep those products, as `unknown`. C: a fixed number of joins cannot follow a tree whose depth differs from 2 to 4 levels.

**7. D.** `stg_orders` gathers four tables into one row per order once (the person, the status, the payments brought to one row, three dates), and three later steps read it. As a temporary table it keeps its rows across those steps and gets `ANALYZE`; `ON COMMIT DROP` removes it at the commit, so only the model stays in `star`.
*Why not the others:* A: CTEs work fine in a transaction; a CTE would have to be repeated in each of the three steps. B: ON COMMIT DROP does the opposite: it deletes the table at the commit. C: computing it once makes the build faster, not slower.

**8. A.** Each run starts by deleting this module's six tables, rebuilds them from the shop's tables with the same SQL, and commits once. No column comes from the clock (`now()`) or from chance (random ids), so the same source gives the same rows, and the same fingerprint, every time.
*Why not the others:* B: the build never skips; it always rebuilds. C: PostgreSQL ignores nothing; without the DROP, a second insert would fail on the primary key. D: loading only what changed is called incremental loading, and this build does not do it.

**9. C.** A foreign key declared in `CREATE TABLE` is checked row by row as each row arrives: 112,650 rows times seven lookups. `ALTER TABLE ... ADD FOREIGN KEY` after the insert checks all rows of one key in one pass. Both ways end with the same seven enforced keys; PostgreSQL's documentation recommends the second for big loads.
*Why not the others:* A: `ADD FOREIGN KEY` checks every existing row, and fails if one has no partner. B: both insert the same 112,650 rows. D: both have the same primary key.

**10. A.** The plan of `q1_shop`: a hash join with the 99,441 orders (too big for memory: 2 batches on disk), then a sort of all 112,650 rows because the planner could not estimate the groups of `to_char(...)`, which spilled to disk (4,232 kB); 4,597 pages read. `q1_star`: a join with 1,096 calendar rows and a hash aggregate of 721 kB in memory; 3,222 pages read.
*Why not the others:* B: the star's tables have only their primary keys, and the plan used none of them. C: the star lives in PostgreSQL, a row store. D: both returned the same 1,283 rows.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress) next to your quiz-before score.

Next: the [interview questions](#interview-questions).

### Answers: interview questions

Read these only after you have answered out loud. The words in **bold** are the proper technical terms: use them in a real interview. The plain explanation next to each one is for you, so you understand what you are saying.

#### 1. Design a star schema for an online shop.

Follow the **four steps of dimensional modeling** (Kimball): business process, grain, dimensions, facts.

- **Business process:** selling. **Grain:** one row per **order line** (an item in an order), the finest grain the source has; coarser tables (per order, per day) can be built from it, never the other way round.
- **Fact table** `fact_order_items`: keys to the dimensions, the **degenerate dimension** `order_id` (and the line number), and the **measures** price, freight, quantity, discount (Olist has price and freight). Primary key (order_id, line).
- **Dimensions:** `dim_customer` (one row per **person**, not per account or per order: in the Olist data, `customer_id` is per order and `customer_unique_id` is the person); `dim_product` with its category and department **flattened** into the row; `dim_seller` (or `dim_store`); `dim_date`, a generated **calendar** with weekday, month, quarter, holidays, used in several roles (ordered, promised, delivered: a **role-playing dimension**); a **junk dimension** for the small flags of an order (status, payment type, installments).
- **Rules decided once, in the build:** labels instead of NULL (`unknown` category), which address a person who moved gets (latest, or every version with dates: **slowly changing dimensions**), payments brought to one row per order so nothing fans out.
- **A question, answered:** revenue per category per month = fact JOIN dim_product JOIN dim_date, GROUP BY category, year_month, SUM(price).
- **Then mention:** **surrogate keys** (keys made up and controlled by the warehouse) instead of the source's ids; other fact tables at their own grain (payments, a daily stock snapshot, an order's lifecycle) sharing the same **conformed** dimensions (one customer table, one calendar, used by every fact table); how it is loaded (staging, idempotent, one transaction, reconciliation).

On our shop: 112,650 fact rows, 96,096 people, 32,951 products, 3,095 sellers, 1,096 days, 49 order profiles, built in about 3.5 s.

#### 2. Star schema or snowflake schema: what is the difference, and which do you choose?

- **Star:** each dimension is **one denormalized table**; the product row carries its category and department. Every query is the fact table plus one join per dimension.
- **Snowflake:** dimensions are **normalized** into chains: product → category → department (or a parent-child tree). Each level is stored once.
- **Star, usually:** shorter queries and fewer joins, easier for people and **BI tools** (business intelligence: programs that draw reports and dashboards from SQL) (Kimball advises avoiding snowflakes because users find them hard to navigate); the repetition is cheap because dimensions are small next to facts, and column stores compress repeated values. On our shop: revenue per department took 16 lines with a recursive walk on the snowflake against 7 lines and one join on the flat table (64 to 79 ms against 50 to 60 ms).
- **Snowflake when:** a dimension is very large with big repeated groups of columns, a hierarchy is shared by several dimensions and must change in one place, or a tool expects it. A middle way: flatten in the presentation layer (views or the final tables) and keep normalized tables in staging.
- **Cost of flattening:** a change in an outer level (a category moves department) rewrites many dimension rows; with a rebuild-everything job, this costs nothing extra.
- Do not confuse it with **Snowflake** the warehouse product.

#### 3. What are a degenerate dimension and a junk dimension? Give an example of each.

- **Degenerate dimension:** a dimension **key with no dimension table**, stored in the fact table. Example: the order number on an order-line fact (`order_id`), an invoice or receipt number, a ticket number. Everything descriptive about the order went into other dimensions, so a `dim_order` would hold only the key. It still matters: it groups lines into orders (`count(DISTINCT order_id)`, items per order) and links back to the source for **drill-through** (going from a total down to the rows behind it). Common in **transaction** fact tables and accumulating snapshots.
- **Junk dimension** (also **transaction profile**): one table of the **combinations of low-cardinality flags and indicators** (few possible values each), with one small key on the fact row, instead of many tiny dimensions or many text columns on the fact. Keep **only the combinations that occur**. Example: order status × payment types × paid in installments: 128 possible, 49 occurring in Olist. Load it by selecting the distinct combinations from staging, and look the key up when loading facts; new combinations get new rows.
- Both keep the fact table narrow and the model simple.

#### 4. You have an OLTP database in third normal form. How do you turn it into a warehouse model?

1. **Start from the questions**, not the tables: which processes (sales, payments, deliveries), which metrics, which filters.
2. **Choose the grain** of each fact table, the finest the source keeps (order line).
3. **Map 3NF tables to dimensions**: denormalize lookup chains (product → category → translation) into one dimension row; decide what a row of each dimension is (a person, not a per-order id).
4. **Stage** the source: copy or gather it into **staging tables** (one row per order with payments aggregated, one row per person), so that later steps read clean, analyzed tables and do not query the live system repeatedly.
5. **Build dimensions, then facts**: look up every dimension key; generate the **date dimension**; decide the rules for awkward data (NULL → `unknown`, which address, missing keys → an **unknown member**, a dimension row that stands for "not known").
6. **Load safely:** idempotent (rebuild, or merge by key), in one transaction or with a swap, foreign keys or tests on every key, `ANALYZE`.
7. **Reconcile:** row counts and sums against the source, to the cent (ours: 112,650 items, 13,591,643.70 reais); run known questions both ways and compare.
8. **Then:** **surrogate keys**, history (slowly changing dimensions), incremental loads, a schedule.

On our shop: 9 tables in 3NF became one fact table and five dimensions in about 3.5 s, with every business question shorter and identical in answer.

#### 5. Why does a warehouse have a date dimension? What goes into it?

- **Facts about days that no date function knows**: holidays (Brazil's eight fixed national holidays from law, plus Good Friday, which moves with Easter), company calendars (fiscal year, sales periods, Black Friday, Carnival), kept in one place instead of a list inside every query.
- **Facts that can be computed but should mean the same everywhere:** weekday, ISO week, month name, quarter, weekend flag.
- **Every day**, also days without facts, so daily reports can show zero (the date spine).
- **Key:** an integer **YYYYMMDD** (20171124): readable, sortable, stable across builds; the one smart key most designs keep.
- **One table, several roles:** order date, promised date, delivery date all point to it (**role-playing dimension**), usually through views named for each role.
- **Small:** ten years is about 3,650 rows. Time of day, if needed, goes into a separate time-of-day dimension or stays a timestamp on the fact.

#### 6. How do you know that a new warehouse table is right?

- **Reconcile with the source:** row counts at the grain (112,650 items), sums of every measure to the cent (13,591,643.70 reais of price, 2,251,909.54 of freight), counts of distinct business entities (98,666 orders, 96,096 people). Make the build fail before committing if any differ.
- **Referential integrity:** every fact key finds its dimension row: enforced foreign keys, or tests that count orphans (fact rows whose key is missing from the dimension); no NULL keys except where meant (an undelivered order's delivery date).
- **Uniqueness at the grain:** the fact's primary key; one row per dimension key.
- **Same question, two ways:** run known business questions against the source and the model and compare row by row (our four pairs were identical); keep them as tests.
- **Idempotency:** build twice, compare fingerprints.
- **Fan-out guards:** measures that live at a coarser grain (payments per order) must not be repeated on finer rows; check totals after every join.
- **Watch it over time:** the same checks on every load, with alerts (data quality tests, a later phase).

---

<!-- nav:start -->
**Previous:** [128 · Grain, facts and dimensions](128-grain-facts-and-dimensions.md) · **Next:** [130 · Keys](130-keys.md) · [Phase 12: Tables built for questions](README.md) · [Roadmap](../../ROADMAP.md)

**Next milestone:** *The assistant asks your own model about a delivery.* (The agent asks a model, in 34 iterations)
<!-- nav:end -->
