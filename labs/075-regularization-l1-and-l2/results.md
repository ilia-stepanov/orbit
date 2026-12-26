# Results: Regularization: L1 and L2

Three runs of `price_on_weights.py` on this server on 2026-12-26: 2 × Intel Xeon E5-2698 v4 (40 cores, 80 logical processors), NumPy 2.5.5, SciPy 1.18.1, scikit-learn 1.10.0, Python 3.12, PostgreSQL 19 with the Olist shop. Other programs shared the server. Every number other than a time was the same in all three runs (the noise columns come from fixed seeds). Every time is a median of 5 timings inside one run (`time_call()` of `src/scratch/complexity/measure.py`); the page gives the median of the three runs.

```bash
uv run python labs/075-regularization-l1-and-l2/price_on_weights.py     # about a minute
uv run pytest tests/test_scratch_linear_regularization.py
```

## Times (77,453 training orders, 9 columns)

| What | Run 1 | Run 2 | Run 3 | Median |
|---|---|---|---|---|
| ridge λ = 0.1 by its formula (`Ridge(0.1)`) | 21.4 ms | 21.4 ms | 23.2 ms | **21.4 ms** |
| ridge λ = 0.1 by gradient descent, η = 0.4 (2,013 steps) | 1,401 ms | 1,373 ms | 1,600 ms | **1,401 ms** |
| ridge λ = 0.1 by coordinate descent (113 sweeps) | 509 ms | 407 ms | 427 ms | **427 ms** |
| lasso λ = 0.3, ours, coordinate descent (21 sweeps) | 54.3 ms | 53.7 ms | 62.9 ms | **54.3 ms** |
| lasso λ = 0.3, scikit-learn `Lasso(alpha=0.15)` on the standardized columns | 7.8 ms | 8.6 ms | 8.5 ms | **8.5 ms** |
| lasso path, 9 prices from 10 to 0.001, ours | 436 ms | 411 ms | 402 ms | **411 ms** |

## A fourth run, in full

After the three runs, part 9 was changed to train the plain yes/no model exactly as 'Logistic regression by hand' does (standardized inputs), so that its weight after 10,000 steps is that page's 33.17; before the change it printed 24.77, the same walk on unstandardized inputs. The fourth run below printed every other number exactly as the first three; its times are not in the table above.

