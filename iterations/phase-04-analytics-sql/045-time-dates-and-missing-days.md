# 045 · Time, dates and missing days

`DE` · `Build` · [Phase 04: Questions in SQL](README.md) · 30 minutes

**Goal:** make daily numbers honest. Report every day, with 0 on a day that had nothing, instead of skipping it. Decide on which clock a day starts, and see what Brazil's old summer time does to the Olist orders. Answer "did the visitor pay within ten minutes of the click?" with a join that does not blow up, and decide which traffic channel gets the credit for a sale. Save the answers in the phase's library of questions, and a small Python module, `shop_time`, that does the same calculations and prints a daily report.

**You will learn:** what a date spine is and how to build one with `generate_series`, and what a missing day does to counts, averages and LAG; the difference between a moment (`timestamptz`) and a wall-clock reading (`timestamp`), what UTC and a time zone are, and how `AT TIME ZONE` works in both directions; why the same event falls on Monday in Sao Paulo and on Sunday in Manaus; how to turn a local day into a range of moments that an index can use; what daylight saving time did in Brazil until 2019, the hour that never happened and the hour that happened twice, and the sign trap of `'-03:00'`; what a range join is, how EXISTS avoids the fan-out, and why one way of writing the time condition finished in half a second and the other did not finish in a minute; what an as-of join is; and first-touch, last-touch and last-non-direct-touch attribution, on real numbers.

**Words you need first:**

- **SQL and a query:** SQL is the language of databases; a query is a question written in it ('SELECT and the order of execution').
- **GROUP BY and count:** `GROUP BY` puts the rows with the same value into one group; `count(*)` counts the rows of each group.
- **LEFT JOIN and COALESCE:** a LEFT JOIN keeps every row of the left table, with NULL (the mark for "no value") where the right table has no partner ('Joins and their traps'); `COALESCE(x, 0)` gives the first value that is not NULL ('NULL: the value that is not there').
- **CTE:** a named step of a query, `WITH name AS (...)` ('CTEs, subqueries and views').
- **Window function and LAG:** a calculation over other rows that keeps every row; `LAG(x)` gives x of the row before ('Window functions: comparing rows in time').
- **Index:** a sorted list that finds rows without reading the whole table ('Indexes and query plans').
- **EXISTS and a correlated subquery:** a subquery that uses the current row of the outer query; `EXISTS (...)` is true if it finds at least one row ('CTEs, subqueries and views').
- **The table `events`:** the made-up visits to the shop (page views, baskets, checkouts and the real payments), made by `uv run python -m orbit.data.visits` ('Product metrics: active users, retention, churn').
- **psql:** PostgreSQL's own tool for typing SQL, which runs inside the database's container.

> **From Ravi, head of ads:** The ads team says ads bring us a quarter of our sales; the e-mail team says e-mail brings more than ads; both count the same payments. My chart of daily ad sales skips the days with no data, so a broken day looks like a normal one, and a shopper in Manaus who buys at 23:30 is counted on the next day. Please give me daily numbers that show a zero when there was nothing, a clear rule for "paid within ten minutes of the click", and an honest answer to which channel gets the credit for a sale.

## How to use this page

Everything for this iteration is on this one page. Work from top to bottom, and do not look at the answers before you have answered.

