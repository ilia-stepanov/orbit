# Results: Inside a Parquet file

Runs on this server on 2026-12-26: 2 × Intel Xeon E5-2698 v4 (80 hardware threads), Python 3.12.16, pyarrow 27.0.0. No database and no graphics card. Other programs shared the server, so every timing is a median: of 7 timed runs after one warm-up inside the script, and below again the median of three script runs. Sizes, bytes read and row groups were the same in every run. The trial files of these runs were written to a scratch folder with `--out`; the owner's default is `data/labs/087-inside-a-parquet-file/` (git-ignored).

The file opened: `data/raw/taxi/yellow_tripdata_2019-01.parquet`, the NYC TLC yellow taxi trips of January 2019 (110,439,634 bytes, 7,696,617 rows, 19 columns), downloaded in 'Files bigger than memory' from https://d37ci6vzurychx.cloudfront.net/trip-data/yellow_tripdata_2019-01.parquet.

## 1. The parts of the file

```bash
uv run python labs/087-inside-a-parquet-file/open_parquet.py
```

Three runs took 1.59, 1.54 and 1.61 s (`/usr/bin/time`), peak memory 1.56 GB (maximum resident set size). The output was identical in all three runs. Full output of one run:

```
=== 1. The two ends of the file ===
size of the file: 110,439,634 bytes
first 4 bytes: b'PAR1'
last 8 bytes: 5c 28 00 00 50 41 52 31  ->  footer length 10,332 bytes, then b'PAR1'
so the footer is bytes 110,429,294 to 110,439,625

=== 2. The footer, decoded by hand, against pyarrow ===
| what | our decoder | pyarrow |
|---|---|---|
| footer length (bytes) | 10332 | 10332 |
| format version | 1 | 1.0 |
| number of rows | 7,696,617 | 7,696,617 |
| number of row groups | 1 | 1 |
| schema elements (root + columns) | 20 | 20 |
| written by | parquet-cpp-arrow version 7.0.0 | parquet-cpp-arrow version 7.0.0 |
| extra keys (key-value metadata) | pandas, ARROW:schema | ARROW:schema, pandas |

=== 3. The schema: physical and logical types ===
| column | physical type | logical type | Arrow type | max definition level |
|---|---|---|---|---|
| VendorID | INT64 | None | int64 | 1 |
| tpep_pickup_datetime | INT64 | Timestamp(unit=microseconds, UTC=false) | timestamp[us] | 1 |
| tpep_dropoff_datetime | INT64 | Timestamp(unit=microseconds, UTC=false) | timestamp[us] | 1 |
| passenger_count | DOUBLE | None | double | 1 |
| trip_distance | DOUBLE | None | double | 1 |
| RatecodeID | DOUBLE | None | double | 1 |
| store_and_fwd_flag | BYTE_ARRAY | String | string | 1 |
| PULocationID | INT64 | None | int64 | 1 |
| DOLocationID | INT64 | None | int64 | 1 |
| payment_type | INT64 | None | int64 | 1 |
| fare_amount | DOUBLE | None | double | 1 |
| extra | DOUBLE | None | double | 1 |
| mta_tax | DOUBLE | None | double | 1 |
| tip_amount | DOUBLE | None | double | 1 |
| tolls_amount | DOUBLE | None | double | 1 |
| improvement_surcharge | DOUBLE | None | double | 1 |
| total_amount | DOUBLE | None | double | 1 |
| congestion_surcharge | DOUBLE | None | double | 1 |
| airport_fee | INT32 | Null | null | 1 |

=== 4. Row groups and column chunks ===
| row group | rows | MB before compression | MB in the file |
|---|---|---|---|
| 0 | 7,696,617 | 201.0 | 110.4 |

| column | codec | encodings (footer) | MB in file | MB before codec | ratio | dictionary page at byte | first data page at byte | pages (from their headers) |
|---|---|---|---|---|---|---|---|---|
| VendorID | GZIP | PLAIN_DICTIONARY/PLAIN/RLE | 1.0 | 1.9 | 1.8 | 4 | 49 | 1 dictionary/PLAIN_DICTIONARY, 3 data/PLAIN_DICTIONARY |
| tpep_pickup_datetime | GZIP | PLAIN_DICTIONARY/PLAIN/RLE/PLAIN | 26.4 | 60.5 | 2.3 | 1,041,826 | 1,617,287 | 1 dictionary/PLAIN_DICTIONARY, 1 data/PLAIN_DICTIONARY, 56 data/PLAIN |
| tpep_dropoff_datetime | GZIP | PLAIN_DICTIONARY/PLAIN/RLE/PLAIN | 27.4 | 60.5 | 2.2 | 27,395,764 | 27,979,821 | 1 dictionary/PLAIN_DICTIONARY, 1 data/PLAIN_DICTIONARY, 56 data/PLAIN |
| passenger_count | GZIP | PLAIN_DICTIONARY/PLAIN/RLE | 1.7 | 3.4 | 2.0 | 54,782,683 | 54,782,749 | 1 dictionary/PLAIN_DICTIONARY, 5 data/PLAIN_DICTIONARY |
| trip_distance | GZIP | PLAIN_DICTIONARY/PLAIN/RLE | 10.5 | 12.0 | 1.1 | 56,437,276 | 56,449,196 | 1 dictionary/PLAIN_DICTIONARY, 13 data/PLAIN_DICTIONARY |
| RatecodeID | GZIP | PLAIN_DICTIONARY/PLAIN/RLE | 0.4 | 1.0 | 2.7 | 66,936,076 | 66,936,134 | 1 dictionary/PLAIN_DICTIONARY, 4 data/PLAIN_DICTIONARY |
| store_and_fwd_flag | GZIP | PLAIN_DICTIONARY/PLAIN/RLE | 0.1 | 0.1 | 2.3 | 67,311,593 | 67,311,635 | 1 dictionary/PLAIN_DICTIONARY, 2 data/PLAIN_DICTIONARY |
| PULocationID | GZIP | PLAIN_DICTIONARY/PLAIN/RLE | 7.0 | 8.4 | 1.2 | 67,373,211 | 67,373,712 | 1 dictionary/PLAIN_DICTIONARY, 9 data/PLAIN_DICTIONARY |
| DOLocationID | GZIP | PLAIN_DICTIONARY/PLAIN/RLE | 7.7 | 8.7 | 1.1 | 74,369,554 | 74,370,039 | 1 dictionary/PLAIN_DICTIONARY, 10 data/PLAIN_DICTIONARY |
| payment_type | GZIP | PLAIN_DICTIONARY/PLAIN/RLE | 1.1 | 2.2 | 1.9 | 82,030,045 | 82,030,091 | 1 dictionary/PLAIN_DICTIONARY, 4 data/PLAIN_DICTIONARY |
| fare_amount | GZIP | PLAIN_DICTIONARY/PLAIN/RLE | 7.8 | 12.4 | 1.6 | 83,179,162 | 83,198,259 | 1 dictionary/PLAIN_DICTIONARY, 13 data/PLAIN_DICTIONARY |
| extra | GZIP | PLAIN_DICTIONARY/PLAIN/RLE | 0.3 | 0.9 | 3.3 | 90,968,542 | 90,968,740 | 1 dictionary/PLAIN_DICTIONARY, 6 data/PLAIN_DICTIONARY |
| mta_tax | GZIP | PLAIN_DICTIONARY/PLAIN/RLE | 0.1 | 0.3 | 3.1 | 91,246,257 | 91,246,355 | 1 dictionary/PLAIN_DICTIONARY, 5 data/PLAIN_DICTIONARY |
| tip_amount | GZIP | PLAIN_DICTIONARY/PLAIN/RLE | 7.6 | 11.5 | 1.5 | 91,334,281 | 91,343,705 | 1 dictionary/PLAIN_DICTIONARY, 12 data/PLAIN_DICTIONARY |
| tolls_amount | GZIP | PLAIN_DICTIONARY/PLAIN/RLE | 0.7 | 3.6 | 5.3 | 98,979,748 | 98,982,320 | 1 dictionary/PLAIN_DICTIONARY, 10 data/PLAIN_DICTIONARY |
| improvement_surcharge | GZIP | PLAIN_DICTIONARY/PLAIN/RLE | 0.0 | 0.1 | 2.3 | 99,663,450 | 99,663,499 | 1 dictionary/PLAIN_DICTIONARY, 3 data/PLAIN_DICTIONARY |
| total_amount | GZIP | PLAIN_DICTIONARY/PLAIN/RLE | 10.7 | 13.4 | 1.3 | 99,685,954 | 99,722,847 | 1 dictionary/PLAIN_DICTIONARY, 14 data/PLAIN_DICTIONARY |
| congestion_surcharge | GZIP | PLAIN_DICTIONARY/PLAIN/RLE | 0.0 | 0.0 | 2.0 | 110,411,726 | 110,411,765 | 1 dictionary/PLAIN_DICTIONARY, 1 data/PLAIN_DICTIONARY |
| airport_fee | GZIP | PLAIN_DICTIONARY/PLAIN/RLE | 0.0 | 0.0 | 0.5 | 110,429,141 | 110,429,175 | 1 dictionary/PLAIN_DICTIONARY, 1 data/PLAIN_DICTIONARY |

=== 5. Statistics of each column chunk (row group 0) ===
| column | min | max | nulls | values that are not null |
|---|---|---|---|---|
| VendorID | 1 | 5 | 0 | 7,696,617 |
| tpep_pickup_datetime | 2001-02-02 14:55:07 | 2088-01-24 00:25:39 | 0 | 7,696,617 |
| tpep_dropoff_datetime | 2001-02-02 15:07:27 | 2088-01-24 07:28:25 | 0 | 7,696,617 |
| passenger_count | -0.0 | 9.0 | 28,672 | 7,667,945 |
| trip_distance | -0.0 | 831.8 | 0 | 7,696,617 |
| RatecodeID | 1.0 | 99.0 | 28,672 | 7,667,945 |
| store_and_fwd_flag | N | Y | 28,672 | 7,667,945 |
| PULocationID | 1 | 265 | 0 | 7,696,617 |
| DOLocationID | 1 | 265 | 0 | 7,696,617 |
| payment_type | 0 | 4 | 0 | 7,696,617 |
| fare_amount | -362.0 | 623259.86 | 0 | 7,696,617 |
| extra | -60.0 | 535.38 | 0 | 7,696,617 |
| mta_tax | -0.5 | 60.8 | 0 | 7,696,617 |
| tip_amount | -63.5 | 787.25 | 0 | 7,696,617 |
| tolls_amount | -70.0 | 3288.0 | 0 | 7,696,617 |
| improvement_surcharge | -0.3 | 0.6 | 0 | 7,696,617 |
| total_amount | -362.8 | 623261.66 | 0 | 7,696,617 |
| congestion_surcharge | -0.0 | 2.5 | 4,884,887 | 2,811,730 |
| airport_fee | - | - | - | no min/max |

=== 6. The pickup time: a dictionary that fills up, then PLAIN ===
| page | starts at byte | type | encoding | values | bytes in file | bytes before codec |
|---|---|---|---|---|---|---|
| 0 | 1,041,826 | DICTIONARY_PAGE | PLAIN_DICTIONARY | 131,463 | 575,440 | 1,051,704 |
| 1 | 1,617,287 | DATA_PAGE | PLAIN_DICTIONARY | 364,544 | 765,016 | 820,915 |
| 2 | 2,382,370 | DATA_PAGE | PLAIN | 131,072 | 455,485 | 1,048,584 |
| 3 | 2,837,923 | DATA_PAGE | PLAIN | 131,072 | 453,495 | 1,048,584 |
| 57 | 26,978,059 | DATA_PAGE | PLAIN | 123,113 | 417,506 | 984,912 |

58 pages. The dictionary page holds 131,463 different pickup times = 1,051,704 bytes (8 bytes each), a little over the writer's limit of 1 MB, so the writer stopped adding to it and wrote the rest of the column PLAIN.

=== 7. The same rides written by today's pyarrow (defaults) ===
pyarrow 27.0.0
| written with | column | encodings | pages | values in the first data page | min/max in page headers | page index | MB |
|---|---|---|---|---|---|---|---|
| defaults | VendorID | PLAIN/RLE/RLE_DICTIONARY | 1 dictionary/PLAIN, 50 data_v2/RLE_DICTIONARY | 20,000 | yes | no | 0.2 |
| defaults | tpep_pickup_datetime | PLAIN/RLE/RLE_DICTIONARY | 1 dictionary/PLAIN, 19 data_v2/RLE_DICTIONARY, 32 data_v2/PLAIN | 20,000 | yes | no | 4.6 |
| defaults | fare_amount | PLAIN/RLE/RLE_DICTIONARY | 1 dictionary/PLAIN, 50 data_v2/RLE_DICTIONARY | 20,000 | yes | no | 1.4 |
| write_page_index=True | VendorID | PLAIN/RLE/RLE_DICTIONARY | 1 dictionary/PLAIN, 50 data_v2/RLE_DICTIONARY | 20,000 | no | yes | 0.2 |
| write_page_index=True | tpep_pickup_datetime | PLAIN/RLE/RLE_DICTIONARY | 1 dictionary/PLAIN, 19 data_v2/RLE_DICTIONARY, 32 data_v2/PLAIN | 20,000 | no | yes | 4.6 |
| write_page_index=True | fare_amount | PLAIN/RLE/RLE_DICTIONARY | 1 dictionary/PLAIN, 50 data_v2/RLE_DICTIONARY | 20,000 | no | yes | 1.4 |

=== 8. A tiny made-up file, decoded byte by byte ===
vendor written:    [1, 1, 2, 2, 2, 2, 1, 2]
dictionary page:   [1, 2]  (16 bytes)
data page codes:   [0, 0, 1, 1, 1, 1, 0, 1]  (bit width 1, 5 bytes in all)
decoded back:      [1, 1, 2, 2, 2, 2, 1, 2]

tip written:       [1.65, None, 0.0, None, None, 2.0, 1.0, None]
definition levels: [1, 0, 1, 0, 0, 1, 1, 0]  (header says 4 nulls)
values stored:     [1.65, 0.0, 2.0, 1.0]  (nulls take no room among the values)

extras written:    [['toll', 'airport'], [], None, ['night', None]]
column path:       extras.list.element, max repetition level 1, max definition level 3
repetition levels: [0, 1, 0, 0, 0, 1]
definition levels: [3, 3, 1, 0, 3, 2]
values stored:     ['toll', 'airport', 'night']

=== 9. Physical and logical types (a small made-up table) ===
| written with | column | physical type | logical type | read back as | the stored number (min) |
|---|---|---|---|---|---|
| default | price | FIXED_LEN_BYTE_ARRAY | Decimal(precision=10, scale=2) | decimal128(10, 2) | - |
| default | day | INT32 | Date | date32[day] | 17744 |
| default | pickup_us | INT64 | Timestamp(unit=microseconds, UTC=false) | timestamp[us] | 1547541000000000 |
| default | pickup_ns | INT64 | Timestamp(unit=nanoseconds, UTC=false) | timestamp[ns] | 1547541000000000000 |
| default | pickup_ny | INT64 | Timestamp(unit=microseconds, UTC=true) | timestamp[us, tz=America/New_York] | 1547559000000000 |
| default | passengers | INT32 | Int(bitWidth=8, isSigned=true) | int8 | 1 |
| default | paid_cash | BOOLEAN | None | bool | - |
| default | zone | BYTE_ARRAY | String | string | - |
| store_decimal_as_integer=True | price | INT64 | Decimal(precision=10, scale=2) | decimal128(10, 2) | 1250 |

=== 10. Where min/max statistics stop helping ===
the pickup times of the whole month span 2001-02-02 14:55:07 .. 2088-01-24 00:25:39
  one wrong ride in 2001 and one in 2088 make the range 87 years wide: a filter on any
  day between them must read the row group

| case | values written | min stored | max stored |
|---|---|---|---|
| short texts | ['10', '9', '100'] | '10' | '9' |
| a text of 4,096 bytes | 1 text of 4,096 bytes | 'aaaaaaaaaaaa' | 'aaaaaaaaaaaa' |
| a text of 4,097 bytes | 1 text of 4,097 bytes | none | none |

```

