"""The SQL exam: the question library becomes an exam, and a generated query passes when its
RESULT is the same as the result of the verified query.

How to run it, from the project folder (~/orbit). `run` needs the model server ('Serve the
model as an API'), the database and the reader account of 'A safe SQL tool'; the other
commands only read files (show and run also use the database when a result is not cached).

    # once, ever: split the 87 library entries into an exam half and an examples half
    # (the file evals/sql_split.json is already made; the command refuses to make it again)
    uv run python -m orbit.evals.sql_exam split

    # the two halves, and the variants of the prompt the exam knows
    uv run python -m orbit.evals.sql_exam list
    uv run python -m orbit.evals.sql_exam variants

    # take the exam with version one; writes evals/reports/sql-exam-v1.json and .md
    uv run python -m orbit.evals.sql_exam run --name v1 --variant v1

    # one question: the verified query, the generated query, the verdict, both tables
    uv run python -m orbit.evals.sql_exam show top3_sellers_by_orders_per_city --report v1

    # judge a query of your own against an exam question, by the same rules
    uv run python -m orbit.evals.sql_exam try states_with_fewest_sellers "SELECT ..."

    # two reports side by side: what changed, every score, the questions that flipped
    uv run python -m orbit.evals.sql_exam compare v1 v1-json

Add --server http://127.0.0.1:8103 (before the command name) for a model server at another
port, and POSTGRES_DB=orbit_p10 in front for another database.

What this file does:
    1. THE SPLIT. It shuffles the library's entries with a fixed seed, folder by folder (a
       folder is one page of 'Questions in SQL', one pattern: ranking, running totals, ...),
       and puts half of each folder into the exam and half into the examples. It saves the
       split once in evals/sql_split.json with a hash of every entry's question and SQL.
       Every later run checks those hashes: if somebody edits the library, the exam refuses
       to run instead of quietly becoming another exam.
    2. THE RUNS. Every query, the verified ones and the generated ones, goes through the safe
       tool (row limit 20,000, time limit 30 s: the longest right answer has 10,063 rows and
       the slowest takes about 10 s). Every result is kept in a cache file, so a second run
       does not run the same SQL again; every model reply is kept in the reply cache of
       'Text-to-SQL, version one'. A repeated exam costs seconds.
    3. THE COMPARISON. It compares the generated result with the verified result by the
       rules in compare_results(): rows in any order (unless the question asks for an
       order), column names ignored, columns in any order, numbers rounded to the decimals
       both answers show (at most 4), NULL equal to NULL, a share as a fraction or a percent.
       A result with extra columns passes the LENIENT score and fails the STRICT one. The
       notes (evals/sql_exam_notes.json) say, for some questions, which verified columns the
       question really asks for, and hold accepted queries for questions with two readings.
    4. EXACT MATCH. It also compares the text of the two queries, after sqlglot has written
       both in one standard form: the old measure, reported to show why it is the wrong one.
    5. THE REPORT. One row per question, the scores per folder and in all (with a 95% range),
       the tries and repairs, the times, and a version block (code, variant, prompt hash,
       model, split hash, notes hash), in evals/reports/sql-exam-<name>.json and .md.
    6. COMPARE. Two reports on the same exam: the version changes, the scores, the
       questions that flipped, and a sign test (is the difference more than luck?).

How a later page adds a variant (a new prompt to try): one small function, registered with a
name, that answers one question and returns generate.Answer. For example:

    @variant("v1-no-today", "version one without the shop's today in the prompt")
    def _no_today(ctx: Context, question: str) -> Answer:
        return ask(question, ctx.client, today=None, **ctx.ask_settings())

Then `run --name no-today --variant v1-no-today`, and `compare v1 no-today`. A variant may use
the solved examples of the examples half (ctx.examples), never the exam's queries.

Words used below:
    library         the 87 questions about the shop with verified SQL, saved by the pages of
                    'Questions in SQL' in sql/*/library.sql (orbit.data.question_library)
    entry           one question of the library with its name, its SQL and its folder
    exam half       the entries the system is measured on; their SQL never goes into a prompt
    examples half   the entries kept as solved examples for 'Examples that fit the question'
    seed            the number that starts a random generator: the same seed gives the same
                    shuffle every time, so the split can be made again and checked
    hash            a short fingerprint of a text (SHA-256, first 12 or 16 hex digits): the same
                    text always gives the same hash, one changed letter gives another
    execution accuracy  the share of questions whose generated query returns the same result
                    as the verified query
    exact match     the share whose generated query is written the same as the verified one
    result set      the table a query returns: its columns and its rows
    bag             a collection in which order does not count but repeats do: {a, a, b}
    strict, lenient two scores: strict wants the same columns, lenient forgives extra ones
    variant         one way of asking the model (a prompt, a schema, examples), with a name
    accepted query  a second verified query for a question that can honestly be read two ways
                    (written in evals/sql_exam_notes.json)
    sign test       counts the questions that got better and worse, and asks how likely such
                    a split would be if the two versions were equally good
"""

import argparse
import hashlib
import json
import math
import random
import re
import statistics
import sys
import time
from collections import Counter
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import UTC, date, datetime, timedelta
from datetime import time as clock_time
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation
from itertools import combinations
from pathlib import Path

from orbit.data.question_library import LibraryQuery, load_library
from orbit.evals.golden import ROOT

# ---------------------------------------------------------------------------------------------
# The settings of the exam. Every later page keeps them, so that scores stay comparable.
# ---------------------------------------------------------------------------------------------

SPLIT_FILE = ROOT / "evals" / "sql_split.json"  # the split, made once (kept in git)
NOTES_FILE = ROOT / "evals" / "sql_exam_notes.json"  # accepted queries and ordered questions
REPORTS = ROOT / "evals" / "reports"  # the reports, kept in git and compared
WORK = ROOT / "data" / "text_to_sql"  # the caches (git does not keep data/)
RESULT_CACHE_FILE = WORK / "exam-results.jsonl"  # results of queries already run

SEED = 109  # the seed of the split: the number of the iteration that made it
EXAM_LIMIT = 20_000  # rows: the longest verified answer has 10,063
EXAM_TIMEOUT_S = 30.0  # seconds: the slowest verified query takes about 10 s
MAX_DECIMALS = 4  # numbers are never compared more finely than 4 decimals
MAX_ASSIGNMENTS = 5_000  # how many ways of pairing columns compare_results tries at most
SAMPLE_ROWS = 3  # rows of each table written into the report, to read without re-running
DEFAULT_SERVER = "http://127.0.0.1:8000"


def short_hash(text: str, n: int = 12) -> str:
    """The first n hex digits of the SHA-256 hash of a text (the harness's fingerprint)."""
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:n]


def folder_of(entry: LibraryQuery) -> str:
    """The folder an entry comes from, such as 038-window-functions-ranking: its pattern."""
    return Path(entry.source).parent.name


# ---------------------------------------------------------------------------------------------
# 1. The split: made once, checked at every run.
# ---------------------------------------------------------------------------------------------


def make_split(entries: list[LibraryQuery], seed: int = SEED) -> dict:
    """Split the library into an exam half and an examples half, folder by folder.

    In:  the library's entries and the seed.
    Out: the content of the split file (a dict ready for JSON).
    The rule: for each folder, in the order of the folder names, shuffle its entries with one
    random generator started from the seed, and give the first half to the exam. A folder
    with an odd number of entries has one entry left over; the left-overs go to the exam and
    the examples in turn (the first to the exam), so the two halves differ by at most one.
    Balancing by folder means that every pattern is in the exam and among the examples: a
    random draw over all 87 could put all three entries of one folder into one half.
    """
    rng = random.Random(seed)  # its own generator: nothing else in the program moves it
    folders: dict[str, list[LibraryQuery]] = {}
    for entry in entries:
        folders.setdefault(folder_of(entry), []).append(entry)
    rows, extra_to_exam = [], True
    for folder in sorted(folders):
        group = list(folders[folder])
        rng.shuffle(group)  # the order of the library inside the folder, shuffled
        n_exam = len(group) // 2
        if len(group) % 2:  # an odd folder: the extra entry goes to exam, examples, exam...
            n_exam += extra_to_exam
            extra_to_exam = not extra_to_exam
        for i, entry in enumerate(group):
            rows.append(
                {
                    "name": entry.name,
                    "folder": folder,
                    "half": "exam" if i < n_exam else "examples",
                    "rows": entry.rows,
                    "question_hash": short_hash(entry.question, 16),
                    "sql_hash": short_hash(entry.sql, 16),
                }
            )
    rows.sort(key=lambda r: (r["folder"], r["half"], r["name"]))
    halves = Counter(r["half"] for r in rows)
    return {
        "about": (
            "The question library split once into an exam half and an examples half "
            "('An exam made of your own queries'). Never edit this file: a new split is a "
            "new exam, and no earlier score could be compared with the next one."
        ),
        "made": date.today().isoformat(),
        "seed": seed,
        "method": (
            "per folder (sorted), shuffle with random.Random(seed); the first half goes to the "
            "exam; left-over entries of odd folders go to exam and examples in turn"
        ),
        "library_entries": len(entries),
        "halves": {"exam": halves["exam"], "examples": halves["examples"]},
        "entries": rows,
    }


