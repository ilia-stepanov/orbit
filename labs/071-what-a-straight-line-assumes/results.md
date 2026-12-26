# Results: What a straight line assumes

Three runs of the lab on this server on 2026-12-26: 2 × Intel Xeon E5-2698 v4, Python 3.12.16, NumPy 2.5.5, pandas 3.1.2, scikit-learn 1.10.0, PostgreSQL 19 with the Olist shop (read only). All three runs printed exactly the same output (parts 1 to 5 use fixed seeds; part 6 has no randomness except the seeded shuffle and miles noise). A whole run took 8.2, 5.0 and 5.1 s (median 5.1 s; the first run included Python's start-up from a cold cache).

```bash
uv run python labs/071-what-a-straight-line-assumes/assumptions.py            # all parts, about 5 s
uv run python labs/071-what-a-straight-line-assumes/assumptions.py made-up    # parts 1-5, no database
uv run python labs/071-what-a-straight-line-assumes/assumptions.py shop       # part 6, the delivery line
uv run pytest tests/test_lab_071_assumptions.py                               # 10 passed, about 1.3 s
```

Every line is fitted with `LinearRegression` (normal equation, `np.linalg.solve`) of `src/scratch/linear/linear_regression.py`. Residual = truth − prediction.

## Part 1: linearity (seed 1, 1,000 rows, truth y = 1 + 0.3 x² + noise of spread 1)

| Model | Fitted | RMSE | Mean residual by tenth of x |
|---|---|---|---|
| straight line | −4.23 + 3.06 x | 2.42 | +3.73 +1.06 −0.71 −1.67 −2.37 −2.37 −1.81 −0.59 +1.36 +3.36 (a U) |
| with x² | 0.92 + 0.03 x + 0.298 x² | 1.03 | between −0.13 and +0.24 |

## Part 2: constant variance (seed 2; truth y = 2 + 0.5 x, noise spread 0.2 + 0.3 x)

Line 2.00 + 0.466 x, RMSE 1.92. Spread by tenth of x: 0.40, 0.63, 0.88, 1.09, 1.40, 1.82, 2.37, 2.40, 2.83, 3.07; means between −0.17 and +0.16. Band "prediction ± 2 × RMSE" (± 3.83): 93.0% of all rows, 100.0% of the lowest tenth of x, 79.0% of the highest.

500 datasets (seeds 1000 to 1499), true slope 0.5:

| Fit | Average slope | Real spread (standard deviation of the 500 slopes) | Textbook ± (average) |
|---|---|---|---|
| ordinary | 0.4982 | 0.0215 | 0.0209 |
| weighted, w = 1 / spread² | 0.4987 | 0.0135 | |

## Part 3: independent errors (730 days, x keeps 95% of the day before, y = 5 + 2 x + error; seeds 3000 to 3499)

| Errors | Lag-1 correlation (first series) | Durbin–Watson (first series) | Average slope | Real spread | Textbook ± | Ratio |
|---|---|---|---|---|---|---|
| independent | −0.00 | 1.99 | 2.001 | 0.037 | 0.038 | 1.0 |
| keep 90% of yesterday's | 0.85 | 0.30 | 1.999 | 0.128 | 0.037 | 3.4 |

## Part 4: normality (1,000 rows, y = 2 + 0.5 x + error of spread 1; seeds 4000 to 4499)

| Errors | Above +2σ | Below −2σ | Average slope | Real spread | Textbook ± |
|---|---|---|---|---|---|
| normal | 2.26% | 2.27% | 0.5005 | 0.0116 | 0.0109 |
| exponential − 1 (skewed) | 5.01% | 0.00% | 0.5005 | 0.0113 | 0.0110 |

The textbook ± of the worked example on the page: 1 ÷ (√1,000 × 10/√12) = 0.0110.

## Part 5: multicollinearity (seed 5; x2 = x1 + noise 0.1, x3 unrelated)

Correlation of x1 and x2: 0.9953. VIF of (x1, x2, x3): 106.069, 106.069, 1.000 by hand (1 / (1 − R²) with our line), from the diagonal of the inverse correlation matrix, and with scikit-learn's `LinearRegression().score()`.

statsmodels is not a dependency of the project. A one-off check in a temporary environment (uv downloads statsmodels 0.15.0 for that one command; the project is not changed) printed the same three numbers:

```bash
uv run --with statsmodels python labs/071-what-a-straight-line-assumes/assumptions.py made-up
#   VIF with statsmodels:                                    [106.069, 106.069, 1.000]
```

500 datasets (seeds 5000 to 5499), learn on 800 rows, score on 200, true weight of x1 = 1:

| x2 | Weight of x1: average | Spread | Smallest | Largest | Test RMSE |
|---|---|---|---|---|---|
| near-copy of x1 | 1.009 | 0.353 | −0.13 | 2.35 | 0.999 |
| unrelated | 1.000 | 0.034 | | | 1.003 |

Spread ratio 10.5; √VIF = 10.3. By the formula σ ÷ (√n × sd(x)) × √VIF: 1 ÷ √800 × 10.3 = 0.364.

## Part 6: the delivery line of 'Linear regression in one formula'

77,453 training orders, 18,525 test orders (`load_delivery_times()`, split at 1 June 2018). days = 9.0849 + 0.006664 × km + 0.13914 × kg; training RMSE 9.18, test RMSE 6.979.

**6a, residuals by tenth of the distance (training):**

| km | 0–39 | 39–129 | 129–289 | 289–353 | 353–444 | 444–539 | 539–704 | 704–882 | 882–1,462 | 1,462–5,339 |
|---|---|---|---|---|---|---|---|---|---|---|
| mean | −3.12 | −2.01 | +0.10 | +1.37 | +1.20 | +0.87 | +1.81 | +0.57 | +0.72 | −1.51 |
| spread | 5.54 | 7.01 | 7.59 | 9.40 | 8.89 | 8.50 | 9.25 | 9.34 | 10.23 | 12.78 |

**6b, by tenth of the predicted days:** means −3.24, −1.86, +0.37, +1.26, +0.93, +1.08, +1.83, +0.53, +0.59, −1.50; spreads 5.16 to 12.84. Band ± 2 × RMSE (± 18.4 days): 96.1% of all training orders, 99.2% of the shortest tenth of the distance, 93.5% of the longest.

**6c, transformed distance:**

| Input for the distance | Test RMSE | Mean training residual by tenth of km |
|---|---|---|
| km | 6.979 | −3.1 −2.0 +0.1 +1.4 +1.2 +0.9 +1.8 +0.6 +0.7 −1.5 |
| √km | 6.899 | −0.5 −0.7 +0.2 +0.9 +0.5 −0.0 +0.8 −0.5 −0.1 −0.4 |
| log(1 + km) | 6.999 | +2.0 −1.1 −1.1 −0.4 −0.7 −1.1 +0.0 −0.8 +0.5 +2.8 |

**6d, time.** Mean residual by month of purchase (months with at least 100 orders; the training line applied to every month): 2016-10 +5.86 (265 orders), 2017-01 −0.96, 2017-02 −0.63, 2017-03 −0.78, 2017-04 +0.93, 2017-05 −2.38, 2017-06 −1.35, 2017-07 −1.99, 2017-08 −2.50, 2017-09 −1.88, 2017-10 −1.87, 2017-11 +1.66, 2017-12 +2.03, 2018-01 +0.68, 2018-02 +3.42, 2018-03 +2.89, 2018-04 −1.78, 2018-05 −1.72; test 2018-06 −4.05, 2018-07 −4.57, 2018-08 −5.04.

Neighbouring training orders in purchase order: lag-1 correlation 0.072, Durbin–Watson 1.86. Average residual per day, 508 days with at least 20 orders: lag-1 correlation 0.83. The same residuals shuffled (seed 6): −0.005.

**6e, training window chosen on May 2018** (learn on the orders before 1 May 2018 within the window, check on May; then refit the same window length ending 31 May and score on the test once):

| Window | May check RMSE | Orders in the refit | Test RMSE | Average error (prediction − truth) |
|---|---|---|---|---|
| all months | 7.26 | 77,453 | 6.98 | +4.56 |
| last 6 months | 7.70 | 39,483 | 7.67 | +5.41 |
| last 3 months | 7.73 | 20,448 | 7.05 | +4.40 |
| **last 1 month** (chosen) | **7.06** | 6,716 | **6.02** | **+2.85** |

**6f, shape of the errors (training):** skewness 4.37; above +2σ 3.83%, below −2σ 0.10%; largest residual +197.3 days, smallest −25.9, median −2.12.

**6g, VIF (training):** distance and weight 1.0001 and 1.0001; with promised_days: 1.401 (distance), 1.009 (weight), 1.409 (promised days); correlation of distance and promised days 0.533. km, miles (= km / 1.609344 + noise of 0.05 miles, seed 1) and kg: 54,701,820.9, 54,701,820.9, 1.0.

## Practice step 4: residuals by tenth of the weight (training)

Command on the page (it uses the lab's `binned()` and `print_bins()`). Means −0.36, −0.54, +0.27, −0.12, −0.20, +0.02, +0.38, +0.14, +0.26, +0.23; spreads 8.48, 8.00, 8.98, 9.40, 8.73, 9.05, 9.32, 9.72, 9.64, 10.32. Many parcels share one weight, so the bins hold 6,653 to 8,861 orders instead of exactly a tenth.
