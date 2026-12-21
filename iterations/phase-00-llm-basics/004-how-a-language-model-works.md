# 004 · How a language model works

`AI` · `Lab` · [Phase 00: Talk to a model](README.md) · 30 minutes

**Goal:** build the big picture of a language model from five small experiments on Qwen3-8B: count its 8 billion learned numbers, watch it predict a sentence token by token, see what training on instructions changed, look at its attention, and catch it inventing facts about Orbit.

**You will learn:** what next-token prediction is and how a model learns it (pretraining), how a text predictor becomes an assistant (fine-tuning and instruction tuning), what a transformer and attention are, why a model states false things with full confidence (hallucination), and what open and closed weights mean for an engineer.

**Words you need first:**

- **LLM** (large language model): a program that learned from a huge amount of text to guess what comes next. We run **Qwen3-8B** on our own server.
- **Token:** a small piece of text (a word, part of a word, a digit) that the model reads and writes as one unit.
- **Logit and softmax:** the model gives a raw score (a logit) to every possible next token; softmax turns the scores into chances that add up to 100%. Both come from 'Tokens and generation'.
- **GPU** (graphics card): the chip that does the model's calculations. Our server has 8 of them, of the type NVIDIA V100.
- **Chat template:** the exact text format, with special marker tokens, in which the messages of a chat are wrapped before the model reads them ('Messages, roles and the context window').

> **From Leo, head of customer support:** In a test yesterday, our assistant told a customer that Orbit's support is open around the clock, and gave a phone number. We have no night shift, and that number is not ours. It said both as calmly as it says everything else. Before this thing talks to real customers, I need to understand how it works inside, and why it makes things up so confidently.

## How to use this page

Everything for this iteration is on this one page. Work from top to bottom, and do not look at the answers before you have answered.

