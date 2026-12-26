# Results: Losses: how a model is punished

Runs of the lab on this server on 2026-12-26: 2 × Intel Xeon E5-2698 v4, Python 3.12.16, NumPy 2.5.5, pandas 3.1.2, scikit-learn 1.10.0, SciPy 1.18.1, PostgreSQL 19 with the Olist shop (read only). The whole lab ran three times; apart from the times in brackets, all three printed exactly the same output (parts 0 and 1 use fixed seeds, parts 2 and 3 have no randomness). A whole run took 98.1, 94.9 and 98.5 s (median 98.1 s); `made-up` alone took 32.1 s. The server is shared with other jobs, so every time below moves with its load.

```bash
uv run python labs/072-losses-how-a-model-is-punished/losses.py            # all parts, about 100 s
uv run python labs/072-losses-how-a-model-is-punished/losses.py made-up    # parts 0-1, no database, about 30 s
uv run python labs/072-losses-how-a-model-is-punished/losses.py shop       # parts 2-3, the delivery data, about 70 s
uv run python labs/072-losses-how-a-model-is-punished/losses.py solvers    # scikit-learn's default solver, about 3 min
uv run pytest tests/test_lab_072_losses.py                                 # 16 passed, about 4 s
```

Every line is found by gradient descent on standardized columns (`Standardizer` of `src/scratch/linear/linear_regression_gd.py`, `gradient_descent()` of `src/scratch/numbers/gradient_descent.py`). Smooth losses (MSE, Huber) start at η = 0.5; losses with a corner (MAE, quantile) start at η = 2.0 and halve η after every round of 500 steps that does not reach flat ground, for at most 16 rounds (8,000 steps). Residual = truth − prediction.

## Part 0: one number for the ten fees of 'Gradient descent by hand'

Fees 13.08 (seven times), 20.02 (twice), 24.98. Best c on a grid of steps of 0.001:

| Loss | Ten fees | With a fee of 200 added |
|---|---|---|
| MSE | 15.658 (the mean) | 32.416 |
| MAE | 13.080 (the median) | 13.080 |
| Huber δ = 1 | 13.509 | 13.651 |
| Huber δ = 5 | 15.178 | 15.733 |
| quantile τ = 0.9 | 20.020 (first of the equally good range 20.02 to 24.98) | 24.980 |

## Part 1: made-up data (seed 72; 100 points y = 2 + 0.5 x + noise of spread 1, x from 0 to 10; 5 wild points at x = 8 to 10, 30 above the truth)

| Loss | Bias | Slope | Clean RMSE | Off the truth | Steps |
|---|---|---|---|---|---|
| truth | 2.000 | 0.500 | 1.033 | 0 | |
| MSE | 0.371 | 1.081 | 2.476 | 2.153 | 1 |
| MAE | 2.171 | 0.480 | 1.032 | 0.091 | 8,000 |
| Huber δ = 1 | 2.154 | 0.482 | 1.032 | 0.082 | 42 |

Closed formula on all points: 0.371 + 1.081 x (the MSE line); on the clean points only: 2.176 + 0.462 x.

Huber's δ: slope 0.475, 0.481, 0.482, 0.487, 0.505, 0.579, 0.696, 0.930, 1.081 and clean RMSE 1.031, 1.031, 1.032, 1.034, 1.041, 1.112, 1.333, 1.987, 2.476 for δ = 0.1, 0.5, 1, 1.345, 2, 5, 10, 20, 40; rows on the square part 10%, 46%, 73%, 76%, 88%, 95%, 95%, 95%, 100%.

200 datasets (seeds 1000 to 1199), each loss fitted with and without the wild points (150 steps per round, 12 rounds: on the seed-72 data and three others the slopes moved by less than 0.00001 against the full walk):

| Loss | Clean: average slope | Clean: spread | Spread ÷ MSE's | Wild: average slope | Wild: spread |
|---|---|---|---|---|---|
| MSE | 0.4994 | 0.0336 | 1.00 | 1.1305 | 0.0767 |
| Huber δ = 1.345 | 0.4996 | 0.0344 | 1.02 | 0.5396 | 0.0339 |
| Huber δ = 1 | 0.4999 | 0.0351 | 1.04 | 0.5358 | 0.0344 |
| MAE | 0.5014 | 0.0411 | 1.22 | 0.5310 | 0.0397 |

scikit-learn on the seed-72 data:

- `HuberRegressor(epsilon=1.35, alpha=0, max_iter=1000, tol=1e-10)`: scale 0.5769, bias 2.152305, slope 0.480781. Ours with δ = 1.35 × 0.5769 = 0.7788: 2.152306, 0.480781 (largest difference 4.8e-7).
- `SGDRegressor(loss="huber", epsilon=1, penalty=None, max_iter=1000, tol=1e-6, random_state=0)` on the standardized column: bias 2.154, slope 0.482; ours with δ = 1: 2.154, 0.482.

## Part 2: the delivery line (77,453 training orders, 18,525 test orders; inputs km and kg)

Training days: mean 13.49, median 11.18. Test days: mean 8.62, median 7.35. "Below" = share of orders that took no longer than the prediction.

