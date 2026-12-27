"""Review a schema of the database for common design faults, and print its data dictionary.

How to run it, from the project folder (~/orbit), with the database running:

    uv run python -m orbit.star.review modeling_bad            # the faults of a schema
    uv run python -m orbit.star.review --dictionary modeling   # its data dictionary, as Markdown
    uv run python -m orbit.star.review star                    # works on any schema

It only reads the database's catalog (the tables PostgreSQL keeps about its own tables), never
the data, so it takes well under a second and changes nothing.

What this script does:
    1. It reads, for every table of the schema: its columns, their types, whether they may be
       NULL, the primary key, the foreign keys, and the descriptions written with COMMENT ON.
    2. It checks every table and column against the rules in RULES below, such as "a table
       needs a primary key" or "money is not stored as a floating-point number".
    3. It prints one line per finding: the table, the column, the rule, and what to do.
    4. With --dictionary, it prints instead the data dictionary: every table with its
       description and grain, and every column with its type and meaning.

The rules are a first pass, not a verdict: they look at names and types, so they can be wrong
in both directions (a column called "rate" that is really a level, a fault that no name
reveals). They catch the cheap faults so that a human reviewer can spend time on the expensive
ones: the grain, the meaning of each number, and whether the model answers the questions it
was built for. The page 'From a business question to a schema' does that review by hand.

Words used below:
    catalog           PostgreSQL's own tables about tables: information_schema.columns lists
                      every column, pg_description holds the COMMENT ON texts
    primary key       the column(s) whose value names one row: unique and never NULL
    foreign key       a column whose value must exist in another table (REFERENCES)
    data dictionary   the list of every table and column with what it means, its type and its
                      unit: what a new colleague reads before writing a query
    finding           one fault found: (table, column or "", rule, advice)
"""

import argparse
import re
from dataclasses import dataclass, field


@dataclass(frozen=True)
class Column:
    """One column as the catalog describes it."""

    name: str
    data_type: str  # as information_schema writes it, such as "timestamp with time zone"
    nullable: bool
    comment: str | None = None


@dataclass
class Table:
    """One table: its columns, its keys and its description."""

    name: str
    columns: list[Column] = field(default_factory=list)
    primary_key: tuple[str, ...] = ()  # the column names of the primary key, empty if none
    foreign_keys: set[str] = field(default_factory=set)  # columns that are part of a foreign key
    comment: str | None = None


@dataclass(frozen=True)
class Finding:
    """One fault: which table and column, which rule, and what to do about it."""

    table: str
    column: str  # "" when the finding is about the whole table
    rule: str
    advice: str


# Names that look like a key to another table: user_id, campaign_id, date_key.
KEY_NAME = re.compile(r"(_id|_key)$")
# Names that hold money.
MONEY_NAME = re.compile(r"(^|_)(cost|spend|price|value|amount|revenue|bid|fee|cpa|cpc)($|_)")
# Names of ratios and averages, which must not be stored and added up later.
RATIO_NAME = re.compile(r"(^|_)(ctr|cvr|cpa|cpc|roas|rate|ratio|pct|percent|avg|average)($|_)")
# Names that hold a day or a moment.
TIME_NAME = re.compile(r"(^|_)(day|date|time|created|updated|at|ts|timestamp)($|_)")
FLOAT_TYPES = {"real", "double precision"}
TEXT_TYPES = {"text", "character varying", "character"}

# Every rule: its name and the advice printed with each finding.
RULES = {
    "no_primary_key": "add a primary key that states the grain: it names one row and stops duplicates",
    "no_table_comment": "describe the table and its grain with COMMENT ON TABLE",
    "no_column_comment": "describe the column (meaning, unit) with COMMENT ON COLUMN",
    "key_without_foreign_key": "add a foreign key (REFERENCES), or rename it if it is not a key",
    "nullable_foreign_key": "make it NOT NULL and point unknown values to an 'unknown' row",
    "json_column": "move the facts out of JSON into typed columns; keep JSON only for raw copies",
    "date_as_text": "store days as date and moments as timestamptz, not as text",
    "timestamp_without_time_zone": "use timestamptz, so every moment is stored on one clock (UTC)",
    "money_as_float": "store money as numeric (exact decimals), never real or double precision",
    "stored_ratio": "store the top and the bottom of the ratio and divide in the query",
}


