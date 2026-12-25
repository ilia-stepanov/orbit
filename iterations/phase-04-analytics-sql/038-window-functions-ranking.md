# 038 · Window functions: ranking

`DE` · `Build` · [Phase 04: Questions in SQL](README.md) · 30 minutes

**Goal:** find the top three sellers of every city in the shop, by revenue and by number of orders, and see on the real data when the choice between `ROW_NUMBER`, `RANK` and `DENSE_RANK` changes the answer; time the window function against the ways that phase 01 would have written the same question; and start the question library of this phase, a file of questions in plain English with the SQL that answers them, which a script checks against the database.

**You will learn:** what a window function is and how it differs from `GROUP BY`; what `OVER`, `PARTITION BY` and `ORDER BY` inside `OVER` do; how `ROW_NUMBER`, `RANK` and `DENSE_RANK` treat ties; the pattern "top N per group", and why `WHERE` cannot filter on a window function; what `QUALIFY` is in Snowflake, BigQuery and other databases, and how to write the same thing in PostgreSQL, which has no `QUALIFY`; how to find the N-th highest value; how to rank without window functions; and what the database does when you write `OVER (...)`.

**Words you need first:**

- **SQL and a query:** SQL is the language of databases; a query is a question written in it, `SELECT columns FROM table WHERE condition` ('SELECT and the order of execution').
- **GROUP BY and aggregate functions:** `GROUP BY seller_city` puts the rows with the same city into one group; `count`, `sum`, `avg` (the average) and `max` are **aggregate functions**: they turn the rows of a group into one value. `HAVING` keeps only some groups.
- **The logical order of execution:** the database applies the parts of a query in this order: `FROM`, `WHERE`, `GROUP BY`, `HAVING`, `SELECT`, `DISTINCT`, `ORDER BY`, `LIMIT` ('SELECT and the order of execution').
- **JOIN and self-join:** a join puts the rows of two tables side by side where a key matches; a self-join joins a table with itself under two names ('Joins and their traps').
- **CTE and subquery:** a CTE is a named step of a query, `WITH name AS (...)`, which the main query reads like a table; a subquery is a query in brackets inside another one; a **correlated** subquery uses the outer query's current row, so it runs once for every row ('CTEs, subqueries and views').
- **Query plan:** the list of steps PostgreSQL chooses to run a query; `EXPLAIN` prints it ('Indexes and query plans').
- **psql:** PostgreSQL's own tool for typing SQL, which runs inside the database's container ('Meet the data: load the shop into Postgres').

> **From Priya, head of the shop:** We want to give the three best sellers of every city a badge in the app, "Top seller in your city", for the money they earn and maybe also for the number of orders they serve. The last time someone made a list like this, a seller wrote to us, upset: she had exactly as many orders as the seller in third place, and got no badge. Before we send a single badge, I need the list for every city, and a clear rule for what happens when two sellers tie.

## How to use this page

Everything for this iteration is on this one page. Work from top to bottom, and do not look at the answers before you have answered.

