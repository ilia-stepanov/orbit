"""The drill of 'A bad deploy: undo wrong data': release a mistake, find what it touched, undo it.

How to run it, from the project folder (~/orbit), with the database running:

    uv run python labs/175-a-bad-deploy-undo-wrong-data/drill.py timeline
    uv run python labs/175-a-bad-deploy-undo-wrong-data/drill.py wap
    uv run python labs/175-a-bad-deploy-undo-wrong-data/drill.py blast --manifest PATH --node NAME
    uv run python labs/175-a-bad-deploy-undo-wrong-data/drill.py orphans --manifest PATH

`timeline` REBUILDS dbt's production schemas analytics* twice with a mistake in them and puts
them back; at the end they hold the same star as before, and the drill's report tables are
dropped. It keeps its releases in a temporary folder, so data/warehouse/ (your real releases
and production's manifest) is not touched. `wap` works only in schemas whose names start with
lab175 and drops them at the end (--keep keeps them). Neither changes the shop's tables in
public. Undo by hand, if a run was stopped half-way:

    docker exec -it orbit-postgres psql -U orbit -d orbit -c "DROP VIEW IF EXISTS analytics.rpt_item_revenue; DROP TABLE IF EXISTS analytics.rpt_revenue_by_month, analytics.rpt_revenue_by_seller_state;"
    uv run python labs/175-a-bad-deploy-undo-wrong-data/drill.py cleanup

What this script does:
    1. timeline, act 1 (the mistake that CI stops): a copy of the project in a throwaway git
       repository; fact_order_items joins dim_order_profile on two of the three columns of its
       key. CI's dbt step (the slim build of 'CI/CD for data') fails; released anyway with
       --skip-ci-check, the production build fails on the same key, and the old table stays.
    2. timeline, act 2 (the mistake that passes): the same join in a new report model, with
       two reports and their EXPOSURES (the dashboards that read them). CI passes, the
       release is built into production, and the reports show about 1.8 times the revenue.
    3. timeline, act 3 (the response): detect (report against the fact table), the BLAST
       RADIUS from the release's manifest (every model, test and exposure below the broken
       model), ROLLBACK (deploy the previous release, build), the ORPHANS a rollback leaves
       (tables that the old code does not know, still with the wrong numbers), drop them,
       verify, and the time each step took.
    4. timeline, act 4 (the fix): a test that ties the reports to the fact table fails on the
       broken code in CI, the fixed model passes it, and is released.
    5. wap: load new data the safe way. Nights of the shop (orders before a date) are copied
       into lab175_shop; a copy of the dbt project builds them into lab175. A reader queries
       the tables all the time. In place (plain dbt build) the reader sees a mix of old and
       new tables; with WRITE-AUDIT-PUBLISH (build into lab175_next, test, swap the schemas
       in one transaction) it never does. A bad night (a day loaded twice) is stopped before
       anyone sees it. Then the time of a swap, of a rollback by swap, and what a long reader
       does to a swap of schemas and to a swap of tables.

Words used below:
    release         the copy of warehouse/ that production builds from (release.py, 'CI/CD for
                    data'); deploy = make a release the current one; build = dbt build into
                    production from it
    manifest        target/manifest.json: dbt's description of every node of a project and of
                    its arrows; child_map lists, for each node, the nodes built from it
    node            dbt's word for one thing it runs: a model, a test, a snapshot; exposures
                    and sources are in the manifest too
    exposure        dbt's record of a reader outside dbt: a dashboard, a notebook, an app
    blast radius    everything a broken node reaches: the nodes built from it, and their readers
    rollback        going back to the previous release; roll forward = release a fix instead
    orphan          a table in production that the current release no longer builds
    write-audit-    build the new version where nobody reads (write), run the tests on it
    publish (WAP)   (audit), and only then make it the one readers see, in one step (publish)
    blue-green      two copies, one live (blue) and one being prepared (green); publishing
                    swaps them, and the old one stays for a fast way back
    schema          a named folder of tables inside one database
    median          the middle value of sorted timings: a few slow runs do not move it
"""

import argparse
import json
import os
import shutil
import statistics
import subprocess
import tempfile
import threading
import time
from collections import deque
from pathlib import Path

import psycopg

from orbit.data.shop_db import connect
from orbit.pipelines import release

LAB = Path(__file__).resolve().parent
PROJECT = LAB.parents[1]
WAREHOUSE = PROJECT / "warehouse"
CHANGE = LAB / "change"  # the drill's reports, with the mistake
FIX = LAB / "fix"  # the fixed report base, and the test that would have caught it
PROD_SCHEMAS = ("analytics", "analytics_staging", "analytics_intermediate")
GIT = ["git", "-c", "user.name=drill", "-c", "user.email=drill@orbit.example"]


