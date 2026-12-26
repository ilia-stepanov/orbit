"""The distance between every pair of 5,000 real places of the shop: loops against broadcasting.

Run (from the project folder, ~/orbit):

    uv run python labs/051-broadcasting-math-without-loops/measure_pairs.py           # about 1 minute
    uv run python labs/051-broadcasting-math-without-loops/measure_pairs.py --full    # about 20 s more

It reads the shop's database `orbit` (the tables geolocation and products) and changes
nothing: every query is a SELECT. No graphics card. It uses the finished code of
src/scratch/numbers/broadcasting.py, not your gym task, so it works before you fill your gaps.

What the script does:
    1. The places: the map position of every zip code area, averaged over its rows in
       geolocation, without the 42 rows that lie outside Brazil; then 5,000 areas picked at
       random with a fixed seed (51), so that every run uses the same ones.
    2. Degrees are not kilometres: how many km a degree of longitude is in the north and in
       the south of Brazil, how wrong a straight line on degrees is, and how wrong a flat map
       in km is, both against the haversine distance along the Earth's surface.
    3. Speed of the haversine distance for all pairs: two Python loops on 500 and 1,000
       places (and with --full on all 5,000, once), against broadcasting on all 5,000.
    4. Speed of the straight-line distance for all pairs (on the flat map in km): loops,
       one broadcast subtraction, the trick |a-b|^2 = |a|^2 + |b|^2 - 2 a.b, our version in
       blocks, scikit-learn and SciPy.
    5. Memory: what the 5,000 x 5,000 answer takes, and the peak each way needs on the way.
    6. What the table answers: the nearest other area of each area, and how many areas lie
       within 50 km, each in one line of NumPy.
    7. Axis and centering, on the sizes of the shop's products.
    8. Views, copies and the memory layout: the trap of a slice, strides, and reading a big
       table along its rows against along its columns.

Words used below:
    median        the middle value of several timings after sorting; one slow run does not
                  move it (the server is shared, so every time here is a median)
    ms, s         millisecond (a thousandth of a second), second
    MB            megabyte: 1,000,000 bytes. A float64 number takes 8 bytes.
    haversine     the distance between two places along the surface of a ball, from their
                  latitude and longitude ('Features from time and place' explains it)
    broadcasting  NumPy's rule for combining arrays of different shapes without loops
    tracemalloc   Python's tool that counts the memory of its objects; NumPy reports its
                  arrays to it too. It slows code down, so we never time and trace at once.
"""

import argparse
import math
import time

import numpy as np
from scipy.spatial.distance import cdist
from sklearn.metrics import pairwise_distances as sk_pairwise_distances

from orbit.data.shop_db import connect
from orbit.models.delivery.features import distance_km
from scratch.complexity.measure import exponent_from_two, fit_power_law, peak_memory, time_call
from scratch.numbers.broadcasting import (
    EARTH_RADIUS_KM,
    center_columns,
    haversine_loop,
    haversine_matrix,
    pairwise_distances,
    pairwise_sq_dists_broadcast,
    pairwise_sq_dists_dot,
    pairwise_sq_dists_loop,
)

N_PLACES = 5_000
SEED = 51
# Brazil lies between about 33.8 degrees south and 5.3 degrees north, and between about 74
# and 34.8 degrees west. A few rows of geolocation are in Europe or Mexico: typing mistakes.
BRAZIL_BOX = "geolocation_lat BETWEEN -34 AND 6 AND geolocation_lng BETWEEN -74 AND -34"

PLACES_SQL = f"""
    SELECT geolocation_zip_code_prefix,
           avg(geolocation_lat) AS lat,   -- the middle of the area: the mean of its points
           avg(geolocation_lng) AS lng
    FROM geolocation
    WHERE {BRAZIL_BOX}
    GROUP BY geolocation_zip_code_prefix
    ORDER BY geolocation_zip_code_prefix   -- a fixed order, so the seed picks the same areas
"""

