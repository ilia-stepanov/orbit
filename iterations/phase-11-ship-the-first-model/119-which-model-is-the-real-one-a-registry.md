# 119 · Which model is the real one? A registry

`Platform` · `Build` · [Phase 11: Ship the first model](README.md) · 30 minutes

**Goal:** stop calling "the model" whatever file `models/delivery/first_model.joblib` holds today. Give every trained late-delivery model a numbered version in MLflow's model registry, mark the version in use with a label (`@champion`), and store with each version everything needed to build it again: the settings, the code version, an exact copy of the data, the library versions, and the honest note that no random seed is needed. Then prove it: build "last week's model" again from its record alone and compare it with the registered one, weight by weight and prediction by prediction.

**You will learn:** what a model registry is (registered model, version, alias, tag) and how the older idea of stages (Staging, Production) maps onto aliases; the five ingredients of a model (code, data, settings, libraries, randomness) and how each one is recorded; why the shop's database is not a data version (three trainings with nothing changed gave three different model files, and we found out why); how to snapshot data with a SHA-256 and how real teams version data (DVC, lakeFS, table time travel); what "identical to the last bit" means and how to check it; how to trace a prediction back to the version, run, code and data that made it; how a service gets the model in use, and what it does when the registry is down.

**Words you need first:**

- **Terminal, uv:** the terminal is the text window where you type commands; **uv** is the tool that installs Python and the libraries the project needs, and `uv run ...` runs a command with them ('Setup and first LLM call'). All commands on this page run in the project folder, `~/orbit`.
- **The late-delivery model, the exam, Leo's list:** a scikit-learn **pipeline** (fill the missing values with the training medians, put the three inputs on one scale, a logistic regression) trained on the 77,867 orders bought before 1 June 2018 and scored on the **exam**, the 18,603 orders of June to August 2018, 672 of them late ('The first model, end to end'). **Leo's list** is the riskiest 5% of the exam orders, 930 orders, that Leo's team calls; the model catches 76 late orders on it ('The threshold is a business decision').
- **MLflow, run, param, metric, tag, artifact:** MLflow is an open-source tool whose **tracking server** stores every training **run**: its **params** (settings, as text), **metrics** (measured numbers), **tags** (free labels) and **artifacts** (files). Our project has the light client `mlflow-skinny`; the server runs through `uvx` ('Track every experiment').
- **Settings:** every choice of a training run of the model (inputs, cut date, alpha, threshold, share of calls, calibration bins, model file) in one frozen dataclass ('Python that other people can read').
- **Hash, SHA-256, commit, dirty:** a **hash** turns any data into a short code, the same for the same data; **SHA-256** is a well-known recipe that gives 64 hexadecimal characters (digits 0 to 9 and letters a to f). A **commit** is one saved snapshot of the project in git; **dirty** means the code that ran had changes that were not committed ('The eval harness and the gate').
- **Parquet:** a file format that stores a table column by column, with the types of the columns ('File formats', 'Inside a Parquet file').

> **From Ada, security and privacy:** A customer wrote to us: our support team phoned her three times last week about a "late" parcel that arrived on time, and she asked why her order was picked. I tried to find out and could not even say which model made last week's list: the model file has been overwritten since, and nobody could tell me whether the data were still the same. When someone asks about a prediction, I need to point at the exact model that made it, and be able to build that model again, exactly.

## How to use this page

Everything for this iteration is on this one page. Work from top to bottom, and do not look at the answers before you have answered.

