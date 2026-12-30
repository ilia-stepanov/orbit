# 174 · CI/CD for data

`DE` · `Build` · [Phase 15: Pipelines on a schedule](README.md) · 30 minutes

**Goal:** give Orbit's data platform the routine of a software team. Every change to a pipeline or a dbt model is made on its own branch, checked automatically by one script, reviewed by a person, and only then released, and production is rebuilt by the scheduler from the released code, never from the files someone is editing. The checks build only the tables the change touches, in throwaway schemas, and read everything else from production. Then measure what that saves, watch a broken change get stopped before release, and watch a change that removes a column slip through until one setting closes the gap.

**You will learn:** what a git branch, a commit, a merge and a pull request are, and the two common ways teams branch (trunk-based development and long-lived branches); what continuous integration (CI) and continuous delivery (CD) mean, and how continuous delivery differs from continuous deployment; what an environment is, and why ours are schemas and not database copies; what Orbit's CI script checks, in which order, and which checks need the database or the model server; what dbt's state, `state:modified+` and deferral are, together called slim CI, where the production manifest comes from, and what slim CI saves and when it saves little; which changes slim CI misses unless you ask; what a deployment is, why production builds from a released copy, and how DAG files are deployed and versioned in Airflow 3; and how the same routine looks on GitHub with a workflow file, branch protection and environments.

**Words you need first:**

- **Terminal:** the text window where you type commands. All commands on this page run in the project folder, `~/orbit`.
- **git, commit, main:** git is the program that keeps the history of the project. A **commit** is one saved version of all the files, with a message and an id such as `f5be158`; **main** is the name of the line of commits that counts as the real project. You have run `git add -A`, `git commit` and `git push` at the end of every page.
- **dbt, model, test, contract, snapshot:** dbt is the tool that builds tables and views inside the database from SQL files called **models**, in the right order ('dbt: SQL as code'). A **data test** is a query that returns bad rows; a **contract** fixes a table's columns and types; a **snapshot** keeps the history of changing rows ('Tests, contracts and snapshots in dbt'). The project is in `warehouse/` and builds the shop's star into the schema `analytics` (a **schema** is a named folder of tables inside one database).
- **Airflow, DAG:** Airflow is the scheduler that starts Orbit's pipelines on time; a **DAG** (directed acyclic graph) is a set of tasks with arrows that say which task waits for which ('Airflow: the first DAG'). The nightly load is the DAG `nightly`, at 02:00 on the shop's clock.
- **The gate:** `scripts/eval_gate.sh`, the script that runs the exam of the assistant and compares it with a baseline, and stops a change that makes the answers worse ('The eval harness and the gate'). It first runs `scripts/check_model.sh`, the tests of the late-delivery model ('Tests for machine learning code').
- **Exit status:** the number a program gives back when it ends; 0 means success. Scripts and schedulers read it to decide whether to go on.

> **From Kenji, head of the machine learning platform:** Three teams change the dbt project now, and each releases in its own way. Last Friday someone ran `dbt build` from their laptop straight into `analytics` to try a change, and Priya's Monday report was empty. In my team, no model reaches production without passing the same automatic checks, a review, and a release that a machine does. I want one road like that for data: every change on its own branch, checked by itself in a copy that nobody reads, reviewed, then released by the scheduler, and never built into production by hand.

## How to use this page

Everything for this iteration is on this one page. Work from top to bottom, and do not look at the answers before you have answered.

