# Results: Batches, noise and bumpy ground

Runs of the lab on this server (Intel Xeon E5-2698 v4 processor, Python 3.12.16, NumPy 2.5.5), on 2026-12-26. No graphics card and no database were used; every number comes from data made with a fixed seed.

```bash
uv run python labs/055-batches-noise-and-bumpy-ground/batches.py   # the line: three ways to feed the steps (~20 s)
uv run python labs/055-batches-noise-and-bumpy-ground/bumpy.py     # bumpy ground: dips, a saddle, noise (~12 s)
```

**Every number below except the times was the same, to the last digit, in every run** (three full runs of `batches.py`, four more of its parts `compare` and `big`, two full runs of `bumpy.py`): every random choice starts from a fixed seed, with `spawn_generators()` of `src/scratch/numbers/randomness.py`. Only the times changed: the server is shared, and its load average was between 4 and 37 during the runs.

## The times: medians of seven runs of the script

Each run of `batches.py compare` already prints the median of 10 training runs per batch size. The table gives the median of those numbers over seven runs of the script, and the smallest and largest of the seven.

| Batch size | 20 epochs (20,000 examples) | Per step | Per example | To the first good line (extra loss ≤ 0.01) |
|---|---|---|---|---|
| 1 | 221.3 ms (212.1–303.3) | 11.07 µs (10.60–15.17) | 11.07 µs | 0.374 ms (0.350–0.554) |
| 10 | 24.8 ms (22.1–91.7) | 12.39 µs (11.04–45.86) | 1.24 µs | 0.264 ms (0.226–0.953) |
| 50 | 5.42 ms (4.73–19.85) | 13.55 µs (11.83–49.62) | 0.27 µs | 0.232 ms (0.198–0.869) |
| 100 | 3.17 ms (2.65–10.33) | 15.83 µs (13.27–51.64) | 0.16 µs | 0.300 ms (0.244–0.934) |
| 1,000 | 0.42 ms (0.33–1.12) | 21.15 µs (16.31–55.77) | 0.021 µs | 0.337 ms (0.262–0.886) |

`batches.py big`, 1,000,000 points, medians of seven runs (each run is itself the median of 3 training runs):

| Batch size | η | First good line after | Time to it | Whole run |
|---|---|---|---|---|
| 100 | 0.1 | 1,700 examples (17 steps) | 27.4 ms (20.1–40.8) | 158.5 ms, 1 epoch |
| 1,000 | 0.1 | 16,000 examples (16 steps) | 25.6 ms (19.4–29.0) | 44.0 ms, 1 epoch |
| 1,000,000 | 0.1 | 17,000,000 examples (17 steps) | 58.9 ms (53.8–72.1) | 69.2 ms, 20 steps |
| 1,000,000 | 0.5 | 1,000,000 examples (1 step) | 3.83 ms (3.25–4.62) | 70.1 ms, 20 steps |

Where the time goes (`time_call()` of `src/scratch/complexity/measure.py`, median of 7 timings, then the median of seven runs): a random order of 1,000,000 positions 14.1 ms; copying the points into that order 7.2 ms; one full-batch gradient on 1,000,000 points 3.34 ms; one batch gradient on 1,000 points 0.017 ms; on 100 points 0.011 ms.

## The output of one run of `batches.py`

```
=== check: the data, the best line, our tools ===
1,000 points made with seed 55 around the line y = 3x + 2, scatter 1
x from -3.66 to 3.17, average 0.053
best line (np.polyfit): slope 3.0516, intercept 1.9331, loss 0.9737
the true line y = 3x + 2 has loss 0.9804 on these points
the start, the flat line y = 0 (w = 0, b = 0), has loss 14.2849
gradient at the start: along w -6.0688, along b -4.1915
first point of the shuffle: x = 0.9911, y = 4.2302
first SGD step from (0, 0) with η = 0.1 went to w = 0.8385, b = 0.8460
fast loss against plain loss on three lines: largest gap 5.0e-15
full batch (20 steps) against gradient_descent(): largest gap 0.0e+00, both end at w = 3.0141, b = 1.9205

=== compare: batch size 1, 10, 50, 100, 1,000 at learning rate 0.1, 20 epochs ===
10 runs per batch size, each with its own shuffles; medians of the runs
extra loss = loss − best loss; it starts at 13.3112 (the flat line y = 0)

extra loss after so many examples looked at; wobble = average over the last epoch;
first good = examples looked at when the extra loss first reached 0.01 or less
 batch steps/epoch  after 10 after 100  after 1k after 10k   wobble first good
     1        1000    0.4601    0.1877    0.1973    0.1423   0.2921         30
    10         100    9.2702    0.1287    0.0166    0.0135   0.0206        180
    50          20   13.3112    5.1605    0.0044    0.0017   0.0022        800
   100          10   13.3112    8.6268    0.1426    0.0004   0.0008      1,700
  1000           1   13.3112   13.3112    8.4279    0.1405   0.0016     16,000

the clock (median of the runs): 20 epochs = 20,000 examples for every batch size
 batch  20 epochs   per step  per example  to first good
     1   215.47ms    10.77µs     10.773µs        0.349ms
    10    24.90ms    12.45µs      1.245µs        0.240ms
    50     5.91ms    14.76µs      0.295µs        0.265ms
   100     3.18ms    15.90µs      0.159µs        0.283ms
  1000     0.35ms    17.60µs      0.018µs        0.280ms

full batch at η = 0.3: first good after 4 steps (4,000 examples), extra loss after 20 steps 0.000000
full batch at η = 0.5: first good after 2 steps (2,000 examples), extra loss after 20 steps 0.000000

=== big: 1,000,000 points ===
best line: slope 2.9984, intercept 2.0004, loss 0.9997
    batch    η  steps  first good: examples   its time  extra at end  whole run
      100  0.1 10,000                 1,700    27.64ms       0.00295    152.0ms
    1,000  0.1  1,000                16,000    21.98ms       0.00007     39.1ms
1,000,000  0.1     20            17,000,000    54.50ms       0.00174     63.8ms
1,000,000  0.5     20             1,000,000     3.37ms       0.00000     63.3ms

where the time goes (median of 7 timings):
  shuffle: a random order of 1,000,000 positions        13.920 ms
  copy the 1,000,000 points into that order              6.187 ms
  one full-batch gradient, 1,000,000 points              3.255 ms
  one batch gradient, 1,000 points                       0.015 ms
  one batch gradient, 100 points                         0.010 ms

=== shuffle: sorted points, batch size 10, learning rate 0.1, 20 epochs ===
10 runs each (the 'as given' runs are all identical: nothing random is left)
sorted by               order   wobble  worst in last epoch  extra at end   slope intercept
        x            as given   0.0127               0.1186        0.0250   2.892     1.915
        x        shuffle once   0.0204               0.0974        0.0398   3.085     1.920
        x  shuffle each epoch   0.0201               0.0885        0.0141   3.070     1.910
        y            as given   1.6782               4.7234        4.7234   2.400     4.045
        y        shuffle once   0.0186               0.1001        0.0228   3.015     1.824
        y  shuffle each epoch   0.0195               0.0992        0.0105   3.032     1.881

=== noise: near the bottom, 20 epochs ===
10 runs each; best slope 3.0516
 batch      η    wobble  spread of slope  first good
     1    0.1   0.26726           0.3984          36
     1   0.03   0.06254           0.1791          62
     1   0.01   0.01882           0.0953         177
     1  0.003   0.00386           0.0460         587
     1  0.001   0.00080           0.0175       1,746
    10    0.1   0.02095           0.1018         215
    10   0.03   0.00395           0.0464         580
    10   0.01   0.00081           0.0174       1,750
    10  0.003   0.00009           0.0054       5,805
    10  0.001   0.00494           0.0046      17,675

total time 17.4 s
```

