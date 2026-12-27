# Results: One big table or a star?

Runs of `obt.py` and `events.py` on this server on 2026-12-27: 2 × Intel Xeon E5-2698 v4 (80 hardware threads), Python 3.12.16, psycopg 3.3.11, DuckDB 2.0.1 (in memory, default threads), pyarrow 27.0.0, PostgreSQL 19.0 in the container `orbit-postgres`. No graphics card. The runs used a copy of the shop's database (`POSTGRES_DB=orbit_131`, identical to `orbit`), with the star built by `orbit.star.build` and `orbit.star.keys` and the events by `orbit.data.visits`; the owner runs the same commands without that variable. Other programs shared the server, so every time is a median inside the script (7 runs for the six questions and question 1 of the rollup, 3 tries for the changes and refreshes, 5 runs for the event questions), and the tables below give the range over three runs of each script. Everything except the times was identical in every run (counts, sizes, sums, answers, messages).

```bash
uv run python -m orbit.star.build && uv run python -m orbit.star.keys
uv run python -m orbit.data.visits                         # the table events, if missing
uv run python labs/131-one-big-table-or-a-star/obt.py      # 50.3-55.1 s, peak memory 0.99-1.14 GB (/usr/bin/time)
uv run python labs/131-one-big-table-or-a-star/events.py   # 126.5-133.7 s, peak memory 6.3-6.5 GB
```

What stays afterwards: the schema `lab131` (1,446 MB in PostgreSQL: the OBT, the rollup, customer_features and the four event tables) and `data/labs/131-one-big-table-or-a-star/` (212 MB of Parquet). Undo: `DROP SCHEMA lab131 CASCADE;` and `rm -r data/labs/131-one-big-table-or-a-star`.

## Summary: one big table against the star (obt.py)

| | Star | One big table |
|---|---|---|
| Columns | fact 11 + 5 dimensions | 68 |
| PostgreSQL, with indexes (key map excluded) | 43.1 MB (fact 19.0) | 58.1 MB (table 51.4) |
| PostgreSQL bytes per row | fact 101 | 429 |
| Parquet (zstd) | 6.7 MB (fact 3.2) | 7.6 MB |
| Made from the star in | | 707-738 ms |

Six questions, median ms, range over three runs (all four answers identical in every run):

| Question | PG star | PG OBT | DuckDB star | DuckDB OBT |
|---|---|---|---|---|
| 1. revenue per category per month | 86.2-96.3 | 57.9-66.3 | 65.6-68.3 | 27.9-30.9 |
| 2. revenue and people per customer state | 202.0-234.1 | 301.1-321.1 | 68.4-72.0 | 84.0-94.2 |
| 3. holidays, weekends, working days 2017 | 122.0-143.2 | 128.0-150.7 | 67.1-70.4 | 70.4-72.4 |
| 4. delivered orders by payment | 336.9-354.8 | 364.3-390.1 | 88.6-98.3 | 88.8-90.6 |
| 5. late deliveries per seller state | 42.1-49.2 | 26.0-31.4 | 55.5-61.7 | 20.2-21.0 |
| 6. one order, ten columns | 10.2-10.4 | 0.8-0.9 | 81.7-86.1 | 43.7-46.5 |

Changes (copies of the tables, rolled back), median ms of 3 tries, range over three runs:

| Change | Star rows, ms | OBT rows, ms | Parquet rewrite: star / OBT |
|---|---|---|---|
| a. seller region | 3,096, 23-25 | 112,650, 1,148-1,333 | 15-18 ms, 0.083 MB / 590-668 ms, 7.6 MB |
| b. a customer moves | 1, 0.8-1.0 | 24, 30.9-44.1 | |
| c. bed_bath_table renamed | 3,029, 25-37 | 11,115, 118-133 | 52-76 ms, 0.9 MB / 634-662 ms, 7.6 MB |
| empty column added to the OBT | | 0.6-1.0 ms | |

Rollup `daily_sales`: 56,854 rows, 8.1 MB, made in 430-435 ms; question 1 21.4-23.1 ms (star 69.8-84.3, OBT 58.7-66.3 in the same runs); REFRESH in the freshness test 423-473 ms; REFRESH median of 3: plain 451-554 ms, CONCURRENTLY 771-892 ms. `customer_features`: 95,420 rows, 10.5 MB, 442-542 ms.

