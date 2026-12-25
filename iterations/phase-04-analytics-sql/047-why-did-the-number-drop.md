# 047 · Why did the number drop?

`DE` · `Lab` · [Phase 04: Questions in SQL](README.md) · 30 minutes

**Goal:** investigate "yesterday's revenue is ten percent lower than usual" like a detective. First on the real shop: how often a day is ten percent below a usual day, and what happened in the worst real stretch of the data. Then on a made-up case with two hidden causes, one broken piece of data and one real change in the shop, which you must tell apart. Write the steps down as a script that anyone can run again on any day.

**You will learn:** what "lower than usual" should mean, and why a single day ten percent down is often ordinary noise; why you check the data before you believe it, and which checks to run (row counts, load times, duplicates, segments that vanished); how to split a change into the contribution of each state, category, seller or hour, so that the parts add up to the whole; how to tell a data problem from a real change; what the real drop of May 2018 looks like and what the data can and cannot say about its cause; and when a correlated subquery is the right tool and when a window function is, measured on this server.

**Words you need first:**

- **SQL and a query:** SQL is the language of databases; a query is a question written in it, `SELECT columns FROM table WHERE condition` ('SELECT and the order of execution').
- **GROUP BY and aggregate functions:** `GROUP BY` puts the rows with the same value into one group; `sum`, `count` and `avg` (the average) turn each group into one value. `FILTER (WHERE ...)` after an aggregate makes it use only the rows that pass the test.
- **CTE and correlated subquery:** a CTE is a named step of a query, `WITH name AS (...)`, which the main query reads like a table; a **correlated subquery** is a query in brackets that uses a column of the outer query's current row, so it runs once for every row ('CTEs, subqueries and views').
- **Window function:** a calculation over other rows of the answer that keeps every row, written `function(...) OVER (...)`; `PARTITION BY` splits the rows into groups, `ORDER BY` sorts each group, and the **frame** says which rows around the current one it uses, counted in rows (`ROWS`) or in values such as days (`RANGE`) ('Window functions: running totals').
- **Same day last week:** comparing a day with the same weekday of an earlier week, so that the weekly pattern (quiet Saturdays, busy Mondays) is on both sides of the comparison ('Window functions: comparing rows in time').
- **Revenue:** on this page, the sum of the item prices (`order_items.price`) of the orders placed that day, in reais (the money of Brazil), without delivery costs.
- **psql:** PostgreSQL's own tool for typing SQL, which runs inside the database's container.

> **From Maya, head of data:** Noor forwarded me this morning's report: yesterday's revenue was ten percent below a normal Tuesday, and she wants to know why before her ten o'clock call. The last time we panicked over a drop like this, it was a load that came in late and nothing had happened in the shop at all. Find out whether something really changed, whether our data is wrong, or whether it is ordinary noise, and write the steps down so that anyone on the team can repeat them next time.

## How to use this page

Everything for this iteration is on this one page. Work from top to bottom, and do not look at the answers before you have answered.

