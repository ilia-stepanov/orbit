# Results: File formats

Three runs of each script on this server on 2026-12-26: 2 × Intel Xeon E5-2698 v4 (80 hardware threads), Python 3.12.16, pyarrow 27.0.0, fastavro 1.14.0, pandas 3.1.2. No database and no graphics card. Other programs shared the server, so every timing is a median: of 5 timed runs after one warm-up inside the script (3 for the Avro pieces), and below again the median of the three script runs. Sizes and bytes read were the same in every run.

The trial files of these runs were written to a scratch folder with `--out`; the owner's default is `data/labs/086-file-formats/` (git-ignored).

## 1. Size, write, read all, read one column

```bash
uv run python labs/086-file-formats/formats.py      # 1,000,000 rides, 5 timed runs per number
```

One run took 555.5, 565.1 and 567.8 s (about 9.5 minutes; `/usr/bin/time`), with a peak memory of 4.6 GB (maximum resident set size). The quick version for the practice, `--rows 200000 --runs 3`, took 82.6 s.

The table: the first 1,000,000 rides of `data/raw/taxi/yellow_tripdata_2019-01.parquet`, 18 columns (`airport_fee`, empty in all of 2019, dropped), 143.2 MB as an Arrow table in memory. Every pyarrow reader and writer ran on one core (`pa.set_cpu_count(1)`, `pa.set_io_thread_count(1)`), as fastavro does. "Bytes read" is the growth of `rchar` in `/proc/self/io` during one read of the column `fare_amount`. gzip and deflate at level 6; ORC's zlib with pyarrow's default strategy ("speed").

### Medians of the three runs

| Format | Size (MB) | Size vs CSV | Write (s) | Read all (s) | Read one column (ms) | Bytes read for one column (MB) |
|---|---|---|---|---|---|---|
| CSV | 103.7 | 1.00 | 1.24 | 0.64 | 227.6 | 103.7 |
| CSV + gzip | 18.1 | 0.17 | 4.40 | 0.64 | 256.4 | 18.1 |
| JSON Lines | 416.2 | 4.01 | 6.24 | 2.52 | 1199.6 | 416.2 |
| JSON Lines + gzip | 25.7 | 0.25 | 9.38 | 2.52 | 1221.8 | 25.7 |
| Avro | 104.9 | 1.01 | 10.85 | 7.96 | 5566.9 | 104.9 |
| Avro + deflate | 28.3 | 0.27 | 13.83 | 8.24 | 5833.4 | 28.3 |
| Parquet | 23.6 | 0.23 | 0.29 | 0.06 | 3.5 | 1.5 |
| Parquet + snappy | 18.5 | 0.18 | 0.33 | 0.09 | 4.3 | 1.4 |
| Parquet + zstd | 14.7 | 0.14 | 0.38 | 0.09 | 4.8 | 1.0 |
| Parquet + gzip | 14.3 | 0.14 | 1.50 | 0.16 | 11.3 | 1.0 |
| ORC | 94.3 | 0.91 | 0.67 | 0.11 | 1.6 | 8.0 |
| ORC + snappy | 25.0 | 0.24 | 0.62 | 0.18 | 8.9 | 2.1 |
| ORC + zstd | 16.0 | 0.15 | 0.73 | 0.17 | 11.6 | 1.0 |
| ORC + zlib | 16.4 | 0.16 | 1.16 | 0.24 | 14.6 | 1.5 |

### The three runs (write s / read all s / read one column ms)

