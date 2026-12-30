"""The schema as context: describe the shop's database to the model, layer by layer.

Version one showed the model only the names (and types) of the tables and columns. A name
says little: `price` could include the delivery cost or not, `customer_id` sounds like a
person but is new for every order, and nothing says that the visits table writes 'page_view'
and not 'view'. This module builds a richer description, in five layers that add up:

    1 names         the tables and their columns with types (exactly version one's schema)
    2 descriptions  what each table's row is, what each column means, its unit
    3 samples       a few real rows of every table, read through the safe tool
    4 values        every value of the short lists (statuses, event types, devices, ...)
    5 definitions   the shop's business rules: what revenue, a person, late, a session mean

The words come from the data dictionary, data_dictionary.toml next to this file, a readable
file that people can edit and review like documentation. Since 'Define a number once: the
semantic layer', the definitions of the key numbers (revenue, the late delivery rate, active
customers ...) come from the semantic layer instead, warehouse/models/marts/_semantic_layer.yml,
the one place where each number is defined (choose_numbers()). It also counts how many tokens each
layer costs, because every token of context is paid for at every question (the budget).

How to run it, from the project folder (~/orbit), with the database and the reader account
of 'A safe SQL tool' (the command `check` and the samples need the database):

    uv run python -m orbit.text_to_sql.schema_context show                  # all five layers
    uv run python -m orbit.text_to_sql.schema_context show --layers names,values
    uv run python -m orbit.text_to_sql.schema_context budget                # tokens per layer
    uv run python -m orbit.text_to_sql.schema_context check                 # dictionary vs data
    POSTGRES_DB=orbit_p10 uv run python -m orbit.text_to_sql.schema_context budget

From Python (what the exam's variants do):

    from orbit.text_to_sql.generate import ask, read_schema
    from orbit.text_to_sql.schema_context import DEFAULT_LAYERS, build_context, load_dictionary
    schema = read_schema()
    text = build_context(schema, load_dictionary(numbers=PRODUCT_NUMBERS), DEFAULT_LAYERS)
    answer = ask("What was the revenue of August 2018?", context=text)

What this script does:
    1. It reads the data dictionary (tomllib, Python's own reader of TOML files) into small
       objects: the shop, the tables with their columns, the business definitions.
    2. It reads a few sample rows of every allowed table, through the safe tool (the same
       fence as the model's queries), and hides the values of columns marked personal.
    3. For the layers asked for, it writes the schema text: without descriptions one line per
       table, as in version one, with value lists and sample rows under it; with descriptions
       one block per table, one line per column. The definitions come last.
    4. It counts the tokens of each layer with the tokenizer of Qwen3-8B (only the tokenizer
       is loaded: no model, no graphics card).
    5. `check` compares the dictionary with the database: every table and column it names
       must exist, every column must be described, and every value list must be exactly the
       values in the data. A dictionary that drifts away from the data is worse than none.

Words used below:
    schema          the description of a database: its tables and their columns
    data dictionary a document that says what every table and column means, in plain words,
                    with units, allowed values and the business rules
    column description  one line of the dictionary about one column
    sample rows     a few real rows of a table, shown so the model sees how values look
    value list      every value a short-list column holds, such as the four event types
    business definition  what a word of the business means in the data ("revenue is ...")
    context         everything the model reads before it answers: here the system prompt
    context engineering  choosing what goes into the context, in which form and order
    token           a small piece of text (about three quarters of an English word); models
                    read, are limited by and are paid by tokens
    context budget  how many tokens the context may use, and what each part costs of it
    TOML            a simple file format: key = "value", [section] headings, [[list]] items
    personal data   data about a person (an e-mail address, a phone number, a typed comment)
"""

import argparse
import json
import sys
import tomllib
from dataclasses import dataclass, field
from pathlib import Path

from orbit.text_to_sql.generate import Table, read_schema, schema_text, system_prompt
from orbit.text_to_sql.safe_sql import DEFAULT_TIMEOUT_S, SqlResult, reader_connect, run_sql

# ---------------------------------------------------------------------------------------------
# The settings.
# ---------------------------------------------------------------------------------------------

DICTIONARY_FILE = Path(__file__).with_name("data_dictionary.toml")

# The layers, in the order they are added. "names" is always part of the context.
LAYERS = ("names", "descriptions", "samples", "values", "definitions")

