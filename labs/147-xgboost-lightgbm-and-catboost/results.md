# Results: XGBoost, LightGBM and CatBoost

Every number on the page 'XGBoost, LightGBM and CatBoost' comes from the six scripts of this folder, run on our server (DGX-1, 80 logical processors shared with other programs; library versions xgboost 3.5.0, lightgbm 4.7.0, catboost 1.2.10, scikit-learn 1.10.0). Below is what each printed, with the command that reproduces it. Timings change a little from run to run; reading the database is not repeatable to the last digit ('Which model is the real one? A registry'), so a fourth decimal can move by one between runs (seen once in `settings_study.py`: `min_split_gain 5`, fold 3, 0.6174 in one run and 0.6176 in the next).

The scripts never write to the database. CatBoost always gets `allow_writing_files=False`, so no folder `catboost_info/` appears.

The exam (`exam.py`) was opened once, after the candidates and the rule were fixed in the code.

## race.py: the race on the backtest, and the speed

```bash
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=8 uv run python labs/147-xgboost-lightgbm-and-catboost/race.py
```

```
1. The orders
   96,470 delivered orders, 6.77% late

2. The race on the backtest (train before each block, test on its three months)
   folds: Jun-Aug 2017 (2017-06-01 to 2017-09-01), Sep-Nov 2017 (2017-09-01 to 2017-12-01), Dec 2017-Feb 2018 (2017-12-01 to 2018-03-01), Mar-May 2018 (2018-03-01 to 2018-06-01)
   fold 2017-06: 11,064 training orders (4.04% late), 11,200 test orders (2.90% late), Leo's list 560 calls
   fold 2017-09: 22,264 training orders (3.47% late), 15,916 test orders (8.00% late), Leo's list 796 calls
   fold 2017-12: 38,180 training orders (5.36% late), 19,137 test orders (9.09% late), Leo's list 957 calls
   fold 2018-03: 57,317 training orders (6.60% late), 20,550 test orders (10.11% late), Leo's list 1028 calls
   model                              AUC of folds 1-4                     means over the four folds
   logistic regression (course)       0.6145  0.6031  0.5935  0.6604   mean 0.6179  Leo  151.5  ECE 0.0346  Brier 0.06906
   ours (src/scratch), 74 trees       0.5115  0.5743  0.6109  0.6929   mean 0.5974  Leo  147.2  ECE 0.0333  Brier 0.06887
   HistGradientBoosting, 74 trees     0.5863  0.5813  0.6287  0.6847   mean 0.6202  Leo  162.4  ECE 0.0334  Brier 0.06871
   XGBoost defaults                   0.5377  0.5506  0.5975  0.6359   mean 0.5804  Leo  128.4  ECE 0.0402  Brier 0.07076  trees 100/100/100/100
   LightGBM defaults                  0.5695  0.5579  0.6193  0.6662   mean 0.6032  Leo  136.5  ECE 0.0344  Brier 0.06965  trees 100/100/100/100
   CatBoost defaults                  0.5729  0.5562  0.6173  0.6569   mean 0.6008  Leo  142.6  ECE 0.0338  Brier 0.06953  trees 1000/1000/1000/1000
   XGBoost shared recipe              0.5748  0.5698  0.6310  0.6836   mean 0.6148  Leo  155.3  ECE 0.0331  Brier 0.06894  trees 7/9/83/51
   LightGBM shared recipe             0.5694  0.5741  0.6197  0.6857   mean 0.6122  Leo  150.1  ECE 0.0344  Brier 0.06913  trees 3/4/39/22
   CatBoost shared recipe             0.5908  0.5781  0.6291  0.6805   mean 0.6196  Leo  156.1  ECE 0.0342  Brier 0.06900  trees 10/23/190/63
   CatBoost shared, starting from 0   0.6087  0.5733  0.6033  0.6583   mean 0.6109  Leo  156.8  ECE 0.0663  Brier 0.07265  trees 39/113/26/32

3. Speed: train on 57,317 orders (before March 2018), score 20,550 (March-May)
   medians of 3 runs; our boosting, HistGradientBoosting and the logistic regression
   run on one thread; the libraries with 1 and with 8 threads
   logistic regression (course)     1 thread   fit   0.037 s   predict     2.8 ms
   ours (src/scratch), 74 trees     1 thread   fit   2.105 s   predict   138.6 ms
   HistGradientBoosting, 74 trees   1 thread   fit   0.217 s   predict    53.1 ms
   XGBoost defaults (100 trees)     1 thread   fit   0.343 s   predict    30.3 ms
   XGBoost defaults (100 trees)     8 threads  fit   0.141 s   predict     6.6 ms
   LightGBM defaults (100 trees)    1 thread   fit   0.283 s   predict    78.0 ms
   LightGBM defaults (100 trees)    8 threads  fit   0.160 s   predict    16.8 ms
   CatBoost defaults (1000 trees)   1 thread   fit   9.801 s   predict    14.7 ms
   CatBoost defaults (1000 trees)   8 threads  fit   4.711 s   predict    11.0 ms
   XGBoost, 300 trees depth 4       1 thread   fit   0.753 s   predict    58.3 ms
   XGBoost, 300 trees depth 4       8 threads  fit   0.357 s   predict    10.1 ms
   LightGBM, 300 trees 15 leaves    1 thread   fit   0.626 s   predict   311.1 ms
   LightGBM, 300 trees 15 leaves    8 threads  fit   0.320 s   predict    45.3 ms
   CatBoost, 300 trees depth 4      1 thread   fit   2.475 s   predict     5.4 ms
   CatBoost, 300 trees depth 4      8 threads  fit   1.172 s   predict     5.5 ms
```