def clock() -> float:
    """Seconds from an arbitrary start, for measuring how long a step takes."""
    return time.perf_counter()


# ---------------------------------------------------------------------------------------------
# The blast radius and the orphans, from a manifest (the finished version of the gym's gaps)
# ---------------------------------------------------------------------------------------------


def load_manifest(path: Path) -> dict:
    """Read a manifest.json. In: its path. Out: the parsed JSON (a dict)."""
    return json.loads(Path(path).read_text())


def find_node(manifest: dict, name: str) -> str:
    """The unique id of a model, snapshot or exposure called `name` ("model.orbit_warehouse.x")."""
    for section in ("nodes", "exposures"):
        for unique_id, node in manifest[section].items():
            if node["name"] == name and node["resource_type"] != "test":
                return unique_id
    raise SystemExit(f"no model, snapshot or exposure called {name!r} in the manifest")


def descendants(child_map: dict[str, list[str]], start: str) -> list[str]:
    """Every node below `start` in the graph, nearest first (breadth-first search).

    In:  child_map (node -> the nodes built from it, as in the manifest) and a node id.
    Out: the ids below it, each once, without `start` itself. A queue holds the nodes still to
         visit; `seen` keeps a node reached by two paths from being listed twice.
    """
    seen = {start}
    queue = deque([start])
    found = []
    while queue:
        for child in child_map.get(queue.popleft(), []):
            if child not in seen:
                seen.add(child)
                found.append(child)
                queue.append(child)
    return found


def blast_radius(manifest: dict, unique_id: str) -> dict[str, list[str]]:
    """What a broken node reaches: models, snapshots, tests, exposures and metrics below it.

    In: a manifest and the id of the broken node. Out: {"models": [...], "snapshots": [...],
    "tests": [...], "exposures": ["board_pack (Sam (finance))", ...], "metrics": [...]}: names,
    nearest first. Metrics and the semantic models they come from are readers too: the
    definitions of numbers of 'Define a number once: the semantic layer' live in the manifest.
    """
    out: dict[str, list[str]] = {
        "models": [],
        "snapshots": [],
        "tests": [],
        "exposures": [],
        "metrics": [],
    }
    for node_id in descendants(manifest["child_map"], unique_id):
        kind = node_id.split(".")[0]  # model, snapshot, test, unit_test, exposure, ...
        if kind == "exposure":
            exposure = manifest["exposures"][node_id]
            out["exposures"].append(f"{exposure['name']} ({exposure['owner'].get('name', '?')})")
        elif kind in ("model", "snapshot", "test"):
            out[kind + "s"].append(manifest["nodes"][node_id]["name"])
        elif kind in ("semantic_model", "metric", "saved_query"):
            out["metrics"].append(f"{kind} {node_id.split('.')[-1]}")
    return out


def changed_models(new: dict, old: dict) -> list[str]:
    """Models of `new` that `old` does not have, or whose SQL differs (dbt's state:modified).

    In: two manifests. Out: unique ids. dbt keeps a checksum (a fingerprint) of each file.
    """
    changed = []
    for unique_id, node in new["nodes"].items():
        if node["resource_type"] != "model":
            continue
        before = old["nodes"].get(unique_id)
        if before is None or before["checksum"]["checksum"] != node["checksum"]["checksum"]:
            changed.append(unique_id)
    return changed


def relations(manifest: dict) -> set[tuple[str, str]]:
    """(schema, name) of every table and view a manifest builds (models that are not ephemeral,
    and snapshots)."""
    return {
        (node["schema"], node.get("alias") or node["name"])
        for node in manifest["nodes"].values()
        if node["resource_type"] in ("model", "snapshot")
        and node["config"].get("materialized") != "ephemeral"
    }


def database_relations(conn, schemas: tuple[str, ...]) -> dict[tuple[str, str], str]:
    """The tables and views that exist in `schemas`: {(schema, name): "table" or "view"}."""
    rows = conn.execute(
        "SELECT table_schema, table_name, table_type FROM information_schema.tables "
        "WHERE table_schema = ANY(%s)",
        (list(schemas),),
    ).fetchall()
    return {(s, n): ("view" if t == "VIEW" else "table") for s, n, t in rows}


def orphans(conn, manifest: dict, schemas: tuple[str, ...] = PROD_SCHEMAS) -> dict:
    """Tables and views in production's schemas that the manifest does not build.

    dbt never drops a table whose model was removed: after a rollback, the tables that only
    the bad release built stay, with their wrong rows. Out: {(schema, name): kind}.
    """
    known = relations(manifest)
    return {
        rel: kind for rel, kind in database_relations(conn, schemas).items() if rel not in known
    }


