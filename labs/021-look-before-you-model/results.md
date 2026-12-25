# Results: Look before you model

Runs of the lab on this server (PostgreSQL 19.0 in the container `orbit-postgres`, the Olist shop loaded by `python -m orbit.data.shop_db`; pandas 3.1.2, scikit-learn 1.10.0), on 2026-12-25, in a copy of the shop's database with identical data. Every count, share and split below was the same in every run: nothing in the lab depends on the load of the server, and the random split uses a fixed seed (21).

```bash
uv run python labs/021-look-before-you-model/look.py           # the whole lab
uv run python -m orbit.models.delivery.split                   # the split alone
uv run pytest tests/test_delivery_split.py tests/test_lab_021_look.py
```

Time: the script printed `total time` 2.0 to 2.3 s in five runs (median 2.1 s); the whole command, with starting Python and importing pandas and scikit-learn, took 3.43 to 3.74 s (median 3.54 s). Earlier runs of a slightly shorter version of the script, at a quieter moment, gave 1.6 to 1.9 s. The split alone took about 1 s (0.96, 0.99, 1.05 s).

## The split that 'The first model, end to end' uses

`split_by_time(orders)` in [`src/orbit/models/delivery/split.py`](../../src/orbit/models/delivery/split.py), cut date `CUT_DATE = 2018-06-01 00:00:00` on `order_purchase_timestamp`:

| Part | Rule | Orders | Purchases from / to | Late | Late share | "Always on time" accuracy |
|---|---|---|---|---|---|---|
| training set | bought before the cut | 77,867 | 2016-09-15 to 2018-05-31 | 5,862 | 7.53% | 92.47% |
| test set | bought at or after the cut | 18,603 | 2018-06-01 to 2018-08-29 | 672 | 3.61% | 96.39% |
| all | | 96,470 | | 6,534 | 6.77% | 93.23% |

The test set is the newest 19.3% of the orders.

## The output of one run

