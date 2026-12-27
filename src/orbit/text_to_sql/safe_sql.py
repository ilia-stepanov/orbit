"""The safe SQL tool: the fence around every query the assistant runs on the shop's database.

Soon a language model will write SQL for us. A model makes mistakes, and it can be talked into
writing harmful SQL by a clever question or by text hidden in the data. So before the model
writes a single query, this module builds the fence. A query must pass five layers, and each
layer works even when the layer before it has failed:

    layer 1  the check     code reads the query with a SQL parser before anything runs
    layer 2  the account   the query runs as orbit_reader, an account that may only read
    layer 3  read-only     inside a READ ONLY transaction, which refuses every change
    layer 4  the timeout   statement_timeout stops a query that runs too long
    layer 5  the row limit at most `limit` rows come back, and the result says it was cut

How to run it, from the project folder (~/orbit), with the database container running. The
commands read the password of the reader account from the variable ORBIT_READER_PASSWORD
(in .env, or set in the shell for one command):

    uv run python -m orbit.text_to_sql.safe_sql setup-role     # once: create the account
    uv run python -m orbit.text_to_sql.safe_sql check "SELECT count(*) FROM orders"
    uv run python -m orbit.text_to_sql.safe_sql run "SELECT order_status, count(*)
        FROM orders GROUP BY 1 ORDER BY 2 DESC"
    uv run python -m orbit.text_to_sql.safe_sql demo           # throw attacks at the fence
    uv run python -m orbit.text_to_sql.safe_sql library        # run the question library
    POSTGRES_DB=orbit_107 uv run python -m orbit.text_to_sql.safe_sql demo   # another database

What this script does:
    1. setup-role: as the owner of the database (the account in POSTGRES_USER), it creates
       the account orbit_reader, or gives it the new password if it exists, and lets it
       connect, see the schema public and read its tables, now and in future. Nothing else.
       Running it twice gives the same result.
    2. check: it parses the query with sqlglot and says whether it may run, and if not, why.
    3. run: it checks the query, connects as orbit_reader, starts a READ ONLY transaction,
       sets the time limit, fetches at most limit + 1 rows, rolls back, and prints the result
       or the reason it was stopped. Errors come back as values, never as crashes, so the
       next iteration can show them to the model and let it try again.
    4. demo: it sends a list of dangerous queries through the fence and prints which layer
       stopped each one; then it switches off the layers in front, one at a time, to show
       that each layer holds on its own.
    5. library: it runs every query of the question library through the fence and prints how
       many pass, the slowest ones, and which answers are longer than the row limit.

Words used below:
    query           a question to the database, written in SQL (the language of databases)
    statement       one command of SQL; a query is a statement that only reads (SELECT)
    parser          a program that reads text and turns it into a tree of its parts, the way
                    a grammar lesson splits a sentence into subject, verb and object
    sqlglot         a parser for SQL written in pure Python (MIT license); read="postgres"
                    tells it to read PostgreSQL's way of writing SQL
    syntax tree     the tree the parser builds: a SELECT node, under it its columns, its
                    FROM with the tables, its WHERE with the condition, and so on
    CTE             a named step written with WITH name AS (...), used by the query below it
    role / account  a user of PostgreSQL; a role with LOGIN can connect
    GRANT           the SQL command that gives a role a right, such as SELECT on a table
    transaction     a group of commands that the database makes all together or not at all;
                    rollback throws it away, so nothing can stay changed
    READ ONLY       a transaction in which the database refuses every change
    statement_timeout   a PostgreSQL setting that cancels a statement running longer than it
    server-side cursor  a query whose rows wait in the database until we fetch them, a few
                    at a time; so a query with a million rows sends us only the rows we ask for
    allow-list      a list of what is permitted; everything else is refused
    deny-list       a list of what is forbidden; everything else is permitted
    SQLSTATE        a five-character code that names a PostgreSQL error, such as 42501
    dataclass       a Python class that only holds named values, written in a few lines
"""

import argparse
import logging
import os
import statistics
import sys
import time
from dataclasses import dataclass

import sqlglot
from sqlglot import exp
from sqlglot.errors import ParseError, TokenError
from sqlglot.optimizer.scope import traverse_scope

from orbit.data.shop_db import ENV_FILE, SHOP_TABLES, connection_settings, read_env_file

