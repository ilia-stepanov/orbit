"""Text-to-SQL, version one: a question in plain English goes in, a table comes out.

The model reads the question and the names of the shop's tables and columns, and writes one
SQL query. The safe tool of 'A safe SQL tool' checks and runs it. When the check or the
database says no, the model sees its query and the error, and tries again (the repair loop).

How to run it, from the project folder (~/orbit), with the model server and the database
running, and the reader account set up (`uv run python -m orbit.text_to_sql.safe_sql
setup-role`):

    uv run python -m orbit.text_to_sql.generate "How many orders were delivered?"
    uv run python -m orbit.text_to_sql.generate --schema            # what the model sees
    uv run python -m orbit.text_to_sql.generate --show-prompt "How many sellers are in SP?"
    uv run python -m orbit.text_to_sql.generate --format json "..."  # JSON instead of a fence
    uv run python -m orbit.text_to_sql.generate --server http://127.0.0.1:8102 "..."
    POSTGRES_DB=orbit_p10 uv run python -m orbit.text_to_sql.generate "..."   # another database

From Python:

    from orbit.text_to_sql.generate import ask
    answer = ask("How many orders were placed last month?")
    print(answer.sql)                  # the query that ran
    print(answer.result.as_text())     # the table
    print(len(answer.attempts))        # 1 if the first query worked, more if it was repaired

What this script does:
    1. It reads the schema the model will see: for every table on the safe tool's allow-list,
       its name and the names and types of its columns, from information_schema (the tables
       in which PostgreSQL describes its own tables). Nothing else: no descriptions, no
       example rows, no example queries. Those come in later iterations ('The schema as
       context', 'Examples that fit the question').
    2. It writes the prompt: the dialect (PostgreSQL), the shop's "today" (2018-09-01, because
       the data end in 2018), the rules of the answer, the schema, and the question.
    3. It asks the model, and cuts the SQL out of the reply: out of a ```sql code block (the
       default), or out of a JSON object {"sql": "..."} that the server enforces.
    4. It runs the SQL with the safe tool (run_sql): the check, the reader account, a READ
       ONLY transaction, the time limit and the row limit.
    5. If there was no SQL in the reply, or the check refused it, or the database returned
       an error, it shows the model its own query and the error, and asks for a corrected
       query. At most MAX_TRIES tries in all.
    6. It returns an Answer: the question, the final SQL, the result table, every attempt
       with its error, and the time spent in the model and in the database.
    Every reply of the model is kept in a cache file, so asking the same thing again costs
    no model time (the key is the model's name plus the whole request).

Words used below:
    text-to-SQL     turning a question in plain English into a SQL query, running it, and
                    showing the result
    SQL dialect     one database's own way of writing SQL. The core is shared, but dates,
                    text functions, quoting and limits differ: PostgreSQL writes
                    date_trunc('month', t) and LIMIT 5, SQL Server writes DATEADD(...) and
                    TOP 5, MySQL writes DATE_FORMAT(...) and quotes names with `backticks`
    schema          the description of a database: its tables and their columns
    information_schema  the standard set of tables in which a database describes itself
    prompt          the text sent to the model; the system prompt holds the standing rules
    code fence      ```sql ... ```: how chat models mark a block of code in their replies
    structured output   an answer in an exact shape (here a JSON object with one field,
                    "sql") that the server enforces while the model writes
    execution error an error that comes back when the query runs, such as
                    column "x" does not exist
    repair loop     show the model its query and the error, let it write the query again
    self-correction a model fixing its own output after it is told what was wrong
    cache           a store of replies already received, looked up by the request
"""

import argparse
import re
import sys
import time
from dataclasses import dataclass, field
from datetime import date
from typing import Literal

from pydantic import BaseModel

from orbit.data.shop_db import PROJECT
from orbit.llm.chat import SystemPrompt
from orbit.llm.structured import NotValid, parse
from orbit.text_to_sql.safe_sql import (
    ALLOWED_TABLES,
    DEFAULT_ROW_LIMIT,
    DEFAULT_TIMEOUT_S,
    LAYER_CONNECTION,
    SqlResult,
    reader_connect,
    run_sql,
)

# ---------------------------------------------------------------------------------------------
# The settings.
# ---------------------------------------------------------------------------------------------

# The shop's "today". The Olist data run from September 2016 to October 2018, but the last
# full day of orders is 29 August 2018 (after it come 25 stray orders, up to October). A
# question such as "How many orders were placed last month?" needs a today: with the real
# date (CURRENT_DATE) the answer would be zero, because the shop has no orders after 2018.
# We fix today at 1 September 2018, so "last month" is August 2018, the last full month.
SHOP_TODAY = date(2018, 9, 1)

