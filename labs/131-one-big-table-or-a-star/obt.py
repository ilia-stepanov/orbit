"""One big table against a star: size, speed and how easy each is to change.

Iteration 'One big table or a star?'. Run from the project folder (~/orbit), with the database
container running and the star built with its keys:

    uv run python -m orbit.star.build
    uv run python -m orbit.star.keys
    uv run python labs/131-one-big-table-or-a-star/obt.py                  # every part, ~1 min
    uv run python labs/131-one-big-table-or-a-star/obt.py --part speed --runs 9

What the script does (one part each, in this order):
    1. "build": makes the one big table (OBT) from the star: every fact row with every column
       of its five dimensions copied onto it (68 columns), in PostgreSQL (lab131.obt_order_items)
       and as a Parquet file; it also writes the star's six tables as Parquet files, so that
       DuckDB can ask the same questions of both shapes. It checks that the OBT has the star's
       112,650 items and the same revenue to the cent.
    2. "size": the size of both shapes in PostgreSQL (a row store) and in Parquet (a column
       store), and the bytes of one row.
    3. "speed": six typical questions, each asked four ways: PostgreSQL star, PostgreSQL OBT,
       DuckDB star (Parquet), DuckDB OBT (Parquet). Median of --runs runs, the four ways taking
       turns; the answers must be identical; what each query read (pages of PostgreSQL, bytes
       of DuckDB).
    4. "change": four changes, each done in both shapes inside a transaction that is rolled
       back at the end, so nothing stays changed: a new attribute (the seller's region), a
       customer who moves, a category renamed, and a rename that stops halfway. It counts the
       rows each change touches and times it; for Parquet, it times rewriting the files.
    5. "rollup": a third shape, a daily summary table (a materialized view: day x category x
       customer state). Its size and speed, what it cannot answer, and what happens to its
       numbers when a new item arrives before it is refreshed.
    6. "ml": one wide row per person, made from the star in one query: the shape that a
       machine learning model wants.

What it leaves behind (the page says how to remove it):
    PostgreSQL: the schema lab131 with obt_order_items, daily_sales and customer_features, in
    the database that connect() opens (POSTGRES_DB in .env or the shell; normally orbit).
    Files: data/labs/131-one-big-table-or-a-star/ (git-ignored): star/*.parquet, obt.parquet.
    The star itself and the shop's tables are never changed (part 4 rolls its changes back).

Words used below:
    star schema     a fact table in the middle (one row per order item, keys and numbers) and
                    dimension tables around it (customer, product, seller, date, order profile)
    OBT             "one big table": the fact rows with every dimension column copied onto
                    them, so a question needs no join
    row store       a table kept row by row (PostgreSQL): a query reads whole rows
    column store    a table kept column by column (Parquet files read by DuckDB): a query reads
                    only the columns it names
    page            PostgreSQL's unit of storage, 8 kB; it always reads whole pages
    median          the middle value of the sorted times: one slow run does not move it
    transaction     a group of changes that the database makes all together or not at all;
                    rolled back, it leaves no trace
    materialized view   a query whose answer PostgreSQL stores as a table; REFRESH runs the
                    query again and replaces the stored answer
"""

import argparse
import statistics
import time
from decimal import Decimal
from pathlib import Path

import duckdb
import pyarrow as pa

from orbit.data.shop_db import connect
from orbit.pipelines.reports import format_table, profile

WORK = Path("data/labs/131-one-big-table-or-a-star")
SCHEMA = "lab131"
STAR_TABLES = [
    "fact_order_items",
    "dim_customer",
    "dim_product",
    "dim_seller",
    "dim_date",
    "dim_order_profile",
]

# ---------------------------------------------------------------------------------------------
# The one big table: the fact table joined to every dimension, all columns kept.
# ---------------------------------------------------------------------------------------------

# The calendar's columns, copied three times: once for each date of an item (its "role").
DATE_COLUMNS = [
    ("full_date", "date"),
    ("year", "year"),
    ("quarter", "quarter"),
    ("month", "month"),
    ("month_name", "month_name"),
    ("year_month", "year_month"),
    ("day_of_month", "day_of_month"),
    ("iso_year", "iso_year"),
    ("iso_week", "iso_week"),
    ("iso_weekday", "iso_weekday"),
    ("weekday_name", "weekday_name"),
    ("is_weekend", "is_weekend"),
    ("holiday_name", "holiday_name"),
    ("is_holiday", "is_holiday"),
    ("shop_event", "shop_event"),
]
ROLES = [("dp", "purchase"), ("de", "promised"), ("dd", "delivered")]


def obt_select() -> str:
    """The SELECT that makes the OBT from the star. Out: SQL text (68 columns).

    Every dimension column gets a prefix that says where it came from (customer_city,
    seller_city), because several dimensions have columns with the same name. The keys are
    left out: in a table without joins nobody needs them.
    """
    dates = ",\n       ".join(
        f"{alias}.{column} AS {role}_{name}"
        for alias, role in ROLES
        for column, name in DATE_COLUMNS
    )
    return f"""
SELECT f.order_id, f.order_item_id, f.price, f.freight_value,
       c.customer_unique_id, c.zip_code_prefix AS customer_zip_code_prefix,
       c.city AS customer_city, c.state AS customer_state,
       p.product_id, p.category AS product_category,
       p.category_portuguese AS product_category_portuguese,
       p.weight_g AS product_weight_g, p.length_cm AS product_length_cm,
       p.height_cm AS product_height_cm, p.width_cm AS product_width_cm,
       p.photos AS product_photos,
       s.seller_id, s.zip_code_prefix AS seller_zip_code_prefix,
       s.city AS seller_city, s.state AS seller_state,
       op.order_status, op.payment_types, op.paid_in_installments,
       {dates}
FROM star.fact_order_items AS f
JOIN star.dim_customer AS c ON c.customer_key = f.customer_key
JOIN star.dim_product AS p ON p.product_key = f.product_key
JOIN star.dim_seller AS s ON s.seller_key = f.seller_key
JOIN star.dim_order_profile AS op ON op.order_profile_key = f.order_profile_key
JOIN star.dim_date AS dp ON dp.date_key = f.purchase_date_key
JOIN star.dim_date AS de ON de.date_key = f.estimated_delivery_date_key
JOIN star.dim_date AS dd ON dd.date_key = f.delivered_date_key
ORDER BY dp.date_key, f.order_id, f.order_item_id
"""


