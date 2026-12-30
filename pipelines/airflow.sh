#!/usr/bin/env bash
# Orbit's Airflow: its settings, and the commands that start and stop it ('Airflow: the first DAG').
# 'Run for a date: backfill and catchup' added the command backfill.
# 'Retries, alerts and limits' added the pool orbit_lake (init) and the failure settings.
# 'Passing data and waiting for events' added ORBIT_LAB_DAGS and the waiting settings.
# The ONE place where Airflow is set up: later pages add their settings here.
#
# How to run it, from anywhere:
#
#     pipelines/airflow.sh init       # once: the database `airflow` and Airflow's tables in it
#     pipelines/airflow.sh start      # start Airflow's four programs in the background
#     pipelines/airflow.sh status     # which of them are running, and is the web page up?
#     pipelines/airflow.sh stop       # stop them all
#     pipelines/airflow.sh dags list  # anything else is an `airflow` command, with these settings
#     pipelines/airflow.sh backfill 2018-01-01 2018-03-31 --max-active-runs 4   # days of data
#     source pipelines/airflow.sh     # only set the settings in your own shell (then: uv run airflow ...)
#
# What the script does:
#     1. Sets Airflow's settings as environment variables. Airflow reads a variable named
#        AIRFLOW__SECTION__KEY as the setting `key` of the section [section] of airflow.cfg (its
#        settings file), and a variable wins over the file. So everything Orbit changes is
#        here, in git, and data/airflow/airflow.cfg keeps Airflow's own defaults.
#     2. init: creates the database `airflow` in the PostgreSQL container if it is missing
#        (orbit.pipelines.airflow_setup), then `airflow db migrate` creates or updates
#        Airflow's tables in it, then `airflow pools set` creates (or resizes) the pool
#        orbit_lake: ORBIT_LAKE_SLOTS slots (default 4) for the tasks that work on the lake
#        (`orders`, `check`), shared by every DAG. Running init again is safe.
#     3. start: creates the pool orbit_lake if it is missing (without it, `orders` and
#        `check` would never start), then starts each program of Airflow as a background
#        process in its own process group, writes its process id into
#        data/airflow/run/NAME.pid and its output into data/airflow/run/NAME.log, then waits
#        until the web page answers:
#          api-server     the web page and the REST API, and the API through which running
#                         tasks report to Airflow (http://127.0.0.1:8080)
#          scheduler      decides what should run now, and hands it to the executor (here the
#                         LocalExecutor, which runs each task as a process on this computer)
#          dag-processor  reads the DAG files in pipelines/dags/ and stores what it finds in
#                         the metadata database
#          triggerer      waits for events on behalf of "deferred" tasks and asset watchers,
#                         and runs the nightly DAG's deadline callback ('Passing data and
#                         waiting for events' measured why `expect` does not defer)
#     4. stop: sends each process group the signal TERM (please finish), waits up to 30 s,
#        then KILL (stop now) for anything still there.
#     5. backfill FIRST LAST [OPTIONS]: one run of the nightly DAG for every day of data from
#        FIRST to LAST. It asks orbit.pipelines.backfill for the window that Airflow needs
#        (the runs for those days are due at 02:00 of the days AFTER them, on the shop's
#        clock), then runs `airflow backfill create --dag-id nightly --from-date ...
#        --to-date ... OPTIONS`. Useful OPTIONS: --dry-run (only list the runs),
#        --max-active-runs N (at most N runs of the backfill at once; default 10),
#        --reprocess-behavior none|failed|completed (what to do with days that already have a
#        run; default none = skip them), --run-backwards (newest day first).
#        `backfill create ...`, `backfill list` etc. (no day after the word) go to Airflow.
#     6. Anything else: runs `uv run airflow ARGUMENTS` with these settings.
#
# Words used below:
#     AIRFLOW_HOME        Airflow's folder: airflow.cfg, the logs of every task, run/ (ours)
#     metadata database   Airflow's own database: every DAG, every run, every task and its state
#     executor            the part of the scheduler that decides HOW a task is run (a local
#                         process, a Celery worker, a Kubernetes pod...)
#     process group       a process and the processes it starts; one signal reaches all of them
#     pid                 process id, the number of a running program
#
# Settings you may set before the command (environment variables, with their defaults):
#     AIRFLOW_HOME=<project>/data/airflow     Airflow's folder (git ignores data/)
#     AIRFLOW_DB=airflow                      the database for Airflow's tables, in the same
#                                             container as the shop (never `orbit`)
#     AIRFLOW__API__PORT=8080                 the port of the web page
#     ORBIT_DATA, ORBIT_TODAY, ...            the settings of pipelines/nightly.sh: the tasks
#                                             inherit them from `start` (or from `dags test`);
#                                             a backfill run ignores ORBIT_TODAY
#     ORBIT_LAB_DAGS=                         practice: a second folder of DAG files (a lab's
#                                             dags/), read next to pipelines/dags
#     ORBIT_WAIT_POKE=300, ORBIT_WAIT_TIMEOUT=10800
#                                             how often `expect` checks for the day's file, and
#                                             how long it waits in all, in seconds
#     ORBIT_SOURCE_SLOTS=1                    how many `pickup` tasks (the ones that touch the
#                                             partner's files or API) may run at once, over
#                                             all runs of the nightly DAG
#     ORBIT_LAKE_SLOTS=4                      the size of the pool orbit_lake, set by init
#                                             (start creates the pool if it is missing)
#     ORBIT_ALERT_URL=                        where alerts for a person are posted (a webhook);
#                                             empty: only data/logs/alerts.jsonl
#     ORBIT_RETRIES=3, ORBIT_RETRY_DELAY=300, ORBIT_MAX_RETRY_DELAY=3600,
#     ORBIT_TASK_TIMEOUT=1800, ORBIT_RUN_DEADLINE=14400
#                                             retries, pauses, time limits and the deadline of
#                                             the nightly DAG, in seconds
#                                             (src/orbit/pipelines/nightly_policy.py)

