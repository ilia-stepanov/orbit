"""Grain, facts and dimensions. Fill the six gaps marked "# YOUR CODE".

Check your lines (from the project folder, ~/orbit):

    uv run pytest gym/128-grain-facts-and-dimensions

Then run the whole file, to see your functions at work on the small made-up examples below:

    uv run python gym/128-grain-facts-and-dimensions/task.py

No database is needed: every example is a small list written in this file.

What the file does:
    1. KINDS: sort twelve columns of the shop into dimensions and three kinds of measure
       (gap 1).
    2. total_paid(): a table at the grain "one order item" carries what the whole order paid
       on every item row; add up the payments without counting an order twice (gap 2).
    3. roll_up_average(): the averages of some groups, and how many rows each group had, give
       the average of everything (gap 3).
    4. stock_at_end() and average_stock(): stock levels per product and day; the stock at the
       end of the period, and the average stock per day (gaps 4 and 5).
    5. date_row(): one row of a date dimension for one day (gap 6).
    6. main() runs everything.

Words used below:
    grain            what one row of a table stands for: one order, one order item, one payment
    dimension        a column that describes and that you filter or group by: the product's
                     category, the customer's state, the day
    measure          a number about an event that you add up or average: the price
    additive         a measure that may be added up across every dimension: the price of items
                     added up by state, by day or by product always gives a meaningful total
    semi-additive    a measure that may be added up across some dimensions, but not over time:
                     the units in stock of all products today add up; the stock of Monday plus
                     the stock of Tuesday does not mean anything
    non-additive     a measure that must never be added up: averages, ratios (one number
                     divided by another) and counts of different things (distinct counts)
    order-level      a number that belongs to the whole order, such as what it paid
    date dimension   a table with one row per calendar day and columns that describe the day
    ISO week         the week numbering of the standard ISO 8601: weeks run Monday to Sunday,
                     and week 1 is the week that holds the year's first Thursday
"""

from datetime import date

# --- 1. Sort the columns -------------------------------------------------------------------------

# The four kinds a column can be. Use these exact strings.
DIMENSION = "dimension"
ADDITIVE = "additive"
SEMI_ADDITIVE = "semi-additive"
NON_ADDITIVE = "non-additive"

# Twelve columns that an analytical table of the shop could have. The comment says what each
# one holds. Two of them, units_in_stock and orders_on_the_way, are levels read at the end of
# a day (the shop's data has no stock; units_in_stock is made up for this exercise).
COLUMNS = {
    "price": "what one item cost, in reais",
    "freight_value": "the delivery cost of one item, in reais",
    "product_category_name": "the category of the item's product, such as 'perfumaria'",
    "customer_state": "the state of Brazil the order goes to, such as 'SP'",
    "purchase_date": "the day the order was bought",
    "seller_id": "the seller of the item",
    "review_score": "the order's review, 1 to 5 stars",
    "units_in_stock": "how many units of a product were in the warehouse at the end of a day",
    "orders_on_the_way": "how many orders were bought but not yet delivered at midnight",
    "late_delivery_rate": "the share of orders delivered after the promised day",
    "distinct_customers": "how many different people bought something",
    "payment_value": "what one payment paid, in reais",
}

# YOUR CODE (gap 1): give every column above its kind: DIMENSION, ADDITIVE, SEMI_ADDITIVE or
#   NON_ADDITIVE. Ask two questions. Do you filter and group by it, or compute with it? If you
#   compute with it: does adding it up over products, over states AND over days give a total
#   that means something (additive), only over products and states but not over days
#   (semi-additive), or never (non-additive)? The test names the columns that are wrong.
KINDS = {
    "price": None,
    "freight_value": None,
    "product_category_name": None,
    "customer_state": None,
    "purchase_date": None,
    "seller_id": None,
    "review_score": None,
    "units_in_stock": None,
    "orders_on_the_way": None,
    "late_delivery_rate": None,
    "distinct_customers": None,
    "payment_value": None,
}


# --- 2. Two grains in one table ------------------------------------------------------------------

# A made-up "convenient export": one row per order item, with what the WHOLE order paid copied
# onto every item row. Order A has two items and paid 126.54 once (like the real order
# 0008288a... of the shop); order B has one item; order C has three.
MIXED_ROWS = [
    {"order_id": "A", "item": 1, "price": 49.90, "order_paid": 126.54},
    {"order_id": "A", "item": 2, "price": 49.90, "order_paid": 126.54},
    {"order_id": "B", "item": 1, "price": 18.00, "order_paid": 25.30},
    {"order_id": "C", "item": 1, "price": 10.00, "order_paid": 60.00},
    {"order_id": "C", "item": 2, "price": 15.00, "order_paid": 60.00},
    {"order_id": "C", "item": 3, "price": 20.00, "order_paid": 60.00},
]


def total_paid(rows):
    """Add up what the orders paid, counting every order once.

    In:  rows of a table at the grain "one order item", each a dict with "order_id" and
         "order_paid" (what the whole order paid, the same on every row of that order).
    Out: the total paid by all the orders, a float. For MIXED_ROWS: 126.54 + 25.30 + 60.00 =
         211.84, not the 458.38 that adding up every row gives.
    """
    # YOUR CODE (gap 2, 2 to 3 lines): go up to the grain of the number first: keep ONE value
    #   per order (a dict from order_id to order_paid does it, because a dict keeps one value
    #   per key), then add up those values.
    return 0.0


