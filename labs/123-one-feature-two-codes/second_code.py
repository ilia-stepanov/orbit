"""A second code for the inputs of the late-delivery model: fast, hand-written, and slightly wrong.

The lab of 'One feature, two codes: training-serving skew'. This file is NOT product code: it
is the copy in which the lab breaks the one path on purpose. Other scripts of the lab import it;
running it alone times the two codes:

    uv run python labs/123-one-feature-two-codes/second_code.py

The story. 'A prediction service' measured that the training code, features_from_items(),
takes about 3.5 ms for one order, twice as long as the model, and wrote: "A hand-written path
for one order would be faster, and would be a second code for every input." Here is that
second code. It works on one order with plain Python (no pandas), the way a colleague in a
hurry would write it. Its default settings compute the same inputs as training. Each VARIANT
changes ONE small thing that real teams get wrong: the radius of the Earth, the unit, a
rounding, which seller counts, what an unknown area becomes, the order of latitude and
longitude, the time of day. Nothing crashes in any of them.

What the file holds:
    1. How: the frozen dataclass of the second code's choices, with the training choices as
       defaults.
    2. hand_written_features(): the second code itself, for a list of valid orders.
    3. VARIANTS: one How per kind of difference, with what it imitates.
    4. median_zip_map(): another way to place a zip code area on the map (the median of its
       points instead of their average), for the variant "median map point".
    5. When run alone: the time of one order with each code.

Words used below:
    input (feature)  a number the model reads: distance_km, weight_kg, promised_days
    training code    features_from_items() of src/orbit/models/delivery/features.py, the code
                     that computed the inputs the model learned from
    second code      any other code that computes the same inputs, here for serving
    zip map          {zip code area: (latitude, longitude)}, one position per area
    haversine        the formula for the distance between two map positions along the curve
                     of the Earth, used by training (features.distance_km)
    GeoJSON          a common file format for maps; it writes a position as [longitude,
                     latitude], the opposite order of most other tools
"""

import math
import statistics
import time
from collections.abc import Sequence
from dataclasses import dataclass, replace
from typing import TYPE_CHECKING, Any

import pandas as pd

from orbit.models.delivery.features import FEATURES, promised_days
from orbit.serving.delivery_service import Order, ZipMap

if TYPE_CHECKING:  # True only for a type checker, never when the code runs
    from psycopg import Connection


@dataclass(frozen=True)
class How:
    """Every choice the second code makes. The defaults are the choices of training."""

    radius_km: float = 6371.0  # the radius of the Earth (training: features.EARTH_RADIUS_KM)
    formula: str = "haversine"  # "haversine" (training) or "flat" (Pythagoras on degrees)
    per_unit: float = 1.0  # how many of the second code's units make one km (miles: 0.621371)
    round_to: float | None = None  # round the distance to this many km (None: no rounding)
    farthest: bool = True  # the farthest seller (training) or the first item's seller
    unknown_km: float | None = None  # an area without a position: None = unknown (training)
    lng_first: bool = False  # True: positions read as (longitude, latitude), as GeoJSON does
    drop_time_of_day: bool = True  # promised days from calendar days (training) or from hours


# The second code with the training choices: it must compute what training computes.
SAME_AS_TRAINING = How()

# One variant per kind of difference: (name, choices, what it imitates). Each changes one
# thing; 'median map point' changes the zip map instead (see median_zip_map below).
VARIANTS: list[tuple[str, How, str]] = [
    ("hand-written twin", SAME_AS_TRAINING, "the same rules, written again by hand"),
    (
        "radius 6378.137 km",
        replace(SAME_AS_TRAINING, radius_km=6378.137),
        "the Earth's radius at the equator (WGS 84), the default of some map libraries",
    ),
    (
        "whole km",
        replace(SAME_AS_TRAINING, round_to=1.0),
        "the distance rounded to whole km, for a cache keyed by km",
    ),
    (
        "rounded to 50 km",
        replace(SAME_AS_TRAINING, round_to=50.0),
        "the distance from a price table in steps of 50 km",
    ),
    (
        "flat map",
        replace(SAME_AS_TRAINING, formula="flat"),
        (
            "Pythagoras on the degrees, forgetting that a degree of longitude shrinks away from "
            "the equator"
        ),
    ),
    ("median map point", SAME_AS_TRAINING, "each area placed at the median of its points"),
    (
        "first seller",
        replace(SAME_AS_TRAINING, farthest=False),
        "the distance of the first item's seller, not the farthest one",
    ),
    (
        "unknown area = 0 km",
        replace(SAME_AS_TRAINING, unknown_km=0.0),
        "an area without a position filled with 0 km instead of left unknown",
    ),
    (
        "miles",
        replace(SAME_AS_TRAINING, per_unit=0.621371),
        "the distance in miles, by a library whose default unit is the mile",
    ),
    (
        "latitude and longitude swapped",
        replace(SAME_AS_TRAINING, lng_first=True),
        "positions read in the GeoJSON order, [longitude, latitude]",
    ),
    (
        "meters",
        replace(SAME_AS_TRAINING, per_unit=1000.0),
        "the distance in meters",
    ),
    (
        "promised days from hours",
        replace(SAME_AS_TRAINING, drop_time_of_day=False),
        (
            "promised days as whole days between the two moments, time of day kept "
            "(another input, for comparison)"
        ),
    ),
]