| Format | Run 1 | Run 2 | Run 3 |
|---|---|---|---|
| CSV | 1.20 / 0.64 / 221.1 | 1.24 / 0.60 / 230.2 | 1.29 / 0.65 / 227.6 |
| CSV + gzip | 4.38 / 0.62 / 245.1 | 4.40 / 0.64 / 265.5 | 4.51 / 0.68 / 256.4 |
| JSON Lines | 6.10 / 2.52 / 1199.6 | 6.24 / 2.44 / 1196.7 | 6.46 / 2.69 / 1290.5 |
| JSON Lines + gzip | 9.38 / 2.53 / 1224.6 | 9.37 / 2.49 / 1220.5 | 9.43 / 2.52 / 1221.8 |
| Avro | 10.55 / 7.89 / 5398.7 | 10.92 / 7.96 / 5675.1 | 10.85 / 8.26 / 5566.9 |
| Avro + deflate | 13.54 / 8.24 / 5833.4 | 13.99 / 8.26 / 5861.4 | 13.83 / 8.14 / 5829.4 |
| Parquet | 0.29 / 0.06 / 3.5 | 0.30 / 0.06 / 3.8 | 0.29 / 0.06 / 3.2 |
| Parquet + snappy | 0.33 / 0.09 / 4.3 | 0.33 / 0.09 / 4.6 | 0.32 / 0.09 / 4.3 |
| Parquet + zstd | 0.37 / 0.09 / 4.8 | 0.38 / 0.10 / 5.0 | 0.38 / 0.09 / 4.7 |
| Parquet + gzip | 1.50 / 0.16 / 11.0 | 1.52 / 0.16 / 11.3 | 1.47 / 0.15 / 11.3 |
| ORC | 0.69 / 0.12 / 1.5 | 0.67 / 0.11 / 1.7 | 0.64 / 0.10 / 1.6 |
| ORC + snappy | 0.62 / 0.18 / 9.3 | 0.64 / 0.18 / 8.9 | 0.62 / 0.17 / 8.8 |
| ORC + zstd | 0.73 / 0.17 / 11.7 | 0.73 / 0.17 / 11.6 | 0.72 / 0.17 / 11.6 |
| ORC + zlib | 1.16 / 0.26 / 14.6 | 1.23 / 0.24 / 16.3 | 1.16 / 0.24 / 14.3 |

### Two checks behind the explanations on the page

Why Parquet without a codec is so small, and ORC without a codec is not (one run; sizes do not depend on load):

```bash
uv run python -c "
import sys; sys.path.insert(0, 'labs/086-file-formats'); import formats as F
import pyarrow as pa, pyarrow.parquet as pq, pyarrow.orc as orc, pyarrow.compute as pc
t = F.load_rides(1_000_000)
for d in (True, False):
    b = pa.BufferOutputStream(); pq.write_table(t, b, compression='none', use_dictionary=d)
    print('Parquet, no codec, use_dictionary', d, b.getvalue().size / 1e6, 'MB')
for th in (0.0, 1.0):
    b = pa.BufferOutputStream(); orc.write_table(t, b, dictionary_key_size_threshold=th)
    print('ORC, no codec, dictionary_key_size_threshold', th, b.getvalue().size / 1e6, 'MB')
print('different fares:', pc.count_distinct(t['fare_amount']).as_py())
"
```

```
Parquet, no codec, use_dictionary True 23.593382 MB
Parquet, no codec, use_dictionary False 133.078556 MB
ORC, no codec, dictionary_key_size_threshold 0.0 94.302447 MB
ORC, no codec, dictionary_key_size_threshold 1.0 93.320803 MB
different fares: 3003
```

Parquet's dictionary encoding is what makes it small before compression (without it, 133.1 MB, more than the CSV). ORC's dictionary applies to text columns only, so switching it on changes little: its 11 double columns stay plain 8-byte values.

## 2. Splitting and schemas

```bash
uv run python labs/086-file-formats/split_and_schema.py
```