# How many tries in all: the first query and up to two repairs. In our runs every repair
# that worked, worked at the second try; when the second try failed, the third failed too
# (see the page). More tries would only cost time.
MAX_TRIES = 3

# The longest reply we let the model write, in tokens (small pieces of text). The longest
# reply in our runs had 149 tokens; 600 leaves room, and a reply cut off at the limit is treated
# as "no SQL" and repaired.
MAX_TOKENS = 600

# Where our model server listens (the page tells you to start it on port 8000).
DEFAULT_SERVER = "http://127.0.0.1:8000"

# The cache of model replies: one JSON line per reply, in data/ (which git does not keep).
CACHE_FILE = PROJECT / "data" / "text_to_sql" / "model-cache.jsonl"

# The two ways to get the SQL out of the model's reply (theory part 4 of the page):
#   "fence"  the model writes free text, and we cut out its ```sql code block
#   "json"   the server enforces a JSON object {"sql": "..."} (structured output)
ReplyFormat = Literal["fence", "json"]


# ---------------------------------------------------------------------------------------------
# 1. The schema as the model sees it in version one: names (and types) only.
# ---------------------------------------------------------------------------------------------


@dataclass(frozen=True)
class Table:
    """One table as the model sees it: its name and its columns as (name, type) pairs."""

    name: str
    columns: tuple[tuple[str, str], ...]


# The columns of the allowed tables, in the order they were created. `%s` is a parameter:
# psycopg sends the list of names apart from the SQL ('A safe SQL tool', part 2).
SCHEMA_SQL = """
    SELECT table_name, column_name, data_type, udt_name
    FROM information_schema.columns
    WHERE table_schema = 'public' AND table_name = ANY(%s)
    ORDER BY table_name, ordinal_position
"""


def short_type(data_type: str, udt_name: str) -> str:
    """A column's type, written short, the way a person writes it in PostgreSQL.

    In:  information_schema's data_type ("timestamp without time zone", "ARRAY", ...) and
         udt_name, the type's internal name ("timestamp", "_text" for a list of texts, ...).
    Out: "timestamp", "timestamptz", "text[]", "numeric", ...
    """
    if data_type == "ARRAY":
        return udt_name.lstrip("_") + "[]"  # "_text" is PostgreSQL's name for text[]
    return {
        "timestamp without time zone": "timestamp",
        "timestamp with time zone": "timestamptz",
        "character varying": "varchar",
    }.get(data_type, data_type)


def read_schema(conn=None, tables=ALLOWED_TABLES) -> list[Table]:
    """Read the tables and columns that the model may use, from the database itself.

    In:  an open connection (as orbit_reader, from reader_connect(); None opens one), and
         the names of the tables (by default the safe tool's allow-list).
    Out: the tables, sorted by name, each with its columns in the order of the table.
    Reading the schema from the database, instead of writing it by hand, means it can never
    describe a column that does not exist. This query goes straight to the database and not
    through run_sql(): it is our own fixed SQL, not the model's, and the check would refuse
    information_schema on purpose (only the shop's tables are on its allow-list).
    """
    own = conn is None
    conn = conn or reader_connect(connect_timeout=5)
    try:
        rows = conn.execute(SCHEMA_SQL, [sorted(tables)]).fetchall()
        conn.rollback()  # end the reading transaction at once; we changed nothing
    finally:
        if own:
            conn.close()
    columns: dict[str, list[tuple[str, str]]] = {}
    for table, column, data_type, udt_name in rows:
        columns.setdefault(table, []).append((column, short_type(data_type, udt_name)))
    return [Table(name, tuple(cols)) for name, cols in sorted(columns.items())]


def schema_text(tables: list[Table], types: bool = True) -> str:
    """The schema as text for the prompt: one line per table.

    In:  the tables, and whether to write each column's type.
    Out: for example "orders(order_id text, order_status text, order_purchase_timestamp
         timestamp, ...)" (types=True) or "orders(order_id, order_status, ...)".
    The types cost few tokens (our whole prompt is 517 tokens with them, 441 without), and
    they tell the model which columns hold dates (so date_trunc works on them) and which
    hold numbers or text.
    """
    lines = []
    for table in tables:
        cols = ", ".join(f"{name} {kind}" if types else name for name, kind in table.columns)
        lines.append(f"{table.name}({cols})")
    return "\n".join(lines)


