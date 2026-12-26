#!/usr/bin/env bash
# Orbit's nightly job: load one day of orders (and a new month of rides, if one came), check
# the lake, write the day's report. Iteration 'Run it every night: cron'.
#
# How to run it, from anywhere (cron runs it at night; see pipelines/crontab.txt):
#
#     pipelines/nightly.sh                 # the day before today, on the shop's clock
#     pipelines/nightly.sh 2018-08-03      # one given day (the shop's data ends in 2018)
#     pipelines/nightly.sh 2018-08-03 --force    # again, even if that day is already done
#     echo $?                              # its exit code: 0 = it worked
#
# What the script does:
#     1. Strict mode, a fixed PATH, language and folder: cron starts programs with almost
#        nothing set, so the script sets what it needs itself instead of trusting the caller.
#     2. Works out the LOGICAL DATE: the day of data this run is for. Given as an argument, or
#        else "yesterday" on the shop's clock (America/Sao_Paulo), never the server's.
#     3. Takes the run lock (flock): if another run of this script is still working, this one
#        writes one line and exits with code 75 at once instead of running at the same time.
#     4. Stops with exit code 0 if the day is already done (its marker _SUCCESS exists), so
#        that extra runs later in the night (cheap retries) cost nothing.
#     5. Runs the steps in order, each one's output into the run's own log file; the first step
#        that fails stops the run, and the script ends with THAT step's exit code:
#          pickup   the partner's complete files: landing/ -> the drop folder (landing.py)
#                   (or, with ORBIT_ORDERS_SOURCE=api, fetch the day from the partner's API)
#          expect   the logical date's file must be there; if not: exit code 3
#          orders   the orders pipeline on that file, CSV and Parquet (orders_pipeline.py)
#          rides    each month of rides whose CSV file is newer than its Parquet file in the
#                   lake, or has none (rides_stream.py run --parquet); usually none
#          check    the data test over every day of the orders in the lake (check-output)
#          report   the day's orders and revenue, by DuckDB, into data/reports/ (reports.py)
#     6. Writes the marker data/lake/orders/day=YYYY-MM-DD/_SUCCESS (an empty file) when every
#        step worked: later jobs, and the next runs of this script, check it.
#     7. Adds one line per run to data/logs/nightly.log (the history of runs), and on failure
#        prints ONE line to stderr. Cron e-mails whatever a job prints, so a run that worked
#        sends nothing and a run that failed sends that line (if the server can send mail).
#
# Words used below:
#     shell script   a file of terminal commands that bash runs from top to bottom
#     exit code      the number a program gives back when it ends: 0 = success, 1-255 = a
#                    failure; $? holds the exit code of the command that ran last
#     stdout/stderr  a program's two output streams: normal output, and messages and errors;
#                    > sends stdout to a file, 2>&1 sends stderr where stdout goes
#     logical date   the day of data a run is for, not the day the run happens
#     run lock       a file that only one process at a time can lock; flock does the locking
#     marker file    an empty file whose presence means something ("this day is done")
#
# Settings, all optional (environment variables, with their defaults):
#     ORBIT_DATA=<project>/data       where the landing folder, drops, lake, logs, reports are
#     ORBIT_PYTHON="uv run python"    how to start Python with the project's libraries
#     ORBIT_TZ=America/Sao_Paulo      the clock on which "yesterday" is taken
#     ORBIT_TODAY=                    pretend that today is this day (for practice and tests)
#     ORBIT_ORDERS_SOURCE=landing     where orders come from: landing (files) or api
#     PARTNER_BASE_URL=http://127.0.0.1:8000   the partner's API, for ORBIT_ORDERS_SOURCE=api

# ---- 1. Strict mode and a known environment ----------------------------------------------
# -e: stop at the first command that fails (exit code not 0), instead of going on.
# -u: using a variable that was never set is an error (a typo must not become "").
# -o pipefail: a pipeline (a | b) fails if ANY part fails, not only when the last part does.
set -euo pipefail

# The project folder: the folder above the one this script is in. cron starts jobs in the
# home folder, so every path below is built from this one, never from "where I am".
PROJECT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$PROJECT"
# cron's PATH (the list of folders where the shell looks for programs) is short and does not
# contain ~/.local/bin, where uv is installed; cron reads none of your shell's start files.
export PATH="$HOME/.local/bin:/usr/local/bin:/usr/bin:/bin"
# cron sets no language either; C.UTF-8 gives plain English messages and UTF-8 text.
export LC_ALL=C.UTF-8

