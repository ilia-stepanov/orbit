# Iterations

The course grows in **iterations of 30 minutes**. Each iteration is **one page**, and the pages are grouped into folders by phase (a phase is a group of about a dozen iterations on one topic). The [roadmap](../ROADMAP.md) describes all of them.

All key terms from every iteration are collected in the [glossary](../docs/glossary.md), for revision before an interview.

## How to work through an iteration

Open the page and go from top to bottom. Do not scroll to the end early: that is where the answers are.

| Minutes | Part of the page | What you do |
|---|---|---|
| | **The ticket** | At the top of the page a colleague at Orbit asks for something. It tells you why the work of this iteration matters to the company. |
| 0–5 | **Quiz before** | Answer 10 questions about what earlier iterations taught: the ideas this iteration builds on, and a few older ones, so that you do not forget them. Each question names the iteration it comes from. Nothing in it is new. Type your answer on the **Your answer** line under each question, or answer by clicking: `uv run python scripts/quiz.py NNN` opens the quiz as a web page and writes your answers into the page for you. Guessing is fine. Then check yourself in the answers at the end of the page. |
| 5–10 | **Theory** | Read the ideas and the key terms. Look hardest at what you got wrong in the quiz. |
| 10–20 | **Practice** | Follow the steps: write the key lines, run the code, read it line by line, look at the results. |
| 20–25 | **Quiz after** | Answer 10 questions about what you just did and saw, then check them. |
| 25–30 | **Interview questions** | Pick two and answer each out loud in under two minutes. Then compare with the model answers. |
| | **Finish** | Write your two scores into the [progress table](#progress), add what you measured to the [scoreboard](../docs/scoreboard.md) when the page asks for it, run `uv run python scripts/build_roadmap.py`, and save your work. The script counts what you have finished and writes into the [README](../README.md) how many of the interview questions you have studied, and how many iterations are left until the next milestone. |

What you can rely on in every iteration:

- **The answers are at the end of the page**, in the section *Answers*, never under the question. Every answer explains why it is right and why the other options are wrong.
- **The right answers are spread over A, B, C and D at random.** The letters are drawn by a script, so there is no pattern to guess from.
- **The theory contains everything you need for both quizzes.**
- **The table *From the question banks*** at the end of the interview questions lists the questions from the three [question banks](../questions/) that you can answer after the iteration, and where on the page each answer is.
- **Everything is written in plain English, for someone with no background.** Every term is explained the first time it appears, with an example. If something is still unclear, that is a mistake in the material: fix it, or ask for it to be fixed. The full writing rules are in [CLAUDE.md](../CLAUDE.md).
- **The code you read is commented line by line.** The scripts you run say in plain words what each step does and what each setting means.

## The six kinds of iteration

| Type | What you do in the practice part | Where the code lives |
|---|---|---|
| **Scratch** | Build a model or an idea by hand, in a few lines of code, to see how it works inside. You get a file in which the key lines are missing, and tests that tell you when your lines are right. Where a well-known tool does the same job, you compare your version with it | Your version in `gym/`, the finished one in `src/scratch/` |
| **Build** | Add one working piece to the product | `src/orbit/`, or the folder of that part of the product, such as `pipelines/` |
| **Lab** | Run an experiment or a study: measure or weigh the options, compare them, and write down what you found. A Lab that changes the product also leaves a short record in [docs/decisions/](../docs/decisions/) | `labs/` |
| **Evolve** | Replace a part of the product with a better one, or undo an earlier choice, and write down why | The same folders as Build |
| **Drill** | Work against the clock. There are three kinds: a coding task of the kind interviews give, a model written again from a blank file, and a "game day", in which a failure is planted in the product and you have to find and repair it | `gym/` |
| **Review** | Practice for the interview: a design round, a mock interview, a story. In the Review that ends a phase, both quizzes cover the whole phase | `interview/` |

In a Scratch or Drill iteration the solution is at the end of the page, with the other answers. Try for the full ten minutes before you look: the trying is what you remember.

## The tracks

The course prepares you for three jobs: data engineer, AI engineer and machine learning engineer. Each phase belongs to a track, which says which area of those jobs it trains:

| Track | What it is |
|---|---|
| **DE** | Data engineering: pipelines, tables, the lakehouse, streams |
| **AI** | AI engineering: the assistant, search in documents, agents, measuring quality |
| **ML** | Classic machine learning, statistics and experiments |
| **DL** | Deep learning |
| **LLM** | Language models from the inside: build, train, tune, serve |
| **RecSys** | Recommendations, search and ads |
| **Platform** | The platform under the models: releases, serving, features, monitoring, backend |
| **Craft** | Interview craft and the capstone: design rounds, coding rounds, stories |

The phases take turns between the tracks, so that all parts of the product grow together and each idea is learned where it is first needed. Every phase page says which phases it needs first, so you can also follow one track and leave the others for later. [The plan by job](../docs/coverage/roles.md) shows which phases matter most for each of the three jobs.

Coding drills are spread over the whole course. About half of the phases hold one or two, on a family of tasks that fits the topic: trees next to decision trees, a calculator from text next to the tokenizer, a key-value store right before Redis (a fast store that keeps everything in memory) takes its place. One phase near the end, *The coding rounds*, practices the formats of the round itself.

## Around the iterations

- **The paper of the phase.** Each phase page names one famous paper (now and then a book or an essay). Read it on the side while you work through the phase, and retell it out loud in three minutes when you finish the phase.
- **The scoreboard.** Whenever an iteration measures something, such as your model against the library or one design against another, the number goes into [docs/scoreboard.md](../docs/scoreboard.md). At the end of the course that table is the proof of what the project can do.
- **Your notes.** [docs/theory/](../docs/theory/README.md) is for notes in your own words.
- **Milestones.** Three or four times in every stage something happens that is worth waiting for: your own model writes its first words, eight graphics cards train one network together. The [roadmap](../ROADMAP.md) lists them by stage, and the bottom of every page says how many iterations are left until the next one.
- **The Orbit console.** From the second stage on, Orbit has a web page where you can see everything you have built, with one tab for each part. Every stage adds a tab. Open it now and then and look at how far you have come.
- **Mysteries.** From the fourth stage on, a script called the gremlin breaks something in Orbit in secret: the data, a model or the assistant. You find out what happened only from the dashboards and the checks, as a real team would, and then write an incident report.
- **Short of time?** [The index](../docs/index.md) says for every iteration what it is worth in interviews and whether you can skip it. A ★ in the roadmap marks the iterations that teach the questions asked most often. [The plan by job](../docs/coverage/roles.md) lists the 40 most valuable iterations for each job, [the plan by section of a bank](../docs/coverage/sections.md) lists what to do before each kind of interview round, and [the fast paths](../docs/coverage/markets.md) do the same for four kinds of company.

## Progress

Add a row when you finish an iteration. The gap between the two scores is what you learned.

| # | Iteration | Type | Before | After | Date |
|---|---|---|---|---|---|
| 000 | [Setup and first LLM call](phase-00-llm-basics/000-setup-and-first-llm-call.md) | Build | /10 | /10 | |
| 001 | [Tokens and generation](phase-00-llm-basics/001-tokens-and-generation.md) | Lab | /10 | /10 | |

## Phases

Open a phase to see each of its iterations in detail. An iteration whose title is a link there is ready to do; the others are planned.

<!-- phases:start (written by scripts/build_roadmap.py, do not edit by hand) -->
| Stage | Phase | Track | Iterations | Written |
|---|---|---|---|---|
| 1 · First steps | [00 · Talk to a model](phase-00-llm-basics/README.md) | AI | 000–009 | 10 of 10 |
| 1 · First steps | [01 · The shop's database](phase-01-sql-basics/README.md) | DE | 010–019 | 10 of 10 |
| 1 · First steps | [02 · One model, end to end](phase-02-first-model/README.md) | ML | 020–027 | 8 of 8 |
| 1 · First steps | [03 · Ask the documents](phase-03-rag-basics/README.md) | AI | 028–037 | 10 of 10 |
| 1 · First steps | [04 · Questions in SQL](phase-04-analytics-sql/README.md) | DE | 038–048 | 11 of 11 |
| 1 · First steps | [05 · Numbers, vectors and gradients](phase-05-numbers-and-gradients/README.md) | ML | 049–058 | 10 of 10 |
| 1 · First steps | [06 · Prove it works](phase-06-evals/README.md) | AI | 059–068 | 10 of 10 |
| 1 · First steps | [07 · Lines and curves: linear models by hand](phase-07-linear-models/README.md) | ML | 069–080 | 12 of 12 |
| 2 · First products | [08 · The first pipeline](phase-08-python-pipelines/README.md) | DE | 081–093 | 13 of 13 |
| 2 · First products | [09 · Is the model any good?](phase-09-measuring-models/README.md) | ML | 094–105 | 12 of 12 |
| 2 · First products | [10 · Ask the data](phase-10-text-to-sql/README.md) | AI | 106–115 | 10 of 10 |
| 2 · First products | [11 · Ship the first model](phase-11-ship-the-first-model/README.md) | Platform | 116–127 | 12 of 12 |
| 2 · First products | [12 · Tables built for questions](phase-12-data-modeling/README.md) | DE | 128–140 | 13 of 13 |
| 2 · First products | [13 · Trees, forests and boosting](phase-13-trees-and-boosting/README.md) | ML | 141–154 | 14 of 14 |
| 2 · First products | [14 · From chat to agent](phase-14-agents/README.md) | AI | 155–165 | 11 of 11 |
| 3 · The core of each job | [15 · Pipelines on a schedule](phase-15-orchestration-dbt/README.md) | DE | 166–178 | 13 of 13 |
| 3 · The core of each job | [16 · Features and data](phase-16-features-and-data/README.md) | ML | 179–186 | 0 of 8 |
| 3 · The core of each job | [17 · Better search](phase-17-retrieval/README.md) | AI | 187–199 | 0 of 13 |
| 3 · The core of each job | [18 · Chance, statistics and the first experiment](phase-18-statistics/README.md) | ML | 200–212 | 0 of 13 |
| 3 · The core of each job | [19 · The lakehouse](phase-19-lakehouse/README.md) | DE | 213–224 | 0 of 12 |
| 3 · The core of each job | [20 · The rest of the classic toolbox](phase-20-classic-toolbox/README.md) | ML | 225–239 | 0 of 15 |
| 3 · The core of each job | [21 · The agent platform](phase-21-agent-platform/README.md) | AI | 240–250 | 0 of 11 |
| 4 · Deep learning and big data | [22 · Backpropagation and our own autograd](phase-22-backprop-and-autograd/README.md) | DL | 251–262 | 0 of 12 |
| 4 · Deep learning and big data | [23 · Big data: Spark](phase-23-spark/README.md) | DE | 263–276 | 0 of 14 |
| 4 · Deep learning and big data | [24 · Making deep networks train](phase-24-training-deep-nets/README.md) | DL | 277–290 | 0 of 14 |
| 4 · Deep learning and big data | [25 · Safety and security](phase-25-ai-security/README.md) | AI | 291–301 | 0 of 11 |
| 4 · Deep learning and big data | [26 · GPUs and training runs](phase-26-gpus-and-training-runs/README.md) | Platform | 302–313 | 0 of 12 |
| 4 · Deep learning and big data | [27 · Trusted data](phase-27-data-quality-governance/README.md) | DE | 314–328 | 0 of 15 |
| 4 · Deep learning and big data | [28 · Pictures, sequences and embeddings](phase-28-vision-sequences-embeddings/README.md) | DL | 329–342 | 0 of 14 |
| 4 · Deep learning and big data | [29 · Generative models, transfer and smaller models](phase-29-generative-and-small-models/README.md) | DL | 343–354 | 0 of 12 |
| 5 · Our own language model, and systems that run all day | [30 · Serving and safe releases](phase-30-serving-and-releases/README.md) | Platform | 355–366 | 0 of 12 |
| 5 · Our own language model, and systems that run all day | [31 · Running it for real](phase-31-llmops/README.md) | AI | 367–379 | 0 of 13 |
| 5 · Our own language model, and systems that run all day | [32 · Tokens and attention](phase-32-tokens-and-attention/README.md) | LLM | 380–391 | 0 of 12 |
| 5 · Our own language model, and systems that run all day | [33 · Streams I: Kafka](phase-33-kafka/README.md) | DE | 392–402 | 0 of 11 |
| 5 · Our own language model, and systems that run all day | [34 · Our own GPT](phase-34-our-own-gpt/README.md) | LLM | 403–416 | 0 of 14 |
| 5 · Our own language model, and systems that run all day | [35 · Quality in production](phase-35-online-evals/README.md) | AI | 417–426 | 0 of 10 |
| 6 · From a language model to a finished assistant | [36 · Inside modern language models](phase-36-inside-modern-llms/README.md) | LLM | 427–442 | 0 of 16 |
| 6 · From a language model to a finished assistant | [37 · Streams II: processing and change capture](phase-37-stream-processing-cdc/README.md) | DE | 443–456 | 0 of 14 |
| 6 · From a language model to a finished assistant | [38 · Post-training: from a text predictor to an assistant](phase-38-post-training/README.md) | LLM | 457–476 | 0 of 20 |
| 6 · From a language model to a finished assistant | [39 · Fast and cheap: serving language models](phase-39-llm-inference/README.md) | LLM | 477–497 | 0 of 21 |
| 6 · From a language model to a finished assistant | [40 · The product](phase-40-product/README.md) | AI | 498–507 | 0 of 10 |
| 7 · Recommendations, search and ads | [41 · Recommendations I: finding candidates](phase-41-candidates/README.md) | RecSys | 508–521 | 0 of 14 |
| 7 · Recommendations, search and ads | [42 · Inside the database](phase-42-database-internals/README.md) | DE | 522–529 | 0 of 8 |
| 7 · Recommendations, search and ads | [43 · Recommendations II: ranking](phase-43-ranking/README.md) | RecSys | 530–540 | 0 of 11 |
| 7 · Recommendations, search and ads | [44 · Recommendations III: a system that lives](phase-44-living-recommender/README.md) | RecSys | 541–555 | 0 of 15 |
| 7 · Recommendations, search and ads | [45 · Search and ads](phase-45-search-and-ads/README.md) | RecSys | 556–570 | 0 of 15 |
| 7 · Recommendations, search and ads | [46 · Backend and distributed systems](phase-46-backend-systems/README.md) | Platform | 571–581 | 0 of 11 |
| 8 · Production at scale | [47 · The feature platform](phase-47-feature-platform/README.md) | Platform | 582–592 | 0 of 11 |
| 8 · Production at scale | [48 · Data for AI](phase-48-data-for-ai/README.md) | DE | 593–599 | 0 of 7 |
| 8 · Production at scale | [49 · Monitoring, drift and retraining](phase-49-monitoring-and-retraining/README.md) | Platform | 600–607 | 0 of 8 |
| 8 · Production at scale | [50 · Experiments in depth](phase-50-experiments/README.md) | ML | 608–621 | 0 of 14 |
| 8 · Production at scale | [51 · The platform at scale](phase-51-platform-at-scale/README.md) | DE | 622–632 | 0 of 11 |
| 8 · Production at scale | [52 · Scale: clusters, cost and big training](phase-52-scale/README.md) | Platform | 633–643 | 0 of 11 |
| 9 · Interview craft and capstone | [53 · The ML design round](phase-53-ml-system-design/README.md) | Craft | 644–652 | 0 of 9 |
| 9 · Interview craft and capstone | [54 · The coding rounds](phase-54-coding-gym/README.md) | Craft | 653–660 | 0 of 8 |
| 9 · Interview craft and capstone | [55 · Stories and leadership](phase-55-stories/README.md) | Craft | 661–668 | 0 of 8 |
| 9 · Interview craft and capstone | [56 · The capstone](phase-56-capstone/README.md) | Craft | 669–680 | 0 of 12 |
<!-- phases:end -->
