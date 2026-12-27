# 138 · Kimball, Inmon and Data Vault

`DE` · `Scratch` · [Phase 12: Tables built for questions](README.md) · 30 minutes

**Goal:** take one small slice of the real shop (390 people, 399 orders, 442 order items, with two people who moved to another state) and model it three times, in the three well-known schools of warehouse design: Ralph Kimball's star schemas with shared dimensions, Bill Inmon's normalized enterprise warehouse that feeds data marts, and Dan Linstedt's Data Vault of hubs, links and satellites. Load the slice into each, ask the same two questions of each, and count what each one costs: tables, rows, joins, lines of SQL, time, and how many existing rows must change when a new source arrives or a customer moves. Then write the heart of a Data Vault loader yourself.

**You will learn:** what each school builds and in which order (bottom-up against top-down against "load everything raw, shape it later"); Kimball's bus matrix, conformed dimensions, data marts and drill-across; Inmon's corporate information factory and his four words for a warehouse; the three tables of a Data Vault, with hash keys, hash diffs, load dates and record sources, and why the vault is easy to load and audit but harder to query; the point-in-time and bridge tables of Data Vault 2.0; two lesser-known schools in a sentence each (activity schema and anchor modeling); and how to choose, with numbers of your own.

**Words you need first:**

- **Terminal:** the text window where you type commands. All commands on this page run in the project folder, `~/orbit`.
- **Table, row, column, key:** a table holds data in rows (records) and columns (kinds of values); a **primary key** names exactly one row, and a **foreign key** points to the key of another table ('Keys and normal forms').
- **Third normal form (3NF):** tables split until every fact is stored once, in the table of the thing it describes: "every column tells a fact about the key, the whole key and nothing but the key" ('Keys and normal forms').
- **Natural key, surrogate key:** a key that exists in the business (an order number) / a number the database makes up only to name a row ('Keys and normal forms').
- **Fact table, dimension table, grain:** a fact table has one row per event (one order item) with numbers to add up; a dimension table describes the who, what and when (a customer, a product, a date); the grain is what one row stands for ('Joins and their traps', 'Grain, facts and dimensions').
- **Star schema:** one fact table in the middle, joined to its dimension tables around it ('A star schema for the shop').
- **Type 2 history:** a dimension that keeps every version of a row, each with the dates it was valid (`valid_from`, `valid_to`), so that old orders keep the old city ('History: slowly changing dimensions').
- **Fan-out:** a join that repeats rows, because a key appears several times on both sides; sums over it count things twice ('Joins and their traps').
- **md5, hash:** a function that turns any text into a fixed-length code, here 32 characters; the same text always gives the same code ('Duplicates and upserts').
- **DuckDB:** a database that runs inside a Python program, without a server, and speaks almost the same SQL as PostgreSQL ('pandas, Polars and DuckDB').
- **Idempotent:** safe to run twice: a second run leaves what one run leaves ('Idempotency: safe to run twice').

> **From Sam, finance:** Two offers are on my desk. A consultancy wants six months to build us a "Data Vault", because it is "easy to load and easy to audit"; our own team says a star schema is enough and takes a few weeks. Next month the new loyalty app starts sending us its data as well. Before I sign anything, show me the three well-known ways of building a warehouse on our own data: how many tables each needs, how hard the everyday questions become, and what each one costs us when a new source arrives.

## How to use this page

Everything for this iteration is on this one page. Work from top to bottom, and do not look at the answers before you have answered.

