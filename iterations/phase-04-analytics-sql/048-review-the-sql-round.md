# 048 · Review: the SQL round

`DE` · `Review` · [Phase 04: Questions in SQL](README.md) · 30 minutes

**Goal:** check what stayed from the whole phase, with two quizzes that cover all ten pages; sit a mock SQL round of one harder task in fifteen minutes, said out loud, that needs four ideas of the phase at once (a full list of days, a moving average, a ranking with ties, and filtering at the right step); and prepare one true story about digging until you found the real cause of a problem, which also answers "tell me about a decision you made with incomplete information".

**You will learn:** how to recognize which of the phase's patterns an interview question needs, from the words in it; one checklist for any query with a window function; how to spend fifteen minutes on one task, and how to check each step while you write; how to drill with the phase's question library, 87 verified questions about the shop; what interviewers listen for in a "dig deep" story, and how to tell it in the **STAR** shape (Situation, Task, Action, Result) as an investigation; and how to talk about a decision you had to make before all the facts were in.

**Words you need first:**

- **SQL and PostgreSQL:** SQL is the language for asking a database questions; our database is **PostgreSQL** ("Postgres"), with the shop's tables loaded in 'Meet the data: load the shop into Postgres'.
- **CTE:** a named step of a query, `WITH name AS (...)`, which later steps read like a table ('CTEs, subqueries and views').
- **Window function:** a calculation over other rows of the answer that keeps every row, written `function(...) OVER (...)`; `PARTITION BY` splits the rows into groups, `ORDER BY` sorts each group, and the **frame** says which rows around the current one it uses ('Window functions: ranking', 'Window functions: running totals').
- **Date spine:** a full list of days, made without looking at the data, so that a day with nothing in it still has a row ('Time, dates and missing days').
- **Mock round:** a practice interview, timed like a real one; your first one was in 'Review: SQL basics'.
- **STAR:** a story about your work in four parts, Situation, Task, Action, Result ('Review: talking to a model').

> **From Priya, head of the shop:** Before the Christmas rush I have to tell each state's carriers how many parcels to expect in their busiest week, so I need, for every state, the week of this year with the most orders. We are also hiring two analysts, and I want to give candidates exactly this task, live, in fifteen minutes: solve it yourself first, out loud, so we know it is fair. And since every candidate will be asked to tell how they found the real cause of a problem, prepare your own story: you found Noor's "ten percent drop" last month.

## How to use this page

Everything for this iteration is on this one page. Work from top to bottom, and do not look at the answers before you have answered. This page takes about 35 minutes instead of 30: the mock round only teaches something at the pace of a real interview, so the practice takes fifteen minutes plus two to compare.

