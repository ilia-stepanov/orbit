# 132 · History: slowly changing dimensions

`DE` · `Build` · [Phase 12: Tables built for questions](README.md) · 30 minutes

**Goal:** give the star a customer dimension that remembers. Today `dim_customer` holds one address per person, the address of their latest order, so a person who moved from São Paulo to Aracati takes all their old orders with them, and revenue per state is wrong in 18 states. Build a second table, `star.dim_customer_history`, with one row per **version** of each person's address and the moments each version was true, give every version its own key from the key map of 'Keys', and load it the way a nightly job would: day by day, in time order, with `MERGE`. Prove that loading a day twice changes nothing, and that the day-by-day table is identical to one rebuilt in one go from the shop's history. On the way, compare types 1, 2 and 3 on the same person, test what the open end of a version should hold, and measure why a fast-changing attribute gets a small table of its own.

**You will learn:** what a slowly changing dimension is, and the types 0 to 7 by what each does with an old value; how a type 2 table stores versions (valid-from and valid-to, half-open, a current flag) and why its open end is 9999-12-31 and not NULL, measured; why every version needs its own surrogate key while the person keeps a durable key; how to build a type 2 table from a history of snapshots with `lag`; how to load it incrementally with `MERGE` and `INSERT`, why one `MERGE` cannot do both safely, and how to make the load idempotent; what a mini-dimension is and when a fast-changing attribute needs one.

**Words you need first:**

- **Terminal:** the text window where you type commands. All commands on this page run in the project folder, `~/orbit`.
- **uv:** the tool that installs Python and the libraries the project needs; `uv run ...` runs a command with them ('Setup and first LLM call').
- **The star schema:** the shop's analytical model in the schema `star` of the PostgreSQL database: one **fact table**, `fact_order_items` (one row per order item, 112,650 rows, with price and freight), and **dimension tables** that describe the items (`dim_customer`, `dim_product`, `dim_seller`, `dim_date`, ...). `uv run python -m orbit.star.build` builds it ('A star schema for the shop').
- **Surrogate key, business key, key map:** our own number for a dimension row (`customer_key`); the id the business uses (`customer_unique_id`, the person); the table `star.key_map` that remembers which number each business key got, filled by `uv run python -m orbit.star.keys` ('Keys').
- **Window function, `lag`:** a function that looks at other rows next to the current one without merging them; `lag(x) OVER (PARTITION BY p ORDER BY t)` is x of the row before, among the rows of the same p ('Window functions: comparing rows in time').
- **MERGE:** the SQL command that joins a batch (the **source**) to a table (the **target**) and, for each pair, updates, inserts, deletes or does nothing ('Duplicates and upserts').
- **Idempotent:** running a job again leaves exactly what one run leaves ('Idempotency: safe to run twice').

> **From Maya, head of data:** Our report "revenue per customer state" moves money around every time a customer moves. A person who bought in São Paulo in May and moved to Aracati in November now counts all their purchases in Ceará, also the ones delivered to São Paulo, and last year's numbers change each month without anyone touching them. Please keep every address a customer had, with the dates it was valid, so that an old order keeps its old state, and load it a day at a time like the rest of our nightly jobs, safe to run twice.

## How to use this page

Everything for this iteration is on this one page. Work from top to bottom, and do not look at the answers before you have answered.

