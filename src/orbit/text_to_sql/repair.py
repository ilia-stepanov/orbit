"""Repair hints: when PostgreSQL refuses a query, tell the model which rule it broke and how
to write it instead ('Where the SQL goes wrong').

The repair loop of 'Text-to-SQL, version one' sends the model its query and PostgreSQL's
error, word for word. The page 'Where the SQL goes wrong' sorted the failed questions by kind
and found that the largest group is SQL that never runs: the model uses a name where
PostgreSQL cannot see it, mixes types, or breaks a rule of the grammar, and then makes the
same mistake three times in a row, because the error says WHAT is wrong ("column "grp" does
not exist") but not WHY (the name was given in the same SELECT, where PostgreSQL cannot use it
yet). This module adds the why: a short hint, written by rules from the error and the query,
that goes into the repair message after the error.

How to run it, from the project folder (~/orbit). It needs nothing but Python (and the
database only with --schema):

    # the hint for one query and its error
    uv run python -m orbit.text_to_sql.repair "SELECT a + 1 AS b FROM t WHERE b > 2" 'column "b" does not exist'

    # the same, with the shop's tables read from the database (needs the reader account)
    uv run python -m orbit.text_to_sql.repair --schema "SELECT customer_state FROM orders" 'column "customer_state" does not exist'

    # the short PostgreSQL rules, as they would be put into the system prompt
    uv run python -m orbit.text_to_sql.repair --rules

From Python (what the exam's variants do):

    from orbit.text_to_sql.generate import ask
    from orbit.text_to_sql.repair import hinter
    answer = ask(question, repair_hints=hinter(schema))

What this file does:
    1. It recognizes the error by its text, with a list of patterns (HINT_RULES). Each pattern
       is one rule of PostgreSQL that the model broke on the examples half of the exam (the
       development questions): a name used where it is not visible, a table alias that the
       step does not name, a column outside GROUP BY, a window function in the wrong place,
       a function or operator used with the wrong types, a reserved word, ORDER BY inside a
       UNION, an ambiguous column, a timeout.
    2. For "column ... does not exist" it reads the query with sqlglot (the SQL parser of
       'A safe SQL tool') and says where the name really is: a name the query itself gave
       to an expression (an alias), a column of a step (a CTE) the failing part does not
       read from, or a column of another table of the shop. For "t.x" it lists the columns
       that t really has.
    3. hint_for() returns the hint as text, or "" when no rule matches; hinter() wraps it
       for generate.ask(repair_hints=...). The hint never contains SQL of the exam or of the
       examples: it is written only from the failed query, the error and the schema.
    4. POSTGRES_RULES is the same knowledge as six short lines for the system prompt: the
       other way to use it, measured on the page (every question pays its tokens, and a
       question that ran right before can come out differently).

Words used below:
    hint            a short text after the error: the rule that was broken and the usual fix
    alias           a name the query gives to an expression or a table: sum(price) AS revenue,
                    FROM orders AS o
    CTE             a named step of a query, WITH name AS (SELECT ...): later steps and the
                    final SELECT read it like a table (common table expression)
    scope           where a name can be seen: a SELECT sees the tables of its own FROM and
                    JOIN, and the CTEs written before it; it does not see its own aliases
                    except in ORDER BY
    window function a function computed over related rows next to each row, with OVER (...),
                    such as rank() or sum(x) OVER (ORDER BY day)
    reserved word   a word of the SQL grammar (end, order, user ...) that cannot be a name
                    unless written in double quotes
"""

import argparse
import re
from collections.abc import Callable

# ---------------------------------------------------------------------------------------------
# 1. The rules for the system prompt (the other way to use the same knowledge).
# ---------------------------------------------------------------------------------------------

# Six lines, one per rule the model broke on the development questions. They are short on
# purpose: every line is read at every question, and costs its tokens every time.
POSTGRES_RULES = (
    "PostgreSQL rules that queries often break:\n"
    "- A name given with AS in a SELECT cannot be used in the WHERE, GROUP BY, HAVING or other "
    "expressions of the same SELECT; compute it in an earlier CTE and use it in the next step.\n"
    "- Each SELECT sees only the tables and CTEs named in its own FROM and JOIN, and a CTE "
    "has only the columns its SELECT lists.\n"
    "- Window functions (OVER) cannot be used in WHERE, GROUP BY or HAVING, or inside another "
    "window function; filter on them in the next step. percentile_cont cannot have OVER.\n"
    "- PostgreSQL does not convert types for you: cast them (x::numeric, x::text); date - date "
    "is a number of days; timestamp - timestamp is an interval, compared with interval '10 "
    "minutes' or turned into seconds with extract(epoch FROM ...).\n"
    "- In a UNION, ORDER BY and LIMIT come once, after the last part.\n"
    "- Do not use reserved words such as end, order or user as names.\n"
)


