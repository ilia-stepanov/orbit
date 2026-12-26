# Design: a daily batch pipeline from an API and a database into files in cheap storage

Started in iteration 093, *Review: a daily batch pipeline*, from [the template](template.md). This is the answer to "Design a daily batch ETL from an API and a database into a data lake", which the data engineering question bank estimates about 25 interviews out of 100 ask, and to its usual first part, "What do you ask before you design a pipeline?" (20 in 100).

The situation, from Maya's ticket: every morning, the analysts want yesterday's orders from the partner's API (the rented order system of 'Get data from an API') next to the payments and reviews that live in the shop's own PostgreSQL database, as files in cheap storage, without touching the shop's database during the day.

How to read this file:

- The parts in plain text are **facts from phase 08**, each with the page it comes from. All were measured on our server.
- The parts in *italics* are **yours to decide**: the company's sizes, its promises, its budget. The course does not know them. Write your choice and mark it *assumed*; in an interview, say it out loud as an assumption.
- The seven steps of the template fit a data pipeline with three words changed: the **data** are the sources and their limits; the **features** become the **layout** of the files (format, folders, partitions); the **model** becomes the **pipeline's steps** (extract, land, check, write, test, publish). Metrics and monitoring keep their names: here they measure the data, not a model.
- **Words used below.** *Batch processing*: collecting data over a period and processing it together at set times, here once a day. *Cheap storage*: **object storage** (a service that keeps files, called objects, in folders called buckets, and charges per gigabyte per month and per request; Amazon S3, Google Cloud Storage, or MinIO on your own server, which the phase 'The lakehouse' starts in 'Rides arrive: a data lake'); our stand-in is the folder `data/lake/` on one disk. *Freshness*: how old the newest data is when someone reads it. *SLA* (service level agreement): a promise to the users of the data, with a consequence if it is broken, such as "yesterday's orders are in the lake by 07:00 shop time".

## 0. The goal in one sentence

- **The business goal, in the words of the person who asked:** *for example "the analysts see yesterday's orders with their payments and reviews at 08:00, with numbers finance can sign".*
- **The decision or action the data will change:** *who looks at it, and what do they do differently? (Morning revenue report, refunds follow-up, the late-delivery model's training data.)*
- **The task:** every day, for the logical date D (the day of data, not the day of the run), copy the partner's orders of D and the shop's payments and reviews changed on D into Parquet files in cheap storage, checked, complete, and the same however many times the run is repeated.
- **Is a pipeline needed?** *What do the analysts do today?* Running the reports on the shop's database competes with checkout (Priya's ticket of 'Row store or column store?'); a year of orders read 34.1 MB there, a month of rides 1,061 MB ('Row store or column store?').

## 1. Requirements: the first five questions

*Ask these before drawing anything. Each answer changes the design. Write yours, marked assumed.*

1. **How much data?** *Rows per day from each source, bytes per row, the busiest day, the growth per year, and how much history must be loaded first.* Our sizes: about 183 order items a day on average (112,650 items in 616 days); a month of rides 7,696,617 rows ('Row store or column store?', 'Files bigger than memory').
2. **How fresh, by when, and what is promised (the SLA)?** *"Yesterday by 07:00" (a nightly batch fits), "within the hour" (hourly runs), "within a minute" (a stream, not a batch)? On how many days a year may it be late, and what happens then?*
3. **The sources and their limits.** *For the API: the rate limit, the page size, cursor or page numbers, a filter such as `updated_since`, how far back it can go, how it fails. For the database: may we read the main server, or a read replica (a copy of the database that only answers reads)? Is there an `updated_at` column, and how are deletes shown? At which hours may we read?* Our partner: 3 requests per second per key, 50 orders per page, a cursor, whole days only, random 503s ('Get data from an API').
4. **Who reads the result, and how?** *Analysts with SQL, a dashboard, a model's training, another team? Which questions (by day, by customer, by seller)? May they see personal data?* That decides the format, the partitions and the access.
5. **What happens on failure, and how correct must it be?** *Is late better than wrong? Must money be exact to the cent? May a row be missing, or counted twice? Who must be told, and how fast? Must a past day be rebuilt after a bug fix?*

## The estimate (back of the envelope)

