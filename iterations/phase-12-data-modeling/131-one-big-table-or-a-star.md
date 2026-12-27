# 131 · One big table or a star?

`DE` · `Lab` · [Phase 12: Tables built for questions](README.md) · 30 minutes

**Goal:** build a second shape of the shop's analytical model next to the star: one big table, in which every order item carries a copy of every description of its customer, product, seller, order and three dates (68 columns, no joins). Build it in PostgreSQL, which stores data row by row, and as a Parquet file read by DuckDB, which stores data column by column. Measure on our server how big each shape is, how fast six typical questions run on each (medians of several runs), and how many rows each must change when an attribute is added, a customer moves or a category is renamed. Add a third shape, a daily summary table, and measure what its speed costs in freshness and agreement. Then make the same choice for the shop's click events, whose fields keep changing: one wide table with many empty columns, a JSON column, nested records and lists, or one row per field and value. At the end you can say, with numbers of your own, when one wide table is better than a star and when it is not.

**You will learn:** what one big table (OBT), a wide table and denormalization are; why copies of descriptions cost a lot in a row store and little in a column store; why one big table is fast for the questions it was built for and slow to change; what a pre-aggregated rollup is, and the triangle of speed, freshness and consistency; four ways to store events whose fields keep changing (a wide table of nullable columns, JSON, nested and repeated fields, entity-attribute-value rows), what each costs, what a typical query looks like in each, and what breaks, loudly or silently, when a new field appears; and how one model can serve dashboards and machine learning.

**Words you need first:**

- **Terminal:** the text window where you type commands. All commands on this page run in the project folder, `~/orbit`.
- **uv:** the tool that installs Python and the libraries the project needs; `uv run ...` runs a command with them ('Setup and first LLM call').
- **The star schema:** the shop's analytical model in the schema `star` of the PostgreSQL database: one **fact table**, `fact_order_items` (one row per order item, 112,650 rows, with price and freight and keys), and **dimension tables** around it that describe the items (`dim_customer`, `dim_product`, `dim_seller`, `dim_date`, `dim_order_profile`) ('A star schema for the shop'). Since 'Keys', the fact table holds small whole numbers (surrogate keys) that point to the dimension rows.
- **Row store, column store:** a database that keeps the values of one row side by side (PostgreSQL), or the values of one column side by side (Parquet files, DuckDB). A row store reads whole rows; a column store reads only the columns a question names ('Row store or column store?').
- **DuckDB:** a database that runs inside a Python program and reads Parquet files directly ('Row store or column store?').
- **Denormalization:** putting copies back into tables on purpose, so that questions need fewer joins, at the price of keeping the copies in agreement ('Keys and normal forms').

> **From Maya, head of data:** The dashboard team asks for one big table with every column on it, "so nobody has to write a join again", and the app team adds a new field to the click events every two weeks. Before we promise either of them anything, I want numbers from our own shop: how big, how fast, and what it costs us when something changes. Please compare one big table with our star, and tell me how to store events whose fields keep moving.

## How to use this page

Everything for this iteration is on this one page. Work from top to bottom, and do not look at the answers before you have answered.

