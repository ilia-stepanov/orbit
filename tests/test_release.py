"""Tests of the CI and release code: src/orbit/pipelines/release.py and scripts/ci.sh ('CI/CD for data').

Run:  uv run pytest tests/test_release.py

No database, no Airflow running and no model server are needed. dbt is used without a database:
`dbt parse` and `dbt ls` read the project and never connect (a made-up password and a closed
port prove it). Deploying is tested on a small git repository made in a temporary folder.

What the tests check:
    1. gates: which slow checks a change needs, from the paths it touches.
    2. The CI schemas: their names, and that dropping refuses anything that is not ci_...
    3. Slim CI selects what the page says: a change to dim_seller selects dim_seller and the
       three tests that read it, nothing else; no change selects nothing (the CI schema is a
       different schema, and that alone is not a change).
    4. profiles.yml: three targets; ci builds into ORBIT_CI_SCHEMA, prod into analytics.
    5. deploy: only a commit with a record of a passed check; the copy is the commit's files
       (not the files being edited); `current` points at it; publish_state copies a manifest.
    6. The commands: the CI build never writes into the state folder; scripts/ci.sh is valid
       bash and creates no files in .github/.

Words used below:
    manifest   target/manifest.json: dbt's description of every model and test
    tmp_path   a fresh, empty folder for one test (pytest makes it)
    fake       a stand-in object that records what it was asked to do (here: a connection)
"""

import json
import os
import shutil
import subprocess
from pathlib import Path

import pytest
import yaml

from orbit.pipelines import release

PROJECT = Path(__file__).resolve().parents[1]
WAREHOUSE = PROJECT / "warehouse"

# dbt without a database: parse and ls never connect; port 1 would refuse if they tried.
NO_DB = {
    "POSTGRES_PASSWORD": "not-used",
    "ORBIT_DB_PORT": "1",
    "DBT_SEND_ANONYMOUS_USAGE_STATS": "false",
}


# --- 1. gates ----------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("paths", "expected"),
    [
        (["warehouse/models/marts/dim_seller.sql"], []),  # dbt's own state check covers it
        (["pipelines/dags/warehouse.py", "README.md"], []),
        (["src/orbit/models/late_delivery.py"], ["model"]),
        (["tests/test_delivery_data.py"], ["model"]),
        (["src/orbit/retrieval/search.py"], ["exam"]),
        (["evals/gate.toml", "src/orbit/models/x.py"], ["exam"]),  # the exam runs the model check
        (["uv.lock"], ["exam"]),  # a change of libraries needs everything
        ([], []),
    ],
)
def test_gates_follow_the_paths(paths, expected):
    assert release.gates_for(paths) == expected


# --- 2. The CI schemas -------------------------------------------------------------------------


def test_ci_schema_names():
    assert release.ci_schema("3f9a2c1d00", 4711) == "ci_3f9a2c1_4711"
    assert release.ci_schema("ABCDEF0", 1) == "ci_abcdef0_1"
    with pytest.raises(ValueError):
        release.ci_schema("x;drop", 1)


class FakeConnection:
    """Answers the query for schema names with a fixed list, and records every statement."""

    def __init__(self, names):
        self.names, self.statements, self.committed = names, [], False

    def execute(self, sql, params=None):
        self.statements.append((sql, params))
        return self

    def fetchall(self):
        return [(n,) for n in self.names]

    def commit(self):
        self.committed = True


def test_drop_ci_schemas_drops_the_schema_and_its_siblings():
    conn = FakeConnection(["ci_abc_1", "ci_abc_1_intermediate", "ci_abc_1_staging"])
    assert release.drop_ci_schemas(conn, "ci_abc_1") == [
        "ci_abc_1",
        "ci_abc_1_intermediate",
        "ci_abc_1_staging",
    ]
    _query, params = conn.statements[0]
    assert params == ("ci_abc_1", r"ci\_abc\_1\_%")  # _ escaped: LIKE reads _ as any character
    assert conn.statements[1][0] == 'DROP SCHEMA "ci_abc_1" CASCADE'
    assert conn.committed


