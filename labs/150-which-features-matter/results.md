# Results: Which features matter

Every number on the page 'Which features matter' comes from the four scripts of this folder, run on our server (DGX-1, 80 logical processors shared with other programs; lightgbm 4.7.0, xgboost 3.5.0, shap 0.54.1, scikit-learn 1.10.0). Below is what each printed, with the command that reproduces it. The scripts import the richer inputs and the training function of `labs/147-xgboost-lightgbm-and-catboost/` (`richer_inputs.py`, `common.py`) instead of copying them.

The scripts only read the shop's database; nothing is written. Reading the database is not repeatable to the last digit ('Which model is the real one? A registry'), so a fourth decimal can move between runs; timings move from run to run on a shared server (a first run of `cost.py` gave 1,850.7 ms for the page's model's SHAP on one thread, the run below 1,697.3 ms).

`drift.py` scores the exam months (June to August 2018) only to explain the known result of 'XGBoost, LightGBM and CatBoost', where the exam was opened once for the decision; nothing on this page is chosen by it.

## three_views.py: the four views, three orders, dependence, ranks, the seller's history

Takes about half a minute.

```bash
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=8 uv run python labs/150-which-features-matter/three_views.py
```

```
1. The orders and the page's model
   training orders (before March 2018): 57,317; validation (March-May 2018): 20,550, 10.11% late
   LightGBM, 15 columns (14 inputs + noise), 43 trees chosen by early stopping, 8 threads
   AUC on the training orders 0.7455, on validation 0.6992
   XGBoost, the same columns, 56 trees: validation AUC 0.6986

2. View 1: the libraries' own importance (counted while growing the trees)
   column            lgb_split  lgb_gain  lgb_gain_%  xgb_weight  xgb_gain  xgb_total_gain  xgb_cover
   distance_km              29    1012.3         3.6          87     48.27          4199.1      980.3
   weight_kg                19     393.2         1.4          57     11.85           675.5      450.1
   promised_days            18     805.7         2.9          47     23.46          1102.8      513.9
   slack                    83    3498.0        12.5         121     34.39          4160.7      994.1
   n_items                   7     143.6         0.5           3     19.17            57.5      909.3
   n_sellers                 0       0.0         0.0          13     22.37           290.9     3122.6
   price                    27     494.2         1.8          47     11.96           562.2      462.9
   freight                  19     373.4         1.3          45     22.59          1016.7      985.0
   same_state                0       0.0         0.0           4     21.54            86.2     2477.8
   seller_late_rate         99    3960.4        14.2         115     39.53          4545.5     1236.6
   seller_orders            35     968.6         3.5          74     19.52          1444.4      460.7
   customer_state           83   11952.3        42.7          99     76.93          7615.8     1894.4
   seller_state             29    1036.9         3.7          30     23.59           707.8      984.4
   category                152    3289.5        11.8          45     12.22           550.0      245.8
   noise                     2      30.8         0.1          26      5.03           130.7       23.7

3. View 2: permutation importance, the fall of the AUC when one column is shuffled (10 shuffles)
   column            valid_mean  valid_spread  train_mean  train_spread
   distance_km          +0.0084       +0.0011     +0.0038       +0.0006
   weight_kg            +0.0000       +0.0005     +0.0048       +0.0005
   promised_days        +0.0073       +0.0010     +0.0049       +0.0004
   slack                +0.0579       +0.0020     +0.0324       +0.0015
   n_items              +0.0015       +0.0003     +0.0011       +0.0001
   n_sellers            +0.0000       +0.0000     +0.0000       +0.0000
   price                -0.0000       +0.0003     +0.0024       +0.0001
   freight              +0.0070       +0.0013     +0.0043       +0.0003
   same_state           +0.0000       +0.0000     +0.0000       +0.0000
   seller_late_rate     -0.0043       +0.0016     +0.0353       +0.0008
   seller_orders        +0.0012       +0.0011     +0.0044       +0.0002
   customer_state       +0.1232       +0.0037     +0.1417       +0.0044
   seller_state         +0.0046       +0.0007     +0.0066       +0.0003
   category             +0.0052       +0.0020     +0.0287       +0.0014
   noise                +0.0002       +0.0001     +0.0002       +0.0001
   the 10 shuffles of seller_late_rate on validation: -0.0042, -0.0039, -0.0062, -0.0036, -0.0075, -0.0061, -0.0027, -0.0037, -0.0020, -0.0035
   the 10 shuffles of noise on validation: +0.0001, +0.0002, +0.0002, +0.0002, +0.0002, +0.0001, +0.0002, +0.0001, +0.0002, +0.0002

4. View 3: SHAP values (TreeExplainer, tree_path_dependent) on validation
   start value -2.8009 (= 5.73%); largest gap between start + sum of SHAP values and the raw score, over 20,550 orders: 3.6e-15
   column            mean_abs_shap  mean_shap
   distance_km              0.0342    -0.0127
   weight_kg                0.0242    -0.0006
   promised_days            0.0416    +0.0047
   slack                    0.1940    +0.0527
   n_items                  0.0093    +0.0006
   n_sellers                0.0000    +0.0000
   price                    0.0253    +0.0016
   freight                  0.0307    +0.0009
   same_state               0.0000    +0.0000
   seller_late_rate         0.2907    +0.2697
   seller_orders            0.0440    +0.0204
   customer_state           0.3943    -0.0327
   seller_state             0.0378    +0.0044
   category                 0.0764    +0.0026
   noise                    0.0019    -0.0000

   Three single orders, explained
   the riskiest validation order: chance of late 35.8% (raw score -0.585), late = 1
      start value (average raw score)  -2.801  = 5.7%
      customer_state    = RJ               SHAP +0.909
      slack             = 9.226            SHAP +0.354
      seller_late_rate  = 0.048            SHAP +0.348
      seller_orders     = 768.000          SHAP +0.178
      category          = bed_bath_table   SHAP +0.163
      promised_days     = 21.000           SHAP +0.076
      the other 9 columns together           SHAP +0.187
      sum: -2.801 + +2.216 = -0.585
   an order at the median chance: chance of late 6.9% (raw score -2.596), late = 0
      start value (average raw score)  -2.801  = 5.7%
      customer_state    = SP               SHAP -0.275
      slack             = 1.017            SHAP +0.263
      weight_kg         = 14.800           SHAP +0.152
      seller_late_rate  = 0.039            SHAP +0.119
      n_items           = 4                SHAP -0.068
      category          = housewares       SHAP -0.046
      the other 9 columns together           SHAP +0.060
      sum: -2.801 + +0.205 = -2.596
   the safest validation order: chance of late 2.5% (raw score -3.648), late = 0
      start value (average raw score)  -2.801  = 5.7%
      customer_state    = SP               SHAP -0.295
      slack             = 25.751           SHAP -0.218
      promised_days     = 37.000           SHAP -0.099
      seller_late_rate  = 0.031            SHAP -0.089
      seller_state      = MG               SHAP -0.082
      category          = computers_accessories SHAP -0.049
      the other 9 columns together           SHAP -0.015
      sum: -2.801 + -0.847 = -3.648

   Dependence view: the SHAP of slack against its value (8 equal groups)
   slack from .. to        orders  shap_mean  shap_low  shap_high  late_share
        -9.1 to       5.7   2,668     +0.265    +0.124     +0.462      12.59%
         5.7 to       7.6   2,512     +0.253    +0.122     +0.455      13.93%
         7.6 to       9.0   2,545     +0.250    +0.116     +0.448      14.34%
         9.0 to      10.9   2,567     +0.162    -0.008     +0.436      13.52%
        10.9 to      12.8   2,606     +0.036    -0.056     +0.205      10.09%
        12.8 to      15.5   2,548     -0.045    -0.263     +0.172       6.55%
        15.5 to      20.4   2,544     -0.139    -0.489     +0.025       5.31%
        20.4 to     142.7   2,560     -0.366    -0.572     -0.159       4.45%

   Dependence view: the SHAP of distance_km against its value
   distance_km from .. to  orders  shap_mean  shap_low  shap_high  late_share
        -0.0 to      48.7   2,556     -0.088    -0.251     -0.037       2.90%
        48.7 to     154.1   2,556     -0.064    -0.242     -0.026       5.16%
       154.1 to     321.2   2,556     -0.034    -0.236     +0.017       8.02%
       321.2 to     412.8   2,556     +0.004    -0.041     +0.021       9.82%
       412.8 to     533.1   2,556     +0.006    -0.026     +0.023      11.35%
       533.1 to     758.6   2,556     +0.012    -0.027     +0.038      12.28%
       758.6 to    1148.3   2,556     +0.015    -0.020     +0.039      10.41%
      1148.3 to    3543.9   2,556     +0.046    -0.012     +0.238      20.85%

5. View 4, for contrast: logistic regression weights (inputs scaled to one spread)
   logistic regression on the 12 numbers: validation AUC 0.6671
   column            weight_per_spread  odds_ratio
   distance_km                  +0.187       1.206
   weight_kg                    +0.110       1.116
   promised_days                -0.133       0.876
   slack                        -0.355       0.702
   n_items                      -0.060       0.942
   n_sellers                    -0.193       0.824
   price                        +0.039       1.039
   freight                      +0.009       1.009
   same_state                   -0.377       0.686
   seller_late_rate             +0.257       1.294
   seller_orders                +0.127       1.135
   noise                        +0.010       1.010

6. The rank of every column in every view (1 = relied on most)
   column (0 = not in the model)  lgb_split  lgb_gain  xgb_gain_avg  perm_valid  perm_train  mean_abs_shap  logistic_abs
   distance_km                            6         6             2           3          10              8             5
   weight_kg                              9        10            14          11           7             11             8
   promised_days                         11         8             6           4           6              6             6
   slack                                  3         3             4           2           3              3             2
   n_items                               12        12            11           8          12             12             9
   n_sellers                             14        14             8          12          14             14             4
   price                                  8         9            13          14          11             10            10
   freight                                9        11             7           5           9              9            12
   same_state                            14        14             9          12          14             14             1
   seller_late_rate                       2         2             3          15           2              2             3
   seller_orders                          5         7            10           9           8              5             7
   customer_state                         3         1             1           1           1              1             0
   seller_state                           6         5             5           7           5              7             0
   category                               1         4            12           6           4              4             0
   noise                                 13        13            15          10          13             13            11

7. A closer look at seller_late_rate
   training: AUC of seller_late_rate alone as a score 0.5810, its median 0.0278
   validation: AUC of seller_late_rate alone as a score 0.4783, its median 0.0600
   month    orders  mean_rate    late
   2017-07   3,872     0.0285   2.79%
   2017-08   4,193     0.0260   2.91%
   2017-09   4,150     0.0265   4.39%
   2017-10   4,478     0.0300   4.18%
   2017-11   7,288     0.0298  12.40%
   2017-12   5,513     0.0325   7.46%
   2018-01   7,069     0.0492   5.70%
   2018-02   6,555     0.0480  14.13%
   2018-03   7,003     0.0546  18.96%
   2018-04   6,798     0.0731   4.50%
   2018-05   6,749     0.0790   6.56%
```