## 2. Skipping row groups, and projection

```bash
uv run python labs/087-inside-a-parquet-file/skipping.py      # 7 timed runs per number
```

Three runs took 25.9, 25.8 and 26.6 s (`/usr/bin/time`), peak memory 3.6 GB (maximum resident set size: the month in memory, plus a shuffled and a sorted copy of it). Every pyarrow reader and writer ran on one core (`pa.set_cpu_count(1)`, `pa.set_io_thread_count(1)`). "MB read" is the growth of `rchar` in `/proc/self/io` during one read. All copies are written with zstd; copies b, c and d have 250,000 rides per row group (31 groups).

The question: the pickup time and fare of the rides picked up on 2019-01-15, `filters=[("tpep_pickup_datetime", ">=", 2019-01-15), ("tpep_pickup_datetime", "<", 2019-01-16)]`. The answer, the same from every copy: 267,370 rides, fares adding up to 3,323,684.33.

### Medians of the three runs

| Copy | MB | Write (s) | Row groups that may match (footer) | Row groups pyarrow reads | MB read | Time (ms) |
|---|---|---|---|---|---|---|
| a. downloaded order, 1 row group | 113.9 | 2.9 | 1 of 1 | 1 | 35.5 | 176.0 |
| b. downloaded order, 31 row groups | 108.9 | 2.8 | 15 of 31 | 15 | 16.8 | 55.9 |
| c. shuffled, 31 row groups | 168.2 | 3.7 | 31 of 31 | 31 | 63.1 | 163.4 |
| d. sorted by pickup time, 31 row groups | 104.1 | 2.8 | 2 of 31 | 2 | 1.9 | 13.0 |
| the downloaded file (gzip, 1 row group) | 110.4 | - | 1 of 1 | 1 | 34.2 | 300.2 |
| d, but read whole and filter afterwards | - | - | - | 31 (all) | 29.8 | 119.9 |

