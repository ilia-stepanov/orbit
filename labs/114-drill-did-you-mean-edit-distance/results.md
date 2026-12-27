# Results: Drill: did you mean? Edit distance

Every number on the page of 'Drill: did you mean? Edit distance' comes from this command, run on the course server (DGX-1, Intel Xeon E5-2698 v4, Python 3.12.16) on 2026-12-26. Part 6 read the database `orbit` (PostgreSQL 19) in a read-only transaction.

```bash
uv run python labs/114-drill-did-you-mean-edit-distance/time_edit_distance.py
```

The run quoted on the page:

```
Python 3.12.16

1. Plain recursion: two random words of n letters (median of 3 runs)
   n =  1:            4 calls                0.00 ms   (table:   4 cells)
   n =  2:           19 calls  x4.75         0.00 ms   (table:   9 cells)
   n =  3:           94 calls  x4.95         0.01 ms   (table:  16 cells)
   n =  4:          481 calls  x5.12         0.08 ms   (table:  25 cells)
   n =  5:        2,524 calls  x5.25         0.43 ms   (table:  36 cells)
   n =  6:       13,483 calls  x5.34         2.25 ms   (table:  49 cells)
   n =  7:       72,958 calls  x5.41        12.32 ms   (table:  64 cells)
   n =  8:      398,593 calls  x5.46        67.99 ms   (table:  81 cells)
   n =  9:    2,193,844 calls  x5.50       367.56 ms   (table: 100 cells)
   n = 10:   12,146,179 calls  x5.54      2057.25 ms   (table: 121 cells)
2. Recursion with memo against the table (median of 5 runs)
   n =  10: memo     121 cells     0.08 ms   table     121 cells     0.03 ms   distance 10
   n = 100: memo  10,201 cells     9.94 ms   table  10,201 cells     2.39 ms   distance 91
   n = 200: memo  40,401 cells    42.44 ms   table  40,401 cells     9.48 ms   distance 183
   n = 400: memo 160,801 cells   191.47 ms   table 160,801 cells    44.69 ms   distance 361
   n = 800: table 204.6 ms (four times the cells of n = 400)
   memo with Python's limit of 1000 nested calls: works for 450 letters, RecursionError at 500
   the table on 2,000 letters: distance 1763, no recursion
3. Did you mean? Over 54 names: one search took 5.26 ms (median of 21 runs)
   typed                      ours (edit distance)                     difflib.get_close_matches (n=3, cutoff=0.6)
   oders                      orders                                   orders, order_items, order_id
   order_item                 order_items, order_id, order_item_id     order_items, order_item_id, order_id
   selers                     sellers, orders                          sellers, seller_state, seller_id
   custmer_state              customer_state                           customer_state, customers, seller_state
   order_purchse_timestamp    order_purchase_timestamp                 order_purchase_timestamp, order_reviews
   prodcut_category_name      product_category_name                    product_category_name, product_category_name_english, product_name_lenght
   product_name_length        product_name_lenght                      product_name_lenght, product_length_cm, product_category_name_english
   payment_vaule              payment_value                            payment_value, payment_type, payment_installments
   reveneu                    nothing close                            nothing close
4. Longest increasing subsequence of n random numbers (median of 3 runs)
   n = 1,000: length  57   O(n²) table     23.1 ms   bisect   0.13 ms
   n = 2,000: length  82   O(n²) table    111.4 ms   bisect   0.26 ms
   n = 4,000: length 116   O(n²) table    393.2 ms   bisect   0.55 ms
   n = 1,000,000: length 1,998, bisect 223 ms; 2 x sqrt(n) = 2,000
5. Greedy against the table, for every sum from 1 to the limit
   coins [1, 3, 4]              sums up to    100: greedy wrong on  24 of 100  first at 6: greedy 3 coins, table 2
   coins [1, 10, 25]            sums up to    100: greedy wrong on  30 of 100  first at 30: greedy 6 coins, table 3
   coins [5, 10, 25, 50, 100]   sums up to 10,000: greedy wrong on   0 of 2,000  
   the table for every sum up to 10,000 with 5 coins: 4.4 ms (median of 5 runs)
6. The database `orbit` (read-only transaction)
   52 columns in 9 tables; same names as SHOP_TABLES: True
   SELECT * FROM oders                              (no hint)
   SELECT * FROM order_item                         (no hint)
   SELECT * FROM selers                             (no hint)
   SELECT custmer_state FROM customers              Perhaps you meant to reference the column "customers.customer_state".
   SELECT order_purchse_timestamp FROM orders       Perhaps you meant to reference the column "orders.order_purchase_timestamp".
   SELECT prodcut_category_name FROM products       Perhaps you meant to reference the column "products.product_category_name".
   SELECT product_name_length FROM products         Perhaps you meant to reference the column "products.product_name_lenght".
   SELECT payment_vaule FROM order_payments         Perhaps you meant to reference the column "order_payments.payment_value".
   SELECT reveneu FROM order_items                  (no hint)
```

Two more runs right after it, to see how much the times move while other programs share the server:

| | run 2 | run 3 |
|---|---|---|
| plain recursion, n = 10 (12,146,179 calls) | 2,051 ms | 2,039 ms |
| memo, n = 400 | 193.9 ms | 191.2 ms |
| table, n = 400 | 45.9 ms | 46.5 ms |
| table, n = 800 | 204.0 ms | 203.9 ms |
| one did-you-mean search over 54 names | 5.23 ms | 5.71 ms |
| LIS of 4,000 numbers: O(n²) table | 397.4 ms | 389.5 ms |
| LIS of 4,000 numbers: bisect | 0.81 ms | 0.55 ms |
| LIS of 1,000,000 numbers: bisect | 222 ms | 230 ms |
| coins: every sum up to 10,000 | 4.4 ms | 4.5 ms |

The counts (calls, cells, distances, suggestions, lengths, the sums where greedy is wrong, the memo's limit of 450 letters) were the same in every run.

The test of the drill that compares the edit distance with the library rapidfuzz is skipped in the project, because rapidfuzz is not one of its libraries. It was run once on a copy of the drill with the gaps filled in, without installing anything into the project: `uv run --with rapidfuzz pytest gym/114-drill-did-you-mean-edit-distance -k rapidfuzz` (`--with` lends a library to this one command; rapidfuzz 4.0.1): 1,000 random pairs, all equal.
