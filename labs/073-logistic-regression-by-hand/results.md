# Results: Logistic regression by hand

Four runs of `late_by_hand.py` on this server on 2026-12-26: 2 × Intel Xeon E5-2698 v4 (40 cores, 80 logical processors), NumPy 2.5.5, SciPy 1.18.1, scikit-learn 1.10.0, Python 3.12, PostgreSQL 19 with the Olist shop. Other programs shared the server. Every time is a median of several timings inside one run (`time_call()` of `src/scratch/complexity/measure.py`); the page gives the median of the first three runs. All numbers other than times were the same in every run. The fourth run added one printed number (the rounds of scikit-learn's solver, 12) and is printed in full below.

```bash
uv run python labs/073-logistic-regression-by-hand/late_by_hand.py     # about 30 s
uv run pytest tests/test_scratch_linear_logistic_regression.py
```

## Times (medians of the three runs)

| What | Run 1 | Run 2 | Run 3 | Median |
|---|---|---|---|---|
| one gradient Xᵀ (p − y) ÷ n, 77,867 orders, 4 columns | 1.07 ms | 1.11 ms | 1.14 ms | **1.11 ms** |
| one step of ours (loss + gradient) | 3.98 ms | 3.86 ms | 3.90 ms | **3.90 ms** |
| training ours, η = 4, 95 steps | 350 ms | 345 ms | 343 ms | **345 ms** |
| training scikit-learn `StandardScaler` + `LogisticRegression(alpha=0)` (default tol) | 32 ms | 31 ms | 32 ms | **32 ms** |
| training the first model's pipeline (imputer + scaler + `LogisticRegression()`, alpha=1.0) | 57 ms | 56 ms | 56 ms | **56 ms** |

## Main numbers

| | Ours (η = 4) | scikit-learn, alpha=0 | First model (alpha=1.0) |
|---|---|---|---|
| scaled weights: bias, km, kg, days | −2.596543, 0.500373, 0.086550, −0.449713 | −2.596555, 0.500393, 0.086552, −0.449744 | −2.596502, 0.500203, 0.086533, −0.449101 |
| original: bias, per km, per kg, per day | −1.772119, 0.00084552, 0.01763841, −0.05513447 | −1.772059, 0.00084555, 0.01763888, −0.05513825 | −1.773776, 0.00084523, 0.01763506, −0.05505945 |
| training log loss | 0.259476 | 0.259476 | 0.259476 |
| test log loss | 0.168915 | 0.168915 | 0.168906 |
| late among the riskiest 5% of the exam (930) | 76 | 76 | 76 |
| called late at 0.5 | 3 | 3 | 3 |

Ours with tolerance 1e-9: 163 steps, largest difference from scikit-learn's scaled weights 5.4e-8 (3.1e-5 with the default tolerance 1e-6).

## The fourth run, in full

```
0. The four made-up orders: x = 0.5, 1, 1.5, 2 thousand km, late = 0, 1, 0, 1
   at bias +0, weight +0: probabilities [0.5, 0.5, 0.5, 0.5], log loss 0.6931, gradient [0.0, -0.125]
      nudging agrees: relative error 4.5e-11 (ok: True)
   at bias -1, weight +1: probabilities [0.3775, 0.5, 0.6225, 0.7311], log loss 0.6136, gradient [0.0578, 0.0211]
      nudging agrees: relative error 2.1e-10 (ok: True)
   ours (η = 4): 10 steps (gradient), bias -2.2705, weight 1.8164; scikit-learn (alpha=0): bias -2.2705, weight 1.8164
   probabilities [0.2039, 0.3884, 0.6116, 0.7961], log loss 0.5869; boundary at 1.2500 thousand km

1. Safety: naive formulas against ours
   scores                 [-1000.0, -40.0, 0.0, 40.0, 1000.0]
   1 / (1 + e^-z)         [0.0, 4.248354255291589e-18, 0.5, 1.0, 1.0]
   e^z / (1 + e^z)        [0.0, 4.248354255291589e-18, 0.5, 1.0, nan]
   ours                   [0.0, 4.248354255291589e-18, 0.5, 1.0, 1.0]
   warnings from the two naive lines: ['invalid value encountered in divide', 'overflow encountered in exp', 'underflow encountered in exp']
   sigmoid(36) = 0.9999999999999998, sigmoid(37) = 1.0
   labels [1, 0], probabilities [1.0, 0.04742587317756679]
   naive log loss nan, ours (clipped) 0.024294

2. The data: the first model's orders, inputs and split
   training 77,867 orders, 5,862 late (7.53%); test 18,603, 672 late (3.61%)
   holes filled with the training medians [443.97, 0.8, 24.0]
   standardized inputs: steepest 1.5360, flattest 0.4616

3. The gradient Xᵀ (p − y) ÷ n on 77,867 orders (standardized inputs)
   at w = [0.0, 0.0, 0.0, 0.0]: formula [0.42472, -0.02403, -0.00484, 0.00582], nudging: relative error 2.0e-11 (ok: True)
   at w = [-2.0, 0.5, 0.1, -0.4]: formula [0.05173, 0.0157, 0.00449, 0.00027], nudging: relative error 6.6e-11 (ok: True)
   one gradient: 1.15 ms (median of 20)

4. Learning rates (at most 2,000 steps each, tolerance 1e-6; the best bias is -2.597)
   limit at the start, where every probability is 0.5: 8 / steepest = 5.21
   η = 0.5     798 steps, stopped: gradient  training log loss 0.259476; bias after the first step -0.212
   η = 1.0     397 steps, stopped: gradient  training log loss 0.259476; bias after the first step -0.425
   η = 2.0     196 steps, stopped: gradient  training log loss 0.259476; bias after the first step -0.849
   η = 4.0      95 steps, stopped: gradient  training log loss 0.259476; bias after the first step -1.699
   η = 8.0      42 steps, stopped: gradient  training log loss 0.259476; bias after the first step -3.398
   η = 12.0     30 steps, stopped: gradient  training log loss 0.259476; bias after the first step -5.097
   η = 16.0  2,000 steps, stopped: max_steps training log loss 0.265712; bias after the first step -6.795

5. Ours (η = 4) against scikit-learn
   ours: 95 steps (gradient); with tolerance 1e-9: 163; scikit-learn's solver (lbfgs, tol 1e-10): 12 rounds
   scaled: bias, per spread of km, kg, days | original: bias, per km, per kg, per day
   ours, tolerance 1e-6     [-2.596543, 0.500373, 0.08655, -0.449713] | -1.772119, [0.00084552, 0.01763841, -0.05513447]
   ours, tolerance 1e-9     [-2.596555, 0.500393, 0.086552, -0.449744] | -1.772059, [0.00084555, 0.01763887, -0.05513825]
   scikit-learn, alpha=0    [-2.596555, 0.500393, 0.086552, -0.449744] | -1.772059, [0.00084555, 0.01763888, -0.05513825]
   first model (alpha=1.0)  [-2.596502, 0.500203, 0.086533, -0.449101] | -1.773776, [0.00084523, 0.01763506, -0.05505945]
   largest difference from scikit-learn (scaled): ours 3.1e-05, tight 5.4e-08
   ours                     log loss: training 0.259476, test 0.168915; top 5% (930): 76 late; called late at 0.5: 3; average probability: training 7.53%, test 8.96%
   scikit-learn, alpha=0    log loss: training 0.259476, test 0.168915; top 5% (930): 76 late; called late at 0.5: 3; average probability: training 7.53%, test 8.96%
   first model (alpha=1.0)  log loss: training 0.259476, test 0.168906; top 5% (930): 76 late; called late at 0.5: 3; average probability: training 7.53%, test 8.96%
   largest difference of test probabilities, ours - scikit-learn: 2.8e-05
   time to train (median of 5): ours 351 ms (95 steps), scikit-learn alpha=0 27 ms, first model's pipeline 50 ms
   one step of ours (loss + gradient): 3.57 ms (median of 20)

6. Two inputs: promised_days and distance_km
   score = -1.7495 -0.053926 × days +0.000836 × km; 94 steps
   top 5% of the exam: 68 late of 930; the 930th probability is 0.1671; called late at 0.5: 2
   promised days | km on the boundary at 0.5 | km at the top-5% threshold
               5 |                     2,417 |                        494
              10 |                     2,739 |                        817
              15 |                     3,062 |                      1,140
              20 |                     3,385 |                      1,463
              25 |                     3,707 |                      1,785
              30 |                     4,030 |                      2,108
              40 |                     4,676 |                      2,753
   sketch at the top-5% threshold: L = called late, . = not (rows: km, columns: days)
        days  4               12              20              28              36              44
    4,000 km  L   L   L   L   L   L   L   L   L   L   L   L   L   L   L   L   L   L   L   L   L
    3,500 km  L   L   L   L   L   L   L   L   L   L   L   L   L   L   L   L   L   L   L   L   L
    3,000 km  L   L   L   L   L   L   L   L   L   L   L   L   L   L   L   L   L   L   L   L   .
    2,500 km  L   L   L   L   L   L   L   L   L   L   L   L   L   L   L   L   L   .   .   .   .
    2,000 km  L   L   L   L   L   L   L   L   L   L   L   L   L   .   .   .   .   .   .   .   .
    1,500 km  L   L   L   L   L   L   L   L   L   .   .   .   .   .   .   .   .   .   .   .   .
    1,000 km  L   L   L   L   L   .   .   .   .   .   .   .   .   .   .   .   .   .   .   .   .
      500 km  L   .   .   .   .   .   .   .   .   .   .   .   .   .   .   .   .   .   .   .   .
        0 km  .   .   .   .   .   .   .   .   .   .   .   .   .   .   .   .   .   .   .   .   .

7. Four orders that a line separates perfectly: x = 0.5, 1, 1.5, 2, late = 0, 0, 1, 1
   after     100 steps: weight    14.86, log loss 1.20e-02, stopped: max_steps
   after   1,000 steps: weight    23.96, log loss 1.25e-03, stopped: max_steps
   after  10,000 steps: weight    33.17, log loss 1.25e-04, stopped: max_steps
   after 100,000 steps: weight    42.39, log loss 1.25e-05, stopped: max_steps
   scikit-learn alpha=0: weight 30.87 after 16 rounds; warnings: []
   scikit-learn default (alpha=1.0): weight 0.77
```
