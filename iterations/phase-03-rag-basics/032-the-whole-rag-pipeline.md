# 032 · The whole RAG pipeline

`AI` · `Build` · [Phase 03: Ask the documents](README.md) · 30 minutes

**Goal:** join the parts of this phase into one program with three commands: `index` (load the handbook, cut it into chunks, turn them into vectors, save them to a file), `ask` (find the best chunks for a question, fit them into a budget of tokens, let the model answer, and show where the answer came from) and `eval` (measure all of it on the thirty handbook questions). Measure how long each stage takes, what the index costs on disk, and how many chunks the prompt really needs.

**You will learn:** what a RAG pipeline is and which of its stages run once and which run for every question; what ingestion and indexing do, and why the index needs a card that says how it was built; what a retriever is as a part with a clear job; what a context budget is, how to fill it, and why it is counted in tokens, not in chunks; what the generator is; where the time of one answer goes; how to choose the number of chunks by measuring; why the store sits behind a small interface, and why every question is written to a log.

**Words you need first:**

- **RAG** (retrieval-augmented generation): find the text that holds the answer first, then let the model write the answer from it ('What RAG is, and the simplest one').
- **Chunk:** one piece of a handbook page, cut at its headings with a cap of 256 tokens, carrying its page, its heading path and its size ('Chunking'). A **token** is a small piece of text, a word or part of one, that a model reads as one unit.
- **Embedding:** a list of 1,024 numbers that Qwen3-Embedding-0.6B makes from a text, so that texts with a similar meaning get similar lists ('Embeddings: meaning as numbers'). **Search by meaning** compares the question's embedding with every stored one and returns the closest k, the **top-k** ('Search by meaning in NumPy').
- **Model server:** our program that keeps Qwen3-8B loaded and answers requests at a numbered door, the **port** ('Serve the model as an API'). `ModelClient` calls it and tries again when it fails ('A client that survives errors').
- **The handbook questions:** thirty questions with their right answers and pages in `evals/handbook_questions.json`, and an automatic check: an answer is right when it contains every required number or phrase ('What RAG is, and the simplest one').

> **From Olu, engineer on call:** Right now the assistant is four scripts and a lab, and only the person who wrote them knows in which order to run them. Last week a handbook page changed, and nothing told me that the search was still reading the old one. I want one program with three commands, build, ask and measure, that warns me when its index is out of date. And when an answer is wrong at night, I need to see which pieces of the handbook it read, without guessing.

## How to use this page

Everything for this iteration is on this one page. Work from top to bottom, and do not look at the answers before you have answered.