def drop_relations(conn, rels: dict) -> None:
    """DROP each (schema, name) of `rels` (a dict as orphans() returns), views first."""
    for (schema, name), kind in sorted(rels.items(), key=lambda item: item[1] != "view"):
        conn.execute(f'DROP {kind.upper()} IF EXISTS "{schema}"."{name}" CASCADE')
    conn.commit()


# ---------------------------------------------------------------------------------------------
# The timeline: a throwaway git repository, releases, builds
# ---------------------------------------------------------------------------------------------


def git(repo: Path, *args: str) -> str:
    """Run git in `repo` with a fixed author (no setting of yours is needed). Out: its output."""
    done = subprocess.run([*GIT, *args], cwd=repo, check=True, capture_output=True, text=True)
    return done.stdout.strip()


def make_repo(root: Path) -> tuple[Path, str]:
    """A new git repository with today's warehouse/ as its first commit, on main.

    Out: (the repository, the commit). release.deploy() archives commits from it as it does
    from ~/orbit, so the drill never needs a branch or a commit in your own repository.
    """
    repo = root / "repo"
    repo.mkdir()
    git(repo, "init", "-q", "-b", "main")
    shutil.copytree(
        WAREHOUSE,
        repo / "warehouse",
        ignore=shutil.ignore_patterns("target", "logs", "dbt_packages", ".user.yml"),
    )
    git(repo, "add", "-A")
    git(repo, "commit", "-qm", "the star as on main")
    return repo, git(repo, "rev-parse", "HEAD")


def commit_files(repo: Path, source: Path, message: str) -> str:
    """Copy the folder `source` over the repository's warehouse/ and commit. Out: the commit."""
    shutil.copytree(source, repo / "warehouse", dirs_exist_ok=True)
    git(repo, "add", "-A")
    git(repo, "commit", "-qm", message)
    return git(repo, "rev-parse", "HEAD")


def run_results(target: Path) -> dict:
    """What a dbt command did, from run_results.json: nodes by status, and the failures."""
    results = json.loads((target / "run_results.json").read_text())["results"]
    status: dict[str, int] = {}
    for r in results:
        status[r["status"]] = status.get(r["status"], 0) + 1
    failed = [r["unique_id"].split(".")[-1] for r in results if r["status"] in ("error", "fail")]
    return {"nodes": len(results), "status": status, "failed": failed}


def slim_ci(repo: Path, data: Path, schema: str) -> dict:
    """CI's dbt step (scripts/ci.sh, step 5) on the repository's warehouse/: build only what
    differs from production's manifest, into throwaway ci_ schemas, then drop them.

    Out: {"exit": dbt's exit code, "seconds": ..., plus run_results()}.
    """
    with tempfile.TemporaryDirectory() as tmp:
        command = release.ci_build_command(repo / "warehouse", Path(tmp), release.state_dir(data))
        env = {**os.environ, "ORBIT_CI_SCHEMA": schema}
        started = clock()
        done = subprocess.run(
            command, check=False, cwd=PROJECT, env=env, capture_output=True, text=True
        )
        out = {"exit": done.returncode, "seconds": clock() - started, **run_results(Path(tmp))}
    with connect() as conn:
        release.drop_ci_schemas(conn, schema)
    return out


def prod_build(data: Path) -> dict:
    """The production build of the current release (what the DAG `warehouse` runs).

    Out: {"exit", "seconds", plus run_results()}. dbt's printout is kept out of the way.
    """
    current = release.current_release(data)
    started = clock()
    done = subprocess.run(
        release.prod_build_command(current),
        check=False,
        cwd=PROJECT,
        capture_output=True,
        text=True,
    )
    return {
        "exit": done.returncode,
        "seconds": clock() - started,
        **run_results(current / "target"),
    }


def money(conn) -> dict[str, float | None]:
    """Revenue as the fact table and the two reports say it (None: the table does not exist)."""
    out: dict[str, float | None] = {}
    for label, sql in (
        ("fact_order_items", "SELECT sum(price) FROM analytics.fact_order_items"),
        ("rpt_revenue_by_month", "SELECT sum(revenue) FROM analytics.rpt_revenue_by_month"),
        (
            "rpt_revenue_by_seller_state",
            "SELECT sum(revenue) FROM analytics.rpt_revenue_by_seller_state",
        ),
    ):
        try:
            out[label] = float(conn.execute(sql).fetchone()[0])
        except psycopg.Error:  # the relation does not exist
            conn.rollback()
            out[label] = None
    return out


def reads(conn, tables: list[str]) -> dict[str, int]:
    """How many times each analytics table was read since it was created: PostgreSQL counts
    every sequential and index scan in pg_stat_user_tables. A rough "who saw it"."""
    rows = conn.execute(
        "SELECT relname, seq_scan + coalesce(idx_scan, 0) FROM pg_stat_user_tables "
        "WHERE schemaname = 'analytics' AND relname = ANY(%s)",
        (tables,),
    ).fetchall()
    return dict(rows)


