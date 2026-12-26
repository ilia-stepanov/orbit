# Results: Rare classes

Three runs of `rare_classes.py` on this server on 2026-12-26 (NumPy 2.5.5, scikit-learn 1.10.0, pandas 3.1.2, Python 3.12), 281, 387 and 264 seconds (the server is shared, and other jobs were running). Every random step has a fixed seed (0, or 0 to 9 in part 9), and the three runs printed the same numbers except the timings (checked with `diff`). The third run is printed in full below.

```bash
# the data, once (73,231,184 bytes, no account needed; see 'ROC or precision-recall?')
mkdir -p data/raw/creditcard
curl -L -o data/raw/creditcard/dataset_1597.pq https://data.openml.org/datasets/0000/1597/dataset_1597.pq

uv run python labs/098-rare-classes/rare_classes.py     # every number of the page
uv run pytest tests/test_fraud_imbalance.py tests/test_fraud_data.py
```

## Training times of the three runs (part 2, each the median of 5 fits)

| Way | Rows | Run 1 | Run 2 | Run 3 | Median |
|---|---|---|---|---|---|
| as it is | 224,865 | 0.454 s | 2.096 s | 0.490 s | **0.490 s** |
| weights balanced | 224,865 | 0.951 s | 3.706 s | 0.767 s | **0.951 s** |
| weight 10 on frauds | 224,865 | 0.501 s | 2.059 s | 0.505 s | **0.505 s** |
| under 1 in 50 | 4,904 | 0.023 s | 0.026 s | 0.023 s | **0.023 s** |
| under to 1:1 | 830 | 0.014 s | 0.029 s | 0.014 s | **0.014 s** |
| over (repeat frauds) | 448,900 | 3.723 s | 12.928 s | 3.146 s | **3.723 s** |
| SMOTE (+ making the rows) | 448,900 | 3.097 + 0.34 s | 10.608 + 0.49 s | 3.383 + 0.34 s | **3.383 + 0.34 s** |

Run 2 ran while the server was busy (load average about 40): every full-data fit was about four times slower, the small undersampled fits barely. Plain against undersampled 1 in 50: 19.7, 80.6 and 21.3 times faster; median about 20.

## The numbers the next pages of the phase can reuse

- **"balanced" weights** on the training payments: fraud 224,865 / (2 x 415) = 270.92, legitimate 224,865 / (2 x 224,450) = 0.50092; ratio 540.8; beta = w_0 / w_1 = 0.001849.
- **Ranking on the exam** (77 frauds; paired bootstrap, 1,000 draws, seed 0): AP plain 0.7436; balanced 0.7664 (difference -0.0235 to +0.0721); weight 10 0.7691 (+0.0107 to +0.0429); under 1 in 50 0.6776; under to 1:1 0.3672; oversampling 0.7658; SMOTE 0.7740. ROC-AUC 0.9785 to 0.9866, every paired interval touching 0.
- **Another period** (train hours 0-32, score hours 32-40, 59 frauds): AP plain 0.6257; balanced 0.7602 (+0.0645 to +0.2206); oversampling 0.7606; SMOTE 0.7593; under to 1:1 0.1512.
- **Probabilities on the exam** (share of frauds 0.00128): mean p plain 0.00141, balanced 0.07881 (0.00187 after the correction); log loss 0.00301 against 0.10641 (constant 0.00984); above 0.5: 48 against 1,650.
- **Recall 0.8**: plain threshold 0.0473 (44 false alarms), balanced 0.9926 (40).
- **Cost** (missed fraud 125 euros, blocked legitimate payment 5, break-even 0.0385; blocking nobody 9,625): plain at the break-even saves 7,505; balanced raw at the break-even -116,035; balanced corrected 7,375.

## The full output (run 3)

