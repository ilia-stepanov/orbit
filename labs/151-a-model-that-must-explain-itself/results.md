# Results: A model that must explain itself

Every number on the page 'A model that must explain itself' comes from the three scripts of this folder, run on our server (DGX-1, 80 logical processors shared with other programs; lightgbm 4.7.0, shap 0.54.1, scikit-learn 1.10.0, pandas 3.1.2, numpy 2.5.5). Below is what each printed, with the command that reproduces it. Every random step has a fixed seed and LightGBM runs with `deterministic=True`, so a second run prints the same numbers, except the timings of `scorecard_lab.py` part 7: four runs of the script gave a scorecard fit of 39.8 to 50.4 ms and a black-box fit of 270.5 to 347.6 ms (the page quotes the last run, printed below), because other programs share the processors.

The data: OpenML dataset 42477, "default-of-credit-card-clients" (the UCI set "Default of credit card clients" by I-Cheng Yeh, DOI 10.24432/C55S3H, license CC BY 4.0 on UCI, "CC0" on OpenML), 30,000 rows, 25 columns, 1,825,587 bytes, downloaded once without an account (the command is at the top of `credit_data.py`). The file is read with pandas and never run. Nothing is written anywhere; no database and no graphics card are used.

The exam (6,000 clients) was scored once, in `scorecard_lab.py` part 6, after every model, setting and cut-off had been fixed on the validation clients. `reasons.py` and `fairness.py` read the same exam clients to study the reasons and the groups; they choose nothing.

## scorecard_lab.py

```bash
OPENBLAS_NUM_THREADS=1 uv run python labs/151-a-model-that-must-explain-itself/scorecard_lab.py
```

