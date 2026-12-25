# 030 · Search by meaning in NumPy

`AI` · `Build` · [Phase 03: Ask the documents](README.md) · 30 minutes

**Goal:** build the smallest search engine by meaning: turn every handbook page into a vector once, turn the question into a vector, compare it with every page in one line of NumPy, and return the closest five. Measure it against the keyword search on the same thirty questions, and time it on 19 pages and on a million made-up vectors.

**You will learn:** what nearest-neighbor search and brute-force search are; how one matrix-vector product gives every similarity at once; how to take the top-k results without sorting everything; what vectorization is and why it is thousands of times faster than a Python loop; broadcasting and views, the two NumPy ideas interviewers ask about; why nearest-neighbor search is a linear layer in disguise; what brute force costs at a million vectors; and where search by meaning beats keywords, and where it loses.

**Words you need first:**

- **Embedding:** a list of numbers that stands for the meaning of a text, made by an **embedding model** (a neural network trained for this). Texts with a similar meaning get lists that point in similar directions ('Embeddings: meaning as numbers').
- **Vector:** a list of numbers, such as (0.6, 0.8). Its **length** is the square root of the sum of its numbers squared: √(0.36 + 0.64) = 1.
- **Cosine similarity:** how close the directions of two vectors are, from −1 (opposite) to 1 (the same). For vectors of length 1 it equals the **dot product**: multiply the numbers pair by pair and add up the products. 'Embeddings: meaning as numbers' works it out by hand.
- **Keyword search:** our first retriever, which ranks pages by the words they share with the question ('What RAG is, and the simplest one'). It put the right page first for 25 of the 30 handbook questions.
- **Top-k:** the k results with the highest scores; k = 5 gives the best five.
- **Big O:** how the work of a program grows with the size of its input: O(n) grows in step with n, O(n log n) a little faster ('Drill: count things with Python').

> **From Ines, product manager of the assistant:** Our customers do not write like our handbook. They type "can I pay a bit each month?", and the handbook says "instalments"; the keyword search then picks a page by the alphabet. I want a search that understands what people mean, not which words they use. Show me on the same thirty questions whether it is really better, and tell me whether it still works when we have a million pieces of text instead of nineteen pages.

## How to use this page

Everything for this iteration is on this one page. Work from top to bottom, and do not look at the answers before you have answered.

