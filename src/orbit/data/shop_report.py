"""The shop in numbers: Orbit's first report, five questions answered in SQL.

How to run it, from the project folder (~/orbit), with the database container running and
the shop loaded ('Meet the data: load the shop into Postgres'):

    uv run python -m orbit.data.shop_report            # all five questions
    uv run python -m orbit.data.shop_report --sql      # also print the SQL of each question

What this script does:
    1. It connects to the shop's database with connect() from shop_db.py.
    2. For each of the five questions in REPORT, it sends the question's SQL query to the
       database, measures how long the answer took, and receives the rows of the answer.
    3. It prints each answer as a small table, with the question in plain words above it.

Every query uses only one table (combining tables is the subject of 'Joins and their
traps'), and together they use every part of a query that this iteration teaches: SELECT,
WHERE, GROUP BY, HAVING, ORDER BY and LIMIT.

Words used below:
    query           a question to the database, written in SQL (Structured Query Language)
    SELECT          the part of a query that says which columns the answer has
    FROM            the part that names the table the rows come from
    WHERE           keeps only the rows that pass a test, BEFORE they are grouped
    GROUP BY        puts the rows with the same value into one group; the answer then has one
                    row per group
    HAVING          keeps only the groups that pass a test, AFTER grouping
    ORDER BY        sorts the rows of the answer; without it the order is not guaranteed
    LIMIT           keeps only the first N rows of the answer
    aggregate       a function that turns many rows into one value: count(), sum(), avg(),
    function        min(), max()
    cursor          the object psycopg (the Python library that talks to PostgreSQL) gives
                    back for a query: it holds the column names and the rows of the answer
    Decimal         Python's exact decimal number; PostgreSQL's numeric values (money) arrive
                    as Decimal, so no cent is lost
"""

import argparse
import time
from dataclasses import dataclass
from decimal import Decimal

from orbit.data.shop_db import connect


@dataclass(frozen=True)
class ReportQuery:
    """One question of the report: a short title, the question in plain words, and its SQL."""

    title: str
    question: str
    sql: str


# The five questions. Each SQL text is written in the order in which we TYPE a query
# (SELECT, FROM, WHERE, GROUP BY, HAVING, ORDER BY, LIMIT). The database RUNS the parts in
# another order: FROM, WHERE, GROUP BY, HAVING, SELECT, ORDER BY, LIMIT. The comments say
# what each part does in that second order.
REPORT = (
    ReportQuery(
        title="Orders by status",
        question="How many orders are in each status (delivered, shipped, canceled ...)?",
        sql="""
SELECT order_status,
       count(*) AS orders            -- count(*): the number of rows in each group
FROM orders                          -- 1. take every row of orders
GROUP BY order_status                -- 2. one group per status
ORDER BY orders DESC, order_status   -- 3. biggest group first; the name breaks ties
""",
    ),
    ReportQuery(
        title="Items, orders and money",
        question="How many items were sold, in how many orders, and for how much?",
        sql="""
SELECT count(*) AS items,                             -- every row is one item
       count(DISTINCT order_id) AS orders_with_items, -- DISTINCT: count each order once
       sum(price) AS revenue,                         -- the price of all items, in reais
       sum(freight_value) AS delivery_paid,           -- what the customers paid for delivery
       round(avg(price), 2) AS average_price,         -- round(x, 2): two digits after the point
       -- count() gives whole numbers, and a whole number divided by a whole number drops
       -- the part after the point (112650 / 98666 = 1). ::numeric turns the first count
       -- into an exact decimal number first, so the division keeps it (1.14).
       round(count(*)::numeric / count(DISTINCT order_id), 2) AS items_per_order
FROM order_items                                      -- no GROUP BY: the whole table is
                                                      -- one group, so the answer is one row
""",
    ),
    ReportQuery(
        title="States with at least 1,000 customers",
        question="In which states do at least 1,000 different people buy from the shop?",
        sql="""
SELECT customer_state AS state,
       count(DISTINCT customer_unique_id) AS people,  -- customer_unique_id is the person
       count(*) AS orders                             -- customer_id is new for every order,
                                                      -- so rows of customers = orders
FROM customers
GROUP BY customer_state                               -- one group per state (27 of them)
HAVING count(DISTINCT customer_unique_id) >= 1000     -- keep the groups with 1,000 people
                                                      -- or more: a test on a GROUP, so it
                                                      -- must be HAVING, not WHERE
ORDER BY people DESC, state
""",
    ),
    ReportQuery(
        title="Payments by type",
        question="How do customers pay, how much, and how big is one monthly instalment?",
        sql="""
SELECT payment_type,
       count(*) AS payments,
       sum(payment_value) AS total_value,
       round(avg(payment_value), 2) AS average_value,
       -- A card payment can be split into monthly instalments. Two payments say 0
       -- instalments, and dividing by 0 is an error that stops the whole query.
       -- NULLIF(x, 0) gives "no value" (NULL) when x is 0, and x otherwise; a division by
       -- NULL gives NULL, and avg() skips NULLs. So the two odd rows are left out.
       round(avg(payment_value / NULLIF(payment_installments, 0)), 2) AS average_instalment
FROM order_payments
WHERE payment_type <> 'not_defined'   -- <> means "is not": drop 3 payments of unknown
                                      -- type; a test on single ROWS, so it is WHERE
GROUP BY payment_type
ORDER BY total_value DESC, payment_type
""",
    ),
    ReportQuery(
        title="Sellers with the highest average price",
        question="Which 10 sellers sell the most expensive items, among those with 100+ items?",
        sql="""
SELECT seller_id,
       count(*) AS items,
       round(avg(price), 2) AS average_price,
       sum(price) AS revenue
FROM order_items
GROUP BY seller_id                       -- one group per seller (3,095 of them)
HAVING count(*) >= 100                   -- without this, sellers with ONE expensive item
                                         -- win (6,729.00 reais); 239 sellers stay
ORDER BY average_price DESC, seller_id   -- most expensive first; the id breaks ties, so
                                         -- the top 10 is the same on every run
LIMIT 10                                 -- keep the first 10 rows, AFTER sorting
""",
    ),
)


