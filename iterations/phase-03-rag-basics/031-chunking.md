# 031 · Chunking

`AI` · `Build` · [Phase 03: Ask the documents](README.md) · 30 minutes

**Goal:** cut Orbit's handbook into pieces that a search can find one by one. Try two ways of cutting (every N tokens, or at the headings of each page), small pieces and large ones, with and without overlap. Measure on the thirty handbook questions how each choice helps or hurts the search, what it costs in prompt tokens, and find the cases where a cut in the middle of a rule loses the answer.

**You will learn:** what a chunk is and why a RAG system cuts its documents; fixed-size chunking and how to count its chunks; what overlap saves and what it costs; structure-aware chunking along headings, with a size cap; which metadata every chunk must keep, and how the heading path helps the search; how to choose a chunk size by measuring, not by guessing.

**Words you need first:**

- **Token:** a small piece of text, a word or part of one, that a language model reads as one unit ('Tokens and generation'). Prices, speed and size limits are all counted in tokens.
- **Handbook:** Orbit's invented book of rules in `docs/handbook/`, nineteen pages and an index, and its thirty questions with right answers in `evals/handbook_questions.json` ('What RAG is, and the simplest one').
- **Keyword search:** the search of 'What RAG is, and the simplest one': the text that shares the most words with the question wins.
- **Embedding:** a list of 1,024 numbers that Qwen3-Embedding-0.6B makes from a text, so that texts with a similar meaning get similar lists ('Embeddings: meaning as numbers'). **Search by meaning** ranks texts by how close their embeddings are to the question's ('Search by meaning in NumPy').
- **Top-k:** the k best results of a search; the top 5 are the five best.

> **From Sam, finance:** Ines says that once search by meaning is in, the assistant should read the five best results, not only the first, because one page is sometimes the wrong one. Five whole handbook pages are about 3,500 tokens for every question, and the answer is usually one sentence. We pay for each of those tokens, on every question, a million times a month. Cut the pages into smaller pieces, and show me that it does not cost us right answers.

## How to use this page

Everything for this iteration is on this one page. Work from top to bottom, and do not look at the answers before you have answered.

