# 041 · Duplicates and upserts

`DE` · `Build` · [Phase 04: Questions in SQL](README.md) · 30 minutes

**Goal:** make up an honest "order feed" from the shop's real orders, in which every order arrives several times (once for every change of its status) and some messages arrive twice or late. Keep only the newest version of every order and prove that it is right. Then load the newest orders into yesterday's table so that new orders are added, changed orders are updated and unchanged ones are left alone, measure that against deleting everything and loading it again, and list exactly what changed between the two versions of the table.

**You will learn:** the two kinds of duplicates (exact copies and several versions of one thing) and where they come from; why "the newest" needs a version number you can trust, and what goes wrong when you sort by arrival or by time; three ways to keep the newest row (`DISTINCT ON`, `ROW_NUMBER`, `NOT EXISTS`) and how to delete copies in place; how a unique constraint with `ON CONFLICT DO NOTHING` stops copies at the door; what an upsert is, with `INSERT ... ON CONFLICT` and with `MERGE` (including `RETURNING`, `merge_action()` and `WHEN NOT MATCHED BY SOURCE`), and how the two behave when two programs write at the same moment; what an upsert costs against a full reload, measured on 99,441 orders; how a row hash works and which three traps it has; and how to diff two versions of a table.

**Words you need first:**

- **SQL, query, table, row, column:** SQL is the language of databases; a query is a question written in it; a table holds rows (records) and columns (kinds of values). 'SELECT and the order of execution' teaches the basics.
- **Primary key, unique constraint:** a primary key is the column whose value names exactly one row, such as `order_id` in `orders`. A **unique constraint** is the same rule ("no two rows with the same value here") for other columns. PostgreSQL keeps both with a unique **index**, a sorted list of the values that points to the rows ('Meet the data: load the shop into Postgres', 'Keys and normal forms', 'Indexes and query plans').
- **Transaction, commit, rollback:** a group of changes that the database makes all together (**commit**) or throws away (**rollback**) ('Transactions and isolation').
- **NULL and IS DISTINCT FROM:** NULL is the database's mark for "no value here". `a <> b` gives "unknown" when one side is NULL, but `a IS DISTINCT FROM b` treats NULL as an ordinary value and gives true or false ('NULL: the value that is not there').
- **JOIN and FULL JOIN:** a join puts the rows of two tables side by side where a key matches; a FULL JOIN also keeps the rows of both sides that have no partner, with NULLs on the other side ('Joins and their traps').
- **CTE:** a named step of a query, `WITH name AS (...)` ('CTEs, subqueries and views').
- **psql:** PostgreSQL's own tool for typing SQL, which runs inside the database's container. We send whole files to it.

> **From Maya, head of data:** The order system now tells us about every change of an order by sending a message: created, approved, shipped, delivered. We store every message, so last night the dashboard counted four hundred thousand "orders" for a shop with a hundred thousand, and some orders showed a status that was already old. And every night we delete the whole orders table and load it again, which writes the same rows over and over. Please keep exactly one row per order, the newest one, load only what changed, and give me a list of what changed since yesterday.

## How to use this page

Everything for this iteration is on this one page. Work from top to bottom, and do not look at the answers before you have answered.