@dataclass
class Split:
    """The split as read from its file.

    data       everything in the file
    hash       the fingerprint of its entries (names, halves, hashes): the exam's version
    """

    data: dict
    hash: str

    def names(self, half: str) -> list[str]:
        """The names of the entries in one half ("exam" or "examples")."""
        return [r["name"] for r in self.data["entries"] if r["half"] == half]


def load_split(path: Path = SPLIT_FILE) -> Split:
    """Read the split file. Raises FileNotFoundError when it is not made yet."""
    data = json.loads(path.read_text(encoding="utf-8"))
    return Split(data, short_hash(json.dumps(data["entries"], sort_keys=True)))


def check_split(split: Split, entries: list[LibraryQuery]) -> list[str]:
    """Compare the split with the library as it is now.

    In:  the split and the library's entries.
    Out: a list of problems, empty when every entry of the split is in the library with the
         same question and the same SQL. A new library entry that is in neither half is a
         problem too: it must not slip into the exam or the examples by accident.
    """
    now = {e.name: e for e in entries}
    problems = []
    for row in split.data["entries"]:
        entry = now.get(row["name"])
        if entry is None:
            problems.append(f"{row['name']}: in the split, but no longer in the library")
            continue
        if short_hash(entry.question, 16) != row["question_hash"]:
            problems.append(f"{row['name']}: its question changed since the split was made")
        if short_hash(entry.sql, 16) != row["sql_hash"]:
            problems.append(f"{row['name']}: its SQL changed since the split was made")
    known = {r["name"] for r in split.data["entries"]}
    problems += [f"{n}: in the library, but in neither half" for n in now if n not in known]
    return problems


def halves(path: Path = SPLIT_FILE) -> tuple[list[LibraryQuery], list[LibraryQuery], Split]:
    """The exam entries and the example entries, after checking the split against the library.

    Out: (exam entries, example entries, the split). Raises SystemExit with the problems when
         the library changed: the exam is then not the same exam any more.
    Later pages read the solved examples with `_, examples, _ = halves()`.
    """
    split = load_split(path)
    entries = load_library()
    problems = check_split(split, entries)
    if problems:
        raise SystemExit(
            "The question library no longer matches the exam's split:\n  "
            + "\n  ".join(problems)
            + "\nUndo the change in sql/*/library.sql, or knowingly make a new exam."
        )
    by_name = {e.name: e for e in entries}
    return (
        [by_name[n] for n in split.names("exam")],
        [by_name[n] for n in split.names("examples")],
        split,
    )


def load_notes(path: Path = NOTES_FILE) -> tuple[dict, str]:
    """The notes of the exam: per question, whether its rows must be in order, and the other
    queries accepted for a question that can honestly be read two ways.

    Out: (the notes per name, the hash of the file's entries). No file: ({}, "none").
    """
    if not path.exists():
        return {}, "none"
    data = json.loads(path.read_text(encoding="utf-8"))
    return data["entries"], short_hash(json.dumps(data["entries"], sort_keys=True))


# ---------------------------------------------------------------------------------------------
# 2. Running queries, with a cache of results.
# ---------------------------------------------------------------------------------------------


def encode_value(value):
    """One value of a result, written so that JSON can keep it and decode_value can bring it
    back with its type: a Decimal stays a Decimal (12.50 keeps its two decimals), a date stays
    a date. Lists (PostgreSQL arrays) and dicts (jsonb) are encoded inside."""
    if value is None or isinstance(value, bool | int | str):
        return value
    if isinstance(value, float):
        return value if math.isfinite(value) else {"$float": repr(value)}
    if isinstance(value, Decimal):
        return {"$dec": str(value)}
    if isinstance(value, datetime):  # before date: a datetime is also a date in Python
        return {"$ts": value.isoformat()}
    if isinstance(value, date):
        return {"$date": value.isoformat()}
    if isinstance(value, clock_time):
        return {"$time": value.isoformat()}
    if isinstance(value, timedelta):  # a PostgreSQL interval
        return {"$interval": value.total_seconds()}
    if isinstance(value, list | tuple):
        return {"$list": [encode_value(v) for v in value]}
    if isinstance(value, dict):
        return {"$json": json.dumps(value, sort_keys=True, default=str)}
    return {"$text": str(value)}  # anything else (an IP address, bytes ...): as text


def decode_value(value):
    """The opposite of encode_value."""
    if not isinstance(value, dict):
        return value
    ((kind, inner),) = value.items()  # exactly one key, such as "$dec"
    return {
        "$float": lambda v: float(v),
        "$dec": Decimal,
        "$ts": datetime.fromisoformat,
        "$date": date.fromisoformat,
        "$time": clock_time.fromisoformat,
        "$interval": lambda v: timedelta(seconds=v),
        "$list": lambda v: [decode_value(x) for x in v],
        "$json": json.loads,
        "$text": str,
    }[kind](inner)


def result_key(database: str, sql: str, timeout_s: float, limit: int) -> str:
    """The cache key of one run of one query: the database's name, the SQL exactly as given,
    the time limit and the row limit. Another database or other limits run again."""
    sent = json.dumps([database, sql, timeout_s, limit])
    return hashlib.sha256(sent.encode("utf-8")).hexdigest()


class ResultCache:
    """Results of queries already run through the safe tool, kept in a file of JSON lines
    ({"key", "result"}), like the reply cache: a new line at the end, the last line wins.
    It lives in data/text_to_sql/; deleting it only costs time."""

    def __init__(self, path: Path | None = RESULT_CACHE_FILE):
        """In: the file (None: in memory only, for the tests). Reads what is there."""
        self.path = path
        self.results: dict[str, dict] = {}
        if path is not None and path.exists():
            for line in path.read_text(encoding="utf-8").splitlines():
                if line.strip():
                    row = json.loads(line)
                    self.results[row["key"]] = row["result"]

    def get(self, key: str):
        """The saved SqlResult of a key, or None."""
        from orbit.text_to_sql.safe_sql import SqlResult

        saved = self.results.get(key)
        if saved is None:
            return None
        rows = [tuple(decode_value(v) for v in row) for row in saved["rows"]]
        return SqlResult(**{**saved, "rows": rows})

    def put(self, key: str, result) -> None:
        """Keep a new SqlResult, in memory and at the end of the file."""
        saved = {
            "ok": result.ok,
            "sql": result.sql,
            "columns": list(result.columns),
            "rows": [[encode_value(v) for v in row] for row in result.rows],
            "row_count": result.row_count,
            "truncated": result.truncated,
            "seconds": round(result.seconds, 4),
            "error": result.error,
            "stopped_by": result.stopped_by,
        }
        self.results[key] = saved
        if self.path is not None:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            with open(self.path, "a", encoding="utf-8") as f:  # "a": add at the end
                f.write(json.dumps({"key": key, "result": saved}, ensure_ascii=False) + "\n")


def cached_runner(cache: ResultCache, database: str, rerun: bool = False, run=None):
    """A function with the arguments of the safe tool's run_sql that looks in the cache first.

    In:  the cache; the database's name (part of every key); rerun=True runs every query
         again (and keeps the new result); run: the real tool (None: safe_sql.run_sql, or a
         fake in the tests).
    Out: run(sql, timeout_s, limit, conn) -> SqlResult. generate.ask() takes it as `runner`.
    A result stopped by the connection (the database is down) is never kept: it says nothing
    about the query. A timeout is kept: on a busy server a query near the limit may pass
    another time, and --rerun-sql asks again.
    """
    from orbit.text_to_sql.safe_sql import LAYER_CONNECTION, run_sql

    real = run or run_sql

    def runner(sql: str, timeout_s: float = EXAM_TIMEOUT_S, limit: int = EXAM_LIMIT, conn=None):
        key = result_key(database, sql, timeout_s, limit)
        saved = None if rerun else cache.get(key)
        if saved is not None:
            return saved
        result = real(sql, timeout_s=timeout_s, limit=limit, conn=conn)
        if result.stopped_by != LAYER_CONNECTION:
            cache.put(key, result)
        return result

    return runner