## settings_study.py: which settings matter

```bash
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=8 uv run python labs/147-xgboost-lightgbm-and-catboost/settings_study.py
```

```
1. The orders
   96,470 delivered orders

2-3. One change at a time, scored on the four folds of the backtest
   variant                              AUC of folds 1-4                     means over the four folds

   a. learning rate and number of trees
   rate 0.3, early stopping             0.5518  0.5545  0.6037  0.6734   mean 0.5958  Leo  143.8  ECE 0.0337  Brier 0.06936  trees 1/1/3/2
   rate 0.1, early stopping             0.5518  0.5673  0.6195  0.6838   mean 0.6056  Leo  149.7  ECE 0.0344  Brier 0.06910  trees 1/3/20/12
   rate 0.05, early stopping (base)     0.5694  0.5741  0.6197  0.6857   mean 0.6122  Leo  150.1  ECE 0.0344  Brier 0.06913  trees 3/4/39/22
   rate 0.02, early stopping            0.5742  0.5679  0.6192  0.6837   mean 0.6113  Leo  150.6  ECE 0.0341  Brier 0.06919  trees 14/15/80/47
   rate 0.01, early stopping            0.5750  0.5676  0.6180  0.6845   mean 0.6113  Leo  150.1  ECE 0.0342  Brier 0.06917  trees 23/28/147/105
   rate 0.05, 50 trees, no stopping     0.5938  0.5726  0.6227  0.6836   mean 0.6182  Leo  155.6  ECE 0.0336  Brier 0.06894  trees 50/50/50/50
   rate 0.05, 300 trees, no stopping    0.5666  0.5642  0.6229  0.6708   mean 0.6061  Leo  140.8  ECE 0.0336  Brier 0.06938  trees 300/300/300/300
   rate 0.05, 1000 trees, no stopping   0.5481  0.5510  0.6038  0.6537   mean 0.5891  Leo  128.5  ECE 0.0385  Brier 0.07055  trees 1000/1000/1000/1000
   rate 0.05, early stopping on AUC     0.5831  0.5740  0.6148  0.6762   mean 0.6120  Leo  152.7  ECE 0.0321  Brier 0.06889  trees 13/48/24/136

   b. size of the trees
   num_leaves 3                         0.5763  0.5544  0.6260  0.6746   mean 0.6078  Leo  152.1  ECE 0.0348  Brier 0.06916  trees 4/20/236/61
   num_leaves 7                         0.5781  0.5677  0.6211  0.6829   mean 0.6124  Leo  155.5  ECE 0.0349  Brier 0.06915  trees 5/7/56/28
   num_leaves 15 (base)                 0.5694  0.5741  0.6197  0.6857   mean 0.6122  Leo  150.1  ECE 0.0344  Brier 0.06913  trees 3/4/39/22
   num_leaves 31 (default)              0.5685  0.5579  0.6183  0.6767   mean 0.6053  Leo  152.9  ECE 0.0349  Brier 0.06924  trees 3/5/19/14
   num_leaves 63                        0.5457  0.5538  0.6129  0.6675   mean 0.5950  Leo  146.6  ECE 0.0339  Brier 0.06928  trees 3/2/14/14
   num_leaves 255                       0.5338  0.5380  0.5849  0.6461   mean 0.5757  Leo  129.2  ECE 0.0335  Brier 0.06957  trees 3/1/6/7
   max_depth 2 (num_leaves 63)          0.5779  0.5567  0.6261  0.6793   mean 0.6100  Leo  154.0  ECE 0.0349  Brier 0.06916  trees 3/9/162/50
   max_depth 4 (num_leaves 63)          0.5764  0.5670  0.6221  0.6856   mean 0.6128  Leo  153.3  ECE 0.0340  Brier 0.06912  trees 5/9/32/23

   c. leaf brake
   min_child_samples 5                  0.5688  0.5696  0.6208  0.6834   mean 0.6106  Leo  153.3  ECE 0.0350  Brier 0.06917  trees 4/10/47/17
   min_child_samples 20 (default)       0.5694  0.5741  0.6197  0.6857   mean 0.6122  Leo  150.1  ECE 0.0344  Brier 0.06913  trees 3/4/39/22
   min_child_samples 200                0.5851  0.5717  0.6218  0.6779   mean 0.6141  Leo  164.5  ECE 0.0353  Brier 0.06922  trees 16/6/35/16
   min_child_samples 1000               0.5997  0.5713  0.6285  0.6894   mean 0.6222  Leo  156.0  ECE 0.0353  Brier 0.06914  trees 13/12/54/17
   min_child_samples 3000               0.5220  0.5620  0.6265  0.6901   mean 0.6002  Leo  146.5  ECE 0.0343  Brier 0.06906  trees 2/5/114/37

   d. regularization
   reg_lambda 0 (default)               0.5694  0.5741  0.6197  0.6857   mean 0.6122  Leo  150.1  ECE 0.0344  Brier 0.06913  trees 3/4/39/22
   reg_lambda 10                        0.5904  0.5772  0.6254  0.6830   mean 0.6190  Leo  156.8  ECE 0.0358  Brier 0.06923  trees 41/9/56/17
   reg_lambda 100                       0.5804  0.5700  0.6300  0.6863   mean 0.6167  Leo  158.5  ECE 0.0363  Brier 0.06925  trees 169/22/135/26
   reg_lambda 1000                      0.5916  0.5736  0.6319  0.6887   mean 0.6214  Leo  153.8  ECE 0.0357  Brier 0.06916  trees 818/84/755/124
   min_split_gain 1                     0.5694  0.5741  0.6172  0.6857   mean 0.6116  Leo  148.9  ECE 0.0342  Brier 0.06914  trees 3/4/30/22
   min_split_gain 5                     0.5795  0.5698  0.6176  0.6819   mean 0.6122  Leo  147.7  ECE 0.0340  Brier 0.06914  trees 5/9/28/20

   e. row and column sampling
   subsample 1.0 (default)              0.5694  0.5741  0.6197  0.6857   mean 0.6122  Leo  150.1  ECE 0.0344  Brier 0.06913  trees 3/4/39/22
   subsample 0.8                        0.5797  0.5687  0.6217  0.6828   mean 0.6132  Leo  149.6  ECE 0.0342  Brier 0.06920  trees 6/6/26/19
   subsample 0.5                        0.5817  0.5630  0.6210  0.6858   mean 0.6129  Leo  148.6  ECE 0.0340  Brier 0.06916  trees 8/7/24/19
   subsample 0.2                        0.5752  0.5483  0.6158  0.6862   mean 0.6064  Leo  153.0  ECE 0.0347  Brier 0.06924  trees 5/2/16/16
   colsample_bytree 0.67 (2 of 3)       0.5744  0.5753  0.6279  0.6864   mean 0.6160  Leo  144.7  ECE 0.0346  Brier 0.06910  trees 4/12/45/32
   colsample_bytree 0.34 (1 of 3)       0.5671  0.5188  0.5861  0.6281   mean 0.5750  Leo  109.1  ECE 0.0327  Brier 0.06962  trees 10/13/31/67

   f. bins of the histograms
   max_bin 7                            0.5686  0.5407  0.6094  0.6798   mean 0.5996  Leo  146.0  ECE 0.0368  Brier 0.06951  trees 6/4/40/14
   max_bin 15                           0.5853  0.5647  0.6171  0.6867   mean 0.6134  Leo  151.6  ECE 0.0351  Brier 0.06922  trees 14/10/42/16
   max_bin 63                           0.5728  0.5690  0.6235  0.6843   mean 0.6124  Leo  166.6  ECE 0.0344  Brier 0.06909  trees 3/6/41/23
   max_bin 255 (default)                0.5694  0.5741  0.6197  0.6857   mean 0.6122  Leo  150.1  ECE 0.0344  Brier 0.06913  trees 3/4/39/22
   max_bin 1023                         0.5657  0.5700  0.6211  0.6850   mean 0.6105  Leo  153.4  ECE 0.0339  Brier 0.06906  trees 3/10/40/26

   g. remedies for the summer
   monotone (+, 0, -)                   0.5889  0.5669  0.6291  0.6927   mean 0.6194  Leo  164.5  ECE 0.0340  Brier 0.06898  trees 5/5/66/34
   monotone (0, 0, -)                   0.5795  0.5698  0.6210  0.6879   mean 0.6145  Leo  152.1  ECE 0.0341  Brier 0.06906  trees 5/4/38/28
   last 12 months only                  0.5694  0.5741  0.6148  0.6796   mean 0.6095  Leo  147.2  ECE 0.0339  Brier 0.06918  trees 3/4/27/20
   last 6 months only                   0.5658  0.5730  0.6167  0.6839   mean 0.6099  Leo  153.5  ECE 0.0296  Brier 0.06860  trees 5/29/17/36

   h. XGBoost (shared recipe: rate 0.05, depth 4)
   max_depth 2                          0.5859  0.5542  0.6265  0.6826   mean 0.6123  Leo  154.9  ECE 0.0347  Brier 0.06914  trees 11/13/180/45
   max_depth 4                          0.5748  0.5698  0.6310  0.6836   mean 0.6148  Leo  155.3  ECE 0.0331  Brier 0.06894  trees 7/9/83/51
   max_depth 6                          0.5778  0.5535  0.6241  0.6831   mean 0.6096  Leo  148.1  ECE 0.0350  Brier 0.06919  trees 6/7/42/16
   max_depth 8                          0.5681  0.5509  0.6153  0.6721   mean 0.6016  Leo  140.9  ECE 0.0339  Brier 0.06928  trees 7/6/16/14
   max_depth 4, min_child_weight 10     0.5886  0.5715  0.6265  0.6838   mean 0.6176  Leo  158.1  ECE 0.0356  Brier 0.06918  trees 32/6/70/20
   max_depth 4, min_child_weight 50     0.5709  0.5726  0.6279  0.6848   mean 0.6140  Leo  154.4  ECE 0.0355  Brier 0.06924  trees 1/25/93/13

   i. CatBoost (shared recipe: rate 0.05, depth 4, start from the average)
   depth 2                              0.5862  0.5715  0.6267  0.6757   mean 0.6150  Leo  157.7  ECE 0.0353  Brier 0.06908  trees 8/33/456/96
   depth 4                              0.5908  0.5781  0.6291  0.6805   mean 0.6196  Leo  156.1  ECE 0.0342  Brier 0.06900  trees 10/23/190/63
   depth 6                              0.5984  0.5707  0.6292  0.6829   mean 0.6203  Leo  156.2  ECE 0.0341  Brier 0.06899  trees 15/26/153/56
   depth 8                              0.5918  0.5799  0.6268  0.6820   mean 0.6201  Leo  160.8  ECE 0.0347  Brier 0.06911  trees 13/18/76/27
   depth 4, l2_leaf_reg 1               0.5809  0.5777  0.6268  0.6797   mean 0.6163  Leo  157.6  ECE 0.0342  Brier 0.06898  trees 8/27/146/62
   depth 4, l2_leaf_reg 30              0.6133  0.5849  0.6226  0.6856   mean 0.6266  Leo  163.0  ECE 0.0343  Brier 0.06904  trees 39/33/194/75

4. How much each group of settings moved the mean backtest AUC (largest first)
   e. row and column sampling                                             0.5750 to 0.6160  (spread 0.0410)
   b. size of the trees                                                   0.5757 to 0.6128  (spread 0.0371)
   a. learning rate and number of trees                                   0.5891 to 0.6182  (spread 0.0290)
   c. leaf brake                                                          0.6002 to 0.6222  (spread 0.0221)
   h. XGBoost (shared recipe: rate 0.05, depth 4)                         0.6016 to 0.6176  (spread 0.0160)
   f. bins of the histograms                                              0.5996 to 0.6134  (spread 0.0138)
   i. CatBoost (shared recipe: rate 0.05, depth 4, start from the average) 0.6150 to 0.6266  (spread 0.0116)
   g. remedies for the summer                                             0.6095 to 0.6194  (spread 0.0099)
   d. regularization                                                      0.6116 to 0.6214  (spread 0.0099)

   best single change of LightGBM (groups a-f): min_child_samples 1000, mean AUC 0.6222
   its settings: {'learning_rate': 0.05, 'num_leaves': 15, 'min_child_samples': 1000}, early stopping True
```

