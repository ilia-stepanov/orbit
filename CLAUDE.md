# Instructions for AI agents working on this repo

This repo is a self-study course. The owner learns data engineering, AI engineering and machine learning engineering for interviews in 30-minute iterations, by building one system for a made-up company, Orbit. The system has four parts: a data platform, an AI assistant on top of it, a machine learning platform with the models it runs, and `scratch`, a library in which every important model and idea is written by hand. Read [iterations/README.md](iterations/README.md) for how an iteration works, [ROADMAP.md](ROADMAP.md) for the plan and [docs/architecture.md](docs/architecture.md) for the finished system.

The owner writes to you in Russian: answer in Russian. Everything inside the repo is in English.

## Rule 1: write so a 14-year-old can follow

This is the most important rule. The first drafts were too advanced and had to be rewritten. Every page of the course must be readable by a smart 14-year-old with no background in programming, math beyond school, data or machine learning. An experienced engineer must be able to use the same page to find gaps. This covers iteration pages, the plan in `roadmap/`, the docs, and the comments in code.

- **Define every term the first time it appears on each page**, in brackets or in the next sentence. This includes tool names and file names, not only technical words. Bad: "`uv` reads `pyproject.toml`". Good: "`uv` (a tool that installs Python and the libraries a project needs) reads `pyproject.toml` (the file that lists what the project needs)".
- Each part of a page must make sense on its own: a term explained in the theory is explained again, briefly, the first time it appears in the practice steps, in each quiz and in the interview questions.
- **Give a concrete example or an everyday analogy for every idea.** Numbers from what we actually ran are the best examples.
- **Explain every formula**: what each symbol means and how to read it out loud, then work through one example with real numbers. The machine learning phases have many formulas, so this point matters most there.
- Short sentences. Plain English. No unexplained abbreviations. No "simply", "obviously", "just".
- Do not remove facts to make things simpler: explain them instead.

## Rule 2: an iteration is one page

An iteration is one Markdown file, `iterations/phase-NN-name/NNN-name.md`. The file name is the iteration's number and its title from the plan in lower case with hyphens. Use [000](iterations/phase-00-llm-basics/000-setup-and-first-llm-call.md) as the template, and run `uv run python scripts/check_iterations.py` to check a page against the rules below.

**The top of the page:** the title `# NNN · Title` exactly as in the plan; one line with the track, the type, a link to the phase page and "30 minutes"; then three points that start with `**Goal:**`, `**You will learn:**` and `**Words you need first:**`; then **the ticket**: a quote of two to four sentences from a made-up colleague at Orbit, who asks for what this iteration builds or finds out and says why it matters to the company (`> **From Maya, head of data:** ...`). Take the colleague from [docs/orbit-people.md](docs/orbit-people.md). The ticket gives the reason for the work, so it is written for the owner, not for an expert: Rule 1 holds here too.

**The sections, in this order**, each under a `## ` heading:

1. **How to use this page**: the table of steps with their minutes (quiz 5, theory 5, practice 10, quiz 5, interview 5).
2. **Quiz before**: 10 **review questions** about what earlier iterations taught, and nothing from this iteration or later ones: the quiz checks that what this iteration builds on is still in the owner's head, and brings old ideas back before they are forgotten. Most questions come from the iterations whose ideas this iteration uses; two or three come from further back (20 to 80 iterations back when there are that many). Mark every question right after its number with the iteration it comes from: `**3.** *(review: 'Joins and their traps')* question`. The answer of each question says where it was taught. (Page 000 has no earlier iteration, so its quiz before asks what the owner already knows. Pages 000 and 001 were written before the ticket and have none.) A question is a line `**N.** question`, four options `- A.` to `- D.`, and an empty line `**Your answer:**` where the owner types. Explain terms in brackets inside the question, as long as that does not give the answer away.
3. **Theory**: numbered parts (`### 1. Title`), then `### Key terms` (a table with rows like `| **Term** | meaning |`, which the glossary script reads), `### Common mistakes` and `### Read more`. The theory must contain everything needed to answer every question of the quiz after: check each question against it. The quiz before is answered from earlier pages.
4. **Practice**: timed steps (`### 1. Title (3 min)`). Say what each command does and what each new tool or file is. End with `### What you built`.
5. **Quiz after**: 10 questions about what was just done and seen, in the same format.
6. **Interview questions**: at least 4 questions, each a bold line `**N. question**` followed by a short hint in plain words. Then `### From the question banks`: a table of exactly the bank questions that the plan gives to this iteration (the phase page lists them). A row names its questions by bank and number: `| AI 223 · ML 301 | the question | where the answer is |`. Write each question in English in your own words, and say where on the page its answer is. If the page cannot answer a bank question, add the missing content, or move the question to another iteration in the plan.
7. **Finish**: write the scores into the progress table, add what was measured to `docs/scoreboard.md`, run `uv run python scripts/build_roadmap.py` (it counts the finished iterations, how ready the owner is for each interview, and the iterations left to the next milestone, and writes this into `README.md`), and the commands to save the work. (Pages 000 and 001 were written before the scoreboard existed and do not have that step.)
8. **Answers**, the last section: `### Answers: quiz before`, `### Answers: quiz after`, `### Answers: interview questions`. Never put an answer anywhere else. A quiz answer is a line `**N. X.** explanation` (why it is right, in plain words, with an example), and directly under it a line `*Why not the others:* A: ... C: ... D: ...` for the three wrong options. A model answer for an interview question stands under `#### N. the same question`. An iteration with a task to solve adds a fourth part after these three, `### Answers: practice`, with the solution.