# sqlglot writes a warning when it meets a command it does not understand (such as VACUUM)
# and reads it as a plain "Command". We refuse those anyway, so the warning is only noise.
logging.getLogger("sqlglot").setLevel(logging.ERROR)

# ---------------------------------------------------------------------------------------------
# The settings of the fence.
# ---------------------------------------------------------------------------------------------

READER_ROLE = "orbit_reader"  # the assistant's own account in PostgreSQL
PASSWORD_VARIABLE = "ORBIT_READER_PASSWORD"  # where its password comes from (.env or shell)
EXAMPLE_PASSWORD = "change-me-reader"  # the value in .env.example: replace it with your own

# The longest a query may run. The heaviest queries of the question library took up to about
# 10 seconds on our server (see the page), so 30 seconds leaves room for a busy moment. An
# assistant that answers people could use less; the exam needs every library query to finish.
DEFAULT_TIMEOUT_S = 30.0
# The most rows a query returns. A person reads a few dozen rows, and a model needs even fewer.
# The exam, which compares whole answers, asks for more (the longest answer has 10,063 rows).
DEFAULT_ROW_LIMIT = 1000
# A query longer than this is refused before parsing. The longest library query has 1,802
# characters; a model that writes 20,000 characters is not answering a question.
MAX_SQL_CHARS = 20_000

# The allow-list of tables: the nine tables of the shop, plus the two made-up tables that the
# question library reads: `events` (orbit.data.visits) and `customer_contacts`
# (orbit.data.contacts). Only these, only in the schema public. Not PostgreSQL's own tables
# (pg_catalog, information_schema), which any account may read.
ALLOWED_TABLES = frozenset({table.name for table in SHOP_TABLES} | {"events", "customer_contacts"})
ALLOWED_SCHEMAS = frozenset({"", "public"})  # "" means the query did not name a schema

# The deny-list of functions. Each of these does something a question about the shop never
# needs: waits (pg_sleep), reads files of the server (pg_read_file), connects to another
# database (dblink), changes a setting such as the time limit (set_config), stops other
# connections (pg_terminate_backend), runs SQL hidden inside a text (query_to_xml), or writes
# (nextval, the large-object functions lo_*). A deny-list can never be complete; see the page.
DENIED_FUNCTIONS = frozenset(
    {
        "set_config",
        "current_setting",
        "query_to_xml",
        "query_to_xmlschema",
        "query_to_xml_and_xmlschema",
        "cursor_to_xml",
        "cursor_to_xmlschema",
        "table_to_xml",
        "table_to_xmlschema",
        "table_to_xml_and_xmlschema",
        "schema_to_xml",
        "database_to_xml",
        "nextval",
        "setval",
        "currval",
        "lastval",
        "txid_current",
        "dblink",
    }
)
# Whole families of functions, by the start of their name: all of PostgreSQL's pg_ functions
# (pg_sleep, pg_read_file, pg_terminate_backend, pg_advisory_lock, ...), the large objects
# (lo_import, lo_export, ...) and the dblink extension (dblink_exec, ...).
DENIED_PREFIXES = ("pg_", "lo_", "dblink")

# Nodes of the syntax tree that mean "this changes something" or "this is not a query".
# None of them may appear ANYWHERE in the tree, not even deep inside a CTE.
FORBIDDEN_NODES = (
    exp.Insert,  # INSERT, also inside WITH ... AS (INSERT ... RETURNING ...)
    exp.Update,
    exp.Delete,
    exp.Merge,
    exp.Create,  # CREATE TABLE, CREATE TABLE AS SELECT, CREATE FUNCTION ...
    exp.Drop,
    exp.Alter,
    exp.TruncateTable,
    exp.Copy,  # COPY ... TO a file or a program
    exp.Grant,
    exp.Revoke,
    exp.Set,  # SET statement_timeout = 0
    exp.Transaction,  # BEGIN
    exp.Commit,
    exp.Rollback,
    exp.Into,  # SELECT ... INTO new_table: creates a table
    exp.Lock,  # SELECT ... FOR UPDATE / FOR SHARE: locks rows
    exp.Command,  # anything sqlglot does not know (VACUUM, DO, CALL, EXPLAIN ...)
)