## inside.py: the libraries opened up

```bash
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=8 uv run python labs/147-xgboost-lightgbm-and-catboost/inside.py
```

```
1. Second-order gradients on six made-up orders (learning rate 1, one tree of depth 1)
   distance [100, 200, 300, 400, 500, 600], late [0, 0, 1, 0, 1, 1], p = 0.5 for all
   g = p - y: [0.5, 0.5, -0.5, 0.5, -0.5, -0.5]   h = p (1 - p): [0.25, 0.25, 0.25, 0.25, 0.25, 0.25]
   lambda = 1: every question 'distance < t', by hand
     t 150: GL +0.5 HL 0.25  GR -0.5 HR 1.25  gain 0.1556 (bracket 0.3111)  leaves -0.4000 +0.2222
     t 250: GL +1.0 HL 0.50  GR -1.0 HR 1.00  gain 0.5833 (bracket 1.1667)  leaves -0.6667 +0.5000
     t 350: GL +0.5 HL 0.75  GR -0.5 HR 0.75  gain 0.1429 (bracket 0.2857)  leaves -0.2857 +0.2857
     t 450: GL +1.0 HL 1.00  GR -1.0 HR 0.50  gain 0.5833 (bracket 1.1667)  leaves -0.5000 +0.6667
     t 550: GL +0.5 HL 1.25  GR -0.5 HR 0.25  gain 0.1556 (bracket 0.3111)  leaves -0.2222 +0.4000
     best by hand: t 250 (gain 0.5833; t 450 ties with it)
     XGBoost's dump: 0:[f0<300] yes=1,no=2,missing=2,gain=1.16666663,cover=1.5 | 1:leaf=-0.666666687,cover=0.5 | 2:leaf=0.5,cover=1
   lambda = 0: every question 'distance < t', by hand
     t 150: GL +0.5 HL 0.25  GR -0.5 HR 1.25  gain 0.6000 (bracket 1.2000)  leaves -2.0000 +0.4000
     t 250: GL +1.0 HL 0.50  GR -1.0 HR 1.00  gain 1.5000 (bracket 3.0000)  leaves -2.0000 +1.0000
     t 350: GL +0.5 HL 0.75  GR -0.5 HR 0.75  gain 0.3333 (bracket 0.6667)  leaves -0.6667 +0.6667
     t 450: GL +1.0 HL 1.00  GR -1.0 HR 0.50  gain 1.5000 (bracket 3.0000)  leaves -1.0000 +2.0000
     t 550: GL +0.5 HL 1.25  GR -0.5 HR 0.25  gain 0.6000 (bracket 1.2000)  leaves -0.4000 +2.0000
     best by hand: t 250 (gain 1.5000; t 450 ties with it)
     XGBoost's dump: 0:[f0<300] yes=1,no=2,missing=2,gain=3,cover=1.5 | 1:leaf=-2,cover=0.5 | 2:leaf=1,cover=1
   gamma (min_split_loss) with lambda = 1: is the question kept?
     gamma 1.1: 0:[f0<300] yes=1,no=2,missing=2,gain=1.16666663,cover=1.5 | 1:leaf=-0.666666687,cover=0.5 | 2:leaf=0.5,cover=1
     gamma 1.2: 0:leaf=-0,cover=1.5

   fit orders 57,317, validation orders 20,550

2. How the trees grow (100 trees each, fit orders, the three inputs)
   XGBoost depthwise, max_depth 6           depth min 6 median 6 max 6   leaves min 8 median 41 max 62
   XGBoost lossguide, max_leaves 31         depth min 8 median 11 max 21   leaves min 31 median 31 max 31
   LightGBM leaf-wise, num_leaves 31        depth min 8 median 11 max 20   leaves min 31 median 31 max 31
   CatBoost symmetric, depth 6              depth min 6 median 6 max 6   leaves min 64 median 64 max 64
   CatBoost's first tree: one question per LEVEL, the same for every node of it:
     level 1: promised_days > 94.5
     level 2: promised_days > 24.5
     level 3: promised_days > 32.5
     level 4: distance_km > 923.4
     level 5: promised_days > 26.5
     level 6: promised_days > 31.5
     -> 64 leaves, found by 6 questions

3. Bins: different values per input, and the bins each library makes
   distance_km    54,203 different values   LightGBM bins  255   XGBoost cut points  257
   weight_kg       2,173 different values   LightGBM bins  255   XGBoost cut points  257
   promised_days      94 different values   LightGBM bins   80   XGBoost cut points   95
   XGBoost tree_method, 300 trees of depth 4, rate 0.05 (fit time, 1 and 8 threads)
     exact  1 thread   fit  5.739 s   validation AUC 0.6748
     exact  8 threads  fit  4.238 s   validation AUC 0.6748
     approx 1 thread   fit  3.960 s   validation AUC 0.6724
     approx 8 threads  fit  1.130 s   validation AUC 0.6724
     hist   1 thread   fit  0.736 s   validation AUC 0.6726
     hist   8 threads  fit  0.345 s   validation AUC 0.6726
   LightGBM max_bin, 300 trees of 15 leaves, rate 0.05, 1 thread
     max_bin     7  fit  0.703 s   validation AUC 0.6621
     max_bin    15  fit  0.649 s   validation AUC 0.6710
     max_bin    63  fit  0.610 s   validation AUC 0.6706
     max_bin   255  fit  0.629 s   validation AUC 0.6708
     max_bin  1023  fit  0.698 s   validation AUC 0.6756
     max_bin 16383  fit  1.502 s   validation AUC 0.6739

4. LightGBM's GOSS and EFB (300 trees of 15 leaves, rate 0.05, 1 thread)
   all rows (gbdt)                      fit  0.623 s   validation AUC 0.6708
   GOSS, top 20% + 10% of the rest      fit  1.242 s   validation AUC 0.6681
   random 30% of the rows (bagging)     fit  1.089 s   validation AUC 0.6589
   EFB on 126 columns (3 inputs + 123 one-hot columns, 2.4% of their cells non-zero)
   enable_bundle=True   fit  0.936 s   validation AUC 0.7060
   enable_bundle=False  fit  0.974 s   validation AUC 0.7060

5. The seller as a category (fit orders before March 2018, validation March-May)
   1,965 sellers in the fit orders; 10.5% of validation orders have a seller never seen in the fit orders
   LightGBM, 3 inputs                                         fit AUC 0.7174   validation AUC 0.6678
   LightGBM + naive share late of the seller (same rows)      fit AUC 0.8011   validation AUC 0.6498
   CatBoost + seller_id as a category (Plain boosting)        fit AUC 0.7510   validation AUC 0.6754
   CatBoost + seller_id as a category (Ordered boosting)      fit AUC 0.7401   validation AUC 0.6724
   LightGBM + seller_id as categorical_feature                fit AUC 0.8418   validation AUC 0.6655
   LightGBM + seller's history before each purchase           fit AUC 0.7713   validation AUC 0.6570

6. Missing values: 2,000 made-up orders; distance 1-1,000 km, late if over 500 km;
   200 more orders with NO distance, all late. 50 trees of depth 2, rate 0.3
   XGBoost                            chance of late: no distance 0.999, 100 km 0.001, 900 km 0.999
   LightGBM                           chance of late: no distance 1.000, 100 km 0.000, 900 km 1.000
   CatBoost (nan_mode Min, default)   chance of late: no distance 0.998, 100 km 0.000, 900 km 1.000
   CatBoost (nan_mode Max)            chance of late: no distance 1.000, 100 km 0.000, 900 km 1.000
   XGBoost's first question: 0:[f0<500.522095] yes=1,no=2,missing=2  (missing = the branch it learned)
   LightGBM's first question: threshold 501.0, missing_type NaN, default_left False
```