PRODUCTS_SQL = """
    SELECT product_weight_g, product_length_cm, product_height_cm, product_width_cm
    FROM products
    WHERE product_weight_g IS NOT NULL AND product_length_cm IS NOT NULL
      AND product_height_cm IS NOT NULL AND product_width_cm IS NOT NULL
    ORDER BY product_id
"""


def ms(seconds: float) -> str:
    """A time in seconds written in milliseconds, such as '41.2 ms'."""
    return f"{seconds * 1000:,.1f} ms"


def mb(n_bytes: float) -> str:
    """A size in bytes written in megabytes (1,000,000 bytes), such as '200.0 MB'."""
    return f"{n_bytes / 1e6:,.1f} MB"


def load_places(cur) -> tuple[np.ndarray, np.ndarray, dict]:
    """Part 1: 5,000 zip code areas of the shop, as two arrays of latitudes and longitudes."""
    cur.execute(f"SELECT count(*), count(*) FILTER (WHERE NOT ({BRAZIL_BOX})) FROM geolocation")
    rows, outside = cur.fetchone()
    cur.execute(PLACES_SQL)
    areas = np.array([(lat, lng) for _, lat, lng in cur.fetchall()], dtype=np.float64)
    rng = np.random.default_rng(SEED)  # the same seed gives the same 5,000 every run
    picked = np.sort(rng.choice(len(areas), size=N_PLACES, replace=False))
    places = areas[picked]  # fancy indexing: a copy, shape (5000, 2)
    facts = {"rows": rows, "outside": outside, "areas": len(areas)}
    return places[:, 0].copy(), places[:, 1].copy(), facts


def flat_km(lat: np.ndarray, lng: np.ndarray) -> np.ndarray:
    """Map positions drawn on a flat map in km (the equirectangular approximation).

    y = R * latitude, x = R * longitude * cos(middle latitude), angles in radians. One degree
    of latitude is about 111.2 km everywhere; a degree of longitude shrinks with cos(latitude),
    and this map uses one cos for all places, the one of the middle latitude. Out: (n, 2).
    """
    middle = np.radians(lat.mean())
    y = EARTH_RADIUS_KM * np.radians(lat)
    x = EARTH_RADIUS_KM * np.radians(lng) * np.cos(middle)
    return np.column_stack([x, y])


def nearest_other(dist: np.ndarray) -> np.ndarray:
    """For each row, the column of the smallest distance to another place (not itself)."""
    d = dist.copy()  # a copy: we must not write infinity into the caller's table
    np.fill_diagonal(d, np.inf)  # a place is not its own neighbour
    return d.argmin(axis=1)  # along each row: one answer per place


def part_units(lat, lng, true_km) -> None:
    """Part 2: what goes wrong with degrees and with a flat map."""
    print("\n2. Degrees are not kilometres")
    for name, phi in [("north", lat.max()), ("south", lat.min())]:
        per_degree = 2 * math.pi * EARTH_RADIUS_KM / 360 * math.cos(math.radians(phi))
        print(f"   one degree of longitude at {phi:6.2f} ({name}): {per_degree:6.1f} km")
    print(
        f"   one degree of latitude anywhere:       {2 * math.pi * EARTH_RADIUS_KM / 360:6.1f} km"
    )
    points_deg = np.column_stack([lat, lng])
    deg = pairwise_distances(points_deg)  # a straight line on degrees: the wrong way
    upper = np.triu_indices(N_PLACES, k=1)  # each pair once (i < j)
    far = true_km[upper] > 50  # skip very close pairs, where the averaged positions are rough
    km_per_degree = true_km[upper][far] / deg[upper][far]
    print(
        "   km per 'degree of straight line' over the pairs more than 50 km apart: "
        f"from {km_per_degree.min():.1f} to {km_per_degree.max():.1f} (median "
        f"{np.median(km_per_degree):.1f}): no single number turns degrees into km"
    )
    same = (nearest_other(deg) == nearest_other(true_km)).sum()
    print(
        f"   nearest other area, by degrees vs by haversine: the same for {same:,} of {N_PLACES:,}"
    )
    zero = (true_km[upper] == 0).sum()
    print(f"   pairs of different areas with exactly the same mean position: {zero:,}")
    flat = pairwise_distances(flat_km(lat, lng))
    error = np.abs(flat[upper][far] - true_km[upper][far]) / true_km[upper][far]
    print(
        f"   flat map in km against haversine (pairs > 50 km): median error {np.median(error) * 100:.2f}%, "
        f"largest {error.max() * 100:.1f}%"
    )
    same_flat = (nearest_other(flat) == nearest_other(true_km)).sum()
    print(
        f"   nearest other area, flat map vs haversine: the same for {same_flat:,} of {N_PLACES:,}"
    )