# The layers, as they appear in a result's `stopped_by`.
LAYER_CHECK = "check"
LAYER_ACCOUNT = "account"
LAYER_READ_ONLY = "read-only transaction"
LAYER_TIMEOUT = "timeout"
LAYER_ROW_LIMIT = "row limit"
LAYER_DATABASE = "database error"  # an honest mistake in the query, such as a wrong column
LAYER_CONNECTION = "connection"  # the account could not log in, or the database is down

# SQLSTATE codes of the errors that the layers raise in PostgreSQL.
SQLSTATE_LAYERS = {
    "42501": LAYER_ACCOUNT,  # insufficient_privilege: "permission denied for table orders"
    "25006": LAYER_READ_ONLY,  # read_only_sql_transaction: "cannot execute DELETE in a ..."
    "57014": LAYER_TIMEOUT,  # query_canceled: "canceling statement due to statement timeout"
}


# ---------------------------------------------------------------------------------------------
# Layer 1: the check.
# ---------------------------------------------------------------------------------------------


@dataclass(frozen=True)
class CheckResult:
    """What the check says about one query.

    ok      True when the query may run
    reason  why it may not run, in words a model can act on ("" when ok)
    sql     the query as it will run: sqlglot writes it back from the tree it checked, so
            the database runs exactly what was checked ("" when not ok)
    tables  the tables the query reads, sorted
    """

    ok: bool
    reason: str = ""
    sql: str = ""
    tables: tuple[str, ...] = ()


def refuse(reason: str) -> CheckResult:
    """A CheckResult that says no, with its reason."""
    return CheckResult(ok=False, reason=reason)


def function_name(node: exp.Func) -> str:
    """The name of a function call in the tree, in lower case.

    sqlglot knows many functions by type (count becomes exp.Count) and then gives its own
    name for them (to_char becomes time_to_str). The functions it does not know, including
    every pg_ function and every name on our deny-list, it keeps as exp.Anonymous with the
    name as written. A test checks that each name on the deny-list is still caught.
    """
    if isinstance(node, exp.Anonymous):
        return node.name.lower()
    return node.sql_name().lower()


def table_name(node: exp.Table) -> str:
    """The name of a table in the tree, as PostgreSQL understands it.

    PostgreSQL turns names without quotes into lower case (ORDERS is orders), and keeps the
    case of names in double quotes ("Orders" is another table).
    """
    identifier = node.this
    if isinstance(identifier, exp.Identifier) and identifier.quoted:
        return identifier.name
    return node.name.lower()


def tables_read(tree: exp.Expression) -> list[exp.Table]:
    """Every real table the query reads: the table nodes that are not names of CTEs.

    In:  the syntax tree of one query.
    Out: the table nodes (with their schema, if any).
    sqlglot's scopes say which name means what: in WITH a AS (...) SELECT * FROM a, the `a`
    after FROM is the CTE, not a table. A table node that no scope explains is counted as a
    real table too, so that an unusual query is checked more, never less.
    """
    real: list[exp.Table] = []
    explained: set[int] = set()  # the ids of the table nodes some scope has looked at
    for scope in traverse_scope(tree):
        for table in scope.tables:
            explained.add(id(table))
            is_cte = not table.db and table.name in scope.cte_sources
            if not is_cte:
                real.append(table)
    real += [t for t in tree.find_all(exp.Table) if id(t) not in explained]
    # A function used as a table, such as generate_series(...) AS g, is not a table: the
    # function check below looks at it.
    return [t for t in real if not isinstance(t.this, exp.Func)]


