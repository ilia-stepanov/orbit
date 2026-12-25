# 017 · CTEs, subqueries and views

`DE` · `Build` · [Phase 01: The shop's database](README.md) · 30 minutes

**Goal:** break one long question about the shop into named steps that read from top to bottom; add a small made-up tree of product categories and walk it with a query that calls itself; and save the result under a name, as a view and as a stored summary, so that everyone at Orbit reads the same numbers.

**You will learn:** what a subquery is, and why a correlated subquery can be a thousand times slower than it looks; how a CTE (a named step) makes a long query readable, and when PostgreSQL stores its result; how a recursive CTE walks a tree, and how to stop it from going round in a loop; the difference between a temporary table, a view, a materialized view and a plain table; what stored procedures and user-defined functions are; and which of these tools to choose for which job.

**Words you need first:**

- **SQL:** the language of databases. A query reads `SELECT columns FROM table WHERE condition`: take these columns of this table, only the rows where the condition holds. 'SELECT and the order of execution' teaches it.
- **GROUP BY and aggregate functions:** `SELECT seller_id, count(*) FROM order_items GROUP BY seller_id` puts the rows into one group per seller and counts each group. `count`, `sum` and `avg` (the average) are **aggregate functions**: they turn many rows into one value.
- **JOIN:** puts the rows of two tables side by side where a key matches, such as each item next to its product ('Joins and their traps'). A join can repeat rows: an order with three items appears three times (the **fan-out** trap).
- **psql:** PostgreSQL's own tool for typing SQL, which runs inside the database's container ('Meet the data: load the shop into Postgres').
- **Transaction:** a group of changes that the database makes all together (**COMMIT**) or throws away (**ROLLBACK**).
- **NULL:** the database's mark for "no value here" ('NULL: the value that is not there').

> **From Priya, head of the shop:** Our shop has 71 product categories in one long flat list, so a shopper cannot open "Home" and see everything inside it, and my team cannot see sales by department. I sketched a tree: departments, groups inside them, and the 71 categories at the bottom; it is my draft, not part of the shop's data. Every Monday someone copies a sixty-line sales query from a chat, changes it a little, and gets a different total from the person next to them. Please put my tree into the database and give us sales by department under one name that everybody reads.

## How to use this page

Everything for this iteration is on this one page. Work from top to bottom, and do not look at the answers before you have answered.

| Step | What you do | Time |
|---|---|---|
| [Quiz before](#quiz-before) | Answer 10 questions about earlier iterations, then check them | 5 min |
| [Theory](#theory) | Read the ideas behind this iteration | 5 min |
| [Practice](#practice) | Plant the made-up tree, time a slow subquery, write a long question in steps, walk the tree, save views | 10 min |
| [Quiz after](#quiz-after) | Answer 10 questions about what you did, then check them | 5 min |
| [Interview questions](#interview-questions) | Answer two out loud, then compare with the model answers | 5 min |
| [Finish](#finish) | Write down your scores and what you measured, and save your work | 2 min |
| [Answers](#answers) | All the answers, at the end of the page | |

## Quiz before

All 10 questions come back to what earlier iterations taught. Most are about the shop's database from 'Meet the data: load the shop into Postgres', which this iteration builds on: transactions, keys, types, the loader and psql. Two come from further back: how we report a time that we measured several times, and what a timeout is. Each one is marked *review* with the iteration it comes from. Write your answer on the **Your answer** line under each question, or run `uv run python scripts/quiz.py 017` to answer by clicking. Answer all 10 first, and only then check them in [Answers: quiz before](#answers-quiz-before) at the end of this page.

A few words used below: a **table** holds data in rows (records) and columns (kinds of values); a **query** is a question written in SQL, the language of databases; a **client** is a program that sends requests to a **server**, a program that runs all the time and answers them.

**1.** *(review: 'Meet the data: load the shop into Postgres')* A **transaction** (a group of changes that the database makes all together or not at all) ends with `ROLLBACK`. What happens to the rows it changed?

- A. They are saved, but only the current user can see them
- B. They are saved, and a copy of the old rows is kept as a backup
- C. Every change of the transaction is thrown away: the database is exactly as it was before the transaction began
- D. Only the last change is undone

**Your answer:**

**2.** *(review: 'Meet the data: load the shop into Postgres')* The column `order_delivered_customer_date` of an order that has not arrived holds **NULL**. What is NULL?

- A. The number 0
- B. An empty text, `''`
- C. The database's mark for "no value here"
- D. The date 1970-01-01, where computer clocks start

**Your answer:**

**3.** *(review: 'Meet the data: load the shop into Postgres')* The price of an item is stored as `numeric(10, 2)`, not as `double precision` (a floating-point number). Why?

- A. `numeric` takes less space on disk
- B. `numeric` is exact: adding up a million prices gives the right total to the cent, while floating-point numbers are only close and would drift
- C. `double precision` cannot hold numbers with a decimal point
- D. PostgreSQL requires `numeric` for every column with a foreign key

**Your answer:**

**4.** *(review: 'Meet the data: load the shop into Postgres')* You build something of your own on the shop's tables, for example a saved query that reads `order_items`. Then someone runs the loader again, `uv run python -m orbit.data.shop_db`, which starts with `DROP TABLE IF EXISTS ... CASCADE`. What happens to what you built?

- A. It is deleted together with the tables (that is what CASCADE does), and you have to create it again
- B. It stays and reads the new tables automatically
- C. The loader refuses to run until you delete it yourself
- D. It is kept, but holds the old rows

**Your answer:**

**5.** *(review: 'Meet the data: load the shop into Postgres')* When a table gets a **primary key** (the column whose value names exactly one row), what does PostgreSQL build next to it?

- A. An **index**: a sorted list of the key's values that points to the rows, like the index at the back of a book, so it can find a value without reading the whole table
- B. A second copy of the table, sorted by the key
- C. A backup of the table in the volume
- D. A view with the same name

**Your answer:**

**6.** *(review: 'Meet the data: load the shop into Postgres')* What does `docker exec -it orbit-postgres psql -U orbit -d orbit` do? (Docker is the tool that runs containers, sealed boxes for programs.)

- A. It installs PostgreSQL on the server
- B. It creates a new database called orbit
- C. It restarts the database container
- D. It starts psql, PostgreSQL's tool for typing SQL, inside the running container `orbit-postgres`, as the user `orbit`, connected to the database `orbit`

**Your answer:**

**7.** *(review: 'Meet the data: load the shop into Postgres')* The loader filled the tables with `COPY` and not with one `INSERT` per row. Why?

- A. COPY loads a whole file in one go; one INSERT per row would mean 1.5 million commands, each a trip to the server and back
- B. INSERT does not check the keys
- C. COPY skips the rows that break a rule
- D. INSERT cannot write dates

**Your answer:**

**8.** *(review: 'Meet the data: load the shop into Postgres')* There is no foreign key (a rule that a value must exist in another table) from `products.product_category_name` to `category_translation`. Why not?

- A. Foreign keys only work between tables of the same size
- B. PostgreSQL does not allow foreign keys on text columns
- C. The translations were loaded after the products
- D. 13 products use two categories that `category_translation` does not list, so the database would refuse those products

**Your answer:**

**9.** *(review: 'Serve the model as an API')* We run the same query 7 times and report the **median** time (the middle value when the times are sorted). Why the median and not the average?

- A. The median is always smaller
- B. One slow run, for example while another program was busy, pulls the average up a lot but hardly moves the median
- C. The average needs at least 100 runs
- D. The median includes the first, slow run and the average does not

**Your answer:**

**10.** *(review: 'A client that survives errors')* A client sets a **timeout** of 3 seconds on a request. What does that mean?

- A. The client waits 3 seconds before sending the request
- B. The server must answer within 3 seconds or it is restarted
- C. The client sends the request 3 times
- D. The client waits at most 3 seconds for it, and then gives up on it

**Your answer:**

**Done?** Check yourself in [Answers: quiz before](#answers-quiz-before), then come back and read the theory.

## Theory

How to put a query inside a query, how to give the steps of a long query names, how to walk a tree, and how to keep a result for later. Every new word is explained the first time it appears.

### 1. A query inside a query: the subquery

A **subquery** is a query in brackets inside another query. The database runs it and uses its answer as a value, a list or a table. Think of a recipe that says "use the sauce from page 12": page 12 is a small recipe of its own, and its result goes into the big one.

The question "which items cost more than the average item?" needs the average first. Written as one query:

```sql
SELECT count(*) FROM order_items
WHERE price > (SELECT avg(price) FROM order_items);
```

The subquery in brackets gives one number, 120.65 reais, and then `WHERE` compares every price with it: 32,128 of the 112,650 items cost more. A subquery can stand in three places:

| Where | What it returns | Example from the shop |
|---|---|---|
| in `WHERE`, compared with `>` or `=` | one value (a **scalar subquery**) | prices above the average, 120.65 |
| in `WHERE ... IN (...)` | a list of values | the orders whose `order_id` is in the list of orders with a gaming PC: 8 orders |
| in `FROM` | a whole table, which must get a name (`AS per_order`) | one row per order with its number of items; the outer query averages them: 1.142 items per order |

### 2. The correlated subquery: once for every row

The subqueries above do not depend on the outer query: the database runs them **once**. A **correlated subquery** uses a column of the outer query's current row, so it has to run again **for every row**:

```sql
SELECT count(*) FROM sellers AS s
WHERE (SELECT count(*) FROM order_items AS i WHERE i.seller_id = s.seller_id) >= 100;
```

Read it as "for each seller `s`, count the items whose `seller_id` is this seller's". The inner query mentions `s.seller_id`, which changes from row to row. Imagine a teacher who, for each of 30 students, walks to the library and reads every book on the shelf to find that student's books, instead of sorting the shelf by student once.

Our shop has 3,095 sellers and 112,650 items, and `order_items` has no index on `seller_id` (an index is a sorted list that finds rows by a value without reading the whole table). So each of the 3,095 runs reads all 112,650 items: 3,095 × 112,650 = 348,651,750, about **349 million** rows read, to answer a question about 3,095 sellers. On our server it took **20.3 seconds**. The same question written so that the items are counted **once**, for all sellers together, took **21.4 milliseconds**, about 950 times faster:

```sql
WITH per_seller AS (
    SELECT seller_id, count(*) AS items FROM order_items GROUP BY seller_id
)
SELECT count(*) FROM per_seller WHERE items >= 100;
```

Both say 239 sellers. Two ways out of a slow correlated subquery: rewrite it as one `GROUP BY` and a join, as above, or give the inner query an index to look its rows up in ('Indexes and query plans'). A correlated subquery is not always slow: our check of "items that cost more than the average of their own order" looks up each order through the primary key's index, and took 0.39 s against 0.12 s for the `GROUP BY` version. But it always does its work once per row, and that is what to look for. `EXISTS (...)` and `NOT EXISTS (...)`, which ask "is there at least one matching row?", are correlated subqueries too ('NULL: the value that is not there' uses them), but PostgreSQL usually turns them into a join that stops at the first match, so they do not run once per row.

### 3. Named steps: the CTE

The second query above starts with `WITH per_seller AS (...)`. That is a **CTE**, a *common table expression*: a step of a query with a name, written before the main query. The main query, and later steps, read it by its name as if it were a table. A CTE lives only while its query runs; nothing is saved.

Why bother? Because a real question has many steps. Priya asks: "Which ten categories bring the most money, how many orders do they have, and how do customers rate them?" With CTEs it reads like a recipe, from top to bottom:

```sql
WITH
item_categories AS (...),    -- 1. every item, with the English name of its category
category_revenue AS (...),   -- 2. money and orders per category
order_categories AS (...),   -- 3. each (order, category) pair once
order_scores AS (...),       -- 4. one review score per order
category_scores AS (...)     -- 5. the average score of each category
SELECT ... FROM category_revenue JOIN category_scores ... ORDER BY revenue DESC LIMIT 10;
```

Steps 3 and 4 protect against the **fan-out** trap: an order with three items of one category must count once for that category's score, not three times, and an order with two reviews must give one score. Each such fix gets a name of its own, so a reader sees it. Written as subqueries inside subqueries, the same question must be read from the inside out, and the join of items, products and translations is written **twice**, because a subquery has no name that another part of the query could reuse. Both versions printed the same ten rows: `health_beauty` first with 1,258,681.34 reais in 8,836 orders and an average score of 4.18.

**Is a CTE slower or faster than a subquery?** In PostgreSQL 12 and newer:

- A CTE that is read **once** is folded into the main query, exactly like a subquery in `FROM`. We asked PostgreSQL for the **plan** of both (the list of steps it chooses to run a query; 'Indexes and query plans' teaches how to read one): the two plans were the same, line for line.
- A CTE that is read **twice or more** is computed once and **stored** (the word is *materialized*) while the query runs, and every reader reads the stored rows. In Priya's question, `item_categories` is read twice, and the plan shows two `CTE Scan` steps, which read those stored rows. That saves computing it twice, but the stored rows have no index, and filters from outside cannot reach inside the step.
- You can choose: `WITH x AS MATERIALIZED (...)` forces storing, `WITH x AS NOT MATERIALIZED (...)` forces folding.

On our data it made no difference: the CTE version took **729 ms**, the nested subqueries **727 ms**, and the CTEs with step 1 marked `NOT MATERIALIZED` **730 ms** (medians of 7 runs). So choose a CTE for the reader, not for speed, and check the plan when speed matters. (Before version 12, PostgreSQL always stored every CTE, so old advice calls a CTE an "optimization fence". Other databases decide in their own ways.)

### 4. A step that calls itself: the recursive CTE

The shop's 71 categories are flat: `furniture_decor` and `small_appliances` sit side by side, and nothing says that both belong to "Home". Real shops arrange categories in a **tree**: a category sits inside a larger one, which sits inside a still larger one, like folders inside folders. The category a category sits in directly is its **parent**; the one at the top, with no parent, is the **root**; a category with nothing inside it is a **leaf**.

The Olist data has no such tree, so for this iteration **we made one up**: the table `category_tree`, with one row per category and the name of its parent. The 71 leaves are the real English category names; everything above them is invented: 6 departments (home, tech, style, leisure, family, business) under a root called `all`, and 19 groups. A piece of it:

```
all
├── home
│   ├── furniture ── furniture_decor, office_furniture, ...
│   └── kitchen
│       ├── housewares, la_cuisine
│       └── appliances ── small_appliances, air_conditioning, ...
├── business
│   ├── auto                          (a real category directly in a department)
│   └── trade ── market_place, ...
└── ... (tech, style, leisure, family)
```

The leaves sit at different depths: `auto` 2 steps below the root, `small_appliances` 4. So "which department is this category in?" cannot be answered with a fixed number of joins: you would need two joins for `auto` and four for `small_appliances`. A **recursive CTE** solves it. It has two parts glued by `UNION ALL` (put the rows of two queries one under the other):

```sql
WITH RECURSIVE walk AS (
    SELECT category, 0 AS depth FROM category_tree WHERE parent IS NULL   -- start: the root
    UNION ALL
    SELECT c.category, w.depth + 1                                         -- step: the children
    FROM category_tree AS c JOIN walk AS w ON c.parent = w.category        --   of the last round
)
SELECT depth, count(*) FROM walk GROUP BY depth;
```

The database runs the **start** once, then the **step** again and again, each time on the rows that the previous round found, until a round finds nothing new. With our tree:

| Round | Rows found | What they are |
|---|---|---|
| start | 1 | `all` |
| 1 | 6 | the departments |
| 2 | 23 | 18 groups, and 5 real categories that sit directly in a department (`auto`, `baby`, `diapers_and_hygiene`, `pet_shop`, `sports_leisure`) |
| 3 | 62 | 61 real categories, and the group `appliances` |
| 4 | 5 | the categories inside `appliances` |
| 5 | 0 | nothing new: stop |

1 + 6 + 23 + 62 + 5 = 97 rows, the whole tree. If the start is the six departments, and every row carries its department down, each real category learns its department, and a join with `products` counts 11,295 products in "home", 7,133 in "leisure", and so on. Walking **up** works the same way, with the step "the parent of the row found last time": from `small_appliances` it finds `appliances`, `kitchen`, `home`, `all`, and stops at the root, which has no parent.

The same shape answers the classic interview task "show the whole organization chart under one manager": a table of employees, each with the id of their manager, is a tree too.

**The danger: a loop.** If someone puts `kitchen` inside `small_appliances` (which is itself inside `kitchen`), walking up never reaches the root: `small_appliances`, `appliances`, `kitchen`, `small_appliances`, ... forever. We tried it inside a transaction that we threw away: the walk ran until a 3-second limit stopped it. Three protections:

- `CYCLE category SET is_cycle USING visited` (PostgreSQL 14 and newer, from the SQL standard) remembers, for each row, which categories it has passed through. A row that comes back to one of them gets `is_cycle = true`, and the walk does not continue from it. On our loop it returned 4 rows and stopped.
- Count the depth and stop at a limit: `WHERE w.depth < 20` in the step.
- `UNION` instead of `UNION ALL` throws away rows that were already found, which ends a loop, but only if the rows repeat exactly. A row that carries a growing number, such as the depth, is never an exact repeat.

And as a last guard, `SET statement_timeout = '3s'` makes the database stop any query that runs longer than 3 seconds: a timeout on the database's side.

### 5. Keeping a result: temporary table, view, materialized view

A CTE is forgotten when its query ends. Four ways keep a result longer:

- A **temporary table** (`CREATE TEMP TABLE order_values AS SELECT ...`) is a real table with stored rows that only your connection can see, and the database deletes it when the connection ends. Use it for a long piece of work in several queries: compute a step once (98,666 order totals, in about 0.1 s), then ask it many questions. Unlike a CTE, it can get an index, and it should get `ANALYZE` (the command that collects statistics, so that PostgreSQL plans good queries on it: the automatic cleaner never visits temporary tables). Another connection gets `relation "order_values" does not exist`.
- A **view** (`CREATE VIEW product_departments AS SELECT ...`) is a saved query with a name. It stores **no rows**: every time someone reads it, the database runs the saved query again, on the data of now. It is like a saved search in a shop's app: tap it, and it searches again. A view gives a long query one name, hides its details (nobody else needs to know the recursive CTE inside `product_departments`), and makes everyone use the same logic. It is always fresh, and it costs the full query on every read: reading department sales through a plain view took **332 ms** each time.
- A **materialized view** (`CREATE MATERIALIZED VIEW department_sales AS SELECT ...`) is a saved query whose **result is stored**, like a table. Reading it took **0.29 ms**, a thousand times less, because it reads 7 stored rows. The price: it shows the data of its last **refresh**, not of now. `REFRESH MATERIALIZED VIEW department_sales` runs the query again and replaces the rows: 330 ms. We changed one price inside a transaction: the plain view showed the new revenue of "leisure" at once (3,809,852.93), the materialized view the old one (2,809,852.93) until the refresh. A plain refresh locks out readers while it runs; `REFRESH MATERIALIZED VIEW CONCURRENTLY` lets them read the old rows meanwhile, and needs a **unique index** on the view (an index that refuses duplicates) so that it can compare old rows with new ones.
- A **table** (`CREATE TABLE ...` and `INSERT`) holds data that you own. A program writes it, and it changes only when the program writes again. When a summary is filled by a scheduled job, a table is often the honest choice: the job decides when, and can check the numbers before it swaps them in.

| | Stores rows? | Fresh? | Cost to read | Lives |
|---|---|---|---|---|
| CTE | only while the query runs | yes | the full query | one query |
| Temporary table | yes | as of when you filled it | reads stored rows | one connection |
| View | no | always | the full query, every time | until dropped |
| Materialized view | yes | as of the last refresh | reads stored rows | until dropped |
| Table | yes | as of the last write | reads stored rows | until dropped |

One more thing to know: a view or materialized view **depends** on the tables it reads. Our loader's `DROP TABLE ... CASCADE` deletes them with the tables, so after a reload you run `shop_views.sql` again. The made-up `category_tree` does not depend on the shop's tables, so it survives.

### 6. Code inside the database: functions and procedures

PostgreSQL can also keep small programs of your own.

- A **user-defined function** (UDF) takes values and returns a value, and can be used inside any query, like the built-in `count()` or `round()`. Ours, `category_path('small_appliances')`, walks up the tree and returns `all > home > kitchen > appliances > small_appliances`. It is written in SQL (`LANGUAGE sql`); PostgreSQL also accepts **PL/pgSQL**, its own language with `IF` and loops. The word `STABLE` promises that it only reads, so the database may call it fewer times. Used in a `SELECT` over many rows, a function runs once per row, like a correlated subquery: fine for a few rows, slow for millions.
- A **stored procedure** does work and returns nothing. It is started on its own with `CALL refresh_shop_summaries()`, never inside a `SELECT`, and, unlike a function, it may `COMMIT` in the middle of its work (when it is not called inside an open transaction). Ours refreshes the materialized view; later, a scheduler can call it every night.

Why keep code in the database? Every program that reads the database (a report, Python, a person in psql) gets the same logic, next to the data, without sending rows over the network. Why not? It is easy to lose track of: it changes without a review unless its files live in git, as ours do (`sql/017-ctes-subqueries-and-views/`); it is harder to test and to debug than Python; and it ties you to one database, because every database has its own procedure language. Modern data teams keep most logic in SQL files in git (later in the course, a tool called dbt) and use procedures for small jobs that must run inside the database.

### 7. Which one when?

| You want to | Use |
|---|---|
| use a value or a list once, inside one condition | a subquery |
| read a long query from top to bottom, or use one step twice | a CTE |
| walk a tree or a chain of links of unknown depth | a recursive CTE |
| work through several queries on the same in-between result, maybe with an index | a temporary table |
| give everyone one name and one logic for a query, always fresh | a view |
| read an expensive summary often, and minutes or hours of delay are fine | a materialized view |
| keep data that a program writes and checks | a table |
| a calculation used inside many queries | a user-defined function |
| a job of several steps that runs inside the database | a stored procedure |

### Key terms

| Term | Meaning |
|---|---|
| **Subquery** | A query in brackets inside another query; it returns one value, a list, or a table |
| **Scalar subquery** | A subquery that returns exactly one value, such as the average price |
| **Correlated subquery** | A subquery that uses a column of the outer query's current row, so it runs once for every row |
| **CTE (common table expression)** | A named step of a query, written WITH name AS (...) before the main query, which reads it like a table |
| **Materialized CTE** | A CTE whose rows are computed once and stored while the query runs; PostgreSQL does this when the CTE is read more than once |
| **Recursive CTE** | WITH RECURSIVE: a start query, then a step repeated on the rows of the last round until it finds nothing new; used to walk trees |
| **Tree / parent / root / leaf** | Items that sit inside other items / the item one sits in directly / the top item, with no parent / an item with nothing inside it |
| **Cycle** | A loop in links that should form a tree: following the parents comes back to where it started |
| **CYCLE clause** | Part of a recursive CTE that marks a row that comes back to an item already visited, and stops the walk there |
| **Temporary table** | A table with stored rows that only one connection can see, deleted when the connection ends |
| **View** | A saved query with a name; it stores no rows, and reading it runs the query again on the current data |
| **Materialized view** | A saved query whose result is stored; fast to read, but only as fresh as its last refresh |
| **REFRESH MATERIALIZED VIEW** | Runs the query of a materialized view again and replaces its rows; CONCURRENTLY lets others read meanwhile |
| **User-defined function (UDF)** | Code of your own in the database that returns a value and can be used inside a query |
| **Stored procedure** | Code of your own in the database that is started with CALL, returns nothing, and may commit inside |
| **PL/pgSQL** | PostgreSQL's own language for functions and procedures, with variables, IF and loops |
| **Query plan** | The list of steps PostgreSQL chooses to run a query; EXPLAIN prints it |
| **statement_timeout** | A PostgreSQL setting that stops any query running longer than a given time |

### Common mistakes

- Writing a correlated subquery over a big table without an index on the column it matches: it reads the whole table once per outer row (349 million rows for 3,095 sellers).
- Believing that a CTE makes a query faster, or slower. In PostgreSQL 12 and newer, a CTE used once runs exactly like a subquery; check the plan when it matters.
- Old advice: "a CTE is always computed separately". That was true only before PostgreSQL 12.
- A recursive CTE with no protection against loops. Real data has bad links sooner or later; use `CYCLE`, a depth limit, or both.
- Forgetting that a materialized view is stale until it is refreshed, and showing its numbers as "live".
- Expecting a plain view to be fast because it "is saved". It saves the query, not the result.
- Joining items with reviews in one step and averaging: an order with three items counts its review three times (fan-out). Make one row per order first.
- Writing `CREATE OR REPLACE VIEW` to change a view's columns: PostgreSQL refuses to drop or rename columns that way; `DROP VIEW` and create it again.
- Reloading the shop and wondering where the views went: `DROP TABLE ... CASCADE` deleted them. Run `shop_views.sql` again.
- Expecting another connection, or tomorrow's session, to see a temporary table.
- Putting business logic in procedures that live only in the database and in nobody's git history.

### Read more

- PostgreSQL docs, [*WITH Queries (Common Table Expressions)*](https://www.postgresql.org/docs/current/queries-with.html): CTEs, recursion, `CYCLE` and `SEARCH`, and when a CTE is materialized.
- PostgreSQL docs, [*Materialized Views*](https://www.postgresql.org/docs/current/rules-materializedviews.html) and [*REFRESH MATERIALIZED VIEW*](https://www.postgresql.org/docs/current/sql-refreshmaterializedview.html).
- PostgreSQL docs, [*CREATE VIEW*](https://www.postgresql.org/docs/current/sql-createview.html) and [*CREATE TABLE*](https://www.postgresql.org/docs/current/sql-createtable.html) (look for TEMPORARY).
- PostgreSQL docs, [*User-Defined Procedures*](https://www.postgresql.org/docs/current/xproc.html) and [*Query Language (SQL) Functions*](https://www.postgresql.org/docs/current/xfunc-sql.html).

## Practice

Everything runs in one **terminal** (the text window where you type commands), in the project folder: `cd ~/orbit`, with the database running (`docker compose -f infra/docker-compose.yml ps` says `healthy`). No graphics card is needed.

The SQL of this iteration is in the folder [`sql/017-ctes-subqueries-and-views/`](../../sql/017-ctes-subqueries-and-views/). Every file starts with a comment that says how to run it and what it does. They all run the same way: **psql** (PostgreSQL's tool for SQL) inside the container reads the file from this computer:

```bash
docker exec -i orbit-postgres psql -U orbit -d orbit < sql/017-ctes-subqueries-and-views/FILE.sql
```

(`docker exec -i` runs a command inside the container `orbit-postgres` and passes it what comes after `<`, the file; `-U orbit` is the user, `-d orbit` the database.)

**What stays in the database after this practice:** the made-up table `category_tree`, the view `product_departments`, the materialized view `department_sales`, the function `category_path` and the procedure `refresh_shop_summaries`. They are part of the product: later iterations use them. To remove them all: `DROP TABLE category_tree CASCADE; DROP PROCEDURE refresh_shop_summaries; DROP FUNCTION category_path;` (CASCADE also drops the two views). Reloading the shop with the loader deletes the two views; run `shop_views.sql` again afterwards.

### 1. Plant the made-up tree (2 min)

Open [`category_tree.sql`](../../sql/017-ctes-subqueries-and-views/category_tree.sql). It creates the table `category_tree` (one row per category: its name and its **parent**, the category it sits in) and fills it with Priya's draft: 97 rows. Remember that **this tree is made up**: the Olist shop's categories are flat; only the 71 leaves at the bottom are real category names. Run it:

```bash
docker exec -i orbit-postgres psql -U orbit -d orbit -v ON_ERROR_STOP=1 -1 \
    < sql/017-ctes-subqueries-and-views/category_tree.sql
```

`-v ON_ERROR_STOP=1` stops at the first error; `-1` runs the whole file as one transaction, so it is all in or nothing in. It prints `CREATE TABLE` and `INSERT 0 97`. (The first time it also says `NOTICE: table "category_tree" does not exist, skipping`: the file first deletes an older copy, so you can run it again.) Notice in the file: `parent text REFERENCES category_tree (category)` is a foreign key into its **own** table, so a parent must be a category of the tree; the root, `all`, has the parent NULL.

### 2. Subqueries, and one that runs for every row (2 min)

[`practice_2_subqueries.sql`](../../sql/017-ctes-subqueries-and-views/practice_2_subqueries.sql) holds eight queries in six numbered parts: the average price, a **subquery** (a query in brackets inside another) that returns one value, one that returns a list, one that returns a table, a **correlated subquery** (one that uses the outer row, so it runs once per row) with the same question counted once with `GROUP BY`, and a second such pair in which an index helps the correlated one. Run it with `-e`, which prints each query above its answer. Part 4, the correlated one, takes about 20 seconds: read the file while you wait.

```bash
docker exec -i orbit-postgres psql -U orbit -d orbit -e \
    < sql/017-ctes-subqueries-and-views/practice_2_subqueries.sql
```

What we got: the average price is 120.65 and 32,128 items cost more; 8 orders contain a gaming PC; an order has 1.142 items on average; parts 4 and 5 both say that **239 sellers** sold at least 100 items. One took 20 seconds and the other a blink: the correlated one ran its inner count for each of the 3,095 sellers, reading all 112,650 items each time. The last pair both say that 2,770 items cost more than the average item of their own order; there the correlated one finds each order's items through the primary key's index, and is only a few times slower.

### 3. One long question in named steps (2 min)

[`practice_3_named_steps.sql`](../../sql/017-ctes-subqueries-and-views/practice_3_named_steps.sql) answers Priya's question "which ten categories bring the most money, with how many orders and which review score?" twice: with five **CTEs** (named steps: `WITH name AS (...)`), and with nested subqueries. Open it and read the CTE version from top to bottom first, then try the nested one from the inside out.

```bash
docker exec -i orbit-postgres psql -U orbit -d orbit \
    < sql/017-ctes-subqueries-and-views/practice_3_named_steps.sql
```

Both print the same ten rows:

```
       category        |  revenue   | orders | avg_score
-----------------------+------------+--------+-----------
 health_beauty         | 1258681.34 |   8836 |      4.18
 watches_gifts         | 1205005.68 |   5624 |      4.07
 bed_bath_table        | 1036988.68 |   9417 |      3.97
 sports_leisure        |  988048.97 |   7720 |      4.17
 computers_accessories |  911954.32 |   6689 |      4.03
 ...
```

The last query of the file is a CTE that is used once, next to the `FROM` subquery of step 2: both print 1.142, and PostgreSQL runs them in exactly the same way (step 5 checks that).

### 4. Walk the tree (2 min)

[`practice_4_walk_the_tree.sql`](../../sql/017-ctes-subqueries-and-views/practice_4_walk_the_tree.sql) uses **recursive CTEs** (`WITH RECURSIVE`: a start, then a step repeated on the rows of the last round until nothing new is found). It walks down from the root, counts the products of each department, walks up from `small_appliances`, and then makes a loop on purpose, inside a transaction that it throws away at the end.

```bash
docker exec -i orbit-postgres psql -U orbit -d orbit \
    < sql/017-ctes-subqueries-and-views/practice_4_walk_the_tree.sql
```

What to look at, in the order it prints:

- The department "home" as paths, such as `all > home > kitchen > appliances > small_appliances` at depth 4.
- Categories per depth: 1, 6, 23, 62, 5. These are the rounds of the walk: the root, the departments, then the next level, until round 5 finds nothing.
- Products per department: home 11,295, leisure 7,133, style 6,211, tech 3,531, business 2,241, family 1,917. Together 32,328: the 623 products with no category, or with one of the two categories that have no English name, fall out of this inner join.
- The walk up: 5 rows, from `small_appliances` (0 steps) to `all` (4 steps).
- The loop: with the `CYCLE` clause, 4 rows, the last one marked `is_cycle = t` (true). Without it: `ERROR: canceling statement due to statement timeout` after 3 seconds. Then `ROLLBACK`: the tree is back to normal.

### 5. Save it for everyone, and measure (2 min)

[`shop_views.sql`](../../sql/017-ctes-subqueries-and-views/shop_views.sql) is the product of this iteration. Open it while you run it:

```bash
docker exec -i orbit-postgres psql -U orbit -d orbit -v ON_ERROR_STOP=1 -1 \
    < sql/017-ctes-subqueries-and-views/shop_views.sql
```

It creates four things: the **function** `category_path(name)` (code that returns a value and can be used inside a query), the **view** `product_departments` (a saved query: one row for each of the 32,951 products with its department; the 623 products without a tree category get the department `unknown`, so none disappears), the **materialized view** `department_sales` (a saved query whose result is stored: items, orders and revenue for each department, 7 rows) with a unique index, and the **procedure** `refresh_shop_summaries()` (code started with `CALL` that refreshes the stored rows). Now everyone can ask:

```bash
docker exec orbit-postgres psql -U orbit -d orbit -c "SELECT * FROM department_sales ORDER BY revenue DESC;"
```

```
 department | items_sold | orders |  revenue   | avg_item_price
------------+------------+--------+------------+----------------
 home       |      38326 |  31425 | 4197974.71 |         109.53
 style      |      22814 |  21044 | 3205460.55 |         140.50
 leisure    |      22313 |  20537 | 2809852.93 |         125.93
 tech       |      16125 |  14314 | 1743565.09 |         108.13
 business   |       5227 |   4736 |  755091.18 |         144.46
 family     |       6218 |   5595 |  694649.48 |         111.72
 unknown    |       1627 |   1473 |  185049.76 |         113.74
```

The revenues add up to 13,591,643.70, the total of all items to the cent: no item was lost or counted twice. (The orders add up to more than the 98,666 orders with items, because an order with items from two departments counts in both.)

Then [`practice_5_save_it.sql`](../../sql/017-ctes-subqueries-and-views/practice_5_save_it.sql) shows a **temporary table** (a table only this connection sees, deleted at its end), compares a plain view with the materialized view (`\timing on` makes psql print each query's time), makes the materialized view stale on purpose by changing one price inside a transaction, refreshes it with `CALL`, and throws the change away:

```bash
docker exec -i orbit-postgres psql -U orbit -d orbit < sql/017-ctes-subqueries-and-views/practice_5_save_it.sql
docker exec orbit-postgres psql -U orbit -d orbit -c "SELECT count(*) FROM order_values;"
```

The second command is a new connection, and it gets `ERROR: relation "order_values" does not exist`: the temporary table died with the first one. Finally, the measurements, with medians (the middle value of several runs, so that one slow run does not count much: other programs use the same server):

```bash
uv run python sql/017-ctes-subqueries-and-views/time_queries.py
uv run pytest tests/test_category_tree.py
```

[`time_queries.py`](../../sql/017-ctes-subqueries-and-views/time_queries.py) reads the queries marked `-- query: name` in the practice files, runs each once to warm up and then 7 times (3 for the slow one), and compares the plans. It takes about two minutes. Ours:

```
Medians of 7 runs (3 for the correlated subquery):
  correlated subquery, sellers with 100 items     20292.4 ms
  the same with GROUP BY, counted once               21.4 ms
  the correlated one is 949 times slower
  correlated, helped by an index (per order)        393.9 ms
  the same with GROUP BY                            122.3 ms
  long question, five named steps (CTEs)            728.5 ms
  long question, nested subqueries                  726.7 ms
  long question, CTEs, step 1 NOT MATERIALIZED      729.9 ms
Plans:
  CTE used once = subquery in FROM?            True
  long question: CTE plan = nested plan?       False
  NOT MATERIALIZED plan = nested plan?         True
  steps that read a stored CTE ('CTE Scan')    2
Medians of 7 runs:
  read the plain view (runs the query)              331.8 ms
  read the materialized view (7 stored rows)         0.29 ms
  refresh the materialized view                     329.6 ms
```

We ran it four times; the medians stayed within a few percent: the correlated subquery 20.2 to 20.6 s, its `GROUP BY` twin 21.4 to 21.6 ms, every version of the long question 720 to 738 ms, the plain view 328 to 332 ms, the materialized view 0.28 to 0.32 ms and its refresh 328 to 338 ms. The plan answers were the same every time. Yours will differ a little: other programs use the same server.

[`tests/test_category_tree.py`](../../tests/test_category_tree.py) checks without a database that the made-up tree is a real tree (one root, every parent exists, no loops, depths 1, 6, 23, 62, 5) and that its 71 leaves are exactly the English names in the Olist file. Its last test runs `category_tree.sql` and `shop_views.sql` inside a transaction that it throws away, and checks that the view keeps all 32,951 products and that the department revenues add up to 13,591,643.70; it is skipped when the database is not running.

### What you built

- A made-up category tree, `category_tree`, clearly marked as invented, with the 71 real categories as its leaves: [`category_tree.sql`](../../sql/017-ctes-subqueries-and-views/category_tree.sql)
- The view `product_departments`, the materialized view `department_sales` with a unique index, the function `category_path()` and the procedure `refresh_shop_summaries()`: [`shop_views.sql`](../../sql/017-ctes-subqueries-and-views/shop_views.sql)
- Four practice files with subqueries, CTEs, recursive walks and saved results, and a timing script: [`sql/017-ctes-subqueries-and-views/`](../../sql/017-ctes-subqueries-and-views/)
- Tests: [`tests/test_category_tree.py`](../../tests/test_category_tree.py)

**For the assistant:** sales by department come from `department_sales`, and a product's department from `product_departments`. Remember that the departments and groups are made up; only the 71 leaf categories come from Olist. After the loader runs, `shop_views.sql` must be run again.

## Quiz after

These questions are about what you built and saw. Write your answer on the **Your answer** line under each question. Answer all 10 first, and only then check them in [Answers: quiz after](#answers-quiz-after) at the end of this page.

Reminder: a **subquery** is a query in brackets inside another query; a **CTE** is a named step, `WITH name AS (...)`; a **view** is a saved query that runs again on every read; a **materialized view** is a saved query whose result is stored.

**1.** "Sellers with at least 100 items" took 20.3 s as a correlated subquery and 21.4 ms with `GROUP BY`. Why was the correlated one so slow?

- A. Its inner query uses the seller of the outer row, so it ran once for each of the 3,095 sellers, and with no index on `seller_id` each run read all 112,650 items: about 349 million rows
- B. Subqueries are always about a thousand times slower than CTEs
- C. It counted the items of every seller twice
- D. psql printed every row it read

**Your answer:**

**2.** Priya's question took 729 ms as five CTEs and 727 ms as nested subqueries. What does this tell you about choosing a CTE?

- A. CTEs are always faster, but only on bigger data
- B. Nested subqueries are wrong and should never be used
- C. The CTE version gave different numbers
- D. Here a CTE is a choice for the reader, not for speed: the same work, written so that it reads from top to bottom with a name for each step

**Your answer:**

**3.** For the CTE `per_order`, used once, and the same query as a subquery in `FROM`, PostgreSQL produced the same plan, line for line. Why?

- A. PostgreSQL ran the CTE twice to be safe
- B. The CTE was stored on disk as a table
- C. In PostgreSQL 12 and newer, a CTE read only once is folded into the main query, exactly like a subquery
- D. The two queries return different results, but plans do not show results

**Your answer:**

**4.** In Priya's question, the step `item_categories` is read by two later steps, and the plan shows two `CTE Scan` steps. What does PostgreSQL do with that step?

- A. It computes it twice, once for each reader
- B. It refuses the query until you choose MATERIALIZED or NOT MATERIALIZED
- C. It computes it once and stores its rows while the query runs, and both readers read the stored rows
- D. It creates a permanent table named item_categories

**Your answer:**

**5.** A recursive CTE walked our tree from the root and found 1, 6, 23, 62 and 5 rows in its rounds. Why did it stop?

- A. A recursive CTE always stops after five rounds
- B. It reached the 3-second limit
- C. It ran out of memory
- D. The sixth round found no new rows: the categories found last had no children

**Your answer:**

**6.** Inside a transaction we put `kitchen` inside `small_appliances`. Walking up from `small_appliances` with `UNION ALL` and a step counter never ended, and the version with `CYCLE category SET is_cycle USING visited` returned 4 rows. What happened?

- A. The CYCLE version skipped half of the tree
- B. UNION ALL is slower than UNION
- C. The tree had too many levels for PostgreSQL
- D. The parents now form a loop (small_appliances, appliances, kitchen, small_appliances, ...); CYCLE remembers the categories each row has passed and stops when one comes back, while the plain walk goes round forever

**Your answer:**

**7.** Reading department sales through a plain view took 332 ms; through the materialized view 0.29 ms. Why?

- A. The materialized view has an index on department, and indexes make every query a thousand times faster
- B. The plain view was read from disk, the materialized view from memory
- C. A plain view stores only the query and runs it again on every read (joining 112,650 items with the tree); the materialized view stores the 7 result rows
- D. The plain view counted every item twice

**Your answer:**

**8.** Inside a transaction we added 1,000,000 to one item's price. The plain view showed 3,809,852.93 for "leisure", the materialized view 2,809,852.93. After `CALL refresh_shop_summaries()` it also showed 3,809,852.93. What does that show?

- A. The materialized view had a bug
- B. A materialized view shows the data of its last refresh; it is stale until it is refreshed, while a plain view is always fresh
- C. The plain view read the wrong price
- D. Transactions make materialized views read-only

**Your answer:**

**9.** `practice_5_save_it.sql` made the temporary table `order_values` with 98,666 rows. A new psql command right after it got `relation "order_values" does not exist`. Why?

- A. The temporary table was empty
- B. A temporary table is visible only to the connection that made it, and is deleted when that connection ends
- C. The new command used another database
- D. The temporary table had no primary key

**Your answer:**

**10.** We use `category_path(category)` inside a `SELECT`, and start `refresh_shop_summaries()` with `CALL`. What is the difference between the two?

- A. `category_path` is a function: it returns a value and can be used inside a query, once per row; `refresh_shop_summaries` is a procedure: it is started on its own, returns nothing, and may commit inside
- B. There is none: CALL and SELECT are two names for the same thing
- C. A function can only be written in Python, a procedure only in SQL
- D. A procedure is always faster than a function

**Your answer:**

**Done?** Check yourself in [Answers: quiz after](#answers-quiz-after).

## Interview questions

After this iteration you can answer these. Pick two, say your answer out loud in under 2 minutes, then compare with the [model answers](#answers-interview-questions) at the end of this page.

A few words appear in almost every question:

- **Subquery:** a query in brackets inside another query. **Correlated** when it uses the outer query's current row and so runs once per row.
- **CTE:** a named step of a query, `WITH name AS (...)`. **Recursive** when it repeats a step on its own rows, to walk a tree.
- **View / materialized view:** a saved query that runs again on every read / a saved query whose result is stored and must be refreshed.
- **Stored procedure / user-defined function:** code of your own kept inside the database: started with CALL / returning a value inside a query.

### Data engineering

**1. When do you use a CTE, a subquery, a temporary table or a view?**

*Think of how long each one lives, whether it stores rows, who can see it, and what the database does with a CTE that is used once or twice.*

**2. Write a query that returns everyone under one manager in an organization chart, with their level.**

*A table of employees with the id of each one's manager is a tree. Think of the start, the repeated step, a level counter, and what happens if the data has a loop.*

**3. What is the difference between a view, a materialized view and a table? When would you choose each?**

*Think of what is stored, how fresh it is, what a read costs, and who refreshes it.*

**4. What are stored procedures and user-defined functions? Would you put business logic in them?**

*Think of where they run, how they are called, and what happens to testing, review and moving to another database.*

**5. A query with a correlated subquery is slow. How do you make it fast?**

*Think of how many times the inner query runs, and two ways to avoid it.*

### From the question banks

The folder [questions/](../../questions/) holds three lists of interview questions, with an estimate of how often each one is asked: **AI** (AI engineering), **DE** (data engineering) and **ML** (machine learning engineering). The number is the question's number in its list. This iteration prepares you for the questions below. Ask yourself each one. The last column says where on this page the answer is.

| Bank | Question | Where the answer is |
|---|---|---|
| DE 19 | What is the difference between a CTE, a subquery and a temporary table? What is a recursive CTE? | [Interview question 1](#answers-interview-questions), [Theory, parts 1 to 5](#1-a-query-inside-a-query-the-subquery) |
| DE 42 | Walk an organization chart with a recursive CTE | [Interview question 2](#answers-interview-questions), [Theory, part 4](#4-a-step-that-calls-itself-the-recursive-cte), [Practice, step 4](#4-walk-the-tree-2-min) |
| DE 60 | A materialized view, a view or a table: what is the difference? | [Interview question 3](#answers-interview-questions), [Theory, part 5](#5-keeping-a-result-temporary-table-view-materialized-view), [Practice, step 5](#5-save-it-for-everyone-and-measure-2-min) |
| DE 65 | What are stored procedures and user-defined functions? | [Interview question 4](#answers-interview-questions), [Theory, part 6](#6-code-inside-the-database-functions-and-procedures) |

## Finish

1. Add a row for this iteration to the [progress table](../README.md#progress), with your two quiz scores and the date, for example:

```
| 017 | [CTEs, subqueries and views](phase-01-sql-basics/017-ctes-subqueries-and-views.md) | Build | 6/10 | 9/10 | 2027-01-11 |
```

2. Add what you measured to the [scoreboard](../../docs/scoreboard.md), with your own numbers from step 5 of the practice (put the next free number in the first column):

```
| N | 017 · CTEs, subqueries and views | Reading sales by department from the materialized view department_sales (7 stored rows; refresh 330 ms) | 0.29 ms | the same query as a plain view: 332 ms | `uv run python sql/017-ctes-subqueries-and-views/time_queries.py` |
| N+1 | 017 · CTEs, subqueries and views | "Sellers with at least 100 items", counted once with GROUP BY | 21.4 ms | a correlated subquery: 20,292 ms | `uv run python sql/017-ctes-subqueries-and-views/time_queries.py` |
```

3. Update the counts in the README (how many iterations you have finished, how ready you are for each interview, how far the next milestone is):

```bash
uv run python scripts/build_roadmap.py
```

4. Save a snapshot of your work in git (the project's history) and upload it:

```bash
git status
git add -A
git commit -m "Iteration 017: CTEs, subqueries and views"
git push
```

## Answers

Open each part only after you have answered its questions.

### Answers: quiz before

**1. C.** Taught in 'Meet the data: load the shop into Postgres', theory part 6. A transaction is all or nothing: `COMMIT` saves every change and shows it to everyone, `ROLLBACK` throws every change away. This iteration uses that twice: to make a loop in the tree and to change a price on purpose, and then to undo both completely.
*Why not the others:* A: rolled-back changes are not saved for anyone. B: nothing is saved; there is nothing to back up. D: a rollback undoes the whole transaction, not one step.

**2. C.** Taught in 'Meet the data: load the shop into Postgres', theory part 6. NULL means "no value here", such as the delivery date of an order that has not arrived. It is not a value like 0 or an empty text. This iteration meets it in the root of the tree, whose parent is NULL, and in the view that turns a missing department into `unknown`.
*Why not the others:* A: 0 is a value; a price of 0 and no price are different facts. B: an empty text is a value too. D: a date column holding NULL holds no date at all.

**3. B.** Taught in 'Meet the data: load the shop into Postgres', theory part 6. `numeric(10, 2)` stores decimal numbers exactly, with 2 digits after the point; floating-point numbers store a close binary value, and a million additions drift by cents. That is why the department revenues of this iteration add up to exactly 13,591,643.70.
*Why not the others:* A: space is not the reason; numeric is often bigger. C: floating-point numbers have decimals; they are only not exact. D: keys have nothing to do with the type of the price.

**4. A.** Taught in 'Meet the data: load the shop into Postgres', theory part 6: the price of a loader that is safe to run twice is that whatever you build on its tables, such as an index or a view, is deleted with them. `CASCADE` means "also delete what depends on these tables". This iteration's views depend on the shop's tables, so after a reload you run `shop_views.sql` again.
*Why not the others:* B: a view points to the table it was made for; once that table is dropped, the view goes with it. C: CASCADE exists exactly so that it does not refuse. D: a view holds no rows of its own to keep.

**5. A.** Taught in 'Meet the data: load the shop into Postgres', theory part 3. PostgreSQL builds an index for every primary key, to check new rows quickly. That matters in this iteration: the correlated subquery over `order_id` could use the primary key's index (0.39 s), the one over `seller_id` had none and read the whole table 3,095 times (20.3 s).
*Why not the others:* B: an index holds the key's values and pointers to the rows, not a second copy of the table. C: backups are a separate matter; the volume holds the database's files. D: views are created only when you ask for them.

**6. D.** Taught in 'Meet the data: load the shop into Postgres', practice step 3. `docker exec -it` runs a command inside the running container (`-it`: in this terminal, so you can type); the command is psql, with the user `orbit` and the database `orbit`. This iteration uses `-i` alone with `< file.sql`, so that psql reads a file instead of your typing.
*Why not the others:* A: PostgreSQL is already in the image. B: the database was created when the container first started. C: restarting is `docker compose ... restart`.

**7. A.** Taught in 'Meet the data: load the shop into Postgres', theory part 6. COPY streams a whole file in one command; one INSERT per row pays a trip to the server and back for each of 1.5 million rows. The same idea as this iteration's correlated subquery: doing something once per row, when it could be done once for all rows, is the classic slow path.
*Why not the others:* B: INSERT checks every key, like COPY. C: COPY stops at a bad row; it does not skip it. D: INSERT writes dates without trouble.

**8. D.** Taught in 'Meet the data: load the shop into Postgres', theory part 3. `pc_gamer` and `portateis_cozinha_e_preparadores_de_alimentos` have no English name in the translation table, so a foreign key would make the database refuse those 13 products. In this iteration they, and the 610 products with no category, are the 623 products that the view `product_departments` keeps under the department `unknown`.
*Why not the others:* A: table sizes do not matter for foreign keys. B: text columns can have foreign keys, as `order_id` does. C: the loader loads a table after the tables it points to; order was not the problem.

**9. B.** Taught in 'Serve the model as an API', theory part 6. The median is the middle of the sorted values, so a single slow run (the server was busy with another program's query) hardly moves it, while it pulls the average up. Other agents and people use the same database server, so every time on this page is a median.
*Why not the others:* A: it is not always smaller; for a symmetric spread the two are close. C: an average works with any number of runs; it is only easy to pull. D: the warm-up run is left out of both.

**10. D.** Taught in 'A client that survives errors', theory part 2. A timeout is the longest a client waits before it gives up. This iteration uses the database's own version, `statement_timeout = '3s'`, which stopped a walk around a loop in the tree after 3 seconds.
*Why not the others:* A: that would be a delay, not a timeout. B: a timeout is the client's limit; nothing is restarted. C: sending again is a retry, a separate choice.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress).

Now go back up and read the [theory](#theory).

### Answers: quiz after

**1. A.** The inner query mentions `s.seller_id`, the seller of the outer row, so PostgreSQL ran it 3,095 times. With no index on `seller_id`, each run read all 112,650 items: 3,095 × 112,650 = 348,651,750 rows. The `GROUP BY` version reads the items once and counts every seller in the same pass. Same answer, 239 sellers.
*Why not the others:* B: a subquery that runs once is as fast as anything else; only the correlated one ran per row. C: it counted each seller's items once, but did it with a full pass over the table each time. D: psql printed one number.

**2. D.** The CTE and the nested version did the same work, in about 730 ms each. A CTE gives each step a name and an order from top to bottom, writes the shared join once, and makes fixes such as "one score per order" visible. That is its value. When speed matters, check the plan.
*Why not the others:* A: on this data they were the same; a CTE is not faster by nature. B: nested subqueries are correct, only harder to read. C: both printed the same ten rows.

**3. C.** Since PostgreSQL 12, a CTE that is read once, and changes nothing, is folded into the main query, so the planner (the part of PostgreSQL that chooses the plan) sees exactly what it sees for the subquery in `FROM`. `time_queries.py` compared the two plans as text: `True`.
*Why not the others:* A: it ran once; the plans show no repetition. B: nothing is stored on disk; a CTE lives only while its query runs. D: both returned 1.142.

**4. C.** A CTE read more than once is materialized: computed once and kept while the query runs. The two `CTE Scan` steps in the plan are the two readers of the stored rows. With `NOT MATERIALIZED`, PostgreSQL copied the step into both places instead, and the plan became the same as the nested version's (730 ms against 727 ms: no real difference here).
*Why not the others:* A: that is what `NOT MATERIALIZED` asks for, not the default. B: both words are optional; PostgreSQL chooses when you do not. D: the stored rows disappear when the query ends.

**5. D.** A recursive CTE repeats its step on the rows of the last round and stops when a round finds nothing new. Round 4 found the 5 categories inside `appliances`; none of them has children, so round 5 found nothing.
*Why not the others:* A: there is no fixed number of rounds; a deeper tree takes more. B: the 3-second limit was only set for the loop at the end of the file. C: 97 rows are tiny.

**6. D.** After the change, following the parents goes round: small_appliances → appliances → kitchen → small_appliances. Each round finds a "new" row (its step counter is one higher), so `UNION ALL` never runs out, and the walk ran until the 3-second `statement_timeout` stopped it. `CYCLE` keeps the list of categories each row has visited; the fourth row came back to `small_appliances`, got `is_cycle = true`, and the walk stopped there.
*Why not the others:* A: there was nothing more to find: those four rows are the whole loop. B: the problem was the loop, not the speed of UNION ALL. C: PostgreSQL walks much deeper trees; this one is only five levels deep.

**7. C.** A plain view is a saved query: each read runs the recursive walk of the tree and joins it with 112,650 items, 332 ms every time. A materialized view ran that work once, at its last refresh, and stored the 7 rows; a read takes 0.29 ms.
*Why not the others:* A: the unique index is there so that the view can be refreshed CONCURRENTLY; with 7 rows, the reading is fast with or without it. B: both read data that sits in memory after the warm-up run. D: the two gave the same numbers.

**8. B.** The materialized view keeps the rows of its last refresh. After the price change, the plain view (always fresh) showed the new revenue, the materialized view the old one. `CALL refresh_shop_summaries()` ran `REFRESH MATERIALIZED VIEW CONCURRENTLY`, and then it showed the new one too. The `ROLLBACK` then undid the price and the refresh.
*Why not the others:* A: stale until refreshed is how a materialized view is meant to work. C: the plain view read the price of now, inside the transaction. D: the materialized view was refreshed inside the transaction.

**9. B.** A temporary table belongs to the connection that created it: only that connection sees it, and the database deletes it when the connection ends. The psql that ran the file ended with the file; the next command was a new connection.
*Why not the others:* A: it had 98,666 rows; and even an empty table would exist. C: both commands used `-d orbit`. D: keys have nothing to do with whether a table exists.

**10. A.** `category_path()` is a user-defined function: it returns a text and can sit inside a `SELECT`, called once per row. `refresh_shop_summaries()` is a stored procedure: it is started on its own with `CALL`, returns nothing, and could `COMMIT` between its steps when it is not called inside an open transaction.
*Why not the others:* B: a function cannot be CALLed in PostgreSQL, and a procedure cannot stand inside a SELECT. C: both of ours are written in SQL or PL/pgSQL, PostgreSQL's own language. D: speed depends on what the code does, not on its kind.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress) next to your quiz-before score.

Next: the [interview questions](#interview-questions).

### Answers: interview questions

Read these only after you have answered out loud. The words in **bold** are the proper technical terms: use them in a real interview. The plain explanation next to each one is for you, so you understand what you are saying.

#### 1. When do you use a CTE, a subquery, a temporary table or a view?

- A **subquery** is a query inside a query: a **scalar** one in `WHERE` (one value), a list with `IN`, a **derived table** in `FROM`. Good for one small piece used once. A **correlated** subquery runs once per outer row; watch it on big tables.
- A **CTE** (`WITH name AS (...)`) names a step. Use it for **readability**: a long query reads from top to bottom, each step has a name, a step can be used twice, and you can test a query step by step. It lives for one statement. A **recursive CTE** (`WITH RECURSIVE`) walks trees and chains of unknown depth.
- **Performance:** in PostgreSQL 12 and newer a CTE used once is **inlined** (planned exactly like a subquery: on our data, the same plan line for line); a CTE used more than once is **materialized** once and read from memory, without indexes. `MATERIALIZED` / `NOT MATERIALIZED` override. Older PostgreSQL always materialized ("optimization fence"); other engines differ, so check the plan.
- A **temporary table** stores rows for one **session** (connection) and is dropped at its end. Use it when several statements reuse a big in-between result, when you want an **index** on it, or to debug a long pipeline step by step. Run `ANALYZE` on it; the automatic cleaner does not.
- A **view** is a saved query, shared by everyone, always fresh, no stored rows: use it to give one name and one definition to logic that many people use, and to hide complexity or columns. A **materialized view** stores the result for fast reads of expensive summaries that may be a little old.
- A one-liner for the interview: "Subquery for a small piece used once, CTE to make a long query readable or recursive, temp table when several statements reuse an intermediate result and I want indexes or statistics on it, view when the logic should be shared and always fresh."

#### 2. Write a query that returns everyone under one manager in an organization chart, with their level.

With a table `employees (id, name, manager_id)`, where `manager_id` is the id of the person's manager (NULL for the head of the company):

```sql
WITH RECURSIVE team AS (
    -- start: the manager we ask about, at level 0
    SELECT id, name, manager_id, 0 AS level, ARRAY[id] AS path
    FROM employees
    WHERE id = 42
    UNION ALL
    -- step: the people whose manager was found in the last round, one level lower
    SELECT e.id, e.name, e.manager_id, t.level + 1, t.path || e.id
    FROM employees AS e
    JOIN team AS t ON e.manager_id = t.id
    WHERE NOT e.id = ANY (t.path)       -- protection: never visit a person twice on one path
      AND t.level < 20                  -- and a depth limit
)
SELECT level, name FROM team ORDER BY path;
```

- The **anchor** (start) runs once; the **recursive member** (step) runs on the rows of the previous round; the recursion ends when a round returns no rows.
- `path`, an array of the ids on the way down, gives an order that shows the tree (each person right under their manager) and protects against **cycles** (bad data in which someone manages their own manager). In PostgreSQL 14+ `CYCLE id SET is_cycle USING path` does it in one line; `SEARCH DEPTH FIRST BY id SET ordercol` gives the order.
- Variations: walk **up** (the chain of managers above one person: join `e.id = t.manager_id`); count the people under each manager; find the depth of the chart. Our version in this iteration walks a made-up tree of product categories, 97 rows, 5 levels.
- For very large or very often read hierarchies, mention the alternatives: a **closure table** (every ancestor-descendant pair stored), or PostgreSQL's `ltree` type for paths.

#### 3. What is the difference between a view, a materialized view and a table? When would you choose each?

- **View:** a stored query, no stored data. Every read runs the query on current data: always fresh, costs the full query (our department sales: 332 ms per read). Use it for one shared definition of logic, for security (show some columns only), and as a stable name while the tables under it change.
- **Materialized view:** a stored query **and** its stored result. Reads are as fast as a table (0.29 ms), but the data is as old as the last `REFRESH` (330 ms for ours). A plain refresh blocks readers; `REFRESH ... CONCURRENTLY` needs a unique index and lets them read meanwhile. PostgreSQL refreshes only when told (a scheduler or a procedure); some warehouses, such as Snowflake or BigQuery, can keep them up to date automatically for some queries. Use it for expensive summaries read often, where some delay is fine: dashboards.
- **Table:** data you own, written by a program (a pipeline, an application). Use it when the data is the source of truth, when the build has many steps or needs checks before readers see it, or when you need full control over when and how it changes (for example appending only new days instead of recomputing everything, which a PostgreSQL materialized view cannot do).
- In a warehouse built with dbt (a tool that builds tables from SQL files kept in git), the same choice appears as a model's **materialization**: view, table, incremental table, or materialized view.

#### 4. What are stored procedures and user-defined functions? Would you put business logic in them?

- A **user-defined function** returns a value (or a table) and is used inside queries: `SELECT category_path(category) FROM ...`. Written in SQL, in PL/pgSQL (PostgreSQL's procedural language), or in other languages that the database supports. Mark it `IMMUTABLE` (same input, same output, forever), `STABLE` (only reads the database) or `VOLATILE` (may change something or give a new answer each time, the default), so that the planner, the part of the database that chooses how to run a query, knows whether it may reuse a result.
- A **stored procedure** is started with `CALL`, returns nothing (or output parameters), and may control transactions: `COMMIT` in the middle, for example after each batch of a long job. A function cannot.
- **For:** the logic runs next to the data (no rows sent over the network), every client gets the same rules, and permissions can be given on the procedure instead of the tables.
- **Against:** they are often outside version control and code review, hard to unit-test and debug, tied to one database's language (moving from SQL Server to PostgreSQL means rewriting them), and a function called once per row can be as slow as a correlated subquery. Hidden logic in triggers and procedures is a classic source of surprises.
- **What I would say:** small, stable data rules and maintenance jobs (refreshing a summary, cleaning old partitions) are fine in the database, with their source in git and tests. Business logic that changes often belongs in version-controlled SQL models (dbt, a tool that builds tables from SQL files in git) or application code, where it is reviewed, tested and deployed like everything else.

#### 5. A query with a correlated subquery is slow. How do you make it fast?

- **Find out why:** a correlated subquery runs once per outer row. Without an index on the column it matches, each run scans the inner table: outer rows × inner rows. Ours: 3,095 sellers × 112,650 items ≈ 349 million rows, 20.3 s.
- **Rewrite as a set operation:** aggregate the inner table **once** with `GROUP BY` (in a CTE or a derived table) and join the result: 21.4 ms for the same 239 sellers. For "is there a match?" questions, `EXISTS` is fine: PostgreSQL turns it into a **semi-join** (a join that keeps each outer row once if it has at least one match), so it does not run per row.
- **Or index:** an index on the matching column (`order_items (seller_id)`) turns each run into a quick lookup; our per-order version, matched on the primary key, took 0.39 s. 'Indexes and query plans' shows how to see this with EXPLAIN.
- **Window functions** (a calculation over a group of rows that keeps every row, written with OVER) are another rewrite for "compare each row with its group's average": the phase on analytics SQL teaches them.
- **Check** with the plan (`EXPLAIN ANALYZE`) that the new version really reads less, and that the answer is the same.

---

<!-- nav:start -->
**Previous:** [016 · Indexes and query plans](016-indexes-and-query-plans.md) · **Next:** [018 · Drill: count things with Python](018-drill-count-things-with-python.md) · [Phase 01: The shop's database](README.md) · [Roadmap](../../ROADMAP.md)

**Next milestone:** *Your first model predicts which orders will arrive late.* (The first model, end to end, in 5 iterations)
<!-- nav:end -->
