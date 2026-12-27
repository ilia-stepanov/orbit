# Orbit

A data platform, an AI assistant, a machine learning platform and a library of models written by hand: one system, built from scratch on our own graphics cards. It is also a course: you learn **data engineering**, **AI engineering** and **machine learning engineering** by building all four parts, in sessions of 30 minutes.

**The product.** Orbit is a made-up company with one app: an online shop, taxi rides, payments, ads, a feed of short videos, and an assistant that customers and employees talk to. For Orbit we build four things, and they grow side by side:

- **a data platform** that collects Orbit's orders, rides and documents and turns them into tables people can trust. It has pipelines (programs that move and clean data on a schedule), a lakehouse (cheap file storage that behaves like a database), live streams of events and automatic quality checks;
- **an AI assistant** on top of it. It answers questions from the company handbook, answers questions about the numbers by writing database queries, helps customers with their orders, searches the shop, and asks Orbit's own models for predictions;
- **`scratch`**, a library in which everything is written by hand: linear models, decision trees, an engine that works out by itself how every number inside a neural network must change (the method is called backpropagation), a tokenizer (the tool that cuts text into pieces for a model), a transformer (the kind of network inside every modern language model) and a GPT (a transformer that writes text one piece at a time). Each piece is tested against the well-known library that does the same job;
- **a machine learning platform**: the models that such a company runs (late deliveries, arrival times, fraud, recommendations, search, clicks on ads, and a language model that we train ourselves), and what turns a model into a product: shared features, training on eight graphics cards, safe releases, monitoring and experiments.

The four are one system, not four projects. The models are trained on tables that the data platform builds. The assistant uses the models as tools. The language model we train ourselves is served next to the one the assistant runs on. `scratch` teaches you how each model works inside, because you wrote it. The other three teach you how data and models live in a company, because you ran them. Interviews test both.

Everything runs on our own server, on 8 NVIDIA V100 graphics cards (a graphics card is also called a GPU). The data is real and public: a Brazilian online marketplace, New York taxi trips, card payments, clicks on ads, a feed of short videos, shopping queries and web text.

**The course.** Every iteration is one page: a quiz, a short theory, something to build, a second quiz and interview questions. Everything is written in plain English, and every new word is explained where it first appears. A complete beginner can follow it, and an experienced engineer can use the quizzes to find gaps. The plan covers three lists of 500 interview questions each, for data engineers, AI engineers and machine learning engineers.

