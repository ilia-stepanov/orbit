# Results: Overfitting, bias and variance

Three runs of `bias_variance.py` on this server on 2026-12-26 (NumPy 2.5.5, scikit-learn 1.10.0, Python 3.12, PostgreSQL 19 with the Olist shop), about 90 seconds each (10 seconds for the wave, the rest for nearest neighbours on the shop). Every random step has a fixed seed (written next to each part), and the three runs printed the same numbers except the timing of part 5 (63, 62 and 62 seconds), checked with `diff`. The third run is printed in full below, then part 1 with 40 points per training set (practice step 4).

```bash
uv run python labs/102-overfitting-bias-and-variance/bias_variance.py          # everything, about 90 s
uv run python labs/102-overfitting-bias-and-variance/bias_variance.py wave     # parts 0-4, no database
uv run python labs/102-overfitting-bias-and-variance/bias_variance.py shop     # parts 5-7, reads the shop
uv run python labs/102-overfitting-bias-and-variance/bias_variance.py bias --n-train 40   # practice step 4
```

## The numbers the next pages of the phase can reuse

- **The wave** sin(2πx) + noise of spread 0.3 (noise floor 0.09), 20 points at equal steps, 2,000 training sets (seed 102): best degree 3, test MSE 0.1113 (bias² 0.0052, variance 0.0157); straight line 0.3052 (bias² 0.2055); degree 15: training 0.0184, test 0.9762 = bias² 0.0009 + variance 0.8840 + noise 0.09 (sum 0.9748).
- **Learning curves:** degree 1 stays at about 0.29 from 160 to 1,280 points (bias² 0.1996); degree 15 goes from 0.9673 (20 points) to 0.0916 (1,280).
- **Ridge on degree 15:** λ = 0.001 gives test MSE 0.1219 (variance 0.0309) against 0.9447 without a price.
- **The shop** (77,453 training orders before 1 June 2018, inputs distance, weight, promised days; random 80/20 split, seeds 0-4, averages): validation RMSE average 9.959, line 8.952, k = 300 nearest neighbours 8.860 (best), k = 1 12.365 with training 0.296. Learning curve: the line meets by 3,000 orders; k = 5 keeps a gap of about 1.7 days at 61,963 orders.
- **By time** (learn before May 2018, score on May): every gap about −2 days (average −1.825, line −2.121), because May was easier.

## The full output

