# Results: One feature, two codes: training-serving skew

Every number on the page of 'One feature, two codes: training-serving skew' comes from the runs
below, made on this server on 2026-12-27: Python 3.12.16, scikit-learn 1.10.0, pandas 3.1.2,
NumPy 2.5.5, FastAPI 0.168.3, Pydantic 2.14.4; 80 logical CPUs, shared with other programs.
No graphics card. Every script only reads the shop's database; nothing is written.

The quality numbers (AUC, Leo's list, ECE) do not change from run to run: the model has no
randomness, and the noise of part 2 has a fixed seed (123). Only the last digits of the
distances move between runs (about 1e-12 km: PostgreSQL averages the map points in a
different order each time), which changes no number below.

## 1. The two codes for one order

```bash
uv run python labs/123-one-feature-two-codes/second_code.py
```

Three runs (median of 2,000 calls each):

| Code | Run 1 | Run 2 | Run 3 | Median |
|---|---|---|---|---|
| training code, `order_features()` | 4.071 ms | 3.949 ms | 4.059 ms | 4.059 ms |
| second code, as a DataFrame | 0.233 ms | 0.238 ms | 0.247 ms | 0.238 ms |
| second code, plain tuples | 0.014 ms | 0.014 ms | 0.014 ms | 0.014 ms |

Both give the order to Recife 2132.351188 km, 2.5 kg, 15 days.

## 2. The damage, the dose, and why

```bash
uv run python labs/123-one-feature-two-codes/measure_damage.py
```

About 15 seconds. Output:

```text
trained on 77,867 orders; exam 18,603 orders, 672 late (3.61%)
raw exam orders checked by the service's schema: 18,603 valid, 0 refused

part 1: the same exam orders, the distance computed in different ways
how the service computes it      differ   typical      AUC  list  moved     ECE  mean p  noticed by: notes | limits | average | rows
the service's path (one code)         0         -   0.7343    76      0  0.0535  0.0896  - | - | - | no
hand-written twin                     0         -   0.7343    76      0  0.0535  0.0896  - | - | - | no
radius 6378.137 km               18,521     0.448   0.7342    76      1  0.0535  0.0897  - | - | - | yes
whole km                         18,521     0.248   0.7343    76      0  0.0535  0.0896  - | - | - | yes
rounded to 50 km                 18,521      12.4   0.7344    78     10  0.0534  0.0896  - | - | - | yes
flat map                         18,521        12   0.7312    72     15  0.0547  0.0908  - | - | - | yes
median map point                 18,521     0.126   0.7341    76      3  0.0535  0.0896  - | - | - | yes
first seller                        138       162   0.7349    77      5  0.0534  0.0895  - | - | - | yes
unknown area = 0 km                  78         -   0.7328    76      0  0.0534  0.0895  - | - | - | yes
miles                            18,521       151   0.7740   149    442  0.0402  0.0745  - | - | distance_km -38% | yes
latitude and longitude swapped   18,521      31.3   0.7525    81    227  0.0469  0.0830  - | - | distance_km -14% | yes
meters                           18,521     4e+05   0.4180     5    928  0.9549  0.9910  18,365 | distance_km | distance_km +99900% | yes
promised days from hours         18,603         1   0.7343    76      0  0.0580  0.0941  - | - | - | yes
(differ: exam orders where an input differs from training, of 18,603; typical: the
 median size of that input's difference where both are known, km or days; list:
 late orders on Leo's list of 930; moved: orders of the list not on the clean list)

part 1b: validation months (trained on 57,317 orders before March 2018, scored on 20,550 orders of March to May, 2077 late; list = the riskiest 1,028; 0 refused)
how the service computes it          AUC  list     ECE  mean p
the service's path (one code)     0.6604   265  0.0352  0.0706
hand-written twin                 0.6604   265  0.0352  0.0706
radius 6378.137 km                0.6604   264  0.0352  0.0707
whole km                          0.6604   265  0.0353  0.0706
rounded to 50 km                  0.6606   267  0.0355  0.0706
flat map                          0.6641   265  0.0348  0.0715
median map point                  0.6604   264  0.0352  0.0706
first seller                      0.6612   265  0.0356  0.0706
unknown area = 0 km               0.6597   265  0.0350  0.0705
miles                             0.6284   248  0.0421  0.0603
latitude and longitude swapped    0.6596   254  0.0373  0.0662
meters                            0.5541   304  0.8873  0.9883
promised days from hours          0.6604   265  0.0332  0.0735

part 2: the served distance multiplied by a factor, or with random noise
change                        AUC  list  moved     ECE  mean p
distance x 0.5             0.7800   153    629  0.0401  0.0706
distance x 0.621371        0.7740   149    442  0.0402  0.0745
distance x 0.9             0.7459    80     50  0.0490  0.0851
distance x 0.99            0.7354    76      3  0.0530  0.0891
distance x 1.0011          0.7342    76      1  0.0535  0.0897
distance x 1.01            0.7331    75      8  0.0540  0.0901
distance x 1.1             0.7227    69     46  0.0583  0.0944
distance x 1.5             0.6802    60    133  0.0813  0.1174
distance x 2               0.6336    54    177  0.1163  0.1524
distance x 10              0.4421    49    299  0.5401  0.5762
distance x 1000            0.4180     5    928  0.9549  0.9910
noise, spread 1 km         0.7343    76      0  0.0535  0.0896
noise, spread 10 km        0.7345    75      7  0.0535  0.0896
noise, spread 50 km        0.7345    75     32  0.0537  0.0898
noise, spread 100 km       0.7336    73     67  0.0541  0.0902
noise, spread 300 km       0.7246    77    243  0.0569  0.0930
noise, spread 1000 km      0.6587    64    650  0.0831  0.1192
promised days -1           0.7343    76      0  0.0580  0.0941
promised days +1           0.7343    76      0  0.0492  0.0853

part 3: what the model learned (fill, scale, weights)
  distance_km    median   443.975   average   608.580   spread   591.793   weight per spread +0.5002   weight per unit +0.000845
  weight_kg      median     0.800   average     2.463   spread     4.907   weight per spread +0.0865   weight per unit +0.017635
  promised_days  median    24.000   average    25.074   spread     8.157   weight per spread -0.4491   weight per unit -0.055059
  starting number (intercept) -2.5965
  the same pipeline fitted on the exam months (diagnosis only): weights per spread distance_km +0.6182, weight_kg +0.1365, promised_days -1.6396

one order (2.5 kg, São Paulo to Recife, promised 15 days), every variant:
  the service path                   2132.35 km   15 days  p = 0.3201
  hand-written twin                  2132.35      15 days  p = 0.3201
  radius 6378.137 km                 2134.74      15 days  p = 0.3206
  whole km                           2132.00      15 days  p = 0.3200
  rounded to 50 km                   2150.00      15 days  p = 0.3234
  flat map                           2164.92      15 days  p = 0.3261
  median map point                   2132.30      15 days  p = 0.3201
  first seller                       2132.35      15 days  p = 0.3201
  unknown area = 0 km                2132.35      15 days  p = 0.3201
  miles                              1324.98      15 days  p = 0.1922
  latitude and longitude swapped     1843.02      15 days  p = 0.2694
  meters                          2132351.19      15 days  p = 1.0000
  promised days from hours           2132.35      14 days  p = 0.3322
```

Notes on reading it:

- "noticed by" lists, for each check, what it would see that the training inputs of the same
  orders do not already show: the service's notes (distances outside 0 to 4,500 km), the
  data rule of 'Tests for machine learning code' (more than 0.01% of orders outside an
  input's physical limits), a dashboard of averages (an input's average off by more than 5%),
  and the consistency check (rows: any order whose served input differs from training's).
- The list of "meters" means little: almost every probability is 1.0 (rounded), so the list
  of the riskiest orders is decided by ties.
- For context, 'Tests for machine learning code' bootstrapped the exam (1,000 exams drawn with
  replacement, seed 0): the 95% range of the AUC is 0.7178 to 0.7509, of Leo's list 60 to 92.

## 3. Over HTTP: nothing crashes

The service of 'A prediction service' with the second code inside (port 8123 here; the page
tells the owner 8120), the champion from its local copy (version 1, the model of the course):

```bash
SKEW=miles uv run uvicorn skewed_service:app --app-dir labs/123-one-feature-two-codes --port 8123
uv run python labs/123-one-feature-two-codes/over_http.py --port 8123
```

| SKEW | Status of the 19 requests | Answers with a note | AUC | Leo's list | ECE | Mean probability |
|---|---|---|---|---|---|---|
| none (the service's own path) | 19 × 200 | 79 | 0.7343 | 76 | 0.0535 | 0.0896 |
| radius 6378.137 km | 19 × 200 | 79 | 0.7342 | 76 | 0.0535 | 0.0897 |
| miles | 19 × 200 | 79 | 0.7740 | 149 | 0.0402 | 0.0745 |
| meters | 19 × 200 | 18,444 | 0.4180 | 5 | 0.9549 | 0.9910 |

## 4. The consistency check on the product

```bash
uv run python -m orbit.serving.delivery_consistency
uv run python -m orbit.serving.delivery_consistency --sample 5000
```

All 96,470 orders, three runs: compared in 4.0, 3.7 and 4.0 s (the whole command, with loading:
8.68, 8.13, 8.57 s); largest distance difference 1.03e-11, 5.29e-12, 1.03e-11 km; weights and
promised days equal; 0 refused; "no skew", exit status 0. The sample of 5,000: 0.2 s,
largest difference 4.6e-12 km, "no skew".

## 5. The tests

```bash
uv run pytest -q tests/test_delivery_consistency.py
```

19 passed in about 5 s (with the database; 17 passed and 2 skipped without it). The guard
fails when a module with a hand-written haversine appears in src/orbit:

```text
E       AssertionError: assert ['serving/fas...h.py:7: asin'] == []
E         Left contains 2 more items, first extra item: 'serving/fast_path.py:3: 6371.0'
1 failed, 18 deselected
```
