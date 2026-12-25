# 042 · Product metrics: active users, retention, churn

`DE` · `Build` · [Phase 04: Questions in SQL](README.md) · 30 minutes

**Goal:** the orders say who bought, not who visited. So first run a script that makes up four months of visits to the shop (page views, baskets, checkouts and the real payments) and writes them into a table, `events`. Then answer, in SQL, the questions every product company asks: how many people use the shop each day and each month, how often they come, how many come back one, seven and thirty days after their first visit, and how many stopped coming. Save each answer in the phase's library of questions.

**You will learn:** what an event table is, and what is real and what is made up in ours; what DAU, MAU and stickiness are, and why MAU is not the sum of the DAUs; what a cohort is and how to compute day-1, day-7 and day-30 retention, including the trap of the cohorts that are too young; the two ways to say "came back on day 7"; what churn is, and how a month's users split into new, retained and resurrected; how to build a histogram in SQL; what CTR and dwell time are; and how the same retention looks on the real orders.

**Words you need first:**

- **SQL and a query:** SQL is the language of databases; a query is a question written in it, `SELECT columns FROM table WHERE condition` ('SELECT and the order of execution').
- **GROUP BY and aggregate functions:** `GROUP BY` puts the rows with the same value into one group; `count`, `sum` and `avg` (the average) turn each group into one value. `count(DISTINCT x)` counts each different value of x once.
- **JOIN and LEFT JOIN:** a join puts the rows of two tables side by side where a key matches; a LEFT JOIN keeps every row of the left table, with NULLs where the right one has no partner ('Joins and their traps').
- **CTE:** a named step of a query, `WITH name AS (...)`, which the next steps read like a table ('CTEs, subqueries and views').
- **NULL:** the database's mark for "no value here"; `count(column)` skips it ('NULL: the value that is not there').
- **Window function:** a calculation that looks at other rows and still keeps every row, written `function(...) OVER (...)`; `LEAD(x)` gives x of the next row ('Window functions: comparing rows in time'). This page uses two small ones, each explained where it appears.
- **Seed:** the starting number of a random number generator. The same seed gives the same "random" numbers ('Tokens and generation').
- **psql:** PostgreSQL's own tool for typing SQL, which runs inside the database's container.

> **From Maya, head of data:** Two dashboards show two different numbers of active customers, and neither says what "active" means. Worse, our orders only show the people who bought: we cannot see who visited, looked around and left, or who came back a week later. Please give us a table of visits we can practise on, and one written, tested definition of daily and monthly users, of retention and of churn, so that every report gives the same number.

## How to use this page

Everything for this iteration is on this one page. Work from top to bottom, and do not look at the answers before you have answered.

