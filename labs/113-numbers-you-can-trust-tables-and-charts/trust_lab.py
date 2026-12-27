"""The measurements of 'Numbers you can trust: tables and charts'.

How to run it, from the project folder (~/orbit), with the model server, the database and
the reader account of 'A safe SQL tool':

    uv run python labs/113-numbers-you-can-trust-tables-and-charts/trust_lab.py clarify
    uv run python labs/113-numbers-you-can-trust-tables-and-charts/trust_lab.py explain
    uv run python labs/113-numbers-you-can-trust-tables-and-charts/trust_lab.py answers
    uv run python labs/113-numbers-you-can-trust-tables-and-charts/trust_lab.py show c04
    uv run python labs/113-numbers-you-can-trust-tables-and-charts/trust_lab.py --fresh clarify
    # another server or database:
    POSTGRES_DB=orbit_p10 uv run python labs/113-.../trust_lab.py --server http://127.0.0.1:8106 clarify

What this script does:
    1. clarify: asks each of the 48 questions of clarify_questions.json (26 clear, 22 that a
       careful analyst would ask back about) in four modes of the clarifier: the rules
       alone, the model alone, the union of both, and the product's "both" (the model's
       "no measure" left to the rules). It counts, for each mode, the unclear questions it
       caught and the clear questions it asked about anyway (false alarms), by kind.
       --set confirm asks the 16 questions written after that first run instead.
    2. explain: takes the 43 questions of the library's examples half (never the exam),
       runs their VERIFIED queries through the safe tool, and lets the model explain each
       result twice: with the facts computed by code (the product) and with the table
       only. Code then checks every number of every explanation. It counts how often a
       number was found in nothing code knows, and prints those sentences to read.
    3. answers: runs the whole answer (clarify, SQL, checks, explanation, chart) on the 48
       questions, and counts what the user would have seen.
    4. show: prints the whole answer to one question of the file, by its id.
    Every model reply is kept in the reply cache of 'Text-to-SQL, version one', so a second
    run takes seconds (--fresh, before the command, asks the model again). The results go into
    results-<command>.json next to this file.

Words used below:
    clarifier     the part of the assistant that decides whether to ask a question back
    false alarm   a question back about a question that was clear
    caught        an unclear question the clarifier asked back about
    examples half the half of the question library kept out of the exam ('An exam made of
                  your own queries'); its verified queries give real results to explain
    median        the middle value of a sorted list (half are above it, half below)
"""

import argparse
import json
import statistics
import sys
import time
from collections import Counter
from pathlib import Path

from orbit.text_to_sql import answer as A
from orbit.text_to_sql import generate
from orbit.text_to_sql import schema_context as sc
from orbit.text_to_sql.safe_sql import reader_connect, run_sql

HERE = Path(__file__).parent
QUESTIONS = json.loads((HERE / "clarify_questions.json").read_text(encoding="utf-8"))
MODES = ("rules", "model", "union", "both")  # the modes of answer.clarify() that are compared
EXAM_LIMIT, EXAM_TIMEOUT_S = 20_000, 30.0  # the exam's limits: the longest answer has 10,063 rows


def save(name: str, data) -> None:
    """Write the results of a command to results-<name>.json."""
    path = HERE / f"results-{name}.json"
    path.write_text(json.dumps(data, indent=1, ensure_ascii=False, default=str) + "\n")
    print(f"\nsaved {path.relative_to(HERE.parent.parent)}")


def setup(server: str, fresh: bool = False):
    """The model client (with the reply cache), a reader connection, the product's context.

    fresh=True asks the model again even when the cache holds the reply (to time real calls).
    """
    client = generate.make_client(server, fresh=fresh)
    conn = reader_connect(connect_timeout=5)
    schema = generate.read_schema(conn)
    return client, conn, schema, A.product_context(schema)


