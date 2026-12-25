"""Build one messy sheet from the shop, find the rules it repeats, and split it into third normal form.

How to run it, from the project folder (~/orbit), with the database container running:

    uv run python sql/014-keys-and-normal-forms/split_sheet.py
    uv run python sql/014-keys-and-normal-forms/split_sheet.py --runs 7   # timing runs per query

It takes about 15 seconds. It changes nothing in the database: the sheet and its parts are
TEMPORARY tables, which PostgreSQL deletes by itself when the script disconnects.

What this script does:
    1. It asks the shop's database for "the sheet": one wide row per order item (112,650 rows)
       with the order's status and date, the customer's city, the product's category in
       Portuguese and in English, the seller's city, and the price. It is what you get when
       somebody exports everything into one spreadsheet.
    2. It counts how often the sheet writes the same fact again (one seller's city, one
       category's English name).
    3. With scratch.db.normalize (the code of this iteration) it finds every rule "column A
       decides column B" that holds in the rows, and the keys the rows allow.
    4. It lists the rules that break the second and the third normal form, designs the tables
       of the third normal form, and checks in Python that they join back into the sheet.
    5. In the database it loads the sheet and the parts as temporary tables, gives each part
       its key, measures their size in MB, joins the parts back and compares with the sheet,
       counts how many rows "a seller moved to another city" must change in each, and times
       one report on the sheet (no join) and on the parts (three joins).

Words used below:
    sheet           one wide table that holds everything, as a spreadsheet would
    rule            a functional dependency "lhs -> rhs": each value of lhs comes with one
                    value of rhs (seller_id -> seller_city)
    key             a column set whose values are different in every row
    normal form     a level of tidiness of a table design (first, second, third)
    temporary table a table that lives only as long as the connection that made it
    IS NOT DISTINCT FROM   "equal, counting two NULLs as equal" ('NULL: the value that is not
                    there'); the plain "=" would lose the rows whose category is NULL
    median          the middle value of the sorted timings: one slow run does not move it
    psycopg         the Python library that talks to PostgreSQL; sql.Identifier puts a table
                    or column name into SQL safely, in double quotes
"""

import argparse
import statistics
import time
from collections import Counter

from psycopg import sql

from orbit.data.shop_db import connect
from scratch.db.normalize import (
    Dependency,
    Table,
    candidate_keys,
    conflicts,
    find_dependencies,
    find_keys,
    is_lossless,
    second_nf_violations,
    split,
    synthesize_3nf,
    third_nf_violations,
)

# Step 1: the sheet. Five tables of the shop joined into one row per order item. The LEFT
# JOIN keeps the products whose category has no English name (and the ones with no category).
SHEET_QUERY = """
SELECT i.order_id, i.order_item_id,
       o.order_status, o.order_purchase_timestamp,
       c.customer_city, c.customer_state,
       i.product_id, p.product_category_name, t.product_category_name_english,
       i.seller_id, s.seller_city, s.seller_state,
       i.price
FROM order_items i
JOIN orders o USING (order_id)
JOIN customers c USING (customer_id)
JOIN products p USING (product_id)
JOIN sellers s USING (seller_id)
LEFT JOIN category_translation t USING (product_category_name)
"""

# Names for the tables the design produces, found by their key.
TABLE_NAMES = {
    ("order_id", "order_item_id"): "part_order_items",
    ("order_id",): "part_orders",
    ("product_id",): "part_products",
    ("product_category_name",): "part_categories",
    ("seller_id",): "part_sellers",
}

# One report, written twice: "revenue by customer state and English category".
REPORT_ON_SHEET = """
SELECT customer_state, product_category_name_english, sum(price)
FROM sheet GROUP BY 1, 2
"""
REPORT_ON_PARTS = """
SELECT o.customer_state, c.product_category_name_english, sum(i.price)
FROM part_order_items i
JOIN part_orders o ON o.order_id = i.order_id
JOIN part_products p ON p.product_id = i.product_id
LEFT JOIN part_categories c ON c.product_category_name = p.product_category_name
GROUP BY 1, 2
"""


