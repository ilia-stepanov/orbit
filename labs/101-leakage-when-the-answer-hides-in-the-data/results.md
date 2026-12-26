# Results: Leakage: when the answer hides in the data

Four runs of the final `leakage.py` on this server on 2026-12-26 (NumPy 2.5.5, scikit-learn 1.10.0, pandas 3.1.2, Python 3.12, PostgreSQL 19.0 with the Olist shop, read only); earlier runs of a version without the two lines about the approval time and the twins printed the same numbers otherwise. The script's own clock said 13.9, 13.2, 14.0 and 13.7 s; the whole command, with starting Python, about 15 s (14.4 to 15.5 s in three timed runs). The random steps have fixed seeds: the random split of leak 3 (`train_test_split(..., random_state=0)`) and the shuffle of the audit (seed 0). The four runs printed the same numbers except the time (checked with `diff`). The last run is printed in full below.

```bash
uv run python labs/101-leakage-when-the-answer-hides-in-the-data/leakage.py   # about 15 seconds
uv run pytest tests/test_models_leakage.py                                    # the checks, on made-up tables
```

Two details of the runs:

- **Distances are rounded to a millimetre.** PostgreSQL averages the map points of a zip code in parallel, so the last digits of `distance_km` change from load to load (we saw three different hashes of the column in three loads, with the same sum to 10 digits). The honest model does not notice, but the fits with thousands of one-hot id columns moved in the fourth decimal (exam AUC 0.6838 to 0.6856 for "ids, split by time"). The script rounds the distance to 6 decimals of a km, and the runs became identical. The seller-only fit still moved from 0.6762 to 0.6759 when the rounding was added: fits with thousands of id columns are sensitive in the third or fourth decimal, the three honest inputs are not.
- **Four threads.** With all 80 threads of the server, the first version of the script took 197 s (169 minutes of processor time); the slow part was the one-hot fits (leak 3 with both ids: 20.3 s with all threads, 1.4 s with 4). `main()` limits the number libraries to 4 threads with `threadpoolctl` (installed with scikit-learn).

## What was planted

| Leak | Kind | Exactly what |
|---|---|---|
| 1 | target leakage (a column filled in after the event) | `review_days` = days from the purchase to `order_reviews.review_creation_date` of the order's first review (earliest creation date; 646 delivered orders have no review and get the training median) |
| 2 | train-test contamination (statistics computed before the split) | `seller_share_all` = the seller's late share over all 96,470 orders, the exam and the order's own label included; and the medians and the scaling of the inputs computed on all 96,470 orders |
| 3 | groups on both sides, with a feature that identifies them | a random split (18,603 exam orders drawn from all months, seed 0) instead of the split by time, with one-hot columns for `seller_id` (the seller of the first item) and `customer_unique_id` |

## The main numbers

| Run | Exam | Exam AUC | Top 930 late | Precision | Lift | Training AUC |
|---|---|---|---|---|---|---|
| honest model | by time (3.61% late) | 0.7343 | 76 | 0.0817 | 2.26 | 0.6234 |
| leak 1 | by time | 0.9948 | 661 | 0.7108 | 19.68 | 0.9803 |
| leak 2a (medians, scaling only) | by time | 0.7344 | 76 | 0.0817 | 2.26 | 0.6234 |
| leak 2 | by time | 0.8045 | 166 | 0.1785 | 4.94 | 0.7339 |
| honest model | random (6.70% late) | 0.6257 | 140 | 0.1505 | 2.25 | 0.6199 |
| leak 3 | random | 0.6761 | 169 | 0.1817 | 2.71 | 0.9547 |
| all three | random | 0.9826 | 850 | 0.9140 | 13.63 | 0.9858 |
| after the fixes | by time | 0.7343 | 76 | 0.0817 | 2.26 | 0.6234 |

The best any list of 930 can do on the exam by time is 672 late (precision 0.7226); on the random exam, 930.

## Practice step 3: a column a colleague proposes

The snippet of practice step 3 (the days from the purchase to the handover to the carrier, `order_delivered_carrier_date`), pasted into the terminal, about 4 seconds:

```
                   auc  strength   missing  flagged
column
carrier_days  0.633575  0.633575  0.000013    False
                after  median_days  unknown_time
feature
carrier_days  0.99829      2.20147       0.00001
exam AUC with carrier_days 0.8520, top 930: 280 late
```

## The full output of the last run