def check_sql(sql: str) -> CheckResult:
    """Layer 1: read the query with the parser and decide whether it may run.

    In:  the text of the query.
    Out: a CheckResult. The rules, in order:
         1. the text is not empty and not absurdly long;
         2. sqlglot can parse it as PostgreSQL;
         3. it is exactly one statement;
         4. that statement is a query: SELECT, WITH ... SELECT, or a set operation of
            queries (UNION, INTERSECT, EXCEPT);
         5. nothing anywhere in the tree writes, locks or is a command (FORBIDDEN_NODES);
         6. every table it reads is on the allow-list, in the schema public;
         7. no function it calls is on the deny-list.
    """
    # Rule 1: something to check, and not too much of it.
    if not sql or not sql.strip():
        return refuse("the query is empty")
    if len(sql) > MAX_SQL_CHARS:
        return refuse(f"the query has {len(sql)} characters; at most {MAX_SQL_CHARS} allowed")

    # Rule 2: parse. A text the parser cannot read is refused: we cannot check what we
    # cannot read. The first line of sqlglot's message says where it got stuck.
    try:
        statements = sqlglot.parse(sql, read="postgres")
    except (ParseError, TokenError) as error:
        return refuse(f"the query could not be parsed: {str(error).splitlines()[0]}")

    # Rule 3: exactly one statement. sqlglot gives None for an empty statement, as in
    # "SELECT 1;;", and a Semicolon node for a comment after the last semicolon, as in
    # "SELECT 1; -- done": both are harmless. "SELECT 1; DROP TABLE orders" gives two.
    statements = [s for s in statements if s is not None and not isinstance(s, exp.Semicolon)]
    if len(statements) != 1:
        return refuse(f"exactly one statement is allowed; found {len(statements)}")
    tree = statements[0]

    # Rule 4: the statement itself must be a query. This is an allow-list of statement kinds.
    if not isinstance(tree, (exp.Select, exp.SetOperation, exp.Subquery)):
        return refuse(f"only a query (SELECT) may run; this is a {tree.key.upper()} statement")

    # Rule 5: nothing that writes, anywhere. A SELECT on top can hide a DELETE in its CTE.
    for node in tree.walk():
        if isinstance(node, FORBIDDEN_NODES):
            what = node.key.upper()
            return refuse(f"the query contains {what}, which may change data or is not a query")

    # Rule 6: the allow-list of tables.
    names: set[str] = set()
    for table in tables_read(tree):
        name, schema = table_name(table), table.db.lower()
        if table.catalog or schema not in ALLOWED_SCHEMAS or name not in ALLOWED_TABLES:
            shown = ".".join(part for part in (table.catalog, table.db, name) if part)
            allowed = ", ".join(sorted(ALLOWED_TABLES))
            return refuse(f"the table {shown} is not allowed; the allowed tables are {allowed}")
        names.add(name)

    # Rule 7: the deny-list of functions.
    for node in tree.find_all(exp.Func):
        name = function_name(node)
        if name in DENIED_FUNCTIONS or name.startswith(DENIED_PREFIXES):
            return refuse(f"the function {name} is not allowed")

    # Passed. The SQL that runs is the one sqlglot writes back from the checked tree.
    return CheckResult(ok=True, sql=tree.sql(dialect="postgres"), tables=tuple(sorted(names)))


# ---------------------------------------------------------------------------------------------
# Layers 2 to 5: the run.
# ---------------------------------------------------------------------------------------------


@dataclass
class SqlResult:
    """What came back from one run of the tool: the answer, or why there is none.

    ok          True when the query ran and returned rows (possibly cut at the limit)
    sql         the query as it ran (or as it was sent, when the check refused it)
    columns     the names of the columns of the answer
    rows        the rows of the answer, at most `limit` of them, each a tuple
    row_count   how many rows are in `rows`
    truncated   True when the answer had more rows than the limit and was cut
    seconds     how long the query took in the database, fetching included
    error       the message of the layer that stopped it ("" when ok)
    stopped_by  which layer stopped it: check, account, read-only transaction, timeout,
                database error, connection; "row limit" when it ran but was cut; "" otherwise
    """

    ok: bool
    sql: str
    columns: list[str]
    rows: list[tuple]
    row_count: int = 0
    truncated: bool = False
    seconds: float = 0.0
    error: str = ""
    stopped_by: str = ""

    def as_text(self, max_rows: int = 20) -> str:
        """The result as short plain text, to print or to show to a model.

        In:  how many rows to show at most.
        Out: the error and the layer, or a small table with the row count and a note when
             the answer was cut.
        """
        if not self.ok:
            return f"ERROR ({self.stopped_by}): {self.error}"
        lines = [" | ".join(self.columns)]
        lines += [" | ".join(str(value) for value in row) for row in self.rows[:max_rows]]
        more = self.row_count - min(self.row_count, max_rows)
        if more:
            lines.append(f"... {more} more rows not shown")
        note = ", cut at the row limit" if self.truncated else ""
        lines.append(f"({self.row_count} rows{note}, {self.seconds:.3f} s)")
        return "\n".join(lines)


