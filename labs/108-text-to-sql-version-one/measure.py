"""Measure text-to-SQL version one on twenty questions of our own (NOT the exam).

The question library of the SQL phases becomes the exam in 'An exam made of your own
queries'. Looking at it now would spoil that exam, so this page measures version one on a
small set of its own: questions.json, twenty questions, each with a SQL query checked by
hand. Twenty questions are enough to see the kinds of mistakes, not to give a precise score.

How to run it, from the project folder (~/orbit), with the model server and the database
running (the page uses port 8000; our runs used another card and port of the same server):

    uv run python labs/108-text-to-sql-version-one/measure.py reference      # right answers
    uv run python labs/108-text-to-sql-version-one/measure.py run --variant v1
    uv run python labs/108-text-to-sql-version-one/measure.py run --variant json
    uv run python labs/108-text-to-sql-version-one/measure.py run --variant names-only
    uv run python labs/108-text-to-sql-version-one/measure.py run --variant plain
    uv run python labs/108-text-to-sql-version-one/measure.py show v1 q19     # one answer
    uv run python labs/108-text-to-sql-version-one/measure.py report         # all variants
    uv run python labs/108-text-to-sql-version-one/measure.py probe --variant plain
    add --server http://127.0.0.1:8102 to `run` for another server; --fresh to skip the cache

What this script does:
    1. reference: runs each hand-checked query through the safe tool and prints its answer.
    2. run: asks version one (orbit.text_to_sql.generate.ask) every question, with one of
       four variants of the prompt, compares each final table with the right answer, and
       saves everything in runs/<variant>.json.
    3. show: prints one saved answer with every try.
    5. probe: asks the ten questions of dialect_probe.json, which tempt a model to write
       another dialect, and prints every try that failed with its error. It saves
       runs/probe-<variant>.json. Only "did it run" is measured there.
    4. report: prints, for every saved variant, how many answers are right, how many needed
       a repair, how often each try worked, and the kinds of mistakes (from readings.json,
       where we wrote down what each wrong answer did wrong after reading it).

Words used below:
    variant      one version of the prompt: v1 (the product), json (the SQL comes as a JSON
                 object the server enforces), names-only (no column types), plain (no line
                 that names PostgreSQL and no "today"), mysql-prompt (the prompt says MySQL
                 by mistake)
    reference    the hand-checked query of a question, and its answer
    normalize    write a value in one fixed way before comparing: numbers rounded to 2
                 decimals, a midnight timestamp as its date
    try          one query of the model; a repair is a try after an error
"""

import argparse
import hashlib
import json
import statistics
import sys
from collections import Counter
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path

from orbit.text_to_sql.generate import DEFAULT_SERVER, ask, make_client, read_schema
from orbit.text_to_sql.safe_sql import reader_connect, run_sql

HERE = Path(__file__).parent
QUESTIONS = HERE / "questions.json"
PROBE = HERE / "dialect_probe.json"
RUNS = HERE / "runs"
READINGS = HERE / "readings.json"

# The four variants: the settings of ask() that each one changes.
VARIANTS = {
    "v1": {},  # the product: fence, column types, PostgreSQL named, today = 2018-09-01
    "json": {"reply_format": "json"},
    "names-only": {"types": False},
    "plain": {"dialect": False, "today": None},
    # The wrong dialect on purpose: the prompt says MySQL, the database is PostgreSQL (as when
    # a prompt is copied from another project). It shows real SQL of another dialect, and
    # what the repair loop does with PostgreSQL's errors. See wrong_dialect() below.
    "mysql-prompt": {},
}

# The dialect line of the "mysql-prompt" variant, in place of the product's PostgreSQL line.
MYSQL_LINE = "The database is MySQL. Write MySQL SQL only.\n"


def wrong_dialect(variant: str) -> None:
    """For the variant "mysql-prompt", swap the product's dialect line for MYSQL_LINE.

    generate.system_prompt() reads DIALECT_LINE when it builds the prompt, so replacing it
    here changes the prompt of this run only (the product's file stays as it is)."""
    if variant == "mysql-prompt":
        from orbit.text_to_sql import generate

        generate.DIALECT_LINE = MYSQL_LINE


LIMIT = 1000  # every right answer here has at most 5 rows; 1,000 is the tool's default


def load_questions() -> list[dict]:
    """The twenty questions: id, question, sql (the hand-checked query), also_right (other
    queries that are right too, for a question that allows two readings), tests."""
    return json.loads(QUESTIONS.read_text(encoding="utf-8"))["questions"]


# ---------------------------------------------------------------------------------------------
# Comparing two tables.
# ---------------------------------------------------------------------------------------------


def normalize(value):
    """One value, written one fixed way: numbers rounded to 2 decimals, a timestamp at
    midnight as its date ("2017-11-01"), other dates and times as ISO text, the rest as is.

    Example: Decimal("4.0864206") -> 4.09, datetime(2017, 11, 1) -> "2017-11-01".
    """
    if isinstance(value, bool) or value is None:
        return value
    if isinstance(value, (int, float, Decimal)):
        return round(float(value), 2)
    if isinstance(value, datetime):
        if value.time() == datetime.min.time() and value.tzinfo is None:
            return value.date().isoformat()
        return value.isoformat()
    if isinstance(value, date):
        return value.isoformat()
    return value


