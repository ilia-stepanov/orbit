"""Check a join key before you join: does each key value name one row, or many?

A join repeats a row once for every partner it finds. If the table on the side you think of
as "one row per key" in fact has several rows for some keys, every row on the other side is
repeated, and every sum over it grows. This file asks the database how many rows each key
value has, so you know before joining.

How to run it, from the project folder (~/orbit), with the database running:

    uv run python -m orbit.data.join_check                          # the shop's usual keys
    uv run python -m orbit.data.join_check order_payments order_id  # one table and its key
    uv run python -m orbit.data.join_check order_items order_id order_item_id  # a key of two columns

From other code:

    from orbit.data.join_check import key_report, require_unique
    with connect() as conn:
        require_unique(conn, "customers", ["customer_id"])   # raises FanOutError if not unique

What this script does:
    1. It builds one SQL query that groups the table by the key and counts the rows of every
       key value.
    2. It sends the query and reads back four numbers: the rows of the table, the different
       key values, how many of them have more than one row, and the most rows for one value.
    3. It prints them, and says whether a join to this table on this key can repeat rows.

Words used below:
    join            combining the rows of two tables by a rule (ON a.key = b.key)
    join key        the columns compared in that rule, such as order_id
    fan-out         one row meeting several partner rows in a join, so it is repeated
    grain           what one row stands for: one order, one item, one payment
    unique          every key value appears in exactly one row
    GROUP BY        SQL that makes one group per key value, so count(*) counts each group
    identifier      the name of a table or a column inside SQL. psycopg's sql.Identifier puts
                    it in double quotes, so that a strange name cannot change the query
    psycopg         the Python library that talks to PostgreSQL
"""

import argparse
from collections.abc import Sequence
from dataclasses import dataclass

from psycopg import sql

# The keys that the shop's joins use most, as (table, key columns). Running the script
# without arguments checks all of them, and shows which tables are "one" and which "many".
SHOP_JOIN_KEYS: list[tuple[str, tuple[str, ...]]] = [
    ("customers", ("customer_id",)),
    ("customers", ("customer_unique_id",)),
    ("orders", ("order_id",)),
    ("orders", ("customer_id",)),
    ("order_items", ("order_id",)),
    ("order_items", ("order_id", "order_item_id")),
    ("order_payments", ("order_id",)),
    ("order_reviews", ("order_id",)),
    ("products", ("product_id",)),
    ("geolocation", ("geolocation_zip_code_prefix",)),
]


class FanOutError(Exception):
    """Raised by require_unique() when a key that should be unique has repeated values."""


@dataclass(frozen=True)
class KeyReport:
    """What the database said about one key of one table.

    rows              the rows of the table
    keys              the different values of the key
    repeated_keys     how many of those values appear in more than one row
    max_rows_per_key  the most rows that one key value has: in a join to this table, one
                      row of the other side can be repeated up to this many times
    """

    table: str
    columns: tuple[str, ...]
    rows: int
    keys: int
    repeated_keys: int
    max_rows_per_key: int

    @property
    def is_unique(self) -> bool:
        """True if every key value has exactly one row: a join to this table repeats nothing."""
        return self.repeated_keys == 0

    def describe(self) -> str:
        """One line of plain text about the key, such as the script prints it."""
        name = f"{self.table}({', '.join(self.columns)})"
        if self.is_unique:
            return f"{name}: unique, {self.rows:,} rows. Safe as the 'one' side of a join."
        return (
            f"{name}: NOT unique. {self.rows:,} rows, {self.keys:,} key values, "
            f"{self.repeated_keys:,} of them in more than one row (up to {self.max_rows_per_key:,}). "
            f"A join to it repeats rows of the other side."
        )


def key_report_sql(table: str, columns: Sequence[str]) -> sql.Composed:
    """Build the query that counts the rows of every key value.

    In:  the table's name and the names of its key columns, for example
         ("order_items", ["order_id", "order_item_id"]).
    Out: a psycopg SQL object, ready to send. The names go in as identifiers (in double
         quotes), never pasted in as text, so a name cannot smuggle in other SQL.

    The query, for order_payments and order_id:

        SELECT coalesce(sum(n), 0), count(*), count(*) FILTER (WHERE n > 1), coalesce(max(n), 0)
        FROM (SELECT count(*) AS n FROM "order_payments" GROUP BY "order_id") AS per_key

    The inner query (in brackets, a subquery) makes one row per key value, with n = how
    many rows of the table have that value. The outer query sums them up:
      sum(n)                       all the rows of the table
      count(*)                     the number of key values (one row each)
      count(*) FILTER (WHERE n>1)  only the key values with more than one row
      max(n)                       the most rows for one key value
    coalesce(x, 0) gives 0 instead of NULL ("no value") when the table is empty.
    A NULL in a key column forms one group of its own here; in a join, NULL matches nothing
    ('NULL: the value that is not there' explains why).
    """
    if not columns:
        raise ValueError("A key needs at least one column.")
    return sql.SQL(
        "SELECT coalesce(sum(n), 0), count(*), count(*) FILTER (WHERE n > 1), "
        "coalesce(max(n), 0) "
        "FROM (SELECT count(*) AS n FROM {table} GROUP BY {columns}) AS per_key"
    ).format(
        table=sql.Identifier(table),
        columns=sql.SQL(", ").join(sql.Identifier(c) for c in columns),
    )


def key_report(conn, table: str, columns: Sequence[str]) -> KeyReport:
    """Ask the database about one key of one table.

    In:  an open connection (from orbit.data.shop_db.connect()), the table, the key columns.
    Out: a KeyReport with the four numbers.
    """
    rows, keys, repeated, max_rows = conn.execute(key_report_sql(table, columns)).fetchone()
    # sum() over whole numbers comes back as Decimal (an exact decimal number); int() makes
    # all four plain Python whole numbers.
    return KeyReport(
        table=table,
        columns=tuple(columns),
        rows=int(rows),
        keys=int(keys),
        repeated_keys=int(repeated),
        max_rows_per_key=int(max_rows),
    )


def require_unique(conn, table: str, columns: Sequence[str]) -> KeyReport:
    """Stop with an error if the key is not unique; use it before a join that must not repeat.

    In:  the same as key_report().
    Out: the KeyReport, if the key is unique. Otherwise it raises FanOutError, whose message
         says how many key values repeat.
    """
    report = key_report(conn, table, columns)
    if not report.is_unique:
        raise FanOutError(report.describe())
    return report


def main() -> None:
    """Read the command line, check the keys, print one line for each."""
    # Step 1: the command line. No arguments: check the shop's usual join keys.
    parser = argparse.ArgumentParser(description="Check whether a join key is unique.")
    parser.add_argument("table", nargs="?", help="the table, such as order_payments")
    parser.add_argument("columns", nargs="*", help="the key columns, such as order_id")
    args = parser.parse_args()
    if args.table and not args.columns:
        parser.error("give the key columns after the table")
    checks = [(args.table, tuple(args.columns))] if args.table else SHOP_JOIN_KEYS

    # Step 2: connect (the password comes from .env) and ask about every key.
    # Imported here, so that the tests of this file need no settings file.
    from orbit.data.shop_db import connect

    with connect() as conn:
        for table, columns in checks:
            # Step 3: one line per key.
            print(key_report(conn, table, columns).describe())


if __name__ == "__main__":
    main()