def find_problems(tables: list[Table]) -> list[Finding]:
    """Check tables against the rules, without a database.

    In:  a list of Table objects (from read_schema, or made up in a test).
    Out: a list of Finding objects, in the order of the tables and their columns.
    """
    findings: list[Finding] = []

    def add(table: str, column: str, rule: str) -> None:
        findings.append(Finding(table, column, rule, RULES[rule]))

    for table in tables:
        # Rules about the whole table.
        if not table.primary_key:
            add(table.name, "", "no_primary_key")
        if not table.comment:
            add(table.name, "", "no_table_comment")
        for column in table.columns:
            name, kind = column.name, column.data_type
            if not column.comment:
                add(table.name, name, "no_column_comment")
            # A key to another table: it should be declared, and it should never be NULL.
            # A column of the table's own primary key is not a key to another table.
            looks_like_key = bool(KEY_NAME.search(name)) and name not in table.primary_key
            if looks_like_key and name not in table.foreign_keys:
                add(table.name, name, "key_without_foreign_key")
            if (looks_like_key or name in table.foreign_keys) and column.nullable:
                add(table.name, name, "nullable_foreign_key")
            if kind in ("json", "jsonb"):
                add(table.name, name, "json_column")
            if TIME_NAME.search(name) and kind in TEXT_TYPES:
                add(table.name, name, "date_as_text")
            if kind == "timestamp without time zone":
                add(table.name, name, "timestamp_without_time_zone")
            if MONEY_NAME.search(name) and kind in FLOAT_TYPES:
                add(table.name, name, "money_as_float")
            if RATIO_NAME.search(name):
                add(table.name, name, "stored_ratio")
    return findings


# The catalog queries. %(schema)s is filled in safely by psycopg.
COLUMNS_SQL = """
SELECT c.table_name, c.column_name, c.data_type, c.is_nullable = 'YES',
       col_description(format('%%I.%%I', c.table_schema, c.table_name)::regclass, c.ordinal_position),
       obj_description(format('%%I.%%I', c.table_schema, c.table_name)::regclass, 'pg_class')
FROM information_schema.columns AS c
JOIN information_schema.tables AS t USING (table_schema, table_name)
WHERE c.table_schema = %(schema)s AND t.table_type = 'BASE TABLE'
ORDER BY c.table_name, c.ordinal_position
"""

KEYS_SQL = """
SELECT k.table_name, k.column_name, tc.constraint_type
FROM information_schema.table_constraints AS tc
JOIN information_schema.key_column_usage AS k
  USING (constraint_schema, constraint_name, table_name)
WHERE tc.table_schema = %(schema)s AND tc.constraint_type IN ('PRIMARY KEY', 'FOREIGN KEY')
ORDER BY k.table_name, k.ordinal_position
"""


def read_schema(conn, schema: str) -> list[Table]:
    """Read every table of a schema from the catalog.

    In:  an open psycopg connection, and the name of a schema, such as "modeling".
    Out: a list of Table objects, sorted by name. An empty list if the schema has no tables.
    """
    tables: dict[str, Table] = {}
    for table, column, kind, nullable, comment, table_comment in conn.execute(
        COLUMNS_SQL, {"schema": schema}
    ):
        entry = tables.setdefault(table, Table(table, comment=table_comment))
        entry.columns.append(Column(column, kind, nullable, comment))
    for table, column, kind in conn.execute(KEYS_SQL, {"schema": schema}):
        if kind == "PRIMARY KEY":
            tables[table].primary_key += (column,)
        else:
            tables[table].foreign_keys.add(column)
    return [tables[name] for name in sorted(tables)]


def format_findings(findings: list[Finding]) -> str:
    """Write the findings as lines of text, with a count per rule at the end."""
    lines = [f"{f.table}.{f.column or '*'}: {f.rule}: {f.advice}" for f in findings]
    counts: dict[str, int] = {}
    for f in findings:
        counts[f.rule] = counts.get(f.rule, 0) + 1
    lines.append(f"{len(findings)} findings" + "".join(f"\n  {n:4} {r}" for r, n in counts.items()))
    return "\n".join(lines)


def data_dictionary(tables: list[Table]) -> str:
    """Write the data dictionary of the tables as Markdown.

    In:  a list of Table objects.
    Out: for each table, a heading, its description, and a Markdown table of its columns with
         type, whether it may be NULL, whether it is a key, and its description.
    """
    parts = []
    for table in tables:
        parts.append(f"### {table.name}\n\n{table.comment or '(no description)'}\n")
        parts.append("| Column | Type | NULL? | Key | Meaning |\n|---|---|---|---|---|")
        for c in table.columns:
            key = []
            if c.name in table.primary_key:
                key.append("PK")
            if c.name in table.foreign_keys:
                key.append("FK")
            parts.append(
                f"| {c.name} | {c.data_type} | {'yes' if c.nullable else 'no'} | "
                f"{', '.join(key)} | {c.comment or '(none)'} |"
            )
        parts.append("")
    return "\n".join(parts)


def main() -> None:
    """Read the schema named on the command line and print its findings or its dictionary."""
    parser = argparse.ArgumentParser(description="Review a schema, or print its data dictionary.")
    parser.add_argument("schema", help="the schema to read, such as modeling or star")
    parser.add_argument("--dictionary", action="store_true", help="print the data dictionary")
    args = parser.parse_args()

    from orbit.data.shop_db import connect  # imported here: the tests above need no database

    with connect() as conn:
        tables = read_schema(conn, args.schema)
    if not tables:
        raise SystemExit(f"The schema {args.schema} has no tables (was it built?).")
    print(data_dictionary(tables) if args.dictionary else format_findings(find_problems(tables)))


if __name__ == "__main__":
    main()
