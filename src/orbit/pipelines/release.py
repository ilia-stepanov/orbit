"""Check a change before it is released, release it, and build production from it ('CI/CD for data').

A change to Orbit's data platform goes through four stations, like a change to any program:
a BRANCH (your own copy of the code to work on), CHECKS that run by themselves
(scripts/ci.sh), a REVIEW by a colleague, and a RELEASE. This module holds the Python parts of
the checks and of the release; scripts/ci.sh calls it, and so does the Airflow DAG
pipelines/dags/warehouse.py.

How to run it, from the project folder (~/orbit), with the database running:

    uv run python -m orbit.pipelines.release deploy            # release the commit of main
    uv run python -m orbit.pipelines.release deploy --working-tree  # release the files as they
                                                               # are now (not committed: a test)
    uv run python -m orbit.pipelines.release build             # dbt build of the release: prod
    uv run python -m orbit.pipelines.release publish-state     # keep prod's manifest for CI
    uv run python -m orbit.pipelines.release status            # what is released, and when
    uv run python -m orbit.pipelines.release measure --project /tmp/branch/warehouse --runs 5
                                                               # full CI build against slim CI

scripts/ci.sh also uses: gates (which slow checks a list of changed files needs), ci-schema (a
fresh name for the throwaway schemas), drop-ci (drop them), check-dags (do the DAG files load?)
and record-pass (write down that a commit passed every check).

What this module does:
    1. gates: from the paths a change touches, decide which slow checks it needs: the model's
       check (scripts/check_model.sh: the shop's database, no model server) and the exam of the
       assistant (scripts/eval_gate.sh: the model server must run). The dbt part needs no
       rule: dbt itself compares the project with production (state:modified).
    2. ci-schema and drop-ci: CI builds the changed models into schemas of their own, named
       ci_<commit>_<number>, and drops them afterwards, whatever happened. drop-ci refuses any
       name that does not start with ci_, so it can never drop analytics.
    3. check-dags: Airflow's DagBag reads every file of pipelines/dags/; any import error fails.
    4. record-pass and deploy: ci.sh writes data/ci/passed/<commit>.json when a commit with no
       uncommitted changes passed every check; deploy releases only such a commit (unless told
       otherwise). Deploying copies the warehouse/ folder of that commit (git archive) into
       data/warehouse/releases/<commit>/ and points the link data/warehouse/current at it in
       one step. Production builds only from that folder, never from the files you are editing.
    5. build and publish-state: the release step of the DAG. build runs `dbt build --target
       prod` on the current release (unit tests left out: their inputs never change, CI ran
       them); publish-state then copies the manifest of that build to
       data/warehouse/prod-manifest/manifest.json, the "production state" that slim CI compares
       with and defers to. It is replaced only after a build that succeeded.
    6. measure: builds a copy of the project (a branch) into throwaway schemas twice per round,
       once whole and once slim (only what changed, and what is built from it), and prints how
       many nodes each built and the median times.

Words used below:
    CI              continuous integration: every proposed change is checked automatically
    release         the version of the code that production runs; deploy = make it so
    manifest        target/manifest.json: dbt's description of every model, test and arrow of
                    the project, written by every dbt command
    state           a manifest kept from another run, here production's, given to dbt with
                    --state so that it can compare
    slim CI         build only the models a change modified and those built from them:
                    --select state:modified+
    deferral        --defer: a model that the change did not touch is read from production
                    instead of being built again in the CI schemas
    node            dbt's word for one thing it runs: a model, a test, a snapshot
    symlink         a file that points to another file or folder; replacing it is one step
    ORBIT_DATA      the data folder (default data/, which git ignores); releases, the
                    production manifest and the CI records live under it
"""

import argparse
import json
import os
import re
import shutil
import statistics
import subprocess
import sys
import tarfile
import tempfile
import time
from datetime import UTC, datetime
from pathlib import Path

# The project folder (~/orbit) and its dbt project.
PROJECT = Path(__file__).resolve().parents[3]
WAREHOUSE = PROJECT / "warehouse"
DAGS = PROJECT / "pipelines" / "dags"