## twins_and_noise.py: noise, twins, natural twins, drop-column with bootstrap ranges

Takes about four and a half minutes.

```bash
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=8 uv run python labs/150-which-features-matter/twins_and_noise.py
```

```
1. The noise column
   page's model, 43 trees: AUC training 0.7455, validation 0.6992
      noise: 2 questions, 0.11% of the total gain (rank 13 of 15)
      noise: permutation on training +0.0002, on validation +0.0002 (spread 0.0001)
      noise: mean |SHAP| on training 0.0018, on validation 0.0019 (rank 13 of 15)
   oversized, 500 trees: AUC training 0.9944, validation 0.7082
      noise: 3839 questions, 9.89% of the total gain (rank 4 of 15)
      noise: permutation on training +0.0273, on validation +0.0014 (spread 0.0012)
      noise: mean |SHAP| on training 0.0954, on validation 0.0913 (rank 12 of 15)

2. Twins made on purpose: slack and slack_twin
   slack_twin = slack + a random wobble of 5% of its spread; Spearman 0.9973
   without the twin: 43 trees, validation AUC 0.6992
   with the twin:    46 trees, validation AUC 0.7023
   model: column (perm of 'both' = shuffled together)  gain_%  perm_alone  mean_abs_shap
   without twin: slack                                   12.5     +0.0579         0.1940
   without twin: both, summed or together                12.5     +0.0581         0.1940
   with twin: slack                                       7.0     +0.0285         0.1189
   with twin: slack_twin                                  6.4     +0.0239         0.1093
   with twin: both, summed or together                   13.4     +0.0648         0.2282
   train again without a column (validation AUC):
      all columns and the twin          46 trees  AUC 0.7023
      without slack (the twin stays)    53 trees  AUC 0.7017
      without the twin (slack stays)    43 trees  AUC 0.6992
      without both                      40 trees  AUC 0.6877

3. Natural twins: shuffled alone, and shuffled together (validation, 10 shuffles)
   Spearman price / freight: +0.44
   Spearman distance_km / same_state: -0.77
   Spearman slack / promised_days: +0.86
   Spearman distance_km / freight: +0.59
   group                                                                          alone_each  sum_alone  together  together_spread
   price + freight                                                           -0.0000 +0.0070    +0.0070   +0.0077           0.0008
   distance_km + same_state                                                  +0.0084 +0.0000    +0.0084   +0.0077           0.0008
   slack + promised_days                                                     +0.0579 +0.0073    +0.0652   +0.0731           0.0050
   distance_km + freight                                                     +0.0084 +0.0070    +0.0153   +0.0163           0.0012
   customer_state + seller_state + same_state + distance_km  +0.1232 +0.0046 +0.0000 +0.0084    +0.1361   +0.1376           0.0046

4. Drop-column importance: train again without each column (validation AUC)
   the page's model with every column: validation AUC 0.6992
   column            trees  AUC_without  drop_column            range_95  perm_valid
   distance_km          43       0.7018      -0.0026  -0.0044 to -0.0007     +0.0084
   weight_kg            49       0.6984      +0.0008  -0.0010 to +0.0027     +0.0000
   promised_days        46       0.6996      -0.0004  -0.0021 to +0.0011     +0.0073
   slack                40       0.6877      +0.0115  +0.0083 to +0.0148     +0.0579
   n_items              47       0.6995      -0.0003  -0.0018 to +0.0014     +0.0015
   n_sellers            43       0.6992      +0.0000  +0.0000 to +0.0000     +0.0000
   price                48       0.7033      -0.0041  -0.0058 to -0.0023     -0.0000
   freight              47       0.6963      +0.0029  +0.0013 to +0.0049     +0.0070
   same_state           43       0.6991      +0.0002  -0.0013 to +0.0018     +0.0000
   seller_late_rate     46       0.7059      -0.0066  -0.0134 to -0.0001     -0.0043
   seller_orders        55       0.7043      -0.0051  -0.0079 to -0.0026     +0.0012
   customer_state       39       0.7074      -0.0081  -0.0187 to +0.0015     +0.1232
   seller_state         80       0.7051      -0.0059  -0.0089 to -0.0026     +0.0046
   category             50       0.7075      -0.0082  -0.0123 to -0.0044     +0.0052
   noise                46       0.7010      -0.0018  -0.0028 to -0.0006     +0.0002
   (validation late share 10.11%)
```

