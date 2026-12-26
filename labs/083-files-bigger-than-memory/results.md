# Results: Files bigger than memory

Measured on the DGX-1 server on 2026-12-26 (Python 3.12, pandas 3.1, pyarrow 27.0.0, DuckDB 2.0.1), while other programs shared the processors. The input is the month of New York yellow-taxi trips of January 2019: `data/raw/taxi/yellow_tripdata_2019-01.parquet` (110,439,634 bytes, 7,696,617 rows, 19 columns, one row group) and the same month as CSV, `data/raw/taxi/yellow_tripdata_2019-01.csv` (702,894,041 bytes, written by `uv run python -m orbit.pipelines.rides_stream make-csv` in 10.6 s, one run, peak 314 MB).

MB here is a megabyte of 1,048,576 bytes. **Peak** is VmHWM from `/proc/self/status`, read inside a fresh Python process per run; **baseline** is the same process after its imports and before reading any data. Times leave out starting Python and the imports. Each number is the median of the runs given.

## Every way to read the month

Command: `uv run python labs/083-files-bigger-than-memory/measure.py` (all ways; the raw medians are appended to `runs.jsonl`). One way: `... measure.py WAY`.

| Way (name in measure.py) | Runs | Baseline | Peak | Time |
|---|---|---|---|---|
| pandas, the whole Parquet month (`pandas_parquet`) | 5 | 97 MB | 2,459 MB | 0.44 s |
| pandas, the whole Parquet month, 4 columns (`pandas_parquet_four`) | 5 | 97 MB | 672 MB | 0.33 s |
| pandas, the whole CSV month (`pandas_csv`) | 5 | 97 MB | 2,800 MB | 5.82 s |
| pandas, the whole CSV month, then sorted by pickup time (`pandas_csv_sort`) | 3 | 97 MB | 4,605 MB | 11.63 s |
| Python lists, the whole CSV month, `sorted()` (`python_sort`) | 1 | 18 MB | 5,715 MB | 30.82 s |
| pyarrow `iter_batches`, 19 columns, default settings (`arrow_batches`) | 5 | 74 MB | 422 MB | 1.07 s |
| pyarrow `iter_batches`, 4 columns (`arrow_batches_four`) | 5 | 74 MB | 155 MB | 0.77 s |
| pyarrow `iter_batches`, 19 columns, `pre_buffer=False`, `buffer_size=1 MB`, batches of 10,000, `ARROW_DEFAULT_MEMORY_POOL=system` (`arrow_batches_tuned`) | 5 | 74 MB | 133 MB | 1.96 s |
| pandas `read_csv(chunksize=100_000)`, the job's rules, totals, pickups per zone (`pandas_chunks`) | 3 | 97 MB | 156 MB | 3.58 s |
| csv module, `rides_stream.summarize()`: rules, totals, zones (`csv_stream`) | 3 | 18 MB | 19 MB | 32.67 s |
| the whole job, `rides_stream.run()`, runs of 100,000 rows: 77 runs (`job`) | 3 | 18 MB | 95 MB | 102.80 s |
| the whole job, runs of 20,000 rows: 385 runs (`job_small_runs`) | 1 | 18 MB | 41 MB | 96.78 s |
| the whole job, runs of 500,000 rows: 16 runs (`job_big_runs`) | 1 | 18 MB | 389 MB | 102.84 s |
| sum of all fares from a list of 7.7 million floats (`list_sum`) | 3 | 20 MB | 315 MB | 10.59 s |
| the same sum from a generator expression (`gen_sum`) | 3 | 19 MB | 19 MB | 10.13 s |

Ranges (min to max over the runs) are in `runs.jsonl`.

## The budget of 256 MB, enforced

