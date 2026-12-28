#!/usr/bin/env bash
# The gate on our own server: run the exam on the code as it is now, and compare it with the
# baseline ('The eval harness and the gate').
#
# How to run it, from anywhere inside the project, with the model server running:
#
#     scripts/eval_gate.sh            # the whole exam: 50 cases, both rubrics
#     scripts/eval_gate.sh --quick    # the dev part, correctness only (what the hook runs)
#
# What it does:
#     0. It runs the check of the late-delivery model first, scripts/check_model.sh ('Tests
#        for machine learning code'): linter, data tests, training-code tests and behavior
#        tests, 10 to 15 seconds, no model server needed. If that check fails (1) or cannot
#        run because the shop's database is down (2), the gate stops here with the same
#        status, before the slower exam. With ORBIT_GATE_NO_DB=1 it runs the check with
#        --no-db instead: the tests that need the database are skipped and listed at the
#        end, and the gate goes on to the exam.
#     1. It goes to the project folder and checks that the model server answers.
#     2. It runs the exam with the harness and writes the candidate's scorecard into
#        data/evals/ (git ignores that folder, so a candidate never lands in a commit).
#        Answers and grades whose requests did not change are reused from the cache.
#     3. It runs the gate: the rules of evals/gate.toml, the candidate against the baseline
#        in evals/reports/scorecard-baseline.json.
#     4. It ends with the gate's exit status: 0 = accepted, 1 = turned away (the failing
#        rules are printed), 2 = the scorecards could not be compared or the server is down.
#        A git hook that runs this script stops the push when the status is not 0.
#
# Words used below:
#     exit status   the number a program gives back when it ends; 0 means success
#     set -euo pipefail   stop at the first command that fails, treat an unset variable as
#                   an error, and let a failure inside a pipe (a | b) count too
#     ${NAME:-x}    the value of the variable NAME, or x when it is not set
#
# Settings, as environment variables (each has a default):
#     ORBIT_EVAL_SERVER   the model server (default http://127.0.0.1:8000)
#     ORBIT_EVAL_GPU      the graphics card for the embedding model of the search (default 0)
#     ORBIT_GATE_NO_DB    1 = check the model without the shop's database, on purpose, for a
#                         day when it is stopped (default: not set, the database must answer)

set -euo pipefail

# 1. Go to the top folder of the project (git knows where it is).
cd "$(git rev-parse --show-toplevel)"

# 0. The model's own check, before anything that needs the model server. set -e stops the
#    gate here when it fails, and the shell gives back its status (1 or 2). ${VAR:+x} gives
#    x only when VAR is set and not empty, so the check gets --no-db only on request.
scripts/check_model.sh ${ORBIT_GATE_NO_DB:+--no-db}

# 1. (continued) Check the server.
SERVER="${ORBIT_EVAL_SERVER:-http://127.0.0.1:8000}"
GPU="${ORBIT_EVAL_GPU:-0}"
MODE="${1:-}"  # "--quick" or nothing
# curl -sf: quiet, and fail (status not 0) when the server does not answer with success
if ! curl -sf "$SERVER/health" > /dev/null; then
    echo "eval gate: the model server at $SERVER does not answer; start it first." >&2
    exit 2
fi

# 2. The exam on the code as it is now. $MODE is left unquoted on purpose: when it is
#    empty, no empty argument is passed.
CANDIDATE="data/evals/scorecard-candidate.json"
CUDA_VISIBLE_DEVICES="$GPU" uv run python -m orbit.evals.harness --server "$SERVER" \
    run --name candidate --out "$CANDIDATE" $MODE

# 3. and 4. The gate. Its exit status becomes this script's exit status (set -e stops here
#    on 1 or 2, and the shell gives back that same number).
uv run python -m orbit.evals.harness gate baseline "$CANDIDATE"
