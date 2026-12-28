# Results: Tuning without fooling yourself

Every number on the page 'Tuning without fooling yourself' comes from the commands below, run on our server (DGX-1, 80 logical processors shared with other programs; optuna 5.1.0, lightgbm 4.7.0, scikit-learn 1.10.0, MLflow 3.19.0 server). The agent that wrote the page used its own MLflow port and store (8150, `data/mlflow-149/`, started as a copy of the store of 'A stronger model takes over', which holds version 1 `@champion` and version 2 `@challenger`); the page tells you port 5050 and `data/mlflow/`. Nothing here writes to the shop's database, and nothing here adds a version to the registry (see `exam.py`).

Repeatability: grid and random search repeat exactly. Bayesian optimization and the pruners look at the scores, and the scores can move in the sixth decimal from run to run (LightGBM with 8 threads adds numbers in a different order; reading the database is not repeatable to the last digit), so their paths can change: in a first run of `four_ways.py`, Bayesian optimization with seed 1 ended at 0.6244 and successive halving with seed 0 ran 122 trials; in the run below, 0.6253 and 126. Seed 0 of Bayesian optimization, the candidate, gave 0.6284 with the same settings in both runs. `nested.py` gave the same numbers in two runs.

## four_ways.py: four ways to search, the same budget, every trial in MLflow

```bash
export MLFLOW_TRACKING_URI=http://127.0.0.1:5050
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=8 uv run python labs/149-tuning-without-fooling-yourself/four_ways.py
```

About 25 minutes. "seconds" are the seconds the trials took, added up (the MLflow writes, about 0.16 s per trial, are left out); the medians are over the three seeds.