# ---------------------------------------------------------------------------------------------
# The fixed set of questions, each written for the star and for the OBT. The same SQL text runs
# in PostgreSQL and in DuckDB: in DuckDB, views with the same names point at the Parquet files.
# {order} is replaced by the id of one order (question 6).
# ---------------------------------------------------------------------------------------------

QUESTIONS = {
    "1. revenue per category per month": (
        """
SELECT d.year_month, p.category, sum(f.price) AS revenue, count(*) AS items
FROM star.fact_order_items AS f
JOIN star.dim_product AS p ON p.product_key = f.product_key
JOIN star.dim_date AS d ON d.date_key = f.purchase_date_key
GROUP BY 1, 2 ORDER BY 1, 3 DESC, 2""",
        """
SELECT purchase_year_month, product_category, sum(price) AS revenue, count(*) AS items
FROM lab131.obt_order_items
GROUP BY 1, 2 ORDER BY 1, 3 DESC, 2""",
    ),
    "2. revenue and people per customer state": (
        """
SELECT c.state, sum(f.price) AS revenue, count(DISTINCT f.customer_key) AS people
FROM star.fact_order_items AS f
JOIN star.dim_customer AS c ON c.customer_key = f.customer_key
GROUP BY 1 ORDER BY 2 DESC, 1""",
        """
SELECT customer_state, sum(price) AS revenue, count(DISTINCT customer_unique_id) AS people
FROM lab131.obt_order_items
GROUP BY 1 ORDER BY 2 DESC, 1""",
    ),
    "3. holidays, weekends, working days 2017": (
        """
SELECT CASE WHEN d.is_holiday THEN 'holiday' WHEN d.is_weekend THEN 'weekend'
            ELSE 'working day' END AS kind_of_day,
       count(DISTINCT d.date_key) AS days, count(DISTINCT f.order_id) AS orders,
       sum(f.price) AS revenue
FROM star.fact_order_items AS f
JOIN star.dim_date AS d ON d.date_key = f.purchase_date_key
WHERE d.year = 2017
GROUP BY 1 ORDER BY 1""",
        """
SELECT CASE WHEN purchase_is_holiday THEN 'holiday' WHEN purchase_is_weekend THEN 'weekend'
            ELSE 'working day' END AS kind_of_day,
       count(DISTINCT purchase_date) AS days, count(DISTINCT order_id) AS orders,
       sum(price) AS revenue
FROM lab131.obt_order_items
WHERE purchase_year = 2017
GROUP BY 1 ORDER BY 1""",
    ),
    "4. delivered orders by payment": (
        """
SELECT op.payment_types, op.paid_in_installments,
       count(DISTINCT f.order_id) AS orders, sum(f.price) AS revenue
FROM star.fact_order_items AS f
JOIN star.dim_order_profile AS op ON op.order_profile_key = f.order_profile_key
WHERE op.order_status = 'delivered'
GROUP BY 1, 2 ORDER BY 4 DESC, 1, 2""",
        """
SELECT payment_types, paid_in_installments,
       count(DISTINCT order_id) AS orders, sum(price) AS revenue
FROM lab131.obt_order_items
WHERE order_status = 'delivered'
GROUP BY 1, 2 ORDER BY 4 DESC, 1, 2""",
    ),
    "5. late deliveries per seller state": (
        """
SELECT s.state, count(*) AS delivered_items,
       count(*) FILTER (WHERE dd.full_date > de.full_date) AS late_items
FROM star.fact_order_items AS f
JOIN star.dim_seller AS s ON s.seller_key = f.seller_key
JOIN star.dim_date AS dd ON dd.date_key = f.delivered_date_key
JOIN star.dim_date AS de ON de.date_key = f.estimated_delivery_date_key
WHERE dd.full_date IS NOT NULL
GROUP BY 1 ORDER BY 2 DESC, 1""",
        """
SELECT seller_state, count(*) AS delivered_items,
       count(*) FILTER (WHERE delivered_date > promised_date) AS late_items
FROM lab131.obt_order_items
WHERE delivered_date IS NOT NULL
GROUP BY 1 ORDER BY 2 DESC, 1""",
    ),
    "6. one order, every column": (
        """
SELECT f.order_id, f.order_item_id, f.price, c.city, p.category, s.city, op.order_status,
       dp.full_date, de.full_date, dd.full_date
FROM star.fact_order_items AS f
JOIN star.dim_customer AS c ON c.customer_key = f.customer_key
JOIN star.dim_product AS p ON p.product_key = f.product_key
JOIN star.dim_seller AS s ON s.seller_key = f.seller_key
JOIN star.dim_order_profile AS op ON op.order_profile_key = f.order_profile_key
JOIN star.dim_date AS dp ON dp.date_key = f.purchase_date_key
JOIN star.dim_date AS de ON de.date_key = f.estimated_delivery_date_key
JOIN star.dim_date AS dd ON dd.date_key = f.delivered_date_key
WHERE f.order_id = '{order}'
ORDER BY f.order_item_id""",
        """
SELECT order_id, order_item_id, price, customer_city, product_category, seller_city,
       order_status, purchase_date, promised_date, delivered_date
FROM lab131.obt_order_items
WHERE order_id = '{order}'
ORDER BY order_item_id""",
    ),
}