```

0. The made-up wave: y = sin(2πx) + noise (spread 0.3); polynomials of degree 0 to 15
   training set: 20 inputs at equal steps (seed 0); validation: 201 fresh points (seed 1)
   noise variance 0.3² = 0.09: the smallest expected MSE any model can reach
   degree  training MSE  validation MSE  gap
        0        0.7228          0.5772  -0.1457
        1        0.4294          0.2802  -0.1492
        2        0.4198          0.2863  -0.1336
        3        0.0471          0.1092  +0.0621
        4        0.0469          0.1087  +0.0618
        5        0.0334          0.1073  +0.0739
        6        0.0328          0.1072  +0.0744
        7        0.0319          0.1065  +0.0746
        8        0.0301          0.1115  +0.0815
        9        0.0300          0.1123  +0.0823
       10        0.0265          0.1142  +0.0877
       11        0.0200          0.1360  +0.1160
       12        0.0199          0.1362  +0.1162
       13        0.0165          0.1245  +0.1081
       14        0.0151          0.1612  +0.1461
       15        0.0125          0.4768  +0.4643
   lowest validation MSE at degree 7: 0.1065
   the validation curve (t = training MSE, v = validation MSE, * = both, ^ = above 0.6)
     0.60 |  *                                                                             
     0.55 |                                                                                
     0.49 |                                                                             v  
     0.44 |       t    t                                                                   
     0.38 |                                                                                
     0.33 |                                                                                
     0.27 |       v    v                                                                   
     0.22 |                                                                                
     0.16 |                                                                        v       
     0.11 |                 v    v    v    v    v    v    v    v    v    v    v            
     0.05 |                 t    t    t    t    t    t    t                                
     0.00 |                                                    t    t    t    t    t    t  
          +--------------------------------------------------------------------------------
             0    1    2    3    4    5    6    7    8    9   10   11   12   13   14   15  

1. Bias² + variance + noise: 2,000 fresh training sets of 20 inputs, noise spread 0.3 (seed 102)
   degree  training MSE  test MSE  bias²    variance  noise  bias²+var+noise
        0        0.5645    0.5914  0.4975   0.0046    0.09   0.5921
        1        0.3115    0.3052  0.2055   0.0084    0.09   0.3039
           at x = 0.500 (truth +0.000): average prediction -0.002, 90% of the curves between -0.115 and +0.108
           at x = 1.000 (truth -0.000): average prediction -0.811, 90% of the curves between -1.018 and -0.601
        2        0.3087    0.3073  0.2052   0.0123    0.09   0.3075
        3        0.0784    0.1113  0.0052   0.0157    0.09   0.1109
        4        0.0722    0.1149  0.0053   0.0197    0.09   0.1150
        5        0.0633    0.1132  0.0000   0.0233    0.09   0.1134
        6        0.0586    0.1173  0.0000   0.0274    0.09   0.1175
        7        0.0534    0.1229  0.0000   0.0324    0.09   0.1224
        8        0.0492    0.1271  0.0000   0.0371    0.09   0.1271
        9        0.0451    0.1328  0.0000   0.0426    0.09   0.1326
       10        0.0400    0.1390  0.0000   0.0488    0.09   0.1388
       11        0.0361    0.1490  0.0001   0.0588    0.09   0.1488
       12        0.0315    0.1628  0.0002   0.0732    0.09   0.1633
       13        0.0271    0.2049  0.0001   0.1145    0.09   0.2046
       14        0.0224    0.3330  0.0002   0.2424    0.09   0.3326
       15        0.0184    0.9762  0.0009   0.8840    0.09   0.9748
           at x = 0.500 (truth +0.000): average prediction -0.003, 90% of the curves between -0.369 and +0.367
           at x = 1.000 (truth -0.000): average prediction -0.000, 90% of the curves between -0.498 and +0.478
   lowest test MSE at degree 3: 0.1113
   bias² (b) and variance (v) by degree, ^ = above 0.3
     0.30 |  ^                                                                          ^  
     0.27 |                                                                                
     0.23 |                                                                        v       
     0.20 |       b    b                                                                   
     0.17 |                                                                                
     0.13 |                                                                                
     0.10 |                                                                   v            
     0.07 |                                                         v    v                 
     0.03 |                      v    v    v    v    v    v    v                           
     0.00 |  v    v    v    *    b    b    b    b    b    b    b    b    b    b    b    b  
          +--------------------------------------------------------------------------------
             0    1    2    3    4    5    6    7    8    9   10   11   12   13   14   15  

2. Learning curves on the wave: 500 training sets per size (seed 2)
   degree 1:  size  training MSE  test MSE  gap     bias²   variance
                20       0.3150    0.3042  -0.0108  0.2053  0.0088
                40       0.2995    0.2943  -0.0052  0.2006  0.0046
                80       0.2940    0.2915  -0.0024  0.1998  0.0022
               160       0.2878    0.2909  +0.0031  0.1996  0.0011
               320       0.2874    0.2903  +0.0028  0.1996  0.0006
               640       0.2870    0.2891  +0.0021  0.1996  0.0003
              1280       0.2866    0.2898  +0.0031  0.1996  0.0001
   degree 3:  size  training MSE  test MSE  gap     bias²   variance
                20       0.0788    0.1121  +0.0332  0.0052  0.0164
                40       0.0851    0.1030  +0.0179  0.0048  0.0087
                80       0.0903    0.0990  +0.0087  0.0046  0.0044
               160       0.0917    0.0972  +0.0054  0.0046  0.0023
               320       0.0935    0.0960  +0.0025  0.0046  0.0011
               640       0.0935    0.0957  +0.0022  0.0046  0.0006
              1280       0.0942    0.0950  +0.0007  0.0046  0.0003
   degree 15:  size  training MSE  test MSE  gap     bias²   variance
                20       0.0178    0.9673  +0.9495  0.0003  0.8748
                40       0.0541    0.1263  +0.0722  0.0001  0.0358
                80       0.0713    0.1085  +0.0372  0.0000  0.0173
               160       0.0808    0.1001  +0.0192  0.0000  0.0088
               320       0.0861    0.0944  +0.0083  0.0000  0.0045
               640       0.0878    0.0927  +0.0049  0.0000  0.0024
              1280       0.0890    0.0916  +0.0026  0.0000  0.0013
   learning curve of degree 1 (t = training MSE, v = test MSE, ^ = above 0.4; x: size)
     0.40 |                                   
     0.35 |                                   
     0.30 |  *    *    *    *    *    *    *  
     0.25 |                                   
     0.20 |                                   
     0.15 |                                   
     0.10 |                                   
     0.05 |                                   
     0.00 |                                   
          +-----------------------------------
            20   40   80   160  320  640 1280 
   learning curve of degree 15 (t = training MSE, v = test MSE, ^ = above 0.4; x: size)
     0.40 |  ^                                
     0.35 |                                   
     0.30 |                                   
     0.25 |                                   
     0.20 |                                   
     0.15 |       v                           
     0.10 |            v    *    *    *    *  
     0.05 |       t    t                      
     0.00 |  t                                
          +-----------------------------------
            20   40   80   160  320  640 1280 

3. Degree 15 on 20 inputs with an L2 price λ (our Ridge; 2,000 sets per λ, seed 3)
   λ        training MSE  test MSE  bias²   variance
   0 (plain)       0.0176    0.9447  0.0001  0.8533
   1e-06           0.0363    0.1492  0.0000  0.0592
   1e-05           0.0398    0.1366  0.0000  0.0465
   0.0001          0.0446    0.1279  0.0001  0.0375
   0.001           0.0512    0.1219  0.0010  0.0309
   0.01            0.0669    0.1236  0.0103  0.0232
   0.1             0.1361    0.1816  0.0760  0.0158
   1               0.3213    0.3611  0.2611  0.0095

4. The reference: scikit-learn's validation_curve and learning_curve
   validation_curve, degrees 1-15: largest difference from part 0 = 1.4e-11
     degree  1: scikit-learn training 0.4294, validation 0.2802; ours 0.4294, 0.2802
     degree  3: scikit-learn training 0.0471, validation 0.1092; ours 0.0471, 0.1092
     degree 15: scikit-learn training 0.0125, validation 0.4768; ours 0.0125, 0.4768
   learning_curve, degree 1: validation MSE at sizes [20, 40, 80, 160, 320, 640, 1280]: [0.3217, 0.3171, 0.3009, 0.2833, 0.2832, 0.2791, 0.2786]; largest difference from our loop 5.6e-17
   learning_curve, degree 3: validation MSE at sizes [20, 40, 80, 160, 320, 640, 1280]: [0.1429, 0.1611, 0.0985, 0.0884, 0.0873, 0.086, 0.085]; largest difference from our loop 4.0e-15
   degree 15 on the same random inputs (our loop): validation MSE [113900000.0, 48150.0, 3.686, 0.1267, 0.08506, 0.08097, 0.07946]

5. The shop: 77,453 training orders (bought before 1 June 2018), inputs ['distance_km', 'weight_kg', 'promised_days']
   delivery days: median 11.2, 99th percentile 47.8, longest 209.6
   random split 80% / 20%, five times (seeds 0-4); RMSE in days, average of the five
   (62 s for the five splits)
   model         training RMSE  validation RMSE  gap     validation RMSE of each split
   average              10.026            9.959  -0.067  9.87 10.22 9.93 9.87 9.91
   line                  9.005            8.952  -0.053  8.83 9.20 8.93 8.86 8.94
   k = 1000              8.927            8.872  -0.054  8.75 9.14 8.84 8.77 8.87
   k = 300               8.892            8.860  -0.032  8.75 9.12 8.83 8.75 8.85
   k = 100               8.849            8.875  +0.025  8.77 9.13 8.83 8.77 8.87
   k = 30                8.734            8.965  +0.231  8.85 9.22 8.93 8.88 8.94
   k = 10                8.414            9.251  +0.837  9.16 9.53 9.20 9.16 9.21
   k = 3                 7.216           10.165  +2.949  10.07 10.43 10.17 10.05 10.10
   k = 1                 0.296           12.365  +12.069  12.46 12.32 12.24 12.41 12.40
   the validation curve (t = training RMSE, v = validation RMSE, _ = below 6; left = simplest)
    13.00 |                                             
    12.50 |                                          v  
    12.00 |                                             
    11.50 |                                             
    11.00 |                                             
    10.50 |                                             
    10.00 |  *                                  v       
     9.50 |                                v            
     9.00 |       *    *    *    *    v                 
     8.50 |                           t    t            
     8.00 |                                             
     7.50 |                                             
     7.00 |                                     t       
     6.50 |                                             
     6.00 |                                          _  
          +---------------------------------------------
            avg line k=1k k=300k=100k=30 k=10  k=3  k=1 

   check: scikit-learn's validation_curve on split 0 (k = 100, 10, 1)
     k = 100: scikit-learn training 8.876, validation 8.767; ours 8.876, 8.767
     k =  10: scikit-learn training 8.441, validation 9.160; ours 8.441, 9.160
     k =   1: scikit-learn training 0.317, validation 12.463; ours 0.317, 12.463

6. Learning curves on the shop: learn from the first n orders of a shuffled 80%
   (validation: the same 20%; five splits, seeds 0-4; RMSE in days, averages)
   line:
      orders  training RMSE  validation RMSE  gap
         100          7.198            9.242  +2.044
         300          8.317            9.065  +0.747
       1,000          8.477            8.985  +0.508
       3,000          9.026            8.960  -0.067
      10,000          8.865            8.955  +0.091
      30,000          8.908            8.952  +0.044
      61,963          9.005            8.952  -0.053
   k = 5:
      orders  training RMSE  validation RMSE  gap
         100          6.515            9.564  +3.049
         300          7.384            9.654  +2.270
       1,000          7.566            9.606  +2.040
       3,000          7.955            9.714  +1.760
      10,000          7.819            9.647  +1.827
      30,000          7.834            9.643  +1.810
      61,963          7.923            9.648  +1.725
   k = 100:
      orders  training RMSE  validation RMSE  gap
         100          8.497           10.003  +1.506
         300          8.581            9.164  +0.583
       1,000          8.448            8.971  +0.523
       3,000          8.900            8.941  +0.041
      10,000          8.724            8.901  +0.177
      30,000          8.753            8.882  +0.128
      61,963          8.849            8.875  +0.025
   learning curve of line (t = training, v = validation; x: thousands of orders)
    11.00 |                                   
    10.50 |                                   
    10.00 |                                   
     9.50 |                                   
     9.00 |  v    v    v    *    *    *    *  
     8.50 |       t    t                      
     8.00 |                                   
     7.50 |                                   
     7.00 |  t                                
     6.50 |                                   
     6.00 |                                   
          +-----------------------------------
            0.1  0.3   1    3   10   30   62  
   learning curve of k = 5 (t = training, v = validation; x: thousands of orders)
    11.00 |                                   
    10.50 |                                   
    10.00 |                                   
     9.50 |  v    v    v    v    v    v    v  
     9.00 |                                   
     8.50 |                                   
     8.00 |                 t    t    t    t  
     7.50 |       t    t                      
     7.00 |                                   
     6.50 |  t                                
     6.00 |                                   
          +-----------------------------------
            0.1  0.3   1    3   10   30   62  

7. Validated by time instead: learn on the orders before 1 May 2018, score on May
   learn 70,737 orders, validate on 6,716 May orders
   model      training RMSE  May RMSE  gap
   average           10.160     8.334  -1.825
   line               9.160     7.038  -2.121
   k = 100            8.997     7.004  -1.993
   k = 1              0.283    12.036  +11.753

```

