# Results: pandas, Polars and DuckDB

Measured on this server on 2026-12-26: 2 × Intel Xeon E5-2698 v4 (80 hardware threads), Python 3.12.16, pandas 3.1.2, Polars 2.2.0, DuckDB 2.0.1, pyarrow 27.0.0, NumPy 2.5.5. No database server and no graphics card. Other programs shared the processors (load average between 2 and 6 during the runs), so every timing is a median, and the page compares ratios rather than seconds.

Data: `data/raw/taxi/yellow_tripdata_2019-01.parquet` (7,696,617 rides, 19 columns, ONE row group, gzip), `data/raw/taxi/taxi_zone_lookup.csv` (265 zones), and the shop's CSV files in `data/raw/olist/`.

How it is measured: **peak** is VmHWM from `/proc/self/status`, read inside a fresh Python process per run; **baseline** is VmRSS of the same process after its imports, before reading any data. MB = 1,048,576 bytes. **CPU s** is user + system time from `resource.getrusage(RUSAGE_SELF)` during the work; **cores busy** = CPU s / wall time. Times leave out starting Python and the imports.

## 1. The same report in six ways, default threads

The report: drop dirty rides (pickup outside January 2019, fare <= 0, distance <= 0), group by pickup zone and hour (rides, fares in whole cents), left join the zone names, pivot borough x hour, top ten (zone, hour) by rides. `duckdb_groups` reads a copy of the 4 needed columns that the script writes with gzip and 122,880 rows per row group (63 row groups) to `data/labs/089-pandas-polars-and-duckdb/rides_groups.parquet` (47,637,621 bytes).

Command: `uv run python labs/089-pandas-polars-and-duckdb/same_task.py` (5 fresh processes per way, medians)

```
wrote data/labs/089-pandas-polars-and-duckdb/rides_groups.parquet: 63 row groups
yellow_tripdata_2019-01.parquet: same task, 5 fresh process(es) per way, the tools' default threads
way               time s  vs pandas   CPU s  cores busy  baseline MB  peak MB  threads
pandas              1.39       1.0x    1.76         1.3           97     1212        1
                (times of the runs, sorted: [1.35, 1.38, 1.39, 1.39, 1.4])
polars_eager        0.60       2.3x   13.94        23.1           82     1243       80
                (times of the runs, sorted: [0.53, 0.59, 0.6, 0.61, 0.64])
polars_lazy         0.65       2.1x    6.59        10.1           82      645       80
                (times of the runs, sorted: [0.58, 0.6, 0.65, 0.67, 0.68])
duckdb_parquet      0.83       1.7x    1.09         1.3          111      244       80
                (times of the runs, sorted: [0.81, 0.82, 0.83, 0.83, 0.86])
duckdb_pandas       0.49       2.8x    2.32         4.7          111      833       80
                (times of the runs, sorted: [0.48, 0.49, 0.49, 0.51, 0.59])
duckdb_groups       0.21       6.8x    2.88        14.0          111      348       80
                (times of the runs, sorted: [0.19, 0.2, 0.21, 0.23, 0.24])
same three answers from every way and every run: yes (5,661 (zone, hour) groups, 7,634,272 rides kept)

=== The trap: pandas' default read_csv and the text 'N/A' ===
  zones 264 and 265 read with pd.read_csv(ZONES):
       LocationID  Borough            Zone service_zone
  263         264  Unknown             NaN          NaN
  264         265      NaN  Outside of NYC          NaN
  pivot rows: 7 with the default, 8 with keep_default_na=False; the rides of borough 'N/A' (2,104) vanish, because groupby and pivot_table drop missing keys by default
```

## 2. The same, one thread per tool

Command: `uv run python labs/089-pandas-polars-and-duckdb/same_task.py --threads 1` (sets `POLARS_MAX_THREADS=1`, DuckDB `SET threads = 1`, `pyarrow.set_cpu_count(1)`; helper threads still show as cores busy above 1)

```
yellow_tripdata_2019-01.parquet: same task, 5 fresh process(es) per way, 1 thread(s)
way               time s  vs pandas   CPU s  cores busy  baseline MB  peak MB  threads
pandas              1.66       1.0x    1.67         1.0           97     1210        1
                (times of the runs, sorted: [1.63, 1.65, 1.66, 1.69, 1.75])
polars_eager        1.25       1.3x    4.72         3.8           81      884        1
                (times of the runs, sorted: [1.22, 1.23, 1.25, 1.26, 1.32])
polars_lazy         0.83       2.0x    4.26         5.1           81      486        1
                (times of the runs, sorted: [0.83, 0.83, 0.83, 0.83, 0.86])
duckdb_parquet      0.81       2.0x    1.41         1.7          111      226        1
                (times of the runs, sorted: [0.81, 0.81, 0.81, 0.83, 1.03])
duckdb_pandas       0.97       1.7x    1.45         1.5          111      739        1
                (times of the runs, sorted: [0.96, 0.96, 0.97, 0.97, 0.98])
duckdb_groups       0.66       2.5x    0.88         1.3          111      218        1
                (times of the runs, sorted: [0.64, 0.65, 0.66, 0.67, 0.68])
same three answers from every way and every run: yes (5,661 (zone, hour) groups, 7,634,272 rides kept)

=== The trap: pandas' default read_csv and the text 'N/A' ===
  zones 264 and 265 read with pd.read_csv(ZONES):
       LocationID  Borough            Zone service_zone
  263         264  Unknown             NaN          NaN
  264         265      NaN  Outside of NYC          NaN
  pivot rows: 7 with the default, 8 with keep_default_na=False; the rides of borough 'N/A' (2,104) vanish, because groupby and pivot_table drop missing keys by default
```