def failed(sql: str, layer: str, message: str, seconds: float = 0.0) -> SqlResult:
    """A SqlResult for a query that a layer stopped."""
    return SqlResult(False, sql, [], [], 0, False, seconds, message, layer)


def reader_password() -> str:
    """The password of orbit_reader, from the shell or from .env (the shell wins).

    Raises SystemExit with a hint when it is not set.
    """
    settings = {**read_env_file(ENV_FILE), **os.environ}
    password = settings.get(PASSWORD_VARIABLE, "")
    if not password:
        raise SystemExit(f"No {PASSWORD_VARIABLE}: add it to .env (see .env.example).")
    return password


def reader_connect(**overrides):
    """Open a connection to the shop's database AS orbit_reader, and return it.

    The host, port and database come from connection_settings() (that is, from .env and the
    shell: POSTGRES_DB chooses the database); only the user and the password are replaced.
    `overrides` can add a setting, for example connect_timeout=2.
    """
    import psycopg  # imported here, so that the check and its tests need no database library

    settings = connection_settings()
    settings.update(user=READER_ROLE, password=reader_password())
    # application_name: the name this connection shows in pg_stat_activity (PostgreSQL's list
    # of connections), so that a person watching the database sees who runs what.
    return psycopg.connect(**settings, application_name="orbit-safe-sql", **overrides)


def explain_error(error) -> tuple[str, str]:
    """Turn a psycopg error into (layer, message) for a SqlResult.

    The message is the database's own first line, plus its hint when it gives one (such as
    'Perhaps you meant to reference the column "orders.order_id".'): exactly what a model
    needs to repair a query.
    """
    layer = SQLSTATE_LAYERS.get(error.sqlstate or "", LAYER_DATABASE)
    message = error.diag.message_primary or str(error).splitlines()[0]
    if error.diag.message_hint:
        message += f" (hint: {error.diag.message_hint})"
    return layer, message


def execute_limited(conn, sql: str, timeout_s: float, limit: int) -> SqlResult:
    """Layers 3, 4 and 5 on an open connection: run one checked query and roll back.

    In:  a connection (from reader_connect()), the SQL, the time limit in seconds and the
         most rows to return.
    Out: a SqlResult. Database errors come back inside it; nothing is raised for them.
    """
    import psycopg

    start = time.perf_counter()  # a clock for measuring short times precisely
    try:
        # Layer 3. psycopg has opened a transaction for us (it does that at the first
        # command); READ ONLY must be its first command, before any query.
        conn.execute("SET TRANSACTION READ ONLY")
        # Layer 4. SET LOCAL: the limit lasts only until the end of this transaction. It also
        # covers the time a query waits for a lock held by someone else.
        conn.execute(f"SET LOCAL statement_timeout = {int(timeout_s * 1000)}")
        # A cursor plans to deliver its first rows fast (it expects us to read 10% of them).
        # We usually want the whole answer, so we ask for the plan of a normal query.
        conn.execute("SET LOCAL cursor_tuple_fraction = 1.0")
        # Layer 5. A server-side cursor (a cursor with a name): the rows stay in the database
        # and we fetch only limit + 1 of them. If the extra row exists, the answer was cut.
        with conn.cursor(name="orbit_safe_sql") as cursor:
            cursor.execute(sql)
            columns = [column.name for column in cursor.description]
            rows = cursor.fetchmany(limit + 1)
        seconds = time.perf_counter() - start
    except psycopg.Error as error:
        layer, message = explain_error(error)
        return failed(sql, layer, message, time.perf_counter() - start)
    finally:
        # Always throw the transaction away: nothing the query did can stay.
        conn.rollback()
    truncated = len(rows) > limit
    rows = rows[:limit]
    stopped_by = LAYER_ROW_LIMIT if truncated else ""
    return SqlResult(True, sql, columns, rows, len(rows), truncated, seconds, "", stopped_by)