def show_money(conn) -> dict:
    """Print the revenue of the fact table and of each report, and the ratio. Out: money()."""
    m = money(conn)
    for label, value in m.items():
        if value is None:
            print(f"    {label:<30} (no such table)")
        else:
            ratio = value / m["fact_order_items"]
            print(f"    {label:<30} {value:>16,.2f}   {ratio:.3f} x the fact table")
    return m


def act1_fanout(root: Path, data: Path, good: str) -> None:
    """Act 1: the fan-out in fact_order_items. CI stops it; released past CI, the contract
    stops the production build and the old table stays; then back to the good release."""
    print("\n=== Act 1: the mistake in fact_order_items (the contract's key is there) ===")
    repo = root / "repo"
    git(repo, "switch", "-qc", "change/fact-profile")
    fact = repo / "warehouse" / "models" / "marts" / "fact_order_items.sql"
    lines = fact.read_text().splitlines(keepends=True)
    fact.write_text("".join(ln for ln in lines if "paid_in_installments" not in ln))
    git(repo, "commit", "-qam", "fact: simpler join to the order profile")
    bad = git(repo, "rev-parse", "HEAD")
    ci = slim_ci(repo, data, "ci_drill_fact")
    print(f"  CI's dbt step: exit {ci['exit']}, {ci['status']}, failed: {ci['failed']}")
    release.deploy(data, bad, skip_ci_check=True, project=repo)
    with connect() as conn:
        before = conn.execute("SELECT count(*) FROM analytics.fact_order_items").fetchone()[0]
    built = prod_build(data)
    with connect() as conn:
        after = conn.execute("SELECT count(*) FROM analytics.fact_order_items").fetchone()[0]
    print(
        f"  deployed with --skip-ci-check, production build: exit {built['exit']}, "
        f"{built['status']}, failed: {built['failed']}"
    )
    print(f"  analytics.fact_order_items: {before:,} rows before, {after:,} after")
    release.deploy(data, good, project=repo)  # back to the good release; nothing to rebuild
    git(repo, "switch", "-q", "main")
    print("  current release switched back to the good commit")


def act2_to_4(root: Path, data: Path, good: str, good_manifest: dict) -> None:
    """Acts 2 to 4: the mistake in the reports, the response, the fix.

    In: the temporary folder, the drill's data folder, the good commit and the manifest of its
    production build (kept at the start: deploying a commit again replaces its folder).
    """
    repo = root / "repo"
    print("\n=== Act 2: the same join in a new report: CI passes, production doubles ===")
    git(repo, "switch", "-qc", "change/revenue-reports")
    bad = commit_files(repo, CHANGE, "revenue reports for the board pack")
    ci = slim_ci(repo, data, "ci_drill_reports")
    print(f"  CI's dbt step: exit {ci['exit']}, {ci['nodes']} nodes, {ci['status']}")
    release.record_pass(data, bad, {"note": "drill: CI's dbt step passed"})
    release.deploy(data, bad, project=repo)
    built = prod_build(data)
    live_from = clock()
    print(f"  released {bad[:7]}, production build: exit {built['exit']}, {built['status']}")
    release.publish_state(data)  # as the DAG does after a build that succeeded

    print("\n=== Act 3: detect, blast radius, rollback, orphans, verify ===")
    with connect() as conn:
        print("  detect: the report against the fact table (and the fact table is reconciled")
        print("  with the shop on every build)")
        show_money(conn)
        orders = conn.execute("SELECT sum(orders) FROM analytics.rpt_revenue_by_month").fetchone()[
            0
        ]
        print(f"    orders in the board pack: {orders:,} (the fact table has 98,666)")
    bad_manifest = load_manifest(release.current_release(data) / "target" / "manifest.json")
    changed = changed_models(bad_manifest, good_manifest)
    print("  models the release changed:", ", ".join(c.split(".")[-1] for c in changed))
    root_id = find_node(bad_manifest, "rpt_item_revenue")
    radius = blast_radius(bad_manifest, root_id)
    for kind, names in radius.items():
        print(f"  blast radius, {kind:<9} {len(names)}: {', '.join(names) or '-'}")
    with connect() as conn:
        print(
            "  reads while live (pg_stat_user_tables):",
            reads(conn, ["rpt_revenue_by_month", "rpt_revenue_by_seller_state"]),
        )

    print("  rollback: deploy the previous release, build")
    t0 = clock()
    release.deploy(data, good, project=repo)
    t1 = clock()
    built = prod_build(data)
    t2 = clock()
    print(
        f"    deploy {t1 - t0:.3f} s; build {t2 - t1:.2f} s, exit {built['exit']}, "
        f"{built['nodes']} nodes, {built['status']}"
    )
    release.publish_state(data)
    with connect() as conn:
        print("  after the rollback build:")
        show_money(conn)
        left = orphans(conn, good_manifest)
        print("  orphans (in production, unknown to the release):", sorted(left))
        t3 = clock()
        drop_relations(conn, left)
        t4 = clock()
        print(f"  dropped them in {t4 - t3:.3f} s")
        show_money(conn)
        star = conn.execute("SELECT count(*) FROM pg_namespace WHERE nspname = 'star'").fetchone()[
            0
        ]
    t5 = clock()
    if star:
        from orbit.pipelines.warehouse import compare

        with connect() as conn:
            results = compare(conn)
        equal = sum(c.equal for c in results)
        print(f"  verify: analytics against star (the Python build): {equal} of 6 tables equal")
    t6 = clock()
    print(
        f"  time to recover, by the machine: deploy {t1 - t0:.2f} + build {t2 - t1:.2f} + "
        f"orphans {t4 - t3:.2f} + compare {t6 - t5:.2f} = {t1 - t0 + t2 - t1 + t4 - t3 + t6 - t5:.2f} s"
    )
    print(f"  wrong numbers were live for {t4 - live_from:.1f} s of this run")

    print("\n=== Act 4: the test that would have caught it, then the fix ===")
    shutil.copytree(FIX / "tests", repo / "warehouse" / "tests", dirs_exist_ok=True)
    git(repo, "add", "-A")
    git(repo, "commit", "-qm", "test: the reports add up to the fact table")
    ci = slim_ci(repo, data, "ci_drill_test")
    print(f"  broken reports + the new test, CI: exit {ci['exit']}, failed: {ci['failed']}")
    fixed = commit_files(repo, FIX, "reports: start from the fact table")
    ci = slim_ci(repo, data, "ci_drill_fix")
    print(f"  fixed reports + the new test, CI: exit {ci['exit']}, {ci['status']}")
    release.record_pass(data, fixed, {"note": "drill: CI's dbt step passed"})
    release.deploy(data, fixed, project=repo)
    built = prod_build(data)
    print(f"  released the fix, production build: exit {built['exit']}, {built['status']}")
    with connect() as conn:
        show_money(conn)
        # Leave production as main describes it: the reports are not part of the project.
        drop_relations(conn, orphans(conn, good_manifest))
    print("  the drill's report tables dropped: production is the star of main again")