```
1. The data
   file dataset_42477.pq: 1,825,587 bytes
   30,000 clients, 6,636 bad (22.12%), 19 raw columns about credit use
   train      18,000 clients, 22.12% bad
   validation  6,000 clients, 22.12% bad
   exam        6,000 clients, 22.12% bad
   sex      female 60.4%, male 39.6%
   age      30-44 50.3%, under 30 32.1%, 45 and over 17.6%
   marriage single 53.2%, married 45.5%, others 1.3%

2. Bands, weight of evidence and information value (training clients)
   delay_now    IV 0.854 (strong), 3 bands: months late on the latest bill
   months_late  IV 0.827 (strong), 4 bands: months with a delay, of the last six
   worst_delay  IV 0.736 (strong), 3 bands: worst delay in the last six months
   paid_share   IV 0.254 (medium), 5 bands: share of the last bill paid
   limit        IV 0.177 (medium), 8 bands: credit limit (NT$)
   utilization  IV 0.058 (weak), 4 bands: share of the limit in use
   worked example, delay_now = 0 (not late on the latest bill):
     goods 11,968 of 14,018 = 0.8538; bads 1,926 of 3,982 = 0.4837; WoE ln(0.8538 / 0.4837) = 0.5682 (with 0.5 added to every count: 0.5683)
     IV terms per band: 0.2103 + 0.0471 + 0.5968 = 0.8541

3. The scorecard
   dropped (weight with the wrong sign): ['utilization']
     utilization: bands up to 0.32, 0.32 to 0.53, 0.53 to 0.98, above 0.98; bad rates 0.182 0.223 0.263 0.289
   intercept -1.2574; weights delay_now -0.5980, worst_delay -0.1468, months_late -0.3405, limit -0.4756, paid_share -0.1461
   factor = PDO / ln 2 = 20 / 0.6931 = 28.8539; offset = 600 - factor x ln 50 = 487.123
      input                   band  clients bad rate    WoE  points
  delay_now                      0    13894    0.139 +0.568     114
  delay_now                      1     2206    0.336 -0.577      95
  delay_now                 2 to 8     1900    0.692 -2.068      69
worst_delay                      0    11990    0.118 +0.754     108
worst_delay                      1     1002    0.250 -0.164     104
worst_delay                 2 to 8     5008    0.463 -1.109     100
months_late                      0    11990    0.118 +0.754     112
months_late                      1     2647    0.303 -0.425     101
months_late                      2     1137    0.381 -0.773      97
months_late                 3 to 6     2226    0.599 -1.660      88
      limit           up to 30,000     2465    0.357 -0.668      96
      limit       30,000 to 70,000     3080    0.275 -0.287     101
      limit      70,000 to 100,000     1947    0.252 -0.169     102
      limit     100,000 to 140,000     1637    0.223 -0.010     105
      limit     140,000 to 210,000     3503    0.180 +0.261     108
      limit     210,000 to 270,000     1790    0.158 +0.417     110
      limit     270,000 to 360,000     2089    0.150 +0.473     111
      limit          above 360,000     1489    0.119 +0.743     115
 paid_share             up to 0.03     1606    0.491 -1.223     100
 paid_share           0.03 to 0.35     9634    0.214 +0.046     105
 paid_share              0.35 to 1     3146    0.165 +0.361     106
 paid_share                above 1     1672    0.100 +0.938     109
 paid_share missing (nothing owed)     1942    0.231 -0.057     104
   training scores: min 453, median 541, max 558
   one validation client by hand:
     delay_now    =          2  band 2 to 8                     69 points
     worst_delay  =          2  band 2 to 8                    100 points
     months_late  =          6  band 3 to 6                     88 points
     limit        =      3e+04  band up to 30,000               96 points
     paid_share   =    0.06555  band 0.03 to 0.35              105 points
     score 458; odds of good e^((458 - 487.123) / 28.8539) = 0.364; chance of bad 1 / (1 + 0.364) = 0.7329; really bad: 1

4. A ladder of clarity (validation clients; every LightGBM tuned on validation)
   black box, the 12 settings tried:
    leaves  brake  trees    AUC
         7     20    337 0.7867
         7    100    411 0.7871
         7    400    365 0.7879
        15     20    228 0.7866
        15    100    265 0.7877
        15    400    216 0.7894
        31     20    137 0.7859
        31    100    185 0.7875
        31    400    193 0.7903
        63     20    109 0.7855
        63    100    132 0.7875
        63    400    193 0.7903
   black box: 19 raw columns          AUC 0.7903  (31 leaves, brake 400, 193 trees)
   the six readable inputs            AUC 0.7857  (15 leaves, brake 100, 196 trees)
   six inputs, additive (stumps)      AUC 0.7782  (2 leaves, brake 400, 1488 trees)
   six inputs, additive, monotone     AUC 0.7643  (2 leaves, brake 400, 560 trees)
   monotone LightGBM (six inputs)     AUC 0.7684  (31 leaves, brake 400, 203 trees)
   scorecard (bands, points)          AUC 0.7530  (5 inputs, 23 bands)
   the cost of each monotone promise (monotone LightGBM's setting, one constraint freed / alone):
     delay_now    freed: AUC 0.7682   the only constraint: 0.7847
     worst_delay  freed: AUC 0.7684   the only constraint: 0.7854
     months_late  freed: AUC 0.7684   the only constraint: 0.7854
     limit        freed: AUC 0.7696   the only constraint: 0.7846
     utilization  freed: AUC 0.7857   the only constraint: 0.7765
     paid_share   freed: AUC 0.7759   the only constraint: 0.7857
   monotone LightGBM with LightGBM's three ways of keeping the promise (best of the 12 settings):
     monotone_constraints_method=basic         AUC 0.7684
     monotone_constraints_method=intermediate  AUC 0.7692
     monotone_constraints_method=advanced      AUC 0.7693
   share of bad by utilization (training, ten groups of equal size):
     0.240 0.198 0.145 0.146 0.182 0.223 0.264 0.284 0.240 0.289

5. The cut-off (prices: a repaid loan earns 1, a bad loan loses 4; break-even chance 0.20)
   black box          best cut-off p < 0.1869: approve 62.7%, bad rate 9.89%, profit 0.3172 per applicant | at p < 0.20: approve 65.5%, profit 0.3162
   monotone LightGBM  best cut-off p < 0.2297: approve 71.9%, bad rate 11.72%, profit 0.2977 per applicant | at p < 0.20: approve 69.4%, profit 0.2928
   scorecard          best cut-off p < 0.2007: approve 69.2%, bad rate 11.75%, profit 0.2857 per applicant | at p < 0.20: approve 69.2%, profit 0.2857
   the scorecard's cut-off in points: approve at 528 points or more
   strategy table of the scorecard (validation): approve at this score or more
     498 points: approve  84.4%, bad rate 14.80%, profit 0.2193
     508 points: approve  81.3%, bad rate 14.09%, profit 0.2403
     518 points: approve  74.3%, bad rate 12.56%, profit 0.2767
     528 points: approve  69.2%, bad rate 11.75%, profit 0.2857
     538 points: approve  60.7%, bad rate 10.82%, profit 0.2787
     548 points: approve  30.3%, bad rate 10.79%, profit 0.1393
     558 points: approve   1.4%, bad rate  5.81%, profit 0.0102

6. The exam, once (6,000 clients; bootstrap 1,000 draws, seed 0)
   black box                AUC 0.7829 (0.7676 to 0.7977)  Gini 0.5659
   monotone LightGBM        AUC 0.7652 (0.7499 to 0.7813)  Gini 0.5305  minus black box -0.0177 (-0.0258 to -0.0095)
   scorecard                AUC 0.7616 (0.7463 to 0.7775)  Gini 0.5232  minus black box -0.0213 (-0.0306 to -0.0121)
   six readable inputs      AUC 0.7764 (0.7615 to 0.7910)  Gini 0.5528  minus black box -0.0065 (-0.0127 to -0.0005)
   six, additive            AUC 0.7697 (0.7549 to 0.7848)  Gini 0.5394  minus black box -0.0132 (-0.0198 to -0.0064)
   six, additive, monotone  AUC 0.7616 (0.7461 to 0.7776)  Gini 0.5232  minus black box -0.0214 (-0.0294 to -0.0129)
   monotone LightGBM minus scorecard: +0.0037 (-0.0015 to +0.0090)
   calibration (true share of bad 0.2212):
     black box          mean chance 0.2216  ECE 0.0140  Brier 0.1338
     monotone LightGBM  mean chance 0.2202  ECE 0.0195  Brier 0.1358
     scorecard          mean chance 0.2227  ECE 0.0113  Brier 0.1370
   at the cut-offs chosen on validation:
     black box          approve 61.4%, bad rate 10.29%, profit 0.2980 per applicant
     monotone LightGBM  approve 70.9%, bad rate 12.14%, profit 0.2787 per applicant
     scorecard          approve 68.0%, bad rate 11.87%, profit 0.2763 per applicant
   at the same approval rate as the scorecard (68.0%): the least risky clients of each model
     black box          bad rate 11.16%, profit 0.3005
     monotone LightGBM  bad rate 11.67%, profit 0.2830
     scorecard          bad rate 11.87%, profit 0.2763

7. Timings (train on 18,000 clients, score 6,000; medians of 3; LightGBM 8 threads)
   scorecard          fit    44.0 ms   score    1.2 ms
   black box          fit   347.6 ms   score   17.1 ms  (193 trees of 31 leaves)
   monotone LightGBM  fit   201.9 ms   score   13.4 ms  (203 trees of 31 leaves)

8. Population stability index of the score (ten bands of training scores)
   training -> exam (the same population, drawn at random): PSI 0.0023
   training -> exam clients with a limit of NT$ 50,000 or less (1,553): PSI 2.6861
     expected shares 0.093 0.107 0.100 0.095 0.096 0.074 0.077 0.115 0.108 0.136
     actual shares   0.168 0.186 0.132 0.218 0.261 0.026 0.009 0.000 0.000 0.000
```

