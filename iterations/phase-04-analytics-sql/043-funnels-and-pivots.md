# 043 · Funnels and pivots

`DE` · `Build` · [Phase 04: Questions in SQL](README.md) · 30 minutes

**Goal:** follow the shop's visitors through the four steps to a purchase (look at a product, put it in the basket, go to the checkout, pay) and find where they give up, in one query, for the whole shop, per device and per traffic channel. Learn why the average of percentages is not the percentage of the totals, with the shop's own numbers. Turn rows into columns to build a report, add subtotals with `ROLLUP`, `CUBE` and `GROUPING SETS`, and save a small funnel report, `orbit.data.funnel`, that the rest of Orbit can call.

**You will learn:** what a funnel is and why its **unit** (a visitor, a visitor on a day, a visit) must be chosen first; what a conversion rate is, step by step and overall, and why the overall rate is the product of the step rates; how to count every step in one pass with **conditional aggregation** (`CASE WHEN` inside `sum` or `max`, or PostgreSQL's `FILTER`); the difference between a funnel in any order and a funnel in order, and the 144 visitor-days that cross midnight; why splitting a funnel by channel changes its unit; why 5.35% (the average of four monthly rates) and 4.93% (all payments ÷ all visitor-days) differ, and which one to report; how to pivot with `CASE WHEN`, and that PostgreSQL has no `PIVOT`; what `GROUPING SETS`, `ROLLUP`, `CUBE` and `GROUPING()` do; and the classic task "cancellation rate per day without banned users".

**Words you need first:**

- **SQL and a query:** SQL is the language of databases; a query is a question written in it, `SELECT columns FROM table WHERE condition` ('SELECT and the order of execution').
- **GROUP BY and aggregate functions:** `GROUP BY` puts the rows with the same value into one group; an aggregate function (`count`, `sum`, `max`, `avg`, the average) turns each group into one value. `count(DISTINCT x)` counts each different value of x once.
- **The table `events`:** one row per thing a visitor did in the shop: a page view, a basket, a checkout or a payment, with the visitor, the moment, the device and the channel of the visit. It is made up by a script, except for the payments, which are the real orders ('Product metrics: active users, retention, churn').
- **The shop's day:** `event_time` is stored in UTC (the world's reference clock); the shop's day is a day on Brasilia's clock, `(event_time AT TIME ZONE 'America/Sao_Paulo')::date`.
- **CTE:** a named step of a query, `WITH name AS (...)`, which the next steps read like a table ('CTEs, subqueries and views').
- **NULL:** the database's mark for "no value here"; `count(column)` skips it ('NULL: the value that is not there').
- **Integer division:** a whole number divided by a whole number is cut to a whole number in PostgreSQL, so `100.0 * a / b` is the safe way to write a percentage ('SELECT and the order of execution').
- **psql:** PostgreSQL's own tool for typing SQL, which runs inside the database's container.

> **From Priya, head of the shop:** Thousands of people look at our products every day, but only a few hundred pay. I need to know where the others give up: before the basket, at the basket, or at the checkout, and whether it is worse on phones or for visitors who come from ads. And please, one number for "conversion" that everyone computes the same way: last week two reports gave 4.9% and 5.4% for the same four months.

## How to use this page

Everything for this iteration is on this one page. Work from top to bottom, and do not look at the answers before you have answered.