def column_values(rows: list, index: int) -> list:
    """The normalized values of one column, sorted (so that the order of rows is ignored).

    Values of different kinds (None, numbers, text) are sorted by their text form."""
    return sorted((normalize(row[index]) for row in rows), key=repr)


def same_table(reference, generated) -> bool:
    """True when the generated answer holds the reference answer.

    In:  two SqlResults (or anything with .columns and .rows).
    Out: True when both have the same number of rows and every column of the reference
         appears, with the same values, among the generated columns. Column names, column
         order, row order and extra columns are ignored. This is a rough rule for twenty
         questions of a lab; the exam of 'An exam made of your own queries' fixes its own.
    """
    if len(reference.rows) != len(generated.rows):
        return False
    theirs = [column_values(generated.rows, i) for i in range(len(generated.columns))]
    return all(column_values(reference.rows, i) in theirs for i in range(len(reference.columns)))


def sql_hash(sql: str) -> str:
    """A short fingerprint of a query, so that a reading belongs to exactly one query."""
    return hashlib.sha256(sql.encode("utf-8")).hexdigest()[:10]


# ---------------------------------------------------------------------------------------------
# The commands.
# ---------------------------------------------------------------------------------------------


def references(conn) -> dict[str, list]:
    """Run every hand-checked query (and its also_right twins) with the safe tool.

    Out: {question id: [SqlResult, ...]}. Stops with an error if one of them fails.
    """
    answers = {}
    for q in load_questions():
        results = [run_sql(sql, limit=LIMIT, conn=conn) for sql in [q["sql"], *q["also_right"]]]
        for result in results:
            if not result.ok:
                sys.exit(f"{q['id']}: the reference failed: {result.error}")
        answers[q["id"]] = results
    return answers


def cmd_reference(args) -> None:
    """Print each question with the answer of its hand-checked query."""
    with reader_connect() as conn:
        answers = references(conn)
    for q in load_questions():
        print(f"{q['id']}  {q['question']}")
        for result in answers[q["id"]]:
            rows = [[normalize(v) for v in row] for row in result.rows]
            print(f"      {rows}")


