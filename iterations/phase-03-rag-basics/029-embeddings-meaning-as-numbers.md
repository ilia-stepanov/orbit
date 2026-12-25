# 029 · Embeddings: meaning as numbers

`AI` · `Scratch` · [Phase 03: Ask the documents](README.md) · 30 minutes

**Goal:** turn sentences of Orbit's handbook into lists of numbers with an embedding model, so that sentences with a similar meaning get similar numbers. Measure by hand how close two sentences are, with three measures written by you (dot product, cosine similarity, Euclidean distance), and see on real sentences where the numbers get the meaning right ('refund' lands near 'money back') and where they do not (30 days lands almost on top of 90 days).

**You will learn:** what an embedding, a vector and a dimension are; what an embedding model does with a sentence, step by step; how embeddings are learned, from word2vec to the training of our model; the dot product, the length of a vector, normalization, cosine similarity and Euclidean distance, each formula read out loud and worked through with small numbers; the difference between cosine similarity and the dot product, and when they are the same; what embeddings miss (numbers, "not"); and what one embedding costs in time and memory, on a graphics card and on the processor.

**Words you need first:**

- **Token:** a small piece of text (a word, part of a word, a sign) that a model reads as one unit; each token has a number, its **token ID** ('Tokens and generation').
- **Embedding layer:** the first step of a language model, a table with one row of learned numbers per token ('How a language model works'). This page makes one list of numbers for a whole sentence, which is a different thing; part 7 of the theory compares the two.
- **Dot product:** multiply two lists of numbers position by position and add the products up; attention uses it to compare a query with a key ('How a language model works'). Part 3 explains it again.
- **Keyword search:** our first retriever, which ranks the handbook's pages by the words they share with the question ('What RAG is, and the simplest one').
- **NumPy:** the Python library for fast math on lists and tables of numbers. **GPU:** a graphics card; ours are NVIDIA V100s, which compute in **fp16** (numbers of 2 bytes each) but not in bf16.

> **From Ines, product manager of the assistant:** Customers write "How do I get my money back?", and our keyword search looks for pages with the words "money" and "back". The handbook says "refund". A vendor wants to sell us "search by meaning", and I will not buy something I cannot explain to my team. Show me what "meaning as numbers" is, on our own handbook: does "money back" really land near "refund", and can it tell 30 days from 90 days?

## How to use this page

Everything for this iteration is on this one page. Work from top to bottom, and do not look at the answers before you have answered.

