# Results of the lab 'Stacking and blending'

Every number on the page 'Stacking and blending' comes from the four scripts of this folder, run on this server (DGX-1, 80 logical processors shared with other programs; no graphics card used) on 2026-12-27. The commands are below each heading. The database is only read. Reading the database is not repeatable to the last digit (PostgreSQL computes averages in parallel), so a new run may move the last digit of some numbers; timings move more, because the server is shared.

Library versions: scikit-learn 1.10.0, LightGBM 4.7.0, XGBoost 3.5.0. The scripts reuse the lab of 'XGBoost, LightGBM and CatBoost' (`../147-xgboost-lightgbm-and-catboost/common.py` and `richer_inputs.py`); the base models' numbers on the backtest are the same as there.

The order of work, for the record: `diversity.py` and `combine.py` ran first. The first version of `combine.py` had only stacks with free meta-model weights; fold 1 scored 0.4125 (below a coin) and the weights bet against some base models, so stacks with weights at least 0 were added and the free one kept in the table. A quick comparison in a scratch copy (not part of this folder) also tried ranks instead of logits and one inner block instead of three; neither did better on the backtest. That choice was made on the backtest. The spring result of `combine.py` part 5 was then copied into `exam.py` (`SPRING_GAIN`), the rule was written at its top, and `exam.py` was run once.

## diversity.py

```bash
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=8 uv run python labs/152-stacking-and-blending/diversity.py
```

```
1. The orders and the forward predictions of the five base models
   96,470 orders; base models: logistic (course), logistic + slack, LightGBM, forest (ours), XGBoost rich
2. Each base model alone (AUC of the four blocks, mean AUC, Leo's list fair, mean)
   logistic (course)    0.6145  0.6031  0.5935  0.6604   mean 0.6179  Leo  151.5
   logistic + slack     0.6175  0.6093  0.6339  0.7042   mean 0.6412  Leo  164.8
   LightGBM             0.5997  0.5713  0.6285  0.6894   mean 0.6222  Leo  156.0
   forest (ours)        0.5889  0.5788  0.6129  0.6926   mean 0.6183  Leo  151.8
   XGBoost rich         0.5952  0.5925  0.6854  0.7018   mean 0.6437  Leo  157.3
3. How alike are they? Correlations, averaged over the four blocks
   correlation of the chances of late (Pearson)
                     LR  LR+slack      LGBM    forest  XGB rich
   LR             1.000     0.951     0.706     0.693     0.427
   LR+slack       0.951     1.000     0.736     0.739     0.465
   LGBM           0.706     0.736     1.000     0.911     0.530
   forest         0.693     0.739     0.911     1.000     0.511
   XGB rich       0.427     0.465     0.530     0.511     1.000
   correlation of the ranks (Spearman)
                     LR  LR+slack      LGBM    forest  XGB rich
   LR             1.000     0.929     0.676     0.705     0.545
   LR+slack       0.929     1.000     0.738     0.758     0.575
   LGBM           0.676     0.738     1.000     0.919     0.600
   forest         0.705     0.758     0.919     1.000     0.596
   XGB rich       0.545     0.575     0.600     0.596     1.000
   correlation of the errors y - p
                     LR  LR+slack      LGBM    forest  XGB rich
   LR             1.000     0.999     0.998     0.998     0.991
   LR+slack       0.999     1.000     0.998     0.998     0.992
   LGBM           0.998     0.998     1.000     0.999     0.993
   forest         0.998     0.998     0.999     1.000     0.992
   XGB rich       0.991     0.992     0.993     0.992     1.000
   correlation of the ranks among the LATE orders only (alike misses?)
                     LR  LR+slack      LGBM    forest  XGB rich
   LR             1.000     0.951     0.711     0.759     0.553
   LR+slack       0.951     1.000     0.754     0.784     0.588
   LGBM           0.711     0.754     1.000     0.926     0.615
   forest         0.759     0.784     0.926     1.000     0.612
   XGB rich       0.553     0.588     0.615     0.612     1.000
4. Leo's lists (the riskiest 5% of each block; ties at the cut by a random draw)
   four blocks: 5,415 late orders, 3,341 calls per model
   model                 late caught   caught by no other model
   logistic (course)             606                         40
   logistic + slack              659                         62
   LightGBM                      627                         39
   forest (ours)                 610                         20
   XGBoost rich                  628                        355
   late orders on at least one list: 1,260; on all five lists: 168
   share of the row model's calls that the column model also makes
                     LR  LR+slack      LGBM    forest  XGB rich
   LR             1.000     0.840     0.611     0.634     0.268
   LR+slack       0.840     1.000     0.612     0.663     0.289
   LGBM           0.611     0.612     1.000     0.796     0.306
   forest         0.634     0.663     0.796     1.000     0.312
   XGB rich       0.268     0.289     0.306     0.312     1.000
   fair count check (ties counted in proportion), Leo's list summed over the blocks:
   logistic (course)       606.0
   logistic + slack        659.0
   LightGBM                623.9
   forest (ours)           607.4
   XGBoost rich            629.2
```