| Step | What you do | Time |
|---|---|---|
| [Quiz before](#quiz-before) | Answer 10 questions about earlier iterations, then check them | 5 min |
| [Theory](#theory) | Read the ideas behind this iteration | 5 min |
| [Practice](#practice) | Measure how normal a drop is, build the made-up case, investigate it, investigate the real drop of May 2018, time a correlated subquery against a window function | 10 min |
| [Quiz after](#quiz-after) | Answer 10 questions about what you did, then check them | 5 min |
| [Interview questions](#interview-questions) | Answer two out loud, then compare with the model answers | 5 min |
| [Finish](#finish) | Write down your scores and what you measured, and save your work | 2 min |
| [Answers](#answers) | All the answers, at the end of the page | |

## Quiz before

All 10 questions come back to what earlier iterations taught. Most are about the SQL this investigation uses: growth and complete months, shares of a total, ranking, duplicates, correlated subqueries, NULL and transactions. Two come from further back: leakage in machine learning, and the circuit breaker of the model client. Each one is marked *review* with the iteration it comes from. Write your answer on the **Your answer** line under each question, or run `uv run python scripts/quiz.py 047` to answer by clicking. Answer all 10 first, and only then check them in [Answers: quiz before](#answers-quiz-before) at the end of this page.

A few words used below: a **table** holds data in rows (records) and columns (kinds of values); a **query** is a question written in SQL, the language of databases; **NULL** is the database's mark for "no value here".

**1.** *(review: 'Window functions: comparing rows in time')* Monthly growth was +15.0% in July 2017 and +15.2% in August 2017. How do you describe the change between the two?

- A. Growth rose by 0.2 percentage points (the plain difference of two percents)
- B. Growth rose by 0.2 percent
- C. Growth rose by 1.3 percent, because 15.2 ÷ 15.0 = 1.013
- D. Growth stayed the same: the difference is too small to count

**Your answer:**

**2.** *(review: 'Window functions: comparing rows in time')* The last month of the data shows revenue 95% lower than the month before. What should you check before you tell anyone?

- A. Whether the month has more Saturdays than the one before
- B. Whether LEAD was used instead of LAG
- C. Whether the prices of that month were in another currency
- D. Whether the month is complete: whether every one of its days is in the data, or the data was taken while the month was still filling up

**Your answer:**

**3.** *(review: 'Window functions: running totals')* A query shows each state's revenue and `revenue / sum(revenue) OVER ()` next to it. What does the empty `OVER ()` make the second column?

- A. The revenue of the state divided by itself, always 1
- B. Each state's share of the total of all rows of the answer: with nothing inside the brackets, the window is the whole result
- C. The running total of the states, in alphabetical order
- D. An error, because OVER needs PARTITION BY

**Your answer:**

**4.** *(review: 'Window functions: ranking')* Four sellers of one city earned 900, 800, 800 and 700. Which places does `RANK() OVER (ORDER BY revenue DESC)` give them?

- A. 1, 2, 3, 4
- B. 1, 2, 2, 3
- C. 1, 2, 2, 4
- D. 1, 1, 2, 3

**Your answer:**

**5.** *(review: 'Duplicates and upserts')* A message system that feeds a table promises **at-least-once delivery**. What does that mean for the table?

- A. Every message arrives exactly once, so the table needs no checks
- B. No message is lost, but a message may arrive twice, so the table must expect duplicates and remove or reject them
- C. Some messages may be lost, but none arrives twice
- D. Messages arrive at least once a day, in one batch

**Your answer:**

**6.** *(review: 'CTEs, subqueries and views')* Two **correlated subqueries** (queries in brackets that use the outer row, so they run once per outer row): "sellers with at least 100 items" took about 20 seconds, while "items that cost more than the average item of their own order" took 0.39 seconds. What made the second one fast?

- A. It returned fewer rows
- B. PostgreSQL ran it only once, because it did not really use the outer row
- C. It was written as a CTE
- D. Each of its runs found the few items of one order through the primary key's index, instead of reading all 112,650 items

**Your answer:**

**7.** *(review: 'NULL: the value that is not there')* A query computes `coalesce(sum(price) FILTER (WHERE day = '2018-04-03'), 0)` for each state. (`FILTER (WHERE ...)` makes `sum` add only the rows that pass the test.) Why the `coalesce(..., 0)`?

- A. A state with no sale that day has no row that passes the filter, and `sum` over no rows is NULL, not 0; `coalesce` turns that NULL into 0
- B. `sum` adds NULL prices as 0 unless coalesce is there
- C. It rounds the sum to whole reais
- D. FILTER cannot be used without coalesce

**Your answer:**

**8.** *(review: 'Transactions and isolation')* `psql -1` runs a whole file as one **transaction** (a group of changes made all together or not at all). The file creates a schema, copies a table into it, and then fails on its fifth command. What is left in the database?

- A. The schema and the copied table, but nothing after the error
- B. The schema only
- C. Everything, because psql goes on after an error
- D. Nothing from the file: the transaction is undone as a whole (atomicity, all or nothing)

**Your answer:**

**9.** *(review: 'Look before you model')* What is **leakage** in machine learning?

- A. Information that the model could not have in real use slipping into its training, so that its score looks better than it will really be
- B. Memory that a training program does not give back
- C. Training rows that are lost between the database and Python
- D. A model that forgets what it learned when it is trained again

**Your answer:**

**10.** *(review: 'A client that survives errors')* What does a **circuit breaker** in a client do?

- A. It cuts a long answer into short pieces
- B. It restarts the server when it fails
- C. It stops calling a failing server for a while, so that the server can recover and the client fails fast instead of waiting
- D. It sends each request to two servers at once

**Your answer:**

**Done?** Check yourself in [Answers: quiz before](#answers-quiz-before), then come back and read the theory.

## Theory

How to decide whether a drop is worth investigating, how to check the data first, how to split a change into parts that add up, how to tell a broken number from a real change, what the real data shows, and which SQL tool computes "the usual day". Every new word is explained the first time it appears.

### 1. First question: is the drop unusual at all?

"Ten percent lower than usual" needs a "usual". A good usual day for daily revenue is **the same weekday in the four weeks before**: for Tuesday 3 April 2018, the Tuesdays 27, 20, 13 and 6 March. The same weekday puts the weekly pattern on both sides, as 'Window functions: comparing rows in time' showed; four weeks instead of one make it steadier.

There are two ways to turn the four days into one number:

- the **average**: add them and divide by 4;
- the **median**: the middle value after sorting; with four values, the average of the middle two.

The four Tuesdays brought 34,732.56, 35,749.47, 36,074.24 and 39,173.99 reais. The average is (34,732.56 + 35,749.47 + 36,074.24 + 39,173.99) ÷ 4 = 145,730.26 ÷ 4 = **36,432.57**. The median is (35,749.47 + 36,074.24) ÷ 2 = **35,911.86** (the script prints 35,911.85, rounded down from 35,911.855). The median is less moved by one odd week: a Black Friday or a holiday among the four would pull the average up or down, but hardly the median.

Now the surprise. We compared every day of the shop from March 2017 to July 2018 (518 days) with the median of its four earlier same weekdays. **143 of the 518 days, 27.6%, were at least 10% below it.** 99 days were at least 20% below, 57 at least 30%, 27 at least 40%. So in this shop, "ten percent below usual" happens about **one day in four**. It is like weighing yourself every morning: the scale moves by a kilo from one day to the next without any real change.

So the first answer to "revenue fell 10%" is often "that is inside the normal range". What makes a drop worth digging into:

- **size outside the normal range:** in our shop, only one day in ten was more than 31.4% below its usual day;
- **a run of bad days**, not one;
- **something inside the total that cannot be noise**, such as a whole state at exactly zero. Part 3 shows why this last point matters even when the total looks ordinary.

The worst days of the real data are mostly the calendar: Christmas Eve 2017 (−78.7%), New Year's Day 2018 (−78.0%), Christmas Day (−74.5%). And one long stretch stands out: **every day from Monday 21 May to Thursday 31 May 2018** was 31.2% to 59.0% below its usual day; on Friday 1 June the drop was only 7.0%. Part 5 investigates it.

### 2. Check the data first

A number on a report can drop for two very different reasons:

- a **real change**: fewer sales really happened. A seller stopped selling, the payment page broke, a strike blocked the roads.
- a **data problem**: the sales happened, but the number does not show them. A batch (a group of rows that a loading job writes in one go) arrived late, a file was loaded twice or not at all, a query changed its definition.

A thermometer that shows 35 °C is either a cold patient or a broken thermometer. You check the thermometer first, because it is quick and because treating a broken thermometer is embarrassing. The same here: check the data before you call the seller team. The checks, all quick SQL:

1. **Row counts.** How many rows does the day have, against a usual day? Fewer rows than orders that should exist hints at missing data; the same number of rows with less money hints at a real change in what people bought.
2. **Load times (freshness).** When did each batch of the day arrive, and did it arrive before the report ran? A report run at 06:00 cannot count rows that arrive at 09:12. **Freshness** means how up to date the data is.
3. **Duplicates.** Are some rows there twice ('Duplicates and upserts')? Duplicates in the four usual days make the usual day too high, so that a normal day looks like a drop.
4. **Segments that vanished.** A **segment** is one value of a column you split by: one state, one seller. A segment that sold on each of the four usual days and is at **exactly zero** today is rare in real life. It is either a data problem (its batch is missing) or a hard real change (the seller left). Either way it is a lead.
5. **Definitions.** Did the report's query, a filter, or a time zone change? Two reports that count "yesterday" from different midnights do not agree.

Data problems tend to have **sharp edges**: an exact zero, a whole state, a clean cut at one moment, and they **fix themselves** when the late data arrives. Real changes tend to look like behaviour: partial, spread over many rows, and confirmed by another system.

### 3. Split the change: segment, compare, contribute

**Root cause analysis** means finding the first cause of a problem, not only its symptom. For a metric, it is done by **segmentation**: splitting the total by one **dimension** (a column such as the state, the category, the seller, the hour), comparing every segment with its own usual value, and seeing which segments carry the change. Then you **drill down**: you take the segment that carries it and split it again by another dimension, like opening a folder inside a folder.

The tool for "which segments carry it" is the **contribution** of each segment, in percentage points:

  contribution (points) = (segment today − segment usual) ÷ total usual × 100

read "the segment's change, divided by the usual total, times one hundred". Example from our case: the state Rio Grande do Sul (RS) usually brings 2,191.69 reais on a Tuesday, and today 0.00. The usual Tuesday of the whole shop is 36,432.57. RS contributes (0 − 2,191.69) ÷ 36,432.57 × 100 = **−6.02 points**.

Why points? Because they **add up**: the changes of all segments add up to the change of the total, so their points add up to the total change in percent. In our case the states give −6.02, −4.70, −1.95, −1.57, −1.34 and +5.58 for the 21 others: together −9.99% (−10.00 after rounding each part), the drop of the report. A plain percent per segment does not add up: RS fell 100% and SP fell 12%, but RS is much smaller.

Here is the reason this step uses the **average** of the four weeks and not the median: averages split, medians do not. The usual day of the whole shop is exactly the sum of the usual days of the states when each one is an average. Medians of the states do not add up to the median of the shop, so the points would not add up to the total.

The SQL is short. `picked` keeps only the day and the four same weekdays before it; `per_segment` sums each segment today and on the usual day; the last step computes the change and the points, with `sum(usual) OVER ()`, the total of all segments ('Window functions: running totals'):

```sql
WITH picked AS (
    SELECT customer_state AS segment, purchased_at::date AS day, price
    FROM drop_lab.sales
    WHERE purchased_at::date IN ('2018-04-03', '2018-03-27', '2018-03-20', '2018-03-13', '2018-03-06')
),
per_segment AS (
    SELECT segment,
           coalesce(sum(price) FILTER (WHERE day = '2018-04-03'), 0) AS today,
           coalesce(sum(price) FILTER (WHERE day <> '2018-04-03'), 0) / 4 AS usual
    FROM picked
    GROUP BY segment
)
SELECT segment, today, usual, today - usual AS change,
       100 * (today - usual) / sum(usual) OVER () AS points
FROM per_segment
ORDER BY change;
```

**Segments are noisy too.** On the real 3 April 2018, an ordinary day whose total was only 0.5% below usual, the category health and beauty was −4.52 points, the state São Paulo (SP) −2.93 points and the hours from 20:00 to 24:00 −7.47 points. Single segments swing by several points every day. So a big contribution is a **lead, not a verdict**. What turns a lead into an answer is something noise cannot do: an exact zero where there is always a sale, a mechanism you can point at (a late batch, a paused shop), a second source that says the same.

### 4. The made-up case: a data problem and a real change

The real 3 April 2018 was an ordinary Tuesday. For this lab, a script copies the sales of 6 March to 3 April 2018 into a separate schema, `drop_lab` (a **schema** is a named folder of tables inside one database; the shop's own tables are never touched), and **plants** two causes, made up on purpose:

| | What | Real or planted |
|---|---|---|
| The sales | Every Olist order of 6 March to 3 April 2018, with its time, state, category, seller and price | real |
| Load times | Each state's batch arrives the next night between 01:00 and 01:40 | planted: the Olist data has no load times |
| Cause 1, a data problem | The batch of RS for 3 April arrives at 09:12, after the 06:00 report | planted |
| Cause 2, a real change | The seller with the most revenue in the slice (`4869f7a5...`, who sells mostly watches) pauses all listings at 22:47 on 2 April; his four items of 3 April (642.00 reais) never happen | planted |
| A log of the sellers' admin pages | The pause, next to two harmless events | planted |

The investigation, step by step, with the numbers our run printed:

1. **Is it unusual?** The 06:00 report saw 32,792.31: **−10.0%** against the average, −8.7% against the median, and below all four usual Tuesdays. On its own, still inside the normal range of part 1.
2. **Check the data.** 265 item rows against 303 on a usual Tuesday. No duplicates. The batch of RS arrived at **09:12**, after the report. RS sold on all four usual Tuesdays and has **nothing** in the report. Three sellers also sold on all four Tuesdays and have nothing today.
3. **Fix what is broken, then look again.** Run as of now, with the late batch: 35,604.51, **−2.3%**. RS really sold 2,812.20 that day, 620.51 more than its usual: the "drop" in RS was entirely the data.
4. **Split what is left.** By seller, `4869f7a5...` is first: 0.00 against a usual 1,181.62, −3.24 points. His rows did not arrive late; they did not arrive at all, while every batch of the day is complete. The sellers' admin log says: **listings paused at 22:47 on 2 April**. A real change, confirmed by a second source. The other two "vanished" sellers (usual 455.75 and 231.80) also sold nothing on the real 3 April: ordinary days off.
5. **What is left is noise.** The other segments move up and down as on any day.

The answer for Maya and Noor, in reais: of the 06:00 drop of 3,640.26 (−9.99%), **2,812.20 (−7.72 points) was a data problem**, gone by 09:12; **642.00 (−1.76 points) was a real change**, the paused seller; **186.06 (−0.51 points) was the ordinary noise** of the real day. The real change matters more than its size today: the seller usually brings about 1,181.62 per Tuesday, 3.2% of a usual Tuesday, and that is lost every day he stays paused (a little less if his buyers buy from other sellers).

Notice why points alone would have misled us: RS was −6.02 points in the report, but the true missing amount was 2,812.20 (−7.72 points), because RS had a good day that nobody could see yet.

### 5. The real drop: 21 to 31 May 2018

Now the real data, with the same method, on the worst day of that stretch, Wednesday 23 May 2018: 17,501.05 reais against a usual Wednesday of 44,856.40, **−61.0%** (−58.6% against the median). 132 orders against 284 to 357 on the four Wednesdays before.

- **The data:** no duplicates (the shop's tables have primary keys). The public Olist data has no load times, so freshness **cannot be checked**: say so instead of pretending. All 132 orders of the day reached the status `delivered`: they are real orders, not phantoms.
- **By hour:** every block of four hours fell, by 31% to 94% of its own usual (from −1.83 to −16.91 points). A few hours down would point at an outage (the site or the payments down for a while); every hour down does not.
- **By state:** 24 of 25 states fell. São Paulo (SP) fell least, −47%; Rio de Janeiro −78%, Paraná −85%, Rio Grande do Sul −93%, and several smaller states −100%.
- **By category:** 17 of the 19 categories that usually sell at least 500 reais on a Wednesday fell.
- **By seller:** 101 sellers sold, against 184 to 236 on the four Wednesdays before. The five sellers that lost most explain only 10.91 of the 60.98 points; the other 531 explain the rest.

The drop is **everywhere**, in every hour and almost every place. That rules out one seller, one category, one state or a few broken hours. It points at a cause that touched the whole shop: either the whole data pipeline, or something outside. And here the data stops: **the data says where and when, not why.** The why comes from outside the data: from 21 May to about 1 June 2018, Brazil's truck drivers were on strike, blocking roads and causing fuel shortages across the country ([Wikipedia](https://en.wikipedia.org/wiki/2018_Brazil_truck_drivers%27_strike)). The strike fits the timing (the drop starts on 21 May and fades on 1 June) and the pattern: about 60% of the shop's sellers (59.7%) are in the state of São Paulo, and buyers in SP, close to them, fell least. The delivery promise moved too: the orders of 23 May were promised in 24.2 days on average, against 21.6 days on the four Wednesdays before. Still, the data alone cannot prove the strike was the cause. An honest report says "this fits, and nothing in the data contradicts it".

### 6. The usual day in SQL: correlated subquery or window function?

To find the usual day for every day, there are two ways.

A **correlated subquery** looks the four days up for each row:

```sql
SELECT d.day,
       (SELECT avg(p.revenue)
        FROM daily AS p
        WHERE p.day IN (d.day - 7, d.day - 14, d.day - 21, d.day - 28)) AS usual
FROM daily AS d;
```

A **window function** walks through the days of each weekday once, with a frame counted in days:

```sql
SELECT day,
       avg(revenue) OVER (PARTITION BY extract(isodow FROM day) ORDER BY day
                          RANGE BETWEEN interval '28 days' PRECEDING
                                    AND interval '7 days' PRECEDING) AS usual
FROM daily;
```

Read the frame as "the rows of the same weekday whose day lies from 28 to 7 days before this one". (`extract(isodow FROM day)` is the weekday as a number, Monday 1 to Sunday 7.) Both gave the same answer on all 616 days. A frame in rows instead, `ROWS BETWEEN 4 PRECEDING AND 1 PRECEDING`, gave a different usual day on **31 days**: where a weekday had no sale, four rows back reach further than four weeks, the trap of 'Window functions: running totals'.

What we measured on this server (medians of 7 runs; three runs of the script):

| The usual day for | Window function | Correlated subquery |
|---|---|---|
| 616 days | 2.1 ms | 133.4 ms |
| 69,413 seller-days, no index | 211.7 ms | did not finish in 30 s |
| 69,413 seller-days, index on (seller_id, day) | 211.7 ms | 700.2 ms |

'Window functions: ranking' and 'Window functions: running totals' already showed why the window wins on speed: it sorts once and walks once, while a correlated subquery does its work once per row. Without an index, each of the 69,413 inner queries reads the whole table, about 69,413 × 69,413 ≈ 4.8 billion row checks. With an **index** on `(seller_id, day)` (a sorted list that finds rows without reading the table), each inner query jumps to its four rows, and the correlated subquery becomes usable.

But the correlated subquery can do things a window cannot:

- **A median.** PostgreSQL refuses `percentile_cont(0.5) WITHIN GROUP (ORDER BY revenue) OVER (...)` with `OVER is not supported for ordered-set aggregate percentile_cont`: its documentation says only "ordinary" aggregates can be window functions. (`percentile_cont(0.5) WITHIN GROUP (ORDER BY x)` is PostgreSQL's median; percentiles are the subject of 'Messy data in SQL'.) As a correlated subquery, the median of the four days took 131.7 ms for 616 days.
- **Any lookup condition**, such as "the days 7, 14, 21 and 28 days earlier", "the last order before this one that was paid by card", or "does any row exist" (`EXISTS`).

The rule: use a **window function** when the calculation is an ordinary aggregate or a ranking over neighbouring rows; use a **correlated subquery** when the window cannot express it, and give its inner query an **index** on the columns it matches.

### 7. The method, as a checklist

Every investigation of a drop follows the same steps. `drill.py` in the practice runs steps 2 to 4 on any day:

1. **Pin the question:** which number exactly (revenue of items, of payments?), which day, compared with what.
2. **Is it unusual?** Against the same weekday of the weeks before; against the normal range of such changes.
3. **Check the data:** rows, load times, duplicates, vanished segments, definitions.
4. **Segment and contribute:** one dimension at a time; then drill into the segment that carries the change.
5. **Confirm with a second source:** the seller log, the payment provider, the support tickets, the news.
6. **Report in three parts:** how much is a data problem, how much a real change, how much noise, and what happens next (fix the load, watch the seller, add a check that fires before the report runs).

A later phase plays a game of "find what is wrong with the numbers" on a pipeline; this page is the SQL analyst's version of the same skill.

### Key terms

| Term | Meaning |
|---|---|
| **Root cause analysis** | Finding the first cause of a problem, not only its symptom; for a metric, by splitting it until the change has a place and a reason |
| **Segmentation** | Splitting a total by one dimension, such as the state, and looking at each part |
| **Segment** | One value of a dimension: the state RS, one seller, the hours from 20:00 to 24:00 |
| **Dimension** | A column to split a metric by: state, category, seller, hour |
| **Drill-down** | Splitting the segment that carries a change again by another dimension, step by step |
| **Usual day** | The value of the same weekday in the weeks before, as an average or a median; here four weeks |
| **Baseline (of a metric)** | The value a metric is compared with to decide whether it changed; the usual day is one |
| **Contribution (points)** | (segment today − segment usual) ÷ total usual × 100; the points of all segments add up to the total change in percent |
| **Data problem** | A change of a number without a change in the world: late, missing or doubled rows, or a changed definition |
| **Real change** | A change in what really happened, such as fewer sales |
| **Data problem or real change** | The first question of every investigation of a drop: check the data before believing the number |
| **Freshness** | How up to date data is: whether every batch had arrived when the report ran |
| **Batch** | A group of rows that a loading job writes in one go, such as the sales of one state for one day |
| **Noise** | The ordinary up and down of a number with no cause worth finding; here one day in four is 10% below usual |
| **Correlated subquery** | A subquery that uses a column of the outer row, so it runs once per row; needs an index on what it matches |
| **Ordered-set aggregate** | An aggregate written with WITHIN GROUP (ORDER BY ...), such as percentile_cont; PostgreSQL does not allow it as a window function |
| **Schema** | A named folder of tables inside one database, such as drop_lab; the shop's tables are in public |

### Common mistakes

- Treating a single day 10% down as news without checking the normal range: in this shop it happens one day in four.
- Comparing a Tuesday with the Monday before it instead of the same weekday of earlier weeks.
- Believing the number before checking the data: row counts, load times, duplicates, vanished segments.
- Taking the biggest contribution as the cause. Single segments swing several points on an ordinary day; look for what noise cannot do.
- Using medians in a contribution table: they do not add up to the total.
- Calling the seller team about a state whose batch arrived after the report.
- Stopping at the first cause found: here a data problem hid a smaller real change.
- Saying "the strike caused it" as if the data proved it. The data says where and when; the why needs a second source.
- Writing a correlated subquery over a big table without an index on the columns it matches.
- Using a frame in `ROWS` for "the same weekday of the four weeks before" when some days have no row.

### Read more

- PostgreSQL docs, [*Window Functions*](https://www.postgresql.org/docs/current/functions-window.html): which aggregates may be window functions ("ordinary" ones, not ordered-set ones), and [*Window Function Calls*](https://www.postgresql.org/docs/current/sql-expressions.html#SYNTAX-WINDOW-FUNCTIONS): frames in `ROWS`, `RANGE` and `GROUPS`, with offsets such as `interval '28 days' PRECEDING`.
- PostgreSQL docs, [*Aggregate Functions*](https://www.postgresql.org/docs/current/functions-aggregate.html): `percentile_cont` and the other ordered-set aggregates.
- Wikipedia, [*2018 Brazil truck drivers' strike*](https://en.wikipedia.org/wiki/2018_Brazil_truck_drivers%27_strike): the dates and effects of the strike behind the real drop.
- The paper of this phase: Viktor Leis and others, [*Efficient Processing of Window Functions in Analytical SQL Queries*](https://www.vldb.org/pvldb/vol8/p1058-leis.pdf) (2015). Why a window over a frame is fast: the database sorts once and reuses partial results as the frame moves.

## Practice

Everything runs in one **terminal** (the text window where you type commands), in the project folder: `cd ~/orbit`, with the database running (`docker compose -f infra/docker-compose.yml ps` says `healthy`). No graphics card is needed.

The files of this lab are in [`labs/047-why-did-the-number-drop/`](../../labs/047-why-did-the-number-drop/). Every file starts with a comment that says how to run it and what it does. The SQL files run through **psql** (PostgreSQL's tool for SQL) inside the container: `docker exec -i orbit-postgres psql -U orbit -d orbit < FILE` runs a command inside the container `orbit-postgres` and passes it the file, as user `orbit` on the database `orbit`.

**What stays in the database after this practice:** the schema `drop_lab` (a folder of three tables: `sales`, `load_log`, `seller_events`) from step 2. The shop's own tables are not changed. To remove it:

```bash
docker exec -i orbit-postgres psql -U orbit -d orbit -c "DROP SCHEMA drop_lab CASCADE"
```

### 1. How normal is a 10% drop? (2 min)

[`1_how_normal_is_a_drop.sql`](../../labs/047-why-did-the-number-drop/1_how_normal_is_a_drop.sql) compares every day from March 2017 to July 2018 with the **median** (the middle value) of the same weekday in the four weeks before, using a **correlated subquery** (a query in brackets that runs once per day), counts how often a day falls 10%, 20%, 30% and 40% below it, lists the 12 worst days, and shows May 2018 day by day. It only reads:

```bash
docker exec -i orbit-postgres psql -U orbit -d orbit < labs/047-why-did-the-number-drop/1_how_normal_is_a_drop.sql
```

Ours:

```
 days | at_least_10_below | pct_of_days | at_least_20_below | at_least_30_below | at_least_40_below | at_least_10_above | worst_tenth_starts_at_pct
------+-------------------+-------------+-------------------+-------------------+-------------------+-------------------+---------------------------
  518 |               143 |        27.6 |                99 |                57 |                27 |               231 |                     -31.4
```

One day in four is 10% below usual. In the list of the worst days, find Christmas and New Year (the calendar) and the days of late May 2018. In the last table, every day from 21 to 31 May is between −31.2% and −59.0%, and 1 June only −7.0%.

### 2. Build the made-up case (1 min)

[`make_case.sql`](../../labs/047-why-did-the-number-drop/make_case.sql) creates the schema `drop_lab`, copies the real sales of 6 March to 3 April 2018 into `drop_lab.sales` with made-up load times, and plants the two causes of theory part 4: the late **batch** (the group of rows a loading job writes in one go) of the state RS, and the paused seller. Its header lists what is real and what is planted. `-v ON_ERROR_STOP=1` stops at the first error; `-1` runs the file as one transaction, all or nothing:

```bash
docker exec -i orbit-postgres psql -U orbit -d orbit -v ON_ERROR_STOP=1 -1 \
    < labs/047-why-did-the-number-drop/make_case.sql
```

It ends with `7641` item rows, `6669` orders, `10` rows that arrived after the report, and `0` rows of the paused seller on 3 April.

### 3. What the 06:00 report saw (2 min)

[`drill.py`](../../labs/047-why-did-the-number-drop/drill.py) is the method of theory part 7 as a script: is the day unusual, check the data, then the **contribution** of every segment (one state, one seller...) by state, category, seller and hours of the day: how many percentage points of the total change it explains, (segment today − segment usual) ÷ total usual × 100. Every query in it has a comment. `--as-of` counts only the rows that had arrived by that time, as the report did:

```bash
uv run python labs/047-why-did-the-number-drop/drill.py --source case --as-of "2018-04-04 06:00"
```

The start of ours:

```
=== 1. Is it unusual? ===
  2018-04-03    32,792.31   232 orders  <- the day
  ...
  usual (average of 4): 36,432.57, change -10.0%
  median of 4: 35,911.85, change -8.7%; the usual days ranged from 34,732.56 to 39,173.99

=== 2. Check the data first ===
  item rows: 265 today, 303.0 on a usual day
  duplicate rows today: 0
  latest batches of the day (the report ran at 2018-04-04 06:00):
    RS: 10 rows, last loaded 2018-04-04 09:12  <- 10 rows arrived after the report
  ...
  customer states that sold on all 4 usual days and not today: RS (usual 2,191.69)
  sellers that sold on all 4 usual days and not today: 4869f7a5dfa277a7dca6462dcf3b52b2 (usual 1,181.62), ...

--- by customer state (26 segments) ---
  segment                                  today       usual      change    pct  points
  RS                                        0.00    2,191.69   -2,191.69  -100%   -6.02
  SP                                   12,951.00   14,661.74   -1,710.74   -12%   -4.70
```

Look at what the checks found before any splitting: RS at zero, and its batch late. Then read the tables: in each one, the lines add up to −9.99 points. Notice the noise: health and beauty −4.52 points, the hours 20 to 24 −10.20 points, and nothing there that noise cannot do.

### 4. After the late batch, and the second source (2 min)

Run the same script without `--as-of`, so that it counts every row loaded so far, then look into the load log and the sellers' admin log, two other tables:

```bash
uv run python labs/047-why-did-the-number-drop/drill.py --source case
docker exec -i orbit-postgres psql -U orbit -d orbit -c \
    "SELECT * FROM drop_lab.load_log WHERE sales_day = '2018-04-03' ORDER BY loaded_at DESC LIMIT 3"
docker exec -i orbit-postgres psql -U orbit -d orbit -c \
    "SELECT * FROM drop_lab.seller_events ORDER BY happened_at"
```

The total is now 35,604.51, **−2.3%**, and RS has vanished from the losers. The seller `4869f7a5...` is still at 0.00, −3.24 points, and the admin log shows `listings_paused` at 22:47 on 2 April. Then the control: the same script on the **real** shop for the same day, without anything planted:

```bash
uv run python labs/047-why-did-the-number-drop/drill.py --source shop --day 2018-04-03
```

−0.5% in total, RS and the seller are ordinary, but SP is −2.93 points, health and beauty −4.52 and the hours 20 to 24 −7.47: the size of everyday noise.

### 5. The real drop of May 2018 (2 min)

The same method on a real bad day, Wednesday 23 May 2018:

```bash
uv run python labs/047-why-did-the-number-drop/drill.py --source shop --day 2018-05-23
```

What to look at: −61.0% against a usual Wednesday; the load check says it cannot be done on the public data; every block of hours is down, by 31% to 94% of its own usual; SP −47%, RJ −78%, PR −85%, RS −93%; "(the other 531)" sellers carry −50.07 points, so no single seller explains it. The question library entry of step 6 prints the states one by one.

### 6. Correlated subquery against window function, and the library (1 min)

[`time_baseline.py`](../../labs/047-why-did-the-number-drop/time_baseline.py) computes the usual day for every day and for every seller and day, with a correlated subquery and with a window function, checks that both agree, and times them. It takes about 40 seconds, because one query is stopped after 30 seconds on purpose. Start it, and read theory part 6 while it runs:

```bash
uv run python labs/047-why-did-the-number-drop/time_baseline.py --runs 7
uv run python -m orbit.data.question_library
```

Ours:

```
The usual day for each of 616 days (average of the same weekday):
  correlated subquery         128.7 ms
  window function (RANGE)       2.1 ms
  same answer: True (602 days have a usual day)
  a window in ROWS instead of days gives a different usual on 31 days
  median of the four, correlated subquery     131.6 ms
  median as a window function: ERROR: OVER is not supported for ordered-set aggregate percentile_cont

The usual day per seller and day (69,413 rows):
  window function (RANGE)                 211.7 ms
  correlated subquery, no index        stopped after 30 s
  correlated subquery, with an index      780.8 ms
  same answer: True
```

We ran it three times: the window 2.0 to 2.1 ms over the days and 205 to 224 ms over the seller-days; the correlated subquery 129 to 146 ms over the days, and 690 to 781 ms over the seller-days with the index; without the index it never finished in 30 seconds. Yours will differ a little: other programs use the same server. All results are collected in [`results.md`](../../labs/047-why-did-the-number-drop/results.md).

The second command checks the **question library** of this phase (every question about the shop in plain English, with its checked SQL and the number of rows of its answer). This iteration adds three entries in [`sql/047-why-did-the-number-drop/library.sql`](../../sql/047-why-did-the-number-drop/library.sql), all on the shop's own tables: each day against the median of its usual day (616 rows), the days at least 10% below it (143 rows), and the contribution of every state on 23 May 2018 (25 rows).

### What you built

- A measure of everyday noise in the shop's revenue: [`1_how_normal_is_a_drop.sql`](../../labs/047-why-did-the-number-drop/1_how_normal_is_a_drop.sql)
- A made-up case with a data problem and a real change, built from real sales without touching the shop's tables: [`make_case.sql`](../../labs/047-why-did-the-number-drop/make_case.sql)
- The investigation as a script anyone can run on any day: [`drill.py`](../../labs/047-why-did-the-number-drop/drill.py), with tests in [`tests/test_lab_047_drill.py`](../../tests/test_lab_047_drill.py)
- A timing of a correlated subquery against a window function: [`time_baseline.py`](../../labs/047-why-did-the-number-drop/time_baseline.py), and every number in [`results.md`](../../labs/047-why-did-the-number-drop/results.md)
- Three questions for the library: [`library.sql`](../../sql/047-why-did-the-number-drop/library.sql)

**For the assistant:** when someone asks why a number dropped, first compare it with the same weekday of the four weeks before and say how unusual the change is; check row counts, load times and duplicates before blaming the shop; split the change into points by state, category, seller and hour; and say what is a data problem, what is a real change and what is noise.

## Quiz after

These questions are about what you built and saw. Write your answer on the **Your answer** line under each question. Answer all 10 first, and only then check them in [Answers: quiz after](#answers-quiz-after) at the end of this page.

Reminder: the **usual day** is the same weekday in the four weeks before; a segment's **contribution** in points is (segment today − segment usual) ÷ total usual × 100; a **data problem** changes the number without a change in the world, a **real change** is a change in what really happened.

**1.** From March 2017 to July 2018, 143 of 518 days were at least 10% below their usual day. What does this tell you about one day 10% down?

- A. On its own it is ordinary: it happens about one day in four, so look for more (a run of days, a segment at zero, a failed data check) before calling it news
- B. The shop is in decline: one day in four is bad
- C. The usual day was computed wrongly
- D. Every one of those 143 days had a data problem

**Your answer:**

**2.** Why is the usual day of Tuesday 3 April the four Tuesdays before it, and not the four days before it?

- A. Tuesdays have fewer orders
- B. Four days would include a holiday
- C. SQL cannot compare a day with the days just before it
- D. The shop has a weekly pattern; comparing a Tuesday with Tuesdays puts that pattern on both sides, so what is left is the change

**Your answer:**

**3.** In the 06:00 report, RS usually brings 2,191.69 on a Tuesday and has 0.00; the usual Tuesday of the whole shop is 36,432.57. What is RS's contribution?

- A. −0.06 points
- B. −2.19 points
- C. −3.24 points
- D. −6.02 points

**Your answer:**

**4.** Why does the contribution table use the average of the four Tuesdays, while step 1 also shows the median?

- A. The median cannot be computed in SQL
- B. Averages split: the usual day of the shop is exactly the sum of the usual days of the segments, so the points add up to the total change; medians do not add up like that
- C. The average is always lower, which makes the drop look smaller
- D. The median ignores the day itself

**Your answer:**

**5.** RS had nothing in the 06:00 report, and its 10 rows of 3 April arrived at 09:12. What kind of cause is this?

- A. A real change: people in RS stopped buying
- B. Noise: RS is a small state
- C. A data problem: the sales happened, but the report ran before their batch arrived; run again, RS is back with 2,812.20
- D. A duplicate: the rows were loaded twice

**Your answer:**

**6.** The seller `4869f7a5...` is at 0.00 against a usual 1,181.62, both at 06:00 and later. How did we decide that this is a real change?

- A. Because his drop is the biggest in the seller table
- B. His rows did not arrive late; they never arrived, while every batch of the day is complete, and a second source, the sellers' admin log, shows that he paused all listings at 22:47 the evening before
- C. Because sellers never have data problems
- D. Because the median and the average agree

**Your answer:**

**7.** On the real 3 April 2018, whose total was only 0.5% below usual, health and beauty was −4.52 points and the hours 20 to 24 −7.47 points. What does that teach?

- A. Health and beauty had a data problem on 3 April
- B. The hours 20 to 24 must always be left out
- C. Single segments swing by several points on an ordinary day, so a big contribution is a lead, not a verdict; look for what noise cannot do (an exact zero, a late batch, a second source)
- D. Points are wrong when the total change is small

**Your answer:**

**8.** On 23 May 2018, every block of hours fell, 24 of 25 states fell, and the five sellers that lost most explain only 10.91 of the 60.98 points. What does this pattern say?

- A. The cause touched the whole shop, not one seller, state or a few hours: something outside the shop (here, it fits the truck drivers' strike) or the whole data pipeline; the data says where and when, not why
- B. Five sellers caused it
- C. The site was down for a few hours
- D. It is noise, like one day in four

**Your answer:**

**9.** Why does the lab compute the **median** of the four usual days with a correlated subquery and not with a window function?

- A. PostgreSQL does not allow ordered-set aggregates such as `percentile_cont` as window functions: it answers "OVER is not supported for ordered-set aggregate percentile_cont"
- B. Correlated subqueries are always faster
- C. A window function cannot look at earlier rows
- D. The median needs an index

**Your answer:**

**10.** For 69,413 seller-days, the window function took 212 ms, the correlated subquery did not finish in 30 seconds without an index, and took 700 ms with an index on `(seller_id, day)`. Why the huge difference made by the index?

- A. The index stores the answers in advance
- B. Without it, each of the 69,413 inner queries reads the whole table, about 4.8 billion row checks; with it, each one jumps straight to its four rows
- C. The index makes PostgreSQL turn the subquery into a window function
- D. Without the index the query gives a different answer

**Your answer:**

**Done?** Check yourself in [Answers: quiz after](#answers-quiz-after).

## Interview questions

After this iteration you can answer these. Pick two, say your answer out loud in under 2 minutes, then compare with the [model answers](#answers-interview-questions) at the end of this page.

A few words appear in almost every question:

- **Baseline:** the value a metric is compared with to decide whether it changed, such as the same weekday of the weeks before.
- **Segment:** one value of a column you split by, such as one state or one seller.
- **Correlated subquery:** a query in brackets that uses the outer row, so it runs once per row. **Window function:** a calculation over other rows of the answer that keeps every row, written with `OVER (...)`.

### Data engineering

**1. A key metric dropped 10% overnight. How do you investigate?**

*Think of pinning the question, whether the drop is unusual, checking the data before believing it, splitting by segments, and confirming with a second source.*

**2. Correlated subquery or window function: what is the difference, and when do you use each?**

*Think of how many times each one runs, what an index changes, and what a window function cannot compute.*

**3. How do you tell a data problem from a real change in the business?**

*Think of sharp edges, load times, problems that fix themselves, and a second source.*

**4. How do you measure how much each segment contributed to a change, so that the parts add up?**

*Think of the change of each segment divided by the total baseline, and of why averages split and medians do not.*

**5. The drill-down shows the drop spread evenly over every segment. What now?**

*Think of what an even spread rules out, of the whole pipeline, and of causes outside the data.*

### From the question banks

The folder [questions/](../../questions/) holds three lists of interview questions, with an estimate of how often each one is asked: **AI** (AI engineering), **DE** (data engineering) and **ML** (machine learning engineering). The number is the question's number in its list. This iteration prepares you for the questions below. Ask yourself each one. The last column says where on this page the answer is.

| Bank | Question | Where the answer is |
|---|---|---|
| DE 40 | Correlated subquery or window function: how do they differ, and when is each the right one? | [Interview question 2](#answers-interview-questions), [Theory, part 6](#6-the-usual-day-in-sql-correlated-subquery-or-window-function), [Practice, step 6](#6-correlated-subquery-against-window-function-and-the-library-1-min) |
| DE 62 | A metric dropped 10%: how do you find out why with SQL? | [Interview question 1](#answers-interview-questions), [Theory, parts 1 to 5 and 7](#1-first-question-is-the-drop-unusual-at-all), [Practice, steps 1 to 5](#1-how-normal-is-a-10-drop-2-min) |

## Finish

1. Add a row for this iteration to the [progress table](../README.md#progress), with your two quiz scores and the date, for example:

```
| 047 | [Why did the number drop?](phase-04-analytics-sql/047-why-did-the-number-drop.md) | Lab | 6/10 | 9/10 | 2027-02-01 |
```

2. Add what you measured to the [scoreboard](../../docs/scoreboard.md), with your own numbers from step 6 of the practice (put the next free number in the first column):

```
| N | 047 · Why did the number drop? | The usual day (average of the same weekday in the 4 weeks before) for 69,413 seller-days, window function with a RANGE frame, median of 7 runs | 211.7 ms | a correlated subquery: 700.2 ms with an index on (seller_id, day), not finished in 30 s without | `uv run python labs/047-why-did-the-number-drop/time_baseline.py --runs 7` |
```

3. Update the counts in the README (how many iterations you have finished, how ready you are for each interview, how far the next milestone is):

```bash
uv run python scripts/build_roadmap.py
```

4. Save a snapshot of your work in git (the project's history) and upload it:

```bash
git status
git add -A
git commit -m "Iteration 047: Why did the number drop?"
git push
```

## Answers

Open each part only after you have answered its questions.

### Answers: quiz before

**1. A.** Taught in 'Window functions: comparing rows in time', theory part 3. The change of a percent is measured in percentage points, the plain difference: 15.2 − 15.0 = 0.2 points. This page measures contributions in points for the same reason: they are differences of percents, and they add up.
*Why not the others:* B: "0.2 percent" would be 0.2% of 15.0, which is 0.03 points. C: 1.3% is the relative change of the growth rate, not what anyone means by the change of growth. D: small is not zero; it is 0.2 points.

**2. D.** Taught in 'Window functions: comparing rows in time', theory part 6. The data was taken while its last days were still filling up: August 2018 faded to 1,546.04 reais on the 29th and nothing on the 30th and 31st. A cut month compared with a full one shows a "drop" that is about the edge of the data. It is the first data check of this page in another form: is all the data there?
*Why not the others:* A: Saturdays change a day, not a 95% month. B: LEAD would show the next month, not a fall of 95%. C: all prices of the shop are in reais.

**3. B.** Taught in 'Window functions: running totals', theory part 6. `OVER ()` with nothing inside makes the whole result one window, so `sum(revenue) OVER ()` is the grand total on every row, and the division gives each state's share. This page's contribution query uses `sum(usual) OVER ()` the same way.
*Why not the others:* A: the sum is over all rows, not the row itself. C: a running total needs `ORDER BY` inside OVER. D: PARTITION BY is optional.

**4. C.** Taught in 'Window functions: ranking', theory part 2. RANK gives tied rows the same place and skips the places they used: 1, 2, 2, 4 (the fourth seller has 3 rows strictly before it). DENSE_RANK would give 1, 2, 2, 3.
*Why not the others:* A: that is ROW_NUMBER, which gives every row its own number even when rows tie. B: that is DENSE_RANK. D: 900 and 800 are not tied.

**5. B.** Taught in 'Duplicates and upserts', theory part 1. At-least-once delivery means nothing is lost, at the price that a message may come twice, for example when it is sent again after a timeout. The table must expect duplicates. That is why this page checks duplicates before believing a number: a doubled batch in the usual days would make an ordinary day look like a drop.
*Why not the others:* A: "exactly once" is a different and much harder promise. C: that is at-most-once. D: the word is about how many times a message arrives, not how often.

**6. D.** Taught in 'CTEs, subqueries and views', theory part 2. Both are correlated and run once per outer row. The fast one looks up the items of one order through the primary key's index, a few rows each time. The slow one read all 112,650 items for each of the 3,095 sellers. This page measures the same effect: 700 ms with an index, not finished in 30 seconds without.
*Why not the others:* A: the number of rows returned does not make the inner query cheap. B: it does use the outer row: the order of the current item. C: it was a correlated subquery, not a CTE.

**7. A.** Taught in 'NULL: the value that is not there', theory part 3 and its common mistakes: `sum` over no rows is NULL. A state with no sale that day would get NULL today, and `NULL − usual` is NULL, so its change would be lost. `coalesce(..., 0)` gives 0 instead. `drill.py` does exactly this for RS, which had no rows in the 06:00 report.
*Why not the others:* B: `sum` skips NULL prices; there are none here anyway. C: coalesce does not round. D: FILTER works without coalesce; it can give NULL, that is all.

**8. D.** Taught in 'Transactions and isolation', theory part 1 (atomicity). With `-1` and `ON_ERROR_STOP`, the error ends the transaction and everything in it is rolled back: no schema, no table. `make_case.sql` is run this way, so a failed run leaves nothing half-built.
*Why not the others:* A and B: that is what happens without one transaction, when every command is saved on its own. C: with `ON_ERROR_STOP=1`, psql stops, and with `-1` it rolls back.

**9. A.** Taught in 'Look before you model', theory part 7. Leakage is the future or the answer slipping into training, such as the delivery date in a model that must predict at purchase time; the score then lies. It is the cousin of this page's lesson: before you trust a number, ask what could make it lie.
*Why not the others:* B: that is a memory leak, a different thing. C: lost rows are a data problem, not leakage. D: that is forgetting, not leakage.

**10. C.** Taught in 'A client that survives errors', theory part 3. After several failures in a row, the client stops calling for a while and fails at once; then it tries one call to see whether the server is back. It protects a server that is already in trouble from a storm of retries.
*Why not the others:* A: that is streaming or chunking. B: a client cannot restart a server. D: that is a hedged request, and it doubles the load.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress).

Now go back up and read the [theory](#theory).

### Answers: quiz after

**1. A.** 27.6% of the days were at least 10% below the median of their usual day. A single such day is ordinary noise in this shop. A drop becomes interesting when it is outside the normal range (only one day in ten was more than 31.4% below), lasts several days, or hides something noise cannot do, as in the made-up case.
*Why not the others:* B: 231 days were 10% or more above usual; the shop grew over the period. C: the usual day is the median of four same weekdays, computed and checked. D: the worst real days are holidays and the strike, real events.

**2. D.** The shop sells less at the weekend and more early in the week ('Window functions: comparing rows in time'). The four days before a Tuesday are a Friday, a Saturday, a Sunday and a Monday: a mix of busy and quiet days. Four Tuesdays have the same weekday pattern as the day itself.
*Why not the others:* A: the number of orders is not the reason. B: a holiday can fall among four Tuesdays too; the median protects against it. C: SQL can compare any days.

**3. D.** (0 − 2,191.69) ÷ 36,432.57 × 100 = −6.02 points: RS explains 6.02 of the 9.99 points of the 06:00 drop.
*Why not the others:* A: −0.06 forgets the × 100. B: −2.19 is the change in thousands of reais, not points. C: −3.24 is the paused seller's contribution.

**4. B.** A sum of averages is the average of the sums: the usual day of the shop (36,432.57) is exactly the sum of the 26 states' usual days, so the points add up to −9.99%. The median of the shop is not the sum of the medians of the states. Step 1 shows the median because it is steadier when one of the four weeks is odd.
*Why not the others:* A: SQL computes medians with `percentile_cont`, as step 1 and the library do. C: the average is not always lower; here it was higher than the median. D: neither includes the day itself.

**5. C.** The sales of RS happened; their batch arrived three hours after the report ran. Run as of now, RS shows 2,812.20, even 620.51 more than its usual. The sign was a sharp edge: a whole state at exactly zero, and a batch time after the report.
*Why not the others:* A: RS's sales are in the data, they were only late. B: noise does not put a state that sells every Tuesday at exactly zero. D: the duplicate check found 0.

**6. B.** Three things together: the seller sold on all four usual Tuesdays and has nothing; the data is complete (every batch arrived, including the late one, and none of his rows is among them); and the sellers' admin log, a second source, records the pause at 22:47. That is a mechanism and a confirmation, not only a big number.
*Why not the others:* A: a big drop alone is a lead: 04308b1e... was also at zero (−2.24 points) on the real day, as an ordinary day off. C: sellers' data can break like any other. D: the median and the average say nothing about one seller.

**7. C.** These numbers come from the real day, without anything planted, and its total was almost exactly usual. Yet single segments moved by 3 to 7 points. Without a check that noise cannot pass, a detective could blame health and beauty or the evening hours for any drop.
*Why not the others:* A: nothing was wrong with the data that day. B: the hours are a useful dimension; their noise is what you learn to read. D: the points are right; they are noisy because segments are small.

**8. A.** A drop in every hour, almost every state and most categories cannot come from one seller or one broken hour. It points at something that touched everything: the whole data pipeline, or the world outside. The strike fits the dates and the pattern (SP, near most sellers, fell least), but the data alone cannot prove the cause.
*Why not the others:* B: the top five explain 10.91 of 60.98 points. C: an outage of a few hours would show in a few blocks only; all blocks fell. D: −61% is far outside the normal range, and it lasted eleven days.

**9. A.** PostgreSQL allows only ordinary aggregates (sum, avg, count ...) as window functions. `percentile_cont` is an ordered-set aggregate, written with WITHIN GROUP (ORDER BY ...), and is refused with OVER. A correlated subquery can compute it for each day: 131.7 ms for 616 days.
*Why not the others:* B: the window was much faster where both work (2.1 ms against 133.4 ms). C: window functions look at earlier rows all the time; that is what the frame is for. D: the median needs no index.

**10. B.** A correlated subquery runs once per outer row. Without an index, each run reads all 69,413 rows to find four: about 69,413 × 69,413 ≈ 4.8 billion row checks. The index on `(seller_id, day)` is sorted by seller and then day, so each run jumps to its four rows. The window sorts once and walks once, and stays the fastest.
*Why not the others:* A: an index stores sorted values and where their rows are, not answers. C: the plan stays a correlated subquery; it only looks its rows up faster. D: the answer is the same; the script checked it.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress) next to your quiz-before score.

Next: the [interview questions](#interview-questions).

### Answers: interview questions

Read these only after you have answered out loud. The words in **bold** are the proper technical terms: use them in a real interview. The plain explanation next to each one is for you, so you understand what you are saying.

#### 1. A key metric dropped 10% overnight. How do you investigate?

- **Pin the question:** which metric exactly (revenue of items or of payments, with or without cancellations?), which day, compared with what. "Ten percent lower than what?" is the first question to ask out loud.
- **Is it unusual?** Compare with a **baseline** that respects the calendar: the same weekday of the last four weeks, as an average or a median. Then compare the change with its normal range. In our shop, 143 of 518 days were 10% below usual: one day in four. A single −10% day may be noise.
- **Check the data first:** row counts against a usual day; **freshness** (did every batch arrive before the report ran?); **duplicates**; **segments at exactly zero** that always sell; changes of definitions, filters or time zones. In our case the batch of one state arrived at 09:12, after the 06:00 report: 7.72 of the 9.99 points.
- **Segment and contribute:** split the change by state, category, seller, hour, platform; compute each segment's **contribution** in points, (segment today − segment usual) ÷ total usual × 100, which adds up to the total. Drill into the segment that carries it.
- **Separate leads from proof:** single segments swing several points on an ordinary day; look for a mechanism (a paused seller, a broken payment method) and a **second source** (seller logs, payment provider, support tickets, release notes).
- **Report in three parts:** data problem, real change, noise, with reais and points, and what happens next: fix the load and add a freshness check before the report; follow the seller up.
- If the drop is everywhere, say so: it points at the whole pipeline or something outside (our real −61% on 23 May 2018 fits the truck drivers' strike), and the data says where and when, not why.

#### 2. Correlated subquery or window function: what is the difference, and when do you use each?

- **Correlated subquery:** a subquery that uses the outer row, so it runs once per row: `(SELECT avg(p.revenue) FROM daily p WHERE p.day IN (d.day - 7, d.day - 14, d.day - 21, d.day - 28))`. Its cost depends on how fast each run finds its rows: with an **index** on the matched columns, a few rows per run; without, the whole table per run.
- **Window function:** one sort by partition and order, then one walk, with a **frame** that says which rows count: `avg(revenue) OVER (PARTITION BY weekday ORDER BY day RANGE BETWEEN interval '28 days' PRECEDING AND interval '7 days' PRECEDING)`. Use `RANGE` with an interval when days can be missing; `ROWS` gave the wrong usual day on 31 of our 616 days.
- **Measured:** for 69,413 seller-days, window 212 ms; correlated subquery 700 ms with an index on (seller_id, day), not finished in 30 s without. For 616 days, 2.1 ms against 133 ms.
- **When the correlated subquery is right:** when the window cannot express it: a **median** (`percentile_cont` is an ordered-set aggregate, and PostgreSQL refuses it with OVER), an arbitrary lookup condition, `EXISTS` ("is there any later order paid by card?"). Then give it an index.
- **Rule:** window functions for ordinary aggregates and rankings over neighbouring rows; correlated subqueries for lookups a window cannot write, with an index; check that both give the same answer when you switch.

#### 3. How do you tell a data problem from a real change in the business?

- **Data problems have sharp edges:** exact zeros, a whole segment gone, a clean cut at one time, rows that arrive after the report, totals that are exact multiples (a batch loaded twice).
- **They fix themselves or have a mechanism in the pipeline:** rerun after the late batch, and the number comes back (our state RS: from 0 to 2,812.20). Look at load times, row counts per batch, and duplicates.
- **Real changes look like behaviour:** partial, spread over many rows, persistent after every batch has arrived, and confirmed by **another system**: our paused seller was in the sellers' admin log at 22:47 the evening before.
- **Both can happen at once.** Our 10% was 7.72 points of data problem, 1.76 points of real change and 0.51 points of noise. Stopping at the first cause would have missed the seller.
- **Then prevent:** a freshness check that blocks or flags the report when a batch is missing, and an alert on segments that drop to zero.

#### 4. How do you measure how much each segment contributed to a change, so that the parts add up?

- For each segment: today, baseline, change = today − baseline. **Contribution in points** = change ÷ total baseline × 100. Because the changes add up to the total change, the points add up to the total change in percent.
- Example: RS 0.00 against 2,191.69, shop baseline 36,432.57: −6.02 points of the total −9.99%.
- Use **averages** (or sums) as baselines, not medians: averages split across segments, medians do not.
- A segment's own percent change (RS −100%) says how hard it was hit; its points say how much of the total it explains. Report both.
- In SQL: `sum(price) FILTER (WHERE day = today)` and the same for the baseline days, `GROUP BY segment`, then `100 * (today - usual) / sum(usual) OVER ()`; `coalesce(..., 0)` for segments with no row today.
- For a ratio metric such as conversion, split the change into a **mix** part (the segments' shares changed) and a **rate** part (the segments' rates changed); for a sum like revenue, the plain differences are enough.

#### 5. The drill-down shows the drop spread evenly over every segment. What now?

- An even spread **rules out** one seller, one state, one category or a few broken hours. On 23 May 2018: all hour blocks down, 24 of 25 states, 17 of 19 big categories; the top five sellers explain 10.91 of 60.98 points.
- **Two families remain:** the whole data pipeline (a load that brought half of everything, a changed definition, a time zone shift: check counts and loads first), or something **outside** that touched everyone: a holiday, a national event, a site-wide outage, a price change for everyone.
- **Look at the shape:** does it start and end at clear moments (21 May to 1 June)? Is it stronger in some places (far states fell more than SP, where most sellers are)? Did something else move with it (delivery promises rose from 21.6 to 24.2 days)?
- **Go outside the data:** the calendar, the news, the release notes, the payment provider. For us: the truck drivers' strike of 21 May to about 1 June 2018.
- **Report honestly:** "the drop is shop-wide; it fits the strike in timing and pattern; nothing in the data contradicts it; the data alone cannot prove it".

---

<!-- nav:start -->
**Previous:** [046 · Messy data in SQL](046-messy-data-in-sql.md) · **Next:** [048 · Review: the SQL round](048-review-the-sql-round.md) · [Phase 04: Questions in SQL](README.md) · [Roadmap](../../ROADMAP.md)

**Next milestone:** *A model learns with ten lines of math that you wrote yourself.* (Gradient descent by hand, in 7 iterations)
<!-- nav:end -->
