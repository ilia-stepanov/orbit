# Results: Many classes: softmax

Three runs of `ten_categories.py` on this server on 2026-12-26: 2 × Intel Xeon E5-2698 v4 (40 cores, 80 logical processors), NumPy 2.5.5, SciPy 1.18.1, scikit-learn 1.10.0, PyTorch 2.14.1 (tests only, on the processor), Python 3.12, PostgreSQL 19 with the Olist shop. Other programs shared the server, so the times moved a lot from run to run. Every time is a median of several timings inside one run (`time_call()` of `src/scratch/complexity/measure.py`; our training is timed once per run); the page gives the median of the three runs. Every number other than the times was the same in all three runs. The third run is printed in full below.

```bash
uv run python labs/077-many-classes-softmax/ten_categories.py     # about 2 minutes
uv run pytest tests/test_scratch_linear_softmax.py
```

## Times (medians of the three runs)

| What | Run 1 | Run 2 | Run 3 | Median |
|---|---|---|---|---|
| naive softmax, 100,000 rows of 10 scores | 12.70 ms | 21.77 ms | 11.72 ms | **12.70 ms** |
| safe softmax (max trick), the same rows | 19.13 ms | 19.56 ms | 18.12 ms | **19.13 ms** |
| one gradient Xᵀ (P − Y) ÷ n, 16,962 products, 8 columns, 10 classes | 3.67 ms | 4.50 ms | 5.62 ms | **4.50 ms** |
| training ours, η = 4, 656 steps | 4.83 s | 5.75 s | 7.92 s | **5.75 s** |
| training scikit-learn `LogisticRegression(alpha=0, tol=1e-8)`, 63 rounds | 338 ms | 495 ms | 498 ms | **495 ms** |

## Main numbers

| | Value |
|---|---|
| products of the ten most common categories | 20,745 (none with a missing number) |
| split by first day of sale, cut 1 June 2018 | training 16,962, test 3,783 |
| baseline: always `bed_bath_table` | 14.54% of the test |
| ours (η = 4, standardized ln(1 + value) of 7 numbers) | 29.76% of the test, test cross-entropy 1.9454 |
| scikit-learn, alpha=0 | 29.76%, 1.9454; the same category for all 3,783 test products |
| largest difference ours − scikit-learn | scaled weights 2.6e-4, test probabilities 5.3e-5 |
| random split (80%, seed 77) | 30.85% against a baseline of 14.20% |
| learning rates (2,000 steps at most) | η = 2: 1,318 steps; η = 4: 656 steps; η = 8: did not settle |
| without the logarithm, η = 4 | not converged after 2,000 steps, test accuracy 29.76% |

## The third run, in full