| Line | Bias | Per km | Per kg | Steps | Train RMSE | Train MAE | Avg prediction | Below (train) | Test RMSE | Test MAE | Below (test) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| training mean | 13.489 | | | | 10.012 | 6.739 | 13.49 | 62.1% | 7.576 | 6.446 | 86.7% |
| training median | 11.178 | | | | 10.276 | 6.462 | 11.18 | 50.0% | 6.344 | 4.944 | 77.8% |
| MSE | 9.085 | 0.006664 | 0.1391 | 4 | 9.176 | 5.891 | 13.49 | 63.2% | 6.979 | 5.816 | 88.4% |
| Huber δ = 20 | 8.849 | 0.006405 | 0.1259 | 26 | 9.188 | 5.796 | 13.06 | 60.9% | 6.689 | 5.506 | 87.2% |
| Huber δ = 5 | 7.496 | 0.006578 | 0.1165 | 63 | 9.333 | 5.612 | 11.79 | 53.0% | 6.004 | 4.620 | 82.2% |
| Huber δ = 1 | 6.912 | 0.006893 | 0.1228 | 285 | 9.409 | 5.597 | 11.42 | 50.2% | 5.869 | 4.381 | 80.0% |
| MAE | 6.874 | 0.006903 | 0.1228 | 8,000 | 9.416 | 5.597 | 11.38 | 50.0% | 5.857 | 4.362 | 79.7% |

Closed formula (the MSE reference): 9.085, 0.006664, 0.1391.

Inside the training period (learn on the 70,737 orders before May 2018, score the 6,716 of May; May mean 11.42, median 9.14): MSE RMSE 7.257, MAE 5.655, average prediction 13.30; Huber δ = 5: 7.009, 5.077, 11.56; MAE line: 7.011, 4.963, 11.15.

## Part 3: quantile regression

| Line | Bias | Per km | Per kg | Training coverage | Test coverage | Average test prediction |
|---|---|---|---|---|---|---|
| P50 | 6.874 | 0.006903 | 0.1228 | 50.0% | 79.7% | 11.07 |
| P90 | 15.677 | 0.010769 | 0.2969 | 90.0% | 98.1% | 22.45 |
| P90, learned on May 2018 only (6,716 orders) | 14.358 | 0.009092 | 0.2624 | | 97.3% | 20.10 |
| P90 with promised_days (0.4745 per promised day) | 5.643 | 0.007662 | 0.1657 | 90.0% | 97.4% | 20.54 |

- P90 of the training days as one number: 24.54 days, covering 98.1% of the test orders. The test orders' own 90% point: 14.92 days.
- The shop's promise: training average 25.07 days, kept for 92.5% of the orders (arrived on or before the promised day); test 21.43 days, 96.4%. The P90 line is earlier than the promised day for 39.9% of the test orders. P90 line average: 22.97 days on the training orders.
- Mean quantile (pinball) loss on the test orders, τ = 0.9: 1.545 with km and kg, 1.379 with the promised days added.
- Coverage by tenth of the distance, training orders: P90 line 96, 94, 90, 87, 87, 87, 87, 89, 90, 93%; MSE line + 9.46 days (the 90% point of its training residuals) 97, 96, 92, 89, 89, 88, 87, 89, 87, 87%. Test orders: P90 line 99, 97, 98, 98, 98, 98, 98, 98, 98, 99%; MSE line + 9.46: 99, 98, 99, 98, 98, 98, 98, 98, 98, 97%. May-only P90 on the test orders: 98, 97, 98, 97, 97, 97, 98, 97, 97, 97%.
- Test coverage by month (all-months P90 / May-only P90): June 97.9% / 96.9%, July 97.3% / 96.4%, August 99.1% / 98.5%.

Other quantiles (practice step 4 of the page, the command is on the page): P10 3.056 + 0.004457 km + 0.0440 kg, coverage 10.0% train, 24.7% test; P75 10.489 + 0.008613 km + 0.2037 kg, 75.0%, 93.5%; P95 20.843 + 0.011904 km + 0.3651 kg, 95.0%, 99.2%.

### Check with scikit-learn's QuantileRegressor (alpha=0)

`QuantileRegressor(quantile=τ, alpha=0, solver="highs-ipm")` on the same 77,453 training orders, in all three runs:

| τ | scikit-learn bias, per km, per kg | Ours | Mean pinball loss, ours and scikit-learn | Relative difference |
|---|---|---|---|---|
| 0.5 | 6.8741, 0.006903, 0.1228 | 6.8741, 0.006903, 0.1228 | 2.79868637 | 5.6e-15 |
| 0.9 | 15.6766, 0.010769, 0.2969 | 15.6766, 0.010769, 0.2969 | 1.95100272 | 9.4e-15 |

Defaults of `QuantileRegressor` in scikit-learn 1.10 (from `help()` and `inspect.signature`): `quantile=0.5, alpha=1.0, fit_intercept=True, solver='highs', solver_options=None`. `alpha=1.0` adds an L1 price on the weights, so `alpha=0` is needed for the plain quantile line.

Times (seconds) for the P90 line:

| Run | Our walk (8,000 steps) | `solver="highs-ipm"` | `solver="highs"` (default) |
|---|---|---|---|
| full run 1 | 8.9 | 8.4 | |
| full run 2 | 8.7 | 8.2 | |
| full run 3 | 8.7 | 9.1 | |
| `solvers` run 1 | 8.3 | 10.8 | 172.2 |
| `solvers` run 2 (busy server) | 19.0 | 19.7 | 340.9 |
| `solvers` run 3 | 9.7 | 9.5 | 175.2 |
| median of the `solvers` runs | 9.7 | 10.8 | 175.2 |

The P50 line took 15.0, 14.8 and 15.1 s with `"highs-ipm"`, and our walk 12.8, 12.5 and 12.7 s. A first trial outside the lab (the same call) timed `solver="highs-ds"`, HiGHS's simplex method, at 151.1 s for the P90 line, and `"highs-ipm"` at 9.1 s, the same line both times.