| Step | What you do | Time |
|---|---|---|
| [Quiz before](#quiz-before) | Answer 10 questions about earlier iterations, then check them | 5 min |
| [Theory](#theory) | Read the ideas behind this iteration | 5 min |
| [Practice](#practice) | Keep rows with a window, compare three rankings, find the top three of every city, rank without window functions, measure, check the library | 10 min |
| [Quiz after](#quiz-after) | Answer 10 questions about what you did, then check them | 5 min |
| [Interview questions](#interview-questions) | Answer two out loud, then compare with the model answers | 5 min |
| [Finish](#finish) | Write down your scores and what you measured, and save your work | 2 min |
| [Answers](#answers) | All the answers, at the end of the page | |

## Quiz before

All 10 questions come back to what earlier iterations taught. Most are about the SQL of the phase 'The shop's database', which this iteration uses on every line: the order of execution, counting, joins, NULL, plans, subqueries and the top three without window functions. Two come from further back: how small an eval set may be, and why an exam question must never be shown to a model as an example. Each one is marked *review* with the iteration it comes from. Write your answer on the **Your answer** line under each question, or run `uv run python scripts/quiz.py 038` to answer by clicking. Answer all 10 first, and only then check them in [Answers: quiz before](#answers-quiz-before) at the end of this page.

A few words used below: a **table** holds data in rows (records) and columns (kinds of values); a **query** is a question written in SQL, the language of databases; **NULL** is the database's mark for "no value here".

**1.** *(review: 'SELECT and the order of execution')* `SELECT seller_id FROM order_items WHERE count(*) > 10 GROUP BY seller_id;` fails with `aggregate functions are not allowed in WHERE`. (An **aggregate function**, such as `count`, turns the rows of a group into one value.) Why?

- A. `count(*)` may only be used in `SELECT`
- B. `WHERE` cannot compare numbers
- C. `GROUP BY` must come before `WHERE` in the text of the query
- D. `WHERE` is applied to single rows before `GROUP BY` makes the groups, so there is no count yet; a test on a group belongs in `HAVING`

**Your answer:**

**2.** *(review: 'SELECT and the order of execution')* A seller has three items in one order and one item in another order. What does `count(DISTINCT order_id)` give for this seller, over its rows of `order_items`?

- A. 2
- B. 3
- C. 4
- D. It depends on the order in which the rows are stored

**Your answer:**

**3.** *(review: 'Thinking models and choosing a model')* An **eval set** (your own small set of test questions) has 8 hard questions, and each is asked 3 times. By how much does the score move when one answer more is right?

- A. 1 percentage point
- B. About 4 percentage points (1 of 24 answers)
- C. 12.5 percentage points
- D. 33 percentage points

**Your answer:**

**4.** *(review: 'NULL: the value that is not there')* `a LEFT JOIN b` keeps a row of `a` that has no partner in `b`, with NULL in every column of `b`. For that row, `count(*)` gives 1. What does `count(b.seller_id)` give?

- A. 1, the same as `count(*)`
- B. 0: `count(column)` counts only the rows where that column is not NULL
- C. NULL
- D. An error, because the column is NULL

**Your answer:**

**5.** *(review: 'Indexes and query plans')* `EXPLAIN` prints a plan as a tree of steps, each step indented under the step that uses its rows. Where does the work start?

- A. At the most indented steps at the bottom, such as `Seq Scan on order_items`: they read the tables, and each step above uses the rows of the steps under it
- B. At the first line, which reads the tables
- C. At the step with the highest cost
- D. All steps start at the same time, in any order

**Your answer:**

**6.** *(review: 'Joins and their traps')* What is the **grain** of the table `order_items` (what one of its rows stands for)?

- A. One order
- B. One seller
- C. One product
- D. One item of one order: an order with three items has three rows

**Your answer:**

**7.** *(review: 'Review: SQL basics')* The top three of every group without window functions follows one rule. Which one?

- A. A row is in the top three of its group if fewer than 3 rows of the same group beat it
- B. A row is in the top three if its value is above the group's average
- C. Sort the whole table and keep the first 3 rows
- D. A row is in the top three if exactly 3 rows of its group beat it

**Your answer:**

**8.** *(review: 'CTEs, subqueries and views')* In `SELECT count(*) FROM order_items WHERE price > (SELECT avg(price) FROM order_items)`, how many times does the subquery in brackets run?

- A. Once for every item, 112,650 times
- B. Twice: once to count and once to compare
- C. Once: it does not use the outer row, so its one value (120.65) serves every row
- D. It never runs, because PostgreSQL knows the average

**Your answer:**

**9.** *(review: 'Drill: count things with Python')* To compare every seller of São Paulo with every other seller of São Paulo, there are 694 sellers. How does the number of comparisons grow, in **big O** notation (how the work grows with the size n)?

- A. O(n): 694 comparisons
- B. O(log n): about 10 comparisons
- C. O(n log n): about 6,500 comparisons
- D. O(n²): 694 × 694 = 481,636 comparisons

**Your answer:**

**10.** *(review: 'Prompting techniques')* The questions of a library will later be split in two: some are shown to a model as solved examples (**few-shot** examples), the others are its exam. Why must no exam question also be an example?

- A. A model can read only five examples
- B. Examples make the prompt too long
- C. A model tested on an example it was shown gets a free right answer, and the score lies; this is called leakage
- D. Exam questions must be in another language

**Your answer:**

**Done?** Check yourself in [Answers: quiz before](#answers-quiz-before), then come back and read the theory.

## Theory

What a window function is, how the three ranking functions treat ties, how to keep the top three of every group, and what all this costs. Every new word is explained the first time it appears. In this phase, **revenue** means the sum of the prices of a seller's items, over all orders, without delivery costs (the same definition as in phase 01), and a **city** is a city name together with its state.

### 1. GROUP BY squashes, a window looks

`GROUP BY` puts the rows of a group together and turns them into **one** row. Asked "how many sellers does each city have?", it answers with 636 rows, one per city, and the 3,095 single sellers are gone from the answer.

A **window function** looks at a group of rows too, but it writes its answer into **every** row of the group, and keeps all the rows. Think of a class test. `GROUP BY` gives the head teacher one sheet with one line per class: "class 7B, average 14". A window function writes the class average on every student's own paper: "your mark 17, class average 14". Nobody's paper disappears.

A function becomes a window function when `OVER (...)` follows it. Inside the brackets, `PARTITION BY` says how to split the rows into groups; each row sees only the rows of its own group, called its **window**:

```sql
SELECT seller_id, seller_city, seller_state,
       count(*) OVER (PARTITION BY seller_state, seller_city) AS sellers_in_city
FROM sellers;
```

This returns all 3,095 sellers, and next to each one the number of sellers in its city: 694 next to every seller of São Paulo. The same functions as in `GROUP BY` work this way (`count`, `sum`, `avg`, `max`), and there are functions that exist only as window functions, such as the three ranking functions of part 2.

An example from the shop: the six sellers of Ubá, a town in the state of Minas Gerais (MG), with their revenue next to the average and the best revenue of their town:

| seller | revenue | city_average | city_best |
|---|---|---|---|
| 31344c16 | 9,615.70 | 6,762.15 | 9,615.70 |
| b92e3c8f | 8,231.09 | 6,762.15 | 9,615.70 |
| 1da366ca | 6,917.59 | 6,762.15 | 9,615.70 |
| ... | | | |

(We show only the first 8 of the 32 letters of a `seller_id`.) The columns come from `avg(revenue) OVER city` and `max(revenue) OVER city`, where `WINDOW city AS (PARTITION BY seller_state, seller_city)` at the end of the query gives the window a name, so that several functions can share it.

**What is a city?** Why `PARTITION BY seller_state, seller_city` and not only the city? The sellers write 611 different city names, but these make 636 different pairs of state and city: 23 names stand in more than one state. "rio de janeiro" has 93 sellers in the state RJ, where the big city is, 2 in SP and 1 in RN: a typing mistake of the seller, or a small place with the same name. Grouped by the name alone, they would compete as one city.

### 2. Numbering the rows: ROW_NUMBER, RANK and DENSE_RANK

A ranking needs an order. `ORDER BY` **inside** `OVER (...)` says in which order the function walks through the rows of each group; for a ranking, it is the order of the places: `OVER (PARTITION BY seller_state, seller_city ORDER BY orders DESC)` means "in each city, the most orders first". Three functions then give each row its place. They differ only when two rows **tie**, that is, have the same value in the `ORDER BY` columns.

Think of a race in which two runners cross the line together, second. At the Olympics both get silver, and the next runner is fourth: there is no third place. That is `RANK`. In a school list of "the best three marks", the next mark down is the third best: that is `DENSE_RANK`. And a numbered queue at a ticket desk gives everyone a different number, even two people who arrived together: that is `ROW_NUMBER`.

The sellers of Ubá by number of orders (an order with several items of the same seller counts once):

| seller | orders | ROW_NUMBER | RANK | DENSE_RANK |
|---|---|---|---|---|
| b92e3c8f | 62 | 1 | 1 | 1 |
| 1da366ca | 43 | 2 | 2 | 2 |
| 31344c16 | 43 | 3 | 2 | 2 |
| 11305281 | 35 | 4 | 4 | 3 |
| cfa5ab0e | 16 | 5 | 5 | 4 |

- **`ROW_NUMBER()`** gives 1, 2, 3, 4, 5: every row its own number, ties or not.
- **`RANK()`** gives tied rows the same place and skips the places they use up: 1, 2, 2, 4. Read it as "1 plus the number of rows that come strictly before me". The seller with 35 orders has 3 sellers before him (62, 43, 43), so 1 + 3 = **4**.
- **`DENSE_RANK()`** gives tied rows the same place and skips nothing: 1, 2, 2, 3. Read it as "1 plus the number of **different** values strictly before me". Before 35 come two different values (62 and 43), so 1 + 2 = **3**.

**Who gets number 2 from `ROW_NUMBER`?** The two sellers with 43 orders are equal for `ORDER BY orders DESC`, so either order is correct, and the database keeps whichever row it meets first. We tried it in Brasília, where two sellers have 87 orders each: the same window gave seller `bd0389da` place 3 when the rows reached it in one order, and seller `f3b80352` place 3 when they arrived in another. Nothing changed but the order of arrival. The fix is a **tie-breaker**: a column that is different in every row, added at the end of `ORDER BY`, such as `ORDER BY orders DESC, seller_id`. Then the order is fully decided, on every run. (The phase 'The shop's database' added a tie-breaker to `ORDER BY ... LIMIT` for the same reason.) `RANK` and `DENSE_RANK` need no tie-breaker: they give tied rows the same place on purpose. But they compare **every** column of their `ORDER BY`, so with `seller_id` in it no two sellers would ever tie again.

### 3. Top N per group, and why WHERE cannot do it

"The three best sellers of every city" is the pattern called **top N per group**, the most common task of SQL interviews. The natural first try fails:

```sql
SELECT seller_id FROM sellers
WHERE row_number() OVER (PARTITION BY seller_state, seller_city ORDER BY seller_id) <= 3;
-- ERROR:  window functions are not allowed in WHERE
```

The reason is the order of execution. Window functions are computed after `FROM`, `WHERE`, `GROUP BY` and `HAVING`, at the moment of `SELECT`, and before `DISTINCT`, `ORDER BY` and `LIMIT`:

```
FROM → WHERE → GROUP BY → HAVING → window functions → SELECT → DISTINCT → ORDER BY → LIMIT
```

`WHERE` decides which rows exist before any place has been given, so it cannot ask for a place. (It also means that `WHERE` changes the window: a seller removed by `WHERE` is not counted in anyone's place.) The way out is to give the places in one step and keep the best ones in the next, with a CTE or a subquery in `FROM`:

```sql
WITH seller_revenue AS (              -- step 1: one row per seller with its revenue
    SELECT s.seller_id, s.seller_city, s.seller_state, sum(i.price) AS revenue
    FROM sellers AS s
    JOIN order_items AS i ON i.seller_id = s.seller_id
    GROUP BY s.seller_id, s.seller_city, s.seller_state
),
ranked AS (                           -- step 2: the place of each seller in its city
    SELECT *, rank() OVER (PARTITION BY seller_state, seller_city
                           ORDER BY revenue DESC) AS place
    FROM seller_revenue
)
SELECT seller_state, seller_city, seller_id, revenue, place
FROM ranked
WHERE place <= 3                      -- step 3: now the place exists, and WHERE can use it
ORDER BY seller_state, seller_city, place, seller_id;
```

It returns 1,083 sellers from 636 cities. In São Paulo the top three earned 141,745.53, 138,968.55 and 135,171.70 reais.

**QUALIFY.** Several databases have a clause that saves this extra step: **`QUALIFY`**, which filters on a window function. Snowflake's documentation describes it in one sentence: "QUALIFY does with window functions what HAVING does with aggregate functions and GROUP BY clauses." In Snowflake, BigQuery, Databricks, DuckDB and ClickHouse the whole query above can end in one step:

```sql
-- Snowflake, BigQuery, Databricks, DuckDB, ClickHouse (NOT PostgreSQL)
SELECT seller_state, seller_city, seller_id, revenue
FROM seller_revenue
QUALIFY rank() OVER (PARTITION BY seller_state, seller_city ORDER BY revenue DESC) <= 3;
```

Their documentation places `QUALIFY` in the order of execution right after the window functions, as `HAVING` comes right after `GROUP BY`. BigQuery, Databricks and ClickHouse refuse a `QUALIFY` without any window function in the query. PostgreSQL has no `QUALIFY`: we tried it on our PostgreSQL 19, and it answered `syntax error at or near "row_number"`. In PostgreSQL, the CTE or subquery above **is** the way, and it costs nothing extra: the planner runs it as one query (part 6).

**Top N of the whole table, with ties.** For one list without groups ("the three states with the fewest sellers"), `LIMIT 3` cuts the list after three rows, even in the middle of a tie: five states have exactly one seller, and `LIMIT 3` showed three of them, chosen by luck. PostgreSQL also has `FETCH FIRST 3 ROWS WITH TIES`, which keeps every row that ties with the third one: it returned all five. That works only for the whole answer, not inside each group.

### 4. Ties change the answer

Which function should Priya's badge use? We counted, on the real shop, how many sellers each function puts on places 1 to 3 of their city:

| Ranked by | ROW_NUMBER keeps | RANK keeps | DENSE_RANK keeps |
|---|---|---|---|
| revenue | 1,083 | 1,083 | 1,083 |
| number of orders | 1,083 | 1,095 | 1,100 |

By **revenue** the three agree. Revenues in reais with cents rarely tie: the shop has 26 cases of two or more sellers of one city with the same revenue, and the highest of them is at place 19 (in Goiânia, two sellers with 120.00 each), far from the top three. By **number of orders**, a small whole number, ties are common: `RANK` keeps more than three sellers in 11 cities, `DENSE_RANK` in 16. In Niterói three sellers share place 3 with 7 orders each, so `RANK` keeps five sellers there; in Brasília two share place 3 with 87 orders, and `ROW_NUMBER` silently drops one of them. That is exactly the seller who wrote to Priya.

So the choice of function is a **business rule**, not a detail of SQL:

| Priya's rule | Function |
|---|---|
| "Exactly three badges per city; a tie is decided by a second rule (more revenue, then the older account...)" | `ROW_NUMBER`, with every tie-breaker written in `ORDER BY` |
| "Everyone who did as well as the third seller gets a badge" | `RANK <= 3` |
| "Everyone with one of the three best results" (three different order counts) | `DENSE_RANK <= 3` |

Two more facts change the count. "Top three" does not mean three rows per city: 369 cities have one seller and 87 have two, so even `ROW_NUMBER` gives 369 + 2 × 87 + 3 × 180 = 1,083 rows for 636 cities. And the city must be the pair of state and city: with `PARTITION BY seller_city` alone, the three places called "rio de janeiro" become one group, and the answer has 21 rows fewer (1,062).

### 5. The N-th highest value, and ranking without window functions

**The N-th highest.** "The second highest salary in each department" is a classic of interviews; on the shop it is "the second highest seller revenue in each state". It is a top-N question that keeps only place N, and it needs `DENSE_RANK`, because "the second highest value" means the second **different** value: if two sellers tie for first, the second highest is the next amount below them.

```sql
SELECT seller_state, revenue
FROM (SELECT seller_state, revenue,
             dense_rank() OVER (PARTITION BY seller_state ORDER BY revenue DESC) AS place
      FROM seller_revenue) AS ranked
WHERE place = 2;
```

It returns 18 rows for 23 states: five states (AC, AM, MA, PA and PI) have only one seller, so they have no second value. For the whole shop there are two more ways, and all three gave 222,776.05: `SELECT DISTINCT revenue ... ORDER BY revenue DESC OFFSET 1 LIMIT 1` (sort the different values, skip one, take one; `OFFSET n` skips the first n rows), and `max(revenue) WHERE revenue < (SELECT max(revenue) ...)` (the largest value below the largest). Interviewers often add: "return NULL when there is no second value". A query that filters on the place returns **no row**; the same query written in brackets as one value returns NULL. For the state AC it gave NULL.

**Without window functions.** Interviewers also ask for a ranking without `RANK()`, to see whether you can think in sets, and MySQL had no window functions before version 8.0. 'Review: SQL basics' showed the rule: a row is in the top three of its group if **fewer than 3 rows of the same group beat it**. "Beat" decides which ranking you get:

| "b beats a" means | Same as |
|---|---|
| `b.revenue > a.revenue` (and `count(*) < 3`) | `RANK() <= 3`, because RANK is 1 + the number of rows strictly before |
| the same, counting `count(DISTINCT b.revenue) < 3` | `DENSE_RANK() <= 3` |
| `b.revenue > a.revenue OR (b.revenue = a.revenue AND b.seller_id < a.seller_id)` | `ROW_NUMBER() <= 3` with the tie-breaker `seller_id` |

Written as a correlated subquery, `WHERE (SELECT count(*) FROM seller_revenue AS b WHERE b.seller_state = a.seller_state AND b.seller_city = a.seller_city AND b.revenue > a.revenue) < 3`; written as a self-join, every seller `a` is joined with the sellers `b` of its city that earned more, and `GROUP BY a.seller_id HAVING count(b.seller_id) < 3` keeps those with fewer than three. Both kept exactly the same 1,083 sellers as `RANK`: we checked with `EXCEPT` (the rows of one query that are not in the other) in both directions, 0 and 0.

### 6. What the database does with OVER, and what it costs

The paper of this phase, by Viktor Leis and others (2015), describes how databases compute a window function. The idea: **sort once, then walk once**. PostgreSQL sorts the rows by the `PARTITION BY` columns and then by the `ORDER BY` columns, so that each city's sellers lie together, best first. Then a step called `WindowAgg` walks down the sorted rows and counts: place 1, place 2, and back to 1 when the city changes. Our plan, read from the bottom up:

```
WindowAgg
  Window: w1 AS (PARTITION BY seller_state, seller_city ORDER BY revenue ROWS UNBOUNDED PRECEDING)
  Run Condition: (rank() OVER w1 <= 3)
  ->  Sort
        Sort Key: seller_state, seller_city, revenue DESC
        ->  Subquery Scan on seller_revenue
              ->  Finalize HashAggregate    (the revenue of each seller)
```

The line **`Run Condition`** shows that PostgreSQL noticed the `place <= 3` of the outer step: once a city's place goes over 3, it stops handing on that city's rows. (The words `ROWS UNBOUNDED PRECEDING` describe the window's **frame**, which 'Window functions: running totals' explains; a ranking does not depend on it.)

How much work is that? Sorting n rows takes about n × log₂ n comparisons. Read it as "n times the number of times you can halve n before reaching 1". With n = 3,095 sellers, log₂ 3,095 ≈ 11.6, so about 3,095 × 11.6 ≈ 36,000 comparisons, plus one walk over 3,095 rows. The ways without window functions compare **pairs** of sellers. The correlated subquery reads all 3,095 stored rows of the CTE once for each of the 3,095 sellers: 3,095 × 3,095 ≈ 9.6 million checks, because the stored rows have no index to jump to one city. The self-join is smarter: PostgreSQL sorts both sides by state and city and pairs each seller only with the sellers of its own city (a **merge join**), 540,417 pairs, of which 481,636 come from São Paulo alone (694 × 694). We timed all of them on the real shop, each counting the sellers it keeps (medians of 7 runs, 3 for the slowest):

| Way | Time | Compared with the window |
|---|---|---|
| window function `rank()` | 43.5 ms | 1 |
| self-join, then `GROUP BY` and `HAVING` | 193.4 ms | 4 times |
| correlated subquery, revenue stored once in a CTE | 1,484.6 ms | 34 times |
| correlated subquery, revenue computed again inside it | 46,935.5 ms | 1,079 times |

The last line is the way phase 01 would write it without thinking: the revenue of the other sellers as a subquery **inside** the correlated subquery. Then every one of the 3,095 runs adds up the items again, reading all 112,650 of them: about 349 million rows read, the same disaster as the correlated subquery of 'CTEs, subqueries and views'. All four kept the same 1,083 sellers. Window functions are not only shorter to write; they turn a question about pairs into one sort.

### 7. The question library

The phase 'Questions in SQL' collects every question it answers, in plain English, next to its verified SQL. This iteration starts that library. Each iteration saves its questions in a file `library.sql` in its folder under `sql/`. One entry looks like this:

```sql
-- name: top3_sellers_by_revenue_per_city
-- question: Who are the three sellers with the highest revenue in each city? Sellers with
--   the same revenue share a place.
-- rows: 1083
WITH seller_revenue AS ( ... )
...
ORDER BY seller_state, seller_city, place, seller_id;
```

The **name** is unique in the whole library; the **question** is what a manager would ask; **rows** is the number of rows of the right answer, checked once by hand; then comes the query. The new module `orbit.data.question_library` reads every `sql/*/library.sql`, runs each query, and compares its number of rows with the number written in the entry. It runs each query in a **read-only transaction** (one in which the database refuses every change; a `DELETE` there failed with `cannot execute DELETE in a read-only transaction`) with a time limit (a query that runs too long is stopped with `canceling statement due to statement timeout`), so the library can never damage the shop or hang. Later, in the phase on text-to-SQL, the assistant writes SQL for these questions, and a query passes when its result is the same as the result of the verified one. That is why the queries of the library end with an `ORDER BY` that fixes the order of their rows, with tie-breakers wherever the question allows one.

### Key terms

| Term | Meaning |
|---|---|
| **Window function** | A function that looks at a group of rows and writes its answer into every row, instead of squashing the group into one row |
| **OVER** | The clause after a function that makes it a window function and says which rows it looks at: OVER (PARTITION BY ... ORDER BY ...) |
| **Window** | The rows that a window function sees for the current row: by default, all the rows of its partition |
| **PARTITION BY** | Inside OVER: splits the rows into groups; each row sees only the rows of its own group |
| **ORDER BY inside OVER** | The order in which a window function walks through the rows of each group; for a ranking, the order of the places |
| **WINDOW clause** | WINDOW name AS (...) at the end of a query gives a window a name that several functions can share |
| **ROW_NUMBER** | Numbers the rows of each group 1, 2, 3, ... ; every row gets its own number, even when rows tie |
| **RANK** | Tied rows share a place and the next places are skipped: 1, 2, 2, 4; equals 1 + the number of rows strictly before |
| **DENSE_RANK** | Tied rows share a place and no place is skipped: 1, 2, 2, 3; equals 1 + the number of different values strictly before |
| **Tie** | Two rows with the same values in the ORDER BY columns |
| **Tie-breaker** | A column that is different in every row, added at the end of ORDER BY, so that the order is the same on every run |
| **Top N per group** | The N best rows inside every group, such as the three best sellers of every city: rank in one step, keep place <= N in the next |
| **QUALIFY** | A clause of Snowflake, BigQuery, Databricks, DuckDB and ClickHouse that filters on a window function, as HAVING filters on groups; PostgreSQL has none |
| **FETCH FIRST n ROWS WITH TIES** | Keeps the first n rows of the whole answer and every row that ties with the last of them |
| **N-th highest value** | The value at place N of DENSE_RANK; a group with fewer than N different values has none |
| **OFFSET** | Skips the first n rows of the answer, after ORDER BY |
| **WindowAgg** | The step of a PostgreSQL plan that computes window functions by walking over rows sorted by partition and order |
| **Run Condition** | A line under WindowAgg: PostgreSQL saw a filter such as place <= 3 and stops handing on a group's rows once it is false |
| **Question library** | This phase's file of questions in plain English, each with its verified SQL and the number of rows of its answer |
| **Read-only transaction** | A transaction started with SET TRANSACTION READ ONLY, in which the database refuses every change |

### Common mistakes

- Writing the window function in `WHERE`. Window functions are computed after `WHERE`; give the places in a CTE or subquery and filter outside.
- Writing `QUALIFY` in PostgreSQL. It is a clause of other databases; PostgreSQL 19 answers with a syntax error.
- `ROW_NUMBER` without a tie-breaker. The number of tied rows depends on the order in which they arrive, and can change from one run to the next.
- Putting the tie-breaker into the `ORDER BY` of `RANK` or `DENSE_RANK`: then nothing ties, and they behave like `ROW_NUMBER`.
- Choosing the ranking function without asking how ties should count. "Top three" can be 1,083, 1,095 or 1,100 sellers; ask, and write the rule down.
- Grouping by a name that is not unique, such as a city name without its state: different places become one group (1,062 rows instead of 1,083).
- Expecting three rows per group. A group with fewer rows returns what it has; a group with ties may return more.
- `RANK` for "the second highest value": with a tie for first, no row has place 2. Use `DENSE_RANK`.
- `ORDER BY revenue DESC` on a column that can be NULL: in PostgreSQL, NULLs come first in a descending order, so "no value" would win place 1. Add `NULLS LAST`.
- `LIMIT 3` for "the three smallest", when the third value ties: which rows you get is luck. Use `FETCH FIRST 3 ROWS WITH TIES`, or a tie-breaker.
- Computing the inner value again inside a correlated subquery: 47 seconds instead of 44 milliseconds.

### Read more

- PostgreSQL docs, [*Window Functions* (tutorial)](https://www.postgresql.org/docs/current/tutorial-window.html) and [*Window Functions* (the list of functions)](https://www.postgresql.org/docs/current/functions-window.html).
- PostgreSQL docs, [*SELECT*](https://www.postgresql.org/docs/current/sql-select.html): the `WINDOW` clause and `FETCH FIRST ... WITH TIES`.
- Snowflake docs, [*QUALIFY*](https://docs.snowflake.com/en/sql-reference/constructs/qualify); BigQuery docs, [*Query syntax*](https://cloud.google.com/bigquery/docs/reference/standard-sql/query-syntax) (look for "QUALIFY clause"); DuckDB docs, [*QUALIFY Clause*](https://duckdb.org/docs/stable/sql/query_syntax/qualify).
- Viktor Leis, Kan Kundhikanjana, Alfons Kemper and Thomas Neumann, [*Efficient Processing of Window Functions in Analytical SQL Queries*](https://www.vldb.org/pvldb/vol8/p1058-leis.pdf), VLDB 2015: the paper of this phase.

## Practice

Everything runs in one **terminal** (the text window where you type commands), in the project folder: `cd ~/orbit`, with the database running (`docker compose -f infra/docker-compose.yml ps` says `healthy`). No graphics card is needed.

The SQL of this iteration is in the folder [`sql/038-window-functions-ranking/`](../../sql/038-window-functions-ranking/). Every file starts with a comment that says how to run it, what it does and the words it uses. They all run the same way: **psql** (PostgreSQL's tool for SQL) inside the container reads the file from this computer:

```bash
docker exec -i orbit-postgres psql -U orbit -d orbit < sql/038-window-functions-ranking/FILE.sql
```

(`docker exec -i` runs a command inside the container `orbit-postgres` and passes it what comes after `<`, the file; `-U orbit` is the user, `-d orbit` the database.)

**What stays in the database after this practice:** nothing. Every file and script only reads.

### 1. A window keeps the rows (2 min)

[`01_keep_the_rows.sql`](../../sql/038-window-functions-ranking/01_keep_the_rows.sql) counts the sellers of each city twice: with `GROUP BY` (one row per city) and with a **window function** (`count(*) OVER (PARTITION BY ...)`: every seller keeps its row, with the count of its city next to it). Then it shows the city names that stand in several states, and the sellers of Ubá next to their town's average.

```bash
docker exec -i orbit-postgres psql -U orbit -d orbit < sql/038-window-functions-ranking/01_keep_the_rows.sql
```

What to look at: `rows_after_window` is 3,095, the number of sellers, and `rows_after_group_by` is 636. The city names are 611, the pairs of state and city 636, and "rio de janeiro" has sellers in RJ (93), SP (2) and RN (1). In Ubá, every row shows the same `city_average` (6,762.15) and `city_best` (9,615.70): the window wrote the answer of the group into each row.

### 2. Three ways to give places (2 min)

[`02_three_rankings.sql`](../../sql/038-window-functions-ranking/02_three_rankings.sql) puts `ROW_NUMBER`, `RANK` and `DENSE_RANK` side by side for the sellers of Brasília, Niterói and Ubá, by number of orders, and then runs the same `ROW_NUMBER` twice with the rows arriving in a different order.

```bash
docker exec -i orbit-postgres psql -U orbit -d orbit < sql/038-window-functions-ranking/02_three_rankings.sql
```

What we got: in Ubá 1, 2, 2, 4 from `RANK` and 1, 2, 2, 3 from `DENSE_RANK`; in Niterói three sellers with 7 orders all get `rank` 3, and the next one gets 6. In part 2, run A gives place 3 to `bd0389da` and run B to `f3b80352`: the same window, the same data, another number 3. Part 3 adds the **tie-breaker** `seller_id` (a column that is different for every seller) and the places stop depending on luck.

### 3. The top three of every city (2 min)

[`03_top_three_per_city.sql`](../../sql/038-window-functions-ranking/03_top_three_per_city.sql) answers Priya's ticket. Two of its queries **fail on purpose**; psql prints their errors and goes on.

```bash
docker exec -i orbit-postgres psql -U orbit -d orbit < sql/038-window-functions-ranking/03_top_three_per_city.sql
```

What to look at, in the order it prints:

- Part 1, the answer for three cities (the full answer, 1,083 rows from 636 cities, is counted under it).
- Part 2, the two errors: `window functions are not allowed in WHERE`, and `syntax error at or near "row_number"` for **`QUALIFY`** (a clause that filters on a window function in Snowflake, BigQuery and others, but not in PostgreSQL).
- Part 3, the table of the theory: by revenue 1,083 / 1,083 / 1,083, by orders 1,083 / 1,095 / 1,100; and the cities with 1, 2, and 3 or more sellers: 369, 87, 180.
- Part 4, the trap of the city name: 1,083 rows with state and city, 1,062 with the name alone.
- Part 5, `LIMIT 3` shows three of the five states with one seller, `FETCH FIRST 3 ROWS WITH TIES` all five.
- Part 6, the plan: `Sort` by state, city and revenue, then `WindowAgg` with the line `Run Condition: (rank() OVER w1 <= 3)`.

### 4. The N-th highest, and ranking without RANK (2 min)

[`04_nth_and_without_rank.sql`](../../sql/038-window-functions-ranking/04_nth_and_without_rank.sql) finds the second highest seller revenue per state and for the whole shop, then the top three per city without window functions: with a **correlated subquery** (a subquery that uses the outer row, so it runs once per seller) and with a **self-join** (the step `seller_revenue` joined with itself). Part 4 is the slow way and takes about 40 seconds: read the file while it runs.

```bash
docker exec -i orbit-postgres psql -U orbit -d orbit < sql/038-window-functions-ranking/04_nth_and_without_rank.sql
```

What we got: the second highest per state starts with SP 200,472.92 and RJ 114,774.50; for the whole shop the three ways agree on 222,776.05; for the state AC, which has one seller, the answer is empty (NULL). Parts 3a, 3b and 4 each keep 1,083 sellers, and part 5 prints `only_in_rank 0` and `only_in_subquery 0`: the correlated subquery and `RANK` keep exactly the same sellers.

### 5. Measure, and check the library (2 min)

Three commands. The first times the four ways of the theory, the second checks every question of the library, the third runs the tests:

```bash
uv run python sql/038-window-functions-ranking/time_queries.py
uv run python -m orbit.data.question_library
uv run pytest tests/test_question_library.py
```

[`time_queries.py`](../../sql/038-window-functions-ranking/time_queries.py) reads the queries marked `-- query: name` in the SQL files, runs each once to warm up and then 7 times (3 for the slowest), and prints the **median** (the middle value of the sorted times, which one slow run hardly moves: other programs use the same server). It takes about three minutes. Ours:

```
Medians of 7 runs (3 for the recomputed one):
  window function rank()                             43.5 ms   1,083 sellers kept
  self-join, then GROUP BY and HAVING               193.4 ms   1,083 sellers kept
  correlated subquery, revenue stored once         1484.6 ms   1,083 sellers kept
  correlated subquery, revenue recomputed         46935.5 ms   1,083 sellers kept
  self-join, then GROUP BY and HAVING                 4 times the window's time
  correlated subquery, revenue stored once           34 times the window's time
  correlated subquery, revenue recomputed          1079 times the window's time
Plan of the window query has a Run Condition: True
```

We ran it three times: the window took 43.5 to 54.3 ms, the self-join 193 to 213 ms, the correlated subquery over the stored CTE 1.48 to 1.67 s, and the recomputed one 44.9 to 47.9 s; the window stayed 4, 28 to 34, and 881 to 1,079 times faster than the other three ways. Yours will differ a little: other programs use the same server.

[`question_library.py`](../../src/orbit/data/question_library.py) (in `src/orbit/data/`, the part of Orbit that brings data in) reads every `sql/*/library.sql`. This iteration's [`library.sql`](../../sql/038-window-functions-ranking/library.sql) holds eight questions: the top three per city by revenue and by orders with each kind of tie, the second highest revenue per state and in the whole shop, the best-selling category in each customer state, and the states with the fewest sellers. For each one it prints `OK` or `FAIL`, the rows and the time:

```
OK    top3_sellers_by_revenue_per_city              1083 rows, 57.5 ms
OK    top3_sellers_by_orders_per_city               1095 rows, 277.3 ms
OK    sellers_with_top3_order_counts_per_city       1100 rows, 255.6 ms
...
OK    states_with_fewest_sellers                    5 rows, 1.9 ms
```

If other iterations of the phase already saved their own `library.sql`, their questions appear too. To see one answer as a table: `uv run python -m orbit.data.question_library --show second_highest_seller_revenue_per_state`. [`tests/test_question_library.py`](../../tests/test_question_library.py) checks without a database that the library files are read correctly (and that a broken entry is refused); its last two tests run the library and compare PostgreSQL's three rankings with the ones of **pandas** (a Python library for tables, whose `rank(method="first")`, `"min"` and `"dense"` do the same jobs), and are skipped when the database is not running.

### What you built

- The question library of the phase: the format of `library.sql`, eight verified questions about rankings in [`sql/038-window-functions-ranking/library.sql`](../../sql/038-window-functions-ranking/library.sql), and the module that reads and checks every library file, read-only and with a time limit: [`src/orbit/data/question_library.py`](../../src/orbit/data/question_library.py)
- Four practice files on window functions, rankings, ties, top N per group, the N-th highest and ranking without window functions, and a timing script: [`sql/038-window-functions-ranking/`](../../sql/038-window-functions-ranking/)
- Tests: [`tests/test_question_library.py`](../../tests/test_question_library.py)

**For the assistant:** questions about "the best N of each group" are answered with a window function in a CTE and a filter on the place outside it, never with `QUALIFY` (PostgreSQL has none). Ask, or state, how ties count. The library's questions and queries are in `sql/*/library.sql`; `load_library()` returns them.

## Quiz after

These questions are about what you built and saw. Write your answer on the **Your answer** line under each question. Answer all 10 first, and only then check them in [Answers: quiz after](#answers-quiz-after) at the end of this page.

Reminder: a **window function** looks at a group of rows and writes its answer into every row (`function() OVER (PARTITION BY ... ORDER BY ...)`); `ROW_NUMBER` gives every row its own number, `RANK` lets tied rows share a place and skips the next places, `DENSE_RANK` shares without skipping.

**1.** `count(*) OVER (PARTITION BY seller_state, seller_city)` returned 3,095 rows; `GROUP BY seller_state, seller_city` returned 636. Why the difference?

- A. The window function counted every seller twice
- B. GROUP BY left out the cities with one seller
- C. The window function ignores PARTITION BY when there is no ORDER BY
- D. GROUP BY turns each city into one row; the window function keeps every seller's row and writes its city's count into it

**Your answer:**

**2.** The sellers of Ubá have 62, 43, 43, 35 and 16 orders. How many sellers does "place <= 3" keep with RANK, and how many with DENSE_RANK?

- A. 3 and 3
- B. 3 with RANK (places 1, 2, 2; the next is 4) and 4 with DENSE_RANK (places 1, 2, 2, 3)
- C. 4 and 3
- D. 5 and 5

**Your answer:**

**3.** "The second highest seller revenue in each state" uses `DENSE_RANK() ... = 2`. Why DENSE_RANK?

- A. "The second highest value" means the second different value: with a tie for first, RANK would have no place 2 at all, and ROW_NUMBER would return one of the tied first ones
- B. DENSE_RANK is the only ranking function that accepts PARTITION BY
- C. DENSE_RANK is faster than RANK
- D. RANK cannot sort in descending order

**Your answer:**

**4.** `WHERE row_number() OVER (...) <= 3` failed with `window functions are not allowed in WHERE`. Why, and what is the fix in PostgreSQL?

- A. ROW_NUMBER needs an ORDER BY; adding one fixes it
- B. PostgreSQL allows window functions only in HAVING
- C. Window functions are computed after WHERE, so WHERE cannot see them; compute the place in a CTE or subquery and filter on it outside
- D. The window must be named with WINDOW first

**Your answer:**

**5.** The same filter written with `QUALIFY` gave `syntax error at or near "row_number"`. What is QUALIFY?

- A. A PostgreSQL clause that must come before WHERE
- B. A clause of Snowflake, BigQuery, Databricks, DuckDB and ClickHouse that filters on window functions, as HAVING filters on groups; PostgreSQL does not have it
- C. A function that checks whether a query is correct
- D. The old name of DENSE_RANK

**Your answer:**

**6.** In Brasília two sellers have 87 orders. `row_number() OVER (ORDER BY orders DESC)` gave place 3 to one of them in run A and to the other in run B, on the same data. What happened, and what fixes it?

- A. One of the runs read old data; a transaction fixes it
- B. The two are equal for that ORDER BY, so the database keeps whichever arrives first; a tie-breaker such as seller_id at the end of ORDER BY fixes the order
- C. ROW_NUMBER is random by design; use RAND to make it stable
- D. Run B had a different PARTITION BY

**Your answer:**

**7.** By revenue, ROW_NUMBER, RANK and DENSE_RANK all kept 1,083 sellers; by number of orders, 1,083, 1,095 and 1,100. Why do ties matter for orders and not for revenue?

- A. Revenue is computed with a window function, orders with GROUP BY
- B. RANK ignores ties in money columns
- C. There are more cities when sellers are ranked by orders
- D. Revenues in reais with cents almost never tie (the first tie is at place 19), while order counts are small whole numbers, and many sellers share one

**Your answer:**

**8.** With `PARTITION BY seller_city` alone, instead of state and city, the top three by revenue had 1,062 rows instead of 1,083. Where did 21 rows go?

- A. City names that stand in several states, such as "rio de janeiro" in RJ, SP and RN, became one group, and their sellers competed for one set of three places
- B. Sellers without a city were dropped
- C. RANK cannot use a text column
- D. PostgreSQL limits the number of groups

**Your answer:**

**9.** The window function took 43.5 ms, the correlated subquery over the stored CTE 1,485 ms, and the correlated subquery with the revenue computed again inside it 46,936 ms. Why are the last two so much slower?

- A. Correlated subqueries are always ignored by the planner
- B. The window function used an index that the others did not
- C. The window sorts the 3,095 sellers once and walks them once; the correlated subquery compares each seller with all 3,095 stored rows (about 9.6 million checks), and the recomputed one also adds up all 112,650 items again for every seller (about 349 million rows read)
- D. The correlated subqueries returned more rows

**Your answer:**

**10.** `uv run python -m orbit.data.question_library` printed `OK  top3_sellers_by_orders_per_city  1095 rows`. What did it check, and why can it not damage the shop?

- A. It checked that the query text is valid SQL, without running it
- B. It compared the answer row by row with a saved copy in the database
- C. It ran the query and compared the number of rows with the `rows: 1095` written in the entry; each query runs in a read-only transaction with a time limit, so a change is refused and a runaway query is stopped
- D. It counted the questions of the library

**Your answer:**

**Done?** Check yourself in [Answers: quiz after](#answers-quiz-after).

## Interview questions

After this iteration you can answer these. Pick two, say your answer out loud in under 2 minutes, then compare with the [model answers](#answers-interview-questions) at the end of this page.

A few words appear in almost every question:

- **Window function:** a function with `OVER (...)` that looks at a group of rows and writes its answer into every row, without squashing the group.
- **PARTITION BY / ORDER BY inside OVER:** how the rows are split into groups / the order of the places inside each group.
- **ROW_NUMBER / RANK / DENSE_RANK:** every row its own number / ties share a place and the next places are skipped / ties share a place and nothing is skipped.
- **Tie:** two rows with the same value in the ordering columns.

### Data engineering

**1. Find the top 3 sellers by revenue in each city. What happens when two sellers tie?**

*Revenue per seller first, then a place inside each city, then a filter outside. Which function, and what do you ask about ties?*

**2. What is the difference between ROW_NUMBER, RANK and DENSE_RANK?**

*Draw four values with a tie and number them three ways. Which one needs a tie-breaker?*

**3. Find the second highest salary, in the whole company and in each department.**

*Which ranking function, and what should come back when there is no second value?*

**4. Rank the rows without using RANK() or any window function.**

*Count the rows that beat each row. What does "beat" mean for each of the three rankings, and what does it cost?*

**5. What is QUALIFY? How do you do the same in PostgreSQL?**

*Where does it sit in the order of execution, which databases have it, and what replaces it?*

### Machine learning and AI engineering

**6. What is a window function, and when do you use one instead of GROUP BY?**

*Keep the rows or squash them. Name typical uses in feature building.*

**7. In a coding round you get an SQL task. How do you go about it?**

*Questions before code, small named steps, edge cases, a check of the result.*

### From the question banks

The folder [questions/](../../questions/) holds three lists of interview questions, with an estimate of how often each one is asked: **AI** (AI engineering), **DE** (data engineering) and **ML** (machine learning engineering). The number is the question's number in its list. This iteration prepares you for the questions below. Ask yourself each one. The last column says where on this page the answer is.

| Bank | Question | Where the answer is |
|---|---|---|
| DE 1 · ML 458 | Find the top N rows of every group with ROW_NUMBER or RANK; what about ties? | [Interview question 1](#answers-interview-questions), [Theory, parts 3 and 4](#3-top-n-per-group-and-why-where-cannot-do-it), [Practice, step 3](#3-the-top-three-of-every-city-2-min) |
| DE 2 | What is the difference between ROW_NUMBER, RANK and DENSE_RANK? | [Interview question 2](#answers-interview-questions), [Theory, part 2](#2-numbering-the-rows-row_number-rank-and-dense_rank), [Practice, step 2](#2-three-ways-to-give-places-2-min) |
| DE 3 | Find the N-th highest salary, overall and per department | [Interview question 3](#answers-interview-questions), [Theory, part 5](#5-the-n-th-highest-value-and-ranking-without-window-functions), [Practice, step 4](#4-the-n-th-highest-and-ranking-without-rank-2-min) |
| DE 30 | Find the top 3 drivers by earnings in each city | [Interview question 1](#answers-interview-questions) (the same task with sellers), [Theory, part 3](#3-top-n-per-group-and-why-where-cannot-do-it) |
| DE 45 | Rank rows without using RANK() | [Interview question 4](#answers-interview-questions), [Theory, parts 5 and 6](#5-the-n-th-highest-value-and-ranking-without-window-functions) |
| DE 59 | What is QUALIFY, and what are the alternatives? | [Interview question 5](#answers-interview-questions), [Theory, part 3](#3-top-n-per-group-and-why-where-cannot-do-it) |
| ML 456 | What are SQL window functions, and when do you use them? | [Interview question 6](#answers-interview-questions), [Theory, parts 1 and 6](#1-group-by-squashes-a-window-looks) |
| AI 430 | Write SQL queries in a coding round | [Interview question 7](#answers-interview-questions), [Theory, part 7](#7-the-question-library) |

## Finish

1. Add a row for this iteration to the [progress table](../README.md#progress), with your two quiz scores and the date, for example:

```
| 038 | [Window functions: ranking](phase-04-analytics-sql/038-window-functions-ranking.md) | Build | 6/10 | 9/10 | 2027-02-01 |
```

2. Add what you measured to the [scoreboard](../../docs/scoreboard.md), with your own numbers from step 5 of the practice (put the next free number in the first column):

```
| N | 038 · Window functions: ranking | Top three sellers by revenue in every city (1,083 of 3,095 sellers), with the window function rank() | 43.5 ms | a correlated subquery that recomputes revenue: 46,936 ms; over a stored CTE: 1,485 ms; a self-join: 193 ms | `uv run python sql/038-window-functions-ranking/time_queries.py` |
```

3. Update the counts in the README (how many iterations you have finished, how ready you are for each interview, how far the next milestone is):

```bash
uv run python scripts/build_roadmap.py
```

4. Save a snapshot of your work in git (the project's history) and upload it:

```bash
git status
git add -A
git commit -m "Iteration 038: window functions, ranking"
git push
```

## Answers

Open each part only after you have answered its questions.

### Answers: quiz before

**1. D.** Taught in 'SELECT and the order of execution', theory part 5. The database applies `WHERE` to single rows, before `GROUP BY` has made any group, so there is no count to compare yet; a test on a group goes in `HAVING`. This iteration meets the same wall one step later: window functions are computed after `HAVING`, so neither `WHERE` nor `HAVING` can filter on them.
*Why not the others:* A: `count(*)` is allowed in `HAVING` and `ORDER BY` too. B: `WHERE` compares numbers all the time, such as `price > 100`. C: the text order is fixed (`WHERE` before `GROUP BY`); the problem is when each part takes effect.

**2. A.** Taught in 'SELECT and the order of execution', theory part 3. `count(DISTINCT order_id)` counts each different order once: the seller's four rows hold two different orders. This iteration ranks sellers by exactly this number, and its small whole values tie often.
*Why not the others:* B: 3 would be the items of the first order only. C: 4 is `count(*)`, the number of rows. D: a count does not depend on the order of the rows; there are two different orders either way.

**3. B.** Taught in 'Thinking models and choosing a model', theory part 5. 8 questions × 3 runs = 24 answers, and one answer is 1/24 ≈ 4 percentage points. The question library of this iteration is the start of an exam of the same kind; it will need many questions before small differences in a score mean anything.
*Why not the others:* A: that would need 100 answers. C: 12.5 points is one question of 8 asked once. D: 33 points is one run of 3 for one question.

**4. B.** Taught in 'NULL: the value that is not there', theory part 3. `count(column)` skips NULLs, so the row with no partner counts 0. The self-join of this iteration needs exactly that: the best seller of a city has no better seller to pair with, and `count(b.seller_id)` gives it 0 "better sellers".
*Why not the others:* A: that is `count(*)`, which counts rows. C: `count` never returns NULL; it returns 0 for nothing. D: a NULL is not an error for `count`.

**5. A.** Taught in 'Indexes and query plans', theory part 2. A plan is read from the bottom up: the most indented steps read the tables and pass their rows up. In this iteration's plan, `Seq Scan on order_items` feeds the revenue per seller, then `Sort`, then `WindowAgg` at the top.
*Why not the others:* B: the first line is the last step, the one that delivers the answer. C: cost says how expensive a step is, not when it starts. D: each step needs the rows of the steps under it.

**6. D.** Taught in 'Joins and their traps', theory part 5. One row of `order_items` is one item of one order. That is why the revenue of a seller is `sum(price)` over its items, and its number of orders is `count(DISTINCT order_id)`, not `count(*)`.
*Why not the others:* A: an order with three items has three rows. B: a seller has many rows, one per item sold. C: the same product appears in many orders.

**7. A.** Taught in 'Review: SQL basics', theory part 3 (pattern 3). A row is in the top three of its group if fewer than 3 rows of the group beat it; the best row is beaten by 0, the third by 2. This iteration shows that the meaning of "beat" decides whether you get RANK, DENSE_RANK or ROW_NUMBER, and times it against the window function.
*Why not the others:* B: above average can be one row or nearly all of them. C: that is the top three of the whole table, not of every group. D: exactly 3 would keep only place 4.

**8. C.** Taught in 'CTEs, subqueries and views', theory parts 1 and 2. The subquery does not mention the outer row, so PostgreSQL runs it once and compares every price with its one value. Only a **correlated** subquery runs per row, like the one that took 47 seconds in this iteration.
*Why not the others:* A: that is what a correlated subquery does. B: one run gives the value; the comparison is the outer `WHERE`. D: the database computes the average when asked; it keeps no such number ready.

**9. D.** Taught in 'Drill: count things with Python', theory part 4. Every pair means n × n: 694 × 694 = 481,636 comparisons, quadratic growth, O(n²). The self-join of this iteration makes exactly these pairs inside São Paulo, while the window function sorts once, about n × log₂ n.
*Why not the others:* A: one comparison per seller cannot compare all pairs. B: log n is the cost of one search in a sorted list. C: n log n is the cost of sorting, which is what the window function does instead of comparing pairs.

**10. C.** Taught in 'Prompting techniques', theory part 3. An example that is also a test question hands the model the answer; this is **leakage**, and the score looks better than it is. The library of this phase will be split in the phase on text-to-SQL: one half becomes the exam, the other the solved examples, and they must never overlap.
*Why not the others:* A: the number of examples is a choice, not a limit. B: length is a cost, not the reason. D: the language does not matter here.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress).

Now go back up and read the [theory](#theory).

### Answers: quiz after

**1. D.** `GROUP BY` squashes the rows of a group into one row; a window function looks at the same group but writes its answer into every row and keeps them all. 3,095 sellers in, 3,095 rows out, each with the count of its city; 636 groups for `GROUP BY`.
*Why not the others:* A: each seller appears once, with its city's count. B: cities with one seller are among the 636 rows (369 of them). C: `PARTITION BY` works without `ORDER BY`; then the window is the whole group.

**2. B.** `RANK` gives 1, 2, 2, 4, 5: the two sellers with 43 share place 2, place 3 is skipped, so "place <= 3" keeps 3 sellers. `DENSE_RANK` gives 1, 2, 2, 3, 4: the seller with 35 orders is on place 3 and gets in, 4 sellers. Worked out: RANK = 1 + 3 sellers before him = 4; DENSE_RANK = 1 + 2 different values before him = 3.
*Why not the others:* A: DENSE_RANK does not skip place 3. C: the other way round. D: the seller with 16 orders is on place 5 (RANK) and 4 (DENSE_RANK).

**3. A.** "Second highest" asks for the second different value. With two sellers tied for first, `RANK` gives 1, 1, 3: no row has place 2. `ROW_NUMBER` gives 1, 2, 3, and place 2 is one of the two tied first sellers. `DENSE_RANK` gives 1, 1, 2: place 2 is the next amount below. On the shop, it returned 18 rows for 23 states, because five states have one seller.
*Why not the others:* B: all three accept PARTITION BY. C: their speed is the same; they share one sort. D: all three sort in any direction.

**4. C.** In the order of execution, window functions are computed after `WHERE`, `GROUP BY` and `HAVING`. `WHERE` decides which rows exist before any place is given. Give the places in a CTE (or a subquery in `FROM`), then filter with `WHERE place <= 3` in the next step, as `library.sql` does.
*Why not the others:* A: the query had an ORDER BY; the error is about where the function stands. B: window functions are not allowed in HAVING either. D: naming a window changes nothing about where it may be used.

**5. B.** `QUALIFY` filters on a window function after it has been computed, as `HAVING` filters on groups after `GROUP BY`. Snowflake, BigQuery, Databricks, DuckDB and ClickHouse have it; PostgreSQL 19 does not, and the CTE with an outer `WHERE` does the same job.
*Why not the others:* A: PostgreSQL has no such clause at all, hence the syntax error. C: there is no such function. D: DENSE_RANK has always been DENSE_RANK.

**6. B.** For `ORDER BY orders DESC`, two sellers with 87 orders are equal, so both orders are correct, and the database keeps whichever row it meets first. The only difference between the runs was the order in which the rows arrived. With `ORDER BY orders DESC, seller_id`, the order is fully decided.
*Why not the others:* A: the data did not change between the runs. C: ROW_NUMBER is not random; it is undecided for tied rows, and a random number would make things worse. D: both runs used the same window, with no PARTITION BY.

**7. D.** Two sellers rarely earn exactly the same amount to the cent: the shop has 26 such ties inside a city, the first at place 19. Order counts are small whole numbers: in Brasília two sellers have 87, in Niterói three have 7, and RANK keeps more than three sellers in 11 cities, DENSE_RANK in 16.
*Why not the others:* A: both rankings use window functions on values made with GROUP BY. B: RANK treats ties the same way in every column. C: the cities are the same 636 in both.

**8. A.** The name alone does not identify a city: 611 names make 636 pairs of state and city. With `PARTITION BY seller_city`, the sellers of "rio de janeiro" in RJ, SP and RN share one group, and only three of them get a place, so the separate top threes of the small places disappear; the same happens to the other 22 names that stand in several states.
*Why not the others:* B: every seller has a city. C: RANK only uses the `ORDER BY` column, here revenue; the partition column can be text. D: there is no such limit.

**9. C.** The window function sorts once (about 3,095 × 11.6 ≈ 36,000 comparisons) and walks once. The correlated subquery reads all 3,095 stored rows for each seller: about 9.6 million checks, with no index on the stored rows. The recomputed version also adds up all 112,650 items again for each of the 3,095 sellers: about 349 million rows read. All of them kept the same 1,083 sellers.
*Why not the others:* A: the planner runs them; it cannot turn them into a sort. B: the shop has no index on `seller_id` in `order_items`, and the window used none. D: all four kept 1,083.

**10. C.** `check_entry()` runs the query and compares the number of rows with the entry's `rows:` line. Each query runs inside `SET TRANSACTION READ ONLY` (a `DELETE` there failed with `cannot execute DELETE in a read-only transaction`) and `SET LOCAL statement_timeout`, and the transaction is always rolled back. A wrong query fails the check; it cannot change the shop.
*Why not the others:* A: it runs every query; a typing mistake shows up as an error line. B: it compares only the number of rows; comparing whole results is the job of the exam in the phase on text-to-SQL. D: it lists the questions only with `--list`.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress) next to your quiz-before score.

Next: the [interview questions](#interview-questions).

### Answers: interview questions

Read these only after you have answered out loud. The words in **bold** are the proper technical terms: use them in a real interview. The plain explanation next to each one is for you, so you understand what you are saying.

#### 1. Find the top 3 sellers by revenue in each city. What happens when two sellers tie?

**Ask first:** what is revenue (item prices, with or without delivery, which order statuses)? What identifies a city (on our data, the name alone is not unique: 611 names, 636 pairs of state and city)? And how should ties count: exactly three per city, or everyone who equals the third?

```sql
WITH seller_revenue AS (
    SELECT s.seller_id, s.seller_city, s.seller_state, sum(i.price) AS revenue
    FROM sellers AS s
    JOIN order_items AS i ON i.seller_id = s.seller_id   -- grain: one row per item
    GROUP BY s.seller_id, s.seller_city, s.seller_state
),
ranked AS (
    SELECT *, rank() OVER (PARTITION BY seller_state, seller_city
                           ORDER BY revenue DESC) AS place
    FROM seller_revenue
)
SELECT seller_state, seller_city, seller_id, revenue, place
FROM ranked
WHERE place <= 3
ORDER BY seller_state, seller_city, place, seller_id;
```

- **Aggregate first, at the right grain**, then rank: the window function runs after `GROUP BY`, on one row per seller.
- **Filter outside:** window functions are computed after `WHERE`, so the place is filtered in the next step (or with `QUALIFY` in Snowflake, BigQuery, Databricks, DuckDB).
- **Ties:** `RANK` keeps every seller equal to the third (a city can have more than three rows); `DENSE_RANK` keeps the three best values (even more rows); `ROW_NUMBER` keeps exactly three, and then needs a **deterministic tie-breaker** in `ORDER BY` (`revenue DESC, seller_id`), or the result can change between runs. On our shop by revenue all three gave 1,083 rows; by number of orders 1,083, 1,095 and 1,100.
- **Edge cases:** cities with fewer than three sellers (369 have one), NULL values (`NULLS LAST`, since PostgreSQL puts NULLs first in `DESC`), sellers with no sales (an inner join drops them; a `LEFT JOIN` and `coalesce(..., 0)` keep them, if the question wants them).

#### 2. What is the difference between ROW_NUMBER, RANK and DENSE_RANK?

For the values 62, 43, 43, 35:

| value | ROW_NUMBER | RANK | DENSE_RANK |
|---|---|---|---|
| 62 | 1 | 1 | 1 |
| 43 | 2 | 2 | 2 |
| 43 | 3 | 2 | 2 |
| 35 | 4 | 4 | 3 |

- **ROW_NUMBER**: a unique number per row. Tied rows get different numbers in an **undefined order**, so always add a **tie-breaker** that makes the `ORDER BY` unique. Use it for "exactly N per group", "pick one row per key", pagination.
- **RANK**: ties share a place, and gaps follow (1, 2, 2, 4): "competition ranking", 1 + the number of rows strictly ahead. Use it for "everyone as good as the N-th".
- **DENSE_RANK**: ties share a place, no gaps (1, 2, 2, 3): 1 + the number of distinct values strictly ahead. Use it for "the N-th highest value" and "the N best distinct values".
- All three need `ORDER BY` inside `OVER`, and all three restart in every partition. With a unique ordering they give the same numbers.

#### 3. Find the second highest salary, in the whole company and in each department.

With a table `employees (id, department, salary)`:

```sql
-- per department; a department with only one distinct salary has no row
SELECT department, salary
FROM (SELECT department, salary,
             dense_rank() OVER (PARTITION BY department ORDER BY salary DESC) AS place
      FROM employees) AS ranked
WHERE place = 2;

-- the whole company, NULL when there is no second salary
SELECT (SELECT DISTINCT salary FROM employees
        ORDER BY salary DESC OFFSET 1 LIMIT 1) AS second_highest;
```

- **DENSE_RANK**, because the second highest is the second **distinct** value: with two people tied at the top, RANK would have no place 2 and ROW_NUMBER would return one of the top two.
- Other ways for the whole table: `max(salary) WHERE salary < (SELECT max(salary) ...)` (only for N = 2), or the correlated count "exactly N − 1 distinct salaries are higher".
- **Edge cases:** no second value (no row, or NULL if the question asks for it: wrap the query in brackets as a scalar subquery), NULL salaries (`WHERE salary IS NOT NULL`), returning the people or only the amount (`DISTINCT`). On our shop the second highest seller revenue is 222,776.05, and 5 of 23 states have no second value.

#### 4. Rank the rows without using RANK() or any window function.

- **The rule:** a row's rank is 1 + the number of rows of its group that beat it. Top N keeps the rows beaten by fewer than N.
- **Correlated subquery:** `WHERE (SELECT count(*) FROM t AS b WHERE b.grp = a.grp AND b.value > a.value) < 3`, which equals `RANK() <= 3`. With `count(DISTINCT b.value)` it equals `DENSE_RANK`; with `OR (b.value = a.value AND b.id < a.id)` it equals `ROW_NUMBER` with the tie-breaker `id`.
- **Self-join:** `FROM t AS a LEFT JOIN t AS b ON b.grp = a.grp AND b.value > a.value GROUP BY a.id HAVING count(b.id) < 3` (the `LEFT JOIN` keeps the best row, which has no better partner, with a count of 0).
- **Cost:** both compare pairs inside a group, O(n²) per group, while a window function sorts once, O(n log n). On our 3,095 sellers: window 43.5 ms, self-join (a merge join that pairs only sellers of the same city, 540,417 pairs) 193 ms, correlated subquery over a stored CTE (9.6 million checks) 1.5 s, and the same subquery recomputing revenue for every row 47 s.
- Also possible: for each group, `ORDER BY ... LIMIT N` inside a `LATERAL` subquery (a subquery in `FROM` that may use the columns of the tables before it, so it runs once per group and can use an index; 'Messy data in SQL' teaches `LATERAL`).

#### 5. What is QUALIFY? How do you do the same in PostgreSQL?

- **QUALIFY** filters on the result of window functions, as `HAVING` filters on groups. In the logical order it comes right after the window functions: `FROM`, `WHERE`, `GROUP BY`, `HAVING`, window functions, `QUALIFY`, `DISTINCT`, `ORDER BY`, `LIMIT`.
- It exists in Snowflake, BigQuery, Databricks, DuckDB and ClickHouse (their documentation describes it); BigQuery, Databricks and ClickHouse require a window function in the query. It is not part of standard SQL, and PostgreSQL does not have it: version 19 answers `QUALIFY` with a syntax error.
- **In PostgreSQL:** compute the window function in a CTE or a subquery in `FROM`, and filter on its alias with `WHERE` in the outer query. The planner treats it as one query; on PostgreSQL 15 and newer it even pushes a filter such as `place <= 3` into the window step as a **Run Condition**, which stops early in each group.
- For top N of the **whole** result with ties, PostgreSQL has `FETCH FIRST n ROWS WITH TIES`.

#### 6. What is a window function, and when do you use one instead of GROUP BY?

- A **window function** computes a value over a set of rows related to the current row (its **window**, set with `OVER (PARTITION BY ... ORDER BY ...)`) and returns it **on every row**. `GROUP BY` returns one row per group.
- Use `GROUP BY` when the answer has one row per group (revenue per city). Use a window when you need the detail rows **and** a value about their group: a seller's revenue next to its city's average, the rank of each seller, the top N per group.
- **Families:** ranking (`ROW_NUMBER`, `RANK`, `DENSE_RANK`, and `NTILE(n)`, which splits the rows into n buckets of nearly equal size), aggregates over a window (`sum`, `avg`, `count` with `OVER`), and offset functions (the row before or after, taught in 'Window functions: comparing rows in time'). The running total and moving average, which depend on the window's **frame**, come in 'Window functions: running totals'.
- **In machine learning work:** building features per entity, such as "rank of this product's price in its category", "the user's spend compared with the average of their city", or "keep each user's latest row" before training; and the top N per group for recommendations. Window functions run once over sorted data, so they are much cheaper than self-joins.

#### 7. In a coding round you get an SQL task. How do you go about it?

- **Clarify** before writing: the grain of each table, what the metric means (revenue with or without delivery?), how ties and NULLs count, what an empty group should return. Say what you assume.
- **Plan in steps out loud**, then write each step as a named CTE: aggregate at the right grain, then rank or join, then filter. Short steps are easy to check one by one.
- **Name the edge cases:** ties (which ranking function), groups smaller than N, NULLs in ordering columns, duplicate names (the city without its state), fan-out in joins.
- **Check the result:** the row count against what you expect (1,083 rows from 636 cities), a total that reconciles, one group checked by hand. Add a deterministic `ORDER BY`.
- **Know the cost:** a window function instead of a correlated subquery or self-join, and why. In an AI-assisted round, the same checks apply to SQL that a model wrote: read it, run it, compare row counts, as this phase's question library does for every query.

---

<!-- nav:start -->
**Previous:** [037 · Review: RAG basics](../phase-03-rag-basics/037-review-rag-basics.md) · **Next:** [039 · Window functions: running totals](039-window-functions-running-totals.md) · [Phase 04: Questions in SQL](README.md) · [Roadmap](../../ROADMAP.md)

**Next milestone:** *A model learns with ten lines of math that you wrote yourself.* (Gradient descent by hand, in 16 iterations)
<!-- nav:end -->
