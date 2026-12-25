"""The question library: questions about the shop in plain English, each with its verified SQL.

How to run it, from the project folder (~/orbit), with the database container running:

    uv run python -m orbit.data.question_library                 # check every query
    uv run python -m orbit.data.question_library --list          # only list the questions
    uv run python -m orbit.data.question_library --show top3_sellers_by_revenue_per_city

The phase "Questions in SQL" answers the shop's questions one pattern at a time. Each
iteration of the phase saves its questions in a file `library.sql` in its folder under sql/,
for example sql/038-window-functions-ranking/library.sql. Later the assistant learns to write
SQL from these pairs, and the library is the exam it is tested on.

What this script does:
    1. It finds every file sql/*/library.sql and reads the entries in it. An entry is a few
       comment lines (its name, its question, and how many rows its answer has) and then one
       query that ends with a semicolon.
    2. It checks the library: every entry has a name, a question and a query, and no name is
       used twice.
    3. It runs every query on the shop's database, read-only and with a time limit. When the
       entry says how many rows the answer has, it compares that number with the answer.
    4. It prints one line per query: OK or FAIL, the rows, and how long the query took.
       With --show it prints the answer of one query as a table instead.

The format of one entry in library.sql:

    -- name: top3_sellers_by_revenue_per_city
    -- question: Who are the three sellers with the highest revenue in each city? Sellers
    --   with the same revenue share a place.
    -- rows: 1083
    WITH seller_revenue AS (
        ...
    ORDER BY seller_state, seller_city, place, seller_id;

The keys may come in any order. "query:" is accepted instead of "name:" (the folder of
'Window functions: running totals' writes its entries that way), and "rows:" may be left out:
then the check only says whether the query runs. A comment line right under the question
that does not start with a key goes on with the question; every other comment line, such as
the explanation at the top of a file or a note about a query, is skipped. The first line that is not a comment
starts the query; comments inside the query stay part of it.

Words used below:
    entry           one question with its name, its query and (usually) its number of rows
    query           a question to the database, written in SQL
    read-only       a transaction started with SET TRANSACTION READ ONLY may read but not
                    change anything: a query of the library can never damage the shop
    statement_timeout   a PostgreSQL setting that stops a query running longer than a limit
    transaction     a group of commands that the database makes all together or not at all;
                    here it is always thrown away at the end (rollback), as it changes nothing
    dataclass       a Python class that only holds named values, written in a few lines
"""

import argparse
import sys
import time
from dataclasses import dataclass
from pathlib import Path

# The project folder (~/orbit) and the folder of the SQL files of the iterations.
PROJECT = Path(__file__).resolve().parents[3]
SQL_FOLDER = PROJECT / "sql"
# The keys an entry's comment lines may start with. "query" is another word for "name".
KEYS = ("name", "query", "question", "rows")


@dataclass(frozen=True)
class LibraryQuery:
    """One entry of the library.

    name      a short unique name with underscores, such as top3_sellers_by_revenue_per_city
    question  the question in plain English
    rows      how many rows the right answer has (checked by hand when the entry was
              written), or None when the entry does not say
    sql       the query, without its final semicolon
    source    the file the entry comes from, relative to the project folder
    """

    name: str
    question: str
    rows: int | None
    sql: str
    source: str


def parse_library(text: str, source: str = "") -> list[LibraryQuery]:
    """Read the entries of one library.sql file.

    In:  the text of the file, and its name (only used in error messages and in `source`).
    Out: the list of entries, in the order of the file.
    Raises ValueError when an entry misses its name, its question or its query, or when its
    rows are not a whole number.
    """
    entries: list[LibraryQuery] = []
    header: dict[str, str] = {}  # the keys read in the current block of comment lines
    last_key = ""  # the key of the last key line; a question may go on over the next lines
    sql_lines: list[str] = []  # the lines of the query being read; empty outside a query

    def finish() -> None:
        """Check the entry whose query just ended, and add it to the list."""
        name = header.get("name") or header.get("query")
        if not name or not header.get("question"):
            first = sql_lines[0].strip()
            raise ValueError(f"{source}: the query starting {first!r} has no name or question")
        rows = header.get("rows")
        if rows is not None and not rows.isdigit():
            raise ValueError(f"{source}: entry {name!r}: rows must be a whole number")
        sql = "\n".join(sql_lines).rstrip().removesuffix(";").rstrip()
        entries.append(
            LibraryQuery(name, header["question"], int(rows) if rows else None, sql, source)
        )

    for line in text.splitlines():
        stripped = line.strip()
        if sql_lines:
            # Inside a query: keep every line until the one that ends with a semicolon.
            sql_lines.append(line)
            if stripped.endswith(";"):
                finish()
                header, last_key, sql_lines = {}, "", []
            continue
        if not stripped:
            # An empty line: the comment lines after it no longer go on with the key above.
            last_key = ""
            continue
        if stripped.startswith("--"):
            # A key line ("-- question: ...") or the continuation of the key above it.
            body = stripped.removeprefix("--").strip()
            key, colon, value = body.partition(":")
            if colon and key in KEYS:
                header[key], last_key = value.strip(), key
            elif body and last_key == "question":
                # Only a question may go on over several lines; any other comment line is
                # an ordinary comment, such as a note about the query, and is skipped.
                header["question"] = f"{header['question']} {body}"
            continue
        # The first line that is not a comment: a query starts here.
        if not header:
            raise ValueError(f"{source}: the query starting {stripped!r} has no comment lines")
        sql_lines = [line]
        if stripped.endswith(";"):  # a query written on one line
            finish()
            header, last_key, sql_lines = {}, "", []
    if sql_lines:
        raise ValueError(f"{source}: the last query does not end with ';'")
    if header:
        raise ValueError(f"{source}: the entry {header} has no query")
    return entries