# ---------------------------------------------------------------------------------------------
# 2. The prompt.
# ---------------------------------------------------------------------------------------------

# The system prompt of version one. Each line answers something the model would otherwise
# guess: which database (so which dialect), which day is today, what to write, and how to
# hand the query over. The {placeholders} are filled in by system_prompt().
PROMPT = SystemPrompt(
    name="text-to-sql",
    version=1,
    text=(
        "You write SQL queries that answer questions about the database of an online shop.\n"
        "{dialect}"
        "{today}"
        "Write exactly one query (a SELECT; WITH is allowed) that answers the question.\n"
        "Use only the tables and columns listed below.\n"
        "{reply}\n"
        "\n"
        "Tables, with their columns:\n"
        "{schema}"
    ),
)

# The line that names the dialect, with a few words of PostgreSQL that other dialects write
# differently, so the model knows what "PostgreSQL" means in practice.
DIALECT_LINE = (
    "The database is PostgreSQL. Write PostgreSQL SQL only: for example date_trunc(), "
    "EXTRACT(), interval '7 days', LIMIT; never DATEADD, DATEDIFF, TOP, IFNULL or backticks.\n"
)

# How to hand the query over, for each reply format.
REPLY_LINES = {
    "fence": "Answer with the query in one ```sql code block, and nothing else.",
    "json": 'Answer with one JSON object of the form {"sql": "<the query>"}, and nothing else.',
}


def today_line(today: date | None) -> str:
    """The line that fixes the shop's today, or "" when today is None (to measure without)."""
    if today is None:
        return ""
    return (
        f"Today is {today.isoformat()}: use this date for words such as today, last week or "
        "last month, never CURRENT_DATE or now(), because the shop's data end in 2018.\n"
    )


def system_prompt(
    tables: list[Table],
    types: bool = True,
    dialect: bool = True,
    today: date | None = SHOP_TODAY,
    reply_format: ReplyFormat = "fence",
    context: str | None = None,
) -> str:
    """The system prompt of version one, filled in.

    In:  the tables; and four switches, so that the lab of the page can measure each part:
         types (write column types), dialect (name PostgreSQL), today (the shop's date, or
         None for no date), reply_format ("fence" or "json"); and context: a ready schema
         text that replaces schema_text(tables, types), such as the layered description of
         'The schema as context' (None: version one's names and types).
    Out: the text of the system message.
    """
    return PROMPT.text.format(
        dialect=DIALECT_LINE if dialect else "",
        today=today_line(today),
        reply=REPLY_LINES[reply_format],
        schema=context if context is not None else schema_text(tables, types),
    )


def example_turns(
    examples: list[tuple[str, str]], reply_format: ReplyFormat = "fence"
) -> list[dict]:
    """Solved examples written as earlier turns of the chat ('Examples that fit the question').

    In:  (question, SQL) pairs, and the reply format.
    Out: for each pair a user message with the question and an assistant message with the
         SQL, written exactly as the model is asked to answer (a ```sql block, or the JSON
         object), as if it had already answered these questions right. The real question
         comes after them, so the examples also show the form of the answer.
    """
    turns = []
    for question, sql in examples:
        if reply_format == "json":
            reply = SqlReply(sql=sql).model_dump_json()
        else:
            reply = f"```sql\n{sql}\n```"
        turns += [{"role": "user", "content": question}, {"role": "assistant", "content": reply}]
    return turns


# ---------------------------------------------------------------------------------------------
# 3. From the reply to the SQL.
# ---------------------------------------------------------------------------------------------


class SqlReply(BaseModel):
    """The form of a JSON reply: one field, the query. Pydantic writes its JSON schema,
    {"type": "object", "properties": {"sql": {"type": "string"}}, "required": ["sql"]},
    which the server enforces while the model writes ('Structured output')."""

    sql: str


# A code fence: three backticks, maybe a language name, the code, three backticks.
# re.DOTALL lets "." match line breaks too, so the code can span many lines.
FENCE = re.compile(
    r"```[ \t]*(?:sql|postgresql|postgres|pgsql)?[ \t]*\n?(.*?)```", re.DOTALL | re.IGNORECASE
)
# A reply with no fence that is a bare query: it starts with SELECT or WITH.
BARE_QUERY = re.compile(r"^\s*(SELECT|WITH)\b", re.IGNORECASE)


