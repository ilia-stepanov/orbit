"""The shop's database: its tables, and the loader that fills them with the Olist orders.

How to run it, from the project folder (~/orbit), with the database container running
(`docker compose -f infra/docker-compose.yml up -d`):

    uv run python -m orbit.data.shop_db               # download if needed, then load
    uv run python -m orbit.data.shop_db --print-sql   # only print the CREATE TABLE commands

What this script does:
    1. It makes sure the nine CSV files are on disk (olist.py downloads and unpacks them).
    2. It checks that the first line of every CSV file names exactly the columns of its table.
    3. It connects to PostgreSQL with the user and password from the file .env.
    4. In ONE transaction (all or nothing) it deletes the shop's nine tables if they exist,
       creates them again with their primary and foreign keys, and copies every CSV file into
       its table with COPY, the fastest way to load a file into PostgreSQL.
    5. It checks that every table has as many rows as its CSV file has records.
    6. It commits (saves) the transaction, updates the statistics the database keeps about its
       tables, and prints the rows, the time and the size on disk of every table.

Because step 4 deletes and creates the tables inside one transaction, you can run the script
twice, or ten times: the result is the same nine full tables. If anything fails halfway, the
database throws the whole transaction away and keeps what it had before. The price: anything
you built on these tables yourself (an index, a view) is deleted with them and must be made
again.

Words used below:
    database        a program that stores data in tables and answers questions about it;
                    ours is PostgreSQL ("Postgres"), running in a container
    table           data in rows and columns, like a sheet in a spreadsheet; every column has
                    a name and a type (text, number, date and time)
    row / column    one record (one order) / one kind of value (the order's status)
    primary key     the column, or columns, whose value is different in every row, so that it
                    names exactly one row: order_id in orders
    foreign key     a column whose values must exist as the primary key of another table:
                    every customer_id in orders must be a customer_id in customers
    NULL            the database's mark for "no value here", such as a delivery date of an
                    order that has not arrived yet
    transaction     a group of changes that the database makes all together or not at all
    commit          the end of a transaction: from now on the changes are saved and visible
    COPY            PostgreSQL's command for loading a whole file into a table in one go
    psycopg         the Python library that talks to PostgreSQL
"""

import argparse
import csv
import os
import time
from dataclasses import dataclass, field
from pathlib import Path

from orbit.data import olist

# The project folder (~/orbit) and its file of secrets.
PROJECT = Path(__file__).resolve().parents[3]
ENV_FILE = PROJECT / ".env"


# ---------------------------------------------------------------------------------------------
# The tables, written as data. From these few lines the script writes the SQL (the language of
# databases) that creates each table, and the tests compare them with the CSV files.
# ---------------------------------------------------------------------------------------------


@dataclass(frozen=True)
class Column:
    """One column of a table: its name, its SQL type, and whether it may be empty (NULL).

    The SQL types we use:
        text              any text, of any length
        integer           a whole number
        numeric(10, 2)    an exact decimal number with 2 digits after the point: right for
                          money, where 0.1 + 0.2 must be exactly 0.3
        double precision  a decimal number that is close, not exact: fine for map positions
        timestamp         a date and a time of day, such as 2017-10-02 10:56:33
    """

    name: str
    sql_type: str
    not_null: bool = False  # True: every row must have a value here


@dataclass(frozen=True)
class ForeignKey:
    """A rule: the values of `columns` must exist in `ref_columns` of the table `ref_table`."""

    columns: tuple[str, ...]
    ref_table: str
    ref_columns: tuple[str, ...]


@dataclass(frozen=True)
class Table:
    """One table of the shop: its name, the CSV file it is loaded from, its columns and keys."""

    name: str
    csv_file: str
    columns: tuple[Column, ...]
    primary_key: tuple[str, ...] = ()  # empty: this table has no primary key
    foreign_keys: tuple[ForeignKey, ...] = field(default=())

    @property
    def column_names(self) -> list[str]:
        return [column.name for column in self.columns]


def _fk(column: str, table: str) -> ForeignKey:
    """A foreign key of one column to the column with the same name in `table`."""
    return ForeignKey((column,), table, (column,))


