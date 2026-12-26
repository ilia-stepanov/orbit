# Results: Likelihood and priors

Three runs of `likelihood_and_priors.py` on this server on 2026-12-26: 2 × Intel Xeon E5-2698 v4 (40 cores, 80 logical processors), NumPy 2.5.5 with OpenBLAS (up to 64 threads), SciPy 1.18.1, scikit-learn 1.10.0, Python 3.12, PostgreSQL 19 with the Olist shop. Other programs shared the server. Every number other than a time was the same in all three runs (the coin flips and the draws of orders come from fixed seeds). Every time is a median of 5 timings inside one run (`time_call()` of `src/scratch/complexity/measure.py`); the page gives the median of the three runs.

```bash
uv run python labs/076-likelihood-and-priors/likelihood_and_priors.py     # about five seconds
uv run pytest tests/test_scratch_linear_likelihood.py                     # 36 passed
```

## Times (77,453 training orders, km, kg and promised days, standardized)

| What | Run 1 | Run 2 | Run 3 | Median |
|---|---|---|---|---|
| MAP with τ = 1 by gradient descent on −ln(posterior), `linear_map()` (54 steps) | 31.2 ms | 31.4 ms | 31.3 ms | **31.3 ms** |
| MAP with τ = 0.1022 (λ = 0.1), `linear_map()` (46 steps) | 27.1 ms | 26.8 ms | 26.7 ms | **26.8 ms** |

## Run 1, in full

```
0. A coin flipped three times: heads, heads, heads
   chance p   likelihood p³   log-likelihood 3 ln p
        0.5           0.125                 -2.0794
        0.8           0.512                 -0.6694
        0.9           0.729                 -0.3161
        1.0           1.000                  0.0000
   MLE = heads ÷ flips = 3 ÷ 3 = 1.0: 'it always lands heads'
   prior          MAP    posterior mean   posterior sd
   Beta(1, 1)       1.000            0.800          0.163
   Beta(2, 2)       0.800            0.714          0.160
   Beta(5, 5)       0.636            0.615          0.130
   Beta(50, 50)     0.515            0.515          0.049

1. The three heads, then a fair computer coin flips on (seed 76); prior Beta(5, 5)
    flips   heads     MLE     MAP    mean      sd   MAP − MLE
        3       3   1.000   0.636   0.615   0.130      -0.364
       30      16   0.533   0.526   0.525   0.078      -0.007
      300     146   0.487   0.487   0.487   0.028      +0.000
    3,000   1,501   0.500   0.500   0.500   0.009      -0.000

2. 10,000 sequences for each number of flips (seed 76): average |estimate − truth|
   true chance of heads 0.5
    flips      MLE      MAP     mean   MLE says 0 or 1
        3   0.2491   0.0679   0.0575             24.7%
       10   0.1223   0.0680   0.0612              0.2%
       30   0.0721   0.0569   0.0541              0.0%
      300   0.0232   0.0226   0.0225              0.0%
    3,000   0.0072   0.0072   0.0072              0.0%
   true chance of heads 0.8
    flips      MLE      MAP     mean   MLE says 0 or 1
        3   0.2036   0.2181   0.2307             51.7%
       10   0.0959   0.1344   0.1509             10.6%
       30   0.0573   0.0699   0.0777              0.1%
      300   0.0184   0.0189   0.0193              0.0%
    3,000   0.0058   0.0058   0.0059              0.0%

3. Orbit's sellers: the late share of each seller (all 96,470 delivered orders)
   sellers 2,970; shop late share 0.0677; prior Beta(1.35, 18.65) (20 orders' worth)
   sellers with at most 3 orders: 1,052; of them never late: 931, always late: 51
   1,696 sellers tie at the best MLE, late share 0; 931 of them have at most 3 orders
   ten 'most punctual' sellers by MLE: orders (late)
      3 (0), 1 (0), 1 (0), 1 (0), 2 (0), 1 (0), 1 (0), 3 (0), 23 (0), 11 (0)
      late share by MLE:       0.000, 0.000, 0.000, 0.000, 0.000, 0.000, 0.000, 0.000, 0.000, 0.000
      by posterior mean:        0.059, 0.065, 0.065, 0.065, 0.062, 0.065, 0.065, 0.059, 0.032, 0.044
   ten 'most punctual' sellers by posterior mean: orders (late)
      112 (0), 91 (0), 90 (0), 86 (0), 234 (2), 136 (1), 133 (1), 65 (0), 65 (0), 63 (0)
      late share by MLE:       0.000, 0.000, 0.000, 0.000, 0.009, 0.007, 0.008, 0.000, 0.000, 0.000
      by posterior mean:        0.010, 0.012, 0.012, 0.013, 0.013, 0.015, 0.015, 0.016, 0.016, 0.016
   one order, on time: MLE 0.000, posterior mean 0.065; 112 orders, none late: posterior mean 0.010

4. The delivery line on km, kg, promised days (standardized), 77,453 training orders
   least squares, weights per spread: 2.8011, 0.5145, 2.1584; bias 13.4885
   σ by maximum likelihood = RMSE of the errors = 8.9943 days
   σ (days)   Gaussian log-likelihood of the errors
     6.0000       -296,976.0
     8.0000       -281,184.7
     8.9943       -280,033.6
    10.0000       -280,845.4
    12.0000       -285,394.1

5. MAP with a bell-curve belief τ = ridge with λ = σ² ÷ (n τ²)
   τ = 1.0000: λ = 0.001044, scikit-learn alpha = σ²/τ² = 80.90
      MAP by gradient descent: 2.798615, 0.513994, 2.157490; bias 13.488511; 54 steps, 31.2 ms (median of 5)
      Ridge (ours):             2.798615, 0.513994, 2.157490
      largest difference: ours 1.5e-09, scikit-learn 1.5e-09
   τ = 0.1022: λ = 0.100000, scikit-learn alpha = σ²/τ² = 7,745.30
      MAP by gradient descent: 2.590307, 0.472119, 2.067141; bias 13.488511; 46 steps, 27.1 ms (median of 5)
      Ridge (ours):             2.590307, 0.472119, 2.067141
      largest difference: ours 1.2e-09, scikit-learn 1.2e-09

6. One belief, τ = 1 day per spread, on more and more orders (50 draws, seed 76)
    orders          λ   km weight MLE   km weight MAP   largest |MAP − MLE|
        30    2.69658          2.8606          0.8533                2.5926
       300    0.26966          2.6002          2.1214                0.5780
     3,000    0.02697          2.8475          2.7843                0.0625
    77,453    0.00104          2.8011          2.7986                0.0024
```