# The slow checks, and the paths whose change needs them. A path needs a check when it starts
# with one of the prefixes. A change of the libraries (pyproject.toml, uv.lock) can change
# anything, so it needs every check.
GATES = {
    # scripts/check_model.sh ('Tests for machine learning code'): about 10 to 15 seconds,
    # the shop's database, no model server.
    "model": ("src/orbit/models/", "tests/test_delivery_"),
    # scripts/eval_gate.sh --quick ('The eval harness and the gate'): the exam of the
    # assistant; the model server must answer. It runs the model's check first by itself.
    "exam": (
        "src/orbit/llm/",
        "src/orbit/retrieval/",
        "src/orbit/serving/",
        "src/orbit/evals/",
        "evals/",
    ),
}
EVERYTHING = ("pyproject.toml", "uv.lock")

# A CI schema: ci_, then letters, digits and underscores only (PostgreSQL's plain names).
CI_SCHEMA = re.compile(r"^ci_[a-z0-9_]+$")

# dbt's setting that turns one kind of warning into an error: the warning dbt gives when a
# change removes a column of a contracted model, or changes its type, compared with production.
BREAKING_CHANGE_IS_AN_ERROR = '{"error": ["UnversionedBreakingChange"]}'

# The command of the production build. --exclude-resource-type unit_test: unit tests check
# logic on made-up rows, so they belong in CI, not in every night's build
# ('Tests, contracts and snapshots in dbt').
PROD_ARGS = ("build", "--target", "prod", "--exclude-resource-type", "unit_test")


# ---------------------------------------------------------------------------------------------
# Folders
# ---------------------------------------------------------------------------------------------


def data_dir(env: dict[str, str] | None = None) -> Path:
    """The data folder: ORBIT_DATA, or data/ in the project (as nightly.sh and its steps)."""
    env = os.environ if env is None else env
    return Path(env.get("ORBIT_DATA") or PROJECT / "data")


def releases_dir(data: Path) -> Path:
    """Where every released copy of warehouse/ is kept, one folder per release."""
    return data / "warehouse" / "releases"


def current_link(data: Path) -> Path:
    """The link that points at the release production builds from."""
    return data / "warehouse" / "current"


def state_dir(data: Path) -> Path:
    """Where production's manifest is kept for slim CI: --state of dbt."""
    return data / "warehouse" / "prod-manifest"


def ci_records(data: Path) -> Path:
    """Where ci.sh writes down the commits that passed every check."""
    return data / "ci" / "passed"


def dbt_executable() -> str:
    """dbt from the same virtual environment as this Python (as warehouse.dbt_command)."""
    return str(Path(sys.executable).with_name("dbt"))


# ---------------------------------------------------------------------------------------------
# 1. gates
# ---------------------------------------------------------------------------------------------


def gates_for(paths: list[str]) -> list[str]:
    """The slow checks that a change needs.

    In:  the paths the change touches, relative to the project folder ("src/orbit/llm/chat.py").
    Out: the names of the checks of GATES it needs, in the order of GATES, such as ["model"].
         The exam already runs the model's check first, so a change that needs the exam gets
         only "exam".
    Example: ["warehouse/models/marts/dim_seller.sql"] -> []  (dbt's own state check covers it)
    """
    needed = []
    for name, prefixes in GATES.items():
        if any(p.startswith(prefixes) or p in EVERYTHING for p in paths):
            needed.append(name)
    return ["exam"] if "exam" in needed else needed


# ---------------------------------------------------------------------------------------------
# 2. The throwaway schemas of CI
# ---------------------------------------------------------------------------------------------


def ci_schema(commit: str, number: int) -> str:
    """A fresh name for the CI schemas of one check: ci_<first 7 characters of commit>_<number>.

    In:  the commit (or "wt" for files not committed), and a number that makes it unique, such
         as the process id of ci.sh. Out: "ci_3f9a2c1_4711". dbt adds _staging, _intermediate
         and _snapshots for the folders that name a schema of their own.
    """
    name = f"ci_{commit[:7]}_{number}".lower()
    if not CI_SCHEMA.match(name):
        raise ValueError(f"not a valid CI schema name: {name!r}")
    return name