| Step | What you do | Time |
|---|---|---|
| [Quiz before](#quiz-before) | Answer 10 review questions about the whole phase, then check them | 5 min |
| [Theory](#theory) | The phase as patterns and one checklist, how to spend fifteen minutes, how to drill, and how to tell a root-cause story | 5 min |
| [Practice](#practice) | The mock round: one SQL task in fifteen minutes, out loud, then compare | 17 min |
| [Quiz after](#quiz-after) | Answer 10 harder questions about the whole phase and the round, then check them | 5 min |
| [Interview questions](#interview-questions) | Write and say your root-cause story, then compare | 5 min |
| [Finish](#finish) | Score your round, write down your quiz scores, save your work | 3 min |
| [Answers](#answers) | All the answers, at the end of the page | |

## Quiz before

This is the review that ends the phase, so both quizzes cover all of it. These ten questions come back to every page of the phase, one per page, and none of them repeats a question those pages asked. Write your answer on the **Your answer** line under each question, or run `uv run python scripts/quiz.py 048` to answer by clicking. Answer all 10 first, and only then check them in [Answers: quiz before](#answers-quiz-before) at the end of this page. Each question says in which iteration it was taught.

A few words used below: a **query** is a question written in SQL; a **window function** computes over other rows while keeping every row, written with `OVER (...)`; **NULL** is the database's mark for "no value here"; the **shop** is the real Brazilian online marketplace Olist, whose orders we loaded into PostgreSQL.

**1.** *(review: 'Window functions: ranking')* The plan (the list of steps PostgreSQL chose) of "the top three sellers of every city" shows the line `Run Condition: (rank() OVER w1 <= 3)` under the step `WindowAgg`. What does the line mean?

- A. PostgreSQL computes the ranking three times, once per place
- B. PostgreSQL noticed the outer filter `place <= 3`, and stops handing on a city's rows once their place goes over 3
- C. The query fails if a city has fewer than three sellers
- D. The ranking runs only on the first three cities

**Your answer:**

**2.** *(review: 'Window functions: running totals')* A daily chart is smoothed with a **centered** window, `avg(revenue) OVER (ORDER BY day ROWS BETWEEN 3 PRECEDING AND 3 FOLLOWING)`, instead of a trailing one (`6 PRECEDING AND CURRENT ROW`). What is the price of the smoother line?

- A. It is slower, because a centered window cannot be computed in one pass
- B. It needs a PARTITION BY, or it fails
- C. It needs the three days after each day, so the last three days of a chart cannot have their value yet
- D. It counts each day twice

**Your answer:**

**3.** *(review: 'Window functions: comparing rows in time')* Revenue grew from February to March. February has 28 days and March 31. What should a fair comparison of the two months take into account?

- A. March has about 11% more days, so part of the growth is the calendar; revenue per day removes it
- B. Nothing: a month is a month
- C. Only the number of Saturdays, because days of the week do not matter otherwise
- D. Compare February with the March of the year before instead

**Your answer:**

**4.** *(review: 'Duplicates and upserts')* Every night a job empties the table behind a dashboard with `TRUNCATE` (empty a table at once) and loads it again. It was the fastest way measured, 0.31 s. Why is it risky while people read the dashboard?

- A. TRUNCATE writes every deleted row into the log, so it fills the disk
- B. TRUNCATE cannot be used inside a transaction (a group of changes made all together or not at all)
- C. TRUNCATE takes a lock that makes every reader wait until the load is committed, and it is not MVCC-safe (MVCC: PostgreSQL's way of keeping row versions so that each transaction sees one picture): a transaction that started earlier can see the table empty
- D. TRUNCATE leaves the old rows in the table until VACUUM (PostgreSQL's cleaning job) runs

**Your answer:**

**5.** *(review: 'Product metrics: active users, retention, churn')* May 2018 had 54,010 active visitors (MAU: the different visitors active at least once in a month). In June, 13,207 of them were **retained** (active in May and in June), and 1,752 June visitors were **resurrected** (back after a break). How many of May's visitors **churned** in June (active in May, not in June)?

- A. 1,752
- B. 13,207
- C. 39,051
- D. 40,803

**Your answer:**

**6.** *(review: 'Funnels and pivots')* A report uses `GROUP BY ROLLUP (month, device)`. In the subtotal row of April, the column `device` holds NULL. The data itself can also hold a real NULL device. How do you tell the two apart?

- A. A subtotal NULL is written in capital letters
- B. Sort the rows: subtotals always come last
- C. You cannot: replace every NULL with 'unknown' before grouping, which is the only way
- D. `GROUPING(device)` is 1 in a row where `device` was not grouped (a subtotal over all its values) and 0 otherwise

**Your answer:**

**7.** *(review: 'Sessions, streaks and overlaps')* Two sessions (visits) run from 21:00 to 21:10 and from 21:10 to 21:20, and a session counts as open at its first and at its last click. By the rule "a and b overlap when a.start <= b.end and b.start <= a.end", do they overlap?

- A. No: one ends when the other starts, so they never meet
- B. Yes: 21:00 <= 21:20 and 21:10 <= 21:10, so they share the moment 21:10
- C. Only if they belong to the same visitor
- D. It cannot be decided without the length of each session

**Your answer:**

**8.** *(review: 'Time, dates and missing days')* For each payment you want the channel of the latest visit at or before it that was not "direct" (typed by hand), and payments with no such visit must stay in the answer. Which shape is this page's **as-of join**?

- A. `JOIN events AS e ON e.visitor_id = p.visitor_id AND e.event_time = p.event_time`
- B. `LEFT JOIN LATERAL (SELECT e.channel FROM events AS e WHERE e.visitor_id = p.visitor_id AND e.event_time <= p.event_time AND e.channel <> 'direct' ORDER BY e.event_time DESC, e.event_id DESC LIMIT 1) AS t ON true`
- C. `max(channel) OVER (PARTITION BY visitor_id)` over all events
- D. A FULL JOIN of payments and visits on the day

**Your answer:**

**9.** *(review: 'Messy data in SQL')* On `geolocation` (1,000,163 rows), `TABLESAMPLE SYSTEM (1)` was about twenty times faster than `TABLESAMPLE BERNOULLI (1)`, but over 20 seeds its average latitude jumped much more (standard deviation 0.663 against 0.049). Why?

- A. SYSTEM rounds the latitudes
- B. BERNOULLI reads only the first pages of the table
- C. SYSTEM keeps whole blocks (pages of 8 kB on disk) with all their rows, and the rows of `geolocation` lie on disk in the order of their zip codes, so a sample of blocks is made of clumps of neighbours
- D. SYSTEM ignores the seed

**Your answer:**

**10.** *(review: 'Why did the number drop?')* A number dropped. Which signs point to a **data problem** (the sales happened, the number does not show them) rather than a **real change** in the shop?

- A. Sharp edges, such as an exact zero, a whole state missing, or a clean cut at one moment, and a drop that fixes itself when late data arrives
- B. A small drop spread over many sellers and categories
- C. A drop that another system, such as the payment provider, confirms
- D. A drop on a Saturday

**Your answer:**

**Done?** Check yourself in [Answers: quiz before](#answers-quiz-before), then come back and read the theory.

## Theory

The first four parts put the whole phase into one table, a map of patterns, one checklist and a plan for fifteen minutes. Part 5 is how to keep drilling. Parts 6 to 8 are new: the root-cause story, the decision made with incomplete information, and the STAR shape for both. Every word is explained the first time it appears.

### 1. The phase in one table

Ten pages, one shop. What each one taught, and the number that proves it. Words in the table, each taught on its page: a **correlated subquery** is a query in brackets that runs once per row of the outer query; a **self-join** joins a table with itself; an **upsert** inserts new rows and updates existing ones, and **MERGE** is the SQL command that does it with more choices; **DAU** and **MAU** are the different visitors active on a day and in a month; a **cohort** is the group of people who started at the same time; **Tukey's fences** and the **3-sigma rule** are two rules for **outliers** (values far from the others); **points** are a segment's change divided by the usual total, times 100, so that the points of all segments add up to the total change in percent.

| Iteration | The idea in one line | A number we measured |
|---|---|---|
| 'Window functions: ranking' | A window function keeps every row; rank in one step, keep `place <= N` in the next; ties decide between `ROW_NUMBER`, `RANK` and `DENSE_RANK` | the top three by orders: 1,083, 1,095 or 1,100 sellers; the window 43.5 ms, a correlated subquery 1,485 ms |
| 'Window functions: running totals' | The **frame** decides which rows a window uses; the default frame takes all ties at once; `ROWS` counts rows, `RANGE` counts values such as days | the default frame and `ROWS` disagreed on 98,050 of 98,666 orders; a moving `max` over 1,000 rows 12.6 s, a moving `sum` 102 ms |
| 'Window functions: comparing rows in time' | `LAG` and `LEAD` count rows, not days; growth is (new − old) ÷ old; only complete months compare fairly | average monthly growth 10.0%, the true compound rate 7.9%; LAG 408 ms, a self-join 6,274 ms |
| 'Duplicates and upserts' | "The newest" needs a version you can trust and a unique tie-breaker; write only what changed | the last arrival was wrong for 6,690 orders, the version for 0; `MERGE` 0.15 s against a reload 0.72 s |
| 'Product metrics: active users, retention, churn' | Distinct counts do not add up; a cohort can only be judged on the days it has lived | June's DAUs add up to 147,375, its MAU is 57,792; July's day-30 retention 0.1% wrongly, 3.7% rightly |
| 'Funnels and pivots' | Choose the unit first; one pass with `CASE WHEN`; the total rate is a ratio of sums, never an average of rates | 5.35% (average of months) against 4.93% (ratio of sums) |
| 'Sessions, streaks and overlaps' | A running sum of "new session" marks numbers sessions; day minus row number finds streaks; a sweep finds the peak | 173,122 visitors + 432,899 long gaps = 606,021 sessions; the sweep 0.84 s, a self-join 46.4 s for four days |
| 'Time, dates and missing days' | A spine gives empty days a row; take a day on a named clock; turn a day into a range of moments | 140 days without orders; the range 2.2 ms, the expression 385 ms |
| 'Messy data in SQL' | Check text before cutting it; the median and quartiles resist extreme values; a hash gives a sample that stays the same | median price 74.99 against an average of 120.65; Tukey's fences 8,427 outliers, the 3-sigma rule 1,966 |
| 'Why did the number drop?' | Is it unusual, is the data right, which segments carry it, what does a second source say | 143 of 518 days at least 10% below usual; the 06:00 drop split into 7.72, 1.76 and 0.51 points |

### 2. Recognize the pattern from the words

An interview question rarely names its pattern. It names a business need, and the words give the pattern away, like a doctor who hears "fever and a rash" and thinks of a short list of illnesses. This map covers almost every SQL question of the phase:

| The question says | The pattern | The trap to say out loud |
|---|---|---|
| "the top N in each", "the best per", "the second highest" | rank in one step, filter in the next | ties; `WHERE` cannot see a window; `DENSE_RANK` for "the N-th value" |
| "so far", "cumulative", "the last 7 days", "share of the total" | a window with a frame, `sum(...) OVER (...)` | the default frame takes ties at once; `ROWS` counts rows, not days |
| "compared with yesterday", "growth", "the same month last year" | `LAG`, or a self-join on the calendar | a missing day or month; a half-finished last month |
| "keep the latest version", "remove duplicates", "load new data" | `ROW_NUMBER` or `DISTINCT ON`; an upsert or `MERGE` | sort by a version you trust, with a unique tie-breaker |
| "come back", "retention", "active users", "churn" | cohorts and distinct counts | young cohorts; distinct counts cannot be added up |
| "steps to a purchase", "conversion", "a report with columns" | conditional aggregation, pivot, `ROLLUP` | the unit; a ratio of sums, not an average of rates |
| "in a row", "streak", "visit", "at the same time" | gaps and islands, a running sum of marks, an event sweep | one row per day first; the NULL of the first gap |
| "every day, including days with none", "within ten minutes", "who gets the credit" | a date spine, a range join, an as-of join | where the spine starts and ends; fan-out of a range join; the clock |
| "typical", "middle", "unusual", "clean this text", "a sample" | median and percentiles, outlier rules, regular expressions, hash sampling | the average lies on skewed data; `trim()` removes only spaces |
| "why did it drop?" | the usual day, data checks, contributions in points | noise; medians do not add up; a lead is not a verdict |

A harder question **combines** patterns. The task of this page's mock round says "for every state" (a group), "the busiest week" (a ranking with ties), "seven-day moving average" (a frame), "days without orders count as zero" (a spine), "of 2018 so far" (the edges of the data). Say the patterns out loud before you write: the interviewer hears that you have a plan.

### 3. One checklist for every window query

'Review: SQL basics' gave a checklist for joins and totals: grain, keys, lost rows, NULL, who is counted, order, arithmetic, reconcile. Window functions add their own. Run it over every query with `OVER`:

1. **The frame is written.** `ROWS BETWEEN 6 PRECEDING AND CURRENT ROW`, not the default, which with `ORDER BY` is `RANGE ... CURRENT ROW` and takes all the ties of the current row at once.
2. **Rows are days?** If a day without data has no row, a frame in `ROWS` or a `LAG` reaches too far back. Either build a spine (then rows are days) or use `RANGE` with an interval.
3. **Filter in the right step.** `WHERE` runs before the window functions of its own step, so a filter there removes the neighbours the window needed. Compute the window first; filter in an outer step.
4. **Ties are decided.** `ROW_NUMBER` and frames in `ROWS` need a unique tie-breaker at the end of `ORDER BY`; choosing between `ROW_NUMBER`, `RANK` and `DENSE_RANK` is a business rule, so ask.
5. **The partition is the right unit.** A city is a state and a city; a person is `customer_unique_id`, not `customer_id`.
6. **The edges of the data.** The first frame needs history before the period (a **lead-in**: extra days before the first day, which feed the first windows and are not reported); the last month may be unfinished.
7. **Reconcile.** A total of your answer must equal a total counted straight from the table.

### 4. One task in fifteen minutes

'Review: SQL basics' had three short questions of five minutes each, and a routine for each: restate, clarify, edge cases, plan, write in named steps, check. A harder single task uses the same routine, but the danger changes: with fifteen minutes it is easy to spend twelve on writing and have nothing left to check. Give each part a **time box** (a fixed amount of time that you stop at, whatever state the part is in):

| Part | What you say and do | Time box |
|---|---|---|
| Restate, clarify, edge cases | One sentence in your words; the two to four questions that change the SQL; the edge cases you see | 3 min |
| Plan | The steps, each with its **grain** (what one row stands for): "a spine of days, one row per day; the orders per state and day; the grid of every state on every day; the moving average; the rank" | 2 min |
| Write and check each step | One CTE per step; after each one, run `SELECT count(*) FROM step` and say whether the number is what you expected | 7 min |
| Check and cost | Reconcile a total; check one small group by hand; say what the query costs on more data | 3 min |

**Check each step as you build it.** A query of six CTEs that is wrong somewhere is hard to fix in the last minute. A count after each step finds the wrong step at once: in the mock round, the grid must have 27 states × 218 days = 5,886 rows, and if it has 4,258 the spine is missing.

**Say the cost in sizes.** "The grid has one row per state and day, 27 × 218 = 5,886 rows; each window sorts the rows of one state, so the work grows like the sorting, a little more than the number of rows (n × log n, read 'n times the logarithm of n'). With 5,000 regions over ten years the grid would have 5,000 × 3,650 ≈ 18 million rows: still one sort per region: the work grows a little faster than the rows, not with their square, as a self-join's would. What grows first is reading the orders: the time range is written on the bare column, so an index on `order_purchase_timestamp` can serve it, and a dashboard would store the daily counts per state as a summary table." The measured time of the model solution, 95 ms, is the base of that estimate.

**Score yourself on five things now**, 0 to 2 points each (0 = not done, 1 = partly, 2 = well): clarified, correct, edge cases, explained out loud, and **checked** (step counts and a reconciled total). Out of 10.

### 5. Drilling with the question library

The phase saved every question it answered in plain English, next to its verified SQL and the number of rows of its answer, in a file `library.sql` per iteration under `sql/`; the module `orbit.data.question_library` reads them all. After this page it holds **87 questions** from ten iterations, and all 87 give their expected rows (we ran it on a copy of the shop). It was built for the assistant to learn from, but it is also the best drill you have, because every answer is checked:

1. `uv run python -m orbit.data.question_library --list` prints every question with its name.
2. Pick one you did not write yourself, or one you got wrong last time. Read only the question.
3. Give yourself ten minutes in psql, out loud, with the routine of part 4.
4. `uv run python -m orbit.data.question_library --show NAME` prints the verified answer as a table. First compare the number of rows: the entry says it (`-- rows: 43` for this page's question). A different number of rows means a different answer, and it is the quickest check you have. Then compare the values, and open the entry's query in its `library.sql`.
5. Redo the ones you got wrong after one day, three days and a week. Spacing the repeats out is what makes a pattern stay.

Twenty minutes a day of this, two questions, is how the phase's promise is kept: the standard SQL tasks of an interview within fifteen minutes each.

### 6. "Tell me about a time you had to dig deep"

This **behavioral question** (a question about what you did in the past, answered with a true story) is asked in about 20 data engineering interviews out of 100, by the estimate of the question bank. Amazon names the habit in one of its leadership principles, *Dive Deep*: leaders "operate at all levels, stay connected to the details, audit frequently, and are skeptical when metrics and anecdote differ." The interviewer listens for four things:

- **You did not stop at the symptom.** The **root cause** is the first cause in the chain, the one whose fix makes the problem go away for good; a **symptom** is what you saw. "Revenue fell 10%" is a symptom; "the batch of one state arrived after the report ran" is a cause.
- **You checked instead of believing.** Name at least one guess that turned out wrong, and how you ruled it out. A story where the first guess was right shows luck, not method.
- **You used the details.** Real numbers, a query you wrote, the log you looked at.
- **You left something behind.** A fix is good; a check that stops it from happening again is better.

'Why did the number drop?' gave you exactly such a story. Told as an investigation, the Action part follows the steps of that page: is it unusual (143 of 518 days are 10% below usual, so one day means little); check the data first (the batch of RS arrived at 09:12, after the 06:00 report); split the rest into points that add up (one seller at 0.00 against a usual 1,181.62); confirm with a second source (his admin log: "listings paused at 22:47"). The Result splits the drop in reais: 2,812.20 a data problem, 642.00 a real change, 186.06 noise, and a script, `drill.py`, that anyone can rerun on any day.

**Be honest about where it comes from.** That case was built from real sales, with two causes planted on purpose to practise the method. Say so: "in a project of my own, I built an exercise with two hidden causes and wrote a script that finds them". The drill-down of the real drop of May 2018 needs no such warning: every hour, 24 of 25 states and 17 of 19 big categories fell, and the five sellers that lost most explained only 10.91 of the 60.98 points, so the cause touched the whole shop; the data said where and when, and the why came from outside, Brazil's truck drivers' strike. Never present an exercise as an incident at a job you had.

### 7. A decision with incomplete information

A second behavioral question uses the same story from another side: "Tell me about a decision you made with incomplete information (or incomplete data)". The question banks estimate it at 20 data engineering, 30 AI engineering and 15 machine learning engineering interviews out of 100. Here the interviewer listens for:

- **What you knew and what you did not**, said plainly. At 06:30 the RS batch had not arrived; on the real data there are no load times at all, so freshness (how up to date the data is) could not be checked.
- **The cost of waiting against the cost of being wrong.** Noor needed an answer before her ten o'clock call. Calling the seller team about a state whose data was only late would waste their morning; saying "nothing happened" while a top seller had paused would lose money every day.
- **A decision that is easy to undo, when you can.** Amazon's principle *Bias for Action* says it: "Many decisions and actions are reversible and do not need extensive study." A **reversible decision** is one you can take back cheaply, like a reply you can correct an hour later; an irreversible one, such as deleting data, deserves more checking first.
- **Your confidence, said out loud, and what would change your mind.** "Most of the drop looks like a late load of RS; I will confirm when it arrives, by 09:30. One seller looks like a real change: his admin log shows a pause."
- **What you did to shrink the uncertainty afterwards**, and what happened when the facts arrived (the batch came at 09:12, and the total became −2.3%).

### 8. STAR, told as an investigation

**STAR** (Situation, Task, Action, Result) is the shape of every story about your work, from 'Review: talking to a model': the Situation and the Task short, about a fifth of the time together; the Action the longest, about three fifths, as decisions with reasons and with "I", not "we"; the Result a number, before and after, and what you learned. For a root-cause story the Action has its own inner order, like a detective's report: the symptom, the guesses, the checks that ruled guesses out, the cause, the fix, and what stops it from happening again. Under two minutes out loud.

The weak version of the same story: "Revenue dropped once, so I looked into it, found a data issue and fixed it." No number, no guess ruled out, no check left behind, and nothing for the interviewer to ask about. The template [`interview/stories/dig-deep-root-cause.md`](../../interview/stories/dig-deep-root-cause.md) has prompts for each part, the facts you can use, and a second ending for the decision with incomplete information.

### Key terms

| Term | Meaning |
|---|---|
| **Mock interview** | A practice interview under real conditions: timed, out loud, no peeking, scored afterwards; also called a mock round |
| **Time box** | A fixed amount of time for one part of a task, at the end of which you move on whatever state the part is in |
| **Lead-in** | Extra days before the first reported day, which feed the first windows of a moving average and are not reported themselves |
| **Root cause** | The first cause in the chain behind a problem, whose fix makes the problem go away for good; not the symptom |
| **Symptom** | What you see of a problem, such as "revenue fell 10%", as opposed to its cause |
| **STAR method** | A way to tell a story about your work in four parts: Situation, Task, Action, Result |
| **Behavioral question** | An interview question about what you did in the past ("Tell me about a time you ..."), answered with a true story |
| **Reversible decision** | A decision that can be taken back cheaply, so it can be made before every fact is in; its opposite deserves more checking first |
| **Dive Deep** | One of Amazon's leadership principles: stay connected to the details, audit often, and be skeptical when numbers and stories differ |
| **Question library drill** | Practising with the phase's verified questions: read a question, write the SQL against the clock, compare rows and values with the verified answer |

### Common mistakes

- Starting to type before saying which patterns the question combines.
- Spending twelve of fifteen minutes on writing, and checking nothing.
- Writing six CTEs and running only the last one: check the rows of each step as you go.
- A moving average over a table that has no row for an empty day, with a frame in `ROWS` or with `avg()`.
- Filtering the period in the same step as the moving average, so that the first week of the period is short.
- `ROW_NUMBER` when the question wants every tied row, or any `ROW_NUMBER` without a tie-breaker.
- Drilling only questions you have already solved; drill the ones you got wrong, again, a few days later.
- A root-cause story where the first guess was right, with no check, no number, and nothing left behind.
- Presenting an exercise of your own project as an incident at a job.
- Saying "the strike caused it" as if the data proved it: the data says where and when, a second source says why.
- In a decision story, hiding what you did not know, or waiting for every fact when the decision could have been undone.

### Read more

- PostgreSQL docs, [*Window Functions*](https://www.postgresql.org/docs/current/functions-window.html): every window function, and which aggregates may be used with `OVER`.
- PostgreSQL docs, [*Set Returning Functions*](https://www.postgresql.org/docs/current/functions-srf.html): `generate_series`, the maker of date spines.
- Amazon, [*Leadership Principles*](https://www.aboutamazon.com/about-us/leadership-principles): *Dive Deep* and *Bias for Action* in Amazon's own words, the source of many behavioral questions.
- Tech Interview Handbook, [*Behavioral interview questions*](https://www.techinterviewhandbook.org/behavioral-interview-questions/): the questions companies ask most often, with how to prepare stories for them.
- The paper of this phase: Viktor Leis and others, [*Efficient Processing of Window Functions in Analytical SQL Queries*](https://www.vldb.org/pvldb/vol8/p1058-leis.pdf) (2015). The mock round's two windows are the paper's case: sort each state once, then walk the rows with a moving frame.

## Practice

The **mock round** (a practice interview, timed like a real one): one SQL task about the real shop, fifteen minutes, out loud. Read this introduction first, then start the timer.

**Set up** (before the timer):

1. Open the notes file [`interview/mocks/048-sql-round.md`](../../interview/mocks/048-sql-round.md) in your editor. `interview/mocks/` holds one file of notes per mock round, made from [`template.md`](../../interview/mocks/template.md). Read the three weakest moments of your first round, in [`019-sql-basics.md`](../../interview/mocks/019-sql-basics.md), and watch for them today.
2. Open **psql** (PostgreSQL's tool for typing SQL) in a **terminal** (the text window where you type commands), in the project folder `~/orbit`, with the database running:

   ```bash
   docker exec -it orbit-postgres psql -U orbit -d orbit
   ```

   (`docker exec -it orbit-postgres` runs a program inside the database's **container**, the sealed box it runs in; `-U orbit -d orbit` are the user and the database.) `\d orders` shows a table's columns. Your queries only read, so nothing in the database changes and there is nothing to undo.

3. If you can, start the voice recorder of your phone.
4. **The interviewer.** Nobody is there to answer your clarifying questions (questions about what the task means), so: say them out loud, write them in the notes file, then open [The interviewer's answers](#the-interviewers-answers) at the start of *Answers: practice* and read only the answers to the questions you asked. For anything you did not ask, say your own assumption and go on.

Then start a timer for 15 minutes. Do not open the rest of *Answers: practice*, or the file `sql/048-review-the-sql-round/mock_round.sql`, until it rings.

### 1. The task: the busiest week of every state (15 min)

> For every customer state, the busiest week of 2018 so far: the day on which the seven-day moving average of orders was highest, with that average. Days without orders count as zero.

The tables you need: `orders` (one row per order, with `order_purchase_timestamp`, the moment it was placed) and `customers` (one row per `customer_id`, with `customer_state`). A **seven-day moving average** of a day is the orders of that day and the six days before it, divided by seven. Use the time boxes of theory part 4: 3 minutes to restate, clarify and name the edge cases; 2 to say the plan in steps, each with its grain; 7 to write one CTE (a named step, `WITH name AS (...)`) at a time, with `SELECT count(*)` after each; 3 to check and to say the cost. When the timer rings, paste what you have into the notes file, whatever state it is in.

### 2. Compare with the model solution (2 min)

Now run the model solution, its checks and its traps (it only reads; its helper tables are temporary, seen only by its own connection and gone when it ends; it takes about half a second):

```bash
docker exec -i orbit-postgres psql -U orbit -d orbit < sql/048-review-the-sql-round/mock_round.sql
```

(`-i` hands the file after `<` to psql.) [`mock_round.sql`](../../sql/048-review-the-sql-round/mock_round.sql) prints the 43 rows of the answer, then the checks (the spine has 5,886 cells and its orders add up to the 47,479 orders of the period), then a table of six ways to write the query with how many states each one gets wrong, and ends with an error on purpose (a ranking written in `WHERE`). Find the line of the table that matches what you wrote. Then read [Answers: practice](#answers-practice), and score yourself in the first step of [Finish](#finish).

The task is also the newest entry of the question library, `busiest_week_per_state_2018`, in [`sql/048-review-the-sql-round/library.sql`](../../sql/048-review-the-sql-round/library.sql). To check that the library still gives its expected rows, all 87 questions (about two minutes):

```bash
uv run python -m orbit.data.question_library
```

### What you built

- Your second mock round, one harder task, with your clarifying questions, assumptions, query, checks and score: [`interview/mocks/048-sql-round.md`](../../interview/mocks/048-sql-round.md)
- The model solution of the task, its checks, and six traps measured against it: [`sql/048-review-the-sql-round/mock_round.sql`](../../sql/048-review-the-sql-round/mock_round.sql); the task as the 87th question of the library: [`library.sql`](../../sql/048-review-the-sql-round/library.sql)
- The template of your root-cause story, with a second ending for a decision with incomplete information, filled in during the interview questions: [`interview/stories/dig-deep-root-cause.md`](../../interview/stories/dig-deep-root-cause.md)

**For the product:** the question library of the phase is complete: 87 verified questions about the shop, each with its SQL and the rows of its answer, from rankings to the investigation of a drop. A later phase on text-to-SQL uses them to teach the assistant and to test it.

## Quiz after

These questions cover the whole phase and this page's new material. Most join two pages, and some use the numbers of the mock round. Write your answer on the **Your answer** line under each question. Answer all 10 first, and only then check them in [Answers: quiz after](#answers-quiz-after) at the end of this page.

Reminder: a **window function** computes over other rows and keeps every row; its **frame** is the rows it uses for the current row, counted in rows (`ROWS`) or in values such as days (`RANGE`). A **date spine** is a full list of days, so that a day with nothing still has a row. `RANK` gives tied rows the same place; `ROW_NUMBER` gives every row its own number. **STAR** is Situation, Task, Action, Result.

**1.** In the mock round, a candidate computes the moving average over `daily` (one row per state and day **that had orders**) with `avg(orders) OVER (PARTITION BY state ORDER BY day ROWS BETWEEN 6 PRECEDING AND CURRENT ROW)`. The answer is wrong for 13 states: Acre (AC) gets 1.50 instead of 0.57. Why?

- A. `avg` cannot be used as a window function
- B. The partition should be by day, not by state
- C. Acre's orders are counted twice by the join with `customers`
- D. Acre had no order on 190 of the 212 days, and those days have no row: "the 6 rows before" reach back weeks, and `avg` divides by the rows it found, not by seven days

**Your answer:**

**2.** Another candidate keeps `daily` without a spine, but writes `sum(orders) OVER (... RANGE BETWEEN interval '6 days' PRECEDING AND CURRENT ROW) / 7.0`. Every busiest average is right, yet the answer has 38 rows instead of 43. Which rows are missing?

- A. Tied days on which the state had no order: they have no row in `daily`, so they cannot appear, although their seven days tie with the busiest week (Acre on 15 January, for example)
- B. The days of December 2017
- C. The states with more than one tied day, which RANGE drops on purpose
- D. The last day of each state, because RANGE cannot see it

**Your answer:**

**3.** The interviewer wants every tied day. `RANK` returns 43 rows for the 27 states; `ROW_NUMBER` without a tie-breaker returns 27. Which is right, and why?

- A. `ROW_NUMBER`: an answer must have one row per state
- B. Both: they differ only in speed
- C. `RANK`: 9 states reach their busiest average on more than one day (Acre on 7), and `ROW_NUMBER` keeps one of them, chosen by the order in which the rows arrive
- D. Neither: `DENSE_RANK` is the only ranking that keeps ties

**Your answer:**

**4.** The model solution filters `WHERE day >= date '2018-01-01'` in the step that ranks, not in the step that computes the moving average. Why?

- A. A filter in the ranking step is faster
- B. PostgreSQL refuses a WHERE in a step with a window function
- C. WHERE runs before the window functions of its own step: in the moving-average step it would remove the days of late December that the first week of January needs; one step later, the averages are already computed. On today's data no state peaks on 1 to 6 January, so the result happens not to change, but only the late filter is right in general
- D. So that December 2017 is ranked too

**Your answer:**

**5.** An interviewer asks: "For each customer, their most recent order, and how many days passed since the order before it." Which tools, and which trap from this phase?

- A. `GROUP BY customer_id` with `max(order_purchase_timestamp)`, nothing else
- B. Per person, `ROW_NUMBER() ... ORDER BY time DESC, order_id` to keep the newest, and `LAG` over the same partition for the order before; the person is `customer_unique_id`, because Olist gives every order a new `customer_id`
- C. A FULL JOIN of `orders` with itself on the date
- D. `DISTINCT` on the customer and the date

**Your answer:**

**6.** A dashboard's "total" row shows the average of four monthly conversion rates, 5.35%, and the sum of four monthly MAUs (different active visitors per month), 214,857. What should the total row say?

- A. 5.35% and 214,857: a total row adds or averages the rows above
- B. 4.93% and 214,857
- C. 5.35% and 173,122
- D. 4.93%, the sum of all payments over the sum of all visitor-days, and 173,122, the different visitors counted over the whole period, because a visitor of April and May is one person

**Your answer:**

**7.** Which version of "Tell me about a time you had to dig deep to find the root cause" follows this page?

- A. "Revenue dropped once, so I looked into it, found a data issue and fixed it. It went well."
- B. "In a project of my own, a report showed revenue 10% down. One day like that is normal there, 143 of 518 days, so I checked the data first: one state's batch had arrived after the report. I first suspected that state's sellers and ruled that out: with the late rows the total was only −2.3%. The rest I split into points; one seller was at zero, and his admin log showed a pause. Of the 3,640 reais, 2,812 were a data problem, 642 a real change, 186 noise, and I left a script that runs these checks on any day."
- C. "We had a big outage at my last company and the team fixed it together."
- D. "I always find root causes, because I am very detail-oriented."

**Your answer:**

**8.** At 06:30 Noor wants an answer before her ten o'clock call, and the batch of RS has not arrived. Which reply fits this page's advice on deciding with incomplete information?

- A. "Most of the drop looks like a late load of RS: its batch has not arrived, and it never misses a Tuesday. I will confirm when it lands, by 09:30. One seller looks like a real change, confirmed by his admin log. Nothing irreversible is needed before then."
- B. "I cannot say anything until every batch is in."
- C. "Revenue fell 10%; I have told the seller team in RS to call their sellers."
- D. "It is noise, ignore it," without saying why

**Your answer:**

**9.** You drill with the question library: you write your own SQL for `busiest_week_per_state_2018`, and your query returns 27 rows. `--show` prints the verified answer. What is the quickest sign that yours differs, and the likely reason?

- A. The column names differ, so nothing can be compared
- B. The entry says `-- rows: 43`, and 27 is one row per state: you kept one day per state, probably with `ROW_NUMBER`, where the question wants every tied day
- C. Your query was faster, so it must be wrong
- D. 27 is right, and the library is out of date

**Your answer:**

**10.** The model solution took 95 ms (median of 7 runs). The interviewer asks: "What if we had 5,000 regions and ten years of data?" Which answer fits this page?

- A. The grid grows with regions × days, 27 × 218 = 5,886 rows today and about 18 million then; each window sorts one region's rows once, so the work grows like sorting, a little faster than the rows, not with their square; reading the orders grows first, so the time range stays on the bare column for an index, and a dashboard would store daily counts per region
- B. It would take 5,000 × 10 times longer, because SQL work always grows with the square of the data
- C. Nothing changes: window functions take the same time for any data
- D. It cannot be done with a date spine; you need a different database

**Your answer:**

**Done?** Check yourself in [Answers: quiz after](#answers-quiz-after).

## Interview questions

Start with question 1, the one of this iteration: open [`interview/stories/dig-deep-root-cause.md`](../../interview/stories/dig-deep-root-cause.md) (a template with guiding prompts in *italics*, where you write; Markdown, plain text with a few marks such as `#` for a heading). Fill in the four parts of STAR from the facts listed in it, then say the story out loud with a timer, under two minutes. Then write the second ending, the decision with incomplete information, in three or four sentences. Write only what happened: Orbit is your own project, and its exercise had planted causes; say both. If time is left, answer one more question out loud. Then compare with the [model answers](#answers-interview-questions).

A few words that appear below:

- **Root cause:** the first cause in the chain behind a problem, whose fix makes it go away for good.
- **STAR:** Situation, Task, Action, Result, the four parts of a story about your work.
- **Moving average:** the average of the last few days, recomputed as the day moves on.
- **Date spine:** a full list of days, so that a day with nothing still has a row.

### Behavioral

**1. Tell me about a time you had to dig deep to find the root cause of a problem.**

*STAR, with the Action as an investigation: is it unusual, check the data, split, a second source; one guess ruled out; a number; what you left behind.*

**2. Tell me about a decision you made with incomplete information.**

*What you knew and did not know, the cost of waiting against the cost of being wrong, a decision easy to undo, your confidence said out loud, and what happened when the facts arrived.*

### SQL

**3. You get fifteen minutes for a SQL task you have never seen. How do you use them?**

*The patterns first, then time boxes: 3, 2, 7, 3; check the rows of each step; reconcile; cost in sizes.*

**4. You compute a seven-day moving average, and some days have no rows. What goes wrong, and how do you fix it?**

*ROWS counts rows; avg divides by rows; a spine or RANGE with sum ÷ 7; a lead-in; filter after the window.*

**5. How do you know a SQL answer is right when nobody gives you the expected result?**

*Reconcile a total with the table; count rows after each step; one small group by hand; a second way to write it.*

### From the question banks

The folder [questions/](../../questions/) holds three lists of interview questions, with an estimate of how often each one is asked: **AI** (AI engineering), **DE** (data engineering) and **ML** (machine learning engineering). The number is the question's number in its list. This iteration prepares you for the questions below. Ask yourself each one. The last column says where on this page the answer is.

| Bank | Question | Where the answer is |
|---|---|---|
| DE 138 | Dive deep: tell me about a time you dug into the details to find the root cause of a problem | [Interview question 1](#answers-interview-questions), [Theory, part 6](#6-tell-me-about-a-time-you-had-to-dig-deep) and [part 8](#8-star-told-as-an-investigation), and the template [`dig-deep-root-cause.md`](../../interview/stories/dig-deep-root-cause.md) |
| DE 242 · AI 494 · ML 480 | Tell me about a decision you made with incomplete information (or incomplete data) | [Interview question 2](#answers-interview-questions), [Theory, part 7](#7-a-decision-with-incomplete-information), and the second ending of [`dig-deep-root-cause.md`](../../interview/stories/dig-deep-root-cause.md) |

## Finish

1. Score your mock round in [`interview/mocks/048-sql-round.md`](../../interview/mocks/048-sql-round.md): 0 to 2 points each for clarifying, correctness, edge cases, explaining out loud and checking (theory part 4), then **what went well**, your **three weakest moments**, and whether a weak moment of your first round came back. Compare your query with [Answers: practice](#answers-practice) first.

2. Add a row for this iteration to the [progress table](../README.md#progress), with your two quiz scores and the date, for example:

```
| 048 | [Review: the SQL round](phase-04-analytics-sql/048-review-the-sql-round.md) | Review | 6/10 | 9/10 | 2027-02-03 |
```

3. Nothing about the product was measured in this iteration (the time of the mock round's query describes its answer, not a part of Orbit), so there is no row for the [scoreboard](../../docs/scoreboard.md).

4. Update the counts in the README (how many iterations you have finished, how ready you are for each interview, how far the next milestone is):

```bash
uv run python scripts/build_roadmap.py
```

5. Save a snapshot of your work in git (the project's history) and upload it. `git add -A` also takes your notes in `interview/`:

```bash
git status
git add -A
git commit -m "Iteration 048: review of phase 04, the SQL round, a root-cause story"
git push
```

**Phase 04 is over.** You can now rank inside groups and say what ties do, add up and smooth over time with a frame you chose, compare with yesterday and last year without trusting a missing row, keep the newest version of a row and load only what changed, count active users, cohorts and churn, build a funnel and a report with subtotals, cut clicks into sessions and find streaks and peaks, give every day a row on the right clock, clean text, lists and JSON and describe numbers with medians and outliers, and investigate a drop without blaming the wrong cause. The phase left 87 verified questions in the library, for the assistant and for your own drills. If a quiz score was low on this page, the answers say where each idea was taught: reread that part before you move on.

**Next: Phase 05, [*Numbers, vectors and gradients*](../phase-05-numbers-and-gradients/README.md).**

## Answers

Open each part only after you have answered its questions.

### Answers: quiz before

**1. B.** Taught in 'Window functions: ranking', theory part 6. PostgreSQL computes the places in a step called `WindowAgg`, walking down the rows sorted by city and revenue. The `Run Condition` line shows that it saw the filter `place <= 3` of the outer step: once a city's place passes 3, it stops handing that city's rows on, so the outer filter has less to throw away.
*Why not the others:* A: the ranking is computed once, in one walk over the sorted rows. C: a city with one or two sellers returns what it has (369 cities have one seller). D: the condition is about the place inside each city, not about which cities are read.

**2. C.** Taught in 'Window functions: running totals', theory part 2. A centered window of 7 takes 3 days before and 3 days after, so each value is smoother and sits in the middle of its week. But it needs the future: today, yesterday and the day before cannot have a value until three more days have passed. A trailing window (`6 PRECEDING AND CURRENT ROW`) has a value for today.
*Why not the others:* A: both windows are computed in one walk over the sorted rows. B: `PARTITION BY` is optional in any window. D: each day is used once in each window it falls in, as in the trailing window.

**3. A.** Taught in 'Window functions: comparing rows in time', theory part 6. Months have different lengths: 31 days against 28 is about 11% more days, so some of the February-to-March growth is only the calendar. Revenue per day (the month's revenue divided by its days) removes it when it matters.
*Why not the others:* B: a month of 28 days and one of 31 are not the same amount of selling time. C: weekdays matter too, but so does the length; the page names the length. D: year-over-year answers another question (the season); it does not fix the length of the months.

**4. C.** Taught in 'Duplicates and upserts', theory part 6. `TRUNCATE` swaps in a new empty file instead of deleting rows, which is why it was fast (0.31 s) and left a compact table. The price, from the documentation: it takes an `ACCESS EXCLUSIVE` lock, so every reader waits until the load commits, and it is not MVCC-safe, so a transaction that started earlier can see the table empty. Fine for a table nobody reads during the load, bad for a dashboard.
*Why not the others:* A: that describes `DELETE`, which writes every deleted row; `TRUNCATE` does not. B: in PostgreSQL, `TRUNCATE` works inside a transaction and is undone by a rollback. D: also `DELETE`'s problem: deleted row versions wait for VACUUM; `TRUNCATE` leaves none.

**5. D.** Taught in 'Product metrics: active users, retention, churn', theory part 5. Churned this month = MAU last month − retained: 54,010 − 13,207 = 40,803. Every May visitor was either active again in June (retained) or not (churned). The resurrected visitors are June visitors who were not active in May, so they play no part in May's churn.
*Why not the others:* A: 1,752 are the resurrected, June visitors back after a break. B: 13,207 are the retained, the opposite of churned. C: 39,051 subtracts the resurrected as well, who were never May visitors.

**6. D.** Taught in 'Funnels and pivots', theory part 8. In a subtotal row, the column that was not grouped holds NULL, so a real NULL and a subtotal NULL look alike. `GROUPING(device)` is 1 in a row where `device` was not grouped, 0 otherwise: `CASE WHEN GROUPING(device) = 1 THEN 'all devices' ELSE device END` labels the subtotals.
*Why not the others:* A: NULL has no letters at all. B: the order of rows is not fixed without an ORDER BY, and it says nothing about meaning. C: replacing NULLs changes the data; `GROUPING()` exists exactly to avoid that.

**7. B.** Taught in 'Sessions, streaks and overlaps', theory part 5. Two intervals overlap when each starts before (or when) the other ends: 21:00 <= 21:20 and 21:10 <= 21:10, both true. With sessions open at their first and last click, they share the moment 21:10; that is also why the event sweep puts a start before an end at the same moment.
*Why not the others:* A: that would be the rule for intervals that do not include their end; the page treats sessions as closed. C: the rule is about time only; concurrent sessions of different visitors are what the peak counts. D: the start and end are all the rule needs.

**8. B.** Taught in 'Time, dates and missing days', theory part 5. An as-of join finds, for each row, the latest row of another table at or before its time. `LATERAL` lets the subquery see the payment `p`; `ORDER BY ... DESC LIMIT 1` keeps the latest; `LEFT JOIN ... ON true` keeps payments with no such visit (1,625 had only direct visits). With the index on `(visitor_id, event_time)`, each payment reads a few rows backwards.
*Why not the others:* A: an equal time finds only the payment itself. C: the maximum of the channel names over all events is the alphabetically last name, not the latest visit, and it can come after the payment. D: a FULL JOIN on the day pairs every visit of a day with every payment, the fan-out of a range join.

**9. C.** Taught in 'Messy data in SQL', theory part 10. `SYSTEM` keeps each block of 8 kB with all its rows, and reads only the blocks it keeps, which makes it fast. But the rows of `geolocation` lie on disk in zip code order (`pg_stats` gives a correlation of 0.99999), so the rows of one block are neighbours: a sample of blocks is a handful of clumps, and its average jumps from seed to seed. `BERNOULLI` decides row by row, so its sample is spread out.
*Why not the others:* A: no sampling method changes the values. B: `BERNOULLI` reads every row and keeps each with the chance given. D: `REPEATABLE (seed)` works with both methods.

**10. A.** Taught in 'Why did the number drop?', theory part 2. Data problems tend to have sharp edges, an exact zero, a whole state, a clean cut at one moment, and they fix themselves when the late data arrives: RS had nothing at 06:00 and 2,812.20 after its batch landed at 09:12. Real changes look like behaviour: partial, spread over many rows, and confirmed by another system.
*Why not the others:* B: spread over many rows is the look of a real change (or of noise). C: a second source confirming the drop makes it real. D: Saturdays are quieter in this shop every week; that is the calendar, which a same-weekday comparison removes.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress).

Now go back up and read the [theory](#theory).

### Answers: quiz after

**1. D.** Theory part 3, points 1 and 2, and the mock round. `daily` has a row only for a day with orders; Acre had none on 190 of the 212 days of the period. So "this row and the 6 rows before" can reach back weeks, and `avg` divides by the rows it found: a week in which Acre had 2 orders on one day becomes an average of 2 divided by a handful of rows instead of 2 ÷ 7. That is the trap of 'Window functions: running totals' and 'Time, dates and missing days' at once, and it hit 13 states, all with many empty days.
*Why not the others:* A: `avg` works as a window function; the frame is wrong, not the function. B: the moving average belongs to each state, so the partition by state is right. C: each order has exactly one customer, so the join cannot repeat it.

**2. A.** The mock round's trap C. `RANGE` with an interval counts days, so every window holds exactly the right days and every value is right. But the answer can only contain days that have rows, and a day without orders has none in `daily`. Acre's busiest week (4 orders, 0.57 per day) is reached on 7 days, and on 4 of them Acre had no order (15 and 17 January, 30 and 31 July); Amazonas loses one too. With the spine, those days have rows with 0 orders, and their seven days still tie.
*Why not the others:* B: the December days feed the windows in both versions and are removed before ranking. C: `RANGE` drops nothing on purpose; the missing days were never there. D: the last day of a state is a row like any other, if it had orders.

**3. C.** 'Window functions: ranking', and the mock round. `RANK` gives tied rows the same place, so every day that reaches a state's busiest average stays: 9 states tie, Acre on 7 days, Paraná and Mato Grosso do Sul on 3, six more on 2, which makes 43 rows. `ROW_NUMBER` numbers every row, so it keeps one day per state, and without a tie-breaker which one is the order of arrival. Which ranking is right is the interviewer's answer to the tie question: here, every tied day.
*Why not the others:* A: one row per state is what `ROW_NUMBER` gives; the question asked for every tied day. B: they give different answers, 43 and 27 rows. D: `RANK` keeps ties too; `DENSE_RANK` also would here, because only place 1 is kept.

**4. C.** Theory part 3, point 3; 'Window functions: running totals' (filtering first) and 'Window functions: comparing rows in time' (WHERE removes the neighbours). The week of 3 January is 28 December to 3 January. Filtered in the moving-average step, those December days are gone before the window runs, and 1 to 6 January get short weeks. Filtered in the next step, the averages already include them. The measurement: no state's busiest week ends on 1 to 6 January, so the early filter gives the same 43 rows today; on another year's data it would not.
*Why not the others:* A: the speed is about the same; the reason is correctness. B: a WHERE is allowed in a step with a window function; it only runs before the window. D: the filter keeps December out of the ranking, on purpose.

**5. B.** Theory part 2, rows "keep the latest version" and "compared with yesterday", and the person of 'Window functions: comparing rows in time'. `ROW_NUMBER() OVER (PARTITION BY person ORDER BY time DESC, order_id)` numbers each person's orders from the newest, with `order_id` as tie-breaker (276 second orders were placed in the same second as the first); `LAG` over the same partition ordered by time gives the order before. And Olist gives a new `customer_id` to every order: counted by `customer_id`, nobody has an order before.
*Why not the others:* A: `max` gives the newest time but not the order before it, and grouping by `customer_id` finds one order per id. C: a self-join on the date pairs strangers. D: DISTINCT removes repeated rows; it orders nothing.

**6. D.** 'Funnels and pivots' (a ratio of sums) and 'Product metrics: active users, retention, churn' (distinct counts do not add up). The conversion of four months is all the paying visitor-days over all the visitor-days, 25,339 ÷ 513,580 = 4.93%; the plain average gives small April as much weight as big July. And the different visitors of the whole period are 173,122: a person active in April and in May is one person, but sits in both monthly counts.
*Why not the others:* A: both numbers are the classic mistakes. B: the rate is right, the visitor count is not. C: the visitor count is right, the rate is not.

**7. B.** Theory parts 6 and 8. It says where it comes from ("a project of my own"), checks whether the drop is unusual, checks the data first, names a guess and how it was ruled out, finds a second cause with a second source, gives numbers in the result, and leaves a script behind. Under two minutes, and full of things to ask about.
*Why not the others:* A: no number, no guess ruled out, nothing left behind: the weak version of part 8. C: "we" hides what you did, and nothing is specific. D: a claim about yourself is not a story; the interviewer wants the time you did it.

**8. A.** Theory part 7. It says what is known and what is not, gives the confidence and the reason (RS never misses a Tuesday, its batch is missing), says when the missing fact will be checked, separates the real change with its second source, and notes that nothing irreversible is needed. Noor gets an answer for her call that will not embarrass her at 09:30.
*Why not the others:* B: waiting for every fact misses the call, although the answer could be corrected cheaply later. C: acting on the symptom wastes the seller team's morning on a late batch. D: "noise" may be right for the total, but it hides a real paused seller and gives no reason.

**9. B.** Theory part 5. The entry says how many rows the verified answer has (`-- rows: 43`), and a different count means a different answer: the quickest check. 27 is one row per state, which is what `ROW_NUMBER` (or `DISTINCT ON`, or `LIMIT 1` per state) gives; the question wants every tied day, which `RANK` keeps.
*Why not the others:* A: the column names do not matter; the rows and values do. C: speed says nothing about the answer. D: the library checked all 87 entries and each gave its expected rows; the 43 rows are on this page.

**10. A.** Theory part 4. The grid has one row per region and day; each window sorts one region's rows once, so the work grows like sorting (n × log n), a little faster than the rows: 18 million rows is a big but ordinary sort, nothing like the square of 18 million. The part that grows first is reading the orders for the period: the range is written on the bare column, so an index can serve it; and a dashboard that asks every day would store daily counts per region as a summary table.
*Why not the others:* B: the square is the cost of a self-join or a correlated subquery that compares every row with every row; this query compares nothing pairwise. C: every query does more work on more data. D: a spine of 18 million rows is a normal size for PostgreSQL.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress) next to your quiz-before score.

Next: the [interview questions](#interview-questions).

### Answers: interview questions

Read these only after you have answered out loud. The stories below use the facts of 'Why did the number drop?', which you measured yourself; tell them in your own words, and only what you really did.

#### 1. Tell me about a time you had to dig deep to find the root cause of a problem.

The shape: STAR, with the Action as an investigation (is it unusual, check the data, split, a second source), one guess ruled out, numbers in the result, and something left behind. Under two minutes.

> **Situation.** In a project of my own, I built an analytics layer on a real Brazilian marketplace's orders in Postgres. To practise investigations, I made an exercise from real sales with two causes hidden in it: the 06:00 report showed Tuesday's revenue 10% below a usual Tuesday.
>
> **Task.** I had to say, before a ten o'clock meeting, whether something had changed in the shop, whether the data was wrong, or whether it was noise.
>
> **Action.** First I checked whether 10% was unusual: on this shop, 143 of 518 days are 10% below their usual day, so one day alone means little. Then I checked the data before believing it: row counts, duplicates, load times, and segments that sold on all four usual Tuesdays and had nothing today. One state, Rio Grande do Sul, was at exactly zero, and its batch had arrived at 09:12, after the report. My first guess was that its sellers had a problem; I ruled it out by rerunning with the late rows: the total became −2.3%, and that state had in fact a good day. The rest I split by seller, in points that add up to the total change: one top seller was at zero, and the sellers' admin log showed he had paused his listings at 22:47 the night before.
>
> **Result.** Of the 3,640-reais drop, 2,812 were a data problem, gone by 09:12; 642 a real change, a seller who brings about 1,180 reais every Tuesday; 186 ordinary noise. I left a script that runs the same checks and the split on any day. What I learned: the biggest segment in the report was not where the real change was, and the first cause I found hid a second one.

About 280 words. A real drop you can add as a second proof: "the same method on the real data of 23 May 2018 showed every hour and 24 of 25 states down; no single seller explained it, so the cause was outside the shop: Brazil's truck drivers' strike". The follow-ups to expect: "How did you know 10% was normal?", "Why points and not percents?", "What would you automate?" (a check that the batches of every state arrived before the report runs).

#### 2. Tell me about a decision you made with incomplete information.

The same investigation, told as a decision:

> At 06:30, with the meeting at ten, I knew that revenue looked 10% down and that one state's batch had not arrived; I did not know what was in it. Waiting for everything would miss the meeting; calling the state's sellers would waste their morning if the data was only late. So I said what I knew and how sure I was: most of the drop looked like a late load, because that state had sold on every usual Tuesday and its batch was missing; one seller looked like a real change, confirmed by his admin log. I said I would confirm by 09:30, and nothing irreversible was needed before then. The batch arrived at 09:12, the total became −2.3%, and the seller stayed the one real change. What I learned: name what you do not know, and make the decision you can correct cheaply.

What the interviewer hears: the unknowns named, the cost of waiting weighed against the cost of being wrong, a reversible decision, confidence said out loud, and a follow-up when the facts arrived. On the real data of May 2018 the incomplete part is different: the public data has no load times, so freshness could not be checked, and the cause, the strike, came from a source outside the data; say that instead of pretending the data proved it.

#### 3. You get fifteen minutes for a SQL task you have never seen. How do you use them?

- **Patterns first:** say which patterns the task combines (a group, a ranking with ties, a frame, a spine, the edges of the data).
- **3 minutes:** restate, ask the two to four questions that change the SQL, name the edge cases.
- **2 minutes:** the plan in steps, each with its grain.
- **7 minutes:** one CTE per step, with a row count after each one, so that a wrong step shows at once (the grid must be 27 × 218 = 5,886 rows).
- **3 minutes:** reconcile a total (the orders on the grid equal the 47,479 orders of the period), check one small group by hand, say the cost in sizes.
- Throughout: talk; when stuck, say where and how you would find out; when a time box ends, say what you would do next and move on.

#### 4. You compute a seven-day moving average, and some days have no rows. What goes wrong, and how do you fix it?

- **ROWS counts rows:** "6 PRECEDING" reaches back past the missing days, weeks for a quiet group.
- **avg divides by rows:** a week with orders on two days is divided by 2, not 7.
- **Fix 1, a spine:** a CROSS JOIN of the groups with `generate_series` of the days, a LEFT JOIN of the counts, `COALESCE` to 0; then rows are days, and `sum ÷ 7` is right.
- **Fix 2, RANGE:** `RANGE BETWEEN interval '6 days' PRECEDING AND CURRENT ROW` with `sum ÷ 7` gets the values right without a spine, but days without data still have no row, so they cannot appear in the answer (in the mock round, 5 tied days were lost).
- **The edges:** a lead-in of six days before the period, and the filter on the period after the window, in an outer step.
- On the shop: without a spine, 13 of 27 states got the wrong busiest week; Acre 1.50 instead of 0.57.

#### 5. How do you know a SQL answer is right when nobody gives you the expected result?

- **Reconcile a total** with one counted straight from the table: here 47,479 orders on the grid and in `orders`; in phase 01, 13,591,643.70 for the item prices.
- **Count the rows after each step**, and say what you expect before you look.
- **Check one small group by hand:** Acre had 24 orders in seven months; its busiest week, 11 to 17 January, holds 2 + 1 + 1 = 4, and 4 ÷ 7 = 0.57.
- **Write it a second way** and compare with `EXCEPT` in both directions: a self-join against a window, `NOT EXISTS` against `ROW_NUMBER`.
- **Try the edge cases you named:** ties, empty days, NULLs, the first and last days.

### Answers: practice

#### The interviewer's answers

Read only the answers to the questions you asked during the round.

- *Which orders count?* Every order placed, whatever its status: the question is about demand.
- *Which date?* The purchase moment, `order_purchase_timestamp`, as stored: the shop's clock, Brasilia time, for every state.
- *Which state?* The customer's state, where the order goes.
- *What is "2018 so far"?* 1 January to 31 July 2018. August is still filling up in this data (its last days fade to almost nothing), so leave it out.
- *What is the week of a day?* The day and the six days before it. The seven days may reach back into December 2017: the week of 3 January is 28 December to 3 January.
- *Days without orders?* They count as zero, as the task says.
- *Ties?* If several days reach the same busiest average, show them all.
- *The shape of the answer?* One row per state and busiest day: the state, the day, the average with two decimals; sorted by state and day.

Every number below comes from `sql/048-review-the-sql-round/mock_round.sql`, run on a copy of the shop on our server (the same data as your database `orbit`).

#### The model solution

**What to say first:** "This combines four patterns: a moving average with a frame, a date spine so that empty days count as zero, a ranking per state that keeps ties, and the edges of the data. Small states have many days without orders, so I build the full grid of states and days first; then rows are days, and a frame of six rows before is exactly six days. I start the spine six days before 1 January so the first week is full, compute the averages, and only then keep 2018 and rank."

```sql
WITH spine AS (
    -- one row per day, from 6 days before the period: 218 days
    SELECT g.d::date AS day
    FROM generate_series(timestamp '2017-12-26', timestamp '2018-07-31', interval '1 day') AS g(d)
),
states AS (
    -- the 27 states, from the customers, not from the orders of the period
    SELECT DISTINCT customer_state AS state FROM customers
),
daily AS (
    -- one row per (state, day with orders); one row of orders = one order
    SELECT c.customer_state AS state, o.order_purchase_timestamp::date AS day, count(*) AS orders
    FROM orders AS o
    JOIN customers AS c ON c.customer_id = o.customer_id
    WHERE o.order_purchase_timestamp >= timestamp '2017-12-26'
      AND o.order_purchase_timestamp < timestamp '2018-08-01'  -- half-open: all of 31 July
    GROUP BY 1, 2
),
grid AS (
    -- every state on every day, 0 where nothing was ordered: 5,886 rows
    SELECT s.state, sp.day, COALESCE(d.orders, 0) AS orders
    FROM states AS s
    CROSS JOIN spine AS sp
    LEFT JOIN daily AS d ON d.state = s.state AND d.day = sp.day
),
moving AS (
    -- on the grid, 6 rows before = 6 days before; 7.0 so nothing is cut by whole-number division
    SELECT state, day,
           sum(orders) OVER (PARTITION BY state ORDER BY day
                             ROWS BETWEEN 6 PRECEDING AND CURRENT ROW) / 7.0 AS avg7
    FROM grid
),
ranked AS (
    -- keep 2018 after the averages are computed, then rank; RANK keeps every tied day
    SELECT state, day, avg7, rank() OVER (PARTITION BY state ORDER BY avg7 DESC) AS place
    FROM moving
    WHERE day >= date '2018-01-01'
)
SELECT state, day, round(avg7, 2) AS avg_orders_7d
FROM ranked
WHERE place = 1
ORDER BY state, day;
```

**The result: 43 rows for the 27 states** (the file adds the weekday):

```
 state |    day     | weekday | avg_orders_7d
-------+------------+---------+---------------
 AC    | 2018-01-14 | Sun     |          0.57
 AC    | 2018-01-15 | Mon     |          0.57
 AC    | 2018-01-16 | Tue     |          0.57
 AC    | 2018-01-17 | Wed     |          0.57
 AC    | 2018-07-29 | Sun     |          0.57
 AC    | 2018-07-30 | Mon     |          0.57
 AC    | 2018-07-31 | Tue     |          0.57
 AL    | 2018-01-16 | Tue     |          1.86
 AL    | 2018-04-23 | Mon     |          1.86
 AM    | 2018-07-28 | Sat     |          1.00
 AM    | 2018-07-29 | Sun     |          1.00
 AP    | 2018-01-24 | Wed     |          0.86
 BA    | 2018-05-08 | Tue     |         13.14
 CE    | 2018-05-14 | Mon     |          5.43
 DF    | 2018-07-27 | Fri     |          7.86
 ES    | 2018-05-17 | Thu     |          6.71
 GO    | 2018-05-09 | Wed     |          8.14
 MA    | 2018-01-10 | Wed     |          3.57
 MG    | 2018-05-15 | Tue     |         35.86
 MS    | 2018-01-09 | Tue     |          3.14
 MS    | 2018-01-10 | Wed     |          3.14
 MS    | 2018-07-20 | Fri     |          3.14
 MT    | 2018-01-20 | Sat     |          4.00
 MT    | 2018-05-08 | Tue     |          4.00
 PA    | 2018-03-04 | Sun     |          3.86
 PA    | 2018-03-07 | Wed     |          3.86
 PB    | 2018-07-23 | Mon     |          2.14
 PE    | 2018-05-10 | Thu     |          5.86
 PI    | 2018-01-17 | Wed     |          2.71
 PR    | 2018-03-05 | Mon     |         15.71
 PR    | 2018-03-06 | Tue     |         15.71
 PR    | 2018-03-07 | Wed     |         15.71
 RJ    | 2018-03-02 | Fri     |         44.14
 RN    | 2018-03-05 | Mon     |          2.43
 RO    | 2018-02-23 | Fri     |          1.14
 RR    | 2018-03-01 | Thu     |          0.71
 RS    | 2018-03-22 | Thu     |         17.57
 RS    | 2018-03-23 | Fri     |         17.57
 SC    | 2018-05-15 | Tue     |         11.57
 SE    | 2018-07-26 | Thu     |          1.71
 SP    | 2018-05-18 | Fri     |        132.00
 SP    | 2018-05-19 | Sat     |        132.00
 TO    | 2018-03-02 | Fri     |          1.29
```

**What the result tells Priya, the part an interviewer enjoys:** São Paulo's busiest week, 132 orders a day, is reached on 18 and 19 May (the weeks of 12 to 18 and 13 to 19 May both hold 924 orders), two days before Brazil's truck drivers' strike began on 21 May, which 'Why did the number drop?' found in the same data. The big states peak in March and May; most of the small ones peak in January or July, but on tiny numbers: Acre's busiest week has **4 orders** in seven days, and it had 24 orders in seven months. A carrier plan for Acre should not be built on its "busiest week".

**The checks** (part 2 of the file):

```
 grid_cells | cells_with_orders | empty_cells_2018 | orders_on_grid_2018 | orders_in_table_2018
------------+-------------------+------------------+---------------------+----------------------
       5886 |              4258 |             1565 |               47479 |                47479
```

27 states × 218 days = 5,886 cells; only 4,258 had orders, so 1,628 cells (1,565 of them in 2018) exist only thanks to the spine. The orders on the grid add up to the 47,479 orders placed from 1 January to 31 July 2018, counted straight from `orders`: nothing lost, nothing counted twice. The emptiest states in 2018 (of 212 days): Acre 190 days without an order, Roraima 188, Amapá 180, Amazonas 152, Rondônia 128.

**The traps, measured** (part 3 of the file; "states wrong" means the state's days or value differ from the model's):

| Way | Rows | States wrong | States with a wrong busiest average |
|---|---|---|---|
| Model solution: spine, `ROWS`, `sum ÷ 7`, `RANK` | 43 | 0 | 0 |
| A: no spine, `ROWS`, `avg()` | 41 | 13 | 13 |
| B: no spine, `ROWS`, `sum ÷ 7` | 49 | 13 | 13 |
| C: no spine, `RANGE` 6 days, `sum ÷ 7` | 38 | 2 | 0 |
| D: the 2018 filter before the moving average | 43 | 0 | 0 |
| E: `ROW_NUMBER` without a tie-breaker | 27 | 9 | 0 |

- **A and B** are wrong for the same 13 states, all with many empty days: Acre 1.50 instead of 0.57, Amapá 2.00 instead of 0.86, Rondônia 2.00 instead of 1.14; even Pernambuco, with only 14 empty days, gets 6.14 instead of 5.86. São Paulo and the other big states, which sold on every day of 2018, come out right: a test on a big state alone would miss the bug.
- **C** gets every value right, and loses the 5 tied days that had no order (Acre on 15 and 17 January and 30 and 31 July, Amazonas on 29 July).
- **D** changes nothing today, because no state's busiest week ends on 1 to 6 January. It is still wrong: the first six days of January would get short weeks.
- **E** returns one day per state, so the 9 states with ties lose 16 days, and which day survives is luck.
- **F**, the ranking written in `WHERE`, stops with `ERROR: window functions are not allowed in WHERE`.
- One more, which the file does not run: counting rows of `order_items` instead of `orders` counts items. For São Paulo it gives 154.29 a day on 19 May alone, a different number and no tie.

**Edge cases to say out loud:** days without orders (Acre on 190 of 212 days); tiny groups (Acre's 4-order week); ties (9 states); the first days of January (the lead-in); the end of the data (August left out); the clock (Amazonas is an hour behind Brasilia, but the shop's clock is the definition for every state, as in 'Time, dates and missing days'); and the statuses (canceled orders count as demand here: ask).

**What it costs:** 95.1 ms (median of 7 runs, 87.1 to 109.0). `EXPLAIN ANALYZE` (the command that runs a query and shows the time of each step) says where it goes: about 57 ms to read the 48,266 orders of the period, join them with their customers and group them; about 26 ms to list the 27 states from all 99,441 customers (a small table of states would make that step almost free); and about 12 ms for the grid of 5,886 rows, its sort and its two windows. How we timed it: the model query alone in a file that starts with `\timing on` (psql prints how long each command took) and `\o /dev/null` (throw the rows away, so only the time is printed), run once to warm up and then 7 times; the median is the 4th of the 7 sorted times:

```bash
for i in 1 2 3 4 5 6 7; do
  docker exec -i orbit-postgres psql -U orbit -d orbit < my_query.sql | grep Time
done
```

---

<!-- nav:start -->
**Previous:** [047 · Why did the number drop?](047-why-did-the-number-drop.md) · **Next:** [049 · Vectors: lists of numbers with a direction](../phase-05-numbers-and-gradients/049-vectors-lists-of-numbers-with-a-direction.md) · [Phase 04: Questions in SQL](README.md) · [Roadmap](../../ROADMAP.md)

**Next milestone:** *A model learns with ten lines of math that you wrote yourself.* (Gradient descent by hand, in 6 iterations)
<!-- nav:end -->