*Put your numbers from step 1 into the formulas. The rates were measured in this phase.*

| Formula | Measured rate | Your numbers | Result |
|---|---|---|---|
| API time ≥ (rows per day ÷ rows per page) ÷ requests per second | 50 orders per page, 3 requests per second: 302 orders = 7 pages, 2.07 s (median of 7 runs); 0.06 s without the limit ('Get data from an API') | *(___ ÷ 50) ÷ 3* | *___ s* |
| backfill time = days × time per day | 2 s per day × 1,000 days ≈ 35 minutes through the API ('Get data from an API'); 616 days from files in about 10 s ('Row store or column store?') | *___ × ___* | *___* |
| bytes per day = rows × bytes per row | rides in Parquet with zstd: 103,505,402 bytes for 7,688,947 rides, about 13.5 bytes a ride; as CSV about 91 bytes a ride ('Row store or column store?', 'Files bigger than memory') | *___ × ___* | *___ MB a day* |
| storage per year = bytes per day × 365 | the shop's 616 days: 23.3 MB as CSV, 10.9 MB as Parquet (decision 0003) | *___ × 365* | *___ GB* |
| cost per month = GB stored × price per GB-month (+ requests) | *look up today's price of your provider's storage class* | *___ × ___* | *___* |

## 2. Metrics: how you know the data is good

