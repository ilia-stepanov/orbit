# 012 · Joins and their traps

`DE` · `Build` · [Phase 01: The shop's database](README.md) · 30 minutes

**Goal:** put the shop's tables back together with joins (orders with their customers, orders with their items), then cause the two classic accidents on purpose: a join that returns far more rows than expected, and revenue that grows after a join. Learn to see them coming, fix them, and add a small check to Orbit that every later pipeline can run before it joins.

**You will learn:** what a join is and what its join key is; the kinds of join (INNER, LEFT, RIGHT, FULL, CROSS) and the self-join, in which a table meets itself; what fan-out is, how to work out the number of rows a join returns, and why sums grow after it; what the grain of a table is and why a number may only be added up at its own grain; how to check a key before a join and the totals after it; and how UNION, UNION ALL, INTERSECT and EXCEPT stack the results of two queries.

**Words you need first:**

- **Terminal:** the text window where you type commands. All commands on this page run in the project folder, `~/orbit`.
- **Database, table, row, column:** from 'Meet the data: load the shop into Postgres'. Our database, PostgreSQL, keeps the shop in nine **tables**; a **row** is one record (one order), a **column** one kind of value (the order's status).
- **Primary key / foreign key:** a column (or columns) whose value names exactly one row, such as `orders.order_id` / a column whose values must exist as the primary key of another table, such as `orders.customer_id`.
- **SQL and a query:** SQL is the language of databases; a **query** is one question written in it. From 'SELECT and the order of execution': `SELECT` picks the columns, `FROM` the table, `WHERE` keeps the rows for which a condition is true, `GROUP BY` puts rows with the same value into one group, `HAVING` keeps only some groups, and an **aggregate function** such as `count(*)` or `sum(price)` turns many rows into one number.
- **psql:** PostgreSQL's own tool for typing SQL. We run it inside the database's container with `docker exec`.

> **From Sam, finance:** My revenue report says the shop took in 20.3 million reais, and Maya's says 16.0 million, from the same data. Mine joins the payments with the order items so that I can split revenue by product; hers does not. Before I send anything to the board, I need to know which number is right, why the other one is wrong, and how we stop this from happening in every report we build from now on.

## How to use this page

Everything for this iteration is on this one page. Work from top to bottom, and do not look at the answers before you have answered.

| Step | What you do | Time |
|---|---|---|
| [Quiz before](#quiz-before) | Answer 10 questions about earlier iterations, then check them | 5 min |
| [Theory](#theory) | Read the ideas behind this iteration | 5 min |
| [Practice](#practice) | Join the shop's tables, cause the two accidents, fix them, check the keys | 10 min |
| [Quiz after](#quiz-after) | Answer 10 questions about what you did, then check them | 5 min |
| [Interview questions](#interview-questions) | Answer two out loud, then compare with the model answers | 5 min |
| [Finish](#finish) | Write down your scores and what you measured, and save your work | 2 min |
| [Answers](#answers) | All the answers, at the end of the page | |

## Quiz before

All 10 questions come back to what earlier iterations taught. Most are about the shop's database from 'Meet the data: load the shop into Postgres': the keys and tables that this iteration joins. Three come from further back. Each one is marked *review* with the iteration it comes from. Write your answer on the **Your answer** line under each question, or run `uv run python scripts/quiz.py 012` to answer by clicking. Answer all 10 first, and only then check them in [Answers: quiz before](#answers-quiz-before) at the end of this page.

A few words used below: a **table** holds rows (records) and columns (kinds of values); a **primary key** is the column or columns whose value names exactly one row; a **foreign key** is a column whose values must exist as the primary key of another table; a **CSV file** is a text file that holds a table, one row per line.

**1.** *(review: 'Meet the data: load the shop into Postgres')* The loader fills the tables with `COPY`, not with one `INSERT` command per row. Why?

- A. `INSERT` cannot add text values
- B. `COPY` loads a whole file into a table in one go; one `INSERT` per row would mean 1.5 million commands, each a trip to the server and back
- C. `COPY` skips the checks of types and keys, which makes it faster
- D. `INSERT` does not work inside a container

**Your answer:**

**2.** *(review: 'Meet the data: load the shop into Postgres')* The columns `price` and `freight_value` (the delivery cost) have the type `numeric(10, 2)`, not `double precision`. Why?

- A. `numeric` stores exact decimal numbers; `double precision` stores numbers that are only close, and adding up a million prices would drift by a few cents
- B. `double precision` cannot hold numbers bigger than 1,000
- C. `numeric` is the fastest type to add up
- D. CSV files can only hold `numeric` values

**Your answer:**

**3.** *(review: 'Meet the data: load the shop into Postgres')* The table `geolocation` (map positions of zip code areas) is the only one of the nine without a primary key. Why?

- A. The same zip code area appears again and again, with slightly different positions, so no column or group of columns is different in every row
- B. A table of a million rows is too big for a primary key
- C. Only tables with a column named `..._id` can have a primary key
- D. The loader forgot to create it

**Your answer:**

**4.** *(review: 'Meet the data: load the shop into Postgres')* The primary key of `order_items` is the pair (`order_id`, `order_item_id`). What does that tell you about the table?

- A. Every order has exactly one item
- B. `order_item_id` alone is different for every item in the shop
- C. One order can have several items, numbered 1, 2, 3 inside the order; the item number repeats across orders, and only the pair names one row
- D. The table is stored sorted by these two columns, so it has no other use

**Your answer:**

**5.** *(review: 'Meet the data: load the shop into Postgres')* There is no foreign key from `products.product_category_name` to `category_translation` (the table of English category names). Why?

- A. A foreign key can only link two tables with the same number of rows
- B. `category_translation` is loaded after `products`
- C. 13 products use two categories that `category_translation` does not list, so the database would refuse those products
- D. A text column cannot be a foreign key

**Your answer:**

**6.** *(review: 'Meet the data: load the shop into Postgres')* The loader fills `customers` before `orders`, and `orders` before `order_items`. Why that order?

- A. The tables are loaded in alphabetical order
- B. Small tables first, to save memory
- C. `COPY` can load only one table per minute
- D. A row can only point, through a foreign key, to a row that already exists

**Your answer:**

**7.** *(review: 'Meet the data: load the shop into Postgres')* While the loader reloads the shop in one **transaction** (a group of changes made all together or not at all), someone runs `SELECT count(*) FROM orders`. What did they get in our test?

- A. They waited, 5.5 seconds in our test, until the loader committed, and then got 99,441
- B. 0, because the tables had been deleted
- C. A number between 0 and 99,441: the rows loaded so far
- D. An error saying that the table does not exist

**Your answer:**

**8.** *(review: 'Serve the model as an API')* A query was timed 7 times. Sorted, the times in milliseconds were 25.3, 25.9, 26.6, 26.9, 27.2, 29.8, 36.6 (their average is 28.3). What is the **p50**, the 50th percentile, by the nearest-rank method (sort the n values, take the one at place p/100 × n, rounded up)?

- A. 26.6 ms
- B. 26.9 ms
- C. 28.3 ms
- D. 36.6 ms

**Your answer:**

**9.** *(review: 'A client that survives errors')* httpx (the Python library our client uses to send requests) has a **read timeout**. What does it limit?

- A. The total time of one call, all its retries included
- B. How long making the connection may take
- C. How many requests may be sent per second
- D. The longest silence while the answer arrives: a server that sends a little every few seconds never reaches it

**Your answer:**

**10.** *(review: 'Setup and first LLM call')* Why does a GPU (graphics card) run a language model much faster than a CPU (the computer's main processor)?

- A. A GPU's clock ticks faster than any CPU's
- B. A GPU has more memory than the whole computer
- C. A language model is mostly matrix multiplication: millions of small multiply-and-add steps that do not depend on each other, and a GPU has thousands of simple cores that do them at the same time
- D. Python programs can only run on a GPU

**Your answer:**

**Done?** Check yourself in [Answers: quiz before](#answers-quiz-before), then come back and read the theory.

## Theory

What a join does, the kinds of join, how many rows a join returns, and why a sum can grow after it. Every new word is explained the first time it appears.

### 1. Why join: the shop is in pieces

'Meet the data: load the shop into Postgres' split the shop into nine tables, so that every fact is stored once: a customer's state lives in `customers`, not on every one of their orders. That is good for keeping data right, but a question often needs facts from two tables. "How many orders came from each state?" needs the order (in `orders`) and the state (in `customers`).

A **join** puts the pieces back together. It combines the rows of two tables into one result, side by side, following a rule that says which row goes with which:

```sql
SELECT o.order_id, c.customer_state
FROM orders o
JOIN customers c ON c.customer_id = o.customer_id;
```

Read it out loud: "take the orders, and next to each order put the customer whose `customer_id` is the same as the order's `customer_id`".

- `ON c.customer_id = o.customer_id` is the **join condition**. The columns it compares are the **join key**: here `customer_id`. Most joins follow a foreign key, as this one does.
- `orders o` gives the table a short second name, an **alias**, for the rest of the query: `o.order_id` means "the column `order_id` of `orders`". Aliases save typing, and they are needed as soon as two tables have a column with the same name (both tables here have `customer_id`).

How to picture what the database does (its real methods are faster, but give the same result): for every row of the left table, it looks for every row of the right table that makes the condition true, and writes one result row for each pair it finds. Like a cloakroom: every coat ticket (an order) is matched to the hook with the same number (its customer).

Our result: **99,441 rows**, exactly one per order, because every order has exactly one customer (`customer_id` is the primary key of `customers`, so it names one row).

### 2. INNER, LEFT, RIGHT and FULL JOIN

What happens to a row that finds **no** partner? That is what the kinds of join decide. A small example first: three orders, and the items of two of them.

```
orders           order_items
order_id         order_id  item  price
A                A         1     10.00
B                A         2     25.00
C                B         1      7.50
```

| Kind | Keeps | Rows for the example |
|---|---|---|
| **INNER JOIN** (or `JOIN`) | only the pairs that match | A-1, A-2, B-1: 3 rows. Order C is gone. |
| **LEFT JOIN** (or `LEFT OUTER JOIN`) | every row of the left table; a row with no partner gets one row with **NULL** (the database's mark for "no value here") in the columns of the right table | A-1, A-2, B-1, and C with NULL item and price: 4 rows |
| **RIGHT JOIN** | the same, the other way round: every row of the right table | 3 rows here (every item has its order). Any RIGHT JOIN can be written as a LEFT JOIN with the two tables swapped, which reads more easily, so most people only use LEFT. |
| **FULL JOIN** (or `FULL OUTER JOIN`) | the matched pairs, plus the unmatched rows of **both** sides, each with NULLs on the other side | 4 rows here |

On the shop: `orders INNER JOIN order_items` gives **112,650 rows**, one per item. `orders LEFT JOIN order_items` gives **113,425**: the same 112,650 plus one row for each of the **775 orders that have no item at all** (603 of them `unavailable`, 164 `canceled`). To find those 775, keep the rows whose partner is missing: `WHERE i.order_id IS NULL`. (`IS NULL` is how SQL tests for NULL; `= NULL` does not work, and 'NULL: the value that is not there' explains why.)

Notice that the LEFT JOIN returned **more rows than the left table has** (113,425 against 99,441 orders). "LEFT JOIN keeps all the left rows" is true, but it does not mean "returns as many rows as the left table": an order with three items appears three times. Part 4 is about this.

**A FULL JOIN on the shop.** Which cities have customers, which have sellers, which have both? Make a list of each, every city once, and FULL JOIN the two lists on the city's name. The result has **4,196 rows**: 534 cities with customers and sellers, 3,585 with customers only, 77 with sellers only. A FULL JOIN is the tool for comparing two lists, for example two systems that should hold the same orders: the rows with NULL on one side are exactly the differences.

**A trap: a filter on the right table in WHERE.** We want every order, and next to it its review if the review gave 5 stars:

```sql
-- Wrong: 57,328 rows
FROM orders o LEFT JOIN order_reviews r ON r.order_id = o.order_id
WHERE r.review_score = 5;

-- Right: 99,693 rows
FROM orders o LEFT JOIN order_reviews r ON r.order_id = o.order_id AND r.review_score = 5;
```

From 'SELECT and the order of execution': the database runs `FROM` and its joins first, and `WHERE` after them. So in the first query `WHERE` sees the joined rows and throws away every order whose review is not 5 stars, and every order with no review (its `review_score` is NULL, and NULL is not equal to 5). The LEFT JOIN has quietly become an INNER JOIN. In the second query the condition is part of `ON`: it only decides which reviews count as a partner, and every order stays. (99,693 is more than the 99,441 orders because a few orders have two 5-star reviews: part 4 again.)

### 3. CROSS JOIN and self-join

A **CROSS JOIN** has no condition: every row of the left table meets every row of the right table. The number of rows is a multiplication:

```
rows = m × n
```

where m is the number of rows of the left table and n of the right one. Example: `sellers CROSS JOIN category_translation` gives 3,095 × 71 = **219,745 rows**, every seller with every category. On purpose, this builds a grid of all combinations (every state with every month, so that a month with no orders shows a zero instead of missing). By accident, it is a disaster: an old way of writing joins, `FROM orders, customers` with the condition in `WHERE`, becomes a CROSS JOIN when the condition is forgotten, and 99,441 × 99,441 is almost 10 billion rows.

A **self-join** joins a table with itself. The two copies get two aliases, so that the query can say which copy it means. The classic interview example is a table of staff in which each row names its manager, who is a row of the same table. We made such a table of Orbit's people (salaries made up, in thousands of euros a year):

| id | name | manager_id | salary |
|---|---|---|---|
| 1 | Noor | (none) | 300 |
| 3 | Leo | 1 | 150 |
| 6 | Kenji | 1 | 175 |
| 10 | Ines | 3 | 155 |
| 11 | Olu | 6 | 185 |

(and six more heads who report to Noor). "Who earns more than their manager?"

```sql
SELECT e.name, e.salary, m.name AS manager, m.salary AS manager_salary
FROM staff e
JOIN staff m ON m.id = e.manager_id
WHERE e.salary > m.salary;
```

`e` is the copy read as "the employee", `m` the copy read as "the manager". The answer: **Ines (155, manager Leo 150) and Olu (185, manager Kenji 175)**. Noor has no manager, so the INNER JOIN drops her; with `LEFT JOIN` she stays, with NULL as her manager.

The same idea works on the shop. Every order has its own `customer_id`, but the same person keeps one `customer_unique_id`. Joining `customers` to itself on `customer_unique_id`, with the extra condition `c1.customer_id < c2.customer_id`, lists every pair of orders placed by one person: **3,939 pairs**. The `<` matters: without it, every row also meets itself and every pair comes twice (A with B, and B with A), and the count becomes 99,441 + 2 × 3,939 = **107,319**.

### 4. Fan-out: how many rows a join returns

**Fan-out** is what happens when one row meets several partners: it appears once for each of them. It is not a bug of the database. It is what a join means. The trouble comes from expecting one row and getting many.

To know what to expect, look at how the two tables relate through the key:

- **one-to-one:** each key value has at most one row on each side. Rows after the join ≤ the smaller table. (`orders` and `customers` in Olist, because each order got its own customer id.)
- **one-to-many:** one row on one side, several on the other. The join has one row per row of the "many" side. (`orders` and `order_items`: 112,650 rows, one per item.)
- **many-to-many:** several rows on both sides for the same key. The rows multiply. (`order_items` and `order_payments`, both several per order.)

The general rule, as a formula:

```
rows of an INNER JOIN = Σ over every key value k of  L(k) × R(k)
```

Read it as: "for every key value k, multiply the number of rows that have k in the left table, L(k), by the number in the right table, R(k), and add up (Σ, the sign for 'sum of') over all the key values". A worked example on the shop: order `03ecec24...` has 2 items and 2 payments, so `order_items JOIN order_payments` gives it 2 × 2 = 4 rows. Order `0008288a...` has 2 items and 1 payment: 2 × 1 = 2 rows. Over the whole shop, the 112,650 items and 103,886 payments give **117,601 rows**. A LEFT JOIN gives each left row max(1, R(k)) rows: at least one, even with no partner.

**Accident 1: far too many rows.** We want each customer's position on a map, and join `customers` to `geolocation` on the zip code. But `geolocation` is not one row per zip code: its 1,000,163 rows cover 19,015 zip codes, and 17,972 of them appear more than once, one of them 1,146 times. So L(k) = the customers in zip code k, R(k) = the map points in it, and the join returns **15,083,455 rows for 99,441 customers**, about 152 copies of each. Counting them took **about 0.5 s** (median 510 ms over 7 runs), against **46 ms** for the join of `orders` with `customers` (99,441 rows). Every sum or average over the result is now nonsense, and a dashboard built on it is slow too.

### 5. Revenue that grows: the grain

The **grain** of a table, or of a query's result, is what one row stands for. `order_payments` has the grain "one payment"; `order_items` "one item"; `orders` "one order". A number belongs to a grain: a payment's value is a fact about one payment. **A number may only be added up at its own grain.** If a join puts the same payment on three rows, `sum()` adds it three times.

**Accident 2, Sam's report.** All payments added up: **16,008,872.12** reais. Joined with the items "to split revenue by product", the same payments add up to **20,308,134.71**, 26.9% more. Nothing changed in the data. Each payment now stands on one row per item of its order, and the formula of part 4 says how often: the sum after the join = the sum of (each payment × the number of items of its order). For order `0008288a...` (two items of 49.90 plus 13.37 delivery each, one payment of 126.54), the payment stands on two rows and adds up to **253.08: exactly double**. Across the shop the total grew by 27%, not 100%, because 88,863 of the 98,666 orders with items have only one item: their payments were counted once. That is what makes this accident dangerous: the number is wrong, but not wrong enough to look wrong.

**A tempting fix that is wrong: `sum(DISTINCT payment_value)`.** `DISTINCT` inside `sum()` adds every different *amount* once. But different orders pay the same amount: 324 payments are exactly 50.00, and all but one of them vanish. The result, **7,700,442.27**, is less than half of the truth. (`count(DISTINCT order_id)` is fine, because an order id belongs to one order: counting different ids counts orders. Amounts are not ids.)

**The right fixes:**

1. **Bring both sides to the grain of the join before joining.** Add up the payments per order, add up the item prices per order, and then join the two results on `order_id`. Now `order_id` is unique on both sides, and nothing can repeat:

   ```sql
   SELECT sum(p.paid), sum(i.items_price)
   FROM (SELECT order_id, sum(payment_value) AS paid FROM order_payments GROUP BY order_id) p
   JOIN (SELECT order_id, sum(price) AS items_price FROM order_items GROUP BY order_id) i
     ON i.order_id = p.order_id;
   ```

   (A query in brackets after `FROM` or `JOIN` works like a table for the rest of the query: a **subquery**. 'CTEs, subqueries and views' covers them; here we only need this one use.)
2. **Do not join what you do not need.** Total revenue needs one table, `order_payments`. Maya's 16.0 million is the right total.
3. **Decide at which grain a number lives, and split it on purpose.** "Revenue by product" cannot come from payments, which belong to orders, not to products. It comes from the item prices (`order_items.price`, 13,591,643.70 in total, one row per item), or from the payment divided between the items by a rule you choose and write down.

**The other side of the same coin: rows that disappear.** The fixed query gives 15,846,280.17, not 16,008,872.12. This time nothing repeated: the INNER JOIN dropped the orders that are only on one side. 775 orders have payments but no items (830 payments, 162,591.95 reais), and one order has items but no payment. An INNER JOIN changes totals silently in both directions: fan-out adds, missing partners subtract.

### 6. Check the key before, count the rows after

Three habits catch both accidents before a report goes out:

1. **Before joining, check that the key is unique on the side you think of as "one".** One query does it, with `GROUP BY` and `HAVING` from 'SELECT and the order of execution':

   ```sql
   SELECT order_id, count(*) FROM order_payments GROUP BY order_id HAVING count(*) > 1;
   ```

   2,961 rows come back: 2,961 orders have more than one payment, so `order_payments` is a "many" side for `order_id`. This iteration adds this check to Orbit as Python code, [`src/orbit/data/join_check.py`](../../src/orbit/data/join_check.py), which every later pipeline can call before it joins. What it says about the shop's usual keys:

   | Table and key | Unique? | Rows | Different key values | Values with more than one row | Most rows for one value |
   |---|---|---|---|---|---|
   | customers (customer_id) | yes | 99,441 | 99,441 | 0 | 1 |
   | customers (customer_unique_id) | no | 99,441 | 96,096 | 2,997 | 17 |
   | orders (order_id) | yes | 99,441 | 99,441 | 0 | 1 |
   | orders (customer_id) | yes | 99,441 | 99,441 | 0 | 1 |
   | order_items (order_id) | no | 112,650 | 98,666 | 9,803 | 21 |
   | order_items (order_id, order_item_id) | yes | 112,650 | 112,650 | 0 | 1 |
   | order_payments (order_id) | no | 103,886 | 99,440 | 2,961 | 29 |
   | order_reviews (order_id) | no | 99,224 | 98,673 | 547 | 3 |
   | products (product_id) | yes | 32,951 | 32,951 | 0 | 1 |
   | geolocation (zip code) | no | 1,000,163 | 19,015 | 17,972 | 1,146 |

   The last column is the worst case: joining to `order_payments` on `order_id` can repeat a row up to 29 times.
2. **Count the rows before and after.** A join of orders with customers must return 99,441 rows. If it returns more, something fanned out; if fewer, something was dropped.
3. **Check the total against a source you trust.** After any join, the sum of payments must still be 16,008,872.12 (or you must be able to say exactly what was left out, and why). This is called **reconciling** the numbers.

**Clean keys.** A join compares values exactly: `belo horizonte` and `belo horizont` are different cities to the database. Many of the 77 seller cities that no customer has are typing mistakes of this kind (`auriflama/sp`, `belo horizont`, even a zip code, `04482255`, typed as a city). A join on such a column silently misses them. Join on ids where you can, and clean a text key before joining on it.

### 7. UNION, INTERSECT and EXCEPT

A join puts two tables **side by side** (more columns). A **set operation** stacks the results of two queries **one under the other** (more rows). Both queries must return the same number of columns, of matching types. On the cities of customers (99,441 rows, 4,119 different cities) and of sellers (3,095 rows, 611 different cities):

| Operation | Returns | Rows on the shop |
|---|---|---|
| **UNION ALL** | every row of both, repeats included | 99,441 + 3,095 = **102,536** |
| **UNION** | every row of both, each different row once | **4,196** |
| **INTERSECT** | the rows that are in both | **534** |
| **EXCEPT** | the rows of the first that are not in the second | customers EXCEPT sellers: **3,585**; sellers EXCEPT customers: **77** |

Notice that the numbers fit together like a Venn diagram (two overlapping circles): 534 in both + 3,585 customers only + 77 sellers only = 4,196, the size of the UNION, and the same as the FULL JOIN of part 2. EXCEPT is the only one whose order matters: A EXCEPT B is not B EXCEPT A.

**UNION or UNION ALL?** UNION must find the repeats to remove them. Here PostgreSQL built a **hash table** (a lookup table that finds equal values fast) of all 102,536 cities. That costs time: the UNION took **26.9 ms**, UNION ALL **6.7 ms** (medians of 7 runs each). So: use UNION ALL whenever the two parts cannot overlap (orders of 2017 and orders of 2018) or when repeats are wanted (counting all rows). Use UNION only when you really want each row once, and say so.

### Key terms

| Term | Meaning |
|---|---|
| **Join** | Combining the rows of two tables side by side, following a condition that says which row goes with which |
| **Join key** | The columns compared in the join condition, such as order_id in ON i.order_id = o.order_id |
| **Alias** | A short second name for a table inside one query, such as orders o |
| **INNER JOIN** | A join that keeps only the pairs of rows that match; rows without a partner disappear |
| **LEFT JOIN** | A join that keeps every row of the left table; a row with no partner gets NULLs in the right table's columns |
| **RIGHT JOIN** | The mirror of LEFT JOIN: keeps every row of the right table; usually written as a LEFT JOIN with the tables swapped |
| **FULL JOIN** | A join that keeps the matched pairs and the unmatched rows of both sides; the tool for comparing two lists |
| **CROSS JOIN** | Every row of one table with every row of the other, m × n rows, with no condition |
| **Self-join** | A join of a table with itself, through two aliases, such as an employee and their manager in one staff table |
| **Fan-out** | One row meeting several partners in a join, so that it appears several times in the result |
| **One-to-many / many-to-many** | One row on one side and several on the other / several rows on both sides for the same key value |
| **Grain** | What one row of a table or result stands for: one order, one item, one payment |
| **Reconciling** | Checking a total after a transformation against a source you trust |
| **Subquery** | A query in brackets that works like a table for the rest of the query |
| **Set operation** | Combining the results of two queries one under the other: UNION, UNION ALL, INTERSECT, EXCEPT |
| **UNION / UNION ALL** | The rows of both results, each different row once / all rows, repeats included (faster) |
| **INTERSECT** | The rows that are in both results |
| **EXCEPT** | The rows of the first result that are not in the second; the order of the two matters |

### Common mistakes

- Expecting a LEFT JOIN to return as many rows as the left table. It returns at least that many, and more if a row has several partners (113,425 rows for 99,441 orders).
- Joining to a table whose key is not unique without noticing: customers to map positions gave 15,083,455 rows for 99,441 customers.
- Adding up a number after a join that repeated it: payments joined with items grew from 16.0 to 20.3 million.
- "Fixing" that with `sum(DISTINCT ...)`, which also throws away different payments of the same amount (7.7 million).
- Putting a condition on the right table of a LEFT JOIN into `WHERE`: the LEFT JOIN becomes an INNER JOIN (57,328 rows instead of 99,693).
- Using an INNER JOIN and not noticing the rows it dropped (775 orders without items, 162,591.95 reais of payments).
- Writing a self-join without `a.id < b.id` when you want pairs: every row meets itself, and every pair is counted twice.
- Forgetting the join condition in the old comma style (`FROM a, b`): a CROSS JOIN of m × n rows.
- Writing UNION out of habit where UNION ALL is meant: slower (26.9 against 6.7 ms here), and it silently removes rows that are equal on purpose.
- Joining on dirty text keys (`belo horizont`), which miss their partners without any error.

### Read more

- PostgreSQL docs, [*Joins Between Tables*](https://www.postgresql.org/docs/current/tutorial-join.html): the tutorial, with small examples of every kind of join.
- PostgreSQL docs, [*Table Expressions*](https://www.postgresql.org/docs/current/queries-table-expressions.html): the exact rules of `JOIN ... ON`, `USING`, `CROSS JOIN`, and subqueries in `FROM`.
- PostgreSQL docs, [*Combining Queries (UNION, INTERSECT, EXCEPT)*](https://www.postgresql.org/docs/current/queries-union.html).
- psycopg docs, [*sql: SQL string composition*](https://www.psycopg.org/psycopg3/docs/api/sql.html): how `join_check.py` puts table names into SQL safely.
- The paper of this phase: Edgar Codd, *A Relational Model of Data for Large Shared Data Banks* (1970). Its section on operations on relations describes the join, long before SQL existed.

## Practice

Everything runs in one **terminal** (the text window where you type commands), in the project folder: `cd ~/orbit`. No graphics card is needed. The shop's database must be running: `docker compose -f infra/docker-compose.yml ps` should show `orbit-postgres` as `healthy` (if not, `docker compose -f infra/docker-compose.yml up -d` starts it, as in 'Meet the data: load the shop into Postgres').

The SQL of this iteration is in four files in [`sql/012-joins-and-their-traps/`](../../sql/012-joins-and-their-traps/), each with comments that explain every query. You run a file with:

```bash
docker exec -i orbit-postgres psql -U orbit -d orbit < sql/012-joins-and-their-traps/01_join_types.sql
```

- `docker exec -i orbit-postgres`: run a program inside the running database container; `-i` gives it this terminal's input, which here is the file.
- `psql -U orbit -d orbit`: **psql**, PostgreSQL's tool for typing SQL, as the user `orbit`, in the database `orbit`.
- `< file.sql`: the shell (the program that reads your commands) feeds the file to psql as if you typed it.

The files only read the shop's tables; they change nothing in them. Open each file next to the terminal while it runs.

### 1. The kinds of join (2 min)

```bash
docker exec -i orbit-postgres psql -U orbit -d orbit < sql/012-joins-and-their-traps/01_join_types.sql
```

[`01_join_types.sql`](../../sql/012-joins-and-their-traps/01_join_types.sql) prints six parts. What we got:

```
=== 1. INNER JOIN: orders with their customer (one customer per order) ===
 orders_with_customer
                99441
=== 2. INNER JOIN against LEFT JOIN: orders with their items ===
 inner_rows
     112650
 left_rows
    113425
=== 3. The orders that have no items, and their status ===
 order_status | orders_without_items
 unavailable  |                  603
 canceled     |                  164
 created      |                    5
 invoiced     |                    2
 shipped      |                    1
=== 4. Trap: a filter on the right table in WHERE undoes the LEFT JOIN ===
 filter_in_where
           57328
 filter_in_on
        99693
=== 5. FULL JOIN: cities with customers, with sellers, or with both ===
 all_cities | both | customers_only | sellers_only
       4196 |  534 |           3585 |           77
=== 6. CROSS JOIN: every seller with every category ===
 seller_category_pairs
               219745
```

(We removed psql's lines of dashes and its `(1 row)` lines here to save space.) Check each number against the theory: one row per order with its customer; 775 more rows with LEFT than with INNER, one for each order without an item; the LEFT JOIN undone by `WHERE`; 534 + 3,585 + 77 = 4,196; 3,095 × 71 = 219,745. Part 5 of the file uses `count(*) FILTER (WHERE ...)`: it counts only the rows for which the condition is true, so one query gives four counts.

### 2. The two accidents, on purpose (3 min)

```bash
docker exec -i orbit-postgres psql -U orbit -d orbit < sql/012-joins-and-their-traps/02_fan_out.sql
```

[`02_fan_out.sql`](../../sql/012-joins-and-their-traps/02_fan_out.sql) takes about a second: part 1 makes PostgreSQL build 15 million rows (it only counts them). What we got, shortened:

```
=== 1. Accident 1: customers joined to map positions by zip code ===
 customers | map_positions
     99441 |       1000163
 zip_codes | zip_codes_repeated | most_rows_for_one_zip
     19015 |              17972 |                  1146
 rows_after_join
        15083455
=== 2. Accident 2: revenue before and after joining the items ===
 payments |    paid
   103886 | 16008872.12
 rows_after_join | paid_after_join
          117601 |     20308134.71
=== 3. One order: two items, one payment, and the payment doubles ===
 order_item_id | price | freight_value | payment_sequential | payment_value
             1 | 49.90 |         13.37 |                  1 |        126.54
             2 | 49.90 |         13.37 |                  1 |        126.54
 paid_after_join
          253.08
=== 4. A wrong fix: sum(DISTINCT payment_value) ===
 wrong_total
  7700442.27
=== 5. The fix: one row per order on each side, then join ===
 orders |    paid     | items_price
  98665 | 15846280.17 | 13591508.73
 payments_of_orders_without_items |   paid
                              830 | 162591.95
```

Look at part 3 slowly: it is Sam's whole problem in two rows. The payment of 126.54 belongs to the order, but after the join it stands next to each item, and `sum()` cannot know that the two 126.54 are the same payment. Part 5 is the fix and its price: each side is first brought to one row per order with `GROUP BY` inside a **subquery** (a query in brackets used as a table), so nothing repeats; and the INNER JOIN then drops the 775 orders that have payments but no items, which is why the fixed total is 162,591.95 below Maya's 16,008,872.12.

How long the accident takes. Run the 15-million-row join 7 times and look at the times (`\timing on` makes psql print how long each command took):

```bash
for i in 1 2 3 4 5 6 7; do
  docker exec orbit-postgres psql -U orbit -d orbit -c '\timing on' \
    -c "SELECT count(*) FROM customers c JOIN geolocation g ON g.geolocation_zip_code_prefix = c.customer_zip_code_prefix" \
    | grep Time
done
```

We got, sorted: 499.9, 500.8, 503.4, **509.7**, 527.7, 528.3, 536.8 ms; the median (the 4th of 7) is **510 ms**. The same loop with `SELECT count(*) FROM orders o JOIN customers c ON c.customer_id = o.customer_id` gave a median of **46 ms**. Other people's queries on the same server make single runs noisy, which is why we take the median of several.

### 3. The guard: check a key before joining (2 min)

The check from theory part 6 as a piece of Orbit, [`src/orbit/data/join_check.py`](../../src/orbit/data/join_check.py). Open it: the top says what it does, and `key_report_sql()` shows the one query it sends. Run it without arguments to check the shop's usual join keys:

```bash
uv run python -m orbit.data.join_check
```

What we got (shortened to five of the ten lines):

```
customers(customer_id): unique, 99,441 rows. Safe as the 'one' side of a join.
customers(customer_unique_id): NOT unique. 99,441 rows, 96,096 key values, 2,997 of them in more than one row (up to 17). A join to it repeats rows of the other side.
order_items(order_id, order_item_id): unique, 112,650 rows. Safe as the 'one' side of a join.
order_payments(order_id): NOT unique. 103,886 rows, 99,440 key values, 2,961 of them in more than one row (up to 29). A join to it repeats rows of the other side.
geolocation(geolocation_zip_code_prefix): NOT unique. 1,000,163 rows, 19,015 key values, 17,972 of them in more than one row (up to 1,146). A join to it repeats rows of the other side.
```

Or check one table and its key: `uv run python -m orbit.data.join_check order_reviews order_id`. The whole run took about 1 second. From other code, `require_unique(conn, "customers", ["customer_id"])` stops with a `FanOutError` when the key repeats, so a pipeline fails loudly before it writes a wrong total. Two details worth reading in the code: the table and column names go into the SQL through `sql.Identifier` (they are put in double quotes, so a strange name cannot change the query), and the numbers come back as `Decimal` (Python's exact decimal number) from `sum()`, so `int()` turns them into plain whole numbers.

### 4. A table joined to itself, and set operations (2 min)

```bash
docker exec -i orbit-postgres psql -U orbit -d orbit < sql/012-joins-and-their-traps/03_self_join_and_sets.sql
```

[`03_self_join_and_sets.sql`](../../sql/012-joins-and-their-traps/03_self_join_and_sets.sql) first creates the small `staff` table of Orbit's people as a **temporary table**: one that exists only until psql ends, at the end of the file. So nothing is left in the database and there is nothing to undo. What we got, shortened:

```
=== 1. Self-join: who earns more than their manager? ===
 employee | salary | manager | manager_salary
 Ines     |    155 | Leo     |            150
 Olu      |    185 | Kenji   |            175
 ...  (then the LEFT JOIN list: Noor with no manager, everyone else with theirs)
=== 2. Self-join on the shop: people with more than one order ===
 pairs_of_orders_by_one_person
                          3939
 rows_without_the_condition
                     107319
=== 3. Set operations on cities ===
 union_all_rows   102536
 union_rows         4196
 intersect_rows      534
 customer_cities_without_sellers   3585
 seller_cities_without_customers     77
=== 4. The seller cities that no customer has: look at them ===
 04482255
 abadia de goias
 aguas claras df
 andira-pr
 ...
 belo horizont
```

Part 4 is the lesson about clean keys: `aguas claras df` and `andira-pr` carry the state in the city's name, `belo horizont` lost a letter, and `04482255` is a zip code typed as a city. To time UNION against UNION ALL, use the loop from step 2 with these two queries:

```
SELECT count(*) FROM (SELECT customer_city FROM customers UNION SELECT seller_city FROM sellers) u
SELECT count(*) FROM (SELECT customer_city FROM customers UNION ALL SELECT seller_city FROM sellers) u
```

We got medians of **26.9 ms** for UNION and **6.7 ms** for UNION ALL (7 runs each): four times slower, for the work of finding repeats.

### 5. The tests (1 min)

```bash
uv run pytest tests/test_join_check.py
```

[`tests/test_join_check.py`](../../tests/test_join_check.py) checks the SQL that `join_check.py` builds (every key column in the `GROUP BY`, a strange table name kept inside its quotes), and how the four numbers are read, using a **fake connection**: a small object that hands back the numbers PostgreSQL would send, so these tests need no database. One last test asks the real database and expects 2,961 repeated keys in `order_payments`; it is skipped when PostgreSQL cannot be reached. 9 tests, 0.2 s.

### What you built

- Four commented SQL files that show every kind of join, both accidents and their fixes, a self-join and the four set operations on the shop's own data: [`sql/012-joins-and-their-traps/`](../../sql/012-joins-and-their-traps/)
- A check of a join key that every pipeline can run before it joins, from the command line or from code (`key_report`, `require_unique`): [`src/orbit/data/join_check.py`](../../src/orbit/data/join_check.py)
- Its tests, which need no database: [`tests/test_join_check.py`](../../tests/test_join_check.py)
- The answer to Sam: 16,008,872.12 reais is the total of the payments; 20,308,134.71 counted each payment once per item of its order

**For the assistant:** before joining shop tables in later code, check the "one" side with `orbit.data.join_check.require_unique`, and add up money at its own grain (payments per order, prices per item).

## Quiz after

These questions are about what you built and saw. Write your answer on the **Your answer** line under each question. Answer all 10 first, and only then check them in [Answers: quiz after](#answers-quiz-after) at the end of this page.

Reminder: a **join** combines the rows of two tables side by side, following a condition on the **join key** (the columns compared, such as `order_id`); **fan-out** is one row meeting several partners and appearing several times; the **grain** is what one row stands for.

**1.** `orders INNER JOIN order_items` gave 112,650 rows, and `orders LEFT JOIN order_items` gave 113,425. Where do the 775 extra rows come from?

- A. The LEFT JOIN counts every item twice
- B. 775 items have no order
- C. The LEFT JOIN adds a row for every order with more than one item
- D. 775 orders have no item at all; the LEFT JOIN keeps each of them as one row with NULL in the item's columns

**Your answer:**

**2.** Joining the 99,441 customers to `geolocation` on the zip code returned 15,083,455 rows. Why?

- A. The join counted every customer once per state of Brazil
- B. PostgreSQL made a CROSS JOIN because the zip code is text
- C. `geolocation` has many rows for most zip codes (17,972 of 19,015 repeat, one of them 1,146 times), so every customer is repeated once for each map point of their zip code
- D. 15 million customers are missing from `customers`

**Your answer:**

**3.** All payments add up to 16,008,872.12. After joining `order_payments` with `order_items`, the sum of `payment_value` was 20,308,134.71. What happened?

- A. Each payment stands on one row per item of its order, so `sum()` added it once per item
- B. The join added the delivery costs to the payments
- C. The join brought in payments of other orders
- D. `numeric` rounding errors added up over 117,601 rows

**Your answer:**

**4.** Sam wants the right total of payments together with the total of item prices, in one query. Which way is right?

- A. Keep the join and divide the sum by 2
- B. Keep the join and use `sum(DISTINCT payment_value)`
- C. Use a CROSS JOIN instead
- D. Add up the payments per order and the prices per order first, each in its own subquery, then join the two results on `order_id`, which is now unique on both sides

**Your answer:**

**5.** After the join, `sum(DISTINCT payment_value)` gave 7,700,442.27, less than half of the true 16,008,872.12. Why so small?

- A. DISTINCT adds every different amount once, so different payments of the same amount (324 payments are exactly 50.00) are thrown away too
- B. DISTINCT skips the payments of orders with one item
- C. DISTINCT only works on whole numbers
- D. DISTINCT keeps only the first payment of every order

**Your answer:**

**6.** `join_check` says: `order_payments(order_id): NOT unique ... 2,961 of them in more than one row (up to 29)`. What does that mean for a join?

- A. Joining another table to `order_payments` on `order_id` can repeat that table's rows, up to 29 times for one order
- B. 2,961 payments are broken and must be deleted
- C. `order_payments` has no primary key
- D. A join on `order_id` will fail with an error

**Your answer:**

**7.** In the query `FROM staff e JOIN staff m ON m.id = e.manager_id WHERE e.salary > m.salary`, why does the table appear twice with two names?

- A. PostgreSQL needs two copies of a table on disk before it can join it
- B. The second name makes the query faster
- C. It is a self-join: `e` is the copy read as the employee, `m` the copy read as the manager, and the aliases tell the query which copy each column comes from
- D. `m` is a different table that holds the managers

**Your answer:**

**8.** On the cities of customers and sellers, UNION gave 4,196 rows and UNION ALL gave 102,536. Why?

- A. UNION ALL also adds the cities of the map positions
- B. UNION keeps every different city once; UNION ALL keeps every row of both, repeats included (99,441 + 3,095)
- C. UNION keeps only the cities that appear in both lists
- D. UNION ALL counts every city twice

**Your answer:**

**9.** `orders LEFT JOIN order_reviews ... WHERE r.review_score = 5` returned 57,328 rows; with `AND r.review_score = 5` inside `ON` instead, it returned 99,693. Why the difference?

- A. `ON` is checked after `WHERE`
- B. Conditions in `ON` are ignored in a LEFT JOIN
- C. The second query counts every review twice
- D. `WHERE` runs after the join and throws away every order without a 5-star review (its score is NULL or another number); inside `ON` the condition only chooses the partners, and every order stays

**Your answer:**

**10.** 77 seller cities appear in no customer's address, among them `belo horizont`, `auriflama/sp` and `04482255`. What does that teach about join keys?

- A. Sellers live in different cities from customers
- B. A join compares values exactly, so a key typed differently on one side silently finds no partner: clean text keys before joining on them, or join on ids
- C. EXCEPT is broken for text columns
- D. City names must be stored as numbers

**Your answer:**

**Done?** Check yourself in [Answers: quiz after](#answers-quiz-after).

## Interview questions

After this iteration you can answer these. Pick two, say your answer out loud in under 2 minutes, then compare with the [model answers](#answers-interview-questions) at the end of this page.

A few words appear in almost every question:

- **Join:** combining the rows of two tables side by side, following a condition on a **join key** (the columns compared, such as `order_id`).
- **Fan-out:** one row meeting several partner rows in a join, so it appears several times and every sum over it grows.
- **Grain:** what one row of a table stands for: one order, one item, one payment.

### Data engineering

**1. After a join, total revenue doubled. What happened, and how do you fix it?**

*Think of what one row stood for before and after the join, of the payment that stood next to each item, and of the fixes: add up first, or do not join at all. Why is `sum(DISTINCT)` not a fix?*

**2. What kinds of join are there? Why can a LEFT JOIN return more rows than the left table has?**

*Think of what happens to a row with no partner, and to a row with three partners.*

**3. Write a query that finds the employees who earn more than their manager.**

*The manager is a row of the same table. How do you read one table as two?*

**4. What is the difference between UNION and UNION ALL? What do INTERSECT and EXCEPT do?**

*Think of repeats, of what it costs to remove them, and of the order of the two queries in EXCEPT.*

**5. How do you make sure a join did not change your numbers?**

*Think of checks before the join (the key) and after it (rows and totals).*

### Machine learning engineering

**6. Using joins and aggregate functions, how many customers come back after their first order? Show it by cohort.**

*A cohort is a group of people who started at the same time, such as the month of their first order. Which table gives the person, which gives the dates, and where does the join fan out?*

### From the question banks

The folder [questions/](../../questions/) holds three lists of interview questions, with an estimate of how often each one is asked: **AI** (AI engineering), **DE** (data engineering) and **ML** (machine learning engineering). The number is the question's number in its list. This iteration prepares you for the questions below. Ask yourself each one. The last column says where on this page the answer is.

| Bank | Question | Where the answer is |
|---|---|---|
| DE 7 | What kinds of join are there, and why did a LEFT JOIN return more rows than expected? | [Interview question 2](#answers-interview-questions), [Theory, parts 2 to 4](#2-inner-left-right-and-full-join) |
| DE 9 | Revenue doubled after a join: what is fan-out, and how do you fix it? | [Interview questions 1 and 5](#answers-interview-questions), [Theory, parts 4 to 6](#4-fan-out-how-many-rows-a-join-returns), [Practice, step 2](#2-the-two-accidents-on-purpose-3-min) |
| DE 25 | Find the employees who earn more than their manager (a self-join). | [Interview question 3](#answers-interview-questions), [Theory, part 3](#3-cross-join-and-self-join), [Practice, step 4](#4-a-table-joined-to-itself-and-set-operations-2-min) |
| DE 32 | UNION against UNION ALL; what INTERSECT and EXCEPT do. | [Interview question 4](#answers-interview-questions), [Theory, part 7](#7-union-intersect-and-except) |
| ML 457 | Combine tables with joins and aggregate functions, for example to measure how many customers of each cohort come back. | [Interview question 6](#answers-interview-questions); the full treatment of retention is in 'Product metrics: active users, retention, churn' |

## Finish

1. Add a row for this iteration to the [progress table](../README.md#progress), with your two quiz scores and the date, for example:

```
| 012 | [Joins and their traps](phase-01-sql-basics/012-joins-and-their-traps.md) | Build | 6/10 | 9/10 | 2027-01-06 |
```

2. Add what you measured to the [scoreboard](../../docs/scoreboard.md), with your own numbers from steps 2 and 4 of the practice (put the next free number in the first column). A row there always says what it was compared with:

```
| N | 012 · Joins and their traps | A join with fan-out: 99,441 customers joined to map positions by zip code (15,083,455 rows), median of 7 runs | 510 ms | a join without fan-out, orders with customers (99,441 rows): 46 ms | the timing loop in step 2 of the practice |
| N+1 | 012 · Joins and their traps | UNION of customer and seller cities (removes repeats), median of 7 runs | 26.9 ms | UNION ALL of the same rows: 6.7 ms | the timing loop in step 4 of the practice |
```

3. Update the counts in the README (how many iterations you have finished, how ready you are for each interview, how far the next milestone is):

```bash
uv run python scripts/build_roadmap.py
```

4. Save a snapshot of your work in git (the project's history) and upload it:

```bash
git status
git add -A
git commit -m "Iteration 012: joins and their traps"
git push
```

## Answers

Open each part only after you have answered its questions.

### Answers: quiz before

**1. B.** Taught in 'Meet the data: load the shop into Postgres', theory part 6. `COPY` is PostgreSQL's command for loading a whole file in one go: the loader streamed all 1,550,922 rows in about 7 seconds of COPY. One `INSERT` per row would send 1.5 million commands, each waiting for its answer. Joins in this iteration read those same rows.
*Why not the others:* A: `INSERT` adds text values without trouble. C: COPY checks every value's type and every key while it loads; a bad row stops the load. D: both commands work the same, wherever the database runs.

**2. A.** Taught in 'Meet the data: load the shop into Postgres', theory part 6. `numeric(10, 2)` is an exact decimal with two digits after the point, right for money. That is why the payments in this iteration add up to exactly 16,008,872.12, to the cent, every time.
*Why not the others:* B: `double precision` holds huge numbers; the problem is that it is not exact. C: exact decimals are a little slower to add, not faster; they are chosen for being right. D: a CSV file holds text; the table's type decides how it is stored.

**3. A.** Taught in 'Meet the data: load the shop into Postgres', theory part 3. In `geolocation` the same zip code area appears again and again with slightly different positions, so nothing in it is unique. This iteration meets the consequence: joining customers to it on the zip code repeats each customer about 152 times.
*Why not the others:* B: size does not prevent a primary key; `orders` has one, and big tables have them all the time. C: any column or columns with different values in every row can be a primary key, whatever its name. D: it was left out on purpose, because the data has no unique column.

**4. C.** Taught in 'Meet the data: load the shop into Postgres', theory part 3. `order_item_id` is 1, 2, 3 inside every order, so it repeats across orders, and the order repeats across its items: only the pair is unique, a composite key. That "one order, many items" is exactly what makes a join of orders with items return one row per item.
*Why not the others:* A: then `order_id` alone would be a key; 9,803 orders have more than one item. B: item number 1 appears in every order. D: a key names rows; it says nothing about the order on disk, and the table is used in every question about items.

**5. C.** Taught in 'Meet the data: load the shop into Postgres', theory part 3. The products with the categories `pc_gamer` and `portateis_cozinha_e_preparadores_de_alimentos` have no translation, and a foreign key would refuse them. So a join from products to translations can miss partners, which matters for the kind of join you choose.
*Why not the others:* A: a foreign key links tables of any sizes: 99,441 orders point into 99,441 customers, and 112,650 items into 32,951 products. B: the order of loading could be changed; the data would still break the rule. D: `orders.customer_id` is text and is a foreign key.

**6. D.** Taught in 'Meet the data: load the shop into Postgres', theory part 6. A foreign key makes the database refuse a row that points to nothing, so the row pointed to must already be there: customers before orders, orders before items.
*Why not the others:* A: alphabetical order would load `category_translation` and `customers` first but `order_items` before `orders`, which would fail. B: memory is not the reason; `geolocation`, the biggest table, has no keys and could go anywhere. C: COPY loaded each table in about a second or less.

**7. A.** Taught in 'Meet the data: load the shop into Postgres', theory part 6. The loader works in one transaction; its `DROP TABLE` locks the tables, so a reader waits until the commit and then sees the new, complete data: 5.5 seconds, then 99,441. Nobody ever sees half a load.
*Why not the others:* B: the deletion is not visible to others before the commit. C: half-loaded tables are never visible, which is the point of the transaction. D: the old table exists for everyone else until the commit.

**8. B.** Taught in 'Serve the model as an API', theory part 6. With n = 7 values, p50 is at place ⌈0.5 × 7⌉ = ⌈3.5⌉ = 4 of the sorted list: 26.9 ms. That is the median, the value half the runs stay under, and the number this page reports for its timings, because one slow run (36.6 ms, probably another query on the server at the same moment) would pull the average up.
*Why not the others:* A: 26.6 is at place 3. C: 28.3 is the average, pulled up by the slow 36.6. D: 36.6 is the slowest run, the p100.

**9. D.** Taught in 'A client that survives errors', theory part 2. The read timeout is the longest silence between pieces of the answer, not the total time. A streaming server that sends a piece every second never reaches a 5-second read timeout, even after a minute.
*Why not the others:* A: that is a deadline, which `ModelClient` sets for the whole call. B: that is the connect timeout. C: no timeout limits the rate of requests.

**10. C.** Taught in 'Setup and first LLM call', theory part 1. Matrix multiplication is millions of independent multiply-and-add steps, and a GPU runs them on thousands of simple cores at once: a stadium of students against a few professors. (A database join is different work: comparing keys and moving rows, which PostgreSQL does on the CPU.)
*Why not the others:* A: a GPU's cores are slower one by one than a CPU's; there are far more of them. B: our V100 has 32 GB, much less than the server's main memory. D: Python runs on the CPU; it only sends work to the GPU.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress).

Now go back up and read the [theory](#theory).

### Answers: quiz after

**1. D.** An INNER JOIN drops an order without items; a LEFT JOIN keeps it as one row, with NULL in every column of `order_items`. `WHERE i.order_id IS NULL` found exactly those 775 orders, 603 of them `unavailable` and 164 `canceled`.
*Why not the others:* A: then the LEFT JOIN would have about 225,000 rows. B: the foreign key on `order_items.order_id` makes an item without an order impossible, and a LEFT JOIN from orders would not keep it anyway. C: orders with several items are in both joins equally; that is fan-out, not the difference between INNER and LEFT.

**2. C.** The zip code is not unique in `geolocation`: 19,015 zip codes for 1,000,163 rows. Each customer meets every map point of their zip code, so the rows are the sum over zip codes of (customers in it × points in it): 15,083,455, about 152 per customer. This is fan-out, and `join_check` warns about it: "up to 1,146".
*Why not the others:* A: the state is not part of the condition. B: a CROSS JOIN would give 99,441 × 1,000,163, almost 100 billion rows; the type of the column does not change the kind of join. D: `customers` has all 99,441 customers; the extra rows are copies.

**3. A.** The grain changed from "one payment" to "one pair of payment and item". A payment of an order with three items stands on three rows and is added three times. Order `0008288a...` shows it in small: two items, one payment of 126.54, a sum of 253.08 after the join.
*Why not the others:* B: only `payment_value` was added; `freight_value` was not in the sum. C: the condition `i.order_id = p.order_id` pairs only payments and items of the same order. D: `numeric` is exact; there is no rounding at all.

**4. D.** Bring each side to the grain of the join first: `GROUP BY order_id` in two subqueries gives one row per order on each side, and a join on a key that is unique on both sides cannot repeat anything. We got 98,665 orders, 15,846,280.17 paid and 13,591,508.73 of item prices; the payments are lower than 16,008,872.12 only because the INNER JOIN dropped the 775 orders that have payments but no items.
*Why not the others:* A: the growth was 27% overall, not double, and different for every order (twice for 2 items, 21 times for 21). B: that throws away different payments of the same amount (7,700,442.27). C: a CROSS JOIN pairs every payment with every item of the whole shop, far worse.

**5. A.** `sum(DISTINCT x)` first removes repeated values of x, and then adds. It does not know which rows are the "same payment"; it only sees amounts. 324 payments of exactly 50.00 become one 50.00, and so on for every common amount.
*Why not the others:* B: DISTINCT looks at values, not at orders. C: it works on any type that can be compared, `numeric` included. D: it does not look at orders or their first payment at all.

**6. A.** A key value with several rows is a "many" side: every row of the other table that has that `order_id` is repeated once per payment. One order has 29 payments, so up to 29 copies. Before joining, either bring `order_payments` to one row per order, or make sure repeats are what you want.
*Why not the others:* B: several payments per order are normal (an order paid in parts, with a voucher and a card). C: it has one, the pair (`order_id`, `payment_sequential`); `order_id` alone is not unique. D: the database joins without complaint, which is exactly why the check is needed.

**7. C.** A self-join reads one table as two. The aliases `e` and `m` name the two copies, so `e.salary` is the employee's salary and `m.salary` the manager's, found through `m.id = e.manager_id`. The answer was Ines (155 against Leo's 150) and Olu (185 against Kenji's 175).
*Why not the others:* A: the table is stored once; the copies exist only inside the query. B: the alias is about meaning, not speed; without it the query cannot say which copy it means. D: there is only one table, `staff`, and managers are rows in it.

**8. B.** UNION ALL stacks all 99,441 customer rows and all 3,095 seller rows: 102,536. UNION then removes the repeats, leaving the 4,196 different cities. Finding the repeats has a price: 26.9 ms for UNION against 6.7 ms for UNION ALL (medians of 7 runs).
*Why not the others:* A: only the two queries of the statement take part. C: that is INTERSECT, 534 cities. D: UNION ALL adds each row once, as it is.

**9. D.** The database runs `FROM` and the joins first, `WHERE` afterwards. After the LEFT JOIN, an order without a 5-star review has NULL or another score; `= 5` is not true for it, and `WHERE` drops it: the LEFT JOIN became an INNER JOIN. Inside `ON`, the condition only decides which reviews are partners. (99,693 is more than 99,441 because a few orders have two 5-star reviews.)
*Why not the others:* A: it is the other way round: `ON` belongs to the join, which runs before `WHERE`. B: `ON` conditions are what a join is made of; this one did its job. C: each review appears once; the extra rows are orders with two 5-star reviews.

**10. B.** The database compares join keys exactly, letter by letter. `belo horizont` and `belo horizonte` are different values, and a join or an INTERSECT never pairs them. No error is raised; the partners are just missing. Join on ids, and clean a text key (spelling, state names, spaces) before joining on it.
*Why not the others:* A: most of the 77 are cities that have customers, written differently. C: EXCEPT did exactly what it should: it compared exact values. D: city names are text; the trouble is the spelling, not the type.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress) next to your quiz-before score.

Next: the [interview questions](#interview-questions).

### Answers: interview questions

Read these only after you have answered out loud. The words in **bold** are the proper technical terms: use them in a real interview. The plain explanation next to each one is for you, so you understand what you are saying.

#### 1. After a join, total revenue doubled. What happened, and how do you fix it?

- **What happened: fan-out.** The revenue was joined to a table that has **several rows per key** (a one-to-many or many-to-many join). Each revenue row was repeated once per matching row, and `sum()` added every copy. The **grain** of the result changed (from "one payment" to "one payment and one item"), but the sum still treated each row as a payment.
- **Our example:** the Olist payments add up to 16,008,872.12. Joined with the order items, the same payments add up to 20,308,134.71 (+27%). One order with two items and one payment of 126.54 adds up to 253.08: exactly double. It doubles exactly when every order has two partners; in real data the growth is uneven, which makes it hard to notice.
- **How to find it:** compare row counts before and after the join; check the key on the side that should be "one": `SELECT key, count(*) FROM t GROUP BY key HAVING count(*) > 1`; reconcile the total with the source.
- **Fixes:**
  1. **Pre-aggregate**: bring each side to the grain of the join before joining (`GROUP BY order_id` in a subquery or a CTE, a named step of a query), then join on a key that is unique on both sides.
  2. **Do not join what the number does not need**: the total of payments needs only `order_payments`. To filter by another table without repeating rows, use `EXISTS` (a test "is there at least one matching row?") instead of a join.
  3. **Split on purpose**: a number of the order (a payment) split by product needs a rule (by item price, for example), written down.
- **Not a fix:** `sum(DISTINCT amount)`: it removes different payments of the same amount (we got 7,700,442.27). `count(DISTINCT id)` is fine for counting, because ids are unique by meaning.
- **Prevention:** a **data test** that fails when a key that should be unique repeats (our `require_unique`; warehouse tools have the same test built in), and known grains written next to every table.

#### 2. What kinds of join are there? Why can a LEFT JOIN return more rows than the left table has?

- **INNER JOIN**: only the pairs that match; rows without a partner disappear (and with them their part of every total: 775 orders without items).
- **LEFT (OUTER) JOIN**: every row of the left table; no partner means one row with **NULLs** on the right. **RIGHT JOIN** is the mirror; write it as a LEFT JOIN with the tables swapped.
- **FULL (OUTER) JOIN**: matched pairs plus the unmatched rows of both sides; good for comparing two sources (reconciliation).
- **CROSS JOIN**: every row with every row, m × n; for grids of all combinations, or by accident when a condition is missing.
- **Self-join**: a table with itself, through two aliases (employee and manager).
- **Why more rows:** LEFT JOIN guarantees *at least* one row per left row, not *exactly* one. A left row with k partners appears k times (max(1, k) rows). Orders LEFT JOIN items gave 113,425 rows for 99,441 orders. The rows of an inner join are Σ over key values of L(k) × R(k).
- **The classic follow-up trap:** a condition on the right table in `WHERE` (`WHERE r.score = 5`) removes the NULL rows and turns the LEFT JOIN into an INNER JOIN; put it into `ON` (57,328 against 99,693 rows on our data).
- How a database executes joins (nested loop, hash join, merge join) is the subject of 'Indexes and query plans'; the 15-million-row join here ran as a parallel hash join.

#### 3. Write a query that finds the employees who earn more than their manager.

```sql
SELECT e.name AS employee, e.salary, m.name AS manager, m.salary AS manager_salary
FROM staff e
JOIN staff m ON m.id = e.manager_id     -- pair each employee with their manager's row
WHERE e.salary > m.salary;
```

- It is a **self-join**: one table read as two through the aliases `e` (employee) and `m` (manager). On our Orbit staff table it returned Ines (155, Leo 150) and Olu (185, Kenji 175).
- **INNER JOIN** drops the people with no manager (the chief executive), which is right here: nobody to compare with. To list everyone with their manager, use `LEFT JOIN`.
- **Follow-ups to expect:** ties (`>` against `>=`); the same question per department (add `AND e.department = m.department` or group by it); the whole chain of managers above a person, which needs a recursive query ('CTEs, subqueries and views'); and pairs inside one table without repeats, which need `a.id < b.id` (our 3,939 pairs of orders by one person).

#### 4. What is the difference between UNION and UNION ALL? What do INTERSECT and EXCEPT do?

- All four are **set operations**: they stack the results of two queries **one under the other**. Both queries need the same number of columns, with matching types; the column names come from the first query.
- **UNION ALL** keeps every row, repeats included. **UNION** removes repeated rows, which costs a sort or a hash table: on our cities, UNION took 26.9 ms and UNION ALL 6.7 ms. Use UNION ALL by default when the parts cannot overlap or repeats are wanted; UNION only when you need each row once.
- **INTERSECT**: the rows in both results (534 cities with customers and sellers). **EXCEPT** (called `MINUS` in Oracle): the rows of the first result that are not in the second; the order matters (3,585 against 77).
- They compare **whole rows**, and treat two NULLs as equal (unlike `=` in a join condition). `INTERSECT ALL` and `EXCEPT ALL` keep repeats by counting them.
- **Joins against set operations**: a join adds columns from another table, matched by a key; a set operation adds rows of the same shape. EXCEPT is one way to find rows without a partner; 'NULL: the value that is not there' compares it with `NOT EXISTS` and `LEFT JOIN ... IS NULL`.

#### 5. How do you make sure a join did not change your numbers?

- **Know the grain** of each table before the join (one order, one item, one payment), and the grain you want after it.
- **Check the key on the "one" side** is unique: `GROUP BY key HAVING count(*) > 1` must return nothing. In Orbit, `require_unique(conn, table, columns)` raises an error if not.
- **Count rows before and after**: an order-level result must have as many rows as there are orders (99,441). More means fan-out; fewer means an INNER JOIN dropped rows without a partner.
- **Reconcile totals** with the source: the payments must still add up to 16,008,872.12, or the difference must be explained (162,591.95 of payments belong to the 775 orders without items).
- **Choose the join kind on purpose**: LEFT when rows without a partner must stay; check how many rows have NULL partners.
- **Automate**: the same checks as data tests in the pipeline, so they run every day, not only when someone is suspicious.

#### 6. Using joins and aggregate functions, how many customers come back after their first order? Show it by cohort.

The file [`sql/012-joins-and-their-traps/04_returning_customers.sql`](../../sql/012-joins-and-their-traps/04_returning_customers.sql) does it, and the steps are the ones to say out loud:

1. **Find the person.** In Olist, `customer_id` is new for every order; the person is `customer_unique_id`. Join `orders` to `customers` (one customer per order, no fan-out) and group by the person: 96,096 people, of whom 2,997 (3.1%) placed more than one order.
2. **Find the cohort** (the group a person belongs to by when they started): the month of their first order, `date_trunc('month', min(order_purchase_timestamp))`, one row per person.
3. **Join back to all the orders of each person.** This fans out on purpose, one row per order. So count people with **`count(DISTINCT person)`**, never `count(*)`.
4. **Count who came back** in a window, for example within 90 days of the first order, with a condition inside the count.

```sql
SELECT date_trunc('month', f.first_at)::date AS cohort,
       count(DISTINCT f.person) AS people,
       count(DISTINCT CASE WHEN o.order_purchase_timestamp > f.first_at
                            AND o.order_purchase_timestamp <= f.first_at + interval '90 days'
                           THEN f.person END) AS back_within_90_days
FROM (SELECT c.customer_unique_id AS person, min(o.order_purchase_timestamp) AS first_at
      FROM orders o JOIN customers c ON c.customer_id = o.customer_id
      GROUP BY c.customer_unique_id) f
JOIN customers c ON c.customer_unique_id = f.person
JOIN orders o ON o.customer_id = c.customer_id
GROUP BY 1 ORDER BY 1;
```

(`CASE WHEN ... THEN ... END` gives a value only when its condition is true, and NULL otherwise, which `count` skips.) On our data, for 2017: January 764 people, 24 back within 90 days (24 ÷ 764 = 3.1%); May 3,596 and 93 (2.6%); November 7,304 and 150 (2.1%). Very few people buy twice in this marketplace, which is itself a finding.

The traps to name: counting `customer_id` instead of the person; `count(*)` after the fan-out; a window that the newest cohorts have not lived through yet (the last months of the data look worse only because time ran out); and defining "came back" before you look at the numbers. Day-1, day-7 and day-30 retention on visits, with the usual dashboards, is built in 'Product metrics: active users, retention, churn'.

---

<!-- nav:start -->
**Previous:** [011 · SELECT and the order of execution](011-select-and-the-order-of-execution.md) · **Next:** [013 · NULL: the value that is not there](013-null-the-value-that-is-not-there.md) · [Phase 01: The shop's database](README.md) · [Roadmap](../../ROADMAP.md)

**Next milestone:** *Your first model predicts which orders will arrive late.* (The first model, end to end, in 10 iterations)
<!-- nav:end -->
