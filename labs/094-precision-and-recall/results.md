# Results: Precision and recall

Two runs of `four_boxes.py` on this server on 2026-12-26 (NumPy 2.5.5, scikit-learn 1.10.0, Python 3.12, PostgreSQL 19 with the Olist shop). Nothing in it is random or timed: both runs printed exactly the same lines (checked with `diff`), and each took about 8 seconds. The run is printed in full below.

```bash
uv run python labs/094-precision-and-recall/four_boxes.py     # about 10 seconds
uv run pytest tests/test_scratch_metrics_classification.py     # 41 tests
uv run pytest gym/094-precision-and-recall                     # your task: 24 tests
```

## The setup the next pages of the phase reuse

- **Model:** the first late-delivery model of 'The first model, end to end', exactly as `src/orbit/models/delivery/train.py` builds it: `build_pipeline()` (median fill, `StandardScaler`, scikit-learn `LogisticRegression()` with its default `alpha=1.0`), fitted on the 77,867 training orders (bought before 1 June 2018) with the three inputs distance_km, weight_kg, promised_days; `late_probability()` on the 18,603 exam orders (672 late, 3.61%; 17,931 on time).
- **Called late:** probability strictly above the threshold (`at_threshold`), or the 930 riskiest orders (`top_k(p, 930)`, 5%; the 930th highest probability is 0.1684, the 931st 0.1683).

| Operating point | Called | TP | FP | FN | TN | Precision | Recall | F1 | Accuracy | Specificity |
|---|---|---|---|---|---|---|---|---|---|---|
| threshold 0.5 | 3 | 2 | 1 | 670 | 17,930 | 0.6667 | 0.0030 | 0.0059 | 0.9639 | 0.9999 |
| Leo's list, top 930 | 930 | 76 | 854 | 596 | 17,077 | 0.0817 | 0.1131 | 0.0949 | 0.9221 | 0.9524 |
| threshold 0.1 | 6,279 | 469 | 5,810 | 203 | 12,121 | 0.0747 | 0.6979 | 0.1349 | 0.6768 | 0.6760 |
| best F1 (top 4,640, p ≥ 0.1095) | 4,640 | 391 | 4,249 | 281 | 13,682 | 0.0843 | 0.5818 | 0.1472 | 0.7565 | 0.7630 |

## The full output