```
1. The orders and the folds
   96,470 delivered orders; folds: Jun-Aug 2017, Sep-Nov 2017, Dec 2017-Feb 2018, Mar-May 2018
   budget of every search: 240 fold-fits (60 full trials of four folds)

2. The product's challenger (boosted.py's recipe), the point to beat
   rate 0.05, leaves 15, min leaf 1000: AUC 0.5997  0.5713  0.6285  0.6894   mean 0.6222

3. Five searches, three seeds each (every trial recorded in MLflow if named)
   grid                 seed 0: best 0.6227 after 60 trials (60 complete), 240 fold-fits, 34 s
   grid                 seed 1: best 0.6227 after 60 trials (60 complete), 240 fold-fits, 35 s
   grid                 seed 2: best 0.6227 after 60 trials (60 complete), 240 fold-fits, 33 s
   random               seed 0: best 0.6263 after 60 trials (60 complete), 240 fold-fits, 63 s
   random               seed 1: best 0.6218 after 60 trials (60 complete), 240 fold-fits, 70 s
   random               seed 2: best 0.6249 after 60 trials (60 complete), 240 fold-fits, 74 s
   bayesian (TPE)       seed 0: best 0.6284 after 60 trials (60 complete), 240 fold-fits, 81 s
   bayesian (TPE)       seed 1: best 0.6253 after 60 trials (60 complete), 240 fold-fits, 119 s
   bayesian (TPE)       seed 2: best 0.6264 after 60 trials (60 complete), 240 fold-fits, 54 s
   successive halving   seed 0: best 0.6263 after 126 trials (13 complete), 242 fold-fits, 57 s
   successive halving   seed 1: best 0.6227 after 110 trials (24 complete), 243 fold-fits, 79 s
   successive halving   seed 2: best 0.6249 after 122 trials (13 complete), 240 fold-fits, 56 s
   hyperband            seed 0: best 0.6263 after 86 trials (20 complete), 240 fold-fits, 53 s
   hyperband            seed 1: best 0.6221 after 77 trials (34 complete), 240 fold-fits, 80 s
   hyperband            seed 2: best 0.6249 after 79 trials (27 complete), 241 fold-fits, 60 s

4. Best mean AUC so far, by fold-fits spent (median of the three seeds)
   search                   40      80     120     160     240   trials  seconds (median)
   grid                 0.6214  0.6222  0.6227  0.6227  0.6227       60       34
   random               0.6214  0.6215  0.6215  0.6218  0.6249       60       70
   bayesian (TPE)       0.6222  0.6245  0.6246  0.6246  0.6264       60       81
   successive halving   0.6214  0.6249  0.6249  0.6249  0.6249      122       57
   hyperband            0.6214  0.6215  0.6249  0.6249  0.6249       79       60
   (the challenger's recipe: 0.6222)
   the best after 240 fold-fits, seed by seed (0 / 1 / 2):
   grid                 0.6227 / 0.6227 / 0.6227
   random               0.6263 / 0.6218 / 0.6249
   bayesian (TPE)       0.6284 / 0.6253 / 0.6264
   successive halving   0.6263 / 0.6227 / 0.6249
   hyperband            0.6263 / 0.6221 / 0.6249

5. The best settings of each search (seed 0), AUC fold by fold
   grid                 0.5975  0.5724  0.6293  0.6915   mean 0.6227  trees 31/31/154/46
                        leaves 15, min leaf 1000, rate 0.02
   random               0.5942  0.5906  0.6300  0.6905   mean 0.6263  trees 31/16/25/17
                        rate 0.0509, leaves 25, min leaf 399, lambda 0.163, rows 0.396, cols 0.875, bins 33
   bayesian (TPE)       0.6010  0.5885  0.6299  0.6944   mean 0.6284  trees 32/28/113/21
                        rate 0.042, leaves 7, min leaf 28, lambda 8.97, rows 0.53, cols 0.952, bins 63
   successive halving   0.5942  0.5906  0.6300  0.6905   mean 0.6263  trees 31/16/25/17
                        rate 0.0509, leaves 25, min leaf 399, lambda 0.163, rows 0.396, cols 0.875, bins 33
   hyperband            0.5942  0.5906  0.6300  0.6905   mean 0.6263  trees 31/16/25/17
                        rate 0.0509, leaves 25, min leaf 399, lambda 0.163, rows 0.396, cols 0.875, bins 33

6. The bet of successive halving: does an early score order the trials like the full
   after 1 fold(s): Spearman 0.801 with the mean of all four
   after 2 fold(s): Spearman 0.952 with the mean of all four
   after 3 fold(s): Spearman 0.983 with the mean of all four
   of the best 18 trials by the full mean, 18 are in the better half after fold 1

7. Which settings mattered (fANOVA importance over the 180 random trials)
   colsample_bytree    64.6%
   min_child_samples   29.6%
   learning_rate        3.0%
   num_leaves           1.2%
   subsample            1.1%
   reg_lambda           0.2%
   max_bin              0.2%

8. Two objectives: the best trial of Bayesian optimization (seed 0) by each
   by mean AUC       trial 59: mean AUC 0.6284, mean log loss 0.26590, Leo (fair, mean) 162.1
   by mean log loss  trial 12: mean AUC 0.6181, mean log loss 0.26518, Leo (fair, mean) 162.6

9. The summary, and the candidate for the exam (fixed now)
   candidate = best trial of Bayesian optimization, seed 0: mean AUC 0.6284
   rate 0.042, leaves 7, min leaf 28, lambda 8.97, rows 0.53, cols 0.952, bins 63
   written to data/labs/149-tuning/four_ways.json
```

The MLflow experiment `late-delivery-tuning` then holds 15 parent runs and 1,140 child runs (540 for grid, random and Bayesian search, 358 for successive halving, 242 for Hyperband).

## overfit_validation.py: the winner's curse on 400 random settings

```bash
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=8 uv run python labs/149-tuning-without-fooling-yourself/overfit_validation.py
```

About five minutes. In both experiments, the row of 400 trials is a single winner (there is only one way to pick 400 of 400), so it is noisier than the others.

