"""Numbers you can trust: the answer the user sees, built around the model's SQL.

A text-to-SQL model can write a query that runs and answers another question. A number
that comes out of such a query looks exactly like a right number. So the answer the user
sees is built by code around the model's work, and every number in it can be traced:

    the table          the rows the safe tool returned, and how many (cut at N rows or not)
    the query          the SQL that produced the table
    provenance         the tables, the period and the filters the query used, the business
                       definitions the question touches, how far the data reach
    computed facts     totals, shares, changes: arithmetic done by code, never by the model
    sanity checks      zero rows, a share above 100%, a negative count, a date outside the
                       data, the server's real clock, a suspiciously round number
    the explanation    two or three sentences the model writes from the RESULT ONLY; code
                       then checks every number in them against the table and the facts,
                       and removes a sentence whose number is in neither
    a chart            a small specification (type, x, y, series, title) chosen by code
                       from the columns, filled from the table, drawn as text
    a question back    when the request is unclear ("revenue yesterday", "top customers",
                       "profit"), the assistant asks instead of guessing

How to run it, from the project folder (~/orbit), with the model server, the database and
the reader account of 'A safe SQL tool' (ORBIT_READER_PASSWORD in .env):

    uv run python -m orbit.text_to_sql.answer "What was the revenue of each month in 2017?"
    uv run python -m orbit.text_to_sql.answer "Who are our top customers?"   # asks back
    uv run python -m orbit.text_to_sql.answer --clarify rules "..."   # rules only, no model
    uv run python -m orbit.text_to_sql.answer --json "..."            # the answer as JSON
    uv run python -m orbit.text_to_sql.answer --server http://127.0.0.1:8106 "..."
    POSTGRES_DB=orbit_p10 uv run python -m orbit.text_to_sql.answer "..."   # another database

From Python:

    from orbit.text_to_sql.answer import answer
    result = answer("How many orders were canceled each month?")
    print(result.as_text())     # everything the user sees
    result.facts                # the numbers code computed
    result.chart                # the chart specification

What this script does:
    1. CLARIFY. Rules look for a period that the data do not cover (the shop's data end in
       August 2018), a ranking without a measure ("top customers"), and words the data do
       not have (profit, refunds, stock). Then the model, with the product's description of
       the database, says in a fixed JSON form whether the question is clear. If either
       says no, the assistant asks the user a question back and runs nothing.
    2. GENERATE. generate.ask() of 'Text-to-SQL, version one' writes and runs the query,
       with the product's schema context of 'The schema as context' (all layers but the
       sample rows) and its repair loop.
    3. PROVENANCE. sqlglot (the SQL parser of 'A safe SQL tool') reads the query that ran:
       its tables, its WHERE and HAVING conditions, the dates it compares with, its
       grouping, order and LIMIT.
    4. COMPUTE. Code classifies the columns (a date, a text, a count, a sum, an average, a
       share) and computes the facts with exact decimal arithmetic: the total and each
       row's share for counts and sums, the largest and smallest row, and the change from
       one period to the next for a time series.
    5. CHECK. Sanity checks on the table and the query. A serious problem ("stop") means
       the assistant writes no explanation and tells the user not to use the numbers yet.
    6. EXPLAIN. The model reads the question, the table and the facts (not the SQL, not the
       database) and writes two or three sentences. Code finds every number and date in
       them and looks for it in the table, the facts, the question and the period. A
       sentence with a number found nowhere is removed, and the answer says so.
    7. CHART. Code picks a chart from the column types (a line for a time series, bars for
       categories, one big number for a single value), fills it from the table, and draws
       it with characters, for the terminal.

Words used below:
    provenance        where a number comes from: the query, the tables, the period, the
                      filters, the definitions, how fresh the data are
    deterministic     always the same output for the same input; code that adds numbers is
                      deterministic, a model that writes text is not guaranteed to be
    Decimal           Python's exact decimal numbers: Decimal("0.1") + Decimal("0.2") is
                      exactly 0.3, while the float 0.1 + 0.2 is 0.30000000000000004
    additive          a column whose rows may be added up: a count or a sum. An average or
                      a share is not additive: the average of averages is not the average
    clarifying question  a question the assistant asks back before it answers
    false alarm       asking back when the question was clear
    sanity check      a quick test that a result is possible at all (no share above 100%)
    chart specification  a small description of a chart (type, x, y, series, title) with
                      no numbers in it; code fills the numbers from the table
    structured output an answer in an exact JSON form that the model server enforces
    the shop's today  2018-09-01: the date that words such as "last month" are read
                      against ('Text-to-SQL, version one')
"""

import argparse
import inspect
import json
import re
import sys
import time
from dataclasses import asdict, dataclass, field
from datetime import date, datetime, timedelta
from decimal import Decimal, InvalidOperation
from typing import Literal

import sqlglot
from pydantic import BaseModel
from sqlglot import exp
from sqlglot.errors import ParseError, TokenError

from orbit.data.visits import FIRST_DAY as EVENTS_FIRST_DAY
from orbit.data.visits import LAST_DAY as EVENTS_LAST_DAY
from orbit.llm.chat import SystemPrompt
from orbit.llm.structured import ask_structured
from orbit.text_to_sql import generate
from orbit.text_to_sql.generate import DEFAULT_SERVER, SHOP_TODAY
from orbit.text_to_sql.safe_sql import (
    DEFAULT_ROW_LIMIT,
    DEFAULT_TIMEOUT_S,
    SqlResult,
    check_sql,
    reader_connect,
)

# ---------------------------------------------------------------------------------------------
# The settings: how far the shop's data reach, measured on the database (see the page).
# ---------------------------------------------------------------------------------------------

DATA_FIRST_DAY = date(2016, 9, 4)  # the first order
DATA_LAST_DAY = date(2018, 10, 17)  # the last order (one of 25 stray orders after August)
# The data thin out at the end: the weeks starting 2018-08-20 and 2018-08-27 have 1,071 and
# 130 orders, against 1,875 to 2,058 in the three weeks before (orders fall from 256 on
# Monday 20 August to 14 on the 29th). A period that lies mostly from this day on is not a
# real period of the shop, only the edge of the data.
THIN_FROM = date(2018, 8, 20)

SHOW_ROWS = 20  # rows of the table printed for the user
EXPLAIN_ROWS = 30  # rows of the table the model reads to explain it
# Two or three sentences. 300, not 200: an Olist id costs 28 tokens, and an explanation that
# names five sellers by id was cut off at 200 in our runs.
EXPLAIN_MAX_TOKENS = 300
CLARIFY_MAX_TOKENS = 200  # the JSON form of the clarifier
CHART_WIDTH = 40  # characters of the longest bar
CHART_MAX_BARS = 25  # more categories than this are not drawn as bars
SPARK_MAX_POINTS = 60  # a long time series is shrunk to this many characters
SPARKS = "▁▂▃▄▅▆▇█"  # eight heights of a bar, from low to high

ClarifyMode = Literal["both", "union", "rules", "model", "off"]


# ---------------------------------------------------------------------------------------------
# 1. Clarifying questions: rules first, then the model.
# ---------------------------------------------------------------------------------------------


@dataclass
class Clarification:
    """Whether to ask the user a question back, and what was assumed if not.

    ask          True: do not run anything, ask `question` first
    kind         why: "period", "no measure", "unknown word", "vague" ("" when clear)
    question     the question back, for the user
    options      a few possible readings, to pick from
    source       who decided: "rules", "model" or "" (clear)
    assumptions  readings the assistant made without asking ("'last month' read as ...")
    periods      the same readings as days: [(first day, day after the last, the words)],
                 so that code can compare them with the period of the query
    model_seconds  time of the model call (0 when the rules decided or no call was made)
    """

    ask: bool = False
    kind: str = ""
    question: str = ""
    options: list[str] = field(default_factory=list)
    source: str = ""
    assumptions: list[str] = field(default_factory=list)
    periods: list = field(default_factory=list)
    model_seconds: float = 0.0


def week_start(day: date) -> date:
    """The Monday of a day's week (the shop's weeks start on Monday)."""
    return day - timedelta(days=day.weekday())


def month_start(day: date) -> date:
    return day.replace(day=1)


