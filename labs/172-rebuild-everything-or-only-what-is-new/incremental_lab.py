"""Lab of 'Rebuild everything or only what is new?': full rebuilds against incremental models.

How to run it, from the project folder (~/orbit), with the database running and the table
`events` made by `uv run python -m orbit.data.visits` ('Product metrics: active users,
retention, churn'):

    uv run python labs/172-rebuild-everything-or-only-what-is-new/incremental_lab.py all
    uv run python labs/172-rebuild-everything-or-only-what-is-new/incremental_lab.py all --nights 5

`all` runs the five parts below in order (19 nights by default; --nights 5 is a shorter try).
Each part can also be run on its own: setup, nights, refresh, materializations, shop.

The copy with ten times the history (--scale 10: 22.6 million arrivals, about 25 GB of disk;
it runs only one model of each kind, SCALED_DETAIL and SCALED_SUMMARY below):

    uv run python labs/172-rebuild-everything-or-only-what-is-new/incremental_lab.py setup --scale 10
    uv run python labs/172-rebuild-everything-or-only-what-is-new/incremental_lab.py nights --nights 5 --scale 10
    uv run python labs/172-rebuild-everything-or-only-what-is-new/incremental_lab.py refresh --scale 10

What the script does:
    1. setup: copies the visit events (public.events, 2,254,178 rows) into the schema lab172,
       gives every event the night it reaches the warehouse (loaded_at), with a fixed rule:
       94% the night after they happen, 4% one night late, 1.5% two nights late, 0.5% five
       nights late, and 0.3% are sent a second time one night after the first. Then it lands
       everything that arrived up to the night of 18 July 2018 and builds every nightly model
       of the lab's dbt project for the first time (a full build), and times it.
    2. nights: for each night from 19 July to 6 August 2018 it lands that night's rows, runs
       the nightly models with dbt (one at a time, so that they do not slow each other down),
       and checks every model against the full rebuild: rows missing, rows twice, days wrong.
    3. refresh: rebuilds the incremental models from zero (dbt's --full-refresh), times it,
       and checks that every model now equals the full rebuild row for row (EXCEPT ALL).
    4. materializations: builds the same SELECT as a view, a table and an ephemeral model,
       with a summary table on top of each, 5 times; then reads the view and the table with
       two questions, 7 times each; prints medians and sizes.
    5. shop: how long after its purchase an order of the shop still changes (its delivery),
       the number that decides whether the product's fact table could be incremental.

What it creates: the schemas lab172 (the events and their arrivals) and analytics_lab172 (what
dbt builds), and the folder data/labs/172-rebuild-everything-or-only-what-is-new/ (dbt's
compiled SQL and logs, and results.json with every number). It never changes the shop's tables
or the product's schemas. Undo:

    docker exec -it orbit-postgres psql -U orbit -d orbit -c "DROP SCHEMA lab172, analytics_lab172 CASCADE;"
    rm -r data/labs/172-rebuild-everything-or-only-what-is-new

Words used below:
    full rebuild      make the whole table again from all the data (dbt's table)
    incremental       keep the table and change only part of it each run (dbt's incremental)
    watermark         the newest value already in the table (newest event_time or loaded_at);
                      the next run takes the rows after it
    lookback window   take the rows of the last few days again, not only those after the
                      watermark, to catch rows that arrived late
    late-arriving     a row that reaches the warehouse after rows that happened later
    night             one run of the pipeline; night N lands at 03:00 (shop's clock) on day N
                      the events of day N-1, plus the late ones
    median            the middle value of several timings sorted by size; one slow run (the
                      server is shared) does not move it
    EXCEPT ALL        SQL: the rows of the first query missing from the second, counting copies
"""

import argparse
import json
import os
import statistics
import subprocess
import sys
import time
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

