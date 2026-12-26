# Results: Linear regression by gradient descent

Three runs of parts 1 to 6 and three runs of part 7 on this server on 2026-12-26: 2 × Intel Xeon E5-2698 v4 (40 cores, 80 logical processors), NumPy 2.5.5 with OpenBLAS (64 threads), scikit-learn 1.10.0, Python 3.12, PostgreSQL 19 with the Olist shop. Other programs shared the server. Every time is a median of several timings inside one run (`time_call()` of `src/scratch/complexity/measure.py`); the page gives the median of the three runs. All numbers other than times were the same in every run.

```bash
uv run python labs/070-linear-regression-by-gradient-descent/gd_line.py         # parts 1-6, about 20 s
uv run python labs/070-linear-regression-by-gradient-descent/gd_line.py long    # part 7, about 60 s
uv run pytest tests/test_scratch_linear_linear_regression_gd.py
```

## Part 0: the page's three orders

(Added after the three timed runs; it needs no database and gave the same numbers in a fourth run, whose other numbers matched the first three except the times.) Distances 1, 2, 3 thousand km, days 8, 12, 13; the closed formula gives 6 + 2.5 x.

| Unit of the distance | Steepest | Flattest | Largest learning rate | Walk | Result |
|---|---|---|---|---|---|
| thousands of km | 5.546 | 0.1202 | 0.1803 | η = 0.1713 (0.95 × limit) | 331 steps, bias 6.0000, 2.5000 per thousand km |
| km | 4.667 million | 0.1429 | 2.143e-7 | η = 2.036e-7 (0.95 × limit) | ran out after 10,000 steps: bias 0.0035, 5.0699 per thousand km |
| standardized | 1 | 1 | 1 | η = 0.5 | 1 step, bias 6.0000, 2.5000 per thousand km |

## Part 1: the data and the target line

`load_delivery_times()` of `src/orbit/models/delivery/duration.py`, split at 1 June 2018: 77,453 training orders, 18,525 test orders (the same orders as 'Linear regression in one formula').

| Input (training orders) | Average | Spread (standard deviation) | Largest |
|---|---|---|---|
| distance_km | 609.42 | 593.21 | 5,338.6 |
| weight_kg | 2.46 | 4.91 | 184.4 |

Correlation of km and kg: −0.0087. Closed formula: bias 9.084855, 0.00666398 days per km, 0.13914007 days per kg; training MSE 84.20, baseline (always the training average) 100.25.

## Part 2: the gradient

| Point w = (bias, per km, per kg) | Gradient (formula) | Loop: largest difference | Nudging: relative error |
|---|---|---|---|
| (0, 0, 0) | (−26.977, −21,123.324, −72.765) | 3.6e-12 | 8.2e-14 |
| (9, 0.006, 0.1) | (−1.172, −1,179.375, −4.734) | 7.0e-12 | 5.5e-13 |

Time of one gradient on 77,453 orders: formula 0.264, 0.264, 0.251 ms (median 0.264 ms); Python loop 194, 192, 186 ms (median 192 ms): about 730 times slower.

## Part 3: raw columns

Steepness of the bowl (the stretches of Xᵀ X ÷ n): steepest 723,292, middle 27.17, flattest 0.4308; ratio 1.68 million (the condition number of Xᵀ X of 'Linear regression in one formula'). Predicted largest learning rate 1 ÷ 723,292 = 1.3826e-6.

| Learning rate | Result (at most 2,000 steps) |
|---|---|
| 0.5 × limit = 6.91e-7 | 2,000 steps, ran out of steps |
| 0.9 × limit = 1.244e-6 | 2,000 steps, ran out of steps |
| 0.99 × limit = 1.369e-6 | 2,000 steps, ran out of steps |
| 1.01 × limit = 1.396e-6 | diverged after 365 steps |
| 1.1 × limit = 1.521e-6 | diverged after 40 steps |

At 0.99 × limit for 10,000 steps: bias 0.1195 (target 9.0849), 0.013920 per km (0.006664), 0.2853 per kg (0.1391); training MSE 120.69, worse than the baseline 100.25; gradient length 16.3 at the end. Each step keeps 0.999998821 of the distance along the flattest direction, so one more correct digit takes 1,952,329 steps. Time per step 0.54, 0.50, 0.53 ms (median 0.53 ms): 17 minutes per digit.

## Part 4: distance in thousands of km

Steepest 30.40, flattest 0.2305, ratio 131.9; predicted limit 0.0329. Steps to a gradient length of 1e-6: 1,697 at 0.5 × limit, 940 at 0.9 × limit, 905 at 0.99 × limit.

## Part 5: standardized columns

Standardizer learned on the training orders: averages 609.4178 and 2.4616, spreads 593.2102 and 4.9050. Scaled with these training numbers, the test columns have averages −0.064 and −0.081 and spreads 1.005 and 0.843 (not 0 and 1). Steepest 1.0087, flattest 0.9913, ratio 1.0175; predicted limit 0.9914.

| Learning rate | 0.01 | 0.1 | 0.3 | 0.5 | 0.7 | 0.9 | 0.981 (0.99 × limit) | 1.001 (1.01 × limit) |
|---|---|---|---|---|---|---|---|---|
| Steps | 850 | 77 | 19 | **4** | 19 | 78 | 761 | diverged after 449 |

`LinearRegressionGD(learning_rate=0.5)`: 4 steps. Scaled line: bias 13.488511 (the training average of the delivery days), 3.953142 per spread of km, 0.682485 per spread of kg. Back in km and kg: bias 9.084855, 0.00666398 per km, 0.13914007 per kg; largest difference from the closed formula and from scikit-learn's `LinearRegression`: 2.5e-8. Test RMSE 6.9787 days, the same as the closed formula. Time to fit: gradient descent 3.70, 3.54, 3.64 ms (median 3.64 ms); closed formula 1.03, 0.99, 1.09 ms (median 1.03 ms).

## Part 6: the stopping rule (standardized, η = 0.1)

| Stop when the gradient length is at most | Steps | Bias off by | Weights off by |
|---|---|---|---|
| 1e-1 | 26 | 2.7e-2 | 5.6e-4 |
| 1e-2 | 36 | 2.9e-3 | 6.6e-5 |
| 1e-4 | 57 | 2.6e-5 | 7.2e-7 |
| 1e-6 | 77 | 3.0e-7 | 9.5e-9 |
| 1e-8 | 98 | 2.7e-9 | 1.0e-10 |
| 1e-10 | 119 | 2.4e-11 | 1.0e-12 |

"Loss changed by at most 1e-6" alone: η = 0.1 stopped after 42 steps with the scaled bias at 13.4874 (bottom 13.4885); η = 0.001 stopped after 3,394 steps at 13.4734, 0.015 days short.

## Part 7: raw columns, 100,000 steps

| After | Bias | MSE above the best line | Predicted from step 30,000 |
|---|---|---|---|
| 30,000 steps | 0.3375 | 33.110 | 33.110 |
| 60,000 steps | 0.6439 | 30.760 | 30.848 |
| 100,000 steps | 1.0331 | 27.989 | 28.071 |

The prediction uses only the flattest direction (the extra MSE shrinks by 0.999998821² per step); it is a little slow because the middle direction still adds a few hundredths. After 100,000 steps the bias is still 8.05 days off. At 1.95 million steps per digit, bringing it within 0.0001 would take about 9.6 million more steps, about 1.4 hours at 0.53 ms a step: an estimate, not run.
