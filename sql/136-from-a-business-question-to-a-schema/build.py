"""Build the ads and experiment model from the questions, fill it, ask it, and review a bad one.

How to run it, from the project folder (~/orbit), with the database running:

    uv run python sql/136-from-a-business-question-to-a-schema/build.py          # look, keep nothing
    uv run python sql/136-from-a-business-question-to-a-schema/build.py --keep   # keep the tables

Without --keep, everything happens inside one transaction that is rolled back at the end
(ROLLBACK: the database forgets every change), so the database is left exactly as it was.
With --keep, the two schemas stay, for psql and for the .sql files of this folder. To undo:

    docker exec -it orbit-postgres psql -U orbit -d orbit -c "DROP SCHEMA modeling, modeling_bad CASCADE;"

The shop's own tables are never touched. It takes about 10 seconds.

What this script does:
    1. It makes up the feed, ads and experiment with world.py (always the same rows).
    2. It deletes the schemas modeling and modeling_bad if they exist, and creates the model:
       model.sql (dimensions, one fact table per business process, and the COMMENT ON texts
       that form the data dictionary).
    3. It fills the calendar, writes down the experiment (before its data, as a real team
       writes the plan before the start), and loads the made-up rows with COPY.
    4. It credits purchases to clicks (attribution.sql) for windows of 1, 7 and 28 days.
    5. It checks that the model holds what world.py made, table by table.
    6. It builds the badly designed schema from the good one (bad_schema.sql).
    7. It asks the questions: the advertisers' numbers (ads_metrics.sql), engagement
       (engagement.sql), the reconciliation with the billing (reconcile.sql), the experiment's
       readout the right way and three wrong ways (readout.sql), and the evidence for the
       schema review (bad_review.sql). Each answer is printed as a Markdown table.
    8. It runs the automatic schema review (orbit.star.review) on both schemas.
    9. It rolls back, or with --keep commits.

Words used below:
    schema       a named group of tables inside one database, like a drawer: modeling.dim_user
    COPY         PostgreSQL's fast way to load many rows at once
    transaction  a group of changes that are saved together (COMMIT) or forgotten together
                 (ROLLBACK)
    date key     the day as the whole number YYYYMMDD, such as 20261116
    lift         treatment / control - 1, in percent
"""

import argparse
import importlib.util
import sys
import time
from datetime import UTC
from pathlib import Path

FOLDER = Path(__file__).resolve().parent
MARKER = "-- query: "
QUERY_FILES = (
    "ads_metrics.sql",
    "engagement.sql",
    "reconcile.sql",
    "readout.sql",
    "bad_review.sql",
)


