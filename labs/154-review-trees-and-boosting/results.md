# Results: Review: trees and boosting

Every number of the page 'Review: trees and boosting' that is not quoted from an earlier page comes from the two scripts of this folder, run on the course server (DGX-1, 80 logical processors shared with other programs; Python 3.12.16, lightgbm 4.7.0, scikit-learn 1.10.0) on 2026-12-28. Neither script writes anything, and neither uses a graphics card or MLflow. Neither opens the exam again: the exam numbers of the ablation table are copied from the pages that opened it once.

## ablation_table.py: the phase's ablation table, read from the earlier results

```bash
uv run python labs/154-review-trees-and-boosting/ablation_table.py
```

It trains nothing and reads no database: each number is found, by a search for its line, in the `results.md` of the page named in the last column (`labs/142-*`, `144-*`, `146-*`, `147-*`, `149-*`, `152-*`), where the command that produced it is written. It took well under a second and printed the same table in every run:

```
| # | Change (one at a time) | Against | Mar-May AUC | Backtest AUC | Exam AUC | Exam minus logistic (95% range) | Leo's list on the exam (fair) | Measured in |
|---|---|---|---|---|---|---|---|---|
| 0 | Starting point: the course's logistic regression, three inputs |  | 0.6604 | 0.6179 | 0.7343 |  | 76.0 | 'The first model, end to end' |
| 1 | One decision tree instead of a line (depth 5) | 0 | 0.6874 | not run | 0.5701 | −0.1642 (no range) | 69.5 | 'Grow the tree, then stop it' |
| 2 | Many trees averaged: a random forest of 100 trees | 1 | 0.6926 | not run | 0.5071 | −0.2272 (−0.2513 to −0.2033) | 70.0 | 'A forest of random trees' |
| 3 | Trees in sequence instead of averaged: our gradient boosting, 74 trees | 2 | 0.6929 | 0.5974 | 0.5244 | −0.2098 (−0.2342 to −0.1863) | 76.0 | 'Gradient boosting for any loss' |
| 4 | A library: LightGBM, shared recipe (rate 0.05, 15 leaves, early stopping) | 3 | 0.6857 | 0.6122 | 0.5778 | −0.1565 (−0.1755 to −0.1376) | 81.0 | 'XGBoost, LightGBM and CatBoost' |
| 5 | A leaf needs at least 1,000 orders: the challenger | 4 | 0.6894 | 0.6222 | 0.5702 | −0.1641 (−0.1842 to −0.1450) | 79.0 | 'XGBoost, LightGBM and CatBoost' |
| 6 | Monotone constraints: up with distance, down with promised days | 4 | 0.6927 | 0.6194 | 0.6032 | −0.1311 (−0.1497 to −0.1140) | 82.0 | 'XGBoost, LightGBM and CatBoost' |
| 7 | A new input, the slack (promise minus the usual days for the distance) | 5 | 0.6936 | 0.6235 | 0.5701 | −0.1642 (−0.1840 to −0.1453) | 73.0 | 'XGBoost, LightGBM and CatBoost' |
| 8 | More inputs: items, price, freight, the seller's past, states, category | 7 | 0.7010 | 0.6408 | 0.5918 | −0.1425 (−0.1636 to −0.1206) | 87.0 | 'XGBoost, LightGBM and CatBoost' |
| 9 | The same rich inputs with XGBoost: the backtest winner | 8 | 0.7018 | 0.6437 | 0.5796 | −0.1547 (−0.1750 to −0.1339) | 67.0 | 'XGBoost, LightGBM and CatBoost' |
| 10 | The same slack added to the logistic regression instead | 0 | 0.7042 | 0.6412 | 0.6420 | −0.0923 (−0.1055 to −0.0801) | 95.0 | 'XGBoost, LightGBM and CatBoost' |
| 11 | Settings searched by Bayesian optimization (240 fold-fits) | 5 | 0.6944 | 0.6284 | 0.5866 | −0.1477 (−0.1666 to −0.1295) | 80.0 | 'Tuning without fooling yourself' |
| 12 | Five models stacked (0, 10, 5, a forest, 9), weights at least 0 | 0, 5, 9, 10 | 0.7233 | 0.6550 | 0.6151 | −0.1192 (−0.1357 to −0.1024) | 86.0 | 'Stacking and blending' |

highest Mar-May AUC: row 12 (0.7233); highest exam AUC: row 0 (0.7343)
decision ('A stronger model takes over', ADR 0005): the logistic regression (row 0)
stays @champion; the LightGBM of row 5 is registered as @challenger and answers in
the shadow; every other row stays in its lab.
```