| Step | What you do | Time |
|---|---|---|
| [Quiz before](#quiz-before) | Answer 10 questions about earlier iterations, then check them | 5 min |
| [Theory](#theory) | Read the ideas behind this iteration | 5 min |
| [Practice](#practice) | Make up the visits, count daily and monthly users, compute retention by cohort, churn and three histograms, check the library | 10 min |
| [Quiz after](#quiz-after) | Answer 10 questions about what you did, then check them | 5 min |
| [Interview questions](#interview-questions) | Answer two out loud, then compare with the model answers | 5 min |
| [Finish](#finish) | Write down your scores and what you measured, and save your work | 2 min |
| [Answers](#answers) | All the answers, at the end of the page | |

## Quiz before

All 10 questions come back to what earlier iterations taught. Most are about the SQL that this iteration uses on every line: grouping, counting, NULL, joins, CTEs, indexes, the loader, and the window functions of the phase. Two come from further back: what a seed does, and what makes a job safe to run twice. Each one is marked *review* with the iteration it comes from. Write your answer on the **Your answer** line under each question, or run `uv run python scripts/quiz.py 042` to answer by clicking. Answer all 10 first, and only then check them in [Answers: quiz before](#answers-quiz-before) at the end of this page.

A few words used below: a **table** holds data in rows (records) and columns (kinds of values); a **query** is a question written in SQL, the language of databases; **NULL** is the database's mark for "no value here".

**1.** *(review: 'Tokens and generation')* A script makes up a million lines of a log with random numbers that start from a fixed **seed** (the starting number of the random number generator). You run it today, and again next week on the same computer. What do you get?

- A. Different lines each time, because random numbers never repeat
- B. The same number of lines, but in a different order
- C. An error the second time, because the seed has been used up
- D. Exactly the same lines both times: the same seed gives the same "random" numbers

**Your answer:**

**2.** *(review: 'Joins and their traps')* To see who came back, per **cohort** (the people whose first order falls in the same month), you join each person's first-order row back to ALL their orders. The join gives one row per order. How do you count the people of a cohort?

- A. `count(*)`, because each row is one person
- B. `sum(1)` over the joined rows
- C. `count(DISTINCT person)`, because a person with three orders now has three rows
- D. `count(order_id)`

**Your answer:**

**3.** *(review: 'NULL: the value that is not there')* `SELECT count(*), count(order_delivered_customer_date) FROM orders;` gives 99,441 and 96,476. What does the second number count?

- A. The orders whose delivery date is not NULL: `count(column)` skips the rows where the column is NULL
- B. The different delivery dates
- C. The orders that arrived on time
- D. The rows of the table, minus the canceled orders

**Your answer:**

**4.** *(review: 'SELECT and the order of execution')* You want only the states with more than 5,000 customers: `SELECT customer_state, count(*) FROM customers GROUP BY customer_state ...`. Where does the condition `count(*) > 5000` go, and why?

- A. In `WHERE`, because `WHERE` is where rows are filtered
- B. In `HAVING`: `WHERE` runs before the groups exist, and `HAVING` runs after `GROUP BY`, on the groups
- C. In `ORDER BY`, which runs last
- D. Inside the count: `count(* > 5000)`

**Your answer:**

**5.** *(review: 'Window functions: comparing rows in time')* In `lag(ordered_at) OVER (PARTITION BY person ORDER BY ordered_at)`, what does `PARTITION BY person` do? (**LAG** gives a value from the row before.)

- A. It sorts the people by their names
- B. It removes the people who have only one order
- C. It turns the window into a `GROUP BY`: one row per person
- D. It splits the rows into one group per person, so LAG looks only at the earlier orders of the same person, and gives NULL on each person's first order

**Your answer:**

**6.** *(review: 'CTEs, subqueries and views')* A query starts with `WITH activity AS (...)`, and two later steps read `activity`. What does PostgreSQL 12 or newer do with that **CTE** (named step) by default?

- A. It computes it once and stores its rows while the query runs (the step is "materialized"), and both readers read the stored rows
- B. It computes it twice, once for each reader
- C. It saves it as a permanent table called `activity`
- D. It refuses the query: a CTE may be read only once

**Your answer:**

**7.** *(review: 'Meet the data: load the shop into Postgres')* Why can you run the loader, `uv run python -m orbit.data.shop_db`, twice in a row without ending up with every order twice?

- A. `COPY` skips the rows that are already in the table
- B. The primary keys quietly drop the repeated rows
- C. Inside one transaction it first deletes the tables and creates them again, and only then copies the files in, so every run ends with the same full tables
- D. The second run sees that the tables are full and does nothing

**Your answer:**

**8.** *(review: 'Indexes and query plans')* A job loads two million rows into a new, empty table, and the table needs two **indexes** (sorted lists that find rows without reading the whole table). Which order is usually faster?

- A. Create the indexes first, so that the rows go into the right place while they are loaded
- B. Load the rows first and build the indexes at the end: every index must be updated for each row written, so keeping them during the load costs more than building them once
- C. It makes no difference: an index costs nothing when rows are written
- D. Never build indexes on a loaded table; PostgreSQL builds them by itself when a query needs them

**Your answer:**

**9.** *(review: 'Drill: count things with Python')* `counts = defaultdict(int)` (a Python dictionary that makes a missing key itself), and then `counts[day] += 1` for a day that is not in it yet. What happens?

- A. `KeyError`, because the key is missing
- B. The key is added with the value `None`
- C. Nothing: the line is skipped
- D. The key is created with `int()`, which is 0, and then 1 is added, so it holds 1

**Your answer:**

**10.** *(review: 'A client that survives errors')* A nightly job writes yesterday's visits into a table. It fails halfway, and the scheduler starts it again. Which property must the job have so that the second run does no harm, and what is it called?

- A. It must be fast; this is called low latency
- B. It must wait longer each time; this is called backoff
- C. Running it twice must give the same result as running it once; this is called idempotent
- D. It must run on a graphics card; this is called parallel

**Your answer:**

**Done?** Check yourself in [Answers: quiz before](#answers-quiz-before), then come back and read the theory.

## Theory

What an event table is, how to count the people who use a product, how many of them come back and how many leave, and how to draw the answer as a histogram. Every new word is explained the first time it appears.

### 1. Visits that we make up, and what in them is real

An **event** is a small record of one thing that happened at one moment: "visitor X looked at product Y at 16:15:42". A product company stores its events in one long table, one row per event, and asks almost every question about its users from it. The Olist orders cannot do this: they hold the 99,441 orders, so they show who **bought**, but not who **visited**, looked at three products and left, or came back a week later.

So this iteration starts with a script, [`src/orbit/data/visits.py`](../../src/orbit/data/visits.py), that **makes up** such visits and writes them into the table `events`. It uses a fixed **seed** (the starting number of its random number generator, 42), so everyone who runs it gets exactly the same 2,254,178 rows. What is real and what is made up:

| Real (from Olist) | Made up by the script |
|---|---|
| the 26,271 orders placed from April to July 2018, their exact moments, the products in them | every page view, basket and checkout |
| the buyers (their `customer_unique_id`) and their states | 150,000 visitors who never buy (their ids start with `v`) |
| | every other visit of a buyer, and every step before a payment |
| | devices, traffic channels, and three days without events |

Every real order becomes the last step of a made-up visit of its buyer: some page views, its products put into the basket, a checkout, and the **payment** at exactly the moment of the real order. One buyer from Minas Gerais (state MG), as `01_look_at_events.sql` shows it:

```
 event_time             | event_type  | device  | channel | state
 2018-05-05 14:35:37-03 | page_view   | desktop | social  | MG     <- Saturday: looks at 4 products
 ...
 2018-05-07 16:15:42-03 | page_view   | desktop | search  | MG     <- Monday: comes back,
 2018-05-07 16:16:30-03 | add_to_cart | desktop | search  | MG        puts one in the basket,
 2018-05-07 16:16:48-03 | checkout    | desktop | search  | MG        goes to the checkout
 2018-05-07 16:17:00-03 | payment     | desktop | search  | MG     <- the real order 6b58f352, 16:17:00
```

The table has one row per event, with these columns: `event_id` (1, 2, 3 ... in time order), `visitor_id`, `event_time`, `event_type` (`page_view`, `add_to_cart`, `checkout` or `payment`), `device` (mobile, desktop, tablet), `channel` (where the visit came from: search, ads, social, direct, email), `state` (the visitor's state), `product_id` (for views and baskets) and `order_id` (for payments: the real order). `event_time` has the type **timestamptz**: a moment in time, stored in **UTC** (the world's reference clock), which Brazil's clocks are 3 to 5 hours behind. The shop's day is a day on **Brasilia time**, the clock of Sao Paulo, so every query of this page reads `event_time AT TIME ZONE 'America/Sao_Paulo'`: "this moment, on Sao Paulo's clock". Without it, a visit at 22:00 in Sao Paulo (01:00 UTC) would count on the next day. Time zones get a whole iteration, 'Time, dates and missing days'.

The script builds in, on purpose, the patterns that real products show and that the next iterations of this phase need. Busier on Mondays, quieter on Saturdays; busy in the evening on the visitor's own clock. Three kinds of visitors: **casual** ones (86% of the made-up ones) who come once or twice, **regular** ones who come for a few weeks and stop, and **loyal** ones who come almost every day. Many page views, fewer baskets, fewer checkouts, few payments. Visits made of **sessions** (one sitting: events less than 30 minutes apart). And three days with no events at all, 16 May, 3 and 4 July 2018: in our story, the website's tracking code was broken. The real orders go on on those days, so 829 of the 26,271 orders have no payment event. Think of a shop's door counter that broke for three days: the till still rang.

One more thing to know: the tracking "started" on 1 April 2018. Everyone seen in April is seen for the first time, so April's numbers start low and grow while the regular and loyal visitors pile up.

### 2. Active users: DAU, WAU and MAU

A visitor is **active** on a day if they have at least one event on that day. This is a choice, and the first thing to say in an interview: a company may count only people who logged in, or only those who did something that matters (a search, a basket). We count any event; a single page view is enough. Two dashboards with two definitions of "active" give two numbers, which is Maya's problem.

- **DAU** (daily active users): the number of **different** visitors active on one day. Written in SQL: `count(DISTINCT visitor_id)` per day. Not `count(*)`: that counts events, and one visitor makes a dozen.
- **WAU** (weekly active users): the different visitors active at least once in a week.
- **MAU** (monthly active users): the different visitors active at least once in a calendar month.

Our numbers, from `02_active_users.sql`: on Monday 14 May 2018 the DAU was 4,743, on Saturday 19 May 3,514 (the weekly rhythm), and the list has **no row** for 16 May: a day without events disappears from a `GROUP BY`, it does not show up as 0. 'Time, dates and missing days' fills such holes.

| Month | Days with events | Average DAU | MAU | Stickiness |
|---|---|---|---|---|
| April 2018 | 30 | 2,740 | 44,497 | 0.062 |
| May 2018 | 30 | 4,164 | 54,010 | 0.077 |
| June 2018 | 30 | 4,913 | 57,792 | 0.085 |
| July 2018 | 29 | 5,488 | 58,558 | 0.094 |

**MAU is not the sum of the DAUs.** In June the 30 DAUs add up to 147,375, but the MAU is 57,792. The sum counts a person once for every day they came; MAU counts them once. Like a gym: 30 daily visitor counts add up to far more than the number of members, because members come many times. The same holds for any distinct count: it cannot be added up over days, and it cannot be averaged from smaller groups. To get MAU you count the different visitors of the whole month again.

### 3. Stickiness: how often do this month's users come?

**Stickiness** is the average DAU divided by the MAU:

```
stickiness = average DAU / MAU
```

Read it as "the share of this month's users who come on a typical day". For July 2018: 5,488 ÷ 58,558 = 0.094. So on a typical July day, 9.4% of July's users visited the shop. A messaging app that people open every day has a stickiness near 0.5 or more; a shop that people visit when they need something has a low one, and ours is low.

A second way to read it: average DAU × days = the sum of the DAUs, so stickiness × days in the month = the sum of the DAUs ÷ MAU = the average number of days a user of this month came. For June: 0.085 × 30 = 2.55, and indeed 147,375 ÷ 57,792 = 2.55 days. Our stickiness grows from 0.062 to 0.094 because loyal visitors pile up after the tracking started; it does not mean that the shop got better. A ratio can move because its top moved or because its bottom moved: always look at DAU and MAU next to it.

### 4. Cohorts and retention

A **cohort** is a group of people who started at the same time, like the pupils who started school in the same year. Here a visitor's **first day** is the day of their first event, the visitor's "signup" (the shop has no accounts), and the **signup cohort** is everyone whose first day falls in the same month (or week). **Day N** is the date N days after a visitor's first day; the first day itself is day 0.

**Day-N retention** of a cohort is the share of its visitors who are active exactly on day N:

```
day-N retention = (visitors of the cohort active on day N) / (visitors of the cohort whose day N is inside the data)
```

For the April cohort and day 7: 2,618 of its 44,497 visitors were active exactly 7 days after their first day, and all 44,497 have their day 7 inside the data, so day-7 retention is 2,618 ÷ 44,497 = 5.9%. The query, in `03_retention.sql`, works in four named steps: (1) one row per visitor and active day, (2) each visitor's first day, (3) one row per visitor with yes or no for "active on day 1, 7, 30" (`bool_or`, true if the condition holds on at least one of the visitor's rows), (4) per cohort, the shares. The result:

| Cohort | Visitors | Day 1 | Day 7 | Day 30 |
|---|---|---|---|---|
| April 2018 | 44,497 | 9.2% | 5.9% | 3.2% |
| May 2018 | 43,654 | 8.2% | 5.7% | 3.1% |
| June 2018 | 42,833 | 8.5% | 5.0% | 2.8% |
| July 2018 | 42,138 | 8.2% | 5.7% | 3.7% (only 1,349 can be judged) |

Read it like a school photo taken every year: each row is one class, and each column says how many of that class are still in the picture after 1, 7 and 30 days. Retention falls with N and then flattens: most people who will drop out drop out early.

**The trap of the young cohorts.** Our data ends on 31 July. A visitor who came first on 15 July has their day 30 on 14 August, which we cannot see. If we divide by the whole cohort anyway, July's day-30 retention is 50 ÷ 42,138 = 0.1%, as if almost nobody came back. Only the 1,349 visitors who came first on 1 July have a day 30 inside the data (31 July), and 50 of them came back: 3.7%. So the bottom of the formula counts only the **eligible** visitors, those whose day N is inside the data. (With only 1,349 of them, the 3.7% is also shaky: a small group gives a noisy share.) The same trap waits in the cohort table of 'Joins and their traps': its newest cohorts look worse only because time ran out.

**Holes in the data show up as dips.** In weekly cohorts (`date_trunc('week', d)` gives the Monday of d's week), day-7 retention is between 5.3% and 6.3% for most weeks, but 3.6% for the week of 25 June. For a visitor who came first on Tuesday 26 June, day 7 is Tuesday 3 July: a day without events. Nobody could be seen coming back on it. The week of 7 May dips to 4.9% for the same reason (its day 7 includes 16 May). The dip is a broken counter, not a change in people. Before you explain a drop, check the data.

**Exactly on day 7, or on day 7 or later?** Two definitions are in use:

- **Exact-day** (also called classic or "on" retention): active exactly on day N. April: 5.9%.
- **"On or after"** (also called unbounded or rolling retention): active on day N or on any later day. April: 15,095 ÷ 44,497 = 33.9%.

The second is much bigger, because it counts anyone who came back at any time in the four months. It also grows as the data grows, and it can only fall when old data is deleted. Mixpanel, a product analytics tool, uses "on or after" as the default in its retention report. Neither is wrong: say which one you mean.

### 5. Churn: who stopped coming

A visitor **churned** in a month if they were active in the previous month and not in this one: "active last month, not this month". The **churn rate** is

```
churn rate = (visitors active last month and not this month) / (visitors active last month)
```

April to May: 44,497 visitors were active in April, and 34,141 of them were not active in May, so the churn rate is 34,141 ÷ 44,497 = 76.7%. In SQL (`04_churn.sql`): one row per visitor and active month, then a LEFT JOIN of each April row to the same visitor's May row; where the May side is NULL, the visitor churned. May to June: 75.5%; June to July: 75.0%. July cannot be computed: its next month, August, is not in the data, so every July visitor would look churned. The same trap as the young cohorts.

The churn of a shop's visitors is high, because most of them are casual: they came once for one thing. A subscription product (a streaming service, a newspaper) defines churn as a cancelled subscription and has a clear date. A shop has no cancel button, so churn is always "not active for some time", and the time must be chosen: a month for visits, often 90 or 180 days for purchases.

**Where this month's users come from.** Every visitor active in a month is one of three:

- **new:** active for the first time ever;
- **retained:** active this month and the month before;
- **resurrected:** active this month, not the month before, but in some month before that (they came back after a break, for example after an e-mail from the shop).

```
MAU this month = new + retained + resurrected
churned this month = MAU last month - retained
```

June 2018: 42,833 new + 13,207 retained + 1,752 resurrected = 57,792, the MAU of June. And the churned of June are May's 54,010 minus the 13,207 retained = 40,803. This split (sometimes called **growth accounting**) answers "why did MAU grow?": in our shop, because new visitors arrive faster than old ones churn.

### 6. Histograms, and two more definitions: CTR and dwell time

A **histogram** counts how many things fall into each range of values, each **bucket**: "102,501 visitors came on 1 day, 37,242 on 2 days, ...". In SQL it takes two steps of `GROUP BY`: first count per person (how many days did this visitor come?), then count the people per count (how many visitors came on 1 day, on 2 days?). Wide ranges are put into buckets with `CASE WHEN days <= 7 THEN '4-7' ... END`, which gives the value of the first condition that is true.

| Active days | Visitors | Share |
|---|---|---|
| 1 | 102,501 | 59.2% |
| 2 | 37,242 | 21.5% |
| 3 | 10,760 | 6.2% |
| 4 to 7 | 10,915 | 6.3% |
| 8 to 14 | 6,072 | 3.5% |
| 15 to 30 | 2,951 | 1.7% |
| more than 30 | 2,681 | 1.5% |

The shape is typical of products: a tall bar at 1 and a long thin tail of a few very active people. The average hides it, so show the histogram. The **real** customers, all Olist orders from 2016 to 2018, have an even steeper one: 93,099 people placed 1 order, 2,745 placed 2, 203 placed 3, and one person placed 17. (The person is `customer_unique_id`: Olist gives a new `customer_id` to every order.)

Two more words that interviewers put next to retention:

- **CTR** (click-through rate) = clicks ÷ times shown. A product shown 1,000 times in search results and clicked 30 times has a CTR of 30 ÷ 1,000 = 3%. Our events have no "shown" rows (no list of what was on the screen), so we cannot compute it here; the phases on recommendations and ads have that data.
- **Dwell time**: how long a visitor stays on a page (or an item) before doing the next thing. We measure it as the time from a page view to the visitor's next event in the same session, with `LEAD(event_time)` (the time of the next row of the same visitor). The last page of a session has no next event in that session, so its dwell time is unknown and is left out. Our median (the middle value: half the page views were shorter) is 41 seconds; 9.2% of the page views lasted under 10 seconds, often a sign that the page was not what the visitor wanted. A long dwell time can mean interest, or a confusing page: a metric needs a question.

### 7. The same idea on the real orders

'Joins and their traps' counted, per monthly cohort of first orders, who came back within 90 days. `06_order_cohorts.sql` builds the usual **cohort table** instead: one row per cohort, one column per month since the first order, each cell "placed an order in month N". For the cohort of May 2017 (3,596 people): 0.50% ordered again one month later, 0.50% two months later, 0.39% three months later and 0.42% six months later. Compare with the made-up visits: 5.9% of April's visitors came back on exactly day 7. People **visit** again far more often than they **buy** again, and in this marketplace almost nobody buys twice. That is why 'Most popular, and how to keep score', in a much later phase, uses the made-up visits as the shoppers' history.

### Key terms

| Term | Meaning |
|---|---|
| **Event** | A small record of one thing that happened at one moment, such as one page view; an event table has one row per event |
| **Active user** | A user with at least one event (or one chosen kind of event) in a period; the definition must be written down |
| **DAU / WAU / MAU** | The number of different users active on a day / in a week / in a calendar month |
| **Stickiness** | Average DAU ÷ MAU: the share of this month's users who come on a typical day |
| **Cohort** | A group of people who started at the same time, such as everyone whose first visit was in April |
| **Signup cohort** | A cohort by the day of the first visit (or the signup); the most common way to group users for retention |
| **Day-N retention** | The share of a cohort active exactly N days after their first day, counted among those whose day N is inside the data |
| **"On or after" retention** | The share of a cohort active on day N or on any later day; also called unbounded or rolling retention |
| **Eligible** | A user whose day N (or next month) is inside the data, so that we can see whether they came back |
| **Churn** | Stopping: active in one period and not in the next; churn rate = churned ÷ active in the earlier period |
| **New / retained / resurrected** | Active for the first time / active this period and the one before / active this period after a break |
| **Growth accounting** | Splitting each period's active users into new, retained and resurrected, and counting the churned |
| **Histogram** | A count of how many things fall into each bucket (range) of values |
| **CTR (click-through rate)** | Clicks ÷ times shown |
| **Dwell time** | How long a user stays on a page or item before the next action |
| **Session** | One sitting of a visitor: events less than 30 minutes apart |
| **timestamptz** | PostgreSQL's type for a moment in time, stored in UTC and shown on the clock the session asks for |
| **AT TIME ZONE** | Reads a moment on a given clock: event_time AT TIME ZONE 'America/Sao_Paulo' is the shop's local time |

### Common mistakes

- Counting events instead of people: `count(*)` instead of `count(DISTINCT visitor_id)`.
- Adding up DAUs to get MAU, or averaging weekly distinct counts to get a monthly one. Distinct counts do not add up.
- Not writing down what "active" means; two dashboards with two definitions disagree.
- Taking the day from the UTC moment: a visit at 22:00 in Sao Paulo lands on the next day.
- Dividing day-30 retention by the whole cohort when the young part of it has not lived 30 days yet (July: 0.1% instead of 3.7%).
- Computing churn for the last month of the data: its next month is unknown, so everyone looks churned.
- Reading a dip in retention as a change in people when the data has a hole (the week of 25 June: 3.6%).
- Mixing exact-day and "on or after" retention (5.9% against 33.9%) without saying which.
- Reading a rising stickiness as better engagement, when only the bottom of the ratio changed.
- Showing the average number of visits instead of the histogram; the average hides the tall bar at 1.
- Forgetting that a day without events has no row in a `GROUP BY`, so it is missing, not zero.
- In the Olist data, counting customers by `customer_id`, which is new for every order.

### Read more

- PostgreSQL docs, [*Aggregate Functions*](https://www.postgresql.org/docs/current/functions-aggregate.html): `count(DISTINCT ...)`, `bool_or`, `percentile_cont`.
- PostgreSQL docs, [*Value Expressions*](https://www.postgresql.org/docs/current/sql-expressions.html): look for "Aggregate Expressions" and the `FILTER` clause.
- PostgreSQL docs, [*Date/Time Functions and Operators*](https://www.postgresql.org/docs/current/functions-datetime.html): `date_trunc` and `AT TIME ZONE`.
- Andrew Chen, [*DAU/MAU is an important metric, but here's where it fails*](https://andrewchen.com/dau-mau-is-an-important-metric-but-heres-where-it-fails/): what stickiness says and what it hides.
- Mixpanel docs, [*Retention*](https://docs.mixpanel.com/docs/reports/retention): "on", "on or after" and other ways to count retention.

## Practice

Everything runs in one **terminal** (the text window where you type commands), in the project folder: `cd ~/orbit`, with the database running (`docker compose -f infra/docker-compose.yml ps` says `healthy`). No graphics card is needed.

The SQL of this iteration is in the folder [`sql/042-product-metrics-active-users-retention-churn/`](../../sql/042-product-metrics-active-users-retention-churn/). Every file starts with a comment that says how to run it and what it does. They all run the same way: **psql** (PostgreSQL's tool for SQL) inside the container reads the file from this computer:

```bash
docker exec -i orbit-postgres psql -U orbit -d orbit < sql/042-product-metrics-active-users-retention-churn/FILE.sql
```

(`docker exec -i` runs a command inside the container `orbit-postgres` and passes it what comes after `<`, the file; `-U orbit` is the user, `-d orbit` the database.) The six practice files only read.

**What stays in the database after this practice:** the table `events` with its two indexes, about 500 MB on disk. It is part of the product: the next iterations of this phase use it ('Funnels and pivots', 'Sessions, streaks and overlaps', 'Time, dates and missing days'). To remove it: `DROP TABLE events;`. The shop's loader does not touch it, and the generator makes exactly the same table again whenever you run it.

### 1. Make up the visits (2 min)

Open [`src/orbit/data/visits.py`](../../src/orbit/data/visits.py) and read the text at its top: how to run it, its six steps, what is real and what is made up, and the patterns built in. Then run it:

```bash
uv run python -m orbit.data.visits
```

It reads the real orders of April to July 2018 and all products, makes up the visitors and their sessions, and writes the table in one **transaction** (all or nothing): it deletes the old table if there is one, creates it, loads the rows with **COPY** (PostgreSQL's command for loading many rows in one go) and builds two **indexes** (sorted lists that find rows without reading the whole table), on `(visitor_id, event_time)` and on `event_time`. It takes about 45 seconds and prints:

```
events      2,254,178
visitors    173,122  (casual 140,524, loyal 6,983, regular 25,615)
sessions    606,021  (by the 30-minute rule)
steps       page_view 2,094,359, add_to_cart 90,100, checkout 44,277, payment 25,442
days        119 with events, from 2018-04-01 to 2018-07-31 (Brasilia clock)
no events   2018-05-16, 2018-07-03, 2018-07-04 (the tracking outage)
lost        829 real orders of the window have no payment event
made up in 29.5 s
wrote table events in 16.4 s
```

The times are medians of 3 runs on our server. We ran it three times and compared a checksum of the whole table (an `md5` over every row in order): the same every time, `40bbc130...`. So it is safe to run twice, and your table is ours. `--dry-run` makes up the events and prints this summary without writing anything. The "sessions" line (a **session** is one sitting of a visitor) is a promise for 'Sessions, streaks and overlaps': a correct query that starts a new session after 30 quiet minutes must find exactly 606,021.

### 2. Look at the events (1 min)

```bash
docker exec -i orbit-postgres psql -U orbit -d orbit < sql/042-product-metrics-active-users-retention-churn/01_look_at_events.sql
```

[`01_look_at_events.sql`](../../sql/042-product-metrics-active-users-retention-churn/01_look_at_events.sql) shows the 8 events of the buyer from MG (theory, part 1), counts the events per step, and checks the made-up payments against the real orders:

```
 visitors | made_up_visitors | buyers
   173122 |           147386 |  25067

 payments | with_a_real_order | same_moment
    25442 |             25442 |       25442
```

Every one of the 25,442 payments names a real order, at exactly its moment. (25,442 + the 829 lost on the outage days = the 26,271 orders of the four months.) The file sets `SET TIME ZONE 'America/Sao_Paulo'`, so psql shows the times on the shop's clock, with `-03` at the end: 3 hours behind UTC.

### 3. Daily and monthly users (2 min)

```bash
docker exec -i orbit-postgres psql -U orbit -d orbit < sql/042-product-metrics-active-users-retention-churn/02_active_users.sql
```

[`02_active_users.sql`](../../sql/042-product-metrics-active-users-retention-churn/02_active_users.sql) prints the **DAU** (daily active users: different visitors per day) of 10 to 23 May, the table of average DAU, **MAU** (monthly active users) and **stickiness** (average DAU ÷ MAU) from part 2 of the theory, and the sum of June's DAUs next to June's MAU: 147,375 against 57,792. Look in the first list for Saturday (the lowest) and for 16 May (missing: no row). Read how every query gets the shop's day: `(event_time AT TIME ZONE 'America/Sao_Paulo')::date`, the date of the moment on Sao Paulo's clock.

### 4. Retention by cohort (2 min)

```bash
docker exec -i orbit-postgres psql -U orbit -d orbit < sql/042-product-metrics-active-users-retention-churn/03_retention.sql
```

[`03_retention.sql`](../../sql/042-product-metrics-active-users-retention-churn/03_retention.sql) answers the interview question "day-1, day-7 and day-30 retention by signup cohort" (a **cohort** is everyone whose first visit fell in the same month; **day-N retention** is the share of them active exactly N days later). Read its first query from top to bottom: the four named steps of theory part 4, and `count(*) FILTER (WHERE p.first_day + 30 <= d.last_day)` at the bottom of each share, which keeps only the **eligible** visitors. Then the three other parts: the same day-30 share divided by the whole cohort (July: 0.1%, the trap), weekly cohorts with their dips at 7 May (4.9%) and 25 June (3.6%), and the April cohort counted "exactly on day 7" (5.9%) and "on day 7 or later" (33.9%).

The first query took **1.8 s** on our server (median of 5 runs, after one run to warm up) for 2,254,178 events.

### 5. Churn and histograms (2 min)

```bash
docker exec -i orbit-postgres psql -U orbit -d orbit < sql/042-product-metrics-active-users-retention-churn/04_churn.sql
docker exec -i orbit-postgres psql -U orbit -d orbit < sql/042-product-metrics-active-users-retention-churn/05_histograms.sql
```

[`04_churn.sql`](../../sql/042-product-metrics-active-users-retention-churn/04_churn.sql) prints the monthly **churn** (active last month, not this month) for April, May and June (76.7%, 75.5%, 75.0%; July is left out on purpose), and the split of every month into new, retained and resurrected visitors:

```
   month    |  mau  |  new  | retained | resurrected | churned
 2018-04-01 | 44497 | 44497 |        0 |           0 |
 2018-05-01 | 54010 | 43654 |    10356 |           0 |   34141
 2018-06-01 | 57792 | 42833 |    13207 |        1752 |   40803
 2018-07-01 | 58558 | 42138 |    14452 |        1968 |   43340
```

Check one row by hand: 42,833 + 13,207 + 1,752 = 57,792. Nobody is resurrected in May: a break needs a month in between, and April is the first month.

[`05_histograms.sql`](../../sql/042-product-metrics-active-users-retention-churn/05_histograms.sql) prints the three **histograms** (counts per bucket of values) of theory part 6: visitors by active days, real customers by number of orders, and the **dwell time** on a page (the time to the next event in the same session, found with `LEAD`), with its median of 41 seconds. In the dwell-time query, see how `seconds <= 30 * 60` leaves out the next event when it belongs to another session.

### 6. The real orders, the tests and the library (1 min)

```bash
docker exec -i orbit-postgres psql -U orbit -d orbit < sql/042-product-metrics-active-users-retention-churn/06_order_cohorts.sql
uv run pytest tests/test_visits.py
uv run python -m orbit.data.question_library
```

The first command prints the cohort table of the real orders of 2017 (theory part 7): between 0.09% and 0.69% of each cohort ordered again in a later month. The second runs the 14 tests of the generator, [`tests/test_visits.py`](../../tests/test_visits.py), in under a second and without a database: they give the generator a few made-up orders and 1,500 made-up visitors, and check that the same seed gives the same events, that every order becomes exactly one payment at its own moment, that a sessionization by the 30-minute rule finds exactly the sessions the generator reports, that nothing falls on the outage days, that the funnel drops at every step, that some visitors come back and some have streaks of three days in a row, and that the evening is busier than the night on each visitor's own clock.

The last command checks the **question library** of this phase: every question about the shop in plain English, next to its checked query and the number of rows of its answer. This iteration adds twelve entries in [`library.sql`](../../sql/042-product-metrics-active-users-retention-churn/library.sql), from `visitors_and_buyers` to `order_cohorts_2017_repeat_months`. Ten of them read `events`, so they fail with `relation "events" does not exist` until step 1 has run. The script runs each entry read-only and prints `OK` with its rows, for example `OK    retention_d1_d7_d30_by_monthly_cohort         4 rows`.

### What you built

- The generator of made-up visits, with a fixed seed and a command line, safe to run twice: [`src/orbit/data/visits.py`](../../src/orbit/data/visits.py)
- The table `events` in the shop's database: 2,254,178 events of 173,122 visitors, real payments included, used by the next iterations of this phase
- Six SQL files: a first look, DAU, MAU and stickiness, retention by cohort, churn and growth accounting, three histograms, and the cohorts of the real orders: [`sql/042-product-metrics-active-users-retention-churn/`](../../sql/042-product-metrics-active-users-retention-churn/)
- Twelve questions with their checked queries for the question library: [`library.sql`](../../sql/042-product-metrics-active-users-retention-churn/library.sql)
- Tests that need no database: [`tests/test_visits.py`](../../tests/test_visits.py)

**For the assistant:** visits, baskets and checkouts are in `events`, and they are made up; only the payments (with their `order_id`) are real. A day is a day on Brasilia's clock: `(event_time AT TIME ZONE 'America/Sao_Paulo')::date`. Active means at least one event. Retention is exact-day retention among eligible visitors unless the question says otherwise. 16 May, 3 and 4 July 2018 have no events.

## Quiz after

These questions are about what you built and saw. Write your answer on the **Your answer** line under each question. Answer all 10 first, and only then check them in [Answers: quiz after](#answers-quiz-after) at the end of this page.

Reminder: **DAU** and **MAU** are the different visitors active on a day and in a month; **stickiness** is average DAU ÷ MAU; a **cohort** is everyone whose first visit fell in the same month or week; **day-N retention** is the share of a cohort active exactly N days after their first day; **churned** means active last month and not this month; a **session** is one sitting of a visitor (events less than 30 minutes apart); **dwell time** is how long a visitor stays on a page before the next step; a **histogram** counts how many things fall into each range of values.

**1.** In June 2018 the 30 DAUs add up to 147,375, but June's MAU is 57,792. Why so different?

- A. The sum counts a visitor once for every day they came; MAU counts each visitor once for the whole month
- B. The sum counts events, MAU counts visitors
- C. MAU leaves out the made-up visitors
- D. Two of June's days had no events

**Your answer:**

**2.** July's stickiness is 5,488 ÷ 58,558 = 0.094. What does that mean?

- A. On a typical July day, 9.4% of July's users visited the shop
- B. 9.4% of the visitors paid for an order
- C. 9.4% of July's users came on every day of July
- D. The shop lost 9.4% of its users in July

**Your answer:**

**3.** Divided by all 42,138 visitors of the July cohort, its day-30 retention is 0.1%; counted only among the 1,349 eligible visitors, it is 3.7%. Why is 3.7% the right one?

- A. The made-up July visitors are of the casual kind
- B. 0.1% is right; 3.7% only counts the loyal visitors
- C. July has a day without events
- D. The data ends on 31 July, so only the visitors who came first on 1 July have a day 30 we can see; the others cannot be judged yet and do not belong in the bottom of the share

**Your answer:**

**4.** The weekly cohort of 25 June has a day-7 retention of 3.6%, while most other weeks have between 5.3% and 6.3%. What is the most likely reason?

- A. People who came in late June liked the shop less
- B. That week had more casual visitors
- C. For many of its visitors, day 7 falls on 3 or 4 July, days without any events: nobody could be seen coming back on them
- D. The week of 25 June is not a whole week

**Your answer:**

**5.** For the April cohort, "came back exactly on day 7" gives 5.9%, and "came back on day 7 or any later day" gives 33.9%. Why is the second so much bigger?

- A. The second counts each visit, the first each visitor
- B. The second includes day 0
- C. The second counts everyone who came back on any of the days from day 7 to the end of July; the first counts only one day
- D. The second divides by fewer visitors

**Your answer:**

**6.** `04_churn.sql` computes churn for April, May and June, but not for July. Why?

- A. Churn of July needs August, which is not in the data: every July visitor would look churned
- B. July has only 29 days with events
- C. July's visitors were all new
- D. The LEFT JOIN cannot reach the last month

**Your answer:**

**7.** June's 57,792 active visitors split into 42,833 new, 13,207 retained and 1,752 resurrected. Who is a resurrected visitor of June?

- A. A visitor whose first visit was in June
- B. A visitor active in June, not active in May, but active in some month before May
- C. A visitor active in May and in June
- D. A visitor active in May but not in June

**Your answer:**

**8.** The histogram of real customers by number of orders (93,099 with 1, 2,745 with 2, ...) is built with two `GROUP BY` steps. Why two?

- A. The first removes the canceled orders, the second the duplicates
- B. The first counts the orders of each person (per `customer_unique_id`); the second counts how many people have each number of orders
- C. PostgreSQL cannot count more than once in one step
- D. One step per table: orders, then customers

**Your answer:**

**9.** The dwell-time query leaves out the last page view of every session. Why?

- A. The last page is always the payment page
- B. Its dwell time is always zero
- C. It would count the session twice
- D. Nothing comes after it in the same session, so how long the visitor stayed on it is unknown: the next event is in another session, or there is none

**Your answer:**

**10.** All 25,442 payment events match a real order at its exact moment, but 829 of the 26,271 orders of the four months have no payment event. Why?

- A. Those orders were canceled
- B. Their buyers were made-up visitors
- C. They were placed on 16 May, 3 or 4 July, the days on which, in our story, the tracking was broken, so the generator deleted every event of those days
- D. The generator lost them because of the seed

**Your answer:**

**Done?** Check yourself in [Answers: quiz after](#answers-quiz-after).

## Interview questions

After this iteration you can answer these. Pick two, say your answer out loud in under 2 minutes, then compare with the [model answers](#answers-interview-questions) at the end of this page.

A few words appear in almost every question:

- **Active user:** a user with at least one event (or one chosen kind of event) in a period. **DAU / MAU:** different active users per day / per month.
- **Cohort:** users who started at the same time. **Retention:** the share of a cohort still active N days (or months) later.
- **Churn:** active in one period, not in the next.
- **Event table:** one row per thing a user did, with the user, the time and the kind of event.
- **Histogram:** a count of how many things fall into each range of values (each bucket).

### Data engineering

**1. Calculate day-1, day-7 and day-30 retention by signup cohort.**

*Think of the steps: one row per user and active day, each user's first day, a yes or no for each day N, and the share per cohort. Then think of the users whose day N has not happened yet.*

**2. How do you calculate DAU, MAU and stickiness? What do they tell you, and what can mislead?**

*Think of the definition of "active", of distinct counts, of the time zone of a "day", and of a ratio whose bottom can move.*

**3. Write a query for churn: users active last month and not this month.**

*Think of one row per user and month, a LEFT JOIN to the next month, and the last month of the data.*

**4. Build a histogram of users by their number of orders.**

*Think of two GROUP BY steps, of buckets for the long tail, and of which id names a person.*

### Machine learning engineering

**5. Define CTR, dwell time and retention. What are their traps?**

*Think of what is on top and what is at the bottom of each one, and of what each can hide.*

**6. With joins and aggregate functions, build a cohort table of how many customers come back.**

*Think of the grain of each step, the fan-out after joining back, count DISTINCT, and the young cohorts.*

### From the question banks

The folder [questions/](../../questions/) holds three lists of interview questions, with an estimate of how often each one is asked: **AI** (AI engineering), **DE** (data engineering) and **ML** (machine learning engineering). The number is the question's number in its list. This iteration prepares you for the questions below. Ask yourself each one. The last column says where on this page the answer is.

| Bank | Question | Where the answer is |
|---|---|---|
| DE 11 | Calculate DAU and MAU, and the stickiness DAU/MAU | [Interview question 2](#answers-interview-questions), [Theory, parts 2 and 3](#2-active-users-dau-wau-and-mau), [Practice, step 3](#3-daily-and-monthly-users-2-min) |
| DE 12 | Calculate day-1, day-7 and day-30 retention by cohort | [Interview question 1](#answers-interview-questions), [Theory, part 4](#4-cohorts-and-retention), [Practice, step 4](#4-retention-by-cohort-2-min) |
| DE 39 | Build a histogram of users by their number of orders | [Interview question 4](#answers-interview-questions), [Theory, part 6](#6-histograms-and-two-more-definitions-ctr-and-dwell-time), [Practice, step 5](#5-churn-and-histograms-2-min) |
| DE 41 | Find the churned users: active last month, not active this month | [Interview question 3](#answers-interview-questions), [Theory, part 5](#5-churn-who-stopped-coming), [Practice, step 5](#5-churn-and-histograms-2-min) |
| ML 452 | Define CTR, dwell time and retention | [Interview question 5](#answers-interview-questions), [Theory, parts 4 and 6](#6-histograms-and-two-more-definitions-ctr-and-dwell-time) |
| ML 457 | Use joins and aggregate functions to build retention cohorts | [Interview question 6](#answers-interview-questions), [Theory, parts 4 and 7](#7-the-same-idea-on-the-real-orders), [Practice, steps 4 and 6](#4-retention-by-cohort-2-min) |

## Finish

1. Add a row for this iteration to the [progress table](../README.md#progress), with your two quiz scores and the date, for example:

```
| 042 | [Product metrics: active users, retention, churn](phase-04-analytics-sql/042-product-metrics-active-users-retention-churn.md) | Build | 6/10 | 9/10 | 2027-02-03 |
```

2. Add what you measured to the [scoreboard](../../docs/scoreboard.md), with your own numbers from steps 1 and 4 of the practice (put the next free number in the first column):

```
| N | 042 · Product metrics: active users, retention, churn | Day-1, day-7 and day-30 retention by monthly cohort over 2,254,178 made-up events, median of 5 runs | 1.8 s | none yet | the first query of `sql/042-product-metrics-active-users-retention-churn/03_retention.sql`, with `\timing on` in psql |
| N+1 | 042 · Product metrics: active users, retention, churn | Making up and writing the table events (2,254,178 rows), median of 3 runs | 29.5 s + 16.4 s | none yet | `uv run python -m orbit.data.visits` |
```

3. Update the counts in the README (how many iterations you have finished, how ready you are for each interview, how far the next milestone is):

```bash
uv run python scripts/build_roadmap.py
```

4. Save a snapshot of your work in git (the project's history) and upload it:

```bash
git status
git add -A
git commit -m "Iteration 042: Product metrics: active users, retention, churn"
git push
```

## Answers

Open each part only after you have answered its questions.

### Answers: quiz before

**1. D.** Taught in 'Tokens and generation', in the model answer on reproducible output: a seed is the starting number of the random number generator, and the same seed gives the same "random" dice rolls every time, like shuffling a deck in exactly the same way. 'Drill: count things with Python' used it to make the same million log lines for everyone. This iteration's generator uses the seed 42, so everyone gets the same 2,254,178 events.
*Why not the others:* A: random numbers from a generator do repeat when the seed repeats; that is the point of a seed. B: the order comes from the same numbers, so it is the same too. C: a seed is not used up; it is only a starting point.

**2. C.** Taught in 'Joins and their traps', interview question 6. Joining the first-order row back to all orders fans out on purpose, one row per order, so a person with three orders has three rows; `count(DISTINCT person)` counts each person once. This iteration's retention query does the same with visitors and their active days, and uses `count(*)` only after it has made one row per visitor.
*Why not the others:* A: after the join a row is one order, not one person. B: `sum(1)` is the same as `count(*)`. D: it counts orders.

**3. A.** Taught in 'NULL: the value that is not there': `count(*)` counts rows, `count(column)` counts only the rows where that column is not NULL, so 99,441 − 96,476 = 2,965 orders have no delivery date. This iteration counts with `count(*) FILTER (WHERE ...)`, which counts the rows for which a condition is true.
*Why not the others:* B: that would be `count(DISTINCT ...)`. C: nothing in the query compares dates. D: canceled orders are rows like the others; `count(*)` counts them.

**4. B.** Taught in 'SELECT and the order of execution': the database runs FROM, WHERE, GROUP BY, HAVING, SELECT, ORDER BY, in that order. `WHERE` filters single rows before any group exists, so it cannot see `count(*)`; `HAVING` filters the groups. This iteration filters rows with `WHERE` (one month) and groups afterwards.
*Why not the others:* A: `WHERE count(*) > 5000` is refused: aggregate functions are not allowed in WHERE. C: ORDER BY sorts; it removes nothing. D: that is not SQL.

**5. D.** Taught in 'Window functions: comparing rows in time': `PARTITION BY` splits the rows into groups that do not see each other, and the window starts again in each one. So LAG never looks at another person's orders, and it gives NULL on each person's first order. This iteration's dwell-time query uses `LEAD(event_time) OVER (PARTITION BY visitor_id ORDER BY event_time, event_id)` in the same way.
*Why not the others:* A: the order inside a partition comes from `ORDER BY`, and it is by time. B: a window removes no rows. C: a window keeps every row; that is its difference from GROUP BY.

**6. A.** Taught in 'CTEs, subqueries and views', theory part 3: in PostgreSQL 12 and newer, a CTE read once is folded into the main query, and a CTE read twice or more is computed once and stored while the query runs; the plan shows a `CTE Scan` for each reader. This iteration's retention query reads `activity` twice, in `first_seen` and in `per_visitor`.
*Why not the others:* B: that happens only when you write `NOT MATERIALIZED`. C: nothing is kept after the query. D: a CTE may be read as often as you like.

**7. C.** Taught in 'Meet the data: load the shop into Postgres': the loader drops and creates the nine tables and copies the files in, all inside one transaction, so a second run ends with the same full tables, and a failed run leaves the old ones. This iteration's generator works the same way: `DROP TABLE IF EXISTS events`, `CREATE TABLE`, `COPY`, indexes, then commit.
*Why not the others:* A: COPY loads every row it is given; it checks nothing against old rows. B: a repeated primary key makes the whole command fail, it does not drop the row. D: the loader does not check whether the tables are full.

**8. B.** Taught in 'Indexes and query plans', theory part 10: every index is updated for every row written. Inserting the 1,000,163 rows of `geolocation` into an empty copy took 0.40 s without indexes and 3.98 s with two, so loaders drop the indexes, load, and build them again. Building an index once over all rows sorts them in one go. The generator of this iteration does exactly that: `CREATE TABLE`, `COPY` of 2,254,178 rows, and only then its two indexes, on `(visitor_id, event_time)` and on `event_time`.
*Why not the others:* A: that is the slow way: each of the two million rows updates both indexes as it arrives. C: an index makes every write more expensive; that is its cost. D: PostgreSQL builds an index only when you create one.

**9. D.** Taught in 'Drill: count things with Python': a `defaultdict(int)` creates a missing key itself with the value of `int()`, which is 0, so `+= 1` gives 1. The tests of this iteration use `defaultdict(set)` to collect the active days of each visitor.
*Why not the others:* A: that is what a plain dictionary does. B: `int()` gives 0, not None. C: the line runs and adds the key.

**10. C.** Taught in 'A client that survives errors', theory part 4: a request (or a job) is idempotent if doing it twice is no worse than doing it once. A job that deletes and rebuilds its table, or replaces one day's rows, can be run again after a failure; a job that only appends would write the first half twice. The generator of this iteration is idempotent: every run gives the same table.
*Why not the others:* A: speed does not prevent double writes. B: backoff is waiting longer between retries; it says nothing about what a retry does. D: the kind of machine has nothing to do with it.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress).

Now go back up and read the [theory](#theory).

### Answers: quiz after

**1. A.** A distinct count does not add up. A visitor who came on 10 days of June is in 10 of the DAUs but only once in the MAU. On average a June user came on 147,375 ÷ 57,792 = 2.55 days.
*Why not the others:* B: both count different visitors; the DAU of each day is a distinct count too. C: MAU counts every visitor, made up or real. D: all 30 days of June have events; the missing days are in May and July.

**2. A.** Stickiness is average DAU ÷ MAU: the share of the month's users who come on an average day. Times the days of the month it gives the average days per user: 0.094 × 29 days with events ≈ 2.7 days.
*Why not the others:* B: paying has nothing to do with it; that would be a conversion rate. C: users who came every day would make the stickiness 1.0. D: losing users is churn.

**3. D.** Day-N retention counts only the visitors whose day N is inside the data. A visitor who came first on 15 July has day 30 on 14 August, which we cannot see; counting them as "did not come back" pulls the share down to 50 ÷ 42,138 = 0.1%. Among the 1,349 eligible visitors of 1 July, 50 came back: 3.7%, close to the other months (and shaky, because the group is small).
*Why not the others:* A: July's visitors are of the same kinds as the others. B: eligibility depends only on the first day, not on the kind of visitor. C: the outage days explain the weekly dips, not this.

**4. C.** A visitor who came first on Tuesday 26 June has day 7 on Tuesday 3 July, and the table has no events on 3 and 4 July. Whoever came back on those days cannot be seen, so the share drops. The week of 7 May dips (4.9%) for the same reason. It is a hole in the data, not a change in people.
*Why not the others:* A: the same rules made up the visitors of every week. B: the kinds are drawn the same way every week. D: it is a whole week, from Monday 25 June to Sunday 1 July.

**5. C.** "On or after" counts a visitor if they were active on day 7 or on any later day up to 31 July: it collects the returns of more than three months. Exact-day retention looks at one day only. Both have the same bottom: the 44,497 visitors of April.
*Why not the others:* A: both count visitors, each once. B: neither looks at day 0 for the top of the share. D: the bottom is the same for both.

**6. A.** Churn is "active last month, not this month". For July, "this month" would be August, which is not in the data, so every July visitor would have no August row and would look churned. The query leaves the last month out, as day-30 retention leaves out the visitors who have no day 30 yet.
*Why not the others:* B: the missing days lower the DAU a little but do not prevent churn. C: July has 14,452 retained visitors. D: a LEFT JOIN works for any month; there is only nothing to join.

**7. B.** Resurrected means active this month, not the month before, but in some earlier month: here active in June, not in May, but in April. The generator makes 10% of the visitors come back once, 20 to 60 days after they stopped.
*Why not the others:* A: that is new. C: that is retained. D: that is a visitor who churned in June.

**8. B.** A histogram of people by a count needs the count per person first: `GROUP BY customer_unique_id` gives each person's number of orders. The second `GROUP BY orders` counts how many people have 1, 2, 3 ... orders. The person must be `customer_unique_id`, because Olist gives a new `customer_id` to every order.
*Why not the others:* A: no step removes anything; all orders count. C: one step can count many things; here the second count is over the result of the first. D: the join of orders and customers happens inside the first step.

**9. D.** Dwell time is measured as the time until the next event. After the last page of a session there is no next event in that session: `LEAD` either gives NULL (no later event at all) or an event more than 30 minutes later, in another session, which says nothing about how long the page was looked at. So those page views have no dwell time.
*Why not the others:* A: many sessions end on a page view without any payment. B: it is unknown, not zero. C: leaving it out does not change how sessions are counted.

**10. C.** In our story the website's tracking was broken on 16 May, 3 and 4 July 2018, so the generator deletes every event of those days, payments included. On those days 357, 216 and 256 orders were placed: 829 in all. 25,442 + 829 = 26,271.
*Why not the others:* A: canceled orders also get their payment event; the generator keeps every order of the window. B: payments only come from real orders of real buyers. D: the seed decides the made-up parts; it cannot lose an order.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress) next to your quiz-before score.

Next: the [interview questions](#interview-questions).

### Answers: interview questions

Read these only after you have answered out loud. The words in **bold** are the proper technical terms: use them in a real interview. The plain explanation next to each one is for you, so you understand what you are saying.

#### 1. Calculate day-1, day-7 and day-30 retention by signup cohort.

Say the definitions first: **active** = at least one event that day; **signup** = the first active day (or the account's creation date, if there is one); **cohort** = the signup month or week; **day-N retention** = active **exactly** on day N, in the reporting time zone. Then the query, in steps:

```sql
WITH activity AS (      -- 1. one row per user and active day (shop's clock)
    SELECT DISTINCT visitor_id, (event_time AT TIME ZONE 'America/Sao_Paulo')::date AS d
    FROM events
),
first_seen AS (         -- 2. each user's signup day
    SELECT visitor_id, min(d) AS first_day FROM activity GROUP BY visitor_id
),
per_user AS (           -- 3. one row per user: active on day 1, 7, 30?
    SELECT f.visitor_id, f.first_day,
           bool_or(a.d - f.first_day = 1)  AS d1,
           bool_or(a.d - f.first_day = 7)  AS d7,
           bool_or(a.d - f.first_day = 30) AS d30
    FROM first_seen f JOIN activity a USING (visitor_id)
    GROUP BY f.visitor_id, f.first_day
)
SELECT date_trunc('month', first_day)::date AS cohort,
       count(*) AS users,
       avg(d1::int)  FILTER (WHERE first_day + 1  <= date '2018-07-31') AS d1_retention,
       avg(d7::int)  FILTER (WHERE first_day + 7  <= date '2018-07-31') AS d7_retention,
       avg(d30::int) FILTER (WHERE first_day + 30 <= date '2018-07-31') AS d30_retention
FROM per_user
GROUP BY 1 ORDER BY 1;
```

- `avg(flag::int)` is the share of 1s: the average of yes = 1 and no = 0. The `FILTER` keeps only **eligible** users (their day N is inside the data); otherwise the young cohorts look terrible (our July day-30: 0.1% instead of 3.7%).
- The `DISTINCT` in step 1 removes the fan-out: many events per day become one row. The join in step 3 fans out again (one row per active day), and `GROUP BY` folds it back to one row per user.
- Our result: April 9.2%, 5.9%, 3.2%. Mention the variants: **"on or after"** retention (day 7 or later: 33.9%), retention by week instead of by day, and the shape of the curve (it falls and flattens). Mention the checks: holes in the data look like dips (our week of 25 June: 3.6%), and a "first day" in the data may not be the real signup if the data starts later than the product.
- On big data: precompute a table of one row per user and day (a **daily activity** table), and the retention query reads that instead of the raw events.

#### 2. How do you calculate DAU, MAU and stickiness? What do they tell you, and what can mislead?

- **DAU** = `count(DISTINCT user_id)` per day; **MAU** = `count(DISTINCT user_id)` per calendar month (or over a rolling 28 or 30 days, a choice to state). **Stickiness** = average DAU ÷ MAU: the share of the month's users who come on a typical day; times the days of the month, it is the average days per user.
- Our shop: July 5,488 ÷ 58,558 = 0.094; a daily app is near 0.5.
- What misleads: the definition of **active** (any event, a login, a meaningful action: write it down); the **time zone** of a day (UTC days put Sao Paulo's evening on the next day); **distinct counts do not add up** (June's DAUs sum to 147,375 against an MAU of 57,792, so MAU must be counted again, or estimated with a sketch such as HyperLogLog on huge data); **bots and test accounts**; a **ratio** that moves because its bottom moved (our stickiness rose only because loyal users piled up after tracking started); and days without data, which have no row in a GROUP BY.
- Show DAU and MAU next to stickiness, and split by device or channel when a number moves.

#### 3. Write a query for churn: users active last month and not this month.

```sql
WITH monthly AS (       -- one row per user and active month
    SELECT DISTINCT visitor_id,
           date_trunc('month', event_time AT TIME ZONE 'America/Sao_Paulo')::date AS month
    FROM events
)
SELECT last.month,
       count(*) AS active,
       count(*) FILTER (WHERE this.visitor_id IS NULL) AS churned,
       round(100.0 * count(*) FILTER (WHERE this.visitor_id IS NULL) / count(*), 1) AS churn_pct
FROM monthly AS last
LEFT JOIN monthly AS this
       ON this.visitor_id = last.visitor_id
      AND this.month = (last.month + interval '1 month')::date
WHERE last.month < (SELECT max(month) FROM monthly)   -- the last month has no "next" yet
GROUP BY last.month ORDER BY last.month;
```

- The **anti-join** pattern: LEFT JOIN to next month and keep the rows where the right side is NULL (or `NOT EXISTS`, which PostgreSQL runs the same way). Our shop: 76.7% of April's visitors were not active in May.
- Leave out the last month, or the newest users look churned.
- Add the full picture with **growth accounting**: MAU = new + retained + resurrected, churned = last month's MAU − retained (our June: 42,833 + 13,207 + 1,752 = 57,792).
- For a product without a "cancel" button, churn is defined by inactivity, and the window must fit the product: a month for visits, 90 or 180 days for purchases; for a subscription, the cancellation date.

#### 4. Build a histogram of users by their number of orders.

```sql
WITH per_person AS (
    SELECT c.customer_unique_id, count(*) AS orders
    FROM orders o JOIN customers c ON c.customer_id = o.customer_id
    GROUP BY c.customer_unique_id
)
SELECT orders, count(*) AS customers
FROM per_person
GROUP BY orders ORDER BY orders;
```

- Two steps: count per person, then count people per count. Our shop: 93,099 people with 1 order, 2,745 with 2, 203 with 3, one with 17.
- Name the person correctly: in Olist, `customer_unique_id`, because `customer_id` is new for each order.
- Users with **zero** orders are missing from this query; if they matter (registered users who never bought), start from the users table with a LEFT JOIN and `count(o.order_id)`, which gives 0.
- For a long tail use **buckets**: `CASE WHEN n <= 3 THEN n::text WHEN n <= 7 THEN '4-7' ... END`, or `width_bucket(n, 0, 100, 10)` for equal-width buckets; add a share with `100.0 * count(*) / sum(count(*)) OVER ()`.

#### 5. Define CTR, dwell time and retention. What are their traps?

- **CTR** (click-through rate) = clicks ÷ impressions (times an item was shown). 30 clicks on 1,000 impressions = 3%. Traps: what counts as an impression (shown on the screen, or only sent?), **position bias** (the first slot gets clicks because it is first), bots and repeated clicks, and clickbait: a high CTR with a short dwell time means people regretted the click.
- **Dwell time** = the time a user spends on an item or page before the next action. Measured from logs as the time to the next event in the same session; the last item of a session has no end and is left out or estimated. Our median: 41 seconds. Traps: the unknown end, idle tabs (a cap, such as 30 minutes, is needed), and that long can mean interest or confusion.
- **Retention** = the share of a cohort still active after N days or months, exact-day or "on or after". Traps: the young cohorts that have not lived N days, the time zone of a day, and holes in the logging.
- In machine learning these are labels and targets: CTR for a click model, dwell time as a better signal of satisfaction than a click, retention as the long-term goal that short-term metrics like CTR can hurt.

#### 6. With joins and aggregate functions, build a cohort table of how many customers come back.

- **Step 1, the grain:** one row per person and month in which they ordered: `SELECT DISTINCT customer_unique_id, date_trunc('month', order_purchase_timestamp)` from orders joined to customers (one customer per order, so no fan-out).
- **Step 2, the cohort:** each person's first month, `min(month)`, one row per person.
- **Step 3, join back** to step 1 and compute the month number since the first month: the join fans out on purpose, one row per active month.
- **Step 4, aggregate:** per cohort, `count(DISTINCT person)` for the size, and `count(DISTINCT person) FILTER (WHERE month_n = 1)` (or 2, 3, 6) divided by the size for each column.
- Our real orders: the cohort of May 2017 had 3,596 people, of whom 0.50% ordered again in month 1 and 0.42% in month 6. The made-up visits come back much more (5.9% of April's visitors on exactly day 7): visiting and buying again are different things.
- The traps to say out loud: the right id for a person, `count(DISTINCT)` after the fan-out, the newest cohorts that have not lived through month N, and choosing "came back" (exact month, or within a window) before looking at the numbers.

---

<!-- nav:start -->
**Previous:** [041 · Duplicates and upserts](041-duplicates-and-upserts.md) · **Next:** [043 · Funnels and pivots](043-funnels-and-pivots.md) · [Phase 04: Questions in SQL](README.md) · [Roadmap](../../ROADMAP.md)

**Next milestone:** *A model learns with ten lines of math that you wrote yourself.* (Gradient descent by hand, in 12 iterations)
<!-- nav:end -->