| Step | What you do | Time |
|---|---|---|
| [Quiz before](#quiz-before) | Answer 10 questions about earlier iterations, then check them | 5 min |
| [Theory](#theory) | Read the ideas behind this iteration | 5 min |
| [Practice](#practice) | Make the feed, keep the newest versions, stop copies at the door, upsert, diff, measure | 10 min |
| [Quiz after](#quiz-after) | Answer 10 questions about what you did, then check them | 5 min |
| [Interview questions](#interview-questions) | Answer two out loud, then compare with the model answers | 5 min |
| [Finish](#finish) | Write down your scores and what you measured, and save your work | 2 min |
| [Answers](#answers) | All the answers, at the end of the page | |

## Quiz before

All 10 questions come back to what earlier iterations taught: keys, NULL, set operations, row versions and retries inside the database, indexes, temporary tables, counting with a dictionary, and one question from further back about retrying a request that changes something. Each one is marked *review* with the iteration it comes from. Write your answer on the **Your answer** line under each question, or run `uv run python scripts/quiz.py 041` to answer by clicking. Answer all 10 first, and only then check them in [Answers: quiz before](#answers-quiz-before) at the end of this page.

A few words used below: a **table** holds rows (records) and columns (kinds of values); a **key** is the column whose value names exactly one row; **NULL** is the database's mark for "no value here".

**1.** *(review: 'Keys and normal forms')* A common design gives a table a **surrogate** primary key (a generated id with no meaning of its own) and also a `UNIQUE` constraint on the **natural** key (a value that exists in the business, such as a customer's e-mail address). Why the `UNIQUE` constraint?

- A. So that the database still refuses a second row with the same natural key: without it, the same customer could be stored twice under two different ids
- B. Because every table must have at least two keys
- C. To make the table smaller on disk
- D. So that the natural key may hold NULL in every row

**Your answer:**

**2.** *(review: 'NULL: the value that is not there')* A column has a `UNIQUE` constraint (no two rows may have the same value there), and nothing else. By default, how many rows with NULL in that column does PostgreSQL allow?

- A. None: a unique column may not hold NULL
- B. Exactly one, like any other value
- C. One per transaction
- D. As many as you like: two NULLs are not equal to each other, so they never break the rule, unless the constraint says `NULLS NOT DISTINCT`

**Your answer:**

**3.** *(review: 'NULL: the value that is not there')* A query compares an order's old and new delivery date with `WHERE old_date <> new_date`. For one order, `old_date` is NULL and `new_date` is 2018-08-05. Does `WHERE` keep that order?

- A. Yes: NULL is different from every date, so the comparison is true
- B. Yes, but only if the column has an index
- C. No: `NULL <> '2018-08-05'` gives "unknown", and `WHERE` keeps only the rows where the condition is true
- D. No: PostgreSQL stops the query with an error

**Your answer:**

**4.** *(review: 'Joins and their traps')* The **set operations** `UNION`, `INTERSECT` and `EXCEPT` stack the results of two queries and compare whole rows. How do they treat two NULLs in the same column?

- A. As different, exactly like `=` in a join condition
- B. As equal, unlike `=` in a join condition
- C. They refuse rows that contain NULL
- D. They replace every NULL with 0 first

**Your answer:**

**5.** *(review: 'Transactions and isolation')* What does an `UPDATE` do to a row in PostgreSQL? (A **snapshot** is the picture of committed data that a transaction reads.)

- A. It writes a new version of the row and marks the old one as replaced; the old version stays until no snapshot needs it, and VACUUM (the cleaning job) frees its space
- B. It overwrites the row in place, at the same spot in the file
- C. It deletes the row and asks the program to insert it again
- D. It changes the row only in memory until the next restart

**Your answer:**

**6.** *(review: 'Transactions and isolation')* Why should a transaction (a group of database changes made all together or not at all) that may have to be run again not send an e-mail to the customer from inside?

- A. Because e-mails cannot be sent while a row is locked
- B. Because the database forbids network calls inside a transaction
- C. Because e-mails make the transaction slower than its timeout
- D. Because a retry would run the whole transaction again and send the e-mail a second time; send it after the commit

**Your answer:**

**7.** *(review: 'Indexes and query plans')* How is a **composite index** on `(geolocation_state, geolocation_city)` sorted?

- A. By city only; the state is stored next to it
- B. By state, and the cities in random order
- C. By state, and inside each state by city, like a phone book sorted by last name and then by first name
- D. Two separate lists, one per column

**Your answer:**

**8.** *(review: 'CTEs, subqueries and views')* You keep an in-between result in a **temporary table** (a real table that only your connection sees, deleted when the connection ends). Why should you run `ANALYZE` on it yourself (the command that collects statistics about a table's values)?

- A. Because a temporary table cannot be read before ANALYZE
- B. Because ANALYZE makes the table visible to other connections
- C. Because ANALYZE builds an index on every column
- D. Because the automatic cleaner, which collects statistics for ordinary tables, never visits temporary tables, so without ANALYZE PostgreSQL plans queries on it blind

**Your answer:**

**9.** *(review: 'Drill: count things with Python')* What does this loop leave in the dictionary (Python's lookup table of keys and values)?

```python
latest = {}
for row in rows:  # rows in the order they arrived
    latest[row["order_id"]] = row
```

- A. Every row, grouped in lists by `order_id`
- B. The first row that arrived for each `order_id`
- C. One entry per `order_id`: the last row that arrived for it, because assigning to an existing key replaces its value
- D. Nothing: assigning to a key that exists raises an error

**Your answer:**

**10.** *(review: 'A client that survives errors')* A program asks a server to create an order. The request times out, but in fact the server had created it; the program sends the request again. What lets the server do the work only once?

- A. A longer timeout on the second attempt
- B. An idempotency key: a name for the operation, sent with every attempt; the server remembers the keys it has done and answers a repeat with the first result
- C. Exponential backoff between the two attempts
- D. Sending the second attempt to a different server

**Your answer:**

**Done?** Check yourself in [Answers: quiz before](#answers-quiz-before), then come back and read the theory.

## Theory

What a duplicate is, how to keep the right row, how to load new data into an old table, and how to see what changed. Every new word is explained the first time it appears.

### 1. Two kinds of duplicates, and where they come from

A **duplicate** is a row that should not be there because another row already stands for the same thing. There are two kinds, and they need different cures:

- An **exact duplicate** is a photocopy: every column that carries meaning is equal. Our feed (practice, step 1) holds 400,624 messages, but `SELECT DISTINCT` (keep each different row once) over all their columns except the arrival number leaves 392,856: **7,768 messages are exact copies**.
- A **key duplicate** is two rows about the same thing that say different things: two letters about the same order, written on different days. 99,295 of the 99,441 orders have more than one message, up to 7. Only the newest version is the truth today; the older ones are history.

Where duplicates come from in real systems:

- **Retries.** A sender that does not hear "got it" sends again. Most message systems promise **at-least-once delivery**: nothing is lost, but a message may arrive twice. That is the 7,768 copies.
- **Change feeds.** A system that reports every change sends a new version of a row each time it changes. That is the four versions of a delivered order.
- **Jobs that run twice.** A job crashed halfway and was started again, and the rows of the first half are now in the table twice (the subject of 'Idempotency: safe to run twice').
- **Joins.** A join that repeats rows (the fan-out of 'Joins and their traps') makes duplicates out of clean tables.

**Deduplication** means keeping one row per thing. Before writing any SQL, decide two things: **the key** (what makes two rows "the same thing": here `order_id`) and **which row wins** (here "the newest", which the next part shows is less simple than it sounds).

The shop's real data has no duplicates: every order is one clean row. So the practice makes the feed up, honestly, from the real timestamps of every order: version 1 is "created" at the purchase time, then one version per step that really happened (approved, handed to the carrier, delivered), each filling in one more date. The **last version is exactly the order's real row** in `orders`, which lets us check every answer against the truth. On top, about 1% of the orders get a delayed message (sent earlier, arrived later) and about 2% of all messages arrive twice. Each message carries three numbers: `feed_id` (given on arrival: 1, 2, 3, ...), `version` (given by the order system: 1, 2, 3 per order) and `sent_at` (when it was sent).

### 2. What "newest" means: an order you can trust

"Keep the newest version" needs a way to sort the versions. We tried three, and compared each result with the real `orders` table:

| "Newest" means | Orders that came out wrong (of 99,441) |
|---|---|
| the message that **arrived** last (highest `feed_id`) | **6,690** |
| the message **sent** last (`sent_at`, and for equal times the later arrival) | **4** |
| the highest **version** given by the order system (`version`, then `feed_id`) | **0** |

**Arrival order lies.** Messages travel on different paths. Order `00e1426d...` sent version 3 ("shipped") on 23 March and version 4 ("delivered") on 5 April, but version 3 arrived after version 4 (feed_id 392,408 against 261,815). Taking the last arrival puts the order back to "shipped": the old status Maya saw on the dashboard.

**Time ties.** Order `383aa8b2...` was handed to the carrier and delivered in the same second (an oddity of the real data), so versions 3 and 4 have the same `sent_at`, and a second copy of version 3 arrived last. Sorting by time, then by arrival, picks "shipped" again. Times also come from different machines whose clocks can differ.

**A version number is the best answer.** When the source numbers its versions (or gives a position in its log of changes), sort by that. When it does not, sort by time and then by something unique, and know that ties can still pick the wrong row. Whatever you sort by, **the last sort column must be unique**: if two rows tie on every sort column, the database may return either one, and the result can change from one run to the next.

### 3. Keep the newest row: three ways to write it

**`DISTINCT ON`** is PostgreSQL's own "keep the first row of every group":

```sql
SELECT DISTINCT ON (order_id) order_id, order_status, ...
FROM sync041.order_feed
ORDER BY order_id, version DESC, feed_id DESC;
```

Read it as: sort the messages by order, and inside each order from the highest version down (`DESC`, descending); then keep the first row of every `order_id`. The `ORDER BY` must start with the same columns as `DISTINCT ON`. Short and fast, but only PostgreSQL has it.

**`ROW_NUMBER`** works in every database. It is a **window function**: it looks at a group of rows without squashing them into one, and here it numbers the messages of each order 1, 2, 3, ... from the newest ('Window functions: ranking' teaches it fully). We keep number 1:

```sql
SELECT ... FROM (
    SELECT *, row_number() OVER (PARTITION BY order_id ORDER BY version DESC, feed_id DESC) AS rn
    FROM sync041.order_feed) AS numbered
WHERE rn = 1;
```

**`NOT EXISTS`** says it in words: "keep a message when no message of the same order is newer". This is an **anti-join**, a query that keeps the rows that have no partner ('NULL: the value that is not there'):

```sql
SELECT ... FROM sync041.order_feed AS f
WHERE NOT EXISTS (SELECT 1 FROM sync041.order_feed AS newer
                  WHERE newer.order_id = f.order_id
                    AND (newer.version, newer.feed_id) > (f.version, f.feed_id));
```

`(a, b) > (c, d)` compares two pairs like words in a dictionary: first by the first value, and by the second only when the first ones are equal. So (4, 261815) > (3, 392408), because 4 > 3.

All three gave the same 99,441 rows, and 0 differences from the real orders. A fourth way, "find the highest version with `GROUP BY` and join back to the feed", has a trap: an order whose newest version arrived twice comes back twice. On our feed it returned 101,424 rows for 99,441 orders, so it still needs a tie-breaker.

How fast, on the 400,624 messages (median of 5 runs, from `measure_upserts.py`; the median is the middle value of the sorted times, which one slow run cannot pull away):

| Way | Without an index | With an index on (order_id, version, feed_id) |
|---|---|---|
| `DISTINCT ON` | 905 ms | 311 ms |
| `ROW_NUMBER` | 924 ms | 328 ms |
| `NOT EXISTS` | 448 ms | 423 ms |
| `GROUP BY` max, join back, then `DISTINCT ON` | 541 ms | 466 ms |

Without an index, `DISTINCT ON` and `ROW_NUMBER` must sort all 400,624 rows; `NOT EXISTS` was turned by the planner (the part of PostgreSQL that chooses how to run a query) into a hash anti-join: it puts every message into a lookup table in memory, keyed by order, and checks each message against it, with no sort at all. With the index, the rows come out of the index already sorted by order, only the few versions inside each order still need sorting, and the first two became about three times faster. The lesson: write it the way you can read; then measure, because the plan decides.

**Deleting copies in place.** To clean the stored feed itself, delete every row for which an earlier copy exists:

```sql
DELETE FROM sync041.order_feed AS f
USING sync041.order_feed AS g          -- the same table under a second name
WHERE g.order_id = f.order_id AND g.version = f.version
  AND g.feed_id < f.feed_id;           -- an earlier copy exists: f goes
```

It deleted exactly 7,768 rows. A table with no unique column at all can use PostgreSQL's hidden column `ctid` (where a row version lies in the file, from 'Transactions and isolation') as the tie-breaker. When most of a big table is duplicates, it is faster to write the clean rows into a new table and swap.

**Stop copies at the door.** Cleaning up every night is a cure; a rule is prevention. A **unique constraint** on `(order_id, version)` makes the database refuse a second copy. Adding it while copies were there failed (`could not create unique index ... Key (order_id, version)=(fa970cce..., 1) is duplicated`); after the delete it worked. Then the receiving program stores messages with **`INSERT ... ON CONFLICT (order_id, version) DO NOTHING`**: "insert, and where a row with the same unique values is already there, skip it quietly". We sent the last 1,000 messages again: a plain `INSERT` was refused with `duplicate key value violates unique constraint`, the one with `ON CONFLICT DO NOTHING` answered `INSERT 0 0`, nothing inserted, no error.

### 4. Upsert with INSERT ... ON CONFLICT

An **upsert** ("update or insert") loads a batch of rows into a table: a row whose key is already there is updated, a row whose key is new is inserted. Think of the contacts on a phone: you type a name and a number; if the name exists, its number is replaced, otherwise a new contact is added. You met it once already, in 'Keep the vectors in a database', where re-indexing the handbook upserted only the chunks that changed; this part looks at it closely, on the shop's orders.

The small example of [`small_example.sql`](../../sql/041-duplicates-and-upserts/small_example.sql): the warehouse table `wh` holds A1 (created), A2 (shipped) and A3 (delivered); the batch holds A1 (now shipped), A2 (shipped, unchanged) and A4 (new).

```sql
INSERT INTO wh AS t SELECT * FROM batch
ON CONFLICT (order_id) DO UPDATE
    SET status = EXCLUDED.status, delivered = EXCLUDED.delivered
    WHERE (t.status, t.delivered) IS DISTINCT FROM (EXCLUDED.status, EXCLUDED.delivered)
RETURNING new.order_id, old.status AS old_status, new.status AS new_status;
```

```
 order_id | old_status | new_status
----------+------------+------------
 A1       | created    | shipped
 A4       | (null)     | created
```

Part by part:

- **`ON CONFLICT (order_id)`** names the **conflict target**: the columns of a primary key or unique constraint. A "conflict" is an insert that would break that rule. Without such a constraint, PostgreSQL refuses the command.
- **`EXCLUDED`** is the row that was proposed for insertion and refused: the new values. `t` is the row already in the table.
- **`DO UPDATE SET ...`** updates the existing row instead. The other choices: **`DO NOTHING`** (skip, as at the door above) and, new in PostgreSQL 19, **`DO SELECT`**, which changes nothing and returns the row that is already there ("get or create": in the example, inserting A1 and A9 returned A1 as it was, with `was_inserted` false, and A9 as new).
- **`WHERE ... IS DISTINCT FROM ...`** skips the rows whose values did not change, A2 here. `IS DISTINCT FROM` and not `<>`, because an order whose delivery date goes from NULL to a date must count as changed, and `NULL <> date` gives "unknown". The two brackets compare whole rows at once.
- **`RETURNING old.x, new.x`** (PostgreSQL 18 and newer) sends back the value before and after the change of every row it inserted or updated. For an inserted row there was no old row, so `old.order_id IS NULL` tells inserts from updates. A2 does not appear: it was not touched. A3 stays in the table: an `INSERT` never deletes.

**One command may change a row only once.** A batch with the same order twice stops it: `ON CONFLICT DO UPDATE command cannot affect row a second time`. That is what happened when we upserted the raw feed directly. Deduplicate the batch first (part 3), then upsert.

**Safe with many writers.** The documentation promises that at READ COMMITTED, PostgreSQL's default isolation level (the setting for how strongly transactions running at the same time are kept apart, from 'Transactions and isolation'), each proposed row is either inserted or updated, "even under high concurrency". In our scene, connection A inserted a new order and kept its transaction open for one second; connection B upserted the same order, **waited 1.00 s** for A, and then **updated** A's row.

### 5. MERGE: insert, update and delete in one command

**`MERGE`** is the SQL standard's command for the same job, with more choices. It joins a **source** (the batch) to a **target** (the table) and sorts every pair into one of three cases:

```sql
MERGE INTO wh AS t
USING batch AS s ON t.order_id = s.order_id
WHEN MATCHED AND (t.status, t.delivered) IS DISTINCT FROM (s.status, s.delivered) THEN
    UPDATE SET status = s.status, delivered = s.delivered
WHEN NOT MATCHED BY TARGET THEN
    INSERT VALUES (s.order_id, s.status, s.delivered)
WHEN NOT MATCHED BY SOURCE THEN
    DELETE
RETURNING merge_action() AS action, t.order_id, old.status AS old_status, new.status AS new_status;
```

```
 action | order_id | old_status | new_status
--------+----------+------------+------------
 UPDATE | A1       | created    | shipped
 INSERT | A4       | (null)     | created
 DELETE | A3       | delivered  | (null)
```

- **`WHEN MATCHED`**: the key is in both. Here: update, if something changed. (Other actions: `DELETE`, `DO NOTHING`.)
- **`WHEN NOT MATCHED [BY TARGET]`**: the key is only in the source, a new row: insert it.
- **`WHEN NOT MATCHED BY SOURCE`**: the key is only in the target, a row the batch does not have. Here: delete it, so the table becomes an exact copy of the batch. This case is a PostgreSQL addition to the standard (since version 17).
- Each row gets **at most one action**: the first `WHEN` of its case whose condition holds. A2 matched no `WHEN` (unchanged), so nothing happened to it.
- **`RETURNING`** with **`merge_action()`** says which action each row got; `old` and `new` work as in part 4.

Three things to know:

- **`NOT MATCHED BY SOURCE` only with a complete batch.** If the batch holds only today's orders, every older order is "not in the source" and gets deleted. With a partial batch, add a condition (`WHEN NOT MATCHED BY SOURCE AND t.order_purchase_timestamp >= '2018-08-01' THEN DELETE`) or leave the case out.
- **One source row per target row.** Two batch rows for one order stop MERGE too: `MERGE command cannot affect row a second time`.
- **MERGE does not promise insert-or-update under concurrency.** It needs no unique constraint, and it decides "matched or not" from what it sees when it starts. In the same scene as part 4, with MERGE, B waited 1.00 s and then failed with **SQLSTATE 23505** (a five-character error code) `duplicate key value violates unique constraint`: it had decided "not matched", tried to insert, and found A's new row. The documentation says so: MERGE "does not attempt to avoid such errors". So: `INSERT ... ON CONFLICT` when many programs write single rows at the same time; `MERGE` for a batch job that is the only writer, or when you need deletes and conditions.

Other databases: SQL Server, Oracle, and the cloud data warehouses Snowflake and BigQuery have `MERGE`; MySQL has `INSERT ... ON DUPLICATE KEY UPDATE`; SQLite has `ON CONFLICT` like PostgreSQL.

### 6. Upsert or delete and reload? What we measured

Maya's nightly job deletes the table and loads it again. We measured five ways to load today's 99,441 orders into the table as it was on 1 August 2018 (92,909 orders), where 6,532 orders are new and 2,031 changed: **8.6% of the batch need a write**. Each way ran in one transaction, from a fresh copy of the table, 5 times; the time is the median. "WAL" is the write-ahead log, the file where PostgreSQL notes every change before making it ('Transactions and isolation'); backups and copies of the database are fed from it, so it is a fair measure of the work.

| Way | Seconds | Rows written | WAL | Table size after |
|---|---|---|---|---|
| `DELETE` everything, `INSERT` the batch | 0.72 | 192,350 | 35.3 MB | 40.0 MB |
| `TRUNCATE`, `INSERT` the batch | 0.31 | 99,441 | 27.6 MB | 20.7 MB |
| upsert every row (no `WHERE`) | 1.25 | 99,441 | 42.4 MB | 40.0 MB |
| upsert changed rows (`ON CONFLICT ... WHERE IS DISTINCT FROM`) | 0.47 | 8,563 | 8.3 MB | 21.8 MB |
| `MERGE` changed rows | **0.15** | **8,563** | **3.0 MB** | 21.8 MB |

What the numbers say:

- **An update writes a whole new row version**, even when the new values equal the old ones (row versions, from 'Transactions and isolation'). Upserting every row wrote 99,441 new versions, the most WAL of all, and the old versions doubled the table to 40 MB until VACUUM (PostgreSQL's cleaning job) frees their space. `DELETE` plus `INSERT` is no better: 92,909 deletions plus 99,441 insertions.
- **`TRUNCATE`** (empty a table at once) is fast and leaves a compact table, because it swaps in a new empty file instead of deleting rows. The price, from the documentation: it takes an `ACCESS EXCLUSIVE` lock, so every reader of the table waits until the load commits, and it is "not MVCC-safe" (MVCC is PostgreSQL's way of keeping row versions so that each transaction sees one consistent picture): a transaction that started earlier sees the table empty. Fine for a table nobody reads during the load; bad for a dashboard.
- **Writing only what changed** wins: 8,563 rows instead of 99,441 or more. MERGE was three times faster than the upsert with `ON CONFLICT`, with a third of its WAL. Why: MERGE joins the two tables in one go (a **hash join**: it builds a lookup table of one table in memory and looks up every row of the other in it), while `INSERT ... ON CONFLICT` tries every one of the 99,441 rows against the unique index, and **locks every existing row it finds, even one that its `WHERE` then skips** (the documentation says so). Each lock is a note in the WAL: with nothing to change at all, the `ON CONFLICT` upsert still wrote 5.4 MB of WAL, MERGE 0.0 MB.

The same comparison on other days (the command prints all of them):

| "Yesterday" was | Share of the batch to write | Delete + reload | Truncate + reload | Upsert changed | MERGE changed |
|---|---|---|---|---|---|
| 2018-06-01 | 21.6% | 0.61 s | 0.34 s | 0.53 s | 0.21 s |
| 2018-08-01 | 8.6% | 0.72 s | 0.31 s | 0.47 s | 0.15 s |
| 2018-08-20 | 3.7% | 0.80 s | 0.33 s | 0.44 s | 0.12 s |
| 2018-10-18 (nothing changed) | 0% | 0.80 s | 0.33 s | 0.43 s | 0.10 s |

A reload costs the same whatever changed; an upsert costs more the more rows change. So a reload can win when most rows change, when the table is small, or when nobody reads it during the load. The usual safe form of a reload is to load a new table and swap it in, which 'Idempotency: safe to run twice' builds.

### 7. The row hash: one fingerprint per row

Comparing two versions of a row column by column needs both versions in the same place. A **row hash** gives every row a short fingerprint instead. A **hash function** turns any text into a fixed-length code that looks random but is always the same for the same text (the dictionary of 'Drill: count things with Python' uses one to find its slots). **md5** is a hash function that gives 32 hexadecimal characters (the digits 0 to 9 and the letters a to f). Equal rows give equal hashes; a change in any value changes the hash.

Our `row_hash_sql()` writes, for the columns `status` and `delivered`:

```sql
md5(concat_ws(chr(31), coalesce(status::text, '\N'), coalesce(delivered::text, '\N')))
```

Read it from the inside out: `::text` writes each value as text; `coalesce(x, '\N')` puts the mark `\N` where the value is NULL; `concat_ws(chr(31), ...)` glues the texts together with the separator `chr(31)` between them; `md5(...)` turns the result into 32 characters. Each piece prevents one trap:

1. **The separator.** Without one, the rows ("ab", "c") and ("a", "bc") both become "abc" and get the same hash. With a visible separator such as `|`, ("a|", "b") and ("a", "|b") both become "a||b". `chr(31)` is a control character called the unit separator, which ordinary text never contains.
2. **The NULL mark.** Without it, NULL and the empty text '' look the same, and a value that went from empty to missing would not count as a change.
3. **Order and format.** The columns must always be hashed in the same order, and each value must be written as text the same way everywhere. Our Python twin, `row_hash()` in [`src/orbit/data/table_sync.py`](../../src/orbit/data/table_sync.py), writes dates, numbers and texts exactly as PostgreSQL does, and refuses floating-point numbers and times with a time zone, whose text depends on settings. On all 99,441 orders, the hash computed in Python equalled the hash computed in the database: 99,441 of 99,441.

**Can two different rows get the same hash?** Yes, in principle: a **collision**. For a hash of *b* bits and *n* rows, the chance that any two of the rows collide is about

  p ≈ n² / 2^(b+1)

Read it as: "p is about n squared divided by two to the power of b plus one". md5 has b = 128 bits. With our n = 99,441 orders: n² is about 9.9 × 10⁹, and 2^129 is about 6.8 × 10³⁸, so p is about 1.5 × 10⁻²⁹, far less than the chance of a disk error. (md5 is no longer safe against an attacker who builds collisions on purpose; for spotting changes in our own data that does not matter. Where it does, use SHA-256, a newer hash function with 256 bits.)

**When a hash pays.** Computing two hashes per row to compare two tables in the same database was slower than comparing the columns directly (414 ms against 109 ms, part 8). A hash pays when it is **stored**: keep a `row_hash` column next to each row, and a later load compares one 32-character column instead of all of them, or compares with a copy in another system or in files, where a join on all columns is impossible.

### 8. Diff two versions of a table

A **table diff** lists, for two versions of a table, which keys were **added**, which **removed** and which **changed**, and in which columns. Uses: checking that a new version of a pipeline gives the same output as the old one, checking a move to a new database, and Maya's "what changed since yesterday".

The tool is the FULL JOIN on the key, which keeps the rows of both sides:

```sql
SELECT coalesce(n.order_id, o.order_id) AS order_id,
       CASE WHEN o.order_id IS NULL THEN 'added'      -- no old row
            WHEN n.order_id IS NULL THEN 'removed'    -- no new row
            ELSE 'changed' END AS change
FROM sync041.orders_0801 AS o
FULL JOIN sync041.orders AS n ON n.order_id = o.order_id
WHERE o.order_id IS NULL OR n.order_id IS NULL
   OR (o.order_status, o.order_approved_at, ...) IS DISTINCT FROM (n.order_status, n.order_approved_at, ...);
```

For each changed column, `CASE WHEN o.x IS DISTINCT FROM n.x THEN 'x' END` gives its name or NULL, and `concat_ws(', ', ...)` glues the names together and skips the NULLs. Between 1 August and today: **6,532 added, 2,031 changed, 0 removed**; of the changed ones, 1,337 got a new status and a delivery date, 532 also the carrier date, 153 every date. 

The other way is **`EXCEPT` both ways**: the rows of the new table that are not in the old one, and the other way round. It is short, compares whole rows, and treats two NULLs as equal, but a changed order appears twice (its old row and its new row), so it returned 10,594 rows for 8,563 differences, and it cannot say which columns changed. It is the right tool for the question "are these two tables equal?": we used it to prove that the loaded table equals the shop's `orders`, 0 rows each way.

How fast (median of 5 runs, 92,909 against 99,441 orders): FULL JOIN comparing columns **109 ms**, FULL JOIN comparing two hashes computed on the fly **414 ms**, `EXCEPT` both ways **235 ms**.

### Key terms

| Term | Meaning |
|---|---|
| **Duplicate** | A row that should not be there because another row already stands for the same thing |
| **Exact duplicate** | A row equal to another one in every column that carries meaning: a photocopy |
| **Key duplicate** | Two rows with the same key that say different things, such as two versions of one order |
| **Deduplication** | Keeping one row per key, after deciding what the key is and which row wins |
| **At-least-once delivery** | A promise of a message system that nothing is lost, at the price that a message may arrive twice |
| **Tie-breaker** | A last, unique sort column that decides between rows equal on every other sort column |
| **DISTINCT ON** | PostgreSQL's "keep the first row of every group", with the order given by ORDER BY |
| **Upsert** | Loading rows so that existing keys are updated and new keys are inserted |
| **INSERT ON CONFLICT** | PostgreSQL's upsert: insert, and when a unique key is already there, do nothing, update or return the existing row |
| **Conflict target** | The columns of the primary key or unique constraint named in ON CONFLICT (...) |
| **EXCLUDED** | Inside ON CONFLICT: the row proposed for insertion, with the new values |
| **MERGE** | The standard command that joins a source to a target and inserts, updates or deletes each row by its case |
| **WHEN NOT MATCHED BY SOURCE** | The MERGE case for target rows the source lacks, used to delete or mark them |
| **merge_action()** | Inside MERGE's RETURNING: 'INSERT', 'UPDATE' or 'DELETE' for each row |
| **RETURNING old / new** | Sending back the values before and after the change of every changed row (PostgreSQL 18+) |
| **Cardinality violation** | The error when one command would change the same row twice, because the batch holds its key twice |
| **TRUNCATE** | Emptying a table at once by swapping in a new empty file; locks out every reader until the commit |
| **Row hash** | A short fingerprint of a whole row: a hash of its values glued with a separator, NULLs marked |
| **Hash collision** | Two different inputs that get the same hash; for b bits and n rows its chance is about n² / 2^(b+1) |
| **Table diff** | The list of keys added, removed and changed between two versions of a table, with the changed columns |

### Common mistakes

- Deduplicating with `SELECT DISTINCT` when the rows are versions: it removes only exact copies, and every version of an order stays.
- Keeping "the last row that arrived": arrival order is not the order of events.
- Sorting by a time without a unique tie-breaker: two rows in the same second, and the answer changes from run to run.
- Joining back on `max(version)` and forgetting that copies of the newest version come back twice.
- Upserting a batch that still holds the same key twice: "cannot affect row a second time".
- Comparing old and new values with `<>`: a change from NULL to a value is missed. Use `IS DISTINCT FROM`.
- Updating every row of the batch "to be safe": every row gets a new version, the table doubles, the log fills.
- `WHEN NOT MATCHED BY SOURCE THEN DELETE` with a batch of only today's rows: everything older is deleted.
- Using MERGE where many programs insert the same keys at the same moment: some get a unique violation. Use `ON CONFLICT`, or retry.
- A row hash without a separator, without a NULL mark, or with columns in a different order in two places.
- Using `TRUNCATE` to reload a table that people read during the load: they wait, or see it empty.
- Cleaning duplicates every night instead of adding the unique constraint that refuses them.

### Read more

- PostgreSQL docs, [*INSERT*](https://www.postgresql.org/docs/19/sql-insert.html): `ON CONFLICT` with `DO NOTHING`, `DO UPDATE` and the new `DO SELECT`, and `RETURNING` with `old` and `new`.
- PostgreSQL docs, [*MERGE*](https://www.postgresql.org/docs/19/sql-merge.html): every `WHEN` case, `RETURNING` and the notes on one source row per target row; and [*Merge Support Functions*](https://www.postgresql.org/docs/19/functions-merge-support.html) for `merge_action()`.
- PostgreSQL docs, [*Transaction Isolation*](https://www.postgresql.org/docs/19/transaction-iso.html): how `ON CONFLICT` and `MERGE` behave when another transaction writes the same row.
- PostgreSQL docs, [*TRUNCATE*](https://www.postgresql.org/docs/19/sql-truncate.html): the lock it takes, and why it is not MVCC-safe.
- PostgreSQL docs, [*Returning Data from Modified Rows*](https://www.postgresql.org/docs/19/dml-returning.html): `RETURNING` for every command.

## Practice

Everything runs in one **terminal** (the text window where you type commands), in the project folder: `cd ~/orbit`. The database container must be running (`docker compose -f infra/docker-compose.yml ps` says `healthy`) and the shop loaded, as in 'Meet the data: load the shop into Postgres'. No graphics card is needed.

The files of this iteration are in [`sql/041-duplicates-and-upserts/`](../../sql/041-duplicates-and-upserts/). Each SQL file starts with a comment that says what it does and explains its words; open each one before you run it. The lines `-- question:` mark the queries that go into the phase's library of questions and their SQL. Everything is written into a **schema** of its own, `sync041` (a schema is a folder of tables inside a database). To remove all of it at any time:

```bash
docker exec orbit-postgres psql -U orbit -d orbit -c "DROP SCHEMA IF EXISTS sync041 CASCADE;"
```

### 1. Make the feed (1 min)

```bash
docker exec -i orbit-postgres psql -U orbit -d orbit < sql/041-duplicates-and-upserts/make_feed.sql
```

(`docker exec -i` sends the file to `psql`, PostgreSQL's tool for typing SQL, inside the container `orbit-postgres`, as the user `orbit`, in the database `orbit`.) [`make_feed.sql`](../../sql/041-duplicates-and-upserts/make_feed.sql) reads the real orders and writes `sync041.order_feed`: one message per version of every order, in three waves of arrival (on time; delayed; second copies). It takes about 6 seconds and ends with:

```
 messages | orders | different_versions | second_copies | messages_per_order
----------+--------+--------------------+---------------+--------------------
   400624 |  99441 |             392856 |          7768 |               4.03
```

The "random" choice of delayed and repeated messages comes from the md5 hash of the order's id (a function that turns a text into a fixed 32-character code that looks random), so it is the same on every run.

### 2. Look at the duplicates (1 min)

```bash
docker exec -i orbit-postgres psql -U orbit -d orbit < sql/041-duplicates-and-upserts/practice_1_look.sql
```

[`practice_1_look.sql`](../../sql/041-duplicates-and-upserts/practice_1_look.sql) shows the messages of one order in the order they arrived:

```
 feed_id | version |       sent_at       | order_status |  approved  | to_carrier | delivered
---------+---------+---------------------+--------------+------------+------------+------------
  249308 |       1 | 2018-03-22 18:48:36 | created      |            |            |
  249334 |       2 | 2018-03-22 19:08:14 | approved     | 2018-03-22 |            |
  261815 |       4 | 2018-04-05 14:06:32 | delivered    | 2018-03-22 | 2018-03-23 | 2018-04-05
  392408 |       3 | 2018-03-23 22:10:44 | shipped      | 2018-03-22 | 2018-03-23 |
  398011 |       4 | 2018-04-05 14:06:32 | delivered    | 2018-03-22 | 2018-03-23 | 2018-04-05
```

Version 3 arrived after version 4 (delayed), and version 4 arrived twice (an exact copy). Then it counts: 400,624 messages, 392,856 different ones, and 99,295 orders with more than one message, at most 7.

### 3. Keep the newest version (2 min)

```bash
docker exec -i orbit-postgres psql -U orbit -d orbit < sql/041-duplicates-and-upserts/practice_2_keep_latest.sql
```

[`practice_2_keep_latest.sql`](../../sql/041-duplicates-and-upserts/practice_2_keep_latest.sql) does three things:

```
              newest_means               | wrong_orders
-----------------------------------------+--------------
 last arrived (feed_id)                  |         6690
 last sent (sent_at, then feed_id)       |            4
 highest version (version, then feed_id) |            0
```

Then it shows order `383aa8b2...`, whose versions 3 and 4 were sent in the same second; writes the right answer with `DISTINCT ON`, `ROW_NUMBER` and `NOT EXISTS` (99,441 rows each, 0 rows that differ); and saves it as `sync041.orders_latest`, with `order_id` as primary key, which equals the shop's `orders` both ways (`not_in_orders 0, missing 0`). This table is today's batch for step 5.

### 4. Stop copies at the door (1 min)

```bash
docker exec -i orbit-postgres psql -U orbit -d orbit < sql/041-duplicates-and-upserts/practice_3_at_the_door.sql
```

[`practice_3_at_the_door.sql`](../../sql/041-duplicates-and-upserts/practice_3_at_the_door.sql) changes the feed; run `make_feed.sql` again to get it back. Two commands fail on purpose, and `psql` goes on after each:

```
=== 1. Add the rule while copies are there (fails on purpose) ===
ERROR:  could not create unique index "one_message_per_version"
DETAIL:  Key (order_id, version)=(fa970cce95e940c0f5adae718f25364c, 1) is duplicated.
=== 2. Delete the copies, keep the first arrival ===
DELETE 7768
=== 3. Add the rule again ===
ALTER TABLE
=== 4a. The same 1,000 messages again, plain INSERT (fails on purpose) ===
ERROR:  duplicate key value violates unique constraint "one_message_per_version"
=== 4b. The same 1,000 messages again, with ON CONFLICT DO NOTHING ===
INSERT 0 0
```

### 5. Upsert, MERGE and the diff (2 min)

```bash
docker exec -i orbit-postgres psql -U orbit -d orbit < sql/041-duplicates-and-upserts/practice_4_upsert_and_diff.sql
```

[`practice_4_upsert_and_diff.sql`](../../sql/041-duplicates-and-upserts/practice_4_upsert_and_diff.sql) loads today's batch into an older table with an **upsert** (update the rows whose key exists, insert the rest) and lists the differences with a **diff**. It builds the warehouse table `sync041.orders` as it was on 1 August 2018 (the newest version among the messages sent before that day: 92,909 orders) and keeps a copy, `sync041.orders_0801`. Then:

- Upserting the raw feed fails: `ON CONFLICT DO UPDATE command cannot affect row a second time`.
- Upserting today's batch with `INSERT ... ON CONFLICT` reports `inserted 6532, updated 2031`. The upsert is written inside a CTE, `WITH done AS (INSERT ... RETURNING ...) SELECT ... FROM done`, so that a `SELECT` can count what the `INSERT` returned. The same upsert a second time: `INSERT 0 0`, nothing left to do.
- Back to 1 August, plus one made-up test order that no batch holds, and the same load with `MERGE` (the command that inserts, updates and deletes in one go): `DELETE 1, INSERT 6532, UPDATE 2031`.
- The diff: 6,532 added, and the changed orders by their changed columns (1,337 with `status, delivered`, 532 with `status, to_carrier, delivered`, ...). Finally the table equals the shop's `orders`, 0 rows each way.

The same diff from Python, with the module this iteration adds to the product:

```bash
uv run python -m orbit.data.table_sync diff sync041.orders_0801 sync041.orders --key order_id
```

```
added 6,532, removed 0, changed 2,031
  order_status                     changed in 2,031 rows
  order_delivered_customer_date    changed in 2,022 rows
  order_delivered_carrier_date     changed in 686 rows
  order_approved_at                changed in 161 rows
```

[`src/orbit/data/table_sync.py`](../../src/orbit/data/table_sync.py) writes the SQL of this page from table and column names: `row_hash_sql()` and its Python twin `row_hash()`, `latest_rows_sql()`, `upsert_sql()`, `merge_sql()`, `diff_sql()`, and `upsert()` and `diff_tables()`, which run them and count. Later pipelines use it instead of writing these queries again. It also runs an upsert from the terminal: `uv run python -m orbit.data.table_sync upsert TARGET SOURCE --key order_id --method merge --dry-run` (`--dry-run` counts and rolls back).

### 6. Measure, and run the tests (3 min)

```bash
uv run python sql/041-duplicates-and-upserts/measure_upserts.py --runs 1
```

[`measure_upserts.py`](../../sql/041-duplicates-and-upserts/measure_upserts.py) times the four ways of keeping the newest version, the five ways of loading the batch on four days, the three ways of diffing, checks the Python row hash against the database's on all 99,441 orders, and plays the scene of two writers. With `--runs 1` it takes about a minute; the numbers of the theory come from the full command without `--runs` (5 runs, about 3 minutes), run right after `make_feed.sql`. It writes only tables whose names start with `m_` in `sync041`, and deletes them at the end. The end of its output:

```
5. Two connections load the same new order at the same moment
   on_conflict: A got True; B waited 1.00 s and got False
                the row ends as 'approved'
   merge: A got INSERT; B waited 1.00 s and got ERROR 23505 duplicate key value violates unique constraint "m_two_pkey"
          the row ends as 'created'
```

(With `ON CONFLICT`, B's `False` means "not inserted": B updated A's row.) Your times will differ a little, and the rows written will be the same. The WAL (the database's log of changes) can be a few MB larger in some runs: after the database has saved all its pages to disk (a **checkpoint**), the first change to each page writes a full copy of that page into the WAL. Then the tests:

```bash
uv run pytest tests/test_table_sync.py
```

[`tests/test_table_sync.py`](../../tests/test_table_sync.py) checks the SQL that the module writes, the row hash (NULL against empty text, the separator, the text of dates and numbers), the counting of `upsert()` and `diff_tables()` with a fake connection, and then runs an upsert, a MERGE with a delete, a diff and the row hash against the real database, in temporary tables that vanish at the end. Without a database it skips that last test. 19 tests, under a second.

### What you built

- The made-up order feed, from the real timestamps: [`make_feed.sql`](../../sql/041-duplicates-and-upserts/make_feed.sql), 400,624 messages for 99,441 orders
- Queries that keep the newest version, delete copies, refuse copies at the door, upsert with `ON CONFLICT` and with `MERGE`, and diff two versions of a table, each saved with its question: [`sql/041-duplicates-and-upserts/`](../../sql/041-duplicates-and-upserts/)
- Orbit's module for keeping tables in step: [`src/orbit/data/table_sync.py`](../../src/orbit/data/table_sync.py), with its tests [`tests/test_table_sync.py`](../../tests/test_table_sync.py)
- A measurement: loading only the changed rows with MERGE took 0.15 s and wrote 8,563 rows and 3.0 MB of WAL; deleting and reloading took 0.72 s, 192,350 rows and 35.3 MB

**What stays in the database:** the schema `sync041`. Nothing in the shop's own tables changed. To remove it: `DROP SCHEMA sync041 CASCADE;` (the command at the top of the practice). Reloading the shop does not touch it.

## Quiz after

These questions are about what you ran and saw. Write your answer on the **Your answer** line under each question. Answer all 10 first, and only then check them in [Answers: quiz after](#answers-quiz-after) at the end of this page.

Reminder: the **feed** is our made-up table of messages about orders, one per version of an order, plus delayed messages and second copies; `feed_id` is the arrival number, `version` the number the order system gave, `sent_at` the time of sending. An **upsert** updates a row whose key exists and inserts a row whose key is new.

**1.** The feed holds 400,624 messages, but `SELECT DISTINCT` over every column except `feed_id` leaves 392,856. What are the other 7,768?

- A. Exact copies: messages sent twice, equal in every column except the arrival number
- B. Older versions of orders that have a newer version
- C. Messages with NULL in a column, which DISTINCT drops
- D. Orders that are not in the shop's `orders` table

**Your answer:**

**2.** Keeping, for every order, the message that **arrived** last gave 6,690 wrong orders. Why?

- A. `feed_id` is not unique
- B. DISTINCT ON cannot sort by a number
- C. The shop's `orders` table is out of date
- D. Delayed messages and second copies arrive after newer versions, so the last arrival is often an older version: arrival order is not the order of events

**Your answer:**

**3.** Keeping the message **sent** last (by `sent_at`, then by arrival) gave 4 wrong orders, among them `383aa8b2...`. What happened to it?

- A. Its versions 3 and 4 were sent in the same second, and a second copy of version 3 arrived last, so the tie-breaker picked "shipped"; sorting by the version number avoids it
- B. Its `sent_at` was NULL
- C. It was delivered before it was bought
- D. Its version 4 never arrived

**Your answer:**

**4.** `SELECT DISTINCT ON (order_id) ... ORDER BY order_id, version DESC, feed_id DESC` (PostgreSQL's way of keeping one row per value of `order_id`; `DESC` means from the highest down) keeps one row per order. Which row, and why does `feed_id` stand at the end?

- A. The oldest version; `feed_id` makes the query faster
- B. A random row; the ORDER BY only sorts the output
- C. The newest version; `feed_id` is needed because DISTINCT ON only works on numbers
- D. The first row of each order in that sort, the highest version; `feed_id` is unique, so two copies of the same version can never tie and the result is the same on every run

**Your answer:**

**5.** Adding `UNIQUE (order_id, version)` (the rule "no two messages with the same order and version") to the feed first failed, then `DELETE ... USING` (a delete that compares the table with itself) deleted 7,768 rows, then adding it worked, and resending the last 1,000 messages with `ON CONFLICT (order_id, version) DO NOTHING` answered `INSERT 0 0`. What does this sequence show?

- A. The constraint deleted the copies by itself
- B. `ON CONFLICT DO NOTHING` turns off the constraint for one command
- C. A unique constraint cannot be added while copies exist; once the copies are deleted, it refuses every new copy, and `ON CONFLICT DO NOTHING` skips them quietly instead of failing
- D. The 1,000 messages were lost

**Your answer:**

**6.** Upserting the raw feed into `sync041.orders` with `ON CONFLICT (order_id) DO UPDATE` failed with "cannot affect row a second time". Why?

- A. `sync041.orders` had no primary key
- B. The feed has columns that the table lacks
- C. The table was locked by another connection
- D. The feed holds several rows for the same order, and one command may change a row only once; deduplicate the batch first

**Your answer:**

**7.** The upsert has `WHERE (t.order_status, ...) IS DISTINCT FROM (EXCLUDED.order_status, ...)`. Why `IS DISTINCT FROM` and not `<>`? (`EXCLUDED` is the new row proposed for insertion.)

- A. `<>` cannot compare dates
- B. An order whose delivery date went from NULL to a date must count as changed; `<>` gives "unknown" for NULL, and the row would be skipped
- C. `IS DISTINCT FROM` is faster
- D. `<>` would update every row

**Your answer:**

**8.** Loading today's batch into the table of 1 August: upserting every row took 1.25 s, wrote 99,441 rows and 42.4 MB of WAL (the database's log of changes), and the table grew to 40.0 MB; MERGE of the changed rows took 0.15 s, wrote 8,563 rows and 3.0 MB. Why is upserting every row so expensive?

- A. Because it sorts the table first
- B. Because it checks the foreign keys of every row
- C. Because every update writes a new version of the row, even when the values are the same, so 99,441 new versions go into the WAL and the old versions stay in the table until VACUUM
- D. Because it runs once per row in Python

**Your answer:**

**9.** Two connections loaded the same new order at the same moment. With `ON CONFLICT`, B waited 1.00 s and updated A's row; with `MERGE` (the standard command that inserts, updates or deletes per row), B waited 1.00 s and failed with SQLSTATE 23505 (the error code of a refused duplicate key), "duplicate key value". Why the difference?

- A. `ON CONFLICT` promises insert-or-update even when another transaction inserts the same key; MERGE decided "not matched" from what it saw at its start, tried to insert, and hit A's row in the unique index
- B. MERGE does not wait for locks
- C. MERGE only works on tables without a primary key
- D. B used a different isolation level in the MERGE run

**Your answer:**

**10.** Diffing 1 August against today (listing what changed): a FULL JOIN (a join that keeps the unmatched rows of both sides) comparing columns returned 8,563 rows in 109 ms, a FULL JOIN comparing two row hashes (one short fingerprint per row) computed on the fly 414 ms, and `EXCEPT` (the rows of one result missing from the other) both ways returned 10,594 rows in 235 ms. Which statement is right?

- A. Row hashes are always the fastest way to compare tables
- B. `EXCEPT` lists a changed order twice (old row and new row) and cannot name the changed columns; hashes computed on the spot cost more than comparing columns, and pay off when they are stored or the versions live in different places
- C. `EXCEPT` found 2,031 differences that the FULL JOIN missed
- D. The FULL JOIN misses changes from NULL to a value

**Your answer:**

**Done?** Check yourself in [Answers: quiz after](#answers-quiz-after).

## Interview questions

After this iteration you can answer these. Pick two, say your answer out loud in under 2 minutes, then compare with the [model answers](#answers-interview-questions) at the end of this page.

A few words appear in almost every question:

- **Duplicate:** a row that stands for something another row already stands for: an exact copy, or another version of the same record.
- **Upsert:** loading rows so that existing keys are updated and new keys are inserted.
- **Key:** the column, or columns, whose value names one record, such as an order number.

### Data engineering

**1. A table has several versions of each record. Keep only the latest one.**

*Say what "latest" is sorted by and why the sort needs a unique last column. Give two ways to write it, and how you check the result.*

**2. How do you find what changed between two versions of a table?**

*Think of a FULL JOIN on the key, NULL-safe comparison, row hashes, and EXCEPT. Say what each gives and what it misses.*

**3. What does MERGE do? How is it different from INSERT ... ON CONFLICT?**

*The three cases, at most one action per row, deletes, and what happens when two programs write the same new key.*

**4. Where do duplicates come from in a pipeline, and how do you prevent them?**

*Retries, change feeds, reruns, joins. Then: a key, a constraint, deduplicate the batch, and loads that can run twice.*

**5. Your nightly job deletes a table and loads it again. Would you change it to an upsert?**

*Rows written, the log, table growth, locks for readers, and when a reload still wins. Use our numbers.*

**6. How does a row hash work, and what can go wrong with it?**

*The separator, NULL, the order and text of the columns, collisions, and when storing a hash pays.*

### From the question banks

The folder [questions/](../../questions/) holds three lists of interview questions, with an estimate of how often each one is asked: **AI** (AI engineering), **DE** (data engineering) and **ML** (machine learning engineering). The number is the question's number in its list. This iteration prepares you for the questions below. Ask yourself each one. The last column says where on this page the answer is.

| Bank | Question | Where the answer is |
|---|---|---|
| DE 6 | Deduplicate a table: keep the latest record for each key | [Interview question 1](#answers-interview-questions), [Theory, parts 2 and 3](#2-what-newest-means-an-order-you-can-trust), [Practice, step 3](#3-keep-the-newest-version-2-min) |
| DE 28 | Diff two versions of a table (FULL JOIN and a hash) | [Interview questions 2 and 6](#answers-interview-questions), [Theory, parts 7 and 8](#7-the-row-hash-one-fingerprint-per-row), [Practice, step 5](#5-upsert-merge-and-the-diff-2-min) |
| DE 35 | MERGE and upsert: what exactly do they do? | [Interview questions 3 and 5](#answers-interview-questions), [Theory, parts 4 to 6](#4-upsert-with-insert--on-conflict), [Practice, steps 5 and 6](#5-upsert-merge-and-the-diff-2-min) |

## Finish

1. Add a row for this iteration to the [progress table](../README.md#progress), with your two quiz scores and the date, for example:

```
| 041 | [Duplicates and upserts](phase-04-analytics-sql/041-duplicates-and-upserts.md) | Build | 6/10 | 9/10 | 2027-02-03 |
```

2. Add what you measured to the [scoreboard](../../docs/scoreboard.md), with your own numbers from step 6 of the practice (put the next free number in the first column):

```
| N | 041 · Duplicates and upserts | Loading 99,441 orders into the table as of 2018-08-01 (6,532 new, 2,031 changed), PostgreSQL 19.0, median of 5 runs | MERGE of the changed rows: 0.15 s, 8,563 rows written, 3.0 MB WAL | delete and reload: 0.72 s, 192,350 rows, 35.3 MB WAL; upsert of every row: 1.25 s, 42.4 MB WAL | `uv run python sql/041-duplicates-and-upserts/measure_upserts.py` |
```

3. Update the counts in the README (how many iterations you have finished, how ready you are for each interview, how far the next milestone is):

```bash
uv run python scripts/build_roadmap.py
```

4. Save a snapshot of your work in git (the project's history) and upload it. The schema `sync041` lives in the database, not in the project folder, so `git status` shows only what you wrote:

```bash
git status
git add -A
git commit -m "Iteration 041: duplicates and upserts"
git push
```

## Answers

Open each part only after you have answered its questions.

### Answers: quiz before

**1. A.** Taught in 'Keys and normal forms', interview answer 3. A surrogate id is new for every row, so it never refuses anything: the same customer inserted twice simply gets two ids. The `UNIQUE` constraint on the natural key keeps the rule "one row per customer". This iteration leans on the same idea: `ON CONFLICT` needs exactly such a constraint to know what "the same row" means.
*Why not the others:* B: one key is enough for a table; the second is there for a reason, not by rule. C: a unique constraint adds an index, so the table takes more space, not less. D: a `UNIQUE` column may hold NULLs, but that is not why it is added.

**2. D.** Taught in 'NULL: the value that is not there', in the interview answers ("Others worth naming"). A unique constraint refuses two equal values, and NULL is never equal to anything, not even to another NULL; so many rows may hold NULL. PostgreSQL 15 and newer can say `UNIQUE NULLS NOT DISTINCT` to allow only one. This matters for this iteration: `ON CONFLICT` only fires on a conflict, so rows whose key is NULL are never "the same row" and pile up as duplicates. Keys should be `NOT NULL`.
*Why not the others:* A: that is the rule of a primary key, not of a plain `UNIQUE` constraint. B: that is what `NULLS NOT DISTINCT` gives, not the default. C: transactions have nothing to do with how many NULLs the rule allows.

**3. C.** Taught in 'NULL: the value that is not there', theory part 2. Any comparison with NULL using `=` or `<>` gives "unknown", and `WHERE` keeps only "true". So an order whose date went from missing to known would be skipped as "unchanged". `old_date IS DISTINCT FROM new_date` gives true here; this iteration uses it in every upsert and diff.
*Why not the others:* A: SQL does not treat NULL as a value in `<>`; that is the whole trap. B: an index never changes the result of a query, only its speed. D: the query runs; it quietly drops the row, which is worse than an error.

**4. B.** Taught in 'Joins and their traps', interview answer 4. Set operations compare whole rows and count two NULLs in the same column as equal, while `=` in a join gives "unknown" for NULL. That is why `EXCEPT` both ways is a sound check that two tables hold the same rows, as this iteration does at the end of practice step 5.
*Why not the others:* A: that is how `=` behaves, and the difference is the point. C: rows with NULL are compared like any other. D: nothing is replaced; NULL stays NULL.

**5. A.** Taught in 'Transactions and isolation', theory part 3. PostgreSQL never overwrites: every `UPDATE` writes a new row version, and the old one stays for transactions that may still need it, until VACUUM frees the space. This iteration measures the price: updating all 99,441 orders, even with unchanged values, wrote 99,441 new versions and doubled the table.
*Why not the others:* B: overwriting in place is what row versions avoid. C: the program sends one `UPDATE`; it does not delete and insert. D: a committed update is on disk (in the write-ahead log) and survives a restart.

**6. D.** Taught in 'Transactions and isolation', theory part 7. A failed transaction is rolled back and run again from the start; anything it did outside the database, such as an e-mail, cannot be rolled back and happens again. Send it after the commit. Duplicates of this iteration often start the same way: work that was done twice.
*Why not the others:* A: a row lock does not stop a program from sending e-mails. B: PostgreSQL does not forbid it; it is a bad idea, not an error. C: speed is not the reason; a fast transaction that is retried still sends twice.

**7. C.** Taught in 'Indexes and query plans', theory part 8. A composite index sorts by its first column, and by the second only inside equal values of the first, like a phone book. So it serves a filter on the state, or on state and city. This iteration's index on `(order_id, version, feed_id)` hands the rows of each order over already sorted, which made `DISTINCT ON` about three times faster.
*Why not the others:* A: the first column of a composite index is the main sort. B: inside each state the cities are sorted too. D: one index on two columns is one sorted list, not two.

**8. D.** Taught in 'CTEs, subqueries and views', theory part 5. The planner chooses how to run a query from statistics about each table (how many rows, which values are common). For ordinary tables the automatic cleaner (autovacuum) collects them now and then; it never visits temporary tables. `practice_2_keep_latest.sql` of this iteration keeps its three answers in temporary tables and only counts and compares them, so it can skip the statistics; a temporary table that later queries join or filter should get its `ANALYZE`.
*Why not the others:* A: a temporary table can be read as soon as it is created. B: a temporary table is never visible to other connections. C: ANALYZE only collects statistics; an index is made with `CREATE INDEX`.

**9. C.** Taught in 'Drill: count things with Python', theory part 2. A dictionary holds one value per key; assigning to a key that exists replaces its value. So the loop keeps the last row that arrived for each order: "keep the last arrival". This iteration shows that this answer was wrong for 6,690 orders, because arrival order is not the order of events.
*Why not the others:* A: to keep every row you would append to a list per key. B: the first row is replaced by every later one. D: only reading a missing key with `[]` raises an error; assigning never does.

**10. B.** Taught in 'A client that survives errors', theory part 4. The client sends the same idempotency key with every attempt of one operation; a server that remembers its keys answers a repeat with the first result and does not create a second order. At the database level, a unique constraint with `ON CONFLICT DO NOTHING` plays the same role in this iteration.
*Why not the others:* A: a longer timeout makes the problem rarer, not impossible. C: backoff spaces out the attempts but does not stop the second one from creating a duplicate. D: another server would create the order a second time too.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress).

Now go back up and read the [theory](#theory).

### Answers: quiz after

**1. A.** The third wave of `make_feed.sql` sends about 2% of the messages a second time, identical except for `feed_id`, which is given on arrival. `DISTINCT` keeps each different row once, so the copies drop out: 400,624 − 392,856 = 7,768.
*Why not the others:* B: older versions differ from newer ones (status and dates), so `DISTINCT` keeps them. C: `DISTINCT` treats NULLs as equal and drops no rows for holding NULL. D: every message comes from a real order.

**2. D.** 1,227 messages were delayed (version 3 arriving after version 4, as in order `00e1426d...`), and 7,768 second copies arrived at the very end; whenever the last arrival is an older version, the order comes out wrong. 6,690 orders were hit.
*Why not the others:* A: `feed_id` is the primary key of the feed, unique by construction. B: DISTINCT ON sorts by anything that can be sorted. C: the shop's table is the truth we compare with; the last version of every order equals its row there.

**3. A.** In the real data, this order was handed to the carrier and delivered in the same second, so both versions got the same `sent_at`. On equal times, the later arrival wins, and the copy of version 3 arrived last. The order system's version number has no ties, so sorting by it gave 0 wrong orders.
*Why not the others:* B: `sent_at` is never NULL; the version always has its purchase time at least. C: the dates are in the right order; they are only equal. D: version 4 arrived (feed_id 59,835).

**4. D.** DISTINCT ON keeps the first row of every `order_id` in the order of the ORDER BY: the highest version, and among copies of that version the later arrival. Because `feed_id` is unique, no two rows can tie on every sort column, so the database cannot pick differently on another run.
*Why not the others:* A: `DESC` puts the highest version first, so the newest is kept; speed is not why `feed_id` is there. B: with DISTINCT ON, the ORDER BY decides which row is kept. C: DISTINCT ON works on any type (here a text); `feed_id` is the tie-breaker.

**5. C.** A unique constraint is built as a unique index, and building it fails when the values are already duplicated; PostgreSQL even names one duplicate. After the delete it was built, and from then on every copy is refused: a plain INSERT failed, and `ON CONFLICT DO NOTHING` skipped all 1,000 rows without an error.
*Why not the others:* A: the constraint only refuses; the `DELETE ... USING` removed the copies. B: the constraint was in force; `DO NOTHING` is what happens on a conflict. D: the 1,000 messages were already in the feed; nothing was lost.

**6. D.** The raw feed has about four rows per order. The first row of an order inserts or updates it; the second row would update the same row again in the same command, which PostgreSQL refuses (a cardinality violation). Deduplicating first (`sync041.orders_latest`) fixed it.
*Why not the others:* A: the table has `order_id` as primary key (`LIKE orders INCLUDING ALL` copied it); without one, ON CONFLICT would have been refused with a different error. B: the INSERT lists exactly the table's columns. C: no other connection was writing.

**7. B.** `NULL <> '2018-08-05'` is "unknown", so a `WHERE` built with `<>` would skip exactly the orders whose delivery date was just filled in, the most common change in our diff. `IS DISTINCT FROM` treats NULL as an ordinary value and gives true.
*Why not the others:* A: `<>` compares dates. C: speed is the same; correctness is the reason. D: with `<>` fewer rows would be updated, not more.

**8. C.** PostgreSQL keeps row versions: an UPDATE writes a complete new version and marks the old one replaced, without checking whether the values changed. 99,441 new versions all went into the write-ahead log, and the 92,909 replaced versions stayed in the file, doubling the table to 40.0 MB until VACUUM. MERGE with an "only if changed" condition wrote 8,563 rows.
*Why not the others:* A: no sort is needed; the unique index finds each row. B: the table copy has no foreign keys. D: it is one SQL command, run entirely in the database.

**9. A.** `INSERT ... ON CONFLICT` checks the unique index at the moment of the insert; B found A's uncommitted row, waited for A, and then updated it, as the documentation promises. MERGE made its decision from its snapshot, in which the order did not exist yet, chose INSERT, and the unique index refused the duplicate after A committed. MERGE does not go back and re-check.
*Why not the others:* B: B waited 1.00 s in both runs. C: the table had a primary key, and the error came from it. D: both runs used the default level, READ COMMITTED.

**10. B.** `EXCEPT` compares whole rows: a changed order is in "new except old" with its new row and in "old except new" with its old row, so 2,031 changes gave 4,062 rows, plus 6,532 added: 10,594. Hashing every row on both sides costs CPU time, so the hash version was slower here; a stored hash, or two copies in different systems, is where a hash is worth it.
*Why not the others:* A: computed on the fly, the hash was the slowest of the three. C: both found the same differences; EXCEPT only lists changed ones twice. D: the FULL JOIN uses `IS DISTINCT FROM`, which counts a change from NULL to a value.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress) next to your quiz-before score.

Next: the [interview questions](#interview-questions).

### Answers: interview questions

Read these only after you have answered out loud. The words in **bold** are the proper technical terms: use them in a real interview. The plain explanation next to each one is for you, so you understand what you are saying.

#### 1. A table has several versions of each record. Keep only the latest one.

- First pin down the **key** (what makes rows "the same record") and the **ordering** that defines latest. Prefer a **monotonic version** from the source (a version number, a log sequence number, an `updated_at` set by the source); arrival order and wall-clock times lie. Always end the ordering with a **unique tie-breaker**, or the result is **non-deterministic**.
- **Window function:** `ROW_NUMBER() OVER (PARTITION BY id ORDER BY version DESC, ingest_id DESC)` and keep `rn = 1` in an outer query or a CTE. Works in every major database.
- **PostgreSQL:** `SELECT DISTINCT ON (id) ... ORDER BY id, version DESC, ingest_id DESC`. Shortest.
- **Anti-join:** `WHERE NOT EXISTS (SELECT 1 FROM t newer WHERE newer.id = t.id AND (newer.version, newer.ingest_id) > (t.version, t.ingest_id))`.
- **Trap:** `GROUP BY id, max(version)` and join back returns several rows when the max is duplicated.
- **What I measured:** on a feed of 400,624 messages for 99,441 orders, "last arrived" was wrong for 6,690 orders, "last sent" for 4 (same-second ties plus a late copy), the source's version number for 0. DISTINCT ON and ROW_NUMBER took about 0.9 s without an index and 0.3 s with an index on `(id, version, ingest_id)`; NOT EXISTS about 0.4 s either way (hash anti-join).
- **Verify:** compare with a trusted source using `EXCEPT` both ways, check one row per key (`count(*) = count(DISTINCT id)`), and spot-check tricky keys.
- **Then prevent:** a unique constraint on `(id, version)` and `ON CONFLICT DO NOTHING` at ingestion, so copies never land.

#### 2. How do you find what changed between two versions of a table?

- **FULL OUTER JOIN on the key:** old key NULL means **added**, new key NULL means **removed**, both present and values different means **changed**. Compare with **`IS DISTINCT FROM`** (NULL-safe), whole rows at once with row constructors: `(o.a, o.b) IS DISTINCT FROM (n.a, n.b)`. Add `CASE WHEN o.x IS DISTINCT FROM n.x THEN 'x' END` per column to name the changed columns.
- **Row hash:** `md5(concat_ws(chr(31), coalesce(col::text, '\N'), ...))` per row; compare hashes. Worth it when the hash is **stored** with the row, or when the two versions live in different systems; computed on the fly in one database it was slower than comparing columns (414 ms against 109 ms on 92,909 against 99,441 rows).
- **EXCEPT both ways:** simplest, NULL-safe, good for "are they equal?"; a changed row appears twice and the columns are not named (10,594 rows for 8,563 differences).
- **What I found:** between two snapshots of orders, 6,532 added, 2,031 changed, mostly status plus delivery date.
- **Uses:** regression tests for pipeline changes (old output against new), migrations, reconciliation between source and warehouse, change reports. At scale: compare per partition first (row counts and an aggregate of hashes per day), then drill into partitions that differ.

#### 3. What does MERGE do? How is it different from INSERT ... ON CONFLICT?

- **MERGE** joins a **source** to a **target** on a condition and classifies each pair: **WHEN MATCHED** (update, delete or do nothing, optionally with an extra condition), **WHEN NOT MATCHED [BY TARGET]** (insert), and in PostgreSQL 17+ **WHEN NOT MATCHED BY SOURCE** (update or delete target rows the source lacks). The first qualifying clause wins; at most **one action per target row**. `RETURNING merge_action(), old.*, new.*` reports what happened.
- **Cardinality rule:** two source rows for one target row raise "cannot affect row a second time": deduplicate the source.
- **INSERT ... ON CONFLICT (key)** needs a **unique index or constraint** as arbiter and can only insert, update (`DO UPDATE ... WHERE`), skip (`DO NOTHING`) or, in PostgreSQL 19, return the existing row (`DO SELECT`). It cannot delete.
- **Concurrency:** ON CONFLICT guarantees an **atomic insert-or-update** at READ COMMITTED even when another transaction inserts the same key. MERGE does not: in my test, a concurrent MERGE of the same new key waited and then failed with **23505 unique violation**. So ON CONFLICT for concurrent single-row writers; MERGE for batch loads by one writer, or when deletes and conditions are needed (and retry on 23505).
- **Performance in my test:** loading 99,441 rows with 8.6% changes, MERGE with a "changed" condition took 0.15 s and 3.0 MB of WAL; ON CONFLICT with the same filter 0.47 s and 8.3 MB, because it probes the index row by row and **locks every conflicting row even when its WHERE skips it**.
- **Elsewhere:** SQL Server, Oracle, Snowflake, BigQuery and Delta Lake have MERGE; MySQL has `ON DUPLICATE KEY UPDATE`.

#### 4. Where do duplicates come from in a pipeline, and how do you prevent them?

- **Sources:** **at-least-once delivery** (retries after lost acknowledgements), **change feeds** that send every version, **reruns** of a failed job that appended part of its output, **fan-out joins**, merging overlapping sources, and late data that is re-sent.
- **Prevent at the door:** a **unique constraint** on the natural key plus version, and inserts with `ON CONFLICT DO NOTHING`; an **idempotency key** for operations triggered by requests.
- **Deduplicate before loading:** keep the latest version per key (ROW_NUMBER or DISTINCT ON) in the staging step; an upsert fails anyway if a batch holds a key twice.
- **Make loads re-runnable:** upsert or MERGE on the key, or overwrite a whole partition, so running the job twice gives the same table ('Idempotency: safe to run twice').
- **Detect:** data-quality checks such as `count(*) = count(DISTINCT key)` after every load, and alerts on the share of rejected copies.
- **Example:** in my feed, 7,768 of 400,624 messages were second copies; the constraint plus `ON CONFLICT DO NOTHING` turned a resend of 1,000 messages into `INSERT 0 0`.

#### 5. Your nightly job deletes a table and loads it again. Would you change it to an upsert?

- **Measure the change rate first.** On 99,441 orders with 8.6% new or changed: delete and reload 0.72 s, 192,350 row writes, 35.3 MB WAL, table doubled to 40 MB until VACUUM; MERGE of only the changed rows 0.15 s, 8,563 rows, 3.0 MB WAL.
- **Why reloads cost:** under MVCC, deletes and updates leave dead versions (**bloat**) and every write goes to the WAL, which also feeds replicas and backups. An upsert that updates unchanged rows is worse than a reload (1.25 s, 42.4 MB): always filter with `IS DISTINCT FROM` or a stored hash.
- **TRUNCATE + reload** was fast (0.31 s) and compact, but takes an **ACCESS EXCLUSIVE** lock (readers wait until commit) and is not MVCC-safe.
- **When a reload still wins:** most rows change, the table is small, the source cannot give a key or changes, or you want a clean compact table. Then load into a new table and **swap atomically** (rename in one transaction), so readers never see a half-loaded or empty table.
- **My choice here:** MERGE on the key with a change condition, a unique key on the target, deduplicated input; plus a periodic full comparison (a diff) to catch drift, and deletes handled explicitly (`NOT MATCHED BY SOURCE` only with a complete source).

#### 6. How does a row hash work, and what can go wrong with it?

- **How:** turn the row into one text and hash it: `md5(concat_ws(chr(31), coalesce(a::text, '\N'), coalesce(b::text, '\N'), ...))`. Equal rows give equal hashes; any change gives a different hash (with overwhelming probability).
- **Traps:** no **separator** (("ab", "c") equals ("a", "bc")), or one that can occur in the data; no **NULL marker** (NULL equals ''); a different **column order** or **text format** in two systems (dates, decimals, floats, time zones, encodings): the same row hashes differently. In my test, a Python version written to match PostgreSQL's text agreed on 99,441 of 99,441 orders; it refuses floats and time zones on purpose.
- **Collisions:** chance about n² / 2^(b+1); for md5 (128 bits) and 100,000 rows about 10⁻²⁹. md5 is broken against attackers; fine for change detection, use SHA-256 when someone might forge collisions.
- **When it pays:** store it as a column, so a load compares one value per row, or compare across systems (database against files, two warehouses) where a join on all columns is impossible. Recomputing both sides in the same database was slower than comparing columns.
- **Schema changes:** adding a column changes every hash; version the hash definition, or hash only the columns that matter.

<!-- nav:start -->
**Previous:** [040 · Window functions: comparing rows in time](040-window-functions-comparing-rows-in-time.md) · **Next:** [042 · Product metrics: active users, retention, churn](042-product-metrics-active-users-retention-churn.md) · [Phase 04: Questions in SQL](README.md) · [Roadmap](../../ROADMAP.md)

**Next milestone:** *A model learns with ten lines of math that you wrote yourself.* (Gradient descent by hand, in 13 iterations)
<!-- nav:end -->