def read_sheet(conn) -> tuple[list[str], list[dict]]:
    """Run SHEET_QUERY and return (the column names, the rows as dictionaries)."""
    cur = conn.execute(SHEET_QUERY)
    columns = [d.name for d in cur.description]
    return columns, [dict(zip(columns, values)) for values in cur.fetchall()]


def accepted_rules(found: list[Dependency], key: tuple, columns: list[str]) -> list[Dependency]:
    """The rules we keep: the ones found in the data, plus "the key decides every column".

    In:  the rules find_dependencies() found (one column on the left), the key of the sheet,
         and its columns.
    Out: the rules to design with. The rules with one column on the left cannot say what
         decides product_id or price: only the whole key (order_id, order_item_id) does.
    """
    from_key = [Dependency(key, column) for column in columns if column not in key]
    return [*found, *from_key]


def table_name(table: Table) -> str:
    """The name of a designed table, from TABLE_NAMES, or one made from its key."""
    return TABLE_NAMES.get(table.key, "part_" + "_".join(table.key))


def load_into_database(conn, columns: list[str], tables: list[Table]) -> None:
    """Create the sheet and its parts as temporary tables, and give each part its key.

    The database makes the parts itself, with SELECT DISTINCT, so that it is an independent
    check of our Python code. UNIQUE NULLS NOT DISTINCT is a key that allows one NULL: the
    categories part has one row for "no category", which a PRIMARY KEY would refuse.
    """
    conn.execute("DROP TABLE IF EXISTS sheet")
    conn.execute(sql.SQL("CREATE TEMPORARY TABLE sheet AS {}").format(sql.SQL(SHEET_QUERY)))
    conn.execute("ALTER TABLE sheet ADD PRIMARY KEY (order_id, order_item_id)")
    for table in tables:
        name = sql.Identifier(table_name(table))
        conn.execute(sql.SQL("DROP TABLE IF EXISTS {}").format(name))
        conn.execute(
            sql.SQL("CREATE TEMPORARY TABLE {} AS SELECT DISTINCT {} FROM sheet").format(
                name, sql.SQL(", ").join(map(sql.Identifier, table.columns))
            )
        )
        conn.execute(
            sql.SQL("ALTER TABLE {} ADD UNIQUE NULLS NOT DISTINCT ({})").format(
                name, sql.SQL(", ").join(map(sql.Identifier, table.key))
            )
        )
        conn.execute(sql.SQL("ANALYZE {}").format(name))
    conn.execute("ANALYZE sheet")


def columns_with_nulls(conn, columns: list[str]) -> set[str]:
    """The columns of the temporary table sheet that hold at least one NULL."""
    found = conn.execute(
        sql.SQL("SELECT {} FROM sheet").format(
            sql.SQL(", ").join(
                sql.SQL("bool_or({} IS NULL)").format(sql.Identifier(c)) for c in columns
            )
        )
    ).fetchone()
    return {column for column, has_null in zip(columns, found) if has_null}


def join_back_query(
    columns: list[str], tables: list[Table], nullable: set[str] = frozenset()
) -> sql.Composed:
    """Write the SQL that joins the parts back into the sheet's columns.

    Each part is joined on the columns it shares with the parts before it. A column that holds
    NULLs (`nullable`) is compared with IS NOT DISTINCT FROM, so that a NULL category still
    finds its partner; every other column with "=", because PostgreSQL can only use its fast
    hash join with "=" (with IS NOT DISTINCT FROM everywhere, the join ran for minutes). The
    first part is the one with the sheet's key; each next part shares a column with what is
    joined so far.
    """
    owner: dict[str, str] = {}  # column -> the alias of the first part that has it
    waiting = list(enumerate(tables))
    i, first = waiting.pop(0)
    from_clause = sql.SQL("{} t{}").format(sql.Identifier(table_name(first)), sql.SQL(str(i)))
    owner.update({column: f"t{i}" for column in first.columns})
    while waiting:
        pos = next(p for p, (_, t) in enumerate(waiting) if set(t.columns) & set(owner))
        i, table = waiting.pop(pos)
        shared = [column for column in table.columns if column in owner]
        condition = sql.SQL(" AND ").join(
            sql.SQL("t{}.{} {} {}.{}").format(
                sql.SQL(str(i)),
                sql.Identifier(column),
                sql.SQL("IS NOT DISTINCT FROM" if column in nullable else "="),
                sql.Identifier(owner[column]),
                sql.Identifier(column),
            )
            for column in shared
        )
        from_clause = sql.SQL("{} JOIN {} t{} ON {}").format(
            from_clause, sql.Identifier(table_name(table)), sql.SQL(str(i)), condition
        )
        owner.update({column: f"t{i}" for column in table.columns if column not in owner})
    select = sql.SQL(", ").join(
        sql.SQL("{}.{}").format(sql.Identifier(owner[column]), sql.Identifier(column))
        for column in columns
    )
    return sql.SQL("SELECT {} FROM {}").format(select, from_clause)