@pytest.mark.parametrize("name", ["analytics", "public", "star", "ci", "ci_; drop", "CI_X"])
def test_drop_ci_schemas_refuses_anything_else(name):
    conn = FakeConnection(["analytics"])
    with pytest.raises(ValueError):
        release.drop_ci_schemas(conn, name)
    assert conn.statements == []  # refused before asking the database anything


# --- 3. Slim CI selects what the page says -------------------------------------------------------


def dbt(*args: str, cwd: Path) -> subprocess.CompletedProcess:
    """Run dbt with no database, and fail the test with dbt's output when dbt fails."""
    env = {**os.environ, **NO_DB}
    done = subprocess.run(
        [release.dbt_executable(), *args],
        check=False,
        cwd=cwd,
        env=env,
        capture_output=True,
        text=True,
    )
    assert done.returncode == 0, done.stdout + done.stderr
    return done


@pytest.fixture(scope="module")
def state_and_branch(tmp_path_factory):
    """Production's manifest (dbt parse of warehouse/) and a branch: a copy of warehouse/."""
    tmp = tmp_path_factory.mktemp("slim")
    state = tmp / "state"
    dbt(
        "parse",
        "--project-dir",
        str(WAREHOUSE),
        "--profiles-dir",
        str(WAREHOUSE),
        "--target-path",
        str(state),
        "--log-path",
        str(tmp / "logs"),
        cwd=tmp,
    )
    branch = tmp / "branch"
    shutil.copytree(WAREHOUSE, branch, ignore=shutil.ignore_patterns("target", "logs"))
    return state, branch


def selected(state: Path, branch: Path, out: Path) -> list[str]:
    """The names dbt ls lists for state:modified+ in the branch, compared with the state."""
    done = dbt(
        "ls",
        "--project-dir",
        str(branch),
        "--profiles-dir",
        str(branch),
        "--target",
        "ci",
        "--select",
        "state:modified+",
        "--state",
        str(state),
        "--target-path",
        str(out),
        "--log-path",
        str(out / "logs"),
        "--output",
        "name",
        "--quiet",
        cwd=out.parent,
    )
    return sorted(line for line in done.stdout.splitlines() if line.strip())


def test_no_change_selects_nothing(state_and_branch, tmp_path):
    state, branch = state_and_branch
    assert selected(state, branch, tmp_path / "t") == []


def test_a_change_to_one_mart_selects_it_and_the_tests_that_read_it(state_and_branch, tmp_path):
    state, branch = state_and_branch
    model = branch / "models" / "marts" / "dim_seller.sql"
    original = model.read_text()
    try:
        # any change of the SQL counts, even a comment: dbt compares the text of the model
        model.write_text(original + "-- a change on the branch\n")
        assert selected(state, branch, tmp_path / "t") == [
            "dim_seller",
            "dim_seller_state_is_a_brazilian_state",
            "relationships_fact_order_items_seller_id__seller_id__ref_dim_seller_",
            "star_reconciles_with_the_shop",
        ]
    finally:
        model.write_text(original)