# ---------------------------------------------------------------------------------------------
# 2. Reading the query: which names it gives, which steps it has, which tables it reads.
# ---------------------------------------------------------------------------------------------


def query_names(sql: str) -> dict:
    """What a query defines, read with sqlglot.

    In:  the SQL text.
    Out: a dict with
         "aliases"  the names given to expressions with AS (lower case), such as {"grp"}
         "ctes"     each CTE's name -> the names of the columns its SELECT gives
         "tables"   each table alias (or table name) -> the table or CTE it stands for
         Empty sets and dicts when sqlglot cannot read the query.
    """
    import sqlglot  # the SQL parser of 'A safe SQL tool'
    from sqlglot import exp
    from sqlglot.errors import ParseError, TokenError

    out: dict = {"aliases": set(), "ctes": {}, "tables": {}}
    try:
        tree = sqlglot.parse_one(sql, read="postgres")
    except (ParseError, TokenError):
        return out
    if tree is None:
        return out
    # Every "expression AS name" anywhere in the query (in every step and subquery).
    for alias in tree.find_all(exp.Alias):
        if alias.alias:
            out["aliases"].add(alias.alias.lower())
    # Every CTE: its name and the columns its SELECT gives. For a UNION, the first part
    # decides the names. named_selects is sqlglot's list of output names of a SELECT.
    for cte in tree.find_all(exp.CTE):
        body = cte.this
        while isinstance(body, exp.SetOperation):  # UNION / INTERSECT / EXCEPT
            body = body.this
        names = list(getattr(body, "named_selects", []) or [])
        out["ctes"][cte.alias_or_name.lower()] = [n.lower() for n in names]
    # Every table in a FROM or JOIN: its alias (or name) and what it stands for.
    for table in tree.find_all(exp.Table):
        if table.name:
            out["tables"][table.alias_or_name.lower()] = table.name.lower()
    return out


def steps_missing(sql: str, column: str, shop: dict[str, list[str]]) -> list[tuple[str, list]]:
    """The parts of a query that use a column none of their tables has.

    In:  the SQL, the column's name (lower case), the shop's columns per table.
    Out: a list of (part, [(table or CTE it reads, its columns), ...]). A part is one SELECT:
         a CTE ("the step first_event"), the final SELECT, or a subquery inside one of them.
         A SELECT is listed when it uses the column, does not give that name itself with AS,
         and the table its qualifier names (events.session_no: events), or else none of the
         tables and CTEs in its FROM and JOIN (and those of the SELECTs around it, which a
         subquery may also read), has it. A SELECT that reads something whose columns are
         unknown (SELECT *, a function) is never listed: better no hint than a wrong one.
    Example: WITH numbered AS (SELECT ..., sum(is_new) OVER (...) AS session_no FROM marked),
    first_event AS (SELECT ... FROM events WHERE ... events.session_no) -> [("the step
    first_event", [("events", [...its columns...])])].
    """
    import sqlglot
    from sqlglot import exp
    from sqlglot.errors import ParseError, TokenError

    try:
        tree = sqlglot.parse_one(sql, read="postgres")
    except (ParseError, TokenError):
        return []
    if tree is None:
        return []
    ctes = query_names(sql)["ctes"]

    def scope_of(node):
        """The nearest SELECT around a node: the SELECT it belongs to."""
        return node.find_ancestor(exp.Select)

    def sources_of(select) -> dict | None:
        """The tables a SELECT reads itself: alias -> (table or CTE name, its columns)."""
        out = {}
        for table in select.find_all(exp.Table):
            if scope_of(table) is not select:
                continue
            target = table.name.lower()
            cols = ctes.get(target, shop.get(target))
            if cols is None or "*" in cols:
                return None  # unknown columns: say nothing about this SELECT
            out[table.alias_or_name.lower()] = (target, cols)
        return out

    found = []
    for select in tree.find_all(exp.Select):
        used = [c for c in select.find_all(exp.Column) if scope_of(c) is select]
        used = [c for c in used if c.name.lower() == column]
        given = {a.alias.lower() for a in select.find_all(exp.Alias) if scope_of(a) is select}
        if not used or column in given:
            continue
        # The tables this SELECT can see: its own, then those of the SELECTs around it.
        visible, outer, unknown = {}, select, False
        while outer is not None:
            own = sources_of(outer)
            if own is None:
                unknown = True
                break
            for alias, source in own.items():
                visible.setdefault(alias, source)
            # Climb to the SELECT around this one, but never out of a CTE: a step does not
            # see the tables of the final SELECT or of other steps.
            if outer.parent is None or isinstance(outer.parent, exp.CTE):
                break
            outer = scope_of(outer.parent)
        if unknown or not visible:
            continue
        # A use with a qualifier (f.active_day) needs that one table to have the column; a
        # use without one needs any visible table to have it.
        checked = []
        for c in used:
            if c.table:
                source = visible.get(c.table.lower())
                if source and column not in source[1] and source not in checked:
                    checked.append(source)
            elif not any(column in cols for _, cols in visible.values()):
                checked = list(visible.values())
                break
        if not checked:
            continue
        cte = select.find_ancestor(exp.CTE)
        if cte is None:
            part = "the final SELECT" if select is tree else "a subquery of the final SELECT"
        else:
            name = cte.alias_or_name.lower()
            part = f"the step {name}" if select is cte.this else f"a subquery of the step {name}"
        found.append((part, checked))
    return found