## reasons.py

```bash
OPENBLAS_NUM_THREADS=1 uv run python labs/151-a-model-that-must-explain-itself/reasons.py
```

```
1. The three models and their refused clients (exam)
   black box refitted with exactly 193 trees gives the same chances: True
   scorecard          refuses 1,922 of 6,000 (32.0%) at p >= 0.2007
   monotone LightGBM  refuses 1,748 of 6,000 (29.1%) at p >= 0.2297
   black box          refuses 2,317 of 6,000 (38.6%) at p >= 0.1869
   refused by all three: 1,638

2. SHAP: LightGBM's own TreeSHAP against the shap library (first 500 exam clients)
   largest difference between the two: 0.00e+00
   parts + expected value = raw score: largest gap 1.11e-14; expected value -1.5257 (log-odds), the chance 0.1786

3. Three clients refused by all three models, and their top 3 reasons
   client id 22387 (really bad); score 470
     inputs: delay_now 2, worst_delay 2, months_late 6, limit 1.7e+05, utilization 0.9171, paid_share 0.04282
     points lost against the best band: delay_now -45, worst_delay -8, months_late -24, limit -7, paid_share -4
     scorecard              ['delay_now', 'months_late', 'worst_delay']
     scorecard, vs average  ['delay_now', 'months_late', 'worst_delay']
     monotone LightGBM      ['delay_now', 'worst_delay', 'months_late']
     black box              ['status_sep', 'status_aug', 'status_jul']
     black box, families    ['status', 'bill']
     black box, largest SHAP parts: status_sep +1.547 (value 2), status_aug +0.328 (value 2), status_jul +0.208 (value 2), status_may +0.189 (value 2), status_apr +0.182 (value 2)
   client id 10145 (really good); score 512
     inputs: delay_now 1, worst_delay 1, months_late 1, limit 1.6e+05, utilization 0, paid_share nan
     points lost against the best band: delay_now -19, worst_delay -4, months_late -11, limit -7, paid_share -5
     scorecard              ['delay_now', 'months_late', 'limit']
     scorecard, vs average  ['delay_now', 'months_late', 'worst_delay']
     monotone LightGBM      ['paid_share', 'worst_delay', 'delay_now']
     black box              ['bill_sep', 'paid_jun', 'paid_sep']
     black box, families    ['paid', 'bill']
     black box, largest SHAP parts: bill_sep +0.259 (value 0), paid_jun +0.210 (value 0), paid_sep +0.121 (value 0), paid_aug +0.086 (value 0), paid_may +0.081 (value 0)
   client id 24320 (really bad); score 512
     inputs: delay_now 0, worst_delay 2, months_late 2, limit 1e+04, utilization 0.6798, paid_share 0.1862
     points lost against the best band: delay_now -0, worst_delay -8, months_late -15, limit -19, paid_share -4
     scorecard              ['limit', 'months_late', 'worst_delay']
     scorecard, vs average  ['months_late', 'limit', 'worst_delay']
     monotone LightGBM      ['worst_delay', 'limit', 'months_late']
     black box              ['status_apr', 'limit', 'status_jul']
     black box, families    ['limit', 'status', 'paid']
     black box, largest SHAP parts: status_apr +0.337 (value 2), limit +0.321 (value 10,000), status_jul +0.253 (value 2), paid_aug +0.148 (value 0), bill_sep +0.090 (value 6,798)

4. The first reason among each model's own refused clients (share of them)
   scorecard              delay_now 57%, months_late 29%, limit 14%
   scorecard, vs average  delay_now 57%, months_late 27%, worst_delay 11%, limit 5%
   monotone LightGBM      worst_delay 50%, delay_now 35%, paid_share 13%, limit 2%, months_late 0%
   black box              status_sep 26%, status_aug 20%, paid_jul 18%, limit 13%, bill_sep 10%, status_apr 5%
   black box, families    status 51%, paid 35%, limit 12%, bill 2%
   in words, the scorecard's inputs: delay_now = months late on the latest bill; worst_delay = worst delay in the last six months; months_late = months with a delay, of the last six; limit = credit limit (NT$); paid_share = share of the last bill paid

5. Stability: each model trained again on 5 bootstrap samples of the training clients
   scorecard              same first reason 90.0% (lowest 75.4%); of the three reasons, 94.9% come back (lowest 89.0%)
   monotone LightGBM      same first reason 91.7% (lowest 74.7%); of the three reasons, 96.7% come back (lowest 96.3%)
   black box              same first reason 83.7% (lowest 79.3%); of the three reasons, 81.2% come back (lowest 75.9%)
   black box, families    same first reason 91.8% (lowest 88.6%); of the three reasons, 94.6% come back (lowest 93.2%)

6. Does a better value ever raise the risk? (1,000 exam clients, one input moved at a time)
   share of clients with any rise / with a rise of more than 1 point of chance
   the scorecard's points table, monotone in every input: True
   scorecard                  delay_now 0.0% / 0.0%, worst_delay 0.0% / 0.0%, months_late 0.0% / 0.0%, limit 0.0% / 0.0%, utilization 0.0% / 0.0%, paid_share 0.0% / 0.0%
   monotone LightGBM          delay_now 0.0% / 0.0%, worst_delay 0.0% / 0.0%, months_late 0.0% / 0.0%, limit 0.0% / 0.0%, utilization 0.0% / 0.0%, paid_share 0.0% / 0.0%
   LightGBM, six inputs, free delay_now 7.2% / 3.3%, worst_delay 10.1% / 5.2%, months_late 8.3% / 0.0%, limit 99.1% / 47.9%, utilization 100.0% / 100.0%, paid_share 100.0% / 97.9%
   black box (raw columns)    limit 73.4% / 15.2%, paid_sep 100.0% / 40.9%, paid_aug 99.8% / 9.5%, status_sep 5.5% / 3.0%
   black box: refused clients whose top 3 reasons name a limit or a payment ABOVE the training median: 25 of 2,317 (1.1%)
```

