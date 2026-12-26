# Results: Drill: metrics from a blank file

Command (from the project folder, with the database container running; about 15 seconds):

```bash
uv run python labs/104-drill-metrics-from-a-blank-file/blank_file.py
```

Run three times on 2026-12-26 on the course server (DGX-1, shared). Every number except the
timings was the same in all three runs. Each timing below is the median of the three runs'
medians (each run times every call 5 times, the slow loop 3 times).

| Timing | run 1 | run 2 | run 3 | median |
|---|---|---|---|---|
| exam, all 18,573 thresholds: one sort + running totals | 1.88 ms | 1.84 ms | 1.86 ms | **1.86 ms** |
| exam, all 18,573 thresholds: one pass per threshold | 1,789.40 ms | 1,655.86 ms | 1,773.56 ms | **1,773.6 ms** |
| exam, a grid of 100 thresholds, one pass each | 9.58 ms | 9.36 ms | 9.55 ms | **9.55 ms** |
| exam, ROC-AUC by ranks (model answer) | 1.55 ms | 1.75 ms | 1.54 ms | **1.55 ms** |
| exam, scikit-learn `roc_auc_score` | 7.36 ms | 7.46 ms | 7.30 ms | **7.36 ms** |
| made-up 100,000 rows: sweep / ROC-AUC | 9.9 / 10.1 ms | 10.0 / 10.0 ms | 9.8 / 10.0 ms | **9.9 / 10.0 ms** |
| made-up 200,000 rows: sweep / ROC-AUC | 22.1 / 22.4 ms | 21.8 / 21.7 ms | 21.9 / 22.1 ms | **21.9 / 22.1 ms** |
| made-up 400,000 rows: sweep / ROC-AUC | 52.1 / 48.4 ms | 46.6 / 50.7 ms | 47.2 / 52.4 ms | **47.2 / 50.7 ms** |
| made-up 800,000 rows: sweep / ROC-AUC | 116.1 / 120.2 ms | 113.1 / 117.3 ms | 117.0 / 120.6 ms | **116.1 / 120.2 ms** |
| precision, recall, F1 at 0.1: plain Python loop over lists | 1.22 ms | 1.21 ms | 1.24 ms | **1.22 ms** |
| the same: model answer, lists in | 1.44 ms | 1.38 ms | 1.39 ms | **1.39 ms** |
| the same: model answer, NumPy arrays in | 0.12 ms | 0.11 ms | 0.12 ms | **0.12 ms** |

## Output of run 1

```
1. The model answer against scikit-learn and SciPy, made-up data with ties
   200 made-up cases (seed 104), 20 to 400 rows, scores with 1 or 2 decimals
   prf     largest difference from the reference: 0.0e+00
   counts  largest difference from the reference: 2.8e-14
   cost    largest difference from the reference: 0.0e+00
   ranks   largest difference from the reference: 0.0e+00
   auc     largest difference from the reference: 1.1e-16

2. The model answer on the 18,603 exam orders of the late-delivery model
   18,603 orders, 672 late, 17,931 on time; 18,572 distinct probabilities
   threshold 0.1: TP 469, FP 5,810, FN 203, TN 12,121; precision 0.0747, recall 0.6979, F1 0.1349
   best F1 from the sweep: 0.1472 at p >= 0.1095 (4,640 called, TP 391); 18,573 rows in the sweep
   cheapest line, prices 20 / 5 / 80 / 0: p >= 0.1267, 2,475 called, R$ 51,185; calling nobody R$ 53,760; saving R$ 2,575
   ROC-AUC: ours 0.734282, scikit-learn 0.734282

3. The threshold rule: >= against >
   real probabilities: 18,572 distinct values
      t = 0.10:     0 orders exactly on the line; >= calls  6,279 (TP 469), > calls  6,279 (TP 469); precision 0.0747 against 0.0747
      t = 0.15:     0 orders exactly on the line; >= calls  1,295 (TP  95), > calls  1,295 (TP  95); precision 0.0734 against 0.0734
      t = 0.20:     0 orders exactly on the line; >= calls    552 (TP  49), > calls    552 (TP  49); precision 0.0888 against 0.0888
   rounded to 2 decimals: 43 distinct values
      t = 0.10: 1,858 orders exactly on the line; >= calls  7,238 (TP 508), > calls  5,380 (TP 423); precision 0.0702 against 0.0786
      t = 0.15:   274 orders exactly on the line; >= calls  1,442 (TP 102), > calls  1,168 (TP  86); precision 0.0707 against 0.0736
      t = 0.20:    86 orders exactly on the line; >= calls    597 (TP  53), > calls    511 (TP  46); precision 0.0888 against 0.0900

4. Ties in ROC-AUC: average ranks against ranks that break ties by row order
   real probabilities       distinct 18,572: average ranks 0.7343 (scikit-learn 0.7343); ties broken late-first 0.7343, late-last 0.7343
   rounded to 2 decimal(s)  distinct     43: average ranks 0.7326 (scikit-learn 0.7326); ties broken late-first 0.7006, late-last 0.7647
   rounded to 1 decimal(s)  distinct      7: average ranks 0.5981 (scikit-learn 0.5981); ties broken late-first 0.2753, late-last 0.9209

5. The list trap: labels given as a Python list
   [1, 0, 1] == 1 gives False; np.asarray([1, 0, 1]) == 1 gives [True, False, True]
   threshold 0.1: with np.asarray (0.0747, 0.6979, 0.1349); without it (0.0, 0.0, 0.0) (no error)
   threshold 0.2: with np.asarray (0.0888, 0.0729, 0.0801); without it (0.0, 0.0, 0.0) (no error)

6. How fast (medians of 5 runs; the server is shared)
   all 18,573 thresholds of the exam:
      one sort + running totals        1.88 ms
      one pass per threshold        1789.40 ms   (median of 3)
      a grid of 100, one pass each     9.58 ms   (and it sees only 100 of the thresholds)
   ROC-AUC on the exam:
      ranks (the model answer)         1.55 ms
      scikit-learn roc_auc_score       7.36 ms
   made-up data, 10% positive (seed 6): the sweep, and ROC-AUC by ranks
      n = 100,000: sweep     9.9 ms, ROC-AUC    10.1 ms
      n = 200,000: sweep    22.1 ms, ROC-AUC    22.4 ms
      n = 400,000: sweep    52.1 ms, ROC-AUC    48.4 ms
      n = 800,000: sweep   116.1 ms, ROC-AUC   120.2 ms
   precision, recall and F1 at 0.1, from Python lists or NumPy arrays:
      plain Python loop over lists     1.22 ms
      model answer, lists in           1.44 ms
      model answer, arrays in          0.12 ms

7. Very unequal classes: the same scores, another share of late orders (threshold 0.1)
   the exam as it is      late 0.0361  accuracy 0.6768 (nobody 0.9639)  specificity 0.6760  recall 0.6979  precision 0.0747  F1 0.1349  ROC-AUC 0.7343  AP 0.0840
   on-time orders x 10    late 0.0037  accuracy 0.6761 (nobody 0.9963)  specificity 0.6760  recall 0.6979  precision 0.0080  F1 0.0158  ROC-AUC 0.7343  AP 0.0118
   1 in 5 on-time kept    late 0.1560  accuracy 0.6831 (nobody 0.8440)  specificity 0.6803  recall 0.6979  precision 0.2876  F1 0.4073  ROC-AUC 0.7360  AP 0.3032

```