def cmd_clarify(args) -> None:
    """Step 1: the three modes of the clarifier on the 48 questions."""
    client, conn, _, context = setup(args.server, args.fresh)
    rows = []
    for q in QUESTIONS[args.set]:
        row = {"id": q["id"], "question": q["question"], "label": q["label"], "kind": q["kind"]}
        for mode in MODES:
            started = time.perf_counter()
            c = A.clarify(q["question"], client, context, mode)
            row[mode] = {
                "ask": c.ask,
                "kind": c.kind,
                "source": c.source,
                "question": c.question,
                "model_seconds": round(c.model_seconds, 2),
                "seconds": round(time.perf_counter() - started, 3),
            }
        rows.append(row)
    conn.close()
    unclear = [r for r in rows if r["label"] == "ask"]
    clear = [r for r in rows if r["label"] == "clear"]
    print(f"{'mode':<6} {'caught':>8} {'false alarms':>13}   caught by kind")
    for mode in MODES:
        caught = sum(r[mode]["ask"] for r in unclear)
        alarms = sum(r[mode]["ask"] for r in clear)
        by_kind = Counter(r["kind"] for r in unclear if r[mode]["ask"])
        total = Counter(r["kind"] for r in unclear)
        kinds = ", ".join(f"{k} {by_kind[k]}/{n}" for k, n in total.items())
        print(f"{mode:<6} {caught:>5}/{len(unclear)} {alarms:>10}/{len(clear)}   {kinds}")
    model_s = [r["model"]["model_seconds"] for r in rows]
    print(
        f"\nmodel call: median {statistics.median(model_s):.2f} s"
        " (as long as the model took when it was really asked: the cache keeps that time)"
    )
    rule_s = [r["rules"]["seconds"] for r in rows]
    print(f"rules: median {statistics.median(rule_s) * 1000:.2f} ms")
    for mode in MODES:
        print(f"\n{mode}: misses and false alarms")
        for r in rows:
            wrong = r[mode]["ask"] != (r["label"] == "ask")
            if wrong:
                what = "FALSE ALARM" if r[mode]["ask"] else "missed"
                print(
                    f"  {r['id']} {what:<11} {r['question']}  -> {r[mode]['kind']} {r[mode]['question'][:90]}"
                )
    save("clarify" if args.set == "questions" else "clarify-confirm", rows)


def explain_one(question, result, facts, client, found):
    """One explanation and its number check: (text, NumberCheck, seconds)."""
    text, seconds = A.explain(question, result, facts, client, found)
    computed = A.compute_facts(result, A.column_kinds(result), question)  # what code knows
    allowed = A.allowed_values(result, computed, question, found)
    return text, A.check_numbers(text, allowed), seconds


def cmd_explain(args) -> None:
    """Step 2: explanations of verified results, with and without the facts."""
    from orbit.evals.sql_exam import halves

    _, examples, _ = halves()  # the examples half only: the exam's queries stay unseen
    client, conn, _, _ = setup(args.server, args.fresh)
    dictionary = sc.load_dictionary()
    rows = []
    for entry in examples:
        result = run_sql(entry.sql, timeout_s=EXAM_TIMEOUT_S, limit=EXAM_LIMIT, conn=conn)
        if not result.ok:
            print(f"  {entry.name}: {result.error}")
            continue
        kinds = A.column_kinds(result)
        found = A.provenance(result.sql, entry.question, dictionary)
        facts = A.compute_facts(result, kinds, entry.question)
        row = {"name": entry.name, "question": entry.question, "rows": result.row_count}
        row["facts"] = len(facts)
        row["checks"] = [c.text for c in A.sanity_checks(result, kinds, found, entry.question)]
        row["chart"] = A.chart_spec(result, kinds, entry.question).type
        for variant, given in (("facts", facts), ("table-only", [])):
            text, check, seconds = explain_one(entry.question, result, given, client, found)
            row[variant] = {
                "text": text,
                "checked": check.checked,
                "unknown": check.unknown,
                "removed": check.removed,
                "seconds": round(seconds, 2),
            }
        rows.append(row)
    conn.close()
    print(f"{len(rows)} verified results of the examples half\n")
    print(
        f"{'variant':<11} {'with an unknown number':>23} {'unknown / checked':>18} {'sentences removed':>18}"
    )
    for variant in ("facts", "table-only"):
        flagged = sum(bool(r[variant]["unknown"]) for r in rows)
        unknown = sum(len(r[variant]["unknown"]) for r in rows)
        checked = sum(r[variant]["checked"] for r in rows)
        removed = sum(len(r[variant]["removed"]) for r in rows)
        print(f"{variant:<11} {flagged:>20}/{len(rows)} {unknown:>10}/{checked:<7} {removed:>15}")
    seconds = [r["facts"]["seconds"] for r in rows]
    print(f"\nexplanation: median {statistics.median(seconds):.2f} s")
    print("charts:", dict(Counter(r["chart"] for r in rows)))
    print("results with a sanity warning:", sum(bool(r["checks"]) for r in rows))
    for variant in ("facts", "table-only"):
        print(f"\n{variant}: removed sentences")
        for r in rows:
            for sentence in r[variant]["removed"]:
                print(f"  {r['name']}: {sentence}   [unknown: {', '.join(r[variant]['unknown'])}]")
    save("explain", rows)