def drop_ci_schemas(conn, schema: str) -> list[str]:
    """Drop the CI schema and its siblings (schema_staging, schema_intermediate, ...).

    In:  an open connection and the base name. It must start with ci_: this function refuses
         anything else, so a mistake can never drop analytics or public.
    Out: the names it dropped (none when the check built nothing).
    """
    if not CI_SCHEMA.match(schema):
        raise ValueError(f"refusing to drop {schema!r}: CI schemas start with ci_")
    # The schema itself, and every schema whose name is the base name, an underscore, and more.
    # In LIKE, _ means "any one character", so the underscore is escaped with a backslash.
    names = [
        row[0]
        for row in conn.execute(
            "SELECT nspname FROM pg_namespace WHERE nspname = %s OR nspname LIKE %s ORDER BY 1",
            (schema, schema.replace("_", r"\_") + r"\_%"),
        ).fetchall()
    ]
    for name in names:
        # CASCADE: with every table and view inside. The name passed the check above.
        conn.execute(f'DROP SCHEMA "{name}" CASCADE')
    conn.commit()
    return names


# ---------------------------------------------------------------------------------------------
# 3. The DAG files load
# ---------------------------------------------------------------------------------------------


def check_dags(folder: Path = DAGS) -> tuple[list[str], dict[str, str]]:
    """Read every DAG file of the folder with Airflow's DagBag, as the dag-processor does.

    In:  the folder. Out: (the DAG ids found, the import errors by file). Nothing runs: a DAG
         file only describes its DAG. AIRFLOW_HOME must be set before this is called (Airflow
         makes its logs/ folder there on import).
    """
    from airflow.dag_processing.dagbag import DagBag  # here: importing this module is light

    bag = DagBag(dag_folder=str(folder))
    return sorted(bag.dags), dict(bag.import_errors)


# ---------------------------------------------------------------------------------------------
# 4. The record of a passed check, and deploy
# ---------------------------------------------------------------------------------------------


def git(*args: str, cwd: Path = PROJECT) -> str:
    """Run one git command in the folder and give back what it printed (an error raises)."""
    done = subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, check=True)
    return done.stdout.strip()


def record_pass(data: Path, commit: str, summary: dict) -> Path:
    """Write down that `commit` passed every check. Out: the file data/ci/passed/<commit>.json."""
    path = ci_records(data) / f"{commit}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    record = {"commit": commit, "passed_at": datetime.now(UTC).isoformat(), **summary}
    path.write_text(json.dumps(record, indent=2) + "\n")
    return path


def has_passed(data: Path, commit: str) -> bool:
    """True when ci.sh recorded that this full commit id passed every check."""
    return (ci_records(data) / f"{commit}.json").exists()


def switch_current(data: Path, release: Path) -> None:
    """Point data/warehouse/current at `release` in one step.

    A new link is made under a temporary name and renamed over the old one: os.replace is a
    single step of the file system, so a build that starts at that moment sees the old release
    or the new one, never no release at all.
    """
    link = current_link(data)
    tmp = link.with_name(link.name + ".new")
    if tmp.is_symlink() or tmp.exists():
        tmp.unlink()
    tmp.symlink_to(release.relative_to(link.parent))  # a relative link: data/ can move
    os.replace(tmp, link)