# Brazil's five official regions (IBGE, the national statistics office), by state: the new
# attribute of part 4.
REGIONS = {
    "North": "AC AP AM PA RO RR TO",
    "Northeast": "AL BA CE MA PB PE PI RN SE",
    "Center-West": "DF GO MT MS",
    "Southeast": "ES MG RJ SP",
    "South": "PR RS SC",
}


def region_case(column: str) -> str:
    """A SQL CASE that turns a state column into its region. In: the column name. Out: SQL."""
    whens = " ".join(
        "WHEN {c} IN ({states}) THEN '{region}'".format(
            c=column, states=", ".join(f"'{s}'" for s in states.split()), region=region
        )
        for region, states in REGIONS.items()
    )
    return f"CASE {whens} ELSE 'unknown' END"


# ---------------------------------------------------------------------------------------------
# Small helpers.
# ---------------------------------------------------------------------------------------------


def median_ms(action, runs: int) -> float:
    """Run action() `runs` times; return the median time in milliseconds."""
    times = []
    for _ in range(runs):
        start = time.perf_counter()
        action()
        times.append((time.perf_counter() - start) * 1000)
    return statistics.median(times)


def timed(action) -> tuple[float, object]:
    """Run action() once. Out: (milliseconds, what action returned)."""
    start = time.perf_counter()
    result = action()
    return (time.perf_counter() - start) * 1000, result


def mb(size: int) -> str:
    """Bytes as megabytes, 1 MB = 1,000,000 bytes, e.g. '19.0 MB'."""
    return f"{size / 1e6:.1f} MB" if size >= 1e5 else f"{size / 1e6:.3f} MB"


def normalize(rows) -> list[tuple]:
    """Make answers of PostgreSQL and DuckDB comparable: numbers rounded to 2 decimals.

    PostgreSQL returns sums of money as Decimal, DuckDB sometimes as float; dates and texts
    are the same in both. In: rows. Out: rows with every number as a rounded Decimal.
    """
    out = []
    for row in rows:
        cells = []
        for value in row:
            if isinstance(value, (int, float, Decimal)) and not isinstance(value, bool):
                value = Decimal(str(round(float(value), 2)))
            cells.append(value)
        out.append(tuple(cells))
    return out


# PostgreSQL's numbers for its types (OIDs) -> the Arrow type each column gets in Parquet.
ARROW_TYPES = {
    16: pa.bool_(),
    20: pa.int64(),
    21: pa.int16(),
    23: pa.int32(),
    25: pa.string(),
    1082: pa.date32(),
    1700: pa.decimal128(12, 2),
}


def pg_to_parquet(conn, sql: str, path: Path, duck) -> int:
    """Copy the answer of a PostgreSQL query into a Parquet file. Out: the file's bytes.

    psycopg fetches the rows; pyarrow (the library for tables in memory that Parquet files
    are made from) turns each column into a typed array; DuckDB writes the file with the zstd
    codec, as the lake of 'Row store or column store?' does.
    """
    cur = conn.execute(sql)
    rows = cur.fetchall()
    names = [d.name for d in cur.description]
    types = [ARROW_TYPES[d.type_code] for d in cur.description]
    columns = list(zip(*rows)) if rows else [[] for _ in names]
    table = pa.table({name: pa.array(col, type=t) for name, col, t in zip(names, columns, types)})
    duck.register("arrow_table", table)
    duck.execute(f"COPY arrow_table TO '{path}' (FORMAT parquet, COMPRESSION zstd)")
    duck.unregister("arrow_table")
    return path.stat().st_size


def duck_connect() -> duckdb.DuckDBPyConnection:
    """DuckDB in memory, with views named like the PostgreSQL tables over the Parquet files.

    So `star.fact_order_items` and `lab131.obt_order_items` mean the same rows in both
    databases, and one SQL text runs in both.
    """
    con = duckdb.connect()
    con.execute("CREATE SCHEMA star")
    con.execute(f"CREATE SCHEMA {SCHEMA}")
    for table in STAR_TABLES:
        con.execute(
            f"CREATE VIEW star.{table} AS SELECT * FROM read_parquet('{WORK}/star/{table}.parquet')"
        )
    con.execute(
        f"CREATE VIEW {SCHEMA}.obt_order_items AS SELECT * FROM read_parquet('{WORK}/obt.parquet')"
    )
    return con


def pg_pages(conn, sql: str) -> int:
    """Pages of 8 kB that PostgreSQL's scans touched for a query (EXPLAIN ANALYZE, BUFFERS)."""
    plan = conn.execute(f"EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) {sql}").fetchone()[0][0]
    pages, stack = 0, [plan["Plan"]]
    while stack:
        step = stack.pop()
        if "Scan" in step["Node Type"]:
            pages += step.get("Shared Hit Blocks", 0) + step.get("Shared Read Blocks", 0)
        stack.extend(step.get("Plans", []))
    return pages


def show(title: str, columns: list[str], rows: list[tuple]) -> None:
    """Print a titled plain-text table."""
    print(f"\n{title}")
    print(format_table(columns, rows))


# ---------------------------------------------------------------------------------------------
# Part 1: build.
# ---------------------------------------------------------------------------------------------