# The layers the later pages start from, chosen by the exam of 'The schema as context': all
# but the sample rows. The full description scored 3 of 44 with a 5,980-token prompt; without
# the samples it scored 4 of 44 with 3,074 tokens, and no real row goes into the prompt.
DEFAULT_LAYERS = ("names", "descriptions", "values", "definitions")

# Where the definitions of the key numbers come from ('Define a number once: the semantic
# layer'): "semantic" (warehouse/models/marts/_semantic_layer.yml) or "dictionary" (the old
# definitions of this file). load_dictionary() keeps "dictionary" by default, so that every
# caller written before that page gets the same text as before; the product (answer.py, the
# console, the data agent) asks for PRODUCT_NUMBERS.
NUMBERS = ("semantic", "dictionary")
PRODUCT_NUMBERS = "semantic"

SAMPLE_ROWS = 3  # rows per table: enough to show the form of the values, cheap in tokens
MAX_CELL = 40  # characters of one value in a sample row; longer values are cut with "..."
HIDDEN = "<hidden>"  # what a personal value is replaced with in the sample rows

# The tokenizer of the model of the phase (only tokenizer.json is read, no weights).
TOKENIZER_FOLDER = Path.home() / "models" / "Qwen3-8B"


# ---------------------------------------------------------------------------------------------
# 1. The data dictionary.
# ---------------------------------------------------------------------------------------------


@dataclass(frozen=True)
class Column:
    """One column as the dictionary describes it.

    about      what it means, in a few words, with its unit
    values     every value it holds, for short lists (None for other columns)
    personal   True when it holds data about a person: never shown in sample rows
    """

    name: str
    about: str
    values: tuple | None = None
    personal: bool = False


@dataclass(frozen=True)
class TableInfo:
    """One table: what one row of it is (its grain), and its columns by name."""

    name: str
    about: str
    columns: dict[str, Column]


@dataclass(frozen=True)
class Definition:
    """One business definition: the word, the rule, and the page it comes from.

    replaced_by  the metrics of the semantic layer that replaced it ('Define a number once:
                 the semantic layer'); such a definition is read only with numbers="dictionary"
    added_with   set on a definition that came with the semantic layer (read only with it)
    """

    term: str
    rule: str
    source: str = ""
    replaced_by: tuple[str, ...] = ()
    added_with: str = ""


@dataclass(frozen=True)
class Dictionary:
    """The whole data dictionary: the shop, the tables, the definitions."""

    shop: dict
    tables: dict[str, TableInfo]
    definitions: list[Definition] = field(default_factory=list)


def parse_dictionary(data: dict) -> Dictionary:
    """Turn the content of the TOML file (a dict) into a Dictionary.

    In:  the dict tomllib returns. A column is either a text (its description) or a table
         {about = ..., values = [...], personal = true}.
    Out: the Dictionary.
    """
    tables = {}
    for name, table in data.get("tables", {}).items():
        columns = {}
        for column, spec in table.get("columns", {}).items():
            if isinstance(spec, str):
                spec = {"about": spec}
            values = tuple(spec["values"]) if "values" in spec else None
            columns[column] = Column(column, spec["about"], values, spec.get("personal", False))
        tables[name] = TableInfo(name, table.get("about", ""), columns)
    definitions = [
        Definition(**{**d, "replaced_by": tuple(d.get("replaced_by", ()))})
        for d in data.get("definitions", [])
    ]
    return Dictionary(data.get("shop", {}), tables, definitions)


def choose_numbers(
    dictionary: Dictionary, numbers: str = PRODUCT_NUMBERS, metrics=None
) -> Dictionary:
    """The dictionary with the definitions of numbers taken from one of the two sources.

    In:  the dictionary as parsed (every definition, with its flags); numbers: "semantic"
         (the definitions of the key numbers come from the semantic layer, the product since
         'Define a number once: the semantic layer') or "dictionary" (the definitions exactly
         as before that page, for the exam variants made earlier); metrics: the semantic
         layer's definitions, a list of {"term", "rule", "source"} (None: read the file with
         orbit.pipelines.semantic.definitions()).
    Out: a new Dictionary. With "semantic", the metrics stand where the first replaced
         definition stood, in the order of the semantic layer's file, and the definitions
         marked added_with are in; with "dictionary", the list is the old one, word for word.
    """
    if numbers not in NUMBERS:
        raise ValueError(f"numbers must be one of {NUMBERS}, not {numbers!r}")
    if numbers == "dictionary":
        kept = [d for d in dictionary.definitions if not d.added_with]
        return Dictionary(dictionary.shop, dictionary.tables, kept)
    if metrics is None:
        from orbit.pipelines.semantic import definitions as semantic_definitions

        metrics = semantic_definitions()
    from_layer = [Definition(m["term"], m["rule"], m["source"]) for m in metrics]
    kept, placed = [], False
    for definition in dictionary.definitions:
        if definition.replaced_by:
            if not placed:  # the semantic layer's numbers go where the first old one was
                kept += from_layer
                placed = True
            continue
        kept.append(definition)
    if not placed:
        kept = from_layer + kept
    return Dictionary(dictionary.shop, dictionary.tables, kept)