def compare_in_database(conn, columns: list[str], tables: list[Table]) -> tuple[int, int, int]:
    """Join the parts back in the database and compare with the sheet.

    Out: (rows joined back, rows of the sheet missing from the join, rows of the join that are
         not in the sheet). A lossless split gives (112650, 0, 0). EXCEPT ALL keeps repeats,
         so a row that came back twice would be counted too.
    """
    back = join_back_query(columns, tables, columns_with_nulls(conn, columns))
    cols = sql.SQL(", ").join(map(sql.Identifier, columns))
    joined = conn.execute(sql.SQL("SELECT count(*) FROM ({}) b").format(back)).fetchone()[0]
    missing = conn.execute(
        sql.SQL("SELECT count(*) FROM (SELECT {} FROM sheet EXCEPT ALL {}) x").format(cols, back)
    ).fetchone()[0]
    invented = conn.execute(
        sql.SQL("SELECT count(*) FROM ({} EXCEPT ALL SELECT {} FROM sheet) x").format(back, cols)
    ).fetchone()[0]
    return joined, missing, invented


def size_mb(conn, table: str) -> tuple[float, float]:
    """The size of a table on disk, in MB (1 MB = 1,000,000 bytes).

    Out: (the rows, the indexes). pg_table_size counts the table's pages; pg_indexes_size the
    pages of its indexes (here, the one index behind each key).
    """
    rows, indexes = conn.execute(
        "SELECT pg_table_size(%s), pg_indexes_size(%s)", (table, table)
    ).fetchone()
    return rows / 1_000_000, indexes / 1_000_000


