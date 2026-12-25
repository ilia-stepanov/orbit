# 040 · Window functions: comparing rows in time

`DE` · `Build` · [Phase 04: Questions in SQL](README.md) · 30 minutes

**Goal:** answer "is the shop growing?" on the real data: compare each day with the day before and with the same day a week before, each month with the month before and with the same month a year before, and find every person's second order and how long they waited for it. Save the answers as two views that the rest of Orbit reads, and check them with tests.

**You will learn:** what LAG and LEAD do, and why they count rows and not days; where window functions run in a query, and the trap that follows from it; how to compute a growth rate, a percentage point and the average growth per month; why a Saturday drop is usually the calendar and how a week-over-week comparison removes it; how to find which months of the data are complete; how to find each person's Nth order; and when a window function beats a self-join, measured on this server.

**Words you need first:**

- **SQL and a query:** SQL is the language of databases; a query is a question written in it, `SELECT columns FROM table WHERE condition` ('SELECT and the order of execution').
- **GROUP BY and aggregate functions:** `GROUP BY` puts the rows with the same value into one group; `sum`, `count` and `avg` (the average) turn each group into one value.
- **JOIN and self-join:** a join puts the rows of two tables side by side where a key matches; a self-join joins a table to itself under two names ('Joins and their traps').
- **CTE:** a named step of a query, `WITH name AS (...)`, which the main query reads like a table; a **view** is a saved query with a name ('CTEs, subqueries and views').
- **NULL:** the database's mark for "no value here". Anything calculated with NULL is NULL: `250 - NULL` is NULL ('NULL: the value that is not there').
- **Window function:** a calculation that looks at other rows of the answer and still keeps every row, written `function(...) OVER (...)`. `PARTITION BY` inside `OVER` splits the rows into groups that do not see each other, and `ORDER BY` inside it sorts each group. 'Window functions: ranking' teaches them with `ROW_NUMBER`.
- **psql:** PostgreSQL's own tool for typing SQL, which runs inside the database's container.

> **From Noor, chief executive:** The board asks me one question every quarter: is the shop growing? I need each month next to the month before and next to the same month last year, and I need to know which numbers I can trust, because I once showed a drop that was only a half-finished month. I also keep hearing that people come back to the shop: how many really buy a second time, and how long do they wait?

## How to use this page

Everything for this iteration is on this one page. Work from top to bottom, and do not look at the answers before you have answered.

