# Results: Kimball, Inmon and Data Vault

Runs of `three_models.py` on this server on 2026-12-27: 2 × Intel Xeon E5-2698 v4 (80 hardware threads), Python 3.12.16, DuckDB 2.0.1 (in memory, default threads), pandas 3.1.2, psycopg 3.3.11, PostgreSQL 19.0 in the container `orbit-postgres`. No graphics card. The script only reads the shop's database; every model lives in DuckDB in memory. The runs used a copy of the shop's database (`POSTGRES_DB=orbit_138`, identical to `orbit`); the owner runs the same commands without that variable. Other programs shared the server, so every query time is a median of 7 runs inside the script, and the tables below give the range over three script runs. Everything except the times was identical in every run.

```bash
uv run python labs/138-kimball-inmon-and-data-vault/three_models.py               # the slice '2c': about 4 s
uv run python labs/138-kimball-inmon-and-data-vault/three_models.py --prefix ""   # the whole shop: 31.5-32.6 s, peak memory 1.36-1.50 GB (/usr/bin/time -v)
```

## Summary

| | Slice '2c' (390 people, 399 orders, 442 items) | Whole shop (96,096 people, 99,441 orders, 112,650 items) |
|---|---|---|
| Kimball star: tables, rows | 5, 2,217 | 5, 346,616 |
| Inmon warehouse (3NF): tables, rows | 7, 2,486 (+ mart 3 tables, 1,218 rows) | 7, 541,450 (+ mart 3, 241,956) |
| Data Vault: tables, rows | 11, 4,109 | 11, 885,933 |
| Inmon's mart vs Kimball's star | 0 rows differ in each of 3 tables | 0 rows differ |
| Data Vault load | 20 monthly batches, 4,038 rows, 2.6-2.8 s; last batch again: 0 rows | 25 batches, 885,862 rows, 21.0-21.2 s; again: 0 rows |
| Address versions (dim_customer = customer_address = sat_customer_address) | 393 for 390 people | 96,355 for 96,096 people |
| Q1 lines / joins / tables: Kimball, Inmon, DV | 5/1/2, 7/2/3, 15/4/5 | same queries |
| Q2 lines / joins / tables | 10/3/3, 12/4/5, 19/5/6 | same queries |
| Q1 median ms: Kimball, Inmon, DV | 2.88-3.76, 4.26-5.48, 9.38-9.87 | 29.8-32.9, 62.6-74.4, 172.2-203.7 |
| Q2 median ms | 4.79-4.84, 6.40-7.12, 9.03-9.37 | 40.3-54.2, 60.8-71.4, 163.1-234.3 |
| New source (loyalty app, made up): rows updated K / I / DV | 122 / 122 / 0 | 29,139 / 29,139 / 0 |
| New source: tables created+altered K / I / DV | 0+1 / 1+1 / 1+0 | the same |
| A move: rows inserted+updated K / I / DV | 1+1 / 2+2 / 1+0 | the same |
| Answers of Q1 and Q2 the same in all three models | yes, before and after the changes | yes |

The three slice orders without items (two `unavailable`, one `canceled`) were paid 478.55 in total, which is the gap between "items + freight" (30,183.22) and "paid" (30,661.77) for 2017 in the drill-across. In 2018 the gap is one cent on one order (188.70 against 188.69).

A first version of the hub loader wrote `NOT EXISTS (... WHERE h.hk_customer = md5(... customer_unique_id ...))` without naming the batch table, so `customer_unique_id` meant the hub's own column: the hub kept 4 people of 390. Both questions still gave the right answers, because they do not read the hubs. The fix writes every batch column as `b.column`; a check of hub rows against distinct business keys (390 = 390) catches this mistake.

## Slice '2c', run 1 (full output)