| Step | What you do | Time |
|---|---|---|
| [Quiz before](#quiz-before) | Answer 10 questions about earlier iterations, then check them | 5 min |
| [Theory](#theory) | Read the ideas behind this iteration | 5 min |
| [Practice](#practice) | Look at the chunks, read the chunker, measure, find a broken rule | 10 min |
| [Quiz after](#quiz-after) | Answer 10 questions about what you did, then check them | 5 min |
| [Interview questions](#interview-questions) | Answer two out loud, then compare with the model answers | 5 min |
| [Finish](#finish) | Write down your scores and what you measured, and save your work | 2 min |
| [Answers](#answers) | All the answers, at the end of the page | |

## Quiz before

All 10 questions come back to what earlier iterations taught: the handbook and its loader, the embeddings and the search by meaning that this iteration feeds with smaller pieces, how tokens are cut (a chunk size is counted in tokens), how a model reads a long prompt, delimiters in a prompt, and the ablation of 'How to read a paper', which this page uses to measure one part at a time. Each one is marked *review* with the iteration it comes from. Write your answer on the **Your answer** line under each question, or run `uv run python scripts/quiz.py 031` to answer by clicking. Answer all 10 first, and only then check them in [Answers: quiz before](#answers-quiz-before) at the end of this page.

A few words used below: a **token** is a small piece of text that a language model reads as one unit; an **embedding** is a list of numbers that stands for the meaning of a text; the **handbook** is Orbit's invented book of rules in `docs/handbook/`.

**1.** *(review: 'What RAG is, and the simplest one')* `load_handbook()` (the function that reads the handbook's pages) leaves out `README.md`, the index page that lists every other page, unless you ask for it. Why?

- A. The index is written in a different format that the loader cannot read
- B. The index is for managers only
- C. The index is too long to fit into the context window
- D. It names every topic in a few words, so a search would find it for almost any question, while it holds none of the rules

**Your answer:**

**2.** *(review: 'Tokens and generation')* The tokenizer of Qwen3 (the program that cuts text into tokens) reads the year "2026". How many tokens does it make of it?

- A. 1
- B. 2
- C. 3
- D. 4

**Your answer:**

**3.** *(review: 'Messages, roles and the context window')* What does **lost in the middle** mean?

- A. A prompt longer than the context window loses its middle part, which the server cuts out
- B. A model uses what stands at the start and at the end of a long prompt better than what stands in the middle, so even a prompt that fits is not read evenly
- C. The middle layers of a model forget the question
- D. The answer stops in the middle when `max_tokens` is reached

**Your answer:**

**4.** *(review: 'Search by meaning in NumPy')* Searching the 19 handbook pages by meaning, which step took the most time per question?

- A. The matrix-vector product with all the stored vectors, because it multiplies 1,024 numbers for every page
- B. Sorting the 19 scores
- C. Turning the question into a vector with the embedding model: about 48 ms, against about 0.1 ms for the search itself
- D. Loading the stored vectors from the disk for every question

**Your answer:**

**5.** *(review: 'Embeddings: meaning as numbers')* Qwen3-Embedding-0.6B makes an embedding of a five-word question and one of a whole handbook page of 1,000 tokens. How long are the two vectors?

- A. The page's vector is 200 times longer, one number per token
- B. The question's vector is longer, because questions carry an instruction in front
- C. They have no fixed length; it depends on the language
- D. Both have the same 1,024 numbers, whether the text is a word, a sentence or a whole page

**Your answer:**

**6.** *(review: 'What RAG is, and the simplest one')* Under the title of each handbook page there is a line such as `*Audience: everyone · Owner: Customer support · Last updated: 2026-03-02*`. What does `load_handbook()` do with it?

- A. It removes it, because it is not part of the rules
- B. It keeps it in the page's `meta` as a dictionary: who may read the page, who owns it, when it last changed
- C. It uses it to sort the pages by date
- D. It sends it to the model as the system message

**Your answer:**

**7.** *(review: 'How to read a paper')* What is an **ablation** in a paper's experiments?

- A. Repeating the same experiment many times to draw error bars
- B. Comparing the new method with the best method of other authors
- C. Removing one part of a system, keeping everything else the same, and measuring again, to see what that part contributed
- D. Training the model on a smaller part of the data to save time

**Your answer:**

**8.** *(review: 'Prompting techniques')* Why do we put each handbook page into the prompt between tags such as `<page name="returns-and-refunds.md">` and `</page>`?

- A. The model server refuses text without tags
- B. They are delimiters: markers that show the model where each piece of text starts and ends, and where it came from
- C. They make the prompt shorter
- D. They switch on the model's search mode

**Your answer:**

**9.** *(review: 'Tokens and generation')* Qwen3's tokenizer cuts "The data warehouse" into three tokens. Where does the space before "data" go?

- A. Into the token of the next word: the token is " data", a space and the word
- B. Into a token of its own
- C. Into the token before it: "The "
- D. Nowhere: spaces are thrown away

**Your answer:**

**10.** *(review: 'Search by meaning in NumPy')* Brute-force search compares the question with every stored vector. The number of stored vectors doubles. What happens to the time of one search?

- A. It about doubles: the work grows in step with the number of vectors
- B. It grows four times
- C. It stays the same, because the question is still one vector
- D. It grows by one step only, like a search in a sorted list

**Your answer:**

**Done?** Check yourself in [Answers: quiz before](#answers-quiz-before), then come back and read the theory.

## Theory

Why a RAG system cuts its documents into pieces, the two main ways to cut, what overlap does, which facts each piece must carry with it, and how to choose the size. Every new word is explained the first time it appears. All numbers come from the lab of this iteration, [`labs/031-chunking/chunk_lab.py`](../../labs/031-chunking/chunk_lab.py), run on our server.

### 1. Why cut the pages at all

A **chunk** is one piece of a document, small enough to be searched on its own and pasted into a prompt next to other pieces. **Chunking** is cutting documents into chunks. It happens once, before any question, in the half of a RAG system (retrieval-augmented generation: find the text first, then let the model answer from it) that prepares the documents.

Think of a library that lends whole books to someone who asked for one recipe. They carry the whole book home, and search it again. A better library lends the page with the recipe, labelled with the book and the chapter it came from. Chunks are those labelled pages.

Until now the handbook was searched page by page. Three things go wrong with whole pages:

- **One vector for many topics.** An embedding gives every text the same 1,024 numbers, whether it is one sentence or a page of 1,369 tokens. A page about returns that also talks about Orbit Credit, delivery fees and instalments gets a vector that is a kind of average of all of them. 'Search by meaning in NumPy' saw the result: for "If I take my refund as Orbit Credit instead of money, how much extra do I get?", search by meaning put *Gift cards* first, because the 5% sentence is a small part of a long page about returns.
- **The prompt pays for the whole page.** The answer is usually one sentence, but the model reads the page around it. Sam's number: the five best whole pages cost a median of **3,386 tokens** of text (3,542 tokens of prompt with the instructions), on every question.
- **Pages can be longer than any limit.** Our longest page has 1,369 tokens; a contract or a manual has hundreds of thousands. Every embedding model has a limit on how much it reads (Qwen3-Embedding-0.6B reads up to 32,768 tokens; older models built on BERT, a well-known model of 2018, read at most 512), and a context window (the most tokens a model can read at once) holds only so many pages.

The price of cutting: a chunk can lose what made it make sense. A sentence such as "It costs R$ 19.90" means nothing if the chunk does not say what "it" is. The rest of this theory is about cutting so that the pieces stay findable and keep their meaning.

### 2. Fixed-size chunking

**Fixed-size chunking** cuts the text into windows of the same number of tokens, one after another, without looking at what the text says. The number is the **chunk size**. With a size of 64 tokens, tokens 0 to 63 are the first chunk, 64 to 127 the second, and so on; the last chunk is whatever is left.

How many chunks does a page give? With a size of s tokens and a text of T tokens:

> chunks = ⌈T ÷ s⌉

Read it as "T divided by s, rounded up" (the brackets ⌈ ⌉ mean "round up to the next whole number", because a leftover piece is a chunk too). *Returns and refunds* has T = 1,369 tokens of text under its title. With s = 64: 1,369 ÷ 64 = 21.4, rounded up **22 chunks**. With s = 128: 10.7, so **11**. The whole handbook (11,177 tokens without the titles) gives 184 chunks of 64 tokens, 96 of 128, 53 of 256.

It is simple, fast, and every chunk has the same cost in the prompt. Its weakness is that the cut is **blind**. Here is the end of chunk 7 and the start of chunk 8 of *Returns and refunds*, with a size of 64:

```
chunk 7:  ... Gift cards are explained in [Gift cards](gift-cards.md).
          ### What a return costs
          **Since 1 March 20
chunk 8:  26, a change-of-mind return costs R$ 19.90**, taken from the refund. Before 1 March
          2026 change-of-mind returns were free, ...
```

The cut fell inside the year 2026 (Qwen3 makes one token of each digit). The heading "What a return costs" and the start of the date stayed in chunk 7, which is about items that cannot be returned. Chunk 8 holds the fee, but it no longer says that it is about the cost of a return, nor since when. For the question "How much does it cost to send back an item I no longer want?", neither search put chunk 8 among its first five, and Qwen3-8B, reading the five chunks it got, answered: "If you no longer want an item, the return is free, and you will receive a prepaid label to send it back." That is the rule for **broken** items, from another page. The answer was lost by a cut in the middle of a rule.

### 3. Overlap

**Overlap** means that neighbouring chunks share some tokens: each chunk starts a few tokens before the previous one ended. With a size s and an overlap o, the start moves forward by the **step**

> step = s − o

Read it as "the step is the size minus the overlap". With s = 64 and o = 10, the step is 54: the chunks start at tokens 0, 54, 108, 162, ... and tokens 54 to 63 are in the first chunk **and** in the second. The count becomes

> chunks = ⌈(T − o) ÷ (s − o)⌉

For *Returns and refunds*: (1,369 − 10) ÷ 54 = 25.2, rounded up **26** chunks instead of 22.

**What overlap guarantees.** A stretch of text of at most o + 1 tokens always lies whole inside at least one chunk, wherever the cuts fall. Why: the window that starts at or just before the stretch began at most s − o − 1 tokens earlier, so it still has at least o + 1 tokens of room. Example with s = 64, o = 10: a sentence on tokens 60 to 70 (11 tokens) is cut by the first window (0 to 63) and lies whole in the second (54 to 117). A sentence on tokens 50 to 70 (21 tokens) is cut by the first window and starts before the second: it is whole in no chunk. **A longer sentence is saved only by luck.**

Our fee sentence has 32 tokens, the table row with the chat's hours 31. With an overlap of 10, neither is guaranteed. We counted how many of the thirty answer sentences lie whole in at least one chunk (the column "whole" of the lab):

| Setting | Chunks | Answer sentences kept whole |
|---|---|---|
| fixed 64, no overlap | 184 | 21 of 30 |
| fixed 64, overlap 10 | 214 | 26 of 30 |
| fixed 128, no overlap | 96 | 28 of 30 |
| fixed 128, overlap 19 | 108 | 30 of 30 |
| fixed 256, no overlap / overlap 38 | 53 / 57 | 28 / 30 of 30 |

Overlap of about 15% of the size (10, 19, 38 tokens) kept every sentence whole from 128 tokens on. With 64-token chunks, 15% is too little for sentences of 30 tokens. For the fee question, the overlap happened to save it: the windows moved, and one chunk of 64/10 holds the heading "What a return costs" and the whole sentence, and search by meaning found it.

**What overlap costs.** More chunks (184 → 214 here), so more vectors to store and compare, and the same text stored twice. In a top 5 the neighbours can come back together: for "How many days do I have to pay a boleto before the order is cancelled?", keyword search on 64/10 returned chunks 1 and 2, and 5 and 6, of *Cancelling an order*: two pairs of near-copies took four of the five places, and the chunk with the answer was not among them. On 64-token chunks overlap even lowered keyword search from 23 to 20 answers in the top 5. Overlap repairs cut sentences; it does not repair a blind cut of a section in two.

### 4. Structure-aware chunking

**Structure-aware chunking** cuts where the document itself has seams: at headings, then between paragraphs, then between lines. The handbook is written in Markdown (a plain text format in which "## " starts a heading), so each page has a structure: a title, sections under "##", smaller sections under "###". Our version, `section_chunks()` in [`src/orbit/retrieval/chunking.py`](../../src/orbit/retrieval/chunking.py):

1. **Cut at every heading.** Each section, from its heading to the next heading, is one candidate chunk. The text between the facts line and the first heading (the page's introduction) is one too. A heading with no text under it ("## Change-of-mind returns" followed at once by "### The time limit") makes no chunk; it lives on in the heading path of the chunks below it (part 5).
2. **A size cap.** A section that fits under the cap (the most tokens a chunk may have; 256 here) stays whole, whatever its size. So the chunks have different sizes: the section *Delivery fees* is a chunk of 45 tokens, *When and how the money comes back* with its table one of 202.
3. **Split a too-long section gently.** First at blank lines (between paragraphs, lists and tables), then at line ends (between rows of a table or items of a list), and only for one line that is still too long, by tokens. Small neighbouring parts are joined again while they fit under the cap, and the heading is kept with the first part.

This "try the gentlest cut first" is often called **recursive splitting**: the popular splitter of LangChain (a Python library for building applications with language models) works the same way with the separators "\n\n" (a blank line), "\n" (a line end), " " and "" (any character), as the report of Chroma (a company that makes a database for vectors) in Read more describes. Other structure-aware choices: cut at sentences, or **semantic chunking**, which embeds every sentence and cuts where the meaning of neighbouring sentences changes most (more model work; not measured here).

The handbook has 103 sections; the longest has 363 tokens. With a cap of 256 they give **108 chunks**, with a median of 89 tokens. With a cap of 128 (142 chunks), a few long sections are split at their paragraphs and table rows. The page *Discount codes* has no section heading at all, so all of it is split at blank lines.

Remember the table of support hours. Fixed 64-token chunks cut it like this:

```
chunk 0:  ... ## Channels
          | Channel | When | First answer within |
          |---|---|---|
          | Chat
chunk 1:  in the app and on the website | Every day, **8:00 to 22:00** | 3 minutes |
          | Phone, 0800 777 0102 (free from any phone in Brazil) | Monday to Friday, **9:00
```

The word "Chat" and the header of the table are in one chunk, the hours in the next. For "When is Orbit's support chat open?", neither search returned chunk 1 among the first five, and the model, given other pieces of the page, answered "from 9:00 to 18:00": the phone's hours. The structure-aware chunk of the section *Channels* holds the heading, the header row and all four rows (216 tokens): both searches found it, and the model answered right.

### 5. Metadata: what every chunk carries

**Metadata** is facts about a chunk rather than its text. A chunk without them is a sentence found on the floor: you cannot say where it came from, whether it is still valid, or who may see it. Our `Chunk` keeps:

| Field | Example | What it is for |
|---|---|---|
| `page`, `title` | `returns-and-refunds.md`, "Returns and refunds" | Show the source of an answer (a **citation**), and check it |
| `headings` (the **heading path**) | ("Returns and refunds", "Change-of-mind returns", "What a return costs") | Tell the search, the model and the reader what the chunk is about |
| `position`, `start`, `end` | chunk 4, characters 2,171 to 2,631 | Order the chunks, fetch the neighbours of a chunk, find it again in the page |
| `meta` | {"Audience": "everyone", "Owner": "Customer support", "Last updated": "2026-03-02"} | Filter by who may read it, prefer the newest |
| `tokens` | 125 | Fit chunks into a budget of prompt tokens |

The `id` of a chunk, such as `returns-and-refunds.md#4`, is its page and its position.

The `meta` comes from the facts line of the page header, and every chunk of a page gets a copy. That is how a later iteration, 'Search that respects permissions', will keep the chunks of the page marked "managers only" (`Audience: managers`) away from a customer's question: by a filter on a field, before or after ranking.

**The heading path as part of the searched text.** A small section such as "### Large refunds: A refund of more than R$ 1,500 is checked by a team lead" never says "returns". `search_text()` puts the heading path in front of the chunk's text before it is searched:

```
Returns and refunds > Change-of-mind returns > What a return costs
### What a return costs

**Since 1 March 2026, a change-of-mind return costs R$ 19.90**, taken from the refund. ...
```

Measured with search by meaning on chunks by sections with a cap of 256: the right page came first for **27 of 30** questions without the heading path and **30 of 30** with it. It helps fixed-size chunks too, whose metadata also keeps the heading path at their first character: fixed 128/19 went from 27 to 29 answers in the top 5. (Adding a short summary of the whole page, written by a model, to every chunk goes one step further: 'Smarter chunks' tries it, with Anthropic's **contextual retrieval**.)

### 6. Choosing the chunk size

There is no size that is right for every collection, because the size trades two things against each other:

- **Small chunks** are precise: each one is about one thing, its vector is sharp, five of them are cheap in the prompt. But a rule cut in two is lost, a chunk may lose the words that say what it is about, and there are more chunks to store and compare.
- **Large chunks** keep rules and their context together. But a vector of many topics is blurred, the prompt pays for text it does not need, and five large chunks bring fewer different places of the handbook.

So we measured, on the thirty questions, at the level of chunks. For each setting and each search: **page@1** and **page@3** (a chunk of the right page is the first result, or among the first 3), **answer@5** (one of the first 5 chunks is from the right page **and** holds the answer, by the question's automatic check), and **tokens@5** (the median tokens of the first 5 chunks). A part of the lab's table, search by meaning:

| Setting | Chunks | page@1 | page@3 | answer@5 | tokens@5 |
|---|---|---|---|---|---|
| Whole pages | 19 | 25 | 30 | 30 | 3,386 |
| Fixed 64, no overlap | 184 | 26 | 29 | 21 | 319 |
| Fixed 64, overlap 10 | 214 | 26 | 30 | 22 | 320 |
| Fixed 128, overlap 19 | 108 | 25 | 30 | 27 | 639 |
| Fixed 256, overlap 38 | 57 | 25 | 29 | 29 | 1,186 |
| Fixed 512, no overlap | 30 | 25 | 29 | 30 | 2,038 |
| Sections, cap 256 | 108 | 27 | 29 | 30 | 575 |
| **Sections, cap 256, with the heading path** | 108 | **30** | **30** | **30** | **654** |

And with the keyword search of 'What RAG is, and the simplest one' on the same chunks, a different picture:

| Setting | page@1 | page@3 | answer@5 | tokens@5 |
|---|---|---|---|---|
| Whole pages | 25 | 30 | 30 | 3,606 |
| Fixed 64, no overlap | 21 | 26 | 23 | 319 |
| Fixed 128, no overlap | 25 | 28 | 28 | 639 |
| Sections, cap 256, with the heading path | 24 | 28 | 28 | 690 |

What the tables say:

- **64 tokens is too small** for this handbook: whatever the search, the answer reached the top 5 only 20 to 23 times of 30. Many rules here are one sentence of 30 tokens plus a heading.
- **Large fixed chunks find the answer and cost the prompt**: 512 tokens put it in the top 5 every time, at 2,038 tokens, six times the price of 64.
- **Sections with the heading path won for search by meaning:** every right page first, every answer in the top 5, at 654 tokens, about a fifth of five whole pages.
- **Keyword search prefers long texts.** It counts shared words, and a long text has more words: on chunks it fell from 30 to 28 for page@3. A search by counting words and a search by meaning do not want the same chunks; combining them is 'Hybrid search'.
- **The chunk size and the search must be chosen together**, and on your own questions. Chroma's report (Read more) measured other collections and found chunks of about 200 tokens without overlap consistently good there, and overlap adding repeated text; its numbers are for its collections, ours for our handbook.

Finally, the answers of Qwen3-8B (temperature 0, the five best chunks by meaning in the prompt; each time is the median over the 30 questions, and the table gives the median of three runs, which differed by up to half a second):

| Setting | Right answers | Median prompt tokens | Median time per answer |
|---|---|---|---|
| Whole pages (top 5) | 30 of 30 | 3,542 | 2.16 s |
| Fixed 64, no overlap | 21 of 30 | 481 | 1.78 s |
| Fixed 64, overlap 10 | 22 of 30 | 482 | 1.81 s |
| Fixed 128, overlap 19 | 27 of 30 | 792 | 1.90 s |
| Sections, cap 256 | 30 of 30 | 734 | 1.54 s |
| **Sections, cap 256, with the heading path** | **30 of 30** | **811** | **1.78 s** |

Sam's answer: the same 30 right answers as five whole pages, at **811 instead of 3,542 prompt tokens**, 4.4 times fewer, and a little faster. The 64-token chunks are cheaper still, and wrong nine times in thirty; one of the wrong answers invented a price ("costs 20% of the item's price" for an extended warranty that costs 18%): the chunk it got ends with "| Extended 24 | 2", the cut fell inside "24", and the price was in the next chunk, which the search did not return. **A rule of thumb from this:** start with structure-aware chunks with a cap of a few hundred tokens and the heading path, then measure page@k, answer@k and tokens on your questions, and read the misses.

The product keeps this choice: `chunk_pages()` cuts by sections with a cap of 256 by default, and `search_text()` adds the heading path. 'The whole RAG pipeline' connects it to the embeddings and the search.

### Key terms

| Term | Meaning |
|---|---|
| **Chunk** | One piece of a document, small enough to search on its own and to paste into a prompt with other pieces |
| **Chunking** | Cutting documents into chunks, once, before any question |
| **Chunk size** | The number of tokens in each chunk (fixed-size chunking), or the most a chunk may have (the size cap) |
| **Overlap** | The tokens that two neighbouring chunks share; each chunk starts a few tokens before the last one ended |
| **Step** | How far the start of the next chunk moves: the size minus the overlap |
| **Fixed-size chunking** | Cutting a text into windows of the same number of tokens, without looking at its meaning |
| **Structure-aware chunking** | Cutting at the document's own seams: headings, then blank lines, then line ends |
| **Size cap** | The most tokens a structure-aware chunk may have; longer sections are split further |
| **Recursive splitting** | Trying the gentlest cut first (blank lines), and a finer one (lines, then characters) only for pieces still too long |
| **Semantic chunking** | Cutting where the meaning of neighbouring sentences changes most, found with embeddings |
| **Metadata** | Facts about a chunk rather than its text: its page, heading path, position, audience, date |
| **Heading path** | The headings above a chunk, from the page title down, such as "Returns and refunds > Change-of-mind returns > What a return costs" |
| **answer@k** | Our chunk-level measure: one of the first k chunks is from the right page and holds the answer |

### Common mistakes

- Picking a chunk size from a blog post and never measuring it. Ours: 64 tokens lost the answer 9 times in 30; sections with headings never did.
- Cutting by characters or tokens and trusting overlap to fix it. Overlap guarantees whole only sentences of up to overlap + 1 tokens; our rules are about 30 tokens long.
- Throwing the metadata away. Without the page you cannot cite, without the audience you cannot filter, without the heading path the chunk "It costs R$ 19.90" has no subject.
- Judging chunking only by "the right page was found". A chunk of the right page that does not hold the answer is a miss; measure at the chunk level (answer@k), and read the chunks.
- Choosing the chunk size without the search. Keyword search liked long chunks, search by meaning liked sections; test each pair.
- Forgetting the prompt. Five chunks of 512 tokens are 2,000 tokens a question; count tokens@k next to the quality.
- Cutting tables row by row without their header. A row "| in the app ... | Every day, 8:00 to 22:00 |" no longer says it is about the chat.
- Letting near-copies fill the top k. With overlap, neighbours can come back as pairs; keep fewer chunks per page, or merge neighbours before the prompt.

### Read more

- Brandon Smith and Anton Troynikov, [*Evaluating Chunking Strategies for Retrieval*](https://www.trychroma.com/research/evaluating-chunking) (Chroma, 2024): a measurement of chunk sizes, overlap and splitters on five collections, at the level of tokens. Read the conclusions.
- Pinecone (another company that makes a database for vectors), [*Chunking Strategies for LLM Applications*](https://www.pinecone.io/learn/chunking-strategies/): the main ways to chunk, explained with pictures.
- Anthropic, [*Introducing Contextual Retrieval*](https://www.anthropic.com/news/contextual-retrieval) (2024): what chunks lose when they are cut out, and how a short context in front of each one helps. 'Smarter chunks' builds it.
- The model card of [Qwen3-Embedding-0.6B](https://huggingface.co/Qwen/Qwen3-Embedding-0.6B): the instruction in front of questions, and the limit of 32,768 tokens.

## Practice

You need a terminal (a text window where you type commands) in the project folder: `cd ~/orbit`. Steps 1, 2 and 4 need no graphics card. Step 3 uses the embedding model on GPU 0, and the optional part of step 5 the model server.

### 1. Look at the chunks of one page (2 min)

The file [`src/orbit/retrieval/chunking.py`](../../src/orbit/retrieval/chunking.py) is the chunker of the product. Run as a program, it prints the chunks of one page with their sizes and heading paths:

```bash
uv run python -m orbit.retrieval.chunking returns-and-refunds.md --strategy fixed --size 64
uv run python -m orbit.retrieval.chunking returns-and-refunds.md --strategy sections --size 256
```

(`--strategy fixed` cuts every 64 tokens, `--strategy sections` cuts at headings with a cap of 256 tokens; `--overlap 10` adds overlap to fixed chunks; `--rough` counts words instead of Qwen3's tokens. Only the tokenizer is loaded, no model.) In the first output, find chunk 7 and chunk 8: the cut inside "Since 1 March 20 | 26" of theory part 2. In the second, the 12 chunks of the page, from 45 to 202 tokens, each with its heading path:

```
=== returns-and-refunds.md#4  125 tokens  Returns and refunds > Change-of-mind returns > What a return costs
### What a return costs

**Since 1 March 2026, a change-of-mind return costs R$ 19.90**, taken from the refund. ...
```

### 2. Read the chunker (2 min)

Open `chunking.py` and read four places:

- `qwen_token_spans()`: the tokenizer of our models, asked with `return_offsets_mapping=True` for where each token starts and ends in the text (its **span**). The chunker cuts the original text at those positions, so a chunk is always an exact slice of the page, never text rebuilt from token numbers.
- `token_windows()`: the windows of fixed-size chunking, the formula step = size − overlap of theory part 3, in six lines.
- `section_chunks()` and `pack()`: the cut at headings, the cap, and the gentle splitting (blank lines, then lines, then tokens).
- The class `Chunk`: its metadata fields, `id`, and `search_text()`, which puts the heading path first.

### 3. Measure every setting (3 min)

The lab script [`labs/031-chunking/chunk_lab.py`](../../labs/031-chunking/chunk_lab.py) cuts the handbook in 16 ways and searches the thirty questions in each. First with keyword search only, about 9 seconds, no graphics card:

```bash
uv run python labs/031-chunking/chunk_lab.py measure --no-embed
```

Then with search by meaning too. It loads Qwen3-Embedding-0.6B on the graphics card chosen by `CUDA_VISIBLE_DEVICES` (here GPU 0), embeds every chunk of every setting with `sentence-transformers` (the library that runs embedding models), with the model card's instruction in front of each question, and takes about 35 seconds:

```bash
CUDA_VISIBLE_DEVICES=0 uv run python labs/031-chunking/chunk_lab.py measure
```

A part of what we got (keyword columns first, then meaning):

```
setting                          chunks median tok whole | keyw p@1 p@3 p@5 ans@5 tok@5 | mean p@1 p@3 p@5 ans@5 tok@5
whole pages                          19        535    30 |       25  30  30    30  3606 |       25  30  30    30  3386
fixed 64 / 0                        184         64    21 |       21  26  29    23   319 |       26  29  29    21   319
fixed 64 / 10                       214         64    26 |       22  28  28    20   320 |       26  30  30    22   320
fixed 128 / 19                      108        128    30 |       25  28  28    26   640 |       25  30  30    27   639
sections cap 256                    108         89    30 |       24  28  28    26   671 |       27  29  30    30   575
sections cap 256 + headings         108         89    30 |       24  28  28    28   690 |       30  30  30    30   654
```

"whole" counts the questions whose answer sentence lies whole in at least one chunk. The full table, all 16 settings, is in [`labs/031-chunking/results.md`](../../labs/031-chunking/results.md). Look for the three lessons of theory part 6: 64 is too small, sections with headings win for meaning, keyword search likes long texts.

### 4. Find a rule that was cut (2 min)

The command `case` shows, for one question, the chunks that hold its answer under three settings, and what each search returned:

```bash
CUDA_VISIBLE_DEVICES=0 uv run python labs/031-chunking/chunk_lab.py case 2
CUDA_VISIBLE_DEVICES=0 uv run python labs/031-chunking/chunk_lab.py case 19 --settings "fixed 64 / 0,sections cap 256 + headings"
```

(Add `--no-embed` to see only the keyword search, without a graphics card.) For question 2 (the cost of a return) the end of what we got:

```
================ fixed 64 / 0: 184 chunks
--- returns-and-refunds.md#8 (64 tokens, WHOLE ANSWER) Returns and refunds > Change-of-mind returns > What a return costs
26, a change-of-mind return costs R$ 19.90**, taken from the refund. ...
meaning top 5: damaged-and-wrong-items.md#8, returns-and-refunds.md#0, ...  -> answer in the top 5: NO

================ fixed 64 / 10: 214 chunks
--- returns-and-refunds.md#9 (64 tokens, WHOLE ANSWER) ...
### What a return costs

**Since 1 March 2026, a change-of-mind return costs R$ 19.90**, taken from the refund. ...
meaning top 5: returns-and-refunds.md#0, seller-rules.md#12, returns-and-refunds.md#9, ...  -> answer in the top 5: yes
```

Notice that chunk 8 of 64/0 **does** carry the heading path "What a return costs" in its metadata: the metadata knew what the text no longer said. That is why adding the heading path to the searched text helps even fixed-size chunks.

### 5. The answers, and the tests (1 min)

Optional, with the model server running in a second terminal (`CUDA_VISIBLE_DEVICES=0 uv run uvicorn orbit.serving.llm_server:app --port 8000`, as in 'What RAG is, and the simplest one'): the five best chunks by meaning go into the prompt, and Qwen3-8B answers. Six settings, 180 answers, about 7 minutes:

```bash
CUDA_VISIBLE_DEVICES=0 uv run python labs/031-chunking/chunk_lab.py answers --server http://127.0.0.1:8000
```

It prints the table of theory part 6, and every wrong answer. The tests need no model and no graphics card: they cut made-up pages with a rough tokenizer (every word and punctuation mark is one token):

```bash
uv run pytest tests/test_retrieval_chunking.py tests/test_lab_031_chunking.py
```

The 29 tests check the windows with and without overlap, that overlap keeps a short cut sentence whole, the heading paths, that headings without text make no chunk, that long sections are split at blank lines first, that every chunk of the real handbook is an exact slice of its page with its page's metadata, and the small functions of the lab. Stop the server with Ctrl+C if you started it.

### What you built

- **The product's chunker**, `src/orbit/retrieval/chunking.py`: fixed-size chunks by tokens with overlap, structure-aware chunks by Markdown headings with a size cap, every chunk with its page, title, heading path, position and the page's facts line; sections with a cap of 256 and the heading path by default.
- **A chunking lab**, `labs/031-chunking/`: 16 settings, two searches, measured at the chunk level (page@1, page@3, answer@5, tokens@5, answer sentences kept whole), the `case` view of a cut rule, and the answers of the model.
- **The numbers for Sam:** sections with the heading path found every right page first and every answer in the top 5; with them, Qwen3-8B answered 30 of 30 at 811 prompt tokens, against 30 of 30 at 3,542 with five whole pages; chunks of 64 tokens cost 481 tokens and got 21 of 30.

## Quiz after

Ten questions about what you just did and saw. A few words used in them: a **chunk** is one piece of a handbook page; the **chunk size** is how many tokens (small pieces of text) it has; **overlap** is the tokens two neighbouring chunks share; **answer@5** means one of the first 5 chunks is from the right page and holds the answer. Answer all 10, then check them in [Answers: quiz after](#answers-quiz-after).

**1.** With fixed chunks of 64 tokens, chunk 8 of *Returns and refunds* starts with "26, a change-of-mind return costs R$ 19.90**". What went wrong for the question about the cost of a return?

- A. The chunk is too large, so its embedding is blurred
- B. The tokenizer broke the price 19.90 into pieces, so the chunk holds no price
- C. The chunk is from a page that is not about returns
- D. The cut fell inside "Since 1 March 2026": the heading "What a return costs" and the start of the date stayed in chunk 7, so chunk 8 no longer says what it is about, and no search put it in the top 5

**Your answer:**

**2.** *Returns and refunds* has 1,369 tokens under its title. How many fixed chunks does it give with a size of 64 and an overlap of 10?

- A. 21
- B. 22
- C. 25
- D. 26

**Your answer:**

**3.** With a chunk size of 64 and an overlap of 10, which sentences are sure to lie whole inside at least one chunk, wherever the cuts fall?

- A. Every sentence of at most 11 tokens (the overlap plus one); a longer one is whole only by luck
- B. Every sentence of at most 64 tokens
- C. Every sentence, because overlap repeats the text
- D. Only sentences that start at a multiple of 54

**Your answer:**

**4.** With search by meaning and chunks by sections (cap 256), the right page came first 27 times of 30 without the heading path in the searched text, and 30 times with it. Why does the heading path help?

- A. It makes every chunk longer, and longer chunks always win
- B. A small section such as "A refund of more than R$ 1,500 is checked by a team lead" never says what it is about; "Returns and refunds > ... > Large refunds" in front adds the topic words to its vector
- C. The model card of the embedding model asks for headings
- D. It removes the stop words from the chunk

**Your answer:**

**5.** Qwen3-8B answered 30 of 30 with the five best whole pages (3,542 prompt tokens) and 30 of 30 with the five best section chunks with their heading path (811 prompt tokens). What do you tell Sam?

- A. The same right answers at about a quarter of the prompt tokens, and a little faster: the chunks win on cost, without losing answers on these questions
- B. Whole pages are better, because they hold more context
- C. Chunks are cheaper but lose answers
- D. Both cost the same, because the model reads only the part it needs

**Your answer:**

**6.** On 64-token chunks, overlap lowered keyword search from 23 to 20 answers in the top 5, although it raised the answer sentences kept whole from 21 to 26. What is one reason seen in the lab?

- A. Overlap deletes the stop words of the chunks
- B. Overlap makes the chunks larger than 64 tokens
- C. Neighbouring chunks share text, so pairs of near-copies come back together and take places in the top 5; for the boleto question, two pairs of neighbours took four of the five places
- D. Keyword search cannot read chunks that start in the middle of a word

**Your answer:**

**7.** A customer must never see chunks of the page marked "managers only". Which part of the chunk lets the search keep them out?

- A. Its position in the page
- B. Its number of tokens
- C. The words of its text
- D. Its metadata: the `meta` copied from the page's facts line, with `Audience: managers`, which a filter can check

**Your answer:**

**8.** For "When is Orbit's support chat open?", with fixed 64-token chunks, the model answered "from 9:00 to 18:00". The chat is open from 8:00 to 22:00. What happened?

- A. The model ignored the right chunk it was given
- B. The cut split the table: "Chat" and the header stayed in one chunk, and "in the app and on the website | Every day, 8:00 to 22:00" went to the next, which no search returned; the model answered from other rows, the phone's hours
- C. The handbook gives two different hours for the chat
- D. The page about support is marked "managers only"

**Your answer:**

**9.** Why not choose 64-token chunks, the cheapest in the prompt (481 tokens)?

- A. They are too slow to embed
- B. Many rules are about 30 tokens with a heading in front, and 64-token cuts split them: the answer reached the top 5 only 21 to 23 times of 30, and the model got 21 of 30 right, once inventing a price
- C. The embedding model refuses texts shorter than 128 tokens
- D. 64 is not a multiple of the model's dimension

**Your answer:**

**10.** `section_chunks()` must split a section of 363 tokens with a cap of 256. In which order does it try the cuts?

- A. In the middle of the section by tokens first, then at sentences
- B. At random lines, keeping the pieces of equal size
- C. At blank lines first (between paragraphs, lists and tables), then at line ends, and by tokens only for one line that is still too long; the heading stays with the first piece
- D. It does not split: a section is always one chunk, whatever its size

**Your answer:**

**Done?** Check yourself in [Answers: quiz after](#answers-quiz-after).

## Interview questions

After this iteration you can answer these. Pick two, say your answer out loud in under 2 minutes, then compare with the [model answers](#answers-interview-questions) at the end of this page.

A few words appear in almost every question:

- **RAG** (retrieval-augmented generation): find the text that holds the answer first, put it into the prompt, then let the model write the answer from it.
- **Chunk:** one piece of a document, searched on its own; **chunk size** its length in tokens (small pieces of text); **overlap** the tokens two neighbouring chunks share.
- **Embedding:** a list of numbers that stands for the meaning of a text.

### AI engineering

**1. How do you split documents into chunks, and how do you choose the chunk size?**

*Think of the two ways to cut, of what small and large chunks each lose, of overlap, of metadata, and of how you would measure the choice.*

**2. A chunk was cut in the middle of a rule, and the answer is lost. How do you notice, and what do you do?**

*Think of measuring at the level of chunks, of reading the chunks of the misses, and of four repairs: overlap, cutting at structure, the heading path, larger chunks or neighbours.*

### Coding

**3. Write a chunker with overlap.**

*Think of the step (size minus overlap), of the last window, of the cases that must be refused, and of cutting the text by token positions, not by rebuilt text.*

### Data engineering

**4. Where does chunking sit in a document pipeline, and what happens when a document changes?**

*Think of the steps before and after it, of the ids of chunks, of what must be embedded again, and of the metadata you store with each chunk.*

### From the question banks

The folder [questions/](../../questions/) holds three lists of interview questions, with an estimate of how often each one is asked: **AI** (AI engineering), **DE** (data engineering) and **ML** (machine learning engineering). The number is the question's number in its list. This iteration prepares you for the questions below. Ask yourself each one. The last column says where on this page the answer is.

| Bank | Question | Where the answer is |
|---|---|---|
| AI 4 · ML 267 | Chunking strategies and the trade-offs of the chunk size | [Interview question 1](#answers-interview-questions), [Theory, parts 2 to 6](#2-fixed-size-chunking) |
| AI 54 | Write a chunker with overlap | [Interview question 3](#answers-interview-questions), [Theory, part 3](#3-overlap) |
| DE 498 | Chunking in a data pipeline: how documents are cut, stored and kept up to date | [Interview question 4](#answers-interview-questions), [Theory, part 5](#5-metadata-what-every-chunk-carries) |

## Finish

1. Add a row for this iteration to the [progress table](../README.md#progress), with your two quiz scores and the date, for example:

```
| 031 | [Chunking](phase-03-rag-basics/031-chunking.md) | Build | 6/10 | 9/10 | 2027-01-23 |
```

2. Add what you measured to the [scoreboard](../../docs/scoreboard.md), with your own numbers from steps 3 and 5 of the practice (put the next free number in the first column):

```
| N | 031 · Chunking | Chunks by sections (cap 256 tokens) with the heading path, search by meaning, top 5, on 30 handbook questions | right page first 30/30, answer in the top 5 30/30, 654 tokens; Qwen3-8B 30/30 right at 811 prompt tokens | five whole pages: 30/30 at 3,542 tokens; fixed 64 tokens: answer in the top 5 21/30, Qwen3-8B 21/30 | `uv run python labs/031-chunking/chunk_lab.py measure` and `answers`, with the model server running |
```

3. Update the counts in the README (how many iterations you have finished, how ready you are for each interview, how far the next milestone is):

```bash
uv run python scripts/build_roadmap.py
```

4. Save a snapshot of your work in git (the project's history) and upload it:

```bash
git status
git add -A
git commit -m "Iteration 031: chunking"
git push
```

## Answers

Open each part only after you have answered its questions.

### Answers: quiz before

**1. D.** Taught in 'What RAG is, and the simplest one'. The index names every topic of the handbook in a few words, so a search would match it for almost any question, and it holds none of the rules. Leaving it out keeps it from pushing the real pages down. (Chunks bring the same danger in a smaller form: a short, general chunk can match many questions.)
*Why not the others:* A: it is Markdown like every other page. B: it is for everyone; the managers-only page is *Internal: refund approvals and the support team*. C: it is one of the shortest pages.

**2. D.** Taught in 'Tokens and generation'. Qwen3 cuts every digit into its own token, so "2026" is 4 tokens, and "2026-12-19 12:27:33" was 19. That is why a fixed cut can fall between "20" and "26", as it did on this page.
*Why not the others:* A, B and C: one token per digit, so four digits are four tokens.

**3. B.** Taught in 'Messages, roles and the context window'. Models use the start and the end of a long prompt better than the middle, after the 2023 paper *Lost in the Middle*. It is one more reason to send a few small chunks rather than many long pages.
*Why not the others:* A: our server refuses a prompt that is too long, it cuts nothing. C: layers do not forget a question. D: stopping at `max_tokens` is a cut answer, a different thing.

**4. C.** Taught in 'Search by meaning in NumPy'. Embedding the question took about 48 ms, searching 19 pages about 0.1 ms: the model costs 500 times more than the search. With 108 chunks instead of 19 pages the search stays far below a millisecond; the question is still embedded once.
*Why not the others:* A: the product is the fast part. B: sorting 19 numbers costs almost nothing. D: the vectors are loaded once, and kept in memory or in the cache.

**5. D.** Taught in 'Embeddings: meaning as numbers'. Qwen3-Embedding-0.6B gives every text, a word or a whole page, a vector of 1,024 numbers. A page of many topics must squeeze all of them into the same 1,024 numbers as one sentence, which is one reason to cut pages into chunks.
*Why not the others:* A: the token vectors are pooled into one vector (the last token's). B: the instruction changes the numbers, not the length. C: the length is fixed by the model.

**6. B.** Taught in 'What RAG is, and the simplest one'. `parse_meta()` reads the line into a dictionary such as {"Audience": "everyone", "Owner": "Customer support", "Last updated": "2026-03-02"}, kept in `Page.meta`. This iteration copies it into every chunk of the page.
*Why not the others:* A: it is kept, as metadata. C: pages are sorted by file name. D: the system message is the same fixed text in every mode.

**7. C.** Taught in 'How to read a paper'. An ablation takes one part out, changes nothing else, and measures again; the difference is what that part was worth. This page does one: the same chunks by sections, searched with and without the heading path in front, gave the right page first 30 and 27 times of 30.
*Why not the others:* A: repeated runs give error bars, not the worth of a part. B: that is a comparison with a baseline or with other work. D: training on less data saves time and measures something else.

**8. B.** Taught in 'Prompting techniques'. A delimiter is a marker that shows where a piece of text starts and ends; the tags also name the source. With chunks, the tag carries the chunk's id, such as `returns-and-refunds.md#4`.
*Why not the others:* A: the server accepts any text. C: tags add a few tokens. D: the model has no search mode.

**9. A.** Taught in 'Tokens and generation'. The space goes with the next word: the token is " data". Our chunker asks the tokenizer for the character span of every token, so a fixed chunk may start with that space; `make_chunk()` trims spaces at both ends.
*Why not the others:* B: a space before a word is part of the word's token. C: it goes forward, not back. D: nothing is thrown away; the tokenizer can rebuild the text exactly.

**10. A.** Taught in 'Search by meaning in NumPy'. Brute force does one comparison per stored vector, O(n × d) per question: twice the vectors, twice the work. Cutting 19 pages into 108 chunks makes the search about 6 times more work, still a fraction of a millisecond.
*Why not the others:* B: four times would be n squared. C: the question is one vector, but it is compared with every stored one. D: that is a search in a sorted list (a B-tree), not brute force.

### Answers: quiz after

**1. D.** The fixed cut is blind: it fell between "20" and "26". Chunk 8 keeps the fee, but its text no longer says "What a return costs" nor since when. Neither search put it in the top 5, and the model answered with the rule for broken items: "the return is free". Its metadata did keep the heading path, which is why adding it to the searched text helps.
*Why not the others:* A: 64 tokens is small, not large. B: "19.90" is whole in chunk 8. C: chunk 8 is from *Returns and refunds*.

**2. D.** chunks = ⌈(T − o) ÷ (s − o)⌉ = ⌈(1,369 − 10) ÷ 54⌉ = ⌈25.2⌉ = 26. Without overlap it is ⌈1,369 ÷ 64⌉ = 22: the overlap adds four chunks.
*Why not the others:* A: 21 rounds down the count without overlap. B: 22 is the count without overlap. C: 25 rounds 25.2 down; a leftover piece is a chunk too, so round up.

**3. A.** The window that starts at or just before a sentence began at most s − o − 1 = 53 tokens earlier, so at least o + 1 = 11 tokens of it remain. A sentence of up to 11 tokens is always whole; our fee sentence (32 tokens) and the chat row (31) are not covered, and only luck can save them.
*Why not the others:* B: a 64-token sentence fits a chunk only if a chunk starts exactly at it. C: overlap repeats only o tokens at each seam. D: sentences fall anywhere; the guarantee is about their length.

**4. B.** Many sections are short and never name their topic. The heading path "Returns and refunds > Change-of-mind returns > What a return costs" adds the words of the page and of the section to the text that is embedded, so the chunk's vector points toward questions about returns.
*Why not the others:* A: the path adds about 15 tokens, and longer chunks do not always win (512-token chunks did not). C: the model card asks for an instruction in front of questions, not headings. D: nothing is removed.

**5. A.** 811 ÷ 3,542 ≈ 0.23: under a quarter of the prompt tokens for the same 30 right answers, and 1.78 s against 2.16 s per answer (times vary by a few tenths of a second between runs). On a million questions a month that is about 2.7 billion fewer input tokens to pay for.
*Why not the others:* B: whole pages got no more right answers. C: these chunks lost none; the 64-token chunks did. D: the model reads, and we pay for, every token of the prompt.

**6. C.** Neighbours share 10 tokens, and small chunks get small, tied keyword scores, so a pair of near-copies often comes back together. For the boleto question, chunks 1 and 2, and 5 and 6, of *Cancelling an order* took four places, and the chunk with the answer was left out.
*Why not the others:* A: overlap removes nothing. B: every chunk still has at most 64 tokens. D: keyword search reads any text; a cut word only loses that word.

**7. D.** The chunk's `meta` is a copy of the page's facts line, so every chunk of the managers' page carries `Audience: managers`. A filter on that field keeps them out of a customer's results, which 'Search that respects permissions' builds.
*Why not the others:* A and B: the position and the size say nothing about who may read it. C: the words cannot be trusted to say it, and a filter on fields is exact.

**8. B.** The table was cut after the word "Chat": the hours went into a chunk that starts "in the app and on the website", with no header and no word "chat". No search returned it; the model read the phone's row (9:00 to 18:00) and used it. The structure-aware chunk of *Channels* holds the heading, the header and all rows, and was found.
*Why not the others:* A: the right chunk never reached the model, a retrieval failure. C: the handbook gives one time for the chat. D: *Support hours and channels* is for everyone.

**9. B.** The rules of the handbook are about 30 tokens long plus a heading, and a 64-token window cuts many of them. Search by meaning put the answer in the top 5 only 21 times, keyword search 23; the model got 21 right, and once invented "20% of the item's price" for an extended warranty that costs 18%.
*Why not the others:* A: small chunks are fast to embed. C: there is no such lower limit. D: the chunk size and the vector's dimension have nothing to do with each other.

**10. C.** `pack()` tries blank lines first, then line ends, then token windows for a single line that is too long, and joins neighbouring parts while they fit. `section_chunks()` keeps the heading out of the packing and glues it to the first piece, so a heading never stands alone.
*Why not the others:* A: that is the blind cut that structure-aware chunking avoids. B: pieces follow the text's seams, not equal sizes. D: the cap is a hard limit; only sections under it stay whole.

### Answers: interview questions

#### 1. How do you split documents into chunks, and how do you choose the chunk size?

**Why chunk:** an embedding squeezes any text into one vector, so a long document's vector is a blur of its topics; the prompt pays for every token; and documents can exceed the embedding model's input limit and the context window.

**The strategies:**

- **Fixed-size** by tokens (better than characters: the limits and the price are in tokens): simple, uniform cost, but blind cuts through sentences, tables and rules. Add **overlap**, typically 10 to 20% of the size: a stretch of up to overlap + 1 tokens is always whole somewhere; longer ones only by luck.
- **Structure-aware**: cut at the document's seams (headings in Markdown or in HTML, the language of web pages; sections of a PDF; functions in code), with a **size cap**; split long sections **recursively**: blank lines, then lines, then sentences, then tokens; keep a table with its header and a heading with its text.
- **Semantic**: embed sentences and cut where the meaning shifts. More compute; worth trying on long texts without structure.
- **Around the chunks:** keep **metadata** (document, title, heading path, position, audience, date, version) and put the heading path, or a short context, in front of the text that is embedded.

**Choosing the size: measure.** Build a set of questions with the right document and the answer; measure retrieval at the chunk level (is a chunk with the answer in the top k: our answer@5), next to tokens@k, then the final answers. Read the misses. The trade-off: small chunks are precise and cheap but lose context and split rules; large ones keep context but blur the vector, cost prompt tokens and bring fewer distinct places.

**Our numbers, on Orbit's handbook (30 questions):** fixed 64 tokens put the answer in the top 5 only 21 times with search by meaning; 512 tokens 30 times at 2,038 tokens; sections with a cap of 256 and the heading path 30 times at 654 tokens, with the right page first every time. Qwen3-8B: 30 of 30 at 811 prompt tokens, the same as five whole pages at 3,542. Keyword search preferred longer chunks: the search and the chunking are chosen together. A starting point, then: structure-aware, a cap of a few hundred tokens, the heading path in front, measured on your own questions.

#### 2. A chunk was cut in the middle of a rule, and the answer is lost. How do you notice, and what do you do?

- **Notice:** measure retrieval at the chunk level, not only "was the right document found". A chunk of the right page without the answer is a miss. Count how many answer sentences lie whole in some chunk (we had 21 of 30 for 64-token chunks), and read the chunks of every miss: ours showed the cut "Since 1 March 20 | 26, a change-of-mind return costs R$ 19.90", and a table row cut after "Chat".
- **Repair, cheapest first:**
  1. **Cut at the structure:** headings, paragraphs, table rows; keep a table with its header. On our handbook this alone brought answer@5 from 21 to 30.
  2. **Add the heading path** (or a page summary, contextual retrieval) to the searched text, so a short chunk still names its topic: page@1 from 27 to 30.
  3. **Overlap**, sized to the length of the rules: 15% saved all sentences from 128 tokens on, but not at 64.
  4. **Larger chunks, or small-to-big:** search small chunks, then send the chunk with its neighbours or its whole section to the model (the `position` in the metadata makes this possible). 'Smarter chunks' builds it.
- **Check the generation side too:** a wrong chunk can make the model answer from a look-alike rule ("the return is free", the rule for broken items) or invent ("20%" for 18%). 'Grounded answers and citations' makes the model say "I do not know" instead.

#### 3. Write a chunker with overlap.

```python
def chunk_tokens(tokens: list, size: int, overlap: int = 0) -> list[list]:
    """Windows of `size` tokens; each starts `size - overlap` tokens after the previous one."""
    if size <= 0:
        raise ValueError("size must be at least 1")
    if not 0 <= overlap < size:
        raise ValueError("overlap must be at least 0 and smaller than size")
    step = size - overlap
    chunks = []
    for start in range(0, len(tokens), step):
        chunks.append(tokens[start : start + size])
        if start + size >= len(tokens):
            break  # this window reached the end: the next one would only repeat its tail
    return chunks


assert chunk_tokens(list(range(10)), 4, 1) == [[0, 1, 2, 3], [3, 4, 5, 6], [6, 7, 8, 9]]
assert chunk_tokens([], 4, 1) == []
```

Points to say: `overlap < size`, or the loop never moves (step 0) or goes backwards; stop when a window reaches the end, or the last chunk is a pure repeat; the count is ⌈(T − o) ÷ (s − o)⌉. In a real system, cut **by token positions in the original text** (a tokenizer's offsets: `return_offsets_mapping=True` in the `transformers` library of Hugging Face), not by decoding token numbers back to text, so a chunk is an exact slice and a cut never breaks a character; keep metadata (document, position, start and end) with each chunk; and prefer cutting at sentence or paragraph ends near the window's edge. Ours is `token_windows()` and `fixed_size_chunks()` in `src/orbit/retrieval/chunking.py`, with tests.

#### 4. Where does chunking sit in a document pipeline, and what happens when a document changes?

- **The place:** load (with metadata: source, owner, audience, version, date) → clean and convert to text, keeping structure (headings, tables) → **chunk** → embed → write to the index (vectors with metadata) → serve. Chunking needs the structure, so cleaning must not flatten it.
- **What a chunk record holds:** a stable id (document id plus position, or a hash of the text), the document id and version, the heading path, the start and end in the document, the text, its token count, the embedding model's name, the document's audience and date. This is **chunk provenance**: every answer can be traced back to a document version.
- **When a document changes:** chunk it again, compare with the stored chunks by a hash of each chunk's text, embed only the new or changed chunks (a cache keyed by text hash, as our embedding cache does), **upsert** them (insert or update in one step), and delete the chunks of the old version that are gone, in one transaction (a group of changes that is saved all together or not at all), so a search never sees half of each. A change in one section moves the positions of fixed-size chunks after it (all of them change); sections by headings change only where the text changed, which makes updates cheaper.
- **When the chunking or the embedding model changes:** everything is re-chunked and re-embedded; build the new index next to the old one and switch when it is complete.
- **Checks:** chunk counts and size distribution per document, empty chunks, tables split from their headers, a set of questions run after every change. Our handbook: 108 chunks, median 89 tokens, none over the cap of 256. 'The knowledge pipeline' builds this as a scheduled pipeline.

<!-- nav:start -->
**Previous:** [030 · Search by meaning in NumPy](030-search-by-meaning-in-numpy.md) · **Next:** [032 · The whole RAG pipeline](032-the-whole-rag-pipeline.md) · [Phase 03: Ask the documents](README.md) · [Roadmap](../../ROADMAP.md)

**Next milestone:** *The assistant answers from the handbook and shows where it found the answer.* (The whole RAG pipeline, the next iteration)
<!-- nav:end -->
