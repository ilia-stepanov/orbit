# 092 · Run it every night: cron

`DE` · `Build` · [Phase 08: The first pipeline](README.md) · 30 minutes

**Goal:** make the server start Orbit's pipeline every night by itself. Write one shell script, `pipelines/nightly.sh`, that picks up the partner's new files, loads the day's orders, adds a new month of rides when one comes, checks the lake and writes the day's report, stopping at the first failure with an exit code that says what went wrong. Give it a run lock, so that two runs cannot overlap, and a success marker, so that later runs and later jobs know the day is done. Write the crontab line for two o'clock at night, and learn to install it, check it and remove it. Then write down honestly everything cron does not do for us, with each problem shown on a made-up night.

**You will learn:** what cron is and how it decides when to start a job; the five time fields of a crontab line, with examples, and the traps of `%` and of the two day fields; what cron does NOT give a job (your PATH, your shell's settings, your `.env`, your folder, your language, your time zone) and where its output goes (`MAILTO`); strict mode in bash (`set -euo pipefail`) and the place where it quietly switches off; exit codes: 0 and the others, `$?`, 127, 137 and how a script passes a step's code on; a run lock with `flock`, and why the lock cannot outlive the process; SFTP, and the landing-folder pattern for files that arrive at irregular times (complete files only, a manifest so that nothing is loaded twice, atomic moves to `processed/` and `failed/`, an alarm when a file is late); `grep` on logs; and the list of cron's weaknesses that the phase 'Pipelines on a schedule' fixes.

**Words you need first:**

- **Terminal:** the text window where you type commands. All commands on this page run in the project folder, `~/orbit`.
- **uv:** the tool that installs Python and the libraries the project needs; `uv run ...` runs a command with them ('Setup and first LLM call').
- **The orders pipeline:** the program of 'A small pipeline: read, check, write', [`src/orbit/pipelines/orders_pipeline.py`](../../src/orbit/pipelines/orders_pipeline.py). It reads one CSV file of a day's orders (the **drop**), checks every row, and writes the good rows into Orbit's **data lake** (the folder `data/lake/`), one folder per day, with `orders.csv` and, since 'Row store or column store?', `orders.parquet` (a typed, column-by-column file that DuckDB reads fast).
- **Idempotent:** running a job again on the same input changes nothing ('Idempotency: safe to run twice'). Our pipeline is, which is what makes "just run it again" safe.
- **Logical date:** the day of data a run is for, as opposed to the day the run happens ('Idempotency: safe to run twice').
- **Exit code:** the number a program gives back when it ends: 0 for success, another number for failure ('A small pipeline: read, check, write').
- **Environment variable:** a named value that a program gets from the shell that starts it, such as `PARTNER_API_KEY` ('Get data from an API').

> **From Olu, engineer on call:** For three weeks I have started the orders job by hand every morning after my coffee. Twice I forgot, once I started it in two terminals at the same time, and last Tuesday it failed and I only learned it from Noor's dashboard at noon. Please make the server run it every night by itself, make sure two runs can never overlap, and tell me when it fails. And write down honestly what this simple setup still does not do for us, so we know what to fix next.

## How to use this page

Everything for this iteration is on this one page. Work from top to bottom, and do not look at the answers before you have answered.

| Step | What you do | Time |
|---|---|---|
| [Quiz before](#quiz-before) | Answer 10 questions about earlier iterations, then check them | 5 min |
| [Theory](#theory) | Read the ideas behind this iteration | 5 min |
| [Practice](#practice) | Run the nightly script for five made-up nights: a good one, a late file, a broken file, two runs at once, and one as cron would start it | 10 min |
| [Quiz after](#quiz-after) | Answer 10 questions about what you did, then check them | 5 min |
| [Interview questions](#interview-questions) | Answer two out loud, then compare with the model answers | 5 min |
| [Finish](#finish) | Write down your scores and what you measured, and save your work | 2 min |
| [Answers](#answers) | All the answers, at the end of the page | |

## Quiz before

All 10 questions come back to what earlier iterations taught. Most are about the pipeline that cron will now start ('Idempotency: safe to run twice', 'A small pipeline: read, check, write', 'Row store or column store?', 'Get data from an API', 'Files bigger than memory', 'Test the pipeline', 'Generators, decorators and context managers'); two go further back, to the clocks of 'Time, dates and missing days' and the locks of 'Transactions and isolation'. Each one is marked *review* with the iteration it comes from. Write your answer on the **Your answer** line under each question, or run `uv run python scripts/quiz.py 092` to answer by clicking. Answer all 10 first, and only then check them in [Answers: quiz before](#answers-quiz-before) at the end of this page.

A few words used below: a **pipeline** is a program that fetches data, checks it and stores it, every night; a **drop** is the file another system leaves for it; the **lake** is the folder where it stores its output; a **partition** is one day of a dataset in its own folder, `day=YYYY-MM-DD`.

**1.** *(review: 'Idempotency: safe to run twice')* `atomic_path()` (the function that writes a file under a temporary name and then renames it) starts by deleting the temporary files that earlier, crashed runs left next to the file. What does that assume?

- A. That the disk is never full
- B. That only one run works on the dataset at a time: a second run at the same moment could delete the temporary file that the first run is still writing
- C. That the temporary files are in `/tmp`
- D. That `fsync` (asking the operating system to put the bytes on the disk now) is switched off

**Your answer:**

**2.** *(review: 'Idempotency: safe to run twice')* The orders job, as rebuilt on that page, was killed in the middle of the night while writing a day. What is the recovery?

- A. Delete the day's folder by hand, then run the job again
- B. Run it again for the same day: the killed run only wrote a hidden temporary file, the stored day was never touched, and the re-run removes the leftover and ends with the same bytes as one clean run
- C. Restore the lake from last week's backup
- D. Nothing: a crashed day can only be loaded the next night

**Your answer:**

**3.** *(review: 'A small pipeline: read, check, write')* A drop of 358 rows has 40 broken rows. What does `run()` do, and what exit code does the command end with?

- A. It stores the 318 good rows, rejects the 40, and ends with 0
- B. It stores all 358 rows, because only the file's header is checked
- C. It rejects the 40 rows, writes a WARNING line, and ends with 0
- D. It stops with `PipelineError` before writing anything, because 40 of 358 (11.2%) is more than the 10% allowed, and `main()` ends with exit code 1

**Your answer:**

**4.** *(review: 'Get data from an API')* Where does the client `orders_api` take the partner's API key (the password of the partner's service) from?

- A. From the environment variable `PARTNER_API_KEY`, or else from that line in the project's `.env` file (a file of secrets that git ignores)
- B. From a constant written in the code
- C. From the address of the request
- D. It asks the person at the terminal

**Your answer:**

**5.** *(review: 'Row store or column store?')* A day folder already holds `orders.parquet`. Somebody runs that day again **without** `--parquet`. What happens to the Parquet file?

- A. It stays as it was, older than the new `orders.csv`
- B. It is written again too, so that the CSV file and the Parquet file of a day never disagree
- C. It is deleted, because `--parquet` was not given
- D. The run refuses to start

**Your answer:**

**6.** *(review: 'Time, dates and missing days')* Sao Paulo, the shop's clock, has been at UTC-3 (three hours behind the world's reference clock) all year since 2019. What is the time in Sao Paulo at 02:00 UTC on 27 December 2026?

- A. 05:00 on 27 December
- B. 02:00 on 27 December
- C. 23:00 on 27 December
- D. 23:00 on 26 December

**Your answer:**

**7.** *(review: 'Generators, decorators and context managers')* A function that calls a partner's service is wrapped in `@retry(times=3)` (the decorator of that page: it calls the function again when it raises a `ConnectionError`). The partner fails twice and answers on the third call. What happens?

- A. The call returns the third answer, after two WARNING lines; an error of another kind, such as `ValueError`, would not have been retried
- B. It raises after the first failure, because `times=3` means three seconds
- C. It calls the partner forever, until it answers
- D. It waits longer and longer between the calls (backoff), up to three minutes

**Your answer:**

**8.** *(review: 'Files bigger than memory')* The rides job is refused by the 10% rule (more than one ride in ten broke the rules). What does the month's file in the lake look like afterwards?

- A. Half-written: the rides read before the refusal are there
- B. Deleted, so that nobody reads an old month
- C. Exactly as it was: the job writes into a work folder under `data/tmp/`, moves its files into the lake only after all checks, and removes the work folder in any case
- D. It holds the good rides of the refused file

**Your answer:**

**9.** *(review: 'Transactions and isolation')* Two transactions (groups of changes saved together or not at all) `UPDATE` the same row at the same time in PostgreSQL. What happens to the second one?

- A. It waits: the first one's row lock holds it until the first transaction commits or rolls back; then it goes on with the newest version of the row
- B. Both write, and one change is lost without a word
- C. The second one fails at once with an error
- D. The database merges the two changes

**Your answer:**

**10.** *(review: 'Test the pipeline')* pytest (the tool that runs the tests) ends with an exit code too. Which one does it give when it found no tests at all?

- A. 0
- B. 1
- C. 5
- D. 127

**Your answer:**

**Done?** Check yourself in [Answers: quiz before](#answers-quiz-before), then come back and read the theory.

## Theory

What cron is and how to write its lines, what cron does not give a job, the script that cron will start (strict mode, exit codes, a run lock), files that arrive over SFTP at irregular times, reading logs with grep, and the honest list of what still goes wrong. Every new word is explained the first time it appears.

### 1. Cron: a clock that starts programs

Until now somebody had to type the command: Olu, every morning, after his coffee. **Scheduling** a job means telling the computer to start it by itself at set times, its **schedule**. A scheduler is like the timer of a coffee machine: set it once for 6:30, and coffee is ready every morning whether anyone remembers or not.

**cron** is the oldest scheduler there is: it comes from Unix in the 1970s, and almost every Linux server has it. (The name comes from *chronos*, Greek for time.) It is a **daemon** (a program that runs in the background all the time, without a window): on our server the process `cron`, from the Ubuntu package `cron 3.0pl1-137ubuntu3`, is running. Once a minute it wakes up, reads the lists of jobs, and starts every job whose time matches the current minute.

Each user has one list, the **crontab** (cron table). You never edit its file directly; the command `crontab` does it:

| Command | What it does |
|---|---|
| `crontab -l` | lists your crontab (on our server: `no crontab for ztadmin`, there is none yet) |
| `crontab -e` | opens it in an editor; saving installs it |
| `crontab FILE` or `... \| crontab -` | **replaces** your whole crontab with the file (or with what comes through the pipe) |
| `crontab -r` | **removes** your whole crontab, without asking. Never type it by accident: `-r` sits next to `-e` on the keyboard |

cron notes every job it starts in the system log: on our server `journalctl -u cron` shows lines such as `CRON[1044063]: (root) CMD (   cd / && run-parts --report /etc/cron.hourly)`. That line is the only proof that cron started a job; whether the job worked is a different question, and parts 3 and 9 come back to it.

### 2. A crontab line, field by field

A line of a crontab is five **time fields** and a **command**, separated by spaces:

```
┌───────────── minute        0-59
│ ┌─────────── hour          0-23   (on the server's clock)
│ │ ┌───────── day of month  1-31
│ │ │ ┌─────── month         1-12   (or jan, feb, ...)
│ │ │ │ ┌───── day of week   0-7    (0 and 7 are Sunday; or mon, tue, ...)
│ │ │ │ │
0 2 * * *  /home/ztadmin/orbit/pipelines/nightly.sh
```

Read it out loud from left to right: "at minute 0 of hour 2, on every day of the month, in every month, on every day of the week, run this." A **`*`** means "every value". A field can also hold a **list** (`1,15`), a **range** (`1-5`) or a **step** (`*/15`: every 15th value, so minutes 0, 15, 30 and 45). More examples:

| Line | Read it as |
|---|---|
| `*/15 * * * *  cmd` | every 15 minutes, all day |
| `30 6 * * 1-5  cmd` | at 06:30, Monday to Friday |
| `0 0 1 * *  cmd` | at midnight on the first day of every month (a monthly report) |
| `0 5,7,9 * * *  cmd` | at 05:00, 07:00 and 09:00 every day (our line, part 3 says why these hours) |
| `@reboot  cmd` | once, when cron starts after the server boots (one of eight special words, with `@daily`, `@hourly` and others) |

Three traps, all from the cron manual (`man 5 crontab`) on our server:

- **Two day fields mean OR, not AND.** If both the day of month and the day of week are given, the job runs when *either* matches: `30 4 1,15 * 5` runs on the 1st, on the 15th, **and** on every Friday.
- **A `%` in the command is turned into a new line.** Everything after the first `%` is handed to the command as its input. So `date +%F` in a crontab line breaks; you must write `date +\%F`. Our line has no `%`, because the script works out the date itself.
- **The last line must end with a new line**, or cron treats the crontab as broken and writes a warning to the system log.

### 3. What cron does not give a job

When you run a command in your terminal, your shell has prepared a lot without your noticing. cron prepares almost nothing. This is the most common reason why "it works when I run it, but not from cron".

- **A short PATH.** PATH is the list of folders where the shell looks for programs. Your terminal's PATH includes `~/.local/bin`, where uv is installed, because a start file of your shell (`~/.profile`) added it. cron reads none of your start files. We imitated cron's start with `env -i` (start a command with an empty environment) and a short PATH: `uv --version` answered `/bin/sh: 1: uv: not found` and the exit code **127**, the shell's code for "command not found". The cure: the script sets its own PATH on its first lines.
- **No `.env`, none of your `export`s.** A secret that you `export` in your terminal does not exist under cron. We started the nightly job in the same empty environment with the partner's API as the source: the fetch failed with `set PARTNER_API_KEY (in the shell or in .env) to the partner's API key`. Our Python reads the project's `.env` file itself ('Get data from an API'), so a key written there works under cron too; a key that only lived in your terminal does not.
- **The home folder as the working folder.** cron starts every job in your home folder, `/home/ztadmin`, not in `~/orbit`. A script that says `data/lake` would look for `/home/ztadmin/data/lake`. The cure: the script works out its own project folder and moves there (`cd`), and every path is built from it.
- **No language.** cron sets no `LANG` (the setting for language and characters): our empty environment printed `LANG=` with nothing after it. The script sets `LC_ALL=C.UTF-8`: messages in plain English, text in UTF-8.
- **The server's clock, and only one.** cron reads the times of the fields on the **server's** clock. Ours runs on UTC (`timedatectl`: `Time zone: Etc/UTC`). The manual says plainly that this cron "does not support per-user timezones": a `TZ=` line in a crontab changes the clock the commands see, not the moment cron starts them. The shop lives in Sao Paulo, three hours behind UTC ('Time, dates and missing days' explained why we read Olist's times on the Sao Paulo clock). So:
  - "two o'clock at night" for the shop is **05:00 on the server**: `TZ=America/Sao_Paulo date -d "2026-12-27 05:00 UTC" "+%F %H:%M %Z"` prints `2026-12-27 02:00 -03`;
  - a line `0 2 * * *` would start at 02:00 UTC on 27 December, which is **23:00 on 26 December** in Sao Paulo: "yesterday" on the server's clock (26 December) still has an hour to go in the shop, so its file cannot be complete; "yesterday" on the shop's clock (25 December) is a whole day late;
  - and the script must take "yesterday" on the shop's clock too, never on the server's: `TZ=America/Sao_Paulo date -d "today -1 day" +%F`.
  Brazil has had no summer time since 2019 (the time zone database on our server lists no change after February 2019), so 05:00 UTC stays 02:00 in Sao Paulo all year. A server in a country with summer time meets one more trap, written in the manual of the cron daemon (`man 8 cron`): when the clock jumps forward by less than 3 hours, the jobs of the skipped hour run right after the jump; when it goes back, the jobs of the repeated hour are **not** run again. Not every scheduler handles it the same way, so a job in those hours can end up skipped or doubled elsewhere: that is why nightly jobs are often kept out of the hours from 01:00 to 03:00, or the server runs on UTC, as ours does.
- **Output goes to mail.** Whatever a job prints (to **stdout**, normal output, or **stderr**, the stream for messages and errors) is **e-mailed** by cron to the owner of the crontab, or to the address in a `MAILTO=` line at the top of the crontab (`MAILTO=""` sends nothing). Mail needs a mail program on the server (an **MTA**, mail transfer agent, such as Postfix). **Ours has none**: there is no `/usr/sbin/sendmail`, and the cron program on our server contains the message it writes to the system log in that case, `No MTA installed, discarding output`. So on our server, anything a cron job prints is thrown away. Many people add `>> logfile 2>&1` to the line (append stdout to a file, and send stderr where stdout goes). Our script writes its own log files instead and prints **one line only when a run fails**: if your server can send mail, that line is the only mail you get, and silence means success.

Our crontab line, in [`pipelines/crontab.txt`](../../pipelines/crontab.txt):

```
0 5,7,9 * * * $HOME/orbit/pipelines/nightly.sh
```

At 02:00, 04:00 and 06:00 shop time. The first run does the work; the other two find the day's marker (part 4) and stop at once, unless the first one failed: then they try again, which is our cheap answer to a late file (part 9). `$HOME` works in the command part, because cron hands the command to `/bin/sh`, which fills it in; it does **not** work in a `NAME=value` line of a crontab, which cron reads itself, without filling anything in.

### 4. The nightly script

A **shell script** is a file of terminal commands that bash (the program that reads the commands you type) runs from top to bottom. A script, not a long crontab line: it can be read, tested and run by hand exactly as cron runs it. [`pipelines/nightly.sh`](../../pipelines/nightly.sh) is in the top folder `pipelines/`, which this page creates: it holds what runs the product's pipelines (later the files of Airflow, the scheduler of 'Airflow: the first DAG'), while their code stays in `src/orbit/pipelines/`.

**Strict mode.** By default bash goes on after a command fails, which in a pipeline means writing a report from a day that was never loaded. The first line after the comments switches that off:

```bash
set -euo pipefail
```

- **`-e`** (errexit): stop the script at the first command whose exit code is not 0.
- **`-u`** (nounset): using a variable that was never set is an error. Without it, a typo such as `$DAYS` for `$DAY` quietly becomes an empty text; in a command that deletes files, an empty folder name is a disaster.
- **`-o pipefail`**: a **shell pipeline** (commands joined by `|`, as in `a | b`: the output of `a` goes into `b`; not a data pipeline) fails if *any* part fails. Without it only the last part counts: we ran `false | true` (`false` always fails, `true` always succeeds), and the pipeline's exit code was 0; with `pipefail` the script stopped with 1.

**The trap of `set -e`.** Inside a function called in an `if` (or with `&&`, `||`), bash switches `-e` off. We ran `set -e; f() { false; echo "still here after false"; }; if f; then echo "f counted as success"; fi` and got both lines: the failed `false` was ignored, and `f` counted as a success. Our script runs every step through a function `step` inside an `if`, so the one step written as a shell function, the report, ends every command with `|| return` ("or else leave the function with this command's failure").

**The steps, in order.** Each one's output goes into the run's own log file; the first one that fails stops the run:

| Step | What it does | Fails when |
|---|---|---|
| lock | takes the run lock (part 6) | another run is going: exit 75 |
| (done?) | stops at once with 0 if the day's marker `_SUCCESS` exists (unless `--force`) | never |
| `pickup` | hands the partner's complete files from the landing folder to the drop folder (part 7) | the landing folder cannot be read |
| `expect` | checks that the logical date's file is in the drop folder | the file has not come: exit 3 |
| `orders` | `orders_pipeline run DROP --parquet`: checks, partition replaced atomically, CSV and Parquet | the file is wrong as a whole: exit 1 |
| `rides-YYYY-MM` | `rides_stream run FILE --parquet`, only for a month whose CSV file is newer than its Parquet file in the lake, or has none | the month is refused |
| `check` | `orders_pipeline check-output`: the data test of 'Test the pipeline' over every day of the lake | a problem anywhere in the lake |
| `report` | the day's orders, items and revenue, by DuckDB, into `data/reports/orders_YYYY-MM-DD.txt` | DuckDB fails |
| marker | writes the empty file `data/lake/orders/day=YYYY-MM-DD/_SUCCESS` | never |

**The logical date.** A run is for one day of data, the **logical date** of 'Idempotency: safe to run twice', and the script takes it as its argument: `nightly.sh 2018-08-03`. Without an argument, it takes "yesterday on the shop's clock", which is what cron will use. The shop's data ends in October 2018, so on this server cron's nightly run will ask for a day of 2026 that no partner will ever send, and fail with exit 3 (practice step 4 shows it). For practice we always give a day of August 2018, and play the partner with a command that "uploads" that day's file. The variable `ORBIT_TODAY=2018-08-05` pretends that today is that day, for tests.

**Where the orders come from.** Two honest options, both in the script: the default reads the partner's **files** from the landing folder (part 7), and `ORBIT_ORDERS_SOURCE=api` fetches the day from the partner's **API** of 'Get data from an API' instead. The API needs its stand-in server running, and cron has no way to say "start that server first" (a dependency, part 9). We tried it on our own port: one night through the API took 3.3 to 4.2 s (three runs), of which the fetch took 2.1 to 2.9 s, mostly the two waits of one second that the rate limit asked for; 372 orders became 430 rows, all good.

**The success marker.** `_SUCCESS` is an empty file in the day's folder, written after the last step. (The name comes from Hadoop, an old big-data system whose jobs write the same marker into every folder they finish.) It answers one question cheaply: "is this day completely done?". Our script checks it to skip work; a later job (loading the day into PostgreSQL in the morning, say) checks it before reading, instead of reading a half-finished day. Being empty, it never changes the lake's checksums from one run to the next. A marker means something only when every writer respects it: the backfill of 'Row store or column store?' does not write it.

**What one night costs.** We ran the same night seven times with `--force` (each run does all the work again). With a lake holding one day: a median of **1.0 s** (1.0 to 1.1 s). With the shop's whole history in the lake (616 days, made by the backfill of 'Row store or column store?'): a median of **3.3 s** (3.1 to 3.4 s), of which the step `check` took 2.1 to 2.3 s, because it reads every day of the lake. The order of the steps in one run: `pickup` 0.1 s, `expect` 0.1 s, `orders` 0.5 s (starting pyarrow for the Parquet file is most of it), `report` 0.2 to 0.3 s. A new month of rides adds about 100 s ('Files bigger than memory'); a tiny month of 2,000 rides took 0.3 s.

### 5. Exit codes

Every program ends with an **exit code**, a whole number from 0 to 255. **0 means success; anything else means failure**, and which number says what kind. The shell keeps the exit code of the command that ran last in the variable **`$?`**: `echo $?` prints it. (It changes with every command, so read it right away.) A number above 255 is cut to its remainder after dividing by 256: `exit 300` gave 44.

| Code | Meaning | Where we met it |
|---|---|---|
| 0 | success (also "nothing to do, the day is done") | every good run |
| 1 | a general failure: our Python commands' "it did not work", or an exception nobody caught | the orders step on a broken file |
| 2 | wrong use of the command (Python's `argparse` uses it too) | `nightly.sh 2018-02-30` |
| 3 | our own: the day's file has not come | the step `expect` |
| 75 | "temporary failure, try again later" (`EX_TEMPFAIL` in the list of codes `sysexits.h`) | a second run while the lock is held |
| 126 / 127 | the command exists but cannot run / the command was not found | `uv` under cron's PATH |
| 128 + n | killed by signal number n: **137** = 128 + 9, killed by `kill -9` | `--crash-after` of 'Idempotency: safe to run twice'; `bash -c 'kill -9 $$'` gave 137 |

**How our Python commands give one.** Each module ends with `sys.exit(main())`: `main()` returns 0 or 1 and `sys.exit` makes it the program's exit code ('A small pipeline: read, check, write'). `main()` turns the failures it expects (a missing file, `PipelineError`) into an ERROR line and 1; an exception it does not expect is logged and raised again, and Python then ends the program with 1 too, after printing the traceback. `landing expect` returns 3 for a missing file.

**How the script passes them on.** The function `step` runs a command inside `if`. If the command fails, `$?` in the `else` branch is still the command's own exit code; the script keeps it at once (`local code=$?`) and ends with **`exit "$code"`**. So `nightly.sh` ends with exactly the failing step's code: 3 says "the file is not there", 1 says "a step refused its input", 137 says "something killed it". A script that ended with 1 for everything would throw that away.

**The end of every run.** `trap finish EXIT` asks bash to run the function `finish` whenever the script ends, however it ends (a normal end, `exit`, a failure under `set -e`). `finish` adds the run's line to the history file `data/logs/nightly.log` and, if the code is not 0, prints the single line `nightly FAILED: day=... step=... exit=... log=...` to stderr: the line cron mails.

### 6. The run lock

**What overlapping runs break.** Olu once started the job in two terminals. Two runs of our pipeline at the same moment are mostly harmless, because each one replaces whole files atomically, but not entirely: `atomic_path()` deletes temporary files it finds next to the file it writes, assuming they are leftovers of a crash ('Idempotency: safe to run twice' wrote that it "assumes one run at a time"), so one run can delete the file the other one is still writing; the step `check` of one run can read the lake while the other run is between writing a day's two files; and two pick-ups can both deliver the same file. It is the same kind of problem as the **lost update** of 'Transactions and isolation': two workers who do not know about each other. A long job makes it likely: if a night's run ever takes longer than the time to the next start, cron starts the next one anyway.

A **run lock** is a file that only one process at a time can hold. The tool **`flock`** (from the package util-linux, installed on every Ubuntu) does the locking:

```bash
exec 9>"$DATA/run/nightly.lock"        # open the lock file as file descriptor 9
if ! flock --nonblock 9; then          # try to lock it; --nonblock: do not wait
    echo "... another run still holds the lock ..." >&2
    exit 75
fi
```

A **file descriptor** is the number a process uses for a file it has open; `exec 9>FILE` opens the file as number 9 for the rest of the script. `flock --nonblock 9` asks the operating system for the lock on that open file and answers at once: yes, or "somebody holds it".

**Wait or leave?** Without `--nonblock`, `flock` **waits** until the lock is free, like the second writer of a row in PostgreSQL. We chose to **leave at once with exit code 75**: if the first run hangs, waiting runs would pile up behind it one per scheduled time, and nobody would notice; the next scheduled run (two hours later) or a person will try again, and the job is idempotent, so a run that did not happen loses nothing. (`flock --wait 600` is the middle way: wait at most ten minutes.)

**Why the lock cannot get stuck.** The lock belongs to the open file, not to the file on the disk. When a process ends in any way, even killed with `kill -9`, the operating system closes its files and the lock is gone. We checked: a process held the lock, a second run got exit 75; we killed the holder with `kill -9`, and the next run got the lock. The old way, a "PID file" (a file that a run creates at the start and deletes at the end), stays behind after a crash, and then every later run refuses to start until a person deletes it. One detail: programs started by the script **inherit** its open files, so while a Python step is still running, the lock stays held even if the script itself was killed; that is right, because the work is still going on.

### 7. Files over SFTP at irregular times: the landing folder

Many partners do not offer an API. They send files. The usual way is **SFTP** (SSH File Transfer Protocol): copying files to or from another computer over **SSH**, the encrypted connection used to log in to servers. It is not the old FTP, which sends passwords as readable text. The partner gets an account on Orbit's server that may only use SFTP and only see one folder (in OpenSSH, the settings `ForceCommand internal-sftp` and `ChrootDirectory`; we only name them, we install no SFTP server). Its upload program logs in at night and copies the day's file into that folder: the **landing folder** of 'A small pipeline: read, check, write'. With the `sftp` client, an upload is the commands `put orders_2018-08-03.csv.part` and then `rename orders_2018-08-03.csv.part orders_2018-08-03.csv`.

**Why irregular times are hard.** The file of a day may come at 01:10, at 02:30, twice, or not at all, and an upload takes time:

1. **A half-uploaded file looks like a normal file.** A job that reads it gets half a day.
2. **A file comes late, or never**, and the 02:00 run has already gone by.
3. **The same file comes twice** (the partner's program retried), or a **corrected version** of an old day comes.
4. **A file is broken as a whole**: a wrong name, a wrong header, decimal commas everywhere.
5. Several days come at once, out of order, after the partner's outage.

**The landing-folder pattern**, which [`src/orbit/pipelines/landing.py`](../../src/orbit/pipelines/landing.py) builds on our own disk (`data/landing/orders/`):

```
data/landing/orders/incoming/    the partner writes here, and nothing else does
data/landing/orders/processed/   the originals that were delivered, kept as they came
data/landing/orders/failed/      the originals that were refused
data/landing/orders/manifest.csv one line per file ever picked up
data/drops/orders/               the drop folder that the orders pipeline reads
```

1. **Pick up complete files only.** Three signs that an upload is finished, agreed with the partner: **a temporary name while uploading** (ours uploads `orders_2018-08-03.csv.part` and renames it at the end, so the final name appears only when the file is whole; `.tmp` and WinSCP's `.filepart` are ignored too); **a marker file** `orders_2018-08-03.csv.done` that the partner uploads after the data file (`--require-marker`); or, for a partner who does neither, **a settle time**: skip a file that changed in the last N seconds (`--settle 60`). A file that is not ready stays in `incoming/` for the next run.
2. **Never load a file twice.** The pick-up computes the file's SHA-256 checksum (a fingerprint of all its bytes) and looks in the **manifest**, the list of every file ever picked up (time, name, checksum, size, day, status, reason). The same name with the same checksum was delivered before: status `duplicate`, not delivered again. The same name with another checksum is a corrected version: status `replaced`, and the new version is delivered. Our pipeline would survive a second delivery anyway (it is idempotent), but a load that appends to a table would not, and the manifest is also the answer to "what did the partner send us, and when?".
3. **Check the file as a whole**: a name `orders_YYYY-MM-DD.csv` with a real date, not empty, UTF-8 text, the nine columns of the pipeline. A file that fails goes to `failed/` with its reason (`bad_name`, `empty`, `not_utf8`, `wrong_header`). Rows are not checked here: rejecting bad rows one by one is the pipeline's job.
4. **Deliver atomically.** The good file is copied into the drop folder under its name through `idempotent.atomic_path()` (a temporary name in that folder, then one rename), so the pipeline never reads half a drop. A copy, so the original stays as it came.
5. **Move the original atomically.** `os.replace()` moves it from `incoming/` to `processed/` or `failed/`, with the first 8 characters of its checksum in the name (`orders_2018-08-03.fb3892d9.csv`), so two versions never overwrite each other. A rename is atomic here because the three folders sit side by side on one file system ('Idempotency: safe to run twice'). A crash between two steps is harmless: delivering twice writes the same bytes, and a file whose line is already in the manifest counts as a duplicate.
6. **Raise the alarm when a file is late.** The night run's step `expect` asks "is the logical date's file there?" and stops with exit code 3 if not. That is the deadline: by 02:00 shop time the file of yesterday must be in. A real alert, sent to a person only when the last try gives up, is the subject of 'Retries, alerts and limits'.

The pull direction works the same way: if the partner runs the SFTP server and Orbit fetches the files, the fetch writes into `incoming/` under a `.part` name and renames, and everything after that is unchanged. The command `landing upload DAY` plays our partner for practice: it makes the day's drop with `make_drop()` of 'A small pipeline: read, check, write' (the shop's real rows plus the 11 made-up broken ones) and "uploads" it with the `.part` name and a rename.

### 8. Reading the history with grep

A job that runs alone is read afterwards, from its logs. Our script leaves two kinds: the **history**, `data/logs/nightly.log`, one line per run (`... day=2018-08-04 status=failed exit=3 step=expect seconds=0.2 log=...`), and the **run's own log** in `data/logs/nightly/`, with every line of every step. Both are written as `key=value` pairs, so that **`grep`** (the tool that prints the lines of a file that match a pattern) can answer questions:

| Command | Answers |
|---|---|
| `grep "status=failed" data/logs/nightly.log` | which nights failed |
| `grep -c "status=ok" data/logs/nightly.log` | how many succeeded (`-c` counts the matching lines) |
| `grep -o "status=[a-z]*" data/logs/nightly.log \| sort \| uniq -c` | how many of each status (`-o` prints only the matching part; `sort \| uniq -c` counts repeats) |
| `grep -v "status=ok" data/logs/nightly.log` | every line that is NOT a success (`-v` inverts) |
| `grep -h "ERROR" data/logs/nightly/*.log` | every error in every run's log (`-h`: without the file names) |
| `grep -E "exit=(1\|3)" ...` | an **extended pattern** (`-E`): `\|` means "or" |
| `grep -v -x -F -f pipelines/crontab.txt` | every line that is not exactly (`-x`) one of the fixed texts (`-F`) listed in a file (`-f`): our way to remove our lines from a crontab |

### 9. Everything that goes wrong with cron

cron does one thing well: it starts a command at a time. Everything else is up to us. Each row below was shown on a made-up night in the practice, or is a fact of our server:

| Problem | What we saw | Fixed here, cheaply | What really fixes it |
|---|---|---|---|
| **Nobody is told about a failure** | the broken file of 6 August left one history line (`status=failed exit=1 step=orders`); the stderr line that cron would mail is thrown away on our server (no mail program) | exit codes that say what failed; one stderr line only on failure; the history; `grep` | alerts to a person when the last try gives up: 'Retries, alerts and limits' |
| **A late file is missed** | the file of 4 August "landed at 02:30", after the 02:00 run; the next night's run was for 5 August, picked up both files, loaded only 5 August, and the lake had no 4 August at all | `expect` fails loudly (exit 3); runs at 04:00 and 06:00 that retry unless `_SUCCESS` exists | a task that waits for the file (a **sensor**), or starts when it lands: 'Passing data and waiting for events' |
| **Two runs overlap** | Olu's two terminals; a run longer than the time to the next start | the run lock: the second run leaves with 75 | a scheduler that knows a run is going and limits how many may run at once: 'Retries, alerts and limits' |
| **No retries** | a failed run waits for the next scheduled time | three runs a night at fixed times, safe because the job is idempotent | retries with a wait that grows, and a number of tries: 'Retries, alerts and limits' |
| **No history of runs** | `crontab -l` says what *should* run; nothing says what *did* | our own history file and one log per run | a database of every run and its result, with a page to look at it: 'Airflow: the first DAG' |
| **No dependencies between jobs** | the order of the steps lives inside one script; a second job ("load into PostgreSQL after the lake is done") can only be guessed at a later hour | the `_SUCCESS` marker that a later job can check | a graph of tasks and arrows, run in the right order: 'A scheduler from scratch' |
| **No backfill command** | to load 4 August after the fact, we ran `nightly.sh 2018-08-04` by hand; for 90 days, a loop | the logical date as an argument, an idempotent job | "run every day from A to B", with limits: 'Run for a date: backfill and catchup' |
| **The server's clock and time zone** | 02:00 on our UTC server is 23:00 of the day before in Sao Paulo | the line at 05:00 UTC, "yesterday" taken on the shop's clock | a scheduler with a time zone per schedule: 'Run for a date: backfill and catchup' |
| **A sleeping server misses runs** | a laptop that is closed at 05:00, or a server that is down for its update, simply skips that night: cron does not catch up | none (`anacron`, not installed here, and systemd timers with `Persistent=true` run a missed job once after the start, but for "now", not for each missed day) | catchup: every missed logical date is run when the scheduler is back: 'Run for a date: backfill and catchup' |
| **A corrected old file** | a new version of an old day is delivered (`replaced`), but nothing runs that day again | the manifest says so | runs that start when their input changes: 'Passing data and waiting for events' |

The phase 'Pipelines on a schedule' starts from this list: first a scheduler of our own, to see what the problem is, then Airflow.

### Key terms

| Term | Meaning |
|---|---|
| **Schedule** | The set times at which a job is started by itself, such as every night at two |
| **cron** | The oldest Unix scheduler: a background program that starts each user's jobs at the times in their crontab |
| **Daemon** | A program that runs in the background all the time, without a window, such as cron |
| **Crontab** | A user's list of cron jobs, one line each: five time fields and a command; edited with the command `crontab` |
| **Crontab time fields** | Minute, hour, day of month, month, day of week; `*` every value, `1,15` a list, `1-5` a range, `*/15` a step |
| **MAILTO** | A crontab line that says to whom cron e-mails a job's output; `MAILTO=""` sends nothing; needs a mail program (MTA) |
| **Shell script** | A file of terminal commands that bash runs from top to bottom |
| **Strict mode** | `set -euo pipefail`: stop at the first failure, refuse unset variables, let any part of a pipeline fail it |
| **Exit code** | The number 0-255 a program ends with: 0 success, anything else a failure; `$?` holds the last one |
| **Log file** | A file of time-stamped lines that says what a job did; ours: one history line per run, and one log per run |
| **Run lock** | A file that only one process at a time can lock (here with `flock`), so that two runs cannot overlap |
| **File descriptor** | The number a process uses for a file it has open; a `flock` lock belongs to it and ends with the process |
| **Success marker (`_SUCCESS`)** | An empty file in a partition, written last, that says "this part is complete"; later steps check it |
| **SFTP** | SSH File Transfer Protocol: copying files to and from another computer over an encrypted SSH connection |
| **Landing folder** | The folder where files from outside arrive (`incoming/`), with `processed/`, `failed/` and a manifest next to it |
| **Complete file** | A file whose upload has finished: shown by a temporary name until the end, a marker file, or no change for a while |
| **Manifest** | The list of every file picked up, with its checksum and what was done with it, so that nothing is loaded twice |
| **grep** | The tool that prints the lines of files that match a pattern; `-c` counts, `-v` inverts, `-o` prints the match |

### Common mistakes

- Testing a job only in your own terminal: under cron the PATH is short, `.bashrc` and your `export`s are missing, the folder is your home and the language is unset. Imitate cron with `env -i` before installing.
- Relative paths in a script started by cron (`data/lake`): they are relative to the home folder.
- A secret exported in the terminal and nowhere else: under cron it does not exist.
- Writing the crontab's times on your own clock when the server runs on UTC, or taking "yesterday" on the server's clock.
- A bare `%` in a crontab line (`date +%F`): cron turns it into a new line. Write `\%`.
- Expecting `30 4 1 * 5` to mean "the 1st if it is a Friday": the two day fields mean OR.
- `crontab FILE` or `crontab -r` when you meant to add a line: both replace or delete your whole crontab.
- No `set -euo pipefail`: the script goes on after a failed step and reports a day that was never loaded.
- Trusting `set -e` inside a function called in an `if`: it is switched off there.
- Ending a script with `exit 1` for every failure instead of passing the step's own exit code on.
- `>/dev/null 2>&1` on a cron line "so that cron stops mailing": failures disappear too.
- A lock made of a file that is created at the start and deleted at the end: after a crash it stays, and no run starts again.
- Reading a file from the landing folder while it is still being uploaded, or moving it across file systems (not atomic).
- Deleting the partner's file after loading it: nothing is left to load again, or to prove what was sent.
- No alarm for a file that never came: a quiet night looks exactly like a night with nothing to do.
- Believing that cron catches up: a night the server was off is simply gone.

### Read more

- The cron manuals on your own server: `man 5 crontab` (the fields, the `%`, the two day fields, `MAILTO`, the time zone limits) and `man 8 cron` (summer time, the system log). Online, for Debian's cron, the program Ubuntu ships: [*crontab(5)*](https://manpages.debian.org/bookworm/cron/crontab.5.en.html) and [*cron(8)*](https://manpages.debian.org/bookworm/cron/cron.8.en.html).
- Linux manual, [*flock(1)*](https://man7.org/linux/man-pages/man1/flock.1.html): `--nonblock`, `--wait`, and the lock that belongs to an open file.
- GNU Bash manual, [*The Set Builtin*](https://www.gnu.org/software/bash/manual/html_node/The-Set-Builtin.html): `-e`, `-u`, `-o pipefail`, and the places where `-e` is ignored.
- GNU Bash manual, [*Exit Status*](https://www.gnu.org/software/bash/manual/html_node/Exit-Status.html): 126, 127 and 128 + n.
- OpenBSD manual, [*sftp(1)*](https://man.openbsd.org/sftp.1): the `put` and `rename` commands of the SFTP client.
- Maxime Beauchemin, the essay *Functional Data Engineering: a modern paradigm for batch data processing* (on Medium: search for the title), the paper of the phase 'Pipelines on a schedule': runs that belong to a logical date and can always be run again.
- The paper of this phase: Sergey Melnik and others, [*Dremel: Interactive Analysis of Web-Scale Datasets*](https://research.google/pubs/dremel-interactive-analysis-of-web-scale-datasets-2/) (VLDB 2010).

## Practice

Everything runs in one **terminal** (the text window where you type commands), in the project folder: `cd ~/orbit`. No graphics card, no database and no network are needed. Steps 1 to 4 use a practice data folder, `/tmp/orbit-092`, so that your real lake in `data/lake/` is not touched: the script reads the variable `ORBIT_DATA` (an **environment variable**, a named value the shell hands to every program it starts) and puts its landing folder, drops, lake, logs and reports there. Each step plays one or more made-up nights with the **logical date** (the day of data a run is for) as the argument. The partner is played by the command `landing upload DAY`.

### 1. A good night, by hand (2 min)

Set the practice folder for this terminal, play the partner who uploads the file of 3 August, and run the night (this is what cron will do at 02:00 on 4 August):

```bash
export ORBIT_DATA=/tmp/orbit-092
L="--landing $ORBIT_DATA/landing/orders"
uv run python -m orbit.pipelines.landing upload 2018-08-03 $L
pipelines/nightly.sh 2018-08-03
echo "exit code: $?"
```

(`export` keeps the variable for every later command of this terminal; `L` only saves typing.) What we got (paths shortened):

```
... INFO orbit.pipelines.landing uploaded /tmp/orbit-092/landing/orders/incoming/orders_2018-08-03.csv
15:07:41 start: day=2018-08-03 source=landing force=0 user=ztadmin pid=1205448 data=/tmp/orbit-092
15:07:41 environment: TZ of the day=America/Sao_Paulo server clock=2026-12-26 15:07 UTC PATH=/home/ztadmin/.local/bin:...
15:07:41 step pickup: ok (0.1 s)
15:07:41 step expect: ok (0.1 s)
15:07:42 step orders: ok (0.5 s)
15:07:42 step check: ok (0.1 s)
15:07:42 step report: ok (0.2 s)
15:07:42 day 2018-08-03 done: marker /tmp/orbit-092/lake/orders/day=2018-08-03/_SUCCESS
15:07:42 end: status=ok exit=0
exit code: 0
```

(Each step also prints a "start" line; they are left out here.) The script printed these lines because it runs in a terminal; under cron it prints nothing at all when a night works. Look at what the night left:

```bash
cat $ORBIT_DATA/landing/orders/manifest.csv
ls $ORBIT_DATA/landing/orders/processed/ $ORBIT_DATA/lake/orders/day=2018-08-03/
cat $ORBIT_DATA/reports/orders_2018-08-03.txt
cat $ORBIT_DATA/logs/nightly.log
```

```
picked_at,name,sha256,bytes,day,status,reason
2026-12-26T15:07:41Z,orders_2018-08-03.csv,fb3892d9d1683c7c...,63463,2018-08-03,delivered,
orders_2018-08-03.fb3892d9.csv
_SUCCESS  orders.csv  orders.parquet
day         orders  items    revenue
----------  ------  -----  ---------
2018-08-03     314    347  49,517.58
2026-12-26T15:07:41Z day=2018-08-03 status=ok exit=0 step=done seconds=1.1 log=/tmp/orbit-092/logs/nightly/20261226T150741Z_2018-08-03.log
```

The manifest has one line, the original sits in `processed/` with its checksum in the name, the day has its marker, the report its one line, and the history one line for the run (open the log it names to see every line of every step). Now do what the partner's program does after a timeout: upload the same file again, and pick up:

```bash
uv run python -m orbit.pipelines.landing upload 2018-08-03 $L
uv run python -m orbit.pipelines.landing pickup $L --drops $ORBIT_DATA/drops/orders
pipelines/nightly.sh 2018-08-03
```

```
... INFO orbit.pipelines.landing picked orders_2018-08-03.csv: duplicate bytes=63463 sha256=fb3892d9
... INFO orbit.pipelines.landing pickup done: ... files=1 delivered=0 replaced=0 duplicate=1 failed=0
... day 2018-08-03 is already done (/tmp/orbit-092/lake/orders/day=2018-08-03/_SUCCESS exists); nothing to do (--force runs it again)
... end: status=skipped exit=0
```

Same name, same checksum: a duplicate, not delivered again. And the night itself stopped at once, because the day's marker is there: this is what the runs at 04:00 and 06:00 do on a normal night.

### 2. A late file (2 min)

Night of 5 August, 02:00: the run for 4 August, but the partner has not uploaded yet. At 02:30 the file lands. Then the night of 6 August, with only one run per night: the file of 5 August came on time.

```bash
pipelines/nightly.sh 2018-08-04; echo "exit code: $?"                 # 02:00, 5 August
uv run python -m orbit.pipelines.landing upload 2018-08-04 $L 2>/dev/null   # 02:30
uv run python -m orbit.pipelines.landing upload 2018-08-05 $L 2>/dev/null   # 6 August, on time
pipelines/nightly.sh 2018-08-05; echo "exit code: $?"                 # 02:00, 6 August
ls $ORBIT_DATA/drops/orders/ $ORBIT_DATA/lake/orders/
```

(`2>/dev/null` throws away the upload's log lines on the terminal.) What we got, without the step lines:

```
... step expect: FAILED with exit code 3
... end: status=failed exit=3
nightly FAILED: day=2018-08-04 step=expect exit=3 log=/tmp/orbit-092/logs/nightly/20261226T150749Z_2018-08-04.log
exit code: 3
... end: status=ok exit=0
exit code: 0
/tmp/orbit-092/drops/orders/:
orders_2018-08-03.csv  orders_2018-08-04.csv  orders_2018-08-05.csv
/tmp/orbit-092/lake/orders/:
day=2018-08-03  day=2018-08-05
```

The run of 5 August failed loudly, with exit code 3 at the step `expect`. The night of 6 August picked up **both** files (its run log says `picked orders_2018-08-04.csv: delivered` and `picked orders_2018-08-05.csv: delivered`), but it is the run of 5 August, so it loaded only that day: 4 August is in the drop folder and **missing from the lake**, and with one run a night nothing would ever load it. That is "a late file is missed". Our crontab's runs at 04:00 and 06:00 would have retried the day of 4 August an hour and a half after the file landed. Do it now, by hand, the way a backfill is done with cron:

```bash
pipelines/nightly.sh 2018-08-04; echo "exit code: $?"
ls $ORBIT_DATA/lake/orders/
```

```
exit code: 0
day=2018-08-03  day=2018-08-04  day=2018-08-05
```

### 3. A broken file, and two runs at once (2 min)

The partner's export breaks: every price is written with a decimal comma (`897,00`). This snippet makes such a file for 6 August (the broken prices are made up by us), then the partner uploads it and the night runs:

```bash
uv run python - <<'EOF'
# Play a partner whose export broke: every price written with a decimal comma ("897,00").
import csv
from datetime import date
from pathlib import Path

from orbit.pipelines import orders_pipeline as op

out = Path("/tmp/bad-092")
made = op.make_drop(date(2018, 8, 6), drops=out / "made")  # the normal file of 6 August
rows = list(csv.reader(made.open(newline="")))
for row in rows[1:]:  # every row after the header
    if len(row) > 7:  # the line cut short on purpose has no price
        row[7] = row[7].replace(".", ",")  # column 8 is the price
with (out / made.name).open("w", newline="") as file:
    csv.writer(file).writerows(rows)
print("broken file:", out / made.name)
EOF
uv run python -m orbit.pipelines.landing upload 2018-08-06 $L --file /tmp/bad-092/orders_2018-08-06.csv 2>/dev/null
pipelines/nightly.sh 2018-08-06; echo "exit code: $?"
grep -h "ERROR" $ORBIT_DATA/logs/nightly/*_2018-08-06.log
```

```
... step orders: FAILED with exit code 1
nightly FAILED: day=2018-08-06 step=orders exit=1 log=/tmp/orbit-092/logs/nightly/20261226T150802Z_2018-08-06.log
exit code: 1
... ERROR orbit.pipelines.orders_pipeline run failed: 441 of 441 rows (100.0%) broke the rules, more than the 10% allowed: the file itself looks wrong
```

The orders step ended with 1, and the script passed exactly that 1 on: no check, no report, no marker for 6 August. Under cron, these lines are all there would be: one line in the history, and one stderr line that our server throws away.

Now two runs at once. `flock FILE COMMAND` runs a command while it holds the lock: here `sleep 20` plays a run that takes 20 seconds (`&` starts it in the background). Then start the night:

```bash
flock $ORBIT_DATA/run/nightly.lock sleep 20 &
pipelines/nightly.sh 2018-08-03; echo "exit code: $?"
```

```
nightly: another run still holds the lock (/tmp/orbit-092/run/nightly.lock); day=2018-08-03 not run
exit code: 75
```

The second run left at once with 75. After 20 seconds the `sleep` ends, its lock disappears with it, and runs work again. Now read the history with **grep** (the tool that prints the lines that match a pattern):

```bash
grep "status=failed" $ORBIT_DATA/logs/nightly.log
grep -o "status=[a-z]*" $ORBIT_DATA/logs/nightly.log | sort | uniq -c
```

```
2026-12-26T15:07:49Z day=2018-08-04 status=failed exit=3 step=expect seconds=0.2 log=...
2026-12-26T15:08:02Z day=2018-08-06 status=failed exit=1 step=orders seconds=0.3 log=...
      2 status=failed
      1 status=locked
      3 status=ok
```

(Your counts include the skipped run of step 1 as `status=skipped`, if you ran it.)

### 4. A night as cron starts it (2 min)

First see cron's poor environment: `env -i` starts a command with an empty environment, and we give it only what cron gives (a home folder and a short PATH):

```bash
env -i HOME=$HOME PATH=/usr/bin:/bin /bin/sh -c 'cd; uv --version'; echo "exit code: $?"
env -i HOME=$HOME PATH=/usr/bin:/bin ORBIT_DATA=/tmp/orbit-092 /bin/sh -c 'cd; $HOME/orbit/pipelines/nightly.sh 2018-08-03 --force'; echo "exit code: $?"
```

```
/bin/sh: 1: uv: not found
exit code: 127
exit code: 0
```

uv is not found by cron's PATH (127), but the script works in the same empty environment, because it sets its own PATH, folder and language, and it printed nothing because the night worked. Now the line itself, and the time it means on our server's clock:

```bash
grep -v "^#" pipelines/crontab.txt
TZ=America/Sao_Paulo date -d "2026-12-27 05:00 UTC" "+%F %H:%M %Z"
TZ=America/Sao_Paulo date -d "2026-12-27 02:00 UTC" "+%F %H:%M %Z"
```

```
0 5,7,9 * * * $HOME/orbit/pipelines/nightly.sh
2026-12-27 02:00 -03
2026-12-26 23:00 -03
```

05:00 on the server is 02:00 in Sao Paulo; 02:00 on the server would be 23:00 of the day before. Last, a dry run of exactly the command of the line, in cron's environment, on your **real** data folder (no `ORBIT_DATA`), without a day: what tonight's cron run will do. It creates the empty landing folder `data/landing/orders/` and the logs, nothing else:

```bash
env -i HOME=$HOME PATH=/usr/bin:/bin /bin/sh -c 'cd; $HOME/orbit/pipelines/nightly.sh'; echo "exit code: $?"
grep -h "has not arrived" data/logs/landing.log | tail -1
```

```
nightly FAILED: day=2026-12-25 step=expect exit=3 log=/home/ztadmin/orbit/data/logs/nightly/20261226T150832Z_2026-12-25.log
exit code: 3
... ERROR orbit.pipelines.landing expected file orders_2026-12-25.csv has not arrived in /home/ztadmin/orbit/data/drops/orders
```

On 26 December, "yesterday on the shop's clock" is 25 December 2026, and no partner sends orders for 2026: the run fails with 3, as it should. Your day will be the day before yours.

### 5. Install it, check it, remove it; the tests (2 min)

Installing is your choice: on this server every night will end like the dry run above, a `status=failed exit=3` line, because the shop's data ends in 2018. To see cron start a successful night, add a test line for a few minutes from now with a day you uploaded: `M H * * * $HOME/orbit/pipelines/nightly.sh 2018-08-07`, where M and H are the minute and hour on the **server's** clock (`date` prints it); upload that day first without `ORBIT_DATA` (`uv run python -m orbit.pipelines.landing upload 2018-08-07`). The commands, from the top of [`pipelines/crontab.txt`](../../pipelines/crontab.txt):

```bash
crontab -l 2>/dev/null > /tmp/crontab-before.txt                     # a copy of what is there now
( crontab -l 2>/dev/null; cat ~/orbit/pipelines/crontab.txt ) | crontab -   # add our lines
crontab -l                                                           # look
```

The next morning, check that it ran:

```bash
journalctl -u cron --since yesterday | grep nightly    # cron started it (the system log)
tail -3 data/logs/nightly.log                          # what each run did
ls data/lake/orders/day=*/_SUCCESS                     # which days are done
```

Remove only our lines (the `grep` keeps every line that is not exactly a line of our file), and check:

```bash
crontab -l | grep -v -x -F -f ~/orbit/pipelines/crontab.txt | crontab -
crontab -l
```

Then the tests of this page, and all tests of the phase:

```bash
uv run pytest tests/test_pipelines_landing.py tests/test_pipelines_nightly.py
uv run pytest -q tests/test_pipelines_*.py
```

We got `26 passed` in about 2.5 s: the 16 tests of the landing folder take 0.1 s, and the 10 tests of the script run it for real, as a separate program, on tiny folders in `tmp_path` (with the test's own Python instead of `uv run`), about a second for a whole night. They also check the crontab line's five fields, that its command exists, and that the install and remove commands above give back the crontab as it was (on text, never on your real crontab). Delete the practice folders: `rm -r /tmp/orbit-092 /tmp/bad-092`.

Optional, the time of one night (the number of theory part 4): run the same night seven times with `--force` and read the seconds from the history:

```bash
export ORBIT_DATA=/tmp/orbit-092
uv run python -m orbit.pipelines.landing upload 2018-08-03 --landing $ORBIT_DATA/landing/orders
for i in $(seq 7); do pipelines/nightly.sh 2018-08-03 --force > /dev/null; done
tail -7 $ORBIT_DATA/logs/nightly.log | grep -o "seconds=[0-9.]*"
```

We got 1.0 or 1.1 s every time. With the shop's whole history in the lake (`orders_pipeline backfill 2016-09-01 2018-10-31 --lake $ORBIT_DATA/lake --drops $ORBIT_DATA/drops/orders_history` first), 3.1 to 3.4 s.

### What you built

- The top folder `pipelines/`, with [`pipelines/nightly.sh`](../../pipelines/nightly.sh) (strict mode, its own PATH, folder and language, the logical date on the shop's clock, a run lock with `flock`, a skip when `_SUCCESS` exists, the steps pickup or fetch, expect, orders, rides, check and report, each into the run's log, the failing step's exit code passed on, a history line per run, one stderr line on failure) and [`pipelines/crontab.txt`](../../pipelines/crontab.txt) (the line `0 5,7,9 * * *`, with how to install and remove it)
- A new module, [`src/orbit/pipelines/landing.py`](../../src/orbit/pipelines/landing.py): the landing folder for files that arrive over SFTP at irregular times (complete files only, a manifest so that nothing is delivered twice, atomic moves to `processed/` and `failed/`, `expect` with exit code 3 for a late file, and `upload` to play the partner)
- 26 tests: [`tests/test_pipelines_landing.py`](../../tests/test_pipelines_landing.py) and [`tests/test_pipelines_nightly.py`](../../tests/test_pipelines_nightly.py)
- The list of what cron does not do, which 'Pipelines on a schedule' starts from

**For the assistant:** public names after this iteration. `landing`: `LANDING` (data/landing/orders), `DROPS`, `INCOMING`, `PROCESSED`, `FAILED`, `MANIFEST`, `MANIFEST_COLUMNS = (picked_at, name, sha256, bytes, day, status, reason)`, `PARTIAL_SUFFIXES`, `MARKER_SUFFIX=".done"`, statuses `DELIVERED`, `REPLACED`, `DUPLICATE`, `REFUSED="failed"`, `EXIT_MISSING=3`, `Picked(name, status, reason, day, sha256, moved_to)`, `is_partial`, `ready_files(incoming, now, settle_seconds, require_marker)`, `read_manifest`, `append_manifest`, `file_problem` (bad_name, empty, not_utf8, wrong_header), `day_of`, `pick_up(landing, drops, now, settle_seconds, require_marker)`, `missing_days`, `upload(day, landing, raw, marker, source)`; commands `upload DAY [--landing --marker --file]`, `pickup [--landing --drops --settle --require-marker]`, `expect DAY [--drops]`. `pipelines/nightly.sh [DAY] [--force]`: settings `ORBIT_DATA`, `ORBIT_PYTHON`, `ORBIT_TZ` (America/Sao_Paulo), `ORBIT_TODAY`, `ORBIT_ORDERS_SOURCE` (landing or api), `PARTNER_BASE_URL`; exit codes 0, 1 (a step), 2 (arguments), 3 (file not there), 75 (lock held); files `data/run/nightly.lock`, `data/logs/nightly.log` (history, `key=value`), `data/logs/nightly/<UTC time>_<day>.log`, `data/reports/orders_<day>.txt`, marker `data/lake/orders/day=<day>/_SUCCESS`.

## Quiz after

These questions are about what you built and saw. Write your answer on the **Your answer** line under each question. Answer all 10 first, and only then check them in [Answers: quiz after](#answers-quiz-after) at the end of this page.

Reminder: **cron** starts commands at the times of a **crontab** line (minute, hour, day of month, month, day of week, then the command); an **exit code** is the number a program ends with, 0 for success; a **run lock** stops two runs at once; the **landing folder** is where a partner's files arrive.

**1.** Our server's clock runs on UTC. When does the line `0 5 * * * $HOME/orbit/pipelines/nightly.sh` start the script?

- A. Every day at 05:00 on the server's clock (UTC), which is 02:00 in Sao Paulo, the shop's clock
- B. Every day at 05:00 in Sao Paulo
- C. Every five minutes
- D. On the 5th of every month at midnight

**Your answer:**

**2.** Why does the script set its own PATH on its first lines?

- A. To make the pipeline faster
- B. Because bash refuses to run a script without one
- C. So that the lake is written to the right folder
- D. Because cron starts jobs with a short PATH and none of your shell's start files: `uv`, in `~/.local/bin`, was "not found" (exit code 127) in cron's environment

**Your answer:**

**3.** What does `-o pipefail` of `set -euo pipefail` change?

- A. A pipeline such as `a | b` fails when any part of it fails, not only when the last part does: `false | true` gave 0 without it, and stopped the script with it
- B. The script waits for every pipe to empty before it ends
- C. Unset variables become an error
- D. The script never stops on a failure

**Your answer:**

**4.** A night run is still going when a second one starts. What does the second one do, and what happens to the lock if the first one is killed with `kill -9`?

- A. It waits until the first run ends; after `kill -9` the lock stays until a person deletes the lock file
- B. It leaves at once with exit code 75 (`flock --nonblock`); the lock belongs to the first run's open file, so when that process dies in any way, the operating system frees it
- C. Both run, and the second one replaces the first one's files
- D. It kills the first run and takes over

**Your answer:**

**5.** The run of 4 August at 02:00 found no file and ended with exit code 3. The file landed at 02:30. With only ONE run a night, what happened to 4 August?

- A. It was missed: the next night's run was for 5 August, it picked up both files but loaded only its own day, and 4 August was missing from the lake until someone ran `nightly.sh 2018-08-04`; our crontab's extra runs at 04:00 and 06:00 retry it
- B. cron noticed the file at 02:30 and ran the job again
- C. The run of 5 August loaded both days
- D. The run of 4 August waited until the file came

**Your answer:**

**6.** A night fails on our server under cron. Who learns about it, and how?

- A. Olu gets an e-mail at once
- B. Nobody is told: the script prints one stderr line, which cron would e-mail, but our server has no mail program, so cron throws it away; what is left is the line `status=failed` in `data/logs/nightly.log` and the run's log
- C. cron starts the job again until it works
- D. The failure appears in `crontab -l`

**Your answer:**

**7.** What is the file `data/lake/orders/day=2018-08-03/_SUCCESS`, and who uses it?

- A. The day's data, compressed
- B. A lock file that stops two runs of that day
- C. An empty marker written after the last step of the night: later runs of the same day stop at once when it is there, and a later job can check it before reading the day
- D. A copy of the run's log

**Your answer:**

**8.** How does `pickup` know that a file in `incoming/` has finished uploading?

- A. It opens the file and checks the last row
- B. It asks the partner by e-mail
- C. By a sign agreed with the partner: the final name appears only at the end (the upload uses a `.part` name, then renames), or a marker file `NAME.done`, or no change for a settle time
- D. It cannot know; it reads every file it sees

**Your answer:**

**9.** The partner uploads exactly the same file of 3 August a second time. What does `pickup` (the step that collects the complete files of the landing folder) do?

- A. It delivers it again, because the pipeline is idempotent anyway
- B. It deletes it from `incoming/` without a trace
- C. It moves it to `failed/` as broken
- D. It finds the same name with the same checksum in the manifest (the list of every file picked up), marks it `duplicate`, does not deliver it again, and moves the original to `processed/`

**Your answer:**

**10.** In the broken night of 6 August, the step `orders` ended with exit code 1. What did the script do, and why?

- A. It went on with the check and the report, and ended with 0, because the other steps worked
- B. It ended with exit code 2, the code for every failure of the script
- C. It retried the step three times
- D. It stopped at once and ended with that same exit code 1 (no check, no report, no marker), so that whoever started it learns which kind of failure it was, and no report is made from a day that was never loaded

**Your answer:**

**Done?** Check yourself in [Answers: quiz after](#answers-quiz-after).

## Interview questions

After this iteration you can answer these. Pick two, say your answer out loud in under 2 minutes, then compare with the [model answers](#answers-interview-questions) at the end of this page.

A few words appear in almost every question:

- **Pipeline:** a program that fetches data, checks it and stores it, every night, without anyone watching.
- **cron:** the oldest scheduler on Linux; it starts commands at the times written in a crontab line.
- **Exit code:** the number a program ends with: 0 for success, another number for failure.
- **Idempotent:** running it again on the same input changes nothing.

### Data engineering

**1. Files arrive over SFTP at irregular times. How do you load them reliably?**

*Think of half-uploaded files, files that come twice or late or broken, a list of what was loaded, atomic moves, and an alarm by a deadline.*

**2. How do you schedule a job with cron, and what does cron not do for you?**

*Think of the five fields, the environment, the clock, the output, and the list: alerts, late data, overlaps, retries, history, dependencies, backfills, missed runs.*

**3. How do you stop two runs of the same job from overlapping?**

*Think of a lock that disappears with the process, of waiting or leaving, and of why the job should be idempotent anyway.*

**4. A cron job works when you run it by hand, but not from cron. What do you check?**

*Think of PATH, the start files, the working folder, secrets, the language, the time zone, the `%`, and where the output went.*

### Bash

**5. What are exit codes, and how should a shell script use them?**

*Think of 0 and the others, `$?`, 127 and 137, strict mode, and passing a step's code on.*

**6. How would you find the failed runs of a job in its logs with grep?**

*Think of key=value lines, counting, inverting, only the matching part, and `sort | uniq -c`.*

### From the question banks

The folder [questions/](../../questions/) holds three lists of interview questions, with an estimate of how often each one is asked: **AI** (AI engineering), **DE** (data engineering) and **ML** (machine learning engineering). The number is the question's number in its list. This iteration prepares you for the questions below. Ask yourself each one. The last column says where on this page the answer is.

| Bank | Question | Where the answer is |
|---|---|---|
| DE 185 | Bash on the job: grep through logs, and schedule a job with cron. | [Interview questions 2, 4 and 6](#answers-interview-questions), [Theory, parts 1 to 3 and 8](#1-cron-a-clock-that-starts-programs), [Practice, steps 3 to 5](#3-a-broken-file-and-two-runs-at-once-2-min) |
| DE 263 | CSV files arrive over SFTP at irregular times: how do you load them reliably? | [Interview question 1](#answers-interview-questions), [Theory, parts 7 and 9](#7-files-over-sftp-at-irregular-times-the-landing-folder), [Practice, steps 1 and 2](#1-a-good-night-by-hand-2-min) |

## Finish

1. Add a row for this iteration to the [progress table](../README.md#progress), with your two quiz scores and the date, for example:

```
| 092 | [Run it every night: cron](phase-08-python-pipelines/092-run-it-every-night-cron.md) | Build | 6/10 | 9/10 | 2027-02-28 |
```

2. Add what you measured to the [scoreboard](../../docs/scoreboard.md), with your own numbers from the optional part of practice step 5 (put the next free number in the first column):

```
| N | 092 · Run it every night: cron | One night of pipelines/nightly.sh (pickup, expect, orders with Parquet, check, report), median of 7 runs with --force | 1.0 s with 1 day in the lake; 3.3 s with the 616 days of the shop (check: 2.1-2.3 s) | by hand every morning (Olu); a second run at the same time: exit 75 at once | practice step 5, `tail -7 data/logs/nightly.log` |
```

3. Update the counts in the README (how many iterations you have finished, how ready you are for each interview, how far the next milestone is):

```bash
uv run python scripts/build_roadmap.py
```

4. Save a snapshot of your work in git (the project's history) and upload it. `git status` first: nothing under `data/` may be in the list (it is in `.gitignore`):

```bash
git status
git add -A
git commit -m "Iteration 092: Run it every night: cron"
git push
```

## Answers

Open each part only after you have answered its questions.

### Answers: quiz before

**1. B.** Taught in 'Idempotency: safe to run twice', theory part 4 and its common mistakes. The cleanup treats every temporary file next to the target as the leftover of a crash. With two runs at once, one run's "leftover" can be the other run's file in progress. That page named the run lock (a file that stops a second run from starting) as this page's job; `flock` in `nightly.sh` is it.
*Why not the others:* A: a full disk raises an error, which `atomic_path()` handles by deleting its temporary file. C: the temporary file is deliberately in the same folder, not in `/tmp`. D: `fsync` has nothing to do with the cleanup.

**2. B.** Taught in 'Idempotency: safe to run twice', theory part 7 and practice step 3. A killed run never touched the real day; the re-run removed the hidden leftover and gave the fingerprint of one clean run. This is why this page can retry a failed night at 04:00 and 06:00 without any cleanup.
*Why not the others:* A: deleting by hand is not needed, and with atomic writes it is the old day that would be deleted. C: nothing was damaged. D: an idempotent job can be run again at any moment.

**3. D.** Taught in 'A small pipeline: read, check, write', theory parts 4 and 5. 40 ÷ 358 = 0.112, above the 10% limit: `check_file()` raises `PipelineError` before the first write, and `main()` turns it into an ERROR line and exit code 1. The nightly script passes that 1 on (practice step 3: 441 of 441 rows broken).
*Why not the others:* A and C: with 11% rejected, the file as a whole is not trusted, so nothing is stored. B: every row is checked.

**4. A.** Taught in 'Get data from an API', theory part 5. `api_key_from_env()` reads the environment variable first and falls back to the line in `.env`. Under cron this matters: a key you only exported in your terminal does not exist there, but the line in `.env` is read by the program itself.
*Why not the others:* B: a key in the code would end up in git. C: the key goes in the header `X-API-Key`, never in the address, so it does not appear in logs. D: a nightly job has nobody to ask.

**5. B.** Taught in 'Row store or column store?', theory part 7. Once a day has `orders.parquet`, every later run of that day writes it again, so the two files of a day hold the same rows. Our nightly job passes `--parquet` anyway, so every night's day gets both files.
*Why not the others:* A: that is exactly what the rule prevents. C: nothing deletes it. D: the run works normally.

**6. D.** Taught in 'Time, dates and missing days', theory part 2. Sao Paulo is three hours behind UTC: 02:00 UTC minus 3 hours is 23:00 of the day before. This is why our crontab line is at 05:00 UTC, which is 02:00 in Sao Paulo, after the shop's day has ended.
*Why not the others:* A: that adds the three hours instead of subtracting them. B: it ignores the difference between the clocks. C: the time is right but the date is a day late.

**7. A.** Taught in 'Generators, decorators and context managers', theory part 7. `retry(times=3)` calls the function up to three times when it raises one of the named kinds (`ConnectionError`), and logs a WARNING for each failure; the made-up partner that failed twice gave its answer on the third call. A broken row is as broken on the second try, so other errors are not retried.
*Why not the others:* B: `times` is the number of calls, not seconds. C: it stops after three. D: that decorator does not wait between calls; backoff is what the client of 'A client that survives errors' and 'Get data from an API' adds.

**8. C.** Taught in 'Files bigger than memory', theory part 5 and the docstring of `run()`. All the work happens in a temporary work folder; only after the checks pass are the files moved into the lake, and the work folder is removed in a `finally` block either way. So a refused month leaves the lake as it was, and the nightly step `rides-YYYY-MM` fails without damage.
*Why not the others:* A: nothing is written into the lake before the checks. B: refusing never deletes. D: a refused file is refused as a whole.

**9. A.** Taught in 'Transactions and isolation', theory part 5. An `UPDATE` locks the rows it changes until its transaction ends; a second writer of the same row waits (about a second in that page's scene). `flock` without `--nonblock` behaves the same way; we chose not to wait.
*Why not the others:* B: that is the lost update, which happens when values are computed outside the database, not with two `UPDATE`s of a row. C: under the default level the second one waits, it does not fail. D: databases do not merge changes.

**10. C.** Taught in 'Test the pipeline', theory part 2. pytest ends with 0 when every test passed, 1 when some failed, and 5 when it found no tests at all. Scripts and schedulers read that number, like they read the exit codes of our steps.
*Why not the others:* A: 0 would claim that tests passed. B: 1 means that some tests failed. D: 127 is the shell's code for a command that was not found.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress).

Now go back up and read the [theory](#theory).

### Answers: quiz after

**1. A.** Theory parts 2 and 3. The fields are minute 0, hour 5, every day, every month, every weekday, on the server's clock, which is UTC; 05:00 UTC is 02:00 in Sao Paulo (`TZ=America/Sao_Paulo date -d "2026-12-27 05:00 UTC"` printed 02:00 -03).
*Why not the others:* B: this cron supports only the server's time zone. C: every five minutes is `*/5 * * * *`. D: the 5th of the month is the third field, `0 0 5 * *`.

**2. D.** Theory part 3 and practice step 4. cron reads none of your start files, so `~/.local/bin` is not in its PATH: `uv --version` gave `uv: not found` and 127 in an imitation of cron's environment, while the script, which sets its own PATH, worked there.
*Why not the others:* A: PATH does not change speed. B: bash runs scripts with any PATH. C: the folder is set by `cd` to the project, not by PATH.

**3. A.** Theory part 4. Without `pipefail`, a pipeline's exit code is the last command's: `false | true` gave 0. With it, any failing part fails the pipeline, and `-e` then stops the script.
*Why not the others:* B: pipes are not waited for in that sense. C: that is `-u`. D: that is the opposite of `-e`.

**4. B.** Theory part 6 and practice step 3. `flock --nonblock` answers at once, and the script leaves with 75 ("try again later"). The lock belongs to the open file; when the holding process dies, even with `kill -9`, the operating system closes the file and frees the lock: we checked it.
*Why not the others:* A: waiting is `flock` without `--nonblock`, and no lock file needs deleting. C: the lock prevents exactly that. D: a lock never kills another process.

**5. A.** Theory part 9 and practice step 2. cron starts each run at its time and does not wait for files; the next night belongs to its own logical date. The file of 4 August was delivered to the drop folder but never loaded, until we ran the day by hand. The runs at 04:00 and 06:00 shop time are our cheap fix; a task that waits for the file is the real one.
*Why not the others:* B: cron knows nothing about files. C: the run of 5 August loads only 5 August. D: the run did not wait: it ended with 3 at once.

**6. B.** Theory parts 3 and 9 and practice step 3. cron e-mails a job's output to `MAILTO` or the crontab's owner, but only through a mail program, and our server has none (`No MTA installed, discarding output`). The failure exists only in our own files.
*Why not the others:* A: no mail can leave this server. C: cron never retries by itself; our extra runs are lines we wrote. D: `crontab -l` shows the schedule, not results.

**7. C.** Theory part 4 and practice step 1. The marker is an empty file written after the report; its presence means "the whole night of this day worked". The runs at 04:00 and 06:00 check it and stop at once; a morning job can check it before reading the day.
*Why not the others:* A: it is empty, 0 bytes. B: the lock is `data/run/nightly.lock`, one for all days. D: the run's log is in `data/logs/nightly/`.

**8. C.** Theory part 7. Our partner uploads under `NAME.part` and renames at the end, so a final name means a complete file; `--require-marker` waits for `NAME.done`; `--settle 60` skips files that changed in the last minute.
*Why not the others:* A: the last row of a half file can look complete. B: there is nobody to ask at night. D: that is the mistake the pattern avoids.

**9. D.** Theory part 7 and practice step 1. The manifest keeps the name and the SHA-256 checksum of every delivered file; the second copy matched (`duplicate`, `delivered=0`) and its original went to `processed/` like any other.
*Why not the others:* A: our pipeline would survive it, but a load that appends would not, and the manifest makes "never twice" true for every load. B: the original is always kept. C: the file is not broken, only repeated.

**10. D.** Theory parts 4 and 5 and practice step 3. The function `step` keeps the failing command's exit code and ends the script with `exit "$code"`, so the night ended with 1; no later step ran, so no report and no marker were made from a day that was not loaded.
*Why not the others:* A: going on after a failure is what strict mode prevents. B: 2 is our code for a wrong argument, and one code for everything would hide which kind of failure it was. C: the script does not retry; only the later scheduled runs do.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress) next to your quiz-before score.

Next: the [interview questions](#interview-questions).

### Answers: interview questions

Read these only after you have answered out loud. The words in **bold** are the proper technical terms: use them in a real interview. The plain explanation next to each one is for you, so you understand what you are saying.

#### 1. Files arrive over SFTP at irregular times. How do you load them reliably?

- **Separate arrival from loading** with a **landing folder**: the partner writes only into `incoming/`; a scheduled job (or one started by the arrival) picks files up; nothing else writes there. Give the partner an SFTP-only account limited to that folder.
- **Pick up complete files only**: agree on a **temporary name** during the upload and a rename at the end (`.part`), or a **marker file** (`NAME.done`) after it; if the partner can do neither, a **settle time** (no change for N minutes). Never read a file that is still growing.
- **A manifest** of every file picked up: name, **checksum**, size, logical date, status, time. Same name and checksum again: a **duplicate**, not loaded again. Same name, new checksum: a **corrected version**, loaded again and recorded as such.
- **Check the file as a whole** (name with a real date, encoding, header, not empty); move bad files to **`failed/`** with the reason; check rows later, in the pipeline, with a rejected-row file.
- **Move atomically**: deliver into the pipeline's folder by a temporary name and a rename, and move the original to **`processed/`** by a rename on the same file system; keep the originals, so everything can be loaded again.
- **Make the load idempotent** (replace the day's partition, or upsert by key), so a retry or a corrected file is safe.
- **Alert on a deadline**: if the file of a day has not arrived by its time, fail loudly (our step `expect`, exit code 3) and tell a person; retry later in the night (our runs at 04:00 and 06:00), or wait for the file with a **sensor**.
- In ours: `landing.py` (pickup, expect), the drop folder `data/drops/orders/`, the orders pipeline with atomic partition replacement.

#### 2. How do you schedule a job with cron, and what does cron not do for you?

- **A crontab line**: minute, hour, day of month, month, day of week, command. `0 5 * * *` is 05:00 every day on the **server's clock**; ours is `0 5,7,9 * * *` on a UTC server for 02:00, 04:00 and 06:00 in Sao Paulo. Install with `crontab -e` or `( crontab -l; cat file ) | crontab -`; never `crontab -r`.
- **Put the logic in a script** in the repository, test it by running it directly and in an imitation of cron's environment (`env -i`), and keep the crontab line short.
- **What cron does not do**: tell anyone about a failure (it only mails output, if the server can mail); wait for a late file; stop overlapping runs; retry; keep a history of runs; know dependencies between jobs; backfill a range of dates; handle time zones per job; catch up on runs missed while the machine was off.
- **What we added cheaply**: exit codes, one stderr line on failure, a history file, a **run lock** (`flock`), a **success marker**, extra runs that skip when done. The rest is why teams move to an **orchestrator** (a scheduler that knows the jobs, their order, their retries and their history) such as Airflow.

#### 3. How do you stop two runs of the same job from overlapping?

- A **run lock** taken at the start: `exec 9>lockfile; flock --nonblock 9 || exit 75`. Only one process can hold it.
- **Leave or wait**: leave at once (a clear exit code, the next scheduled run tries again), or wait with a limit (`flock --wait 600`). Waiting without a limit lets runs pile up behind a hung one.
- The lock belongs to an **open file descriptor**: the kernel releases it when the process dies, even after `kill -9`, so it never gets stuck. A **PID file** (create at start, delete at end) stays after a crash and blocks every later run.
- Child processes inherit the descriptor, so the lock is held while their work goes on.
- Make the job **idempotent** anyway: a lock prevents overlap on one machine; on several machines you need a shared lock (a database row, a lease) or a scheduler that limits concurrency.

#### 4. A cron job works when you run it by hand, but not from cron. What do you check?

1. **PATH**: cron's is short; programs in `~/.local/bin` or `/usr/local/bin` are "not found" (exit 127). Use full paths or set PATH in the script.
2. **Start files and secrets**: cron reads no `.bashrc` or `.profile`; exported variables are missing. Read secrets from a file the program loads itself.
3. **The working folder**: the home folder; `cd` to the project and use absolute paths.
4. **The language** (`LANG` unset) and the **shell** (`/bin/sh`, not bash, unless `SHELL=/bin/bash`).
5. **The clock**: the server's time zone; a day computed on the wrong clock.
6. **The line**: a bare `%`, a missing newline at the end, the two day fields meaning OR.
7. **Where the output went**: mailed to the owner (or thrown away without a mail program); look at the system log (`journalctl -u cron`, "CMD" lines) to see whether cron started it at all, and at the job's own log.
Reproduce with `env -i HOME=$HOME PATH=/usr/bin:/bin /bin/sh -c 'the command'`.

#### 5. What are exit codes, and how should a shell script use them?

- A program ends with a number from 0 to 255: **0 success**, anything else failure; **`$?`** holds the last one. Conventions: 1 general failure, 2 wrong use, **126/127** cannot run / not found, **128 + n** killed by signal n (**137** = `kill -9`), 75 "try again later".
- **Strict mode**: `set -euo pipefail` (stop at the first failure, no unset variables, a pipeline fails if any part fails). Remember that `-e` is switched off inside a function called in an `if` or with `&&`/`||`.
- **Pass the code on**: keep the failing step's code (`code=$?`) and `exit "$code"`, so the caller can tell "input missing" (our 3) from "input refused" (1) from "killed" (137).
- Use `trap ... EXIT` for what must happen at every end: a history line, an alert line.
- In Python: `sys.exit(main())` with `main()` returning the code; expected failures become 1 with a clear log line; bugs are raised again.

#### 6. How would you find the failed runs of a job in its logs with grep?

- Write logs as **key=value** lines, one line per run in a history file: `... day=2018-08-04 status=failed exit=3 step=expect seconds=0.2`.
- `grep "status=failed" nightly.log`: the failed runs. `grep -c "status=ok" nightly.log`: how many succeeded. `grep -v "status=ok"`: everything else.
- `grep -o "status=[a-z]*" nightly.log | sort | uniq -c`: a count per status. `grep -E "exit=(1|3)"`: an extended pattern with "or".
- `grep -h "ERROR" logs/nightly/*.log`: the error lines of every run, without the file names; `-n` adds line numbers, `-r` searches a folder, `-i` ignores upper and lower case.
- `grep -v -x -F -f patterns.txt`: remove exact lines listed in a file (how we remove our lines from a crontab).

---

<!-- nav:start -->
**Previous:** [091 · Generators, decorators and context managers](091-generators-decorators-and-context-managers.md) · **Next:** [093 · Review: a daily batch pipeline](093-review-a-daily-batch-pipeline.md) · [Phase 08: The first pipeline](README.md) · [Roadmap](../../ROADMAP.md)

**Next milestone:** *You ask a question in plain English and get back a table.* (Text-to-SQL, version one, in 16 iterations)
<!-- nav:end -->
