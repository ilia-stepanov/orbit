# Results: Grain, facts and dimensions

Runs of this lab on this server (PostgreSQL 19 in the container `orbit-postgres`, the Olist shop loaded by `python -m orbit.data.shop_db`), on 2026-12-27, in a copy of the shop's database with identical data (`POSTGRES_DB=orbit_128`). Every number below is a count or a sum: it is the same on every run.

The command only reads (its tables are TEMPORARY and vanish when it ends). The whole script took 3.40 to 3.52 s over three runs (median 3.47 s, `/usr/bin/time -f %e uv run python labs/128-grain-facts-and-dimensions/measure.py`), which the page rounds to "a few seconds".

```bash
uv run python labs/128-grain-facts-and-dimensions/measure.py
```

Its whole output:


=== 1. Four candidate grains (and some summaries): how many rows each ===

Rows per grain:

| grain | row_count |
|---|---|
| one order | 99,441 |
| one order that has items | 98,666 |
| one order item | 112,650 |
| one payment | 103,886 |
| one day of sales per product | 94,591 |
| one day of sales per seller | 69,413 |
| one day of sales per category | 18,990 |
| one day (with at least one order) | 634 |

=== 2. What a grain cannot see ===

Orders that the item grain does not have at all:

| order_status | orders_without_items |
|---|---|
| unavailable | 603 |
| canceled | 164 |
| created | 5 |
| invoiced | 2 |
| shipped | 1 |

Orders that an order-level row cannot split cleanly:

| orders_with_several_items | with_several_products | with_several_categories | with_several_sellers | paid_in_several_ways |
|---|---|---|---|---|
| 9,803 | 3,236 | 727 | 1,278 | 2,246 |

=== 3. Two grains in one table: order-level numbers on item rows ===

One order with two items, as the mixed table holds it:

| order_id | order_item_id | price | freight_value | order_paid | order_review |
|---|---|---|---|---|---|
| 0008288aa423d2a3f00fcb17cd7d8719 | 1 | 49.90 | 13.37 | 126.54 | 5.00 |
| 0008288aa423d2a3f00fcb17cd7d8719 | 2 | 49.90 | 13.37 | 126.54 | 5.00 |

Adding up and averaging in the mixed table (WRONG for order numbers):

| rows_item_grain | orders | sum_price_right | sum_order_paid_wrong | avg_review_wrong |
|---|---|---|---|---|
| 112,647 | 98,665 | 13,591,508.73 | 20,308,134.71 | 4.0332 |

Right way 1: one row per order first:

| orders | sum_paid_right | avg_review_right |
|---|---|---|
| 98,665 | 15,846,280.17 | 4.1051 |

Right way 2: allocate the order's payment to its items:

| sum_exact_shares | sum_shares_rounded_to_cents |
|---|---|
| 15,846,280.17 | 15,846,281.23 |

=== 4. Additive, semi-additive and non-additive measures ===

Additive: item prices added up by state give the shop's total:

| states | sum_of_the_states | shop_total |
|---|---|---|
| 27 | 13,591,643.70 | 13,591,643.70 |

A measure, not an attribute: products sold at several prices:

| products_sold | sold_at_more_than_one_price |
|---|---|
| 32,951 | 5,900 |

Semi-additive: orders on their way at midnight, March 2018:

| sum_over_31_days_wrong | average_level | level_on_1_march | level_on_31_march | lowest | highest |
|---|---|---|---|---|---|
| 121,785 | 3,928.5 | 3,692 | 3,852 | 3,620 | 4,122 |

The same level split by state on 31 March adds up:

| states | sum_of_the_states_on_31_march | sao_paulo | rio_de_janeiro |
|---|---|---|---|
| 27 | 3,852 | 1,003 | 739 |

Non-additive: the average item price of the categories:

| categories | cheapest_category_avg | dearest_category_avg | average_of_averages_wrong | sum_over_count_right |
|---|---|---|---|---|
| 74 | 25.34 | 1,098.34 | 146.32 | 120.65 |

Three of the categories:

| category | items | avg_price |
|---|---|---|
| computers | 203 | 1,098.34 |
| bed_bath_table | 11,115 | 93.30 |
| home_comfort_2 | 30 | 25.34 |

Non-additive: the average order value of the 12 months of 2017:

| months | orders | smallest_month | biggest_month | average_of_monthly_averages_wrong | sum_over_count_right |
|---|---|---|---|---|---|
| 12 | 45,101 | 800 | 7,544 | 162.56 | 160.74 |

The 12 months one by one:

| month | orders | avg_order_value |
|---|---|---|
| 2017-01 | 800 | 173.11 |
| 2017-02 | 1,780 | 163.99 |
| 2017-03 | 2,682 | 167.73 |
| 2017-04 | 2,404 | 173.79 |
| 2017-05 | 3,700 | 160.25 |
| 2017-06 | 3,245 | 157.56 |
| 2017-07 | 4,026 | 147.14 |
| 2017-08 | 4,331 | 155.71 |
| 2017-09 | 4,285 | 169.84 |
| 2017-10 | 4,631 | 168.36 |
| 2017-11 | 7,544 | 158.39 |
| 2017-12 | 5,673 | 154.84 |

Non-additive: distinct sellers per month of 2017:

| sum_of_monthly_sellers_wrong | sellers_in_2017_right |
|---|---|
| 7,428 | 1,784 |

=== 5. A date dimension ===

The calendar table:

| days | first_day | last_day | weekend_days | holidays | event_days |
|---|---|---|---|---|---|
| 852 | 2016-09-01 | 2018-12-31 | 244 | 23 | 7 |

Sales by kind of day, 2017-01-01 to 2018-08-31 (days with no sale = 0):

| kind_of_day | days | orders_per_day | revenue_per_day |
|---|---|---|---|
| Black Friday | 1 | 1,166.0 | 152,653.74 |
| ordinary weekday | 419 | 173.4 | 24,012.62 |
| weekend | 171 | 131.4 | 17,908.65 |
| Carnival | 4 | 133.8 | 16,003.49 |
| public holiday | 13 | 116.8 | 15,490.56 |

Sales by weekday, the same period:

| weekday_number | weekday_name | days | revenue_per_day |
|---|---|---|---|
| 1 | Monday | 87 | 25,591.40 |
| 2 | Tuesday | 87 | 24,858.70 |
| 3 | Wednesday | 87 | 24,201.15 |
| 4 | Thursday | 87 | 23,109.43 |
| 5 | Friday | 87 | 22,473.42 |
| 6 | Saturday | 86 | 17,390.42 |
| 7 | Sunday | 87 | 18,227.23 |

Three traps of date functions:

| day | year | week | iso_year | dow_0_is_sunday | isodow_7_is_sunday | day_name_padded |
|---|---|---|---|---|---|---|
| 2017-01-01 | 2017 | 52 | 2016 | 0 | 7 | [Sunday   ] |
| 2018-12-30 | 2018 | 52 | 2018 | 0 | 7 | [Sunday   ] |
| 2018-12-31 | 2018 | 1 | 2019 | 1 | 1 | [Monday   ] |