# The nine tables. The column names are exactly the ones in the CSV files, spelling mistakes
# included ("lenght"), so that every SQL query written for the Olist data works here too.
# The order matters: a table comes after the tables its foreign keys point to, because a row
# can only point to a row that is already there.
SHOP_TABLES: tuple[Table, ...] = (
    Table(
        name="customers",
        csv_file="olist_customers_dataset.csv",
        columns=(
            # One customer_id per ORDER: a person who ordered twice has two customer_ids.
            Column("customer_id", "text", not_null=True),
            # The same person always has the same customer_unique_id.
            Column("customer_unique_id", "text", not_null=True),
            # Text, not a number: "01037" must keep its leading zero.
            Column("customer_zip_code_prefix", "text", not_null=True),
            Column("customer_city", "text", not_null=True),
            Column("customer_state", "text", not_null=True),
        ),
        primary_key=("customer_id",),
    ),
    Table(
        name="sellers",
        csv_file="olist_sellers_dataset.csv",
        columns=(
            Column("seller_id", "text", not_null=True),
            Column("seller_zip_code_prefix", "text", not_null=True),
            Column("seller_city", "text", not_null=True),
            Column("seller_state", "text", not_null=True),
        ),
        primary_key=("seller_id",),
    ),
    Table(
        # The English name of each product category (the products table has Portuguese ones).
        name="category_translation",
        csv_file="product_category_name_translation.csv",
        columns=(
            Column("product_category_name", "text", not_null=True),
            Column("product_category_name_english", "text", not_null=True),
        ),
        primary_key=("product_category_name",),
    ),
    Table(
        name="products",
        csv_file="olist_products_dataset.csv",
        columns=(
            Column("product_id", "text", not_null=True),
            # No foreign key to category_translation: 2 categories used by 13 products have
            # no translation, and 610 products have no category at all (NULL).
            Column("product_category_name", "text"),
            Column("product_name_lenght", "integer"),  # sic: the dataset spells it so
            Column("product_description_lenght", "integer"),
            Column("product_photos_qty", "integer"),
            Column("product_weight_g", "integer"),
            Column("product_length_cm", "integer"),
            Column("product_height_cm", "integer"),
            Column("product_width_cm", "integer"),
        ),
        primary_key=("product_id",),
    ),
    Table(
        name="orders",
        csv_file="olist_orders_dataset.csv",
        columns=(
            Column("order_id", "text", not_null=True),
            Column("customer_id", "text", not_null=True),
            # delivered, shipped, canceled, unavailable, invoiced, processing, created, approved
            Column("order_status", "text", not_null=True),
            Column("order_purchase_timestamp", "timestamp", not_null=True),
            # The next three are NULL when that step has not happened (yet).
            Column("order_approved_at", "timestamp"),
            Column("order_delivered_carrier_date", "timestamp"),
            Column("order_delivered_customer_date", "timestamp"),
            Column("order_estimated_delivery_date", "timestamp", not_null=True),
        ),
        primary_key=("order_id",),
        foreign_keys=(_fk("customer_id", "customers"),),
    ),
    Table(
        name="order_items",
        csv_file="olist_order_items_dataset.csv",
        columns=(
            Column("order_id", "text", not_null=True),
            # 1, 2, 3, ... inside one order: the first, second, third item.
            Column("order_item_id", "integer", not_null=True),
            Column("product_id", "text", not_null=True),
            Column("seller_id", "text", not_null=True),
            Column("shipping_limit_date", "timestamp", not_null=True),
            Column("price", "numeric(10, 2)", not_null=True),  # in Brazilian reais
            Column("freight_value", "numeric(10, 2)", not_null=True),  # the delivery cost
        ),
        # Two columns together name one row: (order, item number). A composite key.
        primary_key=("order_id", "order_item_id"),
        foreign_keys=(
            _fk("order_id", "orders"),
            _fk("product_id", "products"),
            _fk("seller_id", "sellers"),
        ),
    ),
    Table(
        name="order_payments",
        csv_file="olist_order_payments_dataset.csv",
        columns=(
            Column("order_id", "text", not_null=True),
            # 1, 2, ...: an order can be paid in several parts (a card and a voucher).
            Column("payment_sequential", "integer", not_null=True),
            # credit_card, boleto (a Brazilian payment slip), voucher, debit_card, not_defined
            Column("payment_type", "text", not_null=True),
            Column("payment_installments", "integer", not_null=True),
            Column("payment_value", "numeric(10, 2)", not_null=True),
        ),
        primary_key=("order_id", "payment_sequential"),
        foreign_keys=(_fk("order_id", "orders"),),
    ),
    Table(
        name="order_reviews",
        csv_file="olist_order_reviews_dataset.csv",
        columns=(
            Column("review_id", "text", not_null=True),
            Column("order_id", "text", not_null=True),
            Column("review_score", "integer", not_null=True),  # 1 to 5 stars
            Column("review_comment_title", "text"),  # NULL when the customer wrote none
            Column("review_comment_message", "text"),
            Column("review_creation_date", "timestamp", not_null=True),
            Column("review_answer_timestamp", "timestamp", not_null=True),
        ),
        # review_id alone is NOT unique: 789 review_ids appear on more than one order.
        primary_key=("review_id", "order_id"),
        foreign_keys=(_fk("order_id", "orders"),),
    ),
    Table(
        # Map positions of Brazilian zip code prefixes. The same prefix appears many times,
        # with slightly different positions, so no column (or set of columns) is unique:
        # this table has no primary key, and no table points to it with a foreign key.
        name="geolocation",
        csv_file="olist_geolocation_dataset.csv",
        columns=(
            Column("geolocation_zip_code_prefix", "text", not_null=True),
            Column("geolocation_lat", "double precision", not_null=True),
            Column("geolocation_lng", "double precision", not_null=True),
            Column("geolocation_city", "text", not_null=True),
            Column("geolocation_state", "text", not_null=True),
        ),
    ),
)