# A sourced script must not switch strict mode on in the caller's shell; run directly, it does.
if [[ "${BASH_SOURCE[0]}" == "$0" ]]; then
    set -euo pipefail
fi

# ---- 1. The settings ---------------------------------------------------------------------------
_ORBIT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"   # the project folder (~/orbit)
export PATH="$HOME/.local/bin:$PATH"                          # where uv is installed

export AIRFLOW_HOME="${AIRFLOW_HOME:-$_ORBIT/data/airflow}"
# Where Airflow looks for DAG files: our folder in git, not $AIRFLOW_HOME/dags.
export AIRFLOW__CORE__DAGS_FOLDER="$_ORBIT/pipelines/dags"
# Practice only ('Passing data and waiting for events'): ORBIT_LAB_DAGS=<folder> adds a second
# "bundle" (Airflow 3's name for a source of DAG files) next to pipelines/dags, so that the DAGs
# of a lab run on the real scheduler while the lab lasts. Unset (the default): only our folder.
if [[ -n "${ORBIT_LAB_DAGS:-}" ]]; then
    _LAB_DAGS="$(cd "$_ORBIT" && realpath "$ORBIT_LAB_DAGS")"
    _BUNDLE=airflow.dag_processing.bundles.local.LocalDagBundle
    export AIRFLOW__DAG_PROCESSOR__DAG_BUNDLE_CONFIG_LIST="[{\"name\": \"dags-folder\", \"classpath\": \"$_BUNDLE\", \"kwargs\": {}}, {\"name\": \"lab\", \"classpath\": \"$_BUNDLE\", \"kwargs\": {\"path\": \"$_LAB_DAGS\"}}]"
fi
# Airflow comes with about 90 example DAGs; we want only ours on the web page.
export AIRFLOW__CORE__LOAD_EXAMPLES=False
# The executor: LocalExecutor runs each task as a process on this computer, up to
# [core] parallelism (32) at once. It is Airflow's default; written here so that it is visible.
export AIRFLOW__CORE__EXECUTOR=LocalExecutor
# The web page and the API listen on this computer only (127.0.0.1), not on the network.
export AIRFLOW__API__HOST=127.0.0.1
export AIRFLOW__API__PORT="${AIRFLOW__API__PORT:-8080}"
# A new DAG starts paused: it runs on its schedule only after `dags unpause` (the default).
export AIRFLOW__CORE__DAGS_ARE_PAUSED_AT_CREATION=True
# The metadata database: PostgreSQL, a database of its own (docs/decisions/0007-*.md). The
# address holds the password from .env, so it is read into the variable and never printed.
# Set AIRFLOW__DATABASE__SQL_ALCHEMY_CONN yourself to use another database.
if [[ -z "${AIRFLOW__DATABASE__SQL_ALCHEMY_CONN:-}" ]]; then
    AIRFLOW__DATABASE__SQL_ALCHEMY_CONN="$(cd "$_ORBIT" && uv run --quiet python -m orbit.pipelines.airflow_setup db-url)"
    export AIRFLOW__DATABASE__SQL_ALCHEMY_CONN
fi

# Sourced: the settings are set; stop here, whatever the arguments.
if [[ "${BASH_SOURCE[0]}" != "$0" ]]; then
    return 0
fi

cd "$_ORBIT"
RUN="$AIRFLOW_HOME/run"                                       # our pid files and outputs
COMPONENTS=(api-server scheduler dag-processor triggerer)
HEALTH="http://127.0.0.1:$AIRFLOW__API__PORT/api/v2/monitor/health"

running() {
    # Is the program NAME running? Yes if its pid file exists and that process is alive
    # (kill -0 sends no signal; it only checks that the process exists).
    local pidfile="$RUN/$1.pid"
    [[ -f "$pidfile" ]] && kill -0 "$(cat "$pidfile")" 2>/dev/null
}