def schema_columns(tables) -> dict[str, list[str]]:
    """The shop's tables as {table name: [column names]}.

    In:  the tables the model sees (generate.Table objects, with .name and .columns as
         (name, type) pairs), or None.
    Out: the dict, empty for None.
    """
    return {t.name: [c[0] for c in t.columns] for t in (tables or [])}


def columns_of(name: str, names: dict, shop: dict[str, list[str]]) -> list[str] | None:
    """The columns of a table alias, a CTE or a shop table; None when unknown."""
    target = names["tables"].get(name, name)
    if target in names["ctes"]:
        return names["ctes"][target]
    return shop.get(target)


def short_list(items, n: int = 12) -> str:
    """At most n names joined with commas, and "..." when there are more."""
    items = list(items)
    return ", ".join(items[:n]) + (", ..." if len(items) > n else "")


# ---------------------------------------------------------------------------------------------
# 3. The hints, one function per kind of error.
# ---------------------------------------------------------------------------------------------

ALIAS_RULE = (
    "In PostgreSQL a name given with AS can be used only by a later step that reads this "
    "result (an outer SELECT or a later CTE), and alone in ORDER BY; it cannot be used in the "
    "WHERE, GROUP BY, HAVING, inside an expression (an ORDER BY CASE too) or in a window "
    "function of the same SELECT. Compute it in a CTE first and use it in the next step, or "
    "repeat its expression."
)


def column_hint(sql: str, error: str, shop: dict[str, list[str]]) -> str:
    """The hint for 'column "x" does not exist' and 'column t.x does not exist'.

    In:  the failed query, the error, the shop's columns per table.
    Out: where the name really is, and the rule; "" when the error is not of this kind.
    Examples (from the development questions):
        column "grp" does not exist, and the query says ... AS grp -> the alias rule
        column f.active_day does not exist, f = first_seen -> "f has the columns ..."
        column "seller_state" does not exist -> "seller_state is a column of sellers ..."
    """
    match = re.search(r'column (?:"?(\w+)"?\.)?"?(\w+)"? does not exist', error)
    if not match:
        return ""
    owner, column = (match.group(1) or "").lower(), match.group(2).lower()
    names = query_names(sql)
    in_ctes = [c for c, cols in names["ctes"].items() if column in cols]
    in_tables = [t for t, cols in shop.items() if column in cols]
    parts = []
    # Which part uses the column without having it: the most useful sentence of the hint.
    missing = steps_missing(sql, column, shop)
    for part, sources in missing[:2]:
        reads = "; ".join(f"{name} has {short_list(cols, 10)}" for name, cols in sources)
        parts.append(
            f"{part[0].upper() + part[1:]} uses {column}, but the tables it takes it from do "
            f"not have it ({reads})."
        )
    if owner and not missing:
        # "t.x": say what t is and which columns it really has.
        known = columns_of(owner, names, shop)
        target = names["tables"].get(owner, owner)
        if known is not None:
            what = f"the step {target}" if target in names["ctes"] else f"the table {target}"
            parts.append(f"{owner} stands for {what}, whose columns are: {short_list(known)}.")
    if column in names["aliases"] and not in_tables and not missing:
        parts.append(f"{column} is a name this query gives with AS. {ALIAS_RULE}")
    if in_ctes:
        parts.append(
            f"{column} is a column of the step(s) {', '.join(in_ctes)}: read it from there "
            "(FROM or JOIN that step); a step that reads other tables does not have it."
        )
    if in_tables:
        parts.append(
            f"{column} is a column of the table(s) {', '.join(in_tables)}: join that table "
            "where the column is used, or take the column from a step that has it."
        )
    if not in_ctes and not in_tables and column not in names["aliases"]:
        parts.append(
            f"No table of the shop and no step of this query has a column {column}: use only "
            "the columns listed in the schema."
        )
    return " ".join(parts)