def load_world_module():
    """Import world.py from this folder (its name has hyphens, so a plain import cannot)."""
    spec = importlib.util.spec_from_file_location("world_136", FOLDER / "world.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules["world_136"] = module  # dataclasses need the module to be registered
    spec.loader.exec_module(module)
    return module


def read_named_queries(path: Path) -> dict[str, str]:
    """Read the queries marked with a line "-- query: name" from one SQL file.

    In:  the path of a .sql file. After each marker line, the query runs until the first line
         that ends with a semicolon.
    Out: a dictionary {name: query text}, the semicolon removed.
    """
    queries: dict[str, str] = {}
    name = None  # the name of the query being read, or None between queries
    lines: list[str] = []
    for line in path.read_text().splitlines():
        if line.startswith(MARKER):
            name, lines = line[len(MARKER) :].strip(), []
        elif name is not None:
            lines.append(line)
            if line.rstrip().endswith(";"):
                queries[name] = "\n".join(lines).rstrip().rstrip(";")
                name = None
    return queries


def date_key(moment) -> int:
    """The date key YYYYMMDD of a moment's day in UTC, such as 20261116."""
    day = moment.astimezone(UTC).date()
    return day.year * 10_000 + day.month * 100 + day.day


def markdown(cursor) -> str:
    """Write the rows of a finished query as a Markdown table (header from the column names)."""
    names = [c.name for c in cursor.description]
    rows = cursor.fetchall()
    lines = ["| " + " | ".join(names) + " |", "|" + "---|" * len(names)]
    for row in rows:
        lines.append("| " + " | ".join("" if v is None else str(v) for v in row) + " |")
    return "\n".join(lines)


def load(conn, w, world) -> None:
    """Fill the model's tables with the made-up rows (steps 3 and 4).

    In:  an open connection inside a transaction, the world module, and its World of rows.
    Out: nothing; the tables of modeling are filled and the credits are computed.
    """
    # The calendar: one row per day of the data, made by PostgreSQL's generate_series.
    conn.execute(
        """
        INSERT INTO modeling.dim_date
        SELECT to_char(d, 'YYYYMMDD')::int, d::date, extract(week FROM d), extract(isodow FROM d),
               extract(isodow FROM d) >= 6
        FROM generate_series(%s::date, %s::date - 1, interval '1 day') AS d
        """,
        (w.FIRST_DAY, w.END.date()),
    )
    # The experiment is written down first: what it tests, who enters, when, which numbers.
    conn.execute(
        "INSERT INTO modeling.dim_experiment VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)",
        (
            w.EXPERIMENT_ID,
            (
                "Showing the first ad at position 3 instead of 6 raises ad clicks per user, "
                "without making people scroll much less"
            ),
            "user",
            "every user who opens the feed during the experiment; assigned at that first session",
            "position 3 of the feed on screen (an ad in treatment, a post in control)",
            w.EXPERIMENT_START,
            w.END,
            "valid ad clicks per assigned user",
            "positions viewed per assigned user",
        ),
    )
    conn.execute(
        "INSERT INTO modeling.dim_variant VALUES (%s, 'control', %s, %s), (%s, 'treatment', %s, %s)",
        (
            w.EXPERIMENT_ID,
            100 - w.TREATMENT_SHARE,
            "first ad at position 6, then every 6 positions",
            w.EXPERIMENT_ID,
            w.TREATMENT_SHARE,
            "first ad at position 3, then every 6 positions",
        ),
    )
    # The made-up rows, table by table, with COPY. Facts get their date key on the way.
    tables = [
        ("dim_user", world.users),
        ("dim_advertiser", world.advertisers),
        ("dim_campaign", world.campaigns),
        ("dim_ad", world.ads),
        (
            "fact_feed_session (session_id, user_id, started_at, positions_viewed, date_key)",
            [(*r, date_key(r[2])) for r in world.sessions],
        ),
        (
            (
                "fact_ad_impression (impression_id, session_id, user_id, ad_id, shown_at, position,"
                " cost, date_key)"
            ),
            [(*r, date_key(r[4])) for r in world.impressions],
        ),
        (
            (
                "fact_ad_click (click_id, impression_id, user_id, ad_id, clicked_at, is_valid, cost,"
                " date_key)"
            ),
            [(*r, date_key(r[4])) for r in world.clicks],
        ),
        (
            "fact_conversion (conversion_id, user_id, advertiser_id, converted_at, value, date_key)",
            [(*r, date_key(r[3])) for r in world.conversions],
        ),
        ("fact_assignment", world.assignments),
        ("fact_exposure", world.exposures),
        ("source_billing_daily", world.billing),
    ]
    with conn.cursor() as cursor:
        for table, rows in tables:
            with cursor.copy(f"COPY modeling.{table} FROM STDIN") as copy:
                for row in rows:
                    copy.write_row(row)
    # Purchases credited to clicks, then fresh statistics for the planner.
    conn.execute((FOLDER / "attribution.sql").read_text())
    conn.execute(
        "ANALYZE modeling.fact_ad_impression, modeling.fact_ad_click, "
        "modeling.fact_feed_session, modeling.fact_conversion, "
        "modeling.fact_conversion_credit, modeling.fact_assignment, modeling.fact_exposure"
    )


def check(conn, world) -> None:
    """Check that every table holds as many rows as world.py made (step 5); stop if not."""
    expected = {
        "dim_user": len(world.users),
        "dim_campaign": len(world.campaigns),
        "dim_ad": len(world.ads),
        "fact_feed_session": len(world.sessions),
        "fact_ad_impression": len(world.impressions),
        "fact_ad_click": len(world.clicks),
        "fact_conversion": len(world.conversions),
        "fact_assignment": len(world.assignments),
        "fact_exposure": len(world.exposures),
        "source_billing_daily": len(world.billing),
    }
    for table, rows in expected.items():
        found = conn.execute(f"SELECT count(*) FROM modeling.{table}").fetchone()[0]
        if found != rows:
            raise SystemExit(f"modeling.{table}: {found} rows, expected {rows}")


def print_readout_lifts(conn, name: str, query: str) -> None:
    """Run one readout query and print it, with the lift of every metric under it."""
    cursor = conn.execute(query)
    names = [c.name for c in cursor.description]
    rows = {row[0]: row for row in cursor.fetchall()}
    control, treatment = rows["control"], rows["treatment"]
    print(f"\n#### {name}\n")
    print("| " + " | ".join(names) + " |\n|" + "---|" * len(names))
    for row in (control, treatment):
        print("| " + " | ".join(str(v) for v in row) + " |")
    lifts = [
        f"{n} {100 * (float(t) / float(c) - 1):+.1f}%"
        for n, c, t in zip(names[2:], control[2:], treatment[2:], strict=True)
    ]
    share = 100 * treatment[1] / (control[1] + treatment[1])
    print(f"\nlift: {', '.join(lifts)}; treatment share of users {share:.1f}%")


def main() -> None:
    """Build, fill, ask, review, and roll back (or commit with --keep)."""
    parser = argparse.ArgumentParser(description="Build the ads and experiment model of page 136.")
    parser.add_argument("--keep", action="store_true", help="commit, so the tables stay")
    args = parser.parse_args()

    from orbit.data.shop_db import connect
    from orbit.star import review

    started = time.perf_counter()
    w = load_world_module()
    world = w.make_world()
    print(
        f"made up the world in {time.perf_counter() - started:.1f} s; "
        f"impressions lost in the outage: {world.lost_impressions}"
    )

    with connect() as conn:
        # Step 2: start from nothing. CASCADE also deletes what depends on the tables.
        conn.execute("DROP SCHEMA IF EXISTS modeling_bad CASCADE")
        conn.execute("DROP SCHEMA IF EXISTS modeling CASCADE")
        conn.execute((FOLDER / "model.sql").read_text())
        load(conn, w, world)  # steps 3 and 4
        check(conn, world)  # step 5
        conn.execute((FOLDER / "bad_schema.sql").read_text())  # step 6
        print(f"built and filled in {time.perf_counter() - started:.1f} s\n")

        # Row counts of the model.
        names = [
            r[0]
            for r in conn.execute(
                "SELECT table_name FROM information_schema.tables "
                "WHERE table_schema = 'modeling' ORDER BY table_name"
            )
        ]
        counts = " UNION ALL ".join(
            f"SELECT '{n}' AS table_name, count(*) AS row_count FROM modeling.{n}" for n in names
        )
        print(markdown(conn.execute(f"SELECT * FROM ({counts}) AS c ORDER BY table_name")))

        # Step 7: the questions. Readouts get their lifts printed under them.
        conn.execute("SET search_path = modeling, public")
        for file in QUERY_FILES:
            print(f"\n=== {file} ===")
            for name, query in read_named_queries(FOLDER / file).items():
                if name.startswith("readout_"):
                    print_readout_lifts(conn, name, query)
                else:
                    print(f"\n#### {name}\n\n{markdown(conn.execute(query))}")

        # Step 8: the automatic review of both schemas.
        for schema in ("modeling", "modeling_bad"):
            findings = review.find_problems(review.read_schema(conn, schema))
            print(f"\n=== review of {schema} ===\n{review.format_findings(findings)}")

        # Step 9: keep or forget.
        if args.keep:
            conn.commit()
            print(
                "\nkept: the schemas modeling and modeling_bad stay (undo: DROP SCHEMA "
                "modeling, modeling_bad CASCADE;)"
            )
        else:
            conn.rollback()
            print("\nrolled back: the database is as it was")
    print(f"total {time.perf_counter() - started:.1f} s")


if __name__ == "__main__":
    main()