def run_query(conn, sql: str) -> tuple[list[str], list[tuple]]:
    """Send one SQL query to the database and return the answer.

    In:  conn, an open connection (from connect()); sql, the text of one query.
    Out: the column names of the answer, and its rows (each row is a tuple of values).
    """
    cursor = conn.execute(sql)
    # cursor.description describes the columns of the answer; .name is each column's name,
    # as SELECT wrote it (the name after AS, or the function's name, such as "count").
    columns = [column.name for column in cursor.description]
    return columns, cursor.fetchall()  # fetchall(): receive every row of the answer


def format_value(value) -> str:
    """Write one value for the table: whole numbers with commas (99,441), money as 1,234.56.

    In:  a value from the database (int, Decimal, text, or None for NULL).
    Out: its text for the printed table. None becomes "NULL", as psql shows it.
    """
    if value is None:
        return "NULL"
    if isinstance(value, bool):  # True/False are also ints in Python: print them as words
        return str(value)
    if isinstance(value, int):
        return f"{value:,}"
    if isinstance(value, Decimal):
        # Keep the digits after the point that the database sent (2 for money).
        places = max(0, -value.as_tuple().exponent)
        return f"{value:,.{places}f}"
    return str(value)


def format_table(columns: list[str], rows: list[tuple]) -> str:
    """Draw an answer as a text table with a header line, like psql does.

    In:  the column names and the rows from run_query().
    Out: the table as one string. Numbers are aligned to the right, text to the left.
    """
    cells = [[format_value(value) for value in row] for row in rows]
    # The width of each column: its longest cell, or its name if that is longer.
    widths = [max([len(name)] + [len(row[i]) for row in cells]) for i, name in enumerate(columns)]
    # A column is numeric if its first row holds a number (all rows of a column have the
    # same type in SQL, so the first row decides).
    numeric = [
        bool(rows) and isinstance(rows[0][i], int | Decimal) and not isinstance(rows[0][i], bool)
        for i in range(len(columns))
    ]

    def line(values: list[str]) -> str:
        parts = [
            value.rjust(width) if is_number else value.ljust(width)
            for value, width, is_number in zip(values, widths, numeric)
        ]
        return " | ".join(parts).rstrip()

    header = line(list(columns))
    rule = "-+-".join("-" * width for width in widths)
    return "\n".join([header, rule] + [line(row) for row in cells])


def print_report(conn, show_sql: bool = False) -> None:
    """Run the five questions of REPORT and print each answer with its time.

    In:  conn, an open connection; show_sql, True to print each query before its answer.
    Out: nothing; everything is printed.
    """
    for number, query in enumerate(REPORT, start=1):
        start = time.perf_counter()  # a precise clock, in seconds
        columns, rows = run_query(conn, query.sql)
        milliseconds = (time.perf_counter() - start) * 1000
        print(f"{number}. {query.title} ({milliseconds:.0f} ms)")
        print(f"   {query.question}")
        if show_sql:
            print(query.sql)
        print(format_table(columns, rows))
        print()


def main() -> None:
    """Read the options from the command line, connect, and print the report."""
    parser = argparse.ArgumentParser(description="Print the shop in numbers.")
    parser.add_argument("--sql", action="store_true", help="print the SQL of each question")
    args = parser.parse_args()
    with connect() as conn:  # step 1; the connection closes at the end of the block
        print_report(conn, show_sql=args.sql)  # steps 2 and 3


if __name__ == "__main__":
    main()
