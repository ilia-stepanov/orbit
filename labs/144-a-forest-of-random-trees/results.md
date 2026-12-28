# Results: A forest of random trees

The full output of [`forest_lab.py`](forest_lab.py), run on our server (DGX-1, 80 processors shared with other programs, no graphics card) on 2026-12-27 with scikit-learn 1.10.0 and Python 3.12:

```bash
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 uv run python labs/144-a-forest-of-random-trees/forest_lab.py
```

It took about 12 minutes, up to 16 processes at once. We ran it twice: every number the two runs both printed (parts 0 to 2) was the same; only the timings change from run to run. The iteration page is [144 · A forest of random trees](../../iterations/phase-13-trees-and-boosting/144-a-forest-of-random-trees.md).

How to read it:

- **Part 1:** "first changed question at depth d" compares the tree grown on 99% of the fit orders with the tree grown on all of them, level by level; "-" means the two trees are identical. "moved by" is the average absolute change of the chance of late over the 20,550 validation orders.
- **Part 2:** "one tree (mean AUC)" is the average validation AUC of the 100 trees alone; "rho" the average correlation between the validation predictions of two trees; "roots on distance" the share of trees whose first question is about `distance_km`. The forest with the highest validation AUC is chosen.
- **Part 3:** "Leo's list fair" counts tied orders in proportion (the expected number caught if the tied orders were called in a random order); "table order" is the course's `caught_in_top()`. The out-of-bag AUC is on the fit orders.
- **Part 6:** the first block is the one look at the exam. Everything after "After the exam" is for understanding and was not used to choose anything.

