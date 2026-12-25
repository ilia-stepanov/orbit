"""Look at the delivered orders as the food of a model, then set the newest ones aside as the exam.

Run (from the project folder, ~/orbit, with the database container running and the shop
loaded, as after 'Meet the data: load the shop into Postgres'):

    uv run python labs/021-look-before-you-model/look.py

It takes about 4 seconds, only reads the database, and prints seven parts.

What the script does:
    1. Loads the delivered orders with load_orders() (one row per order, with the label
       `late`) and prints their shape: rows, columns, the type of each column, one example.
    2. Counts the missing values of every column.
    3. Counts the classes: how many orders were late and how many on time.
    4. Shows how the late share changes from month to month, and the worst weeks.
    5. Splits the orders by time with split_by_time() (src/orbit/models/delivery/split.py):
       bought before 1 June 2018 = training set, from 1 June 2018 on = test set. Prints the
       size and the late share of both parts, and the baseline "always on time" on each,
       and checks that the newest months are not missing their late orders.
    6. Splits the same orders at random, the common default, and shows how that lets the
       future leak into training: how many training orders are newer than a test order, and
       a rule "late if the order's week was a bad week" that looks useful after a random
       split and catches nothing after a split by time.
    7. Looks at four inputs that later pages use (the distance from the seller to the
       customer, the weight, the price and the delivery fee): they need joins with four more
       tables. It counts their missing values, and shows the late share for each quarter of
       their values, on the TRAINING set only, so that the exam stays unseen.

Words used below:
    dataset         a collection of examples: here the 96,470 delivered orders
    row, column     a row is one example (one order); a column is one kind of value (a date)
    feature         a column the model may use as an input to make its prediction, such as
                    the distance between seller and customer
    target          the column the model must predict: here `late` (also called the label)
    class balance   how the examples are shared out between the answers: 6.77% late
    missing value   a cell with no value: NULL in the database, NaN or NaT in pandas
    NaN, NaT        pandas' marks for a missing number (NaN, "not a number") and a missing
                    date (NaT, "not a time")
    training set    the examples a model learns from
    test set        the examples kept aside as the exam, never seen while training
    split by time   older examples for training, newer ones for the test
    pandas          the Python library for tables of data in memory
    DataFrame       pandas' table: named columns, one row per example
    Series          one column of a DataFrame
    quartile        cut sorted values into four groups of equal size; each group is a quarter
    seed            the starting number of a random number generator: the same seed gives
                    the same "random" choices on every run
"""

import argparse
import time

import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split

from orbit.data.shop_db import connect
from orbit.models.delivery.data import LABEL, load_orders
from orbit.models.delivery.split import CUT_DATE, TIME_COLUMN, describe, split_by_time

# One row per item of a delivered order, with what the item tells about the parcel and the
# map positions of its customer and its seller. A zip code area has many rows in geolocation
# (1,000,163 rows for about 19,000 areas), so the positions are averaged per area FIRST, in
# zip_position: joining geolocation directly would multiply the rows (fan-out).
# LEFT JOIN keeps an item whose zip code is missing from geolocation, with NULL positions.
ITEM_ROWS_SQL = """
WITH zip_position AS (
    SELECT geolocation_zip_code_prefix AS zip,
           avg(geolocation_lat) AS lat,
           avg(geolocation_lng) AS lng
    FROM geolocation
    GROUP BY geolocation_zip_code_prefix
)
SELECT i.order_id,
       i.seller_id,
       i.price::float8         AS price,      -- ::float8 turns numeric into a plain float
       i.freight_value::float8 AS freight,    -- the delivery fee of this item
       p.product_weight_g::float8 AS weight_g,
       cz.lat AS customer_lat, cz.lng AS customer_lng,
       sz.lat AS seller_lat,   sz.lng AS seller_lng
FROM orders o
JOIN customers c   USING (customer_id)
JOIN order_items i USING (order_id)
JOIN products p    USING (product_id)
JOIN sellers s     USING (seller_id)
LEFT JOIN zip_position cz ON cz.zip = c.customer_zip_code_prefix
LEFT JOIN zip_position sz ON sz.zip = s.seller_zip_code_prefix
WHERE o.order_status = 'delivered'
  AND o.order_delivered_customer_date IS NOT NULL
"""

# Orders of 2018 that never got a delivery date, per month of purchase. If the newest orders
# looked "on time" only because their late parcels had not arrived when the data was taken,
# the last months would have many more orders still on the way (shipped) than the others.
STILL_ON_THE_WAY_SQL = """
SELECT to_char(order_purchase_timestamp, 'YYYY-MM') AS month,
       count(*) FILTER (WHERE order_status = 'shipped') AS shipped
FROM orders
WHERE order_purchase_timestamp >= '2018-01-01' AND order_purchase_timestamp < '2018-09-01'
GROUP BY 1
ORDER BY 1
"""