An earlier pair of runs, with the copy written with snappy instead of gzip, gave the same picture with default threads (DuckDB on the copy 0.19 s, 11.9 cores busy); with one thread the snappy copy took 0.44 s against 0.77 s for the gzip original, so part of that gap was the codec. The script now writes the copy with gzip, so that only the row groups differ.

## 3. The answer itself

Command: `uv run python labs/089-pandas-polars-and-duckdb/same_task.py --show`

```
pivot (rides per borough and hour):
       0      1      2      3      4      5      6      7      8      9     10     11     12     13     14     15     16     17     18     19     20     21     22     23
  Bronx            303    236    205    200    349    678   1250   1727   1400   1127   1045    859    919    881    972    847    714    761    712    494    421    393    333    383
  Brooklyn        3720   3278   2559   1847   1867   2034   4320   6151   6805   4540   3605   3233   3652   3794   3802   3708   3290   3714   4203   3735   3366   3744   4249   4259
  EWR                0      1      1      2      1      3      4      4      4      5      4      3     10     12     15     21     11     17      8      8      3      0      1      0
  Manhattan     182018 133695  99478  70346  52842  62277 155057 271202 336942 332065 326608 344594 365574 365132 389852 406973 375079 424411 469531 431029 380626 365886 328013 246845
  N/A               75     66     49     49     42     50     61    114    107    119     87     96     81     98    134    103    109    107    113    125     78     81     73     87
  Queens         15753   7573   3553   2913   3812   7727  12498  17601  18820  18548  20279  16262  19764  22874  26078  27979  28931  26391  27185  27483  27552  28930  26475  22425
  Staten Island      4      2      3      3      5     19     12     13     34     32     18     32     24     24      8     12     10     29      8     14      4      5      2      6
  Unknown         3696   2684   2068   1458   1215   1447   3534   5809   7204   6908   7019   7560   8074   8084   8649   9200   8854   9465  10318   9295   8339   7998   7274   5390
top ten (zone id, zone, hour, rides, fare in cents):
   [236, 'Upper East Side North', 15, 27203, 25215198]
   [237, 'Upper East Side South', 15, 25260, 22582081]
   [237, 'Upper East Side South', 14, 25192, 22478684]
   [161, 'Midtown Center', 19, 24562, 25049346]
   [237, 'Upper East Side South', 18, 24349, 21313187]
   [162, 'Midtown East', 18, 24006, 25408944]
   [237, 'Upper East Side South', 17, 23597, 21251118]
   [236, 'Upper East Side North', 17, 23461, 20868828]
   [161, 'Midtown Center', 18, 23346, 24954717]
   [236, 'Upper East Side North', 14, 22728, 20762441]
groups (zone, hour): 5,661; rides kept: 7,634,272
```

## 4. Loops against vectorized code, and column types

Command: `uv run python labs/089-pandas-polars-and-duckdb/slow_pandas.py` (part 1: the first 100,000 rides, median of 5 timed runs after a warm-up; the "month" column multiplies the time per row by 7,696,617, only the vectorized line was run on the month; part 2: the whole month, 18 columns without airport_fee, memory from `memory_usage(deep=True, index=False)`; group-by timings median of 5)