def part_build() -> None:
    """Make the OBT in PostgreSQL and both shapes as Parquet files; check the OBT."""
    print("=== 1. Build the one big table next to the star ===")
    (WORK / "star").mkdir(parents=True, exist_ok=True)
    with connect() as conn:
        conn.execute(f"CREATE SCHEMA IF NOT EXISTS {SCHEMA}")
        conn.execute(f"DROP TABLE IF EXISTS {SCHEMA}.obt_order_items CASCADE")
        ms, _ = timed(
            lambda: conn.execute(f"CREATE TABLE {SCHEMA}.obt_order_items AS {obt_select()}")
        )
        # The same primary key as the fact table, so both have one index of the same kind.
        conn.execute(
            f"ALTER TABLE {SCHEMA}.obt_order_items ADD PRIMARY KEY (order_id, order_item_id)"
        )
        conn.execute(f"ANALYZE {SCHEMA}.obt_order_items")
        columns = conn.execute(
            "SELECT count(*) FROM information_schema.columns "
            "WHERE table_schema = %s AND table_name = 'obt_order_items'",
            (SCHEMA,),
        ).fetchone()[0]
        check = conn.execute(
            f"SELECT (SELECT count(*) FROM {SCHEMA}.obt_order_items),"
            f" (SELECT count(*) FROM star.fact_order_items),"
            f" (SELECT sum(price) FROM {SCHEMA}.obt_order_items),"
            f" (SELECT sum(price) FROM star.fact_order_items)"
        ).fetchone()
        conn.commit()
        print(f"  PostgreSQL: {SCHEMA}.obt_order_items, {columns} columns, made in {ms:,.0f} ms")
        print(
            f"  rows: OBT {check[0]:,}, star {check[1]:,}; revenue: OBT {check[2]:,}, star {check[3]:,}"
        )
        if check[0] != check[1] or check[2] != check[3]:
            raise SystemExit("The OBT does not agree with the star.")

        # Parquet: the star's six tables (the fact table in the OBT's row order, to be fair)
        # and the OBT, all with the same codec.
        duck = duckdb.connect()
        for table in STAR_TABLES:
            order = (
                " ORDER BY purchase_date_key, order_id, order_item_id"
                if table == "fact_order_items"
                else ""
            )
            pg_to_parquet(
                conn, f"SELECT * FROM star.{table}{order}", WORK / "star" / f"{table}.parquet", duck
            )
        ms, _ = timed(
            lambda: pg_to_parquet(
                conn, f"SELECT * FROM {SCHEMA}.obt_order_items", WORK / "obt.parquet", duck
            )
        )
        print(f"  Parquet: {WORK}/star/*.parquet (6 files) and {WORK}/obt.parquet ({ms:,.0f} ms)")


# ---------------------------------------------------------------------------------------------
# Part 2: size.
# ---------------------------------------------------------------------------------------------


def part_size() -> None:
    """Sizes of both shapes in PostgreSQL and in Parquet."""
    print("\n=== 2. Size ===")
    rows = []
    with connect() as conn:
        for name in [f"star.{t}" for t in STAR_TABLES] + [f"{SCHEMA}.obt_order_items"]:
            count, table_bytes, total_bytes, row_bytes = conn.execute(
                f"SELECT (SELECT count(*) FROM {name}), pg_relation_size('{name}'),"
                f" pg_total_relation_size('{name}'),"
                f" (SELECT avg(pg_column_size(t.*)) FROM {name} AS t)"
            ).fetchone()
            short = name.split(".")[1]
            parquet = (
                (WORK / "star" / f"{short}.parquet")
                if name.startswith("star.")
                else WORK / "obt.parquet"
            )
            rows.append(
                (
                    name,
                    count,
                    mb(table_bytes),
                    mb(total_bytes),
                    round(float(row_bytes)),
                    mb(parquet.stat().st_size),
                )
            )
        key_map = conn.execute("SELECT pg_total_relation_size('star.key_map')").fetchone()[0]
    show(
        "Table by table (PostgreSQL: the table alone, with its indexes, average bytes of one row):",
        ["table", "rows", "pg table", "pg with indexes", "bytes/row", "parquet"],
        rows,
    )
    with connect() as conn:
        star_pg = sum(
            conn.execute(f"SELECT pg_total_relation_size('star.{t}')").fetchone()[0]
            for t in STAR_TABLES
        )
        obt_pg = conn.execute(
            f"SELECT pg_total_relation_size('{SCHEMA}.obt_order_items')"
        ).fetchone()[0]
    star_pq = sum((WORK / "star" / f"{t}.parquet").stat().st_size for t in STAR_TABLES)
    obt_pq = (WORK / "obt.parquet").stat().st_size
    show(
        "Whole shapes (the star's key map, star.key_map, is left out: it is build machinery):",
        ["shape", "PostgreSQL (row store)", "Parquet (column store)"],
        [
            ("star: 6 tables", mb(star_pg), mb(star_pq)),
            ("one big table", mb(obt_pg), mb(obt_pq)),
            ("OBT / star", f"{obt_pg / star_pg:.2f}", f"{obt_pq / star_pq:.2f}"),
        ],
    )
    print(f"  (star.key_map, not counted above: {mb(key_map)})")

    # Why the Parquet OBT stays small: the copied columns repeat, and dictionary encoding
    # stores each different value once. Bytes of a few columns inside the OBT file.
    duck = duckdb.connect()
    cols = duck.sql(
        f"""SELECT path_in_schema, sum(total_compressed_size) AS bytes,
                   string_agg(DISTINCT encodings, ' ') AS encodings
            FROM parquet_metadata('{WORK}/obt.parquet')
            WHERE path_in_schema IN ('order_id', 'price', 'customer_unique_id', 'customer_city',
                                     'product_category', 'seller_city', 'purchase_month_name',
                                     'delivered_holiday_name', 'purchase_year_month')
            GROUP BY 1 ORDER BY 2 DESC"""
    ).fetchall()
    show(
        "Inside obt.parquet: compressed bytes of some columns",
        ["column", "bytes", "encodings"],
        [(c, int(b), e) for c, b, e in cols],
    )


# ---------------------------------------------------------------------------------------------
# Part 3: speed.
# ---------------------------------------------------------------------------------------------


