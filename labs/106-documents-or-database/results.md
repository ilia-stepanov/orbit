# Results: documents or database?

Made by `documents_or_database.py score` and `route`; do not edit by hand.

## Numbers from documents (23 questions, 3 runs per mode)

| mode | right per run | wrong (all runs) | no answer (all runs) | median error of wrong | why wrong | coverage of aggregations | prompt tokens | seconds |
|---|---|---|---|---|---|---|---|---|
| rag | 5 / 5 / 5 | 24 | 30 | 77.3% | rows missing and added badly 9, rows were missing 12, read the wrong column 3 | 33% | 1111 | 2.44 |
| plain | 5 / 5 / 5 | 48 | 6 | 73.8% | added badly 6, copied one row 3, rows missing and added badly 18, rows were missing 18, read the wrong column 3 | 29% | 1017 | 2.09 |
| whole | 6 / 6 / 6 | 51 | 0 | 42.9% | copied one row 3, added badly 48 | 100% | 14916 | 6.82 |

SQL: every question right by construction, median 41.0 ms.

| id | kind | right answer (SQL) | rag | plain | whole |
|---|---|---|---|---|---|
| A1 | lookup | 385,708.78 | right (rows 100%; right 3/3) | right (rows 100%; right 3/3) | right (rows 100%; right 3/3) |
| A2 | lookup | 1,040.00 | right (rows 100%; right 3/3) | right (rows 100%; right 3/3) | right (rows 100%; right 3/3) |
| A3 | lookup | 2,004.91 | right (rows 100%; right 3/3) | right (rows 100%; right 3/3) | right (rows 100%; right 3/3) |
| A4 | sum | 983,213.44 | no answer (rows 100%; right 0/3) | wrong 43% off (rows 100%; right 0/3) | wrong 61% off (rows 100%; right 0/3) |
| A5 | sum | 6,155,806.98 | no answer (rows 7%; right 0/3) | no answer (rows 7%; right 0/3) | wrong 63% off (rows 100%; right 0/3) |
| A6 | sum | 2,975,612.23 | wrong 74% off (rows 38%; right 0/3) | wrong 87% off (rows 38%; right 0/3) | wrong 62% off (rows 100%; right 0/3) |
| A7 | count | 7.00 | no answer (rows 15%; right 0/3) | wrong 71% off (rows 15%; right 0/3) | wrong 43% off (rows 100%; right 0/3) |
| A8 | count | 7.00 | wrong (rows 33%; right 0/3) | wrong (rows 33%; right 0/3) | wrong 43% off (rows 100%; right 0/3) |
| A9 | max | 2017-11 | no answer (rows 4%; right 0/3) | wrong (rows 4%; right 0/3) | wrong (rows 100%; right 0/3) |
| A10 | max | 2017-11 | no answer (rows 15%; right 0/3) | wrong (rows 15%; right 0/3) | wrong (rows 100%; right 0/3) |
| A11 | max | RR | wrong (rows 10%; right 0/3) | wrong (rows 9%; right 0/3) | wrong (rows 100%; right 0/3) |
| A12 | average | 184,373.92 | no answer (rows 33%; right 0/3) | wrong 8% off (rows 25%; right 0/3) | wrong 25% off (rows 100%; right 0/3) |
| A13 | average | 139.69 | no answer (rows 0%; right 0/3) | no answer (rows 0%; right 0/3) | wrong 12% off (rows 100%; right 0/3) |
| B1 | lookup | 1,205,005.68 | right (rows 100%; right 3/3) | right (rows 100%; right 3/3) | right (rows 100%; right 3/3) |
| B2 | lookup | 3.62 | right (rows 100%; right 3/3) | right (rows 100%; right 3/3) | right (rows 100%; right 3/3) |
| B3 | sum | 13,591,643.70 | no answer (rows 34%; right 0/3) | wrong 76% off (rows 34%; right 0/3) | wrong 51% off (rows 100%; right 0/3) |
| B4 | sum | 8,984.00 | no answer (rows 100%; right 0/3) | wrong 22% off (rows 100%; right 0/3) | wrong 1% off (rows 100%; right 0/3) |
| B5 | count | 22.00 | wrong 77% off (rows 34%; right 0/3) | wrong 77% off (rows 34%; right 0/3) | wrong 55% off (rows 100%; right 0/3) |
| B6 | count | 17.00 | wrong (rows 8%; right 0/3) | wrong 88% off (rows 8%; right 0/3) | wrong 41% off (rows 100%; right 0/3) |
| B7 | max | health_beauty | wrong (rows 34%; right 0/3) | wrong (rows 34%; right 0/3) | right (rows 100%; right 3/3) |
| B8 | max | security_and_services | wrong (rows 24%; right 0/3) | wrong (rows 15%; right 0/3) | wrong (rows 100%; right 0/3) |
| B9 | average | 183,670.86 | no answer (rows 34%; right 0/3) | wrong 0% off (rows 34%; right 0/3) | wrong 32% off (rows 100%; right 0/3) |
| B10 | average | 90.79 | wrong 95% off (rows 100%; right 0/3) | wrong 95% off (rows 100%; right 0/3) | wrong 24% off (rows 100%; right 0/3) |