def part_haversine_speed(lat, lng, full: bool) -> dict:
    """Part 3: two loops against broadcasting, for the haversine distance of all pairs."""
    print("\n3. Haversine for all pairs: two Python loops against broadcasting (medians)")
    loop_times = {}
    for n in (500, 1_000, 2_000):
        loop_times[n] = time_call(
            haversine_loop, lat[:n], lng[:n], repeats=5 if n < 2_000 else 3
        ).median
        print(f"   loops, {n:>5,} places ({n * n:>10,} pairs): {ms(loop_times[n]):>12}")
    k = exponent_from_two(1_000, loop_times[1_000], 2_000, loop_times[2_000])
    line = fit_power_law(list(loop_times), list(loop_times.values()))
    print(
        f"   exponent from 1,000 to 2,000 places: k = {k:.2f}; best line through 3 sizes: k = {line.k:.2f}"
    )
    predicted = loop_times[2_000] * (N_PLACES / 2_000) ** 2  # n^2: the same work for every pair
    print(
        f"   loops, 5,000 places predicted as 6.25 x the time of 2,000: {predicted:,.1f} s"
        f" (the best line: {line.predict(N_PLACES):,.1f} s)"
    )
    if full:
        start = time.perf_counter()
        loop_full = haversine_loop(lat, lng)
        print(f"   loops, 5,000 places measured once: {time.perf_counter() - start:,.1f} s")
        print(
            f"     largest difference from broadcasting: {np.abs(loop_full - haversine_matrix(lat, lng)).max():.2e} km"
        )
        del loop_full
    numpy_time = time_call(haversine_matrix, lat, lng, repeats=7).median
    print(f"   broadcasting, 5,000 places ({N_PLACES**2:,} pairs): {ms(numpy_time)}")
    print(f"   speed-up against the predicted loops: about {predicted / numpy_time:,.0f} times")

    def orbit_version():
        # Orbit's distance_km() was written for pairs in rows; given a column and a row, the
        # same code returns the whole table, because every step inside it broadcasts.
        return distance_km(lat[:, None], lng[:, None], lat[None, :], lng[None, :])

    print(
        f"   Orbit's distance_km() given (5000, 1) and (1, 5000): shape {orbit_version().shape}, "
        f"{ms(time_call(orbit_version, repeats=7).median)}, largest difference "
        f"{np.abs(orbit_version() - haversine_matrix(lat, lng)).max():.2e} km"
    )
    return {"numpy": numpy_time, "predicted": predicted}