## richer_inputs.py: richer inputs in a lab copy (backtest only)

```bash
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=8 uv run python labs/147-xgboost-lightgbm-and-catboost/richer_inputs.py
```

```
1. The orders and the extra inputs
   96,470 orders; extra inputs: n_items, n_sellers, price, freight, same_state, weekday, month, seller_late_rate, seller_orders, customer_state, seller_state, category
   distinct values: customer_state 27, seller_state 22, category 74
   orders whose seller had no delivered order before: 5.5%
   share late by quarter of seller_late_rate: 5.29%, 6.59%, 7.92%, 7.29%

2-3. The backtest of the richer models (slack learned inside each fold)
   model                              AUC of folds 1-4                     means over the four folds
   logistic regression (course)       0.6145  0.6031  0.5935  0.6604   mean 0.6179  Leo  151.5  ECE 0.0346  Brier 0.06906
   logistic + slack                   0.6175  0.6093  0.6339  0.7042   mean 0.6412  Leo  164.8  ECE 0.0343  Brier 0.06870
   logistic + extra numbers           0.6097  0.5541  0.6527  0.6671   mean 0.6209  Leo  149.8  ECE 0.0263  Brier 0.06863
   LightGBM 3 inputs (study's best)   0.5997  0.5713  0.6285  0.6894   mean 0.6222  Leo  156.0  ECE 0.0353  Brier 0.06914  trees 13/12/54/17
   LightGBM + slack                   0.6028  0.5640  0.6335  0.6936   mean 0.6235  Leo  164.3  ECE 0.0361  Brier 0.06908  trees 45/10/67/21
   LightGBM + extra numbers           0.5636  0.5597  0.6380  0.7020   mean 0.6158  Leo  155.4  ECE 0.0261  Brier 0.06816  trees 23/6/25/57
   LightGBM + numbers + categories    0.5923  0.5916  0.6781  0.7010   mean 0.6408  Leo  192.9  ECE 0.0286  Brier 0.06782  trees 23/7/25/46
   LightGBM + all + calendar          0.5840  0.5926  0.5998  0.7267   mean 0.6258  Leo  171.9  ECE 0.0312  Brier 0.06840  trees 23/19/4/86
   XGBoost + numbers + categories     0.5952  0.5925  0.6854  0.7018   mean 0.6437  Leo  157.3  ECE 0.0248  Brier 0.06775  trees 12/20/29/91
   CatBoost 3 inputs                  0.5908  0.5781  0.6291  0.6805   mean 0.6196  Leo  156.1  ECE 0.0342  Brier 0.06900  trees 10/23/190/63
   CatBoost + extra numbers           0.5761  0.5805  0.6419  0.7000   mean 0.6246  Leo  151.2  ECE 0.0265  Brier 0.06843  trees 5/37/70/110
   CatBoost + numbers + categories    0.5788  0.5807  0.6792  0.7050   mean 0.6359  Leo  162.0  ECE 0.0248  Brier 0.06782  trees 15/53/79/78
```

