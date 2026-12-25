# The README of a take-home task

Started in iteration 036, *Drill: build a RAG from an empty file*. A **take-home task** (also called a take-home assignment) is a piece of work a company sends you to do at home in a few hours, for example "build a small question-answering system over these documents". You send back the code and a **README**: the text file at the top of a project that a reader opens first, written in Markdown (plain text in which `#` starts a heading). Then you **defend** it: you walk an engineer through it and answer their questions, often for 45 to 60 minutes.

The reviewer opens the README before the code, and often decides from it how carefully to read the rest. It has one job: let a stranger run your work in five minutes, and see in five more what you decided and how you know it works.

The rules:

1. **Numbers, not adjectives.** "Fast" and "accurate" mean nothing. "30 of 30 questions right, 1.8 s per answer, measured on 42 questions with this command" means something.
2. **Every choice with its alternative and its reason.** A **trade-off** is what you gave up to get what you chose. Name both.
3. **Say what does not work.** Known limits written by you look like judgment. The same limits found by the reviewer look like you missed them.
4. **Short.** One page, about 400 to 700 words, with headings. Details go into the code and its comments.
5. **It runs.** Every command in it was copied from your terminal, on a clean folder, the day you sent it.

Copy the sections below into the README of your take-home and fill them in. The lines in *italics* are the guiding questions; delete them when you are done. The examples come from the Orbit drill: replace them with what you built and measured, never with numbers you did not measure.

---

## What I built

*Two or three sentences: what it does, for whom, and the one number that says how well. The reader should be able to stop here and know the result.*

> Example from the Orbit drill: a question-answering assistant over a company handbook of 19 pages. It finds the handbook sections closest in meaning to a question, and a local language model answers only from them, with the section named after every sentence, or says "I do not know." It answered 30 of 30 answerable test questions right and declined all 12 questions the handbook does not answer.

## How to run it

*The exact commands, in order, from a fresh copy: install, start what must run, build, ask, test, evaluate. Say what hardware it needs and how long each step takes. If a step needs a model download or a key, say so.*

```bash
# Example from the Orbit drill
uv run pytest gym/036-drill-build-a-rag-from-an-empty-file          # tests, no GPU, ~1 s
CUDA_VISIBLE_DEVICES=0 uv run uvicorn orbit.serving.llm_server:app --port 8000   # model server
CUDA_VISIBLE_DEVICES=0 uv run python gym/036-drill-build-a-rag-from-an-empty-file/task.py ask "..."
CUDA_VISIBLE_DEVICES=0 uv run python gym/036-drill-build-a-rag-from-an-empty-file/task.py eval
```

## How it works

*The steps from documents to answer, one line each, in the order the data flows. A small diagram in text is fine. Say which steps run once (before any question) and which run for every question.*

## Design choices and trade-offs

*One row per decision. For each: what you chose, what you could have chosen instead, why, and the number that supports it. If you have no number, say "not measured" and how you would measure it.*

| Decision | Chosen | Instead of | Why (with a number) |
|---|---|---|---|
| *How to cut the documents* | *e.g. sections by headings, at most 256 tokens* | *fixed pieces of 64 tokens* | *e.g. with the 5 best pieces in the prompt, fixed 64-token pieces gave 21 of 30 right answers, sections 30 of 30; one fixed cut fell inside a price* |
| *Embedding model* | | | |
| *Search* | *e.g. brute force over normalized vectors in NumPy* | *a vector database* | *e.g. 0.1 ms per search over 106 chunks; a database search took 1.6 ms* |
| *How much text goes into the prompt* | | | |
| *Prompt* | | | |
| *What I left out on purpose* | | | |

## What I measured

*The test set (how many questions, how they were written, any that the documents do not answer), the metric, the command, the result. One table. Add a baseline: the simplest thing that works, so the reader sees what your work added.*

> Example from the Orbit drill: 42 questions (30 the handbook answers, 12 it does not), an automatic check that looks for the required number or phrase in each answer. 30/30 right, 12/12 declined, 0 citations of a section that was not given, 1,080 prompt tokens and 1.78 s per answer (medians). Baseline: the model without any handbook text passed the check on 6 of 30, by lucky guesses.

## Known limits

*What breaks, and when. What you did not test. What you would not ship as it is. Be specific: a question type, a size, a cost.*

## What I would do next

*Three to five steps, most important first, each with the reason (ideally a failure you saw) and how you would measure it. This is the answer to "what would you do with one more week?"*

## Time spent

*Roughly how the hours went: reading the task, the first version that ran from start to end, measuring, improving, writing this README. Reviewers compare it with the time they gave.*

---

## The questions a reviewer asks, to prepare

Write a two-sentence answer to each, with one number from your own measurements. Model answers for the Orbit drill are on the page of iteration 036, under *Answers: interview questions*.

- [ ] Walk me through it, from a document to an answer.
- [ ] Why did you cut the documents this way? What happens with a much smaller or bigger piece?
- [ ] How do you know it works? What did you measure, and on what?
- [ ] Where does it break? Show me a question it gets wrong.
- [ ] Why not a vector database? Why this model?
- [ ] How much does one answer cost, and where does its time go?
- [ ] What happens with 100 times more documents, or 1,000 questions a second?
- [ ] What would you do with one more week?
- [ ] What would you do differently if you started again?

## Checklist before you send it

- [ ] A fresh copy runs with the commands of "How to run it", and the tests pass.
- [ ] Every number in the README comes from a run, and the command is there.
- [ ] Every row of the trade-offs table names what was given up.
- [ ] Known limits and next steps are written down.
- [ ] No keys, passwords or private data in the code or its history.
- [ ] You said the walkthrough out loud in three minutes, with the code open.