# ---------------------------------------------------------------------------------------------
# 3. Comparing two results: the rules of the exam.
# ---------------------------------------------------------------------------------------------
#
# The rules, decided once ('An exam made of your own queries', theory part 4):
#   1. Rows are a bag: order does not count, repeats do. Only a question marked "ordered" in
#      the notes needs the same order (none of the exam's questions is, see the page).
#   2. Column names do not count: "revenue" and "sum" are the same column if the values are.
#   3. Column order does not count: the columns are paired by their values.
#   4. Numbers are rounded before they are compared, to the decimals that BOTH columns show
#      (the largest number of decimals among a column's values), never finer than 4. The
#      verified 48.3 (rounded to one decimal) equals a generated 48.27; 0.0512 does not equal
#      0.0480. An integer, a Decimal and a float with the same value are equal.
#   5. NULL equals NULL.
#   6. A share may be a fraction or a percent: a whole column may be 100 times the verified
#      column, or a hundredth of it (0.483 and 48.3).
#   7. Dates: a timestamp at midnight equals its date, and a text '2017-11' (a month) equals
#      the date 2017-11-01; a text '2017-11-05' equals the date. Words: 'yes'/'no' and
#      'true'/'false' (any case) equal true and false; a weekday's name, long or short, in any
#      case and with spaces around it, is one weekday ('Mon' = 'monday   ').
#   8. Extra columns: the LENIENT score forgives columns the verified answer does not have
#      (as long as every verified column is found); the STRICT score does not.
#   9. A result cut at the row limit, or no result at all, fails.
#  10. A verified answer of ONE row with several numbers may come as one column of rows, with
#      a column of labels beside it: (672287, 606021, 599952) = three rows "10 min | 672287"...
#  The notes (evals/sql_exam_notes.json) add, per question: the columns the question really
#  asks for (a verified query may show more, to help a person check it), and other accepted
#  queries for a question that can honestly be read two ways.

MONTH_TEXT = re.compile(r"^\d{4}-\d{2}$")
DAY_TEXT = re.compile(r"^\d{4}-\d{2}-\d{2}$")
YES_NO = {"yes": True, "true": True, "no": False, "false": False}
# Weekday names, long and short; to_char(day, 'Day') pads them with spaces, strip() removes them.
WEEKDAYS = {
    name: number
    for number, day in enumerate(
        ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"], start=1
    )
    for name in (day, day[:3])
}
SCALES = (Decimal(1), Decimal(100), Decimal("0.01"))  # rule 6: as it is, a percent, a fraction


def is_number(value) -> bool:
    """True for an int, a float or a Decimal (and False for True/False, which Python also
    counts as numbers)."""
    return isinstance(value, int | float | Decimal) and not isinstance(value, bool)


def shown_decimals(value) -> int:
    """How many decimals a number shows: 0 for 13, 1 for Decimal('48.3'), 2 for
    Decimal('12.50') (PostgreSQL's numeric keeps the decimals its rounding gave). A float
    such as 12.558234 shows all its digits, which is more than MAX_DECIMALS anyway."""
    if isinstance(value, int):
        return 0
    if isinstance(value, Decimal):
        exponent = value.as_tuple().exponent
        return max(0, -exponent) if isinstance(exponent, int) else 0  # NaN has no exponent
    if not math.isfinite(value) or value.is_integer():
        return 0
    text = repr(value)
    return MAX_DECIMALS if "e" in text else len(text.split(".")[1])


def column_decimals(values: list) -> int:
    """Rule 4: the decimals a column shows: the most any of its numbers shows, at most 4."""
    shown = [shown_decimals(v) for v in values if is_number(v)]
    return min(MAX_DECIMALS, max(shown, default=0))


def normalize(value, decimals: int, scale: Decimal = SCALES[0]):
    """One value turned into a key that equal answers share (rules 4 to 7).

    In:  the value, the decimals to round numbers to, and the scale (1, 100 or 0.01) by which
         a number is multiplied first.
    Out: a small tuple such as ("n", Decimal("48.3")), ("d", "2017-11-01"), ("null",).
    Rounding is ROUND_HALF_UP (12.25 -> 12.3), the school way, on exact Decimals: a float is
    first written as its shortest text (repr), so 0.1 stays 0.1.
    """
    if value is None:
        return ("null",)
    if isinstance(value, bool):
        return ("b", value)
    if is_number(value):
        try:
            number = Decimal(repr(value)) if isinstance(value, float) else Decimal(value)
            number = (number * scale).quantize(Decimal(1).scaleb(-decimals), ROUND_HALF_UP)
        except InvalidOperation:  # NaN or infinity: keep it as text
            return ("s", str(value))
        return ("n", number)
    if isinstance(value, datetime):
        wall = value.replace(tzinfo=None)  # the clock time the database showed us
        if wall.time() == clock_time(0):
            return ("d", wall.date().isoformat())  # rule 7: midnight is the day itself
        return ("t", wall.isoformat())
    if isinstance(value, date):
        return ("d", value.isoformat())
    if isinstance(value, str):
        word = value.strip().lower()
        if word in YES_NO:
            return ("b", YES_NO[word])  # rule 7: 'Yes' is true, 'no' is false
        if word in WEEKDAYS:
            return ("w", WEEKDAYS[word])  # rule 7: 'Mon', 'monday   ' are one weekday
        if MONTH_TEXT.match(value):
            return ("d", value + "-01")  # rule 7: the month '2017-11' is 2017-11-01
        if DAY_TEXT.match(value):
            return ("d", value)
        return ("s", value)
    if isinstance(value, timedelta):
        return ("i", round(value.total_seconds(), 3))
    if isinstance(value, list | tuple):
        return ("l", tuple(normalize(v, decimals) for v in value))
    if isinstance(value, dict):
        return ("j", json.dumps(value, sort_keys=True, default=str))
    return ("s", str(value))


@dataclass
class Verdict:
    """The comparison of a generated result with a verified one.

    strict     True when the results are equal by the rules, with no extra column
    lenient    True when every verified column is found, extra columns forgiven
    reason     why, in a few words: "right", "right, with 1 extra column",
               "12 rows, the verified answer has 27", ...
    extra      how many columns the generated result has beyond the verified ones
    pairs      which generated column stands for which verified column, and its scale
    """

    strict: bool
    lenient: bool
    reason: str
    extra: int = 0
    pairs: list = field(default_factory=list)


def compare_results(ref_columns, ref_rows, gen_columns, gen_rows, ordered=False) -> Verdict:
    """Compare a generated result with the verified result, by the rules of the exam.

    In:  the verified result's column names and rows, the generated result's column names
         and rows (lists of tuples), and whether the order of rows counts (rule 1).
    Out: a Verdict.
    How: first the cheap checks (number of rows, number of columns). Then, for every verified
    column, the generated columns that could be it: the same values, as a bag, after rounding
    and maybe scaling (rules 2 to 7). Then the pairings are tried one by one: a pairing passes
    when the generated rows, cut down to the paired columns, are the same bag of rows as the
    verified rows (or the same list, when ordered). Pairing column by column first, and rows
    second, matters: two columns can each hold the right values and still be wrong together,
    such as the right states next to the wrong totals.
    """
    n_ref, n_gen = len(ref_columns), len(gen_columns)
    if len(gen_rows) != len(ref_rows):
        return Verdict(
            False, False, f"{len(gen_rows)} rows, the verified answer has {len(ref_rows)}"
        )
    if n_gen < n_ref:
        return Verdict(False, False, f"{n_gen} columns, the verified answer has {n_ref}")
    ref_cols = [[row[j] for row in ref_rows] for j in range(n_ref)]
    gen_cols = [[row[k] for row in gen_rows] for k in range(n_gen)]
    ref_dec = [column_decimals(c) for c in ref_cols]
    gen_dec = [column_decimals(c) for c in gen_cols]

    # The candidates of each verified column j: (generated column k, scale, decimals).
    candidates: list[list[tuple[int, Decimal, int]]] = []
    for j in range(n_ref):
        found = []
        for k in range(n_gen):
            for scale in SCALES:
                if scale != 1 and not any(is_number(v) for v in gen_cols[k]):
                    continue  # scaling only means something for numbers
                # The decimals the generated column shows after scaling: x100 moves the
                # point two places right (0.4830 shows 4, 48.30 shows 2), x0.01 two left.
                shift = {Decimal(1): 0, Decimal(100): -2, Decimal("0.01"): 2}[scale]
                decimals = min(ref_dec[j], max(0, gen_dec[k] + shift), MAX_DECIMALS)
                want = Counter(normalize(v, decimals) for v in ref_cols[j])
                have = Counter(normalize(v, decimals, scale) for v in gen_cols[k])
                if want == have:
                    found.append((k, scale, decimals))
                    break  # the first scale that fits is enough for this column
        if not found:
            name = ref_columns[j]
            return Verdict(False, False, f"no generated column has the values of '{name}'")
        candidates.append(found)

    # Try the pairings, the verified column with the fewest candidates first (fewer tries).
    order = sorted(range(n_ref), key=lambda j: len(candidates[j]))
    tries, chosen, row_mismatch, order_mismatch = 0, {}, False, False

    def rows_match() -> str:
        """ "ok", "rows" (the paired columns disagree row by row) or "order"."""
        want = [tuple(normalize(row[j], chosen[j][2]) for j in range(n_ref)) for row in ref_rows]
        have = [
            tuple(normalize(row[chosen[j][0]], chosen[j][2], chosen[j][1]) for j in range(n_ref))
            for row in gen_rows
        ]
        if Counter(want) != Counter(have):
            return "rows"
        if ordered and want != have:
            return "order"
        return "ok"

    def search(depth: int) -> bool:
        """Pair the verified column order[depth] with each free candidate, and go deeper."""
        nonlocal tries, row_mismatch, order_mismatch
        if depth == n_ref:
            tries += 1
            outcome = rows_match()
            row_mismatch |= outcome == "rows"
            order_mismatch |= outcome == "order"
            return outcome == "ok"
        j = order[depth]
        used = {chosen[i][0] for i in chosen}
        for candidate in candidates[j]:
            if candidate[0] in used or tries >= MAX_ASSIGNMENTS:
                continue
            chosen[j] = candidate
            if search(depth + 1):
                return True
            del chosen[j]
        return False

    if not search(0):
        if order_mismatch:
            return Verdict(
                False, False, "the same rows, in another order (the question asks for one)"
            )
        return Verdict(False, False, "every column has the right values, but not together in rows")
    extra = n_gen - n_ref
    pairs = [(ref_columns[j], gen_columns[chosen[j][0]], str(chosen[j][1])) for j in range(n_ref)]
    if extra:
        plural = "s" if extra > 1 else ""
        return Verdict(False, True, f"right, with {extra} extra column{plural}", extra, pairs)
    return Verdict(True, True, "right", 0, pairs)