```
Slice '2c': 390 people, 399 orders, 442 items, 383 products, 408 payments
  Inmon's mart vs Kimball's star, dim_customer: 0 rows differ
  Inmon's mart vs Kimball's star, dim_product: 0 rows differ
  Inmon's mart vs Kimball's star, fact_order_item: 0 rows differ
  Data Vault: 20 monthly batches, 4,038 rows inserted in 2.8 s
  loading the last month (2018-08) again inserted 0 rows
  people: hub_customer 390 rows; address versions: sat_customer_address 393, dim_customer 393, inmon.customer_address 393
    a person who moved: 2c45ab66... amambai, MS from 2017-12-18 12:06:57
    a person who moved: 2c45ab66... santa maria, RS from 2018-08-02 12:05:57
    a person who moved: 2c6a9147... ponta grossa, PR from 2017-11-06 21:44:01
    a person who moved: 2c6a9147... navegantes, SC from 2018-01-16 21:39:46
  hash key of 2c613e1d...: 9df283ad1421be8d30a83d1a4cc420b3 (Python hashlib agrees: True)

The three models
  model                  tables      rows
  kimball                     5     2,217   dim_customer 393, dim_date 591, dim_product 383, fact_order_item 442, fact_payment 408
  inmon                       7     2,486   category 71, customer 390, customer_address 393, order_item 442, payment 408, product 383, sales_order 399
  inmon_mart                  3     1,218   dim_customer 393, dim_product 383, fact_order_item 442
  dv                         11     4,109   hub_customer 390, hub_order 399, hub_product 383, link_order_customer 399, link_order_item 442, ref_category 71, sat_customer_address 393, sat_order 399, sat_order_item 442, sat_order_payment 408, sat_product 383

The same two questions
  before the changes: Q1 (same in all three: True): SP 22,331.53, RJ 7,639.14, RS 4,393.58, MG 4,038.03, PR 3,311.33
  before the changes: Q2 (same in all three: True): computers 3,399.99, watches_gifts 1,794.79, furniture_decor 1,640.90, health_beauty 1,527.85, bed_bath_table 1,501.05
  Q1 by the state at the time of the order -> by today's state: MS 417.80 -> 247.90, PR 3,311.33 -> 3,266.43, RS 4,393.58 -> 4,563.48, SC 2,196.88 -> 2,241.78

  query        lines joins tables  median ms
  Q1 kimball       5     1      2       2.88
  Q1 inmon         7     2      3       4.26
  Q1 dv           15     4      5       9.79
  Q2 kimball      10     3      3       4.84
  Q2 inmon        12     4      5       7.12
  Q2 dv           19     5      6       9.03

  JOINs needed to LOAD the item rows: Kimball fact_order_item 3, Data Vault link_order_item and sat_order_item 0 (each reads the batch and its own table only)

Drill-across through the conformed date dimension (Kimball)
  2017: items + freight    30,183.22   paid    30,661.77
  2018: items + freight    34,263.52   paid    34,263.51
  joining the two facts directly on order_id instead: items + freight = 65,783.22 (fan-out)

A new source: the loyalty app sends 123 people with a tier (3 of them unknown to the shop)

What the new source changed (tables created/altered, rows inserted/updated)
  model      tables created tables altered rows inserted rows updated
  kimball                 0              1             3          122
  inmon                   1              1           129          122
  dv                      1              0           126            0

A customer moves: 2c03157b... from rio de janeiro, RJ to campinas, SP on 2018-10-20

What the move changed
  model      tables created tables altered rows inserted rows updated
  kimball                 0              0             1            1
  inmon                   0              0             2            2
  dv                      0              0             1            0

  after the changes: Q1 (same in all three: True): SP 22,331.53, RJ 7,639.14, RS 4,393.58, MG 4,038.03, PR 3,311.33
  after the changes: Q2 (same in all three: True): computers 3,399.99, furniture_decor 1,939.90, watches_gifts 1,794.79, health_beauty 1,527.85, bed_bath_table 1,501.05
```

Runs 2 and 3 printed the same apart from the times: Data Vault load 2.6 s and 2.8 s; Q1 Kimball 3.31 and 3.76 ms, Inmon 4.66 and 5.48, DV 9.38 and 9.87; Q2 Kimball 4.82 and 4.79, Inmon 6.49 and 6.40, DV 9.37 and 9.06.

## Whole shop, run 1 (full output)