def add_months(day: date, months: int) -> date:
    """The first day of the month `months` after (or before, if negative) day's month."""
    index = day.year * 12 + day.month - 1 + months
    return date(index // 12, index % 12 + 1, 1)


# Words for relative periods, and how to turn each into [first day, day after the last).
# Each function gets the shop's today and the number in the phrase (for "last 7 days").
RELATIVE_PERIODS = [
    (r"\btoday\b|\btonight\b", lambda t, n: (t, t + timedelta(days=1))),
    (r"\byesterday\b", lambda t, n: (t - timedelta(days=1), t)),
    (r"\bthis week\b", lambda t, n: (week_start(t), week_start(t) + timedelta(days=7))),
    (
        r"\b(?:last|past|previous) week\b",
        lambda t, n: (week_start(t) - timedelta(days=7), week_start(t)),
    ),
    (r"\bthis month\b", lambda t, n: (month_start(t), add_months(t, 1))),
    (r"\b(?:last|past|previous) month\b", lambda t, n: (add_months(t, -1), month_start(t))),
    (r"\bthis year\b", lambda t, n: (date(t.year, 1, 1), t)),
    (
        r"\b(?:last|past|previous) year\b",
        lambda t, n: (date(t.year - 1, 1, 1), date(t.year, 1, 1)),
    ),
    (r"\b(?:last|past) (\d+) days\b", lambda t, n: (t - timedelta(days=n), t)),
    (r"\b(?:last|past) (\d+) weeks\b", lambda t, n: (t - timedelta(days=7 * n), t)),
    (r"\b(?:last|past) (\d+) months\b", lambda t, n: (add_months(t, -n), month_start(t))),
]

# Words that send a question to the visits table events, which covers fewer days.
EVENT_WORDS = re.compile(
    r"\b(visit|visits|visitor|visitors|session|sessions|events?|funnel|page views?|"
    r"add_to_cart|checkout|dau|mau|traffic|channel|channels|device|devices|active users?)\b",
    re.IGNORECASE,
)

# A ranking word in front of a thing that can be ranked in many ways.
RANKING = re.compile(
    r"\b(top|best|worst|biggest|largest|leading|main|most important|most valuable|key)\b"
    r"(?:\s+\d+)?\s+(customers?|clients?|buyers?|sellers?|products?|categor(?:y|ies)|"
    r"states?|cit(?:y|ies)|regions?)\b",
    re.IGNORECASE,
)
# Words that say by what to rank: a measure. If one of them is in the question, the ranking
# has its measure. ("most customers" is a measure too: a count.)
MEASURE_WORDS = re.compile(
    r"\b(revenue|sales|sold|selling|sell|orders?|items?|units|spent|spend|spending|money|"
    r"value|reais|price|prices|paid|payments?|freight|reviews?|score|scores|rated|rating|"
    r"ratings|stars|deliver\w*|late|count|number|how many|most \w+|visits|visitors|"
    r"conversion|by \w+)\b",
    re.IGNORECASE,
)
# Business words the shop's data do not have (no table or column holds them). A short list,
# written from the data dictionary's tables: it catches the usual suspects and nothing else.
# A word that is missing from this list is the model's job (step 2 of clarify()).
MISSING_WORDS = re.compile(
    r"\b(profits?|margins?|refunds?|refunded|returns|returned|stock|inventory|warehouses?|"
    r"marketing|advertising|ad spend|salar(?:y|ies)|employees?|discounts?|coupons?|nps|"
    r"net promoter)\b",
    re.IGNORECASE,
)
# An explicit year in the question: "in 2019".
YEAR = re.compile(r"\b(19\d\d|20\d\d)\b")
# Words that limit a question to a period: a year, a month's name, a date, "since", ...
PERIOD_WORDS = re.compile(
    r"\b(19\d\d|20\d\d|january|february|march|april|may|june|july|august|september|"
    r"october|november|december|since|before|after|between|until|today|yesterday|"
    r"last|past|previous|this (?:week|month|year))\b",
    re.IGNORECASE,
)


def mentions_period(question: str) -> bool:
    """True when the question limits itself to a period ("in 2017", "last month", "since
    May"). "Each month" is not a limit: it asks for one row per month."""
    return bool(PERIOD_WORDS.search(question))


def period_coverage(first: date, end: date, data_first: date, data_end: date) -> float:
    """The share of the days in [first, end) that lie in the usable data [data_first,
    data_end). 1.0: every day of the period has real data; 0.0: none."""
    days = (end - first).days
    if days <= 0:
        return 0.0
    inside = (min(end, data_end) - max(first, data_first)).days
    return max(0, inside) / days


def data_window(question: str) -> tuple[date, date, str]:
    """The days with usable data for this question: [first, end) and a name.

    A question about visits uses the visits table events (2018-04-01 to 2018-07-31); any
    other uses the orders, up to the day the data thin out (THIN_FROM)."""
    if EVENT_WORDS.search(question):
        return EVENTS_FIRST_DAY, EVENTS_LAST_DAY + timedelta(days=1), "the visits table events"
    return DATA_FIRST_DAY, THIN_FROM, "the orders"


def rule_clarify(question: str, today: date = SHOP_TODAY) -> Clarification:
    """The rules: periods the data do not cover, rankings without a measure, missing words.

    In:  the question and the shop's today.
    Out: a Clarification. ask=True with the question back when a rule fires; otherwise
         ask=False, with the readings of relative dates in `assumptions`.
    No model, no database: free, fast, and the same answer every time.
    """
    text = question.lower()
    first_ok, end_ok, source = data_window(question)
    last_ok = end_ok - timedelta(days=1)
    span = f"{first_ok.isoformat()} to {last_ok.isoformat()}"
    assumptions, periods = [], []

    # A relative period ("last week") is read against the shop's today. It is asked about
    # when less than half of its days have real data; otherwise it is answered, and the
    # reading is shown to the user.
    for pattern, period in RELATIVE_PERIODS:
        found = re.search(pattern, text)
        if not found:
            continue
        number = int(found.group(1)) if found.groups() else 0
        first, end = period(today, number)
        last = end - timedelta(days=1)
        reading = f"'{found.group(0)}' = {first.isoformat()} to {last.isoformat()}"
        if period_coverage(first, end, first_ok, end_ok) < 0.5:
            return Clarification(
                ask=True,
                kind="period",
                question=(
                    f"On the shop's calendar (today = {today.isoformat()}), {reading}, "
                    f"but {source} hold usable data only from {span}. Which period do "
                    "you mean?"
                ),
                options=[
                    f"the same length of time, moved back into the data: {moved_back(first, end, end_ok)}",
                    f"{first.isoformat()} to {last.isoformat()} as it is, with its missing days",
                ],
                source="rules",
            )
        note = ""
        if end > end_ok:
            note = f" (its days after {last_ok.isoformat()} have little or no data)"
        assumptions.append(f"{reading} on the shop's calendar{note}")
        periods.append((first, end, found.group(0)))

    # An explicit year outside the data: "in 2019".
    for found in YEAR.finditer(text):
        year = int(found.group(1))
        if date(year, 12, 31) < first_ok or date(year, 1, 1) >= end_ok:
            return Clarification(
                ask=True,
                kind="period",
                question=f"{source.capitalize()} hold data only from {span}; {year} is "
                "outside. Which period do you mean?",
                options=[span],
                source="rules",
            )

    # A ranking without a measure: "top customers" by revenue, by orders, by items?
    ranking = RANKING.search(text)
    if ranking:
        rest = text[: ranking.start()] + " " + text[ranking.end() :]
        if not MEASURE_WORDS.search(rest):
            thing = ranking.group(2)
            return Clarification(
                ask=True,
                kind="no measure",
                question=f"'{ranking.group(0)}' by what measure?",
                options=[f"{thing} by revenue", f"{thing} by number of orders"]
                + ([f"{thing} by items sold"] if "customer" not in thing else []),
                source="rules",
            )

    # A business word that no table holds.
    missing = MISSING_WORDS.search(text)
    if missing:
        return Clarification(
            ask=True,
            kind="unknown word",
            question=(
                f"The shop's data have no '{missing.group(0)}': there is no table or column "
                "for it. Did you mean something the data hold, such as revenue (item "
                "prices), freight, payments or review scores?"
            ),
            options=["revenue", "freight", "payments", "review scores"],
            source="rules",
        )
    return Clarification(assumptions=assumptions, periods=periods)


def moved_back(first: date, end: date, end_ok: date) -> str:
    """The period [first, end) moved back until it lies inside the usable data.

    A calendar month moves by whole months ("this month", September 2018, becomes July
    2018); any other period moves by its own length ("last week", 20 to 26 August 2018,
    becomes 13 to 19 August). Out: the moved period as text."""
    whole_months = first.day == 1 and end.day == 1
    length = (end - first).days
    steps = 0
    while end > end_ok and steps < 1000:  # 1000: a guard, never reached in practice
        steps += 1
        if whole_months:
            months = (end.year - first.year) * 12 + end.month - first.month
            first, end = add_months(first, -months), add_months(end, -months)
        else:
            first, end = first - timedelta(days=length), end - timedelta(days=length)
    return f"{first.isoformat()} to {(end - timedelta(days=1)).isoformat()}"


class ClarifyReply(BaseModel):
    """The form the model fills in (enforced by the server while it writes).

    unknown_words  business words of the question that the description does not explain
    kind           "clear", or why the question needs a question back
    question_back  one short question for the user ("" when clear)
    The unknown words come first, so the model looks for them before it decides.
    """

    unknown_words: list[str]
    kind: Literal["clear", "unknown word", "no measure", "vague"]
    question_back: str


CLARIFY_PROMPT = SystemPrompt(
    name="answer-clarify",
    version=1,
    text=(
        "You check questions about the database of an online shop BEFORE anyone writes SQL "
        "for them. Decide whether the question is clear enough to answer with one SQL query "
        "on the tables described below.\n"
        "Today is {today} on the shop's calendar; relative dates such as 'last month' are "
        "clear.\n"
        "Ask back only in one of these three cases:\n"
        "- unknown word: the question needs a business word that neither the tables nor the "
        "business definitions below explain, and the data cannot measure (for example profit "
        "or stock). Put those words in unknown_words. A word the definitions explain, such "
        "as revenue, is never unknown.\n"
        "- no measure: the question asks for a ranking (top, best, biggest, most important) "
        "and does not say by what to rank (revenue, orders, items, reviews, ...). A question "
        "without a ranking word is never 'no measure'.\n"
        "- vague: the question names nothing to count or sum, so no single query could "
        "answer it (for example 'How are we doing?').\n"
        "In every other case the kind is clear, also when the SQL would be hard: most "
        "questions are clear, and a needless question back wastes the user's time.\n"
        'Answer with one JSON object: {{"unknown_words": [...], "kind": "clear" | '
        '"unknown word" | "no measure" | "vague", "question_back": "<one short question for '
        'the user, or empty>"}}\n'
        "\n"
        "The tables:\n"
        "{context}"
    ),
)


def model_clarify(question: str, client, context: str, today: date = SHOP_TODAY):
    """Ask the model whether the question is clear, in the fixed form ClarifyReply.

    In:  the question, the model client (anything with post(path, body) -> dict), the
         product's schema context (what the model knows of the database), the shop's today.
    Out: a Clarification (source "model"). If the model gives no valid form after the
         retries of ask_structured(), the question counts as clear: a broken clarifier
         must not stop the assistant (the sanity checks still run later).
    """
    messages = [
        {
            "role": "system",
            "content": CLARIFY_PROMPT.text.format(today=today.isoformat(), context=context),
        },
        {"role": "user", "content": question},
    ]
    started = time.perf_counter()
    calls_before = len(getattr(client, "calls", []))  # the caching client lists its calls
    # mode="schema": the server enforces the form while the model writes (constrained
    # decoding), so the reply is always valid JSON of the right shape.
    reply = ask_structured(
        ClarifyReply, messages, mode="schema", max_tokens=CLARIFY_MAX_TOKENS, post=client.post
    )
    seconds = time.perf_counter() - started
    # A reply from the cache took no time now; the caching client remembers how long the
    # model took when it was really asked, which is the time worth showing.
    recorded = getattr(client, "calls", [])[calls_before:]
    if recorded:
        seconds = sum(call.seconds for call in recorded)
    form = reply.value
    if form is None or form.kind == "clear":
        return Clarification(model_seconds=seconds)
    back = form.question_back.strip() or "Could you say more precisely what you want to know?"
    return Clarification(
        ask=True,
        kind=form.kind,
        question=back,
        options=[f"unknown: {w}" for w in form.unknown_words],
        source="model",
        model_seconds=seconds,
    )


def clarify(
    question: str,
    client=None,
    context: str = "",
    mode: ClarifyMode = "both",
    today: date = SHOP_TODAY,
) -> Clarification:
    """Decide whether to ask the user a question back.

    In:  the question, the model client and the schema context (needed for every mode but
         "rules" and "off"), the mode, and the shop's today. The modes:
           "rules"  the rules only (no model call)
           "model"  the model only
           "union"  the rules, then the model if the rules found nothing; the model may ask
                    for any reason (the first version we measured)
           "both"   the product: the rules, then the model, but the model's "no measure" is
                    ignored. The rules check rankings word by word; on our questions the
                    model called rankings that name their measure ("top 10 customers by
                    money spent") unclear 4 times out of 26 clear questions.
           "off"    never ask
    Out: a Clarification. The readings of relative dates by the rules are kept in every mode
         but "off", because the user must see them.
    """
    if mode == "off":
        return Clarification()
    rules = rule_clarify(question, today)
    if mode == "rules" or (rules.ask and mode != "model"):
        return rules
    by_model = model_clarify(question, client, context, today)
    by_model.assumptions, by_model.periods = rules.assumptions, rules.periods
    if mode == "both" and by_model.kind == "no measure":
        # The rules looked for a ranking without a measure and found none: trust them.
        return Clarification(
            assumptions=rules.assumptions,
            periods=rules.periods,
            model_seconds=by_model.model_seconds,
        )
    return by_model


# ---------------------------------------------------------------------------------------------
# 2. Provenance: what the query read, which period, which filters.
# ---------------------------------------------------------------------------------------------


@dataclass
class Provenance:
    """Where the numbers come from, read from the query that ran.

    tables       the tables the query read
    period       the date conditions, as "order_purchase_timestamp >= 2018-08-01" ...
    first, end   the period as days: from `first` to before `end` (None if not limited)
    filters      the other WHERE / HAVING conditions, as SQL
    grouping     the GROUP BY, ORDER BY and LIMIT, in words
    real_clock   True when the query reads the server's real date (CURRENT_DATE, now())
    definitions  the business definitions whose word is in the question
    """

    tables: list[str] = field(default_factory=list)
    period: list[str] = field(default_factory=list)
    first: date | None = None
    end: date | None = None
    filters: list[str] = field(default_factory=list)
    grouping: list[str] = field(default_factory=list)
    real_clock: bool = False
    definitions: list[str] = field(default_factory=list)


# The comparisons a date condition can use, and which side of the period each one limits.
LOWER = {exp.GTE: 0, exp.GT: 1}  # column >= day: from day; column > day: from the day after
UPPER = {exp.LT: 0, exp.LTE: 1}  # column < day: up to before day; <= day: the day included
DATE_TEXT = re.compile(r"^\d{4}-\d{2}-\d{2}")


def literal_day(node) -> date | None:
    """The day of a literal such as '2018-08-01', DATE '2018-08-01' or '2018-08-01'::date;
    None when the node is not a date literal."""
    while isinstance(node, (exp.Cast, exp.Paren)):
        node = node.this
    if isinstance(node, exp.Literal) and node.is_string and DATE_TEXT.match(node.this):
        return date.fromisoformat(node.this[:10])
    return None


def read_period(tree) -> tuple[list[str], date | None, date | None, list]:
    """The date conditions of a query: their text, and the period they make.

    Out: (conditions as text, first day or None, the day after the last or None, the
    condition nodes, so that the filters do not list them twice).
    """
    texts, nodes, first, end = [], [], None, None
    for node in tree.find_all(exp.GTE, exp.GT, exp.LT, exp.LTE, exp.EQ, exp.Between):
        if isinstance(node, exp.Between):
            low, high = literal_day(node.args["low"]), literal_day(node.args["high"])
            if low and high:
                first = max(first, low) if first else low
                after = high + timedelta(days=1)
                end = min(end, after) if end else after
                texts.append(node.sql("postgres"))
                nodes.append(node)
            continue
        day = literal_day(node.expression)
        if day is None:
            continue
        if type(node) in LOWER:
            day = day + timedelta(days=LOWER[type(node)])
            first = max(first, day) if first else day
        elif type(node) in UPPER:
            day = day + timedelta(days=UPPER[type(node)])
            end = min(end, day) if end else day
        else:  # column = day: one day
            first, end = day, day + timedelta(days=1)
        texts.append(node.sql("postgres"))
        nodes.append(node)
    return texts, first, end, nodes


def condition_parts(condition) -> list:
    """Split a condition joined with AND into its parts: a AND b AND c -> [a, b, c]."""
    if isinstance(condition, exp.And):
        return condition_parts(condition.this) + condition_parts(condition.expression)
    return [condition]


def provenance(sql: str, question: str = "", dictionary=None) -> Provenance:
    """Read the provenance of a query with sqlglot.

    In:  the SQL that ran, the question, and the data dictionary (for the definitions; None:
         no definitions).
    Out: a Provenance. A query sqlglot cannot read gives a Provenance with the tables only
         (the safe tool parsed it before it ran, so this is rare).
    """
    checked = check_sql(sql)
    found = Provenance(tables=sorted(checked.tables) if checked.ok else [])
    try:
        tree = sqlglot.parse_one(sql, read="postgres")
    except (ParseError, TokenError):
        return found
    found.period, found.first, found.end, date_nodes = read_period(tree)
    # The other conditions, in every SELECT of the query (CTEs included).
    for clause in tree.find_all(exp.Where, exp.Having):
        for part in condition_parts(clause.this):
            if any(part is node or node in part.walk() for node in date_nodes):
                continue
            if part.find(exp.CurrentDate, exp.CurrentTimestamp):
                continue  # reported as real_clock below
            found.filters.append(part.sql("postgres"))
    # CURRENT_DATE, CURRENT_TIMESTAMP and now() read the server's real calendar (2026).
    found.real_clock = bool(
        tree.find(exp.CurrentDate, exp.CurrentTimestamp, exp.CurrentTime)
        or any(f.name.lower() == "now" for f in tree.find_all(exp.Anonymous))
    )
    # How the final rows were made: the outermost SELECT's GROUP BY, ORDER BY and LIMIT.
    # GROUP BY 1 means "by the first column": the number is replaced by the column's name.
    names = [s.alias_or_name for s in tree.selects] if isinstance(tree, exp.Query) else []
    for part, words in (("group", "grouped by"), ("order", "sorted by"), ("limit", "limit")):
        node = tree.args.get(part)
        if node is not None:
            text = node.sql("postgres").replace(" NULLS FIRST", "").replace(" NULLS LAST", "")
            text = re.sub(r"^(GROUP BY|ORDER BY|LIMIT)\s+", "", text)
            if part != "limit":
                text = re.sub(
                    r"\b(\d+)\b",
                    lambda m: (
                        names[int(m.group(1)) - 1]
                        if 0 < int(m.group(1)) <= len(names)
                        else m.group(1)
                    ),
                    text,
                )
            found.grouping.append(f"{words} {text}")
    if dictionary is not None:
        found.definitions = touched_definitions(question, dictionary)
    return found


def touched_definitions(question: str, dictionary) -> list[str]:
    """The business definitions of the dictionary whose words appear in the question.

    A term that lists several words with "and" ("delivery and late") matches when one of
    them is in the question; any other term ("order value") needs all its words. A word
    matches by its first five letters, so "delivery" also finds "delivered". The words
    "order" and "orders" alone match nothing: almost every question has them."""
    text = question.lower()
    found = []
    for definition in dictionary.definitions:
        words = [w for w in re.split(r"[^a-z]+", definition.term.lower()) if len(w) > 3]
        words = [w for w in words if w not in {"shop", "with", "order", "orders"}]
        hits = [bool(re.search(rf"\b{re.escape(w[:5])}", text)) for w in words]
        joined_by_and = " and " in definition.term
        if words and (any(hits) if joined_by_and else all(hits)):
            found.append(f"{definition.term}: {definition.rule}")
    return found


# ---------------------------------------------------------------------------------------------
# 3. Deterministic computation: what each column is, and the facts code computes.
# ---------------------------------------------------------------------------------------------

# The kinds of column, decided from the values, the SQL and the name.
#   date     dates, timestamps, or texts like 2018-08 / 2018-08-01
#   text     words and ids
#   key      a number that names a row (a year, a month number, a rank), never added up
#   count    COUNT(...), or a name like orders / customers / n
#   distinct count  COUNT(DISTINCT ...): never added up (one person can be in two rows)
#   sum      SUM(...), or a name like revenue / total
#   average  AVG(...), or a name like avg / mean / average
#   share    a division, or a name like share / rate / percent / conversion
#   number   any other number (a MIN, a MAX, a running total, ...)
#   flag     true / false
ADDITIVE = ("count", "sum")
OTHER_NUMBERS = ("distinct count", "share", "average", "number")
KEY_NAMES = re.compile(r"^(year|month|week|day|dow|hour|quarter|rank|position|place|n_orders)$")
SHARE_NAMES = re.compile(r"(share|pct|percent|rate|ratio|conversion|retention|churn)")
AVERAGE_NAMES = re.compile(r"(avg|average|mean|median)")
COUNT_NAMES = re.compile(r"(count|^n$|^n_|number|orders|customers|sellers|items|visitors)")
SUM_NAMES = re.compile(r"(revenue|total|sum|value|amount|freight|price|spent|paid)")
MONTH_TEXT = re.compile(r"^\d{4}-\d{2}(-\d{2})?$")


def is_number(value) -> bool:
    """True for int, float and Decimal (not for True/False, which Python counts as ints)."""
    return isinstance(value, (int, float, Decimal)) and not isinstance(value, bool)


def as_day(value) -> date | None:
    """A cell as a date: a date, the day of a datetime, or a text like 2018-08(-01)."""
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    if isinstance(value, str) and MONTH_TEXT.match(value):
        return date.fromisoformat(value if len(value) == 10 else value + "-01")
    return None


def output_expressions(sql: str) -> dict[str, exp.Expression]:
    """For each output column name, the expression that computes it, followed through CTEs.

    `SELECT month, revenue FROM m` gives nothing about revenue by itself; if a CTE says
    `sum(oi.price) AS revenue`, the name revenue is followed to that SUM.
    """
    try:
        tree = sqlglot.parse_one(sql, read="postgres")
    except (ParseError, TokenError):
        return {}
    aliases: dict[str, exp.Expression] = {}
    for alias in tree.find_all(exp.Alias):
        aliases.setdefault(alias.alias.lower(), alias.this)
    found = {}
    for select in tree.selects if isinstance(tree, exp.Query) else []:
        name = select.alias_or_name.lower()
        expression = select.unalias()
        for _ in range(3):  # follow a bare column name to its alias, at most three steps
            if isinstance(expression, exp.Column) and expression.name.lower() in aliases:
                followed = aliases[expression.name.lower()]
                if followed is expression:
                    break
                expression = followed
            else:
                break
        found[name] = expression
    return found


def expression_kind(expression) -> str:
    """The kind of a column from its SQL expression ("" when the SQL does not say)."""
    while isinstance(expression, (exp.Round, exp.Cast, exp.Paren, exp.Coalesce)):
        expression = expression.this
    if isinstance(expression, exp.Window):
        return "number"  # a running total or a rank: not to be added up
    if isinstance(expression, exp.Div):
        return "share"
    if isinstance(expression, exp.Count):
        # COUNT(DISTINCT ...) is not additive: one visitor active on two days is counted
        # on both days, so the daily numbers add up to more than the visitors. Code cannot
        # tell when the groups happen to split the people cleanly, so it never adds them.
        return "distinct count" if expression.find(exp.Distinct) else "count"
    if isinstance(expression, exp.Sum):
        return "sum"
    if isinstance(expression, exp.Avg):
        return "average"
    if isinstance(expression, (exp.Min, exp.Max)):
        return "number"
    if isinstance(expression, exp.Extract):
        return "key"
    return ""


def column_kinds(result: SqlResult) -> dict[str, str]:
    """The kind of every column of a result (see the list above).

    In:  the safe tool's result. Out: {column name: kind}.
    The values decide first (dates, texts, numbers), then the SQL, then the name.
    """
    expressions = output_expressions(result.sql)
    kinds = {}
    for index, name in enumerate(result.columns):
        values = [row[index] for row in result.rows if row[index] is not None]
        lower = name.lower()
        if values and all(isinstance(v, bool) for v in values):
            kinds[name] = "flag"  # true / false: neither a key of the row nor a number
        elif values and all(as_day(v) for v in values):
            kinds[name] = "date"
        elif not values or not all(is_number(v) for v in values):
            kinds[name] = "text"
        elif KEY_NAMES.match(lower):
            kinds[name] = "key"
        elif SHARE_NAMES.search(lower):
            kinds[name] = "share"  # the name wins: "share" computed as SUM(...)/SUM(...)
        elif AVERAGE_NAMES.search(lower):
            kinds[name] = "average"  # the name wins: an average written as sum / 7
        else:
            kind = expression_kind(expressions.get(lower))
            if not kind:
                if COUNT_NAMES.search(lower):
                    kind = "count"
                elif SUM_NAMES.search(lower):
                    kind = "sum"
                else:
                    kind = "number"
            kinds[name] = kind
    return kinds


@dataclass
class Fact:
    """One number computed by code, with how it was computed.

    label  what it is: "total of revenue over 12 rows"
    value  the number (Decimal, exact)
    text   the number as the user and the model see it: "13,591,643.70" or "42.0%"
    how    the arithmetic, written out: "41,746 / 99,441 × 100 = 42.0%"
    """

    label: str
    value: Decimal
    text: str
    how: str = ""


def to_decimal(value) -> Decimal:
    """A number as an exact Decimal. A float goes through its shortest text form, so 0.1
    becomes Decimal("0.1") and not 0.1000000000000000055511151231257827."""
    return value if isinstance(value, Decimal) else Decimal(str(value))


def fmt(value) -> str:
    """A cell or a fact as text, the same way everywhere (the table, the facts, the chart).

    Numbers get commas between thousands; a number of 100 or more gets at most 2 decimals,
    a smaller one at most 4; trailing zeros of the decimals are dropped, except that money-
    like numbers with 2 decimals keep them (13,591,643.70). Dates are ISO (2018-08-01).
    """
    if value is None:
        return "NULL"
    if isinstance(value, datetime):
        return value.isoformat(sep=" ")
    if isinstance(value, date):
        return value.isoformat()
    if isinstance(value, (list, tuple)):  # an array cell: each item written the same way
        return "[" + ", ".join(fmt(item) for item in value) + "]"
    if not is_number(value):
        return str(value)
    number = to_decimal(value)
    if number == number.to_integral_value() and not (
        isinstance(value, Decimal) and value.as_tuple().exponent == -2
    ):
        return f"{int(number):,}"
    places = 2 if abs(number) >= 100 else 4
    text = f"{number:,.{places}f}"
    if places == 4 or not text.endswith("0") or isinstance(value, float):
        text = text.rstrip("0").rstrip(".") if "." in text else text
    return text


def percent(part: Decimal, whole: Decimal) -> Decimal | None:
    """part / whole × 100, rounded to one decimal; None when whole is 0."""
    if whole == 0:
        return None
    return (part / whole * 100).quantize(Decimal("0.1"))


def label_of(row: tuple, key_indexes: list[int]) -> str:
    """The name of a row: its key cells joined, such as "SP" or "SP / 2018-08-01"."""
    return " / ".join(fmt(row[i]) for i in key_indexes) or "the row"


def main_measure(kinds: dict[str, str], question: str = "") -> str | None:
    """The column the answer is about.

    In:  the column kinds, and the question. Out: a column name, or None.
    A number column whose name has a word of the question comes first ("stickiness" for a
    question about stickiness); then the first count or sum; then the first other number.
    """
    numbers = [n for n, k in kinds.items() if k in (*ADDITIVE, *OTHER_NUMBERS)]
    words = set(re.findall(r"[a-z]{3,}", question.lower()))
    for name in numbers:
        if words & set(re.findall(r"[a-z]{3,}", name.lower())):
            return name
    for wanted in (ADDITIVE, OTHER_NUMBERS):
        for name in numbers:
            if kinds[name] in wanted:
                return name
    return None


def compute_facts(
    result: SqlResult, kinds: dict[str, str] | None = None, question: str = ""
) -> list[Fact]:
    """The facts code computes from a result, with exact decimal arithmetic.

    In:  the safe tool's result, its column kinds (None: column_kinds(result)), and the
         question (to choose the column the facts are about, see main_measure).
    Out: a short list of Facts, for a table of two rows or more:
         - for a count or a sum: the total, and the largest and smallest row with its share
           of the total;
         - for another number: only the largest and smallest row (an average of averages,
           or a total of shares, would be a wrong number);
         - for a time series (a date column): the first and the last period, and the change
           from the period before the last to the last, as a difference and in percent.
         Nothing when the table was cut at the row limit: a total of the rows that came
         back is not the total.
    """
    if not result.ok or result.truncated or result.row_count < 2:
        return []
    kinds = kinds or column_kinds(result)
    measure = main_measure(kinds, question)
    if measure is None:
        return []
    y = result.columns.index(measure)
    keys = [i for i, c in enumerate(result.columns) if kinds[c] in ("date", "text", "key")]
    rows = [r for r in result.rows if is_number(r[y])]
    if len(rows) < 2:
        return []
    values = [to_decimal(r[y]) for r in rows]
    facts = []
    if kinds[measure] in ADDITIVE:
        total = sum(values, Decimal(0))
        facts.append(
            Fact(
                f"total of {measure} over the {len(rows)} rows",
                total,
                fmt(total),
                " + ".join(fmt(v) for v in values[:3]) + (" + ..." if len(values) > 3 else ""),
            )
        )
    for which, pick in (("largest", max), ("smallest", min)):
        value = pick(values)
        row = rows[values.index(value)]
        name = label_of(row, keys)
        facts.append(Fact(f"{which} {measure}: {name}", value, fmt(value)))
        if kinds[measure] in ADDITIVE:
            share = percent(value, total)
            if share is not None:
                facts.append(
                    Fact(
                        f"share of {name} in the total of {measure}",
                        share,
                        f"{share}%",
                        f"{fmt(value)} / {fmt(total)} × 100 = {share}%",
                    )
                )
    dates = [i for i, c in enumerate(result.columns) if kinds[c] == "date"]
    # One time series (one date column and nothing else as key), of a measure whose change
    # means something: a count, a sum or an average. (A change of a share in percent, or of
    # a clock's offset, reads wrongly; the table shows those values as they are.)
    if dates and len(keys) == 1 and kinds[measure] in (*ADDITIVE, "average"):
        x = dates[0]
        series = sorted(rows, key=lambda r: as_day(r[x]))
        first, before, last = series[0], series[-2], series[-1]
        facts.append(Fact(f"first period: {fmt(first[x])}", to_decimal(first[y]), fmt(first[y])))
        facts.append(Fact(f"last period: {fmt(last[x])}", to_decimal(last[y]), fmt(last[y])))
        old, new = to_decimal(before[y]), to_decimal(last[y])
        facts.append(
            Fact(
                f"change from {fmt(before[x])} to {fmt(last[x])}",
                new - old,
                fmt(new - old),
                f"{fmt(new)} - {fmt(old)} = {fmt(new - old)}",
            )
        )
        change = percent(new - old, old)
        if change is not None:
            facts.append(
                Fact(
                    f"change from {fmt(before[x])} to {fmt(last[x])} in percent",
                    change,
                    f"{change}%",
                    f"({fmt(new)} - {fmt(old)}) / {fmt(old)} × 100 = {change}%",
                )
            )
    return facts


# ---------------------------------------------------------------------------------------------
# 4. Sanity checks.
# ---------------------------------------------------------------------------------------------


@dataclass
class Check:
    """One problem a sanity check found.

    level  "stop": do not use the numbers before a person looked; "warn": read with care
    text   what was found, in plain words
    """

    level: Literal["stop", "warn"]
    text: str


MONEY_NAMES = re.compile(r"(revenue|price|value|freight|payment|paid|spent|amount|total)")


def sanity_checks(
    result: SqlResult,
    kinds: dict[str, str],
    found: Provenance,
    question: str = "",
    expected: list | None = None,
) -> list[Check]:
    """Quick tests that a result is possible at all, and honest about its period.

    In:  the result, its column kinds, the provenance of its query, the question, and the
         periods the clarifier read from the question ([(first, end, words)], or None).
    Out: the problems found, "stop" ones first. An empty list means nothing was found; it
         does not mean the number is right (no check can know the question's intent).
    """
    checks = []
    first_ok, end_ok, source = data_window(question + " " + " ".join(found.tables))
    if source == "the orders":
        end_ok = DATA_LAST_DAY + timedelta(days=1)  # for orders, the window ends at the last order
    if found.real_clock:
        checks.append(
            Check(
                "stop",
                "the query reads the server's real date (CURRENT_DATE, now()), which is "
                f"years after the shop's data; the shop's today is {SHOP_TODAY.isoformat()}",
            )
        )
    # The period of the question (read by the rules) against the period of the query.
    for first, end, words in expected or []:
        asked = f"{first} to {end - timedelta(days=1)}"
        if (found.first, found.end) != (first, end):
            ran = "no date filter at all"
            if found.first or found.end:
                start = found.first or "the start"
                stop = found.end - timedelta(days=1) if found.end else "the end"
                ran = f"{start} to {stop}"
            checks.append(
                Check("stop", f"the question's '{words}' is {asked}, but the query used {ran}")
            )
    whole_window = (found.first or date.min) <= first_ok and (found.end or date.max) >= end_ok
    if not expected and found.period and not mentions_period(question) and not whole_window:
        # (A filter that keeps every day of the data limits nothing, so it is not reported.)
        checks.append(
            Check(
                "warn",
                "the query limits the dates (" + "; ".join(found.period) + "), but the "
                "question names no period: the model added it",
            )
        )
    if found.first and found.first >= DATA_LAST_DAY + timedelta(days=1):
        checks.append(
            Check("stop", f"the query asks for days after the data end ({DATA_LAST_DAY})")
        )
    if found.end and found.end <= DATA_FIRST_DAY:
        checks.append(
            Check("stop", f"the query asks for days before the data start ({DATA_FIRST_DAY})")
        )
    if source == "the orders" and found.end and found.end > THIN_FROM:
        # How much of the period lies in the thin end of the data.
        start = max(found.first or DATA_FIRST_DAY, DATA_FIRST_DAY)
        stop = min(found.end, DATA_LAST_DAY + timedelta(days=1))
        thin = (stop - max(start, THIN_FROM)).days
        total = (stop - start).days
        if thin > 0 and total > 0:
            checks.append(
                Check(
                    "warn",
                    f"{thin} of the period's {total} days lie from {THIN_FROM} on, where the "
                    "data thin out (orders fall from 256 on 20 August 2018 to 14 on the "
                    "29th): those days are incomplete",
                )
            )
    if not result.ok:
        return checks
    if result.row_count == 0:
        checks.append(
            Check(
                "warn",
                "no rows came back: maybe a filter on a value or a period that has no data",
            )
        )
    if result.truncated:
        checks.append(
            Check(
                "warn",
                f"the table was cut at {result.row_count:,} rows: no totals were computed, "
                "and the rows shown are not all the rows",
            )
        )
    for index, name in enumerate(result.columns):
        kind = kinds.get(name, "")
        values = [row[index] for row in result.rows if row[index] is not None]
        numbers = [to_decimal(v) for v in values if is_number(v)]
        lower = name.lower()
        if kind == "share" and numbers:
            # A share is a fraction (0 to 1) or a percent (0 to 100): above 100 it is
            # impossible either way. (Between 1 and 100 code cannot tell 1.5% from 150%.)
            if max(numbers) > 100:
                checks.append(Check("stop", f"{name}: a share above 100% ({fmt(max(numbers))})"))
            if min(numbers) < 0:
                checks.append(Check("stop", f"{name}: a negative share ({fmt(min(numbers))})"))
        negative = kind in ("count", "distinct count", "sum") and numbers and min(numbers) < 0
        if negative and (kind != "sum" or MONEY_NAMES.search(lower)):
            checks.append(
                Check("stop", f"{name}: a negative {kind} ({fmt(min(numbers))}) is impossible")
            )
        if kind == "date":
            days = [as_day(v) for v in values]
            outside = [d for d in days if d < first_ok - timedelta(days=31) or d > DATA_LAST_DAY]
            if outside:
                checks.append(
                    Check(
                        "warn",
                        f"{name}: {len(outside)} date(s) outside the data of {source} "
                        f"({first_ok} to {DATA_LAST_DAY}), such as {outside[0]}",
                    )
                )
            late = [d for d in days if d >= THIN_FROM]
            if late and not any("thin out" in c.text for c in checks):
                checks.append(
                    Check(
                        "warn",
                        f"{name}: {len(late)} period(s) from {THIN_FROM} on, where the data "
                        "thin out: those rows are incomplete, not a real drop",
                    )
                )
    if result.row_count == 1 and len(result.columns) == 1:
        value = result.rows[0][0]
        if value is None or (is_number(value) and value == 0):
            checks.append(
                Check(
                    "warn",
                    "the answer is 0 or empty: a real zero, or a filter that matched nothing "
                    "(a value spelled differently, a period without data)",
                )
            )
        elif is_number(value) and value != 0 and to_decimal(value) % 1000 == 0:
            checks.append(
                Check(
                    "warn",
                    f"a suspiciously round number ({fmt(value)}): real totals are rarely "
                    "round; check for a LIMIT or a constant in the query",
                )
            )
    checks.sort(key=lambda c: c.level != "stop")
    return checks


# ---------------------------------------------------------------------------------------------
# 5. The explanation, and the check of its numbers.
# ---------------------------------------------------------------------------------------------

# Version 1 had a fifth rule: 'If the table has no rows, write only: "The query returned no
# rows."' On the 43 verified results of the examples half, the model wrote that sentence for
# 5 tables that HAD rows (7 to 2,997 of them). Code already answers an empty table without
# the model (see answer()), so version 2 drops the rule: a rule that code enforces does not
# belong in a prompt, where it can only be misapplied. Version 3 adds rule 3: in version 2
# the model called the highest of the 30 rows it saw "the highest" (49 sessions on 2018-04-30,
# while the fact said 68 on 2018-07-20).
EXPLAIN_PROMPT = SystemPrompt(
    name="answer-explain",
    version=3,
    text=(
        "You explain the result of a database query to a colleague at Orbit, an online "
        "shop, in plain English.\n"
        "Rules:\n"
        "1. Use only the table and the facts in the message. You do not see the database "
        "and know nothing else about it.\n"
        "2. Every number you write must appear in the table or the facts, written exactly as "
        "there. Do not round, add, subtract, divide or compare numbers yourself: the facts "
        "hold the totals, shares and changes, computed by code.\n"
        "3. The table may show only its first rows, while the facts cover all of them: say "
        "highest, lowest, most or total only when a fact says it.\n"
        "4. Write two or three short sentences: first the direct answer to the question, "
        "then the one thing most worth noticing.\n"
        "5. Do not describe the query and do not repeat the question."
    ),
)


def table_text(result: SqlResult, max_rows: int) -> str:
    """The table as text, every cell written with fmt(), as the model and the user see it."""
    lines = [" | ".join(result.columns)]
    lines += [" | ".join(fmt(v) for v in row) for row in result.rows[:max_rows]]
    return "\n".join(lines)


def explain_message(
    question: str, result: SqlResult, facts: list[Fact], found: Provenance | None = None
) -> str:
    """The user message of the explanation: the question, the table, the facts, the period.

    Only the result goes in: no SQL, no schema. The model can explain the table it sees and
    nothing else."""
    shown = min(result.row_count, EXPLAIN_ROWS)
    cut = f", cut at {result.row_count:,} rows" if result.truncated else ""
    parts = [
        f"Question: {question}",
        "",
        f"Table ({result.row_count:,} rows{cut}; showing {shown}):",
        table_text(result, EXPLAIN_ROWS),
    ]
    if facts:
        parts += ["", "Facts computed by code:"]
        parts += [f"- {f.label}: {f.text}" for f in facts]
    if found and (found.first or found.end):
        start = found.first.isoformat() if found.first else "the start of the data"
        stop = (found.end - timedelta(days=1)).isoformat() if found.end else "the end"
        parts += ["", f"Period of the query: {start} to {stop}"]
    return "\n".join(parts)


def explain(question: str, result: SqlResult, facts: list[Fact], client, found=None):
    """Ask the model for two or three sentences about the result.

    In:  the question, the result, the facts, the model client, the provenance (for the
         period). Out: (the text, the seconds the model took).
    """
    body = {
        "messages": [
            {"role": "system", "content": EXPLAIN_PROMPT.text},
            {"role": "user", "content": explain_message(question, result, facts, found)},
        ],
        "temperature": 0,  # always the most likely next token: the same answer every time
        "max_tokens": EXPLAIN_MAX_TOKENS,
    }
    started = time.perf_counter()
    reply = client.post("/v1/chat/completions", body)
    seconds = time.perf_counter() - started
    calls = getattr(client, "calls", None)  # the caching client remembers the first time
    if calls:
        seconds = calls[-1].seconds
    choice = reply["choices"][0]
    text = (choice["message"]["content"] or "").strip()
    if choice.get("finish_reason") == "length":
        # Cut off at EXPLAIN_MAX_TOKENS in the middle of a sentence (once, in the middle of a
        # number: "29,396.6" for 29,396.66): keep only the sentences that were finished.
        finished = SENTENCE_END.split(text)[:-1]
        text = " ".join(finished)
    return text, seconds


# What counts as a number in a text, and what does not.
MONTHS = "january|february|march|april|may|june|july|august|september|october|november|december"
MONTH_NUMBER = {m[:3]: i + 1 for i, m in enumerate(MONTHS.split("|"))}
ISO_DATE = re.compile(r"\b(\d{4})-(\d{2})(?:-(\d{2}))?(?:[ T]\d{2}:\d{2}(?::\d{2})?)?\b")
WORD_DATE = re.compile(
    rf"\b(?:(\d{{1,2}})\s+)?({MONTHS}|jan|feb|mar|apr|jun|jul|aug|sep|sept|oct|nov|dec)\.?"
    rf"(?:\s+(\d{{1,2}})(?:st|nd|rd|th)?,?)?\s+(\d{{4}})\b",
    re.IGNORECASE,
)
# A day of a month without a year: "September 4", "4 September".
DAY_OF_MONTH = re.compile(
    rf"\b(?:({MONTHS})\.?\s+(\d{{1,2}})(?:st|nd|rd|th)?|(\d{{1,2}})\s+({MONTHS}))\b",
    re.IGNORECASE,
)
# A length of time as Python and PostgreSQL write an interval: "0:01:34", "2 days, 0:00:02".
DURATION = re.compile(r"\b(?:\d+ days?, )?\d{1,2}:\d{2}:\d{2}(?:\.\d+)?\b")
CLOCK_TIME = re.compile(r"\b\d{1,2}:\d{2}\b")
ID_LIKE = re.compile(r"\b(?=[A-Za-z0-9_]*\d)(?=[A-Za-z0-9_]*[A-Za-z_])[A-Za-z0-9_]{5,}\b")
ORDINAL = re.compile(r"\b\d+(?:st|nd|rd|th)\b", re.IGNORECASE)
NUMBER = re.compile(
    r"(?<![\w.,])(-?\d{1,3}(?:,\d{3})+(?:\.\d+)?|-?\d+(?:\.\d+)?)"
    r"(\s*%|\s*percent\b)?(\s*(?:million|thousand|billion)\b|[kKM]\b)?"
)
HEDGES = re.compile(r"\b(about|around|roughly|approximately|nearly|almost|over|some)\s*(R\$\s*)?$")
SCALES = {"thousand": 1_000, "k": 1_000, "million": 1_000_000, "m": 1_000_000, "billion": 10**9}


@dataclass
class FoundNumber:
    """A number found in a text: what was written, its value and how precisely.

    raw       the text, such as "13.6 million" or "42.0%"
    value     the number written (13.6), before the scale
    decimals  how many decimals were written (1): the precision to compare with
    scale     1, 1,000, 1,000,000 (from "thousand", "million")
    percent   True when followed by % or "percent"
    hedged    True after "about", "around", ...: rounding to the written digits is fine
    """

    raw: str
    value: Decimal
    decimals: int
    scale: int = 1
    percent: bool = False
    hedged: bool = False


def find_dates(text: str) -> tuple[list[tuple[int, int, int | None]], str]:
    """The dates of a text, and the text with them blanked out.

    Out: ([(year or None, month, day or None), ...], the text without the dates).
    "2018-08-01", "2018-08", "August 2018", "1 August 2018", "August 1, 2018" and
    "September 4" (no year) are dates; their digits must not be read as numbers later."""
    found = []

    def iso(match):
        day = int(match.group(3)) if match.group(3) else None
        found.append((int(match.group(1)), int(match.group(2)), day))
        return " " * len(match.group(0))

    def words(match):
        day = match.group(1) or match.group(3)
        month = MONTH_NUMBER[match.group(2).lower()[:3]]
        found.append((int(match.group(4)), month, int(day) if day else None))
        return " " * len(match.group(0))

    def day_of_month(match):
        month = MONTH_NUMBER[(match.group(1) or match.group(4)).lower()[:3]]
        found.append((None, month, int(match.group(2) or match.group(3))))
        return " " * len(match.group(0))

    text = ISO_DATE.sub(iso, text)
    text = WORD_DATE.sub(words, text)
    text = DAY_OF_MONTH.sub(day_of_month, text)  # no year: matched by month and day only
    return found, text


def find_numbers(text: str) -> tuple[list[FoundNumber], list[tuple[int, int, int | None]]]:
    """Every number and every date in a text.

    In:  a text, such as the model's explanation.
    Out: (numbers, dates). Ids that mix letters and digits (v0057428), clock times (21:00),
         lengths of time (0:01:34) and ordinals (1st, 2nd) are not numbers. "R$ 1,234.50" gives 1234.50 with 2
         decimals; "13.6 million" gives 13.6 with scale 1,000,000; "42%" is a percent.
    """
    text = DURATION.sub(lambda m: " " * len(m.group(0)), text)  # checked by check_numbers
    dates, text = find_dates(text)
    for pattern in (CLOCK_TIME, ID_LIKE, ORDINAL):
        text = pattern.sub(lambda m: " " * len(m.group(0)), text)
    numbers = []
    for match in NUMBER.finditer(text):
        digits = match.group(1).replace(",", "")
        try:
            value = Decimal(digits)
        except InvalidOperation:
            continue
        decimals = len(digits.split(".")[1]) if "." in digits else 0
        word = (match.group(3) or "").strip().lower()
        numbers.append(
            FoundNumber(
                raw=match.group(0).strip(),
                value=value,
                decimals=decimals,
                scale=SCALES.get(word, 1),
                percent=bool(match.group(2)),
                hedged=bool(HEDGES.search(text[: match.start()])),
            )
        )
    return numbers, dates


@dataclass
class Allowed:
    """What a number or a date in the explanation may be: everything code knows to be true.

    numbers  every number of the table, of the facts, of the question, and the row count
    days     every day of the table, the question and the query's period
    months   every (year, month) of those days
    years    every year of those days
    lengths  every length of time of the table, as written ("0:01:34", "2 days, 0:00:02")
    row_count  how many rows the table has (a sentence that says "no rows" must be wrong
             when it is more than 0)
    fractions  the values of share columns stored as fractions (0 to 1), which may also be
             written as percents
    """

    numbers: list[Decimal] = field(default_factory=list)
    days: set = field(default_factory=set)
    months: set = field(default_factory=set)
    years: set = field(default_factory=set)
    lengths: set = field(default_factory=set)
    row_count: int = 0
    fractions: list[Decimal] = field(default_factory=list)

    def add_day(self, day: date) -> None:
        self.days.add(day)
        self.months.add((day.year, day.month))
        self.years.add(day.year)

    def add_text(self, text: str) -> None:
        """The numbers and dates inside a text (a text cell, the question)."""
        inner, dates = find_numbers(text)
        self.numbers += [n.value * n.scale for n in inner]
        self.years |= {int(n.value) for n in inner if 1900 <= n.value <= 2100}
        for year, month, day in dates:
            if year is None:
                continue  # "September 4" names no year: nothing to add
            if day is None:
                self.months.add((year, month))
                self.years.add(year)
            else:
                self.add_day(date(year, month, day))

    def add_cell(self, value) -> None:
        """One cell of the table: a number, a day, a length of time, a list, or a text."""
        if is_number(value):
            self.numbers.append(to_decimal(value))
        elif as_day(value):
            self.add_day(as_day(value))
        elif isinstance(value, timedelta):
            self.lengths.add(str(value))
        elif isinstance(value, (list, tuple)):  # an array cell, such as five percentiles
            for item in value:
                self.add_cell(item)
        elif isinstance(value, str):  # a number inside a text cell, such as "4-7"
            self.add_text(value)


def fraction_columns(result: SqlResult) -> list[int]:
    """The positions of the share columns whose values are fractions (0.42), not percents.

    A share is a percent when its name says so (pct, percent), when its SQL multiplies by
    100, or when a value is above 1; otherwise it is a fraction."""
    kinds = column_kinds(result)
    expressions = output_expressions(result.sql)
    found = []
    for index, name in enumerate(result.columns):
        if kinds.get(name) != "share":
            continue
        values = [abs(to_decimal(r[index])) for r in result.rows if is_number(r[index])]
        sql = expressions[name.lower()].sql() if name.lower() in expressions else ""
        in_percent = (
            bool(re.search(r"(pct|percent)", name.lower()))
            or bool(re.search(r"\b100(\.0*)?\b", sql))
            or any(v > 1 for v in values)
        )
        if not in_percent:
            found.append(index)
    return found


def allowed_values(
    result: SqlResult, facts: list[Fact], question: str = "", found: Provenance | None = None
) -> Allowed:
    """Collect everything a number in the explanation may match.

    In:  the result (all its rows, not only those the model saw), the facts, the question,
         the provenance. Out: an Allowed.
    """
    allowed = Allowed(numbers=[Decimal(result.row_count)], row_count=result.row_count)
    for row in result.rows:
        for value in row:
            allowed.add_cell(value)
    for index in fraction_columns(result):
        allowed.fractions += [to_decimal(r[index]) for r in result.rows if is_number(r[index])]
    allowed.numbers += [f.value for f in facts]
    allowed.add_text(question)
    if found:
        for day in (found.first, found.end and found.end - timedelta(days=1)):
            if day:
                allowed.add_day(day)
        if found.first and found.end:  # every month of the period ("August 2018")
            month = month_start(found.first)
            while month < found.end:
                allowed.months.add((month.year, month.month))
                allowed.years.add(month.year)
                month = add_months(month, 1)
    return allowed


def trailing_zeros(value: Decimal) -> int:
    """How many zeros end an integer: 41,700 -> 2."""
    digits = str(abs(int(value)))
    return len(digits) - len(digits.rstrip("0")) if digits != "0" else 0


def number_matches(number: FoundNumber, allowed: Allowed) -> bool:
    """True when a number of the text agrees with something code knows.

    It agrees when an allowed value, rounded to the decimals that were written, gives the
    written number: 13,591,643.70 agrees with "13,591,643.70", "13.59 million" and
    "13.6 million", not with "13.7 million". A percent may also match a share written as
    a fraction (0.42 and "42%"). The sign is ignored ("fell by 120" and a change of -120).
    After "about", "around", ... an integer may be rounded to its written digits ("about
    41,700" for 41,746). A year (1900 to 2100) also agrees with a year of the dates.
    """
    written = abs(number.value) * number.scale
    tolerance = Decimal("0.5") * Decimal(10) ** -number.decimals * number.scale
    if number.hedged and number.decimals == 0:
        tolerance = max(tolerance, Decimal("0.5") * Decimal(10) ** trailing_zeros(written))
    tolerance += Decimal("1e-9")  # room for the last digit of a float
    if number.decimals == 0 and number.scale == 1 and int(written) in allowed.years:
        return True
    for value in allowed.numbers:
        if abs(abs(value) - written) <= tolerance:
            return True
    # A share stored as a fraction (0.4231) may be written as a percent (42.3%); any other
    # number may not: 0.6285 that is ALREADY a percent must not pass as "62.85%".
    if number.percent:
        for value in allowed.fractions:
            if abs(abs(value) * 100 - written) <= tolerance:
                return True
    return False


def date_matches(found: tuple[int, int, int | None], allowed: Allowed) -> bool:
    """True when a date of the text is a day (or a month, if no day was written) code knows."""
    year, month, day = found
    if year is None:  # "September 4": any known day with that month and day
        return any((d.month, d.day) == (month, day) for d in allowed.days)
    if day is None:
        return (year, month) in allowed.months
    try:
        return date(year, month, day) in allowed.days
    except ValueError:  # 2018-02-30 is no day at all
        return False


@dataclass
class NumberCheck:
    """What the check of the explanation found.

    text       the explanation with every sentence that had an unknown number removed
    checked    how many numbers and dates were checked
    unknown    the numbers and dates found in nothing code knows, as written
    removed    the sentences removed
    """

    text: str
    checked: int = 0
    unknown: list[str] = field(default_factory=list)
    removed: list[str] = field(default_factory=list)


# A sentence that says the table is empty.
NO_ROWS = re.compile(r"\bno rows\b|\breturned nothing\b|\bis empty\b", re.IGNORECASE)
# A sentence ends with . ! or ? followed by a space (so "13.6" does not end a sentence).
SENTENCE_END = re.compile(r"(?<=[.!?])\s+")


def check_numbers(text: str, allowed: Allowed) -> NumberCheck:
    """Check every number and date of the explanation; remove the sentences that fail.

    In:  the explanation and what is allowed. Out: a NumberCheck.
    A sentence is the unit, because a number cut out of a sentence leaves a sentence that
    says something else ("revenue grew by %"), while a removed sentence says nothing wrong.
    """
    kept, check = [], NumberCheck(text="")
    for sentence in SENTENCE_END.split(text.strip()):
        numbers, dates = find_numbers(sentence)
        lengths = DURATION.findall(sentence)
        bad = [n.raw for n in numbers if not number_matches(n, allowed)]
        bad += [length for length in lengths if length not in allowed.lengths]
        if allowed.row_count and NO_ROWS.search(sentence):
            bad.append("no rows")  # the table has rows: the sentence contradicts it
        bad += ["-".join(str(p) for p in d if p) for d in dates if not date_matches(d, allowed)]
        check.checked += len(numbers) + len(dates) + len(lengths)
        if bad:
            check.unknown += bad
            check.removed.append(sentence)
        else:
            kept.append(sentence)
    check.text = " ".join(kept)
    return check


# ---------------------------------------------------------------------------------------------
# 6. The chart: a specification chosen by code, filled from the table, drawn as text.
# ---------------------------------------------------------------------------------------------


@dataclass
class ChartSpec:
    """A chart with no numbers in it: the numbers come from the table when it is filled.

    type    "line" (a time series), "bar" (categories), "number" (one value), or "table"
            (nothing worth drawing: too many categories, no number, an error)
    x       the column along the axis (the dates or the categories)
    y       the column of the numbers
    series  a second key column, one line or group per value (None for one series)
    title   a short title
    """

    type: Literal["line", "bar", "number", "table"]
    x: str | None = None
    y: str | None = None
    series: str | None = None
    title: str = ""


def chart_spec(result: SqlResult, kinds: dict[str, str], title: str = "") -> ChartSpec:
    """Choose a chart from the column kinds (rules, no model: the choice follows from the
    types of the columns, and code cannot invent a column that does not exist).

    In:  the result, its column kinds, a title. Out: a ChartSpec.
    """
    title = title if len(title) <= 70 else title[:67] + "..."
    if not result.ok or result.row_count == 0:
        return ChartSpec("table", title=title)
    y = main_measure(kinds, title)
    if y is None:
        return ChartSpec("table", title=title)
    if result.row_count == 1:
        return ChartSpec("number", y=y, title=title)
    dates = [c for c in result.columns if kinds[c] == "date"]
    keys = [c for c in result.columns if kinds[c] in ("text", "key")]
    if dates:
        series = keys[0] if keys else None
        if series:
            index = result.columns.index(series)
            if len({row[index] for row in result.rows}) > 6:
                return ChartSpec("table", title=title)  # too many lines to read
        return ChartSpec("line", x=dates[0], y=y, series=series, title=title)
    if keys and result.row_count <= CHART_MAX_BARS and len(keys) <= 2:
        return ChartSpec(
            "bar", x=keys[0], y=y, series=keys[1] if len(keys) > 1 else None, title=title
        )
    return ChartSpec("table", title=title)


def fill_chart(spec: ChartSpec, result: SqlResult) -> list[tuple]:
    """The points of a chart, taken from the table: [(x, series, y), ...].

    A line is sorted by its dates; bars keep the order of the table (the query's ORDER BY).
    Rows with an empty number are left out."""
    if spec.type in ("table",) or spec.y is None:
        return []
    y = result.columns.index(spec.y)
    x = result.columns.index(spec.x) if spec.x else None
    s = result.columns.index(spec.series) if spec.series else None
    points = [
        (row[x] if x is not None else None, row[s] if s is not None else None, row[y])
        for row in result.rows
        if is_number(row[y])
    ]
    if spec.type == "line":
        points.sort(key=lambda p: (str(p[1]), as_day(p[0])))
    return points


def bars(points: list[tuple], width: int = CHART_WIDTH) -> list[str]:
    """Horizontal bars: one line per point, the bar's length proportional to the value."""
    top = max((abs(to_decimal(p[2])) for p in points), default=Decimal(0))
    labels = [fmt(p[0]) + (f" / {fmt(p[1])}" if p[1] is not None else "") for p in points]
    pad = min(max(len(label) for label in labels), 28)
    lines = []
    for label, (_, _, value) in zip(labels, points, strict=True):
        length = 0 if top == 0 else round(abs(to_decimal(value)) / top * width)
        mark = "█" * length if to_decimal(value) >= 0 else "░" * length  # ░: a negative value
        lines.append(f"  {label[:pad]:<{pad}} {mark} {fmt(value)}")
    return lines


def sparkline(values: list[Decimal]) -> str:
    """A whole series in one line of characters of eight heights, ▁ lowest to █ highest.

    A long series is shrunk to SPARK_MAX_POINTS characters, each the average of its slice."""
    if len(values) > SPARK_MAX_POINTS:
        size = len(values) / SPARK_MAX_POINTS
        values = [
            sum(values[int(i * size) : int((i + 1) * size)], Decimal(0))
            / len(values[int(i * size) : int((i + 1) * size)])
            for i in range(SPARK_MAX_POINTS)
        ]
    low, high = min(values), max(values)
    if high == low:
        return SPARKS[3] * len(values)
    return "".join(SPARKS[int((v - low) / (high - low) * (len(SPARKS) - 1))] for v in values)


def render_chart(spec: ChartSpec, points: list[tuple]) -> str:
    """The chart drawn with characters, for a terminal ("" when there is nothing to draw).

    number: the value alone; bar: horizontal bars; line: bars when there are at most
    CHART_MAX_BARS dates, else a sparkline per series with its first and last date and its
    lowest and highest value."""
    if spec.type == "table" or not points:
        return ""
    lines = [spec.title] if spec.title else []
    if spec.type == "number":
        return "\n".join(lines + [f"  {spec.y}: {fmt(points[0][2])}"])
    if spec.type == "bar" or len(points) <= CHART_MAX_BARS:
        return "\n".join(lines + bars(points))
    groups: dict = {}
    for x, series, y in points:
        groups.setdefault(series, []).append((x, to_decimal(y)))
    for series, group in groups.items():
        values = [y for _, y in group]
        name = f"{fmt(series)}: " if series is not None else ""
        lines.append(f"  {name}{fmt(group[0][0])} {sparkline(values)} {fmt(group[-1][0])}")
        lines.append(
            f"    lowest {fmt(min(values))}, highest {fmt(max(values))}, {len(values)} points"
        )
    return "\n".join(lines)


# ---------------------------------------------------------------------------------------------
# 7. The whole answer.
# ---------------------------------------------------------------------------------------------


@dataclass
class TrustedAnswer:
    """Everything the user sees for one question.

    status       "asked back" (a clarifying question, nothing ran), "no answer" (no query
                 ran), "check first" (a stop-level sanity check fired), or "answered"
    clarification  the decision of clarify(), with the readings of relative dates
    generated    the generate.Answer (the SQL, the result, every try); None when asked back
    provenance, facts, checks, chart (spec), chart_text
    explanation  the model's sentences after the number check ("" if none)
    numbers      the NumberCheck of the explanation (None when no explanation was written)
    seconds      the model's seconds per step: clarify, sql, explain
    """

    question: str
    status: str = "answered"
    clarification: Clarification = field(default_factory=Clarification)
    generated: object = None
    provenance: Provenance = field(default_factory=Provenance)
    kinds: dict = field(default_factory=dict)
    facts: list[Fact] = field(default_factory=list)
    checks: list[Check] = field(default_factory=list)
    explanation: str = ""
    numbers: NumberCheck | None = None
    chart: ChartSpec | None = None
    chart_text: str = ""
    seconds: dict = field(default_factory=dict)

    @property
    def result(self) -> SqlResult | None:
        return self.generated.result if self.generated is not None else None

    @property
    def sql(self) -> str:
        return self.generated.sql if self.generated is not None else ""

    def as_text(self, max_rows: int = SHOW_ROWS) -> str:
        """The whole answer as plain text, in the order a person reads it."""
        lines = [f"Question: {self.question}"]
        for reading in self.clarification.assumptions:
            lines.append(f"Read as: {reading}")
        lines.append("")
        if self.status == "asked back":
            c = self.clarification
            lines.append(f"Before I answer ({c.kind}, found by the {c.source}): {c.question}")
            lines += [f"  - {option}" for option in c.options]
            return "\n".join(lines)
        if self.status == "no answer":
            tries = self.generated.attempts if self.generated else []
            lines.append(f"No answer: no query ran after {len(tries)} tries.")
            lines += [f"  try {i}: {a.stopped_by}: {a.error}" for i, a in enumerate(tries, 1)]
            return "\n".join(lines)
        stops = [c for c in self.checks if c.level == "stop"]
        if stops:
            lines.append("CHECK FIRST: do not use these numbers before a person has looked:")
            lines += [f"  - {c.text}" for c in stops]
        elif self.explanation:
            lines.append(f"Answer: {self.explanation}")
        if self.numbers and self.numbers.removed:
            lines.append(
                f"  ({len(self.numbers.removed)} sentence(s) removed: "
                f"{', '.join(self.numbers.unknown)} not in the table or the facts)"
            )
        result = self.result
        lines += ["", "Table:", result_table(result, max_rows)]
        if self.chart_text:
            lines += ["", "Chart " + json.dumps(asdict(self.chart)), self.chart_text]
        if self.facts:
            lines += ["", "Computed by code:"]
            for fact in self.facts:
                how = f"   ({fact.how})" if fact.how else ""
                lines.append(f"  {fact.label}: {fact.text}{how}")
        warns = [c for c in self.checks if c.level == "warn"]
        if warns:
            lines += ["", "Read with care:"] + [f"  - {c.text}" for c in warns]
        lines += [
            "",
            "Where the numbers come from:",
            "  SQL: " + self.sql.replace("\n", "\n       "),
        ]
        p = self.provenance
        lines.append(f"  tables: {', '.join(p.tables) or '-'}")
        if p.first or p.end:
            start = p.first.isoformat() if p.first else "the start of the data"
            stop = (p.end - timedelta(days=1)).isoformat() if p.end else "the end of the data"
            lines.append(f"  period: {start} to {stop}  ({'; '.join(p.period)})")
        else:
            lines.append(
                f"  period: no date filter, all the data ({DATA_FIRST_DAY} to {DATA_LAST_DAY})"
            )
        lines.append(f"  filters: {'; '.join(p.filters) or 'none'}")
        if p.grouping:
            lines.append(f"  {'; '.join(p.grouping)}")
        cut = f", cut at {result.row_count:,} rows" if result.truncated else ""
        lines.append(f"  rows: {result.row_count:,}{cut}, {result.seconds:.3f} s in the database")
        for definition in p.definitions:
            lines.append(f"  definition used: {definition}")
        tries = len(self.generated.attempts)
        lines.append(
            f"  the shop's today: {SHOP_TODAY}; data from {DATA_FIRST_DAY} to {DATA_LAST_DAY}"
        )
        model = ", ".join(f"{step} {seconds:.1f} s" for step, seconds in self.seconds.items())
        lines.append(
            f"  query written in {tries} {'try' if tries == 1 else 'tries'}; model: {model}"
        )
        return "\n".join(lines)

    def as_dict(self) -> dict:
        """The answer as plain data (for --json, a log or a user interface)."""
        result = self.result
        return {
            "question": self.question,
            "status": self.status,
            "clarification": asdict(self.clarification),
            "sql": self.sql,
            "columns": result.columns if result else [],
            "rows": [[fmt(v) for v in row] for row in result.rows] if result else [],
            "row_count": result.row_count if result else 0,
            "truncated": result.truncated if result else False,
            "provenance": json.loads(json.dumps(asdict(self.provenance), default=str)),
            "facts": [{**asdict(f), "value": str(f.value)} for f in self.facts],
            "checks": [asdict(c) for c in self.checks],
            "explanation": self.explanation,
            "removed": self.numbers.removed if self.numbers else [],
            "chart": asdict(self.chart) if self.chart else None,
            "seconds": self.seconds,
        }


def result_table(result: SqlResult, max_rows: int) -> str:
    """The table for the user, with the row count and "cut at N rows" when it was cut."""
    lines = [table_text(result, max_rows)]
    more = result.row_count - min(result.row_count, max_rows)
    if more:
        lines.append(f"... {more:,} more rows not shown")
    cut = f", cut at {result.row_count:,} rows (there are more)" if result.truncated else ""
    lines.append(f"({result.row_count:,} {'row' if result.row_count == 1 else 'rows'}{cut})")
    return "\n".join(lines)


def product_context(schema) -> str:
    """The product's schema context of 'The schema as context': every layer but the sample
    rows (DEFAULT_LAYERS), the setting the exam calls 'ctx-no-samples'. Since 'Define a
    number once: the semantic layer', the definitions of the key numbers come from the
    semantic layer (PRODUCT_NUMBERS)."""
    from orbit.text_to_sql import schema_context as sc

    dictionary = sc.load_dictionary(numbers=sc.PRODUCT_NUMBERS)
    return sc.build_context(schema, dictionary, sc.DEFAULT_LAYERS)


def answer(
    question: str,
    client=None,
    *,
    conn=None,
    schema=None,
    context: str | None = None,
    dictionary=None,
    clarify_mode: ClarifyMode = "both",
    explain_result: bool = True,
    today: date = SHOP_TODAY,
    limit: int = DEFAULT_ROW_LIMIT,
    timeout_s: float = DEFAULT_TIMEOUT_S,
    runner=None,
    examples=None,
    repair_hints=None,
) -> TrustedAnswer:
    """Answer one question with everything the user needs to trust (or distrust) it.

    In:  question: the question in plain English;
         client: the model client (None: generate.make_client());
         conn: an open orbit_reader connection to reuse (None: one per query);
         schema, context: the tables and the schema text for the prompt (None: read the
                 schema and build the product's context, all layers but the samples);
         dictionary: the data dictionary (None: load it), for the definitions;
         clarify_mode: "both", "rules", "model" or "off" (see clarify());
         explain_result: False writes no explanation (no model call for it);
         today, limit, timeout_s, runner: passed to generate.ask();
         examples: solved examples for the prompt, passed to generate.ask() only if it
                 accepts them ('Examples that fit the question');
         repair_hints: a function (sql, error) -> hint for the repair messages, such as
                 repair.hinter(schema) ('Where the SQL goes wrong'); None: no hints. Added
                 by 'The Orbit console', which answers with the whole product.
    Out: a TrustedAnswer. Nothing is raised for a bad query or an unclear question.
    """
    from orbit.text_to_sql import schema_context as sc

    client = client or generate.make_client()
    dictionary = dictionary or sc.load_dictionary(numbers=sc.PRODUCT_NUMBERS)
    if context is None:
        schema = schema if schema is not None else generate.read_schema(conn)
        context = sc.build_context(schema, dictionary, sc.DEFAULT_LAYERS)
    done = TrustedAnswer(question=question)

    # Step 1: ask back if the question is unclear; then nothing runs at all.
    done.clarification = clarify(question, client, context, clarify_mode, today)
    done.seconds["clarify"] = round(done.clarification.model_seconds, 2)
    if done.clarification.ask:
        done.status = "asked back"
        return done

    # Step 2: the query, written by the model, run by the safe tool, repaired on errors.
    settings = {"context": context, "today": today, "limit": limit, "timeout_s": timeout_s}
    settings["conn"] = conn
    if runner is not None:
        settings["runner"] = runner
    if examples is not None and "examples" in inspect.signature(generate.ask).parameters:
        settings["examples"] = examples
    if repair_hints is not None:
        settings["repair_hints"] = repair_hints
    done.generated = generate.ask(question, client, **settings)
    done.seconds["sql"] = round(done.generated.model_seconds, 2)
    if not done.generated.ok:
        done.status = "no answer"
        return done
    result = done.generated.result

    # Steps 3 to 5: provenance, the facts, the sanity checks: code only.
    done.provenance = provenance(result.sql, question, dictionary)
    done.kinds = column_kinds(result)
    done.facts = compute_facts(result, done.kinds, question)
    done.checks = sanity_checks(
        result, done.kinds, done.provenance, question, done.clarification.periods
    )
    done.chart = chart_spec(result, done.kinds, question)
    done.chart_text = render_chart(done.chart, fill_chart(done.chart, result))
    if any(c.level == "stop" for c in done.checks):
        done.status = "check first"
        return done  # no explanation: a wrong number explained well is still wrong

    # Step 6: the explanation from the result only, and the check of its numbers.
    if explain_result:
        if result.row_count == 0:
            text, seconds = "The query returned no rows.", 0.0  # no model needed
        else:
            text, seconds = explain(question, result, done.facts, client, done.provenance)
        done.seconds["explain"] = round(seconds, 2)
        allowed = allowed_values(result, done.facts, question, done.provenance)
        done.numbers = check_numbers(text, allowed)
        done.explanation = done.numbers.text
        kept_numbers = find_numbers(done.explanation)
        if done.numbers.removed and not (kept_numbers[0] or kept_numbers[1]):
            # What is left has no number at all ("This is the highest share recorded."): it
            # was a comment on the removed answer, and alone it says nothing true.
            done.explanation = "(No explanation: its numbers did not match the table.)"
        elif not done.explanation:
            done.explanation = "(No explanation: the model's text was cut off.)"
    return done


# ---------------------------------------------------------------------------------------------
# The command line.
# ---------------------------------------------------------------------------------------------


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("question", help="the question, in quotes")
    parser.add_argument("--server", default=DEFAULT_SERVER, help="the model server")
    parser.add_argument(
        "--clarify",
        choices=["both", "rules", "model", "off"],
        default="both",
        help="who may ask back",
    )
    parser.add_argument("--no-explain", action="store_true", help="no explanation")
    parser.add_argument("--rows", type=int, default=SHOW_ROWS, help="rows to print")
    parser.add_argument("--limit", type=int, default=DEFAULT_ROW_LIMIT, help="most rows")
    parser.add_argument("--fresh", action="store_true", help="ask the model again")
    parser.add_argument("--json", action="store_true", help="print the answer as JSON")
    args = parser.parse_args()

    client = generate.make_client(args.server, args.fresh)
    with reader_connect(connect_timeout=5) as conn:  # one login for the whole answer
        schema = generate.read_schema(conn)
        done = answer(
            args.question,
            client,
            conn=conn,
            schema=schema,
            context=product_context(schema),
            clarify_mode=args.clarify,
            explain_result=not args.no_explain,
            limit=args.limit,
        )
    if args.json:
        print(json.dumps(done.as_dict(), indent=2, ensure_ascii=False))
    else:
        print(done.as_text(args.rows))
    sys.exit(0 if done.status in ("answered", "asked back") else 1)


if __name__ == "__main__":
    main()
