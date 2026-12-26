# 088 · Row store or column store?

`DE` · `Evolve` · [Phase 08: The first pipeline](README.md) · 30 minutes

**Goal:** ask PostgreSQL to add up a year of orders and a month of taxi rides, and see that it reads every whole row; ask DuckDB the same on the lake's Parquet files, and see that it reads two columns. Measure both on the small shop and on 7.7 million rides, measure the shop's own kind of work too (find one item, add one item), and then move the pipeline's heavy reports to the faster place while the shop stays where it is. The nightly job now writes Parquet into the lake, a new module answers the reports with DuckDB, and a decision record says why.

**You will learn:** the two kinds of database work, OLTP (many small reads and writes of single rows, such as checkout) and OLAP (few big questions over many rows, such as a monthly report); what a row store and a column store are, and why each one is fast at its own kind of work; how to count what a query reads (pages of PostgreSQL, bytes of DuckDB) and predict it from the width of a row; what DuckDB is (a database that runs inside your program, reads Parquet directly, stores data by column and works on batches of values); why hundreds of tiny files are slow; why PostgreSQL stays for the shop; and where a third kind, the key-value store, fits.

**Words you need first:**

- **Terminal:** the text window where you type commands. All commands on this page run in the project folder, `~/orbit`.
- **uv:** the tool that installs Python and the libraries the project needs; `uv run ...` runs a command with them ('Setup and first LLM call').
- **PostgreSQL (Postgres) and psql:** the database server that holds the shop's tables, loaded in 'Meet the data: load the shop into Postgres'; psql is its tool for typing SQL (the language for asking a database questions).
- **Page:** the 8 kB block in which PostgreSQL stores a table; it always reads whole pages. **EXPLAIN (ANALYZE, BUFFERS)** runs a query and reports its steps, its time and the pages it touched ('Indexes and query plans').
- **Parquet:** a file format that stores a table column by column, with types and compression ('File formats'). Inside, the rows are cut into **row groups**, and the file's **footer** notes the smallest and largest value of every column in every row group, so that a reader can skip groups ('Inside a Parquet file').
- **The lake and partitions:** the folder `data/lake/`, where the nightly pipeline stores what it loads, one folder per day (`day=2018-08-01`), each replaced whole and atomically on every run ('Idempotency: safe to run twice').
- **Median:** the middle of several timings after sorting them, so that one slow run caused by another program does not move it ('How fast is your code?').

> **From Priya, head of the shop:** At the start of every month, finance and Tomás's team run their big reports on the same database that serves our checkout, and that is exactly when shoppers wait. I do not want reports and shoppers fighting over one database any more. Please find out where the heavy reports should run, show me with numbers that they are faster there, and keep the shop itself on the database that is best at serving it.

## How to use this page

Everything for this iteration is on this one page. Work from top to bottom, and do not look at the answers before you have answered.