def part_speed(runs: int) -> None:
    """Six questions, four ways; medians of `runs`; identical answers; what each read."""
    print(f"\n=== 3. Speed: six questions, median of {runs} runs, the four ways taking turns ===")
    duck = duck_connect()
    with connect() as conn:
        # Question 6 needs one order: the one with the most items (ties: the smallest id).
        order = conn.execute(
            "SELECT order_id FROM star.fact_order_items GROUP BY order_id"
            " ORDER BY count(*) DESC, order_id LIMIT 1"
        ).fetchone()[0]
        print(f"  question 6 uses order {order}")
        rows = []
        for name, (star_sql, obt_sql) in QUESTIONS.items():
            star_sql, obt_sql = star_sql.format(order=order), obt_sql.format(order=order)
            ways = {
                "pg star": lambda s=star_sql: conn.execute(s, prepare=False).fetchall(),
                "pg obt": lambda s=obt_sql: conn.execute(s, prepare=False).fetchall(),
                "duck star": lambda s=star_sql: duck.sql(s).fetchall(),
                "duck obt": lambda s=obt_sql: duck.sql(s).fetchall(),
            }
            answers = {way: normalize(action()) for way, action in ways.items()}  # warm-up too
            same = all(a == answers["pg star"] for a in answers.values())
            times = {way: [] for way in ways}
            for _ in range(runs):  # take turns, so that a busy moment hits all four alike
                for way, action in ways.items():
                    ms, _ = timed(action)
                    times[way].append(ms)
            med = {way: statistics.median(t) for way, t in times.items()}
            pages_star, pages_obt = pg_pages(conn, star_sql), pg_pages(conn, obt_sql)
            read_star = profile(duck, star_sql)["bytes_read"]
            read_obt = profile(duck, obt_sql)["bytes_read"]
            rows.append(
                (
                    name,
                    len(answers["pg star"]),
                    f"{med['pg star']:.1f}",
                    f"{med['pg obt']:.1f}",
                    f"{med['duck star']:.1f}",
                    f"{med['duck obt']:.1f}",
                    same,
                )
            )
            rows_read = (
                name,
                f"{pages_star:,} pages = {mb(pages_star * 8192)}",
                f"{pages_obt:,} pages = {mb(pages_obt * 8192)}",
                mb(read_star),
                mb(read_obt),
            )
            QUESTION_READS.append(rows_read)
    show(
        "Median milliseconds (PostgreSQL and DuckDB; 'same' = all four answers identical):",
        ["question", "rows", "pg star", "pg obt", "duck star", "duck obt", "same"],
        rows,
    )
    show(
        "What each query read: PostgreSQL pages (8 kB) touched by its scans, DuckDB bytes read",
        ["question", "pg star", "pg obt", "duck star", "duck obt"],
        QUESTION_READS,
    )


QUESTION_READS: list[tuple] = []


# ---------------------------------------------------------------------------------------------
# Part 4: change.
# ---------------------------------------------------------------------------------------------


def in_rollback(conn, steps: list[str]) -> tuple[float, list[int]]:
    """Run SQL steps in a transaction, then roll it back. Out: (ms of all steps, rows of each)."""
    counts = []
    start = time.perf_counter()
    for sql in steps:
        counts.append(conn.execute(sql).rowcount)
    ms = (time.perf_counter() - start) * 1000
    conn.rollback()
    return ms, counts


def change_pg(conn, steps: list[str], runs: int) -> tuple[float, list[int]]:
    """Median ms of a change over `runs` rolled-back tries, and the rows it touched.

    A rolled-back UPDATE still leaves the new row copies it wrote in the table, as dead rows,
    until VACUUM marks their space free again. Without a VACUUM after each try, every try
    would find a bigger table than the one before, and the copies would grow. VACUUM cannot
    run inside a transaction, so it runs on a second connection in autocommit mode (every
    command commits by itself).
    """
    results = []
    with connect(autocommit=True) as cleaner:
        for _ in range(runs):
            results.append(in_rollback(conn, steps))
            for table in COPIES.values():
                cleaner.execute(f"VACUUM {table}")
    return statistics.median(r[0] for r in results), results[0][1]


# Part 4 changes COPIES of the tables, never the star or the OBT themselves: the copies are made
# at the start of the part and deleted at its end.
COPIES = {
    "star.dim_seller": f"{SCHEMA}.chg_dim_seller",
    "star.dim_customer": f"{SCHEMA}.chg_dim_customer",
    "star.dim_product": f"{SCHEMA}.chg_dim_product",
    f"{SCHEMA}.obt_order_items": f"{SCHEMA}.chg_obt",
}


def make_copies(conn) -> None:
    """Copy the three dimensions and the OBT, with the same columns and indexes (LIKE ...
    INCLUDING ALL copies the primary key and unique constraints, but no foreign keys)."""
    for original, copy in COPIES.items():
        conn.execute(f"DROP TABLE IF EXISTS {copy}")
        conn.execute(f"CREATE TABLE {copy} (LIKE {original} INCLUDING ALL)")
        conn.execute(f"INSERT INTO {copy} SELECT * FROM {original}")
        conn.execute(f"ANALYZE {copy}")
    conn.commit()


def rewrite_ms(duck, select_sql: str, runs: int) -> tuple[float, int]:
    """Median ms to write a changed copy of a Parquet file, and its bytes. Out: (ms, bytes)."""
    out = WORK / "rewrite.parquet"
    ms = median_ms(
        lambda: duck.execute(f"COPY ({select_sql}) TO '{out}' (FORMAT parquet, COMPRESSION zstd)"),
        runs,
    )
    size = out.stat().st_size
    out.unlink()
    return ms, size


