# 085 · Idempotency: safe to run twice

`DE` · `Build` · [Phase 08: The first pipeline](README.md) · 30 minutes

**Goal:** the orders job crashed halfway through writing, somebody ran it again, and now half a day of orders is in the lake twice. Show that failure on the real drop, then rebuild the job's last step so that running it two, three or ten times leaves exactly the bytes that one run leaves, and so that a crash in the middle never leaves half a file behind. Prove it with checksums, with a crash on purpose, and with tests. Do the same for a table in PostgreSQL, with an upsert and with "replace the day".

**You will learn:** what idempotent means, and why every scheduled job must be; three ways to get there: overwrite a partition (replace one day's folder as a whole), write atomically (a temporary file in the same folder, then one rename), and upsert (insert or update by key); why a rename is all or nothing on one file system and fails between two; what `fsync` buys and what it costs; why the rejected rows must be replaced too, while the log is added to on purpose; what makes a job NOT idempotent (adding rows, the clock in the data, random ids, counters, sending an e-mail) and how to fix each; and how to prove idempotency: run once, take a fingerprint, run ten times, compare.

**Words you need first:**

- **Terminal:** the text window where you type commands. All commands on this page run in the project folder, `~/orbit`.
- **uv:** the tool that installs Python and the libraries the project needs; `uv run ...` runs a command with them ('Setup and first LLM call').
- **The orders pipeline:** the program of 'A small pipeline: read, check, write', [`src/orbit/pipelines/orders_pipeline.py`](../../src/orbit/pipelines/orders_pipeline.py). Every night it reads one CSV file of the day's orders (the **drop**), checks every row, writes the good rows into Orbit's **data lake** (the folder `data/lake/`) and the refused rows, with their reasons, next to them. 'Test the pipeline' added tests and `check-output`, a check of what the lake holds.
- **Upsert:** "update or insert": load rows into a table so that a row whose key is already there is updated and a new key is inserted; in PostgreSQL, `INSERT ... ON CONFLICT` ('Duplicates and upserts').
- **Transaction:** a group of database changes that are saved together or not at all ('Transactions and isolation').
- **Checksum (SHA-256):** a fingerprint of a file computed from all its bytes, 64 characters long; change one byte and the fingerprint changes completely ('Meet the data: load the shop into Postgres').

> **From Noor, chief executive:** On Monday the dashboard said that 1 August brought in 69,806 reais. Finance says the true figure is 48,431. Olu tells me the orders job stopped in the middle of the night and he started it again, as anyone would. I cannot have a company where "try again" makes the numbers wrong: please make the job safe to start again, once or ten times, and show me the proof.

## How to use this page

Everything for this iteration is on this one page. Work from top to bottom, and do not look at the answers before you have answered.

| Step | What you do | Time |
|---|---|---|
| [Quiz before](#quiz-before) | Answer 10 questions about earlier iterations, then check them | 5 min |
| [Theory](#theory) | Read the ideas behind this iteration | 5 min |
| [Practice](#practice) | Break the old job with a crash, run the new one ten times, crash it, load a table twice | 10 min |
| [Quiz after](#quiz-after) | Answer 10 questions about what you did, then check them | 5 min |
| [Interview questions](#interview-questions) | Answer two out loud, then compare with the model answers | 5 min |
| [Finish](#finish) | Write down your scores and what you measured, and save your work | 2 min |
| [Answers](#answers) | All the answers, at the end of the page | |

## Quiz before

All 10 questions come back to what earlier iterations taught. Most are about the pipeline you are going to repair ('A small pipeline: read, check, write', 'Test the pipeline', 'Get data from an API'); three go further back, to the upserts of 'Duplicates and upserts' and the promises of a transaction in 'Transactions and isolation'. Each one is marked *review* with the iteration it comes from. Write your answer on the **Your answer** line under each question, or run `uv run python scripts/quiz.py 085` to answer by clicking. Answer all 10 first, and only then check them in [Answers: quiz before](#answers-quiz-before) at the end of this page.

A few words used below: a **pipeline** is a program that fetches data, checks it and stores it, every night; a **drop** is the file another system leaves for it; the **lake** is the folder where it stores its output; a **test** is a small program that checks another program.

**1.** *(review: 'A small pipeline: read, check, write')* `make_drop()` starts its random number generator with `random.Random(81 * 100_000 + day.toordinal())` (`toordinal()` gives the day as a whole number, one more for each day). What does that give?

- A. A different file every time you run it, which is what a realistic test needs
- B. The same places for the broken rows on every day of the year
- C. An error, because a seed must be smaller than 100
- D. The same file every time for the same day, and other random places on another day

**Your answer:**

**2.** *(review: 'A small pipeline: read, check, write')* Every good row stored in the lake has a column `source_file`, such as `orders_2018-08-01.csv`. What is it for?

- A. So that every stored row says which drop it came from, and a strange row can be traced back to its file
- B. So that the csv module knows where to write the row
- C. It is the key of the row
- D. So that the pipeline can delete the drop file after reading it

**Your answer:**

**3.** *(review: 'Test the pipeline')* Since that page, what does the pipeline do when two good rows of ONE drop file have the same key (`order_id`, `order_item_id`)?

- A. It stores both, because both passed the rules
- B. It stops the whole run with `PipelineError`
- C. It keeps the row with the higher price
- D. It keeps the first one and rejects the later one with the reason `duplicate_key`

**Your answer:**

**4.** *(review: 'Test the pipeline')* What is `conftest.py` in a folder of tests?

- A. A file that lists which tests pytest must run, in order
- B. A file that pytest reads by itself before the tests of its folder; its fixtures (functions that prepare what tests need) can be used by every test file in that folder and below, without an import
- C. The settings file of the linter ruff
- D. A test file that runs before all others and must pass first

**Your answer:**

**5.** *(review: 'Test the pipeline')* That page says a good test is **deterministic**: the same code gives the same result every time. Which test breaks that rule?

- A. A test that writes a tiny drop into `tmp_path` (a new empty folder per test) and checks the counts
- B. A test whose expected value depends on the computer's clock, such as `datetime.now()`, or on random numbers without a seed
- C. A test that uses `parametrize` with eight inputs
- D. A test that checks that a function raises `PipelineError`

**Your answer:**

**6.** *(review: 'Duplicates and upserts')* The table `wh` holds the orders A1, A2 and A3. A batch holds A1 (changed), A2 (unchanged) and A4 (new). After `INSERT INTO wh ... SELECT * FROM batch ON CONFLICT (order_id) DO UPDATE ...`, what happened to A3?

- A. It was deleted, because it is not in the batch
- B. It was updated with empty values
- C. Nothing: it stays in the table, because an `INSERT` never deletes
- D. The command failed, because A3 has no partner in the batch

**Your answer:**

**7.** *(review: 'Duplicates and upserts')* What must exist for PostgreSQL to accept `INSERT ... ON CONFLICT (order_id) DO UPDATE ...`?

- A. A primary key or a unique constraint on exactly the columns of the conflict target, here `order_id`; without one, PostgreSQL refuses the command
- B. An index on every column of the table
- C. Nothing: `ON CONFLICT` works on any table
- D. A `MERGE` statement before it

**Your answer:**

**8.** *(review: 'Transactions and isolation')* **Durability** promises that once `COMMIT` has answered, the change survives a crash or a power cut. How does PostgreSQL keep that promise?

- A. It keeps every change in memory until the server is shut down cleanly
- B. It writes the whole table again after every commit
- C. It copies every change to a second server before answering
- D. It first notes every change in its write-ahead log (WAL), a file on disk, and answers the commit only when that note is safely on disk; after a crash it replays the log

**Your answer:**

**9.** *(review: 'Get data from an API')* Why did that page fetch the orders of 2 August from the partner's service, and not 1 August?

- A. The partner's service had no orders on 1 August
- B. The rate limit (the most requests the service allows per second) was lower on 1 August
- C. The drop of 'A small pipeline' already holds 1 August; both come from the same shop, and loading the same day from both sources would store its orders twice
- D. 1 August was a Sunday

**Your answer:**

**10.** *(review: 'A small pipeline: read, check, write')* The pipeline writes `log.info("in=%d", count)` and not `log.info(f"in={count}")` (an f-string, which glues the value into the text at once). Why?

- A. The logging module fills in the values only when the line is really written, which saves work for the many DEBUG lines (the most detailed level) that are skipped
- B. f-strings are not allowed inside a function call
- C. `%d` rounds the number, which keeps the log short
- D. f-strings are slower to read for people

**Your answer:**

**Done?** Check yourself in [Answers: quiz before](#answers-quiz-before), then come back and read the theory.

## Theory

What idempotent means and why it matters, the failure on the real drop, and three cures: replace a day's partition, write atomically, and load tables with an upsert or by replacing the day. Then what makes a job not idempotent, and how we proved ours is. Every new word is explained the first time it appears.

### 1. Idempotent: the same result however many times

A job is **idempotent** when running it two, three or ten times on the same input leaves exactly what running it once leaves. The word is Latin for "the same power". An everyday example: the call button of a lift. Press it once and the lift comes; press it five more times and the lift still comes once. A light switch that says "on" is idempotent; a switch that says "change" is not: pressed twice, the light is off again.

In mathematics it is written **f(f(x)) = f(x)**. Read it out loud: "doing f, and then f again on the result, gives the same as doing f once." Example: f = "the absolute value" (the number without its sign). f(−3) = 3, and f(f(−3)) = f(3) = 3: the same. A counter is the opposite: f(x) = x + 1 gives f(f(5)) = 7, not 6.

The same split shows up in code:

| Idempotent | Not idempotent |
|---|---|
| "set the status of order A1 to delivered" | "add 1 to the number of deliveries" |
| "the file of 1 August is exactly these 347 rows" | "add these 347 rows to the end of the file" |
| `INSERT ... ON CONFLICT DO UPDATE` (an upsert) | a plain `INSERT` |

**Why it matters.** A pipeline is run again far more often than people plan for:

- **It crashes**, and the obvious repair is to start it again. That is Olu's night.
- **A scheduler retries.** Tools that start jobs on a timetable (cron in 'Run it every night: cron', Airflow in the phase 'Pipelines on a schedule') start a failed job again by themselves.
- **Somebody reloads old days** after a bug is fixed. This is called a **backfill**: running the job again for days that were already loaded.
- **The input arrives twice.** 'Duplicates and upserts' showed that many message systems promise **at-least-once delivery**: nothing is lost, but a message may come twice.

If a second run changes the data, every one of these normal events corrupts it, quietly. If it does not, "run it again" becomes the answer to almost every failure, and a person on call at three in the morning does not need to know where the job stopped. That is also how systems promise "exactly once": they deliver **at least once** and make the receiving end idempotent, so the copies do no harm.

### 2. The failure, on the real drop

The load of 'A small pipeline' **adds** rows to the end of one file, `data/lake/orders/orders.csv`. 'A small pipeline' and 'Test the pipeline' already showed what a second run does: 695 lines instead of 348, and `check-output` reporting `duplicate_key=347`. This page adds the realistic version: a crash halfway, then a re-run.

To crash on purpose, the pipeline got an option for practice, `--crash-after N`: after N good rows, it kills its own process at once with `os._exit()`, which ends a program without letting any `except`, `finally` or `with` block run, like `kill -9` or a power cut. Breaking a program on purpose to see how it fails is called **fault injection**. The old load is still there as `--mode append`, kept only for this demonstration and for comparison. On the drop of 1 August (358 rows, 347 good, 11 rejected):

| Step | What we ran | What the lake held | `check-output` |
|---|---|---|---|
| 1 | `run --mode append --crash-after 170`: exit code 137 | `orders.csv` with **160 rows**, no file of rejected rows | **passed**, 0 problems |
| 2 | the same run again, without the crash, as Olu did | **507 rows** (160 + 347) | failed: `duplicate_key=160` |

Three things to see:

- **The crash wrote 160 rows, not 170.** Python does not hand every line to the operating system at once: it collects written text in a **buffer** (a piece of memory, here 8,192 bytes) and passes it on in pieces, because each hand-over costs time. When the process was killed, the last 10 rows were still in Python's memory and died with it. A real crash cuts a file wherever it happens to be.
- **The half day looks perfectly valid.** Every stored row passes every rule, so the data test of 'Test the pipeline' passed. A check of rows cannot see rows that are missing. Only counting against the input (rows in = good + rejected: here 358 in, 160 stored, no rejected file) can.
- **The re-run made it worse.** 507 rows, and the day's revenue (the sum of `item_total`) became **69,806.69 reais instead of 48,431.03**: (69,806.69 − 48,431.03) ÷ 48,431.03 = 0.44, so 44% too much. This is Noor's dashboard.

### 3. Cure 1: replace the whole day (overwrite a partition)

The fix starts with a question: what is the unit that a run is responsible for? Here, one drop is one day of orders. So the lake is cut into one folder per day, and a run **replaces the folder of its day as a whole**, instead of adding to a shared file. A piece of a dataset that is stored and replaced on its own is called a **partition**; replacing it whole is **overwriting a partition**. A school notice board is a good picture: each class has its own pinned sheet for the week, and a corrected sheet replaces the old one instead of being pinned on top of it.

**The new layout**, which the later pages of this phase keep (Parquet in 'File formats', DuckDB in 'Row store or column store?', cron in 'Run it every night: cron'):

```
data/lake/orders/day=2018-08-01/orders.csv                     good rows of 1 August
data/lake/orders/day=2018-08-02/orders.csv                     good rows of 2 August
data/lake/orders_rejected/day=2018-08-01/orders_rejected.csv   rejected rows of 1 August
data/logs/orders_pipeline.log                                  one line per event, ADDED
```

- **`day=YYYY-MM-DD`.** The folder name says what the partition holds, in the form `name=value`. This habit comes from Hive, an old tool of the big-data world, and DuckDB, pyarrow and Spark all read it: they see a column `day` whose value is the folder's name. We checked: DuckDB 2.0.1 read `data/lake/orders/*/*.csv` with `hive_partitioning=true` and returned a column `day` of type DATE with 347 rows for 2018-08-01. One file per partition, always with the same name; a later page may write `orders.parquet` there instead.
- **The day comes from the drop's name** (`orders_2018-08-01.csv`), never from the clock. Running the drop of 1 August on 26 December still writes `day=2018-08-01`.
- **The rejected rows are partitioned the same way and replaced the same way**, and the file is written **even when no row was rejected** (a header only). Otherwise a corrected drop with no bad rows would leave yesterday's rejected rows of that day in place, and a person would chase problems that were already fixed.
- **The log is added to, on purpose.** A log is the history of every attempt: ten runs must leave ten "run done" lines, and a crashed run must leave its "run start" without an end. Idempotency is about the data that others read, not about the diary.
- **Every day stands alone.** Running 2 August never touches the folder of 1 August, and a backfill of one day is one run.
- **What a partition overwrite assumes**: a drop holds the complete truth of its day. If two sources legitimately sent parts of the same day, the partition would need both in its name (`day=.../source=...`), or the second run would replace the first. 'Get data from an API' fetched 2 August for exactly this reason: one day, one source.

`run()` now takes `mode="replace"` (the default) or `mode="append"` (the old way). A drop that is refused as a whole (no rows, too many rejected rows) still writes nothing: the day keeps its last good version.

### 4. Cure 2: write atomically (a temporary file, then one rename)

Replacing the day's file is not enough by itself. If the job dies while writing `orders.csv`, the file under the real name is half-written, and anyone who reads it in that moment (a report, DuckDB, the next step of the pipeline) gets half a day. The cure is to make the change **atomic**: all or nothing, the same promise a database transaction makes ('Transactions and isolation'). You met the trick in 'The whole RAG pipeline', where the index file is written under another name and renamed into place. Here is how it works and why.

The new module [`src/orbit/pipelines/idempotent.py`](../../src/orbit/pipelines/idempotent.py) does it in four steps (`atomic_path()` and `write_csv_atomic()`):

1. **Write into a temporary file in the same folder**: `day=2018-08-01/.orders.csv.tmp-3f9a1c2e`. The dot at the start hides it from a plain `ls`, and the name does not end in `.csv`, so nobody who reads `*.csv` ever picks it up (DuckDB counted 347 rows, not 694, with such a copy lying next to the real file).
2. **`fsync` the temporary file**: ask the operating system to put its bytes on the disk now. Normally it keeps written bytes in memory for some seconds and writes them later; a power cut in that time would lose them.
3. **`os.replace(temp, final)`**: rename the temporary file onto the real name, in one step. If a file with that name exists, it is replaced in the same step.
4. **`fsync` the folder**, so that its new list of names is on the disk too.

If the writing raises an error (a full disk, Ctrl+C), the temporary file is deleted and the real file is untouched. If the process is killed (no Python code runs any more), the temporary file stays behind: harmless, because no reader looks at it, and the next run of that day removes it. `check-output` reports it as `leftover_temp_file`, so a person sees that a crash happened.

**Why a rename is atomic.** A folder is a list of names, each pointing to a file's bytes on the disk (the bytes and their details are called an **inode**). Renaming does not touch the bytes: it changes one entry of that list, and the operating system does it as one step that nobody can see half-done. Python's documentation says it: "If successful, the renaming will be an atomic operation (this is a POSIX requirement)" (POSIX is the standard that Linux and macOS follow). The Linux manual adds that when the new name already exists, "there is no point at which another process attempting to access newpath will find it missing". We tried it: a reader opened `orders.csv` (the old version), then we replaced it. The reader still read the whole **old** version, because it holds the old inode (number 31859073); anyone opening the name afterwards got the **new** one (inode 31859074). Never a mix.

**Why the temporary file must be on the same file system.** A **file system** is the part of the operating system that manages the files of one disk (or one part of a disk); every folder belongs to exactly one. A rename only changes a list of names, and that only works when the bytes are already on the right disk. Across two file systems, the bytes would have to be copied, and a copy takes time and can be seen half-done. So the operating system refuses: on our server, `os.replace()` from `/dev/shm` (a file system in memory) into the project folder failed with `OSError: [Errno 18] Invalid cross-device link`. Two traps follow:

- `shutil.move()` does not refuse: across file systems it quietly **copies and then deletes**, which is not atomic.
- Python's `tempfile` module puts temporary files into `/tmp` by default. On our server `/tmp` happens to be on the same disk as the project, but on many servers it is a separate file system in memory. That is why our temporary file sits **in the same folder** as the real one: the same folder is surely the same file system.

**Two files are not one step.** A run writes two files, the good rows and the rejected rows, each atomically, but not both together. A crash between the two leaves the new good rows with the old rejected rows of that day. A re-run repairs it, because both are replaced again. When a partition has many files (big Parquet datasets do), tools such as Delta Lake and Apache Iceberg keep a small list of the files that make up the table and switch that list in one atomic step; we only name them here.

**What it costs, measured** (the script is in practice step 5; five batches of 21 runs each, the kinds taking turns): one run of the drop of 1 August took a median of 8.3 to 11.1 ms with the old load and 12.1 to 15.5 ms with the new one. In every batch, the new load cost **3.5 to 4.5 ms more**. Without the two `fsync` calls per file, it cost only 0.1 to 0.3 ms more than the old load: the temporary file and the rename are almost free, and the price is putting bytes on the disk at once. Four milliseconds a night is a good price for a day that survives a power cut.

### 5. Cure 3: in a table, upsert or replace the day

The lake is files. When the same rows also go into a database table, the same question comes back: how do you load a day so that loading it again changes nothing? The new command `load-db` of `idempotent.py` loads one day of the lake into the table `pipeline.order_items` (primary key `order_id`, `order_item_id`, plus a column `day`), in **one transaction**, two ways:

- **`--how upsert`**: the upsert of 'Duplicates and upserts', `INSERT ... ON CONFLICT (order_id, order_item_id) DO UPDATE ... WHERE ... IS DISTINCT FROM ...`, through `table_sync.upsert()` of that page. New keys are inserted, changed rows updated, equal rows not touched.
- **`--how replace`**: `DELETE` every row of the day, then `INSERT` the day's rows: the partition overwrite of part 3, inside the table. Because it runs in one transaction, nobody ever sees the day empty, and a crash in the middle leaves the table as it was.

What we got on a copy of the shop's database (practice step 4 runs the same on yours):

| Load | upsert | replace |
|---|---|---|
| first load of 1 August | inserted 347 | (after an upsert) deleted 347, inserted 347 |
| the same day again | **inserted 0, updated 0**: nothing touched | deleted 347, inserted 347: the same 347 rows |
| a corrected drop: one item gone, one price changed | **updated 1, the gone item stays: 347 rows** | deleted 347, inserted 346: **346 rows** |

Both are idempotent for a re-run of the same drop. They differ when the day's data loses a row: an upsert never deletes (A3 of 'Duplicates and upserts' stayed too), so the removed item is still in the table, and the day's revenue is wrong. "Replace the day" removes it. The price: it rewrites every row of the day each time, which writes more to the database (each written row is a new row version, from 'Duplicates and upserts').

**Which cure where:**

| Where the data goes | Cure | Why |
|---|---|---|
| files in a lake, cut by day | replace the day's partition, atomically | a file cannot be updated row by row; a whole small file is cheap to rewrite |
| a table where rows are only added or changed, with a key | upsert by key | touches only what changed; safe with many writers at once ('Duplicates and upserts') |
| a table where a day can lose rows | replace the day (`DELETE` + `INSERT` in one transaction), or `MERGE ... WHEN NOT MATCHED BY SOURCE` limited to the day | the only ways that remove what is gone |
| a whole small table | load a new table, then swap names in one transaction | the table version of "temporary file, then rename" |

Every one of them needs a **key** (what makes two rows the same thing) or a **partition** (what a run is responsible for). Without either, "the same result" has no meaning, which is why 'Duplicates and upserts' said to decide the key first.

### 6. What makes a job NOT idempotent, and the fix for each

A job is idempotent only if every step is. The usual culprits:

| Culprit | Why a second run differs | Fix |
|---|---|---|
| **Adding** rows (append, a plain `INSERT`) | every run adds the rows again | replace the partition, or upsert by key |
| **The clock in the data**: a column `loaded_at = now()` | every run writes other bytes, so you can never compare two runs | take times from the input (the drop's day, the purchase time); keep the run's own time in the log |
| **"Today" from the clock**: `day = date.today()` | a re-run of last night's job, done this morning, processes the wrong day | pass the day in, as our drop's name does (the **logical date**: the day the data is for, not the day the job runs) |
| **Random ids**: a new `uuid4()` for every row | the same order gets a new id on every run, so the copies do not even look like copies | take the id from the data (the key), or compute it from the key with a hash (the row hash of 'Duplicates and upserts') |
| **Counters**: "row number = last stored number + 1", a run number | every run moves the counter | compute numbers from the data itself, such as the item number inside its order |
| **Side effects**: sending an e-mail, charging a card, calling a partner | the second run sends the e-mail again | write down what was done with a key (an "already sent for 1 August" record), check it first, and do it after the commit, never inside a transaction that may be retried ('Transactions and isolation'); an idempotency key sent with the request lets the receiver drop a repeat ('A client that survives errors') |
| **Deleting or moving the input** after reading it | the second run finds nothing, or another file | keep the drops as they came; the lake can always be rebuilt from them |

Randomness is fine where it never reaches the data: the temporary file's name has a random part (`tmp-3f9a1c2e`) so that two names never collide, but the final name is always `orders.csv`. And `make_drop()` uses random places with a seed per day, so making the drop twice gives the same file.

### 7. The proof: fingerprints, a crash, and tests

"It should be idempotent" is a claim; a checksum is a proof. The command `uv run python -m orbit.pipelines.idempotent checksums --lake ...` prints the **SHA-256 checksum** of every file of the lake (the same 64 characters that the Linux command `sha256sum` prints) and one **fingerprint** for all of them (the checksum of the sorted list of checksums). On the drop of 1 August:

- **Run once, run ten times:** after 1 run and after 11 runs, the same two checksums and the same fingerprint, `7f1471c3...`. The log got 11 "run done" lines, as it should.
- **Crash, then run again:** `--crash-after 170` on top of a stored day ended with exit code 137, left `orders.csv` exactly as it was (71,502 bytes) and a temporary file of 33,039 bytes next to it; `check-output` reported `leftover_temp_file=1`. The re-run removed the leftover and ended with the fingerprint `7f1471c3...` again: exactly one clean run.
- **Crash on a fresh lake:** no `orders.csv` at all, only the temporary file. Readers see "no data for that day yet", never half of it.

The new tests, [`tests/test_pipelines_idempotent.py`](../../tests/test_pipelines_idempotent.py), check the same things on tiny drops in `tmp_path`: ten runs leave the same checksums as one; the old load doubles; an error in the middle of a write leaves the old file and no temporary file; a corrected drop replaces its day and no other; a refused drop changes nothing; and the two crash tests start the pipeline as a **separate process** (with `subprocess`), because `os._exit()` would otherwise end pytest itself. With the old load, the crash leaves fewer rows than written and a re-run adds all of them again; with the new one, the stored day stays exactly as it was and a re-run ends with the checksums of one clean run. Two tests load a temporary table in PostgreSQL, and are skipped when no database answers. 18 test functions run as **19 tests** in 0.88 s (median of 5 runs); the crash test with the new load is the slowest, 0.34 s, because it starts four processes.

`check-output` now checks the whole dataset (`check_dataset()`): every day's file, with one set of keys for all of them (an item stored on two days is caught), plus two new problems: `wrong_partition` (a row in the folder of another day) and `leftover_temp_file`.

### Key terms

| Term | Meaning |
|---|---|
| **Idempotent** | Giving the same result however many times it is done: f(f(x)) = f(x), like a lift's call button |
| **Re-run** | Running a job again on the same input, after a crash, by a scheduler's retry, or by hand |
| **Backfill** | Running a job again for days that were already loaded, such as after a bug fix |
| **Partition** | One piece of a dataset stored on its own, here one day in a folder `day=YYYY-MM-DD` |
| **Overwrite a partition** | Replace one partition as a whole on every run, instead of adding rows to it |
| **Hive-style partition name** | A folder named `name=value`, such as `day=2018-08-01`, which DuckDB, pyarrow and Spark read as a column |
| **Atomic write** | A change that a reader sees whole or not at all, never half-done |
| **Temporary file and rename** | Write the new file under another name in the same folder, then rename it onto the real name in one step |
| **File system** | The part of the operating system that manages the files of one disk or part of a disk; a rename works only inside one |
| **Inode** | A file's bytes and details on the disk; a folder entry is a name that points to one |
| **fsync** | Asking the operating system to put a file's bytes on the disk now, so that a power cut cannot lose them |
| **Upsert** | Insert a row whose key is new, update the row whose key exists (`INSERT ... ON CONFLICT DO UPDATE`) |
| **Replace the day** | `DELETE` a day's rows and `INSERT` them again in one transaction: a partition overwrite inside a table |
| **Fault injection** | Breaking a program on purpose, such as killing it after 170 rows, to see how it fails |
| **Logical date** | The day the data is for (from the drop's name), as opposed to the day the job happens to run |
| **Checksum / fingerprint** | A short code computed from all the bytes of a file (or a folder); equal codes mean equal bytes |
| **At-least-once delivery** | Nothing is lost but a message may arrive twice; with an idempotent receiver it acts like exactly once |

### Common mistakes

- Adding rows on every run (append, a plain `INSERT`) and trusting that nobody will ever run the job twice.
- Writing straight into the real file name: a crash leaves half a file that looks valid.
- Putting the temporary file in `/tmp` and moving it into the lake: on another file system the rename fails, and `shutil.move()` quietly copies instead, which is not atomic.
- Renaming without `fsync`: after a power cut the new name may point to an empty file.
- Replacing the good rows but adding the rejected rows, or skipping the rejected file when it is empty: the old rejected rows of the day stay.
- Taking the day from the clock (`date.today()`) instead of from the input: a re-run in the morning processes the wrong day.
- A column `loaded_at = now()`, random ids or counters in the data: no two runs can ever be compared.
- An upsert when rows can disappear from a day: the gone rows stay forever.
- Trusting a check of the stored rows to find a half-written day: every stored row is valid; only counting against the input finds what is missing.
- Making the log "idempotent" too: a log is the history of attempts, and must show every run, the crashed ones included.
- Sending an e-mail or calling a partner inside the step that may be repeated, without a record of what was already sent.
- Two runs of the same day at the same moment: our cleanup of leftovers assumes one run at a time; 'Run it every night: cron' adds a run lock.

### Read more

- Python docs, [*os*](https://docs.python.org/3/library/os.html): `os.replace` ("the renaming will be an atomic operation"; "may fail if src and dst are on different filesystems") and `os.fsync`.
- Linux manual, [*rename(2)*](https://man7.org/linux/man-pages/man2/rename.2.html): "atomically replaced", and the error `EXDEV` between file systems. And [*fsync(2)*](https://man7.org/linux/man-pages/man2/fsync.2.html): why the folder needs an `fsync` too.
- Python docs, [*tempfile*](https://docs.python.org/3/library/tempfile.html): where temporary files go by default, and the `dir=` setting.
- PostgreSQL docs, [*INSERT*](https://www.postgresql.org/docs/current/sql-insert.html): `ON CONFLICT`, the conflict target and `EXCLUDED`.
- DuckDB docs, [*Hive Partitioning*](https://duckdb.org/docs/stable/data/partitioning/hive_partitioning): how `day=...` folders become a column.
- Maxime Beauchemin, the essay *Functional Data Engineering: a modern paradigm for batch data processing*: partitions that are overwritten whole, and jobs that are pure functions of their input (on Medium: search for the title).
- The paper of this phase: Sergey Melnik and others, [*Dremel: Interactive Analysis of Web-Scale Datasets*](https://research.google/pubs/dremel-interactive-analysis-of-web-scale-datasets-2/) (VLDB 2010). It matters from 'Inside a Parquet file' on.

## Practice

Everything runs in one **terminal** (the text window where you type commands), in the project folder: `cd ~/orbit`. No graphics card and no network are needed. Steps 1 to 3 write into a temporary lake, `/tmp/lake-085`, so that your real lake in `data/lake/` is not touched until step 5. Step 4 needs the database container running.

### 1. See the problem: a crash halfway, then a re-run (3 min)

Make the drop of 1 August (the same file as in 'A small pipeline'; `make-drop` always gives the same bytes for the same day), then run the **old** load, `--mode append`, with a crash on purpose after 170 good rows (`--crash-after 170` kills the process, like a power cut):

```bash
uv run python -m orbit.pipelines.orders_pipeline make-drop 2018-08-01
uv run python -m orbit.pipelines.orders_pipeline run data/drops/orders/orders_2018-08-01.csv --lake /tmp/lake-085 --mode append --crash-after 170
echo "exit code: $?"
wc -l /tmp/lake-085/orders/orders.csv
uv run python -m orbit.pipelines.orders_pipeline check-output --lake /tmp/lake-085
```

(`$?` holds the **exit code** of the last command; `wc -l` counts the lines of a file.) What we got:

```
... INFO orbit.pipelines.orders_pipeline run start: file=data/drops/orders/orders_2018-08-01.csv
... CRITICAL orbit.pipelines.idempotent simulated crash after 170 rows (exit code 137)
exit code: 137
161 /tmp/lake-085/orders/orders.csv
... INFO orbit.pipelines.orders_pipeline output check passed: folder=/tmp/lake-085/orders files=1 problems=0
```

161 lines: the header and 160 rows. Ten "written" rows were still in Python's memory when the process died. No "run done" line, no file of rejected rows, and the check of the stored rows **passed**: half a day that looks fine. Now do what Olu did, run it again, and add up the day's revenue:

```bash
uv run python -m orbit.pipelines.orders_pipeline run data/drops/orders/orders_2018-08-01.csv --lake /tmp/lake-085 --mode append
uv run python -m orbit.pipelines.orders_pipeline check-output --lake /tmp/lake-085
uv run python -c "
import csv, decimal  # read the lake's rows and add up item_total exactly
rows = list(csv.DictReader(open('/tmp/lake-085/orders/orders.csv')))
print(len(rows), 'rows,', sum(decimal.Decimal(r['item_total']) for r in rows), 'reais')"
```

```
... ERROR orbit.pipelines.orders_pipeline output check failed: folder=/tmp/lake-085/orders files=1 duplicate_key=160 (first: orders.csv:162, orders.csv:163, orders.csv:164)
507 rows, 69806.69 reais
```

160 + 347 = 507 rows, and 69,806.69 reais instead of 48,431.03: Noor's number. Delete this lake: `rm -r /tmp/lake-085`.

### 2. The new load: run it once, then ten more times (2 min)

`--mode replace` is the default now, so the plain `run` uses it. Run once, and print the checksum of every file of the lake with the new module's command `checksums`:

```bash
uv run python -m orbit.pipelines.orders_pipeline run data/drops/orders/orders_2018-08-01.csv --lake /tmp/lake-085
uv run python -m orbit.pipelines.idempotent checksums --lake /tmp/lake-085 | tee /tmp/once.txt
```

(`| tee /tmp/once.txt` shows the output and also saves it in a file.)

```
... INFO orbit.pipelines.orders_pipeline run done: file=orders_2018-08-01.csv day=2018-08-01 in=358 good=347 rejected=11 seconds=0.018 mode=replace
02dae323f813c2d07492a787abcd3b274a23c989798fe023fa68ba9b65358955  orders/day=2018-08-01/orders.csv
f7e867c4827072d999eb03dfb2ac96aee34328ead67bbda936322d44d70c6260  orders_rejected/day=2018-08-01/orders_rejected.csv
fingerprint of the whole lake: 7f1471c3dd89e938e2ed5b6923b5cb4251c915c1a88a5f98bfb7f06509de8b2c
```

The day has its own folder now, `day=2018-08-01`. Now ten more runs (a shell loop: `seq 10` counts from 1 to 10), the checksums again, and a comparison (`diff` prints nothing when two files are equal):

```bash
for i in $(seq 10); do uv run python -m orbit.pipelines.orders_pipeline run data/drops/orders/orders_2018-08-01.csv --lake /tmp/lake-085 2>/dev/null; done
uv run python -m orbit.pipelines.idempotent checksums --lake /tmp/lake-085 > /tmp/ten.txt
diff /tmp/once.txt /tmp/ten.txt && echo "same"
find /tmp/lake-085 -type f
sha256sum /tmp/lake-085/orders/day=2018-08-01/orders.csv
```

```
same
/tmp/lake-085/orders/day=2018-08-01/orders.csv
/tmp/lake-085/orders_rejected/day=2018-08-01/orders_rejected.csv
02dae323f813c2d07492a787abcd3b274a23c989798fe023fa68ba9b65358955  /tmp/lake-085/orders/day=2018-08-01/orders.csv
```

Eleven runs, the same two files with the same bytes (`sha256sum`, the Linux tool, agrees with our command). `2>/dev/null` threw away the log lines on the terminal; the log file `data/logs/orders_pipeline.log` got all of them: a log is added to on purpose.

### 3. Crash the new load halfway, then run again (2 min)

The day is stored. Crash a run on top of it, look at the folder (`ls -la` lists hidden files too), and check the lake:

```bash
uv run python -m orbit.pipelines.orders_pipeline run data/drops/orders/orders_2018-08-01.csv --lake /tmp/lake-085 --crash-after 170
echo "exit code: $?"
ls -la /tmp/lake-085/orders/day=2018-08-01/
uv run python -m orbit.pipelines.orders_pipeline check-output --lake /tmp/lake-085
```

```
exit code: 137
-rw-rw-r-- 1 ztadmin ztadmin 71502 Dec 26 14:17 orders.csv
-rw-rw-r-- 1 ztadmin ztadmin 33039 Dec 26 14:17 .orders.csv.tmp-c19ceaf2
... ERROR orbit.pipelines.orders_pipeline output check failed: folder=/tmp/lake-085/orders files=1 leftover_temp_file=1 (first: day=2018-08-01/.orders.csv.tmp-c19ceaf2:0)
```

`orders.csv` is the whole old day, 71,502 bytes, untouched. The crashed run's half file (33,039 bytes, the same 160 rows as in step 1) sits under a hidden temporary name that no reader looks at, and `check-output` says that a crash happened. Run again, and compare with step 2:

```bash
uv run python -m orbit.pipelines.orders_pipeline run data/drops/orders/orders_2018-08-01.csv --lake /tmp/lake-085
uv run python -m orbit.pipelines.idempotent checksums --lake /tmp/lake-085 | diff - /tmp/once.txt && echo "same as one clean run"
ls -A /tmp/lake-085/orders/day=2018-08-01/
```

```
same as one clean run
orders.csv
```

The leftover is gone and the lake is exactly one clean run. (Open [`src/orbit/pipelines/idempotent.py`](../../src/orbit/pipelines/idempotent.py) and read `atomic_path()`: the four steps of theory part 4 are about fifteen lines.)

### 4. The same in PostgreSQL: upsert and replace the day (2 min)

`load-db` loads one day of the lake into the table `pipeline.order_items` of the shop's database (it creates the schema `pipeline` and the table the first time), in one transaction. Load the day twice with the upsert, then once with "replace the day":

```bash
uv run python -m orbit.pipelines.idempotent load-db 2018-08-01 --lake /tmp/lake-085 --how upsert
uv run python -m orbit.pipelines.idempotent load-db 2018-08-01 --lake /tmp/lake-085 --how upsert
uv run python -m orbit.pipelines.idempotent load-db 2018-08-01 --lake /tmp/lake-085 --how replace
```

```
load-db 2018-08-01 how=upsert: inserted=347 updated=0 deleted=0 rows of the day now=347
load-db 2018-08-01 how=upsert: inserted=0 updated=0 deleted=0 rows of the day now=347
load-db 2018-08-01 how=replace: inserted=347 updated=0 deleted=347 rows of the day now=347
```

Now the case where they differ: a corrected drop in which one item is gone and one price changed. This snippet writes it into `/tmp/fixed-085/`; then run the pipeline on it (it replaces the lake's day) and load the day both ways:

```bash
uv run python - <<'EOF'
# Make a corrected drop of 1 August: one real item removed, one price changed.
import csv
from pathlib import Path

rows = list(csv.reader(open("data/drops/orders/orders_2018-08-01.csv", newline="")))
real = [row for row in rows[1:] if not row[0].startswith("fake")]  # the shop's own rows
rows.remove(real[0])  # the first real item is gone from the day
real[1][7] = "99.90"  # the next one gets a new price (column 8: price)
Path("/tmp/fixed-085").mkdir(exist_ok=True)
with open("/tmp/fixed-085/orders_2018-08-01.csv", "w", newline="") as file:
    csv.writer(file).writerows(rows)
EOF
uv run python -m orbit.pipelines.orders_pipeline run /tmp/fixed-085/orders_2018-08-01.csv --lake /tmp/lake-085
uv run python -m orbit.pipelines.idempotent load-db 2018-08-01 --lake /tmp/lake-085 --how upsert
uv run python -m orbit.pipelines.idempotent load-db 2018-08-01 --lake /tmp/lake-085 --how replace
```

```
... run done: file=orders_2018-08-01.csv day=2018-08-01 in=357 good=346 rejected=11 seconds=0.015 mode=replace
load-db 2018-08-01 how=upsert: inserted=0 updated=1 deleted=0 rows of the day now=347
load-db 2018-08-01 how=replace: inserted=346 updated=0 deleted=347 rows of the day now=346
```

The lake's day has 346 rows. The upsert updated the changed price but kept the item that is gone: 347 rows in the table. "Replace the day" made the table agree with the lake: 346. **Undo** what this step created in the database, and delete the temporary folders:

```bash
docker exec -it orbit-postgres psql -U orbit -c "DROP SCHEMA pipeline CASCADE"
rm -r /tmp/lake-085 /tmp/fixed-085 /tmp/once.txt /tmp/ten.txt
```

(`docker exec ... psql` runs PostgreSQL's command-line tool inside the database container; `CASCADE` drops the table with the schema.)

### 5. The tests, your own lake, and the timing (1 min)

Run the new tests and all tests of the pipelines:

```bash
uv run pytest tests/test_pipelines_idempotent.py
uv run pytest -q tests/test_pipelines_*.py
```

We got `19 passed` in under a second, and every test of the phase passed. Three tests of 'A small pipeline' and 'Test the pipeline' were changed for the new layout: two now look for the day's folder instead of `orders.csv`, and the data test that shows the doubling now asks for `mode="append"` on purpose.

Your own lake may still hold the old layout from 'A small pipeline' and 'Get data from an API' (one `orders.csv` with every day in it). The lake is built only from the drops, which are kept as they came, so you can rebuild it: delete the two old folders and run every drop you have once. Running a drop twice no longer matters:

```bash
rm -r data/lake/orders data/lake/orders_rejected
for drop in data/drops/orders*/orders_*.csv; do uv run python -m orbit.pipelines.orders_pipeline run "$drop"; done
uv run python -m orbit.pipelines.orders_pipeline check-output
```

With the drops of those two pages you get `day=2018-08-01` (347 rows) and `day=2018-08-02` (336 rows, from the partner's service), and `output check passed: ... files=2 problems=0`.

Optional, the timing of theory part 4: this script runs the drop 21 times with each kind of load, taking turns, and prints the medians (the middle value of the sorted times, which a few slow runs cannot pull away). It swaps the writer for one without `fsync` for the last kind:

```bash
uv run python - <<'EOF'
# Time one run of the orders pipeline on the drop of 1 August: the old load against the new.
import logging
import statistics
import tempfile
import time
from pathlib import Path

from orbit.pipelines import idempotent
from orbit.pipelines import orders_pipeline as op

drop = Path("data/drops/orders/orders_2018-08-01.csv")
logging.getLogger("orbit.pipelines").setLevel(logging.ERROR)  # no WARNING line per run
atomic = idempotent.write_csv_atomic  # the real writer, to undo the swap below


def no_fsync(path, columns, rows, durable=True):
    return atomic(path, columns, rows, durable=False)  # the same write, without fsync


kinds = {  # name: (mode, write into a new lake each time?, writer of "replace")
    "append, new lake": ("append", True, atomic),
    "replace, new lake": ("replace", True, atomic),
    "replace, day already there": ("replace", False, atomic),
    "replace without fsync, day there": ("replace", False, no_fsync),
}
times = {name: [] for name in kinds}
with tempfile.TemporaryDirectory() as top:  # a folder in /tmp, deleted at the end
    for i in range(21):  # the kinds take turns, so a busy moment of the server hits all
        for name, (mode, new, writer) in kinds.items():
            lake = Path(top) / (f"{name[:7]}-{i}" if new else "kept")
            idempotent.write_csv_atomic = writer
            start = time.perf_counter()
            op.run(drop, lake=lake, mode=mode)
            times[name].append((time.perf_counter() - start) * 1000)  # milliseconds
            idempotent.write_csv_atomic = atomic
for name, ms in times.items():
    print(f"{name:34s} median {statistics.median(ms):5.1f} ms of {len(ms)} runs")
EOF
```

One of our five batches:

```
append, new lake                   median   9.4 ms of 21 runs
replace, new lake                  median  13.8 ms of 21 runs
replace, day already there         median  12.9 ms of 21 runs
replace without fsync, day there   median   9.6 ms of 21 runs
```

### What you built

- A new module, [`src/orbit/pipelines/idempotent.py`](../../src/orbit/pipelines/idempotent.py): day partitions (`partition_dir`, `partition_day`), the atomic write (`atomic_path`, `write_csv_atomic`), fingerprints (`checksums`, `fingerprint`, the command `checksums`), a crash on purpose (`crash_after`), and repeatable loads into PostgreSQL (`load_day` with `upsert` or `replace`, `load_orders_day`, the command `load-db`)
- The orders pipeline replaces the day's partition atomically by default: `run(..., mode="replace")`, with the old load kept as `mode="append"` and `--crash-after N` for practice; `check-output` checks every day's file (`check_dataset`) and finds `wrong_partition` and `leftover_temp_file`
- The lake's layout for the rest of the phase: `data/lake/orders/day=YYYY-MM-DD/orders.csv` and `data/lake/orders_rejected/day=YYYY-MM-DD/orders_rejected.csv`, each replaced whole; the log added to
- 19 tests that prove it: [`tests/test_pipelines_idempotent.py`](../../tests/test_pipelines_idempotent.py)

**For the assistant:** public names after this iteration. `orders_pipeline`: `run(source, lake, max_rejected_share, mode="replace"|"append", crash_after=None)`, `MODES`, `output_paths(lake, day, mode)`, `dataset_files(dataset_dir)`, `check_dataset(dataset_dir) -> list[(file, line, problem)]`, `append_csv` takes any iterable; the log line "run done" ends with `mode=...`; commands `run FILE [--mode] [--crash-after N]`, `check-output` (checks `lake/orders/`, all files). `idempotent`: `PARTITION_KEY="day"`, `TEMP_MARK=".tmp-"`, `CRASH_EXIT_CODE=137`, `partition_dir`, `partition_day`, `leftovers`, `atomic_path(final, durable=True)` (a context manager that yields a temporary path; works with any writer, such as pyarrow), `write_csv_atomic`, `file_checksum`, `checksums`, `fingerprint`, `crash_after`, `load_day(conn, table, columns, key, day, rows, how)`, `load_orders_day(conn, lake, day, how)`, table `pipeline.order_items`.

## Quiz after

These questions are about what you built and saw. Write your answer on the **Your answer** line under each question. Answer all 10 first, and only then check them in [Answers: quiz after](#answers-quiz-after) at the end of this page.

Reminder: **idempotent** means that running a job again on the same input changes nothing; a **partition** is one day of a dataset in its own folder; an **atomic write** is one that a reader sees whole or not at all; a **checksum** is a fingerprint computed from all the bytes of a file.

**1.** What does it mean that a job is idempotent?

- A. It never crashes
- B. It runs in the same time every night
- C. Running it two, three or ten times on the same input leaves exactly what running it once leaves: f(f(x)) = f(x), like a lift's call button
- D. It can only be run once; a second run is refused

**Your answer:**

**2.** With the old load (`--mode append`), the crash after 170 rows left a file with 160 rows, and `check-output` passed. Why 160, and why did the check pass?

- A. The pipeline rejected 10 rows during the crash; the check passed because the rejected rows were stored
- B. The crash happened in the middle of the drop file, so only 160 rows were read
- C. `check-output` repaired the file before checking it
- D. The last 10 rows were still in Python's buffer (memory) when the process was killed; every stored row is valid, and a check of the stored rows cannot see rows that are missing

**Your answer:**

**3.** Why does the new load write its temporary file in the same folder as `orders.csv`, and not in `/tmp`?

- A. `/tmp` is too small for a CSV file
- B. Files in `/tmp` cannot be renamed
- C. A rename is atomic only inside one file system; from another one, `os.replace()` fails ("Invalid cross-device link", as we saw from `/dev/shm`), and `shutil.move()` would quietly copy and delete, which is not atomic. The same folder is surely the same file system
- D. So that the temporary file is easier to find for the reports

**Your answer:**

**4.** A report opened `orders.csv` a moment before a run's `os.replace()` put the new version onto that name. What does the report read?

- A. The whole old version: it holds the old file (inode) open, and only those who open the name afterwards get the new version. Never a mix
- B. The first half of the old version and the second half of the new one
- C. Nothing: the file disappears during the rename and the report fails
- D. The new version, because the rename changes the bytes of the open file

**Your answer:**

**5.** The pipeline writes the day's file of rejected rows even when no row was rejected (a header only). Why?

- A. Because the csv module cannot write an empty file
- B. To make the run slower and safer
- C. Because `check-output` needs a file of rejected rows to pass
- D. So that a corrected drop with no bad rows also replaces the day's old rejected rows; otherwise problems that were already fixed would stay in the lake

**Your answer:**

**6.** After ten runs on the same drop, the lake's checksums did not change, but the log got ten more "run done" lines. Is the job then not idempotent?

- A. It is not: the log must also stay the same after a second run
- B. It is not: the checksums should change with every run
- C. It is only idempotent if the log is deleted before each run
- D. It is idempotent: idempotency is about the data that others read; the log is the history of every attempt and is added to on purpose (a crashed run must leave its line too)

**Your answer:**

**7.** A corrected drop of 1 August lost one item. Loaded into `pipeline.order_items` with `--how upsert`, the table kept 347 rows; with `--how replace`, it had 346. Why?

- A. An upsert never deletes: the item that is gone from the day stays in the table. "Replace the day" deletes all the day's rows and inserts them again in one transaction, so what is gone goes from the table too
- B. The upsert failed because of the missing item
- C. "Replace the day" lost one row by mistake
- D. The two commands read different lake files

**Your answer:**

**8.** One run took a median of 9.4 ms with the old load and 12.9 to 13.8 ms with the new one, but 9.6 ms with the new one without `fsync`. What costs the extra time?

- A. The temporary file's random name
- B. `fsync`: putting the bytes on the disk at once instead of leaving them in memory for a while; the temporary file and the rename are almost free
- C. Reading the old file before replacing it
- D. Checking the rows twice

**Your answer:**

**9.** A colleague adds a column `loaded_at` with the time of the run (`datetime.now()`) to every stored row. What does that do to the pipeline?

- A. Nothing: an extra column never matters
- B. It makes the pipeline faster, because rows are easier to sort
- C. Every run writes other bytes, so no two runs can be compared and the job is no longer idempotent; take times from the input (the drop's day), and keep the run's time in the log
- D. It makes the pipeline idempotent, because each row now says when it was written

**Your answer:**

**10.** A run with the new load was killed after 170 rows on a day that was already stored. What did the day's folder hold, and what happened at the next run?

- A. A half-written `orders.csv`; the next run added the missing rows
- B. The old `orders.csv`, untouched, and a hidden temporary file with the crashed run's rows; `check-output` reported `leftover_temp_file`, and the next run removed it and ended with the checksums of one clean run
- C. Nothing at all: the crash deleted the day
- D. Two complete copies of the day

**Your answer:**

**Done?** Check yourself in [Answers: quiz after](#answers-quiz-after).

## Interview questions

After this iteration you can answer these. Pick two, say your answer out loud in under 2 minutes, then compare with the [model answers](#answers-interview-questions) at the end of this page.

A few words appear in almost every question:

- **Pipeline:** a program that fetches data, checks it and stores it, every night, without anyone watching.
- **Idempotent:** running it again on the same input changes nothing.
- **Partition:** one piece of a dataset, such as one day, stored and replaced on its own.
- **Upsert:** insert a row whose key is new, update the row whose key exists.

### Data engineering

**1. What makes a pipeline idempotent, and why does it matter?**

*Think of crashes, retries, backfills and double deliveries; of replacing a partition, atomic writes and upserts; of the clock, random ids and side effects; and of how you prove it.*

**2. How do you write a file so that a crash never leaves half of it?**

*Think of a temporary file, a rename, why the rename is atomic, why the same file system, and fsync.*

**3. Upsert, delete-and-insert, or swap: when would you use each?**

*Think of what happens to a row that disappeared from the source, of many writers at once, and of how much each one writes.*

**4. A nightly job crashed halfway. How do you recover?**

*Think of what an idempotent job lets you do, what you check first, and how you would know that rows are missing.*

### Pipelines and design

**5. Your input arrives "at least once". How do you avoid duplicates end to end?**

*Think of keys, of idempotent writes, and of side effects that happen outside your data.*

**6. Which things make a job not idempotent, and how do you fix each?**

*Think of append, now(), random ids, counters, e-mails, and the input itself.*

### From the question banks

The folder [questions/](../../questions/) holds three lists of interview questions, with an estimate of how often each one is asked: **AI** (AI engineering), **DE** (data engineering) and **ML** (machine learning engineering). The number is the question's number in its list. This iteration prepares you for the questions below. Ask yourself each one. The last column says where on this page the answer is.

| Bank | Question | Where the answer is |
|---|---|---|
| DE 253 | Idempotency of pipelines: what it is, why it matters, and how you build it. | [Interview questions 1 and 6](#answers-interview-questions), [Theory, parts 1 to 6](#1-idempotent-the-same-result-however-many-times), [Practice, steps 1 to 3](#1-see-the-problem-a-crash-halfway-then-a-re-run-3-min) |
| ML 470 | An idempotent pipeline without duplicates. | [Interview questions 1 and 5](#answers-interview-questions), [Theory, parts 3, 5 and 7](#3-cure-1-replace-the-whole-day-overwrite-a-partition), [Practice, steps 2 and 4](#2-the-new-load-run-it-once-then-ten-more-times-2-min) |

## Finish

1. Add a row for this iteration to the [progress table](../README.md#progress), with your two quiz scores and the date, for example:

```
| 085 | [Idempotency: safe to run twice](phase-08-python-pipelines/085-idempotency-safe-to-run-twice.md) | Build | 6/10 | 9/10 | 2027-02-26 |
```

2. Add what you measured to the [scoreboard](../../docs/scoreboard.md), with your own numbers from practice steps 2 and 5 (put the next free number in the first column):

```
| N | 085 · Idempotency: safe to run twice | One run of the drop of 2018-08-01 (358 rows), new load (replace the day's partition, atomic write with fsync) against the old (append); median of 21 runs, 5 batches | 12.1-15.5 ms (append: 8.3-11.1 ms; replace without fsync: 8.4-11.2 ms) | 1 run and 11 runs: the same checksums; crash after 170 rows, then a re-run: the checksums of one clean run | the snippet of practice step 5; checksums of step 2 |
```

3. Update the counts in the README (how many iterations you have finished, how ready you are for each interview, how far the next milestone is):

```bash
uv run python scripts/build_roadmap.py
```

4. Save a snapshot of your work in git (the project's history) and upload it. `git status` first: nothing under `data/` may be in the list (it is in `.gitignore`):

```bash
git status
git add -A
git commit -m "Iteration 085: Idempotency: safe to run twice"
git push
```

## Answers

Open each part only after you have answered its questions.

### Answers: quiz before

**1. D.** Taught in 'A small pipeline: read, check, write', theory part 3. A seed fixes the random numbers, and adding the day's number gives every day its own seed: the same day always gives the same file, and another day other places. That makes `make-drop` itself idempotent, which this page relies on: the drop you make is byte for byte the drop we measured.
*Why not the others:* A: a file that changes every time could never be checked against known answers. B: the day is part of the seed, so the places differ between days. C: a seed can be any whole number.

**2. A.** Taught in 'A small pipeline: read, check, write', theory part 7. `source_file` makes every stored row say which drop it came from (this is called **lineage**). It is also the same on every run of the same drop, so it does not break the checksums of this page.
*Why not the others:* B: where a row goes is decided by the pipeline's code, not by a column. C: the key is (`order_id`, `order_item_id`). D: the pipeline never deletes or changes the drop.

**3. D.** Taught in 'Test the pipeline', theory part 5. `run()` remembers the key of every good row; a later good row with the same key is rejected as `duplicate_key`, and the first is kept. That works inside one file; across runs nothing stopped repeats until this page.
*Why not the others:* A: that was the gap the tests found. B: one repeated row is a row problem, not a file problem. C: the pipeline does not judge which version is right by its price.

**4. B.** Taught in 'Test the pipeline', theory part 3. pytest reads `conftest.py` by itself; its fixtures can be used by every test file in its folder and below. This page's tests did not need one: they write their own drops of several days with a small helper.
*Why not the others:* A: pytest finds tests by their names, with no list. C: ruff's settings live in `pyproject.toml`. D: it is not a test file at all.

**5. B.** Taught in 'Test the pipeline', theory part 8. A deterministic test gives the same result every time: no clock, no randomness without a seed, no network. The same rule, applied to the data, is what this page calls idempotent: no `now()` and no random ids in the stored rows.
*Why not the others:* A: a temporary folder with a fixed drop gives the same result every time. C: the inputs of `parametrize` are fixed. D: an expected exception is as deterministic as an expected value.

**6. C.** Taught in 'Duplicates and upserts', theory part 4. An upsert inserts or updates; it never deletes. A3 stays. This page meets the same fact in its table: after a corrected drop lost an item, the upsert kept it.
*Why not the others:* A: deleting rows missing from the source is what `MERGE ... WHEN NOT MATCHED BY SOURCE` does, not `ON CONFLICT`. B: rows that are not in the batch are not touched. D: rows without a partner are no conflict at all.

**7. A.** Taught in 'Duplicates and upserts', theory part 4. A "conflict" means breaking a unique rule, so there must be one on exactly the conflict target. Our table `pipeline.order_items` has the primary key (`order_id`, `order_item_id`) for this reason.
*Why not the others:* B: indexes on other columns do not define a conflict. C: without the constraint PostgreSQL refuses the command. D: `MERGE` is a different command, not a preparation.

**8. D.** Taught in 'Transactions and isolation', theory part 1. The write-ahead log is on disk before the commit answers, and is replayed after a crash. This page does the same for a file: `fsync` puts the bytes on the disk before the rename makes them visible.
*Why not the others:* A: memory is lost in a power cut. B: rewriting tables would be far too slow; the log is small. C: copying to a second server is replication, a different promise.

**9. C.** Taught in 'Get data from an API', theory part 7. Both sources describe the same shop, so loading 1 August from both would have stored its orders twice. With this page's layout, one day is one partition from one source; a second source for the same day would replace the first.
*Why not the others:* A: the shop has orders on 1 August. B: the rate limit does not depend on the day. D: the day of the week played no part.

**10. A.** Taught in 'A small pipeline: read, check, write', theory part 6. With `%d` and the value passed apart, the logging module builds the text only if the line is written; an f-string builds it always, even for a DEBUG line that is skipped.
*Why not the others:* B: f-strings work anywhere. C: `%d` writes a whole number; it does not shorten the log. D: both give the same text.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress).

Now go back up and read the [theory](#theory).

### Answers: quiz after

**1. C.** Theory part 1. f(f(x)) = f(x): doing it again gives the same as doing it once. Our proof: 1 run and 11 runs gave the same checksums, `7f1471c3...`.
*Why not the others:* A: an idempotent job can crash; it is safe to start again after it. B: speed has nothing to do with it. D: refusing a second run is a run lock, a different tool ('Run it every night: cron').

**2. D.** Theory part 2 and practice step 1. Python collects written text in an 8,192-byte buffer; `os._exit()` killed the process before the last 10 rows were handed to the operating system. The 160 rows on disk are each valid, so a check of rows passes. Only counting against the input (358 in, 160 stored, no rejected file) shows the gap.
*Why not the others:* A: rejected rows go to another file, and none was written. B: the whole drop was read before writing started. C: `check-output` only reads; it never repairs.

**3. C.** Theory part 4. The operating system can rename atomically only when the bytes are already on the right file system. Across two it refuses with `EXDEV`, "Invalid cross-device link", and `shutil.move()` falls back to copying, which a reader can see half-done.
*Why not the others:* A: size is not the issue. B: files in `/tmp` can be renamed inside `/tmp`. D: no report reads temporary files; that is the point of the hidden name.

**4. A.** Theory part 4. A name points to an inode; the rename points the name at a new inode. A reader that already opened the old one keeps reading it whole (inode 31859073), new readers get the new one (31859074).
*Why not the others:* B: a mix is exactly what an atomic rename rules out. C: the Linux manual promises the new name is never missing during the replace. D: the old file's bytes are not changed; a new file takes the name.

**5. D.** Theory part 3. The day's rejected file is part of the day's partition and is replaced like the good rows; an empty day must replace the old version too, or fixed problems keep showing up. The test `test_a_corrected_drop_replaces_its_day_and_no_other` checks it.
*Why not the others:* A: the csv module can write a header alone. B: it costs almost nothing. C: `check-output` checks the good rows.

**6. D.** Theory part 3 and practice step 2. The data that reports and the next steps read stayed byte for byte the same. The log is a diary of attempts; making it "idempotent" would hide that the job ran eleven times, or that one run crashed.
*Why not the others:* A and C: a log that forgets runs is a worse log, not a more idempotent job. B: changing checksums would mean the data changes with every run, the opposite.

**7. A.** Theory part 5 and practice step 4. `INSERT ... ON CONFLICT` only inserts and updates. "Replace the day" removes all of the day's rows and inserts the new ones, in one transaction, so the table matches the lake (346 rows).
*Why not the others:* B: the upsert worked: `updated=1`. C: 346 is right; the corrected day has 346 items. D: both read `day=2018-08-01/orders.csv`.

**8. B.** Theory part 4 and practice step 5. Without `fsync` the new load cost only 0.1 to 0.3 ms more than the old one; with it, 3.5 to 4.5 ms more. Waiting for the disk is the price of a file that survives a power cut.
*Why not the others:* A: making a name takes microseconds. C: the new load does not read the old file. D: the checks are the same in both modes.

**9. C.** Theory part 6. A clock value in the data makes every run different, so the checksums never match and a copy never looks like a copy. Use the logical date (the day the data is for, from the drop's name) and log the run's time.
*Why not the others:* A: any column that changes per run changes the bytes. B: speed is not the issue. D: it does the opposite.

**10. B.** Theory part 7 and practice step 3. The crashed run only ever wrote into its temporary file, so the real day was never touched; the next run's first step removed the leftover, and the result had the fingerprint of one clean run.
*Why not the others:* A: that is what the old load did. C: nothing deletes the day; a crash before the rename changes nothing. D: the second copy only existed under the temporary name, and only partly.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress) next to your quiz-before score.

Next: the [interview questions](#interview-questions).

### Answers: interview questions

Read these only after you have answered out loud. The words in **bold** are the proper technical terms: use them in a real interview. The plain explanation next to each one is for you, so you understand what you are saying.

#### 1. What makes a pipeline idempotent, and why does it matter?

- **Definition.** A pipeline is **idempotent** when running it again on the same input leaves exactly the same result: f(f(x)) = f(x).
- **Why it matters.** Jobs are re-run all the time: after a **crash**, by a scheduler's **retry**, in a **backfill** after a bug fix, and inputs arrive twice under **at-least-once delivery**. If a re-run changes the data, every one of those normal events corrupts it silently. Ours did: a crash after 170 rows and a re-run stored 507 rows and 69,806.69 reais for a day of 48,431.03. If re-runs are safe, "run it again" is the recovery plan for almost everything.
- **How.** Decide the unit a run owns (here one day) and the **key** of a row. Then:
  - files: **overwrite the partition** (`day=2018-08-01/`) as a whole, never append;
  - **atomic writes**: a temporary file in the same folder, `fsync`, then a rename, so a crash leaves the old version, never half;
  - tables: **upsert** by key (`INSERT ... ON CONFLICT DO UPDATE`), or **delete-and-insert the partition in one transaction** when rows can disappear;
  - no `now()`, no random ids, no counters in the data; the **logical date** comes from the input, not the clock;
  - side effects (e-mails, payments) guarded by an **idempotency key** and done after the commit.
- **Proof.** Run once, take **checksums**; run ten times; compare. Crash halfway on purpose (**fault injection**), re-run, compare with a clean run. Put both in tests.
- **What stays append-only on purpose:** the log, which is the history of attempts.

#### 2. How do you write a file so that a crash never leaves half of it?

1. Write to a **temporary file in the same folder** (a name readers ignore: hidden, not ending in `.csv`).
2. **`fsync`** the file, so its bytes are on the disk.
3. **`os.replace(temp, final)`**: a rename is **atomic** on one file system (a POSIX requirement): it changes one entry in the folder's list of names. Readers see the whole old file or the whole new one; a reader that opened the old one keeps it.
4. **`fsync` the folder**, so the new name survives a power cut.
5. On an error, delete the temporary file; after a kill, the next run removes leftovers.

Why the **same file system**: across file systems the bytes must be copied, so the rename fails (`EXDEV`, "Invalid cross-device link"), and `shutil.move()` falls back to copy-and-delete, which is not atomic. Do not use `/tmp` for this: it is often a separate file system. The cost we measured: 3.5 to 4.5 ms per run, almost all of it `fsync`. For many files at once, swap a folder or use a table format (Delta Lake, Iceberg) that switches a list of files atomically.

#### 3. Upsert, delete-and-insert, or swap: when would you use each?

- **Upsert** (`INSERT ... ON CONFLICT DO UPDATE ... WHERE IS DISTINCT FROM`): rows are added or changed, never removed; only changed rows are written; safe with many writers at once. It needs a unique key. It **never deletes**: our corrected day kept a removed item (347 rows instead of 346).
- **Delete the partition and insert it again, in one transaction**: the source is the complete truth of its partition (a day), and rows can disappear. Readers never see the day empty, a crash rolls back. It rewrites every row of the day each time.
- **MERGE** with `WHEN NOT MATCHED BY SOURCE ... DELETE`, limited to the partition: one command for insert, update and delete, when there is a single writer ('Duplicates and upserts').
- **Build a new table and swap** (rename in a transaction): a whole small table rebuilt each night; the table version of "temporary file, then rename".
- **Files**: overwrite the partition atomically; there is no row-level update in a CSV or Parquet file.

#### 4. A nightly job crashed halfway. How do you recover?

- If the job is idempotent: **fix the cause if there is one, and run it again** for the same logical date. Nothing to clean by hand. Ours: the re-run removed the crashed run's leftover and gave the fingerprint of one clean run.
- Check what a reader may have seen: with atomic writes, the old day or nothing; with appends, half a day that **passes row-level checks**. Reconcile counts against the input (rows in = good + rejected) to find missing rows.
- Read the log: a "run start" without "run done" marks the crashed attempt; the data tests (`leftover_temp_file`, `duplicate_key`) tell you what state the lake is in.
- If the job is not idempotent: stop it, remove what the half run wrote (by partition or by a run id), and only then re-run. Then make it idempotent.
- Afterwards: alert on failures (exit codes), and stop two runs from overlapping (a **run lock**, 'Run it every night: cron').

#### 5. Your input arrives "at least once". How do you avoid duplicates end to end?

- Accept that copies will come; make every **write idempotent** instead of hoping. "Exactly once" in practice is **at-least-once delivery plus an idempotent receiver**.
- Give every record a stable **key** from the data (order and item, or the sender's message id), never a random id made on arrival.
- Write by key: **upsert** (or `ON CONFLICT DO NOTHING` for exact copies), or replace the whole partition the record belongs to.
- Deduplicate inside a batch before an upsert: one command cannot change the same row twice.
- Guard **side effects** with an idempotency key and a record of what was done; do them after the commit.
- Check the output: a data test for unique keys across the whole dataset (our `check_dataset()` keeps one set of keys for all days).

#### 6. Which things make a job not idempotent, and how do you fix each?

| Culprit | Fix |
|---|---|
| append / plain `INSERT` | overwrite the partition, or upsert by key |
| `now()` in the data | times from the input; the run's time in the log |
| `date.today()` to pick the day | pass the **logical date** in |
| random ids (`uuid4()`) | ids from the key, or a hash of the key |
| counters, "last number + 1", run numbers | compute from the data |
| e-mails, payments, calls to partners | idempotency key, record of what was sent, after the commit |
| deleting or moving the input | keep the inputs; rebuild from them |
| writing straight into the real file | temporary file in the same folder, then rename |

Randomness that never reaches the data (a temporary file's name) is fine.

---

<!-- nav:start -->
**Previous:** [084 · Test the pipeline](084-test-the-pipeline.md) · **Next:** [086 · File formats](086-file-formats.md) · [Phase 08: The first pipeline](README.md) · [Roadmap](../../ROADMAP.md)

**Next milestone:** *Your pipeline runs by itself every night.* (Run it every night: cron, in 7 iterations)
<!-- nav:end -->
