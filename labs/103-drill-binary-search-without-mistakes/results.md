# Results: Drill: binary search without mistakes

Every number on the page of 'Drill: binary search without mistakes' comes from this command, run on the course server (DGX-1, Python 3.12, NumPy and pandas of the project) on 2026-12-26:

```bash
uv run python labs/103-drill-binary-search-without-mistakes/time_binary_search.py
```

The run quoted on the page:

```
1. One search in a sorted list of 1,000,000 numbers (median of 15 runs; the scan of 5)
   bisect.bisect_left (C)                0.74 µs
   our lower_bound (Python)              2.62 µs
   linear scan (Python)              29140.81 µs
   the scan is 11,140 times slower than our lower_bound, 39,330 times slower than bisect
2. Sorting first: is it worth it? (median of 5 runs)
   sorted() of 1,000,000 random numbers     242.6 ms
   sorting pays for itself after 9 searches (sort / (scan - bisect))
3. Rounds of the loop of lower_bound (a range stands in for the sorted values)
   n = 1,000,000: fewest 19, most 20 rounds; formula ceil(log2(n + 1)) = 20; a scan reads up to 1,000,000 values
   n = 7,688,947: fewest 22, most 23 rounds; formula ceil(log2(n + 1)) = 23; a scan reads up to 7,688,947 values
4. The month's rides, sorted by pickup time (the lake of 'Files bigger than memory')
   read 7,688,947 pickup times in 0.4 s
   sorted, never going down: True
   rides from 08:00 up to 09:00 on 15 January: 16,309 by two searches, 16,309 by a scan
   time of one count (median of 51 runs; the scan of 11):
     two bisect_left on the NumPy array         3.9 µs
     np.searchsorted (binary search in C)       1.8 µs
     NumPy scan of all the times (C)        16141.7 µs
```

Three more runs right after it, to see how much the times move while other programs share the server:

| | run 2 | run 3 | run 4 |
|---|---|---|---|
| bisect.bisect_left, one search | 0.98 µs | 0.70 µs | 0.72 µs |
| our lower_bound, one search | 3.67 µs | 2.54 µs | 2.58 µs |
| linear scan, one search | 28.5 ms | 27.1 ms | 27.4 ms |
| sorted() of a million numbers | 235.8 ms | 234.6 ms | 240.0 ms |
| sorting pays after | 9 searches | 9 searches | 9 searches |
| two bisect_left on the rides | 4.0 µs | 3.9 µs | 4.0 µs |
| np.searchsorted on the rides | 1.8 µs | 1.9 µs | 1.8 µs |
| NumPy scan of the rides | 16.7 ms | 16.1 ms | 16.0 ms |

The counts (rounds, rides) are the same in every run; the times moved by up to 40% for the shortest calls and kept their order in every run.
