# Results: Code review: find the bugs

Every number on the page of 'Code review: find the bugs' comes from the three runs below, made on
this server (scikit-learn 1.10.0, pandas 3.1.2, Python 3.12.16) on 2026-12-27. Each run only reads
the shop's database. Every run printed the same numbers twice in a row: nothing in them is
random except the seeds written in the scripts (42 for Leo's split, 0 for the folds of
TargetEncoder).

## Leo's script, as it was sent for review

```bash
uv run python gym/126-code-review-find-the-bugs/buggy_train.py
```

```
trained on 77,176 orders; exam 19,294 orders
exam ROC-AUC:  0.8632   (the first model: 0.7343)
best threshold: 0.35
F1:            0.9298
accuracy:      93.43%
```

## The fixed script (the model answer)

```bash
uv run python labs/126-code-review-find-the-bugs/fixed_train.py
```

```
trained on 77,867 orders bought before 1 June 2018; exam 18,603 orders of June to August 2018, 672 late (3.61%)
exam ROC-AUC:  0.7098   (the first model on the same exam: 0.7343)
threshold 0.10, chosen on March to May 2018 (F1 there 0.2407)
late orders at that threshold: 5,771 called, 416 of 672 caught; precision 0.0721, recall 0.6190, F1 0.1291
for comparison: 'always on time' is right on 96.39% of the exam and catches no late order
Leo's list, the riskiest 5% (930 orders): 74 late
```

## Bug by bug

```bash
uv run python labs/126-code-review-find-the-bugs/bug_by_bug.py
```

The lines are long: each row gives the exam (the random 20% of Leo's split, or June to August
2018), its late share, the exam ROC-AUC, the threshold, the F1 the script would report, the F1 of
the late orders, the accuracy next to "always on time", the orders called and the late ones
caught, and the late orders in Leo's list (the riskiest 5% of the exam).

```
1. The switches against the two scripts
   all five on  = buggy_train.py: True
   all five off = fixed_train.py: True

2. The fixes in review order (each line fixes one more mistake)
   Leo's script (all five)            random    6.75%  AUC 0.8632  t 0.35  reported F1 0.9298  F1 (late) 0.4429  accuracy 93.43% (always on time 93.25%)  called   973, caught  504  list 502 of 965
   + fixed known_too_late             random    6.75%  AUC 0.7366  t 0.30  reported F1 0.9062  F1 (late) 0.1236  accuracy 92.87% (always on time 93.25%)  called   266, caught   97  list 259 of 965
   + fixed random_split               by time   3.61%  AUC 0.8045  t 0.55  reported F1 0.9502  F1 (late) 0.1228  accuracy 96.31% (always on time 96.39%)  called   110, caught   48  list 166 of 930
   + fixed fit_on_all_rows            by time   3.61%  AUC 0.7098  t 0.95  reported F1 0.9463  F1 (late) 0.0030  accuracy 96.39% (always on time 96.39%)  called     1, caught    1  list  74 of 930
   + fixed chosen_on_exam             by time   3.61%  AUC 0.7098  t 0.25  reported F1 0.9410  F1 (late) 0.0701  accuracy 94.87% (always on time 96.39%)  called   355, caught   36  list  74 of 930
   + fixed majority_metric            by time   3.61%  AUC 0.7098  t 0.10  reported F1 0.1291  F1 (late) 0.1291  accuracy 69.84% (always on time 96.39%)  called 5,771, caught  416  list  74 of 930

3. Each mistake alone, added to the honest script
   honest script (none)               by time   3.61%  AUC 0.7098  t 0.10  reported F1 0.1291  F1 (late) 0.1291  accuracy 69.84% (always on time 96.39%)  called 5,771, caught  416  list  74 of 930
   only known_too_late                by time   3.61%  AUC 0.8218  t 0.20  reported F1 0.2717  F1 (late) 0.2717  accuracy 90.60% (always on time 96.39%)  called 1,728, caught  326  list 233 of 930
   only random_split                  random    6.75%  AUC 0.6545  t 0.10  reported F1 0.1817  F1 (late) 0.1817  accuracy 85.81% (always on time 93.25%)  called 2,043, caught  304  list 162 of 965
   only fit_on_all_rows               by time   3.61%  AUC 0.8045  t 0.10  reported F1 0.1719  F1 (late) 0.1719  accuracy 77.21% (always on time 96.39%)  called 4,447, caught  440  list 166 of 930
   only chosen_on_exam                by time   3.61%  AUC 0.7098  t 0.10  reported F1 0.1291  F1 (late) 0.1291  accuracy 69.84% (always on time 96.39%)  called 5,771, caught  416  list  74 of 930
   only majority_metric               by time   3.61%  AUC 0.7098  t 0.25  reported F1 0.9410  F1 (late) 0.0701  accuracy 94.87% (always on time 96.39%)  called   355, caught   36  list  74 of 930

4. For comparison: the honest script without the seller's late share
   first model's three inputs         by time   3.61%  AUC 0.7343  t 0.10  reported F1 0.1349  F1 (late) 0.1349  accuracy 67.68% (always on time 96.39%)  called 6,279, caught  469  list  76 of 930

5. Facts quoted in the review comments
   average stars: late orders 2.27, on-time orders 4.29
   review form created after the purchase: 99.99% of reviewed orders, median 10.48 days after it
   review form created on or after the day of delivery: 94.68%
   'call nobody' on the exam by time: weighted F1 0.9461, F1 of the late orders 0.0000, accuracy 96.39%
   the first model on the exam by time: ROC-AUC from probabilities 0.7343, from predict()'s yes/no calls 0.5015 (3 orders called late)
   Leo's random split: exam orders whose seller is also in training 99.38%
   Leo's random split: training orders bought after the exam order, 50.5% for the middle exam order
```

How to read it:

- Part 1 proves that the switches rebuild both scripts exactly: all five mistakes on give the
  numbers of `buggy_train.py`, all five off those of `fixed_train.py`.
- Part 2 fixes one mistake per line, in the order a reviewer reads the script. The AUC goes
  0.8632, 0.7366, then **up** to 0.8045 when the split is fixed (a different exam: the summer of
  2018, easier for this model than a random fifth of all months; 'Leakage: when the answer hides
  in the data' measured the honest first model at 0.6257 on a random exam and 0.7343 on the
  summer one), then 0.7098. The F1 the
  script reports stays above 0.90 until the last fix, which shows the F1 of the late orders:
  0.1291.
- Part 3 adds one mistake at a time to the honest script. Choosing the threshold on the exam
  changed nothing here (the exam and the validation months both pick 0.10 on this grid of 19
  thresholds): a mistake that cost nothing this time is still a mistake, because nobody can know
  that without an untouched exam.
- Part 4: without the seller's late share the honest script is the first model (0.7343, 76 of
  930): Leo's new input, computed honestly, makes the model worse, as 'An honest exam:
  validation' found for model B (0.7098).
