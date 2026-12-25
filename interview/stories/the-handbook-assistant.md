# My AI project: the handbook assistant

Started in iteration 037, *Review: RAG basics*. This is the answer to "Walk me through an AI project end to end", which the AI engineering question bank estimates about 85 interviews out of 100 ask, and, told from other sides, to "your most technically challenging project" (60 in 100), "your most complex project" for data engineers (70 in 100) and "your most significant machine learning project" (75 in 100). It is the opening of a **project deep dive**: the interviewer picks one part and asks deeper and deeper questions about it.

- **Shape:** STAR (Situation, Task, Action, Result), with what comes next at the end. **Three minutes** out loud, about 400 to 450 words; your timer decides.
- **Honest:** the Orbit project is your own, built to learn, on your own server. The handbook of 19 pages was written for the course, so that no model could know it; the models (Qwen3-8B and Qwen3-Embedding-0.6B) are real, and every number was measured. No real customer ever used the assistant. Say exactly that, in the first sentence.
- **"I", not "we".** Write what you decided and why.
- **Only the facts below, and your own.** Every number here comes from a page of phase 03. Never add a number you did not measure.
- **Draft 1.** Later phases make the assistant better (a golden set, hybrid search, a reranker, permissions, agents); rewrite this story after them, and keep the old drafts at the end.

## The three-minute version

_Join the parts below into one text of 400 to 450 words. Write it last. Say it with a timer._

Time out loud (aim for about 3 minutes): ___ seconds

## Situation

_One or two sentences, with one number. Facts you can use:_

- _Asked about Orbit's rules without the handbook, Qwen3-8B invented them in a calm voice: 7 days to report a broken blender, where the handbook says 90 ('What RAG is, and the simplest one')._
- _Without the handbook, 6 of 30 answers passed the check, all lucky guesses; not one of the 30 said "I do not know" (same page)._

## Task

_One sentence: what the assistant had to do, and the constraint. Facts: answer only from the handbook, show the source of every sentence, say "I do not know" when the handbook is silent ('Grounded answers and citations'); never show a customer a managers-only page ('Keep the vectors in a database')._

## Action

_Three or four decisions, each with its reason and its number. The longest part, about 90 seconds. Pick from these, in your own words:_

- _**Grounding first, measured against the alternatives.** The right page in the prompt: 30 of 30; keyword search choosing the page: 27; the whole handbook in the prompt: 29, at 12,108 tokens and 5.17 s against 1.54 s ('What RAG is, and the simplest one')._
- _**Search by meaning, checked against keywords.** Both put the right page first for 25 of 30 questions, but on different questions; "refund" and "money back" have a cosine of 0.801 with no shared word, while the 30-day and the 90-day rule have 0.987 ('Embeddings: meaning as numbers', 'Search by meaning in NumPy')._
- _**Chunks cut at the headings, with the heading path in front.** Fixed 64-token chunks cut "Since 1 March 20|26" in two and lost the return fee: 21 of 30 right; sections: 30 of 30 at 811 prompt tokens, against 3,542 for five whole pages ('Chunking')._
- _**A pipeline with a budget in tokens and a log.** The 10 best chunks within 1,000 tokens: 30 of 30; a budget of 300 lost 2 questions, and the log showed the right chunk found at rank 2 and dropped by the budget; 1.72 s of the 1.76 s of an answer is the model writing ('The whole RAG pipeline')._
- _**A grounded prompt with checked citations.** Only the chunks, a `[page § section]` label after each sentence, exactly "I do not know." otherwise: 12 of 12 unanswerable questions declined, against 9 of 12 with the plain prompt; 0 invented citations; 30 of 30 still right ('Grounded answers and citations')._
- _**The vectors moved into PostgreSQL with pgvector.** The same top 10 as the file for 30 of 30 questions; a filter by reader inside the search, so no managers-only chunk reaches a customer; one edited page wrote 1 chunk of 108 ('Keep the vectors in a database')._

## Result

_The scores, the price, the limits, and what you learned. Facts:_

- _30 of 30 right, 12 of 12 unanswerable questions declined, about 1,100 prompt tokens and about 2 s an answer ('Grounded answers and citations')._
- _On 20 harder questions aimed at the traps: 12 right. The automatic check said 18; reading found 12. Of the 8 failures, 6 were generation failures (the model chose a look-alike rule that sat in its prompt) and 2 retrieval failures (one cut by the budget, one ranked 59th) ('Why RAG fails')._
- _A bigger budget saved one retrieval failure and broke two right answers, one of them by leaking a managers-only chunk; the grounded prompt fixed three generation failures, broke two, and changed no retrieval failure ('Why RAG fails')._
- _Rebuilt from an empty file in about 30 key lines: the same 30 of 30 and 12 of 12 at the same speed ('Drill: build a RAG from an empty file')._
- _What you learned, in one sentence: write it yourself. What surprised you most?_

## What next

_One or two sentences, each step tied to a measured failure: a reranker and keyword search next to meaning for the retrieval failures; a prompt that reasons before it decides, and dates checked in code, for the generation failures; a bigger golden set to tell two versions apart ('Why RAG fails', 'Drill: build a RAG from an empty file')._

## Four versions

_The same facts; the part you spend most of the time on changes. Mark the one you would tell first for the job you want._

- [ ] **AI engineering, end to end:** the whole arc above.
- [ ] **Most technically challenging:** the 20 hard questions and the two piles; what the obvious fix (a bigger budget) saved and broke; "measure every fix in both directions".
- [ ] **Data engineering, most complex:** the data path: ingestion with each page's facts; the index card with a fingerprint; the upsert by content hash in one transaction (6 kB instead of 645 kB); the switch of the database to an image with pgvector on the same volume, with its 99,441 orders kept, and the order of the undo; the filter by reader inside the search ('The whole RAG pipeline', 'Keep the vectors in a database').
- [ ] **Machine learning engineering, most significant:** the evaluation: unanswerable near-misses and both abstention rates; retrieval scored apart from generation; an ablation (a fake word-counting embedder 24 of 30 against 30 with the real model); the check against reading (18 against 12). Or tell the late-delivery model instead ([`the-late-delivery-model.md`](the-late-delivery-model.md)).

## What they will dig into

_A deep dive goes down layer by layer. Write one or two lines for each._

- **Why RAG, and not a long context or fine-tuning?** _('What RAG is, and the simplest one': 29 of 30 at 15 times the tokens; facts in the prompt, behavior in the weights)_
- **How did you choose the chunks?** _('Chunking': the table of settings, page@1 and answer@5)_
- **How do you know it works?** _(the question set, the near-misses, both rates; the hard questions)_
- **Show me a failure, and tell me whose fault it was.** _('Why RAG fails': the rule of the two piles, with one example of each)_
- **Why PostgreSQL?** _('Keep the vectors in a database': filters, upserts, the same top 10, 1.6 ms next to 1.7 s; its limit at 100,000 rows)_
- **What would it take for a whole company?** _([`../designs/rag-over-internal-documents.md`](../designs/rag-over-internal-documents.md))_
- **What did you do, and what did tools or AI assistants do?** _([`how-i-use-ai-assistants.md`](how-i-use-ai-assistants.md))_

## Old drafts

_Paste each old draft here with its date when you rewrite the story._