# --- 3. The average of averages --------------------------------------------------------------------


def roll_up_average(groups):
    """Compute the average of all rows from the averages of groups.

    In:  a list of (average, count) pairs, one per group: the average of the group's rows and
         how many rows it had. Example: [(25.0, 3), (100.0, 1)] means 3 items averaging 25.0
         and 1 item of 100.0.
    Out: the average of all the rows together, a float: (25.0*3 + 100.0*1) / (3 + 1) = 43.75.
         The plain average of the two averages, (25.0 + 100.0) / 2 = 62.5, is wrong: it gives
         one item as much weight as three. An empty list gives 0.0.
    """
    # YOUR CODE (gap 3, 3 to 4 lines): an average cannot be added up, but its two parts can.
    #   Turn every group back into its sum (average * count), add up the sums and the counts,
    #   and divide. Return 0.0 if there are no rows at all.
    return 0.0


# --- 4. A level over time: semi-additive ------------------------------------------------------------

# Made-up stock levels (the shop's data has none): units of each product in the warehouse at
# the end of each of three days. One row = one product on one day.
STOCK = [
    ("2018-03-01", "mug", 10),
    ("2018-03-01", "lamp", 4),
    ("2018-03-02", "mug", 7),
    ("2018-03-02", "lamp", 4),
    ("2018-03-03", "mug", 3),
    ("2018-03-03", "lamp", 6),
]


def stock_per_day(rows):
    """Add up the stock of all products for each day (allowed: stock adds up across products).

    In:  rows (day, product, units). Out: a dict {day: units of all products}, for STOCK
    {"2018-03-01": 14, "2018-03-02": 11, "2018-03-03": 9}. Written for you.
    """
    totals = {}
    for day, _product, units in rows:
        totals[day] = totals.get(day, 0) + units
    return totals


def stock_at_end(rows):
    """The stock of all products at the end of the period: the level on the LAST day.

    In:  rows (day, product, units); days are written "YYYY-MM-DD", so the largest string is
         the last day. Out: an int; for STOCK, 9 (3 mugs + 6 lamps on 3 March). Adding up the
         three days, 14 + 11 + 9 = 34, would be wrong: there were never 34 units anywhere.
         An empty list gives 0.
    """
    # YOUR CODE (gap 4, 2 to 3 lines): use stock_per_day(), find the last day (max of its
    #   keys), and return the stock of that day.
    return 0


def average_stock(rows):
    """The average stock of all products per day over the period.

    In:  rows (day, product, units). Out: a float; for STOCK, (14 + 11 + 9) / 3 = 11.33...
         Divide by the number of DAYS, not by the number of rows (6): a row is one product on
         one day. An empty list gives 0.0.
    """
    # YOUR CODE (gap 5, 2 to 3 lines): use stock_per_day() and average its values.
    return 0.0


# --- 5. One row of a date dimension -------------------------------------------------------------------

# Days that no date function can find: written by hand, as in the lab of this iteration.
HOLIDAYS = {date(2017, 11, 15): "Republic Day", date(2017, 12, 25): "Christmas"}
EVENTS = {date(2017, 11, 24): "Black Friday"}


def date_row(day):
    """Build the row of the date dimension for one day.

    In:  a datetime.date, for example date(2018, 12, 31).
    Out: a dict with these keys:
         "full_date"       the day itself
         "year"            the calendar year: 2018
         "iso_year"        the year the ISO week belongs to: 2019 (31 December 2018 is a
                           Monday in week 1 of 2019)
         "iso_week"        the ISO week number: 1
         "weekday_number"  1 for Monday ... 7 for Sunday: 1
         "is_weekend"      True for Saturday and Sunday: False
         "holiday"         the name from HOLIDAYS, or None: None
         "shop_event"      the name from EVENTS, or None: None
    """
    # YOUR CODE (gap 6, about 4 lines): day.isocalendar() returns (iso_year, iso_week,
    #   weekday) with weekday 1 for Monday ... 7 for Sunday; unpack it into three names.
    #   HOLIDAYS.get(day) gives the name or None. Then fill the dict below.
    return {
        "full_date": day,
        "year": None,
        "iso_year": None,
        "iso_week": None,
        "weekday_number": None,
        "is_weekend": None,
        "holiday": None,
        "shop_event": None,
    }


# --- 6. Run everything ----------------------------------------------------------------------------------


def main():
    """Print the results of the six gaps on the made-up examples."""
    print("1. Kinds of column:")
    for column, kind in KINDS.items():
        print(f"   {column:22} {kind}")
    every_row = sum(row["order_paid"] for row in MIXED_ROWS)
    print(f"2. Paid: {total_paid(MIXED_ROWS):.2f} (adding up every row would give {every_row:.2f})")
    groups = [(25.0, 3), (100.0, 1)]
    plain = sum(average for average, _count in groups) / len(groups)
    print(
        f"3. Average of all items: {roll_up_average(groups):.2f} (average of averages: {plain:.2f})"
    )
    print(f"4. Stock per day: {stock_per_day(STOCK)}")
    print(f"   at the end: {stock_at_end(STOCK)}, average per day: {average_stock(STOCK):.2f}")
    for day in (date(2017, 11, 24), date(2018, 12, 31)):
        print(f"5. {date_row(day)}")


if __name__ == "__main__":
    main()
