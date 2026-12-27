"""Where the SQL goes wrong: count the failed exam questions by kind, look at slices, and see
which failures a fix rescued and which questions it broke.

How to run it, from the project folder (~/orbit). Every command only reads files: the sorting
by hand in evals/sql_failures.json and the exam's reports in evals/reports/ (the command
`errors` also reads the query library):

    uv run python labs/112-where-the-sql-goes-wrong/failure_kinds.py check
    uv run python labs/112-where-the-sql-goes-wrong/failure_kinds.py kinds
    uv run python labs/112-where-the-sql-goes-wrong/failure_kinds.py slices
    uv run python labs/112-where-the-sql-goes-wrong/failure_kinds.py errors
    uv run python labs/112-where-the-sql-goes-wrong/failure_kinds.py agree labs/112-where-the-sql-goes-wrong/second_rater.json
    uv run python labs/112-where-the-sql-goes-wrong/failure_kinds.py fix shots-embed-3 shots-embed-3-hints
    uv run python labs/112-where-the-sql-goes-wrong/failure_kinds.py cost shots-embed-3 shots-embed-3-hints

The runs behind the page's numbers (each writes evals/reports/sql-exam-<name>.json; they need
the model server, the database and the reader account, see the page):

    # the candidates, on the development questions (the examples half)
    uv run python -m orbit.evals.sql_exam run --name dev-shots-embed-3-rules --variant shots-embed-3-rules --half examples
    uv run python -m orbit.evals.sql_exam run --name dev-shots-embed-3-hints --variant shots-embed-3-hints --half examples
    uv run python -m orbit.evals.sql_exam run --name dev-shots-embed-3-hints-5 --variant shots-embed-3-hints-5 --half examples
    uv run python labs/112-where-the-sql-goes-wrong/thinking_lab.py --name dev-shots-embed-3-thinking --only <the 9 names>
    # the chosen fix, on the exam, once
    uv run python -m orbit.evals.sql_exam run --name shots-embed-3-hints --variant shots-embed-3-hints

What this script does:
    1. CHECK. Every failed question of the two reports of the product (the exam and the
       examples half) has exactly one entry in the sorting file, no passed question has
       one, and every kind is one of the ten written kinds.
    2. KINDS. For each kind: how many failures have it as their primary kind (the first in
       the written order), how many have it at all, and how many have it ALONE (only those
       are fully rescued by a perfect fix of that kind).
    3. SLICES. The exam questions cut into groups (by folder, by question length, by the
       tables the verified query reads, by how many steps it has), with the pass rate and
       the most common primary kind of each group.
    4. ERRORS. For the questions where no query ran: the error of every try, how many tries
       repeated the error before, and which rule of orbit.text_to_sql.repair would give a
       hint for it.
    5. AGREE. Our primary kinds against a second rater's, with the share of agreement and
       Cohen's kappa (agreement corrected for chance).
    6. FIX and COST. Two reports of the same half: the questions that flipped, with the kinds
       of the questions a fix rescued and of those it broke, the sign test, and the cost in
       prompt tokens and model seconds.

Words used below:
    kind            one class of mistake, with a written rule (evals/sql_failures.json)
    primary kind    the first kind in the written order that a failure has
    error taxonomy  the list of kinds with their rules
    slice           a group of questions that share a property (the same folder, short
                    questions, questions about events), compared with the rest
    sign test       counts the questions that got better and worse, and asks how likely such
                    a split would be if the two versions were equally good
    Cohen's kappa   agreement between two raters, corrected for the agreement they would
                    reach by chance: 1 = always the same, 0 = no better than chance
"""

import argparse
import json
import statistics
import sys
from collections import Counter
from pathlib import Path

from orbit.evals.sql_exam import load_report, sign_test_p

ROOT = Path(__file__).resolve().parents[2]
FAILURES = ROOT / "evals" / "sql_failures.json"  # the sorting by hand
EXAM, DEV = "shots-embed-3", "dev-shots-embed-3"  # the product's two reports


def load_failures() -> dict:
    """The sorting file, with each entry's primary kind added (the first kind in the order)."""
    data = json.loads(FAILURES.read_text(encoding="utf-8"))
    order = data["order"]
    for entry in data["entries"]:
        entry["primary"] = min(entry["kinds"], key=order.index)
    return data


def entries_of(data: dict, report: str) -> dict[str, dict]:
    """The sorted failures of one report, by question name."""
    return {e["name"]: e for e in data["entries"] if e["report"] == report}


