# 118 · Track every experiment

`Platform` · `Build` · [Phase 11: Ship the first model](README.md) · 30 minutes

**Goal:** stop keeping the history of the late-delivery model in your head and in a scrolled-away terminal. Record every training run automatically on a tracking server: every setting, every exam number, the version of the code and of the data, the model file, a report and a small chart. Then run twenty training runs honestly (chosen on the spring months, never on the exam), compare them in a table that the server returns instead of a table typed from memory, take the winner to the exam once, and see the record catch a winner that loses.

**You will learn:** what experiment tracking is, and the four things a tracking tool stores about a run (params, metrics, tags, artifacts), each with our example; what a record needs so that its number can be trusted months later (the settings, the scores, the code with its commit and whether it was "dirty", a fingerprint of the data, the files): lineage; how MLflow is built (a client library, a tracking server, a database for the records and a folder for the files) and why our project runs the server through `uvx`; why the tracking of our command is a switch you turn on (`--track`) and not always on; how to run a sweep without peeking at the exam, and how to decide in advance which number picks the winner; how to compare runs with `mlflow.search_runs` and its filter language, and the trap that params are text; what MLflow's autolog records for our pipeline and what it misses; what a tracking server adds to a CSV file written by hand, what it costs per run (measured), and which other tools do the same job.

**Words you need first:**

- **Terminal, uv:** the terminal is the text window where you type commands; **uv** is the tool that installs Python and the libraries the project needs, and `uv run ...` runs a command with them ('Setup and first LLM call'). All commands on this page run in the project folder, `~/orbit`.
- **The late-delivery model, the exam, Leo's list:** a scikit-learn **pipeline** (fill the missing values with the training medians, put the three inputs on one scale, a logistic regression) trained on the orders bought before 1 June 2018 and scored on the **exam**, the 18,603 orders of June to August 2018, 672 of them late ('The first model, end to end'). **Leo's list** is the riskiest 5% of the orders, the ones Leo's team calls: 930 exam orders over 90 days ('The threshold is a business decision').
- **Settings, Evaluation:** `Settings` holds every choice of a training run (inputs, cut date, alpha, threshold, share of calls, calibration bins, model file) in one frozen dataclass; `evaluate()` returns every exam number as an `Evaluation` and prints nothing; `end_to_end()` runs the whole life of the model and returns its results ('Python that other people can read').
- **Alpha:** the strength of the penalty on large weights of the logistic regression; 1.0 is scikit-learn's default, 0 means no penalty ('Regularization: L1 and L2').
- **Validation:** months of the past set aside to choose settings, so that the exam stays unseen until the choice is made; for this model, train on the orders before March 2018 and score on March to May ('An honest exam: validation').
- **Hash, commit:** a **hash** turns any data into a short code (SHA-256 is a well-known recipe); the same data always gives the same code ('The eval harness and the gate'). A **commit** is one saved snapshot of the project in git, named by a hash.

> **From Leo, head of customer support:** Twice this month someone told me "the new version of the late-delivery model catches more late orders", and when I asked which version, trained how, and how many more, nobody could show me; the numbers were in a terminal that had been closed. My team will plan its mornings around this list. From now on, please keep a record of every training run that anyone can open later, with the settings, the scores and the model itself, so that "better" comes with proof.

## How to use this page

Everything for this iteration is on this one page. Work from top to bottom, and do not look at the answers before you have answered.