| Step | What you do | Time |
|---|---|---|
| [Quiz before](#quiz-before) | Answer 10 questions about earlier iterations, then check them | 5 min |
| [Theory](#theory) | Read the ideas behind this iteration | 5 min |
| [Practice](#practice) | Build date spines, read one moment on several clocks, find the odd hours of summer time, join on a time window, give out the credit for sales, run the report and the library | 10 min |
| [Quiz after](#quiz-after) | Answer 10 questions about what you did, then check them | 5 min |
| [Interview questions](#interview-questions) | Answer two out loud, then compare with the model answers | 5 min |
| [Finish](#finish) | Write down your scores and what you measured, and save your work | 2 min |
| [Answers](#answers) | All the answers, at the end of the page | |

## Quiz before

All 10 questions come back to what earlier iterations taught. Most are about what this iteration builds on: what a window frame and LAG do when a day is missing, the shop's clock and the missing day of the visits, `generate_series`, `DISTINCT ON`, indexes and joins. Two come from further back: two pointers on a sorted list, and retries that come back all at once. Each one is marked *review* with the iteration it comes from. Write your answer on the **Your answer** line under each question, or run `uv run python scripts/quiz.py 045` to answer by clicking. Answer all 10 first, and only then check them in [Answers: quiz before](#answers-quiz-before) at the end of this page.

A few words used below: a **table** holds data in rows and columns; a **query** is a question written in SQL; **NULL** is the database's mark for "no value here".

**1.** *(review: 'Window functions: running totals')* A table has one row for each day that had a sale; days without a sale have no row. A seven-day average is written `avg(revenue) OVER (ORDER BY day ROWS BETWEEN 6 PRECEDING AND CURRENT ROW)`. What does the **frame** (the rows the average uses) of one day hold?

- A. The seven calendar days that end on that day, with 0 for the days without a row
- B. All the days of the same week
- C. Only the days with a sale inside the last seven calendar days
- D. That row and the 6 rows before it, wherever they fall on the calendar: after a gap, they can reach back weeks

**Your answer:**

**2.** *(review: 'Window functions: comparing rows in time')* Daily active visitors are computed with `GROUP BY day`, and then `lag(dau) OVER (ORDER BY day)` (**LAG**: the value of the row before) is used as "yesterday". 16 May has no row. What does LAG give on 17 May?

- A. NULL, because the day before is missing
- B. 0, because LAG fills the missing day
- C. The value of 15 May: LAG counts rows, not days, so it jumps over the missing day without a word
- D. An error, because the days are not consecutive

**Your answer:**

**3.** *(review: 'Product metrics: active users, retention, churn')* Every query of that iteration takes the day of an event as `(event_time AT TIME ZONE 'America/Sao_Paulo')::date`. Why not `event_time::date`?

- A. `event_time` is a moment stored in UTC (the world's reference clock), 3 hours ahead of the shop's clock; without the conversion, a visit at 22:00 in Sao Paulo (01:00 UTC) would count on the next day
- B. `::date` does not work on a `timestamptz`
- C. Without it, the query would be slower
- D. The made-up visits are stored on Manaus time

**Your answer:**

**4.** *(review: 'Product metrics: active users, retention, churn')* The list of daily active users, `count(DISTINCT visitor_id)` per day with `GROUP BY`, covers May 2018. The table has no events on 16 May (the tracking outage). What does the list show for 16 May?

- A. A row with 0
- B. A row with NULL
- C. No row at all: a day without events disappears from a GROUP BY instead of showing 0
- D. The visitors of 15 May again

**Your answer:**

**5.** *(review: 'Review: SQL basics')* That page built a list of days with `generate_series(timestamp '2017-01-01', timestamp '2017-01-03', interval '1 day')` (**generate_series**: one row per value from a start to a stop) and gave the ends as `timestamp`, not as `date`. Why?

- A. `generate_series` refuses dates
- B. With two dates PostgreSQL picks the type *timestamp with time zone*, and then the session's time zone setting could move a day
- C. A timestamp makes the list shorter
- D. Dates cannot be cast back with `::date`

**Your answer:**

**6.** *(review: 'Duplicates and upserts')* What does `SELECT DISTINCT ON (visitor_id) visitor_id, channel FROM events ORDER BY visitor_id, event_time` return? (**DISTINCT ON** keeps one row per value of the columns in brackets.)

- A. Every event, sorted by visitor
- B. One row per visitor: the latest event, because DISTINCT ON keeps the last row
- C. One row per visitor: the earliest event, because inside each visitor the rows are sorted by time and DISTINCT ON keeps the first one
- D. One row per channel

**Your answer:**

**7.** *(review: 'Indexes and query plans')* `orders` has an index on `order_purchase_timestamp`. Why can `WHERE date(order_purchase_timestamp) = '2018-08-01'` not use it well, and what should you write instead?

- A. Dates are never indexed; add a second index
- B. The index only works with `=`; write `IN ('2018-08-01')`
- C. It can use it; nothing needs to change
- D. The index is sorted by the column itself, not by `date(column)`, so a function on the column hides it; write `>= '2018-08-01' AND < '2018-08-02'`, which the index can serve

**Your answer:**

**8.** *(review: 'Joins and their traps')* `sellers CROSS JOIN category_translation`, with 3,095 sellers and 71 categories. How many rows, and what is such a join good for? (A **CROSS JOIN** has no condition.)

- A. 219,745 (3,095 × 71): every seller with every category; on purpose it builds a grid of all combinations, such as every state with every month
- B. 3,166 (3,095 + 71): the two tables stacked
- C. 3,095: one row per seller
- D. 71: one row per category

**Your answer:**

**9.** *(review: 'Drill: two numbers that add up')* On a list that is already **sorted** (small to big), two pointers find two numbers that add up to a target. What do they cost?

- A. O(n²) time, because every pair is checked
- B. O(n log n) time and O(n) memory, because the list must be sorted again
- C. O(1) time, because the list is sorted
- D. O(n) time and O(1) memory: each step rules out one number for good, and only two positions are kept

**Your answer:**

**10.** *(review: 'A client that survives errors')* The model server restarts, and a thousand clients get an error at the same second. Each retries with plain **exponential backoff** (waiting 0.5 s, then 1 s, then 2 s ...). What goes wrong, and what fixes it?

- A. Nothing goes wrong: backoff already spreads the clients out
- B. All clients come back at the same moments and knock the server over each time it gets up (a thundering herd); **jitter**, a random part of each wait, spreads them out
- C. The clients give up too early; a longer timeout fixes it
- D. The waits grow too fast; a fixed wait of 1 s fixes it

**Your answer:**

**Done?** Check yourself in [Answers: quiz before](#answers-quiz-before), then come back and read the theory.

## Theory

How to report every day, on which clock a day starts, what summer time did to the shop's data, how to join on a window of time, and who gets the credit for a sale. Every new word is explained the first time it appears.

### 1. A day with nothing in it: the date spine

`GROUP BY day` makes a row for every day that **has** data. A day with nothing has no row: it does not show up as 0, it is missing. On a chart the line jumps from Tuesday to Thursday and nobody notices that Wednesday was empty. Think of a diary that only has pages for the days you wrote something: from the diary alone you cannot tell a quiet day from a lost page.

A **date spine** is a complete list of days, one row per day, made **without looking at the data**. The counts are then put on it with a LEFT JOIN, and `COALESCE(count, 0)` turns every missing count into 0. 'Review: SQL basics' made such a list with `generate_series` to find the days with no delivery (an anti-join: the days that have no partner). Here the spine carries the numbers themselves, which is what a daily report needs:

```sql
WITH daily AS (                          -- 1. the counts: only days with orders have a row
    SELECT order_purchase_timestamp::date AS day, count(*) AS orders
    FROM orders GROUP BY 1
)
SELECT g.d::date AS day,                 -- 3. every day, with 0 where nothing came
       COALESCE(d.orders, 0) AS orders
FROM generate_series(timestamp '2016-09-04', timestamp '2018-10-17',
                     interval '1 day') AS g(d)      -- 2. the spine: one row per day
LEFT JOIN daily AS d ON d.day = g.d::date
ORDER BY 1;
```

On the real orders: `GROUP BY` alone gives **634** rows, from 4 September 2016 to 17 October 2018. The spine has **774** days, so **140** days had no order at all: most of September to December 2016, when the shop had just opened (1 October 2016: 0; 2 October: 1; 4 October: 63; 11 to 14 October: 0 again), and many days of September and October 2018, when the data was taken. From 5 January 2017 to 31 August 2018 every day has orders, which is why the trap hides so well.

**A grid for groups.** A report per state per day needs a spine for every state. A **CROSS JOIN** (every row of one table with every row of the other, from 'Joins and their traps') of the 31 days of July 2018 with the 27 states gives a grid of 31 × 27 = **837** cells; `GROUP BY day, state` gives only **619** rows, so **218** cells are 0. For a small state the holes are the normal case: Roraima (RR) had orders on 24 of the 212 days from January to July 2018, 26 orders in all.

**Where the spine starts and ends.** Take the ends from the business (the report's period), not from `min()` and `max()` of the data. The made-up visits run from 1 April to 31 July 2018; if 31 July had been an outage day, `max()` would have cut it off without a word.

**What a missing day does to other numbers.** The made-up visits have no events on 16 May, 3 and 4 July 2018 (in our story the website's tracking was broken). With `GROUP BY`, the events have 119 daily rows; the period has 122 days.

| | Without the spine | With the spine |
|---|---|---|
| Rows | 119 | 122 |
| Average events per day | 18,942.7 (divided by 119 rows) | 18,476.9 (divided by 122 days) |
| LAG on 17 May ("yesterday") | 4,558, the visitors of **15** May | 0, the visitors of 16 May |
| A seven-day frame of `ROWS` ending on 20 May | 7 rows, reaching back to 13 May (8 calendar days) | exactly 7 days |

'Window functions: running totals' and 'Window functions: comparing rows in time' warned that `ROWS` and `LAG` count rows, not days. On a spine every day has exactly one row, so rows and days are the same thing, and both become right by construction. One decision stays yours: is a day without data a **real zero** (no orders on a day the shop was closed) or **unknown** (the counter was broken)? The visits of 16 May are unknown, not zero: the real orders went on (357 of them). A good report shows 0 **and** a mark, "tracking outage", which is what the module of this page, `shop_time`, does. A warehouse keeps the spine as a permanent table with one row per day, a **calendar table** (or date dimension), with columns such as the weekday and public holidays.

### 2. UTC, time zones, and on which clock a day starts

**UTC** (Coordinated Universal Time) is the world's reference clock. A **time zone** is a region that keeps the same clock, named in the time zone database as Region/City: `America/Sao_Paulo` (the shop's clock, Brasilia time) or `America/Manaus`. Its **offset** is how far its clock is from UTC: in July 2018 Sao Paulo was at UTC-3 (3 hours behind), Manaus at UTC-4.

PostgreSQL has two types that look alike:

- **`timestamptz`** (timestamp with time zone) is a **moment**: one point in time, the same everywhere. It is stored in UTC, and shown on the clock of the session (`SET TIME ZONE ...`). `events.event_time` has this type.
- **`timestamp`** (without time zone) is a **wall-clock reading**: "2018-05-07 16:17:00" on some clock, but the value does not say which one. Olist's `order_purchase_timestamp` has this type. Like a photo of a clock without the city: it says 16:17, but not where. We read the Olist times as Brasilia time (Olist does not say; the visit generator makes the same assumption).

`AT TIME ZONE` goes both ways. Read `x AT TIME ZONE 'America/Sao_Paulo'` as "x on Sao Paulo's clock":

- `moment AT TIME ZONE zone` gives the **wall-clock reading** of that moment in that zone (a `timestamp`). This is how a day is taken: `(event_time AT TIME ZONE 'America/Sao_Paulo')::date`.
- `wall_clock AT TIME ZONE zone` gives the **moment** (a `timestamptz`): "this reading was made in Sao Paulo, so the moment was ...".

**One moment, two days.** Event 10017 of a visitor from Amazonas (the state of Manaus) happened at 2018-04-02 03:20:41 UTC. In Sao Paulo that was 00:20 on **Monday** 2 April; in Manaus, 23:20 on **Sunday** 1 April. Both are right. Which day to use depends on the question: the shop's daily sales use the **shop's clock** for everyone (one definition, so every report agrees); a question about the visitors' habits ("when in their evening do people shop?") uses **each visitor's own clock**. The visitors of Amazonas are busiest at 21:00 on their own clock, which is 22:00 on the shop's. Of the 47,049 events of the six states that are 4 or 5 hours behind UTC, 1,947 fall on another date on their own clock than on the shop's.

**What happens if you take the day on the UTC clock.** The UTC day of 16 May starts at 21:00 on 15 May in Sao Paulo. So by UTC dates, the outage day 16 May shows **4,008** events (the evening of 15 May), 3 July shows 5,048, and a day appears that the shop never had: 1 August, with 5,253 events (the evening of 31 July). In all, **439,240** of the 2,254,178 events (19.5%) fall on another date on the UTC clock than on the shop's: every event between 21:00 and midnight in Sao Paulo. The hole of the outage is half hidden. This is the error that 'Product metrics: active users, retention, churn' avoided by always writing `AT TIME ZONE 'America/Sao_Paulo'`.

**Turn the day into a range, not every row into a day.** To count the events of the shop's 14 May, `WHERE (event_time AT TIME ZONE 'America/Sao_Paulo')::date = '2018-05-14'` must compute the expression for all 2,254,178 rows: the index is sorted by `event_time` itself, and a function on the column hides it, as 'Indexes and query plans' showed for `date(...)`. Turn the day into a range of moments once instead:

```sql
WHERE event_time >= timestamp '2018-05-14 00:00' AT TIME ZONE 'America/Sao_Paulo'
  AND event_time <  timestamp '2018-05-15 00:00' AT TIME ZONE 'America/Sao_Paulo'
```

Read it as "from midnight to midnight on the shop's clock, as moments". A day is a **half-open range**, `[start, end)`: the start is included, the end is not, so the next midnight belongs to the next day and no event is counted twice. Both give 21,133 events; the range took **2.2 ms**, the expression **385 ms** (medians of 5 runs on our server, practice step 6).

### 3. Summer time: the hour that never happened and the hour that happened twice

**Daylight saving time** (DST, or summer time) moves the clocks one hour forward in summer and back in autumn. The south and southeast of Brazil, Sao Paulo included, did it every year until 2019: in summer Sao Paulo was at UTC-2, in winter at UTC-3. The north, Manaus included, did not (Manaus last did it in the summer of 1993 to 1994). A decree of 25 April 2019 (No. 9,772) ended summer time in all of Brazil; since then Sao Paulo is at UTC-3 all year. All of this is written in the **time zone database** (tz database), the public list of every clock change of every region, kept by IANA (the organisation that also manages internet addresses); PostgreSQL and Python read a copy of it from the operating system, and on our server it is version 2026f. The clock changes of Sao Paulo, as our database lists them:

| Summer time | Started (clocks jumped from 00:00 to 01:00) | Ended (clocks went back from 00:00 to 23:00 the evening before) |
|---|---|---|
| 2016 to 2017 | 16 October 2016 | 19 February 2017 |
| 2017 to 2018 | 15 October 2017 | 18 February 2018 |
| 2018 to 2019 | 4 November 2018 | 17 February 2019, the last change |

So the made-up visits (April to July 2018) fall between two summers, and every Brazilian clock had one offset during the whole period: the generator did not need to care. **The Olist orders did**: 28,953 of the 99,441 orders (29.1%) were placed on summer time. At 15:00 UTC it was 13:00 in Sao Paulo and 11:00 in Manaus on 15 January 2018 (2 hours apart), but 12:00 and 11:00 on 15 July 2018 (1 hour apart), and 12:00 and 11:00 again on 15 January 2026. The distance between two cities is not a constant.

**Never use a fixed offset for a place.** Adding 3 hours to every Olist time to get UTC puts those 28,953 orders one hour off, and 1,779 of them on another UTC date. A **named zone** (`AT TIME ZONE 'America/Sao_Paulo'`) looks up the offset that held on each date. **The sign trap:** written as a text, `AT TIME ZONE '-03:00'` (or `'UTC-3'`) is a POSIX-style zone, whose sign means the opposite of what it seems: `timestamp '2018-07-15 12:00' AT TIME ZONE '-03:00'` gives **09:00 UTC**, as if the shop were 3 hours **ahead** of UTC. The PostgreSQL documentation warns about it. If you need a fixed offset, write `AT TIME ZONE INTERVAL '-03:00'`, which gives 15:00 UTC as expected; for a place, use the name.

**The hour that never happened.** On Sunday 15 October 2017 the clocks of Sao Paulo jumped from 00:00 straight to 01:00. Orders per hour that night: 4 at 23:00 on the 14th, none from 00:00 to 01:00, 2 at 01:00. That fits our reading of Olist's times as Brasilia time, but it does not prove it: on 6 of the 91 nights from September to November 2017, nobody ordered in that hour anyway. A reading inside the gap does not exist; given one, PostgreSQL uses the offset from **before** the jump, so 00:30 becomes 03:30 UTC.

**The hour that happened twice.** On Sunday 18 February 2018 at 00:00 the clocks went back to 23:00 on Saturday the 17th, so every reading from 23:00 to 23:59 that evening happened twice, an hour apart. **10** Olist orders fall in that hour (and 3 in the same hour of 18 February 2017): their moment cannot be known for sure. PostgreSQL takes the offset from **after** the change ("standard time when in doubt"): 23:00:07 becomes 02:00:07 UTC. Python's default (`fold=0`, its way of choosing the first time the hour happened) takes the earlier one, 01:00:07 UTC: **the two tools disagree by an hour**. The function `wall_clock_to_utc` of this page's module follows PostgreSQL's rule, and its test checks it against the database.

**A day is not always 24 hours.** On the shop's clock, 15 October 2017 lasted **23 hours** (from 03:00 UTC to 02:00 UTC the next day) and 17 February 2018 lasted **25**. A spine of days as ranges of moments must take each midnight from the calendar: local midnight `AT TIME ZONE 'America/Sao_Paulo'`, day by day. A trap we found on our server: `generate_series(start, stop, interval '1 day', 'America/Sao_Paulo')`, which since PostgreSQL 16 steps one day on the clock of a zone, works across the change of February, but on 15 October 2017 the midnight did not exist; the series landed on 01:00 and **stayed** there, so every later row was 01:00 on the shop's clock, not midnight. Brazil moved its clocks at midnight; the countries of the European Union move theirs at 01:00 UTC and the United States at 02:00 at night, so their midnights always exist. Where a country changes at midnight, the start of a day itself can be missing.

**The rules.** Store moments as `timestamptz` (UTC inside). Keep the **zone name** of the place next to them when the local time matters (the visitor's state, the store's city). Convert to a local day only at the edge, in the report, with a named zone. Keep the tz database up to date: governments change their rules, sometimes with a few weeks' notice (in 2018 Brazil moved the start of summer time to November, and in 2019 ended it).

### 4. A range join: "did the visitor pay within ten minutes of the click?"

A **range join** joins rows whose condition is a range ("between this moment and ten minutes later") instead of "equal". Here a **click** is a page view (the visitor clicked to open a product's page), and the **window** is `(click, click + 10 minutes]`: later than the click, and at most ten minutes later. Say which ends are included, because interviewers ask: a payment exactly 10:00 minutes later counts here; one at the same second as the click does not.

**Count the clicks, not the pairs.** With `EXISTS` in `WHERE`, each page view is counted once, however many payments follow it:

```sql
SELECT count(*)
FROM events AS v
WHERE v.event_type = 'page_view'
  AND EXISTS (SELECT 1 FROM events AS p
              WHERE p.visitor_id = v.visitor_id        -- the same visitor
                AND p.event_type = 'payment'
                AND p.event_time >  v.event_time       -- later than the click
                AND p.event_time <= v.event_time + interval '10 minutes');
```

PostgreSQL turns such an `EXISTS` into a **semi-join**: a join that keeps each row of the left side at most once and stops at its first partner. Answer: **52,161** of the 2,094,359 page views (2.5%) were followed by a payment within ten minutes. A plain JOIN with the same condition gives **52,471** rows: the **fan-out** of 'Joins and their traps', a row repeated once per partner. One buyer paid two orders at the same second (Olist splits a basket with two sellers into two orders), so each of their page views before it met two payments. Counting `count(*)` after the join would count pairs; `count(DISTINCT v.event_id)` or `EXISTS` counts clicks. The other direction is a different question: **22,477** of the 25,442 payments (88.3%) had a page view in the ten minutes before them.

**Forget one condition and the join blows up.** Without `p.visitor_id = v.visitor_id`, every page view of anyone meets every payment of anyone in the ten minutes after it: **4,280,787** pairs instead of 52,471, 82 times more. On a busy day of a big shop that is billions. The visitor (or user, or order) is the key that keeps a range join small; the time range only narrows it further.

**Write the time condition so the index can answer both ends.** The same forgotten-visitor join, written two ways:

- `p.event_time <= v.event_time + interval '10 minutes'`: `v.event_time` is hidden inside a sum. For each payment, the index on `event_time` can only answer "earlier than the payment", one end of the range; every earlier event of the table is then checked. Stopped by a 60-second limit, not finished.
- `v.event_time >= p.event_time - interval '10 minutes' AND v.event_time < p.event_time`: the indexed column stands alone on one side, so the index jumps to exactly the ten minutes before each payment. **483 ms**.

Same meaning, same rows, and more than a hundred times apart. (With the visitor in the condition, the arithmetic does no harm: PostgreSQL puts the 25,442 payments into a hash table (a lookup table, like a Python dictionary) by visitor, a **hash semi-join**, and checks the times only within each visitor. Without the key, the index has to do all the work, and then the way the condition is written decides.) The rule is the one of 'Indexes and query plans' (no function or arithmetic on the indexed column), applied to a join. **Where EXISTS stands matters too:** in `WHERE` it took **293 ms**; the same `EXISTS` inside `count(*) FILTER (WHERE EXISTS (...))` in the `SELECT` list is not turned into a semi-join, so it runs once for each of the 2 million page views: **11.4 s** (16.2 s in another run). The JOIN with `count(DISTINCT ...)` took 272 ms. (Medians of 5 runs, 3 for the slow one; practice step 6.)

### 5. An as-of join: the latest row at or before a moment

An **as-of join** finds, for each row of one table, the **latest** row of another table **at or before** that row's time. Like the price on the label when you paid: the shop changed its prices many times, and your receipt needs the price that was valid at that moment, not the newest one, not an average. Typical uses: the exchange rate valid at the moment of a payment, the address a customer had when they ordered, the last ad a visitor saw before buying.

Our question: for each payment, which channel brought the visitor most recently, at or before the payment, **not counting direct visits** (a **channel** is where a visit came from: search, ads, social, email, or direct, when the visitor typed the address or used a bookmark; in `events` every event carries the channel of its visit, and the channels are made up). In PostgreSQL it is written with **LATERAL**, a subquery in `FROM` that may use the columns of the tables before it, so it runs once per row ('Messy data in SQL' teaches it in full):

```sql
SELECT p.event_id, t.channel
FROM events AS p
LEFT JOIN LATERAL (
    SELECT e.channel FROM events AS e
    WHERE e.visitor_id = p.visitor_id
      AND e.event_time <= p.event_time          -- at or before the payment
      AND e.channel <> 'direct'
    ORDER BY e.event_time DESC, e.event_id DESC -- the latest first
    LIMIT 1                                     -- keep only it
) AS t ON true
WHERE p.event_type = 'payment';
```

For each payment, the index on `(visitor_id, event_time)` is read backwards from the payment's moment, and the walk stops at the first non-direct event. `LEFT JOIN ... ON true` keeps a payment even when nothing is found: **1,625** payments had only direct visits before them; the other 23,817 got a channel. The other way, a join that makes every pair (payment, earlier non-direct event of the same visitor) and then keeps the latest of each with `DISTINCT ON`, made **187,580** pairs first and gave the same 23,817 answers. On our data both are fast: 409 ms with LATERAL, 319 ms with the join (medians of 5 runs). The join grows with the number of pairs (a loyal visitor with 500 earlier events makes 500 pairs for each payment); LATERAL grows with the number of payments, each found by a short search in the index. Some databases have the join built in: DuckDB writes `ASOF JOIN`, and pandas (a Python library for tables) has `merge_asof`.

### 6. Attribution: who gets the credit for a sale?

A buyer often visits several times, from several channels, before paying. **Attribution** decides which channel gets the credit for the sale. Ravi's two teams both say "our channel sold it", and both can be right under a different rule. The buyer from Minas Gerais of 'Product metrics' came first from **social** on Saturday 5 May (four page views, no basket), and came back from **search** on Monday 7 May and paid. Three common rules:

- **First touch:** the credit goes to the channel of the visitor's very first event. Here: social. It rewards the channel that brought a new person.
- **Last touch:** the credit goes to the channel of the visit that paid (the payment event's own channel). Here: search. It rewards the channel that closed the sale.
- **Last non-direct touch:** the latest touch at or before the payment that was not direct; if every touch was direct, the sale stays direct. Here: search. It is the as-of join of part 5. The idea: a person who types the address was brought by something earlier.

On all 25,442 payments (the money is the real `payment_value` of each order, 4,267,412.42 in all):

| Channel | First touch: sales | Last touch: sales | Last non-direct: sales | First touch: money | Last touch: money |
|---|---|---|---|---|---|
| search | 9,209 | 6,132 | 8,961 | 1,546,754 | 1,037,035 |
| ads | 6,532 | 3,766 | 5,600 | 1,099,171 | 632,084 |
| social | 4,083 | 2,943 | 4,162 | 675,999 | 488,529 |
| direct | 3,583 | 8,530 | 1,625 | 591,278 | 1,406,840 |
| email | 2,035 | 4,071 | 5,094 | 354,209 | 702,925 |

Every column adds up to the same 25,442 sales: a rule decides only **who** gets each sale. Under first touch, ads get 25.7% of the sales (6,532 ÷ 25,442), Ravi's "quarter"; under last touch, e-mail gets 4,071 against ads' 3,766, the e-mail team's claim. Direct jumps from 3,583 to 8,530: people find the shop through search, ads or social, and come back later by typing its address. That pattern is built into the generator (a visitor's first visit comes mostly from search and ads, later visits mostly direct and e-mail), so on real data you measure it instead of assuming it. More facts from the paths: for 8,986 sales (35.3%) the first and the last channel are the same; for 5,246 the first event was less than an hour before the payment (the first visit paid); the median wait from first touch to payment is 1.59 days, and only 120 waited more than 30 days. Two cautions to say in an interview:

- **The data starts somewhere.** Tracking began on 1 April 2018, so a buyer who came first in March has a "first touch" that is really a later one. A **lookback window** (count only the touches of the last 30 days, a range join) makes the rule the same for everyone, and limits how far back the search goes.
- **Credit is not cause.** All these rules share out sales that happened; none says how many sales a channel **added**. A person who would have bought anyway still gives a channel credit. Only an experiment (show the ads to some people and not to others, and compare) measures what a channel adds; a later phase is about experiments. Other rules exist: **linear** (every touch gets an equal share), **time decay** (later touches get more), **position-based** (40% first, 40% last, 20% for the touches in between), and data-driven rules fitted by a model.

### Key terms

| Term | Meaning |
|---|---|
| **Date spine** | A complete list of days (or hours, months) made without looking at the data; the data is LEFT JOINed to it so that a day with nothing shows 0 |
| **Calendar table** | A permanent table with one row per day and facts about it (weekday, holiday); a stored date spine, also called a date dimension |
| **Real zero / unknown** | A day without data can mean nothing happened (0) or nothing was recorded (unknown); a report must say which |
| **UTC** | Coordinated Universal Time, the world's reference clock; it never changes for summer |
| **Time zone** | A region that keeps the same clock, named like America/Sao_Paulo in the time zone database |
| **Offset** | How far a clock is from UTC at a given moment, such as -03:00; for one place it can change with summer time |
| **timestamptz** | PostgreSQL's type for a moment: stored in UTC, shown on the session's clock |
| **timestamp (without time zone)** | A wall-clock reading that does not say which clock; Olist's order times |
| **AT TIME ZONE** | moment AT TIME ZONE zone gives the wall-clock reading there; wall clock AT TIME ZONE zone gives the moment |
| **Half-open range** | [start, end): the start included, the end not; a day from its midnight up to the next one |
| **Daylight saving time (DST)** | Moving the clocks an hour forward in summer and back in autumn; Brazil stopped in 2019 |
| **Time zone database (tz database)** | The public list of every clock change of every region, kept by IANA and copied into operating systems |
| **POSIX-style zone** | A time zone written as a text such as '-03:00' or 'UTC-3', whose sign means the opposite: east of UTC |
| **Range join** | A join whose condition is a range, such as "between the click and ten minutes later" |
| **Semi-join** | A join that keeps each left row at most once, however many partners it has; EXISTS in WHERE |
| **As-of join** | For each row, the latest row of another table at or before its time |
| **LATERAL** | A subquery in FROM that may use the columns of the tables before it, so it runs once per row |
| **Channel** | Where a visit came from: search, ads, social, email, direct |
| **Attribution** | Deciding which channel gets the credit for a sale |
| **First touch / last touch** | Giving the credit to the channel of the first visit / of the visit that ended in the sale |
| **Last non-direct touch** | Giving the credit to the latest visit before the sale that did not come in directly |
| **Lookback window** | How far back before a sale the touches are counted, such as 30 days |

### Common mistakes

- Reporting `GROUP BY day` as a daily series: the days with nothing are missing, not 0 (634 rows instead of 774 days).
- Taking the ends of the spine from `min()` and `max()` of the data, which cuts off empty days at the edges.
- Writing 0 for a day that is unknown (a broken counter) without a mark.
- Dividing by the rows (`avg()`) when the missing days are real zeros (18,942.7 instead of 18,476.9 events a day), or using LAG and ROWS on data with gaps.
- Taking the day of a moment on the UTC clock (`event_time::date` in a UTC session): 19.5% of our events land on the wrong day, and the outage day 16 May shows 4,008 events.
- Assuming that two cities are always the same number of hours apart (Sao Paulo and Manaus: 2 hours in January 2018, 1 hour in July).
- Converting with a fixed offset (`+ interval '3 hours'`) instead of a named zone: 28,953 Olist orders one hour off.
- Writing `AT TIME ZONE '-03:00'`, which means 3 hours east of UTC.
- Trusting that every local midnight exists and every day has 24 hours.
- Counting the rows of a range join as clicks: 52,471 pairs for 52,161 page views.
- Forgetting the key (same visitor) in a range join: 4,280,787 pairs.
- Hiding the indexed column inside arithmetic (`v.event_time + interval ...`) so that the index answers only one end of the range.
- Putting EXISTS inside `count(*) FILTER (...)` over millions of rows, where it runs once per row.
- Not saying which ends of a time window are included.
- Presenting one attribution rule as "the truth", or reading credit as cause.

### Read more

- PostgreSQL docs, [*Date/Time Types*](https://www.postgresql.org/docs/current/datatype-datetime.html): section 8.5.3, time zones, and the warning about the sign of POSIX-style zones.
- PostgreSQL docs, [*Date/Time Functions and Operators*](https://www.postgresql.org/docs/current/functions-datetime.html): `AT TIME ZONE` in both directions.
- PostgreSQL docs, [*Handling of Invalid or Ambiguous Timestamps*](https://www.postgresql.org/docs/current/datetime-invalid-input.html): what happens to the skipped and the doubled hour.
- PostgreSQL docs, [*Set Returning Functions*](https://www.postgresql.org/docs/current/functions-srf.html): `generate_series`, with and without a time zone.
- PostgreSQL docs, [*Table Expressions*](https://www.postgresql.org/docs/current/queries-table-expressions.html): look for "LATERAL Subqueries".
- IANA, [*Time Zone Database*](https://www.iana.org/time-zones), and its file for South America, [*southamerica*](https://data.iana.org/time-zones/tzdb/southamerica): search for "Brazil" to read the history of every clock change, the decree of 2019 included.
- DuckDB docs, [*AS OF Join*](https://duckdb.org/docs/stable/guides/sql_features/asof_join): an as-of join built into the language.

## Practice

Everything runs in one **terminal** (the text window where you type commands), in the project folder: `cd ~/orbit`, with the database running (`docker compose -f infra/docker-compose.yml ps` says `healthy`). No graphics card is needed.

The SQL of this iteration is in the folder [`sql/045-time-dates-and-missing-days/`](../../sql/045-time-dates-and-missing-days/). Every file starts with a comment that says how to run it, what it does, and the words it uses. They all run the same way: **psql** (PostgreSQL's tool for SQL) inside the container reads the file from this computer:

```bash
docker exec -i orbit-postgres psql -U orbit -d orbit < sql/045-time-dates-and-missing-days/FILE.sql
```

(`docker exec -i` runs a command inside the container `orbit-postgres` and passes it the file after `<`; `-U orbit` is the user, `-d orbit` the database.) The five practice files only read. Nothing in this iteration changes the database, so there is nothing to undo.

### 1. Make sure the visits are there (1 min)

Most of this practice reads the table `events`, the made-up visits. Your database has it only if you ran the visit generator in 'Product metrics: active users, retention, churn'. Check:

```bash
docker exec -i orbit-postgres psql -U orbit -d orbit -c "SELECT to_regclass('events')"
```

(`to_regclass('events')` gives the table's name if it exists, and an empty value if it does not.) If it is empty, make the table now: it takes about 45 seconds, and gives everyone exactly the same 2,254,178 rows, because the generator uses a fixed **seed** (the starting number of its random numbers). It also adds about 500 MB to the database; `DROP TABLE events;` removes it.

```bash
uv run python -m orbit.data.visits
```

Step 4 (summer time) reads only the real orders and works without it.

### 2. The date spine (2 min)

```bash
docker exec -i orbit-postgres psql -U orbit -d orbit < sql/045-time-dates-and-missing-days/01_date_spine.sql
```

[`01_date_spine.sql`](../../sql/045-time-dates-and-missing-days/01_date_spine.sql) (a **date spine** is a complete list of days to which the counts are LEFT JOINed) prints the orders per day with `GROUP BY` alone (634 rows) and on a spine (774 days, 140 with 0), two weeks of October 2016, the grid of July 2018 times the 27 states (837 cells, 218 with 0), Roraima's 188 empty days, the events of 12 to 20 May with 16 May as 0, the average over 119 rows and over 122 days, and LAG with and without the spine:

```
    day     | dau  | row_before_with_spine | row_before_without_spine
 2018-05-15 | 4558 |                  4743 |                     4743
 2018-05-16 |    0 |                  4558 |
 2018-05-17 | 4283 |                     0 |                     4558
```

Read the first query's three steps: counts, spine, LEFT JOIN with `COALESCE`.

### 3. One moment, several clocks (2 min)

```bash
docker exec -i orbit-postgres psql -U orbit -d orbit < sql/045-time-dates-and-missing-days/02_time_zones.sql
```

[`02_time_zones.sql`](../../sql/045-time-dates-and-missing-days/02_time_zones.sql) shows event 10017 on the **UTC** clock (the world's reference clock), on Sao Paulo's and on Manaus' (Monday, Monday, Sunday), the events per day by UTC date and by shop date (look for 16 May: 0 against 4,008, and 1 August), the 439,240 events that change their date, the 1,947 events of the western states whose own date differs from the shop's, the busiest hour of the visitors from Amazonas on two clocks (21 and 22), and one shop day counted twice: by turning every moment into a date, and by turning the day into a **range** of moments (`>=` midnight, `<` the next midnight). Both say 21,133.

### 4. Summer time in the Olist years (2 min)

```bash
docker exec -i orbit-postgres psql -U orbit -d orbit < sql/045-time-dates-and-missing-days/03_daylight_saving.sql
```

[`03_daylight_saving.sql`](../../sql/045-time-dates-and-missing-days/03_daylight_saving.sql) (**summer time**, or daylight saving time, put Sao Paulo at UTC-2 from October to February until 2019) prints Sao Paulo and Manaus at 15:00 UTC on three dates (2 hours apart, then 1, then 1), every change of Sao Paulo's clock from 2016 to 2026 as the server's time zone database knows them (seven, the last on 17 February 2019), the 28,953 orders on summer time and the 1,779 that a fixed 3-hour shift puts on another UTC date, the sign trap (`'-03:00'` gives 09:00 UTC), the night without 00:00 (15 October 2017), the 13 orders of the doubled hour, and a spine of shop days as ranges: one day of 23 hours, one of 25. Its last query shows `generate_series` with a time zone stuck at 01:00 after the missing midnight:

```
         moment         |     shop_clock
 2017-10-14 03:00:00+00 | 2017-10-14 00:00:00
 2017-10-15 03:00:00+00 | 2017-10-15 01:00:00
 2017-10-16 03:00:00+00 | 2017-10-16 01:00:00
```

### 5. Joins on time, and the credit for a sale (2 min)

```bash
docker exec -i orbit-postgres psql -U orbit -d orbit < sql/045-time-dates-and-missing-days/04_range_join.sql
docker exec -i orbit-postgres psql -U orbit -d orbit < sql/045-time-dates-and-missing-days/05_as_of_and_attribution.sql
```

[`04_range_join.sql`](../../sql/045-time-dates-and-missing-days/04_range_join.sql) answers "paid within ten minutes of the click?" (a **range join**: a join on "between the click and ten minutes later") for one buyer, then for all page views with **EXISTS** (52,161), with a JOIN (52,471 pairs: the **fan-out**, a row repeated once per partner, and the buyer who paid two orders at the same second), without the visitor (4,280,787 pairs), and the other way round (22,477 of 25,442 payments). Its part 5 only **EXPLAINs** (plans without running) the two ways of writing the time condition: compare the lines `Index Cond`, one end of the range against both.

[`05_as_of_and_attribution.sql`](../../sql/045-time-dates-and-missing-days/05_as_of_and_attribution.sql) shows the buyer from Minas Gerais (social first, search last), the **as-of join** (the latest row at or before a moment) with LATERAL and with a join plus DISTINCT ON (187,580 pairs, the same 23,817 answers), the table of theory part 6, and how far apart first touch and payment are.

### 6. The report, the tests, the timings and the library (1 min)

```bash
uv run python -m orbit.data.shop_time --attribution
uv run pytest tests/test_shop_time.py
uv run python -m orbit.data.question_library
```

The first command runs the module of this iteration, [`src/orbit/data/shop_time.py`](../../src/orbit/data/shop_time.py). Read the text at its top. It prints the daily report of 12 to 20 May 2018 on a date spine, with the real orders, the events and the visitors of every day, and a note on the outage day; then the sales of every channel under the three rules:

```
day         weekday    orders   events  visitors  note
2018-05-15  Tue           352   20,461     4,558
2018-05-16  Wed           357        0         0  tracking outage
2018-05-17  Thu           228   18,916     4,283
```

`--first 2018-07-01 --last 2018-07-07` chooses other days. The module's small Python functions do the calculations of this page on lists: `local_day` and `state_day` (the date on a clock), `wall_clock_to_utc` (PostgreSQL's rule for the odd hours), `day_range` (a day as a half-open range of moments), `date_spine` and `fill_missing_days`, `paid_within` (the ten-minute window, with a binary search per visitor), `as_of`, and `attribute` with the three rules.

The second command runs its 20 tests, [`tests/test_shop_time.py`](../../tests/test_shop_time.py), in under a second: event 10017 on Monday in Sao Paulo and Sunday in Manaus, days of 23, 24 and 25 hours, a spine with a 0 in it, the ends of the window (10:00 later counts, 10:01 does not, the same second does not, two payments count once), the three rules on the buyer from Minas Gerais, and, with the database, that `wall_clock_to_utc` gives the same moments as PostgreSQL for the skipped and the doubled hour.

The last command checks the **question library** of the phase (every question about the shop in plain English, next to its checked query). This iteration adds twelve entries in [`library.sql`](../../sql/045-time-dates-and-missing-days/library.sql), from `daily_orders_including_days_without` to `attribution_first_and_last_touch_by_channel`; seven of them read `events`.

If you have two more minutes, measure the ways of writing the queries on your own server:

```bash
uv run python sql/045-time-dates-and-missing-days/time_queries.py
```

[`time_queries.py`](../../sql/045-time-dates-and-missing-days/time_queries.py) runs each way once to warm up and then 5 times, prints the medians, checks that the two ways of each pair give the same answer, and runs the hidden-column join with a 60-second limit (`statement_timeout`). Ours, in its second run:

```
  shop day: every moment turned into a date        385.0 ms   answer 21,133
  shop day: the day turned into a range              2.2 ms   answer 21,133
  paid within 10 min: EXISTS in WHERE              293.4 ms   answer 52,161
  paid within 10 min: EXISTS inside FILTER       11363.7 ms   answer 52,161  (3 runs)
  paid within 10 min: JOIN, count DISTINCT         272.4 ms   answer 52,161
  visitor forgotten: v.event_time alone            482.9 ms   answer 4,280,787
  as-of: LATERAL ... ORDER BY ... LIMIT 1          408.5 ms   answer 23,817
  as-of: JOIN, then DISTINCT ON                    318.5 ms   answer 23,817
  visitor forgotten: v.event_time inside a sum stopped after 60.0 s (QueryCanceled)
```

In the first run, the FILTER way took 16,249.8 ms and the others were within 20% of these: others use the server too.

### What you built

- Five SQL files: date spines and grids, one moment on several clocks, summer time in the Olist years, the range join, the as-of join and attribution: [`sql/045-time-dates-and-missing-days/`](../../sql/045-time-dates-and-missing-days/)
- The module `shop_time`: the daily report on a date spine with the outage days marked, attribution per channel, and the same calculations in plain Python: [`src/orbit/data/shop_time.py`](../../src/orbit/data/shop_time.py)
- Its tests, which need no database except the two that compare with PostgreSQL: [`tests/test_shop_time.py`](../../tests/test_shop_time.py)
- Twelve questions with their checked queries for the question library: [`library.sql`](../../sql/045-time-dates-and-missing-days/library.sql)
- A script that times the ways of writing the queries: [`time_queries.py`](../../sql/045-time-dates-and-missing-days/time_queries.py)

**For the assistant:** a daily series is built on a date spine from the period's first to its last day, with 0 and a mark for unknown days (16 May, 3 and 4 July 2018 in `events`). A day is a day on Brasilia's clock unless the question asks for the visitor's own clock (`STATE_TIME_ZONES` in `visits.py`). Olist's times are wall-clock readings on Brasilia time; convert them with the named zone `America/Sao_Paulo`, never with a fixed offset. "Within N minutes" means later than the first event and at most N minutes later, for the same visitor, counted with EXISTS. Attribution states its rule.

## Quiz after

These questions are about what you built and saw. Write your answer on the **Your answer** line under each question. Answer all 10 first, and only then check them in [Answers: quiz after](#answers-quiz-after) at the end of this page.

Reminder: a **date spine** is a complete list of days to which the counts are LEFT JOINed; **UTC** is the world's reference clock; a **time zone** is a region with one clock, such as America/Sao_Paulo; **summer time** (daylight saving time) moved Sao Paulo's clocks an hour forward from October to February until 2019; a **range join** joins on a range of time; **EXISTS** is true when a subquery finds at least one row; an **as-of join** finds the latest row at or before a moment; **attribution** decides which channel (where a visit came from) gets the credit for a sale.

**1.** For the Olist orders, `GROUP BY day` gives 634 rows, and the spine from the first to the last day gives 774. What are the other 140?

- A. Days on which no order was placed: GROUP BY makes rows only from the data, so they were missing instead of 0
- B. Days whose orders were canceled
- C. Duplicates that the spine adds
- D. Days of summer time

**Your answer:**

**2.** The average events per day is 18,942.7 from the `GROUP BY` rows and 18,476.9 on the spine. Which is right if the question is "events per day of the period", and why do they differ?

- A. 18,942.7, because days without events should not count
- B. 18,476.9 for the period's 122 days; avg() over the GROUP BY divides by the 119 rows and leaves out the 3 days without events (which are unknown, so say so next to the number)
- C. Both; the difference is rounding
- D. Neither; an average of counts has no meaning

**Your answer:**

**3.** Counted by UTC date, the outage day 16 May shows 4,008 events; counted by the shop's date, 0. Where do the 4,008 come from?

- A. From events that the generator forgot to delete
- B. From the evening of 15 May in Sao Paulo: the UTC day of 16 May starts at 21:00 on 15 May on the shop's clock
- C. From visitors in Manaus, whose clock is one hour behind
- D. From the payments of the real orders of 16 May

**Your answer:**

**4.** Event 10017 is on Monday 2 April on Sao Paulo's clock and on Sunday 1 April on Manaus' clock. Which day is right?

- A. Monday, because the shop is in Sao Paulo
- B. Sunday, because the visitor was in Manaus
- C. Both are right; the question decides: the shop's daily report uses the shop's clock for everyone, a question about the visitors' habits uses each visitor's own clock, and the choice is written down
- D. Neither; only the UTC date is right

**Your answer:**

**5.** At 15:00 UTC, Sao Paulo was 2 hours ahead of Manaus on 15 January 2018, but 1 hour ahead on 15 July 2018 and on 15 January 2026. Why?

- A. The time zone database has an error for 2018
- B. Manaus moved to another time zone in 2019
- C. Sao Paulo moved its clocks back in July
- D. In January 2018 Sao Paulo was on summer time (UTC-2), and Manaus has had none since 1994; Brazil ended summer time in 2019, so in January 2026 Sao Paulo is at UTC-3

**Your answer:**

**6.** Adding a fixed 3 hours to every Olist order time puts 28,953 orders one hour off from UTC. What is the right way?

- A. Add 2 hours instead
- B. Store the orders without a time zone and never convert them
- C. Use the named zone, `order_purchase_timestamp AT TIME ZONE 'America/Sao_Paulo'`, which looks up in the time zone database the offset that held on each date
- D. Write `AT TIME ZONE '-03:00'`

**Your answer:**

**7.** `timestamp '2018-07-15 12:00' AT TIME ZONE '-03:00'` gave 09:00 UTC, not 15:00. Why?

- A. A time zone written as a text like '-03:00' is a POSIX-style zone, whose sign means the opposite: 3 hours east of (ahead of) UTC
- B. July 2018 was summer time
- C. PostgreSQL rounds offsets to whole hours
- D. The session's time zone was Manaus

**Your answer:**

**8.** "Page views followed by a payment within ten minutes": EXISTS gave 52,161, a JOIN gave 52,471 rows. Why the difference?

- A. EXISTS leaves out the page views of made-up visitors
- B. The JOIN includes payments at the same second as the click
- C. EXISTS stops after ten minutes of running
- D. Fan-out: a page view followed by two payments (two orders paid at the same second) appears twice in the JOIN, while EXISTS keeps each page view once

**Your answer:**

**9.** The join that forgot the visitor was stopped after 60 seconds when written `p.event_time <= v.event_time + interval '10 minutes'`, and took 483 ms when written `v.event_time >= p.event_time - interval '10 minutes'`. Why?

- A. The second gives fewer rows
- B. The first needs more memory
- C. In the second, the indexed column v.event_time stands alone, so the index answers both ends of the range; in the first it is hidden inside a sum, so the index answers only "earlier than the payment" and every earlier event is checked
- D. The second ran after the first and found the table in memory

**Your answer:**

**10.** The channel "direct" gets 3,583 sales under first touch and 8,530 under last touch. What does that tell you?

- A. People often find the shop first through another channel (search, ads, social) and come back later by typing its address; last touch gives the credit to that returning visit. In our data the generator builds this pattern in
- B. Direct visits are counted twice under last touch
- C. Last touch is wrong and first touch is right
- D. Direct visitors spend more money

**Your answer:**

**Done?** Check yourself in [Answers: quiz after](#answers-quiz-after).

## Interview questions

After this iteration you can answer these. Pick two, say your answer out loud in under 2 minutes, then compare with the [model answers](#answers-interview-questions) at the end of this page.

A few words appear in almost every question:

- **Date spine:** a complete list of days, made with `generate_series` or kept as a calendar table, to which the data is LEFT JOINed.
- **UTC and time zone:** the world's reference clock, and a region with one clock (America/Sao_Paulo). **timestamptz** is a moment stored in UTC.
- **Range join:** a join on a range of values, such as "between the click and ten minutes later". **As-of join:** for each row, the latest row of another table at or before its time.
- **Attribution:** deciding which channel (where a visit came from) gets the credit for a sale.

### Data engineering

**1. Report daily orders, including the days that had none.**

*Think of where the list of days comes from, how the counts meet it, what 0 means, and the ends of the period.*

**2. Your events are stored in UTC. Report daily active users by the local day of the business, and of each user. What goes wrong?**

*Think of the two directions of AT TIME ZONE, the evening that moves to the next day, summer time, and indexes.*

**3. Find the users who did A and then B within X minutes, without blowing up the join.**

*Think of the key, the window's ends, EXISTS against JOIN, and how to write the time condition for the index.*

**4. What is an as-of join? How do you write one, and a range join, in a database that has no ASOF JOIN?**

*Think of "the latest at or before", LATERAL with LIMIT 1, a join with a pick, and window functions.*

**5. Write first-touch and last-touch attribution by channel. Which one is right?**

*Think of one row per sale with its touches, a lookback window, where the data starts, and credit against cause.*

### From the question banks

The folder [questions/](../../questions/) holds three lists of interview questions, with an estimate of how often each one is asked: **AI** (AI engineering), **DE** (data engineering) and **ML** (machine learning engineering). The number is the question's number in its list. This iteration prepares you for the questions below. Ask yourself each one. The last column says where on this page the answer is.

| Bank | Question | Where the answer is |
|---|---|---|
| DE 23 | Find the users who did A and then B within X minutes, without the join exploding | [Interview question 3](#answers-interview-questions), [Theory, part 4](#4-a-range-join-did-the-visitor-pay-within-ten-minutes-of-the-click), [Practice, step 5](#5-joins-on-time-and-the-credit-for-a-sale-2-min) |
| DE 33 | Build a date spine so that missing days show 0 | [Interview question 1](#answers-interview-questions), [Theory, part 1](#1-a-day-with-nothing-in-it-the-date-spine), [Practice, step 2](#2-the-date-spine-2-min) |
| DE 44 | Compute first-touch and last-touch attribution | [Interview question 5](#answers-interview-questions), [Theory, part 6](#6-attribution-who-gets-the-credit-for-a-sale), [Practice, step 5](#5-joins-on-time-and-the-credit-for-a-sale-2-min) |
| DE 56 | Turn UTC moments into the local day | [Interview question 2](#answers-interview-questions), [Theory, parts 2 and 3](#2-utc-time-zones-and-on-which-clock-a-day-starts), [Practice, steps 3 and 4](#3-one-moment-several-clocks-2-min) |
| DE 57 | Write an as-of join or a range join | [Interview questions 3 and 4](#answers-interview-questions), [Theory, parts 4 and 5](#5-an-as-of-join-the-latest-row-at-or-before-a-moment) |

## Finish

1. Add a row for this iteration to the [progress table](../README.md#progress), with your two quiz scores and the date, for example:

```
| 045 | [Time, dates and missing days](phase-04-analytics-sql/045-time-dates-and-missing-days.md) | Build | 6/10 | 9/10 | 2027-02-06 |
```

2. Add what you measured to the [scoreboard](../../docs/scoreboard.md), with your own numbers from `time_queries.py` (practice step 6; put the next free number in the first column):

```
| N | 045 · Time, dates and missing days | Events of one shop day: the day as a range of moments against every moment turned into a date, 2,254,178 events, median of 5 runs | 2.2 ms against 385.0 ms | none yet | `uv run python sql/045-time-dates-and-missing-days/time_queries.py` |
| N+1 | 045 · Time, dates and missing days | Page views paid within 10 minutes (52,161 of 2,094,359): EXISTS in WHERE against EXISTS inside count(*) FILTER, medians of 5 and 3 runs | 293.4 ms against 11,363.7 ms | none yet | `uv run python sql/045-time-dates-and-missing-days/time_queries.py` |
| N+2 | 045 · Time, dates and missing days | Range join that forgot the visitor (4,280,787 pairs): indexed column alone against hidden in a sum, median of 5 runs | 482.9 ms against stopped after 60 s | none yet | `uv run python sql/045-time-dates-and-missing-days/time_queries.py` |
```

3. Update the counts in the README (how many iterations you have finished, how ready you are for each interview, how far the next milestone is):

```bash
uv run python scripts/build_roadmap.py
```

4. Save a snapshot of your work in git (the project's history) and upload it:

```bash
git status
git add -A
git commit -m "Iteration 045: Time, dates and missing days"
git push
```

## Answers

Open each part only after you have answered its questions.

### Answers: quiz before

**1. D.** Taught in 'Window functions: running totals': `ROWS BETWEEN 6 PRECEDING AND CURRENT ROW` counts rows, so the frame is that row and the 6 rows before it, wherever they are on the calendar. On 23 December 2016 it reached back eleven weeks, because the days before had no sales. This iteration's date spine gives every day a row, so 7 rows become 7 days.
*Why not the others:* A: that is what a spine plus ROWS gives, or RANGE with sum ÷ 7; ROWS alone does not add missing days. B: a window frame knows nothing of weeks. C: that would be `RANGE BETWEEN INTERVAL '6 days' PRECEDING AND CURRENT ROW`.

**2. C.** Taught in 'Window functions: comparing rows in time', theory part 5: LAG gives the row before, which is "yesterday" only if every day has a row. On the shop's revenue, the row before 23 December 2016 was 10 October 2016. Here, LAG on 17 May gives 4,558, the visitors of 15 May. On a date spine it gives 0, the value of 16 May.
*Why not the others:* A: LAG gives NULL only on the first row of its partition. B: LAG fills nothing; that is the spine's job. D: LAG does not check the calendar at all, which is the trap.

**3. A.** Taught in 'Product metrics: active users, retention, churn', theory part 1: `event_time` is a `timestamptz`, a moment stored in UTC, and the shop's day is a day on Brasilia time. A visit at 22:00 in Sao Paulo is 01:00 UTC the next day, so `event_time::date` in a UTC session puts it on the wrong day. This iteration measures it: 439,240 events (19.5%) change their date.
*Why not the others:* B: `::date` works on any timestamp; it only takes the date on the session's clock. C: the conversion costs time; it is there for correctness. D: the events are stored in UTC; Manaus is only the clock of some visitors.

**4. C.** Taught in 'Product metrics: active users, retention, churn', theory part 2: "a day without events disappears from a `GROUP BY`, it does not show up as 0". That page pointed to this one to fill such holes, with a date spine.
*Why not the others:* A: a 0 appears only on a spine with `COALESCE`. B: NULL appears only after a LEFT JOIN from a list that has the day. D: nothing copies rows between days.

**5. B.** Taught in 'Review: SQL basics', theory part 3, pattern 2: with two `date` values, PostgreSQL picks the `timestamp with time zone` version of `generate_series`, and then the session's time zone could move a day. Giving the ends as `timestamp` keeps the clock out. This page uses the same habit for every spine, and shows a second trap of the time-zone version: after a missing midnight it stays at 01:00.
*Why not the others:* A: it accepts dates; the trouble is the type it picks. C: the type does not change the number of rows. D: `::date` works on all three types.

**6. C.** Taught in 'Duplicates and upserts': `DISTINCT ON (x)` keeps the first row of every value of x, in the order of `ORDER BY`, which must start with the same columns. Sorted by `visitor_id, event_time`, the first row of each visitor is their earliest event: its channel is the visitor's **first touch**.
*Why not the others:* A: DISTINCT ON keeps one row per value. B: it keeps the first, not the last; for the latest you sort with `event_time DESC`. D: the brackets name `visitor_id`, not `channel`.

**7. D.** Taught in 'Indexes and query plans', theory part on why an index is not used: an index is sorted by the column itself; `date(column)` is a different value for each row, so the index cannot jump to it. A range on the column itself can be served. This page applies the same rule twice: a shop day as a range of moments (2.2 ms against 385 ms), and a range join with the indexed column alone (483 ms against more than 60 s).
*Why not the others:* A: the column is indexed; the function hides it. B: `IN` has the same problem when the function stays. C: the planner reads the whole table instead.

**8. A.** Taught in 'Joins and their traps', theory part 3: a CROSS JOIN has m × n rows, here 3,095 × 71 = 219,745. By accident it is a disaster; on purpose it builds a grid of all combinations, "every state with every month, so that a month with no orders shows a zero". This page builds that grid: 31 days × 27 states = 837 cells.
*Why not the others:* B: stacking is UNION, not a join. C and D: a CROSS JOIN multiplies; it does not keep one side.

**9. D.** Taught in 'Drill: two numbers that add up', theory part 4: on a sorted list, each step of the two pointers rules out one number for good, so at most n − 1 steps: O(n) time, and O(1) memory (two positions). Sorted data makes searches cheap: this page's `paid_within` finds the first payment after a click with a binary search on each visitor's sorted payments, and an index is sorted data inside the database.
*Why not the others:* A: that is brute force. B: the list is already sorted; sorting again is not needed. C: the pointers still have to walk the list.

**10. B.** Taught in 'A client that survives errors', theory part 3: with plain backoff, clients that failed together wait the same times and come back together, again and again: a **thundering herd**. **Jitter** makes each wait random (our `ModelClient` uses full jitter: anywhere between 0 and the backoff limit), so the retries spread over time. Moments that bunch up are a theme of this page too: the evening events that a UTC day moves to the next date all come from the same three hours.
*Why not the others:* A: backoff makes the waits longer, but equal for everyone, so the clients stay in step. C: a timeout decides how long one attempt waits; it does not separate the clients. D: a fixed wait keeps them in step even more, and hits the server more often.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress).

Now go back up and read the [theory](#theory).

### Answers: quiz after

**1. A.** A `GROUP BY` can only make rows from the data; a day with no order has no row. The spine is made without looking at the data (`generate_series` from 4 September 2016 to 17 October 2018), so it has every day, and `COALESCE` writes 0 where the LEFT JOIN found nothing: 140 days, most of them in late 2016 and in September and October 2018.
*Why not the others:* B: canceled orders are rows like the others and are counted. C: a LEFT JOIN from a list of unique days cannot repeat a day. D: summer time changes the clock, not the number of days.

**2. B.** The period has 122 days. `avg()` over the GROUP BY divides by the 119 rows it has, so the three outage days do not count, and the average looks 2.5% higher. On the spine they count as 0. Because these zeros are unknown (the tracking was broken), the honest report gives the number with a note, or leaves those days out on purpose and says so.
*Why not the others:* A: leaving them out may be a choice, but then it must be said, not happen by accident. C: 465.8 events a day is not rounding. D: an average of daily counts is a normal number; it needs the right bottom.

**3. B.** The UTC day of 16 May runs from 00:00 to 24:00 UTC, which is from 21:00 on 15 May to 21:00 on 16 May in Sao Paulo (UTC-3). The events of 15 May's evening land in it. The same way, 1 August appears with 5,253 events from 31 July's evening. A UTC day half hides the outage.
*Why not the others:* A: on the shop's clock the day has exactly 0 events. C: Manaus' evening is 22:00 to midnight on the shop's clock, which is still the shop's 15 May. D: the payments of 16 May were deleted with all the other events of that day.

**4. C.** Both dates are correct readings of one moment, 03:20:41 UTC. The shop's report must use one clock for everyone, or two reports disagree; a question about how people behave in their own day uses their own clock. Saying which one you use is part of the answer.
*Why not the others:* A: for the shop's report yes, but not for every question. B: for the visitor's habits yes, but not for the shop's daily total. D: UTC is the storage, not the business's day; it puts Sao Paulo's evening on the next day.

**5. D.** From 15 October 2017 to 18 February 2018 Sao Paulo was on summer time, UTC-2; Manaus stayed at UTC-4, as it has since 1994. In July 2018 both were on standard time, UTC-3 and UTC-4. Brazil ended summer time with a decree of 25 April 2019, so January 2026 looks like July.
*Why not the others:* A: the database lists exactly these changes. B: Manaus has been at UTC-4 the whole time. C: in July Sao Paulo was on its normal time; the change happened in February.

**6. C.** A named zone carries the history of its clock: the database looks up the offset valid at each reading, -02:00 in the summer months and -03:00 in the others. A fixed offset is right only for the dates on which it happened to be in force.
*Why not the others:* A: 2 hours would make the other 70,488 orders wrong. B: a naive time cannot be compared with moments, such as the payment events in UTC. D: that is the sign trap: 3 hours east of UTC.

**7. A.** PostgreSQL reads a text like '-03:00' or 'UTC-3' as a POSIX-style zone, where a positive number means west of Greenwich, the opposite of the ISO 8601 offsets in dates. So '-03:00' is 3 hours ahead of UTC, and 12:00 there is 09:00 UTC. Use a zone name, or `INTERVAL '-03:00'`, which gave 15:00 UTC.
*Why not the others:* B: there was no summer time in July 2018, and a fixed text offset ignores summer time anyway. C: nothing was rounded. D: the session's zone does not change this conversion; we set it to UTC.

**8. D.** A JOIN makes one row per pair of partners. One buyer paid two orders at the same second (Olist splits a basket with two sellers), so each page view before that meets two payments: 52,471 pairs for 52,161 page views. EXISTS asks "is there at least one?" and keeps each page view once, like `count(DISTINCT v.event_id)`.
*Why not the others:* A: both count every visitor. B: both use the same condition, `p.event_time > v.event_time`. C: EXISTS has no time limit; it stops at the first partner it finds.

**9. C.** An index is sorted by `event_time`. In `v.event_time >= p.event_time - interval '10 minutes' AND v.event_time < p.event_time` the plan shows both ends in `Index Cond`, so the index reads exactly the ten minutes before each payment. In `p.event_time <= v.event_time + interval '10 minutes'` the column is inside arithmetic, the index answers only `event_time < p.event_time`, and for each of the 25,442 payments every earlier event is read and checked.
*Why not the others:* A: the two give the same rows; only one finished. B: the slow one is slow because of the rows it reads, not memory. D: the fast one was also fast when it ran first, and the slow one did not finish in 60 seconds.

**10. A.** In our data a visitor's first visit comes mostly from search and ads, and later visits mostly direct and from e-mail (the generator's settings), so first touch credits the channels that bring new people, and last touch credits the returning visit that paid. Every column of the table adds up to 25,442: the rule only moves the credit.
*Why not the others:* B: each sale is given to exactly one channel under each rule. C: no rule is "right"; each answers a different question, and none measures what a channel adds. D: the table counts sales; it says nothing about the money per visitor.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress) next to your quiz-before score.

Next: the [interview questions](#interview-questions).

### Answers: interview questions

Read these only after you have answered out loud. The words in **bold** are the proper technical terms: use them in a real interview. The plain explanation next to each one is for you, so you understand what you are saying.

#### 1. Report daily orders, including the days that had none.

Say the trap first: "a `GROUP BY` has no row for a day without orders, so I build a **date spine** and LEFT JOIN the counts to it."

```sql
WITH daily AS (
    SELECT order_purchase_timestamp::date AS day, count(*) AS orders
    FROM orders
    WHERE order_purchase_timestamp >= :first
      AND order_purchase_timestamp <  :last + interval '1 day'
    GROUP BY 1
)
SELECT g.d::date AS day, COALESCE(d.orders, 0) AS orders
FROM generate_series(:first::timestamp, :last::timestamp, interval '1 day') AS g(d)
LEFT JOIN daily AS d ON d.day = g.d::date
ORDER BY day;
```

- The ends come from the question (the report's period), not from `min/max` of the data, which would cut empty days at the edges. Give them as `timestamp` so the session's time zone cannot move a day. In a warehouse, join a **calendar table** instead of generating the days.
- Per group (state, channel): CROSS JOIN the spine with the list of groups, then LEFT JOIN. Our July 2018: 837 cells, 619 rows from GROUP BY, 218 zeros.
- Count only rows of the right side (`count(o.order_id)`, not `count(*)`) if you join the raw table instead of pre-counted rows: `count(*)` would give 1 for an empty day.
- Say what 0 means: no orders, or no data. Mark unknown days. Our shop: 774 days, 140 without orders; the visits have three outage days that show 0 with a mark.
- The **day** is a day on the business's clock: Olist's times are already on Brasilia time; UTC moments need `AT TIME ZONE` first (question 2).
- Once every day has a row, LAG and `ROWS` frames are correct.

#### 2. Your events are stored in UTC. Report daily active users by the local day of the business, and of each user. What goes wrong?

- Store moments as **timestamptz** (UTC inside). The business day: `(event_time AT TIME ZONE 'America/Sao_Paulo')::date`. The user's day: join each user's zone name and use `AT TIME ZONE u.zone`. Write down which one a metric uses.
- What goes wrong with UTC days: every event from 21:00 to midnight in Sao Paulo moves to the next day; in our data 19.5% of the events, and the outage day showed 4,008 events instead of 0. Weekdays move too: the same event was Monday in Sao Paulo and Sunday in Manaus.
- **Summer time:** an offset is not a constant. Sao Paulo was UTC-2 in the summers until 2019 and UTC-3 otherwise; Manaus had none. Use named zones, never `+ interval '3 hours'` (28,953 Olist orders one hour off). Beware `AT TIME ZONE '-03:00'`, a POSIX name, which means UTC+3.
- **Odd hours:** a skipped hour (00:00 to 01:00 on 15 October 2017) and a doubled one (23:00 on 17 February 2018). Know your tool's rule: PostgreSQL takes the offset after the change for a doubled hour, Python's default the one before. Days can last 23 or 25 hours.
- **Speed:** to filter one local day, turn the day into a UTC range (`>= local midnight AT TIME ZONE zone AND < next midnight AT TIME ZONE zone`), so the index on the moment is used: 2.2 ms against 385 ms on our 2.25 million events.
- Keep the tz database updated: rules change by decree.

#### 3. Find the users who did A and then B within X minutes, without blowing up the join.

```sql
SELECT count(DISTINCT a.user_id)
FROM events AS a
WHERE a.event_type = 'A'
  AND EXISTS (SELECT 1 FROM events AS b
              WHERE b.user_id = a.user_id                       -- the key
                AND b.event_type = 'B'
                AND b.event_time >  a.event_time                -- then
                AND b.event_time <= a.event_time + interval '10 minutes');
```

- Clarify the window's ends (strictly after? exactly X counts?) and whether the unit is the user, the A event or the session.
- **The key** (`user_id`) is what keeps a range join small; without it our join made 4,280,787 pairs instead of 52,471.
- **EXISTS** is a semi-join: each A once, no fan-out (52,161 page views against 52,471 JOIN rows). With a JOIN, count DISTINCT.
- **Index on (user_id, event_time)**, and the indexed column alone on one side of the comparison. With `v.event_time` hidden in `+ interval`, our join did not finish in 60 seconds; written the other way, 483 ms.
- Put EXISTS in WHERE: inside `count(*) FILTER (...)` it ran once per row, 11.4 s against 293 ms.
- On huge data: a window function avoids the join: `lead(event_time) OVER (PARTITION BY user_id ORDER BY event_time)` restricted to A and B events, then check that the next B comes within X; or bucket the time to join only neighbouring buckets.

#### 4. What is an as-of join? How do you write one, and a range join, in a database that has no ASOF JOIN?

- **As-of join:** for each row, the latest row of another table at or before its time: the exchange rate at payment time, the price on the label when you paid, the last non-direct visit before a sale.
- In PostgreSQL: `LEFT JOIN LATERAL (SELECT ... WHERE key = outer.key AND time <= outer.time ORDER BY time DESC LIMIT 1) ON true`, with an index on `(key, time)`: one short backwards search per row. Our 25,442 payments: 409 ms.
- Or join all earlier rows and keep the latest with `DISTINCT ON` or `ROW_NUMBER() ... = 1`: our 187,580 pairs, 319 ms; it grows with the pairs.
- Or with a window function: put both tables into one sorted stream (UNION ALL) and carry the last value forward.
- Or a **validity range**: store each version with `valid_from` and `valid_to` and range-join on `t >= valid_from AND t < valid_to` (a half-open range, so no moment falls in two versions). Warehouses keep history this way.
- Built in elsewhere: DuckDB's `ASOF JOIN`, pandas `merge_asof`.
- **Range join** in general: equality on a key first, then the range, written so the index can serve both ends.

#### 5. Write first-touch and last-touch attribution by channel. Which one is right?

- Build one row per sale with its touches: first touch = the channel of the user's earliest event (`DISTINCT ON (user) ... ORDER BY user, time`, or LATERAL with `LIMIT 1`); last touch = the channel of the session that converted, or the latest touch at or before the sale (an as-of join); last non-direct = the latest touch whose channel is not direct.
- Then count sales and sum money per channel for each rule. Every rule gives out each sale once, so each column adds up to the total (our 25,442 sales, 4,267,412.42 in money).
- Our numbers: direct 3,583 sales under first touch, 8,530 under last touch; search 9,209 against 6,132. First touch credits the channels that bring people; last touch the one that closes.
- Say the edges: a **lookback window** (only touches in the last 30 days); data that starts at a date makes early "first touches" wrong; repeated sales by the same person (first touch once, or per sale?); touches after the sale do not count.
- **None is right**: they share out credit by a rule; none measures what a channel **adds**. Mention linear, time-decay, position-based and data-driven models, and that the real answer comes from an experiment with a holdout group (people who are not shown the channel).

---

<!-- nav:start -->
**Previous:** [044 · Sessions, streaks and overlaps](044-sessions-streaks-and-overlaps.md) · **Next:** [046 · Messy data in SQL](046-messy-data-in-sql.md) · [Phase 04: Questions in SQL](README.md) · [Roadmap](../../ROADMAP.md)

**Next milestone:** *A model learns with ten lines of math that you wrote yourself.* (Gradient descent by hand, in 9 iterations)
<!-- nav:end -->
