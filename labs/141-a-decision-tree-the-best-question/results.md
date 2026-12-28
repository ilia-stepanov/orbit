# Results: A decision tree, the best question

Three runs of `best_question.py` on this server on 2026-12-27 (NumPy 2.5.5, scikit-learn 1.10.0, Python 3.12, PostgreSQL 19 with the Olist shop), about a minute each, with `OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1` (one thread for NumPy and scikit-learn). Every random step has a fixed seed (141 for part 3, 4 for the samples of part 4), and the three runs printed the same numbers except the timings (checked with `diff`). The timings are medians of 3 runs inside the script (5 for the fast ones); the server is shared, so they moved by a few per cent between the runs (the slow way on 8,000 rows: 5,209, 5,165 and 5,243 ms). The third run is printed in full below. One more run with `--full-slow` timed the slow way once on all 77,469 distances: **549.9 s**, against 24.0 ms for the sorted walk, the same threshold.

```bash
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 uv run python labs/141-a-decision-tree-the-best-question/best_question.py              # about a minute
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 uv run python labs/141-a-decision-tree-the-best-question/best_question.py --full-slow  # about 10 minutes
uv run pytest tests/test_scratch_tree_split.py      # 70 tests
uv run pytest gym/141-a-decision-tree-the-best-question   # your task
```

## The numbers the next pages of the phase can reuse

- **Training orders** (bought before 1 June 2018): 77,867, 5,862 late (7.53%); Gini 0.139230, entropy 0.385334 bits; 398 without a distance (37 late), 16 without a weight; 73,212 distinct distances, 2,584 weights, 95 promises.
- **Best first question**, by Gini and by entropy: `distance_km <= 263.634` (scikit-learn: 263.634201, float32), 21,787 orders left (4.25% late) and 56,080 right (8.80%), missing distances go right; Gini gain 0.000837235 (0.60% of the root), entropy gain 0.00482248 (1.25%). The same column, threshold and decrease as `DecisionTreeClassifier(max_depth=1)`.
- **The other columns:** promised_days <= 34.5 (Gini gain 0.000221, late 7.89% / 4.47%), weight_kg <= 10.4625 (0.000062, late 7.40% / 9.87%).
- **On the exam** (looked at only): near 5.92% late, far 2.47%: the question turns around (August 2018: near 11.66%, far 3.05%). Learned before March 2018 (<= 259.873), it holds on March to May: 4.72% against 12.52%.
- **Gini against entropy** on samples (seed 141): 460 of 1,000 samples of 1,000 orders agree; 96 of 200 samples of 10,000 (another column only once).

## The full output (third run)