## exam.py: the exam, once, for every candidate

```bash
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=8 uv run python labs/147-xgboost-lightgbm-and-catboost/exam.py
```

```
1. The orders, with the extra inputs of richer_inputs.py
   training 77,867 orders before 2018-06-01, exam 18,603 orders (3.61% late), Leo's list 930 calls

2-3. Backtest (means of four folds) and the exam, once
   candidate                            backtest    Leo | exam AUC    Leo     ECE    Brier trees
   logistic regression (course)           0.6179  151.5 |   0.7343   76.0  0.0535  0.03729      
   ours (src/scratch), 74 trees           0.5974  147.2 |   0.5244   76.0  0.0537  0.03996      
   HistGradientBoosting, 74 trees         0.6202  162.4 |   0.5871   80.0  0.0531  0.03957      
   XGBoost shared recipe                  0.6148  155.3 |   0.5854   78.0  0.0515  0.03900   103
   LightGBM shared recipe                 0.6122  150.1 |   0.5778   81.0  0.0517  0.03917    97
   CatBoost shared recipe                 0.6196  156.1 |   0.5845   87.0  0.0526  0.03924   205
   LightGBM, best setting of the study    0.6222  156.0 |   0.5702   79.0  0.0518  0.03942    95
   LightGBM monotone (+, 0, -)            0.6194  164.5 |   0.6032   82.0  0.0587  0.04105   209
   LightGBM last 6 months only            0.6099  153.5 |   0.4885   74.1  0.0763  0.04394    46
   logistic + slack                       0.6412  164.8 |   0.6420   95.0  0.0579  0.03938      
   logistic + extra numbers               0.6209  149.8 |   0.6347   82.0  0.0797  0.04521      
   LightGBM + slack                       0.6235  164.3 |   0.5701   73.0  0.0519  0.03945    81
   LightGBM + numbers + categories        0.6408  192.9 |   0.5918   87.0  0.0703  0.04796   186
   XGBoost + numbers + categories         0.6437  157.3 |   0.5796   67.0  0.0698  0.04569   141
   CatBoost + numbers + categories        0.6359  162.0 |   0.5789   77.0  0.0700  0.04579   227

   backtest winner (highest mean AUC over the four folds): XGBoost + numbers + categories

4. Paired bootstrap against the course model on the exam (1,000 draws, seed 0)
   ours (src/scratch), 74 trees         AUC -0.2098 (-0.2342 to -0.1863)   Leo   +0.0 ( -10.0 to  +12.0)   fails the rule
   HistGradientBoosting, 74 trees       AUC -0.1472 (-0.1662 to -0.1288)   Leo   +4.0 (  -7.0 to  +16.0)   fails the rule
   XGBoost shared recipe                AUC -0.1489 (-0.1678 to -0.1305)   Leo   +2.0 (  -8.0 to  +13.0)   fails the rule
   LightGBM shared recipe               AUC -0.1565 (-0.1755 to -0.1376)   Leo   +5.0 (  -5.0 to  +17.0)   fails the rule
   CatBoost shared recipe               AUC -0.1498 (-0.1690 to -0.1322)   Leo  +11.0 (  +1.0 to  +22.0)   fails the rule
   LightGBM, best setting of the study  AUC -0.1641 (-0.1842 to -0.1450)   Leo   +3.0 (  -9.0 to  +14.0)   fails the rule
   LightGBM monotone (+, 0, -)          AUC -0.1311 (-0.1497 to -0.1140)   Leo   +6.0 (  -5.0 to  +19.0)   fails the rule
   LightGBM last 6 months only          AUC -0.2458 (-0.2715 to -0.2198)   Leo   -1.9 ( -14.4 to   +9.0)   fails the rule
   logistic + slack                     AUC -0.0923 (-0.1055 to -0.0801)   Leo  +19.0 (  +6.0 to  +32.0)   fails the rule
   logistic + extra numbers             AUC -0.0996 (-0.1135 to -0.0854)   Leo   +6.0 (  -7.0 to  +19.0)   fails the rule
   LightGBM + slack                     AUC -0.1642 (-0.1840 to -0.1453)   Leo   -3.0 ( -12.0 to   +9.0)   fails the rule
   LightGBM + numbers + categories      AUC -0.1425 (-0.1636 to -0.1206)   Leo  +11.0 (  -8.0 to  +29.0)   fails the rule
   XGBoost + numbers + categories       AUC -0.1547 (-0.1750 to -0.1339)   Leo   -9.0 ( -23.0 to   +8.0)   fails the rule
   CatBoost + numbers + categories      AUC -0.1554 (-0.1767 to -0.1336)   Leo   +1.0 ( -14.0 to  +18.0)   fails the rule

5. Why the summer is hard for trees: the promises
   5th percentile of promised_days in training: 13 days; exam orders below it: 21.3% (training: 5.0% by definition)
   median promised_days on the exam by month: month 6: 28, month 7: 20, month 8: 14
```