| Step | What you do | Time |
|---|---|---|
| [Quiz before](#quiz-before) | Answer 10 questions about earlier iterations, then check them | 5 min |
| [Theory](#theory) | Read the ideas behind this iteration | 5 min |
| [Practice](#practice) | Build the customer history day by day, load a day twice, rebuild, compare the types | 10 min |
| [Quiz after](#quiz-after) | Answer 10 questions about what you did, then check them | 5 min |
| [Interview questions](#interview-questions) | Answer two out loud, then compare with the model answers | 5 min |
| [Finish](#finish) | Write down your scores and what you measured, and save your work | 2 min |
| [Answers](#answers) | All the answers, at the end of the page | |

## Quiz before

All 10 questions come back to what earlier iterations taught. Most are about what this page builds on: the star and its customer dimension ('A star schema for the shop'), the key map ('Keys'), `lag` ('Window functions: comparing rows in time'), `MERGE` ('Duplicates and upserts'), half-open ranges ('Time, dates and missing days') and transactions ('Transactions and isolation'); three go further back, to 'Keys and normal forms', 'Idempotency: safe to run twice' and 'Run it every night: cron'. Each one is marked *review* with the iteration it comes from. Write your answer on the **Your answer** line under each question, or run `uv run python scripts/quiz.py 132` to answer by clicking. Answer all 10 first, and only then check them in [Answers: quiz before](#answers-quiz-before) at the end of this page.

A few words used below: a **table** holds rows (records) and columns (kinds of values); a **query** is a question written in SQL, the language of databases; a **dimension table** describes the events of a fact table (who, what, where, when).

**1.** *(review: 'A star schema for the shop')* One person's orders can carry different addresses (Olist writes the address on every order). Which address did the build put into `dim_customer`, the table with one row per person?

- A. The address of the person's first order
- B. The address the person used most often
- C. Every address, one row each
- D. The address of the person's latest order; 39 people ordered from more than one state, and asked per customer state, this rule moves 3,450.96 reais between 18 states

**Your answer:**

**2.** *(review: 'Keys')* What did 'Keys' say a customer dimension needs once it keeps several versions of one person?

- A. The business key `customer_unique_id` as its primary key, so that the versions stay together
- B. A second key map, one per version
- C. Its own surrogate key for every version, because the business key then repeats on several rows; the business key stays an ordinary column, and one number per person that never changes (a durable key) can be the person's number in the key map
- D. Hash keys instead of numbers, because numbers cannot name versions

**Your answer:**

**3.** *(review: 'Window functions: comparing rows in time')* What does `lag(customer_state) OVER (PARTITION BY customer_unique_id ORDER BY order_purchase_timestamp)` give on each person's FIRST order?

- A. The state of the person's last order
- B. The state of the same row
- C. An error, because there is no row before
- D. NULL: inside the person's rows (the partition) there is no row before the first one

**Your answer:**

**4.** *(review: 'Duplicates and upserts')* A `MERGE` loads a batch that holds only today's orders, and has the case `WHEN NOT MATCHED BY SOURCE THEN DELETE` (target rows that the batch lacks). What happens?

- A. Nothing: that case only fires for rows changed today
- B. MERGE refuses to run without a complete batch
- C. The rows of today that are missing from the batch are deleted
- D. Every older row of the table is "not in the source" and gets deleted; that case is only for a complete batch, or with a condition that limits it

**Your answer:**

**5.** *(review: 'Run it every night: cron')* The server was switched off for three nights. What does cron (the program that starts jobs at fixed times) do about the three missed runs?

- A. It runs all three at once when the server starts
- B. Nothing: cron does not catch up; loading the missed days afterwards (a backfill) needs a job that takes the day as an argument and is safe to run again
- C. It runs the last one only
- D. It moves the schedule three days later

**Your answer:**

**6.** *(review: 'Time, dates and missing days')* That page counted the events of one day with `event_time >= <midnight of 14 May> AND event_time < <midnight of 15 May>`, a **half-open range**. What does half-open mean here, and why does it matter?

- A. The start is included and the end is not, so an event at exactly midnight belongs to the next day only: no event is counted in two days, and days that follow each other leave no gap
- B. Both ends are included, so that no event is lost
- C. The end is included and the start is not, because the day ends at midnight
- D. It means the time zone is left open, so the query works on every clock

**Your answer:**

**7.** *(review: 'Transactions and isolation')* A transaction runs two statements: the first updates rows, the second fails. What remains of the first statement's changes?

- A. Nothing: atomicity means all of a transaction or none of it, so the database throws the first statement's changes away with the rest
- B. They stay, because the first statement had finished
- C. Half of them stay
- D. They stay until somebody runs `VACUUM`

**Your answer:**

**8.** *(review: 'Keys and normal forms')* In a sheet that repeats the seller's city on every one of its 2,033 rows, the seller moves to Campinas. What is the **update anomaly** that page showed?

- A. The database refuses to change the city
- B. The seller disappears when its last sale is deleted
- C. One fact changes, so 2,033 rows must change with it; changing only some of them (the rows of 2018) left the sheet saying "campinas" on 1,083 rows and "sao paulo" on 950 for the same seller
- D. A new seller cannot be stored before its first sale

**Your answer:**

**9.** *(review: 'Idempotency: safe to run twice')* A nightly job stores a day's rows with a plain `INSERT` (append). It runs twice for the same day. What happens, and what did the page name as the fixes?

- A. The second run fails, so nothing is stored twice
- B. The day's rows are stored twice; the fixes are to replace the whole day (the partition) or to upsert by key
- C. The second run replaces the first one by itself
- D. PostgreSQL notices the copies and skips them

**Your answer:**

**10.** *(review: 'Grain, facts and dimensions')* Which column of the shop belongs in a dimension table rather than in the fact table?

- A. The price of an item
- B. The state the customer lives in: a description you filter and group by, not a number you add up
- C. The freight paid for an item
- D. The number of items in an order line

**Your answer:**

**Done?** Check yourself in [Answers: quiz before](#answers-quiz-before), then come back and read the theory.

## Theory

What changes in a dimension and what to do with the old value, the types of slowly changing dimension, how a type 2 table stores time, the keys of a version, how to build such a table from a history and how to load it a day at a time, and what to do with attributes that change too often. Every new word is explained the first time it appears. Every number comes from our copy of the shop on this server, from the commands of the practice.

### 1. A dimension that changes, and the wrong answer it gives

A dimension describes things that live longer than one event: a customer, a product, a seller. Their descriptions change now and then: a person moves, a product gets a new category, a seller a new address. Such a dimension is called a **slowly changing dimension (SCD)**: "slowly", because the changes are rare compared with the events (a person orders many times between two moves). The question every warehouse must answer for each column: **when the value changes, what happens to the old one?**

The shop has the real thing. Olist gives a person a new `customer_id` for every order and writes the address on it, so the orders are a diary of addresses. Person `d44ccec1...`:

| Order placed | Zip code | City | State |
|---|---|---|---|
| 30 May 2017, 09:39:34 | 03533 | sao paulo | SP |
| 13 September 2017, 14:55:27 | 88371 | navegantes | SC |
| 10 November 2017, 13:55:00 | 62800 | aracati | CE |

Over all 99,441 orders, **252 people** have more than one address, with **259 changes**: 40 changes of state, 84 of city within a state, 135 of the zip code only. The build of 'A star schema for the shop' keeps one row per person, with the address of the latest order. That is a choice, and it gives a wrong answer: asked "revenue per customer state", it counts all three orders of `d44ccec1...` in CE. Compared with each order's own address, **18 states** are wrong and **3,450.96 reais** move between them; SP gains 2,069.38, PR loses 954.87, DF loses 800.70 (practice step 4). The total, 13,591,643.70, stays right: the money is all there, in the wrong states. And next month, when somebody else moves, last year's numbers change again.

An honest note on the data: an address on an Olist order is where the order was delivered, not necessarily where the person lives. Person `2410195f...` ordered to Canoas (RS) and twelve minutes later to São Caetano do Sul (SP): more likely a present than a move. The warehouse cannot tell; it records what the source says, and the dimension is "the delivery address of the person's orders".

### 2. Type 1, type 3, and type 0: one row per thing

The types are numbered by what they do with the old value. Three of them keep **one row per thing**:

- **Type 0: keep the original.** The value never changes in the warehouse, even if the source changes it: a date of birth, the date a customer first ordered, the state of the first order. Useful for "where do our customers come from".
- **Type 1: overwrite.** The new value replaces the old one; no history. Our `dim_customer` is type 1. Loading it is an upsert ('Duplicates and upserts'): `MERGE ... WHEN MATCHED AND (old values) IS DISTINCT FROM (new values) THEN UPDATE ... WHEN NOT MATCHED THEN INSERT`. Right for corrections (a misspelled city) and for attributes whose history nobody needs. Wrong when facts must keep the value of their own time: then every old fact silently changes its group.
- **Type 3: keep one previous value in an extra column.** The table gets `previous_state` next to `state`; a change moves the current value into `previous_state` and writes the new one. Kimball's group calls it an "alternate reality": a report can group by the new state or by the old one, for example right after a sales region is redrawn. Only one step back survives: `d44ccec1...` after the move to SC is (SC, previous SP), after the move to CE it is (CE, previous SC), and SP is gone. Over the shop, 6 people had more than two addresses, so 7 older addresses are lost for good (practice step 5). Type 3 also cannot say *when* the change happened, so it cannot put an order into the right state.

### 3. Type 2: a new row for every version

**Type 2** adds a **new row** for every change and keeps the old one. Each row is a **version**: one address of one person, with the moments it was true. `d44ccec1...` gets three rows:

| customer_version_key | customer_key | version | state | valid_from | valid_to | is_current |
|---|---|---|---|---|---|---|
| 11218 | 11122 | 1 | SP | 2017-05-30 09:39:34 | 2017-09-13 14:55:27 | false |
| 24390 | 11122 | 2 | SC | 2017-09-13 14:55:27 | 2017-11-10 13:55:00 | false |
| 32680 | 11122 | 3 | CE | 2017-11-10 13:55:00 | 9999-12-31 00:00:00 | true |

Kimball's group asks for at least three extra columns: an effective date, an expiration date and a current-row indicator. Ours:

- **`valid_from` and `valid_to`** (valid-from and valid-to dates): the version is true from `valid_from` **included** to `valid_to` **excluded**, a **half-open** range, written [valid_from, valid_to). Each version ends exactly where the next one starts (13 September, 14:55:27 is the end of SP and the start of SC), and the moment of the change belongs to the new version only. Read the rule for "the version valid at moment t" out loud: "valid_from is at or before t, and t is before valid_to": `valid_from <= t AND t < valid_to`. Worked example: the order of 13 September at 14:55:27 meets version 1? valid_from 30 May ≤ t, yes; t < 13 September 14:55:27? No (equal). Version 2? 13 September 14:55:27 ≤ t, yes; t < 10 November, yes: version 2, SC. Exactly one version, never two, never none. With closed ranges (both ends included), that order would find two versions and be counted twice.
- **`is_current`**, the **current flag**: true on the newest version of each person. It repeats what `valid_to` already says, but "the people as they are now" becomes `WHERE is_current`, the most common filter of all. A rule in the table makes the two agree: `CHECK (is_current = (valid_to = '9999-12-31'))`.
- **The open end.** The current version is valid "until further notice". What does its `valid_to` hold? Three choices, tested (practice step 5):
  - **NULL**, "no end yet". Then `t < valid_to` is "unknown" for every current version, and the rule above drops it. On a copy of our history with NULL ends, the plain rule found a version for **276 of the 99,441 orders**; "versions valid on 1 January 2018" gave **99 instead of 44,034**. Every query must add `COALESCE(valid_to, '9999-12-31')` or `OR valid_to IS NULL`; one forgotten query is silently wrong, and an expression around the column keeps an index on it from being used.
  - **'infinity'**, PostgreSQL's value later than every date. The rule works, but other tools cannot hold it: psycopg (the Python library that talks to PostgreSQL) refuses it with `DataError: timestamp too large (after year 10K): 'infinity'`, and most other databases and file formats have no such value.
  - **9999-12-31**, a real date far away. The rule works unchanged on every row, Python and pandas 3 read it, and every database has it. **Our choice.** Its one cost: it is a made-up date, so a query that computes "days until valid_to" must leave current versions out. (Wikipedia warns that an artificial high date can cause performance problems in some databases; we saw none here.)
- **Moments, not days.** Our versions start at the moment of the order (a timestamp), not at a date. Why: **14 times** a person ordered from two addresses on the same day (Canoas and São Caetano, twelve minutes apart). With days, two versions would start on the same day and the first would last zero days: `valid_from = valid_to`, which a half-open range cannot hold. A nightly copy of a source table (a **daily snapshot**) sees only the last address of each day: on our data it would find 96,341 versions instead of 96,355. When your source is daily snapshots, days are all you have; when it has moments, keep them.
- **The first version starts at the first order**, the first moment we saw the person. An order placed before that cannot exist in our data; a fact that arrives for a customer whose record has not arrived yet is the next page's problem.

### 4. The keys of a version

The business key `customer_unique_id` now repeats: `d44ccec1...` has three rows. So it cannot be the primary key any more, and three kinds of key live side by side, as 'Keys' foresaw:

- **`customer_version_key`**, the **surrogate key of the version**: one number per row (11218, 24390, 32680). The new module registers each version in the key map of 'Keys', under the dimension `customer_version`, with a business key that names the version: the person and the moment it starts, `d44ccec1...|2017-09-13 14:55:27`. New versions get "the highest number so far plus 1, 2, 3 ..." in the order they start (then by that text), the rule of 'Keys', so the same history always gives the same keys. A fact row that points to the version key points to one address of one person: that is what keeps an old order in its old state.
- **`customer_key`**, the **durable key**: one number per person that never changes across versions (11122 on all three rows). It is the number the key map already gave the person, the same as in `dim_customer`. It answers "all orders of this person, whatever their address".
- **`customer_unique_id`**, the **business key**, stays as an ordinary column, with `version` (1, 2, 3) to read the rows easily.

The table guards itself at the door, so a broken load fails instead of writing nonsense: a primary key on the version key; `UNIQUE (customer_unique_id, valid_from)` (no two versions of a person start at the same moment: the business key of a version); `CHECK (valid_from < valid_to)`; and a **partial unique index** (an index over only the rows where a condition holds) on `customer_unique_id WHERE is_current`: at most one current version per person. And, as in every dimension of the star since 'Keys', one **unknown** row with key -1, where a fact row that finds no version will point.

### 5. Building a type 2 table from a history: `lag`

If the source keeps its history (Olist writes an address on every order; other sources give a copy of the whole table every night), the whole type 2 table comes out of one query. This is the **full rebuild**:

1. Sort each person's rows by moment.
2. Keep a row if it is the person's first, or if its address differs from the row before. `lag(city) OVER w` gives the city of the row before, with `w` = `PARTITION BY customer_unique_id ORDER BY purchased_at, order_id` (the `order_id` makes the order fixed if two orders share a second). Compare with `IS DISTINCT FROM`, which treats NULL as a value.
3. Each kept row starts a version; it ends where the next kept row of the person starts: `lead(purchased_at, 1, '9999-12-31') OVER w`, the moment of the row after, or the open end for the last.

This is the classic "gaps and islands" pattern, and the answer to "build a type 2 table from daily snapshots". Note step 2: it compares with the row *before*, not with all earlier rows. Three people went back to an earlier address: person `47c1a303...` had zip 06634, then 06624, then 06634 again. That is three versions, not two: the August order must count at 06624. Grouping by address (`GROUP BY` address, `min(moment)`) would merge the first and the third into one version and be wrong.

On the shop: **96,355 versions** for 96,096 people (95,844 with one version, 246 with two, 5 with three, 1 with four), made in about 3.2 to 3.3 s (median of 5 runs, practice step 7).

### 6. Loading a type 2 table a day at a time

Most sources do not keep history: a customer system overwrites the address. Then the warehouse sees only today's values, the type 2 table is the only place where the old ones survive, and it must be loaded **incrementally**: each night, compare the new batch with what the table holds. Our module plays that night by night: one **batch** per day on which the shop took orders, **634 batches**, in time order. For one batch:

1. **Find the changes.** For each person in the batch, compare the first row with the person's current version and each later row with the row before (`lag` again). A row whose address differs starts a new version. Rows *older* than the person's current version are skipped: they are known already. (In a load in time order this never happens; it is what makes a second run harmless, below.)
2. **Give the new versions their keys** from the key map.
3. **Close**: a `MERGE` finds each changed person's current version and sets `valid_to` to the moment of the change and `is_current` to false.
4. **Open**: an `INSERT` adds the new versions, each ending where the person's next new version starts, the last one open.
5. **Write the log**: one row per loaded day in `star.customer_history_loads`, so the next run knows which days are new.

Steps 2 to 5 run in one transaction: all of it, or none ('Transactions and isolation'). A batch can hold two changes of one person (the 14 same-day pairs): the MERGE closes one version and the INSERT opens two, the first already closed. That is why the totals of the load say **245 versions closed** and **259 changes**.

**Why two statements, and not one MERGE?** MERGE runs, for each source row, the first `WHEN` clause whose condition holds: **at most one action per source row**, the PostgreSQL documentation says. A change needs two: close the old row (an update) and add the new one (an insert). The documentation also asks that every target row be matched by at most one source row. The well-known trick feeds each change in twice: once with the person's id, which matches and closes the current version, and once with NULL as the id, which never matches, so it falls into `WHEN NOT MATCHED` and inserts. We tried it (practice step 5): it worked when the closing rows came first, and failed with `duplicate key value violates unique constraint` when the inserting rows came first, because the new current row arrived while the old one was still current and the "one current version" index refused it. The documentation warns that the order in which MERGE reads its source is not fixed. So: **close with MERGE, then open with INSERT, in one transaction.** After each statement the table obeys every rule.

**Idempotent.** Load the day of 10 November 2017 again: 165 rows in the batch, **0 versions closed, 0 opened**, the same fingerprint (an md5 of every row: one changed value changes it completely). Each row of the day is either equal to the version it started (no change) or older than the person's current version (skipped). Loading Black Friday 2017 again skipped 5 of its 1,176 rows that way. The log is a record of what happened (its `runs` column counts the loads), like the "run done" lines of 'Idempotency: safe to run twice'; the history itself does not change.

**The same table both ways.** Day by day (634 batches) and the full rebuild in one go give **identical tables**, fingerprint `7b311313...`, also when both start from an empty key map: versions are numbered in the order they start, which a day-by-day load follows too. The module checks it after every run, with four more checks: one current version per person, versions that follow each other with no gap or overlap, the address of every loaded order equal to the version valid at its moment, and every version key equal to its number in the key map.

**What it costs.** Day by day: about 18 to 20 s for all 634 days (median 27 to 31 ms per day), in one transaction per day; the full rebuild: about 3.2 to 3.3 s. A real night has one batch: a day loaded again took a median of 31 ms for Black Friday. Each run of a batch reads a few hundred rows and touches a few; the rebuild reads everything every time. The module refreshes the statistics of each day's small staging table (`ANALYZE`), so that the planner of PostgreSQL knows the batch is small and looks the few new versions up by the key map's index.

### 7. Attributes that change too often: the mini-dimension, and types 4 to 7

Type 2 is right for attributes that change *slowly*. Some change often: age band, income band, a "how much does this person buy" score. In type 2, every change is a new version, and the dimension grows with every change. We measured it with a real fast-changing attribute, the person's **order-count band** ('1 order', '2 orders', '3-4 orders', '5+ orders', counting the order itself): from one order of a person to the next, the band changes **3,268 times**, the address 259 times. Put into the type 2 table, the band would make **99,367 versions instead of 96,355**: 92% of all changes would be band changes. In a shop where people order weekly, it would make a version per order.

The answer is a **mini-dimension** (Kimball's **type 4**: "add mini-dimension"): the fast-changing attributes go into a small table of their own, made of bands so that it stays small, here 4 rows (`order_band_key` 1 to 4). The **fact row** carries its key next to the customer key: the band at the time of the order is recorded with the order, and the customer dimension does not change at all. It answers a question type 1 cannot: revenue from orders placed while the person was in band '2 orders' is **365,549.97**; revenue of people whose band *today* is '2 orders' is **672,753.59**, because today's band counts their first orders too (practice step 6). We did not add the mini-dimension to the star: no report asks for it yet, and it belongs to the fact table, which this page does not change.

The other types, for the interview:

- **Type 5**: the mini-dimension, plus the key of the person's *current* band as a type 1 column in the customer dimension ("4 + 1"), so you can filter people by today's band without going through facts.
- **Type 6**: type 2 rows plus a type 1 copy of the attribute, `current_state`, overwritten on **all** versions of the person at each change ("1 + 2 + 3"). Every order can then be grouped by the state of its time or by today's state. For `d44ccec1...`, all three versions would say `current_state = CE`.
- **Type 7**: the fact table carries both the version key and the durable key; a report joins the version table for "as it was" or a current-only view for "as it is".
- A warning on names: Wikipedia calls **type 4** a **history table** (a current table next to a table of all changes), not a mini-dimension. Our star now has exactly that shape: `dim_customer` (one row per person, the current address) next to `dim_customer_history`. Say which meaning you use.

### 8. What changed in the star, and what comes next

A new module, [`src/orbit/star/scd.py`](../../src/orbit/star/scd.py), run after the keys:

```bash
uv run python -m orbit.star.build   # the star (unchanged)
uv run python -m orbit.star.keys    # our keys and the key map (unchanged)
uv run python -m orbit.star.scd     # the customer history, day by day
```

It owns two tables that the build never deletes: `star.dim_customer_history` (96,355 versions and the unknown row, 30.3 MB with its three indexes, against 16.4 MB for `dim_customer`) and `star.customer_history_loads` (634 days). It adds `customer_version` entries to the key map. Earlier modules did not change, and neither did their tests.

**The fact table does not point to the versions yet.** `fact_order_items` still carries `customer_key`, the person, and `dim_customer` keeps its type 1 answer, so the 3,450.96 reais still move in a report that joins the two. Practice step 4 shows the right numbers by finding, for each order, the version valid at its moment, but only as a check of the history. Giving every fact row the key of the right version, and handling an order that arrives late or a customer whose record arrives after the order, is the next page, 'The right version at the right time'. One fact for it: the fact table knows only the day of the purchase (`purchase_date_key`), and 14 times a person had two versions on one day, so the day alone is not always enough.

### Key terms

| Term | Meaning |
|---|---|
| **Slowly changing dimension (SCD)** | A dimension whose descriptions change now and then, with a rule for what happens to the old value |
| **Type 0** | Keep the original value; the warehouse never changes it |
| **Type 1** | Overwrite the old value; no history (our dim_customer) |
| **Type 2** | Add a new row for every change; each row is a version with the moments it was valid |
| **Type 3** | Keep one previous value in an extra column; only one step back survives |
| **Version** | One row of a type 2 table: one set of values of one thing, valid from one moment to the next change |
| **Valid-from and valid-to dates** | The moments a version starts (included) and stops (excluded) being true: [valid_from, valid_to) |
| **Half-open range** | A range that includes its start and excludes its end, so ranges that follow each other neither overlap nor leave a gap |
| **Open end** | The valid_to of the current version; here 9999-12-31, not NULL |
| **Current flag** | is_current: true on the newest version of each thing |
| **Durable key** | One number per real thing that stays the same in all its versions (customer_key) |
| **MERGE** | The SQL command that joins a source to a target and runs at most one action per source row; here it closes the old versions |
| **Full rebuild** | Making the whole type 2 table again from a complete history in one query, with lag |
| **Incremental load** | Loading only a new batch: close the changed versions, open new ones |
| **Mini-dimension** | A small separate dimension of banded fast-changing attributes, whose key the fact row carries (Kimball's type 4) |
| **Type 6** | Type 2 rows plus a current-value column overwritten on all versions of the thing |
| **Daily snapshot** | A copy of a whole source table taken once a day; it sees only the last value of each day |

### Common mistakes

- Overwriting (type 1) an attribute that reports group old facts by: last year's revenue per state changes every month (18 states, 3,450.96 reais here).
- NULL as the open end: the plain rule `valid_from <= t AND t < valid_to` drops every current version (276 of 99,441 orders found one).
- Closed ranges (`valid_to` included): the moment of a change finds two versions and is counted twice.
- Days instead of moments when the source has moments: two changes on one day give a version of length zero (14 cases here).
- Grouping by the address to find versions: A, B, A becomes two versions instead of three.
- Keying the type 2 table by the business key alone: it repeats; each version needs its own surrogate key, and the person keeps a durable key.
- One MERGE that closes and inserts, trusting the order of the source rows: with a "one current row" rule it worked or failed depending on that order.
- A loader that compares the batch with the current version only, without skipping older rows: a second run of an old day would open versions that are already there and break idempotency.
- `WHEN NOT MATCHED BY SOURCE THEN DELETE` in a load of one day's changes: every person not in today's batch would lose their history.
- A fast-changing attribute in type 2: the band would have made 3,012 extra versions here, and a version per order in a busier shop. Use a mini-dimension.
- Forgetting that in most sources the type 2 table is the only copy of the old values: back it up, and never drop it in a rebuild of the star.

### Read more

- Kimball Group, [*Type 2: Add new row*](https://www.kimballgroup.com/data-warehouse-business-intelligence-resources/kimball-techniques/dimensional-modeling-techniques/type-2/): the three extra columns and why the primary key must go beyond the natural key; the same site has a page for every type, from [*Type 0*](https://www.kimballgroup.com/data-warehouse-business-intelligence-resources/kimball-techniques/dimensional-modeling-techniques/type-0/) to [*Type 7*](https://www.kimballgroup.com/data-warehouse-business-intelligence-resources/kimball-techniques/dimensional-modeling-techniques/type-7/), including [*Type 4: Add mini-dimension*](https://www.kimballgroup.com/data-warehouse-business-intelligence-resources/kimball-techniques/dimensional-modeling-techniques/type-4-mini-dimension/) and [*Type 6*](https://www.kimballgroup.com/data-warehouse-business-intelligence-resources/kimball-techniques/dimensional-modeling-techniques/type-6/).
- PostgreSQL docs, [*MERGE*](https://www.postgresql.org/docs/current/sql-merge.html): "No more than one WHEN clause is executed for any candidate change row", one source row per target row, and the order of the source rows.
- PostgreSQL docs, [*Window functions*](https://www.postgresql.org/docs/current/functions-window.html): `lag` and `lead` with their offset and default value.
- Wikipedia, [*Slowly changing dimension*](https://en.wikipedia.org/wiki/Slowly_changing_dimension): all the types with small tables, the NULL against high-date question, and the other meaning of type 4.
- The book of this phase: Ralph Kimball and Margy Ross, *The Data Warehouse Toolkit* (third edition, Wiley, 2013), chapter 5 (procurement), where the types of slowly changing dimension, 0 to 7, are introduced.

## Practice

Everything runs in one **terminal** (the text window where you type commands), in the project folder: `cd ~/orbit`. No graphics card is needed. The shop's database must be running: `docker compose -f infra/docker-compose.yml ps` should show `orbit-postgres` as `healthy`.

What stays after this practice: in the schema `star`, the tables `dim_customer_history` and `customer_history_loads`, and 96,355 rows `customer_version` in the key map. Every other step only reads, or works in temporary tables or transactions that are rolled back. **To undo:**

```bash
docker exec -it orbit-postgres psql -U orbit -d orbit -c "DROP TABLE star.dim_customer_history, star.customer_history_loads; DELETE FROM star.key_map WHERE dimension = 'customer_version';"
```

(`DROP SCHEMA star CASCADE;` deletes the whole star, as before; the three commands of step 1 make everything again, with the same keys.) The shop's own tables are never changed.

Words again, briefly: a **version** is one row of the history, one address of one person, valid from `valid_from` (included) to `valid_to` (excluded); the **open end** is the `valid_to` of the current version, 9999-12-31; `customer_version_key` is the version's own key, `customer_key` the person's **durable key**; **type 1** overwrites, **type 2** adds a version, **type 3** keeps one previous value.

### 1. Build the star, its keys, and the history up to 30 September 2017 (2 min)

```bash
uv run python -m orbit.star.build
uv run python -m orbit.star.keys
uv run python -m orbit.star.scd --until 2017-09-30
```

The first two are the build of 'A star schema for the shop' and the keys of 'Keys', unchanged (skip them if your star has its keys already). The third runs [`src/orbit/star/scd.py`](../../src/orbit/star/scd.py): open it while it runs; the text at the top lists its six steps, and every SQL statement sits next to a comment. `--until 2017-09-30` stops the nightly load at the end of September 2017. What our server printed:

```
Loading the addresses day by day, in time order (one transaction per day):
  284 days (2016-09-04 to 2017-09-30): 27,582 rows, 39 versions closed, 26,816 opened; 6.3 s, median 22 ms a day
Checks:
  persons in the history = persons in the loaded orders     26,773  expected   26,773  ok
  current versions = persons (one each)                     26,773  expected   26,773  ok
  gaps or overlaps between versions                              0  expected        0  ok
  orders whose version has another address                       0  expected        0  ok
  version keys different from the key map                        0  expected        0  ok
  rows different from a full rebuild                             0  expected        0  ok
  versions                       26,816
  ...
  fingerprint                    557cb63585d9a856090b2d835ba90261
```

Each of the 284 days was one batch and one transaction. Look at person `d44ccec1...` now:

```bash
docker exec -i orbit-postgres psql -U orbit -d orbit -c "SELECT version, city, state, valid_from, valid_to, is_current FROM star.dim_customer_history WHERE customer_unique_id = 'd44ccec15f5f86d14d6a2cfa67da1975' ORDER BY valid_from;"
```

(`docker exec -i orbit-postgres psql ...` runs psql, PostgreSQL's own tool for typing SQL, inside the container.) Two versions: SP until 13 September 14:55:27, then SC, open (9999-12-31), current. The move to Aracati has not happened yet in the loaded days.

### 2. Load the rest, and look (2 min)

```bash
uv run python -m orbit.star.scd
docker exec -i orbit-postgres psql -U orbit -d orbit < sql/132-history-slowly-changing-dimensions/look.sql
```

The first command finds the 350 days the log does not list yet and loads them: `350 days (2017-10-01 to 2018-10-17): 71,859 rows, 206 versions closed, 69,539 opened` (14.3 s here), then the same six checks, all `ok`, and the fingerprint `7b311313611dd46a4dca2fbe9a716474`. Run it once more: `every day is loaded already: nothing to do`. [`look.sql`](../../sql/132-history-slowly-changing-dimensions/look.sql) only reads. What to look at:

- **Part 1:** the three orders of `d44ccec1...` and their three versions (the table of theory part 3); `dim_customer` says Aracati, CE.
- **Part 2:** 95,844 people with one version, 246 with two, 5 with three, 1 with four; 40 changes of state, 84 of city, 135 of zip code.
- **Part 3:** the three people who went back to an earlier address: three or four versions each, not two.
- **Part 4:** person `2410195f...`: Canoas, then São Caetano twelve minutes later; version 1 lasts twelve minutes. 14 times a person had two addresses on one day, and a daily snapshot (the last address of each day) would give 96,341 versions instead of 96,355.
- **Part 5:** the key map now has 96,355 `customer_version` keys; the three of `d44ccec1...` (11218, 24390, 32680); the unknown row (-1); the log, 634 days, 99,441 rows, 96,355 versions opened.

### 3. Load a day twice, then rebuild in one go (1 min)

```bash
uv run python -m orbit.star.scd --day 2017-11-10
uv run python -m orbit.star.scd --rebuild
```

The first loads the day of the move to Aracati again: `165 rows in the batch, 0 skipped (already known), 0 versions closed, 0 opened`, and the fingerprint is still `7b311313...`. The second throws the history away and makes it again from all 99,441 orders with one `lag` query (theory part 5): `96,355 versions in 2.5 s` (2.5 to 3.5 s in our runs), and again `7b311313...`. Day by day or all at once, the same table, the same keys.

### 4. The wrong answer, and the right one (1 min)

```bash
docker exec -i orbit-postgres psql -U orbit -d orbit < sql/132-history-slowly-changing-dimensions/wrong_state.sql
```

[`wrong_state.sql`](../../sql/132-history-slowly-changing-dimensions/wrong_state.sql) counts revenue per customer state three ways: each item in the state of its own order (the truth), in the state of `dim_customer` (type 1) and in the state of the version valid at the order's moment (type 2). The type 1 column disagrees with the truth in **18 states**, SP +2,069.38 first; `moved_type_1 = 3450.96`; the type 2 column disagrees nowhere (`moved_type_2 = 0.00`); all three totals are 13,591,643.70. The last table shows `d44ccec1...`: truth SP, SC, CE; type 1 CE, CE, CE; type 2 SP, SC, CE. (The join by moment here is a preview; the next page builds it properly.)

### 5. Types 1, 2 and 3, one MERGE, and the open end (2 min)

```bash
uv run python sql/132-history-slowly-changing-dimensions/three_types.py
docker exec -i orbit-postgres psql -U orbit -d orbit < sql/132-history-slowly-changing-dimensions/one_merge.sql
docker exec -i orbit-postgres psql -U orbit -d orbit < sql/132-history-slowly-changing-dimensions/open_end.sql
```

- [`three_types.py`](../../sql/132-history-slowly-changing-dimensions/three_types.py) plays the three orders of `d44ccec1...` day by day into the small Python versions of type 1, 2 and 3 in `scd.py` (`load_type1`, `load_batch`, `load_type3`) and prints each table after each day: type 1 ends with CE alone, type 3 with "current CE, previous SC", type 2 with three versions; the last day loaded again gives `{'skipped': 0, 'closed': 0, 'opened': 0}`. Then the whole history: type 1 equals the build's `dim_customer` for 96,096 of 96,096 people; type 2 in Python has 96,355 versions, `identical to star.dim_customer_history: True`; type 3 lost 7 older addresses of 6 people.
- [`one_merge.sql`](../../sql/132-history-slowly-changing-dimensions/one_merge.sql) tries the one-MERGE trick of theory part 6 on a tiny table: try 1 works (`UPDATE`, `INSERT`, `INSERT`), try 2, the same statement with the source rows in another order, ends with `ERROR: duplicate key value violates unique constraint "h_person_idx"` (on purpose), and try 3, MERGE then INSERT, works.
- [`open_end.sql`](../../sql/132-history-slowly-changing-dimensions/open_end.sql) copies the history with NULL as the open end: `null_end_plain 276`, `null_end_with_coalesce 99441`, `end_9999 99441`, and for 1 January 2018 `99` against `44034`.

### 6. The fast-changing band (1 min)

```bash
docker exec -i orbit-postgres psql -U orbit -d orbit < sql/132-history-slowly-changing-dimensions/mini_dimension.sql
```

[`mini_dimension.sql`](../../sql/132-history-slowly-changing-dimensions/mini_dimension.sql) works in temporary tables: band changes **3,268** against address changes **259**; type 2 with the band **99,367** versions against **96,355**; the four rows of the mini-dimension; and revenue per band at the time of the order (13,185,259.87 / 365,549.97 / 37,092.58 / 3,741.28) against the band of today (12,812,821.73 / 672,753.59 / 93,840.69 / 12,227.69).

### 7. Measure, and the tests (1 min)

```bash
uv run python sql/132-history-slowly-changing-dimensions/measure.py
uv run pytest tests/test_star_scd.py
```

[`measure.py`](../../sql/132-history-slowly-changing-dimensions/measure.py) times the full rebuild (5 runs), the 634 days one by one (3 runs) and a day loaded again (5 runs), each inside a transaction that is rolled back, so your history stays as it is (about two minutes). Ours, over two runs of the script: rebuild median **3.24 to 3.31 s**; day by day **17.9 to 20.4 s** (median **27 to 31 ms** a day, slowest day about 100 ms); Black Friday loaded again **31 ms**, 1,176 rows, 5 skipped, 0 closed, 0 opened; every fingerprint `7b311313...`. Before each day-by-day run the script runs `VACUUM` on the key map: every rolled-back run leaves about 96,000 dead rows there (a rolled-back insert stays in the table as dead rows until VACUUM removes them, 'Transactions and isolation'), and in an earlier version of the script without it, three runs in a row took 40, 56 and 71 s.

[`tests/test_star_scd.py`](../../tests/test_star_scd.py): twelve tests need no database. They play small histories through the Python twins (three addresses give three half-open versions; A, B, A gives three; day by day equals the full rebuild on a random history of 40 people; a batch loaded again changes nothing; two changes on one day close one version and open two; types 1 and 3) and check the SQL (the open end, the rules of the table, MERGE closes and INSERT opens, `lag` and `IS DISTINCT FROM`, keys from the key map). The thirteenth needs the database (skipped when PostgreSQL cannot be reached): it builds the star and its keys, loads the history day by day up to 31 March 2017, runs the checks, loads a day again, rebuilds, rebuilds from an empty key map, compares the four fingerprints, and rolls everything back. About 11 s on our server.

### What you built

- [`src/orbit/star/scd.py`](../../src/orbit/star/scd.py), `uv run python -m orbit.star.scd` (after the build and the keys): `star.dim_customer_history`, a type 2 customer dimension with one row per version, half-open `valid_from`/`valid_to`, open end 9999-12-31, current flag, a surrogate key per version from the key map and the person's durable key; loaded day by day with MERGE (close) and INSERT (open), safe to run twice, with a log of loaded days; `--rebuild` makes the same table in one go; checks after every run
- The queries and scripts: [`sql/132-history-slowly-changing-dimensions/`](../../sql/132-history-slowly-changing-dimensions/) (`look.sql`, `wrong_state.sql`, `three_types.py`, `one_merge.sql`, `open_end.sql`, `mini_dimension.sql`, `measure.py`)
- Tests: [`tests/test_star_scd.py`](../../tests/test_star_scd.py)

**For the assistant:** `star.dim_customer_history` has one row per version of a person's delivery address. For "as it was at moment t", use `valid_from <= t AND t < valid_to`; for "as it is now", `WHERE is_current`. `customer_key` is the person (the same as in `dim_customer`), `customer_version_key` one version. The fact table still points to the person, not to a version: counting revenue by `dim_customer.state` gives today's address for all of a person's orders.

## Quiz after

These questions are about what you built and saw. Write your answer on the **Your answer** line under each question. Answer all 10 first, and only then check them in [Answers: quiz after](#answers-quiz-after) at the end of this page.

Reminder: a **type 2** table keeps one row (a **version**) per change, valid from `valid_from` (included) to `valid_to` (excluded); the **open end** is the `valid_to` of the current version; a **durable key** is one number per person in all their versions; **MERGE** joins a batch to a table and runs at most one action per batch row; a **fingerprint** is an md5 of all the rows of a table, so one changed value changes it.

**1.** What does `star.dim_customer_history` hold for person `d44ccec1...`?

- A. One row, Aracati (CE), the latest address
- B. One row with Aracati as the state and São Paulo as the previous state
- C. Three rows, each with its own `customer_key`, because the person moved twice
- D. Three versions (SP, SC, CE): SP from 30 May 09:39:34 to 13 September 14:55:27, SC from then to 10 November 13:55:00, CE from then to 9999-12-31 and current; `customer_key` 11122 on all three, and its own `customer_version_key` on each

**Your answer:**

**2.** Why is the open end 9999-12-31 and not NULL?

- A. NULL takes more room on disk
- B. With NULL, `valid_from <= t AND t < valid_to` is never true for a current version: on a copy with NULL ends, only 276 of 99,441 orders found their version (and 99 instead of 44,034 versions were valid on 1 January 2018); every query would need COALESCE; 'infinity' works in PostgreSQL but psycopg (the Python library that talks to PostgreSQL) refuses to read it
- C. PostgreSQL does not allow NULL in a timestamp column
- D. 9999-12-31 makes the current flag unnecessary

**Your answer:**

**3.** The order of 13 September 2017 at 14:55:27 is exactly the moment `d44ccec1...` changed from SP to SC. Which version does it find, and why?

- A. Both versions, so it is counted twice
- B. Only version 2 (SC): the ranges are half-open, so 14:55:27 is the end of version 1, which is excluded, and the start of version 2, which is included
- C. Only version 1 (SP), because the change happens after the order
- D. None, so it points to the unknown row

**Your answer:**

**4.** Why does `orbit.star.scd` close old versions with a MERGE and open new ones with a separate INSERT?

- A. MERGE cannot update rows
- B. INSERT is faster than MERGE
- C. MERGE runs at most one action per source row, and a change needs two; feeding each change in twice worked or failed with a duplicate key on the "one current version" index depending on the order of the source rows; MERGE then INSERT, in one transaction, keeps every rule after each statement
- D. PostgreSQL 19 removed `WHEN NOT MATCHED THEN INSERT`

**Your answer:**

**5.** You load the day of 10 November 2017 a second time. What happens, and why?

- A. 165 new versions, one per row of the batch
- B. An error, because the day is in the log already
- C. 0 versions closed, 0 opened, the same fingerprint: each row is either equal to the version it started or older than the person's current version (skipped); only the log's `runs` grows
- D. The versions of that day are deleted and inserted again with new keys

**Your answer:**

**6.** How do the day-by-day load and the full rebuild compare?

- A. Identical tables (fingerprint `7b311313...`), also starting from an empty key map, because version keys are handed out in the order versions start; the rebuild took 3.2 to 3.3 s, the 634 days one by one 18 to 20 s
- B. The rebuild gives other keys, because it numbers all versions at once
- C. The day-by-day load misses the 14 same-day changes
- D. The rebuild is slower, because it compares every pair of orders

**Your answer:**

**7.** What does a type 3 table hold for `d44ccec1...` after all three orders?

- A. Current CE, previous SC: one step back only, so SP is gone; over the shop, 7 older addresses of 6 people are lost this way
- B. Current CE, previous SP, because type 3 keeps the first value
- C. Three columns: SP, SC and CE
- D. CE and the date of each move

**Your answer:**

**8.** Why does the order-count band not go into the type 2 history?

- A. Bands cannot be stored as text
- B. It changes far more often than the address (3,268 changes against 259); in type 2 it would make 99,367 versions instead of 96,355; a mini-dimension of 4 banded rows, whose key the fact row carries, records the band of each order without new versions
- C. Because the band is a measure, not a description
- D. Because the band never changes once a person has ordered

**Your answer:**

**9.** Revenue per customer state through the build's `dim_customer` (type 1) disagrees with each order's own state. By how much?

- A. The total is 3,450.96 reais too high
- B. Only in SP and CE, where most people moved
- C. In 18 states, with 3,450.96 reais in the wrong state; the total 13,591,643.70 stays right; through the version valid at each order's moment, no state disagrees
- D. Not at all: type 1 keeps the old addresses too

**Your answer:**

**10.** After this page, what does `fact_order_items` point to for the customer?

- A. The version valid at the order's moment, through `customer_version_key`
- B. The business key `customer_unique_id`
- C. Nothing: the column was removed
- D. Still the person (`customer_key`, the durable key, the row of type 1 `dim_customer`); giving each fact row the key of the right version is the next page, 'The right version at the right time'

**Your answer:**

**Done?** Check yourself in [Answers: quiz after](#answers-quiz-after).

## Interview questions

After this iteration you can answer these. Pick two, say your answer out loud in under 2 minutes, then compare with the [model answers](#answers-interview-questions) at the end of this page.

A few words appear in almost every question:

- **Slowly changing dimension (SCD):** a dimension whose descriptions change now and then, such as a customer's address, and the rule for what happens to the old value.
- **Version:** one row of a type 2 table, valid from one moment (included) to the next change (excluded).
- **Surrogate key, durable key, business key:** our number for one row (one version); one number per real thing across all its versions; the id the business uses.
- **MERGE:** the SQL command that joins a batch to a table and updates, inserts or deletes rows by their case.

### Data engineering

**1. Explain slowly changing dimensions of type 1, 2 and 3. How do you load a type 2 table?**

*Think of what each does with the old value, an example where each is right, the columns of a type 2 row, and the two steps of a load.*

**2. In a type 2 table, should the current row's end date be NULL or 9999-12-31?**

*Think of the range condition, what NULL does to it, indexes, and other tools that read the table.*

**3. You get a full copy of the customer table every night. Build a type 2 table from these snapshots.**

*Think of lag, of a person who goes back to an old value, and of what a daily snapshot cannot see.*

**4. What is a mini-dimension, and when do you need one?**

*Think of an attribute that changes every week, what it does to a type 2 table, bands, and where the key lives.*

**5. What are types 4 and 6? And 0, 5 and 7?**

*Think of "add mini-dimension" and "history table", and of a current value copied onto every version.*

**6. How do you make a type 2 load safe to run twice, and how do you test it?**

*Think of what a second run compares with, older rows, the business key of a version, fingerprints, and a full rebuild to compare with.*

### From the question banks

The folder [questions/](../../questions/) holds three lists of interview questions, with an estimate of how often each one is asked: **AI** (AI engineering), **DE** (data engineering) and **ML** (machine learning engineering). The number is the question's number in its list. This iteration prepares you for the questions below. Ask them yourself. The last column says where on this page the answer is.

| Bank | Question | Where the answer is |
|---|---|---|
| DE 63 | Build a type 2 table from daily snapshots with LAG | [Interview question 3](#answers-interview-questions), [Theory, parts 3 and 5](#5-building-a-type-2-table-from-a-history-lag) and [Practice, step 3](#3-load-a-day-twice-then-rebuild-in-one-go-1-min) |
| DE 73 | Slowly changing dimensions of type 1, 2 and 3 | [Interview question 1](#answers-interview-questions), [Theory, parts 2 and 3](#2-type-1-type-3-and-type-0-one-row-per-thing) and [Practice, step 5](#5-types-1-2-and-3-one-merge-and-the-open-end-2-min) |
| DE 75 | Load a type 2 table: MERGE, effective dates, the current flag | [Interview questions 1, 2 and 6](#answers-interview-questions), [Theory, parts 3, 4 and 6](#6-loading-a-type-2-table-a-day-at-a-time) and [Practice, steps 1 to 3](#1-build-the-star-its-keys-and-the-history-up-to-30-september-2017-2-min) |
| DE 103 | What is a mini-dimension? | [Interview question 4](#answers-interview-questions), [Theory, part 7](#7-attributes-that-change-too-often-the-mini-dimension-and-types-4-to-7) and [Practice, step 6](#6-the-fast-changing-band-1-min) |
| DE 104 | Slowly changing dimensions of type 4 and 6 | [Interview question 5](#answers-interview-questions) and [Theory, part 7](#7-attributes-that-change-too-often-the-mini-dimension-and-types-4-to-7) |

## Finish

1. Add a row for this iteration to the [progress table](../README.md#progress), with your two quiz scores and the date, for example:

```
| 132 | [History: slowly changing dimensions](phase-12-data-modeling/132-history-slowly-changing-dimensions.md) | Build | 6/10 | 9/10 | 2027-04-16 |
```

2. Add what you measured to the [scoreboard](../../docs/scoreboard.md), with your own numbers from practice steps 2, 3, 5 and 7 (put the next free number in the first column):

```
| N | 132 · History: slowly changing dimensions | Type 2 customer history from 99,441 orders (96,355 versions of 96,096 people), loaded day by day (634 batches) with MERGE + INSERT and rebuilt in one go; medians of 5 and 3 runs, 2 runs of the script | identical tables (fingerprint 7b311313...); a day loaded again: 0 closed, 0 opened; rebuild 3.2-3.3 s; 634 days 18-20 s, 27-31 ms a day | type 1: 18 states wrong, 3,450.96 reais moved; NULL open end: 276 of 99,441 orders found a version | `uv run python -m orbit.star.scd`; `uv run python sql/132-history-slowly-changing-dimensions/measure.py` |
```

3. Update the counts in the README (how many iterations you have finished, how ready you are for each interview, how far the next milestone is):

```bash
uv run python scripts/build_roadmap.py
```

4. Save a snapshot of your work in git (the project's history) and upload it. `git status` first: nothing under `data/` and no `.env` may be in the list (they are in `.gitignore`):

```bash
git status
git add -A
git commit -m "Iteration 132: History: slowly changing dimensions"
git push
```

## Answers

Open each part only after you have answered its questions.

### Answers: quiz before

**1. D.** Taught in 'A star schema for the shop': The build keeps one row per person with `DISTINCT ON (customer_unique_id) ... ORDER BY order_purchase_timestamp DESC`: the newest order's address. That page measured what the rule does (39 people with more than one state, 3,450.96 reais moved between 18 states) and handed the fix to this page.
*Why not the others:* A: the first address is a type 0 choice, not the build's. B: the build does not count addresses. C: one row per person is the grain of `dim_customer`; one row per address is the history this page adds.

**2. C.** Taught in 'Keys': When a person has three versions, `customer_unique_id` repeats on three rows and cannot be the primary key; each version needs a surrogate key, and the person's number in the key map can serve as the durable key. This page does exactly that: version keys under `customer_version`, the person's `customer_key` on every version.
*Why not the others:* A: a repeating column cannot be a primary key. B: one key map holds every dimension, versions included. D: integers name versions fine; a hash key would need the version in the hashed text.

**3. D.** Taught in 'Window functions: comparing rows in time': `lag` looks at the row before inside the partition; the first row of each person has none, so it gets NULL (or the default given as third argument). This page uses that NULL to know "the person's first row starts a version".
*Why not the others:* A: partitions do not wrap around. B: that would be `lag(x, 0)`. C: no error; NULL is the defined answer.

**4. D.** Taught in 'Duplicates and upserts': `NOT MATCHED BY SOURCE` fires for every target row the source lacks; a batch of one day lacks all older rows, so they are all deleted. This page's loader has no such case: a batch of one day's changes must never touch people who are not in it.
*Why not the others:* A: the case does not look at dates. B: MERGE runs; it cannot know the batch is partial. C: rows missing from a batch are not in the target by way of the batch; the case is about target rows.

**5. B.** Taught in 'Run it every night: cron': cron starts jobs at their times and does nothing about times it missed; the missed days must be loaded afterwards, which needs the day as an argument and a job that is safe to run again. This page's loader has both: `--day` and a log of loaded days, so a plain run catches up every day not loaded yet.
*Why not the others:* A and C: that is what other schedulers (or anacron) can do, not cron. D: the schedule stays the same.

**6. A.** Taught in 'Time, dates and missing days': a day is [start, end): the start included, the end not, so the next midnight belongs to the next day and no event is counted twice; the range also let an index work (2.2 ms against 385 ms). The versions of a type 2 table use the same idea: [valid_from, valid_to).
*Why not the others:* B: with both ends included, an event at midnight would count in two days. C: the start of a day is its first moment, so it must be included. D: the time zone is written into the two midnights (`AT TIME ZONE`); half-open is about the ends.

**7. A.** Taught in 'Transactions and isolation': Atomicity: all or nothing. This page relies on it: the MERGE that closes versions and the INSERT that opens new ones run in one transaction per day, so a failure never leaves a person with a closed version and no new one.
*Why not the others:* B: a finished statement inside an open transaction is not saved until the commit. C: nothing is kept in halves. D: `VACUUM` cleans up old row versions; it does not decide what is saved.

**8. C.** Taught in 'Keys and normal forms': A fact stored on many rows must change on all of them; a half-done change contradicts itself. Type 1 is the clean way to change a fact stored once; type 2 is the clean way to keep both the old fact and the new one, each with its time.
*Why not the others:* A: the database changes it, which is the danger. B: that is the deletion anomaly. D: that is the insertion anomaly.

**9. B.** Taught in 'Idempotency: safe to run twice': Appending again adds the rows again; the fixes are to replace the whole partition or upsert by key. A type 2 load is harder: it changes rows (closes them) and adds rows, so this page makes the second run find nothing new instead.
*Why not the others:* A: a plain INSERT without a unique rule succeeds. C: an INSERT never replaces. D: PostgreSQL skips nothing by itself.

**10. B.** Taught in 'Grain, facts and dimensions': Measures (price, freight, quantities) are added up and live in the fact table; descriptions (state, category, weekday) are filtered and grouped by and live in dimensions. The customer's state is a description, and this page decides how its changes are kept.
*Why not the others:* A, C and D: they are numbers that are added up at the grain of an item: measures.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress).

Now go back up and read the [theory](#theory).

### Answers: quiz after

**1. D.** Three orders with three addresses give three versions, each ending where the next starts, the last one open and current. The person keeps the durable key 11122 (the same as in `dim_customer`); the versions have their own keys 11218, 24390 and 32680 from the key map.
*Why not the others:* A: that is type 1, `dim_customer`. B: that is type 3. C: `customer_key` is the person's number and stays the same; the version key differs.

**2. B.** A comparison with NULL is "unknown", and a join or a filter keeps only "true", so with NULL ends the plain rule loses every current version: 276 of 99,441 orders found one. A COALESCE in every query repairs it, until one query forgets. 'infinity' is PostgreSQL's own value, which psycopg cannot turn into a Python date. 9999-12-31 works in every tool.
*Why not the others:* A: a NULL takes no more room. C: NULL is allowed; that is the problem. D: the flag stays useful for `WHERE is_current`; the table even checks that the two agree.

**3. B.** Half-open: [valid_from, valid_to). 14:55:27 is not before version 1's end (they are equal), so version 1 does not hold; it is at version 2's start, which is included. Every moment finds exactly one version.
*Why not the others:* A: that would happen with closed ranges. C: the end of a version is excluded. D: there is always a version from the person's first order on.

**4. C.** The documentation: "No more than one WHEN clause is executed for any candidate change row." Closing and opening are two actions. The trick that feeds each change in twice depends on the order of the source rows, which MERGE does not fix: try 2 of `one_merge.sql` failed on the partial unique index. Two statements in one transaction are always right.
*Why not the others:* A: MERGE updates (it closes the versions). B: speed is not the reason. D: MERGE still inserts; the problem is two actions for one row.

**5. C.** The batch is compared with what the table holds: rows equal to the person's version make no change, rows older than the current version are skipped. Nothing closes, nothing opens, the fingerprint stays `7b311313...`. The log row of the day stays and counts one more run.
*Why not the others:* A: that would be a load without comparison. B: a day can be loaded again on purpose with `--day`. D: nothing is deleted; keys never change.

**6. A.** Both compute the same versions; the keys agree because new versions are numbered by "start moment, then business key", and a load in time order meets them in that order. The rebuild reads all orders once; the day-by-day load runs 634 small batches with several statements each.
*Why not the others:* B: the fingerprints were the same, from an empty key map too. C: the batches compare row by row inside a day, so the same-day changes are versions too (the 14 that were opened and closed in one batch). D: the rebuild was the faster one.

**7. A.** Type 3 keeps the current value and one previous value. The move to CE pushed SC into "previous" and SP out. Six people had three or four addresses, so seven addresses cannot be found in a type 3 table.
*Why not the others:* B: type 3 keeps the last previous value, not the first. C: one column per change would be a table that grows sideways. D: type 3 keeps no dates.

**8. B.** A type 2 table makes a version per change; the band changes at nearly every order of a repeat buyer. A mini-dimension keeps the fast attributes in a small table of bands; each fact row records the band of its own time, and the customer dimension does not change.
*Why not the others:* A: bands are text in the mini-dimension. C: the band describes a customer; it is filtered and grouped by. D: it changes with every order until '5+ orders'.

**9. C.** Type 1 gives each person one state, today's, for all their orders; 18 states end up with money from orders delivered elsewhere, 3,450.96 reais in all, while the total stays the same. The type 2 history, joined by moment, matches the truth in every state.
*Why not the others:* A: the total is right; the money is in the wrong states. B: 18 states differ, from SP (+2,069.38) to RS (+80.00). D: type 1 overwrites; there is nothing old left to keep.

**10. D.** This page builds and loads the history; it does not change the fact table. The fact table still has `customer_key`, the person, and reports through `dim_customer` still give today's address. The next page gives each fact row the version valid at its moment.
*Why not the others:* A: that is the next page's work. B: since 'Keys', the fact table holds only our integer keys. C: nothing was removed.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress) next to your quiz-before score.

Next: the [interview questions](#interview-questions).

### Answers: interview questions

Read these only after you have answered out loud. The words in **bold** are the proper technical terms: use them in a real interview. The plain explanation next to each one is for you, so you understand what you are saying.

#### 1. Explain slowly changing dimensions of type 1, 2 and 3. How do you load a type 2 table?

- **Type 1, overwrite:** the new value replaces the old; no history. For corrections and attributes nobody analyzes over time. Loaded as an **upsert** (MERGE or `INSERT ... ON CONFLICT DO UPDATE`). Cost: old facts change their group (our shop: 18 states wrong, 3,450.96 reais moved).
- **Type 2, add a row:** each change makes a new **version** with **valid_from / valid_to** (half-open) and an **is_current** flag; each version has its own **surrogate key**, the business key stays, a **durable key** names the thing across versions. Facts point to the version valid at their time, so history is preserved. Cost: more rows, and point-in-time joins.
- **Type 3, add a column:** `previous_state` next to `state`; one step back only, no dates. For a one-time reorganization ("old region and new region side by side").
- **Loading type 2, per batch, in one transaction:** (1) stage the batch, deduplicated; (2) detect changes by comparing tracked columns with the current version (`IS DISTINCT FROM`, or a row hash), and within the batch with `lag`; (3) **close**: `MERGE ... WHEN MATCHED THEN UPDATE SET valid_to = change_time, is_current = false`; (4) **open**: `INSERT` the new versions with new surrogate keys and the open end; (5) new business keys get their first version. Not one MERGE: one action per source row, and the double-feed trick depends on row order (it failed on our "one current row" index).
- **Guards:** unique (business key, valid_from), one current row per key, valid_from < valid_to, checks for gaps and overlaps after the load.

#### 2. In a type 2 table, should the current row's end date be NULL or 9999-12-31?

- **9999-12-31 (a high date), usually.** The point-in-time rule `valid_from <= t AND t < valid_to` then works on every row with no special case, and can use an index on `(key, valid_from, valid_to)`.
- **NULL breaks the rule silently:** `t < NULL` is unknown. On our history with NULL ends the plain rule found 276 of 99,441 orders; every query needs `COALESCE(valid_to, '9999-12-31')` or `OR valid_to IS NULL`, and the expression can block index use.
- **'infinity'** (PostgreSQL) works in SQL but not outside: psycopg refused to read it ("timestamp too large"), and Parquet, pandas and other databases have no such value. 9999-12-31 is readable everywhere (pandas 3 reads it; older pandas with nanoseconds could not go past 2262).
- **Keep a current flag anyway**, with a check that it agrees with the high date. Mention the minor downside: date arithmetic on valid_to must exclude current rows.

#### 3. You get a full copy of the customer table every night. Build a type 2 table from these snapshots.

- Stack the snapshots as rows `(customer_id, snapshot_date, attributes...)`.
- `lag(attributes) OVER (PARTITION BY customer_id ORDER BY snapshot_date)`; keep a row where it is the first or `IS DISTINCT FROM` the previous: each kept row **starts a version** (gaps and islands).
- `valid_to = lead(valid_from, 1, '9999-12-31') OVER (same window)`, `is_current = valid_to = '9999-12-31'`, `version = row_number()`.
- **Compare with the previous row, not with all earlier values:** A, B, A is three versions (three people did that in our shop). `GROUP BY` attributes would merge the two A's.
- **Limits of snapshots:** a change and change back within one day is invisible; on our data, daily grain gives 96,341 versions instead of 96,355. A deleted customer disappears from the snapshot: decide whether to close their version (a deletion flag).
- On Olist I did exactly this with each order as a snapshot of the address: 96,355 versions in about 3.3 s, identical to the day-by-day load.

#### 4. What is a mini-dimension, and when do you need one?

- **Problem:** an attribute that changes often (age band, income band, purchase frequency) makes a type 2 dimension grow by a version per change. In our shop the order-count band changed 3,268 times against 259 address changes: 99,367 versions instead of 96,355, and a version per order in a busier shop.
- **Mini-dimension (Kimball type 4):** move those attributes into a small separate dimension of **banded** values (here 4 rows: 1, 2, 3-4, 5+ orders); each **fact row carries its key** next to the customer key, recording the band at the time of the event. The big dimension stays slowly changing.
- **Gives** "revenue from orders placed while the customer was in band X" (365,549.97 for '2 orders' against 672,753.59 for people whose band today is '2 orders').
- **Type 5** adds the current band's key as a type 1 column in the customer dimension, to filter customers by today's band.
- **Also** for very large dimensions (millions of customers) whose frequently used attributes would otherwise be scanned in a huge table.

#### 5. What are types 4 and 6? And 0, 5 and 7?

- **Type 0:** keep the original value, never change it (date of birth, first-order state).
- **Type 4:** in Kimball's numbering, **add a mini-dimension** for fast-changing attributes; in the other common usage (Wikipedia), a **history table**: a current table plus a separate table of all past versions. Our star has the second shape: `dim_customer` (current) and `dim_customer_history`. Say which one you mean.
- **Type 5:** mini-dimension + the current mini-dimension key as a type 1 attribute in the base dimension (4 + 1).
- **Type 6:** type 2 versions + a type 1 **current-value column** overwritten on **all** versions of the key at each change (1 + 2 + 3): group facts by the value of their time or by today's value without a second join. For our person, all three versions would have `current_state = CE`.
- **Type 7:** the fact table carries both the version's surrogate key and the **durable key**; join the version table for "as was", a current-row view by durable key for "as is".

#### 6. How do you make a type 2 load safe to run twice, and how do you test it?

- **Compare, do not append:** a batch row creates a version only if its values differ from the version it would follow. A second run finds every row equal to what the first run stored.
- **Skip rows older than the current version** (they are loaded already, or are late arrivals for a separate path), otherwise a rerun of an old batch reopens history.
- **A business key per version** (business key + valid_from) with a **unique constraint**, so a duplicate version fails at the door; keys from a key map by that business key, so reruns and rebuilds give the same surrogate keys.
- **One transaction per batch** (close + open together) and a **load log** of batches, so a crash leaves a whole batch or nothing and a rerun knows what is new.
- **Test:** load, fingerprint (md5 of all rows), load the same batch again, same fingerprint (ours: 0 closed, 0 opened); load all batches in order and compare with a **full rebuild** from the complete history (ours: identical, also from an empty key map); after each load check one current row per key, no gaps or overlaps, and every fact's moment finds exactly one version.

---

<!-- nav:start -->
**Previous:** [131 · One big table or a star?](131-one-big-table-or-a-star.md) · **Next:** [133 · The right version at the right time](133-the-right-version-at-the-right-time.md) · [Phase 12: Tables built for questions](README.md) · [Roadmap](../../ROADMAP.md)

**Next milestone:** *The assistant asks your own model about a delivery.* (The agent asks a model, in 31 iterations)
<!-- nav:end -->