def cmd_answers(args) -> None:
    """Step 3: the whole answer on the 48 questions."""
    client, conn, schema, context = setup(args.server, args.fresh)
    rows = []
    for q in QUESTIONS["questions"]:
        done = A.answer(q["question"], client, conn=conn, schema=schema, context=context)
        result = done.result
        rows.append(
            {
                "id": q["id"],
                "label": q["label"],
                "question": q["question"],
                "status": done.status,
                "sql": done.sql,
                "rows": result.row_count if result else None,
                "checks": [f"{c.level}: {c.text}" for c in done.checks],
                "facts": len(done.facts),
                "chart": done.chart.type if done.chart else None,
                "explanation": done.explanation,
                "unknown": done.numbers.unknown if done.numbers else [],
                "removed": done.numbers.removed if done.numbers else [],
                "checked": done.numbers.checked if done.numbers else 0,
                "seconds": done.seconds,
            }
        )
        print(f"{q['id']} {done.status:<12} {q['question']}")
    conn.close()
    print()
    for label in ("clear", "ask"):
        group = [r for r in rows if r["label"] == label]
        print(f"{label}: {dict(Counter(r['status'] for r in group))}")
    answered = [r for r in rows if r["status"] in ("answered", "check first")]
    print("charts:", dict(Counter(r["chart"] for r in answered)))
    print("with a sanity check:", sum(bool(r["checks"]) for r in answered), "of", len(answered))
    explained = [r for r in rows if r["status"] == "answered"]
    print(
        "explanations with a removed sentence:",
        sum(bool(r["removed"]) for r in explained),
        "of",
        len(explained),
        "; numbers unknown / checked:",
        sum(len(r["unknown"]) for r in explained),
        "/",
        sum(r["checked"] for r in explained),
    )
    total = [sum(r["seconds"].values()) for r in answered]
    if total:
        print(f"model seconds per answered question: median {statistics.median(total):.1f}")
    for r in answered:
        for c in r["checks"]:
            print(f"  {r['id']} {c}")
        for sentence in r["removed"]:
            print(f"  {r['id']} removed: {sentence} [unknown: {', '.join(r['unknown'])}]")
    save("answers", rows)


def cmd_show(args) -> None:
    """Step 4: one answer, as the user sees it."""
    question = next((q["question"] for q in QUESTIONS["questions"] if q["id"] == args.id), args.id)
    client, conn, schema, context = setup(args.server, args.fresh)
    done = A.answer(question, client, conn=conn, schema=schema, context=context)
    conn.close()
    print(done.as_text())


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--server", default=generate.DEFAULT_SERVER, help="the model server")
    parser.add_argument("--fresh", action="store_true", help="ask the model again, no cache")
    commands = parser.add_subparsers(dest="command", required=True)
    clarify = commands.add_parser("clarify", help="the clarifier in four modes")
    clarify.add_argument(
        "--set", choices=["questions", "confirm"], default="questions", help="which questions"
    )
    commands.add_parser("explain", help="explanations of verified results")
    commands.add_parser("answers", help="the whole answer on the 48 questions")
    show = commands.add_parser("show", help="one answer")
    show.add_argument("id", help="an id of clarify_questions.json (c04, u03) or a question")
    args = parser.parse_args()
    {"clarify": cmd_clarify, "explain": cmd_explain, "answers": cmd_answers, "show": cmd_show}[
        args.command
    ](args)


if __name__ == "__main__":
    sys.exit(main())
