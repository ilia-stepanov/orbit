# 011 · SELECT and the order of execution

`DE` · `Build` · [Phase 01: The shop's database](README.md) · 30 minutes

**Goal:** ask the shop's database its first real questions in SQL: pick columns, keep the rows you want, put them into groups, count and add up, sort, and keep the top ten. Build Orbit's first report from five such questions. Then break queries on purpose, and learn the order in which the database really runs the parts of a query: it explains almost every error a beginner meets.

**You will learn:** what SELECT, FROM, WHERE, GROUP BY, HAVING, ORDER BY and LIMIT do; what an aggregate function is; the three ways to count (`count(*)`, `count(column)`, `count(DISTINCT column)`) and why they give three different numbers; the difference between WHERE and HAVING; the logical order of execution, and the five errors it explains; why a whole number divided by a whole number can give 0, and how to divide without the error "division by zero".

**Words you need first:**

- **Terminal:** the text window where you type commands. All commands on this page run in the project folder, `~/orbit`.
- **Database, table, row, column:** from 'Meet the data: load the shop into Postgres'. A database (ours is **PostgreSQL**, "Postgres") stores **tables**; a table has **rows** (records, such as one order) and **columns** (kinds of values, such as the order's status).
- **Primary key:** the column whose value is different in every row, so that it names exactly one row, such as `order_id` in `orders`.
- **psql:** PostgreSQL's own tool for typing SQL, which runs inside the database's **container** (the sealed box from 'Meet the data: load the shop into Postgres' in which the database runs).
- **NULL:** the database's mark for "no value here", such as the delivery date of an order that has not arrived yet.

> **From Noor, chief executive:** Now that the shop's orders are in our own database, I want the first numbers that I can trust: how many orders, how much money, where our customers live, how they pay, and which sellers sell the expensive things. Last month two analysts brought me two different "top ten seller" lists from the same data, and neither could say why. Please write these questions down so that they give the same answer every time anyone runs them, and teach me enough to read them.

## How to use this page

Everything for this iteration is on this one page. Work from top to bottom, and do not look at the answers before you have answered.

| Step | What you do | Time |
|---|---|---|
| [Quiz before](#quiz-before) | Answer 10 questions about earlier iterations, then check them | 5 min |
| [Theory](#theory) | Read the ideas behind this iteration | 5 min |
| [Practice](#practice) | Run the report, write the first queries, break five on purpose, time WHERE against HAVING | 10 min |
| [Quiz after](#quiz-after) | Answer 10 questions about what you did, then check them | 5 min |
| [Interview questions](#interview-questions) | Answer two out loud, then compare with the model answers | 5 min |
| [Finish](#finish) | Write down your scores and what you measured, and save your work | 2 min |
| [Answers](#answers) | All the answers, at the end of the page | |

## Quiz before

All 10 questions come back to what earlier iterations taught: mostly the shop's database from 'Meet the data: load the shop into Postgres', which this iteration asks its first questions, and a few ideas from the first phase about checking data, waiting for answers and measuring times. Each one is marked *review* with the iteration it comes from. Write your answer on the **Your answer** line under each question, or run `uv run python scripts/quiz.py 011` to answer by clicking. Answer all 10 first, and only then check them in [Answers: quiz before](#answers-quiz-before) at the end of this page.

A few words used below: a **database** stores data in **tables** of rows and columns and checks it against rules; **PostgreSQL** is ours; a **container** is a running, sealed copy of a packed program (an **image**).

**1.** *(review: 'Meet the data: load the shop into Postgres')* `order_id` is the **primary key** of the table `orders`. What does the database do because of that?

- A. It refuses a second row with the same `order_id` and a row without one, and builds an index (a sorted list of the key's values) to check new rows quickly
- B. It sorts the rows of `orders` by `order_id` on disk, and keeps them sorted forever
- C. It makes `order_id` a number that grows by one with every new order
- D. It makes `orders` the most important table, which other tables must be read through

**Your answer:**

**2.** *(review: 'Meet the data: load the shop into Postgres')* The column `price` of `order_items` has the type `numeric(10, 2)`, and not `double precision` (a type for numbers that are stored only approximately). Why?

- A. `double precision` cannot hold numbers bigger than 1,000
- B. `numeric` takes less space on disk
- C. CSV files can only hold `numeric` values
- D. `numeric` is exact: adding up 112,650 prices gives the total to the cent, while approximate numbers can drift by a few cents

**Your answer:**

**3.** *(review: 'Meet the data: load the shop into Postgres')* The loader puts each CSV file (a text file with one row per line) into its table with **COPY** instead of one **INSERT** (the usual SQL command that adds a row) per row. Why?

- A. COPY skips the checks of the keys, which makes it faster
- B. COPY sends the whole file in one go; one INSERT per row would be 1.5 million commands, each a trip to the database and back
- C. INSERT cannot add text values
- D. COPY keeps a copy of the file inside the database, as a backup

**Your answer:**

**4.** *(review: 'Meet the data: load the shop into Postgres')* The loader runs everything in one **transaction** (a group of changes made all together or not at all). The connection breaks while the seventh file is being copied. What is in the database afterwards?

- A. Exactly what was there before the load started: nothing was committed (saved), so the database throws the half-done changes away
- B. The first six tables, full, and an empty seventh table
- C. Nothing at all: a failed transaction deletes the whole database
- D. Half of the seventh table, which the next run completes

**Your answer:**

**5.** *(review: 'Structured output')* The model server's **JSON mode** (a setting that lets the model write only valid JSON, the text format for data with names and values) is switched on. What does it guarantee about the answer?

- A. That it has exactly the fields the program asked for
- B. That every value in it is true
- C. That it is shorter than 100 tokens
- D. Only that it is valid JSON: which fields it has, and their types, are not promised

**Your answer:**

**6.** *(review: 'Meet the data: load the shop into Postgres')* The database's password lives in the file `.env`. A month after the first start, you change `POSTGRES_PASSWORD` in `.env` and restart the container. What happens?

- A. The database's password changes to the new one
- B. Nothing changes inside the database: the image reads `POSTGRES_PASSWORD` only on the very first start, when it creates the database; afterwards you change the password with SQL (`ALTER USER`)
- C. The database refuses to start until you delete the volume
- D. Both passwords work from then on

**Your answer:**

**7.** *(review: 'Meet the data: load the shop into Postgres')* Our database runs in a container, not in a **virtual machine** (an imitation of a whole computer with its own operating system). What is the main difference?

- A. A container shares the server's Linux kernel (the core of the operating system) and starts in about a second; a virtual machine brings its own operating system, starts more slowly and costs more memory
- B. A container can only run databases
- C. A virtual machine shares the server's kernel; a container brings its own
- D. There is no difference: the two words mean the same thing

**Your answer:**

**8.** *(review: 'A client that survives errors')* What is a **timeout** of a client (a program that sends requests to a server)?

- A. The time the server needs to start
- B. A pause the client makes after every successful answer
- C. The longest time the client waits for an answer before it gives up and treats the request as failed, so that a frozen server cannot make it wait forever
- D. The time after which the server deletes old requests

**Your answer:**

**9.** *(review: 'Serve the model as an API')* A query was timed five times: 41, 40, 43, 90 and 42 milliseconds (one run was slowed down by another program). What is the **p50**, also called the **median** (the value that half of the measurements stay under)?

- A. 40 ms
- B. 41 ms
- C. 42 ms
- D. 51.2 ms

**Your answer:**

**10.** *(review: 'Meet the data: load the shop into Postgres')* The Olist data (the real orders of a Brazilian marketplace that we loaded) comes with the license **CC BY-NC-SA 4.0** (a Creative Commons license: the legal text that says what you may do with it). What does it allow?

- A. Anything, as long as you do not change the data
- B. Only reading, never copying
- C. Use by companies only, for a fee
- D. Sharing and changing it if you name Olist, do not use it to make money, and share what you make under the same license: learning on our own server is fine, selling a product built on it is not

**Your answer:**

**Done?** Check yourself in [Answers: quiz before](#answers-quiz-before), then come back and read the theory.

## Theory

How to ask a database a question, how it answers, and in what order it reads your question. Every new word is explained the first time it appears.

### 1. A query: SELECT ... FROM

A **query** is a question to the database, written in **SQL** (Structured Query Language, the language of databases). The smallest useful query names the columns you want and the table they come from:

```sql
SELECT order_id, order_status, order_purchase_timestamp
FROM orders
LIMIT 3;
```

Read it out loud: "select (show) these three columns from the table `orders`, and stop after 3 rows". The answer is itself a small table:

```
             order_id             | order_status | order_purchase_timestamp
----------------------------------+--------------+--------------------------
 e481f51cbdc54678b7cc49136f2d6af7 | delivered    | 2017-10-02 10:56:33
 53cdb2fc8bc7dce0b6741e2150273451 | delivered    | 2018-07-24 20:41:37
 47770eb9100c2d0c44946d9cf07ec65d | delivered    | 2018-08-08 08:38:49
```

The parts of a query are called **clauses**. The ones of this page:

- **SELECT** says which columns the answer has. `SELECT *` means "every column", handy for a first look and bad in code that others rely on: when someone adds a column to the table, the answer changes shape. A column of the answer can also be computed: `price + freight_value AS total` adds two columns, and **AS** gives the result a name, an **alias**. **DISTINCT** after SELECT (`SELECT DISTINCT order_status`) removes repeated rows from the answer: 8 statuses instead of 99,441 rows.
- **FROM** names the table the rows come from. (Taking rows from several tables at once is the subject of 'Joins and their traps'.)
- **LIMIT n** keeps only the first n rows of the answer.

A query ends with a semicolon `;`. Capital letters do not matter in the words of SQL (`select` works as well as `SELECT`; capitals only make them easy to see), but they do matter inside text values, as the next part shows.

### 2. WHERE: keep the rows you want

**WHERE** keeps only the rows for which a test is true, and drops the others. It is a sieve that every row falls through, one at a time:

```sql
SELECT count(*) FROM orders WHERE order_status = 'delivered';   -- 96,478
SELECT count(*) FROM orders WHERE order_status = 'Delivered';   -- 0
```

Text values stand in single quotes, and are compared exactly, capital letters included: the status is stored as `delivered`, so `'Delivered'` matches nothing, and the database does not warn you. The tools of a test:

| Write | Means | Example |
|---|---|---|
| `=` `<>` | equal, not equal | `payment_type <> 'not_defined'` |
| `<` `>` `<=` `>=` | smaller, bigger, or equal | `price > 1000` |
| `AND`, `OR`, `NOT` | both tests true, at least one true, the opposite | `price > 100 AND price < 200` |
| `BETWEEN a AND b` | from a to b, both ends included | `price BETWEEN 100 AND 200` |
| `IN (...)` | equal to one of the values in the list | `customer_state IN ('SP', 'RJ')` |

One test does not work as you would expect: `= NULL`. A missing value is not equal to anything, not even to another missing value, so the test is never true; you write `IS NULL` instead. 'NULL: the value that is not there' is about this strange value; here we only need to know that it exists.

### 3. Aggregate functions, and three ways to count

An **aggregate function** turns many rows into one value. The five everyone uses:

| Function | Gives | On `order_items` |
|---|---|---|
| `count(*)` | the number of rows | 112,650 items |
| `sum(price)` | the total | 13,591,643.70 reais |
| `avg(price)` | the average: the total divided by the number of values | 120.65 reais (after rounding) |
| `min(price)`, `max(price)` | the smallest, the biggest | 0.85 and 6,735.00 reais |

`count` comes in three forms, and they answer three different questions. On the shop:

| Query | Counts | Answer |
|---|---|---|
| `SELECT count(*) FROM orders` | every row | 99,441 |
| `SELECT count(order_delivered_customer_date) FROM orders` | the rows where this column is **not NULL**: orders with a delivery date | 96,476 |
| `SELECT count(DISTINCT customer_unique_id) FROM customers` | the **different** values, each once: different people | 96,096 |

So "how many orders were delivered?" counted with `count(order_delivered_customer_date)` silently leaves out the 2,965 orders whose date is missing. That is right if you want "orders with a date", and wrong if you thought you were counting all orders. The same holds for `sum`, `avg`, `min` and `max`: all of them skip NULLs. `avg(x)` is the sum of the values that are there, divided by how many are there, not by the number of rows.

`count(DISTINCT ...)` costs more than `count(*)`. `count(*)` adds 1 for every row. `count(DISTINCT ...)` must also remember every value it has seen, to count each one once: it sorts them, and sorting is work. We timed both, per state, on the 99,441 rows of `customers`: **20.0 ms** for `count(*)` and **233.6 ms** for `count(DISTINCT customer_unique_id)`, about 12 times as long (the middle value of 7 runs; the file is in step 4 of the practice).

### 4. GROUP BY: one answer row per group

Without GROUP BY, an aggregate function treats the whole table as one group and gives one row. **GROUP BY** first puts the rows with the same value into one group, and then the aggregate function runs once per group. Think of sorting a pile of exam papers into one stack per class, and then counting each stack:

```sql
SELECT order_status, count(*) AS orders
FROM orders
GROUP BY order_status;
```

```
 order_status | orders
--------------+--------
 shipped      |   1107
 unavailable  |    609
 invoiced     |    314
 created      |      5
 approved     |      2
 processing   |    301
 delivered    |  96478
 canceled     |    625
```

99,441 rows went in; 8 rows came out, one per status.

**The rule of GROUP BY:** every column in SELECT must either be in GROUP BY, or sit inside an aggregate function. After `GROUP BY customer_state` there is one row per state, but a state has hundreds of cities: `SELECT customer_state, customer_city ...` would need one city for a row that stands for 629 of them. PostgreSQL refuses: `column "customers.customer_city" must appear in the GROUP BY clause or be used in an aggregate function`. You either group by the city too (one row per state *and* city), or ask an aggregate question about it, such as `count(DISTINCT customer_city)`, "how many different cities". One exception: if you group by a table's primary key, PostgreSQL lets you show the other columns of that table, because each group is one row anyway. (MySQL, another database, used to pick some value silently instead of refusing: the analyst never noticed.)

### 5. HAVING, and the difference between WHERE and HAVING

**HAVING** keeps only the groups for which a test is true. It does for groups what WHERE does for rows:

```sql
SELECT payment_installments, count(*) AS payments
FROM order_payments
WHERE payment_type = 'credit_card'   -- rows: keep only the card payments
GROUP BY payment_installments         -- one group per number of monthly parts
HAVING count(*) > 5000                -- groups: keep those with more than 5,000 payments
ORDER BY payment_installments;
```

With the exam papers: WHERE throws single papers away *before* they are sorted into stacks ("only the maths papers"); HAVING throws whole stacks away *after* sorting and counting ("only the classes with more than 25 papers").

| | WHERE | HAVING |
|---|---|---|
| Works on | single rows | groups |
| Runs | before GROUP BY | after GROUP BY |
| Can use aggregate functions (`count`, `sum` ...) | no: the groups do not exist yet | yes: that is what it is for |
| Without GROUP BY | the usual case | rare: the whole table is one group |

A test that uses no aggregate function, such as `customer_state = 'SP'`, belongs in WHERE: the rows of other states are dropped early, and every reader sees at once what it filters. Written in HAVING, it gives the same answer, and by the rules the database would group all 27 states first and throw 26 groups away afterwards. We timed it on the 1,000,163 map positions of `geolocation`: **41.4 ms** with the test in WHERE, **40.0 ms** with the same test in HAVING (the middle value of 7 runs). The same: PostgreSQL saw that the HAVING test uses no aggregate function and moved it into WHERE by itself. Not every database does this, so do not rely on it. A test that really needs the groups, `HAVING count(*) > 100000`, had to group all million rows and took **72.8 ms**.

### 6. ORDER BY and LIMIT: sort, then keep the top

**ORDER BY** sorts the answer: `ORDER BY orders DESC` puts the biggest first (DESC, "descending"), `ASC` ("ascending", the default) the smallest first. Several columns sort like a dictionary: by the first, and by the second only where the first is equal.

Two facts that cause wrong reports:

- **Without ORDER BY, the order of the answer is not promised.** Look at the GROUP BY answer above: `shipped` came first and `delivered` seventh, in no visible order. The database returns rows in whatever order its work produced them, and that order can change when the data grows, when the database chooses another way to run the query, or after an upgrade.
- **LIMIT keeps the first rows of the answer, whatever order it is in.** `LIMIT 10` without ORDER BY gives ten rows, not the top ten. And with ORDER BY on a value that several rows share (a **tie**: two sellers with the same average price), which of them makes it into the top ten is again not promised. Add a second column that is unique, such as `seller_id`, as a **tie-breaker**: `ORDER BY average_price DESC, seller_id`. That is how Noor's two analysts can get two different lists from the same data.

(Where do the NULLs go? In PostgreSQL they come last when sorting ASC and first when sorting DESC; `NULLS LAST` changes that.)

### 7. The logical order of execution

We type a query in one order, and SQL requires that order: SELECT, FROM, WHERE, GROUP BY, HAVING, ORDER BY, LIMIT. The database reads it in another one, the **logical order of execution**: the order in which the parts take effect, each working on what the part before it produced:

```
  1. FROM       take the rows of the table               99,441 rows of customers
  2. WHERE      keep the rows that pass the test         (no test: all of them)
  3. GROUP BY   put the rows into groups                 27 groups, one per state
  4. HAVING     keep the groups that pass the test       count(*) > 10000: 3 groups
  5. SELECT     compute the columns, give them names     customer_state, count(*) AS orders
  6. DISTINCT   remove repeated rows of the answer
  7. ORDER BY   sort the answer                          ORDER BY orders DESC
  8. LIMIT      keep the first rows                      LIMIT 3
```

Think of cooking from a recipe: the dish is described at the top ("SELECT: a salad of ..."), but in the kitchen you first fetch the vegetables (FROM), throw out the bad ones (WHERE), sort them into bowls (GROUP BY), and only at the end arrange the plate and give it its name (SELECT).

Every one of these errors has the same cause: a part uses something that does not exist yet when that part runs.

| Query | What PostgreSQL says | Why, by the order |
|---|---|---|
| `SELECT price + freight_value AS total ... WHERE total > 6000` | `column "total" does not exist` | WHERE (2) runs before SELECT (5) gives the name |
| `... WHERE count(*) > 10000 GROUP BY customer_state` | `aggregate functions are not allowed in WHERE` | WHERE (2) runs before the groups exist (3) |
| `... GROUP BY customer_state HAVING orders > 10000` | `column "orders" does not exist` | HAVING (4) runs before SELECT (5) |
| `SELECT customer_state, customer_city ... GROUP BY customer_state` | `must appear in the GROUP BY clause ...` | after GROUP BY (3) a row is a group, with many cities |
| `SELECT DISTINCT customer_state ... ORDER BY customer_city` | `for SELECT DISTINCT, ORDER BY expressions must appear in select list` | after DISTINCT (6) a row stands for many cities |

And the same order explains what works: `ORDER BY orders DESC` may use the alias, because ORDER BY (7) runs after SELECT (5). The fixes: write the expression itself in WHERE (`WHERE price + freight_value > 6000`), move tests on groups into HAVING, repeat the aggregate function in HAVING (`HAVING count(*) > 10000`; it is counted only once, repeating it costs nothing). Databases differ in the details: PostgreSQL also allows an alias in GROUP BY, and MySQL allows one in HAVING, but the SQL standard (the rule book that all databases follow, more or less) allows neither.

**Logical is not physical.** The logical order says what the answer must be, not how the database must get it. The database may do the work in any order that gives the same answer: it moved our HAVING test into WHERE, and it read `geolocation` with several workers at once, each taking a part of the table. How it really runs a query, its **plan**, is the subject of 'Indexes and query plans'.

### 8. Dividing numbers without surprises

**A whole number divided by a whole number gives a whole number** in PostgreSQL: the part after the point is cut off. `5 / 2` is `2`, and `-7 / 2` is `-3` (cut toward zero). `count(...)` always gives a whole number (the type `bigint`), so a share of two counts is a trap:

```sql
SELECT count(order_delivered_customer_date) / count(*) * 100 AS wrong_percent,         -- 0
       100 * count(order_delivered_customer_date) / count(*) AS rounded_down_percent,  -- 97
       round(100.0 * count(order_delivered_customer_date) / count(*), 2) AS percent    -- 97.02
FROM orders;
```

The formula of a share in percent is

  percent = 100 × part ÷ whole

read "a hundred times the part, divided by the whole". Here the part is the 96,476 orders with a delivery date and the whole is all 99,441 orders: 100 × 96,476 ÷ 99,441 = 97.02. In the first column the database computes 96,476 ÷ 99,441 first, with whole numbers: 0.97 is cut to 0, and 0 × 100 is 0. In the second, 100 × 96,476 = 9,647,600 comes first, and 9,647,600 ÷ 99,441 = 97.02 is cut to 97. In the third, `100.0` is a decimal number, so the whole calculation is done with decimals and nothing is cut. Turning one value into an exact decimal number with `::numeric` works too: `count(*)::numeric / count(DISTINCT order_id)` gives 1.14 items per order, where `count(*) / count(DISTINCT order_id)` gives 1. (`round(x, 2)` rounds to 2 digits after the point.)

**Dividing by zero is an error, and it stops the whole query.** A card payment can be split into monthly parts (instalments); 2 of the 103,886 payments say 0 parts. `avg(payment_value / payment_installments)` fails with `ERROR: division by zero`, and you get no answer at all, not even for the 103,884 good rows. **NULLIF(a, b)** gives NULL when a equals b, and a otherwise. So `payment_value / NULLIF(payment_installments, 0)` divides by NULL in those 2 rows; anything divided by NULL is NULL, and `avg` skips NULLs. The answer: an average monthly part of 79.57 reais, over the 103,884 payments that have parts. Whether to skip such rows, or treat them as one part, is a question for the people who know the data; NULLIF makes the choice visible instead of crashing.

### 9. Orbit's first report

Noor's five questions now live in Orbit's code, in [`src/orbit/data/shop_report.py`](../../src/orbit/data/shop_report.py): orders by status, items and money, states with at least 1,000 customers, payments by type, and the ten sellers with the highest average price among those with at least 100 items. Each question is a title, a sentence in plain words, and its SQL, with a comment on every clause. Together they use every clause of this page. Two rules make them give the same answer to everyone, every time, and a test checks both: **every LIMIT comes with an ORDER BY that ends with a unique tie-breaker**, and **no query uses `SELECT *`**, so that a new column in a table cannot change the report.

### Key terms

| Term | Meaning |
|---|---|
| **Query** | A question to the database, written in SQL; its answer is a small table |
| **Clause** | One part of a query that starts with a keyword, such as the WHERE clause |
| **SELECT** | The clause that says which columns the answer has, and computes them |
| **FROM** | The clause that names the table the rows come from |
| **Alias** | A name given to a column or a result with AS, such as price + freight_value AS total |
| **DISTINCT** | Removes repeated rows from the answer; inside count(), counts each different value once |
| **WHERE** | Keeps only the rows for which a test is true, before any grouping |
| **Aggregate function** | A function that turns many rows into one value: count, sum, avg, min, max |
| **COUNT** | count(*) counts rows; count(column) counts the rows where the column is not NULL; count(DISTINCT column) counts different values |
| **GROUP BY** | Puts the rows with the same value into one group; the answer has one row per group |
| **HAVING** | Keeps only the groups for which a test is true, after grouping; may use aggregate functions |
| **ORDER BY** | Sorts the answer, ASC (smallest first, the default) or DESC (biggest first); without it the order is not promised |
| **LIMIT** | Keeps only the first n rows of the answer, after sorting |
| **Tie-breaker** | A unique column added at the end of ORDER BY, so that rows with equal values always come in the same order |
| **Logical order of execution** | The order in which the clauses take effect: FROM, WHERE, GROUP BY, HAVING, SELECT, DISTINCT, ORDER BY, LIMIT |
| **Integer division** | Dividing a whole number by a whole number, which cuts off the part after the point: 5 / 2 = 2 |
| **NULLIF** | NULLIF(a, b) gives NULL when a equals b, and a otherwise; used to avoid dividing by zero |

### Common mistakes

- Using an alias of SELECT in WHERE or HAVING. They run before SELECT; repeat the expression.
- Putting a test on a group (`count(*) > 100`) into WHERE, or a test on rows (`state = 'SP'`) into HAVING.
- Counting with `count(column)` and believing it counts all rows: it skips the NULLs (96,476 instead of 99,441).
- Counting people with `count(*)` where they repeat: 99,441 customer ids, 96,096 people.
- LIMIT without ORDER BY, or ORDER BY on a value with ties and no tie-breaker: a different "top ten" on different days.
- Relying on the order of an answer without ORDER BY, because it "always came out sorted" so far.
- Comparing text with the wrong capital letters: `'Delivered'` finds 0 rows.
- Dividing two counts and getting 0: integer division. Multiply by `100.0` first, or use `::numeric`.
- Dividing by a column that can be 0: one row stops the whole query. Use `NULLIF(column, 0)`.
- Taking the top N by an average over groups of very different sizes: a seller with one item of 6,729.00 reais beats every real shop. Require a minimum size with HAVING.
- Writing `SELECT *` in code that others rely on.

### Read more

- PostgreSQL docs, [*SELECT*](https://www.postgresql.org/docs/current/sql-select.html): the section "Description" lists the order in which the clauses are processed.
- PostgreSQL tutorial, [*Aggregate Functions*](https://www.postgresql.org/docs/current/tutorial-agg.html): WHERE against HAVING, with a short example.
- PostgreSQL docs, [*Aggregate Functions*](https://www.postgresql.org/docs/current/functions-aggregate.html) and [*Conditional Expressions*](https://www.postgresql.org/docs/current/functions-conditional.html) (NULLIF).
- PostgreSQL docs, [*Mathematical Functions and Operators*](https://www.postgresql.org/docs/current/functions-math.html): "Division (for integral types, division truncates the result towards zero)".
- The paper of this phase: Edgar Codd, *A Relational Model of Data for Large Shared Data Banks* (1970). The operations Codd describes (picking rows, picking columns) are what WHERE and SELECT do.

## Practice

Everything runs in one **terminal** (the text window where you type commands), in the project folder: `cd ~/orbit`. No graphics card is needed. The database must be running, with the shop loaded ('Meet the data: load the shop into Postgres'): `docker compose -f infra/docker-compose.yml ps` should say `healthy`. Every query on this page only reads, so nothing in the database changes and there is nothing to undo.

### 1. The shop in numbers (2 min)

Run Orbit's first report:

```bash
uv run python -m orbit.data.shop_report
```

`python -m orbit.data.shop_report` runs the file [`src/orbit/data/shop_report.py`](../../src/orbit/data/shop_report.py) as a program: it connects with `connect()` (the function from 'Meet the data: load the shop into Postgres' that reads the password from `.env`), sends the five questions, and prints each answer as a table. Add `--sql` to see each query above its answer. What we got (shortened):

```
1. Orders by status (29 ms)
order_status | orders
-------------+-------
delivered    | 96,478
shipped      |  1,107
...
2. Items, orders and money (46 ms)
  items | orders_with_items |       revenue | delivery_paid | average_price | items_per_order
--------+-------------------+---------------+---------------+---------------+----------------
112,650 |            98,666 | 13,591,643.70 |  2,251,909.54 |        120.65 |            1.14
...
4. Payments by type (30 ms)
payment_type | payments |   total_value | average_value | average_instalment
-------------+----------+---------------+---------------+-------------------
credit_card  |   76,795 | 12,542,084.19 |        163.32 |              62.50
boleto       |   19,784 |  2,869,361.27 |        145.03 |             145.03
...
5. Sellers with the highest average price (41 ms)
seller_id                        | items | average_price |    revenue
---------------------------------+-------+---------------+-----------
53243585a1d6dc2643021fd1853d8905 |   410 |        543.36 | 222,776.05
...
```

Notice:

- **The whole command took 0.63 s** (the middle value of 5 runs of `/usr/bin/time uv run python -m orbit.data.shop_report`), most of it starting Python. The times in brackets are single runs and jump by a few milliseconds between runs; question 3 is the slow one, about 240 ms, because it counts different people with `count(DISTINCT ...)` (theory part 3).
- **98,666 orders have items, not 99,441**: 775 orders have no row in `order_items`. Counting the orders in `order_items` and in `orders` gives two different "numbers of orders": say which one you mean.
- **A boleto** (a Brazilian payment slip, paid at a bank or online) is never split: its average monthly part equals its average value. A card payment of 163.32 reais is split into parts of 62.50 on average.
- **Question 5 needs HAVING.** Open the file and find `HAVING count(*) >= 100`. Without it, the top seller would have sold one item, for 6,729.00 reais: the most expensive single item, not the most expensive shop. With it, 239 of the 3,095 sellers take part.

### 2. The first queries (3 min)

The file [`sql/011-select-and-the-order-of-execution/01_first_queries.sql`](../../sql/011-select-and-the-order-of-execution/01_first_queries.sql) holds seven small queries, each adding one clause, with a comment on every line. Run it with **psql** (PostgreSQL's tool for SQL) inside the container:

```bash
docker exec -i orbit-postgres psql -U orbit -d orbit -e < sql/011-select-and-the-order-of-execution/01_first_queries.sql
```

- `docker exec -i orbit-postgres`: run a command inside the database's container; `-i` lets the file come in through `<`.
- `-U orbit -d orbit`: the user and the database, both called `orbit`.
- `-e`: print every query before its answer, so you see which answer belongs to which query.

Read the answers next to the file. What to look for:

- `'Delivered'` finds **0** rows, `'delivered'` **96,478**.
- The three counts: **99,441** rows, **96,476** orders with a delivery date, **96,096** different people.
- The GROUP BY answer comes back in a mixed order (`shipped` first). The same query with `ORDER BY` in step 6 of the file comes back sorted.
- WHERE and HAVING together: of the card payments, only 6 numbers of monthly parts are used more than 5,000 times (1, 2, 3, 4, 5 and 10).
- Integer division: **0**, **97** and **97.02** for the same share.

To type queries of your own, open psql in this terminal with `docker exec -it orbit-postgres psql -U orbit -d orbit` (`-t` gives it a proper screen), and leave it with `\q`. Try: "how many products have no category?" (`count(*) - count(product_category_name)` on `products`: 610).

### 3. Break five queries on purpose (2 min)

```bash
docker exec -i orbit-postgres psql -U orbit -d orbit -e < sql/011-select-and-the-order-of-execution/02_order_of_execution.sql
```

[`02_order_of_execution.sql`](../../sql/011-select-and-the-order-of-execution/02_order_of_execution.sql) sends five queries that PostgreSQL refuses, each followed by its fix. psql prints the error and goes on with the next query. What our database answered:

```
ERROR:  column "total" does not exist
ERROR:  aggregate functions are not allowed in WHERE
ERROR:  column "orders" does not exist
ERROR:  column "customers.customer_city" must appear in the GROUP BY clause or be used in an aggregate function
ERROR:  for SELECT DISTINCT, ORDER BY expressions must appear in select list
```

(Errors go to another channel of the terminal than answers, so an error can appear a line or two away from its query.) For each one, find in theory part 7 which step of the order it breaks. Then look at the last query of the file: `ORDER BY orders DESC` uses the alias and works, because ORDER BY runs after SELECT. One fix answers a question of its own: `count(DISTINCT customer_city)` shows that SP has 629 different city names, and MG 745.

### 4. WHERE against HAVING, timed (2 min)

```bash
docker exec -i orbit-postgres psql -U orbit -d orbit -e < sql/011-select-and-the-order-of-execution/03_where_vs_having.sql
```

[`03_where_vs_having.sql`](../../sql/011-select-and-the-order-of-execution/03_where_vs_having.sql) starts with `\timing on`, a psql command that prints after every answer how long it took. Run the file three times, and take the middle time of each query: other programs on the server make single times jump. Our times, the middle of 7 runs:

| Query | Middle time |
|---|---|
| 2a. `WHERE geolocation_state = 'SP'`, then GROUP BY (1,000,163 rows) | 41.4 ms |
| 2b. GROUP BY, then `HAVING geolocation_state = 'SP'` | 40.0 ms |
| 3. GROUP BY, then `HAVING count(*) > 100000` | 72.8 ms |
| 4a. `count(*)` per state on `customers` (99,441 rows) | 20.0 ms |
| 4b. `count(DISTINCT customer_unique_id)` per state | 233.6 ms |

2a and 2b give the same answer (404,268 positions in SP) in the same time: PostgreSQL moved the HAVING test, which uses no aggregate function, into WHERE (theory part 5). Query 3 cannot be moved: it needs the counts, so all one million rows are grouped first. And `count(DISTINCT ...)` took about 12 times as long as `count(*)`.

### 5. The tests (1 min)

```bash
uv run pytest tests/test_shop_report.py
```

[`tests/test_shop_report.py`](../../tests/test_shop_report.py) checks the SQL text of the five questions against the rules of this page (every LIMIT has an ORDER BY, no `SELECT *`, no aggregate function in WHERE, the clauses in the order SQL requires), and the printing of the tables with made-up rows and a fake connection (a small Python object that stands in for the database). The last test runs the report against the real database and checks three numbers (99,441 orders, 13,591,643.70 reais, ten sellers with at least 100 items each); it is skipped when the database cannot be reached. 24 tests, about 0.5 s.

### What you built

- Orbit's first report, five business questions in SQL, each with its question in plain words and a comment on every clause: [`src/orbit/data/shop_report.py`](../../src/orbit/data/shop_report.py)
- Its tests, which need no database except the last one: [`tests/test_shop_report.py`](../../tests/test_shop_report.py)
- Three files of commented SQL to run with psql: the first queries, five errors with their fixes, and WHERE against HAVING timed: [`sql/011-select-and-the-order-of-execution/`](../../sql/011-select-and-the-order-of-execution/)

**For the assistant:** a query in Orbit's code names its columns (no `SELECT *`), and every LIMIT comes with an ORDER BY that ends with a unique tie-breaker. Questions about the shop's numbers start from `orbit.data.shop_report.REPORT`.

## Quiz after

These questions are about what you built and saw. Write your answer on the **Your answer** line under each question. Answer all 10 first, and only then check them in [Answers: quiz after](#answers-quiz-after) at the end of this page.

Reminder: a **query** is a question to the database in SQL; **WHERE** keeps rows, **GROUP BY** makes groups, **HAVING** keeps groups, **ORDER BY** sorts, **LIMIT** keeps the first rows; an **aggregate function** (count, sum, avg, min, max) turns many rows into one value; an **alias** is a name given with AS; **NULL** means "no value here".

**1.** In which order does the database apply the clauses of a query (the logical order of execution)?

- A. SELECT, FROM, WHERE, GROUP BY, HAVING, ORDER BY, LIMIT: the order in which we type them
- B. FROM, SELECT, WHERE, GROUP BY, HAVING, LIMIT, ORDER BY
- C. FROM, WHERE, GROUP BY, HAVING, SELECT, ORDER BY, LIMIT
- D. FROM, GROUP BY, WHERE, SELECT, HAVING, ORDER BY, LIMIT

**Your answer:**

**2.** `SELECT order_id, price + freight_value AS total FROM order_items WHERE total > 6000;` failed with `column "total" does not exist`. Why?

- A. `total` is a word that SQL keeps for itself
- B. WHERE runs before SELECT, so the alias `total` does not exist yet when WHERE runs
- C. You cannot add two columns in SQL
- D. No item costs more than 6,000 reais

**Your answer:**

**3.** You want the states with more than 10,000 orders, from the table `customers` (one row per order). Which query is right?

- A. `SELECT customer_state, count(*) FROM customers GROUP BY customer_state HAVING count(*) > 10000;`
- B. `SELECT customer_state, count(*) FROM customers WHERE count(*) > 10000 GROUP BY customer_state;`
- C. `SELECT customer_state, count(*) AS orders FROM customers GROUP BY customer_state HAVING orders > 10000;`
- D. `SELECT customer_state FROM customers WHERE customer_state > 10000;`

**Your answer:**

**4.** On `orders`, `count(*)` gave 99,441 but `count(order_delivered_customer_date)` gave 96,476. Why the difference?

- A. `count(column)` counts only the different values
- B. 2,965 orders were deleted after they were counted
- C. `count(column)` counts only the rows where that column is not NULL: 2,965 orders have no delivery date
- D. `count(*)` counts the columns too

**Your answer:**

**5.** `SELECT count(order_delivered_customer_date) / count(*) * 100 FROM orders;` gave 0, although 97% of the orders have a delivery date. Why?

- A. The query counted the wrong table
- B. `count` cannot be used twice in one query
- C. NULLs make every calculation 0
- D. Both counts are whole numbers, so 96,476 / 99,441 is cut to 0 before the multiplication; `100.0 * ... / count(*)` gives 97.02

**Your answer:**

**6.** `SELECT order_status, count(*) FROM orders GROUP BY order_status;` returned `shipped` first and `delivered` seventh. What does that show?

- A. The table is damaged
- B. Without ORDER BY, the order of the answer is not promised: it is whatever order the database's work produced
- C. GROUP BY sorts by the number of rows, smallest first
- D. The rows are always returned in the order they were loaded

**Your answer:**

**7.** The report computes `avg(payment_value / NULLIF(payment_installments, 0))`. What does NULLIF do here?

- A. It turns the 0 of the 2 payments with no monthly parts into NULL, so the division gives NULL instead of the error "division by zero", and avg skips those rows
- B. It deletes the 2 payments from the table
- C. It replaces 0 by 1, so the division works
- D. It makes the division exact instead of whole numbers

**Your answer:**

**8.** On `geolocation` (1,000,163 rows), the test `geolocation_state = 'SP'` took 41.4 ms in WHERE and 40.0 ms in HAVING. Why the same?

- A. HAVING is always as fast as WHERE, for every test
- B. The table is too small to see a difference
- C. psql's timing cannot measure below 100 ms
- D. The test uses no aggregate function, so PostgreSQL moved it from HAVING into WHERE by itself; the logical order says what the answer is, not how the work is done

**Your answer:**

**9.** Per state, `count(*)` took 20.0 ms and `count(DISTINCT customer_unique_id)` 233.6 ms on the same 99,441 rows. Why is the second so much slower?

- A. `customer_unique_id` is stored on another disk
- B. `count(DISTINCT ...)` reads every row twice
- C. To count each value once, it must remember the values it has seen, which means sorting them; `count(*)` only adds 1 per row
- D. The second query ran while the first was still running

**Your answer:**

**10.** The question "the 10 sellers with the highest average price" has `HAVING count(*) >= 100`. What happens without it?

- A. Sellers with a single expensive item fill the top: the first sold one item for 6,729.00 reais, which says nothing about the shop
- B. The query fails, because avg needs at least 100 rows
- C. Nothing: the same ten sellers come out
- D. The query returns all 3,095 sellers, because LIMIT needs HAVING

**Your answer:**

**Done?** Check yourself in [Answers: quiz after](#answers-quiz-after).

## Interview questions

After this iteration you can answer these. Pick two, say your answer out loud in under 2 minutes, then compare with the [model answers](#answers-interview-questions) at the end of this page.

A few words appear in almost every question:

- **SQL:** the language for asking a database questions. A **query** is one question; its parts are **clauses** (SELECT, FROM, WHERE, GROUP BY, HAVING, ORDER BY, LIMIT).
- **Aggregate function:** a function that turns many rows into one value, such as `count`, `sum` or `avg`.
- **NULL:** the database's mark for "no value here".

### Data engineering

**1. What is the difference between WHERE and HAVING?**

*Think of what each one filters (rows or groups), when it runs compared with GROUP BY, and which of them may use count() or sum().*

**2. What is the difference between COUNT(\*), COUNT(column) and COUNT(DISTINCT column)?**

*Think of NULLs, of repeated values, and of the three numbers you got from the shop.*

**3. In which order does a database run the parts of a SELECT query? Why can't you use an alias from SELECT in WHERE?**

*Say the eight steps, then use them to explain two or three errors you saw.*

**4. How do you divide safely in SQL?**

*Think of two traps: two whole numbers divided, and a divisor that can be 0.*

**5. Write a query: the five states with the most different customers, among states with at least 1,000 of them. Then: why could the "top 5" differ between two runs?**

*GROUP BY, count(DISTINCT ...), HAVING, ORDER BY, LIMIT; and think of ties.*

### From the question banks

The folder [questions/](../../questions/) holds three lists of interview questions, with an estimate of how often each one is asked: **AI** (AI engineering), **DE** (data engineering) and **ML** (machine learning engineering). The number is the question's number in its list. This iteration prepares you for the questions below. Ask yourself each one. The last column says where on this page the answer is.

| Bank | Question | Where the answer is |
|---|---|---|
| DE 8 | What is the difference between WHERE and HAVING? | [Interview question 1](#answers-interview-questions), [Theory, part 5](#5-having-and-the-difference-between-where-and-having) and [Practice, step 4](#4-where-against-having-timed-2-min) |
| DE 17 | COUNT(\*) against COUNT(column) against COUNT(DISTINCT column) | [Interview question 2](#answers-interview-questions), [Theory, part 3](#3-aggregate-functions-and-three-ways-to-count) |
| DE 34 | How do NULLIF and integer division work, and how do you divide safely? | [Interview question 4](#answers-interview-questions), [Theory, part 8](#8-dividing-numbers-without-surprises) |
| DE 69 | What is the logical order of execution of a SELECT query? | [Interview question 3](#answers-interview-questions), [Theory, part 7](#7-the-logical-order-of-execution) and [Practice, step 3](#3-break-five-queries-on-purpose-2-min) |

## Finish

1. Add a row for this iteration to the [progress table](../README.md#progress), with your two quiz scores and the date, for example:

```
| 011 | [SELECT and the order of execution](phase-01-sql-basics/011-select-and-the-order-of-execution.md) | Build | 5/10 | 9/10 | 2027-01-05 |
```

2. Add what you measured to the [scoreboard](../../docs/scoreboard.md), with your own numbers from step 4 of the practice (put the next free number in the first column):

```
| N | 011 · SELECT and the order of execution | Counting different people per state, count(DISTINCT customer_unique_id) on customers (99,441 rows), middle of 7 runs | 233.6 ms | count(*) per state on the same rows: 20.0 ms | `sql/011-select-and-the-order-of-execution/03_where_vs_having.sql` with psql |
```

3. Update the counts in the README (how many iterations you have finished, how ready you are for each interview, how far the next milestone is):

```bash
uv run python scripts/build_roadmap.py
```

4. Save a snapshot of your work in git (the project's history) and upload it:

```bash
git status
git add -A
git commit -m "Iteration 011: SELECT and the order of execution"
git push
```

## Answers

Open each part only after you have answered its questions.

### Answers: quiz before

**1. A.** Taught in 'Meet the data: load the shop into Postgres', theory part 3. A primary key names exactly one row, like a passport number. The database enforces it: a duplicate or an empty value is refused (we saw `duplicate key value violates unique constraint "customers_pkey"`), and the index it builds lets it check a new row without reading the whole table. This iteration uses the same idea: grouping by a primary key lets PostgreSQL show the other columns of the row.
*Why not the others:* B: the index is sorted, the table itself is not; that is also why an answer without ORDER BY has no promised order. C: Olist's ids are text such as `e481f51c...`; a key does not have to be a counter. D: all tables are equal; a key only names rows.

**2. D.** Taught in 'Meet the data: load the shop into Postgres', theory part 6. `numeric(10, 2)` stores exact decimal numbers with 2 digits after the point, right for money. This iteration's `sum(price)` gives 13,591,643.70 to the cent because of it.
*Why not the others:* A: `double precision` holds huge numbers, only not exactly. B: space is not the reason. C: a CSV file holds text; the table decides the type.

**3. B.** Taught in 'Meet the data: load the shop into Postgres', theory part 6. COPY streams a whole file over one command; one INSERT per row pays a trip to the server and back 1.5 million times. Our load took about 9 seconds.
*Why not the others:* A: COPY checks every type and every key while it loads. C: INSERT adds any value. D: COPY keeps only the rows, not the file.

**4. A.** Taught in 'Meet the data: load the shop into Postgres', theory part 6. A transaction is all or nothing: without the commit, the database throws all of its changes away, and the old tables stay as they were. So the tables you query in this iteration are always complete.
*Why not the others:* B: the six tables were created inside the same transaction, so they disappear with it. C: only the changes of the transaction are thrown away. D: nothing half-done is ever kept.

**5. D.** Taught in 'Structured output', theory part 4. JSON mode makes the answer valid JSON and nothing more: with a short prompt it gave 0 valid tickets of 16, with fields the model chose itself. A database column type is a check of the same kind: it refuses "five" in an integer column, but not a wrong number.
*Why not the others:* A: that needs a schema, enforced or checked. B: no format guarantees truth. C: JSON mode says nothing about length.

**6. B.** Taught in 'Meet the data: load the shop into Postgres', theory part 5. The official PostgreSQL image uses `POSTGRES_PASSWORD` only when it creates the database in an empty volume. Later the password lives inside the database, and you change it with `ALTER USER orbit PASSWORD '...'`.
*Why not the others:* A: the container reads the variable, but the database ignores it after the first start. C: the database starts normally with its old password. D: there is only one password, the old one.

**7. A.** Taught in 'Meet the data: load the shop into Postgres', theory part 4. A container is a group of normal programs kept apart by the shared Linux kernel; it starts in about a second, and our database container used 244 MiB of memory. A virtual machine imitates a whole computer with its own operating system.
*Why not the others:* B: any program can run in a container. C: it is the other way round. D: they are different technologies; in the cloud, containers often run inside virtual machines.

**8. C.** Taught in 'A client that survives errors', theory part 2. Without a timeout, a client whose server froze waits forever, and so does the person in front of the screen. The Python library that talks to our database has one too: the test of this iteration connects with `connect_timeout=2` and is skipped if the database does not answer within 2 seconds.
*Why not the others:* A: that is the start-up time. B: a client does not pause after answers; it may wait before a retry, which is backoff. D: servers do not delete requests after a timeout of the client.

**9. C.** Taught in 'Serve the model as an API', theory part 5. Sort the five values: 40, 41, 42, 43, 90. The median is the one in the middle, at place ⌈0.5 × 5⌉ = 3: 42 ms. The average, (41 + 40 + 43 + 90 + 42) ÷ 5 = 51.2 ms, is pulled up by the one slow run, which is why this page gives the middle value of several runs for every time.
*Why not the others:* A: 40 is the fastest run. B: 41 is the second. D: 51.2 is the average, not the median.

**10. D.** Taught in 'Meet the data: load the shop into Postgres', theory part 2. BY: name Olist; NC: no commercial use; SA: share what you make under the same license. Orbit is a made-up company and we learn with the data on our own server, which the license allows.
*Why not the others:* A: changing is allowed; making money is not. B: copying and sharing are allowed. C: there is no fee, and companies may not use it to make money.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress).

Now go back up and read the [theory](#theory).

### Answers: quiz after

**1. C.** FROM takes the rows, WHERE keeps some, GROUP BY makes groups, HAVING keeps some groups, SELECT computes the columns and names them, ORDER BY sorts, LIMIT keeps the first rows (DISTINCT, if there is one, comes after SELECT). Every error of practice step 3 follows from it.
*Why not the others:* A: that is the order in which we type them, which SQL requires; the database applies them differently. B: SELECT comes after the groups, and LIMIT after sorting: otherwise LIMIT 10 would keep 10 random rows and then sort them. D: WHERE comes before GROUP BY: rows are filtered before they are grouped.

**2. B.** The alias `total` is given in SELECT, step 5; WHERE is step 2. The fix is to write the expression itself: `WHERE price + freight_value > 6000`, which found 3 items.
*Why not the others:* A: `total` is an ordinary name; the same name works in ORDER BY. C: `price + freight_value` worked in SELECT. D: three items cost more than 6,000 with delivery; and too few rows would give an empty answer, not an error.

**3. A.** "More than 10,000 orders" is a test on a group (its count), so it belongs in HAVING, and HAVING may use `count(*)`. The answer: SP, RJ and MG.
*Why not the others:* B: `aggregate functions are not allowed in WHERE`: the groups do not exist yet at step 2. C: `column "orders" does not exist`: HAVING runs before SELECT gives the alias (MySQL would allow it, PostgreSQL does not). D: compares the state's name with a number, which PostgreSQL refuses, and counts nothing.

**4. C.** `count(column)` skips the rows where the column is NULL. 99,441 − 96,476 = 2,965 orders have no delivery date: orders still on the way (1,107 `shipped`), canceled (619), unavailable (609) and a few others, and even 8 orders marked `delivered`. Real data is like that.
*Why not the others:* A: that is `count(DISTINCT column)`. B: the query reads the table as it is; nothing was deleted. D: `count(*)` counts rows, whatever the columns.

**5. D.** Integer division: a whole number divided by a whole number cuts off the part after the point. 96,476 ÷ 99,441 = 0.97 becomes 0, and 0 × 100 = 0. With `100.0` the calculation is done with decimals: 100.0 × 96,476 ÷ 99,441 = 97.02.
*Why not the others:* A: both counts come from `orders`, the right table. B: a query can use many aggregate functions. C: `count` skips NULLs, it does not turn the result into 0.

**6. B.** Without ORDER BY the database returns rows in whatever order its work produced them; here it grouped with a table in memory whose order looks random. The order may change with the data or the version, so a query that needs an order must say so.
*Why not the others:* A: the counts are right and add up to 99,441. C: `delivered` (96,478) came seventh and `created` (5) fourth: no order by count. D: groups are new rows made by the query, not rows of the table, so there is no "loaded order" for them; and even for plain rows, the order is not promised.

**7. A.** `NULLIF(payment_installments, 0)` gives NULL for the 2 payments with 0 parts and the number itself for all others. A division by NULL is NULL, and `avg` skips NULLs, so the average is taken over the 103,884 payments that have parts. Without NULLIF the query fails with `division by zero` and gives no answer at all.
*Why not the others:* B: NULLIF changes a value in the calculation; the table stays as it is. C: that would be a different choice (treat 0 parts as 1), which `greatest(payment_installments, 1)` or a `CASE` would make. D: `payment_value` is `numeric`, so this division was exact anyway.

**8. D.** By the logical order, HAVING comes after GROUP BY. But PostgreSQL may do the work in any order that gives the same answer, and a test that uses no aggregate function gives the same answer before grouping. So it moved the test, and both queries did the same work. A test that needs the groups, `HAVING count(*) > 100000`, cannot be moved, and took 72.8 ms.
*Why not the others:* A: for a test on a count, there is no WHERE version at all. B: one million rows is enough to see work: query 3 took almost twice as long. C: `\timing` shows fractions of a millisecond.

**9. C.** `count(DISTINCT ...)` must know whether it has seen a value before, so PostgreSQL sorts the ids of each state and counts the changes. Sorting 99,441 values is far more work than adding 1 per row: about 12 times as long here.
*Why not the others:* A: both columns are in the same table, on the same disk. B: it reads each row once; the extra work is remembering and sorting. D: psql sends one query at a time and waits for its answer.

**10. A.** An average over one item is the price of that item. Sorted by average price, the sellers of single expensive items would come first (6,729.00, then 6,499.00 reais). `HAVING count(*) >= 100` keeps only the 239 sellers with at least 100 items, so the average says something about a shop.
*Why not the others:* B: `avg` works on one row as well. C: the top three would be sellers with one item each. D: LIMIT works without HAVING; it would still keep 10 rows, only the wrong ones.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress) next to your quiz-before score.

Next: the [interview questions](#interview-questions).

### Answers: interview questions

Read these only after you have answered out loud. The words in **bold** are the proper technical terms: use them in a real interview. The plain explanation next to each one is for you, so you understand what you are saying.

#### 1. What is the difference between WHERE and HAVING?

- **WHERE filters rows** before grouping; **HAVING filters groups** after GROUP BY and the aggregates have been computed.
- So WHERE **cannot use aggregate functions** (`WHERE count(*) > 10` is an error: the groups do not exist yet), and HAVING usually does (`HAVING count(*) > 10`).
- Example from the shop: "of the card payments (WHERE `payment_type = 'credit_card'`), which numbers of monthly parts are used more than 5,000 times (HAVING `count(*) > 5000`)?"
- **Put row conditions in WHERE**, even when HAVING would give the same answer: fewer rows reach the grouping, and the intent is clear. PostgreSQL moves an aggregate-free HAVING condition into WHERE by itself (we timed 41.4 ms against 40.0 ms on a million rows, identical plans), but you should not rely on every engine doing it.
- HAVING without GROUP BY treats the whole table as one group: rare, but legal.
- Follow-ups: an alias from SELECT is not visible in HAVING in PostgreSQL or standard SQL (MySQL allows it); window functions (a later topic) are computed after HAVING, so you cannot filter on them in HAVING either: wrap the query in a subquery (a query inside another query), or use QUALIFY (a clause some databases have for exactly this) where it exists.

#### 2. What is the difference between COUNT(\*), COUNT(column) and COUNT(DISTINCT column)?

- **`COUNT(*)`** counts rows, whatever is in them: 99,441 orders.
- **`COUNT(column)`** counts the rows where that column is **not NULL**: 96,476 orders have a delivery date. All aggregates except `COUNT(*)` skip NULLs, so `AVG(x)` divides by `COUNT(x)`, not by the number of rows.
- **`COUNT(DISTINCT column)`** counts the different non-NULL values: 96,096 different people (`customer_unique_id`) among 99,441 customer ids.
- **`COUNT(1)`** is the same as `COUNT(*)`: 1 is never NULL. No speed difference in modern engines.
- **Cost:** `COUNT(DISTINCT)` must sort every value it sees, or put it into a hash table (a lookup table that says quickly whether a value was seen before); per state it took 233.6 ms against 20.0 ms for `COUNT(*)` on the same rows. On huge tables, engines offer approximate distinct counts (**HyperLogLog**, a method that estimates the number of different values from a small summary; `approx_count_distinct`), which use little memory and accept a small, known error.
- Traps: `COUNT(DISTINCT a, b)` is not supported everywhere (count distinct pairs with a subquery instead); counting after a join can count one thing many times ('Joins and their traps').

#### 3. In which order does a database run the parts of a SELECT query? Why can't you use an alias from SELECT in WHERE?

- The **logical order**: **FROM** (and joins) → **WHERE** → **GROUP BY** → **HAVING** → **SELECT** (expressions, aliases; window functions here) → **DISTINCT** → **ORDER BY** → **LIMIT / OFFSET**.
- An alias is created in SELECT, which comes after WHERE, GROUP BY and HAVING. So `WHERE total > 6000` fails with `column "total" does not exist`, and the fix is to repeat the expression, or to compute it in a subquery or CTE (a named step, a later topic) and filter outside.
- The same order explains the other classics: aggregates are not allowed in WHERE (no groups yet); a non-grouped column cannot be selected after GROUP BY (one row per group, many values); with SELECT DISTINCT you cannot ORDER BY a column that is not selected; but the alias *is* allowed in ORDER BY, which comes after SELECT.
- Dialects (versions of SQL in different databases) bend it: PostgreSQL allows an output alias in GROUP BY, MySQL in HAVING, Snowflake and DuckDB allow aliases almost everywhere, including WHERE.
- **Logical is not physical.** The optimizer (the part of the database that plans the work) can reorder work as long as the result is the same: push filters down, run scans in parallel, use an index to avoid sorting. `EXPLAIN` (the command that prints the plan) shows the physical plan.

#### 4. How do you divide safely in SQL?

- **Integer division:** in PostgreSQL, SQL Server and SQLite, `int / int` is an integer, truncated toward zero: `5 / 2 = 2`, `-7 / 2 = -3`. `COUNT` returns an integer type, so `count(a) / count(*)` is usually 0. Fix: make one side decimal before dividing, `100.0 * count(a) / count(*)` or `count(a)::numeric / count(*)` (`CAST(... AS numeric)` in standard SQL). Order matters: `count(a) / count(*) * 100` is still 0, because the division runs first. (MySQL's `/` returns a decimal, and it has `DIV` for integer division: know your dialect.)
- **Division by zero** raises an error in PostgreSQL and stops the whole query. Fix: `x / NULLIF(y, 0)`, which returns NULL where y is 0. `NULLIF(a, b)` is NULL if a = b, otherwise a. Aggregates skip the NULLs, or wrap with `COALESCE(..., 0)` (replace NULL by 0) if the business wants 0 there. Our shop: 2 of 103,886 payments have 0 instalments; with NULLIF the average instalment is 79.57.
- **Ratios of sums, not averages of ratios:** "revenue per order" is `sum(price) / count(DISTINCT order_id)`, which is not the same as the average of per-order ratios. Round at the end, with `round(x, 2)`, and keep money in `numeric`.

#### 5. Write a query: the five states with the most different customers, among states with at least 1,000 of them. Then: why could the "top 5" differ between two runs?

```sql
SELECT customer_state,
       count(DISTINCT customer_unique_id) AS people
FROM customers
GROUP BY customer_state
HAVING count(DISTINCT customer_unique_id) >= 1000
ORDER BY people DESC, customer_state   -- the state's name breaks ties
LIMIT 5;
```

On our data: SP 40,302, RJ 12,384, MG 11,259, RS 5,277, PR 4,882.

- Say why each clause is there: `count(DISTINCT customer_unique_id)` because `customer_id` is new for every order; HAVING because the condition is on a group; the alias in ORDER BY works because ORDER BY runs after SELECT; it does not work in HAVING, so the aggregate is repeated.
- **Why the top 5 can differ:** if two states have the same count, the order between them is not defined, so the fifth place can change between runs, versions or machines. Add a unique **tie-breaker** to ORDER BY. And a LIMIT without ORDER BY returns any five rows. If the business wants all states tied for fifth place, that is a ranking question for window functions (`RANK()`), a later topic.
- A good habit in an interview: ask a **clarifying question** first ("customers as people or as accounts?", "what if two states tie?").

---

<!-- nav:start -->
**Previous:** [010 · Meet the data: load the shop into Postgres](010-meet-the-data-load-the-shop-into-postgres.md) · **Next:** [012 · Joins and their traps](012-joins-and-their-traps.md) · [Phase 01: The shop's database](README.md) · [Roadmap](../../ROADMAP.md)

**Next milestone:** *Your first model predicts which orders will arrive late.* (The first model, end to end, in 11 iterations)
<!-- nav:end -->
