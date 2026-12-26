# 093 · Review: a daily batch pipeline

`DE` · `Review` · [Phase 08: The first pipeline](README.md) · 30 minutes

**Goal:** check what stayed from the whole phase, with two quizzes that cover all twelve pages; then sit the classic design question of data engineering interviews on paper, "design a daily batch pipeline from an API and a database into files in cheap storage", starting with the five questions to ask before you draw anything and ending with a design whose every choice rests on a number this phase measured; and prepare two interview habits: a story about a tight deadline, and your own questions for the interviewer. You leave with one table of everything the phase measured and three new files in `interview/`.

**You will learn:** how the twelve pages are one pipeline with seven steps (extract, land, check, write, test, publish, schedule), and one checklist to run before you call any pipeline done; what **batch processing** is, and how **data volume**, **freshness** and an **SLA** decide whether a nightly batch fits at all; the five **clarifying questions** to ask before designing (how much data, how fresh and by when, the sources and their limits, who reads the result and how, what happens on failure and how correct it must be) and how each answer changes the design; how to turn the answers into an estimate in one minute, with this phase's measured rates; the design itself, step by step, with its trade-offs (incremental or full copy, a read replica, raw files kept, Parquet by day, atomic and idempotent writes, data tests, markers, cron now and a scheduler later, backfill, alerts, cost); what interviewers listen for in a deadline story, and how to tell one in STAR form without pretending; and which questions to ask at the end of an interview, grouped by what they reveal, and which not to ask.

**Words you need first:**

- **Pipeline:** a program that fetches data, checks it, changes it and stores it, again and again, without anyone watching ('A small pipeline: read, check, write').
- **Logical date:** the day of data a run is for, as opposed to the day the run happens to start ('Idempotency: safe to run twice').
- **Idempotent:** running a job again on the same input changes nothing; ours replaces a whole day's folder on every run ('Idempotency: safe to run twice').
- **Parquet and DuckDB:** Parquet is a file format that stores a table column by column, typed and compressed ('File formats', 'Inside a Parquet file'); DuckDB is a small database that runs inside your program and answers SQL on Parquet files ('Row store or column store?').
- **cron:** the oldest Unix scheduler, which starts a command at the times written in a crontab line ('Run it every night: cron').
- **STAR:** a story about your work in four parts, Situation, Task, Action, Result ('Review: talking to a model').
- **System design round:** an interview in which you design a whole system out loud, its parts and the reason for each ('Review: RAG basics').

> **From Maya, head of data:** Next month we hire our second data engineer, and I will ask every candidate the classic question: "design a pipeline that copies data from an API and a database into files in cheap storage every day". Answer it yourself first, on paper, with the numbers our own pipeline measured, so that we know what a good answer sounds like. Every candidate will also be asked about a tight deadline, and at the end they will ask us their own questions: prepare your side of both, because you will soon sit in their chair.

## How to use this page

Everything for this iteration is on this one page. Work from top to bottom, and do not look at the answers before you have answered. This page takes about 35 minutes instead of 30: a design on paper teaches something only when you write it.