# Why some positions and weights are missing: customers and sellers whose zip code area has no
# row in geolocation, and products without a weight.
WHY_MISSING_SQL = """
SELECT
  (SELECT count(*) FROM customers c WHERE NOT EXISTS (SELECT 1 FROM geolocation g
     WHERE g.geolocation_zip_code_prefix = c.customer_zip_code_prefix)) AS customers_no_position,
  (SELECT count(*) FROM sellers s WHERE NOT EXISTS (SELECT 1 FROM geolocation g
     WHERE g.geolocation_zip_code_prefix = s.seller_zip_code_prefix)) AS sellers_no_position,
  (SELECT count(*) FROM products WHERE product_weight_g IS NULL) AS products_no_weight
"""

# The radius of the Earth in kilometres, for the distance between two map positions.
EARTH_RADIUS_KM = 6371.0


def missing_table(frame: pd.DataFrame) -> pd.DataFrame:
    """Count the missing values of every column.

    In:  any DataFrame.
    Out: a DataFrame with one row per column: `missing` (how many cells have no value) and
         `share` (missing / all rows). isna() gives True for NaN, NaT and None.
    """
    missing = frame.isna().sum()  # True counts as 1, so the sum is the number of holes
    return pd.DataFrame({"missing": missing, "share": missing / len(frame)})


def late_by_month(orders: pd.DataFrame) -> pd.DataFrame:
    """The number of orders and the late share for each month of purchase.

    In:  orders with the purchase time and the label `late`.
    Out: one row per month (such as 2018-03): `orders`, `late` (how many) and `late_share`.
    """
    # .dt.to_period("M") turns a date and time into its month: 2018-03-09 15:00 -> 2018-03.
    month = orders[TIME_COLUMN].dt.to_period("M")
    grouped = orders.groupby(month)[LABEL]  # one group of `late` values per month
    return pd.DataFrame(
        {"orders": grouped.size(), "late": grouped.sum(), "late_share": grouped.mean()}
    )


def share_newer_in_training(train: pd.DataFrame, test: pd.DataFrame) -> float:
    """On average over the test orders: the share of training orders bought AFTER the test order.

    In:  the two parts of a split, each with the purchase time.
    Out: a number from 0 to 1. 0 means the training set holds only the past of every test
         order, as in real use. About 0.5 means half of what the model learns from comes from
         a test order's future.

    How: sort the training times; np.searchsorted finds, for each test time, how many
    training times are at or before it; the rest are newer.
    """
    train_times = np.sort(train[TIME_COLUMN].to_numpy())
    test_times = test[TIME_COLUMN].to_numpy()
    at_or_before = np.searchsorted(train_times, test_times, side="right")
    newer = len(train_times) - at_or_before
    return float((newer / len(train_times)).mean())


def purchase_week(frame: pd.DataFrame) -> pd.Series:
    """The week (Monday to Sunday) in which each order was bought, such as 2018-03-05/2018-03-11."""
    return frame[TIME_COLUMN].dt.to_period("W")


def week_rule(train: pd.DataFrame, test: pd.DataFrame, threshold: float = 0.2) -> pd.Series:
    """A rule that cheats with time: "late if, in training, the order's week was a bad week".

    In:  the training and test orders, and the threshold: a late share from 0 to 1.
    Out: a prediction for every test order (1 = late, 0 = on time), with the test's index.

    For every week of purchase, it computes the late share among the TRAINING orders of that
    week. A test order is called late when its week's share is at least `threshold`. A week
    with no training order at all (a week of the future) gives "on time".
    """
    share_per_week = train.groupby(purchase_week(train))[LABEL].mean()
    # .map looks up each test order's week in the table; a week not in it gives NaN.
    test_share = purchase_week(test).map(share_per_week)
    return (test_share.fillna(0) >= threshold).astype(int).rename("prediction")


def score(labels: pd.Series, predictions: pd.Series) -> dict:
    """Accuracy, late orders caught, and how many orders were called late.

    In:  the true labels and the predictions (1 or 0), with the same index.
    Out: a dict with accuracy (0 to 1), caught, late (all late orders) and flagged.
    """
    right = labels == predictions
    return {
        "accuracy": float(right.mean()),
        "caught": int(((predictions == 1) & (labels == 1)).sum()),
        "late": int(labels.sum()),
        "flagged": int(predictions.sum()),
    }


