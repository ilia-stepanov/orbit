# Results: Grow the tree, then stop it

The full output of the lab, run on our server (DGX-1, one thread for NumPy and scikit-learn) on 2026-12-27 with:

```bash
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 uv run python labs/142-grow-the-tree-then-stop-it/grow_and_stop.py
```

It took about five minutes. We ran it twice in full (and a third time up to part 3): every number was the same except the timings. Library versions: scikit-learn 1.10.0, NumPy 2.5.5.

```
0. Eight made-up orders, sorted by distance (1 = late): the full tree
   5 leaves, depth 4, every training order right: True
   distance <= 315?  [8 rows, 37.50%]
   ├── yes: leaf  [3 rows, 0.00%]
   └── no:  distance <= 1500? (missing: yes)  [5 rows, 60.00%]
       ├── yes: distance <= 610?  [4 rows, 75.00%]
       │   ├── yes: distance <= 460?  [2 rows, 50.00%]
       │   │   ├── yes: leaf  [1 rows, 100.00%]
       │   │   └── no:  leaf  [1 rows, 0.00%]
       │   └── no:  leaf  [2 rows, 100.00%]
       └── no:  leaf  [1 rows, 0.00%]
   pruning path: alpha | sum of R(leaf) | leaves
     0.00000 | 0.00000 | 5
     0.09375 | 0.18750 | 3
     0.11250 | 0.30000 | 2
     0.16875 | 0.46875 | 1
   scikit-learn's ccp_alphas: [0.0, 0.09375, 0.1125, 0.16875]

1. No brakes: 57,317 fit orders (6.60% late), 20,550 validation orders (10.11% late)
   grown in 5.2 s: 13,811 nodes, 6,906 leaves, depth 52
   rows per leaf: median 2, 46.2% of the leaves hold 1 order; 99.7% of the leaves are pure
   training orders predicted right: 99.97% (always 'on time' would get 93.40%)
   no brakes                    leaves  6,906  depth 52  AUC fit 1.0000  validation 0.5204  Leo's list 185 (fair 149.2)
   scikit-learn, same settings: 6,953 leaves, depth 52, validation AUC 0.5217
   on float32-rounded inputs: max_depth=5 gives the same probabilities on all validation orders: True; no brakes: 6,907 leaves against 6,953 (ties)

   max_depth (the deepest a leaf may be):
   max_depth=1                  leaves      2  depth  1  AUC fit 0.5553  validation 0.5917  Leo's list 339 (fair 128.7)
   max_depth=2                  leaves      4  depth  2  AUC fit 0.5784  validation 0.6189  Leo's list 272 (fair 183.2)
   max_depth=3                  leaves      8  depth  3  AUC fit 0.6072  validation 0.6482  Leo's list 265 (fair 210.1)
   max_depth=4                  leaves     16  depth  4  AUC fit 0.6198  validation 0.6691  Leo's list 251 (fair 250.4)
   max_depth=5                  leaves     30  depth  5  AUC fit 0.6300  validation 0.6874  Leo's list 306 (fair 277.9)
   max_depth=6                  leaves     53  depth  6  AUC fit 0.6404  validation 0.6590  Leo's list 258 (fair 254.8)
   max_depth=7                  leaves     94  depth  7  AUC fit 0.6537  validation 0.6590  Leo's list 243 (fair 243.0)
   max_depth=8                  leaves    159  depth  8  AUC fit 0.6657  validation 0.6469  Leo's list 272 (fair 260.4)
   max_depth=10                 leaves    403  depth 10  AUC fit 0.6995  validation 0.6194  Leo's list 236 (fair 232.2)
   max_depth=12                 leaves    789  depth 12  AUC fit 0.7446  validation 0.6042  Leo's list 217 (fair 213.1)
   max_depth=15                 leaves  1,683  depth 15  AUC fit 0.8283  validation 0.5524  Leo's list 178 (fair 176.4)
   max_depth=20                 leaves  3,561  depth 20  AUC fit 0.9368  validation 0.5275  Leo's list 157 (fair 154.0)
   max_depth=30                 leaves  6,184  depth 30  AUC fit 0.9975  validation 0.5184  Leo's list 182 (fair 153.4)
   max_depth=None               leaves  6,906  depth 52  AUC fit 1.0000  validation 0.5204  Leo's list 185 (fair 149.2)

   the overfitting curve: t = AUC on the fit orders, v = on validation, * = both
    1.00 |                                                              t    t
    0.95 |                                                         t
    0.90 |
    0.85 |                                                    t
    0.80 |
    0.75 |                                               t
    0.70 |                      v                   t
    0.65 |            v    v    t    *    *    *
    0.60 |  v    *    t    t                        v    v
    0.55 |  t                                                 v    v
    0.50 |                                                              v    v
    0.45 |
    0.40 |
         +----------------------------------------------------------------------
            1    2    3    4    5    6    7    8    10   12   15   20   30  full
                                   max_depth
   best on validation: max_depth=5, AUC 0.6874

2. The other brakes, one at a time
   min_samples_leaf (the fewest orders a leaf may keep):
   min_samples_leaf=1           leaves  6,906  depth 52  AUC fit 1.0000  validation 0.5204  Leo's list 185 (fair 149.2)
   min_samples_leaf=5           leaves  3,736  depth 48  AUC fit 0.9512  validation 0.5367  Leo's list 175 (fair 165.2)
   min_samples_leaf=20          leaves  1,683  depth 31  AUC fit 0.8608  validation 0.5685  Leo's list 182 (fair 180.3)
   min_samples_leaf=50          leaves    808  depth 24  AUC fit 0.7809  validation 0.6010  Leo's list 218 (fair 219.6)
   min_samples_leaf=100         leaves    435  depth 22  AUC fit 0.7335  validation 0.6166  Leo's list 257 (fair 253.3)
   min_samples_leaf=200         leaves    215  depth 19  AUC fit 0.6954  validation 0.6384  Leo's list 283 (fair 282.4)
   min_samples_leaf=400         leaves    109  depth 15  AUC fit 0.6708  validation 0.6569  Leo's list 282 (fair 280.7)
   min_samples_leaf=800         leaves     57  depth 14  AUC fit 0.6509  validation 0.6666  Leo's list 305 (fair 282.2)
   min_samples_leaf=1600        leaves     27  depth  9  AUC fit 0.6352  validation 0.6768  Leo's list 284 (fair 253.9)
   min_samples_leaf=3200        leaves     12  depth  7  AUC fit 0.6114  validation 0.6806  Leo's list 294 (fair 219.6)
   min_samples_split (the fewest orders a node needs to ask a question):
   min_samples_split=2          leaves  6,906  depth 52  AUC fit 1.0000  validation 0.5204  Leo's list 185 (fair 149.2)
   min_samples_split=20         leaves  3,390  depth 47  AUC fit 0.9579  validation 0.5422  Leo's list 151 (fair 150.4)
   min_samples_split=100        leaves  1,354  depth 42  AUC fit 0.8467  validation 0.5807  Leo's list 209 (fair 206.7)
   min_samples_split=500        leaves    333  depth 32  AUC fit 0.7246  validation 0.6347  Leo's list 192 (fair 192.6)
   min_samples_split=2000       leaves     86  depth 22  AUC fit 0.6670  validation 0.6603  Leo's list 249 (fair 235.9)
   min_samples_split=8000       leaves     19  depth 13  AUC fit 0.6208  validation 0.6755  Leo's list 238 (fair 166.0)
   min_impurity_decrease (the least weighted gain a question must bring):
   min_impurity_decrease=0      leaves  6,906  depth 52  AUC fit 1.0000  validation 0.5204  Leo's list 185 (fair 149.2)
   min_impurity_decrease=1e-06  leaves  6,665  depth 52  AUC fit 0.9983  validation 0.4918  Leo's list 181 (fair 150.4)
   min_impurity_decrease=3e-06  leaves  4,966  depth 52  AUC fit 0.9530  validation 0.4715  Leo's list 169 (fair 157.8)
   min_impurity_decrease=1e-05  leaves  1,011  depth 36  AUC fit 0.7292  validation 0.5785  Leo's list 196 (fair 196.0)
   min_impurity_decrease=3e-05  leaves     43  depth 10  AUC fit 0.6356  validation 0.6624  Leo's list 248 (fair 234.7)
   min_impurity_decrease=0.0001 leaves      5  depth  3  AUC fit 0.6022  validation 0.6532  Leo's list 284 (fair 253.9)

3. Pruning the full tree (cost-complexity, the weakest link)
   the path: 1,715 cuts from 6,906 leaves down to 1, computed in 0.41 s
     cut 1: alpha 4.15e-07, leaves 6,905
     cut 2: alpha 1.16e-06, leaves 6,904
     cut 3: alpha 1.33e-06, leaves 6,903
   alpha        leaves  AUC fit  validation  Leo's list (fair)
            0   6,906  1.0000   0.5204      185 (149.2)
     1.32e-05   5,506  0.9922   0.5036      164 (148.7)
     1.53e-05   4,379  0.9711   0.5018      158 (147.8)
     1.65e-05   3,491  0.9442   0.5255      153 (153.0)
     1.73e-05   2,789  0.8998   0.5435      163 (162.0)
     1.89e-05   2,222  0.8604   0.5477      172 (172.0)
        2e-05   1,777  0.8243   0.5568      193 (192.5)
     2.14e-05   1,409  0.7954   0.5755      211 (209.9)
     2.25e-05   1,131  0.7719   0.5890      217 (214.8)
     2.33e-05     892  0.7532   0.6024      228 (228.5)
     2.48e-05     717  0.7365   0.6061      242 (240.8)
     2.53e-05     579  0.7193   0.6219      237 (237.0)
     2.61e-05     455  0.7000   0.6393      235 (234.6)
     2.78e-05     361  0.6901   0.6408      250 (250.0)
      2.9e-05     293  0.6781   0.6421      227 (226.1)
        3e-05     230  0.6735   0.6432      222 (221.9)
     3.14e-05     185  0.6662   0.6446      233 (230.6)
      3.2e-05     135  0.6544   0.6455      242 (241.7)
     3.31e-05     121  0.6525   0.6546      223 (218.5)
     3.33e-05      93  0.6432   0.6582      217 (215.2)
     3.47e-05      69  0.6389   0.6542      204 (202.5)
     3.84e-05      57  0.6381   0.6537      210 (196.3)
     3.88e-05      48  0.6323   0.6550      217 (196.7)
     4.04e-05      40  0.6277   0.6487      219 (197.0)
     4.58e-05      31  0.6218   0.6422      219 (197.0)
      4.6e-05      28  0.6196   0.6375      220 (197.7)
     5.17e-05      20  0.6187   0.6444      244 (231.6)
     5.53e-05      17  0.6185   0.6441      248 (234.4)
     6.03e-05      10  0.6078   0.6458      246 (242.1)
     6.37e-05       8  0.6055   0.6519      305 (276.2)
     7.79e-05       6  0.6025   0.6538      305 (276.2)
     9.74e-05       5  0.6022   0.6532      284 (253.9)
     0.000183       4  0.5836   0.6209      284 (253.9)
     0.000427       2  0.5553   0.5917      339 (128.7)
     0.000475       1  0.5000   0.5000      275 (103.9)
   best on validation: alpha 3.329e-05, 93 leaves, depth 17, AUC 0.6582, Leo's list 217
   the pruned tree, top three levels:
     distance_km <= 259.873?  [57,317 rows, 6.60%]
     ├── yes: promised_days <= 8.5?  [15,274 rows, 4.05%]
     │   ├── yes: leaf  [61 rows, 21.31%]
     │   └── no:  weight_kg <= 1.194? (missing: yes)  [15,213 rows, 3.98%]  ... 14 nodes below
     └── no:  distance_km <= 1403.39? (missing: yes)  [42,043 rows, 7.53%]
         ├── yes: promised_days <= 29.5? (missing: yes)  [35,729 rows, 6.97%]  ... 78 nodes below
         └── no:  promised_days <= 32.5?  [6,314 rows, 10.74%]  ... 86 nodes below
   scikit-learn's path on its own full tree: 1,749 cuts

4. A regression tree: the days from purchase to arrival
   57,005 fit orders (mean 13.63 days), 20,448 validation orders (mean 13.10 days); orders with a missing input left out for the line
   always the fit average (13.63): validation RMSE 9.766, MAE 7.257
   straight line (3 inputs):   fit RMSE 9.179, validation RMSE 8.479, MAE 5.812
   max_depth   leaves  fit RMSE  validation RMSE  MAE   mean prediction
           1        2     9.607            9.281  6.607   12.87
           2        4     9.276            8.627  5.959   12.91
           3        8     9.198            8.492  5.839   12.96
           4       16     9.143            8.432  5.760   12.88
           5       32     9.093            8.453  5.719   12.75
           6       64     9.044            8.454  5.694   12.73
           7      126     8.949            8.690  5.737   12.77
           8      239     8.826            8.772  5.752   12.73
          10      759     8.501            9.233  5.888   12.74
          12    2,090     7.783            9.762  6.066   12.75
          15    6,675     6.911           10.634  6.466   12.80
          20   21,574     5.019           11.498  7.080   12.84
          30   48,911     1.952           12.357  7.773   12.96
        full   56,895     0.222           12.499  7.902   12.97
   min_samples_leaf  leaves  fit RMSE  validation RMSE  MAE
                  1  56,895     0.222           12.499  7.902
                  5   9,135     7.382            9.734  6.628
                 20   2,189     8.552            8.817  5.993
                 50     868     8.835            8.590  5.810
                100     443     8.951            8.495  5.741
                200     217     9.021            8.439  5.700
                400     105     9.066            8.431  5.697
                800      54     9.100            8.422  5.708
              1,600      27     9.126            8.432  5.725
              3,200      15     9.155            8.454  5.785
   the tree of depth 2:
     promised_days <= 23.5?  [57,005 rows, mean 13.63 days]
     ├── yes: distance_km <= 171.904?  [24,042 rows, mean 9.975 days]
     │   ├── yes: leaf  [10,643 rows, mean 7.077 days]
     │   └── no:  leaf  [13,399 rows, mean 12.28 days]
     └── no:  distance_km <= 1149.26? (missing: yes)  [32,963 rows, mean 16.29 days]
         ├── yes: leaf  [25,408 rows, mean 14.96 days]
         └── no:  leaf  [7,555 rows, mean 20.77 days]
   max_depth=6 against scikit-learn: 64 and 64 leaves; largest difference on the fit orders 5.7e-14 days, on validation 63.2 days for 3 orders (a tie in a small leaf: another column, the same fit rows)
   full regression tree: ours 28.47 s, scikit-learn 0.197 s (medians of 3)

5. On the same validation months: the course's logistic regression and the trees
   logistic regression (course model): AUC 0.6604, Leo's list 265 of 1,028
   best tree, max_depth=5                AUC 0.6874, Leo's list 306 (fair 277.9), 30 leaves
   best tree, min_samples_leaf=3200      AUC 0.6806, Leo's list 294 (fair 219.6), 12 leaves
   best tree, ccp_alpha=3.33e-05         AUC 0.6582, Leo's list 217 (fair 215.2), 93 leaves
   chosen for the exam (highest validation AUC): max_depth=5
   tree - logistic on validation: AUC +0.0270, 95% paired bootstrap range +0.0178 to +0.0365 (1,000 draws, seed 0)

6. The exam, once: retrained on every order before 1 June 2018
   77,867 training orders, 18,603 exam orders (3.61% late), Leo's list = 930
   tree (max_depth=5): 32 leaves, exam AUC 0.5701, Leo's list 75 (fair 69.5)
   logistic regression (course model): exam AUC 0.734282, Leo's list 76
   the tree's first question: distance_km <= 263.634
     training: yes side 4.25% late, no side 8.80%
     exam:     yes side 5.92% late, no side 2.47%

7. Speed, one thread, medians of 3 runs (fit orders: 57,317 rows, 3 columns)
   fit, no brakes               ours    5252.5 ms   scikit-learn   207.5 ms    25.3 times
   fit, max_depth=6             ours     242.6 ms   scikit-learn    77.1 ms     3.1 times
   fit, min_samples_leaf=400    ours     375.9 ms   scikit-learn   102.2 ms     3.7 times
   predict 20,550 orders        ours       9.9 ms   scikit-learn     3.9 ms
   pruning path (+ fit for sk)  ours     396.7 ms   scikit-learn   272.0 ms
```

The gym task's own run (`uv run python gym/142-grow-the-tree-then-stop-it/task.py`, with the solution, about 30 seconds):

```
eight orders  5 leaves, depth 4, 300 km -> 0.00; pruning alphas [0.0, 0.09375, 0.1125, 0.16875]
              (page: 5 leaves, depth 4, 0.00; [0.0, 0.09375, 0.1125, 0.16875])
the shop      57,317 fit orders, 20,550 validation orders (March to May)
  Brakes(max_depth=3, min_samples_split=2, min_samples_leaf=1)           leaves     8  AUC fit 0.6072  validation 0.6482
  Brakes(max_depth=6, min_samples_split=2, min_samples_leaf=1)           leaves    53  AUC fit 0.6404  validation 0.6590
  Brakes(max_depth=None, min_samples_split=2, min_samples_leaf=400)      leaves   109  AUC fit 0.6708  validation 0.6569
  Brakes(max_depth=None, min_samples_split=2, min_samples_leaf=1)        leaves 6,906  AUC fit 1.0000  validation 0.5204
```