def deploy(
    data: Path,
    ref: str = "main",
    working_tree: bool = False,
    skip_ci_check: bool = False,
    project: Path = PROJECT,
) -> Path:
    """Release the warehouse/ folder of a commit (or of the files as they are) to production.

    In:  the data folder; ref: the branch, tag or commit to release (default main);
         working_tree=True copies the files as they are now instead (uncommitted work: only for
         a test, and never checked by CI as a commit); skip_ci_check=True releases a commit
         that has no record of a passed check (an emergency, said out loud in the log).
    Out: the release folder, data/warehouse/releases/<id>/, which `current` now points at.
    1. Find the commit of `ref` and refuse it when ci.sh did not record it as passed.
    2. Copy its warehouse/ folder: `git archive` writes the files of that commit, exactly as
       committed, as a tar file (one file holding many), which is unpacked into a new folder.
    3. Write RELEASE.json inside (what was released, from where, when).
    4. Switch `current` to the new folder.
    """
    releases = releases_dir(data)
    releases.mkdir(parents=True, exist_ok=True)
    if working_tree:
        commit = git("rev-parse", "HEAD", cwd=project)
        release_id = "wt-" + datetime.now(UTC).strftime("%Y%m%dT%H%M%S")
        target = releases / release_id
        # The files as they are, without what dbt and the editor leave behind.
        shutil.copytree(
            project / "warehouse",
            target,
            ignore=shutil.ignore_patterns("target", "logs", "dbt_packages", ".user.yml"),
        )
        source = "working tree (uncommitted files)"
    else:
        commit = git("rev-parse", "--verify", f"{ref}^{{commit}}", cwd=project)
        if not skip_ci_check and not has_passed(data, commit):
            raise SystemExit(
                f"deploy: commit {commit[:7]} ({ref}) has no record of a passed check in "
                f"{ci_records(data)}; run scripts/ci.sh on it first (or --skip-ci-check)."
            )
        release_id = commit[:12]
        target = releases / release_id
        if target.exists():
            shutil.rmtree(target)  # the same commit again: its files are the same
        with tempfile.TemporaryDirectory(dir=releases) as tmp:
            archive = subprocess.run(
                ["git", "archive", "--format=tar", commit, "warehouse"],
                cwd=project,
                capture_output=True,
                check=True,
            )
            tar_path = Path(tmp) / "release.tar"
            tar_path.write_bytes(archive.stdout)
            with tarfile.open(tar_path) as tar:
                # filter="data": refuse absolute paths and links that point outside the folder
                tar.extractall(tmp, filter="data")
            os.replace(Path(tmp) / "warehouse", target)
        source = f"git {ref}"
    info = {
        "release": release_id,
        "commit": commit,
        "source": source,
        "ci_check": "skipped" if (skip_ci_check or working_tree) else "passed",
        "deployed_at": datetime.now(UTC).isoformat(),
    }
    (target / "RELEASE.json").write_text(json.dumps(info, indent=2) + "\n")
    switch_current(data, target)
    return target


# ---------------------------------------------------------------------------------------------
# 5. The release step: build production, keep its manifest
# ---------------------------------------------------------------------------------------------


def prod_build_command(release: Path) -> list[str]:
    """The dbt command of the production build of one release folder.

    Everything dbt writes (target/, logs/) stays inside the release folder, so two releases, or
    a CI check running at the same moment, never overwrite each other's files.
    """
    return [
        dbt_executable(),
        *PROD_ARGS,
        "--project-dir",
        str(release),
        "--profiles-dir",
        str(release),
        "--target-path",
        str(release / "target"),
        "--log-path",
        str(release / "logs"),
    ]


def current_release(data: Path) -> Path:
    """The folder `current` points at; a clear error when nothing was deployed yet."""
    link = current_link(data)
    if not link.exists():
        raise SystemExit(
            f"release: nothing is deployed ({link} is missing); "
            "run `uv run python -m orbit.pipelines.release deploy` first."
        )
    return link.resolve()


def build(data: Path) -> int:
    """Run the production build of the current release. Out: dbt's exit code (0 = success).

    It runs in the project folder, so that dbt reads the password from its .env. The release
    folder is resolved once, at the start: a deploy during the build changes the next build,
    not this one.
    """
    release = current_release(data)
    print(f"release: dbt build --target prod of {release.name}", flush=True)
    return subprocess.run(prod_build_command(release), cwd=PROJECT, check=False).returncode