def one_distance(customer: tuple[float, float], seller: tuple[float, float], how: How) -> float:
    """The distance from one seller to the customer, the second code's way.

    In:  two positions (latitude, longitude) as the zip map gives them; NaN if unknown.
    Out: the distance in the second code's unit; NaN if a position is unknown.
    """
    (lat1, lng1), (lat2, lng2) = customer, seller
    if how.lng_first:  # the GeoJSON mistake: the first number is taken as the longitude
        lat1, lng1, lat2, lng2 = lng1, lat1, lng2, lat2
    if how.formula == "flat":
        # Pythagoras on degrees: one degree is radius x pi / 180 = 111.19 km, in both
        # directions. True for latitude; a degree of longitude is that times cos(latitude).
        km_per_degree = how.radius_km * math.pi / 180
        km = km_per_degree * math.hypot(lat2 - lat1, lng2 - lng1)
    else:
        # The haversine formula, as features.distance_km has it, with math instead of NumPy.
        p1, p2 = math.radians(lat1), math.radians(lat2)
        a = (
            math.sin((p2 - p1) / 2) ** 2
            + math.cos(p1) * math.cos(p2) * math.sin(math.radians(lng2 - lng1) / 2) ** 2
        )
        km = 2 * how.radius_km * math.asin(math.sqrt(a))
    return km * how.per_unit


def order_inputs(order: Order, zips: ZipMap, how: How) -> tuple[float, float, float]:
    """The three inputs of one order, the second code's way: (distance, weight_kg, days)."""
    unknown = (math.nan, math.nan)
    customer = zips.get(order.customer_zip, unknown)
    distances = [one_distance(customer, zips.get(i.seller_zip, unknown), how) for i in order.items]
    known = [d for d in distances if not math.isnan(d)]
    if how.farthest:
        distance = max(known) if known else math.nan  # training: max over known sellers
    else:
        distance = distances[0]  # the first item's seller, known or not
    if math.isnan(distance) and how.unknown_km is not None:
        distance = how.unknown_km
    if how.round_to is not None and not math.isnan(distance):
        distance = round(distance / how.round_to) * how.round_to
    # The weight: the sum in kg, unknown if any item's weight is unknown (as training).
    weights = [i.weight_g for i in order.items]
    weight = math.nan if None in weights else sum(w for w in weights if w is not None) / 1000
    if how.drop_time_of_day:
        days = float(promised_days(order.purchase_time, order.promised_date))  # training
    else:
        # The tempting one-liner: (promised - purchase).days counts whole 24-hour periods
        # between the two moments, so 10:15 on 2 June to midnight on 17 June is 14 days, 13 h
        # and 45 min, and .days gives 14, one less than the 15 calendar days of training.
        days = float((pd.Timestamp(order.promised_date) - pd.Timestamp(order.purchase_time)).days)
    return distance, weight, days


def hand_written_features(orders: Sequence[Order], zips: ZipMap, how: How) -> pd.DataFrame:
    """The second code for many orders: one row per order, in the order of `orders`.

    The same shape as order_features() of delivery_service.py (columns FEATURES, index 0, 1,
    2, ...), so either can be handed to the service or to the consistency check.
    """
    rows = [order_inputs(order, zips, how) for order in orders]
    return pd.DataFrame(rows, columns=FEATURES, index=range(len(orders)))


# Each area's position as the MEDIAN of its map points: the same table, another summary.
# percentile_cont(0.5) is PostgreSQL's median (the middle value, between the two middle ones
# for an even count). Training averages the points (ZIP_POSITION_SQL of features.py).
MEDIAN_ZIP_SQL = """
    SELECT geolocation_zip_code_prefix AS zip,
           percentile_cont(0.5) WITHIN GROUP (ORDER BY geolocation_lat) AS lat,
           percentile_cont(0.5) WITHIN GROUP (ORDER BY geolocation_lng) AS lng
    FROM geolocation
    GROUP BY geolocation_zip_code_prefix
"""


def median_zip_map(conn: "Connection[Any]") -> ZipMap:
    """The zip map with each area at the median of its points (reads, never writes)."""
    return {z: (float(lat), float(lng)) for z, lat, lng in conn.execute(MEDIAN_ZIP_SQL)}


def time_per_order(path: Any, order: Order, zips: ZipMap, repeats: int = 2_000) -> float:
    """The median time in milliseconds of `path([order], zips)` over `repeats` runs."""
    times = []
    for _ in range(repeats):
        start = time.perf_counter()
        path([order], zips)
        times.append(time.perf_counter() - start)
    return statistics.median(times) * 1000


if __name__ == "__main__":
    from orbit.models.delivery.features import load_zip_positions
    from orbit.serving.delivery_service import WARM_UP_ORDER, order_features, zip_map

    zips = zip_map(load_zip_positions())
    one = WARM_UP_ORDER  # 2.5 kg from São Paulo to Recife
    print("one order, São Paulo to Recife, median of 2,000 runs:")
    print(f"  training code (order_features)  {time_per_order(order_features, one, zips):.3f} ms")

    def second(orders: Sequence[Order], zips: ZipMap) -> pd.DataFrame:
        """The second code with the training choices, in the shape of a path."""
        return hand_written_features(orders, zips, SAME_AS_TRAINING)

    def bare(orders: Sequence[Order], zips: ZipMap) -> list[tuple[float, float, float]]:
        """The second code without building a DataFrame: the pure-Python part alone."""
        return [order_inputs(o, zips, SAME_AS_TRAINING) for o in orders]

    print(f"  second code, as a DataFrame     {time_per_order(second, one, zips):.3f} ms")
    print(f"  second code, plain tuples       {time_per_order(bare, one, zips):.3f} ms")
    print("  inputs, training code:", order_features([one], zips).iloc[0].round(6).tolist())
    print("  inputs, second code:  ", list(order_inputs(one, zips, SAME_AS_TRAINING)))