| Step | What you do | Time |
|---|---|---|
| [Quiz before](#quiz-before) | Answer 10 questions about earlier iterations, then check them | 5 min |
| [Theory](#theory) | Read the ideas behind this iteration | 5 min |
| [Practice](#practice) | Build the index, ask, read the pipeline, measure the budget, read the log | 10 min |
| [Quiz after](#quiz-after) | Answer 10 questions about what you did, then check them | 5 min |
| [Interview questions](#interview-questions) | Answer two out loud, then compare with the model answers | 5 min |
| [Finish](#finish) | Write down your scores and what you measured, and save your work | 2 min |
| [Answers](#answers) | All the answers, at the end of the page | |

## Quiz before

All 10 questions come back to what earlier iterations taught: the chunks and their metadata, the embeddings and their cache, the search by meaning and what it costs, when RAG is the right tool, how to time code honestly, all-or-nothing changes, and the fallback of our model client. Each one is marked *review* with the iteration it comes from. Write your answer on the **Your answer** line under each question, or run `uv run python scripts/quiz.py 032` to answer by clicking. Answer all 10 first, and only then check them in [Answers: quiz before](#answers-quiz-before) at the end of this page.

A few words used below: a **chunk** is one piece of a handbook page; an **embedding** is a list of numbers that stands for the meaning of a text; a **token** is a small piece of text that a language model reads as one unit.

**1.** *(review: 'Chunking')* Every chunk has an `id` such as `returns-and-refunds.md#4`. What is it made of?

- A. A hash (a short fingerprint) of the chunk's text
- B. The heading path above the chunk
- C. The file name of the page and the position of the chunk in that page (0 for the first)
- D. The number of tokens in the chunk

**Your answer:**

**2.** *(review: 'Chunking')* With structure-aware chunks (cut at the headings, with a size cap of 256 tokens), the chunks of *Returns and refunds* have from 45 to 202 tokens. Why are they not all the same size?

- A. The tokenizer counts tokens differently on each page
- B. Overlap adds a different number of tokens to each chunk
- C. The chunker makes every chunk as close to 256 tokens as it can, and fails on short pages
- D. A section that fits under the cap stays one chunk, whatever its size; only longer sections are split

**Your answer:**

**3.** *(review: 'Embeddings: meaning as numbers')* To save money, a team embeds its documents with one embedding model and its questions with a smaller one that also gives 1,024 numbers. What happens?

- A. The search returns noise: the numbers of two models mean different things, so both sides must come from the same model (only the instruction in front of questions differs)
- B. Nothing: two vectors of 1,024 numbers can always be compared
- C. The search gets faster and stays as good
- D. The cosine similarity is still right, only the dot product changes

**Your answer:**

**4.** *(review: 'Search by meaning in NumPy')* The cache of embeddings (`data/embeddings/`) finds the vector of a text by a hash of the model's name **and** the text. Why is the model's name part of it?

- A. To make the file smaller
- B. Because a hash needs at least two inputs
- C. So that the vectors of two different models are never mixed
- D. So that the cache is cleared every day

**Your answer:**

**5.** *(review: 'Search by meaning in NumPy')* Brute-force search over a million vectors took 91 ms. Orbit wants a thousand questions a second over such a collection. What is the usual shortcut, and what does it give up?

- A. Sorting the vectors once, so that a search reads only the first one
- B. Shorter questions, so that the question's vector has fewer numbers
- C. A bigger graphics card, which makes brute force free
- D. An approximate index, which looks at a small part of the vectors and accepts that it misses a true neighbor now and then

**Your answer:**

**6.** *(review: 'What RAG is, and the simplest one')* When is RAG the wrong tool?

- A. When the answer is a number that must be computed from a database, such as "how many orders were late last month?": there the model should write a query
- B. When the documents change often
- C. When the answer must show its source
- D. When different people may see different documents

**Your answer:**

**7.** *(review: 'Chunking')* A `Chunk` keeps a field `tokens`, for example 125. In the table of metadata of 'Chunking', what is that field for?

- A. To order the chunks in the page
- B. To fit chunks into a budget of prompt tokens
- C. To filter chunks by who may read them
- D. To cite the source of an answer

**Your answer:**

**8.** *(review: 'How fast is your code?')* A script times a search function. Inside the timed part, it also builds 100,000 made-up ids and prints the result. Which rule of honest timing does it break?

- A. Use the right clock
- B. Report the median
- C. Time only the thing: make the input before the clock starts, and do not print inside the timed part
- D. Make each timing long enough

**Your answer:**

**9.** *(review: 'Transactions and isolation')* A transaction (a group of changes saved together) changes four rows, and the program crashes after the second change. What does **atomicity** promise?

- A. The two changes that were made stay, the other two are lost
- B. All or nothing: the database throws the first two changes away, as if the transaction never started
- C. The database finishes the last two changes by itself
- D. Other connections see the two changes until the program comes back

**Your answer:**

**10.** *(review: 'A client that survives errors')* `ModelClient(fallback=ModelClient(server=...))` gives the client a **fallback**. What is it, and what is its trade-off?

- A. A second server or model that is asked when the first one gives up; its answers may differ (it may be smaller or more expensive), so they must be measured, not assumed
- B. A copy of the last answer, sent again when the server fails; it is always right
- C. A longer timeout for the second attempt; it makes every call slower
- D. A list of status codes that are never retried; it hides errors

**Your answer:**

**Done?** Check yourself in [Answers: quiz before](#answers-quiz-before), then come back and read the theory.

## Theory

What a RAG pipeline is, its two halves and five stages, what each stage does and costs on our server, how to fill a context budget, and what an engineer on call needs from it. Every new word is explained the first time it appears. All numbers come from the program of this iteration, [`src/orbit/retrieval/pipeline.py`](../../src/orbit/retrieval/pipeline.py), run on our server with Qwen3-8B and Qwen3-Embedding-0.6B on one Tesla V100 graphics card.

### 1. From parts to a pipeline

A **pipeline** is a chain of steps in which the output of one step is the input of the next, like an assembly line in a factory: one station cuts, the next one paints, the next one packs. A **RAG pipeline** is the chain that turns a folder of documents and a question into an answer.

This phase has built every station on its own: the loader of the handbook and the first prompt ('What RAG is, and the simplest one'), the embedding model and its cache ('Embeddings: meaning as numbers'), the search in NumPy ('Search by meaning in NumPy'), the chunker ('Chunking'). Each was run by its own script, and the chunks of the chunking lab were embedded inside the lab. Nothing connected them, and nothing remembered which chunks had been embedded with which settings. This iteration connects them into one program, without copying any of them: `pipeline.py` imports the loader, the chunker, the embedder, the search and the model client.

A restaurant kitchen works the same way. In the morning, before any guest arrives, the cooks wash and cut the vegetables and put them into labelled boxes (the **prep**). When a guest orders, a cook takes the right boxes, puts a plate together and cooks it while the guest waits. The RAG pipeline has the same two halves:

```
Before any question (once, and again when a page changes):         command "index"
  1. ingestion   read the pages with their facts           19 pages
  2. indexing    chunk -> embed -> write to the store      108 chunks, 108 vectors, one file

For every question (while the customer waits):                      command "ask"
  3. retriever   embed the question -> the k closest chunks           44 ms + 0.1 ms
  4. budget      keep the best chunks that fit into N tokens          a few ms
  5. generator   prompt = instructions + kept chunks + question
                 -> the model writes the answer                       about 1.6 s
  -> the answer, the chunks it read, the time of each stage, one line in the log
```

The first half is often called **offline** (it runs when nobody waits) and the second **online** (it runs while someone waits). The offline half can be slow and thorough; the online half must be fast. The rest of this theory goes through the five stages.

### 2. Ingestion and indexing: the half before any question

**Ingestion** is reading the documents into the system, with their facts: here, `ingest()` calls `load_handbook()` and gets 19 pages, each with its title, its text and its facts line (who may read it, who owns it, when it last changed). In a company, ingestion also means fetching documents from wherever they live (a wiki, a shared drive, a ticket system) and turning PDFs or web pages into text; our handbook is already Markdown (plain text in which "## " starts a heading), so ingestion is one function.

**Indexing** is turning the documents into something a search can use quickly, as the index at the back of a book turns 300 pages into a list you can look up. `build_index()` does three things:

1. **Chunk** the pages with the product's choice of 'Chunking': at the headings, with a cap of 256 tokens. 19 pages give 108 chunks, 11,166 tokens in all.
2. **Embed** each chunk's `search_text()`, its heading path followed by its text, with Qwen3-Embedding-0.6B: 108 vectors of 1,024 numbers.
3. **Write** the chunks and their vectors into a **store**: the place where they are kept between runs.

How long it takes, measured with `index --no-cache` (every chunk embedded again; three runs):

| Stage | Seconds (runs 1, 2, 3) |
|---|---|
| Load the embedding model | 12.20, 12.23, 12.18 |
| Load the tokenizer (the program that cuts text into tokens) | 0.35, 0.35, 0.35 |
| Cut 19 pages into 108 chunks | 0.09, 0.09, 0.09 |
| Embed 108 chunks | 1.25, 1.13, 1.10 |
| Write the file | under 0.01 |
| **All together** | **13.89, 13.79, 13.71** |

Nine tenths of the time is **loading** the model (reading 1.2 GB of weights and starting the libraries), not using it. Embedding 108 chunks takes about a second, about 10 ms a chunk (the graphics card embeds them in groups of 8). Without `--no-cache`, `index` reads and fills the cache of embeddings; once the chunks are in it, the embedding takes **0.00 s**: every chunk's text is found in the cache of 'Search by meaning in NumPy', found by a hash of the model's name and the text. Change one section of one page, and only the chunks whose text changed are embedded again.

**The index on disk.** The store of this iteration, `FileStore`, writes one `.npz` file (NumPy's format: several arrays in one zip file), `data/rag/handbook_index.npz`, and a small card next to it. The file has **752 kB**:

> size of the vectors = chunks × numbers per vector × bytes per number = 108 × 1,024 × 4 = 442,368 bytes

Read it as "the number of chunks times 1,024 numbers times 4 bytes", because each number is a float32 (a decimal number stored in 4 bytes). That is 442 kB. The other 309 kB are the chunks themselves (their text and metadata) as one JSON text (JSON is a plain text format for data) of 77,252 characters. NumPy stores text with **4 bytes per character**, so 77 kB of text take 309 kB: a small surprise worth knowing before a collection grows to millions of chunks. The vectors grow with the number of chunks; at a million chunks they alone would be 4.1 GB, the number 'Search by meaning in NumPy' measured.

**The index card.** Next to the file, `handbook_index.json` says how the index was built:

```json
{
  "embedding_model": "Qwen3-Embedding-0.6B",
  "strategy": "sections",
  "size": 256,
  "handbook": "be591142084a2147",
  "built": "2026-12-25T19:59:42+00:00",
  "chunks": 108,
  "dim": 1024
}
```

`handbook` is a **fingerprint** of the whole handbook: a hash of every page's name and text, cut to 16 characters. Change one comma on one page and the fingerprint changes. Every `ask` and `eval` compares the card with the handbook as it is now and with the embedding model it uses, and prints a warning when they differ: "the handbook changed since the index was built: run the index command". That is Olu's alarm. Without it, the assistant keeps answering from the old rules, in the same calm voice, and nobody notices; the plan's chain *The assistant's knowledge base* replaces this hand-run command with a scheduled pipeline ('The knowledge pipeline') and then with updates within minutes.

The file is written under another name and then renamed into place, so a program that reads it never sees half an index: an all-or-nothing change, the same promise as the atomicity of a database transaction. The card is written last, so a card always describes a complete index.

**A store behind an interface.** The pipeline uses the store through three methods only: `write(chunks, vectors, info)`, `search(vector, k)` and `info()`. A list of methods that a class promises to have is an **interface**; in [`store.py`](../../src/orbit/retrieval/store.py) it is written down as `ChunkStore`. A wall socket is an interface: any lamp with the right plug fits, whatever wires are behind the wall. 'Keep the vectors in a database' will write a second store with the same three methods that keeps the vectors in PostgreSQL, and `pipeline.py` will not change.

### 3. The retriever: the best chunks for one question

The **retriever** is the part of a RAG system that finds the text most likely to answer a question ('What RAG is, and the simplest one' named it). In the pipeline it is a small class with one job, `Retriever.retrieve(question, k)`:

1. Embed the question, with the instruction of the model card in front ("Instruct: Given a web search query, retrieve relevant passages that answer the query"); the chunks were embedded without it.
2. Ask the store for the k chunks with the highest cosine similarity: one matrix-vector product of the 108 × 1,024 table with the question's vector, then the top k.

Measured on the thirty questions (medians, four runs): **embedding the question takes about 44 ms**, the **search about 0.1 ms**. With 108 chunks instead of 19 pages, the search is still over three hundred times cheaper than embedding the question. The first question after a start is much slower (the model loads: about 10 s), so `ask` and `eval` send one warm-up question first and do not count it.

The retriever returns **hits**: each one a chunk with its score (the cosine) and its **rank** (1 is the best). For "How much does it cost to send back an item I no longer want?":

```
rank  chunk                          cosine
 1    returns-and-refunds.md#4       0.639   Change-of-mind returns > What a return costs
 2    damaged-and-wrong-items.md#5   0.638   Large items
 3    seller-rules.md#5              0.605   Returns, damaged items and who pays
 ...
10    returns-and-refunds.md#0       0.546
```

The right chunk is first, but only by 0.001: the scores of a search by meaning are close together, which is one reason to give the model more than one chunk.

### 4. The context budget: how many chunks go into the prompt

The **context** is the text the model reads before it answers; in RAG, the retrieved chunks. The **context budget** is the most tokens that the chunks may take in the prompt. Why a budget in tokens, and not "the best 5 chunks"? Because chunks have different sizes. In the prompt, a chunk of our handbook costs from 55 to 284 tokens (median 121), so on the thirty questions "the best 5 chunks" took from 499 to 1,027 tokens, twice as much for one question as for another. Money, time and the context window are all counted in tokens, so the limit is set in tokens. A suitcase works the same way: an airline does not limit you to "five things", it limits the weight.

**What a chunk costs.** Each kept chunk goes into the prompt labelled with where it came from:

```
<chunk id="returns-and-refunds.md#4" page="returns-and-refunds.md">
Returns and refunds > Change-of-mind returns > What a return costs
### What a return costs

**Since 1 March 2026, a change-of-mind return costs R$ 19.90**, taken from the refund. ...
</chunk>
```

The tags are **delimiters** ('Prompting techniques'): they show where a chunk starts and ends. The labels (the chunk's id, its page and its heading path) let the model, and the person who reads the log, say where a fact came from. They are not free: this chunk has 125 tokens of text and costs **165** in the prompt. Over the 108 chunks, the labels add from 24 to 46 tokens to each (median 34). `fit_budget()` counts the whole labelled text with Qwen3's tokenizer, plus 2 tokens for the blank line between chunks.

**How the budget is filled.** Walk down the hits, best first. Keep a chunk if it still fits; skip it if it does not, and go on, because a smaller chunk further down may still fit. As a rule:

> keep chunk i if used + cost(i) ≤ budget, and then used = used + cost(i)

Read it as "keep the chunk if the tokens used so far plus its cost are at most the budget; then add its cost to the tokens used". `used` starts at 0. A worked example with the question about the return fee, a budget of 1,000 tokens and the ten best chunks:

| Rank | Chunk | Cost | used + cost | Kept? | Used after |
|---|---|---|---|---|---|
| 1 | returns-and-refunds.md#4 | 165 | 165 | yes | 165 |
| 2 | damaged-and-wrong-items.md#5 | 112 | 277 | yes | 277 |
| 3 | seller-rules.md#5 | 172 | 449 | yes | 449 |
| 4 | returns-and-refunds.md#5 | 220 | 669 | yes | 669 |
| 5 | returns-and-refunds.md#9 | 85 | 754 | yes | 754 |
| 6 | damaged-and-wrong-items.md#1 | 208 | 962 | yes | 962 |
| 7 | damaged-and-wrong-items.md#6 | 113 | 1,075 | no | 962 |
| 8 to 10 | ... | 146, 148, 188 | over 1,000 | no | 962 |

Six chunks, 962 tokens of context, and the prompt the server counted had 1,033 tokens (the system message, the instruction and the question add about 70). The kept chunks stay in the order of the search, best first. (Another choice would be to put them back in the order of the page; 'Lost in the middle', from 'Messages, roles and the context window', says that a model reads the start and the end of a long prompt best, so the best chunk goes first.)

Skipping and going on has a price, and the measurement found it. With a budget of 300 tokens, for "How long does delivery usually take to the Northeast of Brazil?", the first chunk (116 tokens) fitted; the second, `shipping-regions.md#1`, the section with the table of delivery times (281 tokens), did not fit any more and was skipped; the third (136) fitted. The answer was in the skipped chunk, and the model answered "it generally takes longer compared to other regions", without a number. The rule never breaks the budget, and it keeps the better chunks first, but it can let a smaller, worse chunk in instead of the big one with the answer. Stopping at the first chunk that does not fit would have the same miss here: the answer was over the budget either way. **The budget must be large enough for the answer's chunk plus the chunks above it.**

The retriever's k stays as a second limit: it decides how many candidates the budget can choose from. The pipeline's settings are written as "k/budget": `10/1000` means "the ten best chunks, as many as fit into 1,000 tokens", and a plain `5` means "the five best, no budget".

### 5. The generator: the prompt and the model

The **generator** is the part of RAG that writes the answer: a prompt and a language model. `build_rag_messages()` builds two messages. The system message is the one of 'What RAG is, and the simplest one' ("You are the customer support assistant of Orbit ... Answer the question in one to three sentences."). The user message holds the kept chunks, then "Answer from the handbook pieces above." and the question. The call goes through `ask()` of `simple_rag.py`, with `ModelClient`: temperature 0 (greedy decoding: always the most likely next token, so the same question gives the same answer and the settings can be compared), at most 200 tokens of answer.

This prompt still lets the model guess when the chunks do not hold the answer, as the Northeast question showed, and it asks for no citations. That is on purpose: 'Grounded answers and citations' changes the prompt, and measures the change against this one. What this pipeline already gives back is **where the answer came from**: `ask` prints the page and heading path of every chunk the model read.

Generating is by far the slowest stage: **about 1.6 seconds** of the 1.7 seconds of a whole answer. Reading the prompt is fast (the **prefill**, one pass over all its tokens); writing is one token at a time. So the context budget changes the time only a little: 1,000 tokens of context instead of 500 cost about 0.1 s more, but twice the input tokens, which a model service charges for.

### 6. Measuring the whole pipeline

`eval` asks every one of the 30 answerable questions in each setting and prints one line per question: right or wrong by the automatic check, **in prompt** (did a kept chunk from the right page hold the answer? the `answer@k` of 'Chunking', for the chunks that passed the budget), the tokens and the ids of the chunks. The summary. The right answers and the tokens were the same in every run (greedy decoding); the times are medians over the questions, then the median of four runs (three for the settings 1 and 2). The same setting differed by up to 0.2 s between runs, so a difference under about 0.1 s is noise: `10/1500` coming out faster than `10/1000` is such noise, plus answers of different lengths.

| Setting | Right | Answer in prompt | Chunks kept | Context tokens | Prompt tokens | Time per answer |
|---|---|---|---|---|---|---|
| 1 | 28 of 30 | 28 | 1 | 140 | 220 | 1.53 s |
| 2 | 30 of 30 | 30 | 2 | 300 | 377 | 1.53 s |
| 3 | 30 of 30 | 30 | 3 | 456 | 531 | 1.56 s |
| 5 | 30 of 30 | 30 | 5 | 780 | 848 | 1.67 s |
| 10 | 30 of 30 | 30 | 10 | 1,524 | 1,590 | 1.71 s |
| 10/300 | 28 of 30 | 28 | 2 | 262 | 340 | 1.56 s |
| 10/500 | 30 of 30 | 30 | 3 | 459 | 535 | 1.65 s |
| **10/1000** | **30 of 30** | **30** | **6** | **952** | **1,020** | **1.76 s** |
| 10/1500 | 30 of 30 | 30 | 9 | 1,392 | 1,460 | 1.71 s |

The time of one answer, split by stage (setting 10/1000, medians over the 30 questions, then over the four runs):

| Stage | Time |
|---|---|
| Embed the question | 44 ms |
| Search 108 vectors | 0.13 ms |
| Fit the budget (count the tokens of 10 chunks) | 4 ms |
| Generate the answer | 1.72 s |
| **The whole answer** | **1.76 s** |

What the tables say:

- **The search is nearly perfect on these questions.** Over all 108 chunks, the first chunk that holds the answer was at rank 1 for 28 questions and at rank 2 for two (question 8, the late parcel, and question 12, the Northeast). So one chunk got 28 of 30, two chunks got 30.
- **Every wrong answer had a prompt without the answer.** The columns "right" and "answer in prompt" are equal in every row: when the right chunk reached the model, it answered right; when it did not, it failed. These failures are **retrieval failures**, and the log shows them. 'Why RAG fails' makes this split its main tool.
- **The deepest answer needed 448 tokens** of context (question 8: rank 1 cost 166, rank 2 with the answer 282). That is why 300 tokens lost two questions and 500 lost none.
- **More chunks did not hurt here.** Ten chunks (1,590 prompt tokens) got the same 30 as two. They cost three times the tokens and a little time.
- **The generator is almost all of the time.** The retriever and the budget together take under 50 ms of 1.76 s.

**The product's choice: `10/1000`**, the default of `ask` and `eval`. Why not 500, which also got 30 of 30 at half the tokens? Because the margin is thin: the deepest answer needed 448 tokens, and these thirty questions each have one fact in one chunk. Questions with two facts, look-alike rules and the harder questions of 'Build a golden set' will need more. A thousand tokens is about the price of one whole page in 'What RAG is, and the simplest one' (904 tokens) and close to 'Chunking''s five chunks (811), twice the deepest need measured here, and less than a tenth of the whole handbook's 12,108 tokens. When the question set grows, run `eval --settings 3,5,10/500,10/1000,10/1500` again and move the default if the numbers say so.

### 7. What the engineer on call needs: the log

Every answer adds one line to `data/rag/answers.jsonl`. The format is **JSON Lines**: one JSON record per line, so the file can grow forever and be read line by line. A line holds the time, the question, the settings, **every retrieved chunk** (id, rank, cosine, and whether the budget kept it), the context and prompt tokens, the time of each stage and the answer. For the Northeast question at 300 tokens:

```json
{"question": "How long does delivery usually take to the Northeast of Brazil?", "k": 10, "budget": 300,
 "retrieved": [{"id": "shipping-regions.md#0", "rank": 1, "score": 0.7394, "used": true},
               {"id": "shipping-regions.md#1", "rank": 2, "score": 0.7359, "used": false},
               {"id": "shipping-regions.md#4", "rank": 3, "score": 0.673, "used": true}, ...],
 "context_tokens": 252, "prompt_tokens": 328, "answer": "The delivery time to the Northeast of Brazil depends on ..."}
```

At night, Olu reads that the right chunk was found at rank 2 and **dropped by the budget**: not a search problem, not a model problem, a setting. Without the log, the only evidence would be the wrong answer. The log keeps the skipped chunks too, because "found but not used" and "not found" need different fixes.

### Key terms

| Term | Meaning |
|---|---|
| **RAG pipeline** | The chain of steps that turns documents and a question into an answer: ingestion, indexing, retrieval, the context budget, generation |
| **Ingestion** | Reading the documents into the system, with their facts (title, audience, owner, date) |
| **Indexing** | Turning the documents into something searchable: cutting them into chunks, embedding them, writing them into a store |
| **Offline and online** | The half of a system that runs when nobody waits (indexing), and the half that runs while someone waits (answering) |
| **Index card** | The facts written next to an index: the embedding model, the chunking, the number of chunks, a fingerprint of the documents |
| **Fingerprint** | A short hash of a whole document set; it changes when any page changes, so a stale index can be detected |
| **Stale index** | An index built from an older version of the documents, which answers with old rules |
| **Store** | The place where the chunks and their vectors are kept between runs; here a file, later a database |
| **Interface** | A list of methods a class promises to have; code that uses only them works with any class that keeps the promise |
| **Retriever** | The part of a RAG system that finds the chunks most likely to answer a question |
| **Hit** | One search result: a chunk, its score and its rank |
| **Context budget** | The most tokens the retrieved chunks may take in the prompt |
| **Generator** | The part of RAG that writes the answer: the prompt and the language model |
| **JSON Lines** | A log format with one JSON record per line |

### Common mistakes

- Choosing "top 5" without looking at sizes. Our chunks cost from 55 to 284 tokens each in the prompt; a budget in tokens is the limit that matters for money, time and the context window.
- Forgetting the labels in the budget. Page, id and heading path add a median of 34 tokens to each chunk here: the labels of all 108 chunks add up to 3,661 tokens.
- A budget smaller than the answer's chunk plus the chunks above it. At 300 tokens, the table with the delivery times (281 tokens) was skipped and the model answered without a number.
- Building the index and never checking it against the documents. Without the fingerprint on the card, a changed page goes unnoticed, and the assistant quotes an old rule.
- Mixing embedding models: an index built with one model and questions embedded with another. The card names the model, and the pipeline warns.
- Timing the first question after a start. It includes loading the model (about 10 s here); warm up first, then measure.
- Optimizing the search first. The search took 0.13 ms of 1.76 s; the model's writing took 1.72 s.
- Logging only the answer. Log every retrieved chunk with its rank, score and whether it was used, or you cannot tell a search failure from a budget or a model failure.
- Copying the code of each part into the pipeline. Import the parts: one chunker, one embedder, one search, used by the labs and the product alike.
- Calling the store's file format directly from the pipeline. Behind an interface, the file can become a database without touching the pipeline.

### Read more

- The paper of this phase: Patrick Lewis and others, [*Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks*](https://arxiv.org/abs/2005.11401) (2020). Its first figure is this pipeline: a retriever, an index of documents, a generator.
- Yunfan Gao and others, [*Retrieval-Augmented Generation for Large Language Models: A Survey*](https://arxiv.org/abs/2312.10997) (2023): the stages of a RAG pipeline and the many ways each one is improved. Read its overview of "naive RAG" (the pipeline of this page).
- Nelson F. Liu and others, [*Lost in the Middle: How Language Models Use Long Contexts*](https://arxiv.org/abs/2307.03172) (2023): why more retrieved text is not always better, and why the order of the chunks matters.
- The [JSON Lines](https://jsonlines.org/) format: one record per line.

## Practice

You need **two terminals** (text windows where you type commands): one for the model server, which keeps running, and one for the pipeline. In both, go to the project folder: `cd ~/orbit`. The embedding model and the model server share GPU 0 (the first graphics card): together they used 18.5 GB of its 32 GB in our runs (17.0 GB the server, 1.5 GB the embedding model).

### 1. Build the index (2 min)

The file [`src/orbit/retrieval/pipeline.py`](../../src/orbit/retrieval/pipeline.py) is the whole pipeline, and its command `index` is the half before any question. Run it three times: first without the cache of embeddings (every chunk embedded again, the timing of theory part 2), then twice with it (the first of these fills the cache, if no earlier run did; the second finds every chunk there):

```bash
CUDA_VISIBLE_DEVICES=0 uv run python -m orbit.retrieval.pipeline index --no-cache
CUDA_VISIBLE_DEVICES=0 uv run python -m orbit.retrieval.pipeline index
CUDA_VISIBLE_DEVICES=0 uv run python -m orbit.retrieval.pipeline index
```

(`CUDA_VISIBLE_DEVICES=0`: use only GPU 0. `python -m orbit.retrieval.pipeline` runs the file as a program.) What we got the first time:

```
19 pages -> 108 chunks, 11,166 tokens, 1024 numbers per vector
  ingest                    0.00 s
  load embedding model     12.18 s
  load tokenizer            0.35 s
  chunk                     0.09 s
  embed                     1.10 s
  write                     0.00 s
  total                    13.71 s
Index: /home/ztadmin/orbit/data/rag/handbook_index.npz and its card, 752 kB on disk
```

The third time, `embed` shows 0.00 s: every chunk came from the cache. Open the card, `data/rag/handbook_index.json`, and find the fingerprint of the handbook and the name of the embedding model.

### 2. Ask a question (2 min)

In the first terminal, start the model server and wait for `Application startup complete.` (about 20 seconds):

```bash
CUDA_VISIBLE_DEVICES=0 uv run uvicorn orbit.serving.llm_server:app --port 8000
```

(**uvicorn** is the program that runs the server at door number 8000, the port.) In the second terminal, ask:

```bash
CUDA_VISIBLE_DEVICES=0 uv run python -m orbit.retrieval.pipeline ask "How much does it cost to send back an item I no longer want?"
```

What we got:

```
(start-up, not counted below: 10.2 s)
Since 1 March 2026, returning an item you no longer want costs R$ 19.90, which is deducted from your refund. However, Gold members and returns for broken or wrong items are free.

Read from:
   1. returns-and-refunds.md · Change-of-mind returns > What a return costs  (cosine 0.639)
   2. damaged-and-wrong-items.md · Large items  (cosine 0.638)
   3. seller-rules.md · Returns, damaged items and who pays  (cosine 0.605)
   4. returns-and-refunds.md · How to return an item  (cosine 0.598)
   5. returns-and-refunds.md · When and how the money comes back > Delivery fees  (cosine 0.587)
   6. damaged-and-wrong-items.md · The time limit: 90 days  (cosine 0.582)
Found but over the budget: damaged-and-wrong-items.md#6, returns-and-refunds.md#2, cancellations.md#2, returns-and-refunds.md#0

962 context tokens, 1033 prompt tokens
embed question: 56.1 ms  search: 0.1 ms  budget: 6.4 ms  generate: 3009.4 ms  total: 3072.1 ms
```

This is the milestone of the phase: the assistant answers from the handbook and shows where it found the answer. Add `--show-context` to see the whole prompt, with the six labelled chunks, and `--setting 10/300` to see the budget at work. (The time of one question varies: this answer took 3.0 s to generate, the median over the thirty questions is 1.7 s.)

### 3. Read the pipeline (2 min)

Open `pipeline.py` and find the five stages, each a short function or class:

- `ingest()` and `build_index()`: the half before any question. `build_index()` chunks with `chunk_pages()` of 'Chunking', embeds `chunk.search_text()` with the embedder of 'Search by meaning in NumPy', and calls `store.write()`. It returns an `IndexReport` with the seconds of each stage.
- `check_index()`: the fingerprint and the model name on the card, against the handbook and the embedder of now.
- `Retriever.retrieve()`: embed the question, `store.search()`, the time of each.
- `format_chunk()` and `fit_budget()`: the labels and the rule of theory part 4, in eight lines.
- `build_rag_messages()` and `RagPipeline.answer()`: the generator, and the whole chain, which returns a `RagAnswer` (the text, the chunks used, the chunks retrieved, the tokens, the seconds) and writes the log.

Then open [`src/orbit/retrieval/store.py`](../../src/orbit/retrieval/store.py): the interface `ChunkStore` (three methods), and `FileStore`, which keeps everything in one `.npz` file through the `VectorIndex` of 'Search by meaning in NumPy'.

### 4. Measure the budget (3 min)

`eval` asks the 30 answerable questions in each setting you give it: "3" for the three best chunks, "10/300" for the ten best, as many as fit into 300 tokens. Three settings take about 3 minutes:

```bash
CUDA_VISIBLE_DEVICES=0 uv run python -m orbit.retrieval.pipeline eval --settings 3,10/300,10/1000
```

The full measurement of theory part 6, nine settings, takes about 8 minutes:

```bash
CUDA_VISIBLE_DEVICES=0 uv run python -m orbit.retrieval.pipeline eval --settings 1,2,3,5,10,10/300,10/500,10/1000,10/1500
```

The rows we got for these three settings (from our first full run; the times move by up to 0.2 s from run to run):

```
 setting  right in prompt chunks context prompt embed ms search ms budget ms generate s total s
       3  30/30     30/30      3     456    531     43.2      0.10      1.46       1.49    1.54
  10/300  28/30     28/30      2     262    340     43.0      0.13      4.06       1.52    1.57
 10/1000  30/30     30/30      6     952   1020     43.0      0.13      4.04       1.73    1.77
```

Find the two wrong lines of `10/300` above the table: questions 8 and 12, both with `in prompt: NO`.

### 5. Read the log, and run the tests (1 min)

The last line of the log, printed readably by Python's `json.tool`:

```bash
tail -n 1 data/rag/answers.jsonl | python3 -m json.tool
```

Find `retrieved`: every chunk the retriever brought, with `used: false` for those the budget skipped. Then the tests, which need no model, no graphics card and no database (a fake embedder makes vectors from words, a fake client answers with a fixed text, and made-up pages are written to a temporary folder):

```bash
uv run pytest tests/test_retrieval_pipeline.py
```

The 15 tests check that a chunk survives the trip to the file and back, that the card names the model and the handbook's fingerprint, that a changed page or another model brings a warning, that the budget is never exceeded and keeps the search order, that a too-big chunk is skipped and a smaller one after it still fits, that the prompt holds the labelled chunks before the question, and that the log holds every retrieved chunk. Stop the server in the first terminal with Ctrl+C.

### What you built

- **Orbit's RAG pipeline**, `src/orbit/retrieval/pipeline.py`, with three commands: `index`, `ask` and `eval`. It reuses the loader, the chunker, the embedder, the search and the model client of the phase.
- **A store behind an interface**, `src/orbit/retrieval/store.py`: `ChunkStore` (write, search, info) and `FileStore`, one `.npz` file and its card, ready to be swapped for PostgreSQL.
- **An index with a card**: 108 chunks, 752 kB, built in 13.7 s (12.2 s of it loading the model), with a fingerprint that warns when the handbook changes.
- **A log of every answer**, `data/rag/answers.jsonl`, with every retrieved chunk and whether it was used.
- **The numbers for Olu:** 30 of 30 right with the default `10/1000` (6 chunks, 1,020 prompt tokens, 1.76 s per answer, 1.72 s of it the model); 28 of 30 with one chunk or a budget of 300 tokens, both failures with the answer missing from the prompt.

## Quiz after

Ten questions about what you just did and saw. A few words used in them: a **chunk** is one piece of a handbook page; the **index** is the chunks and their vectors in a file; the **retriever** finds the best chunks for a question; the **context budget** is the most tokens the chunks may take in the prompt; the **generator** is the prompt and the model that write the answer. Answer all 10, then check them in [Answers: quiz after](#answers-quiz-after).

**1.** Which stages of the pipeline run once, before any question, and which run for every question?

- A. All five stages run for every question
- B. The retriever runs once; ingestion and indexing run for every question
- C. Only the generator runs for every question
- D. Ingestion and indexing run once (and again when a page changes); the retriever, the budget and the generator run for every question

**Your answer:**

**2.** Building the index took 13.7 seconds without the cache. Where did the time go?

- A. Cutting 19 pages into 108 chunks, about 12 seconds
- B. Loading the embedding model, about 12.2 seconds; embedding the 108 chunks took about 1.1 seconds
- C. Writing the file, because NumPy compresses it
- D. Loading the tokenizer, about 12 seconds

**Your answer:**

**3.** The vectors of the index take 108 × 1,024 × 4 = 442,368 bytes, but the file has 752 kB. Where are the other 309 kB?

- A. In a second copy of the vectors, kept for safety
- B. In the cache of embeddings, which the file includes
- C. In the chunks themselves, their text and metadata as one JSON text of 77,252 characters, which NumPy stores with 4 bytes per character
- D. In the model's weights, which the index needs

**Your answer:**

**4.** With the default setting, one answer took 1.76 s: 44 ms to embed the question, 0.13 ms to search, 4 ms for the budget, 1.72 s to generate. Olu wants faster answers. Where do you look first?

- A. At the search: a faster vector index would save the most
- B. At the generator: writing the answer is almost all of the time; a shorter answer, a faster server or a smaller model would help, the search would not
- C. At the budget: counting tokens is the slowest stage
- D. At embedding the question: it is half the time

**Your answer:**

**5.** With a budget of 300 tokens, the model answered the Northeast question without a number. The log shows `shipping-regions.md#1` at rank 2 with `used: false`. What happened?

- A. The chunk with the table of delivery times (281 tokens) did not fit after the first chunk (116), so the budget skipped it and let a smaller chunk in; the answer never reached the model
- B. The search did not find the right chunk
- C. The model read the table and ignored it
- D. The index was stale

**Your answer:**

**6.** A budget of 500 tokens; the best three chunks cost 208, 320 and 150 tokens. Which chunks does `fit_budget()` keep, and how many tokens do they use?

- A. The first and the third: 208 fits, 208 + 320 = 528 does not, 208 + 150 = 358 does; 358 tokens
- B. The first two, 528 tokens: the budget may be passed by one chunk
- C. Only the first, 208 tokens: the walk stops at the first chunk that does not fit
- D. All three, 678 tokens

**Your answer:**

**7.** Why is the context budget counted in tokens and not as "the best 5 chunks"?

- A. Because the model server refuses more than 5 chunks
- B. Because chunks differ in size (55 to 284 tokens each in our prompts), so the best 5 chunks took from 499 to 1,027 tokens on our questions; money, time and the context window are all counted in tokens
- C. Because tokens are faster to count than chunks
- D. Because the embedding model reads tokens

**Your answer:**

**8.** The pipeline uses the store only through `write()`, `search()` and `info()`. Why?

- A. Because NumPy files have only these three functions
- B. To make the search faster
- C. So that 'Keep the vectors in a database' can put a PostgreSQL store with the same three methods in place of the file, and the pipeline does not change
- D. Because the tests need it

**Your answer:**

**9.** A handbook page is edited after the index was built. What does the pipeline do, and why does it matter?

- A. Nothing: the index notices the change by itself and updates
- B. It refuses to answer until someone deletes the file
- C. It embeds the changed page during the question
- D. The fingerprint of the handbook on the card no longer matches, so `ask` warns "the handbook changed since the index was built"; without that, the assistant would keep answering from the old rule

**Your answer:**

**10.** In every setting, the number of right answers equalled the number of prompts that held the answer. What does that tell you, and which part of the pipeline let you see it?

- A. The model is perfect; the eval's "right" column
- B. The automatic check is broken; the scores
- C. The budget is too large; the prompt tokens
- D. Every failure was a retrieval failure (the answer never reached the model); the per-question check "in prompt" and the log of every retrieved chunk show it

**Your answer:**

**Done?** Check yourself in [Answers: quiz after](#answers-quiz-after).

## Interview questions

After this iteration you can answer these. Pick two, say your answer out loud in under 2 minutes, then compare with the [model answers](#answers-interview-questions) at the end of this page.

A few words appear in almost every question:

- **RAG** (retrieval-augmented generation): find the text that holds the answer first, put it into the prompt, then let the model write the answer from it.
- **Chunk:** one piece of a document, searched on its own; an **embedding** is a list of numbers that stands for its meaning.
- **Context budget:** the most tokens (small pieces of text) the retrieved chunks may take in the prompt.

### Coding

**1. Write a minimal RAG pipeline while I watch.**

*Think of the two halves, the five steps, what each function takes and returns, and what you would say about each choice while you type.*

### AI engineering

**2. How many chunks do you put into the prompt? How do you set the token budget for the context?**

*Think of chunks of different sizes, of the labels, of the deepest rank that held an answer, of what more chunks cost, and of how you would measure it.*

**3. What are the stages of a RAG pipeline, and which run offline and which online?**

*Think of the kitchen: the prep in the morning and the cooking to order. Name what each stage takes in, gives out and costs.*

**4. Where does the time of a RAG answer go, and how would you make it faster?**

*Think of the four stages you timed, which one is almost all of it, and what changes each one.*

### Data engineering

**5. How do you keep a RAG index in step with the documents?**

*Think of the card, the fingerprint, the cache of embeddings, writing all or nothing, and what a scheduled pipeline adds.*

### From the question banks

The folder [questions/](../../questions/) holds three lists of interview questions, with an estimate of how often each one is asked: **AI** (AI engineering), **DE** (data engineering) and **ML** (machine learning engineering). The number is the question's number in its list. This iteration prepares you for the questions below. Ask yourself each one. The last column says where on this page the answer is.

| Bank | Question | Where the answer is |
|---|---|---|
| AI 26 | How many chunks go into the prompt, and how to set a token budget for the context | [Interview question 2](#answers-interview-questions), [Theory, parts 4 and 6](#4-the-context-budget-how-many-chunks-go-into-the-prompt) |
| AI 51 | Write a minimal RAG pipeline live | [Interview question 1](#answers-interview-questions), [Theory, part 1](#1-from-parts-to-a-pipeline), [Practice, step 3](#3-read-the-pipeline-2-min) |

## Finish

1. Add a row for this iteration to the [progress table](../README.md#progress), with your two quiz scores and the date, for example:

```
| 032 | [The whole RAG pipeline](phase-03-rag-basics/032-the-whole-rag-pipeline.md) | Build | 7/10 | 9/10 | 2027-01-24 |
```

2. Add what you measured to the [scoreboard](../../docs/scoreboard.md), with your own numbers from steps 1 and 4 of the practice (put the next free number in the first column):

```
| N | 032 · The whole RAG pipeline | Orbit's RAG pipeline (sections cap 256 + heading path, Qwen3-Embedding-0.6B, top 10 within 1,000 tokens, Qwen3-8B) on 30 handbook questions | 30/30 right at 1,020 prompt tokens, 1.76 s per answer (generation 1.72 s, question embedding 44 ms, search 0.13 ms); index 108 chunks, 752 kB, built in 13.7 s | 1 chunk: 28/30 at 220 tokens; budget 300 tokens: 28/30; top 10 without budget: 30/30 at 1,590 tokens | `uv run python -m orbit.retrieval.pipeline index --no-cache` and `eval --settings 1,2,3,5,10,10/300,10/500,10/1000,10/1500`, with the model server running |
```

3. Update the counts in the README (how many iterations you have finished, how ready you are for each interview, how far the next milestone is):

```bash
uv run python scripts/build_roadmap.py
```

4. Save a snapshot of your work in git (the project's history) and upload it:

```bash
git status
git add -A
git commit -m "Iteration 032: the whole RAG pipeline"
git push
```

## Answers

Open each part only after you have answered its questions.

### Answers: quiz before

**1. C.** Taught in 'Chunking'. The id is the page's file name and the chunk's position in the page: `returns-and-refunds.md#4` is the fifth chunk of *Returns and refunds* (positions start at 0). This page puts the id into the label of every chunk in the prompt and into every line of the log.
*Why not the others:* A: a hash would change with every edit of the text; the id is made of the page and the position. B: the heading path is another field, `headings`. D: the size is the field `tokens`.

**2. D.** Taught in 'Chunking'. Structure-aware chunking cuts at the headings, and a section that fits under the cap stays whole, so a two-line section becomes a small chunk (*Delivery fees*, 45 tokens) and a section with a table a large one (202). Only sections over the cap are split, at blank lines first.
*Why not the others:* A: one tokenizer counts every page. B: structure-aware chunks have no overlap. C: the cap is a ceiling, not a target.

**3. A.** Taught in 'Embeddings: meaning as numbers'. Each model learns its own meaning for each of its 1,024 positions; a vector of one model compared with a vector of another gives numbers without meaning. Both sides must come from the same model; only the instruction in front of questions differs. This page writes the model's name on the index card and warns when the questions use another one.
*Why not the others:* B: two lists of the same length can be multiplied, but the result means nothing. C: it may be cheaper, it is not as good. D: the cosine is computed from the same numbers, and is just as meaningless.

**4. C.** Taught in 'Search by meaning in NumPy'. The same text gives different vectors in different models, so the key holds the model's name; a vector of one model is never handed out for another. That is why this page's last `index` run took 0.00 s to embed: the 108 chunks were in the cache under the same model's name.
*Why not the others:* A: the name adds nothing to the file's size worth speaking of. B: a hash can take any text, even one input. D: nothing clears the cache by date.

**5. D.** Taught in 'Search by meaning in NumPy'. Brute force is O(n × d) per question (the work grows with the number of vectors n times their length d): twice the vectors, twice the time. An approximate index (the best-known kinds are called IVF and HNSW; 'How vector indexes work' builds them) looks at a small part of the vectors and trades recall (the share of true neighbors found) for speed. Our 108 chunks need none: 0.13 ms.
*Why not the others:* A: vectors have no single order that a search by closeness can use. B: the question's vector always has 1,024 numbers, whatever its length. C: a faster card makes brute force faster, not free; the work still grows with n.

**6. A.** Taught in 'What RAG is, and the simplest one'. RAG brings text; a count over orders must be computed from the database, which is the phase *Ask the data*, where the model writes SQL (the language for asking databases questions). RAG is also not needed when all the text fits and few questions come, or when the task needs a skill or a style rather than facts.
*Why not the others:* B, C and D: documents that change, answers that must show their source and documents with readers who differ are exactly where RAG fits best.

**7. B.** Taught in 'Chunking'. The metadata table said: `tokens` is there to fit chunks into a budget of prompt tokens. This page does it: `fit_budget()` adds up what each chunk costs, labels included.
*Why not the others:* A: the order comes from `position`. C: who may read is in `meta` (`Audience`). D: citing uses `page` and `title`.

**8. C.** Taught in 'How fast is your code?'. Making 100,000 ids takes longer than searching them, and printing is slow too; the clock must measure only the search. The pipeline does the same: each stage has its own clock, and the warm-up question is not counted.
*Why not the others:* A: the clock (`time.perf_counter()`) can be the right one and the timing still wrong. B: a median of wrong timings is still wrong. D: long enough timings do not remove the work that should not be timed.

**9. B.** Taught in 'Transactions and isolation'. Atomicity is all or nothing: a crash or a `ROLLBACK` throws away every change of the transaction. This page uses the same idea for the index file: it is written under another name and renamed into place, so a reader sees the old index or the new one, never half of one.
*Why not the others:* A: that is the half-done state atomicity forbids. C: the database never finishes what the program did not send. D: other connections never see uncommitted changes (isolation), and these are thrown away.

**10. A.** Taught in 'A client that survives errors'. When the first server gives up, the client asks the second one. The second may be another model, so its answers can differ in quality and cost, and that must be measured. The pipeline's generator calls the model through this client, so it gets retries, timeouts and a fallback for free.
*Why not the others:* B: an old answer is the answer to another question. C: a longer timeout is a setting of the same server. D: the list of status codes that are not retried is another rule of the client.

### Answers: quiz after

**1. D.** Ingestion and indexing (`index`) run before any question: 13.7 s for the whole handbook, and again only when a page changes. For every question, the retriever (44 ms + 0.1 ms), the budget (about 4 ms) and the generator (about 1.7 s) run while the customer waits: the online half.
*Why not the others:* A: chunking and embedding 108 chunks for every question would add a second to each, for nothing. B: it is the other way round. C: the question must be embedded and searched each time too.

**2. B.** Loading the embedding model, 1.2 GB of weights and the libraries, took 12.2 s of the 13.7. Embedding 108 chunks took 1.1 to 1.25 s; with the cache, 0.00 s. Tokenizer 0.35 s, chunking 0.09 s, writing under 0.01 s.
*Why not the others:* A: chunking took 0.09 s. C: writing took under a hundredth of a second, and `np.savez` does not compress. D: the tokenizer loads in 0.35 s.

**3. C.** The store keeps the chunks next to their vectors, as one JSON text of 77,252 characters, and NumPy stores text with 4 bytes per character: 309 kB. The vectors are 442 kB, and they grow with the number of chunks: at a million, 4.1 GB.
*Why not the others:* A: there is one copy of the vectors. B: the cache is its own file in `data/embeddings/`. D: the weights are in `~/models/`, loaded by the embedder, never copied into the index.

**4. B.** Generating took 1.72 s of 1.76 s, about 98%. The search (0.13 ms) and the budget (4 ms) could be made infinitely fast and the answer would arrive 4 ms sooner. Fewer answer tokens, a faster server ('Serve the model as an API' and the inference phases) or a smaller model change the time; a shorter context changes it a little (about 0.1 s from 500 to 1,000 tokens).
*Why not the others:* A: the search is the smallest stage. C: 4 ms is about 0.2% of the answer. D: 44 ms is about 2.5%.

**5. A.** The first chunk took 116 tokens; the table, 281 more, would make 397 > 300, so it was skipped; the third (136) fitted, 252 in all. The answer was in the skipped chunk, and the model answered without a number. The search was right; the setting was too small.
*Why not the others:* B: the chunk was found, at rank 2. C: the model never read it (`used: false`). D: no warning was printed; the fingerprint matched.

**6. A.** 208 ≤ 500: kept, used 208. 208 + 320 = 528 > 500: skipped. 208 + 150 = 358 ≤ 500: kept, used 358. The budget is never passed, the order of the search is kept, and a smaller chunk after a skipped one can still fit.
*Why not the others:* B: the budget is a hard limit. C: that is the other rule (stop at the first that does not fit); ours goes on. D: 678 is over the budget.

**7. B.** A suitcase is limited by weight, not by the number of things. Our chunks cost 55 to 284 tokens each in the prompt (median 121), labels included, so "the best 5 chunks" took from 499 to 1,027 tokens, depending on the question. A budget in tokens sets the cost, the time and the room in the context window directly; k remains as a limit on the candidates.
*Why not the others:* A: the server limits tokens (the context window), not chunks. C: counting tokens takes milliseconds; counting chunks takes nothing. D: the embedding model is not involved in the prompt.

**8. C.** A small interface (`ChunkStore`) lets the file be swapped for a database without touching the pipeline, as any lamp fits a wall socket. 'Keep the vectors in a database' writes the PostgreSQL store; the tests can also use any store that keeps the promise.
*Why not the others:* A: a NumPy file has no methods; `FileStore` wraps it. B: an interface does not change the speed. D: the tests use the real `FileStore` in a temporary folder; the interface is for the product.

**9. D.** The card holds a fingerprint of every page's name and text. `ask` and `eval` compute it again from the handbook as it is, and print a warning when the two differ. Olu sees it, runs `index` (a few seconds with the cache: only the changed chunks are embedded again), and the old rule is gone. Without it, the assistant would quote the old rule calmly.
*Why not the others:* A: this index updates only when `index` runs; updates within minutes are 'Fresh knowledge: updates and deletes'. B: it warns, it does not refuse. C: questions never re-embed pages.

**10. D.** When the right chunk reached the prompt, Qwen3-8B answered right; every wrong answer had a prompt without it. That marks them as retrieval failures (here, one chunk too few, or a budget too small). The "in prompt" check of `eval` and the log of every retrieved chunk, with `used` true or false, make it visible.
*Why not the others:* A: the model failed when the chunk was missing, and on unanswerable questions it still guesses. B: the check agreed with reading the answers. C: the failures came with small budgets, not large ones.

### Answers: interview questions

#### 1. Write a minimal RAG pipeline while I watch.

Say the plan first, in one breath: "Two halves. Offline: load the documents, chunk them, embed the chunks, keep vectors and chunks together. Online: embed the question, take the top k by cosine, fit them into a token budget, build a prompt with labelled chunks, call the model, return the answer with its sources." Then type, explaining each line:

```python
import numpy as np


def chunk(doc_id: str, text: str) -> list[dict]:
    """Cut a Markdown document at its headings; keep the document id and position."""
    parts, current = [], []
    for line in text.splitlines():
        if line.startswith("#") and current:
            parts.append("\n".join(current))
            current = []
        current.append(line)
    parts.append("\n".join(current))
    return [{"id": f"{doc_id}#{i}", "text": p} for i, p in enumerate(parts) if p.strip()]


def build_index(docs: dict[str, str], embed) -> tuple[np.ndarray, list[dict]]:
    """Offline: chunk every document, embed every chunk, normalize the vectors."""
    chunks = [c for doc_id, text in docs.items() for c in chunk(doc_id, text)]
    vectors = np.asarray(embed([c["text"] for c in chunks]), dtype=np.float32)
    vectors /= np.linalg.norm(vectors, axis=1, keepdims=True)  # dot product = cosine
    return vectors, chunks


def retrieve(question: str, vectors, chunks, embed, k: int = 10) -> list[dict]:
    """Online: the k chunks closest in meaning to the question, best first."""
    q = np.asarray(embed([question])[0], dtype=np.float32)
    scores = vectors @ (q / np.linalg.norm(q))  # one cosine per chunk
    best = np.argsort(-scores)[:k]
    return [chunks[i] for i in best]


def fit_budget(hits: list[dict], budget: int, count_tokens) -> list[dict]:
    """Keep the best chunks that fit into the budget, in order; skip the ones that do not."""
    kept, used = [], 0
    for hit in hits:
        cost = count_tokens(hit["text"]) + 20  # the text plus its label
        if used + cost <= budget:
            kept.append(hit)
            used += cost
    return kept


def answer(question, vectors, chunks, embed, generate, count_tokens) -> dict:
    """The whole online half: retrieve, budget, prompt, generate; return the sources too."""
    kept = fit_budget(retrieve(question, vectors, chunks, embed), 1000, count_tokens)
    context = "\n\n".join(f'<chunk id="{c["id"]}">\n{c["text"]}\n</chunk>' for c in kept)
    prompt = f"Answer from these pieces only.\n\n{context}\n\nQuestion: {question}"
    return {"answer": generate(prompt), "sources": [c["id"] for c in kept]}
```

Points to say while typing: `embed`, `generate` and `count_tokens` are passed in, so any model fits and a test can pass fakes; normalize once at indexing time; brute force is fine to about a million vectors, then an approximate index; the budget is in tokens because chunks differ in size; the sources come back with the answer; questions must be embedded with the same model as the chunks. What you would add with more time: a card with the model's name and a fingerprint of the documents (a stale index answers old rules), a log of every retrieved chunk (to tell a search failure from a model failure), an eval on questions with known answers, a prompt that says "I do not know" when the pieces do not hold the answer ('Grounded answers and citations'), and a database for the vectors. Ours is `src/orbit/retrieval/pipeline.py`, 15 tests.

#### 2. How many chunks do you put into the prompt? How do you set the token budget for the context?

- **Set a budget in tokens, and k as the number of candidates.** Chunks differ in size (ours: 55 to 284 tokens each with labels), and the costs (money per input token, time, the context window) are in tokens. Keep the best chunks that fit, in the order of the search; count the labels too (a median of 34 tokens a chunk here).
- **Measure where the answers are.** On a question set with known answers, find the rank of the first chunk that holds the answer: ours was rank 1 for 28 of 30 and rank 2 for 2. The deepest needed 448 tokens. Then sweep the setting: on our handbook, 1 chunk 28/30, 2 chunks 30/30, 300 tokens 28/30, 500 tokens 30/30, top 10 without a limit 30/30 at 1,590 prompt tokens.
- **Choose with a margin, and say why.** We chose the top 10 within 1,000 tokens: about the price of one whole page, twice the deepest need, because harder questions (two facts, look-alike rules) need more chunks. Re-measure when the question set grows.
- **What more chunks cost and risk:** more input tokens to pay for (each answer reads them all), a little more time (about 0.1 s from 500 to 1,000 tokens here), and more distractors: look-alike rules on other pages, and the lost-in-the-middle effect on long prompts. What too few risk: the answer's chunk left out, a retrieval failure. With a reranker (a model that orders the candidates again, 'Better search') you can retrieve 50, rerank, and keep a small budget.

#### 3. What are the stages of a RAG pipeline, and which run offline and which online?

- **Offline (before any question, like the prep in a kitchen):** ingestion (fetch the documents, convert to text keeping structure, keep the metadata: source, owner, audience, date), indexing (chunk, embed, write vectors and chunks to a store, with a card: model, chunking, fingerprint). Ours: 19 pages, 108 chunks, 13.7 s, 12.2 s of it loading the model; again only when a page changes, and only changed chunks are embedded (cache).
- **Online (while the user waits):** the retriever (embed the question with the model's query instruction, nearest neighbors by cosine: 44 ms + 0.13 ms), the context budget (keep the best chunks that fit: 4 ms), the generator (prompt with labelled chunks, the model at temperature 0: 1.72 s). Out: the answer, the chunks it read, the time of each stage, one log line.
- **Around them:** an eval on known questions after every change; a log per question; a check that the index matches the documents and the model.

#### 4. Where does the time of a RAG answer go, and how would you make it faster?

- **Measure each stage on its own,** after a warm-up: ours spent 44 ms embedding the question, 0.13 ms searching, 4 ms fitting the budget and 1.72 s generating, of 1.76 s.
- **The generator is almost everything.** Writing is one token at a time: ask for shorter answers (`max_tokens`, a prompt that says "one to three sentences"), stream the answer (send it piece by piece) so the first words appear early, use a faster inference server (one that answers several requests together, called batching), a smaller model or a quantized one (its numbers stored in fewer bits), or cache the answers to frequent questions. A shorter context helps a little (prefill is fast): 500 instead of 1,000 tokens saved about 0.1 s.
- **The retriever comes next:** the question's embedding (a smaller embedding model, or a cache for repeated questions). The search itself matters only at millions of vectors (an approximate index).
- **Do not optimize what is not slow.** A vector database would not have made this pipeline faster: the search is 0.007% of the time.

#### 5. How do you keep a RAG index in step with the documents?

- **Write down how the index was built:** a card with the embedding model, the chunking settings, the number of chunks, the time, and a **fingerprint** (hash) of the documents. Before answering, compare it with the documents and the model of now, and alarm when they differ: ours prints "the handbook changed since the index was built".
- **Rebuild cheaply:** a cache of embeddings keyed by a hash of the model and the text, so only new or changed chunks are embedded (ours: 0.00 s when nothing changed, about 10 ms per changed chunk).
- **Swap all or nothing:** build the new index next to the old one, and switch in one step (a rename, or a transaction in a database), so readers never see half of each.
- **Schedule and test it:** a pipeline that runs on every change or every night, with checks (chunk counts, sizes, empty chunks) and the question set after each run, is 'The knowledge pipeline'; updates and deletions within minutes are 'Fresh knowledge: updates and deletes'.
- **Keep provenance** (where each piece came from): every chunk knows its document, version and position, so every answer can be traced to the text it came from.

<!-- nav:start -->
**Previous:** [031 · Chunking](031-chunking.md) · **Next:** [033 · Grounded answers and citations](033-grounded-answers-and-citations.md) · [Phase 03: Ask the documents](README.md) · [Roadmap](../../ROADMAP.md)

**Next milestone:** *A model learns with ten lines of math that you wrote yourself.* (Gradient descent by hand, in 22 iterations)
<!-- nav:end -->
