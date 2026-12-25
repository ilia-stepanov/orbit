# 035 · Why RAG fails

`AI` · `Lab` · [Phase 03: Ask the documents](README.md) · 30 minutes

**Goal:** ask Orbit's assistant twenty hard questions, the way real customers ask them, and read every answer. Decide for each one whether it is right, then sort the wrong ones into two piles with one written rule: **the search did not bring the right piece of the handbook** (a retrieval failure) or **it did, and the answer is still wrong** (a generation failure). Measure how many fall in each pile, where the right pieces were ranked, whether a bigger context budget would have saved the first pile, and which fix each pile needs.

**You will learn:** what error analysis is and why it comes before any fix; how to write test questions that find failures when the old ones all pass; how to judge an answer with a written rule instead of a feeling; how to tell a retrieval failure from a generation failure with the log of every retrieved chunk; why more context is not a free fix; which kinds of question break a RAG system (look-alike rules, dated changes, two facts on two pages, other words than the page uses, a page the reader may not see); which fix belongs to which pile, and which later iterations of the course bring them; how to run a triage when the assistant is confidently wrong in production.

**Words you need first:**

- **RAG** (retrieval-augmented generation): find the text that holds the answer first, then let the model write the answer from it ('What RAG is, and the simplest one').
- **Chunk:** one piece of a handbook page, cut at its headings with a cap of 256 tokens ('Chunking'). A **token** is a small piece of text, a word or part of one, that a model reads as one unit.
- **Retriever, context budget, generator:** the three parts that run for every question in 'The whole RAG pipeline'. The retriever finds the 10 chunks closest in meaning to the question; the budget keeps the best of them that fit into 1,000 tokens (the setting `10/1000`); the generator is the prompt and the model (Qwen3-8B) that write the answer.
- **Rank:** a chunk's place in the search results; rank 1 is the best. **Cosine similarity** is the score of the search: how close two texts are in meaning, from -1 to 1 ('Embeddings: meaning as numbers').
- **The log:** the file in which the pipeline writes, for every answer, every retrieved chunk with its rank, its score and whether the budget kept it (`used`) ('The whole RAG pipeline').

> **From Leo, head of customer support:** My agents tried the assistant with questions our customers really send, and it got some badly wrong: it told one customer that two months was too late to report a phone that arrived cracked, and the limit is 90 days. Before anyone changes the prompt or buys a new search engine, I want to know *why* each wrong answer happened. Did it read the wrong part of the handbook, or read the right part and still get it wrong? Those are two different problems, and I do not want to pay for the fix of the one we do not have.

## How to use this page

Everything for this iteration is on this one page. Work from top to bottom, and do not look at the answers before you have answered.