```
=== Part 1: rows and columns ===
shape: 96,470 rows, 9 columns
order_id                                    str
customer_id                                 str
order_status                                str
order_purchase_timestamp         datetime64[us]
order_approved_at                datetime64[us]
order_delivered_carrier_date     datetime64[us]
order_delivered_customer_date    datetime64[us]
order_estimated_delivery_date    datetime64[us]
late                                      int64
one row (the first order, oldest purchase):
order_id                         bfbd0f9bdef84302105ad712db648a6c
customer_id                      86dc2ffce2dfff336de2f386a786e574
order_status                                            delivered
order_purchase_timestamp                      2016-09-15 12:16:38
order_approved_at                             2016-09-15 12:16:38
order_delivered_carrier_date                  2016-11-07 17:11:53
order_delivered_customer_date                 2016-11-09 07:47:38
order_estimated_delivery_date                 2016-10-04 00:00:00
late                                                            1
order_id unique (one row per order): True

=== Part 2: missing values ===
                               missing  share
order_id                             0 0.000%
customer_id                          0 0.000%
order_status                         0 0.000%
order_purchase_timestamp             0 0.000%
order_approved_at                   14 0.015%
order_delivered_carrier_date         1 0.001%
order_delivered_customer_date        0 0.000%
order_estimated_delivery_date        0 0.000%
late                                 0 0.000%

=== Part 3: class balance ===
on time (0): 89,936  late (1): 6,534
late share (mean of the 0/1 column): 0.0677
on-time orders per late order: 13.8

=== Part 4: the late share, month by month ===
                          orders  late late_share
order_purchase_timestamp                         
2016-09                        1     1    100.00%
2016-10                      265     2      0.75%
2016-12                        1     0      0.00%
2017-01                      750    22      2.93%
2017-02                     1653    49      2.96%
2017-03                     2546   116      4.56%
2017-04                     2303   151      6.56%
2017-05                     3545   106      2.99%
2017-06                     3135    95      3.03%
2017-07                     3872   108      2.79%
2017-08                     4193   122      2.91%
2017-09                     4150   182      4.39%
2017-10                     4478   187      4.18%
2017-11                     7288   904     12.40%
2017-12                     5513   411      7.46%
2018-01                     7069   403      5.70%
2018-02                     6555   926     14.13%
2018-03                     7003  1328     18.96%
2018-04                     6798   306      4.50%
2018-05                     6749   443      6.56%
2018-06                     6096    71      1.16%
2018-07                     6156   208      3.38%
2018-08                     6351   393      6.19%
the 8 weeks with the highest late share (weeks with at least 100 orders):
  2018-02-26/2018-03-04: 1,849 orders, 26.3% late
  2018-03-05/2018-03-11: 1,598 orders, 24.8% late
  2018-03-12/2018-03-18: 1,541 orders, 21.1% late
  2018-02-19/2018-02-25: 1,713 orders, 19.0% late
  2017-11-20/2017-11-26: 2,915 orders, 17.3% late
  2017-11-27/2017-12-03: 2,046 orders, 14.6% late
  2018-02-12/2018-02-18: 1,595 orders, 12.9% late
  2018-05-14/2018-05-20: 1,805 orders, 12.1% late

=== Part 5: the split by time ===
cut date: 2018-06-01 00:00:00
training set: 77,867 orders, 2016-09-15 to 2018-05-31, 5,862 late (7.53%)
test set:     18,603 orders, 2018-06-01 to 2018-08-29, 672 late (3.61%)
test share of all orders: 19.3%
baseline 'always on time' on the training set: accuracy 92.47%
baseline 'always on time' on the test set: accuracy 96.39%
training orders delivered on or after the cut (label unknown on the cut day): 2,438, of them late: 20.3%
orders still 'shipped' (no delivery yet), by month of purchase in 2018:
  2018-01: 74  2018-02: 57  2018-03: 133  2018-04: 99  2018-05: 54  2018-06: 43  2018-07: 60  2018-08: 47

=== Part 6: a random split lets the future leak in ===
random   test late share 6.83%; on average 50.0% of the training orders are newer than a test order
by time  test late share 3.61%; on average 0.0% of the training orders are newer than a test order
rule: 'late if the training late share of the order's week >= 0.2'
random   accuracy 90.51%, caught 231 of 1,270 late orders, called 957 orders late
by time  accuracy 96.39%, caught 0 of 672 late orders, called 0 orders late

=== Part 7: inputs from four more tables (late shares on the training set only) ===
customers without a map position: 278, sellers: 7, products without a weight: 2
item rows: 110,189 for 96,470 orders
orders with more than one item: 9,635
orders with more than one seller: 1,275
             missing  share
distance_km      476 0.493%
weight_kg         16 0.017%
price              0 0.000%
freight            0 0.000%
       distance_km  weight_kg    price  freight
count      95994.0    96454.0  96470.0  96470.0
mean         602.1        2.4    137.0     22.8
std          593.9        4.8    209.1     21.6
min            0.0        0.0      0.8      0.0
25%          189.3        0.3     45.9     13.8
50%          435.6        0.8     86.5     17.2
75%          800.3        2.0    149.9     24.0
max         8677.9      184.4  13440.0   1795.0
orders with a distance above 4,000 km: 4
training orders without a distance: 398, late 9.3%; with a distance: 7.5%

late share by quarter of distance_km (training set):
                    orders late_share
distance_km                          
(-0.001, 209.387]    19368      4.08%
(209.387, 443.975]   19367      7.39%
(443.975, 806.397]   19367      8.30%
(806.397, 5338.62]   19367     10.30%

late share by quarter of weight_kg (training set):
               orders late_share
weight_kg                       
(0.001, 0.3]    19957      6.88%
(0.3, 0.8]      20052      7.48%
(0.8, 2.15]     18427      7.67%
(2.15, 184.4]   19415      8.11%

late share by quarter of price (training set):
                  orders late_share
price                              
(0.849, 45.9]      19532      6.47%
(45.9, 86.9]       19474      7.43%
(86.9, 149.9]      19506      7.66%
(149.9, 13440.0]   19355      8.57%

late share by quarter of freight (training set):
                  orders late_share
freight                            
(-0.001, 13.805]   19467      4.00%
(13.805, 16.79]    19502      7.50%
(16.79, 23.7]      19533      9.35%
(23.7, 1002.29]    19365      9.27%

total time: 2.0 s
```