```
pandas 3.1.2, NumPy 2.5.5
=== Part 1: a loop over rows against one vectorized line (100,000 rides, median of 5 runs after a warm-up) ===
  answer of every way: 98,542 clean rides, 132,857,404 cents of fares
  way                   time  vs vectorized   month (7.7 M rows), estimated
  iterrows          4773.8 ms          2209x                         367.4 s
  apply(axis=1)      878.7 ms           407x                          67.6 s
  itertuples         168.7 ms            78x                          13.0 s
  lists + zip        139.2 ms            64x                          10.7 s
  vectorized           2.2 ms             1x                           0.2 s
  vectorized on the whole month, measured: 0.26 s

=== Part 2: smaller column types (the whole month, 7,696,617 rides) ===
  column                      type before      MB      type after      MB
  VendorID                          int64    58.7            int8     7.3
  tpep_pickup_datetime     datetime64[us]    58.7  datetime64[us]    58.7
  tpep_dropoff_datetime    datetime64[us]    58.7  datetime64[us]    58.7
  passenger_count                 float64    58.7            Int8    14.7
  trip_distance                   float64    58.7         float32    29.4
  RatecodeID                      float64    58.7            Int8    14.7
  store_and_fwd_flag                  str    67.0        category     7.3
  PULocationID                      int64    58.7           int16    14.7
  DOLocationID                      int64    58.7           int16    14.7
  payment_type                      int64    58.7            int8     7.3
  fare_amount                     float64    58.7         float64    58.7
  extra                           float64    58.7         float64    58.7
  mta_tax                         float64    58.7         float64    58.7
  tip_amount                      float64    58.7         float64    58.7
  tolls_amount                    float64    58.7         float64    58.7
  improvement_surcharge           float64    58.7         float64    58.7
  total_amount                    float64    58.7         float64    58.7
  congestion_surcharge            float64    58.7         float64    58.7
  all columns                              1065.2                   697.3   (1.5 times smaller)
  total_amount as float64: 121,688,527.92; stored as float32: 121,688,527.95 (off by +0.03); 9.95 as float32 = 9.949999809265137; the worst single value: 623,261.66 became 623,261.6875
  and the 8 money columns as whole cents in int32: all columns 469.8 MB (2.3 times smaller than at the start); the sum of total_amount in cents is exact: True
  zone names, one per ride: str (pandas 3 default) 178.0 MB, object 478.1 MB, category 14.7 MB (261 names, codes of type int16)
  zone names used by more than one zone id: {'Corona': [56, 57], "Governor's Island/Ellis Island/Liberty Island": [103, 104, 105]}
  mean fare per pickup zone, median of 5 runs:
    by zone name, object          599 ms   (261 groups)
    by zone name, str             258 ms   (261 groups)
    by zone name, category        136 ms   (261 groups)
    by zone id, int64             124 ms   (263 groups)
    by zone id, int16             121 ms   (263 groups)
```

## 5. A join by hand

Command: `uv run python labs/089-pandas-polars-and-duckdb/join_by_hand.py` (median of 5 runs after a warm-up; 3 runs for the nested loop above 4,000 orders; the right side shuffled with `random.Random(89)`)

```
orders 99,441, customers 99,441, items 112,650, payments 103,886 (lists of dicts, read with the csv module)

=== Our hash join against pandas merge ===
  orders x customers (one to one)    inner    99,441 rows   same as pandas: True
  orders x customers (one to one)    left     99,441 rows   same as pandas: True
  orders x items (one to many)       inner   112,650 rows   same as pandas: True
  orders x items (one to many)       left    113,425 rows   same as pandas: True
  items x payments (many to many)    inner   117,601 rows   same as pandas: True
  items x payments (many to many)    left    117,604 rows   same as pandas: True

=== GROUP BY without pandas ===
  items per order: 98,666 orders, the most items in one order: 21; same as pandas groupby: True

=== A missing key (two made-up rows on each side) ===
  our hash join : [{'k': 'x', 'a': 1, 'b': 20}]
  pandas merge  : [{'k': 'x', 'a': 1, 'b': 20}, {'k': nan, 'a': 2, 'b': 10}]

=== Time against size (median of 5 runs; nested loop up to 8,000 orders) ===
   orders n   comparisons n x n   nested loop x per step   hash join x per step  nested / hash
      1,000           1,000,000        133 ms                  0.8 ms                      164x
      2,000           4,000,000        560 ms       4.2x       1.7 ms       2.1x           329x
      4,000          16,000,000      2,198 ms       3.9x       3.5 ms       2.0x           632x
      8,000          64,000,000      8,957 ms       4.1x       7.3 ms       2.1x         1,224x
     16,000         256,000,000             -                 15.1 ms       2.1x              -
     32,000       1,024,000,000             -                 72.8 ms       4.8x              -
     64,000       4,096,000,000             -                144.1 ms       2.0x              -
     99,441       9,888,512,481             -                252.8 ms                         -
  pandas merge, the same 99,441 orders: 26.8 ms (our hash join is 9 times slower)
  the hash table of 99,441 customers: 12.0 MB (tracemalloc; the rows themselves are not copied, only referenced)

=== DuckDB's plan for orders JOIN customers (the join's box) ===
  Hash Join
  Join Type: INNER
  Conditions: customer_id = customer_id
```

A check that the jump of the hash join between 16,000 and 32,000 orders is not the garbage collector (a one-off script, not kept): the same timings with `gc.disable()` gave 7.1, 20.1, 44.5, 135.6 and 219.6 ms for 8,000, 16,000, 32,000, 64,000 and 99,441 orders; with the collector on, in the same run, 7.6, 16.0, 47.2, 123.8 and 237.5 ms. The cost per row grows from about 0.9 µs to about 2.3 µs either way, most likely because of the processor's caches.

## Extrapolation used on the page (not run)

The nested loop on all 99,441 orders: 8.957 s × (99,441 / 8,000)² = 8.957 s × 154.5 ≈ 1,384 s, about 23 minutes.