def create_table_sql(table: Table) -> str:
    """Write the SQL command that creates one table.

    In:  a Table.
    Out: the command as text, for example
         CREATE TABLE orders (
             order_id text NOT NULL,
             ...
             PRIMARY KEY (order_id),
             FOREIGN KEY (customer_id) REFERENCES customers (customer_id)
         );
    """
    lines = []
    for column in table.columns:
        lines.append(f"{column.name} {column.sql_type}" + (" NOT NULL" if column.not_null else ""))
    if table.primary_key:
        lines.append(f"PRIMARY KEY ({', '.join(table.primary_key)})")
    for fk in table.foreign_keys:
        lines.append(
            f"FOREIGN KEY ({', '.join(fk.columns)}) "
            f"REFERENCES {fk.ref_table} ({', '.join(fk.ref_columns)})"
        )
    body = ",\n".join("    " + line for line in lines)
    return f"CREATE TABLE {table.name} (\n{body}\n);"


def drop_tables_sql(tables: tuple[Table, ...] = SHOP_TABLES) -> str:
    """Write the SQL command that deletes the shop's tables, if they exist.

    IF EXISTS: no error when a table is not there (the first run). CASCADE: also delete what
    depends on them (foreign keys of other tables, views), or PostgreSQL would refuse.
    """
    return f"DROP TABLE IF EXISTS {', '.join(t.name for t in tables)} CASCADE;"


def copy_sql(table: Table) -> str:
    """Write the COPY command that loads one CSV file, sent by our program, into a table.

    FROM STDIN    the data comes over the connection from our program (STDIN = "standard
                  input"), so the file does not have to be inside the container
    FORMAT csv    values separated by commas; values in "quotes" may hold commas and line breaks
    HEADER true   the first line holds the column names: skip it (we check it ourselves)
    An empty value without quotes is loaded as NULL, which is what this dataset means by it.
    """
    columns = ", ".join(table.column_names)
    return f"COPY {table.name} ({columns}) FROM STDIN WITH (FORMAT csv, HEADER true)"


# ---------------------------------------------------------------------------------------------
# Checks on the files, which need no database.
# ---------------------------------------------------------------------------------------------


def csv_header(path: Path) -> list[str]:
    """Read the first line of a CSV file: the names of its columns.

    encoding="utf-8-sig" removes the invisible mark (a "byte order mark") that some programs
    put at the start of a file; product_category_name_translation.csv starts with one.
    """
    with path.open(newline="", encoding="utf-8-sig") as f:
        return next(csv.reader(f))


def check_header(table: Table, header: list[str]) -> None:
    """Fail with a clear message if a CSV header does not name exactly the table's columns."""
    if header != table.column_names:
        raise ValueError(
            f"{table.csv_file} has the columns {header}, "
            f"but the table {table.name} expects {table.column_names}"
        )


def count_csv_records(path: Path) -> int:
    """Count the records (rows of data) in a CSV file, without its header.

    Not the same as counting lines: a review comment in quotes can hold line breaks, so one
    record can take several lines. csv.reader understands the quotes.
    """
    with path.open(newline="", encoding="utf-8-sig") as f:
        return sum(1 for _ in csv.reader(f)) - 1  # minus 1: the header


# ---------------------------------------------------------------------------------------------
# Connecting to the database.
# ---------------------------------------------------------------------------------------------


def read_env_file(path: Path) -> dict[str, str]:
    """Read a file of settings in the form NAME=value, one per line, such as .env.

    In:  the path. Lines that are empty or start with # are skipped; quotes around a value
         are removed.
    Out: a dictionary {name: value}. A missing file gives an empty dictionary.
    """
    settings: dict[str, str] = {}
    if not path.exists():
        return settings
    for line in path.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        name, value = line.split("=", 1)
        settings[name.strip()] = value.strip().strip("'\"")
    return settings


def connection_settings(env_file: Path = ENV_FILE) -> dict[str, str | int]:
    """Collect what psycopg needs to connect: host, port, database, user, password.

    The values come from .env; a variable set in the shell wins over .env. The database
    listens on 127.0.0.1 (this computer only), port 5432, unless ORBIT_DB_HOST or
    ORBIT_DB_PORT say otherwise.
    """
    settings = {**read_env_file(env_file), **os.environ}
    if "POSTGRES_PASSWORD" not in settings:
        raise SystemExit("No POSTGRES_PASSWORD: copy .env.example to .env and set a password.")
    return {
        "host": settings.get("ORBIT_DB_HOST", "127.0.0.1"),
        "port": int(settings.get("ORBIT_DB_PORT", "5432")),
        "dbname": settings.get("POSTGRES_DB", "orbit"),
        "user": settings.get("POSTGRES_USER", "orbit"),
        "password": settings["POSTGRES_PASSWORD"],
    }