## threads_and_gpu.py: the thread trap and GPU against CPU

Run on GPU 6 of our server (the page tells you to pick a free one, never GPU 0). `nvidia-smi` showed the card empty again afterwards. The lines "1 warning generated." that LightGBM's OpenCL compiler prints are left out.

```bash
CUDA_VISIBLE_DEVICES=6 OPENBLAS_NUM_THREADS=1 uv run python labs/147-xgboost-lightgbm-and-catboost/threads_and_gpu.py
```

```
1. The thread trap: XGBoost with n_jobs=8, in a fresh process each time
   OMP_NUM_THREADS=1          fit 0.764 s (median of 3)
   OMP_NUM_THREADS not set    fit 0.404 s (median of 3)

   CUDA_VISIBLE_DEVICES=6

2. GPU against CPU: 300 trees, rate 0.05 (fit times; medians of 3 after a first run)
   XGBoost   cpu      57,317 rows: first run    7.07 s, then   0.364 s  validation AUC 0.6726
   XGBoost   gpu      57,317 rows: failed: This program was not compiled for SM 70  
   XGBoost   cpu   1,146,340 rows: first run    4.58 s, then   4.578 s
   XGBoost   gpu   1,146,340 rows: failed: This program was not compiled for SM 70  
   LightGBM  cpu      57,317 rows: first run    0.28 s, then   0.299 s  validation AUC 0.6708
   LightGBM  gpu      57,317 rows: first run    6.78 s, then   0.791 s  validation AUC 0.6710
   LightGBM  cpu   1,146,340 rows: first run    2.77 s, then   2.700 s
   LightGBM  gpu   1,146,340 rows: first run    3.70 s, then   3.687 s
   CatBoost  cpu      57,317 rows: first run    1.20 s, then   1.096 s  validation AUC 0.6805
   CatBoost  gpu      57,317 rows: first run    5.70 s, then   1.735 s  validation AUC 0.6825
   CatBoost  cpu   1,146,340 rows: first run   10.85 s, then  10.844 s
   CatBoost  gpu   1,146,340 rows: first run    1.95 s, then   2.864 s
```

