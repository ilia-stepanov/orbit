# Results: Is 70% really 70%? Calibration

Four runs of `calibration.py` on this server on 2026-12-26 (NumPy 2.5.5, scikit-learn 1.10.0, Python 3.12, PostgreSQL 19 with the Olist shop), about 4 seconds each; between runs only printed wording was added (shorter set names, the count of late orders among the isotonic zeros). Every random step has a fixed seed (0, 1 and 2, written next to each step). Every number was the same in all runs except one: the largest difference between our Platt scaling and scikit-learn's on the exam, 8.7e-09 in three runs and 1.2e-08 in one (scikit-learn's optimizer runs on several processor threads, which can add numbers in a different order). The last run is printed in full below. With `NOISE_COLUMNS = 20` instead of 60 (one extra run, the constant changed by hand), the overconfident model's Platt slope was a = 0.4831 instead of 0.2838.

```bash
uv run python labs/099-is-70-really-70-calibration/calibration.py   # about 4 seconds
uv run pytest tests/test_scratch_metrics_calibration.py              # 73 tests
uv run pytest gym/099-is-70-really-70-calibration                    # your task
```

## The numbers the next pages of the phase can reuse

- **Model and sets:** the model of the phase (see `labs/094-precision-and-recall/results.md`) on its own 77,867 training orders and its 18,603 exam orders; the validation months (March to May 2018, 20,550 orders) scored by the copy trained on the 57,317 orders before March, as in `labs/095-the-threshold-is-a-business-decision/`.
- **The 70% question:** the model gives p ≥ 0.5 to 3 exam orders and 0.6 ≤ p < 0.8 to 1; 90% of the exam orders are below 0.1351.
- **Calibration of the three sets** (10 bins with the same number of orders): training ECE 0.0029 (mean p 0.0753, late 0.0753), validation ECE 0.0352 (mean p 0.0706, late 0.1011: too low), exam ECE 0.0535 (mean p 0.0896, late 0.0361: too high in every bin). Exam Brier 0.03729 = reliability 0.00335 − resolution 0.00091 + uncertainty 0.03482; always saying the training share 0.0753 scores 0.03635, better than the model.
- **The model that is too sure** (1,000 orders before March, 3 inputs + 60 noise columns, no penalty; seeds 0 and 1): on the validation months 21 orders at 0.6 ≤ p < 0.8 with 5 late; Platt slope a = 0.2838.
- **Repair** (calibration set: a random half of the validation months, seed 2; check: the other half): the model of the phase's copy, ECE 0.0360 → 0.0120 (Platt) and 0.0049 (isotonic) on the check half, but 0.0405 → 0.0747 and 0.0782 on the exam (prior shift). Platt keeps the ROC-AUC exactly (0.7308); isotonic moves it to 0.7223.
- **Threshold:** the break-even 0.0769 on the copy's exam probabilities saves R$ −6,110 as they are, R$ −24,830 after Platt from the spring; R$ +1,245 after isotonic learned on the other half of the exam (hindsight, exam ECE 0.0038), near the cheapest line's R$ 1,615; Platt learned the same way: R$ −115 (ECE 0.0150: too low just below the break-even, 0.0594 promised, 0.0901 late).

## The full output