## Practice step 4: part 1 with 40 points per training set

```

1. Bias² + variance + noise: 2,000 fresh training sets of 40 inputs, noise spread 0.3 (seed 102)
   degree  training MSE  test MSE  bias²    variance  noise  bias²+var+noise
        0        0.5748    0.5898  0.4975   0.0022    0.09   0.5897
        1        0.2992    0.2944  0.2006   0.0044    0.09   0.2950
           at x = 0.500 (truth +0.000): average prediction -0.001, 90% of the curves between -0.078 and +0.077
           at x = 1.000 (truth -0.000): average prediction -0.887, 90% of the curves between -1.042 and -0.735
        2        0.2970    0.2968  0.2006   0.0067    0.09   0.2973
        3        0.0865    0.1033  0.0047   0.0085    0.09   0.1033
        4        0.0839    0.1048  0.0047   0.0104    0.09   0.1051
        5        0.0766    0.1025  0.0000   0.0125    0.09   0.1025
        6        0.0740    0.1045  0.0000   0.0146    0.09   0.1046
        7        0.0712    0.1065  0.0000   0.0165    0.09   0.1066
        8        0.0695    0.1089  0.0000   0.0184    0.09   0.1084
        9        0.0675    0.1107  0.0000   0.0208    0.09   0.1108
       10        0.0652    0.1127  0.0000   0.0226    0.09   0.1127
       11        0.0627    0.1145  0.0000   0.0249    0.09   0.1149
       12        0.0613    0.1172  0.0000   0.0271    0.09   0.1171
       13        0.0583    0.1199  0.0000   0.0299    0.09   0.1199
       14        0.0571    0.1222  0.0000   0.0321    0.09   0.1221
       15        0.0545    0.1259  0.0000   0.0357    0.09   0.1257
           at x = 0.500 (truth +0.000): average prediction -0.003, 90% of the curves between -0.248 and +0.230
           at x = 1.000 (truth -0.000): average prediction -0.001, 90% of the curves between -0.513 and +0.503
   lowest test MSE at degree 5: 0.1025
   bias² (b) and variance (v) by degree, ^ = above 0.3
     0.30 |  ^                                                                             
     0.27 |                                                                                
     0.23 |                                                                                
     0.20 |       b    b                                                                   
     0.17 |                                                                                
     0.13 |                                                                                
     0.10 |                                                                                
     0.07 |                                                                                
     0.03 |                                          v    v    v    v    v    v    v    v  
     0.00 |  v    v    v    *    *    *    *    *    b    b    b    b    b    b    b    b  
          +--------------------------------------------------------------------------------
             0    1    2    3    4    5    6    7    8    9   10   11   12   13   14   15  
```