```
1. The orders and 400 random settings
2. Each setting trained before December 2017 and before March 2018
   100 settings done
   200 settings done
   300 settings done
   400 settings done
   December-February: 19,137 orders, 1,740 late
   March-May:         20,550 orders, 2,077 late

3. Experiment A: two random halves of March-May (same months, pure luck)
   halves of 10,275 and 10,275 orders; means over 20 halvings
   trials  validation     fresh      gap  gap beyond n=1
        1      0.6669    0.6669  -0.0000         +0.0000
        2      0.6810    0.6808  +0.0001         +0.0002
        5      0.6897    0.6894  +0.0003         +0.0003
       10      0.6926    0.6921  +0.0005         +0.0005
       20      0.6942    0.6936  +0.0006         +0.0007
       50      0.6958    0.6949  +0.0009         +0.0009
      100      0.6968    0.6957  +0.0011         +0.0011
      200      0.6977    0.6968  +0.0010         +0.0010
      400      0.6986    0.6982  +0.0004         +0.0004

4. Experiment B: validation December-February, fresh March-May (the next block)
   trials  validation     fresh      gap  gap beyond n=1
        1      0.6086    0.6660  -0.0573         +0.0000
        2      0.6215    0.6786  -0.0571         +0.0002
        5      0.6276    0.6844  -0.0568         +0.0006
       10      0.6300    0.6858  -0.0559         +0.0015
       20      0.6316    0.6865  -0.0549         +0.0024
       50      0.6332    0.6877  -0.0545         +0.0028
      100      0.6339    0.6882  -0.0543         +0.0030
      200      0.6344    0.6879  -0.0535         +0.0038
      400      0.6346    0.6837  -0.0491         +0.0082
   correlation of the two blocks' AUC over the 400 settings: 0.825
   best of 400 on March-May itself: 0.6989; mean of all 400: 0.6670

5. The size of the noise
   one setting's AUC on a random half moves by about 0.0090 (standard deviation)
   the 400 settings' AUC on December-February spread by 0.0222 (standard deviation)
   best of   1 draws of pure noise: on average 0.00 sd above 0
   best of   5 draws of pure noise: on average 1.17 sd above 0
   best of  20 draws of pure noise: on average 1.87 sd above 0
   best of  60 draws of pure noise: on average 2.32 sd above 0
   best of 400 draws of pure noise: on average 2.97 sd above 0
```

## nested.py: nested validation of three ways to search

```bash
export MLFLOW_TRACKING_URI=http://127.0.0.1:5050
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=8 uv run python labs/149-tuning-without-fooling-yourself/nested.py
```

About ten minutes. It adds 9 parent runs and 540 child runs to `late-delivery-tuning`.

```
1. The orders and the folds
   96,470 delivered orders; outer folds: Sep-Nov 2017, Dec 2017-Feb 2018, Mar-May 2018

2. The outer loop: search on the folds before, score once on the outer fold
   search           outer fold         inner folds  inner best    outer
   grid             Sep-Nov 2017                 1      0.5997   0.5714
   random           Sep-Nov 2017                 1      0.6026   0.5703
   bayesian (TPE)   Sep-Nov 2017                 1      0.6050   0.5662
   grid             Dec 2017-Feb 2018            2      0.5867   0.6218
   random           Dec 2017-Feb 2018            2      0.5924   0.6300
   bayesian (TPE)   Dec 2017-Feb 2018            2      0.5915   0.6230
   grid             Mar-May 2018                 3      0.6006   0.6821
   random           Mar-May 2018                 3      0.6049   0.6905
   bayesian (TPE)   Mar-May 2018                 3      0.6031   0.6893

   mean over the three outer folds
   grid             inner best 0.5956   outer 0.6251
   random           inner best 0.6000   outer 0.6303
   bayesian (TPE)   inner best 0.5999   outer 0.6262

3. The same outer folds for models not tuned here
   logistic regression (course)       0.6031  0.5935  0.6604   mean 0.6190
   LightGBM defaults (100 trees)      0.5579  0.6193  0.6662   mean 0.6144
   challenger's recipe (boosted.py)   0.5713  0.6285  0.6894   mean 0.6297
   nested grid                        0.5714  0.6218  0.6821   mean 0.6251
   nested random                      0.5703  0.6300  0.6905   mean 0.6303
   nested bayesian (TPE)              0.5662  0.6230  0.6893   mean 0.6262

4. The candidate of four_ways.py on the same folds (chosen while seeing them)
   candidate (four_ways.py)           0.5885  0.6299  0.6944   mean 0.6376

5. Paired bootstrap on the outer blocks: nested Bayesian procedure - challenger
   mean difference -0.0036, 95% range -0.0068 to -0.0003

6. Written to data/labs/149-tuning/nested.json
```