## drift.py: validation against the exam (to explain, not to choose)

Takes about half a minute.

```bash
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=8 uv run python labs/150-which-features-matter/drift.py
```

```
1. The page's model, trained on the orders before March 2018
   43 trees; validation 20,550 orders (10.11% late), exam 18,603 orders (3.61% late)

2. AUC of the same model on both periods (the exam only to explain, see the top)
   validation 0.6992, exam 0.5653

3. Permutation importance (AUC fall, 10 shuffles) on validation and on the exam
   column              valid  valid_spread     exam  exam_spread  rank_valid  rank_exam
   distance_km       +0.0084       +0.0011  -0.0114      +0.0009           3         14
   weight_kg         +0.0000       +0.0005  +0.0008      +0.0008          11          5
   promised_days     +0.0073       +0.0010  +0.0160      +0.0009           4          2
   slack             +0.0579       +0.0020  +0.0802      +0.0054           2          1
   n_items           +0.0015       +0.0003  +0.0013      +0.0004           8          4
   n_sellers         +0.0000       +0.0000  +0.0000      +0.0000          12          6
   price             -0.0000       +0.0003  -0.0017      +0.0005          14         11
   freight           +0.0070       +0.0013  -0.0140      +0.0014           5         15
   same_state        +0.0000       +0.0000  +0.0000      +0.0000          12          6
   seller_late_rate  -0.0043       +0.0016  -0.0006      +0.0036          15          9
   seller_orders     +0.0012       +0.0011  -0.0029      +0.0014           9         12
   customer_state    +0.1232       +0.0037  -0.0114      +0.0058           1         13
   seller_state      +0.0046       +0.0007  -0.0017      +0.0011           7         10
   category          +0.0052       +0.0020  +0.0019      +0.0020           6          3
   noise             +0.0002       +0.0001  -0.0003      +0.0002          10          8

4. Mean SHAP size (no labels used) on validation and on the exam
   column            valid_mean_abs  exam_mean_abs  valid_mean  exam_mean
   distance_km               0.0342         0.0358     -0.0127    -0.0156
   weight_kg                 0.0242         0.0229     -0.0006    -0.0037
   promised_days             0.0416         0.0440     +0.0047    +0.0024
   slack                     0.1940         0.2224     +0.0527    +0.0797
   n_items                   0.0093         0.0091     +0.0006    +0.0012
   n_sellers                 0.0000         0.0000     +0.0000    +0.0000
   price                     0.0253         0.0254     +0.0016    +0.0005
   freight                   0.0307         0.0309     +0.0009    +0.0046
   same_state                0.0000         0.0000     +0.0000    +0.0000
   seller_late_rate          0.2907         0.2949     +0.2697    +0.2797
   seller_orders             0.0440         0.0436     +0.0204    +0.0193
   customer_state            0.3943         0.3876     -0.0327    -0.0459
   seller_state              0.0378         0.0394     +0.0044    -0.0001
   category                  0.0764         0.0757     +0.0026    -0.0009
   noise                     0.0019         0.0018     -0.0000    -0.0000

5. Real share of late orders and the model's push, band by band
   distance_km band  valid_orders  valid_late_%  valid_push  exam_orders  exam_late_%  exam_push
   0 to 100                 4,122          3.52      -0.080        4,120         6.99     -0.083
   100 to 300               2,987          7.40      -0.049        2,605         3.38     -0.051
   300 to 600               6,657         10.50      +0.006        5,776         1.90     +0.006
   600 to 1000              3,651         11.42      +0.014        3,191         2.23     +0.014
   1000 to inf              3,031         19.23      +0.042        2,833         3.81     +0.038

   promised_days band  valid_orders  valid_late_%  valid_push  exam_orders  exam_late_%  exam_push
   0 to 10                      341          5.57      +0.020        2,301        13.52     +0.022
   10 to 15                   2,521          4.48      +0.020        3,094         3.75     +0.026
   15 to 20                   4,109         11.29      +0.025        3,240         2.41     +0.030
   20 to 25                   5,139         15.02      +0.033        3,287         2.83     +0.035
   25 to 30                   4,344          9.76      +0.030        2,752         1.53     +0.030
   30 to inf                  4,096          6.96      -0.089        3,929         0.81     -0.096
```