def distance_km(lat1, lng1, lat2, lng2):
    """The distance in kilometres between two map positions, along the Earth's surface.

    In:  latitudes and longitudes in degrees (numbers, or whole columns at once).
    Out: the distance in km; NaN where a position is missing.

    This is the haversine formula. It is here only to look at the data; 'The first model,
    end to end' gives the product its own helper, and 'Features from time and place' explains
    the formula.
    """
    lat1, lng1, lat2, lng2 = (np.radians(x) for x in (lat1, lng1, lat2, lng2))
    a = (
        np.sin((lat2 - lat1) / 2) ** 2
        + np.cos(lat1) * np.cos(lat2) * np.sin((lng2 - lng1) / 2) ** 2
    )
    return 2 * EARTH_RADIUS_KM * np.arcsin(np.sqrt(a))


def orders_from_items(items: pd.DataFrame) -> pd.DataFrame:
    """Turn the rows of items into one row per order: back to the grain "one order".

    In:  one row per item, with order_id, seller_id, price, freight, weight_g and the four
         map positions (customer_lat, customer_lng, seller_lat, seller_lng).
    Out: one row per order_id (the index), with these columns:
             items        how many items the order has
             sellers      how many different sellers send them
             price        the sum of the item prices, in reais
             freight      the sum of the delivery fees, in reais
             weight_kg    the total weight in kg; NaN if ANY item has no weight, because a
                          sum that skips a missing item would make the parcel look lighter
             distance_km  the distance to the FARTHEST seller of the order; NaN if no
                          seller position or no customer position is known
    """
    items = items.assign(
        distance_km=distance_km(
            items["customer_lat"], items["customer_lng"], items["seller_lat"], items["seller_lng"]
        )
    )
    by_order = items.groupby("order_id")
    frame = pd.DataFrame(
        {
            "items": by_order.size(),
            "sellers": by_order["seller_id"].nunique(),
            "price": by_order["price"].sum(),
            "freight": by_order["freight"].sum(),
            "weight_kg": by_order["weight_g"].sum() / 1000,
            "distance_km": by_order["distance_km"].max(),  # max skips NaN, like SQL's max
        }
    )
    any_weight_missing = items["weight_g"].isna().groupby(items["order_id"]).any()
    frame.loc[any_weight_missing[any_weight_missing].index, "weight_kg"] = np.nan
    return frame


def late_by_quarter(frame: pd.DataFrame, column: str) -> pd.DataFrame:
    """Cut the orders into four equal groups by one column, and give each group's late share.

    In:  orders with the column and the label `late`; rows where the column is missing are
         left out of the four groups.
    Out: one row per quarter: its range of values, `orders` and `late_share`.

    pd.qcut(values, 4) sorts the values and cuts them into 4 groups of (almost) the same
    size: the lowest quarter, the second, the third, the highest. Its labels show each
    group's range, for example (0.0, 209.4] = above 0 and up to 209.4.
    """
    known = frame[frame[column].notna()]
    quarter = pd.qcut(known[column], 4)
    grouped = known.groupby(quarter, observed=True)[LABEL]
    return pd.DataFrame({"orders": grouped.size(), "late_share": grouped.mean()})


def load_item_rows(conn) -> pd.DataFrame:
    """Run ITEM_ROWS_SQL and return one row per item of a delivered order, as a DataFrame."""
    cursor = conn.execute(ITEM_ROWS_SQL)
    columns = [column.name for column in cursor.description]
    return pd.DataFrame(cursor.fetchall(), columns=columns)