def load_dictionary(path: Path = DICTIONARY_FILE, numbers: str = "dictionary") -> Dictionary:
    """Read the data dictionary file ("rb": tomllib reads bytes, so the encoding is UTF-8),
    with the definitions of numbers as written before the semantic layer (numbers=
    "dictionary", the default for the callers written before it) or from the semantic layer
    (numbers="semantic", PRODUCT_NUMBERS): see choose_numbers()."""
    with open(path, "rb") as f:
        return choose_numbers(parse_dictionary(tomllib.load(f)), numbers)


# ---------------------------------------------------------------------------------------------
# 2. Sample rows, read through the safe tool.
# ---------------------------------------------------------------------------------------------


def sample_sql(table: str, n: int = SAMPLE_ROWS) -> str:
    """The query that reads n sample rows of a table.

    The table name comes from read_schema() (the safe tool's allow-list), never from a user.
    No ORDER BY: on a table that does not change, PostgreSQL returns the same first rows every
    time, and sorting a million rows of geolocation only to show three would cost seconds.
    """
    return f"SELECT * FROM {table} LIMIT {n}"


def read_samples(
    tables: list[Table], n: int = SAMPLE_ROWS, runner=None, conn=None
) -> dict[str, SqlResult]:
    """Read n sample rows of every table, through the safe tool.

    In:  the tables (from read_schema), the rows per table, the function that runs a query
         (None: run_sql; the exam passes its cached runner) and an open orbit_reader
         connection (None: one per query).
    Out: {table name: SqlResult}. A table whose rows could not be read is left out: a
         missing sample costs a little context, it must not stop the assistant.
    The samples go through the same fence as the model's queries (read-only account,
    time limit), so reading them can never change anything.
    """
    run = runner or run_sql
    samples = {}
    for table in tables:
        result = run(sample_sql(table.name, n), timeout_s=DEFAULT_TIMEOUT_S, limit=n, conn=conn)
        if result.ok:
            samples[table.name] = result
    return samples


def cell(value, personal: bool = False) -> str:
    """One value of a sample row, written short for the prompt.

    In:  the value, and whether its column is personal.
    Out: "NULL" for a missing value; HIDDEN for a personal one (whatever it is); JSON for a
         dict (jsonb); otherwise its text, cut to MAX_CELL characters with "...".
    Hiding is decided by the dictionary, column by column: a model needs to see what a
    column looks like, not anybody's e-mail address.
    """
    if value is None:
        return "NULL"
    if personal:
        return HIDDEN
    text = json.dumps(value, ensure_ascii=False) if isinstance(value, dict) else str(value)
    text = " ".join(text.split())  # line breaks and tabs inside a value become one space
    return text if len(text) <= MAX_CELL else text[: MAX_CELL - 3] + "..."


def sample_lines(result: SqlResult, info: TableInfo | None, indent: str = "  ") -> list[str]:
    """The sample rows of one table as lines: the column names, then one line per row."""
    personal = {c.name for c in info.columns.values() if c.personal} if info else set()
    lines = [f"{indent}sample rows:", indent + "  " + " | ".join(result.columns)]
    for row in result.rows:
        values = [cell(v, col in personal) for col, v in zip(result.columns, row, strict=True)]
        lines.append(indent + "  " + " | ".join(values))
    return lines


# ---------------------------------------------------------------------------------------------
# 3. The schema text, layer by layer.
# ---------------------------------------------------------------------------------------------


def value_text(values: tuple) -> str:
    """A value list as SQL would write it: texts in single quotes, numbers bare."""
    return ", ".join(f"'{v}'" if isinstance(v, str) else str(v) for v in values)