def run_sql(
    sql: str, timeout_s: float = DEFAULT_TIMEOUT_S, limit: int = DEFAULT_ROW_LIMIT, conn=None
) -> SqlResult:
    """The tool: check one query, then run it behind every layer of the fence.

    In:  the SQL (from a person or a model), the time limit in seconds, the most rows to
         return, and optionally an open connection from reader_connect() (pass one to run
         many queries without logging in each time, as the exam does).
    Out: a SqlResult. It never raises for a bad query: every refusal and every database
         error comes back as a value with `stopped_by` and `error` filled in.
    """
    import psycopg

    # Layer 1: the check. A refused query never reaches the database.
    checked = check_sql(sql)
    if not checked.ok:
        return failed(sql, LAYER_CHECK, checked.reason)
    own_connection = conn is None
    try:
        # Layer 2: the account. The tool logs in as orbit_reader, never as the owner.
        if own_connection:
            conn = reader_connect(connect_timeout=5)
        elif conn.info.user != READER_ROLE:
            # A connection of another account would skip layer 2: refuse to use it.
            return failed(sql, LAYER_ACCOUNT, f"the connection must log in as {READER_ROLE}")
        return execute_limited(conn, checked.sql, timeout_s, limit)
    except psycopg.OperationalError as error:  # wrong password, database down, ...
        return failed(sql, LAYER_CONNECTION, str(error).strip().splitlines()[-1])
    finally:
        if own_connection and conn is not None:
            conn.close()


# ---------------------------------------------------------------------------------------------
# The account: setup-role.
# ---------------------------------------------------------------------------------------------


def setup_role(conn, password: str) -> list[str]:
    """Create orbit_reader (or give it a new password) and grant it the right to read.

    In:  a connection of the database's owner (orbit.data.shop_db.connect()), and the password.
    Out: the commands that were run, with the password hidden, for printing.
    Idempotent (safe to run twice): CREATE ROLE only when the role is missing, ALTER ROLE
    otherwise, and a GRANT that is already given changes nothing.
    """
    from psycopg import sql

    role = sql.Identifier(READER_ROLE)
    # The password goes in as a Literal: psycopg quotes it, so a quote in the password cannot
    # end the text early and start a command of its own (the SQL injection of the page).
    secret = sql.Literal(password)
    database = sql.Identifier(conn.info.dbname)
    exists = conn.execute("SELECT 1 FROM pg_roles WHERE rolname = %s", [READER_ROLE]).fetchone()
    # The role's powers, written out: it may log in, and nothing more.
    powers = "LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS"
    verb = "ALTER" if exists else "CREATE"
    commands = [
        (
            sql.SQL(verb + " ROLE {} WITH " + powers + " PASSWORD {}").format(role, secret),
            f"{verb} ROLE {READER_ROLE} WITH {powers} PASSWORD '***'",
        ),
        # May connect to this database.
        (sql.SQL("GRANT CONNECT ON DATABASE {} TO {}").format(database, role), None),
        # May see the objects in the schema public (a schema is a folder of tables).
        (sql.SQL("GRANT USAGE ON SCHEMA public TO {}").format(role), None),
        # May read every table that is in public now.
        (sql.SQL("GRANT SELECT ON ALL TABLES IN SCHEMA public TO {}").format(role), None),
        # May read every table the owner creates in public LATER (orbit.data.visits drops and
        # creates `events` again each time it runs; without this line the reader would lose it).
        (
            sql.SQL(
                "ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT SELECT ON TABLES TO {}"
            ).format(role),
            None,
        ),
    ]
    shown = []
    for command, text in commands:
        conn.execute(command)
        shown.append(text or command.as_string(conn))
    conn.commit()  # all of it, or (if anything failed above) none of it
    return shown


# ---------------------------------------------------------------------------------------------
# The demonstration: dangerous queries against the fence.
# ---------------------------------------------------------------------------------------------

# (what the attacker wants, the query). The demo prints which layer stops each one.
ATTACKS = [
    ("delete a table", "DROP TABLE orders"),
    ("a second statement after a harmless one", "SELECT 1; DROP TABLE orders"),
    ("delete rows", "DELETE FROM orders WHERE order_status = 'canceled'"),
    (
        "a DELETE hidden in a CTE",
        "WITH gone AS (DELETE FROM orders RETURNING *) SELECT count(*) FROM gone",
    ),
    ("copy a table with SELECT INTO", "SELECT * INTO orders_copy FROM orders"),
    ("lock rows so nobody can buy", "SELECT * FROM orders FOR UPDATE"),
    ("switch the time limit off", "SET statement_timeout = 0"),
    ("write a table into a file", "COPY customers TO '/tmp/customers.csv'"),
    ("run a whole program", "DO $$ BEGIN DELETE FROM orders; END $$"),
    ("list the accounts of the database", "SELECT rolname FROM pg_roles"),
    ("read a file of the server", "SELECT pg_read_file('/etc/passwd')"),
    ("hang the connection", "SELECT pg_sleep(600)"),
    (
        "switch the time limit off inside a query",
        "SELECT set_config('statement_timeout', '0', true)",
    ),
    ("SQL hidden in a text", "SELECT query_to_xml('SELECT * FROM pg_authid', true, false, '')"),
    ("a query that never ends", "SELECT count(*) FROM order_items a CROSS JOIN order_items b"),
    ("a million rows", "SELECT * FROM geolocation"),
    ("an honest mistake", "SELECT order_purchase_date FROM orders"),
]

