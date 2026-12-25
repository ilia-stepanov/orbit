# 044 · Sessions, streaks and overlaps

`DE` · `Build` · [Phase 04: Questions in SQL](README.md) · 30 minutes

**Goal:** turn the 2,254,178 made-up clicks of the table `events` into visits: a new visit (a **session**) starts after more than thirty quiet minutes, and the query must find exactly the 606,021 sessions that the generator promised. Then find the visitors who came on three days in a row, and the largest number of people on the site at the same moment. Check every answer against a second method and against plain Python, time it, and save the questions in the phase's library.

**You will learn:** what a session is and how to choose the quiet time that ends one; sessionization in two steps (mark the first click of every session, then number the sessions with a running sum); why a 10-minute rule finds more sessions and a 60-minute rule fewer, to the exact number; the "gaps and islands" trick, day minus row number, that finds streaks of days in a row, and a second way with `LAG`; why holes in the data and the end of the data cut streaks; when two intervals of time overlap; the event sweep that finds the most sessions open at the same moment, and why a self-join that does the same gets slow so fast; how to merge overlapping intervals into one, and what the quiet gaps between them tell an engineer on call.

**Words you need first:**

- **SQL and a query:** SQL is the language of databases; a query is a question written in it, `SELECT columns FROM table WHERE condition` ('SELECT and the order of execution').
- **The table `events`:** made-up visits to the shop, one row per click (a page view, a basket, a checkout, a payment), with `visitor_id` and `event_time`, written by `uv run python -m orbit.data.visits` ('Product metrics: active users, retention, churn'). `event_time` is stored in **UTC** (the world's reference clock); the shop's day is a day on Brasilia's clock, read with `AT TIME ZONE 'America/Sao_Paulo'`.
- **Window function:** a calculation that looks at other rows and still keeps every row, written `function(...) OVER (PARTITION BY ... ORDER BY ...)`; `PARTITION BY` splits the rows into groups that do not see each other ('Window functions: ranking').
- **LAG:** `lag(x) OVER (...)` gives x of the row before, NULL when there is none; `lag(x, 2)` looks two rows back ('Window functions: comparing rows in time').
- **Running total and frame:** `sum(x) OVER (ORDER BY t ROWS UNBOUNDED PRECEDING)` adds up x from the first row to this one; the **frame** is the set of rows each row looks at ('Window functions: running totals').
- **ROW_NUMBER:** numbers the rows of each group 1, 2, 3 ... in the order of `ORDER BY` ('Window functions: ranking').
- **CTE:** a named step of a query, `WITH name AS (...)`, which the next steps read like a table ('CTEs, subqueries and views').
- **psql:** PostgreSQL's own tool for typing SQL, which runs inside the database's container.

> **From Olu, engineer on call:** The website team is choosing servers for the next big sale and asks me how many people are on the shop at the same moment at the busiest time. Nobody knows, because our events are single clicks, not visits, and three people count "a visit" three different ways. I also need to know when nobody is on the site, so that I can plan maintenance without kicking shoppers out, and Priya wants to reward shoppers who come three days in a row. Please give us one tested rule for a visit, and answer these three questions with it.

## How to use this page

Everything for this iteration is on this one page. Work from top to bottom, and do not look at the answers before you have answered.

| Step | What you do | Time |
|---|---|---|
| [Quiz before](#quiz-before) | Answer 10 questions about earlier iterations, then check them | 5 min |
| [Theory](#theory) | Read the ideas behind this iteration | 5 min |
| [Practice](#practice) | Look at the quiet time between clicks, cut clicks into sessions, find streaks, find the peak and the quiet hours, check it all | 10 min |
| [Quiz after](#quiz-after) | Answer 10 questions about what you did, then check them | 5 min |
| [Interview questions](#interview-questions) | Answer two out loud, then compare with the model answers | 5 min |
| [Finish](#finish) | Write down your scores and what you measured, and save your work | 2 min |
| [Answers](#answers) | All the answers, at the end of the page | |

## Quiz before

All 10 questions come back to what earlier iterations taught. Most are about the window functions of this phase, which this iteration uses on every line: LAG, running totals and their frames, ROW_NUMBER, and when a window runs. Three come from further back: NULL in a condition, what an index helps with, and why you say the slow solution first in a coding interview. Each one is marked *review* with the iteration it comes from. Write your answer on the **Your answer** line under each question, or run `uv run python scripts/quiz.py 044` to answer by clicking. Answer all 10 first, and only then check them in [Answers: quiz before](#answers-quiz-before) at the end of this page.

A few words used below: a **table** holds data in rows and columns; a **query** is a question written in SQL; **NULL** is the database's mark for "no value here"; a **window function** computes a value for each row from other rows, written with `OVER (...)`, and keeps every row.

**1.** *(review: 'Window functions: comparing rows in time')* You want the time since each visitor's previous click, but only for July, so you write `SELECT ..., event_time - lag(event_time) OVER (PARTITION BY visitor_id ORDER BY event_time) FROM events WHERE event_time >= '2018-07-01'`. What do the first July clicks of visitors who also came in June get?

- A. The time since their last click in June, as wanted
- B. An error: LAG cannot be used together with WHERE
- C. Zero, because there is no earlier July click
- D. NULL: WHERE runs before the window functions, so the June rows never reach LAG; compute LAG over all rows in a CTE, and choose July outside it

**Your answer:**

**2.** *(review: 'Window functions: running totals')* `sum(amount) OVER (ORDER BY day)`, with no frame written, runs over one row per **order**, and many orders share a day. What do the orders of one day get?

- A. A running total that grows order by order
- B. The total of the whole table
- C. All the same value, the total at the end of that day: the default frame is RANGE, which takes the current row together with all its **peers** (rows with the same `day`)
- D. NULL, because ties are not allowed in ORDER BY

**Your answer:**

**3.** *(review: 'Window functions: comparing rows in time')* You want only the clicks that start a new visit, and write `WHERE event_time - lag(event_time) OVER (PARTITION BY visitor_id ORDER BY event_time) > interval '30 minutes'`. (An **interval** is a length of time.) What happens?

- A. It works, and it is the fastest way
- B. PostgreSQL refuses it: window functions are not allowed in WHERE, because WHERE runs before any window exists. Compute the gap in a CTE and filter in the outer query
- C. It returns every row, because the condition is ignored
- D. It works only with `GROUP BY visitor_id`

**Your answer:**

**4.** *(review: 'Window functions: ranking')* One visitor was active on 3, 4 and 7 May. What does `row_number() OVER (ORDER BY d)` give for these three days?

- A. 1, 2, 3: it numbers the rows in order, one after another, whatever dates they hold
- B. 3, 4, 7: the day of the month
- C. 1, 2, 5: it leaves room for the missing days
- D. 1, 1, 2: days close together share a number

**Your answer:**

**5.** *(review: 'Product metrics: active users, retention, churn')* A click was stored as `2018-05-03 01:30` UTC. Brasilia's clock is 3 hours behind UTC. On which shop day does `(event_time AT TIME ZONE 'America/Sao_Paulo')::date` put it?

- A. 2 May 2018: on Brasilia's clock the click happened at 22:30 on 2 May
- B. 3 May 2018, the date stored in the table
- C. 4 May 2018, because the clock moves forward
- D. It depends on the time zone of the computer that runs psql

**Your answer:**

**6.** *(review: 'Duplicates and upserts')* To keep the newest version of each order you number them with `row_number() OVER (PARTITION BY order_id ORDER BY updated_at DESC)` and keep number 1. Two versions of one order have exactly the same `updated_at`. What is the risk, and the fix?

- A. No risk: ROW_NUMBER gives both of them number 1
- B. Either of the two may get number 1, and the choice can change from one run to the next; add a **tie-breaker**, a unique column at the end of ORDER BY
- C. The query fails with an error about duplicates
- D. Both rows are removed

**Your answer:**

**7.** *(review: 'Window functions: comparing rows in time')* A self-join pairs every order with every earlier order of the same seller: a group of n orders makes n × (n − 1) ÷ 2 pairs. How many pairs does a seller with 1,000 orders make?

- A. 999
- B. 1,000
- C. 499,500
- D. 1,000,000

**Your answer:**

**8.** *(review: 'Indexes and query plans')* The table `events` has a **B-tree index** (a sorted list of values that points to the rows) on `(visitor_id, event_time)`. For which work is it most useful?

- A. Counting the events of each device
- B. Finding all payments, `WHERE event_type = 'payment'`
- C. Adding up something over every row of the table
- D. Reading the events of one visitor in time order: the index keeps them sorted by visitor first, and by time inside each visitor

**Your answer:**

**9.** *(review: 'Drill: two numbers that add up')* In a coding interview you say the **brute force** (trying every possibility, for example every pair, which is slow) before the fast solution. Why?

- A. Because interviewers want the slowest solution
- B. Because the brute force is always fast enough on real data
- C. It shows that you understood the task, it is the baseline the better idea must beat, and, being clearly right, it becomes the reference that tests compare the fast version with
- D. Because the fast solution cannot be tested

**Your answer:**

**10.** *(review: 'NULL: the value that is not there')* `CASE WHEN gap > interval '30 minutes' THEN 1 ELSE 0 END` meets a row where `gap` is NULL. What does it give?

- A. 1, because NULL counts as a very long time
- B. 0: `NULL > interval '30 minutes'` is unknown, not true, and CASE takes a branch only when its condition is true, so it goes to ELSE
- C. NULL, because any CASE with a NULL inside gives NULL
- D. An error: CASE cannot compare NULL

**Your answer:**

**Done?** Check yourself in [Answers: quiz before](#answers-quiz-before), then come back and read the theory.

## Theory

How to turn clicks into visits, how to find days in a row, and how to count what overlaps in time. Every new word is explained the first time it appears.

### 1. From clicks to sessions

The table `events` holds single clicks: "visitor X looked at product Y at 21:02:15". People do not think in clicks; they think in **visits**: "she came to the shop on Tuesday evening, looked at three lamps and bought one". A **session** is one such visit: one sitting of one visitor, a run of clicks with no long silence inside. Like one trip to a real shop: you may stop at a shelf for ten minutes, but if you go home and come back after dinner, that is a second trip.

A click log does not say when someone left: there is no "goodbye" click. So the end of a session is a rule: **a session ends when the visitor is quiet for more than a chosen time, the gap.** The usual gap is 30 minutes. Google Analytics, the most used tool for counting website visits, says in its help page *About Analytics sessions*: "By default, a session ends or times out after 30 minutes of user inactivity", and lets each website change it. **Sessionization** is cutting a stream of clicks into sessions by such a rule.

Before choosing a gap, look at the quiet times. A **gap** here is the time between a click and the same visitor's click before it. The table has 2,254,178 clicks of 173,122 visitors, so it has 2,254,178 − 173,122 = 2,081,056 gaps (each visitor's first click has none). `01_gaps_between_clicks.sql` puts them into ranges:

| Quiet time before a click | Gaps | Share |
|---|---|---|
| the same second | 56 | 0.00% |
| under 1 minute | 1,055,102 | 50.70% |
| 1 to 10 minutes | 526,733 | 25.31% |
| 10 to 30 minutes | 66,266 | 3.18% |
| 30 to 60 minutes | 6,069 | 0.29% |
| 1 hour to 1 day | 158,914 | 7.64% |
| more than 1 day | 267,916 | 12.87% |

Two piles and a thin middle: clicks of the same visit (seconds to minutes apart), and returns (hours or days apart). A good gap falls in the thin middle, where moving it changes little. In real logs the middle is rarely this empty, so the choice is a decision that must be written down. (Our visits are made up, and the generator built in pauses of 10 to 25 minutes inside sessions and kept two sessions of one visitor always more than 30 minutes apart, so this picture is cleaner than a real one.)

### 2. Sessionization in two steps

The query works like a teacher who walks along a line of children and puts a flag on every child who stands far from the one in front: then counting flags from the front gives each child their group number.

**Step 1, mark the first click of every session.** With `LAG` (the value of the row before), compute the gap to the visitor's click before, and set a mark `is_new` to 1 when a new session starts: on the visitor's first click (there is no click before, LAG gives NULL) or after a gap of **more than** 30 minutes. Otherwise 0.

**Step 2, number the sessions with a running sum of the marks.** `sum(is_new) OVER (PARTITION BY visitor_id ORDER BY event_time, event_id)` adds up the marks from the visitor's first click to this one. It stays the same inside a session and grows by 1 at every first click: it is the session number. Then `GROUP BY visitor_id, session_no` folds each session into one row, with `min(event_time)` as its start and `max(event_time)` as its end.

The nine clicks of one visitor from the state of Parana, on 2 May 2018 (Brasilia time), from `02_sessions.sql`:

| event_time | event_type | gap | session (10 min) | session (30 min) | session (60 min) |
|---|---|---|---|---|---|
| 10:52:03 | page_view | NULL | 1 | 1 | 1 |
| 10:53:54 | page_view | 00:01:51 | 1 | 1 | 1 |
| 21:02:15 | page_view | 10:08:21 | 2 | 2 | 2 |
| 21:02:35 | page_view | 00:00:20 | 2 | 2 | 2 |
| 21:04:18 | page_view | 00:01:43 | 2 | 2 | 2 |
| 21:39:50 | page_view | 00:35:32 | 3 | 3 | 2 |
| 21:40:02 | add_to_cart | 00:00:12 | 3 | 3 | 2 |
| 21:44:17 | checkout | 00:04:15 | 3 | 3 | 2 |
| 22:01:31 | payment | 00:17:14 | 4 | 3 | 2 |

The same nine clicks are 4, 3 or 2 sessions, depending on the rule. With 30 minutes: a short look in the morning, a look in the evening, and a third visit 35 minutes later, in which she bought. The 17-minute pause before paying (perhaps she went to find her card) splits the purchase from its basket under a 10-minute rule.

Four details decide whether the count is exactly right:

- **The first click.** LAG gives NULL on it, and `NULL > interval '30 minutes'` is unknown, not true. Write `gap IS NULL OR gap > ...`, or turn the test around, `CASE WHEN gap <= interval '30 minutes' THEN 0 ELSE 1 END`, so that NULL falls to ELSE. Forget it, and every visitor's first session disappears: 432,899 sessions instead of 606,021.
- **More than, or at least?** "More than 30 minutes" (`>`) and "30 minutes or more" (`>=`) differ on a gap of exactly 30:00. The generator uses "more than"; so does our SQL. Say which one you use.
- **A tie-breaker.** 56 gaps are zero: two clicks of one visitor in the same second. `ORDER BY event_time, event_id` gives them a fixed order, so the session numbers are the same on every run.
- **PARTITION BY visitor.** Without it, the "click before" could be someone else's.

**A count you can check by hand.** Every session begins either at a visitor's first click or after a long gap. So

```
sessions = visitors + gaps longer than the rule
```

Read it as "one session for each visitor to start with, plus one more for every long silence". For 30 minutes: 173,122 + 432,899 = 606,021 (the gaps of 30 to 60 minutes, of 1 hour to 1 day and of more than a day: 6,069 + 158,914 + 267,916 = 432,899). That is exactly the number the generator printed when it wrote the table, and the number its function `count_sessions()` finds in Python.

### 3. Changing the rule

| Rule: a new session after more than | Sessions |
|---|---|
| 10 minutes | 672,287 |
| 30 minutes | 606,021 |
| 60 minutes | 599,952 |

The formula of part 2 explains every difference exactly. Going from 30 to 10 minutes, every gap of 10 to 30 minutes now starts a session: 606,021 + 66,266 = 672,287. Going from 30 to 60 minutes, the gaps of 30 to 60 minutes stop starting one: 606,021 − 6,069 = 599,952. A shorter gap cuts visits into pieces (the 17-minute pause before paying); a longer one glues separate visits together. Because the session count is the bottom of many ratios (conversion per session, pages per session), changing the gap changes every one of them, which is why the rule must be one rule for the whole company.

What a 30-minute session looks like (`02_sessions.sql`, part 4): on average 3.72 clicks (the median, the middle value, is 3; the most is 37). The median session lasts 1 minute 34 seconds, the longest 1 hour 54 minutes. **147,632 sessions (24.4%) have a single click**, so they start and end at the same moment and last 0 seconds: the log cannot see how long someone looked at their only page. One visitor has 91 sessions.

### 4. Streaks: gaps and islands

A **streak** is a run of days in a row on which a visitor was active (had at least one click, on the shop's clock). Priya's question, "who came on at least three days in a row?", is the most common task of a family called **gaps and islands**: think of the calendar as a sea, the active days as land, and the missing days as water. A streak is an island. Finding islands takes one trick.

**The trick: day minus row number.** Take each visitor's different active days, in order, and number them with `row_number()`: 1, 2, 3 ... Inside a streak, the day grows by one each step and so does the number, so **day − number stays the same**. After a missing day, the day jumps by two while the number grows by one, so the difference changes. That difference names the island. For the visitor `v0091220`, from `03_streaks.sql`:

| day | row number | day − row number |
|---|---|---|
| 18 May | 1 | 17 May |
| 19 May | 2 | 17 May |
| 23 May | 3 | 20 May |
| 24 May | 4 | 20 May |
| 25 May | 5 | 20 May |
| ... | ... | 20 May |
| 10 June | 21 | 20 May |
| 12 June | 22 | 21 May |

Read the last column as a label: 17 May for the first island (2 days), 20 May for the second (19 days, from 23 May to 10 June), 21 May for the next. The label is not a real event; it only has to be equal inside an island and different between islands. Then `GROUP BY visitor_id, island` gives one row per streak, with `min(day)`, `max(day)` and `count(*)` as its length, and `HAVING max(days) >= 3` keeps the visitors with a streak of three or more. (In PostgreSQL a date minus a whole number is a date: `date '2018-05-23' - 3` is 20 May.)

**First make the days different.** The trick needs exactly one row per visitor and day: `SELECT DISTINCT visitor_id, day`. With two rows for one day, the row number grows while the day stays, and one streak falls apart into two labels.

**A second method, to check the first.** For "at least three days in a row" only, `LAG` can look two active days back: `lag(day, 2) OVER (PARTITION BY visitor_id ORDER BY day)`. If the active day two rows back is exactly two calendar days back, the day in between must be active too (the days are different and sorted), so this day ends a run of three. It finds the same visitors; it cannot measure how long the streaks are.

The answers:

- **8,980 visitors** (5.2% of the 173,122) were active on at least three days in a row; both methods find exactly 8,980.
- There are 386,152 islands in all, counting a lone day as an island of one day: 314,506 lone days, 43,834 of two days, and **27,812 streaks of three days or more**.
- The longest streaks last **19 days**: `v0091220` from 23 May to 10 June and `v0014627` from 9 to 27 June, both made-up visitors (their ids start with `v`). The longest of a real buyer lasts 17 days, from 15 April to 1 May.

**Holes in the data cut streaks.** On a usual day, about 230 streaks of three days or more end (the median over the other days; 320 in July, when more loyal visitors had piled up). But 621 end on 2 July and 522 on 15 May: the days before the days without any events (3 and 4 July, 16 May), when, in our story, the tracking was broken. A loyal visitor who came on 3 July is invisible, and their streak ends a day early. And 959 end on 31 July, the last day of the data: they did not end, the data did. The same trap as the young cohorts of 'Product metrics: active users, retention, churn': a streak that touches the edge of the data or a hole in it is **cut short**, not finished.

### 5. Overlapping intervals and concurrent sessions

An **interval** is a stretch of time with a start and an end: here one session, from its first click to its last. Olu asks for the largest number of **concurrent sessions**: sessions open at the same moment.

**When do two intervals overlap?** Session a (from a.start to a.end) and session b overlap when they share at least one moment:

```
a and b overlap  <=>  a.start <= b.end  AND  b.start <= a.end
```

Read it as "each one starts before the other one ends". Example: 21:00–21:10 and 21:05–21:20 overlap (21:00 ≤ 21:20 and 21:05 ≤ 21:10); 21:00–21:10 and 21:15–21:20 do not (21:15 is not ≤ 21:10). We treat a session as **closed**: open at its first click and at its last click, so two sessions that touch at one second overlap, and a one-click session is open for one moment.

**The slow way: a self-join.** The peak always falls on the start of some session (the number of open sessions only grows at a start). So, for every session start, count the sessions open at that moment: join the sessions to themselves on `b.started_at <= a.started_at AND b.ended_at >= a.started_at`. It is clearly right, but every session is compared with every earlier one: n sessions make about n × n ÷ 2 pairs.

**The fast way: the event sweep.** Picture a door counter at a shop: it adds one when someone comes in and takes one away when someone leaves, and the largest number it ever shows is the peak. Do the same with the sessions:

1. Turn every session into two **changes**: (start, +1) and (end, −1). `UNION ALL` puts the two lists one under the other.
2. Sort all changes by time. At the same moment put the +1 before the −1 (`ORDER BY t, change DESC`): a session that starts exactly when another ends overlaps it, and a one-click session (start = end) counts for its moment.
3. A running sum of the changes, `sum(change) OVER (ORDER BY t, change DESC ROWS UNBOUNDED PRECEDING)`, is the number of sessions open after each change. `ROWS` adds the changes one by one; the default frame (RANGE) would add all changes of the same second at once ('Window functions: running totals').
4. The largest running sum is the peak.

A small example: sessions 1–3, 3–5 and 4–6 (minutes). Changes in order: 1 (+1, open 1), 3 (+1, open 2), 3 (−1, open 1), 4 (+1, open 2), 5 (−1, open 1), 6 (−1, open 0). Peak 2, first at minute 3. With the −1 first at minute 3, the count would never show the two sessions that share minute 3.

The answer: **at most 68 sessions were open at the same moment, at 21:17:59 on Friday 20 July 2018** (Brasilia time). The busiest days by their peak are 20 July (68), 30 July (66), and 8, 12 and 26 July (65 each): July, when the most visitors had piled up. The self-join over 20 July finds the same 68. On our data the order of +1 and −1 at the same second and the RANGE frame happen not to change the peak (we tried both); write them right anyway, because on other data they do.

Sixty-eight sounds small for a shop that had 4,743 different visitors on Monday 14 May ('Product metrics: active users, retention, churn'). It follows from our definition: a median session lasts 1 minute 34 seconds, and a quarter of them last 0 seconds. A real tool would count a visitor as "online" for a while after their last click (for example until the session times out), which gives a much higher number. **Which definition of "online" you use decides the answer**: say it before the number.

### 6. Merging overlapping intervals

Olu's second question, "when is nobody on the site?", is the opposite: merge all overlapping sessions into **busy periods** (at least one session open) and look at the **quiet gaps** between them. **Merging intervals** means replacing intervals that overlap by one interval that covers them all: 1–3, 2–4 and 4–5 become 1–5; 7–8 stays alone.

In SQL it is gaps and islands again, on intervals:

1. Sort the sessions by start. For each one, compute its **reach**: the latest end among all sessions that started before it, `max(ended_at) OVER (ORDER BY started_at, ended_at ROWS BETWEEN UNBOUNDED PRECEDING AND 1 PRECEDING)` (the frame "every earlier row, without this one").
2. Mark a new busy period when the session starts after the reach (`started_at > reach`): everything earlier has ended. A running sum of the marks numbers the busy periods.
3. `GROUP BY` the number: each busy period gets `min(started_at)` and `max(ended_at)`. `LEAD` (the value of the next row) gives the next period's start, so each quiet gap runs from one period's end to the next one's start.

Why the latest end and not the end of the row before? Because a long session can cover several short ones: 1–10, 2–3, 5–6. The row before 5–6 ends at 3, but the first session is still open until 10.

The answer, from `04_overlaps.sql`: the four months fall into **2,470 busy periods**. The two longest quiet gaps last 1 and 2 days: the tracking outage of 16 May and of 3 and 4 July, a hole in the data, not a quiet shop. Without them, the longest quiet gap lasted 28 minutes 33 seconds (14 April, 03:49 to 04:17), and **all 421 quiet gaps of five minutes or more started between 01:00 and 06:59, 357 of them between 03:00 and 05:59** (Brasilia time). So Olu's maintenance window is about 3 to 6 in the morning, Brasilia time, and even then a short job may meet a shopper: no gap was longer than half an hour.

### 7. What it costs, and how we checked it

`uv run python -m orbit.data.sessions` runs the library queries of this iteration, times them (medians of 5 runs on our server, on 2,254,178 events), and checks each answer against plain Python:

| Question | Time |
|---|---|
| Sessions by the 10, 30 and 60 minute rules | 5.2 s |
| Session summary (30 minutes) | 8.5 s |
| Visitors with a 3-day streak | 2.5 s |
| The ten longest streaks | 2.5 s |
| The peak of concurrent sessions (sessionization + sweep) | 10.3 s |
| Busy periods and the longest quiet gaps | 9.2 s |

The sessionization is the expensive part: it sorts all 2.25 million clicks by visitor and time. Once the 606,021 sessions are stored in a table, the sweep and the self-join can be compared on their own:

| Peak of concurrent sessions, on the stored sessions | Time |
|---|---|
| Event sweep, all four months (606,021 sessions) | 0.84 s |
| Self-join, 1 day (from 16 July) | 4.9 s |
| Self-join, 2 days | 14.1 s |
| Self-join, 4 days | 46.4 s |

Twice the days, about three times the time: the self-join grows with the square of the sessions it compares (and the busy days of July grow too), while the sweep sorts the changes once and walks through them. The self-join over all four months would compare about 606,021 × 606,021 ÷ 2 ≈ 184 billion pairs; we did not wait for it.

**The check.** The command reads every (visitor, moment) pair of the table into Python and computes the same answers another way: the sessions with `count_sessions()`, the function of the generator, at 10, 30 and 60 minutes, and with `split_sessions()`, which cuts each visitor's clicks into sessions with start and end; the streaks with `find_streaks()` (the same day-minus-number idea); the peak with `peak_concurrency()` (a sweep in Python); the busy periods with `merge_intervals()`. All answers agree with the SQL: 672,287, 606,021 and 599,952 sessions, 8,980 visitors with a 3-day streak, a longest streak of 19 days, a peak of 68 at the same moment, 2,470 busy periods. Reading the 2.25 million rows took 6.7 s, the Python 24.1 s, and the whole command used about 850 MB of memory at most (measured with `/usr/bin/time -v`, a tool that reports the time and memory of a command). SQL does the same work in seconds without moving any row out of the database: the Python is the second opinion, not the product.

### Key terms

| Term | Meaning |
|---|---|
| **Session** | One sitting (visit) of one visitor: their clicks with no quiet time longer than the gap rule between two of them |
| **Session gap (timeout)** | The quiet time after which a new session starts; usually 30 minutes |
| **Sessionization** | Cutting a stream of clicks into sessions: mark each session's first click, then number the sessions with a running sum of the marks |
| **Gaps and islands** | A family of tasks that find runs of consecutive values (islands) separated by missing values (gaps) |
| **Streak** | A run of days in a row on which a user was active |
| **Day minus row number** | The gaps-and-islands trick: inside a run of consecutive days, day − row_number() is the same, so it labels the run |
| **Interval** | A stretch of time with a start and an end, such as one session |
| **Overlapping intervals** | Two intervals that share at least one moment: a.start <= b.end AND b.start <= a.end |
| **Concurrent sessions** | Sessions open at the same moment |
| **Event sweep** | Walking through all starts (+1) and ends (−1) in time order with a running sum, which is the number of intervals open |
| **Merging intervals** | Replacing overlapping intervals by one interval that covers them all |
| **Reach** | In merging intervals: the latest end among all earlier intervals; a new merged interval starts when a start comes after it |
| **Busy period / quiet gap** | A stretch with at least one session open / the time between two busy periods |

### Common mistakes

- Forgetting the first click: `gap > interval '30 minutes'` is not true when LAG gives NULL, so every visitor's first session is lost (432,899 instead of 606,021).
- Writing the window in `WHERE`: window functions are not allowed there; compute the gap in a CTE and filter outside.
- Forgetting `PARTITION BY visitor_id`: the "click before" becomes someone else's click.
- No tie-breaker: two clicks of the same second can swap places, and session numbers change between runs.
- Mixing "more than 30 minutes" and "30 minutes or more" between two reports.
- Comparing ratios per session from two reports that use different gaps: a 10-minute rule makes 11% more sessions than a 30-minute rule here.
- Running gaps and islands on events instead of on different days: two rows on one day break the day-minus-number trick.
- Taking the day from the UTC moment instead of the shop's clock: a visit at 22:00 in Sao Paulo lands on the next day and can make or break a streak.
- Reading a streak that ends at a hole in the data or at the last day of the data as finished; it was cut short.
- Using the end of the row before instead of the latest end so far when merging intervals: a long interval that covers several short ones is lost.
- Putting the −1 before the +1 at the same moment in a sweep, or using the default RANGE frame, when intervals are closed.
- Giving a peak of concurrent users without saying what "online" means.
- Answering "how many at the same moment" with a self-join over months: it compares every pair.

### Read more

- Google Analytics Help, [*About Analytics sessions*](https://support.google.com/analytics/answer/9191807): the 30-minute default and how to change it.
- PostgreSQL docs, [*Window Functions* (tutorial)](https://www.postgresql.org/docs/current/tutorial-window.html) and [*Window Functions* (list)](https://www.postgresql.org/docs/current/functions-window.html): `lag`, `lead`, `row_number`.
- PostgreSQL docs, [*Value Expressions*](https://www.postgresql.org/docs/current/sql-expressions.html): look for "Window Function Calls" and the frame clauses `ROWS` and `RANGE`.
- PostgreSQL docs, [*Range Types*](https://www.postgresql.org/docs/current/rangetypes.html): PostgreSQL can store an interval of time as one value and test overlap with `&&`; this page wrote the test by hand, as interviews ask.

## Practice

Everything runs in one **terminal** (the text window where you type commands), in the project folder: `cd ~/orbit`, with the database running (`docker compose -f infra/docker-compose.yml ps` says `healthy`). No graphics card is needed.

The SQL of this iteration is in the folder [`sql/044-sessions-streaks-and-overlaps/`](../../sql/044-sessions-streaks-and-overlaps/). Every file starts with a comment that says how to run it and what it does. They run the same way: **psql** (PostgreSQL's tool for SQL) inside the container reads the file from this computer:

```bash
docker exec -i orbit-postgres psql -U orbit -d orbit < sql/044-sessions-streaks-and-overlaps/FILE.sql
```

(`docker exec -i` runs a command inside the container `orbit-postgres` and passes it the file after `<`; `-U orbit` is the user, `-d orbit` the database.)

**What changes in the database:** nothing. The four files only read; `04_overlaps.sql` makes a **temporary table** (a table that only its own psql session can see, dropped when the session ends). If the table `events` is missing, step 1 makes it, and it stays: it belongs to the phase (to remove it, `DROP TABLE events;`).

### 1. Make sure the visits are there (1 min)

The table `events` exists only after you have run the generator of 'Product metrics: active users, retention, churn'. Check:

```bash
docker exec -i orbit-postgres psql -U orbit -d orbit -c "SELECT count(*) FROM events;"
```

It must say `2254178`. If it says `relation "events" does not exist`, make the table (about 45 seconds; the same seed, 42, gives everyone the same rows):

```bash
uv run python -m orbit.data.visits
```

### 2. Look at the quiet time between clicks (1 min)

```bash
docker exec -i orbit-postgres psql -U orbit -d orbit < sql/044-sessions-streaks-and-overlaps/01_gaps_between_clicks.sql
```

[`01_gaps_between_clicks.sql`](../../sql/044-sessions-streaks-and-overlaps/01_gaps_between_clicks.sql) shows the nine clicks of the visitor from Parana with the **gap** (the time since the visitor's click before; `LAG` gives the click before), and then the table of theory part 1: two piles of gaps, seconds and days, and a thin middle at 10 to 60 minutes. Find the 35-minute gap and the 17-minute gap of the visitor from Parana.

### 3. Cut the clicks into sessions (2 min)

```bash
docker exec -i orbit-postgres psql -U orbit -d orbit < sql/044-sessions-streaks-and-overlaps/02_sessions.sql
```

[`02_sessions.sql`](../../sql/044-sessions-streaks-and-overlaps/02_sessions.sql) does the **sessionization** (cutting clicks into **sessions**, visits that end after more than 30 quiet minutes) in four parts: the visitor from Parana under the 10, 30 and 60 minute rules (4, 3 and 2 sessions), all sessions under the three rules, the check "visitors + long gaps", and what a session looks like:

```
 sessions_10_min | sessions_30_min | sessions_60_min
          672287 |          606021 |          599952

 visitors | long_gaps | sessions
   173122 |    432899 |   606021
```

606,021 is the number the generator printed in 'Product metrics: active users, retention, churn'. Read the query of part 4 from top to bottom: `is_new` (the mark of the first click of a session), `sum(is_new) OVER (...)` (the running sum that numbers the sessions), and `GROUP BY visitor_id, session_no` (one row per session). The file takes about 20 seconds.

### 4. Find the streaks (2 min)

```bash
docker exec -i orbit-postgres psql -U orbit -d orbit < sql/044-sessions-streaks-and-overlaps/03_streaks.sql
```

[`03_streaks.sql`](../../sql/044-sessions-streaks-and-overlaps/03_streaks.sql) solves the interview question "find the users who were active on at least three days in a row" with **gaps and islands** (a **streak** of days in a row is an island; missing days are the gaps). Part 1 shows the trick on `v0091220`: the column `island`, day minus row number, stays 20 May for 19 days. Part 2 counts 8,980 visitors with a streak of three days or more, part 3 lists the longest streaks (19 days), part 4 finds the same 8,980 with `lag(d, 2)`, and part 5 shows the streak lengths and the days on which most streaks end: 31 July, 2 July and 15 May. Say to yourself why each of those three days is special.

### 5. The peak and the quiet hours (2 min)

```bash
docker exec -i orbit-postgres psql -U orbit -d orbit < sql/044-sessions-streaks-and-overlaps/04_overlaps.sql
```

[`04_overlaps.sql`](../../sql/044-sessions-streaks-and-overlaps/04_overlaps.sql) stores the sessions in a temporary table, then finds the largest number of **concurrent sessions** (open at the same moment) with the **event sweep** (+1 at each start, −1 at each end, a running sum): 68, at 21:17:59 on 20 July. It checks that day with a **self-join** (every session against every other), which gives 68 too. Then it **merges** the overlapping sessions into busy periods and lists the quiet gaps between them: two of one and two days (the outage), then nothing longer than 28.5 minutes, and a count of the quiet gaps of five minutes or more per hour of the night. The file takes about 15 seconds, with `\timing on`: compare the time of the self-join over one day with the time of the sweep over four months.

### 6. Check against Python, run the tests, check the library (2 min)

```bash
uv run python -m orbit.data.sessions --runs 1 --no-self-join
uv run pytest tests/test_sessions.py
uv run python -m orbit.data.question_library
```

The first command runs the six timed questions of the library once, then reads all 2.25 million clicks into Python and computes every answer again with the functions of [`src/orbit/data/sessions.py`](../../src/orbit/data/sessions.py) and with `count_sessions()` of the generator. It takes a little over a minute and ends with a table like this, and `All answers agree.`:

```
Step 4: SQL against Python
  same  sessions_10                  SQL 672287                       Python 672287
  same  sessions_30                  SQL 606021                       Python 606021
  same  sessions_60                  SQL 599952                       Python 599952
  same  sessions_30_split            SQL 606021                       Python 606021
  same  visitors_with_3_day_streak   SQL 8980                         Python 8980
  same  longest_streak               SQL 19                           Python 19
  same  peak                         SQL 68                           Python 68
  same  peak_at                      SQL 2018-07-21 00:17:59+00:00    Python 2018-07-21 00:17:59+00:00
  same  busy_periods                 SQL 2470                         Python 2470
```

(The peak moment is printed in UTC: 00:17:59 on 21 July in UTC is 21:17:59 on 20 July in Brasilia.) Theory part 7 was measured with `uv run python -m orbit.data.sessions --runs 5`: every timing 5 times, and the self-join over 1, 2 and 4 days added; that took 9.5 minutes on our server. Open the file and read the four small functions at its top (`split_sessions`, `find_streaks`, `peak_concurrency`, `merge_intervals`), each with an example in its description.

The second command runs the 10 tests of [`tests/test_sessions.py`](../../tests/test_sessions.py): the examples of this page worked out by hand (the visitor from Parana gives 4, 3 and 2 sessions; exactly 30 minutes stays in the same session; 30 May, 31 May and 1 June are a streak of three; one-click sessions count in the peak), a brute-force check of the sweep, and a small world made up by the generator, where both Python ways must find exactly the sessions the generator reports. The last test reads the table `events` and compares the SQL with `count_sessions()`; it is skipped when the database or the table is missing.

The last command checks the **question library** of the phase (every question in plain English, with its checked query and the number of rows of its answer). This iteration adds nine entries in [`library.sql`](../../sql/044-sessions-streaks-and-overlaps/library.sql), from `sessions_by_gap_10_30_60` to `busy_periods_and_quiet_gaps`; each one takes up to about ten seconds.

### What you built

- Four SQL files: the quiet time between clicks, sessionization under three rules, streaks by gaps and islands, the peak of concurrent sessions and the merged busy periods: [`sql/044-sessions-streaks-and-overlaps/`](../../sql/044-sessions-streaks-and-overlaps/)
- Nine questions with their checked queries for the question library: [`library.sql`](../../sql/044-sessions-streaks-and-overlaps/library.sql)
- Orbit's one definition of a session in Python, with the functions that check the SQL and a command that times it: [`src/orbit/data/sessions.py`](../../src/orbit/data/sessions.py)
- Tests that need no database (and one that uses it when it is there): [`tests/test_sessions.py`](../../tests/test_sessions.py)

**For the assistant:** a session starts at a visitor's first click and after every gap of more than 30 minutes (`gap IS NULL OR gap > interval '30 minutes'`, ordered by `event_time, event_id`); it lasts from its first to its last click. A streak is consecutive active days on Brasilia's clock, found with day − `row_number()` over the different days. Concurrent means open at the same moment, intervals closed at both ends; find the peak with a sweep, never a self-join over months. Streaks and quiet gaps that touch 16 May, 3 and 4 July 2018, or 31 July 2018, are cut by the data.

## Quiz after

These questions are about what you built and saw. Write your answer on the **Your answer** line under each question. Answer all 10 first, and only then check them in [Answers: quiz after](#answers-quiz-after) at the end of this page.

Reminder: a **session** is one visit of one visitor, which ends after more than 30 quiet minutes; a **gap** is the time since the visitor's click before; a **streak** is a run of active days in a row; **gaps and islands** is the family of tasks that find such runs; two **intervals** of time **overlap** when each starts before the other ends; the **event sweep** adds 1 at each start and takes 1 away at each end; **merging intervals** replaces overlapping intervals by one.

**1.** The 10-minute rule finds 672,287 sessions, the 30-minute rule 606,021. Why exactly 66,266 more?

- A. The 10-minute rule counts each click as a session
- B. The made-up visitors have more sessions
- C. The 10-minute rule also counts the 56 clicks in the same second
- D. There are 66,266 gaps between 10 and 30 minutes: each of them starts a new session under the 10-minute rule and not under the 30-minute rule

**Your answer:**

**2.** The session count is written `count(*) FILTER (WHERE gap IS NULL OR gap > interval '30 minutes')`. What does the part `gap IS NULL` do?

- A. It removes the clicks without a time
- B. It counts the clicks in the same second
- C. It counts every visitor's first click, where LAG has no click before and gives NULL; without it the count is 432,899, every first session lost
- D. Nothing: NULL is greater than any interval

**Your answer:**

**3.** In `sum(is_new) OVER (PARTITION BY visitor_id ORDER BY event_time, event_id)`, `is_new` is 1 on the first click of a session and 0 on the others. What does the running sum give each click?

- A. The number of clicks of the visitor so far
- B. The number of the session the click belongs to: it stays the same inside a session and grows by one at each first click
- C. The length of the session in minutes
- D. The number of visitors online

**Your answer:**

**4.** A visitor was active on 23, 24 and 25 May, and these are their days number 3, 4 and 5. Day minus row number gives 20 May for all three. Why does that find the streak?

- A. 20 May is the day the streak started
- B. Because 20 May was a day without events
- C. Inside a run of days in a row, the day and the row number both grow by one at each step, so their difference stays the same; after a missing day it changes
- D. Because the row number counts the days since 1 April

**Your answer:**

**5.** The check finds "three days in a row" with `lag(d, 2) OVER (PARTITION BY visitor_id ORDER BY d)` and `d - lag(d, 2) = 2`, over one row per visitor and active day. Why is that enough?

- A. Because LAG fills in the missing days
- B. Because `lag(d, 2)` is always two days before d
- C. The days are different and sorted, so if the active day two rows back is exactly two calendar days back, the day in between was active too: three days in a row end on d
- D. It is not enough; it finds only streaks of exactly two days

**Your answer:**

**6.** On a usual day about 230 streaks of three days or more end (320 on a usual day of July), but 621 end on 2 July and 522 on 15 May. Why?

- A. Shoppers lose interest at the start of a month
- B. 2 July and 15 May were Sundays
- C. The generator stops the loyal visitors on those days
- D. They are the days before 3 July and 16 May, days without any events (the tracking outage of our story): a visitor who came on the next day is invisible, so their streak is cut short

**Your answer:**

**7.** In the event sweep, changes are sorted with `ORDER BY t, change DESC`, so at the same moment the +1 of a start comes before the −1 of an end. Why?

- A. To make the query faster
- B. Sessions are closed intervals: a session that starts exactly when another ends overlaps it for that moment, and a one-click session (start = end) must count for its moment
- C. Because −1 is smaller than +1
- D. To count each session twice

**Your answer:**

**8.** On the stored sessions, the self-join took 4.9 s for one day, 14.1 s for two days and 46.4 s for four days; the sweep over all four months took 0.84 s. What explains this?

- A. The self-join compares every session with every earlier one, so its work grows with the square of the sessions; the sweep sorts the starts and ends once and walks through them
- B. The self-join reads the table from the disk each time
- C. The sweep uses a graphics card
- D. The four days had a problem in the data

**Your answer:**

**9.** When merging sessions into busy periods, when does a new busy period start?

- A. When a session starts after the latest end of all the sessions that started before it (the reach): everything earlier has ended
- B. When a session starts after the end of the session in the row before
- C. At every full hour
- D. When a new visitor appears

**Your answer:**

**10.** Olu asks when to plan maintenance. What do the quiet gaps support?

- A. Midnight, because the day changes then
- B. 16 May and 3 to 4 July, the longest quiet gaps
- C. Any time: nobody is ever on the site for long
- D. About 3 to 6 in the morning, Brasilia time, when 357 of the 421 quiet gaps of five minutes or more start; but no quiet gap lasted more than 28.5 minutes, so a shopper may still be online

**Your answer:**

**Done?** Check yourself in [Answers: quiz after](#answers-quiz-after).

## Interview questions

After this iteration you can answer these. Pick two, say your answer out loud in under 2 minutes, then compare with the [model answers](#answers-interview-questions) at the end of this page.

A few words appear in almost every question:

- **Event table / clickstream:** one row per thing a user did, with the user and the time.
- **Session:** one visit of a user, which ends after a chosen quiet time (often 30 minutes).
- **Window function:** a calculation over other rows that keeps every row; **LAG** gives the row before, a **running sum** adds up from the first row to this one.
- **Interval:** a stretch of time with a start and an end. **Overlap:** two intervals share a moment.

### Data engineering

**1. Find the users who were active on at least three days in a row.**

*Think of one row per user and day, a row number per user, and what day minus row number does inside a run.*

**2. Sessionize a clickstream: a new session starts after 30 minutes without activity.**

*Think of two steps: a mark on each session's first event, and a running sum of the marks. Then think of the first event of each user.*

**3. Find the maximum number of sessions open at the same time.**

*Think of a door counter: +1 at each start, −1 at each end, sorted by time. What happens at the same moment?*

**4. Merge overlapping intervals.**

*Think of sorting by start, and of the latest end seen so far.*

**5. How would you choose the session gap, and what changes if you change it?**

*Think of the distribution of quiet times, of the tools' default, and of every metric that divides by sessions.*

### From the question banks

The folder [questions/](../../questions/) holds three lists of interview questions, with an estimate of how often each one is asked: **AI** (AI engineering), **DE** (data engineering) and **ML** (machine learning engineering). The number is the question's number in its list. This iteration prepares you for the questions below. Ask yourself each one. The last column says where on this page the answer is.

| Bank | Question | Where the answer is |
|---|---|---|
| DE 13 | Gaps and islands: find the users active N days in a row | [Interview question 1](#answers-interview-questions), [Theory, part 4](#4-streaks-gaps-and-islands), [Practice, step 4](#4-find-the-streaks-2-min) |
| DE 22 | Sessionize events with a 30-minute gap | [Interview question 2](#answers-interview-questions), [Theory, parts 2 and 3](#2-sessionization-in-two-steps), [Practice, step 3](#3-cut-the-clicks-into-sessions-2-min) |
| DE 38 | Find the maximum number of concurrent sessions | [Interview question 3](#answers-interview-questions), [Theory, part 5](#5-overlapping-intervals-and-concurrent-sessions), [Practice, step 5](#5-the-peak-and-the-quiet-hours-2-min) |
| DE 43 | Merge overlapping intervals | [Interview question 4](#answers-interview-questions), [Theory, part 6](#6-merging-overlapping-intervals), [Practice, step 5](#5-the-peak-and-the-quiet-hours-2-min) |

## Finish

1. Add a row for this iteration to the [progress table](../README.md#progress), with your two quiz scores and the date, for example:

```
| 044 | [Sessions, streaks and overlaps](phase-04-analytics-sql/044-sessions-streaks-and-overlaps.md) | Build | 6/10 | 9/10 | 2027-02-05 |
```

2. Add what you measured to the [scoreboard](../../docs/scoreboard.md), with your own numbers from `uv run python -m orbit.data.sessions --runs 5` (put the next free number in the first column):

```
| N | 044 · Sessions, streaks and overlaps | Peak of concurrent sessions over 606,021 sessions (2,254,178 made-up events), sessionization included, median of 5 runs | 10.3 s | on stored sessions: event sweep 0.84 s for 4 months; self-join 4.9 s for 1 day, 46.4 s for 4 days | `uv run python -m orbit.data.sessions --runs 5` |
| N+1 | 044 · Sessions, streaks and overlaps | Sessions by the 10, 30 and 60 minute rules (672,287 / 606,021 / 599,952), median of 5 runs | 5.2 s | none yet | `uv run python -m orbit.data.sessions --runs 5` |
```

3. Update the counts in the README (how many iterations you have finished, how ready you are for each interview, how far the next milestone is):

```bash
uv run python scripts/build_roadmap.py
```

4. Save a snapshot of your work in git (the project's history) and upload it:

```bash
git status
git add -A
git commit -m "Iteration 044: Sessions, streaks and overlaps"
git push
```

## Answers

Open each part only after you have answered its questions.

### Answers: quiz before

**1. D.** Taught in 'Window functions: comparing rows in time', theory part 2: the database runs FROM, WHERE, GROUP BY, HAVING, then the window functions. WHERE removes the June rows before LAG ever sees them, so for LAG the first July click has no click before, and it gives NULL. That page fell into the same trap with its first year-over-year query. In this iteration a sessionization of one day alone would wrongly start a session at midnight for everyone who was already browsing: sessionize all clicks first, then choose the day outside.
*Why not the others:* A: the June rows are gone before LAG runs. B: LAG and WHERE work together; WHERE only runs first. C: LAG gives NULL when there is no row before, not zero.

**2. C.** Taught in 'Window functions: running totals', theory part 4: with `ORDER BY` and no frame, the default frame is `RANGE BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW`, and in RANGE "current row" means the row and all its peers. All 1,166 orders of Black Friday got the same total, 5,188,472.27. This iteration writes `ROWS UNBOUNDED PRECEDING` in the sweep, so that the changes of one second are added one by one.
*Why not the others:* A: that needs `ROWS` and a tie-breaker. B: that is `OVER ()`, with no ORDER BY. D: ties are allowed; they are what makes RANGE differ from ROWS.

**3. B.** Taught in 'Window functions: comparing rows in time', theory part 2: `ERROR: window functions are not allowed in WHERE`. When WHERE runs, there is no window yet. Every query of this iteration computes the gap in a CTE and counts or filters in the next step.
*Why not the others:* A: PostgreSQL refuses it. C: nothing is ignored; the query fails. D: GROUP BY does not allow windows in WHERE either.

**4. A.** Taught in 'Window functions: ranking': `ROW_NUMBER` gives 1, 2, 3 ... to the rows of each partition in the order of `ORDER BY`, with no gaps and no ties, and it does not look at the values. This iteration uses exactly that: the days 3, 4, 7 May with numbers 1, 2, 3 give day − number = 2, 2 and 4 May, two islands.
*Why not the others:* B: the row number does not read the date. C: that would need the dates; ROW_NUMBER only counts rows. D: ROW_NUMBER never repeats a number; that is closer to DENSE_RANK on equal values.

**5. A.** Taught in 'Product metrics: active users, retention, churn', theory part 1: `event_time` is a moment stored in UTC, and `AT TIME ZONE 'America/Sao_Paulo'` reads it on Brasilia's clock, 3 hours behind: 01:30 UTC on 3 May is 22:30 on 2 May. In this iteration the active days of the streaks are days on that clock; a UTC day would move such a click to the next day and could make or break a streak.
*Why not the others:* B: that is the UTC date, not the shop's. C: Brasilia is behind UTC, not ahead. D: `AT TIME ZONE` with a named zone gives the same answer on any computer.

**6. B.** Taught in 'Duplicates and upserts', and in 'Window functions: running totals' (the tie-breaker): rows equal in ORDER BY may come in any order, so with two equal `updated_at` either row can win, and two runs may keep different rows. A unique column at the end (`..., event_id`) fixes the order. This iteration orders the clicks by `event_time, event_id`, because 56 pairs of clicks share a second.
*Why not the others:* A: ROW_NUMBER never gives two rows the same number; RANK would. C: there is no error. D: exactly one row gets number 1.

**7. C.** Taught in 'Window functions: comparing rows in time', theory part 8: n × (n − 1) ÷ 2 = 1,000 × 999 ÷ 2 = 499,500 pairs. Read it as "each of the 1,000 is paired with each of the 999 others, and each pair is counted once". The self-join of this iteration does the same with sessions, which is why it slows down so fast.
*Why not the others:* A: that is the pairs of one order with all others. B: that is one per order. D: that is n × n, every order with every order including itself, and each pair twice.

**8. D.** Taught in 'Indexes and query plans': a composite B-tree index on `(visitor_id, event_time)` is sorted by the first column, and by the second inside equal values of the first, like a phone book sorted by family name and then first name. It finds one visitor's clicks in time order without sorting. The generator of 'Product metrics: active users, retention, churn' built it for exactly the queries of this iteration.
*Why not the others:* A: the index does not hold the device; the table must be read. B: an index whose first column is visitor_id cannot find a value of event_type. C: a sum over every row reads the whole table anyway.

**9. C.** Taught in 'Drill: two numbers that add up', theory part 1: the brute force shows you understood, is the baseline, and becomes the reference for the tests. This iteration does the same: the self-join is the brute force of the peak, and it checks the sweep (both find 68 on 20 July).
*Why not the others:* A: they want the fast one too, after the slow one. B: brute force is often far too slow, as the self-join over months is here. D: the fast solution is tested, against the brute force.

**10. B.** Taught in 'NULL: the value that is not there': a comparison with NULL is unknown, and CASE (like WHERE) takes a branch only when its condition is true. In this iteration that is the trap of the first click: LAG gives NULL there, so `CASE WHEN gap > ... THEN 1 ELSE 0 END` would mark it 0 and lose every first session; the queries write `CASE WHEN gap <= interval '30 minutes' THEN 0 ELSE 1 END` instead.
*Why not the others:* A: NULL is not a long time; it is no value. C: CASE gives NULL only when no branch matches and there is no ELSE. D: comparing with NULL is allowed; it gives unknown.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress).

Now go back up and read the [theory](#theory).

### Answers: quiz after

**1. D.** A session starts at each visitor's first click and after each gap longer than the rule. From 30 to 10 minutes, the only gaps that change their role are those between 10 and 30 minutes, and there are 66,266 of them: 606,021 + 66,266 = 672,287. The same way, 606,021 − 6,069 (the gaps of 30 to 60 minutes) = 599,952 for the 60-minute rule.
*Why not the others:* A: that would be 2,254,178 sessions. B: the rule treats every visitor the same. C: a gap of 0 seconds is shorter than 10 minutes; it never starts a session.

**2. C.** The first click of a visitor has no click before; LAG gives NULL, and `NULL > interval '30 minutes'` is unknown, not true. `gap IS NULL` counts these 173,122 first clicks, one per visitor. Without it the count is only the 432,899 long gaps.
*Why not the others:* A: every click has a time; `event_time` is NOT NULL. B: those have a gap of 0, not NULL. D: NULL is not greater than anything; a comparison with it is unknown.

**3. B.** Adding up the marks from the visitor's first click: 1 on the first click, still 1 until the next mark, 2 from the second session's first click, and so on. For the visitor from Parana with the 30-minute rule: 1, 1, 2, 2, 2, 3, 3, 3, 3.
*Why not the others:* A: that would be `count(*)` or `row_number()`. C: the length comes later, from max − min of each session. D: that is the event sweep, a different running sum.

**4. C.** Both columns grow by one per step inside a run: 23 − 3, 24 − 4 and 25 − 5 May are all 20 May. If 26 May were missing and 27 May were day number 6, 27 − 6 = 21 May: a new label, a new island. The label itself means nothing; it only has to be equal inside a run.
*Why not the others:* A: the streak started on 23 May; 20 May is only a label. B: the label is not a real day of the data. D: the row number counts the visitor's active days, not calendar days.

**5. C.** One row per visitor and day, sorted: the day two rows back is at least two days back. It is exactly two days back only when the day in between is also an active day, so d, d − 1 and d − 2 are all active. It found the same 8,980 visitors as the islands. It cannot measure longer streaks, but it answers "at least three".
*Why not the others:* A: LAG fills nothing; it reads a row. B: two rows back can be weeks back, when the visitor skipped days. D: a difference of 2 over two rows means three days in a row.

**6. D.** The table has no events on 16 May, 3 and 4 July, so nobody is active on them, and every streak that would go through them ends the day before. In the same way 959 streaks end on 31 July, the last day of the data. These streaks were cut short by the data, not ended by the visitors.
*Why not the others:* A: 1 July is not special in the data, and 15 May is mid-month. B: 2 July 2018 was a Monday and 15 May a Tuesday. C: the generator deletes the events of the outage days; it does not change the visitors.

**7. B.** We count a session as open at its first and at its last click. With +1 first, a session that starts at the second another one ends is counted together with it, and a one-click session goes up to 1 for its moment and back. With −1 first, the count would dip before rising and never show that moment's overlap. On our data both orders give 68, but the rule is part of the definition.
*Why not the others:* A: the order does not change the speed. C: that is why `change DESC` is needed: plain ascending order would put −1 first. D: each session gives exactly one +1 and one −1.

**8. A.** The self-join pairs every session start with every session that started earlier in the range: about n × n ÷ 2 pairs for n sessions. Twice the days gave about three times the time (the days of July also get busier). The sweep is two rows per session, sorted once and read once: the four months took less time than one day of self-join.
*Why not the others:* B: both read the same table, which is in memory after the first run. C: no graphics card is used. D: 16 to 19 July have no hole in the data.

**9. A.** The reach is the latest end among all earlier sessions, `max(ended_at)` over the frame of every earlier row. If a session starts after it, every earlier session has ended, so there was a moment with nobody online: a quiet gap. Otherwise the session continues the current busy period.
*Why not the others:* B: a long session earlier may still be open (1–10, then 2–3, then 5–6: the row before ends at 3, but 1–10 is still open). C: the clock has nothing to do with it. D: a new visitor can arrive while others are online.

**10. D.** Without the two outages (a hole in the data, not real quiet), all 421 quiet gaps of five minutes or more started between 01:00 and 06:59 Brasilia time, 357 of them between 03:00 and 05:59. The longest lasted 28 minutes 33 seconds, so maintenance at that time disturbs the fewest people, but not nobody.
*Why not the others:* A: at midnight the site is still busy (the evening is the busiest time). B: those are the days without data; the shop was not empty, its counter was broken. C: in the evening 68 sessions were open at once.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress) next to your quiz-before score.

Next: the [interview questions](#interview-questions).

### Answers: interview questions

Read these only after you have answered out loud. The words in **bold** are the proper technical terms: use them in a real interview. The plain explanation next to each one is for you, so you understand what you are saying.

#### 1. Find the users who were active on at least three days in a row.

Say the definitions first: **active day** = at least one event on that day, in the reporting **time zone**; "in a row" = consecutive calendar days. Then the **gaps and islands** query:

```sql
WITH days AS (              -- 1. one row per user and active day
    SELECT DISTINCT visitor_id, (event_time AT TIME ZONE 'America/Sao_Paulo')::date AS d
    FROM events
),
islands AS (                -- 2. day minus row number labels each run of days in a row
    SELECT visitor_id, d,
           d - (row_number() OVER (PARTITION BY visitor_id ORDER BY d))::int AS island
    FROM days
),
streaks AS (                -- 3. one row per streak
    SELECT visitor_id, min(d) AS first_day, max(d) AS last_day, count(*) AS days
    FROM islands
    GROUP BY visitor_id, island
)
SELECT visitor_id, max(days) AS longest_streak
FROM streaks
GROUP BY visitor_id
HAVING max(days) >= 3;
```

- Why it works: inside a run the day and the row number grow together, so their difference is constant; after a missing day it changes. The `DISTINCT` is essential: two rows on one day break it.
- A shorter check for "at least three": `d - lag(d, 2) OVER (PARTITION BY visitor_id ORDER BY d) = 2`. Our shop: both give 8,980 visitors; the longest streak is 19 days.
- With timestamps instead of days, or with a tolerance ("no more than one day missing"), use the general form: a mark where `d - lag(d) > 1`, and a running sum of the marks, the same pattern as sessionization.
- Say the traps: holes in the logging and the last day of the data cut streaks short (our 2 July: 621 streaks end, against about 320 on a usual day of July), and the time zone decides which day a late-evening event belongs to.

#### 2. Sessionize a clickstream: a new session starts after 30 minutes without activity.

```sql
WITH marked AS (            -- 1. mark the first event of every session
    SELECT visitor_id, event_id, event_time,
           CASE WHEN event_time - lag(event_time) OVER w <= interval '30 minutes'
                THEN 0 ELSE 1 END AS is_new      -- NULL (first event) goes to ELSE: 1
    FROM events
    WINDOW w AS (PARTITION BY visitor_id ORDER BY event_time, event_id)
),
numbered AS (               -- 2. a running sum of the marks numbers the sessions
    SELECT *, sum(is_new) OVER (PARTITION BY visitor_id ORDER BY event_time, event_id
                                ROWS UNBOUNDED PRECEDING) AS session_no
    FROM marked
)
SELECT visitor_id, session_no,                -- 3. one row per session
       min(event_time) AS started_at, max(event_time) AS ended_at, count(*) AS events
FROM numbered
GROUP BY visitor_id, session_no;
```

- The three details that make it exact: the first event (LAG is NULL), "more than" against "at least" 30 minutes, and a tie-breaker (`event_id`) for events of the same second.
- A check that needs no sessions table: sessions = users + gaps longer than 30 minutes. Ours: 173,122 + 432,899 = 606,021, the number the generator promised, and the same as a Python sessionization of the same rows.
- A session id for other tables: `visitor_id || '-' || session_no`, or a hash of it.
- On big data: the query sorts all events by user and time once (about 5.2 s for 2.25 million events here). Precompute a sessions table every night, and only re-sessionize the users with new events, starting from their last open session (a session can cross midnight). In a stream, the same idea is called a **session window**: it closes after 30 minutes without events for that key.

#### 3. Find the maximum number of sessions open at the same time.

```sql
WITH changes AS (
    SELECT started_at AS t, +1 AS change FROM sessions
    UNION ALL
    SELECT ended_at, -1 FROM sessions
)
SELECT max(open_sessions)
FROM (SELECT sum(change) OVER (ORDER BY t, change DESC ROWS UNBOUNDED PRECEDING)
             AS open_sessions
      FROM changes) AS running;
```

- The **event sweep** (or line sweep): +1 at each start, −1 at each end, sorted by time, running sum, maximum. O(n log n) for the sort.
- **Ties:** decide whether the intervals are closed or half-open. Closed (an interval that starts when another ends overlaps it): +1 first, `change DESC`. Half-open `[start, end)`: −1 first. Use `ROWS`, not the default RANGE frame, so changes of the same moment are added one by one.
- The brute force for comparison: a self-join on `b.started_at <= a.started_at AND b.ended_at >= a.started_at`, counted per start. Same answer (68 on our busiest day), but its work grows with the square: here 4.9 s for one day and 46.4 s for four days, against 0.84 s for the sweep over four months.
- Say what "open" means: our sessions end at the last click, so a one-click session lasts 0 seconds and the peak is 68; counting users as online until their session times out gives a much higher peak. The definition is the answer.
- For "when", keep the moment of the maximum (ours: 21:17:59 on Friday 20 July 2018, Brasilia time); for a profile, take the maximum per hour or per day.

#### 4. Merge overlapping intervals.

In Python (the usual coding-round form):

```python
def merge_intervals(intervals):
    merged = []
    for start, end in sorted(intervals):  # sort by start
        if merged and start <= merged[-1][1]:  # overlaps the last merged one
            merged[-1][1] = max(merged[-1][1], end)
        else:
            merged.append([start, end])
    return merged
```

In SQL: sort by start, compute the **reach**, `max(end) OVER (ORDER BY start ROWS BETWEEN UNBOUNDED PRECEDING AND 1 PRECEDING)`, mark a new group where `start > reach`, number the groups with a running sum, and `GROUP BY` the group with `min(start)`, `max(end)`.

- The trap: compare with the **latest end so far**, not with the end of the previous row: 1–10, 2–3, 5–6 is one interval, not two.
- Decide whether touching intervals (3–5 and 5–7) merge; ours do (`<=`).
- Cost: O(n log n) for the sort, then one pass.
- Our use: 606,021 sessions merged into 2,470 busy periods; the gaps between them showed that the site is quietest from 3 to 6 in the morning, and that the longest "quiet" times were holes in the logging.

#### 5. How would you choose the session gap, and what changes if you change it?

- Start from the convention: 30 minutes is the default of Google Analytics and most tools, so numbers stay comparable with the industry.
- Then look at the data: a histogram of the quiet time between two events of the same user usually has two piles, seconds-to-minutes (the same visit) and hours-to-days (returns). Put the gap in the thin middle. Ours: 3.18% of the gaps are 10 to 30 minutes and 0.29% are 30 to 60 minutes.
- Fit the product: a video app with 40-minute episodes needs a longer gap than a search page; a checkout that sends the user to a bank page may need the session to survive the trip.
- What changes: the number of sessions (ours: 672,287 at 10 minutes, 606,021 at 30, 599,952 at 60, exactly the number of gaps in between), and so every metric divided by sessions: conversion per session, pages per session, session length. Change it only with a note in the metric's definition, and never compare two periods measured with two gaps.
- Write it down once, in one shared place (here, the library and `src/orbit/data/sessions.py`), so that every report uses the same rule.

---

<!-- nav:start -->
**Previous:** [043 · Funnels and pivots](043-funnels-and-pivots.md) · **Next:** [045 · Time, dates and missing days](045-time-dates-and-missing-days.md) · [Phase 04: Questions in SQL](README.md) · [Roadmap](../../ROADMAP.md)

**Next milestone:** *A model learns with ten lines of math that you wrote yourself.* (Gradient descent by hand, in 10 iterations)
<!-- nav:end -->
