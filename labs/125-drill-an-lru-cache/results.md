# Results: Drill: an LRU cache

Every number on the page of 'Drill: an LRU cache' comes from this command, run on the course server (DGX-1, Python 3.12.16, the project's NumPy and scikit-learn; no graphics card, no database) on 2026-12-27:

```bash
uv run python labs/125-drill-an-lru-cache/time_caches.py
```

The run shown on the page (run 5):

```
1. The made-up stream: 300,000 requests about 50,000 orders, chance ~ 1 / rank (seed 125)
   the most asked order: 26,622 requests; the top 1,000 orders (2%) get 65.8% of all requests; 15,653 orders are never asked
2. One request (get; on a miss, put), capacity 1,000, median of 5 runs of 300,000
   plain dict, no limit             131 ns
   OrderedDict LRU                  313 ns
   hand-made LRU                    640 ns
   hand-made LRU + lock            1094 ns
   LFU (frequency buckets)          918 ns
   functools.lru_cache(1000)        143 ns
3. Hit rate on the skewed stream (300,000 requests, 50,000 orders)
   capacity   share of orders   LRU      LFU      FIFO     lru_cache (hits / misses)
        100             0.2%   0.315    0.434    0.273    0.315 (94,484 / 205,516)
        500             1.0%   0.476    0.567    0.432    0.476 (142,750 / 157,250)
      1,000             2.0%   0.547    0.625    0.505    0.547 (164,172 / 135,828)
      5,000            10.0%   0.717    0.756    0.680    0.717 (215,103 / 84,897)
     10,000            20.0%   0.792    0.811    0.760    0.792 (237,474 / 62,526)
   cache_info() at the end: CacheInfo(hits=237474, misses=62526, maxsize=10000, currsize=10000)
   the stream asks about 34,347 distinct orders; even an endless cache misses each of them once: best possible hit rate 0.886
4. Streams that change (capacity 1,000)
   after a scan of all 50,000 orders, LRU: hit rate 0.469 in the next 2,000 requests, 0.545 in the 18,000 after them
   after a scan of all 50,000 orders, LFU: hit rate 0.626 in the next 2,000 requests, 0.629 in the 18,000 after them
   new popular orders on day 2, LRU: hit rate day 1 0.543, day 2 0.544
   new popular orders on day 2, LFU: hit rate day 1 0.613, day 2 0.364
5. Eight threads, 20,000 requests each, on one hand-made LRU (capacity 50), 20 runs
   Python 3.12.16, thread switch interval 0.005 s
   without a lock: list broken after 18 of 20 runs; 122 of 160 threads crashed AttributeError, KeyError; 1.5 s
   with a lock   : list broken after 0 of 20 runs; 0 of 160 threads crashed; 23.3 s
6. The traps of functools.lru_cache
   cached method: after `del order`, the object is still alive: True
   one cache for all objects of the class: CacheInfo(hits=0, misses=2, maxsize=128, currsize=2)
   a list as argument: TypeError: unhashable type: 'list'
   a tuple works: total((10, 20)) = 30
   a returned dict changed by one caller: the next caller gets {'distance_km': 0.0}
   defaults: {'maxsize': 128, 'typed': False} (maxsize 128, typed False)
7. One prediction of the late-delivery model, against one cache hit
   model.predict_proba on one order: 1,881 µs (median of 5 x 200)
   hand-made LRU, one hit:           294 ns (median of 5 x 100,000)
   a hit is about 6,389 times faster than the model alone
```

The stream, the hit rates (parts 1, 3 and 4) and the traps (part 6) come from fixed seeds and were the same in every run. The timings and the thread counts move from run to run, because other programs share the server. Five runs in a row; the page quotes the median (the middle value of the five):

| | run 1 | run 2 | run 3 | run 4 | run 5 | median |
|---|---|---|---|---|---|---|
| one request, plain dict, no limit | 122 ns | 125 ns | 129 ns | 120 ns | 131 ns | **125 ns** |
| one request, OrderedDict LRU | 283 ns | 299 ns | 295 ns | 284 ns | 313 ns | **295 ns** |
| one request, hand-made LRU | 672 ns | 568 ns | 576 ns | 545 ns | 640 ns | **576 ns** |
| one request, hand-made LRU + lock | 1,157 ns | 941 ns | 945 ns | 911 ns | 1,094 ns | **945 ns** |
| one request, LFU | 974 ns | 768 ns | 808 ns | 830 ns | 918 ns | **830 ns** |
| one request, functools.lru_cache(1000) | 157 ns | 123 ns | 128 ns | 127 ns | 143 ns | **128 ns** |
| threads without a lock: runs with a broken list (of 20) | 19 | 17 | 16 | 19 | 18 | 89 of 100 in all |
| threads without a lock: threads that crashed (of 160) | 118 | 93 | 117 | 114 | 122 | 564 of 800 in all |
| threads with a lock: runs with a broken list (of 20) | 0 | 0 | 0 | 0 | 0 | 0 of 100 |
| threads with a lock: time of the 20 runs | 25.6 s | 26.0 s | 25.6 s | 25.5 s | 23.3 s | **25.6 s** |
| one prediction of the late-delivery model | 1,765 µs | 1,818 µs | 1,778 µs | 1,820 µs | 1,881 µs | **1,818 µs** |
| one hit of the hand-made LRU | 293 ns | 293 ns | 300 ns | 319 ns | 294 ns | **294 ns** |

Derived on the page:

- with a lock and eight threads, one request: 25.6 s ÷ (20 runs × 8 threads × 20,000 requests) = 25.6 s ÷ 3,200,000 ≈ 8.0 µs;
- one model call against one hit: 1,818 µs ÷ 0.294 µs ≈ 6,200, "about 6,000 times";
- average time with a cache of 1,000 (hit rate 0.547): 0.547 × 0.29 + 0.453 × 1,818 ≈ 824 µs; with 10,000 (hit rate 0.792): 0.792 × 0.29 + 0.208 × 1,818 ≈ 378 µs.

The made-up stream is not real traffic: Orbit's prediction service has no request log yet. It follows a Zipf distribution (the order of popularity rank r is asked with a chance proportional to 1 / r), a common model of how often items are requested.