def missing_from_hint(sql: str, error: str, shop: dict[str, list[str]]) -> str:
    """The hint for 'missing FROM-clause entry for table "t"'."""
    match = re.search(r'missing FROM-clause entry for table "?(\w+)"?', error)
    if not match:
        return ""
    name = match.group(1).lower()
    names = query_names(sql)
    in_ctes = [c for c, cols in names["ctes"].items() if name in cols]
    if in_ctes and name not in names["tables"]:
        # total.revenue, where total is a COLUMN of the step total_revenue, not a table.
        return (
            f"{name} is not a table of this query: it is a column of the step(s) "
            f"{', '.join(in_ctes)}. Write {name} alone (after joining that step), not "
            f"{name}.something."
        )
    return (
        f"{name} is used in a SELECT (or a CTE) whose own FROM and JOIN do not name it. Each "
        "SELECT sees only the tables it names itself; the aliases of another step are not "
        f"visible. Add {name} to the FROM or JOIN of the step that uses it, or use the alias "
        "that step really has."
    )


def group_by_hint(sql: str, error: str, shop: dict[str, list[str]]) -> str:
    """The hint for 'column ... must appear in the GROUP BY clause ...'."""
    if "must appear in the GROUP BY clause" not in error:
        return ""
    return (
        "With GROUP BY (or an aggregate such as count or sum), every column in SELECT, HAVING "
        "and ORDER BY must be in the GROUP BY or inside an aggregate. To show a row's value "
        "next to a total, compute the total with a window (sum(x) OVER ()) or in a separate "
        "CTE, and do not ORDER BY a column that is not grouped."
    )


def window_hint(sql: str, error: str, shop: dict[str, list[str]]) -> str:
    """The hint for the errors about where window functions may stand."""
    patterns = (
        "window functions are not allowed in",
        "window function calls cannot be nested",
        "OVER is not supported for ordered-set aggregate",
        "requires an OVER clause",
        "aggregate functions are not allowed in GROUP BY",
        "argument of ROWS must be type bigint",
    )
    if not any(p in error for p in patterns):
        return ""
    return (
        "Window functions (with OVER) are computed after WHERE, GROUP BY and HAVING: compute "
        "them in a CTE and filter or group on the result in the next step; one window "
        "function cannot be inside another. percentile_cont and mode cannot have OVER: use "
        "them with GROUP BY, or in a subquery. A frame of days is RANGE BETWEEN interval "
        "'6 days' PRECEDING AND CURRENT ROW; ROWS counts rows, not days."
    )


def types_hint(sql: str, error: str, shop: dict[str, list[str]]) -> str:
    """The hint for a function or an operator used with the wrong types."""
    types = (
        r"(function|operator)\b.*does not exist|cannot cast type|invalid input syntax for type"
        r"|is not a valid binary digit"
    )
    if not re.search(types, error):
        return ""
    return (
        "PostgreSQL does not convert types for you here: cast the values yourself "
        "(x::numeric, x::text, x::date, x::int), and check that a function gets all its "
        "arguments, of the types it takes. Common traps: date - date is already an integer "
        "number of days, so do not EXTRACT from it; timestamp - timestamp is an interval: "
        "compare it with interval '10 minutes', or turn it into seconds with "
        "extract(epoch FROM ...); a text of hex digits is not a number; there is no hash() "
        "function, md5(text) gives a hex text."
    )


RESERVED = {"end", "order", "user", "group", "from", "to", "window", "limit", "offset", "case",
            "desc", "asc", "all", "table", "column", "default", "check", "when", "then"}  # fmt: skip