def heading(text: str) -> None:
    """Print the title of a part."""
    print(f"\n=== {text} ===")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--seed", type=int, default=21, help="seed of the random split")
    parser.add_argument("--threshold", type=float, default=0.2, help="late share of a bad week")
    args = parser.parse_args()
    started = time.perf_counter()
    pd.set_option("display.width", 120)

    heading("Part 1: rows and columns")
    orders = load_orders()
    print(f"shape: {orders.shape[0]:,} rows, {orders.shape[1]} columns")
    print(orders.dtypes.to_string())
    print("one row (the first order, oldest purchase):")
    print(orders.iloc[0].to_string())
    print("order_id unique (one row per order):", orders["order_id"].is_unique)

    heading("Part 2: missing values")
    table = missing_table(orders)
    print(table.to_string(formatters={"share": "{:.3%}".format}))

    heading("Part 3: class balance")
    counts = orders[LABEL].value_counts()  # how often each value appears: 0 and 1
    print(f"on time (0): {counts[0]:,}  late (1): {counts[1]:,}")
    print(f"late share (mean of the 0/1 column): {orders[LABEL].mean():.4f}")
    print(f"on-time orders per late order: {counts[0] / counts[1]:.1f}")

    heading("Part 4: the late share, month by month")
    months = late_by_month(orders)
    print(months.to_string(formatters={"late_share": "{:.2%}".format}))
    # The same by week of purchase; weeks with fewer than 100 orders are left out, because a
    # share of very few orders means little (the first week of the data has 1 order, late).
    weekly = orders.groupby(purchase_week(orders))[LABEL].agg(["size", "mean"])
    worst = weekly[weekly["size"] >= 100].sort_values("mean", ascending=False).head(8)
    print("the 8 weeks with the highest late share (weeks with at least 100 orders):")
    for week, row in worst.iterrows():
        print(f"  {week}: {int(row['size']):,} orders, {row['mean']:.1%} late")

    heading("Part 5: the split by time")
    train, test = split_by_time(orders)
    print(f"cut date: {CUT_DATE}")
    print("training set:", describe(train))
    print("test set:    ", describe(test))
    print(f"test share of all orders: {len(test) / len(orders):.1%}")
    for name, part in (("training set", train), ("test set", test)):
        print(f"baseline 'always on time' on the {name}: accuracy {1 - part[LABEL].mean():.2%}")
    unknown = train[train["order_delivered_customer_date"] >= CUT_DATE]
    print(
        f"training orders delivered on or after the cut (label unknown on the cut day): "
        f"{len(unknown):,}, of them late: {unknown[LABEL].mean():.1%}"
    )
    with connect() as conn:
        shipped = conn.execute(STILL_ON_THE_WAY_SQL).fetchall()
    print("orders still 'shipped' (no delivery yet), by month of purchase in 2018:")
    print("  " + "  ".join(f"{month}: {count}" for month, count in shipped))

    heading("Part 6: a random split lets the future leak in")
    # train_test_split shuffles the rows (shuffle=True is its default) and cuts off
    # test_size rows; random_state is the seed. The test gets as many rows as the split by
    # time gives it, so that only the way of choosing differs.
    random_train, random_test = train_test_split(
        orders, test_size=len(test), random_state=args.seed
    )
    splits = {"random": (random_train, random_test), "by time": (train, test)}
    for name, (part_train, part_test) in splits.items():
        newer = share_newer_in_training(part_train, part_test)
        print(
            f"{name:8} test late share {part_test[LABEL].mean():.2%}; on average "
            f"{newer:.1%} of the training orders are newer than a test order"
        )
    print(f"rule: 'late if the training late share of the order's week >= {args.threshold}'")
    for name, (part_train, part_test) in splits.items():
        result = score(part_test[LABEL], week_rule(part_train, part_test, args.threshold))
        print(
            f"{name:8} accuracy {result['accuracy']:.2%}, caught {result['caught']:,} of "
            f"{result['late']:,} late orders, called {result['flagged']:,} orders late"
        )

    heading("Part 7: inputs from four more tables (late shares on the training set only)")
    with connect() as conn:
        items = load_item_rows(conn)
        why = conn.execute(WHY_MISSING_SQL).fetchone()
    print(
        f"customers without a map position: {why[0]:,}, sellers: {why[1]:,}, "
        f"products without a weight: {why[2]:,}"
    )
    print(f"item rows: {len(items):,} for {items['order_id'].nunique():,} orders")
    per_order = orders_from_items(items)
    joined = orders.join(per_order, on="order_id")  # adds the columns, matched by order_id
    print("orders with more than one item:", f"{(joined['items'] > 1).sum():,}")
    print("orders with more than one seller:", f"{(joined['sellers'] > 1).sum():,}")
    columns = ["distance_km", "weight_kg", "price", "freight"]
    print(missing_table(joined[columns]).to_string(formatters={"share": "{:.3%}".format}))
    print(joined[columns].describe().round(1).to_string())
    print("orders with a distance above 4,000 km:", int((joined["distance_km"] > 4000).sum()))
    joined_train = joined[joined[TIME_COLUMN] < CUT_DATE]
    no_distance = joined_train["distance_km"].isna()
    print(
        f"training orders without a distance: {no_distance.sum():,}, late "
        f"{joined_train.loc[no_distance, LABEL].mean():.1%}; with a distance: "
        f"{joined_train.loc[~no_distance, LABEL].mean():.1%}"
    )
    for column in columns:
        print(f"\nlate share by quarter of {column} (training set):")
        quarters = late_by_quarter(joined_train, column)
        print(quarters.to_string(formatters={"late_share": "{:.2%}".format}))

    print(f"\ntotal time: {time.perf_counter() - started:.1f} s")


if __name__ == "__main__":
    main()