def timeline() -> None:
    """Acts 1 to 4, in a temporary folder that is deleted at the end."""
    with tempfile.TemporaryDirectory(prefix="orbit-175-") as tmp:
        root = Path(tmp)
        data = root / "data"  # the drill's own releases and production manifest
        repo, good = make_repo(root)
        release.record_pass(data, good, {"note": "drill: the commit of main"})
        release.deploy(data, good, project=repo)
        print("=== Before: the good release, built and its state published ===")
        built = prod_build(data)
        print(
            f"  production build: exit {built['exit']}, {built['seconds']:.2f} s, {built['status']}"
        )
        good_manifest = load_manifest(release.publish_state(data))
        act1_fanout(root, data, good)
        act2_to_4(root, data, good, good_manifest)


# ---------------------------------------------------------------------------------------------
# wap: load new data the safe way
# ---------------------------------------------------------------------------------------------

LIVE = "lab175"  # the "production" of the lab: lab175, lab175_staging, lab175_intermediate
NEXT = "lab175_next"  # where write-audit-publish builds
PREV = "lab175_prev"  # the previous version, kept for a fast way back
SHOP = "lab175_shop"  # the shop's tables as they were on one night
SUFFIXES = ("", "_staging", "_intermediate")  # the three schemas dbt builds per target
NIGHTS = ("2018-08-01", "2018-08-02", "2018-08-03", "2018-08-04")

# The reader's question: two numbers from two different tables. After a good night both have
# grown; a pair that matches neither the old night nor the new one is a mix of the two.
READER_SQL = f"""
SELECT (SELECT count(*) FROM {LIVE}.dim_customer),
       (SELECT count(*) FROM {LIVE}.fact_order_items)
"""


