# 015 · Transactions and isolation

`DE` · `Lab` · [Phase 01: The shop's database](README.md) · 30 minutes

**Goal:** open two connections to the shop's database and make them step on each other, one scene at a time: one reads while the other writes, both sell the last units of a product, both spend the same budget, both wait for each other. See with your own eyes what goes wrong, and which of PostgreSQL's safety levels stops each problem.

**You will learn:** what a transaction promises (the four letters ACID); the five things that can go wrong when two transactions run at the same time (dirty read, non-repeatable read, phantom read, lost update, write skew); the four isolation levels and what each one really prevents in PostgreSQL, which is more than the SQL standard asks; how PostgreSQL keeps several versions of a row (MVCC), so that readers and writers do not wait for each other; how locks make one writer wait for another; what a deadlock is and how the database breaks it; and why a program must be ready to run a transaction again.

**Words you need first:**

- **Terminal:** the text window where you type commands. All commands on this page run in the project folder, `~/orbit`.
- **uv:** the tool from 'Setup and first LLM call' that installs Python and the libraries the project needs. `uv run python ...` runs a Python file with them.
- **Database, table, row, primary key:** from 'Meet the data: load the shop into Postgres'. Our database is **PostgreSQL** (often called Postgres), running in a container on our server; a table holds rows; a primary key is the column whose value names exactly one row.
- **Transaction, commit, rollback:** also from 'Meet the data': a group of changes that the database makes all together or not at all; saving them; throwing them away.
- **SQL commands:** `SELECT` reads rows ('SELECT and the order of execution'); `UPDATE` changes values in rows that exist, for example `UPDATE stock SET units = 9 WHERE sku = 'P1'` ("in the table stock, set units to 9 in the row whose sku is P1"); `INSERT` adds a new row.
- **psycopg:** the Python library that talks to PostgreSQL. Our function `connect()` opens a connection with it.

> **From Priya, head of the shop:** On our last big sale day, two customers bought the last lamp of one kind within the same second. Both got a confirmation, and we had to cancel one order and apologise. And every month the warehouse counts fewer units on the shelves than the database says we have. Please find out how two purchases at the same moment can go wrong inside our database, and which settings stop it, before the next sale.

## How to use this page

Everything for this iteration is on this one page. Work from top to bottom, and do not look at the answers before you have answered.

| Step | What you do | Time |
|---|---|---|
| [Quiz before](#quiz-before) | Answer 10 questions about earlier iterations, then check them | 5 min |
| [Theory](#theory) | Read the ideas behind this iteration | 5 min |
| [Practice](#practice) | Run the seven scenes with two connections, read what each one saw, run the race | 10 min |
| [Quiz after](#quiz-after) | Answer 10 questions about what you saw, then check them | 5 min |
| [Interview questions](#interview-questions) | Answer two out loud, then compare with the model answers | 5 min |
| [Finish](#finish) | Write down your scores and what you measured, and save your work | 2 min |
| [Answers](#answers) | All the answers, at the end of the page | |

## Quiz before

All 10 questions come back to what earlier iterations taught: most of them to 'Meet the data: load the shop into Postgres', where the database, its keys and its first transaction were built, and three to 'A client that survives errors', whose ideas about waiting and trying again this iteration needs. Each one is marked *review* with the iteration it comes from. Write your answer on the **Your answer** line under each question, or run `uv run python scripts/quiz.py 015` to answer by clicking. Answer all 10 first, and only then check them in [Answers: quiz before](#answers-quiz-before) at the end of this page.

A few words used below: a **table** holds rows (records) and columns; a **transaction** is a group of changes made all together or not at all, which ends with a **commit** (save) or a **rollback** (throw away); a **request** is one question that a client sends to a server.

**1.** *(review: 'Meet the data: load the shop into Postgres')* The loader deletes, creates and fills the nine tables inside one transaction. Imagine the connection breaks after six of the nine tables were loaded. What does the database hold afterwards?

- A. Six new tables full of rows, and three empty ones
- B. Exactly what it held before the load: nothing was committed, so all the changes are thrown away
- C. Nothing at all: the old tables were deleted, and the new ones are lost
- D. Six tables; the next run of the loader goes on from table seven

**Your answer:**

**2.** *(review: 'Meet the data: load the shop into Postgres')* During a reload, someone sent `SELECT count(*) FROM orders` (count the rows of `orders`). It waited 5.5 seconds and then answered 99,441. Why did it wait?

- A. The database answers only one question at a time, and it was busy loading
- B. Counting 99,441 rows takes 5.5 seconds
- C. The container had to start again after the load
- D. The loader's `DROP TABLE` (delete the table) had locked the table until the commit; the reader waited, and then saw the new data, never half of it

**Your answer:**

**3.** *(review: 'Meet the data: load the shop into Postgres')* Why does the loader use `COPY` and not one `INSERT` (the command that adds one row) for every row?

- A. `INSERT` cannot check keys
- B. `COPY` skips the checks, which makes it faster
- C. `COPY` sends a whole file in one command; one `INSERT` per row would mean 1.5 million trips to the server and back
- D. `INSERT` only works for tables without a primary key

**Your answer:**

**4.** *(review: 'Meet the data: load the shop into Postgres')* Prices are stored as `numeric(10, 2)` and not as `double precision`. Why?

- A. `numeric` is exact; `double precision` stores numbers that are only close, so adding up a million prices would drift by a few cents
- B. `numeric` takes less space on disk
- C. `double precision` cannot store numbers with a decimal point
- D. The CSV file writes prices with two decimals, so the type must match it

**Your answer:**

**5.** *(review: 'Meet the data: load the shop into Postgres')* The loader fills `customers` before `orders`, and `orders` before `order_items`. Why does the order matter?

- A. Smaller tables must be loaded first
- B. The tables are loaded in alphabetical order, so that the log is easy to read
- C. A foreign key (a column whose value must exist in another table) can only point to a row that already exists, so an order needs its customer first
- D. It does not matter; the order is only a habit

**Your answer:**

**6.** *(review: 'Meet the data: load the shop into Postgres')* Why is there no foreign key from `products` to `category_translation` (the table of English category names)?

- A. Foreign keys only work between tables of the same size
- B. 13 products use two categories that `category_translation` does not list, so the database would refuse those products
- C. `category_translation` has no primary key
- D. A foreign key would make the load ten times slower

**Your answer:**

**7.** *(review: 'Meet the data: load the shop into Postgres')* Our database container starts in about a second and used 244 MiB of memory with the shop loaded. Why is a container so much lighter than a virtual machine (an imitation of a whole computer)?

- A. A container compresses its memory
- B. A container can only run small programs
- C. Containers run on the graphics card
- D. A container has no operating system of its own: it shares the server's Linux kernel (the core of the operating system)

**Your answer:**

**8.** *(review: 'A client that survives errors')* `ModelClient` has a **timeout** and a **deadline**. What is the difference?

- A. They are two names for the same limit
- B. A timeout is for reading, a deadline for writing
- C. A timeout counts tokens, a deadline counts seconds
- D. A timeout limits one attempt; a deadline limits the whole call, all its attempts and the waits between them

**Your answer:**

**9.** *(review: 'A client that survives errors')* A click in a browser goes through three layers (the app, the client, the gateway), and each layer makes up to 4 attempts when a request fails. In the worst case, how many requests reach the server for one click?

- A. 4
- B. 12
- C. 64
- D. 256

**Your answer:**

**10.** *(review: 'A client that survives errors')* `ModelClient.post_many()` uses a **semaphore** with 4 places. What does it do?

- A. It lets at most 4 requests run at the same time; the others wait for a free place
- B. It sends every request 4 times and keeps the fastest answer
- C. It splits each request into 4 parts
- D. It stops the client after 4 failures

**Your answer:**

**Done?** Check yourself in [Answers: quiz before](#answers-quiz-before), then come back and read the theory.

## Theory

What a transaction promises, what goes wrong when two of them run at the same time, and how PostgreSQL keeps them apart. Every new word is explained the first time it appears.

### 1. A transaction and its four promises: ACID

When a customer buys a lamp, the shop's program changes several things: it adds an order, adds an item to it, takes one unit from the stock, and records the payment. These changes belong together. An order without its payment, or a payment without its order, would be nonsense. So the program puts them into one **transaction**:

```sql
BEGIN;                                                    -- start the transaction
INSERT INTO orders ...;                                   -- the order
INSERT INTO order_items ...;                              -- its item
UPDATE stock SET units = units - 1 WHERE sku = 'P1';      -- one lamp less
INSERT INTO order_payments ...;                           -- the payment
COMMIT;                                                   -- save all four, and show them to everyone
```

(`--` starts a comment in SQL.) A database promises four things about a transaction. Their first letters spell **ACID**:

- **Atomicity** (all or nothing): either all four changes happen, or none. If the program crashes after the second line, or sends `ROLLBACK`, the database throws the first two away. ("Atom" is Greek for "cannot be cut".) The loader of 'Meet the data' relied on this: a broken load leaves the old tables as they were.
- **Consistency:** the database's rules hold before and after every transaction. A transaction that would break a rule (a foreign key, a `NOT NULL`, a `CHECK` such as `units >= 0`) is refused as a whole. The rules are the ones you write; the database keeps them.
- **Isolation:** transactions that run at the same time do not disturb each other, as if each one had the database to itself. *How much* they are kept apart is a setting, the **isolation level**, and it is the subject of the rest of this page.
- **Durability:** once `COMMIT` has answered, the change survives a crash or a power cut. PostgreSQL first writes every change to its **write-ahead log** (WAL), a file on disk where changes are noted before they are applied, and only answers the commit when that note is safely on disk. After a crash it replays the log.

A bank transfer is the classic example: take 100 from Ana's account, add 100 to Ben's. Atomicity: never only one half. Consistency: no account below zero, if that is a rule. Isolation: someone adding up all the accounts in the middle of the transfer must not see the 100 missing. Durability: a transfer that was confirmed stays done.

**Autocommit.** Outside `BEGIN ... COMMIT`, PostgreSQL runs every command as a transaction of its own and commits it at once; this is called **autocommit**. psycopg (our Python library) works the other way round unless told otherwise: the first command opens a transaction, and nothing is saved until you call `commit()` (the `with connect() as conn:` block commits at its end). The lab of this page switches autocommit on and sends `BEGIN` and `COMMIT` itself, so that what you see printed is exactly what is sent.

### 2. Two transactions at the same time: five things that go wrong

A shop has thousands of customers, so thousands of transactions run at the same time. Running them strictly one after another (**serially**) would be safe but far too slow. So the database runs them side by side, and that opens the door to five problems. In each one, A and B are two transactions; the examples are the scenes of the practice.

| Problem | What happens | Shop example |
|---|---|---|
| **Dirty read** | B sees a change of A that A has not committed yet, and A may still roll it back | A sets the lamp's stock to 0 and then changes its mind; B has already told a customer "sold out" |
| **Non-repeatable read** | B reads the same row twice and gets two different values, because A changed it and committed in between | A report reads the stock at the top of the page (10) and again at the bottom (9) |
| **Phantom read** | B asks the same question twice ("all vouchers given today") and gets a different *set* of rows, because A added a row in between | The report counts 2 vouchers, then lists 3 |
| **Lost update** | A and B both read a value, both compute a new one from it, both write; the second write wipes out the first | Both read 10 lamps, both write 9: two lamps sold, one taken from the stock |
| **Write skew** | A and B both check a rule by reading, then each writes a *different* row; each write alone keeps the rule, both together break it | Budget for apology vouchers is 100; 80 is used; A and B both see 80 and each gives 15: 110 |

The first three are the "read phenomena" of the SQL standard (the official description of the SQL language). Write skew is one kind of **serialization anomaly**: a result that could not have come out if the transactions had run one after another, in any order. If A runs first, B sees 95 and gives no voucher; if B runs first, A gives none. Neither order gives 110. A set of transactions is **serializable** when its result is the same as some one-after-another order.

The lost update is what happened to Priya's stock: the database counts more lamps than the shelves hold, because some sales overwrote each other.

### 3. How PostgreSQL keeps readers and writers apart: row versions (MVCC)

Imagine a notebook in which nobody ever erases. To change a line, you cross it out, write the date and your name next to it, and write the new line below. Someone who wants to read "the notebook as it was at 10:00" reads the lines that were valid at 10:00 and ignores the rest. Two people can read and write the notebook at the same time without waiting for each other.

PostgreSQL works like that notebook. It calls it **MVCC**, *multi-version concurrency control* (concurrency: many things happening at the same time):

- An `UPDATE` never overwrites a row. It writes a **new version** of the row, and marks the old version as replaced by its transaction. A `DELETE` only marks the version as deleted.
- Every version remembers which transaction wrote it, in a hidden column called **`xmin`** (every transaction gets a number, its transaction id). The hidden column **`ctid`** says where the version lies in the table's file, as (page, position).
- A reader works from a **snapshot**: a list of which transactions had committed at the moment the snapshot was taken. It reads only the versions written by those transactions, and ignores newer ones and uncommitted ones.

We saw it in scene 2 of the practice: while B, inside its transaction, still read the lamp's row as `(10, xmin 1018, ctid (0,1))`, the watcher read `(9, xmin 1022, ctid (0,3))`. One row, two versions, at two places in the file, at the same moment. (Your numbers will differ: they count up with every transaction.)

Two consequences:

- **Readers do not wait for writers, and writers do not wait for readers.** A plain `SELECT` takes no lock on rows: it reads the version its snapshot allows. The only thing that makes a plain `SELECT` wait is a lock on the whole table of the strongest kind, which commands such as `DROP TABLE` take: that was the 5.5-second wait during the reload in 'Meet the data'.
- **Old versions pile up.** When no snapshot needs an old version any more, a cleaning job called **VACUUM** (run automatically by *autovacuum*) frees its space. A transaction that stays open for hours keeps its snapshot, and with it every old version since it began: tables grow, and the database slows down. Keep transactions short.

### 4. The four isolation levels, and what each one prevents in PostgreSQL

The SQL standard defines four **isolation levels**, from the least to the most protection. You choose one per transaction, for example `BEGIN ISOLATION LEVEL REPEATABLE READ`. Without a choice, PostgreSQL uses **READ COMMITTED**. (The default differs between databases: MySQL's InnoDB uses REPEATABLE READ; Oracle and SQL Server use READ COMMITTED.)

What each level prevents **in PostgreSQL 19**, from its documentation (table 13.1), with the lost update and write skew added from our scenes. "Possible" means: this level lets it happen.

| Level | Dirty read | Non-repeatable read | Phantom read | Lost update | Write skew |
|---|---|---|---|---|---|
| READ UNCOMMITTED | prevented (the standard allows it) | possible | possible | possible | possible |
| READ COMMITTED (default) | prevented | possible | possible | possible | possible |
| REPEATABLE READ | prevented | prevented | prevented (the standard allows it) | refused with an error | possible |
| SERIALIZABLE | prevented | prevented | prevented | refused with an error | refused with an error |

The standard only says what a level must *not* allow; a database may protect more. PostgreSQL does in two cells:

- **READ UNCOMMITTED behaves exactly like READ COMMITTED.** PostgreSQL accepts the name (in scene 1, `SHOW transaction_isolation` answered `read uncommitted`), but with row versions there is no sensible way to show a change that is not committed, so it never does: B read 10, not A's uncommitted 0. In other databases, such as SQL Server, READ UNCOMMITTED really does allow dirty reads.
- **REPEATABLE READ also prevents phantoms**, because the whole transaction reads from one snapshot, and a row added later is simply not in it.

How each level behaves:

**READ COMMITTED: a new snapshot for every command.** Each `SELECT` sees what was committed when *that command* began. So two `SELECT`s in the same transaction can disagree (scene 2: 10, then 9; scene 3: 2 vouchers, then 3). For writes it has one more rule: if an `UPDATE` finds that its row is being changed by another transaction, it **waits** for that transaction to end. If the other one commits, the `UPDATE` takes the **newest version** of the row, checks its `WHERE` condition again, and applies itself to that version. This is why `SET units = units - 1` worked in scene 4 (it computed 9 - 1 = 8), and why a value computed earlier in Python did not (B wrote its 9 over A's 9).

**REPEATABLE READ: one snapshot for the whole transaction**, taken at its first command (not at `BEGIN`). Every read gives the same answer to the end. And a transaction may not change a row that another transaction changed and committed after its snapshot was taken: the database refuses with **SQLSTATE 40001** (SQLSTATE is a five-character code that names an error, the same in every PostgreSQL) and the message `could not serialize access due to concurrent update`. Scene 5 showed it. This turns a silent lost update into a loud error, and the program must **retry**: roll back and run the whole transaction again, with a fresh snapshot.

**SERIALIZABLE: as if one after another.** On top of the snapshot of REPEATABLE READ, PostgreSQL watches which transaction read what the other one wrote. When such read/write links form a pattern that no one-after-another order could produce, it refuses one transaction with SQLSTATE 40001 and `could not serialize access due to read/write dependencies among transactions`. This technique is called **serializable snapshot isolation** (SSI). Scene 6: A and B each read the sum of vouchers and each inserted a voucher that changes the other's sum; B's `COMMIT` was refused, and B's retry saw 95 and gave nothing. The price: more refused transactions, which the program must retry, and some extra bookkeeping. A read-only transaction can ask for `SERIALIZABLE READ ONLY DEFERRABLE`: it waits at the start until it can get a snapshot that is safe, and then can never be refused, which suits long reports.

### 5. Locks, and four cures for the lost update

A **lock** is a mark that says "this is mine until I finish". PostgreSQL has locks on whole tables and on single rows. Here the row locks matter:

- `UPDATE` and `DELETE` lock every row they change, until the end of the transaction. A second writer of the same row **waits** (scene 4: B waited about 1 second, exactly as long as A kept its transaction open before committing).
- `SELECT ... FOR UPDATE` reads rows and locks them as if it were going to change them. A second `FOR UPDATE` of the same row waits too.
- A plain `SELECT` takes no row lock and waits for none (part 3).

While B waits, PostgreSQL shows it in **`pg_stat_activity`**, its list of connections: the column `wait_event_type` says `Lock`, and the function `pg_blocking_pids(pid)` gives the connections it waits for (a pid, process id, is the number of the server process that serves one connection). Our watcher printed `B (pid 3999) waits for a lock (transactionid), blocked by A`. ("transactionid" means: B waits for A's whole transaction to end.) This is the first query to run when a database "hangs".

The lost update has four cures. Which one fits depends on whether the program must read the value before it decides:

1. **One command that reads and writes:** `UPDATE stock SET units = units - 1 WHERE sku = 'P1'`. The database does the reading and the writing together, under the row lock, with the newest version. Add `AND units > 0` to the `WHERE` (or a `CHECK (units >= 0)` rule on the table) so that the stock never goes below 0, and look at how many rows were changed: 0 means "sold out". Simplest and fastest.
2. **Lock while reading (pessimistic locking):** `SELECT units ... FOR UPDATE`, then decide, then `UPDATE`. The second buyer waits at the read, and then reads the new value (scene 5: 9). "Pessimistic", because it assumes that a conflict will happen and prevents it in advance, like reserving a table in a restaurant.
3. **REPEATABLE READ or SERIALIZABLE, and retry (optimistic):** read and write freely; if someone else got there first, the database refuses with 40001, and the program runs the transaction again. "Optimistic", because it assumes that conflicts are rare and pays only when one happens, like walking into a restaurant without booking and going elsewhere if it is full.
4. **A version number (optimistic, done by hand):** the row carries a column `version`. The program reads `units = 10, version = 7`, and writes `UPDATE stock SET units = 9, version = 8 WHERE sku = 'P1' AND version = 7`. If someone else changed the row first, the version is no longer 7, the update changes 0 rows, and the program starts again. This works even when the read and the write are minutes apart (a person editing a form), where holding a lock or a transaction open that long would be wrong.

What they cost, measured in the race of the practice: 4 connections sold 100 units each (400 sales) of one product, 5 runs per method, three times. Reading, then writing a value computed in Python at READ COMMITTED **lost 278 to 297 of the 400 sales** in every run (0.31 s). The atomic `UPDATE` lost none and was the fastest (about 0.18 s). `FOR UPDATE` lost none (about 0.5 s: each sale waits for the one before). REPEATABLE READ with retries lost none, but needed between 776 and 972 retries for 400 sales and was the slowest (about 0.9 s). Optimistic cures are cheap when conflicts are rare, and expensive when everyone fights over the same row, as here.

### 6. Deadlocks

Two cars meet in a narrow street, each waiting for the other to back out. Neither ever moves. In a database, a **deadlock** is two (or more) transactions that each wait for a lock the other one holds.

Scene 7: A sells lamp P1 and then P2; B sells P2 and then P1, at the same moment. A locks P1, B locks P2. Now A wants P2 (B has it) and B wants P1 (A has it). Nobody can go on.

PostgreSQL does not check for deadlocks every time a transaction waits, because the check is expensive. When a transaction has waited for a lock for **`deadlock_timeout`** (1 second by default), its server process looks for a circle of waiting transactions. If it finds one, it stops one of the transactions with SQLSTATE **40P01**, `deadlock detected`, which releases its locks, and the other transaction goes on. In our runs, A was always the one stopped, after waiting **1.00 s**: A had started waiting 0.2 s before B, so its timer ran out first. The documentation warns that which transaction is stopped is hard to predict and must not be relied upon.

How to avoid deadlocks:

- **Lock in the same order everywhere.** If every transaction locks P1 before P2 (for example, sorted by key), the second one waits at P1 and never holds P2 while wanting P1. Scene 7, second part: no deadlock, both sales done.
- **Keep transactions short**, and never wait for a person (or a slow model) inside an open transaction.
- **Retry** a transaction that was stopped with 40P01: it did nothing, and will usually succeed the second time.
- **Limit waiting:** a transaction that waits for a lock without a deadlock waits forever. The setting `lock_timeout` (0 by default, which means no limit) makes a command give up after a given time; `statement_timeout` limits how long any command may run. Both are the database's version of the timeout from 'A client that survives errors'.

### 7. Retry the whole transaction, and choose a level

Errors 40001 (serialization failure) and 40P01 (deadlock) mean: "nothing of this transaction was saved; the same work may succeed now". The right reaction:

1. `ROLLBACK` (after an error, PostgreSQL refuses every other command in the transaction until you roll back).
2. Start again from `BEGIN`, and **do the reads again**: the old values were the problem. Repeating only the failed command would write the old mistake again.
3. Wait a short random time before each new attempt, longer each time (**backoff with jitter**, from 'A client that survives errors'), and stop after a few attempts.
4. Do nothing outside the database inside the transaction (send an email, call a payment service): a retry would do it twice. Do it after the commit.

Our script's `with_retry()` does steps 1 and 2; the psycopg documentation says the same: at REPEATABLE READ or SERIALIZABLE, "the application must be prepared to repeat the operation".

**Which level to choose?**

- **READ COMMITTED** (the default) for most short transactions, together with one-command updates (`units = units - 1`) and `FOR UPDATE` where a program must read before it writes.
- **REPEATABLE READ** for a report or an export that must see one consistent picture of many tables, for example a nightly copy of the shop's tables into a warehouse: every table is read at the same moment.
- **SERIALIZABLE** when rules span several rows (budgets, "at least one doctor on duty", no double booking) and you would rather retry than think through every case.

**For a data engineer reading from a busy database.** A shop's database is an **OLTP** database (online transaction processing: many small transactions all day, from the application). A data engineer often copies data out of it. In PostgreSQL, a long read never blocks the shop's writes, but a long transaction keeps old row versions alive (part 3) and holds a lock on every table it read, which makes commands such as `ALTER TABLE` (change a table's columns) wait, and every command queued behind them. In databases that keep readers and writers apart with locks instead of versions (SQL Server in its default setting), a big export can block the shop's writes outright. So: read in short pieces, or from a **replica** (a copy of the database that follows the main one), set `lock_timeout` for changes to tables, and watch `pg_stat_activity` for long transactions.

### Key terms

| Term | Meaning |
|---|---|
| **ACID** | The four promises of a transaction: atomicity (all or nothing), consistency (the rules hold), isolation (transactions do not disturb each other), durability (a commit survives a crash) |
| **Autocommit** | A mode in which every command outside BEGIN ... COMMIT is its own transaction, committed at once |
| **Write-ahead log (WAL)** | The file in which PostgreSQL notes every change on disk before applying it, so that a committed change survives a crash |
| **Isolation level** | How strongly a transaction is kept apart from transactions running at the same time: READ UNCOMMITTED, READ COMMITTED, REPEATABLE READ, SERIALIZABLE |
| **Dirty read** | Reading a change that another transaction has not committed yet; never happens in PostgreSQL |
| **Non-repeatable read** | Reading the same row twice in one transaction and getting different values, because another transaction changed it in between |
| **Phantom read** | Running the same search twice in one transaction and getting a different set of rows, because another transaction added or removed rows |
| **Lost update** | Two transactions read a value and both write a new value computed from it; the second write wipes out the first |
| **Write skew** | Two transactions check a rule by reading, then each writes a different row; together they break the rule |
| **Serialization anomaly** | A result that no one-after-another order of the transactions could produce; write skew is one kind |
| **Serializable** | Giving the same result as some one-after-another order of the transactions |
| **MVCC** | Multi-version concurrency control: an update writes a new version of a row and keeps the old one for readers that still need it |
| **Snapshot** | The picture of the data a command or transaction reads from: everything committed when it was taken, nothing later |
| **xmin / ctid** | Hidden columns of a row version: the transaction that wrote it / where it lies in the table's file |
| **VACUUM** | The job that frees the space of row versions no snapshot needs any more; run automatically by autovacuum |
| **Lock** | A mark that reserves a row or table for one transaction until it ends; others who want to change it wait |
| **SELECT ... FOR UPDATE** | A read that also locks the rows it reads, as if it were going to change them |
| **Pessimistic / optimistic locking** | Preventing conflicts in advance with locks / letting them happen and retrying when one is detected |
| **Deadlock** | Two or more transactions that each wait for a lock another one holds; the database stops one of them |
| **deadlock_timeout** | How long PostgreSQL lets a transaction wait for a lock before it checks for a deadlock; 1 second by default |
| **lock_timeout** | The longest a command waits for a lock before giving up; 0 (no limit) by default |
| **SQLSTATE 40001 / 40P01** | The error codes for a serialization failure / a deadlock: roll back and run the whole transaction again |
| **Serializable snapshot isolation (SSI)** | PostgreSQL's way of making SERIALIZABLE work: snapshots plus a watch on which transaction read what another one wrote |
| **pg_stat_activity** | PostgreSQL's list of connections, with what each one is doing and what it waits for |
| **OLTP** | Online transaction processing: a database that takes many small transactions from an application all day, like the shop's |

### Common mistakes

- Reading a value, computing in the program, and writing it back (`units = 9`) at READ COMMITTED: a lost update. Use `units = units - 1`, `FOR UPDATE`, or a stronger level with a retry.
- Thinking READ UNCOMMITTED is faster or shows more in PostgreSQL: it is the same as READ COMMITTED.
- Thinking REPEATABLE READ allows phantoms in PostgreSQL (the textbook table says so for the SQL standard, not for PostgreSQL).
- Thinking REPEATABLE READ is enough for every rule: write skew passes through it.
- Using REPEATABLE READ or SERIALIZABLE without retry code: under load, some transactions fail with 40001 and the error reaches the customer.
- Retrying only the failed command instead of the whole transaction, reads included.
- Sending an email or calling a payment service inside a transaction that may be retried.
- Keeping a transaction open while waiting for a person, a network call or a model: locks are held, old row versions pile up.
- Locking rows in different orders in different parts of the program: deadlocks.
- Assuming psycopg saves each command at once: without autocommit, nothing is saved until `commit()`.
- Leaving `lock_timeout` at 0 for changes to tables on a busy database: an `ALTER TABLE` that waits for one long report blocks every command behind it.

### Read more

- PostgreSQL docs, [*Transaction Isolation*](https://www.postgresql.org/docs/19/transaction-iso.html): the table of levels, and exactly how each level behaves, with examples.
- PostgreSQL docs, [*Explicit Locking*](https://www.postgresql.org/docs/19/explicit-locking.html): row locks, `FOR UPDATE`, and deadlocks; and [*Lock Management*](https://www.postgresql.org/docs/19/runtime-config-locks.html) for `deadlock_timeout`.
- PostgreSQL docs, [*Introduction*](https://www.postgresql.org/docs/19/mvcc-intro.html) to concurrency control: why reading never blocks writing.
- psycopg docs, [*Transactions management*](https://www.psycopg.org/psycopg3/docs/basic/transactions.html): autocommit, `transaction()` blocks and isolation levels from Python.
- Dan Ports and Kevin Grittner, [*Serializable Snapshot Isolation in PostgreSQL*](https://arxiv.org/abs/1208.4179) (2012): how SERIALIZABLE was built in PostgreSQL, and what it costs.
- Hal Berenson, Phil Bernstein, Jim Gray and others, *A Critique of ANSI SQL Isolation Levels* (1995): the paper that showed the standard's table misses the lost update and write skew.

## Practice

Everything runs in one **terminal** (the text window where you type commands), in the project folder: `cd ~/orbit`. The database container must be running (`docker compose -f infra/docker-compose.yml ps` says `healthy`) and the shop loaded, as in 'Meet the data: load the shop into Postgres'. No graphics card is needed.

### 1. Start the scenes, and read the script while they run (2 min)

```bash
uv run python labs/015-transactions-and-isolation/two_connections.py
```

The script is [`labs/015-transactions-and-isolation/two_connections.py`](../../labs/015-transactions-and-isolation/two_connections.py). It takes about 9 seconds. Open it and read the top: what it does, step by step, and the words it uses. What happens:

- It creates a **schema** of its own, `lab015` (a schema is a folder of tables inside a database), with two small tables made from the shop's data: `stock`, with 10 units of each of the two best-selling products (`P1`, a `furniture_decor` product sold 527 times, and `P2`, a `bed_bath_table` product sold 488 times), and `vouchers`, the apology vouchers already given: 50.00 and 30.00 reais, with a budget of 100. The shop's nine tables are only read.
- It opens three connections: **A** and **B**, two people using the shop at the same moment, and **W**, the watcher, which only looks.
- It plays seven scenes. Each line shows the time since the scene began, who sent the command (A on the left, B further right, W in between), the command, and after `->` what came back.
- At the end it deletes the schema `lab015` again. If you stop the script in the middle (Ctrl+C), delete it yourself with `docker exec orbit-postgres psql -U orbit -d orbit -c "DROP SCHEMA IF EXISTS lab015 CASCADE;"`. Reloading the shop does not touch it, and it does not touch the shop.

A connection that waits for a lock cannot do anything else, so the script sends such a command in a **thread** (a second line of work inside the same program), marked `(sent; may have to wait)`, and goes on with the other connection.

### 2. Scenes 1 to 3: what each connection sees (3 min)

**Scene 1, dirty read.** A changes the stock to 0 without committing; B, at READ UNCOMMITTED, reads:

```
  0.00s  A | BEGIN
  0.00s  A | UPDATE stock SET units = 0 WHERE sku = 'P1'   (not committed)
  0.00s          B | BEGIN ISOLATION LEVEL READ UNCOMMITTED
  0.00s          B | SHOW transaction_isolation   -> read uncommitted
  0.00s          B | SELECT units FROM stock WHERE sku = 'P1'   -> 10
  0.00s  A | ROLLBACK   (A changes its mind: the 0 never existed)
```

PostgreSQL accepted the name of the level, and still showed B only committed data: 10. No dirty read.

**Scene 2, non-repeatable read**, at both levels. B reads the row twice; between the two reads, A sets it to 9 (in autocommit, so it is committed at once). The query also asks for the hidden columns `xmin` (the transaction that wrote this version of the row) and `ctid` (where the version lies):

```
Scene 2. Non-repeatable read, at REPEATABLE READ
  0.00s          B | BEGIN ISOLATION LEVEL REPEATABLE READ
  0.00s          B | SELECT units, xmin, ctid FROM stock WHERE sku = 'P1'   -> (10, '1018', '(0,1)')
  0.01s  A | UPDATE stock SET units = 9 WHERE sku = 'P1'   (autocommit: saved at once)
  0.01s      W | SELECT units, xmin, ctid FROM stock WHERE sku = 'P1'   -> (9, '1022', '(0,3)')   (the newest committed version)
  0.01s          B | SELECT units, xmin, ctid FROM stock WHERE sku = 'P1'   -> (10, '1018', '(0,1)')
```

At READ COMMITTED, B's second read gave `(9, '1016', '(0,3)')`: a new snapshot for each command. At REPEATABLE READ, B kept reading the old version at `(0,1)` while the new one already lay at `(0,3)` (`(0,2)` is the row of P2). That is MVCC: two versions of one row, side by side.

**Scene 3, phantom read.** B counts the vouchers twice; in between, A gives a new one of 15.00:

```
READ COMMITTED:   B: SELECT count(*), sum(amount) FROM vouchers   -> (2, 80.00), then (3, 95.00)
REPEATABLE READ:  B: SELECT count(*), sum(amount) FROM vouchers   -> (2, 80.00), then (2, 80.00)
```

The phantom appears at READ COMMITTED and not at REPEATABLE READ: in PostgreSQL that level prevents phantoms too.

### 3. Scenes 4 and 5: the lost update, and its cures (2 min)

**Scene 4, part 1.** Both shoppers read 10 and both write 9:

```
  0.00s  A | SELECT units FROM stock WHERE sku = 'P1'   -> 10
  0.00s          B | SELECT units FROM stock WHERE sku = 'P1'   -> 10
  0.00s  A | UPDATE stock SET units = 9 WHERE sku = 'P1'
  0.00s          B | UPDATE stock SET units = 9 WHERE sku = 'P1'   (sent; may have to wait)
  0.51s      W | B (pid 3999) waits for a lock (transactionid), blocked by A
  1.01s  A | COMMIT
  1.01s          B | UPDATE stock SET units = 9 WHERE sku = 'P1'   (finished)
  1.01s          B | (B waited 1.01 s for A's lock)
  1.01s          B | COMMIT
  1.01s      W | two units sold, stock went from 10 to 9
```

B's `UPDATE` waited for A's row lock, exactly as long as A kept its transaction open (the script holds it for 1 second). The watcher saw the wait in `pg_stat_activity`. Then B wrote the 9 it had computed from its old read. Two lamps sold, one taken from the stock: Priya's drifting numbers.

**Part 2**, the same with `UPDATE stock SET units = units - 1 ... RETURNING units` (`RETURNING` sends back the new value): A got 9; B waited, then got **8**. After the wait, READ COMMITTED applied B's update to the newest version.

**Scene 5** shows two cures for a program that must read before it decides. With `SELECT ... FOR UPDATE`, B's *read* waited for A, and then read 9. At REPEATABLE READ, B's update waited and then failed:

```
  2.29s          B | UPDATE stock SET units = 9 WHERE sku = 'P1'   -> ERROR 40001 could not serialize access due to concurrent update
  2.29s          B | ROLLBACK   (nothing of B's transaction is saved)
  2.29s          B | tries the whole transaction again:
  2.29s          B | BEGIN ISOLATION LEVEL REPEATABLE READ
  2.29s          B | SELECT units FROM stock WHERE sku = 'P1'   -> 9
  2.29s          B | UPDATE stock SET units = 8 WHERE sku = 'P1'
```

All three cures end at 8.

### 4. Scenes 6 and 7: write skew and deadlock (2 min)

**Scene 6.** A and B each read the sum of vouchers (80.00), see that 15 more fits into 100, and each insert a voucher for a different order. At REPEATABLE READ both commit, and the watcher counts **110.00** of a budget of 100. At SERIALIZABLE:

```
  0.01s  A | COMMIT
  0.01s          B | COMMIT   -> ERROR 40001 could not serialize access due to read/write dependencies among transactions
  0.01s          B | ROLLBACK
  0.01s          B | tries the whole transaction again:
  0.01s          B | SELECT sum(amount) FROM vouchers   -> 95.00
  0.01s          B | (95.00 + 15 is more than 100: no voucher)
```

No row was written by both, so no lock stopped them; only SERIALIZABLE noticed that each one read what the other wrote.

**Scene 7.** A sells P1 then P2, B sells P2 then P1:

```
  0.00s  A | UPDATE stock SET units = units - 1 WHERE sku = 'P1'
  0.00s          B | UPDATE stock SET units = units - 1 WHERE sku = 'P2'
  0.00s  A | UPDATE stock SET units = units - 1 WHERE sku = 'P2'   (sent; may have to wait)
  0.20s          B | UPDATE stock SET units = units - 1 WHERE sku = 'P1'   (sent; may have to wait)
  0.50s      W | A (pid 3002) waits for a lock (transactionid), blocked by B
  0.50s      W | B (pid 3003) waits for a lock (transactionid), blocked by A
  1.00s  A | UPDATE stock SET units = units - 1 WHERE sku = 'P2'   -> ERROR 40P01 deadlock detected
  1.00s          B | UPDATE stock SET units = units - 1 WHERE sku = 'P1'   (finished)
```

The watcher saw the circle: A blocked by B, B blocked by A. At 1.00 s, when A had waited `deadlock_timeout` (1 second), PostgreSQL checked, found the circle, and stopped A; B went on and committed. In the second part, both sell in the order P1, P2: B waits for A at P1, and there is no deadlock (P1 and P2 both end at 8).

### 5. The race (1 min)

Now four connections sell at the same time, 100 units each of P1, in four ways (read then write; one atomic `UPDATE`; `FOR UPDATE`; REPEATABLE READ with retries), each five times:

```bash
uv run python labs/015-transactions-and-isolation/two_connections.py --race
```

On our server (about 12 seconds; other programs were using the database at the same time):

```
4 connections sell 100 units each (400 sales) of one product,
5 runs per method; the median of the runs, and the lowest and highest:

  method               sales lost            retries              seconds
  read-write        294 (292-297)            0 (0-0)     0.31 (0.31-0.31)
  atomic                  0 (0-0)            0 (0-0)     0.17 (0.07-0.18)
  for-update              0 (0-0)            0 (0-0)     0.47 (0.47-0.52)
  rr-retry                0 (0-0)      836 (776-947)     0.88 (0.81-1.00)
```

(The **median** is the middle value when the five runs are sorted; it is not pulled away by one unusual run.) Over three such commands, the median of sales lost by read-then-write was 282 to 294, and the median retries 836 to 884. Almost three quarters of all sales vanished from the stock. The atomic `UPDATE` was right and fastest; the retries were right and slowest, because four connections fought over one row all the time. The full numbers are in [`results.md`](../../labs/015-transactions-and-isolation/results.md).

Then the tests:

```bash
uv run pytest tests/test_lab_015_isolation.py
```

[`tests/test_lab_015_isolation.py`](../../tests/test_lab_015_isolation.py) checks the helpers without a database (the `BEGIN` command, which errors are retried, that a retry happens only after those errors, the table of what each level prevents), and plays all seven scenes against the database and checks what each one found, in a schema of its own, `lab015_test`, which it deletes at the end. Without a database it skips that last test. 9 tests, about 10 seconds.

**Try it by hand, if you have time:** open two terminals, start `docker exec -it orbit-postgres psql -U orbit -d orbit` in each, and type the commands of a scene yourself, one window for A and one for B. Use a table of your own (`CREATE TABLE my_stock AS SELECT 'P1' AS sku, 10 AS units;`) and delete it afterwards (`DROP TABLE my_stock;`).

### What you built

- A lab that reproduces every isolation problem with two connections, prints what each one sees, and watches the waits: [`labs/015-transactions-and-isolation/two_connections.py`](../../labs/015-transactions-and-isolation/two_connections.py), with its results in [`results.md`](../../labs/015-transactions-and-isolation/results.md)
- A measurement: with read-then-write at READ COMMITTED, about three quarters of 400 sales at the same moment were lost; the atomic `UPDATE` lost none and was the fastest
- Tests: [`tests/test_lab_015_isolation.py`](../../tests/test_lab_015_isolation.py)

**For the assistant:** every program of Orbit that changes stock, money or budgets does it with one atomic `UPDATE` when it can, with `FOR UPDATE` or SERIALIZABLE when it must read first, and retries a transaction after the errors 40001 and 40P01 (the lab's `with_retry()` shows the pattern).

## Quiz after

These questions are about what you ran and saw. Write your answer on the **Your answer** line under each question. Answer all 10 first, and only then check them in [Answers: quiz after](#answers-quiz-after) at the end of this page.

Reminder: a **transaction** is a group of commands done all together or not at all (`BEGIN` ... `COMMIT` or `ROLLBACK`); the **isolation level** says how strongly transactions running at the same time are kept apart; a **snapshot** is the picture of committed data a command or transaction reads from; a **lock** makes a second writer of the same row wait.

**1.** In scene 1, A set the stock to 0 without committing, and B, at READ UNCOMMITTED, read the row. What did B see, and why?

- A. 0, because READ UNCOMMITTED shows changes that are not committed
- B. An error, because the row was locked by A
- C. Nothing: B waited until A rolled back
- D. 10, because in PostgreSQL READ UNCOMMITTED behaves like READ COMMITTED and shows only committed data

**Your answer:**

**2.** In scene 2, B read the stock twice in one transaction while A changed it from 10 to 9 in between. At READ COMMITTED B got 10, then 9; at REPEATABLE READ, 10 and 10. Why the difference?

- A. REPEATABLE READ locks the row, so A had to wait
- B. At READ COMMITTED, A's change was not committed yet the first time
- C. READ COMMITTED takes a new snapshot for every command; REPEATABLE READ takes one snapshot at the first command and keeps it to the end
- D. REPEATABLE READ reads from a copy of the table made at BEGIN

**Your answer:**

**3.** In scene 2, at REPEATABLE READ, B still read `(10, xmin 1018, ctid (0,1))` while the watcher read `(9, xmin 1022, ctid (0,3))`. What does this show? (`xmin` is the transaction that wrote a version of a row; `ctid` is where that version lies in the table's file.)

- A. The table had two rows for P1 by mistake
- B. A's `UPDATE` wrote a new version of the row at a new place; the old version stays for snapshots that still need it (MVCC)
- C. B read from its own cache in Python
- D. The watcher read uncommitted data

**Your answer:**

**4.** In scene 3, B counted the vouchers twice while A added one. At REPEATABLE READ, B counted 2 both times. Which statement is right?

- A. The SQL standard requires REPEATABLE READ to prevent phantom reads
- B. A's insert failed
- C. PostgreSQL's REPEATABLE READ prevents phantom reads, although the SQL standard would allow them at that level
- D. Phantom reads only happen with `DELETE`, never with `INSERT`

**Your answer:**

**5.** In scene 4, part 1, both shoppers read 10 and wrote 9; B's `UPDATE` waited 1.01 s, and the stock ended at 9 after two sales. What happened?

- A. A dirty read: B saw A's uncommitted 9
- B. A deadlock that PostgreSQL resolved by dropping one sale
- C. B's update failed, and only A's sale counted
- D. A lost update: B waited for A's row lock, then wrote the 9 it had computed from its old read, over A's 9

**Your answer:**

**6.** In scene 4, part 2, both ran `UPDATE stock SET units = units - 1`, and the stock ended at 8. Why did this work at the same level?

- A. `units - 1` makes PostgreSQL switch to SERIALIZABLE
- B. After waiting for A's lock, B's update took the newest committed version of the row (9) and subtracted from it
- C. B's update did not have to wait
- D. PostgreSQL merged the two updates into one

**Your answer:**

**7.** In scene 5, at REPEATABLE READ, B's `UPDATE` failed with SQLSTATE 40001 (the five-character code that names an error), "could not serialize access due to concurrent update". What should a program do?

- A. Roll back and run the whole transaction again from BEGIN, reads included, ideally after a short random wait
- B. Send the same `UPDATE` again in the same transaction
- C. Ignore it: the sale was saved anyway
- D. Switch the whole database to READ UNCOMMITTED

**Your answer:**

**8.** In scene 6, A and B each saw 80.00 of a voucher budget of 100 and each gave a voucher of 15. At REPEATABLE READ the total became 110.00; at SERIALIZABLE, B's commit was refused. Why did REPEATABLE READ not stop it?

- A. REPEATABLE READ does not use snapshots for sums
- B. The inserts happened before the reads
- C. A committed too quickly for the database to notice
- D. They wrote different rows, so no row lock or update conflict stopped them; only SERIALIZABLE watches which transaction read what the other one wrote

**Your answer:**

**9.** In scene 7, A waited for B and B for A. What happened, and when?

- A. When A had waited 1 second (`deadlock_timeout`), PostgreSQL checked, found the circle, and stopped A with SQLSTATE 40P01; B went on
- B. Both transactions waited until the script was stopped
- C. PostgreSQL stopped both transactions at once
- D. PostgreSQL noticed the deadlock the moment B's command arrived, and stopped B

**Your answer:**

**10.** In the race, 4 connections sold 400 units. Read-then-write lost about 280 to 295 sales; the atomic `UPDATE` lost none in about 0.18 s; `FOR UPDATE` lost none in about 0.5 s; REPEATABLE READ with retries lost none in about 0.9 s, after more than 800 retries. Which conclusion fits?

- A. Always use REPEATABLE READ with retries: it is the safest
- B. When the change fits into one command, the atomic `UPDATE` is both right and fastest; locks or retries are for when the program must read before it decides
- C. Lost updates are too rare to matter
- D. `FOR UPDATE` is slow, so it should never be used

**Your answer:**

**Done?** Check yourself in [Answers: quiz after](#answers-quiz-after).

## Interview questions

After this iteration you can answer these. Pick two, say your answer out loud in under 2 minutes, then compare with the [model answers](#answers-interview-questions) at the end of this page.

A few words appear in almost every question:

- **Transaction:** a group of database commands done all together or not at all, ended by a **commit** (save) or a **rollback** (throw away).
- **Isolation level:** a setting that says how strongly transactions running at the same time are kept apart.
- **Lock:** a mark that reserves a row for one transaction until it ends; another transaction that wants to change the row waits.

### Data engineering

**1. Explain the isolation levels. What can go wrong at each one?**

*Name the four levels and the problems (dirty, non-repeatable and phantom reads, lost update, write skew). Then say what PostgreSQL does differently from the standard's table.*

**2. What does ACID mean?**

*Four promises of a transaction. Give a shop or bank example for each, and say how a database keeps the D (durability).*

**3. What is a deadlock? How does a database find one, and how do you avoid it?**

*Two transactions each waiting for the other. Think of deadlock_timeout, which one is stopped, the order of locks, and retries.*

**4. Two customers buy the last unit of a product at the same moment. How do you make sure you do not sell it twice?**

*Think of the lost update and its four cures, and of what we measured in the race.*

**5. What is MVCC, and why do readers not block writers in PostgreSQL?**

*Row versions, snapshots, and what it costs (old versions, VACUUM, long transactions).*

**6. You copy data every night from the shop's production database. How do you avoid hurting it, and how do you get a consistent copy?**

*Production database: the one the shop's application writes to all day. Think of locks and long transactions on an OLTP database, a replica, and REPEATABLE READ for one picture of all tables.*

### From the question banks

The folder [questions/](../../questions/) holds three lists of interview questions, with an estimate of how often each one is asked: **AI** (AI engineering), **DE** (data engineering) and **ML** (machine learning engineering). The number is the question's number in its list. This iteration prepares you for the questions below. Ask yourself each one. The last column says where on this page the answer is.

| Bank | Question | Where the answer is |
|---|---|---|
| DE 49 | Explain the isolation levels | [Interview question 1](#answers-interview-questions), [Theory, parts 2 to 4](#2-two-transactions-at-the-same-time-five-things-that-go-wrong), [Practice, steps 2 to 4](#2-scenes-1-to-3-what-each-connection-sees-3-min) |
| DE 67 | Locks and deadlocks in an OLTP source database (the database an application writes to, which a data pipeline reads from) | [Interview questions 3 and 6](#answers-interview-questions), [Theory, parts 5 to 7](#5-locks-and-four-cures-for-the-lost-update), [Practice, step 4](#4-scenes-6-and-7-write-skew-and-deadlock-2-min) |

## Finish

1. Add a row for this iteration to the [progress table](../README.md#progress), with your two quiz scores and the date, for example:

```
| 015 | [Transactions and isolation](phase-01-sql-basics/015-transactions-and-isolation.md) | Lab | 6/10 | 9/10 | 2027-01-09 |
```

2. Add what you measured to the [scoreboard](../../docs/scoreboard.md), with your own numbers from step 5 of the practice (put the next free number in the first column). A row there always says what it was compared with; here, the atomic `UPDATE` against reading and then writing:

```
| N | 015 · Transactions and isolation | 4 connections sell 100 units each of one product at the same time (400 sales), PostgreSQL 19.0, median of 5 runs | atomic UPDATE: 0 sales lost, 0.17 s | read, then write at READ COMMITTED: 294 sales lost, 0.31 s | `uv run python labs/015-transactions-and-isolation/two_connections.py --race` |
```

3. Update the counts in the README (how many iterations you have finished, how ready you are for each interview, how far the next milestone is):

```bash
uv run python scripts/build_roadmap.py
```

4. Save a snapshot of your work in git (the project's history) and upload it. `git status` first: the lab leaves nothing in the database and nothing new in the project folder except what you wrote:

```bash
git status
git add -A
git commit -m "Iteration 015: transactions and isolation"
git push
```

## Answers

Open each part only after you have answered its questions.

### Answers: quiz before

**1. B.** Taught in 'Meet the data: load the shop into Postgres', theory part 6. Inside a transaction, nothing is saved until the commit. A broken connection means no commit, so PostgreSQL throws away every change, the `DROP TABLE` included, and the old tables are still there. This all-or-nothing promise is the A of ACID in this iteration.
*Why not the others:* A: half-done work is exactly what a transaction prevents. C: the deletion of the old tables was part of the same transaction, so it is thrown away too. D: the loader always starts from the beginning; there is nothing to go on from.

**2. D.** Taught in 'Meet the data: load the shop into Postgres', theory part 6. `DROP TABLE` takes the strongest lock on the table, which even a plain `SELECT` must wait for. At the commit, the lock was released, and the count saw the new, complete table. This iteration looks at locks closely.
*Why not the others:* A: PostgreSQL answers many questions at once, one server process per connection. B: counting the orders takes a fraction of a second when nothing is locked. C: the container did not restart; only the tables were rebuilt.

**3. C.** Taught in 'Meet the data: load the shop into Postgres', theory part 6. COPY streams a whole file over the connection in one command; one INSERT per row pays one round trip to the server for each of 1.5 million rows. The load took about 7 seconds of COPY.
*Why not the others:* A: INSERT checks keys like any other write. B: COPY checks every type and every key too; a bad row stops the load. D: INSERT works on every table.

**4. A.** Taught in 'Meet the data: load the shop into Postgres', theory part 6. `numeric(10, 2)` stores decimal numbers exactly, with 2 digits after the point. `double precision` stores the closest binary number, so 0.1 + 0.2 is not exactly 0.3, and sums of many prices drift. The total of all items came out to the cent: 13,591,643.70.
*Why not the others:* B: space is not the reason; for money, exactness wins. C: `double precision` does store decimals, only not exactly. D: the file's format does not decide the type; we chose the type for what the column means.

**5. C.** Taught in 'Meet the data: load the shop into Postgres', theory part 6. `orders.customer_id` is a foreign key to `customers`: the database checks each order's customer while loading, so the customers must already be there. The same holds for items and their orders.
*Why not the others:* A: `geolocation`, the biggest table, comes last, but because nothing points to it, not because of size; `orders` is loaded after the much smaller `sellers` and `products` for its keys. B: the order follows the foreign keys, not the alphabet. D: in the wrong order the load fails with a foreign key error.

**6. B.** Taught in 'Meet the data: load the shop into Postgres', theory part 3. A foreign key must hold for every row. 13 products use the categories `pc_gamer` and `portateis_cozinha_e_preparadores_de_alimentos`, which the translation table does not have, so the database would refuse them. The keys you can enforce are the ones the data really keeps.
*Why not the others:* A: tables of any sizes can be linked. C: `category_translation` has a primary key (the Portuguese name). D: checking a key costs a little time per row, not ten times more.

**7. D.** Taught in 'Meet the data: load the shop into Postgres', theory part 4. A virtual machine runs a whole operating system of its own; a container is a group of normal programs on the server, kept apart by the server's Linux kernel. So it starts in about a second and uses only what its programs use.
*Why not the others:* A: containers do not compress memory. B: containers run big programs too, such as our database. C: our database runs on the main processor; the graphics cards are for the model.

**8. D.** Taught in 'A client that survives errors', theory part 2. The timeout limits how long one attempt may stay silent; the deadline (300 seconds in `ModelClient`) limits everything together. The database has its versions of both: `lock_timeout` and `statement_timeout` limit how long one command may wait or run.
*Why not the others:* A: they limit different things. B: httpx has separate read and write timeouts, but the deadline is something else. C: both count seconds.

**9. C.** Taught in 'A client that survives errors', theory part 3. Each attempt of the outer layer causes up to 4 attempts in the next one: 4 × 4 × 4 = 64 requests for one click, a retry storm. The lesson: retry in one layer only. This iteration retries whole transactions, in one place.
*Why not the others:* A: 4 is one layer alone. B: 12 would be 4 + 4 + 4, as if the layers did not multiply. D: 256 = 4⁴ would need a fourth layer.

**10. A.** Taught in 'A client that survives errors', theory part 6. A semaphore is a counter of free places, like a shop that lets 4 customers in at a time: a task takes a place before its request and gives it back after. The race of this iteration also runs 4 connections at the same time, without a semaphore, all on one row.
*Why not the others:* B: sending each request 4 times would load the server four times more. C: requests are not split. D: giving up after failures is the job of the attempt limit and the deadline.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress).

Now go back up and read the [theory](#theory).

### Answers: quiz after

**1. D.** PostgreSQL accepts `READ UNCOMMITTED` (`SHOW transaction_isolation` answered `read uncommitted`), but it behaves like READ COMMITTED: a reader only sees row versions of committed transactions. A's 0 was never committed (A rolled back), and B read 10. Dirty reads never happen in PostgreSQL.
*Why not the others:* A: that is what the SQL standard allows, and what some other databases do; PostgreSQL does not. B: a plain `SELECT` takes no lock and is not stopped by A's lock. C: readers do not wait for writers in PostgreSQL; B answered at once.

**2. C.** At READ COMMITTED, every command sees what was committed when that command began; A's change was committed between B's two reads, so the second read saw it. At REPEATABLE READ, B's whole transaction reads from the snapshot taken at its first `SELECT`, so it saw 10 to the end.
*Why not the others:* A: REPEATABLE READ takes no lock for reading; A's update went through at once. B: A was in autocommit, so the change was committed immediately, before B's second read. D: nothing is copied; PostgreSQL keeps the old version of the changed row (MVCC), and the snapshot picks it.

**3. B.** An `UPDATE` in PostgreSQL writes a new version of the row (here at `(0,3)`, written by transaction 1022) and keeps the old one (at `(0,1)`, written by 1018) for as long as some snapshot needs it. B's snapshot still needed the old one. Later, VACUUM frees its space.
*Why not the others:* A: the primary key `sku` allows one row per sku; there is one row with two versions. C: B's numbers came from the database; the `xmin` and `ctid` columns prove it. D: A was in autocommit, so 9 was committed.

**4. C.** The SQL standard says REPEATABLE READ must prevent dirty and non-repeatable reads, and allows phantoms. PostgreSQL gives more: its REPEATABLE READ reads everything from one snapshot, and A's new voucher was not in it. The documentation's table says "Allowed, but not in PG".
*Why not the others:* A: the standard allows phantoms at this level. B: A's insert worked: at READ COMMITTED, the same scene counted 3. D: a phantom is any change in the set of rows that match, by insert or delete.

**5. D.** At READ COMMITTED, B's `UPDATE ... SET units = 9` waited for A's row lock. When A committed, B's update went on, and it set the value B had computed from its old read: 9 again. Two sales, one unit less: a lost update. The watcher saw the wait in `pg_stat_activity`.
*Why not the others:* A: B read 10, the committed value; there was no dirty read. B: a deadlock needs two transactions each waiting for the other; here only B waited. C: B's update succeeded; that is the problem.

**6. B.** At READ COMMITTED, an `UPDATE` that waited for another writer applies itself to the newest committed version of the row after the wait, and checks its `WHERE` again. `units - 1` is computed inside the database from that version: 9 - 1 = 8. A value computed earlier in Python cannot be recomputed.
*Why not the others:* A: the level stays READ COMMITTED. C: B waited for A's lock, as in part 1 (A held its transaction open for 1 second). D: they stay two updates; the second follows the first.

**7. A.** 40001 means: nothing of this transaction was saved, and it may succeed when run again with a fresh snapshot. The retry must start at `BEGIN` and read again, because the old read was the problem: scene 5's retry read 9 and wrote 8. A short random wait (backoff with jitter) keeps many retries from colliding again.
*Why not the others:* B: after an error, PostgreSQL refuses every command until `ROLLBACK`, and the old value would be wrong anyway. C: nothing was saved; ignoring it loses the sale. D: READ UNCOMMITTED is READ COMMITTED in PostgreSQL and brings back the lost update.

**8. D.** A wrote one new voucher row, B another. No row was changed by both, so there was no lock to wait for and no "concurrent update" to refuse. The conflict is between a read (the sum) and the other's write (a row that changes the sum). Only SERIALIZABLE tracks such read/write links, and it refused B's commit with 40001. This is write skew.
*Why not the others:* A: REPEATABLE READ uses one snapshot for every read, sums included; that is why both saw 80. B: each transaction read first and inserted afterwards. C: speed was not the reason: REPEATABLE READ has no rule that would refuse this, however slowly it happened.

**9. A.** A started waiting at 0.00 s. When it had waited `deadlock_timeout` (1 second by default), its server process looked for a circle of waits, found A → B → A, and cancelled A's transaction with 40P01 `deadlock detected`. A's locks were released, and B's update finished at once. The documentation warns that which one is stopped must not be relied upon.
*Why not the others:* B: PostgreSQL looks for deadlocks and breaks them; only waits without a circle last forever (unless `lock_timeout` is set). C: stopping one is enough to break the circle. D: PostgreSQL does not check at once, because the check is expensive; it waits 1 second first.

**10. B.** The atomic `UPDATE` lets the database read and write under one lock, with the newest version: no lost sale, and the fewest round trips. `FOR UPDATE` is right too, but each sale waits for the one before. Retries are right, but when everyone fights over the same row, most attempts fail (over 800 retries for 400 sales). They shine when conflicts are rare.
*Why not the others:* A: retries were the slowest here, and they need retry code everywhere. C: almost three quarters of the sales were lost. D: `FOR UPDATE` is the right tool when a program must read before deciding, and only cost about 0.3 s more here.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress) next to your quiz-before score.

Next: the [interview questions](#interview-questions).

### Answers: interview questions

Read these only after you have answered out loud. The words in **bold** are the proper technical terms: use them in a real interview. The plain explanation next to each one is for you, so you understand what you are saying.

#### 1. Explain the isolation levels. What can go wrong at each one?

- **The problems:** a **dirty read** (seeing uncommitted data), a **non-repeatable read** (the same row read twice gives two values), a **phantom read** (the same search gives a different set of rows), a **lost update** (two read-modify-write cycles, the second overwrites the first), and **write skew**, one kind of **serialization anomaly** (two transactions check a rule by reading, each writes a different row, and together they break it).
- **The four levels of the SQL standard,** from weakest to strongest: **READ UNCOMMITTED** allows all of them; **READ COMMITTED** prevents dirty reads; **REPEATABLE READ** also prevents non-repeatable reads; **SERIALIZABLE** prevents everything: the result equals some serial order.
- **PostgreSQL gives more than the standard:** READ UNCOMMITTED behaves like READ COMMITTED (no dirty reads ever, because of MVCC), and REPEATABLE READ prevents phantoms too, because it reads from one **snapshot** taken at the first statement. It also refuses a lost update at REPEATABLE READ with SQLSTATE **40001** ("could not serialize access due to concurrent update"). Write skew still passes at REPEATABLE READ; SERIALIZABLE, implemented as **serializable snapshot isolation**, catches it and aborts one transaction with 40001.
- **READ COMMITTED (the default)** takes a new snapshot per statement; an UPDATE that waited for another writer re-checks the newest row version. So `SET units = units - 1` is safe, but read-then-write of a value computed in the application loses updates.
- **What I measured:** 4 connections, 400 sales at READ COMMITTED with read-then-write lost about 290 of them; an atomic UPDATE lost none.
- **Choosing:** READ COMMITTED plus atomic updates and `SELECT ... FOR UPDATE` for most work; REPEATABLE READ for consistent reports and exports; SERIALIZABLE for rules across rows, always with **retry logic** for 40001.
- **Other databases differ:** MySQL InnoDB defaults to REPEATABLE READ, SQL Server and Oracle to READ COMMITTED; SQL Server's READ UNCOMMITTED really reads dirty data.

#### 2. What does ACID mean?

- **Atomicity:** all statements of a transaction take effect, or none: an order and its payment are saved together, or a crash rolls both back. Our loader rebuilt nine tables in one transaction; a failure left the old ones.
- **Consistency:** every transaction moves the database from one valid state to another: constraints (primary and foreign keys, `NOT NULL`, `CHECK (units >= 0)`) are checked, and a transaction that breaks one is refused. The rules are the ones the designer declares.
- **Isolation:** concurrent transactions do not see each other's intermediate states, to the degree the **isolation level** says.
- **Durability:** after the commit returns, the change survives a crash. PostgreSQL writes it to the **write-ahead log** (WAL) and flushes it to disk before acknowledging the commit, and replays the log after a crash. Replication to another machine protects against losing the disk.
- **Bank example:** move 100 from Ana to Ben: never one half (A), never below zero if that is a rule (C), nobody sees the 100 missing midway (I), a confirmed transfer stays done (D).
- **Beyond one database:** distributed systems often trade some of this for availability (eventual consistency); table formats in data lakes bring ACID to files (a later phase).

#### 3. What is a deadlock? How does a database find one, and how do you avoid it?

- A **deadlock** is a cycle of transactions each waiting for a lock another one holds: A holds row 1 and wants row 2; B holds row 2 and wants row 1. Neither can proceed.
- **Detection in PostgreSQL:** a waiting transaction checks for a cycle after **`deadlock_timeout`** (1 s by default; the check is expensive, so it is not run at once). If it finds one, it aborts one transaction with SQLSTATE **40P01** "deadlock detected", which releases its locks; the other continues. Which one is aborted is not predictable. In my lab, the one that started waiting first was stopped after exactly 1.00 s. The error detail names both processes and the transactions they wait for, and the server log records it.
- **Avoiding them:** acquire locks in a **consistent order** (for example, update rows sorted by primary key; in my lab, the same sales in the order P1, P2 never deadlocked); keep transactions **short**; take the strongest lock you need first (`SELECT ... FOR UPDATE` instead of reading and upgrading later); and never wait for a user or an external call inside a transaction.
- **Handling them:** treat 40P01 like 40001: roll back and **retry the whole transaction**, with backoff and a limit.
- **Finding lock problems:** `pg_stat_activity` (who waits, `wait_event_type = 'Lock'`), `pg_blocking_pids(pid)` (who blocks whom), `pg_locks` (all locks); `log_lock_waits` logs waits longer than `deadlock_timeout`. Set **`lock_timeout`** so that a command does not wait forever, and **`statement_timeout`** as a general safety limit.

#### 4. Two customers buy the last unit of a product at the same moment. How do you make sure you do not sell it twice?

- The danger is a **lost update** (or overselling): both read "1 left", both sell.
- **Best, if the logic fits in one statement:** `UPDATE stock SET units = units - 1 WHERE sku = $1 AND units > 0`, and check the row count: 1 means sold, 0 means sold out. The row lock serializes the two updates, and READ COMMITTED re-checks the condition on the newest version, so the second buyer gets 0 rows. Add `CHECK (units >= 0)` as a safety net.
- **If the application must read first** (complex rules, several tables): **pessimistic locking** with `SELECT ... FOR UPDATE` inside the transaction; the second buyer waits, then sees 0.
- **Or optimistic:** REPEATABLE READ or SERIALIZABLE with retries on 40001, or a **version column** (`UPDATE ... SET version = version + 1 WHERE id = $1 AND version = $2`; 0 rows means someone else won). Good when conflicts are rare or the read and write are far apart in time (a form open for minutes).
- **What I measured:** 4 connections, 400 sales of one product: read-then-write at READ COMMITTED lost about three quarters of them; atomic UPDATE 0 lost in about 0.18 s; `FOR UPDATE` 0 lost in about 0.5 s; REPEATABLE READ with retries 0 lost but 800+ retries and about 0.9 s. Under heavy contention, atomic statements and locks beat optimistic retries.
- **At scale:** a very hot item (a flash sale) can make one row a bottleneck; options are reserving stock in a queue, splitting stock into several rows (buckets), or a fast in-memory counter in front of the database.

#### 5. What is MVCC, and why do readers not block writers in PostgreSQL?

- **MVCC** (multi-version concurrency control): an UPDATE writes a **new version** of the row instead of overwriting it, and marks the old version as replaced; a DELETE marks the version as deleted. Each version records the transaction that created it (`xmin`) and the one that replaced it (`xmax`).
- A reader uses a **snapshot**: the set of transactions committed when it started (per statement at READ COMMITTED, per transaction at REPEATABLE READ and above). It reads only versions visible in that snapshot. So it needs no lock and never waits for a writer, and writers never wait for readers. Writers of the **same row** still wait for each other through row locks.
- In my lab, a REPEATABLE READ transaction read the old version of a row at `ctid (0,1)` while the new version was already at `(0,3)`.
- **Costs:** dead versions accumulate (**bloat**) until **VACUUM** (autovacuum) removes them; a long-running transaction holds back that cleanup for every table; transaction ids wrap around after about 2 billion and must be "frozen" by VACUUM.
- **Compared with locking databases:** systems that implement isolation with shared read locks (SQL Server by default, unless snapshot isolation is turned on) make readers and writers block each other; MVCC trades that for storage and cleanup work.

#### 6. You copy data every night from the shop's production database. How do you avoid hurting it, and how do you get a consistent copy?

- **Consistency:** read all tables inside **one REPEATABLE READ transaction** (or `SERIALIZABLE READ ONLY DEFERRABLE`, which never fails), so that orders, items and payments come from the same moment; otherwise an item can arrive without its order. `pg_dump` works this way. For several parallel readers, PostgreSQL can share one snapshot between connections (`pg_export_snapshot`).
- **Do not hurt production:** in PostgreSQL the reads block no writes, but a long transaction holds back VACUUM (bloat on busy tables) and holds a light lock on every table it touched, so a schema change (`ALTER TABLE`) waits behind it, and every query queues behind the waiting `ALTER`. In lock-based databases a big read can block writers outright.
- **So:** read from a **replica** rather than the primary; extract **incrementally** (only rows changed since last time, by an `updated_at` column or by **change data capture** from the write-ahead log, a later phase) in short transactions; set `statement_timeout` and `lock_timeout` for the job's session; run at quiet hours; limit the number of parallel connections.
- **Watch it:** `pg_stat_activity` for long-running transactions and lock waits, and alert on transactions older than a threshold.
- **Never write** to the source from the pipeline; land the data in a staging area and transform it there.

---

<!-- nav:start -->
**Previous:** [014 · Keys and normal forms](014-keys-and-normal-forms.md) · **Next:** [016 · Indexes and query plans](016-indexes-and-query-plans.md) · [Phase 01: The shop's database](README.md) · [Roadmap](../../ROADMAP.md)

**Next milestone:** *Your first model predicts which orders will arrive late.* (The first model, end to end, in 7 iterations)
<!-- nav:end -->
