"""The three inputs of the first late-delivery model, built from the shop's database.

How to use it, from the project folder (~/orbit), with the database container running and
the shop loaded ('Meet the data: load the shop into Postgres'):

    uv run python -m orbit.models.delivery.features   # build the inputs, print a few rows

    # or from your own code ('The first model, end to end' does this):
    from orbit.models.delivery.data import load_orders
    from orbit.models.delivery.features import add_features, load_features
    orders = add_features(load_orders(), load_features())

What this file does:
    1. It sends ONE query to the database. The query returns one row per item of a delivered
       order: the order, the weight of the item, how many days the shop promised, and the map
       positions of the customer and of the item's seller.
    2. It works out, for every item, the distance in kilometers from the seller to the
       customer, with the haversine formula (distance_km below).
    3. It brings the items back to one row per order, with three inputs:
           distance_km    the distance to the FARTHEST seller of the order
           weight_kg      the total weight of the parcel
           promised_days  how many days the shop promised, from the day of the purchase to
                          the promised day
    4. add_features() puts these three columns next to the orders of load_orders().

All three are known at the moment of the purchase, which is when the model makes its
prediction: the zip codes of the seller and of the customer, the products in the basket, and
the promised day that the shop shows to the customer. None of them is filled in later.

Words used below:
    feature        a column the model uses as an input, known at the moment of the prediction
    zip code area  the first five digits of a Brazilian postal code; `geolocation` gives map
                   positions for each area, many rows per area, so they are averaged first
    latitude       how far north or south a place is, in degrees (-90 to 90)
    longitude      how far east or west a place is, in degrees (-180 to 180)
    haversine      a formula for the distance between two map positions along the curve of
                   the Earth; 'Features from time and place' explains it and has you write it
    NaN            "not a number": pandas' mark for a missing number (NULL in the database)
    grain          what one row stands for: here first one item, then one order
"""

from typing import TYPE_CHECKING, Any

import numpy as np
import pandas as pd
from numpy.typing import ArrayLike

from orbit.data.shop_db import connect

if TYPE_CHECKING:  # True only for a type checker such as mypy, never when the code runs
    from psycopg import Connection

# The three inputs of the model, in the order the model reads them.
FEATURES = ["distance_km", "weight_kg", "promised_days"]

# The radius of the Earth in kilometers (the average one: the Earth is not a perfect ball).
EARTH_RADIUS_KM = 6371.0

# One map position per zip code area: the average of the area's points in geolocation.
# Written once and used twice: inside ITEM_ROWS_SQL for training, and by load_zip_positions()
# for the prediction service ('A prediction service'), so that both place an area at exactly
# the same spot.
ZIP_POSITION_SQL = """
    SELECT geolocation_zip_code_prefix AS zip,
           avg(geolocation_lat) AS lat,
           avg(geolocation_lng) AS lng
    FROM geolocation
    GROUP BY geolocation_zip_code_prefix
"""

# One row per item of a delivered order with a delivery date (the same orders as load_orders).
# - zip_position averages the map positions per zip code area FIRST: geolocation has about
#   1,000,000 rows for about 19,000 areas, and joining it directly would repeat every item
#   once per map point (fan-out, from 'Joins and their traps').
# - LEFT JOIN keeps an item whose zip code area has no position, with NULL positions: the
#   distance of such an order is then missing, not invented.
# - date - date in PostgreSQL gives a whole number of days; ::date drops the time of day.
#   promised_days() below is the same rule in Python, for orders that are not in the database.
ITEM_ROWS_SQL = f"""
WITH zip_position AS ({ZIP_POSITION_SQL})
SELECT o.order_id,
       o.order_estimated_delivery_date::date
         - o.order_purchase_timestamp::date   AS promised_days,
       p.product_weight_g::float8             AS weight_g,     -- ::float8: a plain decimal number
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
ORDER BY o.order_id
"""


def distance_km(lat1: ArrayLike, lng1: ArrayLike, lat2: ArrayLike, lng2: ArrayLike) -> Any:
    """The distance in kilometers between two map positions, along the Earth's surface.

    In:  the latitude and longitude of the first place and of the second place, in degrees:
         four numbers, or four whole columns at once (NumPy works on all rows together).
    Out: the distance in km (a number, or one number per row); NaN where a position is NaN.
         The hint says Any: the answer has the kind of the input (a number for numbers, a
         pandas column for columns), which a single type cannot say here.

    Example: São Paulo (-23.55, -46.63) to Rio de Janeiro (-22.91, -43.17) gives about 360 km.
    The haversine formula itself is explained in 'Features from time and place'; here it is a
    ready-made helper.
    """
    # NumPy's sine and cosine work in radians, not degrees: 180 degrees = pi radians.
    lat1, lng1, lat2, lng2 = (np.radians(x) for x in (lat1, lng1, lat2, lng2))
    a = (
        np.sin((lat2 - lat1) / 2) ** 2
        + np.cos(lat1) * np.cos(lat2) * np.sin((lng2 - lng1) / 2) ** 2
    )
    return 2 * EARTH_RADIUS_KM * np.arcsin(np.sqrt(a))