## cost.py: what each view costs, medians of 3 runs

Takes about a minute and a half.

```bash
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=8 uv run python labs/150-which-features-matter/cost.py
```

```
1. The models
   page's model 43 trees of 15 leaves; oversized 500 trees of 63 leaves; XGBoost 56 trees of depth 4; 20,550 validation orders

2. The cost of each way of asking (medians of 3 runs)
   page's model (43 trees); SHAP timed on 20,550 orders, scaled to all 20,550
   gain and split counts (read from the trees)                         0.0 ms  (    0.0 x one prediction)
   predict, 1 thread(s)                                               45.0 ms  (    1.0 x one prediction)
   predict, 8 thread(s)                                               10.8 ms  (    0.2 x one prediction)
   SHAP, LightGBM's pred_contrib, 1 thread(s)                       1697.3 ms  (   37.8 x one prediction)
   SHAP, LightGBM's pred_contrib, 8 thread(s)                        256.4 ms  (    5.7 x one prediction)
   SHAP, shap.TreeExplainer(model)(X), model's 8 threads             491.0 ms  (   10.9 x one prediction)
   oversized model (500 trees of 63 leaves); SHAP timed on 1,000 orders, scaled to all 20,550
   gain and split counts (read from the trees)                         0.1 ms  (    0.0 x one prediction)
   predict, 1 thread(s)                                             1025.7 ms  (    1.0 x one prediction)
   predict, 8 thread(s)                                              152.5 ms  (    0.1 x one prediction)
   SHAP, LightGBM's pred_contrib, 1 thread(s)                       159.99 s   (  152.8 x one prediction)
   SHAP, LightGBM's pred_contrib, 8 thread(s)                        23.49 s   (   22.4 x one prediction)
   SHAP, shap.TreeExplainer(model)(X), model's 8 threads             38.15 s   (   36.4 x one prediction)
   XGBoost (56 trees)
   predict, 1 thread(s)                                               27.9 ms  (    1.0 x one prediction)
   SHAP, XGBoost's pred_contribs, 1 thread(s)                        650.9 ms  (   23.8 x one prediction)
   predict, 8 thread(s)                                               13.0 ms  (    0.5 x one prediction)
   SHAP, XGBoost's pred_contribs, 8 thread(s)                        255.3 ms  (    9.3 x one prediction)
   page's model, other ways (base: one prediction of all 20,550 orders, 1 thread)
   SHAP interventional (numbers-only model), 1,000 orders x 100 background    916.2 ms  (   20.3 x one prediction)
      for all 20,550 orders that is about 19 s
   SHAP tree_path_dependent (numbers-only model), the same 1,000 orders     21.8 ms  (    0.5 x one prediction)
   permutation importance, 15 columns x 10 shuffles, 8 threads      3818.7 ms  (   84.7 x one prediction)
   drop-column: ONE retraining with early stopping, 8 threads        379.2 ms  (    8.4 x one prediction)
   drop-column: all 15 columns (15 retrainings, estimated)          5687.8 ms  (  126.2 x one prediction)
```