| Step | What you do | Time |
|---|---|---|
| [Quiz before](#quiz-before) | Answer 10 questions about earlier iterations, then check them | 5 min |
| [Theory](#theory) | Read the ideas behind this iteration | 5 min |
| [Practice](#practice) | Run CI, release once, change a model on a branch, break it, watch CI stop it | 10 min |
| [Quiz after](#quiz-after) | Answer 10 questions about what you did, then check them | 5 min |
| [Interview questions](#interview-questions) | Answer two out loud, then compare with the model answers | 5 min |
| [Finish](#finish) | Write down your scores and what you measured, and save your work | 2 min |
| [Answers](#answers) | All the answers, at the end of the page | |

## Quiz before

All 10 questions come back to what earlier iterations taught. Most are about what this page builds on: the tests and reviews of 'Tests, contracts and snapshots in dbt', the dbt project of 'dbt: SQL as code' and the Airflow of 'Airflow: the first DAG' and 'Retries, alerts and limits'. Three go further back: to the gate of 'The eval harness and the gate', the model's check of 'Tests for machine learning code' and the reviews of 'Code review: find the bugs'. Each one is marked *review* with the iteration it comes from. Write your answer on the **Your answer** line under each question, or run `uv run python scripts/quiz.py 174` to answer by clicking. Answer all 10 first, and only then check them in [Answers: quiz before](#answers-quiz-before) at the end of this page.

A few words used below: **dbt** builds tables from SQL files called **models**; a **unit test** runs one model on a few made-up rows; a **data test** looks for bad rows in a built table; a **pull request** is a request to bring your change into the main version of the project, which a colleague reads first.

**1.** *(review: 'Tests, contracts and snapshots in dbt')* Where did dbt's docs recommend running unit tests, and why?

- A. Only in production, because that is where the data is
- B. Nowhere: data tests replace them
- C. Only before a full refresh
- D. In development and in CI (the automatic checks of a proposed change), because their made-up inputs never change; a production build can leave them out with `--exclude-resource-type unit_test`

**Your answer:**

**2.** *(review: 'Tests, contracts and snapshots in dbt')* After the busiest seller was deleted, `dbt build --select dim_seller+` repaired everything. What did it run?

- A. The whole project, 40 nodes
- B. Only `dim_seller`
- C. `dim_seller` and the staging view it reads
- D. 4 nodes: `dim_seller`, its own test, and the two tests that read it together with the fact table (the relationships test on `seller_id` and the reconciliation), because a test that reads two tables depends on both

**Your answer:**

**3.** *(review: 'Tests, contracts and snapshots in dbt')* Which lines of a dbt change did that page say deserve the reviewer's first question?

- A. A deleted test, `severity: warn` where it was `error`, a raised `error_if`, and a changed contract: they weaken the checks or break the readers of a table
- B. The comments at the top of each model
- C. The order of the columns in the SELECT
- D. The name of the person who wrote the change

**Your answer:**

**4.** *(review: 'dbt: SQL as code')* No model of the project writes the name of a schema. What does that page say this makes possible?

- A. Nothing: dbt needs schema names in the models to run
- B. The same files build into `analytics` on your laptop, into a throwaway copy for a check, or into production, depending only on the profile (`profiles.yml`, the connection settings)
- C. dbt can build without a database
- D. The models can be read by Airflow directly

**Your answer:**

**5.** *(review: 'dbt: SQL as code')* `dbt build` took 6.98 s from start to finish, of which dbt's own time for the 17 models was 3.20 s. What was the rest?

- A. About 3.8 s for dbt to start Python, load its own code and read the project: a cost paid on every run, whatever the size of the tables
- B. Waiting for the database's locks
- C. Writing the documentation website
- D. Running the tests twice

**Your answer:**

**6.** *(review: 'Airflow: the first DAG')* Which of Airflow's programs reads the DAG files in `pipelines/dags/` and stores what it finds in the metadata database?

- A. The api-server
- B. The triggerer
- C. The dag-processor, which reads every file again every 30 seconds
- D. The executor

**Your answer:**

**7.** *(review: 'Retries, alerts and limits')* What is a **pool** in Airflow, and why do `orders` and `check` take a slot of the pool `orbit_lake`?

- A. A named number of slots shared by every DAG; a task in a pool runs only when it gets a slot, so a big backfill cannot fill every worker with tasks that work on the lake
- B. A copy of the metadata database for backups
- C. A group of retries for one task
- D. A folder where failed files are kept

**Your answer:**

**8.** *(review: 'The eval harness and the gate')* `evals/gate.toml` calls its rules a **ratchet**. What does that mean?

- A. The rules loosen by themselves when a change fails twice
- B. When the product gets better, tighten the rule (for example "leaked" down to 0), and never loosen it without a written reason in the commit message
- C. Each rule is checked only once a week
- D. The rules turn around when the baseline is replaced

**Your answer:**

**9.** *(review: 'Tests for machine learning code')* Why does `scripts/eval_gate.sh` run `scripts/check_model.sh` before the exam of the assistant?

- A. The exam needs the model's predictions as input
- B. The model's check installs the model server
- C. The model's check is cheap and needs no graphics card or model server, so it goes first: if it fails, the gate stops at once with its status and the slow exam never starts
- D. Git hooks can run only one script

**Your answer:**

**10.** *(review: 'Code review: find the bugs')* By Google's public guide to code review, when should a reviewer approve a change?

- A. When it is perfect
- B. When all tests are green, without reading it
- C. When the author is senior
- D. Once it definitely improves the overall code health of the system, even if it is not perfect

**Your answer:**

**Done?** Check yourself in [Answers: quiz before](#answers-quiz-before), then come back and read the theory.

## Theory

The routine of a software team and the words it uses (branch, pull request, CI, CD, environment); Orbit's CI script and what each step needs; slim CI with dbt's state and deferral, measured; what slim CI misses; the release step and deployment; how DAG files are deployed and versioned; and the same routine on GitHub. Every number comes from a copy of the shop's database on this server, with the commands of the practice.

### 1. The routine: branch, checks, review, release

Think of a newspaper. A reporter does not type into the printed page. She writes a draft on her own copy; a spell checker and a fact checker go through it; an editor reads it and asks for changes; and only then does it go to the printing press, which prints whatever the editor approved, the same way every night. Software teams work the same way, with four stations:

| Station | In the newspaper | In git and our platform |
|---|---|---|
| **Branch** | the reporter's own draft | a line of commits of your own, `change/seller-city`, that leaves main untouched |
| **Checks** | the spell checker and the fact checker | `scripts/ci.sh`: style, unit tests, DAG files, dbt, the gate |
| **Review** | the editor | a colleague reads the pull request and approves or asks for changes |
| **Release** | the printing press | the change joins main, a copy of it is released, and the scheduler builds production from that copy |

**Git words.** A **branch** is a name that points at a commit and moves forward with each new commit you make on it: `git switch -c change/seller-city` creates one and moves you onto it, and main does not move while you work. A **merge** brings the commits of a branch into another branch (`git merge change/seller-city`, run on main). A **pull request** (GitHub's name; GitLab says "merge request") is a page on the shared server that asks to merge a branch into main and shows its **diff** (the lines removed and added) for review ('Code review: find the bugs'). Ours is a team of one on one server, so on this page the branch and the merge are local; section 7 shows the same routine on GitHub.

**Two ways teams branch.** In **trunk-based development**, "developers collaborate on code in a single branch called 'trunk'" (here main) and keep their own branches short: a day or two, then merged (trunkbaseddevelopment.com). In **long-lived branches** (one model is called GitFlow), work collects for weeks on branches such as `develop` and `release/1.4` before it reaches main. Short branches mean small diffs, small reviews and few conflicts (two branches that changed the same lines); long ones mean a painful merge at the end. For a dbt project there is one more reason to keep them short: the longer a branch lives, the further production moves away from what the branch was compared with. Orbit uses short branches off main, one per change.

### 2. CI, CD and environments

**Continuous integration (CI)** is checking every proposed change automatically, as soon as it is offered, before it joins main ('The eval harness and the gate' introduced the word). **Continuous delivery (CD)** goes one step further: in Martin Fowler's words, "you build software in such a way that the software can be released to production at any time". Every change on main has passed the checks and can be released by one command. **Continuous deployment** is the strict version: "every change goes through the pipeline and automatically gets put into production". The difference is a person: with delivery, someone decides when; with deployment, nobody does. Orbit does delivery: `release deploy` is one command a person runs after the merge, and from there the scheduler builds production every day by itself.

A **deployment** is the act of making production run a new version: copying the released code to where production reads it, and switching to it. An **environment** is a separate place where the same code runs: dbt's docs say environments let engineers "develop and test code without impacting the users". Our three, as three **targets** of [`warehouse/profiles.yml`](../../warehouse/profiles.yml) (a target is one named set of connection settings):

| Environment | Target | Schemas | Who builds into it |
|---|---|---|---|
| **dev**: your own work | `dev` (the default) | `analytics`, or with `ORBIT_DBT_SCHEMA=dev`: `dev`, `dev_staging`, `dev_intermediate`, `dev_snapshots` | you, by hand, while you work |
| **CI**: one check of one change | `ci` | `ci_<commit>_<number>` and its `_staging`, `_intermediate`, `_snapshots` siblings, dropped after the check | `scripts/ci.sh` |
| **prod**: what people read | `prod` | `analytics`, `analytics_staging`, `analytics_intermediate`, `analytics_snapshots` | only the release step, the Airflow DAG `warehouse` |

All three live in the same database. The dbt profile reads the schema from the environment variables `ORBIT_DBT_SCHEMA` and `ORBIT_CI_SCHEMA`; without them `dev` still builds into `analytics`, as on the earlier pages. A team gives every person a dev schema of their own; on our one-person server, the rule that matters is that from now on **production is built only by the release step**, and a check never writes into it.

**Why schemas and not a copy of the database.** A copy sounds safer, and PostgreSQL makes one fast: `CREATE DATABASE orbit_174_ci TEMPLATE orbit_174` copied our 325 MB database in 1.11 s (median of 3, from 1.10 to 1.41 s). But two facts ruled it out:

1. PostgreSQL copies only a database nobody is connected to. With one session open on it (a `pg_sleep` in another terminal), the copy waited 5.16 s and failed: `source database "orbit_174" is being accessed by other users`. On a server where Airflow's tasks, the console and the assistant are connected to `orbit` all day, CI would fail at random.
2. A query in one database cannot read another. Slim CI reads the unchanged tables from production (section 4); from the copy, dbt stopped with `cross-database references are not implemented: "orbit_174.analytics_staging.stg_shop__sellers"`.

A full build into a copy works, but it rebuilds everything. Throwaway schemas in the same database have neither problem, and dropping them is one statement per schema. (dbt's hosted service, dbt Cloud, now called the dbt platform, does the same: its CI builds each pull request into a schema named `dbt_cloud_pr_<job_id>_<pr_id>` and "deletes the temporary schema ... when you close or merge the pull request". Warehouses such as Snowflake add **zero-copy clones**, copies that share the stored data until one side changes.)

### 3. What Orbit's CI checks: `scripts/ci.sh`

[`scripts/ci.sh`](../../scripts/ci.sh) is the one script a change must pass. It starts from the gate of 'The eval harness and the gate' and adds the data platform. It runs the cheap checks first, so that a typo fails in a second and not after five minutes, and stops at the first failure with that step's exit status:

| Step | What it catches | Needs | Time on our server |
|---|---|---|---|
| 0. list the change | which files differ from where the branch left main, committed or not | git | — |
| 1. ruff | style and simple bugs (an unused name, a wrong comparison) in all Python | nothing | 0.2 s |
| 2. unit tests | broken code; all of `tests/` | the database (its tests skip without it, so CI checks it first) | 322.7 s for 3,295 tests |
| 3. DAG files | a DAG file that does not import: Airflow would drop the DAG without a word | Airflow installed | 2.0 s |
| 4. `dbt parse` | a wrong `ref`, a broken YAML file, a Jinja mistake | nothing (parse never connects) | 4.5 s |
| 5. `dbt build`, slim | everything dbt checks (unit tests, contracts, data tests, the reconciliation) on the models the change touches and those built from them | the database | 2.7 s for no change, 4.2 s for one mart |
| 6. the slow checks this change needs | the late-delivery model's check; the exam of the assistant | see below | 35.7 s for the model's check here |
| 7. record the pass | writes `data/ci/passed/<commit>.json` when nothing is uncommitted | — | — |

The whole run on our branch took 368.2 s, of which 322.7 s were the unit tests. (For the practice, `ORBIT_CI_TESTS=tests/test_release.py` runs one test file, 22 s.)

**When the model server is needed, and when not.** `python -m orbit.pipelines.release gates` reads the list of changed files and decides:

- A change to the late-delivery model (`src/orbit/models/`, `tests/test_delivery_*`) runs `scripts/check_model.sh`: the database, **no model server**. ('Tests for machine learning code' measured 10 to 15 s; it took 35.7 s here while the server was busy.)
- A change to the assistant (`src/orbit/llm/`, `retrieval/`, `serving/`, `evals/`, the folder `evals/`) runs the gate, `scripts/eval_gate.sh --quick`: **the model server must answer**, or CI ends with 2 ("cannot run"). `ORBIT_CI_SKIP_EXAM=1` skips it on purpose; the skip is printed, and the commit is not recorded as passed.
- A change of the libraries (`pyproject.toml`, `uv.lock`) can change anything: both.
- A change to `warehouse/` needs no rule: dbt itself compares the project with production (section 4). A change to the DAGs only needs steps 1 to 3.

**Why a record of the pass.** `release deploy` releases only a commit that has `data/ci/passed/<commit>.json`. The record is written only when the working tree is clean: a pass on files that are not committed says nothing about the commit that will be released.

### 4. Slim CI: build only what changed, read the rest from production

Building the whole project for every change wastes time on a big project: a change to one mart of 500 rebuilds 499 that did not change. dbt has two features for this, which together it calls **slim CI**:

- **State** (`--state <folder>`): the **manifest** (`target/manifest.json`, dbt's description of every model, test and arrow, written by every dbt command) of another run, here production's. With it, the selector **`state:modified`** picks the nodes (dbt's word for each thing it runs: a model, a test, a snapshot) whose definition differs from that manifest: the SQL text, the settings, the contract, a macro they use. **`state:modified+`** adds everything built from them.
- **Deferral** (`--defer`): when a selected model reads (`ref`) a model that is not selected, dbt resolves the name "using the state manifest instead", that is, production's table, "but only if" it does not exist in the CI schema (dbt's docs). So the change is built, and everything around it is read from production.

**Where production's manifest comes from.** The release step writes it. After the DAG `warehouse` built production successfully, its second task copies that build's manifest to `data/warehouse/prod-manifest/manifest.json` (under a temporary name, then renamed, so a check never reads half a file). A failed build leaves the old one, so the state always describes tables that exist. `scripts/ci.sh` passes that folder as `--state`. dbt's docs warn not to use the same folder for `--state` and `--target-path`, or the run overwrites the manifest it compares with; our CI writes its own files into a temporary folder.

**What it selected and saved.** `python -m orbit.pipelines.release measure` builds a copy of the project with one change (the branch) into fresh throwaway schemas, whole and slim in turns, and drops the schemas after each run:

| The change | Nodes built, slim | Slim, start to finish | Full CI build, same rounds | dbt's own time, slim against full |
|---|---|---|---|---|
| none | 0 ("does not match any enabled nodes") | 2.7 s (in `ci.sh`) | — | — |
| `dim_seller`: city names with capitals (`initcap(city)`) | 4: the model, its state test, the relationships test, the reconciliation | **5.70 s** (5.59 to 5.85, 7 runs) | 11.20 s (10.88 to 11.40), 40 nodes | 0.90 s against 6.48 s |
| `fact_order_items`: one comment line | 9: the model and its 8 tests | 8.12 s (7.99 to 8.23, 5 runs) | 11.17 s | 3.23 s against 6.41 s |
| `stg_shop__orders`, the root of the orders | 26: 8 models, 16 tests, 1 unit test, the snapshot | 10.09 s (9.86 to 10.19, 5 runs) | 11.31 s | 5.10 s against 6.53 s |

Three lessons. A change near the leaves of the graph saves the most: 4 nodes instead of 40, and dbt's own work fell from 6.48 s to 0.90 s. A change at the root saves little, because almost everything is built from it (26 of 40 nodes). And on our small star, about 4.8 s of every run is dbt starting up ('dbt: SQL as code' measured the same cost), so 0.90 s of work still takes 5.70 s; on a warehouse where the full build takes an hour, the same selection saves most of the hour.

**Deferral, seen in the SQL.** In the `dim_seller` run, dbt compiled the reconciliation like this (counted from `target/compiled/`): `"ci_test_1"."dim_seller"` once, the changed table, from the CI schema; `"analytics"."fact_order_items"` four times, `"analytics"."dim_customer"` and `"analytics"."dim_product"` once each, from production; and `dim_seller` itself reads `"analytics_staging"."stg_shop__sellers"`, production's staging view. **Without `--defer`**, the same selection failed at once: `relation "ci_nodefer_1_staging.stg_shop__sellers" does not exist`, `ERROR=1 SKIP=3`. Slim CI needs both halves.

**What `state:modified` sees and what it misses.** Measured and from dbt's page of caveats:

- **Any change of a model's text counts**, even a comment: the comment line in `fact_order_items` selected 9 nodes. A change to a macro marks every model that uses it.
- **Tags and descriptions do not count** (dbt: they "don't count as modifications"), and a model that reads a `var` or `env_var` whose value changed is not selected: dbt "is unable to identify that lineage".
- **The CI schema itself is not a change.** Our CI builds into `ci_...` and production is `analytics`, and with no change dbt selected nothing.
- **A breaking change of a contract is only a warning.** Removing `zip_code_prefix` from `dim_seller` and from its contract printed `[WARNING]: Breaking change to contracted, unversioned model dim_seller ... Columns were removed: zip_code_prefix`, then built the table, passed all 4 nodes and ended with exit status 0. Every report that reads `zip_code_prefix` would break after release, and CI said green. dbt can turn that one warning into an error: `--warn-error-options '{"error": ["UnversionedBreakingChange"]}'`, and then it stopped with `Compilation Error` and exit status 2, before building anything. `scripts/ci.sh` passes that option. (A versioned model, 'Tests, contracts and snapshots in dbt', gets an error without it: the old version stays for its readers.)

### 5. A broken change, caught before release

On a branch, a well-meant line was added to `dim_seller.sql`: `where city <> 'sao paulo'` ("drop the test sellers", it said). It removes 694 real sellers. `scripts/ci.sh` built the change into its schemas and stopped:

```
3 of 4 FAIL 27983 relationships_fact_order_items_seller_id__seller_id__ref_dim_seller_  [FAIL 27983 in 0.48s]
4 of 4 FAIL 1 star_reconciles_with_the_shop .................................... [FAIL 1 in 0.75s]
Done. PASS=2 WARN=0 ERROR=2 SKIP=0 NO-OP=0 REUSED=0 TOTAL=4
--- ci: dbt build, slim, into ci_f5be158_989629 FAILED (exit status 1)
dropped 1 schemas: ci_f5be158_989629
```

27,983 fact rows pointed to a seller that the new table no longer had, and the reconciliation found one pair that disagreed (sellers). Production's `analytics.dim_seller` still had its 3,095 rows: the wrong table was built where nobody reads, and the throwaway schema was dropped by the cleanup that runs however the script ends. Compare 'Tests, contracts and snapshots in dbt', where the same kind of test ran **after** the wrong table had replaced the right one. A data test in CI protects readers; the same test in production only reports.

### 6. The release step, and deployment

**Production builds from a released copy.** `python -m orbit.pipelines.release deploy` takes a commit (main by default) that has a CI record, writes its `warehouse/` folder exactly as committed with `git archive` (git's command that writes the files of one commit, without the history) into `data/warehouse/releases/<commit>/`, and points the link `data/warehouse/current` at it (a **symlink**, a file that points to a folder; it is replaced in one step, so a build sees the old release or the new one, never none). The edits you make in `warehouse/` on a branch cannot reach production: production does not read that folder. Every earlier release stays on disk, so going back is one more switch of the link ('A bad deploy: undo wrong data' uses that).

**The DAG `warehouse`.** [`pipelines/dags/warehouse.py`](../../pipelines/dags/warehouse.py) has two tasks and one arrow:

```
dbt_build  >>  publish_state
```

`dbt_build` is a **BashOperator** (Airflow's task that runs a shell command and fails when it ends with an exit status other than 0) running `python -m orbit.pipelines.release build`: `dbt build --target prod` of the current release, with the data tests and the snapshot, without the unit tests (CI ran them). `publish_state` keeps that build's manifest for slim CI; it runs only when the build succeeded (the trigger rule `all_success`). This page started it every day at 04:00 on the shop's clock, two hours after the nightly load starts. A fixed time is a guess, and 'Passing data and waiting for events' replaced it: the DAG now starts when the nightly load has finished the day (its `report` task succeeded, and Airflow recorded an event of the day's orders, an "asset event"), about a second later. One retry after 10 minutes covers a database that was restarting, while a failed data test fails again and a person is told (the alerts of 'Retries, alerts and limits'). One run with `dags test` took 14.66 s; dbt's build in it passed 38 nodes (the 40 of CI without the 2 unit tests).

Why a DAG of its own, and not a seventh task of `nightly`: a failed dbt test does not mark the night's load as failed, the build can be run again alone, and the two have different owners.

**Deploying DAG files, and their versions.** Our `pipelines/airflow.sh` points Airflow at `pipelines/dags/` of the project folder, and the dag-processor reads it every 30 seconds. So a merge into main on the server deploys a DAG file within half a minute, and so does switching that folder to a branch: for DAG files, our one server has no released copy yet. Airflow 3 has the tool for it. A **DAG bundle** is "a collection of one or more Dag files along with their associated files", and a `GitDagBundle` lets Airflow "fetch Dags directly from a repository", for example from main only. It also gives **versions**: "each Dag run records the Git commit it was created with, allowing reruns to use the exact same code", and since Airflow 3.0 "a DAG will run through to completion based on the version at start". The local folder we use (`LocalDagBundle`) does "not support versioning of the bundle": Airflow 3 still records a `dag_version_id` for each run (our `dags test` printed one) and shows past structures, but tasks run the code on disk. In a team, the DAG files are released like the dbt project: a Git bundle on main, or a container image built from a commit that passed CI. Whichever way, CI checks that every DAG file imports (step 3), which Airflow's docs call the loader test: it "ensures your Dag does not contain any uninstalled dependency".

### 7. The same routine on GitHub

A hosted CI service runs the checks on its servers when a pull request is opened. On GitHub that is a **workflow file** in `.github/workflows/`. We **did not create one**: it would start running the moment the project is pushed, and our checks need the database and, for the exam, our graphics cards. It would look like this:

```yaml
# .github/workflows/ci.yml: NOT in the repository, shown only.
name: ci
on:
  pull_request:
    branches: [main] # every pull request into main
jobs:
  checks:
    runs-on: [self-hosted, orbit] # our own server: the database and the GPUs are there
    steps:
      - uses: actions/checkout@v6
        with:
          fetch-depth: 0 # the whole history: ci.sh compares with main
      - run: uv sync --frozen
      - run: scripts/ci.sh
        env:
          ORBIT_CI_BASE: origin/main
          POSTGRES_PASSWORD: ${{ secrets.POSTGRES_PASSWORD }}
```

`on: pull_request` says when it runs; `runs-on` says on which machine (a **self-hosted runner**, a program on our server that runs GitHub's jobs, 'The eval harness and the gate'); each step runs a command (`run`) or a ready-made action (`uses`); the password comes from GitHub's secrets, never from the file. Two settings of the repository make it a lock and not a suggestion. **Branch protection** on main with "Require status checks before merging" ("all required status checks must pass before collaborators can merge") and "Require pull request reviews before merging" (a number of approving reviews). And an **environment** `production` for the release job, with required reviewers: "a job that references an environment must follow any protection rules for the environment before running". A second workflow `on: push` to main would then run `scripts/ci.sh` on the merged commit (a merge makes a new commit, which needs its own record) and `release deploy "$GITHUB_SHA"` in that environment. Until there is a team, the same order runs by hand on our server.

### Key terms

| Term | Meaning |
|---|---|
| **Git branch** | A name that points at a commit and moves forward with each commit made on it; work on it leaves main untouched |
| **Merge** | Bringing the commits of one branch into another (`git merge change/x` on main) |
| **Pull request** | A page on the shared server that asks to merge a branch into main and shows its diff for review |
| **Trunk-based development** | Everyone works on short branches off one main branch (the trunk) and merges within a day or two |
| **Continuous integration (CI)** | Checking every proposed change automatically, as soon as it is offered, before it joins main |
| **Continuous delivery (CD)** | Every change on main has passed the checks and can be released at any time by one command; a person decides when |
| **Continuous deployment** | Every change that passes the checks goes into production automatically, without a person |
| **Deployment** | Making production run a new version: copying the released code to where production reads it, and switching to it |
| **Environment** | A separate place where the same code runs: dev, CI, prod; for us, a dbt target with its own schemas |
| **Target (dbt)** | One named set of connection settings in `profiles.yml`; `--target ci` picks it |
| **Manifest** | `target/manifest.json`: dbt's description of every model, test and arrow of a project, written by every dbt command |
| **State (dbt)** | A manifest kept from another run, given with `--state` so that dbt can compare the project with it |
| **state:modified+** | dbt's selector for the nodes that differ from the state, and everything built from them |
| **Deferral** | `--defer`: a model that is not selected is read from the state's environment (production) instead of being built |
| **Slim CI** | Building only what a change modified and its descendants, deferring the rest to production |
| **Breaking change** | A change that breaks a table's readers: a column removed or given another type; dbt only warns for an unversioned contracted model unless told otherwise |
| **Release** | The version of the code that production runs; ours is a copy of `warehouse/` of one commit that passed CI |
| **DAG bundle** | Airflow 3's source of DAG files: a local folder, or a Git repository that records the commit each run used |
| **Branch protection** | A setting of a repository: main accepts a merge only when required checks pass and reviewers approved |

### Common mistakes

- **Building into production to try a change.** That is what emptied Priya's report. Build into your own schema (`ORBIT_DBT_SCHEMA=dev`) or let CI build into a throwaway one.
- **Deferring without the state of production.** A manifest from your laptop's last run describes your dev tables, not production; the comparison and the deferred reads are then both wrong. Keep the manifest of the last successful production build, and nothing else.
- **Publishing the state after a failed build.** The manifest would describe tables that were never made.
- **Using the state folder as the target path.** dbt overwrites the manifest it compares with.
- **Trusting a green slim run with a removed column.** dbt warns and goes on; add `--warn-error-options '{"error": ["UnversionedBreakingChange"]}'`.
- **Believing `state:modified` sees everything.** A changed `var` or environment variable, or a change in the source data, selects nothing. Run the full build nightly in production, as our DAG does.
- **A database copy for CI on a busy database.** The copy fails when anyone is connected, and a copy cannot read production for deferral.
- **Forgetting the cleanup when a check fails.** `trap cleanup EXIT` drops the schemas however the script ends; without it, a failed run leaves them.
- **Recording a pass for a dirty working tree.** The record must describe the files the commit will release.
- **Long-lived branches.** The diff grows, the review gets shallow, and production moves away from what the branch was compared with.
- **A hosted workflow file nobody asked for.** It runs on every push, and ours needs the database and the graphics cards.

### Read more

- dbt docs, [*Defer*](https://docs.getdbt.com/reference/node-selection/defer), [*Node selector methods*](https://docs.getdbt.com/reference/node-selection/methods) (the `state:` method) and [*Caveats to state comparison*](https://docs.getdbt.com/reference/node-selection/state-comparison-caveats).
- dbt docs, [*Best practice workflows*](https://docs.getdbt.com/best-practices/best-practice-workflows): "Run only modified models to test changes ("slim CI")".
- dbt docs, [*Model contracts*](https://docs.getdbt.com/docs/mesh/govern/model-contracts) (breaking changes), [*About environments*](https://docs.getdbt.com/docs/environments-in-dbt) and [*Continuous integration in dbt*](https://docs.getdbt.com/docs/deploy/continuous-integration) (the schema per pull request).
- Airflow docs, [*Dag bundles*](https://airflow.apache.org/docs/apache-airflow/stable/administration-and-deployment/dag-bundles.html), and the post [*Apache Airflow 3 is Generally Available!*](https://airflow.apache.org/blog/airflow-three-point-oh-is-here/) (DAG versioning).
- Martin Fowler, [*Continuous Delivery*](https://martinfowler.com/bliki/ContinuousDelivery.html), and [trunkbaseddevelopment.com](https://trunkbaseddevelopment.com/).
- GitHub docs, [*Workflow syntax*](https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax), [*About protected branches*](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-protected-branches/about-protected-branches) and [*Managing environments for deployment*](https://docs.github.com/en/actions/how-tos/deploy/configure-and-manage-deployments/manage-environments).
- The paper of this phase: Maxime Beauchemin, *Functional Data Engineering: a modern paradigm for batch data processing* (2018), an essay on pipelines that can always be run again. A release that never changes once written, and a production build that rebuilds its tables from it, are the same idea applied to code.

## Practice

Everything runs in one **terminal** (the text window where you type commands), in the project folder: `cd ~/orbit`. No graphics card and no network are needed; the database container must be running, and Airflow must have been set up once ('Airflow: the first DAG'). Start on main with nothing uncommitted (`git status` says "nothing to commit"). This practice creates the git branch `change/seller-city` (deleted in step 6), the folders `data/warehouse/` (releases, the link `current`, production's manifest) and `data/ci/` (records of passed checks), rebuilds dbt's production schemas `analytics*` with the same tables, and creates and drops schemas named `ci_...`. It never changes the shop's tables in `public`. To undo the folders at the end:

```bash
rm -rf data/warehouse data/ci
```

### 1. Read the script and the targets (1 min)

Open [`scripts/ci.sh`](../../scripts/ci.sh) (the checks of section 3, each step commented) and the end of [`warehouse/profiles.yml`](../../warehouse/profiles.yml) (the three **targets**, dbt's named connection settings: `dev`, `ci`, `prod`). Then ask which slow checks two lists of changed files would need:

```bash
uv run python -m orbit.pipelines.release gates warehouse/models/marts/dim_seller.sql pipelines/dags/warehouse.py
uv run python -m orbit.pipelines.release gates src/orbit/models/x.py
uv run python -m orbit.pipelines.release gates src/orbit/retrieval/search.py
```

An empty line (dbt and the DAG check cover it), then `model` (the database, no model server), then `exam` (the model server must run).

### 2. Run CI on main, then release (3 min)

**CI** (continuous integration) is the automatic check of a change. Run it on main as it is. `ORBIT_CI_TESTS` narrows the unit tests to one file for the practice (all of `tests/` took 322.7 s on our server):

```bash
ORBIT_CI_TESTS=tests/test_release.py scripts/ci.sh; echo "exit status: $?"
```

There is no production manifest yet, so dbt builds the whole project into `ci_<commit>_<number>` (`no production manifest ... building everything`, 40 nodes), drops it, and, because nothing is uncommitted, writes `data/ci/passed/<commit>.json`. Now release that commit and build production from it with the DAG of this page (`dags test` runs one run here and now, without the scheduler):

```bash
uv run python -m orbit.pipelines.release deploy HEAD
ls -l data/warehouse/
pipelines/airflow.sh dags test warehouse
uv run python -m orbit.pipelines.release status
```

`deploy` refuses a commit without a record of a pass. `current` now points at `releases/<commit>`. In the DAG's log: `release: dbt build --target prod of <commit>`, `Done. PASS=38`, then `production state: .../data/warehouse/prod-manifest/manifest.json`, and the run's state `success` (14.66 s on our server).

### 3. A change on a branch: slim CI (2 min)

A **branch** is your own line of commits. Create one, make the city names start with capitals, and run CI. **Slim CI** builds only what changed, and **deferral** reads everything else from production:

```bash
git switch -c change/seller-city
sed -i 's/^    city,$/    initcap(city) as city,   -- "sao paulo" -> "Sao Paulo"/' warehouse/models/marts/dim_seller.sql
git diff
ORBIT_CI_TESTS=tests/test_release.py scripts/ci.sh; echo "exit status: $?"
```

What we got (shortened):

```
--- ci: dbt build, slim, into ci_f5be158_991685
Done. PASS=4 WARN=0 ERROR=0 SKIP=0 NO-OP=0 REUSED=0 TOTAL=4
--- ci: dbt build, slim, into ci_f5be158_991685 passed in 4.2 s
...
ci: not recorded as passed (uncommitted changes or a skipped check): commit, run again
dropped 1 schemas: ci_f5be158_991685
```

Our branch also changed the libraries, so its CI ran the model's check too (36.1 s); yours changed only a model and prints `no change to the late-delivery model or the assistant: no slow checks`. Four nodes: `dim_seller` and the three tests that read it. `ci.sh` deletes its folder of compiled SQL, so to see the deferral run the same slim build by hand, into a schema and a folder of your own (`--target-path`), look for the schema names in the reconciliation's SQL, and drop the schemas:

```bash
ORBIT_CI_SCHEMA=ci_look_1 uv run dbt build --target ci --project-dir warehouse --profiles-dir warehouse --select state:modified+ --defer --state data/warehouse/prod-manifest --target-path /tmp/orbit-174-look --quiet
grep -o '"analytics[a-z_]*"\."[a-z_]*"\|"ci_look_1"\."[a-z_]*"' /tmp/orbit-174-look/compiled/orbit_warehouse/tests/star_reconciles_with_the_shop.sql | sort | uniq -c
uv run python -m orbit.pipelines.release drop-ci ci_look_1
```

```
      1 "analytics"."dim_customer"
      1 "analytics"."dim_product"
      4 "analytics"."fact_order_items"
      1 "ci_look_1"."dim_seller"
dropped 1 schemas: ci_look_1
```

The changed table comes from the CI schema; the three tables the change did not touch come from production.

### 4. A mistake, stopped before release (2 min)

Replace the change with a bad one: a filter that was meant for test sellers and removes 694 real ones:

```bash
git restore warehouse/models/marts/dim_seller.sql
sed -i "s/^from {{ ref('stg_shop__sellers') }}$/&\nwhere city <> 'sao paulo'/" warehouse/models/marts/dim_seller.sql
ORBIT_CI_TESTS=tests/test_release.py scripts/ci.sh; echo "exit status: $?"
docker exec orbit-postgres psql -U orbit -d orbit -c "SELECT count(*) FROM analytics.dim_seller"
```

(`&` in the replacement of `sed` stands for the matched line, so the filter goes under it.) CI stops: `FAIL 27983` for the relationships test on `seller_id`, `FAIL 1` for the reconciliation, `exit status: 1`, and the schemas are dropped. Production still has **3,095** sellers.

### 5. A removed column: the warning that CI turns into an error (1 min)

Now remove a column that reports read, from the model and from its contract (the second `sed` deletes the three lines of `zip_code_prefix` below `dim_seller` in `_marts.yml`):

```bash
git restore warehouse/models/marts/dim_seller.sql
sed -i '/^    zip_code_prefix,$/d' warehouse/models/marts/dim_seller.sql
sed -i '/- name: dim_seller$/,/- name: dim_date$/{/- name: zip_code_prefix$/,+2d}' warehouse/models/marts/_marts.yml
git diff --stat
ORBIT_CI_SCHEMA=ci_look_2 uv run dbt build --target ci --project-dir warehouse --profiles-dir warehouse --select state:modified+ --defer --state data/warehouse/prod-manifest --target-path /tmp/orbit-174-look; echo "exit status: $?"
ORBIT_CI_TESTS=tests/test_release.py scripts/ci.sh; echo "exit status: $?"
uv run python -m orbit.pipelines.release drop-ci ci_look_2
```

The plain dbt build prints `[WARNING]: Breaking change to contracted, unversioned model dim_seller ... Columns were removed: zip_code_prefix`, builds, passes 4 nodes and ends with `exit status: 0`. `ci.sh` stops at the slim build with `Compilation Error` and status 2: it passes `--warn-error-options '{"error": ["UnversionedBreakingChange"]}'`. The last command drops the schemas the plain build left (ci.sh drops its own).

### 6. Back to main, and the tests (1 min)

Throw the branch away (it was practice; a real change would be committed, reviewed, merged into main, checked again on main and deployed), then run the tests of this page:

```bash
git restore warehouse/
git switch main
git branch -D change/seller-city
rm -rf /tmp/orbit-174-look
uv run pytest -q tests/test_release.py tests/test_airflow_warehouse_dag.py
```

```
37 passed
```

The tests need no database: the slim selection (one mart changed selects it and its three tests; no change selects nothing; a removed contracted column fails only with the option) is checked with `dbt ls`, which never connects; deploy is checked on a small git repository made in a temporary folder (only a commit with a record, the commit's files and not the edited ones, `current` switched, old releases kept); the DAG file is read with Airflow's DagBag.

### What you built

- [`scripts/ci.sh`](../../scripts/ci.sh): Orbit's CI, from ruff to the gate, with slim dbt builds into throwaway schemas and the record of a pass
- [`src/orbit/pipelines/release.py`](../../src/orbit/pipelines/release.py): `gates`, `ci-schema`, `drop-ci`, `check-dags`, `record-pass`, `deploy`, `build`, `publish-state`, `status`, `measure`
- [`pipelines/dags/warehouse.py`](../../pipelines/dags/warehouse.py): the release step, DAG `warehouse` (`dbt_build >> publish_state`; 04:00 on the shop's clock on this page, and since 'Passing data and waiting for events' it starts when the nightly load's day is ready)
- [`warehouse/profiles.yml`](../../warehouse/profiles.yml): the targets `ci` and `prod`, and `ORBIT_DBT_SCHEMA` for `dev`
- [`tests/test_release.py`](../../tests/test_release.py) (29 tests) and [`tests/test_airflow_warehouse_dag.py`](../../tests/test_airflow_warehouse_dag.py) (8 tests)

**For the assistant:** public names after this iteration. dbt targets `dev` (schema `env_var('ORBIT_DBT_SCHEMA', 'analytics')`), `ci` (schema `env_var('ORBIT_CI_SCHEMA', 'ci')`), `prod` (schema `analytics`). `scripts/ci.sh [--full]`: settings ORBIT_CI_BASE (main), ORBIT_CI_TESTS (tests/), ORBIT_CI_SKIP_EXAM, ORBIT_DATA; exit 0/1/2. `orbit.pipelines.release`: `GATES`, `EVERYTHING`, `gates_for(paths)`, `CI_SCHEMA`, `ci_schema(commit, number)`, `drop_ci_schemas(conn, schema)`, `check_dags(folder)`, `record_pass(data, commit, summary)`, `has_passed(data, commit)`, `deploy(data, ref, working_tree, skip_ci_check, project)`, `switch_current(data, release)`, `PROD_ARGS`, `prod_build_command(release)`, `build(data)`, `publish_state(data)`, `BREAKING_CHANGE_IS_AN_ERROR`, `ci_build_command(project, target_path, state)`, `run_results(target_path)`, `measure(project, runs, data)`; paths `data/warehouse/releases/<id>/`, `data/warehouse/current`, `data/warehouse/prod-manifest/manifest.json` (+ `release.json`), `data/ci/passed/<commit>.json`. DAG `warehouse` (tasks `dbt_build`, `publish_state`, BashOperator, CronTriggerTimetable "0 4 * * *" America/Sao_Paulo on this page, AssetTriggeredTimetable(LAKE_ORDERS, batch_asset_events=True) since 'Passing data and waiting for events', retries 1 after 10 min, OnCallNotifier on failure).

## Quiz after

These questions are about what you built and saw. Write your answer on the **Your answer** line under each question. Answer all 10 first, and only then check them in [Answers: quiz after](#answers-quiz-after) at the end of this page.

Reminder: **CI** checks every proposed change automatically; **slim CI** builds only what a change modified and what is built from it (`state:modified+`); **deferral** (`--defer`) reads the models that were not built from production; the **state** is production's manifest, dbt's description of the project as production last built it.

**1.** The change to `dim_seller` (city names with capitals) was built by slim CI and by a full CI build, in turns. What did each build?

- A. Both built 40 nodes; slim was faster because of a cache
- B. Slim built only the model, 1 node
- C. Slim built 4 nodes (the model and the three tests that read it) in 5.70 s from start to finish; the full build 40 nodes in 11.20 s
- D. Slim built 17 models without their tests

**Your answer:**

**2.** A change to `stg_shop__orders` saved little: 10.09 s slim against 11.31 s full. Why?

- A. dbt cached nothing for staging views
- B. Almost everything is built from that model (26 of 40 nodes, the fact table among them), and dbt's start-up of about 4.8 s is paid on every run anyway
- C. Slim CI does not work on staging models
- D. The snapshot was rebuilt twice

**Your answer:**

**3.** In the slim build of `dim_seller`, which tables did the reconciliation test read?

- A. Only tables of the CI schema, which dbt copied from production first
- B. Only production's tables, so the change was never tested
- C. The changed `dim_seller` from the CI schema, and the unchanged `fact_order_items`, `dim_customer` and `dim_product` from `analytics`: deferral resolves a model that is not selected to production's table
- D. The shop's tables only

**Your answer:**

**4.** What happened when the same selection ran without `--defer`?

- A. It built every parent first, then the change
- B. It read the parents from `analytics` anyway
- C. It passed, but slower
- D. It failed at once: `relation "ci_nodefer_1_staging.stg_shop__sellers" does not exist`, because the CI schemas held nothing the change could read

**Your answer:**

**5.** `zip_code_prefix` was removed from `dim_seller` and from its contract. What did a plain slim build do, and what does `scripts/ci.sh` do?

- A. Both stopped with an error, because contracts forbid removing columns
- B. Both passed: dbt does not compare contracts with production
- C. The plain build failed on the data tests
- D. The plain build printed a warning ("Breaking change to contracted, unversioned model"), passed all 4 nodes and ended with 0; `ci.sh` passes `--warn-error-options '{"error": ["UnversionedBreakingChange"]}'`, so the same change stops with a compilation error and status 2

**Your answer:**

**6.** Why does CI build into throwaway schemas inside the same database instead of a copy of the database (`CREATE DATABASE ... TEMPLATE`)?

- A. A copy fails when anyone is connected to the source (`being accessed by other users`, after waiting 5.16 s), and a query in the copy cannot read production for deferral (`cross-database references are not implemented`)
- B. Copying took ten minutes
- C. PostgreSQL has no command to copy a database
- D. Schemas are encrypted and databases are not

**Your answer:**

**7.** Where does production's manifest come from, and when is it replaced?

- A. From the last CI run of any branch
- B. From the second task of the DAG `warehouse`, `publish_state`, which copies the manifest of the production build to `data/warehouse/prod-manifest/` only after that build succeeded
- C. From `warehouse/target/` of whoever ran dbt last
- D. It is written by hand once a month

**Your answer:**

**8.** Why does production build from `data/warehouse/current` and not from `warehouse/`?

- A. Because Airflow cannot read the project folder
- B. Because `current` is faster to read
- C. Because dbt needs a symlink
- D. Because `deploy` copied there the files of one commit that passed CI, with `git archive`; edits on a branch in `warehouse/` cannot reach production, and going back is one switch of the link to an older release

**Your answer:**

**9.** Which change makes `scripts/ci.sh` need the model server?

- A. A change to `warehouse/models/marts/dim_seller.sql`
- B. A change to `src/orbit/retrieval/` (the assistant): it runs the gate, `scripts/eval_gate.sh --quick`, whose exam needs the model server; a change to the late-delivery model runs only `scripts/check_model.sh`, which needs the database and no model server
- C. A change to `pipelines/dags/warehouse.py`
- D. Every change

**Your answer:**

**10.** A comment line was added to `fact_order_items.sql` and nothing else. What did slim CI select?

- A. 9 nodes: the model and its 8 tests, because any change of a model's text counts as modified, even a comment
- B. Nothing: comments are ignored
- C. Only the 8 tests
- D. The whole project, because the fact table is the biggest

**Your answer:**

**Done?** Check yourself in [Answers: quiz after](#answers-quiz-after).

## Interview questions

After this iteration you can answer these. Pick two, say your answer out loud in under 2 minutes, then compare with the [model answers](#answers-interview-questions) at the end of this page.

A few words appear in almost every question:

- **CI and CD:** continuous integration checks every proposed change automatically before it joins the main code; continuous delivery keeps every change on main ready to be released by one command.
- **dbt, slim CI, deferral:** dbt builds tables from SQL files; slim CI builds only what a change touched and what depends on it, and deferral reads everything else from production.
- **DAG:** a set of tasks with arrows, run by a scheduler such as Airflow.

**1. What does CI/CD look like for data pipelines?**

*Think of the four stations, what runs on every change and in which order, where the change is built, and what the release does.*

**2. How do you deploy DAGs, and how do you handle their versions?**

*Think of how files reach Airflow, the loader test in CI, and what Airflow 3 records for each run.*

**3. What git workflow do you use?**

*Think of short branches, pull requests, required checks and reviews, and why long branches hurt.*

**4. What does CI/CD look like for machine learning code and data?**

*Think of what needs no data, what needs the database, what needs the model server, and the gate.*

**5. What is slim CI in dbt, and when does it not help?**

*Think of state, `state:modified+`, deferral, the root of the graph, start-up cost, and what the comparison misses.*

**6. How do you make sure a check never touches production?**

*Think of environments as targets, throwaway schemas with a cleanup, and who may build production.*

### From the question banks

The folder [questions/](../../questions/) holds three lists of interview questions, with an estimate of how often each one is asked: **AI** (AI engineering), **DE** (data engineering) and **ML** (machine learning engineering). The number is the question's number in its list. This iteration prepares you for the questions below. Ask yourself each one. The last column says where on this page the answer is.

| Bank | Question | Where the answer is |
|---|---|---|
| DE 311 | CI/CD for data, and slim CI. | [Interview questions 1 and 5](#answers-interview-questions), [Theory, parts 2 to 5](#2-ci-cd-and-environments) |
| DE 318 | Deploying DAGs, and their versions. | [Interview question 2](#answers-interview-questions), [Theory, part 6](#6-the-release-step-and-deployment) |
| AI 447 | Git workflows. | [Interview question 3](#answers-interview-questions), [Theory, parts 1 and 7](#1-the-routine-branch-checks-review-release) |
| ML 407 | CI/CD and tests for machine learning code and data. | [Interview question 4](#answers-interview-questions), [Theory, part 3](#3-what-orbits-ci-checks-scriptscish) |

## Finish

1. Add a row for this iteration to the [progress table](../README.md#progress), with your two quiz scores and the date, for example:

```
| 174 | [CI/CD for data](phase-15-orchestration-dbt/174-ci-cd-for-data.md) | Build | 7/10 | 9/10 | 2027-09-23 |
```

2. Add what you measured to the [scoreboard](../../docs/scoreboard.md), with your own numbers from practice steps 2 to 4 (put the next free number in the first column):

```
| N | 174 · CI/CD for data | scripts/ci.sh (ruff, unit tests, DAG files, dbt parse, slim dbt build into throwaway ci_ schemas with --defer to production's manifest, the gate when needed); release step DAG warehouse | Slim CI, one mart changed (dim_seller): 4 nodes, 5.70 s (5.59-5.85, 7 runs), dbt 0.90 s; a filter that removed 694 sellers stopped in CI (FAIL 27983 + reconciliation), production untouched | Full CI build: 40 nodes, 11.20 s (10.88-11.40), dbt 6.48 s; root change (stg_shop__orders): 26 nodes, 10.09 s; whole ci.sh 368.2 s (unit tests 322.7 s) | `uv run python -m orbit.pipelines.release measure --project <branch copy of warehouse> --runs 7`; `scripts/ci.sh` |
```

3. Update the counts in the README (how many iterations you have finished, how ready you are for each interview, how far the next milestone is):

```bash
uv run python scripts/build_roadmap.py
```

4. Save a snapshot of your work in git (the project's history) and upload it. `git status` first: nothing under `data/` or `warehouse/target/` may be in the list (they are in `.gitignore`), and you must be back on main:

```bash
git status
git add -A
git commit -m "Iteration 174: CI/CD for data"
git push
```

## Answers

Open each part only after you have answered its questions.

### Answers: quiz before

**1. D.** Taught in 'Tests, contracts and snapshots in dbt', theory part 5. A unit test's rows are written in the YAML, so its result can change only when the code changes: that is exactly what CI checks. This page's production build leaves them out with that flag, and `scripts/ci.sh` runs them on every change that touches their model.
*Why not the others:* A: production is where they are least useful, since the rows never change. B: unit tests check logic that today's data may not show. C: they have nothing to do with a full refresh.

**2. D.** Taught in 'Tests, contracts and snapshots in dbt', theory part 2. The `+` after a name means "and everything built from it", and tests count. Slim CI on this page selected the same four nodes for a change to `dim_seller`, because `state:modified+` uses the same `+`.
*Why not the others:* A: that is a full build. B: the tests that depend on it come too. C: a `+` before the name would add the ancestors.

**3. A.** Taught in 'Tests, contracts and snapshots in dbt', theory part 8. Those lines make the checks weaker or break the readers. This page found one more such change that the checks let through: a removed contracted column only warns, unless CI turns the warning into an error.
*Why not the others:* B: comments do not change what runs. C: the contract compares columns in any order. D: a review judges the change, not the person.

**4. B.** Taught in 'dbt: SQL as code', theory part 3. `ref` writes the schema of the target in use. This page uses exactly that: the target `ci` with `ORBIT_CI_SCHEMA` builds the same files into `ci_...`, and `prod` into `analytics`.
*Why not the others:* A: the schema comes from the profile. C: a build always needs the database (only parse does not). D: Airflow runs dbt; it does not read models.

**5. A.** Taught in 'dbt: SQL as code', theory part 6. A fixed cost per run. On this page it is why a slim build of 0.90 s of work took 5.70 s from start to finish.
*Why not the others:* B: no lock was involved. C: docs are another command. D: there were no tests in that build yet.

**6. C.** Taught in 'Airflow: the first DAG', theory part 3. It is also why our DAG files are deployed by being in the folder: whatever is in `pipelines/dags/` is read within 30 seconds, and why CI checks that every file imports.
*Why not the others:* A: the api-server serves the web page and the API. B: the triggerer waits for events of deferred tasks. D: the executor runs tasks the scheduler hands it.

**7. A.** Taught in 'Retries, alerts and limits', theory part 8. Slots are counted over every DAG. The DAG `warehouse` of this page needs no pool: it runs one build at a time (`max_active_runs=1`) and does not touch the lake.
*Why not the others:* B: the metadata database is not copied by a pool. C: retries are a setting of a task. D: failed files go to the landing folder's `failed/`.

**8. B.** Taught in 'The eval harness and the gate', theory part 4. A ratchet only turns one way. The setting of this page that makes a removed column an error is a ratchet too: once on, it stays on.
*Why not the others:* A: rules never loosen by themselves. C: the gate runs on every change. D: a new baseline does not change the rules.

**9. C.** Taught in 'Tests for machine learning code', theory part 8. Cheap checks first is the same order `scripts/ci.sh` follows: ruff in 0.2 s, then tests, then dbt, then the slow checks only when the change needs them.
*Why not the others:* A: the exam is about the assistant, not the model. B: the check never starts a server. D: a hook can run anything.

**10. D.** Taught in 'Code review: find the bugs', theory part 1. A reviewer who waits for perfect blocks the team; one who skims lets bugs through. CI takes the checks a machine can do off the reviewer's desk, so the review can be about what only a person can judge.
*Why not the others:* A: nothing is perfect, and waiting for it stops all work. B: green tests are not a review. C: seniority is not a reason.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress).

Now go back up and read the [theory](#theory).

### Answers: quiz after

**1. C.** Theory part 4 and practice step 3. `state:modified+` selected the changed model and everything built from it, here three tests and no model. dbt's own work fell from 6.48 s to 0.90 s; most of the 5.70 s is dbt starting.
*Why not the others:* A: slim built 4, not 40. B: its tests came with it. D: that would be most of a full build.

**2. B.** Theory part 4. The more of the graph hangs below a change, the more slim CI must build. On a large warehouse even a root change saves the tables that do not depend on it, but on our star the start-up dominates.
*Why not the others:* A: dbt has no such cache. C: slim CI works on any node. D: the snapshot was built once, into the CI schema.

**3. C.** Theory part 4 and practice step 3. Deferral is what makes slim CI possible: the change is built where nobody reads, and it is checked against real production data. Nothing was copied.
*Why not the others:* A: dbt copies nothing. B: the changed table came from the CI schema. D: it read four marts and four shop tables.

**4. D.** Theory part 4. Without deferral, every `ref` points at the CI schemas, which were empty. You need both: the selection and the deferral.
*Why not the others:* A: dbt does not add unselected parents by itself. B: that is what `--defer` would do. C: it failed.

**5. D.** Theory part 4 and practice step 5. dbt compares the contract with production's manifest and calls a removed column a breaking change, but for an unversioned model only warns. The option makes CI strict.
*Why not the others:* A: only with the option or a versioned model. B: dbt did compare, and warned. C: no data test reads the column's existence.

**6. A.** Theory part 2. The copy itself was fast (1.11 s for 325 MB), but a busy database and deferral both rule it out. Throwaway schemas in the same database are dropped afterwards.
*Why not the others:* B: it took about a second. C: `CREATE DATABASE ... TEMPLATE` is that command. D: neither is encrypted by this.

**7. B.** Theory parts 4 and 6, practice step 2. The state must describe what production really holds, so it is replaced only after a successful production build.
*Why not the others:* A: a branch's manifest describes the branch. C: that is a dev build. D: it is written by the DAG every day.

**8. D.** Theory part 6. Production reads a copy of a commit, not a folder people edit. A release that never changes can always be built again, and the old releases stay.
*Why not the others:* A: Airflow runs the command; the folder is dbt's choice. B: speed is the same. C: dbt reads any folder.

**9. B.** Theory part 3 and practice step 1. Only the exam of the assistant needs the model server. A dbt or DAG change needs neither the exam nor the model's check.
*Why not the others:* A: dbt's own state check covers it. C: the DAG check needs only Airflow installed. D: most changes need no model server.

**10. A.** Theory part 4. dbt compares the text of each model with production's; any difference, a comment included, selects the model and its descendants. Tags and descriptions do not count.
*Why not the others:* B: comments are part of the text. C: the model itself was built. D: only its descendants come with it.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress).

### Answers: interview questions

#### 1. What does CI/CD look like for data pipelines?

The same four stations as software: a branch, automatic checks, a review, a release. Every change, SQL or Python or a DAG, goes on a short branch and opens a pull request. CI runs the cheap checks first: lint, unit tests, a loader test that imports every DAG file, `dbt parse`. Then it builds the change in an environment nobody reads, a throwaway schema, with slim CI: only the modified models and their descendants, deferring the unchanged parents to production. All of dbt's checks run there, unit tests, contracts, data tests and a reconciliation with the source. Model and assistant checks run only when those parts changed. On our server, a filter that removed 694 sellers failed CI with 27,983 orphan fact rows while production kept its 3,095 sellers. After the review and the merge, CI runs again on main and records the pass. The release copies that exact commit, and the scheduler builds production from the copy. It keeps production's manifest for the next slim run. CD here means any commit on main can be released by one command, and nobody builds production by hand.

#### 2. How do you deploy DAGs, and how do you handle their versions?

DAG files reach Airflow through a source the dag-processor reads: a folder, a Git repository (a `GitDagBundle` in Airflow 3) or a container image. Whichever it is, it must contain only released code, from main after CI, never a working copy someone edits. CI runs the loader test on every DAG file, so a missing library cannot make a DAG vanish from Airflow. Airflow 3 records a DAG version for every run. With a versioned bundle such as Git, each run records the commit it started with, and a run finishes on the code it started with even if a new version arrives. A rerun of an old run uses the same code. With a plain local folder, the structure versions are recorded but tasks run whatever is on disk. That is our setup today and the gap I would close next. For the dbt project we release the same way: an immutable copy of one commit, and a link that is switched in one step, so a rollback is one switch.

#### 3. What git workflow do you use?

Trunk-based with short branches. Main is always releasable. Each change gets a branch off main that lives a day or two, and goes in through a pull request. Main is protected: required status checks must pass, and at least one approving review is needed. Nobody pushes to main directly. Small branches mean small diffs, real reviews and few conflicts. For dbt there is one more reason: slim CI compares the branch with production, and the longer a branch lives, the further production drifts from it. After the merge, CI runs on the merged commit, because a merge creates a new commit, and only that commit is released. Long-lived release branches in GitFlow style make sense for software shipped in versions to customers. A data platform deploys continuously from main.

#### 4. What does CI/CD look like for machine learning code and data?

I split the checks by what they need. Without data: lint, unit tests on made-up rows, training-code tests. These run on every change, even on a hosted runner. With the database: data tests on the real tables, the model's behavior tests, dbt builds of changed models in a throwaway schema. Our `check_model.sh` runs in 10 to 15 seconds and needs no model server. With the model server or GPUs: the exam of the assistant against a baseline, with thresholds per slice, our gate. That runs only when the assistant's code, prompts or libraries change, on our own hardware through a self-hosted runner. The CI script decides which slow checks a change needs from the paths it touches. It refuses to call a run passed when it skipped a needed check. Then CD: register the model or release the dbt project only from a commit that passed, deploy that exact version, and watch it in production.

#### 5. What is slim CI in dbt, and when does it not help?

dbt keeps a manifest of production's last successful build, the state. `--select state:modified+` builds only nodes whose definition differs from it, plus their descendants. `--defer --state` resolves every unselected `ref` to production's table. The change is built and tested against real data without rebuilding the rest. On our star, a change to one dimension built 4 of 40 nodes: 5.70 s against 11.20 s for a full build, and dbt's own work went from 6.48 s to 0.90 s. It helps little in three cases. A change near the root: `stg_shop__orders` still built 26 of 40 nodes. A small project, where dbt's start-up of about five seconds dominates. And changes the comparison cannot see: a changed `var` or environment variable, new source data, or the state itself being stale. And one trap: removing a contracted column is only a warning in dbt, so I add `--warn-error-options '{"error": ["UnversionedBreakingChange"]}'` in CI. I keep a full production build every night so nothing depends only on the comparison.

#### 6. How do you make sure a check never touches production?

Environments are separate targets with separate schemas: dev for people, CI for checks, prod for readers. Only the release step may use the prod target. CI builds into a schema named after the commit and the run, `ci_<commit>_<n>`. A trap in the script drops it however the run ends, and the drop function refuses any name that does not start with `ci_`, so a mistake cannot drop `analytics`. Deferral only reads production. CI writes its own artifacts into a temporary folder, never into the state folder it compares with. Production is built by the scheduler from an immutable released copy, so even someone's local edits cannot reach it. On GitHub I would add an environment with required reviewers for the deploy job, and keep production credentials only there. I avoided a database copy for CI: PostgreSQL refuses to copy a database while anyone is connected, and a copy cannot read production for deferral.

<!-- nav:start -->
**Previous:** [173 · Tests, contracts and snapshots in dbt](173-tests-contracts-and-snapshots-in-dbt.md) · **Next:** [175 · A bad deploy: undo wrong data](175-a-bad-deploy-undo-wrong-data.md) · [Phase 15: Pipelines on a schedule](README.md) · [Roadmap](../../ROADMAP.md)

**Next milestone:** *Your first A/B test decides which model is better.* (The first A/B test, in 37 iterations)
<!-- nav:end -->
