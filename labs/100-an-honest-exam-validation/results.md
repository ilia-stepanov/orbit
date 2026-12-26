# Results: An honest exam: validation

Three runs of `validate.py` on this server on 2026-12-26 (NumPy 2.5.5, scikit-learn 1.10.0, pandas 3.1.2, Python 3.12, PostgreSQL 19 with the Olist shop), about 35 seconds each. Every random step has a fixed seed (written next to it: 0 for the splits, the target statistic's inner folds, the sample of 1,000 exam orders and the bootstraps; 1 to 200 for the repeated stratification check; 0 to 19 for the coins). The three runs printed the same numbers except the timings (checked with `diff`): k = 20 folds took 1.32, 1.28 and 1.43 s; GroupKFold with text ids 3.16, 3.09 and 3.21 s. The timings are medians of 3 runs inside the script; the server is shared. The third run is printed in full below.

```bash
uv run python labs/100-an-honest-exam-validation/validate.py     # about 35 seconds
```

## The numbers the next pages of the phase can reuse

- **The groups:** 2,960 sellers (2,437 sell in the training period; median 7 orders per seller); each order counted under the seller of its first item (1,275 orders have more than one seller). 87.1% of the exam orders (16,201) come from sellers who sold in the training period. 93,350 customers (customer_unique_id); 5,921 orders (6.14%) come from customers with more than one order.
- **Model A** = the model of the phase (train.py's pipeline, three inputs). **Model B** = A plus the seller's late share (scikit-learn's `TargetEncoder`, cross fitting with 5 stratified folds, seed 0).
- **Cross-validation on the 77,867 training orders, AUC mean ± spread over 5 folds:** random A 0.6235 ± 0.0060, B 0.6594 ± 0.0073 (B − A +0.0359 ± 0.0023); groups of sellers A 0.6219, B 0.6220 (+0.0001); time (TimeSeriesSplit) A 0.6211 ± 0.0731, B 0.6252 ± 0.0563 (+0.0041 ± 0.0187).
- **The exam, once:** A AUC 0.7343 (76 of 930 calls late, lift 2.26); B AUC 0.7098 (74 of 930, lift 2.20); B − A −0.0245, 95% paired bootstrap −0.0341 to −0.0141.
- **Validation (train before March 2018, validate March to May 2018, as in 'The threshold is a business decision'):** A 0.6604, B 0.6640; B − A +0.0036, 95% paired bootstrap −0.0054 to +0.0117.

## The full output

```
1. The data and its groups
   96,470 delivered orders; training (before 2018-06-01) 77,867, 7.53% late; exam 18,603, 3.61% late
   sellers: 2,960 in all, 2,437 in training; orders per training seller: median 7, largest 1,553
   late share of the 173 training sellers with at least 100 orders: from 0.00% to 29.52%, middle half 4.37% to 9.54%
   exam orders whose seller sold in the training period: 16,201 (87.1%); from new sellers: 2,402
   customers: 93,350; orders from customers with more than one order: 5,921 (6.14%)

2. Stratified or not: late orders per fold
   training orders, KFold            late per fold [1191, 1159, 1128, 1212, 1172]  share 7.24% to 7.78%
   training orders, StratifiedKFold  late per fold [1173, 1173, 1172, 1172, 1172]  share 7.53% to 7.53%
   1,000 exam orders (seed 0), 39 late (3.9%), 10 folds:
     KFold            late per fold [5, 2, 5, 2, 3, 4, 7, 2, 5, 4]
     StratifiedKFold  late per fold [3, 4, 4, 4, 4, 4, 4, 4, 4, 4]
     over seeds 1-200, KFold            a fold with 0 or 1 late order in 116 of 200 splits; typical spread of late per fold 1.84
     over seeds 1-200, StratifiedKFold  a fold with 0 or 1 late order in 0 of 200 splits; typical spread of late per fold 0.32

3. Six ways to cross-validate on the training orders (5 folds each, seed 0)
   mean ± spread over the folds; B - A = mean of the per-fold differences
   random (KFold)
     A  AUC 0.6235 ± 0.0060  precision@5% 0.1802 ± 0.0122  lift 2.3927 ± 0.1150
     B  AUC 0.6594 ± 0.0073  precision@5% 0.2049 ± 0.0110  lift 2.7205 ± 0.0965
     B - A  AUC 0.0359 ± 0.0023  lift 0.3278 ± 0.1599 | seller also in training 99.2%, training orders in the future 50.0%
   stratified (StratifiedKFold)
     A  AUC 0.6233 ± 0.0067  precision@5% 0.1802 ± 0.0098  lift 2.3941 ± 0.1312
     B  AUC 0.6585 ± 0.0059  precision@5% 0.2064 ± 0.0141  lift 2.7420 ± 0.1883
     B - A  AUC 0.0352 ± 0.0029  lift 0.3479 ± 0.0915 | seller also in training 99.2%, training orders in the future 50.0%
   groups of customers (GroupKFold)
     A  AUC 0.6234 ± 0.0063  precision@5% 0.1801 ± 0.0105  lift 2.3933 ± 0.1524
     B  AUC 0.6601 ± 0.0091  precision@5% 0.2060 ± 0.0185  lift 2.7355 ± 0.2136
     B - A  AUC 0.0367 ± 0.0040  lift 0.3422 ± 0.1304 | seller also in training 99.3%, training orders in the future 50.0%
   groups of sellers (GroupKFold)
     A  AUC 0.6219 ± 0.0129  precision@5% 0.1779 ± 0.0151  lift 2.3767 ± 0.1797
     B  AUC 0.6220 ± 0.0133  precision@5% 0.1788 ± 0.0161  lift 2.3885 ± 0.1760
     B - A  AUC 0.0001 ± 0.0005  lift 0.0118 ± 0.0162 | seller also in training 0.0%, training orders in the future 50.1%
   time (TimeSeriesSplit)
     A  AUC 0.6211 ± 0.0731  precision@5% 0.1849 ± 0.0928  lift 2.4334 ± 0.6176
     B  AUC 0.6252 ± 0.0563  precision@5% 0.1803 ± 0.1027  lift 2.3186 ± 0.5162
     B - A  AUC 0.0041 ± 0.0187  lift -0.1147 ± 0.2493 | seller also in training 89.9%, training orders in the future 0.0%
   time with a gap of 3,000 (TimeSeriesSplit)
     A  AUC 0.6210 ± 0.0748  precision@5% 0.1861 ± 0.0938  lift 2.4372 ± 0.5976
     B  AUC 0.6242 ± 0.0599  precision@5% 0.1806 ± 0.1017  lift 2.3040 ± 0.4138
     B - A  AUC 0.0031 ± 0.0176  lift -0.1331 ± 0.2225 | seller also in training 87.7%, training orders in the future 0.0%

4. The time folds one by one (TimeSeriesSplit, 5 folds)
   fold 1: train 12,982 orders to 2017-06-18, validate 12,977 from 2017-06-18 to 2017-09-27 (3.38% late) | AUC A 0.6531  B 0.6561 | training labels not known yet at the start: 1,427
   fold 2: train 25,959 orders to 2017-09-27, validate 12,977 from 2017-09-27 to 2017-12-04 (9.14% late) | AUC A 0.5921  B 0.5994 | training labels not known yet at the start: 1,619
   fold 3: train 38,936 orders to 2017-12-04, validate 12,977 from 2017-12-04 to 2018-02-06 (6.13% late) | AUC A 0.5360  B 0.5542 | training labels not known yet at the start: 4,479
   fold 4: train 51,913 orders to 2018-02-06, validate 12,977 from 2018-02-06 to 2018-04-03 (17.38% late) | AUC A 0.5954  B 0.6145 | training labels not known yet at the start: 3,131
   fold 5: train 64,890 orders to 2018-04-03, validate 12,977 from 2018-04-03 to 2018-05-31 (5.26% late) | AUC A 0.7288  B 0.7019 | training labels not known yet at the start: 3,961
   with gap=3,000 orders between the two parts:
   fold 1: training ends 2017-05-22, 27 days before the validation part; training labels not known yet: 54
   fold 2: training ends 2017-09-06, 21 days before the validation part; training labels not known yet: 55
   fold 3: training ends 2017-11-24, 9 days before the validation part; training labels not known yet: 1,750
   fold 4: training ends 2018-01-23, 13 days before the validation part; training labels not known yet: 791
   fold 5: training ends 2018-03-20, 13 days before the validation part; training labels not known yet: 1,661
   sliding window (max_train_size=20,000): A  AUC 0.6220 ± 0.0704, per fold [0.6531, 0.5842, 0.552, 0.5913, 0.7296]
   growing window (the default):           A  AUC per fold [0.6531, 0.5921, 0.536, 0.5954, 0.7288]

5. How many folds? StratifiedKFold, model A, seed 0; time = median of 3 runs
   k =  2: trains  2 models on ~38,933 orders each, validates on ~38,933; AUC 0.6234 ± 0.0057; 0.10 s
   k =  5: trains  5 models on ~62,293 orders each, validates on ~15,573; AUC 0.6233 ± 0.0067; 0.29 s
   k = 10: trains 10 models on ~70,080 orders each, validates on ~7,786; AUC 0.6232 ± 0.0141; 0.65 s
   k = 20: trains 20 models on ~73,973 orders each, validates on ~3,893; AUC 0.6233 ± 0.0191; 1.43 s

6. A holdout in three parts: choose on validation, not on the exam
   train: 57,317 orders before 2018-03-01 (6.60% late); validation: 20,550 orders, March to May 2018 (10.11% late); exam: untouched
   A, alpha=1 (default)   validation AUC 0.6604  precision@5% 0.2578  lift 2.55
   B, alpha=1 (default)   validation AUC 0.6640  precision@5% 0.2160  lift 2.14
   A, alpha=0             validation AUC 0.6603  precision@5% 0.2578  lift 2.55
   A, alpha=100           validation AUC 0.6614  precision@5% 0.2578  lift 2.55
   A, alpha=10000         validation AUC 0.6609  precision@5% 0.2412  lift 2.39
   highest validation AUC: B, alpha=1 (default)
   B - A on validation: AUC +0.0036, 95% paired bootstrap range -0.0054 to +0.0117 (1,000 draws, seed 0)

7. The exam, once: trained on all 77,867 training orders, scored on 18,603 exam orders
   A  AUC 0.7343  precision@5% 0.0817 (76 of 930 calls late)  lift 2.26
      sellers seen in training  16,201 orders, 577 late: AUC 0.7370
      new sellers                2,402 orders,  95 late: AUC 0.7110
   B  AUC 0.7098  precision@5% 0.0796 (74 of 930 calls late)  lift 2.20
      sellers seen in training  16,201 orders, 577 late: AUC 0.7099
      new sellers                2,402 orders,  95 late: AUC 0.7088
   B - A on the exam: AUC -0.0245, 95% paired bootstrap range -0.0341 to -0.0141 (1,000 draws, seed 0)

8. Why the exam is touched only once: the best of 20 coins
   exam AUC of the 20 coins: from 0.4811 to 0.5221, mean 0.4991
   the best on the exam is coin 0: exam AUC 0.5221; the same coin on the validation months: 0.4987

9. A speed trap: GroupKFold(shuffle=True) with text ids or whole-number ids (sellers)
   text ids       3.208 s (median of 3)
   whole numbers  0.010 s (median of 3)
   the same folds both ways: False (the folds depend on the order of the ids)
   late share per fold, GroupKFold:           ['8.21%', '8.11%', '6.90%', '7.04%', '7.24%']
   late share per fold, StratifiedGroupKFold: ['7.55%', '7.53%', '7.52%', '7.52%', '7.53%']

total time 35 s
```
