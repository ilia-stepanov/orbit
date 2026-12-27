# Results: Drill: intervals and stacks in Python

Every number on the page of 'Drill: intervals and stacks in Python' comes from this command, run on the course server (DGX-1, 2 × Intel Xeon E5-2698 v4, Python 3.12.16) on 2026-12-27:

```bash
uv run python labs/139-drill-intervals-and-stacks-in-python/time_intervals_and_stacks.py
```

It reads the shop's database `orbit` in a READ ONLY transaction (it cannot write), needs no graphics card, and took about 45 seconds. Other programs shared the server, so every time is a median of 3 or 5 runs inside the script.

The run quoted on the page:

```
1. Orders on the way: 96,476 delivered orders, from purchase to delivery
   most on the way at once (Python sweep): 4,571, first at 2017-12-04 17:51:29
   the same sweep in SQL:                  4,571, first at 2017-12-04 17:51:29
   merged into 3 stretch(es) with at least one order on the way;
     nothing on the way from 2016-12-15 13:35:55 to 2016-12-23 23:16:47 (8 days, 9:40:52)
     nothing on the way from 2016-12-28 15:54:44 to 2017-01-05 11:56:06 (7 days, 20:01:22)
   sweep of all orders     134.17 ms; merge of all orders      28.67 ms
   sweep against the slow way (every start against every order), median of 3 runs:
     n = 1,000: slow      81.30 ms   sweep     923.93 µs   peak 456
     n = 2,000: slow     245.90 ms   sweep       1.49 ms   peak 837
     n = 4,000: slow    1009.43 ms   sweep       3.09 ms   peak 996
   exponent from 1,000 to 4,000: slow k = 1.82, sweep k = 0.87
2. merge_intervals on 1,000,000 random intervals (median of 5 runs)
   sorted() alone                  731.55 ms
   merge_intervals (sort + sweep)    1492.55 ms  -> 366,198 intervals
   the sort is 49% of the time
3. Balanced brackets, nested texts like '([{([{...}])}])' (median of 5 runs)
   n = 4,000: delete pairs       9.17 ms   stack     328.66 µs
   n = 8,000: delete pairs      35.90 ms   stack     471.35 µs
   n = 16,000: delete pairs     152.54 ms   stack     950.82 µs
   exponent from 4,000 to 16,000: delete pairs k = 2.03, stack k = 0.77
   stack on 1,000,006 characters:      69.30 ms (balanced: True)
4. Days until a bigger value (median of 3 runs)
   only going down (worst case of two loops):
     n = 1,000: two loops      15.24 ms   stack      75.72 µs
     n = 2,000: two loops      63.34 ms   stack     160.85 µs
     n = 4,000: two loops     239.48 ms   stack     480.34 µs
     exponent from 1,000 to 4,000: two loops k = 1.99, stack k = 1.33
   random values 0 to 999:
     n = 1,000: two loops     617.73 µs   stack     206.95 µs
     n = 2,000: two loops     974.09 µs   stack     335.98 µs
     n = 4,000: two loops       2.05 ms   stack     663.75 µs
     exponent from 1,000 to 4,000: two loops k = 0.87, stack k = 0.84
   stack on 1,000,000 random values:     169.31 ms
5. The shop's days: revenue per day on a spine of 774 calendar days
   the best day: 2017-11-24, 179,200.03 BRL, never beaten (wait 0)
   the longest wait: 2017-11-27 (56,966.28 BRL) waited 161 days for a bigger one, 2018-05-07 (62,568.25 BRL)
   days never beaten later (wait 0): 19
   from 2016-09-04 to 2018-10-17: 774 days, 634 with orders, 140 without, in 16 runs
     no order from 2016-10-23 to 2016-12-22 (61 days)
     no order from 2016-09-16 to 2016-10-01 (16 days)
     no order from 2016-12-24 to 2017-01-04 (12 days)
```

Two more runs right after it, to see how much the times move while other programs share the server:

| | run 1 (quoted) | run 2 | run 3 |
|---|---|---|---|
| sweep of all 96,476 orders | 134.17 ms | 113.86 ms | 141.87 ms |
| merge of all 96,476 orders | 28.67 ms | 26.48 ms | 39.35 ms |
| slow peak, 1,000 orders | 81.30 ms | 62.23 ms | 76.23 ms |
| slow peak, 4,000 orders | 1009.43 ms | 1115.97 ms | 1109.33 ms |
| sweep, 4,000 orders | 3.09 ms | 3.46 ms | 3.36 ms |
| exponent k of the slow peak, 1,000 to 4,000 | 1.82 | 2.08 | 1.93 |
| sorted() of 1,000,000 intervals | 731.55 ms | 933.01 ms | 826.62 ms |
| merge_intervals of 1,000,000 intervals | 1492.55 ms | 1538.08 ms | 1660.48 ms |
| share of the sort | 49% | 61% | 50% |
| delete pairs, 16,000 characters | 152.54 ms | 162.33 ms | 152.77 ms |
| exponent k of delete pairs, 4,000 to 16,000 | 2.03 | 2.01 | 1.90 |
| stack, 1,000,006 characters | 69.30 ms | 66.77 ms | 72.33 ms |
| two loops, 4,000 values going down | 239.48 ms | 261.08 ms | 279.93 ms |
| exponent k of two loops, going down | 1.99 | 2.05 | 2.07 |
| two loops, 4,000 random values | 2.05 ms | 2.07 ms | 2.09 ms |
| exponent k of two loops, random | 0.87 | 1.09 | 1.03 |
| stack, 1,000,000 random values | 169.31 ms | 189.57 ms | 170.09 ms |

The counts (4,571 orders on the way at 2017-12-04 17:51:29 in Python and in SQL, 3 stretches with an order on the way, 366,198 merged random intervals, 161 days of waiting, 140 days without an order in 16 runs) were the same in every run. The times moved by up to about half for the shortest calls (the merge of the orders from 26.5 to 39.4 ms); every comparison kept its order, and the exponents of the slow ways stayed between 1.8 and 2.1.