def extract_sql(text: str, reply_format: ReplyFormat = "fence") -> str:
    """Cut the SQL out of the model's reply.

    In:  the reply's text, and the format we asked for.
    Out: the SQL, without spaces around it.
    Raises NotValid (the error of 'Structured output') with a message for the model when the
    reply holds no SQL: no code block and no bare SELECT, or JSON that does not fit the form.
    """
    if reply_format == "json":
        # parse() checks the syntax (is it JSON?) and the form (is there a text "sql"?).
        sql = parse(text, SqlReply, tidy=True).sql.strip()
    else:
        found = FENCE.search(text)
        if found:
            sql = found.group(1).strip()
        elif BARE_QUERY.match(text):
            sql = text.strip()  # the model forgot the fence but wrote only the query
        else:
            raise NotValid("Your answer contains no SQL code block (```sql ... ```).")
    if not sql:
        raise NotValid("Your answer contains an empty query.")
    return sql


# ---------------------------------------------------------------------------------------------
# 4. The answer, and every try on the way.
# ---------------------------------------------------------------------------------------------


@dataclass
class Attempt:
    """One try: what the model wrote, the SQL cut out of it, and what happened.

    reply          the model's whole reply
    sql            the SQL cut out of it ("" if there was none)
    error          what went wrong ("" when the query ran)
    stopped_by     who said no: "reply" (no SQL in the reply), or the safe tool's layer
                   (check, database error, timeout, ...); "" when the query ran
    model_seconds  how long the model took to write the reply (when it was really asked:
                   a reply from the cache keeps the time it took the first time)
    db_seconds     how long the database took (0 when the query never reached it)
    cached         True when the reply came from the cache
    """

    reply: str
    sql: str
    error: str = ""
    stopped_by: str = ""
    model_seconds: float = 0.0
    db_seconds: float = 0.0
    cached: bool = False

    @property
    def ok(self) -> bool:
        return not self.error


@dataclass
class Answer:
    """What ask() returns: the question, the final SQL and its table, and the way there.

    question       the question in plain English
    sql            the query that ran last, as the safe tool ran it ("" if none ran)
    result         the safe tool's SqlResult of the last try (None if no SQL was ever found)
    attempts       every try, in order; one when the first query worked
    """

    question: str
    sql: str = ""
    result: SqlResult | None = None
    attempts: list[Attempt] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        """True when a query ran (it may still be the wrong query: no code can tell)."""
        return self.result is not None and self.result.ok

    @property
    def repaired(self) -> bool:
        """True when the query ran only after at least one repair."""
        return self.ok and len(self.attempts) > 1

    @property
    def model_seconds(self) -> float:
        return sum(a.model_seconds for a in self.attempts)

    @property
    def db_seconds(self) -> float:
        return sum(a.db_seconds for a in self.attempts)

    def as_text(self, max_rows: int = 20) -> str:
        """The answer as text: every try with its error, the final SQL and the table."""
        lines = [f"Question: {self.question}", ""]
        for number, attempt in enumerate(self.attempts, start=1):
            outcome = "ran" if attempt.ok else f"{attempt.stopped_by}: {attempt.error}"
            cached = ", cached" if attempt.cached else ""
            lines.append(
                f"Try {number} (model {attempt.model_seconds:.1f} s{cached}, "
                f"database {attempt.db_seconds:.3f} s): {outcome}"
            )
            lines.append("    " + (attempt.sql or attempt.reply).replace("\n", "\n    "))
        lines.append("")
        if self.ok:
            lines += ["SQL:", self.sql, "", self.result.as_text(max_rows)]
        else:
            lines.append(f"No answer after {len(self.attempts)} tries.")
        lines.append(
            f"\nTries: {len(self.attempts)}, model {self.model_seconds:.1f} s, "
            f"database {self.db_seconds:.3f} s"
        )
        return "\n".join(lines)


# ---------------------------------------------------------------------------------------------
# 5. Asking: the question, the query, the safe run, and the repair loop.
# ---------------------------------------------------------------------------------------------


def repair_message(attempt: Attempt, reply_format: ReplyFormat, hint: str = "") -> str:
    """The message that sends an error back to the model: its query, the error, the rule.

    In:  the failed attempt, the reply format, and an optional hint: one or two sentences
         that say which rule of PostgreSQL the query broke and how to write it instead
         ('Where the SQL goes wrong', orbit.text_to_sql.repair). "" (the default): no hint,
         the message of the earlier pages, word for word.
    Out: for example
         'The query failed.\\nQuery: SELECT ...\\nError (database error): column "x" does
         not exist\\nWrite the corrected query. Answer with ...'
    The message repeats the query and gives the error word for word, PostgreSQL's hint
    included: specific feedback is what lets the model change something. At temperature 0,
    "wrong, try again" would get the same query back.
    """
    if attempt.stopped_by == "reply":
        problem = f"Your answer could not be used: {attempt.error}"
    else:
        problem = (
            f"The query failed.\nQuery: {attempt.sql}\n"
            f"Error ({attempt.stopped_by}): {attempt.error}"
        )
    if hint:
        problem = f"{problem}\nHint: {hint}"
    return f"{problem}\nWrite the corrected query. {REPLY_LINES[reply_format]}"