def test_removing_a_contracted_column_fails_slim_ci(state_and_branch, tmp_path):
    # dbt only warns about a breaking change of a contract; CI turns the warning into an error.
    state, branch = state_and_branch
    model = branch / "models" / "marts" / "dim_seller.sql"
    marts = branch / "models" / "marts" / "_marts.yml"
    originals = model.read_text(), marts.read_text()
    column = "      - name: zip_code_prefix\n        data_type: text\n        constraints: [{type: not_null}]\n"
    seller = marts.read_text().index("  - name: dim_seller")
    try:
        model.write_text(originals[0].replace("    zip_code_prefix,\n", ""))
        text = originals[1]
        marts.write_text(text[:seller] + text[seller:].replace(column, "", 1))
        out = tmp_path / "t"
        args = ["ls", "--project-dir", str(branch), "--profiles-dir", str(branch), "--target", "ci",
                "--select", "state:modified+", "--state", str(state), "--target-path", str(out),
                "--log-path", str(out / "logs"), "--quiet"]  # fmt: skip
        env = {**os.environ, **NO_DB}
        warned = subprocess.run(
            [release.dbt_executable(), *args], check=False, cwd=tmp_path, env=env,
            capture_output=True, text=True,
        )  # fmt: skip
        assert warned.returncode == 0  # without the option: a warning, and dbt goes on
        assert "orbit_warehouse.marts.dim_seller\n" in warned.stdout  # --quiet hides the warning
        stopped = subprocess.run(
            [release.dbt_executable(), *args, "--warn-error-options",
             release.BREAKING_CHANGE_IS_AN_ERROR],
            check=False, cwd=tmp_path, env=env, capture_output=True, text=True,
        )  # fmt: skip
        assert stopped.returncode != 0
        assert "zip_code_prefix" in stopped.stdout
    finally:
        model.write_text(originals[0])
        marts.write_text(originals[1])


# --- 4. profiles.yml ---------------------------------------------------------------------------


def test_three_targets_and_ci_never_builds_into_analytics():
    outputs = yaml.safe_load((WAREHOUSE / "profiles.yml").read_text())["orbit"]["outputs"]
    assert set(outputs) == {"dev", "ci", "prod"}
    assert "ORBIT_CI_SCHEMA" in outputs["ci"]["schema"]
    assert "analytics" not in outputs["ci"]["schema"]
    assert outputs["prod"]["schema"] == "analytics"
    assert "'analytics'" in outputs["dev"]["schema"]  # the default of 'dbt: SQL as code'
    for target in outputs.values():  # the same connection everywhere, no secret in the file
        assert "env_var('POSTGRES_PASSWORD')" in target["password"]
        assert "POSTGRES_DB" in target["dbname"]


# --- 5. deploy ---------------------------------------------------------------------------------


def git(repo: Path, *args: str) -> str:
    """Run git in the small test repository."""
    env = {
        **os.environ,
        "GIT_AUTHOR_NAME": "t",
        "GIT_AUTHOR_EMAIL": "t@example.com",
        "GIT_COMMITTER_NAME": "t",
        "GIT_COMMITTER_EMAIL": "t@example.com",
    }
    done = subprocess.run(
        ["git", *args], check=False, cwd=repo, env=env, capture_output=True, text=True
    )
    assert done.returncode == 0, done.stderr
    return done.stdout.strip()


@pytest.fixture
def repo(tmp_path):
    """A git repository with one commit on main: warehouse/models/a.sql = 'select 1'."""
    repo = tmp_path / "repo"
    (repo / "warehouse" / "models").mkdir(parents=True)
    (repo / "warehouse" / "models" / "a.sql").write_text("select 1\n")
    git(repo, "init", "-q", "-b", "main")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "first")
    return repo


def test_deploy_refuses_a_commit_without_a_passed_check(repo, tmp_path):
    with pytest.raises(SystemExit, match="no record of a passed check"):
        release.deploy(tmp_path / "data", "main", project=repo)


def test_deploy_copies_the_committed_files_and_switches_current(repo, tmp_path):
    data = tmp_path / "data"
    commit = git(repo, "rev-parse", "HEAD")
    release.record_pass(data, commit, {"gates": ""})
    # an edit that is not committed must NOT reach production
    (repo / "warehouse" / "models" / "a.sql").write_text("select 2\n")
    target = release.deploy(data, "main", project=repo)
    assert target.name == commit[:12]
    assert (target / "models" / "a.sql").read_text() == "select 1\n"
    assert release.current_link(data).resolve() == target.resolve()
    info = json.loads((target / "RELEASE.json").read_text())
    assert info["commit"] == commit and info["ci_check"] == "passed"


