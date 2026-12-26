# Results: Indexes and query plans

Three runs of the lab on this server (PostgreSQL 19.0 in the container `orbit-postgres`, the Olist shop loaded by `python -m orbit.data.shop_db`), on 2026-12-25, in a copy of the shop's database with identical data. Other programs used the same database server at the same time, so every timing is a median: of 7 or 5 runs inside the script, and below again the median of the three script runs. The row and page counts were the same in every run.

```bash
uv run python labs/016-indexes-and-query-plans/plans.py
```

One run takes about 25 seconds (we measured 24.9 s).

## Summary of the three runs

| What | Run 1 | Run 2 | Run 3 | Median |
|---|---|---|---|---|
| Slow query, no index (database time, ms) | 36.3 | 31.3 | 28.3 | **31.3** |
| 100 lookups from Python, no index (ms per query) | 31.9 | 30.5 | 30.1 | **30.5** |
| `CREATE INDEX` on the zip code (s) | 0.85 | 0.86 | 0.86 | **0.86** |
| Slow query with the index (ms) | 0.034 | 0.046 | 0.034 | **0.034** |
| 100 lookups from Python, with the index (ms per query) | 0.25 | 0.25 | 0.24 | **0.25** |
| `CREATE INDEX` covering index (s) | 0.97 | 0.96 | 1.00 | **0.97** |
| Slow query with the covering index (ms) | 0.032 | 0.032 | 0.032 | **0.032** |
| 100 lookups from Python, covering index (ms per query) | 0.24 | 0.24 | 0.24 | **0.24** |
| Cast `::integer`, index not used (ms) | 37.4 | 34.5 | 34.8 | **34.8** |
| `lat < -32`, 0.21% of rows, bitmap scan (ms) | 0.32 | 0.32 | 0.34 | **0.32** |
| `lat < -29`, 4.98%, bitmap scan (ms) | 7.0 | 7.0 | 6.9 | **7.0** |
| `lat < -26`, 10.29%, bitmap scan (ms) | 14.4 | 14.2 | 14.3 | **14.3** |
| `lat < -23`, 46.57%, table scan chosen (ms) | 35.3 | 33.9 | 33.1 | **33.9** |
| `lat < -23`, index scan forced (ms) | 95.5 | 81.8 | 84.1 | **84.1** |
| Insert 1,000,163 rows, no index (s) | 0.40 | 0.41 | 0.39 | **0.40** |
| Insert 1,000,163 rows, two indexes (s) | 3.98 | 3.98 | 4.09 | **3.98** |

Load-independent facts (the same in every run): the table has 1,000,163 rows in 8,647 pages of 8 kB (70.8 MB; 8,648 pages before the first `VACUUM`); before the index the query touched 8,647 pages and threw away 1,000,137 rows; with the index 14 pages (3 of the index, 11 of the table); with the covering index 4 pages and 0 heap fetches; the index on the zip code takes 7.3 MB, the covering index 40.6 MB, the index on the latitude 22.5 MB; the forced index scan for 46.57% of the rows touched 437,748 to 437,752 pages.

## The output of run 1

