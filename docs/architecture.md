# Architecture

This page describes the system that the course builds, as it looks when it is finished. The [roadmap](../ROADMAP.md) says in which iteration each part arrives. Its section [How the product evolves](../ROADMAP.md#how-the-product-evolves) shows the path each part takes to get here, because almost nothing starts in its final form.

Many words on this page will be new. Each one is explained in a few words where it first appears, and taught properly in an iteration of its own.

## What we are building

**Orbit** is a made-up company with one app that does many things: an online shop, taxi rides, payments, ads, a feed of short videos, and an assistant that customers and employees talk to. For Orbit we build four things at the same time, as one system:

1. **A data platform.** This is the data engineering part. It collects Orbit's orders, rides, payments and documents, cleans them, and turns them into tables that people, programs and models can trust.
2. **An AI assistant.** This is the AI engineering part. It sits on top of the data platform and has five skills:
   - **Handbook questions.** "How many days do I have to return an item?" The assistant finds the right page of the company handbook and answers from it.
   - **Data questions.** "How many orders arrived late last month?" The assistant writes a database query, runs it and explains the result.
   - **Predictions.** "Which of today's orders will probably arrive late?" The assistant asks one of Orbit's own models.
   - **Customer support.** "Where is my order?" The assistant looks the order up, reads the rules and answers within them. Anything risky, such as a refund, needs a person's approval first.
   - **Shopping.** "Find me a quiet kettle under fifty dollars." The assistant uses the shop's search and its recommender, and answers with a short list of real products and a reason for each.
3. **`scratch`: a library in which everything is written by hand.** This is the part for understanding. It holds every important model and idea in its smallest honest form: the models of machine learning, and small versions of the tools under a data platform, such as a scheduler (a program that starts jobs at the right time and in the right order). It is built only on NumPy (a Python library for fast math on tables of numbers). The later parts, which need a graphics card, use the tensors of PyTorch (the standard library for neural networks; a tensor is a table of numbers with any number of dimensions) and nothing else from it. Each piece has a test that compares it with the well-known library or tool that does the same job. With a few exceptions (the keyword search, the auction and the budget pacer of the ads, the drift measures, and the tokenizer and the generator of our own GPT), the product does not run on `scratch`: its purpose is that you understand what the libraries do.
4. **A machine learning platform.** This is the machine learning engineering part. For each part of Orbit we build the models a real company would run, and one shared platform that trains, releases and watches all of them.

| Part of Orbit | What the models do |
|---|---|
| **Shop** | Predict which orders will arrive late. Recommend products. Search the catalog, with suggestions while you type. Filter abusive reviews. Find a product from a photo |
| **Rides** | Predict the arrival time of a ride. Forecast how many rides each part of the city needs next week |
| **Pay** | Stop a fraudulent payment while it happens, inside a tenth of a second |
| **Ads** | Predict the chance of a click, run the auction that picks the ad, spend a budget evenly over the day |
| **Feed** | Order a feed of short videos for each user, for several goals at once |
| **Assistant** | Answer questions from Orbit's documents and tables, with sources, and use the models above as tools |

The data is real and public: orders and customer reviews from a Brazilian marketplace (the Olist dataset) for the shop, New York taxi trips for the rides, and other public sets for payments, ads, the feed and search. The section [The data](#the-data) lists them. A small program, the simulator, replays them as if they were happening right now. The company and its handbook are invented. A few things that no public set holds, such as visits to the shop or the positions of drivers, are made up by small scripts, and each iteration that uses them says so.

Every model runs on our own server, on eight graphics cards (**GPUs**) of the type NVIDIA V100.

## The big picture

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

The next two pictures open the boxes.

### A closer look: the assistant on the data platform

```mermaid
flowchart TB
    people(["Customers and employees"])

    subgraph product["Product"]
        ui["Chat page"]
        api["API service<br/>login, limits, streaming"]
    end

    subgraph assistant["AI assistant"]
        agent["Agent<br/>chooses the next step"]
        guard["Safety checks"]
        memory[("Memory")]
        t1["Handbook search tool"]
        t2["Data question tool<br/>writes and runs SQL"]
        t3["Order tools<br/>look up, act with approval"]
        t4["Model tools<br/>predict, search the shop, recommend"]
    end

    subgraph models["Language models on 8 GPUs"]
        gw["Model gateway"]
        big["Large model<br/>with tuned adapters"]
        small["Small models<br/>for narrow tasks"]
        gpt["Our own GPT"]
        emb["Embedding and reranking models"]
    end

    subgraph platform["Data platform"]
        src["Sources<br/>shop database, ride events, documents"]
        ing["Ingestion<br/>batch, streaming, change capture"]
        lake[("Lakehouse<br/>bronze, silver, gold")]
        sem["Semantic layer<br/>one definition per number"]
        kb[("Knowledge base<br/>text and vectors")]
        fast[("Serving store<br/>live dashboards")]
    end

    subgraph quality["Quality loop"]
        trace["Traces and metrics"]
        evals["Evals"]
        tune["Fine-tuning"]
    end

    orbit["Orbit's models<br/>shown in the next picture"]

    people --> ui
    ui --> api
    api --> agent
    agent --- guard
    agent --- memory
    agent --> gw
    gw --> big
    gw --> small
    gw --> emb
    agent --> t1
    agent --> t2
    agent --> t3
    agent --> t4
    t1 --> kb
    t2 --> sem
    sem --> lake
    t3 --> src
    t4 --> orbit
    src --> ing
    ing --> lake
    ing --> fast
    lake -. "documents and table descriptions" .-> kb
    agent -. "traces" .-> trace
    ui -. "feedback" .-> src
    trace --> evals
    evals --> tune
    tune -. "new adapter" .-> big
```

A person types a question into the chat page. The API service (an API is the door through which programs talk to each other) passes it to the agent. The agent asks a model what to do, uses one of its tools, and the tools get their facts from the data platform or from Orbit's models.

### A closer look: the models and their platform

```mermaid
flowchart TB
    callers(["The app and the assistant"])

    subgraph services["Models that answer requests"]
        rec["Recommendations<br/>candidates, ranker, re-ranking"]
        search["Search<br/>query understanding, retrieval, ranker"]
        ads["Ads<br/>click model, auction, budget"]
        fraud["Fraud check<br/>inside a tenth of a second"]
        rides["Orders and rides<br/>late deliveries, arrival times, demand"]
    end

    emb["Embedding service<br/>one of the language models"]

    subgraph dp["Data platform"]
        stream["Stream of events"]
        lake[("Lakehouse")]
        sched["Scheduler"]
    end

    subgraph features["Feature platform"]
        offline[("Offline store<br/>the full history")]
        online[("Online store<br/>the newest values")]
    end

    subgraph training["Training"]
        pipe["Training pipelines"]
        gpus["Training runs<br/>on 1 to 8 GPUs"]
        registry[("Experiments and<br/>model registry")]
    end

    subgraph ops["Releases and operations"]
        gate["Tests and quality gate"]
        release["Shadow mode, canary, rollback"]
        monitor["Monitoring and drift"]
        ab["Experiments<br/>A/B tests"]
    end

    scratch["scratch<br/>every model written by hand<br/>and tested against the libraries"]

    callers --> services
    search --> emb
    rec --> emb
    services --> online
    services -. "events and predictions" .-> stream
    stream --> online
    stream --> lake
    lake --> offline
    offline --> pipe
    sched --> pipe
    pipe --> gpus
    gpus --> registry
    registry --> gate
    gate --> release
    release -- "new version" --> services
    services -. "numbers" .-> monitor
    monitor -. "alarm to train again" .-> pipe
    release --> ab
    scratch -. "each idea is written here first" .-> gpus
```

A request arrives, and a model answers. To answer, the model asks the online store for the newest features. Everything that happens flows into the stream and from there into the history. The history feeds the training, a trained model must pass the gate, and it is released slowly. The dotted arrows are the slow loops that keep the system good over time.

## The data platform, part by part

- **Sources: where data is born.**
  - The shop's own database, PostgreSQL. It is built for many small, fast changes: take an order, lower a stock count.
  - A live stream of **events** from rides, orders and payments. An event is a small record of one thing that happened, such as "ride 123 started at 14:02".
  - Documents: the company handbook and customer reviews.
  - The assistant itself: its conversations and the feedback people give.
- **Ingestion: bringing data in.** There are three ways, because sources differ.
  - **Batch:** a job that runs on a schedule and copies, for example, one day of files.
  - **Streaming:** events flow in one by one through **Kafka**, a system that stores streams of events and delivers them to every program that wants them.
  - **Change data capture:** reading the database's own journal of changes, so that every new, changed and deleted row arrives within seconds. The tool is **Debezium**.
- **The lakehouse: where analytical data lives.** The data is kept as **Parquet** files (a file format that stores a table column by column, which makes adding up one column very fast). The files lie on **object storage**, which is cheap storage for huge numbers of files; ours is **MinIO**, a program that behaves like cloud storage on our own server. **Apache Iceberg**, a **table format**, turns those plain files into real tables: changes are safe, old versions are kept, and a table can be taken back in time. There are three layers:
  - **bronze:** raw data, exactly as it arrived;
  - **silver:** cleaned and checked;
  - **gold:** tables shaped for questions, as a **star schema** (one central table of events, with tables of descriptions around it).
- **Engines: the programs that do the calculating.** **DuckDB** (a fast database that runs inside one program) for work that fits on one machine. **Spark** (an engine that spreads work over many machines) for the big jobs. **Trino** (an engine that runs one query on many machines) writes and reads the Iceberg tables, and answers quick questions on big tables. A stream processing engine keeps live numbers up to date.
- **Transformations.** The SQL (the language for asking a database questions) that turns bronze into silver and gold is written as **dbt** models. dbt is a tool that runs SQL files in the right order and tests the results.
- **Orchestration.** **Airflow** is the scheduler: it starts each job at the right time and in the right order, tries again when one fails, and raises an alarm when it gives up. The same scheduler later runs the training of the models.
- **The semantic layer.** One agreed definition, in code, of each business number such as "revenue" or "late delivery". Every report and the assistant use the same one.
- **The serving store.** **ClickHouse**, a database built to add up billions of rows quickly, for dashboards that must answer in under a second.
- **Quality and governance.** Automatic checks on every table. **Data contracts**: written promises about what a table contains, agreed with the team that produces it. **Lineage**: a map of which table was made from which. Protection of personal data, and deleting a person's data when they ask.
- **The knowledge pipeline.** The data platform also prepares what the assistant knows. It cuts documents into pieces, turns each piece into a **vector** (a list of numbers that captures the meaning of a text), and updates the index within minutes when a document changes or is deleted.

## The AI assistant, part by part

- **Models.** A large general model for the hard steps. It carries **adapters**: small sets of extra weights, tuned on our own data, that change its style for one task (the weights of a model are the numbers it learned in training). A much smaller model of the same family, for easy questions and as a stand-in when the large one fails. An **embedding model**, which turns text into vectors, and a **reranking model**, which reorders search results by how well they answer the question. The large model is served by **vLLM**, an **inference engine**: a program built to answer many requests at once on the same GPUs. The embedding and reranking models have a small service of their own.
- **The gateway.** One door that every call to a language model passes through. It adds limits, **fallbacks** (a second model to use when the first one fails), caching (keeping an answer, so that the same question is not computed twice), a budget for each team, and a record of every call. The applications no longer care which model answers or where it runs.
- **The agent.** The program around the model that decides the next step: answer, search, run a query, or ask the user. We write our own loop first. Later we try a framework (LangGraph) and a team of several agents, and keep only what wins the measurement.
- **Tools.** The things the agent can do: search the handbook, ask the data, look up an order, run a piece of Python in a sealed box (a **sandbox**), ask one of Orbit's models for a prediction, search the shop and recommend products. The tools are offered over **MCP** (Model Context Protocol), a standard that lets any AI application use them.
- **Search**, also called **retrieval**. Keyword search and search by meaning work together (**hybrid search**), and a reranking model orders the results. The vectors live in PostgreSQL with the **pgvector** extension. A dedicated vector database, Qdrant, is tried and measured against it. Later the embedding model is trained further on Orbit's own questions.
- **Data questions**, also called **text-to-SQL**. The model writes SQL from a question in plain words. To do that well it is shown descriptions of the tables, solved examples that fit the question, and the definitions from the semantic layer. Code checks every query, and the query runs with rights that allow reading only.
- **Memory and state.** Summaries of old messages, memory that lasts across conversations, and the state of a run saved after every step, so that a restart loses nothing.
- **Safety.** Checks on what goes in and what comes out. Personal data removed from prompts and logs. The smallest possible rights for every tool. A person's approval before a risky action. A set of attacks that runs automatically with every change.
- **Evals** (short for evaluations). A fixed set of questions with known right answers, called a **golden set**. Scores for the search and for the answers. A **gate** that stops a change which makes the scores worse. Experiments on live traffic, which a crowd of made-up users provides.
- **The product.** An **API** (the door through which other programs talk to the assistant), a chat page with a login, answers that appear while they are being written, sources you can click, charts, and voice. At the end the chat page becomes a demo page for the whole of Orbit: recommendations, search, a predicted arrival time and live dashboards.

## The `scratch` library, part by part

Each row is a module of the library. It is finished when its tests agree with the reference.

| Module | What you write by hand | Checked against |
|---|---|---|
| `scratch.numbers` | Vectors, matrices, math on whole tables without loops (broadcasting), slopes measured by nudging, gradient descent, random numbers you can repeat | NumPy, SciPy, scikit-learn and PyTorch |
| `scratch.linear` | Linear regression (by formula and by gradient descent), logistic regression, softmax regression, L1 and L2 regularization | scikit-learn |
| `scratch.metrics` | Precision, recall, ROC-AUC, calibration, ranking metrics such as NDCG, the bootstrap, prediction intervals | scikit-learn |
| `scratch.tree` | A decision tree, a random forest, boosting on stumps, gradient boosting | scikit-learn, LightGBM |
| `scratch.classic` | Nearest neighbors, Naive Bayes, a support vector machine, k-means, PCA | scikit-learn |
| `scratch.stats` | Tests of significance, sample size, statistics on a stream, CUPED, checks for a broken split | SciPy and simulation |
| `scratch.features` | Ways to turn categories into numbers, near-copies found with hashes, the join that takes every value as it was known at the time, two measures of drift | pandas, SciPy and data with a known answer |
| `scratch.autograd` | Our own engine that works out gradients: first for single numbers, then for whole tensors | PyTorch, to six decimal places |
| `scratch.nn` | Layers, losses, optimizers (momentum, Adam), normalization, dropout, convolution, a recurrent network, the two helpers of object detection (the overlap of two boxes, and the removal of duplicate boxes) | PyTorch |
| `scratch.text` | A table of letter pairs, a BPE tokenizer, word vectors, keyword search (BM25) | Reference tokenizers and libraries |
| `scratch.transformer` | Attention, masks, positions (fixed waves, learned and rotary), the transformer block, a GPT, sampling, beam search, a KV cache | PyTorch and our own slow versions |
| `scratch.tuning` | LoRA, soft prompts, a reward model, the DPO loss, quantization to eight bits | PEFT and PyTorch |
| `scratch.search` | Search by meaning, exact and approximate: groups of vectors, hashes and a network of neighbors | The exact search, and FAISS |
| `scratch.recsys` | Matrix factorization, bandits, an auction, judging a recommender from old logs | Simulation with a known truth |
| `scratch.systems` | A scheduler that works out a valid order of tasks, a log that is only ever added to, MapReduce over several processes, a scheduler that shares graphics cards between teams | The same job done the plain, slow way, and the real tools on small inputs |
| `scratch.db` | A B-tree on pages, an LSM tree, a write-ahead log, three ways to join two tables, rough counting of distinct values | DuckDB and exact counts |

The names in this table (ROC-AUC, CUPED, LoRA, B-tree and the others) are the titles of ideas. Each one gets an iteration of its own, where it is explained from the beginning.

## Orbit's models, part by part

- **The late-delivery model.** The first model of the course, and the one that gets the smallest version of everything first. It starts as the guess "every order arrives on time", becomes a logistic regression from a library (which you also write by hand, to see inside it), and gains boosted trees as a challenger that answers in its shadow (they won the earlier months and lost the summer exam, so the logistic regression stayed in use). It is also the first model that the assistant uses as a tool.
- **The arrival-time model and the forecast of rides.** The models that show what time does to data: they must be tested the way time demands, and they are the ones that meet a real change in the world, the spring of 2020.
- **The fraud check.** Frauds are rare, the true label arrives weeks later, and the answer is needed inside a tenth of a second. It is the model that needs the whole feature platform.
- **The recommender.** Two stages, as in real systems. First, **candidates**: a few hundred likely items found quickly, from several sources. The main source is a **two-tower model**: two small networks, one for users and one for items, trained so that a user lands near the items they will like. Then a **ranker** orders the candidates with care, and a last step adds variety. Orbit recommends in two places. The shop's recommender is the one that runs as a live service. Ranking for several goals at once is learned on the feed of short videos, because only its logs say what was shown, clicked or skipped.
- **Search.** The query is repaired and understood, products are found by keywords and by meaning at the same time, and a trained ranker orders them. An autocomplete suggests queries between two keystrokes. The assistant gets this search as a tool.
- **Ads.** A click model whose probabilities are exactly right, because money is charged on them, an auction and a budget.
- **The text filter and the photo search.** The text filter is a small pretrained network adapted to Orbit's reviews. The photo search uses a ready-made model that puts pictures and text on one map.

## The language models

- **Our own GPT.** A language model of about a hundred million parameters (a parameter is one of the numbers that a model learns), written from an empty file and trained from nothing on web text, on all eight cards, overnight. It is trained twice: first in the design of GPT-2 (2019), then with the parts that current models use. Afterwards it is taught to chat and steered by examples of which answer people prefer. It is small, so its answers are modest. Its purpose is that every line of it is yours.
- **The large model.** An open model of eight billion parameters, Qwen3-8B, for the answers that customers rely on. It is adapted to Orbit's house style (short, friendly, the answer first and its source after it) with a small set of extra weights (LoRA) on a single card. The training examples come from the assistant's own recorded conversations.
- **The inference engine.** A program built only for serving a language model to many users at once. Ours is **vLLM**. It replaces the plain server that runs the assistant's model at the start. Our own GPT keeps the generator that we wrote for it, the one that taught us where the time goes. It runs next to the inference engine, outside the gateway: the gateway serves the assistant's large model and its small partner.
- **The embedding service.** It turns texts into vectors (lists of numbers that capture meaning) for the assistant's search, for product search and for recommendations.

## The machine learning platform, part by part

- **The feature platform.** A **feature** is one number that a model reads, such as "orders of this customer in the last seven days". Features are defined once, in code. The **offline store** holds their full history as tables of the lakehouse, so that a training set can be built exactly as the world looked at any past moment. The **online store** holds only the newest values and answers within a millisecond. It is Redis, the fast store that already serves the assistant as a cache. The stream of events of the data platform keeps the fast features fresh.
- **Training.** Scheduled pipelines build the features, train, evaluate and register a model, in that order, every night. They run on the scheduler of the data platform. Every run is recorded with its settings and scores. Long runs save their state and continue after a crash. Runs use one to eight cards.
- **The model registry.** Every trained model has a version, and one version is marked as the one in use. With each version the registry stores what is needed to build it again: the version of the code, the version of the data, the settings and the random seed.
- **Serving.** Each model is a service: a program that waits for requests and answers with a prediction. Requests that arrive together are run as one batch on the card.
- **Releases.** A new model first passes automatic tests and a comparison with the current model. Then it runs in **shadow mode**: it sees every request, and its answers are thrown away. Then it gets a small share of the requests (a **canary**), and at last all of them. Going back takes one command.
- **Monitoring.** Four layers for every model: is the service alive, is the incoming data normal, are the predictions normal, are the predictions right. A change in the data or in the world is called **drift**. When it is found, the model trains again, is checked and is released without a person, and a person can stop it.
- **Experiments.** A service that splits users at random (an **A/B test**: one half gets the old version and the other half the new one), checks that the split is healthy and reads the result correctly, so that "the new model is better" is a measured fact. The assistant's changes are tested in the same way, on its crowd of made-up users.

## Where the parts meet

This is the reason to build all four parts in one project:

1. **The assistant asks the data platform.** Data questions are answered from the gold tables, through the semantic layer.
2. **The data platform feeds the assistant.** The knowledge base is built and kept fresh by pipelines, with the same schedules, tests and quality checks as any other table.
3. **The assistant feeds the data platform.** Every conversation, every **trace** (the recorded steps of one request) and every piece of feedback is recorded and copied into the lakehouse every night. There the bad answers become new exam questions and the good ones become training examples. This loop is called the **flywheel**: the system gets better because it is used.
4. **The data platform feeds the models.** Features are computed from the tables of the lakehouse and from the stream of events. The checks that guard a table also guard a training set.
5. **The models serve the assistant.** A prediction, the shop's search and the recommender are tools that the agent can call, next to the handbook and the database.
6. **The language models are shared.** The large open model and its small partner sit behind one gateway; the model we train ourselves runs next to them, in its own generator. One embedding service gives vectors to the assistant's search, to product search and to recommendations.
7. **Each tool is set up once.** One scheduler runs the data pipelines and the training. One stream carries the events for dashboards and for features. One fast store is the cache of the assistant and the online store of the models. One command starts all of it.
8. **`scratch` explains the rest.** Before the product uses a library or a tool, its idea is written by hand and tested against the real thing.

## The life of a question

What happens when an employee asks "How many orders arrived late last month?":

```mermaid
sequenceDiagram
    actor U as User
    participant API as API service
    participant G as Safety checks
    participant A as Agent
    participant R as Search
    participant L as Model gateway
    participant T as Data question tool
    participant W as Data platform

    U->>API: question
    API->>G: check the question
    G-->>API: ok
    API->>A: start a run, a trace begins
    A->>R: find the tables, the definitions and similar solved questions
    R-->>A: context
    A->>L: what is the next step?
    L-->>A: call the data question tool
    A->>T: question and context
    T->>L: write a query for this question
    L-->>T: a query in SQL
    T->>W: checked query, read-only rights
    W-->>T: rows
    T-->>A: a table, or an error to repair
    A->>L: write the answer from this table
    L-->>A: answer
    A->>G: check the answer
    G-->>A: ok
    A-->>API: answer, query, chart, sources
    API-->>U: the answer appears word by word
```

If the question were "Which of today's orders will probably arrive late?", the agent would call a second tool as well: the prediction service of the late-delivery model.

## The life of a model

What happens between a table of data and a prediction for a user:

```mermaid
flowchart LR
    data[("Raw data")] --> checks["Data checks"]
    checks --> feats["Features<br/>as they were at the time"]
    feats --> train["Training run<br/>recorded and repeatable"]
    train --> exam["The exam<br/>data the model never saw"]
    exam --> reg[("Registry<br/>a new version")]
    reg --> gate["Quality gate<br/>better than the current model?"]
    gate --> shadow["Shadow mode"]
    shadow --> canary["Canary<br/>1%, 5%, all"]
    canary --> live["Live"]
    live --> watch["Monitoring"]
    watch -. "drift, or the calendar" .-> feats
    canary -. "worse, so go back" .-> reg
```

## The data

Real, public data plays each part of Orbit. The names below are the plan's first choice. Every dataset is confirmed (its size, its license, where to download it) in the iteration that first uses it, and may be swapped there for a similar one.

| Part | Data | What it gives us |
|---|---|---|
| Shop: orders | The Olist dataset: about 100,000 orders of a Brazilian marketplace, with delivery dates, sellers, customers and reviews | The shop's database, SQL, the pipelines and tables of the data platform, the late-delivery model |
| Shop: visits, stock, refunds, discount codes | Made up by small scripts, because the orders do not hold them | Product metrics, sessions and funnels in SQL, and the harder cases of table design |
| Rides | New York taxi trip records, 2019 and 2020. A trip names the zone of the city where it began and the zone where it ended, not points on a map | The first pipeline, the lakehouse and Spark, arrival times, the forecast, and a real change in the world: the streets emptied in March 2020 |
| Live events | Our own simulator, which replays rides, orders and payments as if they happened now | Kafka, stream processing, features from a stream |
| The company handbook | Invented for the course: Orbit's rules for returns, deliveries and support | The assistant's answers from documents |
| The assistant's conversations | Recorded while the assistant is used, by a crowd of made-up users and by you, with personal data removed | New exam questions, and training examples for the large model |
| Pay | A public set of card payments with very few frauds. It holds no card numbers, so the simulator adds made-up ones | A rare class, late labels, streaming features |
| Pay: loans | A public set of loans that were paid back or not | The credit model that has to explain itself |
| Shop: who bought what, and what they wrote | Amazon product reviews, in English, with MovieLens (film ratings) for the first small experiments | Candidates for recommendations, and review texts for word vectors and text models. Olist's own reviews are in Portuguese, so most of the texts we read come from here |
| Shop: harmful text | A public set of comments that people labeled as abusive or not | The text filter |
| Feed | KuaiRand: the logs of a short-video app, including items that were shown at random | Ranking, position bias, judging a new recommender from old logs |
| Search | The Amazon shopping queries dataset (ESCI): real queries with relevance labels given by people | Search and its ranker |
| Ads | The Criteo click logs: tens of millions of shown ads, clicked or not | Click prediction, calibration, and late conversions (with a delay that we add ourselves) |
| Text for pretraining | The works of Shakespeare, then TinyStories (short stories in simple words), then FineWeb-Edu (educational web text) | Our own GPT, from toy to real |
| Conversations and preferences | SmolTalk (conversations), UltraFeedback and our own thousand pairs of "which answer is better" | Teaching the GPT to chat, and steering it |
| Pictures | Handwritten digits (MNIST), photos of clothes (Fashion-MNIST), small photos (CIFAR-10) | Our own engine, networks that see, generators |
| Product photos | A public set of product photos with their titles | Finding things in a picture, search by a photo or by a sentence, a new category learned from two hundred photos |

## Design principles

These are the habits that separate a system you can rely on from a demo. Each one is something to say in an interview, with this project as the example.

**How we decide**

1. **Nothing changes without a number.** Every change to a prompt, a model, a feature or a pipeline is measured on a fixed exam before it is kept. The result goes into the [scoreboard](scoreboard.md).
2. **The simplest baseline comes first.** "Always on time", "the best-sellers", "the same as last week", "search by keywords". A model has to beat the baseline to earn its place, and that is harder than it sounds.
3. **Start simple and replace later.** Each part begins as the simplest thing that works. It is replaced only when a measurement shows why, and the options, the numbers and the reason are written down in [decisions/](decisions/). Going back to the old way is allowed when the new way loses.
4. **Understand it, then use the library.** Each idea is written by hand in `scratch` and tested against the library. After that the product uses the library, with the few exceptions named at the top of this page.

**How the parts fit**

5. **Each tool is set up once.** One scheduler, one stream of events, one fast store, one gateway. A later part of the system uses what is there and does not bring its own copy.
6. **The model is a replaceable part.** All calls to a language model go through one gateway. Changing the model, or moving to newer hardware or to a paid service, is a change of settings, not of code.
7. **A number is defined once, and so is a feature.** "Revenue" is defined in the semantic layer, and both the reports and the assistant ask for it by name. A feature has one definition that serves the training and the live request, so the two cannot drift apart.

**Data and models you can trust**

8. **No information from the future.** Data is split by time, and a training row holds only what was known at that moment.
9. **A pipeline can be run again safely.** Raw data is never changed. Running any step twice gives the same result as running it once. The word for this is **idempotent**.
10. **Every model can be built again.** The code version, the data version, the settings and the random seed are stored with it.
11. **A model is released slowly and taken back fast.** Tests, a quality gate, shadow mode, a canary, and a way back that takes one command.
12. **Everything is watched from its first day.** Each model call, tool call and search of the assistant is recorded, so that any answer can be explained afterwards. Each model has four layers of numbers: the service, the incoming data, the predictions and the outcomes.

**Safety**

13. **Safety is enforced by systems, not by prompts.** The database decides what a user may read. Code checks every query. A sentence in a prompt that says "do not do X" is never the only protection.
14. **Everything a tool returns is untrusted.** A document or a query result can contain text that looks like an instruction. The agent treats it as data.

**The whole**

15. **The system learns from its own use.** Feedback and traces flow back into the data platform and become new tests and new training data.
16. **One command starts it.** Versions are fixed, every service runs in a **container** (a sealed box that holds a program and everything it needs), and anybody who downloads the project can run it.

## The eight GPUs

The server is an NVIDIA DGX-1 with eight V100 cards of 32 GB each. Cards 0 to 3 are joined by fast links to each other, and so are cards 4 to 7. This is the plan we start from. The iterations *Two GPUs, then eight*, *One model on several cards* and *Load test and capacity* check it with measurements and may change it.

| Cards | Used for | Why |
|---|---|---|
| 0–1 | The large language model with its adapters, in the inference engine | One card holds the model. The second lets us measure a model split over two cards, and serve more users |
| 2 | The embedding model, the reranking model and the small models, among them the one behind the safety checks | Small models with very many short requests |
| 3 | Our own GPT, and Orbit's models that need a card: neural rankers, the text filter | Short requests that must be quick |
| 4–7 | Training, evals, searches for good settings, experiments | Kept free, so that an experiment never slows down a service. These four share fast links |
| all eight | The big training runs, overnight, while the services are stopped | The runs that need everything |

**A limit worth stating:** the V100 is from 2017. It limits how big and how fast the models can be, and it cannot calculate in bf16, a number format that newer models prefer. For learning this is useful, because every limit of memory and speed is easy to hit and to see. The design is modern even though the cards are not. Because every language model sits behind the gateway, moving to newer cards or to a paid service changes settings, not code.

## Technology choices

The column *What we use* is the choice of the plan. A few rows are decided by a trial inside the course (Dagster, Qdrant, LangGraph, MongoDB, Feast, Kubernetes): there the tool named here stays unless the trial says otherwise. The last column is for interviews: know what else exists, and when you would choose it. Where the plan compares tools in an iteration, the title of that iteration is given.

### Data platform

| Part | What we use | Compared with, or good to know |
|---|---|---|
| The shop's database | PostgreSQL | MySQL |
| Files and storage | Parquet files on MinIO | Amazon S3, Google Cloud Storage, Azure Blob Storage |
| Table format | Apache Iceberg | Delta Lake and Apache Hudi, in *Iceberg, Delta Lake and Hudi* |
| Work on one machine | DuckDB | pandas and Polars, in *pandas, Polars and DuckDB* |
| Work on many machines | Spark | Small jobs move back to DuckDB in *Do we need Spark at all?* |
| Quick questions on big tables | Trino | Snowflake, BigQuery, Databricks SQL |
| Transformations | dbt | SQL inside Python scripts, which is where we start |
| Orchestration | Airflow | cron and our own scheduler first; Dagster and Prefect in *A second opinion: Dagster and Prefect* |
| Event streaming | Apache Kafka | Queues such as RabbitMQ, in *A log or a queue?*; Redpanda, Kinesis, Pub/Sub |
| Stream processing | Chosen by measurement | *Flink, Spark Structured Streaming or Kafka Streams?* |
| Change data capture | Debezium | Fivetran, Airbyte |
| Serving store for dashboards | ClickHouse | Apache Druid, Apache Pinot |
| Data quality checks | Tests in dbt, and our own checks after every load | Great Expectations, Soda |
| Lineage | OpenLineage | DataHub, Unity Catalog |
| Cache and fast key-value store | Redis, after building our own | Memcached, Valkey |
| Chat history | PostgreSQL | MongoDB, in *SQL or NoSQL? Chat history three ways* |
| Infrastructure | Terraform files that describe storage and databases | Clicks in a web console, which cannot be reviewed or repeated |

### AI assistant

| Part | What we use | Compared with, or good to know |
|---|---|---|
| Models | Qwen3-8B, and a much smaller model of the same family next to it | Any open model that fits on the cards; paid services through the gateway |
| Gateway | One small service in front of all language models | LiteLLM, Portkey, Kong AI Gateway |
| Exact output formats | Pydantic schemas with constrained decoding | Instructor, Outlines |
| Vector storage for documents | PostgreSQL with pgvector | Qdrant, in *pgvector or a vector database?*; Milvus, Weaviate |
| Keyword search | Our own BM25, for documents and later for products | Elasticsearch, OpenSearch |
| Agent | Our own loop | LangGraph, in *Our own loop or a framework?*; Pydantic AI, OpenAI Agents SDK, Claude Agent SDK |
| Tool protocol | MCP | Plain function calling, which is where we start |
| Tracing | OpenTelemetry | Langfuse, Arize Phoenix, LangSmith |
| API | FastAPI with streaming answers | gRPC, WebSocket |
| Starting everything | Docker Compose | Kubernetes, in *Kubernetes in thirty minutes* |

### Language models

| Part | What we use | Compared with, or good to know |
|---|---|---|
| Tokenizer | Our own BPE | The tokenizers of real models, in *Tokenizers in the wild* |
| The model we train | Our own GPT in PyTorch | nanoGPT, the small public project it resembles |
| The large model | Qwen3-8B | Any open model that fits on the cards |
| Adapting a model | Our own LoRA, then the PEFT library | Full fine-tuning, in *Four ways to adapt a model*; soft prompts, in *Soft prompts* |
| Model server for the large model | vLLM | A plain server of our own first, replaced in *From our loop to an inference engine*; llama.cpp, Ollama, TGI, Triton |
| Generator of our own GPT | Our own loop, with a KV cache and batching | The inference engines of the row above |

### Classic models

| Part | What we use | Compared with, or good to know |
|---|---|---|
| Classic models in the product | LightGBM | Our own versions first; XGBoost and CatBoost in *XGBoost, LightGBM and CatBoost* |
| The reference for `scratch` | scikit-learn, PyTorch | |
| Neural networks | PyTorch | Our own autograd engine first, in *From our engine to PyTorch*; JAX |
| Search for good settings | Optuna | Grid and random search; Ray Tune |
| Explaining a prediction | SHAP | Permutation importance, in *Which features matter* |
| Vector search for recommendations | FAISS | Our own indexes first, in *From our index to a library*; pgvector, Qdrant, Milvus |

### The machine learning platform

| Part | What we use | Compared with, or good to know |
|---|---|---|
| Record of experiments and models | MLflow | Weights & Biases |
| Model services | FastAPI | Triton, Ray Serve, BentoML, KServe |
| Offline features | Our own definitions on tables of the lakehouse | Feast, in *Our own store or a framework?*; Tecton |
| Online features | Redis, the store that already serves as a cache | Memcached, DynamoDB, Cassandra |
| Features from a stream | Kafka and the stream processing engine of the data platform | Hand-written consumers, which is where the stream starts |
| Big batch jobs for features | Spark, in *Features with Spark* | DuckDB and Polars, which do most of our jobs on one machine |
| Scheduling the training | Airflow, the scheduler of the data platform | Kubeflow and other schedulers made for machine learning, in *Scheduling the pipelines* |
| Dashboards and alarms | Prometheus and Grafana (to be confirmed in *Watching a live AI system*) | Datadog, Evidently for drift |
| Experiments | Our own service | GrowthBook, Statsig, Eppo |

Tools are confirmed when we reach them, because versions change and not every tool supports the V100.

## The practice projects of the question banks

Each of the three [question banks](../questions/) recommends practice projects: eleven for data engineers, ten for AI engineers and twelve for machine learning engineers. You do not build them one by one, because each of them is a part of this repository. The tables name the phases where each project lives. [The plan by section of a bank](coverage/sections.md) goes further and lists every iteration behind every section of every bank.

### Data engineering

| Project of the bank | Where it lives here |
|---|---|
| P1. SQL | *The shop's database* and *Questions in SQL* |
| P2. Python and a small pipeline | *The first pipeline*, and the Python drills of the early phases |
| P3. Data modeling | *Tables built for questions* |
| P4. Spark | *Big data: Spark* |
| P5. Streaming | *Streams I: Kafka* and *Streams II: processing and change capture* |
| P6. Lakehouse | *The lakehouse* |
| P7. Orchestration | *Pipelines on a schedule* |
| P8. Data quality, governance and cost | *Trusted data* |
| P9. System design | The Review iterations of the data phases, and *The platform at scale* |
| P10. Machine learning and AI | *Ask the documents*, *Better search*, *The feature platform* and *Data for AI* |
| P11. Behavioral questions and the staff level | *The platform at scale* and *Stories and leadership* |

### AI engineering

| Project of the bank | Where it lives here |
|---|---|
| P1. RAG over company documents | *Ask the documents* and *Better search* |
| P2. A lab on language model foundations, prompts and context | *Talk to a model*. The inside of a model is built in *Tokens and attention*, *Our own GPT* and *Inside modern language models* |
| P3. An agent with tools and MCP | *From chat to agent* and *The agent platform* |
| P4. An eval platform | *Prove it works* and *Quality in production* |
| P5. An inference service | *Talk to a model* for the first service, then *Fast and cheap: serving language models* |
| P6. A fine-tuning pipeline, and machine learning foundations | *Post-training: from a text predictor to an assistant*. The foundations are the phases of the ML and DL tracks |
| P7. A gateway, LLMOps and safety | *Running it for real* and *Safety and security* |
| P8. A portfolio of AI system designs, and backend | *The product* and *Backend and distributed systems* |
| P9. Coding gym | The Drill iterations, which are spread over the whole course, and *The coding rounds* |
| P10. The staff story: deep dive, behavior, leadership | *Stories and leadership* and *The capstone* |

### Machine learning engineering

| Project of the bank | Where it lives here |
|---|---|
| A. Coding gym | The Drill iterations, which are spread over the whole course, and *The coding rounds* |
| B. Machine learning from scratch | The `scratch` library: *Numbers, vectors and gradients*, *Lines and curves: linear models by hand*, *Is the model any good?*, *Trees, forests and boosting*, *The rest of the classic toolbox*, *Backpropagation and our own autograd* and *Making deep networks train* |
| C. Classic machine learning and statistics | *Is the model any good?*, *Trees, forests and boosting* and *Chance, statistics and the first experiment* |
| D. A GPT from scratch | *Tokens and attention*, *Our own GPT* and *Inside modern language models* |
| E. A small alignment project: LoRA and DPO | *Post-training: from a text predictor to an assistant* |
| F. RAG and evals | The assistant: *Ask the documents*, *Prove it works*, *Better search* and *Safety and security* |
| G. Serving a language model | *Fast and cheap: serving language models* |
| H. A recommender | *Recommendations I: finding candidates*, *Recommendations II: ranking* and *Recommendations III: a system that lives* |
| I. A portfolio of system designs | The design reviews that end many phases, such as *Review: design a video feed*, and *The ML design round* |
| J. A machine learning platform | *Ship the first model*, *Serving and safe releases*, *The feature platform* and *Monitoring, drift and retraining* |
| K. A/B tests and SQL | *Questions in SQL*, *Chance, statistics and the first experiment* and *Experiments in depth* |
| L. A bank of stories | *Stories and leadership* |

## Target repository layout

Folders appear when the first iteration needs them. This is the layout at the end:

```
orbit/
├── ROADMAP.md            # every iteration in one page (generated)
├── roadmap/              # the plan as data: stages, phases, iterations
├── questions/            # three banks of interview questions
├── iterations/           # the course: one page per iteration, grouped by phase
├── src/scratch/          # everything written by hand
│   ├── numbers/, linear/, tree/, classic/, metrics/, stats/, features/   # one folder per part
│   └── autograd/, nn/, text/, transformer/, tuning/, search/, recsys/, systems/, db/
├── src/orbit/            # the product's Python code
│   ├── data/             # loading, checks, the simulator that replays events
│   ├── pipelines/        # the code of the batch pipelines: checks, fetching, partitions, reports
│   ├── star/             # the shop as a star schema: dimensions, keys, history (SCD), kinds of fact table, bridges
│   ├── llm/              # the model client, exact output formats, the gateway
│   ├── retrieval/        # chunking, hybrid search, reranking
│   ├── text_to_sql/      # data questions: the safe SQL tool, the schema as context, examples, trusted answers
│   ├── evals/            # the exams of the assistant: the harness, the gate, the SQL exam
│   ├── agent/            # the agent loop, state, memory, safety checks
│   ├── tools/            # MCP servers: handbook search, data questions, orders, sandbox, Orbit's models
│   ├── api/              # the API service
│   ├── console/          # the back end of the Orbit console, Orbit's internal web page (one tab per part)
│   ├── features/         # feature definitions, the offline and the online store
│   ├── models/           # one folder per model: delivery, rides, fraud, recsys, search, ads
│   ├── gpt/              # our own GPT: the model, its training runs, post-training, generation
│   ├── training/         # the shared training loop, checkpoints, runs on several cards, fine-tuning
│   ├── serving/          # the model services, batching, the release pipeline
│   ├── observability/    # traces, the numbers we watch, drift, alarms
│   └── experiments/      # assignment of users, health checks, reading a result
├── pipelines/            # the nightly cron job (until Airflow), ingestion, stream consumers, Airflow DAGs, the knowledge and the training pipelines
├── warehouse/            # the dbt project: models, tests, definitions of numbers
├── evals/                # golden sets, graders, the eval harness, reports
├── gym/                  # the tasks you solve yourself: files with gaps, and their tests
├── labs/                 # the experiments, with their results
├── interview/            # one-page designs, stories, the sheet of coding patterns
├── infra/                # Compose files, dashboards, alarms, Kubernetes and infrastructure files
├── ui/                   # the console's page, the chat page and the demo page
├── tests/                # automatic tests: `scratch` against the libraries, and the product
├── scripts/              # small runnable scripts, and the tools that build and check the course
└── docs/                 # this page, decisions, question coverage, the glossary, the scoreboard, your notes
```