```
Slice '': 96,096 people, 99,441 orders, 112,650 items, 32,951 products, 103,886 payments
  Inmon's mart vs Kimball's star, dim_customer: 0 rows differ
  Inmon's mart vs Kimball's star, dim_product: 0 rows differ
  Inmon's mart vs Kimball's star, fact_order_item: 0 rows differ
  Data Vault: 25 monthly batches, 885,862 rows inserted in 21.0 s
  loading the last month (2018-10) again inserted 0 rows
  people: hub_customer 96,096 rows; address versions: sat_customer_address 96,355, dim_customer 96,355, inmon.customer_address 96,355
    a person who moved: 1f90117a... curitiba, PR from 2017-08-13 20:03:35
    a person who moved: 1f90117a... imbituba, SC from 2018-01-13 13:52:54
    a person who moved: 2410195f... canoas, RS from 2017-09-06 21:55:50
    a person who moved: 2410195f... sao caetano do sul, SP from 2017-09-06 22:07:43
    a person who moved: 2c45ab66... amambai, MS from 2017-12-18 12:06:57
    a person who moved: 2c45ab66... santa maria, RS from 2018-08-02 12:05:57
  hash key of 7c396fd4...: 3637b962fe08c40c3955369dc2620a8b (Python hashlib agrees: True)

The three models
  model                  tables      rows
  kimball                     5   346,616   dim_customer 96,355, dim_date 774, dim_product 32,951, fact_order_item 112,650, fact_payment 103,886
  inmon                       7   541,450   category 71, customer 96,096, customer_address 96,355, order_item 112,650, payment 103,886, product 32,951, sales_order 99,441
  inmon_mart                  3   241,956   dim_customer 96,355, dim_product 32,951, fact_order_item 112,650
  dv                         11   885,933   hub_customer 96,096, hub_order 99,441, hub_product 32,951, link_order_customer 99,441, link_order_item 112,650, ref_category 71, sat_customer_address 96,355, sat_order 99,441, sat_order_item 112,650, sat_order_payment 103,886, sat_product 32,951

The same two questions
  before the changes: Q1 (same in all three: True): SP 5,202,955.05, RJ 1,824,092.67, MG 1,585,308.03, RS 750,304.02, PR 683,083.76
  before the changes: Q2 (same in all three: True): bed_bath_table 478,669.41, health_beauty 462,579.92, watches_gifts 435,009.92, sports_leisure 386,144.31, computers_accessories 350,747.88
  Q1 by the state at the time of the order -> by today's state: BA 511,349.99 -> 511,120.00, CE 227,254.71 -> 227,486.51, DF 302,603.94 -> 301,803.24, ES 275,037.31 -> 275,127.21, GO 294,591.95 -> 294,878.94, MA 119,648.22 -> 119,961.02, MG 1,585,308.03 -> 1,585,069.01, MS 116,812.64 -> 116,642.74, MT 156,453.53 -> 156,538.63, PB 115,268.08 -> 115,019.19, PE 262,788.03 -> 262,576.53, PR 683,083.76 -> 682,128.89, RJ 1,824,092.67 -> 1,823,953.48, RO 46,140.64 -> 46,259.54, RS 750,304.02 -> 750,384.02, SC 520,553.34 -> 520,096.44, SE 58,920.85 -> 59,096.94, SP 5,202,955.05 -> 5,205,024.43

  query        lines joins tables  median ms
  Q1 kimball       5     1      2      31.80
  Q1 inmon         7     2      3      69.11
  Q1 dv           15     4      5     182.53
  Q2 kimball      10     3      3      40.27
  Q2 inmon        12     4      5      60.76
  Q2 dv           19     5      6     163.07

  JOINs needed to LOAD the item rows: Kimball fact_order_item 3, Data Vault link_order_item and sat_order_item 0 (each reads the batch and its own table only)

Drill-across through the conformed date dimension (Kimball)
  2016: items + freight    57,183.21   paid    59,362.34
  2017: items + freight 7,142,672.43   paid 7,249,746.73
  2018: items + freight 8,643,697.60   paid 8,699,763.05
  joining the two facts directly on order_id instead: items + freight = 16,566,543.85 (fan-out)

A new source: the loyalty app sends 29064 people with a tier (3 of them unknown to the shop)

What the new source changed (tables created/altered, rows inserted/updated)
  model      tables created tables altered rows inserted rows updated
  kimball                 0              1             3        29139
  inmon                   1              1         29070        29139
  dv                      1              0         29067            0

A customer moves: 000a5ad9... from porto alegre, RS to campinas, SP on 2018-10-20

What the move changed
  model      tables created tables altered rows inserted rows updated
  kimball                 0              0             1            1
  inmon                   0              0             2            2
  dv                      0              0             1            0

  after the changes: Q1 (same in all three: True): SP 5,202,955.05, RJ 1,824,092.67, MG 1,585,308.03, RS 750,304.02, PR 683,083.76
  after the changes: Q2 (same in all three: True): bed_bath_table 478,669.41, health_beauty 462,656.91, watches_gifts 435,009.92, sports_leisure 386,144.31, computers_accessories 350,747.88
```

Runs 2 and 3 printed the same apart from the times: Data Vault load 21.2 s and 21.1 s; Q1 Kimball 32.85 and 29.82 ms, Inmon 74.41 and 62.57, DV 172.23 and 203.72; Q2 Kimball 54.23 and 46.32, Inmon 71.03 and 71.44, DV 173.24 and 234.26.
