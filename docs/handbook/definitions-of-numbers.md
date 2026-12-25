# How Orbit defines its numbers

*Audience: staff · Owner: Data team · Last updated: 2026-04-07*

Two reports that use the same word for two different calculations will show two different numbers, and both will look right. This page fixes the meaning of the numbers that Orbit reports, so that everyone counts the same way. The tables named below are those of the shop's database: the Olist data (real orders of a Brazilian online marketplace), loaded in the course's phase *The shop's database*.

## Orders and customers

- **Order**: one checkout, one row of the table `orders`. An order can have several items from several sellers.
- **Customer**: one person, counted by `customer_unique_id`. The column `customer_id` is new for every order, so counting it counts orders, not people.
- **Delivered order**: an order with the status `delivered` and a delivery date (`order_delivered_customer_date`) filled in.
- **Cancelled order**: an order with the status `canceled`. Cancelled orders are left out of every number below, unless the number says otherwise.

## Delivery

- **Late delivery**: a delivered order whose delivery date is later than its estimated delivery date (`order_estimated_delivery_date`), comparing the dates only, not the times of day. This matches the promise to customers on [Delivery promise and late deliveries](delivery-and-late-deliveries.md).
- **Late delivery rate**: late deliveries divided by delivered orders, counted in the **month of the delivery**. For example, 7 late out of 100 delivered in May is a late delivery rate of 7% for May.
- **On-time rate**: 100% minus the late delivery rate.
- **Days late**: the delivery date minus the estimated date, in days, for late deliveries only. Report the median (the middle value), not the average, because a few lost parcels make the average misleading.

## Money

- **GMV** (gross merchandise value): the total price of the items in orders that were not cancelled, **without** delivery fees.
- **Revenue**: the money Orbit itself keeps: commissions and fixed fees from sellers (see [Seller rules](seller-rules.md)), plus Extended Warranty sales. GMV is not revenue.
- **Average order value**: GMV divided by the number of orders that were not cancelled.

**Since 7 April 2026, GMV leaves out delivery fees.** Before, it included them, so GMV in reports made before that date is higher than the same months in new reports.

## Customers over time

- **Active customer**: a customer (a `customer_unique_id`) with at least one order that was not cancelled in the **last 90 days**.
- **Repeat customer**: a customer with at least two orders that were not cancelled, ever.

## Quality

- **Average review score**: the average of the stars of the reviews written in the period, 1 to 5.
- **Refund rate**: orders with at least one refunded item, divided by delivered orders, in the month of the refund.