One run took 125.2, 128.8 and 121.9 s (about 2 minutes), peak memory 3.4 GB. (These are the three runs after the last change to the script, which made part 2 write its gzip file at level 6, like `formats.py`; three earlier runs with pyarrow's default gzip level gave the same results within the noise.)

| What (seconds, median of 5 inside each run; Avro median of 3) | Run 1 | Run 2 | Run 3 | Median |
|---|---|---|---|---|
| CSV, 1 process | 0.36 | 0.37 | 0.36 | **0.36** |
| CSV, 2 processes | 0.19 | 0.20 | 0.20 | **0.20** |
| CSV, 4 processes | 0.08 | 0.08 | 0.08 | **0.08** |
| JSON Lines, 1 process | 1.82 | 1.95 | 1.95 | **1.95** |
| JSON Lines, 2 processes | 1.10 | 1.01 | 1.15 | **1.10** |
| JSON Lines, 4 processes | 0.63 | 0.53 | 0.63 | **0.63** |
| gzip CSV decompressed from byte 0 (one run each) | 0.34 | 0.38 | 0.34 | **0.34** |
| pyarrow CSV reader, 8 threads, `newlines_in_values=False` | 0.10 | 0.11 | 0.10 | **0.10** |
| pyarrow CSV reader, 8 threads, `newlines_in_values=True` | 0.17 | 0.18 | 0.16 | **0.17** |
| pyarrow CSV reader, 1 thread | 0.61 | 0.67 | 0.61 | **0.61** |
| Avro + deflate, 1 process | 8.28 | 8.00 | 7.55 | **8.00** |
| Avro + deflate, 4 processes | 2.23 | 2.13 | 2.09 | **2.13** |

Every split gave the same answer as one reader of the whole file: 1,000,000 rides and a total fare of 12,668,618.75. Everything else in the output (the gzip errors, the reviews cut into pieces, the blocks, the row groups, the types, the schema evolution) was the same in all three runs, except the Avro sync marker, which is new random bytes in every file.

### The output of run 1

```
1,000,000 rides, 18 columns

=== Part 1: CSV and JSON Lines, cut into byte ranges at line breaks ===
  the answer to find: 1,000,000 rides, total fare 12,668,618.75
  CSV        1 process(es):  0.36 s (median of 5), same answer
  CSV        2 process(es):  0.19 s (median of 5), same answer
  CSV        4 process(es):  0.08 s (median of 5), same answer
  JSON Lines 1 process(es):  1.82 s (median of 5), same answer
  JSON Lines 2 process(es):  1.10 s (median of 5), same answer
  JSON Lines 4 process(es):  0.63 s (median of 5), same answer

=== Part 2: the same CSV compressed with gzip ===
  rides.csv.gz: 18,133,644 bytes; try to decompress from byte 9,066,822
  as gzip: zlib.error: Error -3 while decompressing data: incorrect header check
  as raw deflate: zlib.error: Error -3 while decompressing data: invalid block type
  from byte 0: 103,740,690 bytes of text in 0.34 s, one core, in order

=== Part 3: a CSV file whose values contain line breaks (the shop's reviews) ===
  data/raw/olist/olist_order_reviews_dataset.csv: 104,719 lines after the header, but 99,224 records
  cut into   2: 99,224 records, 0 broken, in 0 of the 2 pieces
  cut into   8: 99,224 records, 0 broken, in 0 of the 8 pieces
  cut into  64: 99,227 records, 7 broken, in 6 of the 64 pieces
  cut into 256: 99,231 records, 12 broken, in 8 of the 256 pieces
  a broken record: ['32301d938b0be55ff998110fa2de27c6', '0ff91985e1cbf76b8e97b408d735f7b6', '3', '']

=== Part 4: pyarrow's CSV reader with 8 threads ===
  newlines_in_values=False: 0.10 s (median of 5)
  newlines_in_values=True : 0.17 s (median of 5)
  one thread, for comparison:  0.61 s (median of 5)

=== Part 5: Avro: blocks, sync markers, and 4 processes ===
  data/labs/086-file-formats/split/rides.deflate.avro: 28,325,300 bytes, header 1,016 bytes
  sync marker (16 random bytes, written after the header and every block): 21a03404d2e0834142f09a093a69b919
  6,536 blocks; the first three: 153 rides at byte 1,016, 153 rides at byte 5,353, 153 rides at byte 9,676
  every block is compressed with deflate on its own, so the file stays splittable
  1 process(es):  8.28 s (median of 3), same answer
  4 process(es):  2.23 s (median of 3), same answer

=== Part 6: Parquet row groups and ORC stripes ===
  the downloaded rides file: 7,696,617 rows in 1 row group: one piece, so one reader
  row group 0: 250,000 rows, starts at byte 4
  row group 1: 250,000 rows, starts at byte 4,429,084
  row group 2: 250,000 rows, starts at byte 8,701,960
  row group 3: 250,000 rows, starts at byte 12,907,968
  4 processes, one row group each: same answer
  ORC with 8 MB stripes: 2 stripes of [527360, 472640] rows; 2 processes: same answer

=== Part 7: which formats keep the types (the shop's orders) ===
  99,441 orders; written: customer_zip_code_prefix = 03149 (string), order_purchase_timestamp (timestamp[us])
  CSV, pandas.read_csv               zip 3149      int64    | time '2017-10-02 10:56:33.000000'   str
  CSV, pyarrow.csv.read_csv          zip 3149      int64    | time '2017-10-02 10:56:33'          timestamp[ns]
  CSV, Python's csv module           zip '03149'   str      | time '2017-10-02 10:56:33.000000'   str
  JSON Lines, pyarrow.json.read_json zip '03149'   string   | time '2017-10-02T10:56:33.000'      string
  Avro, fastavro                     zip '03149'   str      | time '2017-10-02 10:56:33'          datetime
  Parquet, pyarrow                   zip '03149'   string   | time '2017-10-02 10:56:33'          timestamp[us]
  ORC, pyarrow                       zip '03149'   string   | time '2017-10-02 10:56:33'          timestamp[ns]
  the schema at the top of the Avro file: {"type": "record", "name": "Order", "fields": [{"name": "order_id", "type": "string"}, {"name": "customer_zip_code_prefix", "type": "string"}, {"name"...

=== Part 8: Avro schema evolution (three made-up orders) ===
  old file, read with the new schema: [{'order_id': 'o1', 'price': 10.0, 'currency': 'BRL'}, {'order_id': 'o2', 'price': 20.0, 'currency': 'BRL'}, {'order_id': 'o3', 'price': 30.0, 'currency': 'BRL'}]
  a new field without a default: SchemaResolutionError: No default value for field seller_id in Order
wall 125.18 s, max RSS 3431060 KB
```

## The output of run 1 of formats.py

```
Table: 1,000,000 rides x 18 columns
In memory as an Arrow table: 143.2 MB
Every timing is the median of 5 runs after one warm-up run.

  CSV                   103.7 MB   write   1.20 s   read all   0.64 s   read one column   221.1 ms,   103.7 MB read
  CSV + gzip             18.1 MB   write   4.38 s   read all   0.62 s   read one column   245.1 ms,    18.1 MB read
  JSON Lines            416.2 MB   write   6.10 s   read all   2.52 s   read one column  1199.6 ms,   416.2 MB read
  JSON Lines + gzip      25.7 MB   write   9.38 s   read all   2.53 s   read one column  1224.6 ms,    25.7 MB read
  Avro                  104.9 MB   write  10.55 s   read all   7.89 s   read one column  5398.7 ms,   104.9 MB read
  Avro + deflate         28.3 MB   write  13.54 s   read all   8.24 s   read one column  5833.4 ms,    28.3 MB read
  Parquet                23.6 MB   write   0.29 s   read all   0.06 s   read one column     3.5 ms,     1.5 MB read
  Parquet + snappy       18.5 MB   write   0.33 s   read all   0.09 s   read one column     4.3 ms,     1.4 MB read
  Parquet + zstd         14.7 MB   write   0.37 s   read all   0.09 s   read one column     4.8 ms,     1.0 MB read
  Parquet + gzip         14.3 MB   write   1.50 s   read all   0.16 s   read one column    11.0 ms,     1.0 MB read
  ORC                    94.3 MB   write   0.69 s   read all   0.12 s   read one column     1.5 ms,     8.0 MB read
  ORC + snappy           25.0 MB   write   0.62 s   read all   0.18 s   read one column     9.3 ms,     2.1 MB read
  ORC + zstd             16.0 MB   write   0.73 s   read all   0.17 s   read one column    11.7 ms,     1.0 MB read
  ORC + zlib             16.4 MB   write   1.16 s   read all   0.26 s   read one column    14.6 ms,     1.5 MB read

| Format | Size (MB) | Size vs CSV | Write (s) | Read all (s) | Read one column (ms) | Bytes read for one column (MB) |
|---|---|---|---|---|---|---|
| CSV | 103.7 | 1.00 | 1.20 | 0.64 | 221.1 | 103.7 |
| CSV + gzip | 18.1 | 0.17 | 4.38 | 0.62 | 245.1 | 18.1 |
| JSON Lines | 416.2 | 4.01 | 6.10 | 2.52 | 1199.6 | 416.2 |
| JSON Lines + gzip | 25.7 | 0.25 | 9.38 | 2.53 | 1224.6 | 25.7 |
| Avro | 104.9 | 1.01 | 10.55 | 7.89 | 5398.7 | 104.9 |
| Avro + deflate | 28.3 | 0.27 | 13.54 | 8.24 | 5833.4 | 28.3 |
| Parquet | 23.6 | 0.23 | 0.29 | 0.06 | 3.5 | 1.5 |
| Parquet + snappy | 18.5 | 0.18 | 0.33 | 0.09 | 4.3 | 1.4 |
| Parquet + zstd | 14.7 | 0.14 | 0.37 | 0.09 | 4.8 | 1.0 |
| Parquet + gzip | 14.3 | 0.14 | 1.50 | 0.16 | 11.0 | 1.0 |
| ORC | 94.3 | 0.91 | 0.69 | 0.12 | 1.5 | 8.0 |
| ORC + snappy | 25.0 | 0.24 | 0.62 | 0.18 | 9.3 | 2.1 |
| ORC + zstd | 16.0 | 0.15 | 0.73 | 0.17 | 11.7 | 1.0 |
| ORC + zlib | 16.4 | 0.16 | 1.16 | 0.26 | 14.6 | 1.5 |
wall 555.54 s, max RSS 4584056 KB
```