def load_night(conn, night: str, twice: bool = False) -> None:
    """Put the shop as it was before `night` into lab175_shop, in one transaction.

    In: a connection, a date ("2018-08-02"); twice=True also inserts the items of the last day
    a second time, as a load that ran twice and appended (the non-idempotent job of
    'Idempotency: safe to run twice'). Tables are emptied and filled (TRUNCATE + INSERT), never
    dropped, so the views that dbt built on them stay valid.
    """
    with conn.transaction():
        conn.execute(f"CREATE SCHEMA IF NOT EXISTS {SHOP}")
        for table in ("orders", "order_items", "order_payments", "customers"):
            conn.execute(f"CREATE TABLE IF NOT EXISTS {SHOP}.{table} (LIKE public.{table})")
            conn.execute(f"TRUNCATE {SHOP}.{table}")
        for table in ("products", "sellers", "category_translation"):  # these do not change
            conn.execute(f"CREATE OR REPLACE VIEW {SHOP}.{table} AS SELECT * FROM public.{table}")
        conn.execute(
            f"INSERT INTO {SHOP}.orders SELECT * FROM public.orders "
            "WHERE order_purchase_timestamp < %s",
            (night,),
        )
        for table in ("order_items", "order_payments"):
            conn.execute(
                f"INSERT INTO {SHOP}.{table} SELECT * FROM public.{table} "
                f"WHERE order_id IN (SELECT order_id FROM {SHOP}.orders)"
            )
        conn.execute(
            f"INSERT INTO {SHOP}.customers SELECT * FROM public.customers "
            f"WHERE customer_id IN (SELECT customer_id FROM {SHOP}.orders)"
        )
        if twice:
            conn.execute(
                f"INSERT INTO {SHOP}.order_items SELECT i.* FROM public.order_items AS i "
                f"JOIN {SHOP}.orders AS o USING (order_id) "
                "WHERE o.order_purchase_timestamp >= %s::date - 1",
                (night,),
            )


def lab_project(root: Path) -> Path:
    """A copy of warehouse/ whose sources read lab175_shop instead of public. Out: its folder."""
    copy = root / "warehouse"
    shutil.copytree(
        WAREHOUSE, copy, ignore=shutil.ignore_patterns("target", "logs", "dbt_packages")
    )
    sources = copy / "models" / "staging" / "_shop__sources.yml"
    sources.write_text(sources.read_text().replace("schema: public", f"schema: {SHOP}"))
    return copy


def dbt_build(project: Path, schema: str) -> dict:
    """dbt build of the lab project into `schema` (and its _staging, _intermediate siblings).

    The snapshot is left out (it keeps history and must never be rebuilt from zero) and so are
    the unit tests (they do not read data). Out: {"exit", "seconds"} plus run_results().
    """
    with tempfile.TemporaryDirectory() as tmp:
        command = [
            release.dbt_executable(), "build", "--target", "dev",
            "--exclude-resource-type", "snapshot", "unit_test",
            "--project-dir", str(project), "--profiles-dir", str(project),
            "--target-path", tmp, "--log-path", tmp,
        ]  # fmt: skip
        env = {**os.environ, "ORBIT_DBT_SCHEMA": schema}
        started = clock()
        done = subprocess.run(
            command, check=False, cwd=PROJECT, env=env, capture_output=True, text=True
        )
        out = {"exit": done.returncode, "seconds": clock() - started, **run_results(Path(tmp))}
    return out


class Reader(threading.Thread):
    """A reader that asks READER_SQL again and again until stopped, like a dashboard that
    refreshes. It keeps every answer with its time, every error and the slowest answer."""

    def __init__(self) -> None:
        super().__init__(daemon=True)
        self.stop = threading.Event()
        self.answers: list[tuple[float, tuple]] = []
        self.errors: list[str] = []
        self.slowest = 0.0

    def run(self) -> None:
        with connect(autocommit=True) as conn:  # autocommit: each query on its own
            while not self.stop.is_set():
                started = clock()
                try:
                    row = tuple(conn.execute(READER_SQL).fetchone())
                    self.answers.append((started, row))
                except psycopg.Error as error:  # a table missing for a moment, a lock, ...
                    self.errors.append(str(error).splitlines()[0])
                self.slowest = max(self.slowest, clock() - started)
                time.sleep(0.005)

    def runs(self) -> list[tuple[tuple, int, float]]:
        """The answers, cut into runs of the same answer: (answer, how many, seconds it lasted)."""
        out: list[list] = []
        for t, row in self.answers:
            if out and out[-1][0] == row:
                out[-1][1] += 1
                out[-1][3] = t
            else:
                out.append([row, 1, t, t])
        return [(row, n, last - first) for row, n, first, last in out]


def watch(action) -> tuple[object, Reader]:
    """Run `action()` while a Reader reads. Out: (what action returned, the reader)."""
    reader = Reader()
    reader.start()
    time.sleep(0.3)  # a few answers before the change
    result = action()
    time.sleep(0.3)  # and a few after
    reader.stop.set()
    reader.join()
    return result, reader


def report_reader(reader: Reader) -> None:
    """Print what the reader saw: each run of the same answer, errors, the slowest answer."""
    for (people, items), n, seconds in reader.runs():
        print(f"      people {people:>7,}  items {items:>8,}   x{n:<5} for {seconds:6.2f} s")
    print(
        f"      errors: {len(reader.errors)} {reader.errors[:2]}  slowest answer: "
        f"{reader.slowest * 1000:.0f} ms"
    )