| Step | What you do | Time |
|---|---|---|
| [Quiz before](#quiz-before) | Answer 10 questions about earlier iterations, then check them | 5 min |
| [Theory](#theory) | Read the ideas behind this iteration | 5 min |
| [Practice](#practice) | Read the twenty lines, search by meaning, compare with keywords, time a million vectors | 10 min |
| [Quiz after](#quiz-after) | Answer 10 questions about what you did, then check them | 5 min |
| [Interview questions](#interview-questions) | Answer two out loud, then compare with the model answers | 5 min |
| [Finish](#finish) | Write down your scores and what you measured, and save your work | 2 min |
| [Answers](#answers) | All the answers, at the end of the page | |

## Quiz before

All 10 questions come back to what earlier iterations taught: the keyword search and the RAG of 'What RAG is, and the simplest one' (this iteration replaces its search), big O and the top k from 'Drill: count things with Python' (this iteration takes the top k of a million scores), brute force from the drill on two sum, and two older ideas that come back here in a new form: the sequential scan of a database and the embedding table inside a language model. Each one is marked *review* with the iteration it comes from. Write your answer on the **Your answer** line under each question, or run `uv run python scripts/quiz.py 030` to answer by clicking. Answer all 10 first, and only then check them in [Answers: quiz before](#answers-quiz-before) at the end of this page.

A few words used below: the **handbook** is Orbit's invented book of rules, nineteen pages in `docs/handbook/`; a **retriever** is the part of a RAG system (retrieval-augmented generation: find the text first, then let the model answer from it) that finds the text.

**1.** *(review: 'What RAG is, and the simplest one')* Our keyword search does **stemming** (cutting words to a common root so that their forms match). What exactly does it do to "refunds" and "days"?

- A. It replaces them with synonyms from a dictionary: "money back" and "time"
- B. It removes them, because they are stop words
- C. It turns every word into its dictionary form, the way "went" becomes "go"
- D. It removes one final "s" from words longer than three letters: "refund" and "day"

**Your answer:**

**2.** *(review: 'What RAG is, and the simplest one')* The keyword score of a page is score = |Q ∩ P| + |Q ∩ T|: the question words found in the page, plus the question words found in its title. The question words are Q = {pix, code, valid}. A page contains all three words, and its title contains "code". What is its score?

- A. 3
- B. 4
- C. 5
- D. 6

**Your answer:**

**3.** *(review: 'What RAG is, and the simplest one')* *Returns and refunds*, the longest page of the handbook, was among the keyword search's top three for 16 of the 30 questions. Why?

- A. Its title counts twice for every question
- B. A long page contains more different words, so it shares some words with almost any question
- C. The search sorts long pages first when scores are equal
- D. Most of the 30 questions are about refunds

**Your answer:**

**4.** *(review: 'What RAG is, and the simplest one')* When is sending the whole document collection with every question (a **long context**) a sensible choice instead of a search?

- A. When all the documents fit comfortably into the context window, everyone may read all of them, and the questions are few (Anthropic's guide draws the line near 200,000 tokens)
- B. Whenever the model's context window is larger than the documents, whatever the number of questions
- C. Never: a search is always cheaper and more accurate
- D. Only when the documents change every day

**Your answer:**

**5.** *(review: 'Drill: count things with Python')* To keep the 10 biggest of 155,155 counts, a program keeps a **heap** (a list kept in an order where the smallest item is always at position 0) of at most 10 items. What sits at position 0, and why does that make the method fast?

- A. The biggest count so far, so the answer is ready at any moment
- B. The weakest of the ten best so far: each new count is compared with it once, and almost all of them are thrown away after that one comparison
- C. The first count that was read, so the order of the file is kept
- D. A random count, so that equal counts are treated fairly

**Your answer:**

**6.** *(review: 'Drill: count things with Python')* log₂ 1,000,000 ≈ 20. About how many steps does an O(n log n) method, such as sorting, take for n = 1,000,000 items?

- A. About 20
- B. About 1 million
- C. About 20 million
- D. About a million million (10¹²)

**Your answer:**

**7.** *(review: 'Indexes and query plans')* A table has no index on the column of a filter. How does PostgreSQL find the rows that pass the filter?

- A. It asks the client which rows to read
- B. It builds an index first, then uses it
- C. It reads every page of the table and checks every row: a **sequential scan**
- D. It reads a random sample of the pages and estimates the answer

**Your answer:**

**8.** *(review: 'Drill: two numbers that add up')* In a coding round (an interview where you solve a puzzle while an engineer watches), why say the **brute force** (trying every possibility) first, with its complexity, before your better idea?

- A. Because the interviewer always wants the slowest solution
- B. Because brute force is usually fast enough, so there is no need for a better idea
- C. To fill the time while you think of the real answer
- D. It shows you understood the task, it is the baseline the better idea must beat, and it is the reference your tests can compare the fast version with

**Your answer:**

**9.** *(review: 'How a language model works')* What does the **embedding** step at the start of Qwen3-8B do?

- A. It turns each token number into a vector of 4,096 learned numbers, one row of a table per token; tokens with similar meanings get similar vectors
- B. It cuts the text into tokens
- C. It turns the last vector into one score for each possible next token
- D. It lets each token take in information from the tokens before it

**Your answer:**

**10.** *(review: 'What RAG is, and the simplest one')* A RAG system has a half that runs before any question and a half that runs for every question. Which of these belongs to the first half?

- A. Clean the documents, cut them into pieces and make the pieces searchable (an index)
- B. Find the best pieces for the question
- C. Put the pieces and the question into the prompt
- D. Let the model write the answer from the pieces

**Your answer:**

**Done?** Check yourself in [Answers: quiz before](#answers-quiz-before), then come back and read the theory.

## Theory

How the pages and the question become vectors, how one multiplication compares the question with every page, how to keep the best five, why NumPy is thousands of times faster than a Python loop, what brute force costs at a million vectors, and what we measured on the handbook. Every new word is explained the first time it appears.

### 1. From shared words to shared meaning

The keyword search of 'What RAG is, and the simplest one' sees only exact words. "Can I pay later, a bit each month?" shares the words "pay", "later" and "month" equally with three pages, and the page about instalments wins only by the alphabet. **Search by meaning** (also called **semantic search**; "semantic" means "about meaning") compares meanings instead: it turns the question and every page into embeddings, and ranks the pages by how close their vectors point to the question's vector.

Our embedding model is **Qwen3-Embedding-0.6B**: 0.6 billion learned numbers (parameters), 1.2 GB on disk in `~/models/Qwen3-Embedding-0.6B`, released by the Qwen team under the Apache 2.0 license (which allows use in a company product), reading up to 32,768 tokens and giving vectors of **1,024 numbers**. It is the small member of a family whose largest model was first on the MTEB multilingual leaderboard (a public ranking of embedding models) in June 2025, says its model card. On our graphics card it runs in fp16 (16-bit numbers, since the V100 has no bf16) and needs about 1.5 GB of memory.

**Questions and documents are embedded differently.** A question and the page that answers it do not look alike: "How long is a Pix QR code valid?" is short and asks; the page is long and states. The model was trained to handle this: its model card asks to put an **instruction** in front of every question, and nothing in front of documents:

```
Instruct: Given a web search query, retrieve relevant passages that answer the query
Query:How long is a Pix QR code valid at Orbit?
```

The instruction tells the model "this text is a question looking for an answer", so it places the question's vector near the vectors of answers, not near other questions. The card says instructions usually add 1% to 5% on its benchmarks. On our thirty questions we tried the card's instruction, no instruction, and one written for our case ("Given a customer's question, retrieve the page of the company handbook that answers it"): all three put exactly the same pages first. The scores moved (the best cosine of a typical question went from 0.655 without an instruction to 0.661 with the card's and 0.700 with ours), the order did not. We keep the card's instruction: it is what the model was trained with.

Our code for this is [`src/orbit/retrieval/embeddings.py`](../../src/orbit/retrieval/embeddings.py), the **embedding wrapper** (a small class around the model that the rest of the product uses):

- `Embedder()` loads the model **once** per program, on the first use, and reuses it.
- `embed_queries(texts)` puts the instruction in front; `embed_documents(texts)` does not.
- Both return a NumPy array of float32 numbers (32-bit, 4 bytes each), one row per text, every row **normalized** (divided by its length, so its length is 1).
- `embed_documents` keeps a **cache** (a store of results already computed): a file `data/embeddings/Qwen3-Embedding-0.6B.npz` that maps a **hash** of each text (a short fingerprint: the same text always gives the same 64 characters) to its vector. A page embedded once is never embedded again until its text changes. The model's name is part of the hash, so the vectors of two different models are never mixed. Embedding our 19 pages took 0.65 s, loading the model 17 s; reading them from the cache takes a few milliseconds. 'Chunking' will embed thousands of pieces, many of them again and again, which is why the cache is there from the start.

### 2. Nearest-neighbor search, by brute force

**Nearest-neighbor search** means: given a question's vector, find the stored vectors closest to it. "Neighbor" because close vectors are like houses on the same street. **k-nearest neighbors** (kNN) are the k closest. The simplest way to find them is **brute-force search**: compare the question with **every** stored vector, no shortcut. It is exact (it never misses the true nearest), and its work grows in step with the number of vectors: O(n) comparisons per question.

The comparison is the cosine similarity. A one-line reminder (worked out in 'Embeddings: meaning as numbers'): cos(a, b) = (a · b) / (|a| × |b|), read "the dot product of a and b, divided by the length of a times the length of b". Our vectors all have length 1, so the division is by 1 × 1 and the cosine **is** the dot product. That is why the wrapper normalizes every vector: it turns the cosine into the cheapest operation there is.

Now put the stored vectors into a **matrix** (a table of numbers), one vector per row: for the handbook 19 rows of 1,024 numbers, shape (19, 1024). Multiplying this matrix by the question's vector q is a **matrix-vector product**, written M q (in NumPy `M @ q`). It gives one number per row:

> s_i = M_i1 × q_1 + M_i2 × q_2 + ... + M_id × q_d

Read it as: "score number i is the dot product of row i with the question: multiply the first numbers, the second numbers, and so on up to the d-th, and add everything up". Here i is the number of the row (the page), d the dimension (1,024), M_ij the j-th number of row i, and q_j the j-th number of the question. So **one** product gives the cosine of the question with every page at once.

**A worked example with vectors of two numbers.** Three pages, already of length 1: *Refunds* (0.6, 0.8), *Rides* (1, 0), *Stars* (0, 1). The question: (0.8, 0.6).

| Row | Page | Dot product with (0.8, 0.6) | Score |
|---|---|---|---|
| 1 | Refunds (0.6, 0.8) | 0.6 × 0.8 + 0.8 × 0.6 | **0.96** |
| 2 | Rides (1, 0) | 1 × 0.8 + 0 × 0.6 | 0.80 |
| 3 | Stars (0, 1) | 0 × 0.8 + 1 × 0.6 | 0.60 |

The scores (0.96, 0.80, 0.60) are exactly `M @ q`, and the top 2 are *Refunds* and *Rides*. Our real search is this with 19 rows of 1,024 numbers. Its core, in [`src/orbit/retrieval/vector_search.py`](../../src/orbit/retrieval/vector_search.py):

```python
def normalize(vectors):
    vectors = np.asarray(vectors, dtype=np.float32)
    lengths = np.linalg.norm(vectors, axis=-1, keepdims=True)  # one length per row
    return vectors / np.where(lengths == 0, 1, lengths)  # a row of zeros stays zeros


def top_k(scores, k):
    k = min(k, len(scores))
    if k <= 0:
        return np.empty(0, dtype=np.int64)
    best = np.argpartition(-scores, k - 1)[:k]  # the k best, in no order: O(n)
    return best[np.argsort(-scores[best], kind="stable")]  # sort only those k


def search(matrix, query, k=5):
    scores = matrix @ query  # one matrix-vector product: n cosines
    rows = top_k(scores, k)
    return rows, scores[rows]
```

Around it, the class `VectorIndex` keeps the matrix and the **items** the rows stand for (here page names; in 'Chunking' pieces of pages with their facts), normalizes whatever it is given, searches, and saves itself to one file and back. That file is the "NumPy file in memory" that 'Keep the vectors in a database' will later move into PostgreSQL.

### 3. The top k without sorting everything

The product gives n scores; we want the k best. Sorting all of them costs O(n log n). But we throw away all but five, so most of that work is wasted, as 'Drill: count things with Python' found for the top ten of a log.

**`np.argpartition(x, k - 1)`** returns the positions of x rearranged so that the k smallest values come first, **in no particular order**, and everything after them is at least as large. It works like a quickselect: pick a value, put the smaller ones on its left and the larger ones on its right, and continue only in the side that holds position k − 1. On average that is O(n) steps. We want the largest scores, so we partition `-scores` (minus turns the largest into the smallest). Then we sort only the k winners: O(k log k), nothing for k = 5. "Arg" in the name means it returns positions (row numbers), not the values, which is what we need to know which pages won.

It is the NumPy cousin of the heap of 'Drill: count things with Python': the heap is the way in plain Python, argpartition the way when the scores are already a NumPy array.

Measured on a million scores (practice, step 5): sorting everything **60.5 ms**, argpartition **6.6 ms**, nine times less. On 20 scores the order flips (0.006 ms against 0.015 ms) because argpartition has a fixed cost to start, but at that size nothing matters.

`kind="stable"` asks for a stable sort: equal scores keep their row order, so a tie is settled the same way on every run. (Ties between real embeddings are rare; the keyword search had three among its 25 wins.)

### 4. Vectorization, broadcasting and views

**Vectorization** means doing one operation on a whole array at once, in compiled code, instead of writing a Python loop over its elements. `matrix @ query` is vectorized; this is not:

```python
scores = []
for row in rows:  # one row (a list of 1,024 floats) at a time
    total = 0.0
    for a, b in zip(row, query):
        total += a * b  # one multiplication and one addition at a time
    scores.append(total)
```

Measured on 10,000 vectors of 1,024 numbers: this pure Python loop **421 ms**, `matrix @ query` **0.076 ms**: 5,540 times faster for the same numbers (a check in the script confirms both give the same scores). Why so much?

- **The interpreter.** Python runs each `a * b` as a separate step: look up what `a` is, check its type, find how to multiply that type, make a new number object (24 bytes) for the result. That is tens of nanoseconds of bookkeeping for one multiplication. NumPy runs one loop written in C, which knows in advance that every item is a 4-byte float32.
- **Memory.** A NumPy array keeps its numbers side by side in one block, like eggs in a carton. A Python list keeps pointers to number objects scattered in memory, like a list of addresses you must visit.
- **The processor.** NumPy's compiled loops use instructions that multiply 8 float32 numbers at once (our Xeon E5-2698 v4 has AVX2, 256-bit wide), and the matrix product is handed to **OpenBLAS** (a library of fast linear algebra), which splits the rows over many processor cores. With one thread the product of a million vectors took **312 ms**; with all of them **76 ms**.

A middle way, a Python loop over the rows with NumPy's dot product inside (`[np.dot(row, query) for row in matrix]`), took **1,319 ms** for a million vectors against 76 ms: each of the million calls still pays the interpreter's bookkeeping once.

**Broadcasting** is how NumPy combines arrays of different shapes without a loop. Shapes are compared from the right; two sizes fit when they are equal or one of them is 1 (or missing), and the smaller array is then used again and again along that direction, as if it were copied, without making the copies. Two examples from our code:

- `matrix - query`: shape (4, 3) minus shape (3,). The 3s match; the query has no first size, so it is used for each of the 4 rows. Result: (4, 3), the query subtracted from every row.
- `vectors / lengths` in `normalize`: shape (n, 1024) divided by shape (n, 1). The n's match; the 1 is stretched over the 1,024 columns, so every row is divided by its own length. `keepdims=True` is what keeps the lengths as a column (n, 1); without it they would have shape (n,), and NumPy would try to match n with 1,024 from the right and fail (or, worse, silently divide by the wrong numbers when n happens to equal the dimension).

**The trap of broadcasting** is the hidden array it builds. Euclidean distance (the straight-line distance) to every stored vector, written by broadcasting, is `((matrix - query) ** 2).sum(axis=1)`. It is correct, and for a million vectors it first built a new array of 4.1 GB for `matrix - query`, squared all of it, and only then summed: **2,897 ms**, 38 times slower than the product, and the program's memory peaked at about 8 GB instead of the 4.1 GB of the matrix. The fix is algebra:

> |a − b|² = |a|² + |b|² − 2 (a · b)

Read it: "the squared distance between a and b is the squared length of a plus the squared length of b minus twice their dot product". For vectors of length 1 it becomes |a − b|² = 2 − 2 cos(a, b). Example: a = (0.6, 0.8), b = (1, 0). Directly: (0.6 − 1)² + (0.8 − 0)² = 0.16 + 0.64 = 0.8. By the formula: 2 − 2 × 0.6 = 0.8. So for normalized vectors, Euclidean distance and cosine give **the same order** of neighbors, and both come out of the one matrix-vector product. For vectors of any length, the distances are `(matrix**2).sum(axis=1)` (computed once, when the index is built) + `query @ query` − `2 * (matrix @ query)`: no big temporary array.

**Views and copies.** A **view** is a second name for the same block of memory, with a different shape or start; a **copy** is a new block. NumPy makes views when it can, because they cost nothing:

- **Slicing** with `:` gives a view: `matrix[:2]` (the first two rows), `matrix[:, :256]` (the first 256 numbers of every row), `matrix.T` (the same numbers read as columns).
- **Fancy indexing** with a list or array of positions gives a copy: `matrix[[0, 1]]`, and `scores[best]` in our `top_k`, which copies only k numbers.
- `np.shares_memory(a, b)` tells which is which. In the practice: `matrix[:2]` True, `matrix[[0, 1]]` False, `matrix.T` True.

The trap: writing into a view changes the original. `first_two = m[:2]; first_two[0, 0] = 100` changes `m[0, 0]` to 100 as well. A function that normalizes "in place" through a view would quietly change the caller's matrix. Our `normalize` returns a new array and never writes into its input.

### 5. Nearest neighbor is a linear layer

An interview favorite: "rewrite vectorized 1-NN (finding the single nearest neighbor) as a linear layer". A **linear layer** of a neural network computes y = W x + b: a matrix W times the input x, plus a vector b (the **bias**), one output per row of W. 'How a language model works' showed that most of a model is such layers.

- **For cosine:** put the stored, normalized vectors into W as rows, set b = 0. Then y = W x is exactly our `matrix @ query`, and the nearest neighbor is the position of the largest output, `argmax(y)`. In PyTorch this is `nn.Linear(1024, n, bias=False)` with its weight set to the matrix. That is why vector search runs so well on graphics cards: it is the operation they are built for.
- **For Euclidean distance with vectors of any length:** we want the smallest |x − w_i|² = |x|² − 2 (w_i · x) + |w_i|². The term |x|² is the same for every row, so it does not change which row wins. Dividing by −2 turns "smallest" into "largest": the winner has the largest w_i · x − |w_i|² / 2. That is a linear layer with W = the stored vectors and bias b_i = −|w_i|² / 2.

A worked example: stored w_1 = (1, 0) and w_2 = (3, 3), question x = (2, 1). Squared distances: |x − w_1|² = 1² + 1² = 2, |x − w_2|² = 1² + 2² = 5, so w_1 is nearest. The layer: w_1 · x − |w_1|² / 2 = 2 − 0.5 = 1.5; w_2 · x − |w_2|² / 2 = 9 − 9 = 0. The largest output is w_1's: right. The plain dot product without the bias would pick w_2 (9 against 2), because w_2 is long: the bias is what corrects for length. A test in `tests/test_retrieval_vector_search.py` checks this against a plain loop on 200 random vectors.

### 6. What brute force costs: 19 pages and a million vectors

**Memory.** One vector of 1,024 float32 numbers takes 1,024 × 4 = 4,096 bytes. A million of them: 1,000,000 × 4,096 = 4,096,000,000 bytes ≈ **4.1 GB**. Read the formula as "rows × numbers per row × bytes per number". A hundred million would be 410 GB, more than one ordinary server's memory.

**Time.** Measured with random vectors (practice, step 5; medians of seven runs; others share the server, and a second run gave 85 ms for the product):

| Rows | Matrix | Search (product + top 5) | The product alone | Top 5 by argpartition | Top 5 by sorting | Python loop with np.dot per row | Euclidean by broadcasting |
|---|---|---|---|---|---|---|---|
| 20 | 0.1 MB | 0.026 ms | 0.006 ms | 0.015 ms | 0.006 ms | 0.045 ms | 0.054 ms |
| 1,000,000 | 4,096 MB | **91 ms** | 76 ms | 6.6 ms | 60.5 ms | 1,319 ms | 2,897 ms |

A million vectors in 91 ms is fine for one question now and then, too slow for a thousand questions a second. The product reads 4.1 GB in 76 ms, about 54 GB per second: it is limited by how fast memory can deliver the numbers, not by the multiplications. Twice the vectors means twice the time: brute force is O(n × d) per question (n vectors of d numbers each). Ten million would take about a second and 41 GB. The shortcut is an **approximate** index, which looks at a small part of the vectors and accepts missing a true neighbor now and then; 'How vector indexes work' builds two by hand.

**On the handbook the search is not the slow part.** In the real command, searching 19 pages took about **0.1 ms** per question (a little more than the 0.026 ms above, because the wrapper also normalizes the question and builds the results), while turning the question into a vector took **48 ms**: the embedding model costs 500 times more than the search. At our size, a faster search would change nothing; a faster embedding would.

### 7. Meaning against keywords, on the thirty questions

`check-search` runs both searches on the 30 answerable questions of `evals/handbook_questions.json` (practice, step 3):

| Search | Right page first | Right page in the top 3 |
|---|---|---|
| Keywords ('What RAG is, and the simplest one') | 25 of 30 | 30 of 30 |
| Meaning (this page) | 25 of 30 | 30 of 30 |

The same totals, and not the same questions. Each search wins three that the other loses:

- **Meaning wins** questions 10, 12 and 15, which keywords lost by ties: "How many times does the courier try to deliver a parcel?", "How long does delivery usually take to the Northeast of Brazil?", "How long is a Pix QR code valid at Orbit?". Meaning does not need a rare word to count more: the Pix question is close to the page about payments as a whole.
- **Keywords win** questions 4, 7 and 9: "If I take my refund as Orbit Credit instead of money, how much extra do I get?" (meaning put *Gift cards* first), "How long does the warehouse take to check a returned item?" and "After how many business days without a tracking update is a parcel declared lost?" (meaning put *Damaged, faulty or wrong items* first). The answers are one sentence each, inside long pages about many things. A page's embedding is **one** vector for all of it, a kind of average of its topics: the 5% Orbit Credit sentence is a small part of *Returns and refunds*, while *Gift cards* is all about Orbit Credit. Keywords, meanwhile, find the exact words "Orbit Credit", "warehouse", "tracking". Cutting pages into pieces, so that each piece has one topic and one vector, is the next iteration, 'Chunking'; combining both searches is 'Hybrid search'.

With the model answering from the first page found by meaning (practice, step 4), **28 of 30** answers were right, against 27 with keywords in 'What RAG is, and the simplest one', at the same median of 810 prompt tokens and 1.62 s per answer. Two of the three search misses were saved because the wrong page also holds the fact (*Gift cards* repeats the 5% extra; *Cancelling an order* repeats the 3 days to pay a boleto). One miss is a warning: for the warehouse question the model got *Damaged, faulty or wrong items*, and instead of saying the page does not answer it, it answered "up to 90 days", a number from that page about something else. A wrong page can make the model invent with a source in hand; 'Grounded answers and citations' deals with that.

**The search never says "nothing".** It returns the k closest pages for any question, even "How many warehouses does Orbit have?", which the handbook does not answer. The best cosine of the 6 unanswerable questions was 0.499 to 0.622 (median 0.579); of the 30 answerable ones 0.512 to 0.858 (median 0.661). The ranges overlap, so no single cut-off on the score separates "the handbook answers this" from "it does not". Cosines are useful to rank pages for one question, poor as an absolute measure of "relevant".

### Key terms

| Term | Meaning |
|---|---|
| **Search by meaning** | Also semantic search: ranking texts by how close their embeddings are to the question's embedding, instead of by shared words |
| **Nearest-neighbor search** | Finding the stored vectors closest to a given vector; the k closest are its k nearest neighbors (kNN) |
| **Brute-force search** | Comparing the question with every stored vector, with no shortcut: exact, and O(n) work per question |
| **Top-k results** | The k results with the highest scores, best first |
| **Vectorization** | Doing one operation on a whole array at once in compiled code, instead of a Python loop over its elements |
| **Matrix-vector product** | Multiplying a table of numbers by a vector: one dot product per row, written `M @ q` in NumPy |
| **argpartition** | A NumPy function that puts the positions of the k smallest values first, unordered, in O(n) steps |
| **Broadcasting** | NumPy's rule for combining arrays of different shapes: sizes are matched from the right, and a size of 1 is reused along that direction |
| **View** | A NumPy array that shares the memory of another one (from slicing or `.T`); writing into it changes the original |
| **Query instruction** | The text put in front of a question before it is embedded, which tells the model the text is a search for an answer |
| **Embedding cache** | A file that keeps the vectors of texts already embedded, found by a hash of the model's name and the text |
| **Linear layer** | y = W x + b: a matrix times the input plus a bias; nearest-neighbor search is one, with the stored vectors as W |

### Common mistakes

- Forgetting to normalize. Without it, `matrix @ query` is a dot product, not a cosine, and long vectors win. Our `VectorIndex` normalizes everything it is given, so a caller cannot forget.
- Embedding questions without the model's instruction, or documents with it. Use what the model card says; then measure on your own questions (on ours, the order did not change).
- Mixing vectors of two embedding models in one index. Their numbers mean different things; our cache puts the model's name into every key.
- Sorting a million scores to keep five. argpartition was nine times faster.
- A Python loop over vectors. Even with `np.dot` inside it was 17 times slower than one product; pure Python 5,540 times.
- Computing distances by broadcasting a big subtraction. It built a temporary array of 4.1 GB and took 2.9 s; the dot-product form took 76 ms.
- Writing into a slice and forgetting that it is a view of the original.
- Believing search by meaning beats keywords everywhere. On our questions they tie at 25 of 30 and win different questions: exact names ("Orbit Credit") favor keywords, paraphrases favor meaning.
- Reading a cosine as "relevant or not". The best score of an unanswerable question (0.622) was higher than that of some answerable ones (0.512).
- Speeding up the search when the embedding model takes 500 times longer.

### Read more

- NumPy's guides on [broadcasting](https://numpy.org/doc/stable/user/basics.broadcasting.html) and on [copies and views](https://numpy.org/doc/stable/user/basics.copies.html): the two ideas of part 4, with pictures.
- [`numpy.argpartition`](https://numpy.org/doc/stable/reference/generated/numpy.argpartition.html), the function of part 3.
- The model card of [Qwen3-Embedding-0.6B](https://huggingface.co/Qwen/Qwen3-Embedding-0.6B): the query instruction, the dimensions, how to use it. Its paper: Yanzhao Zhang and others, [*Qwen3 Embedding: Advancing Text Embedding and Reranking Through Foundation Models*](https://arxiv.org/abs/2506.05176) (2025).
- Sentence Transformers, [*Semantic Search*](https://sbert.net/examples/sentence_transformer/applications/semantic-search/README.html): the same idea with the library we load the model with.

## Practice

Go to the project folder in a terminal (a text window where you type commands): `cd ~/orbit`. Steps 2 to 4 load the embedding model onto a graphics card (about 1.5 GB of its memory); `CUDA_VISIBLE_DEVICES=0` in front of a command means "use only the first graphics card". Step 4 also needs the model server. Steps 1, 5 and 6 need no graphics card.

### 1. Read the twenty lines (2 min)

Open [`src/orbit/retrieval/vector_search.py`](../../src/orbit/retrieval/vector_search.py) (the search engine; NumPy is the Python library for fast math on arrays of numbers) and read `normalize()` (makes every vector one unit long), `top_k()` and `search()`: the matrix-vector product (`matrix @ query`, one dot product per stored vector), `np.argpartition` (which puts the positions of the k best scores first without sorting the rest), and the sort of only those k. Then `VectorIndex`: the matrix and its items, `search()`, `save()` and `load()`. Then [`src/orbit/retrieval/embeddings.py`](../../src/orbit/retrieval/embeddings.py) (the embedding wrapper): `load_model()` loads the model once (`@cache` remembers its result), `embed_queries()` adds the model card's instruction, `embed_documents()` goes through `cached_embed()`, the cache file. The later iterations of this phase use these two files through four names:

```python
from orbit.retrieval.embeddings import Embedder
from orbit.retrieval.vector_search import VectorIndex

embedder = Embedder()  # loads Qwen3-Embedding-0.6B on first use
index = VectorIndex(embedder.embed_documents(texts), items)  # one row per text
results = index.search(embedder.embed_queries([question])[0], k=5)  # best first
print([(r.item, round(r.score, 3)) for r in results])
```

Then try **broadcasting** (NumPy combining arrays of different shapes) and **views** (arrays that share memory with another array) on a tiny array; the commented script is [`views030.py`](#answers-practice) in the answers, or type it into `uv run python`:

```
(4, 3)                 # (4, 3) - (3,): the question subtracted from every row
(4, 1)                 # keepdims=True: one length per row, as a column
True False True        # m[:2] is a view, m[[0, 1]] a copy, m.T a view
100.0                  # writing into the view changed the original
```

### 2. Search one question by meaning (2 min)

```bash
CUDA_VISIBLE_DEVICES=0 uv run python -m orbit.retrieval.semantic_search search "Can I pay later, a bit each month?"
```

`python -m orbit.retrieval.semantic_search` runs [`src/orbit/retrieval/semantic_search.py`](../../src/orbit/retrieval/semantic_search.py), which embeds the 19 pages (the first time; then from the cache), embeds the question with the instruction, and prints the five closest pages with their cosines, then the keyword search's three. What we got:

```
By meaning (cosine):
  1. payments-and-instalments.md        0.564
  2. delivery-and-late-deliveries.md    0.429
  3. orbit-stars.md                     0.420
  4. internal-support-team.md           0.388
  5. cancellations.md                   0.380
By keywords (shared words):
  1. delivery-and-late-deliveries.md    3   words: later, month, pay
  2. orbit-stars.md                     3   words: later, month, pay
  3. payments-and-instalments.md        3   words: later, month, pay
```

Ines's question. The keyword search sees three pages with the same three words and orders them by the alphabet; the right page comes third. By meaning it is first, far ahead (0.564 against 0.429), although the question never says "instalments". Try "Someone logged into my account from another country!": by meaning *Account security* first (0.450); by keywords *Payments and instalments*, because it shares the words "account", "another" and "country".

### 3. Both searches on the thirty questions (2 min)

```bash
CUDA_VISIBLE_DEVICES=0 uv run python -m orbit.retrieval.semantic_search check-search
```

One line per question (the rank of the right page by meaning and by keywords, and what meaning put first), then the totals. The end of what we got:

```
meaning first    25 of 30
meaning top 3    30 of 30
keywords first   25 of 30
keywords top 3   30 of 30
Only meaning puts the right page first: [10, 12, 15]
Only keywords put the right page first: [4, 7, 9]
Best cosine, answerable questions: median 0.661, lowest 0.512, highest 0.858
Best cosine, unanswerable questions: median 0.579, lowest 0.499, highest 0.622

Index of 19 pages built in 0.00 s. Per question (median): embedding 48.5 ms, search 107.4 µs
```

(µs is a microsecond, a millionth of a second: 107.4 µs is about 0.1 ms.) Read the lines of questions 4, 7 and 9 and theory part 7: the right answer is one sentence inside a long page. "Built in 0.00 s" because the pages came from the cache; the very first run embedded them, and with the model's loading it took 21 s. Add `--query-prompt ""` before `check-search` to embed the questions without the instruction: the same 25 and 30.

### 4. Let the model answer from the page found by meaning (optional, 1 min)

With the model server of 'Serve the model as an API' running in a second terminal (`CUDA_VISIBLE_DEVICES=0 uv run uvicorn orbit.serving.llm_server:app --port 8000`; the two models fit together on one card), run:

```bash
CUDA_VISIBLE_DEVICES=0 uv run python -m orbit.retrieval.semantic_search eval
```

It asks the 30 questions with the first page found by meaning, with the same prompt and automatic check as 'What RAG is, and the simplest one', and took 1 minute 16 seconds on our server. Its last line:

```
meaning  28/30 right, median prompt tokens 810, median seconds 1.62
```

Line 7 is the warning of theory part 7: "The warehouse typically takes up to 90 days to check a returned item", a number taken from the wrong page. Stop the server with Ctrl+C when you are done.

### 5. Time a million vectors (2 min)

```bash
uv run python -m orbit.retrieval.vector_search bench
```

No model and no graphics card: it makes tables of random unit vectors (20 rows and a million rows, 1,024 numbers each), and times every way of searching them. It needs about 8 GB of the computer's memory for a few seconds and took 33 s. What we got:

```
rows 1,000,000   matrix    4096.0 MB
  NumPy search (product + top-k)      91.361 ms
    the product alone                 76.458 ms
    top-k by argpartition              6.558 ms
    top-k by sorting everything       60.501 ms
  Python loop, np.dot per row       1318.517 ms
  Euclidean by broadcasting         2897.162 ms

rows    10,000   pure Python loops      421.1 ms
                 NumPy product          0.076 ms
                 Python is 5,540 times slower
```

The pure Python loop gets 10,000 rows only: at a million rows it would take about 100 times longer, some 42 seconds (an estimate from the 10,000 rows, not a run). For the effect of the processor's many cores, run it again with one thread: `OPENBLAS_NUM_THREADS=1 uv run python -m orbit.retrieval.vector_search bench --sizes 1000000 --python-rows 100`; the product took 312 ms instead of 76.

### 6. The tests (1 min)

```bash
uv run pytest tests/test_retrieval_vector_search.py
```

The 11 tests need no graphics card and no model. They check `normalize`, `top_k` against sorting everything, our search against `NearestNeighbors` of scikit-learn (the best-known Python library for machine learning), which finds neighbors by brute force with the cosine distance, 1 − cosine,, the linear-layer form of 1-NN against a plain loop, saving and loading an index, the cache (each text embedded once, never shared between two models), and the page search with a **fake embedder**: a stand-in that gives each word a fixed random vector, so that pages sharing words with a question come out close to it.

### What you built

- **The embedding wrapper**, `src/orbit/retrieval/embeddings.py`: Qwen3-Embedding-0.6B loaded once, questions with the model card's instruction, documents without, normalized float32 rows, and a cache of document vectors in `data/embeddings/`.
- **The smallest search engine**, `src/orbit/retrieval/vector_search.py`: a matrix, one matrix-vector product, the top k by argpartition; `VectorIndex` with save and load; a benchmark.
- **Search by meaning over the handbook**, `src/orbit/retrieval/semantic_search.py`, with `search`, `check-search` and `eval`, and 11 tests.
- **The numbers for Ines:** right page first 25 of 30 by meaning and 25 by keywords, but on different questions; 28 of 30 right answers with the page found by meaning, against 27 by keywords; 0.1 ms to search 19 pages, 91 ms for a million vectors of 4.1 GB, and 48 ms to embed one question.

## Quiz after

Ten questions about what you just did and saw. A few words used in them: an **embedding** is a vector (a list of numbers) that stands for the meaning of a text; **cosine similarity** measures how close the directions of two vectors are, and for vectors of length 1 it equals their dot product; **NumPy** is the Python library for fast math on arrays of numbers; **broadcasting** is NumPy's way of combining arrays of different shapes, such as subtracting one vector from every row of a table; a **linear layer** of a neural network computes y = W x + b, a table of numbers W times the input x plus a vector b. Answer all 10, then check them in [Answers: quiz after](#answers-quiz-after).

**1.** The index of the handbook is a matrix of shape (19, 1024), every row of length 1, and the question's vector q has 1,024 numbers, also of length 1. What does `matrix @ q` give?

- A. One number: the cosine between the question and the whole handbook
- B. A new matrix of shape (19, 1024), the question added to every row
- C. 19 numbers: the cosine similarity of the question with each page, one dot product per row
- D. The row numbers of the five closest pages

**Your answer:**

**2.** For the top 5 of a million scores, `np.argpartition` (NumPy's function for the positions of the k best values) took 6.6 ms and sorting everything 60.5 ms. Why is argpartition faster?

- A. It uses the graphics card
- B. It looks at only a random sample of the scores
- C. It returns the values, not the positions, which saves memory
- D. It only puts the 5 best in front, without ordering them or the rest: O(n) steps instead of O(n log n), and then only those 5 are sorted

**Your answer:**

**3.** On the 30 questions, both searches put the right page first 25 times and in the top 3 all 30 times. What is the right conclusion?

- A. They tie in total but win different questions (meaning: 10, 12, 15; keywords: 4, 7, 9), so each sees something the other misses, and combining them can help
- B. Search by meaning is useless: it is no better than counting words
- C. The two searches are the same algorithm with different names
- D. The question set is too easy to tell any search apart

**Your answer:**

**4.** For "If I take my refund as Orbit Credit instead of money, how much extra do I get?", search by meaning put *Gift cards* first, although the answer (5%) is on *Returns and refunds*. Why?

- A. The embedding model does not know the word "refund"
- B. A whole page is one vector, a kind of average of all its topics; the 5% sentence is a small part of the long refunds page, while *Gift cards* is all about Orbit Credit
- C. *Gift cards* comes first in the alphabet
- D. The question was embedded without the instruction

**Your answer:**

**5.** Questions are embedded with "Instruct: Given a web search query, retrieve relevant passages that answer the query" in front, and pages with nothing. Why, and what did we see?

- A. The instruction makes the vectors shorter, so the search is faster; it halved the time
- B. The model was trained that way, because a question and its answer do not look alike; on our 30 questions, with or without the instruction, the same pages came first
- C. The instruction translates the question into English; without it, Portuguese words fail
- D. Pages must get the instruction too, or the cosines are wrong; we forgot it

**Your answer:**

**6.** How much memory does an index of 1,000,000 vectors of 1,024 float32 numbers (4 bytes each) take?

- A. About 4.1 GB
- B. About 8.2 GB
- C. About 41 GB
- D. About 410 GB

**Your answer:**

**7.** On 10,000 vectors, a pure Python loop took 421 ms and `matrix @ query` 0.076 ms. Where does the factor of 5,540 come from?

- A. Python computes with more digits, so its answers are more exact and slower
- B. NumPy skips the vectors whose score would be low
- C. NumPy caches the result of the first run
- D. Python handles each multiplication as a separate step with type checks and new objects; NumPy runs one compiled loop over numbers packed side by side, 8 at a time, on many cores

**Your answer:**

**8.** For a million vectors, `((matrix - query) ** 2).sum(axis=1)` (Euclidean distances by broadcasting) took 2,897 ms; `matrix @ query` took 76 ms. Why, and what is the fix for vectors of length 1?

- A. Subtraction is slower than multiplication on every processor; there is no fix
- B. `matrix - query` builds a whole new array of 4.1 GB and squares all of it before the sum; for unit vectors |a − b|² = 2 − 2 cos(a, b), so the product gives the same order of neighbors
- C. Broadcasting copies the query a million times into the matrix, which changes the stored vectors
- D. `sum(axis=1)` sums the columns instead of the rows; the fix is axis=0

**Your answer:**

**9.** An interviewer asks you to "rewrite vectorized 1-NN as a linear layer" for normalized vectors. Which is right?

- A. It cannot be done: a linear layer has no notion of distance
- B. A layer with one output, whose weight is the average of the stored vectors
- C. y = W x with the stored vectors as the rows of W and no bias; the nearest neighbor is argmax(y). (For Euclidean distance and any lengths, add the bias b_i = −|w_i|² / 2.)
- D. Two layers with an activation function between them, trained on the stored vectors

**Your answer:**

**10.** For the 6 questions the handbook does not answer, the best cosine was 0.499 to 0.622; for the 30 it answers, 0.512 to 0.858. What does that tell you?

- A. A cut-off of 0.6 separates them perfectly
- B. The unanswerable questions were embedded wrongly
- C. The search returns nothing for unanswerable questions
- D. The search always returns k pages, and the ranges overlap, so no single cut-off on the cosine tells "answered" from "not answered"

**Your answer:**

**Done?** Check yourself in [Answers: quiz after](#answers-quiz-after).

## Interview questions

After this iteration you can answer these. Pick two, say your answer out loud in under 2 minutes, then compare with the [model answers](#answers-interview-questions) at the end of this page.

A few words appear in almost every question:

- **Embedding:** a vector (a list of numbers) that stands for the meaning of a text.
- **Cosine similarity:** how close the directions of two vectors are; for vectors of length 1 it is their dot product.
- **kNN** (k-nearest neighbors): the k stored vectors closest to a given one.
- **NumPy:** the Python library for fast math on arrays of numbers.

### Coding

**1. Implement cosine nearest-neighbor search in NumPy.**

*Think of normalizing first, one matrix-vector product, argpartition, then sorting only k. Say the complexity, and the edge cases: k larger than n, a vector of zeros.*

**2. Write k-nearest neighbors with vectorized Euclidean distances, with no Python loop.**

*Think of the algebra |a − b|² = |a|² + |b|² − 2 a · b, the shapes of each term, and why the obvious broadcasting is slow for big inputs.*

**3. Rewrite vectorized 1-NN as a linear layer.**

*Think of y = W x + b: what goes into W, and what the bias must correct when the vectors have different lengths.*

**4. What are broadcasting and views in NumPy, and what are their traps?**

*Think of how shapes are matched, the hidden big arrays, slicing against fancy indexing, and writing into a view.*

### AI engineering

**5. When does brute-force vector search stop being enough, and what do you do then?**

*Think of the memory (rows × numbers × bytes), the time we measured for a million vectors, and what takes longer at a small size: the search or the embedding.*

**6. Keyword search or search by meaning: which is better?**

*Think of the three questions each one won on our handbook, and why.*

### From the question banks

The folder [questions/](../../questions/) holds three lists of interview questions, with an estimate of how often each one is asked: **AI** (AI engineering), **DE** (data engineering) and **ML** (machine learning engineering). The number is the question's number in its list. This iteration prepares you for the questions below. Ask yourself each one. The last column says where on this page the answer is.

| Bank | Question | Where the answer is |
|---|---|---|
| AI 52 | Write cosine k-nearest-neighbor search in NumPy | [Interview question 1](#answers-interview-questions), [Theory, parts 2 and 3](#2-nearest-neighbor-search-by-brute-force) |
| ML 84 | k-nearest neighbors with vectorized distances | [Interview question 2](#answers-interview-questions), [Theory, part 4](#4-vectorization-broadcasting-and-views) |
| AI 436 | Rewrite vectorized 1-NN as a linear layer | [Interview question 3](#answers-interview-questions), [Theory, part 5](#5-nearest-neighbor-is-a-linear-layer) |
| ML 104 | Vectorize a loop with broadcasting | [Interview questions 2 and 4](#answers-interview-questions), [Theory, part 4](#4-vectorization-broadcasting-and-views) |
| ML 468 | NumPy: broadcasting and views | [Interview question 4](#answers-interview-questions), [Theory, part 4](#4-vectorization-broadcasting-and-views) |

## Finish

1. Add a row for this iteration to the [progress table](../README.md#progress), with your two quiz scores and the date, for example:

```
| 030 | [Search by meaning in NumPy](phase-03-rag-basics/030-search-by-meaning-in-numpy.md) | Build | 7/10 | 9/10 | 2027-01-22 |
```

2. Add what you measured to the [scoreboard](../../docs/scoreboard.md), with your own numbers from steps 3 to 5 of the practice (put the next free number in the first column):

```
| N | 030 · Search by meaning in NumPy | Search by meaning (Qwen3-Embedding-0.6B, whole pages, brute force in NumPy) on 30 handbook questions | right page first 25/30, top 3 30/30; with Qwen3-8B 28/30 right answers; 0.1 ms per search, 48 ms per question embedding; 1M vectors: 91 ms | keyword search: 25/30, 30/30, 27/30 answers; Python loop over 1M vectors 1,319 ms; sorting instead of argpartition 60.5 ms | `uv run python -m orbit.retrieval.semantic_search check-search` and `eval`; `uv run python -m orbit.retrieval.vector_search bench` |
```

3. Update the counts in the README (how many iterations you have finished, how ready you are for each interview, how far the next milestone is):

```bash
uv run python scripts/build_roadmap.py
```

4. Save a snapshot of your work in git (the project's history) and upload it. The cache in `data/` is not saved: git ignores that folder, and the vectors are made again in under a second.

```bash
git status
git add -A
git commit -m "Iteration 030: search by meaning in NumPy"
git push
```

## Answers

Open each part only after you have answered its questions.

### Answers: quiz before

**1. D.** Taught in 'What RAG is, and the simplest one'. Our stemming is the crudest kind: one final "s" is removed from words longer than three letters, so "refunds" becomes "refund" and "days" becomes "day", while "was" keeps its "s". It makes plural and singular match, and nothing more: "money back" still does not match "refund", which is what search by meaning fixes.
*Why not the others:* A: the keyword search knows no synonyms. B: stop words are words such as "the" and "how"; "refunds" is not one. C: that is lemmatization, a better and more expensive method, named in that page as a fix.

**2. B.** Taught in 'What RAG is, and the simplest one'. |Q ∩ P| = 3 (pix, code and valid are all in the page), |Q ∩ T| = 1 ("code" is in the title), so the score is 3 + 1 = 4. A title word counts twice because a title says what the whole page is about.
*Why not the others:* A: forgets the title bonus. C and D: count the title for words it does not contain, or count words twice in the page.

**3. B.** Taught in 'What RAG is, and the simplest one'. Every distinct word of a page is a chance to match the question, and a long page has many more distinct words. That is one of the four weaknesses of keyword search that page listed; BM25 (a later keyword score) corrects for length. Search by meaning has the opposite problem with long pages (theory part 7 of this page).
*Why not the others:* A: the title "Returns and refunds" counts twice only for questions containing those words. C: ties are ordered by file name, not length. D: only 6 of the 30 questions have that page as their answer.

**4. A.** Taught in 'What RAG is, and the simplest one'. When everything fits comfortably into the window, everyone may read everything, and the questions are few, sending it all is simple and accurate (29 of 30 on our handbook). Each question then pays for all the tokens (15 times more than with search there) and the time, and a managers-only page would reach every customer.
*Why not the others:* B: fitting is not enough; with many questions the cost per question decides. C: the long context was more accurate than our keyword search. D: frequent changes favor RAG, not a long context.

**5. B.** Taught in 'Drill: count things with Python'. The heap keeps the ten best so far with the weakest at position 0, like a club with ten seats where the weakest member sits by the door. A new count that does not beat that one is thrown away after one comparison, which is the fate of almost all of them; only a better one costs about log₂ 10 ≈ 3 more steps. Time O(u log k), memory O(k). argpartition (theory part 3) is the NumPy way to the same goal.
*Why not the others:* A: Python's heapq keeps the smallest at the top; for the biggest k you keep the weakest of them there. C and D: the heap's order is by value, not by arrival or chance.

**6. C.** Taught in 'Drill: count things with Python'. n log n = 1,000,000 × 20 = 20,000,000 steps. Sorting a million scores to keep five is this much work; argpartition is about n = a million steps.
*Why not the others:* A: that is log n alone, the cost of halving a sorted list (or walking down a B-tree). B: that is O(n). D: that is O(n²).

**7. C.** Taught in 'Indexes and query plans'. Without an index, the only way is to read all the pages of the table and test each row: a sequential scan, O(n). Brute-force vector search is the same idea for vectors: read every stored vector and score it. The approximate vector indexes of 'How vector indexes work' play the part of the B-tree.
*Why not the others:* A: the client only sends the query. B: PostgreSQL never builds an index on its own. D: a query gives exact answers; estimates are what the planner makes before running it.

**8. D.** Taught in 'Drill: two numbers that add up'. Brute force shows you understood the task, is the baseline your better idea must beat, and is a clearly right reference your tests can compare against. Here, brute-force search is not only the first idea but the product: exact, and fast enough for our size.
*Why not the others:* A and B: the interviewer wants a better idea when one exists, and brute force is often too slow (two sum at a million numbers: eight hours). C: the routine is about showing your thinking, not about filling time.

**9. A.** Taught in 'How a language model works'. The embedding table of Qwen3-8B has one row of 4,096 learned numbers for each of its 151,936 tokens; similar tokens get similar vectors. An embedding model such as Qwen3-Embedding-0.6B goes further: it runs the whole network and gives one vector for a whole text.
*Why not the others:* B: that is the tokenizer, before the model. C: that is the output layer. D: that is attention.

**10. A.** Taught in 'What RAG is, and the simplest one'. Before any question: load the documents, clean them, cut them into pieces and index them. In this iteration "index" becomes concrete: embed every page and keep the vectors in a matrix (and in the cache file).
*Why not the others:* B, C and D: retrieval, augmentation and generation happen for every question, while the customer waits.

### Answers: quiz after

**1. C.** A matrix-vector product gives one number per row: the dot product of that row with q. All vectors have length 1, so each dot product is the cosine of the question with one page: 19 numbers in one line of NumPy. top_k then picks the best of them.
*Why not the others:* A: there is no single vector for the whole handbook. B: that would be `matrix + q`, broadcasting. D: the positions come from `top_k`, after the product.

**2. D.** argpartition works like a quickselect: it only separates the 5 best from the rest, in O(n) steps on average, without putting either part in order. Sorting a million scores costs O(n log n), about 20 million steps, to order 999,995 scores we throw away. After the partition, only 5 scores are sorted.
*Why not the others:* A: everything ran on the processor. B: it looks at every score; the result is exact. C: it returns positions ("arg"), which is what we need to know which pages won.

**3. A.** The totals tie, the questions differ: meaning won the three that keywords lost by ties (courier, Northeast, Pix), keywords won three where the answer is one sentence in a long page and the question contains its exact words (Orbit Credit, warehouse, tracking). Two searches that fail on different questions are the reason for 'Hybrid search'.
*Why not the others:* B: meaning fixed paraphrases such as "pay a bit each month" that keywords cannot. C: one counts shared words, the other compares vectors from a neural network. D: the two searches miss different questions, so the set does tell them apart; it is small, which 'Build a golden set' fixes.

**4. B.** One vector per page: the embedding of a long page sums up all its topics, and a short page about one topic close to the question can come out closer. *Gift cards* talks about Orbit Credit throughout; the 5% extra is one sentence of *Returns and refunds*. Cutting pages into pieces ('Chunking') gives that sentence a vector of its own.
*Why not the others:* A: the model places "refund" near "money back" (that is the point of it). C: the alphabet orders only the keyword search's ties. D: with or without the instruction the same page came first.

**5. B.** The model card asks for the instruction on questions and none on documents, because the model was trained so: a question and its answer have different forms, and the instruction tells the model "this is a search for an answer". The card reports 1% to 5% gains on its benchmarks; on our 30 questions the card's instruction, none, and our own instruction put the same pages first; only the cosines moved.
*Why not the others:* A: every vector has 1,024 numbers either way, and the instruction adds a few tokens. C: the instruction translates nothing; the model is multilingual on its own. D: documents get no instruction, by the card's own example.

**6. A.** 1,000,000 rows × 1,024 numbers × 4 bytes = 4,096,000,000 bytes ≈ 4.1 GB. The benchmark printed "matrix 4096.0 MB". A hundred million would be 410 GB.
*Why not the others:* B: that would be 8 bytes per number (float64, NumPy's default for new arrays; we ask for float32). C and D: ten and a hundred times too much.

**7. D.** Each `a * b` in Python goes through the interpreter: find the type, find the multiplication, make a new number object. NumPy's compiled loop knows every item is a float32 packed next to the others, multiplies 8 at once with AVX2 instructions, and OpenBLAS spreads the rows over the cores (one thread: 312 ms for a million, all: 76 ms).
*Why not the others:* A: both compute the same scores (the script checks), and float32 has fewer digits than Python's floats. B: NumPy computes every score. C: the median of 50 runs is taken; there is no cached result.

**8. B.** Broadcasting reuses the query for every row, but the result of the subtraction is a new (n, 1024) array of 4.1 GB, which is then squared and summed; writing and reading gigabytes of temporary memory is what costs the time. For unit vectors |a − b|² = 2 − 2 cos(a, b), so the cosines from the one product give the same order; for any lengths, |a|² + |b|² − 2 a · b avoids the big arrays.
*Why not the others:* A: the time goes to memory, not to the kind of arithmetic. C: broadcasting does not copy the query and never changes the matrix. D: axis=1 sums along each row, which is right.

**9. C.** For normalized vectors, the similarity of the question with every stored vector is W x, with the stored vectors as the rows of W: a linear layer without bias (`nn.Linear(1024, n, bias=False)` in PyTorch), and argmax picks the nearest. For Euclidean distance with vectors of any length, the winner has the largest w_i · x − |w_i|² / 2, so the bias is b_i = −|w_i|² / 2.
*Why not the others:* A: theory part 5 shows it can. B: an average loses which vector is which. D: nothing needs training; the weights are the stored vectors.

**10. D.** The search ranks and always returns k pages; it has no notion of "none". The best scores of unanswerable questions (up to 0.622) are higher than the best scores of some answerable ones (down to 0.512), so any single cut-off either drops right pages or lets unanswerable questions through. Saying "I do not know" needs more than a cosine: 'Grounded answers and citations'.
*Why not the others:* A: 0.6 would drop answerable questions with a best score of 0.512 and keep an unanswerable one at 0.622. B: they went through the same code as the others. C: every question got five pages.

### Answers: interview questions

#### 1. Implement cosine nearest-neighbor search in NumPy.

```python
import numpy as np


def normalize(x):
    """Rows of length 1 (a zero row stays zero), as float32."""
    x = np.asarray(x, dtype=np.float32)
    n = np.linalg.norm(x, axis=-1, keepdims=True)
    return x / np.where(n == 0, 1, n)


def cosine_knn(matrix, query, k=5):
    """Positions and cosines of the k rows of `matrix` closest to `query`, best first."""
    matrix, query = normalize(matrix), normalize(query)  # once, when the index is built
    scores = matrix @ query  # (n,): one dot product per row = cosine
    k = min(k, len(scores))
    best = np.argpartition(-scores, k - 1)[:k]  # O(n): the k best, unordered
    best = best[np.argsort(-scores[best])]  # O(k log k)
    return best, scores[best]


def cosine_knn_many(matrix, queries, k=5):
    """The same for a batch of questions (q, d): one matrix-matrix product."""
    scores = normalize(queries) @ normalize(matrix).T  # (q, n)
    best = np.argpartition(-scores, k - 1, axis=1)[:, :k]
    order = np.argsort(-np.take_along_axis(scores, best, axis=1), axis=1)
    return np.take_along_axis(best, order, axis=1)
```

Say: normalize once at indexing time, so the cosine is a dot product. Time O(n·d) per question for the product and O(n) for the partition; memory O(n·d) for the index. Edge cases: k > n (take min), k = 0, zero vectors (no direction), float32 to halve memory, ties (stable sort if order matters). Measured here: 91 ms for a million 1,024-number vectors, 0.1 ms for 19 pages. Beyond a few million vectors, or many questions per second, use an approximate index (IVF, HNSW: FAISS, pgvector). A test: compare with `sklearn.neighbors.NearestNeighbors(metric="cosine", algorithm="brute")`.

#### 2. Write k-nearest neighbors with vectorized Euclidean distances, with no Python loop.

```python
def euclidean_knn(X, Q, k=5):
    """X: (n, d) stored points, Q: (q, d) questions. The k nearest rows of X for each question."""
    x2 = (X**2).sum(axis=1)  # (n,)   |x|², once per index
    q2 = (Q**2).sum(axis=1)[:, None]  # (q, 1) |q|², a column
    d2 = q2 + x2[None, :] - 2 * Q @ X.T  # (q, n) by broadcasting, no (q, n, d) array
    np.maximum(d2, 0, out=d2)  # rounding can give tiny negatives
    best = np.argpartition(d2, k - 1, axis=1)[:, :k]
    order = np.argsort(np.take_along_axis(d2, best, axis=1), axis=1)
    return np.take_along_axis(best, order, axis=1)
```

The obvious version, `((Q[:, None, :] - X[None, :, :]) ** 2).sum(-1)`, is also loop-free but builds a (q, n, d) array: for 100 questions against a million 1,024-number vectors that is 410 GB. Even for one question we measured 2,897 ms against 76 ms for the product form, because of the 4.1 GB temporary array. The trick |a − b|² = |a|² + |b|² − 2 a · b turns the work into one matrix product (fast BLAS) plus broadcasting of two small vectors. For classification, take the majority label of the k neighbors (`np.bincount` per row, or `scipy.stats.mode`). For normalized vectors, the order equals the cosine order (|a − b|² = 2 − 2 cos). Scale the features first (kNN is sensitive to units); kNN costs nothing to train and O(n·d) per prediction.

#### 3. Rewrite vectorized 1-NN as a linear layer.

- **Cosine, normalized vectors:** y = W x, W = the stored vectors as rows (n × d), no bias; prediction = argmax(y). In PyTorch: `layer = nn.Linear(d, n, bias=False); layer.weight.data = torch.from_numpy(matrix)`; `layer(x).argmax(-1)`.
- **Euclidean, any lengths:** argmin_i |x − w_i|² = argmin_i (|x|² − 2 w_i · x + |w_i|²). Drop |x|² (the same for every i) and divide by −2: argmax_i (w_i · x − |w_i|² / 2). So W = the stored vectors, b_i = −|w_i|² / 2. Worked: w_1 = (1, 0), w_2 = (3, 3), x = (2, 1): outputs 1.5 and 0, so w_1, which is right (squared distances 2 and 5); without the bias w_2 would win (9 against 2).
- **Why it matters:** it runs as one batched matrix product on a graphics card; with a softmax on top it becomes a soft (differentiable) nearest neighbor, which is how attention and classification heads with prototypes can be read; and the layer could be fine-tuned. For kNN with k > 1, take the top k of y instead of argmax.

#### 4. What are broadcasting and views in NumPy, and what are their traps?

- **Broadcasting:** combine arrays of different shapes without loops. Compare shapes from the right; sizes must be equal or 1 (or missing); a 1 is stretched without copying. (n, d) − (d,) subtracts a vector from every row; (n, d) / (n, 1) divides each row by its own number; (q, 1) + (1, n) gives a (q, n) table.
- **Traps:** the result can be huge: (q, 1, d) − (1, n, d) makes (q, n, d). We measured 2.9 s against 76 ms because of a 4.1 GB temporary array. Shape mistakes that do not fail: (n,) against (n, d) fails only when n ≠ d; when n = d it divides the wrong way silently: use `keepdims=True` or `[:, None]` to make columns explicit. dtype changes: mixing float32 with a float64 array gives float64 and twice the memory.
- **Views:** basic slicing (`a[2:5]`, `a[:, :256]`, `a[::2]`), `.T`, `reshape` (when possible) share memory with the original: no copy, O(1). Fancy indexing (`a[[0, 3]]`, `a[mask]`) makes a copy. Check with `np.shares_memory`, or `a.base`.
- **Traps of views:** writing into a view changes the original (`b = a[:2]; b[0] = 0` changes `a`); a small view keeps a huge array alive in memory; a transposed view is not contiguous, so some operations are slower or make a copy (`np.ascontiguousarray`). Make a copy (`.copy()`) when you mean to change data that someone else holds.
- **Vectorizing a loop**, in short: find the loop over items, write the per-item operation on whole arrays with the shapes lined up for broadcasting, replace reductions by `.sum(axis=...)`, `argmax`, `@`; watch the size of the intermediate arrays.

#### 5. When does brute-force vector search stop being enough, and what do you do then?

- **Memory:** rows × dimension × bytes. A million 1,024-number float32 vectors: 4.1 GB; a hundred million: 410 GB. Shrink with float16 (half), fewer dimensions (our model allows 32 to 1,024, by MRL, Matryoshka training), or quantization (8-bit, product quantization).
- **Time:** O(n·d) per question, limited by memory speed: 91 ms for a million vectors here (76 ms of it reading 4.1 GB). Fine for an internal tool, too slow for hundreds of questions per second; batching questions into one matrix-matrix product, or a graphics card, buys a lot before anything else.
- **At small sizes the embedding dominates:** 0.1 ms to search our 19 pages, 48 ms to embed the question. Do not optimize the search first.
- **Then:** approximate nearest-neighbor indexes: IVF (group vectors into clusters, search the closest few clusters), HNSW (a graph of neighbors to walk), product quantization; libraries FAISS, pgvector's HNSW and IVFFlat, vector databases. They trade **recall** (the share of true neighbors found) for speed: measure recall against brute force, which stays the reference.
- **Also:** filters (by permissions, dates) before or during the search, and keeping vectors next to the data ('Keep the vectors in a database').

#### 6. Keyword search or search by meaning: which is better?

- **Measured on our handbook:** right page first 25 of 30 for both, top 3 30 of 30 for both, but on different questions.
- **Meaning wins on paraphrases and ties:** "Can I pay later, a bit each month?" found *Payments and instalments* first (0.564 against 0.429), while keywords tied three pages on "pay", "later", "month"; also the courier, Northeast and Pix questions.
- **Keywords win on exact names and needles in long pages:** "Orbit Credit", "warehouse", "tracking": the answer is one sentence of a long page, and a whole-page vector averages it away. Also product codes, error numbers, rare names: an embedding model may never have seen them.
- **So use both:** hybrid search (run both, merge the rankings, for example by reciprocal rank fusion), cut pages into pieces (chunking) so that a vector has one topic, then rerank the top results with a slower, more accurate model. Decide with a question set, as we did, not by taste.
- **Costs:** keywords need no model and are fully explainable (you see the matched words); meaning needs an embedding model (48 ms per question here, a graphics card or an API) and a re-embedding of everything when the model changes.

### Answers: practice

The script of step 1, `views030.py`, for broadcasting and views. Run it with `uv run python views030.py` after saving it anywhere, or type the lines into `uv run python`:

```python
import numpy as np

m = np.arange(12, dtype=np.float32).reshape(4, 3)  # 4 vectors of 3 numbers: 0..11
q = np.array([1.0, 0.0, 0.0], dtype=np.float32)  # one vector of 3 numbers
print((m - q).shape)  # broadcasting: q is subtracted from every row -> (4, 3)
print(np.linalg.norm(m, axis=1, keepdims=True).shape)  # one length per row, a column (4, 1)
first_two = m[:2]  # slicing: a view, no copy
picked = m[[0, 1]]  # a list of rows (fancy indexing): a copy
print(np.shares_memory(m, first_two), np.shares_memory(m, picked), np.shares_memory(m, m.T))
first_two[0, 0] = 100  # write into the view ...
print(m[0, 0])  # ... and the original changed: 100.0
```

<!-- nav:start -->
**Previous:** [029 · Embeddings: meaning as numbers](029-embeddings-meaning-as-numbers.md) · **Next:** [031 · Chunking](031-chunking.md) · [Phase 03: Ask the documents](README.md) · [Roadmap](../../ROADMAP.md)

**Next milestone:** *The assistant answers from the handbook and shows where it found the answer.* (The whole RAG pipeline, in 2 iterations)
<!-- nav:end -->