def asked_only(result, columns):
    """The verified result cut down to the columns the question asks for.

    In:  a SqlResult and the names of the asked columns (from the notes; empty: all).
    Out: a SqlResult with only those columns, in the given order, and every row kept.
    Some verified queries of the library show more than their question asks, to help a person
    check the answer: 'On which day did the running total pass half of all revenue?' returns
    the day, the running total and the grand total. A generated query that returns only the
    day answers the question, so the notes say that only "day" is asked.
    """
    from orbit.text_to_sql.safe_sql import SqlResult

    if not columns:
        return result
    where = [result.columns.index(name) for name in columns]  # a wrong name raises at once
    rows = [tuple(row[i] for i in where) for row in result.rows]
    return SqlResult(True, result.sql, list(columns), rows, len(rows), False, result.seconds)


def one_row_as_rows(result):
    """A verified answer of one row with several values, turned into one column of rows.

    In:  a SqlResult with one row, such as sessions_10_min | sessions_30_min | sessions_60_min
         = 672287 | 606021 | 599952.
    Out: a SqlResult with one column "value" and one row per value (rule 10).
    """
    from orbit.text_to_sql.safe_sql import SqlResult

    rows = [(value,) for value in result.rows[0]]
    return SqlResult(True, result.sql, ["value"], rows, len(rows), False, result.seconds)


def compare_one(answer, gen, ordered: bool) -> Verdict:
    """Compare a generated result with one verified (or accepted) result, rules 1 to 10."""
    verdict = compare_results(answer.columns, answer.rows, gen.columns, gen.rows, ordered)
    wide = answer.row_count == 1 and len(answer.columns) >= 2
    if verdict.lenient or not wide or gen.row_count != len(answer.columns):
        return verdict
    # Rule 10: the one row may come as one column of rows, with a column of labels beside it
    # ("10 min | 672287", ...). The labels cannot be checked (anyone may word them), so one
    # extra column is allowed even by the strict score; more extra columns only by lenient.
    long = one_row_as_rows(answer)
    turned = compare_results(long.columns, long.rows, gen.columns, gen.rows, ordered)
    if not turned.lenient:
        return verdict
    strict = len(gen.columns) <= 2
    reason = "right, written as rows instead of one row" + (
        "" if strict else ", with extra columns"
    )
    return Verdict(strict, True, reason, len(gen.columns) - 1, turned.pairs)


def projections(ref, asked):
    """The ways the verified answer may be cut down, by the notes' lists of asked columns.

    In:  the verified SqlResult and the lists of asked columns (empty: the whole answer).
    Out: (label, SqlResult) pairs: for each list, the asked columns together with every
         choice of the other verified columns, the largest first. So a generated answer that
         shows the asked columns and some of the verified query's helper columns (and nothing
         else) still counts as strict: it shows nothing the verified query does not.
    """
    if not asked:
        return [("verified", ref)]
    out = []
    for cols in asked:
        optional = [c for c in ref.columns if c not in cols]
        for k in range(len(optional), -1, -1):
            for extra in combinations(optional, k):
                chosen = [c for c in ref.columns if c in cols or c in extra]  # verified order
                out.append((f"verified: {', '.join(chosen)}", asked_only(ref, chosen)))
    return out


def judge_result(ref, gen, ordered=False, accepted=(), asked=(), labels=0) -> tuple[Verdict, str]:
    """Compare a generated SqlResult with the verified one and with any accepted ones.

    In:  the verified SqlResult, the generated SqlResult (None when the model gave no SQL),
         whether order counts, the SqlResults of the accepted queries, the lists of columns
         the question asks for (from the notes; each list is one acceptable way to answer,
         such as ["moment", "open_sessions"] or ["shop_time", "open_sessions"]), and how
         many extra columns of free labels the strict score allows (a histogram's buckets
         can be named in any words: "under 10 s", "0-10 seconds").
    Out: (the best Verdict, which answer it matched: "verified", "verified: day",
         "accepted 1", ... or "" when nothing matched).
    """
    if gen is None:
        return Verdict(False, False, "no SQL in the reply"), ""
    if not gen.ok:
        return Verdict(False, False, f"no result ({gen.stopped_by}: {gen.error[:80]})"), ""
    if gen.truncated:
        return Verdict(False, False, "cut at the row limit"), ""
    answers = projections(ref, asked)
    answers += [(f"accepted {i}", r) for i, r in enumerate(accepted, 1)]
    best, matched, best_width = None, "", 0
    for label, answer in answers:
        verdict = compare_one(answer, gen, ordered)
        if verdict.lenient and not verdict.strict and 0 < verdict.extra <= labels:
            verdict = Verdict(
                True, True, "right (bucket labels not checked)", verdict.extra, verdict.pairs
            )
        if best is None or (verdict.strict, verdict.lenient) > (best.strict, best.lenient):
            best, matched, best_width = (
                verdict,
                label if verdict.lenient else "",
                len(answer.columns),
            )
        elif not verdict.lenient and not best.lenient and len(answer.columns) < best_width:
            # Both fail: keep the reason found with the fewest verified columns, the asked
            # ones, so the report says what is wrong with them ("12 rows, ..."), not
            # "1 columns, the verified answer has 2" for a helper column nobody asked for.
            best, best_width = verdict, len(answer.columns)
        if verdict.strict:
            break
    return best, matched


# ---------------------------------------------------------------------------------------------
# 4. Exact match: the text of the queries, in one standard form.
# ---------------------------------------------------------------------------------------------


def normalize_sql(sql: str) -> str:
    """A query written in one standard form, so that spaces, line breaks, comments, the case
    of keywords and of names do not count: sqlglot parses it as PostgreSQL and writes it back
    with normalize=True (names in small letters) and comments=False.

    In:  the SQL. Out: the standard text ("SELECT COUNT(*) AS n FROM orders AS o ...").
    A query sqlglot cannot parse is compared as its text in small letters, spaces squeezed.
    """
    import sqlglot  # the SQL parser of 'A safe SQL tool'
    from sqlglot.errors import ParseError, TokenError

    try:
        tree = sqlglot.parse_one(sql, read="postgres")
        text = tree.sql(dialect="postgres", normalize=True, comments=False)
    except (ParseError, TokenError):
        text = sql.lower()
    return " ".join(text.split())


def exact_match(generated: str, verified: list[str]) -> bool:
    """True when the generated query, in standard form, equals one of the verified queries."""
    if not generated:
        return False
    mine = normalize_sql(generated)
    return any(mine == normalize_sql(sql) for sql in verified)


# ---------------------------------------------------------------------------------------------
# 5. The variants: named ways of asking the model. Later pages add one entry each.
# ---------------------------------------------------------------------------------------------


