# 036 · Drill: build a RAG from an empty file

`AI` · `Drill` · [Phase 03: Ask the documents](README.md) · 30 minutes

**Goal:** practise the take-home task that AI engineering candidates are often sent: "build a small question-answering system over these documents in a few hours, then defend it". You rebuild the heart of this phase's RAG in one file with no help from the product's code, fill its four key gaps against the clock, run it on the handbook, and compare it with the product. Then you write the README a reviewer reads first, and practise the questions a reviewer asks, with this phase's numbers as your answers.

**You will learn:** what a take-home task is and what reviewers grade in it; how to spend a few hours on one (the walking skeleton first, then the measurement, then the improvements, the README last but never skipped); the five decisions of a small RAG, each as a trade-off with a number behind it; how a from-scratch version of about 30 key lines compares with the product of this phase, and what the product's other 2,000 lines are for; what goes into a README, section by section; how a defense runs, and how to answer "why not X?", "where does it break?" and "what would you do with one more week?".

**Words you need first:**

- **RAG** (retrieval-augmented generation): find the pieces of text that hold the answer first, put them into the prompt, then let the model write the answer ('What RAG is, and the simplest one').
- **Chunk:** one piece of a handbook page, cut at its headings with a cap of 256 tokens ('Chunking'). A **token** is a small piece of text, a word or part of one, that a model reads as one unit.
- **Embedding and cosine similarity:** an embedding is a list of 1,024 numbers that Qwen3-Embedding-0.6B makes from a text; the cosine similarity of two embeddings says how close two texts are in meaning, from -1 to 1. For vectors of length 1 (**normalized** vectors) it is the dot product: multiply number by number and add up ('Embeddings: meaning as numbers', 'Search by meaning in NumPy').
- **Context budget:** the most tokens the chunks may take in the prompt. The product's setting `10/1000` means "the ten best chunks, as many as fit into 1,000 tokens" ('The whole RAG pipeline').
- **Grounded prompt:** a prompt with three rules: answer only from the given chunks, write the chunk's label in square brackets after each sentence (a **citation**), and write exactly "I do not know." when the chunks do not answer (an **abstention**) ('Grounded answers and citations').
- **pytest** is the tool that runs tests; **`gym/`** is the folder of tasks you solve yourself, each with a `task.py` that has gaps marked `# YOUR CODE` and a `test_task.py` that says when your lines are right ('Drill: two numbers that add up').

> **From Ines, product manager of the assistant:** We are hiring a second engineer for the assistant, and our take-home will be "build a small RAG over our handbook in three hours". Before we send it to anyone, I want to know that it can be done in that time, and what a good solution and a good README look like, so that we grade candidates fairly. Rebuild the core from an empty file, measure it against what we run today, and write down the questions we should ask in the interview, with the answers we would want to hear.

## How to use this page

Everything for this iteration is on this one page. Work from top to bottom, and do not look at the answers before you have answered.

