"""The NULL report: how many values are missing in every column of the shop's tables.

How to run it, from the project folder (~/orbit), with the database container running:

    uv run python -m orbit.data.nulls

What this script does:
    1. For every table of the shop it finds the columns that MAY be empty, that is, the
       columns without the rule NOT NULL (a column with NOT NULL can never be empty, so there
       is nothing to count).
    2. It writes one SQL query per table that counts, in a single pass over the table, the
       rows and the missing values of each of those columns.
    3. It runs the nine queries and prints every column that has missing values, with how
       many and what share of the rows that is.

Why the shop needs it: every query that filters, counts, averages or joins on a column with
missing values can quietly give a wrong answer (iteration 'NULL: the value that is not there'
shows how). Before you trust a column, look at how empty it is. The model that predicts late
orders, later in the course, starts from this report: 2,965 orders have no delivery date.

Words used below:
    NULL            the database's mark for "no value here": not zero, not an empty text,
                    but "unknown" or "does not exist (yet)"
    count(*)        counts rows, whatever they hold
    count(column)   counts only the rows where that column is NOT NULL; so
                    count(*) - count(column) is the number of NULLs in the column
    query           a question to the database, written in SQL
    connection      an open line to the database, through which queries are sent
"""

from dataclasses import dataclass

from orbit.data.shop_db import SHOP_TABLES, Table


@dataclass(frozen=True)
class NullCount:
    """The result for one column: in `table`, `column` is NULL in `nulls` of `rows` rows."""

    table: str
    column: str
    nulls: int
    rows: int

    @property
    def share(self) -> float:
        """The NULLs as a share of the rows, from 0.0 (none) to 1.0 (all); 0.0 for no rows."""
        return self.nulls / self.rows if self.rows else 0.0


def nullable_columns(table: Table) -> list[str]:
    """The names of the columns of `table` that may hold NULL (those without NOT NULL).

    In:  a Table from SHOP_TABLES.
    Out: a list of column names, in the table's order; empty if every column is NOT NULL.
    """
    return [column.name for column in table.columns if not column.not_null]


def null_count_sql(table: Table) -> str | None:
    """Write ONE query that counts the rows and the NULLs of every nullable column of `table`.

    In:  a Table.
    Out: the query as text, or None when the table has no nullable column. For products:
         SELECT count(*) AS row_count,
                count(*) - count(product_category_name) AS product_category_name,
                ...
         FROM products;
    One query per table, so the database reads each table once, not once per column.
    """
    columns = nullable_columns(table)
    if not columns:
        return None
    parts = ["count(*) AS row_count"]
    # count(column) skips NULLs, so the difference from count(*) is exactly the NULLs.
    parts += [f"count(*) - count({name}) AS {name}" for name in columns]
    return "SELECT " + ",\n       ".join(parts) + f"\nFROM {table.name};"


def null_report(conn, tables: tuple[Table, ...] = SHOP_TABLES) -> list[NullCount]:
    """Count the NULLs of every nullable column of `tables`, through the connection `conn`.

    In:  an open connection (psycopg for PostgreSQL; the tests pass Python's sqlite3, which
         has the same conn.execute(...).fetchone()), and the tables to look at.
    Out: one NullCount per nullable column, including the columns with 0 NULLs.
    """
    report = []
    for table in tables:
        sql = null_count_sql(table)
        if sql is None:  # every column is NOT NULL: nothing can be missing
            continue
        # One row comes back: the row count first, then one NULL count per column.
        row_count, *counts = conn.execute(sql).fetchone()
        for name, nulls in zip(nullable_columns(table), counts, strict=True):
            report.append(NullCount(table.name, name, int(nulls), int(row_count)))
    return report


def format_report(report: list[NullCount]) -> str:
    """Turn the report into lines of text: the columns with NULLs, most first in each table.

    Columns that may be empty but never are get one summary line at the end, because they
    matter too: today they are full, but nothing stops tomorrow's data from leaving them empty.
    """
    lines = [f"{'table':<15} {'column':<32} {'NULLs':>9} {'of rows':>10} {'share':>7}"]
    with_nulls = [r for r in report if r.nulls]
    # sorted by table (in the order of the report) and then by the number of NULLs, largest first
    tables = list(dict.fromkeys(r.table for r in report))
    with_nulls.sort(key=lambda r: (tables.index(r.table), -r.nulls))
    for r in with_nulls:
        lines.append(f"{r.table:<15} {r.column:<32} {r.nulls:>9,} {r.rows:>10,} {r.share:>7.2%}")
    never = [f"{r.table}.{r.column}" for r in report if not r.nulls]
    lines.append(f"\nMay be empty, but no NULL today ({len(never)}): {', '.join(never) or '-'}")
    return "\n".join(lines)


def main() -> None:
    """Connect to the shop's database, count the NULLs, print the report."""
    from orbit.data.shop_db import connect  # needs psycopg and a running database

    with connect() as conn:
        print(format_report(null_report(conn)))


if __name__ == "__main__":
    main()