| Step | What you do | Time |
|---|---|---|
| [Quiz before](#quiz-before) | Answer 10 questions about earlier iterations, then check them | 5 min |
| [Theory](#theory) | Read the ideas behind this iteration | 5 min |
| [Practice](#practice) | Compare days, months and years on the real shop, find second orders, save two views and ten library questions, time a window function against a self-join | 10 min |
| [Quiz after](#quiz-after) | Answer 10 questions about what you did, then check them | 5 min |
| [Interview questions](#interview-questions) | Answer two out loud, then compare with the model answers | 5 min |
| [Finish](#finish) | Write down your scores and what you measured, and save your work | 2 min |
| [Answers](#answers) | All the answers, at the end of the page | |

## Quiz before

All 10 questions come back to what earlier iterations taught. Most are about the SQL of the phase 'The shop's database', which this iteration uses on every line: dividing numbers, NULL, joins, CTEs, indexes and the people behind the orders. Two come from further back: how a language model reads only backwards, and how to send each request to the right model. Each one is marked *review* with the iteration it comes from. Write your answer on the **Your answer** line under each question, or run `uv run python scripts/quiz.py 040` to answer by clicking. Answer all 10 first, and only then check them in [Answers: quiz before](#answers-quiz-before) at the end of this page.

A few words used below: a **table** holds data in rows (records) and columns (kinds of values); a **query** is a question written in SQL, the language of databases; **NULL** is the database's mark for "no value here".

**1.** *(review: 'SELECT and the order of execution')* What does PostgreSQL return for `SELECT 5 / 2, 5 / 2.0`?

- A. 2.5 and 2.5
- B. 2 and 2.5 (a whole number divided by a whole number cuts off the part after the point)
- C. 3 and 2.5
- D. An error: the two columns have different types

**Your answer:**

**2.** *(review: 'SELECT and the order of execution')* A query divides each payment by its number of monthly parts. 2 of the 103,886 payments say 0 parts, and the query has no `NULLIF`. What happens?

- A. Those 2 rows get NULL, the others are computed
- B. Those 2 rows get "infinity"
- C. Those 2 rows are skipped without a word
- D. The whole query stops with `ERROR: division by zero` and returns no rows at all

**Your answer:**

**3.** *(review: 'NULL: the value that is not there')* What is `100 * (250 - NULL) / 200`?

- A. 125
- B. NULL
- C. 0
- D. An error

**Your answer:**

**4.** *(review: 'Joins and their traps')* In `a LEFT JOIN b ON ...`, a row of `a` has no partner in `b`. What does the result hold for it?

- A. Nothing: the row is left out, as in an INNER JOIN
- B. The row, with the columns of `b` copied from the row above
- C. The row once, with NULL (no value) in every column of `b`
- D. An error that names the row without a partner

**Your answer:**

**5.** *(review: 'Joins and their traps')* Per month, a query counts `count(*)` after `orders JOIN order_items`. What does it count?

- A. Items, not orders: an order with three items stands on three rows. Orders need `count(DISTINCT o.order_id)`
- B. Orders, because the join keeps one row per order
- C. Customers
- D. Only the orders that have exactly one item

**Your answer:**

**6.** *(review: 'CTEs, subqueries and views')* What is a **CTE** (common table expression)?

- A. A table that is saved on disk until it is dropped
- B. A named step of a query, `WITH name AS (...)`, that the main query reads like a table; it lives only while its query runs
- C. An index that PostgreSQL builds for every subquery
- D. A copy of a table that only one connection can see, until the connection ends

**Your answer:**

**7.** *(review: 'Indexes and query plans')* `orders` has an index (a sorted list of values that finds rows without reading the whole table) on `order_purchase_timestamp`. Which test lets PostgreSQL use it to find the orders of 1 August 2018?

- A. `WHERE date(order_purchase_timestamp) = '2018-08-01'`
- B. `WHERE order_purchase_timestamp::text LIKE '2018-08-01%'`
- C. `WHERE order_purchase_timestamp >= '2018-08-01' AND order_purchase_timestamp < '2018-08-02'`
- D. `WHERE extract(day FROM order_purchase_timestamp) = 1`

**Your answer:**

**8.** *(review: 'Meet the data: load the shop into Postgres')* You want the number of different **people** who bought in the Olist shop. Which query gives it?

- A. `SELECT count(*) FROM orders`
- B. `SELECT count(customer_id) FROM customers`
- C. `SELECT count(DISTINCT customer_id) FROM orders`
- D. `SELECT count(DISTINCT customer_unique_id) FROM customers`

**Your answer:**

**9.** *(review: 'How a language model works')* What does the **causal mask** inside a language model do? (A **token** is a piece of text, a word or a part of one, that the model reads and writes.)

- A. It lets each token look only at the tokens before it (and itself), never at the ones after it
- B. It hides personal data from the model's answers
- C. It removes the tokens that the model is unsure about
- D. It makes the model read the text from right to left

**Your answer:**

**10.** *(review: 'Thinking models and choosing a model')* What is **routing** of requests between models?

- A. Sending each request to all models and keeping the fastest answer
- B. Splitting one long request into pieces for several graphics cards
- C. Choosing the shortest network path to the model server
- D. Sending each request to the model or mode that fits it, for example only the hard questions to the thinking mode

**Your answer:**

**Done?** Check yourself in [Answers: quiz before](#answers-quiz-before), then come back and read the theory.

## Theory

How to put a row next to the row before it, how to turn two numbers into a growth rate, which comparisons are fair on the real shop, and how to find a person's second order. Every new word is explained the first time it appears.

### 1. The row before and the row after: LAG and LEAD

A growth question always compares a number with an earlier one: today with yesterday, this month with last month. Think of a diary: to see whether you slept longer, you look at today's page and turn back one page. **LAG** is "turn back one page" for the rows of a query, and **LEAD** is "turn forward one page".

- `lag(x) OVER (ORDER BY day)` is the value of `x` in the **row before** the current one, in the order of `ORDER BY day`.
- `lead(x) OVER (ORDER BY day)` is the value of `x` in the **row after** it.
- `lag(x, 2)` looks two rows back: the second number is the **offset**, how many rows to step. `lag(x, 7)` on daily rows is "seven rows back".
- `lag(x, 1, 0)`: the third value is the **default**, what LAG gives when there is no such row. Without it, LAG gives NULL.

They are **window functions**: like every window function they keep every row, and only add a column. Here is the revenue of one week of the shop (revenue here means the sum of the item prices, `order_items.price`, of the orders placed that day, without delivery costs):

| day | weekday | revenue | lag(revenue) | lead(revenue) | lag(revenue, 2) | lag(revenue, 1, 0) |
|---|---|---|---|---|---|---|
| 2018-03-05 | Mon | 38,323.07 | NULL | 39,173.99 | NULL | 0 |
| 2018-03-06 | Tue | 39,173.99 | 38,323.07 | 36,137.89 | NULL | 38,323.07 |
| 2018-03-07 | Wed | 36,137.89 | 39,173.99 | 28,156.39 | 38,323.07 | 39,173.99 |
| ... | | | | | | |
| 2018-03-11 | Sun | 31,320.43 | 26,203.91 | NULL | 28,405.44 | 26,203.91 |

Three things to notice. The first row has no row before it, so its LAG is NULL, and the last row's LEAD is NULL: the edges are always empty. "Before" means before in the `ORDER BY` **inside** `OVER (...)`, not in the order the rows are printed: we printed the same week from Sunday down to Monday, and each day still showed the revenue of the day before it in time. And `PARTITION BY` restarts the counting in every group: `lag(...) OVER (PARTITION BY person ORDER BY ordered_at)` never looks at someone else's orders (part 7 uses that).

Two newer details. A window can get a name, so that several functions share it: `... OVER w ... WINDOW w AS (ORDER BY day)`. And PostgreSQL 19, our version, accepts `lag(x) IGNORE NULLS OVER (...)`, which steps over rows where `x` is NULL, for example to carry the last known price forward. We tried it on our server; the documentation of PostgreSQL 18 still says it is not implemented, so older databases refuse it.

### 2. When the window runs, and the trap that follows

A query is written in one order and run in another ('SELECT and the order of execution'). Window functions have their own place in that logical order:

FROM and JOIN → WHERE → GROUP BY → HAVING → **window functions** → SELECT's other columns → ORDER BY → LIMIT

Read it as: the database first collects and filters the rows, groups them, then computes the windows over what is left, and only then sorts and cuts. Three consequences:

- **A window over groups works.** `lag(sum(i.price)) OVER (ORDER BY month)` is allowed: `GROUP BY month` makes one row per month first, and LAG then walks the months.
- **A window cannot stand in WHERE.** `WHERE lag(revenue) OVER (...) > 0` fails with `ERROR: window functions are not allowed in WHERE`: at the time WHERE runs, there is no window yet. Compute the window in a CTE (or a subquery in `FROM`), and filter in the outer query.
- **WHERE removes the neighbours.** The week above was chosen with `WHERE` 5 to 11 March, so the row of Sunday 4 March never reached LAG, and Monday's "day before" is NULL although the shop sold that Sunday. To keep it, compute LAG over all the days first, and choose the dates afterwards, outside. We fell into this trap ourselves while writing this page: the first version of the year-over-year query printed NULL in every row.

### 3. The growth rate, read out loud

The **growth rate** says how much a number changed, as a share of the old number:

  growth = (new − old) ÷ old

read "new minus old, divided by old". Times 100, it is a percent. The shop's revenue in October 2017 was 664,219.43 reais (the money of Brazil, where the Olist shop sells) and in November 2017 1,010,271.37: (1,010,271.37 − 664,219.43) ÷ 664,219.43 = 346,051.94 ÷ 664,219.43 = 0.521, so **+52.1%**. In December it was 743,914.17: (743,914.17 − 1,010,271.37) ÷ 1,010,271.37 = −0.264, a fall of **26.4%**. In SQL, with the old value from LAG:

```sql
round(100 * (revenue - lag(revenue) OVER w) / NULLIF(lag(revenue) OVER w, 0), 1)
```

The first month has no LAG, so the growth is NULL: "unknown", which is the honest answer. `NULLIF(old, 0)` (NULL when old is 0) turns a division by zero, which would stop the whole query, into NULL as well. And the `100 *` comes first, so that nothing is cut by whole-number division.

Three traps with percents:

- **Divide by the old number, not the new one.** 346,051.94 ÷ 1,010,271.37 = 34.3% is not the growth.
- **A change of a percent is in percentage points.** Growth was +15.0% in July 2017 and +15.2% in August: it rose by 0.2 **percentage points**, not by 0.2 percent. A percentage point is the plain difference of two percents.
- **Do not average growth rates.** From February 2017 to July 2018 there are 17 steps from one month to the next. The plain average of the 17 monthly percents is **10.0%**. But revenue grew from 247,303.02 to 895,507.22, 3.62 times, and 1.10 multiplied by itself 17 times is 5.05, not 3.62. The steady rate that really turns the first month into the last is the **compound growth rate**:

  compound rate = (last ÷ first)^(1 ÷ steps) − 1

read "last divided by first, to the power one over the number of steps, minus one". Here (895,507.22 ÷ 247,303.02)^(1 ÷ 17) − 1 = 3.62^(0.0588) − 1 = **7.9% per month**. The average overstates, because a fall of 26.4% followed by a rise of 27.7% does not bring you back where you were: percents of different bases do not add up.

### 4. Day over day, and the same day last week

**Day-over-day** (DoD) compares a day with the day before. It is jumpy, and much of the jumping is the calendar: the shop sells less at the weekend. Over February 2017 to July 2018, an average Monday brought 26,541 reais and an average Saturday 17,808. So **64 of the 78 Saturdays** were lower than the Friday before. A manager who sees "−24% day over day" every Saturday learns nothing.

**Week-over-week** (WoW), "the same day last week", compares a Saturday with the Saturday before: the weekday pattern is the same on both sides and drops out. On daily rows with no gaps it is `lag(revenue, 7)`. Black Friday 2017 (Friday 24 November) shows both:

| day | revenue | day before | DoD | same day last week | WoW |
|---|---|---|---|---|---|
| Fri 2017-11-24 | 152,653.74 | 44,712.88 | +241.4% | 29,209.07 | +422.6% |
| Sat 2017-11-25 | 60,923.48 | 152,653.74 | −60.1% | 23,233.30 | +162.2% |

Saturday looks like a crash day over day (−60.1%), but week over week it was still 2.6 times a normal Saturday. The same idea at every scale: compare with the same point of the last cycle. Monthly and yearly versions follow in part 6.

### 5. LAG counts rows, not days

`lag(x)` is "the row before". It is "yesterday" **only if every day has a row**. A day with no sale has no row, and LAG jumps over it without a word. On the shop, 616 days have sales. On **5** of them the row before is not yesterday: for 23 December 2016 it is 10 October 2016, 74 days earlier. On **12** days, seven rows back is not seven days back: for 6 January 2017, `lag(revenue, 7)` gave the revenue of 6 October 2016, three months earlier, as "last week". Months have the same problem: **November 2016 has no sale at all**, so the row before December 2016 is October 2016, and for October 2017, `lag(revenue, 12)` ("a year ago") returns September 2016, because one of the twelve months in between has no row.

Three ways to be safe:

1. **Check the gap and say "unknown".** `CASE WHEN lag(month) OVER w = month - interval '1 month' THEN lag(revenue) OVER w END`: use the row before only if it really is the month before (`interval '1 month'` is a length of time that can be added to or taken from a date).
2. **Find the earlier period by the calendar, with a self-join.** `FROM monthly AS m LEFT JOIN monthly AS y ON y.month = m.month - interval '1 year'` joins each month to the row whose month is exactly one year earlier, or to nothing (NULL). It cannot pick the wrong month.
3. **Give every day a row first**, with a revenue of 0 on a day with no sale; then LAG is right by construction. Building such a complete list of days (a *date spine*) is the subject of 'Time, dates and missing days'.

### 6. Month over month and year over year on the real shop

**Month-over-month** (MoM) compares a month with the month before; **year-over-year** (YoY) compares it with the same month a year before. Before trusting either, check which months are complete. The orders run from 4 September 2016 to 17 October 2018, but the edges are thin:

- 2016 has orders with items in only three months (September, October and December), 312 such orders in all; November 2016 has none.
- January 2017 starts on the 5th: sales on 27 of its 31 days.
- In August 2018 the daily revenue fades: 34,479.50 on the 20th, 9,633.61 on the 24th, 1,546.04 on the 29th, and nothing on the 30th and 31st. The data was taken while these days were still filling up. After that come one order with items in September and none in October.

So this page calls a month **complete** when every one of its days had a sale. In SQL: `count(DISTINCT order_purchase_timestamp::date)` equals the length of the month, which is the day number of its last day, `extract(day FROM month + interval '1 month' - interval '1 day')`. That leaves **18 complete months, February 2017 to July 2018**. Without the check, MoM prints +18,417.2% for October 2016 and −100.0% for September 2018: numbers about the edges of the data, not about the shop.

On the complete months, growth was fast in 2017 and flat in 2018: March 2017 +51.4%, November 2017 +52.1% (Black Friday), December −26.4%, then between −13.2% and +16.5% each month of 2018. That November jump shows why YoY exists. Many businesses have **seasons**, patterns that repeat every year (Black Friday in November, Christmas in December). MoM mixes the season with the growth; YoY compares November with November, so the season is on both sides.

Year over year needs a year of complete months on both sides, so here only **February to July** compare fairly:

| month of 2018 | revenue | the same month of 2017 | YoY |
|---|---|---|---|
| February | 844,178.71 | 247,303.02 | +241.4% |
| March | 983,213.44 | 374,344.30 | +162.6% |
| April | 996,647.75 | 359,927.23 | +176.9% |
| May | 996,517.68 | 506,071.14 | +96.9% |
| June | 865,124.31 | 433,038.60 | +99.8% |
| July | 895,507.22 | 498,031.48 | +79.8% |

Together, February to July 2018 brought 5,581,189.11 against 2,418,715.77 a year earlier: **+130.8%**. The growth slows month by month: the shop was more than twice as big as a year before, but no longer growing from month to month. One more small trap: months have different lengths. March has 31 days and February 28, about 11% more days, which is part of February-to-March growth; revenue per day removes it when it matters.

Our view `monthly_growth` (practice step 5) holds all of this: each month, whether it is complete, MoM found by a guarded LAG, YoY found by a self-join on the calendar, and two flags, `mom_is_fair` and `yoy_is_fair`, true only when both months are complete. Of its 24 months, 17 have a fair MoM and 6 a fair YoY.

### 7. Every person's second order

"Find each customer's second order, and how long they waited" is a classic task. On the Olist data it has a trap: Olist gives a **new `customer_id` to every order**, so counted by `customer_id`, **nobody ever ordered twice** (we checked: 0). The person is `customer_unique_id`: 96,096 people, of whom **2,997** ordered more than once (up to 17 times).

The recipe, per person:

```sql
SELECT c.customer_unique_id                    AS person,
       o.order_purchase_timestamp              AS ordered_at,
       row_number() OVER w                     AS n,            -- 1, 2, 3, ... per person
       lag(o.order_purchase_timestamp) OVER w  AS previous_at   -- the order before, same person
FROM orders AS o
JOIN customers AS c ON c.customer_id = o.customer_id
WINDOW w AS (PARTITION BY c.customer_unique_id ORDER BY o.order_purchase_timestamp, o.order_id)
```

Then, in an outer query, `WHERE n = 2` keeps the second orders, and `ordered_at - previous_at` is the wait. The same shape gives the **Nth order** for any N. `ROW_NUMBER` (from 'Window functions: ranking') numbers the rows of each person in time.

Notice `o.order_id` at the end of `ORDER BY`. It is a **tie-breaker**: a second column that decides between rows with the same time. **276** second orders were placed in the same second as the first one (perhaps one checkout split into two orders, perhaps a double click: the data does not say). Without a tie-breaker, which of the two is "first" is not fixed, and two runs of the same query may disagree.

What the shop shows: of the 2,997 second orders, 897 came on the same day as the first. The **median** wait (the middle value when the waits are sorted) was **27.9 days**; counting only second orders on a later day (2,100 of them), it was **72.1 days**. The rest of the spread: 633 within 30 days (on a later day), 528 after 31 to 90 days, 424 after 91 to 180, and 515 after more than 180 days.

**LEAD** asks the same from the other side: next to each first order, the time of the next one. `lead(ordered_at) OVER w` is NULL when there is no later order. Of the 96,096 first orders, 2,997 have a next one (3.12%), and 93,099 have NULL: "has not ordered again **in this data**". A person whose first order was in August 2018 had no time to come back before the data ends; 'Product metrics: active users, retention, churn' deals with this properly, by comparing people who started at the same time.

### 8. A window function or a self-join?

Before window functions, "the previous order of each person" was written as a self-join: join each order to every earlier order of the same person, and keep the latest with `max()`. Both give the same answer (we checked). The difference is the work:

- **LAG** sorts the rows once, by person and time, and walks through them, reading one row back. The work grows like sorting: a bit more than the number of rows.
- **The self-join** pairs every order with every earlier order of its group. A group of n orders makes n × (n − 1) ÷ 2 pairs: read "n times n minus one, halved". 3 orders make 3 × 2 ÷ 2 = 3 pairs; 1,854 orders make 1,717,731.

We timed both on this server (medians of 7 runs):

| previous order of each | rows | groups (biggest) | pairs for the self-join | LAG | self-join |
|---|---|---|---|---|---|
| person | 99,441 | 96,096 (17) | 3,939 | 302.1 ms | 420.6 ms |
| seller | 100,010 | 3,095 (1,854) | 18,666,937 | 408.1 ms | 6,273.5 ms |

For people, who rarely order twice, both are fast. For sellers, whose busiest has 1,854 orders, the self-join looks at 18.7 million pairs and is 15 times slower, while LAG hardly notices. Same answer, different growth: the window function scales with the rows, the self-join with the square of the group size.

### Key terms

| Term | Meaning |
|---|---|
| **LAG** | A window function that gives a value from a row before the current one, in the order of OVER (...); NULL when there is none |
| **LEAD** | A window function that gives a value from a row after the current one; NULL at the end |
| **Offset** | The second value of LAG or LEAD: how many rows to step back or forward; 1 by default |
| **Default (of LAG and LEAD)** | The third value of LAG or LEAD: what to give instead of NULL when there is no such row |
| **Day-over-day (DoD)** | A day's number compared with the day before |
| **Week-over-week (WoW)** | A number compared with the same day, or the same week, one week before; removes the weekday pattern |
| **Month-over-month (MoM)** | A month's number compared with the month before |
| **Year-over-year (YoY)** | A number compared with the same period one year before; removes the season |
| **Growth rate** | (new − old) ÷ old; times 100, a percent |
| **Percentage point** | The plain difference of two percents: from 15.0% to 15.2% is 0.2 points |
| **Compound growth rate** | The steady rate per step that turns the first value into the last: (last ÷ first)^(1 ÷ steps) − 1 |
| **Season (seasonality)** | A pattern that repeats every year, week or day, such as Black Friday in November or quiet Saturdays |
| **Complete period** | A day, month or year fully covered by the data; here, a month in which every day had a sale |
| **Tie-breaker** | An extra column in ORDER BY that decides between rows with the same value, so the order is always the same |
| **Nth order** | A person's order number N in time, found with ROW_NUMBER over the person's orders |
| **IGNORE NULLS** | An option of LAG and LEAD (PostgreSQL 19) that steps over rows where the value is NULL |

### Common mistakes

- Using `lag(x)` as "yesterday" or "last month" on data with missing days or months. LAG counts rows: check the gap, join on the calendar, or fill the missing rows first.
- Choosing the dates with `WHERE` in the same query as LAG: the first row loses its row before. Compute the window first, filter outside.
- Putting a window function in `WHERE` (an error) instead of in a CTE with the filter outside.
- Dividing by the new number instead of the old one; forgetting `NULLIF(old, 0)`.
- Writing "+0.2%" for a change from 15.0% to 15.2%: that is 0.2 percentage points.
- Averaging monthly growth rates: 10.0% against a true 7.9% per month here. Use the compound rate.
- Comparing a cut month with a full one: August 2018 "fell 4.6%" only because its last days were missing.
- Reading a Saturday drop day over day as bad news. Compare with the same day last week.
- Using month over month for a business with seasons: November up 52%, December down 26%. Use year over year.
- Finding "the second order of each customer" by `customer_id` in Olist: every order has a new one. Use `customer_unique_id`.
- `ORDER BY ordered_at` without a tie-breaker when two rows share a time: "first" and "second" can swap between runs.
- Reading NULL from LEAD as "never came back" when the data ends before the person had time to return.

### Read more

- PostgreSQL docs, [*Window Functions*](https://www.postgresql.org/docs/current/functions-window.html): `lag`, `lead`, their offset and default, and `IGNORE NULLS`; and the tutorial, [*Window Functions*](https://www.postgresql.org/docs/current/tutorial-window.html).
- PostgreSQL docs, [*Date/Time Functions and Operators*](https://www.postgresql.org/docs/current/functions-datetime.html): `date_trunc`, `extract`, intervals.
- The paper of this phase: Viktor Leis and others, [*Efficient Processing of Window Functions in Analytical SQL Queries*](https://www.vldb.org/pvldb/vol8/p1058-leis.pdf) (2015). How a database sorts the rows of a window once and then walks through them, and how it makes that fast.

## Practice

Everything runs in one **terminal** (the text window where you type commands), in the project folder: `cd ~/orbit`, with the database running (`docker compose -f infra/docker-compose.yml ps` says `healthy`). No graphics card is needed.

The SQL of this iteration is in the folder [`sql/040-window-functions-comparing-rows-in-time/`](../../sql/040-window-functions-comparing-rows-in-time/). Every file starts with a comment that says how to run it and what it does, and every query in it has a line `-- question:` with its question in plain English. They all run the same way: **psql** (PostgreSQL's tool for SQL) inside the container reads the file from this computer:

```bash
docker exec -i orbit-postgres psql -U orbit -d orbit < sql/040-window-functions-comparing-rows-in-time/FILE.sql
```

(`docker exec -i` runs a command inside the container `orbit-postgres` and passes it what comes after `<`, the file; `-U orbit` is the user, `-d orbit` the database.) The five practice files only read.

**What stays in the database after this practice:** the two views `monthly_growth` and `second_orders` from step 5 (a **view** is a saved query: it stores no rows). To remove them: `DROP VIEW monthly_growth, second_orders;`. Reloading the shop with the loader deletes them too; run `growth_views.sql` again afterwards.

### 1. LAG and LEAD on one week (1 min)

[`1_lag_and_lead.sql`](../../sql/040-window-functions-comparing-rows-in-time/1_lag_and_lead.sql) puts the revenue of the row before (**LAG**), of the row after (**LEAD**), of two rows before, and LAG with a default of 0 next to each day of 5 to 11 March 2018:

```bash
docker exec -i orbit-postgres psql -U orbit -d orbit < sql/040-window-functions-comparing-rows-in-time/1_lag_and_lead.sql
```

Look at the edges: the first row's LAG and the last row's LEAD are empty (NULL), and `day_before_or_0` shows 0 instead. The second table prints the same week from Sunday down, and each day still shows the day before it in time: "before" comes from `OVER (ORDER BY day)`. Notice also why Monday's LAG is empty although the shop sold on Sunday 4 March: the `WHERE` of the query removed that Sunday before LAG ran.

### 2. Day over day and the same day last week (2 min)

[`2_day_over_day.sql`](../../sql/040-window-functions-comparing-rows-in-time/2_day_over_day.sql) computes **day-over-day** and **week-over-week** growth (against the day before, and against the same weekday a week before) around Black Friday 2017, counts the Saturdays that were lower than their Friday, prints the average revenue of each weekday, and then hunts for the rows where LAG is wrong:

```bash
docker exec -i orbit-postgres psql -U orbit -d orbit < sql/040-window-functions-comparing-rows-in-time/2_day_over_day.sql
```

What to look at, in the order it prints:

- Black Friday, 24 November 2017: 152,653.74 reais, +241.4% day over day and +422.6% against the Friday before. The Saturday after: −60.1% day over day, but +162.2% week over week.
- 64 of 78 Saturdays were lower than the Friday before; Monday averages 26,541 and Saturday 17,808.
- 616 days with sales; on 5 the row before is not yesterday, on 12 seven rows back is not a week back. The list shows the jumps, all in 2016 and at the very end of the data: 74 days between 10 October and 23 December 2016.
- The last table compares `lag(revenue, 7)` with a join on `day - 7` on those 12 days. For 6 January 2017, LAG says "a week ago: 7,960.51" (that was 6 October 2016); the join says NULL: there was no sale a week before.

### 3. Month over month and year over year (2 min)

[`3_month_over_month.sql`](../../sql/040-window-functions-comparing-rows-in-time/3_month_over_month.sql) computes **month-over-month** growth for every month, prints which month LAG took as "the month before" and how many days of each month had sales, shows the fading end of August 2018, repeats the report for the complete months only, and compares the plain average of the monthly growth with the compound rate (the steady rate per month that turns the first month into the last). [`4_year_over_year.sql`](../../sql/040-window-functions-comparing-rows-in-time/4_year_over_year.sql) compares each month with the same month a year before, first with `lag(revenue, 12)`, then with a self-join (the table of months joined to itself) on `month - interval '1 year'`:

```bash
docker exec -i orbit-postgres psql -U orbit -d orbit < sql/040-window-functions-comparing-rows-in-time/3_month_over_month.sql
docker exec -i orbit-postgres psql -U orbit -d orbit < sql/040-window-functions-comparing-rows-in-time/4_year_over_year.sql
```

In the first table, find December 2016: its `month_before` is 2016-10-01, and its "growth" −100.0%. Find the absurd edges: +18,417.2% in October 2016, +1,103,687.8% in January 2017. The complete months start in February 2017 and end in July 2018, 18 of them. At the end of the first file: plain average 10.0%, compound 7.9%, revenue 3.62 times bigger after 17 steps.

In the second file, the first table shows that twelve rows back from October 2017 is September 2016, and from November 2017 it is October 2016: wrong months, because November 2016 has no row. The self-join prints the year-over-year growth of 2018: +241.4% in February down to +79.8% in July, and +130.8% for February to July together.

### 4. Every person's second order (2 min)

[`5_second_orders.sql`](../../sql/040-window-functions-comparing-rows-in-time/5_second_orders.sql) first shows the trap (counted by `customer_id`, 0 people ordered twice; by `customer_unique_id`, the person, 2,997), then finds each person's second order with `row_number()` and LAG inside `PARTITION BY` the person, and sorts the waits:

```bash
docker exec -i orbit-postgres psql -U orbit -d orbit < sql/040-window-functions-comparing-rows-in-time/5_second_orders.sql
```

What we got:

```
 second_orders | same_second | same_day | later_day_up_to_30_days | days_31_to_90 | days_91_to_180 | over_180_days | median_days | median_days_later_day
---------------+-------------+----------+-------------------------+---------------+----------------+---------------+-------------+-----------------------
          2997 |         276 |      897 |                     633 |           528 |            424 |           515 |        27.9 |                  72.1
```

The five buckets add up to 2,997. In the first five rows, notice the person who placed two orders one second apart: that is why `ORDER BY` ends with `o.order_id`, the **tie-breaker** (a second sort column that decides between rows with the same time). The last part uses **LEAD** from the first order: 2,997 of 96,096 came back (3.12%), 93,099 have NULL, "not in this data".

### 5. Save it for everyone (2 min)

[`growth_views.sql`](../../sql/040-window-functions-comparing-rows-in-time/growth_views.sql) is the product of this iteration. It creates two **views** (saved queries): `monthly_growth`, one row per month with its revenue, whether it is complete, the month-over-month growth (LAG, used only when the row before really is the month before), the year-over-year growth (a self-join on the calendar) and the two flags `mom_is_fair` and `yoy_is_fair`; and `second_orders`, one row for each of the 2,997 people with their first and second order and the wait.

```bash
docker exec -i orbit-postgres psql -U orbit -d orbit -v ON_ERROR_STOP=1 -1 \
    < sql/040-window-functions-comparing-rows-in-time/growth_views.sql
uv run python -m orbit.data.growth
uv run pytest tests/test_growth.py
uv run python -m orbit.data.question_library
```

`-v ON_ERROR_STOP=1` stops at the first error; `-1` runs the whole file as one transaction, all of it or nothing. The second command runs [`src/orbit/data/growth.py`](../../src/orbit/data/growth.py), Orbit's growth report: it reads both views and prints a growth number only where the comparison is fair (`--all` prints the others too, in brackets). Its ending:

```
  2018-06     865,124.31  yes               -13.2%          +99.8%
  2018-07     895,507.22  yes                +3.5%          +79.8%
  2018-08     854,686.33  no
  2018-09         145.00  no
  A growth number is printed only when both months are complete (--all: all).

People with a second order: 2,997; 897 of them on the same day
Median wait before the second order: 27.9 days
```

The tests, [`tests/test_growth.py`](../../tests/test_growth.py), check the small Python versions of the calculations in `growth.py` without a database: the growth rate, a Python LAG, and the calendar lookup on a made-up series with a missing month, where LAG picks the wrong month and the calendar says "unknown". The last test runs `growth_views.sql` inside a transaction that it throws away, and checks every month of the view against monthly revenue computed straight from the tables and growth computed in Python; it is skipped when the database is not running.

The last command checks the **question library** of this phase: every question about the shop in plain English, next to its checked query and the number of rows its answer has. Later the assistant learns from these pairs and is tested on them. This iteration adds ten entries in [`library.sql`](../../sql/040-window-functions-comparing-rows-in-time/library.sql): day over day, the same day last week, the weekday averages, month over month, year over year, February to July 2018 against 2017, the compound growth per month, each person's second order, the median wait, and the share of people who ordered again. The script runs each entry read-only and prints `OK` with its rows, for example `OK    second_order_per_person    2997 rows`.

### 6. A window function against a self-join (1 min)

[`time_previous_order.py`](../../sql/040-window-functions-comparing-rows-in-time/time_previous_order.py) finds the previous order of each person and of each seller twice, with LAG and with a self-join, checks that both give the same answer, and prints the medians of 7 runs. It takes about a minute; start it, and read part 8 of the theory while it runs:

```bash
uv run python sql/040-window-functions-comparing-rows-in-time/time_previous_order.py --runs 7
```

Ours:

```
Medians of 7 runs:
  previous order of each person: 99,441 rows in 96,096 groups (the biggest has 17); the self-join looks at 3,939 pairs
    LAG            302.1 ms
    self-join      420.6 ms
    same answer: True (3,345 orders have a previous one)
  previous order of each seller: 100,010 rows in 3,095 groups (the biggest has 1,854); the self-join looks at 18,666,937 pairs
    LAG            408.1 ms
    self-join     6273.5 ms
    same answer: True (96,915 orders have a previous one)
```

We ran it three times: per person, LAG 288 to 306 ms and the self-join 405 to 421 ms; per seller, LAG 383 to 408 ms and the self-join 6,149 to 6,346 ms. Yours will differ a little: other programs use the same server.

### What you built

- Five practice files, each query with its question in plain English: LAG and LEAD, day over day and week over week, month over month with complete months, year over year, second orders: [`sql/040-window-functions-comparing-rows-in-time/`](../../sql/040-window-functions-comparing-rows-in-time/)
- Ten questions with their checked queries for the question library: [`library.sql`](../../sql/040-window-functions-comparing-rows-in-time/library.sql)
- The views `monthly_growth` and `second_orders`: [`growth_views.sql`](../../sql/040-window-functions-comparing-rows-in-time/growth_views.sql)
- Orbit's growth report and the Python versions of the calculations: [`src/orbit/data/growth.py`](../../src/orbit/data/growth.py)
- A timing script, LAG against a self-join: [`time_previous_order.py`](../../sql/040-window-functions-comparing-rows-in-time/time_previous_order.py)
- Tests: [`tests/test_growth.py`](../../tests/test_growth.py)

**For the assistant:** growth comes from `monthly_growth`; quote a growth number only where `mom_is_fair` or `yoy_is_fair` is true. A person is `customer_unique_id`, never `customer_id`; second orders come from `second_orders`. After the loader runs, `growth_views.sql` must be run again.

## Quiz after

These questions are about what you built and saw. Write your answer on the **Your answer** line under each question. Answer all 10 first, and only then check them in [Answers: quiz after](#answers-quiz-after) at the end of this page.

Reminder: **LAG** gives a value from the row before the current one, **LEAD** from the row after, in the order of `OVER (ORDER BY ...)`; the **growth rate** is (new − old) ÷ old; a **complete month** is one in which every day had a sale.

**1.** The query of step 1 chose the week with `WHERE` 5 to 11 March 2018, and Monday's `lag(revenue)` was NULL, although the shop sold on Sunday 4 March. Why?

- A. LAG never works on the first day of a week
- B. Sunday's revenue was 0
- C. LAG looks forward, not back
- D. WHERE runs before window functions: Sunday 4 March was removed before LAG ran, so Monday had no row before it

**Your answer:**

**2.** `lag(revenue, 12) OVER (ORDER BY month)` gave October 2017 the revenue of September 2016 as "a year ago". Why?

- A. LAG counts rows, not months: November 2016 has no row, so twelve rows back from October 2017 lands on September 2016
- B. PostgreSQL counts a year as 13 months
- C. The months were sorted by revenue, not by date
- D. October 2016 has no sales

**Your answer:**

**3.** Revenue was 664,219.43 in October 2017 and 1,010,271.37 in November 2017. What was the month-over-month growth?

- A. +34.3%
- B. +52.1%
- C. +152.1%
- D. +346.1%

**Your answer:**

**4.** 64 of 78 Saturdays were lower than the Friday before. What does that mean for a report?

- A. The shop should close on Saturdays
- B. A Saturday drop day over day is mostly the weekly pattern; compare a Saturday with the Saturday before (week over week)
- C. The Saturday data is broken
- D. Day-over-day growth must be computed with LEAD on Saturdays

**Your answer:**

**5.** From February 2017 to July 2018 (17 steps), the plain average of the monthly growth rates was 10.0% and the compound rate 7.9%. Revenue grew 3.62 times. The compound rate is (last ÷ first)^(1 ÷ 17) − 1. Which rate describes this growth?

- A. 10.0%, because an average uses every month
- B. Neither: growth cannot be given per month
- C. 7.9%: growing 7.9% every month for 17 months gives about 3.62 times; 10.0% every month would give about 5 times
- D. Both describe it equally well

**Your answer:**

**6.** Counted by `customer_id`, 0 people placed a second order; counted by `customer_unique_id`, 2,997. Why?

- A. Olist gives every order a new `customer_id`; the person behind the orders is `customer_unique_id`
- B. 2,997 orders have no `customer_id`
- C. `customer_id` is a number and `customer_unique_id` a text
- D. Second orders are stored in another table

**Your answer:**

**7.** The query for second orders sorts with `ORDER BY o.order_purchase_timestamp, o.order_id`. Why the `order_id`?

- A. It makes the query faster
- B. `order_purchase_timestamp` can be NULL
- C. 276 people placed their second order in the same second as the first; without a tie-breaker, which of the two counts as first is not fixed and can change between runs
- D. PostgreSQL requires two columns in every window

**Your answer:**

**8.** Next to the 96,096 first orders, `lead(ordered_at)` was NULL for 93,099. What does that NULL mean?

- A. Those orders were canceled
- B. Those people placed their second order on the same day
- C. LEAD failed on those rows
- D. There is no later order of that person in the data: they have not come back yet, or the data ended before they could

**Your answer:**

**9.** "The previous order of each seller" took 408 ms with LAG and 6,274 ms with a self-join (each order joined to the earlier orders of the same seller); "of each person" 302 ms and 421 ms. Why is the gap so much bigger for sellers?

- A. Sellers have longer ids
- B. The self-join pairs each order with every earlier order of its group, n × (n − 1) ÷ 2 pairs: 18.7 million for sellers (the busiest has 1,854 orders), 3,939 for people; LAG sorts the rows once
- C. LAG uses an index on seller_id
- D. The self-join gave a different answer for sellers

**Your answer:**

**10.** In `monthly_growth`, August 2018 shows a year-over-year growth of +48.9% but `yoy_is_fair` is false. Why?

- A. August 2018 is not complete: sales on only 29 of its 31 days, and its last days fade out (1,546.04 on the 29th), so it is compared with a full August 2017
- B. August 2017 had no sales
- C. Year-over-year growth is never fair in summer
- D. +48.9% is too high to be true

**Your answer:**

**Done?** Check yourself in [Answers: quiz after](#answers-quiz-after).

## Interview questions

After this iteration you can answer these. Pick two, say your answer out loud in under 2 minutes, then compare with the [model answers](#answers-interview-questions) at the end of this page.

A few words appear in almost every question:

- **Window function:** a calculation over other rows of the answer that keeps every row, written with `OVER (...)`.
- **LAG / LEAD:** the value from the row before / after the current one, in the order of `OVER (ORDER BY ...)`.
- **Growth rate:** (new − old) ÷ old. **MoM / YoY:** against the month before / the same month a year before.

### Data engineering

**1. Calculate month-over-month revenue growth.**

*Think of one row per month first, LAG over the months, the formula, the first month, division by zero, missing months and incomplete months.*

**2. Calculate year-over-year growth for each month. What can go wrong with LAG(revenue, 12)?**

*Think of what "twelve rows back" means when a month is missing, and of finding the same month by its date instead.*

**3. For each user, find their second purchase and the time between the first and the second.**

*Think of who "the user" really is, of numbering each user's purchases in time, of LAG inside a partition, and of two purchases at the same moment.*

**4. Compare each day's revenue with the same day of the previous week. Why that day and not yesterday?**

*Think of the weekly pattern, of LAG with an offset of 7, and of days with no sales.*

**5. How would you find the previous row without window functions, and which way is faster?**

*Think of a self-join or a correlated subquery, and of how the work grows with the size of each group.*

### From the question banks

The folder [questions/](../../questions/) holds three lists of interview questions, with an estimate of how often each one is asked: **AI** (AI engineering), **DE** (data engineering) and **ML** (machine learning engineering). The number is the question's number in its list. This iteration prepares you for the questions below. Ask yourself each one. The last column says where on this page the answer is.

| Bank | Question | Where the answer is |
|---|---|---|
| DE 5 | Compute day-over-day and month-over-month change with LAG and LEAD | [Interview question 1](#answers-interview-questions), [Theory, parts 1 to 4](#1-the-row-before-and-the-row-after-lag-and-lead), [Practice, steps 1 to 3](#1-lag-and-lead-on-one-week-1-min) |
| DE 27 | Year-over-year growth for each month | [Interview question 2](#answers-interview-questions), [Theory, parts 5 and 6](#5-lag-counts-rows-not-days), [Practice, step 3](#3-month-over-month-and-year-over-year-2-min) |
| DE 51 | Each user's Nth purchase, and the time between the first and the second | [Interview question 3](#answers-interview-questions), [Theory, part 7](#7-every-persons-second-order), [Practice, step 4](#4-every-persons-second-order-2-min) |
| DE 52 | Compare each day with the same day of the previous week | [Interview question 4](#answers-interview-questions), [Theory, parts 4 and 5](#4-day-over-day-and-the-same-day-last-week), [Practice, step 2](#2-day-over-day-and-the-same-day-last-week-2-min) |

## Finish

1. Add a row for this iteration to the [progress table](../README.md#progress), with your two quiz scores and the date, for example:

```
| 040 | [Window functions: comparing rows in time](phase-04-analytics-sql/040-window-functions-comparing-rows-in-time.md) | Build | 6/10 | 9/10 | 2027-02-01 |
```

2. Add what you measured to the [scoreboard](../../docs/scoreboard.md), with your own numbers from step 6 of the practice (put the next free number in the first column):

```
| N | 040 · Window functions: comparing rows in time | The previous order of each seller (100,010 rows, 3,095 sellers, the busiest with 1,854 orders), found with LAG, median of 7 runs | 408.1 ms | a self-join over 18.7 million pairs: 6,273.5 ms | `uv run python sql/040-window-functions-comparing-rows-in-time/time_previous_order.py --runs 7` |
```

3. Update the counts in the README (how many iterations you have finished, how ready you are for each interview, how far the next milestone is):

```bash
uv run python scripts/build_roadmap.py
```

4. Save a snapshot of your work in git (the project's history) and upload it:

```bash
git status
git add -A
git commit -m "Iteration 040: Window functions: comparing rows in time"
git push
```

## Answers

Open each part only after you have answered its questions.

### Answers: quiz before

**1. B.** Taught in 'SELECT and the order of execution', theory part 8. In PostgreSQL a whole number divided by a whole number gives a whole number, with the part after the point cut off: `5 / 2` is 2. As soon as one side is a decimal number, `5 / 2.0`, the result is 2.5. This iteration writes `100 * (new - old) / old` with money in `numeric`, so nothing is cut.
*Why not the others:* A: only the second one is 2.5. C: the cut goes toward zero, it does not round up. D: PostgreSQL happily returns columns of different types side by side.

**2. D.** Taught in 'SELECT and the order of execution', theory part 8. A division by zero is an error, and an error stops the whole query: no answer at all, not even for the 103,884 good rows. `NULLIF(x, 0)` turns the 0 into NULL, and anything divided by NULL is NULL. Every growth rate on this page divides by `NULLIF(old, 0)` for this reason.
*Why not the others:* A: that is what NULLIF gives, not what happens without it. B: PostgreSQL gives no "infinity" for numeric division by zero. C: nothing is skipped silently: the query fails.

**3. B.** Taught in 'NULL: the value that is not there', theory part 2. NULL means "unknown", and any calculation with an unknown value is unknown: `250 - NULL` is NULL, and so is everything built on it. That is why the growth of the first month on this page is NULL: its LAG is NULL.
*Why not the others:* A: 125 would treat NULL as 0. C: 0 is a value; NULL is not. D: arithmetic with NULL is allowed; it gives NULL.

**4. C.** Taught in 'Joins and their traps', theory part 2. A LEFT JOIN keeps every row of the left table; a row with no partner gets one row with NULL in the columns of the right table. This iteration's year-over-year query is a LEFT JOIN of the months to the months a year earlier: a month with no month a year before keeps its row, with NULL as last year's revenue, and so a NULL growth.
*Why not the others:* A: that is what INNER JOIN does. B: nothing is copied from other rows. D: a missing partner is normal for a LEFT JOIN, not an error.

**5. A.** Taught in 'Joins and their traps', theory part 4. A join repeats each order once for each of its items (fan-out), so `count(*)` counts items. To count orders, count each order once: `count(DISTINCT o.order_id)`. The monthly queries of this iteration do exactly that.
*Why not the others:* B: the join makes one row per item, not per order. C: customers are not in this join. D: nothing filters orders by their number of items.

**6. B.** Taught in 'CTEs, subqueries and views', theory part 3. A CTE is a named step written before the main query, which reads it like a table; nothing is saved when the query ends. This iteration uses one in every file: first the daily or monthly revenue, then LAG over it, then the filter outside.
*Why not the others:* A: that is a table. C: an index is a separate thing, built only on request (or for a key). D: that is a temporary table.

**7. C.** Taught in 'Indexes and query plans', theory part 8. An index helps only when the query compares the column as it is stored; a function or a cast on the column (`date(...)`, `::text`, `extract(...)`) must be computed for every row first. A range on the timestamp itself can be served by the index.
*Why not the others:* A: `date(...)` is computed for every row first, so the index of the plain timestamp is not used. B: the cast to text, `::text`, has the same problem, and a LIKE pattern on it too. D: `extract(...)` is a function on the column as well, and it would also match the first day of every month.

**8. D.** Taught in 'Meet the data: load the shop into Postgres', theory part 2. Olist makes a new `customer_id` for every order, so there are as many customer ids as orders (99,441). The person is `customer_unique_id`: 96,096 different people. This iteration's second orders depend on it.
*Why not the others:* A: that counts orders. B and C: both count customer ids, one per order, 99,441.

**9. A.** Taught in 'How a language model works', theory part 5. The causal mask blocks every later token before the attention weights are computed, so a token learns only from the ones before it; that keeps next-token prediction honest. LAG in this iteration is the same "look back only" idea in SQL.
*Why not the others:* B: personal data is a matter of the data and the prompts, not of the mask. C: no tokens are removed. D: the model reads and writes left to right.

**10. D.** Taught in 'Thinking models and choosing a model', theory part 4. Routing means a cheap first step (a rule or a small model) decides where each request goes: easy ones to the fast model or mode, hard ones to the thinking mode. It saves time and money on mixed traffic.
*Why not the others:* A: that is a race between models, and it pays for every model on every request. B: that is splitting a model across graphics cards, a different matter. C: network paths are not what model routing chooses.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress).

Now go back up and read the [theory](#theory).

### Answers: quiz after

**1. D.** Window functions run after WHERE. The WHERE kept only 5 to 11 March, so Sunday 4 March was gone before LAG looked for the row before Monday. To keep it, compute LAG over all days in a CTE and choose the dates in the outer query, as `2_day_over_day.sql` does.
*Why not the others:* A: LAG does not care about weekdays; it cares about which rows are there. B: Sunday sold; its revenue was not 0, and even 0 would be a value, not NULL. C: LAG looks back; LEAD looks forward.

**2. A.** LAG steps over rows. The months with sales are September 2016, October 2016, December 2016, January 2017, ...: November 2016 is missing, so from October 2017 twelve rows back is September 2016. A self-join on `month - interval '1 year'` finds October 2016 by its date.
*Why not the others:* B: a year is 12 months, and `interval '1 year'` knows it. C: `OVER (ORDER BY month)` sorted by date. D: October 2016 has sales, 49,507.66; LAG skipped past it because it counted rows.

**3. B.** (1,010,271.37 − 664,219.43) ÷ 664,219.43 = 346,051.94 ÷ 664,219.43 = 0.521, so +52.1%: the change divided by the **old** number.
*Why not the others:* A: 34.3% divides the change by the new number. C: 152.1% is the new number as a percent of the old one, not the growth. D: 346.1 is the change in thousands of reais, not a percent.

**4. B.** The shop sells less at the weekend: an average Saturday brings about 17,800 reais and an average Monday about 26,500. A Saturday below Friday is the calendar, not news. Week over week compares Saturday with Saturday, so the weekday pattern is on both sides; on Black Friday's Saturday, day over day said −60.1% and week over week +162.2%.
*Why not the others:* A: the page measures, it does not decide opening hours. C: the data is fine; the pattern is real. D: LEAD looks at the next day; that does not remove the weekday pattern.

**5. C.** The compound rate is the steady rate that turns the first month into the last: 1.079 to the power 17 is about 3.6. The plain average of percents overstates, because percents of different bases do not add up: a fall of 26.4% followed by a rise of 27.7% does not even bring you back to the start.
*Why not the others:* A: using every month is not enough; averaging percents is the error. B: a rate per month is fine, when it is the compound one. D: 1.10 to the power 17 is about 5.05, not 3.62.

**6. A.** In the Olist data each order gets its own `customer_id`, so no `customer_id` has two orders. `customer_unique_id` is the same for all the orders of one person: 2,997 people have more than one.
*Why not the others:* B: every order has a `customer_id` (it is a required foreign key). C: both are texts, and the type would not change a count. D: all orders are in `orders`.

**7. C.** Two orders of one person with the same time are a tie, and `ORDER BY` alone does not decide between them: the database may put either one first, and the "second order" and its wait could change from run to run. `order_id` decides the ties the same way every time.
*Why not the others:* A: an extra sort column does not make it faster. B: `order_purchase_timestamp` is `NOT NULL` in our table. D: a window may sort by one column, or by none.

**8. D.** LEAD looks at the next order of the same person. NULL means there is none in this data: the person has not bought again, or bought only before the data was taken; someone whose first order was in August 2018 had no time to come back.
*Why not the others:* A: canceled orders still have rows, and LEAD would see them. B: a second order on the same day is a later row, so LEAD would give its time. C: NULL at the end of a partition is how LEAD works, not a failure.

**9. B.** The self-join's work grows with the square of the group size: one seller with 1,854 orders makes 1,717,731 pairs alone, and all sellers together 18,666,937. People rarely order twice, so their pairs are few (3,939) and both methods are fast. LAG sorts the rows once and reads one row back, whatever the size of the groups.
*Why not the others:* A: the length of an id does not change the number of pairs. C: there is no index on `seller_id`; LAG sorts. D: the script checked: both answers were the same.

**10. A.** A fair comparison needs two complete months. August 2018 had sales on 29 days, and its last ten days fade from 34,479.50 to 1,546.04 because the data was taken while they were filling up. The +48.9% compares a cut month with the full August 2017, so the view sets `yoy_is_fair` to false.
*Why not the others:* B: August 2017 had 573,971.68. C: summer has nothing to do with it; February to July 2018 are fair. D: a growth can be high and true (February 2018: +241.4%); fairness is about complete months, not size.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress) next to your quiz-before score.

Next: the [interview questions](#interview-questions).

### Answers: interview questions

Read these only after you have answered out loud. The words in **bold** are the proper technical terms: use them in a real interview. The plain explanation next to each one is for you, so you understand what you are saying.

#### 1. Calculate month-over-month revenue growth.

```sql
WITH monthly AS (
    SELECT date_trunc('month', o.order_purchase_timestamp)::date AS month,
           sum(i.price)                                          AS revenue
    FROM orders AS o
    JOIN order_items AS i ON i.order_id = o.order_id
    GROUP BY 1
)
SELECT month,
       revenue,
       lag(revenue) OVER (ORDER BY month) AS previous_revenue,
       round(100 * (revenue - lag(revenue) OVER (ORDER BY month))
                 / NULLIF(lag(revenue) OVER (ORDER BY month), 0), 1) AS mom_pct
FROM monthly
ORDER BY month;
```

- **Aggregate first, then window:** one row per month (the **grain** of the result), then `LAG` over the months. Say which revenue you mean (item prices, payments, without canceled orders?) and which date (order placed, paid, delivered?).
- **The formula:** (current − previous) ÷ previous × 100; multiply before dividing if the inputs are whole numbers; `NULLIF(previous, 0)` against division by zero.
- **The edges:** the first month has no previous one: NULL, which is honest. Do not use `LAG(x, 1, 0)` here: dividing by a default of 0 is meaningless.
- **The traps to mention without being asked:** a month with no data has no row, so LAG jumps over it (guard with `lag(month) = month - interval '1 month'`, or fill the months with a date spine); the first and the last month of the data are often **incomplete** (our August 2018 "fell 4.6%" only because its last days were missing); months have different lengths (revenue per day if that matters); a business with **seasons** needs year over year as well.
- On our shop: 17 fair month-over-month numbers, from +51.4% (March 2017) through +52.1% (November 2017) to between −13.2% and +16.5% in 2018.

#### 2. Calculate year-over-year growth for each month. What can go wrong with LAG(revenue, 12)?

- **The quick version:** `lag(revenue, 12) OVER (ORDER BY month)`. It is right **only if every month has exactly one row**. LAG counts rows; with a missing month, twelve rows back is thirteen months back. On our shop, November 2016 has no sale, so for October 2017 LAG returned September 2016.
- **The robust version:** a self-join on the calendar:

```sql
SELECT m.month, m.revenue, y.revenue AS revenue_year_before,
       round(100 * (m.revenue - y.revenue) / NULLIF(y.revenue, 0), 1) AS yoy_pct
FROM monthly AS m
LEFT JOIN monthly AS y ON y.month = m.month - interval '1 year'
ORDER BY m.month;
```

- Or `LAG` over a **complete calendar** of months (a date spine with 0 for empty months), or `lag(revenue) OVER (PARTITION BY extract(month FROM month) ORDER BY month)` with a check that the row before is the previous year.
- **Why YoY at all:** it removes **seasonality**: our November 2017 was +52.1% month over month and December −26.4%, mostly Black Friday and its hangover. Year over year compares November with November.
- **Fairness:** both months must be complete. On our data, only February to July 2018 compare fairly: +241.4% down to +79.8%, +130.8% together, so the shop more than doubled but its growth was slowing. Also mention **year-to-date** comparisons (January to the same day in both years) and the **compound** rate when someone asks for an "average growth".

#### 3. For each user, find their second purchase and the time between the first and the second.

```sql
WITH numbered AS (
    SELECT c.customer_unique_id AS person,
           o.order_id,
           o.order_purchase_timestamp AS ordered_at,
           row_number() OVER w AS n,
           lag(o.order_purchase_timestamp) OVER w AS previous_at
    FROM orders AS o
    JOIN customers AS c ON c.customer_id = o.customer_id
    WINDOW w AS (PARTITION BY c.customer_unique_id ORDER BY o.order_purchase_timestamp, o.order_id)
)
SELECT person, order_id, previous_at AS first_at, ordered_at AS second_at,
       ordered_at - previous_at AS waited
FROM numbered
WHERE n = 2;
```

- **Who is the user?** Check the key first. In Olist, `customer_id` is new for every order, so by `customer_id` nobody has a second order; the person is `customer_unique_id`. This is a good thing to say out loud: it shows you look at the data before you write the query.
- **PARTITION BY** the person, **ORDER BY** time, with a **tie-breaker** (`order_id`): 276 of our second orders share the second of the first one.
- **The Nth purchase** is `WHERE n = N`. `ROW_NUMBER` gives each row its own number; with `RANK`, two purchases at the same moment would both be number 1.
- **The filter outside:** `WHERE n = 2` must be in the outer query; inside, it would run before the window.
- **Alternatives:** `LEAD` from the first order (time until the next one, NULL if none: our 93,099 people), or `min()` of the orders after the first.
- **The result, and how to read it:** 2,997 of 96,096 people (3.12%) ordered again; median wait 27.9 days, but 897 second orders came the same day, and the median of later-day ones was 72.1 days. People who started near the end of the data had no time to return (**censoring**), so compare people who started at the same time (cohorts).

#### 4. Compare each day's revenue with the same day of the previous week. Why that day and not yesterday?

- **Why:** most businesses have a **weekly pattern**. Our shop's average Monday is 26,541 reais and Saturday 17,808, so 64 of 78 Saturdays were below their Friday. Comparing with the same weekday puts the pattern on both sides of the comparison; what is left is the change.
- **How:** on daily rows with one row per day, `lag(revenue, 7) OVER (ORDER BY day)`. If some days have no row, `lag(..., 7)` is seven **rows** back: on our shop it was wrong on 12 days, once three months back. Safer: `LEFT JOIN daily AS w ON w.day = t.day - 7`, or build a complete calendar of days first.
- **Example:** Black Friday's Saturday was −60.1% day over day, but +162.2% week over week: still a very good Saturday.
- **More:** a 7-day moving average smooths the pattern away for charts ('Window functions: running totals'); alerting on a metric usually compares with the same weekday of several past weeks.

#### 5. How would you find the previous row without window functions, and which way is faster?

- **A self-join:** join each row to every earlier row of the same group, and keep the latest with `max()` (then join back for other columns). Or a **correlated subquery**: `(SELECT max(t2.at) FROM t AS t2 WHERE t2.who = t.who AND t2.at < t.at)`, which runs once per row and needs an index on `(who, at)` to be bearable.
- **The cost:** a group of n rows makes n × (n − 1) ÷ 2 pairs. Our sellers: 100,010 rows, the busiest with 1,854 orders, 18.7 million pairs; the self-join took **6,274 ms**, LAG **408 ms**. For people, who rarely repeat, 3,939 pairs: 421 ms against 302 ms.
- **The window function** sorts the rows once by (group, time) and reads one row back: about n log n work, whatever the group sizes. The paper of this phase (Leis and others, 2015) shows how databases make that sort and walk efficient.
- **Ties:** a self-join with `<` on time loses track of rows with the same time; compare the pair (time, id), as our script does, so both methods mean the same.
- **What I would say:** use LAG and LEAD; the self-join is the fallback for old databases, and it is fine only when groups are small.

---

<!-- nav:start -->
**Previous:** [039 · Window functions: running totals](039-window-functions-running-totals.md) · **Next:** [041 · Duplicates and upserts](041-duplicates-and-upserts.md) · [Phase 04: Questions in SQL](README.md) · [Roadmap](../../ROADMAP.md)

**Next milestone:** *A model learns with ten lines of math that you wrote yourself.* (Gradient descent by hand, in 14 iterations)
<!-- nav:end -->