```
0. Ten made-up forecasts of rain (1 = it rained), five bins of width 0.2
     bin               orders   late  mean p  share late   gap
     0.0000 - 0.2000        2      0  0.1000      0.0000  0.1000
     0.2000 - 0.4000        2      1  0.3000      0.5000  0.2000
     0.4000 - 0.6000        2      2  0.6000      1.0000  0.4000
     0.6000 - 0.8000        2      1  0.8000      0.5000  0.3000
     0.8000 - 1.0000        2      2  0.9000      1.0000  0.1000
   ECE 0.2200  MCE 0.4000  Brier 0.1620 (scikit-learn 0.1620)
   Brier = reliability 0.0620 - resolution 0.1400 + uncertainty 0.2400 (+ within bins 0.0000)
   PAV on the labels [0, 1, 0, 0, 1, 0, 1, 1] (sorted by probability, lowest first):
     merge 1.000 (x1) with 0.000 (x1) -> 0.500 (x2)
     merge 0.500 (x2) with 0.000 (x1) -> 0.333 (x3)
     merge 1.000 (x1) with 0.000 (x1) -> 0.500 (x2)
     result [0.0, 0.333, 0.333, 0.333, 0.5, 0.5, 1.0, 1.0]

1. The 70% question on the model of the phase
   training (the model's own 77,867)  77,867 orders; p >= 0.5:  6; 0.6 <= p < 0.8: 3 (late 0); 90% of the orders below 0.1082, 99% below 0.2225
   validation, Mar-May (the copy)     20,550 orders; p >= 0.5:  2; 0.6 <= p < 0.8: 1 (late 1); 90% of the orders below 0.0974, 99% below 0.1851
   exam, Jun-Aug                      18,603 orders; p >= 0.5:  3; 0.6 <= p < 0.8: 1 (late 1); 90% of the orders below 0.1351, 99% below 0.2598
   The question in general form: of the orders given about p, was a share p late?
   10 bins with the same number of orders (deciles); mean p -> share late:
   training   0.034->0.035  0.049->0.047  0.056->0.048  0.062->0.060  0.067->0.070  0.072->0.076  0.077->0.079  0.084->0.084  0.096->0.093  0.157->0.160
   validation 0.035->0.042  0.048->0.035  0.055->0.045  0.060->0.082  0.065->0.103  0.069->0.112  0.072->0.111  0.078->0.113  0.087->0.132  0.137->0.235
   exam       0.031->0.004  0.048->0.008  0.060->0.011  0.070->0.018  0.080->0.016  0.089->0.025  0.099->0.047  0.109->0.062  0.124->0.094  0.186->0.077
   month by month (the model of the phase; the validation copy for March to May):
     2018-03  7,003 orders  late 0.1896  mean p 0.0736  (copy)
     2018-04  6,798 orders  late 0.0450  mean p 0.0681  (copy)
     2018-05  6,749 orders  late 0.0656  mean p 0.0701  (copy)
     2018-06  6,096 orders  late 0.0116  mean p 0.0634  (model)
     2018-07  6,156 orders  late 0.0338  mean p 0.0964  (model)
     2018-08  6,351 orders  late 0.0619  mean p 0.1083  (model)

2. The reliability diagram of the exam (18,603 orders, 672 late)
   a) 10 bins of equal width (scikit-learn's 'uniform'):
     bin               orders   late  mean p  share late   gap
     0.0000 - 0.1000   12,324    203  0.0662      0.0165  0.0497
     0.1000 - 0.2000    5,727    420  0.1242      0.0733  0.0509
     0.2000 - 0.3000      477     33  0.2386      0.0692  0.1694
     0.3000 - 0.4000       71     14  0.3293      0.1972  0.1321
     0.4000 - 0.5000        1      0  0.4042      0.0000  0.4042
     0.5000 - 0.6000        1      0  0.5882      0.0000  0.5882
     0.6000 - 0.7000        1      1  0.6368      1.0000  0.3632
     0.7000 - 0.8000        0      -       -           -     -
     0.8000 - 0.9000        0      -       -           -     -
     0.9000 - 1.0000        1      1  0.9911      1.0000  0.0089
   b) 10 bins with the same number of orders ('quantile'):
     bin               orders   late  mean p  share late   gap
     0.0062 - 0.0415    1,861      8  0.0309      0.0043  0.0266
     0.0415 - 0.0545    1,860     14  0.0481      0.0075  0.0406
     0.0545 - 0.0651    1,860     20  0.0601      0.0108  0.0493
     0.0651 - 0.0750    1,860     34  0.0701      0.0183  0.0519
     0.0750 - 0.0842    1,861     30  0.0796      0.0161  0.0635
     0.0842 - 0.0940    1,860     46  0.0891      0.0247  0.0644
     0.0940 - 0.1038    1,860     87  0.0987      0.0468  0.0519
     0.1038 - 0.1156    1,860    116  0.1095      0.0624  0.0471
     0.1156 - 0.1351    1,860    174  0.1236      0.0935  0.0301
     0.1351 - 0.9911    1,861    143  0.1863      0.0768  0.1095
     promised o, happened #; axis 0 to 0.2, one character = 0.0040
     p ~ 0.031 | #      o                                          |
     p ~ 0.048 |  #         o                                      |
     p ~ 0.060 |   #           o                                   |
     p ~ 0.070 |     #            o                                |
     p ~ 0.080 |    #               o                              |
     p ~ 0.089 |      #               o                            |
     p ~ 0.099 |            #            o                         |
     p ~ 0.109 |                #          o                       |
     p ~ 0.124 |                       #       o                   |
     p ~ 0.186 |                   #                           o   |
   the same picture on the model's own training orders:
     promised o, happened #; axis 0 to 0.2, one character = 0.0040
     p ~ 0.034 |        o#                                         |
     p ~ 0.049 |            @                                      |
     p ~ 0.056 |            # o                                    |
     p ~ 0.062 |               @                                   |
     p ~ 0.067 |                 @                                 |
     p ~ 0.072 |                  o#                               |
     p ~ 0.077 |                   o#                              |
     p ~ 0.084 |                     @                             |
     p ~ 0.096 |                       #o                          |
     p ~ 0.157 |                                       o#          |
   our table = scikit-learn's calibration_curve: True
   c) the scores on the three sets (ECE and MCE on 10 quantile bins):
   training (the model's own 77,867)  mean p 0.0753  late 0.0753 | ECE 0.0029  MCE 0.0083  Brier 0.06841  log loss 0.2595  AUC 0.6234
   validation, Mar-May (the copy)     mean p 0.0706  late 0.1011 | ECE 0.0352  MCE 0.0973  Brier 0.08943  log loss 0.3199  AUC 0.6604
   exam, Jun-Aug                      mean p 0.0896  late 0.0361 | ECE 0.0535  MCE 0.1095  Brier 0.03729  log loss 0.1689  AUC 0.7343
   d) Brier = reliability - resolution + uncertainty (10 quantile bins):
   training (the model's own 77,867)  Brier 0.06841 = 0.00001 - 0.00110 + 0.06961 (+ -0.00011 within bins); scikit-learn 0.06841
   validation, Mar-May (the copy)     Brier 0.08943 = 0.00185 - 0.00306 + 0.09086 (+ -0.00022 within bins); scikit-learn 0.08943
   exam, Jun-Aug                      Brier 0.03729 = 0.00335 - 0.00091 + 0.03482 (+ 0.00004 within bins); scikit-learn 0.03729
   e) a constant forecast for every order, on the exam:
     always the exam's own share, 0.0361 (hindsight)    Brier 0.03482
     always the training share, 0.0753                  Brier 0.03635
   f) the ECE depends on the bins (equal width / equal count):
     training     5 bins 0.0003 / 0.0021   10 bins 0.0006 / 0.0029   20 bins 0.0023 / 0.0051   50 bins 0.0044 / 0.0062  100 bins 0.0047 / 0.0088
     validation   5 bins 0.0305 / 0.0317   10 bins 0.0306 / 0.0352   20 bins 0.0307 / 0.0357   50 bins 0.0336 / 0.0365  100 bins 0.0336 / 0.0374
     exam         5 bins 0.0535 / 0.0535   10 bins 0.0535 / 0.0535   20 bins 0.0535 / 0.0535   50 bins 0.0535 / 0.0543  100 bins 0.0538 / 0.0544

3. A model that is too sure of itself (made on purpose)
   1,000 orders bought before 2018-03-01 (seed 0), 3 inputs + 60 noise columns (seed 1), no penalty
   its own 1,000 training orders  0.6 <= p < 0.8:   0 orders, late  0; p >= 0.5:   1 orders, mean p 0.537, late   0 (0.000); highest p 0.5367
   validation, Mar-May            0.6 <= p < 0.8:  21 orders, late  5; p >= 0.5:  63 orders, mean p 0.586, late  13 (0.206); highest p 0.8278
   exam, Jun-Aug                  0.6 <= p < 0.8:  32 orders, late  3; p >= 0.5: 105 orders, mean p 0.582, late  11 (0.105); highest p 0.9689
   its reliability table on the validation months (10 bins of equal width):
     bin               orders   late  mean p  share late   gap
     0.0000 - 0.1000   15,259  1,365  0.0431      0.0895  0.0463
     0.1000 - 0.2000    3,637    446  0.1385      0.1226  0.0159
     0.2000 - 0.3000    1,111    176  0.2408      0.1584  0.0824
     0.3000 - 0.4000      349     53  0.3430      0.1519  0.1912
     0.4000 - 0.5000      131     24  0.4402      0.1832  0.2570
     0.5000 - 0.6000       40      8  0.5393      0.2000  0.3393
     0.6000 - 0.7000       19      5  0.6442      0.2632  0.3811
     0.7000 - 0.8000        2      0  0.7150      0.0000  0.7150
     0.8000 - 0.9000        2      0  0.8232      0.0000  0.8232
     0.9000 - 1.0000        0      -       -           -     -
     promised o, happened #; axis 0 to 1.0, one character = 0.0200
     p ~ 0.043 |  o #                                              |
     p ~ 0.139 |      #o                                           |
     p ~ 0.241 |        #   o                                      |
     p ~ 0.343 |        #        o                                 |
     p ~ 0.440 |         #            o                            |
     p ~ 0.539 |          #                o                       |
     p ~ 0.644 |             #                  o                  |
     p ~ 0.715 |#                                   o              |
     p ~ 0.823 |#                                        o         |
   own training orders                mean p 0.0699  late 0.0700 | ECE 0.0143  MCE 0.0330  Brier 0.06084  log loss 0.2275  AUC 0.7375
   validation                         mean p 0.0800  late 0.1011 | ECE 0.0471  MCE 0.1139  Brier 0.09367  log loss 0.3495  AUC 0.5834
   exam                               mean p 0.0915  late 0.0361 | ECE 0.0560  MCE 0.2444  Brier 0.04350  log loss 0.1837  AUC 0.6317
   ECE on 10 bins of equal width: validation 0.0477, exam 0.0554

4. Repair on a calibration set: half of the validation months
   calibration set: 10,275 validation orders (0.0989 late); check set: the other 10,275 (0.1033 late); seed 2
   the model of the phase (copy before March)
     Platt: a = 1.3937, b = 1.3602 (72 steps); isotonic: 35 corners
     p = 0.0769: logit -2.4852; a x logit + b = -2.1034; Platt 0.1088; isotonic 0.1110
     p = 0.2: logit -1.3863; a x logit + b = -0.5719; Platt 0.3608; isotonic 0.3333
     p = 0.65: logit 0.6190; a x logit + b = 2.2229; Platt 0.9023; isotonic 1.0000
     scikit-learn CalibratedClassifierCV(method='sigmoid'): largest difference on the exam 8.7e-09
     scikit-learn CalibratedClassifierCV(method='isotonic'): largest difference on the exam 5.6e-17
     scikit-learn IsotonicRegression: largest difference 5.6e-17
     on the check half:
   before                             mean p 0.0707  late 0.1033 | ECE 0.0360  MCE 0.0921  Brier 0.09126  log loss 0.3252  AUC 0.6584
   Platt scaling                      mean p 0.0993  late 0.1033 | ECE 0.0120  MCE 0.0268  Brier 0.08945  log loss 0.3165  AUC 0.6584
   isotonic regression                mean p 0.0998  late 0.1033 | ECE 0.0049  MCE 0.0158  Brier 0.08938  log loss 0.3158  AUC 0.6569
     (60 orders got exactly 0 from isotonic, 0 of them late; scikit-learn's log loss of isotonic 0.3158)
     on the exam:
   before                             mean p 0.0767  late 0.0361 | ECE 0.0405  MCE 0.0744  Brier 0.03579  log loss 0.1618  AUC 0.7308
   Platt scaling                      mean p 0.1108  late 0.0361 | ECE 0.0747  MCE 0.1748  Brier 0.04096  log loss 0.1846  AUC 0.7308
   isotonic regression                mean p 0.1144  late 0.0361 | ECE 0.0782  MCE 0.2334  Brier 0.04188  log loss 0.1883  AUC 0.7223
     (121 orders got exactly 0 from isotonic, 0 of them late; scikit-learn's log loss of isotonic 0.1883)
   the model that is too sure
     Platt: a = 0.2838, b = -1.4305 (61 steps); isotonic: 38 corners
     p = 0.0769: logit -2.4852; a x logit + b = -2.1358; Platt 0.1057; isotonic 0.1024
     p = 0.2: logit -1.3863; a x logit + b = -1.8239; Platt 0.1390; isotonic 0.1483
     p = 0.65: logit 0.6190; a x logit + b = -1.2548; Platt 0.2219; isotonic 0.4286
     scikit-learn CalibratedClassifierCV(method='sigmoid'): largest difference on the exam 1.2e-09
     scikit-learn CalibratedClassifierCV(method='isotonic'): largest difference on the exam 2.8e-17
     scikit-learn IsotonicRegression: largest difference 2.8e-17
     on the check half:
   before                             mean p 0.0801  late 0.1033 | ECE 0.0496  MCE 0.1164  Brier 0.09573  log loss 0.3551  AUC 0.5851
   Platt scaling                      mean p 0.0990  late 0.1033 | ECE 0.0074  MCE 0.0203  Brier 0.09187  log loss 0.3281  AUC 0.5851
   isotonic regression                mean p 0.0991  late 0.1033 | ECE 0.0074  MCE 0.0146  Brier 0.09203  log loss 0.3285  AUC 0.5855
     (2 orders got exactly 0 from isotonic, 0 of them late; scikit-learn's log loss of isotonic 0.3285)
     on the exam:
   before                             mean p 0.0915  late 0.0361 | ECE 0.0560  MCE 0.2444  Brier 0.04350  log loss 0.1837  AUC 0.6317
   Platt scaling                      mean p 0.1025  late 0.0361 | ECE 0.0663  MCE 0.0960  Brier 0.03911  log loss 0.1834  AUC 0.6317
   isotonic regression                mean p 0.1032  late 0.0361 | ECE 0.0671  MCE 0.1207  Brier 0.03952  log loss 0.1842  AUC 0.6276
     (7 orders got exactly 0 from isotonic, 0 of them late; scikit-learn's log loss of isotonic 0.1842)

5. The threshold again: the break-even formula on calibrated probabilities
   model of the phase, as it is                 formula p >= 0.0769: calls 10,805, saving R$  -15,805 | cheapest p >= 0.1267: calls 2,475, saving R$  2,575
                                                ECE 0.0535; orders with 0.05 <= p < 0.0769: 4,745, mean p 0.0641, really late 0.0139
   copy before March, as it is                  formula p >= 0.0769: calls  8,346, saving R$   -6,110 | cheapest p >= 0.0983: calls 3,090, saving R$  1,840
                                                ECE 0.0405; orders with 0.05 <= p < 0.0769: 6,962, mean p 0.0642, really late 0.0151
   copy + Platt from the spring half            formula p >= 0.0769: calls 13,143, saving R$  -24,830 | cheapest p >= 0.1508: calls 3,090, saving R$  1,840
                                                ECE 0.0747; orders with 0.05 <= p < 0.0769: 3,331, mean p 0.0643, really late 0.0096
   copy + isotonic from the spring half         formula p >= 0.0769: calls 12,696, saving R$  -23,180 | cheapest p >= 0.1925: calls 3,136, saving R$  1,610
                                                ECE 0.0782; orders with 0.05 <= p < 0.0769:   991, mean p 0.0686, really late 0.0182
   copy + Platt from the other exam half (*)    formula p >= 0.0769: calls  1,128, saving R$     -115 | cheapest p >= 0.0519: calls 2,867, saving R$  1,850
                                                ECE 0.0150; orders with 0.05 <= p < 0.0769: 2,019, mean p 0.0594, really late 0.0901
   copy + isotonic from the other exam half (*) formula p >= 0.0769: calls  3,690, saving R$    1,245 | cheapest p >= 0.0816: calls 2,888, saving R$  1,615
                                                ECE 0.0038; orders with 0.05 <= p < 0.0769: 2,293, mean p 0.0622, really late 0.0615
   (*) hindsight: learned on summer orders whose answers are known only afterwards

6. Why advertising cares (made-up numbers)
   calibrated    predicted click chance 0.020: bid R$ 0.040 per showing, 1,000,000 showings cost R$ 40,000, the clicks are worth R$ 40,000
   20% too sure  predicted click chance 0.024: bid R$ 0.048 per showing, 1,000,000 showings cost R$ 48,000, the clicks are worth R$ 40,000
```