| Projection on copy d, same filter | Columns returned | MB read | Time (ms) |
|---|---|---|---|
| 2 columns (pickup time, fare) | 2 | 1.9 | 13.5 |
| all 19 columns | 19 | 6.7 | 61.8 |

Ratios used on the page: sorted with skipping against one row group, 176.0 / 13.0 ≈ 13.5 times faster and 35.5 / 1.9 ≈ 19 times fewer bytes; against reading the two columns of the same sorted file whole and filtering afterwards, 119.9 / 13.0 ≈ 9 times faster and 29.8 / 1.9 ≈ 16 times fewer bytes.

### The three runs (time in ms)

| Copy | Run 1 | Run 2 | Run 3 |
|---|---|---|---|
| a. downloaded order, 1 row group | 176.0 | 175.5 | 185.2 |
| b. downloaded order, 31 row groups | 65.0 | 52.5 | 55.9 |
| c. shuffled, 31 row groups | 163.4 | 159.5 | 167.9 |
| d. sorted by pickup time, 31 row groups | 13.0 | 12.9 | 13.4 |
| the downloaded file (gzip, 1 row group) | 301.1 | 296.4 | 300.2 |
| d, but read whole and filter afterwards | 119.9 | 118.7 | 123.6 |
| projection, 2 columns | 13.0 | 13.5 | 13.5 |
| projection, 19 columns | 62.1 | 60.7 | 61.8 |

