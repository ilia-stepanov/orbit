# Results: ROC or precision-recall?

Three runs of `roc_or_pr.py` on this server on 2026-12-26 (NumPy 2.5.5, scikit-learn 1.10.0, pandas 3.1.2, Python 3.12, PostgreSQL 19 with the Olist shop for part 5), about 25 seconds each. Every random step has a fixed seed (0 or 6, written next to each step), and the three runs printed the same numbers except the two timings (checked with `diff`): training 0.47, 0.54 and 0.48 s (each a median of 3 fits); the 1,000 bootstrap draws 15.8, 15.7 and 15.9 s. The third run is printed in full below.

```bash
# the data, once (73,231,184 bytes, no account needed)
mkdir -p data/raw/creditcard
curl -L -o data/raw/creditcard/dataset_1597.pq https://data.openml.org/datasets/0000/1597/dataset_1597.pq

uv run python -m orbit.models.fraud.data                      # the split, in three lines
uv run python labs/097-roc-or-precision-recall/roc_or_pr.py    # every number of the page
uv run pytest tests/test_scratch_metrics_pr.py tests/test_fraud_data.py
```

## The data, as checked

- File `dataset_1597.pq` from OpenML dataset 1597 (https://www.openml.org/d/1597; Parquet at https://data.openml.org/datasets/0000/1597/dataset_1597.pq, 73,231,184 bytes, the same size as the server's `Content-Length`; SHA-256 `b7efcb35a428bbe22347a05d2437d9177bab07ce61e51214a17bec584ad9496d`). OpenML's description: 284,807 instances, 31 features, 0 missing values, minority class 492, majority 284,315; licence "Public"; creators Andrea Dal Pozzolo, Olivier Caelen, Gianluca Bontempi; uploaded 2015-06-25.
- The original page, Kaggle's *Credit Card Fraud Detection* by Machine Learning Group - ULB (https://www.kaggle.com/datasets/mlg-ulb/creditcardfraud), read on 2026-12-26: license "Database: Open Database, Contents: Database Contents" (ODbL with DbCL), last updated 2018-03-23; it recommends measuring with the Area Under the Precision-Recall Curve, "Confusion matrix accuracy is not meaningful for unbalanced classification".
- Cite: Andrea Dal Pozzolo, Olivier Caelen, Reid A. Johnson and Gianluca Bontempi, *Calibrating Probability with Undersampling for Unbalanced Classification*, IEEE Symposium on Computational Intelligence and Data Mining (CIDM), 2015.

## The numbers the next pages of the phase can reuse

- **Split** (`orbit.models.fraud.data.split_by_time`, cut `CUT_SECONDS` = 144,000 s = hour 40 of 48): training 224,865 payments, 415 frauds (0.185%, one in 542); exam 59,942 payments, 77 frauds (0.128%, one in 778). Training share 0.790.
- **The plain model** (`orbit.models.fraud.model.build_pipeline()`: StandardScaler + LogisticRegression, alpha=1.0 default L2, max_iter=1000; features V1-V28 and Amount): 17 solver rounds, about 0.5 s. Exam: **ROC-AUC 0.9785** (95% bootstrap 0.9610 to 0.9933), **average precision 0.7436** (0.6517 to 0.8329); alpha=0 gives 0.9781 and 0.7415. Threshold 0.5 flags 48 payments, 44 frauds.
- **Operating points** (exam, highest threshold reaching the recall): recall 0.8: threshold 0.0473, TP 62, FP 44, precision 0.5849, 0.71 false alarms per fraud caught, FPR 0.00073; recall 0.9: threshold 0.00226, TP 70, FP 2,563, precision 0.0266, 36.6 per catch, FPR 0.0428.

## The full output

```
0. Eight made-up orders: 3 positives, 5 negatives, sorted from the highest score down
   threshold  TP  FP  precision TP/(TP+FP)  recall TP/3  gain in recall  gain x precision
   >= 0.9     1   0   1/1 = 1.000           0.333        0.333           0.3333
   >= 0.8     1   1   1/2 = 0.500           0.333        0.000           0.0000
   >= 0.7     2   1   2/3 = 0.667           0.667        0.333           0.2222
   >= 0.6     3   2   3/5 = 0.600           1.000        0.333           0.2000
   >= 0.4     3   3   3/6 = 0.500           1.000        0.000           0.0000
   >= 0.3     3   4   3/7 = 0.429           1.000        0.000           0.0000
   >= 0.2     3   5   3/8 = 0.375           1.000        0.000           0.0000
   (D and E tie at 0.6: one step, which catches E and passes D together)
   AP = 1/3 x 1 + 1/3 x 0.667 + 1/3 x 0.6 = 0.7556; mean precision at the positives 0.7556; scikit-learn average_precision_score 0.7556
   curve equal to scikit-learn's precision_recall_curve: True
   trapezoids under the PR curve 0.7389 (scikit-learn auc(recall, precision) 0.7389); ROC-AUC 0.8333; base rate 3/8 = 0.375

1. The fraud data
   file dataset_1597.pq: 73,231,184 bytes (73.2 MB); 284,807 payments x 31 columns
   missing values 0; rows that copy an earlier row 1,081; Amount 0.00 to 25,691.16
   all        284,807 payments   492 frauds  base rate 0.00173 (one in 579)  hours 0.0 to 48.0
   training   224,865 payments   415 frauds  base rate 0.00185 (one in 542)  hours 0.0 to 40.0
   exam        59,942 payments    77 frauds  base rate 0.00128 (one in 778)  hours 40.0 to 48.0
   cut at 144,000 s = hour 40; training share 0.790

2. The plain model: StandardScaler + LogisticRegression (alpha=1.0, max_iter=1000)
   trained on 224,865 payments in 0.48 s (median of 3), 17 solver rounds
   exam 59,942 payments: 77 frauds, 59,865 legitimate; 58,418 distinct probabilities
   ROC-AUC            ours 0.9785   scikit-learn roc_auc_score 0.9785
   average precision  ours 0.7436   (mean precision at the frauds 0.7436)   scikit-learn average_precision_score 0.7436
   a coin (random scores, seed 0): ROC-AUC 0.4913, average precision 0.00129; base rate 0.00128
   above the floor: AP / base rate = 579 times
   without regularization (alpha=0): ROC-AUC 0.9781, average precision 0.7415
   on its own training payments: ROC-AUC 0.9789, average precision 0.7672 (base rate 0.00185)
   threshold 0.5 (predict()): 48 flagged, 44 of them frauds
   1,000 bootstrap draws of the exam (seed 0, 15.9 s): ROC-AUC 95% interval 0.9610 to 0.9933; average precision 0.6517 to 0.8329

3. The top of the exam list: the walk that builds the PR curve
   step  probability  fraud?  TP  FP  precision  recall
      1  0.999923     yes     1   0  1.000      0.0130
      2  0.999922     yes     2   0  1.000      0.0260
      3  0.999892     yes     3   0  1.000      0.0390
      4  0.999849     yes     4   0  1.000      0.0519
      5  0.999800     yes     5   0  1.000      0.0649
      6  0.999790     yes     6   0  1.000      0.0779
      7  0.999707     yes     7   0  1.000      0.0909
      8  0.999289     yes     8   0  1.000      0.1039
      9  0.999242     yes     9   0  1.000      0.1169
     10  0.998929     yes    10   0  1.000      0.1299
     11  0.998897     yes    11   0  1.000      0.1429
     12  0.998668     yes    12   0  1.000      0.1558
   ... 58,418 steps in all; the last: TP 77, FP 59,865, precision 0.00128

4. The two curves at the same thresholds
   recall target  threshold   TP  FP      FPR (ROC)  precision (PR)  false alarms per fraud caught
   0.50           0.626701   39      3  0.00005    0.9286             0.08
   0.60           0.314293   47     13  0.00022    0.7833             0.28
   0.70           0.125406   54     21  0.00035    0.7200             0.39
   0.80           0.047306   62     44  0.00073    0.5849             0.71
   0.85           0.007374   66    313  0.00523    0.1741             4.74
   0.90           0.002257   70  2,563  0.04281    0.0266            36.61
   0.95           0.000708   74 10,537  0.17601    0.0070           142.39
   1.00           0.000275   77 24,901  0.41595    0.0031           323.39
   the ROC curve (x = FPR, y = recall):
   1.00 |             **************************************
        |   **********                                      
        | **                                                
        |                                                   
   0.75 |                                                   
        |                                                   
        |                                                   
        |                                                   
   0.50 |                                                   
        |                                                   
        |                                                   
        |                                                   
   0.25 |                                                   
        |                                                   
        |                                                   
        |                                                   
   0.00 |*                                                  
        ---------------------------------------------------
        0                     FPR 0.5                 1
   the PR curve (x = recall, y = precision):
   1.00 |**********          *****                          
        |          **********     ***                       
        |                            *                      
        |                             **                    
   0.75 |                               ***                 
        |                                  **               
        |                                    ***            
        |                                       *           
   0.50 |                                                   
        |                                        *          
        |                                                   
        |                                         *         
   0.25 |                                                   
        |                                          *        
        |                                                   
        |                                           **      
   0.00 |                                             ******
        ---------------------------------------------------
        0                     recall 0.5                 1

5. The same kind of model on the late-delivery exam
   model              examples  positives  base rate  ROC-AUC  AP      AP / base rate  coin AP
   fraud (Orbit Pay)    59,942         77  0.00128    0.9785   0.7436     578.9       0.00129
   late delivery        18,603        672  0.03612    0.7343   0.0840       2.3       0.03607
   late delivery, recall 0.8: threshold 0.0908, TP 538, FP 7,505, precision 0.0669, 13.9 needless calls per late order caught

6. The base rate changes, the scores do not (the fraud exam)
   exam version                    payments  frauds  base rate   ROC-AUC  AP      coin AP   at recall 0.8: precision, false alarms per catch
   every legitimate payment x10     598,727      77  0.00013   0.9785   0.5112  0.00013   0.1235, 7.097
   as it is                          59,942      77  0.00128   0.9785   0.7436  0.00129   0.5849, 0.710
   1 in 10 legitimate kept            6,050      77  0.01273   0.9780   0.8623  0.01236   0.9538, 0.048
   1 in 100 legitimate kept             676      77  0.11391   0.9773   0.9319  0.11175   1.0000, 0.000
   1 in 778 legitimate kept             164      77  0.46951   0.9790   0.9805  0.46133   1.0000, 0.000

7. Two groups with different base rates (the fraud exam, one model)
   group                   payments  frauds  base rate  ROC-AUC  AP      AP / base rate
   under 1 euro               4,054      21  0.00518    0.9955   0.9137       176
   1 euro or more            55,888      56  0.00100    0.9711   0.7081       707
   all                       59,942      77  0.00128    0.9785   0.7436       579

8. Why not trapezoids: the area under the PR curve with straight lines
   scores                          AP      trapezoids  (scikit-learn auc(recall, precision))
   the model's probabilities       0.7436  0.7427      (0.7427)
   its yes/no answers at 0.5       0.5244  0.7443      (0.7443)
   one score for everybody         0.0013  0.5006      (0.5006)
```