| Step | What you do | Time |
|---|---|---|
| [Quiz before](#quiz-before) | Answer 10 questions about earlier iterations, then check them | 5 min |
| [Theory](#theory) | Read the ideas behind this iteration | 5 min |
| [Practice](#practice) | Count the funnel in one query, split it by device and channel, compare two averages, pivot, add subtotals, run the funnel report | 10 min |
| [Quiz after](#quiz-after) | Answer 10 questions about what you did, then check them | 5 min |
| [Interview questions](#interview-questions) | Answer two out loud, then compare with the model answers | 5 min |
| [Finish](#finish) | Write down your scores and what you measured, and save your work | 2 min |
| [Answers](#answers) | All the answers, at the end of the page | |

## Quiz before

All 10 questions come back to what earlier iterations taught. Most are about what this iteration stands on: the table of made-up visits and its shop day, counting with a condition, the share of a total, keeping one row per group, joins that repeat rows, and dividing two counts. Two come from further back: how to test a change fairly, and the number that must not get worse. Each one is marked *review* with the iteration it comes from. Write your answer on the **Your answer** line under each question, or run `uv run python scripts/quiz.py 043` to answer by clicking. Answer all 10 first, and only then check them in [Answers: quiz before](#answers-quiz-before) at the end of this page.

A few words used below: a **table** holds data in rows (records) and columns (kinds of values); a **query** is a question written in SQL, the language of databases; an **event** is one row of the table `events`, one thing a visitor did at one moment.

**1.** *(review: 'Product metrics: active users, retention, churn')* Every query on `events` takes the day as `(event_time AT TIME ZONE 'America/Sao_Paulo')::date`, not as `event_time::date`. Why?

- A. `event_time` is a moment stored in UTC (the world's reference clock), and the shop's day is a day on Brasilia's clock, 3 hours behind; without the conversion a visit at 22:00 in Sao Paulo would land on the next day
- B. `event_time::date` is refused for a column of the type timestamptz
- C. It makes the query faster, because the index is on Sao Paulo's time
- D. The made-up visitors all live in Sao Paulo

**Your answer:**

**2.** *(review: 'Product metrics: active users, retention, churn')* What in the table `events` is real data from the Olist shop, and what is made up?

- A. Everything is real: the events come from the shop's web server
- B. The page views are real; the baskets and payments are made up
- C. Only the payments are real: each one is a real order, at its real moment; the page views, baskets, checkouts, devices and channels are made up by a script with a fixed seed
- D. Nothing is real: even the payments are made up

**Your answer:**

**3.** *(review: 'Product metrics: active users, retention, churn')* `SELECT shop_day, count(DISTINCT visitor_id) FROM ... GROUP BY shop_day` returns 119 rows for the 122 days from 1 April to 31 July 2018. Why?

- A. GROUP BY drops the first and the last day of a range
- B. On three days (16 May, 3 and 4 July) the tracking was broken in our story, so they have no events; a day without rows makes no group, so it is missing, not 0
- C. Three days had exactly the same number of visitors and were merged
- D. `count(DISTINCT ...)` skips the days with few visitors

**Your answer:**

**4.** *(review: 'Product metrics: active users, retention, churn')* The retention query uses `count(*) FILTER (WHERE first_day + 30 <= last_day)`. What does the `FILTER` part do?

- A. It removes the rows from the result of the whole query
- B. The count looks only at the rows of the group for which the condition is true; the other aggregates of the same query still see every row
- C. It sorts the rows before counting them
- D. It counts the rows for which the condition is false

**Your answer:**

**5.** *(review: 'Window functions: running totals')* `100 * sum(price) / sum(sum(price)) OVER ()` gives each state's share of the shop's revenue. What does the empty `OVER ()` do?

- A. It sorts the states by revenue
- B. It makes the window one row long, so each state is divided by itself
- C. It restarts the sum for every state
- D. The window is every row of the result, so each state's row gets the grand total next to its own value

**Your answer:**

**6.** *(review: 'Duplicates and upserts')* A table holds several versions of each order, with a version number. Which query keeps only the newest version of each order, in any database?

- A. `SELECT DISTINCT * FROM feed`
- B. `SELECT order_id, max(version) FROM feed GROUP BY order_id`, which keeps all the other columns too
- C. Number the rows of each order from the newest with `row_number() OVER (PARTITION BY order_id ORDER BY version DESC)` in a CTE, and keep the rows numbered 1
- D. `SELECT * FROM feed ORDER BY version DESC LIMIT 1`

**Your answer:**

**7.** *(review: 'Joins and their traps')* To count the visitors who paid, a query joins each visitor's page views to their payments on `visitor_id`, and then counts the rows with `count(*)`. A visitor with 12 page views and 1 payment adds 12 to the count. What went wrong?

- A. The join repeats the payment once for every page view of the same visitor (a fan-out), so `count(*)` counts pairs, not people; count `DISTINCT visitor_id`, or reduce each side to one row per visitor before joining
- B. `count(*)` always counts NULLs twice
- C. The join should have been a LEFT JOIN, which repeats nothing
- D. Nothing: each page view is a separate customer

**Your answer:**

**8.** *(review: 'SELECT and the order of execution')* A daily conversion rate is written `count(*) FILTER (WHERE paid) / count(*) * 100`, and it shows 0 on every day, although some visitors paid. Which rewrite gives the right percentage?

- A. `100.0 * count(*) FILTER (WHERE paid) / count(*)`: the decimal 100.0 comes first, so the division is done with decimals
- B. `count(*) FILTER (WHERE paid) / (count(*) * 100)`
- C. `round(count(*) FILTER (WHERE paid) / count(*), 2) * 100`
- D. `count(*) FILTER (WHERE paid) * 100 / count(*) * 1.0`, which turns the result into a decimal at the end

**Your answer:**

**9.** *(review: 'From a business goal to an ML task')* The shop wants to know whether a new checkout page makes more baskets end in a payment. What is the fair way to find out?

- A. Switch the page on for everyone and compare this month with last month
- B. Show the new page only to the visitors who seem likely to buy
- C. An A/B test: split visitors at random into two groups that differ only in the checkout page, and compare the share of baskets paid in each group
- D. Ask ten customers which page they like better

**Your answer:**

**10.** *(review: 'From a business goal to an ML task')* While the team raises the share of baskets that end in a payment, which number would be a **guardrail metric**?

- A. The share of baskets paid itself
- B. The number of page views per day
- C. The speed of the database
- D. A number that must not get worse meanwhile, such as the share of paid orders that are canceled or returned afterwards

**Your answer:**

**Done?** Check yourself in [Answers: quiz before](#answers-quiz-before), then come back and read the theory.

## Theory

What a funnel is, how to count it in one query, why two honest-looking averages give two different conversions, and how to turn rows into the columns and subtotals of a report. Every new word is explained the first time it appears.

### 1. A funnel, and the first question: what is one unit?

A **funnel** is the list of steps that people take towards a goal, with the number of people who reach each step. Ours has four steps, the four kinds of events in the table `events`: `page_view` (looked at a product), `add_to_cart` (put it in the basket), `checkout` (went to the page where you pay) and `payment` (paid: a real Olist order). Fewer people reach each step than the step before, so drawn as bars it narrows like a kitchen funnel. The step where most people leave is called the **drop-off** point: that is where the shop should look first.

Before any SQL, decide what one **unit** of the funnel is: what is counted at each step. The table offers three natural choices:

- **A visitor**, over the whole four months: did this person ever pay?
- **A visitor on a day** (a **visitor-day**): did this person pay on the day they came? This page's main choice.
- **A visit** (a session, one sitting of a visitor): did they pay in that sitting? Cutting the events into sessions is the subject of 'Sessions, streaks and overlaps'; here we stay with days.

Counting **events** is not a choice: one visitor makes a dozen page views. `01_funnel.sql` shows why. The table has 2,094,359 page views and 25,442 payments; 25,442 ÷ 2,094,359 = 1.2% sounds like a conversion, but it compares clicks with orders, not people with people. Counted as people, the same steps are:

| Step | Events | Visitors (over four months) | Visitor-days |
|---|---|---|---|
| page_view | 2,094,359 | 173,122 | 513,580 |
| add_to_cart | 90,100 | 55,886 | 86,707 |
| checkout | 44,277 | 36,322 | 43,709 |
| payment | 25,442 | 25,067 | 25,339 |

The unit changes the answer: 25,067 of 173,122 **visitors** paid at least once (14.48%), but only 25,339 of 513,580 **visitor-days** ended with a payment (4.93%). Both are true. A visitor gets many days to make up their mind, so per visitor the share is higher. Like a driving test: "how many learners passed?" and "how many attempts passed?" are different questions. Say the unit out loud before you give a number. (25,442 payments but 25,339 paying visitor-days: some visitors paid for two orders on the same day.)

### 2. Conversion rates: step by step and overall

A **conversion rate** is the share of units that go on from one step to another:

```
conversion from step A to step B = units that reached B / units that reached A
```

Read it as "of those who reached A, the share who also reached B". With the visitor-days:

- page view → basket: 86,707 / 513,580 = **16.9%**: one visitor-day in six puts something in the basket;
- basket → checkout: 43,709 / 86,707 = **50.4%**: half of the baskets reach the checkout;
- checkout → payment: 25,339 / 43,709 = **58.0%**: a bit more than half of the checkouts are paid;
- **overall** (page view → payment): 25,339 / 513,580 = **4.93%**.

So the biggest loss in people is the first step: 426,873 of the 513,580 visitor-days (83%) never touch the basket. The worst *rate* after that is the checkout: 42% of those who start paying do not finish, which in a real shop points at the payment page (a broken card form, a surprise delivery cost).

The overall rate is the **product** of the step rates: 0.169 × 0.504 × 0.580 = 0.0493. The reason: (B/A) × (C/B) × (D/C) = D/A, because each middle count is on the bottom of one fraction and on the top of the next, and cancels out. It also shows how small gains multiply: raising each of the three step rates by a tenth (16.9% to 18.6%, and so on) raises the overall rate by 1.1 × 1.1 × 1.1 = 1.33 times, a third.

### 3. The funnel in one query: conditional aggregation

The interview question "build a conversion funnel from page view to payment in one query" has a standard answer, in two steps:

1. Make **one row per unit** (visitor and day), with a 1 or a 0 per step: "did this step happen?"
2. **Add up** the 1s of each step. The counts, and the rates between them, come out in one row.

Step 1 needs **conditional aggregation**: an aggregate function that only looks at the rows meeting a condition. The portable way, which works in every database, is `CASE WHEN`:

```sql
WITH units AS (
    SELECT visitor_id,
           (event_time AT TIME ZONE 'America/Sao_Paulo')::date         AS shop_day,
           max(CASE WHEN event_type = 'page_view'   THEN 1 ELSE 0 END) AS viewed,
           max(CASE WHEN event_type = 'add_to_cart' THEN 1 ELSE 0 END) AS carted,
           max(CASE WHEN event_type = 'checkout'    THEN 1 ELSE 0 END) AS checked_out,
           max(CASE WHEN event_type = 'payment'     THEN 1 ELSE 0 END) AS paid
    FROM events
    GROUP BY 1, 2
)
SELECT sum(viewed)      AS page_view,
       sum(carted)      AS add_to_cart,
       sum(checked_out) AS checkout,
       sum(paid)        AS payment
FROM units;
```

`CASE WHEN condition THEN a ELSE b END` gives a when the condition is true and b otherwise. For every event of a visitor-day, `CASE WHEN event_type = 'payment' THEN 1 ELSE 0 END` is 1 on the payment rows and 0 on the others; `max` over the visitor-day's rows is 1 if **at least one** row was a payment. (`sum` instead of `max` would count the payment events, 2 for a visitor who paid twice that day: a different question.) A few equivalent spellings, all on this page:

- `count(CASE WHEN c THEN 1 END)`: with no `ELSE`, the CASE gives NULL when c is false, and `count` skips NULLs, so it counts the rows where c is true.
- `count(*) FILTER (WHERE c)`: PostgreSQL's shorter way, which you met in the retention queries of 'Product metrics: active users, retention, churn'. `bool_or(c)` is true if c is true on at least one row.
- `avg(CASE WHEN c THEN 1 ELSE 0 END)`: the average of 1s and 0s is the **share** of rows where c is true. 2 true among 4 rows: (1 + 0 + 1 + 0) ÷ 4 = 0.5.

Why one query and not four (one per step)? The four counts come from the same reading of the table at the same moment, so they always fit together, and adding a step or a split is one more line. It is not always faster: we timed it (practice step 2), and on our table the four separate queries took 2.5 s against 2.8 to 3.0 s for the single pass, because almost all the work is grouping two million page views into visitor-days, which both ways do once. On a **data warehouse** (a database built for big questions over huge tables, such as BigQuery) that bills by the amount of data read, reading once instead of four times matters more.

### 4. In any order, or in order?

The query above asks "did each step happen that day?", in **any order**. A stricter funnel counts a step only if it came **after** the step before: a payment counts only after a checkout, which counts only after a basket, which counts only after a page view. One way to write it: keep the **first moment** of each step per unit, `min(event_time) FILTER (WHERE event_type = 'checkout')`, and demand that each first moment is later than the one before:

```sql
count(*) FILTER (WHERE paid > checked_out AND checked_out > carted AND carted > viewed)
```

A step that never happened has a NULL first moment, and a comparison with NULL is never true, so a missing step stops the chain. In order, the funnel is 513,580 → 86,621 → 43,619 → 25,293 instead of 513,580 → 86,707 → 43,709 → 25,339. Which units differ? `01_funnel.sql` finds 144 of them, and **all 144** start before 00:30. A visit that began at 23:50 goes on after midnight: its payment falls on the next shop day, while its page views stay on the day before. So the "next day" has a payment without a page view. This is a cost of the visitor-day unit, which a funnel by visits avoids. The small difference (0.2% of the payments) says that in our data the steps almost always come in order; on real data, a big gap between the two funnels is a sign of tracking problems (a payment event logged without the page before it).

Real funnel tools add one more rule: a **conversion window**, the time allowed from the first step to the last (for example one hour, or seven days). Our visitor-day is a window that ends at midnight.

### 5. A funnel per device and per channel: a split changes the unit

To find *where* people give up, split the funnel by a **segment**, a group of units that share a value: the device (mobile, desktop, tablet) or the traffic **channel** (where the visit came from: search, ads, social, direct, email). Add the column to the `GROUP BY` of the units, and to the final `GROUP BY`. Every event carries the device and the channel of its visit, so the unit becomes "a visitor on a day on one device" (or "from one channel"). In order, from `02_funnel_by_segment.sql`:

| Channel | page_view | add_to_cart | checkout | payment | view → basket | basket → checkout | checkout → pay | overall |
|---|---|---|---|---|---|---|---|---|
| direct | 179,146 | 28,156 | 14,346 | 8,488 | 15.7% | 51.0% | 59.2% | 4.74% |
| email | 89,611 | 13,387 | 6,827 | 4,052 | 14.9% | 51.0% | 59.4% | 4.52% |
| social | 69,688 | 10,330 | 5,033 | 2,929 | 14.8% | 48.7% | 58.2% | 4.20% |
| search | 152,596 | 22,616 | 11,022 | 6,087 | 14.8% | 48.7% | 55.2% | 3.99% |
| ads | 94,547 | 13,933 | 6,758 | 3,749 | 14.7% | 48.5% | 55.5% | 3.97% |

The three devices are nearly the same (desktop 4.82%, mobile 4.82%, tablet 4.90%): the script that made the visits gives the device no influence. The channels differ: direct and e-mail convert better than search and ads. The script did not give any channel its own conversion either. It picks a visit's channel from the visit's place: first visits come mostly from search and ads, later visits mostly direct and by e-mail, and the people who come back are more often buyers. Real data behaves the same way, for the same reason: "who arrives through a channel" explains much of its conversion, so a fair comparison of channels compares similar visitors.

Now a puzzle. **Every** channel converts worse than the shop as a whole (3.97% to 4.74%, against 4.93%), and every device too (4.82% to 4.90%). How can every part be below the whole? Because the split changed the unit. A visitor who came from an ad in the morning and typed the address in the evening is **one** visitor-day of the shop, but **two** units of the channel split, and only one of them holds the payment. The shop has 513,642 visitor-days; the device split has 524,524 units and the channel split 585,677. More units with the same payments give lower rates. So never add up the rows of a split to get the shop's number, and never compare a split's rates with a total computed on another unit.

### 6. The average of percentages is not the percentage of the totals

Priya's two reports: one gave 4.9% for the four months, the other 5.4%. Both started from the monthly conversion of `03_average_of_percentages.sql` (payment visitor-days ÷ page-view visitor-days):

| Month | Paid | Visitor-days | Conversion |
|---|---|---|---|
| April 2018 | 6,912 | 82,191 | 8.41% |
| May 2018 | 6,495 | 124,905 | 5.20% |
| June 2018 | 6,150 | 147,361 | 4.17% |
| July 2018 | 5,782 | 159,123 | 3.63% |

- The **average of the ratios** (the plain average of the four percentages): (8.41 + 5.20 + 4.17 + 3.63) ÷ 4 = 21.41 ÷ 4 = **5.35%**.
- The **ratio of sums** (all the tops divided by all the bottoms): (6,912 + 6,495 + 6,150 + 5,782) ÷ (82,191 + 124,905 + 147,361 + 159,123) = 25,339 ÷ 513,580 = **4.93%**.

The conversion of the four months is **4.93%**: it is the share of all visitor-days that ended in a payment. The 5.35% gives small April (82,191 visitor-days) the same weight as big July (159,123), so April's high rate pulls it up. The formula behind it:

```
ratio of sums = sum over groups of (rate of the group × share of the group in the bottom)
```

Read it as "the ratio of sums is a **weighted average** of the rates, each rate weighted by its group's size". April holds 82,191 ÷ 513,580 = 16% of the visitor-days, so its 8.41% counts 16%, not 25%: 0.0841 × 0.160 + 0.0520 × 0.243 + 0.0417 × 0.287 + 0.0363 × 0.310 = 0.0493. The two averages agree only when every group has the same size. A school example: one class of 10 pupils with 9 passes (90%) and one class of 30 with 15 passes (50%). The average of the two rates is 70%; but 24 of the 40 pupils passed, 60%.

The trap grows with small groups. Averaged over the 119 days, the daily rates give **5.43%** (from 2.05% on 7 July to 14.29% on 2 April: early April had few known visitors, as the tracking had only started, but as many orders as any day). Averaged over the 173,122 visitors (each visitor's paying days ÷ their days), they give **6.43%**: a buyer who came once and paid counts as 100%, as much as a loyal visitor with 60 days.

Why April is high at all: the payments are about the same every month (the real orders), while the number of known visitors grows month after month, because regular and loyal visitors pile up after the tracking started. A rate can fall because its bottom grows, as stickiness grew because of its bottom in 'Product metrics: active users, retention, churn'.

When is the plain average the right one? When each group should count the same on purpose: "how does a typical day look?" or "the average student's pass rate across schools". Then say so, and still show the sizes. In SQL, the honest total is always `sum(top) / sum(bottom)`, never `avg(rate)`.

### 7. Pivot: turning rows into columns

`GROUP BY month, device` gives the **long form**: one row per month and device (12 rows), easy for a database and hard to read for a person. A report wants the **wide form**: one row per month and one column per device. Turning the values of one column into columns of their own is a **pivot**. In SQL it is conditional aggregation again, one aggregate per new column:

```sql
SELECT date_trunc('month', event_time AT TIME ZONE 'America/Sao_Paulo')::date AS month,
       sum(CASE WHEN device = 'mobile'  THEN 1 ELSE 0 END) AS mobile,
       sum(CASE WHEN device = 'desktop' THEN 1 ELSE 0 END) AS desktop,
       sum(CASE WHEN device = 'tablet'  THEN 1 ELSE 0 END) AS tablet,
       count(*)                                            AS all_devices
FROM events
WHERE event_type = 'payment'
GROUP BY 1
ORDER BY 1;
```

Each payment row adds 1 to the column of its own device and 0 to the others, like sorting letters into pigeonholes. April 2018: 4,284 on mobile, 2,170 on desktop, 485 on tablet, 6,939 in all. (`date_trunc('month', d)` gives the first day of d's month.) Two limits of a pivot to know:

- **The columns must be written out.** SQL needs to know the columns before it runs, so a new device (a smart TV) gets no column until someone adds a line. Tools that build the list on the fly write the SQL text first, then run it.
- **PostgreSQL has no `PIVOT`.** SQL Server, Oracle, Snowflake, BigQuery and DuckDB accept `... PIVOT (count(*) FOR device IN ('mobile', 'desktop'))`; our PostgreSQL 19 answers `syntax error at or near "("` (part 4 of `04_pivot.sql` shows it). PostgreSQL's extension `tablefunc` (an add-on that must be installed with `CREATE EXTENSION`) has a function `crosstab` for this, but `CASE WHEN` or `FILTER` work everywhere and are what interviewers expect.

The opposite, **unpivot**, turns columns back into rows (one `SELECT` per column, stacked with `UNION ALL`, is the portable way).

### 8. Subtotals: GROUPING SETS, ROLLUP and CUBE

A report also wants subtotals: the payments of each month on each device, plus each month's total, plus the grand total. Three `GROUP BY` queries glued with `UNION ALL` would do it; SQL has a shorter way.

- **GROUPING SETS** lists the groupings to compute, in one query. `GROUP BY GROUPING SETS ((month), (device), ())` gives one row per month, one per device, and one for everything: `()` means "group by nothing", the grand total. Our 25,442 payments: 4 month rows, 3 device rows (desktop 7,992, mobile 15,622, tablet 1,828) and 1 total row, 8 rows.
- **ROLLUP (month, device)** is short for the grouping sets (month, device), (month) and (): detail, a subtotal per month, a grand total, like the subtotals of a printed bank statement. With 4 months and 3 devices: 12 + 4 + 1 = **17 rows**. The grand total row says 25,442 payments for 4,267,412.42 reais (the money comes from the real table `order_payments`).
- **CUBE (device, channel)** gives **every** combination: (device, channel), (device), (channel) and (). With n columns that is 2ⁿ grouping sets (2 × 2 = 4 here). Our 3 devices and 5 channels: 15 + 3 + 5 + 1 = **24 rows**.

In a subtotal row, the column that was not grouped holds **NULL**: the April subtotal has NULL as its device. If the data itself can hold NULLs, a real NULL and a subtotal NULL look the same. The function **GROUPING(column)** tells them apart: 1 when the column was not grouped in that row (a subtotal over all its values), 0 otherwise. `CASE WHEN GROUPING(device) = 1 THEN 'all devices' ELSE device END` labels the subtotal rows. With several columns, `GROUPING(month, device)` reads the 1s and 0s as a binary number (1, 2 or 3 for our sets), handy for sorting.

Two things stay right in subtotal rows if you write them right:

- **Rates**: compute them from the row's own sums, `100.0 * sum(paid) / sum(viewed)`, and every subtotal row holds the correct ratio of sums. Never average the rates of the detail rows.
- **Distinct counts**: each grouping set counts its own distinct values. `count(DISTINCT visitor_id)` with `ROLLUP (month)` gives 44,497, 54,010, 57,792 and 58,558 for the months, and **173,122** for the total row, not their sum of 214,857: a person who came in April and May counts once in the total. Adding up the month rows yourself would be wrong.

One more thing: the "all devices, all channels" row of the CUBE says 4.31%, not the shop's 4.93%. Its unit is "a visitor-day on one device from one channel" (588,108 units with a page view), the unit of part 5. A subtotal is only as right as the unit underneath it.

### 9. A classic: the cancellation rate per day without banned users

A famous interview task (from a taxi company's trips table) asks: "for each day, the share of trips canceled, leaving out trips whose rider or driver is banned". It combines three ideas of this page and earlier ones: a share per group with conditional aggregation, and leaving rows out with a safe anti-join (a test that a row has **no** partner, written `NOT EXISTS`, which 'NULL: the value that is not there' showed is safer than `NOT IN`).

The shop has orders and sellers, but no list of banned sellers. So `06_cancellation_rate.sql` **pretends**: the shop bans a seller with at least 3 canceled orders when more than a quarter of their orders were canceled. Three sellers match (one with 5 canceled of 13 orders). The rate per day, for all orders and without the banned sellers:

```sql
round(100.0 * avg(CASE WHEN order_status = 'canceled' THEN 1 ELSE 0 END), 2)
```

On 7 August 2018: 9 of 370 orders were canceled, 2.43%; without the 2 orders of banned sellers, 7 of 368, **1.90%**. Things to say in an interview: which statuses count as canceled (Olist also has `unavailable`), which users are excluded and why, that a day with zero orders has no row, and that the rate's bottom is all orders of that day after the exclusion.

### Key terms

| Term | Meaning |
|---|---|
| **Funnel** | The steps people take towards a goal, with the number of units that reach each step; it narrows at every step |
| **Unit (of a funnel)** | What is counted at each step: a visitor, a visitor on a day, or a visit; it must be chosen first |
| **Visitor-day** | One visitor on one day of the shop's clock; the main unit of this page's funnels |
| **Drop-off** | The units lost between two steps; the step where most leave is where to look first |
| **Conversion rate** | Units that reached a step ÷ units that reached an earlier step; overall: last step ÷ first step |
| **Funnel in order** | A funnel that counts a step only if it came after the step before it |
| **Conversion window** | The time allowed from the first step to the last, such as one hour or seven days |
| **Segment** | A group of units that share a value, such as everything on mobile; a funnel can be split by it |
| **Conditional aggregation** | An aggregate that only looks at the rows meeting a condition: sum(CASE WHEN ... THEN 1 ELSE 0 END), or count(*) FILTER (WHERE ...) |
| **CASE WHEN** | CASE WHEN condition THEN a ELSE b END gives a when the condition is true, otherwise b (NULL when there is no ELSE) |
| **Ratio of sums** | Sum of all the tops ÷ sum of all the bottoms: the honest total rate, a weighted average of the groups' rates |
| **Average of ratios** | The plain average of several groups' rates; gives a small group as much weight as a big one |
| **Weighted average** | An average in which each value counts in proportion to a weight, such as the size of its group |
| **Pivot** | Turning the values of one column into columns of their own: from the long form to the wide form |
| **Long form / wide form** | One row per combination of values / one row per value of one column and one column per value of another |
| **Unpivot** | The opposite of a pivot: turning columns back into rows |
| **GROUPING SETS** | Several groupings in one GROUP BY; () is the grand total |
| **ROLLUP** | ROLLUP (a, b) = the grouping sets (a, b), (a) and (): detail, subtotals and a grand total |
| **CUBE** | CUBE (a, b) = every combination: (a, b), (a), (b) and (); 2ⁿ grouping sets for n columns |
| **GROUPING()** | Gives 1 in a row where a column was not grouped (a subtotal), 0 where it was |
| **crosstab** | The pivot function of PostgreSQL's add-on tablefunc |

### Common mistakes

- Counting events instead of units: 25,442 payments ÷ 2,094,359 page views = 1.2% compares clicks with orders.
- Giving a conversion without its unit: per visitor 14.48%, per visitor-day 4.93%.
- Averaging percentages to get a total: 5.35% instead of 4.93%. Use `sum(top) / sum(bottom)`.
- Writing `count(*) FILTER (...) / count(*)` without `100.0` or `::numeric`: integer division gives 0.
- Using `sum(CASE ...)` per unit where `max(CASE ...)` was meant: a visitor who paid twice that day counts twice.
- Comparing the rates of a split with the total, or adding up a split's rows, when the split changed the unit.
- Ignoring the order of the steps when the data can hold a payment without a checkout; or forgetting that a day boundary cuts visits at midnight.
- Explaining a channel's conversion by the channel alone, when who arrives through it decides much of it.
- Reading a subtotal's NULL as missing data; use `GROUPING()`.
- Adding up distinct counts of the detail rows instead of letting `ROLLUP` count them again.
- Expecting `PIVOT` in PostgreSQL; write the columns with `CASE WHEN` or `FILTER`.
- Counting canceled orders without saying which statuses count and which users are excluded.

### Read more

- PostgreSQL docs, [*Table Expressions*](https://www.postgresql.org/docs/current/queries-table-expressions.html): look for "GROUPING SETS, CUBE, and ROLLUP".
- PostgreSQL docs, [*Aggregate Functions*](https://www.postgresql.org/docs/current/functions-aggregate.html): `bool_or`, and `GROUPING` in the table "Grouping Operations".
- PostgreSQL docs, [*Conditional Expressions*](https://www.postgresql.org/docs/current/functions-conditional.html): `CASE`, `COALESCE`, `NULLIF`.
- PostgreSQL docs, [*Value Expressions*](https://www.postgresql.org/docs/current/sql-expressions.html): look for "Aggregate Expressions" and the `FILTER` clause.
- PostgreSQL docs, [*tablefunc*](https://www.postgresql.org/docs/current/tablefunc.html): `crosstab`, the add-on's pivot.
- Mixpanel docs, [*Funnels overview*](https://docs.mixpanel.com/docs/reports/funnels/funnels-overview): how a product analytics tool counts conversions from one event to the next within a time window.

## Practice

Everything runs in one **terminal** (the text window where you type commands), in the project folder: `cd ~/orbit`, with the database running (`docker compose -f infra/docker-compose.yml ps` says `healthy`). No graphics card is needed.

The SQL of this iteration is in the folder [`sql/043-funnels-and-pivots/`](../../sql/043-funnels-and-pivots/). Every file starts with a comment that says how to run it and what it does. They all run the same way: **psql** (PostgreSQL's tool for SQL) inside the container reads the file from this computer:

```bash
docker exec -i orbit-postgres psql -U orbit -d orbit < sql/043-funnels-and-pivots/FILE.sql
```

(`docker exec -i` runs a command inside the container `orbit-postgres` and passes it what comes after `<`, the file; `-U orbit` is the user, `-d orbit` the database.) The six files only read: nothing in the database changes, and nothing needs undoing. The only table they make is a **temporary table** in `03_average_of_percentages.sql`, which disappears when psql ends.

### 1. Check that the visits are there (1 min)

The funnel reads the table `events` (one row per page view, basket, checkout or payment). It is made by the generator of 'Product metrics: active users, retention, churn'. Check whether your database has it:

```bash
docker exec -i orbit-postgres psql -U orbit -d orbit -c "SELECT count(*) FROM events;"
```

It should print `2254178`. If it says `relation "events" does not exist`, make the table first (about 45 seconds; it always makes the same table, from the seed 42, and is safe to run twice):

```bash
uv run python -m orbit.data.visits
```

### 2. The funnel in one query (2 min)

```bash
docker exec -i orbit-postgres psql -U orbit -d orbit < sql/043-funnels-and-pivots/01_funnel.sql
```

[`01_funnel.sql`](../../sql/043-funnels-and-pivots/01_funnel.sql) runs in about half a minute and prints four parts: events and visitors per step; the **funnel** (the steps to a purchase) per visitor-day with `CASE WHEN`, with the **conversion** of each step (the share that went on to the next one); the same funnel in order with `FILTER`; the 144 units that differ (all starting before 00:30); and the funnel per visitor over four months. Part 2 prints:

```
 page_view | add_to_cart | checkout | payment | view_to_cart_pct | cart_to_checkout_pct | checkout_to_pay_pct | overall_pct
    513580 |       86707 |    43709 |   25339 |             16.9 |                 50.4 |                58.0 |        4.93
```

Read the query of part 2 from top to bottom: one row per visitor and day with `max(CASE WHEN ... THEN 1 ELSE 0 END)` per step, then the sums, then the rates with `100.0 *` and `nullif(..., 0)` (which turns a division by zero into NULL instead of an error).

Then time three ways to count the same funnel:

```bash
uv run python sql/043-funnels-and-pivots/time_funnel.py
```

[`time_funnel.py`](../../sql/043-funnels-and-pivots/time_funnel.py) runs each way once to warm up and then five times, and prints the **median** (the middle time). It also checks that all three give the same four numbers. On our server, in two runs of the script: one pass with `CASE WHEN` 2,800 and 2,983 ms, one pass with `FILTER` 2,845 and 2,945 ms, one query per step 2,517 and 2,565 ms. Theory part 3 explains why the single pass is not faster here.

### 3. Split by device and channel (2 min)

```bash
docker exec -i orbit-postgres psql -U orbit -d orbit < sql/043-funnels-and-pivots/02_funnel_by_segment.sql
```

[`02_funnel_by_segment.sql`](../../sql/043-funnels-and-pivots/02_funnel_by_segment.sql) prints one funnel per device and one per **channel** (where the visit came from), the table of theory part 5, then the units of each split: 513,642 visitor-days, 524,524 device units, 585,677 channel units. Find the step where search and ads lose most against direct: the checkout (55.2% and 55.5% against 59.2%). Then check the puzzle of part 5: every channel's overall rate is below 4.93%.

### 4. Two averages, two answers (1 min)

```bash
docker exec -i orbit-postgres psql -U orbit -d orbit < sql/043-funnels-and-pivots/03_average_of_percentages.sql
```

[`03_average_of_percentages.sql`](../../sql/043-funnels-and-pivots/03_average_of_percentages.sql) prints the four months with `all months` (the **ratio of sums**, 4.93%) and `average of months` (the plain average of the four rates, 5.35%), then the same over 119 days (5.43%) and over 173,122 visitors (6.43%). Work out the 5.35% on paper from the four rates, and the 4.93% from the two sums: these are Priya's two reports.

### 5. Pivot and subtotals (2 min)

```bash
docker exec -i orbit-postgres psql -U orbit -d orbit < sql/043-funnels-and-pivots/04_pivot.sql
docker exec -i orbit-postgres psql -U orbit -d orbit < sql/043-funnels-and-pivots/05_subtotals.sql
```

[`04_pivot.sql`](../../sql/043-funnels-and-pivots/04_pivot.sql) shows the long form (12 rows), the **pivot** (rows turned into columns) with `CASE WHEN` and with `FILTER`, and ends with an `ERROR: syntax error` on purpose: PostgreSQL has no `PIVOT`. [`05_subtotals.sql`](../../sql/043-funnels-and-pivots/05_subtotals.sql) prints the 17 rows of `ROLLUP (month, device)` (detail, a subtotal per month, a grand total) with payments and revenue, the 24 rows of `CUBE (device, channel)` (every combination) with a conversion in every row, the 8 rows of `GROUPING SETS` with the `grouping_bits` column, and the distinct visitors per month with their total of 173,122. Look at the April rows of the ROLLUP:

```
   month    |   device    | payments |  revenue
 2018-04-01 | desktop     |     2170 |  349888.96
 2018-04-01 | mobile      |     4284 |  722079.06
 2018-04-01 | tablet      |      485 |   88817.46
 2018-04-01 | all devices |     6939 | 1160785.48
```

`all devices` is a label written by `CASE WHEN GROUPING(device) = 1`; without it the cell would be NULL.

### 6. Cancellations, the funnel report and the checks (2 min)

```bash
docker exec -i orbit-postgres psql -U orbit -d orbit < sql/043-funnels-and-pivots/06_cancellation_rate.sql
uv run python -m orbit.data.funnel --by channel
uv run pytest tests/test_funnel.py
uv run python -m orbit.data.question_library
```

The first command prints the three made-up banned sellers and the **cancellation rate** (canceled orders ÷ all orders) of 1 to 10 August 2018, with and without them (7 August: 2.43% and 1.90%).

The second runs the part of the product this iteration builds, [`src/orbit/data/funnel.py`](../../src/orbit/data/funnel.py): open it and read the text at its top. It writes the funnel query for you (steps in order, per visitor-day, optionally split by `device`, `channel` or `state`, optionally for a range of days with `--from` and `--to`), runs it, and prints the counts, the step conversions and the overall conversion; `--sql` prints the query instead, and `--any-order` drops the order rule. A column name typed by a person is checked against a fixed list before it goes into the SQL, so nobody can slip their own SQL in. It takes about 3.4 s and prints:

```
funnel by a visitor on a day, per channel, steps in order
segment      page_view add_to_cart    checkout     payment      view>cart  cart>checkout   checkout>pay   overall
ads             94,547      13,933       6,758       3,749          14.7%          48.5%          55.5%      4.0%
direct         179,146      28,156      14,346       8,488          15.7%          51.0%          59.2%      4.7%
...
```

The third runs the 13 tests of [`tests/test_funnel.py`](../../tests/test_funnel.py). Eleven need no database: the rates of the shop's funnel, 4.93% against 5.35% from the monthly numbers, the text of the query, and a plain Python funnel on a few made-up events (a full visit, a basket left behind, a visit across midnight). Two need the table `events` and are skipped without it: they compare the SQL funnel with the Python funnel on all events of Monday 14 May 2018, and check the totals on this page. The last command checks the phase's **question library** (every question about the shop in plain English, next to its checked query): this iteration adds 13 entries in [`library.sql`](../../sql/043-funnels-and-pivots/library.sql), from `funnel_per_visitor_day` to `cancellation_rate_per_day_without_banned_sellers`; each prints `OK` with its rows, for example `OK    conversion_device_channel_cube    24 rows`.

### What you built

- The funnel report, with a command line and a function the assistant and later reports can call: [`src/orbit/data/funnel.py`](../../src/orbit/data/funnel.py)
- Six SQL files: the funnel in one query, the funnel by device and channel, the two averages, the pivot, the subtotals, and the cancellation rate: [`sql/043-funnels-and-pivots/`](../../sql/043-funnels-and-pivots/)
- A timing script for three ways to count a funnel: [`time_funnel.py`](../../sql/043-funnels-and-pivots/time_funnel.py)
- Thirteen questions with their checked queries for the question library: [`library.sql`](../../sql/043-funnels-and-pivots/library.sql)
- Tests, most of them without a database: [`tests/test_funnel.py`](../../tests/test_funnel.py)

**For the assistant:** the funnel steps are `page_view`, `add_to_cart`, `checkout`, `payment`. The default unit is a visitor on a shop day, with steps in order; say the unit with every number. A total rate is `sum(top) / sum(bottom)`, never the average of rates. A split by device or channel changes the unit, so its rows do not add up to the shop. PostgreSQL has no `PIVOT`: use `CASE WHEN` or `FILTER`.

## Quiz after

These questions are about what you built and saw. Write your answer on the **Your answer** line under each question. Answer all 10 first, and only then check them in [Answers: quiz after](#answers-quiz-after) at the end of this page.

Reminder: a **funnel** is the list of steps to a purchase with the number of units reaching each; a **unit** is what is counted (here usually a **visitor-day**, one visitor on one day of the shop's clock); a **conversion rate** is the units of a step ÷ the units of an earlier step; **conditional aggregation** is an aggregate that only looks at the rows meeting a condition; a **pivot** turns the values of one column into columns; `ROLLUP` and `CUBE` add subtotal rows.

**1.** The table has 25,442 payment events and 2,094,359 page view events. Why is 25,442 ÷ 2,094,359 = 1.2% not the shop's conversion?

- A. Because the payments are real and the page views are made up
- B. Because 1.2% must be multiplied by the number of steps
- C. Because the outage days are missing from the page views
- D. Because it divides orders by clicks: one visitor makes many page views; a funnel counts units (people, or people on a day) at every step

**Your answer:**

**2.** Basket → checkout was 43,709 ÷ 86,707 = 50.4%. What does 50.4% say?

- A. Half of all visitor-days reached the checkout
- B. Half of the checkouts were paid
- C. Of the visitor-days with something in the basket, half also reached the checkout
- D. Half of the baskets were emptied

**Your answer:**

**3.** The overall conversion, 4.93%, equals 16.9% × 50.4% × 58.0%. Why does multiplying the step rates give the overall rate?

- A. (B ÷ A) × (C ÷ B) × (D ÷ C) = D ÷ A: each middle count is on the bottom of one fraction and on the top of the next, and cancels out
- B. It is a coincidence of these numbers
- C. Because the steps are independent of each other
- D. Because each rate is computed on the same bottom, the page views

**Your answer:**

**4.** In the pivot, `sum(CASE WHEN device = 'mobile' THEN 1 ELSE 0 END)` gave 4,284 for April. What does it count?

- A. The visitors who used mobile at least once in April
- B. The page views on mobile in April
- C. The payments of April made on mobile: each payment row adds 1 to the column of its own device and 0 to the others
- D. The share of April's payments made on mobile

**Your answer:**

**5.** In order, the funnel has 25,293 payments; in any order, 25,339. All 144 units that differ start before 00:30. What happened?

- A. These visitors paid with two different cards
- B. The payments of the outage days are counted twice
- C. The `FILTER` clause skips the first event of each day
- D. Visits that began before midnight went on after it: the payment falls on the next shop day, while the page views stay on the day before

**Your answer:**

**6.** Per visitor over four months, 14.48% paid; per visitor-day, 4.93%. Which statement is right?

- A. One of the two queries is wrong
- B. 14.48% counts the made-up visitors twice
- C. 4.93% leaves out the loyal visitors
- D. Both are right for their unit: a visitor counts once and has many days to pay, so per visitor the share is higher; a number without its unit is ambiguous

**Your answer:**

**7.** Every channel converts below the shop (3.97% to 4.74%, against 4.93%). How can every part be below the whole?

- A. The channels leave out the payments of the outage days
- B. The split changed the unit: a visitor-day with visits from two channels becomes two units and only one holds the payment, so the channel split has 585,677 units against 513,642 visitor-days
- C. Direct visits are counted in two channels
- D. The rounding to two decimals lowers each rate

**Your answer:**

**8.** The monthly conversions were 8.41%, 5.20%, 4.17% and 3.63% on 82,191, 124,905, 147,361 and 159,123 visitor-days. Which number is the conversion of the four months, and why?

- A. 5.35%, because every month is equally important
- B. 4.93%, the ratio of sums (25,339 ÷ 513,580): the plain average 5.35% gives small April the same weight as big July
- C. 3.63%, the latest month
- D. 8.41%, the highest month, because the others had outages

**Your answer:**

**9.** `GROUP BY CUBE (device, channel)` returned 24 rows for 3 devices and 5 channels. Which rows?

- A. 15 rows for the device and channel pairs, 3 subtotals per device, 5 subtotals per channel, and 1 grand total
- B. 3 × 5 = 15 pairs, plus 9 empty rows
- C. 24 random combinations
- D. 15 pairs, plus 8 rows for the devices and channels with NULLs in the data, plus 1 total

**Your answer:**

**10.** `count(DISTINCT visitor_id)` with `ROLLUP (month)` gave 173,122 in the total row, while the four months add up to 214,857. Why?

- A. ROLLUP leaves out the visitors of July
- B. Each grouping set counts its own distinct visitors: a person who came in several months is in several month rows but only once in the total
- C. The total row counts only the buyers
- D. ROLLUP averages the months instead of adding them

**Your answer:**

**Done?** Check yourself in [Answers: quiz after](#answers-quiz-after).

## Interview questions

After this iteration you can answer these. Pick two, say your answer out loud in under 2 minutes, then compare with the [model answers](#answers-interview-questions) at the end of this page.

A few words appear in almost every question:

- **Funnel:** the steps people take towards a goal, with the number of units (people, people on a day, visits) that reach each step.
- **Conversion rate:** the units of a step ÷ the units of an earlier step.
- **Conditional aggregation:** an aggregate function that only looks at the rows meeting a condition, such as `sum(CASE WHEN status = 'canceled' THEN 1 ELSE 0 END)`.
- **Pivot:** turning the values of one column into columns of their own.
- **Grouping sets:** several groupings computed in one `GROUP BY`, for subtotals and totals.

### Data engineering

**1. Build a conversion funnel from page view to payment in one query.**

*Think of the unit first, one row per unit with a flag per step, the sums, the rates, and whether the steps must come in order.*

**2. Pivot a table: one row per month, one column per device. How do you do it in SQL?**

*Think of SUM(CASE WHEN ...), of FILTER, of the PIVOT keyword of some databases, and of what happens when a new device appears.*

**3. Compute the cancellation rate per day, leaving out banned users.**

*Think of a share with CASE WHEN, a safe way to leave rows out, and what counts as canceled.*

**4. What is the difference between the ratio of sums and the average of ratios? When is each right?**

*Think of groups of different sizes, of a weighted average, and of a number with the shop's months.*

**5. What do GROUPING SETS, ROLLUP and CUBE do? How do you tell a subtotal row from a NULL in the data?**

*Think of the grouping sets each one stands for, of 2ⁿ, of GROUPING(), and of rates and distinct counts in subtotal rows.*

### From the question banks

The folder [questions/](../../questions/) holds three lists of interview questions, with an estimate of how often each one is asked: **AI** (AI engineering), **DE** (data engineering) and **ML** (machine learning engineering). The number is the question's number in its list. This iteration prepares you for the questions below. Ask yourself each one. The last column says where on this page the answer is.

| Bank | Question | Where the answer is |
|---|---|---|
| DE 15 | Build a conversion funnel with conditional aggregation | [Interview question 1](#answers-interview-questions), [Theory, parts 1 to 4](#3-the-funnel-in-one-query-conditional-aggregation), [Practice, step 2](#2-the-funnel-in-one-query-2-min) |
| DE 20 | Pivot rows into columns with SUM(CASE WHEN ...) | [Interview question 2](#answers-interview-questions), [Theory, part 7](#7-pivot-turning-rows-into-columns), [Practice, step 5](#5-pivot-and-subtotals-2-min) |
| DE 31 | Compute the cancellation rate per day, without banned users | [Interview question 3](#answers-interview-questions), [Theory, part 9](#9-a-classic-the-cancellation-rate-per-day-without-banned-users), [Practice, step 6](#6-cancellations-the-funnel-report-and-the-checks-2-min) |
| DE 64 | Ratio of sums against average of ratios | [Interview question 4](#answers-interview-questions), [Theory, part 6](#6-the-average-of-percentages-is-not-the-percentage-of-the-totals), [Practice, step 4](#4-two-averages-two-answers-1-min) |
| DE 66 | GROUPING SETS, ROLLUP and CUBE | [Interview question 5](#answers-interview-questions), [Theory, part 8](#8-subtotals-grouping-sets-rollup-and-cube), [Practice, step 5](#5-pivot-and-subtotals-2-min) |

## Finish

1. Add a row for this iteration to the [progress table](../README.md#progress), with your two quiz scores and the date, for example:

```
| 043 | [Funnels and pivots](phase-04-analytics-sql/043-funnels-and-pivots.md) | Build | 6/10 | 9/10 | 2027-02-04 |
```

2. Add what you measured to the [scoreboard](../../docs/scoreboard.md), with your own numbers from step 2 of the practice (put the next free number in the first column):

```
| N | 043 · Funnels and pivots | The funnel per visitor-day over 2,254,178 made-up events: one pass with CASE WHEN, median of 5 runs | 2.8 s | one query per step: 2.5 s; one pass with FILTER: 2.8 s | `uv run python sql/043-funnels-and-pivots/time_funnel.py` |
```

3. Update the counts in the README (how many iterations you have finished, how ready you are for each interview, how far the next milestone is):

```bash
uv run python scripts/build_roadmap.py
```

4. Save a snapshot of your work in git (the project's history) and upload it:

```bash
git status
git add -A
git commit -m "Iteration 043: Funnels and pivots"
git push
```

## Answers

Open each part only after you have answered its questions.

### Answers: quiz before

**1. A.** Taught in 'Product metrics: active users, retention, churn', theory part 1: `event_time` has the type timestamptz, a moment stored in UTC, and Brasilia's clock is 3 hours behind UTC. `AT TIME ZONE 'America/Sao_Paulo'` reads the moment on the shop's clock before taking the date, so a visit at 22:00 in Sao Paulo (01:00 UTC) stays on its own day. Every funnel of this iteration builds its visitor-days this way.
*Why not the others:* B: `::date` works on a timestamptz; it takes the date on the session's clock, which is the trap. C: the indexes are on `event_time` itself; the conversion makes no query faster. D: the visitors live in all 27 states.

**2. C.** Taught in 'Product metrics: active users, retention, churn', theory part 1: every real order of April to July 2018 becomes the payment event of a made-up visit of its real buyer, at exactly the order's moment; everything before it, and every visitor whose id starts with `v`, is made up by `orbit.data.visits` with the seed 42. That is why this iteration's revenue (4,267,412.42 reais) comes from the real `order_payments`, while its device and channel splits describe made-up patterns.
*Why not the others:* A: Olist has no web logs; that was the reason for the generator. B: the page views are the made-up part. D: the payments carry real `order_id`s.

**3. B.** Taught in 'Product metrics: active users, retention, churn', theory part 2: a `GROUP BY` makes a group only from rows that exist, so a day without events has no row at all, not a row with 0. 16 May, 3 and 4 July 2018 are the outage days of our story. 'Time, dates and missing days' fills such holes; this iteration's monthly numbers simply have fewer days in May and July.
*Why not the others:* A: GROUP BY keeps every group it finds. C: groups are made by the value of the day, not by the counts. D: `count(DISTINCT ...)` counts; it does not remove groups.

**4. B.** Taught in 'Product metrics: active users, retention, churn', in the retention query of practice step 4: `FILTER (WHERE ...)` after an aggregate makes that aggregate look only at the rows of the group where the condition is true, while the other aggregates of the same `SELECT` still see all rows. This iteration builds whole funnels and pivots from it: it is PostgreSQL's spelling of conditional aggregation.
*Why not the others:* A: that would be `WHERE`, which removes rows for every aggregate. C: FILTER does not sort. D: it counts the rows where the condition is true.

**5. D.** Taught in 'Window functions: running totals', theory part on the share of total: a window without `PARTITION BY` and without `ORDER BY` is the whole result, so `sum(...) OVER ()` puts the grand total on every row, and the part and the whole sit side by side. The SP share was 38.28%. The same idea gives each step of a funnel its share of the first step.
*Why not the others:* A: sorting needs `ORDER BY`. B: an empty `OVER ()` is the widest window, not one row. C: restarting per state needs `PARTITION BY` state.

**6. C.** Taught in 'Duplicates and upserts', theory part 3: `ROW_NUMBER` numbers the rows of each order from the newest, and keeping number 1 keeps one whole row per order; it works in every database (PostgreSQL also has `DISTINCT ON`). A tracking bug that sends an event twice would inflate a funnel's events the same way, though a funnel by units is safer because `max(CASE ...)` counts a unit once.
*Why not the others:* A: `DISTINCT` removes only exact copies, and versions differ. B: that query cannot return the other columns, which are not in the GROUP BY. D: that keeps one row of the whole table.

**7. A.** Taught in 'Joins and their traps', the part on fan-out: when a key repeats on both sides, a join makes every pair, so one payment next to 12 page views becomes 12 rows. Count `DISTINCT visitor_id`, or reduce each side to one row per visitor (the grain you want) before joining. This iteration avoids the join altogether: one pass with a flag per step.
*Why not the others:* B: `count(*)` counts rows, NULL or not, once each. C: a LEFT JOIN repeats rows in the same way, and adds the unmatched ones. D: page views of one visitor are one person.

**8. A.** Taught in 'SELECT and the order of execution', theory part 8: in PostgreSQL a whole number divided by a whole number is cut to a whole number, and the division runs left to right, so `paid / all * 100` is 0 × 100. Putting the decimal `100.0` first makes every step decimal. This iteration writes every rate as `100.0 * top / bottom`.
*Why not the others:* B: still integer division, and it divides by 100 instead of multiplying. C: the division inside `round` is already 0. D: `paid * 100 / all` is cut to a whole percent before `* 1.0` (4 instead of 4.93), and the decimals are lost.

**9. C.** Taught in 'From a business goal to an ML task', theory part on metrics: an A/B test splits users at random into two groups that differ in one thing only, so a difference in the result comes from that thing. The share of baskets paid is the basket → payment part of this iteration's funnel.
*Why not the others:* A: months differ in many ways (in our data the conversion fell from 8.41% to 3.63% between April and July for reasons that have nothing to do with a page). B: choosing who sees it biases the groups. D: ten opinions are not a measurement of behavior.

**10. D.** Taught in 'From a business goal to an ML task': a guardrail metric is a number that must not get worse while another one is improved, like the guardrail along a mountain road. A checkout that pushes people to pay faster might raise cancellations or returns.
*Why not the others:* A: that is the metric being improved. B: page views are not harmed by a better checkout; it is not a safety limit. C: database speed has nothing to do with the customers' behavior.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress).

Now go back up and read the [theory](#theory).

### Answers: quiz after

**1. D.** Theory part 1: a funnel compares the same kind of thing at every step. One visitor makes many page views but rarely more than one payment, so events per step compare clicks with orders. Per visitor-day the conversion is 25,339 ÷ 513,580 = 4.93%.
*Why not the others:* A: a ratio of made-up and real events could be fine if the units were the same; the units are the problem. B: there is no such rule. C: the outage days are missing from all steps alike.

**2. C.** Theory part 2: a step conversion has the earlier step as its bottom. Of the 86,707 visitor-days with a basket, 43,709 also reached the checkout.
*Why not the others:* A: that would be 43,709 ÷ 513,580 = 8.5%. B: that is checkout → payment, 58.0%. D: the data has no event for emptying a basket.

**3. A.** Theory part 2: the counts cancel, (86,707 ÷ 513,580) × (43,709 ÷ 86,707) × (25,339 ÷ 43,709) = 25,339 ÷ 513,580. This is why small gains at each step multiply.
*Why not the others:* B: it holds for any funnel. C: independence is not needed; the cancelling is plain arithmetic. D: each step rate has a different bottom, the step before.

**4. C.** Theory part 7: the query keeps only payment rows (`WHERE event_type = 'payment'`) and groups by month; for each row the CASE gives 1 in its device's column. April: 4,284 + 2,170 + 485 = 6,939 payments.
*Why not the others:* A: that would need `count(DISTINCT visitor_id)` with a condition. B: the page views are filtered out by WHERE. D: a share would divide by the month's total.

**5. D.** Theory part 4: the unit ends at midnight on the shop's clock. A visit that starts at 23:50 and pays at 00:05 has its payment on the next day, where no page view comes before it, so the funnel in order does not count it.
*Why not the others:* A: the cards are not in the events. B: outage days have no events at all. C: FILTER keeps every row of its step.

**6. D.** Theory part 1: the unit decides the answer. 25,067 of 173,122 visitors paid at least once; 25,339 of 513,580 visitor-days ended in a payment. Say the unit with the number.
*Why not the others:* A: both queries are checked by the library and agree with the counts of events. B: every visitor counts once in `count(DISTINCT visitor_id)`. C: loyal visitors are in both.

**7. B.** Theory part 5: the split counts "a visitor-day from one channel", so one visitor-day with two visits from two channels is two units, and only the one with the payment converts. More units with the same payments give lower rates in every part.
*Why not the others:* A: outage days are missing everywhere, in the parts and in the whole. C: each visit has exactly one channel. D: rounding moves the second decimal, not the whole level.

**8. B.** Theory part 6: the conversion of the four months is all paying visitor-days ÷ all visitor-days = 4.93%, a weighted average of the monthly rates with April counting 16%, not 25%. The plain average answers "the typical month", a different question.
*Why not the others:* A: that is the trap; months of different size are not equally important for a total. C: one month is not four. D: the outages are not why April is high; April has few known visitors.

**9. A.** Theory part 8: CUBE of two columns is four grouping sets: (device, channel) with 15 rows, (device) with 3, (channel) with 5, and () with 1: 24.
*Why not the others:* B: CUBE adds subtotal rows, not empty ones. C: the sets are fixed. D: the device and channel columns have no NULLs in the data; the NULLs of the subtotal rows are labeled with `coalesce`.

**10. B.** Theory part 8: a grouping set is a separate `GROUP BY`, so the total row runs `count(DISTINCT visitor_id)` over all four months at once. A person who came in April and in May is in two month rows but is one person in the total.
*Why not the others:* A: every month is in the total. C: there is no condition on buyers. D: ROLLUP computes the aggregate again for each set; it neither averages nor adds the rows.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress) next to your quiz-before score.

Next: the [interview questions](#interview-questions).

### Answers: interview questions

Read these only after you have answered out loud. The words in **bold** are the proper technical terms: use them in a real interview. The plain explanation next to each one is for you, so you understand what you are saying.

#### 1. Build a conversion funnel from page view to payment in one query.

Say the definitions first: the **unit** (a user, a user-day, or a session), the steps, whether they must come **in order**, and the **conversion window** (the time allowed). Then:

```sql
WITH units AS (            -- one row per user and day, the first moment of each step
    SELECT visitor_id,
           (event_time AT TIME ZONE 'America/Sao_Paulo')::date     AS shop_day,
           min(event_time) FILTER (WHERE event_type = 'page_view')   AS viewed,
           min(event_time) FILTER (WHERE event_type = 'add_to_cart') AS carted,
           min(event_time) FILTER (WHERE event_type = 'checkout')    AS checked_out,
           min(event_time) FILTER (WHERE event_type = 'payment')     AS paid
    FROM events
    GROUP BY 1, 2
),
steps AS (                 -- how many units reached each step, in order
    SELECT count(viewed)                                                    AS page_view,
           count(*) FILTER (WHERE carted > viewed)                          AS add_to_cart,
           count(*) FILTER (WHERE checked_out > carted AND carted > viewed) AS checkout,
           count(*) FILTER (WHERE paid > checked_out AND checked_out > carted
                              AND carted > viewed)                          AS payment
    FROM units
)
SELECT *,
       round(100.0 * add_to_cart / nullif(page_view, 0), 1) AS view_to_cart_pct,
       round(100.0 * checkout / nullif(add_to_cart, 0), 1)  AS cart_to_checkout_pct,
       round(100.0 * payment / nullif(checkout, 0), 1)      AS checkout_to_pay_pct,
       round(100.0 * payment / nullif(page_view, 0), 2)     AS overall_pct
FROM steps;
```

- Portable version: `max(CASE WHEN event_type = 'payment' THEN 1 ELSE 0 END)` per unit and `sum` of the flags. Our shop: 513,580 → 86,707 → 43,709 → 25,339 (16.9%, 50.4%, 58.0%; overall 4.93%); in order 25,293, because 144 visits cross midnight.
- Overall = the product of the step rates; the biggest loss in people is the first step, the worst rate after it is the checkout (42% of checkouts are not paid).
- Variants: by segment (add `device` to both GROUP BYs, and say that the unit changes), per user over a period (14.48% for us), with a conversion window (`paid <= viewed + interval '1 hour'`), with sessions as the unit.
- Traps: counting events, integer division, `sum` instead of `max` per unit, time zones of "a day", tracking gaps (a payment without a checkout).

#### 2. Pivot a table: one row per month, one column per device. How do you do it in SQL?

- **Conditional aggregation**, one aggregate per new column: `sum(CASE WHEN device = 'mobile' THEN 1 ELSE 0 END) AS mobile`, and so on, with `GROUP BY month`. For a measure instead of a count: `sum(CASE WHEN device = 'mobile' THEN revenue ELSE 0 END)`. In PostgreSQL also `count(*) FILTER (WHERE device = 'mobile')`.
- SQL Server, Oracle, Snowflake, BigQuery and DuckDB have a `PIVOT` clause; PostgreSQL does not (only `crosstab` in the add-on `tablefunc`). `CASE WHEN` works everywhere.
- The columns must be listed in advance: a new value gets no column, and its rows silently vanish from the report unless a total column (`count(*)`) shows the gap. A dynamic pivot builds the SQL text from `SELECT DISTINCT device` first.
- Our shop: April 2018 had 4,284 payments on mobile, 2,170 on desktop, 485 on tablet, 6,939 in all.
- Unpivot (columns back to rows): `UNION ALL` of one `SELECT` per column, or the database's `UNPIVOT`.

#### 3. Compute the cancellation rate per day, leaving out banned users.

```sql
SELECT t.request_day,
       round(avg(CASE WHEN t.status LIKE 'cancelled%' THEN 1.0 ELSE 0 END), 2) AS cancellation_rate
FROM trips AS t
WHERE NOT EXISTS (SELECT 1 FROM users u WHERE u.user_id = t.client_id AND u.banned)
  AND NOT EXISTS (SELECT 1 FROM users u WHERE u.user_id = t.driver_id AND u.banned)
  AND t.request_day BETWEEN date '2013-10-01' AND date '2013-10-03'
GROUP BY t.request_day
ORDER BY t.request_day;
```

- The share is `avg` of a 1/0 flag, or `sum(flag) / count(*)` with a decimal; the exclusion is an anti-join (`NOT EXISTS`, or a join to the users table with `banned = false` on both roles).
- Ask: which statuses count as canceled (by the client, by the driver, `unavailable`?), excluded if *either* side is banned, and days with no trips (no row; a date spine adds them).
- On our shop (`06_cancellation_rate.sql`): with a made-up rule for banned sellers (at least 3 canceled orders and more than a quarter canceled), 7 August 2018 goes from 9 of 370 (2.43%) to 7 of 368 (1.90%).

#### 4. What is the difference between the ratio of sums and the average of ratios? When is each right?

- **Ratio of sums** = Σ tops ÷ Σ bottoms (Σ means "the sum of"): the rate of everything together. **Average of ratios** = the mean of the groups' rates: each group counts the same.
- The ratio of sums is a **weighted average** of the rates, weighted by the bottoms. They agree only when all groups are the same size.
- Our shop: monthly conversions 8.41%, 5.20%, 4.17%, 3.63%: average 5.35%, but 25,339 ÷ 513,580 = 4.93%. Small April counts 16% of the visitor-days, not 25%. Over 119 days the average is 5.43%, over visitors 6.43%.
- Use the ratio of sums for "what was our conversion" (and in every subtotal row). Use the average of ratios on purpose for "the typical group" (the typical day, the average school), and show the group sizes, because small groups make noisy rates.
- In SQL: `sum(top) / sum(bottom)`, never `avg(rate)` over already-computed rates. The extreme form is **Simpson's paradox**: every group can move one way while the total moves the other, because the mix of group sizes changed.

#### 5. What do GROUPING SETS, ROLLUP and CUBE do? How do you tell a subtotal row from a NULL in the data?

- **GROUPING SETS ((a), (b), ())**: several `GROUP BY`s in one query, stacked; `()` is the grand total. **ROLLUP (a, b)** = (a, b), (a), (): a hierarchy such as year → month → day, n + 1 sets. **CUBE (a, b)** = every combination, 2ⁿ sets.
- Our shop: `ROLLUP (month, device)` = 12 + 4 + 1 = 17 rows (grand total 25,442 payments, 4,267,412.42 reais); `CUBE (device, channel)` = 15 + 3 + 5 + 1 = 24 rows.
- In a subtotal row the ungrouped column is NULL. **`GROUPING(col)`** is 1 there, 0 otherwise; use it to label (`CASE WHEN GROUPING(device) = 1 THEN 'all devices' ...`) and to sort. `coalesce` is only safe when the column has no NULLs of its own.
- Subtotal rows stay right if rates are computed from the row's sums, and distinct counts are recomputed per set (our distinct visitors: 173,122 in all, not the 214,857 of the months added up). Both are things a spreadsheet's sum of rows gets wrong.
- Cheaper than `UNION ALL` of several queries: the database can compute the sets from one reading, and in data warehouses (databases built for big analytic questions) it feeds the "totals" rows of dashboards and **OLAP cubes** (precomputed summaries for slicing a measure by several dimensions).

---

<!-- nav:start -->
**Previous:** [042 · Product metrics: active users, retention, churn](042-product-metrics-active-users-retention-churn.md) · **Next:** [044 · Sessions, streaks and overlaps](044-sessions-streaks-and-overlaps.md) · [Phase 04: Questions in SQL](README.md) · [Roadmap](../../ROADMAP.md)

**Next milestone:** *A model learns with ten lines of math that you wrote yourself.* (Gradient descent by hand, in 11 iterations)
<!-- nav:end -->
