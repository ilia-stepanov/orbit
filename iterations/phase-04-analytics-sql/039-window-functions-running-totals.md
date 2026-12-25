# 039 · Window functions: running totals

`DE` · `Build` · [Phase 04: Questions in SQL](README.md) · 30 minutes

**Goal:** add up the shop's revenue day after day, start the sum again every 1 January, smooth the jumpy daily chart with a seven-day average, and work out what share of the whole each state, month and category makes; then save the chart as a view and the answers as verified question-and-SQL pairs for the phase's library.

**You will learn:** what a window frame is (the rows a window function really looks at for each row); the difference between ROWS, RANGE and GROUPS, and why "the last 7 rows" is not always "the last 7 days"; which frame PostgreSQL uses when you write none, and the three traps it sets (ties, LAST_VALUE, a "total" that is only a total so far); FIRST_VALUE and LAST_VALUE; share of total and cumulative share in one query; and why a moving maximum can be a hundred times slower than a moving sum.

**Words you need first:**

- **SQL, GROUP BY, aggregate function:** SQL is the language of databases. `SELECT day, sum(price) FROM ... GROUP BY day` puts the rows of each day into one group and turns each group into one row; `sum`, `count`, `avg`, `min` and `max` are **aggregate functions**, which turn many rows into one value ('SELECT and the order of execution').
- **Window function:** a calculation over a group of rows that keeps every row, written with `OVER (...)`. Inside the brackets, `PARTITION BY` splits the rows into groups and `ORDER BY` puts each group in order. 'Window functions: ranking' teaches them, with `ROW_NUMBER`, `RANK` and `DENSE_RANK`.
- **CTE:** a named step of a query, `WITH name AS (...)`, which later steps read like a table ('CTEs, subqueries and views').
- **View:** a saved query with a name; it stores no rows, and every read runs the query again ('CTEs, subqueries and views').
- **psql:** PostgreSQL's own tool for typing SQL, which runs inside the database's container ('Meet the data: load the shop into Postgres').
- **Revenue** on this page: the sum of the item prices, `order_items.price`, of the orders placed on a day, without delivery costs, all order statuses counted. All days together make **13,591,643.70** reais (the money of Brazil), the number 'Joins and their traps' trusts.

> **From Noor, chief executive:** Every Monday I look at our revenue chart, and it jumps up and down so much that I cannot tell whether we are growing. I would like a smoother line next to it, the money we have made so far this year, and which states bring most of it. Last week two analysts gave me two different "totals so far" from the same data, so please make sure that whatever you build adds up, and that everyone reads the same numbers.

## How to use this page

Everything for this iteration is on this one page. Work from top to bottom, and do not look at the answers before you have answered.

