# Results: The threshold is a business decision

Runs of `threshold_by_cost.py` on this server on 2026-12-26 (NumPy 2.5.5, scikit-learn 1.10.0, Python 3.12, PostgreSQL 19 with the Olist shop). Nothing in it is random except the bootstrap of part 8, which uses a fixed seed (0). Two plain runs printed exactly the same lines except the timing of one sweep (2.4 ms and 2.3 ms, each the median of 5 runs; the server is shared). A plain run takes about 5 seconds; the run with `--slow` took 58 seconds, 53 of them in scikit-learn's search over every distinct validation probability.

```bash
uv run python labs/095-the-threshold-is-a-business-decision/threshold_by_cost.py          # about 5 seconds
uv run python labs/095-the-threshold-is-a-business-decision/threshold_by_cost.py --slow   # about 1 minute
uv run pytest tests/test_delivery_threshold.py                                             # 26 tests, no database
```

## The setup

- **Model:** the model of the phase ('Precision and recall'): `build_pipeline()` of `src/orbit/models/delivery/train.py` (median fill, `StandardScaler`, scikit-learn `LogisticRegression()` with its default `alpha=1.0`), inputs distance_km, weight_kg, promised_days, fitted on the 77,867 training orders (bought before 1 June 2018); scored on the 18,603 exam orders (672 late).
- **Validation:** a second copy of the same pipeline fitted on the 57,317 orders bought before 1 March 2018, scored on the 20,550 orders of March to May 2018 (2,077 late, 10.11%).
- **Prices (assumptions, R$ per order):** TP 20, FP 5, FN 80, TN 0 (`PRICES` in `src/orbit/models/delivery/threshold.py`). Break-even for calibrated probabilities: 5 / (5 + 60) = 0.0769.
- **Called:** probability at or above the threshold (as scikit-learn's `TunedThresholdClassifierCV`); "top 930" = the 930 highest probabilities (5%).

## The run with --slow, in full

```
0. The prices of the four boxes (R$ per order; assumptions agreed with Leo and Sam)
   caught TP 20  false alarm FP 5  missed FN 80  correctly ignored TN 0
   measured from the right answer: a miss costs 60 more, a false alarm 5
   break-even = 5 / (5 + 60) = 0.0769  (forgetting that a caught order costs 20 too: 5 / (5 + 80) = 0.0588)
   an order with p = 0.10: calling costs 6.50, not calling 8.00 -> call
   an order with p = 0.05: calling costs 5.75, not calling 4.00 -> do not call

1. The model of the phase, trained twice
   training (all, the model's own)  77,867 orders, 5,862 late (7.53%); average probability 7.53%
   validation (Mar-May 2018)        20,550 orders, 2,077 late (10.11%); average probability 7.06%
   exam (Jun-Aug 2018)              18,603 orders,   672 late (3.61%); average probability 8.96%
   the validation copy learned from 57,317 orders bought before 2018-03-01

2. The cost on the exam (18,603 orders) of each rule
   call nobody                                called      0  TP    0  FP      0  FN  672  TN 17,931 | R$   53,760  per order 2.890  saving R$        0
   call everybody                             called 18,603  TP  672  FP 17,931  FN    0  TN      0 | R$  103,095  per order 5.542  saving R$  -49,335
   threshold 0.5 (predict())                  called      3  TP    2  FP      1  FN  670  TN 17,930 | R$   53,645  per order 2.884  saving R$      115
   best F1, p >= 0.1095                       called  4,640  TP  391  FP  4,249  FN  281  TN 13,682 | R$   51,545  per order 2.771  saving R$    2,215
   Leo's list, top 930                        called    930  TP   76  FP    854  FN  596  TN 17,077 | R$   53,470  per order 2.874  saving R$      290
   the formula, p >= 0.0769                   called 10,805  TP  588  FP 10,217  FN   84  TN  7,714 | R$   69,565  per order 3.739  saving R$  -15,805
   cheapest (hindsight), p >= 0.1267          called  2,475  TP  230  FP  2,245  FN  442  TN 15,686 | R$   51,185  per order 2.751  saving R$    2,575
   (best F1 there: 0.1472; distinct probabilities tried: 18,572)
   one sweep of every line: 2.3 ms (median of 5)

3. The cost curve of the exam: saving against calling nobody (each # = R$ 200)
        3 calls  p >= 0.5882  saving R$      115  
      100 calls  p >= 0.2897  saving R$      800  ####
      200 calls  p >= 0.2566  saving R$      885  ####
      500 calls  p >= 0.2068  saving R$      490  ##
      930 calls  p >= 0.1684  saving R$      290  #
    1,500 calls  p >= 0.1432  saving R$     -740  
    2,000 calls  p >= 0.1323  saving R$      920  ####
    2,475 calls  p >= 0.1267  saving R$    2,575  ############
    3,000 calls  p >= 0.1211  saving R$    1,640  ########
    4,640 calls  p >= 0.1095  saving R$    2,215  ###########
    6,000 calls  p >= 0.1013  saving R$     -295  
    8,000 calls  p >= 0.0910  saving R$   -5,095  -----
   10,000 calls  p >= 0.0806  saving R$  -12,625  ------------
   18,603 calls  p >= 0.0062  saving R$  -49,335  ----------------------------------------
   (- = a loss, each - = R$ 1,000, at most 40 shown)

4. The formula (0.0769) against the cheapest line, on three sets of orders
   training   late  7.53%, average p  7.53% | cheapest p >= 0.0740 (40.7% called), 5.310 per order; at the formula 5.327 | orders with 0.07 <= p < 0.085: 19,631, really late 7.8%
   validation late 10.11%, average p  7.06% | cheapest p >= 0.0593 (67.0% called), 5.790 per order; at the formula 6.541 | orders with 0.07 <= p < 0.085:  5,245, really late 10.9%
   exam       late  3.61%, average p  8.96% | cheapest p >= 0.1267 (13.3% called), 2.751 per order; at the formula 3.739 | orders with 0.07 <= p < 0.085:  2,964, really late 1.6%

5. Choose on validation, apply to the exam
   validation: cheapest p >= 0.0593, calls 13,768 of 20,550 (67.0%), saving R$ 47,185 there
   exam, model, p >= 0.0593                   called 14,109  TP  641  FP 13,468  FN   31  TN  4,463 | R$   82,640  per order 4.442  saving R$  -28,880
   exam, early copy, p >= 0.0593              called 13,199  TP  631  FP 12,568  FN   41  TN  5,363 | R$   78,740  per order 4.233  saving R$  -24,980
   exam, hindsight, p >= 0.1267               called  2,475  TP  230  FP  2,245  FN  442  TN 15,686 | R$   51,185  per order 2.751  saving R$    2,575
   TunedThresholdClassifierCV, 100 thresholds: p >= 0.0618, validation cost R$ 119,530 (0.4 s)
      its grid: 0.0003 to 0.6096 in steps of 0.0062; 33 of the 100 lie below 0.2, where 99.4% of the validation orders are
   TunedThresholdClassifierCV, 20,509 thresholds: p >= 0.0593, validation cost R$ 118,975 (53.3 s)
   our sweep on validation: p >= 0.0593, cost R$ 118,975

6. Sensitivity: the price of a miss (call R$ 5, caught R$ 20, ignored R$ 0)
   miss R$ | ratio | formula | validation: cheapest, called | on the exam: saving | exam hindsight: cheapest, calls, saving
         30 |     2 | 0.3333  | p >= 0.1844,  1.0%       | R$   -2,640       | p >= 0.6368,      2, R$      20
         40 |     4 | 0.2000  | p >= 0.1079,  7.7%       | R$  -14,380       | p >= 0.3187,     41, R$      95
         50 |     6 | 0.1429  | p >= 0.0897, 12.9%       | R$  -22,275       | p >= 0.2921,     92, R$     240
         60 |     8 | 0.1111  | p >= 0.0659, 52.0%       | R$  -36,305       | p >= 0.2921,     92, R$     440
         80 |    12 | 0.0769  | p >= 0.0593, 67.0%       | R$  -28,880       | p >= 0.1267,  2,475, R$   2,575
        100 |    16 | 0.0588  | p >= 0.0576, 70.8%       | R$  -16,965       | p >= 0.1095,  4,640, R$  10,035
        140 |    24 | 0.0400  | p >= 0.0353, 95.6%       | R$   -3,450       | p >= 0.0988,  6,497, R$  28,140
        200 |    36 | 0.0270  | p >= 0.0289, 98.3%       | R$   34,275       | p >= 0.0926,  7,677, R$  60,035

7. At most 5% of the orders called
   validation, at most 1,028 calls: cheapest p >= 0.1270, calls 1,028 (the limit binds: more calls would still pay there)
   exam, the number p >= 0.1270               called  2,449  TP  226  FP  2,223  FN  446  TN 15,708 | R$   51,315  per order 2.758  saving R$    2,445
   exam, operating point: top 930             called    930  TP   76  FP    854  FN  596  TN 17,077 | R$   53,470  per order 2.874  saving R$      290
   exam, hindsight with <= 930: p >= 0.2534   called    212  TP   30  FP    182  FN  642  TN 17,749 | R$   52,870  per order 2.842  saving R$      890
   the operating point: the riskiest 5% each period, never below p = 0.0593; on the exam the 930th probability is 0.1684, so the floor does not bite

8. Paired bootstrap of the saving per order (2,000 draws, seed 0)
   operating point (top 930)            saving per order +0.016, 95% interval -0.038 to +0.072 (R$ -710 to +1,340)
   hindsight, p >= 0.1267               saving per order +0.138, 95% interval +0.045 to +0.233 (R$ +830 to +4,331)
   validation choice, p >= 0.0593       saving per order -1.552, 95% interval -1.719 to -1.387 (R$ -31,980 to -25,800)

9. Regret prices (TP 0, FP 5, FN 60, TN 0) against the full prices
   full: p >= 0.1267, R$ 51,185; regret: p >= 0.1267, R$ 37,745; difference R$ 13,440 = 672 late × R$ 20
```