def part_change(runs: int) -> None:
    """Four changes in both shapes: rows touched, time; all rolled back."""
    print(f"\n=== 4. Change: rows touched and median ms of {runs} tries (all rolled back) ===")
    duck = duckdb.connect()
    star_pq = f"read_parquet('{WORK}/star/{{}}.parquet')"
    obt_pq = f"read_parquet('{WORK}/obt.parquet')"
    with connect() as conn:
        make_copies(conn)
        # In PostgreSQL an UPDATE writes a new copy of every row it changes; the old copies stay
        # until VACUUM cleans them up. Watch the OBT's size inside the transaction.
        before = conn.execute(f"SELECT pg_relation_size('{SCHEMA}.chg_obt')").fetchone()[0]
        conn.execute(f"ALTER TABLE {SCHEMA}.chg_obt ADD COLUMN seller_region text")
        conn.execute(f"UPDATE {SCHEMA}.chg_obt SET seller_region = {region_case('seller_state')}")
        during = conn.execute(f"SELECT pg_relation_size('{SCHEMA}.chg_obt')").fetchone()[0]
        conn.rollback()
        with connect(autocommit=True) as cleaner:  # free the dead rows before timing
            cleaner.execute(f"VACUUM {SCHEMA}.chg_obt")
        # a. A new attribute: the seller's region.
        star_ms, star_rows = change_pg(
            conn,
            [
                f"ALTER TABLE {SCHEMA}.chg_dim_seller ADD COLUMN region text",
                f"UPDATE {SCHEMA}.chg_dim_seller SET region = {region_case('state')}",
            ],
            runs,
        )
        obt_ms, obt_rows = change_pg(
            conn,
            [
                f"ALTER TABLE {SCHEMA}.chg_obt ADD COLUMN seller_region text",
                f"UPDATE {SCHEMA}.chg_obt SET seller_region = {region_case('seller_state')}",
            ],
            runs,
        )
        # A new column with no value, or one fixed default, is only a note in the catalog.
        empty_ms, _ = change_pg(
            conn, [f"ALTER TABLE {SCHEMA}.chg_obt ADD COLUMN seller_region text"], runs
        )
        star_pq_ms, star_pq_bytes = rewrite_ms(
            duck,
            f"SELECT *, {region_case('state')} AS region FROM {star_pq.format('dim_seller')}",
            runs,
        )
        obt_pq_ms, obt_pq_bytes = rewrite_ms(
            duck, f"SELECT *, {region_case('seller_state')} AS seller_region FROM {obt_pq}", runs
        )
        rows = [
            (
                "a. new attribute: seller region",
                "star: dim_seller",
                star_rows[1],
                f"{star_ms:.0f}",
                f"{star_pq_ms:.0f} ms, {mb(star_pq_bytes)}",
            ),
            ("", "OBT", obt_rows[1], f"{obt_ms:.0f}", f"{obt_pq_ms:.0f} ms, {mb(obt_pq_bytes)}"),
        ]
        print(
            f"  a. adding an EMPTY column to the OBT: {empty_ms:.1f} ms (a note in the catalog);"
            f" filling it grew the OBT's table from {mb(before)} to {mb(during)} until VACUUM"
        )

        # b. A customer moves. The person with the most items in the star.
        person, key, items, city, state = conn.execute(
            """SELECT c.customer_unique_id, c.customer_key, count(*), c.city, c.state
               FROM star.fact_order_items AS f
               JOIN star.dim_customer AS c ON c.customer_key = f.customer_key
               GROUP BY 1, 2, 4, 5 ORDER BY 3 DESC, 1 LIMIT 1"""
        ).fetchone()
        star_ms, star_rows = change_pg(
            conn,
            [
                (
                    f"UPDATE {SCHEMA}.chg_dim_customer SET city = 'curitiba', state = 'PR',"
                    f" zip_code_prefix = '80010' WHERE customer_key = {key}"
                )
            ],
            runs,
        )
        obt_ms, obt_rows = change_pg(
            conn,
            [
                (
                    f"UPDATE {SCHEMA}.chg_obt SET customer_city = 'curitiba', customer_state = 'PR',"
                    f" customer_zip_code_prefix = '80010' WHERE customer_unique_id = '{person}'"
                )
            ],
            runs,
        )
        print(
            f"  b. the person with the most items: {person[:8]}... ({items} items, {city}, {state})"
        )
        rows += [
            (
                "b. a customer moves (overwrite)",
                "star: dim_customer",
                star_rows[0],
                f"{star_ms:.1f}",
                "",
            ),
            ("", "OBT", obt_rows[0], f"{obt_ms:.1f}", ""),
        ]
        # The people who really ordered from more than one state (the shop's own tables).
        movers, mover_items = conn.execute(
            """WITH movers AS (
                   SELECT c.customer_unique_id FROM customers AS c
                   GROUP BY 1 HAVING count(DISTINCT c.customer_state) > 1)
               SELECT (SELECT count(*) FROM movers),
                      (SELECT count(*) FROM star.fact_order_items AS f
                       JOIN star.dim_customer AS d ON d.customer_key = f.customer_key
                       WHERE d.customer_unique_id IN (SELECT customer_unique_id FROM movers))"""
        ).fetchone()
        print(
            f"     all {movers} people who ordered from more than one state: star {movers} rows,"
            f" OBT {mover_items} rows (their items)"
        )

        # c. A category renamed: the category with the most items.
        category, products, cat_items = conn.execute(
            """SELECT p.category, count(DISTINCT p.product_key), count(*)
               FROM star.fact_order_items AS f
               JOIN star.dim_product AS p ON p.product_key = f.product_key
               GROUP BY 1 ORDER BY 3 DESC LIMIT 1"""
        ).fetchone()
        new = f"{category}_renamed"
        star_ms, star_rows = change_pg(
            conn,
            [
                f"UPDATE {SCHEMA}.chg_dim_product SET category = '{new}' WHERE category = '{category}'"
            ],
            runs,
        )
        obt_ms, obt_rows = change_pg(
            conn,
            [
                (
                    f"UPDATE {SCHEMA}.chg_obt SET product_category = '{new}'"
                    f" WHERE product_category = '{category}'"
                )
            ],
            runs,
        )
        star_pq_ms, star_pq_bytes = rewrite_ms(
            duck,
            f"SELECT * REPLACE (CASE WHEN category = '{category}' THEN '{new}' ELSE category END"
            f" AS category) FROM {star_pq.format('dim_product')}",
            runs,
        )
        obt_pq_ms, obt_pq_bytes = rewrite_ms(
            duck,
            f"SELECT * REPLACE (CASE WHEN product_category = '{category}' THEN '{new}'"
            f" ELSE product_category END AS product_category) FROM {obt_pq}",
            runs,
        )
        print(
            f"  c. the category with the most items: {category} ({products:,} products, {cat_items:,} items)"
        )
        rows += [
            (
                f"c. category renamed: {category}",
                "star: dim_product",
                star_rows[0],
                f"{star_ms:.0f}",
                f"{star_pq_ms:.0f} ms, {mb(star_pq_bytes)}",
            ),
            ("", "OBT", obt_rows[0], f"{obt_ms:.0f}", f"{obt_pq_ms:.0f} ms, {mb(obt_pq_bytes)}"),
        ]
        show(
            "Rows each change touched, median ms in PostgreSQL, and the Parquet file to rewrite:",
            ["change", "where", "rows", "pg ms", "parquet rewrite"],
            rows,
        )

        # d. A rename that stops halfway: only the rows of 2018 get the new name (a job that
        # failed after one year, or a WHERE written too narrow). The OBT now disagrees with
        # itself; the star cannot, because the name is stored once.
        conn.execute(
            f"UPDATE {SCHEMA}.chg_obt SET product_category = '{new}'"
            f" WHERE product_category = '{category}' AND purchase_year = 2018"
        )
        split = conn.execute(
            f"""SELECT count(*) FROM (
                    SELECT product_id FROM {SCHEMA}.chg_obt
                    WHERE product_category IN ('{category}', '{new}')
                    GROUP BY product_id HAVING count(DISTINCT product_category) > 1) AS t"""
        ).fetchone()[0]
        by_name = conn.execute(
            f"SELECT product_category, count(*), sum(price) FROM {SCHEMA}.chg_obt"
            f" WHERE product_category IN ('{category}', '{new}') GROUP BY 1 ORDER BY 1"
        ).fetchall()
        conn.rollback()
        for copy in COPIES.values():
            conn.execute(f"DROP TABLE {copy}")
        conn.commit()
        print(
            f"  d. rename stopped halfway (only 2018 rows): {split:,} products now have two"
            f" category names in the OBT; revenue split: "
            + "; ".join(f"{n} {c:,} items {s:,}" for n, c, s in by_name)
        )