case "${1:-}" in
    # ---- 2. init -------------------------------------------------------------------------------
    init)
        uv run python -m orbit.pipelines.airflow_setup create-db
        uv run airflow db migrate
        # The pool of the lake's tasks: a name, a number of slots, a description.
        uv run airflow pools set orbit_lake "${ORBIT_LAKE_SLOTS:-4}" \
            "orders and check of the nightly DAG: tasks that read and write the lake"
        ;;

    # ---- 3. start ------------------------------------------------------------------------------
    start)
        mkdir -p "$RUN"
        # The pool of the lake's tasks must exist, or orders and check wait in "scheduled"
        # forever, with only a warning in the scheduler's log ('Retries, alerts and limits'
        # saw it). Create it if it is missing; a pool that exists keeps its size.
        uv run airflow pools get orbit_lake >/dev/null 2>&1 ||
            uv run airflow pools set orbit_lake "${ORBIT_LAKE_SLOTS:-4}" \
                "orders and check of the nightly DAG: tasks that read and write the lake" >/dev/null
        for name in "${COMPONENTS[@]}"; do
            if running "$name"; then
                echo "$name: already running (pid $(cat "$RUN/$name.pid"))"
                continue
            fi
            # setsid: the program gets a process group of its own, so that stop reaches it and
            # every process it starts (uv, airflow, the task processes). nohup: it keeps
            # running when the terminal closes. & : in the background; $! is its pid.
            setsid nohup uv run airflow "$name" >"$RUN/$name.log" 2>&1 &
            echo $! >"$RUN/$name.pid"
            echo "$name: started (pid $!, output in $RUN/$name.log)"
        done
        # Wait until the web page answers (at most 120 s), and say how long it took.
        started=$EPOCHREALTIME
        for _ in $(seq 240); do
            if curl -fsS "$HEALTH" >/dev/null 2>&1; then
                awk -v a="$started" -v b="$EPOCHREALTIME" \
                    'BEGIN { printf "api-server answers after %.1f s: http://127.0.0.1:'"$AIRFLOW__API__PORT"'\n", b - a }'
                exit 0
            fi
            sleep 0.5
        done
        echo "api-server does not answer at $HEALTH; read $RUN/api-server.log" >&2
        exit 1
        ;;

    # ---- status --------------------------------------------------------------------------------
    status)
        for name in "${COMPONENTS[@]}"; do
            if running "$name"; then echo "$name: running (pid $(cat "$RUN/$name.pid"))"
            else echo "$name: stopped"; fi
        done
        # The health page says what the api-server knows of the others (their last heartbeat).
        curl -fsS "$HEALTH" 2>/dev/null && echo || echo "api-server: no answer at $HEALTH"
        ;;

    # ---- 4. stop -------------------------------------------------------------------------------
    stop)
        for name in "${COMPONENTS[@]}"; do
            if running "$name"; then
                # kill -- -PID: the minus sends the signal to the whole process group PID.
                kill -TERM -- "-$(cat "$RUN/$name.pid")" 2>/dev/null || true
            fi
        done
        for _ in $(seq 60); do   # wait up to 30 s for all of them to finish
            alive=0
            for name in "${COMPONENTS[@]}"; do running "$name" && alive=1; done
            [[ $alive -eq 0 ]] && break
            sleep 0.5
        done
        for name in "${COMPONENTS[@]}"; do
            if running "$name"; then
                kill -KILL -- "-$(cat "$RUN/$name.pid")" 2>/dev/null || true
                echo "$name: killed"
            else
                echo "$name: stopped"
            fi
            rm -f "$RUN/$name.pid"
        done
        ;;

    "" | -h | --help)
        sed -n '2,15p' "$0"    # the lines "How to run it" at the top of this file
        ;;

    # ---- 5. backfill FIRST LAST: days of data -> the window of `airflow backfill create` --------
    backfill)
        if [[ "${2:-}" =~ ^[0-9]{4}-[0-9]{2}-[0-9]{2}$ ]]; then
            if [[ ! "${3:-}" =~ ^[0-9]{4}-[0-9]{2}-[0-9]{2}$ ]]; then
                echo "usage: pipelines/airflow.sh backfill FIRST_DAY LAST_DAY [options]" >&2
                exit 2
            fi
            # Two moments on the shop's clock, such as 2018-01-02T00:00:00-02:00.
            window="$(uv run --quiet python -m orbit.pipelines.backfill window "$2" "$3")"
            read -r from to <<<"$window"
            echo "days of data $2 to $3: runs due from $from to $to" >&2
            exec uv run airflow backfill create --dag-id nightly \
                --from-date "$from" --to-date "$to" "${@:4}"
        fi
        exec uv run airflow "$@"    # backfill create/list/...: Airflow's own commands
        ;;

    # ---- 6. any other airflow command ----------------------------------------------------------
    *)
        exec uv run airflow "$@"
        ;;
esac
