# 128 · Grain, facts and dimensions

`DE` · `Scratch` · [Phase 12: Tables built for questions](README.md) · 30 minutes

**Goal:** before building a single table for analysts, decide what one row of it means. Measure four candidate grains of the shop on the real data (one order, one order item, one payment, one day of sales per product): how many rows each has, what each can answer and what it cannot. See with real numbers what goes wrong when two grains share one table: what the orders paid adds up to 20.3 million reais instead of 15.8 million. Then sort the shop's columns into facts and dimensions, sort the facts into numbers you may add up everywhere, only across some dimensions, or never, and build a small calendar table to see why it beats date functions. At the end you can answer "What is the grain of a fact table, and why do you decide it first?" with numbers of your own.

**You will learn:** what the grain of a table is, why it is the first design decision, and what the atomic grain is; what each candidate grain of the shop can and cannot answer; how mixing two grains in one table counts numbers twice, and the two cures (one table per grain, or splitting a number between rows by a written rule, called allocation); the difference between a fact table and a dimension table, and between a measure and a descriptive attribute; additive, semi-additive and non-additive measures, and how to roll up an average or a distinct count correctly; what a date dimension is and why a calendar table beats date functions.

**Words you need first:**

- **Terminal:** the text window where you type commands. All commands on this page run in the project folder, `~/orbit`.
- **uv:** the tool that installs Python and the libraries the project needs; `uv run python ...` runs a Python file with them ('Setup and first LLM call').
- **The shop:** the Olist orders in PostgreSQL (the database server in the container `orbit-postgres`), loaded in 'Meet the data: load the shop into Postgres': `orders` (one row per order), `order_items` (one row per item of an order, with `price` and `freight_value`, the delivery cost), `order_payments` (one row per payment), `order_reviews`, `products`, `customers`, `sellers`.
- **Grain:** what one row of a table stands for: one order, one item, one payment ('Joins and their traps').
- **Fan-out:** a row that meets several partners in a join and appears once for each of them, so a sum over it grows ('Joins and their traps').
- **Aggregate:** a function that turns many rows into one value, such as `sum`, `avg`, `count` ('SELECT and the order of execution').
- **psql:** PostgreSQL's own tool for typing SQL; `docker exec -it orbit-postgres psql -U orbit -d orbit` opens it inside the container.

> **From Noor, chief executive:** Last year's sales came to me twice this week: the shop's report says 20.3 million reais, finance says 15.8 million. Both came out of the same database, and both teams swear their query is right. We are about to build new tables for all our reports. Before anyone builds one, I want a rule that makes this impossible: every table says what one of its rows means, and nobody adds up a number in a table where it does not belong.

## How to use this page

Everything for this iteration is on this one page. Work from top to bottom, and do not look at the answers before you have answered.

