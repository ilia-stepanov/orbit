# Results: Gradient boosting for any loss

The full output of [`boost_any_loss.py`](boost_any_loss.py) and of [`newton_blowup.py`](newton_blowup.py), run on our server (DGX-1, 80 processors shared with other programs, no graphics card) on 2026-12-27 with scikit-learn 1.10.0 and Python 3.12:

```bash
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 uv run python labs/146-gradient-boosting-for-any-loss/boost_any_loss.py
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 uv run python labs/146-gradient-boosting-for-any-loss/newton_blowup.py
```

The first took 17 minutes (up to 16 processes at once), the second 2 minutes (one thread). Every model has a seed, so the numbers repeat; only the timings change from run to run (they are medians of 3). Checks of repeatability: the forest's numbers in parts 4, 5b and 7 are the same as in [`../144-a-forest-of-random-trees/results.md`](../144-a-forest-of-random-trees/results.md) (validation AUC 0.6926, 0.5939 for 200 full trees, exam 0.5071), and the gym task with the solution printed the same validation log loss and AUC as parts 1, 2 and 4 (0.3142 and 0.6870 with all rows, 0.3140 and 0.6929 with `subsample=0.2`). The iteration page is [146 · Gradient boosting for any loss](../../iterations/phase-13-trees-and-boosting/146-gradient-boosting-for-any-loss.md).

How to read it:

- **Part 1:** "best trees" is the number of trees with the lowest validation log loss; "best AUC (trees)" is the highest validation AUC of the same run and where it was reached. The choice is the lowest validation log loss over every row.
- **Part 2:** the choice is the lowest mean of the three seeds' best validation log losses.
- **Part 3:** "stopped after" is the number of trees the model kept (scikit-learn's rule keeps every tree up to the stop).
- **Part 4:** "Leo fair" counts tied orders in proportion; ECE on 10 bins with the same number of orders.
- **Part 5c:** bias² and variance are averaged over the 441 test points; the noise (0.25) is not in the table.
- **Part 6:** on the orders with all three inputs known (scikit-learn's `GradientBoostingClassifier` refuses missing values), inputs rounded to float32 for the comparison with it.
- **Part 7:** the one look at the exam; nothing is chosen from it.

## boost_any_loss.py

```
0. Six made-up orders: distance (km) -> late (1) or on time (0); learning rate 1
   distance           100     200     300     400     500     600
   late                 0       0       1       0       1       1
   start: share late 0.50, log-odds ln(0.5 / 0.5) = 0.0000
   p = sigmoid(F)  0.5000  0.5000  0.5000  0.5000  0.5000  0.5000
   y - p          -0.5000 -0.5000  0.5000 -0.5000  0.5000  0.5000
   log loss before the stump: 0.6931 (ln 2)
   stump: distance <= 250? yes (near): 2 orders, mean of y - p -0.5000 -> p 0.3775; Newton step -2.0000 -> p 0.1192; true share 0.0000, best step -infinity (all on time)
   stump: distance <= 250? no (far): 4 orders, mean of y - p +0.2500 -> p 0.5622; Newton step +1.0000 -> p 0.7311; true share 0.7500, best step +1.0986
   new p           0.1192  0.1192  0.7311  0.7311  0.7311  0.7311
   log loss after the stump (Newton leaves): 0.4178
   log loss after the stump with the leaf means instead: 0.5837
   scikit-learn, same settings: probabilities 0.1192 0.1192 0.7311 0.7311 0.7311 0.7311; its train_score_ (deviance, twice the log loss) 0.8356
   a second stump (learning rate 1): p 0.0406 0.0406 0.4598 0.4598 0.9143 0.9143, log loss 0.2758

1. The late label with the log loss: depth x min_samples_leaf, learning rate 0.1
   fit orders 57,317 (6.60% late), validation 20,550 (10.11% late); missing inputs kept (our trees send them to a side)
   always the fit share of late orders: validation log loss 0.3361
   depth  leaf   best trees  val log loss  AUC there  best AUC (trees)   log loss at 500  train log loss at 500  ms per tree
       1     1          494        0.3165     0.6843   0.6876 (208)            0.3165                 0.2350         41.2
       1   200          490        0.3160     0.6817   0.6845 (233)            0.3160                 0.2351         34.5
       1  1000          500        0.3153     0.6923   0.6945 (233)            0.3153                 0.2353         34.4
       2     1          134        0.3160     0.6835   0.6848 ( 58)            0.3181                 0.2273         61.5
       2   200          247        0.3153     0.6780   0.6844 ( 45)            0.3162                 0.2302         71.9
       2  1000          154        0.3144     0.6894   0.6902 (100)            0.3149                 0.2320         61.1
       3     1           64        0.3163     0.6812   0.6848 (  9)            0.3215                 0.2151        101.6
       3   200          129        0.3157     0.6749   0.6804 ( 28)            0.3176                 0.2260         86.1
       3  1000          165        0.3142     0.6860   0.6929 ( 12)            0.3155                 0.2297         98.0
       4     1           62        0.3164     0.6824   0.6877 ( 13)            0.3262                 0.1998        129.9
       4   200           50        0.3159     0.6786   0.6821 ( 14)            0.3186                 0.2221        119.1
       4  1000           67        0.3145     0.6882   0.6959 (  7)            0.3155                 0.2282        125.1
       6     1           28        0.3179     0.6807   0.6834 ( 19)            0.3386                 0.1525        180.7
       6   200           54        0.3158     0.6731   0.6780 ( 11)            0.3209                 0.2152        171.0
       6  1000           74        0.3142     0.6870   0.6917 (  5)            0.3165                 0.2253        166.6
   chosen (lowest validation log loss): {'max_depth': 6, 'min_samples_leaf': 1000, 'n_estimators': 74}
   the chosen run by stage:  trees  val log loss  val AUC  train log loss
                               1  0.3323        0.6605   0.2417
                               2  0.3293        0.6802   0.2405
                               5  0.3235        0.6917   0.2380
                              10  0.3192        0.6905   0.2358
                              20  0.3160        0.6883   0.2337
                              50  0.3143        0.6876   0.2316
                             100  0.3144        0.6845   0.2303
                             200  0.3146        0.6813   0.2289
                             500  0.3165        0.6697   0.2253

2. Row sampling: each tree learns from a random share of the fit orders
   subsample  seed  best trees  val log loss  AUC there  ms per tree
         1.0     0          74        0.3142     0.6870        154.6
         1.0     1          74        0.3142     0.6870        155.0
         1.0     2          74        0.3142     0.6870        152.6
         0.8     0         119        0.3146     0.6812        126.8
         0.8     1          69        0.3140     0.6872        128.1
         0.8     2          49        0.3147     0.6830        128.6
         0.5     0         122        0.3142     0.6828         87.3
         0.5     1          44        0.3143     0.6884         88.2
         0.5     2          50        0.3146     0.6841         87.1
         0.2     0         107        0.3133     0.6890         37.7
         0.2     1          77        0.3137     0.6926         38.1
         0.2     2          72        0.3136     0.6917         38.5
   subsample 1.0: mean best validation log loss 0.3142, mean AUC there 0.6870, spread of the best AUC over seeds 0.0000
   subsample 0.8: mean best validation log loss 0.3145, mean AUC there 0.6838, spread of the best AUC over seeds 0.0059
   subsample 0.5: mean best validation log loss 0.3144, mean AUC there 0.6851, spread of the best AUC over seeds 0.0056
   subsample 0.2: mean best validation log loss 0.3136, mean AUC there 0.6911, spread of the best AUC over seeds 0.0036
   lowest mean validation log loss: subsample 0.2

3. Early stopping on the validation months (the staged validation log loss)
   the full curve, 1,000 trees: lowest validation log loss 0.31419 at 74 trees
   n_iter_no_change   tol    stopped after  val log loss there  gap to the lowest
                  5 0.0001               39             0.31457           +0.00038
                  5      0               55             0.31432           +0.00012
                 10 0.0001               44             0.31452           +0.00033
                 10      0               65             0.31432           +0.00013
                 20 0.0001               68             0.31423           +0.00004
                 20      0               79             0.31434           +0.00015
                 50 0.0001               95             0.31442           +0.00023
                 50      0               96             0.31444           +0.00025

4. On the validation months: boosting, the forest, the course's model
   boosting {'max_depth': 6, 'min_samples_leaf': 1000, 'n_estimators': 74, 'subsample': 0.2, 'random_state': 0}
   forest {'max_features': 3, 'min_samples_leaf': 3200}, 100 trees, seed 0
   boosting                   AUC 0.6929  Leo fair  283.0  ECE 0.0322  Brier 0.08849  log loss 0.3140
   forest                     AUC 0.6926  Leo fair  268.5  ECE 0.0368  Brier 0.08944  log loss 0.3181
   logistic regression        AUC 0.6604  Leo fair  265.0  ECE 0.0352  Brier 0.08943  log loss 0.3199
   boosting - forest: AUC +0.0003, 95% paired bootstrap range -0.0052 to +0.0059
   boosting - logistic regression: AUC +0.0326, 95% paired bootstrap range +0.0238 to +0.0420
   forest - logistic regression: AUC +0.0322, 95% paired bootstrap range +0.0230 to +0.0415
   share late on validation 0.1011; mean predicted: boosting 0.0699, forest 0.0672, logistic 0.0706
   time, medians of 3 runs, 57,317 fit orders, 20,550 to predict:
     boosting fit (74 trees, one after another, 1 process)     2.06 s
     forest fit (100 trees,  1 process(es))                           14.57 s
     forest fit (100 trees, 16 process(es))                            1.48 s
     boosting predict                                                208.7 ms
     forest predict                                                  261.3 ms

5. How each one fails
   a) boosting as trees are added (validation log loss / AUC, train log loss)
     chosen settings, rate 0.1: lowest validation log loss 0.3142 at 74 trees
       trees       1       2       5      10      20      50     100     200     500    1000
       val LL 0.3323  0.3293  0.3235  0.3192  0.3160  0.3143  0.3144  0.3146  0.3165  0.3184
       val AUC0.6605  0.6802  0.6917  0.6905  0.6883  0.6876  0.6845  0.6813  0.6697  0.6615
       fit LL 0.2417  0.2405  0.2380  0.2358  0.2337  0.2316  0.2303  0.2289  0.2253  0.2210
     depth 6, leaf 1, rate 0.5: lowest validation log loss 0.3235 at 1 trees
       trees       1       2       5      10      20      50     100     200     500    1000
       val LL 0.3235  0.3243  0.3263  0.3350  0.3426  0.3898  0.4628  0.5619  536.9393  537.0248
       val AUC0.6590  0.6606  0.6651  0.6643  0.6591  0.6401  0.6240  0.6115  0.6122  0.6033
       fit LL 0.2354  0.2324  0.2288  0.2244  0.2154  0.1914  0.1532  0.0993  0.0197  0.0062
   b) the forest as trees are added (seed 0)
     full trees, max_features=1
       trees    val AUC   val Brier  val log loss  fit log loss
           1    0.5196    0.15383       5.3066        1.5281
           2    0.5279    0.12655       3.4302        0.3720
           5    0.5466    0.10844       2.4703        0.0664
          10    0.5650    0.10305       1.9749        0.0534
          20    0.5746    0.10119       1.5684        0.0518
          50    0.5869    0.09902       1.1041        0.0509
         100    0.5894    0.09844       0.8702        0.0506
         200    0.5939    0.09808       0.6921        0.0505
     {'max_features': 3, 'min_samples_leaf': 3200}
       trees    val AUC   val Brier  val log loss  fit log loss
           1    0.6860    0.08950       0.3182        0.2387
           2    0.6803    0.08973       0.3198        0.2382
           5    0.6907    0.08967       0.3193        0.2380
          10    0.6937    0.08965       0.3189        0.2378
          20    0.6934    0.08957       0.3186        0.2374
          50    0.6918    0.08950       0.3183        0.2372
         100    0.6926    0.08944       0.3181        0.2370
         200    0.6920    0.08944       0.3181        0.2369
   c) bias and variance on made-up data where the truth is known
     32 training sets of 400 rows, y = truth + noise (sd 0.5, so the noise part of the squared error is 0.25); 441 test points
     model                     bias^2   variance   bias^2 + variance
     one full tree             0.0092   0.2615     0.2707
     forest, 100 full trees    0.0031   0.0623     0.0654
     forest, 100 stumps        0.4577   0.0210     0.4787
     boosting stumps, 10       0.4664   0.0069     0.4733
     boosting stumps, 100      0.1942   0.0170     0.2112
     boosting stumps, 1000     0.1486   0.0338     0.1824
     boosting depth 4, 100     0.0034   0.0529     0.0564
     boosting depth 4, 2000    0.0042   0.1235     0.1277

6. Against scikit-learn (orders with all three inputs known: its GradientBoosting refuses NaN)
   57,005 fit orders, 20,448 validation orders; settings {'max_depth': 6, 'min_samples_leaf': 1000, 'n_estimators': 74}, rate 0.1
   GradientBoostingClassifier, float32-rounded inputs: largest difference of the chance of late 3.6e-16; orders that differ by more than 1e-9: 0 of 20,448; fit orders: 3.9e-16
   validation AUC ours 0.6855, GradientBoostingClassifier 0.6855; training deviance at the end ours x2 0.461487, its train_score_ 0.461487
     scikit-learn random_state=1: largest difference 3.6e-16, orders that differ 0
     scikit-learn random_state=2: largest difference 3.6e-16, orders that differ 0
   HistGradientBoostingClassifier(max_iter=74, max_depth=6, max_leaf_nodes=None, min_samples_leaf=1000, early_stopping=False): validation AUC 0.6836, largest difference from ours 0.074
   the same on ALL fit orders (it accepts NaN): validation AUC 0.6847
   time, medians of 3 runs, one thread:
     fit      ours     9.07 s   GradientBoosting    4.36 s   HistGradientBoosting   0.20 s
     predict  ours   165.7 ms  GradientBoosting   27.6 ms  HistGradientBoosting  50.6 ms

7. The exam, once: retrained on every order before 1 June 2018
   77,867 training orders, 18,603 exam orders (3.61% late)
   boosting                       AUC 0.5244  Leo fair   76.0  ECE 0.0537  Brier 0.03996  log loss 0.1826
   forest                         AUC 0.5071  Leo fair   70.0  ECE 0.0513  Brier 0.03884  log loss 0.1792
   logistic regression (course)   AUC 0.7343  Leo fair   76.0  ECE 0.0535  Brier 0.03729  log loss 0.1689
   boosting - logistic on the exam: AUC -0.2098, 95% paired range -0.2342 to -0.1863
   mean predicted chance of late: boosting 0.0874, forest 0.0827, logistic 0.0896

```

## newton_blowup.py

```
57,005 fit orders, 20,448 validation orders; settings {'n_estimators': 500, 'max_depth': 6, 'min_samples_leaf': 1, 'learning_rate': 0.5}
scikit-learn: trees, validation log loss, largest |raw score| on validation
     1  0.3234  4.9
    10  0.3299  14.2
    50  0.3776  14.5
   100  0.4368  112.8
   200  0.5321  22,951.5
   300  0.5986  67,487,393.7
   400  0.6590  67,487,394.7
   500  0.6868  67,487,395.0
  first tree with a leaf value above 100: tree 51; largest leaf 5.47e+20
ours: trees, validation log loss
  1: 0.3232, 10: 0.3361, 50: 0.3931, 100: 0.4591, 200: 0.5543, 300: 0.6379, 400: 0.6907, 500: 0.7178
  first tree with a leaf value above 100: tree 34; largest leaf -3e+15, holding 1 training order(s)
  (the two models do not grow the same trees here: with leaves of one order, many questions tie, and scikit-learn visits the columns in a random order; both explode)
  first stage where the validation raw scores differ by more than 1e-9: 1
```