## exam.py: the rules, the exam once, the decision

```bash
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=8 uv run python labs/149-tuning-without-fooling-yourself/exam.py
```

About 20 seconds. Run once, after `four_ways.py` had fixed the candidate and `nested.py` had written its summary.

```
1. The orders, the rules (fixed before the exam), the candidate
   96,470 delivered orders
   A. the candidate becomes @champion only if, on the same exam, against the logistic model:
      a. the paired range of the AUC difference is not entirely below 0
      b. the paired range of the Leo's list difference (fair) is not entirely below 0
      c. exam AUC >= 0.70 and Leo's list >= 50 (the floors of checks.py)
      d. the behavior checks hold for every exam order
   B. if A says no, it replaces the challenger only if, before the exam:
      1. its mean backtest AUC is higher than the challenger's
      2. the nested mean outer AUC of its procedure beats the challenger's recipe there
      (the exam plays no part in B)
   candidate (four_ways.py, Bayesian optimization, seed 0): {'learning_rate': 0.0419573, 'num_leaves': 7, 'min_child_samples': 28, 'reg_lambda': 8.97487, 'subsample': 0.530256, 'colsample_bytree': 0.951552, 'max_bin': 63, 'subsample_freq': 1}

2. The backtest (four folds before the exam)
   challenger (boosted.py)  AUC 0.5997  0.5713  0.6285  0.6894   mean 0.6222   Leo (fair, mean) 156.0
   candidate (tuned)        AUC 0.6010  0.5885  0.6299  0.6944   mean 0.6284   Leo (fair, mean) 162.1

3. The exam, once (trained before 2018-06-01, scored on June to August 2018)
   champion (logistic)      AUC 0.7343  Leo (fair)  76.0  ECE 0.0535  Brier 0.03729
   challenger (boosted.py)  AUC 0.5702  Leo (fair)  79.0  ECE 0.0518  Brier 0.03942  (95 trees)
   candidate (tuned)        AUC 0.5866  Leo (fair)  80.0  ECE 0.0535  Brier 0.03959  (175 trees)

4. Rule A: the candidate against the champion
   a. AUC -0.1477 (95% range -0.1666 to -0.1295) -> FAILS
   b. Leo +4.0 (95% range -6.0 to +15.0) -> passes
   c. floors: AUC 0.5866 >= 0.7, Leo 80.0 >= 50 -> FAILS
   d. 5 more promised days lower it      BROKEN (right way for 96.7% of orders)
   d. 5 fewer promised days raise it     BROKEN (right way for 86.7% of orders)
   d. 1,000 km farther raises it         BROKEN (right way for 98.4% of orders)
   d. 1 gram heavier moves it < 0.0001   BROKEN (largest 0.03095)
   -> rule A: NO, the champion stays

5. Rule B: the candidate against the challenger, before the exam
   1. backtest mean AUC 0.6284 vs 0.6222 -> passes
   2. nested outer AUC 0.6262 vs the challenger's recipe 0.6297 (paired range -0.0068 to -0.0003) -> FAILS
   -> rule B: NO, the challenger stays (version 2)
   for information only: candidate - challenger on the exam, AUC +0.0165 (+0.0120 to +0.0211)
```

The registry is unchanged: `registry list` still shows version 1 `@champion` (logistic) and version 2 `@challenger` (LightGBM, the recipe of `boosted.py`).

## Your own search in fifteen lines (practice step 2)

The script of practice step 2, run three times:

```bash
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=8 uv run python labs/149-tuning-without-fooling-yourself/mini_search.py
```

```
6 complete, 14 pruned, 50 fold-fits
best mean AUC 0.6234 in trial 11
{'learning_rate': 0.012, 'num_leaves': 5, 'min_child_samples': 12, 'reg_lambda': 5.113, 'subsample': 0.559, 'colsample_bytree': 0.938, 'max_bin': 134}
```

The same three lines in all three runs; 19.37, 19.68 and 19.89 seconds for the whole command (median 19.7 s, loading the orders included).