# ---------------------------------------------------------------------------------------------
# Part 5: a pre-aggregated rollup.
# ---------------------------------------------------------------------------------------------

ROLLUP_SQL = f"""
CREATE MATERIALIZED VIEW {SCHEMA}.daily_sales AS
SELECT d.full_date AS day, d.year_month, p.category, c.state AS customer_state,
       count(*) AS items,
       count(DISTINCT f.order_id) AS orders,
       count(DISTINCT f.customer_key) AS people,
       sum(f.price) AS revenue,
       sum(f.freight_value) AS freight
FROM star.fact_order_items AS f
JOIN star.dim_date AS d ON d.date_key = f.purchase_date_key
JOIN star.dim_product AS p ON p.product_key = f.product_key
JOIN star.dim_customer AS c ON c.customer_key = f.customer_key
GROUP BY 1, 2, 3, 4
"""

ROLLUP_Q1 = f"""
SELECT year_month, category, sum(revenue) AS revenue, sum(items) AS items
FROM {SCHEMA}.daily_sales
GROUP BY 1, 2 ORDER BY 1, 3 DESC, 2"""


def part_rollup(runs: int) -> None:
    """The daily summary table: size, speed, what it cannot answer, freshness."""
    print("\n=== 5. A third shape: a daily summary table (materialized view) ===")
    with connect() as conn:
        conn.execute(f"CREATE SCHEMA IF NOT EXISTS {SCHEMA}")
        conn.execute(f"DROP MATERIALIZED VIEW IF EXISTS {SCHEMA}.daily_sales")
        build_ms, _ = timed(lambda: conn.execute(ROLLUP_SQL))
        # A unique index lets REFRESH ... CONCURRENTLY work (readers are not blocked).
        conn.execute(
            f"CREATE UNIQUE INDEX daily_sales_key ON {SCHEMA}.daily_sales (day, category, customer_state)"
        )
        conn.execute(f"ANALYZE {SCHEMA}.daily_sales")
        conn.commit()
        count, size = conn.execute(
            f"SELECT (SELECT count(*) FROM {SCHEMA}.daily_sales),"
            f" pg_total_relation_size('{SCHEMA}.daily_sales')"
        ).fetchone()
        print(
            f"  {SCHEMA}.daily_sales: {count:,} rows, {mb(size)} with its index, made in {build_ms:,.0f} ms"
        )

        star_q1, obt_q1 = QUESTIONS["1. revenue per category per month"]
        same = normalize(conn.execute(ROLLUP_Q1).fetchall()) == normalize(
            conn.execute(star_q1).fetchall()
        )
        ways = {
            "star": lambda: conn.execute(star_q1, prepare=False).fetchall(),
            "OBT": lambda: conn.execute(obt_q1, prepare=False).fetchall(),
            "rollup": lambda: conn.execute(ROLLUP_Q1, prepare=False).fetchall(),
        }
        times = {w: [] for w in ways}
        for _ in range(runs):
            for w, action in ways.items():
                times[w].append(timed(action)[0])
        print(
            "  question 1 in PostgreSQL, median ms: "
            + ", ".join(f"{w} {statistics.median(t):.1f}" for w, t in times.items())
            + f"; same answer as the star: {same}"
        )
        pages = pg_pages(conn, ROLLUP_Q1)
        print(f"  the rollup's question 1 read {pages:,} pages = {mb(pages * 8192)}")

        # Additive numbers add up from the rollup; counts of different things do not.
        true_orders, true_people = conn.execute(
            "SELECT count(DISTINCT order_id), count(DISTINCT customer_key) FROM star.fact_order_items"
        ).fetchone()
        sum_orders, sum_people, sum_revenue = conn.execute(
            f"SELECT sum(orders), sum(people), sum(revenue) FROM {SCHEMA}.daily_sales"
        ).fetchone()
        star_revenue = conn.execute("SELECT sum(price) FROM star.fact_order_items").fetchone()[0]
        show(
            "Adding up the rollup's rows against the star:",
            ["measure", "sum of the rollup's rows", "star"],
            [
                ("revenue (additive)", sum_revenue, star_revenue),
                ("orders (count of different orders)", int(sum_orders), true_orders),
                ("people (count of different people)", int(sum_people), true_people),
            ],
        )
        print("  questions it cannot answer at all: by seller, by payment, by product, by hour")

        # Freshness: a new item arrives in the star; the rollup does not know until REFRESH.
        last_day = conn.execute(f"SELECT max(day) FROM {SCHEMA}.daily_sales").fetchone()[0]
        conn.execute(
            """INSERT INTO star.fact_order_items
               SELECT order_id, 99, customer_key, product_key, seller_key, order_profile_key,
                      purchase_date_key, estimated_delivery_date_key, delivered_date_key,
                      1000.00, 0
               FROM star.fact_order_items
               WHERE purchase_date_key = (SELECT max(purchase_date_key) FROM star.fact_order_items)
               ORDER BY order_id LIMIT 1"""
        )
        star_day = conn.execute(
            "SELECT sum(f.price) FROM star.fact_order_items AS f JOIN star.dim_date AS d"
            " ON d.date_key = f.purchase_date_key WHERE d.full_date = %s",
            (last_day,),
        ).fetchone()[0]
        stale = conn.execute(
            f"SELECT sum(revenue) FROM {SCHEMA}.daily_sales WHERE day = %s", (last_day,)
        ).fetchone()[0]
        refresh_ms, _ = timed(
            lambda: conn.execute(f"REFRESH MATERIALIZED VIEW {SCHEMA}.daily_sales")
        )
        fresh = conn.execute(
            f"SELECT sum(revenue) FROM {SCHEMA}.daily_sales WHERE day = %s", (last_day,)
        ).fetchone()[0]
        conn.rollback()  # the made-up item and the refresh are undone
        print(
            f"  a made-up item of 1,000.00 on {last_day}: star {star_day:,}, rollup before REFRESH"
            f" {stale:,}, after REFRESH ({refresh_ms:,.0f} ms) {fresh:,}  (rolled back)"
        )
        plain = median_ms(
            lambda: (
                conn.execute(f"REFRESH MATERIALIZED VIEW {SCHEMA}.daily_sales"),
                conn.commit(),
            ),
            3,
        )
        concurrent = median_ms(
            lambda: (
                conn.execute(f"REFRESH MATERIALIZED VIEW CONCURRENTLY {SCHEMA}.daily_sales"),
                conn.commit(),
            ),
            3,
        )
        print(
            f"  REFRESH, median of 3: plain {plain:,.0f} ms (blocks readers), CONCURRENTLY {concurrent:,.0f} ms"
        )