def ask(
    question: str,
    client=None,
    *,
    schema: list[Table] | None = None,
    conn=None,
    reply_format: ReplyFormat = "fence",
    types: bool = True,
    dialect: bool = True,
    today: date | None = SHOP_TODAY,
    max_tries: int = MAX_TRIES,
    timeout_s: float = DEFAULT_TIMEOUT_S,
    limit: int = DEFAULT_ROW_LIMIT,
    temperature: float = 0.0,
    runner=None,
    context: str | None = None,
    examples: list[tuple[str, str]] | None = None,
    repair_hints=None,
) -> Answer:
    """Answer one question with SQL: ask the model, run its query safely, repair on error.

    In:  question: the question in plain English;
         client: anything with post(path, body) -> dict, such as ModelClient, the caching
                 client of make_client(), or a fake in the tests (None: make_client());
         schema: the tables the model sees (None: read them with read_schema(conn));
         conn: an open orbit_reader connection to reuse (None: run_sql opens one per query);
         reply_format, types, dialect, today: the parts of the prompt (see system_prompt);
         max_tries: how many tries in all; timeout_s and limit: passed to run_sql;
         temperature: 0 means the model always picks its most likely next token;
         runner: the function that runs a query, with run_sql's arguments (None: run_sql;
                 the exam of 'An exam made of your own queries' passes run_sql with a cache
                 of results in front, so a repeated exam does not run the same SQL again);
         context: a ready schema text for the prompt (from 'The schema as context':
                 schema_context.build_context); None: version one's names and types;
         examples: solved (question, SQL) pairs, shown as earlier chat turns before the
                 question (from 'Examples that fit the question': examples.select); None or
                 an empty list: no examples, the very prompt of the earlier pages;
         repair_hints: a function (sql, error) -> hint, such as repair.hinter(schema) of
                 'Where the SQL goes wrong'; its hint is added to every repair message.
                 None: no hints, the repair messages of the earlier pages.
    Out: an Answer. It does not raise for a bad query: errors are inside its attempts. It
         raises only when the model cannot be reached (ModelUnavailable from the client).
    """
    client = client or make_client()
    if context is None:  # a ready context text needs no schema read from the database
        schema = schema if schema is not None else read_schema(conn)
    # The conversation: the standing rules with the schema, the solved examples (if any) as
    # earlier turns, then the question.
    system = system_prompt(schema or [], types, dialect, today, reply_format, context)
    messages = [
        {"role": "system", "content": system},
        *example_turns(examples or [], reply_format),
        {"role": "user", "content": question},
    ]
    answer = Answer(question=question)
    for _ in range(max_tries):
        body = {"messages": messages, "temperature": temperature, "max_tokens": MAX_TOKENS}
        if reply_format == "json":
            # Structured output: the server lets the model write only JSON of this form.
            schema_of_reply = SqlReply.model_json_schema()
            body["response_format"] = {
                "type": "json_schema",
                "json_schema": {"name": "SqlReply", "schema": schema_of_reply},
            }
        attempt, result = one_try(client, body, reply_format, conn, timeout_s, limit, runner)
        answer.attempts.append(attempt)
        if result is not None:
            # The last query that reached the safe tool, and what came back.
            answer.result, answer.sql = result, result.sql
        if attempt.ok:
            break
        if attempt.stopped_by == LAYER_CONNECTION:
            break  # the database is down or the password is wrong: no new query will help
        # The repair: the server remembers nothing (it is stateless), so the next request
        # carries the whole conversation, the model's own reply, and what was wrong with it,
        # with a hint about the broken rule when a function for hints was given.
        hint = repair_hints(attempt.sql, attempt.error) if repair_hints else ""
        messages = messages + [
            {"role": "assistant", "content": attempt.reply},
            {"role": "user", "content": repair_message(attempt, reply_format, hint)},
        ]
    return answer


