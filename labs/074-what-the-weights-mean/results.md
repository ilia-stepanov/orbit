# Results: What the weights mean

Three runs of `read_the_weights.py` on this server on 2026-12-26: 2 × Intel Xeon E5-2698 v4 (40 cores, 80 logical processors), NumPy 2.5.5, pandas 3.1.2, Python 3.12, PostgreSQL 19 with the Olist shop. Other programs shared the server. Every number was the same in every run (the bootstrap of part 3 uses the fixed seed 74); one run took 48 to 51 seconds. The third run is printed in full below. The page reads only from the database; nothing is written.

```bash
uv run python labs/074-what-the-weights-mean/read_the_weights.py     # about a minute
```

The count of part 5 ("every promise a week longer") was also checked in SQL, straight on the database (read only):

```sql
SELECT count(*) AS orders,
       round(100 * avg((order_delivered_customer_date::date > order_estimated_delivery_date::date)::int), 2) AS late_now,
       round(100 * avg((order_delivered_customer_date::date > order_estimated_delivery_date::date + 7)::int), 2) AS late_week_longer
FROM orders
WHERE order_status = 'delivered'
  AND order_delivered_customer_date IS NOT NULL
  AND order_purchase_timestamp < '2018-06-01';
--  orders | late_now | late_week_longer
--   77867 |     7.53 |             3.47
```

## Main numbers

| What | Number |
|---|---|
| odds ratio per 100 km (weight and promise held fixed) | 1.0882 (95% range 1.0830 to 1.0935) |
| odds ratio per kg / per 10 kg | 1.0178 (1.0132 to 1.0225) / 1.1929 |
| odds ratio per promised day / per week | 0.9464 / 0.6798 (0.6579 to 0.7025) |
| odds ratio per spread: distance (591.79 km), weight (4.91 kg), promise (8.16 days) | 1.6493, 1.0904, 0.6378 |
| 200–400 km against 1,000–1,200 km, all orders: real odds ratio / the model's | 1.21 / 1.93 |
| the same, promise of 20 to 25 days only | 2.18 / 1.93 |
| distance alone: odds ratio per 100 km | 1.0494 |
| promise alone: odds ratio per week | 0.9278 |
| every promise a week longer: real late share / the model says | 3.47% / 5.27% (from 7.53%) |
| with the delivery fee added: odds ratio per 10 kg | 1.1929 → 1.1134 |
| per 100 km, first 300 km / 325 to 1,100 km / the straight line | × 1.632 / × 1.070 / × 1.088 |

## The third run, in full