DATA="${ORBIT_DATA:-$PROJECT/data}"
LAKE="$DATA/lake"
LOGS="$DATA/logs"
ORBIT_TZ="${ORBIT_TZ:-America/Sao_Paulo}"
SOURCE="${ORBIT_ORDERS_SOURCE:-landing}"
# "uv run python" split into words, so that it can be run as a command: ${PY[@]}.
read -r -a PY <<<"${ORBIT_PYTHON:-uv run python}"

usage() {
    echo "usage: pipelines/nightly.sh [YYYY-MM-DD] [--force]" >&2
}

# ---- 2. The logical date -------------------------------------------------------------------
DAY=""
FORCE=0
for arg in "$@"; do
    case "$arg" in
        --force) FORCE=1 ;;
        -h | --help) usage; exit 0 ;;
        -*) echo "unknown option: $arg" >&2; usage; exit 2 ;;
        *) DAY="$arg" ;;
    esac
done
if [ -z "$DAY" ]; then
    # "Yesterday" on the shop's clock: TZ=... makes `date` use that zone. At 02:00 in Sao
    # Paulo the server (on UTC) already shows 05:00, and at 23:00 in Sao Paulo it shows the
    # next day: taking the day on the server's clock would pick the wrong one.
    DAY="$(TZ="$ORBIT_TZ" date -d "${ORBIT_TODAY:-today} -1 day" +%F)"
fi
# A day must look like 2018-08-03 AND be a real date (date -d refuses 2018-02-30).
if ! [[ "$DAY" =~ ^[0-9]{4}-[0-9]{2}-[0-9]{2}$ ]] || ! date -d "$DAY" >/dev/null 2>&1; then
    echo "not a day: $DAY" >&2
    usage
    exit 2
fi

# ---- 3. The run lock -------------------------------------------------------------------------
mkdir -p "$DATA/run" "$LOGS/nightly"
STARTED="$EPOCHREALTIME"  # seconds since 1970, with decimals (bash 5)
STAMP="$(date -u +%Y-%m-%dT%H:%M:%SZ)"  # when this run started, in UTC: for the logs only
# Open the lock file as file descriptor 9 (a numbered handle on an open file) for the whole
# script. flock --nonblock 9 tries to lock it and fails at once if another process holds the
# lock. The lock belongs to the open file: when the script ends in any way, even killed with
# kill -9, the operating system closes the file and the lock is gone. No stale lock to clean.
exec 9>"$DATA/run/nightly.lock"
if ! flock --nonblock 9; then
    echo "$STAMP day=$DAY status=locked exit=75 step=lock seconds=0.0" >>"$LOGS/nightly.log"
    echo "nightly: another run still holds the lock ($DATA/run/nightly.lock); day=$DAY not run" >&2
    exit 75  # 75 = "temporary failure, try again later" (EX_TEMPFAIL in sysexits.h)
fi

# ---- The run's log, and what happens at the end ---------------------------------------------
RUN_LOG="$LOGS/nightly/$(date -u +%Y%m%dT%H%M%SZ)_$DAY.log"
STEP="start"
MARKER="$LAKE/orders/day=$DAY/_SUCCESS"

say() {
    # One line into the run's log; also on the screen when a person runs the script in a
    # terminal (-t 1: stdout is a terminal). Under cron nothing is printed, so nothing is mailed.
    local line
    line="$(date -u +%H:%M:%S) $*"
    echo "$line" >>"$RUN_LOG"
    if [ -t 1 ]; then echo "$line"; fi
}

seconds_since() {
    # Seconds since $1 (an $EPOCHREALTIME value), with one decimal; awk does the arithmetic.
    awk -v start="$1" -v now="$EPOCHREALTIME" 'BEGIN { printf "%.1f", now - start }'
}

finish() {
    # Runs when the script ends, however it ends (trap ... EXIT below). $? is the exit code.
    local code=$? status=ok
    if [ "$code" -ne 0 ]; then status=failed; fi
    if [ "$STEP" = "skipped" ]; then status=skipped; fi
    # The history of runs: one line per run, added to the end.
    echo "$STAMP day=$DAY status=$status exit=$code step=$STEP seconds=$(seconds_since "$STARTED") log=$RUN_LOG" \
        >>"$LOGS/nightly.log"
    say "end: status=$status exit=$code"
    if [ "$code" -ne 0 ]; then
        # The one line that cron mails (stderr is not a terminal under cron, so say() is quiet).
        echo "nightly FAILED: day=$DAY step=$STEP exit=$code log=$RUN_LOG" >&2
    fi
}
trap finish EXIT

