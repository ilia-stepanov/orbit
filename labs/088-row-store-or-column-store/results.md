# Results: Row store or column store?

Three runs of `measure.py` on this server on 2026-12-26: 2 × Intel Xeon E5-2698 v4 (80 hardware threads), Python 3.12.16, DuckDB 2.0.1, pyarrow 27.0.0, psycopg 3.3.11, PostgreSQL 19.0 in the container `orbit-postgres` (shared_buffers 128 MB, max_parallel_workers_per_gather 2, jit off). No graphics card. Other programs shared the server, so every timing is a median of 7 runs inside the script (200 for the lookups and inserts, 20 for the Parquet rewrite, 3 for the cold reads), and the page gives the range over the three script runs. Bytes read and answers were the same in every run.

The runs used a copy of the shop's database (`POSTGRES_DB=orbit_088`, identical to `orbit`) and a lake in a scratch folder filled exactly as practice step 1 does (`--lake`, `--work`); the owner's defaults are `data/lake/` and `data/labs/088-row-store-or-column-store/`.

```bash
uv run python -m orbit.pipelines.orders_pipeline backfill 2016-09-01 2018-10-31   # 616 days, 9.4-10.0 s
uv run python -m orbit.pipelines.rides_stream to-parquet                           # 103,505,402 bytes, 10.2-10.9 s, peak 266 MB
uv run python labs/088-row-store-or-column-store/measure.py --runs 7
```

## Summary (range over the three runs)

| Question | PostgreSQL | DuckDB on Parquet |
|---|---|---|
| Revenue per month of 2017 (50,864 items) | 75.3-89.8 ms, 4,160 pages = 34.1 MB | day files: 46.6-55.6 ms, 5.0 MB, 361 files (first query of a connection 184-210 ms); one file: 14.2-21.5 ms, 0.29 MB |
| Trips and money per day, January 2019 (7,688,947 rides) | 2 helpers: 837-867 ms; none: 2,314-2,379 ms; 129,576 pages = 1,061 MB | 80 threads: 32.8-34.0 ms; 1 thread: 136.3-143.8 ms; cold: 47.2-51.2 ms; 32.3 MB of 103.5 MB |
| Ratios, rides | | 25-26x with defaults, 16.5-17x one processor each, 33x fewer bytes |
| One item by key | 0.161-0.252 ms, 4 pages | 69.3-95.2 ms, 13.8 MB, 616 files |
| Add one item | INSERT + COMMIT 0.34-0.41 ms | DuckDB file INSERT 1.88-2.62 ms; rewrite the day's Parquet file (348 rows, fsync) 6.27-6.71 ms |

Row sizes in PostgreSQL (`avg(pg_column_size(t.*))`): orders 144 bytes, order_items 157 bytes, lab088_rides 129 bytes. Loading lab088_rides with COPY from `data/lake/rides/rides_2019-01.csv` took 21 s.