def load_library(folder: Path = SQL_FOLDER) -> list[LibraryQuery]:
    """Read every sql/*/library.sql, in the order of the folder names (that is, of the
    iterations), and check that no name is used twice.

    In:  the folder that holds one subfolder per iteration (sql/ by default).
    Out: all entries of the library.
    """
    entries: list[LibraryQuery] = []
    for path in sorted(folder.glob("*/library.sql")):
        # The name shown in reports: sql/038-.../library.sql, relative to the project folder.
        source = path.relative_to(PROJECT) if path.is_relative_to(PROJECT) else path
        entries.extend(parse_library(path.read_text(encoding="utf-8"), str(source)))
    names = [entry.name for entry in entries]
    repeated = sorted({name for name in names if names.count(name) > 1})
    if repeated:
        raise ValueError(f"names used twice in the library: {', '.join(repeated)}")
    return entries


def run_entry(conn, entry: LibraryQuery, timeout_ms: int = 60_000) -> tuple[list[str], list]:
    """Run the query of one entry, read-only, and return its answer.

    In:  an open connection (from orbit.data.shop_db.connect()), the entry, and the longest
         time the query may run, in milliseconds.
    Out: the column names and the rows of the answer.
    The transaction is always rolled back (thrown away), so nothing can stay changed.
    """
    try:
        # READ ONLY: the database refuses any command that would change data.
        conn.execute("SET TRANSACTION READ ONLY")
        # SET LOCAL: the limit holds only until the end of this transaction.
        conn.execute(f"SET LOCAL statement_timeout = {int(timeout_ms)}")
        cursor = conn.execute(entry.sql)
        columns = [column.name for column in cursor.description]
        return columns, cursor.fetchall()
    finally:
        conn.rollback()


def check_entry(conn, entry: LibraryQuery, timeout_ms: int = 60_000) -> tuple[bool, str]:
    """Run one entry and compare its number of rows with the number written in it.

    Out: (True or False, a short text for the report, such as "1083 rows, 52.1 ms").
    An error of the database (a typing mistake in the query, a timeout) counts as a failure.
    """
    import psycopg  # the Python library that talks to PostgreSQL; imported only when needed

    start = time.perf_counter()  # a clock for measuring short times precisely
    try:
        _, rows = run_entry(conn, entry, timeout_ms)
    except psycopg.Error as error:  # any database error: report it, go on with the next entry
        return False, f"error: {str(error).splitlines()[0]}"
    ms = (time.perf_counter() - start) * 1000
    got = f"{len(rows)} row" + ("" if len(rows) == 1 else "s")  # "1 row", "18 rows"
    if entry.rows is None:
        return True, f"{got} (not checked), {ms:.1f} ms"
    if len(rows) != entry.rows:
        return False, f"{got}, expected {entry.rows} ({ms:.1f} ms)"
    return True, f"{got}, {ms:.1f} ms"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--list", action="store_true", help="only list the questions")
    parser.add_argument("--show", metavar="NAME", help="print the answer of one query")
    parser.add_argument("--limit", type=int, default=20, help="rows printed by --show")
    args = parser.parse_args()

    # Steps 1 and 2: read and check the library.
    entries = load_library()
    if args.list:
        for entry in entries:
            print(f"{entry.name}  ({entry.source})\n    {entry.question}")
        return

    # Imported here, so that --list and the tests of this file need no database.
    from orbit.data.shop_db import connect
    from orbit.data.shop_report import format_table

    with connect() as conn:
        if args.show:
            # Step 4, second form: print one answer as a table, like psql does.
            entry = next((e for e in entries if e.name == args.show), None)
            if entry is None:
                raise SystemExit(f"no entry named {args.show!r}; see --list")
            columns, rows = run_entry(conn, entry)
            print(entry.question, "\n")
            print(format_table(columns, rows[: args.limit]))
            print(f"({len(rows)} rows, {min(len(rows), args.limit)} shown)")
            return
        # Steps 3 and 4: run every entry and print one line for each.
        failures = 0
        for entry in entries:
            ok, report = check_entry(conn, entry)
            failures += not ok
            print(f"{'OK  ' if ok else 'FAIL'}  {entry.name:<45} {report}")
    print(f"{len(entries) - failures} of {len(entries)} queries give the expected rows")
    sys.exit(1 if failures else 0)  # exit code 1 tells a script or a test that a check failed


if __name__ == "__main__":
    main()