PROJECT = Path(__file__).resolve().parents[2]  # ~/orbit
LAB_PROJECT = Path(__file__).resolve().parent / "project"  # the lab's own dbt project
PROFILES = PROJECT / "warehouse"  # the product's profiles.yml (profile orbit)
OUT = PROJECT / "data" / "labs" / "172-rebuild-everything-or-only-what-is-new"  # git-ignored

SHOP_TZ = ZoneInfo("America/Sao_Paulo")  # the shop's clock
FIRST_NIGHT = date(2018, 7, 19)  # the first simulated night; earlier nights are the setup
LAST_NIGHT = date(2018, 8, 6)  # five nights after the last events of 31 July: all have landed
LOOKBACK_DAYS = 3  # the lookback window of the models with "lookback" in their name

# The models of the nightly runs: the detail tables (one row per event) and the summaries.
DETAIL = (
    "events_full",
    "events_append_by_event_time",
    "events_append_by_arrival",
    "events_merge_lookback",
    "events_merge_lookback_noindex",
    "events_delete_insert_lookback",
    "events_merge_by_arrival",
    "events_merge_by_arrival_fast",
    "events_microbatch",
)
SUMMARY = (
    "daily_full",
    "daily_delete_insert_lookback",
    "daily_by_arrival",
    "daily_by_arrival_fast",
)
# The few models that a scaled copy (--scale) runs: each kind once, to keep it short.
SCALED_DETAIL = (
    "events_full",
    "events_append_by_arrival",
    "events_merge_lookback",
    "events_merge_by_arrival",
    "events_merge_by_arrival_fast",
)
SCALED_SUMMARY = ("daily_full", "daily_by_arrival", "daily_by_arrival_fast")
SCHEMA = "analytics_lab172"  # where dbt builds (target schema analytics + "_lab172")

# Step 1. The events and the night each one arrives. The rule is fixed (no randomness): the
# last three digits of event_id × 7919 decide how late an event is, those of event_id × 104729
# whether it is sent twice. loaded_at is 03:00 on the shop's clock of the night it lands.
SETUP_SQL = """
DROP SCHEMA IF EXISTS lab172 CASCADE;
CREATE SCHEMA lab172;

CREATE TABLE lab172.events_all AS
WITH timed AS (
    SELECT e.*,
           (e.event_time AT TIME ZONE 'America/Sao_Paulo')::date AS shop_day,
           CASE WHEN (e.event_id * 7919) % 1000 < 940 THEN 0   -- 94.0%: on time
                WHEN (e.event_id * 7919) % 1000 < 980 THEN 1   --  4.0%: one night late
                WHEN (e.event_id * 7919) % 1000 < 995 THEN 2   --  1.5%: two nights late
                ELSE 5                                         --  0.5%: five nights late
           END AS nights_late
    FROM ({events}) AS e
),
first_arrival AS (
    SELECT t.*, false AS resent,
           ((shop_day + 1 + nights_late)::timestamp + interval '3 hours')
               AT TIME ZONE 'America/Sao_Paulo' AS loaded_at
    FROM timed AS t
)
SELECT * FROM first_arrival
UNION ALL   -- 0.3%: the same event sent again, one night after its first arrival
SELECT event_id, visitor_id, event_time, event_type, device, channel, state, product_id,
       order_id, shop_day, nights_late, true, loaded_at + interval '1 day'
FROM first_arrival
WHERE (event_id * 104729) % 1000 < 3;
"""

# What dbt reads: the rows that have arrived so far, with the columns of public.events plus
# loaded_at (not shop_day, nights_late and resent, which only this script knows). A separate
# statement, because it takes a value (%(first_load)s) and SETUP_SQL holds several statements.
FIRST_LANDING_SQL = """
CREATE TABLE lab172.events_landed AS
SELECT event_id, visitor_id, event_time, event_type, device, channel, state, product_id,
       order_id, loaded_at
FROM lab172.events_all
WHERE loaded_at <= %(first_load)s
"""

