"""Drill: a bad deploy, undo wrong data. Fill the five gaps marked "# YOUR CODE".

Check your lines (from the project folder, ~/orbit; no database is needed):

    uv run pytest gym/175-a-bad-deploy-undo-wrong-data

Then run the file on a real manifest of the dbt project, to see the blast radius of a model
(any dbt command writes warehouse/target/manifest.json, for example `uv run dbt parse
--project-dir warehouse --profiles-dir warehouse`):

    uv run python gym/175-a-bad-deploy-undo-wrong-data/task.py warehouse/target/manifest.json dim_order_profile

What the file does:
    1. The blast radius: what a broken model reaches.
       descendants()      every node below one node of dbt's graph, nearest first   (gap 1)
       blast_radius()     the same, sorted into models, tests and exposures (readers)  (ready)
       orphans()          tables in production that the current release no longer builds
                                                                                       (gap 2)
    2. Rollback to a version: which release to go back to.
       pick_rollback()    the newest release before the bad one that passed CI          (gap 3)
    3. Write-audit-publish: new data is checked before anyone can see it.
       swap_sql()         the statements that make the staged schemas live and keep the old
                          ones as the previous version                                  (gap 4)
       publish()          runs them in ONE transaction                                  (ready)
       write_audit_publish()  write, audit, and publish only when the audit passed       (gap 5)
    4. main() prints the blast radius of one model of a real manifest.

Words used below:
    manifest        target/manifest.json: dbt's description of every node of the project.
                    manifest["child_map"] maps each node's id to the ids of the nodes built
                    from it: {"model.orbit_warehouse.dim_seller": ["model...fact...", ...]}
    node id         "model.orbit_warehouse.dim_seller", "test.orbit_warehouse.unique_...",
                    "exposure.orbit_warehouse.board_pack": the kind comes first
    exposure        dbt's record of a reader outside dbt (a dashboard, an app); it has an owner
    blast radius    everything a broken node reaches: the nodes below it and their readers
    breadth-first   visit the children of a node, then their children, and so on, with a
    search (BFS)    queue (first in, first out): the nearest nodes come first
    orphan          a table that exists in production although no model of the release builds
                    it; dbt never drops such a table, so after a rollback it keeps its rows
    release         one copy of the dbt project that production builds from ('CI/CD for data')
    rollback        going back to an earlier release (and its data)
    write-audit-    build the new version where nobody reads (write), test it (audit), and
    publish (WAP)   only then make it the one readers see, in one step (publish)
    schema          a named folder of tables in one database; renaming one is a quick change
                    of the catalog (the database's list of names), whatever its size
    transaction     statements that take effect together or not at all (BEGIN ... COMMIT)
"""

import json
import sys
from collections import deque
from pathlib import Path

# --- 1. The blast radius --------------------------------------------------------------------------


def descendants(child_map: dict[str, list[str]], start: str) -> list[str]:
    """Every node below `start`, each once, nearest first, without `start` itself.

    In:  child_map, as in the manifest: node id -> the ids built from it. A node with no
         children may be missing from the dict or have an empty list.
    Out: a list of ids. Breadth-first: the children of `start` first, then their children...
    Example: {"a": ["b", "c"], "b": ["d"], "c": ["d"]}, "a" -> ["b", "c", "d"]
             ("d" is reached twice, through b and through c, but listed once)
    deque is Python's queue: append() adds at the end, popleft() takes the oldest item.
    """
    seen = {start}  # the nodes already reached (start too, so that it is never listed)
    queue = deque([start])  # the nodes whose children are still to be looked at
    found: list[str] = []
    while queue:
        node = queue.popleft()  # the oldest node in the queue
        for child in child_map.get(node, []):
            if child in seen:
                continue  # reached before, by another path
            # YOUR CODE (gap 1): three lines: mark `child` as seen, add it to `found`, and add
            # it to the end of the queue (its own children are looked at later).
    return found


def blast_radius(manifest: dict, unique_id: str) -> dict[str, list[str]]:
    """What a broken node reaches, by kind (ready).

    In:  a manifest (a dict) and the id of the broken node.
    Out: {"models": [...], "tests": [...], "exposures": [...]}, nearest first. Models (and
         snapshots) and tests are given by name; an exposure as "name (owner)", so that you
         know whom to tell.
    """
    out: dict[str, list[str]] = {"models": [], "tests": [], "exposures": []}
    for node_id in descendants(manifest["child_map"], unique_id):
        kind = node_id.split(".")[0]  # the part before the first dot
        if kind == "exposure":
            exposure = manifest["exposures"][node_id]
            out["exposures"].append(f"{exposure['name']} ({exposure['owner']['name']})")
        elif kind in ("model", "snapshot"):  # a snapshot is a table dbt builds, too
            out["models"].append(manifest["nodes"][node_id]["name"])
        elif kind == "test":
            out["tests"].append(manifest["nodes"][node_id]["name"])
    return out