def test_a_second_deploy_moves_current_and_keeps_the_first_release(repo, tmp_path):
    data = tmp_path / "data"
    first = git(repo, "rev-parse", "HEAD")
    release.record_pass(data, first, {})
    one = release.deploy(data, "main", project=repo)
    (repo / "warehouse" / "models" / "a.sql").write_text("select 2\n")
    git(repo, "commit", "-q", "-am", "second")
    two = release.deploy(data, "main", skip_ci_check=True, project=repo)
    assert release.current_link(data).resolve() == two.resolve()
    assert one.exists()  # the old release stays: going back is one more switch
    assert json.loads((two / "RELEASE.json").read_text())["ci_check"] == "skipped"


def test_publish_state_copies_the_manifest_of_the_current_release(repo, tmp_path):
    data = tmp_path / "data"
    release.record_pass(data, git(repo, "rev-parse", "HEAD"), {})
    target = release.deploy(data, "main", project=repo)
    (target / "target").mkdir()
    (target / "target" / "manifest.json").write_text('{"nodes": {}}')
    path = release.publish_state(data)
    assert path == release.state_dir(data) / "manifest.json"
    assert path.read_text() == '{"nodes": {}}'
    assert json.loads((path.parent / "release.json").read_text())["release"] == target.name


def test_build_and_publish_without_a_release_say_what_to_do(tmp_path):
    with pytest.raises(SystemExit, match="nothing is deployed"):
        release.build(tmp_path / "data")
    with pytest.raises(SystemExit, match="nothing is deployed"):
        release.publish_state(tmp_path / "data")


# --- 6. The commands, and scripts/ci.sh ----------------------------------------------------------


def test_slim_ci_command_defers_to_the_state_and_writes_elsewhere(tmp_path):
    state, out = tmp_path / "state", tmp_path / "work"
    command = release.ci_build_command(WAREHOUSE, out, state)
    assert command[1:4] == ["build", "--target", "ci"]
    i = command.index("--select")
    assert command[i + 1] == "state:modified+"
    assert "--defer" in command
    assert release.BREAKING_CHANGE_IS_AN_ERROR in command
    assert command[command.index("--state") + 1] == str(state)
    assert command[command.index("--target-path") + 1] != str(state)
    full = release.ci_build_command(WAREHOUSE, out, None)
    assert "--defer" not in full and "--select" not in full


def test_run_results_counts_nodes_by_kind(tmp_path):
    results = {
        "elapsed_time": 0.9,
        "results": [
            {"unique_id": "model.orbit_warehouse.dim_seller"},
            {"unique_id": "test.orbit_warehouse.unique_x"},
            {"unique_id": "test.orbit_warehouse.star_reconciles_with_the_shop"},
        ],
    }
    (tmp_path / "run_results.json").write_text(json.dumps(results))
    assert release.run_results(tmp_path) == {
        "nodes": 3,
        "kinds": {"model": 1, "test": 2},
        "elapsed": 0.9,
    }


def test_ci_script_is_valid_bash_and_uses_the_release_module():
    script = PROJECT / "scripts" / "ci.sh"
    assert os.access(script, os.X_OK)
    subprocess.run(["bash", "-n", str(script)], check=True)  # -n: read, do not run
    text = script.read_text()
    for needed in (
        "state:modified+",
        "--defer",
        "--state",
        "drop-ci",
        "trap cleanup EXIT",
        "check-dags",
        "UnversionedBreakingChange",
        "scripts/check_model.sh",
        "scripts/eval_gate.sh --quick",
    ):
        assert needed in text


def test_no_hosted_ci_configuration_in_the_repository():
    # The page SHOWS a GitHub Actions file; it must not exist, or it would run on every push.
    assert not (PROJECT / ".github").exists()
