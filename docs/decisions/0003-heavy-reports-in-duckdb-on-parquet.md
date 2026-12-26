# 0003: Heavy reports run in DuckDB on Parquet files; PostgreSQL keeps serving the shop

**Date:** 2026-12-26 · **Status:** accepted · **Iteration:** [Row store or column store?](../../iterations/phase-08-python-pipelines/088-row-store-or-column-store.md)

## Context

Until now every report was a query to PostgreSQL 19.0, the database the shop itself runs on (container `orbit-postgres`, database `orbit`). PostgreSQL is a **row store**: it keeps the values of one row side by side in pages of 8 kB, so a sum over one column reads every page of the table. The reports (revenue per month, trips per day, the busiest zones) are **OLAP** work: few questions, each over most of the rows but only a few columns. The shop's own work is **OLTP**: many small reads and writes of single rows by key, inside transactions. Both kinds share one server, so a heavy report competes with checkout.

Since 'Idempotency: safe to run twice' the nightly pipeline writes the lake (`data/lake/`) as one folder per day, and 'File formats' and 'Inside a Parquet file' showed that Parquet (a **column store** file: the values of one column side by side, typed and compressed) lets a reader take only the columns and row groups it needs.

## Options

1. Keep the reports in PostgreSQL, and add indexes or a copy of the tables for them.
2. Move the reports to DuckDB (a database that runs inside our own Python program, stores and processes data by column, and reads Parquet files directly) over Parquet files in the lake, written by the nightly pipeline.
3. A column-store server or cloud warehouse (ClickHouse, BigQuery, Snowflake): built for the same work at a much bigger size, but one more server to run, or a bill per byte read, for data that fits on one machine today.

## What was measured

`uv run python labs/088-row-store-or-column-store/measure.py` (3 runs of the script, each a median of 7 runs; the files in the operating system's memory cache unless said; other programs shared the 80 processor threads):

| Question | PostgreSQL | DuckDB on Parquet |
|---|---|---|
| Revenue per month of 2017 (50,864 items of 112,650) | 75 to 90 ms, 4,160 pages = 34.1 MB (both tables, every row; rows of 144 and 157 bytes) | 47 to 56 ms reading 5.0 MB from 361 day files; 14 to 22 ms and 0.29 MB from the same rows in one file |
| Trips and money per day of January 2019 (7,688,947 rides) | 837 to 867 ms with 2 helper processes, 2,314 to 2,379 ms with none; 129,576 pages = 1,061 MB (rows of 129 bytes) | 33 to 34 ms with 80 threads, 136 to 144 ms with 1 thread, 47 to 51 ms with the file dropped from the cache; 32.3 MB of the 103.5 MB file (two column chunks) |
| Ratio, rides | | 25 to 26 times faster with defaults, about 17 times on one processor each, 33 times fewer bytes |
| Find one item by its key | 0.16 to 0.25 ms (primary-key index, 4 pages) | 69 to 95 ms, 13.8 MB from 616 files (no index) |
| Add one item | 0.34 to 0.41 ms (`INSERT` and `COMMIT`) | 1.9 to 2.6 ms in a DuckDB database file; 6.3 to 6.7 ms to rewrite the day's Parquet file (348 rows, with fsync) |

Every pair of answers agreed exactly (decimals, to the cent): 7,142,672.43 reais for 2017, $121,758,620.81 for the month of rides, the same as 'Files bigger than memory'.

## Decision

- The nightly pipeline writes Parquet next to its CSV files, each written atomically (temporary file in the same folder, then a rename):
  - orders: `data/lake/orders/day=YYYY-MM-DD/orders.parquet` next to `orders.csv`, with types (int32, timestamp, decimal(10, 2)), zstd, one file per day (`orders_pipeline run DROP --parquet`; the shop's past days with `orders_pipeline backfill START END`). Once a day has a Parquet file, every later run of that day rewrites it, so the two files never disagree.
  - rides: `data/lake/rides/month=YYYY-MM/rides.parquet`, sorted by pickup time, in row groups of 250,000 rides (31 for January), money as decimal(10, 2), zstd (`rides_stream run FILE --parquet`, or `rides_stream to-parquet` for a month already in the lake as CSV).
- The heavy reports run in DuckDB over those files: `src/orbit/pipelines/reports.py` (views `orders`, `rides`, `zones`; `revenue_by_month`, `rides_by_day`, `top_zones`, `profile`; command `uv run python -m orbit.pipelines.reports revenue 2017 | rides-by-day 2019-01 | top-zones 2019-01 | sql "..." [--profile]`).
- PostgreSQL keeps serving the shop: single orders, payments, lookups and updates by key, transactions. Nothing in the shop's tables changes.

## Consequences

- Reports no longer touch the shop's database, and on the month of rides they are about 25 times faster and read 33 times fewer bytes.
- The lake holds every good row twice (CSV for people, `check-output` and `load-db`; Parquet for the reports): 23.3 MB of CSV and 10.9 MB of Parquet for the shop's 616 days. Writing a day costs a few milliseconds more.
- One file per day makes many small files: on the small shop, DuckDB spent most of its time opening 361 files (5.0 MB read, against 0.29 MB from one file). When the days pile up, the days of a closed month should be compacted into one file per month ('Housekeeping: small files and old versions').
- Reports read data as of the last night's run, not as of this second. A question that needs the live state still goes to PostgreSQL, by key.
- DuckDB has one writing process per database file; the reports only read files, so this does not matter here. The lake is not a place for the shop's writes: a Parquet file cannot be changed in place.

## What would make us change it

- Data that no longer fits one machine, or many people querying at once: a shared engine (Spark, from 'Spark basics: lazy tables'; or an engine over Iceberg tables, from 'The lakehouse'). 'Do we need Spark at all?' checks this decision again at that size.
- Reports that must be live to the second: change data capture from PostgreSQL into a stream ('Change data capture').
- If the lake's files must be changed row by row (deletes for privacy, late corrections), a table format such as Iceberg replaces bare Parquet folders ('Iceberg tables: safe changes on plain files').
- If the reports stayed small (the shop alone), PostgreSQL would be fast enough: 75 to 90 ms for a year of orders. The decision rests on the rides and on keeping reports off the shop's server.