@dataclass
class Context:
    """What a variant gets to answer a question.

    client     the model client (with the reply cache), to pass to generate.ask()
    conn       an open orbit_reader connection, or None
    schema     the tables read by generate.read_schema()
    runner     the safe tool with the result cache in front (pass it to ask as runner=)
    examples   the solved examples: the entries of the examples half (never the exam's)
    limit, timeout_s   the exam's row and time limits
    index      the question embeddings of 'Examples that fit the question' (a QuestionIndex;
               None: the real one, examples.default_index(); the tests pass a fake)
    """

    client: object
    conn: object
    schema: list
    runner: Callable
    examples: list[LibraryQuery]
    limit: int = EXAM_LIMIT
    timeout_s: float = EXAM_TIMEOUT_S
    index: object = None

    def ask_settings(self) -> dict:
        """The keyword arguments of generate.ask() that every variant passes the same way."""
        return {
            "schema": self.schema,
            "conn": self.conn,
            "limit": self.limit,
            "timeout_s": self.timeout_s,
            "runner": self.runner,
        }


@dataclass
class Variant:
    """One way of asking: a name, one line about it, and the function that answers.

    answer(ctx, question) -> generate.Answer
    """

    name: str
    about: str
    answer: Callable


VARIANTS: dict[str, Variant] = {}


def variant(name: str, about: str):
    """Register a function as a variant: @variant("v1", "version one, as it is")."""

    def register(function: Callable) -> Callable:
        VARIANTS[name] = Variant(name, about, function)
        return function

    return register


@variant("v1", "version one as it is: names and types, PostgreSQL, today 2018-09-01, fence")
def _version_one(ctx: Context, question: str):
    from orbit.text_to_sql.generate import ask

    return ask(question, ctx.client, **ctx.ask_settings())


@variant("v1-json", "version one with the SQL in an enforced JSON object instead of a fence")
def _version_one_json(ctx: Context, question: str):
    from orbit.text_to_sql.generate import ask

    return ask(question, ctx.client, reply_format="json", **ctx.ask_settings())


@variant("v1-names-only", "version one without the column types")
def _version_one_names(ctx: Context, question: str):
    from orbit.text_to_sql.generate import ask

    return ask(question, ctx.client, types=False, **ctx.ask_settings())


# 'The schema as context': one variant per set of layers of the schema description
# (orbit.text_to_sql.schema_context). The "ctx-" variants add the layers one by one; the
# "only-" variants put one layer alone next to the names, to see what it is worth by itself.
SCHEMA_LAYER_VARIANTS = {
    "ctx-names": ("names",),
    "ctx-descriptions": ("names", "descriptions"),
    "ctx-samples": ("names", "descriptions", "samples"),
    "ctx-values": ("names", "descriptions", "samples", "values"),
    "ctx-full": ("names", "descriptions", "samples", "values", "definitions"),
    "only-samples": ("names", "samples"),
    "only-values": ("names", "values"),
    "only-definitions": ("names", "definitions"),
    "ctx-no-samples": ("names", "descriptions", "values", "definitions"),
}
_CONTEXT_TEXTS: dict = {}  # (id of the Context, layers) -> schema text, built once per run


def schema_layers_text(ctx: Context, layers: tuple, numbers: str = "dictionary") -> str:
    """The schema text of some layers, built once per exam run (the samples are read through
    the exam's cached safe tool, so a rerun reads them from the result cache).

    numbers: where the definitions of the key numbers come from, "dictionary" (as written
    before 'Define a number once: the semantic layer': every variant made before that page
    keeps its prompt, word for word) or "semantic" (the semantic layer)."""
    key = (id(ctx), layers, numbers)
    if key not in _CONTEXT_TEXTS:
        from orbit.text_to_sql import schema_context as sc

        samples = None
        if "samples" in layers:
            samples = sc.read_samples(ctx.schema, runner=ctx.runner, conn=ctx.conn)
        # The old variants call load_dictionary() exactly as before (its default is
        # "dictionary"); only the new ones name the semantic layer.
        dictionary = (
            sc.load_dictionary()
            if numbers == "dictionary"
            else (sc.load_dictionary(numbers=numbers))
        )
        _CONTEXT_TEXTS[key] = sc.build_context(ctx.schema, dictionary, layers, samples)
    return _CONTEXT_TEXTS[key]


def _schema_layers_variant(layers: tuple) -> Callable:
    """The function of one layer variant: version one's ask() with the layered schema text."""

    def answer(ctx: Context, question: str):
        from orbit.text_to_sql.generate import ask

        context = schema_layers_text(ctx, layers)
        return ask(question, ctx.client, context=context, **ctx.ask_settings())

    return answer


for _name, _layers in SCHEMA_LAYER_VARIANTS.items():
    variant(_name, "schema as context, layers: " + " + ".join(_layers))(
        _schema_layers_variant(_layers)
    )


# 'Examples that fit the question': solved examples from the examples half, chosen for each
# question, on top of the product's schema context (ctx-no-samples = DEFAULT_LAYERS).
# name -> (strategy, k, form, siblings): form "turns" puts the examples as earlier chat turns,
# "block" as a section at the end of the system prompt; siblings=False leaves out the
# examples of the question's own folder (the "no close example" experiment).
SHOT_VARIANTS = {
    "shots-fixed-3": ("fixed", 3, "turns", True),
    "shots-random-3": ("random", 3, "turns", True),
    "shots-words-3": ("words", 3, "turns", True),
    "shots-embed-1": ("meaning", 1, "turns", True),
    "shots-embed-3": ("meaning", 3, "turns", True),
    "shots-embed-5": ("meaning", 5, "turns", True),
    "shots-embed-3-block": ("meaning", 3, "block", True),
    "shots-embed-3-no-siblings": ("meaning", 3, "turns", False),
}


def folder_of_question(question: str) -> str | None:
    """The folder of the library entry with this question (only its folder, never its SQL),
    for the no-siblings experiment; None for a question that is not in the library."""
    from orbit.text_to_sql.examples import same_question

    for entry in load_library():
        if same_question(entry.question, question):
            return folder_of(entry)
    return None


def _shots_variant(strategy: str, k: int, form: str, siblings: bool) -> Callable:
    """The function of one examples variant: the product's context, plus k chosen examples."""

    def answer(ctx: Context, question: str):
        from orbit.text_to_sql import examples as ex
        from orbit.text_to_sql.generate import ask
        from orbit.text_to_sql.schema_context import DEFAULT_LAYERS

        context = schema_layers_text(ctx, DEFAULT_LAYERS)
        exclude = None if siblings else folder_of_question(question)
        # select() leaves the question itself out of the pool first (leave-one-out).
        pool = ex.pool_from(ctx.examples)
        chosen = ex.select(question, pool, strategy, k, index=ctx.index, exclude_folder=exclude)
        if form == "block":
            context = context + "\n\n" + ex.examples_block(chosen)
            return ask(question, ctx.client, context=context, **ctx.ask_settings())
        return ask(
            question, ctx.client, context=context, examples=ex.pairs(chosen), **ctx.ask_settings()
        )

    return answer


for _name, (_strategy, _k, _form, _siblings) in SHOT_VARIANTS.items():
    _about = f"product context + {_k} example(s) chosen by {_strategy}, as {_form}"
    variant(_name, _about + ("" if _siblings else ", none from the question's own folder"))(
        _shots_variant(_strategy, _k, _form, _siblings)
    )


# 'Where the SQL goes wrong': the product (shots-embed-3: the product's context and three
# examples chosen by meaning) with a fix for the largest kind of failure, SQL that PostgreSQL
# refuses. name -> (hints, rules, tries): hints=True adds a hint about the broken rule to
# every repair message (orbit.text_to_sql.repair.hint_for); rules=True puts the same knowledge
# as six short lines into the system prompt (repair.POSTGRES_RULES), read at every question;
# tries is how many tries ask() gets in all (the product's MAX_TRIES is 3).
FIX_VARIANTS = {
    "shots-embed-3-hints": (True, False, 3),
    "shots-embed-3-rules": (False, True, 3),
    "shots-embed-3-rules-hints": (True, True, 3),
    "shots-embed-3-hints-5": (True, False, 5),
}


def _fix_variant(hints: bool, rules: bool, tries: int = 3, numbers: str = "dictionary") -> Callable:
    """The function of one fix variant: shots-embed-3, plus repair hints and/or rules, with
    `tries` tries in all; numbers says where the definitions of the key numbers come from
    (see schema_layers_text)."""

    def answer(ctx: Context, question: str):
        from orbit.text_to_sql import examples as ex
        from orbit.text_to_sql import repair
        from orbit.text_to_sql.generate import ask
        from orbit.text_to_sql.schema_context import DEFAULT_LAYERS

        context = schema_layers_text(ctx, DEFAULT_LAYERS, numbers)
        if rules:
            context = context + "\n\n" + repair.POSTGRES_RULES
        chosen = ex.select(question, ex.pool_from(ctx.examples), "meaning", 3, index=ctx.index)
        return ask(
            question,
            ctx.client,
            context=context,
            examples=ex.pairs(chosen),
            repair_hints=repair.hinter(ctx.schema) if hints else None,
            max_tries=tries,
            **ctx.ask_settings(),
        )

    return answer


