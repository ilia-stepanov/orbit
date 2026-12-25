# 014 · Keys and normal forms

`DE` · `Scratch` · [Phase 01: The shop's database](README.md) · 30 minutes

**Goal:** find out why the shop's data is split into many tables instead of one big sheet. Build that big sheet from the real shop (one wide row per order item, 112,650 rows), measure how often it repeats itself and what goes wrong when someone changes it, then write the code that finds the rules hidden in it and splits it, step by step, until every fact is stored once. Check the split in the database: the parts must join back into exactly the sheet you started from.

**You will learn:** what a functional dependency is ("this column decides that one") and how to test one on real rows; what superkeys, candidate keys, primary keys, foreign keys, natural and surrogate keys are; the first, second and third normal forms, with one real example of each problem; the update, insertion and deletion anomalies; how to split a table so that nothing is lost (a lossless split) and how a wrong split invents rows; what splitting costs (space, joins) and when to break the rules on purpose (denormalization); and how to draw the result as an entity-relationship diagram.

**Words you need first:**

- **Terminal:** the text window where you type commands. All commands on this page run in the project folder, `~/orbit`.
- **Database, table, row, column:** from 'Meet the data: load the shop into Postgres'. Our database, **PostgreSQL**, keeps the shop in nine **tables**; a **row** is one record (one order), a **column** one kind of value (the order's status).
- **Primary key / foreign key:** a column (or several) whose value names exactly one row / a column whose values must exist as the primary key of another table ('Meet the data: load the shop into Postgres'). This page looks at keys more closely.
- **JOIN, LEFT JOIN, grain:** putting the rows of two tables side by side where a condition holds; a LEFT JOIN also keeps the rows of the left table that found no partner; the grain is what one row stands for ('Joins and their traps').
- **NULL:** the database's mark for "no value here"; it never equals anything, not even another NULL ('NULL: the value that is not there').
- **Python, function, dictionary:** a **function** is a named piece of code that takes inputs and gives back a result; a **dictionary** maps names to values, such as `{"seller_id": "6560211a", "seller_city": "sao paulo"}`.

> **From Maya, head of data:** The sales team keeps one giant spreadsheet with every order item, the customer's city, the product's category and the seller's city on each line, because "it is all in one place". Last week our busiest seller moved from São Paulo to Campinas; someone updated the city on the 2018 lines only, and now the sheet says she is in two cities at once, and two reports disagree about where she ships from. Please show the team, with our own data, why the database keeps these facts in separate tables, and give us a method to split a sheet like that so that every fact lives in exactly one place. I also want to know when it is right to keep a wide sheet anyway.

## How to use this page

Everything for this iteration is on this one page. Work from top to bottom, and do not look at the answers before you have answered.

| Step | What you do | Time |
|---|---|---|
| [Quiz before](#quiz-before) | Answer 10 questions about earlier iterations, then check them | 5 min |
| [Theory](#theory) | Read the ideas behind this iteration | 5 min |
| [Practice](#practice) | Fill three gaps in the code, split the real shop, see the anomalies in the database | 10 min |
| [Quiz after](#quiz-after) | Answer 10 questions about what you did, then check them | 5 min |
| [Interview questions](#interview-questions) | Answer two out loud, then compare with the model answers | 5 min |
| [Finish](#finish) | Write down your scores and what you measured, and save your work | 2 min |
| [Answers](#answers) | All the answers, at the end of the page | |

## Quiz before

All 10 questions come back to what earlier iterations taught: most to joins ('Joins and their traps') and NULL ('NULL: the value that is not there'), which this iteration uses to put split tables back together, one to keys ('Meet the data: load the shop into Postgres'), one to grouping ('SELECT and the order of execution'), and two to older ideas about services. Each one is marked *review* with the iteration it comes from. Write your answer on the **Your answer** line under each question, or run `uv run python scripts/quiz.py 014` to answer by clicking. Answer all 10 first, and only then check them in [Answers: quiz before](#answers-quiz-before) at the end of this page.

A few words used below: a **table** holds rows (records) and columns (kinds of values); a **join** puts the rows of two tables side by side where a condition holds; **NULL** is the database's mark for "no value here"; a **query** is a question to the database, written in **SQL**, the language of databases.

**1.** *(review: 'Joins and their traps')* `order_items` is joined with `order_payments` on `order_id`. One order has 3 items and 2 payments. How many rows does the join give for this order?

- A. 6
- B. 5
- C. 3
- D. 2

**Your answer:**

**2.** *(review: 'Joins and their traps')* What is the **grain** of a table?

- A. The size of the table on disk
- B. The number of columns the table has
- C. What one row of the table stands for: one order, one item, one payment
- D. The order in which the rows are sorted

**Your answer:**

**3.** *(review: 'Meet the data: load the shop into Postgres')* `orders.customer_id` is a **foreign key** to `customers`. You try to delete a customer who still has an order. What happens?

- A. The database refuses: the order would then point to a customer who does not exist
- B. The customer is deleted, and the order keeps the old id
- C. The customer and the order are both deleted without a question
- D. The customer is deleted, and the order's `customer_id` becomes NULL

**Your answer:**

**4.** *(review: 'NULL: the value that is not there')* 610 products have no category (NULL). `SELECT product_category_name, count(*) FROM products GROUP BY product_category_name` makes one row per group. What happens to those 610 products?

- A. They make 610 groups of one product each
- B. They make one group, with NULL as its name: GROUP BY treats all NULLs as the same value
- C. They are left out of the result
- D. The query fails with an error

**Your answer:**

**5.** *(review: 'NULL: the value that is not there')* What does `NULL IS DISTINCT FROM NULL` give?

- A. true
- B. unknown
- C. false: IS DISTINCT FROM treats two NULLs as the same value
- D. An error

**Your answer:**

**6.** *(review: 'Joins and their traps')* To list the pairs of orders placed by the same person, `customers` is joined to itself on `customer_unique_id`, with the extra condition `c1.customer_id < c2.customer_id`. Why the `<`?

- A. It makes the query faster, and does not change the result
- B. It keeps only the customers who ordered first
- C. It sorts the pairs by customer id
- D. Without it, every row also pairs with itself, and every pair comes twice (A with B, and B with A)

**Your answer:**

**7.** *(review: 'SELECT and the order of execution')* You want the `seller_id` values that appear on more than one row of a table. Which query is right?

- A. `SELECT seller_id FROM t WHERE count(*) > 1 GROUP BY seller_id;`
- B. `SELECT seller_id, count(*) FROM t ORDER BY count(*) > 1;`
- C. `SELECT seller_id FROM t GROUP BY seller_id HAVING count(*) > 1;`
- D. `SELECT DISTINCT seller_id FROM t WHERE seller_id > 1;`

**Your answer:**

**8.** *(review: 'Joins and their traps')* The cities of customers `EXCEPT` the cities of sellers gave 3,585 rows; sellers `EXCEPT` customers gave 77. What does `EXCEPT` return?

- A. The rows that are in both results
- B. The rows of the first result that are not in the second, so the order of the two matters
- C. Every row of both results, repeats included
- D. The rows that differ in at least one column, in any order

**Your answer:**

**9.** *(review: 'A client that survives errors')* What is **exponential backoff**?

- A. Sending the same request to several servers at once and keeping the first answer
- B. Giving up after the first failure
- C. Making every request smaller after a failure
- D. Waiting longer after each failed attempt (for example 0.5, 1, 2, 4 seconds), usually with a little randomness, before trying again

**Your answer:**

**10.** *(review: 'Serve the model as an API')* What is the **throughput** of a server?

- A. The time one request waits for its first word
- B. The longest time any request waited
- C. The number of users who are logged in
- D. The amount of work it finishes per second over all requests together, for example tokens per second

**Your answer:**

**Done?** Check yourself in [Answers: quiz before](#answers-quiz-before), then come back and read the theory.

## Theory

Why one big sheet goes wrong, the rules hidden in a table, keys, the three normal forms, how to split a table without losing anything, and when to break the rules on purpose. Every new word is explained the first time it appears. Every number comes from our copy of the shop on this server, from the two files of the practice.

### 1. One big sheet, and why it hurts

Maya's spreadsheet can be rebuilt from our database with one query: join five tables and keep one wide row per order item. We call it **the sheet**. It has 112,650 rows and 13 columns:

| order_id | order_item_id | order_status | customer_city | product_id | product_category_name | ..._english | seller_id | seller_city | seller_state | price |
|---|---|---|---|---|---|---|---|---|---|---|
| 001021ef... | 1 | delivered | ivaipora | 5d7c2306... | fashion_bolsas_e_acessorios | fashion_bags_accessories | 6560211a... | sao paulo | SP | 49.00 |
| 00418a49... | 1 | delivered | osasco | 5e21d5ca... | relogios_presentes | watches_gifts | 6560211a... | sao paulo | SP | 49.00 |
| 040a4487... | 1 | delivered | criciuma | a62e25e0... | relogios_presentes | watches_gifts | 634964b1... | rio de janeiro | RJ | 105.00 |
| 040a4487... | 2 | delivered | criciuma | 481aad97... | relogios_presentes | watches_gifts | 95e03ca3... | rio de janeiro | RJ | 35.00 |

(Two more columns, the order's date and the customer's state, are left out here to fit the page.) Look at seller `6560211a...`: "sao paulo, SP" is written on both of its rows. In the whole sheet it is written on **2,033** rows, because this seller sold 2,033 items. Over all 3,095 sellers, a seller's city is written **36.4 times** on average. The same fact stored many times is called **redundancy**.

Redundancy is not only wasted space. It causes three kinds of trouble, called **anomalies** (things that go wrong when you change the data):

- **Update anomaly:** one fact changes, and many rows must change with it. "The busiest seller moved to Campinas" is `UPDATE 2033` on the sheet. If someone changes only some of them, the sheet contradicts itself. We did exactly what happened to Maya's team: changed only the rows of 2018. The sheet then said **1,083** rows "campinas" and **950** rows "sao paulo" for the same seller, and nothing stopped it.
- **Insertion anomaly:** a fact cannot be written down until another fact exists. A new seller who has sold nothing yet has no row in the sheet: a row needs an order and an item number. The database refused: `null value in column "order_id" ... violates not-null constraint`.
- **Deletion anomaly:** deleting one fact deletes another one with it. **509** sellers appear on exactly one row. Delete that one sale (a mistaken order) and the shop forgets the seller exists, and where.

Think of a class where every pupil's notebook has the teacher's phone number copied in. When the teacher gets a new number, 30 notebooks must change, and one pupil who was absent keeps the old one. A notice board with the number written once solves it: everybody looks there. Splitting tables is the database's notice board.

### 2. The rules hidden in a table: functional dependencies

Why does the city repeat? Because the seller **decides** the city: each seller has one city. That is a rule of the business, and it is written like this:

```
seller_id → seller_city
```

Read it out loud: "seller_id decides seller_city", or "seller_city depends on seller_id". Such a rule is a **functional dependency**. The column(s) on the left are its **left side**, the column on the right its **right side**. The rule means: **any two rows with the same left side have the same right side.** It does not say that two sellers cannot share a city; it says one seller cannot have two.

**How to test a rule on rows.** Go through the rows and remember, for every left-side value, the right-side value you saw with it. If a left-side value comes back with a different right-side value, the rule is broken. That is the first function you write in the practice. A faster way, used by our finished code, counts:

```
X → A holds   exactly when   (number of different values of X) = (number of different values of X and A together)
```

X is the left side, A the right side. Worked example: the sheet has 3,095 different `seller_id` values, and 3,095 different pairs (`seller_id`, `seller_city`). If any seller had two cities, there would be at least 3,096 pairs. Equal counts, so the rule holds.

**What the code found in the sheet.** We tested every rule with one column on the left (13 × 12 = 156 rules) in about **2 seconds**. Nine hold:

```
order_id → order_status, order_purchase_timestamp, customer_city, customer_state
product_id → product_category_name, product_category_name_english
product_category_name → product_category_name_english
seller_id → seller_city, seller_state
```

And two that look natural do **not** hold:

- `customer_city → customer_state`: **162** city names exist in more than one state. There is a Santa Maria in the Federal District, Rio de Janeiro, Rio Grande do Norte and Rio Grande do Sul. A city's name does not decide its state, in the same way as "Springfield" does not tell you which American state you mean.
- `seller_city → seller_state`: **23** names, and one of them is "rio de janeiro" written with the states RJ, RN and SP. Some of these are typing mistakes in the data, but the rule is broken either way.

**Data can break a rule, but it cannot prove one.** A rule that holds in 112,650 rows today may hold by chance, and break with tomorrow's rows. So the code suggests and a person decides: the rules we design with are the ones the business promises ("a seller has one address"), checked against the data.

### 3. Keys, said precisely

'Meet the data: load the shop into Postgres' called a primary key "the column(s) whose value names exactly one row". With functional dependencies we can say it more exactly.

- A **superkey** is a set of columns that decides every column of the table. In the sheet, (`order_id`, `order_item_id`, `price`) is a superkey: it names one item. So is every bigger set.
- A **candidate key** is a superkey with nothing to spare: remove any column, and it stops deciding everything. (`order_id`, `order_item_id`) is one: `order_id` alone does not decide the product (an order can have several items), and `order_item_id` alone is only 1, 2, 3 in every order. A table can have several candidate keys: in a table of countries, both the country code and the country's name decide everything.
- The **primary key** is the candidate key you choose to name rows with, and the one the database enforces. A **prime column** is a column that belongs to some candidate key.
- A **natural key** is a key that exists in the real world (a country code, a passport number). A **surrogate key** is a number or code made up only to name rows, such as Olist's long `order_id` values. Surrogate keys never change and are short to join on; natural keys mean something, but can change (people change their email address).
- A **foreign key** points from one table to the key of another. After a split, foreign keys are what holds the pieces together.

**The closure: how to find what a set of columns decides.** Start with the set. Go through the rules: whenever you know a rule's whole left side, add its right side. Repeat until nothing new comes in. Worked example, the closure of {`product_id`}:

```
start:                                             {product_id}
product_id → product_category_name               {product_id, product_category_name}
product_category_name → ..._english              {product_id, product_category_name, product_category_name_english}
no rule adds anything more: done
```

A set is a superkey when its closure holds every column. That is the second function you write in the practice, and the finished code uses it to find the candidate keys: it tries the smallest sets first. For the sheet it found one candidate key, (`order_id`, `order_item_id`), and the data agreed: among all 91 sets of one or two columns, that pair is the only one whose values differ in every row.

### 4. First normal form: one value in each cell

A **normal form** is a level of tidiness of a table, with a test that says whether the table passes. They build on each other: a table in the third normal form is also in the second and the first. Edgar Codd defined the first in his paper of 1970 (the paper of this phase) and the second and third in 1971.

**First normal form (1NF):** every cell holds one value, not a list, and every row can be named by a key. A sheet with one row per order and a cell `products: 5d7c2306, 5e21d5ca, a62e25e0` breaks it. Why that hurts: "which orders contain product 5e21d5ca?" becomes a text search inside the cell, which is slow and finds `5e21d5ca9` too; no foreign key can check the ids in the list; and "the price of the second product" has nowhere to live. The fix is one row per element: one row per order item, which is how Olist and our sheet store it. The finished code has a small function for it, `first_normal_form()`, and PostgreSQL does the same with `unnest()`.

What counts as "one value" depends on what you ask. A date is one value until you need its month; a full address in one cell is fine until you need "all customers in São Paulo". Our sheet is in 1NF.

### 5. Second normal form: the whole key

**Second normal form (2NF):** the table is in 1NF, and no column outside the keys is decided by only **part** of a candidate key. Such a rule is a **partial dependency**. It can only happen when a key has several columns.

The sheet's key is (`order_id`, `order_item_id`), but `order_id` alone decides `order_status`, the date and the customer's city and state. So the status of an order with 3 items is written 3 times, and changing it means changing 3 rows. The code listed exactly these four rules as breaking 2NF.

The fix: move what depends on `order_id` alone into a table whose key is `order_id`:

```
orders (order_id, order_status, order_purchase_timestamp, customer_city, customer_state)     98,666 rows
```

### 6. Third normal form: nothing but the key

**Third normal form (3NF):** the table is in 2NF, and no column outside the keys is decided by another column outside the keys. Such a rule is a **transitive dependency**: the key decides `seller_id`, and `seller_id` decides `seller_city`, so the city depends on the key only "through" the seller. The exact test, which the code uses: a rule X → A breaks 3NF when X is not a superkey and A is not a prime column. It catches the partial dependencies of 2NF too.

In the sheet, the code found five transitive rules: `product_id → product_category_name`, `product_id → product_category_name_english`, `product_category_name → product_category_name_english`, `seller_id → seller_city`, `seller_id → seller_state`. The fix again: one table per thing the rule talks about (`products`, `categories`, `sellers`).

A short way to remember all three, from William Kent (1983): **every column must tell a fact about the key (1NF), the whole key (2NF), and nothing but the key (3NF).** People add "so help me Codd", after Edgar Codd.

**One step further: BCNF.** The Boyce–Codd normal form (1974) drops the exception for prime columns: the left side of every rule must be a superkey, full stop. It differs from 3NF only in tables with several overlapping candidate keys, which are rare. Our five tables are in BCNF too. Higher normal forms (4NF, 5NF) deal with other kinds of repeats; interviews rarely go there.

### 7. The split, step by step, and how to know nothing was lost

The finished code designs the tables with a method from 1976 (Philip Bernstein's **synthesis**):

1. **Remove the rules that follow from others.** `product_id → product_category_name_english` follows from `product_id → product_category_name` and `product_category_name → ..._english`, so it goes. What is left is called a **minimal cover**.
2. **Make one table for each left side.** Its key is the left side, and its other columns are what the left side decides.
3. **Make sure one table holds a candidate key of the sheet.** That table is what links the others.
4. **Drop any table whose columns all sit inside another table.**

For the sheet, this gave five tables (key in brackets):

```
order_items  (order_id, order_item_id)  product_id, seller_id, price        112,650 rows
orders       (order_id)  order_status, order_purchase_timestamp, customer_city, customer_state   98,666 rows
products     (product_id)  product_category_name                            32,951 rows
categories   (product_category_name)  product_category_name_english         74 rows (73 categories and NULL)
sellers      (seller_id)  seller_city, seller_state                         3,095 rows
```

It is the shape of Olist's own tables, found from the rules alone. As an **entity-relationship diagram** (ER diagram: a drawing of the tables, called entities, and the links between them; `──<` reads "one ... has many ...", as in 'Meet the data: load the shop into Postgres'):

```
orders ──< order_items >── products >── categories
                │
                └────────> sellers
```

**Lossless: the parts must give back the sheet.** A split is **lossless** when joining the parts gives exactly the original rows: none missing, none invented. Ours is: in Python, and in PostgreSQL, the parts joined back gave **112,650 rows, 0 missing, 0 invented**. Why it works: every join links a column that is the **key of one side** (`order_id` is the key of `orders`, `seller_id` of `sellers`), so each item finds exactly one partner. That is a one-to-many join, without fan-out ('Joins and their traps').

**A wrong split invents rows.** Cut the sheet at `seller_city` instead of `seller_id`: one part without the seller's id, and a part (seller_id, seller_city, seller_state). Joining them on `seller_city` matches every Rio de Janeiro item with every seller of Rio de Janeiro. On 5 rows in the tests, two sellers in "rio de janeiro" (RJ) and one in "rio de janeiro" (SP) turned 3 items into 9 rows. The rule to remember: split at a column that decides the others (a key of the new table), never at one that only repeats.

**NULL in the join.** 1,603 items belong to products without a category. A plain `JOIN` to `categories` lost all of them (111,047 rows instead of 112,650): NULL never equals anything. A `LEFT JOIN` keeps them. (The items of the 2 categories without an English name are not lost: those categories have their row in `categories`, with NULL as the English name.) Our Python code treats `None` as a value, like `GROUP BY` does, so to compare, the database version joins with `IS NOT DISTINCT FROM` on that one column. On every column it would be a mistake: PostgreSQL can only use its fast hash join with `=`, and with `IS NOT DISTINCT FROM` everywhere it chose a nested loop (every row compared with every row) and ran for over two minutes before we stopped it.

### 8. What the split cost, and what it bought

We measured both designs in PostgreSQL, the sheet and the five parts, each with the index of its key:

| | Sheet | Five parts |
|---|---|---|
| Rows | 112,650 | 247,436 |
| Values stored (rows × columns) | 1,464,450 | 1,131,915 |
| Size of the rows | 26.2 MB | 30.7 MB |
| Size of the key indexes | 6.7 MB | 14.7 MB |
| "The busiest seller moved": rows to change | 2,033 | 1 |
| Can it say one seller is in two cities? | yes | no: one row per seller |
| Report "revenue by customer state and category" (median of 7 runs) | about 43 ms | about 105 ms (three joins) |

Two surprises, both real:

- **The parts are bigger, not smaller.** They hold 23% fewer values, but more bytes. The facts we stopped repeating are short (a two-letter state, a city name), while the parts must store the long ids that link them twice (`order_id` in `orders` and in `order_items`, `product_id` in `products` and in `order_items`), every row carries about 24 bytes of the database's bookkeeping ('Meet the data: load the shop into Postgres'), and five keys need five indexes. When the repeated facts are long (a product description, a full address), splitting saves a lot of space. Here it does not. **Normalization buys correctness, not always space.**
- **Reading is slower.** The report needs three joins on the parts and none on the sheet: about 105 ms against 43 ms. That is the price of one fact in one place, paid on every read.

### 9. Breaking the rules on purpose: denormalization

**Denormalization** is putting copies back on purpose, to make reading fast and simple. The rule of thumb:

- A database where many small changes happen all day, like the shop taking orders, is called **OLTP** (online transaction processing). There, the facts must be right after every change: keep it in 3NF. That is our shop's database.
- A database where people read large amounts of data and change little, like reports and dashboards, is called **OLAP** (online analytical processing). There, reads count most and data arrives in batches from the clean tables: wide, denormalized tables are normal. Later phases build them: a star schema in 'A star schema for the shop', and 'One big table or a star?' measures the choice.

How to denormalize safely: keep **one source of truth** (the normalized tables), build the wide copy from it (a view stored as a table, a nightly job), rebuild it rather than edit it, and test that the rules still hold in the copy (`seller_id → seller_city` is one query). 'CTEs, subqueries and views' builds such a stored copy.

**Not every copy is redundancy.** `order_items.price` looks like a copy of the product's price, but it is the price **at the moment of the sale**, a different fact from today's price. The same holds for the delivery address of an order. A fact that must not change when the original changes is a snapshot, and it belongs in the row that recorded it.

### Key terms

| Term | Meaning |
|---|---|
| **Redundancy** | The same fact stored several times, such as one seller's city on 2,033 rows |
| **Update anomaly** | One fact changes and many rows must change with it; a half-done change makes the data contradict itself |
| **Insertion anomaly** | A fact that cannot be stored until another fact exists, such as a seller with no sale yet |
| **Deletion anomaly** | Deleting one fact deletes another with it, such as a seller's city with their only sale |
| **Functional dependency** | A rule X → A: any two rows with the same X have the same A, such as seller_id → seller_city |
| **Closure** | Every column that a set of columns decides, directly or through a chain of rules |
| **Superkey** | A set of columns that decides every column of a table |
| **Candidate key** | A superkey with nothing to spare: remove any column and it stops being one |
| **Prime column** | A column that belongs to some candidate key |
| **Primary key** | The candidate key chosen to name the rows of a table; the database refuses repeats and NULLs in it |
| **Foreign key** | Columns whose values must exist as the key of another table; it holds split tables together |
| **Natural key / surrogate key** | A key that exists in the real world, such as a country code / a code made up only to name rows |
| **Normalization of tables** | Splitting tables, following the rules they keep, until every fact is stored once |
| **First normal form (1NF)** | Every cell holds one value, not a list, and rows can be named by a key |
| **Second normal form (2NF)** | 1NF, and no column outside the keys depends on only part of a candidate key |
| **Third normal form (3NF)** | 2NF, and no column outside the keys depends on another column outside the keys |
| **Partial dependency** | A column decided by part of a composite key, such as order_id → order_status in a table keyed by order and item |
| **Transitive dependency** | A column decided through a column that is not a key, such as key → seller_id → seller_city |
| **BCNF** | Boyce–Codd normal form: the left side of every rule is a superkey; slightly stricter than 3NF |
| **Minimal cover** | The rules left after removing every rule, and every left-side column, that follows from the others |
| **Lossless split** | A split whose parts, joined back, give exactly the original rows |
| **Entity-relationship diagram** | A drawing of the tables (entities) and the links between them, such as one order having many items |
| **Denormalization** | Storing copies on purpose, usually for fast reading, built from one normalized source of truth |
| **OLTP / OLAP** | Databases for many small changes all day / for reading and analysing large amounts of data |

### Common mistakes

- Thinking normalization is mainly about saving disk. Here the split made the data bigger (32.9 MB to 45.4 MB); what it bought was one row to change instead of 2,033, and no contradictions.
- Trusting a rule because the data does not break it today. Data can only break a rule; the business must promise it.
- Assuming a city's name decides its state: 162 names in the shop's customer data are in several states.
- Splitting at a column that only repeats (`seller_city`) instead of one that decides (`seller_id`): the join back invents rows.
- Joining the parts back with plain `JOIN` when a link column can be NULL: 1,603 items disappear. Use `LEFT JOIN`.
- Writing `IS NOT DISTINCT FROM` on every join column "to be safe": PostgreSQL cannot hash-join on it, and the join ran for minutes.
- Treating a snapshot as redundancy: the price on an order item is the price of that day, not a copy of today's price.
- Editing a denormalized copy by hand. Rebuild it from the source of truth instead.
- Storing a list in one cell ("p1, p2, p3"), which breaks 1NF and makes every search a text search.
- Giving a key columns it does not need: (order_id, order_item_id, price) names an item, but it is a superkey, not a candidate key.

### Read more

- Wikipedia, [*Database normalization*](https://en.wikipedia.org/wiki/Database_normalization): the normal forms side by side, with a worked example from 1NF to 5NF.
- Wikipedia, [*Third normal form*](https://en.wikipedia.org/wiki/Third_normal_form): Codd's definition, Zaniolo's test (the one our code uses), and Kent's "nothing but the key".
- Wikipedia, [*Functional dependency*](https://en.wikipedia.org/wiki/Functional_dependency) and [*Boyce–Codd normal form*](https://en.wikipedia.org/wiki/Boyce%E2%80%93Codd_normal_form).
- PostgreSQL docs, [*Constraints*](https://www.postgresql.org/docs/current/ddl-constraints.html): primary keys, foreign keys, and `UNIQUE NULLS NOT DISTINCT` (a unique key that allows one NULL), used by our split script.
- William Kent, *A Simple Guide to Five Normal Forms in Relational Database Theory*, Communications of the ACM, 1983: five pages, plain words, still the best short read on the topic.
- Philip Bernstein, *Synthesizing Third Normal Form Relations from Functional Dependencies*, ACM Transactions on Database Systems, 1976: the method of theory part 7.
- The paper of this phase: Edgar Codd, *A Relational Model of Data for Large Shared Data Banks* (1970). Its section on normal form is where the first normal form comes from.

## Practice

Everything runs in one **terminal** (the text window where you type commands), in the project folder: `cd ~/orbit`. No graphics card is needed. Steps 2 and 3 need the shop's database: `docker compose -f infra/docker-compose.yml ps` should show `orbit-postgres` as `healthy`. **Nothing in this practice changes the shop's tables**: the sheet and its parts are **temporary tables** (tables that PostgreSQL deletes by itself when the connection that made them closes), and every change is undone at once.

This is a **Scratch** iteration: you write the key lines yourself. Your task is in [`gym/014-keys-and-normal-forms/`](../../gym/014-keys-and-normal-forms/) (the folder of tasks to solve, explained in [`gym/README.md`](../../gym/README.md)), and the finished version is in [`src/scratch/db/normalize.py`](../../src/scratch/db/normalize.py) (`src/scratch/` is the project's library of ideas built by hand).

### 1. Fill the three gaps (5 min)

Open [`gym/014-keys-and-normal-forms/task.py`](../../gym/014-keys-and-normal-forms/task.py). Its top explains every word. Three places are marked `# YOUR CODE`:

1. **`holds(rows, lhs, rhs)`**: check a **functional dependency** (a rule "lhs decides rhs") on a list of rows. Each row is a **dictionary** (`{"seller_id": "6560211a", "seller_city": "sao paulo", ...}`). The loop already gives you `key` (the left-side value of a row) and `value` (its right-side value), and stores them in the dictionary `seen` at the end of each round. You write the two lines before that: the test that ends the function when a key comes back with another value.
2. **`closure(attributes, dependencies)`**: everything a set of columns decides. Inside the loop over the rules, add a rule's right side when its whole left side is already known (theory part 3). Three lines.
3. **`breaks_3nf(dep, columns, dependencies, prime)`**: one line, the test of theory part 6 for one rule: the left side is not a superkey, and the right side is not a prime column. `is_superkey()` and the set `prime` are ready to use; `third_nf_violations()` calls your function for every rule.

Then run the tests (**pytest** is the tool that runs tests and reports which ones fail):

```bash
uv run pytest gym/014-keys-and-normal-forms
```

Before you write anything, 5 of the 6 tests fail. The tests use five real rows of the shop: two items of order `040a4487`, two of the busiest seller `6560211a`, and one of a seller in "rio de janeiro" who is in the state SP. Read the message of a failing test: it says what your function returned and what was expected. When you see `6 passed`, compare your lines with [Answers: practice](#answers-practice).

### 2. Split the real shop (2 min)

```bash
uv run python sql/014-keys-and-normal-forms/split_sheet.py
```

[`split_sheet.py`](../../sql/014-keys-and-normal-forms/split_sheet.py) builds the sheet from the shop (five tables joined, 112,650 rows), runs the finished code on it, and then checks the result in the database. It took about 13 seconds on our server. What it printed, shortened:

```
The sheet: 112,650 rows x 13 columns
Repeats:
  seller_city is written 112,650 times for 3,095 sellers (36.4 times per seller on average)
  the busiest seller, 6560211a..., has its city on 2,033 rows
  509 sellers appear on exactly one row: delete it, and their city is gone
Rules with one column on the left that hold in the rows (2.2 s):
  order_id -> order_status
  ... (nine rules, as in theory part 2)
Keys of at most 2 columns that the rows allow (2.1 s): [('order_id', 'order_item_id')]
  customer_city -> customer_state does NOT hold: 162 names are in several states, e.g. 'santa maria' in ['DF', 'RJ', 'RN', 'RS']
  seller_city -> seller_state does NOT hold: 23 names are in several states, e.g. 'rio de janeiro' in ['RJ', 'RN', 'SP']
Break the second normal form (decided by a part of the key):
  order_id -> order_status, order_id -> order_purchase_timestamp, order_id -> customer_city, order_id -> customer_state
Break the third normal form (decided through a column that is not a key):
  product_id -> product_category_name, product_id -> product_category_name_english, ...
The tables of the third normal form (key in brackets):
  part_order_items   (order_id, order_item_id) product_id, seller_id, price   112,650 rows
  part_orders        (order_id) order_status, order_purchase_timestamp, customer_city, customer_state   98,666 rows
  part_products      (product_id) product_category_name   32,951 rows
  part_categories    (product_category_name) product_category_name_english   74 rows
  part_sellers       (seller_id) seller_city, seller_state   3,095 rows
Values stored: 1,464,450 in the sheet, 1,131,915 in the parts
Joined back in Python, the same rows: True (2.1 s)

In PostgreSQL (temporary tables, keys checked by the database):
  joined back: 112,650 rows; missing: 0; invented: 0
  size on disk, MB:        rows   index   total
    sheet                  26.2     6.7    32.9
    ...
    all the parts          30.7    14.7    45.4
  'the busiest seller moved': 2,033 rows to change in the sheet, 1 in part_sellers
  revenue by customer state and category (median of 7): sheet 42.8 ms, parts with three joins 103.6 ms
```

What to look at:

- **The rules were found, not typed in.** The code tried 156 rules and kept nine. Then it added "the key decides every column" (a rule with two columns on the left, which a search of one-column rules cannot find) and designed the five tables from these rules alone.
- **The database checks our work.** The script makes PostgreSQL build each part itself with `SELECT DISTINCT`, gives each part its key (`UNIQUE NULLS NOT DISTINCT`: a unique key that allows the one row with NULL as its category), joins the parts back and compares them with the sheet using `EXCEPT ALL` (the rows of one result that are not in the other, repeats counted): 0 and 0.
- **The costs of theory part 8.** We ran the script three times: the sizes were the same each time, and the report took 42.8 to 43.4 ms on the sheet and 103.6 to 107.0 ms on the parts (each a median of 7 runs).

### 3. The anomalies and the split, by hand in the database (2 min)

```bash
docker exec -i orbit-postgres psql -U orbit -d orbit < sql/014-keys-and-normal-forms/split_by_hand.sql
```

(`docker exec -i orbit-postgres` runs a program inside the database container and hands it the file; **psql** is PostgreSQL's tool for typing SQL; `-U orbit -d orbit` are the user and the database.) Open [`split_by_hand.sql`](../../sql/014-keys-and-normal-forms/split_by_hand.sql) next to the terminal: each step has a comment. It took about 3 seconds. What to look for:

- **Step 3a:** `UPDATE 2033`: one seller's move touches 2,033 rows of the sheet. **Step 3b:** after changing only the rows of 2018, the sheet shows `campinas | 1083` and `sao paulo | 950` for the same seller. Both are inside `BEGIN ... ROLLBACK` (a **transaction** whose changes are thrown away at the end).
- **Step 4:** the new seller is refused (`null value in column "order_id"`), and 509 sellers live on one row only.
- **Step 5:** the five tables, built by hand with **primary keys** and **foreign keys**. Two differences from the script: `part_categories` has 73 rows, because "no category" gets no row here (a primary key cannot be NULL); and the products without a category keep NULL, which a foreign key allows.
- **Step 6:** the same move is `UPDATE 1`, and all 2,033 items now show `campinas`; the new seller is `INSERT 0 1`. An item from a seller who does not exist is refused by the foreign key.
- **Step 7:** joined back with a `LEFT JOIN` for the category: `112650 | 0 | 0`. With a plain `JOIN`: 111,047 rows, because 1,603 items have a product with NULL as its category.

### 4. The tests (1 min)

```bash
uv run pytest tests/test_scratch_normalize.py
```

[`tests/test_scratch_normalize.py`](../../tests/test_scratch_normalize.py) checks the finished code. There is no well-known library that normalizes tables, so the reference is a database. On six rows, **SQLite** (the small database that comes inside Python) builds the parts with `SELECT DISTINCT` and joins them with `NATURAL JOIN` (a join on every column two tables share); it must agree with our Python, also on the wrong split that invents rows. On the real sheet, PostgreSQL must find 0 rows missing and 0 invented, and 2,033 rows against 1 for the seller's move. Other tests compare our functions with brute force (trying every rule and every set of columns by hand). On our server: `14 passed` in about 11 seconds, most of it the real sheet; without the database, that one test is skipped and the other 13 take 0.14 s.

### What you built

- The core of normalization, written by you: testing a functional dependency, the closure, and the third normal form's test: [`gym/014-keys-and-normal-forms/task.py`](../../gym/014-keys-and-normal-forms/task.py)
- The finished version in the library of ideas built by hand: finding rules and keys in rows, the 2NF and 3NF tests, the minimal cover, the 3NF synthesis, and the lossless check: [`src/scratch/db/normalize.py`](../../src/scratch/db/normalize.py)
- A script that splits the real shop and checks the split in PostgreSQL, and a SQL file with the three anomalies and the split by hand: [`sql/014-keys-and-normal-forms/`](../../sql/014-keys-and-normal-forms/)
- Tests against SQLite and PostgreSQL: [`tests/test_scratch_normalize.py`](../../tests/test_scratch_normalize.py)
- An answer for Maya: the sheet repeats each seller's city 36 times on average, a move must change 2,033 rows and a half-done change put one seller in two cities; split into five tables, a move is one row and a contradiction is impossible. A wide sheet is fine as a copy for reading, rebuilt from the tables, never edited by hand.

**For the assistant:** the shop's nine tables are already in third normal form (apart from `geolocation`, which has no key). Do not copy a fact of one table into another table of the shop; build wide tables for reports from the shop's tables, and rebuild them instead of editing them.

## Quiz after

These questions are about what you built and saw. Write your answer on the **Your answer** line under each question. Answer all 10 first, and only then check them in [Answers: quiz after](#answers-quiz-after) at the end of this page.

Reminder: a **functional dependency** X → A means that any two rows with the same X have the same A ("X decides A"); a **candidate key** is a smallest set of columns that decides every column; the **sheet** is our one wide table with one row per order item; **2NF** and **3NF** are the second and third normal forms.

**1.** What does the rule `seller_id → seller_city` say about the sheet?

- A. Every city has exactly one seller
- B. `seller_id` and `seller_city` are both keys of the sheet
- C. Sellers are sorted by city
- D. Any two rows with the same `seller_id` have the same `seller_city`

**Your answer:**

**2.** The code found that `customer_city → customer_state` does **not** hold. Why?

- A. Some customers have no city
- B. The code only tests rules with two columns on the left
- C. The city and the state come from different tables
- D. 162 city names exist in more than one state, such as Santa Maria in DF, RJ, RN and RS, so a name does not decide the state

**Your answer:**

**3.** The sheet's key is (`order_id`, `order_item_id`), and `order_id` alone decides `order_status`. Which normal form does that break?

- A. The second: a column outside the key depends on only part of the key, so an order's status is written again on every one of its items
- B. The first: the status is a list of values
- C. None: `order_status` depends on the key
- D. Only BCNF

**Your answer:**

**4.** Why does `seller_id → seller_city` break the third normal form of the sheet?

- A. Because `seller_city` is part of the key
- B. Because `seller_id` is not a key of the sheet (it does not decide the order or the price): the key decides the seller, and the seller decides the city
- C. Because one city has many sellers
- D. It does not: `seller_id` is a foreign key

**Your answer:**

**5.** "The busiest seller moved" changed 2,033 rows of the sheet and 1 row of `part_sellers`. Changing only the rows of 2018 left 1,083 rows "campinas" and 950 "sao paulo". What is this problem called?

- A. A deletion anomaly
- B. Fan-out
- C. A lost update between two transactions
- D. An update anomaly: one fact is stored on many rows, so a change must reach all of them, and a half-done change makes the data contradict itself

**Your answer:**

**6.** The database refused to add a new seller, who has sold nothing yet, to the sheet. Why?

- A. The seller's id was too long
- B. Every row of the sheet needs an order and an item number (its key cannot be NULL), so a seller without a sale has no row to live in: an insertion anomaly
- C. The sheet does not allow new rows
- D. Sellers must be added in the same transaction as their first order

**Your answer:**

**7.** The five parts take 45.4 MB, the sheet 32.9 MB. Why is the split bigger?

- A. PostgreSQL keeps a copy of the sheet next to the parts
- B. The parts have more columns than the sheet
- C. The facts no longer repeated are short (a city, a state), while the long ids that link the parts are stored twice, every one of the 247,436 rows carries bookkeeping, and five keys need five indexes
- D. Temporary tables are stored twice

**Your answer:**

**8.** "Revenue by customer state and category" took about 43 ms on the sheet and about 105 ms on the parts. What follows from it?

- A. Reading a wide table saves the joins, which is why reports often use a denormalized copy, rebuilt from the normalized tables
- B. The split is wrong and should be undone
- C. Joins always make a query three times slower
- D. The sheet has an index that the parts do not have

**Your answer:**

**9.** The parts, joined back, gave 112,650 rows: 0 missing, 0 invented. Why does this split lose nothing?

- A. Each join links a column that is the key of one side (`order_id` of `orders`, `seller_id` of `sellers`), so each item finds exactly one partner
- B. The database sorts the rows before joining
- C. Every part has the same number of rows
- D. Any split joins back without loss

**Your answer:**

**10.** Joined back with a plain `JOIN` to `part_categories`, the sheet had 111,047 rows instead of 112,650. Where are the other 1,603?

- A. They are items of canceled orders
- B. They are repeats that the join removed
- C. They are items whose product has NULL as its category, and NULL never equals anything; a `LEFT JOIN` keeps them
- D. They are items of categories without an English name

**Your answer:**

**Done?** Check yourself in [Answers: quiz after](#answers-quiz-after).

## Interview questions

After this iteration you can answer these. Pick two, say your answer out loud in under 2 minutes, then compare with the [model answers](#answers-interview-questions) at the end of this page.

A few words appear in almost every question:

- **Normal forms:** levels of tidiness of a table design. First (1NF): one value per cell. Second (2NF): no column depends on only part of the key. Third (3NF): no column depends on something that is not a key.
- **Functional dependency:** a rule "X decides A": two rows with the same X always have the same A.
- **Denormalization:** keeping copies of facts on purpose, usually to make reading faster.

### Data engineering

**1. Explain the first three normal forms. When would you break them on purpose?**

*Think of one example of each problem from the sheet, of "the key, the whole key and nothing but the key", and of reports that read much and change little.*

**2. What are update, insertion and deletion anomalies? Give an example of each.**

*Think of the seller who moved, the seller with no sale yet, and the seller who appears on one row only.*

**3. What is the difference between a superkey, a candidate key, a primary key and a foreign key? Natural or surrogate key: which do you choose?**

*Think of (order_id, order_item_id, price) against (order_id, order_item_id), and of a key that can change in the real world.*

**4. How do you find the functional dependencies and the keys of a table you do not know?**

*Think of counting different values, of what the data can prove and what it cannot, and of the closure of a set of columns.*

**5. How do you split a table without losing information? What can go wrong?**

*Think of joining on a key of one side, of the wrong split at seller_city, and of NULL in a link column.*

**6. Is a normalized database always smaller and faster?**

*Think of what we measured: 32.9 MB against 45.4 MB, 43 ms against 105 ms, and 2,033 rows against 1.*

### From the question banks

The folder [questions/](../../questions/) holds three lists of interview questions, with an estimate of how often each one is asked: **AI** (AI engineering), **DE** (data engineering) and **ML** (machine learning engineering). The number is the question's number in its list. This iteration prepares you for the question below. Ask yourself it. The last column says where on this page the answer is.

| Bank | Question | Where the answer is |
|---|---|---|
| DE 50 | Explain the first, second and third normal forms. When do you denormalize? | [Interview questions 1 and 6](#answers-interview-questions), [Theory, parts 4 to 6 and 9](#4-first-normal-form-one-value-in-each-cell), [Practice, steps 2 and 3](#2-split-the-real-shop-2-min) |

## Finish

1. Add a row for this iteration to the [progress table](../README.md#progress), with your two quiz scores and the date, for example:

```
| 014 | [Keys and normal forms](phase-01-sql-basics/014-keys-and-normal-forms.md) | Scratch | 6/10 | 9/10 | 2027-01-08 |
```

2. Add what you measured to the [scoreboard](../../docs/scoreboard.md), with your own numbers from step 2 of the practice (put the next free number in the first column). A row there always says what it was compared with; here, the five tables of the third normal form against the one wide sheet:

```
| N | 014 · Keys and normal forms | The shop's order items split into 3NF by scratch.db.normalize (5 tables, joined back: 0 rows missing, 0 invented), PostgreSQL 19.0 | 45.4 MB; "a seller moved": 1 row; report: 105 ms (median of 7) | one wide sheet: 32.9 MB; 2,033 rows; 43 ms | `uv run python sql/014-keys-and-normal-forms/split_sheet.py` |
```

3. Update the counts in the README (how many iterations you have finished, how ready you are for each interview, how far the next milestone is):

```bash
uv run python scripts/build_roadmap.py
```

4. Save a snapshot of your work in git (the project's history) and upload it. Your filled-in `task.py` goes in too: it is your solution.

```bash
git status
git add -A
git commit -m "Iteration 014: keys and normal forms"
git push
```

## Answers

Open each part only after you have answered its questions.

### Answers: quiz before

**1. A.** Taught in 'Joins and their traps', theory part 4. For one key value, a join gives L(k) × R(k) rows: the number of rows with that key on the left times the number on the right. 3 items × 2 payments = 6 rows, every item next to every payment. This iteration avoids such joins: each part is joined on a column that is the key of one side, where R(k) is always 1.
*Why not the others:* B: 3 + 2 adds the rows; a join multiplies them. C: that would be one row per item, true only if each order had one payment. D: one row per payment, true only if each order had one item.

**2. C.** Taught in 'Joins and their traps', theory part 5. The grain says what one row stands for: `orders` one order, `order_items` one item, `order_payments` one payment. This iteration's sheet has the grain "one order item", and that is why order facts repeat in it: an order's status belongs to the grain "one order".
*Why not the others:* A: size is about disk, not meaning. B: two tables with the same columns can have different grains. D: sorting does not change what a row means.

**3. A.** Taught in 'Meet the data: load the shop into Postgres', practice step 3. PostgreSQL answered `update or delete on table "customers" violates foreign key constraint "orders_customer_id_fkey"`. A foreign key promises that a link never points to nothing, from both sides: no new order of an unknown customer, and no deleting a customer who still has orders. This iteration's split tables are held together by such keys.
*Why not the others:* B: that is exactly the broken link the key prevents. C: that happens only with `ON DELETE CASCADE`, which our tables do not have. D: that happens only with `ON DELETE SET NULL`, and `customer_id` is `NOT NULL` anyway.

**4. B.** Taught in 'NULL: the value that is not there', theory part 3. `GROUP BY` puts all NULLs into one group, against the rule that NULL never equals NULL: all 610 products without a category form one group. Our Python code treats `None` the same way, which is why the categories part has 74 rows: 73 categories and one for "no category".
*Why not the others:* A: that would follow the comparison rule, but GROUP BY does not. C: `WHERE` and `JOIN` drop NULLs; `GROUP BY` keeps them. D: grouping by a column with NULLs is normal SQL.

**5. C.** Taught in 'NULL: the value that is not there', theory part 2. `IS DISTINCT FROM` answers only true or false and treats NULL as an ordinary value: two NULLs are not distinct, so the answer is false. This iteration uses its opposite, `IS NOT DISTINCT FROM`, to join the category part back, where both sides can be NULL.
*Why not the others:* A: that would mean two NULLs differ, which is what this test refuses to say. B: unknown is what `NULL <> NULL` gives; avoiding it is the point of IS DISTINCT FROM. D: it is valid SQL, made exactly for NULLs.

**6. D.** Taught in 'Joins and their traps', theory part 3. In a self-join, each row of the first copy meets each matching row of the second, itself included, and every pair appears in both orders. `c1.customer_id < c2.customer_id` keeps one order of each pair and drops the row paired with itself: 3,939 pairs instead of 107,319 rows.
*Why not the others:* A: it changes the result a lot. B: ids are random codes, so `<` says nothing about who ordered first. C: sorting needs `ORDER BY`; `<` in the join condition filters.

**7. C.** Taught in 'SELECT and the order of execution', theory parts 4, 5 and 7. `GROUP BY seller_id` makes one group per seller, and `HAVING` filters groups after they are counted. That is how you check that a column could be a key: if this query returns no row, no value repeats. This iteration's code does the same check by counting.
*Why not the others:* A: `WHERE` runs before the groups exist, so it cannot use `count(*)`: an error. B: without `GROUP BY` there is one group, and `ORDER BY` only sorts. D: this compares the id itself with 1, which means nothing.

**8. B.** Taught in 'Joins and their traps', theory part 7. EXCEPT keeps the rows of the first result that are not in the second, so customers EXCEPT sellers (3,585) and sellers EXCEPT customers (77) differ. This iteration uses `EXCEPT ALL` both ways to prove that the joined parts equal the sheet: 0 rows each way.
*Why not the others:* A: that is INTERSECT (534). C: that is UNION ALL. D: EXCEPT is not symmetric; the order matters.

**9. D.** Taught in 'A client that survives errors', theory part 3. After each failure the client waits longer, for example doubling each time, and adds randomness (jitter) so that many clients do not retry at the same moment and knock a recovering server down again.
*Why not the others:* A: that is a hedged request, another idea. B: giving up at once wastes failures that would have passed. C: the request is the same; only the waiting changes.

**10. D.** Taught in 'Serve the model as an API', theory part 6. Throughput is how much the server finishes per second over everyone together, such as 15.7 tokens per second for ten users. Latency is how long one request waits. This iteration meets the same trade-off in a database: the split tables are safer to write, the wide sheet is faster to read.
*Why not the others:* A: that is the time to the first token, a latency. B: that is the maximum latency. C: logged-in users are not work done.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress).

Now go back up and read the [theory](#theory).

### Answers: quiz after

**1. D.** A functional dependency X → A means: rows with the same X have the same A. Each seller has one city. It says nothing about the other direction: many sellers can share a city (2,033 rows of the busiest seller say "sao paulo", and so do many other sellers).
*Why not the others:* A: that would be `seller_city → seller_id`, which is false. B: neither column alone decides the order or the price, so neither is a key of the sheet. C: rules are about values, not about sorting.

**2. D.** `conflicts()` listed 162 customer city names with more than one state; Santa Maria is in four. One counterexample is enough to break a rule. So a "cities" table with the state in it cannot be keyed by the city's name alone.
*Why not the others:* A: the customer's city is never empty in the shop. B: the code tested every rule with one column on the left, and this is one. C: both come from `customers`; where columns come from does not decide a rule.

**3. A.** A partial dependency: `order_id` is part of the key (`order_id`, `order_item_id`) and decides a column outside the key. Theory part 5. The fix moves the order's columns into `orders`, keyed by `order_id`.
*Why not the others:* B: each cell holds one status, so 1NF holds. C: it depends on the key, but on only part of it, which is exactly what 2NF forbids. D: 3NF already fails, and 2NF before it; BCNF is stricter still.

**4. B.** A rule X → A breaks 3NF when X is not a superkey and A is not a prime column. `seller_id` does not decide the order or the price, so it is not a superkey; `seller_city` is in no key. The city depends on the key only through the seller: a transitive dependency.
*Why not the others:* A: the city is not part of any key. C: many sellers in one city is allowed and is not the reason. D: being a foreign key in another table does not make `seller_id` a key of the sheet.

**5. D.** An update anomaly. The seller's city is stored on 2,033 rows, so one real change is 2,033 changes, and a partial one leaves the sheet saying two things at once. In `part_sellers` the city is stored once: `UPDATE 1`, and every item reads the new city.
*Why not the others:* A: a deletion anomaly loses a fact when a row is deleted. B: fan-out is rows repeated by a join. C: a lost update is two transactions overwriting each other ('Transactions and isolation'); here one person changed only part of the rows.

**6. B.** The sheet's key is (`order_id`, `order_item_id`), and a key cannot be NULL. A fact about a seller can only be stored together with a sale. In `part_sellers` the same insert worked: `INSERT 0 1`.
*Why not the others:* A: ids are text of any length. C: the sheet accepts new rows that have a key. D: no rule ties them; that would be a workaround for the anomaly, not its cause.

**7. C.** The parts store 23% fewer values (1,131,915 against 1,464,450) but more bytes. The removed copies are short; the added ones are 32-character ids stored twice, 134,786 more rows each with bookkeeping, and five key indexes (14.7 MB against 6.7 MB). Normalization buys correctness, not always space.
*Why not the others:* A: the sheet is a separate table, measured on its own. B: the parts have 17 columns in total, but each table is narrower; the column count alone does not explain bytes. D: a temporary table is stored once, like any table.

**8. A.** The report on the sheet needs no join, on the parts three. That is the trade of denormalization: faster, simpler reads, paid with copies that must be kept right. The safe way is to keep the normalized tables as the source of truth and rebuild the wide copy from them.
*Why not the others:* B: the split is right (lossless, one row per fact); slower reads are its known price. C: the ratio depends on the query, the sizes and the indexes; here it was about 2.4 times. D: both had the index of their key, and the report used none.

**9. A.** A split is lossless when the parts are joined on columns that are a key of one side: each row then finds exactly one partner, so nothing repeats (no fan-out) and nothing is dropped (every id exists in its part). Our five parts were built so: one table per left side, keyed by it.
*Why not the others:* B: the order of rows does not change a join's result. C: the parts have 112,650, 98,666, 32,951, 74 and 3,095 rows. D: the split at `seller_city` invented rows: 9 rows from 3 items in the tests.

**10. C.** 1,603 items belong to products without a category. A plain join compares with `=`, and NULL = NULL is unknown, so those rows find no partner and disappear. A `LEFT JOIN` keeps them with NULL as the English name, which is what the sheet has.
*Why not the others:* A: canceled orders still have products with categories. B: a join does not remove repeats. D: the 2 categories without an English name do have a row in `part_categories` (with NULL as the English name), so their items join.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress) next to your quiz-before score.

Next: the [interview questions](#interview-questions).

### Answers: interview questions

Read these only after you have answered out loud. The words in **bold** are the proper technical terms: use them in a real interview. The plain explanation next to each one is for you, so you understand what you are saying.

#### 1. Explain the first three normal forms. When would you break them on purpose?

- **1NF:** every cell holds one **atomic** value (no lists, no repeating groups like `product1, product2`), and rows are identified by a key. Fix: one row per element.
- **2NF:** 1NF, and no **non-prime** column (one outside every candidate key) depends on **part** of a composite key. Example: in a table of order items keyed by (`order_id`, `order_item_id`), `order_status` depends on `order_id` alone. Fix: move it to `orders`.
- **3NF:** 2NF, and no non-prime column depends on another non-prime column (**transitive dependency**). Example: `seller_id → seller_city` in the same table. Fix: a `sellers` table. Kent's summary: every column depends on "the key, the whole key, and nothing but the key". Precise test (Zaniolo): for every non-trivial dependency X → A, X is a **superkey** or A is **prime**. **BCNF** drops the "or A is prime".
- **Why:** each fact in one place, so no **update, insertion or deletion anomalies**. On our data: a seller's move is 1 row instead of 2,033, and a seller cannot be in two cities.
- **When to break them (denormalize):** in **OLAP** (reporting, analytics, warehouses): star schemas and wide tables avoid joins; read-heavy caches and **materialized views**; search indexes and documents for an API; and pre-computed counters (a product's review count). On our data the wide sheet answered a report in 43 ms against 105 ms.
- **How to do it safely:** the normalized tables stay the source of truth; the copy is built from them by a job or a materialized view, rebuilt rather than edited, and tested (the dependency still holds). And know the difference from a **snapshot**: the price on an order item is that day's price, a fact of its own, not redundancy.

#### 2. What are update, insertion and deletion anomalies? Give an example of each.

- **Update anomaly:** a fact stored on many rows must be changed on all of them; a partial change leaves contradictions. Our sheet: the busiest seller's city on 2,033 rows; changing only 2018's rows left 1,083 "campinas" and 950 "sao paulo".
- **Insertion anomaly:** a fact cannot be stored without an unrelated fact. A new seller without a sale has no row, because the key (`order_id`, `order_item_id`) cannot be NULL.
- **Deletion anomaly:** deleting one fact loses another. 509 sellers appear on one row only; deleting that sale deletes the only record of the seller's city.
- All three disappear in 3NF, because each fact (the seller's city) lives in the table of the thing it describes (`sellers`), keyed by that thing.

#### 3. What is the difference between a superkey, a candidate key, a primary key and a foreign key? Natural or surrogate key: which do you choose?

- **Superkey:** any set of columns that determines all columns (`order_id, order_item_id, price`).
- **Candidate key:** a minimal superkey: no column can be removed (`order_id, order_item_id`). A table can have several (a country's code and its name).
- **Primary key:** the candidate key chosen to identify rows, enforced by the database: unique, not NULL, with an index. The other candidate keys should get a `UNIQUE` constraint.
- **Foreign key:** columns whose values must exist as a key of another table; it keeps the split tables consistent (**referential integrity**).
- **Natural key** (exists in the business: a country code, an ISBN, an email) against **surrogate key** (a generated number or code with no meaning of its own, such as a UUID or Olist's 32-character ids). Natural keys carry meaning and avoid a lookup, but can change, be reused, or be missing. Surrogate keys are stable and narrow, good for joins and for history in warehouses. Common practice: a surrogate primary key, plus a `UNIQUE` constraint on the natural key, so duplicates are still refused.

#### 4. How do you find the functional dependencies and the keys of a table you do not know?

- **Ask the business first:** a dependency is a promise ("one address per seller"), not a statistic. Data can **refute** a dependency, never prove it.
- **Then test candidates on the data:** X → A holds exactly when `count(DISTINCT X) = count(DISTINCT (X, A))`. In SQL: `SELECT X FROM t GROUP BY X HAVING count(DISTINCT A) > 1` lists the violations (but `count(DISTINCT)` skips NULLs, so check them separately). Our code tested all 156 one-column rules on 112,650 rows in about 2 seconds; tools such as the TANE algorithm search larger left sides efficiently.
- **Keys:** a column set is a key candidate if `count(DISTINCT cols) = count(*)` and no smaller subset has this property. From known dependencies, compute the **closure**: a set is a superkey if its closure is all columns. Columns that appear on no right side must be in every key.
- **Watch for accidents:** with few rows, many dependencies hold by chance; with dirty data, real ones fail (our "rio de janeiro" sellers in SP and RN). Decide, then enforce with constraints.

#### 5. How do you split a table without losing information? What can go wrong?

- **Lossless-join decomposition:** splitting R into R1 and R2 is lossless if the shared columns are a key of R1 or of R2 (formally: R1 ∩ R2 → R1 or R1 ∩ R2 → R2). Then each row finds exactly one partner when joining back.
- **3NF synthesis** (Bernstein): minimal cover; one table per left side; add a table with a candidate key if none holds one. It is always lossless and **dependency-preserving** (every rule can be checked inside one table). BCNF decomposition is lossless too, but can lose dependency preservation.
- **Verify:** join the parts back and compare both ways with `EXCEPT ALL`, and compare row counts. On our sheet: 112,650 rows, 0 missing, 0 invented.
- **What goes wrong:** splitting on a non-key column (our split at `seller_city` turned 3 items into 9 rows: **spurious tuples**); NULLs in link columns (a plain join lost 1,603 items; use `LEFT JOIN`, or `IS NOT DISTINCT FROM` only on that column, because it prevents a hash join); and forgetting the key table, so nothing links the parts.

#### 6. Is a normalized database always smaller and faster?

- **Not always smaller.** Removing repeats saves space when the repeated facts are wide; but the linking keys are stored twice, each row has overhead (about 24 bytes in PostgreSQL), and each table needs its key index. Our sheet: 32.9 MB; the five 3NF tables: 45.4 MB, because the removed facts were short (cities, states) and the ids long.
- **Faster to write, slower to read.** Writes touch one row (1 against 2,033 for a seller's move) and need no checks for contradictions. Reads need joins: our report took about 105 ms on the parts against 43 ms on the sheet.
- **So:** normalize where data is written (OLTP), because correctness comes first there; denormalize copies where data is read in bulk (OLAP), built from the normalized source. Indexes and materialized views narrow the read gap without giving up the source of truth.

### Answers: practice

The three gaps of `gym/014-keys-and-normal-forms/task.py`. Your lines may look different and still be right: the tests decide.

**Gap 1**, in `holds()`, inside the loop over the rows, right before the given line `seen[key] = value`:

```python
        if key in seen and seen[key] != value:
            return False  # the same left side came with two different right sides
```

The first time a left-side value appears, the given line remembers it with its right side. When it appears again, its right side must be the same. One difference is enough to break the rule, so the function stops at once. (`if seen.setdefault(key, value) != value: return False` does the same: `setdefault` stores the value only if the key is new, and gives back what is stored.)

**Gap 2**, in `closure()`, inside the loop over the rules (remove the `pass`):

```python
            if set(dep.lhs) <= result and dep.rhs not in result:
                result.add(dep.rhs)  # we know the whole left side, so we know the right side
                changed = True  # something new came in: go over the rules once more
```

`set(dep.lhs) <= result` reads "every column of the left side is already in the result". The `while changed` loop around it repeats the pass, because the rules can come in any order: if `product_category_name → product_category_name_english` is checked before `product_id → product_category_name`, the first pass adds the category too late for the English name, and the second pass picks it up.

**Gap 3**, in `breaks_3nf()`, instead of `return False`:

```python
    return not is_superkey(dep.lhs, columns, dependencies) and dep.rhs not in prime
```

A rule is fine when its left side decides the whole row (a superkey), or when its right side is part of a key. Otherwise the right side depends on something that is not a key, and it repeats. The same condition is in the finished version, [`src/scratch/db/normalize.py`](../../src/scratch/db/normalize.py), function `third_nf_violations()`.

---

<!-- nav:start -->
**Previous:** [013 · NULL: the value that is not there](013-null-the-value-that-is-not-there.md) · **Next:** [015 · Transactions and isolation](015-transactions-and-isolation.md) · [Phase 01: The shop's database](README.md) · [Roadmap](../../ROADMAP.md)

**Next milestone:** *Your first model predicts which orders will arrive late.* (The first model, end to end, in 8 iterations)
<!-- nav:end -->