<!-- status:start (written by scripts/build_roadmap.py, do not edit by hand) -->
> **Status:** the plan is complete, and 128 of its 681 iterations are written so far. See the [roadmap](ROADMAP.md) and the [progress table](iterations/README.md#progress).
>
> **Your progress:** 0 iterations finished. You have studied 0 of the 1,500 bank questions. In a typical interview loop, that is about 0% of the questions you can expect as a data engineer, 0% as an AI engineer and 0% as a machine learning engineer.
>
> **Next milestone:** *A language model answers you from your own server.* (Setup and first LLM call, the next iteration)
<!-- status:end -->

## Architecture

```mermaid
flowchart TB
    people(["Customers and employees"])
    product["Product<br/>chat page, demo page, API service"]
    assistant["AI assistant<br/>agent, tools, memory, safety checks, evals"]
    data["Data platform<br/>ingestion, lakehouse, tested SQL models,<br/>semantic layer, knowledge base, quality checks"]
    mlp["Machine learning platform<br/>features, training, registry, releases,<br/>monitoring, experiments"]
    models["Orbit's models<br/>late deliveries, arrival times, fraud,<br/>recommendations, search, ads"]
    llm["Language models on 8 GPUs<br/>gateway, large model, our own GPT, embeddings"]
    scratch["scratch<br/>every model written by hand<br/>and tested against the libraries"]

    people --> product
    product --> assistant
    product --> models
    assistant --> llm
    assistant -- "uses the models as tools" --> models
    assistant -- "asks for documents and numbers" --> data
    product -. "conversations and feedback" .-> data
    data -- "tables and live events" --> mlp
    mlp -- "trains, releases and watches" --> models
    mlp -- "trains and tunes" --> llm
    scratch -. "each idea is written here first" .-> mlp
```

Read it from the top. A person opens the app and either talks to the assistant or gets an answer from one of Orbit's models: a recommendation, a search result, a predicted arrival time. The assistant gets its words from the language models, its facts from the data platform, and its predictions from Orbit's models. The data platform also feeds the machine learning platform, which trains every model, releases it carefully and watches it. The dotted arrows are the slow loops: conversations flow back and become new tests and training data, and each idea is written by hand in `scratch` before the product uses a library for it.

This is where the project is going, not where it starts. [docs/architecture.md](docs/architecture.md) opens every box and explains it in plain words: the parts, the data behind each model, the design principles and the technology choices. Many words in the table below will be new. That page explains each one, and each one is taught in an iteration of its own.

| Part | What it contains |
|---|---|
| **Data platform** | Batch pipelines, live streams and change capture into a lakehouse; tested SQL models; scheduling; one definition for each business number; data quality, lineage and privacy |
| **AI assistant** | Models served on our own cards behind one gateway; search over documents; an agent with tools, memory and safety checks; evaluations that guard every change; fine-tuning on our own data; a chat page |
| **`scratch`** | Gradient descent, linear and logistic regression, trees, forests and gradient boosting, neighbors, Naive Bayes, margins, clusters, PCA, metrics and statistics. Then our own autograd engine, optimizers, normalization, convolution, word vectors, a tokenizer, attention, a transformer, a GPT with a KV cache, LoRA and the DPO loss. And small versions of the tools under a data platform and a search: a scheduler, a log, MapReduce, a B-tree, an LSM tree, keyword search, a vector index |
| **Orbit's models** | A late-delivery model and an arrival-time model, a forecast of rides, a fraud check on a live stream, a two-stage recommender, product search with autocomplete, an ad system with an auction, and a filter for harmful text |
| **Language models** | A GPT of about a hundred million parameters trained from nothing on all eight cards, taught to chat and steered by preferences. A large open model adapted on one card, with training examples from the assistant's own conversations, and served by an inference engine |
| **Machine learning platform** | An offline and an online feature store fed by a stream, tracked experiments and a model registry, training that survives a crash, a release pipeline with shadow mode and canaries, monitoring with drift detection, automatic retraining, and an experimentation service |
| **Where they meet** | The assistant answers from the data platform's tables and uses Orbit's models as tools. The models are trained on tables that the data platform builds, on the same scheduler. The data platform keeps the assistant's knowledge fresh. Every conversation flows back and becomes new tests and training data |
| **Interview craft** | A drill for every family of coding task, models written from a blank file, one-page designs, incident drills, a bank of stories, and mock interviews for all three jobs |

## The plan

[ROADMAP.md](ROADMAP.md) describes every iteration: what you do, the new words and the interview question it prepares you for.

<!-- plan:start (written by scripts/build_roadmap.py, do not edit by hand) -->
**681 iterations** of 30 minutes (about 340.5 hours) in 57 phases. By track: 152 DE, 119 AI, 106 ML, 52 DL, 83 LLM, 55 RecSys, 77 Platform, 37 Craft.

| Stage | What it adds | Phases | Iterations |
|---|---|---|---|
| **1 · First steps** | Talk to a model, query a database, train a first model, search documents, measure quality, write gradient descent and the first models by hand | 00–07 | 81 |
| **2 · First products** | A nightly pipeline, honest metrics, an assistant that writes SQL, a model served as an API, the Orbit console, tables built for questions, boosted trees, an agent that chooses its own steps | 08–14 | 85 |
| **3 · The core of each job** | Scheduled pipelines and tested SQL, features, better search, statistics and a first A/B test, a lakehouse, the rest of the classic models, an agent platform | 15–21 | 85 |
| **4 · Deep learning and big data** | Backpropagation and our own autograd engine, the tricks that make deep networks train, eight graphics cards, pictures, sequences and embeddings, generators and smaller models; Spark; trusted data; security for the assistant | 22–29 | 104 |
| **5 · Our own language model, and systems that run all day** | Our own tokenizer, transformer and GPT, trained from nothing on eight graphics cards; safe releases; a gateway in front of the models; live streams of events; quality measured on live traffic | 30–35 | 72 |
| **6 · From a language model to a finished assistant** | The modern parts of a language model, fine-tuning with LoRA and DPO, fast serving, stream processing and change capture, a product with a chat page and a login | 36–40 | 81 |
| **7 · Recommendations, search and ads** | A two-stage recommender that goes live, product search with a trained ranker, click prediction and an auction; the inside of a database; backend and distributed systems | 41–46 | 74 |
| **8 · Production at scale** | A feature platform with a live stream, knowledge that stays fresh, monitoring and automatic retraining, an experimentation service, platform design, scale and cost | 47–52 | 62 |
| **9 · Interview craft and capstone** | The design round, every format of coding round, stories with numbers, one command that starts everything, a demo page, the final benchmark, mock interviews for all three jobs | 53–56 | 37 |
<!-- plan:end -->

**Three jobs, one course.** The course prepares you for three kinds of interview: data engineer, AI engineer and machine learning engineer. Every phase belongs to a **track**, which says which area of the job it trains: DE (data engineering), AI (AI engineering), ML (classic machine learning), DL (deep learning), LLM (language models from the inside), RecSys (recommendations, search and ads), Platform (what runs under the models) and Craft (interview craft). The phases take turns, so that all three jobs grow together and each idea is learned where it is first needed. Each phase page also says which phases it needs first, so you can follow one track and leave the others for later. If you are preparing for one job only, [the plan by job](docs/coverage/roles.md) lists its phases and its 40 most valuable iterations.

**Not every iteration improves the product.** Many are there to learn: you write a model by hand that the product will never use, try an alternative that loses, or solve an interview task. The product at the end is still the best version we can build, because every replacement is decided by a measurement.

**The product is allowed to change its mind.** Almost every part starts as the simplest thing that works, often as something we wrote ourselves, and is replaced when a measurement shows why: files become a lakehouse, a nightly copy becomes a live stream, hand-written steps become an agent, and a list of best-sellers becomes a two-stage recommender. Our own autograd engine gives way to PyTorch (the standard library for neural networks), and the plain server of the assistant's model gives way to an inference engine (a program built to serve a language model to many users at once). Some iterations are honest trials (a second scheduler, a dedicated vector database, a document database, a system that runs containers on many machines), and the loser is removed again. The roadmap lists every such path in [How the product evolves](ROADMAP.md#how-the-product-evolves).

There are six kinds of iteration:

| Type | What you do |
|---|---|
| **Scratch** | Build a model or an idea by hand, in a few lines of code, to see how it works inside. Where a well-known tool does the same job, test your version against it |
| **Build** | Add one working piece to the product |
| **Lab** | Run an experiment or a study: measure or weigh the options, compare them, write down what you found |
| **Evolve** | Replace a part of the product with a better one, or undo an earlier choice |
| **Drill** | Work against the clock: a coding task, a model from a blank file, or an incident |
| **Review** | Practice for the interview: a design round, a mock interview, a story |

## What you build with your own hands

A few of the moments the plan leads to:

- **An assistant that answers from Orbit's own documents and tables.** It finds the right page of the handbook and shows its sources, and it writes a database query when the question is about numbers. Then it becomes an agent: a program in which the model chooses the next step by itself and uses tools.
- **A data platform that grows up.** One script becomes a nightly pipeline, then tables designed for questions, then a lakehouse, then live streams in which every change of the shop's database arrives within seconds.
- **Small versions of famous tools.** A scheduler, a log like the one inside Kafka, MapReduce, a B-tree, a key-value store, a keyword search and a vector index: each is written by hand first, so that you know what the real tool does for you. If these names are new, that is expected: each one is explained in the iteration that builds it.
- **Backpropagation, three times.** With pen and paper, then in NumPy (a Python library for fast math on tables of numbers), then as your own engine that works out the gradients of any calculation. A network trained on that engine reads handwritten digits.
- **Every classic model.** Each one is written without a machine learning library and compared with scikit-learn, the standard library of ready-made models.
- **A GPT trained overnight on eight graphics cards.** You count its parameters and plan its budget first, start the run, and read its loss curve in the morning. Then you rebuild it with the parts that current models use and train it again, on the same budget, to see what the changes were worth.
- **Your own model learns to chat.** It is shown conversations, then steered by examples of which answer people prefer. A model of eight billion parameters is adapted on a single card, with training examples taken from the assistant's own conversations.
- **A recommender that goes live**, and releases that can be undone with one command. A new model first runs in shadow mode (it sees every request, and its answers are thrown away), then as a canary (a small share of the requests goes to the new model first).
- **A payment checked for fraud in a tenth of a second**, with features computed from a live stream of events.
- **The places where the three jobs meet.** The agent asks your own model which orders will arrive late. The assistant searches the shop with the ranker you trained. The scheduler of the data platform trains the models every night. One demo page shows the whole of Orbit.
- **Game days.** A failure is planted in production and you are on call: find it, roll back, write the report. Each one becomes an interview story.
- **Models from a blank file.** Logistic regression, k-means, backpropagation and attention, each written again from nothing against the clock, because that is how AI labs ask for them.

## How an iteration works

Every iteration is one page in [iterations/](iterations/). You work through it from top to bottom:

| Minutes | Part of the page | What you do |
|---|---|---|
| 0–5 | **Quiz before** | Answer 10 questions (options A to D) from what you know now |
| 5–10 | **Theory** | Read the ideas, the key terms and the formulas |
| 10–20 | **Practice** | Write the key lines, run the code, look at the results |
| 20–25 | **Quiz after** | Answer 10 questions about what you just did |
| 25–30 | **Interview questions** | Answer two out loud, then compare with the model answers |

All the answers are at the very end of the page, so you cannot see them by accident. The theory contains everything you need for both quizzes. All key terms are collected in the [glossary](docs/glossary.md), and every measured result goes into the [scoreboard](docs/scoreboard.md).

Each phase also names **the paper of the phase**: one famous paper (now and then a book or an essay) to read on the side and to retell in three minutes.

## The interview question banks

The folder [questions/](questions/) holds three lists of 500 interview questions each, for data engineers, AI engineers and machine learning engineers, with an estimate of how often each question is asked. The plan gives every one of the 1,500 questions to at least one iteration, and a script refuses to build the roadmap if a question is left out. A ★ in the roadmap marks the iterations that teach the questions asked most often. [docs/coverage/](docs/coverage/README.md) shows:

- where each question is covered, bank by bank: [data engineering](docs/coverage/de.md), [AI engineering](docs/coverage/ai.md) and [machine learning engineering](docs/coverage/ml.md);
- [which iterations to do before which interview round or topic](docs/coverage/sections.md);
- [the phases and the fast path for each of the three jobs](docs/coverage/roles.md);
- [the index: what each iteration is worth in interviews, and which ones you can skip](docs/index.md);
- [the fast path for four kinds of company](docs/coverage/markets.md), for machine learning engineers: large technology companies, AI labs, companies in the UAE and the Russian-speaking market.

## Quick start

You need: Linux, an NVIDIA graphics card with at least 24 GB of memory (the model alone takes 16.4 GB), [uv](https://docs.astral.sh/uv/) (a tool that installs Python and the libraries a project needs), and the files of the [Qwen3-8B](https://huggingface.co/Qwen/Qwen3-8B) model in the folder `~/models/Qwen3-8B`.

```bash
git clone https://github.com/ilia-stepanov/ai-data-agent.git orbit   # the last word names the new folder
cd orbit
uv sync                                                     # install Python and the libraries
uv run python scripts/check_gpu.py                          # can PyTorch see the graphics cards?
CUDA_VISIBLE_DEVICES=0 uv run python scripts/hello_llm.py   # the first answer from the model
uv run pytest                                               # is the plan consistent?
```

Then start with [Iteration 000](iterations/phase-00-llm-basics/000-setup-and-first-llm-call.md).

## Repository layout

```
orbit/
├── ROADMAP.md          # every iteration in one page (generated from roadmap/)
├── roadmap/            # the plan as data: stages, phases, iterations
├── questions/          # three lists of 500 interview questions
├── iterations/         # the course: one page per iteration, grouped by phase
├── src/scratch/        # everything written by hand (grows with the iterations)
├── src/orbit/          # the product's code (grows with the iterations)
├── gym/                # the tasks you solve yourself: files with gaps, and their tests
├── labs/               # the experiments, with their results
├── interview/          # your designs, your stories and the sheet of coding patterns
├── tests/              # automatic tests
├── scripts/            # small runnable scripts, and the tools that build and check the course
├── docs/
│   ├── architecture.md # the finished system, explained
│   ├── coverage/       # where each interview question is covered (generated)
│   ├── decisions/      # short records of why things are built the way they are
│   ├── glossary.md     # every key term from every iteration, A to Z (generated)
│   ├── scoreboard.md   # every measured result, in one table
│   └── theory/         # your own notes, in your own words
├── CLAUDE.md           # rules for AI agents that help to write the course
└── pyproject.toml      # the libraries the project needs, managed with uv
```

More folders arrive with the phases that need them: `pipelines/`, `warehouse/`, `evals/`, `infra/` and `ui/`. The full layout is in [docs/architecture.md](docs/architecture.md#target-repository-layout).

## Tools for the course itself

The plan and the pages are checked by small scripts, so that hundreds of iterations stay consistent:

```bash
uv run python scripts/build_roadmap.py      # rebuild ROADMAP.md, the phase pages and the coverage pages
uv run python scripts/build_glossary.py     # rebuild docs/glossary.md from the iteration pages
uv run python scripts/check_iterations.py   # check that every iteration page follows the format
uv run python scripts/check_links.py        # check the links between the pages
uv run pytest                               # run the automatic tests
```

## Hardware

Developed on an NVIDIA DGX-1: 8× Tesla V100-SXM2 with 32 GB each, 2× Xeon E5-2698 v4, 512 GB of memory.

The V100 is from 2017. It cannot calculate in bf16 (a number format that newer models prefer), it needs PyTorch built for CUDA 12.6 (CUDA is NVIDIA's software for calculating on its cards; see [decision 0001](docs/decisions/0001-pytorch-cuda-12-6-for-v100.md)), and it limits how big and how fast the models can be. That is useful for learning: every limit of memory and speed is easy to hit and to see. The design is modern even though the cards are not. Every language model sits behind a gateway, so moving to newer cards or to a paid service is a change of settings, and nothing else in the design depends on these cards.

## License

[MIT](LICENSE)