def syntax_hint(sql: str, error: str, shop: dict[str, list[str]]) -> str:
    """The hint for a syntax error, a reserved word, or ORDER BY inside a UNION."""
    if "invalid UNION/INTERSECT/EXCEPT ORDER BY" in error or "each UNION query must" in error:
        word = "union"
    else:
        match = re.search(r'syntax error at or near "([^"]+)"', error)
        if not match:
            return ""
        word = match.group(1).lower()
    if word in ("union", "union all", "intersect", "except") or word.startswith("union"):
        return (
            "In a UNION, ORDER BY and LIMIT may come only once, after the last part, and every "
            "part must give the same number of columns with the same types; to order or limit "
            "one part, put it in brackets: (SELECT ... ORDER BY ... LIMIT 1) UNION ALL (...)."
        )
    if word in RESERVED:
        return (
            f'"{word}" is a reserved word of SQL and cannot be a name: call the column or '
            f"table something else, such as {word}_time or {word}_at."
        )
    return (
        f'PostgreSQL could not read the query near "{word}". Check the brackets, the commas '
        "between columns, and that every CTE is written name AS (SELECT ...)."
    )


def ambiguous_hint(sql: str, error: str, shop: dict[str, list[str]]) -> str:
    """The hint for 'column reference "x" is ambiguous'."""
    match = re.search(r'column reference "?(\w+)"? is ambiguous', error)
    if not match:
        return ""
    name = match.group(1)
    return (
        f"{name} is a column of more than one table in that FROM: write it with the alias of "
        f"the table you mean, such as o.{name}."
    )


def timeout_hint(sql: str, error: str, shop: dict[str, list[str]]) -> str:
    """The hint for a query stopped by the statement timeout."""
    if "statement timeout" not in error:
        return ""
    return (
        "The query ran longer than the time limit. Do not join a big table (events, "
        "order_items) with itself or with a range of times without a tight condition; group "
        "the rows first (one row per visitor and day, for example) and join the small result."
    )


# The rules in the order they are tried; the first that gives a hint wins. Each one came
# from errors seen on the development questions (the examples half), never on the exam.
HINT_RULES: list[tuple[str, Callable[[str, str, dict], str]]] = [
    ("column does not exist", column_hint),
    ("missing FROM entry", missing_from_hint),
    ("GROUP BY", group_by_hint),
    ("window function", window_hint),
    ("types", types_hint),
    ("syntax", syntax_hint),
    ("ambiguous column", ambiguous_hint),
    ("timeout", timeout_hint),
]


def hint_for(sql: str, error: str, tables=None) -> str:
    """The hint for one failed query.

    In:  the query (as the safe tool ran it), the error (PostgreSQL's message, with its hint
         if it had one), and the tables of the shop (generate.Table objects, or None).
    Out: the hint as text, "" when no rule matches (then the repair message is the old one).
    """
    if not error:
        return ""
    shop = schema_columns(tables)
    for _, rule in HINT_RULES:
        hint = rule(sql or "", error, shop)
        if hint:
            return hint
    return ""


def rule_name(sql: str, error: str, tables=None) -> str:
    """The name of the rule that gives a hint for this error, or "" (for counting)."""
    shop = schema_columns(tables)
    for name, rule in HINT_RULES:
        if error and rule(sql or "", error, shop):
            return name
    return ""


def hinter(tables=None) -> Callable[[str, str], str]:
    """hint_for with the tables filled in: the function generate.ask(repair_hints=...) takes.

    In:  the tables the model sees. Out: a function (sql, error) -> hint.
    """

    def hints(sql: str, error: str) -> str:
        return hint_for(sql, error, tables)

    return hints


def main() -> None:
    """Print the hint for a query and its error, or the rules for the system prompt."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("sql", nargs="?", default="", help="the failed query, in quotes")
    parser.add_argument("error", nargs="?", default="", help="PostgreSQL's error, in quotes")
    parser.add_argument("--rules", action="store_true", help="print POSTGRES_RULES")
    parser.add_argument(
        "--schema", action="store_true", help="read the shop's tables from the database first"
    )
    args = parser.parse_args()
    if args.rules or not args.error:
        print(POSTGRES_RULES)
        return
    tables = None
    if args.schema:
        # The tables and columns of the shop, read with the reader account ('A safe SQL tool'):
        # with them the hint can say which table really has a column.
        from orbit.text_to_sql.generate import read_schema
        from orbit.text_to_sql.safe_sql import reader_connect

        with reader_connect(connect_timeout=5) as conn:
            tables = read_schema(conn)
    print(hint_for(args.sql, args.error, tables) or "(no rule matches this error)")


if __name__ == "__main__":
    main()