for _name, (_hints, _rules, _tries) in FIX_VARIANTS.items():
    _about = "shots-embed-3" + (" + repair hints" if _hints else "")
    _about += " + PostgreSQL rules in the prompt" if _rules else ""
    _about += f", {_tries} tries" if _tries != 3 else ""
    variant(_name, _about)(_fix_variant(_hints, _rules, _tries))


# 'Define a number once: the semantic layer': the product (shots-embed-3-hints) with the
# definitions of the key numbers read from the semantic layer
# (warehouse/models/marts/_semantic_layer.yml) instead of the data dictionary's own words.
variant(
    "shots-embed-3-hints-semantic",
    "shots-embed-3-hints with the definitions of numbers from the semantic layer",
)(_fix_variant(True, False, 3, numbers="semantic"))


@variant(
    "shots-embed-3-hints-semantic-table",
    "shots-embed-3-hints-semantic + the semantic layer's table fact_orders, added in front of "
    "the query by code, and how each metric is counted on it",
)
def _semantic_table(ctx: Context, question: str):
    """The model may read fact_orders (one row per order) as if it were a table: code puts the
    dbt models that make it in front of the query as named steps (semantic.with_shop_tables),
    so the query still reads only the shop's tables in public."""
    from orbit.pipelines import semantic
    from orbit.text_to_sql import examples as ex
    from orbit.text_to_sql import repair
    from orbit.text_to_sql.generate import ask
    from orbit.text_to_sql.schema_context import DEFAULT_LAYERS

    context = schema_layers_text(ctx, DEFAULT_LAYERS, "semantic")
    context = context + "\n\n" + semantic.table_block()
    steps = semantic.shop_steps()

    def runner(sql: str, timeout_s: float = EXAM_TIMEOUT_S, limit: int = EXAM_LIMIT, conn=None):
        return ctx.runner(semantic.with_shop_tables(sql, steps), timeout_s, limit, conn)

    chosen = ex.select(question, ex.pool_from(ctx.examples), "meaning", 3, index=ctx.index)
    settings = {**ctx.ask_settings(), "runner": runner}
    return ask(
        question,
        ctx.client,
        context=context,
        examples=ex.pairs(chosen),
        repair_hints=repair.hinter(ctx.schema),
        **settings,
    )


class PromptRecorder:
    """Stands in front of the model client and writes down every system prompt sent, so the
    report can say which prompt each question got (its hash), whatever the variant built."""

    def __init__(self, inner):
        """In: the client to pass the requests on to (the caching client)."""
        self.inner = inner
        self.systems: list[str] = []

    @property
    def calls(self):
        """The caching client's list of calls (ask() reads the time of the last one)."""
        return getattr(self.inner, "calls", None)

    def post(self, path: str, body: dict) -> dict:
        """Note the system message, then send the request on."""
        messages = body.get("messages", [])
        if messages and messages[0].get("role") == "system":
            self.systems.append(messages[0]["content"])
        return self.inner.post(path, body)


# ---------------------------------------------------------------------------------------------
# 6. Taking the exam.
# ---------------------------------------------------------------------------------------------


def sample(result, n: int = SAMPLE_ROWS) -> list[list[str]]:
    """The first n rows of a result as text, for the report."""
    if result is None or not result.ok:
        return []
    return [[str(v) for v in row] for row in result.rows[:n]]


def take_exam(variant_: Variant, entries, notes: dict, ctx: Context, ref_runner, say=print):
    """Ask every exam question with one variant and judge every answer.

    In:  the variant, the exam entries, the notes (ordered questions, accepted queries), the
         context, the runner for the verified queries (the cached safe tool), and a function
         to print progress with (print, or a function that prints nothing).
    Out: one row (a dict) per question.
    """
    from orbit.text_to_sql.generate import Answer

    recorder = ctx.client if isinstance(ctx.client, PromptRecorder) else None
    rows = []
    for number, entry in enumerate(entries, start=1):
        note = notes.get(entry.name, {})
        # The verified answer, and the answers of any accepted queries (cached after once).
        ref = ref_runner(entry.sql, timeout_s=ctx.timeout_s, limit=ctx.limit, conn=ctx.conn)
        if not ref.ok or ref.truncated:
            raise SystemExit(f"the verified query of {entry.name} failed: {ref.error}")
        accepted_sql = [a["sql"] for a in note.get("accepted", [])]
        accepted = [
            ref_runner(s, timeout_s=ctx.timeout_s, limit=ctx.limit, conn=ctx.conn)
            for s in accepted_sql
        ]
        broken = [s for s, r in zip(accepted_sql, accepted, strict=True) if not r.ok]
        if broken:
            raise SystemExit(f"an accepted query of {entry.name} failed: {broken[0][:60]}...")
        # The model's answer, through the variant.
        before = len(recorder.systems) if recorder else 0
        started = time.perf_counter()
        answer: Answer = variant_.answer(ctx, entry.question)
        seconds = time.perf_counter() - started
        prompt = recorder.systems[before] if recorder and len(recorder.systems) > before else ""
        verdict, matched = judge_result(
            ref,
            answer.result,
            note.get("ordered", False),
            accepted,
            note.get("asked", []),
            note.get("labels", 0),
        )
        exact = exact_match(answer.sql, [entry.sql, *accepted_sql])
        rows.append(
            {
                "name": entry.name,
                "folder": folder_of(entry),
                "question": entry.question,
                "verified_sql": entry.sql,
                "sql": answer.sql,
                "strict": verdict.strict,
                "lenient": verdict.lenient,
                "exact": exact,
                "reason": verdict.reason,
                "matched": matched,
                "pairs": verdict.pairs,
                "ran": answer.ok,
                "tries": len(answer.attempts),
                "repaired": answer.repaired,
                "stops": [a.stopped_by for a in answer.attempts],
                "errors": [a.error[:200] for a in answer.attempts if a.error],
                "cached": all(a.cached for a in answer.attempts),
                "model_seconds": round(answer.model_seconds, 3),
                "db_seconds": round(answer.db_seconds, 4),
                "wall_seconds": round(seconds, 3),
                "verified_db_seconds": round(ref.seconds, 4),
                "prompt_hash": short_hash(prompt) if prompt else "",
                "rows": answer.result.row_count if answer.ok else None,
                "verified_rows": ref.row_count,
                "columns": list(answer.result.columns) if answer.ok else [],
                "verified_columns": list(ref.columns),
                "sample": sample(answer.result),
                "verified_sample": sample(ref),
            }
        )
        mark = "PASS" if verdict.strict else ("pass" if verdict.lenient else "FAIL")
        say(f"{number:>3} {mark}  {entry.name:<48} {verdict.reason}")
    return rows


def interval(k: int, n: int) -> tuple[float, float]:
    """A 95% range for a share of k out of n, by the normal rule of 'Is the difference real?'.

    The standard error is SE = sqrt(p * (1 - p) / n), with p = k / n; the range is p - 1.96 SE
    to p + 1.96 SE, cut to 0 and 1. Read it as: "with an exam of this size, the true share
    is probably in here". Example: 11 of 44: p = 0.25, SE = sqrt(0.25 * 0.75 / 44) = 0.065,
    range 0.12 to 0.38. (scratch.metrics.bootstrap has more ways; the product does not import
    scratch, so these few lines are written here.)
    """
    if n == 0:
        return 0.0, 0.0
    p = k / n
    se = math.sqrt(p * (1 - p) / n)
    return max(0.0, p - 1.96 * se), min(1.0, p + 1.96 * se)


def sign_test_p(better: int, worse: int) -> float:
    """The two-sided exact sign test (McNemar's exact test), as in 'Is the difference real?'.

    In:  how many questions passed only in B (better) and only in A (worse); questions that
         passed or failed in both say nothing about the difference and are left out.
    Out: the chance of a split at least this uneven if A and B were equally good (each
         flipped question a coin toss). Example: 6 better, 1 worse: 2 * (1 + 7) / 2^7 = 0.125.
    """
    n = better + worse
    if n == 0:
        return 1.0
    tail = sum(math.comb(n, i) for i in range(min(better, worse) + 1)) / 2**n
    return min(1.0, 2 * tail)