Column chunks of `rides.parquet` (from its footer, all 31 row groups): tpep_pickup_datetime 22,230,875 bytes, total_amount 9,977,369 bytes; together 32,208,244 bytes (DuckDB's profile: 32,339,316 bytes read, the footer included).

## Two more questions (reports command, `--profile`, time inside DuckDB)

```bash
# One day: 267,146 rides, 2 of 31 row groups, 2,090,432 bytes, 14.0-22.0 ms (3 runs)
uv run python -m orbit.pipelines.reports sql "SELECT count(*) AS trips, sum(total_amount) AS paid FROM rides WHERE tpep_pickup_datetime >= TIMESTAMP '2019-01-15 00:00:00' AND tpep_pickup_datetime < TIMESTAMP '2019-01-16 00:00:00'" --profile
```

All 19 columns of every ride (an aggregate over each column): 103,568,863 bytes read, median of 5: 93.0 ms, against 30.3 ms and 32,339,316 bytes for the two columns of "trips per day" in the same session (`reports.profile` in a loop).

## Run 1
```
2026-12-26  PostgreSQL database: orbit_088
PostgreSQL tables: orders 99,441 rows in 1,840 pages (15.1 MB, 144 bytes a row); order_items 112,650 rows in 2,320 pages (19.0 MB, 157 bytes a row)

Revenue per month of 2017 (50,864 items, 7142672.43 reais; same answers everywhere: True)
what                                    median ms  read                   note
--------------------------------------  ---------  ---------------------  -----------------------------------------
PostgreSQL, orders JOIN order_items          89.8  4,160 pages = 34.1 MB  EXPLAIN ANALYZE 99.7 ms, hit 4,160 read 0
DuckDB, lake: one Parquet file per day       46.6  5.0 MB                 361 files; first query 210 ms
DuckDB, the same rows in one file            14.2  0.29 MB                file 6.0 MB (day files together 10.9 MB)

PostgreSQL table lab088_rides: 7,688,947 rows in 129,576 pages (1061 MB, 129 bytes a row); Parquet file 103.5 MB

Trips and money per day of January 2019 (same answers: True)
what                                        median ms  read                     note
------------------------------------------  ---------  -----------------------  -----------------------------------------------
PostgreSQL, 2 helper processes                    867  129,576 pages = 1061 MB  EXPLAIN ANALYZE 950 ms; hit 11,716 read 117,860
PostgreSQL, 0 helper processes                  2,314  129,576 pages            EXPLAIN ANALYZE 2558 ms
DuckDB, 80 threads                               34.0  32.3 MB                  row groups 31 of 31
DuckDB, 1 thread                                136.3  the same
DuckDB, cold (file dropped from the cache)       51.2  the same                 median of 3
ratios: PostgreSQL / DuckDB = 25x with defaults, 17x on one processor each; bytes 33x

Find one item by its key (order_id, order_item_id)
what                           median ms  read     note
-----------------------------  ---------  -------  -----------------------------
PostgreSQL, primary-key index      0.241  4 pages  median of 200 different items
DuckDB, lake (616 day files)        90.9  13.8 MB  616 files

Add one item
what                                                 median ms  read  note
---------------------------------------------------  ---------  ----  ----------------------------------
PostgreSQL: INSERT + COMMIT                              0.386        median of 200
DuckDB database file: INSERT                             2.577        median of 200
lake: rewrite the day's Parquet file (347 + 1 rows)       6.27        with fsync, as the pipeline writes
```
## Run 2
```
2026-12-26  PostgreSQL database: orbit_088
PostgreSQL tables: orders 99,441 rows in 1,840 pages (15.1 MB, 144 bytes a row); order_items 112,650 rows in 2,320 pages (19.0 MB, 157 bytes a row)

Revenue per month of 2017 (50,864 items, 7142672.43 reais; same answers everywhere: True)
what                                    median ms  read                   note
--------------------------------------  ---------  ---------------------  -----------------------------------------
PostgreSQL, orders JOIN order_items          76.5  4,160 pages = 34.1 MB  EXPLAIN ANALYZE 83.6 ms, hit 4,160 read 0
DuckDB, lake: one Parquet file per day       54.4  5.0 MB                 361 files; first query 184 ms
DuckDB, the same rows in one file            14.5  0.29 MB                file 6.0 MB (day files together 10.9 MB)

PostgreSQL table lab088_rides: 7,688,947 rows in 129,576 pages (1061 MB, 129 bytes a row); Parquet file 103.5 MB

Trips and money per day of January 2019 (same answers: True)
what                                        median ms  read                     note
------------------------------------------  ---------  -----------------------  ----------------------------------------------
PostgreSQL, 2 helper processes                    856  129,576 pages = 1061 MB  EXPLAIN ANALYZE 908 ms; hit 8,571 read 121,005
PostgreSQL, 0 helper processes                  2,334  129,576 pages            EXPLAIN ANALYZE 2512 ms
DuckDB, 80 threads                               32.8  32.3 MB                  row groups 31 of 31
DuckDB, 1 thread                                136.4  the same
DuckDB, cold (file dropped from the cache)       51.2  the same                 median of 3
ratios: PostgreSQL / DuckDB = 26x with defaults, 17x on one processor each; bytes 33x

Find one item by its key (order_id, order_item_id)
what                           median ms  read     note
-----------------------------  ---------  -------  -----------------------------
PostgreSQL, primary-key index      0.252  4 pages  median of 200 different items
DuckDB, lake (616 day files)        95.2  13.8 MB  616 files

Add one item
what                                                 median ms  read  note
---------------------------------------------------  ---------  ----  ----------------------------------
PostgreSQL: INSERT + COMMIT                               0.34        median of 200
DuckDB database file: INSERT                             2.616        median of 200
lake: rewrite the day's Parquet file (347 + 1 rows)       6.27        with fsync, as the pipeline writes
```
## Run 3
```
2026-12-26  PostgreSQL database: orbit_088
PostgreSQL tables: orders 99,441 rows in 1,840 pages (15.1 MB, 144 bytes a row); order_items 112,650 rows in 2,320 pages (19.0 MB, 157 bytes a row)

Revenue per month of 2017 (50,864 items, 7142672.43 reais; same answers everywhere: True)
what                                    median ms  read                   note
--------------------------------------  ---------  ---------------------  -----------------------------------------
PostgreSQL, orders JOIN order_items          75.3  4,160 pages = 34.1 MB  EXPLAIN ANALYZE 85.2 ms, hit 4,160 read 0
DuckDB, lake: one Parquet file per day       55.6  5.0 MB                 361 files; first query 193 ms
DuckDB, the same rows in one file            21.5  0.29 MB                file 6.0 MB (day files together 10.9 MB)

PostgreSQL table lab088_rides: 7,688,947 rows in 129,576 pages (1061 MB, 129 bytes a row); Parquet file 103.5 MB

Trips and money per day of January 2019 (same answers: True)
what                                        median ms  read                     note
------------------------------------------  ---------  -----------------------  ----------------------------------------------
PostgreSQL, 2 helper processes                    837  129,576 pages = 1061 MB  EXPLAIN ANALYZE 921 ms; hit 8,588 read 120,988
PostgreSQL, 0 helper processes                  2,379  129,576 pages            EXPLAIN ANALYZE 2490 ms
DuckDB, 80 threads                               33.2  32.3 MB                  row groups 31 of 31
DuckDB, 1 thread                                143.8  the same
DuckDB, cold (file dropped from the cache)       47.2  the same                 median of 3
ratios: PostgreSQL / DuckDB = 25x with defaults, 17x on one processor each; bytes 33x

Find one item by its key (order_id, order_item_id)
what                           median ms  read     note
-----------------------------  ---------  -------  -----------------------------
PostgreSQL, primary-key index      0.161  4 pages  median of 200 different items
DuckDB, lake (616 day files)        69.3  13.8 MB  616 files

Add one item
what                                                 median ms  read  note
---------------------------------------------------  ---------  ----  ----------------------------------
PostgreSQL: INSERT + COMMIT                              0.406        median of 200
DuckDB database file: INSERT                             1.884        median of 200
lake: rewrite the day's Parquet file (347 + 1 rows)       6.71        with fsync, as the pipeline writes
```