# Indexes a loader would create: dbt's filters look for rows by event_time and by loaded_at.
LANDED_INDEX_SQL = """
CREATE INDEX ON lab172.events_landed (event_time);
CREATE INDEX ON lab172.events_landed (loaded_at);
ANALYZE lab172.events_landed;
"""

LAND_SQL = """
INSERT INTO lab172.events_landed
SELECT event_id, visitor_id, event_time, event_type, device, channel, state, product_id,
       order_id, loaded_at
FROM lab172.events_all
WHERE loaded_at = %(load)s
"""


def load_moment(night: date) -> datetime:
    """The moment night N's rows land: 03:00 on the shop's clock of day N, as a UTC time."""
    return datetime(night.year, night.month, night.day, 3, tzinfo=SHOP_TZ).astimezone(UTC)


def connect():
    """A connection to the shop's database (POSTGRES_DB picks the database), autocommit on."""
    from orbit.data.shop_db import connect as shop_connect

    conn = shop_connect()
    conn.autocommit = True  # every statement is saved at once; no transaction left open
    return conn


def dbt(*args: str) -> tuple[float, dict]:
    """Run one dbt command on the lab's project and return its time and the models' results.

    In:  dbt's arguments, such as "run", "--select", "tag:nightly".
    Out: (seconds from start to finish, {model name: {"seconds": ..., "rows": ...}}), read
         from run_results.json, the file dbt writes after every run. "seconds" is dbt's time
         for that model alone, without dbt's start-up. A failed run stops the script.
    """
    target = OUT / "target"
    command = [
        str(Path(sys.executable).with_name("dbt")),  # dbt from the same environment as Python
        *args,
        "--project-dir",
        str(LAB_PROJECT),
        "--profiles-dir",
        str(PROFILES),
        "--target-path",  # compiled SQL and run_results.json go to data/, not into the repo
        str(target),
        "--log-path",
        str(OUT / "logs"),
    ]
    started = time.perf_counter()
    # check=False: a failure is handled below, with dbt's own message
    done = subprocess.run(
        command, check=False, cwd=PROJECT, env=os.environ, capture_output=True, text=True
    )
    seconds = time.perf_counter() - started
    if done.returncode != 0:
        sys.exit(f"dbt failed:\n{done.stdout[-3000:]}\n{done.stderr[-2000:]}")
    results = json.loads((target / "run_results.json").read_text())["results"]
    models = {
        r["unique_id"].split(".")[-1]: {
            "seconds": r["execution_time"],
            "rows": (r.get("adapter_response") or {}).get("rows_affected"),
        }
        for r in results
    }
    return seconds, models


def microbatch_window(night: date) -> list[str]:
    """dbt's flags that make the microbatch model build the days a run on night N would build.

    A microbatch model counts its batches back from the clock: a normal run at 06:00 UTC on
    day N builds day N and the `lookback` (3) days before it. Our data is from 2018 and the
    clock says today, so we give the same window by hand: from day N-3 to the load moment.
    """
    start = night - timedelta(days=LOOKBACK_DAYS)
    end = load_moment(night).replace(tzinfo=None)  # dbt reads these as UTC
    return ["--event-time-start", start.isoformat(), "--event-time-end", end.isoformat()]


def check(conn, name: str) -> dict:
    """Compare one model with its full rebuild (events_full or daily_full), fast enough for
    every night.

    Detail models: rows, rows of the truth whose event_id is missing, extra copies of an
    event_id. Summaries: rows of the truth that the model lacks (a day that is wrong or
    missing shows up here), with EXCEPT ALL.
    """
    if name.startswith("daily"):
        wrong = conn.execute(
            f"SELECT count(*) FROM (SELECT * FROM {SCHEMA}.daily_full "
            f"EXCEPT ALL SELECT * FROM {SCHEMA}.{name}) AS d"
        ).fetchone()[0]
        return {"wrong_rows": wrong}
    rows, ids = conn.execute(
        f"SELECT count(*), count(DISTINCT event_id) FROM {SCHEMA}.{name}"
    ).fetchone()
    missing = conn.execute(
        f"SELECT count(*) FROM {SCHEMA}.events_full AS f WHERE NOT EXISTS "
        f"(SELECT 1 FROM {SCHEMA}.{name} AS m WHERE m.event_id = f.event_id)"
    ).fetchone()[0]
    return {"rows": rows, "missing": missing, "twice": rows - ids}