| Step | What you do | Time |
|---|---|---|
| [Quiz before](#quiz-before) | Answer 10 review questions about the whole phase, then check them | 5 min |
| [Theory](#theory) | The phase in one table, one checklist, the first five questions, the estimate, the design and its trade-offs, a deadline story, your questions | 5 min |
| [Practice](#practice) | Ask the five questions, make the estimate, write the design on paper, start the two habits | 12 min |
| [Quiz after](#quiz-after) | Answer 10 harder questions about the whole phase and the design, then check them | 5 min |
| [Interview questions](#interview-questions) | Say the design out loud in five minutes, then the deadline story, then compare | 5 min |
| [Finish](#finish) | Write down your scores and save your work | 2 min |
| [Answers](#answers) | All the answers, at the end of the page | |

## Quiz before

This is the review that ends the phase, so both quizzes cover all of it. These ten questions come back to ten pages of the phase, one question per page (the two others, 'Python traps that interviewers love' and 'Generators, decorators and context managers', return in the quiz after), and none of them repeats a question those pages asked. Write your answer on the **Your answer** line under each question, or run `uv run python scripts/quiz.py 093` to answer by clicking. Answer all 10 first, and only then check them in [Answers: quiz before](#answers-quiz-before) at the end of this page. Each question says in which iteration it was taught.

A few words used below: the **lake** is the folder `data/lake/` where Orbit's pipeline keeps its data as files, one folder per dataset and one sub-folder per day; a **drop** is the day's file of orders that the pipeline picks up; an **exit code** is the number a program ends with, 0 for success; an **API** is the set of requests one program may send to another, here the partner's order service.

**1.** *(review: 'A small pipeline: read, check, write')* Last night the pipeline's "run done" log line said `in=358 good=347 rejected=11`. Tonight it says `in=12 good=12 rejected=0`, and the run ended with exit code 0. What did that page say about such a night?

- A. Nothing failed, but it is worth a question: a run's counts are compared with a usual day, and 12 rows where about 358 usually come can mean a cut file or a missing part of the source, which no rule about single rows can see
- B. All is well: exit code 0 means the day is complete
- C. The pipeline must have crashed, because a day with no rejected row never happens
- D. The 10% rule should have refused the file, because it has fewer than 100 rows

**Your answer:**

**2.** *(review: 'Get data from an API')* A backfill (loading past days again) through the partner's API is slow: the partner allows 3 requests per second for each key. A colleague proposes to fetch ten days at once over ten connections, with the same key. What does that gain?

- A. Ten times the speed, since each connection gets its own 3 requests per second
- B. Almost nothing: the limit is counted per key, not per connection, so the ten fetches share the same 3 requests per second and only meet "429 Too Many Requests" sooner; the time is set by the number of pages divided by 3 per second
- C. Nothing, because HTTP (the language of web requests) forbids more than one connection to a server
- D. The fetches become as fast as with no limit at all, 0.06 s per day

**Your answer:**

**3.** *(review: 'Files bigger than memory')* The rides job adds up 7.7 million fares as whole **cents** (9.95 dollars becomes 995), not as decimal numbers of type float. Why?

- A. A whole number takes less memory than a float
- B. Whole numbers add up exactly, in any order; `float("9.95") * 100` is 994.9999999999999, and a float sum over millions of values drifts in its last digits, so the fare is rounded to cents once and the total stays exact to the cent
- C. The ride file already stores its fares as cents
- D. DuckDB cannot add floats

**Your answer:**

**4.** *(review: 'Test the pipeline')* Which mix of tests does the **test pyramid** describe for the orders pipeline?

- A. Only full runs of the nightly job, because they test everything at once
- B. Only checks of the data in the lake, because the code does not matter if the data is right
- C. Exactly one test per function, and nothing else
- D. Many fast unit tests (one function on a tiny input, such as a row with a negative price), fewer integration tests (a whole run through the command line on a tiny drop in a temporary folder), a few slow tests of the whole system; and, apart from the pyramid, data tests that check the real output after every load

**Your answer:**

**5.** *(review: 'Idempotency: safe to run twice')* A message system promises **at-least-once delivery**: nothing is lost, but a message may arrive twice. What did that page say makes such a system act as if every message came exactly once?

- A. A second message system that removes the copies before they arrive
- B. Asking the sender never to send a message twice
- C. An idempotent receiving end: it is built so that a copy changes nothing (it replaces the day, or updates the row with the same key), so the copies do no harm
- D. Nothing can: every report must then be corrected by hand

**Your answer:**

**6.** *(review: 'File formats')* A pipeline wants to keep the partner's answers exactly as they came, nested orders included, before any check. Which format did that page name for "raw data as it came"?

- A. CSV, because every program can read it
- B. Parquet with zstd, because it is the smallest
- C. ORC, because its footer holds the schema
- D. JSON Lines: one JSON object per line, which keeps the nesting and lets a reader start at any line; the API client of 'Get data from an API' already keeps the day's answer as a `.jsonl` file next to the drop

**Your answer:**

**7.** *(review: 'Inside a Parquet file')* The lake keeps one folder per day (`day=2018-08-01`). A question asks for the orders of one day. What lets the reader skip the other 615 days before it opens a single file?

- A. Predicate pushdown: the min and max of each row group (block of rows) in every file's footer
- B. A Bloom filter (a small bit pattern that says "surely not here") in every file
- C. The page index near each footer
- D. Partition pruning: the day is written in the folder's name, so the reader opens only that folder; the min and max inside the files help only within the files it does open

**Your answer:**

**8.** *(review: 'Row store or column store?')* The heavy reports now run in DuckDB on the lake's Parquet files. Support needs the state of one order right now: it was paid ten minutes ago. Where does that question go?

- A. To DuckDB on the lake, which is faster for every question
- B. To the reports module, after a backfill of today
- C. To PostgreSQL, by the order's key: the lake holds the data as of last night's run, and a lookup by key took 0.16 to 0.25 ms there against 69 to 95 ms on the lake
- D. To a new Parquet file written for this question

**Your answer:**

**9.** *(review: 'pandas, Polars and DuckDB')* In the taxi zone list, the name `Corona` belongs to two zones, 56 and 57. What goes wrong if a report counts rides per zone **name**, and what did the lab's report do instead?

- A. Nothing: a name and an id are the same thing
- B. pandas refuses to group by a text column
- C. The rides of the two zones fall into one group; the report groups by the zone id and joins the name only at the end
- D. The two zones swap their names

**Your answer:**

**10.** *(review: 'Run it every night: cron')* The history file `data/logs/nightly.log` holds one line per run, such as `... day=2018-08-04 status=failed exit=3 step=expect ...`. Which command counts the nights that succeeded?

- A. `grep -c "status=ok" data/logs/nightly.log` (`-c` counts the lines that match)
- B. `grep -v "status=ok" data/logs/nightly.log`
- C. `grep -h "ERROR" data/logs/nightly/*.log`
- D. `crontab -l | grep nightly`

**Your answer:**

**Done?** Check yourself in [Answers: quiz before](#answers-quiz-before), then come back and read the theory.

## Theory

Part 1 puts the whole phase into one table, and part 2 turns it into one picture and one checklist. Parts 3 to 6 are the design question: what batch processing is, the five questions to ask first, the estimate, the design and its trade-offs. Parts 7 and 8 are the two interview habits. Every word is explained the first time it appears.

### 1. The phase in one table

Twelve pages, one pipeline. What each one taught, and the numbers that prove it, all measured on this server and quoted from the pages, where their commands are. Words in the table, each taught on its page: a **drop** is the day's file of orders; the **lake** is `data/lake/`; a **row group** is a block of rows inside a Parquet file; **peak memory** is the most memory a program held at one moment; **median of n runs** is the middle time of n tries, because other programs share the server.

| Iteration | The idea in one line | Numbers we measured |
|---|---|---|
| 'A small pipeline: read, check, write' | Extract, transform, load; row rules and file rules; every check before the first write; rejected rows kept with their reasons; a log line with counts | the drop of 1 August 2018: 358 rows in, 347 good, 11 rejected (made-up broken rows); 7.6 ms per run (median of 9); run twice, 695 lines instead of 348 |
| 'Get data from an API' | Every page with a cursor; slow down at 429; retries with backoff for errors that pass; the key out of the code; nested JSON flattened | 2 August: 302 orders, 7 pages, 336 item rows; 2.07 s with the limit of 3 requests per second, 0.06 s without; with 2 failures in 10 requests, all 302 orders every time in 3.49 s; page numbers repeated 5 orders when 10 arrived during the fetch, the cursor none |
| 'Files bigger than memory' | Generators read one row at a time; streaming totals, a moving average, a top ten; an external sort | the month of rides: 7,696,617 in, 7,688,947 good, 7,670 rejected; pandas on the whole Parquet file peaked at 2,459 MB, the streaming job at 95 MB inside a 256 MB fence; 19 of 19 answers agreed with DuckDB and pandas |
| 'Test the pipeline' | Unit, integration and data tests; pytest, fixtures, parametrize; a test of the tests by breaking the code | 37 new tests; five gaps found and fixed (absurd amounts, a loose time format, repeated keys, a BOM, a file that is not UTF-8); after a second run the data test found `duplicate_key=347` |
| 'Idempotency: safe to run twice' | Replace the whole day; write a temporary file and rename it; upsert or replace in a table; the logical date from the file, never the clock | the old load, crashed after 170 rows and run again: 69,806.69 reais for a day of 48,431.03; the new one: 1 run and 11 runs, the same fingerprint; about 4 ms more per run, all of it fsync; PostgreSQL upsert: 347 rows, then 0 |
| 'File formats' | Rows or columns; codecs; splittable files; schemas; Parquet for analysis, JSON Lines for raw data, Avro for streams, CSV for people | a million rides: CSV 103.7 MB, JSON Lines 416.2 MB, Parquet zstd 14.7 MB; one column from CSV 228 ms, from Parquet with snappy 4.3 ms reading 1.4 MB |
| 'Inside a Parquet file' | Footer, row groups, pages, dictionary, min and max; skip what cannot match; Dremel's levels | one day of rides: one big row group 35.5 MB and 176 ms; sorted by pickup time in 31 groups, 2 groups read, 1.9 MB and 13.0 ms, about 13 times faster |
| 'Row store or column store?' | OLTP (many small writes by key) stays in PostgreSQL; OLAP (big questions over few columns) moves to DuckDB on Parquet | rides per day of a month: PostgreSQL 837 to 867 ms reading 1,061 MB, DuckDB 33 to 34 ms reading 32.3 MB; one item by key: 0.16 to 0.25 ms against 69 to 95 ms; the shop's 616 days loaded again in about 10 s |
| 'pandas, Polars and DuckDB' | One report in three tools, the same answer to the cent; eager and lazy; types that save memory; a hash join | pandas 1.39 s and 1,212 MB; Polars lazy 0.65 s and 645 MB; DuckDB on Parquet 0.83 s and 244 MB, 0.21 s with 63 row groups; a loop over rows 4,774 ms, the same in one vectorized line 2.2 ms |
| 'Python traps that interviewers love' | Names are labels; a default value is made once; shallow and deep copies; stable sorts and tuple keys | a list given as a default kept the first day's rejects in the second day's list; a deep copy of 10,000 orders about 15 times slower than a shallow one |
| 'Generators, decorators and context managers' | A generator's frame pauses; a decorator wraps a function; a context manager cleans up however a block ends | a million fares: a list 30.9 MB, a generator 0.5 kB; a timing decorator costs about 0.15 µs a call, 12 µs when it writes a log line |
| 'Run it every night: cron' | One script, strict mode, a run lock, a success marker, exit codes that say what failed; the landing folder for files that come late or twice; what cron does not do | one night 1.0 s (3.3 s with 616 days in the lake); a second run at the same time leaves with exit code 75; under cron's empty environment `uv` was not found, exit code 127 |

### 2. The pipeline the phase built, and one checklist

The twelve pages built one nightly job. Read it from left to right:

```
partner's files (landing/)  or  partner's API (pages, rate limit, retries)
        |
        v
drop file of the day  --->  check every row and the whole file  --->  rejected rows, with reasons
        |
        v
lake/orders/day=D/orders.csv + orders.parquet   (written to a temporary name, then renamed;
        |                                         the whole day replaced on every run)
        v
data test over the lake (check-output)  --->  DuckDB report of the day  --->  marker day=D/_SUCCESS
        ^
cron, 3 times a night; a run lock; the logical date on the shop's clock; a history line per run
```

**One checklist before you call a pipeline done.** Each point comes from a page of the phase, with the number that shows why it matters.

1. **Every check before the first write**, and a refused input writes nothing ('A small pipeline'). A fetch that gives up on page 5 writes nothing either ('Get data from an API').
2. **Bad rows kept aside with their reasons, never dropped in silence**; a whole input refused when too many rows are bad (more than 10%).
3. **Counts that add up and are compared with a usual day**: 347 + 11 = 358.
4. **Safe to run again**: the logical date as an argument, the whole day replaced, written atomically (1 run and 11 runs, the same fingerprint).
5. **Data tests on what was stored**, after every run (`duplicate_key=347` found a double load that 63 passing tests missed).
6. **No state that survives between runs** in one process: a list given as a default value kept day 1's rejects in day 2 of a backfill ('Python traps that interviewers love'). A backfill that loops over days in one program must give each day a fresh start, and a test must call the step twice.
7. **Memory that does not grow with the input** when the input can be large: generators, chunks, an external sort (95 MB for a month that pandas read in 2,459 MB).
8. **Files built for the readers**: Parquet, sorted by the column people filter on, partitioned by day (2 row groups of 31 read for one day).
9. **Money exact**: `Decimal` or whole cents, never sums of floats.
10. **A run lock, a success marker, exit codes that say what failed, a history of runs**, and someone who is told ('Run it every night: cron').

### 3. Batch processing, and the first five questions

**Batch processing** means collecting data over a period and processing it together, at set times: every night, every hour. Its opposite is **stream processing**, where each event is handled within seconds of its arrival (the phase on streams builds that later). A bakery is a good picture: it bakes bread in batches at four in the morning, not one roll whenever a customer walks in. Batches are simpler, cheaper and easy to repeat; their price is that the data is as old as the last batch.

**The design question.** "Design a daily batch pipeline from an API and a database into files in cheap storage" is one of the most common design questions for data engineers (25 interviews in 100, by the bank's estimate). **Cheap storage** here means **object storage**: a service that keeps files, called **objects**, inside named containers called **buckets**, and charges per gigabyte per month and per request, such as Amazon S3 or Google Cloud Storage; the phase 'The lakehouse' runs one on our own server (MinIO). Our stand-in all phase was the folder `data/lake/` on one disk.

As 'Review: RAG basics' said of every design round, an architect asks before drawing. For a pipeline, five questions change the design more than any others. They are **clarifying questions**: questions about what the task means, asked before solving it, whose answers you write down. When the interviewer says "you decide", you say an **assumption** out loud and write it down.

| Question | What to ask exactly | How the answer changes the design |
|---|---|---|
| **1. How much data?** (data volume) | Rows and bytes per day from each source; the busiest day; growth per year; how much history to load first | A few hundred rows a day fit in memory and one small file a day ('A small pipeline'); millions need streaming or chunks ('Files bigger than memory'), Parquet with row groups, and later many machines |
| **2. How fresh, by when, and what is promised?** (freshness and SLA) | "Yesterday's data by 07:00"? "Within the hour"? "Within a minute"? On how many days a year may it be late? | By 07:00: a nightly batch with retries fits. Within the hour: hourly runs on smaller windows. Within a minute: not a batch at all, a stream |
| **3. The sources and their limits** | The API: rate limit, page size, cursor or page numbers, an `updated_since` filter, how far back it goes. The database: main server or a **read replica**, an `updated_at` column, how deletes are shown, the hours we may read | Decides incremental or full copies, how long a night and a backfill take, and whether the history can come from the source at all |
| **4. Who reads the result, and how?** | Analysts with SQL, a dashboard, a model's training, another team; which questions (per day, per customer); personal data | Decides the format (Parquet), the folders (one per day, if most questions are per day), the sort order, and who may read what |
| **5. What happens on failure, and how correct must it be?** | Is late better than wrong? Money to the cent? May a row be missing or counted twice? Who is told? Must a past day be rebuilt after a fix? | Decides the checks, the refusal rules, idempotent writes, the alerts, and how long the raw data is kept |

**Freshness, SLA and SLO.** **Freshness** is how old the newest data is when someone reads it: at 08:00, a lake whose newest complete day is yesterday is about 8 hours past the end of that day. Google's book on running services defines three words: an **SLI** (service level indicator) is "a carefully defined quantitative measure of some aspect of the level of service" (here, the hour at which yesterday's data is complete); an **SLO** (service level objective) is a target for it, "a target value or range of values for a service level that is measured by an SLI" ("by 07:00 on 99% of days"); an **SLA** (service level agreement) is "an explicit or implicit contract with your users that includes consequences of meeting (or missing) the SLOs they contain". In data teams, people often say SLA for both; the test is whether missing it has a consequence (a report not sent, a penalty).

**Worked example: one answer that flips the design.** Suppose the interviewer answers question 2 with "the analysts look at 08:00 and want yesterday". Our nightly job at 02:00 shop time, with cheap retries at 04:00 and 06:00, fits with two hours to spare. Now suppose the answer is "the fraud team needs each order within one minute". A batch, even every five minutes, cannot promise that: the design becomes a stream, and the whole answer changes. That is why the questions come before the boxes.

**Data volume, read out loud.** "Volume" is never one number. Ask for rows per day, bytes per row, the busiest day (a sale can be ten times a normal day), and the history. Our sizes: about 183 order items a day on average (112,650 items over 616 days); one month of rides, 7,696,617 rows.

### 4. The estimate: sizes in one minute

After the questions, turn the answers into sizes. Each formula below uses a rate this phase measured.

**The API sets the time.** The least time to fetch a day through a rate-limited API is

> time ≥ (rows per day ÷ rows per page) ÷ requests per second

Read it as: "the number of pages, divided by how many requests the partner allows each second". **Worked example** with our partner (50 orders per page, 3 requests per second): 2 August had 302 orders, so 302 ÷ 50 = 6.04, that is 7 pages (a part of a page is still a page), and 7 ÷ 3 ≈ 2.3 s; we measured 2.07 s (median of 7 runs), because the first window of one second already lets 3 requests through. Now Orbit grows to 300,000 orders a day: 300,000 ÷ 50 = 6,000 pages, and 6,000 ÷ 3 = 2,000 s, about 33 minutes, every night, before any retry. Parallel connections do not help: the limit is per key.

**A backfill multiplies it.** Backfill time = days × time per day. Through our API, 2 s per day for 1,000 days is about 35 minutes ('Get data from an API'); at 2,000 s per day, two years (730 days) would take 730 × 2,000 = 1,460,000 s, about 17 days. A number like that changes the plan: ask the partner for a bulk export of the history, or a higher limit for the first load.

**Bytes and cost.** Bytes per day = rows × bytes per row; storage per year = bytes per day × 365; cost per month = gigabytes × price per gigabyte per month, plus requests. Measured rates: the month of rides as Parquet with zstd took 103,505,402 bytes for 7,688,947 rides, about 13.5 bytes a ride (as CSV, 702,894,041 bytes for 7,696,617 rides, about 91 bytes a ride); the shop's 616 days took 23.3 MB as CSV and 10.9 MB as Parquet, about 97 bytes an item, most of it the cost of one small file per day (decision 0003). **Worked example:** 340,000 item rows a day × 97 bytes ≈ 33 MB a day, × 365 ≈ 12 GB a year. Storage prices change: look up today's price for your provider and storage class, and say it is an estimate.

**Reading it back.** DuckDB answered "rides per day of a month" in 33 to 34 ms by reading 32.3 MB of a 103.5 MB file ('Row store or column store?'): a year of such files is still a question of seconds on one machine. The estimate says whether one machine is enough, or many are needed, before anyone argues about tools.

### 5. The design: from an API and a database into cheap storage

The design, stage by stage. Each stage says what it does, why, and which number from this phase stands behind it.

```
partner API ---- pages, paced under the limit, retries ----+
                                                           |
shop PostgreSQL (read replica) -- updated_at window, ------+--> raw/<source>/day=D/   (as it came)
                                  one snapshot                         |
                                                                       v
                                       check rows and the whole day --> rejected/day=D/
                                                                       |
                                                                       v
                           clean/<dataset>/day=D/part.parquet  (new files, then marker last)
                                                                       |
                                                                       v
                           data tests --> _SUCCESS --> readers (DuckDB, a warehouse, a model)
scheduler: cron now; run lock; logical date; history of runs; alert when the last try gives up
```

**Extract from the API.** Fetch every page with the **cursor** (a bookmark naming the last row of the page; page numbers repeated 5 orders when 10 arrived during the fetch), pace the requests under the limit, retry with **exponential backoff** (a wait that doubles with each retry) and **jitter** (a random part of the wait) on 429, 5xx answers and timeouts, never sooner than `Retry-After`, never retry a wrong key (401), and give up clearly after 5 attempts with a non-zero exit code ('Get data from an API'). Fetch a day after it has ended, or ask for `updated_since` a **high-water mark** (the newest change already loaded), with an overlap. A day too big for memory is fetched as a **generator** of pages (it hands out one page at a time) written through the context manager `atomic_path()` (a temporary file in the same folder, renamed when the block ends well, deleted when it raises): if page 900 fails, the exception leaves the `with` block and nothing half-written appears ('Generators, decorators and context managers', 'Idempotency: safe to run twice').

**Extract from the database.** Never run big reads on the shop's main server during the day: a report read 34.1 MB for a year of orders and 1,061 MB for a month of rides there, through the memory and disks that checkout needs ('Row store or column store?'). Read from a **read replica** (a copy of the database that only answers reads) or at quiet hours. Read the tables that belong together inside **one REPEATABLE READ transaction**, so that payments and reviews come from the same moment ('Transactions and isolation'). Read **incrementally**: the rows whose `updated_at` is after the high-water mark, minus an overlap, and move the mark only after the load worked. A small table that changes everywhere can be copied whole each night (a **snapshot**, or full copy): simpler, and right when the table is small. Deletes need their own signal (a deleted flag, or change data capture, which reads the database's own journal of changes, in 'Change data capture').

**Land raw.** Write what came, unchanged, before any check: the API's orders as JSON Lines, the database's rows as they were read, in `raw/<source>/day=D/` ('File formats': JSON Lines for raw data as it came). A bug in a later step is then fixed by running the step again on the raw files, without asking the partner again. This is the ELT idea that even our ETL kept ('A small pipeline').

**Check.** Row rules (each bad row rejected with all its reasons, kept as it came) and file rules (no rows, or more than 10% rejected: refuse the whole day, write nothing). Reconcile counts: rows in = good + rejected (358 = 347 + 11), and rows written against the source's own count for the day.

**Write the day, atomically and idempotently.** Parquet with zstd, money as decimal(10, 2), one folder per day, sorted by the column people filter on. On one disk: a temporary file in the same folder, fsync, one rename (`os.replace`), and the whole day replaced on every run ('Idempotency: safe to run twice'). **In object storage**, one object is replaced whole (Amazon's documentation: "Updates to a single key are atomic ... you will get either the old data or the new data, but never partial or corrupt data"), but there is no rename and "no way to make atomic updates across keys". So write the day's new files, then the marker `_SUCCESS` last; readers trust only days that have it. That is where the marker comes from.

**Test and publish.** Run the data tests on what was written (unique keys, required values, amounts not negative, totals that add up, statuses from the known list), then write the marker. A day without a marker is not published.

**Schedule.** cron now: three runs a night (02:00, 04:00, 06:00 shop time), the later ones stop at once when the marker exists, a run lock so two runs never overlap, the logical date on the shop's clock ('Run it every night: cron'). Later a scheduler gives retries, alerts, a history of runs, dependencies between jobs and catch-up after a missed night (the phase 'Pipelines on a schedule').

**Late changes.** An order of day D can change after day D (a refund, a new status). If the source says changes can come up to two days late, each night loads D and loads again D−1 and D−2: a **rolling window**. Loading a day again is safe because each day is replaced whole.

**Backfill.** The same job, with the logical date as an argument, for each past day, paced under the source's limits. Safe because each day is replaced whole; a loop in one program also needs a fresh start for each day (checklist point 6).

**Failure and alerts.** A night that fails leaves the lake as it was: the day absent, or its old version, never half a day; no marker; a history line `status=failed exit=... step=...`. A person is told when the last try of the night gives up, not at every retry. In the morning the readers see that day D is not published yet, instead of a report that looks complete and is not.

**Cost.** Bytes stored × price, plus requests; Parquet with zstd was about a seventh of the CSV for the rides (14.7 MB against 103.7 MB for a million rides), and a question that reads 2 columns of 19 reads about a third of the file (32.3 MB of 103.5 MB). Fewer bytes stored and fewer bytes read is the same saving twice.

### 6. Trade-offs, and what changes at a bigger size

An interviewer wants to hear each choice as **decision, alternative, evidence, limit**:

| Decision | The alternative | Why this one here | When to switch |
|---|---|---|---|
| Incremental by `updated_at` with an overlap | A full copy every night | Reads only what changed; light on the source | A small table, or a table with no reliable `updated_at`: copy it whole; deletes everywhere: change data capture |
| A nightly batch | Hourly runs, or a stream | Simple, cheap, easy to repeat; fits "yesterday by 07:00" | A promise of minutes |
| Raw files kept, then checked (ETL now) | Load raw into a warehouse and transform there (ELT) | One machine, small data; checks in Python we wrote and tested | Many teams transforming the same raw data: ELT with dbt ('Pipelines on a schedule') |
| Parquet, one folder per day | CSV, or one file for everything | 14.7 MB against 103.7 MB; a day reads only its folder | Thousands of tiny files: merge a closed month into one file ('Housekeeping: small files and old versions') |
| cron with a lock and a marker | A scheduler (Airflow) | Nothing to install, enough for one job | Several jobs that depend on each other, retries, alerts, catch-up |
| The read replica | The main server at night | The shop is never slowed | No replica: quiet hours, short transactions, `statement_timeout` |

**At a hundred times the size.** 30 million orders a day would be 600,000 pages: 200,000 s at 3 requests per second, more than two days per day of data, so the API cannot be the path; ask for a bulk export or a stream of changes. The files would need several workers (Spark, in a later phase), and a table format that allows safe changes on plain files ('Iceberg tables: safe changes on plain files'). Say what breaks first, with its number.

### 7. A story about a tight deadline

"Tell me about a time you had a tight deadline" (30 data engineering interviews in 100, by the bank's estimate), "how did you prioritize?" (20 machine learning interviews in 100), "quality or speed?" (40 AI engineering interviews in 100): three forms of one story. The template is [`interview/stories/tight-deadline.md`](../../interview/stories/tight-deadline.md).

What the interviewer listens for, in four moves:

1. **You saw it early and said so**, instead of missing the date in silence.
2. **You listed and chose.** Every item, sorted by what it is worth and what it costs, and a line drawn: above it what you did, below it what you dropped or moved. "I worked all weekend" is effort, not prioritization.
3. **You protected what must not break.** Speed is bought with scope (fewer features), never with correctness nobody will notice until it hurts. In a pipeline: the checks, money to the cent, nothing half-written.
4. **You told people**: who heard about the cut, when, and what you promised for later.

**The honest frame.** Use a real situation from a job, a study or a project. If you use this course's project, say "in a project of my own", say that its deadline is a made-up situation, and use it to show the method. The template offers one such example: the first pipeline of this phase did only read, check, write and log, kept money exact and every check before the first write, and wrote down on day one what it left out (it stored every row twice when run twice), which 'Idempotency: safe to run twice' then fixed.

### 8. Your questions for the interviewer

"Do you have any questions for us?" ends almost every interview (90 AI engineering interviews in 100, 60 data engineering, 30 machine learning, by the banks' estimates). "No, you covered everything" is a weak answer: your questions show what you care about, and they are your only chance to learn what the job is really like. The file is [`interview/questions-for-the-interviewer.md`](../../interview/questions-for-the-interviewer.md).

Good questions, grouped by what they reveal:

- **The data stack:** "What does a piece of data go through from the moment it is created until someone reads it in a report? Which part gives you the most trouble?"
- **On-call and failures:** "Tell me about a recent incident with data: how was it found, and what changed afterwards?"
- **How quality is measured:** "How do you know the numbers in a report are right? Are there checks after each load?"
- **The team:** "How does the team decide what to work on next?" "What would my first project be, and what would make it a success after three months?"

**What not to ask:** what you could read on their website in five minutes; only pay and holidays in an early technical round (ask the recruiter); "did I get the job?" (ask about the next steps instead); yes/no questions that end the conversation. Pick three to five before each interview, at least one tied to something said in that interview, and ask one follow-up. Machine learning interviews often add "and what are your career goals?": three true sentences, prompted in the same file.

### Key terms

| Term | Meaning |
|---|---|
| **Batch processing** | Collecting data over a period and processing it together at set times, such as every night; the opposite of handling each event as it comes (stream processing) |
| **Requirements** | What a system must do and how well; for a pipeline, decided by the answers to the first five questions |
| **Clarifying question** | A question about what the task means, asked before solving it; its answer, or your stated assumption, is written down |
| **Data volume** | How much data: rows and bytes per day, the busiest day, the growth, and the history to load first |
| **Freshness** | How old the newest data is when someone reads it; for a nightly batch, at least the time since the end of yesterday |
| **SLA (service level agreement)** | A promise to the users of a service or of data, with a consequence if it is broken, such as "yesterday's orders by 07:00" |
| **SLO and SLI** | The target a team aims for ("by 07:00 on 99% of days") / the measured number it is judged on (the hour at which the day was complete) |
| **Object storage** | Cheap storage that keeps files (objects) in buckets and charges per gigabyte per month and per request, such as Amazon S3; one object is replaced whole, but there is no rename |
| **Read replica** | A copy of a database that follows the main server and only answers reads, so that big reads do not slow the main server |
| **Incremental load** | Copying only the rows changed since the last run, found by an `updated_at` column and a high-water mark, with an overlap |
| **Full copy (snapshot)** | Copying a whole table every run: simple, right for small tables |
| **Rolling window** | Loading again the last few days on every run, so that late changes reach the lake; safe when each day is replaced whole |
| **Back of the envelope estimate** | A quick calculation of sizes from a few rates, such as pages ÷ requests per second, done before choosing tools |
| **Prioritization** | Sorting work by what it is worth and what it costs, and drawing the line where the time ends |
| **Scope cut** | Dropping or moving part of the planned work so that the rest is done in time, said openly to the people who depend on it |

### Common mistakes

- Drawing boxes and naming tools before asking a single question: the same request can mean a nightly batch or a stream, depending on the answer about freshness.
- Saying "big data" without a number: ask for rows per day, bytes per row, the busiest day and the history, then estimate.
- Forgetting the source's limits: 300,000 orders a day at 50 per page and 3 requests per second is 33 minutes a night, and two years of history would be 17 days.
- Reading the shop's main database with big queries during the day: use a replica or quiet hours, short transactions, an incremental window.
- Loading only what is "new" by creation time: orders change after they are created; use `updated_at`, an overlap, and a rolling window for late changes.
- Appending each run's rows: a re-run doubles the day (69,806.69 reais for 48,431.03). Replace the whole day.
- Thinking a rename makes a folder atomic in object storage: one object is replaced whole, but several files are not; write the marker last.
- A pipeline that fails "quietly": exit code 0, no alert, half a day in the lake, and a report that looks complete.
- In the deadline story: "I worked harder" instead of what you chose and what you dropped; cutting checks to win time; leaving out who was told.
- At the end of the interview: "No questions", or questions whose answer is on the company's home page.

### Read more

- Google, *Site Reliability Engineering*, chapter [*Service Level Objectives*](https://sre.google/sre-book/service-level-objectives/): SLIs, SLOs and SLAs, and how to choose them; the definitions quoted in part 3.
- Amazon S3 User Guide, [*What is Amazon S3?*](https://docs.aws.amazon.com/AmazonS3/latest/userguide/Welcome.html), the part *Amazon S3 data consistency model*: what is atomic in object storage and what is not.
- PostgreSQL documentation, [*Hot Standby*](https://www.postgresql.org/docs/current/hot-standby.html): a replica that answers read-only queries, and what can cancel a long query on it.
- MIT Career Advising, [*Using the STAR method for your next behavioral interview*](https://capd.mit.edu/resources/the-star-method-for-behavioral-interviews/): the shape of the deadline story.
- Martin Kleppmann, *Designing Data-Intensive Applications* (O'Reilly, 2017), chapter 10, *Batch Processing*: batch jobs as functions from inputs to outputs, which is why re-running them is safe.
- The paper of this phase: Sergey Melnik and others, [*Dremel: Interactive Analysis of Web-Scale Datasets*](https://research.google/pubs/dremel-interactive-analysis-of-web-scale-datasets-2/) (VLDB 2010). Reread its introduction now: the column layout it describes is the reason the design stores Parquet, and why a question over two columns read a third of the file.

## Practice

In a Review, what you write goes into the `interview/` folder (the place for everything you prepare for the interview itself). Three files are ready for you, with headings, the facts measured in this phase (each with the page it comes from) and short prompts in *italics* where you write. They are Markdown files: plain text with a few marks, such as `#` for a heading. Nothing here touches the database, the partner's service or a graphics card. Ten minutes for all of it is tight on purpose: write notes, not finished texts; you say the design out loud in the interview questions.

### 1. Set up (1 min)

1. Open [`interview/designs/daily-batch-pipeline.md`](../../interview/designs/daily-batch-pipeline.md), made from the design template ([`template.md`](../../interview/designs/template.md), the seven steps of 'From a business goal to an ML task'). The steps fit a pipeline with three words changed: the **data** are the sources, the **features** become the layout of the files, the **model** becomes the pipeline's steps.
2. The situation, from Maya's ticket: every morning, yesterday's orders from the partner's API next to the payments and reviews from the shop's PostgreSQL database, as Parquet files in cheap storage.
3. **The interviewer.** Nobody is there to answer you, so: say your clarifying questions out loud, write them in the file, then open [The interviewer's answers](#the-interviewers-answers) at the start of *Answers: practice* and read only the answers to the questions you asked. For anything you did not ask, write your own assumption and mark it *assumed*.

### 2. The first five questions (2 min)

Under **1. Requirements** in the design file, write your five questions in your own words (theory part 3: how much data, how fresh and by when, the sources and their limits, who reads and how, what happens on failure and how correct). Ask them out loud, then read the interviewer's answers to the ones you asked. Write each answer next to its question.

### 3. The estimate (2 min)

Under **The estimate**, put the interviewer's numbers into the formulas of theory part 4: the minutes the API needs each night, the time to load the history through the API, the gigabytes a year. Write one sentence on what the numbers change in the design. Then compare with the worked estimate in [Answers: practice](#answers-practice).

### 4. The design on paper (5 min)

1. Draw the picture of theory part 5 on paper, from memory, with the boxes: the two sources, raw, check, clean files by day, data tests, marker, readers; and the scheduler underneath.
2. In the design file, fill the prompts in *italics* of parts 3 to 7: incremental or full copy for each table, replica or quiet hours, the rolling window for late changes, the marker in object storage, who is told on failure.
3. Under **Risks and trade-offs**, write two of the trade-offs of theory part 6 as decision, alternative, evidence, limit.

### 5. The two habits (2 min)

1. Open [`interview/stories/tight-deadline.md`](../../interview/stories/tight-deadline.md). Under **Your situation**, write in three lines a real moment when the time was shorter than the work: the deadline, what was on the list, what you dropped. If nothing comes, read the course example, and keep the prompt open for later.
2. Open [`interview/questions-for-the-interviewer.md`](../../interview/questions-for-the-interviewer.md). Mark the three questions you would ask first, one from each of three groups, and add one question of your own.

### What you built

- [`interview/designs/daily-batch-pipeline.md`](../../interview/designs/daily-batch-pipeline.md): your design of a daily batch pipeline from an API and a database into files in cheap storage, with the five questions, an estimate from measured rates, the steps with their evidence, and the trade-offs you would defend
- [`interview/stories/tight-deadline.md`](../../interview/stories/tight-deadline.md): the template of your deadline story in STAR form, with the four moves, a second ending for "quality or speed?", and the course project as a clearly marked example
- [`interview/questions-for-the-interviewer.md`](../../interview/questions-for-the-interviewer.md): your questions for the end of every interview, grouped by what they reveal, with what not to ask and three sentences about your goals
- An answer for Maya: the candidate who asks about volume, freshness, the sources' limits, the readers and failure before drawing, turns the answers into minutes and gigabytes, and then designs a pipeline that lands raw data, checks it, writes Parquet by day atomically and idempotently, tests it, publishes it with a marker, and fails loudly, is the candidate to hire; our own numbers are the yardstick.

**For the product:** nothing new in the code. What the phase leaves is Orbit's first nightly pipeline: orders from files or from the partner's API, checked row by row with the bad rows kept, rides of any size streamed in little memory, both stored as Parquet by day or month, safe to run again, tested, read by DuckDB in milliseconds, and started by cron every night with a lock, a marker and a history of runs. The list of what cron does not do is where the phase 'Pipelines on a schedule' begins.

## Quiz after

These questions cover the whole phase and this page's theory. Most join two or more pages, and use their numbers. Write your answer on the **Your answer** line under each question. Answer all 10 first, and only then check them in [Answers: quiz after](#answers-quiz-after) at the end of this page.

Reminder: **freshness** is how old the newest data is when someone reads it; an **SLA** is a promise about it with a consequence; a **read replica** is a copy of a database that only answers reads; the **logical date** is the day of data a run is for; a **marker** (`_SUCCESS`) is an empty file written last that says "this day is complete"; **object storage** keeps files in buckets and charges per gigabyte.

**1.** The interviewer says: "Design a pipeline that copies data from an API and a database into files in cheap storage every day." What are the strongest first five minutes?

- A. Draw the boxes at once, API to Spark to S3, because a confident start impresses
- B. Ask which cloud they use, then name its services one by one
- C. Ask the five questions (how much data, how fresh and by when, the sources and their limits, who reads the result and how, what happens on failure and how correct), write each answer or your assumption, then turn them into sizes in a one-minute estimate
- D. Start with the alerts and the on-call rota, since failures matter most

**Your answer:**

**2.** The partner's API gives 50 orders per page and allows 3 requests per second per key. Orbit grows to 1,000,000 orders a day. What is the least time to fetch one day, and what does it mean for the design?

- A. At least 20,000 pages ÷ 3 per second ≈ 6,667 s, nearly two hours, before any retry: the rate limit, not the network, sets the time, so plan for it (a higher limit, a bulk export, or fetching through the day)
- B. About 2 seconds, as measured for 2 August, because the time does not depend on the number of orders
- C. About 14 minutes, because ten connections in parallel make it ten times faster
- D. It cannot be estimated before the pipeline is built and run

**Your answer:**

**3.** You must copy the shop's payments (and the reviews that go with them) from PostgreSQL every night, without slowing checkout, with the two tables consistent with each other. Which plan joins 'Transactions and isolation', 'Get data from an API' and 'Row store or column store?'?

- A. `SELECT *` of both tables on the main server at noon, when the analysts need them
- B. Write the reports into the shop's tables with DuckDB, so that no copy is needed
- C. Read each table in its own transaction, an hour apart: rows only grow, so they always match
- D. Read from a read replica (or at quiet hours), both tables inside one REPEATABLE READ transaction, only the rows whose `updated_at` is after the high-water mark minus an overlap, and move the mark only after the load worked

**Your answer:**

**4.** A bug in a rule is fixed, and the last 90 days must be rebuilt. Which design makes that safe and plain?

- A. Delete the whole lake and run the nightly job 90 times; it takes today's date, so the days come out right
- B. Append the 90 days again and remove the doubles by hand afterwards
- C. Run the same job with each logical date as an argument, from the raw files kept for each day (or the source, paced under its limit): each day is replaced whole and atomically, its data tests run, its marker is written last; running it twice changes nothing
- D. Impossible without a scheduler such as Airflow

**Your answer:**

**5.** The promise (SLA) is "yesterday's orders by 07:00 shop time". The partner says an order can still change up to two days after its day (refunds, statuses). What fits?

- A. Load each day once; the late changes are rare, so they can be ignored
- B. Switch to a stream, since a batch can never handle changes
- C. Wait three days before loading any day, so that it is final
- D. Each night load yesterday, and load again the two days before it (a rolling window): each day is replaced whole, so loading it again is safe, and yesterday still arrives before 07:00

**Your answer:**

**6.** Which layout in cheap storage follows the measurements of 'File formats', 'Inside a Parquet file' and 'Row store or column store?'?

- A. One CSV file for all orders, with each night's rows appended to it
- B. The source's answers as they came (JSON Lines) per day, and clean Parquet files with zstd in one folder per day, sorted by the column people filter on, rejected rows next to them; days of a closed month merged into one file when tiny files pile up
- C. One Parquet file with the whole history, rewritten every night
- D. JSON Lines only, and the analysts query the raw files directly

**Your answer:**

**7.** A backfill program loops over 90 days in one Python process, and the rejected rows of each day include all the rejects of the days before it. The same days run one per night by cron, each in its own process, were right. Why?

- A. The partner's API sent the rejected rows again each day
- B. DuckDB kept the old rows in its cache
- C. cron sets a different PATH, which changes the results
- D. A function kept its list between calls: a list given as a default value (or any list that lives outside the call) is made once per process, so it grows in one process and starts empty in each new one; the fix is a default of `None` and a new list per call, with a test that calls the step twice

**Your answer:**

**8.** A day from the API is too big for memory. Which way of writing it follows 'Generators, decorators and context managers' and 'Idempotency: safe to run twice'?

- A. Collect every page in a list, then write the list into the final file
- B. A generator that hands out one page at a time, written through `atomic_path()`, a context manager that gives a temporary file in the same folder and renames it only when the block ends well; if page 900 fails after its retries, the exception leaves the block, the temporary file is deleted, and nothing half-written appears
- C. Write each page straight into the final file as it arrives, so memory stays small
- D. Wrap each page in `try: ... except Exception: pass`, so the fetch always finishes

**Your answer:**

**9.** The partner's API is down all night. What should the lake hold, and what should people see at 08:00?

- A. Each try ends clearly (5 attempts, a non-zero exit code at the fetch step), no marker is written, the day is absent or keeps its old version, the history has `status=failed` lines, and a person is told when the last try of the night gives up; readers see that the day is not published, and a later run catches up with the same logical date
- B. The job writes an empty day, so that the dashboard has a row for it
- C. The job retries every second until the morning, whatever the partner says
- D. The job writes the pages that came before the failure, so that the analysts have something

**Your answer:**

**10.** Which checks belong between "land raw" and "publish" in the design?

- A. Row rules with the rejected rows and their reasons; a file rule (no rows, or more than 10% rejected: refuse the day); counts that add up (in = good + rejected) and match the source's own count; data tests on the stored files (unique keys, required values, no negative amounts, totals that add up, known statuses); freshness against the promise
- B. Only the schema, because Parquet keeps the types
- C. Only the number of rows, because a correct count means correct data
- D. None, because the raw files are kept and mistakes can be fixed later

**Your answer:**

**Done?** Check yourself in [Answers: quiz after](#answers-quiz-after).

## Interview questions

Start with question 1, the plan's question for this page. Open your notes in [`interview/designs/daily-batch-pipeline.md`](../../interview/designs/daily-batch-pipeline.md), start a timer, and say the design out loud in about five minutes: the five questions first, then the estimate, then the picture, then two deep dives, then the trade-offs. Then tell the deadline story of question 3 in about two minutes, from your notes in [`interview/stories/tight-deadline.md`](../../interview/stories/tight-deadline.md). Compare with the [model answers](#answers-interview-questions).

A few words that appear below:

- **Batch pipeline:** a program that processes a period's data together at a set time, such as every night.
- **SLA:** a promise to the users of the data, with a consequence if it is broken.
- **Idempotent:** running it again on the same input changes nothing.
- **STAR:** Situation, Task, Action, Result, the four parts of a story about your work.

### System design

**1. Design a daily batch pipeline from an API and a database into files in cheap storage.**

*The five questions, an estimate, the picture, extract from both sources, land raw, check, write by day atomically, test, publish with a marker, schedule, backfill, alerts, cost; numbers from the phase.*

**2. Before you design a pipeline, what do you ask first?**

*Volume, freshness and the SLA, the sources and their limits, the readers, failure and correctness; what each answer changes.*

**3. How do you copy a table from a production database every night?**

*Replica or quiet hours, one consistent snapshot, incremental by `updated_at` with an overlap or a full copy for small tables, deletes, idempotent loads.*

**4. The daily volume grows a hundred times. What breaks first in your design?**

*Use the numbers: the rate limit, memory, one machine, small files; what replaces each.*

### Behavioral

**5. Tell me about a time you had a tight deadline. How did you decide what to do and what to drop?**

*See it early, list and choose, protect what must not break, tell people; a number; what happened to what you dropped.*

**6. Do you have any questions for us?**

*Three to five open questions, from different groups, at least one tied to the interview; one follow-up; nothing you could read on their website.*

### From the question banks

The folder [questions/](../../questions/) holds three lists of interview questions, with an estimate of how often each one is asked: **AI** (AI engineering), **DE** (data engineering) and **ML** (machine learning engineering). The number is the question's number in its list. This iteration prepares you for the questions below. Ask yourself each one. The last column says where on this page the answer is.

| Bank | Question | Where the answer is |
|---|---|---|
| DE 251 | Design a daily batch ETL from an API and a database into a data lake | [Interview questions 1, 3 and 4](#answers-interview-questions), [Theory, parts 4 to 6](#4-the-estimate-sizes-in-one-minute), [Practice, steps 3 and 4](#3-the-estimate-2-min), and [`daily-batch-pipeline.md`](../../interview/designs/daily-batch-pipeline.md) |
| DE 286 | The first questions of a pipeline design: SLA, freshness, volume | [Interview question 2](#answers-interview-questions), [Theory, part 3](#3-batch-processing-and-the-first-five-questions), [Practice, step 2](#2-the-first-five-questions-2-min) |
| DE 132 · ML 479 | A tight deadline: how did you prioritize? | [Interview question 5](#answers-interview-questions), [Theory, part 7](#7-a-story-about-a-tight-deadline), and [`tight-deadline.md`](../../interview/stories/tight-deadline.md) |
| AI 464 | A deadline that forced a choice between quality and speed | [Interview question 5](#answers-interview-questions) (the part "quality or speed"), [Theory, part 7](#7-a-story-about-a-tight-deadline), and the second ending of [`tight-deadline.md`](../../interview/stories/tight-deadline.md) |
| DE 143 · AI 486 · ML 500 | What questions do you have for us? (ML 500 adds: what are your career goals?) | [Interview question 6](#answers-interview-questions), [Theory, part 8](#8-your-questions-for-the-interviewer), and [`questions-for-the-interviewer.md`](../../interview/questions-for-the-interviewer.md) (with "And your goals") |

## Finish

1. Add a row for this iteration to the [progress table](../README.md#progress), with your two quiz scores and the date, for example:

```
| 093 | [Review: a daily batch pipeline](phase-08-python-pipelines/093-review-a-daily-batch-pipeline.md) | Review | 7/10 | 8/10 | 2027-03-02 |
```

2. Nothing about the product was measured in this iteration (every number on this page is quoted from the pages of the phase, and the estimates are built from them), so there is no row for the [scoreboard](../../docs/scoreboard.md).

3. Update the counts in the README (how many iterations you have finished, how ready you are for each interview, how far the next milestone is):

```bash
uv run python scripts/build_roadmap.py
```

4. Save a snapshot of your work in git (the project's history) and upload it. `git add -A` also takes your three files in `interview/`; nothing under `data/` may be in the list of `git status` (it is in `.gitignore`):

```bash
git status
git add -A
git commit -m "Iteration 093: review of phase 08, a daily batch pipeline on paper, deadline story, questions"
git push
```

**Phase 08 is over.** You can now write a pipeline that reads, checks and writes, and keeps its bad rows with their reasons; fetch every page of an API that limits and fails, and keep its key out of the code; process a file far bigger than the memory you allow, and prove the streamed answers right; test a pipeline with unit, integration and data tests; make it safe to run once or ten times; choose a file format by measuring it, open a Parquet file down to its bytes, and write files that a question about one day reads about one day; say why the shop stays in PostgreSQL and the reports move to DuckDB; give the same report in pandas, Polars and DuckDB to the cent; spot the Python traps that make a program remember; use generators, decorators and context managers on purpose; run the whole thing every night with cron, a lock and a marker, and say what cron does not do; and design a daily batch pipeline for a company, starting with the right five questions. If a quiz score was low on this page, the answers say where each idea was taught: reread that part before you move on.

**Next: Phase 09, [*Is the model any good?*](../phase-09-measuring-models/README.md).**

## Answers

Open each part only after you have answered its questions.

### Answers: quiz before

**1. A.** Taught in 'A small pipeline: read, check, write', theory part 6 ("What a good log line says"). The counts of a run are there to be compared: "358 rows on a normal day and 12 tomorrow is worth a question even when nothing failed". Every row of the small file can pass every rule while most of the day is missing, because a file cut in half or a source that sent only one region breaks no rule about a single row. That is why the design of this page reconciles the count with the source's own count.
*Why not the others:* B: exit code 0 says the program did what it was asked, on the input it got; it says nothing about whether the input was complete. C: a day with no broken row is normal for a clean source (the API's day of 2 August had 0 rejected). D: the 10% rule counts the share of rejected rows (0 of 12 here), not the size of the file.

**2. B.** Taught in 'Get data from an API', theory part 7 ("One request at a time"). The partner counts requests per key, so ten connections with one key share the same 3 requests per second; the extra requests get 429 and wait the second of `Retry-After`. The time of a day is about its pages ÷ 3 per second (7 pages: 2.07 s measured), whatever the number of connections.
*Why not the others:* A: that would be true only if the limit were per connection. C: HTTP allows many connections; the limit is the partner's rule. D: 0.06 s was measured with the limit switched off on our stand-in server, which a real partner does not do.

**3. B.** Taught in 'Files bigger than memory', theory part 4 ("Totals"). A float cannot hold 9.95 exactly, so `float("9.95") * 100` is 994.9999999999999, and `round()` repairs it to 995 once per ride; after that, 7.7 million additions of whole numbers are exact in any order. The total, $96,499,088.83 of fares, then matched DuckDB and pandas to the cent.
*Why not the others:* A: memory is not the reason; a running total is one number either way. C: the file stores dollars with decimals, such as 9.95. D: DuckDB adds floats; 'pandas, Polars and DuckDB' summed cents for the same reason, to compare tools exactly.

**4. D.** Taught in 'Test the pipeline', theory parts 1 and 6. Unit tests are cheap, so there are many; integration tests (a whole run through the command line, on a tiny drop written into pytest's temporary folder) are fewer and slower; tests of the whole system are fewest. Data tests are another kind: they check the stored data itself after every load, and one of them (`check-output`) found the double load that all the code tests missed.
*Why not the others:* A: full runs are slow and, when they fail, do not say which function broke. B: data tests catch bad data, not the code bug that will make tomorrow's data bad. C: one test per function misses the edge cases (the eight time formats were one test with eight inputs) and the parts working together.

**5. C.** Taught in 'Idempotency: safe to run twice', theory part 1. Systems "deliver at least once and make the receiving end idempotent, so the copies do no harm". Our receiving end replaces the whole day, or upserts by key (`INSERT ... ON CONFLICT DO UPDATE`): a second copy writes the same rows again and changes nothing.
*Why not the others:* A: removing copies on the way is another place to fail; the receiving end must be safe anyway. B: the sender retries on purpose after a timeout, because it cannot know whether the first copy arrived. D: "exactly once" in effect is reached every day this way; nothing needs fixing by hand.

**6. D.** Taught in 'File formats', theory part 6 ("JSON Lines for raw data as it came"). JSON Lines keeps the nesting of an order (its customer, its list of items) and every value as sent; one object per line means a reader can start at any line, and a broken line spoils only itself. The client of 'Get data from an API' writes `orders_YYYY-MM-DD.jsonl` next to the flat drop for this reason.
*Why not the others:* A: CSV is flat, so the nesting must be undone first, which is already a transform; it also has no types. B: Parquet is the format for the clean, checked files that are analyzed, not for the answer as it came. C: ORC is a columnar format for analysis, like Parquet.

**7. D.** Taught in 'Inside a Parquet file', theory part 6 ("Partitions skip whole files"). The value of the partition is in the folder's name (`day=2018-08-01`, Hive-style), so the reader lists the folders and opens only the one that matches, before reading any footer: 615 folders are skipped without opening a file. Inside the files it opens, the min and max of each row group then skip more.
*Why not the others:* A: predicate pushdown needs the footer of each file, so every file would be opened. B: a Bloom filter answers "surely not here" for one exact value, and it too sits inside each file. C: the page index skips pages inside a row group, inside a file already opened.

**8. C.** Taught in 'Row store or column store?', theory part 5 and the decision record 0003 ("Reports read data as of the last night's run"). The lake is filled by the nightly job, so this morning's payment is not in it yet; and finding one row by key is what PostgreSQL's B-tree index is for (4 pages), while the lake has no index and DuckDB read the `order_id` column of all 616 files.
*Why not the others:* A: DuckDB is faster for scans of few columns over many rows, not for one row by key (69 to 95 ms against 0.16 to 0.25 ms), and it does not have today's data. B: a backfill reloads past days from drops; it does not make the lake live. D: writing a Parquet file per question is slower still and makes thousands of tiny files.

**9. C.** Taught in 'pandas, Polars and DuckDB', theory part 3. Two zones with the same name become one group when the key is the name: the rides of zones 56 and 57 would be added together, and the report would show one "Corona" with the sum. The report groups by `PULocationID`, the zone's id, which is unique, and joins the names at the end, only to show them.
*Why not the others:* A: names repeat (also `Governor's Island/Ellis Island/Liberty Island` for zones 103, 104 and 105); ids do not. B: pandas groups by text without complaint, which is why the mistake is silent. D: nothing swaps; the two zones merge.

**10. A.** Taught in 'Run it every night: cron', theory part 8. The history has one line per run in `key=value` form, so `grep` with a pattern finds the runs, and `-c` counts the matching lines instead of printing them.
*Why not the others:* B: `-v` prints every line that does NOT match: the failed, locked and skipped runs. C: that prints the error lines of every run's own log, not a count of good nights. D: `crontab -l` shows what *should* run; nothing in it says what *did*.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress).

Now go back up and read the [theory](#theory).

### Answers: quiz after

**1. C.** Theory part 3, and 'Review: RAG basics', theory part 3. The same request can mean a nightly batch or a stream, a few hundred rows or millions, a source with no limits or one that allows 3 requests a second; the answers decide the design, so they come first, written down, with your assumptions marked. The estimate then turns them into minutes and gigabytes, which decide whether one machine is enough.
*Why not the others:* A: boxes drawn before the requirements are a design for nobody in particular. B: tools follow from the requirements, not the other way round; many interviewers want a design without a cloud brand. D: failure handling matters, but it is question 5 of 5, and you cannot design alerts for a pipeline whose shape you do not know yet.

**2. A.** Theory part 4. 1,000,000 ÷ 50 = 20,000 pages; 20,000 ÷ 3 = 6,667 s, 1 hour 51 minutes, as a floor (each 429 or 503 adds waiting). For a nightly batch that may still fit; with a promise of "by 07:00" and a run at 02:00 it is tight, and a backfill of a year at this rate (365 × 6,667 s, about 28 days) is not possible: the plan needs a higher limit, a bulk export, or fetching through the day.
*Why not the others:* B: 2 August had 302 orders, 7 pages; the time grows with the pages. C: the limit is per key, so parallel connections share the same 3 requests per second ('Get data from an API'). D: the formula needs only the page size and the limit, both known before writing any code.

**3. D.** Theory part 5 ("Extract from the database"), with the three pages. A replica keeps the reads off the server that checkout uses (a year of orders read 34.1 MB and a month of rides 1,061 MB on the main server); one REPEATABLE READ transaction sees one moment for both tables, so no review points at a payment that the copy lacks; `updated_at` from a high-water mark reads only what changed, and the overlap catches rows committed late; moving the mark after the load means a failed night is read again.
*Why not the others:* A: a full scan on the main server at noon slows checkout exactly when shoppers wait, Priya's complaint. B: the lake and DuckDB are for reports; writing into the shop's tables from a pipeline is never done, and DuckDB is not the shop's database. C: rows do not only grow: payments are refunded and statuses change, and two reads an hour apart see two different moments.

**4. C.** Theory part 5 ("Backfill"), 'Idempotency: safe to run twice' and 'Run it every night: cron'. The logical date as an argument makes "rebuild 2018-08-01" one command; replacing the day whole and atomically makes a second run harmless (1 run and 11 runs, the same fingerprint); the raw files mean the partner is not asked again, or, if it is, the fetch is paced (2 s per day, about 3 minutes for 90 days at our size).
*Why not the others:* A: a job that takes today's date cannot build a past day, and deleting the lake loses every day that was right. B: appending doubles the days (69,806.69 reais for a day of 48,431.03), and removing doubles by hand is where errors come from. D: cron and a loop over dates do it today; a scheduler makes it nicer ('Run for a date: backfill and catchup'), not possible.

**5. D.** Theory part 5 ("Late changes"). A rolling window reloads the days that can still change; because each day is replaced whole, the second and third load of a day are safe, and the change that came late is in the lake two nights later at most. Yesterday is still loaded first, so the promise of 07:00 holds.
*Why not the others:* A: refunds are money; ignoring them makes revenue wrong in a way nobody notices. B: late changes are a normal part of batch work; a stream is for a promise of minutes. C: waiting three days breaks the promise of "yesterday by 07:00" every day.

**6. B.** Theory parts 5 and 6, with the measurements. Raw answers kept per day allow a step to be run again; Parquet with zstd was 14.7 MB against 103.7 MB of CSV for a million rides and read one column in 4.8 ms against 227.6 ms ('File formats'); a day folder lets the reader skip every other day, and the sort by time read 2 row groups of 31 ('Inside a Parquet file'); tiny day files cost (361 files 47 to 56 ms, one file 14 to 22 ms), hence a merge of closed months ('Row store or column store?').
*Why not the others:* A: appending makes re-runs double the data, and CSV is large and slow to read. C: rewriting the whole history every night grows forever, and one file cannot be skipped by day. D: raw JSON Lines is 416.2 MB for a million rides and slowest to read (1,200 ms for one column); analysts need the clean, typed files.

**7. D.** Theory part 2, checklist point 6, and 'Python traps that interviewers love'. Python computes a default value once, when the `def` line runs; a list given as the default is one object for the whole life of the process. In one process, every call without a list appends to that same list; each cron run is a new process, so the list starts empty each night, and the bug hides there. ruff flags the pattern (rule B006).
*Why not the others:* A: the partner's answers do not depend on how our program loops. B: the reports do not decide which rows are rejected. C: PATH decides where programs are found, not what a function returns.

**8. B.** Theory part 5 ("Extract from the API"), with the two pages. The generator keeps one page in memory at a time; `atomic_path()` writes into a temporary file in the same folder, renames it onto the real name only when the block ends well, and deletes it when the block raises ("If the block raises, the temporary file is deleted and the real file is untouched"). So a fetch that gives up after its retries leaves the old file, never half a day.
*Why not the others:* A: a list of all pages is exactly what does not fit in memory. C: writing into the final file leaves half a day there when page 900 fails, and a reader may take it for the whole day. D: swallowing every error hides the failure, and the day looks complete when it is not ('A small pipeline').

**9. A.** Theory part 5 ("Failure and alerts"), with 'Get data from an API' and 'Run it every night: cron'. A failure must be loud and leave nothing half-done: the client gives up after 5 attempts with exit code 1, the script stops at that step and passes the code on, no marker means "not published", and the history line says which step failed. One alert when the last try gives up wakes a person once, not three times.
*Why not the others:* B: an empty day looks like a day with no orders, a false fact in every report. C: hammering a partner that is down breaks its rate limit and may get the key blocked; retries need a wait and a limit. D: a partial day looks complete, which is worse than a missing one.

**10. A.** Theory part 5 ("Check" and "Test and publish"), with 'A small pipeline' and 'Test the pipeline'. Row rules catch bad values, the file rule catches a broken file, counts that add up catch rows lost inside the pipeline, the source's count catches rows that never came, data tests catch what a correct row-by-row check cannot see (the same key twice after a double load), and freshness checks the promise.
*Why not the others:* B: Parquet keeps types, not rules: −189.00 is a valid decimal. C: 12 good rows can be a correct count of a cut file, and a double load has a wrong count with correct rows. D: raw files make a fix possible, but only checks tell you that a fix is needed, before the readers find out.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress) next to your quiz-before score.

Next: the [interview questions](#interview-questions).

### Answers: interview questions

Read these only after you have answered out loud.

#### 1. Design a daily batch pipeline from an API and a database into files in cheap storage.

About five minutes, in the order of a design round.

- **Questions first (1 minute):** "Before I draw, five questions: how much data per day from each source, and how much history; how fresh it must be and by when, and what is promised; the limits of the sources (the API's rate limit, paging, `updated_since`, how far back; the database: replica or main server, `updated_at`, deletes); who reads the files and how; and what happens on failure: is late better than wrong, must money be exact?" Write the answers or the assumptions.
- **Estimate (30 seconds):** "300,000 orders a day at 50 per page and 3 requests per second is 6,000 pages, about 33 minutes a night: fine for a nightly batch. Two years of history would take 17 days through the API, so I ask for a bulk export. At about 100 bytes a row in Parquet, about 12 GB a year: cheap."
- **The picture (1 minute):** two extracts (the API paced under its limit with retries and backoff; the database from a replica, one REPEATABLE READ transaction, rows changed since a high-water mark with an overlap), land raw per day, check rows and the whole day, write Parquet per day atomically and idempotently, data tests, a `_SUCCESS` marker written last, readers on top; a scheduler underneath.
- **Two deep dives (1.5 minutes):** *idempotency*: the logical date as an argument, each day replaced whole, so re-runs, retries and backfills are safe ("in my own project, the old append turned a day of 48,431.03 reais into 69,806.69 after a crash and a re-run; with the day replaced, 1 run and 11 runs gave the same fingerprint"); *late changes and failures*: a rolling window of the last two days, a non-zero exit code, no marker, the old day kept, one alert when the last try gives up.
- **Readers and cost (30 seconds):** Parquet with zstd, sorted by time: a day reads only its folder and a few row groups ("DuckDB answered rides per day of a month in 33 ms reading 32.3 MB, against 850 ms and 1 GB in PostgreSQL").
- **Trade-offs and next (30 seconds):** incremental against full copy, batch against stream, cron now and a scheduler for retries, alerts and catch-up later; at a hundred times the volume the API path breaks first.

#### 2. Before you design a pipeline, what do you ask first?

- **How much data?** Rows and bytes per day, the busiest day, growth, the history to load. *Changes:* memory or streaming, one machine or many, file sizes.
- **How fresh, by when, and what is promised (the SLA)?** "Yesterday by 07:00" is a nightly batch; "within a minute" is a stream. *Changes:* the whole shape.
- **The sources and their limits.** Rate limit and paging of the API, an incremental filter, how far back it goes; replica or main server, `updated_at`, deletes, allowed hours. *Changes:* incremental or full, how long a night and a backfill take.
- **Who reads it, and how?** Analysts with SQL, dashboards, a model's training; their usual filter; personal data. *Changes:* format, partitions, sort order, access.
- **What on failure, and how correct?** Late or wrong, money exact, duplicates, who is told, rebuilding past days. *Changes:* the checks, idempotent writes, alerts, how long raw data is kept.
- Then say the assumptions out loud and turn them into an estimate: "6,000 pages at 3 a second is 33 minutes".

#### 3. How do you copy a table from a production database every night?

- **Do not hurt production:** read from a read replica, or at quiet hours; short transactions; `statement_timeout` for the job's session; never write to the source ('Transactions and isolation').
- **A consistent copy:** the tables that belong together inside one REPEATABLE READ transaction, so that they come from the same moment.
- **Incremental or full:** rows whose `updated_at` is after the high-water mark minus an overlap, deduplicated by key; the mark moved only after the load worked. A small table: copy it whole each night, simpler and always right.
- **Deletes:** a deleted flag, a comparison of keys now and then, or change data capture from the database's journal (a later phase).
- **The load is idempotent:** replace the day's files, or upsert by key; a re-run changes nothing.

#### 4. The daily volume grows a hundred times. What breaks first in your design?

- **The API path:** 30 million orders a day is 600,000 pages, 200,000 s at 3 requests per second: more than two days for one day of data. Ask for a bulk export, a higher limit, or a feed of changes.
- **Memory and one machine:** generators and chunks kept the rides job at 95 MB for 7.7 million rows; at billions of rows a day, the work goes to several workers (Spark, in a later phase).
- **Files:** more, bigger files; row groups of a sensible size, compaction of small files, and a table format that allows safe changes on plain files (Iceberg, in 'The lakehouse').
- **The database extract:** a nightly window that no longer fits; change data capture instead of nightly reads.
- **The scheduler:** many jobs with dependencies, retries and alerts: a real scheduler instead of cron.

#### 5. Tell me about a time you had a tight deadline. How did you decide what to do and what to drop?

Your real story, from [`tight-deadline.md`](../../interview/stories/tight-deadline.md), in about two minutes, in four moves: you saw early that the work did not fit and said so; you listed everything, sorted it by value and cost, and agreed where the line went; you refused to cut what must not break (correct numbers, checks), and made the dropped parts safe to leave out; you told the people who depended on you, and kept your promise about what came later. End with a number (the date met, what was delivered) and what happened to the part you dropped.

For **"quality or speed?"**: say what quality meant there (correct numbers, tests, a complete feature), which part could wait and which could not, what each choice would have cost and to whom, and how you made the fast path safe (a check that stops bad data, a switch, a written date for the clean-up).

A shape that works, in the honest frame of the course project if you have no other: "In a project of my own, I set myself one evening for the first version of a nightly orders pipeline. The list was long; I kept only read, check, write and log, and refused to cut exact money and the rule that every check runs before the first write. I wrote down that a re-run would store every row twice, and fixed that next. The first version handled 358 rows in 7.6 ms, with 11 broken rows kept aside with their reasons."

#### 6. Do you have any questions for us?

"Yes, a few." Then three to five open questions from different groups, chosen for the person in front of you, for example:

- *The data stack:* "What does a piece of data go through from the moment it is created until someone reads it? Which part gives you the most trouble?"
- *Failures:* "Tell me about a recent incident with data: how was it found, and what changed afterwards?"
- *Quality:* "How do you know the numbers in a report are right?"
- *The team:* "What would my first project be, and what would make it a success after three months?"

Listen, ask one follow-up, and end with "What are the next steps?" Avoid what is on their website, pay questions in a technical round, and "did I get the job?". If they ask about your goals: three true sentences, what you want to get better at, what kind of problems you enjoy, and how this job fits.

### Answers: practice

#### The interviewer's answers

Read only the answers to the questions you asked. These are the facts of a **made-up scenario** for the exercise: Orbit, grown up. They are not facts about any real company, and not measurements.

- **How much data?** About 300,000 orders a day from the partner's API (about 340,000 item rows), and about 250,000 changed payment rows a day in the shop's database; the busiest day of the year is about three times a normal day. Two years of history must be loaded first.
- **How fresh, by when?** The analysts look at 08:00 and want yesterday, complete. The promise is "by 07:00 shop time, on 99% of days"; a late day means the morning report is sent with a warning.
- **The sources' limits?** The API: 50 orders per page, 3 requests per second per key, a cursor, an `updated_since` filter, and it keeps only the last 90 days. The database: a read replica exists; `order_payments` has an `updated_at` column; refunds change a payment up to 30 days later; deleted rows are marked with a flag.
- **Who reads it?** Fifteen analysts with SQL, mostly one day or one month at a time; once a week the late-delivery model trains on the last year. Customers' names must not be in the files.
- **On failure, how correct?** Late is better than wrong. Money must be exact to the cent: finance signs the monthly numbers. The person on call must know by 07:00 if the night failed. Past days must be rebuildable after a fix.

#### A worked estimate

- **The API each night:** 300,000 ÷ 50 = 6,000 pages; 6,000 ÷ 3 = 2,000 s, about 33 minutes, plus waits for errors. On the busiest day, three times that: about 1 hour 40 minutes. It fits between 02:00 and 07:00, with the cheap retries at 04:00 and 06:00 still possible.
- **The history through the API:** impossible for two years: the API keeps 90 days. Even 90 days take 90 × 2,000 s = 180,000 s, about 50 hours. So: ask the partner for a bulk export of the history, load it once, and let the nightly runs take over.
- **Storage:** 340,000 item rows × about 97 bytes (the shop's rate in Parquet, decision 0003) ≈ 33 MB a day, and about 250,000 payment rows × the same rate ≈ 24 MB a day: about 57 MB a day, about 21 GB a year, plus the raw JSON Lines (larger: kept for a limited time, or compressed). Cheap at any storage price; look up the real one.
- **The database:** refunds up to 30 days late means a rolling window of 30 days on `updated_at` (or a high-water mark with an overlap that catches them), each day's file replaced whole.
- **What the numbers change:** a nightly batch fits the promise; the history needs another path; payments need a long window for late changes; the files are small enough for DuckDB on one machine, and the weekly training reads one year, about 21 GB: at the rate DuckDB read in 'Row store or column store?' (32.3 MB in 33 ms, about 1 GB a second), about 20 seconds for all of it, less for a few columns; an estimate, to be measured.

#### What a good design on paper has

The two sources with their own extract rules; raw kept per day; checks with the rejected rows and their reasons; Parquet per day, sorted by time, money as decimals, no customer names; written atomically, each day replaced whole; data tests; the marker last; cron with a lock and a logical date, a rolling window for late changes; a person told by 07:00 when the last try fails; the backfill as the same job for each past day from the bulk export. Two trade-offs written as decision, alternative, evidence, limit, for example: "Incremental by `updated_at` with a 30-day window, not a full copy: 250,000 changed rows a night instead of the whole table; the limit is deleted rows, which the flag covers."

---

<!-- nav:start -->
**Previous:** [092 · Run it every night: cron](092-run-it-every-night-cron.md) · **Next:** [094 · Precision and recall](../phase-09-measuring-models/094-precision-and-recall.md) · [Phase 08: The first pipeline](README.md) · [Roadmap](../../ROADMAP.md)

**Next milestone:** *You ask a question in plain English and get back a table.* (Text-to-SQL, version one, in 15 iterations)
<!-- nav:end -->