def check_layers(layers) -> tuple[str, ...]:
    """The layers asked for, in the standard order, with "names" always in. Raises
    ValueError for an unknown layer name."""
    unknown = set(layers) - set(LAYERS)
    if unknown:
        raise ValueError(f"unknown layers {sorted(unknown)}; the layers are {LAYERS}")
    return tuple(layer for layer in LAYERS if layer in layers or layer == "names")


def table_block(table: Table, info: TableInfo | None, layers, sample: SqlResult | None) -> str:
    """The text of one table for the given layers.

    Without "descriptions": version one's line, "orders(order_id text, ...)", and under it
    the value lists and the sample rows if those layers are on. With "descriptions": a
    block, the table's line about its rows, then one line per column with its meaning (and
    its values), then the sample rows.
    """
    columns = info.columns if info else {}
    if "descriptions" not in layers:
        lines = [schema_text([table], types=True)]
        if "values" in layers:
            for name, _ in table.columns:
                if name in columns and columns[name].values:
                    lines.append(f"  values of {name}: {value_text(columns[name].values)}")
    else:
        about = f": {info.about}" if info and info.about else ""
        lines = [f"{table.name}{about}"]
        for name, kind in table.columns:
            column = columns.get(name)
            line = f"  {name} {kind}"
            if column:
                line += f": {column.about}"
                if "values" in layers and column.values:
                    line += f"; values: {value_text(column.values)}"
            lines.append(line)
    if "samples" in layers and sample is not None:
        lines += sample_lines(sample, info)
    return "\n".join(lines)


def build_context(
    tables: list[Table],
    dictionary: Dictionary,
    layers=LAYERS,
    samples: dict[str, SqlResult] | None = None,
) -> str:
    """The schema part of the prompt, for the given layers.

    In:  the tables (read_schema), the dictionary, the layers (any of LAYERS; "names" is
         always in), and the sample rows (read_samples; needed only for "samples").
    Out: the text that goes where version one put its schema. With layers=("names",) it is
         exactly version one's schema text, so version one's prompt does not change.
    """
    layers = check_layers(layers)
    samples = samples or {}
    blocks = []
    if "descriptions" in layers and dictionary.shop.get("about"):
        # The shop in one line, and the period the data cover, before the tables.
        blocks.append(f"The shop: {dictionary.shop['about']}")
        if dictionary.shop.get("data_range"):
            blocks.append(f"The data: {dictionary.shop['data_range']}")
        blocks.append("")
    separator = "\n\n" if "descriptions" in layers or "samples" in layers else "\n"
    tables_text = separator.join(
        table_block(t, dictionary.tables.get(t.name), layers, samples.get(t.name)) for t in tables
    )
    blocks.append(tables_text)
    if "definitions" in layers and dictionary.definitions:
        blocks += ["", "Business definitions of the shop (always follow them):"]
        blocks += [f"- {d.term}: {d.rule}" for d in dictionary.definitions]
    return "\n".join(blocks)


# ---------------------------------------------------------------------------------------------
# 4. The context budget: tokens per layer.
# ---------------------------------------------------------------------------------------------


def qwen_counter(folder: Path = TOKENIZER_FOLDER):
    """A function text -> number of tokens, with the tokenizer of Qwen3-8B.

    It reuses the tokenizer loader of the handbook's chunking ('Chunking'), which loads only
    tokenizer.json (about a second) and keeps it for the next call.
    """
    from orbit.retrieval.chunking import count_tokens, qwen_token_spans

    spans = qwen_token_spans(folder)
    return lambda text: count_tokens(text, spans)


def budget(
    tables: list[Table],
    dictionary: Dictionary,
    samples: dict[str, SqlResult] | None,
    count=None,
) -> list[dict]:
    """The cost of each layer in tokens, adding the layers one by one.

    In:  the tables, the dictionary, the sample rows, and a function text -> tokens (None:
         the Qwen3-8B tokenizer; the tests pass a fake).
    Out: one row per layer: its name, the tokens of the schema text with the layers up to
         it ("schema"), what this layer added ("added"), and the whole system prompt
         ("prompt": rules + schema, what is sent with EVERY question).
    """
    count = count or qwen_counter()
    rows, previous = [], 0
    for i, layer in enumerate(LAYERS):
        text = build_context(tables, dictionary, LAYERS[: i + 1], samples)
        tokens = count(text)
        prompt = count(system_prompt(tables, context=text))
        rows.append({"layer": layer, "schema": tokens, "added": tokens - previous,
                     "prompt": prompt})  # fmt: skip
        previous = tokens
    return rows