```
0. The worked example: scores (2, 1, 0.1) for three classes, the right class is 0
   e^z [7.3891, 2.7183, 1.1052], sum 11.2125
   softmax [0.659, 0.2424, 0.0986] (adds up to 1.0000)
   cross-entropy: logsumexp 2.4170 − 2 = 0.4170 = −ln(0.6590); if the right class were 2: 2.3170
   gradient P − Y [-0.341, 0.2424, 0.0986]; nudging agrees: relative error 3.3e-11 (ok: True)
   the long way, through the table of slopes of softmax: [-0.341, 0.2424, 0.0986]
   two classes: softmax(0.5, 2.0) = [0.1824, 0.8176]
   sigmoid(2.0 − 0.5) = sigmoid(1.5) = 0.8176
   four orders, softmax (2 classes): 10 steps, biases [1.1352, -1.1352], weights [-0.9082, 0.9082]
      class 1 minus class 0: bias -2.2705, weight 1.8164; logistic regression: bias -2.2705, weight 1.8164
      probabilities of late: softmax [0.2039, 0.3884, 0.6116, 0.7961], logistic [0.2039, 0.3884, 0.6116, 0.7961]

1. Breaking the naive softmax, and the repair
   (1000, 1001, 1002) float64      naive [nan, nan, nan]  safe [0.09, 0.2447, 0.6652]
   (-1000, -1001, -1002) float64   naive [nan, nan, nan]  safe [0.6652, 0.2447, 0.09]
   (100, 101, 102) float64         naive [0.09, 0.2447, 0.6652]  safe [0.09, 0.2447, 0.6652]
   (100, 101, 102) float32         naive [nan, nan, nan]  safe [0.09, 0.2447, 0.6652]
   e^z overflows above z = ln(largest number): float64 709.78, float32 88.72
   e^z underflows to 0 below about: float64 -744.44, float32 -103.28
   rows of 10 random scores (10,000 rows) whose naive softmax holds inf or nan:
   scores spread by    float32    float64     safe softmax, both
                10      0.00%      0.00%     no inf, no nan
                30      1.64%      0.00%     no inf, no nan
               100     87.11%      0.00%     no inf, no nan
               300     99.23%      8.56%     no inf, no nan
   scores (0, -800): softmax [1.0, 0.0]
      ln(softmax) [0.0, -inf], log_softmax [0.0, -800.0]
      cross-entropy if the right class is 1: naive −ln(p) inf, from the scores 800.0
   time for 100,000 rows of 10 (median of 7): naive 11.72 ms, safe 18.12 ms

2. The data: ten categories, seven numbers, split by the first day of sale
   20,745 products (0 dropped for a missing number); training 16,962 (first sold before 2018-06-01), test 3,783
   category                  training   test
   bed_bath_table             14.62%  14.54%
   sports_leisure             14.51%  10.71%
   furniture_decor            13.49%   9.73%
   health_beauty              10.84%  16.02%
   housewares                 10.16%  16.18%
   auto                        8.81%  10.73%
   computers_accessories       8.32%   6.03%
   toys                        7.01%   5.87%
   watches_gifts               6.54%   5.82%
   telephony                   5.71%   4.39%
   baseline: always 'bed_bath_table', accuracy on the test 14.54%

3. The gradient Xᵀ (P − Y) ÷ n on the training products (standardized log inputs)
   at W = 0     : cross-entropy 2.3026, nudging: relative error 4.7e-10 (ok: True)
   at W = random: cross-entropy 3.0652, nudging: relative error 3.0e-10 (ok: True)
   at W = 0 every probability is 1/10, and ln(10) = 2.3026
   one gradient (16,962 rows, 8 columns, 10 classes): 5.62 ms (median of 20)

4. Learning rates (at most 2,000 steps each, tolerance 1e-6)
   steepest 2.4049, flattest 0.2947; safe at the start (every p = 1/10): 2 × 10 / steepest = 8.32; safe everywhere: 4 / steepest = 1.66
   η = 2.0  1,318 steps, stopped: gradient  training cross-entropy 1.877086, test accuracy 29.76%
   η = 4.0    656 steps, stopped: gradient  training cross-entropy 1.877086, test accuracy 29.76%
   η = 8.0  2,000 steps, stopped: max_steps training cross-entropy 2.018238, test accuracy 24.27%
   without the logarithm, η = 4: 2,000 steps, stopped: max_steps, training cross-entropy 1.889916, test accuracy 29.76%

5. Ours (η = 4) against scikit-learn's LogisticRegression(alpha=0), 10 classes
   same class order: True
   rows of W add up to 0: ours 9.3e-15, scikit-learn 2.4e-15
   largest difference of the scaled weights: 2.6e-04
   largest difference of the test probabilities: 5.3e-05
   ours          accuracy 29.76%, test cross-entropy 1.9454
   scikit-learn  accuracy 29.76%, test cross-entropy 1.9454
   same category picked for 100.00% of the 3,783 test products (0 differ)
   time to train: ours 7.92 s (656 steps), scikit-learn 498 ms (63 rounds, median of 5)

6. What it mixes up: the most common mistakes on the test
          truth       predicted  products
  health_beauty  sports_leisure       145
     housewares  bed_bath_table       140
     housewares  sports_leisure       132
     housewares furniture_decor       110
furniture_decor  bed_bath_table        98
           auto  sports_leisure        75
   category                  right    predicted (times)
   bed_bath_table             66.0%     814
   telephony                  50.6%     349
   health_beauty              46.5%     584
   furniture_decor            28.8%     496
   watches_gifts              26.4%     249
   sports_leisure             24.2%     731
   housewares                 14.1%     219
   toys                        9.9%     124
   computers_accessories       6.1%     134
   auto                        3.2%      83

7. The same model on a random split (80% training, seed 77), for comparison
   training 16,596, test 4,149: accuracy 30.85%, baseline 14.20%
```