## Summary: click events (events.py)

Two questions, median ms of 5 runs, range over three runs (every shape gave the wide table's answer in every run):

| Shape | Q1 (payments per variant and type) | Q2 (top 10 products in carts) |
|---|---|---|
| wide, PostgreSQL | 123.2-139.7 | 139.3-177.8 |
| wide, DuckDB | 21.8-23.8 | 27.3-30.3 |
| json, PostgreSQL | 163.5-176.6 | 161.8-183.8 |
| json, DuckDB | 62.3-66.4 | 62.9-66.7 |
| json as VARIANT, DuckDB | 269.5-284.0 | 171.6-192.7 |
| nested, DuckDB | 27.0-39.2 | 30.6-33.9 |
| eav, PostgreSQL | 191.6-230.0 | 108.8-132.7 |
| eav, DuckDB | 71.3-72.3 | 39.6-42.3 |
| nested, unnest written in FROM, DuckDB | | 259.8-265.1 |

`ALTER TABLE lab131.ev_wide ADD COLUMN delivery_option text`: 2.9, 1,005.7 and 12.8 ms in the three runs (the 1.0 s run most likely waited for autovacuum, which PostgreSQL cancels when it blocks a lock request for longer than `deadlock_timeout`, 1 s by default). PostgreSQL COPY of the first load: ev_wide 20.7-23.6 s, ev_json 12.4-14.0 s, ev_core 4.8-5.6 s, ev_eav 5.1-5.3 s.

## obt.py, run 1 (full output)

```
=== 1. Build the one big table next to the star ===
  PostgreSQL: lab131.obt_order_items, 68 columns, made in 738 ms
  rows: OBT 112,650, star 112,650; revenue: OBT 13,591,643.70, star 13,591,643.70
  Parquet: data/labs/131-one-big-table-or-a-star/star/*.parquet (6 files) and data/labs/131-one-big-table-or-a-star/obt.parquet (3,065 ms)

=== 2. Size ===

Table by table (PostgreSQL: the table alone, with its indexes, average bytes of one row):
table                      rows  pg table  pg with indexes  bytes/row  parquet
----------------------  -------  --------  ---------------  ---------  --------
star.fact_order_items   112,650  12.3 MB   19.0 MB                101  3.2 MB
star.dim_customer        96,097  8.5 MB    16.4 MB                 81  2.5 MB
star.dim_product         32,952  3.9 MB    6.7 MB                 112  0.9 MB
star.dim_seller           3,096  0.3 MB    0.6 MB                  81  0.082 MB
star.dim_date             1,098  0.1 MB    0.2 MB                  80  0.011 MB
star.dim_order_profile       50  0.008 MB  0.049 MB                49  0.001 MB
lab131.obt_order_items  112,650  51.4 MB   58.1 MB                429  7.6 MB

Whole shapes (the star's key map, star.key_map, is left out: it is build machinery):
shape           PostgreSQL (row store)  Parquet (column store)
--------------  ----------------------  ----------------------
star: 6 tables  43.1 MB                 6.7 MB
one big table   58.1 MB                 7.6 MB
OBT / star      1.35                    1.14
  (star.key_map, not counted above: 22.1 MB)

Inside obt.parquet: compressed bytes of some columns
column                      bytes  encodings
----------------------  ---------  ----------------
order_id                1,836,228  PLAIN
customer_unique_id      1,814,329  PLAIN
price                     183,358  PLAIN_DICTIONARY
customer_city             178,414  PLAIN_DICTIONARY
seller_city               116,744  PLAIN_DICTIONARY
product_category           84,412  PLAIN_DICTIONARY
delivered_holiday_name      1,009  PLAIN_DICTIONARY
purchase_month_name           240  PLAIN_DICTIONARY
purchase_year_month           239  PLAIN_DICTIONARY

=== 3. Speed: six questions, median of 7 runs, the four ways taking turns ===
  question 6 uses order 8272b63d03f5f79c56e9e4120aec44ef

Median milliseconds (PostgreSQL and DuckDB; 'same' = all four answers identical):
question                                   rows  pg star  pg obt  duck star  duck obt  same
----------------------------------------  -----  -------  ------  ---------  --------  ----
1. revenue per category per month         1,283  96.3     66.3    67.3       27.9      True
2. revenue and people per customer state     27  224.4    321.1   68.4       89.5      True
3. holidays, weekends, working days 2017      3  122.0    136.5   67.1       70.4      True
4. delivered orders by payment                9  336.9    365.4   97.7       90.6      True
5. late deliveries per seller state          22  42.1     28.1    61.7       20.2      True
6. one order, every column                   21  10.2     0.9     86.1       43.7      True

What each query read: PostgreSQL pages (8 kB) touched by its scans, DuckDB bytes read
question                                  pg star                pg obt                 duck star  duck obt
----------------------------------------  ---------------------  ---------------------  ---------  --------
1. revenue per category per month         1,997 pages = 16.4 MB  6,272 pages = 51.4 MB  0.6 MB     0.3 MB
2. revenue and people per customer state  2,543 pages = 20.8 MB  6,272 pages = 51.4 MB  0.8 MB     2.1 MB
3. holidays, weekends, working days 2017  1,516 pages = 12.4 MB  6,272 pages = 51.4 MB  2.1 MB     2.1 MB
4. delivered orders by payment            1,504 pages = 12.3 MB  6,272 pages = 51.4 MB  2.1 MB     2.1 MB
5. late deliveries per seller state       1,563 pages = 12.8 MB  6,272 pages = 51.4 MB  0.5 MB     0.3 MB
6. one order, every column                166 pages = 1.4 MB     8 pages = 0.066 MB     3.6 MB     2.7 MB

=== 4. Change: rows touched and median ms of 3 tries (all rolled back) ===
  a. adding an EMPTY column to the OBT: 0.6 ms (a note in the catalog); filling it grew the OBT's table from 50.8 MB to 102.3 MB until VACUUM
  b. the person with the most items: c8460e42... (24 items, porto alegre, RS)
     all 39 people who ordered from more than one state: star 39 rows, OBT 96 rows (their items)
  c. the category with the most items: bed_bath_table (3,029 products, 11,115 items)

Rows each change touched, median ms in PostgreSQL, and the Parquet file to rewrite:
change                               where                  rows  pg ms  parquet rewrite
-----------------------------------  ------------------  -------  -----  ---------------
a. new attribute: seller region      star: dim_seller      3,096  24     18 ms, 0.083 MB
                                     OBT                 112,650  1158   647 ms, 7.6 MB
b. a customer moves (overwrite)      star: dim_customer        1  1.0
                                     OBT                      24  30.9
c. category renamed: bed_bath_table  star: dim_product     3,029  25     52 ms, 0.9 MB
                                     OBT                  11,115  132    634 ms, 7.6 MB
  d. rename stopped halfway (only 2018 rows): 561 products now have two category names in the OBT; revenue split: bed_bath_table 5,231 items 498,919.42; bed_bath_table_renamed 5,884 items 538,069.26

=== 5. A third shape: a daily summary table (materialized view) ===
  lab131.daily_sales: 56,854 rows, 8.1 MB with its index, made in 431 ms
  question 1 in PostgreSQL, median ms: star 69.8, OBT 62.5, rollup 21.4; same answer as the star: True
  the rollup's question 1 read 704 pages = 5.8 MB

Adding up the rollup's rows against the star:
measure                             sum of the rollup's rows           star
----------------------------------  ------------------------  -------------
revenue (additive)                             13,591,643.70  13,591,643.70
orders (count of different orders)                    99,470         98,666
people (count of different people)                    98,853         95,420
  questions it cannot answer at all: by seller, by payment, by product, by hour
  a made-up item of 1,000.00 on 2018-09-03: star 1,145.00, rollup before REFRESH 145.00, after REFRESH (427 ms) 1,145.00  (rolled back)
  REFRESH, median of 3: plain 453 ms (blocks readers), CONCURRENTLY 771 ms

=== 6. One wide row per person (the shape a machine learning model reads) ===
  lab131.customer_features: 95,420 rows, 10.5 MB, made in 442 ms

The three people with the most items:
customer_key  state  orders  items   revenue  first_purchase  last_purchase  favorite_category
------------  -----  ------  -----  --------  --------------  -------------  -----------------
      91,210  RS          4     24  4,080.00  2018-08-07      2018-08-08     telephony
      16,198  SP          1     21     31.80  2017-07-16      2017-07-16     health_beauty
      21,272  GO          1     20  1,974.00  2017-08-23      2017-08-23     auto

Whole run: 51.3 s
elapsed 51.76 s, max RSS 990456 kB
```

## obt.py, runs 2 and 3 (full output)

```
=== 1. Build the one big table next to the star ===
  PostgreSQL: lab131.obt_order_items, 68 columns, made in 707 ms
  rows: OBT 112,650, star 112,650; revenue: OBT 13,591,643.70, star 13,591,643.70
  Parquet: data/labs/131-one-big-table-or-a-star/star/*.parquet (6 files) and data/labs/131-one-big-table-or-a-star/obt.parquet (2,838 ms)

=== 2. Size ===

Table by table (PostgreSQL: the table alone, with its indexes, average bytes of one row):
table                      rows  pg table  pg with indexes  bytes/row  parquet
----------------------  -------  --------  ---------------  ---------  --------
star.fact_order_items   112,650  12.3 MB   19.0 MB                101  3.2 MB
star.dim_customer        96,097  8.5 MB    16.4 MB                 81  2.5 MB
star.dim_product         32,952  3.9 MB    6.7 MB                 112  0.9 MB
star.dim_seller           3,096  0.3 MB    0.6 MB                  81  0.082 MB
star.dim_date             1,098  0.1 MB    0.2 MB                  80  0.011 MB
star.dim_order_profile       50  0.008 MB  0.049 MB                49  0.001 MB
lab131.obt_order_items  112,650  51.4 MB   58.1 MB                429  7.6 MB

Whole shapes (the star's key map, star.key_map, is left out: it is build machinery):
shape           PostgreSQL (row store)  Parquet (column store)
--------------  ----------------------  ----------------------
star: 6 tables  43.1 MB                 6.7 MB
one big table   58.1 MB                 7.6 MB
OBT / star      1.35                    1.14
  (star.key_map, not counted above: 22.1 MB)

Inside obt.parquet: compressed bytes of some columns
column                      bytes  encodings
----------------------  ---------  ----------------
order_id                1,836,228  PLAIN
customer_unique_id      1,814,329  PLAIN
price                     183,358  PLAIN_DICTIONARY
customer_city             178,414  PLAIN_DICTIONARY
seller_city               116,744  PLAIN_DICTIONARY
product_category           84,412  PLAIN_DICTIONARY
delivered_holiday_name      1,009  PLAIN_DICTIONARY
purchase_month_name           240  PLAIN_DICTIONARY
purchase_year_month           239  PLAIN_DICTIONARY

=== 3. Speed: six questions, median of 7 runs, the four ways taking turns ===
  question 6 uses order 8272b63d03f5f79c56e9e4120aec44ef

Median milliseconds (PostgreSQL and DuckDB; 'same' = all four answers identical):
question                                   rows  pg star  pg obt  duck star  duck obt  same
----------------------------------------  -----  -------  ------  ---------  --------  ----
1. revenue per category per month         1,283  86.2     57.9    68.3       30.9      True
2. revenue and people per customer state     27  202.0    301.1   69.1       94.2      True
3. holidays, weekends, working days 2017      3  125.0    128.0   67.3       72.4      True
4. delivered orders by payment                9  340.0    364.3   88.6       90.3      True
5. late deliveries per seller state          22  46.8     26.0    60.9       20.5      True
6. one order, every column                   21  10.4     0.9     81.7       46.5      True

What each query read: PostgreSQL pages (8 kB) touched by its scans, DuckDB bytes read
question                                  pg star                pg obt                 duck star  duck obt
----------------------------------------  ---------------------  ---------------------  ---------  --------
1. revenue per category per month         1,997 pages = 16.4 MB  6,272 pages = 51.4 MB  0.6 MB     0.3 MB
2. revenue and people per customer state  2,543 pages = 20.8 MB  6,272 pages = 51.4 MB  0.8 MB     2.1 MB
3. holidays, weekends, working days 2017  1,516 pages = 12.4 MB  6,272 pages = 51.4 MB  2.1 MB     2.1 MB
4. delivered orders by payment            1,504 pages = 12.3 MB  6,272 pages = 51.4 MB  2.1 MB     2.1 MB
5. late deliveries per seller state       1,563 pages = 12.8 MB  6,272 pages = 51.4 MB  0.5 MB     0.3 MB
6. one order, every column                166 pages = 1.4 MB     5 pages = 0.041 MB     3.6 MB     2.7 MB

=== 4. Change: rows touched and median ms of 3 tries (all rolled back) ===
  a. adding an EMPTY column to the OBT: 0.8 ms (a note in the catalog); filling it grew the OBT's table from 50.8 MB to 102.3 MB until VACUUM
  b. the person with the most items: c8460e42... (24 items, porto alegre, RS)
     all 39 people who ordered from more than one state: star 39 rows, OBT 96 rows (their items)
  c. the category with the most items: bed_bath_table (3,029 products, 11,115 items)

Rows each change touched, median ms in PostgreSQL, and the Parquet file to rewrite:
change                               where                  rows  pg ms  parquet rewrite
-----------------------------------  ------------------  -------  -----  ---------------
a. new attribute: seller region      star: dim_seller      3,096  25     15 ms, 0.083 MB
                                     OBT                 112,650  1148   668 ms, 7.6 MB
b. a customer moves (overwrite)      star: dim_customer        1  0.8
                                     OBT                      24  34.3
c. category renamed: bed_bath_table  star: dim_product     3,029  25     76 ms, 0.9 MB
                                     OBT                  11,115  133    635 ms, 7.6 MB
  d. rename stopped halfway (only 2018 rows): 561 products now have two category names in the OBT; revenue split: bed_bath_table 5,231 items 498,919.42; bed_bath_table_renamed 5,884 items 538,069.26

=== 5. A third shape: a daily summary table (materialized view) ===
  lab131.daily_sales: 56,854 rows, 8.1 MB with its index, made in 435 ms
  question 1 in PostgreSQL, median ms: star 70.4, OBT 66.3, rollup 21.5; same answer as the star: True
  the rollup's question 1 read 704 pages = 5.8 MB

Adding up the rollup's rows against the star:
measure                             sum of the rollup's rows           star
----------------------------------  ------------------------  -------------
revenue (additive)                             13,591,643.70  13,591,643.70
orders (count of different orders)                    99,470         98,666
people (count of different people)                    98,853         95,420
  questions it cannot answer at all: by seller, by payment, by product, by hour
  a made-up item of 1,000.00 on 2018-09-03: star 1,145.00, rollup before REFRESH 145.00, after REFRESH (423 ms) 1,145.00  (rolled back)
  REFRESH, median of 3: plain 451 ms (blocks readers), CONCURRENTLY 779 ms

=== 6. One wide row per person (the shape a machine learning model reads) ===
  lab131.customer_features: 95,420 rows, 10.5 MB, made in 452 ms

The three people with the most items:
customer_key  state  orders  items   revenue  first_purchase  last_purchase  favorite_category
------------  -----  ------  -----  --------  --------------  -------------  -----------------
      91,210  RS          4     24  4,080.00  2018-08-07      2018-08-08     telephony
      16,198  SP          1     21     31.80  2017-07-16      2017-07-16     health_beauty
      21,272  GO          1     20  1,974.00  2017-08-23      2017-08-23     auto

Whole run: 49.8 s
elapsed 50.28 s, max RSS 1108256 kB

-----

=== 1. Build the one big table next to the star ===
  PostgreSQL: lab131.obt_order_items, 68 columns, made in 708 ms
  rows: OBT 112,650, star 112,650; revenue: OBT 13,591,643.70, star 13,591,643.70
  Parquet: data/labs/131-one-big-table-or-a-star/star/*.parquet (6 files) and data/labs/131-one-big-table-or-a-star/obt.parquet (3,184 ms)

=== 2. Size ===

Table by table (PostgreSQL: the table alone, with its indexes, average bytes of one row):
table                      rows  pg table  pg with indexes  bytes/row  parquet
----------------------  -------  --------  ---------------  ---------  --------
star.fact_order_items   112,650  12.3 MB   19.0 MB                101  3.2 MB
star.dim_customer        96,097  8.5 MB    16.4 MB                 81  2.5 MB
star.dim_product         32,952  3.9 MB    6.7 MB                 112  0.9 MB
star.dim_seller           3,096  0.3 MB    0.6 MB                  81  0.082 MB
star.dim_date             1,098  0.1 MB    0.2 MB                  80  0.011 MB
star.dim_order_profile       50  0.008 MB  0.049 MB                49  0.001 MB
lab131.obt_order_items  112,650  51.4 MB   58.1 MB                429  7.6 MB

Whole shapes (the star's key map, star.key_map, is left out: it is build machinery):
shape           PostgreSQL (row store)  Parquet (column store)
--------------  ----------------------  ----------------------
star: 6 tables  43.1 MB                 6.7 MB
one big table   58.1 MB                 7.6 MB
OBT / star      1.35                    1.14
  (star.key_map, not counted above: 22.1 MB)

Inside obt.parquet: compressed bytes of some columns
column                      bytes  encodings
----------------------  ---------  ----------------
order_id                1,836,228  PLAIN
customer_unique_id      1,814,329  PLAIN
price                     183,358  PLAIN_DICTIONARY
customer_city             178,414  PLAIN_DICTIONARY
seller_city               116,744  PLAIN_DICTIONARY
product_category           84,412  PLAIN_DICTIONARY
delivered_holiday_name      1,009  PLAIN_DICTIONARY
purchase_month_name           240  PLAIN_DICTIONARY
purchase_year_month           239  PLAIN_DICTIONARY

=== 3. Speed: six questions, median of 7 runs, the four ways taking turns ===
  question 6 uses order 8272b63d03f5f79c56e9e4120aec44ef

Median milliseconds (PostgreSQL and DuckDB; 'same' = all four answers identical):
question                                   rows  pg star  pg obt  duck star  duck obt  same
----------------------------------------  -----  -------  ------  ---------  --------  ----
1. revenue per category per month         1,283  90.4     60.2    65.6       28.1      True
2. revenue and people per customer state     27  234.1    317.9   72.0       84.0      True
3. holidays, weekends, working days 2017      3  143.2    150.7   70.4       72.0      True
4. delivered orders by payment                9  354.8    390.1   98.3       88.8      True
5. late deliveries per seller state          22  49.2     31.4    55.5       21.0      True
6. one order, every column                   21  10.2     0.8     81.9       43.8      True

What each query read: PostgreSQL pages (8 kB) touched by its scans, DuckDB bytes read
question                                  pg star                pg obt                 duck star  duck obt
----------------------------------------  ---------------------  ---------------------  ---------  --------
1. revenue per category per month         1,997 pages = 16.4 MB  6,272 pages = 51.4 MB  0.6 MB     0.3 MB
2. revenue and people per customer state  2,543 pages = 20.8 MB  6,272 pages = 51.4 MB  0.8 MB     2.1 MB
3. holidays, weekends, working days 2017  1,516 pages = 12.4 MB  6,272 pages = 51.4 MB  2.1 MB     2.1 MB
4. delivered orders by payment            1,504 pages = 12.3 MB  6,272 pages = 51.4 MB  2.1 MB     2.1 MB
5. late deliveries per seller state       1,563 pages = 12.8 MB  6,272 pages = 51.4 MB  0.5 MB     0.3 MB
6. one order, every column                166 pages = 1.4 MB     8 pages = 0.066 MB     3.6 MB     2.7 MB

=== 4. Change: rows touched and median ms of 3 tries (all rolled back) ===
  a. adding an EMPTY column to the OBT: 1.0 ms (a note in the catalog); filling it grew the OBT's table from 50.8 MB to 102.3 MB until VACUUM
  b. the person with the most items: c8460e42... (24 items, porto alegre, RS)
     all 39 people who ordered from more than one state: star 39 rows, OBT 96 rows (their items)
  c. the category with the most items: bed_bath_table (3,029 products, 11,115 items)

Rows each change touched, median ms in PostgreSQL, and the Parquet file to rewrite:
change                               where                  rows  pg ms  parquet rewrite
-----------------------------------  ------------------  -------  -----  ---------------
a. new attribute: seller region      star: dim_seller      3,096  23     16 ms, 0.083 MB
                                     OBT                 112,650  1333   590 ms, 7.6 MB
b. a customer moves (overwrite)      star: dim_customer        1  0.8
                                     OBT                      24  44.1
c. category renamed: bed_bath_table  star: dim_product     3,029  37     75 ms, 0.9 MB
                                     OBT                  11,115  118    662 ms, 7.6 MB
  d. rename stopped halfway (only 2018 rows): 561 products now have two category names in the OBT; revenue split: bed_bath_table 5,231 items 498,919.42; bed_bath_table_renamed 5,884 items 538,069.26

=== 5. A third shape: a daily summary table (materialized view) ===
  lab131.daily_sales: 56,854 rows, 8.1 MB with its index, made in 430 ms
  question 1 in PostgreSQL, median ms: star 84.3, OBT 58.7, rollup 23.1; same answer as the star: True
  the rollup's question 1 read 704 pages = 5.8 MB

Adding up the rollup's rows against the star:
measure                             sum of the rollup's rows           star
----------------------------------  ------------------------  -------------
revenue (additive)                             13,591,643.70  13,591,643.70
orders (count of different orders)                    99,470         98,666
people (count of different people)                    98,853         95,420
  questions it cannot answer at all: by seller, by payment, by product, by hour
  a made-up item of 1,000.00 on 2018-09-03: star 1,145.00, rollup before REFRESH 145.00, after REFRESH (473 ms) 1,145.00  (rolled back)
  REFRESH, median of 3: plain 554 ms (blocks readers), CONCURRENTLY 892 ms

=== 6. One wide row per person (the shape a machine learning model reads) ===
  lab131.customer_features: 95,420 rows, 10.5 MB, made in 542 ms

The three people with the most items:
customer_key  state  orders  items   revenue  first_purchase  last_purchase  favorite_category
------------  -----  ------  -----  --------  --------------  -------------  -----------------
      91,210  RS          4     24  4,080.00  2018-08-07      2018-08-08     telephony
      16,198  SP          1     21     31.80  2017-07-16      2017-07-16     health_beauty
      21,272  GO          1     20  1,974.00  2017-08-23      2017-08-23     auto

Whole run: 54.7 s
elapsed 55.09 s, max RSS 1135340 kB
```

## events.py, run 1 (full output)

```
=== 1. The events and their properties ===
  2,254,178 events: first load 1,853,653 (to 15 July), second load 400,525
property         events that have it
---------------  -------------------
product_id                 2,184,459
app_version                  688,173
cart                          44,277
experiment                    35,261
order_id                      25,442
amount                        25,442
payment_type                  25,442
installments                  25,442
delivery_option                7,319
coupon_code                    2,014
  a page_view: {"product_id": "a4a04b698e98a60246c2ecdbe629c447", "app_version": "2.0"}
  a checkout: {"cart": ["8ccd37c870e395f818066927a748565c", "43b54d1fc56ff394092a3dff6be2d39f", "c589625c8ccc7bfd2e8f1fb041e24c4a"], "delivery_option": "standard", "app_version": "2.0", "experiment": {"name": "one_click_checkout", "variant": "A"}}
  a payment: {"order_id": "e3d1d37007a4d31d2269ba250664f6b2", "amount": 236.7, "payment_type": "debit_card", "installments": 1, "app_version": "2.0", "experiment": {"name": "one_click_checkout", "variant": "A"}}

=== 2. First load: four shapes ===
  PostgreSQL COPY, ms: ev_wide 22,246, ev_json 13,917, ev_core 5,596, ev_eav 5,296
  Parquet: data/labs/131-one-big-table-or-a-star/events/<shape>/part1.parquet

=== 3. Second load: the new field delivery_option arrives ===
  wide, loader not changed: UndefinedColumn: column "delivery_option" of relation "ev_wide" does not exist
  wide, loader that keeps only known columns: 7,319 values of delivery_option dropped silently
  wide, fixed: ALTER TABLE ... ADD COLUMN delivery_option took 2.9 ms
  second load, PostgreSQL COPY, ms: ev_wide 5,202, ev_json 2,816, ev_core 1,031, ev_eav 1,539
  json: nothing to change; a typo in the key ('delivery_opiton') finds 0 rows, no error; the right key 7,319
  json: 36,958 checkouts have no delivery_option: from before it existed, or not sent? The data cannot say
  eav: nothing to change; 7,319 new rows with attribute 'delivery_option'
  parquet wide, both files, union_by_name=False: BinderException: Binder Error: Referenced column "delivery_option" not found in FROM clause!
  parquet wide, both files, union_by_name=True: 7,319 values of delivery_option
  parquet nested, both files, union_by_name=False: BinderException: Binder Error: Could not find key "delivery_option" in struct
  parquet nested, both files, union_by_name=True: 7,319 values of delivery_option
  parquet nested, the newer file listed first, union_by_name=False: 7,319 values
  parquet nested, SELECT * over both files, union_by_name=False: checkout is STRUCT(cart VARCHAR[], coupon_code VARCHAR); 7,319 new checkouts read without their delivery_option, no error

=== 4. Size ===
shape                  rows                   pg table  pg with indexes  parquet
---------------------  ---------------------  --------  ---------------  -------
wide                   2,254,178              320.3 MB  371.1 MB         39.9 MB
json                   2,254,178              370.4 MB  421.2 MB         43.0 MB
json as VARIANT                                                          40.5 MB
nested                                                                   40.0 MB
eav (core + eav rows)  2,254,178 + 3,110,913  469.3 MB  647.0 MB         43.8 MB
  (the fixed columns alone, ev_core: 224.7 MB in PostgreSQL, 18.2 MB in Parquet)

=== 5. Two typical questions, median of 5 runs ===
  q1 answer (wide, PostgreSQL): [('A', 'boleto', Decimal('1172.0'), Decimal('172827.08')), ('A', 'credit_card', Decimal('4505.0'), Decimal('766080.36')), ('A', 'debit_card', Decimal('212.0'), Decimal('43024.44')), ('A', 'voucher', Decimal('167.0'), Decimal('18682.73'))] ...
  q2 answer (wide, PostgreSQL): [('53b36df67ebb7c41585e8d54d6772e08', Decimal('281.0')), ('aca2eb7d00ea1a7b8ebd4e68314663af', Decimal('252.0')), ('d1c427060a0f73f6b889a5c7c61f2ac4', Decimal('192.0')), ('99a4788cb24856965c36a24e339b6058', Decimal('180.0'))] ...
question  shape                   engine  median ms  same answer
--------  ----------------------  ------  ---------  -----------
q1        wide                    pg      123.2             True
q1        wide                    duck    22.9              True
q1        json                    pg      168.4             True
q1        json                    duck    66.4              True
q1        variant                 duck    271.6             True
q1        nested                  duck    27.0              True
q1        eav                     pg      191.6             True
q1        eav                     duck    72.3              True
q2        wide                    pg      139.3             True
q2        wide                    duck    28.5              True
q2        json                    pg      173.1             True
q2        json                    duck    65.6              True
q2        variant                 duck    171.6             True
q2        nested                  duck    33.9              True
q2        eav                     pg      117.0             True
q2        eav                     duck    41.5              True
q2        nested, unnest in FROM  duck    265.1             True

Whole run: 132 s
elapsed 133.74 s, max RSS 6398056 kB
```

## events.py, runs 2 and 3: the timing lines (everything else was identical to run 1)

```
  PostgreSQL COPY, ms: ev_wide 23,632, ev_json 13,978, ev_core 4,789, ev_eav 5,138
  wide, fixed: ALTER TABLE ... ADD COLUMN delivery_option took 1005.7 ms
  second load, PostgreSQL COPY, ms: ev_wide 5,441, ev_json 3,153, ev_core 1,175, ev_eav 1,756
question  shape                   engine  median ms  same answer
Whole run: 131 s
elapsed 133.17 s, max RSS 6321676 kB
-----
  PostgreSQL COPY, ms: ev_wide 20,738, ev_json 12,432, ev_core 4,922, ev_eav 5,067
  wide, fixed: ALTER TABLE ... ADD COLUMN delivery_option took 12.8 ms
  second load, PostgreSQL COPY, ms: ev_wide 4,865, ev_json 2,659, ev_core 979, ev_eav 1,143
question  shape                   engine  median ms  same answer
Whole run: 125 s
elapsed 126.54 s, max RSS 6497120 kB
-----
```