```
1. The data and the honest model
   96,470 delivered orders; training 77,867 (before 2018-06-01), exam 18,603, 672 late
   orders without a review: 646; sellers 2,960; customers 93,350
   honest model (split by time)                 exam AUC 0.7343  top 930:  76 late, precision 0.0817, lift  2.26 (exam late 3.61%) | training AUC 0.6234

2. Three planted leaks: alone and all together
   honest model, split by time                  exam AUC 0.7343  top 930:  76 late, precision 0.0817, lift  2.26 (exam late 3.61%) | training AUC 0.6234
   leak 1: + review_days                        exam AUC 0.9948  top 930: 661 late, precision 0.7108, lift 19.68 (exam late 3.61%) | training AUC 0.9803
   leak 2a: medians and scaling on all rows     exam AUC 0.7344  top 930:  76 late, precision 0.0817, lift  2.26 (exam late 3.61%) | training AUC 0.6234
   leak 2: + seller_share_all, prep on all rows exam AUC 0.8045  top 930: 166 late, precision 0.1785, lift  4.94 (exam late 3.61%) | training AUC 0.7339
   honest model, random split (leak 3's exam)   exam AUC 0.6257  top 930: 140 late, precision 0.1505, lift  2.25 (exam late 6.70%) | training AUC 0.6199
   leak 3: random split + seller and customer ids exam AUC 0.6761  top 930: 169 late, precision 0.1817, lift  2.71 (exam late 6.70%) | training AUC 0.9547
   leak 3, seller id only                       exam AUC 0.6759  top 930: 170 late, precision 0.1828, lift  2.73 (exam late 6.70%) | training AUC 0.7352
   leak 3, customer id only                     exam AUC 0.6284  top 930: 145 late, precision 0.1559, lift  2.33 (exam late 6.70%) | training AUC 0.9720
   all three together                           exam AUC 0.9826  top 930: 850 late, precision 0.9140, lift 13.63 (exam late 6.70%) | training AUC 0.9858

3. The leaky model on the day of use (trained with leaks 1 and 2, split by time)
   exam as stored (the answers leak in)         exam AUC 0.9950  top 930: 661 late, precision 0.7108, lift 19.68 (exam late 3.61%) | training AUC 0.9810
   exam as known at the purchase                exam AUC 0.7483  top 930: 164 late, precision 0.1763, lift  4.88 (exam late 3.61%) | training AUC 0.9810
   review_days        as stored AUC 0.9948; at the purchase 0.7478
   seller_share_all   as stored AUC 0.8042; at the purchase 0.6515
   weights: distance_km +0.50, weight_kg +0.09, promised_days -0.45
   weights: distance_km +0.10, weight_kg +0.07, promised_days -5.88, review_days +5.68
   promised_days alone: exam AUC 0.2556 (fewer promised days, more late), training orders 0.4841
   the same on the validation months (trained before March, scored March to May):
     honest model   as stored AUC 0.6604, top 930: 249 late; at the purchase AUC 0.6604, top 930: 249 late
     leaks 1 and 2  as stored AUC 0.9852, top 930: 898 late; at the purchase AUC 0.5202, top 930: 58 late

4a. Too good to be true
   each column alone, on the 77,867 training orders (flag at 0.8):
     review_days        AUC 0.9322  strength 0.9322  missing 0.72%  <-- too good
     seller_share_all   AUC 0.7066  strength 0.7066  missing 0.00%
     distance_km        AUC 0.5983  strength 0.5983  missing 0.51%
     weight_kg          AUC 0.5173  strength 0.5173  missing 0.02%
     promised_days      AUC 0.4841  strength 0.5159  missing 0.00%
   adding one column to the model (trained before March 2018, scored March to May):
     three honest inputs: validation AUC 0.6604
     + review_days        0.9848  jump +0.3245
     + seller_share_all   0.7414  jump +0.0811
     + customer id         0.6606  jump +0.0003
   training AUC against exam AUC (from part 2):
     honest model, split by time                    0.6234 vs 0.7343  gap -0.1108
     leak 1: + review_days                          0.9803 vs 0.9948  gap -0.0146
     leak 2a: medians and scaling on all rows       0.6234 vs 0.7344  gap -0.1110
     leak 2: + seller_share_all, prep on all rows   0.7339 vs 0.8045  gap -0.0706
     honest model, random split (leak 3's exam)     0.6199 vs 0.6257  gap -0.0058
     leak 3: random split + seller and customer ids 0.9547 vs 0.6761  gap +0.2786
     leak 3, seller id only                         0.7352 vs 0.6759  gap +0.0593
     leak 3, customer id only                       0.9720 vs 0.6284  gap +0.3436
     all three together                             0.9858 vs 0.9826  gap +0.0032

4b. Known at prediction time: a timeline per column (moment = the purchase)
   distance_km        known after the purchase in   0.00% of orders; median   0.00 days after; time unknown 0.00%
   weight_kg          known after the purchase in   0.00% of orders; median   0.00 days after; time unknown 0.00%
   promised_days      known after the purchase in   0.00% of orders; median   0.00 days after; time unknown 0.00%
   review_days        known after the purchase in  99.99% of orders; median  10.48 days after; time unknown 0.67%
   seller_share_all   known after the purchase in 100.00% of orders; median 187.34 days after; time unknown 0.00%
   carrier handover   known after the purchase in  99.83% of orders; median   2.20 days after; time unknown 0.00%
   payment approved   known after the purchase in  98.71% of orders; median   0.01 days after; time unknown 0.01%
   review_score       known after the purchase in  99.99% of orders; median  10.48 days after; time unknown 0.67%
   payment approved: median 20.6 minutes after the purchase
   review form sent after the promised day: 8.32% of orders; late among them 79.11%, late among the others 0.08%

4c. Fit on the training rows only: the audit
   distance_km (prep)   exam labels shuffled: training rows changed   0.00%, exam rows changed   0.00% | exam rows removed: training rows changed 100.00%
   review_days          exam labels shuffled: training rows changed   0.00%, exam rows changed   0.00% | exam rows removed: training rows changed   0.00%
   seller_share_all     exam labels shuffled: training rows changed  47.11%, exam rows changed  63.14% | exam rows removed: training rows changed  79.33%
   median distance: all orders 435.63 km, training orders 443.97 km
   5 time folds: pipeline fitted inside each fold AUC 0.6211; medians and scaling fitted on all training orders first 0.6211
   seller share done honestly (TargetEncoder in the pipeline, model B): exam AUC 0.7098, top 930: 74 late

4d. Groups on both sides: exam orders whose group is also in training
   split by time seller_id           87.09% of exam orders; 1,260 of 1,783 exam groups on both sides
   split by time customer_unique_id   2.36% of exam orders; 419 of 18,384 exam groups on both sides
   random split  seller_id           99.31% of exam orders; 1,874 of 1,987 exam groups on both sides
   random split  customer_unique_id   5.04% of exam orders; 910 of 18,483 exam groups on both sides

4e. Duplicates across the split (exam orders that copy a training order)
   split by time same three inputs and label: 21; same inputs and same customer: 3
   random split  same three inputs and label: 70; same inputs and same customer: 39
   random split twins: 39; same seller 39, same answer 37, bought within an hour of each other 22

4f. Id-like columns, and how much the model leans on them
   order_id             name ends in id
   customer_unique_id   name ends in id
   seller_id            name ends in id
   random split, without seller_id          exam AUC 0.6284 (with both ids 0.6761: the id is worth +0.0478)
   random split, without customer_unique_id exam AUC 0.6759 (with both ids 0.6761: the id is worth +0.0002)

4g. The split by time as the default
   ids as inputs, split by time                 exam AUC 0.6855  top 930:  77 late, precision 0.0828, lift  2.29 (exam late 3.61%) | training AUC 0.9516
   training orders delivered on or after the cut (answer unknown on 2018-06-01): 2,438, 20.26% late
   honest model, only answers known at the cut  exam AUC 0.7241  top 930:  71 late, precision 0.0763, lift  2.11 (exam late 3.61%) | training AUC 0.6122

5. After the fixes
   review_days dropped (4b), the seller share dropped (4c: model B is worse),
   ids dropped (4f), split by time (4g), statistics inside the pipeline (4c):
   the honest model                             exam AUC 0.7343  top 930:  76 late, precision 0.0817, lift  2.26 (exam late 3.61%) | training AUC 0.6234

The checklist (src/orbit/models/leakage.py, CHECKLIST):
   1. too good to be true: Does one column alone score near AUC 1, does the training score far exceed the exam score, or does the score jump when one column is added?
   2. known at prediction time: For every column: when does its value become known, and is that before the moment of prediction (a timeline per column)?
   3. fit on the training rows only: Is every statistic (medians, scaling, encodings, selections) fitted inside a pipeline on the training rows only, and does nothing change when the exam's labels change?
   4. groups on both sides: How many exam rows have their customer, seller or patient also in training, and will real use meet those groups?
   5. duplicates across the split: Are some exam rows exact copies of training rows?
   6. id-like columns: Is an identifier (or a column that works like one) among the inputs, and does the model lean on it?
   7. split by time by default: Is the exam later than the training data, with labels known before the cut, as in real use?
total time 13.2 s
```