```
0. The three orders of 'Linear regression in one formula': x = 1, 2, 3, y = 8, 12, 13
   plain line: bias 6.000, weight 2.500
   ridge λ = 1/3 (n λ = 1): bias 7.667, weight 1.667
   lasso λ = 1.000: bias 7.500, weight 1.750
   lasso λ = 3.000: bias 10.500, weight 0.250
   lasso λ = 3.333: bias 11.000, weight 0.000
   lasso λ = 4.000: bias 11.000, weight 0.000
   lambda_max 3.3333
   soft_threshold(0.3, 0.1) = 0.20
   soft_threshold(-0.3, 0.1) = -0.20
   soft_threshold(0.06, 0.1) = 0.00

1. The data: nine inputs for each delivered order
   training 77,453 orders (before 1 June 2018), test 18,525
   inside training: training part 70,737 (before 1 May), May 6,716
   spread         km    miles       kg promised   noise1   noise2   noise3   noise4   noise5
              593.21   368.60     4.91     8.17     1.00     1.00     1.00     1.01     1.01
   correlation of km and miles: 0.999999990860

2. The plain line on the nine standardized columns: weights per spread (days)
                 km    miles       kg promised   noise1   noise2   noise3   noise4   noise5
            107.782 -104.981    0.515    2.159    0.022   -0.041    0.041    0.018    0.046

3. The regularization path on all 77,453 training orders: weights per spread
   lambda_max (every lasso weight is 0 at or above it): 7.8944
   lasso (L1)
        λ        km    miles       kg promised   noise1   noise2   noise3   noise4   noise5   zeros
     10.0     0.000    0.000    0.000    0.000    0.000    0.000    0.000    0.000    0.000       9
      3.0     1.788    0.000    0.000    1.236    0.000    0.000    0.000    0.000    0.000       7
      1.0     2.443    0.000    0.031    1.885    0.000    0.000    0.000    0.000    0.000       6
      0.3     2.694    0.000    0.370    2.076    0.000    0.000    0.000    0.000    0.000       6
      0.1     2.765    0.000    0.466    2.131    0.000    0.000    0.000    0.000    0.000       6
     0.03     2.790    0.000    0.500    2.150    0.007   -0.026    0.026    0.003    0.031       1
     0.01     2.797    0.000    0.510    2.156    0.017   -0.036    0.036    0.013    0.041       1
    0.003     2.800    0.000    0.513    2.158    0.020   -0.039    0.039    0.017    0.045       1
    0.001     2.800    0.000    0.514    2.158    0.021   -0.040    0.040    0.018    0.045       1
   ridge (L2)
        λ        km    miles       kg promised   noise1   noise2   noise3   noise4   noise5   zeros
     10.0     0.315    0.315    0.057    0.304    0.001   -0.005    0.002    0.000    0.006       0
      3.0     0.712    0.712    0.152    0.730    0.003   -0.012    0.007    0.002    0.015       0
      1.0     1.094    1.094    0.288    1.251    0.008   -0.022    0.017    0.006    0.026       0
      0.3     1.315    1.315    0.419    1.736    0.015   -0.033    0.029    0.012    0.037       0
      0.1     1.377    1.377    0.479    1.987    0.019   -0.038    0.036    0.015    0.043       0
     0.03     1.394    1.394    0.504    2.103    0.021   -0.040    0.039    0.017    0.045       0
     0.01     1.399    1.398    0.511    2.140    0.022   -0.041    0.040    0.018    0.046       0
    0.003     1.400    1.399    0.514    2.153    0.022   -0.041    0.041    0.018    0.046       0
    0.001     1.401    1.399    0.514    2.157    0.022   -0.041    0.041    0.018    0.046       0
        0   107.782 -104.981    0.515    2.159    0.022   -0.041    0.041    0.018    0.046   (the plain line)

4. Exact zeros: the lasso at λ = 0.3, the five noise columns
   (8 columns: the miles column left out, so that both walks can reach the same line)
   coordinate descent (soft threshold):  [0.0, 0.0, 0.0, 0.0, 0.0]
      km 2.6936, exact zeros: 5 of 8
   plain gradient descent, η = 0.1, 2,000 steps (η × λ = 0.030):  [-0.00289, 0.01525, 0.03604, -0.01093, -0.01231]
      km 2.6934, exact zeros: 0 of 8, largest noise weight 0.03604
   plain gradient descent, η = 0.01, 2,000 steps (η × λ = 0.003):  [0.00139, -0.00079, -0.00079, -0.00085, 0.00378]
      km 2.6935, exact zeros: 0 of 8, largest noise weight 0.00378

5. Choosing λ by time: learn on the orders before May 2018, score on May
   May RMSE (days)
        λ     10.0     3.0     1.0     0.3     0.1    0.03    0.01   0.003   0.001     0.0
   lasso    8.3342  7.2301  7.0527  7.0340  7.0362  7.0383  7.0389  7.0392  7.0392  7.0392   best λ 0.3
   ridge    7.9041  7.4546  7.1409  7.0367  7.0306  7.0354  7.0379  7.0388  7.0391  7.0392   best λ 0.1
   then refit on all training orders with the chosen λ, and the test, once:
   plain line           test RMSE 6.4264
   lasso λ = 0.3      test RMSE 6.4094   switched off: ['miles', 'noise1', 'noise2', 'noise3', 'noise4', 'noise5']
      per spread    2.694   0.000   0.370   2.076   0.000   0.000   0.000   0.000   0.000
   ridge λ = 0.1      test RMSE 6.4120   switched off: []
      per spread    1.377   1.377   0.479   1.987   0.019  -0.038   0.036   0.015   0.043

6. AIC and BIC along the lasso path (all training orders; lower is better)
   n = 77,453; one more weight costs 2 in AIC and ln(n) = 11.26 in BIC
        λ   weights≠0        AIC          BIC
     10.0           0     356879.8     356889.0
      3.0           2     343273.7     343301.5
      1.0           3     340805.1     340842.1
      0.3           3     340321.1     340358.2
      0.1           3     340278.4     340315.5
     0.03           8     340278.6     340362.0
     0.01           8     340277.3     340360.6
    0.003           8     340277.1     340360.4
    0.001           8     340277.1     340360.4
      0.0           9     340278.9     340371.5
   lowest AIC at λ = 0.001, lowest BIC at λ = 0.1

7. Few rows: lines learned from a few random orders of the training part, scored on May
   (8 columns: the miles column left out; median May RMSE of 50 draws, seed 7)
   orders     λ     10.0     3.0     1.0     0.3     0.1    0.03    0.01   0.003   0.001     0.0
       30 lasso    8.133   7.680   8.001   8.348   8.577   8.666   8.700   8.713   8.716   8.718
      100 lasso    8.304   7.374   7.301   7.496   7.588   7.616   7.625   7.628   7.629   7.629
     1000 lasso    8.319   7.198   7.041   7.038   7.053   7.062   7.064   7.065   7.065   7.065
   always the training part's average: May RMSE 8.334

8. The elastic net with the near-copies, and the times (77,453 orders, 9 columns)
   elastic net l1 = l2 = 0.15, at most    100 sweeps, used 78:
      per spread    1.337   1.337   0.399   1.878   0.000   0.000   0.000   0.000   0.000
   elastic net l1 = l2 = 0.15, at most  10000 sweeps, used 78:
      per spread    1.337   1.337   0.399   1.878   0.000   0.000   0.000   0.000   0.000
   lasso λ = 0.15, for comparison:
      per spread    2.747   0.000   0.442   2.117   0.000   0.000   0.000   0.000   0.000
   scikit-learn ElasticNet: km 1.337, miles 1.337, 28 rounds, warnings: 0
   times, median of 5 (64 threads of OpenBLAS; a shared server)
   ridge λ = 0.1, formula                                21.4 ms
   ridge λ = 0.1, gradient descent η = 0.4             1318.4 ms
   ridge λ = 0.1, coordinate descent                    525.8 ms
   lasso λ = 0.3, ours (coordinate descent)              62.7 ms
   lasso λ = 0.3, scikit-learn Lasso(alpha=0.15)          7.0 ms
   lasso path, 9 prices, ours                           479.8 ms
   ridge by gradient descent took 2013 steps, by coordinate descent 113 sweeps; the lasso 21 sweeps

9. Yes or no: four orders that a line separates perfectly (late = 0, 0, 1, 1)
   no price, 10,000 steps: weight 33.17 per thousand km, still growing
   with an L2 price on the weight per thousand km (inputs not standardized):
   L2 price 0.1   : weight   0.907 after    222 steps (scikit-learn alpha = 0.800:   0.907)
   L2 price 0.01  : weight   3.326 after   1047 steps (scikit-learn alpha = 0.080:   3.326)
   L2 price 0.001 : weight   7.971 after   7042 steps (scikit-learn alpha = 0.008:   7.971)
```