```
0. A bootstrap sample of eight orders (seed 0)
   drawn (with replacement): G F E C C A A A
   never drawn (out of bag): B D H  (38% of the rows)
   share left out on average, (1 - 1/n)^n for n = 8: 0.3436
   share left out on average, (1 - 1/n)^n for n = 57,317: 0.3679
   1/e = 0.3679

   fit orders 57,317 (6.60% late), validation 20,550 (10.11% late)

1. Remove 1% of the fit orders at random (20 times) and grow again
   573 of 57,317 orders removed each time
   depth-5 tree  first changed question at depth: 4, 4, 4, 3, 4, -, 4, 3, 3, -, 3, -, 4, 1, 4, 4, 3, -, 2, 0
                 changed in the first 3 levels (7 questions): 3 of 20; root changed: 1 of 20; identical: 4 of 20
                 validation: chance of late moved by 0.0023 on average (largest 0.0047); AUC 0.6828 to 0.6882
   full tree     first changed question at depth: 4, 4, 4, 3, 4, 5, 4, 3, 3, 5, 3, 5, 4, 1, 4, 4, 3, 5, 2, 0
                 changed in the first 3 levels (7 questions): 3 of 20; root changed: 1 of 20; identical: 0 of 20
                 validation: chance of late moved by 0.0495 on average (largest 0.0615); AUC 0.5149 to 0.5247
   forest, 100 full trees, max_features=1: 1% removed (5 times) moved the chance of late by 0.0225 on average; AUC 0.5884 to 0.5947 (unchanged orders: 0.5894); another seed on the same orders moved it by 0.0223
   forest, 100 trees, min_samples_leaf=800: 1% removed (5 times) moved the chance of late by 0.0023 on average; AUC 0.6856 to 0.6875 (unchanged orders: 0.6888); another seed on the same orders moved it by 0.0023
   5,000 orders, 50 removed, depth-5 tree: first change at depth 0, 2, -, -, 3, -, 1, 1, 1, 2, 2, 2, 0, -, 1, 1, -, 0, 1, -; root changed 3 of 20, first 3 levels 13 of 20

2. max_features x min_samples_leaf, 100 trees each (validation months)
   leaf  max_f   AUC val  Leo fair  OOB AUC  one tree (mean AUC)  rho    roots on distance  seconds
      1      1   0.5894    156.8   0.5603   0.5157               0.172     35%              16.2
      1      2   0.5972    178.6   0.5724   0.5176               0.147     68%              22.3
      1      3   0.5993    184.7   0.5781   0.5188               0.151    100%              30.4
     10      1   0.6346    248.0   0.6003   0.5564               0.209     35%               8.8
     10      2   0.6248    241.0   0.6003   0.5482               0.208     68%              12.6
     10      3   0.6209    229.0   0.5977   0.5467               0.216    100%              17.3
     50      1   0.6602    279.0   0.6224   0.5941               0.344     35%               4.5
     50      2   0.6510    273.0   0.6209   0.5884               0.355     68%               6.9
     50      3   0.6465    266.0   0.6190   0.5860               0.364    100%               8.9
    200      1   0.6812    282.0   0.6355   0.6244               0.519     35%               2.6
    200      2   0.6703    276.0   0.6340   0.6238               0.565     68%               3.8
    200      3   0.6646    277.0   0.6321   0.6221               0.583    100%               5.2
    800      1   0.6888    266.0   0.6295   0.6425               0.604     35%               2.0
    800      2   0.6887    279.0   0.6314   0.6549               0.740     68%               2.6
    800      3   0.6831    279.2   0.6299   0.6550               0.789    100%               3.4
   1600      1   0.6846    268.0   0.6255   0.6403               0.597     35%               1.7
   1600      2   0.6916    279.0   0.6263   0.6643               0.761     68%               2.0
   1600      3   0.6879    273.5   0.6245   0.6673               0.837    100%               2.7
   3200      1   0.6742    268.0   0.6177   0.6280               0.566     35%               1.3
   3200      2   0.6899    257.5   0.6158   0.6616               0.730     68%               1.8
   3200      3   0.6926    268.5   0.6130   0.6739               0.810    100%               2.2
   chosen (highest validation AUC): {'max_features': 3, 'min_samples_leaf': 3200}, AUC 0.6926
   the out-of-bag AUC would have chosen max_features=1, min_samples_leaf=200 (OOB 0.6355, validation 0.6812)

3. From 1 to 200 trees: validation AUC, accuracy, Leo's list, out-of-bag AUC
   (accuracy of always saying 'on time' on validation: 0.8989)
   full trees, max_features=1 (scikit-learn's defaults): 200 trees grown in 29.5 s (16 processes)
     trees  AUC val  accuracy  Leo's list fair (table order)  distinct scores  OOB AUC (rows with an OOB prediction)
         1  0.5196   0.8461      152.4 (181)                   7        0.5140 (36.6%)
         2  0.5279   0.8871      148.6 (224)                  13        0.5154 (60.0%)
         5  0.5466   0.8800      168.2 (207)                  33        0.5239 (90.1%)
        10  0.5650   0.8890      172.4 (171)                  60        0.5355 (99.0%)
        20  0.5746   0.8890      163.9 (176)                  93        0.5471 (100.0%)
        50  0.5869   0.8898      158.4 (159)                 179        0.5568 (100.0%)
       100  0.5894   0.8899      156.8 (159)                 279        0.5603 (100.0%)
       200  0.5939   0.8901      162.0 (164)                 446        0.5686 (100.0%)
     OOB share of the rows per tree: 0.3677
   chosen settings {'max_features': 3, 'min_samples_leaf': 3200}: 200 trees grown in 2.8 s (16 processes)
     trees  AUC val  accuracy  Leo's list fair (table order)  distinct scores  OOB AUC (rows with an OOB prediction)
         1  0.6860   0.8989      201.5 (281)                  14        0.5984 (36.6%)
         2  0.6803   0.8989      219.1 (292)                  58        0.5985 (60.0%)
         5  0.6907   0.8989      224.0 (267)                 252        0.6052 (90.1%)
        10  0.6937   0.8989      228.8 (266)                 958        0.6059 (99.0%)
        20  0.6934   0.8989      266.0 (272)               2,441        0.6101 (100.0%)
        50  0.6918   0.8989      268.3 (268)               5,336        0.6116 (100.0%)
       100  0.6926   0.8989      268.5 (268)               7,969        0.6130 (100.0%)
       200  0.6920   0.8989      268.0 (268)              10,615        0.6131 (100.0%)
     OOB share of the rows per tree: 0.3677
   chosen settings on 80% of the fit orders (45,913): OOB AUC 0.6134, random 20% hold-out of the same months (11,404) 0.6080, validation months 0.6923
   OOB accuracy 0.9337; always 'on time' on those rows 0.9337

4. On the validation months: the chosen forest, the depth-5 tree, the course's model
   forest (chosen)        AUC 0.6926  Leo's list fair  268.5 (table order 268)
   tree, max_depth=5      AUC 0.6874  Leo's list fair  277.9 (table order 306)
   logistic regression    AUC 0.6604  Leo's list fair  265.0 (table order 265)
   forest - tree    : AUC +0.0052, 95% paired bootstrap range -0.0016 to +0.0121 (1,000 draws, seed 0)
   forest - logistic: AUC +0.0322, 95% paired bootstrap range +0.0230 to +0.0415 (1,000 draws, seed 0)

5. Against scikit-learn's RandomForestClassifier (100 trees, seed 0)
   chosen     {'max_features': 3, 'min_samples_leaf': 3200}: validation AUC ours 0.6926, scikit-learn 0.6925; OOB AUC ours 0.6130, scikit-learn 0.6115; OOB accuracy 0.9340 / 0.9340; leaves per tree 13 / 8
   full trees {'max_features': 1}: validation AUC ours 0.5894, scikit-learn 0.5951; OOB AUC ours 0.5603, scikit-learn 0.5660; OOB accuracy 0.9240 / 0.9233; leaves per tree 5604 / 5618
   time to grow 100 trees, medians of 3 runs:
     chosen     ours,  1 process(es) (fork)      14.14 s
     chosen     ours,  4 process(es) (fork)       4.27 s
     chosen     ours, 16 process(es) (fork)       1.68 s
     chosen     ours, 16 processes (forkserver)    16.03 s
     chosen     scikit-learn, n_jobs= 1 (threads)     3.24 s
     chosen     scikit-learn, n_jobs= 4 (threads)     1.02 s
     chosen     scikit-learn, n_jobs=16 (threads)     0.52 s
     full trees ours,  4 process(es) (fork)      49.02 s
     full trees ours, 16 process(es) (fork)      15.67 s
     full trees scikit-learn, n_jobs= 1 (threads)     5.16 s
     full trees scikit-learn, n_jobs= 4 (threads)     1.55 s
     full trees scikit-learn, n_jobs=16 (threads)     0.66 s
     predict 20,550 orders with 100 trees: ours 249 ms, scikit-learn (n_jobs=1) 54 ms

6. The exam, once: retrained on every order before 1 June 2018
   77,867 training orders, 18,603 exam orders (3.61% late)
   forest {'max_features': 3, 'min_samples_leaf': 3200} exam AUC 0.507119  Leo's list fair   70.0 (table order 70)
   tree, max_depth=5                                    exam AUC 0.570121  Leo's list fair   69.5 (table order 75)
   logistic regression (course)                         exam AUC 0.734282  Leo's list fair   76.0 (table order 76)
   forest - logistic on the exam: AUC -0.2272, 95% paired bootstrap range -0.2513 to -0.2033

   After the exam, to understand it (none of this is used to choose):
   exam AUC of the chosen forest by number of trees: 1: 0.4827, 2: 0.5078, 5: 0.5031, 10: 0.5066, 20: 0.5077, 50: 0.5066, 100: 0.5071
   the 100 trees alone: exam AUC from 0.4795 to 0.5345
   max_features=1, min_samples_leaf=3200: exam AUC 0.4632
   max_features=2, min_samples_leaf=3200: exam AUC 0.4951
   max_features=3, min_samples_leaf=3200: exam AUC 0.5071
   100 full trees (scikit-learn's defaults): exam AUC 0.5662
   June    6,096 orders, 1.16% late: forest AUC 0.6948, logistic 0.7218
   July    6,156 orders, 3.38% late: forest AUC 0.5486, logistic 0.6630
   August  6,351 orders, 6.19% late: forest AUC 0.3669, logistic 0.6567
   near (<= 263.6 km) and far orders: late share, and what the forest predicted
     near  training 4.25% late | exam 5.92% late, forest predicted 4.51%, logistic 8.48%
     far   training 8.80% late | exam 2.43% late, forest predicted 10.11%, logistic 9.21%

   What changed in the data: orders by month of purchase (near = <= 263.6 km)
     month    orders  late   near share  late near  late far  promised near/far (median)  took near/far (median days)
     2017-06   3,135   3.0%   28.1%        3.5%      2.9%      17 /   26                   6.7 /  12.0
     2017-07   3,872   2.8%   27.3%        2.4%      2.9%      17 /   25                   6.1 /  11.8
     2017-08   4,193   2.9%   26.4%        2.9%      2.9%      15 /   25                   5.4 /  11.3
     2017-09   4,150   4.4%   25.6%        3.4%      4.8%      16 /   24                   6.2 /  11.9
     2017-10   4,478   4.2%   25.9%        3.9%      4.3%      17 /   25                   6.4 /  11.7
     2017-11   7,288  12.4%   26.3%        6.7%     14.5%      16 /   24                   7.3 /  14.3
     2017-12   5,513   7.5%   29.7%        2.9%      9.4%      20 /   30                   7.0 /  15.6
     2018-01   7,069   5.7%   29.2%        3.1%      6.7%      18 /   29                   6.9 /  14.0
     2018-02   6,555  14.1%   25.5%        6.0%     16.9%      17 /   26                   7.2 /  16.7
     2018-03   7,003  19.0%   29.3%        7.7%     23.6%      13 /   24                   6.4 /  16.3
     2018-04   6,798   4.5%   31.5%        1.7%      5.8%      17 /   27                   5.2 /  11.4
     2018-05   6,749   6.6%   32.6%        4.7%      7.4%      15 /   25                   5.2 /  11.8
     2018-06   6,096   1.2%   32.0%        0.9%      1.3%      19 /   31                   4.8 /   9.2
     2018-07   6,156   3.4%   30.6%        4.1%      3.0%      13 /   22                   4.6 /   8.6
     2018-08   6,351   6.2%   36.5%       11.7%      3.0%       8 /   18                   4.9 /   8.1

7. A regression forest: the days from purchase to arrival
   57,005 fit orders, 20,448 validation orders; tree min_samples_leaf=800 (142's best): validation RMSE 8.422
   forest max_features=1.0  min_samples_leaf=50   validation RMSE 8.421, OOB R^2 0.1873
   forest max_features=1.0  min_samples_leaf=200  validation RMSE 8.382, OOB R^2 0.1897
   forest max_features=1.0  min_samples_leaf=800  validation RMSE 8.384, OOB R^2 0.1866
   forest max_features=1    min_samples_leaf=50   validation RMSE 8.385, OOB R^2 0.1910
   forest max_features=1    min_samples_leaf=200  validation RMSE 8.388, OOB R^2 0.1906
   forest max_features=1    min_samples_leaf=800  validation RMSE 8.431, OOB R^2 0.1852
```
