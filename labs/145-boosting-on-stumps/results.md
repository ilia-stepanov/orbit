# Results: Boosting on stumps

The full output of the lab, run on our server (DGX-1, one thread for NumPy and scikit-learn) on 2026-12-27 with:

```bash
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 uv run python labs/145-boosting-on-stumps/boost_stumps.py
```

It took about eleven minutes. We ran it twice in full: every number was the same except the timings (the second run: fit 2,128.6 ms against 1,149.9 ms, predict 47.0 ms against 8.6 ms). Library versions: scikit-learn 1.10.0, NumPy 2.5.5.

```
0. Ten made-up orders: distance (km) -> days of delivery; learning rate 0.5
   start value: the mean of the days = 15
   distance     50    120    200    300    450    600    800   1100   1500   2200
   days          3      6      9     12     15     18     19     24     20     24
   round 1:
     residual    -12     -9     -6     -3      0      3      4      9      5      9
     stump: distance <= 375?  yes -> mean residual -7.5, no -> 5; times 0.5: -3.75 / +2.5
     new       11.25  11.25  11.25  11.25   17.5   17.5   17.5   17.5   17.5   17.5
     training MSE 20.0750, RMSE 4.4805
   round 2:
     residual  -8.25  -5.25  -2.25   0.75   -2.5    0.5    1.5    6.5    2.5    6.5
     stump: distance <= 525?  yes -> mean residual -3.5, no -> 3.5; times 0.5: -1.75 / +1.75
     new         9.5    9.5    9.5    9.5  15.75  19.25  19.25  19.25  19.25  19.25
     training MSE 10.8875, RMSE 3.2996
   round 3:
     residual   -6.5   -3.5   -0.5    2.5  -0.75  -1.25  -0.25   4.75   0.75   4.75
     stump: distance <= 160?  yes -> mean residual -5, no -> 1.25; times 0.5: -2.5 / +0.625
     new           7      7  10.12  10.12  16.38  19.88  19.88  19.88  19.88  19.88
     training MSE 6.2000, RMSE 2.4900
   scikit-learn, same settings: predictions equal to ours: True; its train_score_ [20.075, 10.8875, 6.2]
   after 200 stumps: training RMSE 0.0323 (the stumps end up copying every order: ten orders, nine possible cuts)

1. The days of delivery: purchase to arrival
   57,005 fit orders (mean 13.63 days), 20,448 validation orders (mean 13.10 days), all three inputs known
   always the fit average:     validation RMSE 9.766
   straight line (3 inputs):   validation RMSE 8.479
   learning rate 0.1, 2,000 stumps (fitted in 45 s):
     stumps   RMSE fit   RMSE validation
          0     10.101             9.766
          1     10.009             9.670
          2      9.924             9.550
          5      9.723             9.303
         10      9.502             9.010
         20      9.285             8.696
         50      9.136             8.465
        100      9.095             8.410
        200      9.083             8.394
        500      9.072             8.394
      1,000      9.060             8.400
      2,000      9.047             8.410
     best on validation: 297 stumps, RMSE 8.393
   the same as a picture (f = fit orders, v = validation, * = both):
   10.00 |  f     f
    9.80 |              f
    9.60 |  v     v           f
    9.40 |              v
    9.20 |                          f     f
    9.00 |                    v                 f     f     f     f     f
    8.80 |
    8.60 |                          v
    8.40 |                                v     v     v     v     v     v
    8.20 |
    8.00 |
         +------------------------------------------------------------------
            1     2     5     10    20    50   100   200   500   1000  2000 

2. The learning rate (shrinkage), up to 2,000 stumps each
     rate   best stumps   best val RMSE   val RMSE at 100   at 2,000   fit RMSE at 2,000
     0.01         1,998           8.393             9.030      8.393               9.083
     0.1            297           8.393             8.410      8.410               9.047
     0.5             54           8.390             8.397      8.432               9.006
     1.0             75           8.393             8.398      8.436               8.965
   validation RMSE at a few stages:
     stumps      0.01      0.1      0.5      1.0
          1     9.756    9.670    9.388    9.281
          2     9.743    9.550    9.025    8.961
          5     9.709    9.303    8.617    8.555
         10     9.655    9.010    8.485    8.448
         20     9.558    8.696    8.439    8.408
         50     9.319    8.465    8.391    8.404
        100     9.030    8.410    8.397    8.398
        200     8.718    8.394    8.397    8.415
        500     8.474    8.394    8.411    8.431
      1,000     8.411    8.400    8.421    8.436
      2,000     8.393    8.410    8.432    8.436

3. A model of stumps is a sum of one function per input (the best model of part 1: 297 stumps, learning rate 0.1)
   constant 13.6268 (the mean of the fit orders, 13.6268)
   largest gap between predict() and constant + f_distance + f_weight + f_promised on the fit orders: 2.1e-14 days
   distance_km: asked by 146 of the 297 stumps
   distance_km: 34 distinct cut points; the function at some values:
            10   -4.224  -----------------
            50   -3.776  ---------------
           100   -2.919  ------------
           200   -1.375  ------
           300   -0.819  ---
           500   -0.200  -
           800   +1.092  ++++
          1200   +2.993  ++++++++++++
          1600   +3.823  +++++++++++++++
          2000   +5.533  ++++++++++++++++++++++
          2500   +6.813  +++++++++++++++++++++++++++
          3000   +7.000  ++++++++++++++++++++++++++++
     highest level +24.46 days, for values in (3298.61, 3301.69]: 1 fit orders there, mean 172.1 days
   weight_kg: asked by 61 of the 297 stumps
   weight_kg: 19 distinct cut points; the function at some values:
           0.1   -0.584  --
           0.3   -0.359  -
           0.5   -0.286  -
             1   -0.286  -
             2   +0.077  
             5   +0.298  +
            10   +0.806  +++
            20   +1.612  ++++++
            30   +3.922  ++++++++++++++++
     highest level +4.37 days, for values in (51.55, inf]: 51 fit orders there, mean 21.0 days
   promised_days: asked by 90 of the 297 stumps
   promised_days: 22 distinct cut points; the function at some values:
             5   -4.223  -----------------
            10   -4.223  -----------------
            15   -3.171  -------------
            20   -1.511  ------
            25   +0.010  
            30   +1.312  +++++
            40   +2.803  +++++++++++
            60   +5.613  ++++++++++++++++++++++
     highest level +19.74 days, for values in (96.5, 113.5]: 5 fit orders there, mean 50.0 days

4. Brakes and depth, learning rate 0.1
   min_samples_leaf of each stump, up to 1,000 stumps:
     leaf size   best stumps   best val RMSE   f_distance: its highest step
             1           297           8.393   +24.46 days, for values in (3298.61, 3301.69]: 1 fit orders there, mean 172.1 days
            20           309           8.393   +27.01 days, for values in (3298.61, 3301.69]: 1 fit orders there, mean 172.1 days
           100           953           8.391   +8.73 days, for values in (2915.74, inf]: 100 fit orders there, mean 25.8 days
           500           945           8.391   +7.45 days, for values in (2493.18, inf]: 578 fit orders there, mean 24.2 days
         2,000           998           8.393   +6.29 days, for values in (2149.64, inf]: 2,388 fit orders there, mean 22.3 days
   deeper trees instead of stumps, up to 500 trees:
     max_depth   best trees   best val RMSE   fit RMSE there   val RMSE at 500
             1          297           8.393            9.079             8.394
             2          121           8.380            9.036             8.410
             3           56           8.367            9.019             8.442
             4           50           8.372            8.962             8.516

5. Against scikit-learn's GradientBoostingRegressor (loss='squared_error')
   raw inputs, max_depth=1, 500 trees, random_state=0: largest difference on fit orders 1.4e-13 days, on validation 1.4e-13 days (0 orders differ); init 13.626791 vs 13.626791; train_score_ largest gap 2.8e-14
   raw inputs, max_depth=3, 100 trees, random_state=0: largest difference on fit orders 4.3e-14 days, on validation 3.4 days (4 orders differ); init 13.626791 vs 13.626791; train_score_ largest gap 2.8e-14
   raw inputs, max_depth=3, 100 trees, random_state=1: largest difference on fit orders 4.6e-14 days, on validation 3.4 days (4 orders differ); init 13.626791 vs 13.626791; train_score_ largest gap 2.8e-14
   raw inputs, max_depth=3, 100 trees, random_state=2: largest difference on fit orders 5e-14 days, on validation 3.4 days (3 orders differ); init 13.626791 vs 13.626791; train_score_ largest gap 2.8e-14
   float32-rounded inputs, max_depth=1, 500 trees, random_state=0: largest difference on fit orders 1.4e-13 days, on validation 1.4e-13 days (0 orders differ); init 13.626791 vs 13.626791; train_score_ largest gap 2.8e-14
   float32-rounded inputs, max_depth=3, 100 trees, random_state=0: largest difference on fit orders 4.3e-14 days, on validation 0.86 days (3 orders differ); init 13.626791 vs 13.626791; train_score_ largest gap 2.8e-14
   float32-rounded inputs, max_depth=3, 100 trees, random_state=1: largest difference on fit orders 4.6e-14 days, on validation 0.86 days (3 orders differ); init 13.626791 vs 13.626791; train_score_ largest gap 2.8e-14
   float32-rounded inputs, max_depth=3, 100 trees, random_state=2: largest difference on fit orders 5e-14 days, on validation 1.8 days (2 orders differ); init 13.626791 vs 13.626791; train_score_ largest gap 2.8e-14
   speed, one thread, medians of 3 runs (100 stumps, then predicting 20,448 orders):
     fit      ours   2166.3 ms   scikit-learn   1140.9 ms
     predict  ours     47.0 ms   scikit-learn      8.7 ms

6. The late label (1 = late, 0 = on time) as a number, with the squared error
   57,317 fit orders (6.60% late), 20,550 validation orders (missing inputs kept: the stumps send them to a side)
     stumps   AUC validation   Leo's list (table order)   fair
          1           0.5917                        339    128.7
          2           0.6249                        299    214.9
          5           0.6253                        294    219.6
         10           0.6522                        284    253.9
         20           0.6662                        276    255.5
         50           0.6699                        269    263.0
        100           0.6716                        233    232.0
        200           0.6815                        227    227.0
        500           0.6792                        209    208.2
      1,000           0.6765                        197    197.4
   chosen on validation (highest AUC): 200 stumps, AUC 0.6815, Leo's list fair 227.0 (table order 227), 976 distinct scores
   its predictions on validation: from -0.0398 to 0.2190; below 0: 154 orders; above 1: 0
   logistic regression (course model) on validation: AUC 0.6604, Leo's list 265
   stumps - logistic on validation: AUC +0.0211, 95% paired bootstrap range +0.0142 to +0.0283 (1,000 draws, seed 0)
   the exam, once: both retrained on every order before 1 June 2018
     stumps (200): exam AUC 0.5373, Leo's list fair 78.0 (table order 78) of 930
     logistic regression (course model): exam AUC 0.734282, Leo's list 76
   why: what the stumps learned about the distance, and what the summer did
     f_distance(  50 km) = -0.0601
     f_distance( 150 km) = -0.0459
     f_distance( 263 km) = -0.0235
     f_distance( 300 km) = -0.0150
     f_distance( 600 km) = +0.0156
     f_distance(1000 km) = +0.0191
     f_distance(1500 km) = +0.0683
     f_distance(2500 km) = +0.0984
     late share, training: near (<= 263.634 km) 4.25%, far 8.80%; exam: near 5.92%, far 2.47% (far includes the few orders without a distance, as in 'A decision tree: the best question')
     by month (late share near | far | share of orders that are near | mean promise near | far):
       2018-01   3.10% |  6.77% | 29.21% |  20.3 |  29.7 days
       2018-02   6.05% | 16.89% | 25.48% |  18.8 |  27.3 days
       2018-03   7.74% | 23.62% | 29.33% |  16.1 |  25.4 days
       2018-04   1.73% |  5.78% | 31.49% |  17.7 |  27.3 days
       2018-05   4.72% |  7.46% | 32.64% |  16.7 |  26.8 days
       2018-06   0.87% |  1.30% | 31.99% |  20.2 |  32.3 days
       2018-07   4.09% |  3.07% | 30.57% |  13.6 |  23.3 days
       2018-08  11.66% |  3.05% | 36.45% |   9.4 |  19.5 days
     bought 1-20 May 2018             5,247 orders,  7.70% late, mean promise  21.7 days
     bought 21-31 May 2018 (strike)   1,502 orders,  2.60% late, mean promise  30.0 days
     bought 1-15 June 2018            3,119 orders,  1.41% late, mean promise  30.8 days
     bought 16-30 June 2018           2,977 orders,  0.91% late, mean promise  25.9 days
```