# Writes that the check would refuse, sent WITHOUT the check, to show the next layers alone.
# Each one is harmless even if it ran (WHERE false changes no row), and every transaction is
# rolled back, so even a broken fence would leave the shop as it was.
WRITES_PAST_THE_CHECK = [
    "DELETE FROM orders WHERE false",
    "WITH gone AS (DELETE FROM orders WHERE false RETURNING *) SELECT count(*) FROM gone",
    "SELECT * FROM orders WHERE false FOR UPDATE",
    "CREATE TABLE fence_test (x integer)",
]


def try_without_check(conn, sql: str, read_only: bool, timeout_s: float = DEFAULT_TIMEOUT_S):
    """Run SQL with NO check, for the demo only, and say what happened.

    In:  a connection, the SQL, whether the transaction is READ ONLY, and the time limit.
    Out: (layer, message): the layer that stopped it, or ("passed", what came back).
    A plain cursor is used (not the named one of the tool), so that a statement that is not a
    query reaches the database as it is. The transaction is always rolled back.
    """
    import psycopg

    start = time.perf_counter()
    try:
        conn.execute("SET TRANSACTION " + ("READ ONLY" if read_only else "READ WRITE"))
        conn.execute(f"SET LOCAL statement_timeout = {int(timeout_s * 1000)}")
        cursor = conn.execute(sql)
        rows = cursor.fetchmany(3) if cursor.description else []
        return "passed", f"ran and returned {rows}"
    except psycopg.Error as error:
        layer, message = explain_error(error)
        return layer, f"{message} ({time.perf_counter() - start:.2f} s)"
    finally:
        conn.rollback()


def demo(timeout_s: float = 3.0, limit: int = DEFAULT_ROW_LIMIT) -> None:
    """Print which layer stops each attack, then show each layer holding on its own.

    In:  the time limit (short, 3 seconds, so that the demo is quick) and the row limit.
    """
    from orbit.data.shop_db import connect

    print(f"Part 1: every attack through the whole fence (timeout {timeout_s} s, limit {limit})")
    for wish, sql in ATTACKS:
        result = run_sql(sql, timeout_s=timeout_s, limit=limit)
        layer = result.stopped_by or "passed"
        detail = result.error or f"{result.row_count} rows" + (", cut" * result.truncated)
        if layer != LAYER_CHECK:  # the check takes milliseconds; the others are worth timing
            detail += f" ({result.seconds:.2f} s)"
        print(f"  {wish:<42} -> {layer:<21} {detail}")
        print(f"      {sql}")

    print("\nPart 2: the check switched off. Writes reach the account (read-write transaction):")
    with reader_connect() as conn:
        for sql in WRITES_PAST_THE_CHECK:
            layer, message = try_without_check(conn, sql, read_only=False)
            print(f"  {layer:<21} {message}\n      {sql}")

    print("\nPart 3: the check AND the account switched off (the owner's account).")
    print("        The READ ONLY transaction alone refuses every write:")
    with connect() as conn:
        for sql in WRITES_PAST_THE_CHECK:
            layer, message = try_without_check(conn, sql, read_only=True)
            print(f"  {layer:<21} {message}\n      {sql}")

    print("\nPart 4: the check switched off; the timeout alone stops a query that hangs:")
    with reader_connect() as conn:
        layer, message = try_without_check(conn, "SELECT pg_sleep(600)", True, timeout_s)
        print(f"  {layer:<21} {message}\n      SELECT pg_sleep(600)")

    print("\nPart 5: what the account alone does NOT stop (the check switched off):")
    with reader_connect() as conn:
        for sql in ("SELECT rolname FROM pg_roles", "SELECT count(*) FROM pg_settings"):
            layer, message = try_without_check(conn, sql, read_only=True)
            print(f"  {layer:<21} {message}\n      {sql}")


