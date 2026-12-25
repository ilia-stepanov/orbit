"""Keep one table in step with another: row hashes, upserts and table diffs.

Iteration 'Duplicates and upserts' builds this module. Other code of Orbit uses it like this:

    from orbit.data.shop_db import connect
    from orbit.data import table_sync

    with connect() as conn:
        result = table_sync.upsert(conn, "sync041.orders", "sync041.orders_latest",
                                   key=["order_id"], columns=ORDER_COLUMNS)
        print(result)            # UpsertResult(inserted=6532, updated=2031, deleted=0)
        diff = table_sync.diff_tables(conn, "old_table", "new_table", ["order_id"], ORDER_COLUMNS)

And from the terminal (see main() at the bottom):

    uv run python -m orbit.data.table_sync diff sync041.orders_0801 sync041.orders --key order_id

What this module does:
    1. It writes a row hash: one short fingerprint of a whole row, the same in SQL
       (row_hash_sql) and in Python (row_hash), so that two copies of a row can be compared by
       comparing two short texts.
    2. It writes the SQL that keeps only the newest version of every key (latest_rows_sql).
    3. It writes and runs an upsert: rows of a source table that are new are inserted into the
       target, rows that changed are updated, rows that did not change are left alone. Two ways:
       INSERT ... ON CONFLICT (upsert_sql) and MERGE (merge_sql).
    4. It writes and runs a table diff: which keys were added, removed or changed between two
       versions of a table, and in which columns (diff_sql, diff_tables).
    5. From the terminal, it runs a diff or an upsert between two tables of the database.

The functions only write SQL text from names. The names (of tables and columns) must be plain
names such as orders or sync041.orders: the function `name()` refuses anything else, so that a
strange name can never smuggle its own SQL into the command.

Words used below:
    key             the column, or columns, whose value names exactly one row (order_id)
    target / source the table that is changed / the table the new rows come from
    upsert          "update or insert": update the row if its key exists, insert it if not
    ON CONFLICT     PostgreSQL's way to write an upsert: INSERT, and if a row with the same key
                    is already there, do something else (nothing, or update it)
    EXCLUDED        inside ON CONFLICT: the row that was proposed for insertion
    MERGE           the SQL standard's command that compares a source with a target and, per
                    row, inserts, updates or deletes
    IS DISTINCT FROM  "are these different?", treating NULL as an ordinary value, so that
                    NULL against a date counts as a change (with <> it would give "unknown")
    hash            a function that turns any text into a short fixed-length fingerprint;
                    md5 gives 32 hexadecimal characters. Equal texts give equal hashes.
    RETURNING       a clause that makes INSERT, UPDATE, DELETE or MERGE send back a row for every
                    row it changed
"""

import hashlib
import re
from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal

# The text between two values inside a row hash: the "unit separator", a control character
# (number 31) that ordinary text never contains. With a visible separator such as "|", the
# rows ("a|", "b") and ("a", "|b") would both become "a||b" and get the same hash.
SEPARATOR = "\x1f"
# What stands for NULL inside a row hash. Without it, NULL and the empty text '' would look
# the same, and a value that went from empty to missing would not count as a change.
NULL_MARK = "\\N"

# A plain name: letters, digits and _, not starting with a digit, optionally "schema.table".
_NAME = re.compile(r"^[a-z_][a-z0-9_]*(\.[a-z_][a-z0-9_]*)?$")


def name(text: str) -> str:
    """Check that `text` is a plain SQL name (orders, sync041.orders) and return it unchanged.

    In:  a table or column name. Out: the same text. Raises ValueError for anything else
    (spaces, quotes, semicolons, capital letters), because names are pasted into SQL text.
    """
    if not _NAME.match(text):
        raise ValueError(f"not a plain SQL name: {text!r}")
    return text


def _names(texts: list[str]) -> list[str]:
    """Check a list of names (see name()) and return them; refuse an empty list."""
    if not texts:
        raise ValueError("need at least one column")
    return [name(t) for t in texts]