| Step | What you do | Time |
|---|---|---|
| [Quiz before](#quiz-before) | Answer 10 questions about earlier iterations, then check them | 5 min |
| [Theory](#theory) | Read the ideas behind this iteration and what the lab measured | 5 min |
| [Practice](#practice) | Build the three shapes and the event shapes, look at them, read the measurements | 10 min |
| [Quiz after](#quiz-after) | Answer 10 questions about what you did, then check them | 5 min |
| [Interview questions](#interview-questions) | Answer two out loud, then compare with the model answers | 5 min |
| [Finish](#finish) | Write down your scores and what you measured, and save your work | 2 min |
| [Answers](#answers) | All the answers, at the end of the page | |

## Quiz before

All 10 questions come back to what earlier iterations taught. Most are about what this page builds on: the star ('A star schema for the shop', 'Keys'), measures that do not add up ('Grain, facts and dimensions'), row and column stores ('Row store or column store?'), Parquet's insides ('Inside a Parquet file') and column types ('pandas, Polars and DuckDB'); two go further back, to 'Messy data in SQL' and 'Funnels and pivots'. Each one is marked *review* with the iteration it comes from. Write your answer on the **Your answer** line under each question, or run `uv run python scripts/quiz.py 131` to answer by clicking. Answer all 10 first, and only then check them in [Answers: quiz before](#answers-quiz-before) at the end of this page.

A few words used below: a **table** holds rows (records) and columns (kinds of values); a **query** is a question written in SQL, the language of databases; a **join** puts the rows of two tables side by side where a key matches.

**1.** *(review: 'A star schema for the shop')* In the snowflake version of the product dimension (product, then category, then a tree of departments), "revenue per department" needed a recursive walk up the category tree inside the query. What did the star do instead?

- A. It dropped the departments, because a star may not have hierarchies
- B. It kept the snowflake and added an index on the tree
- C. It copied the department into the product dimension as a plain column, once, in the build (flattening), so the question needs one join and one `GROUP BY department`; the price is the name written again on every product row
- D. It stored the department in the fact table instead of the product

**Your answer:**

**2.** *(review: 'A star schema for the shop')* Person `d44ccec1...` ordered from São Paulo (SP), then from Navegantes (SC), then from Aracati (CE). In which state do all three orders count when you ask the star for revenue per customer state, and why?

- A. In SP, because the first address is the true one
- B. In all three states, once each
- C. In CE: `dim_customer` has one row per person, with the address of the person's latest order, so every order of that person joins to Aracati, CE
- D. In none, because people with several addresses are left out

**Your answer:**

**3.** *(review: 'Keys')* In the made-up scene of that page, seller `3504c0cb...` is missing from tonight's seller dimension. What do the seller's 53 fact rows point to after `orbit.star.keys`, and what does that do to the revenue?

- A. To NULL, so a plain JOIN to `dim_seller` drops them
- B. To the seller with the next smaller key
- C. Nowhere: the keys step deletes them
- D. To the unknown member, the dimension row with key -1, so a plain JOIN keeps them and the revenue stays 13,591,643.70

**Your answer:**

**4.** *(review: 'Keys')* After `orbit.star.keys`, the fact table holds only our surrogate keys (such as `customer_key 22806`). Where does Olist's own id of the person, `customer_unique_id`, live now?

- A. Nowhere: it was deleted once the surrogate key existed
- B. In `dim_customer`, as an ordinary column with a UNIQUE constraint (the business key), next to the surrogate key that is the primary key
- C. In the fact table, next to the surrogate key
- D. Only in the shop's table `customers`

**Your answer:**

**5.** *(review: 'Grain, facts and dimensions')* The 12 monthly counts of the different sellers who sold in 2017 add up to 7,428, but only 1,784 different sellers sold that year. Why?

- A. Some sellers were deleted during the year
- B. A distinct count is non-additive: a seller who sells in many months is counted once per month, so the monthly counts cannot be added; count the different sellers again at the level you need
- C. The months overlap by a few days
- D. The sum is right and 1,784 is a mistake

**Your answer:**

**6.** *(review: 'Row store or column store?')* Asked for all 19 columns of every ride (`SELECT *`), DuckDB read the whole 103.6 MB Parquet file in about 93 ms, three times longer than the question that names two columns. What does that show?

- A. That DuckDB has no statistics for `SELECT *`
- B. That the file was not in the memory cache
- C. That Parquet compresses badly when all columns are read
- D. That a column store is fast for questions that name few columns: it reads only those; a question that names every column takes that advantage away

**Your answer:**

**7.** *(review: 'pandas, Polars and DuckDB')* Giving every ride its zone name (7.7 million short texts, 261 different) took 478.1 MB as `object`, 178.0 MB as `str` and 14.7 MB as `category`. What does `category` store?

- A. Each different name once, in a small table, and for every row a short whole-number code that points into it: the dictionary encoding of Parquet, inside pandas
- B. Only the first row of each name
- C. The names compressed with zstd
- D. The names sorted, without repeats, so the rows lose their order

**Your answer:**

**8.** *(review: 'Inside a Parquet file')* How does a Parquet file store a column of lists, such as the made-up extras `[['toll', 'airport'], [], None, ['night', None]]`?

- A. As one text per row, with the list written as JSON
- B. As one column of all the items, with two small numbers next to each: a repetition level (0 = this item starts a new row, 1 = it continues the list) and a definition level (how much of the value exists, so an empty list, a missing list and a null item can be told apart)
- C. As one column per position: extras_1, extras_2, ...
- D. Lists cannot be stored in Parquet

**Your answer:**

**9.** *(review: 'Messy data in SQL')* A `jsonb` column `profile` holds `{"address": {"city": "rio de janeiro"}}`. What is the difference between `profile -> 'address'` and `profile ->> 'address'`?

- A. `->` gives the value as JSON, so you can go deeper (`profile -> 'address' ->> 'city'`); `->>` gives it as text, to compare or cast
- B. `->>` goes two levels deep at once
- C. `->` works only on lists, `->>` only on objects
- D. There is none: both give text

**Your answer:**

**10.** *(review: 'Funnels and pivots')* PostgreSQL has no `PIVOT` command. How did that page turn rows into columns, such as one column per step of the funnel?

- A. With one query per step, glued together with UNION ALL
- B. With a recursive CTE
- C. With `GROUPING SETS`
- D. With conditional aggregation: group by the unit, and for each new column write an aggregate over a condition, such as `max(CASE WHEN event_type = 'payment' THEN 1 ELSE 0 END)` or `count(*) FILTER (WHERE event_type = 'payment')`

**Your answer:**

**Done?** Check yourself in [Answers: quiz before](#answers-quiz-before), then come back and read the theory.

## Theory

Three shapes for the same facts (star, one big table, rollup), what each costs in space, time and work when something changes, the same choice for click events, and when to choose which. Every new word is explained the first time it appears. Every number comes from our copy of the shop on this server, from the commands of the practice; the full outputs are in [results.md](../../labs/131-one-big-table-or-a-star/results.md).

### 1. Three shapes for the same facts

The star keeps each fact once and each description once. "Revenue per category per month" starts at the fact table and joins the product and the calendar. Some teams find those joins annoying, and build something else:

- **One big table (OBT):** the fact table with every column of every dimension copied onto each row. Ours, `lab131.obt_order_items`, has **68 columns**: the 4 columns of the item itself (order, item number, price, freight), 4 of the customer, 8 of the product, 4 of the seller, 3 of the order profile (status, payment types, installments) and 15 of the calendar for each of the three dates (purchase, promised, delivered: 45). Any question is one `SELECT ... FROM obt_order_items GROUP BY ...`, with no join. Also called a **wide table**. It is **denormalization** taken to the end: every description copied onto every row that uses it.
- **A pre-aggregated rollup:** a table of totals at a coarser grain (the **grain** is what one row stands for: here one day and category and state instead of one item), computed in advance. Ours, `lab131.daily_sales`, has one row per day, category and customer state, with items, orders, people, revenue and freight.

An everyday picture. A school keeps a list of pupils (name, class, address) and a book of marks (pupil number, subject, mark): that is a star. One big table is a book of marks in which every mark line also has the pupil's name, class and address written out. Easy to read, no flipping between books; but when a pupil moves, every one of their mark lines must be rewritten. The rollup is the report card: averages per subject per term, quick to read, and silent about anything it was not made to show.

**Where the OBT comes from.** We build it **from the star**, in one query of eight joins (`obt.py`, part 1, 0.7 s), never from the shop's raw tables. So the star stays the one place where the rules live (the person's latest address, `unknown` for a missing category, the "not yet" date), and the OBT is a **derived table**: something made from the model, never edited by hand, made again whenever the star changes. Keep that sentence in mind; part 4 shows why.

### 2. Size: copies cost a lot in a row store, little in a column store

| Shape | PostgreSQL (row store), with indexes | Parquet (column store), zstd codec |
|---|---|---|
| Star: 6 tables | 43.1 MB | 6.7 MB |
| One big table | 58.1 MB | 7.6 MB |
| OBT ÷ star | **1.35** | **1.14** |

(The star's key map, `star.key_map`, 22.1 MB, is left out: it is machinery of the build, not a table that questions read.)

**In PostgreSQL**, a row of the fact table takes **101 bytes** on average; a row of the OBT **429 bytes**, more than four times as much. Read it as a sum: "OBT row = fact row + every description copied onto it". The fact row's three integer keys and date keys are replaced by the city names, the category, three sets of 15 calendar columns and so on, and PostgreSQL writes each copy in full in every row. The table alone grows from 12.3 MB to 51.4 MB.

**In Parquet**, the OBT is only 14% bigger than the star. The reason is the dictionary encoding of 'Inside a Parquet file': inside each block of rows, a column's different values are written once and every row stores a small code. Inside `obt.parquet`:

| Column | Bytes in the file | Encoding |
|---|---|---|
| `order_id` (32 characters, almost all different) | 1,836,228 | PLAIN |
| `customer_unique_id` (32 characters, 95,420 different) | 1,814,329 | PLAIN |
| `customer_city` | 178,414 | dictionary |
| `product_category` | 84,412 | dictionary |
| `purchase_year_month` (25 different values) | 239 | dictionary |

The copied descriptions are almost free: the month of purchase, written on 112,650 rows, takes 239 bytes. What weighs is the columns with almost all values different, such as the ids, and those weigh as much in the star.

**An honest warning about our shop.** Its dimensions are almost as long as its fact table (96,097 customer rows for 112,650 items), so the star saves less than it would elsewhere. In a big warehouse, a customer has hundreds of fact rows, and the OBT repeats each customer's description hundreds of times: the row-store penalty grows, the column-store penalty stays small.

### 3. Speed: six questions, four ways

`obt.py`, part 3, asks six typical questions of four ways (PostgreSQL star, PostgreSQL OBT, DuckDB star on Parquet, DuckDB OBT on Parquet), taking turns, 7 runs each; the table gives the range of the medians over three runs of the script. All four always gave identical answers.

| Question | Rows | PG star | PG OBT | DuckDB star | DuckDB OBT |
|---|---|---|---|---|---|
| 1. Revenue per category per month | 1,283 | 86 to 96 ms | **58 to 66** | 66 to 68 | **28 to 31** |
| 2. Revenue and people per customer state | 27 | **202 to 234** | 301 to 321 | **68 to 72** | 84 to 94 |
| 3. Holidays, weekends, working days of 2017 | 3 | 122 to 143 | 128 to 151 | 67 to 70 | 70 to 72 |
| 4. Delivered orders by payment | 9 | 337 to 355 | 364 to 390 | 89 to 98 | 89 to 91 |
| 5. Late deliveries per seller state | 22 | 42 to 49 | **26 to 31** | 56 to 62 | **20 to 21** |
| 6. One order (21 items), ten columns | 21 | 10.2 to 10.4 | **0.8 to 0.9** | 82 to 86 | 44 to 47 |

What each query read explains most of it (`EXPLAIN (ANALYZE, BUFFERS)`, PostgreSQL's command that runs a query and reports what each step read, counting the 8 kB **pages** its scans touched; DuckDB's profiler for the bytes it read from the files):

| Question | PG star | PG OBT | DuckDB star | DuckDB OBT |
|---|---|---|---|---|
| 1 | 1,996 pages = 16.4 MB | 6,272 pages = 51.4 MB | 0.6 MB | 0.3 MB |
| 2 | 2,542 pages = 20.8 MB | 51.4 MB | 0.8 MB | 2.1 MB |
| 5 | 1,562 pages = 12.8 MB | 51.4 MB | 0.5 MB | 0.3 MB |
| 6 | 166 pages | 5 to 8 pages | 3.6 MB | 2.7 MB |

- **PostgreSQL reads whole rows, so every OBT question reads the whole OBT, 51.4 MB**, three to four times more than the star's questions. It still won questions 1 and 5: there the star joins the calendar once or twice, and joining 112,650 rows costs more than reading 35 MB more from memory. It lost questions 2 and 4, where the star's join is to a small table and its rows are narrow; in question 2 it also counts different people by a 32-character text instead of a 4-byte key.
- **DuckDB reads only the columns a question names, so the OBT's width costs nothing at query time.** Question 1 read 0.3 MB of the 7.6 MB file. With no join to do, the OBT was about twice as fast for questions 1 and 5, and the same for 3 and 4. It lost question 2 for the same reason as PostgreSQL: counting different texts (2.1 MB of ids) is slower than counting different integers (0.8 MB).
- **One order, every column** (a lookup, the work of the shop's own screens) is the row store's game: through the OBT's primary key, PostgreSQL read 5 to 8 pages in under 1 ms; the star needed 8 joins, 10 ms. DuckDB has no index to find one order and looked through the `order_id` column: 44 to 86 ms.

So: **one big table pays off in a column store, for the fixed questions a dashboard asks again and again.** In a row store it buys little, because it makes every question read the whole wide row. At our size every answer came in under a third of a second, so for the shop itself speed decides nothing; the next part decides more.

### 4. Change: one row in the star, thousands in the OBT

`obt.py`, part 4, made four changes in both shapes, on copies of the tables, each inside a transaction (a group of changes made all together or not at all) that was then rolled back, so nothing stayed changed. Medians of 3 tries, ranges over three runs:

| Change | Star: rows, ms | OBT: rows, ms | Parquet file to write again: star / OBT |
|---|---|---|---|
| a. A new attribute: the seller's region (Brazil's five regions, from the state) | 3,096 rows of `dim_seller`, 23 to 25 ms | **112,650** rows, 1,148 to 1,333 ms | 0.083 MB in 15 to 18 ms / 7.6 MB in 590 to 668 ms |
| b. The customer with the most items moves (overwrite the address) | **1** row, 0.8 to 1.0 ms | 24 rows, 31 to 44 ms | |
| c. The biggest category, `bed_bath_table`, is renamed | 3,029 product rows, 25 to 37 ms | **11,115** item rows, 118 to 133 ms | 0.9 MB in 52 to 76 ms / 7.6 MB in 634 to 662 ms |

Three things to see:

- **The OBT changes once per use, the star once per thing.** A seller's region is one fact about 3,096 sellers, but the OBT stores it 112,650 times. The ratio is "rows of the fact table ÷ rows of the dimension": 112,650 ÷ 3,096 ≈ 36 copies per seller here; in a big warehouse it can be thousands.
- **A wide UPDATE in PostgreSQL writes a whole new copy of every changed row.** That is how PostgreSQL lets readers go on reading the old version while a change is running ('Transactions and isolation'); the old copies stay in the table as dead rows until **VACUUM** (PostgreSQL's cleaning job) marks their space free again. Filling the new column grew the OBT's table from 50.8 MB to **102.3 MB**. Adding an *empty* column, or one with a fixed default value, is different: it only writes a note in the catalog (0.6 to 1.0 ms).
- **A Parquet file cannot be changed, only written again** ('Row store or column store?'): one renamed category means rewriting the whole 7.6 MB OBT file, against 0.9 MB of `dim_product`.

**A customer who moves, and history.** Overwriting the old address, as in change b, is what the next page, 'History: slowly changing dimensions', calls **type 1**: the past is rewritten, and old orders now count for the new city. Keeping the old address and adding a new version is **type 2**. The two shapes behave in opposite ways here. In the star, type 1 is one row (above), and type 2 is one new row in the dimension. In an OBT that is only ever appended to, each row keeps the address it had when it was written, so it holds history without trying; but a correction (a wrong address, a wrong category) must find and rewrite every copy, and an OBT rebuilt from a type 1 star loses the history again. For the 39 real people of the shop who ordered from more than one state, an overwrite changes 39 rows of the star and 96 rows of the OBT.

**The worst case: a change that stops halfway.** `obt.py` renamed `bed_bath_table` only on the rows of 2018, as a job would that failed after one year, or an UPDATE whose WHERE was written too narrow. Now **561 products have two category names** in the OBT, and "revenue per category" splits one category in two: 498,919.42 under the old name, 538,069.26 under the new one. This is the **update anomaly** of 'Keys and normal forms', and it cannot happen in the star, where the name is stored once. The cure is the rule of part 1: never edit an OBT; change the star and build the OBT again.

### 5. The third shape: a pre-aggregated rollup

A **pre-aggregated rollup** (also called a summary table or an aggregate table) stores totals at a coarser grain, so that frequent questions read far fewer rows. Ours is a **materialized view**: a query whose answer PostgreSQL stores as a table, and computes again on `REFRESH MATERIALIZED VIEW` ('CTEs, subqueries and views').

```sql
CREATE MATERIALIZED VIEW lab131.daily_sales AS
SELECT d.full_date AS day, d.year_month, p.category, c.state AS customer_state,
       count(*) AS items, count(DISTINCT f.order_id) AS orders,
       count(DISTINCT f.customer_key) AS people,
       sum(f.price) AS revenue, sum(f.freight_value) AS freight
FROM star.fact_order_items AS f
JOIN star.dim_date AS d ON d.date_key = f.purchase_date_key
JOIN star.dim_product AS p ON p.product_key = f.product_key
JOIN star.dim_customer AS c ON c.customer_key = f.customer_key
GROUP BY 1, 2, 3, 4;
```

**56,854 rows, 8.1 MB**, made in 0.43 s. Question 1 from it: **21 to 23 ms**, against 70 to 84 ms on the star and 59 to 66 ms on the OBT in the same runs; it read 704 pages instead of 1,996. (Only half as many rows as the fact table: day × category × state is still a fine grain. A rollup per month and category would have 1,283 rows.) It pays with three things:

- **It answers only what it was built for.** Revenue by seller, by payment type, by product or by hour: impossible, the details are gone.
- **Only additive measures add up from it** ('Grain, facts and dimensions'). Its revenue adds up to the shop's 13,591,643.70. But its distinct counts do not: summing its `orders` gives **99,470** for 98,666 real orders (an order with two categories counts in two rows), and its `people` **98,853** for 95,420 real buyers. Store additive parts; for distinct counts, go back to the fact rows (or store a **sketch** such as HyperLogLog: a small summary of a set of ids that can be merged across rows and estimates how many different ids it holds).
- **It is only as fresh as its last refresh.** `obt.py` added a made-up item of 1,000.00 on the last day, 3 September 2018, inside a transaction: the star said **1,145.00** for that day at once, the rollup still **145.00**, until `REFRESH MATERIALIZED VIEW` (0.42 to 0.47 s in this test) brought it to 1,145.00; then everything was rolled back. Between refreshes, two dashboards, one on the star and one on the rollup, disagree. A plain refresh (0.45 to 0.55 s, medians of 3) blocks readers while it runs; `REFRESH ... CONCURRENTLY` lets them read the old rows meanwhile, needs a unique index on the view, and took longer (0.77 to 0.89 s).

That is the triangle of a rollup: **speed** (read few rows), **freshness** (how old the numbers may be), **consistency** (whether it agrees with the detail). You can have two at a time; the usual answer is a refresh right after each load, in the same scheduled job, plus a test that the rollup's totals equal the star's. Kimball's group calls such tables **aggregate fact tables**, "simple numeric rollups of atomic fact table data built solely to accelerate query performance", and wants them to behave like indexes: the BI tool (the dashboard and report software, BI meaning business intelligence) picks the right one by itself at query time (**aggregate navigation**), and users never query them directly. Build them after the atomic star, for questions measured to be slow and frequent.

### 6. Click events whose fields keep changing

Events are the other place where the wide-or-not question comes up, from the side of the data rather than the reports. The table `events` of 'Product metrics: active users, retention, churn' holds **2,254,178** made-up visits to the shop (page views, baskets, checkouts, payments). `events.py` gives each event its **properties**, the extra fields that depend on the kind of event, as an app team adds them over time:

| Property | Events that have it | Where it comes from |
|---|---|---|
| `product_id` (page views and baskets) | 2,184,459 | real (the events table) |
| `app_version` (mobile and tablet users of the app, from 14 May 2018) | 688,173 | made up |
| `cart`, a list of products (checkouts) | 44,277 | made up from the baskets before it |
| `experiment`, a record {name, variant} (checkouts and payments, from 1 June) | 35,261 | made up |
| `order_id`, `amount`, `payment_type`, `installments` (payments) | 25,442 | real (order_payments) |
| `delivery_option` (checkouts, from 16 July: the new field) | 7,319 | made up |
| `coupon_code` (12% of checkouts, from 18 June) | 2,014 | made up |

A payment event's properties, as the app would send them as **JSON** (a text format for nested data): `{"order_id": "e3d1d370...", "amount": 236.7, "payment_type": "debit_card", "installments": 1, "app_version": "2.0", "experiment": {"name": "one_click_checkout", "variant": "A"}}`. Every event also has seven fixed columns (id, visitor, time, type, device, channel, state). Four ways to store the properties:

- **Wide table:** one column per property, NULL (no value) where an event does not have it: 18 columns, most of them empty on most rows. A list has no natural place; ours writes the cart as one text, `id1,id2,id3`, which breaks the first normal form ('Keys and normal forms').
- **JSON column:** the fixed columns, plus one column `props` with whatever the event sent, as `jsonb` in PostgreSQL ('Messy data in SQL') or JSON text in Parquet. **JSON(B)** is how people write "json or jsonb".
- **Nested and repeated fields:** the properties as typed **structs** (a record inside a row: `payment = {order_id, amount, payment_type, installments}`) and **lists** (several values of one kind in one cell: `checkout.cart`). "Nested" means a record inside a record; "repeated" means a field that can hold several values, a list. Parquet stores each struct field as a column of its own and a list as one column of items with repetition levels ('Inside a Parquet file'), so a column store reads `payment.amount` as fast as a flat column. BigQuery (Google's cloud warehouse) is built on the same idea. (We built this shape in Parquet only; PostgreSQL's closest things are arrays, composite types and `jsonb`.)
- **Entity-attribute-value (EAV):** one row per event, field name and value: `(event 1234, 'payment_type', 'debit_card')`, with the fixed columns in a table of their own. Every value becomes text; a list becomes one row per element. A table that never needs a new column.

Plus, in Parquet only, a fifth: the JSON stored as **VARIANT**, a binary type for JSON-like data that DuckDB 2.0 can write to Parquet, splitting the fields that share a type into typed columns of their own (DuckDB's documentation calls this **shredding**).

**Storage**, all 2,254,178 events:

| Shape | PostgreSQL rows | PostgreSQL, with indexes | Parquet |
|---|---|---|---|
| Wide (nullable columns) | 2,254,178 | **371.1 MB** | 39.9 MB |
| JSON (`jsonb` / JSON text) | 2,254,178 | 421.2 MB | 43.0 MB |
| JSON as VARIANT | | | 40.5 MB |
| Nested (structs and lists) | | | 40.0 MB |
| EAV (fixed columns + one row per value) | 2,254,178 + 3,110,913 | **647.0 MB** | 43.8 MB |

(The seven fixed columns alone take 224.7 MB in PostgreSQL and 18.2 MB in Parquet.) In PostgreSQL the shapes differ a lot: a NULL costs one bit in the row's header, so the wide table is the smallest; `jsonb` repeats the key names in every row; EAV repeats the event id and the field name for every single value and needs an index to find them, so it is the biggest. In Parquet all five land between 40 and 44 MB: a NULL costs almost nothing (a definition level of 0), and repeated names and values shrink in the dictionary.

**Two typical questions** (medians of 5 runs, the shapes taking turns, ranges over three runs; every shape gave the same answer):

| Shape | Q1: payments and money per experiment variant and payment type | Q2: the ten products found most often in carts |
|---|---|---|
| Wide, PostgreSQL | 123 to 140 ms | 139 to 178 ms |
| Wide, DuckDB | **22 to 24 ms** | **27 to 30 ms** |
| JSON, PostgreSQL | 164 to 177 ms | 162 to 184 ms |
| JSON, DuckDB | 62 to 66 ms | 63 to 67 ms |
| JSON as VARIANT, DuckDB | 270 to 284 ms | 172 to 193 ms |
| Nested, DuckDB | **27 to 39 ms** | **31 to 34 ms** |
| EAV, PostgreSQL | 192 to 230 ms | 109 to 133 ms |
| EAV, DuckDB | 71 to 72 ms | 40 to 42 ms |

What the queries look like (PostgreSQL versions; DuckDB's are in `events.py`):

```sql
-- wide: a property is a column
SELECT experiment_variant, payment_type, count(*), sum(amount)
FROM lab131.ev_wide WHERE event_type = 'payment' AND experiment_variant IS NOT NULL
GROUP BY 1, 2;

-- json: a property is a path, its type is decided in every query
SELECT props -> 'experiment' ->> 'variant', props ->> 'payment_type',
       count(*), sum((props ->> 'amount')::numeric)
FROM lab131.ev_json WHERE event_type = 'payment' AND (props -> 'experiment') IS NOT NULL
GROUP BY 1, 2;

-- eav: the rows must be turned back into columns first (a pivot)
WITH p AS (
    SELECT event_id,
           max(value) FILTER (WHERE attribute = 'experiment_variant') AS variant,
           max(value) FILTER (WHERE attribute = 'payment_type') AS payment_type,
           max(value) FILTER (WHERE attribute = 'amount') AS amount
    FROM lab131.ev_eav
    WHERE attribute IN ('experiment_variant', 'payment_type', 'amount')
    GROUP BY event_id)
SELECT variant, payment_type, count(*), sum(amount::numeric)
FROM p WHERE variant IS NOT NULL AND amount IS NOT NULL GROUP BY 1, 2;
```

- **Typed columns win the typical question.** Wide and nested, in DuckDB, read three small typed columns and answer Q1 in 22 to 39 ms. JSON must parse the text of every row and cast `amount`; EAV must pivot three attributes back into columns. In PostgreSQL every shape is slower, because it reads whole rows (here 320 to 470 MB of table).
- **Lists are a different story.** Q2 needs the items of a list. In PostgreSQL, EAV was the fastest shape: it already has one row per cart item, and the other shapes must split a text or unpack a JSON array first. In DuckDB the typed list (nested) and the split text (wide) were as fast as EAV or faster. How you write it matters there: the same question on the nested list, written as a join in `FROM` (`FROM ev_nested, unnest(checkout.cart) AS u(product)`, the way PostgreSQL's version is written), took **260 to 265 ms**, against 31 to 34 ms with `unnest` inside `SELECT`.
- **VARIANT was the slowest** shape in DuckDB 2.0.1, although its file was nearly the size of the nested one. It is new (Parquet has had a Variant type since 2025); measure it again on a newer version before choosing it.

**What breaks when the new field `delivery_option` appears** (the second load, from 16 July). Fields that appear, disappear or change type over time are called **schema drift**; here is what each shape did with one new field:

| Shape | What happened in `events.py` |
|---|---|
| Wide, PostgreSQL | The loader, sending the new column, failed: `column "delivery_option" of relation "ev_wide" does not exist`. A loader that sends only the columns it knows would instead have dropped all 7,319 values **silently**. Fixed with `ALTER TABLE ... ADD COLUMN` (3 to 13 ms, a note in the catalog; once 1.0 s, probably waiting for PostgreSQL's background cleaner, autovacuum, to step aside: the command needs the table to itself), then the load. |
| JSON | Nothing to change; the load went through. But a typo in a query, `props ->> 'delivery_opiton'`, finds **0 rows and no error**; and the 36,958 older checkouts without the key cannot say whether the field did not exist yet or was not sent. |
| EAV | Nothing to change: 7,319 new rows with attribute `delivery_option`. Every query that wants it must add it to its pivot. |
| Wide and nested in Parquet, both loads' files read together | DuckDB takes the schema (the list of columns and types) of the **first file** unless told otherwise. Naming the new field: an error (`Referenced column "delivery_option" not found`). `SELECT *`: no error, and the 7,319 new checkouts come back **without** their delivery option. The newer file listed first: all 7,319 values. With `union_by_name = true` (line up the files' columns by name, NULL where a file lacks one): all 7,319 values, the old rows NULL. |

So the honest summary for events: **a JSON column takes any change without complaint, and moves every check to the queries; a wide or nested table refuses or loses what it does not know, and is fast and typed for what it knows; EAV takes anything and makes every query a pivot.** The usual design in practice is a mix: the fixed columns and the properties everyone queries as typed columns (or structs), the rare and changing ones in a JSON or VARIANT column, and a job that promotes a property from JSON to a real column once it is used often. And a **schema registry** or contract (a written list of each event's fields and types that the app team and the loader share) turns "silently dropped" into "refused, with an alert".

### 7. When is one wide table better than a star, and the reverse?

The answer an interviewer expects is not "one is better". It is a list of conditions, with the reasons.

**One wide table is better when:**

- The questions are **known and repeated**: a dashboard, a report, a feature table for a model. The OBT is built for them.
- The storage is a **column store** (BigQuery, Snowflake, Redshift, ClickHouse, DuckDB on Parquet): copies compress to almost nothing (1.14 times the star here) and a question reads only its columns, so the joins saved are pure gain (questions 1 and 5: twice as fast).
- The users are **not SQL people**, or a BI tool works best on one table: no join can be written wrong, no fan-out (a join that repeats rows and so counts a number twice) can double a total ('Joins and their traps').
- The data is **append-only** and rarely corrected: events, logs, where each row keeps the descriptions of its moment.
- It is **built from a star**, automatically, after every load, and nobody edits it.

**A star is better when:**

- The questions are **open**: analysts explore, combine dimensions in new ways, ask what nobody planned.
- Descriptions **change**: renames, corrections, new attributes. One row of a dimension against thousands of fact rows (3,029 against 11,115 here; 3,096 against 112,650).
- **History** must be kept and corrected properly (the next page): versions of a customer live in one dimension, not smeared over fact rows.
- The storage is a **row store** such as PostgreSQL: there every OBT question reads every column (51.4 MB against 12 to 21 MB here).
- **Several fact tables** share the same dimensions (orders, payments, stock): one customer dimension serves them all, and their numbers agree ('Kimball, Inmon and Data Vault').
- The data is **big and the dimensions wide**: copying 50 customer columns onto a billion rows costs real money even compressed.

**The usual answer in practice: both.** The star is the model, where the rules and the history live; one big tables (and rollups) are built from it for the dashboards that need speed, and rebuilt after every load. Projects built with dbt (a tool that builds tables from SQL files; a later phase, 'dbt: SQL as code') often call such tables "marts": tables shaped for one group of users, on top of the dimensional model.

**One model for BI and machine learning.** **BI** (business intelligence: dashboards and reports) wants totals by dimensions, with definitions everyone shares. A machine learning model wants **one wide row per thing it predicts**, such as one row per customer with every feature as a column, and the values as they were at the moment of the prediction, not today's. Both can come from one star: `obt.py`, part 6, made `lab131.customer_features` from it in one query (95,420 buyers, 10.5 MB, 0.44 to 0.54 s: orders, items, revenue, first and last purchase, favorite category, freight share). The star is the shared source, so "revenue" means the same in the dashboard and in the model; each consumer gets its own derived shape. The hard part for machine learning is time: features must be computed only from facts before the prediction's moment, which needs the dated versions of 'History: slowly changing dimensions' and the joins of 'The right version at the right time'.

### Key terms

| Term | Meaning |
|---|---|
| **One big table (OBT)** | A fact table with every column of every dimension copied onto each row, so questions need no join; ours has 68 columns |
| **Wide table** | A table with many columns, often most of them empty on a given row: an OBT, or events with one column per field |
| **Denormalization** | Putting copies back into tables on purpose, for fewer joins, at the price of keeping the copies in agreement |
| **Derived table** | A table made from the model by a query and made again after every change, never edited by hand, such as the OBT and the rollup |
| **Pre-aggregated rollup** | A table of totals at a coarser grain, computed in advance for frequent questions, such as revenue per day, category and state |
| **Aggregate fact table** | Kimball's name for a pre-aggregated rollup built from an atomic fact table |
| **Materialized view** | A query whose answer the database stores as a table, computed again on REFRESH |
| **Freshness** | How old the numbers of a derived table may be: the time since its last refresh |
| **Nested field** | A field whose value is a record of named fields, such as payment = {order_id, amount, payment_type} |
| **Repeated field** | A field that holds a list of values, such as the cart's product ids |
| **Struct** | The type of a nested record in Parquet and DuckDB; each of its fields is stored as a column of its own |
| **Entity-attribute-value (EAV)** | A table of rows (which thing, which field name, which value), so that new fields need no new column; values usually all text |
| **Pivot** | Turning rows into columns, here EAV rows back into one column per field, with conditional aggregation |
| **VARIANT** | A binary type for JSON-like values that keeps each value's type and can be split into typed columns (shredding) |
| **Schema drift** | Changes to the fields of incoming data over time: a new field, a renamed one, a changed type |
| **union_by_name** | DuckDB's option to line up the columns of several files by name, with NULL where a file lacks a column |

### Common mistakes

- Building the OBT from the raw tables instead of from the star: every rule (latest address, `unknown` category, the "not yet" date) must then be written twice, and the two drift apart.
- Editing an OBT in place. A rename that stops halfway left 561 products with two category names; rebuild it from the star instead.
- Expecting one big table to be faster everywhere. In PostgreSQL every OBT question read the whole 51.4 MB, and two of six questions were slower than on the star.
- Judging the size of an OBT on a row store. 1.35 times the star in PostgreSQL, 1.14 times in Parquet: decide on the store you will really use.
- Summing distinct counts from a rollup: 99,470 "orders" for 98,666, 98,853 "people" for 95,420.
- Forgetting to refresh a rollup after each load, or refreshing it on another schedule than the load: the dashboard on the rollup and the one on the star disagree (145.00 against 1,145.00 for a day in our test).
- Updating every row of a big PostgreSQL table and wondering why it doubled: each changed row is a new copy until VACUUM (50.8 MB became 102.3 MB).
- Storing every event property as JSON "to be flexible" and then querying the same five fields all day: each query parses text and casts types (62 to 66 ms against 22 to 24 ms for the typed columns in DuckDB here).
- Trusting a JSON key with no error: a misspelled key returns NULL, not an error.
- Reading files with different schemas without `union_by_name`: the first file's schema wins, and a new field disappears without an error.
- Choosing EAV for data that is queried by many fields at once: every question becomes a pivot, the values lose their types, and in PostgreSQL it was the biggest shape (647 MB).
- Storing money as a JSON number: it travels as a binary floating-point number (VARIANT shredded our amounts as DOUBLE); cast to a decimal type before adding up.

### Read more

- Kimball Group, [*Aggregate fact tables or cubes*](https://www.kimballgroup.com/data-warehouse-business-intelligence-resources/kimball-techniques/dimensional-modeling-techniques/aggregate-fact-table-cube/): rollups built only to make queries faster, picked automatically by the BI tool (aggregate navigation), like an index.
- Wikipedia, [*Denormalization*](https://en.wikipedia.org/wiki/Denormalization) and [*Entity–attribute–value model*](https://en.wikipedia.org/wiki/Entity%E2%80%93attribute%E2%80%93value_model): the trade-offs, and where EAV came from (medical records with thousands of possible fields).
- DuckDB docs, [*Combining Schemas*](https://duckdb.org/docs/stable/data/multiple_files/combining_schemas): by default the first file's schema is used, "columns missing from the first file are dropped"; `union_by_name` lines up columns by name.
- DuckDB docs, [*Struct*](https://duckdb.org/docs/stable/sql/data_types/struct), [*List*](https://duckdb.org/docs/stable/sql/data_types/list) and [*Variant*](https://duckdb.org/docs/stable/sql/data_types/variant): nested types, and VARIANT with its shredding into typed columns, in DuckDB's storage and in Parquet.
- Apache Parquet docs, [*Variant Shredding*](https://parquet.apache.org/docs/file-format/types/variantshredding/): how a semi-structured value is split into typed columns inside a Parquet file.
- PostgreSQL docs, [*ALTER TABLE*](https://www.postgresql.org/docs/current/sql-altertable.html) (when adding a column rewrites the table and when it is only a catalog change), [*REFRESH MATERIALIZED VIEW*](https://www.postgresql.org/docs/current/sql-refreshmaterializedview.html) (CONCURRENTLY and its unique index), [*Routine Vacuuming*](https://www.postgresql.org/docs/current/routine-vacuuming.html) (why updated rows leave dead copies) and [*JSON Types*](https://www.postgresql.org/docs/current/datatype-json.html).
- The book of this phase: Ralph Kimball and Margy Ross, *The Data Warehouse Toolkit* (third edition, Wiley, 2013), chapter 1, on why dimensional models keep descriptions in dimensions, and where aggregates fit.

## Practice

Everything runs in one **terminal** (the text window where you type commands), in the project folder: `cd ~/orbit`. No graphics card is needed. The shop's database must be running: `docker compose -f infra/docker-compose.yml ps` should show `orbit-postgres` as `healthy`.

What stays after this practice: the schema `lab131` in the database (the OBT, the rollup, the per-person table and the four event tables, about 1.4 GB) and the Parquet files in `data/labs/131-one-big-table-or-a-star/` (about 210 MB, ignored by git). The star itself and the shop's tables are never changed: the change tests of step 2 work on copies and roll everything back. **To undo everything:** step 5.

Words again, briefly: the **star** is the fact table (one row per order item, keys and numbers) with its dimension tables (descriptions); the **OBT** (one big table) is the same items with every description copied onto each row; a **rollup** is a table of totals computed in advance; **PostgreSQL** stores rows side by side (a row store), **Parquet** files read by **DuckDB** store columns side by side (a column store).

### 1. Build what this page needs (2 min)

```bash
uv run python -m orbit.star.build      # the star ('A star schema for the shop')
uv run python -m orbit.star.keys       # its surrogate keys ('Keys')
uv run python -m orbit.data.visits     # the made-up click events, only if the table events is missing
```

These three are everything this page needs, starting from an empty `star` schema. The first two take about 4 s each; the third about 45 s, and it writes the table `events` of 'Product metrics: active users, retention, churn' again, the same 2,254,178 rows every time (fixed seed). To see whether `events` exists: `docker exec -it orbit-postgres psql -U orbit -d orbit -c "SELECT count(*) FROM events"`.

### 2. One big table against the star (3 min)

```bash
uv run python labs/131-one-big-table-or-a-star/obt.py
```

[`obt.py`](../../labs/131-one-big-table-or-a-star/obt.py) runs six parts in about 55 s (open it while it runs; the text at the top lists them, and each query sits next to a comment): it builds the OBT from the star in PostgreSQL and writes both shapes as Parquet files; prints their sizes; asks the six questions four ways (median of 7 runs each); makes the four changes on copies and rolls them back; builds the rollup and tests its freshness; and builds one row per person. What to find in the output:

- **Part 2:** `bytes/row` 101 for the fact table and 429 for the OBT; the shapes' totals, 43.1 MB against 58.1 MB in PostgreSQL, 6.7 MB against 7.6 MB in Parquet; and inside `obt.parquet`, the ids at 1.8 MB each against 239 bytes for the month of purchase.
- **Part 3:** the table of medians, and `True` in the last column of every row (all four ways gave identical answers); under it, `6,272 pages = 51.4 MB` in every row of the OBT column: PostgreSQL reads the whole wide table for every question.
- **Part 4:** 3,096 against 112,650 rows for the seller's region; 1 against 24 rows for the move; 3,029 against 11,115 for the rename; `561 products now have two category names`.
- **Part 5:** `rollup before REFRESH 145.00` against `star 1,145.00`, and the sums of orders and people that are too big.

Your times will differ from ours (other programs share the server); the counts, sizes and sums are the same on every run. Our three runs are in [`results.md`](../../labs/131-one-big-table-or-a-star/results.md).

### 3. Look at the three shapes (2 min)

```bash
docker exec -i orbit-postgres psql -U orbit -d orbit < labs/131-one-big-table-or-a-star/look.sql | less
```

(`docker exec -i orbit-postgres psql ...` runs psql, PostgreSQL's own tool for typing SQL, inside the container; `< file` feeds it [`look.sql`](../../labs/131-one-big-table-or-a-star/look.sql), which only reads; `| less` shows the output one screen at a time: space for the next screen, `q` to quit.) Part 1 shows the first item of the Olist files in the star: one text id, the item number, seven keys (`22806`, `8555`, `1023`, `14` and three date keys) and two amounts. Part 2 shows the same item in the OBT, one column per line (psql's expanded mode, `\x`): 68 lines, from `order_id` to `delivered_shop_event`, with `customer_city | sao paulo`, `product_category | housewares` and `seller_city | maua` among them. Part 3 shows how often the OBT writes the busiest seller's city (2,033 times). Parts 4 to 6 show the rollup on Black Friday 2017, its orders summed wrong (99,470 against 98,666), and the three biggest spenders as wide rows for a model.

### 4. Events whose fields keep changing (3 min)

```bash
uv run python labs/131-one-big-table-or-a-star/events.py
```

[`events.py`](../../labs/131-one-big-table-or-a-star/events.py) takes about two minutes and 6 GB of memory. It gives the 2,254,178 events their properties, loads the events before 16 July into the four shapes (in PostgreSQL and in Parquet), then loads the rest, which brings the new field `delivery_option`, and prints what each shape did; then the sizes and the two questions. What to find:

- **Step 1:** three example events as JSON, a page view, a checkout with its cart list and a payment with its experiment record.
- **Step 3:** the error of the wide table's old loader (`column "delivery_option" of relation "ev_wide" does not exist`); the typo that finds `0 rows, no error` in the JSON column; and the Parquet lines: an error when the new field is named, `7,319 values` with `union_by_name=True`, and `SELECT *` that reads the new checkouts without their delivery option and says nothing.
- **Step 4:** PostgreSQL from 371.1 MB (wide) to 647.0 MB (EAV); Parquet all between 39.9 and 43.8 MB.
- **Step 5:** `True` in the last column for every shape, and the medians.

### 5. Clean up (when you are done)

```bash
docker exec -it orbit-postgres psql -U orbit -d orbit -c "DROP SCHEMA lab131 CASCADE;"
rm -r data/labs/131-one-big-table-or-a-star
```

The first command deletes the schema `lab131` with everything this page made in the database; the second the Parquet files. The star, its key map, the table `events` and the shop's tables stay. (`events` stays because other pages use it; it is safe to keep.)

### What you built

- [`labs/131-one-big-table-or-a-star/obt.py`](../../labs/131-one-big-table-or-a-star/obt.py): one big table built from the star in PostgreSQL and in Parquet; size, six questions four ways, four changes rolled back, a rollup with its freshness test, one wide row per person
- [`labs/131-one-big-table-or-a-star/events.py`](../../labs/131-one-big-table-or-a-star/events.py): the click events with changing properties in four shapes (and VARIANT), a second load with a new field, sizes, two questions per shape
- [`labs/131-one-big-table-or-a-star/look.sql`](../../labs/131-one-big-table-or-a-star/look.sql) and [`results.md`](../../labs/131-one-big-table-or-a-star/results.md): the shapes side by side, and our three runs of both scripts
- The measured answer to "when is one wide table better than a star?": in a column store, for fixed questions, built from the star and never edited

**For the assistant:** the star (`star.*`) is the model of record. `lab131.obt_order_items` and `lab131.daily_sales` are derived copies from a lab; if they exist, they may be stale. Answer questions from the star, and never sum `orders` or `people` from `daily_sales`.

## Quiz after

These questions are about what you built and saw. Write your answer on the **Your answer** line under each question. Answer all 10 first, and only then check them in [Answers: quiz after](#answers-quiz-after) at the end of this page.

Reminder: the **OBT** (one big table) is the fact table with every dimension's columns copied onto each row; the **star** keeps each description once, in its dimension; a **rollup** is a table of totals computed in advance; a **row store** (PostgreSQL) reads whole rows, a **column store** (Parquet with DuckDB) reads only the columns a question names.

**1.** The OBT was 1.35 times the star's size in PostgreSQL but only 1.14 times in Parquet. Why the difference?

- A. PostgreSQL writes every copied description in full in every row (429 bytes per OBT row against 101 per fact row); Parquet's dictionary encoding writes each different value once per block and a small code per row, so the month of purchase, on 112,650 rows, took 239 bytes
- B. Parquet leaves out the columns that nobody queries
- C. PostgreSQL stores the OBT twice, once for each index
- D. The Parquet file has fewer rows than the PostgreSQL table

**Your answer:**

**2.** In PostgreSQL, the OBT answered "revenue per category per month" faster than the star (58 to 66 ms against 86 to 96), but "revenue and people per customer state" slower (301 to 321 against 202 to 234). What explains both?

- A. The OBT has no index, the star has one on every key
- B. PostgreSQL caches the star but not the OBT
- C. The second question returns more rows
- D. A row store reads whole rows, so every OBT question read the whole 51.4 MB; that was worth it where the star had to join the calendar for 112,650 rows, and not where the star's join was to a small table with narrow rows, and the OBT counted different people by a 32-character text instead of a 4-byte key

**Your answer:**

**3.** For "revenue per category per month", DuckDB read 0.3 MB of the 7.6 MB `obt.parquet` and answered in 28 to 31 ms, about twice as fast as on the star's files. Why did the OBT's 68 columns not slow it down?

- A. DuckDB keeps the whole file in memory after the first query, so reading costs nothing
- B. The OBT file is sorted by category
- C. A column store reads only the columns a question names (here the month, the category and the price), so the other 65 columns are never read, and with no join to do, the OBT has less work than the star
- D. DuckDB used an index on the category

**Your answer:**

**4.** The category `bed_bath_table` is renamed. What does that cost in each shape?

- A. The same in both: one row
- B. Nothing in the OBT, because Parquet files can be changed in place
- C. In the star 11,115 rows, in the OBT 3,029
- D. In the star 3,029 rows of `dim_product` (25 to 37 ms); in the OBT 11,115 item rows (118 to 133 ms), and in Parquet the whole 7.6 MB OBT file must be written again, against 0.9 MB for the product file

**Your answer:**

**5.** `obt.py` renamed the category only on the rows of 2018, as a job would that stopped halfway. What did it find, and what is the cure?

- A. Nothing: PostgreSQL refused the incomplete change
- B. The star also had two names, because the OBT is linked to it
- C. 561 products had two category names in the OBT and the category's revenue was split in two (498,919.42 and 538,069.26): the update anomaly; the cure is never to edit the OBT and to build it again from the star, where the name is stored once
- D. The OBT lost the 2017 rows

**Your answer:**

**6.** Summing the `orders` column of the rollup `daily_sales` gives 99,470, but the star has 98,666 orders with items. Why?

- A. A count of different orders is non-additive: an order with items in two categories (or on a row of each of two groups) is counted in each group's row, so adding the rows counts it again; distinct counts must be counted from the fact rows
- B. The rollup was built before the last orders arrived
- C. The rollup includes canceled orders and the star does not
- D. Rounding in the materialized view

**Your answer:**

**7.** A made-up item of 1,000.00 arrives in the star on 3 September 2018. What did the rollup show for that day, and what fixes it?

- A. 1,145.00 at once, because a materialized view follows its tables automatically
- B. Still 145.00, because a materialized view stores the answer of its last refresh; `REFRESH MATERIALIZED VIEW` (0.42 to 0.47 s here) brought it to 1,145.00; `CONCURRENTLY` lets readers go on reading meanwhile and needs a unique index
- C. An error, because the view's rows no longer agree with the star
- D. 1,000.00, because the view keeps only the newest item of a day

**Your answer:**

**8.** The new event field `delivery_option` arrives. What happened in the PostgreSQL shapes?

- A. All three shapes refused the load until a column was added
- B. The wide table's loader failed with `column "delivery_option" ... does not exist` until `ALTER TABLE ... ADD COLUMN` (a few ms); the JSON column and the EAV table took the load unchanged, and a query with a misspelled JSON key found 0 rows without an error
- C. The JSON column refused values with a new key
- D. The EAV table needed a new column `delivery_option`

**Your answer:**

**9.** The checkouts of both loads were read together from Parquet: the first file has no `delivery_option`, the second has it. What did DuckDB do?

- A. It always lines up columns by name, so the new field appeared with NULL for the old rows
- B. It refused every query on the two files
- C. It took the schema of the larger file
- D. Without `union_by_name` it took the first file's schema: naming the new field gave an error, and `SELECT *` returned the new checkouts without their delivery option and no error; with `union_by_name = true` all 7,319 values came back, NULL in the old rows

**Your answer:**

**10.** In PostgreSQL the event shapes took 371.1 MB (wide) to 647.0 MB (EAV); in Parquet all of them took 40 to 44 MB. Why are they so close in Parquet?

- A. Parquet drops empty rows
- B. In a column store a NULL costs almost nothing (a definition level of 0, no value stored), and repeated names and values shrink in the dictionary, so many empty columns, repeated JSON keys and repeated attribute names all compress well; in PostgreSQL every jsonb row repeats its key names and every EAV value carries its event id and field name
- C. The Parquet files hold only the first load
- D. DuckDB converts every shape to the same wide table before writing

**Your answer:**

**Done?** Check yourself in [Answers: quiz after](#answers-quiz-after).

## Interview questions

After this iteration you can answer these. Pick two, say your answer out loud in under 2 minutes, then compare with the [model answers](#answers-interview-questions) at the end of this page.

A few words appear in almost every question:

- **Star schema:** a fact table (events with numbers) in the middle, joined by keys to dimension tables (descriptions such as customer, product, date).
- **One big table (OBT), wide table:** the facts with every description copied onto each row, so no join is needed.
- **Row store, column store:** a database that keeps rows together (PostgreSQL) or columns together (BigQuery, Snowflake, Parquet).
- **Rollup:** a table of totals at a coarser grain, computed in advance.

### Data engineering

**1. When is one wide table better than a star schema?**

*Think of fixed or open questions, row or column store, how often descriptions change, who writes the queries, and where the wide table comes from.*

**2. You store click events whose fields change every few weeks. Wide table, EAV or JSON?**

*Think of what each costs in storage and in a typical query, what happens when a new field arrives, and of a mix of typed columns and one flexible column.*

**3. Can one data model serve both BI dashboards and machine learning?**

*Think of what each consumer wants (totals by dimension against one row per entity at a point in time), and of one source with derived shapes.*

**4. When do you use nested and repeated fields in a columnar warehouse?**

*Think of an order and its items, of what a struct and a list are stored as, of avoiding a join and a fan-out, and of what is awkward about them.*

**5. When do you build pre-aggregated rollups, and what can go wrong?**

*Think of speed, freshness and consistency, of additive and non-additive measures, and of when to refresh.*

**6. A dashboard reads a wide table of a billion rows, and the business wants one more column. What does it cost?**

*Think of a catalog-only change against filling every row, of rewriting files in a lake, and of building the table from the star instead.*

### From the question banks

The folder [questions/](../../questions/) holds three lists of interview questions, with an estimate of how often each one is asked: **AI** (AI engineering), **DE** (data engineering) and **ML** (machine learning engineering). The number is the question's number in its list. This iteration prepares you for the questions below. Ask yourself each one. The last column says where on this page the answer is.

| Bank | Question | Where the answer is |
|---|---|---|
| DE 79 | Normalized model or one wide table (OBT): when do you choose which? | [Interview questions 1 and 6](#answers-interview-questions), [Theory, parts 1 to 4 and 7](#1-three-shapes-for-the-same-facts), [Practice, step 2](#2-one-big-table-against-the-star-3-min) |
| DE 96 | Clickstream events: a wide table, EAV or JSON? | [Interview question 2](#answers-interview-questions), [Theory, part 6](#6-click-events-whose-fields-keep-changing), [Practice, step 4](#4-events-whose-fields-keep-changing-3-min) |
| DE 115 | One model for both BI and machine learning: how? | [Interview question 3](#answers-interview-questions), [Theory, part 7](#7-when-is-one-wide-table-better-than-a-star-and-the-reverse) |
| DE 117 | Nested and repeated fields in a columnar store: when and why? | [Interview question 4](#answers-interview-questions), [Theory, part 6](#6-click-events-whose-fields-keep-changing) |
| DE 119 | Pre-aggregated rollups: when, and at what cost? | [Interview question 5](#answers-interview-questions), [Theory, part 5](#5-the-third-shape-a-pre-aggregated-rollup) |

## Finish

1. Add a row for this iteration to the [progress table](../README.md#progress), with your two quiz scores and the date, for example:

```
| 131 | [One big table or a star?](phase-12-data-modeling/131-one-big-table-or-a-star.md) | Lab | 6/10 | 9/10 | 2027-05-10 |
```

2. Add what you measured to the [scoreboard](../../docs/scoreboard.md), with your own numbers from practice steps 2 and 4 (put the next free number in the first column):

```
| N | 131 · One big table or a star? | The shop's star against one big table of 68 columns (112,650 items), PostgreSQL and Parquet/DuckDB; six questions, medians of 7 runs; changes rolled back | OBT in DuckDB: 7.6 MB, revenue per category per month 28-31 ms; a category rename touches 11,115 rows | star: 6.7 MB in Parquet, 43.1 MB in PostgreSQL (OBT 58.1 MB); the same question 65-68 ms in DuckDB, 86-96 ms in PostgreSQL; the rename touches 3,029 rows | `uv run python labs/131-one-big-table-or-a-star/obt.py`; `uv run python labs/131-one-big-table-or-a-star/events.py` |
```

3. Update the counts in the README (how many iterations you have finished, how ready you are for each interview, how far the next milestone is):

```bash
uv run python scripts/build_roadmap.py
```

4. Save a snapshot of your work in git (the project's history) and upload it. `git status` first: nothing under `data/` may be in the list (it is in `.gitignore`):

```bash
git status
git add -A
git commit -m "Iteration 131: One big table or a star?"
git push
```

## Answers

Open each part only after you have answered its questions.

### Answers: quiz before

**1. C.** Taught in 'A star schema for the shop', theory part 6. The star does the walk up the tree once, in the build, and writes the department on each product row: one join and one `GROUP BY department`. That is denormalization inside a dimension; this page takes the same idea to the end, copying every dimension onto every fact row.
*Why not the others:* A: stars have hierarchies; they are flattened into columns. B: the star keeps the product flat; an index does not remove the recursive walk. D: the department describes the product, so it belongs in the product dimension, not on 112,650 fact rows (which is what an OBT does).

**2. C.** Taught in 'A star schema for the shop', theory part 3. One row per person can hold one address, and the build's rule is the address of the latest order: Aracati, CE. This page's OBT copies that same address onto every item of the person, and a move means rewriting all of them.
*Why not the others:* A: the rule is the latest address, not the first. B: one row per person means one state per person. D: nobody is left out; the rule decides the address.

**3. D.** Taught in 'Keys', theory part 5. The unknown member (-1, labeled `unknown`) keeps the 53 items (2,349.94 reais) in every plain JOIN, so the totals stay complete. The OBT built here copies the dimension's labels, so such items would read `unknown` in the OBT too.
*Why not the others:* A: NULL is what the unknown member replaces; a plain JOIN would drop the rows. B: no key is ever guessed. C: deleting rows would break the reconciliation with the shop.

**4. B.** Taught in 'Keys', theory part 1. The surrogate key is the dimension's primary key and the only key in the fact table; the business key stays in the dimension as an ordinary, unique column. The OBT of this page copies `customer_unique_id` onto every item row, and that column is one of its two heaviest in Parquet (1.8 MB), because its values are almost all different.
*Why not the others:* A: without the business key, nobody could find a source row's dimension row. C: the fact table holds only our keys. D: the shop keeps its own copy, but the star needs it too.

**5. B.** Taught in 'Grain, facts and dimensions', theory part 5. A seller who sells in many months is counted once per month; the counts of different things cannot be added across groups. This page meets the same trap in its rollup: summing the rollup's `orders` gives 99,470 for 98,666 orders.
*Why not the others:* A: deleting sellers would make the sum smaller, not larger. C: calendar months do not overlap. D: 1,784 is counted directly from the rows of the year.

**6. D.** Taught in 'Row store or column store?', theory part 3. A column store reads the columns a question names; with all 19 of them, it reads the whole file. That is why one big table costs little in DuckDB for questions that name three of its 68 columns: question 1 read 0.3 MB of 7.6 MB.
*Why not the others:* A: statistics are kept for every column whatever the query. B: the times were measured with the file cached. C: the compression is the same whatever the query reads.

**7. A.** Taught in 'pandas, Polars and DuckDB', theory part 7. `category` is a small table of the 261 names plus a 2-byte code per row: Parquet's dictionary encoding inside pandas. The same trick is why the OBT's copied city names and months cost so little in Parquet.
*Why not the others:* B: every row keeps its value. C: category does not compress with a codec; it replaces repeats by codes. D: the rows keep their order and their values.

**8. B.** Taught in 'Inside a Parquet file', theory part 8. One column of all items, plus two small numbers per item (Dremel's column striping): the repetition level says where a new row's list starts, the definition level how much of the value exists. That is how the cart lists of this page's nested shape are stored, and why reading `checkout.cart` reads one column.
*Why not the others:* A: Parquet stores lists natively; JSON text would be the JSON shape. C: a fixed set of positional columns is what a flat wide table is forced into. D: lists are part of Parquet's format.

**9. A.** Taught in 'Messy data in SQL', theory part 4. `->` keeps JSON, so you can take the next key; `->>` gives text, to compare or cast: `(props ->> 'amount')::numeric` in this page's queries. A misspelled key in either gives NULL, without an error, which this page measured.
*Why not the others:* B: a path of several keys is written with `#>>` or by chaining. C: both work on objects; a number picks a list element. D: `->` returns jsonb, not text.

**10. D.** Taught in 'Funnels and pivots', theory parts 3 and 7. Group by the unit and write one aggregate over a condition per new column. This page's EAV query does exactly that, `max(value) FILTER (WHERE attribute = 'payment_type')`, to turn the attribute rows back into columns.
*Why not the others:* A: UNION ALL stacks rows; it does not make columns. B: a recursive CTE walks hierarchies. C: GROUPING SETS make subtotal rows, not columns.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress).

Now go back up and read the [theory](#theory).

### Answers: quiz after

**1. A.** A row store writes each value of each row in full: the OBT's row is 429 bytes against the fact row's 101, and the table grows from 12.3 to 51.4 MB. Parquet writes each different value of a column once per block and a small code per row, so a copied description costs a few bits per row: 239 bytes for the purchase month, 178,414 for the customer's city. The heavy columns in Parquet are the ids with almost all values different, which weigh as much in the star.
*Why not the others:* B: every column is in the file. C: the indexes are counted separately; the primary key index is one, for both shapes. D: both hold the same 112,650 rows; the build checks it.

**2. D.** Pages tell the story: the OBT read 6,272 pages (51.4 MB) for every question, the star 1,996 pages for question 1 and 2,542 for question 2. Joining 112,650 rows to the calendar costs more than reading 35 MB more from memory, so question 1 favored the OBT; question 2's star join is to the customer table and counts people by integer keys, so the star won.
*Why not the others:* A: both have one primary key index, and these questions read whole tables, not through indexes. B: both were in memory, measured in turns. C: question 1 returns 1,283 rows, question 2 only 27.

**3. C.** DuckDB's profiler counted 0.3 MB read: the three columns the question names. A star query must also read the keys and the dimension columns and join them (0.6 MB and a join). The width of a table costs a column store almost nothing until a question asks for many columns.
*Why not the others:* A: the file is cached by the operating system in both cases; DuckDB still reads the columns it needs, and only those. B: the file is in purchase-date order. D: DuckDB has no index on Parquet; it uses min and max statistics, which do not help a full aggregation.

**4. D.** The star stores the category once per product (3,029 products of `bed_bath_table`), the OBT once per item sold (11,115). And a Parquet file cannot be changed in place, so the OBT's 7.6 MB file must be written again (634 to 662 ms), against 0.9 MB for the product file (52 to 76 ms).
*Why not the others:* A: the name sits on many rows in both shapes, more in the OBT. B: Parquet files are written again, never changed in place. C: the other way round.

**5. C.** The OBT stores the name 11,115 times, so a change that misses some copies leaves it disagreeing with itself. The star cannot: the name is stored once. The rule: the OBT is derived; change the star and rebuild the OBT.
*Why not the others:* A: each UPDATE was valid on its own; the database cannot know the business meant "all rows". B: the OBT is a copy, not linked; the star was unchanged. D: no row was lost; their names differ.

**6. A.** The rollup's rows are day × category × customer state; an order with items in two categories appears in two rows, and adding the rows counts it twice. The same holds for people (98,853 for 95,420). Revenue, which is additive, adds up exactly to 13,591,643.70.
*Why not the others:* B: the rollup was built from the same star in the same run. C: both hold the same items, whatever the status. D: counts are whole numbers; nothing is rounded.

**7. B.** A materialized view is a stored answer, not a live query. Until it is refreshed, a dashboard on it and a dashboard on the star disagree (145.00 against 1,145.00). The usual fix is to refresh right after each load, in the same job, and to test that its totals equal the star's.
*Why not the others:* A: that is a plain view, which runs its query on every read. C: PostgreSQL does not compare them. D: the view sums all items of a day.

**8. B.** The wide table has a fixed list of columns, so a loader that sends a new one fails, and a loader that sends only known columns loses the values silently (7,319 here). The JSON column takes any key, and so moves the checks into the queries: a typo gives NULL, not an error. EAV needs nothing: a new attribute is new rows.
*Why not the others:* A: only the wide table refused. C: jsonb accepts any key. D: EAV stores the field's name as data, in the `attribute` column.

**9. D.** DuckDB's documentation: by default it reads the schema of the first file, columns missing from the first file are dropped, and with `union_by_name` it lines them up by name. We saw both: an error when the field is named, silence with `SELECT *`, and all 7,319 values with `union_by_name = true`; listing the newer file first also worked.
*Why not the others:* A: lining up by name is an option, not the default. B: queries that do not name the new field ran. C: the first file listed decides, not the larger one.

**10. B.** Parquet stores no value for a NULL (only a definition level), and repeated texts become dictionary codes, so the wide shape's empty columns and the JSON and EAV shapes' repeated names all shrink. PostgreSQL stores each jsonb object's keys in every row, and the EAV table repeats the event id and the field name for each of its 3,110,913 values, plus an index to find them.
*Why not the others:* A: no row is dropped; all 2,254,178 events are in every shape. C: the sizes are of both loads. D: each shape keeps its own layout; their schemas differ.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress) next to your quiz-before score.

Next: the [interview questions](#interview-questions).

### Answers: interview questions

Read these only after you have answered out loud. The words in **bold** are the proper technical terms: use them in a real interview. The plain explanation next to each one is for you, so you understand what you are saying.

#### 1. When is one wide table better than a star schema?

**It depends on the questions, the storage and how often descriptions change; usually you keep the star and build wide tables from it.**

- **Wide table wins:** fixed, repeated questions (a dashboard, a feature table); a **columnar** warehouse, where copies compress (our OBT: 1.14 times the star in Parquet) and a query reads only its columns, so the saved joins are pure gain (2 times faster on our join-heavy questions in DuckDB); users or BI tools that should not write joins (no fan-out, no wrong join); append-only data.
- **Star wins:** open, exploratory questions; descriptions that change (a rename touched 3,029 rows in the star and 11,115 in the OBT; a new seller attribute 3,096 against 112,650); history (type 2 versions live in one dimension); a **row store** such as PostgreSQL, where every OBT question reads every column (51.4 MB against 12 to 21 MB); several fact tables sharing **conformed dimensions** (one dimension used by all of them); big data with wide dimensions.
- **Rule:** the OBT is a **derived** table, built from the star after every load, never edited. A half-done rename left 561 products with two names in our OBT.
- Mention cost too: in warehouses that bill by bytes scanned, a wide table is cheap per query (only the named columns are read), but a rebuild rewrites everything.

#### 2. You store click events whose fields change every few weeks. Wide table, EAV or JSON?

- **Wide table** (one typed column per field, NULL where absent): smallest in PostgreSQL (371 MB for 2.25 million events), fast and typed for queries (22 to 24 ms in DuckDB for our payment question); but a new field needs a schema change, and a loader that ignores unknown fields loses them silently.
- **JSON / VARIANT column:** takes any new field with no change; but types are decided in every query (`(props ->> 'amount')::numeric`), a misspelled key gives NULL without an error, and queries are slower (62 to 66 ms in DuckDB; 164 to 177 ms in PostgreSQL). jsonb repeats keys in every row (421 MB). VARIANT can **shred** common fields into typed columns; measure it, it was slow in our version.
- **EAV** (event, attribute, value): never needs a schema change; good for "all values of one field" (the fastest shape in PostgreSQL for the cart question); but values lose their types, every multi-field question is a **pivot**, and in PostgreSQL it was the biggest (647 MB).
- **In practice: a hybrid.** Fixed and popular fields as typed columns or structs; rare and new ones in a JSON/VARIANT column; promote a field to a column when it becomes popular; an **event contract / schema registry** so a new field is announced, and `union_by_name` (or the warehouse's schema evolution) when files with different schemas are read together.
- In a column store, all shapes are about the same size (40 to 44 MB here): decide on query speed and safety, not storage.

#### 3. Can one data model serve both BI dashboards and machine learning?

- **One source, several shapes.** The **star** (or another conformed model) is the single place where definitions live ("revenue", "active customer"), so a dashboard and a model agree.
- **BI** wants totals by dimensions: the star itself, wide tables and rollups built from it.
- **Machine learning** wants **one row per entity (and per point in time)** with features as columns: a **feature table**, also derived from the star (ours: 95,420 rows, one per buyer, made in about 0.5 s).
- **The hard part is time:** features must use only what was known before the prediction moment (**point-in-time correctness**), which needs dated dimension versions (type 2) and as-of joins; a feature table computed from today's state leaks the future.
- Keep the derived tables reproducible (built by code from the model), tested against the model's totals, and documented in one catalog.

#### 4. When do you use nested and repeated fields in a columnar warehouse?

- **What they are:** a **nested** field is a record inside a row (a **struct**: `payment {order_id, amount, type}`), a **repeated** field is a list (`checkout.cart`). Parquet, BigQuery and DuckDB store each struct field as its own column and a list as one column of items with repetition levels (Dremel), so `payment.amount` is read like any column.
- **Use them** for data that belongs to its parent and is read with it: an order with its items, an event with its context, a session with its pages. One row per order with a list of items avoids a join and the fan-out that copies the order's payment onto each item ('Grain, facts and dimensions'), and keeps the event's natural shape.
- **Typed:** unlike JSON, the fields have types and the reader can skip columns; in our test the nested shape answered the payment question about as fast as the flat wide table (27 to 39 ms against 22 to 24 ms).
- **Awkward:** questions across the list need `UNNEST` (and how you write it matters: in DuckDB a join in FROM took 260 to 265 ms, unnest in SELECT 31 to 34 ms); changing a struct's fields is a schema change, and files with different struct fields need `union_by_name`; row stores and some BI tools handle them poorly.

#### 5. When do you build pre-aggregated rollups, and what can go wrong?

- **When:** a frequent, measured-slow question over a big fact table, at a known coarser grain (day × category × state). Ours answered in 21 to 23 ms against 70 to 84 on the star.
- **Only additive measures** (sums, counts of events) roll up. **Distinct counts, averages and ratios do not:** our rollup's orders summed to 99,470 for 98,666. Store sums and counts, divide at the end; for distinct counts go back to the facts or store a mergeable sketch (**HyperLogLog**).
- **Freshness and consistency:** a rollup is only as fresh as its last refresh (145.00 against 1,145.00 in our test). Refresh in the same job as the load, then test that its totals equal the detail. `REFRESH ... CONCURRENTLY` keeps readers working but needs a unique index and takes longer.
- **Coverage:** it cannot answer questions below its grain or by other dimensions; keep the atomic star, and route queries to the rollup only when it fits (Kimball calls this **aggregate navigation**; many BI tools do it automatically).
- **Don't build them early:** each rollup is one more table to refresh, test and explain.

#### 6. A dashboard reads a wide table of a billion rows, and the business wants one more column. What does it cost?

- **Adding the column empty** (or with a constant default) is a catalog change in PostgreSQL and most warehouses: milliseconds (ours 0.6 to 1.0 ms).
- **Filling it** means writing every row: in PostgreSQL an UPDATE writes a new copy of each row (our 112,650 rows: 1.15 to 1.33 s, and the table doubled from 50.8 to 102.3 MB until VACUUM); in a lake of Parquet files, every file is written again (7.6 MB here; terabytes there). In the star, the same attribute is a column of one dimension (3,096 rows, 23 to 25 ms).
- **Better:** add the attribute to the dimension, and let the next scheduled rebuild of the wide table pick it up (the wide table is derived anyway); or, for a lake table format with schema evolution (Iceberg, Delta), add the column and fill it only for new data, if the business accepts NULL for old rows.
- Say the trade-off out loud: the wide table saved every reader a join, and charges every change a full rewrite.

---

<!-- nav:start -->
**Previous:** [130 · Keys](130-keys.md) · **Next:** [132 · History: slowly changing dimensions](132-history-slowly-changing-dimensions.md) · [Phase 12: Tables built for questions](README.md) · [Roadmap](../../ROADMAP.md)

**Next milestone:** *The assistant asks your own model about a delivery.* (The agent asks a model, in 32 iterations)
<!-- nav:end -->