| Step | What you do | Time |
|---|---|---|
| [Quiz before](#quiz-before) | Answer 10 questions about earlier iterations, then check them | 5 min |
| [Theory](#theory) | Read the ideas behind this iteration | 5 min |
| [Practice](#practice) | Plan on paper, fill four gaps against the clock, run your RAG on the handbook, start your README | 10 min |
| [Quiz after](#quiz-after) | Answer 10 questions about what you did, then check them | 5 min |
| [Interview questions](#interview-questions) | Defend your solution out loud, then compare with the model answers | 5 min |
| [Finish](#finish) | Write down your scores and what you measured, and save your work | 2 min |
| [Answers](#answers) | All the answers, at the end of the page | |

## Quiz before

All 10 questions come back to what earlier iterations taught. Seven come from this phase, whose parts you are about to rebuild: chunking, the context budget, the grounded prompt and its citations, why RAG fails, and the move of the vectors into a database. One comes from 'Drill: two numbers that add up' (the clarifying questions that open any coding task), and two from further back: what the system message is, and what solved examples teach a model. Each one is marked *review* with the iteration it comes from. Write your answer on the **Your answer** line under each question, or run `uv run python scripts/quiz.py 036` to answer by clicking. Answer all 10 first, and only then check them in [Answers: quiz before](#answers-quiz-before) at the end of this page.

A few words used below: a **chunk** is one piece of a handbook page; a **token** is a small piece of text that a model reads as one unit; a **prompt** is everything the model reads before it answers; a **label** is the readable name of a chunk in the prompt, such as `returns-and-refunds § What a return costs` (§ is the section sign, read "section").

**1.** *(review: 'Chunking')* Fixed-size chunks of 64 tokens were tried with an **overlap** (the last tokens of one chunk repeated at the start of the next). The product's chunks, cut at the headings, use no overlap at all. Why do they not need it?

- A. Because the embedding model reads overlapping text twice
- B. Because overlap is only useful for keyword search
- C. Because their cuts fall where the author put a heading, between two topics, so no sentence is cut in two; overlap is a repair for cuts that fall at a fixed count, often inside a sentence
- D. Because overlap would make the chunks bigger than 256 tokens

**Your answer:**

**2.** *(review: 'The whole RAG pipeline')* `fit_budget()` counts each chunk with its tags and labels (and 2 tokens for the blank line after it), not only its text. On the handbook, the labels added from 24 to 46 tokens to each chunk (median 34). What happens if a pipeline counts the text only?

- A. The prompt comes out bigger than the budget: with six kept chunks, about 200 tokens more than planned, and the labels of all 108 chunks add up to 3,661 tokens
- B. Nothing: labels are free, because the model server removes them
- C. The search gets worse, because labels change the embeddings
- D. Fewer chunks are kept, because labels are counted twice

**Your answer:**

**3.** *(review: 'Grounded answers and citations')* The citation checker finds citations with the regular expression (a small language for text patterns) `\[([^\[\]]+)\](?!\()`. What is the last part, `(?!\()` ("not followed by an opening round bracket"), for?

- A. It makes the search ignore upper and lower case
- B. It allows two citations side by side, `[a][b]`
- C. It stops at the first citation of an answer
- D. It skips Markdown links such as `[Orbit Stars](orbit-stars.md)`: the handbook links its pages that way, and the model once copied such a link into an answer, which is not a citation

**Your answer:**

**4.** *(review: 'Grounded answers and citations')* A long section is cut into several chunks with the same heading, so four of the 108 labels are shared. What does `label_chunks()` do when two such chunks meet in one prompt?

- A. It drops the second chunk from the prompt
- B. It gives both chunks the same label, and the checker accepts either
- C. It numbers every chunk of the prompt from 1 to 10 instead of naming them
- D. It adds "(part 2)" to the label of the later chunk in page order, so that every citation still points to exactly one chunk

**Your answer:**

**5.** *(review: 'Grounded answers and citations')* In the structured variant, the answer is a JSON object (a text format for data) whose field `citations` comes **before** the field `answer`. Why this order?

- A. JSON requires the fields in alphabetical order
- B. The server can only enforce the first field
- C. So that the model picks its evidence first and then writes an answer from it, as a student underlines the sentence in the textbook before answering
- D. So that the answer can be cut off when it is too long

**Your answer:**

**6.** *(review: 'Why RAG fails')* The lab of 'Why RAG fails' was run three times; the 60 answers of the plain prompt were the same, word for word, every time. Why does that matter for comparing its settings?

- A. It proves that the answers are right
- B. It shows that the server cached the answers
- C. With temperature 0 (greedy decoding: always the most likely next token), the same prompt gives the same answer, so every difference between two settings comes from the settings, not from chance
- D. It means the model ignored the chunks

**Your answer:**

**7.** *(review: 'Keep the vectors in a database')* Before the vectors moved from the file into PostgreSQL, the command `compare` searched both stores for the 30 handbook questions, and the top 10 chunks were the same, in the same order, for all 30. Why run this check?

- A. To measure which store is faster
- B. A part that is swapped must not change the answers: the same top 10 in both stores shows that the new store gives the pipeline the same chunks, and the file stays as the reference to check against
- C. To fill the database with the file's vectors
- D. Because PostgreSQL cannot search vectors without a copy in a file

**Your answer:**

**8.** *(review: 'Drill: two numbers that add up')* Which of these is a good **clarifying question** (a question about the task, asked before solving it, whose answer changes the solution)?

- A. "If two pairs add up to the target, may I return either one?"
- B. "Are there any constraints?"
- C. "Can I use Python?"
- D. "Is this question hard?"

**Your answer:**

**9.** *(review: 'Messages, roles and the context window')* The grounded prompt puts its three rules in the **system message** (the first message of a chat, written by the app) and the handbook pieces and the question in the user message. What did that page say about how a model treats the system message?

- A. It learned in training to treat the system message as the boss and the user message as the request: a strong habit, not a wall, so a clever text in the user message can still talk it out of its rules
- B. The server refuses any user message that contradicts the system message
- C. The system message is never counted in the prompt's tokens
- D. The model reads only the system message when the user message is long

**Your answer:**

**10.** *(review: 'Prompting techniques')* The grounded prompt shows one example citation in its rule 2, `[returns-and-refunds § What a return costs]`, instead of describing the form in words. What did 'Prompting techniques' say solved examples teach better than instructions?

- A. Facts the model does not know
- B. The exact format, the length, the style, and how to treat a borderline case
- C. Nothing: examples only make the prompt longer
- D. How to search the handbook

**Your answer:**

**Done?** Check yourself in [Answers: quiz before](#answers-quiz-before), then come back and read the theory.

## Theory

What a take-home task is, how to spend its hours, the five decisions of a small RAG with the number behind each, what a version written from scratch measured against the product, the README, and the defense. Every new word is explained the first time it appears. The numbers about the from-scratch version come from the file of this drill, [`gym/036-drill-build-a-rag-from-an-empty-file/task.py`](../../gym/036-drill-build-a-rag-from-an-empty-file/task.py) with its gaps filled, run on our server with Qwen3-8B and Qwen3-Embedding-0.6B on one Tesla V100 graphics card; the others come from the pages of this phase, each named where it is used.

### 1. The take-home task, and what is graded

A **take-home task** (also called a take-home assignment) is a piece of work that a company sends a candidate to do at home, in a few hours, instead of or before a live coding round. For AI engineers a common one is "build a small RAG (or a small agent) over these documents". You send back code and a **README**, the text file at the top of a project that a reader opens first. Then comes the **defense**: a meeting, often 45 to 60 minutes, in which you walk an engineer through your work and they ask why you did what you did. **Defending a design** means explaining each decision, what you gave up for it, and how you know it was right.

It is like a driving test with two parts. In the first, you drive alone: the car must move, stop and park (the code must run). In the second, the examiner asks "why did you slow down there?" (the defense). Many candidates pass the first part and fail the second, because they chose things without knowing why.

What reviewers look at, roughly in the order they look:

1. **Does it run?** From the README's commands, on their machine, in five minutes. A solution that does not run is often not read further.
2. **Does it answer the task?** All of it, with nothing big added that nobody asked for.
3. **Is it measured?** A small test set with known answers and a number, rather than "it seems to work". On this phase, 42 handbook questions with an automatic check.
4. **Are the decisions explained?** Every choice with its alternative and its reason.
5. **Is the code readable and tested?** Small functions, names that say what they hold, a few tests.
6. **Does the author know its limits?** What breaks, what was not tested, what would come next.

The time is limited on purpose, a **time box**: a fixed amount of time for a piece of work, after which you stop and deliver what you have. A reviewer would rather see a small system that works, is measured and knows its limits, than a large one that half works. Cutting a feature on purpose and saying so in the README is a **scope cut**, and it shows judgment.

### 2. How to spend the hours: a walking skeleton first

A **walking skeleton** is the thinnest version of the whole system that runs from start to end: every stage exists, each in its simplest form. For a RAG: load the documents, cut them into chunks, embed them, find the closest chunks for a question, put them into a prompt, get an answer. Nothing clever yet. The idea is old in software (the term is Alistair Cockburn's): get the whole chain working first, because a perfect chunker is worth nothing if the model call at the end does not work, and you find that out only when the chain is complete.

A plan for a three-hour take-home, the order this page recommends:

| Minutes | What | Why in this order |
|---|---|---|
| 15 | Read the task twice; write down the questions you would ask, and the answers you assume | A wrong guess about the task costs more than any bug |
| 45 | The walking skeleton, with the simplest choices: chunks by headings, brute-force search, top 5, a plain prompt | Every later hour builds on a chain that runs |
| 30 | A small test set (20 to 40 questions with known answers, some that the documents do not answer) and a script that scores it | From here on, every change is measured, not guessed |
| 45 | Improve the weakest part, as the scores and the failures say: a context budget, a grounded prompt, the chunk size | You improve what is measured to be weak |
| 30 | The README, a few tests, a final run from a fresh copy | The reviewer reads this first |
| 15 | Spare time | Something always takes longer |

The order matters more than the minutes. The most common failure of a take-home is a beautiful first stage and no end: an elaborate chunker, and no answer at the end of the third hour.

### 3. The heart of a RAG: five decisions, each with a number

The RAG of this phase is a chain of about 30 key lines, if the plumbing (reading files, calling the model, printing) is written once and left aside. The drill's file has exactly that: the plumbing is given, and four gaps hold the heart. Each gap is a decision you must be able to defend. A **trade-off** is what you give up to get what you chose: a faster search that is less exact, a bigger prompt that costs more. Interviewers want to hear the trade-off and a number, not "I read that it is best practice".

| Decision | The drill's choice | What it gives up | The number that defends it |
|---|---|---|---|
| **1. How to cut the pages** | Sections by heading (the pages are Markdown, plain text in which a line starting with `#` is a heading), at most 256 tokens; a longer section is cut at blank lines | Uneven chunk sizes (32 to 249 tokens in the drill) | 'Chunking': with the 5 best chunks, sections gave 30 of 30 right answers at 811 prompt tokens; fixed 64-token chunks 21 of 30 (one cut fell inside the price row of the extended warranty, and the model invented "20%" for a price of 18%) |
| **2. How to search** | Brute force: the question's vector against every chunk's, normalized, so one matrix product (one dot product per row of the table of vectors) gives every cosine | Slower than an approximate index at millions of chunks | 'Search by meaning in NumPy': 0.1 ms over the handbook, 91 ms over a million vectors; 'Keep the vectors in a database': the database took 1.6 ms per search, for filters and updates the drill does not need |
| **3. Which embedding model** | Qwen3-Embedding-0.6B, the same for chunks and questions, with the model card's instruction in front of questions | 1.2 GB to load, about 12 s at every start | This page: with a fake embedder that counts shared words, 24 of 30 right; with the real model, 30 of 30 |
| **4. How much text goes in** | The 10 best chunks, as many as fit into 1,000 tokens, labels counted | More tokens per answer than 2 chunks need | 'The whole RAG pipeline': 1 chunk 28 of 30, 300 tokens 28 of 30, 1,000 tokens 30 of 30; the deepest answer needed 448 tokens |
| **5. The prompt** | Grounded: only the chunks, a `[page § section]` label after each sentence, "I do not know." otherwise | 83 more prompt tokens and longer answers | 'Grounded answers and citations': it declined 12 of 12 unanswerable questions, against 9 of 12 for the plain prompt, with 30 of 30 still right |

Each of the four gaps of the drill is one of these decisions in code:

- **Gap 1, `split_by_headings()`:** walk down the lines; a heading line closes the section being collected and opens a new one. Worked example: the text `# A`, `x`, `## B`, `y` gives two sections, ("A", "# A\nx") and ("B", "## B\ny"). The given `cap_section()` then cuts any section over 256 tokens. A heading with nothing under it (such as "## Change-of-mind returns" right above "### The time limit") becomes a section of one line, which the given `chunk_page()` skips: its words still reach the search, because every chunk is embedded with its page title and heading in front.
- **Gap 2, `normalize()` and `top_k()`:** divide each vector by its length, so that a dot product is a cosine. In symbols, for a vector v = (v₁, ..., vₙ):

  > v normalized = v ÷ |v|, where |v| = √(v₁² + v₂² + ... + vₙ²)

  Read it as "v divided by its length, where the length is the square root of the sum of its numbers squared". Worked example: (3, 4) has length √(9 + 16) = √25 = 5, so it becomes (0.6, 0.8), of length 1. A row of zeros has length 0 and no direction; dividing by 0 is not allowed, so it stays zeros. Then `scores = vectors @ query` gives one cosine per chunk, and the k biggest are the answer. A detail interviewers probe: if you forget to normalize the **question**, the order of the results does not change, because every score is divided by the same number (the question's length); but the scores are no longer cosines, so a score of one question cannot be compared with a score of another.
- **Gap 3, `fit_budget()`:** keep chunk i if used + cost(i) ≤ budget, then used = used + cost(i). Read it as "keep the chunk if the tokens kept so far plus its cost are at most the budget, and then add its cost". Worked example: costs 208, 320 and 150 with a budget of 500: 208 fits (used 208); 208 + 320 = 528 does not, skip; 208 + 150 = 358 fits. Kept: the first and the third, 358 tokens.
- **Gap 4, `SYSTEM` and `build_messages()`:** the three rules, then the labelled chunks and the question last. Each chunk goes into the prompt as `<chunk label="returns-and-refunds § What a return costs">`, its text, `</chunk>`.

Everything else in the file is given: `load_pages()` reads the 19 pages (it leaves out the index page, which names every topic and holds no rule), `count_tokens()` counts words and punctuation marks as a rough stand-in for the model's tokenizer, a `FakeEmbedder` for the tests, the `RealEmbedder` with Qwen3-Embedding-0.6B, `ask_model()` (one request to the model server over HTTP, the language of the web, at temperature 0), and the commands `ask` and `eval`. The file imports nothing from the product to answer a question; only `eval` borrows the product's question set and its grader, so that the two scores can be compared.

### 4. What we measured: the drill against the product

We filled the gaps, then ran the drill's `eval` four times and the product's `eval --prompts grounded` twice, the same afternoon, with the same model server on the same graphics card. Every question of `evals/handbook_questions.json`: 30 that the handbook answers and 12 it does not. The answers were the same, word for word, in every run of each (temperature 0); the times are medians over the 30 answerable questions, then over the runs.

| | From scratch (this drill) | The product (`pipeline.py`) |
|---|---|---|
| Chunks | 106 | 108 |
| Right answers (of 30) | 30 | 30 |
| Correct abstentions (of 12) | 12 | 12 |
| Answers that cite a label that was not given (of 42) | 0 | 0 |
| Prompt tokens (median) | 1,080 | 1,103 |
| Time per answer (median) | 1.77 to 1.78 s | 1.77 to 1.78 s |
| Search (embed the question + find the top 10) | 41 ms | 43 to 55 ms + 0.14 ms |
| Building the index, no cache | 13.4 s (12.2 s loading the model, 1.2 s embedding) | 13.7 s in 'The whole RAG pipeline' (12.2 s loading) |
| Lines of Python | about 540, of which about 265 are code (the rest are comments and docstrings) | 2,539 in the eight files the pipeline uses |

The two give the same quality on these 42 questions, at the same speed. ('Grounded answers and citations' measured 2.02 s per answer for the product on another day. Timings move with the load of a shared server, which is why the two were timed on the same server, the same afternoon.) The chunks differ a little, 106 against 108, because the drill counts tokens roughly and cuts long sections in its own way.

**What are the product's other 2,000 lines for, then?** Not for quality on these questions. They are for running it every day:

| The product has | What it protects against | The drill |
|---|---|---|
| An index card with a fingerprint of the handbook ('The whole RAG pipeline') | Answering from an old version of a page without anyone noticing | Re-embeds everything at every start: 13.4 s |
| A cache of embeddings keyed by a hash of the model and the text | Paying 1.2 s (and much more on a big collection) to embed unchanged text | No cache |
| A log line per answer with every retrieved chunk | Not being able to tell a search failure from a model failure ('Why RAG fails') | Prints the chunks of one answer |
| A citation checker in every answer, a structured variant | Invented citations reaching a customer unseen | Only in `eval`, borrowed from the product |
| A store behind an interface, and PostgreSQL with filters by reader | A customer reading a managers-only page; a store that cannot change | A NumPy array in memory |
| Retries, timeouts and a fallback in `ModelClient` | A busy or crashed model server | One request; an error stops it |
| About a hundred tests in six files | A change that silently breaks a part | 16 tests |

That table is the honest answer to "is your take-home production-ready?": the core is right and measured; what is missing is listed, with the reason each part matters.

**Two findings worth a line in a README.**

- **The embedding model is worth 6 answers of 30 here.** We ran the drill's `eval` with `--fake`, the word-counting embedder of the tests: 24 of 30 right and 11 of 12 abstentions, and one answer cited a label that was not in its prompt, against 30, 12 and none with Qwen3-Embedding-0.6B. Taking one part out to see what it was worth is an **ablation** ('How to read a paper'), and a fake part makes a cheap one.
- **The rough token count is close on average, not per chunk.** Over all 106 labelled chunks, `count_tokens()` said 13,885 tokens and Qwen3's tokenizer 13,525, only 2.6% fewer. But for single chunks the ratio went from 0.82 to 1.19, and two chunks that are under 256 by the rough count have more than 256 real tokens (the biggest 301). The budget is a little loose in both directions. That is a **known limit**: something you know does not work perfectly, and say so. The fix is to count with the model's tokenizer (0.35 s to load in 'The whole RAG pipeline'). The command that measured it (it needs your gap 1 filled, and no graphics card):

```bash
uv run python -c '
import sys; sys.path.insert(0, "gym/036-drill-build-a-rag-from-an-empty-file")
import task
from transformers import AutoTokenizer
tok = AutoTokenizer.from_pretrained(task.Path.home() / "models" / "Qwen3-8B")
chunks = task.chunk_pages(task.load_pages())
rough = [task.count_tokens(task.format_chunk(c)) for c in chunks]
real = [len(tok(task.format_chunk(c))["input_ids"]) for c in chunks]
ratios = [b / a for a, b in zip(rough, real)]
print(sum(rough), sum(real), round(min(ratios), 2), round(max(ratios), 2))
print(max(len(tok(c.text)["input_ids"]) for c in chunks), sum(len(tok(c.text)["input_ids"]) > 256 for c in chunks))'
```

It printed `13885 13525 0.82 1.19`, then `301 2` (the biggest chunk in real tokens, and how many are over 256).

And the time the owner's version takes to answer: **13.4 s to start** (load the model, chunk, embed: medians of four runs 13.36 to 13.52 s), then **1.8 s per question**, 1.72 s of it the model writing. The first question after a start took 5.8 s in our `ask` run, because `ask` sends no warm-up question first.

### 5. The README: what a reviewer reads first

A README for a take-home has one job: let a stranger run your work in five minutes, and see in five more what you decided and how you know it works. The template for it is [`interview/take-home-readme-template.md`](../../interview/take-home-readme-template.md). Its sections, in order:

| Section | What it must say | A line from the drill |
|---|---|---|
| **What I built** | Two or three sentences and the one number | "Answers questions about a 19-page handbook only from its sections, with a citation after each sentence: 30 of 30 right, 12 of 12 unanswerable questions declined." |
| **How to run it** | The exact commands, in order, with the hardware and the time each takes | `uv run pytest ...` (1 s), the model server, `task.py ask "..."` |
| **How it works** | The stages, one line each; which run once and which for every question | Index once (13.4 s), then embed, search, budget, prompt, model per question |
| **Design choices and trade-offs** | One row per decision: chosen, instead of, why, the number | The table of theory part 3 |
| **What I measured** | The test set, the metric, the command, the result, a baseline | 42 questions; 30/30 and 12/12; without any handbook text, 6 of 30 passed the check, by luck ('What RAG is, and the simplest one') |
| **Known limits** | What breaks, and when | The rough token count; one search for a question that needs two pages; no filter by reader; 30 easy questions |
| **What I would do next** | Three to five steps, most important first, each with its reason | Part 6 |
| **Time spent** | Roughly how the hours went | |

Five rules for it: **numbers, not adjectives** ("1.8 s per answer", not "fast"); **every choice with its alternative**; **say what does not work** (limits you name look like judgment, limits the reviewer finds look like a miss); **short** (one page); **it runs** (every command copied from your terminal, on a fresh copy, the day you send it).

A **baseline** (the simplest thing that works, which every better idea must beat, as in 'The first prediction') makes a number mean something: "30 of 30" says little alone; "30 of 30, where the model without the handbook passed the check on 6 of 30 by lucky guesses, and the whole handbook in the prompt got 29 of 30 at 12,108 tokens" says what your work added.

### 6. The defense: how it runs, and how to answer

A defense usually goes like this: you walk through the solution (about five minutes, code open), then the reviewer digs into a few decisions, then asks you to change something or imagine it at a larger size, and ends with "what would you do with more time?". The questions come in a few families, and each family has an answer pattern:

| Family | Example | A good answer has |
|---|---|---|
| **Why this, not that?** | "Why chunks by heading and not fixed size?" | The decision, the alternative, the number that decided, and when you would choose the other |
| **How do you know?** | "How do you know it works?" | The test set (size, how it was written, unanswerable questions in it), the metric, its weakness, the result |
| **Where does it break?** | "Show me a question it gets wrong." | A real failure you found, which pile it belongs to (search or model), and its fix |
| **Bigger** | "100 times the documents? 1,000 questions a second?" | Which stage breaks first, by your own timings, and what replaces it |
| **More time** | "What would you do with one more week?" | A short list in order, each step tied to a measured failure and with how you would measure the fix |

**The four-part answer.** For any "why" question: say the **decision**, the **alternative** you considered, the **evidence** (a number from your run), and the **limit** (when the decision would be wrong). For "why brute-force search?": "Brute force over normalized vectors in NumPy. The alternative was a vector database or an approximate index. Over 106 chunks a search takes 0.1 ms, and the model takes 1.7 s, so the search is not where the time goes. It stops being right at about a million chunks (91 ms a search), or when I need to filter by reader, which is what moved Orbit's product into PostgreSQL."

**"What would you do with one more week?"** The weak answer is a wish list ("add an agent, fine-tune, use a vector database"). The strong one starts from what was measured. This phase measured where the system fails once the questions get hard: on 20 questions written to hit the handbook's traps ('Why RAG fails'), the pipeline with the plain prompt answered 12 right (13 with the grounded prompt); 6 of the 8 failures were the model choosing a look-alike rule that was in its prompt, and 2 were the right chunk not reaching the prompt. So, in order: (1) a harder test set first, because 42 easy questions cannot tell two versions apart, (2) the generation failures: a prompt that reasons before it decides, dates checked in code, (3) the search failures: a second model that re-orders the candidates (a reranker) and keyword search added to meaning search, (4) a filter by reader, so that no customer sees a managers-only page, (5) the operational parts of the table in part 4. Each step with the number you expect to move.

**What not to say.** "I followed best practice" (whose? measured how?); "it is accurate" (on what?); "I didn't have time to test" (then say what you would test, and how). And never defend a choice you did not make on purpose: "I took the defaults of the library, and here is how I would check them" is a fine answer.

### Key terms

| Term | Meaning |
|---|---|
| **Take-home task** | A piece of work a company sends a candidate to do at home in a few hours, followed by a meeting about it; also called a take-home assignment |
| **Defense (of a design)** | Explaining each decision of your work, what you gave up for it and how you know it was right, while an engineer asks questions |
| **README** | The text file at the top of a project that a reader opens first: what it is, how to run it, what was decided and measured |
| **Time box** | A fixed amount of time for a piece of work, after which you stop and deliver what you have |
| **Scope cut** | A feature left out on purpose to fit the time, and said so |
| **Walking skeleton** | The thinnest version of the whole system that runs from start to end, every stage in its simplest form |
| **Trade-off** | What you give up to get what you chose, such as more prompt tokens for fewer wrong answers |
| **Known limit** | A weakness you know about and write down, with when it matters |
| **The four-part answer** | Decision, alternative, evidence (a number), limit: a way to answer any "why" question |

### Common mistakes

- Polishing the first stage for two hours and never reaching an answer. Build the walking skeleton first.
- No test set. "It seems to work on the questions I tried" is not a measurement; 20 to 40 questions with known answers, some unanswerable, take half an hour.
- Testing only questions the documents answer. The plain prompt answered every one of this phase's 30 right and still invented answers to 3 of 12 unanswerable questions.
- Adjectives in the README: "fast", "accurate", "robust". Give the number and the command.
- A README whose commands were never run on a fresh copy. The first thing a reviewer does is run them.
- Defending a choice with "it is best practice". Give the alternative and your number.
- Reaching for a vector database for 100 chunks. Our search took 0.1 ms in NumPy; the database took 1.6 ms and is worth it for filters, updates and size, not speed.
- Hiding the limits. Name them first: the rough token counter, one search for a two-page question, no filter by reader.
- Answering "what would you do with more time?" with a wish list. Tie each step to a failure you measured.
- Normalizing the chunks but comparing raw scores across questions when the question was not normalized: the order is right, the numbers are not cosines.

### Read more

- Patrick Lewis and others, [*Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks*](https://arxiv.org/abs/2005.11401) (2020), the paper of this phase. Its first figure is the chain you rebuilt: a retriever over an index of documents, and a generator.
- Yunfan Gao and others, [*Retrieval-Augmented Generation for Large Language Models: A Survey*](https://arxiv.org/abs/2312.10997) (2023): the "naive RAG" of this drill, and the improvements a "one more week" list can draw from.
- Hamel Husain, [*Your AI Product Needs Evals*](https://hamel.dev/blog/posts/evals/) (2024): why a small set of test questions and reading the failures come before any improvement.
- [*Make a README*](https://www.makeareadme.com/) and GitHub's [*About READMEs*](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/about-readmes): what a README holds and why it comes first.
- The [*Walking Skeleton*](https://wiki.c2.com/?WalkingSkeleton) page of the original wiki: the idea of a thin system that runs from end to end before any part is polished.

## Practice

Everything runs in one or two **terminals** (text windows where you type commands), in the project folder: `cd ~/orbit`. Steps 1, 2 and 4 need no graphics card; step 3 needs the model server on GPU 0 (the first graphics card).

This is a drill: you write the key lines yourself, against the clock. The task is [`gym/036-drill-build-a-rag-from-an-empty-file/task.py`](../../gym/036-drill-build-a-rag-from-an-empty-file/task.py), with four gaps marked `# YOUR CODE`, and its tests are in [`test_task.py`](../../gym/036-drill-build-a-rag-from-an-empty-file/test_task.py) next to it. The solution is in [Answers: practice](#answers-practice); try for the full time before you look.

### 1. The plan on paper (1 min)

Before any code, write the five decisions of [theory part 3](#3-the-heart-of-a-rag-five-decisions-each-with-a-number) from memory, one line each: what you chose and the one number behind it. Say the walking skeleton out loud in one breath: "load the pages, cut at the headings, embed the chunks, normalize; for a question: embed, top 10 by cosine, keep what fits into 1,000 tokens, grounded prompt with labels, model at temperature 0". This is the first minute of a defense.

### 2. Fill the four gaps, against the clock (5 min)

Open `task.py` and read its first lines: what the file does, and the words it uses. Set a timer for five minutes. The gaps, each with its hint in the file:

1. `split_by_headings()`: cut a page into (heading, section) pairs at every heading line (about 9 lines).
2. `normalize()` and `top_k()`: length 1 for every row, then one matrix product and the k biggest scores (2 + 3 lines). A **matrix product** `vectors @ query` gives one dot product per row of `vectors`.
3. `fit_budget()`: keep the best chunks that fit into the budget, skip the others and go on (about 6 lines).
4. `SYSTEM` and `build_messages()`: the three rules of the grounded prompt, then the labelled chunks before the question (a few lines of text + 3 lines).

Run the tests (pytest prints a dot for each test that passes and an `F` for each that fails):

```bash
uv run pytest gym/036-drill-build-a-rag-from-an-empty-file
```

Before you write anything: `15 failed, 1 passed` (the one that passes checks that the budget is never exceeded, which an empty list never is). When all your lines are right: `16 passed`. The tests compare `normalize()` and `top_k()` with scikit-learn (a well-known machine learning library, here only the reference), check the budget on 200 random cases, and run the whole chain on the real handbook with a fake embedder that counts shared words, so they need no graphics card.

### 3. Run your RAG on the handbook (3 min)

In a second terminal, start the model server and wait for `Application startup complete.` (about 20 seconds; **uvicorn** runs it at door number 8000, the **port**):

```bash
CUDA_VISIBLE_DEVICES=0 uv run uvicorn orbit.serving.llm_server:app --port 8000
```

(`CUDA_VISIBLE_DEVICES=0`: use only GPU 0.) In the first terminal, ask one question with your file:

```bash
CUDA_VISIBLE_DEVICES=0 uv run python gym/036-drill-build-a-rag-from-an-empty-file/task.py ask "How much does it cost to send back an item I no longer want?"
```

What we got (our runs used another graphics card and port of the same server; the progress bar of the model loading is left out):

```
106 chunks; load embedder 12.15 s  chunk 0.00 s  embed 1.23 s  total 13.38 s

Since 1 March 2026, a change-of-mind return costs R$ 19.90, taken from the refund [returns-and-refunds § What a return costs]. Before 1 March 2026, change-of-mind returns were free [returns-and-refunds § What a return costs].

Read from:
    0.644  returns-and-refunds § What a return costs
    0.638  damaged-and-wrong-items § Large items
    0.605  seller-rules § Returns, damaged items and who pays
    0.598  returns-and-refunds § How to return an item
    0.587  returns-and-refunds § Delivery fees
    0.583  returns-and-refunds § What the item must be like
  x 0.582  damaged-and-wrong-items § The time limit: 90 days
  x 0.577  returns-and-refunds § Returns and refunds
    0.572  damaged-and-wrong-items § Who pays
  x 0.560  cancellations § After the order ships

1019 prompt tokens; retrieve 43.9 ms  budget+prompt 0.4 ms  generate 5790.4 ms
```

An `x` marks a chunk that the search found and the budget left out. Notice the seventh: it did not fit, and the ninth, smaller, still did: that is gap 3 at work. The 5.8 s of generation is the first question after a start; the median over the questions is 1.7 s.

Then the whole question set, about a minute and a half:

```bash
CUDA_VISIBLE_DEVICES=0 uv run python gym/036-drill-build-a-rag-from-an-empty-file/task.py eval
```

The end of what we got (each line before it says `ok` or `BAD` and the start of the answer):

```
right 30/30   abstained 12/12   invented citations 0/42   prompt tokens 1080   time per answer 1.77 s (medians, answerable questions)
retrieve 41.3 ms  budget+prompt 0.4 ms  generate 1724.6 ms
```

The product, `uv run python -m orbit.retrieval.pipeline eval --prompts grounded` on the same server that afternoon: 30/30, 12/12, 0/42, 1,103 prompt tokens, 1.77 s. Add `--fake` before `eval` to see what the embedding model is worth: we got 24/30 and 11/12. Stop the server with Ctrl+C when you are done.

### 4. Start your README, and defend one choice out loud (1 min)

Open [`interview/take-home-readme-template.md`](../../interview/take-home-readme-template.md) and fill one row of its table "Design choices and trade-offs" with your own numbers from step 3. Then pick one decision and say the four-part answer out loud, under 30 seconds: decision, alternative, evidence, limit. The rest of the template is for the day a company sends you a real take-home.

### What you built

- **A RAG from an empty file:** split by headings with a cap, cosine top-k over normalized vectors, a context budget in tokens, the grounded prompt with labels: [`gym/036-drill-build-a-rag-from-an-empty-file/task.py`](../../gym/036-drill-build-a-rag-from-an-empty-file/task.py), checked by 16 tests.
- **A measurement against the product:** the same 30 of 30 and 12 of 12, 1,080 prompt tokens against 1,103, 1.77 s per answer for both; 13.4 s to build its index at every start.
- **A README template for take-home tasks**, with the questions a reviewer asks: [`interview/take-home-readme-template.md`](../../interview/take-home-readme-template.md).
- **An answer for Ines:** the core of the take-home is about 30 key lines and fits into three hours with room for a test set and a README; what separates a strong candidate is the measurement, the trade-offs and the limits, so the defense should ask for those.

## Quiz after

These questions are about what you built and saw. Write your answer on the **Your answer** line under each question. Answer all 10 first, and only then check them in [Answers: quiz after](#answers-quiz-after) at the end of this page.

Reminder: a **chunk** is one piece of a handbook page; **normalizing** a vector divides it by its length, so its length becomes 1; the **context budget** is the most tokens the chunks may take in the prompt; a **take-home task** is work a company sends you to do at home, followed by a **defense**, a meeting in which you explain your decisions.

**1.** In the handbook, "## Change-of-mind returns" stands right above "### The time limit". What happens to it in the drill?

- A. `split_by_headings()` makes it a section of one line, its heading, and `chunk_page()` skips sections that hold only a heading; its words still reach the search, because every chunk is embedded with its page title and heading in front
- B. It is glued to the next section, and its chunk gets two headings
- C. It becomes a chunk of its own, with one line
- D. The program stops with an error, because a section cannot be empty

**Your answer:**

**2.** In `normalize()`, why divide by `np.where(lengths == 0, 1.0, lengths)` and not by `lengths`?

- A. To make the vectors shorter than 1
- B. Because `np.linalg.norm` sometimes returns negative lengths
- C. A row of zeros has length 0, and dividing by 0 gives "not a number" (nan); dividing it by 1 leaves it a row of zeros, which has no direction and a cosine of 0 with everything
- D. To make the function faster

**Your answer:**

**3.** A candidate's `top_k()` normalizes the chunks once, when the index is built, but forgets to normalize the question. What goes wrong?

- A. The order of the results is wrong
- B. The order stays right, because every score is divided by the same number (the question's length); but the scores are no longer cosines, so scores of two questions cannot be compared, and a fixed threshold would mean nothing
- C. The program stops with an error
- D. Nothing at all: the scores stay the same

**Your answer:**

**4.** `fit_budget()` gets chunks costing 300, 500, 250 and 100 tokens, in that order, and a budget of 800. What does it keep?

- A. All four: 1,150 tokens
- B. The first, the third and the fourth: 650 tokens
- C. The first only: 300 tokens
- D. The first two: 300 + 500 = 800, which is not over the budget; after that, 250 and 100 each would pass 800

**Your answer:**

**5.** On the 42 questions, the drill got 30 of 30 and 12 of 12 at 1,080 prompt tokens and 1.77 s per answer; the product got 30 of 30 and 12 of 12 at 1,103 tokens and 1.77 s. The drill has about 540 lines, the product's pipeline 2,539. What is the right conclusion?

- A. The product's extra code is wasted, and it should be replaced by the drill
- B. The drill is better, because it uses fewer tokens
- C. On these questions the two are equally good; the product's extra code is for running it every day: a fingerprint against an old index, a cache, a log of every retrieved chunk, citation checks, a store with filters by reader, retries, about a hundred tests
- D. The question set must be broken, because two different programs cannot get the same score

**Your answer:**

**6.** With `--fake` (an embedder that counts shared words), the drill got 24 of 30 right and 11 of 12 abstentions; with Qwen3-Embedding-0.6B, 30 and 12. How do you use that in a defense?

- A. As an ablation: taking the embedding model out shows what it is worth here, 6 answers of 30, which answers "why not keyword matching?" with a number
- B. As proof that the fake embedder has a bug
- C. As a reason to use the fake embedder, because it starts in 0.01 s
- D. It is not worth mentioning: tests are not measurements

**Your answer:**

**7.** The drill's `count_tokens()` said 13,885 tokens for all labelled chunks, Qwen3's tokenizer 13,525; per chunk the ratio went from 0.82 to 1.19, and two chunks have more than 256 real tokens (the biggest 301). What belongs in the README?

- A. Nothing: 2.6% is too small to matter
- B. A known limit with these numbers: the cap and the budget are a little loose in both directions; the fix is to count with the model's own tokenizer
- C. A claim that the rough counter is more accurate than the tokenizer
- D. A note that the model cannot read chunks over 256 tokens

**Your answer:**

**8.** You have three hours for a take-home RAG. Which order of work does this page recommend?

- A. Start with the best chunker you can write, then the search, then the model; the README if there is time
- B. Read the task and write down your assumptions; build the walking skeleton (every stage, simplest form) and get one answer; build a small test set and score it; improve the weakest part by the scores; write the README and run it on a fresh copy
- C. Write the README first, then the code
- D. Build everything at once and test at the end

**Your answer:**

**9.** Building the drill's index took 13.4 s at every start: 12.2 s loading the embedding model, 1.2 s embedding 106 chunks, 0.00 s chunking. A reviewer asks how to make start-up faster. Which answer fits these numbers?

- A. Write a faster chunker
- B. Use a vector database, because its search is faster
- C. Embed the chunks in smaller batches
- D. Almost all of it is loading the model: keep one process with the model loaded (a service), and keep the vectors with a fingerprint of the documents, plus a cache of embeddings keyed by a hash of the text, so only changed chunks are embedded again; the product does the last two

**Your answer:**

**10.** "What would you do with one more week?" Which answer is the strongest?

- A. "Fine-tune the model, add an agent and move to a vector database."
- B. "Nothing: it already gets 30 of 30."
- C. "Rewrite it in a faster language."
- D. "First a harder test set, because 42 easy questions cannot tell versions apart; on 20 hard questions the pipeline got 12 right (13 with the grounded prompt), and 6 of its 8 failures were the model picking a look-alike rule it was given, so then the prompt and dates checked in code, then a reranker and keyword search for the 2 search failures, then a filter by reader; each step measured on that set"

**Your answer:**

**Done?** Check yourself in [Answers: quiz after](#answers-quiz-after).

## Interview questions

After this iteration you can answer these. Pick two, say your answer out loud in under 2 minutes, with the code open if you can, then compare with the [model answers](#answers-interview-questions) at the end of this page. Use the four-part answer: decision, alternative, evidence, limit.

A few words appear in almost every question:

- **Take-home task:** work a company sends you to do at home in a few hours; the **defense** is the meeting in which you explain it.
- **RAG** (retrieval-augmented generation): find the text that holds the answer first, put it into the prompt, then let the model write the answer.
- **Chunk:** one piece of a document, searched on its own; an **embedding** is a list of numbers that stands for its meaning.
- **Trade-off:** what you gave up to get what you chose.

### AI engineering

**1. Walk me through your take-home solution. What would you do with one more week?**

*The chain in one breath, then each stage with its choice and number, then the limits; for the week, start from what failed, not from a wish list.*

**2. You have three hours to build a small RAG over these documents. How do you spend them?**

*Think of the walking skeleton, the test set, which part to improve and how you choose it, and the README.*

**3. Why did you cut the documents this way? How did you choose the chunk size?**

*Think of what fixed-size chunks cut in two, the cap, the heading in front of each chunk, and the numbers of 'Chunking'.*

**4. How do you know your system works?**

*Think of the test set (size, how it was written, unanswerable questions), the metric and its weakness, the baseline, and what a person found that the check missed.*

**5. Why didn't you use a vector database? Why this embedding model?**

*Think of where the time of an answer goes, the size at which brute force stops being enough, what a database adds besides speed, and the ablation with the fake embedder.*

**6. Where does your system break? What are its known limits?**

*Think of the hard questions of 'Why RAG fails', the two piles, the token counter, two-page questions, and pages a customer may not see.*

**7. Now it must serve 100 times the documents and 1,000 questions a second. What changes?**

*Think stage by stage with your own timings: indexing, search, the model, and which one breaks first.*

### From the question banks

The folder [questions/](../../questions/) holds three lists of interview questions, with an estimate of how often each one is asked: **AI** (AI engineering), **DE** (data engineering) and **ML** (machine learning engineering). The number is the question's number in its list. This iteration prepares you for the questions below. Ask yourself each one. The last column says where on this page the answer is.

| Bank | Question | Where the answer is |
|---|---|---|
| AI 445 | Take-home: build a small RAG (or agent) in a few hours | [Interview question 2](#answers-interview-questions), [Theory, parts 2 and 3](#2-how-to-spend-the-hours-a-walking-skeleton-first), [Practice, steps 2 and 3](#2-fill-the-four-gaps-against-the-clock-5-min) |
| AI 446 | Defend your take-home: walk through it, explain the trade-offs, say what comes next | [Interview questions 1 and 3 to 7](#answers-interview-questions), [Theory, parts 4, 5 and 6](#6-the-defense-how-it-runs-and-how-to-answer), [the README template](../../interview/take-home-readme-template.md) |

## Finish

1. Add a row for this iteration to the [progress table](../README.md#progress), with your two quiz scores and the date, for example:

```
| 036 | [Drill: build a RAG from an empty file](phase-03-rag-basics/036-drill-build-a-rag-from-an-empty-file.md) | Drill | 7/10 | 9/10 | 2027-01-28 |
```

2. Add what you measured to the [scoreboard](../../docs/scoreboard.md), with your own numbers from step 3 of the practice (put the next free number in the first column):

```
| N | 036 · Drill: build a RAG from an empty file | RAG written from an empty file (sections by heading cap 256, Qwen3-Embedding-0.6B, cosine top 10 within 1,000 tokens, grounded prompt, Qwen3-8B) on 30 answerable and 12 unanswerable handbook questions | 30/30 right, 12/12 abstentions, 0 invented citations; 1,080 prompt tokens, 1.77 s per answer; index built in 13.4 s at every start | product pipeline the same day: 30/30, 12/12, 1,103 tokens, 1.77 s; the drill with a word-counting fake embedder: 24/30, 11/12 | `uv run python gym/036-drill-build-a-rag-from-an-empty-file/task.py eval` (and `--fake eval`), with the model server running |
```

3. Update the counts in the README (how many iterations you have finished, how ready you are for each interview, how far the next milestone is):

```bash
uv run python scripts/build_roadmap.py
```

4. Save a snapshot of your work in git (the project's history) and upload it:

```bash
git status
git add -A
git commit -m "Iteration 036: drill, build a RAG from an empty file"
git push
```

## Answers

Open each part only after you have answered its questions.

### Answers: quiz before

**1. C.** Taught in 'Chunking'. Overlap repeats the end of one chunk at the start of the next, so that a sentence cut by a fixed count of tokens still lies whole in one of them (with 64/10, the answer sentences kept whole went from 21 to 26 of 30). Cutting at the headings puts every cut where the author already separated two topics, so there is nothing to repair. This drill's `split_by_headings()` cuts the same way.
*Why not the others:* A: the model reads each chunk once, when it is embedded; overlap only stores some text twice. B: overlap helps any search find a whole sentence; 'Chunking' measured it with both searches. D: the cap is applied to each section, with or without overlap.

**2. A.** Taught in 'The whole RAG pipeline'. Each kept chunk carries its tags, id and heading path into the prompt; the chunk of 125 tokens of text cost 165. Counting only the text makes the real prompt bigger than the budget, by about 34 tokens a chunk. This drill's given `chunk_cost()` counts the whole labelled chunk, plus 2 for the blank line, for the same reason.
*Why not the others:* B: the server reads every character it is sent. C: the labels are added to the prompt after the search; the chunks were embedded without them. D: nothing is counted twice; leaving the labels out makes the count too small, not too big.

**3. D.** Taught in 'Grounded answers and citations'. The handbook links its pages in Markdown, `[Orbit Stars](orbit-stars.md)`, and the plain prompt once copied such a link into its answer. Without `(?!\()`, the checker would read "Orbit Stars" as an invented citation. The rest of the pattern, `[^\[\]]+`, is what lets two citations side by side be read as two.
*Why not the others:* A: upper and lower case is not part of this pattern. B: that is the work of `[^\[\]]+`, "characters that are not brackets". C: `findall` finds every citation in the answer.

**4. D.** Taught in 'Grounded answers and citations'. A label must point to exactly one chunk, or a citation cannot be checked. The later chunk in page order gets "(part 2)": question 11 cited `[shipping-regions § Times and fees by region (part 2)]`. This drill's `Chunk.label` does the same when `cap_section()` cuts a section into parts, and the tests check that the 106 labels are unique.
*Why not the others:* A: both chunks stay; they may both hold part of the answer. B: then a citation could mean either chunk. C: numbers mean nothing to a customer, and the readable label is the point.

**5. C.** Taught in 'Grounded answers and citations'. A model writes one token after another and cannot go back; asking for the citations first makes it choose its evidence before the answer. (It did not make that variant more honest: it declined 9 of 12, against 12 of 12 for the grounded prompt, the reason the drill uses the grounded prompt.)
*Why not the others:* A: JSON keeps the order of the fields as written; no order is required. B: the server enforces the whole schema. D: the order of the fields has nothing to do with the length of the answer.

**6. C.** Taught in 'Why RAG fails'. Greedy decoding makes the answers repeatable, so a change from one setting to another is caused by the setting. This drill relied on it too: the four runs of `eval` gave the same answers word for word, so the drill and the product can be compared on one run each, and only the times needed medians.
*Why not the others:* A: repeatable answers can be repeatably wrong; the lab found 8 wrong of 20. B: nothing caches answers; the model writes each one again. D: the answers changed when the chunks changed; that is what the lab measured.

**7. B.** Taught in 'Keep the vectors in a database'. When a part is replaced behind the same interface, the first check is that the rest of the system sees the same thing: the same top 10 for 30 of 30 questions, in the same order. The file stayed as the reference. Comparing your drill with the product on the same 42 questions is the same idea.
*Why not the others:* A: speed was measured separately (1.6 ms against 0.10 ms). C: `index` fills the database. D: the database searches its own column; the file is only the reference.

**8. A.** Taught in 'Drill: two numbers that add up'. A clarifying question is concrete, and its answer changes the code: which pair to return decides what the tests may expect. In a take-home there is nobody to ask, so you write your assumptions at the top of the README instead ("I assume the documents are Markdown and fit in memory").
*Why not the others:* B: too vague; it wastes the minute. C: the answer rarely changes the solution. D: the answer helps nobody.

**9. A.** Taught in 'Messages, roles and the context window'. The roles are markers in one long text; the model learned to follow the system message, but a user message, or a handbook page in it, can still try to talk it out of its rules (prompt injection). That is why the rules go into the system message, and why the drill's chunks sit inside tags, marked as material, not as instructions.
*Why not the others:* B: the server checks the form of a request, not its meaning. C: every message is counted; the markers alone added 17 tokens to a tiny chat. D: the model reads the whole prompt.

**10. B.** Taught in 'Prompting techniques'. "Examples teach what instructions describe badly: the exact format, the length, the style, and how to treat a borderline case." One example label in rule 2 is enough for Qwen3-8B to copy the form: in this drill's run, every answer to an answerable question cited labels in exactly that form, and none was invented.
*Why not the others:* A: facts come from the chunks, not from examples. C: in that lab, examples changed both the format and the decisions (`few_shot_cot` got 18 of 20). D: the search happens before the prompt.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress).

Now go back up and read the [theory](#theory).

### Answers: quiz after

**1. A.** "## Change-of-mind returns" is a heading line followed directly by another heading line, so `split_by_headings()` closes it with one line in it. `chunk_page()` skips such sections: a chunk of only a heading would be found by many questions and answer none. The words "Change-of-mind returns" are not lost: the chunks under it are embedded with the page title and their own heading in front.
*Why not the others:* B: a heading line always starts a new section; nothing is glued. C: it would, without the skip in `chunk_page()`. D: an empty section is a normal case, handled.

**2. C.** Dividing by 0 gives nan in NumPy (with a warning), and one nan row would make every score with it nan. A row of zeros cannot point anywhere, so it stays zeros, and its cosine with any vector is 0, the rule scikit-learn follows too; a test checks it.
*Why not the others:* A: the goal is length exactly 1. B: a length is never negative. D: it is one more comparison, a little slower if anything.

**3. B.** Every chunk's score is (chunk · question) ÷ |question| if the question is normalized, and chunk · question if not: the same numbers times one constant, so the same order. But a raw score of 31.2 for one question and 0.6 for another says nothing about which match is closer, and a threshold such as "ignore scores below 0.5" breaks. The tests give `top_k()` a question that is not normalized on purpose.
*Why not the others:* A: multiplying all scores by the same positive number keeps their order. C: the shapes still fit. D: the scores are scaled by the question's length.

**4. D.** 300 fits (used 300); 300 + 500 = 800 ≤ 800 fits (used 800: "at most the budget", equal still fits); 800 + 250 = 1,050 > 800, skipped; 800 + 100 = 900 > 800, skipped. A test checks the equal case.
*Why not the others:* A: 1,150 is over the budget. B: that would skip the 500 while it still fits; the walk keeps the best chunks first. C: that is the rule "stop at the first that does not fit" applied too early; the 500 fits.

**5. C.** Same answers, same abstentions, same speed: the core of 30 lines is the quality. The rest of the product is what an engineer on call needs: a card that warns when the handbook changed, a cache, a log of every chunk, checks of every citation, a store that can filter by reader, retries, and tests. In a defense, this is the answer to "is it production-ready?": say what is there and what is missing, with why each part matters.
*Why not the others:* A: without those parts, a changed page or a busy server goes unnoticed. B: 23 tokens fewer is noise next to 1,080, and comes from a rougher count. D: two programs with the same decisions should get the same score; that is the check.

**6. A.** Taking one part out and measuring again is an ablation. Here it gives the embedding model's value on this handbook: 6 answers of 30 and one abstention, plus one invented citation with the fake. "Why not keyword matching?" is answered with a number instead of an opinion.
*Why not the others:* B: the fake works as designed; it matches words, not meanings. C: it starts fast and answers 6 questions fewer. D: the same fake that makes the tests fast makes a cheap measurement.

**7. B.** A limit you name, with its size and its fix, shows judgment. The cap of 256 can let a chunk of 301 real tokens through, and the budget of 1,000 can be off by a few tens of tokens either way; nothing failed because of it on these questions, and counting with Qwen3's tokenizer would remove it.
*Why not the others:* A: on average it is 2.6%, but single chunks differ by up to 19%. C: the model's tokenizer is the truth; the rough counter is the approximation. D: the model reads up to its context window, far more than 256 tokens.

**8. B.** The walking skeleton gets one answer at the end of the first hour; the test set makes every later change measurable; improving the weakest part uses the scores, not a guess; the README is what the reviewer reads first and is run on a fresh copy.
*Why not the others:* A: the most common failure: a beautiful first stage and no answer at the end. C: a README describes what exists and was measured. D: problems found at the end cannot be fixed in time.

**9. D.** 12.2 of 13.4 s is loading 1.2 GB of weights; embedding is 1.2 s and chunking nothing. A service that keeps the model loaded pays it once; an index saved with a fingerprint is not rebuilt when nothing changed; a cache embeds only changed chunks (the product's `index` took 0.00 s to embed with a full cache).
*Why not the others:* A: chunking took 0.00 s. B: the search is 0.1 ms and is not part of start-up. C: smaller batches make embedding slower, and embedding is the small part.

**10. D.** It starts from measured failures, puts them in order, and says how each step is measured. A harder test set comes first, because the current one cannot show any improvement: both versions already get 30 of 30.
*Why not the others:* A: a wish list; none of these is tied to a failure, and fine-tuning is the last thing to try for facts. B: 30 of 30 on easy questions says the test set is easy, not that the system is done. C: the model's writing is 1.72 s of 1.77 s; the language of 30 lines of glue does not matter.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress) next to your quiz-before score.

Next: the [interview questions](#interview-questions).

### Answers: interview questions

Read these only after you have answered out loud. The words in **bold** are the proper technical terms: use them in a real interview. The plain explanation next to each one is for you, so you understand what you are saying.

#### 1. Walk me through your take-home solution. What would you do with one more week?

- **The chain in one breath:** "Offline: load 19 Markdown pages, cut them at their headings with a cap of 256 tokens (106 chunks), embed each chunk with its page title and heading in front with Qwen3-Embedding-0.6B, normalize. Online: embed the question with the model's query instruction, take the top 10 by cosine, keep as many as fit into 1,000 tokens, build a **grounded prompt** with a label per chunk, call Qwen3-8B at temperature 0, return the answer with the labels it read."
- **Each decision with its number:** sections over fixed chunks (21 of 30 right with 64-token chunks against 30 of 30); brute force (0.1 ms; the model takes 1.7 s); a **context budget** in tokens (1 chunk 28 of 30, 1,000 tokens 30 of 30); the grounded prompt (12 of 12 unanswerable questions declined against 9 of 12).
- **The measurement:** 42 questions, 30 answerable and 12 not, written before this code; 30 of 30 right, 12 of 12 declined, no invented citation; 1,080 prompt tokens and 1.77 s per answer; the same as our production pipeline on the same day. **Baseline:** the model without the documents passed the check on 6 of 30, by lucky guesses.
- **The limits, said first:** 42 easy questions (each one fact in one chunk); a rough token counter (up to 19% off per chunk); one search per question; no filter by reader; the index rebuilt at every start (13.4 s, 12.2 s of it loading the model).
- **One more week, in order:** (1) a harder test set with traps: on 20 hard questions the pipeline got 12 right with the plain prompt and 13 with the grounded one; (2) the 6 generation failures there (a look-alike rule chosen from the prompt): reason before deciding, dates and sums in code; (3) the 2 search failures: a **reranker** (a second model that re-orders the candidates) and **hybrid search** (keywords plus meaning); (4) a filter by reader; (5) a saved index with a fingerprint, a cache, a log of every retrieved chunk. Each step judged on the harder set.

#### 2. You have three hours to build a small RAG over these documents. How do you spend them?

- **15 minutes:** read the task twice, list the questions you would ask (document format and size, who asks, what a good answer is, can it say "I do not know"), and write your assumptions at the top of the README.
- **45 minutes: a walking skeleton**, the thinnest version that runs from start to end: chunks by headings, an embedding model, brute-force cosine search, top 5, a plain prompt, one answer on the screen.
- **30 minutes: a test set** of 20 to 40 questions with known answers, a quarter of them unanswerable, some near-misses (a look-alike rule in the documents), and a script that scores them; record the baseline (no documents) and the first score.
- **45 minutes: improve what the scores say is weak:** a budget in tokens instead of top 5, a grounded prompt with citations and an exact "I do not know", the chunk size; re-score after each change and keep the table.
- **30 minutes: the README** (what, how to run, how it works, trade-offs with numbers, measurements, limits, next steps), a few unit tests with fakes, a run from a fresh copy.
- **15 minutes spare.** What I leave out on purpose, and say so: a vector database, an agent, a user interface, fine-tuning. On our handbook the core took about 30 key lines; the decisions and the measurement are the work.

#### 3. Why did you cut the documents this way? How did you choose the chunk size?

- **Decision:** sections by Markdown heading, at most 256 tokens; a longer section is cut at blank lines; the page title and heading go in front of each chunk when it is embedded; no **overlap** (the end of one chunk repeated at the start of the next), because the cuts fall between topics.
- **Alternative:** fixed-size chunks with overlap. With the 5 best chunks in the prompt, fixed 64-token chunks gave 21 of 30 right: one cut fell inside the price row of the extended warranty, and the model invented a price of 20% for 18%. Five whole pages gave 30 of 30 but at 3,542 prompt tokens; sections 30 of 30 at 811.
- **Evidence for the heading in front:** without the heading path, the right page came first for 27 of 30 questions; with it, 30 of 30 ('Chunking').
- **Limit:** documents without headings (scanned PDFs, chat logs) need another cutter: fixed size with about 15% overlap kept every answer sentence whole from 128 tokens on. And the size must be re-measured with the search and on the questions of each new collection.

#### 4. How do you know your system works?

- **A test set written before the code:** 42 questions, each with its right answer and page; 12 the documents do not answer, 6 of them near-misses (a look-alike rule nearby, such as photos for reviews versus listings).
- **The metric and its weakness:** an automatic check that the required number or phrase is in the answer, with the citations removed first. It is rough: on 20 hard questions it passed 18 answers, and reading them found 12 right. So I read the answers too, and I would add a model as a grader.
- **The results with baselines:** 30 of 30 right and 12 of 12 declined; the model without documents 6 of 30, all lucky guesses; the whole handbook in the prompt 29 of 30 at 12,108 tokens. Citations: 0 of 42 answers cite a label that was not given.
- **Repeatability:** temperature 0; four runs gave the same answers word for word.
- **Tests of the code:** 16 unit tests with a fake embedder and a fake model, including a comparison of `top_k()` with scikit-learn.
- **What it does not prove:** these questions are easy; the hard set of 'Why RAG fails' is the next measurement.

#### 5. Why didn't you use a vector database? Why this embedding model?

- **Search:** brute force over normalized vectors in NumPy: one **matrix-vector product** gives every cosine. Over 106 chunks it takes 0.1 ms; embedding the question 41 ms; the model 1.72 s. A database search took 1.6 ms in our test. A database earns its place with **filters** (who may read a page), **updates** without a rebuild, persistence and size; Orbit's production moved to PostgreSQL with pgvector (the extension that adds a vector type and distance search to the database) for exactly the filter. Brute force stays fine to about a million vectors (91 ms a search); past that, an **approximate index** (the best-known kinds are called HNSW and IVF) that looks at a small part of the vectors and now and then misses a true neighbour.
- **Embedding model:** Qwen3-Embedding-0.6B, under the Apache 2.0 license (free to use in a company), run locally, 1,024 numbers per text, the same model for chunks and questions, with its query instruction in front of questions. Evidence: replacing it with a word-counting embedder dropped the score from 30 to 24 of 30 (an **ablation**). Its cost: 12 s to load, 1.2 GB on the graphics card.
- **Limit:** I did not compare other embedding models; on a new collection I would run the same test set with two or three.

#### 6. Where does your system break? What are its known limits?

- **Look-alike rules:** on 20 questions written to hit the traps, the pipeline with the plain prompt got 12 right; 6 of the 8 failures were **generation failures**: the right rule and its look-alike (30 days for a change of mind, 90 for a broken item) were both in the prompt, and the model picked the wrong one or contradicted itself. A grounded prompt fixed 3 and broke 2.
- **Questions in other words or across two pages:** the rule for "beer at 17" (alcoholic drinks, 18 or older) was ranked 59th; a two-part question needed a chunk the budget cut. These are **retrieval failures**: one search per question, by meaning only.
- **Pages a reader may not see:** nothing in the drill keeps a managers-only page from a customer; at a bigger budget the production pipeline once quoted it.
- **Engineering limits:** a rough token counter (up to 19% off per chunk), the index rebuilt at every start (13.4 s), no retries, no log, no check that the index matches the documents.
- **Measurement limit:** 42 questions, 12 unanswerable: one invented answer moves 100% to 92%.

#### 7. Now it must serve 100 times the documents and 1,000 questions a second. What changes?

- **Indexing:** 100 times the documents is about 10,000 chunks, about 2 minutes of embedding at our 1.2 s per 106; with a cache, only changed chunks. Move it to a scheduled pipeline with a fingerprint per document.
- **Search:** 10,000 vectors by brute force is still about a millisecond; the search breaks last. At millions of chunks or with filters, an approximate vector index, or PostgreSQL with pgvector when filters matter.
- **The model breaks first.** One answer takes 1.7 s of one graphics card running one request at a time; 1,000 questions a second need an inference server that batches many requests together on each card, several cards, shorter answers, a cache for repeated questions, and maybe a smaller model for easy ones, each measured on the test set.
- **The embedding of questions:** 41 ms each, one at a time; batched on the graphics card it is far cheaper per question ('Embeddings: meaning as numbers' measured about 2 ms a sentence in batches of 32).
- **What does not change:** the test set and the measurement after every change.

### Answers: practice

Gap 1, `split_by_headings()` (after `sections: list[tuple[str, str]] = []`):

```python
heading, lines = "", []  # the heading of the section being collected, and its lines
for line in text.splitlines():
    new_heading = heading_of(line)
    if new_heading is not None:
        if lines:
            sections.append((heading, "\n".join(lines).strip()))
        heading, lines = new_heading, []
    lines.append(line)
if lines:
    sections.append((heading, "\n".join(lines).strip()))
return sections
```

Gap 2, `normalize()` (after `m = np.asarray(...)`) and `top_k()`:

```python
# normalize
lengths = np.linalg.norm(m, axis=-1, keepdims=True)
return m / np.where(lengths == 0, 1.0, lengths)

# top_k
scores = vectors @ normalize(query)  # one dot product per row = one cosine per row
best = np.argsort(-scores, kind="stable")[:k]  # -scores: the biggest first
return [(int(i), float(scores[i])) for i in best]
```

Gap 3, `fit_budget()` (after `kept = []`):

```python
used = 0
for chunk in ranked:
    c = cost(chunk)
    if used + c <= budget:
        kept.append(chunk)
        used += c
return kept
```

Gap 4, `SYSTEM` and `build_messages()`:

```python
SYSTEM = (
    "You are the customer support assistant of Orbit, a company with an online shop in "
    "Brazil and a ride service in New York.\n"
    "Rules:\n"
    "1. Answer only from the handbook pieces in the user's message. Do not use anything "
    "else you know, and do not guess.\n"
    "2. After each sentence, write the label of the piece it comes from, in square "
    "brackets, exactly as written, for example [returns-and-refunds § What a return costs].\n"
    f'3. If the pieces do not contain the answer, write only "{I_DO_NOT_KNOW}"\n'
    "Answer in one to three sentences."
)

# build_messages
pieces = "\n\n".join(format_chunk(c) for c in kept) or "(none were found)"
user = f"Handbook pieces:\n\n{pieces}\n\nQuestion: {question}"
return [{"role": "system", "content": SYSTEM}, {"role": "user", "content": user}]
```

With these lines, `uv run pytest gym/036-drill-build-a-rag-from-an-empty-file` says `16 passed`, and `task.py eval` gives the numbers of practice step 3.

Notes:

- In gap 1, check `if lines:` before closing a section, or a page that starts with its title adds an empty section at the front. Keeping the heading line inside its section matters: the model sees "### What a return costs" above the rule.
- In gap 2, `axis=-1` makes the same line work for one vector (shape (d,)) and a table (shape (n, d)); `keepdims=True` keeps the lengths as a column, so each row is divided by its own length. `np.argpartition` would find the top 10 faster on a million rows ('Search by meaning in NumPy'); on 106 rows a full sort is simpler and takes microseconds.
- In gap 3, compute the cost once per chunk and do not `break` at the first chunk that does not fit: a smaller one further down may still fit (the ninth chunk of practice step 3).
- In gap 4, your own wording of the rules passes the tests if it says "only", shows a `[... § ...]` example and uses `I_DO_NOT_KNOW`; measure it with `eval` before you trust it. The question goes last, after the material it must be answered from.

<!-- nav:start -->
**Previous:** [035 · Why RAG fails](035-why-rag-fails.md) · **Next:** [037 · Review: RAG basics](037-review-rag-basics.md) · [Phase 03: Ask the documents](README.md) · [Roadmap](../../ROADMAP.md)

**Next milestone:** *A model learns with ten lines of math that you wrote yourself.* (Gradient descent by hand, in 18 iterations)
<!-- nav:end -->