```
0. Eight made-up orders, sorted by distance (1 = late)
   all eight: 5 on time, 3 late  Gini 0.4688  entropy 0.9544
   threshold | left (on time, late) right | Gini L  Gini R  gain     | entropy gain
   <=    115  | (1, 0)   (4, 3)               | 0.0000  0.4898  0.04018  | 0.09236
   <=    190  | (2, 0)   (3, 3)               | 0.0000  0.5000  0.09375  | 0.20443
   <=    315  | (3, 0)   (2, 3)               | 0.0000  0.4800  0.16875  | 0.34759
   <=    460  | (3, 1)   (2, 2)               | 0.3750  0.5000  0.03125  | 0.04879
   <=    610  | (4, 1)   (1, 2)               | 0.3200  0.4444  0.10208  | 0.15887
   <=    900  | (4, 2)   (1, 1)               | 0.4444  0.5000  0.01042  | 0.01571
   <=   1500  | (4, 3)   (1, 0)               | 0.4898  0.0000  0.04018  | 0.09236
   best_split: distance <= 315 (gain 0.16875; 3 left | 5 right; missing go right)

   Gini and entropy disagree: eight orders sorted by one input, labels 0 0 0 0 1 0 0 1
   gini     chooses <= 7.5: left (6, 1), right (0, 1), gain 0.1607
   entropy  chooses <= 4.5: left (4, 0), right (2, 2), gain 0.3113
   at <= 4.5: Gini gain 0.1250, entropy gain 0.3113
   at <= 7.5: Gini gain 0.1607, entropy gain 0.2936

1. The shop: 77,867 training orders, 5,862 late (7.53%)
   impurity of all of them: Gini 0.139230, entropy 0.385334 bits
   gini: the best question of each column (ours | scikit-learn)
     distance_km <= 263.634 (gain 0.000837235; 21,787 left | 56,080 right; missing go right)
       late share: left 4.25%, right 8.80%
       scikit-learn: <= 263.634201, decrease 0.000837235, missing left False
     weight_kg <= 10.4625 (gain 6.18541e-05; 73,725 left | 4,142 right; missing go left)
       late share: left 7.40%, right 9.87%
       scikit-learn: <= 10.4625001, decrease 6.18541e-05, missing left True
     promised_days <= 34.5 (gain 0.000220683; 69,671 left | 8,196 right; missing go left)
       late share: left 7.89%, right 4.47%
       scikit-learn: <= 34.5, decrease 0.000220683, missing left True
   gini overall: distance_km <= 263.634 (gain 0.000837235; 21,787 left | 56,080 right; missing go right)
     ours threshold 263.6342046; scikit-learn 263.634201 (column distance_km); same: True
   entropy: the best question of each column (ours | scikit-learn)
     distance_km <= 263.634 (gain 0.00482248; 21,787 left | 56,080 right; missing go right)
       late share: left 4.25%, right 8.80%
       scikit-learn: <= 263.634201, decrease 0.00482248, missing left False
     weight_kg <= 10.4625 (gain 0.000295443; 73,725 left | 4,142 right; missing go left)
       late share: left 7.40%, right 9.87%
       scikit-learn: <= 10.4625001, decrease 0.000295443, missing left True
     promised_days <= 34.5 (gain 0.001304; 69,671 left | 8,196 right; missing go left)
       late share: left 7.89%, right 4.47%
       scikit-learn: <= 34.5, decrease 0.001304, missing left True
   entropy overall: distance_km <= 263.634 (gain 0.00482248; 21,787 left | 56,080 right; missing go right)
     ours threshold 263.6342046; scikit-learn 263.634201 (column distance_km); same: True
   how much cleaner (Gini):
     left  21,787 orders,   925 late = 4.25%
     right 56,080 orders, 4,937 late = 8.80%
     weighted Gini of the two sides 0.138392 against 0.139230: 0.60% lower
     entropy: 1.25% lower
   the same question on the 18,603 exam orders (672 late, 3.61%):
     left   6,147 orders, late 5.92%
     right 12,456 orders, late 2.47%
   late share by month of purchase, near (left) | far (right):
     2018-02: near  6.05% | far 16.89%
     2018-03: near  7.74% | far 23.62%
     2018-04: near  1.73% | far  5.78%
     2018-05: near  4.72% | far  7.46%
     2018-06: near  0.87% | far  1.30%
     2018-07: near  4.09% | far  3.07%
     2018-08: near 11.66% | far  3.05%
   learned before 1 March 2018: distance_km <= 259.873 (gain 0.000475261; 15,274 left | 42,043 right; missing go right)
     on March to May (20,550 orders): left late 4.72%, right late 12.52%

2. Missing distances: 398 training orders, 37 late (9.30%)
   chosen: distance_km <= 263.634 (gain 0.000837235; 21,787 left | 56,080 right; missing go right)
   missing go right at <= 263.634: gain 0.00083724
   missing go left  at <= 263.634: gain 0.00081187
   'is the distance known?' (known left, missing right): gain 0.00000321
   rows without a distance left out (77,469 orders): distance_km <= 263.634 (gain 0.000838559; 21,787 left | 55,682 right; missing go right)
   holes filled with the training median 443.97 km: distance_km <= 263.634 (gain 0.000837235; 21,787 left | 56,080 right; missing go right)

3. Gini against entropy: 1,000 random samples of 1,000 training orders (seed 141)
   (all 77,867 training orders: both choose distance_km <= 263.634 (gain 0.000837235; 21,787 left | 56,080 right; missing go right))
   same question in 460 samples; another column in 127, same column but another threshold in 413
   when they differ, entropy's question has 17.4% less Gini gain (median; largest 75.6%)

3. Gini against entropy: 200 random samples of 10,000 training orders (seed 141)
   (all 77,867 training orders: both choose distance_km <= 263.634 (gain 0.000837235; 21,787 left | 56,080 right; missing go right))
   same question in 96 samples; another column in 1, same column but another threshold in 103
   when they differ, entropy's question has 6.8% less Gini gain (median; largest 27.1%)

4. The cost of trying every threshold (one thread; medians of 3 runs, 5 for the fast ones)
   distance column, random samples (seed 4), rows with a distance only
   rows    | thresholds | slow way    | sorted + running counts | same answer
     1,000 |        996 |    224.3 ms |       0.55 ms            | True
     2,000 |      1,995 |    614.5 ms |       0.84 ms            | True
     4,000 |      3,984 |   1947.7 ms |       1.41 ms            | True
     8,000 |      7,942 |   5242.6 ms |       2.38 ms            | True
    77,469 |     73,211 | (--full-slow) |    24.27 ms
   promised days, all 77,867 rows, 94 thresholds: slow 344.9 ms, sorted 6.31 ms; answers 34.5 and 34.5
   all three columns, 77,867 rows: ours Gini 44.3 ms, entropy 48.9 ms; scikit-learn fit Gini 22.6 ms, entropy 28.1 ms (distance only 16.1 ms)
```