def cmd_check(args) -> None:
    """Step 1: the sorting file covers exactly the failures of the two reports."""
    data, problems = load_failures(), []
    for report in (EXAM, DEV):
        failed = {r["name"] for r in load_report(report)["rows"] if not r["strict"]}
        sorted_ = entries_of(data, report)
        problems += [f"{report}: {n} failed but is not sorted" for n in failed - set(sorted_)]
        problems += [f"{report}: {n} is sorted but passed" for n in set(sorted_) - failed]
        for name, entry in sorted_.items():
            unknown = [k for k in entry["kinds"] if k not in data["kinds"]]
            if unknown:
                problems.append(f"{report}: {name} has unknown kinds {unknown}")
        print(f"{report}: {len(failed)} failures, {len(sorted_)} sorted")
    print("\n".join(problems) if problems else "ok: every failure sorted once, every kind known")
    if problems:
        sys.exit(1)


def kind_table(data: dict, report: str) -> list[tuple[str, int, int, int]]:
    """For each kind of one report: (kind, primary, any, alone)."""
    entries = list(entries_of(data, report).values())
    primary = Counter(e["primary"] for e in entries)
    anywhere = Counter(k for e in entries for k in e["kinds"])
    alone = Counter(e["kinds"][0] for e in entries if len(e["kinds"]) == 1)
    rows = [(k, primary[k], anywhere[k], alone[k]) for k in data["order"]]
    return sorted(rows, key=lambda r: (-r[1], -r[2], data["order"].index(r[0])))


def cmd_kinds(args) -> None:
    """Step 2: the kinds, counted three ways, for the exam and for the examples half."""
    data = load_failures()
    for report, title in ((EXAM, "EXAM (44 questions)"), (DEV, "EXAMPLES HALF (43 questions)")):
        n = len(entries_of(data, report))
        print(f"\n{title}: {n} failures")
        print(f"{'kind':<16}{'primary':>8}{'any':>6}{'alone':>7}")
        for kind, primary, anywhere, alone in kind_table(data, report):
            print(f"{kind:<16}{primary:>8}{anywhere:>6}{alone:>7}")
    dev = entries_of(data, DEV)
    exam = entries_of(data, EXAM)
    for name, group in (("exam", exam), ("examples half", dev)):
        many = sum(len(e["kinds"]) > 1 for e in group.values())
        print(f"\n{name}: {many} of {len(group)} failures have more than one kind")


def tables_of(sql: str) -> set[str]:
    """The shop's tables a query reads, by sqlglot (CTE names left out)."""
    import sqlglot
    from sqlglot import exp

    tree = sqlglot.parse_one(sql, read="postgres")
    ctes = {c.alias_or_name.lower() for c in tree.find_all(exp.CTE)}
    return {t.name.lower() for t in tree.find_all(exp.Table) if t.name.lower() not in ctes}


def steps_of(sql: str) -> int:
    """How many steps a query has: its CTEs plus the final SELECT."""
    import sqlglot
    from sqlglot import exp

    return 1 + len(list(sqlglot.parse_one(sql, read="postgres").find_all(exp.CTE)))


def slice_line(label: str, rows: list[dict], failures: dict[str, dict]) -> str:
    """One line of the slice table: passes of n, the share, the most common primary kind."""
    passed = sum(r["strict"] for r in rows)
    kinds = Counter(failures[r["name"]]["primary"] for r in rows if r["name"] in failures)
    top = ", ".join(f"{k} {c}" for k, c in kinds.most_common(2)) or "-"
    share = passed / len(rows) if rows else 0
    return f"  {label:<50}{passed:>3}/{len(rows):<3} {share:>5.0%}   {top}"