| Step | What you do | Time |
|---|---|---|
| [Quiz before](#quiz-before) | Answer 10 questions about earlier iterations, then check them | 5 min |
| [Theory](#theory) | Read the ideas behind this iteration | 5 min |
| [Practice](#practice) | Run a running total, a seven-day average, three traps and the shares; save the view and the library; measure | 10 min |
| [Quiz after](#quiz-after) | Answer 10 questions about what you did, then check them | 5 min |
| [Interview questions](#interview-questions) | Answer two out loud, then compare with the model answers | 5 min |
| [Finish](#finish) | Write down your scores and what you measured, and save your work | 2 min |
| [Answers](#answers) | All the answers, at the end of the page | |

## Quiz before

All 10 questions come back to what earlier iterations taught. Most are about the SQL of the phase on the shop's database, which this iteration uses on every line: grouping, HAVING, NULL in sums, checking a total, named steps, casts, counting orders, and how work grows with the number of rows. Two come from further back: the sliding window of our chat, and why test questions must stay apart from examples. Each one is marked *review* with the iteration it comes from. Write your answer on the **Your answer** line under each question, or run `uv run python scripts/quiz.py 039` to answer by clicking. Answer all 10 first, and only then check them in [Answers: quiz before](#answers-quiz-before) at the end of this page.

A few words used below: a **table** holds data in rows (records) and columns (kinds of values); a **query** is a question written in SQL, the language of databases; an **alias** is a name given to a computed column with `AS`.

**1.** *(review: 'SELECT and the order of execution')* `SELECT customer_state, count(*) FROM customers GROUP BY customer_state` reads 99,441 rows and returns 27. What happened to the other rows?

- A. They were thrown away because their state was NULL
- B. The database kept only the first customer of each state
- C. GROUP BY put all the rows of the same state into one group, and the answer has one row per group: count(*) turned each group's many rows into one number
- D. A hidden LIMIT cut the answer to 27 rows

**Your answer:**

**2.** *(review: 'SELECT and the order of execution')* To keep only the days with more than 50,000 reais of revenue, a colleague writes `... WHERE sum(price) > 50000 GROUP BY day`. PostgreSQL refuses with `aggregate functions are not allowed in WHERE`. What is the fix?

- A. Write the condition in ORDER BY
- B. Use count instead of sum
- C. Put DISTINCT after SELECT
- D. Move the condition to `HAVING sum(price) > 50000`

**Your answer:**

**3.** *(review: 'NULL: the value that is not there')* A column holds the three values 10, NULL and 5. (**NULL** is the database's mark for "no value here".) What do `sum(x)` and `count(x)` give?

- A. NULL and 3
- B. 15 and 2
- C. 15 and 3
- D. An error, because one value is missing

**Your answer:**

**4.** *(review: 'Joins and their traps')* After building a summary from the order items, you check that its revenues still add up to 13,591,643.70, the total of `order_items.price`. What is this check called?

- A. Reconciling: comparing a total after a transformation with a source you trust
- B. Normalizing: splitting a table so that each fact is stored once
- C. Indexing: building a sorted list that makes the sum faster
- D. Rolling back: undoing the summary when the number is wrong

**Your answer:**

**5.** *(review: 'CTEs, subqueries and views')* You compute `price + freight_value AS total` and want only the rows with `total > 6000`, but `WHERE total > 6000` in the same query fails, because the alias does not exist yet when WHERE runs. Which rewrite works?

- A. `WHERE "total" > 6000`, with the name in double quotes
- B. Compute `total` in a named step, `WITH t AS (SELECT order_id, price + freight_value AS total FROM order_items)`, then `SELECT * FROM t WHERE total > 6000`
- C. `HAVING total > 6000`, without GROUP BY
- D. `ORDER BY total DESC LIMIT 6000`

**Your answer:**

**6.** *(review: 'Indexes and query plans')* What does `order_purchase_timestamp::date` do to the value `2017-11-24 10:15:00`?

- A. It is a **cast**: it changes the value's type, here from a date and time to the date alone, `2017-11-24`
- B. It rounds the time to the nearest hour, `2017-11-24 10:00:00`
- C. It builds an index on the date
- D. It turns the value into the text `'2017-11-24 10:15:00'`

**Your answer:**

**7.** *(review: 'SELECT and the order of execution')* To count orders from `order_items` (one row per item), the shop's first report uses `count(DISTINCT order_id)`, not `count(*)`. Why?

- A. count(*) skips the rows that hold a NULL
- B. DISTINCT makes the count faster
- C. count(*) counts columns, not rows
- D. An order with three items has three rows: count(*) would count it three times, count(DISTINCT order_id) counts each order once

**Your answer:**

**8.** *(review: 'Drill: count things with Python')* A method compares every row with every row before it: with n rows, about n × n / 2 pairs. In **Big O notation** (how the work grows with the size n of the input) that is O(n²). If n grows 10 times, about how much more work is it?

- A. 10 times
- B. 100 times
- C. 1,000 times
- D. 10,000 times

**Your answer:**

**9.** *(review: 'Messages, roles and the context window')* When a conversation no longer fits into the model's **context window** (the most tokens it can handle at once), our chat drops the oldest turns and keeps the newest. What is this called?

- A. A token budget
- B. Prompt versioning
- C. A sliding window
- D. A KV cache

**Your answer:**

**10.** *(review: 'Prompting techniques')* Why must **few-shot** examples (solved examples shown in the prompt) never be taken from the test questions?

- A. Examples from the test make the prompt too long
- B. The model refuses to answer a question it has already seen
- C. Test questions are always harder than examples
- D. A model tested on an example it was shown gets a free right answer, and the score looks better than it is

**Your answer:**

**Done?** Check yourself in [Answers: quiz before](#answers-quiz-before), then come back and read the theory.

## Theory

How to add up rows one after another, which rows a window function looks at, the frame you get when you do not choose one, and how to divide a part by its whole. Every new word is explained the first time it appears.

### 1. From one total per day to a total so far

`GROUP BY` turned the shop's 112,650 item rows into **616 rows, one per day with a sale**, from 4 September 2016 to 3 September 2018. Noor wants more than that: next to each day, the money made **from the first day up to that day**. That is a **running total** (also *cumulative sum*): like the odometer of a car, which never shows one trip, only everything driven so far.

```
running total of day n = revenue of day 1 + revenue of day 2 + ... + revenue of day n
                       = running total of day n − 1 + revenue of day n
```

Read it as: "the running total of a day is the running total of the day before, plus this day's revenue". The first three days of the shop:

| Day | Revenue | Running total |
|---|---|---|
| 2016-09-04 | 72.89 | 72.89 |
| 2016-09-05 | 59.50 | 72.89 + 59.50 = 132.39 |
| 2016-09-15 | 134.97 | 132.39 + 134.97 = 267.36 |

`GROUP BY` cannot do this: it squashes the rows of a group into one. A **window function** keeps every row and adds a value computed from other rows. (A one-line reminder from 'Window functions: ranking': `OVER (...)` turns a function into a window function; `PARTITION BY` inside it splits the rows into groups, `ORDER BY` sets the order inside each group.) Any aggregate function works as a window function:

```sql
SELECT day, revenue,
       sum(revenue) OVER (ORDER BY day
                          ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) AS running_total
FROM daily;
```

Read it as: "for each day, the sum of the revenue of the rows from the first one (`UNBOUNDED PRECEDING`) up to this one (`CURRENT ROW`), in the order of the days". On Black Friday, 24 November 2017, the shop's biggest day (152,653.74 reais), the running total jumped from 5,035,818.53 to 5,188,472.27. The last row says **13,591,643.70**, exactly the total of all items: no day was lost or counted twice. And the running total passed half of that on **19 January 2018**: half of two years' revenue came in the last 7.5 months, because the shop was growing.

Add `PARTITION BY` and the running total starts again in each group. With `PARTITION BY extract(year FROM day)` (`extract` takes the year out of a date) it becomes **year to date**, the money made since 1 January: 6,155,806.98 on 31 December 2017, then **6,948.21** on 1 January 2018, which is that day's revenue alone.

### 2. The window frame: which rows each row looks at

The part `ROWS BETWEEN ... AND ...` is the **window frame**: the rows that the function uses **for the current row**. The frame moves with the current row, like the window of a train: each seat sees its own piece of the landscape. A frame has a **start** and an **end**, each one of these:

| Bound | Means |
|---|---|
| `UNBOUNDED PRECEDING` | the first row of the partition (the group made by PARTITION BY, or all rows) |
| `n PRECEDING` | n rows (or n values, see part 3) before the current row |
| `CURRENT ROW` | the current row (in RANGE and GROUPS: the current row and its ties, see part 4) |
| `n FOLLOWING` | n rows (or values) after the current row |
| `UNBOUNDED FOLLOWING` | the last row of the partition |

Some frames and what they compute:

| Frame | Computes |
|---|---|
| `ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW` | a running total |
| `ROWS BETWEEN 6 PRECEDING AND CURRENT ROW` | the current row and the 6 before it: a **trailing** window of 7 rows |
| `ROWS BETWEEN 3 PRECEDING AND 3 FOLLOWING` | 3 before, 3 after: a **centered** window of 7, smoother but it needs the future, so the last 3 days of a chart cannot have it yet |
| `ROWS BETWEEN UNBOUNDED PRECEDING AND UNBOUNDED FOLLOWING` | the whole partition, the same for every row |

Only some functions use the frame: aggregate functions used with OVER, and `FIRST_VALUE`, `LAST_VALUE` and `NTH_VALUE` (part 5). The ranking functions of 'Window functions: ranking' and `LAG`/`LEAD` (which 'Window functions: comparing rows in time' teaches) ignore it and look at the whole partition. When several columns use the same window, `WINDOW w AS (...)` at the end of the query gives it a name, and each column writes `OVER w`.

### 3. The seven-day moving average, and ROWS against RANGE

Daily revenue jumps: on 23 November 2017 it was 44,712.88, the next day 152,653.74, three days later 47,923.66. A **moving average** smooths it: for every day, the average of the last 7 days, recomputed as the day moves on.

```
average of 7 days for day d = (revenue(d) + revenue(d − 1) + ... + revenue(d − 6)) / 7
```

Read it as: "add up the revenue of this day and the six days before it, and divide by seven". For Black Friday the seven days are 18 to 24 November 2017: together 344,119.16, divided by 7 is **49,159.88**. One huge day lifts the average for exactly 7 days (it peaked at 62,750.05 on 29 November) and leaves it on 1 December, when the average fell to 44,741.20. Seven days are the usual choice for daily business numbers, because every weekday appears exactly once: a shop that sells less on Sundays does not make the line wobble every week.

There are three ways to say "the last seven" in a frame. They differ in **what they count**:

- **ROWS** counts rows. `ROWS BETWEEN 6 PRECEDING AND CURRENT ROW` is this row and the 6 rows before it, wherever they are on the calendar.
- **RANGE** counts values of the `ORDER BY` column. `RANGE BETWEEN INTERVAL '6 days' PRECEDING AND CURRENT ROW` is every row whose day lies at most 6 days before this row's day (an **interval** is a length of time). It needs exactly one column in `ORDER BY`.
- **GROUPS** counts groups of tied rows (part 4 explains ties): `GROUPS BETWEEN 6 PRECEDING AND CURRENT ROW` is the current day and the 6 days before it that have rows.

When there is one row for every day, all three agree. But **a day without a sale has no row at all**. The shop's 616 days with sales are spread over 730 calendar days: 114 days are missing, 110 of them between September 2016 and early January 2017 (from 5 January 2017 to 29 August 2018 every day had a sale). Look at 23 December 2016, which came after 73 days without a single sale:

| Frame on 2016-12-23 | Reaches back to | Rows in it | Seven-day average |
|---|---|---|---|
| `ROWS ... 6 PRECEDING`, `avg()` | 5 October 2016 | 7 | 5,573.45 |
| `RANGE ... INTERVAL '6 days' PRECEDING`, `sum() / 7` | 23 December 2016 | 1 | 10.90 / 7 = 1.56 |

The ROWS version is wrong: it mixes in days from eleven weeks earlier. Over the whole history the two disagree on **15 days**, all next to the gaps. On this data that is few, but in a table of sensor readings or app events, where gaps are common, it is most of the chart. Two more details:

- **Divide by 7, not by the rows.** `avg()` divides by the rows that are in the frame. A missing day is a day with zero revenue, so the honest average is `sum() / 7`. (Filling the missing days with explicit zeros, a **date spine**, is taught in 'Time, dates and missing days'.)
- **The first days have no full week.** On 4 September 2016, the first day, any frame holds one row: `avg()` says 72.89, `sum() / 7` says 10.41, and neither is a seven-day average, because there are not seven days of history. Mark such days (our view has a column `full_week`) or leave them off the chart.

### 4. The default frame, and the trap of ties

What happens when you write `OVER (ORDER BY day)` with **no frame**? The PostgreSQL 19 documentation says: "The default framing option is `RANGE UNBOUNDED PRECEDING`, which is the same as `RANGE BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW`. With `ORDER BY`, this sets the frame to be all rows from the partition start up through the current row's last `ORDER BY` peer. Without `ORDER BY`, this means all rows of the partition are included in the window frame." Two rules follow:

- **With ORDER BY**, the default frame ends at the current row **and its peers**. **Peers** (or *ties*) are rows that are equal in the window's `ORDER BY`: all orders of one day, when the window is ordered by day. In RANGE mode, `CURRENT ROW` means "up to the last peer of the current row"; in ROWS mode it means the row itself.
- **Without ORDER BY**, the frame is the whole partition. That is why `sum(revenue) OVER ()` is the grand total on every row, and why `sum(revenue) OVER (ORDER BY day)` is suddenly a running total: adding `ORDER BY` changes the frame.

**Trap 1, ties.** We computed a running total over the 98,666 **orders** (one row per order), ordered by the day each was placed. Without a frame, all 1,166 orders of Black Friday got the same running total, 5,188,472.27, the total at the **end** of that day: RANGE took all of the day's peers at once. With `ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW` and `order_id` as a tie-breaker, the total grew order by order: the first order of Black Friday (397.00) shows 5,036,215.53. The two versions disagreed on **98,050 of the 98,666 orders**; the default produced only 616 different values, one per day. The 616 orders where they agreed are exactly the last order of each day. Over the 616 **daily** rows, where no two rows share a day, the two versions agreed on every row.

So: **write the frame every time**, and with ROWS add a **tie-breaker** (a unique column at the end of `ORDER BY`, 'SELECT and the order of execution'): without one, rows with equal values may come in any order, and a running total over them can differ between two runs of the same query.

### 5. FIRST_VALUE and LAST_VALUE

`FIRST_VALUE(x)` gives the value of x in the **first row of the frame**, `LAST_VALUE(x)` in the **last row of the frame**, and `NTH_VALUE(x, n)` in the n-th row. "The revenue of the first and the last day of each month" seems easy: `PARTITION BY` the month, `ORDER BY day`.

**Trap 2, LAST_VALUE.** With the default frame, the frame of each day ends at that day. So `FIRST_VALUE` is right (the frame always starts at the month's first day: 19,383.61 for November 2017), but `LAST_VALUE` returns **the current day's own revenue**: on 2 November it says 21,263.73, not the 31,322.74 of 30 November. It was wrong on **592 of the 616 days**: right only on the last day of each of the 24 months. The documentation warns about it: the default frame "is likely to give unhelpful results for `last_value`". The fix is the whole partition as the frame:

```sql
last_value(revenue) OVER (PARTITION BY date_trunc('month', day) ORDER BY day
                          ROWS BETWEEN UNBOUNDED PRECEDING AND UNBOUNDED FOLLOWING)
```

(`date_trunc('month', day)` cuts a date back to the first day of its month, so all days of November get the same value.) Another fix: `FIRST_VALUE` with `ORDER BY day DESC`, whose first row is the last day. PostgreSQL 19 also added `IGNORE NULLS` to these functions: `last_value(x) IGNORE NULLS` skips rows where x is NULL, which older versions did not allow.

### 6. Share of total

A **share of total** is a part divided by the whole:

```
share = 100 × part / whole
```

Read it as "a hundred times the part, divided by the whole". Customers in the state of Sao Paulo (SP) bought for 5,202,955.05 reais: 100 × 5,202,955.05 / 13,591,643.70 = **38.28%**. In SQL the whole comes from a window with an empty `OVER ()`, so the part and the whole sit on the same row:

```sql
SELECT customer_state, sum(price) AS revenue,
       100 * sum(price) / sum(sum(price)) OVER () AS percent
FROM ... GROUP BY customer_state;
```

`sum(sum(price)) OVER ()` looks odd but is logical: window functions run **after** `GROUP BY` (in the order of execution they come after HAVING and before ORDER BY and LIMIT). The inner `sum(price)` belongs to `GROUP BY` and gives one value per state; the outer `sum(...) OVER ()` adds up those 27 values.

- **Share inside a group:** `PARTITION BY` the group. "What share of each month's revenue did the category health_beauty make?" is `revenue / sum(revenue) OVER (PARTITION BY month)`: in 2018 it grew from 7.63% in January to 14.13% in August.
- **Cumulative share:** a running total of the shares, biggest first: `sum(...) OVER (ORDER BY revenue DESC ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) / total`. SP, Rio de Janeiro (RJ) and Minas Gerais (MG) together make **63.37%**, and **7 of the 27 states** make 80% of the revenue. This is the start of a **Pareto analysis** ("which few make most of it?").

**Trap 3, ORDER BY in the whole.** Add `ORDER BY day` to the denominator, `sum(revenue) OVER (PARTITION BY month ORDER BY day)`, and the frame shrinks to "the month so far": each day is divided by a smaller number. The 30 "shares" of November 2017 added up to **446.68%** instead of 100%.

**Trap 4, filtering first.** `WHERE` runs **before** window functions. With `WHERE customer_state IN ('SP', 'RJ')`, the "whole" is only SP plus RJ, and SP's share jumped from 38.28% to **74.04%**. Compute the shares over everything in a CTE, and filter in the outer query. The same holds for running totals: a WHERE that keeps only 2018 makes a running total that starts at 0 on 1 January 2018.

### 7. What a window costs

How does the database compute a window? The plan (the list of steps PostgreSQL chooses, 'Indexes and query plans') shows a `Sort` by the partition and order columns, then a `WindowAgg` step that walks the sorted rows once. A running total is one pass: for each row, add its value to the total so far.

Before window functions existed (they came into the SQL standard in 2003, and into PostgreSQL in version 8.4, 2009), people wrote a running total with a **correlated subquery** (for each row, a query that adds up all earlier rows) or a **self-join** (pair each row with every earlier row, then group). Both give the right numbers and both do far more work: n rows make n × (n + 1) / 2 pairs. On our server, with medians of several runs:

| Running total of | Window function | Correlated subquery | Self-join |
|---|---|---|---|
| 616 days (190,036 pairs) | 0.93 ms | 32.5 ms | 49.2 ms |
| the first 1,000 orders (500,500 pairs) | | | 192 ms |
| the first 2,000 orders (2,001,000 pairs) | | | 763 ms |
| the first 4,000 orders (8,002,000 pairs) | | | 2,906 ms |
| all 98,666 orders | 91 ms | | not run: 4.9 billion pairs |

Each doubling of the orders made the self-join about four times slower, as O(n²) says (work that grows with the square of the rows, 'Drill: count things with Python'); the window function ran over **all** orders in 91 ms.

**Frames that move.** A running total only adds. A seven-row frame must also **take out** the row that leaves it. For `sum` over exact numbers (`numeric`) PostgreSQL subtracts the leaving value; the documentation calls this a **moving-aggregate mode** with an **inverse transition function**. `max` has no such reverse step (when the biggest value leaves, the new biggest is unknown), and neither has `sum` over `float8` (floating-point numbers, which are only close: 10²⁰ + 1 − 10²⁰ gives 0 instead of 1, an example from the docs). For them PostgreSQL adds up the whole frame again for every row, so the time grows with rows × frame length. Over the 98,666 orders:

| Frame of the last N orders | N = 100 | N = 1,000 |
|---|---|---|
| `sum(order_value)`, numeric | 95 ms | 102 ms |
| `max(order_value)` | 1,330 ms | 12,645 ms |
| `sum(order_value::float8)` | 2,845 ms | 27,647 ms |

Ten times the frame, ten times the time for `max`, the same time for the numeric `sum`. The paper of this phase, Leis and others (2015), describes a structure that fixes this: a **segment tree**, a tree of partial results over the sorted rows (the max of each pair of rows, of each four, of each eight...), so that any frame is answered by combining a few stored pieces, in time that grows with log N instead of N (log N is how many times N can be halved until 1 is left: about 10 for a frame of 1,000). For a seven-day frame none of this matters; for "the highest price in the last 10,000 orders" it does.

### Key terms

| Term | Meaning |
|---|---|
| **Running total (cumulative sum)** | The sum of everything from the first row up to the current row: sum(x) OVER (ORDER BY ... ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) |
| **Year to date** | A running total that starts again on 1 January: PARTITION BY the year |
| **Window frame** | The rows a window function uses for the current row, from a start to an end; it moves with the current row |
| **UNBOUNDED PRECEDING / FOLLOWING** | The first / the last row of the partition, as a bound of the frame |
| **CURRENT ROW** | The current row as a bound; in RANGE and GROUPS mode it takes the current row's peers too |
| **ROWS** | A frame counted in rows: 6 PRECEDING is the 6 rows before |
| **RANGE** | A frame counted in values of the one ORDER BY column: INTERVAL '6 days' PRECEDING is every row of the last 6 days before |
| **GROUPS** | A frame counted in groups of peers: 6 PRECEDING is the 6 groups of equal values before |
| **Peers (ties)** | Rows that are equal in the window's ORDER BY, such as all orders of one day |
| **Default frame** | The frame used when none is written: with ORDER BY, RANGE BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW (up to the last peer); without ORDER BY, the whole partition |
| **Moving average** | The average of the last few values, recomputed for every row; trailing (past only) or centered (past and future) |
| **FIRST_VALUE / LAST_VALUE / NTH_VALUE** | The value in the first / last / n-th row of the frame; LAST_VALUE needs a frame that reaches the end of the partition |
| **WINDOW clause** | WINDOW w AS (...) at the end of a query: a name for a window that several columns use with OVER w |
| **Share of total** | A part divided by the whole: x / sum(x) OVER (); with PARTITION BY, the share inside a group |
| **Cumulative share** | The running total of the shares, biggest first: "the top 3 states make 63.37%" |
| **Pareto analysis** | Finding the few items that make most of a total, such as the 7 states that make 80% of the revenue |
| **Inverse transition function (moving-aggregate mode)** | The step that takes a leaving row back out of an aggregate, such as subtracting it from a sum; without it, a moving frame is added up again for every row |
| **Segment tree** | A tree of partial results over sorted rows that answers any frame from a few stored pieces; proposed for window functions by Leis and others (2015) |

### Common mistakes

- Leaving out the frame and getting `RANGE ... CURRENT ROW`: over rows with ties, every peer gets the total at the end of its group (98,050 of 98,666 orders differed).
- A running total with ROWS but no tie-breaker: rows with equal values come in any order, and the numbers can change from run to run.
- `LAST_VALUE` with the default frame: it returns the current row's value, not the last row's (wrong on 592 of 616 days).
- "The last 7 rows" on data with gaps: `ROWS 6 PRECEDING` reached back eleven weeks on 23 December 2016. Use `RANGE INTERVAL '6 days' PRECEDING`, or fill the missing days first.
- Dividing by the rows (`avg()`) when missing days are zero days: divide the sum by 7.
- Showing the first six days of a seven-day average as if they were full weeks.
- Writing `ORDER BY` inside a window meant to be a total: `sum(x) OVER (PARTITION BY month ORDER BY day)` is a running total, and the "shares" add up to 446.68%.
- Filtering with WHERE before the window: the whole becomes only what was kept (SP 74.04% instead of 38.28%). Compute in a CTE, filter outside.
- Writing a window function in WHERE: WHERE runs before windows exist. Filter in an outer query.
- Writing a running total as a self-join or a correlated subquery: same answer, work that grows with the square of the rows.
- A moving max or a float8 moving sum over a long frame: PostgreSQL adds up the whole frame for every row.

### Read more

- PostgreSQL 19 docs, [*Window Function Calls*](https://www.postgresql.org/docs/19/sql-expressions.html#SYNTAX-WINDOW-FUNCTIONS): the frame clause, ROWS, RANGE and GROUPS, EXCLUDE, and the default frame (the quote of part 4).
- PostgreSQL 19 docs, [*Window Functions*](https://www.postgresql.org/docs/19/functions-window.html): FIRST_VALUE, LAST_VALUE, NTH_VALUE, IGNORE NULLS, and the warning about LAST_VALUE; and the [tutorial](https://www.postgresql.org/docs/19/tutorial-window.html).
- PostgreSQL 19 docs, [*Moving-Aggregate Mode*](https://www.postgresql.org/docs/19/xaggr.html#XAGGR-MOVING-AGGREGATES): why sum over numeric is fast over a moving frame and sum over float8 is not.
- The paper of this phase: Viktor Leis, Kan Kundhikanjana, Alfons Kemper and Thomas Neumann, [*Efficient Processing of Window Functions in Analytical SQL Queries*](https://www.vldb.org/pvldb/vol8/p1058-leis.pdf), VLDB 2015. Section 4.3 explains the segment tree.

## Practice

Everything runs in one **terminal** (the text window where you type commands), in the project folder: `cd ~/orbit`, with the database running (`docker compose -f infra/docker-compose.yml ps` says `healthy`). No graphics card is needed.

The SQL of this iteration is in the folder [`sql/039-window-functions-running-totals/`](../../sql/039-window-functions-running-totals/). Every file starts with a comment that says how to run it and what it does. They all run the same way: **psql** (PostgreSQL's tool for SQL) inside the container reads the file from this computer:

```bash
docker exec -i orbit-postgres psql -U orbit -d orbit < sql/039-window-functions-running-totals/FILE.sql
```

(`docker exec -i` runs a command inside the container `orbit-postgres` and passes it what comes after `<`, the file; `-U orbit` is the user, `-d orbit` the database.) The four practice files only read; each takes a second or two.

**What stays in the database after this practice:** the view `daily_revenue_trend` (step 5). To remove it: `DROP VIEW daily_revenue_trend;`. Reloading the shop with the loader deletes it; run `revenue_trend.sql` again afterwards.

### 1. A running total and year to date (2 min)

[`practice_1_running_total.sql`](../../sql/039-window-functions-running-totals/practice_1_running_total.sql) makes one row per day, adds a **running total** (the sum from the first day to this one) with `sum(revenue) OVER (ORDER BY day ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW)`, checks it against the total of all items, starts it again every 1 January with `PARTITION BY`, finds the day it passed half, and computes it once more without any window function.

```bash
docker exec -i orbit-postgres psql -U orbit -d orbit \
    < sql/039-window-functions-running-totals/practice_1_running_total.sql
```

What to look at:

- The Black Friday week: the running total jumps by 152,653.74 on 24 November 2017, from 5,035,818.53 to 5,188,472.27.
- The check: `last_running_total` and `all_items` both say 13591643.70.
- Year to date: 6,155,806.98 on 31 December 2017, then 6,948.21 on 1 January 2018. In the file, see why the dates are chosen in the **outer** query: a WHERE inside the step with the window would cut the history short.
- Half of all revenue: reached on 2018-01-19 (50.05%). The window `sum(revenue) OVER ()`, with nothing in the brackets, is the grand total on every row.
- Part 5: the window function, a **correlated subquery** (a query inside the query that runs once per day) and a **self-join** (the days joined with themselves) all print `616 | 13591643.70`. Same answer; step 5 measures the price.

### 2. A seven-day average, ROWS against RANGE (2 min)

[`practice_2_moving_average.sql`](../../sql/039-window-functions-running-totals/practice_2_moving_average.sql) computes the **moving average** (the average of the last seven days, for every day) and puts the two kinds of frame side by side: **ROWS** (counted in rows) and **RANGE** (counted in days of the `ORDER BY` column).

```bash
docker exec -i orbit-postgres psql -U orbit -d orbit \
    < sql/039-window-functions-running-totals/practice_2_moving_average.sql
```

What to look at:

- Part 1: around Black Friday the raw revenue goes 44,712.88, 152,653.74, 60,923.48; the average goes 31,524.93, 49,159.88, 54,544.19, rises to 62,750.05 on 29 November and drops to 44,741.20 on 1 December, the day Black Friday leaves the seven days.
- Part 2: on 2016-12-23, `rows_reach_back_to` is 2016-10-05 and `range_reach_back_to` is 2016-12-23. The ROWS average is 5,573.45, the RANGE one 1.56. On 2016-10-10, with no gap nearby, both say 6,992.03.
- Part 3: the two disagree on 15 days, all in September, October and December 2016, January 2017 and September 2018: the months with gaps.
- Part 4: the first day, 2016-09-04: `avg_of_rows` 72.89, `sum_over_7` 10.41. Neither is a real seven-day average yet.
- Part 5: RANGE on raw rows: the seven-day sum computed straight from the 98,666 orders gives 344,119.16 for Black Friday, the same as from the daily rows. GROUPS (counted in days that have orders) gives the same here, because every day of November 2017 had orders.

### 3. The default frame and its traps (2 min)

[`practice_3_default_frame.sql`](../../sql/039-window-functions-running-totals/practice_3_default_frame.sql) leaves the frame out on purpose. The **default frame** with `ORDER BY` is `RANGE BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW`, which ends at the last **peer** (a row equal in the `ORDER BY`) of the current row.

```bash
docker exec -i orbit-postgres psql -U orbit -d orbit \
    < sql/039-window-functions-running-totals/practice_3_default_frame.sql
```

What to look at:

- Part 1: four orders of Black Friday. `default_frame` is 5188472.27 on all of them; `rows_frame` grows by each order's value: 5036215.53, 5036314.53 (+99.00), 5036594.43 (+279.90).
- Part 2: `98666 | 98050 | 616 | 98666`: the default frame gave only 616 different values, one per day. Over days, `616 | 0`: no ties, no difference.
- Part 3: for November 2017, `first_day` is 19383.61 on every row (right), `last_day_default` changes every day (wrong), `last_day_whole` is 31322.74 on every row (right). Then `616 | 592`.
- Part 4: the shares of November's days add up to 100.00 without `ORDER BY` and to 446.68 with it.

### 4. Shares of the total (2 min)

[`practice_4_share_of_total.sql`](../../sql/039-window-functions-running-totals/practice_4_share_of_total.sql) divides parts by wholes: each state by all states (`sum(sum(i.price)) OVER ()`: the inner sum per state from `GROUP BY`, the outer one over the 27 grouped rows), the **cumulative share** (the running total of the shares, biggest first), a category by its month (`PARTITION BY month`), and a share spoiled by filtering first.

```bash
docker exec -i orbit-postgres psql -U orbit -d orbit \
    < sql/039-window-functions-running-totals/practice_4_share_of_total.sql
```

```
 state |  revenue   | percent | cumulative_percent
-------+------------+---------+--------------------
 SP    | 5202955.05 |   38.28 |              38.28
 RJ    | 1824092.67 |   13.42 |              51.70
 MG    | 1585308.03 |   11.66 |              63.37
 RS    |  750304.02 |    5.52 |              68.89
 ...
```

Then: 7 of the 27 states are needed for 80%; health_beauty's share of each month of 2018, from 7.63% to 14.13%; and SP's share, 38.28 when computed over all states and 74.04 when `WHERE` kept only SP and RJ first.

### 5. Save the chart and the library, and measure (2 min)

[`revenue_trend.sql`](../../sql/039-window-functions-running-totals/revenue_trend.sql) is the product of this iteration. It creates the **view** `daily_revenue_trend` (a saved query that runs again on every read): one row per day with sales, with `orders`, `revenue`, `running_total`, `year_to_date`, `revenue_7_days` and `avg_7_days` (the last seven calendar days, RANGE, divided by 7), `days_with_sales_7`, and `full_week` (false for the first two days, whose seven days start before the data). Every frame is written out.

```bash
docker exec -i orbit-postgres psql -U orbit -d orbit -v ON_ERROR_STOP=1 -1 \
    < sql/039-window-functions-running-totals/revenue_trend.sql
docker exec orbit-postgres psql -U orbit -d orbit -c \
    "SELECT * FROM daily_revenue_trend WHERE day BETWEEN '2017-11-23' AND '2017-11-25';"
```

(`-v ON_ERROR_STOP=1` stops at the first error; `-1` runs the file as one transaction, all or nothing.) Noor's chart now reads the same numbers for everyone.

[`library.sql`](../../sql/039-window-functions-running-totals/library.sql) holds this iteration's part of the phase's **library**: eight questions in plain English, each with a name and the verified SQL that answers it (running total, year to date, seven-day average, the day of half the revenue, state shares, states for 80%, a category's share of each month, first and last day of each month). Open it and read the questions. Later, the assistant is tested on such questions: its SQL passes when it gives the same result as the SQL saved here.

Finally, the measurements and the tests:

```bash
uv run python sql/039-window-functions-running-totals/time_running_totals.py
uv run pytest tests/test_running_totals.py
```

[`time_running_totals.py`](../../sql/039-window-functions-running-totals/time_running_totals.py) stores the days and the orders in two **temporary tables** (tables only its own connection sees, deleted at its end), then times the three ways of a running total and the moving frames, each as the **median** (the middle value of several runs, so that one slow run does not count much: other programs use the same server). It takes about three minutes. Ours:

```
Running total of the 616 days, medians of 7 runs:
  window function             0.93 ms   days 616, last total 13591643.70
  correlated subquery        32.46 ms   days 616, last total 13591643.70
  self-join                  49.16 ms   days 616, last total 13591643.70
Running total of the orders (window: 7 runs, self-join: 3 runs):
  window function, all 98,666 orders      91.4 ms   last total 13591643.70
  self-join, first 1,000 orders      192.1 ms   500,500 pairs
  self-join, first 2,000 orders      763.1 ms   2,001,000 pairs
  self-join, first 4,000 orders     2906.4 ms   8,002,000 pairs
A frame of the last N orders, over all orders (3 runs):
  sum(order_value)  numeric  N =   100      95.3 ms
  sum(order_value)  numeric  N = 1,000     102.2 ms
  max(order_value)           N =   100    1329.6 ms
  max(order_value)           N = 1,000   12644.8 ms
  sum(order_value::float8)   N =   100    2845.2 ms
  sum(order_value::float8)   N = 1,000   27646.5 ms
```

We ran it three times; the medians stayed close: the window over the days 0.93 ms every time, the correlated subquery 32 to 34 ms, the self-join over the days 49 to 53 ms, the window over all orders 83 to 91 ms, the self-join on 4,000 orders 2.8 to 3.0 s, the numeric moving sum 95 to 106 ms, the moving max over 1,000 orders 12.6 to 13.1 s and the float8 sum 27.5 to 27.6 s. Yours will differ a little: other programs use the same server.

[`tests/test_running_totals.py`](../../tests/test_running_totals.py) checks without a database that every entry of `library.sql` has a question, a name and a query, and that every window in it names its frame. With the database, it compares the view day by day with a running total and a seven-calendar-day sum written in plain Python, runs every library query, and checks the numbers of this page; those tests are skipped when the database is not running.

### What you built

- The view `daily_revenue_trend`, Noor's chart with a running total, year to date and a seven-day average: [`revenue_trend.sql`](../../sql/039-window-functions-running-totals/revenue_trend.sql)
- Eight verified question-and-SQL pairs for the phase's library: [`library.sql`](../../sql/039-window-functions-running-totals/library.sql)
- Four practice files with running totals, moving averages, the default frame's traps and shares, and a timing script: [`sql/039-window-functions-running-totals/`](../../sql/039-window-functions-running-totals/)
- Tests: [`tests/test_running_totals.py`](../../tests/test_running_totals.py)

**For the assistant:** daily revenue, its running total, year to date and the seven-day average come from `daily_revenue_trend`. Revenue there is the sum of item prices, all statuses. For a seven-day average, use calendar days (RANGE), never "the last seven rows". After the loader runs, `revenue_trend.sql` must be run again.

## Quiz after

These questions are about what you built and saw. Write your answer on the **Your answer** line under each question. Answer all 10 first, and only then check them in [Answers: quiz after](#answers-quiz-after) at the end of this page.

Reminder: a **window function** computes over other rows and keeps every row, `OVER (...)`; its **frame** is the rows it uses for the current row; **ROWS** counts rows, **RANGE** counts values of the `ORDER BY` column; **peers** are rows that are equal in that `ORDER BY`.

**1.** The last running total of the 616 days was 13,591,643.70, the same as `sum(price)` over all items. What does that show?

- A. That the running total was computed with a self-join
- B. That no day was lost and none counted twice: the running total reconciles with the source
- C. That the default frame was used
- D. That every day of the two years had a sale

**Your answer:**

**2.** The year-to-date column showed 6,155,806.98 on 31 December 2017 and 6,948.21 on 1 January 2018. What made it start again?

- A. The ROWS frame holds at most 365 rows
- B. The data has a gap on 1 January
- C. RANGE resets at every new month
- D. `PARTITION BY extract(year FROM day)`: each year is its own partition, and a frame never crosses into another partition

**Your answer:**

**3.** On 23 December 2016, the seven-day average with `ROWS BETWEEN 6 PRECEDING AND CURRENT ROW` was 5,573.45, and with `RANGE BETWEEN INTERVAL '6 days' PRECEDING AND CURRENT ROW` divided by 7 it was 1.56. Why?

- A. The 73 days before had no sales and so no rows: the 6 rows before reached back to 5 October, while the 6 days before held no rows at all
- B. RANGE skips the current row
- C. ROWS counts each order, RANGE each day
- D. avg() rounds differently from sum()

**Your answer:**

**4.** Black Friday brought 152,653.74, but its seven-day average was 49,159.88. Where does 49,159.88 come from?

- A. The average of all days of November 2017
- B. The revenue of 18 to 24 November 2017, 344,119.16, divided by 7
- C. Black Friday's revenue divided by 7
- D. The running total divided by the number of days so far

**Your answer:**

**5.** A running total over orders with `OVER (ORDER BY day)` and no frame gave all 1,166 orders of Black Friday the same value, 5,188,472.27. Why?

- A. PostgreSQL sorts orders of the same day at random and averages them
- B. The orders of Black Friday all had the same value
- C. The default frame is RANGE BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW: it ends at the current row's last peer, so every order of that day includes all orders of that day
- D. sum() cannot add more than 1,000 rows at once

**Your answer:**

**6.** Over the 616 daily rows, the default frame and `ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW` agreed on every row. Why, when over orders they disagreed on 98,050?

- A. There is one row per day, so no row has a peer: RANGE's "up to the last peer" ends at the row itself, exactly where ROWS ends
- B. PostgreSQL turns RANGE into ROWS when a table is small
- C. Daily revenue has no NULLs
- D. The view uses GROUPS

**Your answer:**

**7.** "The revenue of the last day of the month" with `last_value(revenue) OVER (PARTITION BY month ORDER BY day)` was wrong on 592 of 616 days. What is wrong, and what fixes it?

- A. LAST_VALUE needs PARTITION BY the year; add it
- B. LAST_VALUE does not work on numeric; cast to float8
- C. The default frame ends at the current day, so the last row of the frame is the current day; give the window the frame ROWS BETWEEN UNBOUNDED PRECEDING AND UNBOUNDED FOLLOWING
- D. The days were not sorted; add a tie-breaker

**Your answer:**

**8.** Each day's share of its month added up to 100.00% for November 2017 with `sum(revenue) OVER (PARTITION BY month)` and to 446.68% with `sum(revenue) OVER (PARTITION BY month ORDER BY day)`. Why?

- A. ORDER BY counts every day twice
- B. The second version includes the days of October
- C. Shares can never add up to exactly 100%
- D. With ORDER BY, the frame ends at the current day, so the denominator is "the month so far", a smaller number for every day but the last

**Your answer:**

**9.** SP's share of revenue was 38.28% computed over all states, and 74.04% after `WHERE customer_state IN ('SP', 'RJ')`. Why?

- A. RJ customers are counted twice
- B. The second query used the default frame
- C. WHERE runs before window functions, so the "whole", `sum(sum(price)) OVER ()`, was only SP plus RJ
- D. 74.04% is the share of SP's orders, not of its revenue

**Your answer:**

**10.** Over the 98,666 orders, a moving `max` over the last 1,000 orders took about 12.6 seconds, and a moving numeric `sum` over the same frame about 102 ms. Why?

- A. For a numeric sum PostgreSQL subtracts the row that leaves the frame (an inverse transition); max cannot be undone that way, so the whole frame is gone through again for every row
- B. max must sort the whole table for every row
- C. The sum was read from an index
- D. max works on text and must convert every value

**Your answer:**

**Done?** Check yourself in [Answers: quiz after](#answers-quiz-after).

## Interview questions

After this iteration you can answer these. Pick two, say your answer out loud in under 2 minutes, then compare with the [model answers](#answers-interview-questions) at the end of this page.

A few words appear in almost every question:

- **Window function:** a calculation over other rows that keeps every row, written `function(...) OVER (PARTITION BY ... ORDER BY ... frame)`.
- **Frame:** the rows the function uses for the current row, such as `ROWS BETWEEN 6 PRECEDING AND CURRENT ROW`.
- **ROWS / RANGE:** a frame counted in rows / in values of the `ORDER BY` column, such as days.
- **Running total / moving average:** the sum from the first row up to this one / the average of the last few rows, recomputed for every row.

### Data engineering

**1. Calculate a 7-day moving average of revenue. What is the difference between ROWS and RANGE?**

*Think of one row per day, the frame, days without sales, the first six days, and what ROWS and RANGE count.*

**2. Write a running total of revenue per day. How would you do it without window functions, and why is that worse?**

*Think of the frame from the first row to the current one, a check against the total, and how many pairs a self-join makes.*

**3. What is the default window frame, and why does it surprise people? Where does it bite with FIRST_VALUE and LAST_VALUE?**

*Think of what happens with and without ORDER BY, of ties, and of where the frame ends.*

**4. Show each category's share of total revenue, and its share within each month, in one query.**

*Think of an empty OVER (), PARTITION BY, the nested sum(sum(...)), and what WHERE does before a window.*

**5. Why can a moving maximum be much slower than a moving sum? How does a database compute window functions?**

*Think of sorting, one pass, a row that leaves the frame, and the paper of this phase.*

### From the question banks

The folder [questions/](../../questions/) holds three lists of interview questions, with an estimate of how often each one is asked: **AI** (AI engineering), **DE** (data engineering) and **ML** (machine learning engineering). The number is the question's number in its list. This iteration prepares you for the questions below. Ask yourself each one. The last column says where on this page the answer is.

| Bank | Question | Where the answer is |
|---|---|---|
| DE 4 | Write a running total with SUM() OVER | [Interview question 2](#answers-interview-questions), [Theory, part 1](#1-from-one-total-per-day-to-a-total-so-far), [Practice, step 1](#1-a-running-total-and-year-to-date-2-min) |
| DE 14 | A rolling 7-day average; what is the difference between ROWS and RANGE? | [Interview question 1](#answers-interview-questions), [Theory, part 3](#3-the-seven-day-moving-average-and-rows-against-range), [Practice, step 2](#2-a-seven-day-average-rows-against-range-2-min) |
| DE 21 | Each row's share of its group's total | [Interview question 4](#answers-interview-questions), [Theory, part 6](#6-share-of-total), [Practice, step 4](#4-shares-of-the-total-2-min) |
| DE 26 | FIRST_VALUE and LAST_VALUE: the frame trap | [Interview question 3](#answers-interview-questions), [Theory, part 5](#5-first_value-and-last_value), [Practice, step 3](#3-the-default-frame-and-its-traps-2-min) |
| DE 37 | The default window frame and its pitfalls | [Interview question 3](#answers-interview-questions), [Theory, part 4](#4-the-default-frame-and-the-trap-of-ties), [Practice, step 3](#3-the-default-frame-and-its-traps-2-min) |

## Finish

1. Add a row for this iteration to the [progress table](../README.md#progress), with your two quiz scores and the date, for example:

```
| 039 | [Window functions: running totals](phase-04-analytics-sql/039-window-functions-running-totals.md) | Build | 6/10 | 9/10 | 2027-02-15 |
```

2. Add what you measured to the [scoreboard](../../docs/scoreboard.md), with your own numbers from step 5 of the practice (put the next free number in the first column):

```
| N | 039 · Window functions: running totals | Running total over all 98,666 orders with a window function | 91 ms | a self-join on only the first 4,000 orders: 2,906 ms | `uv run python sql/039-window-functions-running-totals/time_running_totals.py` |
| N+1 | 039 · Window functions: running totals | Moving sum (numeric) over the last 1,000 of 98,666 orders | 102 ms | a moving max over the same frame: 12,645 ms | `uv run python sql/039-window-functions-running-totals/time_running_totals.py` |
```

3. Update the counts in the README (how many iterations you have finished, how ready you are for each interview, how far the next milestone is):

```bash
uv run python scripts/build_roadmap.py
```

4. Save a snapshot of your work in git (the project's history) and upload it:

```bash
git status
git add -A
git commit -m "Iteration 039: window functions, running totals"
git push
```

## Answers

Open each part only after you have answered its questions.

### Answers: quiz before

**1. C.** Taught in 'SELECT and the order of execution', theory part 4. GROUP BY makes one group per different value, and the answer has one row per group; an aggregate function such as `count(*)` turns each group into one number. That squashing is exactly what a window function avoids: this iteration keeps all 616 daily rows and adds a running total to each.
*Why not the others:* A: no customer lacks a state, and NULLs would form one group of their own, not disappear. B: no row is picked; all of them are counted. D: there is no LIMIT in the query.

**2. D.** Taught in 'SELECT and the order of execution', theory part 5. WHERE runs before the rows are grouped, so the sums do not exist yet; HAVING runs after grouping and may use them. Window functions come even later, after HAVING: so they cannot stand in WHERE or HAVING either, and this iteration filters their results in an outer query.
*Why not the others:* A: ORDER BY sorts; it does not filter. B: count is an aggregate function too, and gets the same error. C: DISTINCT removes repeated rows; it does not test a sum.

**3. B.** Taught in 'NULL: the value that is not there', theory part 3. `sum`, `avg`, `min` and `max` skip NULLs, and `count(x)` counts only the rows where x is not NULL. A running total over a column with NULLs therefore simply does not grow on those rows.
*Why not the others:* A: the sum of values that are not all NULL is a number; only the sum of nothing or of NULLs only is NULL. C: count(x) skips the NULL; count(*) would say 3. D: aggregate functions are made to work around holes.

**4. A.** Taught in 'Joins and their traps', theory part 6. Reconciling means checking a total after a transformation against a source you trust. This iteration does it twice: the last running total and the view's revenues must both say 13,591,643.70.
*Why not the others:* B: normalizing is about how tables are split ('Keys and normal forms'). C: an index finds rows; it does not check a total. D: a rollback undoes a transaction; it is not a check.

**5. B.** Taught in 'CTEs, subqueries and views', theory part 3 (and the fix is named in 'SELECT and the order of execution'). A CTE computes the alias in one step; the next step reads it like a column of a table, so its WHERE can use it. This iteration does the same with every window result: compute the running total or the share in a step, filter outside.
*Why not the others:* A: quotes only allow unusual names; the alias still does not exist at WHERE time. C: HAVING without GROUP BY treats the whole table as one group, and runs before SELECT too. D: LIMIT 6000 keeps 6,000 rows, whatever their total.

**6. A.** Taught in 'Indexes and query plans', theory part 8. `::type` is a cast, a change of type. `::date` keeps the day and drops the time, which is how this iteration puts every order on its day of purchase.
*Why not the others:* B: rounding to the hour is `date_trunc('hour', ...)`. C: a cast builds nothing; an index needs CREATE INDEX. D: that would be `::text`.

**7. D.** Taught in 'SELECT and the order of execution', theory parts 3 and 9. `order_items` has one row per item, so an order appears once per item. `count(DISTINCT order_id)` counts different orders. The view of this iteration counts its daily orders the same way.
*Why not the others:* A: count(*) counts every row, NULLs or not. B: DISTINCT makes counting slower, not faster: it must remember every value. C: count(*) counts rows.

**8. B.** Taught in 'Drill: count things with Python', theory part 4. O(n²) means the work grows with the square of n: 10 times the rows, 10² = 100 times the work. That is why this iteration's self-join, which pairs every order with every earlier one, got about four times slower each time the orders doubled.
*Why not the others:* A: 10 times is O(n), linear growth. C: 1,000 times would be O(n³), three loops inside each other. D: 10,000 times would be O(n⁴).

**9. C.** Taught in 'Messages, roles and the context window', theory part 6. A sliding window keeps only the newest part in view, and the view moves forward with every new turn. A seven-day moving average is the same idea applied to days: for every day, only the last seven are in view.
*Why not the others:* A: the token budget is how much room the conversation may take, not the rule for dropping turns. B: prompt versioning names and tracks prompts. D: the KV cache is the model's notes about tokens it has read.

**10. D.** Taught in 'Prompting techniques', theory part 3. A test question shown as an example gives a free right answer, and the score lies: this is leakage. The same rule will hold for this phase's library: when it becomes the assistant's exam, the questions used as examples must be kept apart from the questions it is tested on.
*Why not the others:* A: length is a cost, not the reason. B: models do not refuse questions they have seen; they get them right too easily. C: test questions are not harder by nature.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress).

Now go back up and read the [theory](#theory).

### Answers: quiz after

**1. B.** The running total of the last day adds up every day, so it must equal the total of all items. It did, to the cent: no day was lost by the join or counted twice. This is reconciling, and the test of this iteration checks it on the view.
*Why not the others:* A: the window function gives the same total; the check says nothing about the method. C: the frame was written out (ROWS); and with one row per day the default would give the same. D: 114 days had no sale; a missing day adds zero.

**2. D.** PARTITION BY splits the rows into groups, here years, and every window starts again in each group: a frame never reaches into another partition. So the first row of 2018 sees only itself: 6,948.21.
*Why not the others:* A: ROWS frames have no size limit. B: 1 January 2018 had sales (6,948.21). C: RANGE counts values inside one partition; it resets nothing.

**3. A.** A day without a sale has no row. ROWS counts rows, so its 6 rows before 23 December 2016 were the last 6 days with sales, back to 5 October. RANGE counts days on the calendar: the 6 days before held no rows, so the frame held only 23 December (10.90), and 10.90 / 7 = 1.56.
*Why not the others:* B: both frames end at CURRENT ROW, which includes it. C: both ran over the same daily rows. D: rounding cannot turn 1.56 into 5,573.45.

**4. B.** The seven-day average of a day is the sum of that day and the six days before it, divided by 7: 18 to 24 November 2017 made 344,119.16, and 344,119.16 / 7 = 49,159.88. The huge day counts for one seventh, which is why the line is smooth.
*Why not the others:* A: that would be one number for the whole month, not a moving one. C: 152,653.74 / 7 is 21,807.68; the other six days count too. D: that is the average day since the start, which changes slowly and forgets nothing.

**5. C.** Without a frame, with ORDER BY, PostgreSQL uses RANGE BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW. In RANGE mode, CURRENT ROW means "up to the last row equal to this one in the ORDER BY". All orders of 24 November are equal in `ORDER BY day`, so each one's frame ends at the last order of the day: 5,188,472.27 for all of them.
*Why not the others:* A: nothing is averaged; every peer gets the same sum. B: their values differ (397.00, 99.00, 279.90...). D: sum has no such limit.

**6. A.** RANGE's frame ends at the last peer of the current row. With one row per day, a row's only peer is itself, so the frame ends where ROWS ends. Ties are what makes the default frame differ from ROWS.
*Why not the others:* B: PostgreSQL never changes the frame mode. C: NULLs have nothing to do with the end of the frame. D: the view writes ROWS and RANGE; and in practice step 3 there was no view.

**7. C.** LAST_VALUE gives the last row of the frame, and the default frame (with ORDER BY) ends at the current row. So the "last day" is always today, right only on the month's real last day: 24 of 616 days. With `ROWS BETWEEN UNBOUNDED PRECEDING AND UNBOUNDED FOLLOWING`, the frame is the whole month, and the answer is 31,322.74 on every day of November 2017.
*Why not the others:* A: the partition by month was right; the frame was wrong. B: LAST_VALUE works on any type. D: the days were sorted, and one row per day has no ties.

**8. D.** Without ORDER BY the frame is the whole month: every day is divided by the same total, and the parts add up to the whole. With ORDER BY the default frame ends at the current day: 1 November is divided by itself (100%), 2 November by the first two days, and so on. Only the last day gets the true total.
*Why not the others:* A: no row is counted twice; the frames are smaller, not bigger. B: PARTITION BY the month keeps October out of November's frames. C: shares of a whole do add up to 100%, as the first version shows.

**9. C.** WHERE runs before window functions. After `WHERE customer_state IN ('SP', 'RJ')`, only two groups were left, so `sum(sum(price)) OVER ()` was SP plus RJ, 7,027,047.72, and SP's share of that is 74.04%. Compute the shares over all rows in a CTE, then filter.
*Why not the others:* A: nothing is counted twice; the denominator is too small. B: `OVER ()` has no ORDER BY, so its frame is the whole partition. D: both versions divided revenue by revenue.

**10. A.** In moving-aggregate mode, PostgreSQL adds the row that enters the frame and subtracts the row that leaves: the same work for a frame of 100 or 1,000. `max` cannot subtract (if the biggest value leaves, the next biggest is unknown), so PostgreSQL goes through the whole frame again for each of the 98,666 rows: ten times the frame, about ten times the time. A segment tree, from the paper of this phase, would avoid that.
*Why not the others:* B: the rows are sorted once, before the window; the cost is in the frame. C: the temporary table has no index, and windows do not read through one here. D: order_value is a number.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress) next to your quiz-before score.

Next: the [interview questions](#interview-questions).

### Answers: interview questions

Read these only after you have answered out loud. The words in **bold** are the proper technical terms: use them in a real interview. The plain explanation next to each one is for you, so you understand what you are saying.

#### 1. Calculate a 7-day moving average of revenue. What is the difference between ROWS and RANGE?

```sql
WITH daily AS (
    SELECT o.order_purchase_timestamp::date AS day, sum(i.price) AS revenue
    FROM orders AS o JOIN order_items AS i ON i.order_id = o.order_id
    GROUP BY 1
)
SELECT day, revenue,
       sum(revenue) OVER w / 7 AS avg_7_days,
       count(*) OVER w AS days_with_sales     -- 7 when no day is missing
FROM daily
WINDOW w AS (ORDER BY day RANGE BETWEEN INTERVAL '6 days' PRECEDING AND CURRENT ROW)
ORDER BY day;
```

- First **aggregate to one row per day** (the grain of the chart), then put a **window** over the days. The frame is **trailing**: this day and the 6 before.
- **ROWS** counts physical rows: `ROWS BETWEEN 6 PRECEDING AND CURRENT ROW` is 7 rows, whatever dates they have. **RANGE** counts values of the single ORDER BY column: `RANGE BETWEEN INTERVAL '6 days' PRECEDING AND CURRENT ROW` is every row of the last 7 calendar dates. **GROUPS** counts groups of **peers** (equal ORDER BY values).
- They differ in two cases. **Gaps**: a day without sales has no row, so ROWS reaches too far back (on our data, 23 December 2016 reached back to 5 October: 5,573.45 against the true 1.56). **Ties**: with several rows per date, ROWS cuts in the middle of a date, RANGE and GROUPS take whole dates.
- **Edge details:** divide by 7, not `avg()`, if missing days mean zero revenue (or build a **date spine** of all dates and LEFT JOIN, then ROWS is safe); mark or drop the first 6 days, whose window is not full; a **centered** average (`3 PRECEDING AND 3 FOLLOWING`) is smoother but needs future days. Not every database allows RANGE with an offset (SQL Server, for example, allows RANGE only with UNBOUNDED and CURRENT ROW): there, a date spine plus ROWS is the portable way.

#### 2. Write a running total of revenue per day. How would you do it without window functions, and why is that worse?

```sql
SELECT day, revenue,
       sum(revenue) OVER (ORDER BY day ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) AS running_total,
       sum(revenue) OVER (PARTITION BY date_trunc('year', day) ORDER BY day
                          ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) AS year_to_date
FROM daily;
```

- Write the frame explicitly (**ROWS ... CURRENT ROW**), and add a **tie-breaker** if the ORDER BY column is not unique. **PARTITION BY** restarts it per group (year to date, per customer, per store).
- **Check** it: the last value must equal the plain total (ours: 13,591,643.70).
- **Without window functions:** a **correlated subquery** (`(SELECT sum(revenue) FROM daily e WHERE e.day <= d.day)`) or a **self-join** on `e.day <= d.day` with GROUP BY. Both are **O(n²)**: n × (n + 1) / 2 pairs. Ours: the self-join took 192 ms for 1,000 orders, 763 ms for 2,000 and 2,906 ms for 4,000, about four times per doubling; the window function did all 98,666 orders in 91 ms. A window function sorts once (O(n log n)) and walks the rows once.
- In Python, `itertools.accumulate` or pandas `cumsum()` does the same on data already loaded.

#### 3. What is the default window frame, and why does it surprise people? Where does it bite with FIRST_VALUE and LAST_VALUE?

- **With ORDER BY and no frame:** `RANGE BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW`, which ends at the **last peer** of the current row. **Without ORDER BY:** the whole partition. This default comes from the SQL standard; most databases follow it, but check the documentation of yours.
- **Surprise 1, adding ORDER BY changes the result:** `sum(x) OVER (PARTITION BY g)` is the group total; `sum(x) OVER (PARTITION BY g ORDER BY t)` is a running total. A "share of group" written with ORDER BY stops adding up to 100% (ours: 446.68%).
- **Surprise 2, ties:** RANGE takes all peers at once. Our running total over orders by day gave every order of a day the day's end total: 98,050 of 98,666 rows differed from the ROWS version.
- **Surprise 3, LAST_VALUE:** it returns the last row of the **frame**, and the default frame ends at the current row (and its peers), so it returns the current row's value. Ours was wrong on 592 of 616 days. Fix: `ROWS BETWEEN UNBOUNDED PRECEDING AND UNBOUNDED FOLLOWING`, or `FIRST_VALUE` with the order reversed. `FIRST_VALUE` is safe with the default frame, because the frame always starts at the partition's first row. `NTH_VALUE` has the same problem as LAST_VALUE.
- **Rule:** always write the frame for aggregate and value functions; ranking functions and LAG/LEAD ignore it.

#### 4. Show each category's share of total revenue, and its share within each month, in one query.

```sql
SELECT date_trunc('month', o.order_purchase_timestamp)::date AS month,
       p.product_category_name AS category,
       sum(i.price) AS revenue,
       100 * sum(i.price) / sum(sum(i.price)) OVER (PARTITION BY date_trunc('month', o.order_purchase_timestamp)::date) AS pct_of_month,
       100 * sum(i.price) / sum(sum(i.price)) OVER () AS pct_of_all
FROM order_items i JOIN orders o USING (order_id) JOIN products p USING (product_id)
GROUP BY 1, 2;
```

- **Window functions run after GROUP BY and HAVING**, so `sum(sum(price)) OVER (...)` adds up the grouped values: the inner sum is the GROUP BY aggregate, the outer one the window.
- An **empty OVER ()** is the grand total; **PARTITION BY** gives the group's total. **No ORDER BY** in the denominator, or it becomes a running total.
- **Filter after**, not before: a WHERE before the window shrinks the denominator (our SP share went from 38.28% to 74.04%). Wrap the query in a CTE and filter outside.
- Watch **integer division** (cast to numeric or multiply by 100.0) and division by zero (`NULLIF(total, 0)`). A **cumulative share**, a running total of the shares ordered by revenue DESC, answers "how many categories make 80%?" (for states: 7 of 27).

#### 5. Why can a moving maximum be much slower than a moving sum? How does a database compute window functions?

- **How:** partition (hash or sort) and sort by PARTITION BY and ORDER BY, then one pass per window (`Sort` then `WindowAgg` in PostgreSQL's plan). Columns that share a window share the sort; several different windows may need several sorts.
- **Running frames** (UNBOUNDED PRECEDING to CURRENT ROW) only add: O(n) after the sort.
- **Moving frames** must also remove the row that leaves. For `sum`, `count` and `avg` over exact types, PostgreSQL has an **inverse transition function** (subtract): cost independent of the frame length. For `min`, `max`, and `sum` over `float8` (where subtracting is not exact), it recomputes the whole frame for every row: O(n × frame). Ours over 98,666 orders: numeric sum 95 ms / 102 ms for frames of 100 / 1,000; max 1,330 ms / 12,645 ms; float8 sum 2,845 ms / 27,647 ms.
- **The paper's fix**, Leis and others (VLDB 2015): a **segment tree**, a tree of pre-aggregated pieces over the sorted rows, so any frame is combined from O(log n) pieces; it works for any aggregate that can be combined from pieces, such as max and min. Their database system, HyPer, used it.
- **What I would do:** for a moving max over a long frame in PostgreSQL, compute it per day first (fewer rows), shorten the frame, or move the job to an engine with segment trees.

---

<!-- nav:start -->
**Previous:** [038 · Window functions: ranking](038-window-functions-ranking.md) · **Next:** [040 · Window functions: comparing rows in time](040-window-functions-comparing-rows-in-time.md) · [Phase 04: Questions in SQL](README.md) · [Roadmap](../../ROADMAP.md)

**Next milestone:** *A model learns with ten lines of math that you wrote yourself.* (Gradient descent by hand, in 15 iterations)
<!-- nav:end -->
