# 016 · Indexes and query plans

`DE` · `Lab` · [Phase 01: The shop's database](README.md) · 30 minutes

**Goal:** take a slow query on the shop's biggest table, ask PostgreSQL how it runs it, add an index, and read the plan again: from 8,647 pages read and 31 milliseconds to 4 pages and 0.03 milliseconds. Then find the cases where an index does not help, and measure what an index costs.

**You will learn:** what a query plan is and how to read the output of `EXPLAIN` and `EXPLAIN ANALYZE`; what a page, a sequential scan and an index scan are; how a B-tree finds one row among a million by reading three pages; what a covering index and an index-only scan are; what selectivity is and why the database sometimes refuses to use an index on purpose; the traps that hide an index; how partition pruning and predicate pushdown let a query read less; why analytical databases rarely use B-trees; and what every index costs.

**Words you need first:**

- **Database / table / row / column:** the shop's data lives in PostgreSQL ("Postgres"), a database server, in tables of rows (records) and columns (kinds of values), loaded in 'Meet the data: load the shop into Postgres'.
- **Primary key:** the column (or columns) whose value names exactly one row; PostgreSQL builds an index for it on its own.
- **SQL / query:** SQL is the language for asking a database questions; one question is a query, such as `SELECT count(*) FROM orders;`.
- **psql:** PostgreSQL's own tool for typing SQL, opened with `docker exec -it orbit-postgres psql -U orbit -d orbit` (it runs inside the database's container, the sealed box the database runs in).
- **`ANALYZE`:** the command that makes PostgreSQL read a sample of a table and save statistics about it (how many rows, which values are common). Our loader runs it after every load.
- **Millisecond (ms):** a thousandth of a second.

> **From Olu, engineer on call:** When a shopper types their zip code at checkout, the shop looks up where that zip code is on the map, to estimate the delivery date. At busy hours this one lookup keeps the database busy and checkout feels slow. Please find out why the database is slow at it, make it fast, and tell me what the fix costs, so that I know how to find the next slow query myself.

## How to use this page

Everything for this iteration is on this one page. Work from top to bottom, and do not look at the answers before you have answered.