## combine.py

```bash
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=8 uv run python labs/152-stacking-and-blending/combine.py
```

```
1. The orders and the forward predictions (5 base models x 5 blocks)
2-3. The backtest of the combinations (folds 1-4, test = the block)
   model or combination               AUC of folds 1-4                     means over the folds
   logistic (course)                  0.6145  0.6031  0.5935  0.6604   mean 0.6179  Leo  151.5  ECE 0.0346
   logistic + slack                   0.6175  0.6093  0.6339  0.7042   mean 0.6412  Leo  164.8  ECE 0.0343
   LightGBM                           0.5997  0.5713  0.6285  0.6894   mean 0.6222  Leo  156.0  ECE 0.0353
   forest (ours)                      0.5889  0.5788  0.6129  0.6926   mean 0.6183  Leo  151.8  ECE 0.0350
   XGBoost rich                       0.5952  0.5925  0.6854  0.7018   mean 0.6437  Leo  157.3  ECE 0.0248
   mean of chances, all five          0.6164  0.5965  0.6489  0.7261   mean 0.6470  Leo  172.8  ECE 0.0343
   mean of ranks, all five            0.6162  0.5985  0.6462  0.7159   mean 0.6442  Leo  169.2  (ranks: no ECE)
   mean of ranks, LR + LightGBM       0.6160  0.5912  0.6169  0.6925   mean 0.6291  Leo  162.5  (ranks: no ECE)
   mean of ranks, LR + XGBoost rich   0.6163  0.6068  0.6569  0.7099   mean 0.6475  Leo  171.8  (ranks: no ECE)
   blend (weights on the holdout)     0.6184  0.6063  0.6633  0.7159   mean 0.6510  Leo  178.5  (ranks: no ECE)
   stack, free weights                0.4125  0.6147  0.6751  0.7139   mean 0.6041  Leo  175.8  ECE 0.0392
   stack, weights >= 0                0.6194  0.6078  0.6695  0.7233   mean 0.6550  Leo  182.8  ECE 0.0360
   stack >= 0 + promised_days         0.6075  0.6119  0.6727  0.7218   mean 0.6535  Leo  179.8  ECE 0.0340
   blend weights chosen on each holdout (LR, LR+slack, LGBM, forest, XGB rich)
   fold 1: 0.8 0.0 0.0 0.0 0.2   (AUC on the holdout 0.5554)
   fold 2: 0.0 0.6 0.2 0.0 0.2   (AUC on the holdout 0.6227)
   fold 3: 0.0 0.7 0.0 0.0 0.3   (AUC on the holdout 0.6116)
   fold 4: 0.0 0.2 0.0 0.0 0.8   (AUC on the holdout 0.6883)
   meta-model weights on the scaled logits (LR, LR+slack, LGBM, forest, XGB rich)
   fold 1 stack, free weights          +0.551 -0.091 -0.351 +0.003 +0.092
   fold 1 stack, weights >= 0          +0.249 +0.000 +0.000 +0.000 +0.018
   fold 1 stack >= 0 + promised_days   +0.662 +0.000 +0.000 +0.004 +0.000 +0.439
   fold 2 stack, free weights          +0.023 +0.270 -0.187 +0.104 +0.073
   fold 2 stack, weights >= 0          +0.000 +0.323 +0.000 +0.025 +0.000
   fold 2 stack >= 0 + promised_days   +0.003 +0.386 +0.000 +0.055 +0.000 +0.207
   fold 3 stack, free weights          -1.133 +1.406 +0.065 -0.123 +0.080
   fold 3 stack, weights >= 0          +0.000 +0.203 +0.000 +0.000 +0.093
   fold 3 stack >= 0 + promised_days   +0.000 +0.209 +0.000 +0.000 +0.094 +0.026
   fold 4 stack, free weights          -0.897 +1.151 -0.006 -0.059 +0.302
   fold 4 stack, weights >= 0          +0.000 +0.209 +0.000 +0.000 +0.295
   fold 4 stack >= 0 + promised_days   +0.000 +0.217 +0.000 +0.000 +0.290 +0.067
   check, fold 4: our free meta-model vs scikit-learn's LogisticRegression():
   largest difference between their weights 2.3e-03
4. Leakage on purpose: how the meta-model's training rows were predicted
   (AUCs are means over the inner blocks and over the four folds)
   way                    AUC of each base model on the meta rows      meta, own rows  meta, test
                          LR  LR+slack  LGBM  forest  XGB rich        
   fold 1 in-sample       meta weights +0.000 +0.000 +0.000 +0.138 +0.613
   fold 1 random 5-fold   meta weights +0.104 +0.050 +0.000 +0.000 +0.373
   fold 2 in-sample       meta weights +0.000 +0.000 +0.016 +0.005 +0.568
   fold 2 random 5-fold   meta weights +0.045 +0.021 +0.000 +0.000 +0.440
   fold 3 in-sample       meta weights +0.000 +0.000 +0.026 +0.000 +0.645
   fold 3 random 5-fold   meta weights +0.024 +0.000 +0.000 +0.000 +0.580
   fold 4 in-sample       meta weights +0.000 +0.000 +0.000 +0.000 +0.887
   fold 4 random 5-fold   meta weights +0.000 +0.024 +0.000 +0.000 +0.710
   time-ordered (honest)  0.5830  0.5871  0.5421  0.5594  0.5631               0.5930      0.6550
   in-sample              0.6114  0.6146  0.6453  0.6395  0.7070               0.7090      0.6454
   random 5-fold          0.6088  0.6116  0.5955  0.6001  0.6495               0.6531      0.6521
   per fold, meta on the test block:
   time-ordered  0.6194  0.6078  0.6695  0.7233
   in-sample     0.6021  0.5922  0.6855  0.7018
   random 5-fold 0.6172  0.6020  0.6848  0.7042
5. The spring (fold 4, March to May 2018): paired bootstrap against the course model
   (1,000 paired draws of the 20,550 orders, seed 0; 95% ranges)
   logistic + slack                   AUC +0.0439 (+0.0381 to +0.0502)   Leo  +18.0 (  -2.0 to  +39.0)
   LightGBM                           AUC +0.0290 (+0.0196 to +0.0386)   Leo   +7.8 ( -10.4 to  +24.9)
   forest (ours)                      AUC +0.0322 (+0.0230 to +0.0415)   Leo   +3.5 ( -14.0 to  +21.7)
   XGBoost rich                       AUC +0.0415 (+0.0275 to +0.0550)   Leo  +36.0 (  -2.0 to  +70.0)
   mean of chances, all five          AUC +0.0658 (+0.0567 to +0.0744)   Leo  +37.0 ( +16.0 to  +57.0)
   mean of ranks, all five            AUC +0.0555 (+0.0483 to +0.0622)   Leo  +24.0 (  +6.0 to  +42.0)
   mean of ranks, LR + LightGBM       AUC +0.0321 (+0.0271 to +0.0373)   Leo  +12.0 (  -4.0 to  +26.0)
   mean of ranks, LR + XGBoost rich   AUC +0.0496 (+0.0416 to +0.0567)   Leo  +37.0 ( +14.0 to  +56.5)
   blend (weights on the holdout)     AUC +0.0555 (+0.0432 to +0.0670)   Leo  +61.0 ( +30.0 to  +90.0)
   stack, free weights                AUC +0.0536 (+0.0412 to +0.0666)   Leo  +55.0 ( +22.0 to  +97.0)
   stack, weights >= 0                AUC +0.0629 (+0.0517 to +0.0735)   Leo  +66.0 ( +38.0 to  +97.0)
   stack >= 0 + promised_days         AUC +0.0615 (+0.0502 to +0.0725)   Leo  +70.0 ( +39.0 to  +97.0)
6. The cost: train on the 57,317 orders before March 2018, score 20,550 (Mar-May)
   medians of 3 runs; LightGBM and XGBoost n_jobs=8, our forest 8
   processes, the logistic regressions one thread (OPENBLAS_NUM_THREADS=1)
   logistic (course)    train once and score:   0.058 s
   logistic + slack     train once and score:   0.072 s
   LightGBM             train once and score:   0.151 s
   forest (ours)        train once and score:   3.032 s
   XGBoost rich         train once and score:   0.443 s
   all five base models once: 3.756 s
   meta-model: train 32.8 ms on 46,253 rows, score 2.1 ms
   a stack with 3 inner blocks trains every base model 4 times (once per inner block and once on all orders): about 15 s
```

