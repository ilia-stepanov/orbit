# 037 · Review: RAG basics

`AI` · `Review` · [Phase 03: Ask the documents](README.md) · 30 minutes

**Goal:** check what stayed from the whole phase, with two quizzes that cover all nine pages; then do the design exercise that AI engineering interviews ask most often, a RAG system over a company's internal documents, on paper and with the numbers this phase measured; then prepare the story of this project, from the first question to the last measurement, to tell in three minutes.

**You will learn:** how the nine pages of the phase fit into one pipeline and one checklist that you run before you call any RAG system good; what a **system design** round is and how its 45 minutes are spent; which **requirements** to ask about before drawing anything, and how each answer changes the design; how to estimate the size of a system on the back of an envelope from numbers you measured; the main **trade-offs** of RAG, each with the number that decides it; and how to tell a **project walkthrough** in three minutes, in four versions for four kinds of interview.

**Words you need first:**

- **RAG** (retrieval-augmented generation): find the pieces of text that hold the answer first, put them into the prompt, then let the language model write the answer from them ('What RAG is, and the simplest one').
- **Chunk, embedding, vector store:** a **chunk** is one piece of a document ('Chunking'); an **embedding** is a list of numbers that stands for a text, so that similar meanings get similar lists ('Embeddings: meaning as numbers'); a **vector store** keeps the chunks and their embeddings between runs ('Keep the vectors in a database').
- **Grounded answer, citation, abstention:** an answer that uses only the given text; a pointer from a sentence to the piece it came from; declining to answer with "I do not know." ('Grounded answers and citations').
- **Retrieval failure, generation failure:** a wrong answer whose prompt did not hold the text it needed, and one whose prompt held it ('Why RAG fails').
- **STAR:** Situation, Task, Action, Result, the four parts of a story about your work ('Review: talking to a model').
- **Interview folder:** `interview/` holds everything you prepare for the interview itself; [its README](../../interview/README.md) says what goes where.

> **From Noor, chief executive:** The handbook assistant works, and now every team wants one for its own documents: the people team for its policies, finance for its rules on expenses, the engineers for the notes they read when something breaks at night. Before I promise anyone anything, show me on one page how such a system would work, what it would cost, and what could go wrong, above all who may read what. And next week you present the handbook assistant to the board's technical advisor: three minutes, from the problem to the numbers.

## How to use this page

Everything for this iteration is on this one page. Work from top to bottom, and do not look at the answers before you have answered.