def orphans(built: set[tuple[str, str]], existing: set[tuple[str, str]]) -> set[tuple[str, str]]:
    """The tables in production that the release does not build.

    In:  built: (schema, table) of every model of the current release's manifest;
         existing: (schema, table) of every table and view now in production's schemas.
    Out: the (schema, table) pairs that exist but are not built: what a rollback left behind.
    Example: built {("analytics", "dim_seller")}, existing {("analytics", "dim_seller"),
             ("analytics", "rpt_revenue_by_month")} -> {("analytics", "rpt_revenue_by_month")}
    """
    # YOUR CODE (gap 2): one line.
    return set()


# --- 2. Which release to go back to ---------------------------------------------------------------


def pick_rollback(releases: list[dict], bad: str) -> str | None:
    """The release to roll back to: the newest one deployed BEFORE `bad` whose CI passed.

    In:  releases: one dict per release, as RELEASE.json of release.py writes it, in any order:
         {"release": "1086e12bcb5d", "deployed_at": "2026-12-30T09:22:52+00:00",
          "ci_check": "passed"}  (ci_check is "skipped" for a release made past CI);
         bad: the "release" of the bad one.
    Out: the "release" to go back to, or None when there is none. The times are ISO 8601 text
         of the same time zone, so comparing them as text compares the moments.
    A release made past CI (ci_check "skipped") is no safe place to go back to, even if it is
    newer: nobody checked it.
    """
    # YOUR CODE (gap 3): find the bad release's deployed_at; among the releases deployed
    # before it with ci_check == "passed", return the "release" of the newest; else None.
    return None


# --- 3. Write-audit-publish -----------------------------------------------------------------------


def swap_sql(live: str, staged: str, previous: str, suffixes: tuple[str, ...]) -> list[str]:
    """The statements that publish the staged schemas and keep the live ones as `previous`.

    dbt builds one target into several schemas: analytics, analytics_staging,
    analytics_intermediate, so each name gets each suffix ("", "_staging", "_intermediate").
    In:  the three base names, such as "analytics", "analytics_next", "analytics_prev", and
         the suffixes. The schemas `previous` + suffix do not exist (they were dropped before).
    Out: a list of "ALTER SCHEMA x RENAME TO y" statements that, run in order, leave
         staged+s under the name live+s, and the old live+s under the name previous+s, for
         every suffix s. A rename onto a name that still exists fails: mind the order.
    Example: swap_sql("a", "a_next", "a_prev", ("",)) ->
             ["ALTER SCHEMA a RENAME TO a_prev", "ALTER SCHEMA a_next RENAME TO a"]
    """
    # YOUR CODE (gap 4): first move every live schema out of the way, then move every staged
    # schema onto the live name.
    return []


def publish(conn, live: str, staged: str, previous: str, suffixes: tuple[str, ...]) -> None:
    """Run swap_sql() in one transaction (ready).

    In: a psycopg connection (or anything with .transaction() and .execute()), the names.
    Readers see all the old schemas or all the new ones, never some of each: PostgreSQL makes
    the renames visible together at COMMIT. A query already running keeps reading the tables
    it started with; the next query finds the new ones.
    """
    with conn.transaction():
        for statement in swap_sql(live, staged, previous, suffixes):
            conn.execute(statement)


def write_audit_publish(write, audit, publish, discard) -> bool:
    """Write the new version where nobody reads, audit it, publish it only if it is right.

    In:  four functions without arguments:
         write()   builds the new version into the staged schemas; True when it succeeded
         audit()   runs the checks on the staged version; True when every check passed
         publish() makes the staged version the live one (for example publish() above)
         discard() drops the staged version
    Out: True when the new version was published, False when readers keep the old one.
    Rules: never audit what failed to build; never publish what was not audited or failed
    the audit; discard the staged version whenever it is not published.
    """
    # YOUR CODE (gap 5): four to six lines.
    return False


# --- 4. A real manifest ---------------------------------------------------------------------------


def main() -> None:
    """Print the blast radius of one model: task.py MANIFEST MODEL_NAME (ready)."""
    if len(sys.argv) != 3:
        sys.exit("usage: task.py PATH/TO/manifest.json MODEL_NAME")
    manifest = json.loads(Path(sys.argv[1]).read_text())
    ids = [i for i, n in manifest["nodes"].items() if n["name"] == sys.argv[2]]
    if not ids:
        sys.exit(f"no node called {sys.argv[2]!r}")
    for kind, names in blast_radius(manifest, ids[0]).items():
        print(f"{kind:<10} {len(names):>3}  {', '.join(names) or '-'}")


if __name__ == "__main__":
    main()