def scores(rows: list[dict]) -> dict:
    """The scores of a report, computed from its rows: in all, per folder, tries, times."""
    n = len(rows)

    def share(key: str, subset=None) -> dict:
        """k of n for one yes/no field of the rows, with the 95% range."""
        subset = rows if subset is None else subset
        k = sum(bool(r[key]) for r in subset)
        low, high = interval(k, len(subset))
        return {"k": k, "n": len(subset), "share": round(k / len(subset), 3) if subset else 0.0,
                "low": round(low, 3), "high": round(high, 3)}  # fmt: skip

    folders = {}
    for folder in sorted({r["folder"] for r in rows}):
        subset = [r for r in rows if r["folder"] == folder]
        folders[folder] = {key: share(key, subset)["k"] for key in ("strict", "lenient", "exact")}
        folders[folder]["n"] = len(subset)
    asked = [r for r in rows if not r["cached"]]
    return {
        "strict": share("strict"),
        "lenient": share("lenient"),
        "exact": share("exact"),
        "ran": share("ran"),
        "folders": folders,
        "tries": dict(sorted(Counter(r["tries"] for r in rows).items())),
        "repaired": sum(r["repaired"] for r in rows),
        "repaired_and_right": sum(r["repaired"] and r["lenient"] for r in rows),
        "failed_stops": dict(Counter(s for r in rows for s in r["stops"] if s)),
        # A query exactly as written, with the right result: the two measures disagree.
        "exact_but_wrong": [r["name"] for r in rows if r["exact"] and not r["lenient"]],
        "right_not_exact": sum(r["lenient"] and not r["exact"] for r in rows),
        "reasons": dict(Counter(r["reason"].split(" (")[0] for r in rows if not r["strict"])),
        "seconds": {
            "model_median": round(statistics.median([r["model_seconds"] for r in rows]), 2) if n else 0,
            "db_median": round(statistics.median([r["db_seconds"] for r in rows]), 4) if n else 0,
            "verified_db_median": round(statistics.median([r["verified_db_seconds"] for r in rows]), 4) if n else 0,
            "questions_asked_now": len(asked),
        },
    }  # fmt: skip


# ---------------------------------------------------------------------------------------------
# 7. Reports: write, read, show, compare.
# ---------------------------------------------------------------------------------------------


def report_path(name: str) -> Path:
    """A name ("v1") -> evals/reports/sql-exam-v1.json; a path ending in .json as it is."""
    return Path(name) if name.endswith(".json") else REPORTS / f"sql-exam-{name}.json"


def load_report(name: str) -> dict:
    """Read a report written by `run`."""
    return json.loads(report_path(name).read_text(encoding="utf-8"))


def summary_text(report: dict) -> str:
    """The short readable summary of a report (also saved as the .md file)."""
    v, s = report["version"], report["scores"]

    def line(label: str, x: dict) -> str:
        return f"| {label} | {x['k']}/{x['n']} ({x['share']:.0%}) | {x['low']:.2f} to {x['high']:.2f} |"

    out = [
        f"# SQL exam: {report['name']}",
        "",
        f"Variant **{v['variant']['name']}**: {v['variant']['about']}.",
        (
            f"Model `{v['model']}`, prompt hash `{v['prompt_hash']}`, split `{v['split']['hash']}` "
            f"({v['split']['exam']} {v['split'].get('half', 'exam')} questions), "
            f"notes `{v['notes_hash']}`, "
            f"commit `{v['code']['commit']}`{' (dirty)' if v['code']['dirty'] else ''}, "
            f"database `{v['database']}`, made {v['made']}."
        ),
        "",
        "| Score | Questions | 95% range |",
        "|---|---|---|",
        line("execution accuracy, strict", s["strict"]),
        line("execution accuracy, lenient (extra columns forgiven)", s["lenient"]),
        line("exact match (same SQL text after sqlglot)", s["exact"]),
        line("a query ran", s["ran"]),
        "",
        (
            f"Tries: {s['tries']}; repaired {s['repaired']} (right after it: {s['repaired_and_right']}); "
            f"failed tries stopped by {s['failed_stops'] or 'nothing'}."
        ),
        (
            f"Right by result but not by text: {s['right_not_exact']}. Same text but wrong result: "
            f"{len(s['exact_but_wrong'])}."
        ),
        (
            f"Model seconds per question (median): {s['seconds']['model_median']}; database: generated "
            f"{s['seconds']['db_median']} s, verified {s['seconds']['verified_db_median']} s; "
            f"questions really asked now: {s['seconds']['questions_asked_now']}; "
            f"wall time {report['cost']['wall_seconds']} s."
        ),
        "",
        "| Folder | Questions | Strict | Lenient | Exact |",
        "|---|---|---|---|---|",
    ]
    for folder, f in s["folders"].items():
        out.append(f"| {folder} | {f['n']} | {f['strict']} | {f['lenient']} | {f['exact']} |")
    out += ["", "| Question | Verdict | Tries |", "|---|---|---|"]
    for r in report["rows"]:
        mark = "PASS" if r["strict"] else ("pass (lenient)" if r["lenient"] else "FAIL")
        out.append(f"| {r['name']} | {mark}: {r['reason']} | {r['tries']} |")
    return "\n".join(out) + "\n"


def show_text(report: dict, name: str, max_rows: int = 8, runner=None) -> str:
    """One question of a report: the question, both queries, the verdict and both tables.

    In:  the report, the question's name, how many rows of each table to print, and a runner
         (the cached safe tool) to fetch the whole tables; None prints the saved samples.
    """
    row = next((r for r in report["rows"] if r["name"] == name), None)
    if row is None:
        raise SystemExit(f"no question {name!r} in the report; see `list`")
    mark = "PASS" if row["strict"] else ("pass (lenient only)" if row["lenient"] else "FAIL")
    out = [
        f"{row['name']}  ({row['folder']})",
        f"Question: {row['question']}",
        f"Verdict: {mark}: {row['reason']}"
        + (f" [matched {row['matched']}]" if row["matched"] else ""),
        f"Exact match: {'yes' if row['exact'] else 'no'}; tries {row['tries']}, stopped by {row['stops']}",
        "",
        "Verified SQL:",
        row["verified_sql"],
        "",
        "Generated SQL:",
        row["sql"] or "(none)",
    ]
    if row["errors"]:
        out += ["", "Errors on the way:", *[f"  - {e}" for e in row["errors"]]]
    for title, sql, columns, saved in (
        ("Verified result", row["verified_sql"], row["verified_columns"], row["verified_sample"]),
        ("Generated result", row["sql"], row["columns"], row["sample"]),
    ):
        out += ["", f"{title}:"]
        result = runner(sql) if (runner and sql) else None
        if result is not None and result.ok:
            out.append(result.as_text(max_rows))
        else:
            out.append(" | ".join(columns))
            out += [" | ".join(r) for r in saved]
    return "\n".join(out)


def compare_text(a: dict, b: dict) -> str:
    """Two reports side by side: what changed in the version, the scores, the flips."""
    if a["version"]["split"]["hash"] != b["version"]["split"]["hash"]:
        return "CANNOT COMPARE: the two reports took different exams (split hashes differ)."
    va, vb = a["version"], b["version"]
    if va["split"].get("half", "exam") != vb["split"].get("half", "exam"):
        return "CANNOT COMPARE: one report asked the exam half, the other the examples half."
    changes = []
    for key in ("variant", "prompt_hash", "model", "notes_hash", "database"):
        if va[key] != vb[key]:
            changes.append(f"{key}: {va[key]} -> {vb[key]}")
    if va["code"]["src_hash"] != vb["code"]["src_hash"]:
        changes.append(f"code: {va['code']['src_hash']} -> {vb['code']['src_hash']}")
    out = [
        f"A = {a['name']}, B = {b['name']}",
        "what changed: " + ("; ".join(changes) or "nothing"),
    ]
    out.append(f"\n{'score':<10} {'A':>12} {'B':>12}")
    for key in ("strict", "lenient", "exact", "ran"):
        sa, sb = a["scores"][key], b["scores"][key]
        out.append(f"{key:<10} {sa['k']:>6}/{sa['n']:<5} {sb['k']:>6}/{sb['n']:<5}")
    ra, rb = {r["name"]: r for r in a["rows"]}, {r["name"]: r for r in b["rows"]}
    for key in ("strict", "lenient"):
        better = sorted(n for n in ra if n in rb and rb[n][key] and not ra[n][key])
        worse = sorted(n for n in ra if n in rb and ra[n][key] and not rb[n][key])
        p = sign_test_p(len(better), len(worse))
        out.append(
            f"\n{key}: better in B {len(better)}, worse in B {len(worse)}, sign test p = {p:.3f}"
        )
        out.append("  better: " + (" ".join(better) or "-"))
        out.append("  worse:  " + (" ".join(worse) or "-"))
    same_sql = sum(ra[n]["sql"] == rb[n]["sql"] for n in ra if n in rb)
    out.append(f"\nsame generated SQL in A and B: {same_sql} of {len(ra)}")
    return "\n".join(out)


# ---------------------------------------------------------------------------------------------
# 8. The commands.
# ---------------------------------------------------------------------------------------------


def database_name() -> str:
    """The name of the database the exam runs on (POSTGRES_DB, from .env or the shell)."""
    from orbit.data.shop_db import connection_settings

    return str(connection_settings()["dbname"])