def drop_schemas(conn, base: str) -> None:
    """Drop base, base_staging and base_intermediate (if they exist), with what is inside."""
    for suffix in SUFFIXES:
        conn.execute(f"DROP SCHEMA IF EXISTS {base}{suffix} CASCADE")
    conn.commit()


def swap(conn, live: str = LIVE, staged: str = NEXT, previous: str = PREV) -> float:
    """Publish: the staged schemas become the live ones, the live ones become the previous.

    One transaction: readers see the old three schemas or the new three, never a mix. The old
    `previous` is dropped first, in its own transaction, so that the swap itself only renames
    (a rename touches the catalog, not the rows). Out: the seconds the swap took.
    """
    drop_schemas(conn, previous)
    started = clock()
    with conn.transaction():
        for suffix in SUFFIXES:
            conn.execute(f"ALTER SCHEMA {live}{suffix} RENAME TO {previous}{suffix}")
        for suffix in SUFFIXES:
            conn.execute(f"ALTER SCHEMA {staged}{suffix} RENAME TO {live}{suffix}")
    return clock() - started


def swap_back(conn) -> float:
    """Rollback by swap: the previous version becomes live again, in one transaction."""
    started = clock()
    with conn.transaction():
        for suffix in SUFFIXES:
            conn.execute(f"ALTER SCHEMA {LIVE}{suffix} RENAME TO lab175_tmp{suffix}")
            conn.execute(f"ALTER SCHEMA {PREV}{suffix} RENAME TO {LIVE}{suffix}")
            conn.execute(f"ALTER SCHEMA lab175_tmp{suffix} RENAME TO {PREV}{suffix}")
    return clock() - started


def write_audit_publish(conn, project: Path) -> tuple[bool, dict, float]:
    """Write into lab175_next, audit (dbt build runs every test there), publish by a swap.

    Out: (published?, the build's results, the seconds of the swap or 0). When a test or a
    model fails, the staged schemas are dropped and the live ones are not touched.
    """
    drop_schemas(conn, NEXT)
    built = dbt_build(project, NEXT)  # write + audit: dbt build runs the tests too
    if built["exit"] != 0:
        drop_schemas(conn, NEXT)
        return False, built, 0.0
    return True, built, swap(conn)


def timed_rename_under_reader(conn, sql: str) -> float:
    """Seconds that `sql` (one transaction) takes while another session reads the live fact
    table for 3 s (a slow dashboard query)."""

    def slow_query() -> None:
        with connect(autocommit=True) as other:
            other.execute(f"SELECT pg_sleep(3), count(*) FROM {LIVE}.fact_order_items")

    blocker = threading.Thread(target=slow_query, daemon=True)
    blocker.start()
    time.sleep(0.5)  # the slow query is running now and holds its lock on the table
    started = clock()
    with conn.transaction():
        conn.execute(sql)
    seconds = clock() - started
    blocker.join()
    return seconds


