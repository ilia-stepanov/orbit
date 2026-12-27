#!/usr/bin/env bash
# The check of the late-delivery model before every change ('Tests for machine learning code').
#
# How to run it, from anywhere inside the project:
#
#     scripts/check_model.sh            # the full check: the shop's database must be running
#     scripts/check_model.sh --no-db    # without a database: its tests are skipped, and said so
#
# scripts/eval_gate.sh runs it first, so the git hook of 'The eval harness and the gate'
# (a pre-push hook that runs scripts/eval_gate.sh --quick) runs it before every push.
#
# What it does:
#     1. It goes to the project folder and, in the full check, makes sure the database
#        answers: a test that is skipped is not a test that passed.
#     2. It runs the linter and the formatter check (ruff) on the model's code and tests.
#     3. It runs every test of the model, tests/test_delivery_*.py: the older ones, the data
#        tests, the training-code tests on made-up orders and the behavior tests of the
#        finished model on the real exam. With ORBIT_REQUIRE_DB=1 a database test that
#        cannot reach the database fails instead of being skipped.
#     4. It ends with an exit status: 0 = every check passed, 1 = a check failed (the failing
#        tests are printed), 2 = the check cannot run (the database does not answer).
#
# Words used below:
#     exit status         the number a program gives back when it ends; 0 means success
#     set -euo pipefail   stop at the first command that fails, treat an unset variable as
#                         an error, and let a failure inside a pipe (a | b) count too
#     ${1:-}              the first word after the command, or nothing when there is none
#     > /dev/null 2>&1    throw away what a command prints, its errors included

set -euo pipefail

# 1. Go to the top folder of the project (git knows where it is), and check the database.
cd "$(git rev-parse --show-toplevel)"
MODE="${1:-}"  # "--no-db" or nothing
if [ "$MODE" != "--no-db" ]; then
    # connect() reads the password from .env; connect_timeout=2: give up after 2 seconds
    if ! uv run python -c "from orbit.data.shop_db import connect; connect(connect_timeout=2).close()" \
        > /dev/null 2>&1; then
        echo "model check: the shop's database does not answer; start it, or use --no-db." >&2
        exit 2
    fi
    export ORBIT_REQUIRE_DB=1  # from here on, a database test may not skip itself
fi

# 2. The machines check the style first: it takes a tenth of a second.
uv run ruff check src/orbit/models tests/test_delivery_*.py
uv run ruff format --check src/orbit/models tests/test_delivery_*.py

# 3. and 4. Every test of the model. -q: one character per test; -rs: list skipped tests
#    with their reason at the end, so a skip is never silent. When a test fails, pytest ends
#    with status 1 and set -e makes it this script's status.
uv run pytest -q -rs tests/test_delivery_*.py