def connect(**overrides):
    """Open a connection to the shop's database, and return it.

    Other code of Orbit (and the labs of this phase) use it too:
        from orbit.data.shop_db import connect
        with connect() as conn:
            print(conn.execute("SELECT count(*) FROM orders").fetchone())
    `overrides` can change a setting, for example connect(autocommit=True).
    """
    import psycopg  # imported here, so that the tests of this file need no database library

    return psycopg.connect(**connection_settings(), **overrides)


# ---------------------------------------------------------------------------------------------
# Loading.
# ---------------------------------------------------------------------------------------------


def megabytes(size: int) -> str:
    """Write a number of bytes as megabytes (1 MB = 1,000,000 bytes), for example "20.1 MB"."""
    return f"{size / 1e6:8.2f} MB" if size < 1e6 else f"{size / 1e6:8.1f} MB"


def load(folder: Path) -> None:
    """Create the shop's tables and fill them from the CSV files in `folder`. See the top."""
    # Step 2: check every header first, so that a wrong file fails before anything changes.
    for table in SHOP_TABLES:
        check_header(table, csv_header(folder / table.csv_file))

    started = time.perf_counter()  # a clock for measuring how long things take
    results = []  # (table, rows, seconds) for the report at the end

    # Step 3. "with ... as conn": the connection starts a transaction at the first command.
    # At the end of the block psycopg COMMITs if all went well, or rolls back (throws the
    # changes away) if an error happened, and closes the connection. A cursor (cur) is the
    # object that sends commands and reads their results.
    with connect() as conn, conn.cursor() as cur:
        # Step 4: delete and create the tables.
        cur.execute(drop_tables_sql())
        for table in SHOP_TABLES:
            cur.execute(create_table_sql(table))

        for table in SHOP_TABLES:
            t0 = time.perf_counter()
            path = folder / table.csv_file
            # cur.copy() opens a COPY; we send the file's bytes in pieces of 1 MB.
            # PostgreSQL checks every value against its column's type, and every key
            # against the primary and foreign keys, while it loads.
            with cur.copy(copy_sql(table)) as copy, path.open("rb") as f:
                while chunk := f.read(1024 * 1024):
                    copy.write(chunk)
            seconds = time.perf_counter() - t0

            # Step 5: the table must hold as many rows as the file holds records.
            rows = cur.execute(f"SELECT count(*) FROM {table.name}").fetchone()[0]
            expected = count_csv_records(path)
            if rows != expected:
                # Raising inside the block rolls the whole transaction back.
                raise RuntimeError(f"{table.name}: {rows} rows loaded, {expected} in the CSV")
            results.append((table.name, rows, seconds))
            print(f"  {table.name:<22} {rows:>9,} rows  {seconds:6.2f} s")
    load_seconds = time.perf_counter() - started  # the commit has happened at this point

    # Step 6: ANALYZE reads a sample of every table and saves statistics about it (how many
    # rows, which values are common). The database uses them to plan queries well. autocommit:
    # each command is its own transaction, which is enough here.
    with connect(autocommit=True) as conn:
        conn.execute("ANALYZE")
        sizes = {
            name: size
            for name, size in conn.execute(
                "SELECT relname, pg_total_relation_size(oid) FROM pg_class "
                "WHERE relname = ANY(%s)",  # %s: psycopg fills in the list of names safely
                ([t.name for t in SHOP_TABLES],),
            )
        }
        database_size = conn.execute("SELECT pg_database_size(current_database())").fetchone()[0]

    print(f"\nLoaded {sum(r for _, r, _ in results):,} rows in {load_seconds:.1f} s (one commit).")
    print("Size on disk (the table with its indexes):")
    for name, _, _ in results:
        print(f"  {name:<22} {megabytes(sizes[name])}")
    print(f"The whole database:      {megabytes(database_size)}")


def main() -> None:
    """Read the options from the command line, then print the SQL or load the shop."""
    parser = argparse.ArgumentParser(description="Load the Olist shop into PostgreSQL.")
    parser.add_argument("--print-sql", action="store_true", help="print CREATE TABLE and stop")
    args = parser.parse_args()

    if args.print_sql:
        for table in SHOP_TABLES:
            print(create_table_sql(table) + "\n")
        return

    folder = olist.fetch()  # step 1
    print("Loading the shop into PostgreSQL:")
    load(folder)


if __name__ == "__main__":
    main()