def except_all(conn, name: str) -> tuple[int, int]:
    """Rows only in the full rebuild, rows only in the model: EXCEPT ALL both ways, all columns."""
    truth = "daily_full" if name.startswith("daily") else "events_full"
    a = conn.execute(
        f"SELECT count(*) FROM (SELECT * FROM {SCHEMA}.{truth} "
        f"EXCEPT ALL SELECT * FROM {SCHEMA}.{name}) AS d"
    ).fetchone()[0]
    b = conn.execute(
        f"SELECT count(*) FROM (SELECT * FROM {SCHEMA}.{name} "
        f"EXCEPT ALL SELECT * FROM {SCHEMA}.{truth}) AS d"
    ).fetchone()[0]
    return a, b


def save(part: str, data) -> None:
    """Add one part's numbers to data/labs/172-.../results.json."""
    path = OUT / "results.json"
    saved = json.loads(path.read_text()) if path.exists() else {}
    saved[part] = data
    path.write_text(json.dumps(saved, indent=1, default=str))


def chosen(scale: int) -> tuple[tuple[str, ...], tuple[str, ...]]:
    """The detail models and the summaries to run: all of them, or a few for a scaled copy."""
    if scale == 1:
        return DETAIL, SUMMARY
    return SCALED_DETAIL, SCALED_SUMMARY


def run_models(names: tuple[str, ...], window: list[str], *flags: str) -> tuple[float, dict]:
    """Run these models with dbt, one at a time; the microbatch model in a run of its own.

    In:  model names, the --event-time-start/--event-time-end flags for the microbatch model,
         and extra flags such as --full-refresh.
    Out: (seconds of the dbt commands, start to finish, added up; the models' results).
    """
    others = [n for n in names if n != "events_microbatch"]
    wall, models = dbt("run", *flags, "--select", *others, "--threads", "1")
    if "events_microbatch" in names:
        wall_mb, mb = dbt("run", *flags, "--select", "events_microbatch", *window)
        wall += wall_mb
        models.update(mb)
    return wall, models