| Step | What you do | Time |
|---|---|---|
| [Quiz before](#quiz-before) | Answer 10 questions about earlier iterations, then check them | 5 min |
| [Theory](#theory) | Read the ideas behind this iteration | 5 min |
| [Practice](#practice) | Fill the lake with Parquet, ask both databases, run the measurement | 10 min |
| [Quiz after](#quiz-after) | Answer 10 questions about what you did, then check them | 5 min |
| [Interview questions](#interview-questions) | Answer two out loud, then compare with the model answers | 5 min |
| [Finish](#finish) | Write down your scores and what you measured, and save your work | 2 min |
| [Answers](#answers) | All the answers, at the end of the page | |

## Quiz before

All 10 questions come back to what earlier iterations taught. Most are about what this page builds on: the row groups, statistics and types of 'Inside a Parquet file', the formats of 'File formats', the lake of 'Idempotency: safe to run twice', and the parallel scans and partitions of 'Indexes and query plans'. Two go further back, to the row versions of 'Duplicates and upserts' and 'Transactions and isolation'. Each one is marked *review* with the iteration it comes from. Write your answer on the **Your answer** line under each question, or run `uv run python scripts/quiz.py 088` to answer by clicking. Answer all 10 first, and only then check them in [Answers: quiz before](#answers-quiz-before) at the end of this page.

A few words used below: a **row group** is a block of rows inside a Parquet file; **statistics** are the smallest (min) and largest (max) value of a column in a row group, kept in the file's footer; a **partition** is one piece of a dataset stored on its own, such as one day in its own folder.

**1.** *(review: 'Inside a Parquet file')* A reader has the filter "low ≤ pickup time < high" (low included, high not). When may it skip a row group without reading it?

- A. When the group's max is below low, or its min is at or above high: the whole group lies before or after the range
- B. When the group's min is below low
- C. When the group's max is above high
- D. Never: statistics can only say "surely yes"

**Your answer:**

**2.** *(review: 'Inside a Parquet file')* The lake will store prices with the logical type decimal(10, 2). How does Parquet keep the price 12.50 exact?

- A. As the text "12.50"
- B. As a double (a decimal number with a floating point), rounded to the nearest one the computer can hold
- C. As the whole number 1250 together with the scale 2, read back as 1250 ÷ 10² = 12.50
- D. As two whole numbers, 12 and 50

**Your answer:**

**3.** *(review: 'Inside a Parquet file')* A question asks for the rides with "fare = 12.50". That value lies between the min and the max of every row group, so the statistics skip nothing, even if only ten rides match. What can a writer add to each column chunk for such questions?

- A. A Bloom filter: a small bit pattern that answers "surely not here" or "maybe here" for one exact value
- B. A B-tree index inside the file, like PostgreSQL's
- C. A second copy of the column, sorted
- D. Nothing: Parquet cannot help with equality filters

**Your answer:**

**4.** *(review: 'File formats')* That page could give the pieces of a Parquet file to several processes at once, but not the downloaded January file of rides. Why not?

- A. The downloaded file is compressed with gzip, which can only be read from the start
- B. Parquet files can never be read by two processes
- C. The file is too big for one process
- D. The pieces a Parquet file is shared out by are its row groups, and the downloaded file has only one, with all 7,696,617 rides

**Your answer:**

**5.** *(review: 'Idempotency: safe to run twice')* The pipeline takes the day of a partition (`day=2018-08-01`) from the drop's file name, never from the computer's clock. Why?

- A. Reading the clock is slow
- B. So that a run on another day, such as a re-run the next morning or a backfill months later, still writes the day the data is for (the logical date)
- C. Because the clock of the server is in another time zone
- D. So that every run writes a new folder

**Your answer:**

**6.** *(review: 'Idempotency: safe to run twice')* A run writes two files, the good rows and the rejected rows, each one atomically (temporary file, then a rename). What can a crash between the two renames leave?

- A. Two half-written files
- B. The new good rows next to the old rejected rows of that day, until a re-run replaces both; tools such as Delta Lake and Apache Iceberg switch a list of files in one step to avoid this
- C. Nothing at all: two renames are always one step
- D. An empty day folder

**Your answer:**

**7.** *(review: 'Indexes and query plans')* A plan shows `Gather` above `Parallel Seq Scan on geolocation ... loops=3`, with two parallel workers. What happened?

- A. The table was read three times, once per worker, to check the result
- B. Gather sorted the rows before they were counted
- C. PostgreSQL started three separate queries and kept the fastest
- D. Three processes (the two workers, helper processes, and the main one) each read a part of the table's pages; each computed a partial result, and Gather collected them for the final step

**Your answer:**

**8.** *(review: 'Indexes and query plans')* A copy of `orders` is split into one partition per year. Which filter stops the planner from skipping the years that cannot match (partition pruning)?

- A. `WHERE date_trunc('month', order_purchase_timestamp) = '2018-08-01'`: a function on the partition column, instead of a range on the column itself
- B. `WHERE order_purchase_timestamp >= '2018-08-01' AND order_purchase_timestamp < '2018-09-01'`
- C. `WHERE order_purchase_timestamp >= '2018-01-01'`
- D. `WHERE order_purchase_timestamp < '2017-01-01'`

**Your answer:**

**9.** *(review: 'Duplicates and upserts')* Loading a day's batch in which most rows had not changed, an upsert with `WHERE ... IS DISTINCT FROM ...` wrote 8,563 rows and 8.3 MB of WAL (the database's log of changes), against 99,441 rows and 42.4 MB without it. What did that part save?

- A. Nothing: it only makes the query easier to read
- B. It skipped reading the rows that did not change
- C. It did not write the unchanged rows again: in PostgreSQL every written row is a new version of the row, with its own WAL record, even when the values are the same
- D. It deleted the old rows

**Your answer:**

**10.** *(review: 'Transactions and isolation')* Why should a transaction (a group of changes saved together or not at all) in PostgreSQL never stay open for hours?

- A. PostgreSQL closes it after one hour and loses the changes
- B. It keeps its snapshot, so every old version of a row since it began must stay; VACUUM (the cleaning job) cannot free them, tables grow and the database slows down
- C. It locks every table of the database
- D. It uses one processor thread all the time

**Your answer:**

**Done?** Check yourself in [Answers: quiz before](#answers-quiz-before), then come back and read the theory.

## Theory

Two kinds of database work, two ways to lay out a table, and what each one reads for the same question. Then the measurements on the shop and on the rides, DuckDB, why PostgreSQL stays for the shop, the key-value store as a third kind, and what the pipeline does from now on. Every new word is explained the first time it appears.

### 1. Two kinds of work: OLTP and OLAP

'Indexes and query plans' named two kinds of work that meet in every company. This page measures them.

- **OLTP** (online transaction processing): many small questions and changes, each about a few rows, found by their key, with many people at once. "Show order `e481f51c...`", "add this item to the order", "set the status to shipped". Every change is a **transaction** that must be saved whole or not at all ('Transactions and isolation'). Our shop's checkout is OLTP, and so is the PostgreSQL database behind it.
- **OLAP** (online analytical processing): few large questions, each over most of the rows but only a few of the columns, and rarely a change. "Revenue per month of 2017", "trips and money per day of January", "the ten busiest pickup zones". Reports, dashboards and the pipeline's summaries are OLAP.

An everyday picture: a library desk. Lending one book to one reader (find the book by its number, write one line in the loans book) is OLTP. Counting how many books of each subject were lent last year is OLAP: nobody wants to open every loan card one by one for that.

The two kinds want opposite things. OLTP wants to reach one whole row fast and change it safely while others work. OLAP wants to run through one or two columns of millions of rows as fast as possible. The way a database lays out its table decides which of the two it is good at.

### 2. Row store and column store

'File formats' split files into two families: row-based files (CSV, JSON Lines, Avro) write all values of one record, then the next record; columnar files (Parquet, ORC) write all values of one column, then the next column. Databases split the same way, and that page ended by saying this one would measure it.

**A row store** is a database that keeps the values of one row side by side: the whole order, then the next whole order. PostgreSQL is one: a table is a file of **pages** of 8 kB, and each page holds some whole rows (about 116 rows of `geolocation`, about 59 rides). **A column store** keeps the values of one column side by side: all purchase times, then all prices. DuckDB is one, and it reads Parquet files, which are laid out the same way.

The picture of 'File formats' still fits: a school keeps its marks either as **one card per pupil**, with every subject on it (row store), or as **one sheet per subject**, with every pupil's mark on it (column store).

- "Show me Ana's marks" or "Ana joins the school": with cards, take or add one card. With sheets, look in or write on every sheet.
- "What is the average mark in maths?": with sheets, take the maths sheet. With cards, take out every card, although each card has only one mark you need. In a database the cards come in boxes (pages), and a box is always carried whole.

That is the whole difference, and it explains every number on this page.

**What a query reads, as a formula.** For a question that needs a few columns of all rows:

- row store: **bytes read ≈ rows × row width**
- column store: **bytes read ≈ rows × (width of the columns it names) ÷ compression**

Read them out loud: "the row store reads every row at its full width; the column store reads only the columns the question names, and those are compressed." Worked, with the month of rides (theory part 3): PostgreSQL stores a ride in **129 bytes** (19 values and the row's own header), so 7,688,947 rides × 129 bytes ≈ 992 MB; with the free space and headers of its pages, it measured **1,061 MB in 129,576 pages** (about 59 rides per page). The question "trips and money per day" needs two columns, the pickup time (8 bytes) and the amount paid (8 bytes): 7,688,947 × 16 bytes ≈ 123 MB before compression, and in the Parquet file those two column chunks take **22.2 MB and 10.0 MB = 32.2 MB**. DuckDB read **32.3 MB**. 1,061 ÷ 32.3 ≈ **33 times fewer bytes**.

Why is a column so much smaller than its share of the rows? Values of one column look alike (all times, all amounts in dollars), so the encodings and the codec of 'Inside a Parquet file' work well on them: a dictionary for repeated values, runs of equal values, then zstd. A row store mixes a time, a number, a text and another number in every row, and compresses them poorly; PostgreSQL does not compress ordinary short values at all.

What each layout costs is the mirror image:

| | Row store (PostgreSQL) | Column store (Parquet, DuckDB) |
|---|---|---|
| Read one whole row by key | one page, through an index | one piece from every column |
| Add or change one row | write into one page | touch every column; a Parquet file cannot change at all, it is written again |
| Sum one column of all rows | read every page, every column | read that column only, compressed |
| Skip what cannot match | indexes (B-trees), partitions | min and max per row group, partitions (folders) |

### 3. The measurements: the shop and the rides

The script [`labs/088-row-store-or-column-store/measure.py`](../../labs/088-row-store-or-column-store/measure.py) asks both databases the same questions and checks that the answers agree, to the cent. Every time below is a median of 7 runs, and the range is over 3 runs of the whole script; the files were in the operating system's memory cache (its copy of recently read files in memory) unless the line says "cold". Other programs shared the server's 80 processor threads, so the ratios matter more than the milliseconds. The page's commands are in practice step 4, the full output in [results.md](../../labs/088-row-store-or-column-store/results.md).

**The shop: revenue per month of 2017** (50,864 items of 112,650; 7,142,672.43 reais in all). PostgreSQL keeps orders and items in two tables, so its query joins them; the lake keeps one row per item with its order's purchase time already.

| Where | Median | Read |
|---|---|---|
| PostgreSQL, `orders` JOIN `order_items` | 75 to 90 ms | 4,160 pages = 34.1 MB: both tables, every row (144 and 157 bytes a row) |
| DuckDB, the lake: one Parquet file per day | 47 to 56 ms | 5.0 MB from 361 of 616 day files |
| DuckDB, the same rows in one Parquet file | 14 to 22 ms | 0.29 MB |

PostgreSQL read every row of both tables (99,441 orders and 112,650 items), although the question needs three small values per item, and only 45% of the orders are from 2017: there is no index on the purchase time, and an index would not help a question about half of the table anyway ('Indexes and query plans'). DuckDB read 7 times fewer bytes and was only about 1.5 times faster. The reason is the third line: the same rows in **one** file took 14 to 22 ms and 0.29 MB. Opening 361 files, reading 361 footers and planning 361 small reads costs more than the data itself: the **small files problem**. Each day file holds only about 180 rows; its footer and headers weigh more than its two columns. And the whole shop is so small that PostgreSQL answers a year in under a tenth of a second: at this size, either is fine.

**The rides: trips and money per day of January 2019** (7,688,947 rides; $121,758,620.81 paid, the same total as 'Files bigger than memory'). For PostgreSQL the script loads the month into a table, `lab088_rides`, with `COPY` (21 s).

| Where | Median | Read |
|---|---|---|
| PostgreSQL, 2 helper processes (its default) | 837 to 867 ms | 129,576 pages = 1,061 MB |
| PostgreSQL, no helper process | 2,314 to 2,379 ms | the same |
| DuckDB, 80 threads (its default: one per processor thread) | 33 to 34 ms | 32.3 MB of the 103.5 MB file |
| DuckDB, 1 thread | 136 to 144 ms | the same |
| DuckDB, cold: the file dropped from the memory cache first | 47 to 51 ms | the same, from the disk |

With the defaults DuckDB was **25 to 26 times faster**. That is not only threads: with one processor each, PostgreSQL without helpers against DuckDB with one thread, it was still **about 17 times faster**, because it read 33 times fewer bytes and handles them in batches (part 4). The "cold" line is honest about the cache: PostgreSQL's pages came mostly from the operating system's cache too (its own memory, 128 MB, holds only a part of the table), and we cannot empty that cache for the database container without restarting it, which we do not do.

**Where a column store loses its edge.** Asked for all 19 columns of every ride, DuckDB read the whole file, **103.6 MB**, in about 93 ms, three times the 30 ms of the two-column question. A column store is fast for questions that name few columns; `SELECT *` takes that away.

**And it still skips.** The lake's month is sorted by pickup time in row groups of 250,000 rides, as 'Inside a Parquet file' recommended: asked for one day (15 January, 267,146 rides), DuckDB read **2 of 31 row groups, 2.1 MB**, using the min and max of each group. Partitions skip whole files the same way: the 2017 question opened 361 of the 616 day folders, because the filter is on `day`, the column that the folder names carry (partition pruning, 'Indexes and query plans').

### 4. DuckDB: a column-store database inside your program

**DuckDB** is the engine that answered the right-hand side. It was added to `pyproject.toml` (the file that lists the project's libraries) for this phase; `uv sync` installs it. Four things make it what it is:

- **It runs inside your program.** There is no server to start, no port, no password: `import duckdb` and `duckdb.connect()` start it inside the Python process, like the library SQLite, but made for analysis. DuckDB's own page says it "does not run as a separate process but is completely embedded within a host process". A database that can live in memory only (`duckdb.connect()` without a file name) or in one file of its own.
- **It reads files directly.** `read_parquet('data/lake/orders/day=*/orders.parquet', hive_partitioning = true)` treats every matching file as one table, with a column `day` taken from the folder names. CSV files the same way, with `read_csv`. The data stays in the lake; nothing is loaded first.
- **It stores and works by column.** It reads only the columns a query names (**projection**), skips row groups by their statistics and folders by their names (**pushdown** and **pruning**), and keeps its own tables by column too.
- **Vectorized execution.** It does not handle one row at a time, as a row-by-row engine does. It takes a **vector**, a batch of values of one column (2,048 by default, says its documentation), and runs each step over the whole batch in a tight loop, which suits how processors work (the same instruction on many numbers, the data already in the processor's small fast memory). Its threads share the row groups of a file: 31 row groups give up to 31 threads work at once.

What it is **not**: a server for many writers. DuckDB's documentation: in read-write mode "one process can both read and write to the database", and it calls its way of handling conflicts "the best fit for read-intensive analytical database systems". Our reports only read files, so this does not matter for them.

Bigger column stores do the same at another scale: ClickHouse (a column-store server), and cloud **data warehouses** (databases for analysis that a company keeps apart from its live systems) such as BigQuery, Snowflake and Redshift. They are called **OLAP databases**. DuckDB is the one-machine member of that family.

### 5. Why PostgreSQL stays for the shop

The same script measured the shop's own work:

| The shop's work | PostgreSQL | The lake / DuckDB |
|---|---|---|
| Find one item by its key (`order_id`, `order_item_id`) | **0.16 to 0.25 ms**, 4 pages (median of 200 different items) | 69 to 95 ms, 13.8 MB from 616 files |
| Add one item | **0.34 to 0.41 ms**, `INSERT` and `COMMIT` (median of 200) | 1.9 to 2.6 ms in a DuckDB database file; 6.3 to 6.7 ms to rewrite the day's Parquet file (348 rows) |

The row store wins its own game by a factor of about 400 for a lookup:

- **Indexes by key.** PostgreSQL's primary key is a B-tree ('Indexes and query plans'): 3 index pages and 1 table page, and the whole row is in that page. The lake has no index; the ids are random, so every row group's min and max of `order_id` cover almost everything, and DuckDB looked through the `order_id` column of all 616 files.
- **Changing one row.** PostgreSQL writes one new row version into one page and one record into its WAL (the write-ahead log of 'Transactions and isolation'). A Parquet file cannot be changed at all: its footer is written last and lists where everything is ('Inside a Parquet file'), so one more item means writing the day's file again.
- **Transactions with many writers at once.** Checkout, payments and stock change at the same moment from many people; PostgreSQL's transactions and locks keep them correct ('Transactions and isolation'). DuckDB allows one writing process per database file.

So the decision is not "column stores are better". Each layout is better at one kind of work, and a company runs both: the live database for the app (OLTP), and a copy of its data, brought over by a pipeline, for the questions (OLAP). Running the heavy questions on the live database makes both worse: the report reads 34 MB to 1 GB through the same memory and disks that checkout needs, which is Priya's complaint.

### 6. A third kind: the key-value store

A **key-value store** keeps only pairs, "key → value", and answers two questions: "give me the value of this key" and "set the value of this key", usually from memory, in well under a millisecond. It cannot sum a column or join tables; it is the fastest place for one thing found by one exact key. Example: the shopping cart of a visitor, stored under the key `cart:<session id>`, read and written on every click; or the counters that limit how many requests a user may send per second. **Redis** is the best-known one; Orbit builds its own in 'Drill: a key-value store, levels one and two' and moves to Redis in 'From our own store to Redis'.

So, three kinds for three jobs: **row store** for the app's records and transactions (PostgreSQL), **column store** for big questions over few columns (DuckDB, Parquet, warehouses), **key-value store** for the fastest single lookups by key (Redis).

### 7. The change: what the nightly job writes now

**The heavy reporting queries of the pipeline move from PostgreSQL to DuckDB on Parquet files. PostgreSQL keeps serving the shop itself.** In code:

- **Orders.** `orders_pipeline run DROP --parquet` writes, next to the day's `orders.csv`, the same good rows as `orders.parquet`, with types (`order_item_id` as a whole number, the purchase time as a timestamp, prices as decimal(10, 2)), compressed with zstd, atomically with `idempotent.atomic_path` (temporary file in the same folder, then a rename). The file is the same, byte for byte, on every run. A day that already has a Parquet file gets it rewritten by every later run, even without `--parquet`, so the two files of a day never disagree. A run without `--parquet` on a day without one writes exactly what it wrote before this page. `--parquet` with `--mode append` is refused: a Parquet file cannot be added to.
- **The past.** `orders_pipeline backfill START END` (a **backfill**: running the job for days in the past) writes one clean drop per day of the shop's original files into `data/drops/orders_history/` (the shop's real items, without the made-up broken rows) and runs each one with `--parquet`. The whole history: 616 days, 112,650 items, 0 rejected, in about 10 s; run twice, the same checksums.
- **Rides.** `rides_stream run FILE --parquet` adds a step at the end, and `rides_stream to-parquet` turns the month already in the lake into Parquet without running the 100-second job again: `data/lake/rides/month=2019-01/rides.parquet`, sorted by pickup time, in row groups of 250,000 rides (31 groups, about one day each), money as decimal(10, 2), zstd, 103.5 MB, written in about 11 s with a peak of 266 MB.
- **Reports.** The new module [`src/orbit/pipelines/reports.py`](../../src/orbit/pipelines/reports.py) starts DuckDB with three views (saved queries used like tables): `orders` (every day file, plus the column `day`), `rides` (plus `month`) and `zones` (the zone names). Its functions `revenue_by_month`, `rides_by_day` and `top_zones` are the reports, and `profile` says what a query read. The command: `uv run python -m orbit.pipelines.reports revenue 2017` (or `rides-by-day 2019-01`, `top-zones 2019-01`, `sql "..."`), with `--profile`.

The lake after this page:

```
data/lake/orders/day=YYYY-MM-DD/orders.csv          good rows of a day, text (as before)
data/lake/orders/day=YYYY-MM-DD/orders.parquet      the same rows, typed  (NEW: --parquet, backfill)
data/lake/orders_rejected/day=YYYY-MM-DD/orders_rejected.csv
data/lake/rides/rides_2019-01.csv                   good rides, sorted (as before)
data/lake/rides/month=2019-01/rides.parquet         the same rides, typed, 31 row groups (NEW)
data/lake/rides_rejected/rides_rejected_2019-01.csv
```

The CSV files stay: `check-output`, `load-db` and people read them. The price is space (the shop's 616 days: 23.3 MB of CSV, 10.9 MB of Parquet) and a few milliseconds per run. The record of the decision, with the options that lost and what would make us change it, is [docs/decisions/0003](../../docs/decisions/0003-heavy-reports-in-duckdb-on-parquet.md).

### Key terms

| Term | Meaning |
|---|---|
| **OLTP** | Online transaction processing: many small reads and writes of single rows by key, in transactions, by many users at once (checkout) |
| **OLAP** | Online analytical processing: few big questions over most rows but few columns, rarely changing data (reports) |
| **Analytical query** | An OLAP question, such as a sum or a count per month over millions of rows |
| **Row store** | A database that keeps the values of one row side by side, in pages (PostgreSQL); fast to reach or change one whole row |
| **Column store** | A database or file that keeps the values of one column side by side, compressed (Parquet, DuckDB, ClickHouse); fast to scan a few columns |
| **Row width** | The bytes one row takes in a row store (129 for a ride in PostgreSQL); a scan reads rows × row width |
| **Projection** | Reading only the columns a query names |
| **DuckDB** | A column-store database that runs inside your program, reads Parquet and CSV files directly, and works on vectors of values |
| **Vectorized execution** | Running each step of a query over a batch of values of one column (2,048 in DuckDB) instead of one row at a time |
| **Small files problem** | Many tiny files are slow to read: opening each file and reading its footer costs more than its data |
| **Data warehouse / OLAP database** | A database for analysis, kept apart from the live systems, usually a column store (BigQuery, Snowflake, Redshift, ClickHouse) |
| **Key-value store** | A store of "key → value" pairs, usually in memory, for the fastest lookups by one exact key (Redis) |
| **Backfill** | Running a job for days in the past, to fill the lake with them |

### Common mistakes

- Running heavy reports on the live database of the app: the report reads every row through the memory and disks that the shoppers need.
- Calling one layout "better": a column store loses badly at finding or changing one row (69 to 95 ms against 0.16 to 0.25 ms), a row store at summing a column (25 times slower on the rides).
- `SELECT *` on a column store: naming every column takes away its advantage (103.6 MB instead of 32.3 MB).
- Writing one tiny Parquet file per day forever: on the shop, the files cost more than the data (5.0 MB read instead of 0.29 MB). Compact old days into bigger files.
- Comparing a database with a warm cache against one with a cold cache, or 80 threads against one helper, and calling the result a fair race: state the conditions, compare one processor against one too, and prefer ratios.
- Comparing speeds without checking that both answers are the same, to the cent.
- Storing money as a float in the lake: sums of millions of amounts then differ in the last cent from the shop's numeric columns.
- Leaving an old Parquet file next to a newer CSV file of the same day: the reports and the checks would read different data. Our pipeline rewrites the Parquet file whenever the day has one.
- Confusing a "wide-column" store (Cassandra, HBase: rows of many columns, found by key) with a column store: despite the name, it is built for lookups by key, not for scanning a column.

### Read more

- DuckDB, [*Why DuckDB*](https://duckdb.org/why_duckdb): in-process, analytical (OLAP), "columnar-vectorized" execution.
- DuckDB docs, [*Vector*](https://duckdb.org/docs/stable/internals/vector.html) (2,048 values per vector) and [*Concurrency*](https://duckdb.org/docs/stable/connect/concurrency.html) (one writing process).
- DuckDB docs, [*Hive Partitioning*](https://duckdb.org/docs/stable/data/partitioning/hive_partitioning) and [*Reading Parquet files*](https://duckdb.org/docs/stable/data/parquet/overview).
- PostgreSQL docs, [*Database Page Layout*](https://www.postgresql.org/docs/current/storage-page-layout.html): what is inside one 8 kB page, row by row.
- Martin Kleppmann, *Designing Data-Intensive Applications* (O'Reilly, 2017), chapter 3, "Transaction Processing or Analytics?" and "Column-Oriented Storage".
- The paper of this phase: Sergey Melnik and others, [*Dremel: Interactive Analysis of Web-Scale Datasets*](https://research.google/pubs/dremel-interactive-analysis-of-web-scale-datasets-2/) (VLDB 2010): a column store that answers questions over trillions of rows in seconds, the idea behind Parquet.

## Practice

Everything runs in one **terminal** (the text window where you type commands), in the project folder: `cd ~/orbit`. No graphics card and no network are needed; the database container must be running. Steps 1 and 3 write into your lake, `data/lake/` (git-ignored); step 4 creates two tables in the shop's database and removes them at the end.

### 1. Fill the lake with Parquet (2 min)

First the shop's history, with a **backfill** (running the job for days in the past): `backfill` writes one clean **drop** (the day's input file) per day of the shop's original files, and runs each one through the orders pipeline with `--parquet`, so that every day folder gets a Parquet file (a typed, column-by-column file) next to its CSV file. The dates cover every order of the shop. Then the month of rides that 'Files bigger than memory' left in the lake as CSV, turned into Parquet. `check-output` is the data test of 'Test the pipeline', run over every day:

```bash
uv run python -m orbit.pipelines.orders_pipeline backfill 2016-09-01 2018-10-31
uv run python -m orbit.pipelines.rides_stream to-parquet
ls data/lake/orders/day=2017-03-01/ data/lake/rides/month=2019-01/
uv run python -m orbit.pipelines.orders_pipeline check-output
```

What we got (dates and paths shortened):

```
... INFO orbit.pipelines.orders_pipeline backfill done: 2016-09-01 to 2018-10-31 days=616 refused=0 good=112650 rejected=0 seconds=10.0
... INFO orbit.pipelines.rides_stream parquet written: .../data/lake/rides/month=2019-01/rides.parquet rows=7688947 bytes=103505402 seconds=10.2 peak_mb=266
data/lake/orders/day=2017-03-01/:
orders.csv  orders.parquet
data/lake/rides/month=2019-01/:
rides.parquet
... INFO orbit.pipelines.orders_pipeline output check passed: folder=data/lake/orders files=616 problems=0
```

All 112,650 items of the shop, one folder per day, each with its CSV and its Parquet file. If your lake held the days of earlier pages (1 and 2 August 2018), the backfill replaced them with the shop's own history: the same good rows, and an empty file of rejected rows, because the history has no made-up broken ones. Run the backfill again if you like: `idempotent checksums` gives the same fingerprint before and after.

### 2. Ask PostgreSQL: it reads every whole row (2 min)

Open psql (`docker exec -it orbit-postgres psql -U orbit -d orbit`: PostgreSQL's tool, inside the database's container) and ask for the width of a row, then for the revenue per month of 2017 with its plan:

```sql
SELECT (SELECT avg(pg_column_size(o.*))::int FROM orders o)      AS order_row_bytes,
       (SELECT avg(pg_column_size(i.*))::int FROM order_items i) AS item_row_bytes;

EXPLAIN (ANALYZE, BUFFERS)
SELECT to_char(o.order_purchase_timestamp, 'YYYY-MM') AS month, count(*) AS items,
       sum(i.price + i.freight_value) AS revenue
FROM orders o JOIN order_items i USING (order_id)
WHERE o.order_purchase_timestamp >= '2017-01-01' AND o.order_purchase_timestamp < '2018-01-01'
GROUP BY month ORDER BY month;
```

(`pg_column_size(o.*)` is the bytes of one whole row.) What we got, the plan shortened:

```
 order_row_bytes | item_row_bytes
-----------------+----------------
             144 |            157

 GroupAggregate  (actual time=48.988..59.473 rows=12.00 loops=1)
   Buffers: shared hit=4163
   ->  Hash Join  (actual time=16.801..41.824 rows=50864.00 loops=1)
         ->  Seq Scan on order_items i  (actual time=0.005..3.737 rows=112650.00 loops=1)
               Buffers: shared hit=2320
         ->  Hash
               ->  Seq Scan on orders o  (actual time=0.004..9.436 rows=45101.00 loops=1)
                     Filter: ((order_purchase_timestamp >= ...) AND (order_purchase_timestamp < ...))
                     Rows Removed by Filter: 54340
                     Buffers: shared hit=1840
 Execution Time: 59.711 ms
```

Two sequential scans (reading every page from first to last): 2,320 pages of items and 1,840 pages of orders, 4,160 pages × 8,192 bytes = **34.1 MB**, every row at its full width of 144 or 157 bytes, to use a purchase time, an id, a price and a freight per item. 54,340 orders were read only to be thrown away by the filter. Leave psql with `\q`.

### 3. Ask DuckDB the same: it reads two columns (2 min)

The new module's reports. **DuckDB** (the column-store database that runs inside the Python program, theory part 4) reads the lake's Parquet files directly; `--profile` prints what it read (bytes, files, row groups):

```bash
uv run python -m orbit.pipelines.reports revenue 2017 --profile
uv run python -m orbit.pipelines.reports rides-by-day 2019-01 --profile | tail -3
uv run python -m orbit.pipelines.reports top-zones 2019-01 --n 3
```

```
month    items       revenue
-------  -----  ------------
2017-01    955    137,188.49
2017-02  1,951    286,280.62
...
2017-12  6,308    863,547.23
(12 rows in 198.2 ms)
profile: 64.9 ms inside DuckDB, 5,033,302 bytes read, 361 files, row groups 361 of 361

2019-01-31  284,356  4,520,187.55
(31 rows in 59.6 ms)
profile: 38.1 ms inside DuckDB, 32,339,316 bytes read, 1 files, row groups 31 of 31

zone  borough    name                   pickups
----  ---------  ---------------------  -------
 237  Manhattan  Upper East Side South  332,541
 236  Manhattan  Upper East Side North  323,104
 161  Manhattan  Midtown Center         312,644
```

The same twelve months as PostgreSQL's, to the cent. The first query of a new DuckDB connection is slower (198 ms) than the time inside DuckDB (65 ms): it lists the 616 folders and reads the footers first. For the rides, 32.3 MB of a 103.5 MB file; the busiest zone is 237 with 332,541 pickups, as 'Files bigger than memory' counted by hand. Now one day, and every column:

```bash
uv run python -m orbit.pipelines.reports sql "SELECT count(*) AS trips FROM rides WHERE tpep_pickup_datetime >= TIMESTAMP '2019-01-15' AND tpep_pickup_datetime < TIMESTAMP '2019-01-16'" --profile
```

```
  trips
-------
267,146
(1 rows in 22.4 ms)
profile: 14.0 ms inside DuckDB, 2,090,432 bytes read, 1 files, row groups 2 of 31
```

2 of 31 row groups: the sorted month and the statistics of 'Inside a Parquet file' at work inside DuckDB. Open [`src/orbit/pipelines/reports.py`](../../src/orbit/pipelines/reports.py) and read `connect()`: the three views are a few lines of `read_parquet(...)`.

### 4. The measurement, then undo (3 min)

The script of theory part 3. The first run loads the month of rides into the table `lab088_rides` of the shop's database (about 20 s and 1.1 GB), then measures everything (about one more minute):

```bash
uv run python labs/088-row-store-or-column-store/measure.py
```

One of our runs (the tables shortened; all three runs are in [results.md](../../labs/088-row-store-or-column-store/results.md)):

```
Revenue per month of 2017 (50,864 items, 7142672.43 reais; same answers everywhere: True)
PostgreSQL, orders JOIN order_items          76.5  4,160 pages = 34.1 MB
DuckDB, lake: one Parquet file per day       54.4  5.0 MB                 361 files; first query 184 ms
DuckDB, the same rows in one file            14.5  0.29 MB                file 6.0 MB (day files together 10.9 MB)

PostgreSQL table lab088_rides: 7,688,947 rows in 129,576 pages (1061 MB, 129 bytes a row); Parquet file 103.5 MB
Trips and money per day of January 2019 (same answers: True)
PostgreSQL, 2 helper processes                    856  129,576 pages = 1061 MB
PostgreSQL, 0 helper processes                  2,334  129,576 pages
DuckDB, 80 threads                               32.8  32.3 MB                  row groups 31 of 31
DuckDB, 1 thread                                136.4  the same
DuckDB, cold (file dropped from the cache)       51.2  the same                 median of 3
ratios: PostgreSQL / DuckDB = 26x with defaults, 17x on one processor each; bytes 33x

Find one item by its key (order_id, order_item_id)
PostgreSQL, primary-key index      0.252  4 pages  median of 200 different items
DuckDB, lake (616 day files)        95.2  13.8 MB  616 files

Add one item
PostgreSQL: INSERT + COMMIT                               0.34        median of 200
DuckDB database file: INSERT                             2.616        median of 200
lake: rewrite the day's Parquet file (347 + 1 rows)       6.27        with fsync, as the pipeline writes
```

Your milliseconds will differ; the ratios and the bytes should not. Read the script's top: its three parts are the three tables of theory parts 3 and 5. **Undo** what it created: the two tables in the shop's database, and the lab's files:

```bash
docker exec -it orbit-postgres psql -U orbit -d orbit -c "DROP TABLE lab088_rides, lab088_items"
rm -r data/labs/088-row-store-or-column-store
```

### 5. The tests (1 min)

```bash
uv run pytest tests/test_pipelines_reports.py
uv run pytest -q tests/test_pipelines_*.py
```

We got `19 passed` in about 2 s, and every test of the phase passed (164). The new tests write tiny drops and tiny ride files into a temporary folder: the Parquet file has the same rows as the CSV with real types, the same bytes on every run, stays in step after a run without `--parquet`, survives a crash; the backfill writes both files per day and is idempotent; the rides' file keeps its order and cuts row groups of the size asked for; DuckDB's sums equal sums computed by hand, and the day filter opens only the days asked for.

### What you built

- The nightly pipeline writes Parquet into the lake: `orders_pipeline.run(..., parquet=True)` (`run FILE --parquet`), `write_orders_parquet()`, `orders_arrow_schema()`, `history_drops()` and `backfill()` (`backfill START END`); `rides_stream.write_parquet()`, `rides_arrow_schema()`, `parquet_path()`, `run(..., parquet=True)` and the command `to-parquet`
- A reporting module on DuckDB, [`src/orbit/pipelines/reports.py`](../../src/orbit/pipelines/reports.py): `connect()` with the views `orders`, `rides`, `zones`; `revenue_by_month()`, `rides_by_day()`, `top_zones()`, `profile()`, `format_table()`; the command `reports revenue | rides-by-day | top-zones | sql [--profile]`
- The measurement, [`labs/088-row-store-or-column-store/measure.py`](../../labs/088-row-store-or-column-store/measure.py), with its [results](../../labs/088-row-store-or-column-store/results.md)
- 19 tests, [`tests/test_pipelines_reports.py`](../../tests/test_pipelines_reports.py), and the decision record [0003](../../docs/decisions/0003-heavy-reports-in-duckdb-on-parquet.md)

**For the assistant:** public names after this iteration. `orders_pipeline`: `PARQUET_NAME="orders.parquet"`, `HISTORY_DROPS`, `orders_arrow_schema()`, `write_orders_parquet(path, rows, durable=True)`, `run(..., parquet=False)` (an existing day Parquet file is always rewritten; `parquet=True` with `mode="append"` raises ValueError), `RunResult.parquet_path`, `history_drops(start, end, raw, drops)`, `backfill(start, end, lake, raw, drops) -> (results, failed)`, CLI `run FILE --parquet`, `backfill START END [--lake --raw --drops]`, log line "parquet written: PATH rows=N". `rides_stream`: `ROW_GROUP_ROWS=250_000`, `parquet_path(lake, month)`, `rides_arrow_schema()`, `write_parquet(csv_path, out, row_group_rows, durable)`, `run(..., parquet=False)`, `RunResult.parquet_path`, CLI `run --parquet`, `to-parquet [CSV] [--lake --row-group-rows]`. `reports`: `VIEWS`, `REVENUE_SQL`, `RIDES_BY_DAY_SQL`, `TOP_ZONES_SQL`, `connect(lake, zones_file, threads)`, `revenue_by_month(con, year)`, `rides_by_day(con, month)`, `top_zones(con, month, n)`, `profile(con, sql)`, `format_table(columns, rows)`.

## Quiz after

These questions are about what you built and saw. Write your answer on the **Your answer** line under each question. Answer all 10 first, and only then check them in [Answers: quiz after](#answers-quiz-after) at the end of this page.

Reminder: a **row store** keeps the values of one row side by side (PostgreSQL, in **pages** of 8 kB); a **column store** keeps the values of one column side by side (Parquet, DuckDB; a Parquet file is cut into **row groups**, blocks of rows stored column by column); **OLTP** is many small reads and writes of single rows, **OLAP** few big questions over many rows; **DuckDB** is the column-store database that runs inside our Python program.

**1.** Which of these is OLAP work?

- A. A shopper adds an item to the cart
- B. The shop looks up the status of order `e481f51c...` for its customer
- C. Finance asks for the revenue of every month of 2017
- D. A payment is saved together with its order, all or nothing

**Your answer:**

**2.** For "trips and money per day" PostgreSQL read 129,576 pages, 1,061 MB, although the question uses two of the 19 columns. Why?

- A. It had no index on the pickup time
- B. It is a row store: each page holds whole rides of 129 bytes, so reaching two columns of every ride means reading every page, with all 19 columns
- C. The two helper processes read the table twice
- D. PostgreSQL compresses its pages, and had to unpack all of them

**Your answer:**

**3.** DuckDB read 32.3 MB of the 103.5 MB Parquet file for the same question. Where does that number come from?

- A. It read every third row group
- B. It read the whole file and kept a third of it
- C. Its memory cache held the rest
- D. It read only the two column chunks the question names, the pickup time (22.2 MB) and the amount paid (10.0 MB), compressed, in all 31 row groups

**Your answer:**

**4.** On the shop, DuckDB on the 361 day files of 2017 took 47 to 56 ms and read 5.0 MB; the same rows in one file took 14 to 22 ms and read 0.29 MB. Why the difference?

- A. The small files problem: each tiny day file (about 180 rows) has to be found, opened, and its footer and headers read; for 361 files that costs more than the data itself
- B. The one file was in the memory cache and the day files were not
- C. The day files hold more columns
- D. DuckDB reads only one file per thread

**Your answer:**

**5.** Finding one item by its key took PostgreSQL 0.16 to 0.25 ms and 4 pages, and DuckDB on the lake 69 to 95 ms and 13.8 MB. Why?

- A. DuckDB is slow at every kind of query
- B. The lake's files were cold
- C. DuckDB had to start a server first
- D. PostgreSQL finds the key in its primary-key B-tree (3 index pages, 1 table page, the whole row in it); the lake has no index and random ids, so DuckDB looked through the `order_id` column of all 616 files

**Your answer:**

**6.** Adding one item took 0.34 to 0.41 ms in PostgreSQL and 6.3 to 6.7 ms in the lake. Why can the lake not take the shop's writes?

- A. Parquet files are read-only for Python
- B. A Parquet file cannot be changed in place (its footer, written last, lists where everything is), so one more item means writing the day's whole file again; DuckDB also allows one writing process per database file, while checkout has many writers at once
- C. The lake is on a slower disk
- D. The lake has no primary key, so it refuses inserts

**Your answer:**

**7.** With one processor each (PostgreSQL without helpers, DuckDB with 1 thread), DuckDB was still about 17 times faster on the rides. Apart from threads, what makes it faster?

- A. It reads about 33 times fewer bytes (two compressed columns), and runs each step over vectors of 2,048 values of one column instead of one row at a time
- B. It skips 29 of the 31 row groups
- C. It stores the answers of earlier queries
- D. It rounds the amounts to whole dollars

**Your answer:**

**8.** Asked for all 19 columns of every ride, DuckDB read 103.6 MB in about 93 ms, against 32.3 MB and about 30 ms for two columns. What does that show?

- A. The file was damaged
- B. DuckDB reads the whole file for every query
- C. A column store saves by reading only the named columns; a question that names every column reads the whole file and loses most of the advantage
- D. Row groups do not work with many columns

**Your answer:**

**9.** Which job fits a key-value store such as Redis best?

- A. The revenue per month of two years
- B. The shopping cart of a visitor, read and written on every click under the key `cart:<session id>`
- C. A join of orders with their items
- D. Keeping the history of every price change for an audit

**Your answer:**

**10.** After this page, what does the nightly job write for one day of orders run with `--parquet`, and for the month of rides with `--parquet`?

- A. Orders: `day=YYYY-MM-DD/orders.csv` and `orders.parquet` (typed, written atomically) plus the day's rejected rows; rides: `rides_2019-01.csv` and `month=2019-01/rides.parquet` (sorted by pickup time, 31 row groups) plus the rejected rides. The shop's tables in PostgreSQL are not touched
- B. Only Parquet files: the CSV files are gone
- C. The orders go into DuckDB's own database file, the rides stay CSV
- D. The same files as before, and a copy of the shop's tables in DuckDB

**Your answer:**

**Done?** Check yourself in [Answers: quiz after](#answers-quiz-after).

## Interview questions

After this iteration you can answer these. Pick two, say your answer out loud in under 2 minutes, then compare with the [model answers](#answers-interview-questions) at the end of this page.

A few words appear in almost every question:

- **OLTP / OLAP:** many small reads and writes of single rows (an app) / few big questions over many rows (reports).
- **Row store / column store:** a table kept row by row (PostgreSQL) / column by column (Parquet, DuckDB, warehouses).
- **Key-value store:** a store of "key → value" pairs for the fastest lookups by one key (Redis).

### Data engineering

**1. What is the difference between OLTP and OLAP, and between row and column storage?**

*Think of who asks, how many rows and columns one question touches, what each layout reads, and numbers you measured.*

**2. Row store, column store, key-value store, OLAP database: when would you choose each?**

*Think of the shop, the reports and the cart, and of what each one is bad at.*

**3. Why is a column store fast for analytical queries?**

*Think of projection, compression, skipping row groups and partitions, and vectorized execution.*

**4. Why not run the reports on the production database? And why not move the shop to the column store?**

*Think of what a scan costs the shoppers, and of lookups, single-row writes and transactions.*

### Pipelines and design

**5. What is DuckDB, and when would you use it instead of a warehouse or Spark?**

*Think of in-process, reading files directly, one machine, one writer.*

**6. Your lake has thousands of tiny Parquet files and queries are slow. Why, and what do you do?**

*Think of footers, opening files, and compaction.*

### From the question banks

The folder [questions/](../../questions/) holds three lists of interview questions, with an estimate of how often each one is asked: **AI** (AI engineering), **DE** (data engineering) and **ML** (machine learning engineering). The number is the question's number in its list. This iteration prepares you for the questions below. Ask yourself each one. The last column says where on this page the answer is.

| Bank | Question | Where the answer is |
|---|---|---|
| DE 48 | OLTP against OLAP, and row storage against column storage. | [Interview question 1](#answers-interview-questions), [Theory, parts 1 to 3](#1-two-kinds-of-work-oltp-and-olap), [Practice, steps 2 to 4](#2-ask-postgresql-it-reads-every-whole-row-2-min) |
| DE 288 | Row store, column store, key-value store and OLAP database: what each is for. | [Interview question 2](#answers-interview-questions), [Theory, parts 4 to 6](#4-duckdb-a-column-store-database-inside-your-program) |

## Finish

1. Add a row for this iteration to the [progress table](../README.md#progress), with your two quiz scores and the date, for example:

```
| 088 | [Row store or column store?](phase-08-python-pipelines/088-row-store-or-column-store.md) | Evolve | 6/10 | 9/10 | 2027-02-26 |
```

2. Add what you measured to the [scoreboard](../../docs/scoreboard.md), with your own numbers from practice step 4 (put the next free number in the first column):

```
| N | 088 · Row store or column store? | Trips and money per day of January 2019 (7,688,947 rides), median of 7, 3 script runs | DuckDB on Parquet: 33-34 ms, 32.3 MB read (1 thread: 136-144 ms) | PostgreSQL: 837-867 ms, 1,061 MB read (no helpers: 2,314-2,379 ms); one item by key: PostgreSQL 0.16-0.25 ms, DuckDB 69-95 ms | `uv run python labs/088-row-store-or-column-store/measure.py` |
```

3. Update the counts in the README (how many iterations you have finished, how ready you are for each interview, how far the next milestone is):

```bash
uv run python scripts/build_roadmap.py
```

4. Save a snapshot of your work in git (the project's history) and upload it. `git status` first: nothing under `data/` may be in the list (it is in `.gitignore`):

```bash
git status
git add -A
git commit -m "Iteration 088: Row store or column store?"
git push
```

## Answers

Open each part only after you have answered its questions.

### Answers: quiz before

**1. A.** Taught in 'Inside a Parquet file', theory part 5. Skip when the whole group lies before the range (max < low) or after it (min ≥ high). DuckDB uses the same rule on the lake's sorted month: one day read 2 of 31 row groups.
*Why not the others:* B: a group that starts before the range can still reach into it. C: a group that ends after the range can still start inside it. D: statistics say "maybe" or "surely not", never "surely yes"; "surely not" is what allows skipping.

**2. C.** Taught in 'Inside a Parquet file', theory part 7. A decimal is a whole number with a scale: 1250 and scale 2 is exactly 12.50. This page stores every price and every ride's money that way, so DuckDB's sums agree with PostgreSQL's `numeric` to the cent.
*Why not the others:* A: Parquet stores typed values, not text. B: a double cannot hold most decimal fractions exactly, which is why money is not stored as one. D: there is no such encoding.

**3. A.** Taught in 'Inside a Parquet file', theory part 5. A Bloom filter answers "surely not here" for a value that is absent, so the group is skipped even when the value lies inside the min and max. Our day files have no Bloom filters; a lookup by `order_id` in theory part 5 shows what that costs.
*Why not the others:* B: Parquet has no B-tree. C: a sorted copy would double the file and is not part of the format. D: Bloom filters exist for exactly this case.

**4. D.** Taught in 'File formats', theory part 4, and 'Inside a Parquet file', theory part 3. Readers share out a Parquet file by row groups; one row group is one piece. The lake's month now has 31 row groups, so DuckDB's threads share them.
*Why not the others:* A: gzip in Parquet compresses each page on its own; the problem is the single row group. B: many processes can read one file. C: size is not the reason.

**5. B.** Taught in 'Idempotency: safe to run twice', theory part 6. The logical date is the day the data is for. This page's `backfill` depends on it: run on 26 December 2026, it writes `day=2017-03-01` for the drop of 1 March 2017.
*Why not the others:* A: reading the clock is instant. C: the time zone is not the reason; the day of the run is the wrong day. D: that would break idempotency.

**6. B.** Taught in 'Idempotency: safe to run twice', theory part 4. Each file is atomic, the pair is not. This page adds a third file per day, `orders.parquet`, written last, with the same rule: a re-run replaces all of them.
*Why not the others:* A: each file is renamed whole or not at all, never half. C: two renames are two steps. D: the old files stay until a rename replaces them.

**7. D.** Taught in 'Indexes and query plans', theory part 3. The workers split the pages between them, so each page is still read once, and `loops=3` means the scan ran once in each process. This page's month of rides ran the same way: 2 helper processes made PostgreSQL's scan of 1,061 MB about 2.7 times faster than none (837 to 867 ms against 2,314 to 2,379 ms), still far from DuckDB's 33 ms.
*Why not the others:* A: each page is read by one process only. B: Gather collects, it does not sort (Gather Merge keeps an order that the workers already made). C: it is one query split into parts.

**8. A.** Taught in 'Indexes and query plans', theory part 9 and interview answer 4. A function on the partition column hides the range from the planner. DuckDB prunes the lake's day folders the same way: the reports filter on `day` itself, with a range.
*Why not the others:* B: a range on the column itself; only the 2018 partition can match. C: a range too; the 2016 and 2017 partitions are skipped. D: a range; only the 2016 partition is read.

**9. C.** Taught in 'Duplicates and upserts', theory parts 4 and 6. In PostgreSQL an update writes a whole new row version, so unchanged rows written again cost as much as changed ones. It is part of why a row store is good at single-row changes: one row, one new version, one page.
*Why not the others:* A: it changed what was written, five times less WAL. B: every row was still read and compared. D: an upsert never deletes.

**10. B.** Taught in 'Transactions and isolation', theory part 3. An old snapshot pins every row version written since, so VACUUM cannot free them. A long report on the live database holds such a snapshot for its whole run: one more reason to run heavy reports elsewhere.
*Why not the others:* A: PostgreSQL has no such limit by default. C: a reading transaction takes no locks that stop others from writing rows. D: an idle open transaction uses no processor.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress).

Now go back up and read the [theory](#theory).

### Answers: quiz after

**1. C.** Theory part 1. One big question over all the items of a year, using a few columns: OLAP. The other three each touch one order or one row by key, with a change or a lookup that must be safe while others work: OLTP.
*Why not the others:* A: one row written, at once, while others shop: OLTP. B: one order found by its key: OLTP. D: a transaction over two rows: OLTP.

**2. B.** Theory parts 2 and 3. 129 bytes × 7,688,947 rides ≈ 992 MB, plus the pages' own space: 1,061 MB. A row store cannot read two columns without reading the pages they share with the other 17.
*Why not the others:* A: an index would not help a question about every ride. C: the helpers split the pages between them; each page is read once. D: PostgreSQL does not compress short values in its pages.

**3. D.** Theory part 2. The footer says where each column chunk is; DuckDB reads those two, 22.2 MB + 10.0 MB = 32.2 MB (32.3 MB with the footer). All 31 groups, because every day of the month is asked for.
*Why not the others:* A: every group was read ("31 of 31"). B: the bytes read are the bytes counted. C: the count is what DuckDB asked from the file, cache or not.

**4. A.** Theory part 3. 5.0 MB from 361 small files against 0.29 MB from one file with the same rows: the difference is the files' own footers and headers, and the time goes into opening and planning. Old days should be compacted into bigger files.
*Why not the others:* B: both were in the cache. C: they hold the same columns. D: DuckDB reads many files per query.

**5. D.** Theory part 5. A B-tree finds one key in 3 pages; random ids give every row group a min and max that cover almost everything, so statistics skip nothing. About 400 times slower for the lake.
*Why not the others:* A: DuckDB was 25 times faster at the report. B: the files were warm. C: DuckDB has no server; it runs inside the program.

**6. B.** Theory parts 2 and 5. Changing a lake file means rewriting it (6.3 to 6.7 ms for 348 rows with fsync); a database file of DuckDB takes 1.9 to 2.6 ms per insert and one writing process; PostgreSQL writes one row version into one page and handles many writers in transactions.
*Why not the others:* A: Python can write Parquet, but only whole files. C: the same disk holds both. D: a missing key is not the reason.

**7. A.** Theory parts 2 to 4. One processor each, and still 2,314 to 2,379 ms against 136 to 144 ms: fewer bytes to bring in and to decode, and work done on batches of one column at a time.
*Why not the others:* B: that was the one-day question; "per day for the month" read all 31 groups. C: each run is computed again. D: the sums are exact decimals, to the cent.

**8. C.** Theory part 3. The whole file, 103.6 MB, three times the time of two columns. Column stores reward questions that name few columns.
*Why not the others:* A: the answers were right. B: the two-column question read 32.3 MB of 103.5 MB. D: row groups were not the issue; every column of every group was asked for.

**9. B.** Theory part 6. One exact key, read and written all the time, in memory: the job of a key-value store.
*Why not the others:* A: a sum over months is OLAP, for the column store. C: a join needs a relational database. D: an audit history belongs in tables, row store or lake.

**10. A.** Theory part 7. Parquet comes in addition to the CSV files, which `check-output`, `load-db` and people still read; the shop's PostgreSQL tables are not touched by any of it.
*Why not the others:* B: the CSV files stay. C: the reports read Parquet files with DuckDB in memory; no DuckDB database file is part of the product. D: nothing of the shop is copied into DuckDB; DuckDB reads the lake.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress) next to your quiz-before score.

Next: the [interview questions](#interview-questions).

### Answers: interview questions

Read these only after you have answered out loud. The words in **bold** are the proper technical terms: use them in a real interview. The plain explanation next to each one is for you, so you understand what you are saying.

#### 1. What is the difference between OLTP and OLAP, and between row and column storage?

- **OLTP** (online transaction processing): many small operations on single rows found by key, reads and writes mixed, many users at once, each change a **transaction** (all or nothing). Checkout, payments, an order's status. Needs fast lookups (**indexes**), safe concurrent writes, **ACID** (the four promises of a transaction).
- **OLAP** (online analytical processing): few large read-only questions over many rows but few columns: sums, counts, groupings by month or region. Reports and dashboards. Needs fast **scans** of a few columns.
- **Row store** (PostgreSQL, MySQL): the values of a row side by side in pages. One whole row is one page away; one column of all rows means reading every page. Our month of rides: 129 bytes a row, 1,061 MB read for a question about two columns.
- **Column store** (Parquet, DuckDB, ClickHouse, BigQuery, Snowflake): the values of a column side by side, compressed. A question reads only the columns it names (**projection**): 32.3 MB, 33 times fewer bytes, 25 times faster; but one row by key took 69 to 95 ms against 0.16 to 0.25 ms in PostgreSQL, and a single-row write means rewriting a file.
- **So:** OLTP → row store; OLAP → column store; a pipeline brings the data from one to the other.

#### 2. Row store, column store, key-value store, OLAP database: when would you choose each?

- **Row store** (PostgreSQL): the application's records. Single-row reads and writes by key, transactions, constraints, many writers. Ours keeps serving the shop. Bad at scanning a column of millions of rows.
- **Column store** (Parquet files, DuckDB): analytical questions over few columns of many rows, on one machine, over files in a lake. Ours answers the reports. Bad at single-row lookups and updates.
- **OLAP database / data warehouse** (ClickHouse, BigQuery, Snowflake, Redshift): a column store run as a service for many users and much more data, with its own storage, security and SQL. Choose it when the data or the number of people outgrows one machine; it costs a server or a bill per byte read.
- **Key-value store** (Redis, DynamoDB): the fastest get and set by one exact key, usually in memory: sessions, carts, caches, rate-limit counters. No joins, no sums, often limited durability.
- Real systems use several: the shop in PostgreSQL, a pipeline into the lake for DuckDB, Redis for the cart and the cache.

#### 3. Why is a column store fast for analytical queries?

- **Projection:** it reads only the columns named: 2 of 19 columns, 32.3 MB of 103.5 MB.
- **Compression:** the values of one column look alike, so dictionary encoding, runs and a codec shrink them (the two columns: 123 MB of raw values, 32.2 MB in the file). Fewer bytes to read and to keep in memory.
- **Skipping:** min and max per **row group** skip blocks (one day: 2 of 31 row groups, 2.1 MB), **partitions** skip whole files (361 of 616 day folders), when the data is sorted or partitioned by the filtered column.
- **Vectorized execution:** each step runs over a batch of values of one column (2,048 in DuckDB) in a tight loop, which suits modern processors; and row groups give many threads work at once.
- Measured on one processor each: still about 17 times faster than PostgreSQL. With all threads, 25 times.
- Its limits: `SELECT *` reads everything (103.6 MB), single-row lookups have no index, writes rewrite files.

#### 4. Why not run the reports on the production database? And why not move the shop to the column store?

- **Reports on production:** a report scans whole tables (34 MB for a year of the shop, 1 GB for a month of rides) through the same memory, disks and processors that the shoppers need, and a long report holds an old snapshot that stops VACUUM. Checkout slows exactly when reports run. Also the row store is the slow place for them: 25 times slower than DuckDB on the rides.
- So copy the data out, with a pipeline, into a store built for analysis (here Parquet files read by DuckDB; at a bigger size a warehouse), or at least onto a **read replica** (a copy of the database that only answers reads).
- **The shop in a column store:** finding one item took 69 to 95 ms against 0.16 to 0.25 ms; adding one took 6.3 to 6.7 ms (a whole file rewritten) against 0.34 to 0.41 ms; DuckDB allows one writing process. The shop needs indexes by key, single-row writes and transactions with many writers: a row store.
- The price of the split: reports see last night's data, and the pipeline must be kept correct (idempotent, checked).

#### 5. What is DuckDB, and when would you use it instead of a warehouse or Spark?

- **What:** an analytical (OLAP) SQL database that runs **in-process**, inside your program (no server); a column store with **vectorized** execution; reads **Parquet and CSV files directly**, with Hive-style partitions as columns, and pushes filters and column choices down to the files. ACID for its own database file, with one writing process.
- **When:** data that fits one machine (gigabytes to some hundreds of gigabytes), reports and transformations in a pipeline, notebooks, tests. Ours: a year of orders and 7.7 million rides answered in tens of milliseconds, no infrastructure.
- **Warehouse instead:** many users at once, terabytes, access control, a shared catalog, data that many teams use.
- **Spark instead:** data or jobs too big for one machine, spread over a cluster. (Many companies find that most jobs fit DuckDB; the course asks 'Do we need Spark at all?' later.)
- **Not for:** the application's live writes (OLTP).

#### 6. Your lake has thousands of tiny Parquet files and queries are slow. Why, and what do you do?

- **Why:** each file must be listed, opened, and its footer and headers read before any data; each column chunk is tiny, so compression and reading in big blocks do not work. On the shop, 361 day files read 5.0 MB and took 47 to 56 ms; the same rows in one file read 0.29 MB in 14 to 22 ms. On cloud storage every file is also a request that costs time and money.
- **Fix:** **compaction**: rewrite the small files of a closed period into fewer large ones (for example one file per month, row groups of hundreds of thousands to a million rows), atomically. Write bigger batches in the first place; partition by a coarser key (month instead of day) when days are small; sort inside files so statistics still skip.
- Table formats (Iceberg, Delta Lake) have compaction built in ('Housekeeping: small files and old versions').

---

<!-- nav:start -->
**Previous:** [087 · Inside a Parquet file](087-inside-a-parquet-file.md) · **Next:** [089 · pandas, Polars and DuckDB](089-pandas-polars-and-duckdb.md) · [Phase 08: The first pipeline](README.md) · [Roadmap](../../ROADMAP.md)

**Next milestone:** *Your pipeline runs by itself every night.* (Run it every night: cron, in 4 iterations)
<!-- nav:end -->