## The router

### keyword router: right per run [32] of 48

By label (run 1): {'documents': '6/14', 'database': '16/18', 'both': '3/8', 'neither': '7/8'}; same choice in every run: 48/48; median 0.2 ms.

| true \ chosen | documents | database | both | neither | none |
|---|---|---|---|---|---|
| documents | 6 | 2 | 3 | 3 | 0 |
| database | 0 | 16 | 0 | 2 | 0 |
| both | 0 | 5 | 3 | 0 | 0 |
| neither | 0 | 1 | 0 | 7 | 0 |

Mistakes (run 1):

- d01 documents -> both: My blender arrived broken. How many days do I have to report it?
- d04 documents -> neither: Refunds above which amount are checked by a team lead before they are paid?
- d05 documents -> neither: My order arrived 5 days after the estimated delivery date. What does Orbit give me?
- d06 documents -> database: How many times does the courier try to deliver a parcel?
- d07 documents -> both: How many interest-free instalments can I get on a credit card for an order of R$ 500?
- d10 documents -> database: How many business days does a seller have to hand a furniture order to the carrier?
- d12 documents -> both: How many wrong passwords in a row lock an Orbit account?
- d13 documents -> neither: Does Orbit offer a discount for students?
- s16 database -> neither: Do more people pay by boleto or by credit card?
- s17 database -> neither: Is delivery to Amazonas slower than to Paraná in practice?
- b01 both -> database: Did we keep our usual delivery time to the Northeast of Brazil in 2018?
- b02 both -> database: How many orders in 2018 arrived late enough to earn a discount code under our late-delivery rules?
- b03 both -> database: How many furniture orders in 2018 were handed to the carrier later than the seller rules allow?
- b05 both -> database: What share of orders to the North region in 2018 was above the value that gets free delivery there?
- b08 both -> database: How many boleto orders in 2018 were approved later than the number of days a customer has to pay a boleto?
- n05 neither -> database: How many days does February 2028 have?

### model router: right per run [42, 42, 42] of 48

By label (run 1): {'documents': '13/14', 'database': '14/18', 'both': '7/8', 'neither': '8/8'}; same choice in every run: 48/48; median 1821.0 ms.

| true \ chosen | documents | database | both | neither | none |
|---|---|---|---|---|---|
| documents | 13 | 0 | 1 | 0 | 0 |
| database | 0 | 14 | 4 | 0 | 0 |
| both | 0 | 1 | 7 | 0 | 0 |
| neither | 0 | 0 | 0 | 8 | 0 |

Mistakes (run 1):

- d02 documents -> both: How much does it cost to send back an item I no longer want?
- s01 database -> both: What share of all revenue comes from customers in each state, and what share do the biggest states make together?
- s07 database -> both: Which product category sells the most items to the customers of each state? Categories without an English name count under their Portuguese name, products without a category under 'unknown'.
- s11 database -> both: For each device, how many visitor-days reached each step of the funnel in order, and what were the conversions?
- s12 database -> both: What was the cancellation rate of each day from 1 to 10 August 2018, for all orders, and for the orders without a banned seller (a seller with at least 3 canceled orders and more than a quarter of their orders canceled)?
- b04 both -> database: How many customers counted as active in July 2018, by the definition our reports use?

Paired: model right and keyword wrong 16, the other way 6; sign test p = 0.052.