Where each row comes from, in the files named above: row 0 from `147`'s `race.py` (folds) and `exam.py`; row 1 from `142`'s parts 5 and 6 (that page computed no paired range on the exam; the difference is 0.5701 − 0.7343); row 2 from `144`'s parts 5 and 6; row 3 from `146`'s part 4 (spring) and `147`'s `race.py` and `exam.py` (the same settings); rows 4 to 10 from `147`'s `race.py`, `settings_study.py`, `richer_inputs.py` and `exam.py`; row 11 from `149`'s `exam.py`; row 12 from `152`'s `combine.py` and `exam.py`. "Mar-May AUC" is fold 4 of the backtest for rows 0 and 3 to 12, and the validation months of the early pages for rows 1 and 2: in both cases trained on the 57,317 orders bought before 1 March 2018 and scored on the 20,550 of March to May 2018.

## small_and_large.py: a learning curve on the spring fold

```bash
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=8 uv run python labs/154-review-trees-and-boosting/small_and_large.py
```

It reads the shop's database once (only reads) and trains 3 models on 21 training sets (5 random samples of each of 4 sizes, plus all orders once), each scored on the same 20,550 spring orders. LightGBM gets 8 threads. Three runs took 6.4 s each for the whole command. The run quoted on the page:

```
1. The fold of the spring
   training orders before 2018-03-01: 57,317
   test orders March-May 2018: 20,550 (10.11% late)

2. AUC on March-May 2018 by number of training orders
   (median of 5 random samples, lowest to highest in brackets; 'all' is one run)
          1,000 orders
      logistic regression (course)   0.6507  (0.6369 to 0.6591)
      LightGBM, leaves >= 20         0.5857  (0.5601 to 0.6466)  beats the logistic regression in 1 of 5
      LightGBM, leaves >= 1,000      0.5000  (0.5000 to 0.5000)  beats the logistic regression in 0 of 5
          3,000 orders
      logistic regression (course)   0.6543  (0.6403 to 0.6623)
      LightGBM, leaves >= 20         0.6049  (0.5756 to 0.6502)  beats the logistic regression in 0 of 5
      LightGBM, leaves >= 1,000      0.5911  (0.4930 to 0.6204)  beats the logistic regression in 0 of 5
         10,000 orders
      logistic regression (course)   0.6581  (0.6524 to 0.6640)
      LightGBM, leaves >= 20         0.6541  (0.6464 to 0.6680)  beats the logistic regression in 2 of 5
      LightGBM, leaves >= 1,000      0.6780  (0.6693 to 0.6884)  beats the logistic regression in 5 of 5
         30,000 orders
      logistic regression (course)   0.6605  (0.6575 to 0.6635)
      LightGBM, leaves >= 20         0.6721  (0.6606 to 0.6827)  beats the logistic regression in 5 of 5
      LightGBM, leaves >= 1,000      0.6835  (0.6749 to 0.6922)  beats the logistic regression in 5 of 5
     all 57,317 orders
      logistic regression (course)   0.6604
      LightGBM, leaves >= 20         0.6857  beats the logistic regression in 1 of 1
      LightGBM, leaves >= 1,000      0.6894  beats the logistic regression in 1 of 1
```

**Repeatability.** The script ran six times (after the rows were sorted by purchase time and order id before sampling, so that a seed draws the same orders whatever order the database returns them in). Every number repeated to four digits except one cell: 3,000 orders with leaves of at least 1,000 orders, whose median moved between 0.5899, 0.5911 and 0.5975 and whose lowest sample between 0.4930 and 0.5833. With 3,000 orders and leaves of 1,000, a tree has at most two or three leaves, and a last-digit change in a distance read from the database ('Which model is the real one? A registry': reading the database is not repeatable to the last digit) can move a threshold or the number of trees early stopping keeps. That cell lost to the logistic regression in every run; no conclusion depends on it.

**Checks.** The row "all 57,317 orders" repeats fold 4 of `147`'s backtest exactly: 0.6604 (logistic regression), 0.6857 (shared recipe), 0.6894 (leaves of at least 1,000). With 1,000 orders, the recipe with leaves of at least 1,000 can never split (each side of a question would need 1,000 orders), so each of its trees is one leaf, every order gets the same chance, and the AUC is 0.5000 in every sample.
