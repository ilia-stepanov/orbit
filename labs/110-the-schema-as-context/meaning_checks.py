"""Meaning checks: did a layer of the schema description fix the mistakes it was written for?

The exam ('An exam made of your own queries') scores a whole answer: right or wrong. On a hard
exam, a query can use the right definition of revenue and still fail for a window function.
This script reads the exam reports and counts, in the generated SQL, the meaning mistakes that
'The schema as context' wrote its data dictionary against. It also prints the ablation table
of the page: score, queries that ran, tokens per request, model seconds.

How to run it, from the project folder (~/orbit), after the exam runs of the page:

    uv run python labs/110-the-schema-as-context/meaning_checks.py table v1 ctx-descriptions ...
    uv run python labs/110-the-schema-as-context/meaning_checks.py checks v1 ctx-full ...

What this script does:
    1. It reads each report evals/reports/sql-exam-<name>.json (written by `sql_exam run`).
    2. `table`: one row per report: strict and lenient score, queries that ran, tries, the
       prompt tokens per request (counted by the model server, chat template and repair turns
       included), the tokens written per request, and the median model seconds per question.
    3. `checks`: per report, over the final generated SQL of each question:
         revenue      questions whose text says "revenue": how many summed payment_value,
                      how many added freight_value, how many used price alone
         shop clock   questions whose verified SQL reads events: how many generated queries
                      used the shop's clock ('America/Sao_Paulo')
         values       quoted values compared with event_type, device, channel, order_status
                      or payment_type that are not in the data dictionary's value lists
         people       questions about "people" or a "person": how many queries used
                      customer_unique_id or visitor_id
         zero rows    queries that ran and returned 0 rows
         cut off      replies cut at the 600-token limit (any try)
       These are text checks on SQL, not proofs: they count what a query uses, not whether
       it is right. The exam's score stays the measure.

Words used below:
    report      the JSON file one exam run writes: every question, its SQL, its verdict
    ablation    measuring a system with one part added or taken away at a time
    value list  every value of a short-list column, from the data dictionary
"""

import argparse
import json
import re
import statistics
from pathlib import Path

from orbit.text_to_sql.schema_context import load_dictionary

REPORTS = Path(__file__).resolve().parents[2] / "evals" / "reports"
CHECKED_COLUMNS = ("event_type", "device", "channel", "order_status", "payment_type")


def load(name: str) -> dict:
    """One report by its name ("ctx-full" -> evals/reports/sql-exam-ctx-full.json)."""
    return json.loads((REPORTS / f"sql-exam-{name}.json").read_text(encoding="utf-8"))


def table_row(name: str) -> str:
    """One line of the ablation table, as a Markdown row."""
    report = load(name)
    s, cost = report["scores"], report["cost"]["model"]
    calls = max(cost["calls"], 1)
    model_median = statistics.median(r["model_seconds"] for r in report["rows"])
    return (
        f"| {name} | {s['strict']['k']}/{s['strict']['n']} | {s['lenient']['k']}/{s['lenient']['n']} "
        f"| {s['ran']['k']}/{s['ran']['n']} | {cost['calls']} | {cost['tokens_in'] / calls:,.0f} "
        f"| {cost['tokens_out'] / calls:,.0f} | {model_median:.1f} |"
    )


def known_values() -> set[str]:
    """Every value of the dictionary's lists for the checked columns, in small letters."""
    values = set()
    for table in load_dictionary().tables.values():
        for column in table.columns.values():
            if column.name in CHECKED_COLUMNS and column.values:
                values |= {str(v).lower() for v in column.values}
    return values


def compared_values(sql: str) -> list[str]:
    """The quoted values a query compares with one of the checked columns.

    Finds `column = 'x'`, `column <> 'x'` and `column IN ('x', 'y')`, with or without a table
    alias in front (e.event_type). A text check: good enough to count invented values.
    """
    found = []
    names = "|".join(CHECKED_COLUMNS)
    for match in re.finditer(rf"(?:{names})\s*(?:=|<>|!=)\s*'([^']*)'", sql, re.IGNORECASE):
        found.append(match.group(1))
    for match in re.finditer(rf"(?:{names})\s+IN\s*\(([^)]*)\)", sql, re.IGNORECASE):
        found += re.findall(r"'([^']*)'", match.group(1))
    return found


def checks(name: str, known: set[str]) -> dict:
    """The meaning checks of one report (see the top of the file)."""
    rows = load(name)["rows"]
    out = {"name": name}
    revenue = [r for r in rows if "revenue" in r["question"].lower()]
    sql = {r["name"]: (r["sql"] or "").lower() for r in rows}
    out["revenue"] = len(revenue)
    out["payment_value"] = sum("payment_value" in sql[r["name"]] for r in revenue)
    out["freight"] = sum("freight_value" in sql[r["name"]] for r in revenue)
    out["price_only"] = sum(
        "price" in sql[r["name"]]
        and "payment_value" not in sql[r["name"]]
        and "freight_value" not in sql[r["name"]]
        for r in revenue
    )
    on_events = [r for r in rows if re.search(r"\bevents\b", r["verified_sql"].lower())]
    out["events"] = len(on_events)
    out["shop_clock"] = sum("america/sao_paulo" in sql[r["name"]] for r in on_events)
    invented = sorted(
        {v for r in rows for v in compared_values(r["sql"] or "") if v.lower() not in known}
    )
    out["invented"] = invented
    people = [r for r in rows if re.search(r"\b(people|person)\b", r["question"].lower())]
    out["people"] = len(people)
    out["person_column"] = sum(
        "customer_unique_id" in sql[r["name"]] or "visitor_id" in sql[r["name"]] for r in people
    )
    out["zero_rows"] = sum(r["ran"] and r["rows"] == 0 for r in rows)
    out["cut_off"] = sum(any("cut off" in e for e in r["errors"]) for r in rows)
    return out


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("command", choices=["table", "checks"])
    parser.add_argument("names", nargs="+", help="report names, such as v1 ctx-full")
    args = parser.parse_args()
    if args.command == "table":
        print("| Report | Strict | Lenient | Ran | Calls | Prompt tokens per call "
              "| Tokens written per call | Model s per question (median) |")  # fmt: skip
        print("|---|---|---|---|---|---|---|---|")
        for name in args.names:
            print(table_row(name))
        return
    known = known_values()
    print("| Report | Revenue: payment_value / freight / price only | Shop clock on events "
          "| People: person column | Zero rows | Cut off | Invented values |")  # fmt: skip
    print("|---|---|---|---|---|---|---|")
    for name in args.names:
        c = checks(name, known)
        print(
            f"| {name} | {c['payment_value']} / {c['freight']} / {c['price_only']} of {c['revenue']} "
            f"| {c['shop_clock']} of {c['events']} | {c['person_column']} of {c['people']} "
            f"| {c['zero_rows']} | {c['cut_off']} | {', '.join(c['invented']) or '-'} |"
        )


if __name__ == "__main__":
    main()