# ---------------------------------------------------------------------------------------------
# Part 6: one wide row per person, for machine learning.
# ---------------------------------------------------------------------------------------------

FEATURES_SQL = f"""
CREATE TABLE {SCHEMA}.customer_features AS
WITH per_person AS (
    SELECT f.customer_key,
           count(DISTINCT f.order_id) AS orders,
           count(*) AS items,
           sum(f.price) AS revenue,
           min(d.full_date) AS first_purchase,
           max(d.full_date) AS last_purchase,
           count(DISTINCT p.category) AS categories,
           mode() WITHIN GROUP (ORDER BY p.category) AS favorite_category,
           avg(f.freight_value / nullif(f.price, 0)) AS freight_share
    FROM star.fact_order_items AS f
    JOIN star.dim_date AS d ON d.date_key = f.purchase_date_key
    JOIN star.dim_product AS p ON p.product_key = f.product_key
    GROUP BY f.customer_key
)
SELECT c.state, pp.*
FROM per_person AS pp
JOIN star.dim_customer AS c USING (customer_key)
"""


def part_ml() -> None:
    """One row per person, all features as columns, made from the star."""
    print("\n=== 6. One wide row per person (the shape a machine learning model reads) ===")
    with connect() as conn:
        conn.execute(f"CREATE SCHEMA IF NOT EXISTS {SCHEMA}")
        conn.execute(f"DROP TABLE IF EXISTS {SCHEMA}.customer_features")
        ms, _ = timed(lambda: conn.execute(FEATURES_SQL))
        conn.commit()
        count, size = conn.execute(
            f"SELECT count(*), pg_total_relation_size('{SCHEMA}.customer_features')"
            f" FROM {SCHEMA}.customer_features"
        ).fetchone()
        print(f"  {SCHEMA}.customer_features: {count:,} rows, {mb(size)}, made in {ms:,.0f} ms")
        cur = conn.execute(
            f"SELECT customer_key, state, orders, items, revenue, first_purchase, last_purchase,"
            f" favorite_category FROM {SCHEMA}.customer_features ORDER BY items DESC, customer_key LIMIT 3"
        )
        show(
            "The three people with the most items:",
            [d.name for d in cur.description],
            cur.fetchall(),
        )


def main() -> None:
    """Read the options and run the parts asked for."""
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument(
        "--part",
        choices=["all", "build", "size", "speed", "change", "rollup", "ml"],
        default="all",
        help="which part to run (default: all; every part after 'build' needs its files)",
    )
    parser.add_argument("--runs", type=int, default=7, help="runs per median (default 7)")
    args = parser.parse_args()
    start = time.perf_counter()
    if args.part in ("all", "build"):
        part_build()
    if args.part in ("all", "size"):
        part_size()
    if args.part in ("all", "speed"):
        part_speed(args.runs)
    if args.part in ("all", "change"):
        part_change(max(3, args.runs // 2))
    if args.part in ("all", "rollup"):
        part_rollup(args.runs)
    if args.part in ("all", "ml"):
        part_ml()
    print(f"\nWhole run: {time.perf_counter() - start:.1f} s")


if __name__ == "__main__":
    main()