def features_from_items(items: pd.DataFrame) -> pd.DataFrame:
    """Turn rows of items into one row per order with the three inputs of the model.

    In:  one row per item, with the columns order_id, promised_days, weight_g, customer_lat,
         customer_lng, seller_lat and seller_lng (the rows of ITEM_ROWS_SQL).
    Out: one row per order_id (the index), with the columns of FEATURES:
             distance_km    the distance to the farthest seller; NaN if no seller position or
                            no customer position is known
             weight_kg      the total weight in kg; NaN if ANY item has no weight, because a
                            sum that skips a missing item would make the parcel look lighter
             promised_days  the promised number of days (the same on every item of an order)
    """
    # Step 2: one distance per item, from that item's seller to the customer.
    item_km = distance_km(
        items["customer_lat"], items["customer_lng"], items["seller_lat"], items["seller_lng"]
    )
    by_order = items.groupby("order_id")  # step 3: the items of each order together
    frame = pd.DataFrame(
        {
            # max skips NaN: an order with one known seller position keeps that distance.
            "distance_km": item_km.groupby(items["order_id"]).max(),
            "weight_kg": by_order["weight_g"].sum() / 1000,  # grams to kilograms
            "promised_days": by_order["promised_days"].first().astype(float),
        }
    )
    # A missing item weight makes the whole order's weight missing (see "Out" above).
    weight_missing = items["weight_g"].isna().groupby(items["order_id"]).any()
    frame.loc[weight_missing[weight_missing].index, "weight_kg"] = np.nan
    return frame[FEATURES]


def load_features(conn: "Connection[Any] | None" = None) -> pd.DataFrame:
    """Build the three inputs for every delivered order, with one query to the database.

    In:  optionally an open database connection (the tests pass a fake one); without it,
         the function opens one with connect() from shop_db.py and closes it afterwards.
    Out: a DataFrame with one row per delivered order (index: order_id) and the columns of
         FEATURES. On the full shop: 96,470 rows; 476 without a distance, 16 without a weight.
    """
    if conn is None:
        with connect() as own_conn:  # `with`: the connection is closed at the end
            return load_features(own_conn)
    cursor = conn.execute(ITEM_ROWS_SQL)  # step 1: the one query
    # cursor.description describes the columns of the answer; .name is each column's name.
    # It is None for a statement that returns no rows (an UPDATE, say): say so clearly
    # instead of failing later with "'NoneType' object is not iterable".
    if cursor.description is None:
        raise ValueError("the query returned no columns")
    columns = [column.name for column in cursor.description]
    items = pd.DataFrame(cursor.fetchall(), columns=columns)
    # Numbers that came back as NULL arrive as None; to_numeric makes them NaN, so that the
    # arithmetic of step 2 works on every row.
    number_columns = [c for c in columns if c != "order_id"]
    items[number_columns] = items[number_columns].apply(pd.to_numeric)
    return features_from_items(items)


def load_zip_positions(conn: "Connection[Any] | None" = None) -> pd.DataFrame:
    """The map position of every zip code area, as training computes it (ZIP_POSITION_SQL).

    In:  optionally an open database connection; without it, one is opened and closed.
    Out: a DataFrame with the index zip (five digits, as text, such as "01310") and the
         columns lat and lng. On the full shop: 19,015 areas.
    The prediction service loads it once when it starts, and looks up the areas of each new
    order in it, as ITEM_ROWS_SQL's LEFT JOIN does for the orders in the database.
    """
    if conn is None:
        with connect() as own_conn:
            return load_zip_positions(own_conn)
    rows = conn.execute(ZIP_POSITION_SQL).fetchall()
    positions = pd.DataFrame(rows, columns=["zip", "lat", "lng"]).set_index("zip")
    return positions.astype(float)  # NUMERIC or float8 from the database: plain floats


def promised_days(purchase_time: Any, promised_date: Any) -> int:
    """How many days the shop promised: the promised day minus the day of the purchase.

    The same rule as ITEM_ROWS_SQL's `estimated::date - purchase::date`: the time of day is
    dropped first, so an order bought at 23:59 on 1 June and promised for 15 June was
    promised 14 days, not 13.99. tests/test_delivery_service.py checks on every real order
    that this Python twin and the SQL agree.
    """
    return (pd.Timestamp(promised_date).normalize() - pd.Timestamp(purchase_time).normalize()).days


def add_features(orders: pd.DataFrame, features: pd.DataFrame) -> pd.DataFrame:
    """Put the three input columns next to the orders, matched by order_id.

    In:  the orders from load_orders() (with the column order_id), and the DataFrame from
         load_features() (index: order_id).
    Out: a copy of `orders` with the columns of FEATURES added, in the same row order and
         with the same index; an order with no row in `features` gets NaN in all three.
    """
    # join(on="order_id") looks up each order's order_id in the index of `features`.
    return orders.join(features[FEATURES], on="order_id")


if __name__ == "__main__":
    features = load_features()
    print(f"{len(features):,} orders, three inputs each")
    print("missing:", features.isna().sum().to_dict())
    print(features.describe().round(1))  # count, mean, spread, smallest, quartiles, largest