## fairness.py

```bash
OPENBLAS_NUM_THREADS=1 uv run python labs/151-a-model-that-must-explain-itself/fairness.py
```

```
1. The three models (none was given sex, age, marital status or education)
   cut-offs (chance of bad, chosen on validation): scorecard 0.2007, monotone LightGBM 0.2297, black box 0.1869

2. Approval and error rates by group (exam, 6,000 clients)
   sex, scorecard:
      group  clients really bad approved ratio to best bad rate of approved good refused bad approved mean chance
     female     3625      0.204    0.686         1.000                0.112        0.234        0.376       0.217
       male     2375      0.247    0.670         0.976                0.129        0.225        0.351       0.231
   sex, monotone LightGBM:
      group  clients really bad approved ratio to best bad rate of approved good refused bad approved mean chance
     female     3625      0.204    0.721         1.000                0.115        0.198        0.405       0.214
       male     2375      0.247    0.689         0.955                0.132        0.205        0.368       0.229
   sex, black box:
      group  clients really bad approved ratio to best bad rate of approved good refused bad approved mean chance
     female     3625      0.204    0.629         1.000                0.098        0.287        0.301       0.215
       male     2375      0.247    0.591         0.940                0.111        0.302        0.266       0.231
   age, scorecard:
           group  clients really bad approved ratio to best bad rate of approved good refused bad approved mean chance
           30-44     3020      0.206    0.708         1.000                0.112        0.208        0.384       0.209
     45 and over     1067      0.253    0.661         0.933                0.133        0.233        0.348       0.235
        under 30     1913      0.227    0.645         0.911                0.122        0.267        0.347       0.238
   age, monotone LightGBM:
           group  clients really bad approved ratio to best bad rate of approved good refused bad approved mean chance
           30-44     3020      0.206    0.743         1.000                0.115        0.173        0.416       0.206
     45 and over     1067      0.253    0.680         0.916                0.135        0.212        0.363       0.235
        under 30     1913      0.227    0.671         0.903                0.124        0.240        0.366       0.235
   age, black box:
           group  clients really bad approved ratio to best bad rate of approved good refused bad approved mean chance
           30-44     3020      0.206    0.649         1.000                0.098        0.263        0.310       0.209
     45 and over     1067      0.253    0.590         0.908                0.110        0.297        0.256       0.240
        under 30     1913      0.227    0.571         0.880                0.107        0.340        0.269       0.232
   marriage, scorecard:
       group  clients really bad approved ratio to best bad rate of approved good refused bad approved mean chance
     married     2700      0.243    0.686         1.000                0.134        0.215        0.380       0.222
      others       77      0.260    0.675         0.984                0.135        0.211        0.350       0.227
      single     3223      0.202    0.674         0.982                0.105        0.244        0.350       0.223
   marriage, monotone LightGBM:
       group  clients really bad approved ratio to best bad rate of approved good refused bad approved mean chance
     married     2700      0.243    0.714         1.000                0.138        0.187        0.407       0.221
      others       77      0.260    0.714         1.000                0.127        0.158        0.350       0.227
      single     3223      0.202    0.704         0.985                0.107        0.212        0.372       0.220
   marriage, black box:
       group  clients really bad approved ratio to best bad rate of approved good refused bad approved mean chance
     married     2700      0.243    0.613         0.996                0.119        0.287        0.300       0.225
      others       77      0.260    0.571         0.928                0.136        0.333        0.300       0.230
      single     3223      0.202    0.616         1.000                0.089        0.297        0.270       0.219

3. Proxies: can the inputs the models see guess the protected columns? (AUC on the exam)
   female       AUC 0.6143; the inputs it leans on most (gain): limit, paid_share, bill_apr
   45 and over  AUC 0.5895; the inputs it leans on most (gain): utilization, limit, paid_share
   under 30     AUC 0.6593; the inputs it leans on most (gain): limit, utilization, bill_sep
   married      AUC 0.5802; the inputs it leans on most (gain): limit, paid_share, paid_jul
   median credit limit (NT$) by group, all 30,000 clients:
     sex      female 150,000, male 130,000
     age      30-44 180,000, 45 and over 130,000, under 30 90,000
     marriage married 160,000, others 60,000, single 130,000

4. The black box GIVEN sex, age, marital status and education (same setting, early stopping on validation)
   exam AUC without them 0.7829, with them 0.7823
   at the same number of approvals (3,683 of 6,000, the least risky clients of each):
   approval by sex: female 0.629 -> 0.635; male 0.591 -> 0.581
   approval by age: 30-44 0.649 -> 0.641; 45 and over 0.590 -> 0.542; under 30 0.571 -> 0.611
   mean chance of bad by sex, without -> with them (true share):
     female 0.2154 -> 0.2124 (0.2041)
     male   0.2312 -> 0.2359 (0.2472)
```

