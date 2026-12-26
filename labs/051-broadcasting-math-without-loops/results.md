# Results: Broadcasting, math without loops

Command: `uv run python labs/051-broadcasting-math-without-loops/measure_pairs.py --full`, run three times on 2026-12-26 (DGX-1, Xeon E5-2698 v4, NumPy 2.5.5, SciPy 1.18.1, scikit-learn 1.10.0). Each timing is the median of that run's repeats; the table gives the median of the three runs. The server is shared: a later run, while it was busy, gave times up to twice as long with the same ratios.

Data: 5,000 zip code areas picked with seed 51 from the 19,010 areas of the shop's `geolocation` (mean position per area, 42 rows outside Brazil left out).

| What | Result |
|---|---|
| Haversine, two Python loops, 500 / 1,000 / 2,000 places | 161 / 666 / 2,722 ms |
| Haversine, two loops, 5,000 places | predicted 17.0 s; measured once per run 17.2, 18.0, 17.1 s (three earlier runs: 23.1, 18.0, 17.4 s) |
| Haversine, broadcasting, 5,000 places | 1,139 ms (peak memory 800 MB) |
| Orbit's `distance_km()` with a column and a row | 1,060 ms, the same numbers |
| Straight line (flat km), two loops, 500 points / 5,000 predicted | 85 ms / 8.5 s |
| One broadcast subtraction (n, m, d) | 1,015 ms, peak 1,000 MB |
| The trick, all at once | 422 ms, peak 400 MB |
| The trick in blocks of 1,024 rows | 283 ms, peak 282 MB |
| scikit-learn `pairwise_distances` | 270 ms, peak 200 MB |
| SciPy `cdist` | 106 ms |
| The trick in float32 | largest error 3.26 km; nearest area changed for 1,703 of 5,000 |
| The answer, 5,000 x 5,000 float64 | 200 MB |
| Degrees as if they were km / flat map, nearest area changed | 133 / 67 of 5,000 |
| Flat map against haversine (pairs > 50 km) | median error 0.55%, largest 11.1% |
| Sum each row / each column, one at a time | 21.6 / 92.7 ms |
| `sum(axis=1)` / `sum(axis=0)` | 16.0 / 18.7 ms |
| `np.ascontiguousarray(D.T)` | 142.8 ms |