## sklearn_stacking.py

```bash
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=8 uv run python labs/152-stacking-and-blending/sklearn_stacking.py
```

```
1. StackingClassifier's defaults in scikit-learn 1.10.0
   cv = None
   final_estimator = None
   stack_method = 'auto'
   passthrough = False
   cv=None for a classifier with a yes/no label becomes: StratifiedKFold(n_splits=5, random_state=None, shuffle=False)
2. The default split on the 57,317 orders before March 2018, sorted by time
   part 1: predicts orders of 2016-09-15 to 2017-08-29; 77.4% of its training orders come after them
   part 2: predicts orders of 2017-06-01 to 2017-11-24; 48.3% of its training orders come after them
   part 3: predicts orders of 2017-08-31 to 2017-12-09; 37.2% of its training orders come after them
   part 4: predicts orders of 2017-11-16 to 2018-02-11; 9.2% of its training orders come after them
   part 5: predicts orders of 2018-01-09 to 2018-02-28; 0.0% of its training orders come after them
3. cv=TimeSeriesSplit(5)
   ValueError: cross_val_predict only works for partitions
4. The backtest with three scikit-learn base models (AUC of folds 1-4, mean, Leo)
   fold 1 a. meta weights (logistic, lightgbm, forest): +1.77 +1.13 +0.86
   fold 1 b. meta weights (logistic, lightgbm, forest): +2.56 +1.95 +1.86
   fold 1 d. meta weights (logistic, lightgbm, forest): +1.27 -0.33 +0.06
   fold 2 a. meta weights (logistic, lightgbm, forest): +2.49 +2.69 +2.10
   fold 2 b. meta weights (logistic, lightgbm, forest): +2.55 +3.52 +2.45
   fold 2 d. meta weights (logistic, lightgbm, forest): +2.50 +0.89 +1.15
   fold 3 a. meta weights (logistic, lightgbm, forest): +3.53 +4.13 +1.88
   fold 3 b. meta weights (logistic, lightgbm, forest): +4.19 +6.56 +2.80
   fold 3 d. meta weights (logistic, lightgbm, forest): +3.26 +3.49 +1.29
   fold 4 a. meta weights (logistic, lightgbm, forest): +4.56 -0.04 +3.66
   fold 4 b. meta weights (logistic, lightgbm, forest): +3.50 +6.90 +3.47
   fold 4 d. meta weights (logistic, lightgbm, forest): +3.89 +5.73 +2.81
   logistic alone                     0.6145  0.6031  0.5935  0.6604   mean 0.6179  Leo  151.5
   lightgbm alone                     0.5881  0.5783  0.6314  0.6859   mean 0.6209  Leo  160.1
   forest alone                       0.5884  0.5727  0.5961  0.6925   mean 0.6124  Leo  147.6
   a. default cv (5 parts, in order)  0.6073  0.5877  0.6171  0.6952   mean 0.6268  Leo  160.0
   b. KFold(5, shuffle=True)          0.6051  0.5866  0.6188  0.6970   mean 0.6269  Leo  161.8
   c. prefit on the last 3 months     0.5389  0.5745  0.5788  0.6745   mean 0.5917  Leo  153.8
   d. time-ordered stack (ours)       0.6019  0.5928  0.6173  0.6971   mean 0.6273  Leo  160.2
   AUC of the out-of-fold predictions the meta-model learned from, scored on the
   rows of the inner blocks, block by block (means): logistic, lightgbm, forest
   default cv       0.5872  0.5478  0.5625
   shuffled KFold   0.6088  0.5978  0.5985
   time-ordered     0.5830  0.5382  0.5456
```