```
1. The training payments and the weights that class_weight='balanced' computes
   224,865 payments: 224,450 legitimate, 415 frauds (base rate 0.00185)
   weight of a fraud      n / (2 x n_1) = 224,865 / (2 x 415) = 270.92
   weight of a legitimate n / (2 x n_0) = 224,865 / (2 x 224,450) = 0.50092
   scikit-learn compute_class_weight: 0.50092 and 270.92
   total weight: frauds 112,432.5, legitimate 112,432.5 (each n / 2)
   one fraud counts like 540.8 legitimate payments (= n_0 / n_1); beta = w_0 / w_1 = 0.001849

2. Seven ways to train the same model (alpha=1.0, max_iter=1000), seed 0
   way                      rows      frauds  fraud share  beta      rounds  train s (median of 5)
   as it is                 224,865       415     0.0018  1.000000     17  0.490
   weights balanced         224,865       415     0.0018  0.001849     32  0.767
   weight 10 on frauds      224,865       415     0.0018  0.100000     17  0.505
   under 1 in 50              4,904       415     0.0846  0.020000     22  0.023
   under to 1:1                 830       415     0.5000  0.001849     24  0.014
   over (repeat frauds)     448,900   224,450     0.5000  0.001849     73  3.146
   SMOTE                    448,900   224,450     0.5000  0.001849     66  3.383 + 0.34 s to make the rows
   one SMOTE fraud, worked on two of the 29 scaled columns (V14 and V17):
   start (-5.452, -5.553), neighbour (-3.982, -8.365), step u = 0.270: new = start + u x (neighbour - start) = (-5.056, -6.311)

3. The ranking on the exam: bootstrap draws (seed 0), the same draws for every way
   way                     ROC-AUC  95% interval   minus plain (paired 95%)
   as it is                0.9785  0.9610-0.9933
   weights balanced        0.9866  0.9761-0.9953  +0.0081 (-0.0003 to +0.0201)
   weight 10 on frauds     0.9841  0.9716-0.9941  +0.0056 (-0.0009 to +0.0140)
   under 1 in 50           0.9849  0.9730-0.9946  +0.0065 (-0.0025 to +0.0182)
   under to 1:1            0.9850  0.9729-0.9943  +0.0066 (-0.0040 to +0.0208)
   over (repeat frauds)    0.9865  0.9759-0.9954  +0.0081 (-0.0004 to +0.0202)
   SMOTE                   0.9864  0.9758-0.9951  +0.0079 (+0.0000 to +0.0191)
   way                     AP      95% interval   minus plain (paired 95%)   share of draws better
   as it is                0.7436  0.6517-0.8329
   weights balanced        0.7664  0.6616-0.8643  +0.0228 (-0.0235 to +0.0721)   0.82
   weight 10 on frauds     0.7691  0.6829-0.8548  +0.0255 (+0.0107 to +0.0429)   1.00
   under 1 in 50           0.6776  0.5690-0.8009  -0.0660 (-0.1196 to -0.0005)   0.02
   under to 1:1            0.3672  0.2755-0.4933  -0.3764 (-0.4459 to -0.2838)   0.00
   over (repeat frauds)    0.7658  0.6614-0.8643  +0.0222 (-0.0250 to +0.0716)   0.82
   SMOTE                   0.7740  0.6721-0.8685  +0.0305 (-0.0133 to +0.0768)   0.92
   (1,000 draws, seed 0, 107 s)

4. The probabilities on the exam
   share of frauds: exam 0.00128, training 0.00185; a model that always says the exam's share scores:
   log loss 0.00984, Brier 0.001283 (the floor any useful model must beat)
   way                     mean p     log loss  (ours)    Brier      (ours)      > 0.5  frauds among them  precision  recall
   as it is                0.00141  0.00301  (0.00301)  0.000549 (0.000549)      48      44             0.9167     0.5714
   weights balanced        0.07881  0.10641  (0.10641)  0.023879 (0.023879)   1,650      70             0.0424     0.9091
   weight 10 on frauds     0.00426  0.00515  (0.00515)  0.000694 (0.000694)      84      58             0.6905     0.7532
   under 1 in 50           0.01376  0.01714  (0.01714)  0.002173 (0.002173)     166      61             0.3675     0.7922
   under to 1:1            0.08729  0.12898  (0.12898)  0.027867 (0.027867)   1,800      69             0.0383     0.8961
   over (repeat frauds)    0.07852  0.10593  (0.10593)  0.023795 (0.023795)   1,661      70             0.0421     0.9091
   SMOTE                   0.07348  0.10320  (0.10320)  0.023716 (0.023716)   1,648      69             0.0419     0.8961

5. Moving the threshold: the same operating point from every way
   recall 0.8 (62 of the 77 frauds): the highest threshold that reaches it
   way                     threshold   TP   FP  false alarms per fraud caught
   as it is                0.047306   62   44  0.71
   weights balanced        0.992595   62   40  0.65
   weight 10 on frauds     0.279670   62   53  0.85
   under 1 in 50           0.476557   62  108  1.74
   under to 1:1            0.939692   62  256  4.13
   over (repeat frauds)    0.992487   62   41  0.66
   SMOTE                   0.995230   62   47  0.76
   the 'balanced' model at 0.5 flags 1,650 payments: 70 frauds, 1,580 legitimate
   the plain model's 1,650 highest (threshold 0.003112): 67 frauds, 1,583 legitimate

6. The prior-shift correction p = beta x p_s / (beta x p_s - p_s + 1)
   worked: under 1 in 50, beta = 0.020000; p_s = 0.5 -> 0.0200 x 0.5 / (0.0200 x 0.5 - 0.5 + 1) = 0.0196
            p_s = 0.1 -> 0.0022
            p_s = 0.9 -> 0.1525
            p_s = 0.99 -> 0.6644
   check: the same as adding ln(beta) = -3.9120 to the model's score; largest difference on the exam 2.8e-15
   inside the model: bias (scaled inputs), its rise over the plain bias, ln(1 / beta), cosine of the weights with the plain weights
   as it is                bias  -8.4125  rise +0.0000  ln(1/beta) 0.0000  cosine 1.0000
   weights balanced        bias  -3.4129  rise +4.9995  ln(1/beta) 6.2931  cosine 0.6094
   weight 10 on frauds     bias  -6.7515  rise +1.6609  ln(1/beta) 2.3026  cosine 0.9134
   under 1 in 50           bias  -3.9759  rise +4.4366  ln(1/beta) 3.9120  cosine 0.8229
   under to 1:1            bias   4.1241  rise +12.5366  ln(1/beta) 6.2931  cosine 0.8040
   over (repeat frauds)    bias  12.6230  rise +21.0355  ln(1/beta) 6.2931  cosine 0.5928
   SMOTE                   bias  14.0377  rise +22.4501  ln(1/beta) 6.2931  cosine 0.6291
   way                     beta       mean p before -> after   log loss after  Brier after  median |after - plain|  ranking changed
   as it is                1.000000  0.00141 -> 0.00141        0.00301         0.000549     0.000000            no
   weights balanced        0.001849  0.07881 -> 0.00187        0.00415         0.000701     0.000139            no
   weight 10 on frauds     0.100000  0.00426 -> 0.00132        0.00270         0.000496     0.000105            no
   under 1 in 50           0.020000  0.01376 -> 0.00144        0.00372         0.000619     0.000123            no
   under to 1:1            0.001849  0.08729 -> 0.00249        0.00875         0.001441     0.000136            no
   over (repeat frauds)    0.001849  0.07852 -> 0.00186        0.00411         0.000697     0.000140            no
   SMOTE                   0.001849  0.07348 -> 0.00195        0.00448         0.000731     0.000147            no

7. A threshold chosen by cost (prices with Ada, euros per payment)
   caught 0, false block 5, missed 125, let through 0: break-even = 5 / (5 + 125) = 0.0385
   blocking nobody costs 77 x 125 = 9,625 euros on the exam
   decision                              blocked  frauds  legit  cost    saved
   as it is, at the break-even               111     62     49   2,120   7,505
   balanced, at the break-even            25,209     77  25,132  125,660  -116,035
   balanced, at 0.5                        1,650     70  1,580   8,775     850
   balanced, corrected, at break-even        163     63    100   2,250   7,375
   under 1 in 50, at the break-even        3,846     70  3,776  19,755  -10,130
   under 1 in 50, corrected, break-even      134     61     73   2,365   7,260
   SMOTE, corrected, at break-even           181     63    118   2,340   7,285
   the break-even on the balanced model's own scale: 0.9558
   cheapest threshold in hindsight (looks at the exam's answers: an upper bound):
   as it is                threshold 0.047306  blocked  106  frauds 62  cost 2,095  saved 7,530
   weights balanced        threshold 0.992595  blocked  102  frauds 62  cost 2,075  saved 7,550
   under 1 in 50           threshold 0.452990  blocked  178  frauds 64  cost 2,195  saved 7,430
   SMOTE                   threshold 0.995230  blocked  109  frauds 62  cost 2,110  saved 7,515

8. Another period: train on hours 0 to 32, score hours 32 to 40 (seed 0)
   training 162,525 payments, 356 frauds; scored 62,340 payments, 59 frauds
   way                     ROC-AUC  95% interval   minus plain (paired 95%)
   as it is                0.9709  0.9444-0.9920
   weights balanced        0.9733  0.9466-0.9947  +0.0023 (-0.0063 to +0.0116)
   weight 10 on frauds     0.9727  0.9488-0.9924  +0.0018 (-0.0060 to +0.0093)
   under 1 in 50           0.9761  0.9517-0.9949  +0.0052 (-0.0043 to +0.0182)
   under to 1:1            0.9694  0.9385-0.9924  -0.0015 (-0.0144 to +0.0141)
   over (repeat frauds)    0.9726  0.9453-0.9945  +0.0017 (-0.0074 to +0.0111)
   SMOTE                   0.9676  0.9399-0.9931  -0.0033 (-0.0189 to +0.0077)
   way                     AP      95% interval   minus plain (paired 95%)   share of draws better
   as it is                0.6257  0.4947-0.7365
   weights balanced        0.7602  0.6498-0.8622  +0.1345 (+0.0645 to +0.2206)   1.00
   weight 10 on frauds     0.7080  0.5866-0.8135  +0.0823 (+0.0447 to +0.1268)   1.00
   under 1 in 50           0.5005  0.3653-0.6588  -0.1252 (-0.2195 to -0.0128)   0.01
   under to 1:1            0.1512  0.1013-0.2208  -0.4745 (-0.5538 to -0.3811)   0.00
   over (repeat frauds)    0.7606  0.6506-0.8628  +0.1349 (+0.0647 to +0.2216)   1.00
   SMOTE                   0.7593  0.6508-0.8599  +0.1336 (+0.0668 to +0.2138)   1.00
   (1,000 draws, seed 0, 105 s)

9. Undersampling depends on luck: seeds 0 to 9
   under 1 in 50   ROC-AUC 0.9821 to 0.9864   AP 0.6658 to 0.7625 (median 0.7045)
   under to 1:1    ROC-AUC 0.9816 to 0.9861   AP 0.3059 to 0.5861 (median 0.3699)

```