Write times (s): a 2.9 / 2.8 / 2.9; b 2.7 / 2.8 / 2.8; c 3.7 / 3.5 / 3.9; d 2.8 / 2.9 / 2.8.

Full output of run 1:

```
7,696,617 rides, 19 columns, 1103 MB in memory

Copy d, sorted: min and max pickup time of some row groups (from the footer)
| row group | rides | min pickup | max pickup |
|---|---|---|---|
| 0 | 250,000 | 2001-02-02 14:55:07 | 2019-01-02 11:29:16 |
| 1 | 250,000 | 2019-01-02 11:29:17 | 2019-01-03 15:00:47 |
| 2 | 250,000 | 2019-01-03 15:00:47 | 2019-01-04 16:42:22 |
| 13 | 250,000 | 2019-01-14 17:57:44 | 2019-01-15 17:35:48 |
| 14 | 250,000 | 2019-01-15 17:35:49 | 2019-01-16 16:16:25 |
| 15 | 250,000 | 2019-01-16 16:16:26 | 2019-01-17 14:37:14 |
| 29 | 250,000 | 2019-01-30 13:51:33 | 2019-01-31 11:27:03 |
| 30 | 196,617 | 2019-01-31 11:27:03 | 2088-01-24 00:25:39 |

sorting_columns noted in the footer of copy d: (SortingColumn(column_index=1, descending=False, nulls_first=False),)

The question: pickup time and fare of the rides of 2019-01-15
The answer (the same from every copy): 267,370 rides, fares adding up to 3,323,684.33

| copy | MB | write (s) | row groups that may match (footer) | row groups pyarrow reads | MB read | time (ms, median of 7) |
|---|---|---|---|---|---|---|
| a. downloaded order, 1 row group | 113.9 | 2.9 | 1 of 1 | 1 | 35.5 | 176.0 |
| b. downloaded order, 31 row groups | 108.9 | 2.7 | 15 of 31 | 15 | 16.8 | 65.0 |
| c. shuffled, 31 row groups | 168.2 | 3.7 | 31 of 31 | 31 | 63.1 | 163.4 |
| d. sorted by pickup time, 31 row groups | 104.1 | 2.8 | 2 of 31 | 2 | 1.9 | 13.0 |
| the downloaded file (gzip, 1 row group) | 110.4 | - | 1 of 1 | 1 | 34.2 | 301.1 |
| d, but read whole and filter afterwards | - | - | - | 31 (all) | 29.8 | 119.9 |

Projection: the rides of the 15th from copy d, with two columns or all of them
| columns asked for | columns returned | MB read | time (ms, median of 7) |
|---|---|---|---|
| 2 columns (pickup time, fare) | 2 | 1.9 | 13.0 |
| all 19 columns | 19 | 6.7 | 62.1 |

```