def one_try(
    client,
    body: dict,
    reply_format: ReplyFormat,
    conn,
    timeout_s: float,
    limit: int,
    runner=None,
) -> tuple[Attempt, SqlResult | None]:
    """One try: ask the model, cut out the SQL, run it with the safe tool.

    In:  the client, the request body, the reply format, the connection, the limits, and
         the function that runs the query (None: run_sql).
    Out: the Attempt, and the safe tool's SqlResult (None when the reply held no SQL).
    """
    started = time.perf_counter()
    reply = client.post("/v1/chat/completions", body)
    model_seconds, cached = time.perf_counter() - started, False
    calls = getattr(client, "calls", None)  # the caching client keeps a list of its calls
    if calls:
        model_seconds, cached = calls[-1].seconds, calls[-1].reused
    choice = reply["choices"][0]
    text = choice["message"]["content"] or ""
    try:
        if choice.get("finish_reason") == "length":
            raise NotValid(f"The answer was cut off after {MAX_TOKENS} tokens; write less.")
        sql = extract_sql(text, reply_format)
    except NotValid as problem:
        return Attempt(text, "", str(problem), "reply", model_seconds, 0.0, cached), None
    run = runner or run_sql  # looked up now, so a test can replace run_sql in this module
    result = run(sql, timeout_s=timeout_s, limit=limit, conn=conn)
    attempt = Attempt(
        text,
        result.sql,
        result.error,
        "" if result.ok else result.stopped_by,
        model_seconds,
        result.seconds,
        cached,
    )
    return attempt, result


# ---------------------------------------------------------------------------------------------
# 6. The model client, with a cache in front of it.
# ---------------------------------------------------------------------------------------------


def server_model(server: str) -> str:
    """The name of the model the server serves (GET /v1/models), for the cache keys.

    Exits with a clear message when the server does not answer.
    """
    import httpx  # the HTTP library of the model client

    try:
        return httpx.get(server + "/v1/models", timeout=5).json()["data"][0]["id"]
    except httpx.HTTPError as error:
        sys.exit(f"The model server at {server} does not answer ({error!r}): start it first.")


def make_client(server: str = DEFAULT_SERVER, fresh: bool = False, cache_file=CACHE_FILE):
    """The client ask() uses by default: ModelClient (timeouts, retries) behind a cache.

    In:  the server's address; fresh=True asks the model again even when the cache has the
         reply; the cache file (None: a cache in memory only).
    Out: a CachingClient from 'The eval harness and the gate'. Its key for a request is the
         SHA-256 fingerprint of the model's name, the path and the whole request body, so
         a changed prompt, schema or setting is a new key and is really asked.
    """
    from orbit.evals.harness import CachingClient, ModelCache
    from orbit.llm.client import ModelClient

    model = server_model(server)
    return CachingClient(ModelClient(server=server).post, ModelCache(cache_file), model, fresh)


# ---------------------------------------------------------------------------------------------
# The command line.
# ---------------------------------------------------------------------------------------------


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("question", nargs="?", help="the question, in quotes")
    parser.add_argument("--server", default=DEFAULT_SERVER, help="the model server")
    parser.add_argument("--format", choices=["fence", "json"], default="fence")
    parser.add_argument("--tries", type=int, default=MAX_TRIES, help="tries in all")
    parser.add_argument("--limit", type=int, default=DEFAULT_ROW_LIMIT, help="most rows")
    parser.add_argument("--rows", type=int, default=20, help="rows to print")
    parser.add_argument("--names-only", action="store_true", help="no column types")
    parser.add_argument("--fresh", action="store_true", help="ask again, ignore the cache")
    parser.add_argument("--schema", action="store_true", help="print the schema and stop")
    parser.add_argument("--show-prompt", action="store_true", help="print the system prompt")
    args = parser.parse_args()

    with reader_connect(connect_timeout=5) as conn:  # one login for the whole run
        schema = read_schema(conn)
        if args.schema:
            print(schema_text(schema, types=not args.names_only))
            return
        if not args.question:
            parser.error("give a question in quotes, or --schema")
        if args.show_prompt:
            print(system_prompt(schema, not args.names_only, reply_format=args.format))
            print("-" * 60)
        answer = ask(
            args.question,
            make_client(args.server, args.fresh),
            schema=schema,
            conn=conn,
            reply_format=args.format,
            types=not args.names_only,
            max_tries=args.tries,
            limit=args.limit,
        )
    print(answer.as_text(args.rows))
    sys.exit(0 if answer.ok else 1)


if __name__ == "__main__":
    main()