def publish_state(data: Path) -> Path:
    """Keep the manifest of the last production build as production's state, for slim CI.

    In:  the data folder. Out: data/warehouse/prod-manifest/manifest.json.
    The DAG runs this only after `build` succeeded, so the state always describes tables that
    really exist in production. The file is written under a temporary name and renamed, so a
    CI check that reads it at that moment gets the old manifest or the new one, whole.
    """
    release = current_release(data)
    built = release / "target" / "manifest.json"
    if not built.exists():
        raise SystemExit(f"release: {built} is missing; run `build` first.")
    out = state_dir(data)
    out.mkdir(parents=True, exist_ok=True)
    tmp = out / "manifest.json.new"
    shutil.copyfile(built, tmp)
    os.replace(tmp, out / "manifest.json")
    info = json.loads((release / "RELEASE.json").read_text())
    info["state_published_at"] = datetime.now(UTC).isoformat()
    (out / "release.json").write_text(json.dumps(info, indent=2) + "\n")
    return out / "manifest.json"


# ---------------------------------------------------------------------------------------------
# 6. measure: a full CI build against slim CI
# ---------------------------------------------------------------------------------------------


def ci_build_command(project: Path, target_path: Path, state: Path | None) -> list[str]:
    """The dbt command of a CI build of the project folder `project`.

    state=None: build everything (a full CI build). Otherwise slim CI: --select
    state:modified+ (what differs from production's manifest, and everything built from it),
    --defer (read what was not built from production) and --state (where that manifest is).
    The target path must not be the state folder: dbt would overwrite the manifest it compares
    with.
    """
    command = [dbt_executable(), "build", "--target", "ci"]
    if state is not None:
        command += ["--select", "state:modified+", "--defer", "--state", str(state)]
        # A removed or retyped column of a contracted model is only a warning in dbt; in CI
        # it must stop the change, as scripts/ci.sh does.
        command += ["--warn-error-options", BREAKING_CHANGE_IS_AN_ERROR]
    command += ["--project-dir", str(project), "--profiles-dir", str(project)]
    command += ["--target-path", str(target_path), "--log-path", str(target_path / "logs")]
    return command


def run_results(target_path: Path) -> dict:
    """What a dbt command built: nodes by kind, and dbt's own time, from run_results.json."""
    results = json.loads((target_path / "run_results.json").read_text())
    kinds: dict[str, int] = {}
    for r in results["results"]:
        kind = r["unique_id"].split(".")[0]  # model, test, unit_test, snapshot
        kinds[kind] = kinds.get(kind, 0) + 1
    return {"nodes": len(results["results"]), "kinds": kinds, "elapsed": results["elapsed_time"]}


def measure(project: Path, runs: int, data: Path) -> dict[str, list[dict]]:
    """Build `project` into throwaway schemas, whole and slim in turns, `runs` times each.

    In:  the folder of a dbt project (a copy of warehouse/ with a change: the branch), the
         number of rounds, the data folder (for production's manifest).
    Out: {"full": [...], "slim": [...]}, one dict per run: seconds from start to finish, nodes
         built by kind, dbt's own time. Every run gets new schemas, dropped right after it, so
         that no run finds the tables of the one before (deferral would use them).
    """
    from orbit.data.shop_db import connect  # here: importing this module needs no database

    state = state_dir(data)
    if not (state / "manifest.json").exists():
        raise SystemExit(f"measure: no production manifest in {state}; run build, publish-state")
    out: dict[str, list[dict]] = {"full": [], "slim": []}
    for i in range(runs):
        for mode in ("full", "slim"):
            schema = ci_schema(f"m{mode}", os.getpid() * 100 + i)
            with tempfile.TemporaryDirectory() as tmp:
                command = ci_build_command(project, Path(tmp), None if mode == "full" else state)
                env = {**os.environ, "ORBIT_CI_SCHEMA": schema}
                started = time.perf_counter()
                done = subprocess.run(
                    command, check=False, cwd=PROJECT, env=env, capture_output=True
                )
                seconds = time.perf_counter() - started
                result = {"seconds": seconds, "exit": done.returncode, **run_results(Path(tmp))}
            with connect() as conn:
                drop_ci_schemas(conn, schema)
            out[mode].append(result)
    return out


# ---------------------------------------------------------------------------------------------
# The command line
# ---------------------------------------------------------------------------------------------