**The last two lines of the page** are `<!-- nav:start -->` and `<!-- nav:end -->`, copied from the template. `scripts/build_roadmap.py` writes the links to the previous and the next iteration between them.

**The right answers must be spread over the letters at random.** Do not choose the letters yourself: language models put the right answer on B far too often, and the owner noticed. Before writing a quiz, run `uv run python scripts/check_iterations.py --key` and put the right answers on the letters it prints. The checker enforces the result: in each quiz every letter is right 2 or 3 times, and never three times in a row. Options with a natural order, such as numbers, stay in that order: let that answer fall where it falls, and arrange the other questions so that the rule still holds.

When you edit a page that the owner has already worked on, keep what they typed on the `**Your answer:**` lines.

**The practice depends on the type of the iteration:**

- **Scratch** and **Drill**: the owner writes the key lines (except in drills done on paper and game days, which have no `gym/` folder). Put a file with gaps and its tests in `gym/NNN-name/` (`task.py` with the gaps marked `# YOUR CODE`, and `test_task.py`), so that `uv run pytest gym/NNN-name` says when the lines are right. The gaps must be small enough for ten minutes: the idea of the iteration, not the plumbing around it. The solution for the gaps is shown in the Answers section, as `### Answers: practice`. The finished version of a Scratch iteration goes into `src/scratch/`, with a test in `tests/` that compares it with the well-known library or tool that does the same job. A Scratch iteration that opens something up instead of building it (for example *Inside a Parquet file*) leaves nothing in `src/scratch/`: its script goes into `labs/NNN-name/`. *This way of practicing is a proposal of the plan. Confirm it with the owner before writing the first Scratch iteration.*
- **Build** and **Evolve**: the code goes into `src/orbit/`, or into the folder of its part of the product (`pipelines/`, `warehouse/`, `evals/`, `infra/`, `ui/`). A small script that the owner runs once and that is not part of the product stays in `scripts/`, as in iterations 000 and 001. An Evolve iteration ends with a record in `docs/decisions/`.
- **Lab**: the experiment goes into `labs/NNN-name/`, with the command that reproduces every number on the page. (Iteration 001 was written before this folder existed, so its scripts are in `scripts/`.)
- **Review**: what the owner writes (a design, a story) goes into `interview/`. In the Review that ends a phase, both quizzes cover the whole phase.

## Rule 3: the plan is data, and pages are generated from it

The plan lives in `roadmap/plan.toml` (stages, the evolution log, the texts of the overview) and `roadmap/phases/*.toml` (one file per phase, one entry per iteration). `scripts/build_roadmap.py` turns it into `ROADMAP.md`, the phase pages `iterations/phase-*/README.md`, `docs/coverage/`, `docs/index.md` (what each iteration is worth and whether it can be skipped) and the marked blocks (the text between `<!-- name:start -->` and `<!-- name:end -->`) in `README.md`, in `iterations/README.md` and at the bottom of every iteration page. `scripts/build_glossary.py` builds `docs/glossary.md`. **Never edit a generated page: change the plan or the iteration page, and run the script.**