| Step | What you do | Time |
|---|---|---|
| [Quiz before](#quiz-before) | Answer 10 questions about earlier iterations, then check them | 5 min |
| [Theory](#theory) | Read the ideas behind this iteration | 5 min |
| [Practice](#practice) | Run the lab, read the plans, make the slow query fast by hand | 10 min |
| [Quiz after](#quiz-after) | Answer 10 questions about what you did, then check them | 5 min |
| [Interview questions](#interview-questions) | Answer two out loud, then compare with the model answers | 5 min |
| [Finish](#finish) | Write down your scores and what you measured, and save your work | 2 min |
| [Answers](#answers) | All the answers, at the end of the page | |

## Quiz before

All 10 questions come back to what earlier iterations taught: most of them to the shop's database from 'Meet the data: load the shop into Postgres' (this iteration makes one of its tables fast), and two to measuring and data formats from phase 00. Each one is marked *review* with the iteration it comes from. Write your answer on the **Your answer** line under each question, or run `uv run python scripts/quiz.py 016` to answer by clicking. Answer all 10 first, and only then check them in [Answers: quiz before](#answers-quiz-before) at the end of this page.

A few words used below: a **table** holds rows (records) and columns (kinds of values); a **primary key** is the column whose value names exactly one row; a **foreign key** is a column whose values must exist as the primary key of another table; a **transaction** is a group of changes made all together or not at all.

**1.** *(review: 'Meet the data: load the shop into Postgres')* You declare `order_id` the primary key of `orders`. Besides refusing a second row with the same `order_id`, what does PostgreSQL do on its own?

- A. It sorts the table's rows by `order_id` on disk, once and for all
- B. It copies the table, so that a lost row can be restored
- C. It builds an index: a sorted list of the key's values that points to the rows, so that a new row can be checked quickly
- D. Nothing more: a primary key is only a name for a column

**Your answer:**

**2.** *(review: 'Meet the data: load the shop into Postgres')* Why is there no foreign key from `products` to `category_translation` (the table of English names of the product categories)?

- A. 13 products use two categories that `category_translation` does not list, so the database would refuse those products
- B. Foreign keys only work between tables of the same size
- C. `category_translation` has no primary key
- D. A foreign key would make every query on `products` slower than the data allows

**Your answer:**

**3.** *(review: 'Meet the data: load the shop into Postgres')* The loader fills the tables with `COPY`, not with one `INSERT` (the SQL command that adds a row) per row. Why is `COPY` so much faster?

- A. `COPY` skips the checks of the primary and foreign keys
- B. One `COPY` sends a whole file in one go; one `INSERT` per row would mean 1.5 million commands, each a trip to the server and back
- C. `COPY` compresses the data, `INSERT` does not
- D. `COPY` writes the rows straight into the CSV file instead of the table

**Your answer:**

**4.** *(review: 'Meet the data: load the shop into Postgres')* After the load, the loader runs `ANALYZE`. What does it do?

- A. It checks every row against the keys a second time
- B. It prints a report of the load for the person who started it
- C. It makes the tables smaller by removing empty space
- D. It reads a sample of every table and saves statistics about it (how many rows, which values are common), which PostgreSQL uses to plan queries well

**Your answer:**

**5.** *(review: 'Meet the data: load the shop into Postgres')* The loader drops, creates and fills the nine tables in one transaction. The network fails while `geolocation` is loading. What is in the database afterwards?

- A. Eight full tables and half of `geolocation`
- B. Nine empty tables
- C. Exactly what was there before the run: nothing of the failed run is committed (saved)
- D. Nothing at all: the old tables were already dropped

**Your answer:**

**6.** *(review: 'Meet the data: load the shop into Postgres')* Why does the table `geolocation` (1,000,163 map positions of Brazilian zip code areas) have no primary key?

- A. PostgreSQL does not allow a primary key on a table with more than a million rows
- B. The same zip code area appears again and again with slightly different positions, so no column or group of columns is unique
- C. The loader forgot it, and it should be added
- D. Map positions are decimal numbers, which cannot be keys

**Your answer:**

**7.** *(review: 'Meet the data: load the shop into Postgres')* The prices in `order_items` have the type `numeric(10, 2)`, not `double precision`. Why?

- A. `numeric` takes less space on disk
- B. `numeric` is exact, right for money; `double precision` stores numbers that are only close, and adding up a million prices would drift by a few cents
- C. `double precision` cannot hold numbers with a decimal point
- D. `COPY` cannot load `double precision` columns

**Your answer:**

**8.** *(review: 'Meet the data: load the shop into Postgres')* During a reload, someone sent `SELECT count(*) FROM orders`. It waited 5.5 seconds and then answered 99,441. Why did it wait?

- A. The loader's `DROP TABLE` locks the tables: the reader waits until the loader commits, and then sees the new, complete data
- B. The database was restarting
- C. Counting 99,441 rows always takes about 5 seconds
- D. The reader's computer was busy downloading the data

**Your answer:**

**9.** *(review: 'Serve the model as an API')* Five requests took 3, 9, 4, 120 and 5 ms. What is their **p50**, also called the **median** (the value half of the requests stay under)?

- A. 120 ms
- B. 28.2 ms
- C. 9 ms
- D. 5 ms

**Your answer:**

**10.** *(review: 'Structured output')* What is a **JSON schema**? (JSON is a text format for data with names and values, such as `{"order_id": "OR-12345"}`.)

- A. A program that turns JSON into a table
- B. The fastest way to send JSON over a network
- C. A JSON file that holds a model's weights
- D. A description, itself written in JSON, of what data must look like: which fields, which types, which values are allowed

**Your answer:**

**Done?** Check yourself in [Answers: quiz before](#answers-quiz-before), then come back and read the theory.

## Theory

How the database decides how to answer a query, how to read that decision, and how an index changes it. Every new word is explained the first time it appears. The numbers come from the lab of this page, on our server.

### 1. The planner and the query plan

SQL says **what** you want, not **how** to get it. `SELECT avg(geolocation_lat), avg(geolocation_lng) FROM geolocation WHERE geolocation_zip_code_prefix = '01037'` means "the average position of zip code area 01037". It does not say whether to read the whole table or to look somewhere first. A part of PostgreSQL called the **planner** (or **optimizer**) decides that. It considers several ways, estimates what each one costs, and picks the cheapest.

The chosen way is the **query plan**: a tree of steps, called **nodes**. Each node does one job (read a table, filter rows, add up, sort, join) and passes its rows up to the node above it. A navigation app works the same way: you give the address, and it compares routes and picks the fastest from what it knows about the traffic.

What the planner knows comes from the **statistics** that `ANALYZE` saved: how many rows and pages a table has, how many different values a column holds, which values are common. With wrong statistics it picks a wrong plan, as a navigation app with old traffic data sends you into a jam. ('The query optimizer' looks inside the planner later in the course.)

### 2. Reading a plan: EXPLAIN

`EXPLAIN` in front of a query shows its plan **without running it**, so it answers at once even for a query that would take an hour. Read a plan from the most indented line (the first step) up to the top (the last). With the extra helpers switched off (see part 3), our slow query's plan is:

```
Aggregate  (cost=21149.42..21149.43 rows=1 width=16)
  ->  Seq Scan on geolocation  (cost=0.00..21149.04 rows=76 width=16)
        Filter: (geolocation_zip_code_prefix = '01037'::text)
```

Bottom up: **Seq Scan on geolocation** reads the whole table, row by row; `Filter` is the condition it checks on every row; **Aggregate** computes the two averages from the rows that pass. In the brackets:

- **cost=0.00..21149.04**: the planner's estimate, in its own units, of the work before the first row comes out (start-up cost) and until the last one (total cost). It is not milliseconds.
- **rows=76**: how many rows the planner expects this node to give.
- **width=16**: their average size in bytes (two numbers of 8 bytes).

**Where the cost comes from.** The PostgreSQL documentation gives the formula for a scan of a whole table:

cost = pages × seq_page_cost + rows × cpu_tuple_cost + rows × cpu_operator_cost

Read it out loud: "the pages times the cost of reading one page in order, plus the rows times the cost of handling one row, plus the rows times the cost of one check of the condition". The three costs are settings, by default 1.0, 0.01 and 0.0025: reading a page in order is the unit, and handling a row costs a hundredth of it. Our table has 8,647 pages and 1,000,163 rows:

8,647 × 1.0 + 1,000,163 × 0.01 + 1,000,163 × 0.0025 = 8,647 + 10,001.63 + 2,500.41 = **21,149.04**

exactly the number in the plan. The planner computes such a number for every way it considers, and takes the smallest.

**Estimates can be wrong.** The plan expected 76 rows; there are 26. `ANALYZE` reads a sample of 30,000 rows, and from it guessed 12,433 different zip codes; the real number is 19,015. An estimate off by three times is harmless here. Off by a thousand times, it makes the planner choose a plan that is terrible, and comparing estimated rows with real rows is the first thing to check in a slow query.

### 3. What really happened: EXPLAIN ANALYZE

`EXPLAIN ANALYZE` **runs** the query and writes, next to every estimate, what really happened. `BUFFERS` adds how many pages each node touched. (Since PostgreSQL 18, `ANALYZE` adds the buffers on its own; we write `BUFFERS` anyway so the command also works on older versions.) Our slow query, as our server printed it in psql (a few repeated lines left out):

```
Finalize Aggregate  (cost=14856.57..14856.58 rows=1 width=16) (actual time=37.931..40.393 rows=1.00 loops=1)
  Buffers: shared hit=3367 read=5280
  ->  Gather  (cost=14856.34..14856.55 rows=2 width=64) (actual time=37.758..40.384 rows=3.00 loops=1)
        Workers Planned: 2
        Workers Launched: 2
        ->  Partial Aggregate  (...) (actual time=34.693..34.694 rows=1.00 loops=3)
              ->  Parallel Seq Scan on geolocation  (cost=0.00..13856.18 rows=32 width=16) (actual time=22.211..34.685 rows=8.67 loops=3)
                    Filter: (geolocation_zip_code_prefix = '01037'::text)
                    Rows Removed by Filter: 333379
                    Buffers: shared hit=3367 read=5280
Planning Time: 0.083 ms
Execution Time: 40.419 ms
```

- **Parallel and Gather.** For a big table PostgreSQL splits the scan among **parallel workers**, helper processes that each read a part of the table, here 2 workers plus the main process: 3 processes. **Gather** collects their results, and each process computes a partial average that `Finalize Aggregate` combines. That is why the estimated cost (14,856.58) is lower than in part 2: the work is shared.
- **actual time=22.211..34.685**: milliseconds until the node gave its first row and its last.
- **rows=8.67 loops=3**: the node ran 3 times (once per process), and the rows are an **average per loop**. Multiply: 8.67 × 3 = 26 rows. (PostgreSQL 18 and newer print real rows with two decimals for exactly this reason.)
- **Rows Removed by Filter: 333379**: rows read and thrown away, again per loop: 333,379 × 3 = 1,000,137. The database looked at every row of the table to keep 26.
- **Buffers: shared hit=3367 read=5280**: pages touched. **hit**: found in PostgreSQL's own memory; **read**: asked from the operating system (the program that runs the computer), which may have it in its own memory or must fetch it from disk. 3,367 + 5,280 = 8,647: every page of the table.
- **Planning Time** and **Execution Time**: how long the planner and the run took.

**Use the counts, not only the time.** The time moves with everything else the server does: our median was 31.3 ms (three runs of the lab, each the median of 7), single runs of the lab went from 27 to 39 ms. The rows and pages are the same in every run. "Reads 8,647 pages to return 26 rows" is a fact; "takes 31 ms" is a measurement on one machine at one moment.

**Careful:** `ANALYZE` really runs the statement. `EXPLAIN ANALYZE DELETE FROM orders ...` really deletes. To look at the plan of a change without keeping it, wrap it in a transaction and throw it away: `BEGIN; EXPLAIN ANALYZE DELETE ...; ROLLBACK;`.

### 4. Pages and the sequential scan

PostgreSQL stores a table in **pages** (also called **blocks**) of 8 kB each. It always reads and caches whole pages, never a single row. `geolocation` has 1,000,163 rows in 8,647 pages, about 116 rows per page, 70.8 MB in all.

A **sequential scan** ("Seq Scan") reads every page from the first to the last and checks every row. It is like finding every mention of "Lisbon" in a book by reading the whole book. For a question about most of the rows, that is the right way. For a question about 26 rows out of a million, it is 8,647 pages of work for 11 pages of answer.

### 5. The index, and the B-tree inside it

An **index** is a separate structure, stored next to the table, that holds the values of one or more columns **in sorted order**, each with the address of its row. The address is called the **ctid**: (page number, place on the page). It is the index at the back of a book: "Lisbon: pages 12, 88, 301". Look the word up, go straight to those pages.

```sql
CREATE INDEX lab016_geo_zip ON geolocation (geolocation_zip_code_prefix);
```

This took 0.86 seconds and 7.3 MB on our server. PostgreSQL makes a **B-tree** unless told otherwise: a tree of pages, short and wide.

```
                 root page  (1 page: which inner page covers which range of zip codes)
               /    |    |    \
         inner pages  (4 pages: which leaf page covers which range)
        /   /   ...   \   \
    leaf pages  (882 pages: the zip codes in order, each with its row addresses)
         |
    the table's pages (where the rows are)
```

A **leaf page** holds the values themselves. An **inner page** holds, for each page below it, the smallest value found there, so the search knows which way to go. The **root** is the single page at the top. To find 01037, PostgreSQL reads the root (which says, for example, "01037 is under the first inner page"), that inner page (which names the leaf page), and the leaf, which lists the 26 row addresses: **3 pages** to find any zip code among a million rows. Because one page points to hundreds of pages below it, the tree grows very slowly: a thousand times more rows would add only one or two levels. (We counted the pages of each level with the extension `pageinspect`; 'Pages and B-trees' builds such a tree by hand later in the course.)

Our query with the index, now an **index scan**:

```
Aggregate  (cost=10.15..10.16 rows=1 width=16) (actual time=0.060..0.061 rows=1.00 loops=1)
  Buffers: shared hit=11 read=3
  ->  Index Scan using lab016_geo_zip on geolocation  (cost=0.42..9.76 rows=76 width=16) (actual time=0.036..0.051 rows=26.00 loops=1)
        Index Cond: (geolocation_zip_code_prefix = '01037'::text)
        Index Searches: 1
```

**14 pages instead of 8,647**: 3 pages of the index, then the 11 table pages on which the 26 rows sit. `Index Cond` is the condition the index answered (no row was read and thrown away); `Index Searches: 1` means one trip down the tree. The time fell from 31.3 ms to **0.034 ms**, about 900 times less.

Why only 11 table pages for 26 rows? The Olist file lists the positions sorted by zip code, so the rows of one zip code sit next to each other. PostgreSQL keeps a statistic for this, the **correlation** between a column's order and the order of the rows on disk: 0.99999 for the zip code, almost perfect. Remember it for part 7.

A B-tree serves more than `=`: also `<`, `>`, `BETWEEN` (ranges, because the values are sorted), `ORDER BY` (it can hand the rows out already sorted), and `IS NULL`. It does not help with `LIKE '%sneaker'` (a search for text in the middle: the sorted order starts with the first letters).

### 6. A covering index and the index-only scan

The index scan still visits 11 table pages, because the query wants the latitude and longitude, which only the table has. A **covering index** also stores the columns the query needs, so that the table is not visited at all:

```sql
CREATE INDEX lab016_geo_zip_cover ON geolocation (geolocation_zip_code_prefix)
    INCLUDE (geolocation_lat, geolocation_lng);
```

`INCLUDE` adds the two columns to the leaf pages, without sorting by them. The plan becomes an **index-only scan**:

```
Index Only Scan using lab016_geo_zip_cover on geolocation  (... rows=76 ...) (actual ... rows=26.00 loops=1)
  Index Cond: (geolocation_zip_code_prefix = '01037'::text)
  Heap Fetches: 0
  Buffers: shared hit=4
```

**4 pages**: the root, an inner page and a leaf of the index, plus one page of the **visibility map**. That map needs a sentence. PostgreSQL keeps old versions of changed rows for a while, so that a reader who started earlier still sees the old value ('Transactions and isolation' shows why). An index does not know which versions a reader may see; the table does. The visibility map is a small list, kept next to the table, of the pages on which every row is visible to everyone. For those pages the index-only scan does not need the table. **Heap Fetches: 0** (the **heap** is the table itself) says it never had to go there. `VACUUM`, the cleaning job that also runs on its own in the background, keeps the map up to date; our lab runs it once after building the index.

With all data in memory, 14 pages or 4 pages hardly differ in time (0.034 against 0.032 ms). The difference matters when the table pages are not in memory and each one is a trip to the disk, or when the query returns thousands of rows.

**The price:** the covering index takes **40.6 MB**, more than half of the 70.8 MB table, while the plain index takes 7.3 MB. Part of the reason: a plain B-tree stores a repeated value once with a list of row addresses (**deduplication**; there are only 19,015 different zip codes), and an index with `INCLUDE` columns cannot do that.

### 7. Selectivity: when the index is not worth it

The **selectivity** of a filter is the share of rows it keeps. "Zip code 01037" keeps 26 of 1,000,163 rows, 0.003%: very selective. To see what happens when the share grows, the lab adds an index on the latitude (how far south a place is; Brazil runs from about +5 down to −34) and asks for the positions south of four lines:

| Filter | Share of rows | Plan the planner chose | Pages | Time (median) |
|---|---|---|---|---|
| `geolocation_lat < -32` | 0.21% | Bitmap Index Scan + Bitmap Heap Scan | 34 | 0.32 ms |
| `geolocation_lat < -29` | 4.98% | Bitmap Index Scan + Bitmap Heap Scan | 616 | 7.0 ms |
| `geolocation_lat < -26` | 10.29% | Bitmap Index Scan + Bitmap Heap Scan | 1,221 | 14.3 ms |
| `geolocation_lat < -23` | 46.57% | Parallel Seq Scan (index ignored) | 8,647 | 33.9 ms |
| `geolocation_lat < -23`, index forced | 46.57% | Parallel Index Scan | 437,751 | 84.1 ms |

Three kinds of plan, by share:

- **Few rows: index scan.** Walk the tree, fetch each row. (For 26 rows of one zip code, part 5.)
- **More rows: bitmap scan.** A **Bitmap Index Scan** reads the index and collects the addresses of all matching rows into a **bitmap**, a list with one mark per table page, so the addresses come out **sorted by page**. Then a **Bitmap Heap Scan** reads each marked page once, in the order of the file, and checks the condition again on its rows (`Recheck Cond`). Reading in order is cheaper than jumping around, and no page is read twice.
- **Many rows: sequential scan.** Read everything once, in order.

Why not the index for half of the table? The rows are **not** stored in the order of latitude (its correlation is 0.16, almost none): the index lists the southern positions one by one, and consecutive ones sit on different pages. We forced the index with `SET enable_seqscan = off` and `SET enable_bitmapscan = off` (settings that forbid those plans for one connection; for experiments only). It touched **437,751 pages**, about one page for every row and 50 times the size of the table, because the same pages were fetched again and again; and it took 84.1 ms instead of 33.9. Everything was in memory; from a disk, every one of those fetches could be a separate trip, and the gap would be much larger (we did not measure that).

The planner knows this in advance. Its settings say that reading a page out of order (`random_page_cost`, 4 by default) costs four times reading one in order (`seq_page_cost`, 1), and its statistics give the share of rows and the correlation. A rule of thumb that holds in many databases: an index pays off for a small share of the rows, often a few percent at most; beyond that, reading the whole table wins. Where exactly the line lies depends on the order of the rows on disk, which is why the zip code index works so well.

### 8. When an index cannot be used

An index helps only when the query compares the column **as it is stored**. Our measured trap:

```sql
WHERE geolocation_zip_code_prefix::integer = 1037      -- ::integer turns the text into a number
```

The `::integer` (a **cast**: changing a value's type) must be computed for every row before comparing, and the index holds the text values, sorted as text. The plan fell back to a Parallel Seq Scan: 8,647 pages, 1,000,137 rows thrown away, 34.8 ms. The planner also had no statistics about the converted values, so it guessed 0.5% of the rows (about 5,000, printed as 2,084 per process). Two fixes: compare with the stored type (`= '01037'`), or build an **expression index** on exactly what the query computes, `CREATE INDEX ON geolocation ((geolocation_zip_code_prefix::integer));`, which the planner then used (we checked).

The same trap in other clothes:

- **A function on the column:** `WHERE lower(customer_city) = 'campinas'`, or `WHERE date(order_purchase_timestamp) = '2018-08-01'` (better: `>= '2018-08-01' AND < '2018-08-02'`, which an index on the timestamp can serve).
- **Text that starts with a wildcard:** `LIKE '%01'`. A search for the beginning, `LIKE '010%'`, also skipped our index: in a database whose sorting follows the rules of a language (ours sorts by `en_US`, American English), a B-tree serves such searches only when built with the setting `text_pattern_ops`.
- **An index on several columns** (a **composite index**), such as `(geolocation_state, geolocation_city)`, is sorted by the first column, then by the second inside it, like a phone book by last name and then first name. It serves a filter on the state, or on both, directly. A filter on the city alone used to need the whole index; since PostgreSQL 18, a **skip scan** can jump through it once for every state, if there are few different states. We saw it on our server: `WHERE geolocation_city = 'boa vista'` used the index with 46 searches. With many different values in the first column, the planner prefers reading the table.
- **The other reasons to skip an index on purpose:** too many rows (part 7), a table so small that reading it all is cheaper, and stale statistics that make the planner believe either of these.

### 9. Reading less without an index: pruning and pushdown

An index is one way to read less. Two more come up in every interview about slow queries:

**Partition pruning.** A **partitioned table** is split into parts, called **partitions**, by the value of a column: for example one part per year of orders. When a query filters on that column, the planner skips the parts that cannot hold a match. The lab makes a temporary copy of `orders` split by year (2016: 6 pages, 2017: 821, 2018: 983) and asks for August 2018: the plan reads **only `orders_2018`**, 983 of the 1,810 pages, and finds 6,512 orders. A filter on `order_status` instead reads all three parts, because the status says nothing about the year. Pruning works only through the column the table is split by. ('Partitioning and clustering' uses this on the big tables of a later phase.)

**Predicate pushdown.** A **predicate** is a condition such as `geolocation_zip_code_prefix = '01037'`. **Pushdown** means applying it as early as possible, as close to the data as possible. The lab writes the filter *outside* a query in brackets that groups the whole table by zip code (a query inside a query: 'CTEs, subqueries and views' teaches it):

```sql
SELECT * FROM (SELECT geolocation_zip_code_prefix, avg(geolocation_lat) AS lat
               FROM geolocation GROUP BY geolocation_zip_code_prefix) AS per_zip
WHERE geolocation_zip_code_prefix = '01037';
```

Written like this, it looks as if all 19,015 groups are computed first and 01037 picked afterwards. The planner moved the condition inside, down to the index: Index Only Scan, 4 pages, 0.031 ms. In a data lake (files in cloud storage, read by tools such as Spark or DuckDB), pushdown means the filter goes down to the file reader, which skips whole files and blocks it does not need.

**Why analytical databases rarely use B-trees.** Two kinds of work meet in a company:

- **OLTP** (online transaction processing): many small questions and changes, each about a few rows. "Where is zip code 01037?", "add this order". Our shop's checkout is OLTP. B-tree indexes are made for it.
- **OLAP** (online analytical processing): few large questions about millions of rows. "Revenue per month and state for two years". An index that finds 26 rows does not help a query that needs 40 million.

Analytical databases and file formats (BigQuery, Snowflake, ClickHouse, DuckDB, Parquet files) are built for OLAP. They store each **column** separately and compressed, so a query reads only the columns it names. Instead of B-trees they keep the smallest and largest value of every block of rows (**min/max statistics**, also called **zone maps**), and skip a block whose range cannot match. They sort or partition the data by the columns people filter on, so that the skipping works, which is the same lesson as the correlation in part 5. 'Row store or column store?' measures this against PostgreSQL later in the course.

### 10. What an index costs

An index is not free, and the lab measured three prices:

- **Disk and memory.** Index on the zip code: 7.3 MB. Covering index: 40.6 MB. Index on the latitude: 22.5 MB (almost every value is different, so deduplication saves nothing). Together they would be 70 MB on a table of 70.8 MB, and they compete with the table for the server's memory.
- **Slower writes.** Every `INSERT`, `UPDATE` and `DELETE` must change every index of the table as well. Inserting all 1,000,163 rows into an empty copy of the table took **0.40 s without indexes and 3.98 s with two** (the covering index and the latitude index): about 10 times as long. Loaders of big files therefore often drop the indexes, load, and build them again, which took about a second each here.
- **Building them.** 0.86 s for the zip code index, 0.97 s for the covering one. On a table that is in use, `CREATE INDEX` blocks writes to the table while it builds; `CREATE INDEX CONCURRENTLY` builds without blocking, more slowly.

So: index the columns that selective, frequent queries filter or join on, check with `EXPLAIN` that the index is used, and drop indexes that nothing uses (PostgreSQL counts how often each index is used, in a view called `pg_stat_user_indexes`). One more trap, which the next iterations will meet: PostgreSQL indexes primary keys on its own, but **not foreign keys**. `orders.customer_id` has no index, so "all orders of this customer" reads the whole `orders` table (we checked: Seq Scan).

### 11. A slow query: how to find out why

The interview question of this iteration, as a method:

1. **Find the query.** Which query is slow, how often does it run, and how long does it take in total? PostgreSQL can log every query slower than a limit (the setting `log_min_duration_statement`), and the extension `pg_stat_statements` adds up the time of every kind of query. A query of 30 ms that runs 1,000 times a minute matters more than one of 10 seconds once a day.
2. **Read its plan with `EXPLAIN (ANALYZE, BUFFERS)`**, on real data (a plan on a tiny test table says nothing about production).
3. **Find the expensive node:** the one with the most time or pages. Typical signs: a Seq Scan with a huge `Rows Removed by Filter` (a missing index, or one the query cannot use), estimated rows far from actual rows (stale statistics: run `ANALYZE`), a sort or a join that spills to disk, a loop that runs thousands of times.
4. **Fix one thing:** an index, a query that compares the column as stored, fresh statistics, fewer rows or columns read, a partition filter.
5. **Measure again** with the same command, and compare pages and rows as well as time. Then check what the fix costs (part 10).

### Key terms

| Term | Meaning |
|---|---|
| **Query plan** | The tree of steps (nodes) the database chooses to answer a query: what to read, how, in which order |
| **Planner (optimizer)** | The part of the database that considers ways to run a query, estimates their cost, and picks the cheapest |
| **EXPLAIN** | SQL command that shows the plan of a query without running it, with estimated cost and rows |
| **EXPLAIN ANALYZE** | Runs the query and shows the plan with what really happened: real rows, time, loops; with BUFFERS also pages |
| **Cost** | The planner's estimate of the work of a node, in units where reading one page in order costs 1; not milliseconds |
| **Page (block)** | The 8 kB unit in which PostgreSQL stores, reads and caches a table or an index |
| **Buffers (hit / read)** | Pages a query touched: found in PostgreSQL's memory / asked from the operating system |
| **Sequential scan** | Reading every page of a table, in order, and checking every row |
| **Index** | A separate, sorted structure of a column's values with the address of each row, which finds rows without reading the whole table |
| **B-tree** | PostgreSQL's default kind of index: a short, wide tree of pages (root, inner pages, leaves), about 3 levels for a million rows |
| **Index scan** | A plan step that walks the index and fetches each matching row from the table |
| **Bitmap scan** | Collect the addresses of all matching rows from the index, sort them by page, then read each page once in order |
| **Covering index** | An index that also holds every column a query needs (in PostgreSQL with INCLUDE), so that the table is not visited |
| **Index-only scan** | Answering a query from the index alone; Heap Fetches counts the table visits it could not avoid |
| **Visibility map** | A small list next to a table of the pages whose rows every transaction may see; kept up to date by VACUUM |
| **Selectivity** | The share of a table's rows that a filter keeps; the smaller the share, the more an index helps |
| **Correlation** | How closely the order of a column's values matches the order of the rows on disk, from −1 to 1 |
| **Composite index** | An index on several columns, sorted by the first, then by the second inside it |
| **Skip scan** | Using a composite index without a filter on its first column, by searching it once for each value of that column (PostgreSQL 18 and newer) |
| **Expression index** | An index on a computed value, such as zip_code::integer, for queries that filter on exactly that expression |
| **Parallel workers / Gather** | Helper processes that each scan part of a table / the plan step that collects their results |
| **Partition pruning** | Skipping the parts of a partitioned table that cannot hold a match, because the filter is on the column the table is split by |
| **Predicate pushdown** | Applying a filter as early and as close to the data as possible, such as inside a query in brackets or in the file reader |
| **OLTP / OLAP** | Many small reads and writes of a few rows each / few large analytical queries over millions of rows |
| **Zone map (min/max statistics)** | The smallest and largest value of each block of rows, which lets analytical databases skip blocks |

### Common mistakes

- Reading only the time of a plan. Compare rows and pages too: they do not change with the load of the server.
- Running `EXPLAIN ANALYZE` on an `UPDATE` or `DELETE` outside a transaction that is rolled back: it really changes the data.
- Trusting a plan made on a small test table. The planner chooses differently for 100 rows and for a million.
- Forgetting the loops: `rows=8.67 loops=3` means 26 rows in total.
- Wrapping an indexed column in a function or a cast (`lower(city)`, `zip::integer`, `date(timestamp)`), so the index cannot be used.
- Expecting an index to help a query that keeps a large share of the rows.
- Adding an index for every column "just in case": each one slows down every write and takes space.
- Assuming foreign keys are indexed. PostgreSQL indexes primary keys only.
- Not running `ANALYZE` after a big change of the data, so that the planner works from old statistics.
- Building an index on a busy production table with plain `CREATE INDEX`, which blocks writes until it is done.
- Forcing plans with `enable_seqscan = off` in production. These settings are for experiments.

### Read more

- PostgreSQL docs, [*Using EXPLAIN*](https://www.postgresql.org/docs/current/using-explain.html): every field of a plan, with the cost formula of part 2, and [*EXPLAIN*](https://www.postgresql.org/docs/current/sql-explain.html): its options.
- PostgreSQL docs, [*Indexes*](https://www.postgresql.org/docs/current/indexes.html), above all [*Multicolumn Indexes*](https://www.postgresql.org/docs/current/indexes-multicolumn.html) (with skip scan) and [*Index-Only Scans and Covering Indexes*](https://www.postgresql.org/docs/current/indexes-index-only-scans.html).
- PostgreSQL docs, [*Table Partitioning*](https://www.postgresql.org/docs/current/ddl-partitioning.html), with partition pruning.
- Markus Winand, [*Use The Index, Luke*](https://use-the-index-luke.com/): a free book about indexes for people who write SQL, with the traps of part 8.

## Practice

Everything runs in the project folder, `cd ~/orbit`, with the database container running (`docker compose -f infra/docker-compose.yml ps` should say `healthy`). No graphics card is needed. The lab works on the main database, `orbit`, but leaves it as it was: every index it creates is named `lab016_...` and dropped at the end.

### 1. Run the lab, and read the script while it runs (2 min)

```bash
uv run python labs/016-indexes-and-query-plans/plans.py
```

[`labs/016-indexes-and-query-plans/plans.py`](../../labs/016-indexes-and-query-plans/plans.py) is the experiment: open it while it runs (about 25 seconds). The top lists its seven parts and the words it uses. It connects with `connect()` from 'Meet the data: load the shop into Postgres', and asks for every plan as **JSON** (a text format for data that Python reads as dictionaries) with `EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON)`; three small functions, `walk()`, `shape()` and `facts()`, pull the plan's steps, rows and pages out of it. Every timing is a **median** (the middle value after sorting) of 5 or 7 runs, because other programs share the server.

Our first run printed (the full output of three runs is in [`results.md`](../../labs/016-indexes-and-query-plans/results.md)):

```
=== Part 1: the table and the plan (EXPLAIN, nothing is run) ===
  geolocation: 1,000,163 rows in 8,647 pages of 8 kB (70.8 MB)
  plan: Aggregate > Parallel Seq Scan, total cost 14,856.58
  without parallel helpers: Seq Scan, cost 21,149.04, estimated rows 76; the formula gives 21,149.04

=== Part 2: before (no index on the zip code) ===
  zip 01037: Aggregate > Parallel Seq Scan
      rows 26 (estimated 32 per process, 3 processes), rows removed by filter 1,000,137, pages 8,647, ...
      time 36.328 ms (median of 7, 34.763 to 38.840)
  100 different zip codes from Python: 31.91 ms per query (median)

=== Part 3: with an index, then with a covering index ===
  CREATE INDEX lab016_geo_zip: 0.85 s (median of 3), 7.3 MB
  with the index: Aggregate > Index Scan (lab016_geo_zip)
      rows 26 (estimated 76), rows removed by filter 0, pages 14, ... time 0.034 ms (median of 7, ...)
  the 26 rows of zip 01037 sit on 11 table pages; the other 3 pages are the index's
  100 different zip codes from Python: 0.25 ms per query (median)
  CREATE INDEX lab016_geo_zip_cover: 0.97 s, 40.6 MB
  with the covering index: Aggregate > Index Only Scan (lab016_geo_zip_cover)
      rows 26 (estimated 76), rows removed by filter 0, pages 4, heap fetches 0, time 0.032 ms ...
  pages: 8,647 -> 14 -> 4; time: 1,135 times faster with the covering index
```

(On your first run the table may show 8,648 pages: the `VACUUM` of part 3 removes an empty page at the end.)

### 2. Read the before and the after (2 min)

Compare the two lines of part 2 and part 3 that matter to Olu:

- **In the database:** 8,647 pages and 1,000,137 rows thrown away, against 14 pages and none; 31.3 ms against 0.034 ms (medians of three runs). About 900 times less time; 600 times fewer pages.
- **From the app's side** (`lookups()`: 100 different zip codes, each sent from Python as the checkout would, timed with a stopwatch in Python): 30.5 ms against 0.25 ms per query, about 120 times. Why not 900? The 0.25 ms are mostly the trip from Python to the database and back, through **psycopg** (the library that lets Python talk to PostgreSQL); the database's own part is 0.03 ms. An index cannot make that trip shorter. The checkout now waits a quarter of a millisecond instead of thirty, and the database does a thousandth of the work for each lookup.

Then look at the rest of the output: part 4 (the cast, and the filter outside brackets), part 5 (the table of selectivity in theory part 7), part 6 (partition pruning reads only `orders_2018`), part 7 (sizes, and inserts 10 times slower with indexes). Every number of the theory comes from here.

### 3. By hand, in psql (4 min)

Now the same experiment, typed by you. [`labs/016-indexes-and-query-plans/by_hand.sql`](../../labs/016-indexes-and-query-plans/by_hand.sql) holds the five steps with comments. Open **psql** (PostgreSQL's tool for typing SQL, inside the container) and paste them one at a time:

```bash
docker exec -it orbit-postgres psql -U orbit -d orbit
```

```sql
\timing on

EXPLAIN
SELECT avg(geolocation_lat), avg(geolocation_lng) FROM geolocation
WHERE geolocation_zip_code_prefix = '01037';

EXPLAIN (ANALYZE, BUFFERS)
SELECT avg(geolocation_lat), avg(geolocation_lng) FROM geolocation
WHERE geolocation_zip_code_prefix = '01037';

CREATE INDEX lab016_geo_zip ON geolocation (geolocation_zip_code_prefix);

EXPLAIN (ANALYZE, BUFFERS)
SELECT avg(geolocation_lat), avg(geolocation_lng) FROM geolocation
WHERE geolocation_zip_code_prefix = '01037';

EXPLAIN
SELECT avg(geolocation_lat), avg(geolocation_lng) FROM geolocation
WHERE geolocation_zip_code_prefix::integer = 1037;

DROP INDEX lab016_geo_zip;
```

(`\timing on` is a psql command that prints how long each command took.) For each plan, find: the node at the bottom (Parallel Seq Scan or Index Scan), `rows` estimated and actual (remember the loops), `Rows Removed by Filter`, `Buffers`, and `Execution Time`. Our server printed the plans shown in theory parts 2, 3 and 5; `CREATE INDEX` took 840 ms. Your times will differ a little; the rows and pages should not.

The last line, `DROP INDEX`, removes the index again: the shop's database is as it was. (If you keep an index for your own experiments, know that reloading the shop with `uv run python -m orbit.data.shop_db` deletes it, together with the tables it was built on.) Leave psql with `\q`. To run the whole file at once instead: `docker exec -i orbit-postgres psql -U orbit -d orbit < labs/016-indexes-and-query-plans/by_hand.sql`.

### 4. The tests (1 min)

```bash
uv run pytest tests/test_lab_016_plans.py
```

[`tests/test_lab_016_plans.py`](../../tests/test_lab_016_plans.py) needs no database: it feeds the lab's functions plans written by hand in the shape PostgreSQL gives, and checks that `facts()` multiplies the rows of a parallel scan by its loops (8.67 × 3 = 26), that the cost formula gives exactly the 21,149.04 the planner printed, and that every index the lab creates is named `lab016_` so that the clean-up finds it. 7 tests.

### 5. One more question to the planner (1 min)

Back in psql, ask for the plan of "all orders of one customer":

```sql
EXPLAIN SELECT order_id FROM orders WHERE customer_id = '9ef432eb6251297304e76186b10a928d';
```

A Seq Scan on `orders`: `customer_id` is a foreign key, and PostgreSQL does not index foreign keys on its own. Every page of `orders` is read to find one order. Do not fix it now; it is the kind of thing you will now notice in every plan you read.

### What you built

- A lab that makes a slow query fast and measures every step, then shows when an index does not help and what it costs: [`labs/016-indexes-and-query-plans/plans.py`](../../labs/016-indexes-and-query-plans/plans.py), with the output of three runs in [`results.md`](../../labs/016-indexes-and-query-plans/results.md)
- The same experiment in SQL, to type in psql: [`labs/016-indexes-and-query-plans/by_hand.sql`](../../labs/016-indexes-and-query-plans/by_hand.sql)
- Tests that need no database: [`tests/test_lab_016_plans.py`](../../tests/test_lab_016_plans.py)
- The shop's database is unchanged: the lab drops its indexes, and its two extra tables are temporary

**For the assistant:** before adding an index to the shop's tables, run the query with `EXPLAIN (ANALYZE, BUFFERS)` and keep the before and after numbers. Indexes on the shop's tables are deleted by every reload of `orbit.data.shop_db`.

## Quiz after

These questions are about what you ran and saw. Write your answer on the **Your answer** line under each question. Answer all 10 first, and only then check them in [Answers: quiz after](#answers-quiz-after) at the end of this page.

Reminder: a **query plan** is the list of steps the database chooses to answer a query, shown by `EXPLAIN` (`EXPLAIN ANALYZE` also runs it and reports what happened); a **page** is the 8 kB block in which PostgreSQL stores a table; an **index** is a sorted list of a column's values with the address of each row, kept as a **B-tree** (a short, wide tree of pages).

**1.** Before the index, the plan of our query said `rows=8.67 loops=3`, `Rows Removed by Filter: 333379` and `Buffers: shared hit=3367 read=5280`. What does that tell you?

- A. Three processes read every one of the table's 8,647 pages and threw away 1,000,137 rows to keep 26
- B. The query returned 8.67 rows, a rounding error of the database
- C. 333,379 rows were deleted from the table while the query ran
- D. The query read 5,280 pages from disk and skipped the other 3,367

**Your answer:**

**2.** You want to see why `DELETE FROM orders WHERE order_status = 'canceled'` is slow, without losing the orders. What do you run?

- A. `EXPLAIN ANALYZE DELETE ...`: ANALYZE only plans the query, it never runs it
- B. Nothing can show the plan of a `DELETE`
- C. `BEGIN; EXPLAIN ANALYZE DELETE ...; ROLLBACK;`, because ANALYZE really runs the statement, and the rollback throws its changes away
- D. `EXPLAIN ANALYZE DELETE ...` on a Sunday, when nobody uses the shop

**Your answer:**

**3.** With the index on the zip code, the query touched 14 pages. Where do they come from?

- A. 14 random pages that PostgreSQL samples to estimate the average
- B. One page per zip code between 01000 and 01037
- C. The 14 pages of the index, which holds the averages already computed
- D. 3 pages of the index (the root, an inner page, a leaf) and the 11 table pages on which the 26 rows sit, close together because the file is sorted by zip code

**Your answer:**

**4.** With the covering index (`INCLUDE (geolocation_lat, geolocation_lng)`), the plan said `Index Only Scan`, `Heap Fetches: 0` and 4 pages. Why did the table's pages drop out?

- A. The covering index keeps a copy of the whole table
- B. The index itself holds the latitude and longitude the query needs, and the visibility map (the list of table pages whose rows every reader may see) covered those pages, so the table was never visited
- C. The query result was taken from a cache of earlier answers
- D. `Heap Fetches: 0` means the query found no rows

**Your answer:**

**5.** For `geolocation_lat < -23` (46.57% of the rows) the planner ignored the index and read the whole table, in 33.9 ms. Forced to use the index, the query touched 437,751 pages and took 84.1 ms. Why?

- A. The index on the latitude was broken and had to be rebuilt
- B. Forcing a plan always makes queries slower, whatever the plan
- C. The index had not been analyzed yet
- D. The filter keeps almost half the rows, which are scattered over the table in no particular order, so the index fetches page after page again and again; reading all 8,647 pages once, in order, is cheaper

**Your answer:**

**6.** `WHERE geolocation_zip_code_prefix::integer = 1037` read the whole table, although the index on the zip code existed. Why?

- A. The index holds the zip codes as text, sorted as text; the cast must be computed for every row first, so the index cannot find 1037. Compare with `'01037'`, or build an index on the expression itself
- B. Numbers can never be compared with an index
- C. 1037 is not a valid zip code
- D. The cast makes PostgreSQL drop the index

**Your answer:**

**7.** Without parallel helpers, the plan of the slow query had `cost=0.00..21149.04`. What is 21,149.04?

- A. The milliseconds the query will take
- B. The bytes the query will read
- C. An estimate in the planner's own units, where reading one page in order costs 1: 8,647 pages × 1.0 + 1,000,163 rows × 0.01 + 1,000,163 checks × 0.0025
- D. The number of rows the query will look at

**Your answer:**

**8.** The temporary copy of `orders` was split into one partition (a separate part of the table) per year. Asked for August 2018, the plan read only `orders_2018` (983 of 1,810 pages). Asked for canceled orders, it read all three. Why?

- A. Canceled orders are spread over the years, so the query is slower by accident
- B. The plan for August 2018 used an index on the date
- C. The 2016 and 2017 partitions were empty during the second query
- D. Partition pruning: the planner can skip a partition only when the filter is on the column the table is split by (the purchase date), and the status says nothing about the year

**Your answer:**

**9.** What did the lab measure as the price of indexes?

- A. Nothing: an index only makes things faster
- B. Indexes slow down reading, but speed up writing
- C. Space (40.6 MB for the covering index, on a 70.8 MB table) and slower writes: inserting 1,000,163 rows took 3.98 s with two indexes instead of 0.40 s
- D. Indexes need their own server

**Your answer:**

**10.** In the database, the lookup went from 31.3 ms to 0.034 ms (about 900 times less). From Python, 100 lookups went from 30.5 ms to 0.25 ms per query (about 120 times). Why the smaller gain in Python?

- A. Python is slower than SQL, so it hides the index
- B. The Python time also includes the trip to the database and back through psycopg (the library Python uses to talk to PostgreSQL), most of the 0.25 ms, which no index can shorten
- C. The 100 zip codes from Python had no index
- D. The Python measurement is wrong, because it used a median

**Your answer:**

**Done?** Check yourself in [Answers: quiz after](#answers-quiz-after).

## Interview questions

After this iteration you can answer these. Pick two, say your answer out loud in under 2 minutes, then compare with the [model answers](#answers-interview-questions) at the end of this page.

A few words appear in almost every question:

- **Query plan:** the steps a database chooses to answer a query (which tables to read, how, in which order), shown by `EXPLAIN`; `EXPLAIN ANALYZE` also runs the query and shows what really happened.
- **Index:** a separate, sorted structure of a column's values with the address of each row, usually a **B-tree** (a short, wide tree of pages), that finds rows without reading the whole table.
- **Scan:** reading a table, either all of it (sequential scan) or through an index (index scan).

### Data engineering

**1. A query is slow. How do you find out why?**

*Think of how you find which query, how you read its plan, which signs in the plan point to the problem, and how you prove the fix worked.*

**2. What is an index, and how does a B-tree find a row? What is a covering index?**

*Think of the book's index, the root, inner and leaf pages, the three pages for a million rows, and what INCLUDE adds.*

**3. You added an index, but the database does not use it. Why might that be?**

*Think of the share of rows the query keeps, functions and casts on the column, the order of columns in a composite index, small tables, and stale statistics.*

**4. What are partition pruning and predicate pushdown?**

*Think of skipping whole parts of a table split by date, and of moving a filter as close to the data as possible: inside a query, or into the reader of a file.*

**5. Why do analytical warehouses rarely use B-tree indexes?**

*Think of OLTP (many small questions about a few rows) and OLAP (few big questions about millions of rows), of storing columns separately, and of the smallest and largest value per block.*

**6. What does an index cost? When would you not add one?**

*Think of disk space, every write that must update every index, building on a busy table, and indexes nobody uses.*

### From the question banks

The folder [questions/](../../questions/) holds three lists of interview questions, with an estimate of how often each one is asked: **AI** (AI engineering), **DE** (data engineering) and **ML** (machine learning engineering). The number is the question's number in its list. This iteration prepares you for the questions below. Ask yourself each one. The last column says where on this page the answer is.

| Bank | Question | Where the answer is |
|---|---|---|
| DE 16 | A query is slow: how do you use EXPLAIN to find out why, and what are partition pruning and predicate pushdown? | [Interview questions 1 and 4](#answers-interview-questions), [Theory, parts 2, 3, 9 and 11](#2-reading-a-plan-explain), [Practice, steps 1 to 3](#1-run-the-lab-and-read-the-script-while-it-runs-2-min) |
| DE 36 | Indexes: how does a B-tree work, what is a covering index, and why do analytical (OLAP) databases do without them? | [Interview questions 2 and 5](#answers-interview-questions), [Theory, parts 5, 6 and 9](#5-the-index-and-the-b-tree-inside-it) |

## Finish

1. Add a row for this iteration to the [progress table](../README.md#progress), with your two quiz scores and the date, for example:

```
| 016 | [Indexes and query plans](phase-01-sql-basics/016-indexes-and-query-plans.md) | Lab | 6/10 | 9/10 | 2027-01-10 |
```

2. Add what you measured to the [scoreboard](../../docs/scoreboard.md), with your own numbers from step 1 of the practice (put the next free number in the first column):

```
| N | 016 · Indexes and query plans | Lookup of one zip code area in geolocation (1,000,163 rows), with a covering B-tree index | 4 pages, 0.032 ms in the database, 0.24 ms from Python | no index: 8,647 pages, 31.3 ms in the database, 30.5 ms from Python | `uv run python labs/016-indexes-and-query-plans/plans.py` |
```

3. Update the counts in the README (how many iterations you have finished, how ready you are for each interview, how far the next milestone is):

```bash
uv run python scripts/build_roadmap.py
```

4. Save a snapshot of your work in git (the project's history) and upload it:

```bash
git status
git add -A
git commit -m "Iteration 016: indexes and query plans"
git push
```

## Answers

Open each part only after you have answered its questions.

### Answers: quiz before

**1. C.** Taught in 'Meet the data: load the shop into Postgres', theory part 3. For every primary key PostgreSQL builds an index, a sorted list of the key's values with the address of each row, so that it can check in a moment whether a new `order_id` is already taken. `\d orders` shows it as `"orders_pkey" PRIMARY KEY, btree (order_id)`. This iteration looks inside such indexes and builds its own.
*Why not the others:* A: the rows stay in the order they were loaded; only the index is sorted. B: a primary key copies nothing; backups are a separate job. D: the key is enforced, and the index is real: 46 MB of the database's 200 MB are such indexes.

**2. A.** Taught in 'Meet the data: load the shop into Postgres', theory part 3. A foreign key makes the database refuse a row whose value does not exist in the other table. 13 products use `pc_gamer` and `portateis_cozinha_e_preparadores_de_alimentos`, which `category_translation` does not list, so the load would fail. The keys you can enforce are the ones the data really keeps.
*Why not the others:* B: table sizes do not matter to a foreign key. C: `category_translation` has a primary key (the Portuguese name). D: a foreign key is checked when rows are written, not when they are read.

**3. B.** Taught in 'Meet the data: load the shop into Postgres', theory part 6. `COPY` streams a whole file over one connection in one command. One `INSERT` per row means 1.5 million commands, each a round trip to the server. The whole load took about 9 seconds.
*Why not the others:* A: `COPY` checks every type and key while loading; a bad row stops the load. C: compression has nothing to do with it. D: `COPY ... FROM` reads the file into the table, not the other way round.

**4. D.** Taught in 'Meet the data: load the shop into Postgres', theory part 6. `ANALYZE` reads a sample of each table and saves statistics about it: number of rows and pages, common values, number of different values. The planner uses them to choose how to run each query, which is the subject of this iteration.
*Why not the others:* A: keys are checked when rows are written. B: the loader prints its own report; `ANALYZE` prints nothing. C: removing empty space is the job of `VACUUM`.

**5. C.** Taught in 'Meet the data: load the shop into Postgres', theory part 6. Everything happens in one transaction, which ends with a commit only after all nine tables are loaded and checked. A failure before that rolls everything back, the drops included, so the old tables are still there.
*Why not the others:* A: a transaction is all or nothing; half a table is never saved. B: the empty new tables were never committed either. D: the drops are part of the same transaction, and are rolled back with the rest.

**6. B.** Taught in 'Meet the data: load the shop into Postgres', theory part 3. A primary key must be unique in every row. In `geolocation` the same zip code area appears again and again (19,015 different codes in 1,000,163 rows), with slightly different positions, and 261,831 rows are exact copies of another row. That is also why it is the table of this iteration: finding one zip code without an index means reading all of it.
*Why not the others:* A: tables of any size can have primary keys. C: it was left out on purpose, because nothing in the data is unique. D: decimal numbers can be keys, but here they are not unique either.

**7. B.** Taught in 'Meet the data: load the shop into Postgres', theory part 6. `numeric(10, 2)` stores exact decimal numbers with 2 digits after the point, so `sum(price)` gives 13,591,643.70 to the cent. `double precision` stores close approximations, and the small errors add up.
*Why not the others:* A: `numeric` usually takes more space, not less. C: `double precision` holds decimals, only not exactly. D: `COPY` loads both; the map positions in `geolocation` are `double precision`.

**8. A.** Taught in 'Meet the data: load the shop into Postgres', theory part 6. `DROP TABLE` takes a lock on the tables, held until the loader's transaction ends. The reader waits, and after the commit it sees the complete new data. Nobody ever sees half a load.
*Why not the others:* B: the database ran the whole time. C: counting 99,441 rows takes milliseconds when nothing blocks it. D: the reader waited for the database, not for its own computer.

**9. D.** Taught in 'Serve the model as an API', theory part 6. Sort the values: 3, 4, 5, 9, 120. The median is the middle one, **5 ms**: half of the requests are faster, half slower. The one slow request (120 ms) does not move it, which is why this lab gives medians: other programs on the server make single runs slow now and then.
*Why not the others:* A: 120 ms is the slowest request, the maximum. B: 28.2 ms is the average, (3 + 9 + 4 + 120 + 5) ÷ 5, pulled up by the one slow request. C: 9 ms is the fourth of the five sorted values.

**10. D.** Taught in 'Structured output', theory part 2. A schema describes what data must look like; a JSON schema does it in JSON, in a standard that many tools understand, and our server used it to force the model's answers into shape. In this iteration the database hands us its plans as JSON, and the lab reads them with Python.
*Why not the others:* A: a schema describes data; it does not convert it. B: it says nothing about speed. C: model weights are stored in binary files, not in a schema.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress).

Now go back up and read the [theory](#theory).

### Answers: quiz after

**1. A.** The node ran in 3 processes (`loops=3`), and its numbers are averages per loop: 8.67 × 3 = 26 rows kept, 333,379 × 3 = 1,000,137 rows thrown away. The buffers add up to 3,367 + 5,280 = 8,647, every page of the table: a sequential scan.
*Why not the others:* B: real rows are printed as averages per loop, with decimals; multiplied by the loops they give whole rows. C: a SELECT deletes nothing; "removed by filter" means read and not kept. D: "hit" pages were in PostgreSQL's memory and "read" pages came from the operating system; both were touched.

**2. C.** `EXPLAIN ANALYZE` really runs the statement, as the PostgreSQL documentation warns, and it would delete the orders. Inside a transaction that ends with `ROLLBACK`, you get the real plan with real numbers, and the deletion is thrown away.
*Why not the others:* A: that is plain `EXPLAIN`; ANALYZE runs the query. B: EXPLAIN works on `INSERT`, `UPDATE`, `DELETE` and `MERGE` too. D: the orders would be gone on Sunday too.

**3. D.** A B-tree of a million rows has three levels here: the root, one of 4 inner pages, and one of 882 leaf pages, which lists the addresses of the 26 rows. Those rows sit on 11 table pages (the lab counted them), close together because the file is sorted by zip code: 3 + 11 = 14.
*Why not the others:* A: PostgreSQL samples only during `ANALYZE`; a query reads what it needs. B: the index goes straight to 01037; it does not walk through the codes before it. C: a B-tree stores values and row addresses, not computed averages.

**4. B.** `INCLUDE` put the two columns into the leaf pages, so the index alone has everything the query asks for. The visibility map (kept up to date by `VACUUM`) said every row on those pages is visible to everyone, so there was no need to check the table: `Heap Fetches: 0`. The 4 pages are three of the index and one of the visibility map.
*Why not the others:* A: it holds three columns, not all five, and it is a sorted B-tree, not a copy. C: PostgreSQL does not keep a cache of answers; it reran the query each time. D: the query found its 26 rows; heap fetches count visits to the table.

**5. D.** The latitude's correlation with the order on disk is 0.16: neighbours in the index are far apart in the table. For 465,795 rows the index scan fetched about one page per row, 437,751 page visits, 50 times the table's size. A sequential scan reads 8,647 pages once, in order. The planner saw this in advance from its statistics and its settings (a page out of order costs 4, in order 1).
*Why not the others:* A: the same index served the smaller shares well (34 pages for 0.21% of the rows). B: forcing the index for 0.21% of the rows would be fast; it is the share that decides. C: an index needs no `ANALYZE` of its own; the table's statistics were fresh.

**6. A.** The index is sorted by the text values ('01037', '01038', ...). `zip::integer = 1037` asks about a computed value that the index does not hold, so PostgreSQL computes the cast for every row: 8,647 pages, 34.8 ms. Writing `= '01037'` uses the index; so does an expression index on `(geolocation_zip_code_prefix::integer)`, which we tried.
*Why not the others:* B: an index on a number column serves numbers fine; the mismatch between the index and the expression is the problem. C: 1037 is the same zip code, without its leading zero. D: the index still exists; it is only of no use for this condition.

**7. C.** The cost is the planner's estimate in arbitrary units, where reading one page in order (`seq_page_cost`) is 1.0, handling a row (`cpu_tuple_cost`) 0.01 and checking a condition (`cpu_operator_cost`) 0.0025: 8,647 + 10,001.63 + 2,500.41 = 21,149.04. It is used to compare plans, not to predict time.
*Why not the others:* A: the query took about 31 ms; the cost is not in milliseconds. B: the table has 70.8 MB, nothing like 21,149 bytes. D: the plan looks at 1,000,163 rows; the cost is a weighted sum of pages and rows.

**8. D.** The copy is split by the purchase date. A filter on that date lets the planner prove that 2016 and 2017 hold no August 2018 orders, and skip them. A filter on the status cannot rule out any year, so all three parts are read.
*Why not the others:* A: the second query was not slow by accident; it had no way to skip anything. B: the temporary copy had no index; the planner skipped whole partitions. C: all three partitions were full during both queries.

**9. C.** The covering index took 40.6 MB, more than half the table, and the three indexes together about as much as the table. Inserting a million rows into a copy took 0.40 s with no index and 3.98 s with two: every row must also go into every index.
*Why not the others:* A: indexes cost space and write time. B: the other way round: they speed up the reads that use them and slow down every write. D: an index lives in the same database, next to its table.

**10. B.** The stopwatch in Python measures the whole trip: send the query through psycopg, let the database run it, get the answer back. The database's part fell to 0.03 ms; the trip itself is about 0.2 ms and does not depend on the index. Still, each checkout now waits a quarter of a millisecond instead of 30, and the database does a tiny fraction of the work.
*Why not the others:* A: the query runs in the database either way; Python only sends it and waits. C: they were queries on the same table with the same index. D: the median is the right measure here; it hides the occasional slow run caused by other programs.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress) next to your quiz-before score.

Next: the [interview questions](#interview-questions).

### Answers: interview questions

Read these only after you have answered out loud. The words in **bold** are the proper technical terms: use them in a real interview. The plain explanation next to each one is for you, so you understand what you are saying.

#### 1. A query is slow. How do you find out why?

- **First, which query and how much it matters.** Use the database's own records: `pg_stat_statements` (total and average time per kind of query) or the **slow query log** (`log_min_duration_statement`). Look at total time, not only the slowest single run: a 30 ms query run a thousand times a minute costs more than a 10 s report once a day. Ask what "slow" means (a target in milliseconds) and whether it got slower recently (more data, a new release, a changed plan).
- **Read the real plan:** `EXPLAIN (ANALYZE, BUFFERS)` on production-like data. In a `DELETE` or `UPDATE`, inside `BEGIN ... ROLLBACK`.
- **Find the expensive node** and look for the usual signs:
  - a **Seq Scan** with a huge `Rows Removed by Filter`: a missing index, or one the query cannot use (a function or a cast on the column, a type mismatch, `LIKE '%...'`);
  - **estimated rows far from actual rows**: stale or missing statistics (`ANALYZE`), or correlated columns the planner treats as independent;
  - a **nested loop** (a join that, for every row of one table, looks up the other) that runs thousands of times, a hash or sort that **spills to disk** (not enough working memory), a join that multiplies rows;
  - many pages **read** rather than **hit**: the data does not fit in memory.
- **Fix one thing at a time:** an index that matches the filter, rewriting the condition so it uses the stored type, `ANALYZE`, selecting fewer columns or rows, a partition filter, a pre-computed table for a heavy report.
- **Measure again** with the same command and compare pages and rows as well as time. Our example: a lookup of one zip code read 8,647 pages to return 26 rows (31 ms); with a covering index it read 4 pages (0.03 ms).
- **Check the price:** the index's size and its cost on writes, and whether other queries changed plan.
- In a warehouse or Spark, the same steps with their tools: the query profile, bytes scanned, partitions and files skipped (**pruning**), whether filters reached the reader (**pushdown**), and skew between workers.

#### 2. What is an index, and how does a B-tree find a row? What is a covering index?

- An **index** is a separate structure holding a column's values in sorted order with each row's address, like the index at the back of a book. It trades space and write speed for fast reads.
- A **B-tree** is a balanced tree of fixed-size pages (8 kB in PostgreSQL). Leaf pages hold the sorted keys with row addresses; inner pages hold the boundaries that tell the search which page below to visit; one root page on top. Each page points to hundreds of pages below it, so the tree is very shallow: our index of 1,000,163 rows has 1 root, 4 inner pages and 882 leaves, and any lookup reads 3 index pages. All leaves are at the same depth, so every lookup costs the same.
- Because keys are sorted, a B-tree serves equality, ranges (`<`, `BETWEEN`), `ORDER BY` and searches for the start of a text (in a database with language-aware sorting, only when built with `text_pattern_ops`).
- An **index scan** walks the tree and then fetches each row from the table (11 table pages for our 26 rows). A **covering index** also stores the other columns the query needs (in PostgreSQL `INCLUDE (...)`; in other databases by adding them as key columns), so the database answers with an **index-only scan** and skips the table. In PostgreSQL that needs the **visibility map** to be current (`VACUUM`); `Heap Fetches` in the plan shows how often it still went to the table. Our lookup: 14 pages with a plain index, 4 with a covering one.
- The price of covering: a bigger index (40.6 MB against 7.3 MB for ours, on a 70.8 MB table) that must be updated on every write.
- Other index kinds exist for other questions: **hash** (equality only), **GIN** (values inside arrays, JSON documents, full-text search), **GiST** (geometric shapes, ranges), **BRIN** (only the min and max per range of pages, tiny, for huge tables stored in order, such as logs by time).

#### 3. You added an index, but the database does not use it. Why might that be?

- **The query keeps too many rows** (low selectivity). Reading the table in order beats jumping through an index; with scattered rows the line is often a few percent of the table. Ours: for 46.57% of the rows, the forced index scan touched 437,751 pages and took 84 ms; the table scan 8,647 pages and 34 ms.
- **The condition does not match the index:** a function or a cast on the column (`lower(city)`, `zip::integer`, `date(ts)`), a comparison with another type, `LIKE '%x'`, or (in a database with language-aware sorting) `LIKE 'x%'` without `text_pattern_ops`. Fix: rewrite the condition, or build an **expression index**.
- **Composite index, wrong column order:** an index on `(a, b)` is sorted by `a` first. A filter on `b` alone could, in older versions, only read the whole index; PostgreSQL 18 and newer can **skip scan** it (search it once for each value of `a`) when `a` has few distinct values.
- **The table is small**, so reading it is cheaper than the tree.
- **Wrong estimates:** stale statistics (run `ANALYZE`), or settings such as `random_page_cost` that still assume spinning disks (on SSDs it is often lowered toward 1.1).
- **Parameters and generic plans:** a **prepared statement** (a query planned once and then run many times with different values) may get one **generic plan** for all values, which can be bad for an unusual value.
- **How to check:** `EXPLAIN` the query, then test with `SET enable_seqscan = off` in your own session to see the index plan and its cost. Never leave that setting on in production.

#### 4. What are partition pruning and predicate pushdown?

- **Partitioning** splits a big table into parts by the value of a column, usually a date (one partition per month) or a key range. **Partition pruning** means the planner skips the partitions that cannot hold matching rows, because the filter is on the partition column. In our lab, a copy of `orders` split by year, asked for August 2018, read only the 2018 partition (983 of 1,810 pages); asked for a status, it read all three. Pruning can happen when planning (constant filters) or while running (values known only then, such as from a join or a parameter).
- **What breaks pruning:** a filter on another column, a function on the partition column (`date_trunc('month', ts) = ...` instead of a range on `ts`), or a type mismatch.
- **Predicate pushdown** means evaluating a filter as early and as close to the data as possible, so that less data flows through the rest of the plan. In a database, the planner moves a `WHERE` written outside a subquery or view into it, down to the scan or the index: ours ran a filter written outside a `GROUP BY` subquery as an index-only scan of 4 pages. In Spark or with Parquet files, the filter is passed to the file reader, which uses each file's and each block's min/max statistics to skip what cannot match; **projection pushdown** does the same for columns (read only the ones the query names).
- **What blocks pushdown:** user-defined functions the engine cannot see into (in Spark, Python functions), filters on computed columns, some window functions and `LIMIT` inside the subquery.
- In an interview, tie them together: "the cheapest data to process is the data you never read". Check in the plan: partitions scanned, files and bytes skipped, where the filter appears.

#### 5. Why do analytical warehouses rarely use B-tree indexes?

- **Different work.** **OLTP** (online transaction processing: a shop's checkout, a bank's transfers) reads and writes a few rows at a time; a B-tree finds them in three pages. **OLAP** (online analytical processing: reports, dashboards) reads millions of rows but only a few columns: "revenue per month and state". An index that finds rows one by one does not help when the answer needs most of them (our forced index for 47% of the rows was slower than reading everything).
- **Different storage.** Warehouses (BigQuery, Snowflake, Redshift, ClickHouse, DuckDB) and file formats like Parquet store each **column** separately and compressed, so a query reads only the columns it names, often a small fraction of the bytes, and processes values in batches.
- **Skipping instead of indexing.** They keep **min/max statistics** (zone maps) per block or file and skip blocks whose range cannot match; they **sort or cluster** the data by the columns people filter on (Snowflake clustering keys, ClickHouse's sorting key and its sparse primary index, Redshift sort keys), so that the skipping works; and they **partition** by date. Some add light structures (Bloom filters, which say "this value is surely not in this block").
- **Writes come in batches**, so keeping many B-trees up to date would be costly, and the data is often immutable files.
- **When they do use point lookups:** ClickHouse's sparse index, search indexes for text, or a separate OLTP store or cache for serving single rows. The usual architecture keeps both: the operational database with B-trees for the app, and the warehouse, fed by a pipeline, for analytics.

#### 6. What does an index cost? When would you not add one?

- **Space:** on disk and in memory, where it competes with the table's own pages. Our three test indexes together were as big as the 70.8 MB table.
- **Writes:** every `INSERT`, `UPDATE` and `DELETE` must update every index of the table. In our lab inserting a million rows took 0.40 s without indexes and 3.98 s with two, about ten times as long. In PostgreSQL an index also makes some updates more expensive, because an update that changes no indexed column can stay on the same page cheaply, and indexed columns prevent that.
- **Building:** plain `CREATE INDEX` blocks writes while it runs; on a busy table use `CREATE INDEX CONCURRENTLY` (slower, and it can fail and leave an invalid index to drop).
- **Maintenance:** indexes grow bloated after many changes and may need rebuilding (`REINDEX`).
- **Do not add one** when the queries keep a large share of rows, when the table is small, when the table is mostly written and rarely read (a log, a staging table for loading: drop the indexes, load, build them again), when an existing composite index already covers the query, or when nothing uses it: `pg_stat_user_indexes` shows how often each index was scanned, and an index with zero scans since months is only a cost.
- **Do add one** for selective filters and joins that run often, for foreign keys that are joined or whose parent rows are deleted (PostgreSQL does not index them on its own), and for `ORDER BY ... LIMIT` queries that can read the first rows from the index. Then confirm with `EXPLAIN` that it is used.

---

<!-- nav:start -->
**Previous:** [015 · Transactions and isolation](015-transactions-and-isolation.md) · **Next:** [017 · CTEs, subqueries and views](017-ctes-subqueries-and-views.md) · [Phase 01: The shop's database](README.md) · [Roadmap](../../ROADMAP.md)

**Next milestone:** *Your first model predicts which orders will arrive late.* (The first model, end to end, in 6 iterations)
<!-- nav:end -->