def main() -> None:
    """The command line: gates, ci-schema, drop-ci, check-dags, record-pass, deploy, build,
    publish-state, status, measure."""
    parser = argparse.ArgumentParser(description="CI and release of Orbit's data platform.")
    sub = parser.add_subparsers(dest="command", required=True)
    g = sub.add_parser("gates", help="the slow checks that changed paths need (read from stdin)")
    g.add_argument("paths", nargs="*", help="changed paths (default: one per line on stdin)")
    s = sub.add_parser("ci-schema", help="a fresh name for the CI schemas")
    s.add_argument("commit")
    s.add_argument("number", type=int)
    d = sub.add_parser("drop-ci", help="drop a CI schema and its siblings")
    d.add_argument("schema")
    sub.add_parser("check-dags", help="do all DAG files of pipelines/dags load?")
    r = sub.add_parser("record-pass", help="write down that a commit passed every check")
    r.add_argument("commit")
    r.add_argument("--summary", default="{}", help="JSON with what ran")
    dep = sub.add_parser("deploy", help="release a commit's warehouse/ to production")
    dep.add_argument("ref", nargs="?", default="main", help="branch, tag or commit (main)")
    dep.add_argument("--working-tree", action="store_true", help="the files as they are now")
    dep.add_argument("--skip-ci-check", action="store_true", help="release without a CI record")
    sub.add_parser("build", help="dbt build --target prod of the current release")
    sub.add_parser("publish-state", help="keep the last prod build's manifest for slim CI")
    sub.add_parser("status", help="what is released, and production's state")
    m = sub.add_parser("measure", help="full CI build against slim CI, in turns")
    m.add_argument("--project", type=Path, default=WAREHOUSE, help="the dbt project to build")
    m.add_argument("--runs", type=int, default=5, help="rounds (default 5)")
    args = parser.parse_args()
    data = data_dir()

    if args.command == "gates":
        paths = args.paths or [line.strip() for line in sys.stdin if line.strip()]
        print(" ".join(gates_for(paths)))
    elif args.command == "ci-schema":
        print(ci_schema(args.commit, args.number))
    elif args.command == "drop-ci":
        from orbit.data.shop_db import connect

        if not CI_SCHEMA.match(args.schema):  # say it plainly, before connecting
            sys.exit(f"drop-ci: refusing to drop {args.schema!r}: CI schemas start with ci_")
        with connect() as conn:
            dropped = drop_ci_schemas(conn, args.schema)
        print(f"dropped {len(dropped)} schemas: {', '.join(dropped) or '-'}")
    elif args.command == "check-dags":
        dags, errors = check_dags()
        print(f"DAG files load: {', '.join(dags)}" if not errors else "DAG files do NOT load:")
        for path, error in errors.items():
            print(f"  {path}:\n{error}")
        sys.exit(1 if errors else 0)
    elif args.command == "record-pass":
        print(record_pass(data, args.commit, json.loads(args.summary)))
    elif args.command == "deploy":
        target = deploy(data, args.ref, args.working_tree, args.skip_ci_check)
        print(f"deployed {target.name}; {current_link(data)} -> {target}")
    elif args.command == "build":
        sys.exit(build(data))
    elif args.command == "publish-state":
        print(f"production state: {publish_state(data)}")
    elif args.command == "status":
        link = current_link(data)
        if link.exists():
            print("current release:", (link.resolve() / "RELEASE.json").read_text().strip())
        else:
            print("current release: none")
        info = state_dir(data) / "release.json"
        print("production state:", info.read_text().strip() if info.exists() else "none")
    elif args.command == "measure":
        results = measure(args.project.resolve(), args.runs, data)
        for mode, rows in results.items():
            secs = [r["seconds"] for r in rows]
            inside = [r["elapsed"] for r in rows]
            print(
                f"{mode:<5} nodes {rows[0]['nodes']:>3} {rows[0]['kinds']}  exit {rows[0]['exit']}\n"
                f"      start to finish median {statistics.median(secs):5.2f} s "
                f"(range {min(secs):.2f} to {max(secs):.2f})   dbt's own time median "
                f"{statistics.median(inside):5.2f} s   ({len(rows)} runs)"
            )


if __name__ == "__main__":
    main()