```bash
systemd-run --user --scope --quiet -p MemoryMax=256M -p MemorySwapMax=0 \
  uv run python labs/083-files-bigger-than-memory/measure.py --one pandas_parquet   # exit code 137
systemd-run --user --scope --quiet -p MemoryMax=256M -p MemorySwapMax=0 \
  uv run python labs/083-files-bigger-than-memory/measure.py --one arrow_batches    # exit code 137
systemd-run --user --scope --quiet -p MemoryMax=256M -p MemorySwapMax=0 \
  uv run python labs/083-files-bigger-than-memory/measure.py --one arrow_batches_four  # exit 0, peak 154 MB
systemd-run --user --scope --quiet -p MemoryMax=256M -p MemorySwapMax=0 \
  uv run python -m orbit.pipelines.rides_stream run                                 # exit 0, peak 94 MB, 101.4 s
```

Exit code 137 = 128 + 9: the kernel's out-of-memory killer ended the process with signal 9.

An address-space limit (`prlimit --as=268435456`) is the wrong tool: `import pandas` alone reserved 2,914,460 kB of addresses (VmPeak) while using 98,632 kB (VmHWM), and failed at once under the limit with "OpenBLAS error: Memory allocation still failed".

## Bytes per row and per value

100,000 rows of the CSV, measured with tracemalloc. Command: `uv run python labs/083-files-bigger-than-memory/bytes_per_row.py`.

| Structure | Bytes |
|---|---|
| a row in the CSV file | 91 per row |
| a row as a list of 19 texts (`csv.reader`) | 721 per row |
| a row as a tuple of 19 texts | 665 per row |
| a row as a dictionary (`csv.DictReader`) | 937 per row |
| a fare in a list of floats | 32 per value |
| a fare in `array.array("d")` or a NumPy float64 array | 8 per value |
| a fare in a NumPy float32 array | 4 per value |
| a zone number in a NumPy uint16 array | 2 per value |

`pyarrow.parquet.read_table()` of the whole month: 1,051 MB of Arrow data, peak 1,381 MB; after `.to_pandas()` the peak was 2,445 MB (both copies existed for a moment); the DataFrame alone, 1,241 MB.

```bash
uv run python -c "
import pyarrow.parquet as pq
peak = lambda: [int(l.split()[1]) // 1024 for l in open('/proc/self/status') if l.startswith('VmHWM')][0]
t = pq.read_table('data/raw/taxi/yellow_tripdata_2019-01.parquet')
print('arrow table', t.nbytes // 2**20, 'MB, peak', peak())
df = t.to_pandas()
print('after to_pandas: peak', peak(), 'MB; DataFrame', df.memory_usage(deep=True).sum() // 2**20, 'MB')
"
```

## The answers, and the exact check

Command: `uv run python labs/083-files-bigger-than-memory/check_exact.py` (about 2 minutes). It runs the job into a temporary lake and compares every answer with DuckDB on the Parquet file and with a full pandas read. Result: **19 of 19 checks agree**.

- Rows in 7,696,617; good 7,688,947; rejected 7,670 (negative fare 7,129, negative total 7,127, pickup outside January 2019 537, drop-off before pickup 4; a row can have two reasons).
- Fares $96,499,088.83; paid in all $121,758,620.81 (good rides only).
- Kept but suspicious: zero distance 53,627; rows earlier than the row before them in the file 2,956,241.
- 744 hours; 24-hour moving average of trips per hour: busiest window ends 2019-01-26 04h (13,058.25), quietest ends 2019-01-02 05h (5,659.21); at 23:00 on 1 January: 7,883.125.
- Busiest pickup zones: 237 Upper East Side South 332,541; 236 Upper East Side North 323,104; 161 Midtown Center 312,644; 162 Midtown East 277,281; 230 Times Sq/Theatre District 263,902; 186 Penn Station/Madison Sq West 260,829; 48 Clinton East 241,115; 170 Murray Hill 239,460; 234 Union Sq 237,750; 142 Lincoln Square East 235,432.
- The lake file `data/lake/rides/rides_2019-01.csv`: 694,550,362 bytes, 0 rows out of order, the same count, fares, pickup times and zones as the good rows of the Parquet file.