| Step | What you do | Time |
|---|---|---|
| [Quiz before](#quiz-before) | Answer 10 questions about earlier iterations, then check them | 5 min |
| [Theory](#theory) | Read what a registry holds, what it takes to build a model again, and what the proof showed | 5 min |
| [Practice](#practice) | Register two versions, use the champion with and without the server, rebuild last week's model | 10 min |
| [Quiz after](#quiz-after) | Answer 10 questions about what you did, then check them | 5 min |
| [Interview questions](#interview-questions) | Answer two out loud, then compare with the model answers | 5 min |
| [Finish](#finish) | Write down your scores and what you measured, and save your work | 2 min |
| [Answers](#answers) | All the answers, at the end of the page | |

## Quiz before

All 10 questions come back to what earlier iterations taught. Three come from 'Track every experiment', whose records this page turns into versions; one each from 'Python that other people can read' and 'Tests for machine learning code'; two from 'Randomness you can repeat', which already said that a seed belongs next to the code and data versions; one each from 'Idempotency: safe to run twice' and 'Inside a Parquet file', whose tricks the snapshot uses; and one from further back, 'The eval harness and the gate'. Each one is marked *review* with the iteration it comes from. Write your answer on the **Your answer** line under each question, or run `uv run python scripts/quiz.py 119` to answer by clicking. Answer all 10 first, and only then check them in [Answers: quiz before](#answers-quiz-before) at the end of this page.

A few words used below: a **run** is one recorded training; a **fingerprint** (or hash) is a short code computed from data, the same for the same data; a **seed** is the starting number of a random number generator.

**1.** *(review: 'Track every experiment')* The record of each run stores a **data fingerprint**, a 16-character code computed from every value the run used. A month later someone asks for the exact rows the run trained on. What can the fingerprint do?

- A. Tell whether some rows are the same as the run's rows, but not give them back: it is a code, not a copy
- B. Be decoded back into the 96,470 orders
- C. Point to the copy of the rows that MLflow keeps next to every fingerprint
- D. Nothing at all: fingerprints only describe code

**Your answer:**

**2.** *(review: 'Track every experiment')* An MLflow tracking server keeps two kinds of things in two places. Which?

- A. The code in one place and the tests in another
- B. Everything in one folder, `./mlruns`
- C. Params, metrics and tags in the **backend store** (a database; ours is SQLite), and the files of runs (model, report, chart) in the **artifact store** (a folder)
- D. Metrics in git and params in a CSV file

**Your answer:**

**3.** *(review: 'Track every experiment')* `sweep.py --exam` trained the spring winner of the sweep again, on all orders before June, without anyone typing its settings. How?

- A. It loaded the model file of the validation run and kept it as it was
- B. It asked the person at the terminal for the settings
- C. It used the default settings
- D. `settings_from_params()` rebuilt the `Settings` from the run's params (all stored as text), so the record alone was enough to repeat the run

**Your answer:**

**4.** *(review: 'Python that other people can read')* `Settings` is a frozen dataclass (an object that refuses changes after it is made). What does `dataclasses.replace(settings, alpha=10.0)` do?

- A. Changes `settings.alpha` to 10.0 in place
- B. Raises `FrozenInstanceError`
- C. Returns a new `Settings` with alpha 10.0 and every other field copied; the original is unchanged
- D. Returns a dict with one key

**Your answer:**

**5.** *(review: 'Tests for machine learning code')* The test "a model trained on shuffled labels scores 0.5 ± 0.05" uses a fixed seed **and** a band of ± 0.05. Why both?

- A. The band makes the test run faster
- B. The seed makes the test give the same answer on every run; the band makes it right, so that a new seed or a new NumPy version that draws other numbers would not make it fail
- C. pytest refuses a test without both
- D. The seed hides real bugs, and the band finds them

**Your answer:**

**6.** *(review: 'Randomness you can repeat')* In Python, `(0.1 + 0.2) + 0.3` gives `0.6000000000000001`, and `0.1 + (0.2 + 0.3)` gives `0.6`. What does this show?

- A. A computer stores decimals with a fixed number of digits (floating-point numbers), so every addition rounds, and the same numbers added in another order can end in another last digit
- B. Python has a bug in addition that newer versions fixed
- C. Brackets are ignored in Python arithmetic
- D. Only 4-byte numbers (float32) have this problem

**Your answer:**

**7.** *(review: 'Randomness you can repeat')* What does `random_state` do for scikit-learn's `LogisticRegression` with its default solver (`lbfgs`, the method that finds the weights)?

- A. It picks a random starting point for the weights
- B. Nothing: the documentation says `random_state` is used only by the solvers `sag`, `saga` and `liblinear`
- C. Without it, each run gives other weights
- D. `lbfgs` refuses it with an error

**Your answer:**

**8.** *(review: 'Idempotency: safe to run twice')* The lake's loads write a temporary file and then rename it onto the real name with `os.replace()`. Why must the temporary file be in the **same folder**?

- A. So that `ls` shows it to the person on call
- B. Python forbids temporary files in `/tmp`
- C. A rename is one atomic step (all or nothing) only inside one file system, because it only changes a list of names; across file systems the bytes would have to be copied, which can be seen half-done, and the same folder is surely the same file system
- D. So that two copies of the file are kept

**Your answer:**

**9.** *(review: 'Inside a Parquet file')* The footer of a Parquet file written by pyarrow (the library pandas uses for Parquet) holds two extra keys, `pandas` and `ARROW:schema`. What are they for?

- A. A password that protects the file
- B. The file's SHA-256
- C. The number of rows, and nothing else
- D. Notes that let pandas and pyarrow restore their own types exactly when they read the file back (for example a time zone)

**Your answer:**

**10.** *(review: 'The eval harness and the gate')* The scorecard of the eval harness names the language model as the server reports it (`qwen3-8b`). What weakness did that page admit?

- A. The name is too long for the scorecard
- B. It is only as honest as the server: if someone loads other weights under the same name, the scorecard cannot see it
- C. Names with digits are not allowed
- D. The server reports a random name on each start

**Your answer:**

**Done?** Check yourself in [Answers: quiz before](#answers-quiz-before), then come back and read the theory.

## Theory

What a model registry holds, what it takes to build a model again, why the shop's database is not a data version, and what the proof showed. Every new word is explained the first time it appears. The numbers come from runs on our server (Python 3.12.16, scikit-learn 1.10.0, NumPy 2.5.5, SciPy 1.18.1, pandas 3.1.2, pyarrow 27.0.0, the client mlflow-skinny 3.19.0, the server MLflow 3.19.0, PostgreSQL 19) on 27 December 2026; each command is in the practice.

### 1. Which model made last week's list?

Until now, "the late-delivery model" was the file `models/delivery/first_model.joblib`. Every training run overwrites it. 'Track every experiment' recorded every run, but a record answers "what did this run do?", not "which model is in use, and can I have exactly that one back?". Ada's question needs both.

It is worse than it looks. We trained the model three times with the same command, the same code and the same database, and compared the three model files with SHA-256 (any change of a byte gives a completely different code):

```text
2ed77ad424db646e  first training
c5f9ae3bc5de042f  second training
54b1f83459fe5721  third training
```

Three trainings, three different files. Part 4 finds the cause. For now, the lesson: "train it again" does not give "the same model back", even when nobody changed anything on purpose.

A **model registry** is the cure: a catalog of trained models, like the catalog of a library. Each book (a trained model) gets a number that never changes, a card that says where it came from, and a shelf mark that says which copy is on loan right now. MLflow has a registry inside the same tracking server we started in 'Track every experiment'; MLflow's documentation calls it "a centralized model store, set of APIs and a UI" for the lifecycle of a model.

### 2. Versions, aliases, tags, and the older stages

The registry uses four words:

| Word | Meaning | Our example |
|---|---|---|
| **Registered model** | a name under which versions are kept | `late-delivery` |
| **Model version** | one trained model under that name, numbered 1, 2, 3, ...; it points at the files of the run that trained it and never changes | version 1: the model of the course; version 2: the spring winner of the sweep |
| **Alias** | a movable label that points at one version | `@champion` → version 1, `@challenger` → version 2 |
| **Tag** | a free text label on a version (or on the registered model) | `data.sha256 = 3af26604...`, `code.dirty = true` |

**Version or alias.** A version is like a printed edition of a book: edition 1 stays edition 1 forever. An alias is like the sticker "book of the month" on the shelf: it moves from one edition to another, and the shelf does not change. The address `models:/late-delivery@champion` (a **model URI**, an address that names a model) always means "the version the champion label points at now". So a service that loads `@champion` picks up a new version when someone moves the label, with no change to its code; and going back to the old version (a **rollback**) is moving the label back. MLflow's documentation: "Model version aliases provide a flexible way to create named references for particular model versions", and "more than one alias can be applied to any given model version".

**The champion and the challenger.** Our two aliases: `@champion` is the version in use, which the prediction service loads; `@challenger` is a version waiting for its chance (here the spring winner of the sweep, which lost on the exam, 68 late orders on Leo's list against 76, so it stays a challenger).

**Stages: the older way.** Before aliases, MLflow gave each version one **stage** out of four: `None`, `Staging` (being tested before use), `Production` (in use) and `Archived` (retired). Many tutorials, interviews and older teams still talk this way. The idea is the same as ours (`Production` = `@champion`, `Staging` = `@challenger`), but stages are fixed names, a version has only one, and every team had to squeeze its process into those four words. MLflow's documentation says: "As of MLflow 2.9.0, Model Stages have been deprecated and will be removed in a future major release." Our server still accepts the old call, with a warning:

```text
FutureWarning: ``mlflow.tracking.client.MlflowClient.transition_model_version_stage`` is
deprecated since 2.9.0. Model registry stages will be removed in a future major release.
```

So we use aliases for "which version is in use", and tags for statuses such as "checked by a person". The documentation's section *Migrating from Stages* also suggests one registered model per environment (for example a development and a production registry) and copying a version from one to the other when it is promoted; we have one server and one registered model, so two aliases are enough.

**MLflow keeps no history of an alias.** When `@champion` moves from version 1 to version 2, the registry only knows where it points now. Ada will ask "which model was in use last Tuesday?", so our `promote()` writes the history itself, as a tag on each version: `champion.history = 2026-12-27T04:38:38+00:00 on, 2026-12-27T04:39:56+00:00 off, 2026-12-27T04:40:01+00:00 on` (the times are in UTC, world time).

### 3. What it takes to build a model again: five ingredients

**Reproducible** means: a result can be produced again, exactly, from its record. For a model, the recipe has five ingredients:

> model = train(code, data, settings, libraries, randomness)

Read it as "the trained model is what the training code makes from the data, with these settings, computed by these library versions, with these random numbers". If all five are the same, the model is the same, to the last bit (part 6 proves it for ours). If one differs, the model may differ, and a version must store enough of each to get it back. scikit-learn's documentation (page *Model persistence*) makes the same list: to rebuild a model later, save "the training data, e.g. a reference to an immutable snapshot", "the Python source code used to generate the model", "the versions of scikit-learn and its dependencies", and a score to compare with.

What each version of our model stores (version 1, from `registry show`):

| Ingredient | Where it lives | Version 1 |
|---|---|---|
| code | version tags `code.commit`, `code.dirty`, `code.fingerprint` | commit `593a5d6`, dirty, fingerprint `b1d188bba752` |
| data | a Parquet snapshot among the run's files, and its SHA-256 as the tag `data.sha256` | `delivery-3af266041fb88f2d.parquet`, 96,470 orders |
| settings | the run's 7 params (every field of `Settings`) | alpha 1.0, the three inputs, cut 2018-06-01 |
| libraries | version tags `lib.*` and `env.uv_lock` | scikit-learn 1.10.0, NumPy 2.5.5, SciPy 1.18.1, pandas 3.1.2, pyarrow 27.0.0, joblib 1.6.0, Python 3.12.16; `uv.lock` hash `d5008680823e8d12` |
| randomness | the version tag `seed` | none needed (part 5) |

Plus the result to compare with: the run's metrics (exam AUC 0.734282, 76 late orders on Leo's list) and the tag `model.sha256`, the SHA-256 of the model file itself. One look at a version answers "what made you?". This is **lineage**: where a result came from.

### 4. The data version: the database is not one

**Why three trainings gave three files.** The distances come from the database. For each zip code area, the query of 'The first model, end to end' averages the map positions of the area's points in the table `geolocation` (about a million rows). PostgreSQL computes such an average with **parallel workers**: two helper processes each add up part of the rows, and the main process adds their partial sums. PostgreSQL's documentation: "each process participating in the parallel portion of the query performs an aggregation step, producing a partial result for each group", and then "the leader re-aggregates the results across all workers". Which rows each worker gets, and when it finishes, changes from run to run. And decimals added in another order can end in another last digit ('Randomness you can repeat': `(0.1 + 0.2) + 0.3` is `0.6000000000000001`, `0.1 + (0.2 + 0.3)` is `0.6`).

We checked it in the database itself (only reading): the averages of all zip code areas, turned into one md5 code (another hash), three times with two workers and three times with none:

```text
with 2 workers:  68da73d2...  de782d89...  65d81887...   three different results
with 0 workers:  bc85fde6...  bc85fde6...  bc85fde6...   the same three times
```

The differences are tiny: the middle distance (the median, which the fill step learns) moved by up to 0.0000000000017 km between our loads, about a nanometer, less than the width of a virus. But they are real, so the weights of the model move in their last digit, and the model file gets other bytes. It also means that the data fingerprint of 'Track every experiment' changes on every load (three loads gave `b9c13701901382e2`, `9bc66123a7e88c0f` and `96e1317102a53d48`), as that page warned. Nobody changed the data; the reading is not exact.

Two lessons. First, a database is a place, not a version: it can be corrected, reloaded, or (as here) read slightly differently, and "the orders table" is not an answer to "which data?". Second, the order of a sum is part of the data's meaning for a computer. (Two cures for the query exist: average exact decimals, `avg(geolocation_lat::numeric)`, whose addition does not round, or switch the workers off for it. We did not change the shared query on this page: the snapshot below makes every version exact whatever the database does.)

**The snapshot.** So each version stores its data: `register()` writes the exact rows the run used (order id, purchase time, label, the inputs; 96,470 rows) to a **snapshot**, a Parquet file that is never changed afterwards:

- its name is its own SHA-256: `data/snapshots/delivery/delivery-3af266041fb88f2d.parquet`. A name computed from the content is called **content-addressed**: the same rows give the same name (pyarrow writes the same bytes for the same table; we checked), so registering twice on the same data adds no second copy, and a record that names the file names its content;
- it is written under a temporary name in the same folder and renamed into place in one step ('Idempotency: safe to run twice'), so nobody ever reads half a file;
- it is uploaded among the run's files, so the record holds its own copy (5,177,967 bytes, about 5 MB, against the 2,042-byte model file); the local copy is a fast cache, the server's copy is the one that counts;
- before a rebuild reads it, its SHA-256 is compared with the version's tag `data.sha256`, and a changed file is refused.

**How real teams version data** (we name them here; they come back in later phases):

- **DVC** (Data Version Control): `dvc add` moves a data file into a cache and writes a small `.dvc` file with its hash, which git commits as "a placeholder for the original data"; `dvc push` uploads the data to remote storage, and after switching to an old commit, `dvc checkout` brings back the matching data.
- **lakeFS**: "Git-like version control for your data lake" (a lake is a big store of files): branches and commits over the files in object storage, so a training run can read the lake "as of commit X".
- **Table time travel**: table formats such as Apache Iceberg and Delta Lake keep old snapshots of a table, so a query can ask for the table as it was at a time or a version number (`... TIMESTAMP AS OF ...`, `... VERSION AS OF ...`); a model records the snapshot id. 'Iceberg tables: safe changes on plain files' and 'Time travel and undo' build it for Orbit's rides.

All three do what our snapshot does, without a copy per model: they keep every version of the data once and let a record point at one.

### 5. The code, the libraries and the seed

**The code.** Each version has the commit, the dirty flag and the fingerprint of every `.py` file under `src/orbit/` (`git_state()` of 'Track every experiment'). Our two versions show `593a5d6+`: commit `593a5d6`, **dirty**. That means the code that trained them had changes that were not committed, so checking out `593a5d6` six months from now would **not** give it back; the fingerprint can only confirm "this is the same code" if you still have it. The rule real teams follow: a version meant for use is registered from a clean commit, by an automatic job (continuous integration, the automatic check of 'The eval harness and the gate'), never from someone's half-edited folder. Then `git worktree add /tmp/orbit-v1 593a5d6` (git's way to check out an old commit into a second folder) gives the exact code without touching your own folder. We registered from a dirty tree on purpose, to see the warning; commit your work first when you do it for real.

**The libraries.** The tags `lib.*` name the versions of everything that computes the model: Python, NumPy, SciPy (scikit-learn's `lbfgs` solver is SciPy's code), scikit-learn, pandas, pyarrow (reads the snapshot) and joblib (writes the model file); `env.uv_lock` is the first 16 characters of the SHA-256 of `uv.lock`, the file that pins the exact version of every library of the project: the same hash means the same libraries. scikit-learn's documentation is blunt about the model file: "there are no supported ways to load a model trained with a different version of scikit-learn"; it warns with an `InconsistentVersionWarning` when the versions differ. So a rebuild first compares the recorded versions with today's and prints any change.

**The threads.** The math libraries add with many threads at once (on our server OpenBLAS, the library for matrix arithmetic, uses 64). That could change the order of sums too. 'Tests for machine learning code' checked it: with the same rows in the same order, the weights were bit-identical, also with one thread. The row order matters (another order moved a weight by about 5e-16), which is why the snapshot keeps the order of its rows.

**The seed.** The tag `seed` says `none needed: no random step (split by date, lbfgs solver, no sampling)`. That is honest, and saying it is better than leaving the field out: a reader of a version should not wonder whether a seed was forgotten. Randomness would enter with a random split (`train_test_split(..., random_state=...)`), with a sample of the rows, with solvers that visit the rows in random order (`saga`, or stochastic gradient descent, `SGDClassifier`), or with the boosted trees of 'A stronger model takes over'. A model with any of them stores its seed as a field of `Settings`, so that it becomes a param of the run, as the other settings do.

### 6. The proof: last week's model, built again

**The story** (made up; in reality the versions were minutes apart): Monday of last week, version 1 (the model of the course) was registered and became the champion. Its list went to Leo's team. Since then, many trainings have overwritten `models/delivery/first_model.joblib`, and part 4 showed that training again from the database gives other bytes. Ada asks for last week's model.

`registry rebuild 1` builds it from its record alone. It checks out nothing and overwrites nothing: it reads the settings from the run's params (`settings_from_params()`), the data from the snapshot whose SHA-256 the version names, trains with today's code into a temporary folder, and compares:

```text
rebuilt next to registered:
  medians (fill)                       3 numbers: identical to the last bit
  means (scale)                        3 numbers: identical to the last bit
  spreads (scale)                      3 numbers: identical to the last bit
  weights                              3 numbers: identical to the last bit
  intercept                            1 number:  identical to the last bit
  probabilities (96,470 orders)   96,470 numbers: identical to the last bit
  model file                     the same bytes (same SHA-256)
  exam AUC 0.734282 (recorded 0.734282)
  Leo's list catches 76 late orders (recorded 76)
verdict: REBUILT EXACTLY
```

Every number the model learned, every one of the 96,470 probabilities, and even the bytes of the model file are the same. It took 3.1 to 3.3 s (three runs), and 3.2 to 3.5 s when the local snapshot was missing and had to be downloaded from the run's files first (three runs); exact either way. Version 2 rebuilt exactly too.

**What "identical to the last bit" means.** A decimal number in the computer (8 bytes, **float64**) keeps about 16 significant digits. The smallest relative step between two such numbers near 1 is

> ε = 2⁻⁵² ≈ 2.2 × 10⁻¹⁶

Read it as "epsilon, the machine's precision, is one divided by two to the power 52": 1 ÷ 4,503,599,627,370,496 ≈ 0.00000000000000022. Example: after 1.0 the next number the computer can store is 1.0000000000000002. "Identical to the last bit" means `a == b` for every number, not "close": the comparison counts the numbers that differ at all and prints the largest gap.

**The same rebuild from the database** (`rebuild 1 --from-database`, three runs) is not exact: the weights differ by up to 2.2e-16 (one or two steps of ε), and 17,000, 18,273 and 32,918 of the 96,470 probabilities differ, by at most 4.4e-16. The exam AUC (0.734282) and Leo's list (76) are the same. So: **the same model in practice, not the same model**. For Ada, who must show the exact model, only the snapshot will do. For a test, 'Tests for machine learning code' compares with a tolerance for the same reason.

**And if the data had really changed?** A made-up correction: 100 old training orders relabeled "late", then rebuilt from the changed snapshot. The weights moved by up to 0.14, every probability changed (by up to 0.105), the exam AUC fell to 0.705901, and Leo's list caught 64 late orders instead of 76. A small change of the data, a different model. This is why the version stores the rows, not the name of the table.

### 7. Lineage: from one prediction back to everything

The prediction service of the next page will answer every request with the probability **and a stamp**: `{"model": "late-delivery", "version": "1", "run_id": "f13b77be..."}`. It works like a parcel's tracking number. From the stamp, `registry show 1` gives the chain:

```text
model    late-delivery version 1 (@champion), made 2026-12-27T04:38:38+00:00
run      f13b77befe9448199e28a751c568c0d4: exam AUC 0.734282, 76 of 930 on Leo's list late
code     commit 593a5d6 (uncommitted changes in src/), fingerprint b1d188bba752
data     delivery-3af266041fb88f2d.parquet: 96,470 orders, SHA-256 3af266041fb88f2d...
settings alpha=1.0, features=distance_km,weight_kg,promised_days, cut_date=2018-06-01
libs     python 3.12.16, numpy 2.5.5, scipy 1.18.1, scikit-learn 1.10.0, pandas 3.1.2, ...
seed     none needed: no random step (split by date, lbfgs solver, no sampling)
history  @champion: 2026-12-27T04:38:38+00:00 on, ... off, ... on
```

So Ada's answer is: "your order was scored by version 1, trained on these 96,470 orders with these settings and this code; here is the model, rebuilt exactly; its inputs for your order were these." Without the stamp, the chain breaks at the first link: nobody knows which version answered.

### 8. The model in use, even when the registry is down

**For the service: `load_in_use()`.** The next page, 'A prediction service', loads the model once when it starts, with one call:

1. Ask the server whether it is alive (`GET /health`, waiting at most 1 second).
2. If it is: ask which version `@champion` points at, take its model file from the cache `models/delivery/registry/v1/` (or download it once: a version never changes, so a downloaded file can be kept), check its SHA-256 against the tag `model.sha256` (a cached file that does not match, for example one left from an older registry whose version 1 was another model, is downloaded again), load it, and write down what it found in a small **pointer file**, `models/delivery/registry/champion.json` (a file that says where something is, not the thing itself): the version, the run, the file, its SHA-256, and when the registry confirmed it.
3. If it is not: load the file that `champion.json` names, after checking its SHA-256, and say so (`loaded from the local copy (registry unreachable)`). This is the **fallback**: what a program does when what it normally uses is not there.

Measured: from the registry, 1.00 to 1.02 s (most of it importing MLflow's client library; the local copy does not need MLflow at all), 1.05 to 1.19 s when the file had to be downloaded first; from the local copy, 0.06 s.

**Why the health check first.** We asked MLflow's client for the champion at an address where no server listens. It retried 7 times, each pause twice as long as the one before (its defaults), and gave up after **247 seconds**. A service starting during a registry outage would hang for four minutes before failing. The check answers in a second.

**Why a local file, and not something else.** We weighed three choices:

- **Refuse to start without the registry.** Safe, but the registry becomes a single point of failure: when it is down for maintenance, no service can restart, and Leo's team gets no list.
- **Put the model file inside the service** (in its program package). Robust, but changing the champion then means rebuilding and redeploying the service, and the alias loses its point. The phase 'Serving and safe releases' builds that kind of release later.
- **Remember the last champion locally** (ours). The service keeps working through an outage with exactly the model the registry last named, because a version never changes. The price: if someone moved `@champion` while the server was down, the service does not know yet; `confirmed_at` says how old its knowledge is, and the service shows it.

Either way the SHA-256 is checked before loading. A model file is a pickle (Python's way of saving objects), and loading a pickle can run code hidden in it ('The first model, end to end'); one changed byte changes the SHA-256, so a changed file is refused, not loaded.

### Key terms

| Term | Meaning |
|---|---|
| **Model registry** | A catalog of trained models: registered names, numbered versions that never change, aliases and tags; MLflow's lives on the tracking server |
| **Registered model** | A name under which the versions of one model are kept, such as `late-delivery` |
| **Model version** | One trained model under a registered name (version 1, 2, ...), pointing at the files of the run that made it; it never changes |
| **Alias (model registry)** | A movable label that points at one version, such as `@champion`; moving it puts another version into use |
| **Model URI** | An address that names a model, such as `models:/late-delivery@champion` or `models:/late-delivery/1` |
| **Stage (staging and production)** | MLflow's older way to mark versions: None, Staging, Production, Archived; deprecated since MLflow 2.9 in favor of aliases and tags |
| **Champion and challenger** | The version in use, and a version waiting for its chance |
| **Reproducibility** | Being able to produce a result again, exactly, from its record: for a model, the same code, data, settings, libraries and random numbers |
| **Data version** | A name for exactly one state of the data: here a snapshot and its SHA-256; elsewhere a DVC hash, a lakeFS commit or a table snapshot id |
| **Snapshot (data)** | An exact copy of data at one moment, kept unchanged |
| **Content-addressed** | Named after its own content (its hash), so the same content always gets the same name |
| **Lineage** | Where a result came from: from a prediction to the model version, run, code, data, settings and libraries |
| **Rollback** | Going back to an earlier version; with aliases, moving the label back |
| **Fallback** | What a program does when what it normally uses is not there; ours: the last champion this computer saw |
| **Machine epsilon (ε)** | The smallest relative step between two float64 numbers, about 2.2 × 10⁻¹⁶ |

### Common mistakes

- Calling a file on disk "the model in production". Files get overwritten; a version number does not.
- Storing the name of the data ("the orders table") instead of a version of it. A database can be corrected, reloaded, or, as ours, read slightly differently each time.
- Believing "same code, same data, same settings" without checking. Our database gave three model files in three trainings; compare the SHA-256 of the files.
- Registering from a dirty tree and calling it reproducible. The commit alone cannot give the code back; register from a clean commit, by an automatic job.
- Leaving out the seed field without a word. Write "none needed" and why, or store the seed with the settings.
- Comparing with a tolerance and calling it "the same". Bit for bit is `==`; say which one you checked.
- Using stages in new code. They are deprecated since MLflow 2.9; use aliases and tags.
- Expecting MLflow to remember where an alias pointed last week. It does not; record the history yourself.
- A service that cannot start when the registry is down, or one that waits four minutes for MLflow's retries. Check the server first, and keep the last champion locally.
- Loading a downloaded model file without checking its hash. It is a pickle; a changed file can run code.
- Recording the libraries by name only. `scikit-learn` without its version is not a recipe; a hash of `uv.lock` pins all of them.

### Read more

- MLflow documentation, [*MLflow Model Registry*](https://mlflow.org/docs/latest/ml/model-registry/): registered models, versions, aliases, tags and model URIs.
- MLflow documentation, [*Model Registry Workflows*](https://mlflow.org/docs/latest/ml/model-registry/workflow/): aliases in the API, the deprecated stages, and *Migrating from Stages*.
- scikit-learn documentation, [*Model persistence*](https://scikit-learn.org/stable/model_persistence.html): the security of pickle files, versions, and what to save to rebuild a model.
- DVC documentation, [*Data and model versioning*](https://doc.dvc.org/start/data-management/data-versioning), the [*lakeFS* documentation](https://docs.lakefs.io/), and Apache Iceberg, [*Queries with Spark*](https://iceberg.apache.org/docs/latest/spark-queries/) (its time travel): three ways to version data.
- PostgreSQL documentation, [*Parallel Plans*](https://www.postgresql.org/docs/current/parallel-plans.html): how parallel workers aggregate, and why the order of their sums can change.

## Practice

Everything runs in the **terminal** (the text window where you type commands), in the project folder: `cd ~/orbit`. You need **two terminals**: one for the MLflow tracking server, one for the commands. The commands read the shop's database (PostgreSQL, in the container `orbit-postgres`; nothing is written to it). No graphics card. Your run ids, hashes and times will differ from ours.

### 1. Start the tracking server (1 min)

In the **second terminal**, start the same server as in 'Track every experiment' (full MLflow in its own throw-away environment made by `uvx`; its database and files in `data/mlflow/`, which git ignores). The registry lives in the same server; nothing new to install:

```bash
cd ~/orbit && mkdir -p data/mlflow
MLFLOW_DISABLE_AGENT_HINT=1 uvx --from 'mlflow==3.19.0' mlflow server \
    --backend-store-uri sqlite:///data/mlflow/mlflow.db \
    --artifacts-destination data/mlflow/artifacts \
    --host 127.0.0.1 --port 5050
```

In the **first terminal**, tell the client where the server is:

```bash
export MLFLOW_TRACKING_URI=http://127.0.0.1:5050
```

### 2. Register two versions (2 min)

The new module `src/orbit/models/delivery/registry.py` (read its first lines: what it does, step by step, and the words it uses) has one command with several subcommands. `register` trains the model, records the run as `--track` does, writes the snapshot, attaches the model file and the snapshot to the run, and creates a new version; `--alias` also points a label at it. First the model of the course, as the champion:

```bash
uv run python -m orbit.models.delivery.registry register --alias champion \
    --note "The model of the course, as 'The first model, end to end' trained it."
```

```text
INFO mlflow.store.model_registry.abstract_store: Waiting up to 300 seconds for model version to finish creation. Model name: late-delivery, version 1
registered late-delivery version 1 (run f13b77befe9448199e28a751c568c0d4)
  exam AUC 0.734282, Leo's list catches 76 of 672 late orders
  data snapshot data/snapshots/delivery/delivery-3af266041fb88f2d.parquet: 96,470 orders
  data SHA-256 3af266041fb88f2d..., model file SHA-256 b4084ef37807198a...
  @champion -> version 1 (before: nobody)
```

(The `INFO` line is MLflow saying that it waits until the new version is ready; with our small file it is ready at once. The first time, MLflow also creates the experiment `late-delivery`.) Then the spring winner of the sweep of 'Track every experiment' (alpha 100, without the weight), as the challenger:

```bash
uv run python -m orbit.models.delivery.registry register --alpha 100 \
    --features distance_km,promised_days --alias challenger \
    --note "The spring winner of the sweep; lost on the exam."
```

It prints version 2, AUC 0.728492, 68 of 672. Each command took 5.2 to 5.4 s on our server (one run each): training and scoring take 0.3 s, the rest is loading the orders, importing MLflow and uploading the 5 MB snapshot.

### 3. Look at the registry (1 min)

Every version, with its aliases, settings, exam numbers, code and data:

```bash
uv run python -m orbit.models.delivery.registry list
```

```text
  v alias        alpha features                                  AUC caught  code     data
  1 @champion      1.0 distance_km,weight_kg,promised_days    0.7343     76  593a5d6+ 3af266041fb8
  2 @challenger  100.0 distance_km,promised_days              0.7285     68  593a5d6+ 1f2e590bb1e3
```

The `+` after the commit means dirty (theory part 5). Now the whole lineage of the champion (theory part 7): `uv run python -m orbit.models.delivery.registry show` (or `show 2`, or `show @challenger`). In the browser, `http://127.0.0.1:5050`, the tab **Models** lists `late-delivery`; clicking it shows the two versions with their aliases, and each version's tags and the link to its run. (This page was written without a browser: what is described is what the server's API returned; check it against your screen.)

### 4. Use the champion, with and without the server (2 min)

This is how the prediction service of the next page will get its model:

```bash
uv run python -m orbit.models.delivery.registry predict
```

```text
model in use: late-delivery version 1 (@champion)
  loaded from the registry in 1.00 s
  the registry last confirmed it at 2026-12-27T04:38:52+00:00
             distance_km  weight_kg  promised_days  late probability
to Recife       2130.403        2.5           15.0             0.320
to Campinas       83.635        2.5           15.0             0.077
every answer carries: {'model': 'late-delivery', 'version': '1', 'run_id': 'f13b77befe9448199e28a751c568c0d4'}
```

The same two made-up orders and probabilities as in 'The first model, end to end', now with a stamp. Now pretend the registry is down, without stopping it: point the client at an address where nothing listens (`http://127.0.0.1:1`) for this one command:

```bash
MLFLOW_TRACKING_URI=http://127.0.0.1:1 uv run python -m orbit.models.delivery.registry predict
```

```text
model in use: late-delivery version 1 (@champion)
  loaded from the local copy (registry unreachable) in 0.06 s
  the registry last confirmed it at 2026-12-27T04:39:05+00:00
```

and the same table. Look at the pointer file it used: `cat models/delivery/registry/champion.json` (the version, the run, the file `v1/first_model.joblib`, its SHA-256, and `confirmed_at`).

### 5. Prove it: last week's model (3 min)

First see the problem of theory part 4: three trainings with nothing changed, three model files (`--model-file` writes them to `/tmp`, so your model file is not touched; `> /dev/null` hides the report; `sha256sum` prints the SHA-256 of each file):

```bash
for i in 1 2 3; do uv run python -m orbit.models.delivery.train --model-file /tmp/model$i.joblib > /dev/null; done
sha256sum /tmp/model?.joblib models/delivery/registry/v1/first_model.joblib
```

Four different codes (ours began `2ed77ad4`, `c5f9ae3b`, `54b1f834`, and version 1's `b4084ef3`). Now rebuild version 1 from its record:

```bash
uv run python -m orbit.models.delivery.registry rebuild 1
```

```text
rebuilding late-delivery version 1 from its record
  settings  alpha=1, features=distance_km,weight_kg,promised_days, cut 2018-06-01
  data      local copy data/snapshots/delivery/delivery-3af266041fb88f2d.parquet
            same data fingerprint as recorded
  code      same code fingerprint as recorded
  libraries same versions as recorded
  seed      none needed: no random step (split by date, lbfgs solver, no sampling)
rebuilt next to registered:
  ...                                 (every line: identical to the last bit)
  model file                     the same bytes (same SHA-256)
  exam AUC 0.734282 (recorded 0.734282)
  Leo's list catches 76 late orders (recorded 76)
verdict: REBUILT EXACTLY
```

Then the same from the database as it is today, to compare:

```bash
uv run python -m orbit.models.delivery.registry rebuild 1 --from-database
```

`verdict: NOT EXACT`: ours had weights up to 2.2e-16 apart and 32,918 probabilities that differed by at most 4.4e-16, with the same AUC and the same 76 (theory part 6). If you want to see the database itself disagree with itself, ask it three times for the averages of the zip code areas (read only; `SET LOCAL` changes a setting for this one transaction):

```bash
for workers in 2 2 2 0 0 0; do
  docker exec -i orbit-postgres psql -U orbit -d orbit -At -c "BEGIN READ ONLY; SET LOCAL max_parallel_workers_per_gather = $workers;
    SELECT md5(string_agg(z || ':' || lat::text || ':' || lng::text, ',' ORDER BY z))
    FROM (SELECT geolocation_zip_code_prefix z, avg(geolocation_lat) lat, avg(geolocation_lng) lng
          FROM geolocation GROUP BY 1) s; COMMIT;" | sed -n 3p
done
```

Three different codes with two workers, the same code three times with none.

### 6. Move the champion and back, see a stage, run the tests (1 min)

Put version 2 into use, check what the service would load, and roll back:

```bash
uv run python -m orbit.models.delivery.registry promote 2
uv run python -m orbit.models.delivery.registry predict | head -2
uv run python -m orbit.models.delivery.registry promote 1
uv run python -m orbit.models.delivery.registry show | tail -1
```

`@champion -> version 2 (before: 1)`, then `version 2 (@champion)`, then `@champion -> version 1 (before: 2)`, and the history `@champion: ... on, ... off, ... on`. No code changed; only the label moved. If you are curious about the old way, set a stage once and read the warning: `uv run python -c "import mlflow; mlflow.MlflowClient().transition_model_version_stage('late-delivery', '2', 'Staging')"`. Then the tests (no server needed: a fake registry stands in for MLflow; one test uses the real server when one answers):

```bash
uv run pytest -q tests/test_delivery_registry.py
```

We got `24 passed` with the server running (`23 passed, 1 skipped` without). Stop the server with **Ctrl+C** in the second terminal. Your versions stay in `data/mlflow/`, your snapshots in `data/snapshots/delivery/`, your cache in `models/delivery/registry/`. To throw them all away: `rm -rf data/mlflow data/snapshots models/delivery/registry`.

### What you built

- [`src/orbit/models/delivery/registry.py`](../../src/orbit/models/delivery/registry.py): `register()` (train, record, snapshot, new version with its recipe as tags), `promote()` (move an alias, keep its history, remember the champion), `load_in_use()` (the champion for the prediction service, with a local fallback), `lineage()`, `rebuild()` (build a version again and compare it bit by bit), `write_snapshot()` and `read_snapshot()` (content-addressed Parquet with SHA-256), `environment()`, and the command with `register`, `promote`, `list`, `show`, `rebuild` and `predict`.
- 24 tests in [`tests/test_delivery_registry.py`](../../tests/test_delivery_registry.py), with a fake registry and a fake tracker; one test runs only when a real server answers.
- An answer for Ada: every model now has a version, the version in use is named, each answer carries the version, and last week's model was built again to the last bit from its record.

## Quiz after

These questions are about what you built and saw. Write your answer on the **Your answer** line under each question. Answer all 10 first, and only then check them in [Answers: quiz after](#answers-quiz-after) at the end of this page.

A few words used below: the **registry** is MLflow's catalog of trained models; a **version** is one trained model under a name; an **alias** is a movable label on a version; a **snapshot** is an exact copy of data; **SHA-256** is a hash, a short code that changes when any byte changes.

**1.** What is the difference between a model version and an alias?

- A. None: they are two names for the same thing
- B. A version (late-delivery version 1) is one trained model with a number that never changes; an alias (`@champion`) is a movable label that points at one version, and moving it is how another version goes into use
- C. A version is a git commit, and an alias is a git branch
- D. An alias is a second copy of the model file

**Your answer:**

**2.** MLflow's older way to mark versions was stages (None, Staging, Production, Archived). What did our server say about them, and what replaces them?

- A. The stage call worked but printed a `FutureWarning`: stages are deprecated since MLflow 2.9.0 and will be removed in a future major release; aliases (any name, several on one version) and tags replace them, `@champion` for production and `@challenger` for staging
- B. Stages are the new way, and aliases are deprecated
- C. Stages and aliases cannot be used on the same server
- D. Stages were removed in 3.19, and the call failed

**Your answer:**

**3.** Three trainings with `python -m orbit.models.delivery.train`, with nothing changed, gave three model files with three different SHA-256s. Why?

- A. The model has a random seed that changes on every run
- B. joblib writes the time of saving into the file
- C. The database averages about a million map points into one position per zip code area with parallel workers, which add in another order each time; the distances differ in their last digits, so do the weights, and the file gets other bytes: reading the database is not a data version
- D. scikit-learn updates itself between runs

**Your answer:**

**4.** `registry rebuild 1` compared the rebuilt model with the registered version 1. What did it find?

- A. The weights agreed to within 1%
- B. Every median, mean, spread, weight and the intercept, and all 96,470 probabilities, identical to the last bit; the model file had the same bytes; AUC 0.734282 and 76 late orders on Leo's list, as recorded
- C. The file differed, but the AUC matched
- D. Nothing: the model file had been overwritten, so it could not run

**Your answer:**

**5.** The tag `seed` of every version says "none needed". Is that honest, and where would randomness enter?

- A. Yes: the split is by date, the `lbfgs` solver gives the same answer every time, and no rows are sampled; randomness would enter with a random split, a sample of rows, a solver that visits rows in random order, or trees, and such a model stores its seed with its settings
- B. No: every model has a hidden seed
- C. The seed is stored inside `uv.lock`
- D. MLflow sets a seed for every run by itself

**Your answer:**

**6.** The registry is down when the service starts. What does `load_in_use()` do, and why does it check the server first?

- A. It waits until the server comes back
- B. It asks `GET /health` with a 1-second limit; with no answer, it loads the last champion that `champion.json` names (0.06 s), after checking its SHA-256, and says "local copy"; without the check, MLflow's client retried for 247 s before giving up
- C. It trains a new model from the database
- D. It loads `models/delivery/first_model.joblib`

**Your answer:**

**7.** A customer asks why her order got a probability of 0.32. How do you get from the prediction back to its data?

- A. Search all the logs for the number 0.32
- B. Train the model again and hope for the same number
- C. Ask the person who trained the model what they remember
- D. The answer carries its stamp (model, version, run id); `registry show <version>` gives the run's exam numbers, the commit and dirty flag, the snapshot and its SHA-256, the settings and the libraries; `rebuild` gives the exact model back

**Your answer:**

**8.** A made-up correction relabeled 100 old training orders as late; the model rebuilt from those rows had AUC 0.705901 and caught 64 late orders on Leo's list, instead of 0.734282 and 76. What is the lesson?

- A. Labels do not matter to a logistic regression
- B. The rebuild code has a bug
- C. A small change of the data gives a different model, so a version must store its exact data, not the name of a table
- D. The exam itself was changed

**Your answer:**

**9.** Why is the snapshot named after its own SHA-256, and why is the model file's SHA-256 checked before loading?

- A. To make file names short, and to make loading faster
- B. Parquet requires both
- C. To hide the files from people who should not see them
- D. The same rows always give the same name, so registering twice on the same data adds no copy and a record names its data exactly; a model file is a pickle that can run code, and one changed byte changes its SHA-256, so a changed file is refused instead of loaded

**Your answer:**

**10.** Our versions show their code as `593a5d6+` (a commit, and dirty). What does that mean six months later?

- A. Nothing: the commit is enough to get the code back
- B. The code is lost and the version is useless
- C. The code that ran had uncommitted changes, so checking out `593a5d6` will not give it back, and the code fingerprint can only confirm a match; register from a clean commit (by an automatic job), and then `git worktree add` of that commit gives the exact code without touching your folder
- D. The plus means that the tests passed

**Your answer:**

## Interview questions

Answer each one out loud, as in an interview, then compare with the model answers in [Answers: interview questions](#answers-interview-questions). A **model registry** is a catalog of trained models with numbered versions and labels for the one in use; **reproducible** means it can be built again, exactly, from its record.

### Registry and reproducibility

**1. How do you make a model reproducible six months later?**
Hint: the five ingredients and where each is stored; the data as a snapshot, not a table name; a clean commit; library versions; the seed; and the proof: rebuild and compare.

**2. What is a model registry, and what does it store?**
Hint: registered model, versions, aliases, tags; the link to the run; the URI; who uses it (the service, the people who approve).

**3. Staging and production: how do you mark which model is in use?**
Hint: the old stages, why MLflow deprecated them, aliases and tags; rollback by moving a label; the history of an alias.

**4. How do you version data for machine learning?**
Hint: why a database is not a version (our parallel sums); snapshots with a hash; DVC, lakeFS, time travel; what to store in the model's record.

**5. A prediction looks wrong. How do you trace it back?**
Hint: a stamp in every answer; from the version to run, code, data, settings; rebuild the exact model; then look at the order's inputs.

**6. Your service loads its model from a registry. What happens when the registry is down?**
Hint: a check with a short time limit; a local copy of an unchanging version with its hash; the risk of a stale champion; the alternatives.

### From the question banks

| Bank | Question | Where the answer is |
|---|---|---|
| DE 492 | What is a model registry, and what does it hold? | Theory parts 1, 2 and 3; interview questions 2 and 3 |
| ML 405 | How do you use a registry, version models and data, and make a model reproducible? | Theory parts 3 to 6 (the five ingredients, the data version, code, libraries and seed, the proof); interview questions 1 and 4 |

## Finish

1. Add a row for this iteration to the [progress table](../README.md#progress), with your two quiz scores and the date, for example:

```
| 119 | [Which model is the real one? A registry](phase-11-ship-the-first-model/119-which-model-is-the-real-one-a-registry.md) | Build | 7/10 | 9/10 | 2027-05-06 |
```

2. Add what you measured to the [scoreboard](../../docs/scoreboard.md), with your own numbers from steps 2 to 5 of the practice (put the next free number in the first column):

```
| N | 119 · Which model is the real one? A registry | The late-delivery model in MLflow 3.19's model registry: version 1 (the model of the course) @champion, version 2 (alpha 100, without weight_kg) @challenger; each version stores commit + dirty + code fingerprint, a Parquet snapshot of its 96,470 rows with SHA-256, settings, library versions, seed "none needed" | Rebuild of version 1 from its record: every weight and all 96,470 probabilities identical to the last bit, the same model file bytes (3.1 to 3.3 s) | From the database instead: weights 2.2e-16 apart, 32,918 probabilities differ (parallel sums in PostgreSQL), same AUC 0.734282 and 76; 3 trainings = 3 model files; champion from the registry 1.0 s, from the local copy 0.06 s; dead server without a check: 247 s | `uv run python -m orbit.models.delivery.registry rebuild 1` |
```

3. Update the counts in the README (how many iterations you have finished, how ready you are for each interview, how far the next milestone is):

```bash
uv run python scripts/build_roadmap.py
```

4. Save a snapshot of your work in git (the project's history) and upload it:

```bash
git status
git add -A
git commit -m "Iteration 119: a registry for the late-delivery model"
git push
```

## Answers

Open each part only after you have answered its questions.

### Answers: quiz before

**1. A.** Taught in 'Track every experiment', theory part 2 ("What lineage does not do yet"): the fingerprint is a code computed from the data, not a copy of them. It can say "these rows are (or are not) the rows of that run", but it cannot bring the rows back. Keeping a copy that can rebuild the model is the job of this page: the snapshot.
*Why not the others:* B: a hash cannot be turned back into its input; 16 characters cannot hold 96,470 orders. C: MLflow stores only what the run logs; the run logged a fingerprint, not the rows. D: the data fingerprint describes data; the code has its own fingerprint.

**2. C.** Taught in 'Track every experiment', theory part 3: the **backend store** is a database for params, metrics and tags (ours: SQLite, `data/mlflow/mlflow.db`), and the **artifact store** is a folder for the files (`data/mlflow/artifacts/`). The registry's versions, aliases and tags live in the backend store too; the files of a version are the files of its run in the artifact store.
*Why not the others:* A: code and tests live in git, not in MLflow. B: `./mlruns` is the old file store, in maintenance mode in MLflow 3.19. D: git holds code; a CSV was the hand-made comparison.

**3. D.** Taught in 'Track every experiment', theory part 5: `sweep.py --exam` took the best validation run from the server, rebuilt its `Settings` from its params with `settings_from_params()`, trained it on all orders before June and scored it on the exam. This page's `rebuild` uses the same function: the params are the settings ingredient of the recipe.
*Why not the others:* A: the validation run's model was trained only on orders before March; the exam run needed a new training on all orders before June. B: nothing was typed; that was the point. C: the defaults are the model of the course, not the winner.

**4. C.** Taught in 'Python that other people can read', theory part 4: a frozen dataclass refuses changes (`settings.alpha = 3.0` raised `FrozenInstanceError`); "changing" one means making a new one with `dataclasses.replace(settings, alpha=10.0)`, which copies every other field. `rebuild()` does exactly this to send the rebuilt model to a temporary file: `replace(settings, model_file=...)`.
*Why not the others:* A: frozen means it cannot change in place. B: `replace` makes a new object, so nothing is assigned to the frozen one. D: it returns the same kind of object, a `Settings`.

**5. B.** Taught in 'Tests for machine learning code', theory part 6: "The seed makes the test repeatable; the band makes it right, so that a new seed, or a new version of NumPy that draws other numbers, would not make it fail." Without the band, the test would depend on one lucky draw; without the seed, it could fail on a rare unlucky one.
*Why not the others:* A: the band does not change the time. C: pytest has no such rule. D: a seed hides nothing; it fixes which random numbers are drawn.

**6. A.** Taught in 'Randomness you can repeat', theory part 6: floating-point numbers keep a fixed number of digits, so every addition rounds, and the order of a sum can change the last digit. This page found the same effect inside PostgreSQL: parallel workers add the map points in a different order each time.
*Why not the others:* B: it is not a bug but how floating-point arithmetic works, in every language. C: brackets decide the order of the additions; that is exactly why the results differ. D: 8-byte numbers (float64) round too; their last digit is only smaller.

**7. B.** Taught in 'Randomness you can repeat', theory part 5: "`LogisticRegression` with its default solver (scikit-learn 1.10 picks `lbfgs` here) ignores `random_state`; its documentation says it is used only by the solvers `sag`, `saga` and `liblinear`." That is why our versions say "seed: none needed".
*Why not the others:* A: `lbfgs` starts from the same place every time. C: every run gives the same weights (on the same data in the same order). D: it accepts the argument and ignores it.

**8. C.** Taught in 'Idempotency: safe to run twice', theory part 4: a rename only changes an entry in a folder's list of names, so the operating system can do it in one step nobody sees half-done; across file systems it would have to copy the bytes, and `os.replace()` refused with `Invalid cross-device link`. The snapshot and `champion.json` of this page are written the same way.
*Why not the others:* A: the temporary file's name starts with a dot to hide it from `ls`. B: Python allows `/tmp`; the trouble is that `/tmp` can be another file system. D: the rename leaves one file.

**9. D.** Taught in 'Inside a Parquet file', theory part 2: besides the columns' types, pyarrow writes `pandas` and `ARROW:schema`, "notes that let pandas and pyarrow restore their own types exactly". That is why the snapshot reads back with the same column types (a `datetime64[us]` purchase time, `int64` labels), and why the rebuilt model can match to the last bit.
*Why not the others:* A: Parquet files have no password by default. B: the file's SHA-256 is computed by us from its bytes; it cannot be stored inside the same bytes. C: the row count is another field of the footer.

**10. B.** Taught in 'The eval harness and the gate', theory part 2: "That is only as honest as the server: if someone loads other weights under the same name, the version cannot see it." A name is not a version. This page avoids the same weakness for the late-delivery model by storing the SHA-256 of the model file and checking it before loading.
*Why not the others:* A, C: length and digits were never the issue. D: the server reports the name it was started with.

### Answers: quiz after

**1. B.** Theory part 2: a version is one trained model with a number that never changes (like an edition of a book); an alias is a movable label (like the sticker "book of the month"). `models:/late-delivery@champion` always means the version the label points at now, so moving the label puts another version into use, and moving it back is a rollback.
*Why not the others:* A: one version can carry several aliases, and an alias moves while versions stay. C: they are registry ideas, not git ideas (although the comparison commit/branch is close in spirit). D: an alias is a name; no file is copied.

**2. A.** Theory part 2: `transition_model_version_stage` printed `FutureWarning: ... is deprecated since 2.9.0. Model registry stages will be removed in a future major release.` Stages were four fixed names, one per version; aliases are any names, several per version, and tags carry statuses. `Production` maps to `@champion`, `Staging` to `@challenger`.
*Why not the others:* B: it is the other way round. C: our server accepted both, with the warning. D: the call worked in 3.19; it is deprecated, not removed.

**3. C.** Theory part 4: the query averages the points of `geolocation` per zip code area, and PostgreSQL does it with parallel workers whose partial sums are added in a different order each time; decimals added in another order end in another last digit. With no workers, the same md5 came three times; with two, three different ones. The median distance moved by up to 1.7e-12 km between loads.
*Why not the others:* A: the model has no seed and no random step. B: joblib wrote the same bytes for the same model: the rebuilt model from the snapshot had exactly the registered file's SHA-256. D: library versions only change when `uv.lock` changes.

**4. B.** Theory part 6: all 13 numbers the pipeline learned and all 96,470 probabilities were equal (`==`, not "close"), the model file had the same SHA-256, and the exam numbers matched the record: the five ingredients were the same, so the model was the same.
*Why not the others:* A: not "within 1%": identical. C: the file had the same bytes. D: the rebuild does not need the old file on disk; it trains from the record.

**5. A.** Theory part 5: nothing in this model is random, and writing "none needed" (with the reason) tells a reader that the seed was not forgotten. A random split, a sample of rows, solvers such as `saga` or `SGDClassifier`, or trees would bring randomness, and then the seed becomes a field of `Settings`, so it is recorded as a param.
*Why not the others:* B: a model without random steps has no seed to hide. C: `uv.lock` pins library versions, not seeds. D: MLflow records what it is given; it sets no seed.

**6. B.** Theory part 8: the health check answers within a second; without it, MLflow's client retried 7 times with growing pauses and gave up after 247 s. The local copy is safe because a version never changes; `confirmed_at` says how old the knowledge is, in case the alias moved during the outage.
*Why not the others:* A: waiting would keep the service down. C: training at start would make a new, unregistered model. D: that file is overwritten by every training; it is not "the model in use".

**7. D.** Theory part 7: the stamp is the first link of the chain (like a parcel's tracking number); `show` follows it to the run, the code, the data and the settings; `rebuild` gives the exact model back, so the order's probability can be recomputed and explained.
*Why not the others:* A: many orders can share a probability, and a log line without the version says nothing about the model. B: training again from the database gives other bytes (theory part 4). C: memory is what this page replaces.

**8. C.** Theory part 6: the same code and settings on slightly different rows gave weights up to 0.14 apart and every probability changed; Leo's list caught 64 instead of 76. So "trained on the orders table" is not a recipe; the version must store the exact rows (or a data version that points at them).
*Why not the others:* A: the labels are what the model learns from. B: the rebuild from the unchanged snapshot was exact, so the code is fine. D: the change was made only to training orders (bought before June 2018).

**9. D.** Theory parts 4 and 8: a content-addressed name ties the name to the bytes (the same rows, the same file, no duplicate), and the record names the data exactly. Before loading a pickle, comparing its SHA-256 with the version's tag makes sure it is the file the registry recorded and not something changed on the way.
*Why not the others:* A: the names are long (16 hexadecimal characters), and hashing costs a little time. B: Parquet has no such rule. C: a hash hides nothing; anyone can read the file.

**10. C.** Theory part 5: dirty means the code that ran is in no commit, so the commit cannot give it back; the fingerprint can only confirm "same code" if you still have it. Register from a clean commit, by an automatic job; then `git worktree add /tmp/orbit-v1 <commit>` checks out the exact code into a second folder.
*Why not the others:* A: the uncommitted changes are exactly what the commit lacks. B: the version still has its data, settings, libraries and model file, and a fingerprint to check the code against. D: the `+` is the dirty flag.

### Answers: interview questions

#### 1. How do you make a model reproducible six months later?

- **Name the ingredients:** model = train(code, data, settings, libraries, randomness). Store each one with the model version, and the result to compare with (metrics and the SHA-256 of the model file).
- **Code:** a commit from a clean tree, registered by an automatic job; plus a fingerprint of the code. A dirty tree cannot be restored from git.
- **Data:** an immutable snapshot (ours: Parquet, named after its SHA-256, stored with the run) or a data version from DVC, lakeFS or table time travel. Not "the orders table": our database gave three model files in three trainings because its parallel sums change their last digits.
- **Settings:** every setting as a param (ours: one frozen `Settings`, 7 params).
- **Libraries:** exact versions and the hash of the lock file (`uv.lock`); scikit-learn does not support loading a model with another version.
- **Randomness:** the seed, or "none needed" and why. Know where randomness enters (splits, sampling, solvers, trees, GPUs).
- **Prove it:** rebuild from the record and compare. Ours: every weight and all 96,470 probabilities identical to the last bit, the same file bytes, in about 3 s. Do it now and then, not only when asked.

#### 2. What is a model registry, and what does it store?

- A catalog of trained models: **registered models** (names), **versions** (numbered, never changed, each pointing at the run and files that made it), **aliases** (movable labels such as `@champion`), **tags** and descriptions.
- It answers "which model is in use?" and "where did version N come from?". The service loads `models:/late-delivery@champion`; people approve a version by moving a label.
- Ours (MLflow 3.19) also keeps, per version: commit, dirty flag and code fingerprint, the data snapshot's SHA-256, library versions, the seed note, the SHA-256 of the model file, and the alias history (which MLflow itself does not keep).
- It is not the experiment tracker: the tracker records every run; the registry promotes a few of them to versions.

#### 3. Staging and production: how do you mark which model is in use?

- **Stages** (None, Staging, Production, Archived) were MLflow's first way: one fixed stage per version. Deprecated since MLflow 2.9.0; our server prints a `FutureWarning`.
- **Aliases** replace them: `@champion` (production), `@challenger` (staging), any names, several per version; **tags** carry statuses such as "approved".
- Going live = moving the alias; **rollback** = moving it back, with no code change (we moved `@champion` to version 2 and back).
- MLflow keeps no alias history, so record it (ours: a `champion.history` tag with on/off times).
- Larger setups use one registry or registered model per environment and copy a version forward when it is promoted.

#### 4. How do you version data for machine learning?

- A database or a folder is a place, not a version: rows get corrected, reloaded, and even the same query can return slightly different numbers (ours: parallel averages in PostgreSQL).
- **Snapshot** the exact training rows (with their order) and name them by hash; store the hash with the model. Cheap for small data (ours: 5.2 MB per version).
- **DVC:** small `.dvc` files with hashes in git, data in remote storage, `dvc checkout` to go back.
- **lakeFS:** git-like branches and commits over object storage.
- **Table time travel** (Iceberg, Delta Lake): query a table as of a snapshot id or time; record the id with the model.
- Record the data version in the model's lineage, and check it before a rebuild.

#### 5. A prediction looks wrong. How do you trace it back?

- Every answer carries a stamp: model name, version, run id (our `InUse.stamp()`).
- From the version: the run's metrics, the code (commit, dirty, fingerprint), the data snapshot and its hash, the settings, the libraries (`registry show`).
- Rebuild the exact model (`registry rebuild`) and recompute the probability from the order's inputs as the service saw them; then look at those inputs (a missing distance filled with the median, a wrong weight).
- Compare with the challenger or a newer version to see whether the problem is the model or the input.

#### 6. Your service loads its model from a registry. What happens when the registry is down?

- Check the registry with a short time limit before asking (ours: `GET /health`, 1 s). MLflow's client otherwise retried for 247 s.
- Fall back to the last champion this machine saw: a version never changes, so a local copy (with its SHA-256, checked before loading) is exactly the registry's model. Ours loads in 0.06 s and says "local copy".
- The risk: the alias may have moved during the outage; keep `confirmed_at`, show it, and refresh when the registry is back.
- Alternatives: refuse to start (the registry becomes a single point of failure) or bake the model into the service package (safe, but each change of model is a redeploy).

<!-- nav:start -->
**Previous:** [118 · Track every experiment](118-track-every-experiment.md) · **Next:** [120 · A prediction service](120-a-prediction-service.md) · [Phase 11: Ship the first model](README.md) · [Roadmap](../../ROADMAP.md)

**Next milestone:** *Orbit has a console, with three tabs to click.* (The Orbit console, in 2 iterations)
<!-- nav:end -->