| Step | What you do | Time |
|---|---|---|
| [Quiz before](#quiz-before) | Answer 10 questions about earlier iterations, then check them | 5 min |
| [Theory](#theory) | Read the ideas behind this iteration | 5 min |
| [Practice](#practice) | Write the length, normalization and cosine similarity, then try them on real embeddings | 10 min |
| [Quiz after](#quiz-after) | Answer 10 questions about what you did, then check them | 5 min |
| [Interview questions](#interview-questions) | Answer two out loud, then compare with the model answers | 5 min |
| [Finish](#finish) | Write down your scores and what you measured, and save your work | 2 min |
| [Answers](#answers) | All the answers, at the end of the page | |

## Quiz before

All 10 questions come back to what earlier iterations taught: the dot product and the embedding layer inside a language model (this iteration uses both ideas for whole sentences), the keyword search of 'What RAG is, and the simplest one' (this iteration prepares its replacement), and a few ideas from the shop and the first model that come back in a new form. Each one is marked *review* with the iteration it comes from. Write your answer on the **Your answer** line under each question, or run `uv run python scripts/quiz.py 029` to answer by clicking. Answer all 10 first, and only then check them in [Answers: quiz before](#answers-quiz-before) at the end of this page.

A few words used below: a **vector** is a list of numbers; a **token** is a small piece of text that a model reads as one unit; the **handbook** is Orbit's invented book of rules, in `docs/handbook/`.

**1.** *(review: 'How a language model works')* Attention compares a query with a key by their **dot product** (multiply the two lists position by position and add up the products). What is the dot product of the query (2, 0, 1) and the key (1, 3, 4)?

- A. 6
- B. 7
- C. 11
- D. 24

**Your answer:**

**2.** *(review: 'How a language model works')* What does the **embedding layer**, the first step of Qwen3-8B, do with the tokens of a prompt?

- A. It counts how often each token appears in the prompt
- B. It looks up each token's row in a learned table: one row of 4,096 numbers for each of the 151,936 tokens
- C. It translates each token into an English word
- D. It squeezes the whole prompt into one number

**Your answer:**

**3.** *(review: 'What RAG is, and the simplest one')* A customer asks "How do I get my money back?". The page *Returns and refunds* answers it, but uses the word "refund". Why does our keyword search struggle with this question?

- A. Keyword search ignores the words of the question and looks only at page titles
- B. The question is too short for keyword search to work
- C. Keyword search only works on questions written in Portuguese
- D. Keyword search counts only exact words (after cutting a final "s"), and "money back" is not the word "refund"

**Your answer:**

**4.** *(review: 'What RAG is, and the simplest one')* What does **grounding** mean?

- A. Giving the model the true facts in its prompt, so that it answers from them instead of from memory
- B. Training the model again on the company's documents
- C. Setting the temperature to 0, so the model always picks the most likely token
- D. Checking the model's answer against a list of forbidden words

**Your answer:**

**5.** *(review: 'What RAG is, and the simplest one')* Our keyword search put *Returns and refunds*, the longest page of the handbook, among the top three for 16 of the 30 questions. Why do long pages win so often?

- A. A long page contains more different words, so it shares more words with almost any question
- B. The search gives a bonus to pages with many lines
- C. Long pages are read first, and ties go to the first page read
- D. The handbook's index marks the long pages as important

**Your answer:**

**6.** *(review: 'Look before you model')* For the late-delivery model, the distance from the seller to the customer was computed from two map positions (latitude and longitude). How?

- A. By counting the zip code areas between the two positions
- B. By subtracting the two latitudes and ignoring the longitudes
- C. With the haversine formula, which turns two map positions into kilometres along the curve of the Earth
- D. By asking a map website for the driving distance

**Your answer:**

**7.** *(review: 'Tokens and generation')* Before a model sees a text, the tokenizer (the program that cuts text into tokens) turns each token into its **token ID**. What is a token ID?

- A. The position of the token in the sentence: 1 for the first token, 2 for the second
- B. The token's number in the model's vocabulary, the fixed dictionary of about 151,000 tokens
- C. A random number chosen again for every prompt
- D. The number of letters in the token

**Your answer:**

**8.** *(review: 'From a business goal to an ML task')* What is a **feature**?

- A. The right answer of an example, such as "late" or "on time"
- B. A number measured on real users after a launch
- C. A new button in the app that a model is built for
- D. One input that a model looks at, such as the weight of the parcel

**Your answer:**

**9.** *(review: 'Indexes and query plans')* The plan of a query says `Seq Scan on geolocation`. What does the database do?

- A. It jumps straight to the matching rows with an index
- B. It reads only the rows that were added since the last query
- C. It sorts the table before reading it
- D. It reads every page of the table from the first to the last and checks every row

**Your answer:**

**10.** *(review: 'What RAG is, and the simplest one')* Our keyword search drops **stop words** such as "the", "how", "my" and "do". Why?

- A. They are too short for the computer to compare
- B. The model cannot read them
- C. They appear in almost every question and every page, so they say nothing about which page is meant
- D. They are always spelled differently in the handbook

**Your answer:**

**Done?** Check yourself in [Answers: quiz before](#answers-quiz-before), then come back and read the theory.

## Theory

What an embedding is, the measures of closeness one by one (each formula read out loud and worked through with small numbers first), how a model makes and learns embeddings, and what our model got right and wrong on the handbook. Every new word is explained the first time it appears. All the numbers about our model come from two commands, shown in the practice.

### 1. Meaning as a place on a map

'What RAG is, and the simplest one' showed the weak spot of keyword search: it sees words, not meaning. "How do I get my money back?" and "How do I get a refund?" ask the same thing and share no search word.

The idea of this iteration: give every text a **place**, written as a few numbers, so that texts with a similar meaning get places close to each other. Then "is this sentence about the same thing?" becomes "are these two places close?", which is arithmetic.

Think of a map. Lisbon is at latitude 38.7 and longitude -9.1, Porto at 41.1 and -8.6, Tokyo at 35.7 and 139.7. Two numbers say where a city is, and cities that are near each other have similar numbers. Nobody needs to know the cities to see that Lisbon and Porto are neighbors: the numbers say it.

A toy map of meaning, with two made-up numbers per word: the first says how much a word is "about money", the second how much it is "about parcels".

| Word | About money | About parcels |
|---|---|---|
| refund | 0.9 | 0.1 |
| money back | 0.8 | 0.2 |
| parcel | 0.1 | 0.9 |

"refund" and "money back" sit close together, "parcel" far away. An **embedding** is exactly this: a list of numbers that stands for a text, made so that texts with a similar meaning get similar lists. The program that makes it is an **embedding model**. Ours is **Qwen3-Embedding-0.6B** (made by the Qwen team at Alibaba, Apache 2.0 license, which allows any use; 596 million learned numbers, a 1.19 GB file in `~/models/`). Real embeddings differ from the toy in two ways: they have many more numbers, and no single number has a name such as "about money" (part 2).

### 2. Vectors and dimensions

A **vector** is an ordered list of numbers, such as (0.9, 0.1). "Ordered" matters: (0.9, 0.1) and (0.1, 0.9) are different vectors, as latitude 38 and longitude -9 is not latitude -9 and longitude 38. You can draw a vector of two numbers as an arrow from the point (0, 0) to the point it names.

The **dimension** of a vector is how many numbers it has. The toy map has dimension 2. Qwen3-Embedding-0.6B gives every text, a single word or a whole page, a vector of dimension **1024**. Here are the first five of the 1,024 numbers it gave "How do I get a refund?":

```
[-0.0292  0.0354 -0.0065 -0.0881  0.0473 ...]
```

None of them means anything on its own. The meaning is spread over all 1,024 numbers together, the way a face is not in one pixel of a photo. We cannot draw 1,024 directions, but the arithmetic of the next parts works the same for 2 numbers or 1,024: every formula is a sum over positions, and only the number of terms changes.

**What one vector costs in memory.** A number in **fp32** (32 bits) takes 4 bytes, in **fp16** (16 bits) 2 bytes. So

> memory = n × d × b

Read it as "the number of vectors, times the dimension, times the bytes per number". For the 573 sentences of our handbook in fp32: 573 × 1,024 × 4 = 2,347,008 bytes, about **2.35 MB**. One vector alone: 1,024 × 4 = **4,096 bytes** (2,048 in fp16). A million vectors: 1,000,000 × 4,096 bytes ≈ **4.10 GB**. This is one reason the model lets you keep fewer numbers (part 8), and why vector stores later in the course care about size.

### 3. The dot product: multiply and add

The **dot product** of two vectors a and b of the same dimension n is

> a · b = a₁ × b₁ + a₂ × b₂ + … + aₙ × bₙ

Read it as "a dot b is the first number of a times the first number of b, plus the second times the second, and so on to the last". The small numbers under the letters are positions: a₁ is the first number of a.

**A worked example.** a = (1, 2, 3), b = (4, 5, 6): a · b = 1 × 4 + 2 × 5 + 3 × 6 = 4 + 10 + 18 = **32**.

**On the toy map.** refund · money back = 0.9 × 0.8 + 0.1 × 0.2 = 0.72 + 0.02 = **0.74**. refund · parcel = 0.9 × 0.1 + 0.1 × 0.9 = 0.09 + 0.09 = **0.18**. A big product means the two vectors have big numbers in the same places: they "agree". That is why attention uses it to match a query with a key.

**Its weakness: it grows with length.** Write "REFUND!!!" as (1.8, 0.2), the vector of refund made twice as long: it points the same way, it is the same meaning said louder. Its dot product with money back is 1.8 × 0.8 + 0.2 × 0.2 = **1.48**, twice the 0.74 of plain "refund". The dot product mixes two things: how much two vectors point the same way, and how long they are. To compare meaning alone, we need to take the length out.

### 4. Length and normalization

The **length** of a vector v (also called its **norm**, or L2 norm, and written |v|) is

> |v| = √(v₁² + v₂² + … + vₙ²)

Read it as "the length of v is the square root of the sum of its numbers squared". Another way to write the same: |v| = √(v · v), the square root of the vector's dot product with itself. It is Pythagoras' rule: the arrow from (0, 0) to (3, 4) is the long side of a right triangle with sides 3 and 4.

**A worked example.** v = (3, 4): |v| = √(3² + 4²) = √(9 + 16) = √25 = **5**.

**Normalization of a vector** divides every number by the length:

> v̂ = v ÷ |v|

Read v̂ as "v hat": the vector v divided by its own length. (3, 4) becomes (3 ÷ 5, 4 ÷ 5) = **(0.6, 0.8)**. Check its length: √(0.36 + 0.64) = √1 = 1. A vector of length 1 is a **unit vector**. Normalization keeps the direction and throws away the length, like turning every arrow into an arrow of the same length that points the same way. "REFUND!!!" (1.8, 0.2) and "refund" (0.9, 0.1) become the same unit vector, about (0.994, 0.110).

One vector cannot be normalized: the **zero vector** (0, 0, …, 0) has length 0, and dividing by 0 is not allowed. It has no direction. scikit-learn (a well-known machine learning library), and our code, leave it as it is.

**Our model does this as its last step.** We opened it up (practice, step 3): before that step, "How do I get a refund?" has length **108.93**, "How do I get my money back?" **108.36**, "refund" **100.78**. The model's last part, called `Normalize`, divides each by its length, so every embedding it gives out has length 1. We measured 1.0001 for the first: the model ran in fp16, and 2-byte numbers round a little.

### 5. Cosine similarity: compare the directions

**Cosine similarity** compares only the directions of two vectors:

> cos(a, b) = (a · b) ÷ (|a| × |b|)

Read it as "the cosine similarity of a and b is their dot product divided by the product of their lengths". Dividing by the lengths takes them out, so only the direction is left. The answer is always between -1 and 1:

- **1**: the same direction. (3, 4) and (6, 8): a · b = 18 + 32 = 50, lengths 5 and 10, 50 ÷ 50 = **1**. Twice as long, the same meaning.
- **0**: a right angle, nothing in common. (1, 0) and (0, 1): 0 ÷ 1 = **0**.
- **-1**: opposite directions. (1, 2) and (-1, -2): -5 ÷ 5 = **-1**.

**A worked example.** a = (3, 4), b = (4, 3): a · b = 3 × 4 + 4 × 3 = 24; |a| = |b| = 5; cos = 24 ÷ (5 × 5) = 24 ÷ 25 = **0.96**. The name comes from school geometry: it is the cosine of the angle between the two arrows, here about 16 degrees (cos 0° = 1, cos 90° = 0, cos 180° = -1).

**On the toy map.** |refund| = √(0.81 + 0.01) = √0.82 ≈ 0.906, |money back| = √(0.64 + 0.04) = √0.68 ≈ 0.825, |parcel| ≈ 0.906. cos(refund, money back) = 0.74 ÷ (0.906 × 0.825) ≈ **0.991**; cos(refund, parcel) = 0.18 ÷ (0.906 × 0.906) ≈ **0.22**. And cos(REFUND!!!, money back) is also 0.991: shouting changed the dot product, not the cosine.

**Cosine similarity or dot product?** Put the two formulas together:

> a · b = |a| × |b| × cos(a, b)

Read it as "the dot product is length times length times cosine". So:

- The **dot product** answers "how much do they point the same way, **and how long are they**". With unnormalized vectors, a long vector can win against a closer one. With the query q = (1, 0): b = (10, 10) has q · b = **10** and cos ≈ 0.71; c = (1, 0.1) has q · c = **1** and cos ≈ 0.995. The dot product picks b, the cosine picks c.
- **Cosine similarity** answers only "how much do they point the same way".
- **For unit vectors they are the same number**, because both lengths are 1: a · b = 1 × 1 × cos(a, b). Our model gives unit vectors, so for it the dot product is the cosine. Before its last step, "How do I get a refund?" and "How do I get my money back?" had a dot product of **9,561.7** (about 108.9 × 108.4 × 0.810) and a cosine of **0.810**; after normalizing, the dot product is **0.810**.

This is why search systems normalize every stored vector once, when it is saved, and then use the dot product: it gives the cosine without the division, and the dot product is the cheapest thing to compute for millions of vectors (no square roots). When is the length worth keeping? When a model was trained to put meaning into it, for example some recommenders, where a longer vector stands for a more popular item; then the model's documentation says "use the dot product". The model card of Qwen3-Embedding-0.6B says cosine (`"similarity_fn_name": "cosine"` in its settings file).

### 6. Euclidean distance: the straight line

The **Euclidean distance** is the length of the straight line between the tips of two arrows:

> d(a, b) = |a − b| = √((a₁ − b₁)² + (a₂ − b₂)² + … + (aₙ − bₙ)²)

Read it as "the distance between a and b is the square root of the sum of the squared differences, position by position". (It is named after Euclid, the Greek who wrote down school geometry; it is also called the **L2 distance**.) Unlike the two measures above, **smaller means closer**: 0 means the same point.

**A worked example.** a = (1, 2), b = (4, 6): the differences are 3 and 4, so d = √(9 + 16) = √25 = **5**. It is the length of part 4, applied to the difference a − b.

**For unit vectors, distance and cosine say the same thing.** Then

> d(a, b)² = 2 − 2 × cos(a, b)

Read it as "the distance squared is two minus twice the cosine". Check with the unit vectors (0.6, 0.8) and (0.8, 0.6), whose cosine is 0.48 + 0.48 = 0.96: the differences are -0.2 and 0.2, so d² = 0.04 + 0.04 = 0.08, and 2 − 2 × 0.96 = 0.08. Equal. (Where it comes from: d² = (a − b) · (a − b) = a · a − 2 a · b + b · b = 1 − 2 cos + 1.) So for normalized vectors, the highest cosine is always the smallest distance, and the three measures put any list of vectors in **the same order**. Our tests check this on random vectors of 1,024 numbers.

**Without normalization they can disagree.** Query q = (1, 0), b = (10, 1), c = (0.5, 0.5). Cosine: b ≈ 0.995, c ≈ 0.71, so b wins. Distance: b is √(81 + 1) ≈ 9.06 away, c is √(0.25 + 0.25) ≈ 0.71 away, so c wins. b points the right way but is far out; c is near but points elsewhere.

| Measure | Formula | Range | Close means | Sees length? |
|---|---|---|---|---|
| Dot product | a · b | any number | big | yes |
| Cosine similarity | a · b ÷ (\|a\| × \|b\|) | -1 to 1 | big (1 = same direction) | no |
| Euclidean distance | \|a − b\| | 0 and up | small (0 = same point) | yes |

### 7. How a model makes an embedding

What happens inside Qwen3-Embedding-0.6B when it embeds "How do I get a refund?":

1. **Tokens.** The tokenizer cuts the text into 8 tokens: `How`, ` do`, ` I`, ` get`, ` a`, ` refund`, `?`, and an end marker `<|endoftext|>` that it adds itself.
2. **The transformer.** The same design as Qwen3-8B, smaller: an embedding layer turns each token into a vector of 1,024 numbers, and 28 layers of attention and feed-forward parts change each token's vector using the tokens before it. After the last layer, each token has a vector that says what it means **in this sentence**.
3. **Pooling:** turning the many token vectors into one vector for the whole text. Our model keeps the vector of the **last token**, the end marker. Its attention looks only back, so the last token is the only one that has seen the whole text. (Other embedding models take the average of all token vectors, called **mean pooling**.)
4. **Normalize:** divide by the length (part 4).

So the word "embedding" has two meanings, and an interviewer may test that you know both. The **embedding layer** of 'How a language model works' gives each token a fixed row of a table, the same row in every sentence. A **text embedding**, the subject of this page, comes out at the end of the whole model and depends on every word of the text: "bank" in "river bank" and in "bank account" starts from the same row and ends in different places.

### 8. How embeddings are learned

Nobody writes the numbers by hand. A model learns them from examples, and the trick is always the same: **texts that are used alike get pulled together**.

**word2vec (2013).** Tomas Mikolov and others at Google trained a small network to guess a word from the words around it (or the words around from the word). To do that well, words that appear in similar company must get similar vectors: "refund" and "reimbursement" both appear near "request", "card", "days". The famous side effect: the vector of "king" minus "man" plus "woman" lands near "queen". word2vec gives one vector per word, the same in every sentence. 'Words as vectors: word2vec' builds it by hand.

**Contrastive learning, for whole texts.** Modern embedding models are trained on **pairs** of texts that belong together: a question and the passage that answers it, a title and its article. Training shows the model a batch of pairs, say 32 questions and their 32 passages. For each question, the right passage must get a higher cosine than the 31 other passages of the batch. A softmax (the formula that turns scores into chances that add up to 100%) over the 32 cosines turns this into a loss, the number training makes smaller. Each step **pulls** each pair together and **pushes** the other passages away. That is why "refund" and "money back" land close: both appear in questions answered by the same kind of passage. 'Pull together, push apart' builds this training by hand.

**How Qwen3-Embedding was trained** (the Qwen team's report, *Qwen3 Embedding*, June 2025): it starts from the small language model Qwen3-0.6B. Stage 1 trains it contrastively on about **150 million** pairs that the larger Qwen3-32B wrote; stage 2 on about **7 million** labeled pairs from public question-and-answer sets and about **12 million** more synthetic pairs, kept only when their cosine was above 0.7; at the end several saved versions of the model are merged into one.

**Two settings this training gives.**

- **Fewer numbers.** The model was also trained so that the first numbers of the vector carry the most meaning (**Matryoshka** training, named after the Russian dolls that sit inside each other). Its card allows keeping 32 to 1,024 of them: cut, then normalize again. With 256 numbers, a quarter of the memory, our pairs moved by about 0.05 at most (practice, step 3): "refund" and "money back" went from 0.801 to 0.835, the card question from 0.665 to 0.717. 'Choosing an embedding model' measures what that costs a search.
- **An instruction for questions.** Searching is lopsided: a short question against long passages. The model was trained to read questions with an instruction in front, `Instruct: Given a web search query, retrieve relevant passages that answer the query` and `Query:` before the question, and passages without one. Its card says this usually helps by 1% to 5%. On our one question ("How long do I have to send back something I do not want?") it changed the cosines only a little: 0.639 to 0.642 for the 30-day return rule, 0.608 to 0.597 for the 90-day broken-item rule. 'Search by meaning in NumPy' uses it for every question.

### 9. What the numbers got right, and what they missed

We embedded twelve pairs on our server and computed the cosine with our own code (practice, step 3). The last column is what the keyword search of 'What RAG is' would see.

| Kind | Sentence 1 | Sentence 2 | Cosine | Shared search words |
|---|---|---|---|---|
| same meaning | How do I get a refund? | How do I get my money back? | **0.810** | none |
| same meaning | refund | money back | **0.801** | none |
| same meaning | refund | reimbursement | 0.741 | none |
| same meaning | Will I get my money back on the card I paid with? | The refund goes back the way you paid. | 0.665 | back, paid |
| other topic | How do I get a refund? | How do I track my parcel? | 0.552 | none |
| other topic | refund | kettle | **0.493** | none |
| other topic | How do I get a refund? | Live animals may never be sold on Orbit. | 0.215 | none |
| look alike | You can return an item because you changed your mind for **30** days after the delivery day. | the same with **90** days | **0.987** | 8 words |
| look alike | (the 30-day return rule above) | You can report a broken, faulty or wrong item for 90 days after the delivery day. | 0.732 | after, day, delivery, item |
| look alike | This item **can** be returned. | This item **cannot** be returned. | **0.814** | item, returned |
| look alike | My parcel arrived late. | My ride arrived late. | 0.804 | arrived, late |
| look alike | My parcel arrived late. | My food arrived late. | 0.838 | arrived, late |

What to read in it:

- **Meaning without shared words.** "refund" and "money back" share no word and get 0.801; keyword search would give them 0. This is what Ines asked about, and it works.
- **The numbers are not on an absolute scale.** "refund" and "kettle" have nothing in common and still get **0.493**, not 0. This model puts almost all texts at cosines between about 0.2 and 1. A rule such as "similar if the cosine is above 0.5" means nothing until you measure where your model puts related and unrelated texts. Only compare cosines of one model with each other.
- **Numbers are nearly invisible.** The 30-day rule and the same sentence with 90 days get **0.987**, closer than "refund" and "money back". One token of difference in a sentence of twenty barely moves the vector. For Orbit that is the dangerous case: the handbook has 30-day and 90-day rules on several pages.
- **"Not" is nearly invisible.** "can be returned" and "cannot be returned" get **0.814**, the same as two ways of asking for a refund.
- **Topic, not fact.** A late parcel and a late ride get 0.804, but the handbook gives them different rules.

The lesson: **a high cosine means "about the same thing", not "says the same thing"**. Search by meaning is good at finding the right neighborhood. Exact facts (numbers, names, "not") must still be checked by something that reads words: keyword search next to it ('Hybrid search'), a slower model that reads the question and the passage together ('Reranking'), and in the end the language model reading the page.

### 10. What an embedding costs

We timed the model on GPU 2 (in fp16, six runs) and on the processor (in fp32 with 40 threads, three runs). Each run gives a median; the table shows the lowest and the highest of these medians (practice, step 4):

| | One sentence at a time (median) | All 573 handbook sentences in batches of 32 |
|---|---|---|
| Graphics card (V100, fp16) | 42 to 58 ms per sentence | 1.11 to 1.22 s, **1.9 to 2.1 ms** per sentence |
| Processor (fp32) | 80 to 84 ms per sentence | 19.7 to 20.9 s, **34 to 36 ms** per sentence |

One sentence at a time, the card is not much faster than the processor. A short sentence gives the card very little to compute, and most of the 42 to 58 ms goes into the processor handing the card the hundreds of small steps of 28 layers, one after the other. That is also why this number jumped between runs: when other programs kept our server's processor busy, the card waited longer for its next step. A **batch** (several texts sent through the model together) fills the card: 18 batches of 32 took about 1.1 to 1.2 s, about 65 ms per batch, close to the time of one sentence alone, and steady from run to run. Per sentence the card is then about **17 times** faster than the processor (34 to 36 ms against about 2 ms).

What this means for a RAG system: embed the documents **once, ahead of time, in batches** (the whole handbook in about a second), and embed each customer's question **when it arrives**, alone, in about 40 to 60 ms. The model itself took **1.26 GB** of the card's memory at most, against 16 GB for Qwen3-8B: it can share a card with other work. All 573 handbook vectors take 2.35 MB.

### Key terms

| Term | Meaning |
|---|---|
| **Embedding** | A list of numbers that stands for a text (or a word, a picture, a product), made so that similar meanings get similar lists |
| **Vector** | An ordered list of numbers, such as (0.9, 0.1); it can be drawn as an arrow from (0, 0) |
| **Dimension** | How many numbers a vector has: 2 on the toy map, 1,024 for Qwen3-Embedding-0.6B |
| **Embedding model** | A model that turns a text into an embedding; ours is Qwen3-Embedding-0.6B |
| **Dot product** | Multiply two vectors position by position and add up: a₁b₁ + a₂b₂ + … ; it grows with the lengths |
| **Length of a vector** | Also called the norm or L2 norm: the square root of the sum of its numbers squared; \|(3, 4)\| = 5 |
| **Normalization of a vector** | Dividing a vector by its length, so it keeps its direction and gets length 1 |
| **Unit vector** | A vector of length 1 |
| **Cosine similarity** | The dot product divided by both lengths: the cosine of the angle between two vectors, from -1 to 1 |
| **Euclidean distance** | The straight-line distance between the tips of two vectors, \|a − b\|; also called the L2 distance |
| **Pooling** | Turning the vectors of all tokens into one vector for the text: the last token's (our model) or the average (mean pooling) |
| **word2vec** | A 2013 method that learns one vector per word by predicting a word from the words around it |
| **Contrastive learning** | Training on pairs that belong together: pull each pair's vectors together, push the other texts of the batch away |
| **Matryoshka embedding** | An embedding trained so its first numbers carry the most meaning, so it can be cut shorter |
| **Batch** | Several texts sent through a model together, which keeps a graphics card busy |

### Common mistakes

- Reading a cosine as a percentage of "sameness". 0.987 for the 30-day and the 90-day rule does not mean they say almost the same: embeddings barely see numbers.
- Picking a threshold ("above 0.5 is related") without measuring. "refund" and "kettle" got 0.493 with this model.
- Comparing cosines from two different embedding models. Each model has its own scale; vectors of two models cannot even be compared with each other.
- Using the dot product on vectors that are not normalized, and getting long vectors first. Normalize once when the vectors are stored; then the dot product is the cosine.
- Forgetting that a distance is "smaller is closer" while a similarity is "bigger is closer", and sorting the wrong way.
- Dividing by a zero length. A vector of zeros has no direction; decide what your code does with it (ours, like scikit-learn, gives a cosine of 0).
- Embedding the questions and the passages with different models or different settings. Both sides must come from the same model; only the instruction in front of questions differs.
- Timing an embedding model one sentence at a time on a graphics card and concluding the card is useless. In batches it was 17 times faster than the processor.

### Read more

- Tomas Mikolov and others, [*Efficient Estimation of Word Representations in Vector Space*](https://arxiv.org/abs/1301.3781) (2013): word2vec. The introduction and the "king − man + woman" examples are enough for now.
- Yanzhao Zhang and others, [*Qwen3 Embedding: Advancing Text Embedding and Reranking Through Foundation Models*](https://arxiv.org/abs/2506.05176) (2025): how our model was trained. Read section 3 for the training stages.
- The [model card of Qwen3-Embedding-0.6B](https://huggingface.co/Qwen/Qwen3-Embedding-0.6B): dimension, instructions, usage. A copy is `~/models/Qwen3-Embedding-0.6B/README.md`.
- [sentence-transformers: semantic textual similarity](https://sbert.net/docs/sentence_transformer/usage/semantic_textual_similarity.html): how the library compares embeddings, and which similarity functions it offers.
- [scikit-learn's `cosine_similarity`](https://scikit-learn.org/stable/modules/generated/sklearn.metrics.pairwise.cosine_similarity.html): the reference our tests compare with.

## Practice

Everything runs in one **terminal** (the text window where you type commands), in the project folder: `cd ~/orbit`. Step 1 needs no graphics card. Steps 2 to 4 load the embedding model on GPU 0 (`CUDA_VISIBLE_DEVICES=0`: use only the first graphics card), and need no model server and no database. **sentence-transformers** is the Python library that loads embedding models and runs them: `model.encode(texts)` gives one embedding per text.

This is a **Scratch** iteration: you write the key lines yourself. Your task is in [`gym/029-embeddings-meaning-as-numbers/`](../../gym/029-embeddings-meaning-as-numbers/) (the folder of tasks to solve, explained in [`gym/README.md`](../../gym/README.md)), and the finished version is in [`src/scratch/search/similarity.py`](../../src/scratch/search/similarity.py) (`src/scratch/` is the project's library of ideas built by hand, using only NumPy).

### 1. Fill the three gaps (5 min)

Open [`gym/029-embeddings-meaning-as-numbers/task.py`](../../gym/029-embeddings-meaning-as-numbers/task.py). Its top explains every word. `dot()` (the dot product: multiply position by position, add up) is given. Three places are marked `# YOUR CODE`:

1. **`length(v)`**: one line, the length of theory part 4: the square root (`np.sqrt`) of `dot(v, v)`.
2. **`normalize(v)`**: the vector divided by its length. If the length is 0 (the zero vector), return `v.copy()` instead: dividing by 0 is not allowed.
3. **`cosine_similarity(a, b)`**: the dot product divided by both lengths (theory part 5). If one length is 0, return 0.0.

Then run the tests (**pytest** is the tool that runs tests and reports which ones fail):

```bash
uv run pytest gym/029-embeddings-meaning-as-numbers
```

Before you write anything, 11 of the 14 tests fail. The tests use the small examples of the theory ((3, 4) has length 5, normalizes to (0.6, 0.8), and has a cosine of 0.96 with (4, 3)), then compare your functions with NumPy and scikit-learn on random vectors of 1,024 numbers, the size of our model's vectors. When you see `14 passed`, compare your lines with [Answers: practice](#answers-practice).

### 2. Your functions on real embeddings (1 min)

```bash
uv run python gym/029-embeddings-meaning-as-numbers/task.py
CUDA_VISIBLE_DEVICES=0 uv run python gym/029-embeddings-meaning-as-numbers/task.py --real
```

The first command prints your functions on the small numbers of the theory, and the toy map (refund against money back 0.991, against parcel 0.22). The second loads Qwen3-Embedding-0.6B in fp16 (about 2 seconds), embeds four sentences, and puts your cosine next to the model's own `model.similarity()`. What we got:

```
1024 numbers per sentence; the first five of the first sentence:
  [-0.0292  0.0354 -0.0065 -0.0881  0.0473] ... its length: 0.9999
  yours 0.810  model 0.810   'How do I get a refund?' vs 'How do I get my money back?'
  yours 0.814  model 0.814   'This item can be returned.' vs 'This item cannot be returned.'
  yours 0.483  model 0.483   'How do I get a refund?' vs 'This item cannot be returned.'
```

Your three lines and the library agree. The length is 0.9999 and not exactly 1 because the model computed in fp16 (2-byte numbers, about three correct digits).

### 3. The pairs, and the model opened up (2 min)

```bash
CUDA_VISIBLE_DEVICES=0 uv run python labs/029-embeddings-meaning-as-numbers/embed.py pairs
```

[`embed.py`](../../labs/029-embeddings-meaning-as-numbers/embed.py) is the lab script of this page (its top lists what it does). `pairs` embeds the twelve pairs of theory part 9 and computes every cosine with the finished code of `src/scratch`, checking each one against the model's own. What it printed, shortened:

```
SentenceTransformer(
  (0): Transformer({... 'architecture': 'Qwen3Model'})
  (1): Pooling({'embedding_dimension': 1024, 'pooling_mode': 'lasttoken', 'include_prompt': True})
  (2): Normalize({...})
)

Dimension: 1024. Length of the first vector: 1.0001

Cosine similarity of each pair (our code), and the words the pair shares:
  0.810  same meaning  'How do I get a refund?'  vs  'How do I get my money back?'   shared words: []
  0.801  same meaning  'refund'  vs  'money back'   shared words: []
  ...
  0.987  look alike    'You can return an item ... for 30 days ...'  vs  '... for 90 days ...'
  0.814  look alike    'This item can be returned.'  vs  'This item cannot be returned.'

Before the model normalizes them:
  length  108.931   'How do I get a refund?'
  length  108.357   'How do I get my money back?'
  length  100.776   'refund'
  dot product of the first two: 9,561.7
  cosine of the first two:      0.810
  dot product after normalize:  0.810

The same pairs with only the first 256 of the 1024 numbers:
  0.829 (1024 numbers: 0.810)  same meaning  'How do I get a refund?'
  0.835 (1024 numbers: 0.801)  same meaning  'refund'
  ...

Question: 'How long do I have to send back something I do not want?'
  without 0.639   with 0.642   'You can return an item because you changed your mind for 30 days after the delivery day.'
  without 0.608   with 0.597   'You can report a broken, faulty or wrong item for 90 days after the delivery day.'
```

What to look at:

- **The three parts of the model** (theory part 7): the transformer, the pooling that keeps the last token (`lasttoken`), and `Normalize`.
- **Before and after `Normalize`.** The script builds a second model from the first two parts only, so we can see the vectors before the last step: lengths of about 100, a dot product of 9,561.7, and the same cosine of 0.810 before and after. The cosine does not care about length; the dot product does.
- **256 numbers.** Cut to a quarter and normalized again, every cosine moved by about 0.05 at most (the largest change: 0.665 to 0.717).
- We ran `pairs` twice: the same numbers to the last digit.

### 4. Speed and memory (2 min)

```bash
CUDA_VISIBLE_DEVICES=0 uv run python labs/029-embeddings-meaning-as-numbers/embed.py speed
uv run python labs/029-embeddings-meaning-as-numbers/embed.py speed --device cpu
```

`speed` embeds the 36 questions of `evals/handbook_questions.json` (the handbook questions of 'What RAG is'), one at a time, five rounds, and takes the median; then all 573 sentences of the handbook in batches of 32, three rounds; then it prints the memory. The first command took about 27 seconds on our server, the second (the processor) about a minute and a half. Ours, from GPU 2:

```
Device: cuda. Model loaded in 1.8 s.
One sentence at a time: median 57.5 ms per sentence
573 handbook sentences in batches of 32: 1.17 s, 2.04 ms per sentence
Dimension 1024: 4,096 bytes in fp32, 2,048 in fp16
All 573 handbook sentences in fp32: 2.35 MB
One million such vectors in fp32: 4.10 GB
Most memory the model used on the card: 1.26 GB
```

and from the processor:

```
Device: cpu. Model loaded in 1.5 s.
Processor threads used by PyTorch: 40
One sentence at a time: median 80.0 ms per sentence
573 handbook sentences in batches of 32: 20.27 s, 35.38 ms per sentence
```

Other people share our server, so your numbers will differ. Over six runs on the card, one sentence alone took between 42.2 and 58.3 ms (the time depends on how busy the processor is), and a sentence in a batch between 1.94 and 2.13 ms; three runs on the processor gave 80.0 to 84.1 ms and 34.36 to 36.42 ms. The pattern is what matters (theory part 10): alone, the card wins a little; in batches it wins about 17 times.

### 5. The tests (no graphics card needed)

```bash
uv run pytest tests/test_scratch_similarity.py
```

[`tests/test_scratch_similarity.py`](../../tests/test_scratch_similarity.py) compares the finished code with three references: NumPy (`np.dot`, `np.linalg.norm`), scikit-learn (`normalize`, `cosine_similarity`, `euclidean_distances`) and sentence-transformers (`util.cos_sim` and `util.dot_score`, the functions behind `model.similarity()`). It also checks the facts of the theory: the cosine does not change when a vector gets longer and the dot product does; for unit vectors the dot product is the cosine and the distance squared is 2 − 2 × cosine; and all three measures put unit vectors in the same order. On our server: `11 passed` in about 6 seconds, most of it loading the libraries.

### What you built

- The three key lines of similarity, written by you: the length, normalization and cosine similarity: [`gym/029-embeddings-meaning-as-numbers/task.py`](../../gym/029-embeddings-meaning-as-numbers/task.py)
- The finished version in the library of ideas built by hand, for two vectors and for whole tables of vectors, with the dot product and the Euclidean distance: [`src/scratch/search/similarity.py`](../../src/scratch/search/similarity.py), tested against NumPy, scikit-learn and sentence-transformers in [`tests/test_scratch_similarity.py`](../../tests/test_scratch_similarity.py)
- A lab script that embeds handbook sentences, opens the model up and measures its speed and memory: [`labs/029-embeddings-meaning-as-numbers/embed.py`](../../labs/029-embeddings-meaning-as-numbers/embed.py)
- An answer for Ines: yes, "money back" lands next to "refund" (0.801, with no shared word, where keyword search sees nothing); no, the numbers alone cannot tell 30 days from 90 days (0.987) or "can" from "cannot" (0.814), so search by meaning finds the right neighborhood and something that reads the words must check the facts. One question costs about 40 to 60 ms to embed; the whole handbook about a second, in batches.

## Quiz after

Ten questions about what you just did and saw. A few words used in them: an **embedding** is a list of numbers that a model makes from a text so that similar meanings get similar lists; a **vector** is a list of numbers; **cosine similarity** compares the directions of two vectors, from -1 to 1; the **handbook** is Orbit's invented book of rules. Answer all 10, then check them in [Answers: quiz after](#answers-quiz-after).

**1.** "refund" and "money back" got a cosine similarity of 0.801, and they share no search word. What does this show?

- A. The model has a built-in list of synonyms that someone typed in
- B. The two phrases appear on the same handbook page, and the model read the handbook
- C. The model places texts by meaning, learned from how texts are used, so it finds a match where keyword search would score 0
- D. Any two short phrases get a cosine near 0.8

**Your answer:**

**2.** The 30-day return rule and the same sentence with 90 days got a cosine of 0.987, higher than "refund" and "money back". What follows for Orbit's assistant?

- A. The two rules mean almost the same, so either answer is fine
- B. The model is broken and must be replaced
- C. The cosine must be computed in fp32 instead of fp16 to see the difference
- D. Embeddings barely see a changed number, so search by meaning can bring the wrong rule; exact facts must be checked by something that reads the words

**Your answer:**

**3.** Before the model's last step, "How do I get a refund?" and "How do I get my money back?" had lengths of about 108.9 and 108.4, a dot product of 9,561.7 and a cosine of 0.810. After normalizing, the dot product was 0.810. Why?

- A. Normalizing changes the direction of the vectors until they agree
- B. The dot product is length × length × cosine; after normalizing both lengths are 1, so the dot product equals the cosine
- C. The dot product of any two vectors is always between -1 and 1
- D. The model rounds every number to three digits

**Your answer:**

**4.** What is the cosine similarity of (3, 4) and (4, 3)?

- A. 0.04
- B. 0.75
- C. 0.96
- D. 24

**Your answer:**

**5.** What does `normalize([3, 4])` return?

- A. [3, 4], unchanged, because it is already a vector
- B. [0.75, 1.0], every number divided by the largest
- C. [0.6, 0.8], every number divided by the length 5
- D. [0.5, 0.5], the same share for each number

**Your answer:**

**6.** One sentence at a time, the graphics card took 42 to 58 ms and the processor about 80 ms. In batches of 32 it was about 2 ms against about 35 ms per sentence. Why does batching help the card so much more?

- A. One short sentence leaves the card mostly waiting for its next small step; a batch of 32 took about as long as one sentence, so the cost per sentence fell to a thirtieth
- B. In batches, the card switches from fp16 to a faster number format
- C. Batches skip the normalization step
- D. The processor cannot run batches at all

**Your answer:**

**7.** How much memory do one million embeddings of Qwen3-Embedding-0.6B take in fp32 (4 bytes per number)?

- A. About 4.1 MB
- B. About 4.1 GB
- C. About 41 GB
- D. About 4.1 TB

**Your answer:**

**8.** All vectors are normalized. You sort the same handbook sentences by cosine similarity (highest first), by dot product (highest first) and by Euclidean distance (smallest first). What do you get?

- A. Three different orders, because the three measures answer different questions
- B. The same order for cosine and dot product, but a reversed order for distance
- C. The same order for cosine and distance, but a different one for the dot product
- D. The same order three times, because for unit vectors the dot product is the cosine and the distance squared is 2 − 2 × cosine

**Your answer:**

**9.** "refund" and "kettle" got a cosine of 0.493. A colleague proposes "a passage is related to the question when the cosine is above 0.5". What is wrong with that?

- A. Cosines of this model are not on an absolute scale: even unrelated texts get about 0.2 to 0.5, so a threshold must be measured on related and unrelated pairs of this model first
- B. Nothing: 0.5 is the standard threshold for every embedding model
- C. The cosine of unrelated texts is always exactly 0, so 0.493 must be an error
- D. Thresholds only work with Euclidean distance

**Your answer:**

**10.** How does Qwen3-Embedding-0.6B turn the 8 tokens of "How do I get a refund?" into one vector?

- A. It adds up the token IDs and divides by 8
- B. After 28 layers it keeps the vector of the last token, the end marker it adds, which is the only one whose attention has seen the whole text, and then normalizes it
- C. It keeps the vector of the first token, "How"
- D. It looks up the sentence in a table of 1,024 known sentences

**Your answer:**

**Done?** Check yourself in [Answers: quiz after](#answers-quiz-after).

## Interview questions

After this iteration you can answer these. Pick two, say your answer out loud in under 2 minutes, then compare with the [model answers](#answers-interview-questions) at the end of this page.

A few words appear in almost every question:

- **Embedding:** a list of numbers (a **vector**) that a model makes from a text, so that similar meanings get similar lists.
- **Cosine similarity:** the dot product of two vectors divided by both their lengths; it compares only their directions.
- **Normalize:** divide a vector by its length, so it has length 1.

### AI engineering

**1. What is an embedding, and how are embeddings learned?**

*Think of the map with places, of what happens inside the model (tokens, layers, pooling), and of the two ways of learning: predicting nearby words, and pulling pairs together.*

**2. What is the difference between cosine similarity, the dot product and Euclidean distance? When does normalization matter?**

*Think of the formula that joins the dot product and the cosine, of what length means, and of what happens to all three when every vector has length 1.*

**3. What do embeddings get wrong, and what do you do about it?**

*Think of 30 against 90 days, "can" against "cannot", and of the score of two unrelated words.*

### Python

**4. Write cosine similarity in NumPy, for two vectors and for two tables of vectors.**

*Think of the dot product, the lengths, the zero vector, and of normalizing the rows first so that one matrix product gives every cosine.*

**5. You have a question's embedding and 10,000 passage embeddings. Return the k passages with the highest cosine.**

*Think of normalizing once, one matrix product, and a way to find the k largest numbers without sorting all 10,000.*

### From the question banks

The folder [questions/](../../questions/) holds three lists of interview questions, with an estimate of how often each one is asked: **AI** (AI engineering), **DE** (data engineering) and **ML** (machine learning engineering). The number is the question's number in its list. This iteration prepares you for the questions below. Ask yourself each one. The last column says where on this page the answer is.

| Bank | Question | Where the answer is |
|---|---|---|
| AI 11 | Cosine similarity, dot product or L2 distance? And why normalize? | [Interview question 2](#answers-interview-questions), [Theory, parts 3 to 6](#3-the-dot-product-multiply-and-add) |
| AI 69 · ML 179 | What are embeddings, and how are they learned (for example word2vec)? | [Interview question 1](#answers-interview-questions), [Theory, parts 1, 7 and 8](#8-how-embeddings-are-learned) |
| AI 437 | Write cosine similarity in NumPy | [Interview question 4](#answers-interview-questions), [Practice, step 1](#1-fill-the-three-gaps-5-min) and [Answers: practice](#answers-practice) |
| ML 105 | Find the top k embeddings by cosine similarity | [Interview question 5](#answers-interview-questions); 'Search by meaning in NumPy' builds it |

## Finish

1. Add a row for this iteration to the [progress table](../README.md#progress), with your two quiz scores and the date, for example:

```
| 029 | [Embeddings: meaning as numbers](phase-03-rag-basics/029-embeddings-meaning-as-numbers.md) | Scratch | 6/10 | 9/10 | 2027-01-21 |
```

2. Add what you measured to the [scoreboard](../../docs/scoreboard.md), with your own numbers from steps 3 and 4 of the practice (put the next free number in the first column). A row there always says what it was compared with; here, the graphics card against the processor, and our similarity code against the library:

```
| N | 029 · Embeddings: meaning as numbers | Qwen3-Embedding-0.6B, fp16 on one V100: time to embed (1,024 numbers per text, 4,096 bytes in fp32); cosines by scratch.search.similarity | 42 to 58 ms per sentence alone, 2.0 ms in batches of 32 (573 handbook sentences); refund/money back 0.801, 30 vs 90 days 0.987 | processor, fp32: 80 ms and 35 ms; sentence-transformers' own cosine: equal to 4 digits | `uv run python labs/029-embeddings-meaning-as-numbers/embed.py speed` and `... pairs` |
```

3. Update the counts in the README (how many iterations you have finished, how ready you are for each interview, how far the next milestone is):

```bash
uv run python scripts/build_roadmap.py
```

4. Save a snapshot of your work in git (the project's history) and upload it. Your filled-in `task.py` goes in too: it is your solution.

```bash
git status
git add -A
git commit -m "Iteration 029: embeddings, meaning as numbers"
git push
```

## Answers

Open each part only after you have answered its questions.

### Answers: quiz before

**1. A.** Taught in 'How a language model works'. Multiply position by position and add up: 2 × 1 + 0 × 3 + 1 × 4 = 2 + 0 + 4 = **6**. This iteration uses the same sum to compare two sentences instead of a query and a key.
*Why not the others:* B: 7 = 2 × 3 + 0 × 4 + 1 × 1 multiplies numbers from different positions; the first must go with the first. C: 11 adds all six numbers without multiplying. D: 24 multiplies the two sums, (2 + 0 + 1) × (1 + 3 + 4) = 3 × 8.

**2. B.** Taught in 'How a language model works'. The embedding layer is a learned table with one row per token of the vocabulary: 151,936 rows of 4,096 numbers in Qwen3-8B, 622 million numbers. Each token ID picks its row. The same row is used in every sentence; a text embedding, this iteration's subject, comes out at the end of the whole model instead.
*Why not the others:* A: counting is not what the layer does. C: tokens become numbers, not other words. D: every token keeps its own vector of 4,096 numbers.

**3. D.** Taught in 'What RAG is, and the simplest one'. Keyword search compares words after lower case, the stop words and a crude stemming that removes one final "s". "money" and "back" are not "refund", so the page gets no credit for the meaning they share. Search by meaning, prepared in this iteration, is the fix.
*Why not the others:* A: it looks at the page's text and counts title words twice; it does not ignore the question. B: short questions work when their words are on the page. C: the handbook and the questions are in English.

**4. A.** Taught in 'What RAG is, and the simplest one'. Grounding gives the model the true facts in its prompt, so that it answers from them; with the right page in the prompt, 30 of 30 answers were right, against 6 without.
*Why not the others:* B: that is fine-tuning, which changes the weights. C: temperature 0 makes answers repeatable, not true. D: that is a filter on the output, not grounding.

**5. A.** Taught in 'What RAG is, and the simplest one'. The score counts the question words found on a page, and a long page contains more different words, so it matches more question words by chance. Scores that adjust for length (BM25) and cutting pages into pieces ('Chunking') fix it.
*Why not the others:* B: there is no bonus for lines; only title words count double. C: ties are ordered by file name, not by length. D: the index has no weights.

**6. C.** Taught in 'Look before you model'. Latitude and longitude are angles on a ball, so the straight-line formula of a flat map is wrong over long distances; the haversine formula follows the curve of the Earth and gives kilometres. This iteration uses another distance, the Euclidean distance between two vectors, which is the straight line in a space of many dimensions.
*Why not the others:* A: zip code areas only gave the map positions. B: both coordinates matter. D: no website was asked; the distance is computed from the `geolocation` table.

**7. B.** Taught in 'Tokens and generation'. Every token has a fixed number in the vocabulary, about 151,000 entries for Qwen3; " refund" is 20965 in our embedding model's tokenizer. The model sees only these numbers, never letters.
*Why not the others:* A: the position is a separate piece of information. C: the IDs are fixed, the same for every prompt. D: the length of a token has nothing to do with its number.

**8. D.** Taught in 'From a business goal to an ML task'. A feature is one input a model looks at, such as the weight of a parcel or the distance to the customer. An embedding is a long list of features that a model computes from a text by itself, instead of a person choosing them.
*Why not the others:* A: that is the label. B: that is an online metric. C: a product feature is a different meaning of the word.

**9. D.** Taught in 'Indexes and query plans'. A sequential scan reads the whole table from the first page to the last and checks every row against the condition. Comparing a question with every stored vector, one by one, is the same idea for search by meaning; 'Search by meaning in NumPy' does exactly that.
*Why not the others:* A: that is an index scan. B: the database keeps no list of "new since last time" for this. C: nothing is sorted.

**10. C.** Taught in 'What RAG is, and the simplest one'. "the", "how" and "my" appear in almost every question and every page, so a match on them says nothing about which page is meant, and they would favor long pages even more.
*Why not the others:* A: the computer compares short words as easily as long ones. B: the language model reads them fine; this is about the search. D: they are spelled the same everywhere.

### Answers: quiz after

**1. C.** An embedding model learns its numbers from how texts are used (in training, questions about refunds and about money back were answered by the same kind of passage), so the two phrases land in nearby places. Keyword search, which needs the same word, would give this pair 0.
*Why not the others:* A: nobody typed a list; the closeness was learned. B: the model has never read Orbit's handbook. D: "refund" and "kettle", also short, got 0.493, and "How do I get a refund?" and a sentence about live animals 0.215.

**2. D.** One changed token in a sentence of about twenty moves the vector very little, so a question about 90 days can find the 30-day rule as easily. Search by meaning finds the neighborhood; keyword search next to it, a reranker and the language model reading the page must check the exact facts.
*Why not the others:* A: 30 and 90 days are different rules for a customer. B: every embedding model behaves like this to some degree; it is a limit of the method. C: fp16 rounds numbers at about the fourth digit (the length of a vector came out 1.0001 instead of 1), far too little to hide the difference between two rules.

**3. B.** a · b = |a| × |b| × cos(a, b): 108.9 × 108.4 × 0.810 ≈ 9,562. Normalizing divides each vector by its length, so both lengths become 1 and the dot product becomes 1 × 1 × 0.810. That is why stored vectors are normalized once, and the dot product is then used as the cosine.
*Why not the others:* A: normalizing keeps the direction; it only changes the length. C: 9,561.7 is a dot product far above 1. D: no rounding is involved; 0.810 comes out exactly by the formula.

**4. C.** a · b = 3 × 4 + 4 × 3 = 24; both lengths are √(9 + 16) = 5; 24 ÷ (5 × 5) = **0.96**. The angle between the two arrows is about 16 degrees.
*Why not the others:* A: 0.04 is 1 − 0.96. B: 0.75 is 3 ÷ 4, one number divided by another. D: 24 is the dot product before dividing by the lengths.

**5. C.** The length of (3, 4) is √(9 + 16) = 5, so normalize gives (3 ÷ 5, 4 ÷ 5) = (0.6, 0.8), whose length is √(0.36 + 0.64) = 1. The direction is the same.
*Why not the others:* A: only a vector that already has length 1 stays unchanged. B: dividing by the largest number gives a largest number of 1, but the length is 1.25, not 1. D: (0.5, 0.5) points in another direction.

**6. A.** A short sentence gives the card very little to compute, and the time goes into starting the hundreds of small steps of 28 layers one after the other. A batch of 32 does all 32 sentences in each step: 18 batches took about 1.2 s, about 65 ms each, close to one sentence alone. The processor gains less, because it was already busy computing.
*Why not the others:* B: the card used fp16 in both cases. C: normalization runs for every text in both cases. D: the processor also ran batches; it took 34 to 36 ms per sentence.

**7. B.** 1,000,000 × 1,024 numbers × 4 bytes = 4,096,000,000 bytes ≈ **4.1 GB**. In fp16 it would be half, and with 256 numbers instead of 1,024 a quarter.
*Why not the others:* A: 4.1 MB is about the size of a thousand vectors. C and D: ten and a thousand times too much.

**8. D.** For unit vectors, a · b = cos(a, b), and d(a, b)² = 2 − 2 × cos(a, b): the highest cosine is the highest dot product and the smallest distance. Our tests check this on random vectors of 1,024 numbers.
*Why not the others:* A: they disagree only when the vectors have different lengths. B: sorting distance from smallest first gives the same order, not a reversed one. C: for unit vectors the dot product equals the cosine.

**9. A.** With this model, unrelated texts got cosines from about 0.2 ("refund" and live animals, 0.215) to about 0.5 ("refund" and "kettle", 0.493), and real matches 0.67 to 0.81. A fixed 0.5 from nowhere would let "kettle" in at 0.493 and only just. Each model has its own scale: measure on pairs you know before choosing a threshold.
*Why not the others:* B: there is no standard threshold across models. C: unrelated texts rarely get exactly 0 in real models. D: distances need measured thresholds just as much.

**10. B.** The tokenizer adds `<|endoftext|>` at the end; after 28 layers, the pooling step keeps that last token's vector (`pooling_mode: lasttoken`), because with attention that only looks back it is the only token that has seen every word. The `Normalize` step then gives it length 1.
*Why not the others:* A: token IDs are dictionary numbers; adding them means nothing. C: the first token has seen only itself. D: the model computes a new vector for any text; it has no table of sentences.

### Answers: interview questions

#### 1. What is an embedding, and how are embeddings learned?

- **What it is.** An embedding is a vector of numbers (here 1,024) that a model computes for an item (a text, a word, a product, a picture), so that items with similar meaning end up close together, by cosine similarity or distance. Closeness by meaning becomes arithmetic. Dimensions have no names; the meaning is spread over all of them.
- **Token embeddings and text embeddings.** A language model's embedding layer is a lookup table, one fixed vector per token. A text embedding is the output of a whole model: tokens go through a transformer (28 layers in Qwen3-Embedding-0.6B), then **pooling** turns the token vectors into one (the last token's for decoder models like ours, the average for many encoder models, which read the text in both directions, such as the BERT family), then usually normalization to length 1. It depends on context: "bank" in "river bank" and "bank account" differ.
- **How they are learned.** **word2vec** (Mikolov and others, 2013): predict a word from its neighbors (CBOW, "continuous bag of words") or the neighbors from a word (skip-gram), with negative sampling (also pushing the word away from a few random words); words in similar contexts get similar vectors, one per word, no context. Modern text embeddings: **contrastive learning** on pairs (question and passage, title and body): an InfoNCE loss (a softmax over the cosines of a question with its positive passage and many negatives, divided by a temperature) pulls positives together and pushes apart the negatives: the other passages of the batch, and hard negatives (passages that look similar but do not answer). Qwen3-Embedding: starts from a pretrained language model (Qwen3-0.6B), then about 150 million synthetic pairs written by Qwen3-32B, then about 7 million labeled and 12 million filtered synthetic pairs, then merging of several saved versions (checkpoints) into one. Matryoshka training makes the first dimensions carry the most meaning, so vectors can be cut to 256 or fewer.
- **Uses:** semantic search and RAG, clustering, deduplication, classification features, recommendation (item and user embeddings).

#### 2. What is the difference between cosine similarity, the dot product and Euclidean distance? When does normalization matter?

- **Dot product** a · b = Σ aᵢbᵢ: grows with the lengths and the agreement. **Cosine** = a · b ÷ (|a||b|): only the angle, from -1 to 1. **Euclidean (L2) distance** |a − b|: smaller is closer, sees length and direction.
- They are tied by a · b = |a||b| cos θ and, for unit vectors, ‖a − b‖² = 2 − 2 cos θ. So **after normalization all three rank identically**, and the dot product is the cheapest (no division, no square root): normalize once at write time, use the dot product (inner product) at query time. Our model's vectors come out normalized.
- **Without normalization they disagree.** With the query (1, 0), the dot product prefers (10, 10) (score 10, cosine 0.71) over (1, 0.1) (score 1, cosine 0.995); the distance can prefer a near vector that points elsewhere.
- **When to keep the length:** when the model was trained with a dot product and length carries information (popularity in two-tower recommenders, which embed users and items with two separate models, some retrieval models trained with an inner-product loss). Rule: use the similarity the model was trained with, which the model card states ("cosine" for Qwen3-Embedding-0.6B).
- **In practice:** vector stores offer all three (pgvector, PostgreSQL's extension for vectors: `<=>` cosine distance, `<#>` negative inner product, `<->` L2); choose the one matching the model, and remember that a distance sorts ascending.

#### 3. What do embeddings get wrong, and what do you do about it?

- **Numbers and exact values:** our 30-day and 90-day versions of a sentence scored 0.987, higher than a real paraphrase (0.810). **Negation:** "can" and "cannot be returned" 0.814. **Topic over fact:** late parcel and late ride 0.804, although the rules differ. **Rare names, codes and ids** (an order id, a product code): poorly represented.
- **No absolute scale:** unrelated "refund" and "kettle" 0.493. Thresholds must be calibrated per model on labeled pairs; scores of two models cannot be compared.
- **Domain shift:** a general model may not know company words; fine-tuning on your own pairs helps ('Fine-tune the search model').
- **Fixes:** hybrid search (keywords, which catch exact numbers and names, combined with embeddings); a reranker (a cross-encoder that reads the question and the passage together); metadata filters (page type, date, audience); good chunking so each chunk has one topic; the instruction prefix for queries; and a language model that reads the retrieved text and answers from it, with an evaluation set that contains look-alike questions.

#### 4. Write cosine similarity in NumPy, for two vectors and for two tables of vectors.

```python
import numpy as np


def cosine(a: np.ndarray, b: np.ndarray) -> float:
    """Cosine similarity of two vectors; 0.0 if one of them is all zeros."""
    na, nb = np.linalg.norm(a), np.linalg.norm(b)
    if na == 0.0 or nb == 0.0:
        return 0.0
    return float(a @ b / (na * nb))


def cosine_matrix(A: np.ndarray, B: np.ndarray) -> np.ndarray:
    """Cosine of every row of A (n, d) with every row of B (m, d): shape (n, m)."""
    A_norms = np.linalg.norm(A, axis=1, keepdims=True)  # shape (n, 1)
    B_norms = np.linalg.norm(B, axis=1, keepdims=True)  # shape (m, 1)
    A_unit = A / np.where(A_norms == 0, 1.0, A_norms)  # zero rows stay zero
    B_unit = B / np.where(B_norms == 0, 1.0, B_norms)
    return A_unit @ B_unit.T  # one matrix product: all n * m dot products
```

Points to say: `@` is the matrix product (and the dot product for two 1-D arrays); `keepdims=True` keeps the norms as a column so the division is row by row; guard the zero vector (scikit-learn returns 0 there, sentence-transformers clamps the norm with a tiny number); in fp16, convert to fp32 first; the matrix version is one BLAS call (the fast low-level library NumPy uses for matrix math), hundreds of times faster than a Python loop. Check against `sklearn.metrics.pairwise.cosine_similarity`, as our tests do.

#### 5. You have a question's embedding and 10,000 passage embeddings. Return the k passages with the highest cosine.

```python
import numpy as np


def top_k(query: np.ndarray, passages: np.ndarray, k: int = 5) -> list[tuple[int, float]]:
    """Indices and cosines of the k passages most similar to the query, best first."""
    P = passages / np.linalg.norm(passages, axis=1, keepdims=True)  # do this once, at indexing
    q = query / np.linalg.norm(query)
    scores = P @ q  # shape (10_000,): every cosine at once
    k = min(k, len(scores))
    best = np.argpartition(-scores, k - 1)[:k]  # the k largest, in no order: O(n)
    best = best[np.argsort(-scores[best])]  # sort only those k
    return [(int(i), float(scores[i])) for i in best]
```

Points to say: normalize the passages once when they are stored; `argpartition` finds the k largest in linear time instead of sorting all n (O(n + k log k) against O(n log n)), like the heap of 'Drill: count things with Python'; this exact, brute-force search reads every vector, which is fine for thousands to a few million; beyond that, approximate indexes (HNSW, a network of neighbors to walk through; IVF, groups of vectors of which only the nearest are searched) trade a little recall (the share of the true top k that is found) for much speed ('How vector indexes work'). 'Search by meaning in NumPy' builds this for the handbook.

### Answers: practice

The three gaps of `gym/029-embeddings-meaning-as-numbers/task.py`:

```python
def length(v) -> float:
    """The length of a vector: the square root of its dot product with itself."""
    return float(np.sqrt(dot(v, v)))


def normalize(v) -> np.ndarray:
    """The vector divided by its length: the same direction, length 1."""
    v = np.asarray(v, dtype=np.float64)
    size = length(v)
    if size == 0.0:
        return v.copy()  # the zero vector has no direction: leave it as it is
    return v / size  # NumPy divides every number by the length


def cosine_similarity(a, b) -> float:
    """How alike the directions of two vectors are: (a . b) / (|a| * |b|)."""
    size_a, size_b = length(a), length(b)
    if size_a == 0.0 or size_b == 0.0:
        return 0.0
    return dot(a, b) / (size_a * size_b)
```

Things to notice:

- `length()` reuses `dot()`: the length is the square root of a vector's dot product with itself. `np.linalg.norm(v)` is the library's version.
- `normalize()` returns a new array and leaves the input alone; the test `test_normalize_leaves_a_zero_vector_alone` checks the zero vector.
- `cosine_similarity()` could also be written as `dot(normalize(a), normalize(b))`: the dot product of two unit vectors is their cosine. It is the same idea that lets a search normalize stored vectors once.
- The finished version, [`src/scratch/search/similarity.py`](../../src/scratch/search/similarity.py), adds `normalize_rows()`, `cosine_matrix()` and `euclidean_matrix()` for whole tables of vectors.

<!-- nav:start -->
**Previous:** [028 · What RAG is, and the simplest one](028-what-rag-is-and-the-simplest-one.md) · **Next:** [030 · Search by meaning in NumPy](030-search-by-meaning-in-numpy.md) · [Phase 03: Ask the documents](README.md) · [Roadmap](../../ROADMAP.md)

**Next milestone:** *The assistant answers from the handbook and shows where it found the answer.* (The whole RAG pipeline, in 3 iterations)
<!-- nav:end -->