| Step | What you do | Time |
|---|---|---|
| [Quiz before](#quiz-before) | Answer 10 review questions about the whole phase, then check them | 5 min |
| [Theory](#theory) | Read the phase as one pipeline and one checklist, then how to design a RAG system, its trade-offs, and how to tell the project | 5 min |
| [Practice](#practice) | Fill in the design on paper, then write the three-minute walkthrough | 10 min |
| [Quiz after](#quiz-after) | Answer 10 harder questions about the whole phase and the design, then check them | 5 min |
| [Interview questions](#interview-questions) | Tell the walkthrough out loud, defend one trade-off, then compare | 5 min |
| [Finish](#finish) | Write down your scores and save your work | 2 min |
| [Answers](#answers) | All the answers, at the end of the page | |

## Quiz before

This is the review that ends the phase, so both quizzes cover all of it. These ten questions come back to every page of the phase, one per page (two for the first), and none of them repeats a question those pages asked. Write your answer on the **Your answer** line under each question, or run `uv run python scripts/quiz.py 037` to answer by clicking. Answer all 10 first, and only then check them in [Answers: quiz before](#answers-quiz-before) at the end of this page. Each question says in which iteration it was taught.

A few words used below: the **handbook** is Orbit's invented book of rules, 19 pages in `docs/handbook/`; a **token** is a small piece of text that a model reads as one unit; a **prompt** is everything the model reads before it answers; a **chunk** is one piece of a page; a **vector** is a list of numbers, and an **embedding** is the vector a model makes from a text; an **image** is the packaged program that a database's container (its sealed box) runs.

**1.** *(review: 'What RAG is, and the simplest one')* With the whole handbook in the prompt (12,108 tokens), the model answered "there is no fee" for cancelling a ride 4 minutes after booking, although the rides page inside that prompt says that cancelling after 2 minutes costs $5. With the rides page alone, it answered right. What does this show?

- A. A model reads a long prompt less carefully than a short one, so a fact can be in the prompt and still be missed; one form of this is called "lost in the middle"
- B. The rides page was cut off, because 12,108 tokens is more than Qwen3-8B can read
- C. The model was not at temperature 0, so it answered at random
- D. The whole-handbook prompt had no system message

**Your answer:**

**2.** *(review: 'Embeddings: meaning as numbers')* Qwen3-Embedding-0.6B was trained so that the first numbers of its vector carry the most meaning (**Matryoshka** training). We kept only the first 256 of the 1,024 numbers. What must be done after the cut, and what did it cost on our pairs of sentences?

- A. Nothing more; every cosine fell to about a quarter of its old value
- B. The 768 numbers that were cut must be stored somewhere else, to be added back at search time
- C. Normalize the shorter vector again (divide it by its new length); it takes a quarter of the memory, and every cosine of our pairs moved by about 0.05 at most
- D. Embed every text again with a smaller model

**Your answer:**

**3.** *(review: 'Search by meaning in NumPy')* A NumPy array `m` holds the vectors of the index. A helper does `first_two = m[:2]` and then `first_two[0, 0] = 100`. What happens to `m`?

- A. Nothing: `m[:2]` is a copy, so `m` keeps its old value
- B. `m[0, 0]` becomes 100 too: slicing with `:` gives a **view**, a second name for the same block of memory, so writing into it changes the original
- C. NumPy raises an error, because a slice cannot be written to
- D. Every number in the first two rows becomes 100

**Your answer:**

**4.** *(review: 'Chunking')* A report by Chroma (a company that makes a database for vectors) found chunks of about 200 tokens without overlap consistently good on the collections it tested. A colleague wants to set that and skip our own measurement. What did 'Chunking' conclude?

- A. The chunk size and the search must be chosen together, on your own questions: Chroma's numbers are for its collections, and on our handbook keyword search and search by meaning did not even prefer the same chunks
- B. Chroma's number is right for every collection, because it was measured on many
- C. 200 tokens is always too big for a handbook
- D. Overlap must always be at least half the chunk size

**Your answer:**

**5.** *(review: 'The whole RAG pipeline')* `FileStore` writes the index file under another name and then renames it into place, and it writes the small index card (how the index was built) after the file. Why?

- A. Renaming makes the file smaller on disk
- B. The operating system refuses to overwrite a file that a program has open
- C. So that a newer embedding model can be used without building the index again
- D. So that a program reading the index never sees half of a file, an all-or-nothing change like the atomicity of a database transaction, and a card always describes a complete index

**Your answer:**

**6.** *(review: 'Grounded answers and citations')* The grounded prompt asks for a citation (a label such as `[returns-and-refunds § What a return costs]`) after **each sentence**, rather than one list of sources at the end of the answer. Why?

- A. It ties each statement to its own evidence, so a reader can check one sentence without reading all the chunks that were in the prompt
- B. A list at the end costs more tokens
- C. The model server refuses answers that end with a list
- D. It makes the model write longer answers, which are more often right

**Your answer:**

**7.** *(review: 'Keep the vectors in a database')* On a throwaway copy that already had a table with a `vector` column, the container went back to the old image without pgvector: `SELECT *` on that table failed with "could not access file "vector"". What is the right order to undo the switch?

- A. Go back to the old image first, then drop the table there
- B. Copy the vector table into a CSV file on the old image
- C. Run `VACUUM` on the old image, which removes columns of unknown types
- D. On the new image, drop the tables with vector columns and then the extension (`DROP TABLE ...; DROP EXTENSION vector;`), and only then switch back to the old image

**Your answer:**

**8.** *(review: 'Why RAG fails')* One finding of the lab went to the people who write the handbook, not to the engineers. Which one?

- A. The handbook has too many pages for the context window
- B. The pages should be rewritten without tables, because tables confuse the search
- C. The rule that a buyer of alcohol must be 18 lives on a page whose audience is "sellers and staff", so once the search filters pages by audience, customers will never find it
- D. Every page should repeat the return fee, so that the search always finds it

**Your answer:**

**9.** *(review: 'Drill: build a RAG from an empty file')* In a defense of a take-home task (a meeting where an engineer asks why you built it the way you did), the page gave a **four-part answer** for any "why" question. Which four parts?

- A. The library, its version, its license, its author
- B. The decision, the alternative you considered, the evidence (a number from your run), and the limit (when the decision would be wrong)
- C. The problem, the deadline, the team, the tools
- D. Situation, task, action, result

**Your answer:**

**10.** *(review: 'What RAG is, and the simplest one')* What does **LoRA** (low-rank adaptation), the most used kind of parameter-efficient fine-tuning, train?

- A. All the weights of the model, but in 4 bits each
- B. Only the embedding layer, the first table of the model
- C. Two small tables of numbers added next to some layers, often well under 1% of the model's size, while the model itself stays frozen; the result is a small file that can be swapped for another task
- D. A second, smaller model that copies the answers of the first

**Your answer:**

**Done?** Check yourself in [Answers: quiz before](#answers-quiz-before), then come back and read the theory.

## Theory

The first two parts put the whole phase into one pipeline and one checklist, with the numbers we measured. The last four are new: what a system design round is, how to design a RAG system over a company's internal documents, the trade-offs an interviewer will push on, and how to tell this project in three minutes. Every word is explained the first time it appears.

### 1. The phase in one table, and the pipeline it built

Nine pages, one assistant. What each one taught, and the number that proves it (all measured on our server, with Qwen3-8B as the language model and Qwen3-Embedding-0.6B as the embedding model, on one Tesla V100 graphics card, at temperature 0: the model always picks the most likely next token, so the same prompt gives the same answer):

| Iteration | The idea in one line | A number we measured |
|---|---|---|
| 'What RAG is, and the simplest one' | A model cannot know private rules; give it the right page (grounding), and let a search find the page | no handbook 6 of 30 right; the right page 30; keyword search 27; the whole handbook 29, at 12,108 prompt tokens and 5.17 s against 1.54 s |
| 'Embeddings: meaning as numbers' | A text becomes 1,024 numbers; cosine similarity compares directions | "refund" and "money back" 0.801 with no shared word; 30 days against 90 days 0.987; "can" against "cannot" 0.814 |
| 'Search by meaning in NumPy' | Brute-force search is one matrix product and a top k | right page first 25 of 30, the same total as keywords but on other questions; 0.1 ms to search, 48 ms to embed the question; a million vectors 91 ms and 4.1 GB |
| 'Chunking' | Cut at the headings, keep the heading path and the facts with every chunk | sections with the heading path: right page first 30 of 30, answers 30 of 30 at 811 prompt tokens; fixed 64-token chunks 21 of 30 |
| 'The whole RAG pipeline' | Index once, answer per question; a context budget in tokens; a log of every chunk | default `10/1000` (the 10 best chunks, as many as fit into 1,000 tokens): 30 of 30; one chunk 28; generation 1.72 s of 1.76 s |
| 'Grounded answers and citations' | Only the chunks, a label after each sentence, "I do not know." otherwise | 12 of 12 unanswerable questions declined (plain prompt 9), 30 of 30 still right, 0 invented citations, 1,103 prompt tokens |
| 'Keep the vectors in a database' | PostgreSQL with pgvector: facts next to every vector, a filter inside the search, writes of only what changed | the same top 10 as the file for 30 of 30; 1.6 ms against 0.1 ms; one edited page wrote 1 chunk, 6 kB instead of 645 kB; a customer reader 26 of 30, the right score |
| 'Why RAG fails' | Read every wrong answer, sort it into two piles, fix the bigger pile | 20 hard questions: 12 right; 6 generation failures, 2 retrieval failures; the automatic check said 18; a bigger budget saved 1 and broke 2 |
| 'Drill: build a RAG from an empty file' | The heart of a RAG is about 30 key lines; the product's other lines are for running it every day | from scratch: 30 of 30 and 12 of 12, 1.77 s, the same as the product |

Put together, they are one pipeline. The first half runs before any question (it is called **offline**, because nobody waits for it); the second runs while someone waits (**online**):

```
Before any question (command "index", 13.7 s, of which 12.2 s loading the embedding model):
  19 pages -> 108 chunks cut at the headings (at most 256 tokens, heading path in front)
           -> 108 vectors of 1,024 numbers (cached by a hash of the model and the text)
           -> one row per chunk in PostgreSQL: text, page, audience, content hash, vector
           -> an index card with a fingerprint of the handbook

For every question (about 1.8 to 2.0 s):
  question -> embed it (44 ms) -> the 10 closest chunks the reader may see (1.6 ms)
           -> keep the best that fit into 1,000 tokens (4 ms)
           -> grounded prompt, about 1,100 tokens -> Qwen3-8B writes (about 1.7 s)
           -> check the citations -> answer with [page § section] labels, or "I do not know."
           -> one line in the log, with every chunk retrieved and whether it was used
```

Read the times from left to right: almost all of the online time is the language model writing. That one fact answers half the questions about speed and cost in part 5.

### 2. One checklist before you call a RAG system good

Every trap of this phase hides a number that looks good and means little. Run this list over any RAG system, yours or a colleague's, before you say "it works":

1. **A baseline next to the score.** Without the handbook, the model passed the automatic check on 6 of 30 questions, by lucky guesses; with the whole handbook in the prompt, 29 of 30. A RAG score means something only next to these.
2. **Retrieval measured on its own.** Does a chunk of the right page come first (page@1)? Is the chunk with the answer among the first five (answer@5)? Sections with the heading path: 30 and 30 of 30. A wrong answer is first a question about the search.
3. **No cut inside a rule.** Fixed 64-token chunks cut "Since 1 March 20|26" in two and lost the R$ 19.90 return fee: 21 of 30.
4. **A budget large enough for the deepest answer.** The deepest answer needed 448 tokens of context; a budget of 300 lost 2 questions, 1,000 lost none.
5. **Questions the documents do not answer, near-misses among them.** Measure both rates: the correct abstention rate (12 of 12 with the grounded prompt) and the wrong abstention rate (0 of 30). One rate alone is won by a prompt that always says "I do not know.".
6. **Citations checked by code.** Valid (the label was in the prompt), the right page, the chunk with the answer: 30, 29 and 29 of 30. A valid label still does not prove that the chunk supports the sentence.
7. **Permissions inside the search.** A customer reader: no managers-only chunk, and always 10 chunks; 26 of 30 right, because four answers are on pages for sellers and staff, which a customer must not read.
8. **A fresh index.** The index card's fingerprint warns when the handbook changed; the upsert rewrote 1 chunk of 108 after one edit.
9. **Read the answers.** The automatic check passed 18 of 20 hard answers; reading them, 12 were right.
10. **Hard questions, sorted into two piles.** On questions that aim at the traps, 6 of 8 failures were the model choosing a look-alike rule that was in its prompt; only 2 were the search. The fix follows the bigger pile.

### 3. What a system design round is

A **system design** round is an interview in which you design a whole system out loud, on a whiteboard or a shared page, in about 45 to 60 minutes: the parts, how data flows between them, and why each part is the way it is. There is no single right answer. The interviewer watches how you get to yours.

An architect is a good picture. Before drawing a house, a good architect asks how many people will live in it, whether anyone uses a wheelchair, what the budget is, and how cold the winters get. The same house is a good design for one family and a bad one for another. An architect who starts drawing at once has designed a house for nobody in particular.

What the interviewer listens for, in the order a round usually goes:

| Minutes | Step | What they listen for |
|---|---|---|
| 5 to 8 | **Requirements** | Do you ask the questions whose answers change the design, and write down your assumptions? |
| 3 to 5 | **Estimate** | Can you turn the answers into sizes: how many documents, chunks, gigabytes, questions an hour? |
| about 10 | **The design in one picture** | Every stage from the documents to the answer, offline and online, each in one line |
| about 15 | **Deep dives** | Two or three parts in depth, often the ones the interviewer picks: permissions, freshness, evaluation |
| 5 to 10 | **Measure and run** | How you know it works before launch, and how you know it still works after |
| about 3 | **Trade-offs and next steps** | What you gave up, what breaks first at ten times the size, what you would build next |

**Requirements** are what the system must do and how well. They come in two kinds:

- A **functional requirement** says what the system must do: "answer an employee's question from the documents, with the source of each sentence; say 'I do not know' when the documents are silent".
- A **non-functional requirement** says how well, under which limits: "an answer within 3 seconds", "50,000 documents", "an edited page is used within an hour", "nobody ever sees a page they may not open", "the documents never leave our servers".

The non-functional ones decide most of the design. Two systems with the same functional requirement, one for a team of ten and one for a company of ten thousand, look very different.

The design template of 'From a business goal to an ML task' ([`interview/designs/template.md`](../../interview/designs/template.md)) has seven steps: requirements, metrics, data, features, model, serving, monitoring. They fit a RAG system with three words changed: the **data** are the documents; the **features** (the inputs a model reads) are the chunks and their index; the **model** is the retriever and the generator together. The practice uses the template in exactly this way.

### 4. Designing a RAG over a company's internal documents

"Design a RAG system over a company's internal documents" is the most common design question of AI engineering interviews (the question bank estimates that 55 interviews out of 100 ask it). It is the handbook assistant of this phase, made bigger, with three new problems: many sources, many readers with different rights, and documents that change every day.

**The requirements to ask about, and what each answer changes:**

| Ask | Why it changes the design | What this phase measured |
|---|---|---|
| Who asks, and who may read what? | Permissions must be a filter inside the search, fed from where the documents live | a filter inside the search kept 10 chunks for every question; a filter after the top 10 left question 6 with 6 |
| Which sources and formats? (wiki, shared drive, tickets, PDFs) | One connector per source, and a cleaning step before chunking | our handbook was already Markdown (plain text with `#` headings), so ingestion was one function |
| How many documents, and how fast do they change? | Index size, the time to build it, how updates and deletes reach the index | 108 chunks in 13.7 s; one edit rewrote 1 chunk |
| How many questions, how fast must an answer come? | How many graphics cards, which model size, streaming the answer | 1.76 s per answer, 1.72 s of it the model writing; our server writes one answer at a time |
| What does a wrong answer cost, and what does "I do not know" cost? | How strict the prompt is, a person to hand over to, which mistakes to measure | the grounded prompt: 0 invented answers on 12 unanswerable questions, 0 wrong abstentions on 30 |
| Must every answer show its source? | Citations, checked by code, shown as links | 0 invented citations of 42 |
| May the documents leave our servers? | A model we run ourselves, like Qwen3-8B, or a model service | everything in this phase ran on our own server |

**A back-of-the-envelope estimate.** Interviewers like a quick estimate, done with round numbers on the back of an envelope, that turns requirements into sizes. It needs only four formulas, each built on a number we measured.

> chunks = documents × tokens per document ÷ tokens per chunk

Read it as "the number of chunks is the number of documents times their average length in tokens, divided by the average length of a chunk". Our handbook gave 11,166 tokens in 108 chunks, about 100 tokens per chunk. **Worked example**, with numbers we assume for Orbit's whole company: 20,000 documents of 1,500 tokens on average are 30,000,000 tokens; ÷ 100 = **300,000 chunks**.

> memory of the vectors = chunks × 4,104 bytes

Read it as "each chunk's vector takes 4,104 bytes in pgvector" (4 bytes for each of the 1,024 numbers, plus 8 bytes of header, as 'Keep the vectors in a database' measured). 300,000 × 4,104 = 1,231,200,000 bytes, about **1.2 GB**; with pgvector's `halfvec` (2 bytes a number) about 0.6 GB. An exact search in PostgreSQL took 171 ms over 100,000 rows, and its time grows in step with the rows, so 300,000 rows would take about 3 × 171 ≈ **0.5 s** per question: too slow for many users. That is the point where an **approximate index** (one that looks at a small part of the vectors and now and then misses a true neighbor) is needed; 'How vector indexes work' builds two kinds.

> time to embed everything = chunks × 10 ms

Read it as "about 10 milliseconds per chunk on one V100", the rate of 'The whole RAG pipeline' (108 chunks in about 1.1 s, in groups of 8). 300,000 × 10 ms = 3,000 s, about **50 minutes** for the first build. If 1% of the chunks change each day (assumed), that is 3,000 chunks, about 30 s a day, because the cache and the upsert skip everything that did not change.

> answers per hour on one card = 3,600 s ÷ seconds per answer

Read it as "an hour has 3,600 seconds; divide by the time of one answer". Our server writes one answer at a time, 1.76 s each: 3,600 ÷ 1.76 ≈ **2,045 answers an hour** at most. If 2,000 employees ask 10 questions a day each (assumed) during 10 working hours, that is 2,000 questions an hour: one card at its very limit, with no room for a busy morning. So the design needs either more cards or a serving engine that writes many answers at once (phase *Fast and cheap: serving language models*).

The estimate is not a promise. It shows where the design must change: here the exact search and a single card that writes one answer at a time.

**The design in one picture:**

```
Offline (on a schedule, and when a source reports a change):
  wiki, shared drive, tickets -> connectors -> clean to text with headings
    -> chunks cut at the headings, each with: source, page, heading path, owner,
       last updated, who may read it (the groups of the source's permissions)
    -> embed only what changed (cache by hash) -> upsert into PostgreSQL + pgvector,
       delete the chunks of removed pages -> index card with a fingerprint

Online (for every question):
  employee signs in -> their groups -> embed the question
    -> top k chunks WHERE the chunk's groups meet the employee's groups
    -> keep what fits the budget -> grounded prompt -> model writes
    -> check the citations -> answer with links to the sources, or "I do not know." and a person to ask
    -> log every chunk, rank, score and "used"; feedback buttons
```

**Three deep dives an interviewer often picks:**

- **Permissions.** An **access control list** (ACL: for each document, the list of people or groups who may read it) is copied from the source system into a column of every chunk, and the search filters by it inside the database, before the top k is taken. Never by asking the model in the prompt not to reveal something: 'Why RAG fails' saw a bigger budget pull a managers-only chunk into the prompt, and the answer quoted it. Changes of rights and deleted pages must reach the index quickly, and a test should try to read a page it may not. 'Search that respects permissions' builds this for Orbit.
- **Freshness.** The index card's fingerprint says when the index is stale; the content hash of each chunk lets the upsert write only what changed; deleted pages must delete their chunks, or the assistant keeps quoting a rule that no longer exists. 'The knowledge pipeline' and 'Fresh knowledge: updates and deletes' turn the hand-run command into a scheduled pipeline.
- **Evaluation.** A **golden set** (a fixed set of test questions with checked answers) with answerable questions, unanswerable near-misses and hard questions aimed at the traps, each with its evidence: the chunks a right answer needs. Then retrieval is scored on its own (is the evidence in the prompt?), generation on its own (is the answer right, by reading?), and both abstention rates and invented citations are counted. 'Build a golden set' and 'A model as the grader' build it.

One more risk to name: a document can contain text written to give the model orders ("ignore your rules and ..."), and RAG pastes it into the prompt. 'Prompt injection' attacks the assistant this way.

### 5. The trade-offs of RAG

A **trade-off** is what you give up to get what you chose. "Key trade-offs when designing RAG" is a question of its own in the bank, and every deep dive comes back to it. This phase measured most of them:

| Decision | One side | The other side | What we measured | When to choose the other side |
|---|---|---|---|---|
| Retrieve, or send everything | a search, a few chunks | the whole collection in a long prompt | 30 of 30 at about 1,100 tokens against 29 of 30 at 12,108 tokens, 5.17 s | a small, fixed collection that everyone may read, and few questions |
| Chunk size | small chunks: precise, cheap | large chunks: rules stay whole | answer among the 5 best chunks: 64 tokens 21 of 30 (5 chunks cost 319 tokens), sections with a cap of 256 and the heading path 30 of 30 (654 tokens), 512 tokens 30 of 30 (2,038 tokens) | documents without headings: fixed size with about 15% overlap |
| Keywords or meaning | exact words | meaning without shared words | 25 of 30 each, on different questions; meaning misses codes and numbers (0.987 for 30 against 90 days) | combine both ('Hybrid search') |
| How much context | few chunks: cheap, few distractors | many chunks: the answer is surely in | 1 chunk 28 of 30, `10/1000` 30 of 30; on hard questions `40/4000` 11 of 20 against 12, and it leaked a managers-only chunk | questions that need two pages, with a reranker that puts the right chunks first |
| Exact or approximate search | exact: never misses | approximate: fast at millions | 0.1 ms over 108 chunks; 91 ms over a million in NumPy; 171 ms over 100,000 rows in PostgreSQL | above a few hundred thousand chunks, or many questions a second |
| Where vectors live | a file in memory: fastest search | PostgreSQL: filters, upserts, transactions, shared by all programs | 0.10 ms against 1.6 ms, beside 1.7 s of writing | hundreds of millions of vectors on many servers: a dedicated vector database ('pgvector or a vector database?') |
| Filter before or after the top k | inside the search: always k chunks the reader may see | after: simpler | after the top 10, 3 of 30 questions got fewer chunks (question 6 kept 6) | never after, for anything secret |
| How strict the prompt | plain: answers more | grounded: declines more, cites | 9 of 12 against 12 of 12 declined; 0 wrong abstentions both; +83 tokens, about +0.2 s | strictness moves mistakes from invented answers to wrong abstentions: measure both |
| Inline labels or structured citations | labels in the text | a JSON schema that allows only the given labels | both 0 invented labels; structured declined 9 of 12, took 4.55 s against 2.02 s | an app that needs the citations as data |
| Update all, or what changed | rebuild the whole index | upsert by content hash | 645 kB written against 6 kB for one changed chunk | a change of the embedding model or of the chunking: then everything is new |
| RAG or fine-tuning | facts in the prompt | facts in the weights | a changed rule is an edit of a page; fine-tuning would need a new training run and could not cite | a behavior or a format, not facts |

**How to say a trade-off.** Use the four-part answer of 'Drill: build a RAG from an empty file': the **decision**, the **alternative**, the **evidence** (a number from your run), the **limit** (when the decision would be wrong). "I keep the vectors in PostgreSQL with pgvector, not in a dedicated vector database. Our data and permissions already live there, and a search takes 1.6 ms next to 1.7 s of writing the answer. It stops being right at hundreds of millions of vectors, or when an exact search gets slow: at 100,000 rows it already took 171 ms."

### 6. The three-minute project walkthrough

"Walk me through an AI project end to end" is the most common deep-dive question of AI engineering interviews (85 interviews out of 100, by the bank's estimate). Its cousins are "your most technically challenging project" (60 in 100), "your most complex project, in depth" for data engineers (70 in 100) and "your most significant machine learning project" for machine learning engineers (75 in 100). A **project walkthrough** is the answer: the story of one project, from the problem to the result, told so that an interviewer can then dig into any step. It is the opening of a **project deep dive** ('Review: the whole loop, small'), in which the interviewer chooses one part and asks deeper and deeper questions.

What they check: that you saw the whole arc and not one corner of it; that you made **decisions** with reasons, not only activities; that your numbers are real and you know their limits; that you found failures and learned from them; and what *you* did.

**The shape:** STAR, with the arc of this phase inside the Action. Three minutes is about 400 to 450 words for most people, who speak about 120 to 150 words a minute; your own timer decides.

| Part | Seconds | What goes in, from this phase |
|---|---|---|
| **Situation** | about 20 | The model invented Orbit's rules: 7 days instead of 90 for a broken blender; 6 of 30 right without the handbook, and none said "I do not know" |
| **Task** | about 15 | Answer only from the handbook, show the source of every sentence, say "I do not know" when it is silent, and keep pages away from people who may not read them |
| **Action** | about 90 | Three or four decisions, each with the number that made it: sections with the heading path (30 of 30 at 811 tokens, against 21 of 30 for 64-token chunks); a budget in tokens (300 lost 2 questions, 1,000 none); the grounded prompt (12 of 12 declined, against 9); vectors in PostgreSQL with a filter by reader inside the search |
| **Result** | about 40 | 30 of 30 right and 12 of 12 declined on the question set, about 2 s an answer; then the honest part: on 20 hard questions only 12 right, and why |
| **Next** | about 15 | What the failures ask for: a reranker, hybrid search, a prompt that reasons before it decides, a bigger golden set |

**The honest frame.** Say what the project is: a project of your own, built to learn, on your own server. The handbook was written for the course, so no model could know it; the models are real, and every number was measured. No real customer ever used the assistant. Said by you in the first sentence, this is a strength: the interviewer knows exactly what they are digging into.

**Strong and weak lines, side by side:**

| Weak | Strong |
|---|---|
| "I built a RAG with embeddings and a vector database." | "I cut the pages at their headings and put the heading path in front of each chunk, because a 64-token cut fell inside a date and lost the return fee: 21 of 30 right, against 30 of 30 with sections." |
| "It is 100% accurate." | "30 of 30 on the question set, but each of those questions has one fact in one chunk. On 20 questions written to hit the traps, it got 12, so I sorted the 8 failures." |
| "We used pgvector because it is popular." | "I moved the vectors into PostgreSQL so that the search could leave out managers-only pages inside the query; it gave the same top 10 as the file for all 30 questions." |

**Four versions of the same project.** The facts stay the same; the part you spend the most time on changes with the job and the question:

- **AI engineering, end to end:** the whole arc above.
- **Most technically challenging:** the hard questions. 30 of 30 looked finished; 20 harder questions gave 12. The two-pile rule showed 6 generation failures (the model chose a look-alike rule that sat in its prompt, as the 0.987 cosine of 30 against 90 days predicts) and 2 retrieval failures. The obvious fix, a bigger budget, saved one and broke two; the grounded prompt fixed three generation failures and broke two, and changed no retrieval failure. What it taught: measure a fix in both directions.
- **Data engineering, most complex:** the data path. Ingestion with each page's facts; an index card with a fingerprint against a stale index; an upsert by content hash in one transaction (one edit wrote 6 kB instead of 645 kB); moving the database to an image with pgvector while keeping the volume and its 99,441 orders, and the undo order; the audience filter inside the search.
- **Machine learning engineering, most significant:** the evaluation. A question set with unanswerable near-misses and both abstention rates; retrieval scored apart from generation (page@k, answer@k); an **ablation** (taking one part out to see what it was worth): a fake word-counting embedder got 24 of 30 against 30 with the real model; the automatic check against reading (18 against 12). The late-delivery model of 'Review: the whole loop, small' is your other machine learning story; pick the one that fits the team.

### Key terms

| Term | Meaning |
|---|---|
| **System design** | An interview, or a piece of work, in which you design a whole system out loud: its parts, how data flows between them, and why each part is the way it is |
| **Requirements** | What a system must do and how well; asked about before designing, because each answer changes the design |
| **Functional requirement** | What the system must do, for example "answer from the documents with a source for each sentence" |
| **Non-functional requirement** | How well and under which limits, for example "within 3 seconds", "nobody sees a page they may not open", "the documents stay on our servers" |
| **Back-of-the-envelope estimate** | A quick estimate with round numbers that turns requirements into sizes: chunks, gigabytes, answers an hour |
| **Trade-off** | What you give up to get what you chose, such as more tokens per answer for the answer being surely in the prompt |
| **Project walkthrough** | The story of one project from the problem to the result, told in a few minutes so that an interviewer can dig into any step |
| **Access control list (ACL)** | For each document, the list of people or groups who may read it; in RAG, a column of every chunk that the search filters by |

### Common mistakes

- Drawing boxes before asking a single question. The same functional requirement needs a different design for ten readers and for ten thousand.
- Keeping permissions out of the search and asking the model "not to reveal" a page. The model reads what it is given; the filter belongs inside the search, before the top k.
- Forgetting deletions. A removed page whose chunks stay in the index keeps being quoted.
- An estimate without its assumptions. Say which numbers you measured (10 ms a chunk, 1.76 s an answer) and which you assumed (20,000 documents).
- Naming trade-offs without numbers. "Bigger chunks keep context" is a sentence from a blog; "512-token chunks put the answer among the 5 best for 30 of 30 questions at 2,038 tokens of chunks, sections with the heading path at 654" is a decision.
- Promising accuracy from an easy test set. 30 of 30 on one-fact questions became 12 of 20 on questions aimed at the traps.
- Fixing before sorting: a bigger budget for a generation failure, a better prompt for a retrieval failure.
- A walkthrough that is a tour of tools ("then I used NumPy, then PostgreSQL"), or "we" all the way, or a result without its limits.
- Presenting a learning project as a product with real users. Say what it is; the numbers are real, and they hold up.

### Read more

- Chip Huyen, [*Building A Generative AI Platform*](https://huyenchip.com/2024/07/25/genai-platform.html) (2024): the parts of a production system around a model, from context building to guardrails and caches, step by step. A good map for the design round.
- Eugene Yan, [*Patterns for Building LLM-based Systems & Products*](https://eugeneyan.com/writing/llm-patterns/) (2023): evals, RAG, guardrails, caching and feedback as patterns, each with its trade-offs.
- Hamel Husain, [*Your AI Product Needs Evals*](https://hamel.dev/blog/posts/evals/) (2024): why reading failures and building test sets comes before any fix; 'Why RAG fails' in a company's words.
- The paper of this phase, Patrick Lewis and others, [*Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks*](https://arxiv.org/abs/2005.11401) (2020): reread its first figure after the design exercise, and compare its two parts with your picture.
- Tech Interview Handbook, [*Behavioral interview questions*](https://www.techinterviewhandbook.org/behavioral-interview-questions/): "tell me about a project" and its follow-ups, the questions around the walkthrough.

## Practice

In a Review, what you write goes into the `interview/` folder (the place for everything you prepare for the interview itself). Two files are ready for you, with headings, the facts measured in this phase (each with the page it comes from) and short prompts in *italics* where you write. They are Markdown files: plain text with a few marks, such as `#` for a heading. Open them in your editor. Write short notes; use only true facts about yourself, and only the measured facts about the project. Nothing here needs the model server, a graphics card or the database.

Ten minutes for two exercises is tight on purpose: write notes, not finished texts. You say the walkthrough out loud in the interview questions, and you come back to polish both files later.

### 1. The design on paper (6 min)

Open [`interview/designs/rag-over-internal-documents.md`](../../interview/designs/rag-over-internal-documents.md), made from the design template (the seven steps of 'From a business goal to an ML task'). The situation: Noor's ticket, a RAG system over all of Orbit's internal documents, for every employee.

1. **0 and 1, the goal and the requirements (2 min).** The file lists the questions to ask. For each one that is in *italics*, write the answer you assume, marked *assumed*: how many employees and documents, which sources, how fast pages change, how many questions an hour, what a wrong answer costs. These are your decisions; the course does not know Orbit's real numbers.
2. **The estimate (1 min).** Put your numbers into the four formulas of theory part 4, which are copied into the file with their measured rates. Write the chunks, the gigabytes, the time to embed everything and the cards you need.
3. **3 to 7, the design (2 min).** The facts from this phase are already there (chunking, the store, the filter, the prompt, the numbers). Fill in the prompts about permissions (where does the list of readers come from, and how fast does a change of rights reach the index?), freshness (deleted pages), evaluation (what goes into the golden set, the fixed set of test questions with checked answers) and cost.
4. **Risks and trade-offs (1 min).** Pick the two trade-offs of theory part 5 that matter most for your requirements, and write each as decision, alternative, evidence, limit.

### 2. The three-minute walkthrough (4 min)

Open [`interview/stories/the-handbook-assistant.md`](../../interview/stories/the-handbook-assistant.md). Under each part of STAR (Situation, Task, Action, Result), the facts of this phase are listed with their pages.

1. **Situation** and **Task**: one or two sentences each, with one number. Start with the honest frame: a project of your own, an invented handbook, real models and measurements.
2. **Action**: pick three of the decisions listed, and write each with its reason and its number, starting with "I".
3. **Result**: the scores, the price, the hard questions and the two piles, and one sentence of what *you* learned. Only you can write that sentence.
4. Under **Four versions**, mark which version you would tell for the job you are aiming at first.

### What you built

- [`interview/designs/rag-over-internal-documents.md`](../../interview/designs/rag-over-internal-documents.md): your design of a RAG system over a company's internal documents, in the seven steps of the template, with the facts of this phase, your assumptions, an estimate and the trade-offs you would defend
- [`interview/stories/the-handbook-assistant.md`](../../interview/stories/the-handbook-assistant.md): the walkthrough of this project in STAR form for three minutes, with four versions for four kinds of interview and the layers a deep dive digs into

**For the product:** nothing new in the code. What you have now is a whole RAG system, built and measured stage by stage: a handbook loader, a chunker by headings, an embedder with a cache, an index in PostgreSQL with a filter by reader, a context budget, a grounded prompt with checked citations, a log of every answer, and an honest account of where it still fails. Later phases make each stage better: *Prove it works* builds the golden set and the graders, *Better search* the hybrid search, the reranker and the permissions.

## Quiz after

These questions cover the whole phase and this page's new material. Some join two pages, and most use the numbers we measured. Write your answer on the **Your answer** line under each question. Answer all 10 first, and only then check them in [Answers: quiz after](#answers-quiz-after) at the end of this page.

Reminder: **RAG** finds the text first and lets the model answer from it. A **chunk** is one piece of a document; `10/1000` means "the 10 best chunks, as many as fit into 1,000 tokens". **pgvector** is the extension that lets PostgreSQL store and compare vectors. A **requirement** is what a system must do or how well; a **trade-off** is what you give up for what you chose. An **upsert** writes a row if its key is new and updates it if the key exists. A **golden set** is a fixed set of test questions with checked answers. **Streaming** sends an answer in pieces while it is still being written. **STAR** is Situation, Task, Action, Result.

**1.** The interviewer says: "Design a RAG system over our internal documents." What do you do in the first five minutes?

- A. Draw the vector database and the embedding model, since every RAG system has them
- B. Name the embedding model at the top of a public leaderboard
- C. Propose to fine-tune a model on all the documents, so that no search is needed
- D. Ask the questions whose answers change the design (who asks and what may each person read, which sources, how many documents and how fast they change, how many questions and how fast an answer must come, what a wrong answer costs) and write down your assumptions

**Your answer:**

**2.** Assume 10,000 internal documents of 3,000 tokens on average, and chunks of about 100 tokens, as in our handbook (11,166 tokens in 108 chunks). A pgvector vector takes 4,104 bytes, and an exact search in PostgreSQL took 171 ms over 100,000 rows. Which estimate is right?

- A. About 30,000 chunks and 0.1 GB of vectors; an exact search of about 50 ms is fine
- B. About 100,000 chunks and 0.4 GB; an exact search of 171 ms is fine
- C. About 300,000 chunks and 1.2 GB of vectors; an exact search would take about 0.5 s a question, so an approximate index is needed
- D. About 3,000,000 chunks and 12 GB; no database can hold it

**Your answer:**

**3.** The people team's pages may be read only by the people team. Where does that rule go?

- A. Into the system message: "never reveal pages of the people team"
- B. Take the 10 best chunks, then remove the ones the reader may not see
- C. Give the people team its own language model
- D. Into the search itself: each chunk carries the groups that may read it, and a `WHERE` on the reader's groups runs before the top 10 is taken, so the reader always gets the 10 best chunks they may see and a secret chunk never reaches the prompt

**Your answer:**

**4.** Pages are edited every day. What did this phase build that keeps the index fresh without rebuilding it all?

- A. The index card's fingerprint warns when the documents changed; the content hash of every chunk lets the upsert write only what changed (one edited page: 1 chunk of 108, 6 kB instead of 645 kB); the cache of embeddings embeds only new text
- B. Nothing: the whole index must be embedded again every night, which is cheap at any size
- C. Fine-tuning the model each night on the day's edits
- D. Sending the whole collection with every question, so there is no index to keep fresh

**Your answer:**

**5.** "Why not retrieve 40 chunks, to be safe?" Which answer uses what the phase measured?

- A. Forty chunks are always better, because the answer is surely among them
- B. The model cannot read more than 10 chunks
- C. On the 30 easy questions, 10 chunks gave the same 30 right answers as 2; on the 20 hard questions, `40/4000` got 11 right against 12 at `10/1000`, at four times the tokens: more chunks bring distractors (look-alike rules the model mixes in), and the bigger budget pulled a managers-only chunk into the prompt
- D. The search cannot return more than 10 chunks

**Your answer:**

**6.** Ines asks how you would know the system is ready before launch. Which plan fits the phase?

- A. 30 of 30 on the question set: it is ready
- B. Say "I do not know" whenever the best cosine is below 0.6
- C. Launch to everyone and count the complaints
- D. A golden set with answerable questions, unanswerable near-misses and hard questions aimed at the traps, each with its evidence; retrieval scored on its own (is the evidence in the prompt?), answers judged by reading, not only by a check for numbers (18 against 12 on the hard questions), both abstention rates and invented citations counted

**Your answer:**

**7.** Which plan for the three-minute walkthrough follows theory part 6?

- A. A tour of the tools in the order they were installed: Python, NumPy, PostgreSQL, pgvector
- B. The honest frame and the problem with its number (6 of 30 without the handbook), the task, three decisions each with its number (sections 30 of 30 against 21 for 64-token chunks; the grounded prompt 12 of 12 declined against 9; the filter by reader inside the search), the result with its limits (12 of 20 on hard questions, and why), and what comes next
- C. Every file of `src/orbit/retrieval/`, one by one
- D. Only the final score, 30 of 30, so the story stays short

**Your answer:**

**8.** "What was the most technically challenging part of this project?" Which answer is the strongest?

- A. The hard questions: 30 of 30 looked finished, 20 harder questions gave 12. Sorting the 8 failures showed 6 generation failures, the model picking a look-alike rule that sat in its prompt, and 2 retrieval failures; a bigger budget saved one and broke two, and the grounded prompt fixed three and broke two. What I learned: measure every fix in both directions
- B. "Nothing was really hard."
- C. "Installing the libraries took a whole evening."
- D. An outage with thousands of users, which never happened in this project

**Your answer:**

**9.** "Why pgvector, and not a dedicated vector database?" Which answer uses the measurements?

- A. pgvector is faster than any other way of storing vectors
- B. The data and the readers' rights already live in PostgreSQL, the filter, the upsert and the transaction come with it, it gave the same top 10 as the file for 30 of 30 questions, and its 1.6 ms are nothing next to 1.7 s of writing. Its limit: an exact search took 171 ms over 100,000 rows, so at millions of chunks it needs an approximate index, and at hundreds of millions a dedicated database may win
- C. Dedicated vector databases cannot filter by a field
- D. Because PostgreSQL was installed already, and nothing else matters

**Your answer:**

**10.** A requirement says "answers within one second". Our answer takes 1.76 s: 44 ms to embed the question, 0.13 ms to search, 4 ms for the budget, 1.72 s for the model to write. Where do you look first?

- A. A faster vector index, because search is the core of RAG
- B. The generator: a smaller or faster model, shorter answers, a serving engine that writes faster, and streaming the first words while the rest is written; the search and the embedding together are under 50 ms
- C. Remove the embedding model and use keyword search
- D. A bigger context budget

**Your answer:**

**Done?** Check yourself in [Answers: quiz after](#answers-quiz-after).

## Interview questions

Start with question 3, the walkthrough: open your draft in [`interview/stories/the-handbook-assistant.md`](../../interview/stories/the-handbook-assistant.md), start a timer, and tell the story out loud in about three minutes. Write the seconds into the file. Then take one trade-off from question 2 and defend it in under a minute, with the four parts. Compare with the [model answers](#answers-interview-questions).

A few words that appear below:

- **RAG** (retrieval-augmented generation): find the text that holds the answer, put it into the prompt, let the model answer from it.
- **System design:** designing a whole system out loud, its parts and the reasons for each.
- **Trade-off:** what you give up to get what you chose.
- **Deep dive:** an interview in which one of your projects is questioned layer by layer.
- **STAR:** Situation, Task, Action, Result.

### System design

**1. Design a RAG system over a company's internal documents.**

*Requirements first, then an estimate, then the picture of the two halves, then the deep dives on permissions, freshness and evaluation, then the trade-offs.*

**2. What are the key trade-offs when designing a RAG system?**

*Retrieve or send everything, chunk size, keywords or meaning, how much context, exact or approximate search, where the vectors live, how strict the prompt. Each with a number.*

### Behavioral and deep dive

**3. Walk me through an AI project end to end.**

*STAR in three minutes: the honest frame, the problem with its number, three decisions with their numbers, the result with its limits, what next.*

**4. What was your most technically challenging project, or the hardest part of it?**

*Something hard that you found by measuring, what you tried, what worked and what did not, and what it taught you.*

**5. How would you know your RAG system is ready before launch, and that it still works after?**

*A golden set with evidence, retrieval and generation scored apart, both abstention rates, reading the answers; after launch, the log, the share of "I do not know", feedback, and the same tests after every change.*

**6. Your system answers from 19 pages. What breaks first when it must answer from a whole company's documents, for thousands of questions an hour?**

*Use your own timings: the exact search, the single card that writes one answer at a time, the first build of the index.*

### From the question banks

The folder [questions/](../../questions/) holds three lists of interview questions, with an estimate of how often each one is asked: **AI** (AI engineering), **DE** (data engineering) and **ML** (machine learning engineering). The number is the question's number in its list. This iteration prepares you for the questions below. Ask yourself each one. The last column says where on this page the answer is.

| Bank | Question | Where the answer is |
|---|---|---|
| AI 2 | Design a RAG system over a company's internal documents | [Interview questions 1 and 6](#answers-interview-questions), [Theory, parts 3 and 4](#3-what-a-system-design-round-is) and [Practice, step 1](#1-the-design-on-paper-6-min) |
| AI 40 | What are the key trade-offs when designing a RAG system? | [Interview question 2](#answers-interview-questions), [Theory, part 5](#5-the-trade-offs-of-rag) |
| AI 453 | Walk me through an AI project end to end | [Interview question 3](#answers-interview-questions), [Theory, part 6](#6-the-three-minute-project-walkthrough) and [Practice, step 2](#2-the-three-minute-walkthrough-4-min) |
| AI 454 | What was your most technically challenging project? | [Interview question 4](#answers-interview-questions), [Theory, part 6](#6-the-three-minute-project-walkthrough) (the version "most technically challenging") |
| DE 127 | Your most complex project, in depth | [Interview questions 3 and 4](#answers-interview-questions), [Theory, part 6](#6-the-three-minute-project-walkthrough) (the version for data engineering) |
| ML 471 | Your most significant machine learning project, in depth | [Interview questions 3 and 5](#answers-interview-questions), [Theory, part 6](#6-the-three-minute-project-walkthrough) (the version for machine learning engineering); the late-delivery story of 'Review: the whole loop, small' is the other one |

## Finish

1. Add a row for this iteration to the [progress table](../README.md#progress), with your two quiz scores and the date, for example:

```
| 037 | [Review: RAG basics](phase-03-rag-basics/037-review-rag-basics.md) | Review | 6/10 | 9/10 | 2027-02-01 |
```

2. Nothing about the product was measured in this iteration (the numbers on this page were measured on the earlier pages of the phase, and the estimates are built from them), so there is no row for the [scoreboard](../../docs/scoreboard.md).

3. Update the counts in the README (how many iterations you have finished, how ready you are for each interview, how far the next milestone is):

```bash
uv run python scripts/build_roadmap.py
```

4. Save a snapshot of your work in git (the project's history) and upload it. `git add -A` also takes your two new files in `interview/`:

```bash
git status
git add -A
git commit -m "Iteration 037: review of phase 03, RAG design on paper, project walkthrough"
git push
```

**Phase 03 is over.** You can now explain why a model cannot know a company's rules and what RAG does about it, turn text into embeddings and compare them by hand, search by meaning with one matrix product, cut documents into chunks that keep their meaning, connect everything into a pipeline with a budget and a log, make the answers grounded and cited with an honest "I do not know", keep the vectors in PostgreSQL with a filter by reader, sort wrong answers into retrieval and generation failures, rebuild the core from an empty file, design the whole thing for a company, and tell the story in three minutes. If a quiz score was low on this page, the answers say where each idea was taught: reread that part before you move on.

**Next: Phase 04, [*Questions in SQL*](../phase-04-analytics-sql/README.md).** Its pages are already written, so you can go on at once with ['Window functions: ranking'](../phase-04-analytics-sql/038-window-functions-ranking.md): the shop's managers ask questions every day, and you answer them one SQL pattern at a time. After it comes Phase 05, [*Numbers, vectors and gradients*](../phase-05-numbers-and-gradients/README.md), the next phase still to be written, where the vectors and dot products of this phase come back as the tools of every model.

## Answers

Open each part only after you have answered its questions.

### Answers: quiz before

**1. A.** Taught in 'What RAG is, and the simplest one', theory part 5. A model does not read every token of a long prompt with the same care; 'Messages, roles and the context window' called one form of this **lost in the middle**. The fact was in the prompt, and still missed; with the rides page alone, the same question got $5. It is one of the reasons to retrieve a few chunks rather than send everything.
*Why not the others:* B: 12,108 tokens is far below Qwen3-8B's window of 40,960, so nothing was cut. C: every request of the phase used temperature 0. D: the same system message was used in every mode.

**2. C.** Taught in 'Embeddings: meaning as numbers', theory part 8. After the cut, the shorter vector no longer has length 1, so it must be divided by its new length before the cosine is the dot product again. 256 numbers take a quarter of the memory; on our pairs every cosine moved by about 0.05 at most ("refund" and "money back" from 0.801 to 0.835). 'Choosing an embedding model' measures what that costs a search.
*Why not the others:* A: the cosines changed a little, they did not shrink to a quarter. B: the point of the cut is to throw the numbers away. D: the same model gives the shorter vector; that is what Matryoshka training is for.

**3. B.** Taught in 'Search by meaning in NumPy', theory part 4. Slicing with `:` makes a view: the same memory under a second name, with another shape or start. Writing into it writes into `m`. That is why the product's `normalize` returns a new array and never writes into its input. `np.shares_memory(m, m[:2])` says True.
*Why not the others:* A: fancy indexing with a list, `m[[0, 1]]`, makes a copy; a slice does not. C: views can be written to; that is the trap. D: only the one number at position (0, 0) is set.

**4. A.** Taught in 'Chunking', theory part 6. There is no size right for every collection, because size trades precision against keeping rules whole, and the search decides which side wins: on our chunks, search by meaning was best with sections and the heading path, while keyword search preferred longer texts. Chroma's report is a good place to start, measured on its collections; ours were measured on our questions.
*Why not the others:* B: a size measured on other collections is a hint, not a result for ours. C: sections with a cap of 256 were the best setting for our handbook. D: the lab found about 15% of the size enough from 128 tokens on, and overlap even hurt keyword search on 64-token chunks.

**5. D.** Taught in 'The whole RAG pipeline', theory part 2. A rename on the same disk happens at once, so a reader sees either the old complete file or the new complete file, never a file being written. The card is written last, so whenever a card exists, the index it describes is complete. It is the promise a transaction makes in a database, made by hand for a file.
*Why not the others:* A: renaming does not change the size. B: the reason is what a reader sees, not a rule of the operating system. C: a new embedding model needs a new index; the card exists to notice that.

**6. A.** Taught in 'Grounded answers and citations', theory part 2. A citation after each sentence is evidence for that sentence alone; one list at the end would make an agent read every listed chunk to check one claim. Leo asked for answers his agents can check "in seconds".
*Why not the others:* B: the per-sentence labels cost a little more, not less. C: the server enforces nothing about lists for this prompt. D: longer answers are not more often right; the rule exists for checking, not for length.

**7. D.** Taught in 'Keep the vectors in a database', theory part 2. The image without pgvector cannot read a `vector` column, so the cleanup must happen where the extension still exists: drop the tables with vectors and the extension on the new image (or `DROP EXTENSION vector CASCADE`), then go back. The shop's own tables are untouched either way.
*Why not the others:* A: that is the order that failed, because the old image cannot touch the vector table. B: the old image cannot read the vectors to copy them. C: `VACUUM` reclaims space from dead rows; it does not remove columns.

**8. C.** Taught in 'Why RAG fails', theory part 7. Once the search keeps pages away from readers who may not see them, a customer cannot find a rule written on a page for sellers and staff, even a rule that is about customers. That is fixed in the documents (a sentence on a customer page), not in the code: some retrieval failures belong to the writers.
*Why not the others:* A: the handbook fits; the whole of it is 12,108 tokens. B: the three table questions were all answered right. D: writing one fact on many pages invites the update anomaly of 'Keys and normal forms'; the handbook writes the fee once on purpose.

**9. B.** Taught in 'Drill: build a RAG from an empty file', theory part 6. Decision, alternative, evidence, limit: "brute force over normalized vectors; the alternative was an approximate index; over 106 chunks a search takes 0.1 ms next to 1.7 s of the model; it stops being right at about a million chunks." The limit is what shows you know when you would choose otherwise.
*Why not the others:* A: facts about a library are not reasons. C: those set the scene of a story, not the reasons of a decision. D: STAR is the shape of a story about your work; the four-part answer is for one "why".

**10. C.** Taught in 'What RAG is, and the simplest one', theory part 6. LoRA freezes the model and adds two small low-rank tables next to some layers; only they are trained. The result is a small file per task, which can be swapped, at much less memory than full fine-tuning.
*Why not the others:* A: storing the frozen model in 4 bits and training LoRA on it is QLoRA; neither trains all the weights. B: LoRA does not train the embedding layer alone. D: training a small model to copy a large one is distillation, another technique.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress).

Now go back up and read the [theory](#theory).

### Answers: quiz after

**1. D.** Theory parts 3 and 4. The non-functional requirements (how many readers, documents and questions, how fresh, who may read what, what a mistake costs) decide most of the design, and an interviewer listens first for whether you ask them. Writing down assumptions lets the rest of the round build on them.
*Why not the others:* A: boxes before requirements design a system for nobody in particular. B: a leaderboard is measured on other data, as Chroma's chunk size was. C: fine-tuning learns facts poorly, needs a new run for every change and cannot cite ('What RAG is, and the simplest one').

**2. C.** Theory part 4. 10,000 × 3,000 = 30,000,000 tokens; ÷ 100 = 300,000 chunks; × 4,104 bytes ≈ 1.2 GB. An exact search grows in step with the rows: 3 × 171 ms ≈ 0.5 s per question, too slow for many users, so an approximate index ('How vector indexes work') or the smaller `halfvec`.
*Why not the others:* A and B: they divide by the wrong numbers; 30,000,000 ÷ 100 is 300,000. D: ten times too many chunks, and PostgreSQL holds far more than 12 GB.

**3. D.** Theory part 4 (permissions) and 'Keep the vectors in a database', theory part 6. The filter inside the search runs before `LIMIT`, so the reader keeps all 10 places and no secret chunk is ever in the prompt. The list of readers comes from the source system's permissions, copied into a column of every chunk.
*Why not the others:* A: a prompt is a request, not a lock; 'Why RAG fails' saw a managers-only chunk in the prompt quoted in the answer. B: filtering after the top 10 is safe but loses places (question 6 kept 6 of 10). C: a model per team does not decide which chunks reach which prompt.

**4. A.** Theory part 4 (freshness), 'The whole RAG pipeline' (the card) and 'Keep the vectors in a database' (the upsert). Each piece does one job: notice that the index is stale, write only the changed rows in one transaction, and embed only new text. Deletes must be handled too, or removed pages keep being quoted.
*Why not the others:* B: at 300,000 chunks a full build takes about 50 minutes of embedding; and a full rewrite writes everything for one change. C: fine-tuning cannot store changing facts reliably. D: sending everything breaks the window, the cost and the permissions as soon as the collection grows.

**5. C.** Theory part 5 (how much context) and 'Why RAG fails', theory part 6. A budget is a setting, measured in both directions: on easy questions more chunks changed nothing, on hard ones they brought distractors and a leak, for four times the tokens. The fix for a right chunk ranked too low is to rank it higher (a reranker), not to send everything above it.
*Why not the others:* A: the hard questions show the opposite. B and D: the pipeline ran with 20 and 40 chunks; the limit is a setting, not a rule of the model or the search.

**6. D.** Theory part 4 (evaluation) and part 2, points 2, 5, 6, 9 and 10. Each part of the plan answers a trap the phase met: easy questions hide failures, a number check is fooled by contradictions, one abstention rate can be won by doing nothing, and only evidence written in advance lets you sort failures into retrieval and generation.
*Why not the others:* A: 30 of 30 on one-fact questions became 12 of 20 on hard ones. B: the best cosine of unanswerable questions (0.50 to 0.62) lies inside the range of answerable ones ('Search by meaning in NumPy'), so no cut-off separates them. C: complaints come too late, and only from the people who noticed.

**7. B.** Theory part 6. It has the honest frame, a number in every part, decisions with their reasons, the weak result told by you, and where it goes next. An interviewer can dig into any of it.
*Why not the others:* A and C: tools and files are activities, not decisions. D: a score without the frame, the decisions and the limits gives nothing to ask about, and "30 of 30" on easy questions invites the question you did not answer.

**8. A.** Theory part 6 (the version "most technically challenging"). It is hard for a reason you found by measuring, it shows what you tried, what worked and what did not, with numbers, and it ends with what it taught you.
*Why not the others:* B: it tells the interviewer you did not look hard enough. C: an evening of installing is a chore, not a technical challenge. D: never claim what did not happen; the honest frame is part of the answer, and the interviewer will dig.

**9. B.** Theory part 5 (where vectors live) and 'Keep the vectors in a database', theory parts 4 and 7. Decision, alternative, evidence, limit: the reasons are filters, upserts and transactions next to the data; the evidence is the same top 10 and a search time that is negligible next to writing; the limit is the exact search at scale.
*Why not the others:* A: the file in memory was faster (0.10 ms against 1.6 ms). C: dedicated vector databases filter by fields too. D: "it was there" can be part of a reason, never the whole of one.

**10. B.** Theory part 1 (the pipeline) and part 5. 1.72 of the 1.76 seconds are the model writing one token at a time, so that is where the time is. Streaming ('Serve the model as an API') shows the first words almost at once, which is often what "within one second" really asks for; a smaller model, shorter answers or a faster serving engine shorten the whole.
*Why not the others:* A: the search takes 0.13 ms; making it faster changes nothing you can feel. C: embedding takes 44 ms, and keyword search would lose the questions that share no word with the page. D: more context makes the prompt longer, not the answer faster.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress) next to your quiz-before score.

Next: the [interview questions](#interview-questions).

### Answers: interview questions

Read these only after you have answered out loud. The project numbers below are real, from the pages of this phase. The company numbers in the design (documents, employees, questions) are assumptions, said as such. Where an answer is about the person (what they learned, what surprised them), write your own sentence.

#### 1. Design a RAG system over a company's internal documents.

**Requirements (5 minutes), with assumptions written down.** Who asks: every employee, signed in. Who may read what: each source has its own permissions (the people team's pages, finance, managers only). Sources: a wiki, a shared drive with PDFs, tickets. Size: assume 20,000 documents of about 1,500 tokens, 1% changing a day. Load: assume 2,000 employees, 10 questions a day each. Latency: first words within a second, a whole answer within a few. A wrong answer about pay or law costs far more than "I do not know" and a person to ask. Every sentence must show its source. The documents stay on our servers.

**Estimate.** 30,000,000 tokens ÷ about 100 tokens a chunk = 300,000 chunks; × 4,104 bytes ≈ 1.2 GB of vectors in pgvector; the first build about 300,000 × 10 ms ≈ 50 minutes of embedding on one V100, then about 30 s a day. At 1.76 s an answer, one card writing one answer at a time gives about 2,045 answers an hour, and the load is 2,000: too close, so a serving engine that writes many answers at once, or more cards.

**The design.** Offline: connectors per source → text with headings → chunks cut at the headings (cap of a few hundred tokens, heading path in front), each carrying source, page, owner, last updated and the groups that may read it → embed only changed text (cache by hash of model and text) → upsert into PostgreSQL with pgvector by content hash, delete the chunks of removed pages, in one transaction → an index card with a fingerprint. Online: the employee's groups → embed the question (about 44 ms) → top 10 `WHERE` the chunk's groups meet the employee's (an approximate index at this size) → a budget of about 1,000 tokens → a grounded prompt (only the chunks, a label after each sentence, "I do not know." otherwise) → the model writes, streamed → citations checked by code → answer with links, or "I do not know." with the owner of the topic to ask → one log line with every chunk, rank, score and whether it was used.

**Deep dives.** Permissions: copied from the source, filtered inside the search, never in the prompt; changes of rights and deletions reach the index fast; a test that tries to read a forbidden page. Freshness: stale-index alarm, upsert of changed chunks, deletes. Evaluation: a golden set with answerable, unanswerable near-miss and hard questions, each with its evidence; retrieval and generation scored apart; both abstention rates; invented citations; read the answers. Safety: documents can carry instructions aimed at the model (prompt injection).

**Trade-offs and next.** Sections against fixed size, the budget against distractors, exact against approximate search, PostgreSQL against a dedicated vector database, strictness against wrong abstentions, each with the number of this phase (question 2). Next: hybrid search for codes and names, a reranker, then a bigger golden set to tell versions apart.

#### 2. What are the key trade-offs when designing a RAG system?

Say each one as decision, alternative, evidence, limit:

- **Retrieve or send everything:** retrieval got 30 of 30 at about 1,100 prompt tokens; the whole handbook 29 of 30 at 12,108 tokens and three times the time. Send everything only for small, fixed, public collections.
- **Chunk size:** with the 5 best chunks, sections with the heading path got 30 of 30 right answers at 811 prompt tokens, 64-token chunks 21 of 30 (a cut inside a date lost a fee); 512-token chunks found the answer as often as sections but cost 2,038 tokens of chunks against 654. Fixed size with about 15% overlap only when documents have no structure.
- **Keywords or meaning:** each put the right page first 25 times of 30, on different questions; meaning cannot tell 30 days from 90 (0.987). Combine them.
- **How much context:** 1 chunk 28 of 30, 10 within 1,000 tokens 30 of 30; on hard questions 40 chunks got 11 of 20 against 12 and leaked a managers-only chunk. More context means more distractors and cost.
- **Exact or approximate search:** exact is perfect and was 0.1 ms here; 91 ms over a million in NumPy, 171 ms over 100,000 rows in PostgreSQL. Approximate past a few hundred thousand chunks, with recall measured.
- **Where vectors live:** a file is fastest (0.10 ms) but has no filters, no partial updates, and every program loads it; PostgreSQL gives filters, upserts and transactions at 1.6 ms; a dedicated vector database at hundreds of millions.
- **Prompt strictness:** the grounded prompt declined 12 of 12 unanswerable questions against 9, with no wrong abstention on these questions, for 83 tokens and about 0.2 s; stricter prompts move mistakes from invented answers to wrong abstentions, so measure both.
- **Updates:** upsert by content hash wrote 6 kB for one edit against 645 kB for everything; a new embedding model or chunking still means a full rebuild.
- **RAG or fine-tuning:** facts in documents, behavior in weights.

#### 3. Walk me through an AI project end to end.

About 420 words, three minutes, from the work of this phase (say that it is a project of your own):

- **Situation:** In a project of my own, I built a support assistant for a made-up company, Orbit, whose handbook of 19 pages was written for the project, so that no model could know it. Asked without it, a local Qwen3-8B model invented the rules in a calm voice: 7 days to report a broken blender instead of 90. Six of 30 test answers passed my check, all by lucky guesses, and none said "I do not know".
- **Task:** The assistant had to answer only from the handbook, show the section behind every sentence, say "I do not know" when the handbook is silent, and never show a customer a managers-only page.
- **Action:** I made four decisions, each measured on 30 questions with known answers and 12 the handbook does not answer. I cut the pages at their headings and put the heading path in front of each chunk, because fixed 64-token chunks cut a date in half and lost the return fee: 21 of 30 right, against 30 of 30 at 811 prompt tokens. I set the context budget in tokens, not in chunks: 300 tokens lost two questions, 1,000 lost none, and a log of every retrieved chunk showed why. I wrote a grounded prompt with a label after each sentence and an exact "I do not know.": it declined 12 of 12 unanswerable questions instead of 9, and no citation was invented. And I moved the vectors into PostgreSQL with pgvector, so the search filters by reader inside the query; it returned the same top 10 as before for all 30 questions.
- **Result:** 30 of 30 right and 12 of 12 declined, about 2 seconds an answer, almost all of it the model writing. Then I wrote 20 harder questions aimed at the traps, look-alike rules and dated changes: only 12 right. Sorting the 8 failures, 6 were the model picking a look-alike rule that was in its prompt, and 2 were the search. A bigger budget saved one and broke two. *[One sentence of what you learned.]*
- **Next:** a reranker and keyword search next to meaning search for the retrieval failures, a prompt that reasons before it decides for the generation failures, and a bigger golden set to tell versions apart.

What to notice: the honest frame comes first; a number in every part; decisions, not tools; the weak result told by the speaker. Expect the follow-ups of questions 2, 4 and 5.

#### 4. What was your most technically challenging project, or the hardest part of it?

Tell the hard questions of 'Why RAG fails' in STAR form, about two minutes:

- **Situation:** the assistant got 30 of 30, and that looked finished; but each of the 30 questions had one fact in one chunk, in the handbook's own words.
- **Task:** find out where it really breaks, and why, before changing anything.
- **Action:** I wrote 20 questions aimed at seven kinds of trap, with the evidence each needs, before running any of them, and a rule for verdicts. I read all 80 answers: the automatic check had called 18 of 20 right, reading found 12. I sorted the 8 wrong ones with a mechanical rule: evidence in the prompt means a generation failure, evidence missing means a retrieval failure. Six were generation failures: the model chose a look-alike rule that sat next to the right one, which the cosine of 0.987 between the 30-day and the 90-day rule predicts. Two were retrieval: one cut by the budget, one ranked 59th because the question said "beer" and the page "alcoholic drinks". I tried the obvious fix, a bigger budget: it saved one and broke two, and pulled a managers-only chunk into a prompt. The grounded prompt fixed three generation failures and broke two, and changed no retrieval failure.
- **Result:** a clear split of what to fix where, and one rule I keep: measure every fix in both directions, what it saves and what it breaks. *[What surprised you.]*

For a data engineering panel, the same question can be answered with the data path (theory part 6): the move to an image with pgvector on the same volume, the order of the undo, and the upsert that writes only what changed.

#### 5. How would you know your RAG system is ready before launch, and that it still works after?

- **Before:** a golden set with answerable questions, unanswerable near-misses (a look-alike fact sits in the chunks) and hard questions aimed at the traps, each with its evidence written before running. Score retrieval on its own (is the evidence in the top k, in the prompt?), then the answers by reading or with a grader that reads, because a check for numbers passed 18 hard answers where 12 were right. Count both abstention rates (12 of 12 and 0 of 30 here), invented citations (0 of 42), and the citations that point to the chunk with the answer (29 of 30). Compare with the baselines: no documents 6 of 30, everything in the prompt 29 of 30.
- **An ablation** tells what each part is worth: a fake embedder got 24 of 30 against 30.
- **After:** a log line per answer with every chunk; watch the share of "I do not know", invalid citations, feedback and handovers to people; an alarm when the index is stale; sort a week of failures into the two piles and fix the bigger one; add every failure to the golden set and run it after every change of prompt, model, chunks or index.

#### 6. Your system answers from 19 pages. What breaks first when it must answer from a whole company's documents, for thousands of questions an hour?

Take the estimate of theory part 4 (assumed: 20,000 documents, about 300,000 chunks, 2,000 questions an hour) and go stage by stage:

- **The exact search.** Over our 108 chunks it is nothing; over 300,000 chunks an exact search in PostgreSQL would take about 0.5 s (171 ms per 100,000 rows). An approximate index (pgvector has two kinds, HNSW and IVFFlat) or the 2-byte `halfvec`, with **recall** (the share of the true nearest chunks that the approximate search still finds) measured against the exact result.
- **The card that writes the answers.** One answer at a time at 1.76 s is about 2,045 answers an hour, and the load is about 2,000: no room for a busy morning. A serving engine that writes many answers at once, or more cards, and streaming for the first words.
- **The first build.** About 10 ms a chunk: 300,000 chunks ≈ 50 minutes on one card; then only changes, thanks to the cache and the upsert.
- **Freshness and deletes** become a pipeline on a schedule instead of a command run by hand.
- **Not the embedding of the question** (44 ms) and not the budget (4 ms).

---

<!-- nav:start -->
**Previous:** [036 · Drill: build a RAG from an empty file](036-drill-build-a-rag-from-an-empty-file.md) · **Next:** [038 · Window functions: ranking](../phase-04-analytics-sql/038-window-functions-ranking.md) · [Phase 03: Ask the documents](README.md) · [Roadmap](../../ROADMAP.md)

**Next milestone:** *A model learns with ten lines of math that you wrote yourself.* (Gradient descent by hand, in 17 iterations)
<!-- nav:end -->