def wap(keep: bool, swaps: int) -> None:
    """The lab of write-audit-publish (see step 5 at the top)."""
    # autocommit: every statement commits by itself, and conn.transaction() opens a real
    # BEGIN ... COMMIT around the swap (not a savepoint inside a transaction left open).
    with (
        tempfile.TemporaryDirectory(prefix="orbit-175-wap-") as tmp,
        connect(autocommit=True) as conn,
    ):
        project = lab_project(Path(tmp))
        for base in (LIVE, NEXT, PREV, "lab175_tmp"):
            drop_schemas(conn, base)
        print(f"=== Night {NIGHTS[0]}: the first build into {LIVE} (no reader yet) ===")
        load_night(conn, NIGHTS[0])
        first = dbt_build(project, LIVE)
        print(f"  dbt build: exit {first['exit']}, {first['seconds']:.2f} s, {first['status']}")

        print(f"\n=== Night {NIGHTS[1]}: plain dbt build, in place, a reader watching ===")
        load_night(conn, NIGHTS[1])
        built, reader = watch(lambda: dbt_build(project, LIVE))
        print(f"  dbt build: exit {built['exit']}, {built['seconds']:.2f} s")
        report_reader(reader)

        print(f"\n=== Night {NIGHTS[2]}: write-audit-publish, a reader watching ===")
        load_night(conn, NIGHTS[2])
        (published, built, seconds), reader = watch(lambda: write_audit_publish(conn, project))
        print(
            f"  build into {NEXT}: exit {built['exit']}, {built['seconds']:.2f} s; "
            f"published: {published}; swap {seconds * 1000:.1f} ms"
        )
        report_reader(reader)

        print(f"\n=== Night {NIGHTS[3]}, loaded twice (a bad night): write-audit-publish ===")
        load_night(conn, NIGHTS[3], twice=True)
        (published, built, seconds), reader = watch(lambda: write_audit_publish(conn, project))
        print(
            f"  build into {NEXT}: exit {built['exit']}, failed: {built['failed']}; "
            f"published: {published}"
        )
        report_reader(reader)

        print("\n=== The same bad night, plain dbt build in place ===")
        built, reader = watch(lambda: dbt_build(project, LIVE))
        print(f"  dbt build: exit {built['exit']}, failed: {built['failed']}, {built['status']}")
        report_reader(reader)

        print(
            "\n=== Rollback by swap: the previous version back (lab175_prev holds the night "
            f"of {NIGHTS[1]}) ==="
        )
        before = conn.execute(READER_SQL).fetchone()
        seconds = swap_back(conn)
        after = conn.execute(READER_SQL).fetchone()
        conn.commit()
        print(
            f"  {before} -> {after} in {seconds * 1000:.1f} ms "
            f"(a rebuild took {first['seconds']:.2f} s)"
        )

        print(f"\n=== Timing: {swaps} swaps back and forth, nobody reading ===")
        times = [swap_back(conn) * 1000 for _ in range(swaps)]
        print(
            f"  median {statistics.median(times):.1f} ms (range {min(times):.1f} to "
            f"{max(times):.1f})"
        )

        print("\n=== A slow reader (3 s) on the live fact table, and two ways to swap ===")
        schema_s = timed_rename_under_reader(
            conn,
            f"ALTER SCHEMA {LIVE} RENAME TO lab175_tmp; ALTER SCHEMA {PREV} RENAME TO {LIVE}; "
            f"ALTER SCHEMA lab175_tmp RENAME TO {PREV}",
        )
        print(f"  rename the schemas (our publish):        {schema_s:.3f} s")
        table_s = timed_rename_under_reader(
            conn,
            f"ALTER TABLE {LIVE}.fact_order_items RENAME TO fact_order_items_old; "
            f"ALTER TABLE {LIVE}.fact_order_items_old RENAME TO fact_order_items",
        )
        print(f"  rename the table (what dbt does per model): {table_s:.3f} s")

        if not keep:
            for base in (LIVE, NEXT, PREV, "lab175_tmp"):
                drop_schemas(conn, base)
            conn.execute(f"DROP SCHEMA IF EXISTS {SHOP} CASCADE")
            conn.commit()
            print("\ndropped the lab175* schemas")


def cleanup() -> None:
    """Drop everything this script may have left: the lab175* schemas and the report tables."""
    with connect(autocommit=True) as conn:
        for base in (LIVE, NEXT, PREV, "lab175_tmp"):
            drop_schemas(conn, base)
        conn.execute(f"DROP SCHEMA IF EXISTS {SHOP} CASCADE")
        conn.execute("DROP VIEW IF EXISTS analytics.rpt_item_revenue")
        conn.execute(
            "DROP TABLE IF EXISTS analytics.rpt_revenue_by_month, "
            "analytics.rpt_revenue_by_seller_state"
        )
        conn.commit()
    print("dropped the lab175* schemas and the drill's report tables, if they were there")


def main() -> None:
    """The command line: timeline, wap, blast, orphans, cleanup."""
    parser = argparse.ArgumentParser(description="The drill of 'A bad deploy: undo wrong data'.")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("timeline", help="release a mistake, respond, fix (rebuilds analytics)")
    w = sub.add_parser("wap", help="plain build against write-audit-publish (lab175 schemas)")
    w.add_argument("--keep", action="store_true", help="keep the lab175 schemas")
    w.add_argument("--swaps", type=int, default=21, help="swaps to time (default 21)")
    b = sub.add_parser("blast", help="the blast radius of one node, from a manifest")
    b.add_argument("--manifest", type=Path, required=True)
    b.add_argument("--node", required=True, help="a model's name, such as dim_order_profile")
    o = sub.add_parser("orphans", help="tables in analytics* that a manifest does not build")
    o.add_argument("--manifest", type=Path, required=True)
    sub.add_parser("cleanup", help="drop what the drill may have left")
    args = parser.parse_args()
    if args.command == "timeline":
        timeline()
    elif args.command == "wap":
        wap(args.keep, args.swaps)
    elif args.command == "blast":
        manifest = load_manifest(args.manifest)
        for kind, names in blast_radius(manifest, find_node(manifest, args.node)).items():
            print(f"{kind:<10} {len(names):>3}  {', '.join(names) or '-'}")
    elif args.command == "orphans":
        with connect() as conn:
            for (schema, name), kind in sorted(orphans(conn, load_manifest(args.manifest)).items()):
                print(f"{kind:<6} {schema}.{name}")
    elif args.command == "cleanup":
        cleanup()


if __name__ == "__main__":
    main()