def median_ms(conn, query: str, runs: int) -> float:
    """Run a query once to warm up, then `runs` times, and return the median time in ms."""
    conn.execute(query).fetchall()
    times = []
    for _ in range(runs):
        start = time.perf_counter()
        conn.execute(query).fetchall()
        times.append((time.perf_counter() - start) * 1000)
    return statistics.median(times)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--runs", type=int, default=7, help="timing runs per query")
    args = parser.parse_args()

    # statement_timeout: PostgreSQL stops any single query after 120 seconds, a safety net.
    with connect(options="-c statement_timeout=120s") as conn:
        # Step 1: the sheet, in Python.
        columns, rows = read_sheet(conn)
        print(f"The sheet: {len(rows):,} rows x {len(columns)} columns\n")

        # Step 2: how often the same fact is written again.
        sellers = Counter(row["seller_id"] for row in rows)
        top_seller, top_rows = sellers.most_common(1)[0]
        categories = {row["product_category_name"] for row in rows}
        print("Repeats:")
        print(
            f"  seller_city is written {len(rows):,} times for {len(sellers):,} sellers"
            f" ({len(rows) / len(sellers):.1f} times per seller on average)"
        )
        print(f"  the busiest seller, {top_seller[:8]}..., has its city on {top_rows:,} rows")
        print(
            f"  product_category_name_english is written {len(rows):,} times"
            f" for {len(categories)} categories (NULL counted as one)"
        )
        once = sum(1 for n in sellers.values() if n == 1)
        print(f"  {once:,} sellers appear on exactly one row: delete it, and their city is gone\n")

        # Step 3: the rules and keys that hold in the rows.
        start = time.perf_counter()
        found = find_dependencies(rows, columns, max_lhs=1)
        seconds = time.perf_counter() - start
        print(f"Rules with one column on the left that hold in the rows ({seconds:.1f} s):")
        for dep in found:
            print(f"  {dep}")
        start = time.perf_counter()
        keys = find_keys(rows, columns, max_size=2)
        seconds = time.perf_counter() - start
        print(f"Keys of at most 2 columns that the rows allow ({seconds:.1f} s): {keys}")
        for lhs, rhs in [("customer_city", "customer_state"), ("seller_city", "seller_state")]:
            bad = conflicts(rows, [lhs], rhs)
            example = max(bad.items(), key=lambda kv: len(kv[1]))
            print(
                f"  {lhs} -> {rhs} does NOT hold: {len(bad)} names are in several states,"
                f" e.g. {example[0][0]!r} in {sorted(example[1])}"
            )

        # Step 4: the normal forms, and the design.
        rules = accepted_rules(found, keys[0], columns)
        print(f"\nCandidate keys from the rules: {candidate_keys(columns, rules)}")
        partial = second_nf_violations(columns, rules)
        transitive = [d for d in third_nf_violations(columns, rules) if d not in partial]
        print("Break the second normal form (decided by a part of the key):")
        print("  " + ", ".join(map(str, partial)))
        print("Break the third normal form (decided through a column that is not a key):")
        print("  " + ", ".join(map(str, transitive)))
        tables = synthesize_3nf(columns, rules)
        parts = split(rows, tables)
        cells_before = len(rows) * len(columns)
        cells_after = sum(len(part) * len(t.columns) for part, t in zip(parts, tables))
        print("\nThe tables of the third normal form (key in brackets):")
        for table, part in zip(tables, parts):
            others = [c for c in table.columns if c not in table.key]
            print(
                f"  {table_name(table):18} ({', '.join(table.key)}) {', '.join(others)}"
                f"   {len(part):,} rows"
            )
        print(f"Values stored: {cells_before:,} in the sheet, {cells_after:,} in the parts")
        start = time.perf_counter()
        print(f"Joined back in Python, the same rows: {is_lossless(rows, tables)}", end="")
        print(f" ({time.perf_counter() - start:.1f} s)")

        # Step 5: the same in the database.
        load_into_database(conn, columns, tables)
        joined, missing, invented = compare_in_database(conn, columns, tables)
        print("\nIn PostgreSQL (temporary tables, keys checked by the database):")
        print(f"  joined back: {joined:,} rows; missing: {missing}; invented: {invented}")
        print("  size on disk, MB:        rows   index   total")
        sizes = {"sheet": size_mb(conn, "sheet")}
        sizes.update({table_name(t): size_mb(conn, table_name(t)) for t in tables})
        for name, (data, index) in sizes.items():
            print(f"    {name:20} {data:6.1f}  {index:6.1f}  {data + index:6.1f}")
        data = sum(d for name, (d, _) in sizes.items() if name != "sheet")
        index = sum(i for name, (_, i) in sizes.items() if name != "sheet")
        print(f"    {'all the parts':20} {data:6.1f}  {index:6.1f}  {data + index:6.1f}")
        # "The busiest seller moved to Campinas": count the rows each design must change.
        # Inside a transaction that is rolled back, so nothing stays changed.
        with conn.transaction(force_rollback=True):
            on_sheet = conn.execute(
                "UPDATE sheet SET seller_city = 'campinas' WHERE seller_id = %s", (top_seller,)
            ).rowcount
            on_parts = conn.execute(
                "UPDATE part_sellers SET seller_city = 'campinas' WHERE seller_id = %s",
                (top_seller,),
            ).rowcount
        print(f"  'the busiest seller moved': {on_sheet:,} rows to change in the sheet,", end="")
        print(f" {on_parts} in part_sellers")
        sheet_ms = median_ms(conn, REPORT_ON_SHEET, args.runs)
        parts_ms = median_ms(conn, REPORT_ON_PARTS, args.runs)
        print(
            f"  revenue by customer state and category (median of {args.runs}):"
            f" sheet {sheet_ms:.1f} ms, parts with three joins {parts_ms:.1f} ms"
        )


if __name__ == "__main__":
    main()