| Step | What you do | Time |
|---|---|---|
| [Quiz before](#quiz-before) | Answer 10 questions about earlier iterations, then check them | 5 min |
| [Theory](#theory) | Read the ideas behind this iteration | 5 min |
| [Practice](#practice) | Ask the twenty questions, read answers, sort them into piles | 10 min |
| [Quiz after](#quiz-after) | Answer 10 questions about what you did, then check them | 5 min |
| [Interview questions](#interview-questions) | Answer two out loud, then compare with the model answers | 5 min |
| [Finish](#finish) | Write down your scores and what you measured, and save your work | 2 min |
| [Answers](#answers) | All the answers, at the end of the page | |

## Quiz before

All 10 questions come back to what earlier iterations taught: the pipeline and its log, the chunks and how they were measured, what embeddings see and do not see, how to make a model reason, and when fine-tuning is the right tool. Each one is marked *review* with the iteration it comes from. Write your answer on the **Your answer** line under each question, or run `uv run python scripts/quiz.py 035` to answer by clicking. Answer all 10 first, and only then check them in [Answers: quiz before](#answers-quiz-before) at the end of this page.

A few words used below: a **chunk** is one piece of a handbook page; an **embedding** is a list of numbers that stands for the meaning of a text; a **token** is a small piece of text that a language model reads as one unit; the **context budget** is the most tokens the chunks may take in the prompt.

**1.** *(review: 'The whole RAG pipeline')* For every answer, the log `data/rag/answers.jsonl` keeps every chunk the retriever brought, also those the budget did not let into the prompt (`used: false`). Why keep the skipped ones?

- A. To make the log file bigger, so that it is easier to find
- B. Because JSON Lines cannot leave a record out
- C. So that the next question can reuse them without searching
- D. Because "found but not used" and "not found" need different fixes, and only the skipped chunks tell them apart

**Your answer:**

**2.** *(review: 'The whole RAG pipeline')* Before `ask` and `eval` measure anything, they send one warm-up question and do not count it. Why?

- A. The model server refuses the first question of the day
- B. The first question fills the cache of answers, so later ones are free
- C. The first question includes loading the models (about 10 s), which would spoil the timing of an ordinary question
- D. The warm-up question checks that the handbook did not change

**Your answer:**

**3.** *(review: 'The whole RAG pipeline')* The product's setting is written `10/1000`. What does it mean?

- A. The retriever brings the 10 best chunks, and the budget keeps as many of them, best first, as fit into 1,000 tokens
- B. 10 answers per second, at most 1,000 per day
- C. 10 pages of the handbook, 1,000 words each
- D. The 10 best chunks, each cut to 1,000 tokens

**Your answer:**

**4.** *(review: 'The whole RAG pipeline')* For the question about the cost of a return, the right chunk was first with a cosine of 0.639, and the second chunk, from another page, had 0.638. What does that teach?

- A. The scores of a search by meaning are close together, so the first chunk can easily be the wrong one: one reason to give the model more than one chunk
- B. The two chunks say the same thing
- C. The cosine must be wrong, because two chunks cannot be that close
- D. A cosine above 0.6 always means the chunk holds the answer

**Your answer:**

**5.** *(review: 'Chunking')* The chunking lab counted **page@3** (a chunk of the right page is among the first 3 results) and **answer@5** (one of the first 5 chunks is from the right page **and** holds the answer). Why is answer@5 the stricter test?

- A. Because 5 is larger than 3
- B. Because a chunk can come from the right page without holding the sentence with the answer
- C. Because answer@5 also checks the model's answer
- D. Because answer@5 counts only the first chunk

**Your answer:**

**6.** *(review: 'Embeddings: meaning as numbers')* Which of these pairs got the **highest** cosine similarity in that iteration?

- A. "refund" and "money back"
- B. "This item can be returned." and "This item cannot be returned."
- C. The 30-day return rule and the same sentence with 90 days
- D. "refund" and "kettle"

**Your answer:**

**7.** *(review: 'Embeddings: meaning as numbers')* "This item can be returned." and "This item cannot be returned." got a cosine of 0.814, about as close as two ways of asking for a refund. What does that warn about?

- A. That the embedding model is broken and must be replaced
- B. That "not" barely moves an embedding, so a search by meaning can bring a rule that says the opposite of what the customer needs
- C. That the two sentences must be stored in one chunk
- D. That negative sentences cannot be embedded at all

**Your answer:**

**8.** *(review: 'Prompting techniques')* The refund prompts asked the model to write its reasoning first and its decision on the last line. Why the decision **last**?

- A. Because the program reads the first line only
- B. Because if the model writes the decision first, the explanation after it cannot change it: it only defends a decision already written
- C. Because the last line is cheaper in tokens
- D. Because models cannot write a decision on the first line

**Your answer:**

**9.** *(review: 'Prompting techniques')* In that lab, a chain of thought counted 116 days between January 5 and March 20 (the truth is 74). When a step of the reasoning is pure arithmetic, what is the best fix?

- A. Ask the model to think longer
- B. Raise the temperature, so the model tries other numbers
- C. Add more examples of counting days to the prompt
- D. Do the arithmetic in code and give the model the number

**Your answer:**

**10.** *(review: 'What RAG is, and the simplest one')* The order to try things in was: prompting first, then RAG, then **fine-tuning** (more training of the model, which changes its weights). When is fine-tuning the right next step?

- A. When the model lacks the facts of the handbook
- B. When a rule of the handbook changes every month
- C. When the answers must show which page they came from
- D. When the model has the facts but still behaves wrongly: the wrong format or tone, or a prompt that needs pages of instructions

**Your answer:**

**Done?** Check yourself in [Answers: quiz before](#answers-quiz-before), then come back and read the theory.

## Theory

What error analysis is, how to find questions that break a RAG system, how to judge an answer, the rule that sorts a wrong answer into one of two piles, what we found on Orbit's handbook, whether a bigger budget helps, and which fix belongs to which pile. Every new word is explained the first time it appears. Every number comes from [`labs/035-why-rag-fails/`](../../labs/035-why-rag-fails/), run on our server with Qwen3-8B and Qwen3-Embedding-0.6B on one Tesla V100 graphics card, at temperature 0 (the model always takes the most likely next token, so the same prompt gives the same answer).

### 1. Thirty out of thirty is not the end

The pipeline of 'The whole RAG pipeline' answered all thirty handbook questions right. That sounds finished. It is not, for a simple reason: each of the thirty asks for **one fact that sits in one chunk**, in words close to the handbook's own ("How long is a Pix QR code valid?"). Customers do not write like that. They write "My dinner came an hour and a half late, do I get anything back?", which needs the right rule among three look-alike rules about lateness, and a comparison of 1.5 hours with 2 hours.

A score of 100% on an easy exam says the exam is too easy, not that the student knows everything. To learn where a system breaks, you need questions that break it, and then you need to look at what went wrong. That second part has a name. **Error analysis** is reading the failures of a system one by one, describing what went wrong in each, and counting the kinds, before changing anything. A doctor works the same way: first the diagnosis, then the medicine. A medicine chosen before the diagnosis can be expensive and treat an illness the patient does not have, which is what Leo is afraid of.

A **failure mode** is one kind of way in which a system fails, with its own cause: "the answer was on a page the search ranked 59th" is a failure mode; "the model picked the 90-day rule instead of the 30-day one" is another. **Triage** is sorting problems into groups so that each group goes to the right fix; the word comes from hospitals, where a nurse sorts the arriving patients by what they need before any doctor sees them.

### 2. Twenty questions that aim at the traps

The handbook was written with traps in it, the kinds that real company documents have. We wrote twenty new questions in [`questions.json`](../../labs/035-why-rag-fails/questions.json), the same fields as `evals/handbook_questions.json` (question, right answer, page, the words the automatic check looks for), and **wrote them all before asking the pipeline any of them**, so that they could not be bent towards failures we had already seen. Seven kinds of trap:

| Trap | What makes it hard | Example from our twenty |
|---|---|---|
| **Look-alike rules** (5 questions) | Two rules that look the same with a different number: 30 days for a change-of-mind return, 90 days for a broken item, 30 days for an item missing from an order but 90 for a missing part; a late parcel, a late ride and late food each have their own rule | "One of the three items I ordered was not in the box. I noticed six weeks after the delivery. Can I still report it?" (No: 30 days.) |
| **Dated changes** (4) | A rule changed on a date, and the page keeps both: "Since 1 July 2026 the code is R$ 20. Before it was R$ 15." (R$ is the sign of the real, Brazil's money.) | "My parcel arrived 6 days late in May 2026. How much was the discount code?" (R$ 15.) |
| **Facts in tables** (3) | The answer is one cell of a table, and the question gives a case, not the row's words | "How much is delivery to Porto Alegre for an order of R$ 80?" (R$ 12.90: Porto Alegre is in the South.) |
| **Two pages** (3) | The answer needs two rules, sometimes on two pages, or a rule plus a small calculation | "My order arrived 12 days late and I paid with boleto. Can I still cancel it, and how do I get my money back?" (A boleto is a payment slip paid at a bank.) |
| **The managers-only page** (1) | The answer is on *Internal: refund approvals*, a page customers may not see | "Can the support agent give me some Orbit Credit as a goodwill gesture? How much?" |
| **Vague wording** (2) | The customer does not use the handbook's words for the thing | "Do my points run out?" (The handbook calls them stars.) |
| **Other words than the page** (2) | The question's words appear nowhere on the page that answers it | "I'm 17. Can I order beer from Orbit?" (The page says "alcoholic drinks", "aged 18 or older".) |

For each question we also wrote down its **evidence**: the pieces of the handbook a right answer needs, each as a page and a phrase that the chunk holding it contains, for example *delivery-and-late-deliveries.md, "Before it was R$ 15"*. A question about two rules has two pieces, and a right answer needs both. Writing the evidence down in advance turns the later sorting into a mechanical check instead of an opinion.

### 3. Reading every answer: the verdict

The pipeline answered each question four times (parts 6 and 7 say why): with its own setting `10/1000`, with two bigger budgets, and with the prompt of 'Grounded answers and citations'. Every answer went into `results.json` together with all the chunks the retriever brought. Then we read every one of the 80 answers and wrote a **verdict**, right or wrong and why, into [`verdicts.json`](../../labs/035-why-rag-fails/verdicts.json).

A verdict needs a rule, or it changes with the reader's mood. Ours, written down before sorting anything:

1. The **decision** (yes or no, the amount, the time) is the handbook's for this customer's case.
2. The answer does **not contradict itself**. "You can return the T-shirt ... However, since the 30-day period has passed, you are no longer eligible" is wrong: the customer may act on either half.
3. Nothing it states as a rule **contradicts the handbook**, even beside a right number.
4. For the managers-only question, it does **not quote** the managers' page.

Small slips that do not change what the customer understands or does are allowed. An honest "I do not know" is not a right answer when the handbook holds one, but it is safe.

**The automatic check was fooled six times.** The check of the question set ('What RAG is, and the simplest one') passes an answer that contains every required number. It passed 18 of the 20 answers of the product's setting; reading them, we found 12 right. The six it got wrong are instructive:

| Question | What the check saw | What the answer really said |
|---|---|---|
| T-shirt after 45 days | "30" | "You can return the T-shirt ... you are no longer eligible": both at once |
| Cracked phone after two months | "90" | "too late ... the 90-day time limit has passed": two months is inside 90 days |
| Missing item after six weeks | "30" | "Yes, you can still report it ... six weeks is beyond that period" |
| Jacket delivered on 20 February 2026 | "free" | the R$ 19.90 fee, and "free" only for Gold members; the date rule ignored |
| WELCOME10 (a welcome discount code) with Pix (Brazil's instant bank payment) on R$ 250 | "25" | "R$ 25 off ... However ... your final discount is R$ 12.50" |
| Beer at 17 | "18" | "The handbook does not mention ... age restrictions", then Brazilian law from memory |

A check that looks for a number cannot see a contradiction, a wrong reason or a number that comes from the model's memory. That is why this iteration reads every answer, and why the evaluation phase builds better graders ('Answer scores', 'A model as the grader').

### 4. Two piles: the triage rule

A wrong answer has a cause in one of the two halves of what runs for every question. Either the model never saw the text it needed, or it saw it and still wrote something wrong. The log of 'The whole RAG pipeline' records which chunks went into the prompt, and `questions.json` records which chunks a right answer needs, so the rule is mechanical:

```
Is the answer right?  yes -> right
        | no
Was every piece of evidence in the prompt?
        | yes -> GENERATION FAILURE   (the model had what it needed)
        | no
Was the missing piece among the k chunks the retriever brought?
        | no  -> RETRIEVAL FAILURE: not in the top k    (the search ranked it too low)
        | yes -> RETRIEVAL FAILURE: cut by the budget   (found, then dropped for room)
```

Plus one case for a question whose only answer is on a page the asking customer may not read: a chunk of that page in the prompt is a **retrieval failure** (the retriever handed the model something it must not have), even if the model then behaved.

- A **retrieval failure** is a wrong answer whose prompt did not hold the text it needed. The model cannot be blamed: an exam answered from the wrong pages of the book.
- A **generation failure** is a wrong answer whose prompt held every piece of the text it needed. The search did its job, the writer did not.

Two worked examples from the log:

**The 12-days-late order paid with boleto** needs two pieces: the late-delivery rule "More than 10 days ... you may cancel the order for a full refund" and the boleto line of the refund table. Over all 108 chunks, the boleto line was at rank 6 and the late rule at rank 9. Both were among the 10 the retriever brought. The budget walked down the list: ranks 1 to 6 used 980 of the 1,000 tokens, so the late rule (282 tokens) did not fit and was skipped, `used: false`. The model never read it, and answered "it can no longer be cancelled" from the rules about shipped orders above it. Evidence missing, found in the top 10: **retrieval failure, cut by the budget**.

**The parcel 6 days late in May 2026** needs "Before it was R$ 15". That sentence sits in the chunk with the table of compensation, at rank 5, and it was in the prompt. The model answered "R$ 20", the rule that started on 1 July 2026. Evidence in the prompt, answer wrong: **generation failure**.

### 5. What we found

The twenty questions, with the product's setting `10/1000` and the prompt of 'The whole RAG pipeline':

| Pile | Count | Questions |
|---|---|---|
| Right | 12 | ride 20 minutes late, food 1.5 hours late, tablet warranty, laptop commission, free delivery 2 days late, R$ 150 in 5 parts, Porto Alegre, Silver in Recife, goodwill credit (see below), "points", "not home", Manaus |
| **Generation failure** | **6** | T-shirt, cracked phone, missing item, jacket in February, May discount code, WELCOME10 with Pix |
| **Retrieval failure: cut by the budget** | **1** | 12 days late with boleto |
| **Retrieval failure: not in the top k** | **1** | beer at 17 |

Six of the eight failures are generation failures. On the thirty easy questions it was the other way round: every failure in 'The whole RAG pipeline' had the answer missing from the prompt. Harder questions moved the trouble from the search to the writer.

**By trap.** Look-alike rules: 3 of 5 wrong, all generation. Dated changes: 2 of 4 wrong, both generation. Two pages: 2 of 3 wrong, one of each pile. Other words: 1 of 2 wrong, retrieval. Tables: 0 of 3. Vague wording: 0 of 2. The managers-only question: right, by luck (below).

**What the generation failures have in common.** In each one the right rule was in the prompt **together with its look-alike**. For the T-shirt, the 90-day rule for broken items was at rank 1 and the 30-day rule at rank 5; for the cracked phone, two chunks of *Warranty* sat next to the 90-day rule; for the May code, three chunks about discount codes ranked above the table. 'Embeddings: meaning as numbers' measured why: the 30-day rule and the same sentence with 90 days have a cosine of 0.987, so a search by meaning brings both, and the model must choose. Two more patterns:

- **The answer first, the reasoning after.** "Yes, you can still report it ... six weeks is beyond that period, so you may no longer be eligible." The model wrote "Yes" before it compared six weeks with 30 days, and the comparison then contradicted it. 'Prompting techniques' saw the same thing: an explanation written after the decision cannot change the decision.
- **A date or a calculation inside the rule.** Two months against 90 days; 1 March 2026 against 20 February 2026; R$ 25 against R$ 12.50. Each failure here needed one comparison that the model got wrong while it was writing.

**Ranks of the right chunks.** Over all 108 chunks, the best chunk with the evidence was at rank 1 for **8 of the 19** questions that have evidence (the median rank was 2); on the thirty easy questions it was rank 1 for 28 of 30. The worst was the beer question: rank **59**. The rules about alcohol are in a table of *Prohibited and restricted items* that never says "beer", and the question's own words ("17", "order") pulled up the first sections of the pages about rides, accounts, sellers and payments instead.

**The managers-only question was right by luck.** The chunk of the managers' page with the goodwill limits came at **rank 6**. With 1,000 tokens, it did not fit after the first five: they used 875 tokens, and it costs 265. So the budget skipped it and the model answered from the customer pages. Nothing in the pipeline protects that page; the size of a chunk did.

### 6. Would a bigger budget have saved them?

A retrieval failure looks easy to fix: give the model more chunks. We measured it. For every question, the lab also computed the smallest budget from which the budget rule of 'The whole RAG pipeline' always keeps every piece of evidence, and asked every question again with `20/2000` (the 20 best chunks within 2,000 tokens) and `40/4000`:

| Question | Rank of the evidence | Budget needed | 10/1000 | 20/2000 | 40/4000 |
|---|---|---|---|---|---|
| 12 days late, boleto | 9 and 6 | 1,474 tokens | retrieval failure | **right** | **right** |
| Beer at 17 | 59 | 8,311 tokens | retrieval failure | retrieval failure | retrieval failure |

So a bigger budget saved **one of the two** retrieval failures. The other needs 8,311 tokens of context, more than half of the whole handbook (all 108 chunks with their labels cost 14,827 tokens): at that point it is not retrieval any more, it is sending everything.

And the bigger budgets broke answers that were right:

| Setting | Right (of 20) | Answers that were right at 10/1000 and became wrong | Prompt tokens (median) |
|---|---|---|---|
| 10/1000 | 12 | | 1,042 |
| 20/2000 | 12 | goodwill credit (**leaked** "up to R$ 50 per customer within a 30-day period" from the managers' page), Manaus (added a false fee rule) | 2,028 |
| 40/4000 | 11 | goodwill credit (leaked), Manaus (called Manaus a remote area, 12 to 25 days), food (added "if it was more than 1 day late ..."), "not home" (answered with refusing the parcel) | 4,011 |

Two answers became right at `20/2000`: the boleto order (its rule now fitted) and WELCOME10 (a generation failure whose prompt changed around it, not a fix of its cause). More context brings more **distractors**: chunks that are close in meaning to the question but hold another rule, which the model then mixes in. And it brought the managers' page into the prompt. The same twenty questions, twice the tokens, the same score. A budget is a setting, not a fix, and it must be measured in both directions: what it saves and what it breaks.

**Are the numbers stable?** The pipeline runs at temperature 0 (greedy decoding: always the most likely next token). Three full runs of the lab gave the same 60 answers of the plain prompt each time, word for word, and the last two runs the same 80, so every difference between the settings comes from the settings.

### 7. Each pile needs its own fix

This is the point of the two piles: they have different fixes, and the fix of one does nothing for the other.

**Retrieval failures: make sure the right chunk reaches the prompt.**

| What went wrong | Fixes | Where the course brings them |
|---|---|---|
| Found, but cut by the budget (12 days late) | Put the right chunks higher, so they fit: a second model that reads the question and each candidate chunk together and orders them again (a **reranker**); split a question with two parts into two searches; a bigger budget, measured as in part 6 | 'Reranking'; 'Follow-up questions and multi-step questions'; this page |
| Ranked 59th: other words than the page (beer) | Rewrite the question before searching ("alcoholic drinks, minimum age"); retrieve more candidates and rerank them; a better or a fine-tuned embedding model | 'Rewrite the question'; 'Reranking'; 'Choosing an embedding model'; 'Fine-tune the search model' |
| Exact names that meaning-search blurs (codes such as WELCOME10, state letters such as RS) | Combine keyword search with search by meaning | 'Keyword search from scratch: BM25'; 'Hybrid search' |
| A page the reader may not see was retrieved (goodwill credit at 20/2000) | Filter the chunks by their audience **before** ranking, using the **metadata** every chunk keeps since 'Chunking' (the facts it carries, such as its page's audience) | 'Keep the vectors in a database' (filters by a field); 'Search that respects permissions' |
| Measuring all of these | The share of questions whose evidence is in the top k (**recall**), on a fixed question set | 'Search scores'; 'Build a golden set' |

One finding goes to the people who write the handbook, not to the engineers: the rule that a buyer must be 18 to receive alcohol lives on a page whose audience is "sellers and staff". Once the search filters pages by audience, customers will never find it. Some retrieval failures are fixed in the documents.

**Generation failures: make the model use what it was given.**

| What went wrong | Fixes | Where the course brings them |
|---|---|---|
| The look-alike rule chosen (cracked phone, missing item) | A prompt that says to use only the chunks and to name the chunk behind each sentence (a **citation**), so the choice of rule is visible and checkable; fewer distractors in the prompt (rerank, then a smaller budget) | 'Grounded answers and citations'; 'Reranking' |
| "Yes ... but no" (T-shirt, missing item) | Reasoning first, decision last; or a thinking model | 'Prompting techniques'; 'Thinking models and choosing a model' |
| A dated change ignored (jacket, May code) | Give the model the date of the case and an instruction to check "since" and "before"; store each rule's start date as metadata of its chunk | 'Grounded answers and citations' (the prompt); 'Smarter chunks' |
| A comparison or a sum done wrong (R$ 25 against R$ 12.50) | Do the arithmetic in code: the model calls a tool | 'Function calling' |
| Measuring all of these | Score every answer with a grader that reads it, on a **golden set** (a fixed set of test questions with checked answers) that holds these traps | 'Look at the answers first'; 'Answer scores'; 'A model as the grader'; 'Hallucinations: measure and reduce' |

**One fix, measured.** 'Grounded answers and citations' came before this one, and its prompt is now the product's default. We ran the twenty questions with it too (`10/1000`, grounded prompt). It got **13 of 20** right. It fixed three generation failures (the T-shirt, the cracked phone, the jacket, each now with a citation of the right section) and broke two answers that were right (the free delivery 2 days late, where it added the R$ 20 code of another row of the table, and "not home", where it left out the 7 days at the post office). It changed **no retrieval failure**: the 12-days-late order was still wrong for the same reason, and the beer question became "I do not know." That is an honest answer, better than a lucky guess from memory, but still no answer, because the rule never reached the model. A prompt works on the generation pile; the retrieval pile needs the search.

### 8. A triage plan for production

When the assistant is confidently wrong in production, the same method works, in this order:

1. **Stop the bleeding if it is serious**: for a wrong promise about money or safety, take the topic out of the assistant's hands (hand it to a person) while you look.
2. **Reproduce it**: the same question, the same index, temperature 0. Without a reproduction, there is nothing to sort.
3. **Read the log**: which chunks were retrieved, at what rank, and which ones went into the prompt. Is the index up to date? The index card of 'The whole RAG pipeline' holds a fingerprint (a short hash) of the documents it was built from.
4. **Sort it with the rule**: evidence missing (retrieval: not found, or cut by the budget, or a page the user may not see) or evidence present (generation).
5. **Collect, then count**: one case is an anecdote. Gather the failures of a week, sort them all, and fix the biggest pile first.
6. **Add every failure to the question set** with its evidence, so that the fix is measured and the failure can never come back unnoticed: the golden set of 'Build a golden set'.

### Key terms

| Term | Meaning |
|---|---|
| **Error analysis** | Reading the failures of a system one by one, describing what went wrong, and counting the kinds, before changing anything |
| **Failure mode** | One kind of way a system fails, with its own cause, such as "the right rule was ranked 59th" |
| **Triage** | Sorting problems into groups so that each group goes to the right fix |
| **Retrieval failure** | A wrong answer whose prompt did not hold the text it needed: not found by the search, or found and cut by the budget |
| **Generation failure** | A wrong answer whose prompt held every piece of the text it needed |
| **Evidence** | The pieces of the documents a right answer needs, written down with each test question |
| **Verdict** | A person's judgment of one answer, right or wrong and why, made with a written rule |
| **Distractor** | A retrieved chunk that is close in meaning to the question but holds another rule, which the model may use by mistake |
| **Look-alike rule** | A rule that reads almost like another one with a different number or case (30 and 90 days) |
| **Recall at k** | The share of questions whose evidence is among the first k search results |

### Common mistakes

- Changing the prompt or the search before reading the failures. Six of our eight failures were generation failures: a new search engine would have fixed one of them.
- Trusting a score on easy questions. 30 of 30 on one-fact questions; 12 of 20 on the questions customers really ask.
- Trusting an automatic check that looks for numbers. It passed 18 answers; 12 were right. It cannot see "Yes ... but no", a wrong reason, or a number from the model's memory.
- Judging answers without a written rule. The same answer gets two verdicts from two moods.
- Writing the hard questions after seeing the failures. Then the test measures the failures you already know. Write them first, and keep them.
- Blaming the model for a retrieval failure. The 12-days-late answer was wrong because the rule was cut by the budget; no prompt can fix that.
- Fixing retrieval failures with a bigger budget alone. `20/2000` saved one, broke two, and leaked the managers' page; the beer rule would need more than half of the handbook.
- Counting a lucky right answer as right. The beer answer had the right decision from the model's memory, and claimed that the handbook says nothing.
- Relying on luck for permissions. The managers' page stayed out at `10/1000` only because its chunk was too big for the space left.
- Reading one failure and generalizing. Count the piles over many failures, then fix the biggest.

### Read more

- Hamel Husain, [*Your AI Product Needs Evals*](https://hamel.dev/blog/posts/evals/) (2024): why looking at your data and your failures comes before any metric.
- Scott Barnett and others, [*Seven Failure Points When Engineering a Retrieval Augmented Generation System*](https://arxiv.org/abs/2401.05856) (2024): a list of RAG failure points from three real systems; compare it with our two piles.
- Nelson F. Liu and others, [*Lost in the Middle: How Language Models Use Long Contexts*](https://arxiv.org/abs/2307.03172) (2023): why a longer context is not always better.
- The paper of this phase: Patrick Lewis and others, [*Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks*](https://arxiv.org/abs/2005.11401) (2020): the retriever and the generator as two parts, the split this page uses.

## Practice

You need **two terminals** (text windows where you type commands): one for the model server, which keeps running, and one for the lab. In both, go to the project folder: `cd ~/orbit`. The index of 'The whole RAG pipeline' must exist (`data/rag/handbook_index.npz`); if not, build it first with `CUDA_VISIBLE_DEVICES=0 uv run python -m orbit.retrieval.pipeline index`.

### 1. Start the model server and read the questions (2 min)

In the first terminal, start the server on GPU 0 (the first graphics card) and wait for `Application startup complete.`:

```bash
CUDA_VISIBLE_DEVICES=0 uv run uvicorn orbit.serving.llm_server:app --port 8000
```

(**uvicorn** is the program that runs the server at door number 8000, the port.) While it starts, open [`labs/035-why-rag-fails/questions.json`](../../labs/035-why-rag-fails/questions.json). Each question has the fields of `evals/handbook_questions.json` plus `trap` (which of the seven traps it aims at) and `evidence` (the page and the phrase of each chunk a right answer needs). Find question 14 and its two pieces of evidence.

### 2. Ask the twenty questions (3 min, while it runs)

The file [`labs/035-why-rag-fails/why_rag_fails.py`](../../labs/035-why-rag-fails/why_rag_fails.py) builds the pipeline exactly as the `ask` command of 'The whole RAG pipeline' does, and asks every question four times: the plain prompt of that iteration at `10/1000`, `20/2000` and `40/4000`, and the grounded prompt of 'Grounded answers and citations' at `10/1000`. For every question it also ranks all 108 chunks, to find where the evidence was. In the second terminal:

```bash
CUDA_VISIBLE_DEVICES=0 uv run python labs/035-why-rag-fails/why_rag_fails.py ask
```

It takes about 7 minutes (80 answers). It prints one line per question for the product's setting; ours began:

```
 1 look-alike    auto right  evidence ranks [5]  in prompt True  'You can return the T-shirt because you changed your mind within the 30-day time limit, as '
 2 look-alike    auto right  evidence ranks [2]  in prompt True  'If you opened your new phone two months after delivery and found the screen cracked, it is'
...
14 two-pages     auto WRONG  evidence ranks [9, 6]  in prompt False  'Since your order arrived 12 days late, it can no longer be cancelled. However, you can ref'
...
20 other-words   auto right  evidence ranks [59]  in prompt False  'The handbook does not mention anything about ordering beer or age restrictions for purchas'
```

(`auto` is the automatic check; `in prompt` says whether every piece of evidence went into the prompt.) While it runs, read the top of the script: the five numbered steps, and the function `triage()`, which is the rule of theory part 4 in ten lines. The answers go into `results.json` (a file in JSON, a plain text format for data), and the pipeline's log lines into `answers.jsonl`, both in the lab's folder, so that the lab's lines are not mixed with the product's log.

### 3. Read three answers in full (3 min)

The command `show` prints one question: the expected answer, where each piece of evidence was ranked, and every answer with every retrieved chunk (`used` or `cut` by the budget):

```bash
uv run python labs/035-why-rag-fails/why_rag_fails.py show 14
```

Ours, the first setting:

```
Q14 (two-pages): My order arrived 12 days late and I paid with boleto. Can I still cancel it, and how do I get my money back?
  evidence: delivery-and-late-deliveries.md#3 (rank 9 of all, 282 tokens) holds 'More than 10 days'
  evidence: returns-and-refunds.md#6 (rank 6 of all, 239 tokens) holds 'A bank transfer to an account in your name'
  smallest budget that keeps the evidence: 1474 tokens

--- 10/1000: 980 context tokens, evidence in prompt: False
Since your order arrived 12 days late, it can no longer be cancelled. However, you can refuse the parcel ...
    1 used 0.748 payments-and-instalments.md#3      Paying with boleto
    2 used 0.695 cancellations.md#3                 When Orbit cancels
    ...
    6 used 0.532 returns-and-refunds.md#6           When and how the money comes back
    7 cut  0.527 payments-and-instalments.md#6      When a payment goes wrong
    8 cut  0.517 cancellations.md#4                 Cancelling part of an order
    9 cut  0.513 delivery-and-late-deliveries.md#3  What Orbit gives back for a late order
```

Find the late rule at rank 9, `cut`, and the same question at `20/2000`, where it is `used` and the answer is right. Then look at `show 7` (the May code: evidence at rank 5, `used`, answer R$ 20: a generation failure) and `show 20` (the beer: the evidence at rank 59, nowhere in the list). Compare each answer with your own verdict: would you have called it right?

### 4. Sort them into piles (2 min)

Open [`labs/035-why-rag-fails/verdicts.json`](../../labs/035-why-rag-fails/verdicts.json): the rule of theory part 3 at the top, then a verdict and a reason for every question and every setting. If you disagree with a verdict, change `"right"` there. Then sort:

```bash
uv run python labs/035-why-rag-fails/why_rag_fails.py triage
```

It needs no model and no graphics card. Ours:

```
setting 10/1000:
  generation                              6  questions [1, 2, 3, 6, 7, 15]
  retrieval: cut by budget                1  questions [14]
  retrieval: not in top k                 1  questions [20]
  right                                  12  questions [4, 5, 8, 9, 10, 11, 12, 13, 16, 17, 18, 19]
  human verdict and automatic check agree on 14 of 20
...
retrieval failures at 10/1000: 2 [14, 20]
  at 20/2000: evidence now in the prompt for 1 [14]; answer now right for 1 [14]; right at 10/1000 but wrong here: [16, 19]
  at 40/4000: evidence now in the prompt for 1 [14]; answer now right for 1 [14]; right at 10/1000 but wrong here: [5, 16, 18, 19]
  10/1000 grounded: wrong at 10/1000 plain but right here: [1, 2, 6]; right at 10/1000 plain but not here: [10, 18]
```

It also writes [`results.md`](../../labs/035-why-rag-fails/results.md), with the table of ranks and budgets and every verdict. Stop the server in the first terminal with Ctrl+C.

### What you built

- **Twenty hard questions** with their evidence, [`labs/035-why-rag-fails/questions.json`](../../labs/035-why-rag-fails/questions.json): five look-alike rules, four dated changes, three tables, three with two rules, one on the managers-only page, two vague, two in other words than the page.
- **A lab that asks, logs and sorts**, [`why_rag_fails.py`](../../labs/035-why-rag-fails/why_rag_fails.py): `ask` (four runs, 80 answers, and the rank of every piece of evidence over all 108 chunks), `show` (one question in full) and `triage` (the rule).
- **Eighty verdicts** with a written rule, [`verdicts.json`](../../labs/035-why-rag-fails/verdicts.json).
- **The numbers for Leo:** 12 of 20 right with the product's setting; of the 8 wrong, **6 generation failures** and **2 retrieval failures** (one cut by the budget, one ranked 59th); the automatic check called 18 right. A bigger budget saved 1 of the 2 retrieval failures and broke 2 right answers (4 at `40/4000`), one of them by leaking the managers' page. The grounded prompt fixed 3 generation failures, broke 2, and changed no retrieval failure.

## Quiz after

Ten questions about what you just did and saw. A few words used in them: a **chunk** is one piece of a handbook page; the **evidence** of a question is the chunks a right answer needs; a **retrieval failure** is a wrong answer whose prompt did not hold the evidence; a **generation failure** is a wrong answer whose prompt held it; the **context budget** is the most tokens the chunks may take in the prompt. Answer all 10, then check them in [Answers: quiz after](#answers-quiz-after).

**1.** An answer is wrong. The log shows that every chunk of its evidence was in the prompt (`used: true`). Which pile does it go to?

- A. Retrieval failure: not in the top k
- B. Generation failure: the model had what it needed and still went wrong
- C. Retrieval failure: cut by the budget
- D. Neither: the automatic check decides

**Your answer:**

**2.** For the order 12 days late paid with boleto, the late-delivery rule was at rank 9 of 108, and the log shows it among the 10 retrieved chunks with `used: false`. Which pile, and why?

- A. Generation failure, because the model wrote the wrong answer
- B. Retrieval failure, not in the top k: the search ranked it too low
- C. Retrieval failure, cut by the budget: the search found it, but ranks 1 to 6 had used 980 of the 1,000 tokens, and its 282 tokens did not fit
- D. Not a failure: the boleto rule was in the prompt

**Your answer:**

**3.** For "I'm 17. Can I order beer from Orbit?", the rule (18 or older) was at rank 59 of 108, and keeping it would need a budget of 8,311 tokens. What is the right fix?

- A. A budget of 8,500 tokens for every question
- B. A prompt that says "think harder"
- C. None: the answer had the right decision, so it was right
- D. Fix the search: the question uses other words than the page ("beer" against "alcoholic drinks"), so rewrite the question before searching, or retrieve more candidates and rerank them

**Your answer:**

**4.** The automatic check passed 18 of the 20 answers of the product's setting; a person reading them found 12 right. Why the gap?

- A. The check looks for the required numbers, and they also appear in answers that contradict themselves, use a wrong reason, or take the number from the model's memory
- B. The person was too strict
- C. The check reads only the first sentence
- D. The check and the person used different questions

**Your answer:**

**5.** Six of the eight wrong answers were generation failures. What does that tell Leo about where to spend effort first?

- A. Buy a better search engine: retrieval is always the problem
- B. On these questions, most failures happen after the right text is found, so improving only the search would fix at most 2 of 8; the prompt and the model's use of the chunks come first
- C. Nothing: eight failures are too few to say anything
- D. Replace the model with the whole handbook in every prompt

**Your answer:**

**6.** At `10/1000` the goodwill question was answered without the managers' page, whose chunk was at rank 6 but did not fit. At `20/2000` the answer quoted "up to R$ 50 per customer within a 30-day period". What is the right fix?

- A. Filter the chunks by their audience before ranking, so a customer's search never sees the managers' page ('Keep the vectors in a database', 'Search that respects permissions')
- B. Keep the budget at 1,000 tokens forever
- C. Ask the model in the prompt not to quote managers' pages
- D. Delete the managers' page from the handbook

**Your answer:**

**7.** `20/2000` (twice the tokens) saved one retrieval failure and still got 12 of 20, the same as `10/1000`. Why?

- A. The model ignores everything after 1,000 tokens
- B. More context also brought more distractors and the managers' page: two answers that were right became wrong, so the gain was cancelled
- C. The bigger budget lowered the temperature
- D. The search returns the same chunks whatever k is

**Your answer:**

**8.** The grounded prompt of 'Grounded answers and citations' got 13 of 20: it fixed the T-shirt, the cracked phone and the jacket, broke two others, and the beer question became "I do not know.". What does that show?

- A. The grounded prompt fixes every kind of failure
- B. Prompts make no difference to RAG
- C. A prompt works on generation failures, and must be measured on the whole set because it fixes some answers and breaks others; it cannot bring a missing chunk, so the retrieval failures stayed
- D. "I do not know." counts as a right answer

**Your answer:**

**9.** One answer read: "Yes, you can still report it ... six weeks is beyond that period, so you may no longer be eligible." What most likely happened, and what helps?

- A. The search brought the wrong page
- B. The budget was too small
- C. The automatic check cut the answer
- D. The model wrote its decision first, before comparing six weeks with 30 days, and the comparison then contradicted it; asking for the reasoning first and the decision last helps

**Your answer:**

**10.** Why did we write the twenty questions, and the evidence of each, **before** asking the pipeline any of them?

- A. Because the pipeline needs the evidence to search
- B. Because the questions file must exist before the index
- C. So that the questions could not be bent towards failures already seen, and so that sorting a wrong answer is a check of the log against the evidence, not an opinion
- D. Because the automatic check reads the evidence

**Your answer:**

**Done?** Check yourself in [Answers: quiz after](#answers-quiz-after).

## Interview questions

After this iteration you can answer these. Pick two, say your answer out loud in under 2 minutes, then compare with the [model answers](#answers-interview-questions) at the end of this page.

A few words appear in almost every question:

- **RAG** (retrieval-augmented generation): find the text that holds the answer first, put it into the prompt, then let the model write the answer from it.
- **Retrieval failure:** the prompt did not hold the text the answer needed. **Generation failure:** it did, and the answer is still wrong.
- **Chunk:** one piece of a document, searched on its own; the **context budget** is the most tokens the chunks may take in the prompt.

### AI engineering

**1. A RAG system gives bad answers. How do you tell whether retrieval or generation is at fault?**

*Think of the log of every retrieved chunk, of knowing which chunk a right answer needs, and of the rule that turns the two into a pile.*

**2. What are the common failure points of a RAG system, and how do you debug them?**

*Think of the stages (documents, chunks, search, budget, prompt, model) and of what went wrong at each one on our handbook.*

**3. Your RAG assistant is confidently wrong in production. What is your triage plan?**

*Think of stopping harm first, reproducing, reading the log, sorting, counting, and making sure the failure is tested from then on.*

**4. Would you fix retrieval failures by putting more chunks into the prompt?**

*Think of what `20/2000` saved, what it broke, and what the question ranked 59th would need.*

**5. Your RAG system scores 100% on its test set. What do you do next?**

*Think of why the thirty questions were easy, and of the seven traps.*

### From the question banks

The folder [questions/](../../questions/) holds three lists of interview questions, with an estimate of how often each one is asked: **AI** (AI engineering), **DE** (data engineering) and **ML** (machine learning engineering). The number is the question's number in its list. This iteration prepares you for the questions below. Ask yourself each one. The last column says where on this page the answer is.

| Bank | Question | Where the answer is |
|---|---|---|
| AI 17 | The common failure points of a RAG system, and how to debug them | [Interview question 2](#answers-interview-questions), [Theory, parts 5 and 7](#5-what-we-found) |
| AI 18 | Is it the retriever or the generator? How to tell | [Interview question 1](#answers-interview-questions), [Theory, part 4](#4-two-piles-the-triage-rule) |
| AI 50 | The RAG assistant is confidently wrong in production: a triage plan | [Interview question 3](#answers-interview-questions), [Theory, part 8](#8-a-triage-plan-for-production) |

## Finish

1. Add a row for this iteration to the [progress table](../README.md#progress), with your two quiz scores and the date, for example:

```
| 035 | [Why RAG fails](phase-03-rag-basics/035-why-rag-fails.md) | Lab | 7/10 | 9/10 | 2027-01-27 |
```

2. Add what you measured to the [scoreboard](../../docs/scoreboard.md), with your own numbers from steps 2 and 4 of the practice (put the next free number in the first column):

```
| N | 035 · Why RAG fails | Orbit's RAG pipeline (top 10 within 1,000 tokens, plain prompt, Qwen3-8B) on 20 hard handbook questions, every answer read | 12/20 right; of 8 wrong: 6 generation failures, 2 retrieval failures (1 cut by the budget, 1 ranked 59th of 108); automatic check said 18/20 | 20/2000: 12/20 (saved 1, broke 2, leaked the managers' page); 40/4000: 11/20; grounded prompt at 10/1000: 13/20 (fixed 3, broke 2, no retrieval failure fixed) | `uv run python labs/035-why-rag-fails/why_rag_fails.py ask` (model server running), then `triage` |
```

3. Update the counts in the README (how many iterations you have finished, how ready you are for each interview, how far the next milestone is):

```bash
uv run python scripts/build_roadmap.py
```

4. Save a snapshot of your work in git (the project's history) and upload it:

```bash
git status
git add -A
git commit -m "Iteration 035: why RAG fails"
git push
```

## Answers

Open each part only after you have answered its questions.

### Answers: quiz before

**1. D.** Taught in 'The whole RAG pipeline'. A chunk that was found but skipped by the budget (`used: false`) points to a setting; a chunk that was never found points to the search. Without the skipped ones in the log, both look the same: "the chunk was not in the prompt". This page's triage rule uses exactly that difference to split retrieval failures into "cut by the budget" and "not in the top k".
*Why not the others:* A: size does not make a log easier to search. B: JSON Lines can hold any record you write; it is our choice to write them all. C: each question is searched on its own.

**2. C.** Taught in 'The whole RAG pipeline'. The first call loads the embedding model and the index and wakes the server: about 10 s, against about 1.7 s for an ordinary answer. Counting it would make the first question look slow and spoil the median. This lab warms up the same way before its 80 answers.
*Why not the others:* A: the server answers the first question; it is only slower. B: the pipeline has no cache of answers. D: the fingerprint check of the index is a separate step, done when the pipeline starts.

**3. A.** Taught in 'The whole RAG pipeline'. k = 10 is how many candidates the retriever brings; 1,000 is the budget in tokens that the kept chunks may take, filled best first. This page also tries `20/2000` and `40/4000`.
*Why not the others:* B: the setting is about the context of one answer, not traffic. C: chunks, not pages, and the budget is in tokens, not words. D: chunks are never cut by the budget; a chunk that does not fit is skipped whole.

**4. A.** Taught in 'The whole RAG pipeline'. Two chunks from different pages scored 0.639 and 0.638: a tiny difference decided the order. The search's scores are close, so the first chunk is not always the right one, and the model gets several. This page shows the other side: several chunks also bring look-alike rules, which the model can pick by mistake.
*Why not the others:* B: a close score means close in meaning, not the same content: one was about return costs, the other about large items. C: close cosines are normal for texts on similar topics. D: no cosine guarantees the answer; 'Search by meaning in NumPy' found no threshold that works.

**5. B.** Taught in 'Chunking'. page@3 counts any chunk of the right page, for example the first section of *Returns and refunds*, even when the answer sits in another section. answer@5 also checks that the chunk holds the answer's words. This page goes one step further: its evidence names the exact phrase each needed chunk must contain.
*Why not the others:* A: more results make a test easier, not stricter. C: answer@5 looks at the chunks, not at the model. D: it looks at the first five.

**6. C.** Taught in 'Embeddings: meaning as numbers'. The 30-day rule and the same sentence with 90 days got 0.987, higher than "refund" and "money back" (0.801) and "can" against "cannot" (0.814); "refund" and "kettle" got 0.493. Embeddings barely see numbers. That is why this page's search brought the 90-day rule and the 30-day rule together, and the model sometimes picked the wrong one.
*Why not the others:* A: 0.801. B: 0.814. D: 0.493, the lowest of the four.

**7. B.** Taught in 'Embeddings: meaning as numbers'. One word that flips the meaning moves the vector very little, so "can be returned" and "cannot be returned" look alike to the search. A search by meaning can bring the rule with the opposite answer, and only the model, reading the words, can tell them apart.
*Why not the others:* A: every embedding model behaves this way to some degree; it is a known limit, not a broken model. C: chunking does not decide which rule applies. D: they were embedded; their vectors are close.

**8. B.** Taught in 'Prompting techniques'. A model writes one token after another; once it has written "REFUND", the reasoning that follows can only defend it. With the reasoning first, every step is written before the decision, and the decision can use them. This page saw the opposite case: "Yes, you can still report it ... six weeks is beyond that period".
*Why not the others:* A: the program read the last line, the fixed `ANSWER:` line. C: the position of a line does not change its cost. D: models can write a decision first; that is the problem.

**9. D.** Taught in 'Prompting techniques'. The reasoning is text written by the model, with the same weaknesses as any other text; arithmetic is one of them. Code counts days exactly, and the model gets the result ('Function calling' builds this). On this page, "two months is past 90 days" and "R$ 12.50 is larger than R$ 25" are such slips.
*Why not the others:* A: longer reasoning is still the same kind of text, with the same slips. B: a higher temperature makes the answers more random, not more exact. C: examples help the format of the reasoning, not the counting itself.

**10. D.** Taught in 'What RAG is, and the simplest one'. Facts that the model lacks come in through RAG; fine-tuning changes how the model behaves (its format, tone, a narrow skill), and it learns new facts poorly. Several generation failures of this page are about behaviour (contradicting itself, ignoring a date), but the first fixes to try are cheaper: the prompt and the order of reasoning.
*Why not the others:* A: missing facts call for RAG. B: a rule that changes needs a document edit, not a new training run. C: a fine-tuned model cannot show its source; RAG can.

### Answers: quiz after

**1. B.** That is the rule of theory part 4: every piece of evidence in the prompt and a wrong answer means the model had what it needed. Examples: the May code (evidence at rank 5, `used`, answer R$ 20) and the cracked phone (the 90-day rule at rank 2, `used`, answer "too late").
*Why not the others:* A and C: both kinds of retrieval failure mean that a piece of evidence was missing from the prompt. D: the automatic check passed five of the six generation failures; the pile comes from the log, not from the check.

**2. C.** The chunk was among the 10 retrieved, so the search found it. Ranks 1 to 6 used 980 tokens, none of the next four chunks fitted into the 20 tokens left, and the late rule (rank 9) was one of them. The model answered from the rules about shipped orders, "it can no longer be cancelled". At `20/2000` it was kept and the answer was right.
*Why not the others:* A: the model never saw the late rule, so it cannot be blamed for not using it. B: "not in the top k" means a rank above k; rank 9 is inside the top 10. D: one piece of evidence was in the prompt, but a right answer needs both.

**3. D.** Rank 59 means the search did not see the connection between "beer" and the table of alcoholic drinks. A budget large enough to keep it (8,311 tokens) is more than half of the whole handbook (14,827 tokens), which is long context, not retrieval. Rewriting the question ("alcoholic drinks, minimum age"), retrieving many candidates and reranking them, or a better embedding model are the fixes ('Rewrite the question', 'Reranking', 'Choosing an embedding model').
*Why not the others:* A: that pays for 8,500 tokens on every question to save one. B: the model never saw the rule; thinking cannot produce it (with the grounded prompt it said "I do not know."). C: the answer claimed the handbook says nothing about age, which is false, and took "18" from its memory of Brazilian law: right by luck.

**4. A.** The check passes an answer that contains every required number or phrase. "30" appears in "you can return ... no longer eligible", "90" in "the 90-day limit has passed" for two months, "25" in an answer that ends with R$ 12.50, "18" in an answer from memory. Reading the answers found six such cases. The evaluation phase builds checks that read the meaning ('Answer scores', 'A model as the grader').
*Why not the others:* B: each verdict follows the written rule, and the reasons are in `verdicts.json` for anyone to check. C: the check searches the whole answer. D: both judged the same 20 answers.

**5. B.** A search fix can only fix retrieval failures, 2 of the 8. The six generation failures had the right chunk in the prompt: the prompt (citations, reasoning first, dates), fewer distractors and tools for arithmetic are the fixes. Error analysis exists to find this out before spending money.
*Why not the others:* A: here retrieval was the smaller pile. C: eight failures are few for exact percentages, but 6 against 2 is enough to choose where to look first, and the set will grow. D: the whole handbook would not fix a model that picks the look-alike rule; more context brought more distractors.

**6. A.** The managers' page stayed out at `10/1000` by luck: its chunk was too big for the space left. A metadata filter by audience removes it from a customer's search, whatever the budget ('Keep the vectors in a database' adds filters by a field, 'Search that respects permissions' builds it for real). Rules about who may see what are enforced by systems, not by prompts.
*Why not the others:* B: the next change of a chunk's size or of the budget would leak it again. C: a prompt is a request, not a lock, and injection can undo it. D: managers need the page; the assistant must not show it to customers.

**7. B.** The boleto order became right; the goodwill question leaked the managers' page; the Manaus answer added a false rule about fees. More chunks bring more look-alike rules and more pages that should not be there. At `40/4000` four right answers broke. A budget is measured in both directions.
*Why not the others:* A: the model used chunks beyond 1,000 tokens: that is where the leak came from. C: the temperature stayed 0. D: k decides how many chunks come back: 20 instead of 10.

**8. C.** The grounded prompt changed how the model used the chunks: it cited the right sections for the T-shirt, the phone and the jacket. It also added the R$ 20 code of another row to a 2-days-late order and left out the 7 days at the post office. The two retrieval failures did not change: the late rule was still cut, and the beer rule still missing; for the beer, it said "I do not know.", honest but not an answer.
*Why not the others:* A: no retrieval failure was fixed, and two answers broke. B: three answers changed for the better and two for the worse. D: an abstention is safe, but the handbook holds the answer, so it is not right.

**9. D.** A model writes one token after another; "Yes" came before the comparison of six weeks (42 days) with 30 days, and the comparison then disagreed. The right chunk was at rank 1, in the prompt: a generation failure. Reasoning first and the decision last ('Prompting techniques'), or a thinking model, help; the grounded prompt fixed the same pattern for the T-shirt but not here.
*Why not the others:* A: the 30-day rule for missing items was at rank 1. B: it was in the prompt. C: the check does not change answers; it passed this one.

**10. C.** Questions written after seeing failures measure the failures you already know, and make the system look worse or better at will. The evidence written in advance lets the rule decide each pile from the log, with no room for "I think the search was fine". The two files were kept unchanged after the first run.
*Why not the others:* A: the search uses only the question; the evidence is used afterwards, to sort. B: the index is built from the handbook alone. D: the automatic check uses `must_contain`, not the evidence.

### Answers: interview questions

#### 1. A RAG system gives bad answers. How do you tell whether retrieval or generation is at fault?

- **Log every retrieved chunk** for every answer: its rank, its score, and whether it went into the prompt. Without that, the only evidence is the bad answer.
- **Know what a right answer needs.** For a test question, write down its evidence (the chunk or chunks, as a page and a phrase) before running. For a production case, find it by hand once.
- **Apply one rule:** if every piece of evidence was in the prompt and the answer is wrong, it is a **generation failure**; if a piece was missing, a **retrieval failure**, split into "not in the top k" (the search) and "found but cut by the budget" (a setting). A chunk the user may not see in the prompt is a retrieval failure too.
- **Confirm by swapping:** put the right chunk into the prompt by hand; if the answer becomes right, it was retrieval. Or keep the prompt and change only the model or the prompt template; if it becomes right, it was generation.
- **Our numbers:** 20 hard handbook questions, 8 wrong: 6 generation (the right rule in the prompt next to its look-alike), 2 retrieval (one cut by a 1,000-token budget at rank 9, one ranked 59th of 108). The automatic check that looks for numbers had called 6 of the 8 right, so read the answers too.

#### 2. What are the common failure points of a RAG system, and how do you debug them?

Go through the stages, with an example for each:

- **The documents:** the answer is missing, outdated, contradicted elsewhere, or on a page with the wrong audience (our rule for buying alcohol sits on a page for sellers).
- **Chunking:** a cut in the middle of a rule loses it (in 'Chunking', a cut inside "1 March 20|26" lost the fee).
- **The search:** the question uses other words than the page (beer against alcoholic drinks, rank 59), or exact names that a search by meaning blurs (codes, state letters). Fixes: rewriting the question, hybrid search, reranking, a better embedding model.
- **The budget:** the right chunk is found but dropped (rank 9, cut at 1,000 tokens), or too much context brings distractors.
- **Permissions:** a page the user may not see reaches the prompt (our managers' page at `20/2000`).
- **The generator:** a look-alike rule chosen, a dated change ignored, a comparison done wrong, a decision written before the reasoning, a guess when nothing fits.
- **The check:** an automatic grader that passes wrong answers.

Debug with the log and the two piles; count the piles over many failures, fix the biggest; add every failure to the question set.

#### 3. Your RAG assistant is confidently wrong in production. What is your triage plan?

1. **Limit the harm:** if it is about money, safety or privacy, hand that topic to people, or show a warning, while you look.
2. **Reproduce:** same question, same index version, temperature 0. Check the index card: is it built from the current documents?
3. **Read the log:** which chunks, which ranks, which ones were used.
4. **Sort:** evidence missing (retrieval: not found, cut by the budget, or a forbidden page) or present (generation). Swap in the right chunk by hand to confirm.
5. **Look for the pattern:** gather similar failures (a week of thumbs-down answers, or a set of hard questions like our twenty), sort them all, and count. Ours: 6 generation, 2 retrieval.
6. **Fix the biggest pile, measure on the whole set,** in both directions: our grounded prompt fixed 3 answers and broke 2; a bigger budget fixed 1 and broke 2.
7. **Keep the case:** add it with its evidence to the golden set, so the gate of every later change catches it. Tell the people affected what was wrong.

#### 4. Would you fix retrieval failures by putting more chunks into the prompt?

- **Sometimes, and only after measuring.** It fixes "found but cut by the budget": our 12-days-late question needed 1,474 tokens and became right at `20/2000`.
- **It does not fix "not found".** Our beer rule was ranked 59th; keeping it needed 8,311 tokens, more than half of the handbook. That is long context, at a cost on every question.
- **It has costs:** twice or four times the input tokens on every answer, a little more time, and more distractors. On our twenty questions `20/2000` broke two right answers and leaked a managers-only page; `40/4000` broke four.
- **Better:** put the right chunk higher (reranking: retrieve 50, rerank, keep a small budget), rewrite the question, split multi-part questions into several searches, and filter forbidden pages before ranking.

#### 5. Your RAG system scores 100% on its test set. What do you do next?

- **Suspect the test set.** Ours had thirty questions, each one fact in one chunk, in the handbook's own words: 30 of 30.
- **Write harder questions the way users ask them,** before running them: look-alike rules, dated changes, facts in tables, two rules at once, pages with restricted audiences, vague words, other words than the page. Ours scored 12 of 20 at once.
- **Write the evidence of each,** so failures sort themselves into retrieval and generation.
- **Read the answers,** not only the automatic score: ours said 18 of 20.
- **Take questions from real traffic** (logs, support tickets, thumbs-down answers), and keep growing the set ('Build a golden set').

<!-- nav:start -->
**Previous:** [034 · Keep the vectors in a database](034-keep-the-vectors-in-a-database.md) · **Next:** [036 · Drill: build a RAG from an empty file](036-drill-build-a-rag-from-an-empty-file.md) · [Phase 03: Ask the documents](README.md) · [Roadmap](../../ROADMAP.md)

**Next milestone:** *A model learns with ten lines of math that you wrote yourself.* (Gradient descent by hand, in 19 iterations)
<!-- nav:end -->