def setup(scale: int) -> None:
    """Part 1: the events with their arrival nights, the first landing, the first build."""
    first_load = load_moment(FIRST_NIGHT - timedelta(days=1))
    # scale 1: the events as they are. scale K: K copies; copy k has its event_id raised by
    # k × 10,000,000 and its time moved k × 122 days (the length of the four months) back, as
    # if the shop had been collecting events for K times as long. Each night still lands the
    # same rows; only the history grows.
    events = (
        "SELECT event_id + k * 10000000 AS event_id, visitor_id, "
        "event_time - k * interval '122 days' AS event_time, event_type, device, channel, "
        f"state, product_id, order_id FROM public.events, generate_series(0, {scale - 1}) AS k"
    )
    with connect() as conn:
        if conn.execute("SELECT to_regclass('public.events')").fetchone()[0] is None:
            sys.exit("No table events: run `uv run python -m orbit.data.visits` first.")
        started = time.perf_counter()
        conn.execute(SETUP_SQL.format(events=events))
        conn.execute(FIRST_LANDING_SQL, {"first_load": first_load})
        conn.execute(LANDED_INDEX_SQL)
        # How many arrivals of each kind, and how many have landed before the first night.
        kinds = conn.execute(
            "SELECT nights_late, resent, count(*) FROM lab172.events_all GROUP BY 1, 2 ORDER BY 2, 1"
        ).fetchall()
        landed = conn.execute("SELECT count(*) FROM lab172.events_landed").fetchone()[0]
        total = conn.execute("SELECT count(*) FROM lab172.events_all").fetchone()[0]
        # dbt's tables of an earlier setup were built from other events: start from zero.
        conn.execute(f"DROP SCHEMA IF EXISTS {SCHEMA} CASCADE")
    print(f"setup: {total:,} arrivals in lab172.events_all ({time.perf_counter() - started:.1f} s)")
    for nights_late, resent, n in kinds:
        label = "sent a second time" if resent else f"{nights_late} night(s) late"
        print(f"  {label:<22} {n:>10,}")
    print(f"  landed up to the night of {FIRST_NIGHT - timedelta(days=1)}: {landed:,}")

    # The first build: no table exists yet, so every incremental model is built whole, like a
    # table. The microbatch model builds one batch per day, from its `begin` (1 April 2018) to
    # the first load.
    detail, summary = chosen(scale)
    window = ["--event-time-start", "2018-04-01", "--event-time-end"]
    window.append(first_load.replace(tzinfo=None).isoformat())
    wall, first = run_models(detail + summary, window)
    print(f"\nfirst build (dbt commands {wall:.1f} s), seconds per model:")
    for name in detail + summary:
        print(f"  {name:<32} {first[name]['seconds']:6.2f} s")
    save(
        f"setup_x{scale}",
        {"kinds": kinds, "landed": landed, "total": total, "first_build": first, "dbt_wall": wall},
    )


def nights(count: int, scale: int) -> None:
    """Part 2: land night after night, run the nightly models, check them every night."""
    detail, summary = chosen(scale)
    per_night = []
    with connect() as conn:
        for i in range(count):
            night = FIRST_NIGHT + timedelta(days=i)
            if night > LAST_NIGHT:
                break
            # Land tonight's rows, and refresh the planner's statistics about the table.
            landed = conn.execute(LAND_SQL, {"load": load_moment(night)}).rowcount
            conn.execute("ANALYZE lab172.events_landed")
            late = conn.execute(
                "SELECT count(*) FILTER (WHERE nights_late > 0 AND NOT resent), "
                "count(*) FILTER (WHERE resent) FROM lab172.events_all WHERE loaded_at = %s",
                (load_moment(night),),
            ).fetchone()
            # Run every nightly model once, one at a time, then check each against the truth.
            wall, models = run_models(detail + summary, microbatch_window(night))
            checks = {name: check(conn, name) for name in detail[1:] + summary[1:]}
            per_night.append(
                {
                    "night": night,
                    "landed": landed,
                    "late": late[0],
                    "resent": late[1],
                    "dbt_wall": wall,
                    "models": models,
                    "checks": checks,
                }
            )
            print(
                f"night {night}: landed {landed:>6,} (late {late[0]:>5,}, sent again "
                f"{late[1]:>4,}); dbt {wall:4.1f} s; missing: "
                + ", ".join(
                    f"{n.removeprefix('events_')} {c['missing']}"
                    for n, c in checks.items()
                    if "missing" in c
                )
            )
    if not per_night:
        return
    # The medians over the nights, per model: dbt's time for the model, and the last night's
    # check (the errors add up night after night, so the last night shows the total).
    print(f"\nover {len(per_night)} nights: median seconds per model, and the last night's check")
    last = per_night[-1]["checks"]
    medians = {}
    for name in detail + summary:
        values = [n["models"][name]["seconds"] for n in per_night]
        medians[name] = {
            "median": statistics.median(values),
            "min": min(values),
            "max": max(values),
            "last_check": last.get(name),
        }
        print(
            f"  {name:<32} {medians[name]['median']:6.2f} s  "
            f"({min(values):5.2f} to {max(values):5.2f})   {last.get(name, '(the truth)')}"
        )
    walls = [n["dbt_wall"] for n in per_night]
    print(f"  dbt commands, start to finish: median {statistics.median(walls):.1f} s per night")
    # The size of each table after the nights, and its dead rows: an UPDATE or DELETE leaves
    # the old version of a row behind until VACUUM (PostgreSQL's cleaner) frees its space.
    sizes = {}
    with connect() as conn:
        for name in detail + summary:
            sizes[name] = conn.execute(
                "SELECT pg_total_relation_size(%s::regclass), coalesce(n_dead_tup, 0) "
                "FROM pg_stat_user_tables WHERE schemaname = %s AND relname = %s",
                (f"{SCHEMA}.{name}", SCHEMA, name),
            ).fetchone()
    print("size after the nights (table and indexes) and dead row versions not yet cleaned:")
    for name, (size, dead) in sizes.items():
        print(f"  {name:<32} {size / 1e6:7.1f} MB   dead rows {dead:>9,}")
    save(f"nights_x{scale}", {"per_night": per_night, "summary": medians, "sizes": sizes})