```
=== Part 1: the table and the plan (EXPLAIN, nothing is run) ===
  geolocation: 1,000,163 rows in 8,647 pages of 8 kB (70.8 MB)
  plan: Aggregate > Parallel Seq Scan, total cost 14,856.58
  without parallel helpers: Seq Scan, cost 21,149.04, estimated rows 76; the formula gives 21,149.04

=== Part 2: before (no index on the zip code) ===
  zip 01037: Aggregate > Parallel Seq Scan
      rows 26 (estimated 32 per process, 3 processes), rows removed by filter 1,000,137, pages 8,647, heap fetches 0, time 36.328 ms (median of 7, 34.763 to 38.840)
  100 different zip codes from Python: 31.91 ms per query (median)

=== Part 3: with an index, then with a covering index ===
  CREATE INDEX lab016_geo_zip: 0.85 s (median of 3), 7.3 MB
  with the index: Aggregate > Index Scan (lab016_geo_zip)
      rows 26 (estimated 76), rows removed by filter 0, pages 14, heap fetches 0, time 0.034 ms (median of 7, 0.034 to 0.087)
  the 26 rows of zip 01037 sit on 11 table pages; the other 3 pages are the index's
  100 different zip codes from Python: 0.25 ms per query (median)
  CREATE INDEX lab016_geo_zip_cover: 0.97 s, 40.6 MB
  with the covering index: Aggregate > Index Only Scan (lab016_geo_zip_cover)
      rows 26 (estimated 76), rows removed by filter 0, pages 4, heap fetches 0, time 0.032 ms (median of 7, 0.030 to 0.069)
  100 different zip codes from Python: 0.24 ms per query (median)
  pages: 8,647 -> 14 -> 4; time: 1,135 times faster with the covering index

=== Part 4: a cast hides the index; a filter outside brackets is pushed down ===
  zip_code_prefix::integer = 1037: Aggregate > Parallel Seq Scan
      rows 26 (estimated 2,084 per process, 3 processes), rows removed by filter 1,000,137, pages 8,647, heap fetches 0, time 37.447 ms (median of 5, 35.664 to 41.646)
  filter outside a GROUP BY in brackets: Aggregate > Index Only Scan (lab016_geo_zip_cover)
      rows 26 (estimated 76), rows removed by filter 0, pages 4, heap fetches 0, time 0.040 ms (median of 5, 0.029 to 0.044)

=== Part 5: selectivity (an index on the latitude) ===
  lat < -32, 0.21% of the rows: Aggregate > Bitmap Heap Scan > Bitmap Index Scan (lab016_geo_lat)
      rows 2,104 (estimated 7,074), rows removed by filter 0, pages 34, heap fetches 0, time 0.323 ms (median of 5, 0.321 to 0.359)
  lat < -29, 4.98% of the rows: Aggregate > Bitmap Heap Scan > Bitmap Index Scan (lab016_geo_lat)
      rows 49,817 (estimated 49,874), rows removed by filter 0, pages 616, heap fetches 0, time 7.024 ms (median of 5, 6.921 to 7.522)
  lat < -26, 10.29% of the rows: Aggregate > Bitmap Heap Scan > Bitmap Index Scan (lab016_geo_lat)
      rows 102,913 (estimated 103,463), rows removed by filter 0, pages 1,221, heap fetches 0, time 14.399 ms (median of 5, 14.192 to 14.907)
  lat < -23, 46.57% of the rows: Aggregate > Parallel Seq Scan
      rows 465,795 (estimated 195,656 per process, 3 processes), rows removed by filter 534,369, pages 8,647, heap fetches 0, time 35.312 ms (median of 5, 33.240 to 36.572)
  lat < -23 with the index forced: Aggregate > Parallel Index Scan (lab016_geo_lat)
      rows 465,795 (estimated 195,656 per process, 3 processes), rows removed by filter 0, pages 437,751, heap fetches 0, time 95.485 ms (median of 5, 88.878 to 97.398)

=== Part 6: partition pruning (a temporary copy of orders, one part per year) ===
  orders_2016: 6 pages
  orders_2017: 821 pages
  orders_2018: 983 pages
  August 2018: reads ['orders_2018'], 983 pages, 6,512 orders
  status = 'canceled' (not the partition key): reads ['orders_2016', 'orders_2017', 'orders_2018'], 1,810 pages

=== Part 7: the price of indexes ===
  table 70.8 MB, index on the latitude 22.5 MB, covering index 40.6 MB
  insert 1,000,163 rows: 0.40 s without indexes, 3.98 s with the two indexes (10.0 times as long; median of 3)

Dropped every lab016_ index: the database is as it was.
24.95 s
```
