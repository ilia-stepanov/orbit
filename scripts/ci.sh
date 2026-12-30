#!/usr/bin/env bash
# Orbit's continuous integration on our own server: every check a change must pass before it
# is reviewed and released ('CI/CD for data'). It starts from the gate of 'The eval harness
# and the gate' (scripts/eval_gate.sh) and adds the data platform: the DAG files and dbt.
#
# How to run it, from anywhere inside the project, on the branch of your change, with the
# shop's database running:
#
#     scripts/ci.sh            # every check; dbt builds only what the change touches (slim CI)
#     scripts/ci.sh --full     # the same, but dbt builds the whole project
#     echo $?                  # 0 = every check passed, 1 = a check failed, 2 = cannot run
#
# What it does (each step prints its name and how long it took):
#     0. Goes to the project folder, notes the commit and the branch, and lists the files the
#        change touches: everything that differs from the point where the branch left main
#        (committed or not), and new files.
#     1. ruff: the linter and the formatter check, on the whole project.
#     2. The unit tests: pytest on tests/ (ORBIT_CI_TESTS can name fewer). A test that needs
#        the database skips itself when it cannot reach it, so the database is checked first.
#     3. The DAG files: Airflow's DagBag reads every file of pipelines/dags/; one import error
#        fails CI (a broken DAG file makes the DAG disappear from Airflow without a word).
#     4. dbt parse: reads the whole dbt project and checks it, without the database (a wrong
#        ref(), a broken YAML file, a Jinja mistake stop here, in a few seconds).
#     5. dbt build, slim: the models the change modified compared with production, and every
#        model, test and snapshot built from them (--select state:modified+), into throwaway
#        schemas ci_<commit>_<number>; what the change did not touch is read from production
#        (--defer). A change that removes or retypes a column of a contracted model fails
#        here too. Production's manifest is data/warehouse/prod-manifest/manifest.json, kept
#        by the release step (orbit.pipelines.release publish-state). Without it, or with
#        --full, dbt builds the whole project. The throwaway schemas are dropped at the end,
#        whether the build passed or not.
#     6. The slow checks that only some changes need (orbit.pipelines.release gates):
#        - the model's check, scripts/check_model.sh, when the change touches the
#          late-delivery model: the database, no model server, 10 to 15 seconds;
#        - the exam of the assistant, scripts/eval_gate.sh --quick, when it touches the
#          assistant (src/orbit/llm, retrieval, serving, evals, the folder evals/): it needs
#          the model server; without it CI ends with 2, unless ORBIT_CI_SKIP_EXAM=1 says to
#          skip the exam on purpose (printed, and the commit is then not recorded as passed).
#        A change of pyproject.toml or uv.lock (the libraries) needs both.
#     7. When everything passed and nothing is uncommitted, writes down that this commit passed
#        (data/ci/passed/<commit>.json): `release deploy` releases only such commits.
#
# Words used below:
#     exit status         the number a program gives back when it ends; 0 means success
#     set -euo pipefail   stop at the first command that fails, treat an unset variable as
#                         an error, and let a failure inside a pipe (a | b) count too
#     trap ... EXIT       run a command when the script ends, however it ends (the cleanup)
#     merge-base          the last commit that the branch and main have in common
#     $$                  the process id of this script: a number nobody else has right now
#     ${NAME:-x}          the value of the variable NAME, or x when it is not set
#
# Settings, as environment variables (each has a default):
#     ORBIT_CI_BASE       the branch a change is compared with (default main)
#     ORBIT_CI_TESTS      what pytest runs (default tests/)
#     ORBIT_CI_SKIP_EXAM  1 = skip the exam when the change needs it (default: not set)
#     ORBIT_DATA          the data folder with production's manifest (default data/)
#     POSTGRES_DB         the database (default: the one in .env); prod and CI live in it

set -euo pipefail

# 0. The project folder, the change, and the settings.
cd "$(git rev-parse --show-toplevel)"
MODE="${1:-}"  # "--full" or nothing
BASE="${ORBIT_CI_BASE:-main}"
DATA="${ORBIT_DATA:-data}"
STATE="$DATA/warehouse/prod-manifest"
COMMIT="$(git rev-parse HEAD)"
BRANCH="$(git rev-parse --abbrev-ref HEAD)"
# --porcelain: one short line per file that is changed and not committed (empty = clean)
DIRTY="$(git status --porcelain)"
# The files the change touches: against the merge-base with main (committed and uncommitted
# changes of files git knows), plus new files git does not know yet (but not ignored ones).
CHANGED="$( { git diff --name-only "$(git merge-base "$BASE" HEAD)"; \
              git ls-files --others --exclude-standard; } | sort -u)"
echo "ci: commit ${COMMIT:0:7} on ${BRANCH}, $(echo "$CHANGED" | grep -c . || true) files" \
     "changed since ${BASE}${DIRTY:+ (with uncommitted changes)}"