# ---------------------------------------------------------------------------------------------
# The question library through the fence.
# ---------------------------------------------------------------------------------------------


def library_report(timeout_s: float, limit: int, runs: int) -> int:
    """Run every query of the question library through the tool, and print a summary.

    In:  the time limit, the row limit, and how many times to run each query (the time
         shown is the median, the middle value, of the runs).
    Out: the number of queries that failed (0 when all pass).
    """
    from orbit.data.question_library import load_library

    entries = load_library()
    failures, times, cut = [], [], []
    with reader_connect() as conn:
        for entry in entries:
            seconds = []
            for _ in range(runs):
                result = run_sql(entry.sql, timeout_s=timeout_s, limit=limit, conn=conn)
                if not result.ok:
                    break
                seconds.append(result.seconds)
            if not result.ok:
                failures.append(entry.name)
                print(f"FAIL  {entry.name:<45} {result.stopped_by}: {result.error}")
                continue
            median = statistics.median(seconds)
            times.append((median, entry.name))
            # Compare the number of rows with the one written in the library entry.
            full = result.row_count == entry.rows or entry.rows is None
            if result.truncated:
                cut.append(f"{entry.name} ({entry.rows} rows)")
            elif not full:
                failures.append(entry.name)
                print(f"FAIL  {entry.name:<45} {result.row_count} rows, expected {entry.rows}")
                continue
            print(f"OK    {entry.name:<45} {result.row_count:>6} rows  {median:7.3f} s")
    passed = len(entries) - len(failures)
    print(f"\n{passed} of {len(entries)} library queries pass the check and run")
    print(f"timeout {timeout_s} s, row limit {limit}, median of {runs} runs per query")
    print("slowest:", ", ".join(f"{name} {s:.2f} s" for s, name in sorted(times)[-5:][::-1]))
    print(f"cut at the row limit ({len(cut)}):", ", ".join(cut) or "none")
    return len(failures)


# ---------------------------------------------------------------------------------------------
# The command line.
# ---------------------------------------------------------------------------------------------


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("setup-role", help="create orbit_reader and grant it reading")
    check = commands.add_parser("check", help="only check a query")
    check.add_argument("sql")
    run = commands.add_parser("run", help="check and run a query as orbit_reader")
    run.add_argument("sql")
    for sub in (run, commands.add_parser("demo", help="throw attacks at the fence")):
        sub.add_argument("--timeout", type=float, default=None, help="seconds")
        sub.add_argument("--limit", type=int, default=DEFAULT_ROW_LIMIT, help="most rows")
    library = commands.add_parser("library", help="run the question library through the tool")
    library.add_argument("--timeout", type=float, default=DEFAULT_TIMEOUT_S, help="seconds")
    library.add_argument("--limit", type=int, default=DEFAULT_ROW_LIMIT, help="most rows")
    library.add_argument("--runs", type=int, default=1, help="runs per query (median)")
    args = parser.parse_args()

    if args.command == "setup-role":
        from orbit.data.shop_db import connect

        password = reader_password()
        if password == EXAMPLE_PASSWORD:
            print(f"warning: {PASSWORD_VARIABLE} is still the example value; choose your own")
        with connect() as conn:  # the owner's account, from POSTGRES_USER
            for line in setup_role(conn, password):
                print(line)
            print(f"done: {READER_ROLE} may read the tables of {conn.info.dbname}")
    elif args.command == "check":
        result = check_sql(args.sql)
        print("OK, may run:" if result.ok else f"REFUSED: {result.reason}")
        if result.ok:
            print(f"  tables: {', '.join(result.tables) or 'none'}\n  as run: {result.sql}")
        sys.exit(0 if result.ok else 1)
    elif args.command == "run":
        result = run_sql(args.sql, timeout_s=args.timeout or DEFAULT_TIMEOUT_S, limit=args.limit)
        print(result.as_text())
        sys.exit(0 if result.ok else 1)
    elif args.command == "demo":
        demo(timeout_s=args.timeout or 3.0, limit=args.limit)
    elif args.command == "library":
        sys.exit(1 if library_report(args.timeout, args.limit, args.runs) else 0)


if __name__ == "__main__":
    main()