def cmd_split(args) -> None:
    """Make the split, once. Refuses when the file exists: a new split is a new exam."""
    if SPLIT_FILE.exists():
        sys.exit(f"{SPLIT_FILE.relative_to(ROOT)} exists: the exam is fixed. Delete it by hand only "
                 "if you really mean to start a new exam (no old score will compare with it).")  # fmt: skip
    data = make_split(load_library(), args.seed)
    SPLIT_FILE.write_text(json.dumps(data, indent=1) + "\n", encoding="utf-8")
    print(f"Saved {SPLIT_FILE.relative_to(ROOT)}: {data['halves']}")


def cmd_list(args) -> None:
    """Print both halves, folder by folder."""
    exam, examples, split = halves()
    notes, _ = load_notes()
    print(f"split {split.hash}, seed {split.data['seed']}, made {split.data['made']}")
    for title, group in (("EXAM", exam), ("EXAMPLES", examples)):
        if args.half and args.half != title.lower():
            continue
        print(f"\n{title} ({len(group)})")
        for entry in group:
            count = len(notes.get(entry.name, {}).get("accepted", []))
            tag = f" [accepted queries: {count}]" if count else ""
            print(f"  {folder_of(entry)[:3]}  {entry.name}{tag}\n        {entry.question}")


def cmd_variants(args) -> None:
    """Print the registered variants."""
    for v in VARIANTS.values():
        print(f"{v.name:<16} {v.about}")


def cmd_run(args) -> None:
    """Take the exam with one variant and write the report."""
    from orbit.evals.harness import code_version, cost_of
    from orbit.text_to_sql.generate import make_client, read_schema, server_model
    from orbit.text_to_sql.safe_sql import reader_connect

    if args.variant not in VARIANTS:
        sys.exit(f"no variant {args.variant!r}; see `variants`")
    started = time.perf_counter()
    exam, examples, split = halves()
    half = getattr(args, "half", "exam")
    if half == "examples":
        # The development run of 'The schema as context': the examples half is asked instead
        # of the exam. The examples half stays the pool of solved examples, and every
        # question is asked without itself: examples.select() always leaves the asked
        # question out first (leave-one-out, 'Examples that fit the question'). Variants
        # without examples ignore the pool, so their prompts are what they were.
        exam = examples
    if args.only:
        exam = [e for e in exam if e.name in args.only.split(",")]
    notes, notes_hash = load_notes()
    server = args.server or DEFAULT_SERVER
    model = server_model(server)
    client = make_client(server, args.fresh)  # the reply cache of 'Text-to-SQL, version one'
    recorder = PromptRecorder(client)
    database = database_name()
    runner = cached_runner(ResultCache(), database, rerun=args.rerun_sql)
    with reader_connect(connect_timeout=5) as conn:
        ctx = Context(recorder, conn, read_schema(conn), runner, examples)
        rows = take_exam(VARIANTS[args.variant], exam, notes, ctx, runner)
    prompts = sorted({r["prompt_hash"] for r in rows if r["prompt_hash"]})
    version = {
        "made": datetime.now(UTC).isoformat(timespec="seconds"),
        "command": " ".join(["sql_exam", *sys.argv[1:]]),
        "code": code_version(),
        "variant": {"name": args.variant, "about": VARIANTS[args.variant].about},
        # One prompt for every question gives one hash; prompts that differ per question
        # (examples chosen for each question) give the hash of their sorted hashes.
        "prompt_hash": prompts[0] if len(prompts) == 1 else short_hash(" ".join(prompts)),
        "prompts": len(prompts),
        "model": model,
        "server": server,
        "temperature": 0.0,
        "database": database,
        "limits": {"rows": EXAM_LIMIT, "seconds": EXAM_TIMEOUT_S},
        "split": {"file": str(SPLIT_FILE.relative_to(ROOT)), "hash": split.hash, "seed": split.data["seed"], "exam": len(exam), "half": half},
        "notes_hash": notes_hash,
    }  # fmt: skip
    cost = {"wall_seconds": round(time.perf_counter() - started, 1), "model": cost_of(client.calls)}
    report = {
        "name": args.name,
        "version": version,
        "cost": cost,
        "scores": scores(rows),
        "rows": rows,
    }
    path = report_path(args.name)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    path.with_suffix(".md").write_text(summary_text(report), encoding="utf-8")
    s = report["scores"]
    print(f"\nstrict {s['strict']['k']}/{s['strict']['n']}, lenient {s['lenient']['k']}/{s['lenient']['n']}, "
          f"exact {s['exact']['k']}/{s['exact']['n']}, ran {s['ran']['k']}/{s['ran']['n']}; "
          f"{cost['wall_seconds']} s ({cost['model']['asked']} model calls asked, {cost['model']['reused']} reused)")  # fmt: skip
    print(f"Saved {path.relative_to(ROOT)} and {path.with_suffix('.md').name}")


def cmd_show(args) -> None:
    """Print one question of a report, with both tables (from the result cache)."""
    report = load_report(args.report)
    runner = None
    if not args.saved:
        cached = cached_runner(ResultCache(), database_name())

        def runner(sql: str):
            """The exam's limits, and a new connection only for a result not in the cache."""
            return cached(sql, EXAM_TIMEOUT_S, EXAM_LIMIT)

    print(show_text(report, args.name, args.rows, runner))


def cmd_try(args) -> None:
    """Judge one query of your own against an exam question, by the rules of the exam.

    It prints the verdict, whether the text is an exact match, and both row counts. Use it
    to see the rules at work, or to check a query you wrote; never to copy the verified SQL
    into a prompt.
    """
    exam, _, _ = halves()
    entry = next((e for e in exam if e.name == args.name), None)
    if entry is None:
        sys.exit(f"no exam question named {args.name!r}; see `list --half exam`")
    note = load_notes()[0].get(entry.name, {})
    run = cached_runner(ResultCache(), database_name())
    ref = run(entry.sql)
    accepted = [run(a["sql"]) for a in note.get("accepted", [])]
    mine = run(args.sql)
    verdict, matched = judge_result(
        ref,
        mine,
        note.get("ordered", False),
        accepted,
        note.get("asked", []),
        note.get("labels", 0),
    )
    mark = "PASS" if verdict.strict else ("pass (lenient only)" if verdict.lenient else "FAIL")
    print(f"Question: {entry.question}")
    print(f"Verdict: {mark}: {verdict.reason}" + (f" [matched {matched}]" if matched else ""))
    print(f"Exact match: {'yes' if exact_match(args.sql, [entry.sql]) else 'no'}")
    print(f"Rows: yours {mine.row_count if mine.ok else mine.error}, verified {ref.row_count}")


def cmd_compare(args) -> None:
    """Print the comparison of two reports."""
    print(compare_text(load_report(args.a), load_report(args.b)))


def main() -> None:
    """Read the command line and run the chosen command."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--server", default=None, help="the model server (default: port 8000)")
    sub = parser.add_subparsers(dest="command", required=True)

    split = sub.add_parser("split", help="make the split once (refuses if it exists)")
    split.add_argument("--seed", type=int, default=SEED)
    listing = sub.add_parser("list", help="the exam and the examples")
    listing.add_argument("--half", choices=["exam", "examples"], default=None)
    sub.add_parser("variants", help="the registered variants")

    run = sub.add_parser("run", help="take the exam and write a report")
    run.add_argument("--name", required=True, help="the report's name: sql-exam-<name>.json")
    run.add_argument("--variant", default="v1", help="a registered variant (see `variants`)")
    run.add_argument("--fresh", action="store_true", help="ask the model again, no reuse")
    run.add_argument("--rerun-sql", action="store_true", help="run every query again")
    run.add_argument("--only", default="", help="only these questions, names with commas")
    run.add_argument("--half", choices=["exam", "examples"], default="exam",
                     help="examples: ask the examples half instead, to develop a prompt on")  # fmt: skip

    show = sub.add_parser("show", help="one question of a report, with both tables")
    show.add_argument("name", help="the question's name")
    show.add_argument("--report", default="v1", help="the report (default v1)")
    show.add_argument("--rows", type=int, default=8, help="rows of each table to print")
    show.add_argument("--saved", action="store_true", help="only the saved samples, no database")

    tryit = sub.add_parser("try", help="judge your own query against an exam question")
    tryit.add_argument("name", help="the exam question's name")
    tryit.add_argument("sql", help="your query, in quotes")

    comp = sub.add_parser("compare", help="two reports side by side")
    comp.add_argument("a")
    comp.add_argument("b")
    args = parser.parse_args()

    commands = {"split": cmd_split, "list": cmd_list, "variants": cmd_variants, "run": cmd_run,
                "show": cmd_show, "try": cmd_try, "compare": cmd_compare}  # fmt: skip
    commands[args.command](args)


if __name__ == "__main__":
    main()