- **Every question of the three banks in `questions/` must be covered by at least one iteration.** An iteration names its questions in its `bank` field, bank by bank, for example `bank = "DE 1-3 30; AI 430; ML 116 120-123"`. The script fails if a question is left out. Do not edit the files in `questions/`: they are the owner's.
- **The three jobs grow together.** Data engineering, AI engineering and machine learning engineering are equal parts of one course. The script prints the number of iterations for each track, and `docs/coverage/roles.md` shows what each job gets. When you add or remove iterations, do not let one job starve, and keep the phases taking turns.
- **One system, not four projects.** A tool is set up once, in the phase where it belongs, and every later phase uses it: one scheduler, one stream of events, one fast store, one gateway. Before adding an iteration, check that no other phase already teaches the same thing. If two phases need the same idea, teach it once and let the later phase build on it.
- **Not every iteration improves the product, but the product at the end is the best version we can build.** `scratch` is for understanding, and the rest is the product. A part is replaced only when a measurement says so, and whatever loses is removed.
- **The product may change its mind.** A part can start simple and be replaced later, and a trial can end with going back to the old way (for example SQL, then NoSQL, then SQL again). Such iterations have the type Evolve or a `change` field, appear in the evolution log in `plan.toml`, and end with a short record in `docs/decisions/`.
- **Numbers come from the order.** Iterations are numbered by the script. Pages that are already written must keep their numbers, so add new iterations only after the last written one. Refer to a later iteration by its title, never by its number. Titles must be unique.
- There are six types of iteration (Scratch, Build, Lab, Evolve, Drill, Review) and eight tracks (DE, AI, ML, DL, LLM, RecSys, Platform, Craft). They are explained in [iterations/README.md](iterations/README.md).
- A phase lists the phases it builds on in its `needs` field, by their short names (for example `needs = ["sql-basics", "evals"]`), and may add a sentence in `needs_note`. The script checks that each of them comes earlier in the course.
- Every phase has a `paper` field: one famous paper (now and then a book or an essay) to read alongside it. Two phases near the end say in that field why they have none. Check that the paper exists and that its authors and year are right before changing this field.

## Rule 4: comment the code the owner reads

The owner asked for more comments in the scripts, to understand what each function does. Every script that an iteration tells the owner to run or read must explain itself in plain words, following Rule 1:

- The text at the top of the file says how to run it, lists **what the script does** as numbered steps, and explains the **words used below**.
- Every function says what it does, what goes in and what comes out.
- Every step has a comment that says what it does and why. Every setting of an unfamiliar function is explained, for example what `do_sample=False` means.
- Adding comments must not change what the code does.

[scripts/hello_llm.py](scripts/hello_llm.py) is the example to follow. The same holds for the tools of the course in `scripts/`.

Two more rules for the code in `src/scratch/`:

- **`src/scratch` imports no machine learning library.** Only NumPy and, where the phase says so, the tensors of PyTorch. scikit-learn, LightGBM and the ready-made layers of PyTorch appear only in tests, as the reference to compare with.
- **Every piece of `scratch` has a test against the reference**: the same input goes into our version and into the library or tool, and the results must agree.

## Rule 5: measure, do not remember

- A number about speed, memory or quality on a page comes from a run on this server, and the page gives the command that produced it. Never write such a number from memory.
- Before describing the settings of a tool, check its current documentation, above all for the details of graphics cards. Versions change, and not everything supports the V100.
- A dataset is confirmed in the iteration that first uses it: its size, its license and where it is downloaded from.

## Rule 6: check before you finish

```bash
uv run python scripts/build_roadmap.py      # after any change in roadmap/, or when an iteration page is added
uv run python scripts/build_glossary.py     # after any change to a Key terms table
uv run python scripts/check_iterations.py   # the format of every iteration page
uv run python scripts/check_links.py        # the links between the pages
uv run pytest                               # the tests
uv run ruff check . && uv run ruff format --check .
```

## Rule 7: git

The owner commits and pushes. Do not commit. Prepare a new iteration outside the repo until the current one is committed, so that `git add -A` does not pick up unfinished work. When you move the new page in, run `scripts/build_roadmap.py`: it links the page from the roadmap, from its phase page and from the pages before and after it.

## Hardware

DGX-1 server: 8× Tesla V100 32 GB (no bf16: use fp16). PyTorch comes from the CUDA 12.6 (`cu126`) index, see [docs/decisions/0001-pytorch-cuda-12-6-for-v100.md](docs/decisions/0001-pytorch-cuda-12-6-for-v100.md). The large model is at `~/models/Qwen3-8B`. The owner runs on GPU 0; test on GPU 1 or higher.
