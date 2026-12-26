# Results: ROC-AUC by hand

Three runs of `roc_auc.py` on this server on 2026-12-26 (NumPy 2.5.5, scikit-learn 1.10.0, Python 3.12, PostgreSQL 19 with the Olist shop), about 15 seconds each. Every random step has a fixed seed (0 to 4, written next to each step), and the three runs printed the same numbers except the timings (checked with `diff`). The timings are medians of 5 runs inside the script (3 for the plain-Python loops); the server is shared, so they moved by a few per cent between the runs (pairs on 80,000 made-up orders: 1,211, 1,275 and 1,258 ms). The third run is printed in full below.

```bash
uv run python labs/096-roc-auc-by-hand/roc_auc.py     # about 15 seconds
uv run pytest tests/test_scratch_metrics_roc.py        # 64 tests
uv run pytest gym/096-roc-auc-by-hand                  # your task
```

## The numbers the next pages of the phase can reuse

- **Model and exam:** the model of the phase (see `labs/094-precision-and-recall/results.md`): 18,603 exam orders, 672 late, 17,931 on time, 12,049,632 (late, on-time) pairs, 18,572 distinct probabilities (a few orders share one).
- **ROC-AUC = 0.734282**, the same by trapezoids, by ranks (U = 8,847,822 pairs won), by all pairs, and in scikit-learn's `roc_auc_score`. 95% bootstrap interval 0.7178 to 0.7509 (1,000 draws, seed 0).
- **Points on the curve** (FPR, TPR): threshold 0.5 (0.0001, 0.0030); Leo's 930 calls (0.0476, 0.1131); best F1, top 4,640 (0.2370, 0.5818); threshold 0.1 (0.3240, 0.6979).

## The full output