| Step | What you do | Time |
|---|---|---|
| [Quiz before](#quiz-before) | Answer 10 questions about earlier iterations, then check them | 5 min |
| [Theory](#theory) | The three schools on one slice of the shop, the same two questions, what a change costs | 5 min |
| [Practice](#practice) | Build the three models, fill four gaps of a Data Vault loader, run the whole shop | 10 min |
| [Quiz after](#quiz-after) | Answer 10 questions about what you did, then check them | 5 min |
| [Interview questions](#interview-questions) | Answer two out loud, then compare with the model answers | 5 min |
| [Finish](#finish) | Write down your scores and what you measured, and save your work | 2 min |
| [Answers](#answers) | All the answers, at the end of the page | |

## Quiz before

All 10 questions come back to what earlier iterations taught. Two come from 'Keys and normal forms' (Inmon's warehouse is built on it), three from 'Duplicates and upserts' (hashes and loading batches, which a Data Vault lives on), one each from 'Window functions: comparing rows in time' (the versions of an address are found with LAG), 'CTEs, subqueries and views' and 'Drill: model five businesses'. Two come from further back: loading a day safely ('Idempotency: safe to run twice') and why analytical questions run faster in a column store ('Row store or column store?'). Each one is marked *review* with the iteration it comes from. Write your answer on the **Your answer** line under each question, or run `uv run python scripts/quiz.py 138` to answer by clicking. Answer all 10 first, and only then check them in [Answers: quiz before](#answers-quiz-before) at the end of this page.

A few words used below: a **table** holds data in rows and columns; a **key** is the column whose value names one row; a **join** puts the rows of two tables side by side, following a condition; a **batch** is a group of new rows loaded together.

**1.** *(review: 'Keys and normal forms')* The **Boyce–Codd normal form** (BCNF) is a little stricter than the third normal form (3NF). What exactly does it drop?

- A. The rule that every cell holds one value, not a list
- B. The exception for prime columns (columns that belong to some candidate key): in BCNF the left side of every rule must be a superkey, with no exception
- C. The need for a primary key in every table
- D. The foreign keys between the tables

**Your answer:**

**2.** *(review: 'Keys and normal forms')* The big sheet (one row per order item) is cut into two parts that share only the column `seller_city`: one part without the seller's id, and the part (`seller_id`, `seller_city`, `seller_state`). Joined back on `seller_city`, 3 items turned into 9 rows. Why?

- A. `seller_city` has NULLs in it
- B. The join back was a `LEFT JOIN`
- C. `seller_city` is not a key of either part, so every item of a city meets every seller of that city
- D. The two parts were not sorted in the same order

**Your answer:**

**3.** *(review: 'Duplicates and upserts')* `MERGE` (the command that compares a batch with a table and inserts, updates or deletes row by row) has a case `WHEN NOT MATCHED BY SOURCE`. Which rows does that case act on?

- A. The rows of the batch whose key the table does not have yet
- B. The rows of the table whose key the batch does not have, for example to delete them or mark them as gone
- C. The rows that are in both and have changed
- D. The rows whose key is NULL

**Your answer:**

**4.** *(review: 'Duplicates and upserts')* A row hash uses md5, which has 128 bits. For a hash of b bits and n rows, the chance that two different rows get the same hash (a **collision**) is about n² / 2^(b+1). What did this give for the 99,441 orders, and what does it mean?

- A. About 1.5 × 10⁻²⁹: far less likely than a disk error, so md5 is safe for spotting changes in our own data (though not against an attacker who builds collisions on purpose)
- B. About 1 in 100: every match must be checked by hand
- C. Exactly 0: md5 can never give two inputs the same code
- D. About 1 in 2: never use md5 for rows

**Your answer:**

**5.** *(review: 'Duplicates and upserts')* An upsert (insert new keys, update existing ones) stops with the error `ON CONFLICT DO UPDATE command cannot affect row a second time`. What is wrong?

- A. The table has no primary key
- B. Another program holds a lock on the table
- C. The batch holds the same key twice, and one command may change a row only once: remove the duplicates from the batch first
- D. The new values are equal to the old ones

**Your answer:**

**6.** *(review: 'Idempotency: safe to run twice')* A job loads one day of orders into a PostgreSQL table. A re-run must be safe even when the day's data has lost a row since the last run (an item was removed). What did that page recommend?

- A. A plain `INSERT` of the day's rows
- B. An upsert, `INSERT ... ON CONFLICT DO UPDATE`
- C. `TRUNCATE` the whole table, then load the day
- D. "Replace the day": `DELETE` the day's rows and `INSERT` them again, in one transaction

**Your answer:**

**7.** *(review: 'CTEs, subqueries and views')* What is the difference between a **view** and a **materialized view**?

- A. A view is faster to read, because it stores its rows
- B. A view stores no rows and runs its query again on every read; a materialized view stores the result, which is fast to read but only as fresh as its last refresh
- C. A materialized view can be read by only one connection
- D. There is none: the two names mean the same thing

**Your answer:**

**8.** *(review: 'Row store or column store?')* "Trips and money per day" over 7.7 million rides read 1,061 MB in PostgreSQL, but only 32.3 MB of the 103.5 MB Parquet file in DuckDB. Where does the difference come from?

- A. A column store keeps the values of each column together and compressed, so the query reads only the two columns it names; a row store reads whole rows
- B. DuckDB skipped half of the rides
- C. PostgreSQL stores every ride twice
- D. DuckDB kept the file on the graphics card

**Your answer:**

**9.** *(review: 'Drill: model five businesses')* Stays are stored as **half-open intervals** `[from, to)`: the start is included, the end is not. Which condition says that two stays a and b overlap?

- A. `a.from <= b.to AND b.from <= a.to`
- B. `a.from = b.from`
- C. `a.to < b.from`
- D. `a.from < b.to AND b.from < a.to`

**Your answer:**

**10.** *(review: 'Window functions: comparing rows in time')* For each order of a person, `lag(customer_city) OVER (PARTITION BY customer_unique_id ORDER BY order_purchase_timestamp)` gives the city of that person's previous order. What does it give on the person's first order?

- A. The city of the last order of the person before in the table
- B. The same city as the current row
- C. An error
- D. NULL, because the person's group has no row before it (unless a third argument gives a default)

**Your answer:**

**Done?** Check yourself in [Answers: quiz before](#answers-quiz-before), then come back and read the theory.

## Theory

Three schools of building a warehouse, one slice of the shop modeled in each, the same two questions asked of all three, and what each one pays when something changes. Every new word is explained the first time it appears. Every number comes from the lab script of the practice, run on this server; the commands and all outputs are in [`labs/138-kimball-inmon-and-data-vault/results.md`](../../labs/138-kimball-inmon-and-data-vault/results.md).

### 1. Three schools, one question

A **data warehouse** is a database built for answering questions about the business, fed by copies from the systems that run it (the shop's checkout, the loyalty app, the payments provider). Those systems are called **source systems**, or sources. Every warehouse must decide three things: in which shape the data is stored, in which order the pieces are built, and how history is kept. Three answers became famous, each named after the person who described it:

| School | Who, and the book | The idea in one sentence |
|---|---|---|
| **Kimball** | Ralph Kimball, *The Data Warehouse Toolkit* (Wiley, 1996; the third edition with Margy Ross, 2013, is the paper of this phase) | Build star schemas, one business process at a time, and make them fit together by sharing the same dimensions. |
| **Inmon** | Bill Inmon, *Building the Data Warehouse* (first edition 1992); *Corporate Information Factory* (Wiley, 1998, with Claudia Imhoff and Ryan Sousa) | First build one integrated warehouse of the whole company in third normal form; then cut data marts for each group of users out of it. |
| **Data Vault** | Dan Linstedt, who designed it in the 1990s and published it in 2000; Data Vault 2.0 came in 2013, with the book *Building a Scalable Data Warehouse with Data Vault 2.0* (Linstedt and Michael Olschimke, Morgan Kaufmann, 2015) | Load every source raw into three kinds of very simple tables (hubs, links, satellites), insert-only, with a record of where and when each row came from; shape it for users later. |

An everyday picture: three ways of running a big library. Kimball opens one reading room per subject first, all using the same catalog cards, and adds rooms as readers ask. Inmon first builds the central archive, where every book is described once, and opens reading rooms that are filled only from the archive. Data Vault keeps every delivery exactly as it arrived, stamped with the date and the sender, in a warehouse of boxes that is easy to fill and to check, and builds the reading rooms on top.

### 2. The slice we model

To compare the schools fairly, we model the same data in each: everyone in the shop whose `customer_unique_id` (the id of a person; Olist gives a new `customer_id` to every order) starts with the letters `2c`. That is **390 people, 399 orders, 442 order items, 383 products and 408 payments**, from January 2017 to August 2018. Each order carries the address the customer gave for it, so a person's moves show up in the data. Two people in the slice moved to another state, and they make history real:

| Person | Order | Address on the order | Price |
|---|---|---|---|
| `2c45ab66...` | 2017-12-18 | amambai, MS (Mato Grosso do Sul) | 169.90 |
| `2c45ab66...` | 2018-08-02 | santa maria, RS (Rio Grande do Sul) | 22.00 |
| `2c6a9147...` | 2017-11-06 | ponta grossa, PR (Paraná) | 44.90 |
| `2c6a9147...` | 2018-01-16 | navegantes, SC (Santa Catarina) | 324.00 |

A new **version** of a person's address starts whenever an order carries an address different from the person's previous order. The slice has **393 versions for 390 people** (the two movers have two each, and one person changed only the zip code). All three models must store these 393 versions, and they all did.

Two questions are asked of every model:

- **Q1 (history):** the revenue of the items (the sum of `price`) per customer state **at the time of the order**. The amambai order must count for MS, even though the person lives in RS now.
- **Q2 (now, with products):** the five product categories with the most revenue, counting the orders of the people who live in São Paulo state (SP) **today**.

### 3. Kimball: stars that share their dimensions

Kimball's method builds a **dimensional model**: star schemas, each a fact table with dimension tables around it, designed in four steps (choose the business process, declare the grain, choose the dimensions, choose the facts), from chapter 3 of the paper of this phase. What makes many stars one warehouse is the **bus architecture**:

- A **business process** is an activity of the business that leaves a record each time it happens: take an order, pay, deliver, review. Each one gets its own fact table.
- A **conformed dimension** is one dimension that several fact tables share, with the same keys, the same columns and the same meaning. The Kimball Group defines them as "common, standardized, master dimensions that are managed once" in the loading system. If "customer" and "date" are conformed, every fact table can be cut by the same customer state and the same month, and the numbers agree.
- The **bus matrix** is the plan of the whole warehouse on one page: "the rows of the matrix are business processes and the columns are dimensions" (Kimball Group). A mark says that the process uses that dimension. For the shop:

| Business process (fact table) | Date | Customer | Product | Seller | Payment type |
|---|---|---|---|---|---|
| Take an order (one row per order item) | ✓ | ✓ | ✓ | ✓ | |
| Pay (one row per payment) | ✓ | ✓ | | | ✓ |
| Deliver (one row per order, with the dates of each step) | ✓ | ✓ | | ✓ | |
| Review (one row per review) | ✓ | ✓ | | | |
| Loyalty app (one row per sign-up), next month | ✓ | ✓ | | | |

  Read it down a column: Date and Customer are used by every process, so they must be conformed first. Read it along a row: the columns with a mark are the dimensions of that fact table.
- A **data mart** is the set of tables one group of users queries, for example "sales" (the order-item star) or "finance" (the payment star). In Kimball's design the marts *are* the warehouse: built one at a time, bottom-up, and held together by the conformed dimensions. The name for the word "bus" comes from computers: a common connector into which any card can plug.

**What we built:** the schema `kimball` holds **5 tables**: `dim_date` (one row per day, 591 rows), `dim_customer` (type 2: 393 versions, each with its own surrogate key `customer_key`, `valid_from`, `valid_to` and a current flag), `dim_product` (383 rows; the English category name copied in, and a missing name replaced by the Portuguese one or `unknown`, once, at load time), `fact_order_item` (442 rows) and `fact_payment` (408 rows). 2,217 rows in all.

Loading `fact_order_item` needs **lookups**: for each item, the `customer_key` of the version that was valid at the moment of the order, and the `product_key`. Its load statement has 3 joins. So the dimensions must be loaded before the facts.

**Drill-across**, the reason conformed dimensions exist. "Per year, the items with freight against the money paid" needs two fact tables. The right way sums each fact table on its own by the shared date dimension and joins the two small results on the year:

```
2017: items + freight    30,183.22   paid    30,661.77
2018: items + freight    34,263.52   paid    34,263.51
joining the two facts directly on order_id instead: items + freight = 65,783.22 (fan-out)
```

The direct join of two facts repeats every item once per payment of its order (fan-out, 'Joins and their traps'), and inflates the total by 1,336.48. The gaps that remain are real: in 2017, three orders without items (two `unavailable`, one `canceled`) were paid 478.55; in 2018, one order differs by one cent.

### 4. Inmon: one integrated warehouse first, marts cut from it

Bill Inmon defined a data warehouse with four words: **subject-oriented** (organized around the subjects of the company, such as customers and products, not around one application), **integrated** (one customer is one customer, whichever system mentions her), **time-variant** (it keeps history) and **non-volatile** (loaded and read, not edited like the checkout's tables).

His **corporate information factory** (CIF) is the plan around that warehouse: the sources feed, through a loading step, one **enterprise data warehouse** (EDW) in third normal form; from it, **dependent data marts** are built for each group of users, often as stars. "Dependent" means that a mart is filled only from the warehouse, never straight from a source. That order is called **top-down**: the integrated model of the whole company comes first, the marts after. Kimball's order is **bottom-up**: the first mart comes first.

**What we built:** the schema `inmon` holds **7 tables**, each fact stored once (the method of 'Keys and normal forms'): `customer` (390 people), `customer_address` (393 versions, the history in its own table), `sales_order` (399), `order_item` (442), `product` (383), `category` (71, the translation of category names) and `payment` (408). 2,486 rows. The schema `inmon_mart` then holds a dependent mart built **only from those 7 tables**: `dim_customer`, `dim_product`, `fact_order_item`. The script compared it with Kimball's star: **0 rows differ** in each of the three tables. The marts of both schools can be the same star; what differs is where they come from and what sits under them.

### 5. Data Vault: hubs, links and satellites

A Data Vault splits every source into three kinds of table, each with one job:

- A **hub** holds the **business keys** of one thing (the ids the business itself uses, such as `order_id` or `customer_unique_id`), one row per key, ever: the hash key, the key, the **load date** (`load_dts`, when the key first reached the warehouse) and the **record source** (which system it came from, such as `shop.orders`). No descriptions. `hub_customer` has 390 rows.
- A **link** holds a relationship between hubs, one row per combination of keys: "order `73c21d26...` was placed by person `2c45ab66...`". Links can join any number of hubs, and every relationship is stored the same way, which makes a one-to-many relationship that later becomes many-to-many no problem. `link_order_customer` has 399 rows; `link_order_item` (order, product, and the item's number 1, 2, 3 inside the order) has 442.
- A **satellite** holds the descriptions of one hub or link, with their history: one row per version, keyed by (parent hash key, `load_dts`). Satellites are **insert-only**: a row is never updated or deleted. `sat_customer_address` has the 393 versions; the end of a version is not stored, it is the `load_dts` of the next row.

Our vault has **11 tables**: 3 hubs, 2 links, 5 satellites (address, order, order item, product, and a "multi-active" satellite of payments, whose key also has the payment's number because an order can have several payments at once) and one **reference table**, the 71 category names (a short list of codes that needs no hub). 4,109 rows, nearly twice the star's 2,217.

**Hash keys.** Data Vault 2.0 replaced the running numbers of the first version with **hash keys**: the md5 of the cleaned business key. Cleaning means turning it into text, removing spaces at both ends and using upper case, so that `' 2c45ab66 '` and `'2C45AB66'` are the same person. For a link, the cleaned keys are joined with a separator first:

```
hash key of a hub row   = md5( upper(trim(customer_unique_id)) )
hash key of a link row  = md5( upper(trim(order_id)) || '||' || upper(trim(customer_unique_id)) )
```

Read the first line out loud: "the hash key is the md5 of the person's id, trimmed and in capitals". Worked example from the slice: the person `2c45ab66a3dae52960147e76a35740ff` gets the hash key `6835ea1778e31d21f9b37b1c9933e628` in DuckDB, and Python's `hashlib` gives the same 32 characters. The separator `||` matters: without it, the keys ("AB", "C") and ("A", "BC") would give the same text "ABC". Why bother: a loader can compute the key of any hub, link or satellite row **from the source row alone**, without looking up a number in another table. So all tables of a batch can load at the same time, from different machines, in any order. In the lab, the load of Kimball's fact table needed 3 joins; the loads of the vault's item link and item satellite needed 0.

**Hash diff.** A satellite row also carries a **hash diff**: the md5 of all its descriptive columns joined with `||` (a missing value written as empty text). A loader compares it with the hash diff of the newest stored row of the same key: equal means nothing changed, so nothing is inserted. That is what makes loading idempotent: the lab loaded the slice in 20 monthly batches (4,038 rows), then loaded the last month again, and the second load **inserted 0 rows**.

**Easy to load and audit.** Every row says when it arrived and from where, and nothing is ever overwritten, so the vault can answer "what did we know about this customer on 1 January, and which system told us?" for any day. A new source adds new tables next to the old ones (part 7). This is why banks and insurers, with many sources and auditors, like it.

**Harder to query.** The answer to any question is spread over hubs, links and satellites, and the satellites store only start dates. So every query must find "the newest row" or "the row valid at that moment" in each satellite it touches, which is the work a star did once, at load time. Part 6 measures it.

**Raw vault, business vault, and the two helper tables of question DE 111.** The tables loaded straight from the sources form the **raw vault**. Tables computed from it, still in vault form, form the **business vault**. Two of them exist only to make queries easier:

- A **point-in-time table** (PIT table) has, for each hub key and each snapshot date (for example every day), the `load_dts` of the row valid then in each of the hub's satellites. A query then joins each satellite on equality (key and that `load_dts`), instead of computing versions with ranges. Example: for person `2c45ab66...` and the snapshot date 2018-01-01, the PIT row says "address row loaded 2017-12-18 12:06:57"; for 2018-09-01 it says "2018-08-02 12:05:57".
- A **bridge table** stores the hash keys of a path through several hubs and links that queries walk often, already joined: for example one row per order item with its order, customer and product hash keys. It saves the joins through the links.

Users rarely query the vault itself: on top of it sit **information marts**, usually stars, built from the vault. So in practice a Data Vault is a loading and history layer under Kimball-style marts.

### 6. The same two questions, side by side

Here is Q1 in each model. The star:

```sql
SELECT c.state, sum(f.price) AS revenue
FROM kimball.fact_order_item f
JOIN kimball.dim_customer c ON c.customer_key = f.customer_key
GROUP BY c.state
ORDER BY revenue DESC, c.state
```

The fact row already points to the right version of the customer: the lookup was done once, at load time. Inmon's warehouse must find the version with a range condition (a point-in-time join):

```sql
SELECT a.state, sum(i.price) AS revenue
FROM inmon.order_item i
JOIN inmon.sales_order o ON o.order_id = i.order_id
JOIN inmon.customer_address a ON a.customer_unique_id = o.customer_unique_id
     AND o.purchased_at >= a.valid_from AND o.purchased_at < a.valid_to
GROUP BY a.state
ORDER BY revenue DESC, a.state
```

The vault must also compute the end of each version (the `load_dts` of the next row, with LEAD, the window function that reads the next row), and walk two links:

```sql
WITH address AS (
    SELECT hk_customer, state, load_dts AS valid_from,
           lead(load_dts, 1, TIMESTAMP '9999-12-31') OVER (
               PARTITION BY hk_customer ORDER BY load_dts) AS valid_to
    FROM dv.sat_customer_address
)
SELECT a.state, sum(si.price) AS revenue
FROM dv.link_order_item li
JOIN dv.sat_order_item si ON si.hk_order_item = li.hk_order_item
JOIN dv.link_order_customer lc ON lc.hk_order = li.hk_order
JOIN dv.sat_order so ON so.hk_order = li.hk_order
JOIN address a ON a.hk_customer = lc.hk_customer
     AND so.purchased_at >= a.valid_from AND so.purchased_at < a.valid_to
GROUP BY a.state
ORDER BY revenue DESC, a.state
```

Notice what the vault query does not read: the hubs. The links already hold the hash keys; a hub is needed only to print a business key. All three gave the same answer (SP 22,331.53, RJ 7,639.14, RS 4,393.58, ...), and so did Q2 (computers 3,399.99, watches_gifts 1,794.79, ...). What they cost:

| Query | Lines | Joins | Tables | Median ms, slice | Median ms, whole shop |
|---|---|---|---|---|---|
| Q1 Kimball | 5 | 1 | 2 | 2.9 to 3.8 | 29.8 to 32.9 |
| Q1 Inmon | 7 | 2 | 3 | 4.3 to 5.5 | 62.6 to 74.4 |
| Q1 Data Vault | 15 | 4 | 5 | 9.4 to 9.9 | 172.2 to 203.7 |
| Q2 Kimball | 10 | 3 | 3 | 4.8 | 40.3 to 54.2 |
| Q2 Inmon | 12 | 4 | 5 | 6.4 to 7.1 | 60.8 to 71.4 |
| Q2 Data Vault | 19 | 5 | 6 | 9.0 to 9.4 | 163.1 to 234.3 |

(Each time is a median of 7 runs in DuckDB; the range is over three runs of the script. "Whole shop" is the same script on all 99,441 orders, where the vault has 885,933 rows against the star's 346,616.) Q2 in the star needs a second copy of `dim_customer` to find each person's current row through `customer_unique_id`, because the fact row points to the version valid at the order; the vault finds "the newest row" with `DISTINCT ON` (keep the first row of each group, in the order of `ORDER BY`, from 'Duplicates and upserts'), and the Inmon warehouse with `valid_to = '9999-12-31'`. Q2 in Inmon and the vault also repeats, in every query, the cleanup of the category name that the star did once at load time (`coalesce(english name, Portuguese name, 'unknown')`).

History matters: asking Q1 by **today's** state instead of the state at the order moves 169.90 from MS to RS and 44.90 from PR to SC (MS 417.80 becomes 247.90). The two movers change four states' numbers.

### 7. When something changes

Sam's real question is what happens next month. The script made up a loyalty app (a seeded random script; the tiers are not real Olist data): it sends a tier (bronze, silver or gold) for 123 people, 120 known to the shop and 3 who joined the app but have never ordered. Then one person, `2c03157b...`, moves from Rio de Janeiro (RJ) to Campinas (SP). Each model recorded both changes in its own way, and the script counted what happened to tables and rows that **already existed**:

| Change | Kimball | Inmon | Data Vault |
|---|---|---|---|
| New source: tables created / altered | 0 / 1 (`dim_customer` gets a column) | 1 (`customer_loyalty`) / 1 (the mart's `dim_customer`) | 1 (`sat_customer_crm`) / 0 |
| New source: rows inserted / updated | 3 / **122** | 129 / **122** | 126 / **0** |
| A move: rows inserted / updated | 1 / 1 | 2 / 2 | 1 / 0 |

- **Kimball** altered a table every report reads, and updated 122 rows in place (all versions of the 120 known people; two of them have two versions). The 3 app-only people became dimension rows without any order. A tier that should keep its history would need type 2 versions too, and more rows.
- **Inmon** put the new fact where third normal form wants it, in a new table keyed by the person (the warehouse's existing rows were not touched), but first had to add the 3 new people to `customer`, because the warehouse is integrated: every person exists once. Then the mart had to change exactly like Kimball's star.
- **Data Vault** added a satellite with its own record source (`crm.loyalty`) and 3 hub rows: **nothing that existed changed**. The move was one inserted row, because the end of the old version is never stored.
- After both changes, both questions gave the same answers in all three models again. Q1 did not change (history kept); Q2 did, because the mover now counts for SP: `furniture_decor` went from 1,640.90 to 1,939.90.

On the whole shop the same changes updated **29,139** rows in Kimball and Inmon, and 0 in the vault.

### 8. Two more schools, in a sentence each

- **Activity schema:** one single table for everything the customers did, one row per activity, with the columns `activity_id`, `ts` (the time), `customer`, `activity` (a name such as `placed_order`, in the form verb_noun), `feature_json` (the details of that activity as JSON, a text format of names and values), `revenue_impact` and `link`. It was proposed by Ahmed Elsamadisi and used at his company, Narrator; the open specification is at version 2.0 ([activityschema.com](https://www.activityschema.com/)). Questions like "what did people do after their first order?" become filters on one table instead of joins between many.
- **Anchor modeling:** every attribute in a table of its own, so that the tables are mostly in the **sixth normal form** (each table holds a key and at most one other fact, with its history); its four building blocks are anchors (things and events), attributes (properties, with history), ties (relationships) and knots (shared lists of values, such as states). It was created in Sweden by Lars Rönnbäck, Olle Regardt and colleagues, first used in 2004, and published at the ER 2009 conference and in the journal *Data & Knowledge Engineering* in 2010 ([anchormodeling.com](https://www.anchormodeling.com/)). A new attribute is a new table, never a changed one, like a satellite carried to the extreme.

### 9. When each school fits

| Situation | Usually fits |
|---|---|
| One analytics team, a handful of sources, people writing SQL against the tables | **Kimball**: fewest joins, fastest questions, easy to explain |
| A large company that needs one agreed version of customers, products and accounts across many systems, with a team to maintain it | **Inmon** (an integrated 3NF core) with star marts on top |
| Many sources that change often, strict audit ("who told us what, and when?"), loads that must run in parallel | **Data Vault** as the loading and history layer, with star marts on top for users |
| Product analytics on event streams: journeys, funnels, "what happened next" | **Activity schema** (one wide event table) |
| A model that must change all the time without ever altering a table | **Anchor modeling** (rare in practice) |

The schools are not enemies. The most common real design is a **hybrid**: raw data kept as it came (a staging area or a raw vault), an integrated layer, and Kimball stars on top, because people and dashboards query stars best. Our shop builds Kimball stars directly ('A star schema for the shop'), because it has one source and one team; the lab shows what the vault would cost and buy.

### Key terms

| Term | Meaning |
|---|---|
| **Kimball** | Ralph Kimball's school: star schemas built one business process at a time (bottom-up), made to fit by conformed dimensions |
| **Inmon** | Bill Inmon's school: one integrated enterprise warehouse in third normal form first (top-down), data marts built from it |
| **Data Vault** | Dan Linstedt's school: every source loaded insert-only into hubs, links and satellites, with load dates and record sources |
| **Business process** | An activity that leaves a record each time it happens (take an order, pay); one fact table each |
| **Bus matrix** | The plan of a Kimball warehouse: business processes as rows, dimensions as columns, a mark where a process uses a dimension |
| **Bus architecture** | Kimball's way of making separate stars one warehouse: they plug into the same conformed dimensions |
| **Conformed dimension** | One dimension shared by several fact tables with the same keys and meaning, so their numbers can be compared |
| **Drill-across** | Combining two fact tables by summing each on its own by the shared dimensions, then joining the small results |
| **Data mart** | The tables that one group of users queries, usually a star |
| **Dependent data mart** | A mart filled only from the enterprise warehouse, never straight from a source (Inmon) |
| **Enterprise data warehouse (EDW)** | One integrated warehouse of the whole company; in Inmon's design, in third normal form |
| **Corporate information factory (CIF)** | Inmon's plan: sources, a loading step, the 3NF warehouse, and dependent marts |
| **Subject-oriented, integrated, time-variant, non-volatile** | Inmon's four words for a warehouse: organized by subjects, one version of each thing, keeps history, loaded not edited |
| **Top-down / bottom-up** | Building the integrated model first and the marts after (Inmon) / the first mart first (Kimball) |
| **Hub** | A Data Vault table with one row per business key: hash key, key, load date, record source |
| **Link** | A Data Vault table with one row per relationship between hubs, with its own hash key |
| **Satellite** | A Data Vault table of descriptions of a hub or link, one row per version, insert-only |
| **Multi-active satellite** | A satellite with several valid rows per key at once, such as several payments of one order |
| **Reference table** | A short list of codes in a vault (category names) that needs no hub |
| **Hash key** | The md5 of a cleaned business key (or keys joined with a separator), computed by any loader without a lookup |
| **Hash diff** | The md5 of a satellite row's descriptive columns; equal to the newest row's means nothing changed |
| **Load date (load_dts)** | When a row reached the warehouse |
| **Record source** | The system a row came from, such as shop.orders or crm.loyalty |
| **Raw vault / business vault** | The vault tables loaded straight from the sources / tables computed from them, still in vault form |
| **Point-in-time (PIT) table** | For each hub key and snapshot date, the load date of the valid row in each satellite, so queries join on equality |
| **Bridge table (Data Vault)** | The hash keys of a path through several hubs and links, stored already joined to save joins |
| **Information mart** | A mart, usually a star, built from a Data Vault for users |
| **Activity schema** | One table of customer activities (time, customer, activity name, details as JSON), by Ahmed Elsamadisi |
| **Anchor modeling** | A model with every attribute in its own table (mostly sixth normal form): anchors, attributes, ties, knots |
| **Sixth normal form (6NF)** | Each table holds a key and at most one other fact (with its history) |

### Common mistakes

- Calling the three schools rivals where one must win. The usual real warehouse mixes them: raw data kept as it came, an integrated layer, stars on top.
- Saying "Inmon means no stars". Inmon's marts are often stars; the difference is that they are filled from the 3NF warehouse. Our dependent mart equaled Kimball's star row for row.
- Letting users query the vault directly. Q1 took 15 lines and 4 joins against 5 lines and 1 join on the star, and about 6 times longer on the whole shop. Build information marts on top.
- Joining two fact tables directly on an order id. It fans out: 65,783.22 instead of 64,446.74. Drill across through conformed dimensions.
- Building marts whose "customer" or "date" mean different things. Then two dashboards disagree, which is what conformed dimensions prevent.
- Hashing a business key without cleaning it (spaces, case) or without a separator between parts: the same customer gets two hash keys, or two different link rows get one.
- Comparing a new satellite row with any stored row instead of the newest one: a customer who moves back to an old address would never get a new row.
- In a loader's `NOT EXISTS (... WHERE h.hk = md5(customer_unique_id))`, writing the batch's column without its table name: inside the subquery it means the hub's own column. Our first version kept 4 people of 390 in `hub_customer`, and both questions still gave the right answers, because they do not read the hubs. Check row counts against distinct business keys.
- Thinking that a vault removes the need for modeling. It postpones it: the stars, the cleanup and the "which version" logic still have to be built, on top.
- Choosing by fashion. Count, as this page does: sources, how often they change, audit needs, team size, and who writes the queries.

### Read more

- The paper of this phase: Ralph Kimball and Margy Ross, *The Data Warehouse Toolkit: The Definitive Guide to Dimensional Modeling*, third edition, Wiley, 2013. Chapters 1 and 3 are this phase's reading; the bus matrix and conformed dimensions come back in its case studies of one business after another.
- Kimball Group, [*Enterprise data warehouse bus matrix*](https://www.kimballgroup.com/data-warehouse-business-intelligence-resources/kimball-techniques/dimensional-modeling-techniques/enterprise-data-warehouse-bus-matrix/) and [*Kimball data warehouse bus architecture*](https://www.kimballgroup.com/data-warehouse-business-intelligence-resources/kimball-techniques/kimball-data-warehouse-bus-architecture/): the two short definitions quoted in theory part 3.
- Wikipedia, [*Bill Inmon*](https://en.wikipedia.org/wiki/Bill_Inmon): his books with their years, including *Building the Data Warehouse* and *Corporate Information Factory*.
- Wikipedia, [*Data vault modeling*](https://en.wikipedia.org/wiki/Data_vault_modeling): hubs, links, satellites, the history of the method, and the business vault.
- Dan Linstedt and Michael Olschimke, *Building a Scalable Data Warehouse with Data Vault 2.0*, Morgan Kaufmann, 2015: hash keys, PIT and bridge tables, in detail.
- [*Activity Schema 2.0*](https://github.com/ActivitySchema/ActivitySchema/blob/main/2.0.md): the specification, with every column of the activity table.
- Wikipedia, [*Anchor modeling*](https://en.wikipedia.org/wiki/Anchor_modeling), and [anchormodeling.com](https://www.anchormodeling.com/): the four building blocks and the papers.

## Practice

Everything runs in one **terminal** (the text window where you type commands), in the project folder: `cd ~/orbit`. No graphics card is needed. Steps 1 and 3 need the shop's database: `docker compose -f infra/docker-compose.yml ps` should show `orbit-postgres` as `healthy`. **Nothing in this practice changes the database**: the script only reads the shop's tables, and builds the three models in **DuckDB** (a database that runs inside the Python program) in memory, which disappears when the script ends. There is nothing to undo.

This is a **Scratch** iteration that opens something up: the script that builds and compares the three models is in [`labs/138-kimball-inmon-and-data-vault/`](../../labs/138-kimball-inmon-and-data-vault/), and the lines you write yourself are in [`gym/138-kimball-inmon-and-data-vault/`](../../gym/138-kimball-inmon-and-data-vault/) (the folder of tasks to solve, explained in [`gym/README.md`](../../gym/README.md)). There is no library that models a warehouse to compare with, so nothing goes into `src/scratch/`.

### 1. Build the three models and ask them the same questions (3 min)

```bash
uv run python labs/138-kimball-inmon-and-data-vault/three_models.py
```

[`three_models.py`](../../labs/138-kimball-inmon-and-data-vault/three_models.py) reads the slice (the 390 people whose id starts with `2c`) from PostgreSQL into **staging tables** (plain copies of the source, named `stg_*`), builds the star (schema `kimball`), the 3NF warehouse and its mart (`inmon`, `inmon_mart`) and the vault (`dv`), asks Q1 and Q2 of each, then applies the two changes of theory part 7. Its top explains every step and word. It took about 4 seconds. What it printed, shortened:

```
Slice '2c': 390 people, 399 orders, 442 items, 383 products, 408 payments
  Inmon's mart vs Kimball's star, dim_customer: 0 rows differ
  ...
  Data Vault: 20 monthly batches, 4,038 rows inserted in 2.8 s
  loading the last month (2018-08) again inserted 0 rows
  people: hub_customer 390 rows; address versions: sat_customer_address 393, dim_customer 393, inmon.customer_address 393
  hash key of 2c613e1d...: 9df283ad1421be8d30a83d1a4cc420b3 (Python hashlib agrees: True)

The three models
  model                  tables      rows
  kimball                     5     2,217   dim_customer 393, dim_date 591, dim_product 383, fact_order_item 442, fact_payment 408
  inmon                       7     2,486   category 71, customer 390, customer_address 393, order_item 442, payment 408, ...
  inmon_mart                  3     1,218   dim_customer 393, dim_product 383, fact_order_item 442
  dv                         11     4,109   hub_customer 390, hub_order 399, hub_product 383, link_order_customer 399, ...

  before the changes: Q1 (same in all three: True): SP 22,331.53, RJ 7,639.14, RS 4,393.58, MG 4,038.03, PR 3,311.33
  before the changes: Q2 (same in all three: True): computers 3,399.99, watches_gifts 1,794.79, furniture_decor 1,640.90, ...

  query        lines joins tables  median ms
  Q1 kimball       5     1      2       2.88
  Q1 dv           15     4      5       9.79
  ...
What the new source changed (tables created/altered, rows inserted/updated)
  model      tables created tables altered rows inserted rows updated
  kimball                 0              1             3          122
  inmon                   1              1           129          122
  dv                      1              0           126            0
```

What to look at:

- **The same answers from three shapes.** "same in all three: True" for both questions, before and after the changes. A model is a choice of shape, not of truth; if the answers differed, one of the models would be wrong.
- **The vault is the biggest** (11 tables, 4,109 rows) and the slowest to ask, but its loads never updated a row, and a second load of the same month added nothing (**idempotent**: safe to run twice).
- **Open the file next to the terminal** and find `QUESTIONS`: the six queries of theory part 6. Then find `insert_satellite()`: the loader's whole idea is in its last line, `WHERE coalesce(n.before, l.hash_diff) IS DISTINCT FROM n.hash_diff` (keep a row only when its hash diff differs from the row before it in the batch, or else from the newest stored row). `IS DISTINCT FROM` is "not equal", with NULL treated as a value ('NULL: the value that is not there').

### 2. Write the heart of a Data Vault loader (5 min)

Open [`gym/138-kimball-inmon-and-data-vault/task.py`](../../gym/138-kimball-inmon-and-data-vault/task.py). It works on Python lists of **dictionaries** (one `{column: value}` per row), with no database. Four places are marked `# YOUR CODE`:

1. **`hash_key(*parts)`**: clean each part (`str(p).strip().upper()`), join them with `||`, and return the md5 as 32 hexadecimal characters (`hashlib.md5(text.encode()).hexdigest()`). Two lines.
2. **`split_row(row, record_source)`**: one source row (an order with its customer's address) becomes four vault rows. The two hub rows are written; you build the link row (its hash key from the order id and the person's id, in that order) and the satellite row (with its hash diff). About 12 lines, mostly names.
3. **`load_satellite(sat, new_row, key)`**: append the row only if its hash diff differs from the **newest** stored row of the same key. Four lines.
4. **`current_view(sat, key)`**: for every key, the row with the largest `load_dts`: what the satellite says is true now. Four lines.

Then run the tests (**pytest** is the tool that runs tests and reports which ones fail):

```bash
uv run pytest gym/138-kimball-inmon-and-data-vault
```

Before you write anything, all 7 tests fail. They use the real mover `2c45ab66...` (Amambai, then Santa Maria) and expect the hash keys that DuckDB computed in the lab, so your Python must agree with the SQL. When you see `7 passed`, run the file itself:

```bash
uv run python gym/138-kimball-inmon-and-data-vault/task.py
```

It prints `hub_customer: 1 rows`, `hub_order: 3 rows`, `link_order_customer: 3 rows`, `sat_customer_address: 2 rows` (the third, made-up order from the same address added no version), the person's hash key `6835ea1778e31d21f9b37b1c9933e628`, where the person lives now (`santa maria`, `RS`), and where she lived on 2018-01-01 (`amambai`, `MS`), found by `as_of()`, which was written for you. Then compare your lines with [Answers: practice](#answers-practice).

### 3. The whole shop (2 min)

```bash
uv run python labs/138-kimball-inmon-and-data-vault/three_models.py --prefix ""
```

`--prefix ""` takes every person: 96,096 people, 99,441 orders, 112,650 items. It took 31.5 to 32.6 seconds and at most 1.5 GB of memory; 21 seconds of it is the vault, loaded in 25 monthly batches (885,862 rows). Look at the timing table:

```
  query        lines joins tables  median ms
  Q1 kimball       5     1      2      31.80
  Q1 inmon         7     2      3      69.11
  Q1 dv           15     4      5     182.53
  Q2 kimball      10     3      3      40.27
  Q2 inmon        12     4      5      60.76
  Q2 dv           19     5      6     163.07
```

Over three runs, Q1 took 29.8 to 32.9 ms on the star, 62.6 to 74.4 ms on the 3NF warehouse and 172.2 to 203.7 ms on the vault. The answers again agreed in all three; the made-up loyalty app now sends 29,064 people, and the star and the mart updated 29,139 rows for them, the vault 0. Your times will differ a little: other programs share the server.

### What you built

- A script that models one slice of the shop three ways, checks that they agree, and counts tables, rows, joins, lines, milliseconds and changed rows: [`labs/138-kimball-inmon-and-data-vault/three_models.py`](../../labs/138-kimball-inmon-and-data-vault/three_models.py), with every output in [`results.md`](../../labs/138-kimball-inmon-and-data-vault/results.md)
- The heart of a Data Vault loader, written by you: hash keys, splitting a source row into hub, link and satellite rows, insert-only satellites with hash diffs, and the current view rebuilt from a satellite: [`gym/138-kimball-inmon-and-data-vault/task.py`](../../gym/138-kimball-inmon-and-data-vault/task.py)
- An answer for Sam: on our data, a vault needs about twice the tables and rows of a star, its everyday questions need two to three times the lines and about six times the time, and it pays that back in loading: a new source or a move changes no existing row. With one main source and one team, a star is the better buy; if many sources and auditors arrive, a vault under the stars becomes worth its cost.

## Quiz after

These questions are about what you built and saw. Write your answer on the **Your answer** line under each question. Answer all 10 first, and only then check them in [Answers: quiz after](#answers-quiz-after) at the end of this page.

Reminder: a **star schema** is a fact table (events with numbers) joined to dimension tables (descriptions); **third normal form** stores every fact once; a Data Vault has **hubs** (business keys), **links** (relationships) and **satellites** (descriptions with history); the **slice** is the 390 people whose id starts with `2c`.

**1.** In Kimball's **bus matrix** for the shop, what are the rows, the columns and a mark?

- A. The rows are business processes (take an order, pay, deliver, review), the columns are dimensions (date, customer, product, seller); a mark says that the process uses that dimension
- B. The rows are tables, the columns are their columns
- C. The rows are customers, the columns are months
- D. The rows are source systems, the columns are the layers of the warehouse

**Your answer:**

**2.** The lab added the items (with freight) and the payments per year, from two fact tables. Joining the two facts directly on `order_id` gave 65,783.22 for items with freight, instead of 64,446.74. What is the right way, and why does it work?

- A. Use a `LEFT JOIN` instead of a `JOIN`
- B. Write `sum(DISTINCT price + freight_value)`
- C. Put both kinds of rows into one fact table
- D. Drill across: sum each fact table on its own by the shared (conformed) date dimension, then join the two small results on the year; the direct join repeats every item once per payment of its order (fan-out)

**Your answer:**

**3.** In Bill Inmon's **corporate information factory**, where do the data marts get their data, and what did the lab show?

- A. Straight from the shop's tables, each mart on its own
- B. From the Data Vault
- C. From the enterprise warehouse in third normal form, never straight from the sources; the lab's mart built that way equaled Kimball's star row for row (0 rows differed)
- D. From spreadsheets kept by the users

**Your answer:**

**4.** Why does a Data Vault 2.0 hub use the md5 of the business key (a **hash key**) instead of a running number?

- A. md5 is shorter than any id
- B. Any loader can compute it from the source row alone, without a lookup, so hubs, links and satellites can load at the same time; in the lab, the fact table's load needed 3 joins, the vault's item loads none
- C. md5 hides the customer's id for privacy
- D. A running number cannot be a primary key

**Your answer:**

**5.** Loading the last month into the vault a second time inserted 0 rows. Why?

- A. Hubs and links add only the keys they do not have yet, and a satellite adds a row only when its hash diff differs from the newest stored row of that key
- B. DuckDB refuses to run the same statement twice
- C. The second load deleted the first load's rows and wrote them again
- D. That month had no orders

**Your answer:**

**6.** The made-up loyalty app arrived as a new source. In the slice, what did it do to the tables and rows that already existed?

- A. Kimball altered `dim_customer` and updated 122 rows; Inmon added a table, then altered its mart and updated 122 rows there; the vault added one satellite and updated 0 rows
- B. Every model rebuilt all its tables
- C. The vault updated 122 rows, the star none
- D. Nothing in any model, because the source was made up

**Your answer:**

**7.** A customer moved (made up: from Rio de Janeiro to Campinas). What did the lab count?

- A. Every model updated all of that customer's orders
- B. Kimball changed nothing; the vault updated 2 rows
- C. Kimball: 1 row updated (the old version closed) and 1 inserted; Inmon: 2 and 2 (warehouse and mart); the vault: 1 row inserted and 0 updated
- D. Only the vault could store the move

**Your answer:**

**8.** On the whole shop, Q1 (revenue per state at the time of the order) took about 30 to 33 ms on the star and 172 to 204 ms on the vault, with 1 join against 4. Why is the vault harder to query?

- A. The vault has fewer rows
- B. The answer is spread over links and satellites that must all be joined, and satellites store only start dates, so the end of each version or "the newest row" is computed inside every query
- C. md5 values cannot be compared with `=`
- D. DuckDB has no window functions

**Your answer:**

**9.** What is a **point-in-time (PIT) table** in Data Vault 2.0?

- A. A copy of the vault taken every night
- B. A table of all dates, like the date dimension
- C. A helper table that stores, for each hub key and each snapshot date, the load date of the row valid then in each of the hub's satellites, so queries join on equality instead of computing versions
- D. The table of the first load dates of the hubs

**Your answer:**

**10.** What is the **activity schema**?

- A. One table per business process, joined by conformed dimensions
- B. A third normal form model with a history table per entity
- C. A model in which every attribute sits in a table of its own
- D. One table of everything the customers did, one row per activity, with its time, the customer, the activity's name and its details as JSON; proposed by Ahmed Elsamadisi

**Your answer:**

**Done?** Check yourself in [Answers: quiz after](#answers-quiz-after).

## Interview questions

After this iteration you can answer these. Pick two, say your answer out loud in under 2 minutes, then compare with the [model answers](#answers-interview-questions) at the end of this page.

A few words appear in almost every question:

- **Star schema:** a fact table of events with numbers, joined to dimension tables that describe them.
- **Third normal form (3NF):** tables split until every fact is stored once.
- **Data Vault:** hubs (one row per business key), links (one row per relationship), satellites (descriptions with history, insert-only).

### Data engineering

**1. Compare the Kimball, Inmon and Data Vault approaches.**

*Think of what each builds first, how each keeps history, what the lab counted (tables, joins, milliseconds, rows changed) and what usually sits on top.*

**2. What are conformed dimensions and a bus matrix? Why do they matter?**

*Think of the shop's processes as rows and the dimensions as columns, of two dashboards that must agree, and of the drill-across that fanned out.*

**3. In Data Vault 2.0, what are hash keys, PIT tables and bridge tables for?**

*Think of loading without lookups, of satellites that only store start dates, and of the joins a query walks again and again.*

**4. What is the activity schema, and when would you use it?**

*Think of one table of everything customers did, and of journeys like "what did people do after their first order?".*

**5. What is anchor modeling?**

*Think of every attribute in its own table, of the sixth normal form, and of a model that never alters a table.*

**6. Our company has one main source and three analysts. A consultant proposes a Data Vault. What do you answer?**

*Think of Sam's numbers: twice the tables, six times the query time, zero updated rows on change, and of what would change your mind.*

### From the question banks

The folder [questions/](../../questions/) holds three lists of interview questions, with an estimate of how often each one is asked: **AI** (AI engineering), **DE** (data engineering) and **ML** (machine learning engineering). The number is the question's number in its list. This iteration prepares you for the questions below. Ask yourself each one. The last column says where on this page the answer is.

| Bank | Question | Where the answer is |
|---|---|---|
| DE 84 | What are conformed dimensions and a bus matrix? | [Interview question 2](#answers-interview-questions), [Theory, part 3](#3-kimball-stars-that-share-their-dimensions) |
| DE 85 | Compare Data Vault with Kimball's dimensional modeling. | [Interview questions 1 and 6](#answers-interview-questions), [Theory, parts 5 to 7](#5-data-vault-hubs-links-and-satellites), [Practice, steps 1 and 3](#1-build-the-three-models-and-ask-them-the-same-questions-3-min) |
| DE 86 | Compare Kimball and Inmon. | [Interview question 1](#answers-interview-questions), [Theory, parts 3, 4 and 9](#4-inmon-one-integrated-warehouse-first-marts-cut-from-it) |
| DE 105 | What is the activity schema? | [Interview question 4](#answers-interview-questions), [Theory, part 8](#8-two-more-schools-in-a-sentence-each) |
| DE 111 | Data Vault 2.0: hash keys, point-in-time tables, bridge tables. | [Interview question 3](#answers-interview-questions), [Theory, part 5](#5-data-vault-hubs-links-and-satellites), [Practice, step 2](#2-write-the-heart-of-a-data-vault-loader-5-min) |
| DE 112 | What is anchor modeling? | [Interview question 5](#answers-interview-questions), [Theory, part 8](#8-two-more-schools-in-a-sentence-each) |

## Finish

1. Add a row for this iteration to the [progress table](../README.md#progress), with your two quiz scores and the date, for example:

```
| 138 | [Kimball, Inmon and Data Vault](phase-12-data-modeling/138-kimball-inmon-and-data-vault.md) | Scratch | 6/10 | 9/10 | 2027-05-10 |
```

2. Add what you measured to the [scoreboard](../../docs/scoreboard.md), with your own numbers from step 3 of the practice (put the next free number in the first column):

```
| N | 138 · Kimball, Inmon and Data Vault | Q1 "revenue per state at the time of the order" on the whole shop (99,441 orders) in a Data Vault (11 tables, 885,933 rows; 4 joins, 15 lines), DuckDB 2.0.1, median of 7 | 182.5 ms; a new source updated 0 existing rows | Kimball star (5 tables, 346,616 rows; 1 join, 5 lines): 31.8 ms, 29,139 rows updated; Inmon 3NF warehouse: 69.1 ms | `uv run python labs/138-kimball-inmon-and-data-vault/three_models.py --prefix ""` |
```

3. Update the counts in the README (how many iterations you have finished, how ready you are for each interview, how far the next milestone is):

```bash
uv run python scripts/build_roadmap.py
```

4. Save a snapshot of your work in git (the project's history) and upload it. Your filled-in `task.py` goes in too: it is your solution.

```bash
git status
git add -A
git commit -m "Iteration 138: Kimball, Inmon and Data Vault"
git push
```

## Answers

Open each part only after you have answered its questions.

### Answers: quiz before

**1. B.** Taught in 'Keys and normal forms', theory part 6. 3NF allows a rule X → A when X is a superkey **or** A is a prime column; BCNF drops the "or": the left side of every rule must be a superkey. The two differ only in tables with several overlapping candidate keys, which are rare. Inmon's enterprise warehouse in this iteration is designed with these same rules.
*Why not the others:* A: one value per cell is the first normal form, which BCNF keeps. C: every normal form assumes keys. D: foreign keys are not part of the definition of any normal form.

**2. C.** Taught in 'Keys and normal forms', theory part 7. A split is lossless only when the shared column is a key of one part. "rio de janeiro" names several sellers, so each item of that city meets each seller of that city: 3 items became 9 rows. The same rule decides every join in a warehouse: Kimball's fact joins its dimension on the dimension's key, and a vault's link joins a satellite on the satellite's parent key.
*Why not the others:* A: no city is NULL; the problem is repeated values. B: a LEFT JOIN would not invent rows. D: the order of rows never changes a join's result.

**3. B.** Taught in 'Duplicates and upserts', theory part 5. `WHEN NOT MATCHED BY SOURCE` handles the table's rows that the batch no longer has, for example to delete them so that the table becomes an exact copy of the batch (a PostgreSQL addition, since version 17). A Data Vault never deletes: a source row that disappears would be recorded as a new satellite row saying so.
*Why not the others:* A: that is `WHEN NOT MATCHED` (by target), the insert case. C: that is `WHEN MATCHED`. D: NULL keys are not a MERGE case.

**4. A.** Taught in 'Duplicates and upserts', theory part 7. n = 99,441, so n² is about 9.9 × 10⁹; 2^129 is about 6.8 × 10³⁸; the ratio is about 1.5 × 10⁻²⁹. md5 is broken against someone who builds collisions on purpose, but for fingerprints of our own rows that does not matter. Data Vault 2.0 uses md5 the same way, for hash keys and hash diffs.
*Why not the others:* B and D: the formula gives a number far smaller. C: any hash with fewer bits than its inputs can collide; it is only very unlikely.

**5. C.** Taught in 'Duplicates and upserts', theory part 4. One command may change a row only once, so a batch with the same order twice stops `ON CONFLICT DO UPDATE` and `MERGE`. Deduplicate first. The vault loader of this iteration meets the same problem inside a batch (two orders of one person in one month) and solves it with LAG: each row is compared with the one before it.
*Why not the others:* A: without a unique key, ON CONFLICT would not even be accepted. B: a lock makes a command wait, not fail with this message. D: equal values are allowed; the update writes them again.

**6. D.** Taught in 'Idempotency: safe to run twice', theory part 5. An upsert never deletes, so the removed item would stay and the day's revenue would be wrong. Deleting the day's rows and inserting them again inside one transaction leaves exactly the new data, however often it runs. A vault takes another road to safety: insert only what is new or changed (hash diff), never delete.
*Why not the others:* A: a re-run doubles the rows. B: safe for changed and new rows, but it keeps the removed item. C: it empties every other day too.

**7. B.** Taught in 'CTEs, subqueries and views', theory part 5. A view is a saved query: reading it runs the query on today's data. A materialized view stores the result and is refreshed on demand. A Data Vault often offers its "current view" of a satellite as a view, and its marts as stored tables or materialized views.
*Why not the others:* A: it is the other way round. C: anyone with the right to read it can. D: the difference is whether rows are stored.

**8. A.** Taught in 'Row store or column store?', theory parts 2 and 3. PostgreSQL stores rows side by side, so a scan reads all 19 columns of every ride (1,061 MB). Parquet and DuckDB store each column together, compressed, and read only the two columns the question names (32.3 MB). The models of this iteration run in DuckDB for the same reason.
*Why not the others:* B: every ride was counted. C: each ride is stored once. D: no graphics card was used.

**9. D.** Taught in 'Drill: model five businesses', theory part 5. With half-open intervals, a starts before b ends and b starts before a ends. A stay that ends on 5 May and one that starts on 5 May do not overlap, which is why `<` and not `<=`. The versions of a customer in this iteration are half-open in the same way: valid from `valid_from`, up to but not including `valid_to`.
*Why not the others:* A: with `<=`, back-to-back stays would count as overlapping. B: two stays can overlap without starting on the same day. C: that says a ends before b starts: they do not overlap.

**10. D.** Taught in 'Window functions: comparing rows in time', theory parts 1 and 7. LAG reads the row before in the order inside `OVER`, and `PARTITION BY` restarts that order for each person. The first order of a person has no row before it, so LAG gives NULL, or the default given as third argument (`lag(x, 1, 'none')`). The lab finds the start of each address version with exactly this: a row whose LAG is NULL or different starts a new version.
*Why not the others:* A: PARTITION BY stops LAG at the edge of the person's group. B: that would hide the first version. C: an empty LAG is normal, not an error.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress).

Now go back up and read the [theory](#theory).

### Answers: quiz after

**1. A.** Theory part 3. The Kimball Group puts it in one sentence: "the rows of the matrix are business processes and the columns are dimensions." Reading down a column shows which dimensions must be conformed first (Date and Customer are used by every process of the shop); reading along a row gives the dimensions of one fact table.
*Why not the others:* B: that is a data dictionary. C: that is a report. D: that describes the data flow, not the plan of processes and dimensions.

**2. D.** Theory part 3. Each fact table has its own grain (one item, one payment). Summed on its own by year, each gives correct totals (30,183.22 + 34,263.52 = 64,446.74 for items with freight); the two small results then join one row to one row. Joined directly on `order_id`, an item meets every payment of its order and is counted that many times: 1,336.48 too much.
*Why not the others:* A: a LEFT JOIN keeps the fan-out. B: DISTINCT would also merge two different items of the same price. C: one table with two grains breaks every sum.

**3. C.** Theory part 4. In the CIF, the warehouse is integrated and in 3NF, and dependent marts are built only from it. The lab built `inmon_mart` from the 7 warehouse tables and compared it with Kimball's star built from staging: 0 rows differed. The difference between the schools is what sits under the marts and in which order they are built.
*Why not the others:* A: that would be independent marts (each filled straight from the sources), which Inmon's design avoids. B: a Data Vault is Linstedt's design. D: spreadsheets are a source, not a mart.

**4. B.** Theory part 5. The hash key depends only on the business key, so any loader, at any time, gets the same key without asking another table: hubs, links and satellites of one batch can be loaded at once, from several machines. The Kimball fact load must look up the customer version and the product key first (3 joins), so dimensions must load before facts.
*Why not the others:* A: 32 characters are as long as Olist's ids, and longer than a number. C: md5 of a known id is not a secret: anyone can compute it. D: running numbers are the most common primary keys; Data Vault 1.0 used them.

**5. A.** Theory part 5 and practice step 1. Hubs and links insert a key only `WHERE NOT EXISTS` in the table; satellites compare hash diffs and skip unchanged rows. So the same batch twice leaves what one load leaves: the load is idempotent without ever deleting.
*Why not the others:* B: DuckDB runs the statements; they find nothing new. C: the vault never deletes. D: August 2018 had orders: it is the batch that was loaded twice.

**6. A.** Theory part 7. The star had to change a table everyone reads (122 rows of 120 known people, two of them with two versions). Inmon stored the new fact in a new 3NF table without touching old rows, but its mart had to change like the star. The vault added `sat_customer_crm` and 3 hub rows: no existing row changed. On the whole shop: 29,139 rows updated against 0.
*Why not the others:* B: no model rebuilt everything. C: it is the other way round. D: made up or not, the data were loaded and counted.

**7. C.** Theory part 7. A type 2 dimension closes the old version (`valid_to`, the current flag: 1 update) and adds the new one (1 insert). Inmon does that in the warehouse's history table and again in its mart. A satellite stores no end date, so a new row is enough: the old version ends where the next one starts.
*Why not the others:* A: the orders are not touched in any model: they keep pointing to the version valid at the time. B and D: all three stored the move, at different costs.

**8. B.** Theory part 6. The vault's Q1 reads 5 tables with 4 joins, and computes the end of each address version with LEAD inside the query; the star reads 2 tables with 1 join, because the right version was found once, at load time. On the whole shop that is about 6 times slower. PIT and bridge tables, and information marts, exist to remove that work.
*Why not the others:* A: the vault has more rows (885,933 against 346,616). C: hash keys are joined with `=` like any text. D: the query uses LEAD, a window function.

**9. C.** Theory part 5. Satellites only store start dates, so "which row was valid on 1 January?" needs a range or LEAD in every query. A PIT table stores the answer per key and snapshot date, for every satellite of a hub, and queries join on (key, load date) with `=`. Example: for `2c45ab66...` on 2018-01-01, the address row of 2017-12-18.
*Why not the others:* A: a backup is not part of the model. B: that is the date dimension of a star. D: the hubs hold their first load dates themselves.

**10. D.** Theory part 8. Activity schema 2.0 has one table with `activity_id`, `ts`, `customer`, `activity`, `feature_json`, `revenue_impact` and `link` (and an optional `anonymous_customer_id`). Journeys ("what happened after the first order?") become filters on one table.
*Why not the others:* A: that is Kimball's bus architecture. B: that is Inmon's warehouse. C: that is anchor modeling.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress) next to your quiz-before score.

Next: the [interview questions](#interview-questions).

### Answers: interview questions

Read these only after you have answered out loud. The words in **bold** are the proper technical terms: use them in a real interview. The plain explanation next to each one is for you, so you understand what you are saying.

#### 1. Compare the Kimball, Inmon and Data Vault approaches.

- **Kimball** (*The Data Warehouse Toolkit*, 1996; third edition with Margy Ross, 2013): **dimensional modeling**, **bottom-up**. Build one star per **business process**, and integrate through **conformed dimensions** planned in a **bus matrix**. History in **slowly changing dimensions** (type 2). Strength: simple, fast queries, understood by analysts and by **BI** (business intelligence) tools, the programs that draw dashboards. Weakness: the integration rules sit in the dimensions; new sources and new attributes change tables that everyone reads.
- **Inmon** (*Building the Data Warehouse*, 1992; the **corporate information factory**, 1998): **top-down**. An **enterprise data warehouse** in **3NF**, **subject-oriented, integrated, time-variant, non-volatile**, then **dependent data marts** (often stars) built from it. Strength: one integrated version of every entity; changes stay local in the normalized core. Weakness: long and costly before the first mart; queries on the core need many joins.
- **Data Vault** (Dan Linstedt, published 2000; 2.0 in 2013): **hubs** (business keys), **links** (relationships), **satellites** (descriptions with history), **insert-only**, every row with **load date** and **record source**, **hash keys** so loads run in parallel without lookups. Strength: easy, idempotent, auditable loading; new sources are new tables. Weakness: many tables and joins; users need **information marts** (stars) on top.
- **What I measured** on one slice of a shop (390 people): star 5 tables / 2,217 rows, 3NF 7 / 2,486, vault 11 / 4,109. The same history question: 5 lines and 1 join on the star, 7 and 2 on 3NF, 15 and 4 on the vault; on the full shop about 31 ms, 69 ms and 183 ms. A new source updated 122 existing rows in the star and the 3NF mart, 0 in the vault; a move was 1 update + 1 insert in the star, 1 insert in the vault. All three gave identical answers.
- **In practice** they combine: raw vault or staging for loading and audit, sometimes an integrated layer, Kimball stars for consumption.

#### 2. What are conformed dimensions and a bus matrix? Why do they matter?

- A **conformed dimension** is one dimension (same keys, same attributes, same meaning) shared by several fact tables, managed once in the loading process. Date and customer are the classic ones. Variants: a **shrunken** dimension (a subset of rows or columns, such as month instead of date) is still conformed if it is derived from the same master.
- The **bus matrix**: **business processes as rows**, **dimensions as columns**, a mark where a process uses a dimension. For a shop: orders (date, customer, product, seller), payments (date, customer, payment type), deliveries (date, customer, seller), reviews (date, customer). It is the plan for building marts one at a time without ending up with silos, and the columns with many marks are the dimensions to conform first.
- **Why it matters:** conformed dimensions let you **drill across**: aggregate each fact table separately by the shared dimension, then join the results. In my lab, items vs payments per year came out right that way; joining the two facts directly on order id fanned out (65,783.22 instead of 64,446.74). Without conformed dimensions, two dashboards define "customer state" or "month" differently and disagree.

#### 3. In Data Vault 2.0, what are hash keys, PIT tables and bridge tables for?

- **Hash keys:** md5 (or SHA) of the **normalized business key** (trimmed, upper case), with a **delimiter** between the parts of a composite key. Deterministic, so every table of a batch can be loaded **in parallel**, across systems, with **no lookups** of sequence numbers, and keys from different platforms match. Costs: 32 characters to store and join, and a tiny collision chance (about n² / 2^129 for md5). **Hash diffs** (md5 of the descriptive columns) detect change in satellites: insert only when it differs from the newest row, which makes loads idempotent.
- **PIT (point-in-time) tables:** in the **business vault**, one row per hub key per snapshot date, holding the load date of the valid row in each satellite of that hub. Queries then do **equi-joins** (joins on `=` only) to each satellite instead of range joins or LEAD over every satellite. They are rebuilt or appended per snapshot.
- **Bridge tables:** precomputed paths across hubs and links (for example order item → order → customer → product hash keys), so queries skip the link joins. Both are **query-assistance** structures; they hold keys and dates, not new business data, and can be rebuilt from the raw vault at any time.

#### 4. What is the activity schema, and when would you use it?

- A modeling approach by **Ahmed Elsamadisi** (Narrator), with an open specification (version 2.0): one **activity stream** table, one row per thing a customer (or any entity) did: `activity_id`, `ts`, `customer`, `activity` (a verb_noun name such as `placed_order`), `feature_json` (the details), `revenue_impact`, `link`, and optionally `anonymous_customer_id` for visitors not yet identified.
- **Use it** for customer-journey analytics: "of the people who placed a first order, how many reviewed within 7 days?", funnels and sequences. Such questions become self-joins or window functions over one table, ordered by time per customer, instead of joins across many fact tables.
- **Limits:** details in JSON are untyped and hard to govern; aggregates per product or seller are clumsier than on a star; it complements a dimensional model rather than replacing it.

#### 5. What is anchor modeling?

- A technique by **Lars Rönnbäck, Olle Regardt** and colleagues (first used in Sweden in 2004, papers at ER 2009 and in *Data & Knowledge Engineering*, 2010). Four constructs: **anchors** (entities and events, a key only), **attributes** (one table per property, with history), **ties** (relationships, with history) and **knots** (shared value lists such as states).
- The tables are mostly in **sixth normal form**: each holds a key and one fact over time. Adding an attribute means adding a table, never altering one, so the model evolves without breaking what exists, and history is native.
- **Price:** very many tables and joins (helped by views and table elimination in the database), and few tools or people know it. Compared with Data Vault: the same idea of separating keys from changing descriptions, pushed to one attribute per table.

#### 6. Our company has one main source and three analysts. A consultant proposes a Data Vault. What do you answer?

- **Start from the requirements:** how many sources now and in two years, how often they change, audit and regulation needs, how many people will write queries and how many will build pipelines.
- **The numbers from my lab:** on our data a vault needs about twice the tables and rows of a star, its everyday questions need three times the lines and about six times the time (31.8 ms against 182.5 ms on the full shop), and users would still need stars on top. What it buys: a new source changed 0 existing rows (122 in the star on the slice, 29,139 on the full shop), loads are idempotent and auditable.
- **My answer:** with one main source and three analysts, build Kimball stars from a staging layer that keeps the raw data, with **slowly changing dimensions of type 2** (every version kept, with its dates) where history matters; it is faster to deliver and to query. Revisit when the number of sources and their churn grow, or when auditors need "who told us what, when": then a raw vault under the existing stars can be added without changing what users query.

### Answers: practice

The four gaps of `gym/138-kimball-inmon-and-data-vault/task.py`. Your lines may look different and still be right: the tests decide.

**Gap 1**, in `hash_key()`:

```python
text = DELIMITER.join(str(p).strip().upper() for p in parts)
return hashlib.md5(text.encode()).hexdigest()
```

`str(p)` turns a number into text, `strip()` removes the spaces at both ends, `upper()` makes the case the same. `.encode()` turns the text into bytes, which is what md5 works on, and `hexdigest()` gives the 32 hexadecimal characters. For `2c45ab66a3dae52960147e76a35740ff` it gives `6835ea1778e31d21f9b37b1c9933e628`, the same as DuckDB's `md5(upper(trim(...)))`.

**Gap 2**, in `split_row()`, instead of the two empty dictionaries:

```python
link_order_customer = {
    "hk_order_customer": hash_key(row["order_id"], row["customer_unique_id"]),
    "hk_order": hk_order,
    "hk_customer": hk_customer,
    "load_dts": load_dts,
    "record_source": record_source,
}
sat_customer_address = {
    "hk_customer": hk_customer,
    "load_dts": load_dts,
    "record_source": record_source,
    "hash_diff": hash_diff(row["zip_code_prefix"], row["city"], row["state"]),
    "zip_code_prefix": row["zip_code_prefix"],
    "city": row["city"],
    "state": row["state"],
}
```

The link's own key comes from both business keys, in a fixed order: (order, customer) and (customer, order) would give two different hashes for the same relationship. The link also carries the two hub hash keys, so a query can join it to either hub, or straight to their satellites. The satellite carries only its parent's key, the descriptions, and the hash diff that the loader compares.

**Gap 3**, in `load_satellite()`:

```python
same_key = [r for r in sat if r[key] == new_row[key]]
if same_key and max(same_key, key=lambda r: r["load_dts"])["hash_diff"] == new_row["hash_diff"]:
    return False  # the newest version says the same: nothing changed
sat.append(new_row)
return True
```

`max(..., key=lambda r: r["load_dts"])` picks the row with the latest load date (`lambda r: ...` is a small function written in place: "give me the load date of row r"). Comparing with the **newest** row, not with any row, matters: a person who moves from A to B and back to A needs a third row, and the test `back` checks exactly that. In SQL the lab does the same with `DISTINCT ON (key) ... ORDER BY key, load_dts DESC` and `IS DISTINCT FROM`.

**Gap 4**, in `current_view()`:

```python
newest = {}
for r in sat:
    if r[key] not in newest or r["load_dts"] > newest[r[key]]["load_dts"]:
        newest[r[key]] = r
return newest
```

One pass over the rows, keeping the latest row per key: the Python version of the lab's `SELECT DISTINCT ON (hk_customer) ... ORDER BY hk_customer, load_dts DESC`. The rows may come in any order, which the last test checks. This "current view" is what a star's dimension stores ready-made (the row with `is_current`), and what a vault computes on demand or keeps in a PIT table.

---

<!-- nav:start -->
**Previous:** [137 · Drill: model five businesses](137-drill-model-five-businesses.md) · **Next:** [139 · Drill: intervals and stacks in Python](139-drill-intervals-and-stacks-in-python.md) · [Phase 12: Tables built for questions](README.md) · [Roadmap](../../ROADMAP.md)

**Next milestone:** *The assistant asks your own model about a delivery.* (The agent asks a model, in 25 iterations)
<!-- nav:end -->