def _prefix(alias: str | None, column: str) -> str:
    """Write `alias.column`, or `column` when there is no alias."""
    return f"{name(alias)}.{column}" if alias else column


def _row(alias: str | None, columns: list[str]) -> str:
    """Write a row of columns in brackets, such as (t.status, t.amount)."""
    return "(" + ", ".join(_prefix(alias, c) for c in columns) + ")"


# ---------------------------------------------------------------------------------------------
# 1. The row hash, in SQL and in Python. Both build the same text and take its md5.
# ---------------------------------------------------------------------------------------------


def row_hash_sql(columns: list[str], alias: str | None = None) -> str:
    """Write the SQL expression that hashes the given columns of one row.

    In:  column names, in a fixed order (the order matters: (a, b) and (b, a) hash differently),
         and optionally the alias of the table, such as "o".
    Out: md5(concat_ws(chr(31), coalesce(o.a::text, '\\N'), coalesce(o.b::text, '\\N')))
         - ::text writes each value as text, the way PostgreSQL prints it;
         - coalesce(x, '\\N') puts the mark \\N where the value is NULL;
         - concat_ws(chr(31), ...) glues the texts together with the separator between them;
         - md5(...) turns the glued text into 32 hexadecimal characters.
    """
    parts = [f"coalesce({_prefix(alias, c)}::text, '{NULL_MARK}')" for c in _names(columns)]
    return "md5(concat_ws(chr(31), " + ", ".join(parts) + "))"


def value_text(value: object) -> str:
    """Write one Python value as PostgreSQL writes it as text, for the row hash.

    In:  None, str, int, bool, Decimal, date or datetime (without a time zone).
    Out: the text, the same as value::text in PostgreSQL (with DateStyle ISO, the default).
         None becomes the NULL mark. Floats and times with a time zone are refused: their text
         depends on settings, so the same value could hash differently in the two places.
    """
    if value is None:
        return NULL_MARK
    if isinstance(value, bool):  # before int: in Python, True is also the number 1
        return "true" if value else "false"
    if isinstance(value, str | int | Decimal):
        return str(value)  # Decimal('10.50') -> '10.50', as numeric(10, 2) prints it
    if isinstance(value, datetime):
        if value.tzinfo is not None:
            raise TypeError("a datetime with a time zone prints differently in each session")
        text = value.strftime("%Y-%m-%d %H:%M:%S")
        # PostgreSQL prints fractions of a second without trailing zeros: 10:56:33.5
        return text + (f".{value.microsecond:06d}".rstrip("0") if value.microsecond else "")
    if isinstance(value, date):
        return value.isoformat()  # 2017-10-02
    raise TypeError(f"no stable text for a {type(value).__name__} in the row hash")


def row_hash(values: list[object] | tuple[object, ...]) -> str:
    """Hash one row in Python, exactly as row_hash_sql() does in the database.

    In:  the values of the row, in the same order as the columns given to row_hash_sql().
    Out: 32 hexadecimal characters. Example: row_hash(["a", None]) is the md5 of "a" + chr(31)
         + "\\N". The test compares it with the database on real orders.
    """
    text = SEPARATOR.join(value_text(v) for v in values)
    return hashlib.md5(text.encode("utf-8")).hexdigest()


# ---------------------------------------------------------------------------------------------
# 2. Keep only the newest version of every key.
# ---------------------------------------------------------------------------------------------