def part_euclid_speed(points: np.ndarray) -> None:
    """Part 4: the straight-line distance of all pairs on the flat map, six ways."""
    print("\n4. Straight-line distance for all pairs, on the flat map in km (medians)")
    small = points[:500]
    loop_500 = time_call(pairwise_sq_dists_loop, small, small, repeats=5).median
    print(f"   loops, 500 points: {ms(loop_500)}; 5,000 predicted: {loop_500 * 100:,.1f} s")
    reference = sk_pairwise_distances(points)
    ways = {
        "one broadcast subtraction (n, m, d)": lambda: np.sqrt(
            pairwise_sq_dists_broadcast(points, points)
        ),
        "the trick, one matrix product": lambda: np.sqrt(pairwise_sq_dists_dot(points, points)),
        "ours in blocks of 1,024 rows": lambda: pairwise_distances(points),
        "scikit-learn pairwise_distances": lambda: sk_pairwise_distances(points),
        "SciPy cdist": lambda: cdist(points, points),
    }
    for name, func in ways.items():
        seconds = time_call(func, repeats=7).median
        diff = np.abs(func() - reference).max()
        print(
            f"   {name:<38} {ms(seconds):>10}   largest difference from scikit-learn {diff:.1e} km"
        )
    # The trick in float32 (4 bytes per number, about 7 correct digits instead of 16): the
    # squared lengths are about 10 million km^2 here, and their rounding error is bigger than
    # the squared distance of two neighbouring areas (a few km^2).
    p32 = points.astype(np.float32)
    sq = np.sum(p32 * p32, axis=1, keepdims=True)
    trick32 = np.sqrt(np.maximum(sq + sq.T - 2 * (p32 @ p32.T), 0))
    print(
        f"   the trick in float32: largest error {np.abs(trick32 - reference).max():.2f} km; "
        f"nearest other area the same as in float64 for "
        f"{(nearest_other(trick32) == nearest_other(reference)).sum():,} of {N_PLACES:,}"
    )
    print(
        f"   SciPy cdist in float32 (no trick): largest error "
        f"{np.abs(cdist(p32, p32) - reference).max():.2e} km"
    )


def part_memory(lat, lng, points) -> None:
    """Part 5: the size of the answer, and the peak memory of each way (tracemalloc)."""
    print("\n5. Memory")
    print(
        f"   the answer, 5,000 x 5,000 float64: {mb(N_PLACES * N_PLACES * 8)} "
        f"(float32: {mb(N_PLACES * N_PLACES * 4)})"
    )
    print(
        f"   one broadcast difference (5000, 5000, 2) would hold {mb(N_PLACES * N_PLACES * 2 * 8)}"
    )
    rows = [
        ("haversine by broadcasting", lambda: haversine_matrix(lat, lng)),
        (
            "one broadcast subtraction (n, m, d)",
            lambda: np.sqrt(pairwise_sq_dists_broadcast(points, points)),
        ),
        ("the trick, one matrix product", lambda: np.sqrt(pairwise_sq_dists_dot(points, points))),
        ("ours in blocks of 1,024 rows", lambda: pairwise_distances(points)),
        ("scikit-learn pairwise_distances", lambda: sk_pairwise_distances(points)),
    ]
    for name, func in rows:
        print(f"   peak, {name:<38} {mb(peak_memory(func)):>10}")
    peak_loop = peak_memory(haversine_loop, lat[:1_000], lng[:1_000])
    print(
        f"   peak, haversine loops on 1,000 places (lists of Python floats): {mb(peak_loop)}"
        f" (x25 for 5,000: about {mb(peak_loop * 25)})"
    )


def part_answers(true_km) -> None:
    """Part 6: questions answered from the table in one line each."""
    print("\n6. What the table answers")
    d = true_km.copy()
    np.fill_diagonal(d, np.inf)  # a place is not its own neighbour
    nearest = d.min(axis=1)  # along each row: the distance to the nearest other area
    print(
        f"   distance to the nearest other area: median {np.median(nearest):.1f} km, "
        f"largest {nearest.max():.1f} km"
    )
    within = (d < 50).sum(axis=1)  # True counts as 1: how many others within 50 km
    print(
        f"   other areas within 50 km: median {np.median(within):.0f}, "
        f"most {within.max():,}, fewest {within.min()}"
    )
    i, j = np.unravel_index(np.argmax(true_km), true_km.shape)  # the position of the largest
    print(f"   the two areas farthest apart: {true_km[i, j]:,.0f} km")


