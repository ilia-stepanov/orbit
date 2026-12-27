"""The examples of the late-delivery model: delivered orders, each with the answer `late`.

How to use it, from the project folder (~/orbit), with the database container running and
the shop loaded ('Meet the data: load the shop into Postgres'):

    uv run python -m orbit.models.delivery.data      # load, and print the first rows

    # or from your own code (the later iterations of the phase do this):
    from orbit.models.delivery.data import load_orders
    orders = load_orders()            # a pandas DataFrame, one row per delivered order

What this file does:
    1. It asks the shop's database (PostgreSQL) for the orders whose outcome is known: the
       status is 'delivered' AND the delivery date is filled in. 96,470 of the 99,441 orders.
    2. It puts the rows into a pandas DataFrame and turns the five date columns into real
       dates (pandas type datetime64), with NaT ("not a time") where a date is missing.
    3. It adds the column `late`: 1 if the order arrived on a later DAY than the day the shop
       promised, 0 if it arrived on that day or earlier.

Why only delivered orders: a model learns from examples whose answer we know. An order that
is still on its way (shipped) or was canceled has no delivery date, so nobody knows whether it
was late. Counting it as "on time" would invent an answer. Eight orders say 'delivered' but
have no delivery date, and six canceled orders do have one: both groups are left out, because
their answer is unknown or does not mean what it says.

Why compare days, not minutes: the promised date in the shop has no time of day (it is always
00:00:00, midnight). An order delivered at 15:00 on the promised day kept the promise, but
"15:00 is after 00:00" would call it late. 1,292 orders arrived on the promised day.

Words used below:
    example         one case the model learns from or is tested on: here, one order
    label           the right answer of an example, the thing we want to predict: here `late`
    pandas          the Python library for tables of data in memory
    DataFrame       pandas' table: named columns, one row per example, like a sheet of a
                    spreadsheet inside Python
    Series          one column of a DataFrame
    datetime64      pandas' type for a date and a time of day
    NaT             "not a time": pandas' mark for a missing date (NULL in the database)
    query           a question to the database, written in SQL
"""

from typing import TYPE_CHECKING, Any

import pandas as pd

from orbit.data.shop_db import connect

if TYPE_CHECKING:  # True only for a type checker such as mypy, never when the code runs
    from psycopg import Connection

# The question to the database. It returns every column of `orders`, but only for the orders
# whose outcome is known. ORDER BY makes the row order the same on every run: oldest purchase
# first (the order_id breaks ties), which later iterations need to split the orders by time.
LABELED_ORDERS_SQL = """
SELECT order_id,
       customer_id,
       order_status,
       order_purchase_timestamp,          -- when the customer bought
       order_approved_at,                 -- when the payment was approved
       order_delivered_carrier_date,      -- when the seller gave the parcel to the carrier
       order_delivered_customer_date,     -- when the customer received it
       order_estimated_delivery_date      -- the day the shop promised, shown at purchase
FROM orders
WHERE order_status = 'delivered'                   -- the order arrived ...
  AND order_delivered_customer_date IS NOT NULL    -- ... and we know when
ORDER BY order_purchase_timestamp, order_id
"""

# The columns that hold dates. Each becomes a pandas datetime64 column.
DATE_COLUMNS = (
    "order_purchase_timestamp",
    "order_approved_at",
    "order_delivered_carrier_date",
    "order_delivered_customer_date",
    "order_estimated_delivery_date",
)

# The name of the label column: 1 = arrived late, 0 = arrived on time.
LABEL = "late"


def rows_to_frame(columns: list[str], rows: list[tuple[Any, ...]]) -> pd.DataFrame:
    """Turn the rows that the database sent into a pandas DataFrame with real date columns.

    In:  the column names, and the rows as tuples (one tuple per order, in column order).
    Out: a DataFrame with those columns; every column of DATE_COLUMNS that is present has
         the type datetime64, with NaT where the database had NULL.

    Why the dates are converted by hand: pandas guesses the type of each column from its
    values. If a column is empty in every row (possible in a small test, or in a short time
    window), pandas cannot guess and keeps plain Python objects; date arithmetic would then
    fail. pd.to_datetime makes the type certain.
    """
    frame = pd.DataFrame(rows, columns=columns)
    for column in DATE_COLUMNS:
        if column in frame.columns:
            frame[column] = pd.to_datetime(frame[column])
    return frame


def add_late_label(frame: pd.DataFrame) -> pd.DataFrame:
    """Add the label column `late` to a DataFrame of delivered orders, and return it.

    In:  a DataFrame with the datetime64 columns order_delivered_customer_date and
         order_estimated_delivery_date, both filled in for every row.
    Out: the same DataFrame (a copy) with one more column, `late`, of whole numbers:
         1 if the delivery DAY is after the promised DAY, 0 otherwise.

    .dt.normalize() sets the time of day to 00:00:00 and keeps the day, so
    2018-03-09 15:00 becomes 2018-03-09 00:00 and counts as "on the promised day".
    """
    delivered_day = frame["order_delivered_customer_date"].dt.normalize()
    promised_day = frame["order_estimated_delivery_date"].dt.normalize()
    labeled = frame.copy()  # a copy, so the caller's DataFrame is not changed behind its back
    # The comparison gives True or False per row; astype(int) turns them into 1 or 0.
    labeled[LABEL] = (delivered_day > promised_day).astype(int)
    return labeled


def load_orders(conn: "Connection[Any] | None" = None) -> pd.DataFrame:
    """Load the delivered orders of the shop with their label: the examples of this model.

    In:  optionally an open database connection (the tests pass a fake one); without it,
         the function opens one with connect() from shop_db.py and closes it afterwards.
    Out: a pandas DataFrame with one row per delivered order (96,470 rows on the full shop),
         sorted by purchase time, oldest first, with these columns:
             order_id, customer_id, order_status            text
             order_purchase_timestamp, order_approved_at,
             order_delivered_carrier_date,
             order_delivered_customer_date,
             order_estimated_delivery_date                  datetime64 (NaT if missing)
             late                                           1 = arrived after the promised
                                                            day, 0 = on time
    """
    if conn is None:
        with connect() as own_conn:  # `with`: the connection is closed at the end
            return load_orders(own_conn)
    cursor = conn.execute(LABELED_ORDERS_SQL)
    # cursor.description describes the columns of the answer; .name is each column's name.
    # It is None for a statement that returns no rows (an UPDATE, say): say so clearly
    # instead of failing later with "'NoneType' object is not iterable".
    if cursor.description is None:
        raise ValueError("the query returned no columns")
    columns = [column.name for column in cursor.description]
    frame = rows_to_frame(columns, cursor.fetchall())
    return add_late_label(frame)


if __name__ == "__main__":
    orders = load_orders()
    print(f"{len(orders):,} delivered orders, {orders[LABEL].sum():,} of them late")
    # Three columns are enough to see the idea: the two dates, and the label made from them.
    print(orders[["order_delivered_customer_date", "order_estimated_delivery_date", LABEL]].head())