# ---------------------------------------------------------------------------------------------
# 5. Checking the dictionary against the database.
# ---------------------------------------------------------------------------------------------


def check_dictionary(dictionary: Dictionary, tables: list[Table]) -> list[str]:
    """Compare the dictionary with the schema read from the database.

    In:  the dictionary and the tables (read_schema).
    Out: a list of problems, empty when every table and column of the dictionary exists,
         and every column of the schema has a description.
    """
    problems = []
    real = {t.name: {name for name, _ in t.columns} for t in tables}
    for name, info in dictionary.tables.items():
        if name not in real:
            problems.append(f"{name}: in the dictionary, but not a table the model may read")
            continue
        for column in info.columns:
            if column not in real[name]:
                problems.append(f"{name}.{column}: in the dictionary, but not in the table")
    for name, columns in real.items():
        if name not in dictionary.tables:
            problems.append(f"{name}: a table without a description")
            continue
        for column in sorted(columns - set(dictionary.tables[name].columns)):
            problems.append(f"{name}.{column}: a column without a description")
    return problems


def check_values(dictionary: Dictionary, runner=None, conn=None) -> list[str]:
    """Compare every value list of the dictionary with the values in the data.

    In:  the dictionary, the function that runs a query (None: run_sql), a connection.
    Out: a list of problems: a value in the data that the list lacks (the model would never
         write it), or a value in the list that the data lack (the model would filter on
         something that returns 0 rows, the mistake this list exists to prevent).
    """
    run = runner or run_sql
    problems = []
    for table in dictionary.tables.values():
        for column in table.columns.values():
            if column.values is None:
                continue
            sql = f"SELECT DISTINCT {column.name} FROM {table.name}"
            result = run(sql, timeout_s=DEFAULT_TIMEOUT_S, limit=1000, conn=conn)
            if not result.ok:
                problems.append(f"{table.name}.{column.name}: {result.error}")
                continue
            in_data = {str(row[0]) for row in result.rows if row[0] is not None}
            listed = {str(v) for v in column.values}
            if in_data - listed:
                problems.append(f"{table.name}.{column.name}: missing from the list: "
                                f"{sorted(in_data - listed)}")  # fmt: skip
            if listed - in_data:
                problems.append(f"{table.name}.{column.name}: listed but not in the data: "
                                f"{sorted(listed - in_data)}")  # fmt: skip
    return problems


# ---------------------------------------------------------------------------------------------
# The command line.
# ---------------------------------------------------------------------------------------------


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="command", required=True)
    show = sub.add_parser("show", help="print the schema text for some layers")
    show.add_argument("--layers", default=",".join(LAYERS), help="names,descriptions,...")
    sub.add_parser("budget", help="tokens of each layer")
    sub.add_parser("check", help="compare the dictionary with the database")
    args = parser.parse_args()

    dictionary = load_dictionary(numbers=PRODUCT_NUMBERS)  # what the product's prompt reads
    with reader_connect(connect_timeout=5) as conn:  # one login for the whole command
        tables = read_schema(conn)
        if args.command == "check":
            problems = check_dictionary(dictionary, tables) + check_values(dictionary, conn=conn)
            for problem in problems:
                print("PROBLEM", problem)
            columns = sum(len(t.columns) for t in dictionary.tables.values())
            lists = sum(c.values is not None for t in dictionary.tables.values()
                        for c in t.columns.values())  # fmt: skip
            print(f"{len(dictionary.tables)} tables, {columns} columns, {lists} value lists, "
                  f"{len(dictionary.definitions)} definitions: {len(problems)} problems")  # fmt: skip
            sys.exit(1 if problems else 0)
        layers = args.layers.split(",") if args.command == "show" else LAYERS
        samples = read_samples(tables, conn=conn) if "samples" in layers else None
    if args.command == "show":
        print(build_context(tables, dictionary, layers, samples))
        return
    print(f"{'layer':<14} {'added':>7} {'schema':>7} {'prompt':>7}")
    for row in budget(tables, dictionary, samples):
        print(f"{row['layer']:<14} {row['added']:>7} {row['schema']:>7} {row['prompt']:>7}")


if __name__ == "__main__":
    main()