## The output of one run of `bumpy.py`

```
=== convex: the string test on 100,000 random pairs ===
x² between 0 and 2: middle of the string at height (0 + 4) / 2 = 2, curve at 1: above
wavy between -0.512 and 1.537: string middle at -0.866, curve at x = 0.5125 is 1.026: the string is below
  loss of the line, (w, b) in [-10, 10]²     string below the curve in   0.00% of the pairs
  wavy x²/10 + sin(3x), x in [-5, 5]         string below the curve in  32.38% of the pairs
  saddle x² − y² + y⁴/2, in [-2, 2]²         string below the curve in  10.04% of the pairs
  double dip t⁴ − 3t² + 2t, t in [-2, 2]     string below the curve in  48.19% of the pairs

=== starts: x²/10 + sin(3x) from 101 starting points ===
the function from x = −6 (left) to x = 6 (right):
  |**                                                           |
  |  *                                                          |
  |   *                                                 ***     |
  |    *                                               *   *   *|
  |          ***                                            *** |
  |     *   *   *                             **      *         |
  |      ***     *      ***        **        *  *    *          |
  |               *    *   *      *  *      *    ** *           |
  |                *  *     *    *    *    *       *            |
  |                 **       *  *      *  *                     |
  |                           **        **                      |
 dip at x   height  walks that end there
   -4.608    1.172                    13
   -2.561   -0.330                    21
   -0.512   -0.973                    22  <- the lowest point
    1.537   -0.759                    21
    3.585    0.314                    22
    5.631    2.244                     2
101 walks; 6 different end points

=== saddle: x² − y² + y⁴/2 ===
  f(0.5, 0.0) = +0.2500  f(-0.5, 0.0) = +0.2500  f(0.0, 0.5) = -0.2188  f(0.0, -0.5) = -0.2188
  gradient at (0, 0): [0. 0.]
441 starts on a grid from −2 to 2, η = 0.1, stop when the gradient is at most 1e-6:
  end at (0.0, -1.0): 210 walks (stopped because: gradient)
  end at (0.0, 0.0): 21 walks (stopped because: gradient)
  end at (0.0, 1.0): 210 walks (stopped because: gradient)
from (1, y) with y closer and closer to the ridge y = 0, η = 0.1:
  start y  steps   stopped            end point  steps near saddle
    1e-01     66  gradient       (0.000, 1.000)                  0
    1e-03     67  gradient       (0.000, 1.000)                 15
    1e-06    105  gradient       (0.000, 1.000)                 53
    1e-09    143  gradient       (0.000, 1.000)                 91
    1e-12     66  gradient       (0.000, 0.000)                 56
    0e+00     66  gradient       (0.000, 0.000)                 56

=== escape: t⁴ − 3t² + 2t, start at t = 2, η = 0.03, 2,000 steps, 100 runs each ===
shallow dip t = 1.000 (height 0.000), hump t = 0.366 (height 0.348), deep valley t = -1.366 (height -4.848)
1,000 tilts: mean +2.5e-17, spread (standard deviation) 5.967
crossed = runs that went over the hump at least once; step out = the step of the first
crossing (median of the runs that crossed); end t = where the runs stood after 2,000 steps
 batch  spread of batch tilt  crossed  ended in deep valley  step out  end t (median)
     1                 5.914      100               100/100        36          -1.312
     2                 4.156      100               100/100        98          -1.339
     5                 2.646       90                68/100       546          -1.293
    10                 1.885        1                 0/100      1492           0.983
    50                 0.831        0                 0/100         -           0.993
  1000                 0.000        0                 0/100         -           1.000

total time 11.0 s
```
