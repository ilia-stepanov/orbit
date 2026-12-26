# Results: Review: measuring models (look past the score)

Runs of `look_past_the_score.py` on this server on 2026-12-26 (NumPy 2.5.5, scikit-learn 1.10.0, pandas 3.1.2, Python 3.12, PostgreSQL 19 with the Olist shop, read only). The two runs of the final version took 20.4 and 20.8 s by the script's own clock (earlier versions, without the two tables of concept drift, 19.9 to 20.7 s); the whole command, with starting Python, about 21.5 s. The random steps have fixed seeds (seed 0 for the half of the adversarial validation, the bootstrap of every slice's AUC, the noise of the robustness part and the 50 bootstrap copies of the model). The two final runs printed the same numbers except the time (checked with `diff`); the earlier versions printed the same numbers in every line they shared. The last run is printed in full below.

```bash
uv run python labs/105-review-measuring-models/look_past_the_score.py   # about 20 seconds
```

Nothing here changes the product: the model is the model of the phase (train.py's `build_pipeline()`: median fill, StandardScaler, scikit-learn `LogisticRegression()` with its default alpha=1.0, on distance_km, weight_kg and promised_days), trained on the 77,867 orders bought before 1 June 2018 and scored on the 18,603 exam orders of June to August 2018 (672 late). Leo's list is the 930 exam orders with the highest probability (`top_k`, ties kept in row order): one order in twenty over the 90 days of the exam, about ten calls a day.

Definitions used in the tables:

- **ratio** = mean probability ÷ share late in the slice (1.00 = right on average).
- **ECE** = expected calibration error on 10 bins of equal count (only for slices of 1,000 orders or more).
- **AUC (95% interval)** = ROC-AUC by ranks, with the percentile interval of 1,000 bootstrap draws (seed 0); left out for a slice with fewer than 10 late orders.
- **calls, caught, recall** = how many of Leo's 930 calls fall in the slice, how many of those are late, and caught ÷ late orders of the slice.
- **seller's training orders** = how many training orders the seller of the order's first item had.
- **days late** = arrival day minus promised day (below 0: early).
- **outside the training range** = promised fewer than 8 days (the shortest training promise) or a distance above the longest training distance, 5,338.6 km.

## The output

```
1. The model of the phase on the exam
   77,867 training orders, 18,603 exam orders, 672 late; AUC 0.734282; Leo's list catches 76 of 672

2. Distribution shift: the exam against the training orders
   input            train median  exam median  exam below train min  above train max
   distance_km            443.97       399.94                 0.00%            0.01%   (train range 0 to 5338.62)
   weight_kg                0.80         0.65                 0.03%            0.00%   (train range 0.002 to 184.4)
   promised_days           24.00        21.00                 6.77%            0.00%   (train range 8 to 156)
   late share: train 7.53%, exam 3.61%; distance missing: train 0.51%, exam 0.42%
   adversarial validation (tell training from exam, 3 inputs): AUC 0.6460
   late share by distance_km band (km):   train      exam
     (-1.0, 100.0]              3.71%     6.99%
     (100.0, 500.0]             6.98%     2.38%
     (500.0, 1000.0]            8.12%     2.24%
     (1000.0, 2000.0]          10.98%     3.05%
     (2000.0, inf]             13.61%     5.14%
   late share by promised_days band (days):   train      exam
     (0.0, 7.0]             no orders    16.90%
     (7.0, 14.0]                4.81%     5.18%
     (14.0, 21.0]               8.61%     2.62%
     (21.0, 28.0]               8.37%     1.96%
     (28.0, inf]                6.24%     0.95%

3. Slice analysis: the exam, slice by slice (whole exam first)

   by nothing (the whole exam)
   slice              orders   late  share  mean p  ratio    ECE    AUC  (95% interval)    calls caught recall
   all                18,603    672  3.61%  0.0896   2.48 0.0535   0.7343 (0.718 to 0.751)     930     76  0.113

   by distance
   slice              orders   late  share  mean p  ratio    ECE    AUC  (95% interval)    calls caught recall
   0-100 km            4,120    288  6.99%  0.0885   1.27 0.0383   0.7578 (0.731 to 0.783)       3      1  0.003
   100-500 km          7,021    167  2.38%  0.0739   3.11 0.0502   0.7540 (0.713 to 0.793)       9      2  0.012
   500-1000 km         4,551    102  2.24%  0.0818   3.65 0.0594   0.7548 (0.710 to 0.799)      53      9  0.088
   1000-2000 km        1,801     55  3.05%  0.1140   3.73 0.0835   0.6592 (0.589 to 0.730)     225     15  0.273
   over 2000 km        1,032     53  5.14%  0.1934   3.77 0.1420   0.7695 (0.703 to 0.829)     640     49  0.925
   distance unknown       78      7  8.97%  0.0759   0.85      -     too few late orders         0      0  0.000

   by promised days
   slice              orders   late  share  mean p  ratio    ECE    AUC  (95% interval)    calls caught recall
   3-7 days            1,260    213 16.90%  0.1199   0.71 0.0529   0.5847 (0.543 to 0.627)      10      2  0.009
   8-14 days           4,135    214  5.18%  0.1054   2.04 0.0536   0.6249 (0.587 to 0.661)      92     13  0.061
   15-21 days          4,615    121  2.62%  0.0969   3.70 0.0707   0.6948 (0.639 to 0.747)     239     35  0.289
   22-28 days          4,184     82  1.96%  0.0857   4.37 0.0661   0.6863 (0.627 to 0.748)     390     23  0.280
   over 28 days        4,409     42  0.95%  0.0622   6.53 0.0527   0.6370 (0.563 to 0.712)     199      3  0.071

   by customer's state
   slice              orders   late  share  mean p  ratio    ECE    AUC  (95% interval)    calls caught recall
   SP                  8,611    405  4.70%  0.0869   1.85 0.0399   0.7660 (0.743 to 0.787)     135     17  0.042
   RJ                  2,126     68  3.20%  0.0652   2.04 0.0332   0.7847 (0.726 to 0.835)      25      4  0.059
   MG                  2,058     21  1.02%  0.0800   7.84 0.0698   0.6887 (0.568 to 0.821)      24      1  0.048
   PR                    947     16  1.69%  0.0799   4.73      -   0.7593 (0.636 to 0.868)      12      3  0.188
   RS                    905     18  1.99%  0.0855   4.30      -   0.6893 (0.586 to 0.785)      32      1  0.056
   other 22 states     3,956    144  3.64%  0.1169   3.21 0.0805   0.6653 (0.619 to 0.707)     702     50  0.347

   by seller's training orders
   slice              orders   late  share  mean p  ratio    ECE    AUC  (95% interval)    calls caught recall
   new seller          2,402     95  3.96%  0.0985   2.49 0.0590   0.7110 (0.671 to 0.752)     125      6  0.063
   1-9 orders          2,596    117  4.51%  0.0886   1.97 0.0435   0.7407 (0.702 to 0.777)     113     13  0.111
   10-99 orders        6,015    198  3.29%  0.0852   2.59 0.0523   0.7221 (0.689 to 0.756)     221     18  0.091
   100+ orders         7,590    262  3.45%  0.0906   2.62 0.0561   0.7470 (0.720 to 0.774)     471     39  0.149

   by month of purchase
   slice              orders   late  share  mean p  ratio    ECE    AUC  (95% interval)    calls caught recall
   2018-06             6,096     71  1.16%  0.0634   5.44 0.0517   0.7218 (0.647 to 0.788)     104     11  0.155
   2018-07             6,156    208  3.38%  0.0964   2.85 0.0626   0.6630 (0.622 to 0.703)     465     44  0.212
   2018-08             6,351    393  6.19%  0.1083   1.75 0.0485   0.6567 (0.633 to 0.680)     361     21  0.053

4. Error analysis: the worst mistakes, one by one
   the 8 on-time orders ranked highest (false alarms at the very top):
    p  distance_km  weight_kg  promised_days customer_state  days_late
0.588     2133.515    112.200         30.000             PB        -16
0.404     2676.162     19.000         22.000             PR        -10
0.390     2575.484      1.725         16.000             SE         -5
0.386     2967.971      0.600         22.000             RS         -8
0.385     2436.918      0.879         14.000             PE         -4
0.381     3079.110      3.600         25.000             CE        -15
0.381     3057.958      1.400         24.000             PA        -12
0.376     2268.395      0.700         12.000             RJ         -3
   the 8 late orders ranked lowest (the worst misses):
    p  distance_km  weight_kg  promised_days customer_state  days_late
0.041      489.733     26.000         41.000             MG         15
0.040      361.923      0.200         31.000             RJ          2
0.036      856.540      0.550         41.000             ES         96
0.035      320.925      9.400         36.000             RJ          1
0.031       34.912      0.500         31.000             RJ          8
0.030      453.470      0.850         38.000             RJ         19
0.028      362.214      0.300         38.000             SP          8
0.027      323.993      0.400         38.000             RJ         16
   Leo's list, box by box (medians; 'far' = over 1000 km, 'short' = under 15 days):
   box                             orders   p      km    kg  promised  days late  far  short  SP
   caught (late, called)               76 0.220   2125  0.70       20          5   84%   20%  22%
   false alarm (on time, called)      854 0.210   2142  0.70       24        -12   94%   10%  14%
   missed (late, not called)          596 0.111    106  0.60        9          4    7%   69%  65%
   ignored (on time, not called)   17,077 0.081    379  0.65       21        -13   11%   29%  47%
   the 596 misses: 45% were 1 to 3 days late, 15% more than 10 days; 69% had a promise under 15 days

5. Robustness: small changes to the exam's inputs
   as it is                                     AUC 0.7343  mean p 0.0896  same calls  930 of 930
   distance off by about 10% (noise, spread 0.10) AUC 0.7324  mean p 0.0899  same calls  812 of 930
   weight missing for a random 10%              AUC 0.7331  mean p 0.0894  same calls  923 of 930
   every promise 3 days shorter                 AUC 0.7343  mean p 0.1036  same calls  930 of 930

6. Uncertainty: 50 models trained on bootstrap copies of the training orders
   spread of an order's probability over the 50 models: median 0.0015, 90th percentile 0.0039, largest 0.0513
   the 95% range of an order's probability: median width 0.0054
   exam orders outside the training range (promise < 8 days or distance > max): 1,261; median spread 0.0038 against 0.0015 for the others
   the 1% with the widest spread (187 orders): median promise 20 days, median distance 2354 km, mean p 0.292, late share 12.83%
   orders promised 3 to 7 days (never seen in training): 1,260, mean p 0.120, late share 16.90%
   abstain on the 5% with the widest spread (931 orders): AUC on the rest 0.7303 (all orders 0.7343); late share of the left-out 5% 9.99%
   abstain on the 1,261 orders outside the training range: AUC on the others 0.7048; late share of the left-out 16.97%, of the others 2.64%

   time: 20.8 s
```