- **Freshness:** the newest logical date in the lake, compared with the promise. *Today's promise: ___ (assumed).*
- **Completeness:** rows written against rows at the source (the API's count for the day, `count(*)` on the replica for the same window). In our runs: 358 in = 347 good + 11 rejected ('A small pipeline: read, check, write').
- **Correctness:** the data tests on the stored files: no key twice, no empty required value, amounts not negative, totals that add up, statuses from the known list (`check-output`, 'Test the pipeline'); and an independent check now and then (19 of 19 answers agreed with DuckDB and pandas in 'Files bigger than memory').
- **The pipeline itself:** run time, retries, rows rejected per reason, the share of nights on time. *The number on Maya's screen: ___.*

## 3. Data: the sources and their traps

- **The API** (the partner's orders): nested JSON, pages with a cursor (page numbers repeated 5 orders when 10 arrived during the fetch; the cursor none), 429 with `Retry-After`, 503s now and then, a key in a header ('Get data from an API'). *Does your API have `updated_since`? How late can an order of day D still change (status, refund)?*
- **The database** (the shop's PostgreSQL): read from a replica or in quiet hours, in one REPEATABLE READ transaction so that payments and reviews come from the same moment, incrementally by `updated_at` with an overlap ('Transactions and isolation', 'Get data from an API'). *Does every table have `updated_at`? How are deletes marked? Would a full copy (a snapshot) of a small table be simpler?*
- **Traps seen in this phase:** broken rows (negative prices, missing times, decimal commas, a day-first time, a cut line: 11 of 358 rows, made up on purpose, 'A small pipeline'); a BOM, a non-UTF-8 file, absurd amounts ('Test the pipeline'); the same order twice (`duplicate_key`); files that come late or twice ('Run it every night: cron'); times without a time zone, and the shop's clock in São Paulo ('Run it every night: cron'). *Which of these will your sources have?*

## 4. The layout of the files

- **Land raw first:** the API's answer as it came, one order per line (JSON Lines), and the database rows as they were read, in `raw/<source>/day=D/`. A bug in a later step is then fixed by running it again on the raw files, without asking the sources again (the ELT idea of 'A small pipeline').
- **Clean files:** Parquet with zstd, money as decimal(10, 2), times with their type, one folder per day `day=YYYY-MM-DD/` (Hive-style, read as a column by DuckDB) ('Idempotency: safe to run twice', 'Row store or column store?'). Parquet with zstd was 14.7 MB for a million rides against 103.7 MB of CSV, and read one column in 4.8 ms against 227.6 ms ('File formats').
- **Sorted by the column people filter on**, row groups of a sensible size: a one-day question read 2 of 31 row groups, 1.9 MB in 13.0 ms, against 35.5 MB and 176 ms for one big group ('Inside a Parquet file').
- **Rejected rows** next to the good ones, with their reasons, as they came (`orders_rejected/day=D/`).
- **Small files:** one file a day of a few hundred rows is small; 361 day files took 47 to 56 ms against 14 to 22 ms for one file ('Row store or column store?'). *When would you merge a closed month into one file?*

## 5. The pipeline's steps

*For each step: the decision, why, and the evidence. The facts are filled in; add your own decisions.*

1. **Extract from the API:** every page with the cursor, paced under the rate limit, retries with exponential backoff and jitter for 429, 5xx and timeouts, never sooner than `Retry-After`, no retry for 401, a clear failure after 5 attempts; write only after the last page ('Get data from an API'). With 2 failures in 10 requests: all 302 orders every time, 3.49 s.
2. **Extract from the database:** *by `updated_at` from a high-water mark with an overlap, or a snapshot of a small table? From the replica?* Advance the mark only after the load worked ('Get data from an API').
3. **Land raw:** as in part 4.
4. **Validate:** row rules (each broken row rejected with all its reasons) and file rules (no rows, or more than 10% rejected: refuse the whole day and write nothing) ('A small pipeline').
5. **Write the day atomically and idempotently:** a temporary file in the same folder, fsync, one rename onto the real name; the whole day replaced on every run. 1 run and 11 runs gave the same fingerprint; the old append doubled a day (69,806.69 reais instead of 48,431.03) ('Idempotency: safe to run twice'). *In object storage a single file is replaced whole, but nothing renames a folder in one step: write the new files, then the marker last.*
6. **Data tests** on what was written (`check-output`): a second run of the old load gave `duplicate_key=347` and exit code 1 ('Test the pipeline').
7. **Publish:** the empty marker `_SUCCESS` in the day's folder, written last; readers and later jobs look for it ('Run it every night: cron').

## 6. Running it: schedule, backfill, readers

- **Schedule:** cron today, 05:00, 07:00 and 09:00 UTC (02:00, 04:00, 06:00 in São Paulo); the later runs are cheap retries that stop at once when `_SUCCESS` exists; a run lock (`flock`) so two runs never overlap; the logical date taken on the shop's clock ('Run it every night: cron'). One night took 1.0 s (3.3 s with 616 days in the lake).
- **Later:** a scheduler with retries, alerts, a history of runs, dependencies and catch-up (the phase 'Pipelines on a schedule').
- **Backfill:** the same job, with the logical date as an argument, for each past day; safe because each day is replaced whole. *How many days, and within the API's limit?*
- **Readers:** DuckDB on the Parquet files: rides per day of a month in 33 to 34 ms reading 32.3 MB, against 837 to 867 ms and 1,061 MB in PostgreSQL ('Row store or column store?'). *Who reads, with which tool, and with which rights?*

## 7. Monitoring and failure

- **The run log:** one history line per run in `key=value` form (`day=... status=failed exit=3 step=expect`), one log file per run, read with `grep` ('Run it every night: cron').
- **Exit codes that say what failed:** 1 a step, 3 the day's input is missing, 75 another run holds the lock ('Run it every night: cron').
- **Alerts:** *to whom, through what, and when? (A person is told when the last try of the night gives up, not at every retry.)* Today cron would mail one line, and our server cannot send mail.
- **Watching the numbers:** rows per day against a usual day (358 on a normal day and 12 tomorrow is worth a question even when nothing failed, 'A small pipeline'), rejected rows per reason, run time.
- **What the lake holds after a failure:** the day as it was before the run, never half a day ('Idempotency: safe to run twice').

## Risks and trade-offs

*Write each as decision, alternative, evidence, limit.*

- **Incremental or full copy from the database.** *...*
- **Nightly batch or something fresher.** *...*
- **ETL now, ELT later** (raw files kept either way). *...*
- **cron or a scheduler.** *...*
- *One more of your own: ...*

## Questions they may ask

- "What if the volume grows a hundred times?" *...*
- "An order of day D changes three days later. How does your design notice?" *...*
- "The API is down all night. What does the analyst see at 08:00?" *...*
- "How do you reload the last 90 days after a bug fix without duplicates?" *...*
- "Why Parquet and not CSV, and why not load it straight into a warehouse?" *...*
- "How do you know the numbers are right?" *...*
