# 019 · Review: SQL basics

`DE` · `Review` · [Phase 01: The shop's database](README.md) · 30 minutes

**Goal:** check what stayed from the whole phase, with two quizzes that cover all nine pages; then sit your first mock round, three SQL questions about the real shop in fifteen minutes, said out loud as in a real interview; and prepare your answer to "Why do you want to work here?", the question that follows "tell me about yourself" in most interviews.

**You will learn:** how the ideas of this phase fit into one checklist that you run before you call any SQL answer done; three patterns behind most SQL interview questions (add up at the right grain before joining, find what is missing with a full list and `NOT EXISTS`, and the top N of every group without window functions); how to **think out loud**, ask **clarifying questions** and name **edge cases** in a live round; how to score yourself after a **mock round**; and how to build a short, true answer to "Why do you want to work here?".

**Words you need first:**

- **SQL:** the language for asking a database questions. Our database is **PostgreSQL** ("Postgres"), with the shop's nine tables loaded in 'Meet the data: load the shop into Postgres'.
- **Grain:** what one row of a table or a result stands for: one order, one item, one payment ('Joins and their traps').
- **Fan-out:** a row that meets several partners in a join appears once for each of them, so sums over the result grow ('Joins and their traps').
- **NULL:** the database's mark for "no value here"; any comparison with it gives "unknown" ('NULL: the value that is not there').
- **CTE:** a named step of a query, `WITH name AS (...)`, which later steps read like a table ('CTEs, subqueries and views').
- **Mock round:** a practice interview, timed like a real one.

> **From Maya, head of data:** Next month we interview candidates for a second data engineer, and I want you on the panel. Before you judge anyone, go through our SQL round yourself: three questions about our own shop in fifteen minutes, out loud, the way we will ask them. And every candidate will be asked why they want to work at Orbit, so prepare your own answer to that too. I want to hear one that would not fit any other company.

## How to use this page

Everything for this iteration is on this one page. Work from top to bottom, and do not look at the answers before you have answered. This page takes about 35 minutes instead of 30: a mock round only teaches something at the pace of a real interview, about five minutes per question, so the practice takes fifteen.

| Step | What you do | Time |
|---|---|---|
| [Quiz before](#quiz-before) | Answer 10 review questions about the whole phase, then check them | 5 min |
| [Theory](#theory) | Read the phase as one checklist, three patterns, and how a live round works | 5 min |
| [Practice](#practice) | The mock round: three SQL questions in fifteen minutes, out loud | 15 min |
| [Quiz after](#quiz-after) | Answer 10 harder questions about the whole phase, then check them | 5 min |
| [Interview questions](#interview-questions) | Write and say your answer to "Why do you want to work here?", then compare | 5 min |
| [Finish](#finish) | Score your mock round, write down your quiz scores, save your work | 3 min |
| [Answers](#answers) | All the answers, at the end of the page | |

## Quiz before

This is the review that ends the phase, so both quizzes cover all of it. These ten questions come back to every page of the phase, one or two per page, and none of them repeats a question those pages asked. Write your answer on the **Your answer** line under each question, or run `uv run python scripts/quiz.py 019` to answer by clicking. Answer all 10 first, and only then check them in [Answers: quiz before](#answers-quiz-before) at the end of this page. Each question says in which iteration it was taught.

A few words used below: a **table** holds rows (records, such as one order) and columns (kinds of values, such as the order's status). A **primary key** is the column whose value names exactly one row; a **foreign key** is a column whose values must exist as the key of another table. **NULL** is the database's mark for "no value here". A **CTE** is a named step of a query, `WITH name AS (...)`.

**1.** *(review: 'Meet the data: load the shop into Postgres')* The download code prints the **SHA-256** fingerprint of the ZIP file it fetched (the packed file that holds the nine CSV files): `967e41e0...`. What is that fingerprint for?

- A. It is the password that unpacks the ZIP file
- B. It makes the download faster, because the file is checked in pieces
- C. It encrypts the data, so that nobody else can read it on our disk
- D. It is computed from every byte of the file, so a different fingerprint on a later download means the file on the website has changed, even by one byte

**Your answer:**

**2.** *(review: 'SELECT and the order of execution')* `SELECT DISTINCT customer_state FROM customers ORDER BY customer_city;` fails with `for SELECT DISTINCT, ORDER BY expressions must appear in select list`. Why?

- A. A text column such as `customer_city` cannot be sorted
- B. DISTINCT runs before ORDER BY: after it, one row of the answer stands for a state with hundreds of cities, so there is no single city to sort that row by
- C. ORDER BY must always name the first column of the table
- D. DISTINCT and ORDER BY may never be used in the same query

**Your answer:**

**3.** *(review: 'Joins and their traps')* Maya has yesterday's order ids from two systems, the shop's app and the warehouse, as two tables. In one result she wants the ids that only the app has and the ids that only the warehouse has. Which join fits?

- A. An INNER JOIN on the order id, because it keeps the pairs that match
- B. A CROSS JOIN, which puts every id of the app next to every id of the warehouse
- C. A FULL JOIN on the order id, keeping the rows where one side is NULL: those rows are exactly the differences
- D. A self-join of the app's table with itself

**Your answer:**

**4.** *(review: 'Joins and their traps')* Maya wants one row for every state and every month of 2017, with 0 where a state had no orders that month, so that an empty month shows as 0 instead of being missing. How do you build the grid of all state-month pairs?

- A. A CROSS JOIN of the list of states with the list of months (27 × 12 = 324 rows), then a LEFT JOIN of the counted orders onto it
- B. An INNER JOIN of `orders` with `customers`, grouped by state and month
- C. A UNION of the list of states and the list of months
- D. A FULL JOIN of `orders` with itself

**Your answer:**

**5.** *(review: 'NULL: the value that is not there')* An item costs 150.00, and its product has no category (NULL). Is its row kept by `WHERE i.price > 100 OR p.product_category_name = 'pc_gamer'`?

- A. No: a comparison with NULL makes the whole condition unknown, and WHERE drops unknown rows
- B. No: PostgreSQL refuses the query, because the column can hold NULL
- C. Only if the condition is written with `IS NULL` instead
- D. Yes: the first part is true and the second is unknown, and "true OR unknown" is true, so WHERE keeps the row

**Your answer:**

**6.** *(review: 'Keys and normal forms')* `order_items.price` writes the same amount again on many items of one product. A colleague wants to drop the column and keep one current price per product in `products`, "to reach the third normal form" (the level of tidiness at which every fact is stored once). What is wrong with the idea?

- A. Nothing: every repeated value breaks the third normal form
- B. The item's price is the price at the moment of that sale, a different fact from the product's price today: a snapshot that belongs in the row that recorded the sale, not a repeat to remove
- C. Prices may never move between tables, because their type is `numeric`
- D. It would make the table smaller, and smaller tables break the second normal form

**Your answer:**

**7.** *(review: 'Transactions and isolation')* Every night a job copies the nine shop tables into another system while customers keep buying. The copies must fit together: no item whose order is missing because it was bought between the copy of `orders` and the copy of `order_items`. Which **isolation level** (how strongly a transaction is kept apart from others that run at the same time) fits the copy?

- A. REPEATABLE READ: the whole transaction reads from one snapshot, so all nine tables are read as they were at the same moment
- B. READ UNCOMMITTED, because it reads fastest
- C. READ COMMITTED, the default: every command gets a fresh snapshot, so every table is as new as possible
- D. No transaction: copy each table on its own, in autocommit

**Your answer:**

**8.** *(review: 'Indexes and query plans')* `orders.customer_id` is a foreign key to `customers`. Yet `EXPLAIN` (the command that shows how the database will run a query) for "all orders of one customer" shows a Seq Scan, a read of the whole `orders` table. Why?

- A. A foreign key makes every read of its column slow
- B. The statistics are old, and `ANALYZE` would fix it
- C. PostgreSQL builds an index for every primary key on its own, but not for foreign keys: `orders.customer_id` has no index
- D. The planner never uses an index on a text column

**Your answer:**

**9.** *(review: 'CTEs, subqueries and views')* `REFRESH MATERIALIZED VIEW CONCURRENTLY department_sales` lets people go on reading the old rows while the new ones are computed. What does it need that a plain refresh does not?

- A. A second database to compute the new rows in
- B. A recursive CTE inside the view
- C. That nobody reads the view during the refresh
- D. A unique index on the materialized view (a saved query whose result is stored), so that it can match the old rows with the new ones

**Your answer:**

**10.** *(review: 'Drill: count things with Python')* To count requests per address and path, a script writes `counts[[ip, path]] += 1` and stops with `TypeError: unhashable type: 'list'`. What is the fix?

- A. Sort the list first, then use it as the key
- B. Use a tuple, `(ip, path)`: a dictionary key must never change, a list can change and so has no fixed hash, and a tuple cannot change
- C. Use a `defaultdict` (a dictionary that creates missing keys) instead of a plain dictionary
- D. Glue the two into one text with a comma: there is no other way

**Your answer:**

**Done?** Check yourself in [Answers: quiz before](#answers-quiz-before), then come back and read the theory.

## Theory

The first three parts put the whole phase into one checklist and three patterns, with the numbers we measured. The last five are new: how a live SQL round works, the questions to ask before writing, the cases to test after, how to run a mock round, and how to answer "Why do you want to work here?". Every word is explained the first time it appears.

### 1. The phase in one table

Nine pages, one database. What each one taught, and the number that proves it:

| Iteration | The idea in one line | A number we measured |
|---|---|---|
| 'Meet the data: load the shop into Postgres' | A database checks every value against rules you give it once (types, primary keys, foreign keys); the loader works in one **transaction** (all or nothing), so it is safe to run twice | 1,550,922 rows in 9.3 s; 96,096 people behind 99,441 customer ids |
| 'SELECT and the order of execution' | A query runs FROM, WHERE, GROUP BY, HAVING, SELECT, DISTINCT, ORDER BY, LIMIT, and each part sees only what the parts before it made | `count(*)` 99,441, `count(delivery date)` 96,476, `count(DISTINCT person)` 96,096 |
| 'Joins and their traps' | A join repeats a row once per partner (**fan-out**); a number may only be added up at its own **grain** | the payments, 16,008,872.12, became 20,308,134.71 after a join with the items |
| 'NULL: the value that is not there' | A comparison with NULL is unknown and WHERE drops it; `NOT IN` with a NULL in its list keeps nothing | unsold categories: 5 by `NOT EXISTS`, 0 by `NOT IN` |
| 'Keys and normal forms' | Store each fact once; split a table at a column that decides the others | a seller's move: 2,033 rows to change in one big sheet, 1 in the split tables |
| 'Transactions and isolation' | Many users at once: isolation levels, locks, and one atomic `UPDATE` instead of read-then-write | 400 sales at once: read-then-write lost 278 to 297 of them, the atomic `UPDATE` none |
| 'Indexes and query plans' | `EXPLAIN ANALYZE` shows how a query ran; a B-tree index finds a value in 3 pages, but only for selective filters on the column as stored | 8,647 pages and 31.3 ms became 14 pages and 0.034 ms |
| 'CTEs, subqueries and views' | Named steps, recursive walks, views and materialized views; a correlated subquery runs once per outer row | 20.3 s correlated against 21.4 ms with `GROUP BY`; a view read in 332 ms, a materialized view in 0.29 ms |
| 'Drill: count things with Python' | A dictionary counts in one pass, a heap keeps the top k; say the cost in big O with named sizes | the top ten of 155,155 counts: 189 ms by sorting, 9.7 ms with a heap |

### 2. One checklist before you say "done"

Every trap of this phase hides a wrong number that looks right. An interviewer who has seen a hundred candidates knows these traps, and watches whether you check for them. Run this list over every answer, in your head or out loud:

1. **Grain.** What does one row of each table stand for, and one row of my answer? A number is added up only at its own grain. Payments belong to orders; joined with items, they added up to 20.3 million instead of 16.0 million.
2. **Keys.** Is the join key unique on the side I think of as "one"? `order_payments` repeats an `order_id` up to 29 times, `order_reviews` up to 3 times.
3. **Lost rows.** Does an INNER JOIN drop rows that have no partner? 775 orders have no items, and an inner join with `order_items` drops them and their 162,591.95 reais of payments. Did a condition on the right table in WHERE turn a LEFT JOIN into an inner one (57,328 rows instead of 99,693)?
4. **NULL.** Which columns can be empty? `=` and `<>` skip the NULLs (610 products have no category), `NOT IN` against a list with a NULL keeps nothing, and `ORDER BY ... DESC` puts NULLs first.
5. **Who is counted.** In this shop `customer_id` is new for every order; a person is `customer_unique_id`.
6. **Order.** Every LIMIT comes with an ORDER BY that ends with a unique **tie-breaker** (a column that is different in every row), or "the top ten" changes from day to day.
7. **Arithmetic.** A whole number divided by a whole number cuts off the decimals (0 instead of 97.02 percent); `NULLIF(x, 0)` turns a division by zero into NULL instead of an error.
8. **Reconcile.** Compare a total of your answer with a number you trust: the item prices add up to 13,591,643.70, the payments to 16,008,872.12, the orders to 99,441. If yours differs, you must be able to say exactly why.

### 3. Three patterns behind most SQL questions

Most questions of a SQL round are one of a few shapes in different clothes. Three of them use everything this phase taught.

**Pattern 1: add up first, then join.** When a question needs numbers from several "many" tables (payments, items and reviews of the same orders), bring each one to the grain of the join first, one row per order, and only then join. On both sides the key is then unique, so nothing can repeat. Use a LEFT JOIN from the table that holds every order, so that an order without a payment or without a review stays, and decide on purpose what a missing value means: an order with no items has 0 items (`COALESCE(sum(...), 0)`, which gives the first value that is not NULL), but an order with no review has no score, and `avg` must skip it. Then reconcile.

**Pattern 2: find what is missing with a full list and `NOT EXISTS`.** "Customers who never ordered", "categories that sold nothing", "days without a delivery" are all an **anti-join**: the rows of one list that have no partner in another. Write it with `NOT EXISTS` (or `LEFT JOIN ... IS NULL`), never with `NOT IN (SELECT ...)` against a column that can hold NULL. And when the things you look for are days or months, the list must come from somewhere: **a list made from the data has no row for a day on which nothing happened**, so the empty days, which are exactly the answer, cannot appear in it. Build the full list instead. In PostgreSQL, **`generate_series(start, stop, step)`** makes one row per value:

```sql
SELECT d::date AS day
FROM generate_series(timestamp '2017-01-01', timestamp '2017-01-03', interval '1 day') AS g(d);
-- 2017-01-01, 2017-01-02, 2017-01-03
```

Read it as "every day from the first of January to the third, one day apart". `AS g(d)` names the result and its column, and `::date` turns each value into a date. (We give the ends as `timestamp`, not as `date`: with two dates PostgreSQL picks the type *timestamp with time zone*, we checked, and then the time zone setting could move a day.) A table with one row per day, kept in a warehouse for exactly this use, is called a **calendar table** or date dimension.

**Pattern 3: the top N of every group, without window functions.** "The three best categories in every state", "the two highest salaries in every department". A later iteration, 'Window functions: ranking', does this in one pass; interviewers often forbid window functions to see whether you can think in sets, and some older databases had none (MySQL until version 8.0). The idea: **a row is in the top 3 of its group if fewer than 3 rows of the same group beat it.** With a correlated subquery (a subquery that uses the current row of the outer query, from 'CTEs, subqueries and views'):

```sql
SELECT r.grp, r.name, r.value
FROM ranked AS r
WHERE (SELECT count(*) FROM ranked AS b
       WHERE b.grp = r.grp
         AND (b.value > r.value OR (b.value = r.value AND b.name < r.name))) < 3;
```

A worked example, one group with the values A 50, B 40, C 40, D 10. A is beaten by nobody (0), B by A (1), C by A and, through the tie-breaker, by B (2), D by all three (3). So A, B and C stay: exactly three. Without the tie-breaker part (`b.value = r.value AND b.name < r.name`), B and C would each be beaten only by A, D would still be beaten by three, and the group would keep A, B and C as well; but with values A 50, B 40, C 30, D 30 it would keep four rows, because C and D tie at place 3 and neither beats the other. Ties are an edge case to ask about (part 6).

**What it costs.** Each row of `ranked` runs the subquery, which reads all the rows of `ranked`: with n rows that is n × n checks, O(n²) in the big O notation of 'Drill: count things with Python'. In the mock round's own query, PostgreSQL ran the subquery 1,393 times over 1,393 rows (the plan says `loops=1393`), about 1.9 million checks, and that step took about 0.17 s of the 0.37 s of the whole query (medians of 7 runs). Fine for a thousand rows; for a million, 10¹² checks would take hours, the same lesson as the correlated subquery of 'CTEs, subqueries and views' that read 349 million rows. The subquery reads every row each time because the stored rows of a CTE have no index to jump to one state. A **self-join** that counts the rows that beat each row (`LEFT JOIN ranked AS b ON b.grp = r.grp AND (...)`, then `GROUP BY` the row and `HAVING count(b.name) < 3`) gives the same rows, and here it was cheaper: PostgreSQL sorted both sides by state and compared each row only with the rows of its own state (a **merge join**), 77,592 pairs instead of 1.9 million, and the whole query took 0.24 s instead of 0.37 s (medians of 7 runs). Inside one group, the work of both still grows like n × n.

### 4. Thinking out loud

**Thinking out loud** means saying what you are thinking while you solve a problem: what you understood, what you assume, what you are trying, and why. In a technical interview, the interviewer scores the way you reach the answer, not only the answer. A silent candidate who writes a wrong query gets no credit at all; one who said "I'll add up the payments per order first, so the join with items cannot repeat them" gets credit for the idea even if a comma is wrong. Think of a driving test: the examiner wants to see you check the mirror, not only arrive.

A routine for a five-minute SQL question, said out loud from the first second:

| Step | What you say | About |
|---|---|---|
| 1. Restate | "So we want, for every state, the three categories with the most revenue." | 15 s |
| 2. Clarify | Two to four questions that change the SQL (part 5) | 30 s |
| 3. Example and edge cases | "A state with two categories tied at third place: one or both?" (part 6) | 30 s |
| 4. Plan | The steps, in words: "items with their state and category, revenue per pair, then keep the top three" | 30 s |
| 5. Write in named steps | One CTE per step, named after what it holds; say each step as you write it | 2 min |
| 6. Check and talk about cost | Run it, reconcile a total, test an edge case; say what it would cost on ten times the data | 1 min |

Two habits help. **Write the grain of each step** as its name or a comment (`paid`: one row per order). And **when you are stuck, say where**: "I am not sure whether reviews can repeat per order; I'll check with a GROUP BY ... HAVING count(*) > 1" is a strong sentence, because checking is the job.

### 5. Clarifying questions

A **clarifying question** is a question you ask before you write, about a part of the task that could mean two things. Interview questions are left vague on purpose: a real request from a colleague is vague too, and the interviewer wants to see whether you notice. A waiter who asks "still or sparkling?" before pouring is not slow; one who pours the wrong one is.

Ask only what changes the answer, two to four questions, and if nobody can answer, **say your assumption out loud** and go on ("I'll leave canceled orders out; easy to change"). The questions that changed the SQL in this phase:

| Ask about | Why it matters in this shop |
|---|---|
| The definition of the number | "Revenue" can be the item prices (13,591,643.70) or what customers paid, with delivery (16,008,872.12) |
| Which rows count | Canceled and unavailable orders: 1,234 orders; statuses such as `shipped` have no delivery date yet |
| Who or what is one unit | A customer id is new for every order; 96,096 people placed the 99,441 orders |
| Time | Which dates, both ends included or not, and which date column (bought, approved, delivered) |
| Missing values | 610 products have no category: leave them out, or show them as "unknown"? |
| Ties | Exactly N rows per group, or every row tied at place N? |
| The shape of the answer | One row per what, which columns, sorted how |

### 6. Edge cases

An **edge case** is an unusual input at the border of what a query must handle: an empty group, a tie, a missing value, a row with no partner. Most wrong SQL is right for the usual rows and wrong at the edges, so naming them is how you show you have seen real data. The edge cases of this phase, as a list to run through:

- **NULL in a filter, a join, a sort or a list:** 610 products without a category; 2,965 orders without a delivery date.
- **Rows with no partner:** 775 orders without items, 768 without a review, 1 without a payment.
- **Repeats where you expect one row:** 547 orders with more than one review; 2,961 with more than one payment.
- **Ties at the border of a top N.**
- **Tiny groups:** a seller with one expensive item beats every real shop on average price; a group of one item can enter a top three.
- **Empty days or months:** they are not in the data at all (pattern 2).
- **Division by zero:** 2 payments say 0 monthly parts.
- **The first and last days of the data:** the shop starts slowly in late 2016 and its data thins out after August 2018.

How to test an edge case fast: count the rows before and after each join, run the query for one small group you can check by hand, and reconcile a total (part 2, step 8).

### 7. The mock round

A **mock round** (or mock interview) is a practice interview under the real conditions: the real time limit, out loud, no peeking. Its value comes from the pressure, so keep the timer. Our round: three questions about the shop, fifteen minutes, about five per question. When the time for a question is up, say what you would do next and move on, as you would in a real round.

**Record yourself** if you can: the voice recorder of a phone is enough. Listening back for two minutes shows every long silence and every step you skipped.

**Score yourself** right after, 0 to 2 points on each of four things per question (0 = not done, 1 = partly, 2 = well): did you clarify, is the answer correct, did you name and handle the edge cases, and did you explain out loud. Then write down what went well and your **three weakest moments**: where you went silent, got lost, or wrote something wrong. The notes go into `interview/mocks/`, one file per round; after a few rounds, the same weak spots come back, and those are what to practice.

### 8. "Why do you want to work here?"

After "tell me about yourself", this is the most common question of all. The question banks estimate that 90 AI engineering interviews out of 100 ask it (often as "why this company, and why AI?"), 50 data engineering interviews out of 100, and 45 machine learning engineering interviews out of 100 (80 out of 100 at AI labs, the companies that build the models themselves, which ask "why our mission?"). Its **motivation** part (do you want *this* job?) is also a test of preparation (did you look at what they do?) and of fit (does your work match their need?).

**The shape: them, me, next.** 45 to 75 seconds out loud, about 100 to 170 words.

1. **Them:** one specific thing about the company that draws you, which you found yourself: their product, an article on their engineering blog, a talk, the problem in the job ad. Specific means it would be false of any other company.
2. **Me:** one proof from your own work that fits that thing, with a number. A data team worried about dashboards it cannot trust? "In my own project I found a join that inflated revenue by 27 percent, and wrote a check that every pipeline can run before it joins."
3. **Next:** what you want to build or learn there, in a sentence. It shows you have imagined doing the job.

**Research first, ten minutes:** use their product, read the job ad and mark the lines that describe work you have done, read one engineering article or talk of theirs, look at recent news, and, for an AI lab, read their mission in their own words. Write one fact from each, with where you found it. Never say a fact about them that you have not checked.

**The variants:** "Why AI?" (or "why data?") asks about the field: a short, true reason from your own life or work, then back to them. "Why our mission?" at an AI lab asks whether you have thought about what they are trying to do, and whether you care: answer with their mission in your words and the part of it you want to work on.

**What not to say:** praise that fits any company ("innovative leader"); what you want to *get* (salary, a title, a shorter commute) instead of what you want to *do*; anything bad about your current employer; "you answered first". And never invent: the Orbit project is a project of your own, built to learn, with real measurements. Say exactly that.

### Key terms

| Term | Meaning |
|---|---|
| **Thinking out loud** | Saying what you understood, assume, try and check while you solve a problem, so that the interviewer can follow and score the way, not only the answer |
| **Clarifying question** | A question asked before writing, about a part of the task that could mean two things, such as "does revenue include delivery costs?" |
| **Assumption** | What you decide yourself when nobody can answer a clarifying question; said out loud, so it can be corrected |
| **Edge case** | An unusual input at the border of what the code must handle: an empty group, a tie, a NULL, a row with no partner |
| **Mock round** | A practice interview under real conditions: timed, out loud, no peeking, scored afterwards |
| **Calendar table** | A table with one row per day, used to find days on which nothing happened; `generate_series` makes one on the fly |
| **generate_series** | A PostgreSQL function that returns one row per value between a start and a stop, such as one row per day |
| **Top N per group** | The N best rows of every group, such as the three best categories of every state |
| **Motivation question** | An interview question about why you want this job or company, such as "Why do you want to work here?" |

### Common mistakes

- Writing in silence, and explaining only at the end. The interviewer cannot give credit for thinking they did not hear.
- Starting to type before asking what "revenue" or "customer" means. Here the two meanings of revenue differ by 2.4 million reais.
- Asking ten clarifying questions, or none. Ask the two to four that change the SQL, and say your assumptions.
- Joining every table first and adding up afterwards. Bring each "many" table to one row per key first.
- Building the list of days from the data when the question is about days on which nothing happened.
- Using `NOT IN (SELECT ...)` against a column that can be NULL.
- A top N without a tie-breaker, or a top N by average over groups of one row.
- Saying "done" without reconciling a total.
- Treating a mock round as a quiz you may pause. The time limit is the point.
- Answering "Why do you want to work here?" with praise that fits any company, or with what you want to get.
- Inventing facts, about yourself or about them.

### Read more

- PostgreSQL docs, [*Set Returning Functions*](https://www.postgresql.org/docs/current/functions-srf.html): `generate_series`, with examples for dates.
- PostgreSQL docs, [*Window Functions*](https://www.postgresql.org/docs/current/tutorial-window.html): the tool that a later phase uses for the top N of every group in one pass.
- Tech Interview Handbook, [*Coding interview techniques*](https://www.techinterviewhandbook.org/coding-interview-techniques/): clarifying questions and talking through a problem, for coding rounds of every kind.
- Tech Interview Handbook, [*Behavioral interview questions*](https://www.techinterviewhandbook.org/behavioral-interview-questions/): the questions companies ask most often, "Why do you want to work here?" among them.
- The paper of this phase: Edgar Codd, *A Relational Model of Data for Large Shared Data Banks* (1970). Every query of the mock round is built from the operations it describes: picking rows, picking columns, and joining tables.

## Practice

The **mock round** (a practice interview, timed like a real one). Three questions about the real shop, fifteen minutes, out loud. Read this introduction first, then start the timer.

**Set up** (before the timer):

1. Open the notes file [`interview/mocks/019-sql-basics.md`](../../interview/mocks/019-sql-basics.md) in your editor. `interview/` is the folder for everything you prepare for interviews ([its README](../../interview/README.md) says what goes where); `mocks/` holds one file of notes per mock round, made from [`template.md`](../../interview/mocks/template.md).
2. Open **psql** (PostgreSQL's tool for typing SQL) in a **terminal** (the text window where you type commands), in the project folder `~/orbit`, with the database running:

   ```bash
   docker exec -it orbit-postgres psql -U orbit -d orbit
   ```

   (`docker exec -it orbit-postgres` runs a program inside the database's **container**, the sealed box it runs in; `-U orbit -d orbit` are the user and the database.) `\d order_items` shows a table's columns; every query of this round only reads, so nothing in the database changes and there is nothing to undo.

3. If you can, start the voice recorder of your phone.
4. **The interviewer.** Nobody is there to answer your clarifying questions (questions about what the task means), so: say them out loud, write them in the notes file, then open [The interviewer's answers](#the-interviewers-answers) at the start of *Answers: practice* and read only the answers to the questions you asked. For anything you did not ask, say your own assumption and go on.

Then start a timer for 15 minutes. Do not open the rest of *Answers: practice*, or the file `sql/019-review-sql-basics/mock_round.sql`, until it rings.

### 1. Question 1: the top three categories in every state (5 min)

> For every customer state, the three product categories that brought the most revenue. Do not use window functions.

Think out loud, in the order of theory part 4: restate, clarify, name the edge cases, say the plan, write in named steps (a **CTE**, `WITH name AS (...)`, for each), check. The tables you need: `order_items` (one row per item, with its `price`), `orders`, `customers` (with `customer_state`), `products` (with `product_category_name`, in Portuguese) and `category_translation` (the English names). When the five minutes are over, paste what you have into the notes file, whatever state it is in.

### 2. Question 2: days without a delivery (5 min)

> On which days from 1 January 2017 to 31 August 2018 did no order reach a customer?

The column `order_delivered_customer_date` of `orders` says when an order reached its customer. Before you write, say where your list of days comes from. Paste your query and its answer into the notes file.

### 3. Question 3: a dashboard row per state (5 min)

> Build one row per customer state for a dashboard: the number of orders, the items sold, the money customers paid, and the average review score. Show the five states that paid the most.

The tables: `orders`, `customers`, `order_items`, `order_payments` (one row per payment, `payment_value`) and `order_reviews` (one row per review, `review_score` from 1 to 5). Say the grain of each table before you join anything. Paste your query and its answer into the notes file.

**When the timer rings:** stop, even mid-query. Then read [Answers: practice](#answers-practice): the model solutions, what to say at each step, and the real results on the shop. To run all the model solutions at once and compare with your own results (it only reads, and takes about 3 seconds):

```bash
docker exec -i orbit-postgres psql -U orbit -d orbit < sql/019-review-sql-basics/mock_round.sql
```

[`mock_round.sql`](../../sql/019-review-sql-basics/mock_round.sql) holds each model solution next to its trap, with a comment on every step, and the checks that reconcile the totals. (`-i` hands the file after `<` to psql.) You score yourself in the first step of [Finish](#finish).

### What you built

- Your first mock round, with your clarifying questions, assumptions, queries and results: [`interview/mocks/019-sql-basics.md`](../../interview/mocks/019-sql-basics.md), and a template for every later round: [`interview/mocks/template.md`](../../interview/mocks/template.md)
- The model solutions of the three questions, each next to its trap, with the checks that reconcile them: [`sql/019-review-sql-basics/mock_round.sql`](../../sql/019-review-sql-basics/mock_round.sql)
- The template for your answer to "Why do you want to work here?", filled in during the interview questions: [`interview/stories/why-do-you-want-to-work-here.md`](../../interview/stories/why-do-you-want-to-work-here.md)

**For the product:** nothing new in the code. What you have now is the base every later phase reads from: the shop's nine tables with their keys, a report, a check of join keys, a NULL report, and the views of the made-up category tree, and you can answer business questions on them without falling into the traps of this phase.

## Quiz after

These questions cover the whole phase and this page's new material. Some join two pages, and some use the numbers we measured, in the phase and in the mock round. Write your answer on the **Your answer** line under each question. Answer all 10 first, and only then check them in [Answers: quiz after](#answers-quiz-after) at the end of this page.

Reminder: the **grain** of a table is what one row stands for. **Fan-out** is a row repeated once per partner in a join. An **anti-join** keeps the rows that have no partner. A **clarifying question** asks what an unclear part of the task means; an **edge case** is an unusual input at the border, such as a tie or a NULL (the database's mark for "no value"). A **CTE** is a named step of a query, `WITH name AS (...)`; a **materialized view** is a saved query whose result is stored; `generate_series` is PostgreSQL's function that makes one row per value, such as one row per day.

**1.** An interviewer asks: "For every customer state, the three categories with the most revenue." You know the tables well. What should your first minute sound like, by this page?

- A. Silence while you write the whole query, then "done"
- B. "May I search the internet?", and then reading documentation
- C. You say the question back in your own words, ask the two or three questions that change the SQL (item prices or payments? which order statuses? what if two categories tie?), name an edge case or two (products without a category, a state with very few items), and say your plan in steps before you type
- D. You start with the most advanced solution you know, to impress, and explain it afterwards

**Your answer:**

**2.** Which of these is the most useful clarifying question for "total revenue by state", given what this phase measured?

- A. "Does revenue mean the item prices, 13,591,643.70 reais in all, or what customers paid with delivery costs, 16,008,872.12, and do canceled orders count?"
- B. "Which font should the report use?"
- C. "Is it all right if I use PostgreSQL?"
- D. "Should the query be written in capital letters?"

**Your answer:**

**3.** The top three of every state, without window functions: a row stays when fewer than 3 rows of its state "beat" it. If "beat" means only "more revenue", and two categories tie at place 3 in some state, what happens?

- A. The query fails with an error about repeated values
- B. Neither tied row beats the other, so each has only 2 rows above it, and that state returns 4 rows; adding a tie-breaker (the same revenue and an earlier name also beats) gives exactly 3
- C. The database picks one of the two at random, and the same one every day
- D. Both tied rows are dropped, and that state returns 2 rows

**Your answer:**

**4.** "Days from 1 January 2017 to 31 August 2018 on which no order reached a customer." Ana answers 0 days with `day NOT IN (SELECT order_delivered_customer_date::date FROM orders)`. Ben answers 20 days with `NOT EXISTS`, taking his list of days from the purchase dates in `orders`. The right answer is 24. What went wrong?

- A. Both are right; the difference comes from rounding the dates
- B. Ana is right; Ben counted the Sundays twice
- C. Ana's list holds NULL for the 2,965 orders that were never delivered, so `NOT IN` is never true; Ben's list of days has no row for the 4 days on which nobody bought anything, so those days cannot appear; a full list of days (`generate_series`) with `NOT EXISTS` finds all 24
- D. Both should have used `UNION ALL`

**Your answer:**

**5.** A naive dashboard query joins `orders`, `customers`, `order_payments`, `order_items` and `order_reviews`, then groups by state. For São Paulo (SP) it gives 41,374 orders and 7,649,963.24 paid. The query that first brings each table to one row per order gives 41,746 orders and 5,998,226.96 paid. Explain both differences.

- A. The naive query is right; the second one counts canceled orders twice
- B. Rounding: payments are stored with two decimals
- C. In the naive join each payment stands on one row per item (and per review) of its order, so `sum` adds it several times, 27.5% too much here; and the inner joins drop the orders that have no items or no payment, so fewer orders are counted
- D. The naive query uses `count(DISTINCT ...)`, which is slow and therefore wrong

**Your answer:**

**6.** Which answer to "Why do you want to work here?" follows this page? (The company in it is made up.)

- A. "You are a leading, innovative company, and I love innovation."
- B. "Your engineering article about checking data before it reaches the dashboards describes the problem I enjoy most: in a project of my own, I found a join that inflated revenue by 27 percent and wrote a check that pipelines run before they join. I would like to work on your data checks and learn how you run them at your size."
- C. "Mainly the salary and the remote days, and my current boss is difficult."
- D. "I applied to many companies, and you answered first."

**Your answer:**

**7.** The right dashboard query took 622 ms (median of 7 runs), the naive one 357 ms. The interviewer asks: "Yours is slower. Is that a problem?" Which answer fits this phase?

- A. Right before fast: the faster query gives wrong numbers. Then speed: a dashboard needs these numbers a few times an hour, so the result can be stored as a materialized view, read in under a millisecond ('CTEs, subqueries and views' read 7 stored rows in 0.29 ms) and refreshed on a schedule; and `EXPLAIN ANALYZE` shows which step costs most before any index is added
- B. Yes: go back to the naive query, because speed matters more than anything
- C. No index can ever help a query with GROUP BY, so nothing can be done
- D. Run it at READ UNCOMMITTED to make it faster

**Your answer:**

**8.** The interviewer asks: "How many customers bought both in 2017 and in 2018?" Which clarifying point comes from the shop's own data and changes the answer the most?

- A. In Olist, `customer_id` is new for every order, so nobody has orders in two years under one `customer_id`; a person is `customer_unique_id` (96,096 people behind 99,441 ids), and the query must count those
- B. Whether the years should be written with two digits or four
- C. Whether customers from SP count twice
- D. Whether to write `count(*)` or `COUNT(*)`

**Your answer:**

**9.** The top-three step of the mock round compares each of the 1,393 (state, category) rows with all the rows of its CTE, and took about 0.17 s. What would happen with a million (shop, product) rows instead, and why?

- A. Nothing: a CTE makes every query fast
- B. It would take about a thousand times longer, because the work grows with the number of rows
- C. It would be faster, because PostgreSQL keeps the CTE in memory
- D. The work grows like n × n (O(n²)): 1,393² is about 1.9 million checks, 1,000,000² is 10¹², hours instead of a fraction of a second, like the correlated subquery that took 20.3 s in 'CTEs, subqueries and views'; then a window function (a later phase) or another plan is needed

**Your answer:**

**10.** Before you say "done" in a SQL round, which checks does this page put at the end of every answer?

- A. Type the query again in capital letters and add comments
- B. Run the query three times, to be sure it gives the same answer each time
- C. Add an index on every column the query uses
- D. Reconcile a total with a number you trust (all item prices must still add up to 13,591,643.70), compare the row counts before and after each join, and try the edge cases you named (NULLs, ties, rows without a partner, empty days)

**Your answer:**

**Done?** Check yourself in [Answers: quiz after](#answers-quiz-after).

## Interview questions

Start with question 1, the one of this iteration: open [`interview/stories/why-do-you-want-to-work-here.md`](../../interview/stories/why-do-you-want-to-work-here.md) (a template with guiding prompts in *italics*, where you write; Markdown, plain text with a few marks such as `#` for a heading). Pick one real company you would like to work for, spend three minutes on the **Research notes** and the three parts (them, me, next), then say the answer out loud with a timer, under 75 seconds. Write only true facts about yourself, and only facts about the company that you checked. If time is left, pick one more question and answer it out loud in under 2 minutes. Then compare with the [model answers](#answers-interview-questions).

A few words that appear below:

- **SQL round:** the part of an interview in which you write database queries live, usually in a shared editor, while the interviewer watches.
- **Window function:** a SQL function that computes over a group of rows while keeping every row, such as a rank inside each state; a later phase teaches it.
- **Reconcile:** check a total after a query against a number you trust.
- **CTE:** a named step of a query, `WITH name AS (...)`, which later steps read like a table.

### Behavioral

**1. Why do you want to work at this company?**

*Them, me, next: one specific thing about them, one proof from your work with a number, what you want to do there. Under 75 seconds.*

**2. Why do you want to work in AI engineering (or data engineering)?**

*A true reason from your own life or work, one sentence of proof, then back to this company.*

### SQL and data engineering

**3. You get a SQL question you have never seen. Walk me through how you solve it.**

*The routine of theory part 4: restate, clarify, edge cases, plan, named steps, check and cost.*

**4. Find the top three categories in every state without window functions. How does it work, and what does it cost?**

*Count the rows that beat each row; the tie-breaker; n × n checks.*

**5. A dashboard shows revenue 27% higher than finance's number. How do you find out why?**

*Grain and fan-out, the check of the join key, reconcile step by step.*

**6. Which edge cases do you check before you call a SQL query done?**

*NULLs, rows without a partner, repeats, ties, tiny groups, empty days, division by zero.*

### From the question banks

The folder [questions/](../../questions/) holds three lists of interview questions, with an estimate of how often each one is asked: **AI** (AI engineering), **DE** (data engineering) and **ML** (machine learning engineering). The number is the question's number in its list. This iteration prepares you for the questions below. Ask yourself each one. The last column says where on this page the answer is.

| Bank | Question | Where the answer is |
|---|---|---|
| DE 130 · AI 452 · ML 481 | Why do you want to work here? (For AI jobs often with "and why AI?"; at AI labs, "why our mission?") | [Interview questions 1 and 2](#answers-interview-questions), [Theory, part 8](#8-why-do-you-want-to-work-here) and the template [`why-do-you-want-to-work-here.md`](../../interview/stories/why-do-you-want-to-work-here.md) |

## Finish

1. Score your mock round in [`interview/mocks/019-sql-basics.md`](../../interview/mocks/019-sql-basics.md): 0 to 2 points per question for clarifying, correctness, edge cases and explaining out loud (theory part 7), then **what went well** and your **three weakest moments**. Compare your queries with [Answers: practice](#answers-practice) first.

2. Add a row for this iteration to the [progress table](../README.md#progress), with your two quiz scores and the date, for example:

```
| 019 | [Review: SQL basics](phase-01-sql-basics/019-review-sql-basics.md) | Review | 6/10 | 9/10 | 2027-01-20 |
```

3. Nothing about the product was measured in this iteration (the query times of the mock round describe its answers, not a part of Orbit), so there is no row for the [scoreboard](../../docs/scoreboard.md).

4. Update the counts in the README (how many iterations you have finished, how ready you are for each interview, how far the next milestone is):

```bash
uv run python scripts/build_roadmap.py
```

5. Save a snapshot of your work in git (the project's history) and upload it. `git add -A` also takes your notes in `interview/`:

```bash
git add -A
git commit -m "Iteration 019: review of phase 01, first SQL mock round, why work here"
git push
```

**Phase 01 is over.** You can now start the shop's database with one command, load real data into it safely, ask it business questions in SQL, join tables without inflating or losing numbers, handle NULLs, explain why the tables are split as they are, keep the data right when many people write at once, read a query plan and choose an index, give a long query named steps and save it as a view, and count a million lines in Python with the cost in big O. If a quiz score was low on this page, the answers say where each idea was taught: reread that part before you move on.

**Next: Phase 02, [*One model, end to end*](../phase-02-first-model/README.md).**

## Answers

Open each part only after you have answered its questions.

### Answers: quiz before

**1. D.** Taught in 'Meet the data: load the shop into Postgres', theory part 2. SHA-256 computes 64 characters from all the bytes of a file; change one byte and the fingerprint changes completely. The download code prints it so that we notice if the file on the website ever changes: the same fingerprint means exactly the same data, so the same numbers on every page.
*Why not the others:* A: the ZIP file has no password; the fingerprint is only computed from it. B: a fingerprint costs a little time, it saves none. C: a fingerprint encrypts nothing; the data stays readable, and it cannot be turned back into the file.

**2. B.** Taught in 'SELECT and the order of execution', theory part 7. In the logical order, DISTINCT (step 6) runs before ORDER BY (step 7). After DISTINCT, one row stands for a state such as SP, which has 629 different city names: there is no one city to sort that row by. Sort by something in the answer (`ORDER BY customer_state`), or use GROUP BY with an aggregate such as `min(customer_city)`.
*Why not the others:* A: text sorts fine, alphabetically. C: ORDER BY can name any column of the answer, or any expression. D: `SELECT DISTINCT customer_state ... ORDER BY customer_state` works.

**3. C.** Taught in 'Joins and their traps', theory part 2. A FULL JOIN keeps the matched pairs and the unmatched rows of both sides, each with NULLs on the other side. Keep the rows where one side is NULL, and you have exactly the ids that only one system has. On the shop, the same tool compared the cities of customers and sellers: 534 in both, 3,585 with customers only, 77 with sellers only. (`EXCEPT` in both directions gives the same two lists, as two queries.)
*Why not the others:* A: an INNER JOIN keeps only the ids that both have, the opposite of what Maya wants. B: a CROSS JOIN pairs every id with every id, millions of meaningless rows. D: a self-join compares a table with itself, not two systems.

**4. A.** Taught in 'Joins and their traps', theory part 3. A CROSS JOIN pairs every row of one list with every row of the other, m × n rows: 27 states × 12 months = 324 pairs. A LEFT JOIN of the counted orders onto this grid keeps every pair, and `COALESCE(count, 0)` turns the missing ones into 0. This is the same idea as the calendar of this page's pattern 2: build the full list first, because the data has no row for what did not happen.
*Why not the others:* B: grouping the orders gives only the state-month pairs that have orders; the empty months are missing, which is the problem. C: UNION stacks two lists one under the other; it pairs nothing. D: a FULL JOIN of a table with itself on its key returns the table itself.

**5. D.** Taught in 'NULL: the value that is not there', theory part 2. Three-valued logic: `150 > 100` is true, `NULL = 'pc_gamer'` is unknown, and "true OR unknown" is true, whatever the unknown would turn out to be. WHERE keeps the rows whose condition is true, so this one stays. With AND instead of OR it would be "true AND unknown" = unknown, and the row would be dropped.
*Why not the others:* A: that is the rule for AND, not for OR; OR is true as soon as one part is true. B: PostgreSQL runs queries over columns with NULLs all the time; there is no such error. C: `IS NULL` is needed to *find* the NULLs; here the row is kept anyway.

**6. B.** Taught in 'Keys and normal forms', theory part 9. Not every copy is redundancy. The price on an order item is the price at the moment of the sale, a fact about that sale; the product's price today is another fact, and it can change. If items looked the price up in `products`, every old order would change its revenue whenever a price changed. A fact that must not change when the original changes is a snapshot, and it belongs in the row that recorded it (the delivery address of an order is another).
*Why not the others:* A: normal forms are about facts that depend on something other than the key; the sale price depends on the item, its key. C: the type of a column has nothing to do with where a fact belongs. D: size has nothing to do with the normal forms; the split tables of that page were even bigger than the sheet.

**7. A.** Taught in 'Transactions and isolation', theory part 7. At REPEATABLE READ the whole transaction reads from one snapshot, taken at its first command. All nine tables are read as they were at that moment, so an order and its items always fit together, and the shop's writes are never blocked by it (row versions, MVCC). The page names exactly this case: "a nightly copy of the shop's tables into a warehouse".
*Why not the others:* B: in PostgreSQL, READ UNCOMMITTED behaves exactly like READ COMMITTED; it is not faster and gives no single picture. C: a fresh snapshot per command means `order_items` is read a little later than `orders`, so an item bought in between has no order in the copy. D: autocommit makes each table its own moment, with the same problem as C.

**8. C.** Taught in 'Indexes and query plans', theory part 10. PostgreSQL builds an index for every primary key (it needs one to refuse duplicates quickly), but not for foreign keys. So "all orders of this customer" reads every page of `orders`. Add `CREATE INDEX ON orders (customer_id)` if that question is asked often, and check the plan again.
*Why not the others:* A: a foreign key only checks values when rows are written; it does not slow down reading. B: fresh statistics cannot make the planner use an index that does not exist. D: the zip code index of that page was on a text column, and the planner used it.

**9. D.** Taught in 'CTEs, subqueries and views', theory part 5. A plain refresh locks out readers while it runs. `CONCURRENTLY` computes the new rows beside the old ones and then changes only what differs, and to match an old row with its new version it needs a unique index on the materialized view. `shop_views.sql` creates one on `department_sales` for this reason.
*Why not the others:* A: it works inside the same database. B: what the view's query contains does not matter for the refresh. C: letting people read during the refresh is the whole point of `CONCURRENTLY`.

**10. B.** Taught in 'Drill: count things with Python', theory part 2. A dictionary finds a key through its hash, a number computed from the key. If the key could change after it was stored, its hash would change and the dictionary would look in the wrong slot. So keys must be **hashable**, values that never change: text, numbers, tuples. `counts[(ip, path)] += 1` (with a `defaultdict(int)` or a `Counter`) works.
*Why not the others:* A: a sorted list is still a list, and can still change. C: a `defaultdict` creates missing keys, but its keys must be hashable too. D: gluing the two into one text works, but it is not the only way, and a comma inside a path would mix two keys together; a tuple is cleaner.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress).

Now go back up and read the [theory](#theory).

### Answers: quiz after

**1. C.** Theory part 4. The first minute is the restate, clarify and edge cases steps: the interviewer hears that you understood the task, that you know the two meanings of revenue in this shop and the statuses that should not count, and that you thought of ties and products without a category before writing anything. Then the plan in words, then the query in named steps.
*Why not the others:* A: silence gives the interviewer nothing to score, and a wrong query written in silence gets no credit at all. B: you may look up a function name, but the task is to reason about the data, not to read. D: the solution must fit the question, and an explanation that comes only at the end leaves the interviewer guessing for minutes.

**2. A.** Theory part 5. The best clarifying question changes the SQL, and here it changes the answer by 2.4 million reais: item prices (13,591,643.70, from `order_items`) against payments (16,008,872.12, from `order_payments`, delivery costs included), and with or without the 1,234 canceled and unavailable orders. It also tells the interviewer that you know the data.
*Why not the others:* B: the look of the report does not change the query. C: the database is given; asking wastes your minutes. D: capital letters in SQL keywords change nothing.

**3. B.** Theory part 3, pattern 3. With "beat" meaning only "more revenue", two rows with the same revenue never beat each other. If they tie at place 3, each has the same 2 rows above it, both pass `< 3`, and that state returns 4 rows (the semantics of a rank that keeps ties). With the tie-breaker (the same revenue and an earlier category name also beats), one of the two is beaten once more, and exactly 3 rows remain. Which one the question wants is a clarifying question.
*Why not the others:* A: repeated values are allowed in a query's answer; nothing fails. C: SQL does not pick at random here: the condition decides, and both rows pass it. D: both rows pass the test, so both stay.

**4. C.** Theory part 3, pattern 2, and the trap of 'NULL: the value that is not there'. Ana: the 2,965 orders without a delivery date put NULL into her list, so `day NOT IN (...)` is `... AND day <> NULL`, which is never true: 0 days. Ben: his days came from the purchases, and on 4 days (1 to 4 January 2017) nobody bought anything, so those days were not in his list; and on those days nothing was delivered either. A list of all 608 days from `generate_series`, with `NOT EXISTS`, finds all 24.
*Why not the others:* A: both answers are wrong, for the two reasons above; casting a timestamp to a date does not round between days. B: Ana's 0 is the classic `NOT IN` trap. D: UNION ALL stacks two results; it has nothing to do with finding missing days.

**5. C.** Pattern 1 of theory part 3, and 'Joins and their traps'. An order with 2 payments and 3 items stands on 6 rows after the join, so each payment is added 3 times and each item counted twice: SP's 5,998,226.96 became 7,649,963.24, 27.5% more. The inner joins with `order_items` and `order_payments` drop the orders that have no item or no payment, so 372 fewer orders. Even the average score moved (4.17 became 4.13), because orders with more items and payments stand on more rows and weigh more. Every column was wrong, each in its own way.
*Why not the others:* A: the right query reconciles with the trusted totals (99,441 orders, 16,008,872.12 paid); the naive one does not. B: rounding moves cents, not 1.65 million reais. D: `count(DISTINCT order_id)` is correct for counting orders after a join; the orders are missing because the inner joins dropped them.

**6. B.** Theory part 8. It has all three parts: **them** (a specific article of theirs, which would be false of other companies), **me** (one proof from real work, with a number), **next** (what the speaker wants to do there). It is short and true, and it invites good follow-up questions about the join and the check.
*Why not the others:* A: praise that fits any company says nothing about them or you. C: what you want to *get*, plus something bad about your employer: two of the mistakes of part 8. D: it tells them you want any job, not this one.

**7. A.** Right first: 357 ms for numbers that are 27.5% too high is worth nothing. Then speed, as this phase measured it: a dashboard reads the same summary many times, so a materialized view, refreshed on a schedule, turns a 0.6-second query into a read of a few stored rows ('CTEs, subqueries and views' read 7 rows in 0.29 ms); and before adding any index, `EXPLAIN ANALYZE` shows which step costs most ('Indexes and query plans').
*Why not the others:* B: a fast wrong number is worse than a slow right one, because people act on it. C: indexes can help the joins and filters of a grouped query; the point is to measure first. D: READ UNCOMMITTED is the same as READ COMMITTED in PostgreSQL, and isolation levels are about correctness with many users, not speed.

**8. A.** Theory part 5, "who or what is one unit", and 'Meet the data: load the shop into Postgres'. Because Olist gives every order a new `customer_id`, counting `customer_id` values with orders in both years gives 0. The person behind the orders is `customer_unique_id`: 96,096 people placed the 99,441 orders. Asking, or saying the assumption out loud, shows you know the data.
*Why not the others:* B: how the years are written does not change who bought. C: no rule counts SP customers twice; the question is what one customer is. D: SQL keywords are the same in any capital letters.

**9. D.** Theory part 3 and 'Drill: count things with Python'. The correlated subquery runs once per row and reads all the rows each time: n × n checks. 1,393 rows gave about 1.9 million checks and about 0.17 s; a million rows would give 10¹² checks, about 500,000 times as many, hours. That is the 20.3-second correlated subquery of 'CTEs, subqueries and views' again. A self-join on the group compares only the rows of the same group (77,592 pairs here), and a window function ranks every group in one pass after sorting, which a later phase teaches.
*Why not the others:* A: a CTE gives the query a readable name; it does not change how much work the subquery does. B: a thousand times would be linear growth, O(n); this step grows with n × n. C: the CTE is kept in memory already (that is why each run is quick), but it is still read once per row.

**10. D.** Theory part 2, step 8, and part 6. Reconciling catches fan-out and lost rows at once (the item prices must still add up to 13,591,643.70, or you must be able to say what was left out, as in question 1 of the mock round: 97,242.96 of canceled and unavailable orders). Row counts before and after each join show where a number grew or shrank. The edge cases you named must be tried, not only named.
*Why not the others:* A: capitals and comments help a reader, but cannot find a wrong number. B: the same query on the same data gives the same answer three times, right or wrong. C: indexes change speed, never the answer, and each one slows down every write.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress) next to your quiz-before score.

Next: the [interview questions](#interview-questions).

### Answers: interview questions

Read these only after you have answered out loud. The answers about yourself use a made-up person, Alex, and a made-up company; never borrow their facts, use your own.

#### 1. Why do you want to work at this company?

The shape: **them** (one specific thing you found), **me** (one proof with a number), **next** (what you want to do there). 45 to 75 seconds.

**An example from Alex, not from you.** Alex is applying for a data engineering job at Parcelo, a made-up delivery marketplace. Every fact about Alex and Parcelo is invented; only the project numbers come from this phase:

> I read your engineering post about the week your sellers saw two different revenue numbers in two dashboards, and how you traced it to a join. That is exactly the kind of problem I like: numbers that look right and are not. In a project of my own I loaded a real marketplace's orders into Postgres, and found the same thing: payments joined with items added up to 20.3 million instead of 16.0 million. I wrote a check of the join key that every pipeline can run before it joins, and I now reconcile every total against the source. Your job ad says the team is building data checks into every pipeline this year, and that is what I would like to work on, and learn how you run it at your size.

About 120 words, under a minute. What to notice: the first sentence is true only of Parcelo; the proof is one story with one number, and it matches their problem; the last sentence is about doing the job; no flattery and no salary. For an AI engineering job the proof would come from the assistant's work (the client that survives errors, the measured choice about thinking); for a machine learning job, from the models of later phases.

The follow-ups to expect: "What else do you know about us?" (your research notes), "What would you change in our product?" (one honest, small idea), "Why are you leaving your current job?" (what you want to do next, never what you dislike).

#### 2. Why do you want to work in AI engineering (or data engineering)?

A true reason, one proof, then back to the company. Alex, for an AI engineering job:

> I like the moment a model stops being a demo and starts serving people. When I served a model on my own server, the interesting part was not the model: it was making it reliable and measurable. My client kept 20 of 20 answers through a line that dropped 3 requests in 10, and the measurement of the "thinking" mode showed it was nine times slower for a small gain, so I kept it off for chat. AI engineering is that work every day, and your assistant serves real customers, which is where it matters most.

For data engineering, the same shape: "I like being the person whose numbers everyone can trust", the fan-out story as the proof, and their data problem at the end. Avoid "AI is the future" and other sentences that anyone could say.

#### 3. You get a SQL question you have never seen. Walk me through how you solve it.

- **Restate** the question in my own words, so that we agree on it.
- **Clarify** two to four points that change the SQL: what the number means (item prices or payments), which rows count (canceled orders?), what one unit is (a customer id or a person), the time range, missing values, ties, the shape of the answer. Where nobody can answer, I say my assumption out loud.
- **Edge cases**, named before I write: NULLs, rows with no partner, repeats, ties, tiny groups, empty days.
- **Plan** in words: the steps and the grain of each step.
- **Write** one CTE per step, named after what it holds, and say each step as I write it.
- **Check:** run it on one small group I can verify by hand, compare row counts before and after each join, and reconcile a total with a number I trust.
- **Cost:** what the query reads, what would happen with ten times the data, and what I would change (an index on a selective filter, a stored summary).
- Throughout: I think out loud. If I am stuck, I say where, and how I would find out.

#### 4. Find the top three categories in every state without window functions. How does it work, and what does it cost?

- First, one row per (state, category) with its revenue: items joined to orders, customers, products and the category names, then `GROUP BY state, category`. The joins follow keys that are unique on the "one" side, so no item repeats.
- Then keep a row when **fewer than three rows of the same state beat it**: `WHERE (SELECT count(*) FROM revenue b WHERE b.state = r.state AND (b.revenue > r.revenue OR (b.revenue = r.revenue AND b.category < r.category))) < 3`.
- **Ties:** the second half of the condition is the tie-breaker, which gives exactly three rows per state; without it, ties at third place return all tied rows. Which one is wanted is a clarifying question.
- **Cost:** the subquery runs once per row and reads every row: O(n²). On the shop, 1,393 rows took about 1.9 million checks and 0.17 s; fine here, far too slow for millions of rows. A self-join on the state with `GROUP BY ... HAVING count(b.category) < 3` gives the same rows and only compares rows of the same state: 77,592 pairs, and 0.24 s instead of 0.37 s for the whole query.
- **With window functions** (`row_number()` or `rank()` over each state, ordered by revenue), it is one sort per state, and the choice between them is the same choice as with or without a tie-breaker.
- **Edge cases to mention:** a state with fewer than three categories (it returns what it has), products without a category (label them "unknown" or leave them out, on purpose), and tiny groups: in the state AP, a single item of 1,437.00 put "computers" in the top three.

#### 5. A dashboard shows revenue 27% higher than finance's number. How do you find out why?

- **Agree on the definition first.** Is it the same number? Item prices (13.59 million in our shop) and payments (16.01 million, delivery included) are both "revenue". So are numbers with and without canceled orders.
- **Suspect fan-out.** An increase of tens of percent, not exactly double, is the signature of a join that repeats some rows: in our shop, payments joined with items grew from 16,008,872.12 to 20,308,134.71, 26.9%, because most orders have one item and only some have several.
- **Check the grain of every table in the query**, and the uniqueness of every join key on its "one" side (`GROUP BY key HAVING count(*) > 1`; our `join_check` does it).
- **Reconcile step by step:** the total after each join against the total of the source table, until the step where it jumps.
- **Fix at the grain:** add up each "many" table to one row per key before joining; never `sum(DISTINCT ...)`, which also drops different payments of the same amount (7.7 million).
- **Prevent it:** a test that compares the dashboard's total with the source every day, and the join-key check in the pipeline.

#### 6. Which edge cases do you check before you call a SQL query done?

- **NULLs** in filters (`<>` skips them), joins (a NULL key finds no partner), sorts (`DESC` puts them first), lists (`NOT IN` breaks), and averages (`avg` skips them; `COALESCE` to 0 changes the question).
- **Rows with no partner**, which an inner join drops silently (775 orders without items).
- **Repeats** where one row was expected (547 orders with several reviews): fan-out.
- **Ties** at the border of a top N; a tie-breaker in every ORDER BY with LIMIT.
- **Tiny groups** in averages and rankings: require a minimum size with HAVING.
- **Missing days or months**, which are not in the data: build the full list with `generate_series`.
- **Division by zero and integer division:** `NULLIF`, `100.0 *`.
- **The ends of the data:** a month that is only half in the data looks like a drop.
- And then the check that catches what I forgot: **reconcile a total**.

### Answers: practice

#### The interviewer's answers

Read only the answers to the questions you asked during the round.

**Question 1, the top three categories:**

- *What is revenue?* The item prices, `order_items.price`, without delivery costs.
- *Which orders count?* All orders except the canceled and the unavailable ones.
- *Which state?* The customer's state, where the buyer lives, not the seller's.
- *Products without a category, or with no English name?* Keep them: use the English name where there is one, else the Portuguese name, else "unknown".
- *Ties at third place?* Exactly three rows per state; break ties by the category's name.
- *A state with fewer than three categories?* Show what it has. (No state has fewer than 17 here.)

**Question 2, days without a delivery:**

- *What does "reach a customer" mean?* The date part of `order_delivered_customer_date` is that day.
- *Time zone?* Take the dates as they are stored.
- *Both ends included?* Yes: 1 January 2017 and 31 August 2018 count.
- *What should the answer look like?* The days, sorted; the number of days is a bonus.

**Question 3, the dashboard row:**

- *Which orders count?* All orders, every status.
- *Money paid?* The sum of `order_payments.payment_value`, delivery included; over all states it must give 16,008,872.12.
- *Items sold?* The rows of `order_items`; an order without items counts 0.
- *Average review score?* Over orders: an order with several reviews counts once, with the average of its reviews; orders without a review are left out of the average.
- *Orders without items or without a payment?* They are orders: count them.
- *Ties in the top five?* Break them by the state's code.

Every number below comes from `sql/019-review-sql-basics/mock_round.sql`, run on a copy of the shop on our server (the same data as your database `orbit`).

#### Question 1: the top three categories in every state

**What to say first:** "Revenue lives at the grain of the item, so I start from `order_items` and join upwards: each item has one order, each order one customer, each item one product. None of these joins can repeat an item. Then I add up per state and category, and keep the three rows of each state that fewer than three rows beat."

```sql
WITH item_sales AS (
    -- one row per item, with its state and its category
    SELECT c.customer_state AS state,
           COALESCE(t.product_category_name_english, p.product_category_name, 'unknown') AS category,
           i.price
    FROM order_items AS i
    JOIN orders AS o ON o.order_id = i.order_id
    JOIN customers AS c ON c.customer_id = o.customer_id
    JOIN products AS p ON p.product_id = i.product_id
    LEFT JOIN category_translation AS t ON t.product_category_name = p.product_category_name
    WHERE o.order_status NOT IN ('canceled', 'unavailable')  -- a short typed list: safe
),
revenue AS (
    -- one row per (state, category)
    SELECT state, category, sum(price) AS revenue, count(*) AS items
    FROM item_sales
    GROUP BY state, category
)
SELECT r.state, r.category, r.revenue, r.items
FROM revenue AS r
WHERE (SELECT count(*)  -- how many rows of the same state beat this one?
       FROM revenue AS b
       WHERE b.state = r.state
         AND (b.revenue > r.revenue OR (b.revenue = r.revenue AND b.category < r.category))) < 3
ORDER BY r.state, r.revenue DESC, r.category;
```

**The result:** 81 rows, 3 for each of the 27 states, from 1,393 (state, category) rows. The three biggest states:

```
 state |    category     |  revenue  | items
-------+-----------------+-----------+-------
 MG    | health_beauty   | 157433.32 |  1084
 MG    | bed_bath_table  | 129487.18 |  1329
 MG    | watches_gifts   | 123473.54 |   635
 RJ    | watches_gifts   | 183931.50 |   872
 RJ    | bed_bath_table  | 147785.43 |  1642
 RJ    | health_beauty   | 144912.93 |  1059
 SP    | bed_bath_table  | 477794.20 |  5224
 SP    | health_beauty   | 460474.09 |  4182
 SP    | watches_gifts   | 431119.29 |  2269
```

`health_beauty` is in the top three of 25 states out of 27, `watches_gifts` of 21. No "unknown" made a top three.

**The check:** the counted items add up to 13,494,400.74 and the 549 items of canceled and unavailable orders to 97,242.96; together 13,591,643.70, the total of all items to the cent. Nothing was lost or counted twice.

**Edge cases to say out loud:**

- **Ties:** four states have two categories with exactly the same revenue (CE, MT, PI, SC), but none at third place, so the tie-breaker changes nothing today. It still belongs in the query: tomorrow's data may tie.
- **Tiny groups:** in AP, `computers` is third with **one** item of 1,437.00. Whether one sale should count as a top category is a question for the person who asked.
- **The `NOT IN` in the WHERE** is safe: a short list typed by hand, against `order_status`, which is `NOT NULL` ('NULL: the value that is not there').

**What it costs:** 371 ms (median of 7 runs; 339 to 388). Building the 1,393 rows took about 206 ms, and the top-three step the rest: the plan shows the subquery with `loops=1393`, each loop reading the 1,393 stored rows of the CTE (it is read twice, as `r` and `b`, so PostgreSQL stores it: the `CTE Scan` of 'CTEs, subqueries and views').

#### Question 2: days without a delivery

**What to say first:** "This is an anti-join: days that have no delivery. Two traps: the delivery date is NULL for orders never delivered, so I will not use `NOT IN`; and the days with no delivery may be days with no orders at all, so the list of days cannot come from the orders. I build a calendar with `generate_series`."

```sql
WITH calendar AS (
    -- one row per day; timestamp ends, so no time zone is involved
    SELECT d::date AS day
    FROM generate_series(timestamp '2017-01-01', timestamp '2018-08-31', interval '1 day') AS g(d)
)
SELECT cal.day, to_char(cal.day, 'Dy') AS weekday
FROM calendar AS cal
WHERE NOT EXISTS (SELECT 1 FROM orders AS o
                  WHERE o.order_delivered_customer_date::date = cal.day)
ORDER BY cal.day;
```

(`to_char(day, 'Dy')` writes the day of the week, such as `Sun`.)

**The result: 24 days.** The model file adds a column with the orders bought on each day:

```
    day     | weekday | bought
------------+---------+--------
 2017-01-01 | Sun     |      0
 2017-01-02 | Mon     |      0
 2017-01-03 | Tue     |      0
 2017-01-04 | Wed     |      0
 2017-01-05 | Thu     |     32
 2017-01-06 | Fri     |      4
 2017-01-07 | Sat     |      4
 2017-01-08 | Sun     |      6
 2017-01-09 | Mon     |      5
 2017-01-10 | Tue     |      6
 2017-01-14 | Sat     |     18
 2017-01-15 | Sun     |     14
 2017-01-22 | Sun     |     31
 2017-01-29 | Sun     |     35
 2017-02-05 | Sun     |     75
 2017-02-18 | Sat     |     54
 2017-02-26 | Sun     |     46
 2017-02-28 | Tue     |     55
 2017-04-16 | Sun     |     49
 2017-08-06 | Sun     |    109
 2017-09-03 | Sun     |    125
 2017-11-05 | Sun     |    144
 2017-12-25 | Mon     |     90
 2018-02-13 | Tue     |    224
```

**What the days tell you, which is the part an interviewer enjoys:** the first two weeks of January 2017 are the shop waking up (no delivery at all from 28 December 2016 to 11 January 2017). Then almost every day is a **Sunday**: of the 96,476 delivered orders, 18,892 arrived on a Monday and only 1,207 on a Sunday. The three weekdays are Brazilian holidays: 28 February 2017 and 13 February 2018 are the Tuesdays of Carnival, and 25 December 2017 is Christmas; 16 April 2017 is Easter Sunday.

**The traps, measured:**

- `day NOT IN (SELECT o.order_delivered_customer_date::date FROM orders AS o)` gives **0 days**, in about the same 30 ms: the 2,965 orders without a delivery date put NULL into the list. With `WHERE o.order_delivered_customer_date IS NOT NULL` inside the subquery it would work; `NOT EXISTS` is safe without the repair.
- **Days taken from the purchases instead of a calendar:** 604 of the 608 days had a purchase, and the answer shrinks to **20**: 1 to 4 January 2017 had no orders at all, so they are not in a list made from the orders.

**What it costs:** the `NOT EXISTS` query took 29 ms (median of 7 runs): PostgreSQL turns it into a hash anti-join ('NULL: the value that is not there'). The extra column `bought` costs about 250 ms more, because it is a correlated subquery: it reads `orders` once for each of the 24 days ('CTEs, subqueries and views').

#### Question 3: a dashboard row per state

**What to say first:** "Payments, items and reviews are all 'many' per order. If I join them together, an order with two payments and three items stands on six rows, and every sum is wrong. So I add up each one to one row per order first, then join all three to `orders` with LEFT JOINs, so that orders without items, payments or reviews stay."

```sql
WITH paid AS (
    SELECT order_id, sum(payment_value) AS paid FROM order_payments GROUP BY order_id
),
items AS (
    SELECT order_id, count(*) AS items FROM order_items GROUP BY order_id
),
score AS (
    -- one score per order: the average of its reviews (547 orders have 2 or 3)
    SELECT order_id, avg(review_score) AS score FROM order_reviews GROUP BY order_id
)
SELECT c.customer_state AS state,
       count(*) AS orders,                       -- one row per order now
       COALESCE(sum(it.items), 0) AS items,      -- no items counts as 0
       sum(pd.paid) AS paid,
       round(avg(s.score), 2) AS avg_score       -- avg skips orders without a review
FROM orders AS o
JOIN customers AS c ON c.customer_id = o.customer_id
LEFT JOIN paid AS pd ON pd.order_id = o.order_id
LEFT JOIN items AS it ON it.order_id = o.order_id
LEFT JOIN score AS s ON s.order_id = o.order_id
GROUP BY c.customer_state
ORDER BY paid DESC NULLS LAST, state
LIMIT 5;
```

**The result, next to the naive query** (every table joined first, then grouped):

```
            model solution                        |          naive join
 state | orders | items |    paid    | avg_score  | orders | items |    paid    | avg_score
-------+--------+-------+------------+-----------+--------+-------+------------+----------
 SP    |  41746 | 47449 | 5998226.96 |      4.17  |  41374 | 49862 | 7649963.24 |      4.13
 RJ    |  12852 | 14579 | 2144379.69 |      3.88  |  12762 | 15425 | 2781238.85 |      3.81
 MG    |  11635 | 13129 | 1872257.26 |      4.14  |  11544 | 13718 | 2335417.96 |      4.09
 RS    |   5466 |  6235 |  890898.54 |      4.13  |   5432 |  6538 | 1155433.49 |      4.04
 PR    |   5045 |  5740 |  811156.38 |      4.18  |   4998 |  5988 | 1069785.29 |      4.11
```

Every column of the naive query is wrong, each in its own way: **paid** is 27.5% too high for SP (each payment added once per item and per review); **items** too high (each item counted once per payment); **orders** too low (the inner joins dropped the orders without items or payments); and even **avg_score** is pulled down, because orders with more items and payments stand on more rows. Over all states, the naive join makes 118,307 rows and 20,416,842.54 reais.

**The check:** the same steps over all states give 99,441 orders, 112,650 items and 16,008,872.12 paid: the three trusted totals of this phase.

**Edge cases to say out loud:** the one order without a payment (its `paid` is NULL, and `sum` skips it; `NULLS LAST` keeps such a state from the top of a DESC sort); the 768 orders without a review (left out of the average, on purpose); the 775 orders without items (counted, with 0 items); the 547 orders with several reviews (one score each).

**What it costs:** the model solution took 622 ms, the naive one 357 ms (medians of 7 runs). Right before fast; then, for a dashboard, store the result as a materialized view and refresh it on a schedule ('CTEs, subqueries and views').

**How we timed the queries:** each query was saved in its own file that starts with the psql command `\timing on` (print how long each command took), and run 7 times; the median is the 4th of the 7 sorted times:

```bash
for i in 1 2 3 4 5 6 7; do
  docker exec -i orbit-postgres psql -U orbit -d orbit < my_query.sql | grep Time
done
```

---

<!-- nav:start -->
**Previous:** [018 · Drill: count things with Python](018-drill-count-things-with-python.md) · **Next:** [020 · The first prediction](../phase-02-first-model/020-the-first-prediction.md) · [Phase 01: The shop's database](README.md) · [Roadmap](../../ROADMAP.md)

**Next milestone:** *Your first model predicts which orders will arrive late.* (The first model, end to end, in 3 iterations)
<!-- nav:end -->