```
0. Eight made-up orders: 3 late, 5 on time, sorted from the highest score down
   order  score  truth    | threshold  TP  FP  TPR     FPR
   A      0.9    late     | >= 0.9     1   0   1/3=0.333 0/5=0.0
   B      0.8    on time  | >= 0.8     1   1   1/3=0.333 1/5=0.2
   C      0.7    late     | >= 0.7     2   1   2/3=0.667 1/5=0.2
   D      0.6    on time  | >= 0.6     2   2   2/3=0.667 2/5=0.4
   E      0.6    late     | >= 0.6     3   2   3/3=1.000 2/5=0.4
   F      0.4    on time  | >= 0.4     3   3   3/3=1.000 3/5=0.6
   G      0.3    on time  | >= 0.3     3   4   3/3=1.000 4/5=0.8
   H      0.2    on time  | >= 0.2     3   5   3/3=1.000 5/5=1.0
   (D and E tie at 0.6: they cross together, so the curve keeps only the second row)
   curve FPR [0.0, 0.0, 0.2, 0.2, 0.4, 0.6, 0.8, 1.0]
   curve TPR [0.0, 0.333, 0.333, 0.667, 1.0, 1.0, 1.0, 1.0]
   strips [0.0, 0.0667, 0.0, 0.1667, 0.2, 0.2, 0.2]  -> area 0.8333
   ranks (1 = lowest): {'A': 8.0, 'B': 7.0, 'C': 6.0, 'D': 4.5, 'E': 4.5, 'F': 3.0, 'G': 2.0, 'H': 1.0}
   late ranks [8.0, 6.0, 4.5], sum 18.5; U = 18.5 - 3·4/2 = 12.5; AUC = U / (3·5) = 0.8333
   late A (0.9) against B, D, F, G, H: [1.0, 1.0, 1.0, 1.0, 1.0] -> 5.0
   late C (0.7) against B, D, F, G, H: [0.0, 1.0, 1.0, 1.0, 1.0] -> 4.0
   late E (0.6) against B, D, F, G, H: [0.0, 0.5, 1.0, 1.0, 1.0] -> 3.5
   pairs won 12.5 of 15 -> 0.8333; scikit-learn roc_auc_score 0.8333

1. The model of the phase on its exam
   exam 18,603 orders: 672 late, 17,931 on time; 12,049,632 (late, on-time) pairs; 18,572 distinct probabilities
   by trapezoids  0.734282
   by ranks       0.734282   (U = 8,847,822.0 pairs won)
   by all pairs   0.734282
   scikit-learn   0.734282
   a coin (random scores, seed 0): 0.4981; the flipped scores (-p): 0.2657 = 1 - 0.7343
   sample of 500 orders (seed 1, 18 late): plain-Python pairs 0.767865 in 0.4 ms; ranks 0.767865; scikit-learn 0.767865

2. The curve, and the points of 'Precision and recall' on it
   18,573 points (one per distinct probability, plus (0, 0)); same as scikit-learn: True
   TPR read at a few FPR values (the curve between its points is a straight line):
     FPR 0.01: TPR 0.0432   (last point before it: threshold 0.2544)
     FPR 0.05: TPR 0.1176   (last point before it: threshold 0.1654)
     FPR 0.10: TPR 0.2366   (last point before it: threshold 0.1333)
     FPR 0.20: TPR 0.4940   (last point before it: threshold 0.1142)
     FPR 0.30: TPR 0.6652   (last point before it: threshold 0.1023)
     FPR 0.50: TPR 0.8452   (last point before it: threshold 0.0831)
     FPR 0.70: TPR 0.9420   (last point before it: threshold 0.0643)
   H threshold 0.5        TP    2  FP     1 -> TPR 0.0030, FPR 0.0001  (precision 0.6667)
   L Leo's 930 calls      TP   76  FP   854 -> TPR 0.1131, FPR 0.0476  (precision 0.0817)
   F best F1 (top 4,640)  TP  391  FP 4,249 -> TPR 0.5818, FPR 0.2370  (precision 0.0843)
   T threshold 0.1        TP  469  FP 5,810 -> TPR 0.6979, FPR 0.3240  (precision 0.0747)
   (the 4,640th probability: 0.1095)
   1.00 |                                          *********
        |                                  *********    ..  
        |                            ******          ...    
        |                       ******             ..       
        |                   *****               ...         
   0.75 |                  **                 ..            
        |               *T*                ...              
        |              **                ..                 
        |            F**              ...                   
        |           **              ..                      
   0.50 |          **            ...                        
        |         **           ..                           
        |        **         ...                             
        |      **         ..                                
        |      *       ...                                  
   0.25 |     *      ..                                     
        |    **   ...                                       
        |   **  ..                                          
        |  L*...                                            
        |**..                                               
   0.00 |H.                                                 
        ---------------------------------------------------
        0                     FPR 0.5                    1
   H = threshold 0.5, L = Leo's 930, F = best F1, T = threshold 0.1; '.' = a coin

3. The plain meaning: a million random (late, on-time) pairs
   late order higher in 0.7345 of the pairs (ties 0.00000); AUC 0.7343

4. AUC ignores calibration: same order, other numbers
   share of late orders on the exam: 0.0361
   the model's probabilities         AUC 0.734282  average probability 0.0896  log loss 0.1689
   halved (p / 2)                    AUC 0.734282  average probability 0.0448  log loss 0.1474
   p to the 10th power               AUC 0.734282  average probability 0.0001  log loss 0.7854
   pushed towards 0.5: (p + 1) / 3   AUC 0.734282  average probability 0.3632  log loss 0.4701
   logit log(p / (1 - p)), not a probability: AUC 0.734282
   only the ranks 1..n: AUC 0.734282

5. AUC can hide the top of the list
   list A --++++---- (top first): AUC 0.6667, late in the top 2: 0
   list B ++--+----+ (top first): AUC 0.6667, late in the top 2: 2
   exam: TPR at FPR 0.05 = 0.1176; scikit-learn's partial AUC up to FPR 0.05 (rescaled, max_fpr=0.05): 0.5218

6. AUC ignores the base rate
   the exam                    late share 0.0361  AUC 0.7343  at 0.1: TPR 0.6979, FPR 0.3240, precision 0.0747
   every on-time order x10     late share 0.0037  AUC 0.7343  at 0.1: TPR 0.6979, FPR 0.3240, precision 0.0080
   1 in 5 on-time orders kept  late share 0.1560  AUC 0.7360  at 0.1: TPR 0.6979, FPR 0.3197, precision 0.2876

7. How sure is the AUC? 1,000 bootstrap draws of the 18,603 exam orders (seed 0)
   AUC 0.7343, 95% interval 0.7178 to 0.7509, bootstrap standard deviation 0.0087; 1000 draws in 2.2 s

8. How fast? Ranks against all pairs (median of 5 runs)
   exam: ranks 1.85 ms, pairs with NumPy 18.0 ms, pairs with two plain-Python loops 0.36 s (median of 3), scikit-learn 7.15 ms
   made-up data, 10% positive:
     n 10,000: ranks    1.05 ms   pairs     13.1 ms
     n 20,000: ranks    2.04 ms   pairs     59.7 ms
     n 40,000: ranks    4.21 ms   pairs    280.6 ms
     n 80,000: ranks    8.84 ms   pairs   1257.5 ms
```
