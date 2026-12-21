# Iterations

The course grows in **iterations of 30 minutes**. Each iteration is **one page**, and the pages are grouped into folders by phase (a phase is a group of about a dozen iterations on one topic). The [roadmap](../ROADMAP.md) describes all of them.

All key terms from every iteration are collected in the [glossary](../docs/glossary.md), for revision before an interview.

## How to work through an iteration

Open the page and go from top to bottom. Do not scroll to the end early: that is where the answers are.

| Minutes | Part of the page | What you do |
|---|---|---|
| 0–5 | **Quiz before** | Answer 10 questions from what you already know. Type your answer on the **Your answer** line under each question. Guessing is fine. Then check yourself in the answers at the end of the page. |
| 5–10 | **Theory** | Read the ideas and the key terms. Look hardest at what you got wrong in the quiz. |
| 10–20 | **Practice** | Follow the steps: write the key lines, run the code, read it line by line, look at the results. |
| 20–25 | **Quiz after** | Answer 10 questions about what you just did and saw, then check them. |
| 25–30 | **Interview questions** | Pick two and answer each out loud in under two minutes. Then compare with the model answers. |
| | **Finish** | Write your two scores into the [progress table](#progress), add what you measured to the [scoreboard](../docs/scoreboard.md) when the page asks for it, and save your work. |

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
| **Review** | Practise for the interview: a design round, a mock interview, a story. In the Review that ends a phase, both quizzes cover the whole phase | `interview/` |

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

Coding drills are spread over the whole course. About half of the phases hold one or two, on a family of tasks that fits the topic: trees next to decision trees, a calculator from text next to the tokenizer, a key-value store right before Redis (a fast store that keeps everything in memory) takes its place. One phase near the end, *The coding rounds*, practises the formats of the round itself.

## Around the iterations

- **The paper of the phase.** Each phase page names one famous paper (now and then a book or an essay). Read it on the side while you work through the phase, and retell it out loud in three minutes when you finish the phase.
- **The scoreboard.** Whenever an iteration measures something, such as your model against the library or one design against another, the number goes into [docs/scoreboard.md](../docs/scoreboard.md). At the end of the course that table is the proof of what the project can do.
- **Your notes.** [docs/theory/](../docs/theory/README.md) is for notes in your own words.
- **Short of time?** A ★ in the roadmap marks the iterations that teach the questions asked most often. [The plan by job](../docs/coverage/roles.md) lists the 40 most valuable iterations for each job, [the plan by section of a bank](../docs/coverage/sections.md) lists what to do before each kind of interview round, and [the fast paths](../docs/coverage/markets.md) do the same for four kinds of company.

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
| 1 · First steps | [00 · Talk to a model](phase-00-llm-basics/README.md) | AI | 000–009 | 2 of 10 |
| 1 · First steps | [01 · The shop's database](phase-01-sql-basics/README.md) | DE | 010–019 | 0 of 10 |
| 1 · First steps | [02 · One model, end to end](phase-02-first-model/README.md) | ML | 020–027 | 0 of 8 |
| 1 · First steps | [03 · Ask the documents](phase-03-rag-basics/README.md) | AI | 028–037 | 0 of 10 |
| 1 · First steps | [04 · Questions in SQL](phase-04-analytics-sql/README.md) | DE | 038–048 | 0 of 11 |
| 1 · First steps | [05 · Numbers, vectors and gradients](phase-05-numbers-and-gradients/README.md) | ML | 049–058 | 0 of 10 |
| 1 · First steps | [06 · Prove it works](phase-06-evals/README.md) | AI | 059–068 | 0 of 10 |
| 1 · First steps | [07 · Lines and curves: linear models by hand](phase-07-linear-models/README.md) | ML | 069–080 | 0 of 12 |
| 2 · First products | [08 · The first pipeline](phase-08-python-pipelines/README.md) | DE | 081–093 | 0 of 13 |
| 2 · First products | [09 · Is the model any good?](phase-09-measuring-models/README.md) | ML | 094–105 | 0 of 12 |
| 2 · First products | [10 · Ask the data](phase-10-text-to-sql/README.md) | AI | 106–115 | 0 of 10 |
| 2 · First products | [11 · Ship the first model](phase-11-ship-the-first-model/README.md) | Platform | 116–126 | 0 of 11 |
| 2 · First products | [12 · Tables built for questions](phase-12-data-modeling/README.md) | DE | 127–139 | 0 of 13 |
| 2 · First products | [13 · Trees, forests and boosting](phase-13-trees-and-boosting/README.md) | ML | 140–153 | 0 of 14 |
| 2 · First products | [14 · From chat to agent](phase-14-agents/README.md) | AI | 154–164 | 0 of 11 |
| 3 · The core of each job | [15 · Pipelines on a schedule](phase-15-orchestration-dbt/README.md) | DE | 165–177 | 0 of 13 |
| 3 · The core of each job | [16 · Features and data](phase-16-features-and-data/README.md) | ML | 178–185 | 0 of 8 |
| 3 · The core of each job | [17 · Better search](phase-17-retrieval/README.md) | AI | 186–198 | 0 of 13 |
| 3 · The core of each job | [18 · Chance, statistics and the first experiment](phase-18-statistics/README.md) | ML | 199–211 | 0 of 13 |
| 3 · The core of each job | [19 · The lakehouse](phase-19-lakehouse/README.md) | DE | 212–223 | 0 of 12 |
| 3 · The core of each job | [20 · The rest of the classic toolbox](phase-20-classic-toolbox/README.md) | ML | 224–238 | 0 of 15 |
| 3 · The core of each job | [21 · The agent platform](phase-21-agent-platform/README.md) | AI | 239–249 | 0 of 11 |
| 4 · Deep learning and big data | [22 · Backpropagation and our own autograd](phase-22-backprop-and-autograd/README.md) | DL | 250–261 | 0 of 12 |
| 4 · Deep learning and big data | [23 · Big data: Spark](phase-23-spark/README.md) | DE | 262–275 | 0 of 14 |
| 4 · Deep learning and big data | [24 · Making deep networks train](phase-24-training-deep-nets/README.md) | DL | 276–289 | 0 of 14 |
| 4 · Deep learning and big data | [25 · Safety and security](phase-25-ai-security/README.md) | AI | 290–300 | 0 of 11 |
| 4 · Deep learning and big data | [26 · GPUs and training runs](phase-26-gpus-and-training-runs/README.md) | Platform | 301–312 | 0 of 12 |
| 4 · Deep learning and big data | [27 · Trusted data](phase-27-data-quality-governance/README.md) | DE | 313–325 | 0 of 13 |
| 4 · Deep learning and big data | [28 · Pictures, sequences and embeddings](phase-28-vision-sequences-embeddings/README.md) | DL | 326–339 | 0 of 14 |
| 4 · Deep learning and big data | [29 · Generative models, transfer and smaller models](phase-29-generative-and-small-models/README.md) | DL | 340–351 | 0 of 12 |
| 5 · Our own language model, and systems that run all day | [30 · Serving and safe releases](phase-30-serving-and-releases/README.md) | Platform | 352–363 | 0 of 12 |
| 5 · Our own language model, and systems that run all day | [31 · Running it for real](phase-31-llmops/README.md) | AI | 364–375 | 0 of 12 |
| 5 · Our own language model, and systems that run all day | [32 · Tokens and attention](phase-32-tokens-and-attention/README.md) | LLM | 376–387 | 0 of 12 |
| 5 · Our own language model, and systems that run all day | [33 · Streams I: Kafka](phase-33-kafka/README.md) | DE | 388–398 | 0 of 11 |
| 5 · Our own language model, and systems that run all day | [34 · Our own GPT](phase-34-our-own-gpt/README.md) | LLM | 399–412 | 0 of 14 |
| 5 · Our own language model, and systems that run all day | [35 · Quality in production](phase-35-online-evals/README.md) | AI | 413–422 | 0 of 10 |
| 6 · From a language model to a finished assistant | [36 · Inside modern language models](phase-36-inside-modern-llms/README.md) | LLM | 423–438 | 0 of 16 |
| 6 · From a language model to a finished assistant | [37 · Streams II: processing and change capture](phase-37-stream-processing-cdc/README.md) | DE | 439–451 | 0 of 13 |
| 6 · From a language model to a finished assistant | [38 · Post-training: from a text predictor to an assistant](phase-38-post-training/README.md) | LLM | 452–471 | 0 of 20 |
| 6 · From a language model to a finished assistant | [39 · Fast and cheap: serving language models](phase-39-llm-inference/README.md) | LLM | 472–492 | 0 of 21 |
| 6 · From a language model to a finished assistant | [40 · The product](phase-40-product/README.md) | AI | 493–502 | 0 of 10 |
| 7 · Recommendations, search and ads | [41 · Recommendations I: finding candidates](phase-41-candidates/README.md) | RecSys | 503–516 | 0 of 14 |
| 7 · Recommendations, search and ads | [42 · Inside the database](phase-42-database-internals/README.md) | DE | 517–524 | 0 of 8 |
| 7 · Recommendations, search and ads | [43 · Recommendations II: ranking](phase-43-ranking/README.md) | RecSys | 525–535 | 0 of 11 |
| 7 · Recommendations, search and ads | [44 · Recommendations III: a system that lives](phase-44-living-recommender/README.md) | RecSys | 536–550 | 0 of 15 |
| 7 · Recommendations, search and ads | [45 · Search and ads](phase-45-search-and-ads/README.md) | RecSys | 551–565 | 0 of 15 |
| 7 · Recommendations, search and ads | [46 · Backend and distributed systems](phase-46-backend-systems/README.md) | Platform | 566–576 | 0 of 11 |
| 8 · Production at scale | [47 · The feature platform](phase-47-feature-platform/README.md) | Platform | 577–587 | 0 of 11 |
| 8 · Production at scale | [48 · Data for AI](phase-48-data-for-ai/README.md) | DE | 588–594 | 0 of 7 |
| 8 · Production at scale | [49 · Monitoring, drift and retraining](phase-49-monitoring-and-retraining/README.md) | Platform | 595–602 | 0 of 8 |
| 8 · Production at scale | [50 · Experiments in depth](phase-50-experiments/README.md) | ML | 603–616 | 0 of 14 |
| 8 · Production at scale | [51 · The platform at scale](phase-51-platform-at-scale/README.md) | DE | 617–626 | 0 of 10 |
| 8 · Production at scale | [52 · Scale: clusters, cost and big training](phase-52-scale/README.md) | Platform | 627–637 | 0 of 11 |
| 9 · Interview craft and capstone | [53 · The ML design round](phase-53-ml-system-design/README.md) | Craft | 638–646 | 0 of 9 |
| 9 · Interview craft and capstone | [54 · The coding rounds](phase-54-coding-gym/README.md) | Craft | 647–654 | 0 of 8 |
| 9 · Interview craft and capstone | [55 · Stories and leadership](phase-55-stories/README.md) | Craft | 655–662 | 0 of 8 |
| 9 · Interview craft and capstone | [56 · The capstone](phase-56-capstone/README.md) | Craft | 663–674 | 0 of 12 |
<!-- phases:end -->
