# Design: a RAG system over a company's internal documents

Started in iteration 037, *Review: RAG basics*, from [the template](template.md). This is the answer to "Design a RAG system over a company's internal documents", which the AI engineering question bank estimates about 55 interviews out of 100 ask. **RAG** (retrieval-augmented generation) means: find the pieces of the documents that hold the answer first, put them into the prompt, and let a language model write the answer from them.

The situation, from Noor's ticket: Orbit's handbook assistant works, and now every team wants one for its own documents (the people team's policies, finance's rules on expenses, the engineers' notes for nights on call), for every employee.

How to read this file:

- The parts in plain text are **facts from phase 03**, each with the page it comes from. All were measured on our server with Qwen3-8B (the language model) and Qwen3-Embedding-0.6B (the embedding model, which turns a text into 1,024 numbers) on one Tesla V100 graphics card.
- The parts in *italics* are **yours to decide**: the company's size, its rules, its budget. The course does not know them. Write your choice and mark it *assumed*; in an interview, say it out loud as an assumption.
- The seven steps of the template fit a RAG system with three words changed: the **data** are the documents, the **features** are the chunks and their index, the **model** is the retriever (the search) and the generator (the language model) together.

## 0. The goal in one sentence

- **The business goal, in the words of the person who asked:** *write what Noor wants in one line, for example "people find the rule themselves, in seconds, instead of asking a colleague or opening a ticket".*
- **The decision or action that changes:** an employee acts on the rule the assistant quotes, with its source, or is sent to a person when the documents are silent.
- **The task:** for each question an employee asks, find the passages of the documents that this employee may read, and answer only from them, with the source of each sentence, or say "I do not know."
- **Is a language model needed? The simpler ways, measured on the handbook:**
  - Keyword search alone put the right page first for 25 of 30 questions and in the top 3 for 30 ('What RAG is, and the simplest one'). A search page that shows the top 3 may already help.
  - The whole collection in the prompt got 29 of 30 at 12,108 prompt tokens and 5.17 s an answer, against 1.54 s with search ('What RAG is, and the simplest one'). It works only while everything fits into the context window, everyone may read everything, and questions are few.
  - Without any documents, the model passed the check on 6 of 30 questions, all by lucky guesses, and never said "I do not know" ('What RAG is, and the simplest one').

## 1. Requirements

*Each answer changes the design. Write yours, marked assumed.*

- **Who asks, and who may read what?** *Every employee? Contractors? Which sources have pages that only some groups may read (people team, finance, managers)?* The handbook has four audiences: 85 chunks for everyone, 13 for sellers and staff, 6 for staff, 4 for managers only ('Keep the vectors in a database').
- **Where do the documents live, in which formats?** *A wiki, a shared drive with PDFs and spreadsheets, tickets, chat? Which ones first?* Our handbook was already Markdown (plain text with `#` headings), so ingestion was one function ('The whole RAG pipeline'); PDFs and web pages need a cleaning step that keeps the headings and tables.
- **How many documents, and how fast do they change?** *Number of documents, average length in tokens, share changed per day, how fast an edit or a deletion must reach the answers.*
- **How many questions, and how fast must an answer come?** *Employees, questions per day each, the busiest hour; "first words within ___ s, the whole answer within ___ s".*
- **What does a mistake cost?** *An invented answer about pay, leave or law against "I do not know" and a person to ask: which is worse, and for whom? Who is that person for each topic?*
- **Limits:** *May the documents leave our servers (a model we run ourselves, like Qwen3-8B, or a model service)? Languages? A budget per month?*

## The estimate (back of the envelope)

*Put your numbers from step 1 into the four formulas. The rates in them were measured in this phase.*

| Formula | Measured rate | Your numbers | Result |
|---|---|---|---|
| chunks = documents × tokens per document ÷ tokens per chunk | about 100 tokens per chunk (11,166 tokens in 108 chunks, 'The whole RAG pipeline') | *___ × ___ ÷ 100* | *___ chunks* |
| memory of the vectors = chunks × 4,104 bytes | 4,104 bytes per pgvector `vector(1024)`; `halfvec` 2,052 ('Keep the vectors in a database') | *___ × 4,104* | *___ GB* |
| time to embed everything = chunks × 10 ms | about 10 ms per chunk on one V100 (108 chunks in about 1.1 s, 'The whole RAG pipeline') | *___ × 0.01 s* | *___ minutes* |
| answers per hour on one card = 3,600 s ÷ seconds per answer | 1.76 s per answer, one answer at a time ('The whole RAG pipeline') | 3,600 ÷ 1.76 | about 2,045 |

- **Exact search at your size:** an exact search in PostgreSQL took 171 ms over 100,000 rows and grows in step with the rows; NumPy took 91 ms over a million vectors in memory ('Keep the vectors in a database', 'Search by meaning in NumPy'). *At your number of chunks: ___ ms. Is an approximate index needed?*
- **Cards for your load:** *questions in the busiest hour ÷ 2,045 = ___ cards writing one answer at a time, or a serving engine that writes many at once.*
- **Cost of the prompts:** about 1,100 prompt tokens per answer with the grounded prompt ('Grounded answers and citations'). *With a model service at a price of ___ per million input tokens: questions per month × 1,100 × price ÷ 1,000,000 = ___. On our own cards, the cost is the cards' time.*

## 2. Metrics

- **Business metric:** *the number Noor would watch: questions sent to the people team, time to find a rule, tickets per employee. Today's value: ___ (assumed).*
- **Online metric** (on live traffic): *the share of answers marked helpful, the share handed over to a person, clicks on the cited sources. Compared between which groups, for how long?*
- **Offline metrics** (on a fixed test set, before launch), with the values of the handbook:
  - right answers on answerable questions: 30 of 30 with the grounded prompt at `10/1000` (the 10 best chunks, as many as fit into 1,000 tokens) ('Grounded answers and citations');
  - correct abstentions on questions the documents do not answer: 12 of 12; wrong abstentions on questions they do answer: 0 of 30 (same page);
  - citations: invented 0 of 42; citing the page with the answer 29 of 30 (same page);
  - retrieval on its own: a chunk of the right page first 30 of 30, the chunk with the answer in the top 5 30 of 30 ('Chunking');
  - hard questions aimed at the traps: 12 of 20 ('Why RAG fails').
- **Guardrail metrics** (must not get worse): chunks shown to a reader who may not see them: 0 ('Keep the vectors in a database'). *Add yours: the time to the first word, the cost per answer.*

## 3. Data: the documents, and the test set

- **The documents:** *list the sources, their owners, and how each says who may read a page and when it last changed.* Each handbook page has a facts line with its audience, owner and date ('What RAG is, and the simplest one').
- **Traps in real documents**, all present in the handbook on purpose ('Why RAG fails'): look-alike rules with different numbers (30 days against 90), dated changes that keep the old rule on the page ("Since 1 March 2026 ... Before ..."), facts in tables, rules split over two pages, a rule for customers written on a page for staff. *Which of these does your company have most? Old versions of the same document? Duplicates?*
- **The test set (the "label" of a RAG system):** a golden set of questions with checked answers, the page of each answer, and its **evidence** (the chunks a right answer needs), written before running anything ('Why RAG fails'). The handbook set has 30 answerable and 12 unanswerable questions, 6 of them near-misses whose look-alike fact sits in the chunks ('Grounded answers and citations'). *How many questions for your company, from whom (real questions from the people team's inbox?), and who checks the answers?*

## 4. Features: chunks and the index

- **Chunking:** cut at the headings, a cap of 256 tokens, a long section split at blank lines, then at line ends; the heading path in front of the searched text. Right page first 30 of 30 with the heading path, 27 without; fixed 64-token chunks 21 of 30 right answers ('Chunking').
- **Metadata on every chunk:** page, title, heading path, position, character span, tokens, and the page's facts (audience, owner, last updated) ('Chunking'). *For your sources add: the list of groups that may read it (copied from the source's permissions), the source system, a link to open the page.*
- **Embeddings:** Qwen3-Embedding-0.6B, 1,024 numbers, normalized, the model card's instruction in front of questions only; cached by a hash of the model's name and the text, so unchanged text is never embedded again ('Search by meaning in NumPy').
- **The store:** PostgreSQL with pgvector, one row per chunk, the vector kept inside the row (`STORAGE PLAIN`), an **upsert** (write a row if its id is new, update it if the id exists) by content hash (a fingerprint of everything the row holds) in one transaction: one edited page wrote 1 chunk, 6 kB of the write-ahead log (PostgreSQL's record of every change) instead of 645 kB; an index card with a fingerprint of the documents warns when the index is stale ('Keep the vectors in a database', 'The whole RAG pipeline'). *At your size: exact search, or an approximate index ('How vector indexes work')? `vector` or `halfvec`?*
- **Freshness:** *how often do the connectors run? How does a deleted page delete its chunks? How fast must a change of permissions reach the index? ('The knowledge pipeline', 'Fresh knowledge: updates and deletes' build this.)*

## 5. Model: retriever and generator

- **Baselines:** keyword search 27 of 30 right answers with the first page; the whole handbook 29 of 30 at 12,108 tokens ('What RAG is, and the simplest one').
- **First version (what this phase built):** search by meaning over the chunks, the top 10 within 1,000 tokens, filtered by the reader inside the search; the grounded prompt (only the chunks, a `[page § section]` label after each sentence, exactly "I do not know." otherwise); citations checked by code ('The whole RAG pipeline', 'Grounded answers and citations', 'Keep the vectors in a database').
- **Later, if the numbers ask for it:** keyword search next to meaning for codes and names ('Hybrid search'), a second model that re-orders the candidates ('Reranking'), rewriting vague questions ('Rewrite the question'). Each one answers a failure pile of 'Why RAG fails'. *Which one first for your company, and which number would tell you it worked?*

## 6. Serving

- **Online for every question; offline for the index.** The index builds on a schedule; each answer is computed while the employee waits.
- **Where the time goes**, per answer: embed the question 44 ms, search 0.13 ms (1.6 ms in PostgreSQL), fit the budget 4 ms, the model writes 1.72 s of 1.76 s ('The whole RAG pipeline', 'Keep the vectors in a database'). Speed and cost are decided by the generator.
- **Showing the answer:** streamed, so the first words come at once ('Serve the model as an API'); the cited sources as links; "I do not know." with the person to ask. *Who is that person for each source?*
- *How many cards, which model size, and what happens when a card is busy or down (the retries and the fallback of 'A client that survives errors')?*

## 7. Monitoring

- **The log:** one line per answer with the question, every retrieved chunk, its rank, its score and whether the budget kept it; this is what sorts a wrong answer into a retrieval or a generation failure ('The whole RAG pipeline', 'Why RAG fails').
- **Alarms:** a stale index (the fingerprint), invented citations, a jump in the share of "I do not know".
- **The loop:** collect a week of failures, sort them into the two piles, fix the bigger pile, add every failure to the golden set, and run the set after every change of prompt, model, chunks or index ('Why RAG fails').
- *Who reads the log, how often, and what does an employee's "this was wrong" button do?*

## Risks and trade-offs

- **A page shown to someone who may not read it.** The filter belongs inside the search, from the source's permissions, never in the prompt: a bigger budget pulled a managers-only chunk into the prompt and the answer quoted it ('Why RAG fails'). *How would you test it?*
- **Look-alike rules.** Search by meaning brings both (cosine 0.987 for 30 against 90 days, 'Embeddings: meaning as numbers'), and 6 of 8 hard failures were the model choosing the wrong one ('Why RAG fails'). *What would you do first?*
- **Instructions hidden in a document**, which RAG pastes into the prompt ('Prompt injection').
- *Pick the two trade-offs of 037, theory part 5, that matter most for your requirements, and write each as decision, alternative, evidence, limit:*
  1. *...*
  2. *...*

## Questions they may ask

- "Why not put all the documents into a long context window?" *...*
- "How do you keep a deleted page out of the answers?" *...*
- "How do you know it is good enough to launch?" *...*
- "What breaks first at ten times the documents and the questions?" *...*
- "Why PostgreSQL and not a vector database?" *...*
