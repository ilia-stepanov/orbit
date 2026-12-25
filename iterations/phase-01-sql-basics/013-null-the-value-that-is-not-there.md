# 013 · NULL: the value that is not there

`DE` · `Build` · [Phase 01: The shop's database](README.md) · 30 minutes

**Goal:** learn how the shop's database treats a missing value, NULL, and see it change real answers: two counts that should add up to all the products and do not, "the latest deliveries" that start with orders never delivered, and a query that says "no category is unsold" when five are. Find rows that have no partner in another table in three ways, and learn which way breaks. Add a NULL report to Orbit that shows how empty every column of the shop is.

**You will learn:** what NULL means and what it is not; why SQL answers "true", "false" or "unknown" (three-valued logic), and why a filter keeps only "true"; how NULL changes counts, averages, grouping, sorting and joins; how `IS NULL`, `IS DISTINCT FROM` and `COALESCE` handle it; the anti-join written as `LEFT JOIN ... IS NULL`, as `NOT EXISTS` and as `NOT IN`, and why `NOT IN` returns nothing at all when its list holds a NULL.

**Words you need first:**

- **Database, table, row, column:** from 'Meet the data: load the shop into Postgres'. Our database is **PostgreSQL**, in a container on our server, with the nine tables of the Olist shop (`orders`, `order_items`, `products`, ...).
- **SQL:** the language for asking a database questions. A question is a **query**.
- **psql:** PostgreSQL's own tool for typing SQL. `docker exec -i orbit-postgres psql -U orbit -d orbit` opens it inside the container.
- **SELECT ... FROM ... WHERE ... GROUP BY ... ORDER BY:** pick columns from a table, keep the rows for which a condition holds, make one group per value, sort ('SELECT and the order of execution').
- **JOIN / LEFT JOIN:** put the rows of two tables side by side where a condition holds; a LEFT JOIN also keeps the rows of the left table that found no partner ('Joins and their traps').
- **NULL:** the database's mark for "no value here", met in 'Meet the data: load the shop into Postgres' as the delivery date of an order that has not arrived. This page is about how it behaves.

> **From Priya, head of the shop:** I asked for the list of product categories that sold nothing since July, because every category page costs us money to keep up to date. The query came back empty, as if every category sold something, and then another query, written a different way, listed five. Please find out which answer is true and why the database gave two, and show the team how to write such questions so that this cannot happen again. I also want to know where our data has holes before we build reports on it.

## How to use this page

Everything for this iteration is on this one page. Work from top to bottom, and do not look at the answers before you have answered.

| Step | What you do | Time |
|---|---|---|
| [Quiz before](#quiz-before) | Answer 10 questions about earlier iterations, then check them | 5 min |
| [Theory](#theory) | Read the ideas behind this iteration | 5 min |
| [Practice](#practice) | Run three SQL files on the shop, the NULL report, and the tests | 10 min |
| [Quiz after](#quiz-after) | Answer 10 questions about what you did, then check them | 5 min |
| [Interview questions](#interview-questions) | Answer two out loud, then compare with the model answers | 5 min |
| [Finish](#finish) | Write down your scores and what you measured, and save your work | 2 min |
| [Answers](#answers) | All the answers, at the end of the page | |

## Quiz before

All 10 questions come back to what earlier iterations taught: most of them to the shop's database from 'Meet the data: load the shop into Postgres', which this iteration questions, and a few to older ideas about data and services. Each one is marked *review* with the iteration it comes from. Write your answer on the **Your answer** line under each question, or run `uv run python scripts/quiz.py 013` to answer by clicking. Answer all 10 first, and only then check them in [Answers: quiz before](#answers-quiz-before) at the end of this page.

A few words used below: a **table** holds rows (records) and columns (kinds of values); a **primary key** is the column whose value names exactly one row; a **foreign key** is a column whose values must exist as the primary key of another table; a **container** is a program running sealed off from the rest of the computer.

**1.** *(review: 'Meet the data: load the shop into Postgres')* `order_id` is the primary key of `orders`. Which new rows does the database refuse because of it?

- A. Rows whose order date lies in the future
- B. A row with an `order_id` that another row already has, and a row with no `order_id` at all
- C. Rows whose customer does not exist
- D. Nothing: a primary key only makes searching faster

**Your answer:**

**2.** *(review: 'Meet the data: load the shop into Postgres')* Prices are stored as `numeric(10, 2)`, not as `double precision`. Why?

- A. `double precision` cannot hold numbers above 1,000
- B. `numeric` takes less space on disk
- C. `numeric` is exact, which is right for money; `double precision` stores numbers that are only close, and a sum of a million prices would drift by a few cents
- D. PostgreSQL has no `double precision` type

**Your answer:**

**3.** *(review: 'Meet the data: load the shop into Postgres')* Why is there no foreign key from `products.product_category_name` to the table `category_translation` (the English names of the categories)?

- A. Foreign keys only work between tables of the same size
- B. 13 products use two categories that `category_translation` does not list, so the database would refuse them
- C. `category_translation` has no primary key
- D. Foreign keys make loading 100 times slower

**Your answer:**

**4.** *(review: 'Meet the data: load the shop into Postgres')* The loader loses its connection while it copies `order_items`, the sixth of the nine files. What is in the database afterwards?

- A. Exactly what was there before the run: everything happens in one transaction, and nothing was committed
- B. The first five tables, full, and half of `order_items`
- C. Nothing at all: the database deletes itself
- D. All nine tables, but empty

**Your answer:**

**5.** *(review: 'Meet the data: load the shop into Postgres')* Why does the loader use `COPY` instead of one `INSERT` per row?

- A. `INSERT` cannot add text values
- B. One `COPY` streams a whole file into a table, while one `INSERT` per row means 1.5 million commands, each a trip to the server and back
- C. `COPY` skips the checks of the keys, which makes it faster
- D. `INSERT` only works inside a transaction

**Your answer:**

**6.** *(review: 'Meet the data: load the shop into Postgres')* Our database runs in a container, not in a virtual machine (an imitation of a whole computer). What does the container share with the server?

- A. Nothing: it has its own copy of everything, operating system included
- B. Its files: every container sees all the files of the server
- C. The server's Linux kernel (the core of the operating system); that is why it starts in about a second and costs little memory
- D. Its password

**Your answer:**

**7.** *(review: 'Meet the data: load the shop into Postgres')* After the first start of the database, you change `POSTGRES_PASSWORD` in `.env` (the git-ignored file with the secrets) and restart the container. What happens?

- A. Nothing changes inside the database: the image uses that setting only on the first start, to create the database in an empty volume
- B. The database takes the new password at once
- C. The database refuses to start until you change it back
- D. The data is deleted and created again with the new password

**Your answer:**

**8.** *(review: 'Structured output')* The model reads a customer message into a form whose field `order_id` is "a text like OR-12345, or null". The message holds no order number. What should the field hold?

- A. `null`, JSON's "no value": an honest gap that a program can recognize
- B. `"N/A"` (not applicable), so that a person sees it was empty
- C. The most likely order number, so that the field is never empty
- D. An empty text, `""`

**Your answer:**

**9.** *(review: 'Serve the model as an API')* A report says that our server's p90 latency (the waiting time at the 90th percentile) is 15.4 seconds. What does that mean?

- A. On average, a request waited 15.4 seconds
- B. 90 requests waited exactly 15.4 seconds
- C. The slowest request waited 15.4 seconds
- D. 90 of every 100 requests waited 15.4 seconds or less; 10 waited longer

**Your answer:**

**10.** *(review: 'A client that survives errors')* A client asks our model server for a 300-token answer without streaming, and gives up after a 2-second timeout. What does the server do?

- A. It stops at once, because the connection closed
- B. It sends the answer to the next client in the queue
- C. It pauses and waits for the client to come back
- D. It does not notice, and writes the whole answer for nobody; the next request waits for it

**Your answer:**

**Done?** Check yourself in [Answers: quiz before](#answers-quiz-before), then come back and read the theory.

## Theory

What NULL is, how it changes every kind of query, and how to find rows that have no partner without falling into the trap Priya fell into. Every new word is explained the first time it appears. Every number comes from our copy of the shop on this server, from the files of the practice.

### 1. NULL: a hole, not a value

**NULL** is the database's mark for "there is no value here". It is not a value like the others. It is not 0, and it is not an empty text `''`. Think of a form on paper with one box left blank: a blank box does not say "zero", it says "nobody wrote anything here".

A blank can mean different things, and the database does not say which:

- **Not yet:** an order on its way has no delivery date yet. Of the 2,965 orders without `order_delivered_customer_date`, 1,107 have the status `shipped`.
- **Never, or does not apply:** a canceled order will never be delivered (619 of them).
- **Unknown:** 8 orders say `delivered` but have no delivery date. Somebody knows the date; our data does not.

The NULL report of the practice counts the holes of the whole shop. The biggest ones:

| Table, column | NULLs | of rows |
|---|---|---|
| `order_reviews.review_comment_title` | 87,656 | 99,224 (88.3%) |
| `order_reviews.review_comment_message` | 58,247 | 99,224 (58.7%) |
| `orders.order_delivered_customer_date` | 2,965 | 99,441 (3.0%) |
| `orders.order_delivered_carrier_date` | 1,783 | 99,441 (1.8%) |
| `products.product_category_name` (and three other product columns) | 610 | 32,951 (1.9%) |
| `orders.order_approved_at` | 160 | 99,441 (0.2%) |

**A NULL is not an empty text.** PostgreSQL keeps them apart: in our reviews no comment is `''`, but 9 comments hold only spaces, which is a value. (Oracle, another database, is the odd one out: it stores `''` as NULL.) A column marked `NOT NULL` (from 'Meet the data: load the shop into Postgres') can never hold a hole; every other column can, even if it has none today.

### 2. Three answers: true, false and unknown

Ask a person "is the price of this blank box equal to 10?" The honest answer is "I do not know". SQL answers the same way. Any comparison with NULL gives a third answer besides **true** and **false**: **unknown** (SQL writes it as NULL too). This is called **three-valued logic**.

```
NULL = 1      →  unknown        NULL + 1         →  NULL
NULL <> 1     →  unknown        'shop' || NULL   →  NULL   (|| glues two texts)
NULL = NULL   →  unknown        NULL IS NULL     →  true
```

`NULL = NULL` is not true: two blank boxes are not known to hold the same thing. (`<>` means "is not equal to".)

The words AND, OR and NOT follow common sense, with "unknown" meaning "could be either":

| a | b | a AND b | a OR b | NOT a |
|---|---|---|---|---|
| true | unknown | unknown | true | false |
| false | unknown | false | unknown | true |
| unknown | unknown | unknown | unknown | unknown |

Read the first row: "true AND unknown" could be true or false, so it is unknown; "true OR unknown" is true whatever the unknown turns out to be.

**The rule that causes the trouble:** `WHERE` keeps a row only when its condition is **true**. Unknown is thrown away, like false. Our measurement on the 32,951 products:

```
WHERE product_category_name =  'cama_mesa_banho'   →  3,029 products
WHERE product_category_name <> 'cama_mesa_banho'   → 29,312 products
                                          together   32,341 of 32,951
```

Every product is either in the category "bed, table and bath" or not, so the two should add up to 32,951. They miss 610: the products without a category, for which both conditions are unknown. A report of "products outside our biggest category" written with `<>` silently leaves them out.

Three tools see NULL:

- **`IS NULL` / `IS NOT NULL`**: the only tests made for NULL; they answer true or false, never unknown. `WHERE product_category_name = NULL` finds 0 rows (always), `WHERE product_category_name IS NULL` finds the 610.
- **`IS DISTINCT FROM`**: "are these two different?", treating NULL as an ordinary value: `NULL IS DISTINCT FROM NULL` is false, `NULL IS DISTINCT FROM 1` is true. `WHERE product_category_name IS DISTINCT FROM 'cama_mesa_banho'` finds 29,922 products: the 29,312 plus the 610.
- **Saying it in words:** `WHERE product_category_name <> 'cama_mesa_banho' OR product_category_name IS NULL` gives the same 29,922.

### 3. NULL in counts, averages, groups and sorting

An **aggregate function** turns many rows into one value. Each one treats NULL in its own way:

- **`count(*)`** counts rows, whatever they hold. **`count(column)`** counts only the rows where that column is not NULL. In the shop: `count(*)` of `orders` is 99,441, `count(order_delivered_customer_date)` is 96,476. The difference, 2,965, is the number of NULLs: `count(*) - count(column)` is how the NULL report counts holes.
- **`sum`, `avg`, `min`, `max`** skip NULLs. `avg(product_photos_qty)` divides the photos by the 32,341 products that have a number, not by all 32,951: it gives **2.189** photos per product.
- **No values at all:** `sum` of nothing (or of NULLs only) is NULL, not 0. `count` of nothing is 0.
- **`count(DISTINCT column)`** counts different values and skips NULL: the products have **73** different category names. `SELECT DISTINCT` lists different rows, and there NULL counts: **74** rows, the 73 names and one NULL.
- **`GROUP BY`** puts all NULLs into **one** group. Here SQL treats NULLs as equal, against the rule of part 2: all 610 products without a category form one group, the 18th biggest of the 74.

**Sorting.** PostgreSQL sorts NULL as if it were bigger than every value: last in `ORDER BY ... ASC` (smallest first, the default), **first** in `ORDER BY ... DESC` (largest first). "The three most recent deliveries", `ORDER BY order_delivered_customer_date DESC LIMIT 3`, gave three orders with the status `invoiced`, `shipped` and `invoiced`: never delivered at all. Adding **`NULLS LAST`** gave the right ones, delivered on 2018-10-17, 10-11 and 10-02. (Other databases differ: MySQL and SQL Server sort NULL as the smallest value, so the same query works there and breaks in `ASC`. Write `NULLS FIRST` or `NULLS LAST` whenever a column can be empty.)

### 4. COALESCE: filling a hole, and what it costs

**`COALESCE(a, b, c, ...)`** gives the first of its values that is not NULL. `COALESCE(NULL, 'pc_gamer', 'unknown')` is `'pc_gamer'`; `COALESCE(NULL, NULL, 'unknown')` is `'unknown'`. Other databases have a two-value version under other names: `IFNULL` (MySQL, SQLite), `ISNULL` (SQL Server), `NVL` (Oracle). Its partner **`NULLIF(a, b)`** does the opposite: it gives NULL when `a` equals `b`, and `a` otherwise. Its classic use: `total / NULLIF(count, 0)` gives NULL instead of a "division by zero" error.

Filling a hole changes the question. Two measurements:

- `avg(product_photos_qty)` = **2.189**, `avg(COALESCE(product_photos_qty, 0))` = **2.148**. The second one claims that the 610 products without a number have no photos. Nobody knows that.
- The average value of an order: **137.75** reais over the 98,666 orders that have items, **136.68** over all 99,441 when an order without items counts as 0.

Neither number is wrong. They answer different questions ("average over what we know" and "average when a hole counts as zero"), and the query must say which one it answers. Use COALESCE when the hole really means a value (no items means a revenue of 0) or for display (`'unknown'` on a report), not to make NULLs go away.

### 5. NULL in joins

A **join** keeps a pair of rows when its condition (`ON ...`) is **true**. For a NULL key the condition is unknown, so a row with a NULL key never finds a partner, not even another NULL.

- `products JOIN category_translation ON t.product_category_name = p.product_category_name` gives **32,328** rows: the 610 products without a category and the 13 with an untranslated one drop out without a word.
- A **LEFT JOIN** keeps all 32,951 products and fills the columns of `category_translation` with NULL where nothing matched. Now a NULL means "no partner", not "empty in the data". `COALESCE(t.product_category_name_english, p.product_category_name, 'unknown')` gives every product a label: the English name; else the Portuguese name (10 products in `portateis_cozinha_e_preparadores_de_alimentos`, 3 in `pc_gamer`); else `unknown` (610).
- **Sums after a LEFT JOIN.** 775 orders have no items. Joined to `order_items`, they get one row with NULL prices, and `sum(i.price)` for them is NULL. `COALESCE(sum(i.price), 0)` turns "no items" into a revenue of 0.

### 6. The anti-join: rows with no partner, in three ways

An **anti-join** keeps the rows of one table that have **no** partner in another: "orders that never got a review", "customers who never ordered". A join keeps the rows that match; the anti-join keeps the ones that do not. SQL has three common ways to write it. A **subquery** is a query inside another query, in brackets.

```sql
-- Way 1: LEFT JOIN, then keep the rows where the right side stayed empty
SELECT count(*) FROM orders o
LEFT JOIN order_reviews r ON r.order_id = o.order_id
WHERE r.order_id IS NULL;

-- Way 2: NOT EXISTS: keep the order if no review row points to it
SELECT count(*) FROM orders o
WHERE NOT EXISTS (SELECT 1 FROM order_reviews r WHERE r.order_id = o.order_id);

-- Way 3: NOT IN: keep the order if its id is not in the list of reviewed order ids
SELECT count(*) FROM orders o
WHERE o.order_id NOT IN (SELECT r.order_id FROM order_reviews r);
```

All three gave **768** orders without a review (646 of them delivered: buyers who never wrote one). `EXISTS (subquery)` is true when the subquery returns at least one row; what it selects does not matter, so `SELECT 1` is the custom. In way 1, `WHERE r.order_id IS NULL` tests a column that is never NULL in `order_reviews` itself, so a NULL there can only mean "no partner".

The interview classic is "customers who never placed an order". In Olist a customer row is made for every order, so the three ways all answer **0**: the shop has no such customers. The pattern is the same as above, with `customers` and `orders`.

### 7. The NOT IN trap

`x NOT IN (a, b, c)` means `x <> a AND x <> b AND x <> c`. If the list holds a NULL, one part is `x <> NULL`, which is unknown, and by the table of part 2 the whole AND can only be false or unknown, **never true**:

```
3 NOT IN (1, 2)     = (3 <> 1) AND (3 <> 2)     = true AND true     = true
3 NOT IN (1, NULL)  = (3 <> 1) AND (3 <> NULL)  = true AND unknown  = unknown
```

So `NOT IN` with a NULL in its list keeps **no row at all**, without an error or a warning. (`IN` is safe: `1 IN (1, NULL)` is "true OR unknown", which is true.)

This is what happened to Priya. Her question: which of the 71 categories with an English name sold nothing since 1 July 2018? Since then 14,341 items were sold, and **79** of them are products without a category, so the list "categories that sold" holds a NULL.

- `NOT EXISTS` found **5** categories: `cds_dvds_musicais`, `fashion_roupa_infanto_juvenil`, `la_cuisine`, `seguros_e_servicos` and `tablets_impressao_imagem`.
- `NOT IN` found **0**, an empty answer that reads "every category sold something".
- The repair for `NOT IN`: take the NULLs out of the list (`... AND p.product_category_name IS NOT NULL` in the subquery), and it finds the same 5. The better repair: write `NOT EXISTS`, which compares row by row and never meets the NULL as a list item.

**NULL on the other side.** `NOT IN` also drops the rows whose **own** value is NULL, because `NULL NOT IN (...)` is unknown. "Products whose category has no English name": `NOT IN` finds **13**, `NOT EXISTS` and the LEFT JOIN find **623** (the 13 plus the 610 without a category). Which is right depends on the question: "categories we forgot to translate" (13) or "products we cannot show in English" (623). Decide on purpose, and write `IS NULL` into the query when you mean the holes.

### 8. Which way is fastest?

On our server, the three ways of part 6 take the same time: medians of **41 to 43 ms** each, over 7 runs, measured twice. The reason is in the database's **plan**, the steps it chooses to run a query ('Indexes and query plans' shows how to read one): all three become the same **hash anti-join**. PostgreSQL puts the review ids into a **hash table** (a structure that answers "is this id in here?" in one step, like a cloakroom ticket) and looks up every order once.

For `NOT IN` that is new. PostgreSQL 19's release notes say: "Allow `NOT IN` clauses to be converted to more efficient `ANTI JOIN`s when NULLs are not present". It can do so here because `orders.order_id` and `order_reviews.order_id` are both `NOT NULL`. When it cannot prove that there are no NULLs (a column without `NOT NULL`, or any PostgreSQL before 19), `NOT IN` must keep its strange meaning, and runs differently: it builds a hash table of the whole list only if the list fits into **`work_mem`** (the memory one step of a query may use, 4 MB by default), and otherwise compares every row with the whole list.

We tried both. To hide the `NOT NULL` from the **planner** (the part of the database that chooses the plan) we glued an empty text to each id (`r.order_id || ''`: the same value, but PostgreSQL can no longer prove it is never NULL), and lowered `work_mem` to 1 MB, as if the table were a few times bigger:

| Query (768 orders without a review) | work_mem | Time |
|---|---|---|
| `NOT IN`, list that may hold NULL, hash table fits | 4 MB | 96 ms (median of 7) |
| `NOT IN`, list that may hold NULL, does not fit | 1 MB | stopped after **120 s**, unfinished |
| `NOT EXISTS`, the same comparison | 1 MB | 59 ms (median of 7) |

Without the hash table, `NOT IN` compares up to 99,441 orders with 99,224 ids each, about 10 billion comparisons. `NOT EXISTS` turns into a hash anti-join that spills to disk in pieces when memory is short. The commands, if you want to see it yourself (the slow one keeps one core busy for two minutes):

```bash
docker exec orbit-postgres psql -U orbit -d orbit -c "SET work_mem = '1MB'" -c "SET statement_timeout = '120s'" -c '\timing on' \
  -c "SELECT count(*) FROM orders o WHERE o.order_id NOT IN (SELECT r.order_id || '' FROM order_reviews r)"
docker exec orbit-postgres psql -U orbit -d orbit -c "SET work_mem = '1MB'" -c '\timing on' \
  -c "SELECT count(*) FROM orders o WHERE NOT EXISTS (SELECT 1 FROM order_reviews r WHERE r.order_id || '' = o.order_id)"
```

The rule that follows: **write anti-joins with `NOT EXISTS`** (or `LEFT JOIN ... IS NULL`). It is always right, and never slower. Use `NOT IN` only with a short list of fixed values that you typed yourself, such as `order_status NOT IN ('canceled', 'unavailable')`.

### Key terms

| Term | Meaning |
|---|---|
| **NULL** | The database's mark for "no value here": not zero, not an empty text; it can mean not yet, does not apply, or unknown |
| **Three-valued logic** | SQL's logic with three answers, true, false and unknown; every comparison with NULL is unknown |
| **Unknown** | The third answer of three-valued logic; WHERE, ON and HAVING throw it away like false |
| **IS NULL / IS NOT NULL** | The tests made for NULL; they answer only true or false |
| **IS DISTINCT FROM** | A comparison that treats NULL as an ordinary value: NULL IS DISTINCT FROM NULL is false |
| **count(\*) / count(column)** | The number of rows / the number of rows where that column is not NULL |
| **COALESCE** | Gives the first of its values that is not NULL, such as COALESCE(sum(price), 0) |
| **NULLIF** | NULLIF(a, b) gives NULL when a equals b, else a; used to avoid division by zero |
| **NULLS FIRST / NULLS LAST** | Where ORDER BY puts the NULLs; PostgreSQL's default is last in ASC and first in DESC |
| **Anti-join** | The rows of one table that have no partner in another, such as orders without a review |
| **NOT EXISTS** | True when a subquery returns no row; the safe way to write an anti-join |
| **NOT IN** | True when a value is not in a list; never true when the list holds a NULL |
| **Subquery** | A query inside another query, in brackets |
| **work_mem** | The memory one step of a PostgreSQL query may use before it falls back to slower methods; 4 MB by default |

### Common mistakes

- Writing `WHERE column = NULL` or `<> NULL`: always unknown, so no row. Write `IS NULL` / `IS NOT NULL`.
- Expecting `column <> 'x'` to return the rows where the column is NULL (it misses them: 610 products in our test).
- Using `NOT IN (SELECT ...)` against a column that can hold NULL: one NULL in the list, and the answer is empty.
- Using `count(column)` when you mean the number of rows, or `count(*)` when you mean the number of known values.
- Filling NULLs with 0 before an average without deciding that "unknown" really means 0.
- Sorting a column with NULLs in `DESC` order without `NULLS LAST`, so the "top" rows are the empty ones.
- Forgetting that `sum` over no rows is NULL, so a total after a LEFT JOIN shows a hole instead of 0.
- Joining on a column with NULLs and not noticing that those rows disappear (623 products without an English name).
- After a LEFT JOIN, putting a condition on the right table into `WHERE` (`WHERE r.review_score = 5`): the NULL rows fail it, and the LEFT JOIN quietly becomes an ordinary join. Put such a condition into `ON`.
- Treating a NULL that a LEFT JOIN made ("no partner") as if it came from the data ("empty value"), or the other way round.

### Read more

- PostgreSQL docs, [*Comparison Functions and Operators*](https://www.postgresql.org/docs/current/functions-comparison.html): `IS NULL`, `IS DISTINCT FROM`, and why `= NULL` does not work.
- PostgreSQL docs, [*Subquery Expressions*](https://www.postgresql.org/docs/current/functions-subquery.html): `EXISTS`, `IN` and `NOT IN`, with the exact rule for NULLs.
- PostgreSQL docs, [*Conditional Expressions*](https://www.postgresql.org/docs/current/functions-conditional.html): `COALESCE` and `NULLIF`.
- PostgreSQL docs, [*Aggregate Functions*](https://www.postgresql.org/docs/current/functions-aggregate.html) (which ones skip NULLs) and [*Sorting Rows (ORDER BY)*](https://www.postgresql.org/docs/current/queries-order.html) (`NULLS FIRST` and `NULLS LAST`).
- [*PostgreSQL 19 release notes*](https://www.postgresql.org/docs/19/release-19.html), the optimizer section: `NOT IN` turned into an anti-join when NULLs are not present.
- The paper of this phase, Edgar Codd's *A Relational Model of Data for Large Shared Data Banks* (1970), has no NULL yet. Codd added missing values to the model later, and the three-valued logic that came with them is still argued about.

## Practice

Everything runs in one **terminal** (the text window where you type commands), in the project folder: `cd ~/orbit`. The database container must be running (`docker compose -f infra/docker-compose.yml ps` says `healthy`). No graphics card is needed. **Nothing in this practice changes the database**: the three SQL files and the NULL report only read.

The SQL files are in [`sql/013-null-the-value-that-is-not-there/`](../../sql/013-null-the-value-that-is-not-there/). Each one starts with a comment that lists its steps, and every query has a comment that says what it shows. Open each file next to the terminal while it runs. You feed a file to **psql** (PostgreSQL's tool for typing SQL) inside the container like this: `docker exec -i orbit-postgres psql -U orbit -d orbit < file.sql`. (`docker exec -i` runs a command inside the running container and hands it the file; `-U orbit` is the user, `-d orbit` the database.) Each file starts with `\pset null 'NULL'`, a psql setting that prints the word NULL in an empty cell; otherwise you would see nothing there.

### 1. Three answers: true, false and unknown (2 min)

```bash
docker exec -i orbit-postgres psql -U orbit -d orbit < sql/013-null-the-value-that-is-not-there/1_three_valued_logic.sql
```

What to look for, in the order of the file:

- The first row: `NULL = 1`, `NULL <> 1`, `NULL = NULL`, `NULL + 1` and `'shop' || NULL` all print NULL (unknown). Only `NULL IS NULL` prints `t` (true).
- `in_category` 3,029, `not_in_category` 29,312, `all_products` 32,951: 610 products are in neither count.
- `= NULL` finds 0 of them, `IS NULL` finds 610.
- With `OR ... IS NULL`, and with `IS DISTINCT FROM`, "not in this category" finds 29,922.
- The last row: `1 IN (1, NULL)` is `t`, `3 IN (1, NULL)` is NULL, `3 NOT IN (1, 2)` is `t`, `3 NOT IN (1, NULL)` is NULL. Keep that last one in mind for step 3.

### 2. Counts, sorting, joins and COALESCE (3 min)

```bash
docker exec -i orbit-postgres psql -U orbit -d orbit < sql/013-null-the-value-that-is-not-there/2_counts_joins_coalesce.sql
```

What our database answered:

```
 orders | with_delivery_date | without_delivery_date
  99441 |              96476 |                  2965

 avg_of_known | avg_with_null_as_0 | known_values
        2.189 |              2.148 |        32341
```

- **Counts:** `count(*)` against `count(order_delivered_customer_date)`, and below it the statuses of the 2,965 orders without a date: 1,107 `shipped` (not yet), 619 `canceled` (never), 8 `delivered` (unknown).
- **Averages:** `avg` divides by the 32,341 known photo counts; with `COALESCE(..., 0)` it divides by all 32,951.
- **Distinct and groups:** 73 different category names by `count(DISTINCT ...)`, 74 rows by `SELECT DISTINCT`, and one group `NULL | 610` by `GROUP BY`.
- **Sorting:** the first "latest deliveries" are three orders with an empty date; with `NULLS LAST` they are deliveries of October 2018.
- **Joins:** the plain join keeps 32,328 products. The LEFT JOIN with `COALESCE` labels the rest: `unknown` 610, `portateis_cozinha_e_preparadores_de_alimentos` 10, `pc_gamer` 3.
- **Sums:** orders without items have `revenue` NULL and `revenue_or_0` 0; the average order value is 137.75 per order with items and 136.68 per order.

### 3. Three ways to find what is missing (3 min)

```bash
docker exec -i orbit-postgres psql -U orbit -d orbit < sql/013-null-the-value-that-is-not-there/3_anti_joins.sql
```

An **anti-join** keeps the rows of one table that have no partner in another. The file answers three questions:

1. **Orders without a review:** `left_join_is_null`, `not_exists` and `not_in` all say **768**. No NULL is involved: `order_reviews.order_id` is `NOT NULL`.
2. **Customers who never ordered:** `0 | 0 | 0`. In Olist every customer row belongs to an order.
3. **Priya's question**, categories without a sale since 1 July 2018: `NOT EXISTS` lists 5 categories; `NOT IN` lists `(0 rows)`. The next query shows why: of the 14,341 items sold since then, 79 have no category, so the list holds a NULL. With `IS NOT NULL` inside the subquery, `NOT IN` lists the same 5.

The last query puts the NULL on the other side: products without an English category name are `not_in` 13, `not_exists` 623, `left_join` 623.

Priya's answer: the five categories are real. `cds_dvds_musicais` (music CDs and DVDs), `fashion_roupa_infanto_juvenil` (children's clothes), `la_cuisine`, `seguros_e_servicos` (security and services) and `tablets_impressao_imagem` (tablets, printing, image) sold nothing since July. The empty answer came from `NOT IN` and 79 products that have no category.

### 4. The NULL report, and the tests (2 min)

```bash
uv run python -m orbit.data.nulls
```

[`src/orbit/data/nulls.py`](../../src/orbit/data/nulls.py) is the new piece of Orbit. It takes the table definitions of the loader (`SHOP_TABLES` in [`shop_db.py`](../../src/orbit/data/shop_db.py)), finds every column without `NOT NULL`, writes one query per table of the form `SELECT count(*), count(*) - count(column), ... FROM table`, and prints the columns with holes. Open it: the top lists its steps, and every function says what goes in and what comes out. What it printed on our server, in about a quarter of a second:

```
table           column                               NULLs    of rows   share
products        product_category_name                  610     32,951   1.85%
products        product_name_lenght                    610     32,951   1.85%
products        product_description_lenght             610     32,951   1.85%
products        product_photos_qty                     610     32,951   1.85%
products        product_weight_g                         2     32,951   0.01%
products        product_length_cm                        2     32,951   0.01%
products        product_height_cm                        2     32,951   0.01%
products        product_width_cm                         2     32,951   0.01%
orders          order_delivered_customer_date        2,965     99,441   2.98%
orders          order_delivered_carrier_date         1,783     99,441   1.79%
orders          order_approved_at                      160     99,441   0.16%
order_reviews   review_comment_title                87,656     99,224  88.34%
order_reviews   review_comment_message              58,247     99,224  58.70%

May be empty, but no NULL today (0): -
```

Every column that may be empty is empty somewhere. The model that predicts late orders, later in the course, starts from the line `order_delivered_customer_date 2,965`: an order without a delivery date cannot teach it whether it was late.

Then the tests:

```bash
uv run pytest tests/test_nulls.py
```

[`tests/test_nulls.py`](../../tests/test_nulls.py) uses **SQLite**, the small database that comes inside Python, with a few rows in memory: it follows the same NULL rules as PostgreSQL. It checks the queries the report writes, the report on a tiny `products` table, three-valued logic, `count` and `avg` with a NULL, the three anti-joins on a tiny shop where `NOT IN` finds nothing and the repaired `NOT IN` finds the right category, and that the three SQL files contain no command that changes data. One more test reads the real shop and expects 610 and 2,965; it is skipped when the database is not running. 9 tests, 0.15 s.

### What you built

- Three commented SQL files that show NULL in filters, counts, averages, groups, sorting, joins and anti-joins on the real shop: [`sql/013-null-the-value-that-is-not-there/`](../../sql/013-null-the-value-that-is-not-there/)
- The NULL report of the shop, a part of Orbit that every later report and model can run before it trusts a column: [`src/orbit/data/nulls.py`](../../src/orbit/data/nulls.py)
- Tests that need no database: [`tests/test_nulls.py`](../../tests/test_nulls.py)
- An answer for Priya: five categories sold nothing since July 2018, and `NOT IN` hid them

**For the assistant:** write anti-joins against the shop with `NOT EXISTS`, not `NOT IN (SELECT ...)`. Before using a column of the shop in a filter, an average or a join, check its line in `uv run python -m orbit.data.nulls`.

## Quiz after

These questions are about what you ran and saw. Write your answer on the **Your answer** line under each question. Answer all 10 first, and only then check them in [Answers: quiz after](#answers-quiz-after) at the end of this page.

Reminder: **NULL** is the database's mark for "no value here"; a comparison with NULL gives **unknown**, a third answer besides true and false; `WHERE` keeps a row only when its condition is true. An **anti-join** keeps the rows of one table that have no partner in another; a **subquery** is a query inside another query.

**1.** `WHERE product_category_name = 'cama_mesa_banho'` found 3,029 products and `WHERE product_category_name <> 'cama_mesa_banho'` found 29,312. The shop has 32,951 products. Why do the two counts not add up?

- A. 610 products are in two categories at once
- B. `<>` is slower and stops early
- C. 610 products have no category (NULL); for them both conditions are unknown, and WHERE keeps only rows where the condition is true
- D. The database counts each product only once per query

**Your answer:**

**2.** What does `SELECT count(*) FROM products WHERE product_category_name = NULL` return?

- A. 610, the products without a category
- B. An error
- C. 0, always: `= NULL` is unknown for every row; to find the holes you write `IS NULL`
- D. 32,951, all the products

**Your answer:**

**3.** `count(*)` of `orders` is 99,441, but `count(order_delivered_customer_date)` is 96,476. Why?

- A. 2,965 orders were deleted
- B. `count(column)` only counts different values
- C. `count(column)` stops at the first NULL it meets
- D. `count(column)` counts only the rows where that column is not NULL; 2,965 orders have no delivery date

**Your answer:**

**4.** `avg(product_photos_qty)` gave 2.189 and `avg(COALESCE(product_photos_qty, 0))` gave 2.148. What does the second number assume?

- A. That the 610 products whose photo count is unknown have no photos at all
- B. Nothing: both numbers mean the same, rounded differently
- C. That those 610 products have the average number of photos
- D. That every product has at least one photo

**Your answer:**

**5.** `ORDER BY order_delivered_customer_date DESC LIMIT 3` ("the three latest deliveries") returned three orders that were never delivered. What happened, and what fixes it?

- A. The orders were delivered, but their dates were lost while loading; load again
- B. `LIMIT` picks rows at random; remove it
- C. `DESC` sorts by order id; sort by date instead
- D. PostgreSQL sorts NULL as larger than every value, so in `DESC` order the empty dates come first; `NULLS LAST` fixes it

**Your answer:**

**6.** For Priya's question (categories without a sale since July 2018), `NOT EXISTS` found 5 categories and `NOT IN (SELECT p.product_category_name ...)` found none. Why?

- A. The list from the subquery holds a NULL (79 items sold have no category), and `x NOT IN (..., NULL)` is never true, so `NOT IN` keeps no row
- B. `NOT IN` only looks at the first 1,000 values of the list
- C. `NOT EXISTS` is wrong: it counts categories twice
- D. `NOT IN` compares texts without upper and lower case

**Your answer:**

**7.** For "orders without a review", all three ways (`LEFT JOIN ... IS NULL`, `NOT EXISTS`, `NOT IN`) gave 768. Why did `NOT IN` work here?

- A. `order_reviews.order_id` is `NOT NULL`, so the list it compares with holds no NULL
- B. `NOT IN` always works when the answer is not zero
- C. The list was short enough
- D. Because the orders table has a primary key

**Your answer:**

**8.** "Products whose category has no English name": `NOT IN` found 13, `NOT EXISTS` found 623. Where are the other 610?

- A. They are duplicates that `NOT EXISTS` counts twice
- B. They are products whose English name is an empty text
- C. They were sold before July 2018
- D. They are the products without a category: `NULL NOT IN (...)` is unknown, so `NOT IN` drops them, while `NOT EXISTS` finds no partner for them and keeps them

**Your answer:**

**9.** A product has no category, so its row in a LEFT JOIN with `category_translation` found no partner. What does `COALESCE(t.product_category_name_english, p.product_category_name, 'unknown')` give for it?

- A. NULL
- B. `'unknown'`: the first two values are NULL, and COALESCE gives the first one that is not
- C. An error, because two of the values are NULL
- D. The English name of the biggest category

**Your answer:**

**10.** An order has no items. After `orders LEFT JOIN order_items`, what is `sum(i.price)` for it?

- A. 0
- B. NULL: a sum over nothing but NULLs is NULL, and `COALESCE(sum(i.price), 0)` turns it into 0
- C. The average price of all items
- D. The order disappears from the result

**Your answer:**

**Done?** Check yourself in [Answers: quiz after](#answers-quiz-after).

## Interview questions

After this iteration you can answer these. Pick two, say your answer out loud in under 2 minutes, then compare with the [model answers](#answers-interview-questions) at the end of this page.

A few words appear in almost every question:

- **NULL:** the database's mark for a missing value. Any comparison with it gives **unknown**, a third answer besides true and false (**three-valued logic**).
- **Anti-join:** the rows of one table that have no matching row in another, such as customers without an order.
- **Subquery:** a query inside another query, in brackets.

### Data engineering

**1. Find the customers who never placed an order, in three ways. Which way breaks when there are NULLs?**

*Think of LEFT JOIN with a test for an empty right side, NOT EXISTS, and NOT IN. What does NOT IN do when one value in its list is NULL?*

**2. How do NULLs behave in joins, in aggregates and in NOT IN?**

*Think of a join key that is NULL, of count(\*) against count(column), of sum over nothing, and of x NOT IN (1, NULL).*

**3. Why is `NULL = NULL` not true? What is three-valued logic?**

*Think of two blank boxes on a form, and of what WHERE does with "unknown".*

**4. What does COALESCE do? When is replacing NULL with 0 the wrong thing to do?**

*Think of an average over known values against an average where a hole counts as zero.*

**5. NOT IN or NOT EXISTS: which do you use, and is one faster?**

*Think of correctness first, and then of what the database can do when it can prove there are no NULLs, and when it cannot.*

**6. You get a new table from another team. How do you find out where it has missing values, and what they mean?**

*Think of count(\*) - count(column) for every column, and of the different reasons a value can be missing.*

### From the question banks

The folder [questions/](../../questions/) holds three lists of interview questions, with an estimate of how often each one is asked: **AI** (AI engineering), **DE** (data engineering) and **ML** (machine learning engineering). The number is the question's number in its list. This iteration prepares you for the questions below. Ask yourself each one. The last column says where on this page the answer is.

| Bank | Question | Where the answer is |
|---|---|---|
| DE 10 | Write an anti-join in three ways (LEFT JOIN with IS NULL, NOT EXISTS, NOT IN). Why does NOT IN break when there is a NULL? | [Interview questions 1 and 5](#answers-interview-questions), [Theory, parts 6 to 8](#6-the-anti-join-rows-with-no-partner-in-three-ways), [Practice, step 3](#3-three-ways-to-find-what-is-missing-3-min) |
| DE 18 | How do NULLs behave in joins, in aggregate functions and in NOT IN? | [Interview question 2](#answers-interview-questions), [Theory, parts 2 to 5 and 7](#2-three-answers-true-false-and-unknown), [Practice, step 2](#2-counts-sorting-joins-and-coalesce-3-min) |

## Finish

1. Add a row for this iteration to the [progress table](../README.md#progress), with your two quiz scores and the date, for example:

```
| 013 | [NULL: the value that is not there](phase-01-sql-basics/013-null-the-value-that-is-not-there.md) | Build | 6/10 | 9/10 | 2027-01-07 |
```

2. Add what you measured to the [scoreboard](../../docs/scoreboard.md) (put the next free number in the first column). A row there always says what it was compared with; here, `NOT EXISTS` against `NOT IN` on a list that may hold NULL, when the list does not fit into memory:

```
| N | 013 · NULL: the value that is not there | Anti-join "orders without a review" (768 of 99,441), PostgreSQL 19.0, work_mem 1 MB, list that may hold NULL | NOT EXISTS: 59 ms (median of 7) | NOT IN: stopped after 120 s, unfinished (with NOT NULL columns all three ways: 41 to 43 ms) | the two commands in theory part 8 of the page |
```

3. Update the counts in the README (how many iterations you have finished, how ready you are for each interview, how far the next milestone is):

```bash
uv run python scripts/build_roadmap.py
```

4. Save a snapshot of your work in git (the project's history) and upload it:

```bash
git status
git add -A
git commit -m "Iteration 013: NULL, three-valued logic and anti-joins"
git push
```

## Answers

Open each part only after you have answered its questions.

### Answers: quiz before

**1. B.** Taught in 'Meet the data: load the shop into Postgres', theory part 3. The database enforces a primary key in two ways: it refuses a second row with the same value, and it refuses a row without a value. A primary key column is always `NOT NULL`, because a hole cannot name a row. This iteration is about the columns that are allowed to have holes.
*Why not the others:* A: no rule about dates was given to the database. C: that is the foreign key `orders.customer_id`. D: a primary key does build an index, but its main job is the rule.

**2. C.** Taught in 'Meet the data: load the shop into Postgres', theory part 6. `numeric(10, 2)` stores exact decimals with 2 digits after the point. `double precision` stores the closest number it can, and the small errors add up over a million prices. The loader's check found `sum(price)` = 13,591,643.70, to the cent.
*Why not the others:* A: `double precision` holds numbers far larger than any price. B: space is not the reason; exactness is. D: PostgreSQL has it, and it is right for map positions.

**3. B.** Taught in 'Meet the data: load the shop into Postgres', theory part 3. 13 products use `pc_gamer` and `portateis_cozinha_e_preparadores_de_alimentos`, which the translation table does not list, so a foreign key would refuse them. 610 products have no category at all (a foreign key would let a NULL through, but the 13 would still fail). This iteration meets both groups again: the 623 products without an English name.
*Why not the others:* A: foreign keys do not care about table sizes. C: `category_translation` has a primary key, `product_category_name`. D: checking keys costs some time, nothing like 100 times.

**4. A.** Taught in 'Meet the data: load the shop into Postgres', theory part 6. The loader drops, creates, copies and checks inside one transaction, and commits only at the end. A failure before the commit throws everything away, so the database keeps what it had: never half loaded.
*Why not the others:* B: that is what a load without a transaction would leave. C: a failed transaction changes nothing; it deletes nothing that was committed. D: the DROP and CREATE are part of the same transaction, so they are undone too.

**5. B.** Taught in 'Meet the data: load the shop into Postgres', theory part 6. `COPY ... FROM STDIN` sends the whole file over the connection in one command. One `INSERT` per row is 1.5 million round trips. The load took about 7 seconds of COPY for 1,550,922 rows.
*Why not the others:* A: `INSERT` adds any value. C: `COPY` checks every type and every key while it loads. D: both work inside and outside a transaction.

**6. C.** Taught in 'Meet the data: load the shop into Postgres', theory part 4. A container is a group of programs kept apart by the server's own Linux kernel. It brings its own files (from the image), but no operating system of its own. That is why our database container starts in about a second and used 244 MiB of memory.
*Why not the others:* A: that describes a virtual machine. B: a container sees only its own files, plus the volumes given to it. D: the password lives in `.env` and is handed to the container; it is not something the kernel shares.

**7. A.** Taught in 'Meet the data: load the shop into Postgres', theory part 5. The official image reads `POSTGRES_PASSWORD` only when it creates the database in an empty volume. Later you change the password with SQL (`ALTER USER orbit PASSWORD '...'`) or start from an empty volume.
*Why not the others:* B: the database keeps its own password inside the volume. C: it starts normally with the old password. D: nothing is deleted; the volume keeps the data.

**8. A.** Taught in 'Structured output', theory parts 2 and 6. `null` is JSON's "no value", and the schema allowed it for exactly this case. For message 11, the repair turned an invented `"OR-4471"` into `null`, the honest answer. This iteration is the database side of the same idea: NULL is an honest hole, and the code that reads it must treat it as one.
*Why not the others:* B: `"N/A"` is a text that looks like data; the "forced" answers wrote it, and the pattern check refused it. C: an invented order number that looks real is worse than none, because nobody notices it. D: an empty text is a value, not a hole, and it does not match the pattern either.

**9. D.** Taught in 'Serve the model as an API', theory part 6. The p90 is the value that 90 of 100 requests stay under. In our test of ten requests, sorted, it was the 9th value, 15.4 s; one request waited longer (17.3 s).
*Why not the others:* A: the average of those ten waits was 8.7 s. B: a percentile is a limit, not a count of equal values. C: the slowest was 17.3 s; with ten requests that is the p99.

**10. D.** Taught in 'A client that survives errors', theory part 2. A timeout only stops the client from listening. Without streaming the server has no way to notice, so it wrote all 300 tokens (18.18 s), and the next request waited 16 to 19 seconds for the graphics card. With streaming, the server notices the closed connection and stops (the next request waited 0.23 s).
*Why not the others:* A: that is what happens with streaming, not without. B: an answer belongs to its request; it is never sent to someone else. C: the server keeps no state for a client that left.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress).

Now go back up and read the [theory](#theory).

### Answers: quiz after

**1. C.** For a product without a category, `product_category_name = 'cama_mesa_banho'` is unknown, and so is `<> 'cama_mesa_banho'`. WHERE (and FILTER) keep a row only when the condition is true, so the 610 products fall through both: 3,029 + 29,312 = 32,341. `IS DISTINCT FROM 'cama_mesa_banho'`, or `<> ... OR ... IS NULL`, finds 29,922.
*Why not the others:* A: a product row has one category column, which holds one value or none. B: a condition does not stop early; it is checked on every row. D: each query counts every row once; the problem is the rows counted by neither.

**2. C.** `product_category_name = NULL` asks "is this equal to an unknown value?", which is unknown for every row, even for the rows whose category is NULL. WHERE keeps no row: 0, always. `IS NULL` is the test made for holes and found 610.
*Why not the others:* A: that is what `IS NULL` returns. B: the query is valid SQL; it is only useless. D: no row passes the condition.

**3. D.** `count(*)` counts rows; `count(column)` counts values, skipping NULLs. The difference, 99,441 - 96,476 = 2,965, is the number of orders without a delivery date: the NULL report counts every column this way.
*Why not the others:* A: the table has all 99,441 rows. B: that is `count(DISTINCT column)`. C: an aggregate reads every row; it skips NULLs, it does not stop at them.

**4. A.** `avg` skips NULLs, so the first number divides 70,794 photos by the 32,341 known values. `COALESCE(product_photos_qty, 0)` turns every hole into 0 first, so the second divides the same photos by 32,951 products, as if the 610 unknown ones had none. Nobody knows that, so the second number answers a different question.
*Why not the others:* B: the two numbers differ in the second decimal, and the reason is the divisor, not rounding. C: filling with the average would keep 2.189. D: COALESCE with 0 adds products with zero photos.

**5. D.** PostgreSQL treats NULL as larger than any value when it sorts: last in `ASC`, first in `DESC`. The three orders on top had no delivery date (`invoiced`, `shipped`, `invoiced`). With `NULLS LAST` the top three were delivered on 2018-10-17, 10-11 and 10-02.
*Why not the others:* A: their statuses say they were never delivered; the loader loaded every value. B: `LIMIT` takes the first rows of the sorted order. C: `ORDER BY order_delivered_customer_date DESC` sorts by that date.

**6. A.** `x NOT IN (a, b, NULL)` means `x <> a AND x <> b AND x <> NULL`; the last part is unknown, so the whole condition is never true. 79 of the 14,341 items sold since July are products without a category, which puts a NULL into the list. With `AND p.product_category_name IS NOT NULL` in the subquery, `NOT IN` found the same 5 as `NOT EXISTS`.
*Why not the others:* B: `NOT IN` reads the whole list. C: `NOT EXISTS` returns each category row at most once, and its 5 match the repaired `NOT IN`. D: the comparison is exact, and case was not the problem.

**7. A.** Every review belongs to an order, so `order_reviews.order_id` is declared `NOT NULL`. A list without NULL gives `NOT IN` its everyday meaning, and PostgreSQL 19 even runs it as the same hash anti-join as the other two (41 to 43 ms each).
*Why not the others:* B: in Priya's query the true answer was 5, not zero, and `NOT IN` still found none. C: the list had 99,224 ids; the length does not change the answer, only the speed. D: the primary key of `orders` is about the left side; the trap is about NULLs in the list.

**8. D.** For a product without a category, `NULL NOT IN (...)` is unknown, so `NOT IN` drops it: 13 products remain, those with an untranslated category. `NOT EXISTS` asks "is there a translation row equal to this?", finds none for a NULL, and keeps the product: 13 + 610 = 623.
*Why not the others:* A: each product is counted once; the 610 are different products. B: the report found no empty texts in the category column; those 610 are NULL. C: no date is involved in this query.

**9. B.** COALESCE checks its values from left to right and gives the first that is not NULL. The English name is NULL (no partner in the LEFT JOIN), the Portuguese name is NULL (no category), so the result is `'unknown'`. 610 products got that label.
*Why not the others:* A: only when all values are NULL, and `'unknown'` is not. C: NULL values are exactly what COALESCE is for. D: COALESCE never looks at other rows.

**10. B.** The order gets one row from the LEFT JOIN, with NULL in every column of `order_items`. `sum` skips NULLs, and with no values left it gives NULL. 775 orders are like that; `COALESCE(sum(i.price), 0)` shows them with a revenue of 0.
*Why not the others:* A: `sum` over nothing is NULL in SQL; only `count` gives 0. C: no aggregate looks at other orders' rows. D: that would happen with a plain JOIN; a LEFT JOIN keeps every order.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress) next to your quiz-before score.

Next: the [interview questions](#interview-questions).

### Answers: interview questions

Read these only after you have answered out loud. The words in **bold** are the proper technical terms: use them in a real interview. The plain explanation next to each one is for you, so you understand what you are saying.

#### 1. Find the customers who never placed an order, in three ways. Which way breaks when there are NULLs?

This is an **anti-join**: the customers with no matching order.

```sql
-- 1. LEFT JOIN + IS NULL: keep the customers whose order side stayed empty
SELECT c.customer_id
FROM customers c
LEFT JOIN orders o ON o.customer_id = c.customer_id
WHERE o.customer_id IS NULL;      -- test the join key, or another NOT NULL column of orders

-- 2. NOT EXISTS: keep the customer if no order points to it
SELECT c.customer_id
FROM customers c
WHERE NOT EXISTS (SELECT 1 FROM orders o WHERE o.customer_id = c.customer_id);

-- 3. NOT IN: keep the customer if its id is not in the list of ordering customers
SELECT c.customer_id
FROM customers c
WHERE c.customer_id NOT IN (SELECT o.customer_id FROM orders o);
```

- **NOT IN breaks.** If `orders.customer_id` holds even one NULL (a guest order, say), `x NOT IN (..., NULL)` is `... AND x <> NULL`, which is unknown, never true, and the query returns **no rows**, with no error. It also drops customers whose own id is NULL. Repair: `WHERE o.customer_id IS NOT NULL` inside the subquery, or use NOT EXISTS.
- **In the LEFT JOIN version** test a column of the right table that cannot be NULL in the data (the join key or the primary key). Testing a nullable column would also keep customers whose order merely has a NULL there. And put extra conditions on `orders` (such as a date) into `ON`, not `WHERE`.
- **On the Olist shop** all three return 0: each customer row is made for one order. The same pattern found 768 orders without a review (all three agree, since `order_reviews.order_id` is NOT NULL), and Priya's 5 unsold categories, where NOT IN returned 0 because 79 items sold had a NULL category.
- **What I use:** NOT EXISTS. It is correct with NULLs, reads like the question, and modern **planners** (the part of a database that decides how to run a query) run it as a **hash anti-join** (one pass that looks every row up in a hash table of the other side).

#### 2. How do NULLs behave in joins, in aggregates and in NOT IN?

- **Comparisons:** any comparison with NULL is **unknown** (`NULL = NULL` included). WHERE, ON and HAVING keep only true rows.
- **Joins:** a NULL key never matches, not even another NULL, so those rows disappear from an inner join (623 of 32,951 products, joined to category names). An outer join (LEFT, RIGHT, FULL) keeps them, and fills the missing side with NULLs of its own, which mean "no partner". To join NULL to NULL on purpose, use `IS NOT DISTINCT FROM`.
- **Aggregates:** `count(*)` counts rows; `count(col)`, `sum`, `avg`, `min`, `max` skip NULLs. `avg` therefore divides by the known values. `sum` (and `avg`, `max`) over no values is NULL; `count` is 0. `count(DISTINCT col)` ignores NULL (73 categories), while `SELECT DISTINCT` and **GROUP BY** treat all NULLs as one group (74).
- **Sorting:** PostgreSQL puts NULLs last in ASC and first in DESC; MySQL and SQL Server the other way round. Say `NULLS FIRST/LAST`.
- **NOT IN:** with a NULL in the list it is never true and returns nothing; with a NULL on the left side it drops that row. `IN` with a NULL in the list still finds the matches.
- **Others worth naming:** `NULL + 1` and `'a' || NULL` are NULL (`concat()` skips NULLs); a UNIQUE constraint lets many NULLs in by default (PostgreSQL 15+ has `NULLS NOT DISTINCT`); CHECK constraints pass when the result is unknown.

#### 3. Why is `NULL = NULL` not true? What is three-valued logic?

- NULL means "no known value". Two unknown values are not known to be equal, so `NULL = NULL` is **unknown**, not true. SQL therefore has three truth values: **true, false, unknown**.
- AND, OR and NOT extend naturally: `false AND unknown` is false, `true OR unknown` is true, and everything else with an unknown stays unknown; `NOT unknown` is unknown.
- **Filters keep only true.** That is why `col <> 'x'` misses the NULL rows (610 products in our test), and why `NOT IN` with a NULL in the list returns nothing.
- Tests that never answer unknown: `IS NULL`, `IS NOT NULL`, `IS [NOT] DISTINCT FROM`.
- An inconsistency to know: GROUP BY, DISTINCT and set operations (UNION, INTERSECT, EXCEPT) treat NULLs as equal, because grouping needs an answer.

#### 4. What does COALESCE do? When is replacing NULL with 0 the wrong thing to do?

- **`COALESCE(a, b, ...)`** returns the first non-NULL argument: `COALESCE(sum(price), 0)`, `COALESCE(english_name, original_name, 'unknown')`. It is standard SQL; the two-argument cousins are `IFNULL` (MySQL, SQLite), `ISNULL` (SQL Server) and `NVL` (Oracle). **`NULLIF(a, b)`** goes the other way, for example `x / NULLIF(y, 0)` to avoid dividing by zero.
- **Right:** when the hole really means a value. An order with no items has a revenue of 0; a customer with no orders has 0 orders. Also for labels on a report.
- **Wrong:** when the hole means "unknown". `avg(COALESCE(photos, 0))` gave 2.148 instead of 2.189, because it pretends 610 products have no photos. In machine learning, filling unknown with 0 makes "unknown" look like a real, very small value; better to fill with a typical value and add a flag column "was missing", or use a model that handles missing values.
- **Also:** COALESCE on a join or filter column can stop the database from using an index on it, and can turn a three-valued question into a wrong two-valued one. Decide what the hole means first, then write it down in the query.

#### 5. NOT IN or NOT EXISTS: which do you use, and is one faster?

- **Correctness first:** NOT EXISTS is always right; NOT IN returns nothing when its subquery yields a NULL. So NOT EXISTS (or LEFT JOIN + IS NULL) for anti-joins; NOT IN only for short, typed lists like `status NOT IN ('canceled', 'unavailable')`.
- **Speed:** a modern planner runs NOT EXISTS and LEFT JOIN + IS NULL as the same **hash anti-join**. On our shop all three took 41 to 43 ms (median of 7, 768 orders without a review). PostgreSQL 19 also converts NOT IN into an anti-join, but only when it can prove neither side has NULLs (here both columns are NOT NULL).
- When it cannot prove that (a nullable column, or PostgreSQL 18 and older), NOT IN uses a **hashed subplan** (the whole list put into one hash table in memory) if the list fits into `work_mem` (the memory one step of a query may use, 4 MB by default), and otherwise compares every row with the whole list. We measured it with `work_mem = 1MB`: NOT IN was stopped after 120 s unfinished; NOT EXISTS took 59 ms.
- Other databases differ in detail (some optimizers have a "null-aware anti-join" for NOT IN), but the advice is the same everywhere: prefer NOT EXISTS, and check the plan when it matters.

#### 6. You get a new table from another team. How do you find out where it has missing values, and what they mean?

- **Measure every column:** one query per table, `SELECT count(*), count(*) - count(col1), count(*) - count(col2), ...`, which reads the table once. Our `orbit.data.nulls` does this for the whole shop from the table definitions: 13 columns with holes, from 88.3% (review titles) to 0.01% (2 product sizes).
- **Look for disguised holes too:** empty texts, texts of spaces only (9 review comments), placeholders like `'N/A'`, `0`, `-1`, `1970-01-01`. NULL is the honest form; the others hide from `count(col)`.
- **Find what each hole means:** group by a status or a date. Our 2,965 orders without a delivery date are 1,107 shipped (not yet), 619 canceled (never), and 8 delivered (unknown, a data problem). Each meaning gets a different treatment: wait, exclude, or report to the source.
- **Write it down and enforce it:** add `NOT NULL` where a value is required, document what NULL means in the columns where it is allowed, and add data tests that alert when the share of NULLs jumps (a source that suddenly sends 30% empty dates is broken, even if every row loads).

---

<!-- nav:start -->
**Previous:** [012 · Joins and their traps](012-joins-and-their-traps.md) · **Next:** [014 · Keys and normal forms](014-keys-and-normal-forms.md) · [Phase 01: The shop's database](README.md) · [Roadmap](../../ROADMAP.md)

**Next milestone:** *Your first model predicts which orders will arrive late.* (The first model, end to end, in 9 iterations)
<!-- nav:end -->