## 3. Smaller checks behind sentences on the page

pyarrow 27's default row group size, on the whole month (one run; sizes do not depend on load):

```bash
uv run python -c "
import pyarrow.parquet as pq
t = pq.read_table('data/raw/taxi/yellow_tripdata_2019-01.parquet', columns=['VendorID', 'PULocationID'])
pq.write_table(t, '/tmp/def.parquet')
m = pq.ParquetFile('/tmp/def.parquet').metadata
print(m.num_row_groups, [m.row_group(i).num_rows for i in range(m.num_row_groups)])
"
# 8 [1048576, 1048576, 1048576, 1048576, 1048576, 1048576, 1048576, 356585]
```

A Bloom filter is written when asked for (`bloom_filter_options`), here for 100,000 rides:

```bash
uv run python -c "
import pyarrow.parquet as pq
t = pq.read_table('data/raw/taxi/yellow_tripdata_2019-01.parquet', columns=['VendorID', 'PULocationID']).slice(0, 100000)
pq.write_table(t, '/tmp/bf.parquet', bloom_filter_options={'PULocationID': {'ndv': 300, 'fpp': 0.01}})
c = pq.ParquetFile('/tmp/bf.parquet').metadata.row_group(0).column(1)
print(c.bloom_filter_offset, c.bloom_filter_length)
"
# 124874 528
```

The settings and defaults quoted on the page come from `help(pyarrow.parquet.write_table)` in pyarrow 27.0.0: `row_group_size` (default: the smaller of the table's rows and 1024 × 1024), `data_page_size` (1 MB), `max_rows_per_page` (20,000), `dictionary_pagesize_limit` (1 MB), `data_page_version` ("2.0"), `write_page_index` (False; "the page index is not yet used on the read side by PyArrow"), `store_decimal_as_integer` (False), `sorting_columns` ("the writer does not sort the data nor does it verify that the data is sorted").