def cmd_slices(args) -> None:
    """Step 3: the exam questions in slices, with pass rate and the top primary kinds."""
    data = load_failures()
    report = args.report or EXAM
    rows = load_report(report)["rows"]
    failures = entries_of(data, report if report in (EXAM, DEV) else EXAM)
    print(f"{report}: slices (passed/questions, share, the two most common primary kinds)")
    print("\nBy folder (one page of 'Questions in SQL', one pattern):")
    for folder in sorted({r["folder"] for r in rows}):
        print(slice_line(folder, [r for r in rows if r["folder"] == folder], failures))
    # Question length in words: the median cuts the questions into two halves.
    words = {r["name"]: len(r["question"].split()) for r in rows}
    middle = statistics.median(words.values())
    print(f"\nBy question length (median {middle:g} words):")
    print(slice_line(f"short (up to {middle:g} words)", [r for r in rows if words[r["name"]] <= middle], failures))  # fmt: skip
    print(slice_line(f"long (more than {middle:g} words)", [r for r in rows if words[r["name"]] > middle], failures))  # fmt: skip
    # The tables the verified query reads: the made-up tables, or only the Olist tables.
    tabs = {r["name"]: tables_of(r["verified_sql"]) for r in rows}
    made_up = {"events", "customer_contacts"}
    print("\nBy the tables the verified query reads:")
    print(slice_line("events (made-up visits)", [r for r in rows if "events" in tabs[r["name"]]], failures))  # fmt: skip
    print(slice_line("customer_contacts (made-up contacts)", [r for r in rows if "customer_contacts" in tabs[r["name"]]], failures))  # fmt: skip
    print(slice_line("only Olist tables", [r for r in rows if not tabs[r["name"]] & made_up], failures))  # fmt: skip
    print(slice_line("one table", [r for r in rows if len(tabs[r["name"]]) == 1], failures))
    print(slice_line("two or more tables", [r for r in rows if len(tabs[r["name"]]) >= 2], failures))  # fmt: skip
    steps = {r["name"]: steps_of(r["verified_sql"]) for r in rows}
    print("\nBy the steps of the verified query (CTEs + the final SELECT):")
    for low, high, label in ((1, 1, "1 step"), (2, 2, "2 steps"), (3, 99, "3 or more steps")):
        group = [r for r in rows if low <= steps[r["name"]] <= high]
        print(slice_line(label, group, failures))


def cmd_errors(args) -> None:
    """Step 4: the errors of the questions where no query ran, and the hint rule of each."""
    from orbit.text_to_sql.repair import rule_name

    report = load_report(args.report or EXAM)
    stuck = [r for r in report["rows"] if not r["ran"]]
    print(f"{report['name']}: {len(stuck)} questions where no query ran")
    repeats, tries, rules = 0, 0, Counter()
    for r in stuck:
        print(f"\n{r['name']} ({r['tries']} tries)")
        previous = None
        for error in r["errors"]:
            same = previous is not None and error == previous
            repeats += same
            tries += 1
            # The generated SQL kept in the report is the last try's: good enough to find
            # which rule the error belongs to (the rules look mostly at the error).
            rule = rule_name(r["sql"], error) or "(no rule)"
            rules[rule] += 1
            print(f"  {'same as before' if same else 'new':<15} [{rule}] {error[:90]}")
            previous = error
    print(f"\n{repeats} of {tries} errors repeated the error of the try before")
    print("hint rule per error: " + ", ".join(f"{k} {v}" for k, v in rules.most_common()))


def cohen_kappa(a: list[str], b: list[str]) -> tuple[float, float, float]:
    """Agreement of two raters on the same items.

    In:  the two lists of labels, item by item.
    Out: (observed agreement p_o, chance agreement p_e, kappa).
    p_o = the share of items with the same label. p_e = the agreement expected by chance if
    each rater kept their own label frequencies: the sum over labels of (share of rater A
    with that label) x (share of rater B with it). kappa = (p_o - p_e) / (1 - p_e).
    """
    n = len(a)
    p_o = sum(x == y for x, y in zip(a, b, strict=True)) / n
    ca, cb = Counter(a), Counter(b)
    p_e = sum(ca[k] / n * cb[k] / n for k in set(a) | set(b))
    return p_o, p_e, (p_o - p_e) / (1 - p_e) if p_e < 1 else 1.0


def cmd_agree(args) -> None:
    """Step 5: our primary kinds against a second rater's, on the exam's failures."""
    data = load_failures()
    ours = entries_of(data, EXAM)
    theirs = json.loads(Path(args.file).read_text(encoding="utf-8"))
    # Compare the failures the other file sorted (all 34, or a few of your own); a file
    # without "primary" gets it from its kinds, by the same written order.
    names = sorted(n for n in ours if n in theirs)
    if not names:
        sys.exit("the file sorts none of the exam's failures")
    if len(names) < len(ours):
        print(f"the file sorts {len(names)} of the {len(ours)} failures; comparing those")
    for n in names:
        theirs[n].setdefault("primary", min(theirs[n]["kinds"], key=data["order"].index))
    a = [ours[n]["primary"] for n in names]
    b = [theirs[n]["primary"] for n in names]
    p_o, p_e, kappa = cohen_kappa(a, b)
    print(f"{len(names)} failures; primary kind the same for {sum(x == y for x, y in zip(a, b, strict=True))}")  # fmt: skip
    print(f"observed agreement {p_o:.2f}, chance agreement {p_e:.2f}, Cohen's kappa {kappa:.2f}")
    # The full lists of kinds: how many kinds both raters gave, against all kinds either gave.
    both = sum(len(set(ours[n]["kinds"]) & set(theirs[n]["kinds"])) for n in names)
    either = sum(len(set(ours[n]["kinds"]) | set(theirs[n]["kinds"])) for n in names)
    print(f"all kinds: {both} given by both of {either} given by either ({both / either:.0%})")
    print("\ndisagreements (ours -> theirs):")
    for n, x, y in zip(names, a, b, strict=True):
        if x != y:
            print(f"  {n:<44} {x} -> {y}")