def latest_rows_sql(table: str, key: list[str], newest_first: list[str], columns: list[str]) -> str:
    """Write the query that keeps one row per key: the first one in the order `newest_first`.

    In:  the table with several versions per key; the key columns; the sort that puts the
         newest version first, for example ["version DESC"] or ["sent_at DESC", "feed_id DESC"];
         the columns to return.
    Out: a SELECT DISTINCT ON (key) ... ORDER BY key, newest_first. DISTINCT ON is PostgreSQL's
         "keep the first row of every group"; the ORDER BY decides which row is first. The last
         sort column should be unique, so that two rows can never tie.
    """
    for part in newest_first:  # each part is "column" or "column ASC/DESC"
        column, *direction = part.split()
        name(column)
        if direction not in ([], ["ASC"], ["DESC"]):
            raise ValueError(f"bad sort: {part!r}")
    keys = ", ".join(_names(key))
    return (
        f"SELECT DISTINCT ON ({keys}) {', '.join(_names(columns))}\n"
        f"FROM {name(table)}\n"
        f"ORDER BY {keys}, {', '.join(newest_first)}"
    )


# ---------------------------------------------------------------------------------------------
# 3. Upsert: INSERT ... ON CONFLICT, and MERGE.
# ---------------------------------------------------------------------------------------------


def upsert_sql(
    target: str,
    source: str,
    key: list[str],
    columns: list[str],
    only_changed: bool = True,
    returning: bool = True,
) -> str:
    """Write an upsert of every row of `source` into `target` with INSERT ... ON CONFLICT.

    In:  target and source tables with the same columns; the key (target must have a primary
         key or a unique constraint on exactly these columns, or PostgreSQL refuses); all the
         columns to copy (key included); only_changed: update a row only when one of its values
         differs; returning: send back one row per inserted or updated row.
    Out: the SQL. Its RETURNING gives one boolean per changed row: true for an insert (there
         was no old row, so old.key is NULL), false for an update.
    A source with two rows of the same key makes PostgreSQL stop with "ON CONFLICT DO UPDATE
    command cannot affect row a second time": remove the duplicates first.
    """
    key, columns = _names(key), _names(columns)
    others = [c for c in columns if c not in key]  # the columns that an update may change
    sql = (
        f"INSERT INTO {name(target)} AS t ({', '.join(columns)})\n"
        f"SELECT {', '.join(columns)} FROM {name(source)}\n"
        f"ON CONFLICT ({', '.join(key)})"
    )
    if not others:  # nothing but the key: an existing row has nothing to update
        sql += " DO NOTHING"
    else:
        sets = ", ".join(f"{c} = EXCLUDED.{c}" for c in others)
        sql += f" DO UPDATE SET {sets}"
        if only_changed:
            # Skip rows whose values are all the same: no new row version, no work for VACUUM.
            sql += f"\nWHERE {_row('t', others)} IS DISTINCT FROM {_row('excluded', others)}"
    if returning:
        sql += f"\nRETURNING (old.{key[0]} IS NULL) AS inserted"
    return sql


def merge_sql(
    target: str,
    source: str,
    key: list[str],
    columns: list[str],
    delete_missing: bool = False,
    only_changed: bool = True,
    returning: bool = True,
) -> str:
    """Write the same upsert with MERGE, optionally deleting target rows missing from source.

    In:  as upsert_sql(), plus delete_missing: also delete the target rows whose key is not in
         the source (WHEN NOT MATCHED BY SOURCE THEN DELETE). Use it only when the source holds
         the WHOLE table; with a source of only today's rows it would delete everything else.
    Out: the SQL. Its RETURNING gives merge_action(): 'INSERT', 'UPDATE' or 'DELETE' per row.
    MERGE needs no unique constraint, but two source rows for one target row stop it with
    "MERGE command cannot affect row a second time".
    """
    key, columns = _names(key), _names(columns)
    others = [c for c in columns if c not in key]
    on = " AND ".join(f"t.{k} = s.{k}" for k in key)
    sql = f"MERGE INTO {name(target)} AS t\nUSING {name(source)} AS s\nON {on}\n"
    if others:
        condition = f" AND {_row('t', others)} IS DISTINCT FROM {_row('s', others)}"
        sets = ", ".join(f"{c} = s.{c}" for c in others)
        sql += f"WHEN MATCHED{condition if only_changed else ''} THEN UPDATE SET {sets}\n"
    sql += (
        f"WHEN NOT MATCHED BY TARGET THEN INSERT ({', '.join(columns)}) "
        f"VALUES ({', '.join('s.' + c for c in columns)})"
    )
    if delete_missing:
        sql += "\nWHEN NOT MATCHED BY SOURCE THEN DELETE"
    if returning:
        sql += "\nRETURNING merge_action()"
    return sql


