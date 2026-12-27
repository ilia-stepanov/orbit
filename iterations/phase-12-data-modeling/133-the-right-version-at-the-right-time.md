# 133 · The right version at the right time

`DE` · `Build` · [Phase 12: Tables built for questions](README.md) · 30 minutes

**Goal:** make every order item of the star point to the address its customer had **when the order was placed**. 'History: slowly changing dimensions' built `star.dim_customer_history`, one row per version of each person's address, but the fact table still points to the person only, so "revenue per customer state" still counts every old order at today's address and puts 3,450.96 reais into the wrong states. Write the **point-in-time join** (find the version whose valid range holds the order's moment) two ways, compare them for correctness and speed, with and without indexes, and store its answer in a new column of the fact table, `customer_version_key`, filled by a new module that is safe to run twice. Then handle the two awkward cases of every warehouse: an order that arrives a week late, and an order for a customer whose record has not arrived yet.

**You will learn:** what a point-in-time (as-of) join is and how to write it in PostgreSQL, which has no built-in one: with a half-open range condition or with `LATERAL ... ORDER BY valid_from DESC LIMIT 1`; why the two agree on a clean history and disagree on a broken one; which index helps which way of writing it, and why for the whole table no index helps at all (measured); why the fact row should carry the version key, looked up once at load time; why the moment and not the day; what a late-arriving fact and a late-arriving dimension are, and how a placeholder row lets a fact keep its key while the customer is still unknown; how to make such a load repeatable and prove it.

**Words you need first:**

- **Terminal:** the text window where you type commands. All commands on this page run in the project folder, `~/orbit`.
- **uv:** the tool that installs Python and the libraries the project needs; `uv run ...` runs a command with them ('Setup and first LLM call').
- **The star schema:** the shop's analytical model in the schema `star` of the PostgreSQL database: the **fact table** `fact_order_items` (one row per order item, 112,650 rows, with price and freight) and the **dimension tables** that describe the items (`dim_customer`, `dim_product`, `dim_seller`, `dim_date`, ...) ('A star schema for the shop').
- **Surrogate key, durable key, key map:** our own number for a row; one number per person that stays the same in all their versions (`customer_key`); the table `star.key_map` that remembers which number each business key got ('Keys', 'History: slowly changing dimensions').
- **Version, valid_from, valid_to:** one row of `star.dim_customer_history`, one address of one person, true from `valid_from` (included) to `valid_to` (excluded); the current version ends at 9999-12-31 ('History: slowly changing dimensions').
- **LATERAL:** a subquery in `FROM` that may use the columns of the tables before it, so it runs once per row ('Time, dates and missing days').
- **Index, B-tree:** a sorted list of a column's values that points to the rows, so the database finds a few rows without reading the whole table ('Indexes and query plans').

> **From Noor, chief executive:** The board asked where last year's money came from, state by state, and our report gives a slightly different answer every month, because when a customer moves, all their old orders move with them. I want each order counted where the customer lived when they bought, and I want the same answer whenever I ask. Also, our nightly loads sometimes get an order days late, or an order from a customer the customer file does not know yet: those must not end up in the wrong state or disappear.

## How to use this page

Everything for this iteration is on this one page. Work from top to bottom, and do not look at the answers before you have answered.

| Step | What you do | Time |
|---|---|---|
| [Quiz before](#quiz-before) | Answer 10 questions about earlier iterations, then check them | 5 min |
| [Theory](#theory) | Read the ideas behind this iteration | 5 min |
| [Practice](#practice) | Give every item its version key, compare the ways of writing the join, play a late order and a late customer | 10 min |
| [Quiz after](#quiz-after) | Answer 10 questions about what you did, then check them | 5 min |
| [Interview questions](#interview-questions) | Answer two out loud, then compare with the model answers | 5 min |
| [Finish](#finish) | Write down your scores and what you measured, and save your work | 2 min |
| [Answers](#answers) | All the answers, at the end of the page | |

## Quiz before

All 10 questions come back to what earlier iterations taught. Most are about what this page builds on: the customer history ('History: slowly changing dimensions'), the keys ('Keys'), the build ('A star schema for the shop') and the as-of join ('Time, dates and missing days'); three go further back, to 'Idempotency: safe to run twice' and 'Transactions and isolation'. Each one is marked *review* with the iteration it comes from. Write your answer on the **Your answer** line under each question, or run `uv run python scripts/quiz.py 133` to answer by clicking. Answer all 10 first, and only then check them in [Answers: quiz before](#answers-quiz-before) at the end of this page.

A few words used below: a **table** holds rows (records) and columns (kinds of values); a **query** is a question written in SQL, the language of databases; a **version** is one row of a type 2 table (a table that adds a new row for every change), valid from one moment to the next change.

**1.** *(review: 'History: slowly changing dimensions')* The customer history starts each version at the **moment** of an order (a timestamp, with hours and seconds), not at its day. Why?

- A. Timestamps take less room on disk than dates
- B. 14 times a person ordered from two addresses on the same day; with days, the first of the two versions would start and end on the same day, a version of length zero that a half-open range cannot hold
- C. PostgreSQL cannot compare dates in a range condition
- D. The shop's orders have no day, only a moment

**Your answer:**

**2.** *(review: 'History: slowly changing dimensions')* When the day-by-day loader of the history meets a row of the batch that is **older** than the person's current version, what does it do?

- A. It opens a new version for it, in the middle of the history
- B. It stops with an error
- C. It skips it: such a row was loaded already, which is what makes a second run of the same day harmless
- D. It overwrites the current version with it

**Your answer:**

**3.** *(review: 'History: slowly changing dimensions')* What is a slowly changing dimension of **type 7**?

- A. The fact table carries both the version's surrogate key and the durable key, so a report can join the versions for "as it was" or the current row for "as it is"
- B. A dimension that keeps the seven newest values in seven columns
- C. A dimension that is rebuilt every seven days
- D. A type 2 table without a current flag

**Your answer:**

**4.** *(review: 'Keys')* To give `dim_customer` its surrogate key, `orbit.star.keys` made a **new table** and copied the rows into it, instead of adding a column with `ALTER TABLE ... ADD COLUMN` and filling it with an `UPDATE`. Why?

- A. PostgreSQL cannot add a column to a table that has rows
- B. An UPDATE cannot write a number taken from another table
- C. An UPDATE writes a new version of every row and leaves the old one behind as a dead row; when the page tried it, `dim_customer` more than doubled in size
- D. A new table gets its foreign keys automatically

**Your answer:**

**5.** *(review: 'Time, dates and missing days')* That page wrote its as-of join (for each payment, the latest earlier visit that was not "direct") two ways: with `LATERAL ... ORDER BY ... LIMIT 1`, and as a join that makes every pair and keeps the latest with `DISTINCT ON`. How does each grow with the data?

- A. Both read the whole table once, so they grow the same way
- B. LATERAL grows with the number of pairs; the join with the number of payments
- C. Neither grows: both answer from an index in constant time
- D. The join grows with the number of pairs (187,580 here; a loyal visitor with 500 earlier events makes 500 pairs per payment); LATERAL grows with the number of payments, each found by a short search in the index

**Your answer:**

**6.** *(review: 'A star schema for the shop')* You run `uv run python -m orbit.star.build` again on a star that later modules have already extended. What does the build do, and what must you do next?

- A. It drops and rebuilds only its own six tables (with CASCADE), so the modules that changed or depended on them must be run again after it, in their order
- B. It keeps every table and adds only the new rows
- C. It drops the whole schema `star`, key map and history included
- D. Nothing: a build that has run once refuses to run again

**Your answer:**

**7.** *(review: 'Idempotency: safe to run twice')* How did that page **prove** that its pipeline was idempotent (safe to run twice), rather than only claim it?

- A. It read the code and found no INSERT
- B. It ran the job once and checked that it finished without an error
- C. It ran the job once, took a fingerprint (a checksum computed from all the bytes), ran it ten more times and got the same fingerprint
- D. It counted the lines of the log

**Your answer:**

**8.** *(review: 'Keys')* A fact row points to the **unknown member** (-1) because its customer was missing from tonight's customer file. Two nights later the customer's record arrives. What did 'Keys' say must happen then?

- A. The fact rows must be moved from -1 to the customer's real row: their key must be rewritten, which is called handling a late-arriving dimension
- B. Nothing: -1 means "unknown" forever
- C. The unknown row's labels are overwritten with the customer's address
- D. The fact rows are deleted and the totals shrink

**Your answer:**

**9.** *(review: 'History: slowly changing dimensions')* In the full rebuild of the history, each version ends at `lead(purchased_at, 1, '9999-12-31') OVER w`, with `w` the person's rows sorted by moment. What does that give?

- A. The moment of the person's first order
- B. The moment of the row before
- C. Always 9999-12-31
- D. The moment of the person's next version start, or 9999-12-31 (the open end) for the person's last version

**Your answer:**

**10.** *(review: 'Transactions and isolation')* In PostgreSQL, what frees the space of old row versions that no transaction needs any more?

- A. COMMIT, at once
- B. VACUUM, which autovacuum runs automatically; the freed space is reused for new rows
- C. The next UPDATE of the same row
- D. Nothing: old versions stay forever

**Your answer:**

**Done?** Check yourself in [Answers: quiz before](#answers-quiz-before), then come back and read the theory.

## Theory

What a point-in-time join is and the two ways to write it, which index helps which way, why the fact row should carry the version key, and the two late cases. Every new word is explained the first time it appears. Every number comes from our copy of the shop on this server, from the commands of the practice.

### 1. The question: which version was true at that moment?

The customer history of 'History: slowly changing dimensions' knows three addresses of person `d44ccec1...`:

| customer_version_key | version | city | state | valid_from | valid_to |
|---|---|---|---|---|---|
| 11218 | 1 | sao paulo | SP | 2017-05-30 09:39:34 | 2017-09-13 14:55:27 |
| 24390 | 2 | navegantes | SC | 2017-09-13 14:55:27 | 2017-11-10 13:55:00 |
| 32680 | 3 | aracati | CE | 2017-11-10 13:55:00 | 9999-12-31 00:00:00 |

The person's three orders were placed at 30 May 09:39:34, 13 September 14:55:27 and 10 November 13:55:00. Each order must be joined to **the version that was valid at the moment of the order**: version 1, 2 and 3. Such a join is called a **point-in-time join**, or an **as-of join** ("the row as of that moment"): for each row of one table, find the row of another table that was true at that row's time. It is the join of 'Time, dates and missing days' (the latest visit at or before a payment), applied to a dimension with versions. Think of a passport photo: to see what someone looked like at their wedding, you take the photo that was valid on the wedding day, not today's.

Some databases have it built in: DuckDB writes `ASOF JOIN`, pandas has `merge_asof`. PostgreSQL has no such keyword, so we write it ourselves, in one of two ways.

### 2. Two ways to write it

**Way 1: the range condition.** A version holds the moment t when "valid_from is at or before t, and t is before valid_to":

```sql
SELECT ...
FROM moments AS m
LEFT JOIN star.dim_customer_history AS h
  ON h.customer_unique_id = m.customer_unique_id  -- the same person
 AND h.valid_from <= m.t                           -- the version had started
 AND m.t < h.valid_to                              -- and had not ended yet
```

Read it out loud with the order of 13 September 14:55:27. Version 1: 30 May ≤ t, yes; t < 13 September 14:55:27? No, they are equal. Version 2: 13 September 14:55:27 ≤ t, yes; t < 10 November, yes. Version 2 it is, and only version 2. This is the **half-open** range [valid_from, valid_to): the start is included, the end is not, so the moment of a change belongs to the new version only. `LEFT JOIN` keeps an order that finds no version (then the fact will point to -1, the unknown row, never to NULL).

**Way 2: LATERAL, newest first, take one.** For each order, walk the person's versions from the latest start backwards and keep the first that started at or before t:

```sql
SELECT ...
FROM moments AS m
LEFT JOIN LATERAL (
    SELECT h.customer_version_key
    FROM star.dim_customer_history AS h
    WHERE h.customer_unique_id = m.customer_unique_id
      AND h.valid_from <= m.t       -- started at or before the moment
    ORDER BY h.valid_from DESC      -- the latest start first
    LIMIT 1                         -- keep only it
) AS v ON true
```

It never looks at `valid_to`. **On a clean history** (each version ends exactly where the next one starts, no gaps, no overlaps, which the history's own checks guarantee), the two ways give the same answer: on all 112,650 items, **0 keys differ** (practice step 2). On a **broken** history they differ, and the way they differ is worth knowing (practice step 3, on a copy of `d44ccec1...`'s three versions):

- **An overlap** (version 1 made to end on 1 October instead of 13 September, so it overlaps version 2 for two weeks): the range join finds **two** versions for the order of 13 September, so the 199.00 reais of that order count twice, 398.00, in SP and in SC. This is the **fan-out** of 'Joins and their traps': a row repeated once per partner. LATERAL finds one (SC) and hides the problem.
- **A gap** (version 2 made to start on 20 September): the range join finds **none** (the fact would go to -1, and a check can count it); LATERAL finds version 1, SP, a version that had already **ended**: a wrong answer that looks right.

So the range condition is the honest one: it shows a broken history as missing or doubled rows, which checks can catch. Our module uses it, and uses LATERAL as a second opinion in its checks.

### 3. Three mistakes that look right: a closed range, the day, today

- **A closed range.** `m.t BETWEEN h.valid_from AND h.valid_to` includes both ends. Every order placed at the exact moment of a change then finds the old version and the new one. On the shop: **112,974 rows instead of 112,650**: **324 items of 259 orders counted twice, 31,438.58 reais** too much. (Each of the 259 address changes happened at an order, so each such order sits exactly on a boundary.)
- **The day instead of the moment.** The fact table knows the day of the purchase (`purchase_date_key`, a number such as 20170906). With days only, "valid on day D" becomes `valid_from::date <= D AND D < valid_to::date`. A version that starts and ends on the same day is then never found. Person `2410195f...` ordered to Canoas at 21:55:50 and to São Caetano do Sul at 22:07:43 on 6 September 2017: by day, both orders get São Caetano. Over the shop, **13 items of 12 orders** get another version, **5 items** another state, 1,154.73 reais (12 of the 14 same-day pairs; the other two first orders have no items). That is why the lookup uses `orders.order_purchase_timestamp`, the moment, found through the `order_id` that the fact row keeps.
- **Today's version.** Joining every order to the person's current version (`WHERE is_current`, or `dim_customer`) is the type 1 answer: it moves **3,450.96 reais** between **18 states**. It is right for a different question, "what do our customers, as they are today, buy?", and wrong for "where did the money come from?".

### 4. Store the key, or look it up each time?

Two places for the point-in-time join:

- **At query time:** every report joins facts to versions by moment. Nothing to store, but every analyst must write the range condition right (half-open, the moment, not the day), and every report pays for the join and needs the shop's `orders` table for the moment.
- **At load time:** the load looks the version up once and writes its key into the fact row, as `customer_version_key`. Every report then joins on one integer with `=`, like any other key of the star. Kimball's group says the same for late facts: the load searches the dimensions for the keys that were in effect when the event happened.

We store it. The fact row now carries **both** customer keys: `customer_key` (the person, the durable key) and `customer_version_key` (one address of the person). That is **type 7** from 'History: slowly changing dimensions': "as it was" through the version key, "as it is" through the durable key. For `d44ccec1...`:

| placed | price | customer_key | customer_version_key | state at the time | state today |
|---|---|---|---|---|---|
| 2017-05-30 09:39:34 | 32.80 | 11122 | 11218 | SP | CE |
| 2017-09-13 14:55:27 | 199.00 | 11122 | 24390 | SC | CE |
| 2017-11-10 13:55:00 | 59.00 | 11122 | 32680 | CE | CE |

The report Noor asked for, from the star alone: revenue per state through the version key against the same through `dim_customer`: **18 states differ**, SP has 2,069.38 more by today's address, PR 954.87 less, DF 800.70 less; **3,450.96 reais** sit in another state today; both totals are **13,591,643.70**. Through the version key, every item's state equals the state written on its own order, item by item (a check of the module).

### 5. Speed: which way, which index

The module needs the lookup for all 112,650 items at once; a nightly load needs it for one day; a support screen for one order. We timed the three ways of writing the condition (the range condition; LATERAL; and a third, the **range type**: `tsrange(valid_from, valid_to) @> t`, PostgreSQL's built-in range of timestamps, half-open `[)` by default, and `@>` means "contains") with three kinds of index on a copy of the history (medians of 3 to 7 runs, two runs of the script, practice step 4):

| Index on the history copy | Way | One order | One day (Black Friday 2017, 1,366 items) | All 112,650 items |
|---|---|---|---|---|
| none | range | 8 to 19 ms | 11 to 13 ms | 50 to 53 ms |
| none | LATERAL | 8.5 to 11 ms | **9.0 to 9.5 s** | not run |
| B-tree (customer_key, valid_from) | range | 0.6 ms | 11 to 12 ms | 47 ms |
| B-tree (customer_key, valid_from) | LATERAL | **0.4 ms** | **2.9 ms** | 357 to 358 ms |
| GiST (customer_key, tsrange) | range or @> | 0.4 to 0.6 ms | 11 to 15 ms | 46 to 66 ms |
| GiST (customer_key, tsrange) | LATERAL | 0.5 to 0.6 ms | 16.5 to 16.7 ms | 1.38 to 1.42 s |

What the numbers say:

- **For the whole table, no index helps.** PostgreSQL chooses a **hash join**: it reads the history once into a lookup table in memory, by person, and checks the two times only within each person. About 50 ms with or without an index. LATERAL, which looks every item up separately, takes 7 times longer even with the best index.
- **For a few rows, an index decides.** LATERAL without an index reads the whole history once **per item**: 1,366 items took 9 s, more than 3,000 times slower than with a B-tree (2.9 ms). With a B-tree on (person, valid_from), each item is one short walk: jump to the person, start at the moment, read backwards, stop after one row (`Index Scan Backward` in the plan).
- **B-tree or GiST?** A **GiST** index (an index type for shapes and ranges, which can answer "which ranges contain this moment") needs the extension **btree_gist** to hold the plain column `customer_key` next to the range; it was larger (4.3 MB against 3.1 MB for the B-tree, on a 12.1 MB table) and no faster here. Its real strength is a guard, an **exclusion constraint**: `EXCLUDE USING gist (customer_key WITH =, tsrange(valid_from, valid_to) WITH &&)` forbids two versions of one person that overlap (`&&`: "overlaps"). Added to our copy in 1.2 to 1.5 s, it refused a made-up overlapping version with `ExclusionViolation`. The PostgreSQL documentation shows the same pattern for room bookings.
- **Our real history already has the right B-tree.** Its rule `UNIQUE (customer_unique_id, valid_from)` from 'History: slowly changing dimensions' created a B-tree on (person, valid_from). The module looks versions up by `customer_unique_id`, so its LATERAL check uses that index (`Index Scan Backward using dim_customer_history_customer_unique_id_valid_from_key`), and no new index was needed.

### 6. The new module: `orbit.star.as_of`

[`src/orbit/star/as_of.py`](../../src/orbit/star/as_of.py) runs after the history, in one transaction:

1. It checks that the star has its keys and that the history is loaded at least up to the last day of the facts (an order of a later day would otherwise meet an address that may have changed since).
2. It adds the column `customer_version_key` to `fact_order_items` if it is missing, and the small table `star.customer_inferred_members` (placeholders, part 8).
3. It stages the **moments**: for every fact row, the person (from `dim_customer`) and the moment of purchase (from `orders`, by `order_id`).
4. It makes placeholders for persons with no version at all (0 in the real data).
5. It runs the range join; a row that finds nothing gets -1.
6. It **updates only rows whose key differs**: `WHERE f.customer_version_key IS DISTINCT FROM k.customer_version_key` (`IS DISTINCT FROM` treats NULL as a value, so the empty column of the first run counts as different). Then the column becomes `NOT NULL`.
7. It runs seven checks, and rolls everything back if one fails: every item has a version, none is on -1, no key is missing from the history, every version belongs to the item's own person, every version's address equals the address written on the order, LATERAL gives the same keys, and the money adds up to the shop's.

**Repeatable.** The first run updated **112,650 rows**; the second **0**, with the same **fingerprint** of all keys (`b58b5530...`, an md5 of every row's order, item and version key). Rebuilding everything from the build on (`build`, `keys`, `as_of`, three times) gave the same fingerprint each time, and so did `scd --rebuild` followed by `as_of` (0 rows updated): version keys come from the key map, so a rebuilt history hands out the same numbers. No foreign key ties the column to the history, on purpose: `scd --rebuild` empties the history with `TRUNCATE`, which PostgreSQL refuses on a table that another table's foreign key points to. The check "version keys missing from the history" does that work instead.

**The cost of the first fill.** An `UPDATE` in PostgreSQL writes a new copy of every row it changes and leaves the old one behind as a dead row ('Transactions and isolation'). On a copy of the fact table, the first fill grew the table from **12.6 MB to 25.5 MB**. Plain `VACUUM` would mark the dead space as free for later rows but keep the file that big; `VACUUM FULL` writes the table again, compactly (it locks the table while it works: 0.42 s for our 112,650 rows, median of 3 runs timed in psql). So the module runs `VACUUM (FULL, ANALYZE)` once, after the commit, only on the run that added the column: the fact table ends at **19.6 MB** (19.0 MB before; 4 bytes per row more). The whole first run takes 3.3 to 3.7 s; a second run 1.6 to 1.7 s. This is the smallest change that leaves every earlier module as it was: `build.py`, `keys.py` and `scd.py` are unchanged, and after a new build the fact table comes back without the column until `as_of` runs again.

### 7. A late-arriving fact: an order that comes a week late

A **late-arriving fact** is a fact that reaches the warehouse after it happened: a shop's till that was offline, a partner who sends yesterday's orders next week, a retried message. Kimball's group: "A fact row is late arriving if the most current dimensional context for new fact rows does not match the incoming row." In plain words: since the order happened, the customer has changed, so the usual shortcut "a new fact gets the customer's current version" is wrong.

The point-in-time lookup does not care when a row arrives; it asks only when it happened. Practice step 5 makes one up, labeled: an order of 59.90 reais by `d44ccec1...`, placed on **5 November 2017 at 16:20** (in Navegantes, SC), arriving on **12 November**, after the move to Aracati on 10 November. Three possible answers:

| Which version? | Key | City, state |
|---|---|---|
| the current one (today) | 32680 | aracati, CE |
| valid when the order **arrived** | 32680 | aracati, CE |
| valid when the order was **placed** | **24390** | **navegantes, SC** |

The load writes 24390, and the person's money per state becomes SP 32.80, SC 258.90, CE 59.00. Loaded again, the same key comes out and 0 rows are updated.

A harder case, which this page does not build: a late order that carries an address **nobody has seen** for that time. Then the history itself is wrong for that past moment: a version must be inserted in the middle, the versions around it shortened, and the facts placed in that stretch must get the new key ("restated", Kimball's group says). The history loader of 'History: slowly changing dimensions' skips rows older than a person's current version, so it would not do this; in our data the case does not occur (every order's address equals its version's, a check).

### 8. A late-arriving dimension: an order for a customer nobody knows yet

The opposite case: the fact arrives first, its dimension record later. A new customer orders at 10:00, the order reaches tonight's load, but the customer file is sent once a week. This is a **late-arriving dimension** (also called an **early-arriving fact**). Three choices:

1. **Wait:** keep the fact out until its customer arrives. The totals are too low meanwhile, and a lost record means a lost order.
2. **The unknown row (-1)** of 'Keys': the fact is counted, under "unknown". But when the record arrives, the fact's key must be rewritten, from -1 to the real number: the fact table must be updated, and every report built in between changes.
3. **A placeholder row**, also called an **inferred member**: the business key is known (the order says which person), only the description is missing. So make the person's rows now, with real keys and "not yet known" as the address, and fill the description in when the record arrives. Kimball's group: placeholder rows are created "with the unresolved natural keys as attributes", contain "generic unknown values for most of the descriptive columns", and are later "updated with type 1 overwrites".

We use 3. Practice step 6 plays it on made-up rows, step by step:

- **Tonight:** an order of 99.90 reais placed on 20 August 2018 at 10:00 by `made-up-person-133`, who is in no table. The module makes a placeholder: the key map gives the person durable key **96097** and the placeholder version key **96356**, named like every version, `made-up-person-133|2018-08-20 10:00:00`; `dim_customer` and the history get a row "not yet known", valid from the order's moment, open; `star.customer_inferred_members` records it. The fact row is loaded with 96097 and 96356. The report shows 99.90 under "not yet known": counted, and visibly waiting.
- **Two nights later, the record arrives** (zip 01310, Sao Paulo, SP). The placeholder is **overwritten in place**, in the history and in `dim_customer`, and marked as filled. Overwriting is right here: a placeholder never described anything real, so no history is lost. The fact row is not touched: same keys, and now it counts in SP.
- **Run again:** 0 placeholders filled, 0 fact rows updated.
- **Life goes on:** on 1 September the person orders from Rio de Janeiro. The ordinary nightly load of the history closes the filled version at that moment and opens a new one (version 2, RJ, key 96357). The old order stays in SP, the new one goes to RJ: the placeholder has become an ordinary version.

Two details make this work with the rest of the star. The placeholder's version starts at the moment of the first order, and its name in the key map is the name a normal version starting there would get, so nothing tells it apart once it is filled. And the placeholder is filled **before** the history's nightly load meets the same person: otherwise that load would see an address that differs from "not yet known", close the placeholder at the same moment it started, and stop on the rule `valid_from < valid_to`. In a real pipeline the fill runs first; in our star the real data never needs a placeholder, because the history is built from the same orders as the facts.

### Key terms

| Term | Meaning |
|---|---|
| **Point-in-time join** | A join that finds, for each fact row, the dimension version valid at the fact's moment: valid_from <= t AND t < valid_to |
| **As-of join** | Another name for a point-in-time join: the row "as of" a moment, the latest one at or before it |
| **Late-arriving fact** | A fact that reaches the warehouse after it happened; it must get the version valid at its own moment, not the current one |
| **Late-arriving dimension** | A fact whose dimension record has not reached the warehouse yet (an early-arriving fact) |
| **Placeholder row** | A dimension row made from the business key alone, with "not yet known" as its description, filled in when the record arrives; also called an inferred member |
| **Inferred member** | Kimball's name for a placeholder row |
| **Version key** | customer_version_key: the surrogate key of one version, stored on the fact row at load time |
| **Range type** | PostgreSQL's built-in range values, such as tsrange(a, b), half-open [a, b) by default |
| **GiST index** | An index type for ranges and shapes; with btree_gist it can hold plain columns next to a range |
| **Exclusion constraint** | A rule that forbids two rows whose values conflict, such as two overlapping versions of one person |
| **VACUUM FULL** | Rewrites a table compactly, without its dead rows; locks the table while it works |

### Common mistakes

- Joining facts to the current version (or to a type 1 dimension) for a question about the past: 3,450.96 reais in the wrong states, 18 states.
- `BETWEEN valid_from AND valid_to`: both ends included; 324 items of 259 orders counted twice here (31,438.58 reais).
- The day instead of the moment when two versions can start on one day: 13 items on another version here.
- Trusting `LATERAL ... LIMIT 1` alone: it hides an overlap and, after a gap, returns a version that has ended. Use the range condition, or check the history for gaps and overlaps.
- LATERAL without an index on (key, valid_from): it reads the whole history for every row; 9 s for one day's 1,366 items here, against 2.9 ms with the index.
- Adding an index and expecting the bulk join to speed up: for all rows PostgreSQL hash-joins, about 50 ms with or without it.
- Giving a late fact the current version, or the version of its arrival day: the order of 5 November would count in CE instead of SC.
- Pointing an early fact to -1 when the business key is known: when the customer arrives, every such fact must be rewritten. A placeholder keeps the fact's key.
- Filling a placeholder by opening a new version: then the facts stay on "not yet known". A placeholder is overwritten in place (type 1).
- Filling the version key with a plain `UPDATE` that always writes: a second run rewrites every row and doubles the table again. Write only where the key differs.
- A foreign key from the fact to a history that a rebuild empties with `TRUNCATE`: the rebuild then fails. Check orphans instead, or rebuild in an order that allows it.

### Read more

- Kimball Group, [*Late Arriving Facts*](https://www.kimballgroup.com/data-warehouse-business-intelligence-resources/kimball-techniques/dimensional-modeling-techniques/late-arriving-fact/) and [*Late Arriving Dimensions*](https://www.kimballgroup.com/data-warehouse-business-intelligence-resources/kimball-techniques/dimensional-modeling-techniques/late-arriving-dimension/): the two cases in a paragraph each, with the placeholder rows and their type 1 overwrite.
- Kimball Group, [*Type 7*](https://www.kimballgroup.com/data-warehouse-business-intelligence-resources/kimball-techniques/dimensional-modeling-techniques/type-7/): a fact table with both the version key and the durable key.
- PostgreSQL docs, [*Range Types*](https://www.postgresql.org/docs/current/rangetypes.html): `tsrange`, its default bounds `[)`, GiST indexes on ranges, and the exclusion constraint with btree_gist.
- PostgreSQL docs, [*LATERAL Subqueries*](https://www.postgresql.org/docs/current/queries-table-expressions.html#QUERIES-LATERAL) and [*VACUUM*](https://www.postgresql.org/docs/current/sql-vacuum.html) (what `FULL` does and what it locks).
- The book of this phase: Ralph Kimball and Margy Ross, *The Data Warehouse Toolkit* (third edition, Wiley, 2013): chapter 19 (ETL subsystems) covers the surrogate key pipeline and late-arriving data.

## Practice

Everything runs in one **terminal** (the text window where you type commands), in the project folder: `cd ~/orbit`. No graphics card is needed. The shop's database must be running: `docker compose -f infra/docker-compose.yml ps` should show `orbit-postgres` as `healthy`.

What stays after this practice: the column `customer_version_key` in `star.fact_order_items` and the empty table `star.customer_inferred_members`. Every other step only reads, or works in temporary tables or in a transaction that is rolled back. **To undo:**

```bash
docker exec -it orbit-postgres psql -U orbit -d orbit -c "ALTER TABLE star.fact_order_items DROP COLUMN customer_version_key; DROP TABLE star.customer_inferred_members;"
```

(A new run of `orbit.star.build` also removes the column, because it makes the fact table again.) The shop's own tables are never changed.

Words again, briefly: a **version** is one row of the customer history, one address of one person, valid from `valid_from` (included) to `valid_to` (excluded); the **point-in-time join** finds the version valid at an order's moment; `customer_version_key` is a version's key, `customer_key` the person's **durable key**; a **placeholder** is a version made for a customer whose record has not arrived.

### 1. Build everything, then give every item its version (2 min)

```bash
uv run python -m orbit.star.build
uv run python -m orbit.star.keys
uv run python -m orbit.star.scd
uv run python -m orbit.star.as_of
```

The first three are the build, the keys and the history of the earlier pages, unchanged (skip them if your star has its history already; `scd` says `every day is loaded already` when it has nothing to do). The fourth runs [`src/orbit/star/as_of.py`](../../src/orbit/star/as_of.py): open it while it runs; the text at the top lists its seven steps, and every SQL statement sits next to a comment. What our server printed:

```
The version of the customer at the moment of each order (one transaction):
  column customer_version_key added; 0 placeholders made; 112,650 fact rows updated; 0 on the unknown row
Checks:
  fact rows with a version key                         112,650  expected        112,650  ok
  fact rows on the unknown version (-1)                      0  expected              0  ok
  version keys missing from the history                      0  expected              0  ok
  versions of another person than the item's                 0  expected              0  ok
  items whose version has another address                    0  expected              0  ok
  keys different from the LATERAL lookup                     0  expected              0  ok
  revenue through the versions (cents)           1,359,164,370  expected  1,359,164,370  ok

Committed in 3.1 s. star.fact_order_items: 19.6 MB with its index.
  fingerprint of the version keys  b58b553069db44e9afdf264e630be9a5
Revenue per customer state: at the time of the order, and by today's address
  state     at the time          today  difference
  SP       5,202,955.05   5,205,024.43    2,069.38
  PR         683,083.76     682,128.89     -954.87
  DF         302,603.94     301,803.24     -800.70
  SC         520,553.34     520,096.44     -456.90
  MA         119,648.22     119,961.02      312.80
  ... 18 states differ; money in another state today: 3,450.96 reais; total 13,591,643.70 both ways
Done in 3.4 s.
```

Now run the last command once more: `column customer_version_key already there; 0 placeholders made; 0 fact rows updated`, the same checks, the same fingerprint `b58b5530...`. That is the repeatable load: the second run computes every key again and finds nothing to write.

### 2. The report, and five ways to write the join (2 min)

```bash
docker exec -i orbit-postgres psql -U orbit -d orbit < sql/133-the-right-version-at-the-right-time/by_state.sql
docker exec -i orbit-postgres psql -U orbit -d orbit < sql/133-the-right-version-at-the-right-time/compare.sql
```

(`docker exec -i orbit-postgres psql ...` runs psql, PostgreSQL's own tool for typing SQL, inside the container.) Both files only read, or write temporary tables. [`by_state.sql`](../../sql/133-the-right-version-at-the-right-time/by_state.sql), from the star alone:

- **Part 1:** the 18 states, from SP +2,069.38 to RS +80.00; `money_moved 3450.96`, both totals 13,591,643.70.
- **Part 2:** "today" through the history's current versions (durable key + `is_current`) against `dim_customer`: 0 items differ. Two roads to "as it is", one to "as it was".
- **Part 3:** the three orders of `d44ccec1...`: state at the time SP, SC, CE; today CE, CE, CE (the table of theory part 4).

[`compare.sql`](../../sql/133-the-right-version-at-the-right-time/compare.sql):

- **Parts 2 and 3:** the range join and LATERAL each find 112,650 rows, and **0** keys differ from the stored ones.
- **Part 4:** `BETWEEN`: 112,974 rows, 324 extra; 324 items of 259 orders found twice, 31,438.58 reais.
- **Part 5:** by day: 13 items of 12 orders on another version, 1,154.73 reais, 5 items in another state; person `2410195f...`: by moment Canoas then São Caetano do Sul, by day São Caetano twice.

### 3. A broken history: an overlap and a gap (1 min)

Look at part 6 of the output of `compare.sql`. It copies the three versions of `d44ccec1...` into a temporary table and breaks them twice:

- **Overlap** (version 1 ends on 1 October): `range join | 2 | 398.00 | SC, SP` against `LATERAL | 1 | 199.00 | SC`.
- **Gap** (version 2 starts on 20 September): `range join | 0 | (none: -1)` against `LATERAL | 1 | SP`.

The range join shows the damage (a doubled row, a missing row); LATERAL hides the overlap and gives an ended version after the gap.

### 4. Measure the ways and the indexes (2 min)

```bash
uv run python sql/133-the-right-version-at-the-right-time/measure.py
```

[`measure.py`](../../sql/133-the-right-version-at-the-right-time/measure.py) works on temporary copies inside one transaction that is rolled back (also the extension btree_gist, if your database did not have it), so nothing changes. It takes about 45 s and prints one line per combination: index, way, size, median time, rows and the kind of join PostgreSQL chose (`hash join`, `nested loop + index`, `nested loop + full read of hist`). Ours, over two runs: the table of theory part 5; the sizes (history copy 12.1 MB, B-tree 3.1 MB, GiST 4.3 MB); `Exclusion constraint added in 1.24 s` and `an overlapping version is refused: ExclusionViolation`; the first fill on a copy of the fact table, `112,650 rows, median 1.34 s` (1.56 s in the other run), `12.6 MB before, 25.5 MB right after the UPDATE`; and the module's job again on the real table, `0 rows updated, median 0.61 s`. Your times will differ; the order of the ways should not.

### 5. A late order (1 min)

```bash
uv run python sql/133-the-right-version-at-the-right-time/late_fact.py
```

[`late_fact.py`](../../sql/133-the-right-version-at-the-right-time/late_fact.py) works in one transaction that is rolled back. The made-up order `made-up-late-order-133` of `d44ccec1...`, placed on 5 November, arriving on 12 November:

```
  the current version (today):             (32680, 'aracati', 'CE')
  the version valid when it ARRIVED:       (32680, 'aracati', 'CE')
  the version valid when it was PLACED:    (24390, 'navegantes', 'SC')

Loaded into fact_order_items with customer_version_key = 24390.
...
Revenue of the person per state at the time: [('CE', Decimal('59.00')), ('SC', Decimal('258.90')), ('SP', Decimal('32.80'))]
Loaded again: {'placeholders': 0, 'updated': 0, 'unknown': 0}
```

It uses the module's own lookup (`as_of.lookup_sql`) on a staging table with the late row, as a nightly load would.

### 6. A customer who arrives after their order (1 min)

```bash
uv run python sql/133-the-right-version-at-the-right-time/late_dimension.py
```

[`late_dimension.py`](../../sql/133-the-right-version-at-the-right-time/late_dimension.py), also rolled back, prints the person's rows after each step (history | fact | placeholder):

```
Step 2. 1 placeholder made; the fact row is loaded with its keys:
  history: 96356 | 96097 | 1 | not yet known | not yet known | not yet known | 2018-08-20 10:00:00 | 9999-12-31 00:00:00 | True
  fact:    made-up-early-order-133 | 96097 | 96356 | 99.90 | not yet known
Step 3. The record arrives: 1 placeholder filled in place.
  history: 96356 | 96097 | 1 | 01310 | sao paulo | SP | 2018-08-20 10:00:00 | 9999-12-31 00:00:00 | True
  fact:    made-up-early-order-133 | 96097 | 96356 | 99.90 | SP
Step 4. Run again:
  fill again: 0 filled
  lookup and write again: {'placeholders': 0, 'updated': 0, 'unknown': 0}
Step 5. The history's nightly load of 2018-09-01: {'rows_in': 1, 'skipped': 0, 'closed': 1, 'opened': 1}
  history: 96356 | 96097 | 1 | 01310 | sao paulo | SP | 2018-08-20 10:00:00 | 2018-09-01 12:00:00 | False
  history: 96357 | 96097 | 2 | 22041 | rio de janeiro | RJ | 2018-09-01 12:00:00 | 9999-12-31 00:00:00 | True
```

The fact row keeps 96097 and 96356 from the first night to the last. (The keys you see may differ if your key map has more entries; the steps will not.)

### 7. The tests (1 min)

```bash
uv run pytest tests/test_star_as_of.py
```

[`tests/test_star_as_of.py`](../../tests/test_star_as_of.py): fourteen tests need no database. They play small histories through the Python twins in `as_of.py` (`matching_versions` for the range condition, `latest_version` for LATERAL, `placeholders_needed`): the moment of a change finds only the new version; a closed range finds two; before the first version nothing is found; LATERAL equals the range rule on a random history of 30 people without gaps; after a gap LATERAL returns an ended version; an overlap gives two rows; a late fact gets the version of its own moment; and they check the SQL text. The fifteenth needs the database (skipped when PostgreSQL cannot be reached): it builds the star, the keys and the history, fills the column, checks, runs again (0 rows, same fingerprint), measures the 3,450.96 reais, looks up a late order and makes and fills a placeholder, then rolls everything back. About 15 s on our server.

### What you built

- [`src/orbit/star/as_of.py`](../../src/orbit/star/as_of.py), `uv run python -m orbit.star.as_of` (after build, keys and the history): the column `fact_order_items.customer_version_key`, filled by a half-open point-in-time lookup at the moment of each order, written only where it differs (safe to run twice), NOT NULL, checked seven ways; placeholders for customers who arrive late, filled in place; the report "revenue per state at the time of the order and today"
- The queries and scripts: [`sql/133-the-right-version-at-the-right-time/`](../../sql/133-the-right-version-at-the-right-time/) (`by_state.sql`, `compare.sql`, `measure.py`, `late_fact.py`, `late_dimension.py`)
- Tests: [`tests/test_star_as_of.py`](../../tests/test_star_as_of.py)

**For the assistant:** `star.fact_order_items` now has two customer keys. For "where did the money come from" (as it was), join `customer_version_key` to `star.dim_customer_history.customer_version_key` and group by its `state`. For "our customers as they are today", join `customer_key` to `star.dim_customer`. A state "not yet known" means orders of customers whose record has not arrived.

## Quiz after

These questions are about what you built and saw. Write your answer on the **Your answer** line under each question. Answer all 10 first, and only then check them in [Answers: quiz after](#answers-quiz-after) at the end of this page.

Reminder: a **version** is one row of the customer history, valid from `valid_from` (included) to `valid_to` (excluded); a **point-in-time join** finds the version valid at a fact's moment; the **durable key** `customer_key` is one number per person in all their versions; a **placeholder** is a dimension row made for a customer whose record has not arrived; a **fingerprint** is an md5 of all the rows, so one changed value changes it.

**1.** After `orbit.star.as_of`, what does `fact_order_items` hold for the three orders of `d44ccec1...`?

- A. `customer_key` 32680 on all three, the current version
- B. Only `customer_version_key`; `customer_key` was removed
- C. `customer_key` 11122 (the person) on all three, and `customer_version_key` 11218, 24390 and 32680: the version valid at each order's moment
- D. The state of each order as text

**Your answer:**

**2.** What does the report "revenue per customer state" show at the time of the order against today's address?

- A. The totals differ by 3,450.96 reais
- B. No difference, because the moves cancel out
- C. Only SP and CE differ
- D. 18 states differ (SP +2,069.38 by today's address, PR −954.87, DF −800.70, ...), 3,450.96 reais sit in another state today, and both totals are 13,591,643.70

**Your answer:**

**3.** Why does the lookup use the order's moment (`order_purchase_timestamp`) and not the fact table's `purchase_date_key`?

- A. `purchase_date_key` is NULL for undelivered items
- B. Moments make the join faster
- C. Days would need a second calendar
- D. When a person had two addresses on one day, the day cannot tell them apart: by day, 13 items of 12 orders got another version and 5 items another state; person `2410195f...`'s Canoas order would count in São Caetano

**Your answer:**

**4.** What did `BETWEEN valid_from AND valid_to` do on the shop?

- A. It found 112,974 rows instead of 112,650: the 324 items of the 259 orders placed at the moment of a change met two versions and were counted twice, 31,438.58 reais too much
- B. It found the same rows as the half-open condition
- C. It found fewer rows, because it excludes both ends
- D. It failed with an error on the open end 9999-12-31

**Your answer:**

**5.** A nightly load must find the versions of one day's items (Black Friday 2017: 1,366 items). Which way was fastest, and what happened without an index?

- A. The range join with a GiST index, 0.4 ms
- B. LATERAL with a B-tree on (person, valid_from): 2.9 ms; LATERAL without an index read the whole history for every item and took 9.0 to 9.5 s
- C. All ways took the same time, because the history is small
- D. The range join without an index, because hash joins are always fastest

**Your answer:**

**6.** For all 112,650 items at once, what did an index on the history change?

- A. The B-tree made the range join ten times faster
- B. Almost nothing: PostgreSQL chose a hash join (about 50 ms) with or without an index; LATERAL, even with the B-tree, took 357 ms, and with GiST 1.4 s
- C. The GiST index made every way faster
- D. Without an index the query did not finish

**Your answer:**

**7.** A made-up order of `d44ccec1...` placed on 5 November 2017 arrives on 12 November, after the move to Aracati on 10 November. Which version does the load give it?

- A. 32680 (CE), the current version
- B. 32680 (CE), the version valid when the order arrived
- C. 24390 (Navegantes, SC), the version valid when the order was placed; the person's money becomes SP 32.80, SC 258.90, CE 59.00
- D. -1, because late orders are unknown

**Your answer:**

**8.** In `late_dimension.py`, what happens to the fact row of `made-up-person-133` when the customer's record arrives two nights later?

- A. It is moved from -1 to the customer's new key
- B. It is deleted and loaded again
- C. It gets a new version key, because a new version is opened for the real address
- D. Nothing: it keeps durable key 96097 and version key 96356; the placeholder version is overwritten in place with the real address (SP), so the same fact now counts in SP

**Your answer:**

**9.** You run `uv run python -m orbit.star.as_of` a second time. What happens, and why?

- A. 0 fact rows updated and the same fingerprint `b58b5530...`: every key is computed again, and the UPDATE writes only where `customer_version_key IS DISTINCT FROM` the new key
- B. 112,650 rows updated again, with the same values
- C. An error, because the column exists
- D. The column is dropped and added again

**Your answer:**

**10.** Why does the module run `VACUUM (FULL, ANALYZE)` after the first fill?

- A. Because the column cannot be NOT NULL without it
- B. To refresh the version keys
- C. The first UPDATE wrote a new copy of every row and left the old ones as dead rows (a copy of the fact table grew from 12.6 to 25.5 MB); FULL writes the table again compactly, and it ends at 19.6 MB
- D. Because plain VACUUM cannot run on a fact table

**Your answer:**

**Done?** Check yourself in [Answers: quiz after](#answers-quiz-after).

## Interview questions

After this iteration you can answer these. Pick two, say your answer out loud in under 2 minutes, then compare with the [model answers](#answers-interview-questions) at the end of this page.

A few words appear in almost every question:

- **Type 2 dimension:** a dimension that adds a new row (a version) for every change, each valid from one moment (included) to the next change (excluded).
- **Point-in-time join (as-of join):** a join that finds the version valid at a fact's moment.
- **Surrogate key, durable key:** our number for one version; one number per real thing across all its versions.
- **Late-arriving fact / dimension:** a fact that comes after it happened; a fact whose dimension record has not come yet.

### Data engineering

**1. How do you join a fact table to the correct version of a type 2 dimension?**

*Think of the half-open condition, the moment of the fact, storing the version key at load time, and what goes wrong with BETWEEN, days, or the current row.*

**2. How do you handle late-arriving facts?**

*Think of which version a late fact must get, why "current version" is wrong, and the case of a late fact that changes history.*

**3. A fact arrives for a customer who is not in the dimension yet. What do you do?**

*Think of waiting, the unknown row, and a placeholder; what happens to the fact when the record arrives.*

**4. Range condition or LATERAL ... LIMIT 1? Which index do you create?**

*Think of a clean and a broken history, bulk loads against small batches, B-tree on (key, valid_from), GiST and exclusion constraints.*

**5. Should the version key be stored on the fact, or looked up in every query?**

*Think of who writes the join, its cost, type 7, and rebuilds of the dimension.*

**6. How do you make the fact load repeatable, and prove it?**

*Think of writing only what differs, keys that do not change on a rebuild, fingerprints, and checks after the load.*

### From the question banks

The folder [questions/](../../questions/) holds three lists of interview questions, with an estimate of how often each one is asked: **AI** (AI engineering), **DE** (data engineering) and **ML** (machine learning engineering). The number is the question's number in its list. This iteration prepares you for the questions below. Ask them yourself. The last column says where on this page the answer is.

| Bank | Question | Where the answer is |
|---|---|---|
| DE 82 | Late-arriving facts and late-arriving dimensions | [Interview questions 2 and 3](#answers-interview-questions), [Theory, parts 7 and 8](#7-a-late-arriving-fact-an-order-that-comes-a-week-late) and [Practice, steps 5 and 6](#5-a-late-order-1-min) |
| DE 101 | A point-in-time join to a type 2 dimension | [Interview questions 1, 4 and 5](#answers-interview-questions), [Theory, parts 2 to 5](#2-two-ways-to-write-it) and [Practice, steps 1 to 4](#1-build-everything-then-give-every-item-its-version-2-min) |

## Finish

1. Add a row for this iteration to the [progress table](../README.md#progress), with your two quiz scores and the date, for example:

```
| 133 | [The right version at the right time](phase-12-data-modeling/133-the-right-version-at-the-right-time.md) | Build | 6/10 | 9/10 | 2027-04-17 |
```

2. Add what you measured to the [scoreboard](../../docs/scoreboard.md), with your own numbers from practice steps 1, 2 and 4 (put the next free number in the first column):

```
| N | 133 · The right version at the right time | Point-in-time join of 112,650 order items to 96,355 customer versions, stored as customer_version_key; 3 ways x 3 indexes x 3 sizes, medians of 3-7 runs, 2 runs of the script | all items: hash join ~50 ms with or without index, LATERAL + B-tree 357 ms; one day (1,366 items): LATERAL + B-tree 2.9 ms, without index 9.0-9.5 s; first fill 3.3-3.7 s, second run 0 rows, same fingerprint | type 1 vs at the time: 18 states, 3,450.96 reais; BETWEEN: 324 items counted twice; by day: 13 items on another version | `uv run python -m orbit.star.as_of`; `uv run python sql/133-the-right-version-at-the-right-time/measure.py` |
```

3. Update the counts in the README (how many iterations you have finished, how ready you are for each interview, how far the next milestone is):

```bash
uv run python scripts/build_roadmap.py
```

4. Save a snapshot of your work in git (the project's history) and upload it. `git status` first: nothing under `data/` and no `.env` may be in the list (they are in `.gitignore`):

```bash
git status
git add -A
git commit -m "Iteration 133: The right version at the right time"
git push
```

## Answers

Open each part only after you have answered its questions.

### Answers: quiz before

**1. B.** Taught in 'History: slowly changing dimensions': person `2410195f...` ordered to Canoas and twelve minutes later to São Caetano do Sul. With days, the Canoas version would start and end on 6 September, `valid_from = valid_to`, which the rule `valid_from < valid_to` refuses and a half-open range cannot hold. This page meets the same 14 cases from the other side: the fact table's day alone puts 13 items on the wrong version.
*Why not the others:* A: a timestamp takes more room than a date, not less. C: PostgreSQL compares dates fine. D: every order has both; the day is part of the moment.

**2. C.** Taught in 'History: slowly changing dimensions': the loader compares each person's first row of the batch with their current version and skips rows older than it, because they were loaded already. That keeps a second run harmless, and it is also why a late row that carries a never-seen address would not be put into the past: this page names that harder case.
*Why not the others:* A: inserting a version in the middle is exactly what the loader does not do. B: skipping is not an error. D: an older row never overwrites a newer version.

**3. A.** Taught in 'History: slowly changing dimensions': type 7 puts both keys on the fact row: the version key for "as it was", the durable key for "as it is". This page builds exactly that: `customer_version_key` next to `customer_key`.
*Why not the others:* B: no type keeps seven columns of values; type 3 keeps one previous value. C: types are about what happens to an old value, not about schedules. D: the current flag is a column of type 2, not a type of its own.

**4. C.** Taught in 'Keys': PostgreSQL never changes a row in place; an UPDATE writes a new version and leaves the old one as a dead row until VACUUM, so updating every row of `dim_customer` more than doubled it. This page meets the same cost: the first fill of the new column doubles the fact table (12.6 to 25.5 MB on a copy), so the module rewrites it once with `VACUUM FULL`.
*Why not the others:* A: ADD COLUMN works on full tables (this page does it). B: `UPDATE ... FROM` writes values from another table. D: foreign keys are never automatic.

**5. D.** Taught in 'Time, dates and missing days': the join-and-DISTINCT-ON way first makes every pair, so it grows with how many earlier events each payment has; LATERAL makes one short index search per payment. On that page both were fast (409 against 319 ms). This page measures the same trade-off on versions: for all items the bulk join wins, for one day LATERAL with an index wins.
*Why not the others:* A: they read differently, which is the point. B: the other way round. C: no query over many rows runs in constant time.

**6. A.** Taught in 'A star schema for the shop': the build drops and rebuilds only its own six tables with `DROP TABLE ... CASCADE` and prints that later modules must be run again. After a new build, the fact table comes back without `customer_version_key`, so the keys and then `orbit.star.as_of` must run again (the history survives the build).
*Why not the others:* B: the build rebuilds; it does not add. C: it never drops the schema, the key map or the history. D: it can run any number of times; it is idempotent.

**7. C.** Taught in 'Idempotency: safe to run twice': "a checksum is a proof": after 1 run and after 11 runs, the same checksums and the same fingerprint `7f1471c3...`. This page does the same with an md5 of every fact row's version key: `b58b5530...` after the first run, after the second, and after a full rebuild of the star.
*Why not the others:* A: reading code is a review, not a proof. B: finishing without an error says nothing about a second run. D: the log is supposed to grow with every run.

**8. A.** Taught in 'Keys': "Fix later: when the customer arrives, move the facts from -1 (or the placeholder) to the real row: a late-arriving dimension." With -1, that means rewriting the facts' keys. This page takes the placeholder road instead, where the fact's key never changes.
*Why not the others:* B: -1 is a temporary home, not an answer. C: the unknown row is shared by every unknown fact; overwriting it would give all of them one customer's address. D: deleting facts is what the unknown row exists to avoid.

**9. D.** Taught in 'History: slowly changing dimensions': `lead(x, 1, default)` is x of the row after, inside the person's sorted rows, or the default when there is none. So each version ends where the person's next version starts, and the last one gets the open end. That is what makes the versions follow each other without gaps, which this page's range join relies on.
*Why not the others:* A: that would be `first_value`. B: that is `lag`. C: only the last version gets the default.

**10. B.** Taught in 'Transactions and isolation': when no snapshot needs an old row version any more, VACUUM (run automatically by autovacuum) frees its space for reuse. It does not give the space back to the disk; `VACUUM FULL` rewrites the table to do that, and this page uses it once after the first fill.
*Why not the others:* A: COMMIT makes the new version visible; the old one may still be needed by other transactions. C: an UPDATE adds one more version. D: old versions are cleaned up; a very long transaction can only delay it.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress).

Now go back up and read the [theory](#theory).

### Answers: quiz after

**1. C.** The fact row carries both keys now: the durable key 11122 says "this person", the version key says "this person at this address". 11218 is SP, 24390 SC, 32680 CE. That is type 7.
*Why not the others:* A: 32680 is a version key, and only the last order's. B: `customer_key` stays; reports "as it is" use it. D: the fact table holds keys and measures, not descriptions.

**2. D.** By today's address, every old order of a person who moved counts in their new state; at the time of the order, in the state of its own address. 18 states differ, 3,450.96 reais in all. The money is all there both ways, 13,591,643.70, only in other states.
*Why not the others:* A: the totals agree. B: moves do not cancel; each person's old orders move with them. C: 18 states differ.

**3. D.** The fact table has the day; 14 times a person had two addresses on one day, and 12 of those first orders have items. By day, the earlier order lands on the later version. The moment comes from `orders.order_purchase_timestamp`, found by the `order_id` the fact row keeps.
*Why not the others:* A: `purchase_date_key` is never missing; the delivery date is the one with -2. B: speed was not the reason. C: one calendar serves every date role.

**4. A.** BETWEEN includes valid_to, so a moment equal to the end of one version and the start of the next finds both. Every one of the 259 changes happened at an order, so those orders' 324 items doubled.
*Why not the others:* B: that is the half-open condition's result. C: BETWEEN includes both ends, it does not exclude them. D: 9999-12-31 is an ordinary date; nothing fails, which is why the mistake goes unnoticed.

**5. B.** For a few rows, one index walk per item wins: jump to the person, start at the moment, read backwards, stop after one row. Without the index, LATERAL reads the whole history for each of the 1,366 items.
*Why not the others:* A: 0.4 ms was one order; for one day the range join used a hash join, about 11 ms. C: 2.9 ms against 9 s is not the same. D: the hash join took about 11 ms, slower than LATERAL with the index.

**6. B.** For all rows, reading the history once into a lookup table by person beats 112,650 separate index walks. An index helps when few rows are looked up.
*Why not the others:* A: 47 against 50 to 53 ms is no tenfold change. C: GiST made LATERAL slower (1.4 s). D: the range join finished in about 50 ms without any index.

**7. C.** A late fact must get the version that was valid when it happened, whatever the day it arrives. The lookup uses only the order's moment, so arrival does not matter.
*Why not the others:* A and B: both are CE, where the person moved five days after this order. D: the person is known; -1 is for facts with no version at all.

**8. D.** A placeholder has real keys from the first night; only its description waits. When the record arrives, the description is overwritten in place (type 1 on the placeholder), and every fact pointing to it shows the real address at once.
*Why not the others:* A: that is the -1 road, which this page avoids. B: nothing is deleted. C: a new version would leave the fact on "not yet known".

**9. A.** The module computes every key again and writes only differences, so a second run finds none. The fingerprint is the proof; it also stayed the same after rebuilding the star from scratch.
*Why not the others:* B: `IS DISTINCT FROM` skips rows whose key is already right. C: the column is added only if it is missing. D: the column is never dropped by the module.

**10. C.** PostgreSQL never changes a row in place; the first UPDATE doubled the table with dead copies. Plain VACUUM would free that space for later rows, but the file would stay big; FULL rewrites it once (19.0 to 19.6 MB: 4 bytes per row more). Later runs update nothing and need no VACUUM FULL.
*Why not the others:* A: NOT NULL needs only that no row is NULL. B: VACUUM never changes values. D: plain VACUUM works on any table; it does not shrink the file.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress).

### Answers: interview questions

#### 1. How do you join a fact table to the correct version of a type 2 dimension?

- **The rule:** for each fact, the version of the same business key (or durable key) with `valid_from <= t AND t < valid_to`, t the **moment** of the event. Half-open, so the moment of a change finds exactly one version. Read it: "started at or before t, and not ended yet".
- **Store the result:** look it up **once at load time** and write the version's surrogate key on the fact row (our `customer_version_key`); reports join on that key with `=`. Keep the durable key too (type 7) for "as it is" reports.
- **Never NULL:** LEFT JOIN, and -1 (unknown row) when nothing is found; count those after each load.
- **Traps:** BETWEEN (closed end) double-counts every fact at a boundary (324 items of 259 orders on our shop); dates instead of moments when two versions can start on one day (13 items wrong); joining to `is_current` gives today's state (3,450.96 reais in the wrong states, 18 states).
- **Checks:** every fact finds exactly one version, the version belongs to the fact's own key, totals reconcile with the source.

#### 2. How do you handle late-arriving facts?

- **Definition:** a fact that arrives after it happened (offline till, retried message, partner sending last week's data). The dimension may have changed since.
- **Rule:** look up the dimension version **effective at the event's moment**, never the current one and never the arrival day. Our made-up order of 5 November, arriving 12 November after the customer's move, got the Navegantes (SC) version, not Aracati (CE).
- **Mechanics:** keep the event time on the incoming row; the same point-in-time lookup serves on-time and late rows; partitioned fact tables need the load to write into the event's old partition (and aggregates of that period must be refreshed).
- **Harder case:** a late fact that reveals a dimension change nobody saw (a never-seen address for that time): insert a version into the past, shorten its neighbors, and restate the facts in that stretch. Our history loader skips rows older than the current version, so this would be a separate path.
- **Make it repeatable:** the lookup gives the same key on a rerun; write only what differs.

#### 3. A fact arrives for a customer who is not in the dimension yet. What do you do?

- **Options:** hold the fact back (totals too low, risk of losing it); point it to the **unknown row -1** (counted, but must be re-keyed when the customer arrives); or create a **placeholder** (inferred member).
- **Placeholder:** the business key is known, so register it in the key map now, insert a dimension row with "not yet known" attributes and real keys (durable and version), and load the fact with those keys. Record it in a small table of placeholders (when made, when filled).
- **When the record arrives:** overwrite the placeholder in place (type 1; it never described anything real), mark it filled. The fact's key does not change. On our made-up example: keys 96097/96356 from the first night; the fact moved from "not yet known" to SP without being touched.
- **Afterwards:** the filled placeholder is an ordinary version; the next real change closes it (our RJ order opened version 2).
- **Order matters:** fill placeholders before the normal dimension load meets the same key; monitor how many placeholders wait and for how long.

#### 4. Range condition or LATERAL ... LIMIT 1? Which index do you create?

- **Correctness:** on a clean history they agree (0 differences on 112,650 items). On a broken one, the range condition **shows** problems (an overlap doubles a row, a gap gives -1); LATERAL hides an overlap and returns an ended version after a gap. Prefer the range condition, or check for gaps and overlaps.
- **Speed depends on how many rows:** for all rows, a hash join with the range condition (~50 ms, no index needed); for a small batch, LATERAL with a B-tree on (key, valid_from) (2.9 ms for one day, against 9 s without an index); for one row, any indexed way is under a millisecond.
- **Indexes:** the B-tree on (key, valid_from) is the workhorse; a unique rule on the version's business key often provides it already. A GiST index on (key, tsrange(valid_from, valid_to)) (needs btree_gist) was larger and no faster, but enables an **exclusion constraint** that forbids overlapping versions at the door.
- **Measure** with EXPLAIN ANALYZE at your real sizes; the planner's choice changes with the number of rows.

#### 5. Should the version key be stored on the fact, or looked up in every query?

- **Stored (our choice):** the hard join is written once, tested once, and paid once at load; reports join on an integer; analysts cannot get the half-open rule or the moment wrong; the fact no longer needs the source's timestamps at query time.
- **Costs:** a column on a big table (4 bytes a row here), a first fill that rewrites the table, and the duty to keep keys stable: version keys from a key map, so a dimension rebuild gives the same numbers (our `scd --rebuild` then `as_of`: 0 rows changed). Late changes to history (a version inserted into the past) require restating facts.
- **Looked up:** fine for exploration or when history is rewritten often; a view can hide the join, but every query pays for it.
- **Keep both keys** (type 7): the durable key for "as it is", the version key for "as it was".

#### 6. How do you make the fact load repeatable, and prove it?

- **Compute, compare, write differences:** the lookup recomputes every key; the UPDATE writes only where `IS DISTINCT FROM` the stored value (first run 112,650 rows, second run 0). A plain update that always writes would rewrite (and bloat) the table every night.
- **Stable inputs:** version keys from a key map, so rebuilding the dimension or the whole star gives the same numbers; one transaction per load.
- **Prove it:** fingerprint (md5 of all keys in order) after run 1, run 2 and after a rebuild from scratch: ours stayed `b58b5530...`.
- **Check after every load:** no NULL keys, count of -1, no orphan keys, version belongs to the fact's own customer, version's attributes equal the source's, a second way of writing the lookup gives the same keys, totals reconcile to the cent.
- **Late data:** the same lookup handles late facts; placeholders handle late dimensions without changing fact keys.

---

<!-- nav:start -->
**Previous:** [132 · History: slowly changing dimensions](132-history-slowly-changing-dimensions.md) · **Next:** [134 · Kinds of fact table](134-kinds-of-fact-table.md) · [Phase 12: Tables built for questions](README.md) · [Roadmap](../../ROADMAP.md)

**Next milestone:** *The assistant asks your own model about a delivery.* (The agent asks a model, in 30 iterations)
<!-- nav:end -->