def part_axis(cur) -> np.ndarray:
    """Part 7: axis and centering, on the sizes of the products. Returns the table."""
    print("\n7. Axis and centering: the products' weight (g), length, height, width (cm)")
    cur.execute(PRODUCTS_SQL)
    table = np.array(cur.fetchall(), dtype=np.float64)
    print(f"   table shape {table.shape}")
    print(
        f"   mean over axis=0 (down each column): {np.round(table.mean(axis=0), 1)}, shape {table.mean(axis=0).shape}"
    )
    print(
        f"   mean over axis=1 (across each row), first 3: {np.round(table.mean(axis=1)[:3], 1)}, "
        f"shape {table.mean(axis=1).shape}"
    )
    centered = center_columns(table)
    print(f"   after centering, the column means: {centered.mean(axis=0)}")
    print(f"   first row before {table[0]}, after {np.round(centered[0], 1)}")
    return table


def part_views(true_km, products) -> None:
    """Part 8: views, copies, strides, and reading along rows against along columns."""
    print("\n8. Views, copies and the memory layout")
    sizes = products[:3].copy()  # the first three real products: our own small table
    print(f"   sizes, the first three products:\n{sizes}")
    top = sizes[:2]  # a slice: a view of the first two rows
    print(f"   sizes[:2] shares memory with sizes: {np.shares_memory(top, sizes)}")
    print(f"   sizes[[0, 1]] shares memory with sizes: {np.shares_memory(sizes[[0, 1]], sizes)}")
    print(
        f"   sizes[:2].copy() shares memory with sizes: {np.shares_memory(sizes[:2].copy(), sizes)}"
    )
    top -= top.mean(axis=0)  # in place, through the view ...
    print(f"   after top -= top.mean(axis=0), sizes[0] is {sizes[0]}  <- the original changed")
    print(
        f"   strides of the 5,000 x 5,000 table: {true_km.strides}; of its transpose: {true_km.T.strides}"
    )
    print(
        f"   C-contiguous: table {true_km.flags['C_CONTIGUOUS']}, transpose {true_km.T.flags['C_CONTIGUOUS']}"
    )
    print(
        f"   np.broadcast_to(row, (5000, 5000)).strides: {np.broadcast_to(true_km[0], true_km.shape).strides}"
    )

    def by_rows():
        return sum(
            float(true_km[i].sum()) for i in range(N_PLACES)
        )  # each row: 40,000 bytes in a row

    def by_columns():
        return sum(
            float(true_km[:, j].sum()) for j in range(N_PLACES)
        )  # each number 40,000 bytes apart

    print(f"   sum each row, one by one:    {ms(time_call(by_rows, repeats=7).median)}")
    print(f"   sum each column, one by one: {ms(time_call(by_columns, repeats=7).median)}")
    print(
        f"   true_km.sum(axis=1): {ms(time_call(true_km.sum, 1, repeats=7).median)}; "
        f"true_km.sum(axis=0): {ms(time_call(true_km.sum, 0, repeats=7).median)}"
    )
    print(
        f"   np.ascontiguousarray(true_km.T), a real copy: "
        f"{ms(time_call(np.ascontiguousarray, true_km.T, repeats=7).median)}"
    )


def main() -> None:
    """Run the eight parts in order and print what they find."""
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--full", action="store_true", help="also run the loops on all 5,000 places"
    )
    args = parser.parse_args()
    with connect() as conn:
        cur = conn.cursor()
        lat, lng, facts = load_places(cur)
        print("1. The places")
        print(
            f"   geolocation: {facts['rows']:,} rows; {facts['outside']} outside Brazil's box, left out"
        )
        print(
            f"   zip code areas (mean position of their rows): {facts['areas']:,}; picked: {N_PLACES:,} (seed {SEED})"
        )
        print(
            f"   latitude from {lat.min():.2f} to {lat.max():.2f}, longitude from {lng.min():.2f} to {lng.max():.2f}"
        )
        true_km = haversine_matrix(lat, lng)  # the truth we compare with: shape (5000, 5000)
        part_units(lat, lng, true_km)
        part_haversine_speed(lat, lng, args.full)
        points = flat_km(lat, lng)
        part_euclid_speed(points)
        part_memory(lat, lng, points)
        part_answers(true_km)
        products = part_axis(cur)
        part_views(true_km, products)


if __name__ == "__main__":
    main()
