# Results: Linear regression in one formula

Three runs of the lab on this server on 2026-12-26 (and four more runs of parts 1 to 3, which gave the same numbers except the exact copy solved with `solve`): 2 × Intel Xeon E5-2698 v4 (40 cores, 80 logical processors), NumPy 2.5.5 with OpenBLAS 0.3.34 (64 threads), scikit-learn 1.10.0, Python 3.12, PostgreSQL 19 with the Olist shop. Other programs shared the server. Every time is a median of several timings inside one run (`time_call()` of `src/scratch/complexity/measure.py`); the tables give the median of the three runs.

```bash
uv run python labs/069-linear-regression-in-one-formula/one_formula.py         # about 50 s
uv run python labs/069-linear-regression-in-one-formula/one_formula.py cost    # parts 4 and 5 only
uv run pytest tests/test_scratch_linear_linear_regression.py tests/test_delivery_duration.py
```

## Part 1: the data

`load_delivery_times()` of `src/orbit/models/delivery/duration.py`: 96,470 delivered orders, 492 left out because the distance (476) or the weight (16) is missing, 95,978 kept. Split at 1 June 2018: 77,453 training orders, 18,525 test orders.

| Part | Orders | Mean delivery days | Median |
|---|---|---|---|
| training | 77,453 | 13.49 | 11.18 |
| test | 18,525 | 8.62 | 7.35 |

## Part 2: the line on the shop

days = 9.0849 + 0.006664 × distance_km + 0.13914 × weight_kg (6.66 days per 1,000 km, 1.39 days per 10 kg). scikit-learn's `LinearRegression` gave the same bias and weights; the largest difference in six runs was 5.3e-15. Fitting 77,453 rows × 3 columns: 1.04 ms (median of the three runs: 1.18, 1.02, 1.04 ms).

| Part | Line MSE | Line RMSE | Baseline (training average) MSE | Baseline RMSE | Share of the baseline's MSE removed |
|---|---|---|---|---|---|
| training | 84.20 | 9.18 days | 100.25 | 10.01 days | 16.0% |
| test | 48.70 | 6.98 days | 57.39 | 7.58 days | 15.1% |

Mean delivery days by month of purchase (counted with the helper, not part of the script):

```bash
uv run python -c "from orbit.models.delivery.duration import load_delivery_times as l; t = l(); print(t.groupby(t.order_purchase_timestamp.dt.to_period('M'))['delivery_days'].mean().round(2).to_string())"
```

November 2017 15.16, December 15.38, January 2018 14.07, February 16.94, March 16.29; April 11.50, May 11.42; June 9.22, July 8.95, August 7.73 (the test months).

On the test orders the predictions average 13.18 days against 8.62 real: a mean error of +4.56 days, whose square, 20.8, is 43% of the test MSE (the other 27.9 is the spread of the errors). With `promised_days` as a third input: weights 0.0047, 0.1049, 0.2643, test RMSE 6.43 days.

## Part 3: km and miles plus noise

| Noise (miles) | Seed | Method | w_km | w_miles | Together, per km | cond(X) | cond(Xᵀ X) | Test RMSE |
|---|---|---|---|---|---|---|---|---|
| (no miles column) | | solve | 0.00666 | | 0.00666 | 1.3e3 | 1.68e6 | 6.9787 |
| 5 | 1 | solve | 0.00921 | −0.00409 | 0.00666 | 1.53e3 | 2.33e6 | 6.9787 |
| 0.5 | 1 | solve | 0.03210 | −0.04094 | 0.00666 | 2.37e3 | 5.59e6 | 6.9787 |
| 0.05 | 1 | solve | 0.26105 | −0.40939 | 0.00666 | 2.37e4 | 5.59e8 | 6.9787 |
| 0.05 | 2 | solve | −0.34903 | 0.57244 | 0.00666 | 2.36e4 | 5.59e8 | 6.9786 |
| 0.05 | 3 | solve | −0.15908 | 0.26673 | 0.00666 | 2.36e4 | 5.57e8 | 6.9787 |
| 0 (exact copy) | 1 | solve | −0.015 to −0.025 | 0.035 to 0.051 | 0.00666 | about 1e16 | about 2e15 | 6.9787 |
| 0 (exact copy) | 1 | lstsq | 0.00481 | 0.00299 | 0.00666 | about 1e16 | about 2e15 | 6.9787 |

The exact copy with `solve` gave a different pair in each of seven runs (from −0.01537 / 0.03546 to −0.02479 / 0.05061) and never raised an error; `lstsq` gave the same pair every time. The weight of kg stayed 0.1391 to 0.1392 in every row. At about 1e16 the condition numbers are no longer measured exactly (they moved between 5.9e15 and 1.24e16 for X).

## Part 4: what the closed form costs

20,000 rows of random numbers, d columns (Xᵀ X timed as a product with a copied transpose, see the note below):

| d | Xᵀ X | solve | inverse | lstsq | Memory of Xᵀ X |
|---|---|---|---|---|---|
| 10 | 0.33 ms | 0.01 ms | 0.01 ms | 3.1 ms | 0.8 kB |
| 100 | 3.40 ms | 0.28 ms | 0.37 ms | 46.4 ms | 80 kB |
| 500 | 22.6 ms | 6.53 ms | 8.62 ms | 450 ms | 2 MB |
| 1,000 | 64.0 ms | 21.6 ms | 36.3 ms | 1,165 ms | 8 MB |
| 2,000 | 215 ms | 92.9 ms | 193 ms | 3,372 ms | 32 MB |
| 4,000 | 860 ms | 504 ms | 981 ms | (not run) | 128 MB |

Memory of Xᵀ X in float64: 0.8 GB for 10,000 columns, 80 GB for 100,000, 8,000 GB for 1,000,000.

10 columns plus the ones, n rows, the whole fit (Xᵀ X, Xᵀ y, solve): 10,000 rows 0.53 ms; 100,000 rows 4.21 ms; 1,000,000 rows 53.4 ms; 10,000,000 rows 492 ms (X itself: 880 MB).

Note: NumPy's own `x.T @ x` on 20,000 × 500 took 145 ms in three runs, against 22 ms for the same product with a copied transpose (`np.ascontiguousarray(x.T) @ x`) and 206 ms on one thread: for that shape OpenBLAS's routine for Xᵀ X used few threads. At 750 and 1,000 columns both ways took the same time.

## Part 5: solve against the inverse

A made-up symmetric 2,000 × 2,000 matrix with a chosen condition number and a known answer w:

| Condition number | solve | inverse | Inverse slower by | Error in w: solve / inverse | Residual: solve / inverse |
|---|---|---|---|---|---|
| 1e2 | 98.9 ms | 205 ms | 2.2× | 1.1e-14 / 1.5e-14 | 1.1e-15 / 8.7e-15 |
| 1e10 | 96.9 ms | 164 ms | 1.8× | 2.2e-07 / 1.1e-06 | 1.1e-15 / 1.7e-07 |

The errors and residuals were the same in all three runs.