def cmd_fix(args) -> None:
    """Step 6: what a fix rescued and what it broke, by the kinds of the questions."""
    data = load_failures()
    a, b = load_report(args.a), load_report(args.b)
    half_a = a["version"]["split"].get("half", "exam")
    if half_a != b["version"]["split"].get("half", "exam"):
        sys.exit("the two reports asked different halves")
    failures = entries_of(data, EXAM if half_a == "exam" else DEV)
    rb = {r["name"]: r for r in b["rows"]}
    # Only the questions both reports asked: a run with --only asked fewer (thinking_lab.py).
    ra = {r["name"]: r for r in a["rows"] if r["name"] in rb}
    better = sorted(n for n in ra if rb[n]["strict"] and not ra[n]["strict"])
    worse = sorted(n for n in ra if ra[n]["strict"] and not rb[n]["strict"])
    ran_a = sum(r["ran"] for r in ra.values())
    ran_b = sum(r["ran"] for r in rb.values())
    right_a = sum(r["strict"] for r in ra.values())
    right_b = sum(r["strict"] for r in rb.values())
    print(f"A = {a['name']}, B = {b['name']}")
    print(f"strict {right_a} -> {right_b} of {len(ra)}; a query ran {ran_a} -> {ran_b}")
    print(f"better {len(better)}, worse {len(worse)}, sign test p = {sign_test_p(len(better), len(worse)):.3f}")  # fmt: skip
    for n in better:
        kinds = failures.get(n, {}).get("kinds", ["?"])
        print(f"  rescued  {n:<44} was: {', '.join(kinds)}")
    for n in worse:
        print(f"  broken   {n:<44} now: {rb[n]['reason'][:60]}")
    # Of the questions sorted as sql-rule, how many run now, and how many are right.
    stuck = [n for n, e in failures.items() if e["primary"] == "sql-rule" and n in rb]
    runs = [n for n in stuck if rb[n]["ran"]]
    right = [n for n in stuck if rb[n]["strict"]]
    print(f"\nprimary kind sql-rule: {len(stuck)} questions; a query runs now for {len(runs)}, "
          f"right for {len(right)}")  # fmt: skip
    for n in stuck:
        mark = "PASS" if rb[n]["strict"] else ("ran " if rb[n]["ran"] else "stuck")
        print(f"  {mark:<6}{n:<44} {rb[n]['reason'][:60]}")
    lost = [n for n in ra if ra[n]["ran"] and not rb[n]["ran"]]
    if lost:
        print(f"ran in A, not in B: {', '.join(lost)}")


def cmd_cost(args) -> None:
    """Step 6: the cost of a fix, in model calls, prompt tokens and model seconds."""
    for name in (args.a, args.b):
        r = load_report(name)
        model = r["cost"]["model"]
        calls = model["calls"] or 1
        seconds = statistics.median(x["model_seconds"] for x in r["rows"])
        tries = Counter(x["tries"] for x in r["rows"])
        print(f"{name:<34} calls {model['calls']:>3}  prompt tokens per call {model['tokens_in'] / calls:>6.0f}  "
              f"written per call {model['tokens_out'] / calls:>4.0f}  model s per question (median) {seconds:>5.1f}  "
              f"tries {dict(sorted(tries.items()))}")  # fmt: skip


def main() -> None:
    """Read the command line and run the chosen command."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("check", help="the sorting covers exactly the failures")
    sub.add_parser("kinds", help="the kinds, counted three ways")
    slices = sub.add_parser("slices", help="the exam in slices")
    slices.add_argument("--report", default=None, help="a report name (default: the product's)")
    errors = sub.add_parser("errors", help="the errors where no query ran")
    errors.add_argument("--report", default=None, help="a report name (default: the product's)")
    agree = sub.add_parser("agree", help="our primary kinds against a second rater's")
    agree.add_argument("file", help="the second rater's JSON")
    for name in ("fix", "cost"):
        p = sub.add_parser(name, help="two reports of the same half")
        p.add_argument("a")
        p.add_argument("b")
    args = parser.parse_args()
    commands = {"check": cmd_check, "kinds": cmd_kinds, "slices": cmd_slices, "errors": cmd_errors,
                "agree": cmd_agree, "fix": cmd_fix, "cost": cmd_cost}  # fmt: skip
    commands[args.command](args)


if __name__ == "__main__":
    main()
