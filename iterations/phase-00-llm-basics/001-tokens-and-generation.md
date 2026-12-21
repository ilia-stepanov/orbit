# 001 · Tokens and generation

`AI` · `Lab` · [Phase 00: Talk to a model](README.md) · 30 minutes

**Goal:** see exactly what goes into a language model and what comes out, one token at a time.

**You will learn:** how text is cut into tokens, what a chat prompt really looks like inside, what logits (the model's raw scores) are, and how temperature and top-p change the answer.

**Words you need first:**

- **LLM** (large language model): a program that learned from lots of text to guess what comes next. We use **Qwen3-8B**, running on our own server.
- **Token:** a small piece of text (a word, part of a word, a digit) that the model reads and writes as one unit. Every token has a number, its **token ID**.
- **Tokenizer:** the program that cuts text into tokens and turns them into numbers, and back again.
- **Prompt:** everything we send to the model.
- **GPU / CPU:** the graphics card that runs the model / the computer's main processor.

## How to use this page

Everything for this iteration is on this one page. Work from top to bottom, and do not look at the answers before you have answered.

| Step | What you do | Time |
|---|---|---|
| [Quiz before](#quiz-before) | Answer 10 questions from what you know now, then check them | 5 min |
| [Theory](#theory) | Read the ideas behind this iteration | 5 min |
| [Practice](#practice) | Run the code and look at the results | 10 min |
| [Quiz after](#quiz-after) | Answer 10 questions about what you just did, then check them | 5 min |
| [Interview questions](#interview-questions) | Answer two out loud, then compare with the model answers | 5 min |
| [Finish](#finish) | Write down your scores and save your work | 1 min |
| [Answers](#answers) | All the answers, at the end of the page | |

## Quiz before

Answer from what you know now. Write your answer on the **Your answer** line under each question. Answer all 10 first, and only then check them in [Answers: quiz before](#answers-quiz-before) at the end of this page. Guessing is fine.

A few words used below: an **LLM** (large language model) is a program that learned from lots of text to guess what comes next, like ChatGPT. A **token** is a small piece of text (a word, part of a word, a digit) that the model reads and writes as one unit. A **tokenizer** is the program that cuts text into tokens and turns them into numbers.

**1.** What does BPE (byte-pair encoding) do when building a tokenizer's dictionary of tokens?

- A. Starts from single characters or bytes and repeatedly merges the most frequent pair into a new token
- B. Splits text on spaces only
- C. Compresses the model's weights (the numbers it learned in training)
- D. Translates all text into English first

**Your answer:**

**2.** What are logits?

- A. The log files the model writes
- B. The input token IDs
- C. The model's raw scores for each possible next token, before they become probabilities
- D. The model's weights in log scale

**Your answer:**

**3.** What does softmax do?

- A. Turns any list of scores into probabilities that are positive and add up to 1
- B. Sorts the tokens alphabetically
- C. Removes negative scores
- D. Picks the token with the highest score

**Your answer:**

**4.** Temperature is a setting used when the model picks its next token. Lowering it (e.g. from 1.0 to 0.2) makes the output:

- A. Longer
- B. Faster to generate
- C. More random
- D. More predictable: the most likely tokens become even more likely

**Your answer:**

**5.** What does top-p = 0.9 mean?

- A. Pick from the smallest set of most likely tokens whose probabilities add up to 90%
- B. Pick only tokens with a probability above 90%
- C. Generate 90% of the requested tokens
- D. Pick from the 90 most likely tokens

**Your answer:**

**6.** "Autoregressive" generation means:

- A. The model generates all tokens at the same time
- B. The model repeats the prompt back
- C. Each new token is predicted from the prompt plus all tokens generated so far, one at a time
- D. The model trains itself while it generates

**Your answer:**

**7.** Why do LLMs often fail to count the letters in a word like "strawberry"?

- A. They cannot count at all
- B. They see tokens (pieces like "str", "aw", "berry"), not individual letters
- C. The word is not in their training data
- D. Temperature is too high

**Your answer:**

**8.** The same sentence in English and in Arabic is usually:

- A. More tokens in English, because English words are longer
- B. More tokens in Arabic, because most tokenizers learned mainly from English text
- C. Impossible to compare
- D. The same number of tokens

**Your answer:**

**9.** What is the main job of special tokens like `<|im_end|>`?

- A. Count the tokens used
- B. Encrypt the conversation
- C. Make the text look nicer
- D. Mark structure, such as where a message ends, so the model knows when to stop

**Your answer:**

**10.** A model has a context window of 32k (32,000). This means:

- A. The model can answer 32,000 questions
- B. The prompt plus the generated answer can be at most about 32,000 tokens
- C. The model can read 32,000 words
- D. The model can handle 32,000 characters

**Your answer:**

**Done?** Check yourself in [Answers: quiz before](#answers-quiz-before), then come back and read the theory.

## Theory

How a language model reads text, and how it picks each next word. No background needed: every new word is explained the first time it appears.

**Quick reminder.** An **LLM** (large language model) is a program that has read a huge amount of text and learned one skill: given some text, guess what comes next. Qwen3-8B, the model we run, is one of them. ("8B" means it has 8 billion numbers inside it, called **weights**, that it learned during training.)

### 1. Tokens: how the model sees text

A model can only work with numbers, not letters. So before the model sees your text, the text is cut into small pieces called **tokens**, and each piece is replaced by its number, called a **token ID**.

Think of a giant dictionary where every entry has a number. The dictionary is called the **vocabulary**. Qwen3's vocabulary has about 151,000 entries. An entry can be a whole word (` warehouse`), part of a word (`berry`), a single letter, a digit or a punctuation mark.

The program that does the cutting and numbering is the **tokenizer**. It works in both directions: text → numbers before the model, numbers → text after it.

```
text:       "The data warehouse"
tokens:     ["The", " data", " warehouse"]
token IDs:  [785, 821, 30112]
```

**Rules of thumb**

- In English, one token is about ¾ of a word, or about 4 letters. So 100 words ≈ 130 tokens.
- Everything about an LLM is measured in tokens, not words: the price you pay, the speed, and how much text it can handle at once.
- The tokenizer is not "smart". It is a simple lookup: find the pieces in the dictionary, write down their numbers. It does not need a **GPU** (the graphics card that does the heavy math for the model). An ordinary **CPU** (the computer's main processor) does it in a blink. Only the model itself needs the GPU.

**Four things you can see when you look at tokens**

1. **Other languages cost more tokens.** The dictionary was built from training text that was mostly English. So English words often have their own entry (` warehouse` is one token), while Arabic or Russian words get cut into small pieces. In our test, the same sentence "The data warehouse is ready." was 6 tokens in English, 8 in Arabic (even though the Arabic had fewer characters) and 9 in Russian. More tokens means you pay more, wait longer, and fit less text.

2. **The model does not see letters.** "strawberry" arrives as three pieces, `str | aw | berry`, which are just three numbers to the model. Ask it "how many r's are in strawberry?" and it has to *remember* how each piece is spelled, the way you might remember that the number 7 is spelled "s-e-v-e-n". It often has not learned that well, so it gets the answer wrong.

3. **Digits are cut one by one.** In Qwen (and Llama 3), every digit is its own token. The date "2026-12-19 12:27:33" became 19 tokens, one per character. Why? Imagine "2026" were one token but "2027" were split into "20" + "27". The model would see similar numbers in completely different shapes, which makes math harder to learn. One digit per token keeps numbers consistent.

4. **The space goes with the next word.** The token is ` data` (space + data), not `data` plus a separate space.

### 2. How the dictionary is built: BPE

The most common way to build a token dictionary is **BPE** (byte-pair encoding). A **byte** is the smallest unit a computer stores text in: an English letter is 1 byte; an Arabic or Russian letter is 2 bytes. There are only 256 different bytes.

BPE works like this:

1. Start with a tiny dictionary: just the 256 bytes.
2. Read a huge pile of text and find the two pieces that stand next to each other most often. For example, `t` followed by `h`.
3. Glue them into a new entry, `th`, and add it to the dictionary.
4. Repeat: maybe `th` + `e` → `the`, then ` ` + `the` → ` the`... Stop when the dictionary is as big as you want (about 151,000 for Qwen3).

Result: common words become one token; rare words stay as several pieces. And because everything starts from bytes, *any* text can be written with this dictionary, even a made-up word or an emoji. Nothing is ever "unknown".

**Why does the model give 151,936 scores when the dictionary has 151,669 tokens?** (We will see "scores" in section 4.) GPUs calculate fastest when sizes are round numbers in computer terms, such as multiples of 64 or 128. 151,936 = 128 × 1,187. So the designers made the output a bit bigger than needed, a little like buying a box with spare compartments. The extra 267 slots are never used, and the model learned to give them very low scores.

**Big dictionary or small one?**

| Bigger vocabulary | Smaller vocabulary |
|---|---|
| Text becomes fewer tokens: cheaper, faster, more fits in | Text becomes more tokens |
| The model needs more weights to handle all the entries | The model is a bit smaller |
| Rare entries are seen less often in training, so the model knows them less well | Every entry is seen many times and well learned |

Other dictionary-building methods you may hear about: **WordPiece** (used by BERT) and **SentencePiece / Unigram** (used by T5 and Llama 2). The idea is similar.

### 3. Special tokens and the chat format

**Special tokens** are dictionary entries that are not real text. They are like punctuation for the conversation: they mark where things start and end. Qwen uses:

- `<|im_start|>`: a message starts here
- `<|im_end|>`: a message ends here
- `<|endoftext|>`: the whole text ends here

When you chat with a model, you send a list of messages. But the model only reads one long piece of text. A **chat template** is the recipe that turns the list of messages into that one piece of text. For Qwen it looks like this:

```
<|im_start|>system
You are a SQL expert.<|im_end|>
<|im_start|>user
How many trips are there?<|im_end|>
<|im_start|>assistant
```

Every message has a **role**: who is speaking.

- **system**: background instructions from the app developer ("You are a SQL expert"). The **system prompt** is simply this first message.
- **user**: the person asking.
- **assistant**: the model.

Important points:

- Every model family has its own template. Use the wrong one and the answers get worse, like writing a letter in the wrong form so the office misreads it.
- The model stops writing when it outputs the **end-of-turn** token (`<|im_end|>` for Qwen), the way you stop talking when you have finished your sentence.
- **`add_generation_prompt=True`** adds the last line, `<|im_start|>assistant`, to the text. It is like writing "Assistant:" and leaving the rest blank: the next thing the model writes is its answer.

**Base model vs instruct model**

- A **base model** has only been trained to continue text. Give it "Once upon a time" and it writes a story. It is not trying to help you.
- An **instruct model** (also called a **chat model**) was trained further on conversations in the chat format, so it learned to act as a helpful assistant.

But an instruct model only acts like an assistant *inside its chat format*. Send it plain text without the template and it goes back to just continuing text. When we sent Qwen the raw sentence "The most popular database for analytics is", one run continued with "True or False?", as if it were writing a school quiz. There was no assistant turn, so it simply guessed what kind of document this text came from.

**Thinking mode and prefilling**

Qwen3 can "think out loud" before answering: it writes its reasoning between `<think>` and `</think>`, then the answer. To switch this off, you pass `enable_thinking=False`. The template then adds an *empty* think section to the end of the prompt:

```
<|im_start|>assistant
<think>

</think>
```

The model learned that the answer always comes after `</think>`. Since the thinking section is already there (and empty), it goes straight to the answer.

Writing the beginning of the model's reply yourself like this is called **prefilling**. It is a common trick to steer the model. Another example: start the reply with `{` and the model will most likely continue with JSON.

### 4. How the model picks the next token

Each time the model runs once over the text (this is called a **forward pass**), it gives back a **logit** for every entry in the dictionary: about 152,000 numbers. A logit is a raw score: the higher it is, the more the model thinks this token should come next. Logits can be any number, even negative, so they are not percentages yet.

Then a few steps turn those scores into one chosen token:

```
logits ─► divide by temperature ─► softmax ─► probabilities ─► top-k / top-p filter ─► pick one token
```

**Softmax** is a formula that turns any list of scores into **probabilities** (chances): every one becomes positive, and together they add up to 1 (100%). Bigger scores get much bigger chances.

```
P(token i) = e^(logit_i / T) / Σ e^(logit_j / T)
```

How to read it: `e` is a special number (about 2.718); `e^x` grows very fast as `x` grows. `Σ` means "add up over all tokens". So: take each score, make it positive and stretched with `e^`, then divide by the total so everything adds up to 1. `T` is the temperature, explained next.

**Example** with only three tokens:

| Token | Logit | Probability after softmax (T = 1) |
|---|---|---|
| ` SQL` | 3.0 | 67% |
| ` Postgres` | 2.0 | 24% |
| ` Excel` | 1.0 | 9% |

**The settings that control the pick**

| Setting | What it does | Typical value |
|---|---|---|
| **Temperature (T)** | All logits are divided by T. Small T (below 1) makes the favorite even more likely. Big T (above 1) evens the chances out | 0 for SQL and data extraction; 0.7–1.0 for creative writing |
| **Top-k** | Keep only the k most likely tokens, throw away the rest | 20–50 |
| **Top-p** (also called **nucleus sampling**) | Keep the most likely tokens, adding them one by one until their chances add up to p | 0.9–0.95 |
| **Greedy** (`do_sample=False`) | No dice roll: always take the most likely token | Tasks with one right answer |
| **Max new tokens** | The longest answer allowed, in tokens. Writing stops there | Depends on the task |
| **Repetition penalty** | Lowers the scores of tokens already used, so the model repeats itself less | 1.0–1.2 |

**Sampling** means picking a token at random, but weighted by the probabilities, like rolling a loaded die. A token with 67% chance wins about 2 rolls in 3.

**Top-p example.** Chances are: ` SQL` 50%, ` Postgres` 30%, ` Excel` 15%, and then thousands of tokens with tiny chances. With top-p = 0.9: keep ` SQL` (50%), add ` Postgres` (now 80%), add ` Excel` (now 95%, past 90%), stop. Only those three can be picked. When the model is very sure, the kept set may be a single token; when unsure, it may be hundreds. Top-k, by contrast, always keeps exactly k tokens. If you set both, both filters apply.

**What temperature changes, and what it doesn't.** Dividing all scores by the same number never changes their *order*: the favorite stays the favorite. It only changes how far apart the chances are. Measured on Qwen3-8B for *"The most popular database for analytics is"*:

| Next token | T = 0.2 | T = 1.0 | T = 2.0 |
|---|---|---|---|
| ` SQL` | 84.8% | 9.9% | 0.7% |
| ` Oracle` | 4.0% | 5.4% | 0.5% |

At T = 0.2 the gaps between scores got 5 times bigger, so ` SQL` dominates. At T = 2.0 the gaps were halved, so the chances spread out over all 150,000 tokens and even the favorite has less than 1%.

**The long tail.** In any given spot, almost all of the 150,000 tokens are wrong: Chinese characters, code symbols, random word pieces. Each one has a tiny chance. This crowd of unlikely tokens is called the **long tail**. One tiny chance does not matter, but 150,000 tiny chances added together can be most of the total, especially at high temperature. So when the model rolls the die over the whole dictionary, it often lands on nonsense. And once one nonsense token is in the text, the next guesses build on it and the text goes completely off the rails. That is what we saw at temperature 1.5 without top-p: random words in random languages. **Top-p and top-k fix this by cutting off the tail** before the roll.

**Greedy always gives the same answer**, because there is no dice roll: the same text always gives the same scores, and the top one is always picked. A small caveat: GPUs do math with **floating-point numbers** (numbers with a limited number of decimal places, so tiny rounding happens). When a server processes many users' requests together (**batching**), the order of the math can change, and the rounding with it. Very rarely, that flips which token is on top.

**Beam search: a third way to pick.** Greedy looks only one token ahead: it takes the best token now, even if that leads to a worse sentence later. **Beam search** keeps several unfinished answers at the same time, for example 4 (this number is called the **beam width**). At every step it tries to continue each of them, scores every result by the chance of the *whole* text so far, and keeps only the best 4. At the end it returns the text with the highest total chance. Like a chess player who thinks through a few promising lines of play, not only the best-looking next move. The price: about 4 times more work. And for chat models the most likely whole text is often dull and repeats itself, so chat LLMs use sampling. You still meet beam search where one exact answer is wanted, such as machine translation and turning speech into text.

### 5. One token at a time

The model writes **one token at a time**. Each new token is added to the text, and then the whole thing goes back into the model to guess the next one. This is called **autoregressive** generation ("auto" = self, "regressive" = feeding back: the model feeds its own output back in).

```
prompt                         -> " SQL"
prompt + " SQL"                -> ","
prompt + " SQL,"               -> " but"
...until the end-of-turn token or the max_new_tokens limit
```

That is why a long answer takes longer than a short one: every token is one more trip through the model.

Generation has two phases:

- **Prefill:** the model reads your whole prompt in one go. All tokens are processed at the same time (**in parallel**), so this is fast. While reading, it saves notes about every token in memory, called the **KV cache**, so it never has to re-read the prompt from scratch.
- **Decode:** the model writes the answer, one token after another (**sequentially**, which cannot be done in parallel, since each token needs the previous one). This is the slow part. The limit is not the math but how fast the GPU can read the model's 8 billion weights from its memory for every single token (**memory bandwidth**, from Iteration 000).

Two speed numbers come from this:

- **TTFT** (time to first token): how long until the first word appears. Mostly the prefill.
- **Tokens per second**: how fast the rest of the answer streams out. That is the decode speed.

### 6. Why this matters for our data agent

An **agent** is an LLM that can also use **tools**: for example, run a SQL query on a real database and read the result.

- **Hallucination.** The model picks *likely* tokens, not *true* ones. When we asked for "the most popular database for analytics", the top answer was " SQL". But SQL is a *language* for asking databases questions, not a database. The model wrote it because "SQL" often appears in sentences like this. A **hallucination** is exactly that: an answer that sounds right but is false. Agents fight it by letting the model look up real data with tools instead of guessing.
- **Steps with one right answer** (writing SQL, calling a tool, producing JSON) use temperature 0, so the output is predictable.
- **Context window.** This is the largest number of tokens the model can handle at once, counting your prompt *and* its answer together. A 32k window (32,000 tokens) is not 32,000 words: how many words fit depends on the language and the text. In an agent, the system prompt, the tool descriptions, the chat history and any looked-up data all have to fit in that one budget.

### Key terms

| Term | Meaning |
|---|---|
| **Token** | A small piece of text (word, part of a word, digit, symbol) that the model reads and writes, with its own ID number |
| **Vocabulary** | The fixed dictionary of all tokens a model knows, about 151,000 for Qwen3 |
| **Tokenizer** | The program that cuts text into tokens and turns them into ID numbers, and back |
| **BPE** | Byte-pair encoding: builds the token dictionary by starting from single bytes and repeatedly gluing together the pair that appears most often |
| **Byte** | The smallest unit of stored text; there are 256 different ones |
| **Special token** | A dictionary entry that is not real text but marks structure, like the end of a message |
| **Chat template** | The model's recipe for turning a list of messages into one piece of text |
| **Role** | Who wrote a message: system, user or assistant |
| **System prompt** | The first message, with background instructions from the developer |
| **Base / instruct model** | A model that only continues text / a model further trained to act as an assistant in chat format |
| **Prefilling** | Writing the start of the model's reply yourself, to steer what it writes |
| **Forward pass** | One run of the model over the text, producing scores for the next token |
| **Logit** | The model's raw score for one possible next token; higher means more likely |
| **Softmax** | A formula that turns scores into chances that are all positive and add up to 100% |
| **Sampling** | Picking the next token at random, weighted by the chances, like a loaded die |
| **Temperature** | A number all scores are divided by: low makes the favorite win more, high makes picks more random |
| **Top-k / top-p** | Keep only the k most likely tokens / keep the most likely tokens until their chances add up to p |
| **Greedy decoding** | Always picking the single most likely token; no randomness |
| **Beam search** | Keeping the few best unfinished answers at every step, and returning the most likely whole text |
| **Long tail** | The huge number of unlikely tokens whose tiny chances together add up to a lot |
| **Autoregressive** | Writing one token at a time, each based on everything before it |
| **Prefill / decode** | Reading the whole prompt at once / writing the answer token by token |
| **KV cache** | Notes the model saves about tokens it has already read, so it does not re-read them |
| **TTFT** | Time to first token: how long until the answer starts appearing |
| **Context window** | The most tokens the model can handle at once, prompt and answer together |
| **Hallucination** | An answer that sounds right but is false |
| **Agent** | An LLM that can use tools, such as running a database query, to get real information |

### Common mistakes

- Counting words or characters when the limit is in tokens.
- Sending a chat model plain text without its chat template, then wondering why it does not answer like an assistant.
- Using a high temperature for tasks with one right answer (SQL, JSON, sorting things into categories).
- Setting both top-k and top-p without knowing that both filters apply.
- Expecting temperature 0 to give exactly the same output every single time on a GPU server.

### Read more

- Andrej Karpathy, [*Let's build the GPT Tokenizer*](https://www.youtube.com/watch?v=zduSFxRajkE) (YouTube video): builds BPE from scratch, step by step.
- [Tiktokenizer](https://tiktokenizer.vercel.app): type any text and see how different models cut it into tokens.
- Hugging Face blog, [*How to generate text*](https://huggingface.co/blog/how-to-generate): greedy, top-k and top-p, with examples.
- Hugging Face Transformers docs, [*Chat templates*](https://huggingface.co/docs/transformers/chat_templating).

## Practice

Type the commands in the terminal, inside the project folder (`cd ~/orbit`). `uv run python <file>` runs a Python file with the project's installed packages (see [Iteration 000](000-setup-and-first-llm-call.md)).

### 1. Look at tokens (4 min)

```bash
uv run python scripts/explore_tokens.py
```

This runs on the CPU, without a GPU. A tokenizer is a simple lookup in a dictionary of pieces, not a neural network, so it needs no heavy math. Read [`scripts/explore_tokens.py`](../../scripts/explore_tokens.py).

What you will see (each line: number of characters → number of tokens, then the tokens separated by `|`):

```
 28 chars ->  6 tokens  The |  data |  warehouse |  is |  ready | .
 21 chars ->  8 tokens  مست | ود | ع |  البيانات |  ج | اه | ز | .
 24 chars ->  9 tokens  Х | р | ани | ли | ще |  данных |  готов | о | .
 10 chars ->  3 tokens  str | aw | berry
 19 chars -> 19 tokens  2 | 0 | 2 | 6 | - | 1 | 2 | ...
```

Notice:

- **The same sentence costs more tokens in Arabic and Russian.** The tokenizer's dictionary was built mostly from English text, so it has long English pieces (` warehouse` is one token) and only short Arabic and Russian ones. More tokens means you pay more, wait longer and fit less text into the **context window** (the most text the model can handle at once).
- **"strawberry" is 3 tokens.** The model never sees the letters, only three numbers. That is why LLMs struggle to count the r's in it.
- **Each digit is its own token.** Qwen does this on purpose, so every number is built from the same 10 pieces in the same way, which helps with arithmetic.
- **A space belongs to the token after it** (` data`, ` warehouse`).

**Your turn:** add a sentence of your own to the `SAMPLES` list in the script. Guess the token count first, then run it.

### 2. See the real prompt (2 min)

A chat app shows separate messages, but the model only reads one long piece of text. The end of the output shows that text for a **system** message (background instructions from the developer) plus a **user** message (the question):

```
<|im_start|>system
You are a SQL expert.<|im_end|>
<|im_start|>user
How many trips are there?<|im_end|>
<|im_start|>assistant
<think>

</think>
```

- `<|im_start|>` and `<|im_end|>` are **special tokens**: markers that are not real text but show where each message starts and ends. The recipe that turns messages into this text is the **chat template**.
- When the model writes `<|im_end|>`, its answer is finished and generation stops.
- The empty `<think></think>` is how `enable_thinking=False` works. Qwen3 normally writes its reasoning between these tags before answering. Here the reasoning section is already filled in, as empty, so the model goes straight to the answer.

### 3. Look inside one generation step (6 min)

```bash
CUDA_VISIBLE_DEVICES=0 uv run python scripts/next_token.py
```

(`CUDA_VISIBLE_DEVICES=0` lets the program use only GPU number 0, so the other GPUs stay free.)

Read [`scripts/next_token.py`](../../scripts/next_token.py). Each time the model runs once over the text (a **forward pass**), it gives back a **logit** for every token in its dictionary: a raw score, where higher means "more likely to come next". Then:

```
logits  ->  divide by temperature  ->  softmax  ->  probabilities  ->  keep top-p  ->  pick one
```

- **Temperature:** a number all scores are divided by. Low (like 0.2) makes the favorite even more likely; high (like 2.0) makes all tokens more equal.
- **Softmax:** a formula that turns the scores into **probabilities** (chances in %) that add up to 100%.
- **Top-p:** keep only the most likely tokens until their chances add up to p (for example 90%), and throw away the rest.
- **Pick one:** choose a token at random, weighted by the chances, like rolling a loaded die. This is called **sampling**.

What you will see for *"The most popular database for analytics is"* (the chance of each next token):

| Next token | Temperature 0.2 | Temperature 1.0 | Temperature 2.0 |
|---|---|---|---|
| ` SQL` | 84.8% | 9.9% | 0.7% |
| ` Oracle` | 4.0% | 5.4% | 0.5% |
| ` MySQL` | 0.7% | 3.8% | 0.4% |

- **Low temperature** makes the chances sharper: the top token takes almost everything.
- **High temperature** flattens them: 150,000 unlikely tokens, each with a tiny chance, together win most of the probability. This crowd of unlikely tokens is called the **long tail**.
- The order never changes: ` SQL` is the favorite at every temperature.

Then the script writes text three ways:

- **Greedy** (`do_sample=False`): no dice roll, always the top token. The same text every run.
- **Temperature 0.7, top-p 0.9**: varied but sensible (MySQL, Oracle, PostgreSQL).
- **Temperature 1.5, no top-p**: nonsense in random languages. Top-p cuts off the long tail of unlikely tokens, and this run had nothing to cut it.

Notice also that the model said " SQL", which is a language for asking databases questions, not a database. The model predicts likely *text*, not true *facts*. That is where **hallucinations** (answers that sound right but are false) come from.

### 4. Experiment (3 min)

Pick one:

- Change `PROMPT` to the start of a SQL query, e.g. `"SELECT passenger_count, avg(tip_amount) FROM trips GROUP BY"`. (SQL is the language for asking databases questions; this one asks for the average tip per number of passengers.) Is the model more confident about the next token?
- Add a setting with `top_k=5` (keep only the 5 most likely tokens) and compare it with top-p.

### What you built

- A script that shows how text becomes tokens, and what a chat prompt really is
- A script that shows the chances behind each token the model writes

**For the agent:** the **agent** we are building is an LLM that can use tools, such as running SQL on a real database. When it writes SQL in later iterations, we will use temperature 0 (greedy). SQL needs the most likely answer, not a creative one.

## Quiz after

These questions are about what you just ran and saw. Write your answer on the **Your answer** line under each question. Answer all 10 first, and only then check them in [Answers: quiz after](#answers-quiz-after) at the end of this page.

Reminder: a **token** is a small piece of text the model reads and writes as one unit; the **tokenizer** cuts text into tokens; a **logit** is the model's raw score for one possible next token.

**1.** "The data warehouse is ready." was 6 tokens; the same sentence in Arabic, with fewer characters, was 8. Why?

- A. The Arabic sentence has more words
- B. The tokenizer has fewer long Arabic pieces in its vocabulary, so it splits Arabic into smaller parts
- C. Arabic is written right to left
- D. Arabic needs a different model

**Your answer:**

**2.** The date "2026-12-19 12:27:33" became 19 tokens, one per character. Why did Qwen's designers split digits one by one?

- A. To save memory
- B. Because dates are rare in training data
- C. So numbers are always split the same way, which helps the model with arithmetic
- D. It is a bug

**Your answer:**

**3.** The model returned 151,936 scores (logits, one for each possible next token), but the tokenizer has 151,669 tokens. Why the difference?

- A. The output layer is padded to a round size that GPUs handle efficiently; the extra rows are never used
- B. The extra scores are for special tokens only
- C. The model has a different tokenizer
- D. Some tokens were deleted after training

**Your answer:**

**4.** At temperature 0.2, " SQL" had 84.8% probability. At temperature 2.0 it had 0.7%. What happened?

- A. Temperature 2.0 removed " SQL" from the vocabulary
- B. The model changed its mind
- C. Dividing the logits by 2.0 shrank the gaps between scores, so probability spread out over the whole vocabulary
- D. The script has a bug

**Your answer:**

**5.** Greedy decoding gave the same text in all three runs. Why?

- A. Three runs are too few to see a difference
- B. The random seed was fixed
- C. The output was cached
- D. Greedy always picks the most likely token, so there is no randomness

**Your answer:**

**6.** At temperature 1.5 with no top-p, the model wrote nonsense in random languages. What would fix it most directly?

- A. More GPUs
- B. A bigger max_new_tokens
- C. A longer prompt
- D. Top-p (e.g. 0.9) or top-k, to cut off the long tail of unlikely tokens

**Your answer:**

**7.** With `enable_thinking=False` (the setting that switches off Qwen3's written reasoning), the chat template (the recipe that turns messages into one prompt text) ends with an empty `<think></think>`. What is it for?

- A. It marks the end of the conversation
- B. It fills in the reasoning section as empty, so the model goes straight to the answer
- C. It is a formatting mistake
- D. It tells the model to think silently

**Your answer:**

**8.** In `next_token.py` the prompt (the text we send to the model) has no chat template, and one sample continued "True or False?". Why?

- A. Without the chat template there is no assistant turn, so the model just continues the text like a document
- B. top-p was too high
- C. The model was confused by the temperature
- D. The model always asks questions back

**Your answer:**

**9.** The most likely next token was " SQL", which is a language, not a database. What does this show?

- A. The model is broken
- B. SQL is a database
- C. Temperature was too low
- D. The model predicts likely text, not checked facts, which is where hallucinations come from

**Your answer:**

**10.** Why did `explore_tokens.py` not need a GPU (graphics card, the chip that runs the model)?

- A. Tokenization is a fast text algorithm, not a neural network
- B. It used a small model
- C. The tokenizer was cached
- D. It ran on the GPU automatically

**Your answer:**

**Done?** Check yourself in [Answers: quiz after](#answers-quiz-after).

## Interview questions

After this iteration you can answer these. Pick two, say your answer out loud in under 2 minutes, then compare with the [model answers](#answers-interview-questions) at the end of this page.

A few words appear in almost every question:

- **LLM** (large language model): a program that has read a huge amount of text and learned one skill, guessing what comes next. Qwen3-8B, the model we run, is one.
- **Token**: a small piece of text (a word, part of a word, a digit or a symbol) that the model reads and writes. Each token has an ID number. In English, 100 words are about 130 tokens.

### AI engineering

**1. Walk me through how an LLM generates a response, step by step.**

*The interviewer wants the full path: from the chat messages you send to the text that comes back.*

**2. Explain temperature, top-k and top-p. Which settings would you use for SQL generation, and which for a marketing slogan?**

*Temperature, top-k and top-p are settings that control how the model picks each next token. **SQL** is the language used to ask a database questions, e.g. "how many trips are there?". A slogan is a short catchy advertising line.*

**3. How does BPE tokenization work, and what are the trade-offs of a bigger vocabulary?**

*Tokenization means cutting text into tokens. **BPE** (byte-pair encoding) is the most common way to build the token dictionary. The **vocabulary** is that dictionary: the list of all tokens the model knows. A **trade-off** is what you win and what you lose with a choice.*

**4. Why do LLMs hallucinate, and how can you reduce it?**

*To **hallucinate** means to give an answer that sounds right but is false.*

**5. How do you make an LLM's output reproducible?**

*Reproducible means: run it again with the same input, get the same output.*

### Data engineering

**6. You must run an LLM over 10 million documents through a paid API. How do you estimate the cost before you start?**

*An **API** (application programming interface) here means a company's online service: your program sends it text, it runs the model and sends back the answer, and you pay per token.*

### From the question banks

The folder [questions/](../../questions/) holds three lists of interview questions, with an estimate of how often each one is asked: **AI** (AI engineering), **DE** (data engineering) and **ML** (machine learning engineering). The number is the question's number in its list. This iteration prepares you for the questions below. Ask yourself each one. The last column says where on this page the answer is.

| Bank | Question | Where the answer is |
|---|---|---|
| AI 61 | How does an LLM work, at a high level? | [Interview question 1](#answers-interview-questions). The full picture comes later, in the iteration *How a language model works* |
| AI 66 · ML 209 | How does tokenization work (BPE, WordPiece, SentencePiece)? Why pieces of words, and what does a bigger vocabulary cost? | [Interview question 3](#answers-interview-questions) and [Theory, part 2](#2-how-the-dictionary-is-built-bpe) |
| AI 67 | What does the model actually receive when you send it a prompt? | [Theory, part 3](#3-special-tokens-and-the-chat-format) and [Practice, step 2](#2-see-the-real-prompt-2-min) |
| AI 68 · ML 233 · ML 238 | Why do LLMs miscount letters and struggle with arithmetic? Why do Arabic and Russian cost more tokens than English? | [Theory, part 1](#1-tokens-how-the-model-sees-text) and [Practice, step 1](#1-look-at-tokens-4-min) |
| AI 71 | Explain temperature, top-k and top-p. | [Interview question 2](#answers-interview-questions) |
| AI 72 · ML 229 | Greedy decoding, beam search or sampling: how does the way of picking tokens change the quality of the text? | [Theory, part 4](#4-how-the-model-picks-the-next-token) |
| AI 73 | Why can the output change even at temperature 0? | [Interview question 5](#answers-interview-questions) |
| AI 76 · ML 304 | What are prefill and decode, and why is the first token slow? | [Theory, part 5](#5-one-token-at-a-time) and [Interview question 1](#answers-interview-questions) |
| AI 83 · ML 224 | Why do LLMs hallucinate, and what reduces it? | [Interview question 4](#answers-interview-questions) |
| AI 230 · DE 499 | How do you estimate the cost of one request, or of a large job, on a paid API? | [Interview question 6](#answers-interview-questions) |

## Finish

1. Write your two quiz scores into the [progress table](../README.md#progress).
2. Save a snapshot of your work in git (the project's history) and upload it:

```bash
git add -A
git commit -m "Iteration 001: tokens and generation"
git push
```

## Answers

Open each part only after you have answered its questions.

### Answers: quiz before

**1. A.** BPE builds the token dictionary from real text. It starts with the smallest pieces (single bytes, roughly single letters) and looks for the two pieces that most often stand side by side, for example `t` and `h`. It glues them into a new piece, `th`, adds it to the dictionary, and repeats thousands of times: `th` + `e` → `the`, ` ` + `the` → ` the`, and so on. In the end, common words like " the" or endings like "ing" are one token, and rare words stay split into several pieces.
*Why not the others:* B: splitting on spaces would make every word its own entry, and a new word would be "unknown"; BPE avoids that. C: BPE is about text, not the model's weights. D: no translation happens, every language is handled the same way.

**2. C.** Each time the model runs, it gives a score to every token in its dictionary (about 152,000 scores). That score is the logit. A higher logit means "I think this token is more likely to come next". Logits are not percentages yet: they can be negative, like -3.2, and they do not add up to 100. Softmax (question 3) turns them into percentages.
*Why not the others:* A: the name sounds like "log", but it has nothing to do with log files. B: token IDs are what goes *into* the model; logits come *out*. D: weights are what the model learned in training; logits are what it outputs for one specific text.

**3. A.** Softmax takes any list of scores and turns them into chances. Every chance becomes positive, they all add up to 1 (100%), and higher scores get much bigger chances. Example: scores 3, 2 and 1 become about 67%, 24% and 9%. The formula is P(i) = e^(score i) / (sum of e^(score) for all tokens): raise the special number e (about 2.718) to the power of each score, then divide by the total.
*Why not the others:* B: order does not matter to softmax, and nothing is sorted alphabetically. C: negative scores are not removed, they just become small chances. D: picking the top token is greedy decoding, a separate step that may come after softmax.

**4. D.** Before softmax, every score is divided by the temperature. Dividing by a small number like 0.2 is the same as multiplying by 5, so the gaps between scores get 5 times bigger, and the favorite token wins by a lot more. The output becomes more predictable. At a temperature close to 0, the favorite gets almost 100%, which is the same as always picking the top token (greedy).
*Why not the others:* A: temperature does not set the length; `max_new_tokens` does. B: the math takes the same time at any temperature. C: that is what *raising* the temperature does.

**5. A.** Top-p (also called nucleus sampling) sorts the tokens from most to least likely and keeps adding them until their chances add up to p, here 90%. Only those tokens can be picked. Example: ` SQL` 50%, ` Postgres` 30%, ` Excel` 15%: after three tokens the total is 95%, so only these three stay in. The nice thing is that it adapts: when the model is very sure, maybe one token is kept; when it is unsure, maybe hundreds.
*Why not the others:* B: almost no token ever has more than 90%, so usually nothing would be left. C: the answer length is set by `max_new_tokens`. D: "keep the 90 most likely" would be top-k with k = 90, a different setting.

**6. C.** The model writes one token, adds it to the text, then reads everything again to guess the next token, and so on. "Auto" means self, and "regressive" here means it feeds its own output back in as input. This is why a 500-token answer takes about 10 times longer than a 50-token one: each token is a separate trip through the model.
*Why not the others:* A: that is the opposite; each token needs the one before it, so they cannot all be made at once. B: it continues after the prompt, it does not repeat it. D: the model does not learn anything while it answers; its weights stay fixed.

**7. B.** The model never sees the letters s-t-r-a-w-b-e-r-r-y. It sees three numbers, like 495, 672 and 15357, for the pieces `str`, `aw` and `berry`. To count the r's, it would need to remember how each piece is spelled, like remembering that "7" is spelled s-e-v-e-n. It often has not learned that well, so it guesses.
*Why not the others:* A: models can count things they can actually see, like words in a list. C: "strawberry" is a very common word. D: even with temperature 0 the model fails, because the problem is how it sees the word, not randomness.

**8. B.** The tokenizer's dictionary was built mostly from English text, so it has many long English pieces: a whole English word is often one token. It has fewer Arabic pieces, so an Arabic word is cut into several smaller ones. The same meaning costs more tokens: you pay more, wait longer, and fit less text into the model.
*Why not the others:* A: it is the other way round; English is the language the dictionary knows best. C: you can simply run both through the tokenizer and count. D: the counts are different, and we measured it (6 vs 8).

**9. D.** Special tokens are like punctuation for a conversation. `<|im_start|>` says "a message starts here", `<|im_end|>` says "this message is finished". The model learned to write `<|im_end|>` when its answer is done, and the program stops generating when it sees it. Without these markers, the model would not know where your question ends and its answer begins.
*Why not the others:* A: counting tokens is done by the program, not by special tokens. B: they are ordinary dictionary entries, nothing is hidden. C: you never see them in the final answer; they are removed before display.

**10. B.** The context window is the largest amount of text the model can handle at once, measured in tokens, and it counts *both* your prompt *and* the answer. If your prompt is 30,000 tokens, only about 2,000 are left for the answer. 32,000 tokens is about 24,000 English words, and fewer in languages that need more tokens per word.
*Why not the others:* A: it has nothing to do with the number of questions; it is about how much text fits in one go. C and D: the limit is in tokens, not words or characters.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress).

Now go back up and read the [theory](#theory).

### Answers: quiz after

**1. B.** The tokenizer's dictionary was learned from text that was mostly English. So it contains many long English pieces (` warehouse` is a single token), but fewer long Arabic pieces. Arabic words therefore get cut into smaller parts, and the same sentence becomes more tokens even though it has fewer characters. In practice, that means Arabic-speaking users pay more, wait longer and fit less text, which is worth knowing if your users write in Arabic.
*Why not the others:* A: the number of tokens depends on how the words are cut, not mainly on how many words there are. C: the direction of writing does not matter to the tokenizer; it just reads bytes in order. D: the same model handles both; it just needs more tokens for Arabic.

**2. C.** Imagine the dictionary had "2026" as one token but had to split "2027" into "20" + "27". Then two almost identical numbers would look completely different to the model, and learning math like "2026 + 1" would be much harder. When every digit is its own token, every number is built the same way, from the same 10 pieces, so the model can learn the rules of numbers more easily. The cost is more tokens: the date became 19 tokens, one per character.
*Why not the others:* A: it actually uses *more* tokens, so it does not save anything. B: dates are very common in training text. D: it was a deliberate design choice, also used in Llama 3.

**3. A.** GPUs calculate fastest when the sizes of the tables of numbers they work with are "round" in computer terms, like multiples of 64 or 128. 151,669 is not round, so the designers made the output layer 151,936 = 128 × 1,187. The extra 267 slots are like spare compartments in a box: they exist, but no token ever lives there. During training the model learned to give them very low scores, so they are never picked.
*Why not the others:* B: special tokens are inside the 151,669 dictionary entries already. C: the model and tokenizer come as a pair from the same files. D: nothing was deleted; the extra slots were never used.

**4. C.** The model's scores were exactly the same in both runs; it did not change its mind. Temperature only divides all scores by the same number before softmax. Dividing by 0.2 made the gaps between scores 5 times bigger, so ` SQL` stood far above the rest (84.8%). Dividing by 2.0 halved the gaps, so the scores became close to each other, and the chances spread out over all 150,000 tokens; even the favorite got only 0.7%. Note that ` SQL` stayed the most likely token at every temperature: temperature never changes the order, only how spread out the chances are.
*Why not the others:* A: temperature never removes tokens; that is what top-k and top-p do. B: the model's scores do not depend on the temperature at all. D: this is exactly what temperature is supposed to do.

**5. D.** Greedy decoding has no dice roll: at every step it simply takes the token with the highest score. The same text always gives the same scores, so the same token wins every time, and the whole answer comes out the same. (Small caveat: on a busy GPU server, tiny rounding differences in the math, for example when many users' requests are processed together, can very rarely change which token is on top.)
*Why not the others:* A: you could run greedy a thousand times and get the same text. B: a seed only matters when there is randomness; greedy has none. C: nothing was cached between runs.

**6. D.** Out of 150,000 tokens, almost all are wrong in any given spot: Chinese characters, code symbols, random word pieces. Each has a tiny chance, but there are so many of them that together they can add up to most of the total. This crowd is called the long tail. A high temperature makes the tail even bigger, so the random pick often lands on nonsense. Once one nonsense token is in the text, the next guesses build on it and everything goes off the rails. Top-p (keep only tokens that add up to 90%) or top-k (keep only the top 20–50) throws the tail away before the pick, so only sensible tokens remain.
*Why not the others:* A: more GPUs make it faster, not smarter. B: more tokens would only mean more nonsense. C: a longer prompt does not change how the token is picked.

**7. B.** Qwen3 normally writes its reasoning first, between `<think>` and `</think>`, and then the answer. It learned that the answer always comes right after `</think>`. When we put an empty `<think></think>` at the end of the prompt ourselves, it looks to the model as if the thinking is already done, so it goes straight to the answer. Writing the beginning of the model's reply yourself like this is called prefilling, and it is a common trick to steer what the model writes.
*Why not the others:* A: the end of a message is marked by `<|im_end|>`, not by think tags. C: the template adds it on purpose. D: the model does not think at all here; there is no hidden thinking.

**8. A.** A chat model only behaves like an assistant inside its chat format, where it sees `<|im_start|>assistant` and knows it should answer. `next_token.py` sent plain text with no template, so there was no "assistant" turn. The model did what it learned first: continue the text as if it were part of some document. "The most popular database for analytics is" looks like the start of a quiz question in a textbook, so it continued with "True or False?".
*Why not the others:* B: top-p only cuts off unlikely tokens; "True or False?" was a likely continuation for a quiz-like text. C: temperature changes how random the pick is, not what kind of text the model thinks it is writing. D: inside the chat format, the model answers normally.

**9. D.** SQL is a language for asking databases questions, not a database. (Databases are things like PostgreSQL or Oracle.) The model still put " SQL" on top, because in the text it learned from, "SQL" very often appears in sentences about databases and analytics. The model predicts what *sounds* likely, not what is *checked* to be true. An answer that sounds right but is false is called a hallucination. That is why our agent will look up real data with tools instead of trusting the model's memory.
*Why not the others:* A: the model did exactly what it was built to do: predict likely text. B: SQL is a language, not a database. C: at a low temperature " SQL" would be picked even more often; temperature cannot make a wrong favorite right.

**10. A.** A tokenizer does not do heavy math. It looks up pieces of text in its dictionary and applies its merge rules, the same kind of simple text work your computer does when you press Ctrl+F. The computer's main processor (CPU) does this in a blink. A GPU is only needed for the model itself, which does billions of multiplications for every token.
*Why not the others:* B: no model was loaded in that script, only the tokenizer. C: caching only saves downloading the files; the tokenizer would not need a GPU even the first time. D: nothing was moved to the GPU.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress) next to your quiz-before score.

Next: the [interview questions](#interview-questions).

### Answers: interview questions

Read these only after you have answered out loud. The words in **bold** are the proper technical terms: use them in a real interview. The plain explanation next to each one is for you, so you understand what you are saying.

#### 1. Walk me through how an LLM generates a response, step by step.

1. **Chat template.** A conversation is a list of messages, but the model reads only one long piece of text. The model's **chat template** (its recipe for joining the messages) turns the list into one string with **special tokens**. Special tokens are dictionary entries that are not real text: they mark where each message starts and ends, like `<|im_start|>` and `<|im_end|>` in Qwen.
2. **Tokenizer.** The **tokenizer** (the program that cuts text into tokens and looks up their numbers) turns the string into **token IDs**. Example: "The data warehouse" → `[785, 821, 30112]`.
3. **Prefill.** The model reads all the prompt tokens at once, **in parallel** (at the same time, not one by one), so this part is fast. The model is built from many **layers** (stages the text passes through, one after another). At each layer it computes two lists of numbers for every token, called **keys and values**: notes that later tokens use to "look back" at this one. It saves them in the **KV cache** (K for keys, V for values), so it never has to re-read the prompt from scratch.
4. **Decode loop.** Now the model writes the answer, one token at a time:
   - It outputs a **logit** (a raw score) for every token in its dictionary, about 152,000 scores. Higher score = the model thinks that token fits better next.
   - The scores are divided by the **temperature** (a setting: low makes the favorite win more, high makes the pick more random).
   - **Softmax** (a formula) turns the scores into **probabilities**: chances that are all positive and add up to 100%. Example: scores 3, 2, 1 become about 67%, 24%, 9%.
   - **Top-k** or **top-p** (filters, see question 2) throw away the unlikely tokens.
   - One token is picked, like rolling a loaded die.
   - It is added to the end of the text, and the loop repeats. Each round reuses the KV cache, so only the new token needs fresh work.
5. **Stop.** The loop stops when the model writes the **end-of-turn token** (`<|im_end|>` for Qwen, its way of saying "I'm done"), or when it hits the **token limit** (`max_new_tokens`, the longest answer allowed). The tokenizer then turns the IDs back into text.

Why this matters: decode is one trip through the model per token. That is why long answers are slow, and why "time to first token" (mostly prefill) and "tokens per second" (decode speed) are two separate speed numbers.

#### 2. Explain temperature, top-k and top-p. Which settings would you use for SQL generation, and which for a marketing slogan?

**Temperature** divides the logits (the raw scores) before softmax.
- Below 1 makes the output **sharper** and more predictable: the gaps between scores grow, so the favorite wins more often.
- Above 1 makes it **flatter** and more random: the gaps shrink, so unlikely tokens get picked more.
- Example from our run on Qwen3-8B, next word after "The most popular database for analytics is": ` SQL` had 84.8% at temperature 0.2, 9.9% at 1.0, and only 0.7% at 2.0. The favorite stays the favorite; only its share changes.

**Top-k** keeps only the k most likely tokens and throws away the rest. With k = 40, only the top 40 tokens can ever be picked, however sure or unsure the model is.

**Top-p** (also called **nucleus sampling**) keeps the smallest set of tokens whose probabilities add up to p. So it **adapts to how sure the model is**. Example with p = 0.9: chances are SQL 50%, Postgres 30%, Excel 15%, then thousands of tiny ones. Keep SQL (50%), add Postgres (80%), add Excel (95%, past 90%), stop. If the model were 95% sure of one token, only that one token would be kept.

Why filter at all? There are about 150,000 tokens, and almost all are wrong in any given spot. Each has a tiny chance, but together they add up to a lot (the **long tail**). Without a filter, the die sometimes lands on nonsense, and the text goes off the rails.

For **SQL**, use **temperature 0**, also called **greedy decoding**: always take the single most likely token, no dice roll. A query has one right answer, so you want the most likely, correct one. It also makes the output **repeatable** (same input, same output).

For a **slogan**, use something like **temperature 0.8–1.0 with top-p 0.9–0.95**. The temperature gives **variety** (a different idea each time). Top-p cuts off the long tail, so you get variety **without nonsense**.

#### 3. How does BPE tokenization work, and what are the trade-offs of a bigger vocabulary?

**How BPE works.** A **byte** is the smallest unit a computer stores text in; there are only 256 different bytes (an English letter is 1 byte, a Russian letter 2).
1. BPE starts with a dictionary of **single bytes**.
2. It counts which **adjacent pair** (two pieces standing next to each other) appears most often in the **training text** (the huge pile of text used to build it). For example `t` + `h`.
3. It **merges** that pair into a new token, `th`, and adds it to the dictionary.
4. It repeats (`th` + `e` → `the`, and so on) until the vocabulary reaches a target size, e.g. **150k** (150,000; Qwen3 has about 151,000).

Result: common words become one token, rare words stay as several pieces. Because it starts from bytes, any text can be written, even emojis or made-up words. Nothing is ever "unknown".

**A bigger vocabulary** packs text into **fewer tokens**. That gives:
- **Cheaper and faster per word**: you pay per token, and the model writes one token per step.
- **More fits in the context**: the **context window** (the most tokens the model can handle at once) holds more words.
- **Better coverage of other languages**: more of their words get their own entry instead of being cut into many pieces. In our test, "The data warehouse is ready." was 6 tokens in English but 9 in Russian.

**The costs:**
- **Larger embedding and output layers.** The **embedding layer** is the model's first step: a table that turns each token ID into a list of numbers. The **output layer** is the last step: it gives one score per token. Both have one row per dictionary entry, so a bigger dictionary means more weights (the learned numbers inside the model): **more memory and more compute per token** (more math for every token).
- **Rare tokens get less training.** With more entries, each one appears less often in the training text, so the model learns it less well.

#### 4. Why do LLMs hallucinate, and how can you reduce it?

**Why.** The model is trained to produce **likely** text, not **true** text. When it does not know the facts, a fluent wrong answer is still likely text, so it writes it. Example from our run: asked for "the most popular database for analytics", Qwen's top answer was "SQL". But SQL is a language, not a database. "SQL" simply appears often in sentences like that.

**Ways to reduce it:**
- **Grounding**: give the model the real facts instead of letting it guess. Two ways:
  - **RAG** (retrieval-augmented generation): first search your documents, then paste the relevant parts into the prompt, so the model answers from them. Like an open-book exam.
  - **Tools**: let the model call real programs. Example: run a real SQL query on the database instead of guessing the numbers. A model that can do this is called an **agent**.
- **Ask for citations** (the source for each claim) and **check that they are real**, because the model can invent sources too.
- **Let it say "I don't know"**: write in the prompt that this is an allowed answer. Otherwise it tries to answer anyway.
- **Lower temperature** for factual tasks, so it sticks to its most likely answer instead of rolling for unlikely ones.
- **Evaluate**: build a **test set** (questions where you know the right answer), measure the **hallucination rate** (what share of answers are false, e.g. 6 out of 100 = 6%), and track it every time you change the model or prompt.

#### 5. How do you make an LLM's output reproducible?

- Use **greedy decoding** (temperature 0: always take the top token, no randomness), **or a fixed random seed**. A **seed** is the starting number for the random-number generator. Same seed = the same "random" dice rolls every time, like shuffling a deck in exactly the same way.
- **Pin the model version and the prompt**: always use exactly the same model (e.g. `Qwen3-8B`, not "the latest") and the same prompt text. **Log both** (save them with each result), so you can see later what produced an answer.
- **Know the limit.** GPUs (the graphics cards that do the model's math) use **floating-point** numbers: numbers with limited decimal places, so tiny rounding happens. When a server runs your request together with other users' requests (**batching**), the order of the math can change, and the rounding with it. Very rarely, this flips which token is on top, and the rest of the answer changes from there. That is why paid APIs **rarely promise exact determinism** (exactly the same output every time).
- **For tests, compare meaning or structure, not exact strings.** Example: instead of checking the SQL text letter by letter, run it and check that the result is right, or check that a JSON answer has the right fields.

#### 6. You must run an LLM over 10 million documents through a paid API. How do you estimate the cost before you start?

1. Take a **random sample**, e.g. **1,000 documents**, covering **all languages and sizes**. Random, so it looks like the whole set. All languages, because other languages cost more tokens.
2. **Tokenize** the sample with **the model's own tokenizer** (each model cuts text differently) to get the **average input tokens** per document. Add the tokens of the **prompt template** (your fixed instructions, sent with every document).
3. Estimate the **output tokens** per document (the length of the model's answer) by actually **running the sample** through the model.
4. Compute the cost:

   ```
   Cost ≈ 10M × (input tokens × input price + output tokens × output price)
   ```

   - **10M** = 10 million documents.
   - **input tokens** = average tokens you send per document (document + prompt).
   - **output tokens** = average tokens the model writes back per document.
   - **input price** / **output price** = what the API charges per token. Prices are usually listed per million tokens.

   **Example** with made-up but realistic numbers: 1,000 input tokens and 200 output tokens per document; $0.50 per million input tokens and $2.00 per million output tokens.
   - Input: 10M × 1,000 = 10 billion tokens = 10,000 million × $0.50 = **$5,000**.
   - Output: 10M × 200 = 2 billion tokens = 2,000 million × $2.00 = **$4,000**.
   - Total ≈ **$9,000**.

   Note: **output tokens are usually several times more expensive** than input tokens (here 4 times), because the model writes them one by one. So 200 output tokens cost almost as much as 1,000 input tokens.
5. **Add a margin for retries** (some requests fail and must be sent again), e.g. +10%. Then **look for savings**:
   - **Prompt caching**: the API remembers the part of the prompt that is the same every time (your instructions) and charges less for it.
   - **Batch APIs**: you send all the work at once and accept waiting hours instead of seconds; this is **often about 50% cheaper**.
   - **Filter documents that don't need the LLM**: e.g. empty or duplicate documents, or ones a simple rule can handle.
   - **A smaller model**: cheaper per token, often good enough for simple tasks. Test its quality on the sample first.

---

<!-- nav:start (written by scripts/build_roadmap.py, do not edit by hand) -->
**Previous:** [000 · Setup and first LLM call](000-setup-and-first-llm-call.md) · **Next:** [002 · Serve the model as an API](002-serve-the-model-as-an-api.md) · [Phase 00: Talk to a model](README.md) · [Roadmap](../../ROADMAP.md)

**Next milestone:** *Your first model predicts which orders will arrive late.* (The first model, end to end, in 21 iterations)
<!-- nav:end -->