```
0. The four made-up orders: x = 0.5, 1, 1.5, 2 thousand km, late = 0, 1, 0, 1
   model: score = -2.2705 + 1.8164 × x;  odds ratio per thousand km e^w = 6.1494
   at x = 1.0: score (log-odds) -0.4541, probability 0.3884, odds 0.6350, ln(odds) -0.4541
   at x = 2.0: score (log-odds) 1.3623, probability 0.7961, odds 3.9051, ln(odds) 1.3623
   odds at 2 ÷ odds at 1 = 6.1494 (= e^w); per 100 km: e^(w ÷ 10) = 1.1992
   setting             probabilities of what happened     likelihood  -ln(L)/4  log loss
   bias 0, weight 0    [0.5, 0.5, 0.5, 0.5]               0.0625      0.6931    0.6931
   bias -1, weight 1   [0.6225, 0.5, 0.3775, 0.7311]      0.0859      0.6136    0.6136
   trained             [0.7961, 0.3884, 0.3884, 0.7961]   0.0956      0.5869    0.5869

1. The late-delivery model, read
   95 steps; training orders 77,867, late 5,862 (7.53%)
   training averages [608.58, 2.46, 25.07], spreads [591.79, 4.91, 8.16]
   per spread: bias -2.5965, weights [0.5004, 0.0865, -0.4497]
   per unit (Standardizer.to_original_units): bias -1.7721, weights [0.00084552, 0.01763841, -0.05513447]
   per unit (model.weights):                    bias -1.7721, weights [0.00084552, 0.01763841, -0.05513447]
   late share 0.0753: odds 0.0814 (1 late per 12.3 on time), log-odds -2.5082
   average probability over the training orders 0.0753; probability of the average order sigmoid(scaled bias) = 0.0694; at 0 km, 0 kg, 0 days sigmoid(bias) = 0.1453
   change                 weight × change   odds ratio   in words
   +100 km               +0.0846           1.0882       odds +8.8%
   +1,000 km             +0.8455           2.3292       odds +132.9%
   +1 kg                 +0.0176           1.0178       odds +1.8%
   +10 kg                +0.1764           1.1929       odds +19.3%
   +1 promised day       -0.0551           0.9464       odds -5.4%
   +7 promised days      -0.3859           0.6798       odds -32.0%
   +1 spread of distance_km    (591.79): weight +0.5004, odds ratio 1.6493
   +1 spread of weight_kg      (4.91): weight +0.0865, odds ratio 1.0904
   +1 spread of promised_days  (8.16): weight -0.4497, odds ratio 0.6378
   one odds ratio (+100 km, × 1.0882) on different starting probabilities:
      0.0200 → 0.0217  (+0.17 points, × 1.0863)
      0.0753 → 0.0814  (+0.61 points, × 1.0810)
      0.2000 → 0.2139  (+1.39 points, × 1.0694)
      0.5000 → 0.5211  (+2.11 points, × 1.0423)
   the average order (609 km, 2.46 kg, 25.1 days): p = 0.0694; 100 km farther: 0.0750

2. Check against the data: two distance bands, 200-400 km and 1,000-1,200 km
   all orders: near 16,464 orders, 7.57% late, avg 318 km, 24.6 days | far 2,579, 9.00% late, avg 1094 km, 30.3 days
      real odds ratio far/near 1.21; three-input model e^(w × 777 km) = 1.93; distance-only model e^(0.00048246 × 777) = 1.45; model's average p: near 5.95%, far 8.12%
   promise of 20-25 days only: near 8,404 orders, 7.33% late, avg 318 km, 22.4 days | far 470, 14.68% late, avg 1093 km, 23.3 days
      real odds ratio far/near 2.18; three-input model e^(w × 775 km) = 1.93; distance-only model e^(0.00048246 × 775) = 1.45; model's average p: near 6.37%, far 11.10%

3. How sure: standard errors from the Hessian, checked by the bootstrap
   average p(1 - p) 0.0684; Hessian diagonal [5323.0, 8452.0, 7700.3, 4491.3]
   standard errors per spread: bias 0.0146, weights [0.0145, 0.0114, 0.0195]
   one-input rough guess 1 ÷ √(n × average p(1 - p)) = 0.0137 per spread
   input           weight per unit   se (Hessian)   se (100 bootstraps)   95% range of the odds ratio
   distance_km     +0.00084552       0.00002447     0.00002728            per 100 km: 1.0882 (1.0830 to 1.0935)
   weight_kg       +0.01763841       0.00233227     0.00227102            per kg: 1.0178 (1.0132 to 1.0225)
   promised_days   -0.05513447       0.00239330     0.00249210            per week: 0.6798 (0.6579 to 0.7025)

4. Correlated inputs: add the delivery fee
   orders without a fee: 0; average fee 22.29 reais
   correlation of the fee with km, kg, days: [0.314, 0.654, 0.251]
   without the fee: per km 0.00084552, per kg 0.017638, per day -0.055134
   with the fee:    per km 0.00082284, per kg 0.010743, per day -0.055530, per real of fee 0.002280
   odds ratio per 10 kg: 1.1929 → 1.1134; per 10 reais of fee: 1.0231
   training log loss 0.259476 → 0.259426; probabilities differ by 0.0012 on average

5. Confounding: the promise and the distance
   correlation of distance and promised days: 0.532
   distance alone: per km 0.00048246 → per 100 km × 1.0494; with kg and days: × 1.0882
   promise alone:  per day -0.010710 → per week × 0.9278; with km and kg: × 0.6798
   tenth of the distance     late share   average promise (days)
   (-0.001, 39.354]          3.40%       16.5
   (39.354, 130.224]         4.43%       18.2
   (130.224, 290.667]        5.59%       22.7
   (290.667, 353.764]        7.97%       24.6
   (353.764, 443.975]        7.44%       25.2
   (443.975, 537.022]        7.75%       25.6
   (537.022, 700.618]        8.82%       26.7
   (700.618, 879.851]        7.73%       27.7
   (879.851, 1460.368]       8.81%       30.1
   (1460.368, 5338.62]       13.34%       33.4
   promise (days)   orders   late share   average km
   (0, 15]           7,930   4.91%       64
   (15, 21]         17,366   8.86%       305
   (21, 28]         30,663   8.37%       609
   (28, 35]         15,218   7.08%       987
   (35, 200]         6,690   4.35%       1181
   orders 300-500 km, by third of the promise: orders, late share, real delivery days
   (7.999, 22.0]     7,384   10.58%   12.05
   (22.0, 26.0]      6,230   6.45%   12.82
   (26.0, 141.0]     6,027   5.61%   15.38
   every promise longer by k days (deliveries unchanged): real late share | the model says
   +0   7.53% (odds × 1.0000) | 7.53%
   +1   6.65% (odds × 0.8750) | 7.16%
   +3   5.51% (odds × 0.7162) | 6.47%
   +7   3.47% (odds × 0.4416) | 5.27%
   +14  1.70% (odds × 0.2118) | 3.66%
   correlation of promised days with the purchase date: -0.156; with the purchase date as a 4th input: per day of promise -0.046200 (per week × 0.7237), per km 0.00080868, per calendar day +0.002854

6. Scale: which input matters most?
   |weight| per unit:   {'distance_km': 0.000846, 'weight_kg': 0.017638, 'promised_days': 0.055134}
   |weight| per spread: {'distance_km': 0.5004, 'weight_kg': 0.0865, 'promised_days': 0.4497}
   order by unit:   ['promised_days', 'weight_kg', 'distance_km']
   order by spread: ['distance_km', 'promised_days', 'weight_kg']
   the distance in thousands of km instead of km: weight 0.8455 (the same model, 1,000 times the number)

7. Non-linearity: one column per tenth of the distance (with kg and days)
   625 steps; training log loss 0.256282 (straight line 0.259476)
   band (km)            avg km   late share   bands: log-odds vs nearest | line
         0-39             18   3.40%        +0.000 (× 1.00)            | +0.000 (× 1.00)
        39-130            81   4.43%        +0.385 (× 1.47)            | +0.053 (× 1.05)
       130-291           210   5.59%        +0.958 (× 2.61)            | +0.162 (× 1.18)
       291-354           325   7.96%        +1.501 (× 4.49)            | +0.259 (× 1.30)
       354-444           394   7.35%        +1.461 (× 4.31)            | +0.318 (× 1.37)
       444-537           487   7.83%        +1.562 (× 4.77)            | +0.396 (× 1.49)
       537-701           610   8.82%        +1.785 (× 5.96)            | +0.500 (× 1.65)
       701-880           796   7.73%        +1.714 (× 5.55)            | +0.658 (× 1.93)
       880-1460         1096   8.81%        +2.027 (× 7.59)            | +0.911 (× 2.49)
      1460-5339         2065   13.34%        +2.722 (× 15.21)            | +1.731 (× 5.64)
   per 100 km from band 1 to band 4: × 1.632; from band 4 to band 9: × 1.070; the line everywhere: × 1.088
```