| Step | What you do | Time |
|---|---|---|
| [Quiz before](#quiz-before) | Answer 10 questions about earlier iterations, then check them | 5 min |
| [Theory](#theory) | Read about grains, facts, dimensions and the kinds of measure | 5 min |
| [Practice](#practice) | Measure the shop's grains, then write the key lines yourself | 10 min |
| [Quiz after](#quiz-after) | Answer 10 questions about what you did, then check them | 5 min |
| [Interview questions](#interview-questions) | Answer two out loud, then compare with the model answers | 5 min |
| [Finish](#finish) | Write down your scores and what you measured, and save your work | 2 min |
| [Answers](#answers) | All the answers, at the end of the page | |

## Quiz before

All 10 questions come back to what earlier iterations taught. Most are about what this page builds on: the grain and fan-out of 'Joins and their traps', denormalized copies in 'Keys and normal forms', the average of percentages in 'Funnels and pivots', distinct counts in 'Product metrics: active users, retention, churn', the date spine of 'Time, dates and missing days', averages and medians in 'Messy data in SQL', and stored results in 'CTEs, subqueries and views'. Two come from the pipeline phase: 'Idempotency: safe to run twice' and 'Row store or column store?'. Each one is marked *review* with the iteration it comes from. Write your answer on the **Your answer** line under each question, or run `uv run python scripts/quiz.py 128` to answer by clicking. Answer all 10 first, and only then check them in [Answers: quiz before](#answers-quiz-before) at the end of this page.

A few words used below: a **join** puts the rows of two tables side by side by a shared column, such as `order_id`; the **grain** of a table is what one of its rows stands for; an **aggregate** such as `sum` or `avg` turns many rows into one value.

**1.** *(review: 'Joins and their traps')* After joining payments to items, each payment stood on one row per item of its order, and the sum grew. Someone "fixes" it with `sum(DISTINCT payment_value)`. What does that give?

- A. The right total, because `DISTINCT` removes the copies made by the join
- B. A total far too small (7,700,442.27 instead of 16,008,872.12), because different payments of the same amount, such as the 324 payments of exactly 50.00, are counted once
- C. An error: `DISTINCT` is not allowed inside `sum`
- D. The same wrong total as before, because `DISTINCT` is ignored after a join

**Your answer:**

**2.** *(review: 'Joins and their traps')* Sam wants what each order paid next to what its items cost, for all orders. Which query cannot count anything twice?

- A. Add up the payments per order, add up the item prices per order, and join the two results on `order_id`, which is then unique on both sides
- B. Join `order_items` to `order_payments` on `order_id`, then add up both columns
- C. Join the two tables with a CROSS JOIN and filter afterwards
- D. Join them with a LEFT JOIN instead of an INNER JOIN

**Your answer:**

**3.** *(review: 'Keys and normal forms')* A reporting team wants one wide table with the seller's city on every order item, to make its queries simple. That page called this **denormalization** (putting copies back on purpose). How is it done safely?

- A. Copy the city once by hand and let people correct it in the wide table when a seller moves
- B. Never: a wide table is always wrong
- C. Make the wide table the only place the city is kept, and delete it from `sellers`
- D. Keep the normalized tables as the one source of truth, build the wide copy from them (a stored view, a nightly job), rebuild it instead of editing it, and test that the rules still hold in the copy

**Your answer:**

**4.** *(review: 'Funnels and pivots')* One class of 20 pupils has 18 passes (90%); another class of 80 has 40 passes (50%). What is the pass rate of all 100 pupils?

- A. 70%, the average of the two rates
- B. 58%: (18 + 40) ÷ (20 + 80), the ratio of the sums
- C. 50%, the rate of the bigger class
- D. It cannot be known from these numbers

**Your answer:**

**5.** *(review: 'Product metrics: active users, retention, churn')* In June the 30 daily active user counts (DAU) add up to 147,375, but the monthly active users (MAU, the different visitors of the month) are 57,792. Why the difference?

- A. The DAU counts include made-up visitors that MAU leaves out
- B. MAU only counts visitors who paid
- C. The sum counts a person once for every day they came; MAU counts each person once, so a distinct count cannot be added up over days
- D. Some days of June are missing from MAU

**Your answer:**

**6.** *(review: 'Time, dates and missing days')* `GROUP BY` on the day of purchase gives 634 rows from 4 September 2016 to 17 October 2018, but that period has 774 days. What is a **date spine**, and why does a daily report need one?

- A. An index on the date column, which makes `GROUP BY` faster
- B. The days that have the most orders, used to scale a chart
- C. A complete list of days made without looking at the data; the counts are put on it with a LEFT JOIN, so the 140 days with no order show as 0 instead of being missing
- D. A rule that deletes the days with no orders, so that averages are not pulled down

**Your answer:**

**7.** *(review: 'Messy data in SQL')* The shop's items cost 120.65 reais on average, but the median (the middle price after sorting) is 74.99, and only 28.5% of the items cost more than the average. What explains it?

- A. The average was computed on a sample, the median on all items
- B. The median skips NULL prices, the average does not
- C. Prices are stored as `numeric`, which rounds the average up
- D. A few very expensive items pull the average up, while the median does not move for them

**Your answer:**

**8.** *(review: 'CTEs, subqueries and views')* What is a **materialized view**?

- A. A saved query whose result is stored like a table: reading it is fast, but it shows the data of its last refresh until `REFRESH MATERIALIZED VIEW` runs again
- B. A saved query that stores no rows and runs again on every read
- C. A table that only one connection sees and that disappears with it
- D. A copy of a table on another server

**Your answer:**

**9.** *(review: 'Idempotency: safe to run twice')* A job loads one day of order items into a PostgreSQL table. Which way of loading lets you run it twice, or after a crash, and still have each row once?

- A. "Replace the day": `DELETE` the day's rows and `INSERT` them again, in one transaction
- B. `INSERT` the day's rows every time; duplicates can be removed later
- C. `INSERT` the rows one by one, each in its own transaction
- D. Append the rows and write the run's time into a column

**Your answer:**

**10.** *(review: 'Row store or column store?')* "Trips and money per day" over the month of rides read 1,061 MB in PostgreSQL and 32.3 MB in DuckDB on Parquet. Why so different?

- A. DuckDB keeps the whole month in memory between queries
- B. PostgreSQL reads every row twice, once for each column
- C. A column store reads only the columns the question names (here two), compressed; a row store reads every row at its full width
- D. The Parquet file holds fewer rides than the PostgreSQL table

**Your answer:**

**Done?** Check yourself in [Answers: quiz before](#answers-quiz-before), then come back and read the theory.

## Theory

What one row means, why that comes first, and how the columns of a table for analysts sort themselves once it is decided. Every new word is explained the first time it appears. Every number comes from the lab of this page, [`labs/128-grain-facts-and-dimensions/measure.py`](../../labs/128-grain-facts-and-dimensions/measure.py), with its output in [`results.md`](../../labs/128-grain-facts-and-dimensions/results.md).

### 1. What does one row mean? Decide it first

The **grain** of a table is what one row of it stands for, said in business words: "one row is one item of one order, as it was sold". 'Joins and their traps' used the word to explain why a sum grows after a join. In this phase it becomes a **design decision**: the first one you make for every table built for analysts.

Think of a supermarket. At the till, the same shopping can be written three ways: the **receipt lines** (one line per item: milk 1.20, bread 2.50), the **receipt total** (one line per shopping trip: 3.70, paid by card), and the **end-of-day sheet** (one line per product per day: milk, 412 sold). Each is correct. Each answers different questions. And if you staple a receipt total onto every receipt line, the day's takings suddenly look much bigger than they were.

Ralph Kimball and Margy Ross, in *The Data Warehouse Toolkit* (the book of this phase), design an analytical table in four steps, in this order: choose the **business process** (the activity that creates the data, such as "selling items"), **declare the grain**, choose the **dimensions** (the descriptions you filter by), and choose the **facts** (the numbers). The grain comes before any column, for three reasons:

1. **Every column must be true at the grain.** At "one order item", the item's price belongs; the order's total payment does not, because it is a fact about the whole order. The grain tells you which columns may come in.
2. **It decides what can be asked.** A table at "one order" cannot say which products sold; a table at "one item" can. Once reports are built, changing the grain means rebuilding everything on top.
3. **It decides how numbers may be added up.** Two people who agree on the grain get the same total from the same table. Noor's two numbers came from two queries that silently used two grains.

The finest grain the source data has is the **atomic grain**: for sales, the single item of an order. Choose it when you can. From fine rows you can always add up to coarse ones (items to orders, orders to days); from coarse rows you can never get the fine ones back, as you can count coins into a total but cannot get the coins back from the total.

### 2. Four candidate grains of the shop, measured

Four ways to give the shop's sales one row each, counted by part 1 of the lab:

| Grain: one row is... | Rows | Answers well | Cannot answer |
|---|---|---|---|
| **one order** | 99,441 (98,666 of them have items) | how many orders, delivery time and review per order, orders per customer | revenue by product, category or seller without splitting the order: 727 orders mix categories, 1,278 orders have several sellers |
| **one order item** | 112,650 | revenue by product, category, seller, state, day; orders with `count(DISTINCT order_id)` | how the order was paid: 2,246 orders were paid in more than one way (for example card and voucher); and the 775 orders with no item at all (603 `unavailable`, 164 `canceled`, ...) are not in it |
| **one payment** | 103,886 | payment type, number of installments (monthly parts), money received | anything about products: a payment belongs to an order, not to an item |
| **one day of sales per product** | 94,591 | daily sales and revenue per product or category | the number of orders (an order with two products is on two rows), anything per customer or seller, the time of day, the size of a basket |

Three things to notice in the numbers:

- **Each grain is a different business process.** Items are "selling", payments are "paying". 2,246 orders mix payment types, so a payment does not fit on an item row, and an item does not fit on a payment row. Two processes, two tables.
- **A summary saves less than you think.** "One day per product" has 94,591 rows, only 16% fewer than the 112,650 items: most products of the shop sell at most once on any day, so there is almost nothing to add up. "One day per category" shrinks much more, to 18,990 rows (83% fewer), and "one day" to 634. A summary table pays off when many rows fall together, and it always loses questions.
- **The atomic grain answers the most.** "One order item" answers every question of the summary below it, and most order questions too (`count(DISTINCT order_id)` counts orders). This is the grain the plan chose for the shop's central table, and the one that 'A star schema for the shop' builds. The orders without items and the payments need tables of their own; 'Kinds of fact table' builds them.

### 3. Two grains in one table: counted twice

The classic accident does not need a join in the report at all. Part 3 of the lab builds a "convenient" table: one row per order item, with two numbers of the **whole order** copied onto each item row, what the order paid (`order_paid`) and its review score (`order_review`). One real order, as the table holds it:

| order_id | item | price | freight_value | order_paid | order_review |
|---|---|---|---|---|---|
| 0008288a... | 1 | 49.90 | 13.37 | 126.54 | 5.00 |
| 0008288a... | 2 | 49.90 | 13.37 | 126.54 | 5.00 |

The order paid 126.54 once. Every row looks right on its own. Now somebody adds up the column:

| Question asked of the mixed table | What it gives | The truth (one row per order) |
|---|---|---|
| What did the orders pay? `sum(order_paid)` | **20,308,134.71** | **15,846,280.17** |
| How many orders? `count(*)` | 112,647 | 98,665 |
| Average review of an order? `avg(order_review)` | 4.0332 | 4.1051 |
| What did the items cost? `sum(price)` | 13,591,508.73 | 13,591,508.73 (right: price is at the item grain; it is 134.97 less than the shop's 13,591,643.70 because the one order with items but no payment is not in the mixed table) |

That is Noor's 20.3 million against 15.8 million, and the same 20,308,134.71 that 'Joins and their traps' found after joining payments to items. There the fan-out happened in the report; here it happened once, when the table was built, and **every** later user inherits it, even with a perfectly simple query. The review is wrong too, more quietly: an order with five items now counts five times in the average, and orders with several items get lower reviews, so the average drops from 4.11 to 4.03.

**Mixed grains also hide in other shapes:** a spreadsheet with item rows and a "TOTAL" row under each day (adding up the column counts each day twice), or monthly rows next to daily rows in one table. The rule is the same: **one table, one grain**.

Two cures:

1. **Keep each number at its own grain.** What an order paid lives in a table with one row per order (or per payment); the item table keeps only item numbers. A report that needs both adds each up at its own grain first and joins the results on `order_id`, as 'Joins and their traps' showed.
2. **Allocate.** If the number must live at the item grain (for example "revenue by category, as paid"), split it between the items by a written rule. **Allocation** means dividing an order-level number between the order's rows so that the shares add up to the original. The lab splits each payment in proportion to each item's price plus delivery:

   ```
   share of item = order paid × (item price + item delivery) ÷ (sum of price + delivery over the order's items)
   ```

   Read it as "each item gets the part of the payment that its own cost is of the order's cost". Worked on order `0008288a...`: both items cost 49.90 + 13.37 = 63.27 of the order's 126.54, so each gets 126.54 × 63.27 ÷ 126.54 = 63.27, and the two shares add up to 126.54 again. Over the shop the exact shares add up to **15,846,280.17**, the truth. One trap: rounding every share to the cent first gives **15,846,281.23**, 1.06 reais too much, because many small roundings do not cancel out. The fix is to round, then give each order's leftover cents to one of its items, so that every order adds up exactly. (The shop already stores delivery this way: `freight_value` sits on every item row, so it adds up at the item grain.)

### 4. Facts and dimensions

Once the grain is fixed, the columns of an analytical model sort into two kinds of table.

A **fact table** holds one row per event at the declared grain: one item sold, one payment made. Its columns are **measures** (the numbers measured in the event, such as `price` and `freight_value`) and links to the things involved. It is long and narrow: many rows (112,650 items, and it grows with every sale), few columns. A **fact** is one such measured event, or loosely one measure in it.

A **dimension table** holds one row per thing that takes part in events: one product, one customer, one seller, one day. Its columns are **attributes**: descriptions used to filter, group and label, such as the product's category or the customer's state. It is short and wide: few rows (32,951 products, 3,095 sellers) and many descriptive columns. A dimension changes slowly and is read by every report.

A sentence helps: *on 24 November 2017 (when), a customer in São Paulo (who, where) bought a lamp (what) from one of the sellers (who sold it) for 49.90 plus 13.37 delivery (how much)*. The "how much" is the fact; the when, who, where and what are dimensions. Kimball's book calls the dimensions the "who, what, where, when, why and how" of a fact.

Sorting the shop's columns:

| Column | Kind | Why |
|---|---|---|
| `price`, `freight_value`, `payment_value` | measure (fact) | measured in each event, different every time, you compute with them |
| `product_category_name`, `product_weight_g` | dimension attribute (product) | describe the product, the same in every sale of it; the weight is a number, but you filter by it ("heavy parcels"), you do not add it up per sale |
| `customer_state`, `customer_city` | dimension attribute (customer) | describe who bought |
| `seller_id`, `seller_state` | dimension (seller) | who sold |
| `order_purchase_timestamp` | dimension (date, and time of day) | when; it points to a row of the date dimension (part 6) |
| `order_status` | attribute of the order | a description, used to filter ("delivered only") |
| `review_score` | a number, but a non-additive one (part 5), or an attribute to filter by ("bad reviews") | 1 to 5 stars: averaged, never added |

The trap in the table: **a number is not automatically a measure.** Ask "is this measured anew in every event, or is it a property of a thing that stays the same across many events?" The weight of a product is the same in every sale of it: an attribute. The price is set in each sale: 5,900 of the 32,951 products were sold at more than one price (part 4 of the lab). A measure.

### 5. Additive, semi-additive and non-additive measures

Not every measure may be added up. There are three kinds:

**Additive:** the sum makes sense across every dimension, in any combination. `price` is additive: the item prices of the 27 states add up to **13,591,643.70**, the shop's total; by day, by product, by seller, the same total comes back. Money amounts and counts of events are additive. They are the easy, common case.

**Semi-additive:** the sum makes sense across some dimensions, but not across time. These are **levels** (also called balances or snapshots of a state): a bank balance, the units in stock, the number of people in a building. Think of a bathtub: you can read the water level at any moment, but adding up Monday's level and Tuesday's level gives no amount of water that ever existed.

The shop has a real one: **orders on their way at midnight** (bought before midnight, delivered after it, counting the 96,470 orders that were delivered in the end). Part 4 of the lab reads it for every day of March 2018:

| March 2018 | Orders on their way |
|---|---|
| On 1 March | 3,692 |
| On 31 March | 3,852 |
| Average of the 31 days | 3,928.5 |
| Sum of the 31 days | 121,785 |

The 121,785 means nothing: there were never 121,785 orders on the way. For a month you report the level at its end (3,852), or the average over its days (3,928.5), or the highest. Across a dimension other than time the level does add up: on 31 March, the 27 states' levels add up to 3,852 (São Paulo 1,003, Rio de Janeiro 739, ...). A made-up stock example, because the shop's data has no warehouse:

| Day | mug | lamp | All products |
|---|---|---|---|
| 1 March | 10 | 4 | 14 |
| 2 March | 7 | 4 | 11 |
| 3 March | 3 | 6 | 9 |

Across products, add (10 + 4 = 14 on 1 March). Across days, take the last level (9) or the average ((14 + 11 + 9) ÷ 3 = 11.33), never the sum (34).

**Non-additive:** the sum never makes sense, in any direction: **ratios** (a share, a rate), **averages**, **percentiles** such as the median (the middle value after sorting), and **distinct counts** (how many *different* things). Worse, they cannot be averaged from groups either. Three examples from the shop:

| Question | Wrong: combine the groups' values | Right: compute from the parts |
|---|---|---|
| Average item price, from the 74 categories' averages (73 names and the group of products with no category) | average of the averages: **146.32** | sum of prices ÷ number of items: **120.65** |
| Average order value (what an order paid, on average) of 2017, from the 12 months' averages | average of the months: **162.56** | sum paid ÷ orders: **160.74** |
| Sellers who sold in 2017, from the 12 months' counts | sum of the monthly counts: **7,428** | count the different sellers of the year: **1,784** |

Why the averages go wrong: the average of averages gives every group the same weight, whatever its size. The category `computers` has 203 items at 1,098.34 on average; `bed_bath_table` has 11,115 items at 93.30. In the average of averages, the 203 computers count as much as the 11,115 towels and sheets, and pull the result up. The months go the same way: January 2017 had 800 orders at 173.11, November 7,544 at 158.39. The right average of all rows is a weighted average:

```
average of all rows = (a1 × n1 + a2 × n2 + ...) ÷ (n1 + n2 + ...)
```

Read it as "turn every group's average back into its sum (its average a times its number of rows n), add up the sums, and divide by all the rows". Worked on three categories, `computers`, `bed_bath_table` and `home_comfort_2` (30 items at 25.34): (1,098.34 × 203 + 93.30 × 11,115 + 25.34 × 30) ÷ (203 + 11,115 + 30) = 1,260,752.72 ÷ 11,348 = **111.10**. The plain average of the three averages would be (1,098.34 + 93.30 + 25.34) ÷ 3 = **405.66**, almost four times too high. It is the "ratio of sums" of 'Funnels and pivots' again.

Why the distinct count goes wrong: the same seller sells in many months and is counted once per month, so the monthly counts add up to 7,428 for 1,784 sellers, about 4.2 counts per seller. (The same holds for MAU and DAU in 'Product metrics: active users, retention, churn'.)

**The rule for a table built for analysts: store the additive parts, compute the non-additive number at the end.** Do not store "average price"; store the sum of prices and the number of items, and divide in the report, after adding up. Do not store a ratio; store its top and its bottom. A distinct count cannot be split into additive parts: keep the atomic rows (the seller id on every item) and count again at the level you need, or use an approximate method built for it, such as HyperLogLog (a small summary of a set of ids that can be merged, and estimates the count with a small, known error; large warehouses offer it).

### 6. The date dimension: a calendar table

A **date dimension** is a dimension table with **one row per calendar day**, made once, with columns that describe the day. Part 5 of the lab builds a small one for 1 September 2016 to 31 December 2018: **852 days**, 244 of them weekend days, 23 public holidays and 7 days of shop events. Its columns: the date itself (the key that names the row), year, quarter, month and month name, the ISO year and ISO week, the weekday number and name, `is_weekend`, `holiday` and `shop_event`. Each fact row points to its day, and every report reads the day's description from there.

Why not compute all this from the date with functions in every query? Five reasons:

1. **Some things no function knows.** Holidays: Good Friday moves with Easter (14 April 2017, 30 March 2018; in Brazil it is a holiday of the cities, kept in most of them), and each country, state and city has its own. The company's own calendar: its fiscal year, its sales seasons, Black Friday (24 November 2017), Carnival (not an official national holiday in Brazil, but most of the country stops). These are written once, by hand or from a source, into the calendar, and then every query can use them. On the shop's data, with every day from 1 January 2017 to 31 August 2018:

   | Kind of day | Days | Orders per day | Revenue per day |
   |---|---|---|---|
   | Black Friday | 1 | 1,166.0 | 152,653.74 |
   | ordinary weekday | 419 | 173.4 | 24,012.62 |
   | weekend | 171 | 131.4 | 17,908.65 |
   | Carnival | 4 | 133.8 | 16,003.49 |
   | public holiday | 13 | 116.8 | 15,490.56 |

   Black Friday 2017 sold 6.7 times the orders of an ordinary weekday; a holiday sold a third less. Without a `holiday` column, a holiday that falls on a Thursday looks like a bad Thursday, and someone opens an investigation.
2. **One definition for everyone.** Date functions have traps, and different people fall into different ones. The lab asks PostgreSQL about three days:

   | Day | `extract(year)` | `extract(week)` | `extract(isoyear)` | `extract(dow)` | `extract(isodow)` | `to_char(d, 'Day')` |
   |---|---|---|---|---|---|---|
   | 2017-01-01 | 2017 | 52 | 2016 | 0 | 7 | `Sunday   ` |
   | 2018-12-30 | 2018 | 52 | 2018 | 0 | 7 | `Sunday   ` |
   | 2018-12-31 | 2018 | 1 | 2019 | 1 | 1 | `Monday   ` |

   `extract(week)` gives the **ISO week** (from the standard ISO 8601: weeks run Monday to Sunday, and week 1 is the week with the year's first Thursday). So 31 December 2018 is in week 1, of 2019, and a report that groups by `extract(year)` and `extract(week)` puts it into "week 1 of 2018", next to the first days of January 2018, eleven and a half months away. `dow` counts Sunday as 0, `isodow` as 7; and `to_char` pads the day's name with spaces to nine letters, so `= 'Sunday'` never matches. A calendar table answers each question once, in a column with a clear name (`iso_year`, `iso_week`, `weekday_number` from 1 for Monday), and everybody uses the same answer.
3. **Every day exists.** The calendar has a row for every day, also the days with no sale, so it is the **date spine** of 'Time, dates and missing days', kept as a table: a LEFT JOIN from it gives 0 for an empty day, and "revenue per day" divides by the days, not by the days that happened to have sales.
4. **The same in every tool.** Date functions differ between databases and reporting tools (PostgreSQL's `extract(isodow ...)` is written differently elsewhere); a column is a column everywhere.
5. **Simpler queries.** `WHERE holiday IS NOT NULL` or `GROUP BY iso_year, iso_week` instead of an expression repeated in every report. The table is tiny (852 rows; a century is about 36,500), so it costs nothing to keep.

The grain of the date dimension is one day. The time of day (10:56) stays in the fact row, or goes into a small dimension of its own with one row per minute or hour; mixing it into the date dimension would make it 1,440 times bigger. How the fact table points to the date (the date itself, or a number made up for it) is decided in 'Keys'.

### Key terms

| Term | Meaning |
|---|---|
| **Grain** | What one row of a table stands for, said in business words, such as "one item of one order, as sold"; the first decision in designing a table |
| **Atomic grain** | The finest grain the source data has, such as one order item; finer rows can always be added up to coarser ones, never the other way |
| **Business process** | The activity that creates the data a fact table records, such as selling items or receiving payments; each one gets its own fact table |
| **Mixed grain** | Rows of two different grains in one table, or numbers of a coarser grain copied onto finer rows; it makes sums count things twice |
| **Allocation** | Splitting a number of a coarser grain (what an order paid) between the finer rows (its items) by a written rule, so that the shares add up to the original |
| **Fact table** | A table with one row per event at the declared grain, holding measures and links to dimensions; long and narrow |
| **Dimension table** | A table with one row per thing that takes part in events (product, customer, seller, day), holding descriptive attributes; short and wide |
| **Measure** | A number measured in each event, such as price; also called a fact |
| **Attribute** | A descriptive column of a dimension, used to filter, group and label, such as the product's category |
| **Additive measure** | A measure whose sum makes sense across every dimension, such as price |
| **Semi-additive measure** | A measure whose sum makes sense across some dimensions but not over time: a level or balance, such as units in stock or orders on their way |
| **Non-additive measure** | A measure that must never be added up or averaged from groups: averages, ratios, percentiles and distinct counts |
| **Weighted average** | An average of group averages in which each group counts as much as its number of rows: (a1 × n1 + a2 × n2 + ...) ÷ (n1 + n2 + ...) |
| **Date dimension (calendar table)** | A dimension table with one row per calendar day and columns that describe it: weekday, ISO week, month, holidays, company events |
| **ISO week** | The week numbering of ISO 8601: Monday to Sunday, week 1 holds the year's first Thursday, so a few days belong to the week of the next or previous year |

### Common mistakes

- Designing columns before the grain is written down in one sentence.
- Choosing a summary grain ("one day per product") to save space: on the shop it saved 16% of the rows and lost the order count, the customer and the time of day.
- Copying an order-level number (payment, order total, shipping fee, review) onto every item row. `sum()` then counts it once per item: 20,308,134.71 instead of 15,846,280.17.
- Fixing a double count with `sum(DISTINCT ...)`: different orders pay the same amounts.
- Allocating with shares rounded to the cent and not handing out the leftover cents: the shares then no longer add up to the order (1.06 reais off on the shop).
- Treating every number as a measure: a product's weight, a zip code or a year are attributes.
- Adding up a level over time: the orders on their way in March "add up" to 121,785.
- Storing averages or ratios in a summary table and averaging them again later: 146.32 instead of 120.65.
- Adding up distinct counts of months to get a year: 7,428 sellers instead of 1,784.
- Grouping by `extract(year)` with `extract(week)`: 31 December 2018 lands in "week 1 of 2018".
- Comparing `to_char(day, 'Day') = 'Sunday'`: the name is padded with spaces.
- Writing the list of holidays into one query instead of into the calendar table, so the next report forgets it.

### Read more

- Kimball Group, [*Grain*](https://www.kimballgroup.com/data-warehouse-business-intelligence-resources/kimball-techniques/dimensional-modeling-techniques/grain/) and [*Four-Step Dimensional Design Process*](https://www.kimballgroup.com/data-warehouse-business-intelligence-resources/kimball-techniques/dimensional-modeling-techniques/four-4-step-design-process/): the grain and the four steps, short.
- Kimball Group, [*Additive, Semi-Additive, and Non-Additive Facts*](https://www.kimballgroup.com/data-warehouse-business-intelligence-resources/kimball-techniques/dimensional-modeling-techniques/additive-semi-additive-non-additive-fact/) and [*Calendar Date Dimensions*](https://www.kimballgroup.com/data-warehouse-business-intelligence-resources/kimball-techniques/dimensional-modeling-techniques/calendar-date-dimension/).
- PostgreSQL docs, [*Date/Time Functions and Operators*](https://www.postgresql.org/docs/current/functions-datetime.html): `extract` with `week`, `isoyear`, `dow` and `isodow`.
- Wikipedia, [*ISO week date*](https://en.wikipedia.org/wiki/ISO_week_date) and [*Public holidays in Brazil*](https://en.wikipedia.org/wiki/Public_holidays_in_Brazil).
- The book of this phase: Ralph Kimball and Margy Ross, *The Data Warehouse Toolkit: The Definitive Guide to Dimensional Modeling*, third edition, Wiley, 2013. Chapter 1 explains facts and dimensions; chapter 3 designs a retail sales model in the four steps, at the grain of one item on a receipt.

## Practice

Everything runs in one **terminal** (the text window where you type commands), in the project folder: `cd ~/orbit`. You need the shop's database running (`docker compose -f infra/docker-compose.yml ps` says `healthy`); no graphics card and no internet.

This is a **Scratch** iteration that opens something up instead of building a library, so it adds nothing to `src/scratch/` (the project's library of ideas built by hand). The script that measures the shop is in [`labs/128-grain-facts-and-dimensions/`](../../labs/128-grain-facts-and-dimensions/), with our numbers in [`results.md`](../../labs/128-grain-facts-and-dimensions/results.md); your task is in [`gym/128-grain-facts-and-dimensions/`](../../gym/128-grain-facts-and-dimensions/) (the folder of tasks to solve). Nothing on this page changes the database: the lab's tables are **temporary** (only its own connection sees them, and PostgreSQL deletes them when it ends), so there is nothing to undo.

### 1. Measure the grains (2 min)

[`measure.py`](../../labs/128-grain-facts-and-dimensions/measure.py) runs every query of the theory and prints the results as Markdown tables (tables written as text with `|` between the cells). It only reads, and took 3.5 seconds on our server (median of three runs, in `results.md`):

```bash
uv run python labs/128-grain-facts-and-dimensions/measure.py
```

It prints five parts, each with a title `=== N. ... ===`. Read parts 1 and 2 with theory part 2 next to you: the rows of each grain (99,441 orders, 112,650 items, 103,886 payments, 94,591 days of sales per product), then the 775 orders that have no item, and the orders that mix categories (727), sellers (1,278) and payment types (2,246). Your numbers must be exactly these: they are counts, not timings.

Then open the script and look at `MAKE_MIXED`: the `CREATE TEMPORARY TABLE items_mixed AS ...` that copies `order_paid` and `order_review` onto every item row. Every line of it looks innocent. That is the point.

### 2. Read the double count and the measures (2 min)

In the same output:

- **Part 3:** order `0008288a...` with its 126.54 on both rows; then `sum_order_paid_wrong` 20,308,134.71 against `sum_paid_right` 15,846,280.17; `avg_review_wrong` 4.0332 against 4.1051; and the allocation: exact shares 15,846,280.17, shares rounded to cents 15,846,281.23.
- **Part 4:** the states adding up to the shop's 13,591,643.70 (additive); March 2018's orders on their way, with the useless sum 121,785 (semi-additive); and the three non-additive pairs: 146.32 against 120.65, 162.56 against 160.74, 7,428 against 1,784.
- **Part 5:** the calendar table (852 days), the kinds of day with Black Friday at the top, the weekdays (Monday sells most, Saturday least), and the three traps of date functions.

### 3. One trap by hand, in psql (2 min)

Open **psql** (PostgreSQL's tool for typing SQL) inside the container, and type the average of averages yourself:

```bash
docker exec -it orbit-postgres psql -U orbit -d orbit
```

```sql
WITH c AS (                                   -- one row per category: its average, sum and count
    SELECT p.product_category_name, avg(i.price) AS avg_price,
           sum(i.price) AS sum_price, count(*) AS items
    FROM order_items i JOIN products p USING (product_id)
    GROUP BY 1
)
SELECT round(avg(avg_price), 2)              AS average_of_averages,   -- wrong: 146.32
       round(sum(sum_price) / sum(items), 2) AS sum_over_count,        -- right: 120.65
       (SELECT round(avg(price), 2) FROM order_items) AS from_all_rows -- the check: 120.65
FROM c;
```

The third column computes the average straight from the 112,650 rows: it agrees with the sum over the count, not with the average of averages. That is the rule of theory part 5: keep the sum and the count, divide at the end. Leave psql with `\q`.

### 4. Write the key lines yourself (4 min)

Open [`gym/128-grain-facts-and-dimensions/task.py`](../../gym/128-grain-facts-and-dimensions/task.py). Its top explains every word. Six gaps, marked `# YOUR CODE`, all on small made-up lists written in the file (no database needed):

1. **`KINDS`**: give each of twelve columns its kind: `DIMENSION`, `ADDITIVE`, `SEMI_ADDITIVE` or `NON_ADDITIVE`.
2. **`total_paid()`**: rows at the grain "one order item" carry what the whole order paid; add up the payments, each order once. The made-up rows give 211.84, not the 458.38 of adding up every row.
3. **`roll_up_average()`**: from `(average, count)` pairs, the average of all rows: (25.0 × 3 + 100.0 × 1) ÷ 4 = 43.75, not 62.5.
4. **`stock_at_end()`**: the stock of all products on the last day of the made-up stock (9 units), not the sum of the days (34).
5. **`average_stock()`**: the average stock per day, dividing by the 3 days, not by the 6 rows (11.33).
6. **`date_row()`**: one row of a date dimension; `day.isocalendar()` gives the ISO year, ISO week and weekday.

Run the tests (**pytest** is the tool that runs tests and reports which ones fail):

```bash
uv run pytest gym/128-grain-facts-and-dimensions
```

Before you write anything, all 11 tests fail. Some compare your functions with pandas (a library for tables in Python): `total_paid()` on 300 random orders, `roll_up_average()` against the average of 1,000 random prices, and `date_row()` against pandas' ISO calendar for all 852 days of the lab's calendar. When you see `11 passed`, run the file itself:

```bash
uv run python gym/128-grain-facts-and-dimensions/task.py
```

It prints your kinds, 211.84 paid, 43.75 against 62.50, the stock per day with 9 at the end and 11.33 on average, and the calendar rows of Black Friday 2017 (ISO week 47, weekday 5) and of 31 December 2018 (ISO week 1 of 2019). Then compare your lines with [Answers: practice](#answers-practice).

### What you built

- A measurement of the shop's candidate grains, of the double count in a mixed-grain table, of the three kinds of measure and of a calendar table, with every number reproducible: [`labs/128-grain-facts-and-dimensions/measure.py`](../../labs/128-grain-facts-and-dimensions/measure.py), numbers in [`results.md`](../../labs/128-grain-facts-and-dimensions/results.md)
- The key lines written by hand: sorting columns, a total at the right grain, a correct roll-up of an average, a level over time, one row of a date dimension: [`gym/128-grain-facts-and-dimensions/task.py`](../../gym/128-grain-facts-and-dimensions/task.py)
- The decision for the shop's central table: **one row per order item**, with only item-level measures (`price`, `freight_value`); payments and order-level numbers in tables of their own

**For the assistant:** this page changes no product code and nothing in the database. When 'A star schema for the shop' builds the model, its central table has the grain "one order item" and holds only additive item-level measures; what an order paid and its review do not go onto item rows (or only as allocated shares that add up per order). Its date dimension should carry at least the columns of the lab's `date_dim` (ISO year and week, weekday number from 1 for Monday, `is_weekend`, holidays, shop events); the list of Brazilian public holidays for 2016 to 2018 (the eight national ones and Good Friday) is in `HOLIDAYS` in the lab's `measure.py`.

## Quiz after

These questions are about what you built and saw. Write your answer on the **Your answer** line under each question. Answer all 10 first, and only then check them in [Answers: quiz after](#answers-quiz-after) at the end of this page.

Reminder: the **grain** is what one row of a table stands for; a **fact table** holds one row per event with its numbers (**measures**); a **dimension table** holds one row per thing (product, customer, day) with its descriptions; a measure is **additive** (adds up across everything), **semi-additive** (across some dimensions, not over time) or **non-additive** (never adds up).

**1.** Why is the grain decided before any column of an analytical table?

- A. Because the database needs it to build the primary key's index
- B. Because the grain decides how fast the table can be loaded
- C. Because every column must be true at the grain, it decides which questions the table can answer, and it decides how numbers may be added up; changing it later means rebuilding everything on top
- D. Because the dimensions are chosen first, and the grain follows from them

**Your answer:**

**2.** "One day of sales per product" has 94,591 rows; the items it summarizes are 112,650. Why does the summary save only 16%?

- A. Most products sell at most once on any day, so almost no rows fall together
- B. The summary keeps the orders without items, which the item table drops
- C. PostgreSQL stores a summary row in more space than an item row
- D. The days with no sales are added to the summary as rows of 0

**Your answer:**

**3.** In the lab's table with one row per item and the order's payment on every row, `sum(order_paid)` gave 20,308,134.71; the orders paid 15,846,280.17. What happened?

- A. The table lost the orders paid in several ways
- B. The order-level payment stands on every item row of its order, so `sum()` adds it once per item: a mixed grain, with no join in the query
- C. The payments include the delivery cost twice
- D. The prices were rounded to the cent before they were added up

**Your answer:**

**4.** In the same table, `avg(order_review)` gave 4.0332; one row per order gives 4.1051. Why is the mixed-table average lower?

- A. The mixed table rounds the scores down
- B. An order counts once per item, so orders with several items weigh more, and those orders have lower reviews
- C. Orders without a review count as 0 in the mixed table
- D. The mixed table only holds orders that were delivered late

**Your answer:**

**5.** `product_weight_g` is a number. In a model of the shop's sales, what is it?

- A. An additive measure: add up the weights of all items
- B. A semi-additive measure, like a stock level
- C. A dimension attribute of the product: the same in every sale of it, used to filter and group ("heavy parcels"), not measured anew in each sale
- D. A non-additive measure, like an average

**Your answer:**

**6.** The orders on their way at midnight, read for each day of March 2018, add up to 121,785. What should a monthly report show?

- A. 121,785: the sum of the month's days
- B. The level at the end of the month (3,852 on 31 March), or the average over its days (3,928.5); a level must not be added up over time
- C. 121,785 ÷ 27 states
- D. Nothing: a level cannot be reported per month

**Your answer:**

**7.** From the 74 categories' average prices, the average of averages is 146.32. What is the right average item price, and how do you get it from a summary table?

- A. 120.65: store each category's sum of prices and number of items, add up both, and divide at the end
- B. 146.32: every category should count the same
- C. The median of the 74 averages
- D. It cannot be computed from a summary table at all

**Your answer:**

**8.** The 12 months of 2017 had 7,428 "active sellers" added up, but only 1,784 different sellers sold that year. Why?

- A. 5,644 sellers were deleted during the year
- B. The months overlap by one day
- C. The monthly counts include sellers of 2016
- D. The same seller sells in many months and is counted once per month: a distinct count is non-additive, so the year must be counted again from the rows

**Your answer:**

**9.** For 31 December 2018, `extract(year ...)` gives 2018 and `extract(week ...)` gives 1. What does a calendar table do about it?

- A. Nothing: a calendar table uses the same function, so it has the same problem
- B. It deletes the last days of December so that weeks are whole
- C. It moves the day into January
- D. It stores the answer once, in clearly named columns (`iso_year` 2019, `iso_week` 1), so every report groups the day into the same week, the right one

**Your answer:**

**10.** Allocating each order's payment to its items in proportion to price plus delivery, the exact shares add up to 15,846,280.17, but shares rounded to the cent add up to 15,846,281.23. What is the fix?

- A. Round each share, then give each order's leftover cents to one of its items, so that every order's shares add up to what it paid
- B. Keep the shares with all their digits in the reports, so that users see the fractions of cents
- C. Round the total instead, and accept that the items do not add up
- D. Allocate equally between items instead: equal shares never need rounding

**Your answer:**

**Done?** Check yourself in [Answers: quiz after](#answers-quiz-after).

## Interview questions

After this iteration you can answer these. Pick two, say your answer out loud in under 2 minutes, then compare with the [model answers](#answers-interview-questions) at the end of this page.

A few words appear in almost every question:

- **Grain:** what one row of a table stands for.
- **Fact table / dimension table:** a table of events with their numbers / a table of things (products, customers, days) with their descriptions.
- **Measure:** a number in a fact table; **additive** if it may be added up across everything.

### Data engineering

**1. What is the grain of a fact table, and why do you decide it first?**

*Think of the supermarket's receipt lines, receipt totals and end-of-day sheet, of what each can answer, and of what happens when two of them share a table.*

**2. What is the difference between a fact and a dimension? Which measures are additive?**

*Think of the sentence "when, who, where, what, how much", of a number that is really an attribute, and of the three kinds of measure with one example each.*

**3. Why do warehouses have a date dimension instead of using date functions?**

*Think of holidays and Black Friday, of 31 December 2018 in week 1, of the days with no sales, and of how small the table is.*

**4. A dashboard built on a wide table shows revenue 28% higher than finance's number. How do you find the cause?**

*Think of the grain of the wide table and of the grain of each number in it, of `count(*)` against `count(DISTINCT order_id)`, and of reconciling with one row per order.*

**5. A summary table stores the average order value and the number of distinct customers per month. The business wants the year. What do you do?**

*Think of which of the two can be fixed with the parts you have, and which needs the atomic rows again.*

**6. How would you report a bank's account balances by month and by branch?**

*Think of which direction a balance adds up in, and which it does not.*

### From the question banks

The folder [questions/](../../questions/) holds three lists of interview questions, with an estimate of how often each one is asked: **AI** (AI engineering), **DE** (data engineering) and **ML** (machine learning engineering). The number is the question's number in its list. This iteration prepares you for the questions below. Ask yourself each one. The last column says where on this page the answer is.

| Bank | Question | Where the answer is |
|---|---|---|
| DE 72 | What is the grain of a fact table, and why do you declare it first? | [Interview question 1](#answers-interview-questions), [Theory, parts 1 to 3](#1-what-does-one-row-mean-decide-it-first), [Practice, steps 1 and 2](#1-measure-the-grains-2-min) |
| DE 74 | What is the difference between a fact and a dimension? What are additive measures? | [Interview questions 2, 5 and 6](#answers-interview-questions), [Theory, parts 4 and 5](#4-facts-and-dimensions) |
| DE 89 | Why have a date dimension? | [Interview question 3](#answers-interview-questions), [Theory, part 6](#6-the-date-dimension-a-calendar-table) |

## Finish

1. Add a row for this iteration to the [progress table](../README.md#progress), with your two quiz scores and the date, for example:

```
| 128 | [Grain, facts and dimensions](phase-12-data-modeling/128-grain-facts-and-dimensions.md) | Scratch | 6/10 | 9/10 | 2027-05-03 |
```

2. Add what you measured to the [scoreboard](../../docs/scoreboard.md), with your own numbers from step 1 of the practice (put the next free number in the first column):

```
| N | 128 · Grain, facts and dimensions | What the orders paid, added up in a table at the grain "one order item" that carries each order's payment on every item row (112,647 rows) | 20,308,134.71 reais (+28%) | the same added up at one row per order (98,665 orders): 15,846,280.17 | `uv run python labs/128-grain-facts-and-dimensions/measure.py`, part 3 |
```

3. Update the counts in the README (how many iterations you have finished, how ready you are for each interview, how far the next milestone is):

```bash
uv run python scripts/build_roadmap.py
```

4. Save a snapshot of your work in git (the project's history) and upload it. Your filled-in `task.py` goes in too: it is your solution.

```bash
git status
git add -A
git commit -m "Iteration 128: Grain, facts and dimensions"
git push
```

## Answers

Open each part only after you have answered its questions.

### Answers: quiz before

**1. B.** Taught in 'Joins and their traps', theory part 5. `DISTINCT` inside `sum()` adds every different *amount* once. Different orders pay the same amounts: 324 payments are exactly 50.00, and all but one vanish. The result, 7,700,442.27, is less than half of 16,008,872.12. This page meets the same temptation in a mixed-grain table, and the same cure: go to the grain of the number first.
*Why not the others:* A: it removes equal amounts, not the copies of one payment; two different payments of 50.00 are not copies. C: `sum(DISTINCT x)` is valid SQL. D: `DISTINCT` is applied, and that is exactly the problem.

**2. A.** Taught in 'Joins and their traps', theory part 5. After `GROUP BY order_id` on each side, `order_id` is unique in both results, so the join pairs one row with one row and nothing can repeat. This page calls it "keep each number at its own grain, add it up there, then join".
*Why not the others:* B: an order with 2 items and 2 payments gives 4 rows, and both sums grow. C: a CROSS JOIN pairs every payment with every item of the shop, far worse. D: a LEFT JOIN keeps rows without partners; it fans out exactly like the inner join.

**3. D.** Taught in 'Keys and normal forms', theory part 9. A denormalized copy is fine for reading if it is never the source: build it from the clean tables, rebuild it rather than edit it, and test it. The tables built in this phase are such copies, made for questions.
*Why not the others:* A: edits in a copy make it disagree with the source. B: wide tables are normal in analytics (OLAP, reading much and changing little). C: then the city has no clean home, and the copies on many rows will disagree after the first move.

**4. B.** Taught in 'Funnels and pivots', theory part 6. 58 of the 100 pupils passed: 58%. The 70% gives the class of 20 the same weight as the class of 80. It is a weighted average: 0.90 × 20/100 + 0.50 × 80/100 = 0.18 + 0.40 = 0.58. This page uses the same rule for the average price of the categories.
*Why not the others:* A: that is the average of the rates, wrong when the groups differ in size. C: the small class passed too. D: the counts are given, so the ratio of sums can be computed.

**5. C.** Taught in 'Product metrics: active users, retention, churn', theory part 2. A visitor who came on 10 days is in 10 daily counts and once in MAU, like a gym's daily visitor counts against its members. This page calls such counts non-additive and finds the same thing for sellers: 7,428 monthly counts for 1,784 sellers.
*Why not the others:* A: both counts use the same visitors. B: MAU counts every active visitor, not only buyers. D: MAU covers the whole month.

**6. C.** Taught in 'Time, dates and missing days', theory part 1. `GROUP BY` only makes rows for days that have data; the spine, made with `generate_series`, has all 774 days, and `COALESCE(count, 0)` turns the 140 missing ones into 0. This page keeps such a spine as a permanent table, the date dimension.
*Why not the others:* A: an index speeds up searches; it does not create missing days. B: that is not a spine. D: deleting empty days is what makes reports wrong: the average per day then divides by too few days.

**7. D.** Taught in 'Messy data in SQL', theory part 7. One very expensive item drags the average up and leaves the median alone; most items are cheap, so only 28.5% are above the average. This page shows a second way an average misleads: averaging averages of groups of different sizes.
*Why not the others:* A: both were computed on all 112,650 items. B: no price is NULL; the shop's `price` is `NOT NULL`. C: `numeric` is exact; it does not round averages up.

**8. A.** Taught in 'CTEs, subqueries and views', theory part 5. A materialized view stores the rows of its query: reading department sales took 0.29 ms against 332 ms through a plain view, but it showed the old revenue until the refresh. A summary table of an analytical model is the same trade: fast to read, as fresh as its last build.
*Why not the others:* B: that is a plain view. C: that is a temporary table, like the ones the lab of this page makes. D: that is a replica, another topic.

**9. A.** Taught in 'Idempotency: safe to run twice', theory part 5. Deleting the day's rows and inserting them again inside one transaction gives the same table after one run or ten, and a crash in the middle leaves the table as it was. The tables of this phase are built the same way, so that running the build twice gives the same tables.
*Why not the others:* B: every rerun doubles the day, and "later" rarely comes. C: a crash in the middle leaves half a day in. D: a time column does not stop the doubling; it only makes the copies easier to see.

**10. C.** Taught in 'Row store or column store?', theory part 2. PostgreSQL keeps whole rows in 8 kB pages and reads every page, every column; DuckDB on Parquet reads only the two columns the question needs, compressed: 1,061 MB against 32.3 MB. Fact tables are exactly that kind of question: a few measures over many rows.
*Why not the others:* A: the number is the bytes read for one query, not a cache effect. B: PostgreSQL reads each page once; the pages hold whole rows. D: both held the same month of rides.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress).

Now go back up and read the [theory](#theory).

### Answers: quiz after

**1. C.** The grain is the sentence every column must agree with ("one order item"): it lets the item's price in and keeps the order's payment out, it decides that the table can split revenue by product, and it decides how its numbers add up. Two people who agree on the grain get the same total; Noor's 20.3 and 15.8 million came from two grains.
*Why not the others:* A: an index is a detail of storage, decided long after. B: loading speed depends on size and method, not on the decision itself. D: Kimball's order is process, grain, dimensions, facts: the dimensions follow from the grain.

**2. A.** A summary row stands for all sales of one product on one day. Most of the shop's 32,951 products sell rarely, so on almost every day a product has one item or none: 112,650 items fall together into 94,591 rows. "One day per category" shrinks to 18,990, because many items of one category sell on the same day.
*Why not the others:* B: the summary is made from the items, so it cannot contain orders without items. C: storage size is not what the row count measures. D: the summary was made with `SELECT DISTINCT` on the sales; it has no rows for days without a sale.

**3. B.** Order `0008288a...` paid 126.54 once, and the table shows 126.54 on both of its item rows; `sum()` adds 253.08. Over the shop that makes 20,308,134.71 against 15,846,280.17. The query is a plain `sum` over one table: the fan-out happened when the table was built.
*Why not the others:* A: no order was lost; the problem is orders counted several times. C: `order_paid` is the payment, added up once per order before it was copied. D: rounding moves cents, not 4.5 million reais.

**4. B.** `avg()` over the mixed table gives every row the same weight, and an order has one row per item. Orders with several items have lower reviews on the shop, so weighting them more pulls the average from 4.1051 down to 4.0332. Going to one row per order first gives each order one vote.
*Why not the others:* A: the scores are the same values; only their weights differ. C: `avg()` skips NULL; an order without a review is left out, not counted as 0. D: the table holds all items with a payment, late or not.

**5. C.** The weight belongs to the product and is the same in every sale of it, so it lives in the product dimension, where you filter by it ("parcels over 10 kg"). A number becomes a measure when it is measured anew in each event, like the price.
*Why not the others:* A: adding up weights per sale would add the same product's weight again and again; the shipped weight of an order is a different, derived number. B: it is not a level over time. D: it is not a ratio or an average; it is not a measure at all.

**6. B.** A level is semi-additive: it adds up across states (27 states, 3,852 on 31 March) but not over days. A month is reported by its closing level, its average or its peak, and the report says which.
*Why not the others:* A: no 121,785 orders were ever on their way; that sum counts the same order on every day it traveled. C: dividing a meaningless sum by 27 stays meaningless. D: a level is reported per month all the time: think of the balance on a bank statement.

**7. A.** The right average is the sum of all prices over the number of all items: 120.65, the same as `avg(price)` over the 112,650 rows. From a summary, keep the additive parts (sum and count per category), add them up, and divide at the end. The 146.32 lets 203 computers count as much as 11,115 bed and bath items.
*Why not the others:* B: equal weight per category answers another question ("the typical category"), not the average item price. C: a median of averages has the same weighting problem. D: with sums and counts stored, it can.

**8. D.** A seller who sold in all 12 months is in each monthly count once: 12 counts for 1 seller. Summed, 7,428 counts for 1,784 sellers, about 4.2 per seller. A distinct count is non-additive: count the different sellers of the year again from the item rows (or use an approximate method that can be merged, such as HyperLogLog).
*Why not the others:* A: nothing was deleted; the data is the same. B: `date_trunc('month', ...)` puts each order into exactly one month. C: the query keeps only orders of 2017.

**9. D.** 31 December 2018 is a Monday in ISO week 1 of 2019. Grouped by `extract(year)` and `extract(week)`, it lands in "week 1 of 2018". The calendar stores `iso_year` 2019 and `iso_week` 1 once, and reports group by those two columns, so they all agree, and they are right.
*Why not the others:* A: the calendar is filled once, with the right function (`isoyear`, not `year`), and checked; reports then do not repeat the choice. B and C: a calendar never changes or drops days; it describes each day correctly.

**10. A.** Rounding each share separately makes many small errors that do not cancel: 1.06 reais over the shop. Rounding and then giving the leftover cents of each order to one item (for example its most expensive) makes every order add up to the cent, so the item table reconciles with the order table.
*Why not the others:* B: money is stored and shown to the cent; fractions of cents do not exist on a bill. C: then the item rows no longer add up to their orders, which is the problem itself. D: equal shares need rounding too (126.55 ÷ 2), and they put the price of a cheap item onto an expensive one.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress) next to your quiz-before score.

Next: the [interview questions](#interview-questions).

### Answers: interview questions

Read these only after you have answered out loud. The words in **bold** are the proper technical terms: use them in a real interview. The plain explanation next to each one is for you, so you understand what you are saying.

#### 1. What is the grain of a fact table, and why do you decide it first?

- **Definition:** the **grain** is what one row of the fact table represents, stated in business terms: "one row per order line item, as sold". In Kimball's **four-step design process** it is step two, after choosing the **business process** and before choosing **dimensions** and **facts**.
- **Why first:** every dimension and every fact must be true at that grain. The grain decides which questions the table can answer (one row per order cannot split revenue by product), how measures may be aggregated, and what the table costs. Changing it later means rebuilding every report on top.
- **Prefer the atomic grain:** the most detailed level the source has. You can always roll up to orders or days; you cannot drill down from a summary. On the shop, a summary of one row per product per day saved only 16% of the rows (94,591 against 112,650) and lost the order count, the customer and the time of day.
- **One grain per table:** different processes get different tables. Payments are not items: 2,246 orders were paid in more than one way. Copying an order-level number onto item rows double-counts it: in our shop, what orders paid added up to 20,308,134.71 in such a table against 15,846,280.17 at one row per order. If an order-level number must live at item level, **allocate** it with a written rule so the shares add up.
- **In the interview, say the grain out loud** before drawing any table, and write it under the table's name.

#### 2. What is the difference between a fact and a dimension? Which measures are additive?

- **Fact table:** one row per business event at the declared grain (an order line, a payment, a click). It holds **measures** (numbers such as price, quantity, amount) and **foreign keys** to dimensions. Long and narrow, grows with the business.
- **Dimension table:** one row per entity that takes part in events (product, customer, seller, date), with descriptive **attributes** used to filter, group and label. Short and wide, changes slowly.
- **The test for a column:** is it measured anew in each event (fact) or a property of a thing that stays the same across events (dimension)? Numbers can be attributes: product weight, a zip code, a year.
- **Additive:** sums make sense across all dimensions: sales amount, quantity, delivery cost. Item prices summed by state give the shop's total of 13,591,643.70.
- **Semi-additive:** sums make sense across some dimensions but not time: account balances, inventory levels, open orders. Report by period-end value, average or max. Orders on their way at midnight in March 2018: 3,852 at month end, 3,928.5 on average, while the meaningless sum is 121,785.
- **Non-additive:** ratios, averages, percentages, percentiles, distinct counts. Never sum them or average them across groups. Store the additive components (numerator and denominator, sum and count) and compute the ratio after aggregating. Average item price: 146.32 as an average of category averages, 120.65 correctly.

#### 3. Why do warehouses have a date dimension instead of using date functions?

- **Attributes no function knows:** public holidays (Good Friday moves with Easter), the company's fiscal calendar and seasons, events such as Black Friday. On the shop, Black Friday 2017 had 1,166 orders against 173.4 on an ordinary weekday, and holidays 116.8. Without a holiday flag, a holiday Thursday looks like a bad Thursday.
- **Consistency:** one agreed answer for week numbering and weekday numbering. `extract(week)` of 31 December 2018 is ISO week 1 (of 2019), so `year + week` mislabels it; `dow` and `isodow` disagree on Sunday; `to_char` pads names. The calendar has `iso_year`, `iso_week` and `weekday_number` computed once.
- **Completeness:** one row per day, including days without sales, so it doubles as the **date spine** for LEFT JOINs and per-day averages.
- **Portability and simplicity:** the same column in every database and BI tool; readable filters (`WHERE is_holiday`) instead of repeated expressions; often a useful hook for row-level labels ("Q4 2017", "week 47").
- **Cheap:** about 365 rows a year; 852 rows for our shop's whole history.
- **The grain is one day;** the time of day goes in the fact or in a separate time-of-day dimension.

#### 4. A dashboard built on a wide table shows revenue 28% higher than finance's number. How do you find the cause?

- **Ask the grain of the wide table,** then the grain of each number in it. A table at "one order item" with an order-level column (order total, payment, shipping fee) repeats that value once per item, and `sum()` inflates it by the average number of items per order. On our shop, 20,308,134.71 against 15,846,280.17: +28%.
- **Check quickly:** `count(*)` against `count(DISTINCT order_id)` (112,647 against 98,665); for a suspect column, check whether it is constant within an order (`GROUP BY order_id HAVING count(DISTINCT col) = 1` for all orders).
- **Reconcile:** compute the number at its own grain (one row per order or per payment) and compare with finance. Also look for the opposite error: rows dropped by an inner join (775 orders with no items).
- **Fix the model, not the query:** move the order-level number to an order-grain table, or allocate it to items with a rule that adds up per order (and handles rounding). Write the grain into the table's documentation and add a data test that the allocated shares sum to the order total.

#### 5. A summary table stores the average order value and the number of distinct customers per month. The business wants the year. What do you do?

- **The average order value** cannot be averaged across months: the months have different numbers of orders (800 in January 2017, 7,544 in November). If the table also stores the number of orders per month, the year is the **weighted average**: Σ(average × orders) ÷ Σ orders, which equals total revenue ÷ total orders: 160.74 for 2017, against 162.56 as a plain average of months. Better: change the table to store revenue and order count (additive) and compute the average at query time.
- **Distinct customers** cannot be rebuilt from monthly counts at all: a customer who ordered in three months is in three counts. On our shop, monthly active sellers summed to 7,428 for 1,784 distinct sellers. Recompute from the atomic fact table (`count(DISTINCT customer_id)` over the year), or store a mergeable approximate sketch such as **HyperLogLog** per month, which can be combined into a yearly estimate.
- **The lesson for design:** store additive components in aggregates; keep the atomic fact table for distinct counts and anything unforeseen.

#### 6. How would you report a bank's account balances by month and by branch?

- A balance is **semi-additive**: it sums across accounts and branches on the same day (the branch's total balance), but not across days.
- **By branch:** sum the balances of its accounts on one chosen day.
- **By month:** take the **closing balance** (the last day of the month), or the **average daily balance** (sum the daily totals over the days, divide by the number of days, not by the number of rows), or the minimum or maximum; the report must say which one. Never add up the days.
- **Model:** usually a **periodic snapshot** fact table, one row per account per day (or per month), with the balance as a semi-additive measure, and the transactions (deposits, withdrawals, which are additive) in a separate transaction fact table. 'Kinds of fact table' builds both kinds for the shop.
- **Traps:** a day without a snapshot row (the balance did not change) must carry the last value forward, not count as 0; and the average must divide by the days of the period.

### Answers: practice

The six gaps of `gym/128-grain-facts-and-dimensions/task.py`. Your lines may look different and still be right: the tests decide.

```python
KINDS = {
    "price": ADDITIVE,
    "freight_value": ADDITIVE,
    "product_category_name": DIMENSION,
    "customer_state": DIMENSION,
    "purchase_date": DIMENSION,
    "seller_id": DIMENSION,
    "review_score": NON_ADDITIVE,
    "units_in_stock": SEMI_ADDITIVE,
    "orders_on_the_way": SEMI_ADDITIVE,
    "late_delivery_rate": NON_ADDITIVE,
    "distinct_customers": NON_ADDITIVE,
    "payment_value": ADDITIVE,
}


def total_paid(rows):
    """Add up what the orders paid, counting every order once."""
    paid_per_order = {row["order_id"]: row["order_paid"] for row in rows}  # one value per order
    return sum(paid_per_order.values())


def roll_up_average(groups):
    """Compute the average of all rows from the averages of groups."""
    total = sum(average * count for average, count in groups)  # back to the sums
    rows = sum(count for _average, count in groups)
    return total / rows if rows else 0.0


def stock_at_end(rows):
    """The stock of all products at the end of the period: the level on the LAST day."""
    per_day = stock_per_day(rows)
    return per_day[max(per_day)] if per_day else 0  # max of the keys = the last day


def average_stock(rows):
    """The average stock of all products per day over the period."""
    per_day = stock_per_day(rows)
    return sum(per_day.values()) / len(per_day) if per_day else 0.0  # divide by the days


def date_row(day):
    """Build the row of the date dimension for one day."""
    iso_year, iso_week, weekday = day.isocalendar()
    return {
        "full_date": day,
        "year": day.year,
        "iso_year": iso_year,
        "iso_week": iso_week,
        "weekday_number": weekday,
        "is_weekend": weekday >= 6,
        "holiday": HOLIDAYS.get(day),
        "shop_event": EVENTS.get(day),
    }
```

Things to notice:

- **Gap 1:** `purchase_date` is a dimension: a date points to a row of the calendar, the date dimension, even though it looks like a value of the event. `review_score` is a number you average, never add: non-additive. `late_delivery_rate` is a ratio and `distinct_customers` a distinct count: both non-additive. The two levels read at the end of a day are semi-additive.
- **Gap 2:** a dict keeps one value per key, so the dict comprehension goes up to the grain "one order" in one line. `sum(row["order_paid"] for row in rows)` gives 458.38, the mixed-grain mistake of theory part 3. A set of the payments (`set(...)`) would be the `sum(DISTINCT ...)` mistake: two orders that paid the same amount would count once.
- **Gap 3:** `average * count` turns each group back into its sum, the additive part. The test with `(7.0, 0)` checks that a group with no rows does not divide by zero.
- **Gap 4:** `max(per_day)` is the largest key, and the days are written `YYYY-MM-DD`, so the largest string is the last day. The test with the rows reversed checks that you take the last *day*, not the last *row*.
- **Gap 5:** `len(per_day)` is the number of days (3); `len(rows)` would be 6, one per product per day, and give 5.67, half the true average.
- **Gap 6:** `isocalendar()` gives the ISO year, which differs from `day.year` on a few days around New Year: the test runs all 852 days of the lab's calendar against pandas.

<!-- nav:start -->
**Previous:** [127 · Review: ship the first model](../phase-11-ship-the-first-model/127-review-ship-the-first-model.md) · **Next:** [129 · A star schema for the shop](129-a-star-schema-for-the-shop.md) · [Phase 12: Tables built for questions](README.md) · [Roadmap](../../ROADMAP.md)

**Next milestone:** *The assistant asks your own model about a delivery.* (The agent asks a model, in 35 iterations)
<!-- nav:end -->