| Step | What you do | Time |
|---|---|---|
| [Quiz before](#quiz-before) | Answer 10 questions about earlier iterations, then check them | 5 min |
| [Theory](#theory) | Read what a record of a run holds, how MLflow stores it, and what the sweep found | 5 min |
| [Practice](#practice) | Start the server, record one run, run the sweep, compare from the server, take the winner to the exam | 10 min |
| [Quiz after](#quiz-after) | Answer 10 questions about what you did, then check them | 5 min |
| [Interview questions](#interview-questions) | Answer two out loud, then compare with the model answers | 5 min |
| [Finish](#finish) | Write down your scores and what you measured, and save your work | 2 min |
| [Answers](#answers) | All the answers, at the end of the page | |

## Quiz before

All 10 questions come back to what earlier iterations taught. Two come from 'Python that other people can read', whose `Settings` and `evaluate()` this page records; one each from 'The eval harness and the gate' and 'Idempotency: safe to run twice', which first wrote down versions and fingerprints; three from the phases this page leans on for choosing honestly ('An honest exam: validation', 'The threshold is a business decision', 'Is the difference real?') and one from 'Regularization: L1 and L2'; and two from further back: 'Test the pipeline' and 'Run it every night: cron'. Each one is marked *review* with the iteration it comes from. Write your answer on the **Your answer** line under each question, or run `uv run python scripts/quiz.py 118` to answer by clicking. Answer all 10 first, and only then check them in [Answers: quiz before](#answers-quiz-before) at the end of this page.

A few words used below: the **exam** is the 18,603 orders of June to August 2018 that the model never saw while learning; a **hash** (or fingerprint) is a short code computed from data, the same for the same data.

**1.** *(review: 'Python that other people can read')* `Settings` holds every choice of a training run of the late-delivery model, but it has no field for a random seed (the starting number of a random generator). Why?

- A. A seed is set once for the whole project in `pyproject.toml`
- B. scikit-learn refuses a seed for logistic regression
- C. Nothing in this model is random (the split is by date and the solver gives the same answer every time), and a setting that changes nothing would make readers think it matters
- D. The seed is hidden inside `cut_date`

**Your answer:**

**2.** *(review: 'Python that other people can read')* `evaluate()` returns an `Evaluation` object and prints nothing. Which reason did that page give?

- A. Printing is slow on a shared server
- B. pandas cannot print a dataclass
- C. Tests, a record of a training run or a service can read its fields; a printed line can only be read by a person, and the caller decides what to show
- D. So that nobody can see the exam numbers by accident

**Your answer:**

**3.** *(review: 'The eval harness and the gate')* The scorecard of the eval harness writes the git commit, whether the tree was **dirty**, and a hash of every `.py` file under `src/orbit/`. Why the hash, when the commit already names the code?

- A. git commits can be deleted, hashes cannot
- B. Dirty means the code that ran had changes that were not committed, so the commit alone does not say which code ran; two dirty runs with the same hash of the files ran the same code
- C. The hash makes the harness faster
- D. The commit names only the tests, not the code

**Your answer:**

**4.** *(review: 'Idempotency: safe to run twice')* How did that page **prove** that the nightly job is safe to run twice?

- A. Run it once, take a fingerprint (the SHA-256 checksums of the lake's files and one fingerprint of them all), run it ten more times, and compare: the same fingerprint
- B. By reading the code carefully
- C. By counting the lines of the log: one line per run
- D. By running it once and checking that it ended with exit code 0

**Your answer:**

**5.** *(review: 'An honest exam: validation')* To choose between settings, the phase 'Is the model any good?' kept a **holdout**: train on the orders before March 2018, score on March to May. Why not choose on the exam itself?

- A. The exam is too small to give any score
- B. The exam months have no late orders
- C. Choosing on the exam is allowed if you choose only once
- D. Each choice made on the exam turns it a little into training data: the best of many settings on the exam looks better than it will be on new orders, and no unseen data is left to check

**Your answer:**

**6.** *(review: 'The threshold is a business decision')* A threshold chosen honestly on the validation months (0.0593) lost R$ 28,880 against calling nobody on the exam. What was the reason?

- A. The threshold was computed with a bug
- B. The spring months were "stormy" (more late orders) and the summer exam months calm: the model's probabilities were far too high for the exam, so the line chosen in spring called far too many summer orders
- C. The exam had more orders than the validation months
- D. The prices of the four boxes changed between spring and summer

**Your answer:**

**7.** *(review: 'Regularization: L1 and L2')* That page's table says that our ridge with price λ = 0.1 on 77,453 rows is scikit-learn's `Ridge(alpha=7745.3)`. What is the lesson?

- A. scikit-learn's `alpha` is always 0.1
- B. Each library writes the penalty its own way (a sum or a mean, a half or not), so a number copied from one class into another without the table means something else
- C. Ridge and lasso give the same line
- D. The number of rows never matters for a penalty

**Your answer:**

**8.** *(review: 'Is the difference real?')* Two versions are graded on the same fifty cases. What does a **paired** comparison look at?

- A. Only the cases that flipped (passed with one version, failed with the other); a case both pass or both fail says nothing about which is better
- B. The two totals, side by side
- C. Only the cases both versions fail
- D. A new random set of cases for each version

**Your answer:**

**9.** *(review: 'Test the pipeline')* What did that page recommend for the unit tests of code that talks to the outside world (an API, a model, a server)?

- A. Run them against the real server, so they test the real thing
- B. Skip them: such code cannot be tested
- C. Run them once a week, by hand
- D. Tiny made-up inputs in a temporary folder, and fakes in place of the outside world, so the tests need no network and run in a fraction of a second

**Your answer:**

**10.** *(review: 'Run it every night: cron')* You type `export SOME_SETTING=...` in your terminal, and your script works. Under cron, the same script does not see the setting. Why?

- A. cron deletes environment variables (named values a program gets from the shell that starts it) on purpose for safety
- B. `export` works only for numbers
- C. cron runs jobs one hour late
- D. cron starts jobs with a small environment of its own: it reads none of your shell's start files and none of the `export`s you typed, so a job must set what it needs itself

**Your answer:**

**Done?** Check yourself in [Answers: quiz before](#answers-quiz-before), then come back and read the theory.

## Theory

What a record of a training run must hold, how MLflow stores it, how the late-delivery model now records itself, and what twenty recorded runs showed. Every new word is explained the first time it appears. The numbers come from runs on our server (Python 3.12.16, scikit-learn 1.10.0, the client mlflow-skinny 3.19.0, the server MLflow 3.19.0) on 27 December 2026; each command is in the practice.

### 1. Twenty runs, one memory

In 'Python that other people can read' the model got a command line: `--alpha 10`, `--cut-date 2018-03-01`, `--model-file ...`. Trying a setting became one command. That makes a new problem: after twenty commands, the terminal has scrolled away, the model file has been overwritten twenty times, and the answer to Leo's question ("which version, trained how, and how many more late orders?") is in nobody's head. It is like baking twenty versions of a cake and writing nothing down: you remember that one of them was great, not which one.

**Experiment tracking** is writing down every training run, automatically, in one place, so that runs can be compared later and any result can be traced back to what produced it. Every tracking tool uses about the same words:

| Word | Meaning | Our example |
|---|---|---|
| **Run** | one execution of the training code, and everything recorded about it | `train --track` once |
| **Experiment** | a named group of runs that answer one question | `late-delivery` |
| **Param** (parameter of a run) | a setting the run was given, stored as text | `alpha = "1.0"`, `cut_date = "2018-06-01"` |
| **Metric** | a number the run measured, stored as a number so it can be sorted | `auc = 0.734282`, `caught_in_top = 76` |
| **Tag** | a free label of the run, text | `git.dirty = "true"`, `period = "exam"` |
| **Artifact** | a file stored with the run | the model file, `report.txt`, `chart.txt` |

The difference between a param and a metric is the direction: a param goes in before the run (you chose it), a metric comes out of it (the run measured it). That matters for searching, as part 6 shows.

### 2. What a record must hold: lineage

A score without its history is a rumor. "AUC 0.7343" is worth something only if we can also say what produced it. **Lineage** is that history: which settings, which code, which data led to a result. Our record of a run holds five things:

1. **The settings.** Every field of `Settings` as a param: `features`, `cut_date`, `alpha`, `threshold`, `call_share`, `calibration_bins`, `model_file` (7 params). Because `Settings` holds every choice of a run ('Python that other people can read'), "every setting" is one loop over its fields, and a field added later is recorded without anyone remembering to add it.
2. **The scores.** Every number of the `Evaluation` (orders, late, called, caught, right, flagged, caught_in_top, the cost of the list and of calling nobody, AUC, mean probability, calibration error, Brier score), its three derived numbers (accuracy, baseline accuracy, saving), the seconds of `fit()` and the size of the model file: 18 metrics.
3. **The code.** The commit that was checked out, whether `src/` had changes that were not committed (**dirty**: then the commit alone does not say which code ran), how many files differed, and a hash of every `.py` file under `src/orbit/`. This is the version of the scorecard of 'The eval harness and the gate'; we reuse its function `tree_hash()`. Dirty counts only `src/`: an unfinished page does not change how a model trains.
4. **The data.** A **fingerprint**: a short code computed from every value the run used. Below.
5. **The files.** The model file itself, the report the command prints (`report.txt`) and a small chart drawn with characters (`chart.txt`).

**The data fingerprint.** The data live in the shop's database, which can change: a correction, a reload. A run must say which data it saw. Copying 96,470 orders into every record would be heavy, so we store a code computed from them:

> fingerprint = the first 16 characters of SHA-256( h₁ h₂ … hₙ ), where hᵢ = hash of row i (order id, purchase time, label, the inputs)

Read it as "hash every row the run used into one 64-bit number with pandas' `hash_pandas_object`, put the numbers one after another, hash that list with SHA-256 and keep the first 16 hexadecimal characters" (hexadecimal: the digits 0 to 9 and the letters a to f). For the model of the course, the 96,470 orders of the run below gave `b5abbaa623c2543c`. Change one weight in the database, and the code is completely different; reorder the rows, or use another set of inputs, and it changes too. So two runs with the same fingerprint saw the same values, and two runs with different fingerprints did not, even if nobody noticed the change. (A surprise waits in 'Which model is the real one? A registry': two reads of the same orders from the database do not give distances that agree to the last digit, so the code changes from load to load. That page finds out why.) (It changes with the inputs on purpose: it describes the data the run *used*. The runs of the sweep that leave one input out have their own fingerprints.)

The tags of one recorded run of the model of the course, from the server:

```text
period            exam
git.commit        593a5d69da40f3580b819d17cc41c777c9654c2f
git.dirty         true
git.changed_files 12
git.src_fingerprint 1510b390b35f
data.fingerprint  b5abbaa623c2543c
data.train_rows   77867
data.test_rows    18603
data.test_first_day 2018-06-01
data.test_last_day  2018-08-29
sklearn.version   1.10.0
```

MLflow adds seven tags of its own, among them the user, the file that ran, and `mlflow.source.git.commit` (it reads the commit with the library GitPython). It does not record whether the tree was dirty, which is why we add our own.

**What lineage does not do yet.** The record says *which* data and code ran. It cannot bring them back: the fingerprint is a code, not a copy of the orders. Keeping a version of the data and of the model that can be rebuilt is the job of 'Which model is the real one? A registry'.

### 3. How MLflow is built

**MLflow** is an open-source tool (its code is public and free to use) for experiment tracking, made by Databricks and used by many companies. It has two halves, like a notebook and a library that keeps the notebooks:

- the **client**: the Python library your training code calls (`mlflow.log_params(...)`, `mlflow.log_metrics(...)`); it sends the records over HTTP (the language of the web);
- the **tracking server**: a program that receives the records of everybody, stores them, serves them back through an **API** (a fixed set of requests that programs can send, such as "find runs where AUC > 0.66"), and shows them on a web page, the **UI** (user interface).

The server keeps two kinds of things in two places: the **backend store**, a database for params, metrics and tags (ours: SQLite, a database that lives in one file, `data/mlflow/mlflow.db`), and the **artifact store**, a folder for the files (`data/mlflow/artifacts/`). The folder `data/` is git-ignored: records are not code.

**Why the server runs through `uvx`.** Every MLflow 3.x release requires pyarrow older than version 27, and our project needs pyarrow 27 (the pages of 'The first pipeline' depend on it). So the full `mlflow` package cannot be installed into our project. Two pieces solve it:

- the project depends on **mlflow-skinny 3.19.0**, MLflow's light client: it logs runs, params, metrics and artifacts over HTTP, but cannot open a SQLite store itself (without a server it refused with `UnsupportedTrackingStoreURIException: ... unsupported URI 'sqlite:///.../mlflow.db'`);
- the server is the full MLflow of the same version, started with **uvx** (uv's command that runs a tool in its own throw-away environment, never installed into the project): `uvx --from 'mlflow==3.19.0' mlflow server ...`. The first start downloads it into uv's cache; later starts reuse the cache.

The client finds the server through the **environment variable** (a named value a program gets from the shell that starts it) `MLFLOW_TRACKING_URI=http://127.0.0.1:5050`.

**Two settings of the server that matter:**

- `--artifacts-destination data/mlflow/artifacts` makes the server **proxy** the files: clients upload them to the server over HTTP, and the server writes them into its folder. The other way, `--default-artifact-root data/mlflow/artifacts`, tells each client to write the files *itself* into that folder; it works only when the client sits on the same computer and sees the same folder (in our test each run's file address became the full path of the folder on disk, and the client wrote its files there directly). A server several people share needs the first way. MLflow's own help says: "Enables serving of artifact uploads, downloads, and list requests by routing these requests to the storage location that is specified by '--artifacts-destination' directly through a proxy." With it, a run's files have addresses like `mlflow-artifacts:/1/<run id>/artifacts`.
- **Port 5050**, not MLflow's default 5000: on our server, port 5000 is taken by another program (a container called `registry`), and two programs cannot listen on one port.

**Not the file store.** Older MLflow kept everything in a folder `./mlruns`. In MLflow 3.19 that "filesystem tracking backend" is "in maintenance mode and will not receive further updates", and it refuses to start unless you set `MLFLOW_ALLOW_FILE_STORE=true`. We use the database store instead.

### 4. The late-delivery model records itself

Two new modules in `src/orbit/models/delivery/`, and one new option:

```
tracking.py   git_state(), data_fingerprint(), text_chart(), run_record() -> RunRecord,
              log_record(), append_csv(), settings_from_params(), track()
sweep.py      grid() of 20 Settings, run_sweep(), compare(), exam(); the sweep command
train.py      --track: record this run (needs MLFLOW_TRACKING_URI and a running server)
```

**`run_record()` is pure.** It turns the result of one run (the `EndToEnd` of `end_to_end()`) into a `RunRecord`: the name, the 7 params, the 18 metrics, the tags and the two text files. It sends nothing. **`log_record()`** sends a record: it opens a run, writes the params, metrics and tags, turns each text into a file (`mlflow.log_text`), copies the model file (`mlflow.log_artifact`), and closes the run. Splitting "what to record" from "send it" lets the tests check every field of a record with a fake in place of MLflow, so they need no server ('Test the pipeline' recommended fakes for the outside world).

**Why `--track` is a switch, and off by default.** We considered three ways: always record, record when `MLFLOW_TRACKING_URI` is set, record when asked. We chose the last:

- Every earlier page runs `uv run python -m orbit.models.delivery.train` and shows its output. With tracking off, it prints exactly what it printed before (we compared the outputs: only the two timing lines move, as on every run), needs no server, and does not even load MLflow (importing it took 1.27 to 1.34 s, 5 runs).
- A variable set in one terminal leaks into every later command of that terminal: a forgotten `export` would quietly fill the server with runs that nobody meant to record. A flag on the command line is visible in the command itself.
- With `--track`, the command checks that the server answers **before** training (MLflow's client otherwise retries a refused connection several times with growing pauses before giving up), and stops with a clear message if `MLFLOW_TRACKING_URI` is not set.

"Automatic" here means: once you ask for a record, nothing is typed by hand. The sweep records every one of its runs without a flag, because recording is its whole job.

**The chart.** No plotting library is installed, so `chart.txt` is a table drawn with characters: the exam orders sorted by the model's probability, riskiest first, cut into ten groups of about 1,860, with the late orders of each group as a bar. For the model of the course:

```text
orders sorted by the model's probability, riskiest first, in 10 groups
  1   1,861 orders  mean p 0.186  late   143 ( 7.7%) #################################
  2   1,861 orders  mean p 0.124  late   174 ( 9.3%) ########################################
  3   1,861 orders  mean p 0.109  late   116 ( 6.2%) ###########################
  4   1,860 orders  mean p 0.099  late    87 ( 4.7%) ####################
  ...
 10   1,860 orders  mean p 0.031  late     8 ( 0.4%) ##
```

Two things show at a glance: the ranking works (the bars shrink from 143 to 8), but not at the very top (group 2 holds more late orders than group 1); and the probabilities are too high for the summer (the first group promises 18.6% and delivers 7.7%, the calibration problem of 'Is 70% really 70%? Calibration'). A chart stored with each run lets you see this for any old run without training it again.

### 5. Twenty runs, chosen honestly

**The sweep.** A **sweep** is a set of training runs that differ in one or two settings, run one after another to find the best. Ours: five penalties, alpha = 0, 1, 100, 1,000 and 10,000, times four sets of inputs (all three, and each one left out) = 20 runs.

**Where the choice is made.** Not on the exam. `sweep.py` first drops every order bought on or after 1 June 2018, so no run can see the exam months; each run then trains on the 57,317 orders before 1 March 2018 and is scored on the 20,550 orders of March to May 2018, the validation months of 'An honest exam: validation'. (On those months Leo's 5% is 1,028 orders, and 2,077 of the 20,550 were late: the spring was stormy.)

**Which number picks the winner, decided before the sweep.** Leo's team calls a fixed number of orders, so what matters is how many late ones are on the list. We sort by the **saving** of the list (with the prices of 'The threshold is a business decision': caught R$ 20, false alarm R$ 5, missed R$ 80), then by AUC when two runs tie. With a list of fixed length, the saving is a straight line of the late orders caught:

> saving = 80 × late − (20 × TP + 5 × FP + 80 × FN) = 65 × TP − 5 × flagged

Here TP is the late orders on the list (caught), FP = flagged − TP the on-time orders on it, FN = late − TP the late orders missed, and "flagged" the length of the list. Read it as "each late order caught is worth 65 reais, and each call costs 5". On the exam: 65 × 76 − 5 × 930 = 4,940 − 4,650 = R$ 290, the saving that `--metrics` prints. So sorting by saving is sorting by late orders caught. Deciding the rule first matters: with twenty runs, some number always looks good, and picking the rule after seeing the table is choosing the answer you like.

**What the twenty runs said** (validation months, from the server, best first; the full table is in practice step 3):

| Run | AUC | caught (of 1,028) | saving |
|---|---|---|---|
| alpha=100, without weight_kg | 0.6694 | 271 | R$ 12,475 |
| alpha=1, without weight_kg | 0.6679 | 269 | R$ 12,345 |
| alpha=1000, all three inputs | 0.6661 | 266 | R$ 12,150 |
| alpha=1, all three inputs (the model of the course) | 0.6604 | 265 | R$ 12,085 |
| alpha=1, without promised_days | 0.6317 | 244 | R$ 10,720 |
| alpha=1, without distance_km | 0.4996 | 102 | R$ 1,490 |

Three lessons:

- **Distance is the input that matters.** Without it, AUC falls to 0.4996, a coin; the list catches 102 instead of 265. The promised days help a little; the weight seems to hurt a little.
- **Small alphas change nothing.** alpha 0, 1 and 100 give the same list for all three inputs (265 caught). The reason is in how scikit-learn 1.10 writes the penalty ('Regularization: L1 and L2'): the model minimizes the average log loss plus 0.5 × alpha ÷ n × Σ w², where n is the number of training orders and Σ w² the sum of the squared weights. With n = 57,317, alpha = 100 adds 0.5 × 100 ÷ 57,317 = 0.00087 times Σ w², next to an average log loss of about 0.3: nothing. Only alpha = 10,000 (0.087 times Σ w²) moves the weights, and there the list gets worse (248).
- **The winner wins by six orders.** 271 against 265 caught, out of 1,028 calls. 'Is the difference real?' taught why such a gap may be luck.

**The exam, once.** `sweep.py --exam` takes the best validation run from the server, rebuilds its `Settings` from its params (`settings_from_params()`: the record is enough to repeat the run), trains it on all orders before June, scores it on the exam, and does the same for the model of the course. Both runs are recorded; the winner carries a tag `chosen_from` with the id of the validation run it came from, so the chain from choice to exam stays visible.

```text
                               run    AUC caught saving R$    ECE period
     exam: the model of the course 0.7343     76       290 0.0535   exam
exam: alpha=100, without weight_kg 0.7285     68      -230 0.0527   exam
```

**The spring winner loses in the summer**: 68 late orders on the list instead of 76, and the list costs R$ 230 more than calling nobody. A six-order gap in a stormy spring said nothing about a calm summer (the same kind of change that made a spring threshold lose R$ 28,880 in 'The threshold is a business decision'). **So the product keeps the model of the course.** Without the record, someone would have remembered "dropping the weight was better" and shipped it. With it, the claim, the choice and the exam result sit next to each other, and anyone can check.

### 6. Compare from the server, not from memory

**`mlflow.search_runs()`** asks the server for the runs that match a filter, sorted as you ask, and returns a pandas table with one row per run and one column per param (`params.alpha`), metric (`metrics.auc`) and tag (`tags.period`). The sweep's table is one call:

```python
mlflow.search_runs(
    experiment_names=["late-delivery"],
    filter_string="tags.sweep = '2026-12-27 03:58:11' AND tags.period = 'validation'",
    order_by=["metrics.saving DESC", "metrics.auc DESC"],
)
```

**The filter language** looks like SQL's `WHERE`: `metrics.auc > 0.668`, `params.features = 'distance_km,promised_days'`, `tags.period = 'exam'`, joined with `AND`; `attributes.run_id IN ('...', '...')` finds runs by id. The documentation says metrics are "stored as numbers, so you must use numeric comparators", and that "numeric values stored as parameters are cast to string in the tracking store".

**The trap: params are text.** `params.alpha > 100` was refused: `Expected a quoted string value for parameter`. `params.alpha > '100'` was refused too: `Invalid comparator '>' not one of '{'LIKE', 'IS NULL', 'IS NOT NULL', '=', '!=', 'ILIKE'}'`. A param can only be equal, unequal, or match a pattern. So log a number you want to filter or sort by as a metric, or filter the pandas table after it comes back. `metrics.auc > 0.668` returned 3 runs, as it should.

**The UI.** Open `http://127.0.0.1:5050` in a browser. This page was written without a browser, so what follows is what the server's API returned, which is what the page shows; check it against your screen. The experiment list holds `Default` (MLflow makes it), `late-delivery` and, after practice step 5, `autolog-try`. In `late-delivery` there are 23 runs after the practice: one `train` run, the 20 runs of the sweep and the 2 exam runs, each with its name, start time and duration. You can add metric and param columns to the table, sort by them, and type the same filter language into the search box. Clicking a run shows its params, metrics and tags, and its artifacts (`chart.txt`, `report.txt`, `first_model.joblib`, with a preview of the text files). Selecting several runs and pressing *Compare* puts them side by side. The MLflow documentation lists what the UI does: lists and compares runs by experiment, searches runs by param or metric value, draws charts of metrics, and lets you download artifacts.

### 7. Autolog: recording without writing the record

MLflow can record a scikit-learn fit with no logging code at all: `mlflow.sklearn.autolog()`, called once before `fit()` (the documentation: it enables automatic logging of "sklearn metrics, params, and models"). We ran it once on the model of the course (`scripts/try_autolog.py`). It recorded:

- **29 params**: every setting of every step of the pipeline, read with `get_params()`: `model__alpha = 1.0`, `fill__strategy = median`, and 27 others, most of them defaults nobody chose (`model__tol`, `scale__copy`, `memory`).
- **7 metrics, all on the training data**: `training_accuracy_score` 0.9246, `training_precision_score` 0.8551, `training_recall_score` 0.9246, `training_f1_score` 0.8885, `training_log_loss` 0.2595, `training_roc_auc` 0.6234, `training_score` 0.9246.
- two tags with the class of the model, a file `estimator.html` (a drawing of the pipeline), and the model itself, stored by MLflow 3 as a separate "logged model" linked to the run.

What it misses, for us: the exam (it never sees it; the training AUC 0.6234 is not the exam's 0.7343), the cut date, the share of Leo's calls, the cost of the list, the calibration, the data fingerprint, whether the tree was dirty. And its precision of 0.8551 is a **weighted** average over both classes (MLflow's code: when no positive class is given, "we set `average` to `weighted`"), the trap of 'Precision and recall': on the same training orders the model called 6 orders late at the threshold 0.5, and none of them was, so the precision of the late class is 0.0. The weighted average hides it behind the 92% of on-time orders. It also slowed one fit from 0.08 s to 1.5 to 1.9 s (4 runs), mostly to save the model with a description of its environment, and printed warnings (matplotlib missing, a caution about pickle files).

Autolog is a fine start for a notebook (a page where code and results sit together) or a library with many settings you did not write. For a model whose real exam is our own `evaluate()`, explicit logging records what matters, and autolog would add 29 params of noise.

### 8. Why not a CSV file? And what it costs

**A CSV file by hand.** The sweep can also add each run as one row to a CSV file (a text table, one line per row): `--csv /tmp/runs.csv` gave 21 lines (a header and 20 runs), 37 columns, 8,505 bytes. For one person on one computer, that is half of tracking, and it costs nothing. What a tracking server adds:

| | CSV by hand | Tracking server |
|---|---|---|
| params, metrics, tags | yes, as text in cells | yes, typed: metrics are numbers |
| model file, report, chart | no: files do not fit into a cell | yes, stored with each run |
| several people | each has their own file; copies drift apart | one server, everybody's runs, one address |
| compare | open in a spreadsheet, sort by hand | `search_runs` with filters; the UI |
| lineage | whatever you remembered to write | the record of every run, the same fields every time |
| a crash halfway | a half-written line | the run is marked unfinished (status `FAILED` or `RUNNING`) |

**The cost, measured.** In the sweep, building the record (the fingerprint, the chart, the report) took a median of 0.04 s per run and sending it with the model file 0.15 s: **0.19 s of tracking per run, against 0.30 s** to train, score, save and load the model; about two thirds of a run. One `train` command took 3.28 s without tracking and 4.96 s with `--track` (medians of 5), +1.7 s, mostly the 1.3 s of importing MLflow. That sounds expensive only because our model trains in 0.08 s. For a model that trains for an hour, 0.2 s is nothing; for thousands of tiny runs, record a summary instead of every run. Each of our runs stores 3,698 bytes of files (the 2,042-byte model, an 889-byte report, a 767-byte chart).

**Other tools** that do the same job, one line each (we did not run them):

- **Weights & Biases** (`wandb`): a hosted tracking service with a Python library (`wandb.init()`, then `run.log()`); its documentation now lives on CoreWeave's site.
- **Neptune**: a hosted tracker that agreed in December 2025 to be acquired by OpenAI and announced the end of its hosted service for 5 March 2026; a reminder that a hosted tool can disappear with your records.
- **Aim**: an open-source tracker (Apache 2.0 license) with a UI to compare runs and an API to query them.
- **DVC experiments**: DVC (Data Version Control) keeps experiments as git references (`.git/refs/exps`), saved locally in your repository, with no server needed.

The choice is less about the tool than about the habit: every run recorded, the same fields, one place everybody can open.

### Key terms

| Term | Meaning |
|---|---|
| **Experiment tracking** | Writing down every training run automatically, in one place: settings, scores, code and data versions, files |
| **Run** | One execution of the training code, with everything recorded about it |
| **Experiment (MLflow)** | A named group of runs that answer one question, such as `late-delivery` |
| **Parameter of a run (param)** | A setting a run was given, stored as text: `alpha = "1.0"` |
| **Metric** | A number a run measured, stored as a number so it can be sorted and compared: `auc = 0.734282` |
| **Tag** | A free text label of a run: `git.dirty = "true"`, `period = "exam"` |
| **Artifact** | A file stored with a run: the model file, a report, a chart |
| **MLflow** | An open-source tool for experiment tracking: a client library and a tracking server |
| **Tracking server** | The program that stores everybody's runs (a database for the records, a folder for the files) and serves them through an API and a web UI |
| **Backend store** | The database where a tracking server keeps params, metrics and tags (ours: SQLite) |
| **Artifact store** | The place where a tracking server keeps the files of runs (ours: a folder, `data/mlflow/artifacts`) |
| **Lineage** | Where a result came from: which settings, which code, which data |
| **Data fingerprint** | A short code computed from every value a run used; the same data always gives the same code |
| **Dirty tree** | A git working copy with changes that are not committed: the commit alone does not say which code ran |
| **Sweep** | A set of training runs that differ in one or two settings, run to find the best |
| **Autolog** | MLflow's switch that records every fit of a library by itself (settings, training scores, the model) |
| **search_runs** | MLflow's call that returns the runs matching a filter, sorted, as a pandas table |

### Common mistakes

- Keeping results in the terminal or in your head. After twenty runs nobody remembers; record every run.
- Recording the score without the settings, the code version and the data version. A number without lineage cannot be checked or repeated.
- Recording only the commit. A dirty tree ran code that no commit holds; record "dirty" and a hash of the code.
- Choosing the winner of a sweep on the exam, or choosing the rule after seeing the table. Choose on validation months, with the rule written down first; look at the exam once.
- Believing a small validation gap (271 against 265) without checking it. Ours turned around on the exam.
- Filtering params with `>` or `<`. Params are text; only `=`, `!=`, `LIKE`, `ILIKE` and `IS NULL` work. Log what you want to sort as a metric.
- Trusting autolog's metrics as the model's quality: they are on the training data, and its precision is weighted over both classes.
- Recording with an environment variable that stays set in your terminal: every later command records, even the ones you did not mean to.
- `--default-artifact-root` on a server several people share: the clients then write the files themselves and must see the same folder. Use `--artifacts-destination` so the server stores them.
- Building on MLflow's file store (`./mlruns`): it is in maintenance mode in MLflow 3.19 and refuses to start without `MLFLOW_ALLOW_FILE_STORE=true`.
- Tests that need a running server. Split "what to record" from "send it", and test the first with a fake.

### Read more

- MLflow documentation, [*MLflow Tracking*](https://mlflow.org/docs/latest/ml/tracking/): runs, experiments, the backend and artifact stores, the UI.
- MLflow documentation, [*Search Runs*](https://mlflow.org/docs/latest/ml/search/search-runs/): the filter language, and why params are compared as text.
- MLflow documentation, [*Automatic Logging*](https://mlflow.org/docs/latest/ml/tracking/autolog/): what autolog records for scikit-learn.
- MLflow documentation, [*Artifact Store*](https://mlflow.org/docs/latest/self-hosting/architecture/artifact-store/) and [*Migrate from file store*](https://mlflow.org/docs/latest/self-hosting/migrate-from-file-store): proxied files, and the end of `./mlruns`.
- DVC documentation, [*Experiment Management*](https://doc.dvc.org/user-guide/experiment-management), and the [*Aim* overview](https://aimstack.readthedocs.io/en/latest/overview.html): two tools that do the same job differently.

## Practice

Everything runs in the **terminal** (the text window where you type commands), in the project folder: `cd ~/orbit`. You need **two terminals**: one for the tracking server, which keeps running, and one for the commands. The commands read the shop's database (PostgreSQL, in the container `orbit-postgres`; only reads, nothing is written). No graphics card.

### 1. Start the tracking server (2 min)

In the **second terminal**, start MLflow's tracking server in its own throw-away environment (`uvx`), with its database and files in `data/mlflow/` (git-ignored):

```bash
cd ~/orbit && mkdir -p data/mlflow
MLFLOW_DISABLE_AGENT_HINT=1 uvx --from 'mlflow==3.19.0' mlflow server \
    --backend-store-uri sqlite:///data/mlflow/mlflow.db \
    --artifacts-destination data/mlflow/artifacts \
    --host 127.0.0.1 --port 5050
```

What each part does: `--backend-store-uri` is the database for params, metrics and tags (SQLite, one file); `--artifacts-destination` is the folder for the files, which the server writes itself (theory part 3); `--host 127.0.0.1` lets only programs on this computer connect; `--port 5050` is the door it listens on (5000 is taken on our server). `MLFLOW_DISABLE_AGENT_HINT=1` silences a note that MLflow prints for AI coding assistants. The first start downloads MLflow; then the server prints lines such as `Uvicorn running on http://127.0.0.1:5050` and keeps running. Leave this terminal open.

In the **first terminal**, tell the client where the server is (for this terminal only) and check that it answers:

```bash
export MLFLOW_TRACKING_URI=http://127.0.0.1:5050
curl -s $MLFLOW_TRACKING_URI/health; echo
```

(`curl` sends one web request and prints the answer; `/health` is the server's "are you alive?" address.) It should print `OK`.

### 2. Record one run (2 min)

Train the model of the course as every earlier page did, with one more option:

```bash
uv run python -m orbit.models.delivery.train --track
```

The usual report, the same numbers as 'The first model, end to end', and one more line at the end (the first time, MLflow also says `Experiment with name 'late-delivery' does not exist. Creating a new experiment.`):

```text
trained on 77,867 orders in 82 ms
exam: 18,603 orders, 672 late (3.61%)
accuracy at threshold 0.5: 17,932 of 18,603 right (96.39%); baseline 'always on time': 17,931 (96.39%)
called late: 3, of them really late: 2
riskiest 5% (930 orders): 76 of 672 late orders  (random pick of 930: about 33.6)
average probability on the exam: 8.96%
model file: models/delivery/first_model.joblib, 2,042 bytes; loaded, same answers: True
prediction time: 0.19 µs per order in a batch, 1.99 ms for one order alone (median of 100)
             distance_km  weight_kg  promised_days  late probability
to Recife       2130.403        2.5           15.0             0.320
to Campinas       83.635        2.5           15.0             0.077
recorded: http://127.0.0.1:5050/#/experiments/1/runs/9dc193ce708a4587b471c935d1fbee1f
```

The last line is the address of the run's page (your id differs). Open it in a browser: the 7 params, the 18 metrics, the tags of theory part 2 and the three files. Without `--track` the command prints exactly the lines above it, needs no server and never loads MLflow. Try what happens without a server address: `env -u MLFLOW_TRACKING_URI uv run python -m orbit.models.delivery.train --track` (`env -u` runs a command without one variable) stops before training with `MLFLOW_TRACKING_URI is not set. ...`.

### 3. Run the sweep (3 min)

Twenty recorded runs on the validation months (train before March 2018, score on March to May; the exam months are removed first), plus a CSV file by hand, for comparison:

```bash
uv run python -m orbit.models.delivery.sweep --csv /tmp/runs.csv
```

It took 15 s on our server. Each line is one run: its name, the AUC and the late orders caught on Leo's 1,028 spring calls, the saving, the time of the run and the time of its tracking. Our output, shortened:

```text
 1/20  alpha=0, all three inputs            AUC 0.6603  caught 265 of 1,028  saving R$  12,085  run 0.31 s  tracking 0.47 s
 2/20  alpha=1, all three inputs            AUC 0.6604  caught 265 of 1,028  saving R$  12,085  run 0.35 s  tracking 0.20 s
...
13/20  alpha=100, without weight_kg         AUC 0.6694  caught 271 of 1,028  saving R$  12,475  run 0.31 s  tracking 0.18 s
...
20/20  alpha=10000, without promised_days   AUC 0.6306  caught 246 of 1,028  saving R$  10,850  run 0.38 s  tracking 0.23 s
median of 20 runs: training, scoring, saving 0.30 s; tracking 0.19 s (record 0.04 s + sending 0.15 s), 65% of a run

the last sweep, from mlflow.search_runs, best first:
                               run    AUC caught saving R$    ECE     period
      alpha=100, without weight_kg 0.6694    271    12,475 0.0372 validation
        alpha=1, without weight_kg 0.6679    269    12,345 0.0365 validation
        alpha=0, without weight_kg 0.6678    269    12,345 0.0365 validation
     alpha=1000, without weight_kg 0.6788    268    12,280 0.0417 validation
      alpha=1000, all three inputs 0.6661    266    12,150 0.0402 validation
       alpha=100, all three inputs 0.6614    265    12,085 0.0363 validation
         alpha=1, all three inputs 0.6604    265    12,085 0.0352 validation
         alpha=0, all three inputs 0.6603    265    12,085 0.0352 validation
    alpha=10000, without weight_kg 0.6805    257    11,565 0.0509 validation
     alpha=10000, all three inputs 0.6609    248    10,980 0.0489 validation
 alpha=1000, without promised_days 0.6314    246    10,850 0.0417 validation
alpha=10000, without promised_days 0.6306    246    10,850 0.0443 validation
  alpha=100, without promised_days 0.6316    245    10,785 0.0409 validation
    alpha=0, without promised_days 0.6317    244    10,720 0.0409 validation
    alpha=1, without promised_days 0.6317    244    10,720 0.0409 validation
  alpha=10000, without distance_km 0.4983    105     1,685 0.0352 validation
      alpha=0, without distance_km 0.4996    102     1,490 0.0351 validation
      alpha=1, without distance_km 0.4996    102     1,490 0.0351 validation
    alpha=100, without distance_km 0.4996    102     1,490 0.0349 validation
   alpha=1000, without distance_km 0.4992    102     1,490 0.0354 validation
```

The table at the bottom was not printed from the runs in memory: the command asked the server for it with `mlflow.search_runs`. (The first run's tracking is the slowest in every sweep we ran, 0.28 to 0.47 s, probably because the client sets a few things up once and later runs reuse them.) Look at the CSV file too: `head -c 600 /tmp/runs.csv` shows the header and the first row, the same params, metrics and tags as text. Note the param `model_file`: in the sweep it names a temporary file that was deleted after the server got its copy; the copy among the artifacts is the one that counts.

### 4. Compare from the server, then the exam once (2 min)

The table again, from the server alone (no training):

```bash
uv run python -m orbit.models.delivery.sweep --compare
```

Your own question, in the filter language (theory part 6): the five runs without the weight, by AUC. `python -c "..."` runs the Python code in quotes:

```bash
uv run python -c "
import mlflow
runs = mlflow.search_runs(
    experiment_names=['late-delivery'],
    filter_string=\"tags.period = 'validation' AND params.features = 'distance_km,promised_days'\",
    order_by=['metrics.auc DESC'],
)
print(runs[['params.alpha', 'metrics.auc', 'metrics.caught_in_top']].to_string(index=False))
"
```

```text
params.alpha  metrics.auc  metrics.caught_in_top
     10000.0     0.680496                  257.0
      1000.0     0.678766                  268.0
       100.0     0.669441                  271.0
         1.0     0.667855                  269.0
         0.0     0.667840                  269.0
```

(MLflow may print a note `mlflow.agent.hint: ...` addressed to AI coding assistants before the table; it is not for you, and `MLFLOW_DISABLE_AGENT_HINT=1` silences it.) Now change the filter to `params.alpha > 100` and see it refused: params are text. Then take the winner to the exam, once:

```bash
uv run python -m orbit.models.delivery.sweep --exam
```

```text
                               run    AUC caught saving R$    ECE period
     exam: the model of the course 0.7343     76       290 0.0535   exam
exam: alpha=100, without weight_kg 0.7285     68      -230 0.0527   exam
```

The spring winner catches 8 fewer late orders in the summer (theory part 5). The product keeps the model of the course, and the record shows why.

### 5. Look at the UI, try autolog, stop the server (1 min)

Open `http://127.0.0.1:5050` in a browser, click `late-delivery`, add the columns `auc` and `caught_in_top`, select the two exam runs and press *Compare*. Then, if you have a minute, see what autolog records (theory part 7):

```bash
uv run python scripts/try_autolog.py
```

```text
fit with autolog: 1.46 s
29 params, for example {'model__alpha': '1.0', 'fill__strategy': 'median'}
{'training_accuracy_score': 0.9246, 'training_f1_score': 0.8885, 'training_log_loss': 0.2595, 'training_precision_score': 0.8551, 'training_recall_score': 0.9246, 'training_roc_auc': 0.6234, 'training_score': 0.9246}
```

Run the tests of this page (they need no server: a fake stands in for MLflow):

```bash
uv run pytest -q tests/test_delivery_tracking.py
```

We got `23 passed`. Finally stop the server: press **Ctrl+C** in the second terminal. The records stay in `data/mlflow/` and come back the next time you start the server with the same command; the next page, 'Which model is the real one? A registry', uses them. To throw everything away instead: `rm -rf data/mlflow`.

### What you built

- [`src/orbit/models/delivery/tracking.py`](../../src/orbit/models/delivery/tracking.py): the record of a run (`run_record()` → `RunRecord`: 7 params, 18 metrics, tags for the code, the data and the period, a report and a text chart), `log_record()` to send it with the model file, `git_state()`, `data_fingerprint()`, `settings_from_params()` (from a record back to the `Settings` that made it), and `append_csv()` for the comparison by hand.
- [`src/orbit/models/delivery/sweep.py`](../../src/orbit/models/delivery/sweep.py): twenty recorded runs on the validation months, the comparison from `mlflow.search_runs`, and the exam once for the winner, linked by the tag `chosen_from`.
- `--track` for `python -m orbit.models.delivery.train`: off by default, so every earlier command prints what it printed.
- [`scripts/try_autolog.py`](../../scripts/try_autolog.py) and 23 tests in [`tests/test_delivery_tracking.py`](../../tests/test_delivery_tracking.py), none of which needs a server.
- An answer for Leo: twenty runs on record; the best spring setting (alpha 100, without the weight) caught 271 against 265 on the spring calls, then 68 against 76 on the summer exam; the model of the course stays, and anyone can open the proof.

## Quiz after

These questions are about what you built and saw. Write your answer on the **Your answer** line under each question. Answer all 10 first, and only then check them in [Answers: quiz after](#answers-quiz-after) at the end of this page.

A few words used below: **MLflow** is the tracking tool (a client library and a tracking server); a **run** is one recorded training; **params** are its settings (text), **metrics** its measured numbers, **tags** free labels, **artifacts** its files; the **sweep** is the twenty runs of this page.

**1.** Which line puts the four kinds of record of a run in the right places?

- A. params: the AUC; metrics: the cut date; tags: the model file; artifacts: the git commit
- B. params: `alpha = "1.0"` and the cut date (chosen before the run, stored as text); metrics: `auc = 0.734282` and `caught_in_top = 76` (measured, stored as numbers); tags: the commit, dirty or not, the data fingerprint; artifacts: the model file, the report, the chart
- C. All four are the same thing under different names
- D. params and metrics are files; tags and artifacts are numbers

**Your answer:**

**2.** Why is tracking a switch (`--track`) and not always on in `python -m orbit.models.delivery.train`?

- A. MLflow cannot record a run started with `python -m`
- B. Without the switch the command prints exactly what the earlier pages show, needs no server and never loads MLflow (1.3 s); a variable left set in a terminal would record runs nobody meant to record; with the switch, the server is checked before training
- C. Tracking makes the model's numbers worse
- D. Recording is allowed only for the sweep

**Your answer:**

**3.** On which data did the sweep choose its winner, and why?

- A. On the exam, because it is the newest data
- B. On the training orders, because they are the most numerous
- C. On the validation months (trained before March 2018, scored on March to May), with the exam months removed before anything else, so that the exam stays unseen until the choice is made
- D. On a random fifth of all orders

**Your answer:**

**4.** The validation winner (alpha 100, without the weight) went to the exam once. What happened, and what was decided?

- A. It won on the exam too, so it replaced the model of the course
- B. It could not be scored on the exam
- C. It caught 68 late orders on Leo's list against the model of the course's 76, and saved −R$ 230 against +R$ 290; a six-order gap in a stormy spring said nothing about the calm summer, so the product keeps the model of the course, and the record shows why
- D. Both caught exactly the same orders

**Your answer:**

**5.** `mlflow.search_runs(filter_string="params.alpha > 100")` was refused. Why, and what works instead?

- A. Params are stored as text, and a filter on a param can only use `=`, `!=`, `LIKE`, `ILIKE` or `IS NULL`; log what you want to sort by as a metric (`metrics.auc > 0.668` worked), or filter the returned table in pandas
- B. The server was not running
- C. `alpha` is a reserved word in MLflow
- D. Filters need lower case

**Your answer:**

**6.** The record has the git commit, `git.dirty` and a fingerprint of the code under `src/orbit/`. Why all three?

- A. MLflow requires exactly three code tags
- B. The commit is enough; the other two are for decoration
- C. The fingerprint replaces the commit
- D. When `src/` had changes that were not committed, the commit alone does not say which code ran; "dirty" says so, and the fingerprint tells two dirty runs apart (the same idea as the scorecard of 'The eval harness and the gate')

**Your answer:**

**7.** When does the data fingerprint (`b5abbaa623c2543c` in one run of the model of the course) change?

- A. When any value the run used changes (one weight, one label), when the rows come in another order, or when the run uses another set of inputs; the same data always gives the same code
- B. Every day, because it includes the date
- C. Only when orders are added
- D. Never: it is fixed for the shop

**Your answer:**

**8.** What did tracking cost per run in the sweep, and is that a reason not to track?

- A. 0.19 s per run (0.04 s to build the record, 0.15 s to send it with the model file) against 0.30 s to train, score and save: large only because this model trains in 0.08 s; for a model that trains for an hour it is nothing
- B. Nothing measurable
- C. More than a minute per run
- D. It doubled the AUC

**Your answer:**

**9.** The sweep also wrote a CSV file by hand (21 lines, 37 columns). What does the tracking server add?

- A. Nothing: the CSV holds the same
- B. A faster model
- C. Only a nicer font
- D. The files of each run (model, report, chart), one place that several people share instead of a copy each, comparison with `search_runs` and the UI, and the same fields on every run

**Your answer:**

**10.** Why does the project run the MLflow server with `uvx --from 'mlflow==3.19.0' ...` and `--artifacts-destination`?

- A. uvx makes MLflow faster
- B. The full MLflow is installed in the project, and uvx only starts it
- C. Every MLflow 3.x needs a pyarrow older than our 27, so only the light client mlflow-skinny (which cannot open a SQLite store) is in the project, and the full server runs in uv's throw-away environment; `--artifacts-destination` makes the server store the files that clients upload, which a shared server needs
- D. `--artifacts-destination` turns on the file store `./mlruns`

**Your answer:**

## Interview questions

Answer each one out loud, as in an interview, then compare with the model answers in [Answers: interview questions](#answers-interview-questions). **Experiment tracking** means recording every training run (settings, scores, code and data versions, files) in one place; **MLflow** is an open-source tool for it.

### Tracking experiments

**1. How do you keep track of your experiments?**
Hint: every run recorded automatically; the four kinds of record; code and data versions; a shared server; compare with a query, not from memory; an example.

**2. What must a training run record so that its number can be trusted in six months?**
Hint: settings, scores, code (commit, dirty, hash), data (fingerprint), environment, files; what a record cannot do on its own.

**3. You tried twenty settings. How do you pick the winner honestly?**
Hint: validation period, exam once, the rule decided first, small gaps, what our exam showed.

**4. MLflow autolog or explicit logging?**
Hint: what autolog records for scikit-learn, on which data; the weighted precision; when each fits.

**5. Why use a tracking server instead of a spreadsheet or a CSV file, and what does it cost?**
Hint: files, sharing, querying, same fields; measured overhead; when to record less.

**6. MLflow, Weights & Biases, DVC: how do you choose?**
Hint: hosted or self-run, open source or not, git-based or server-based; what happens to your records if the vendor goes away.

### From the question banks

| Bank | Question | Where the answer is |
|---|---|---|
| ML 425 | How do you track your experiments, and what do you record? | Theory parts 1 to 8 (the record: part 2; the server: part 3; the sweep and the exam: part 5; comparing: part 6; tools: part 8); interview questions 1, 2 and 6 |

## Finish

1. Add a row for this iteration to the [progress table](../README.md#progress), with your two quiz scores and the date, for example:

```
| 118 | [Track every experiment](phase-11-ship-the-first-model/118-track-every-experiment.md) | Build | 7/10 | 9/10 | 2027-05-05 |
```

2. Add what you measured to the [scoreboard](../../docs/scoreboard.md), with your own numbers from steps 2 to 4 of the practice (put the next free number in the first column):

```
| N | 118 · Track every experiment | Every training run of the late-delivery model recorded in MLflow 3.19 (7 params, 18 metrics, code and data tags, model + report + chart); a sweep of 20 runs (alpha 0–10,000 × 4 input sets) chosen on March–May 2018, the winner scored once on the exam | Spring winner (alpha 100, without weight_kg): 271 of 1,028 calls late on validation, then 68 of 930 on the exam (AUC 0.7285, saving −R$ 230) | Model of the course: 265 on validation, 76 on the exam (AUC 0.7343, saving R$ 290): kept; tracking 0.19 s per run vs 0.30 s run; train 3.28 s → 4.96 s with --track | `uv run python -m orbit.models.delivery.sweep` then `--exam` |
```

3. Update the counts in the README (how many iterations you have finished, how ready you are for each interview, how far the next milestone is):

```bash
uv run python scripts/build_roadmap.py
```

4. Save a snapshot of your work in git (the project's history) and upload it:

```bash
git status
git add -A
git commit -m "Iteration 118: track every experiment"
git push
```

## Answers

Open each part only after you have answered its questions.

### Answers: quiz before

**1. C.** Taught in 'Python that other people can read', theory part 4: "No seed, on purpose. Nothing in this model is random: the split is by date, and the solver of scikit-learn's logistic regression gives the same answer on every run. A setting that changes nothing would mislead a reader into thinking it matters." On this page the same fact means a run's params are enough to repeat it: `settings_from_params()` rebuilt the winner of the sweep for the exam.
*Why not the others:* A: `pyproject.toml` lists the project's libraries, not training settings. B: `LogisticRegression` accepts `random_state`; it only changes nothing for this solver. D: the cut date is a date, not a seed.

**2. C.** Taught in 'Python that other people can read', theory part 5: "The next pages of this phase will want the same numbers to record a training run and to answer a request, and they will read fields, not parse printed text." This page is the first of them: `run_record()` turns every field of the `Evaluation` into a metric with one loop.
*Why not the others:* A: speed was not the reason. B: a dataclass prints fine. D: the numbers are not secret; the report prints them.

**3. B.** Taught in 'The eval harness and the gate', theory part 2: "Dirty means the code that ran had changes that were not committed yet, so the commit alone does not say which code ran. That is why the harness also hashes every `.py` file under `src/orbit/`." This page reuses its `tree_hash()` for the tag `git.src_fingerprint`.
*Why not the others:* A: the point is uncommitted changes, not deleted commits. C: a hash costs time, it does not save it. D: a commit holds the whole project.

**4. A.** Taught in 'Idempotency: safe to run twice', theory part 7: "'It should be idempotent' is a claim; a checksum is a proof." After 1 run and after 11 runs: the same checksums and the same fingerprint. This page uses the same idea for the data of a run: `data_fingerprint()`.
*Why not the others:* B: reading is a review, not a proof. C: the log got 11 lines, as it should, because a log is added to on purpose; that says nothing about the lake. D: a run that ends well once says nothing about the second run.

**5. D.** Taught in 'An honest exam: validation', theory: the holdout method; "Each choice made on the exam turns it a little into training data." The sweep of this page chooses on the same March to May months and looks at the exam once.
*Why not the others:* A: 18,603 orders give a precise score. B: the exam has 672 late orders. C: choosing on the exam even once spends it: no unseen data is left to check the choice.

**6. B.** Taught in 'The threshold is a business decision': "watch a threshold chosen in a stormy spring lose R$ 28,880 in a calm summer": 10.11% of the spring orders were late against 3.61% in the summer, and the probabilities were too high for the exam. The winner of this page's sweep lost in the summer for the same kind of reason.
*Why not the others:* A: the sweep was exact; the line was right for the spring. C: the exam had fewer orders (18,603 against 20,550), and that is not why it lost. D: the prices stayed R$ 20, 5 and 80.

**7. B.** Taught in 'Regularization: L1 and L2', theory: "A λ copied from one class into another without this table means something else." scikit-learn 1.10's `LogisticRegression` adds 0.5 × alpha ÷ n × Σ w², which is why alpha 0, 1 and 100 gave the same list in this page's sweep.
*Why not the others:* A: alpha is whatever you set; 7745.3 in the example. C: ridge and lasso are different penalties with different lines. D: the n in the formula is the number of rows.

**8. A.** Taught in 'Is the difference real?', theory part 5: "Only the **flipped** cases carry information." The gap of this page's sweep, 271 against 265 late orders caught, is the kind of small difference that page warns about; the exam turned it around.
*Why not the others:* B: comparing two totals ignores which cases moved, and is much less sharp. C: cases both fail are the same for both. D: a paired comparison uses the same cases for both versions; that is what "paired" means.

**9. D.** Taught in 'Test the pipeline': "Tiny made-up inputs, in a temporary folder. No real data, no network, no database in the unit tests ... Use fakes for the outside world (an API, a model)." The tests of this page use a `FakeTracker` in place of the MLflow server.
*Why not the others:* A: tests that need a server are slow, fail when it is down, and can change shared records. B: the code around the server is ordinary code and can be tested with a fake. C: tests are useful when they run on every change.

**10. D.** Taught in 'Run it every night: cron', theory: cron gives a job neither "your PATH, your shell's settings, your `.env`, your folder"; "under cron the PATH is short, `.bashrc` and your `export`s are missing". This page's `export MLFLOW_TRACKING_URI=...` holds for one terminal only: a scheduled training job must set it itself.
*Why not the others:* A: cron does not delete anything; it never had your variables. B: `export` sets text of any kind. C: cron starts jobs at the minute you wrote.

### Answers: quiz after

**1. B.** Theory part 1: a param goes in before the run (chosen) and is stored as text; a metric comes out (measured) and is stored as a number; a tag is a free label; an artifact is a file. Our run: 7 params, 18 metrics, 11 tags of ours, 3 files.
*Why not the others:* A: every pair is swapped. C: the four are stored and searched differently (part 6: params only with `=` and `LIKE`). D: files are artifacts, and params are text.

**2. B.** Theory part 4, "Why `--track` is a switch": the earlier pages' output stays the same, there is no server or MLflow import without it, a forgotten variable would record by accident, and `--track` checks the server before training.
*Why not the others:* A: `--track` records a run started with `python -m`. C: recording reads the numbers; it cannot change them. D: `train --track` records one run.

**3. C.** Theory part 5: `sweep.py` "first drops every order bought on or after 1 June 2018"; each run trains on the 57,317 orders before 1 March 2018 and is scored on the 20,550 of March to May.
*Why not the others:* A: choosing on the exam spends it ('An honest exam: validation'). B: a score on the training orders flatters the model. D: a random split mixes the months, the trap of 'An honest exam: validation'.

**4. C.** Theory part 5 and practice step 4: on the exam 68 against 76 late orders on the list, saving −R$ 230 against +R$ 290 (65 × 68 − 5 × 930 = −230). The product keeps the model of the course.
*Why not the others:* A: it lost. B: `--exam` scored and recorded it. D: 68 and 76 are different.

**5. A.** Theory part 6: both `params.alpha > 100` and `params.alpha > '100'` were refused; `Invalid comparator '>' not one of '{'LIKE', 'IS NULL', 'IS NOT NULL', '=', '!=', 'ILIKE'}'`. `metrics.auc > 0.668` returned 3 runs.
*Why not the others:* B: the other filters worked at the same moment. C: `alpha` is an ordinary param name. D: case was not the problem.

**6. D.** Theory part 2, point 3: "whether `src/` had changes that were not committed (dirty: then the commit alone does not say which code ran) ... and a hash of every `.py` file under `src/orbit/`". Our runs were dirty (12 changed files): the page was written before its code was committed.
*Why not the others:* A: MLflow requires no code tags; it adds its own commit tag without "dirty". B: a dirty run with only the commit is a record of code that no commit holds. C: a hash cannot be checked out; the commit plus "clean" can.

**7. A.** Theory part 2, "The data fingerprint": "Change one weight in the database, and the code is completely different; reorder the rows, or use another set of inputs, and it changes too." The tests check each case.
*Why not the others:* B: no date of the run goes into it. C: any change of a used value changes it, not only new rows. D: it changes whenever the data do.

**8. A.** Theory part 8, "The cost, measured": 0.19 s of tracking per run against 0.30 s; one `train` command 3.28 s → 4.96 s, mostly the 1.3 s import of MLflow. Expensive only next to a model that trains in 0.08 s.
*Why not the others:* B: it was measured: about two thirds of a run. C: 0.19 s, not minutes. D: recording cannot change the AUC.

**9. D.** Theory part 8, the table: files do not fit into a cell, each person's CSV drifts apart, and the server answers `search_runs` and shows the UI.
*Why not the others:* A: the CSV lacks the files and the sharing. B: tracking does not change the model. C: the difference is in what is kept and who can reach it.

**10. C.** Theory part 3: "Every MLflow 3.x release requires pyarrow older than version 27, and our project needs pyarrow 27"; mlflow-skinny "cannot open a SQLite store itself"; `--artifacts-destination` makes the server proxy the files, which a server several people share needs.
*Why not the others:* A: uvx gives MLflow its own environment, not speed. B: the full MLflow cannot be installed in the project. D: the file store is the old `./mlruns` way, in maintenance mode; we use SQLite.

### Answers: interview questions

#### 1. How do you keep track of your experiments?

- **Every run is recorded automatically**, by the training code, not by hand: a tracking server (MLflow in our case) with one experiment per question.
- **Four kinds of record:** params (every setting, from one settings object, so nothing is forgotten), metrics (every evaluation number, typed, sortable), tags (the git commit, whether the tree was dirty, a hash of the code, a fingerprint of the data, the period it was scored on, library versions), artifacts (the model file, a report, a chart).
- **Compare with a query, not from memory:** `mlflow.search_runs` with a filter and a sort order, or the UI. Our late-delivery model: twenty runs of a sweep, the table came from the server; the winner on the spring months (271 against 265 of 1,028 calls) lost on the exam (68 against 76), and the record made the decision to keep the old model visible to everyone.
- **One shared server** with the files stored by the server, so the whole team sees the same history.
- **Tests without a server:** build the record in a pure function, test it with a fake.

#### 2. What must a training run record so that its number can be trusted in six months?

- **Settings:** every one, including the defaults hidden in libraries (we name alpha 1.0 and threshold 0.5 explicitly).
- **Scores:** the real evaluation, on named data (which period, how many rows), not only a training score.
- **Code:** the commit, whether it was dirty, and a hash of the source; library versions (our runs: scikit-learn 1.10.0).
- **Data:** a fingerprint of the exact rows and columns used, and the row counts and dates.
- **Files:** the model itself, and a report a human can read.
- **Limits:** a fingerprint proves the data are the same, but cannot bring them back. To rebuild a model months later you also need a stored version of the data and the environment, and the random seed if there is randomness: that is a model registry's job, with lineage from model version to run.

#### 3. You tried twenty settings. How do you pick the winner honestly?

1. **Write the rule first**: which number decides (ours: the saving of Leo's list, which is 65 × caught − 5 × calls, so the late orders caught), and what breaks ties (AUC).
2. **Choose on a validation period**, never on the exam: ours trained before March 2018 and scored on March to May, with the exam months removed in the first line of the code.
3. **Distrust small gaps**: 271 against 265 is six orders; check with a paired comparison or several periods.
4. **Look at the exam once**, for the winner and for the current model, and record both, linked to the validation run (our tag `chosen_from`).
5. **Accept the answer**: our winner lost on the exam (68 against 76), so we kept the current model. The record keeps the evidence for the next person who has the same idea.

#### 4. MLflow autolog or explicit logging?

- **Autolog** (`mlflow.sklearn.autolog()`, called before `fit()`) records every setting of every step (29 params for our pipeline, most of them defaults), scores on the **training** data (our training AUC 0.6234 against the exam's 0.7343), and the model. Its precision and recall are **weighted** over both classes by default, which hides a rare class: 0.8551 for us, while the precision of the late class at 0.5 was 0.0. It slowed one fit from 0.08 s to about 1.5 s, mostly to save the model.
- **Explicit logging** records what the team decided matters: the real exam, business metrics, the data fingerprint, the dirty flag.
- **When each fits:** autolog for exploring in a notebook or with a library whose settings you did not write; explicit logging for a product model with its own evaluation. They can be combined (autolog for params, explicit metrics on top), at the price of noise.

#### 5. Why use a tracking server instead of a spreadsheet or a CSV file, and what does it cost?

- **A CSV** keeps params and metrics as text, one row per run; it cannot keep the model file or a chart, each person has a copy, and the fields drift.
- **A server** keeps the files with each run, one history for the whole team, typed metrics that can be filtered and sorted (`search_runs`), a UI, and run status (a crashed run is marked, not half-written).
- **Cost, measured on our model:** 0.19 s per run (0.04 s to build the record, 0.15 s to send it), against 0.30 s of training and scoring; +1.7 s per command, mostly importing MLflow; 3.7 KB of files per run. For real models that train for minutes or hours it is negligible; for thousands of tiny runs (a large hyperparameter search), record the summary and the best runs, or one parent run with children.
- **Running a server** is a cost too: a database, backups, access control. A team either runs one or pays for a hosted one.

#### 6. MLflow, Weights & Biases, DVC: how do you choose?

- **MLflow:** open source, you run the server yourself (or use a managed one); tracking plus a model registry. Ours: a SQLite database and a folder, started with one command.
- **Weights & Biases:** a hosted service with a Python library (`wandb.init()`, `run.log()`), popular for deep learning with live charts; your records live on their side.
- **DVC experiments:** experiments as git references in your repository, no server; good when data and pipelines are already versioned with DVC.
- **Aim:** open source (Apache 2.0) with a UI and a query API.
- **Questions to ask:** where do the records live, and what happens if the vendor goes away (Neptune announced the end of its hosted service for 5 March 2026, after agreeing to be acquired by OpenAI); does the team need a registry and access control; what does it cost; does it fit the tools you already use. The habit matters more than the tool: every run, the same fields, one place.

<!-- nav:start -->
**Previous:** [117 · Tests for machine learning code](117-tests-for-machine-learning-code.md) · **Next:** [119 · Which model is the real one? A registry](119-which-model-is-the-real-one-a-registry.md) · [Phase 11: Ship the first model](README.md) · [Roadmap](../../ROADMAP.md)

**Next milestone:** *Orbit has a console, with three tabs to click.* (The Orbit console, in 3 iterations)
<!-- nav:end -->