# Two small helpers. elapsed: the seconds since a moment taken with `date +%s.%N` (seconds
# with nine decimals), with one decimal; awk does the subtraction, which bash cannot.
# step: run one step, print its name and its time, and stop CI when it fails. "$@" is the
# command; the status of a failed step becomes the status of the script.
elapsed() { awk -v a="$1" -v b="$(date +%s.%N)" 'BEGIN { printf "%.1f", b - a }'; }
STARTED_ALL=$(date +%s.%N)
step() {
    local name="$1"; shift
    local started; started=$(date +%s.%N)
    echo "--- ci: ${name}"
    if "$@"; then
        echo "--- ci: ${name} passed in $(elapsed "$started") s"
    else
        local status=$?
        printf -- "--- ci: %s FAILED (exit status %d)\n" "$name" "$status"
        exit "$status"
    fi
}

# The database must answer: without it the database tests would skip themselves, and a skip
# is not a pass. connect_timeout=2: give up after 2 seconds.
if ! uv run python -c "from orbit.data.shop_db import connect; connect(connect_timeout=2).close()" \
    > /dev/null 2>&1; then
    echo "ci: the shop's database does not answer; start it first." >&2
    exit 2
fi

# Airflow writes its logs into AIRFLOW_HOME when it is imported: the project's data/airflow
# unless you set another folder, as the tests do.
export AIRFLOW_HOME="${AIRFLOW_HOME:-$PWD/data/airflow}"

# 1. The style, in a tenth of a second.
step "ruff" bash -c "uv run ruff check . && uv run ruff format --check ."

# 2. The unit tests. -q: one character per test; -rs: list skipped tests with their reason.
#    -p no:cacheprovider: leave no .pytest_cache behind. ORBIT_CI_TESTS is left unquoted on
#    purpose, so that it can name several files.
step "unit tests" uv run pytest -q -rs -p no:cacheprovider ${ORBIT_CI_TESTS:-tests/}

# 3. The DAG files load.
step "DAG files" uv run python -m orbit.pipelines.release check-dags

# 4. and 5. dbt. Everything dbt writes goes into a temporary folder (not warehouse/target,
#    and above all not the state folder, whose manifest dbt must compare with).
WORK="$(mktemp -d)"
SCHEMA="$(uv run python -m orbit.pipelines.release ci-schema "$COMMIT" $$)"
export ORBIT_CI_SCHEMA="$SCHEMA"  # profiles.yml: the target ci builds into this schema
cleanup() {
    # Drop the throwaway schemas and the temporary folder, whatever happened before.
    uv run python -m orbit.pipelines.release drop-ci "$SCHEMA" || true
    rm -rf "$WORK"
}
trap cleanup EXIT

DBT=(uv run dbt --no-use-colors)
DIRS=(--project-dir warehouse --profiles-dir warehouse --target-path "$WORK/target"
      --log-path "$WORK/logs")
step "dbt parse" "${DBT[@]}" parse --target ci "${DIRS[@]}" --quiet

if [ "$MODE" != "--full" ] && [ -f "$STATE/manifest.json" ]; then
    # Slim CI: what changed, and what is built from it; the rest is read from production.
    # --warn-error-options: dbt only WARNS when a change removes a column of a contracted
    #    model or changes its type (a "breaking change": the readers of that column break);
    #    in CI that warning becomes an error.
    step "dbt build, slim, into ${SCHEMA}" "${DBT[@]}" build --target ci "${DIRS[@]}" \
        --select "state:modified+" --defer --state "$STATE" \
        --warn-error-options '{"error": ["UnversionedBreakingChange"]}'
else
    [ "$MODE" = "--full" ] || echo "ci: no production manifest in $STATE: building everything"
    step "dbt build, full, into ${SCHEMA}" "${DBT[@]}" build --target ci "${DIRS[@]}"
fi

# 6. The slow checks that this change needs.
GATES="$(echo "$CHANGED" | uv run python -m orbit.pipelines.release gates)"
SKIPPED=""
case " $GATES " in
    *" exam "*)
        if [ "${ORBIT_CI_SKIP_EXAM:-}" = "1" ]; then
            echo "--- ci: the exam of the assistant SKIPPED on purpose (ORBIT_CI_SKIP_EXAM=1)"
            SKIPPED="exam"
            step "model check" scripts/check_model.sh
        else
            # eval_gate.sh checks the model server itself and ends with 2 when it is down.
            step "exam of the assistant (model server needed)" scripts/eval_gate.sh --quick
        fi ;;
    *" model "*)
        step "model check (no model server needed)" scripts/check_model.sh ;;
    *)
        echo "--- ci: no change to the late-delivery model or the assistant: no slow checks" ;;
esac

# 7. Write down the pass, only for a commit with nothing uncommitted and nothing skipped:
#    a record must describe exactly the files that a deploy of this commit will release.
echo "ci: every check passed in $(elapsed "$STARTED_ALL") s"
if [ -z "$DIRTY" ] && [ -z "$SKIPPED" ]; then
    uv run python -m orbit.pipelines.release record-pass "$COMMIT" \
        --summary "{\"branch\": \"$BRANCH\", \"gates\": \"$GATES\", \"mode\": \"${MODE:-slim}\"}"
else
    echo "ci: not recorded as passed (uncommitted changes or a skipped check): commit, run again"
fi