@dataclass(frozen=True)
class UpsertResult:
    """How many rows an upsert inserted, updated and deleted in the target."""

    inserted: int
    updated: int
    deleted: int = 0


def upsert(
    conn,
    target: str,
    source: str,
    key: list[str],
    columns: list[str],
    method: str = "on_conflict",
    delete_missing: bool = False,
) -> UpsertResult:
    """Run an upsert of `source` into `target` and count what it did. It does not commit.

    In:  an open psycopg connection; the tables, key and columns as in upsert_sql();
         method "on_conflict" or "merge"; delete_missing (only with "merge").
    Out: an UpsertResult. Rows that did not change are not touched and not counted.
    """
    if method == "on_conflict":
        if delete_missing:
            raise ValueError("INSERT ... ON CONFLICT cannot delete: use method='merge'")
        flags = [row[0] for row in conn.execute(upsert_sql(target, source, key, columns))]
        return UpsertResult(inserted=sum(flags), updated=len(flags) - sum(flags))
    if method == "merge":
        sql = merge_sql(target, source, key, columns, delete_missing=delete_missing)
        actions = [row[0] for row in conn.execute(sql)]
        return UpsertResult(
            inserted=actions.count("INSERT"),
            updated=actions.count("UPDATE"),
            deleted=actions.count("DELETE"),
        )
    raise ValueError(f"unknown method {method!r}: use 'on_conflict' or 'merge'")


# ---------------------------------------------------------------------------------------------
# 4. Table diff: what changed between two versions of a table.
# ---------------------------------------------------------------------------------------------


def diff_sql(
    old: str, new: str, key: list[str], columns: list[str], compare: str = "columns"
) -> str:
    """Write the query that lists every key that was added, removed or changed from old to new.

    In:  the old and the new version of a table (same columns); the key; the columns to compare
         (key included or not, the key is never compared with itself); compare="columns"
         compares column by column, compare="hash" compares the two row hashes.
    Out: a query with one row per difference: the key column(s), change ('added', 'removed' or
         'changed') and changed_columns (for example 'order_status, order_delivered_carrier_date';
         empty for added and removed rows). Keys present in both with equal values do not
         appear. It is a FULL JOIN: rows of both sides are kept, and NULL on one side means the
         key is missing there.
    """
    key, columns = _names(key), _names(columns)
    others = [c for c in columns if c not in key]
    if compare == "columns":
        differs = f"{_row('o', others)} IS DISTINCT FROM {_row('n', others)}"
    elif compare == "hash":
        differs = f"{row_hash_sql(others, 'o')} <> {row_hash_sql(others, 'n')}"
    else:
        raise ValueError("compare must be 'columns' or 'hash'")
    keys = ", ".join(f"coalesce(n.{k}, o.{k}) AS {k}" for k in key)
    which = ", ".join(f"CASE WHEN o.{c} IS DISTINCT FROM n.{c} THEN '{c}' END" for c in others)
    on = " AND ".join(f"o.{k} = n.{k}" for k in key)
    return (
        f"SELECT {keys},\n"
        f"       CASE WHEN o.{key[0]} IS NULL THEN 'added'\n"
        f"            WHEN n.{key[0]} IS NULL THEN 'removed'\n"
        f"            ELSE 'changed' END AS change,\n"
        f"       CASE WHEN o.{key[0]} IS NOT NULL AND n.{key[0]} IS NOT NULL\n"
        f"            THEN concat_ws(', ', {which}) ELSE '' END AS changed_columns\n"
        f"FROM {name(old)} AS o\nFULL JOIN {name(new)} AS n ON {on}\n"
        f"WHERE o.{key[0]} IS NULL OR n.{key[0]} IS NULL OR {differs}"
    )