def refresh(scale: int) -> None:
    """Part 3: what a full refresh costs, and whether every model then equals the truth."""
    detail, summary = chosen(scale)
    incremental = detail[1:] + summary[1:]
    with connect() as conn:
        before = {name: except_all(conn, name) for name in incremental}
    window = ["--event-time-start", "2018-04-01", "--event-time-end"]
    window.append(load_moment(LAST_NIGHT).replace(tzinfo=None).isoformat())
    wall, models = run_models(incremental, window, "--full-refresh")
    with connect() as conn:
        after = {name: except_all(conn, name) for name in incremental}
    print("refresh: EXCEPT ALL against the full rebuild (only truth / only model), before and")
    print(f"after --full-refresh (dbt commands {wall:.1f} s):")
    for name in incremental:
        print(
            f"  {name:<32} before {before[name][0]:>7,} / {before[name][1]:>7,}   "
            f"refresh {models[name]['seconds']:6.2f} s   after {after[name][0]} / {after[name][1]}"
        )
    save(
        f"refresh_x{scale}", {"before": before, "after": after, "models": models, "dbt_wall": wall}
    )


# Two questions for part 4: one day (a narrow question) and a month (a wide one).
QUESTIONS = {
    "one day": "SELECT event_type, count(*) FROM {t} WHERE event_date = '2018-07-15' GROUP BY 1",
    "July": "SELECT event_date, count(DISTINCT visitor_id) FROM {t} "
    "WHERE event_date BETWEEN '2018-07-01' AND '2018-07-31' GROUP BY 1",
}


def materializations(runs: int) -> None:
    """Part 4: the same SELECT as a view, a table and an ephemeral model."""
    per_model: dict[str, list[float]] = {}
    walls = []
    for _ in range(runs):
        wall, models = dbt("run", "--select", "tag:materializations", "--threads", "1")
        walls.append(wall)
        for name, r in models.items():
            per_model.setdefault(name, []).append(r["seconds"])
    print(f"materializations: dbt's seconds per model, median of {runs} builds")
    build = {}
    for name, values in sorted(per_model.items()):
        build[name] = statistics.median(values)
        print(f"  {name:<26} {build[name]:6.2f} s  ({min(values):.2f} to {max(values):.2f})")
    print("  events_clean_ephemeral     (nothing is built: it is pasted into daily_from_ephemeral)")

    reads, sizes = {}, {}
    with connect() as conn:
        for kind in ("view", "table", "ephemeral"):
            name = f"events_clean_{kind}"
            exists = conn.execute(f"SELECT to_regclass('{SCHEMA}.{name}')").fetchone()[0]
            sizes[name] = (
                conn.execute(f"SELECT pg_total_relation_size('{SCHEMA}.{name}')").fetchone()[0]
                if exists
                else None
            )
            if not exists:
                print(f"  {name}: no such object in the database (to_regclass gives NULL)")
                continue
            for question, sql in QUESTIONS.items():
                timings = []
                for _ in range(7):
                    started = time.perf_counter()
                    conn.execute(sql.format(t=f"{SCHEMA}.{name}")).fetchall()
                    timings.append(time.perf_counter() - started)
                reads[f"{name} / {question}"] = statistics.median(timings)
    print("reading, median of 7 runs:")
    for key, seconds in reads.items():
        print(f"  {key:<34} {seconds * 1000:8.1f} ms")
    print("size in the database (table with its indexes; a view stores no rows):")
    for name, size in sizes.items():
        shown = "no object" if size is None else f"{size / 1e6:.1f} MB"
        print(f"  {name:<26} {shown}")
    compiled = OUT / "target" / "compiled" / "orbit_lab172" / "models" / "materializations"
    pasted = (
        "__dbt__cte__events_clean_ephemeral" in (compiled / "daily_from_ephemeral.sql").read_text()
    )
    print(f"daily_from_ephemeral's compiled SQL holds __dbt__cte__events_clean_ephemeral: {pasted}")
    save(
        "materializations",
        {
            "build": build,
            "dbt_walls": walls,
            "reads": reads,
            "sizes": sizes,
            "ephemeral_pasted": pasted,
        },
    )