def cmd_run(args) -> None:
    """Ask every question with one variant, compare, and save runs/<variant>.json."""
    settings = VARIANTS[args.variant]
    wrong_dialect(args.variant)
    client = make_client(args.server, args.fresh)
    records = []
    with reader_connect() as conn:
        answers = references(conn)
        schema = read_schema(conn)
        for q in load_questions():
            answer = ask(q["question"], client, schema=schema, conn=conn, limit=LIMIT, **settings)
            right = answer.ok and any(same_table(ref, answer.result) for ref in answers[q["id"]])
            records.append(
                {
                    "id": q["id"],
                    "question": q["question"],
                    "ran": answer.ok,
                    "auto_right": right,
                    "sql": answer.sql,
                    "rows": [[normalize(v) for v in row] for row in answer.result.rows[:5]]
                    if answer.ok
                    else [],
                    "attempts": [
                        {
                            "sql": a.sql,
                            "reply": a.reply,
                            "error": a.error,
                            "stopped_by": a.stopped_by,
                            "model_seconds": round(a.model_seconds, 2),
                            "db_seconds": round(a.db_seconds, 3),
                            "cached": a.cached,
                        }
                        for a in answer.attempts
                    ],
                }
            )
            mark = "right" if right else ("RAN, NOT RIGHT" if answer.ok else "NO ANSWER")
            print(f"{q['id']}  tries {len(answer.attempts)}  {mark:<15} {answer.sql[:90]}")
    RUNS.mkdir(exist_ok=True)
    out = RUNS / f"{args.variant}.json"
    out.write_text(json.dumps(records, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"saved {out.relative_to(HERE.parent.parent)}")
    summarize(args.variant, records, load_readings())


def load_readings() -> dict:
    """Our readings of the answers the code could not mark right: {variant: {id: {...}}}."""
    if not READINGS.exists():
        return {}
    return json.loads(READINGS.read_text(encoding="utf-8"))


def verdict(record: dict, reading: dict | None) -> tuple[bool, str]:
    """Is the answer right, and what kind of mistake is it?

    The code's comparison decides first. When it says "not right", a reading by a person
    (readings.json) may say "right after all" (the same answer in another shape) or give
    the kind of mistake. A reading counts only for the exact query it was written for.
    """
    if record["auto_right"]:
        return True, ""
    if reading and reading.get("sql_hash") == sql_hash(record["sql"]):
        return reading["verdict"] == "right", reading.get("kind", "")
    return False, "not read yet" if record["ran"] else "no answer"


def summarize(variant: str, records: list[dict], readings: dict) -> None:
    """Print the counts of one variant."""
    read = readings.get(variant, {})
    right = first = repaired_right = ran_wrong = none = 0
    kinds: Counter = Counter()
    reached: Counter = Counter()  # how many questions reached try n
    worked: Counter = Counter()  # how many of those got a query that ran at try n
    errors: Counter = Counter()  # who stopped the failed tries
    for r in records:
        ok, kind = verdict(r, read.get(r["id"]))
        tries = len(r["attempts"])
        for n, a in enumerate(r["attempts"], start=1):
            reached[n] += 1
            worked[n] += not a["error"]
            if a["error"]:
                errors[a["stopped_by"]] += 1
        if ok:
            right += 1
            first += tries == 1
            repaired_right += tries > 1
        elif r["ran"]:
            ran_wrong += 1
            kinds[kind] += 1
        else:
            none += 1
            kinds[kind] += 1
    seconds = [a["model_seconds"] for r in records for a in r["attempts"]]
    print(f"\n{variant}: {right} of {len(records)} right ({first} on the first try, ", end="")
    print(f"{repaired_right} after a repair); {ran_wrong} ran but wrong; {none} no answer")
    print(
        "  tries:", ", ".join(f"try {n}: {worked[n]} of {reached[n]} ran" for n in sorted(reached))
    )
    print("  failed tries stopped by:", dict(errors) or "none")
    print("  mistakes:", dict(kinds) or "none")
    print(f"  model seconds per try: median {statistics.median(seconds):.1f}, {len(seconds)} tries")


def cmd_probe(args) -> None:
    """Ask the dialect probe with one variant; print the failed tries; save the answers."""
    questions = json.loads(PROBE.read_text(encoding="utf-8"))["questions"]
    settings = VARIANTS[args.variant]
    wrong_dialect(args.variant)
    client = make_client(args.server, args.fresh)
    records, reached, worked = [], Counter(), Counter()
    with reader_connect() as conn:
        schema = read_schema(conn)
        for q in questions:
            answer = ask(q["question"], client, schema=schema, conn=conn, limit=LIMIT, **settings)
            print(f"{q['id']}  tries {len(answer.attempts)}  ran: {answer.ok}  {q['question']}")
            for n, a in enumerate(answer.attempts, start=1):
                reached[n] += 1
                worked[n] += a.ok
                if not a.ok:
                    print(f"    try {n} {a.stopped_by}: {a.error}\n      {a.sql or a.reply}")
            print(f"    final: {answer.sql}")
            records.append(
                {
                    "id": q["id"],
                    "question": q["question"],
                    "ran": answer.ok,
                    "sql": answer.sql,
                    "attempts": [
                        {"sql": a.sql, "error": a.error, "stopped_by": a.stopped_by}
                        for a in answer.attempts
                    ],
                }
            )
    RUNS.mkdir(exist_ok=True)
    out = RUNS / f"probe-{args.variant}.json"
    out.write_text(json.dumps(records, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    ran = sum(r["ran"] for r in records)
    print(f"\nprobe {args.variant}: {ran} of {len(records)} ran in the end;", end=" ")
    print(", ".join(f"try {n}: {worked[n]} of {reached[n]} ran" for n in sorted(reached)))


def cmd_show(args) -> None:
    """Print the saved answers of a variant (or one of them) with every try."""
    records = json.loads((RUNS / f"{args.variant}.json").read_text(encoding="utf-8"))
    for r in records:
        if args.id and r["id"] != args.id:
            continue
        print(f"{r['id']}  {r['question']}  ->  auto right: {r['auto_right']}")
        for n, a in enumerate(r["attempts"], start=1):
            print(f"  try {n} ({a['model_seconds']} s): {a['stopped_by'] or 'ran'} {a['error']}")
            print("    " + (a["sql"] or a["reply"]).replace("\n", "\n    "))
        print(f"  rows: {r['rows']}  sql_hash: {sql_hash(r['sql'])}\n")


def cmd_report(args) -> None:
    """Print the counts of every saved variant."""
    readings = load_readings()
    for variant in VARIANTS:
        path = RUNS / f"{variant}.json"
        if path.exists():
            summarize(variant, json.loads(path.read_text(encoding="utf-8")), readings)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("reference", help="print the right answers")
    run = commands.add_parser("run", help="ask every question with one variant")
    run.add_argument("--variant", choices=list(VARIANTS), default="v1")
    run.add_argument("--server", default=DEFAULT_SERVER)
    run.add_argument("--fresh", action="store_true", help="ask again, ignore the cache")
    show = commands.add_parser("show", help="print saved answers")
    show.add_argument("variant", choices=list(VARIANTS))
    show.add_argument("id", nargs="?")
    commands.add_parser("report", help="the counts of every saved variant")
    probe = commands.add_parser("probe", help="questions that tempt another dialect")
    probe.add_argument("--variant", choices=list(VARIANTS), default="plain")
    probe.add_argument("--server", default=DEFAULT_SERVER)
    probe.add_argument("--fresh", action="store_true", help="ask again, ignore the cache")
    args = parser.parse_args()
    commands_by_name = {
        "reference": cmd_reference,
        "run": cmd_run,
        "show": cmd_show,
        "report": cmd_report,
        "probe": cmd_probe,
    }
    commands_by_name[args.command](args)


if __name__ == "__main__":
    main()