step() {
    # Run one step: step NAME COMMAND [ARGUMENTS...]. Its stdout and stderr go into the run's
    # log. If it fails, stop the whole script with the step's own exit code.
    STEP="$1"
    shift
    local started="$EPOCHREALTIME"
    say "step $STEP: start"
    if "$@" >>"$RUN_LOG" 2>&1; then
        say "step $STEP: ok ($(seconds_since "$started") s)"
    else
        local code=$?  # the exit code of the command in the if, kept before anything else runs
        say "step $STEP: FAILED with exit code $code"
        exit "$code"  # the trap above writes the history line and the stderr line
    fi
}

say "start: day=$DAY source=$SOURCE force=$FORCE user=$(id -un) pid=$$ data=$DATA"
say "environment: TZ of the day=$ORBIT_TZ server clock=$(date '+%Y-%m-%d %H:%M %Z') PATH=$PATH"

# ---- 4. Already done? ------------------------------------------------------------------------
if [ -e "$MARKER" ] && [ "$FORCE" -eq 0 ]; then
    STEP="skipped"
    say "day $DAY is already done ($MARKER exists); nothing to do (--force runs it again)"
    exit 0
fi
rm -f "$MARKER"  # from here on the day counts as not done, until every step has worked

# ---- 5. The steps ----------------------------------------------------------------------------
if [ "$SOURCE" = "api" ]; then
    DROPS="$DATA/drops/orders_api"
    step fetch "${PY[@]}" -m orbit.pipelines.orders_api --log-file "$LOGS/orders_api.log" \
        fetch "$DAY" --base-url "${PARTNER_BASE_URL:-http://127.0.0.1:8000}" --drops "$DROPS"
elif [ "$SOURCE" = "landing" ]; then
    DROPS="$DATA/drops/orders"
    step pickup "${PY[@]}" -m orbit.pipelines.landing --log-file "$LOGS/landing.log" \
        pickup --landing "$DATA/landing/orders" --drops "$DROPS"
else
    echo "unknown ORBIT_ORDERS_SOURCE: $SOURCE (use landing or api)" >&2
    exit 2
fi

step expect "${PY[@]}" -m orbit.pipelines.landing --log-file "$LOGS/landing.log" \
    expect "$DAY" --drops "$DROPS"

step orders "${PY[@]}" -m orbit.pipelines.orders_pipeline --log-file "$LOGS/orders_pipeline.log" \
    run "$DROPS/orders_$DAY.csv" --lake "$LAKE" --parquet

# A month of rides is new when its CSV file exists and the lake has no Parquet file for it, or
# an older one (-nt: "newer than", by the time each file was last changed).
for csv in "$DATA"/raw/taxi/yellow_tripdata_????-??.csv; do
    [ -e "$csv" ] || continue  # no file matched: bash leaves the pattern itself in $csv
    month="${csv##*_}"         # .../yellow_tripdata_2019-01.csv -> 2019-01.csv
    month="${month%.csv}"      # -> 2019-01
    if [ ! -e "$LAKE/rides/month=$month/rides.parquet" ] || [ "$csv" -nt "$LAKE/rides/month=$month/rides.parquet" ]; then
        step "rides-$month" "${PY[@]}" -m orbit.pipelines.rides_stream \
            --log-file "$LOGS/rides_stream.log" run "$csv" --lake "$LAKE" --parquet
    else
        say "rides $month: already in the lake, nothing to do"
    fi
done

step check "${PY[@]}" -m orbit.pipelines.orders_pipeline --log-file "$LOGS/orders_pipeline.log" \
    check-output --lake "$LAKE"

daily_report() {
    # The day's orders, items and revenue, by DuckDB on the lake's Parquet files, written to
    # data/reports/orders_YYYY-MM-DD.txt: first under a temporary name, then renamed (mv in
    # one folder is a rename, so a reader never sees half a report).
    # Every command ends with "|| return": step() runs this function inside an `if`, and there
    # bash switches set -e off, so a failure would otherwise go unnoticed.
    local out="$DATA/reports/orders_$DAY.txt"
    mkdir -p "$DATA/reports" || return
    "${PY[@]}" -m orbit.pipelines.reports sql "
        SELECT day, count(DISTINCT order_id) AS orders, count(*) AS items,
               sum(item_total) AS revenue
        FROM orders WHERE day = DATE '$DAY' GROUP BY day" --lake "$LAKE" >"$out.tmp" || return
    mv "$out.tmp" "$out" || return
    cat "$out"  # into the run's log too
}
step report daily_report

# ---- 6. The day is done ----------------------------------------------------------------------
touch "$MARKER"
STEP="done"
say "day $DAY done: marker $MARKER"