```
0. Ten made-up orders: 3 late, the model flags 4
   truth   [1, 1, 1, 0, 0, 0, 0, 0, 0, 0]
   flagged [1, 1, 0, 1, 1, 0, 0, 0, 0, 0]
   boxes: caught TP 2, false alarm FP 2, missed FN 1, ignored TN 5
   confusion matrix (rows = truth 0, 1; columns = prediction 0, 1): [[5, 2], [1, 2]]
   precision 2/4 = 0.5000, recall 2/3 = 0.6667, F1 = 2·2/(2·2+2+1) = 0.5714 (harmonic mean 0.5714, plain mean 0.5833)
   accuracy (2+5)/10 = 0.7000, specificity 5/7 = 0.7143
   two made-up models on 100 orders, 12 of them late:
   model A (careful)  TP 6  FP 2  FN 6  TN 86 | accuracy 0.92  precision 0.75  recall 0.50  F1 0.60  F2 0.536  F0.5 0.682
   model B (eager)    TP 6  FP 6  FN 2  TN 86 | accuracy 0.92  precision 0.50  recall 0.75  F1 0.60  F2 0.682  F0.5 0.536

1. The first late-delivery model ('The first model, end to end'), trained again
   training 77,867 orders; exam 18,603 orders, 672 late (3.61%), 17,931 on time
   probabilities on the exam: highest 0.9911, 930th highest 0.1684, 931st 0.1683, median 0.0842

2. The four boxes at three operating points (ours; 'same' = scikit-learn agrees)
   threshold 0.5          TP     2  FP      1  FN  670  TN 17,930 | precision 0.6667  recall 0.0030  F1 0.0059  accuracy 0.9639  specificity 0.9999  same: True
   Leo's list, top 930    TP    76  FP    854  FN  596  TN 17,077 | precision 0.0817  recall 0.1131  F1 0.0949  accuracy 0.9221  specificity 0.9524  same: True
   threshold 0.1          TP   469  FP  5,810  FN  203  TN 12,121 | precision 0.0747  recall 0.6979  F1 0.1349  accuracy 0.6768  specificity 0.6760  same: True
   Leo's list as a confusion matrix [[TN, FP], [FN, TP]]: ours [[17077, 854], [596, 76]], scikit-learn [[17077, 854], [596, 76]]
   called late 930 = precision@930 0.0817; recall@930 0.1131; a random list of 930 would hold 33.6 late orders, precision 0.0361 (the base rate)
   lift: precision ÷ base rate = 2.26

3. Accuracy again
   'always on time' on all 96,470 orders: accuracy 0.9323, recall 0
   always on time (exam)  TP     0  FP      0  FN  672  TN 17,931 | precision 0.0000  recall 0.0000  F1 0.0000  accuracy 0.9639  specificity 1.0000
   always late (exam)     TP   672  FP 17,931  FN    0  TN      0 | precision 0.0361  recall 1.0000  F1 0.0697  accuracy 0.0361  specificity 0.0000
   always late: plain mean of precision and recall 0.5181, harmonic mean (F1) 0.0697

4. Moving the threshold (called late = probability strictly above it)
   threshold | called  TP   FP      FN  | precision recall  F1      F2      F0.5    accuracy specificity
         0.5 |      3    2      1  670  | 0.6667    0.0030  0.0059  0.0037  0.0146  0.9639   0.9999
         0.3 |     75   16     59  656  | 0.2133    0.0238  0.0428  0.0290  0.0823  0.9616   0.9967
         0.2 |    552   49    503  623  | 0.0888    0.0729  0.0801  0.0756  0.0851  0.9395   0.9719
        0.15 |  1,295   95  1,200  577  | 0.0734    0.1414  0.0966  0.1193  0.0812  0.9045   0.9331
        0.12 |  3,105  260  2,845  412  | 0.0837    0.3869  0.1377  0.2244  0.0993  0.8249   0.8413
         0.1 |  6,279  469  5,810  203  | 0.0747    0.6979  0.1349  0.2615  0.0909  0.6768   0.6760
        0.08 | 10,131  576  9,555   96  | 0.0569    0.8571  0.1066  0.2247  0.0699  0.4812   0.4671
        0.05 | 15,550  654 14,896   18  | 0.0421    0.9732  0.0806  0.1793  0.0520  0.1983   0.1693
        0.03 | 17,832  670 17,162    2  | 0.0376    0.9970  0.0724  0.1633  0.0465  0.0774   0.0429
   best F1 over every threshold: 0.1472 when the top 4,640 are called (probability 0.1095 or more): TP 391, FP 4,249, FN 281

5. Same F1, different mistakes
   threshold 0.2          TP    49  FP    503  FN  623  TN 17,428 | precision 0.0888  recall 0.0729  F1 0.0801  accuracy 0.9395  specificity 0.9719  F2 0.0756  F0.5 0.0851
   threshold 0.05         TP   654  FP 14,896  FN   18  TN  3,035 | precision 0.0421  recall 0.9732  F1 0.0806  accuracy 0.1983  specificity 0.1693  F2 0.1793  F0.5 0.0520

6. How sure are Leo's numbers? (the standard error of 'Is the difference real?')
   precision 76/930 = 0.0817, standard error 0.0090, 95% range 0.0641 to 0.0993
   recall    76/672 = 0.1131, standard error 0.0122, 95% range 0.0891 to 0.1370

7. Many classes: the ten categories of 'Many classes: softmax'
   16,962 training products, 3,783 test products; accuracy 0.2976 (656 steps)
   category                predicted  support  precision  recall   F1
   housewares                  219      612   0.3927     0.1405  0.2070
   health_beauty               584      606   0.4829     0.4653  0.4739
   bed_bath_table              814      550   0.4459     0.6600  0.5323
   auto                         83      406   0.1566     0.0320  0.0532
   sports_leisure              731      405   0.1341     0.2420  0.1725
   furniture_decor             496      368   0.2137     0.2880  0.2454
   computers_accessories       134      228   0.1045     0.0614  0.0773
   toys                        124      222   0.1774     0.0991  0.1272
   watches_gifts               249      220   0.2329     0.2636  0.2473
   telephony                   349      166   0.2407     0.5060  0.3262
   per category, scikit-learn agrees: True
   macro    precision 0.2581  recall 0.2758  F1 0.2462  (scikit-learn agrees: True)
   weighted precision 0.2985  recall 0.2976  F1 0.2757  (scikit-learn agrees: True)
   micro    precision 0.2976  recall 0.2976  F1 0.2976  (scikit-learn agrees: True)

8. Edge cases: a score that divides 0 by 0
   nothing called late            zero_division=0.0  ours P, R, F1 [0.0, 0.0, 0.0]  scikit-learn [0.0, 0.0, 0.0]
   nothing called late            zero_division=1.0  ours P, R, F1 [1.0, 0.0, 0.0]  scikit-learn [1.0, 0.0, 0.0]
   nothing called late            zero_division=nan  ours P, R, F1 [nan, 0.0, 0.0]  scikit-learn [nan, 0.0, 0.0]
                                  scikit-learn's default ('warn'): [0.0, 0.0, 0.0], warnings about ['Precision']
   nothing late, one false alarm  zero_division=0.0  ours P, R, F1 [0.0, 0.0, 0.0]  scikit-learn [0.0, 0.0, 0.0]
   nothing late, one false alarm  zero_division=1.0  ours P, R, F1 [0.0, 1.0, 0.0]  scikit-learn [0.0, 1.0, 0.0]
   nothing late, one false alarm  zero_division=nan  ours P, R, F1 [0.0, nan, 0.0]  scikit-learn [0.0, nan, 0.0]
                                  scikit-learn's default ('warn'): [0.0, 0.0, 0.0], warnings about ['Recall']
   nothing late, nothing called   zero_division=0.0  ours P, R, F1 [0.0, 0.0, 0.0]  scikit-learn [0.0, 0.0, 0.0]
   nothing late, nothing called   zero_division=1.0  ours P, R, F1 [1.0, 1.0, 1.0]  scikit-learn [1.0, 1.0, 1.0]
   nothing late, nothing called   zero_division=nan  ours P, R, F1 [nan, nan, nan]  scikit-learn [nan, nan, nan]
                                  scikit-learn's default ('warn'): [0.0, 0.0, 0.0], warnings about ['F-score', 'Precision', 'Recall']
```