SHOP_SQL = """
SELECT count(*) AS delivered,
       percentile_cont(0.5) WITHIN GROUP (ORDER BY days) AS median_days,
       percentile_cont(0.99) WITHIN GROUP (ORDER BY days) AS p99_days,
       max(days) AS max_days,
       count(*) FILTER (WHERE days > %(lookback)s) AS later_than_lookback,
       count(*) FILTER (WHERE days > 30) AS later_than_30_days
FROM (
    SELECT extract(epoch FROM order_delivered_customer_date - order_purchase_timestamp)
           / 86400 AS days
    FROM public.orders
    WHERE order_delivered_customer_date IS NOT NULL
) AS d
"""


def shop() -> None:
    """Part 5: how long an order of the shop keeps changing after it was placed."""
    with connect() as conn:
        row = conn.execute(SHOP_SQL, {"lookback": LOOKBACK_DAYS}).fetchone()
    names = (
        "delivered",
        "median_days",
        "p99_days",
        "max_days",
        "later_than_lookback",
        "later_than_30_days",
    )
    numbers = dict(zip(names, row, strict=True))
    print("shop: days from purchase to delivery (the last change of an order's row)")
    print(
        f"  delivered orders {numbers['delivered']:,}; median {numbers['median_days']:.1f} days, "
        f"99% within {numbers['p99_days']:.1f}, longest {numbers['max_days']:.1f}"
    )
    print(
        f"  delivered more than {LOOKBACK_DAYS} days after purchase: "
        f"{numbers['later_than_lookback']:,}; more than 30 days: "
        f"{numbers['later_than_30_days']:,}"
    )
    save("shop", numbers)


def main() -> None:
    """The command line: one part, or all of them in order."""
    parser = argparse.ArgumentParser(description="Full rebuild against incremental models.")
    parser.add_argument(
        "part", choices=["all", "setup", "nights", "refresh", "materializations", "shop"]
    )
    parser.add_argument("--nights", type=int, default=19, help="nights to simulate (max 19)")
    parser.add_argument("--runs", type=int, default=5, help="builds for materializations")
    parser.add_argument(
        "--scale", type=int, default=1, help="K copies of the events' history (default 1)"
    )
    args = parser.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    started = time.perf_counter()
    if args.part in ("all", "setup"):
        setup(args.scale)
    if args.part in ("all", "nights"):
        nights(args.nights, args.scale)
    if args.part in ("all", "refresh"):
        refresh(args.scale)
    if args.part in ("all", "materializations"):
        materializations(args.runs)
    if args.part in ("all", "shop"):
        shop()
    print(f"\ndone in {time.perf_counter() - started:.0f} s")


if __name__ == "__main__":
    main()