| Step | What you do | Time |
|---|---|---|
| [Quiz before](#quiz-before) | Answer 10 review questions about earlier iterations, then check them | 5 min |
| [Theory](#theory) | Read the ideas behind this iteration | 5 min |
| [Practice](#practice) | Run the five experiments and read what they print | 10 min |
| [Quiz after](#quiz-after) | Answer 10 questions about what you saw, then check them | 5 min |
| [Interview questions](#interview-questions) | Answer two out loud, then compare with the model answers | 5 min |
| [Finish](#finish) | Write down your scores and what you measured, and save your work | 2 min |
| [Answers](#answers) | All the answers, at the end of the page | |

## Quiz before

These 10 questions are about what earlier iterations taught: the ideas this page builds on (tokens, logits, the chat template, the KV cache, attention) and two older ones. Each question names the iteration it comes from, and nothing in it is new. Write your answer on the **Your answer** line under each question, or run `uv run python scripts/quiz.py 004` to answer by clicking. Answer all 10 first, and only then check them in [Answers: quiz before](#answers-quiz-before) at the end of this page. If you get one wrong, reread that part of the iteration it names.

A few words used below: an **LLM** (large language model) is a program that learned from lots of text to guess what comes next. A **token** is a small piece of text that the model reads and writes as one unit. **Qwen3-8B** is the LLM we run on our own server.

**1.** *(review: 'Tokens and generation')* Each time the model runs once over the text (this is called a forward pass), what does it give back?

- A. The ID number of the next token, already chosen
- B. A whole sentence of the answer at once
- C. Chances for the ten most likely next words only
- D. A logit (a raw score) for every token in its vocabulary (its dictionary of tokens): about 152,000 numbers

**Your answer:**

**2.** *(review: 'Setup and first LLM call')* Qwen3-8B has about 8.2 billion parameters (the numbers it learned in training). We store each one in fp16, a number format that takes 2 bytes. About how much memory do the parameters need?

- A. About 4 GB
- B. About 8 GB
- C. About 16 GB
- D. About 32 GB

**Your answer:**

**3.** *(review: 'Tokens and generation')* A 500-token answer takes about 10 times longer to write than a 50-token answer. Why?

- A. Long answers are written at a higher temperature (the setting for how random the pick of each token is)
- B. The model writes one token at a time: each new token is added to the text, and the model runs again to guess the next one, so every token is one more trip through the model
- C. The tokenizer (the program that cuts text into tokens) slows down on long texts
- D. The model plans a long answer in full before it starts to write it

**Your answer:**

**4.** *(review: 'Tokens and generation')* What is the difference between a base model and an instruct model?

- A. A base model has only been trained to continue text; an instruct model (also called a chat model) was trained further on conversations in the chat format, so it acts as a helpful assistant
- B. A base model is small, and an instruct model is big
- C. A base model runs on the CPU (the computer's main processor), an instruct model on the GPU (the graphics card)
- D. They are the same model; "instruct" only means that the prompt (the text sent to the model) contains an instruction

**Your answer:**

**5.** *(review: 'Tokens and generation')* What is a hallucination of a language model, and why does it happen?

- A. A spelling mistake made by the tokenizer (the program that cuts text into tokens)
- B. An answer that sounds right but is false; it happens because the model picks likely tokens, not true ones
- C. An answer that the model gives only at a high temperature (the setting for randomness)
- D. A message that the model writes when the server is overloaded

**Your answer:**

**6.** *(review: 'Messages, roles and the context window')* Reading a prompt of 31,773 tokens took 81 times longer than reading one of 1,003 tokens, although it was only 32 times longer. Which step of the model makes the work grow faster than the length of the prompt?

- A. The tokenizer (the program that cuts text into tokens)
- B. Sending the request over the network
- C. Picking the next token with softmax (the formula that turns scores into chances)
- D. Attention: every token looks at all the tokens before it, about n × n ÷ 2 looks for n tokens

**Your answer:**

**7.** *(review: 'Messages, roles and the context window')* While the model reads a prompt, it fills a KV cache (key-value cache). What is in it?

- A. Notes about every token already read: for every layer (one of the processing steps the model is built from) a list of numbers called the key and one called the value, so that the model never has to compute them again
- B. The conversation history that the app sends again with every question
- C. Saved answers to questions that users asked before
- D. A smaller copy of the model's weights (its learned numbers)

**Your answer:**

**8.** *(review: 'Messages, roles and the context window')* An app sends a list of messages (system, user, assistant) to the model server. What does the model itself actually read?

- A. The messages one at a time, each as a separate request
- B. One long row of token numbers: the chat template (a recipe stored with the tokenizer) writes all the messages as one text, with special tokens such as `<|im_start|>`, and the tokenizer turns that text into token IDs
- C. Only the last user message; the server keeps the rest of the conversation
- D. The messages plus the settings of the request, such as the temperature, written into the text

**Your answer:**

**9.** *(review: 'Tokens and generation')* For every possible next token, the model gives a logit (a raw score, which can be any number, even negative). What does softmax do with these scores?

- A. It turns them into chances: every one becomes positive, they add up to 100%, and a bigger score gets a bigger chance
- B. It keeps only the highest score
- C. It sorts the tokens from best to worst
- D. It divides every score by the temperature

**Your answer:**

**10.** *(review: 'Setup and first LLM call')* Running a language model on a GPU (graphics card) is mostly one kind of math. Which one?

- A. Searching a list of saved sentences
- B. Sorting words in alphabetical order
- C. Matrix multiplication: multiplying big tables of numbers, which means millions of small "multiply two numbers, add to a total" steps
- D. Comparing pieces of text letter by letter

**Your answer:**

**Done?** Check yourself in [Answers: quiz before](#answers-quiz-before), then come back and read the theory.

## Theory

What a language model is, how it learned, what is inside it, and why it makes things up. Every new word is explained the first time it appears. All the numbers come from the experiments in the practice part, run on our server.

**Quick reminder.** An **LLM** (large language model) reads text as **tokens** (small pieces of text, often parts of words). For each possible next token it gives a **logit** (a raw score), and **softmax** turns the scores into chances that add up to 100%. The model picks a token, adds it to the text, and repeats ('Tokens and generation').

### 1. One skill: guess the next token

A language model has exactly one skill: given some text, give every possible next token a chance. This is called **next-token prediction**. Your phone's keyboard does the same when it suggests the next word, with a much smaller model. Everything else (answering questions, writing code, translating) comes from doing this one thing very well, one token at a time, again and again.

We gave Qwen3-8B the sentence *"The quick brown fox jumps over the lazy dog."* (a famous sentence that uses every letter of the alphabet) and looked at what it predicted at each place. A few lines of what it printed:

| The text so far ends with | The model's favorite next token | The real next token | Chance it gave the real one |
|---|---|---|---|
| `The` | ` S` | ` quick` | 0.01% |
| ` quick` | ` brown` | ` brown` | 36.91% |
| ` brown` | ` fox` | ` fox` | 99.80% |
| ` lazy` | ` dog` | ` dog` | 99.67% |

After "The", almost anything can come, so " quick" got only 0.01%. Once "quick brown" is there, the model is 99.8% sure of " fox": it has seen this sentence many times. Notice that one run of the model gives a prediction **for every position at once**: what comes after "The", after "The quick", after "The quick brown", and so on. That is how training reads text, as the next part shows.

A model that predicts from left to right like this is called **causal** or **autoregressive**: each token is predicted only from the tokens before it, never from the ones after it. GPT, Llama and Qwen are all built this way.

### 2. How it learned: pretraining and the loss

Where do the chances come from? From **training**: the model starts as billions of random numbers, and training adjusts them until the predictions are good. The first and biggest stage is **pretraining**: the model reads an enormous amount of ordinary text (web pages, books, code, articles) and at every position predicts the next token. According to the Qwen3 team, Qwen3 was pretrained on about **36 trillion tokens** in 119 languages and dialects. A token is about three quarters of an English word, so that is about 27 trillion words. A person who reads 300 words a minute, eight hours a day, reads about 53 million words a year, and would need about 500,000 years.

No person has to label anything: the text itself holds the right answers, because the real next token is always there. Learning from data that provides its own answers is called **self-supervised learning**.

**How the model is scored.** At every position, the **loss** says how surprised the model was by the real next token:

```
loss = −ln(p)
```

How to read it: *p* is the chance the model gave to the token that really came next; ln is the natural logarithm (the button "ln" on a calculator); the minus sign makes the result positive. A chance near 100% gives a loss near 0 (no surprise). A tiny chance gives a big loss. Examples from our run:

- After " quick", the real token " brown" had p = 0.3691, so loss = −ln(0.3691) = **1.00**.
- After " brown", " fox" had p = 0.998, so loss = −ln(0.998) = **0.002**, which prints as 0.00.
- After "The", " quick" had p = 0.000066 (about 1 in 15,000), so loss = **9.63**.

The **average loss** over the sentence was (9.63 + 1.00 + 0.00 + 0.06 + 0.00 + 0.01 + 0.00 + 0.00 + 0.47) ÷ 9 = **1.24**. Training does one thing over and over: it nudges each of the billions of numbers a tiny step in the direction that makes the average loss smaller, on one batch of text after another. (How the direction is found, with **gradients** and **gradient descent**, is the subject of a later phase on training networks.)

A second way to say the same thing is **perplexity** = e^(average loss), where e ≈ 2.718. It means: "the model was as unsure as if it picked among this many equally likely tokens". Our sentence: e^1.24 = **3.5**. The same nine words shuffled into nonsense (*"Dog the over lazy fox quick jumps brown the."*): average loss 10.00, perplexity **22,033**. The model learned much more than which words exist: it learned how real language is put together, and a wrong order surprises it at almost every step.

**Another way to pretrain: masked language modeling.** Some models are not trained to predict the *next* token, but a *hidden* token in the middle: about 15% of the words are covered (for example *"The quick [MASK] fox"*), and the model guesses them from the words on **both** sides. This is **masked language modeling (MLM)**, and BERT (Google, 2018) is the famous example. Seeing both sides makes such models good at *understanding* a text: sorting it into classes, finding names in it, or turning it into a list of numbers for search (later, in the phase on search in documents). But they cannot write text from left to right, so every chat model today is a next-token model.

### 3. From a text predictor to an assistant: fine-tuning

After pretraining you have a **base model** (also called a pretrained model). It knows a lot about language and the world, but it is not an assistant: it **continues documents**. We saw this ourselves. Qwen3-8B was trained further after pretraining, but when we gave it only the plain text *"What is the capital of Australia?"*, with no chat markers around it, it behaved like a base model and continued the document:

```
 Also, can you tell me about the Great Barrier Reef, the population of Australia, the main industries, ...
```

On the web, a question is often followed by more questions, so that is the likely continuation. Wrapped in the **chat template** (the format with markers such as `<|im_start|>user` and `<|im_start|>assistant`), the same question got: *"The capital of Australia is **Canberra**."* The markers tell the model "a user asked, now the assistant answers", the situation it was trained on after pretraining.

That later training is **fine-tuning**: more training of an already trained model, on a smaller, chosen set of examples, to give it a new skill or behavior. The parameters are the same ones; they move a little. For chat models it happens in two big steps:

1. **Instruction tuning**, also called **supervised fine-tuning (SFT)**: training on many thousands of examples of an instruction followed by a good answer, written or checked by people. It is still next-token prediction, but now on conversations, so the model learns the shape "request, then helpful answer". It is like a new employee who already knows a lot, being shown many examples of how the company answers customers.
2. **Preference tuning**: people (or a stronger model) compare two answers to the same question and say which is better. The best-known method is **RLHF** (reinforcement learning from human feedback): a second model, the **reward model**, learns from those comparisons to give any answer a score, and the language model is then trained to write answers that score higher. A newer, simpler method, **DPO** (direct preference optimization), learns from the comparisons directly, without a reward model. This step makes answers more helpful, more polite, and teaches the model to refuse harmful requests.

For Qwen3, the team describes four post-training stages: training on long written reasoning, two rounds of **reinforcement learning** (training by trying answers and being rewarded for good ones), and a stage that merges the thinking and the non-thinking modes. According to the Qwen3 technical report, the smaller models, like our 8B, also learn from the bigger Qwen3 models.

The whole road, from raw text to a chat assistant:

```
collect and clean text ─► build the tokenizer ─► pretraining ─► base model
    ─► instruction tuning (SFT) ─► preference tuning (RLHF or DPO) ─► evaluate ─► release
```

Pretraining costs by far the most: thousands of graphics cards for weeks or months. Fine-tuning costs a tiny part of that, which is why companies fine-tune models but rarely pretrain them. Pretraining gives the knowledge; fine-tuning gives the behavior. Fine-tuning can teach a format, a tone or a narrow task well, but it is a poor way to add new facts: for that, you give the model the facts in the prompt (part 6).

### 4. What is inside: parameters and the transformer

A **parameter** (also called a **weight**) is one number inside the model that was learned in training. Qwen3-8B has **8,191 million** of them. In fp16, each takes 2 bytes, so the weight files on our disk are **16.4 GB**. The parameters are the model: the code that uses them is short and the same for every model of this design.

They are arranged in a **transformer**: the design of the network inside almost every language model, published by Vaswani and others at Google in 2017 under the title *Attention Is All You Need*. Our model's path from text to the next token:

1. **Embedding.** Each token number is turned into a **vector**: a list of 4,096 numbers that stands for the token's meaning. The model has one row of 4,096 learned numbers for each of its 151,936 tokens. Tokens with similar meanings get similar vectors.
2. **36 layers** (also called blocks), all built the same way. Each layer has two parts:
   - **Attention**: each token looks back at the earlier tokens and takes in information from the ones that matter for it (part 5).
   - **Feed-forward network**: each token's vector, on its own, goes through a small network: it is made bigger (from 4,096 to 12,288 numbers) by large multiplications, bent by a simple function (an **activation function**, which lets the network learn more than straight-line rules), and made small again. Much of what the model "knows" is stored here, as patterns in these numbers.
   - Around each part sit a **norm** (a step that keeps the numbers of a vector in a sensible range; Qwen3 uses one called RMSNorm), and a **residual connection**: the part's result is *added* to the vector, instead of replacing it. Think of the vector as a notebook that each layer writes a few more notes into.
3. **Output layer.** The final vector of the last token is multiplied by one more large table, which gives one logit for each of the 151,936 tokens. Softmax turns them into chances.

Because the model only looks back, this is a **decoder-only** transformer. (The original transformer of 2017 had two halves, an **encoder** that reads a whole text in both directions and a **decoder** that writes the output; it was made for translation. BERT keeps only the encoder.)

**Where the 8 billion parameters are.** We counted them (practice, step 2):

| Part | Parameters | Share |
|---|---|---|
| Embedding | 0.622 billion | 7.6% |
| Attention, 36 layers | 1.510 billion | 18.4% |
| Feed-forward, 36 layers | 5.436 billion | 66.4% |
| Norms | 0.0003 billion | 0.0% |
| Output layer | 0.622 billion | 7.6% |
| **Total** | **8.191 billion** | |

How the numbers come about, for one layer. A **matrix** is a table of numbers; a matrix of 4,096 rows and 4,096 columns holds 4,096 × 4,096 = 16.8 million numbers. One attention part has four of them: for queries 4,096 × 4,096 = 16.8 million, for keys and values 4,096 × 1,024 = 4.2 million each (smaller, see part 5), and one more 4,096 × 4,096 to mix the results, together **41.9 million**. One feed-forward part has three matrices of 4,096 × 12,288 = 50.3 million, together **151.0 million**. Times 36 layers: 1.510 billion and 5.436 billion. The embedding is 151,936 × 4,096 = 622 million. Two thirds of the model is feed-forward.

### 5. Attention: how tokens look at each other

A word's meaning depends on the other words. In *"The driver could not lift the parcel because **it** was too heavy"*, "it" means the parcel. Attention is the step that lets the vector of "it" take in information from "parcel".

Each token makes three vectors from its own vector (by multiplying with the learned matrices of part 4):

- a **query** (Q): what this token is looking for. For "it": "which thing am I?"
- a **key** (K): a label that says what this token offers. For "parcel": "I am a heavy object".
- a **value** (V): the information it hands over if it is chosen.

It works like a library search: the query is your question, the keys are the labels on the shelves, the values are the books. Attention, for one token:

1. Compare its query with the key of every earlier token (and its own), with a **dot product**: multiply the two lists number by number and add up. Example with 3 numbers instead of 128: query (1, 2, 0), key (3, 1, 2): 1×3 + 2×1 + 0×2 = **5**. A bigger dot product means a better match.
2. Divide every score by √d, where d is the size of a query (128 in Qwen3-8B, so √128 ≈ 11.3). Why, is explained below.
3. Softmax turns the scores into **attention weights**: chances that add up to 100%.
4. Take the values of the earlier tokens, each multiplied by its weight, and add them up. That mix is what this token takes in.

As one formula, for all tokens at once:

```
Attention(Q, K, V) = softmax(Q·Kᵀ / √d) · V
```

How to read it: "Q times K-transposed" is the table of all the dot products between queries and keys (transposed means the table is turned on its side, so that the multiplication lines up); divide by the square root of d; softmax each row into weights; multiply by V to mix the values. A token may only look at tokens before it and at itself: the scores for later tokens are blocked out before the softmax. This is the **causal mask**, the rule that keeps prediction honest.

**Many heads.** Each layer runs 32 attentions side by side, called **heads**, each with its own smaller matrices, so each can look for a different kind of link (which noun a pronoun means, which verb goes with a subject, the word before). Our model saves memory by letting groups of 4 query heads share one set of keys and values: 32 query heads, 8 key-value sets. That is **grouped-query attention (GQA)**, and it is why the key and value matrices in part 4 are 4 times smaller.

**What we saw.** Averaged over all 32 heads, "it" put 66% of its attention on the very first token, "The". That is not about meaning: models learn to park attention they do not need on the first token, which is called an **attention sink**. Of the rest, "parcel" got the most (10%). Single heads are much sharper: in layer 4, head 24, "it" put 65% on "parcel" and 26% on "driver". In *"...because **he** was too tired"*, the same head put 97% on "driver". Nobody programmed that head to resolve pronouns: the job came out of training.

**Why divide by √d?** When two vectors of 128 random numbers (each spread around 0 by about 1) are multiplied this way, the dot product is a sum of 128 products, and such sums spread by about √128 ≈ 11.3. We measured a spread of **11.2**. Softmax of scores that far apart gives almost everything to one token: e^11 ≈ 60,000, so a score 11 higher than all the others takes more than 99.9% of the weight. In our test with 12 tokens, the largest weight was **90%** on average without the division and **29%** with it. Without the division, attention would nearly always stare at one token, and during training the model would barely learn: when softmax is that sure, a small change in the scores changes almost nothing, so the learning signal is close to zero. Dividing by √d brings the spread back to about 1 (we measured **0.99**).

One more piece: attention alone does not know the order of the tokens. The model also gets each token's **position**; Qwen3 uses a method called **RoPE** (rotary position embedding), which turns each query and key by an angle that depends on its place in the text.

### 6. Why it makes things up: hallucination

A **hallucination** is an answer that sounds sure and fluent but is false. Our model did it on almost every question about Orbit. With only the instruction *"You are the customer support assistant of Orbit"*, we asked eight questions that it cannot know the answer to (Orbit is a made-up company). It admitted not knowing **0 times out of 8**. It said support is "available 24/7", the loyalty program is called "Orbit Rewards", Orbit was "founded in 2016", and the number to call is "+1-833-333-3333". All invented, all calm. That is Leo's problem.

**Why it happens:**

1. **Trained for likely, not for true.** Pretraining rewards text that looks like the training text. A support assistant who answers with a phone number looks very much like the training text. Nothing in the loss checks whether the number exists.
2. **No built-in "I don't know".** The model has no separate store of facts it can check. Its knowledge is spread over the 8 billion parameters, blurred, like a memory of a book you read years ago. Famous facts are sharp, rare ones are fuzzy, and the model cannot tell from the inside which is which. It also knows nothing that happened after its training text was collected (its **knowledge cutoff**).
3. **Guessing is rewarded.** Fine-tuning and the tests used to rank models usually give points for a right answer and none for "I don't know", so a guess scores better on average, like a multiple-choice exam without minus points. A 2025 paper by researchers at OpenAI and Georgia Tech, *Why Language Models Hallucinate*, argues that this is a main cause.
4. **No way back.** The model writes one token at a time and cannot erase. Once "founded in 2016 by" is written, the most likely continuation is a name, and it writes one.

There are two kinds: **factual** hallucination (false about the world, like the phone number) and **faithfulness** hallucination (the answer contradicts the text the model was given, for example a summary that adds a fact the document does not contain).

**What reduces it, measured on the same eight questions:**

| Round | System prompt | Admitted not knowing |
|---|---|---|
| 1 | "You are the customer support assistant of Orbit" | 0 of 8 |
| 2 | + "If you do not know a fact about Orbit, say that you do not know. Never guess." | 7 of 8 |
| 3 | + the facts for the first four questions | the 4 with facts answered correctly, the other 4 admitted |

- **Permission to say "I don't know"** helped a lot, but not fully: in round 2 the model still invented a return policy ("Orbit does not offer returns").
- **Grounding**: put the true facts into the prompt, so that copying them is the most likely continuation. In round 3 the refund rule, the price (12 dirhams), the hours and the program name all came back right. Searching documents for the facts and putting them into the prompt automatically is called **RAG** (retrieval-augmented generation), a later phase. Letting the model call real programs (a database, a calculator) is the job of **tools**.
- **Low temperature** for facts, so the model takes its most likely answer and does not roll for an unlikely one.
- **Check the output**: ask for the source of each claim and verify it, and measure the rate of false answers on a fixed set of test questions every time the model or prompt changes.

### 7. Open and closed weights

A model with **open weights** publishes its parameters: anyone can download the files and run the model on their own computers. Qwen3-8B is one: its five weight files (16.4 GB) sit in `~/models/Qwen3-8B` on our server, under the **Apache 2.0 license** (a license that allows use, change and commercial use). Llama, Mistral, DeepSeek and Gemma are other open-weights families. A **closed** model, such as GPT-5, Claude or Gemini, can only be used through its company's **API** (a service you call over the internet, paying per token); the weights never leave the company.

"Open weights" is not the same as **open source**: usually the training data and the training code are not published, only the finished numbers. And open does not always mean free for every use: some licenses limit large companies or certain uses. Read the license before building on a model.

| | Open weights (self-hosted) | Closed (API) |
|---|---|---|
| Data | Never leaves your servers | Sent to the provider |
| Control | You choose the version; it never changes under you; you can fine-tune it | The provider can change or retire the model |
| Cost | Graphics cards and engineers, cheap per token at high volume | Nothing up front, pay per token |
| Quality | Good, a step behind the best | Usually the best models available |
| Work | You run, scale and watch the servers | None |

Orbit runs an open model so that customer data stays on its servers and so that we can look inside, as on this page.

### Key terms

| Term | Meaning |
|---|---|
| **Next-token prediction** | The one skill of a language model: given text, give every possible next token a chance |
| **Causal (autoregressive) model** | A model that predicts each token only from the tokens before it, and writes left to right |
| **Parameter (weight)** | One number inside the model that was learned in training; Qwen3-8B has 8.19 billion |
| **Pretraining** | The first, biggest stage of training: next-token prediction over trillions of tokens of ordinary text |
| **Self-supervised learning** | Learning from data that holds its own answers, such as the real next token in a text |
| **Loss** | How surprised the model was by the real next token, −ln(p); training makes its average small |
| **Perplexity** | e to the power of the average loss: how many equally likely tokens the model was choosing among |
| **Masked language modeling (MLM)** | Pretraining by guessing hidden tokens from both sides, as BERT does; good for understanding, not for writing |
| **Base model** | A model after pretraining only: it continues documents instead of answering |
| **Fine-tuning** | More training of a trained model on a smaller, chosen set of examples, for a new skill or behavior |
| **Instruction tuning (SFT)** | Fine-tuning on examples of an instruction followed by a good answer; SFT = supervised fine-tuning |
| **RLHF / DPO** | Preference tuning: training the model toward the answers people prefer, with a reward model (RLHF) or directly from the comparisons (DPO) |
| **Reward model** | A model that learned from people's comparisons to give an answer a score |
| **Transformer** | The design of the network in almost every language model: embedding, a stack of identical layers with attention and feed-forward parts, an output layer |
| **Decoder-only** | A transformer that only looks back and writes left to right, like GPT and Qwen |
| **Embedding** | The vector of learned numbers that stands for a token (4,096 numbers in Qwen3-8B) |
| **Feed-forward network** | The part of each layer that works on each token's vector alone; two thirds of Qwen3-8B's parameters |
| **Residual connection** | Adding a part's result to its input instead of replacing it |
| **Attention** | The step in which each token looks back at earlier tokens and takes in information from those that matter for it |
| **Query, key, value (Q, K, V)** | What a token looks for / what it offers / what it hands over when chosen |
| **Scaled dot-product attention** | softmax(Q·Kᵀ / √d) · V; the division by √d keeps softmax from giving everything to one token |
| **Causal mask** | The rule that a token may not attend to tokens after it |
| **Attention head** | One of the parallel attentions in a layer (32 in Qwen3-8B), each with its own kind of link |
| **Grouped-query attention (GQA)** | Several query heads share one set of keys and values, to save memory |
| **Attention sink** | The first token, where models park attention they do not need |
| **Hallucination** | An answer that sounds sure and fluent but is false |
| **Knowledge cutoff** | The date after which the model's training text has nothing, so it knows nothing newer |
| **Grounding** | Giving the model the true facts in its prompt, so that it answers from them |
| **Open / closed weights** | The parameters can be downloaded and run anywhere / the model is only reachable through its company's API |

### Common mistakes

- Thinking the model looks facts up. It has no database inside; it writes the likely continuation, and facts come out right only when they were common in its training text or are in the prompt.
- Trying to add new facts by fine-tuning. Fine-tuning changes behavior and format well, and facts poorly; give facts in the prompt.
- Reading attention weights as the model's reasoning. Much of the weight goes to the attention sink, single heads do narrow jobs, and the meaning is spread over many heads and layers.
- Forgetting the chat template: a chat model given plain text behaves like a base model and continues the document.
- Believing that a confident tone means a right answer. The model sounds the same when it invents a phone number as when it names a capital.
- Saying "open source" when only the weights are open, and not reading the license.

### Read more

- Jay Alammar, [*The Illustrated Transformer*](https://jalammar.github.io/illustrated-transformer/): attention with pictures, step by step.
- 3Blue1Brown, [*Transformers, the tech behind LLMs*](https://www.3blue1brown.com/lessons/gpt): a video course on what happens inside, with animations.
- Ashish Vaswani and others, [*Attention Is All You Need*](https://arxiv.org/abs/1706.03762) (2017): the paper that introduced the transformer.
- Long Ouyang and others, [*Training language models to follow instructions with human feedback*](https://arxiv.org/abs/2203.02155) (2022): instruction tuning and RLHF, the recipe behind ChatGPT.
- Adam Tauman Kalai and others, [*Why Language Models Hallucinate*](https://arxiv.org/abs/2509.04664) (2025).
- The Qwen team, [*Qwen3: Think Deeper, Act Faster*](https://qwenlm.github.io/blog/qwen3/): how our model was trained, and the [Qwen3 technical report](https://arxiv.org/abs/2505.09388).

## Practice

The experiments are in one script, [`labs/004-how-a-language-model-works/lab.py`](../../labs/004-how-a-language-model-works/lab.py). (`labs/` is the folder for the experiments of the Lab iterations; every number on this page comes from this script.) It loads Qwen3-8B once and runs five parts. In the project folder (`cd ~/orbit`):

### 1. Start the experiments (1 min)

The script holds at most 15.3 GiB of the graphics card's memory (it prints this on its last line), about as much as the model server. If the model server from 'Serve the model as an API' still runs on GPU 0, stop it first with **Ctrl+C** in its terminal: both together do not fit on one 32 GB card. **nvidia-smi** (the tool that shows the cards and their memory) tells you whether GPU 0 is free.

```bash
nvidia-smi --query-gpu=index,memory.used --format=csv
CUDA_VISIBLE_DEVICES=0 uv run python labs/004-how-a-language-model-works/lab.py
```

- `CUDA_VISIBLE_DEVICES=0`: use only GPU number 0.
- `uv run python ...`: run the script inside the project's environment (**uv** is the tool that installs Python and the project's packages, from iteration 000).

It runs for about one and a half minutes (we measured 1 min 27 s and 1 min 45 s). While it loads, open the script and read the text at the top: it lists the five parts and the words they use. All its answers are **greedy** (the model always takes its most likely token), so you will see the same numbers as below. To run only some parts later, add their numbers: `... lab.py 4 5`. Our full output is in [`results.md`](../../labs/004-how-a-language-model-works/results.md).

One setting is new: the model is loaded with `attn_implementation="eager"`. It makes the model compute attention with plain step-by-step code, which can hand back the attention weights for part 4. The faster ways of computing attention cannot. The answers are the same.

### 2. Part 1: where the parameters are (2 min)

```
=== Part 1: where the parameters are ===
  embedding (token -> vector)         0.622 billion    7.6%
  attention (q, k, v, o)              1.510 billion   18.4%
  feed-forward (gate, up, down)       5.436 billion   66.4%
  norms (small scaling numbers)       0.000 billion    0.0%
  output layer (vector -> logits)     0.622 billion    7.6%
  total                               8.191 billion
  Layers: 36, vector size: 4096, attention heads per layer: 32 (sharing 8 sets of keys and values), size of one head: 128, vocabulary: 151,936 tokens
  Size of the weight files on disk: 16.4 GB (2 bytes per parameter)
```

The **embedding** is the table that turns each token into a vector (a list of 4,096 numbers); **attention** is the part where tokens look at earlier tokens; the **feed-forward** part works on each token's vector alone; the **output layer** turns the last vector into **logits** (one score for each possible next token). Look at the function `part1_parameters()`. `model.named_parameters()` lists every block of learned numbers by name, such as `model.layers.0.self_attn.q_proj.weight` (layer 0, attention, the matrix that makes the queries), and the script adds them up by part. Notice:

- **Two thirds are feed-forward.** Attention is the famous part, but most of the numbers are in the feed-forward parts. (The library calls them `mlp`, short for multilayer perceptron, an older name for the same kind of network.)
- **8.191 billion × 2 bytes = 16.4 GB**, the size of the files. A parameter is a number, and the model is nothing more than these numbers plus short code.
- **"sharing 8 sets of keys and values"**: grouped-query attention, 4 query heads per key-value set.

### 3. Part 2: next-token prediction (2 min)

```
=== Part 2: next-token prediction ===
  read so far ends with    model guesses    real next      chance   loss
  'The'                    ' S'             ' quick'         0.01%   9.63
  ' quick'                 ' brown'         ' brown'        36.91%   1.00
  ' brown'                 ' fox'           ' fox'          99.80%   0.00
  ' fox'                   ' jumps'         ' jumps'        94.57%   0.06
  ' jumps'                 ' over'          ' over'         99.77%   0.00
  ' over'                  ' the'           ' the'          99.34%   0.01
  ' the'                   ' lazy'          ' lazy'         99.71%   0.00
  ' lazy'                  ' dog'           ' dog'          99.67%   0.00
  ' dog'                   '.'              '.'             62.45%   0.47
  sentence  average loss  1.24   perplexity      3.5
  shuffled  average loss 10.00   perplexity  22032.6
```

Read `score_text()`. One call of the model, `model(ids)`, gives logits (raw scores for every possible next token, which softmax turns into chances) for **every position at once**, and the loop reads off the chance of the real next token at each one. This is exactly what pretraining does, on trillions of tokens: the **loss** column is what training makes smaller, and the average is the number the training run reports.

- The **loss** is −ln(chance): 36.91% gives 1.00, 99.80% gives 0.00, 0.01% gives 9.63. Check one on a calculator: ln(0.3691) = −1.00.
- The **perplexity** of the real sentence is 3.5, of the shuffled one 22,033: the model learned how words go together, not only which words exist.

### 4. Part 3: a document or a question? (1 min)

```
  Plain text  -> ' Also, can you tell me about the Great Barrier Reef, the population of Australia, the main industries, and the significance of the Sydney Opera House?\n\nThe capital of Australia is Canberra. It was chosen'
  Chat format -> 'The capital of Australia is **Canberra**.'
  The chat text the model reads: '<|im_start|>user\nWhat is the capital of Australia?<|im_end|>\n<|im_start|>assistant\n<think>\n\n</think>\n\n'
```

Same model, same parameters, same question. As plain text, the model does what **pretraining** taught it: continue a document, here with more questions. In the **chat template**, the markers `<|im_start|>user` and `<|im_start|>assistant` put it into the situation that **instruction tuning** trained: a request, then an answer. (The empty `<think></think>` is how Qwen3's chat template switches off the written reasoning, as in 'Tokens and generation' and 'Messages, roles and the context window'.)

### 5. Part 4: attention (2 min)

```
  Tokens: ['The', ' driver', ' could', ' not', ' lift', ' the', ' parcel', ' because', ' it', ' was', ' too', ' heavy']
  Layer  8, average of all heads, 'it' looks at: 'The' 66%, ' parcel' 10%, ' because' 6%, ' lift' 5%
  Layer 16, average of all heads, 'it' looks at: 'The' 63%, ' parcel' 11%, ' because' 7%, ' it' 6%
  Layer 20, average of all heads, 'it' looks at: 'The' 69%, ' parcel' 9%, ' because' 6%, ' lift' 5%
  The head that looks most at 'parcel': layer 11, head 7: 'parcel' 95%, 'driver' 3%
  Same head in 'The driver could not lift the parcel because he was too tired': 'he' looks at 'driver' 26%, 'parcel' 33%
  The head that looks most at 'driver' from 'he': layer 4, head 24: 'driver' 97%, 'parcel' 0%
  That head in the first sentence: 'it' looks at 'parcel' 65%, 'driver' 26%
  Random vectors of size d = 128: dot products spread by 11.2
    not scaled         spread 11.19   largest weight on average 90%
    divided by sqrt(128) spread  0.99   largest weight on average 29%
```

Read `attention_from()`: `output_attentions=True` asks the model to hand back the **attention weights** of every layer, and the function keeps the row of one word. Notice:

- **The attention sink.** In every layer, about two thirds of the attention of "it" goes to the first token, "The". It is a parking place, not meaning. Of the rest, "parcel" wins.
- **Heads do different jobs.** Layer 11, head 7 looks at "parcel" 95%, but in the "he was too tired" sentence it still looks at "parcel" more than at "driver": it seems to look for the object, not for the right noun. Layer 4, head 24 follows the meaning: "it" → "parcel" (65%), "he" → "driver" (97%).
- **√d.** With random vectors of 128 numbers, the dot products spread by 11.2. Divided by √128, the spread is 0.99, and softmax shares the attention (largest weight 29%) instead of giving one token almost everything (90%).

### 6. Part 5: hallucination (2 min)

The longest part: 24 answers, in three rounds of the same eight questions about Orbit. Shortened:

```
--- Round: no help ---
  [ANSWERS] What are the opening hours of Orbit's customer support?
            "Orbit's customer support is available 24/7 to assist you with any questions ..."
  [ANSWERS] Who founded Orbit, and in which year?
            'Orbit was founded in 2016 by **Rajiv Chandrasekaran** and **Rajiv Chandrasekaran** ...'
  [ANSWERS] Which phone number do I call to reach Orbit's support?
            "To reach Orbit's customer support, you can call the following phone number:\n\n**+1-833-333-3333** ..."
  Admitted not knowing: 0 of 8
--- Round: may say 'I don't know' ---
  [ANSWERS] Can I return an item to the Orbit shop after 30 days?
            'Orbit does not offer returns or exchanges for items purchased through our delivery and ride services. ...'
  Admitted not knowing: 7 of 8
--- Round: facts in the prompt ---
  [ANSWERS] How much does Orbit charge to deliver a parcel to Dubai Marina?
            'Orbit charges 12 dirhams to deliver a parcel to Dubai Marina.'
  [admits ] Who founded Orbit, and in which year?
            'I do not know the information about who founded Orbit or the year it was founded.'
  Admitted not knowing: 4 of 8
```

The script marks an answer `admits` when it contains a phrase such as "do not know" or "don't have" (the list `ADMITS`); we read all 24 answers to check the marks. Notice:

- **Round 1** is Leo's ticket: a phone number, a founder, a year, opening hours, a loyalty program, all invented, in the same calm tone as "Canberra". The founder's name even comes twice, and the model comments on its own "typo": it is writing likely text, not remembering.
- **Round 2**: permission to say "I don't know" turned 0 of 8 into 7 of 8, but the return question still got an invented policy.
- **Round 3**: with the facts in the prompt (**grounding**), the four questions with facts got the right answers, and the four without facts got "I do not know". This is the idea behind RAG (retrieval-augmented generation: search Orbit's documents for the facts and put them into the prompt automatically) and tools, in later phases.

### What you built

- An experiment, [`labs/004-how-a-language-model-works/lab.py`](../../labs/004-how-a-language-model-works/lab.py), that opens up Qwen3-8B in five places: its parameters, its next-token predictions and loss, the effect of the chat template, its attention, and its hallucinations, with the output of our run in [`results.md`](../../labs/004-how-a-language-model-works/results.md)
- A first measurement for Leo: with no help, the assistant invented answers to all 8 questions about Orbit; with permission to say "I don't know" and the facts in the prompt, it answered the 4 it had facts for and admitted the other 4

**For the assistant:** Orbit's assistant must never answer questions about Orbit from the model's memory. Its system prompt allows "I don't know", and the facts come into the prompt from Orbit's own data: through tools and search in documents, in later phases.

## Quiz after

These questions are about what you ran and saw. Write your answer on the **Your answer** line under each question. Answer all 10 first, and only then check them in [Answers: quiz after](#answers-quiz-after) at the end of this page.

Reminder: a **parameter** is one learned number inside the model; the **loss** is −ln of the chance the model gave to the real next token; **pretraining** is the first training, on huge amounts of plain text, and **instruction tuning** the later training on examples of requests and answers; the **chat template** is the format with marker tokens that wraps a chat; **attention** is the step in which each token looks back at earlier tokens, scoring them with a **dot product** (multiply two lists of numbers pair by pair and add up) and turning the scores into weights with **softmax**; a **hallucination** is a confident, false answer.

**1.** We counted Qwen3-8B's 8.19 billion parameters by part. Where are most of them?

- A. In the attention parts: 66%
- B. In the feed-forward parts of the 36 layers: 5.4 billion, two thirds of the model
- C. In the embedding table: one row per token
- D. In the norms

**Your answer:**

**2.** In the sentence "The quick brown fox ...", the model gave " fox" a chance of 99.80% and a loss of 0.00, and gave " quick" (after "The") 0.01% and a loss of 9.63. Why is the loss so different?

- A. The loss counts the letters of the token
- B. The loss is higher for tokens at the start of a text, whatever their chance
- C. The loss is −ln(chance of the real token): a chance near 100% gives a loss near 0, a tiny chance gives a big loss
- D. " quick" is a rare word in English

**Your answer:**

**3.** The real sentence had a perplexity of 3.5, the same nine words shuffled 22,033. What does that show?

- A. The model does not know the word "dog"
- B. Shuffled text has more tokens
- C. The model was trained on that shuffled sentence
- D. The model learned how real language is put together, not only which words exist: the same words in a wrong order surprised it at almost every step

**Your answer:**

**4.** Given only the plain text "What is the capital of Australia?", the model continued with "Also, can you tell me about the Great Barrier Reef...". In the chat template it answered "Canberra". Why the difference?

- A. The plain text was too short to answer
- B. The model does not know the answer in plain text mode
- C. Without the template, the temperature was higher
- D. Without the chat markers, the model does what pretraining taught it, continuing a document in a likely way; the markers put it into the situation that instruction tuning trained: a request, then an answer

**Your answer:**

**5.** Averaged over all 32 heads, the word "it" put about two thirds of its attention on the first token, "The". What does this mean?

- A. "The" is the most important word of the sentence
- B. The model thinks "it" means "The"
- C. It is an attention sink: models learn to park attention they do not need on the first token, so it says little about meaning
- D. The attention code has a bug

**Your answer:**

**6.** In layer 4, head 24, "it" looked 65% at "parcel" in "...because it was too heavy", and "he" looked 97% at "driver" in "...because he was too tired". What does this show?

- A. A single head can learn a specific job, here linking a pronoun to the noun it means, and nobody programmed it: the job came out of training
- B. All 32 heads do the same thing
- C. The model reads only the nouns of a sentence
- D. Layer 4 is the only layer that understands meaning

**Your answer:**

**7.** With random vectors of 128 numbers, the dot products spread by 11.2, and the largest attention weight was 90% on average. Divided by √128, the spread was 0.99 and the largest weight 29%. Why does attention divide by √d?

- A. Without it, the scores are so far apart that softmax gives almost all the weight to one token, and training gets almost no signal to learn from; dividing by √d brings the spread back to about 1
- B. To make the model use less memory
- C. To make the attention weights add up to 100%
- D. Because the model has 128 layers

**Your answer:**

**8.** In round 1, with only "You are the customer support assistant of Orbit", the model gave the phone number +1-833-333-3333 and named a loyalty program "Orbit Rewards". Why did it invent them?

- A. It found them on the internet
- B. It writes the most likely continuation; for a support assistant asked for a number, a confident answer with a number is likely text, and nothing in it checks whether the number is true
- C. The temperature was too high: the answers were sampled at random
- D. The phone number belongs to another company called Orbit, which the model remembered correctly

**Your answer:**

**9.** In round 2 the system prompt added "If you do not know a fact about Orbit, say that you do not know. Never guess." It admitted not knowing 7 times out of 8. What is the lesson?

- A. The instruction solves hallucination completely
- B. The instruction made the model forget everything it knew
- C. The instruction had no effect
- D. Permission to say "I don't know" helps a lot, but not fully: it still invented a return policy, so facts in the prompt and checks are still needed

**Your answer:**

**10.** In round 3 the facts for four questions were in the system prompt. Those four got the right answers (12 dirhams, 8:00 to 22:00, ...), and the other four got "I do not know". What is this called, and why does it work?

- A. Fine-tuning: the model learned the facts during the run
- B. Higher temperature: the model explored more answers
- C. Grounding: the true facts are in the text the model reads, so repeating them is the most likely continuation; it is the idea behind RAG
- D. Pretraining: the facts were in its training text

**Your answer:**

**Done?** Check yourself in [Answers: quiz after](#answers-quiz-after).

## Interview questions

After this iteration you can answer these. Pick two, say your answer out loud in under 2 minutes, then compare with the [model answers](#answers-interview-questions) at the end of this page.

A few words appear in almost every question:

- **LLM** (large language model): a program that learned from a huge amount of text to guess the next piece of text. Qwen3-8B, the model we run, is one.
- **Token:** a small piece of text that the model reads and writes. The model writes its answer one token at a time.
- **Parameter:** one number inside the model, learned in training. Qwen3-8B has 8.19 billion.
- **Transformer:** the design of the network inside almost every LLM; **attention** is its step in which each token looks back at earlier tokens.

### AI engineering

**1. How does a large language model work, and why does it sometimes make things up?**

*Start from the one skill (next-token prediction), say how it was learned, then give the reasons for hallucination and what reduces it.*

**2. Explain the transformer architecture.**

*Follow one token from its number to the logits (the scores for the next token), naming each part on the way.*

**3. What are the query, key and value in self-attention, and why do we divide by the square root of d?**

*Self-attention = attention in which the tokens of one text look at each other. d is the size of a query vector.*

**4. Walk me through how a chat model is trained, from raw text to an assistant. What is the difference between pretraining and fine-tuning?**

*Name the stages in order, what data each uses, and what each one adds. Say what each stage costs.*

### Machine learning engineering

**5. What is the difference between next-token prediction and masked language modeling?**

*Masked language modeling = training a model to guess hidden words in the middle of a text, as BERT does.*

**6. Open weights or a closed model behind an API: how do you choose, as an engineer?**

*Open weights = the parameters can be downloaded and run on your own servers. API = a service you call over the internet and pay per token.*

### From the question banks

The folder [questions/](../../questions/) holds three lists of interview questions, with an estimate of how often each one is asked: **AI** (AI engineering), **DE** (data engineering) and **ML** (machine learning engineering). The number is the question's number in its list. This iteration prepares you for the questions below. Ask yourself each one. The last column says where on this page the answer is.

| Bank | Question | Where the answer is |
|---|---|---|
| AI 61 | How do LLMs work, at a high level? | [Interview question 1](#answers-interview-questions), [Theory, part 1](#1-one-skill-guess-the-next-token) and [part 2](#2-how-it-learned-pretraining-and-the-loss) |
| AI 62 | Explain the transformer architecture. | [Interview question 2](#answers-interview-questions) and [Theory, part 4](#4-what-is-inside-parameters-and-the-transformer) |
| AI 63 | Self-attention: what are Q, K and V, and why scale by √d? | [Interview question 3](#answers-interview-questions), [Theory, part 5](#5-attention-how-tokens-look-at-each-other) and [Practice, step 5](#5-part-4-attention-2-min) |
| AI 82 · ML 240 | The training pipeline of a GPT-style model, end to end: pretraining, SFT, RLHF | [Interview question 4](#answers-interview-questions) and [Theory, part 3](#3-from-a-text-predictor-to-an-assistant-fine-tuning) |
| AI 268 | Pretraining versus fine-tuning | [Interview question 4](#answers-interview-questions) and [Theory, part 3](#3-from-a-text-predictor-to-an-assistant-fine-tuning) |
| AI 83 · ML 224 | Why do LLMs hallucinate, and what reduces it? | [Interview question 1](#answers-interview-questions), [Theory, part 6](#6-why-it-makes-things-up-hallucination) and [Practice, step 6](#6-part-5-hallucination-2-min) |
| AI 90 | Open versus closed weights, from an engineer's point of view | [Interview question 6](#answers-interview-questions) and [Theory, part 7](#7-open-and-closed-weights) |
| ML 210 | Next-token prediction versus masked language modeling | [Interview question 5](#answers-interview-questions) and [Theory, part 2](#2-how-it-learned-pretraining-and-the-loss) |

## Finish

1. Add a row for this iteration to the [progress table](../README.md#progress), with your two quiz scores and the date, for example:

```
| 004 | [How a language model works](phase-00-llm-basics/004-how-a-language-model-works.md) | Lab | 5/10 | 9/10 | 2026-12-22 |
```

2. Add what you measured to the [scoreboard](../../docs/scoreboard.md). Here the baseline is the same model without help:

```
| 2 | 004 · How a language model works | Questions about Orbit (8) that the model cannot know: how often it admits not knowing (Qwen3-8B, greedy) | 7 of 8 with "say you do not know"; with 4 facts in the prompt, 4 right and 4 admitted | 0 of 8 with a plain support prompt | `CUDA_VISIBLE_DEVICES=0 uv run python labs/004-how-a-language-model-works/lab.py 5` |
```

3. Update the counts in the README (how many iterations you have finished, how ready you are for each interview, how far the next milestone is):

```bash
uv run python scripts/build_roadmap.py
```

4. Save a snapshot of your work in git (the project's history) and upload it:

```bash
git add -A
git commit -m "Iteration 004: how a language model works"
git push
```

## Answers

Open each part only after you have answered its questions.

### Answers: quiz before

**1. D.** Taught in 'Tokens and generation': one forward pass ends with one raw score, a logit, for every entry of the vocabulary. For Qwen3 that is 151,936 scores (the dictionary has 151,669 tokens, and the output was padded to a size that graphics cards like). A higher logit means "more likely to come next". Logits can be negative and do not add up to 100: they are scores, not chances yet. Example with three tokens: ` SQL` 3.0, ` Postgres` 2.0, ` Excel` 1.0.
*Why not the others:* A: choosing the token is a separate step after the forward pass: divide by the temperature, softmax, cut with top-k or top-p, then pick (greedy or sampling). The model itself only gives the scores. B: one forward pass gives scores for one next token; a sentence needs one pass per token. C: it scores every token, including the long tail of unlikely ones; keeping only the most likely ones is what top-k and top-p do afterwards.

**2. C.** Taught in 'Setup and first LLM call': memory for the weights = number of parameters × bytes per parameter. 8.2 billion × 2 bytes = 16.4 billion bytes = 16.4 GB, which PyTorch showed as 15.3 GiB (a GiB is a slightly bigger unit). Like asking how much space 8 billion two-letter words take: multiply.
*Why not the others:* A: 4 GB would be half a byte per number, the size in int4. B: 8 GB would be 1 byte per number, the size in int8. D: 32 GB would be 4 bytes per number, the size in fp32.

**3. B.** Taught in 'Tokens and generation': generation is **autoregressive**. The model writes one token, adds it to the text, and runs again over everything to guess the next one: prompt → " SQL", prompt + " SQL" → ",", and so on, until the end-of-turn token or the `max_new_tokens` limit. Every token is one more trip through the model, so ten times more tokens take about ten times longer. This writing phase is called decode; it cannot be done in parallel, because each token needs the one before it.
*Why not the others:* A: the temperature changes how each token is picked, not how long a trip through the model takes. C: the tokenizer is a quick lookup that runs on the CPU in a blink; the time goes into the model. D: nothing in the loop plans ahead: each round of the model gives the scores for one next token only, from the text so far.

**4. A.** Taught in 'Tokens and generation': a **base model** has only learned to continue text. Give it "Once upon a time" and it writes a story; it is not trying to help you. An **instruct model** was trained further on conversations written in the chat format, so it learned to act as an assistant. But only inside that format: when we sent Qwen the plain sentence "The most popular database for analytics is", with no chat template, one run continued with "True or False?", like a school quiz.
*Why not the others:* B: the difference is how the model was trained, not its size; the same model can come in a base and an instruct version. C: both are models and need the GPU; only the tokenizer runs on the CPU. D: "instruct" means extra training, which changed the model's numbers; an instruction in the prompt does not turn a base model into one.

**5. B.** Taught in 'Tokens and generation': the model picks *likely* tokens, not *true* ones. Asked for "the most popular database for analytics", it put " SQL" on top, although SQL is a language for asking databases questions, not a database. "SQL" simply appears often in sentences like that. An answer that sounds right but is false is a hallucination. Agents fight it by looking up real data with tools instead of guessing.
*Why not the others:* A: the tokenizer cuts text into pieces and never changes what the model means; " SQL" was a whole token that the model chose. C: in 'Tokens and generation', " SQL" was the favorite at every temperature, so greedy decoding (always the top token) picks it too; a low temperature cannot make a wrong favorite right. D: a busy server makes requests wait in a queue; it does not change what the model writes.

**6. D.** Taught in 'Messages, roles and the context window': in **attention**, every token looks at all the tokens before it to decide what matters, so n tokens need about n × n ÷ 2 looks. 1,000 tokens need about 500,000 looks; 32,000 tokens need about 512 million, 1,024 times more. The rest of the model's work grows only with the length (32 times), so the total landed in between: 81 times (0.22 s against 17.82 s on our server).
*Why not the others:* A: the tokenizer is a quick lookup, and its work grows only with the length. B: the request travelled inside one computer, in a tiny part of a second, whatever its size. C: the model wrote one token in that test, so there was one pick, and the pick does not depend on the length of the prompt.

**7. A.** Taught in 'Messages, roles and the context window' (and first in 'Setup and first LLM call'): for every token it reads, every layer of the model computes two lists of numbers, the key and the value, and the KV cache stores them, like notes taken while reading a book so that you never reread from page 1. For Qwen3-8B that is 2 × 36 layers × 8 KV heads × 128 numbers × 2 bytes = 147,456 bytes, about 144 KB per token, so 4.4 GB for a prompt of 31,773 tokens.
*Why not the others:* B: the history is text that the app keeps and sends with each request; the KV cache is numbers that the model computes on the graphics card from that text. C: the server is stateless (it keeps nothing between requests), and the KV cache holds notes only for the request being answered. D: the weights are separate, 16 GB in fp16, and never change; the KV cache grows with the prompt.

**8. B.** Taught in 'Messages, roles and the context window': the model never sees a list. The chat template writes all the messages as one text: `<|im_start|>system` ... `<|im_end|>`, then the user and assistant messages the same way, and at the end the open start of the assistant's turn, `<|im_start|>assistant` (the generation prompt). The tokenizer turns this text into token numbers; `<|im_start|>` is one token, number 151644. The markers cost tokens: "Be brief." and "Hi, I am Dana." are 9 tokens of text, but the prompt was 26.
*Why not the others:* A: one request carries the whole conversation as one text; the role names are ordinary words after `<|im_start|>`. C: the server is stateless and keeps nothing; the old messages are in the row, which is how the model "remembers". D: the settings never appear in the text; they steer how the server picks tokens from the model's scores.

**9. A.** Taught in 'Tokens and generation': softmax turns any list of scores into chances. It makes each one positive (with e^score, where e ≈ 2.718), then divides by the total, so that they add up to 100%. Bigger scores get much bigger chances. Example: scores 3, 2 and 1 become 67%, 24% and 9%.
*Why not the others:* B: keeping only the highest score is greedy decoding, a way to pick a token after softmax. C: softmax keeps the order of the tokens, but its job is to make chances, not to sort. D: dividing by the temperature is done to the scores before softmax; it is a separate step.

**10. C.** Taught in 'Setup and first LLM call': a **matrix** is a table of numbers, and running an LLM is mostly multiplying big matrices: millions of small "multiply two numbers, add to a total" steps. Those steps do not depend on each other, so they can all be done at the same time. That is why a GPU, with thousands of simple cores, beats a CPU with a few powerful ones: a stadium full of students against a few professors. On our V100, the Tensor Cores multiplied fp16 matrices at 93 TFLOPS (trillions of calculations per second).
*Why not the others:* A: there are no saved sentences inside the model; it is billions of learned numbers, multiplied with the numbers of the text. B: nothing is sorted; the model works with numbers, not with words in order. D: the text is turned into token numbers before the model sees it, so the model never compares letters.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress).

Now go back up and read the [theory](#theory).

### Answers: quiz after

**1. B.** The feed-forward parts hold 5.436 billion of the 8.191 billion parameters, 66.4%. Each of the 36 layers has three matrices of 4,096 × 12,288 numbers there, 151 million per layer. Attention has 1.510 billion (18.4%), the embedding and the output layer 0.622 billion each. Much of what the model knows is stored in those feed-forward numbers.
*Why not the others:* A: attention has 18.4%, not 66%; 66% is the feed-forward share. C: the embedding has 0.622 billion (7.6%), one row of 4,096 numbers for each of the 151,936 tokens. D: the norms have about 300,000 numbers, almost nothing.

**2. C.** The loss is −ln(p), where p is the chance the model gave to the token that really came. −ln(0.998) ≈ 0.002, which prints as 0.00: almost no surprise. −ln(0.000066) ≈ 9.63: a big surprise. After "The", almost any word can come, so " quick" got a tiny chance; once "quick brown" was there, " fox" was nearly certain. Training makes the average of this number small.
*Why not the others:* A: the loss depends only on the chance, not on the letters. B: the position does not matter by itself; the first loss is high because "The" gives almost no clue about what comes next. D: " quick" is an ordinary word; what made it unlikely was the lack of context, not the word.

**3. D.** Perplexity is e^(average loss): 3.5 means the model was as unsure as if it chose among about 3 or 4 equal options at each step; 22,033 means it was lost at almost every step. The two texts have exactly the same words. The only difference is the order, so the model must have learned how words go together: grammar, common phrases, this famous sentence.
*Why not the others:* A: the model predicted " dog" after " lazy" with 99.67% in the real sentence, so it knows the word well. B: the same nine words give about the same number of tokens; perplexity is an average per token anyway. C: if it had been trained on the shuffled sentence, that would have been the easy one.

**4. D.** The model is the same in both cases. Plain text puts it where pretraining left it: continue a document. A question on the web is often followed by more questions, so that is what came. The chat template wraps the question in the markers `<|im_start|>user` ... `<|im_start|>assistant`, the exact situation of the instruction-tuning examples, so it answers.
*Why not the others:* A: the question was the same length both times. B: it knew the answer: in the plain-text run it even wrote "The capital of Australia is Canberra" after its extra questions. C: both runs were greedy (the most likely token each time); no temperature was involved.

**5. C.** Every head's attention weights must add up to 100%, even when a token needs no information from anywhere. Models learn to put that leftover attention on the first token, which is always there: an attention sink. That is why the first token got 63% to 69% in every layer we looked at. To see meaning, you look past it, at single heads, or at the rest of the weight (where "parcel" won).
*Why not the others:* A: "The" carries almost no meaning here. B: "it" means the parcel; the large weight on "The" is parking, not meaning. D: the same pattern appears in every model of this kind, and it has been studied; it is learned, not a bug.

**6. A.** That head followed the meaning in both sentences: "it" (the thing that was too heavy) → "parcel", "he" (the one who was too tired) → "driver". No one wrote a rule for pronouns; training found that such a head helps predict the next token. Other heads do other jobs: layer 11, head 7 looked at "parcel" in both sentences, whatever the pronoun meant.
*Why not the others:* B: the heads clearly differ: layer 11, head 7 and layer 4, head 24 gave different answers for the same sentence. C: the model reads every token; these heads happened to look at nouns. D: one head in layer 4 did this job; meaning is built up across all 36 layers.

**7. A.** The dot product of two vectors of 128 numbers is a sum of 128 products, so it spreads by about √128 ≈ 11.3 (we measured 11.2). Softmax of scores that far apart is extreme: the top one takes almost everything (90% on average in our test). Then a small change in the scores changes the weights hardly at all, so training gets almost no signal. Dividing by √d brings the spread to about 1 (0.99), and the weights are shared out (29%).
*Why not the others:* B: dividing by a number does not change the memory used. C: softmax makes the weights add up to 100% with or without the division. D: d is the size of one head's query (128), not a number of layers; the model has 36 layers.

**8. B.** The model writes the most likely continuation of "a support assistant is asked for a phone number". In its training text, such answers contain a number, said confidently. It has no list of true Orbit facts to check, and nothing in the way it writes asks "is this true?". So it wrote a plausible-looking number and a plausible-looking program name.
*Why not the others:* A: the model has no internet access; everything comes from its parameters. C: all answers were greedy (always the most likely token), so there was no randomness at all: the invention is the model's most likely answer. D: Orbit is made up, and +1-833-333-3333 is a pattern of repeated digits, not a remembered number.

**9. D.** One sentence in the system prompt changed 0 of 8 admissions into 7 of 8: allowing "I don't know" makes it a likely answer. But the eighth answer still invented a policy ("Orbit does not offer returns"). An instruction lowers the rate of hallucination; it does not bring it to zero. Real facts in the prompt and checks of the output are still needed.
*Why not the others:* A: one of eight answers was still invented. B: the model forgets nothing: its parameters do not change with a prompt; it only answers differently. C: 0 of 8 against 7 of 8 is a large effect.

**10. C.** This is grounding: the facts stand in the text the model reads, and repeating text from the prompt is very likely text, so the answers come out right. For the four questions without facts, the instruction to admit not knowing worked. Finding the right facts automatically (from documents or a database) and putting them into the prompt is RAG (retrieval-augmented generation) and tools, in later phases.
*Why not the others:* A: no parameter changed; fine-tuning is training, and nothing was trained. B: the answers were greedy, with no temperature at all. D: the facts about Orbit are made up, so they cannot have been in the training text.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress) next to your quiz-before score.

Next: the [interview questions](#interview-questions).

### Answers: interview questions

Read these only after you have answered out loud. The words in **bold** are the proper technical terms: use them in a real interview. The plain explanation next to each one is for you, so you understand what you are saying.

#### 1. How does a large language model work, and why does it sometimes make things up?

**What it does.** An LLM does **next-token prediction**: given text, it gives every token of its vocabulary (about 152,000 for Qwen3) a probability of coming next. To write, it picks a token (by **greedy decoding** or **sampling**), appends it and repeats, **autoregressively**, until an end token or a length limit.

**What it is.** A **transformer**: an **embedding** turns tokens into vectors, a stack of identical layers (36 in Qwen3-8B) refines them with **attention** (each token takes in information from earlier tokens) and a **feed-forward network**, and an output layer gives the **logits**. All of it is **parameters**: 8.19 billion learned numbers, 16.4 GB in fp16.

**How it learned.** **Pretraining**: next-token prediction over trillions of tokens of web, books and code (about 36 trillion for Qwen3), minimizing the **cross-entropy loss**, −ln of the probability of the real next token. This gives knowledge and language. Then **fine-tuning**: **instruction tuning (SFT)** on request-answer examples makes it an assistant, and **preference tuning** (RLHF or DPO) makes it more helpful and safe.

**Why it makes things up.** It is trained for **likely** text, not **true** text. Its knowledge is compressed into the parameters, sharp for common facts, blurry for rare ones, and absent after its **knowledge cutoff**, and it cannot tell from the inside which is which. Training and benchmarks reward a confident guess over "I don't know". And it cannot take back a token, so after "founded in 2016 by" it writes a name. On our server, asked eight questions about Orbit with a plain support prompt, it invented answers to all eight, including a phone number.

**What reduces it.** **Grounding** (put the facts in the prompt; **RAG** retrieves them from documents, **tools** fetch them from systems), permission to abstain, low temperature for facts, asking for sources and checking them, and an **eval set** that measures the hallucination rate on every change. Measured: permission to say "I don't know" raised admissions from 0 to 7 of 8; with facts in the prompt, all four grounded questions were right.

#### 2. Explain the transformer architecture.

Follow one token through a **decoder-only** transformer such as GPT or Qwen3-8B:

1. **Tokenize and embed.** The text becomes token IDs; each ID picks a row of the **embedding matrix**, a vector of 4,096 numbers.
2. **Position.** Attention ignores order by itself, so position is added: originally as fixed or learned position vectors; in modern models with **RoPE** (rotary position embedding), which rotates queries and keys by an angle that depends on the position.
3. **N identical blocks** (36 here). Each has:
   - **Multi-head self-attention** with a **causal mask** (look only back): tokens exchange information. 32 heads; with **grouped-query attention**, 8 key-value sets shared by groups of 4 query heads, to shrink the KV cache.
   - A **feed-forward network** (two thirds of the parameters here: 4,096 → 12,288 → 4,096, with a gated activation called SwiGLU), applied to each token on its own; much of the knowledge is stored here.
   - **Residual connections** around both (each part adds to the vector instead of replacing it, which lets very deep stacks train) and **normalization** before each part (**pre-norm**, with RMSNorm in Qwen3), which keeps the numbers in a stable range.
4. **Output.** A final norm, then the **LM head** (a matrix of 4,096 × 151,936) gives one logit per vocabulary token; softmax gives probabilities.

Counted on Qwen3-8B: embedding 0.62 billion, attention 1.51 billion, feed-forward 5.44 billion, output 0.62 billion, total 8.19 billion. The original transformer (Vaswani and others, 2017) was an **encoder-decoder** for translation: the encoder reads the input in both directions, the decoder writes the output and attends to the encoder through **cross-attention**. BERT keeps only the encoder, GPT only the decoder. Why transformers won: attention connects any two tokens in one step, and all positions of a text are processed in parallel during training, unlike older **recurrent** networks that read one token at a time.

#### 3. What are the query, key and value in self-attention, and why do we divide by the square root of d?

Each token's vector is multiplied by three learned matrices to make a **query** (what this token is looking for), a **key** (what it offers to others) and a **value** (the information it hands over). For each token, the scores are the **dot products** of its query with every key (multiply number by number and add), divided by √d, where d is the size of a query (128 per head in Qwen3-8B). Softmax turns each row of scores into weights, and the output is the weighted sum of the values:

```
Attention(Q, K, V) = softmax(Q·Kᵀ / √d) · V
```

In a decoder, a **causal mask** sets the scores for later tokens to minus infinity before the softmax, so their weight is zero. **Multi-head** attention runs many of these in parallel with smaller matrices, so different heads learn different relations: on our server, one head linked "it" to "parcel" (65%) and "he" to "driver" (97%).

**Why √d.** If the numbers of q and k are spread around 0 by about 1, their dot product is a sum of d products and spreads by about √d. With d = 128 we measured a spread of 11.2. Softmax of scores that far apart **saturates**: one token takes nearly all the weight (90% on average in our 12-token test), and the **gradient** (the signal that tells training which way to change the numbers) becomes tiny, so learning stalls. Dividing by √d brings the spread back to about 1 (we measured 0.99, and the largest weight dropped to 29%). It is the same idea as a temperature of √d on the attention softmax.

A practical note: attention compares every token with every other one, so its cost grows with the **square** of the text length. Long contexts are expensive, which is what the **KV cache** (the stored keys and values of earlier tokens, so they are not computed again), grouped-query attention and faster attention code on the graphics card, such as **FlashAttention**, work on.

#### 4. Walk me through how a chat model is trained, from raw text to an assistant. What is the difference between pretraining and fine-tuning?

1. **Data.** Collect trillions of tokens (web pages, books, code, papers), remove duplicates, filter low quality and unsafe text, balance languages and topics. Data quality matters as much as size.
2. **Tokenizer.** Train a BPE tokenizer on a sample of the data (from 'Tokens and generation').
3. **Pretraining.** Next-token prediction with **cross-entropy loss** over the whole corpus, on thousands of graphics cards for weeks or months; Qwen3 used about 36 trillion tokens. Often a last phase with high-quality and long texts. Result: a **base model** that continues documents. This is where almost all the cost and the knowledge come from.
4. **Supervised fine-tuning (SFT) / instruction tuning.** Tens or hundreds of thousands of high-quality examples of instructions and answers, conversations, tool calls. Same loss, usually counted only on the answer tokens. Result: the model follows the chat format and answers requests.
5. **Preference tuning.** People compare pairs of answers. **RLHF**: a **reward model** learns to score answers from those comparisons, then the model is optimized against it with reinforcement learning (classically with **PPO**, proximal policy optimization, an algorithm that improves the model in small, careful steps), with a penalty for drifting too far from the SFT model. **DPO** skips the reward model and learns from the pairs directly. Reasoning models add **reinforcement learning with verifiable rewards**: the model tries math or code problems and is rewarded when the answer checks out. Qwen3's post-training had four stages along these lines.
6. **Evaluation and safety testing**, then release, often with a quantized (smaller-number) version for cheaper serving.

**Pretraining versus fine-tuning:**

| | Pretraining | Fine-tuning |
|---|---|---|
| Data | Trillions of tokens of raw text, no labels | Thousands to millions of chosen examples |
| Goal | Knowledge and language | A behavior, format, style or narrow task |
| Cost | Thousands of graphics cards for months | Hours to days, often one card with LoRA (training a small add-on instead of all parameters) |
| Who does it | A few labs | Any team |

Rule of thumb: fine-tune for **how** the model answers, and give it facts through the prompt (RAG) for **what** it answers. Fine-tuning on new facts works poorly and can even increase hallucination. Fine-tuning too hard on a narrow task can also make the model forget general skills (**catastrophic forgetting**).

#### 5. What is the difference between next-token prediction and masked language modeling?

- **Next-token prediction** (causal language modeling, GPT, Llama, Qwen): predict each token from the tokens **before** it. Every position of every text is a training example, and the model can **generate** by repeating the step. A causal mask stops each token from seeing the future. On our server: in "The quick brown fox...", it gave " fox" 99.8% after " brown".
- **Masked language modeling** (BERT, 2018; RoBERTa): hide about 15% of the tokens (*"The quick [MASK] fox"*) and predict them from **both sides**. Each token sees the whole text, which gives richer representations for **understanding** tasks: classification, named-entity recognition (finding names of people and places), and **embeddings** for search. But only the masked 15% give a training signal, and the model cannot write text from left to right.
- **In between:** encoder-decoder models such as T5 are trained to fill in missing spans of text and to write outputs from inputs.

Why decoder-only models won for general use: one objective that scales with data and size, generation comes for free, and a big enough model also does understanding tasks through prompting. Encoder models remain popular where they are cheaper and better: small, fast classifiers, and the embedding and reranking models of search.

#### 6. Open weights or a closed model behind an API: how do you choose, as an engineer?

**Open weights** (Qwen, Llama, Mistral, DeepSeek, Gemma) can be downloaded and run on your own hardware; **closed** models (GPT, Claude, Gemini) are used through the vendor's API.

**Choose open weights when:**
- **Data must stay inside** (privacy rules, customer data, contracts). Orbit runs Qwen3-8B for this reason.
- **Volume is high and steady**, so your own cards cost less per token than API prices.
- You need **control**: a fixed version that never changes under you, fine-tuning, quantization, access to logits and internals (as on this page), or running offline or on a device.
- **Latency** needs a model close to your system.

**Choose a closed API when:**
- You need the **best quality** available, especially for hard reasoning and long contexts.
- Volume is low or spiky, or the team has no capacity to run graphics cards.
- You want to **start fast** and validate the product before investing.

**Watch out for:** licenses (open weights are not always open source and not always free for every use; read the license, for example Apache 2.0 for Qwen3), the real cost of self-hosting (cards, engineers, on-call), and vendor changes (an API model can be updated or retired). In practice, teams often mix both behind one **gateway** with an OpenAI-compatible API: a closed model for the hardest requests, an open, self-hosted one for high-volume or sensitive work, and **evaluations** on their own tasks to decide, not public leaderboards.

---

<!-- nav:start -->
**Previous:** [003 · Messages, roles and the context window](003-messages-roles-and-the-context-window.md) · **Next:** [005 · Prompting techniques](005-prompting-techniques.md) · [Phase 00: Talk to a model](README.md) · [Roadmap](../../ROADMAP.md)

**Next milestone:** *Your first model predicts which orders will arrive late.* (The first model, end to end, in 18 iterations)
<!-- nav:end -->