@dataclass(frozen=True)
class TableDiff:
    """The summary of a table diff: how many keys were added, removed and changed, and how
    often each column changed (a column can change in many rows; a row can change in many
    columns)."""

    added: int
    removed: int
    changed: int
    column_changes: dict[str, int]


def diff_tables(conn, old: str, new: str, key: list[str], columns: list[str]) -> TableDiff:
    """Run diff_sql() and count its rows. In: as diff_sql(), plus an open connection."""
    counts = {"added": 0, "removed": 0, "changed": 0}
    column_changes: dict[str, int] = {}
    n_key = len(key)
    for row in conn.execute(diff_sql(old, new, key, columns)):
        change, changed_columns = row[n_key], row[n_key + 1]
        counts[change] += 1
        for column in filter(None, changed_columns.split(", ")):
            column_changes[column] = column_changes.get(column, 0) + 1
    return TableDiff(**counts, column_changes=column_changes)


# ---------------------------------------------------------------------------------------------
# 5. From the terminal: diff or upsert two tables of the shop's database.
# ---------------------------------------------------------------------------------------------


def table_columns(conn, table: str) -> list[str]:
    """The column names of `table` (schema.table or table in public), in their order.

    In:  an open connection and a plain table name. Out: the names, read from
    information_schema.columns, the database's own list of every column of every table.
    """
    schema, _, bare = name(table).rpartition(".")
    rows = conn.execute(
        "SELECT column_name FROM information_schema.columns "
        "WHERE table_schema = %s AND table_name = %s ORDER BY ordinal_position",
        [schema or "public", bare],
    ).fetchall()
    if not rows:
        raise SystemExit(f"no table {table}")
    return [row[0] for row in rows]


def main(argv: list[str] | None = None) -> None:
    """Run a diff or an upsert from the terminal. Examples, from the project folder:

    uv run python -m orbit.data.table_sync diff sync041.orders_0801 sync041.orders --key order_id
    uv run python -m orbit.data.table_sync upsert sync041.orders sync041.orders_latest \\
        --key order_id --method merge --dry-run

    The columns are those of the second table. An upsert is committed unless --dry-run is
    given, in which case it is rolled back after counting.
    """
    import argparse

    from orbit.data.shop_db import connect  # needs psycopg and a running database

    parser = argparse.ArgumentParser(description="Diff or upsert two tables.")
    parser.add_argument("command", choices=["diff", "upsert"])
    parser.add_argument("first", help="diff: the old table; upsert: the target")
    parser.add_argument("second", help="diff: the new table; upsert: the source")
    parser.add_argument("--key", required=True, help="key column(s), comma-separated")
    parser.add_argument("--method", choices=["on_conflict", "merge"], default="on_conflict")
    parser.add_argument("--delete-missing", action="store_true", help="merge only")
    parser.add_argument("--dry-run", action="store_true", help="upsert, count, roll back")
    args = parser.parse_args(argv)
    key = args.key.split(",")

    with connect() as conn:
        columns = table_columns(conn, args.second)
        if args.command == "diff":
            diff = diff_tables(conn, args.first, args.second, key, columns)
            print(f"added {diff.added:,}, removed {diff.removed:,}, changed {diff.changed:,}")
            for column, times in sorted(diff.column_changes.items(), key=lambda p: -p[1]):
                print(f"  {column:<32} changed in {times:,} rows")
        else:
            result = upsert(
                conn, args.first, args.second, key, columns, args.method, args.delete_missing
            )
            print(result)
            if args.dry_run:
                conn.rollback()
                print("rolled back (--dry-run)")


if __name__ == "__main__":
    main()