## exam.py

```bash
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=8 uv run python labs/152-stacking-and-blending/exam.py
```

```
1. The orders and the forward predictions on every block up to the exam
   exam: 18,603 orders (3.61% late), 930 calls; trained on 77,867 orders before
2. Every combination, built as for a fold of the backtest
   blend weights chosen on March-May 2018 (LR, LR+slack, LGBM, forest, XGB rich): 0.0 0.4 0.0 0.1 0.5
   stack, free weights          meta weights -0.515 +0.944 -0.254 +0.045 +0.359
   stack, weights >= 0          meta weights +0.000 +0.297 +0.000 +0.000 +0.309
   stack >= 0 + promised_days   meta weights +0.000 +0.306 +0.000 +0.000 +0.305 +0.042
3. Backtest (mean of four folds) and the exam, once
   candidate                          backtest    Leo | exam AUC    Leo     ECE
   logistic (course)                    0.6179  151.5 |   0.7343   76.0  0.0535
   logistic + slack                     0.6412  164.8 |   0.6420   95.0  0.0579
   LightGBM                             0.6222  156.0 |   0.5702   79.0  0.0518
   forest (ours)                        0.6183  151.8 |   0.4882   75.0  0.0533
   XGBoost rich                         0.6437  157.3 |   0.5796   67.0  0.0698
   mean of chances, all five            0.6470  172.8 |   0.6101   84.0  0.0556
   mean of ranks, all five              0.6442  169.2 |   0.6132   79.0     -  
   mean of ranks, LR + LightGBM         0.6291  162.5 |   0.6652   70.0     -  
   mean of ranks, LR + XGBoost rich     0.6475  171.8 |   0.6752   86.0     -  
   blend (weights on the holdout)       0.6510  178.5 |   0.6019   85.0     -  
   stack, free weights                  0.6041  175.8 |   0.5717   76.0  0.1056
   stack, weights >= 0                  0.6550  182.8 |   0.6151   86.0  0.1156
   stack >= 0 + promised_days           0.6535  179.8 |   0.6005   80.0  0.1137
   backtest winner among the combinations (highest mean AUC): stack, weights >= 0
4. Paired bootstrap against the course model on the exam (1,000 draws, seed 0)
   logistic + slack                   AUC -0.0923 (-0.1055 to -0.0801)   Leo  +19.0 (  +6.0 to  +32.0)   fails the rule; no hedge
   LightGBM                           AUC -0.1641 (-0.1842 to -0.1450)   Leo   +3.0 (  -9.0 to  +14.0)   fails the rule; no hedge
   forest (ours)                      AUC -0.2461 (-0.2712 to -0.2209)   Leo   -1.0 ( -12.0 to   +9.2)   fails the rule; no hedge
   XGBoost rich                       AUC -0.1547 (-0.1750 to -0.1339)   Leo   -9.0 ( -23.0 to   +8.0)   fails the rule; no hedge
   mean of chances, all five          AUC -0.1242 (-0.1402 to -0.1076)   Leo   +8.0 (  -2.0 to  +20.0)   fails the rule; no hedge
   mean of ranks, all five            AUC -0.1211 (-0.1370 to -0.1055)   Leo   +3.0 (  -6.0 to  +13.0)   fails the rule; no hedge
   mean of ranks, LR + LightGBM       AUC -0.0691 (-0.0793 to -0.0593)   Leo   -6.0 ( -13.0 to   +3.3)   fails the rule; no hedge
   mean of ranks, LR + XGBoost rich   AUC -0.0591 (-0.0694 to -0.0483)   Leo  +10.0 (  -1.0 to  +24.0)   fails the rule; no hedge
   blend (weights on the holdout)     AUC -0.1324 (-0.1503 to -0.1148)   Leo   +9.0 (  -5.0 to  +22.0)   fails the rule; no hedge
   stack, free weights                AUC -0.1626 (-0.1830 to -0.1432)   Leo   +0.0 ( -18.0 to  +17.0)   fails the rule; no hedge
   stack, weights >= 0                AUC -0.1192 (-0.1357 to -0.1024)   Leo  +10.0 (  -2.0 to  +23.0)   fails the rule; no hedge
   stack >= 0 + promised_days         AUC -0.1338 (-0.1517 to -0.1159)   Leo   +4.0 (  -8.0 to  +17.0)   fails the rule; no hedge
5a. AUC by month of the exam
                                          June     July   August
   logistic (course)                    0.7218   0.6630   0.6567
   logistic + slack                     0.7109   0.5953   0.5027
   LightGBM                             0.6992   0.5808   0.4130
   forest (ours)                        0.6899   0.5487   0.3582
   XGBoost rich                         0.7606   0.5794   0.4250
   mean of chances, all five            0.7407   0.5911   0.4469
   mean of ranks, all five              0.7361   0.5911   0.4521
   mean of ranks, LR + LightGBM         0.7251   0.6216   0.5159
   mean of ranks, LR + XGBoost rich     0.7649   0.6271   0.5324
   blend (weights on the holdout)       0.7502   0.5848   0.4407
   stack, free weights                  0.7082   0.5513   0.4409
   stack, weights >= 0                  0.7480   0.5923   0.4546
   stack >= 0 + promised_days           0.7455   0.5858   0.4412
5b. How alike the course model and each base model rank the orders (Spearman)
   logistic (course) vs logistic + slack     backtest (mean) +0.929   exam +0.855
   logistic (course) vs LightGBM             backtest (mean) +0.676   exam +0.700
   logistic (course) vs forest (ours)        backtest (mean) +0.705   exam +0.554
   logistic (course) vs XGBoost rich         backtest (mean) +0.545   exam +0.582
```
