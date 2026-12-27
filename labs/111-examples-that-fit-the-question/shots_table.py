"""The numbers of 'Examples that fit the question': the exam table, the flips, and the siblings.

The exam runs of the page (`sql_exam run --variant shots-...`) write one report each. This
script reads them and prints what the page shows: the score of every way of choosing examples
next to the product without examples (ctx-no-samples), what each cost, which questions flipped,
and whether the questions that passed had a sibling (an example from their own folder) among
the chosen examples.

How to run it, from the project folder (~/orbit), after the exam runs (the commands are in
the practice of the page). "siblings" re-chooses the examples, so it needs the question
vectors (in data/text_to_sql/question-vectors.npz after the runs; without them the
embedding model is loaded, so put CUDA_VISIBLE_DEVICES=<a free card> in front):

    uv run python labs/111-examples-that-fit-the-question/shots_table.py table
    uv run python labs/111-examples-that-fit-the-question/shots_table.py siblings shots-embed-3
    uv run python labs/111-examples-that-fit-the-question/shots_table.py table --half examples

What this script does:
    1. `table`: one row per report: strict and lenient score, queries that ran, model calls,
       prompt tokens per call (counted by the model server: system prompt, examples, question
       and repair turns), tokens written per call, median model seconds per question, and the
       sign test against the report without examples (better / worse / p).
    2. `siblings`: for one examples report, every question with the folders of the examples
       its variant chose and its verdict; then the pass rate of questions whose best example
       is a sibling against those whose best example is not, and of questions whose best
       cosine is high against low (the questions "with no close example").

Words used below:
    report      the JSON file one exam run writes (evals/reports/sql-exam-<name>.json)
    sibling     an example from the same folder (the same page of 'Questions in SQL')
    sign test   counts the questions that got better and worse, and asks how likely such a
                split is if both versions were equally good (sql_exam.sign_test_p)
    cosine      how close two embeddings point, from -1 to 1 (1 = the same direction)
"""

import argparse
import statistics

from orbit.evals.sql_exam import SHOT_VARIANTS, load_report, sign_test_p
from orbit.text_to_sql import examples as ex

# The reports of the page, in the order of its table. The first is the product of 'The schema
# as context', without examples: every other row is compared with it.
EXAM_REPORTS = [
    "ctx-no-samples",
    "shots-fixed-3",
    "shots-random-3",
    "shots-words-3",
    "shots-embed-1",
    "shots-embed-3",
    "shots-embed-5",
    "shots-embed-3-no-siblings",
]
DEV_REPORTS = ["dev-ctx-no-samples", "dev-shots-embed-3", "dev-shots-embed-3-block"]


def flips(base: dict, other: dict) -> tuple[int, int]:
    """(better, worse): questions strict-right only in `other`, and only in `base`."""
    a = {r["name"]: r["strict"] for r in base["rows"]}
    b = {r["name"]: r["strict"] for r in other["rows"]}
    better = sum(b[n] and not a[n] for n in a if n in b)
    worse = sum(a[n] and not b[n] for n in a if n in b)
    return better, worse


def cmd_table(args) -> None:
    """Print the exam (or development) table as Markdown rows."""
    names = DEV_REPORTS if args.half == "examples" else EXAM_REPORTS
    base = load_report(names[0])
    print("| Variant | Strict | Lenient | Ran | Model calls | Prompt tokens per call | "
          "Tokens written per call | Model s per question (median) | vs no examples |")  # fmt: skip
    print("|---|---|---|---|---|---|---|---|---|")
    for name in names:
        try:
            report = load_report(name)
        except FileNotFoundError:
            print(f"| `{name}` | (no report yet) |")
            continue
        s, cost = report["scores"], report["cost"]["model"]
        calls = max(cost["calls"], 1)
        better, worse = flips(base, report)
        versus = "-" if name == names[0] else (
            f"+{better} / -{worse}, p = {sign_test_p(better, worse):.3f}"
        )  # fmt: skip
        print(
            f"| `{name}` | {s['strict']['k']}/{s['strict']['n']} | {s['lenient']['k']}/{s['lenient']['n']} "
            f"| {s['ran']['k']}/{s['ran']['n']} | {cost['calls']} | {cost['tokens_in'] / calls:,.0f} "
            f"| {cost['tokens_out'] / calls:,.0f} | {s['seconds']['model_median']} | {versus} |"
        )  # fmt: skip


def cmd_siblings(args) -> None:
    """For one examples report: the chosen folders per question, and pass rates by sibling
    and by best cosine."""
    report = load_report(args.report)
    strategy, k, _, siblings = SHOT_VARIANTS[report["version"]["variant"]["name"]]
    pool, exam = ex.load_pool_and_exam()
    by_name = {e.name: e for e in exam}
    groups = {"best example is a sibling": [], "best example is not a sibling": []}
    cosines = []
    for row in report["rows"]:
        q = by_name[row["name"]]
        chosen = ex.select(
            q.question, pool, strategy, k, exclude_folder=None if siblings else q.folder
        )
        best = chosen[0]
        key = (
            "best example is a sibling"
            if best.example.folder == q.folder
            else "best example is not a sibling"
        )
        groups[key].append(row["strict"])
        if strategy == "meaning":
            cosines.append((best.score, row["strict"], row["name"]))
        folders = " ".join(c.example.folder[:3] for c in chosen)
        mark = "PASS" if row["strict"] else "fail"
        print(f"{mark}  {q.folder[:3]}  {row['name']:<46} [{folders}]  best {best.score:.3f}")
    print()
    for key, passes in groups.items():
        print(f"{key:<30} {sum(passes)} of {len(passes)} passed")
    if cosines:
        middle = statistics.median(c for c, _, _ in cosines)
        high = [p for c, p, _ in cosines if c >= middle]
        low = [p for c, p, _ in cosines if c < middle]
        print(f"best cosine >= median {middle:.3f}: {sum(high)} of {len(high)} passed; "
              f"below it: {sum(low)} of {len(low)}")  # fmt: skip


def main() -> None:
    """Read the command line and run the chosen command."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="command", required=True)
    table = sub.add_parser("table", help="the exam table of the page")
    table.add_argument("--half", choices=["exam", "examples"], default="exam")
    sib = sub.add_parser("siblings", help="pass rates by sibling and by best cosine")
    sib.add_argument("report", help="an examples report, such as shots-embed-3")
    args = parser.parse_args()
    {"table": cmd_table, "siblings": cmd_siblings}[args.command](args)


if __name__ == "__main__":
    main()