A second run of the same command, after small edits to the comments and the error handling of the script (no change to what it measures), printed:

```
1. The thread trap: XGBoost with n_jobs=8, in a fresh process each time
   OMP_NUM_THREADS=1          fit 0.741 s (median of 3)
   OMP_NUM_THREADS not set    fit 0.384 s (median of 3)

   CUDA_VISIBLE_DEVICES=6

2. GPU against CPU: 300 trees, rate 0.05 (fit times; medians of 3 after a first run)
   XGBoost   cpu      57,317 rows: first run    7.10 s, then   0.368 s  validation AUC 0.6726
   XGBoost   gpu      57,317 rows: failed: This program was not compiled for SM 70  
   XGBoost   cpu   1,146,340 rows: first run    4.49 s, then   4.574 s
   XGBoost   gpu   1,146,340 rows: failed: This program was not compiled for SM 70  
   LightGBM  cpu      57,317 rows: first run    0.30 s, then   0.297 s  validation AUC 0.6708
   LightGBM  gpu      57,317 rows: first run    6.84 s, then   0.857 s  validation AUC 0.6710
   LightGBM  cpu   1,146,340 rows: first run    2.61 s, then   2.570 s
   LightGBM  gpu   1,146,340 rows: first run    3.59 s, then   3.671 s
   CatBoost  cpu      57,317 rows: first run    1.08 s, then   1.034 s  validation AUC 0.6805
   CatBoost  gpu      57,317 rows: first run    1.03 s, then   1.724 s  validation AUC 0.6825
   CatBoost  cpu   1,146,340 rows: first run   11.00 s, then  11.018 s
   CatBoost  gpu   1,146,340 rows: first run    2.05 s, then   2.830 s
```
