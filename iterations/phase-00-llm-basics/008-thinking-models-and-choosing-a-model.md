# 008 · Thinking models and choosing a model

`AI` · `Lab` · [Phase 00: Talk to a model](README.md) · 30 minutes

**Goal:** switch Qwen3's thinking on and off, and measure on 16 questions what it costs in time and tokens and what it buys in right answers. Compare with a model five times smaller, and write down how Orbit chooses a model for a task.

**You will learn:** what a thinking (reasoning) model is and why writing out its reasoning helps it, what test-time compute means, how thinking changes the wait and the bill, what benchmarks are and why they are not enough, and the checklist for choosing a model: quality, speed, cost, context window, license, privacy and hardware.

**Words you need first:**

- **LLM** (large language model): a program that learned from a huge amount of text to guess what comes next. We run **Qwen3-8B** on our own server.
- **Token:** a small piece of text (a word, part of a word, a digit) that the model reads and writes as one unit. The model writes its answer one token at a time.
- **Parameters** (also called **weights**): the learned numbers inside a model. Qwen3-8B has about 8 billion of them.
- **TPOT** (time per output token): the time the model needs to write one more token. We measured about 56 ms on our server in 'Serve the model as an API'.
- **Sampling:** picking each next token at random, weighted by how likely the model finds it, with settings such as the **temperature** (from 'Tokens and generation').

> **From Sam, finance:** A vendor told us that "thinking" models give much better answers. I also read that they write long hidden notes before they answer, and that we pay for every word of those notes, and wait for them. Before anyone switches it on for the assistant, find out what thinking costs us and what it buys. And write down how we choose a model at all, so that the next choice is made with numbers and not with a sales pitch.

## How to use this page

Everything for this iteration is on this one page. Work from top to bottom, and do not look at the answers before you have answered.

| Step | What you do | Time |
|---|---|---|
| [Quiz before](#quiz-before) | Answer 10 review questions about earlier iterations, then check them | 5 min |
| [Theory](#theory) | Read the ideas behind this iteration | 5 min |
| [Practice](#practice) | Ask with thinking on and off, read the results, choose | 10 min |
| [Quiz after](#quiz-after) | Answer 10 questions about what you did, then check them | 5 min |
| [Interview questions](#interview-questions) | Answer two out loud, then compare with the model answers | 5 min |
| [Finish](#finish) | Write down your scores and what you measured, and save your work | 2 min |
| [Answers](#answers) | All the answers, at the end of the page | |

## Quiz before

These questions come back to what earlier iterations taught, because this iteration builds on it: the memory and speed of a model, sampling, the speed of a server, the context window, open weights and chain of thought. Write your answer on the **Your answer** line under each question, or run `uv run python scripts/quiz.py 008` to answer by clicking. Answer all 10 first, and only then check them in [Answers: quiz before](#answers-quiz-before) at the end of this page. Each question says in which iteration it was taught.

A few words used below: an **LLM** (large language model) is a program that learned from lots of text to guess what comes next. A **token** is a small piece of text that the model reads and writes as one unit. A model's **parameters** (or **weights**) are the numbers it learned. A **GPU** (graphics card) is the chip that runs the model.

**1.** *(review: 'Setup and first LLM call')* A model has 1.7 billion parameters, stored in fp16 (2 bytes per number). About how much GPU memory do its weights need?

- A. About 0.85 GB
- B. About 1.7 GB
- C. About 2.4 GB
- D. About 3.4 GB

**Your answer:**

**2.** *(review: 'Setup and first LLM call')* To write each token, the GPU reads all the weights once. A V100 reads about 900 GB per second from its memory. For a model whose weights take 3.4 GB, what is the best possible speed for one request?

- A. About 26 tokens per second
- B. About 265 tokens per second
- C. About 900 tokens per second
- D. About 3,060 tokens per second

**Your answer:**

**3.** *(review: 'Tokens and generation')* What is **greedy decoding**?

- A. Picking each next token at random, with the temperature set high
- B. Writing as many tokens as the limit allows
- C. Reading the whole prompt at once
- D. Always picking the single most likely next token, so the same prompt always gives the same answer

**Your answer:**

**4.** *(review: 'Tokens and generation')* The **temperature** is a setting of sampling (picking each next token at random, weighted by its chance). What does a temperature below 1, such as 0.6, do?

- A. It makes the model write shorter answers
- B. It changes which token is the model's favorite
- C. It makes the likely tokens even more likely, so the text is less random
- D. It lets the model use more of its parameters

**Your answer:**

**5.** *(review: 'Serve the model as an API')* On our server the model writes one token about every 56 ms (the **TPOT**, time per output token). It writes 1,000 tokens before the first word that the person sees. About how long does the person wait?

- A. About 56 seconds
- B. About 560 seconds
- C. About 5,600 seconds
- D. About 56,000 seconds

**Your answer:**

**6.** *(review: 'Serve the model as an API')* Before measuring speed, our script sent one tiny **warm-up** request. Why?

- A. To check that the network cable is plugged in
- B. The first request after a start is slower, because the GPU does one-time work then (a cold start); without a warm-up, the first measured answer would look slower than it is
- C. To load the model from the disk
- D. To fill the queue, so that the measurement includes waiting

**Your answer:**

**7.** *(review: 'Messages, roles and the context window')* The **context window** of Qwen3-8B is 40,960 tokens. A request allows an answer of up to 8,192 tokens (`max_tokens`). At most how long may the prompt be?

- A. 8,192 tokens
- B. 16,384 tokens
- C. 32,768 tokens
- D. 40,960 tokens

**Your answer:**

**8.** *(review: 'How a language model works')* Qwen3-8B has **open weights**: anyone can download its parameters. What does that give Orbit, compared with a closed model used through its maker's service?

- A. The model runs on our own servers, so customer data never leaves them, and the version never changes under us
- B. The model is always better than any closed model
- C. Running it costs nothing at all
- D. The training data and the training code come with it

**Your answer:**

**9.** *(review: 'Prompting techniques')* **Chain of thought** means asking the model to write its reasoning step by step before the final answer. Why does it help with a calculation of several steps?

- A. The model reads the question more slowly
- B. It switches on a calculator inside the model
- C. It makes the model's parameters bigger for this request
- D. Each token gets about the same amount of calculation, one pass through the model; written steps give the problem more passes, and later tokens can read the results already written down

**Your answer:**

**10.** *(review: 'Prompting techniques')* On an exam of 20 questions, prompt X got 14 right and prompt Y got 13. What should you conclude?

- A. X is clearly better, by 7%
- B. Y is broken
- C. Not much: one question is 5 percentage points, and a single question of difference can be luck
- D. Both prompts are as good as guessing

**Your answer:**

**Done?** Check yourself in [Answers: quiz before](#answers-quiz-before), then come back and read the theory.

## Theory

What a thinking model does, what it costs and buys, and how to choose a model for a task. Every new word is explained the first time it appears.

**Quick reminder.** An **LLM** (large language model) writes its answer one **token** (a small piece of text) at a time. For every token it does one full pass through all its **parameters** (the 8 billion learned numbers of Qwen3-8B). On our server one token takes about 56 ms, which is the **TPOT** (time per output token) from 'Serve the model as an API'. Our model server always switches thinking off. This iteration switches it on.

### 1. Thinking before answering

Ask a person "what is 12 + 30?" and they answer at once. Ask "a warehouse holds 1000 parcels, and every hour robots ship 12% of what is left, rounded down; how many are left after 3 hours?" and they reach for paper: 1000, then 880, then 775, then 682. The paper holds the steps in between, so that the head only has to do one small step at a time.

A language model has the same problem, in a stricter form, as 'Prompting techniques' showed. Each token comes out of one pass through the model, and one pass can only do a fixed amount of calculation. A sum with three rounding steps does not fit into the one pass that writes the first digit of the answer. But every token the model writes becomes part of what it reads for the next one. So if the model first writes "1000 × 12% = 120, 1000 − 120 = 880", those numbers are on its "paper", and each later token needs only one small step.

There are two ways to get a model to write its steps first:

- **Asking for it in the prompt.** "Think step by step" makes many models write their steps before the answer. This is **chain of thought**, which 'Prompting techniques' scored on Leo's refund cases.
- **Training for it.** The model gets many problems whose answers a program can check, such as sums and code with tests. It is rewarded when its final answer is right, whatever it wrote before. This training by reward is **reinforcement learning** (it came up in 'How a language model works', as one of Qwen3's training stages). Over many rounds, the model learns that writing, checking and correcting its own steps pays off. OpenAI's o1 (2024) and DeepSeek-R1 (2025) made this popular.

A model trained the second way is a **reasoning model** (also called a **thinking model**). Before its final answer it writes out its reasoning on its own, without being asked: it splits the problem, tries a way, checks the result, and goes back when something does not fit. The tokens of this reasoning are the **thinking tokens**. Compared with chain of thought in the prompt, the thinking is longer, it checks itself more, and the app usually hides it from the person.

**Qwen3 does both in one model.** It is a **hybrid** model: thinking can be switched on or off for each request. When it thinks, it writes its reasoning between two special tokens, `<think>` and `</think>`, and then the answer. A chat app shows the person only what comes after `</think>`. The switch is a setting of the **chat template** (the model's exact chat format, which turns the messages into the text that the model reads). Here is the real prompt for "What is 12 + 30?" in both modes:

```
enable_thinking=True:   <|im_start|>user\nWhat is 12 + 30?<|im_end|>\n<|im_start|>assistant\n
enable_thinking=False:  <|im_start|>user\nWhat is 12 + 30?<|im_end|>\n<|im_start|>assistant\n<think>\n\n</think>\n\n
```

(`\n` stands for a new line.) Switching thinking off does not change the model at all. The template writes an empty thinking block for the model, so that it goes straight to the answer. Qwen3 also has a **soft switch**: with thinking on, writing `/no_think` or `/think` in a message changes the mode for that turn.

The makers of Qwen3 give different sampling settings for each mode (in the model's description, its **model card**): temperature 0.6, top-p 0.95 and top-k 20 with thinking, and 0.7, 0.8 and 20 without. They warn against **greedy decoding** (always taking the most likely token) with thinking on: the reasoning can then fall into a loop and repeat itself forever.

How other tools expose the switch: an **inference engine** such as vLLM (a program built to run models fast, which replaces our server later) takes it per request as `"chat_template_kwargs": {"enable_thinking": false}`. Paid services usually hide the thinking and offer a setting for how much to think, for example a reasoning "effort" of low, medium or high.

### 2. Test-time compute

There are two moments when you can spend computing power on a better answer:

- **At training time:** make the model bigger, or train it on more text. This is paid once, before anyone asks anything.
- **At test time** (the moment the model answers a question; "test" here means "use", as opposed to training): let the same model work longer on each question. This is called **test-time compute** (or **inference-time compute**; **inference** means running a trained model to get an answer).

A school picture: a student can study more before the exam (training), or take more time over each exam question (test time). Thinking tokens are the most common form of test-time compute. Two others are often asked about in interviews:

- **Self-consistency:** ask the same question several times with sampling, and take the answer that comes up most often (a vote).
- **Best-of-N:** write N answers and let a checker pick the best one, for example a program that runs the code's tests.

Test-time compute is paid on every request, not once. A 2024 study by Snell and others found that on problems a smaller model can already solve now and then, spending more test-time compute in a smart way let it beat a model 14 times larger that used the same total amount of calculation. On problems far beyond the model, thinking longer did not help much.

### 3. What thinking costs

Every thinking token is a token: it takes one TPOT to write, and it is paid for. Four costs follow.

**Waiting.** The person sees nothing of the answer until the thinking is over. If the thinking has T tokens, the extra wait before the first word of the answer is about

```
extra wait ≈ T × TPOT
```

Read it as: the number of thinking tokens times the time for one token. Example with our numbers: in the practice, the delivery-date question made Qwen3-8B think for 790 tokens. While thinking, it wrote one token about every 67 ms (a little slower than the 56 ms of 'Serve the model as an API', because the text it reads grows with every thinking token). So 790 × 0.067 ≈ 53 seconds, and the measured wait was 53.6 s. Without thinking, the whole answer to the same question took 14.7 s. Streaming (sending the answer piece by piece) does not help here, because the thinking is usually hidden. The **TTFT** (time to first token) that the person feels becomes the time to the first token *after* `</think>`.

**Money.** Model services charge **per token**, usually per million tokens, and output tokens cost more than input tokens. Thinking tokens are billed as output tokens, even when you never see them. The cost of one answer:

```
cost of one answer = input tokens × input price + (thinking tokens + answer tokens) × output price
```

On our own server we pay for the graphics card by the hour, whether it works or not, so the cost per token is the card's price per hour divided by the tokens it writes per hour. Example, with a made-up price of 2 dollars per card-hour (a price we chose for the sum, not a real offer) and the speed we measured in the full lab, 15.1 tokens per second: one hour gives 15.1 × 3,600 ≈ 54,400 tokens, so one token costs 2 ÷ 54,400 ≈ 0.000037 dollars, about 37 dollars per million tokens. Our hard questions took 2,410 tokens on average with thinking (thinking and answer) and 260 without: about 2,410 × 0.000037 ≈ 0.09 dollars against 260 × 0.000037 ≈ 0.01 dollars per answer, nine times more.

**Room.** Thinking tokens fill the **context window** (the most tokens a model can handle at once, prompt and reply together; 40,960 for Qwen3-8B), and the card's memory, which holds notes about every token (the KV cache from 'Tokens and generation'). A long thinking leaves less room for the conversation and for other users.

**Unpredictable length.** The model decides how long to think. In our lab, the warehouse question of part 1 took 1,758 thinking tokens in one run and 3,438 in another, and the slowest hard answer took 320 seconds, more than five minutes. So the slowest answers (the tail, the p95 from 'Serve the model as an API') get much worse than the average. A limit on the reply length (`max_tokens`) protects the wait, but a reply cut off in the middle of its thinking has no answer at all.

### 4. What thinking buys, and when to use it

Thinking pays off where the answer needs several steps that build on each other, and where a step can be checked: sums with several parts, dates, counting, logic puzzles, code, plans with many parts. It buys little where the answer is one step: a fact, a greeting, sorting a text into one of a few boxes, a short summary. There it only adds waiting and cost. Our lab puts numbers on both sides (Qwen3-8B, 16 questions, each asked 3 times each way, so 24 answers per row):

| Questions | Thinking | Right | Tokens per answer | Seconds per answer | Slowest |
|---|---|---|---|---|---|
| 8 easy | off | 24 of 24 | 45 | 2.9 | 3.8 |
| 8 easy | on | 24 of 24 | 357 | 23.0 | 38.1 |
| 8 hard | off | 17 of 24 | 260 | 17.3 | 25.3 |
| 8 hard | on | 21 of 24 | 2,410 | 160.6 | 320.0 |

On the easy questions, thinking bought nothing and made each answer about 8 times slower. On the hard ones, it turned 17 right answers into 21, and made each answer about 9 times slower and more expensive. Without thinking, the model failed on counting letters, on a date across the end of February and on a clock across midnight: the questions where one early slip spoils everything after it.

**Thinking has habits.** Two of the three "wrong" answers with thinking were right: the model wrote 47, but as `\boxed{47}` (the style of the maths competitions it was trained on), and not on the line `Answer: 47` that we asked for. Our checker, like any program that reads the answer, did not find it. A thinking model follows the format of its training strongly, so check the format with code, and say it again at the end of the prompt.

**Rules of thumb for a product:**

- **Thinking off** for chat, short answers, sorting texts into categories, pulling fields out of a text, and anything a person waits for while typing.
- **Thinking on** for multi-step calculations, planning, code, and work that runs in the background, where nobody waits for each answer.
- **Route** when the traffic is mixed: a cheap first step (a rule, or a small model) decides whether a question is easy or hard, and only the hard ones go to the thinking mode. The agents phase comes back to this in 'Think first or act first?'.
- **Limit** the thinking (`max_tokens`, or the service's effort setting), and measure the p95 of the wait, not only the average.
- **Check with numbers** on your own questions, every time. The next part says how.

### 5. Benchmarks, and why your own questions matter more

A **benchmark** is a fixed set of tasks with known right answers, scored the same way for every model, so that models can be compared. A few that appear in interviews and model cards:

| Benchmark | What it asks |
|---|---|
| MMLU | Multiple-choice questions on 57 school and university subjects |
| GSM8K | About 8,500 school-level word problems in maths, answered with a number |
| AIME | The problems of a hard American maths competition for school students |
| HumanEval, SWE-bench | Writing code: small functions checked by tests / real bug reports from open-source projects |
| LMArena | People ask two hidden models the same question and vote for the better answer |

A **leaderboard** is a ranking of models by such scores. Benchmarks are useful for a first shortlist, but three things limit them:

- **Contamination.** The questions and answers of public benchmarks are on the internet, and the internet is the models' training text. A model may have seen the answers, as a student who has seen the exam beforehand.
- **Saturation.** When the best models all score close to 100%, the benchmark no longer tells them apart, and a newer, harder one replaces it.
- **It is not your task.** A model that is best at competition maths may be worse at Orbit's support e-mails, in Orbit's style, with Orbit's rules.

The answer is an **eval set** (evaluation set): your own small benchmark, made of real tasks of your product, with the right answers or a way to score them. Our 16 questions are a tiny one. It is so small that one answer more or less changes the score a lot: with 8 hard questions asked 3 times, one answer is 1/24 ≈ 4 percentage points. So look at large differences, and do not trust small ones. Why ask each question 3 times? Because with sampling every reply is a new roll of the dice: the same question can be right one time and wrong the next. Several runs make the score depend less on luck. The evaluation phase builds a real eval set for the assistant.

### 6. Choosing a model

Choosing a model is a trade between quality, speed and cost, inside some hard limits. The checklist:

| Question | What to measure or read | Example: Qwen3-8B on our server |
|---|---|---|
| **Quality:** is it good enough for this task? | The score on your own eval set | The results of the practice |
| **Speed:** how long do people wait? | TTFT and TPOT, with and without thinking, at the p95 | About 66 ms per token in our lab (15.1 tokens per second); thinking adds seconds to minutes |
| **Cost:** what does a month cost? | Price per token × tokens per request × requests per month, or card-hours | One V100 card, all day |
| **Context window:** does the text fit? | The model card, and how long your prompts are | 40,960 tokens in total |
| **License:** may we use it like this? | The license file | Apache 2.0: free use, also commercial |
| **Privacy:** where does the data go? | Where the model runs, and the provider's terms | It runs on our own server, so customer data stays with us |
| **Hardware:** does it fit? | Parameters × bytes per number, plus room for the KV cache | 8.2 billion × 2 bytes ≈ 16 GB, on a 32 GB card |
| **Features:** does it do what we need? | Tool calling, exact output formats, languages | Thinking on and off, tools, over 100 languages (model card) |

Two words from the table, both met in 'How a language model works'. **Open weights** means that anyone can download the model's parameters and run it on their own hardware, as we do with Qwen3; **closed** models can only be used through their maker's service. And licenses differ: Apache 2.0 and MIT allow nearly everything, while some open models come with their own license and its own conditions; Meta's Llama 3 license, for example, says that a company whose products had more than 700 million users in a month must ask Meta for a license first. Read the license file before building on a model.

**Small or large?** A model with fewer parameters needs less memory, writes each token faster (the card reads fewer numbers per token, see 'Setup and first LLM call'), and costs less per token. But it knows less and makes more mistakes on hard tasks. Thinking changes the trade: a small model that thinks can sometimes match a large one that does not, at the price of many more tokens. The practice measures Qwen3-1.7B (1.7 billion parameters) against Qwen3-8B, both ways. One surprise there: on our server the small model wrote only about 1.5 times more tokens per second, not 4.8 times. The limit "bandwidth ÷ size" assumes that the card spends all its time reading weights, but our simple loop with Transformers also runs Python code and many small steps on the card for every token, and that part does not shrink with the model. An inference engine removes most of it, and then the size matters much more.

**The usual way to choose:**

1. Write down the hard limits first: privacy, license, budget, the longest acceptable wait, the hardware.
2. Build a small eval set from real tasks (even 20 to 50 to start).
3. Try the strongest model you are allowed to use, to see the best quality possible.
4. Try cheaper and faster options, smaller models or thinking off, until the quality drops below what the task needs. Keep the cheapest one that passes.
5. Write the choice down with its numbers, and run the eval set again when a new model comes out. Models change fast; the eval set stays.

### Key terms

| Term | Meaning |
|---|---|
| **Reasoning model / thinking model** | A model that writes out its reasoning as tokens before the final answer, and is trained to use it |
| **Thinking tokens** | The tokens of that reasoning; for Qwen3 they stand between &lt;think&gt; and &lt;/think&gt;. They take time and are billed like answer tokens |
| **Hybrid model** | A model whose thinking can be switched on or off for each request, such as Qwen3 |
| **Reinforcement learning** | Training by reward: the model is rewarded when its result is right, and learns what leads there |
| **Test-time compute** | Calculation spent at the moment the model answers (more tokens, several tries), instead of on a bigger model |
| **Self-consistency** | Asking the same question several times with sampling and taking the most frequent answer |
| **Best-of-N** | Writing N answers and letting a checker pick the best one |
| **Benchmark** | A fixed set of tasks with known answers, scored the same way for every model |
| **Leaderboard** | A ranking of models by their benchmark scores |
| **Contamination** | Benchmark questions that leaked into a model's training text, which makes its score look better than it is |
| **Eval set** | Your own small benchmark, built from the real tasks of your product |
| **Model card** | The description that comes with a model: its size, context window, settings, license and scores |
| **Model license** | The legal text that says what you may do with a model, for example Apache 2.0 |
| **Cost per token** | The price of one token; services charge per million input and output tokens |
| **Routing** | Sending each request to the model or mode that fits it, for example only hard questions to thinking |

### Common mistakes

- Switching thinking on everywhere because it scores higher on hard problems. On easy ones it only adds waiting and cost.
- Forgetting that hidden thinking tokens are billed, and that they count against `max_tokens` and the context window.
- Setting `max_tokens` so low that the reply is cut off inside the thinking: then there is no answer at all.
- Using greedy decoding (temperature 0) with Qwen3's thinking: its makers warn that the reasoning can then repeat itself forever.
- Expecting a thinking model to keep your answer format. Ours sometimes wrote `\boxed{47}` instead of the line `Answer: 47` that the prompt asked for; check the format with code.
- Expecting a small model to think its way up to a large one. Our small model went round in circles on the date question until the token limit cut it off.
- Reporting only the average wait. Thinking length varies a lot from question to question, so look at the slowest answers too.
- Choosing a model by its leaderboard place, without your own eval set.
- Reading a difference of one or two answers on a small eval set as a real difference.
- Forgetting the license and the privacy question until after the model is built into the product.

### Read more

- Qwen team, [*Qwen3 Technical Report*](https://arxiv.org/abs/2505.09388) (2025): how one model was trained to think and not to think. The model card on [Hugging Face](https://huggingface.co/Qwen/Qwen3-8B) has the switch and the recommended settings.
- Jason Wei and others, [*Chain-of-Thought Prompting Elicits Reasoning in Large Language Models*](https://arxiv.org/abs/2201.11903) (2022): the paper behind "think step by step".
- DeepSeek-AI, [*DeepSeek-R1: Incentivizing Reasoning Capability in LLMs via Reinforcement Learning*](https://arxiv.org/abs/2501.12948) (2025): how training by reward teaches a model to think.
- Charlie Snell and others, [*Scaling LLM Test-Time Compute Optimally can be More Effective than Scaling Model Parameters*](https://arxiv.org/abs/2408.03314) (2024).
- Qwen docs, [*vLLM: thinking and non-thinking modes*](https://qwen.readthedocs.io/en/latest/deployment/vllm.html): the switch per request, in an inference engine.
- OpenAI docs, [*Reasoning models*](https://platform.openai.com/docs/guides/reasoning): the effort setting, and why hidden thinking still costs.

## Practice

This lab runs the model directly, without the model server, so you need only **one terminal** (a text window where you type commands). Go to the project folder: `cd ~/orbit`. If the model server from an earlier iteration is still running, stop it with **Ctrl+C** in its terminal: both would want the memory of GPU 0.

### 1. Start the quick lab, and read the script while it runs (2 min)

```bash
CUDA_VISIBLE_DEVICES=0 uv run python labs/008-thinking-models-and-choosing-a-model/think_or_not.py --quick
```

- `CUDA_VISIBLE_DEVICES=0`: the script may only use graphics card 0.
- `uv run python ...`: run the script with the project's Python and its packages (**uv** is the tool that installs them, from 'Setup and first LLM call').
- `--quick`: ask only two of the 16 questions, one easy and one hard, once with thinking off and once on. It takes about two minutes.

While it runs, open [`labs/008-thinking-models-and-choosing-a-model/think_or_not.py`](../../labs/008-thinking-models-and-choosing-a-model/think_or_not.py) and read:

- The text at the top: what the script does, in four steps.
- `SETTINGS`: the sampling settings for each mode, as the makers of Qwen3 recommend them (temperature 0.6 with thinking, 0.7 without).
- `ask()`: the one line that switches thinking on or off, `enable_thinking=(thinking == "on")`, and how the reply is cut into thinking and answer at the token `</think>` (`split_thinking()`).
- `ClockAtEndOfThinking`: a small rule that `generate()` (the function that writes the reply) calls after every token. It stops nothing; it only notes the moment when `</think>` appears, which is when the person would start to see the answer.

The questions are in [`questions.py`](../../labs/008-thinking-models-and-choosing-a-model/questions.py), each with its right answer, which a few lines of Python checked.

### 2. Read the result (2 min)

What we saw (your times may differ a little; the token counts should be the same, because the random picks start from a fixed **seed**, the starting number of the random number generator):

```
Model card of Qwen3-8B: parameters_billions = 8.19, gpu_memory_gib = 15.3, context_tokens = 40960, license = Apache License

question       thinking right? think tok answer tok to answer   total
e3-ride        off      yes            0         50      0.0s    3.4s
e3-ride        on       yes          290         34     19.7s   22.0s
h3-date        off      NO             0        217      0.0s   14.7s
h3-date        on       yes          790        114     53.6s   61.3s
```

(It then prints the same numbers summed up by group, and the speed: 14.7 tokens per second.)

The columns: `think tok` is the number of thinking tokens, `answer tok` the tokens of the answer after `</think>`, `to answer` the seconds until the answer starts (when the thinking ends), and `total` the seconds for the whole reply.

- **The easy question** (a 4-minute wait plus an 11-minute ride): right both ways. With thinking, the model wrote 290 tokens of notes first, and the person would have waited 19.7 seconds instead of 0 for the first word of the answer.
- **The hard question** (an order on Friday 27 February 2026, 4 working days): wrong without thinking, right with it. Without thinking, the model answered "4 March": it counted Monday as 1 March. With thinking, it took 53.6 seconds before the answer started, but got 5 March.
- **The model card line**: 8.19 billion parameters, 15.3 GiB on the card, 40,960 tokens of context, Apache 2.0 license. These are the facts you check first when choosing a model (theory, part 6).

### 3. Look inside the thinking (2 min)

The script saved every reply in `labs/008-thinking-models-and-choosing-a-model/results-Qwen3-8B-quick.json` (**JSON** is a text format for data with names and values). Open it in the editor and find `"thinking_text"` for `h3-date`. The start of what we got:

```
Okay, let's see. The order is placed on Friday, February 27, 2026. Delivery takes 4 working days. [...]

First, I need to remember that February 2026 has 28 days because 2026 is not a leap year. [...]

So the first working day after the order is February 28, which is a Saturday? Wait, no. Wait, if February 27
is Friday, then February 28 is Saturday, March 1 is Sunday, March 2 is Monday, [...]
```

Notice the "Wait, no.": the model caught its own slip and went back. That checking is what training by reward taught it, and what the answer without thinking could not do: once it had written "Monday, 1 March", every later step built on the mistake.

### 4. Read the full lab (2 min)

The full lab asks all 16 questions, 3 times each way: 96 replies. On our server it took almost an hour and a half, so we ran it for you; the command reproduces it, if you want to start it at the end of a day:

```bash
CUDA_VISIBLE_DEVICES=0 uv run python labs/008-thinking-models-and-choosing-a-model/think_or_not.py
```

Its summary, the last lines it prints (every reply is in [`results-Qwen3-8B.json`](../../labs/008-thinking-models-and-choosing-a-model/results-Qwen3-8B.json)):

```
group thinking   right think tok answer tok to answer   total  slowest
easy  off       24/24          0         45      0.0s    2.9s     3.8s
easy  on        24/24        307         50     19.8s   23.0s    38.1s
hard  off       17/24          0        260      0.0s   17.3s    25.3s
hard  on        21/24       2125        286    141.4s  160.6s   320.0s

Speed: 73714 tokens in 4890 s = 15.1 tokens/s
```

- **Easy questions:** 24 of 24 both ways. Thinking cost 307 extra tokens and 20 seconds per answer, and bought nothing.
- **Hard questions:** thinking raised the right answers from 17 to 21 of 24. The price: 2,125 thinking tokens and 141 seconds of silence per answer on average, and 320 seconds for the slowest one.
- **The misses with thinking:** search the file for `"right": false`. One is a real mistake (the midnight question: the model forgot that the clock starts again at 00:00 and answered 1,556 minutes). The other two have the right number 47, written as `\boxed{47}` instead of on the `Answer:` line. A program cannot use an answer it cannot find.

### 5. A model five times smaller (1 min)

We ran the same lab with Qwen3-1.7B, a smaller model of the same family under the same license (download it once with `uv run hf download Qwen/Qwen3-1.7B --local-dir ~/models/Qwen3-1.7B`, 3.8 GB, then add `--model ~/models/Qwen3-1.7B` to the command above):

```
Model card of Qwen3-1.7B: parameters_billions = 1.72, gpu_memory_gib = 3.2, context_tokens = 40960, license = Apache License
[...]
group thinking   right think tok answer tok to answer   total  slowest
easy  off       24/24          0         27      0.0s    1.2s     2.7s
easy  on        24/24        295         16     13.4s   14.2s    28.1s
hard  off       14/24          0        203      0.0s    9.2s    15.2s
hard  on        14/24       3043        152    137.9s  144.8s   371.4s

Speed: 89684 tokens in 4066 s = 22.1 tokens/s
```

All replies are in [`results-Qwen3-1.7B.json`](../../labs/008-thinking-models-and-choosing-a-model/results-Qwen3-1.7B.json). Next to Qwen3-8B:

- **Memory:** 3.2 GiB instead of 15.3, about five times less. Same context window (40,960 tokens), same Apache 2.0 license.
- **Speed:** 22.1 tokens per second against 15.1, only about 1.5 times faster, although it reads 4.8 times fewer numbers per token. Our simple loop spends much of each token's time on work around the model (Python code and many small steps on the card, as 'Serve the model as an API' found), and that work does not shrink with the model.
- **Easy questions:** right every time, in 1.2 seconds per answer instead of 2.9. For easy work, the small model is enough.
- **Hard questions without thinking:** 14 of 24, against 17 for the large model.
- **Hard questions with thinking:** still 14 of 24 by our checker. Four more replies had the right number in `\boxed{}`, so 18 of 24 numbers were right. And 3 replies never finished: on the delivery date, the model began to doubt that 27 February 2026 is a Friday, went round in circles, and hit the limit of 8,192 tokens after more than 6 minutes, with no answer at all.
- **Small with thinking against large without:** about as many right numbers (18 against 17), but 144.8 seconds per answer against 17.3, and many answers that a program cannot read. On our questions, the large model without thinking wins.

### 6. Choose (1 min)

Sam wants a written choice. Decide, for each of these three Orbit tasks, which model and which mode you would use, from the numbers above. Write your choice on the line under each task, then compare with [Answers: practice](#answers-practice).

1. The assistant answers customers' chat messages ("Where is my order?", "How do I change my address?"). People wait while it writes.

   **Your choice:**

2. Every night, a job works out the refund for about 2,000 support tickets from Orbit's refund rules (dates, discounts, fees). Nobody waits for a single answer, but the money must be right.

   **Your choice:**

3. A search box suggests how to finish what a shopper is typing, after every key they press.

   **Your choice:**

### What you built

- A lab, [`labs/008-thinking-models-and-choosing-a-model/`](../../labs/008-thinking-models-and-choosing-a-model/): 16 questions with checked answers, and a script that asks them with thinking on and off and measures right answers, tokens and seconds, for any model of the Qwen3 family
- Tests for the parts that read the replies, which need no graphics card (`uv run pytest tests/test_lab_008_thinking.py`)
- The first measured answer to "thinking or not?", and a checklist for choosing a model

**For the assistant:** the model server keeps thinking off, because chat answers must come fast and our easy questions gained nothing from it. Thinking becomes a tool for hard, multi-step work that nobody waits for, and 'Think first or act first?' in the agents phase comes back to it.

## Quiz after

These questions are about what you ran and saw. Write your answer on the **Your answer** line under each question. Answer all 10 first, and only then check them in [Answers: quiz after](#answers-quiz-after) at the end of this page.

Reminder: **thinking** means that the model writes out its reasoning (the **thinking tokens**, between `<think>` and `</think>`) before the answer that the person sees. A **token** is a small piece of text that the model writes as one unit.

**1.** In the script, thinking is switched on or off with `enable_thinking` in the chat template (the model's exact chat format). What does `enable_thinking=False` do?

- A. It loads a different, smaller model without the thinking part
- B. The template writes an empty `<think></think>` block at the start of the reply, so the same model goes straight to the answer
- C. It deletes the thinking from the reply after the model has written it
- D. It sets the temperature to 0

**Your answer:**

**2.** On the 8 easy questions, Qwen3-8B got 24 of 24 right with thinking off (2.9 s per answer) and 24 of 24 with thinking on (23.0 s per answer). What follows?

- A. Thinking made the easy answers more reliable
- B. For one-step questions thinking bought nothing, and each answer took about 8 times as long
- C. The model thinks less on easy questions, so thinking is free there
- D. The easy questions were too hard for the model

**Your answer:**

**3.** On the 8 hard questions (24 replies each way): thinking off got 17 right in 17.3 s per answer; thinking on got 21 right in 160.6 s per answer. What did thinking buy, and what did it cost?

- A. It bought nothing, and cost nothing
- B. All answers became right, at about twice the time
- C. Four more right answers out of 24, at about 9 times the time and tokens per answer
- D. Four more right answers, and it was faster too, because the model was more sure

**Your answer:**

**4.** For the delivery-date question with thinking, the table said `to answer 53.6s` and `total 61.3s`. What do those 53.6 seconds mean for a customer in a chat?

- A. They see nothing of the answer for 53.6 seconds, because the 790 hidden thinking tokens are written first
- B. The answer is streamed from the first second, and finishes after 53.6 seconds
- C. The model was loading for 53.6 seconds
- D. The answer took 53.6 seconds to travel over the network

**Your answer:**

**5.** Two of the replies marked wrong with thinking on (the "divisible by 3 or 5" question) contained `\boxed{47}`, and 47 is the right answer. Why were they counted as wrong, and what is the lesson?

- A. The model was wrong; 47 is not the answer
- B. The script only reads the line `Answer: <number>`, and the model wrote its answer in the style of the maths competitions it was trained on instead. A program cannot use an answer it cannot find: check the format with code
- C. `\boxed` means the model was unsure
- D. The reply was cut off by `max_tokens`

**Your answer:**

**6.** The script uses sampling (temperature 0.6, top-p 0.95) with thinking on, and not greedy decoding (always the most likely token). Why?

- A. The makers of Qwen3 warn that with greedy decoding the thinking can fall into a loop and repeat itself forever; and the fixed seed still makes each run repeatable
- B. Greedy decoding is not possible on a V100
- C. Sampling makes the model think faster
- D. Greedy decoding would switch thinking off

**Your answer:**

**7.** The lab asks every question 3 times in each mode. Why not once?

- A. To warm up the graphics card
- B. To use up the `max_tokens` limit
- C. Because the model learns from the first two times
- D. With sampling, the same question can be right one time and wrong the next (the midnight question without thinking was right only 1 time in 3), so more runs make the score depend less on luck

**Your answer:**

**8.** On the hard questions, Qwen3-1.7B (a model five times smaller) got 14 of 24 right without thinking and 14 of 24 with thinking (144.8 s per answer, and 3 replies cut off at the limit of 8,192 tokens with no answer). Qwen3-8B without thinking got 17 of 24 in 17.3 s. What follows for Orbit?

- A. The small model with thinking is the best choice, because it is smaller
- B. Thinking always rescues a small model
- C. Here the large model without thinking beat the small model with thinking: more answers that a program can use, in about an eighth of the time
- D. The small model is useless for every task

**Your answer:**

**9.** Qwen3-1.7B has 4.8 times fewer parameters than Qwen3-8B, but on our server it wrote 22.1 tokens per second against 15.1, only about 1.5 times faster. Why not 4.8 times faster?

- A. The small model writes longer tokens
- B. The V100 slows small models down on purpose
- C. The small model was thinking all the time
- D. In our simple loop with Transformers (the library that runs the model), much of each token's time goes to work around the model, Python code and many small steps on the card, which does not shrink with the model; only the reading of the weights gets 4.8 times shorter

**Your answer:**

**10.** From these results, what should Orbit's assistant use for customers' chat questions?

- A. Qwen3-8B with thinking off, and thinking only for hard, multi-step work that nobody waits for
- B. Qwen3-8B with thinking always on, because it is right more often
- C. The model at the top of a public leaderboard
- D. Thinking on, with `max_tokens` set to 50 to keep it fast

**Your answer:**

**Done?** Check yourself in [Answers: quiz after](#answers-quiz-after).

## Interview questions

After this iteration you can answer these. Pick two, say your answer out loud in under 2 minutes, then compare with the [model answers](#answers-interview-questions) at the end of this page.

A few words appear in almost every question:

- **LLM** (large language model): a program that learned from a huge amount of text to guess the next piece of text. Qwen3-8B, the model we run, is one.
- **Token:** a small piece of text that the model reads and writes. The model writes its answer one token at a time, and paid services charge per token.
- **Reasoning model** (or thinking model): a model that writes out its reasoning, as hidden **thinking tokens**, before the answer.

### AI engineering

**1. How do you choose a model for a product?**

*Think of the hard limits first (privacy, license, budget, hardware), then quality on your own questions, speed and cost.*

**2. What are reasoning models and test-time compute, and when would you use one?**

*Test-time compute = calculation spent at the moment the model answers, for example on thinking tokens, instead of on a bigger model.*

**3. What does switching on a reasoning model do to latency and cost?**

*Latency = how long a request waits. Think of the hidden tokens, the wait before the first visible word, the bill and the slowest answers.*

### Machine learning engineering

**4. A small model or a large one: how do you decide?**

*Think of memory, speed per token, price per token and quality on hard tasks, and how thinking changes the trade.*

### Platform

**5. Thinking helps on some of Orbit's questions and wastes time on others. How would you build it into the assistant?**

*Think of sending each question to the right mode (routing), limits, and how you would watch it.*

### From the question banks

The folder [questions/](../../questions/) holds three lists of interview questions, with an estimate of how often each one is asked: **AI** (AI engineering), **DE** (data engineering) and **ML** (machine learning engineering). The number is the question's number in its list. This iteration prepares you for the questions below. Ask yourself each one. The last column says where on this page the answer is.

| Bank | Question | Where the answer is |
|---|---|---|
| AI 81 · ML 226 | What are reasoning models and test-time compute, and when should you use them? | [Interview question 2](#answers-interview-questions), [Theory, part 1](#1-thinking-before-answering), [part 2](#2-test-time-compute) and [part 4](#4-what-thinking-buys-and-when-to-use-it) |
| AI 262 | How do reasoning models change latency and cost? | [Interview question 3](#answers-interview-questions), [Theory, part 3](#3-what-thinking-costs) and [Practice, step 4](#4-read-the-full-lab-2-min) |
| AI 360 | What criteria do you use to choose a model? | [Interview question 1](#answers-interview-questions) and [Theory, part 6](#6-choosing-a-model) |
| ML 235 | A small model or a large one: how do price and latency compare? | [Interview question 4](#answers-interview-questions), [Theory, part 6](#6-choosing-a-model) and [Practice, step 5](#5-a-model-five-times-smaller-1-min) |

## Finish

1. Add a row for this iteration to the [progress table](../README.md#progress), with your two quiz scores and the date, for example:

```
| 008 | [Thinking models and choosing a model](phase-00-llm-basics/008-thinking-models-and-choosing-a-model.md) | Lab | 6/10 | 9/10 | 2026-12-21 |
```

2. Add what you measured to the [scoreboard](../../docs/scoreboard.md). A row there always says what it was compared with; here, thinking on against thinking off, on the same hard questions:

```
| 8 | 008 · Thinking models and choosing a model | Right answers on 8 hard questions, asked 3 times (Qwen3-8B, one V100, Transformers) | 21/24 with thinking, 160.6 s per answer | 17/24 without thinking, 17.3 s per answer | `CUDA_VISIBLE_DEVICES=0 uv run python labs/008-thinking-models-and-choosing-a-model/think_or_not.py` |
```

(Use the next free number in the first column.)

3. Update the counts in the README (how many iterations you have finished, how ready you are for each interview, how far the next milestone is):

```bash
uv run python scripts/build_roadmap.py
```

4. Save a snapshot of your work in git (the project's history) and upload it:

```bash
git add -A
git commit -m "Iteration 008: thinking models and choosing a model"
git push
```

## Answers

Open each part only after you have answered its questions.

### Answers: quiz before

**1. D.** Taught in 'Setup and first LLM call': memory for the weights = number of parameters × bytes per parameter. Here 1.7 billion × 2 bytes = 3.4 billion bytes, about 3.4 GB. Our measurement agrees: the script reported 3.2 GiB for Qwen3-1.7B on the card, which is 3.4 GB in the other unit (1 GiB = 1.07 GB).
*Why not the others:* A: 0.85 GB would be half a byte per number (int4 is 0.5 bytes). B: 1.7 GB would be 1 byte per number, as in int8. C: 2.4 GB matches no number format.

**2. B.** Taught in 'Setup and first LLM call': best possible tokens per second ≈ memory bandwidth ÷ model size in bytes = 900 ÷ 3.4 ≈ 265. The card must read every weight once per token, so a model five times smaller can, at best, write about five times faster. (Practice step 5 shows how far our simple code is from that limit.)
*Why not the others:* A: 26 would mean dividing by 34 GB, ten times the size. C: 900 is the bandwidth in GB per second, not tokens. D: 3,060 is 900 × 3.4; the size must be divided into the bandwidth, not multiplied.

**3. D.** Taught in 'Tokens and generation': greedy decoding (`do_sample=False`) rolls no dice and always takes the token with the highest chance, so the same text always gives the same reply. It suits tasks with one right answer. This page uses it as a warning: the makers of Qwen3 advise against greedy decoding when the model thinks.
*Why not the others:* A: that is sampling with a high temperature, the opposite. B: the length is set by `max_new_tokens`, not by the way of picking. C: reading the whole prompt at once is the prefill.

**4. C.** Taught in 'Tokens and generation': all logits (the model's raw scores) are divided by the temperature before softmax turns them into chances. Dividing by 0.6 makes the gaps between scores bigger, so the favorite gets even more likely and the text becomes less random. Qwen3's makers recommend 0.6 with thinking and 0.7 without.
*Why not the others:* A: temperature changes the chances, not the length. B: dividing all scores by the same number never changes their order, so the favorite stays the favorite. D: every token always uses all the parameters.

**5. A.** Taught in 'Serve the model as an API': the time to write N tokens is about N × TPOT. 1,000 × 0.056 s = 56 seconds. That is exactly the cost of hidden thinking: the person waits for every thinking token before the first visible word.
*Why not the others:* B: 560 s is ten times too much, a slip with the decimal point when turning milliseconds (thousandths of a second) into seconds. C: 5,600 s would be 5.6 s per token, a hundred times our TPOT. D: 56,000 s would mean multiplying 1,000 by 56 without turning milliseconds into seconds at all.

**6. B.** Taught in 'Serve the model as an API': the first request after a start does one-time work (the GPU loads and prepares its small programs, the kernels), so it is slower. This is the cold start. Our lab script sends a 4-token warm-up first, so that the first real question is not timed with that extra work.
*Why not the others:* A: on one computer no network is involved. C: the model is loaded before the warm-up. D: the lab asks one question at a time; there is no queue.

**7. C.** Taught in 'Messages, roles and the context window': prompt budget = context window − max_tokens = 40,960 − 8,192 = 32,768 tokens. The reply is written into the same row of tokens as the prompt, so room must be kept for it. Our lab allows replies of up to 8,192 tokens, because thinking can be long.
*Why not the others:* A: 8,192 is the room for the answer, not the prompt. B: 16,384 is twice 8,192 and has no meaning here. D: 40,960 would leave no room for the answer.

**8. A.** Taught in 'How a language model works': with open weights, the model files sit on our own server (16.4 GB in `~/models/Qwen3-8B`), so customer data never leaves Orbit, and the version only changes when we decide. Both points are on the checklist for choosing a model on this page.
*Why not the others:* B: closed models are usually a step ahead in quality. C: we pay for graphics cards, power and the people who run them. D: open weights are only the finished numbers; the training data and code are usually not published.

**9. D.** Taught in 'Prompting techniques': the model does about the same amount of calculation for every token, one pass through all its layers. If the answer is the first token, all the work must fit into one pass. Written steps give the problem many passes, and each later token can read the results already on the "paper". A thinking model does the same on its own, at greater length.
*Why not the others:* A: the model reads the whole prompt at once either way. B: there is no calculator inside; it is the same model writing more text. C: the parameters never change while the model answers.

**10. C.** Taught in 'Prompting techniques': with 20 questions, one question is 1 ÷ 20 = 5 percentage points, and 14 against 13 is a single question, which can be luck. Only big gaps mean something on a small exam. Our lab has the same problem: one answer out of 24 is about 4 points.
*Why not the others:* A: one question is not "clearly" anything. B: 13 of 20 is far from broken. D: guessing between two labels would score about 10 of 20; both are above it.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress).

Now go back up and read the [theory](#theory).

### Answers: quiz after

**1. B.** Switching thinking off changes only the prompt, not the model. The chat template ends the prompt with `<think>\n\n</think>\n\n`, an empty thinking block, and the model, which learned that the answer comes after `</think>`, starts the answer at once. That is why Qwen3 is called a hybrid model: one set of weights, two modes.
*Why not the others:* A: the same weights are loaded both ways; we loaded Qwen3-8B once and used it for both modes. C: with `False` no thinking is written at all; our replies with thinking off have 0 thinking tokens. D: the temperature is a separate setting (0.7 with thinking off, in our script).

**2. B.** Both modes got every easy answer right, so thinking could not add anything; it only added about 307 thinking tokens and 20 seconds per answer (2.9 s against 23.0 s, about 8 times). A one-step question fits into the passes of the answer itself.
*Why not the others:* A: both were already 24 of 24. C: it thought less than on hard questions (307 tokens against 2,125), but 307 tokens still took about 20 seconds. D: the model got all of them right.

**3. C.** 17 right became 21 right, four more out of 24. The cost: 2,410 tokens per answer against 260, and 160.6 seconds against 17.3, both about 9 times more. Whether that is worth it depends on the task: for a refund that must be right and that nobody waits for, yes; for a chat answer, no.
*Why not the others:* A: four answers out of 24 is a real gain on these questions, and the cost is large. B: three replies were still marked wrong. D: writing 9 times more tokens cannot be faster.

**4. A.** "To answer" is the moment the model wrote `</think>`. Until then, the reply is thinking, which a chat app hides. So the customer looks at an empty bubble for 53.6 seconds (790 thinking tokens × about 67 ms each) before the first word, and the rest of the answer follows in another 7.7 seconds. Streaming cannot help, because the hidden part comes first.
*Why not the others:* B: the answer only starts after the thinking. C: the model was loaded once, before all the questions. D: the lab runs on one computer, with no network.

**5. B.** The script looks for the line `Answer: <number>`, as the prompt asked. The model wrote the right number, but as `\boxed{47}`, the format of the maths problems it was trained on with reinforcement learning. For a program that reads the answer, a missing answer is as bad as a wrong one. The lesson: check the format with code, repeat the format instruction at the end of the prompt, and count format failures separately from wrong answers when you read the results.
*Why not the others:* A: 33 + 20 − 6 = 47 is right. C: `\boxed` is a habit of style, not a sign of doubt. D: those replies were not cut off; the model finished them.

**6. A.** The Qwen3 model card says: for thinking use temperature 0.6, top-p 0.95, top-k 20, and do not use greedy decoding, because it can lead to endless repetition. Sampling still gives the same reply for the same seed on the same machine, which is why the token counts of your quick run match ours.
*Why not the others:* B: greedy decoding works on any card; our server uses it when a request sets temperature 0. C: the speed per token is the same. D: thinking is switched by `enable_thinking`, not by the way of picking tokens.

**7. D.** With sampling, every reply is a new roll of the dice. The midnight question without thinking was right in 1 of 3 runs, the date question in 0 of 3 runs. One run per question would make the score swing with luck; three runs make it steadier, and a real eval set uses even more questions.
*Why not the others:* A: the warm-up is a separate, tiny request. B: `max_tokens` is a limit per reply, not something to use up. C: the model does not learn while it answers; its weights stay the same.

**8. C.** The large model without thinking got 17 of 24 right in 17.3 seconds per answer. The small model with thinking reached 18 right numbers only if you also read the `\boxed{}` ones, which our program could not use; by the checker it had 14, it took 144.8 seconds per answer, and three replies ran into the limit with no answer at all. Smaller is not cheaper if it needs 8 times longer per answer.
*Why not the others:* A: smaller in memory, but slower per answer and less often usable. B: on the date question, thinking made the small model worse: it looped until it was cut off. D: on the easy questions it was right every time, and faster than the large model (1.2 s against 2.9 s).

**9. D.** The limit from 'Setup and first LLM call', bandwidth ÷ size, assumes that the card spends all its time reading weights. Our Transformers loop also runs Python code and launches many small steps on the card for every token, and that part costs about the same for a small and a large model. So the small model saves only the reading part. An inference engine removes most of the extra work, and then size matters much more: that is one reason why the course moves to one later.
*Why not the others:* A: both models use the same tokenizer, so the tokens are the same. B: the card does not treat models differently. C: the speed was measured over all replies, with and without thinking, and the tokens per second do not depend on whether a token is thinking or answer.

**10. A.** Chat questions are mostly one-step questions, and a person waits for each answer. Our easy questions were all right without thinking in about 3 seconds, and took about 23 seconds with it. Thinking pays off for multi-step work in the background, such as computing refunds overnight, where the money must be right and nobody waits.
*Why not the others:* B: on easy questions it is right as often, and 8 times slower. C: a leaderboard does not measure Orbit's tasks, and its questions may have leaked into training. D: a 50-token limit would cut the reply off inside the thinking, with no answer at all.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress) next to your quiz-before score.

Next: the [interview questions](#interview-questions).

### Answers: interview questions

Read these only after you have answered out loud. The words in **bold** are the proper technical terms: use them in a real interview. The plain explanation next to each one is for you, so you understand what you are saying.

#### 1. How do you choose a model for a product?

Start from the task and its limits, not from the leaderboard:

1. **Hard limits first.** **Privacy** (may this data leave our servers? If not, only **open-weights** models that we run ourselves), the **license** (Apache 2.0 and MIT allow commercial use; some open models have their own conditions), the budget, the longest acceptable wait, the hardware (**memory = parameters × bytes per number**, plus the KV cache, the notes kept for every token of the text).
2. **An eval set** (your own small benchmark): 20 to 50 real tasks to start, with right answers or a scoring rule. Public **benchmarks** (MMLU, GSM8K, SWE-bench, LMArena) are only for the shortlist: they are not your task and may be **contaminated** (leaked into the training text).
3. **Find the ceiling:** run the strongest model you may use, to see what quality is possible.
4. **Walk down:** try smaller models, thinking off, cheaper providers, until quality falls below what the task needs. Keep the cheapest that passes. Measure **TTFT** (time to first token, which includes hidden thinking), **TPOT** (time per output token), the p95 of the wait (the value 95 out of 100 requests stay under), and the **cost per request** (input tokens × input price + output tokens, thinking included, × output price).
5. **Check the features:** context window, tool calling, exact output formats, languages.
6. **Write the decision down** with its numbers, pin the model version, and run the eval set again when a new model appears, or when the provider changes theirs.

Example from Orbit: the assistant runs Qwen3-8B on our own V100 because customer data must stay with us (privacy) and its Apache 2.0 license allows it, it fits in 15.3 GiB of a 32 GB card, and on our questions thinking off gave every easy answer right in about 3 seconds.

#### 2. What are reasoning models and test-time compute, and when would you use one?

- A **reasoning model** writes out its reasoning (**thinking tokens**) before the final answer. It is trained for this with **reinforcement learning** on problems whose answers can be checked (maths, code with tests), so it learns to split the problem, check its steps and go back. OpenAI's o1 and DeepSeek-R1 made this popular; Qwen3 is a **hybrid** that can switch it on or off per request.
- **Why it works:** each token gets a fixed amount of calculation (one pass through the model). Writing intermediate steps gives a hard problem many passes, and the written steps act as scratch paper.
- **Test-time compute** is any calculation spent at answer time instead of on a bigger model: longer thinking, **self-consistency** (sample several answers and vote), **best-of-N** with a checker. Snell and others (2024) showed that on problems a smaller model can already solve sometimes, well-spent test-time compute can beat a 14 times larger model.
- **When to use it:** multi-step maths, dates, logic, code, planning, and work in the background where accuracy matters more than speed. **When not:** facts, chit-chat, classification, extraction, anything a person waits for while typing. In our lab: on hard questions, 17 → 21 right out of 24; on easy ones, no gain at 8 times the time.

#### 3. What does switching on a reasoning model do to latency and cost?

- **Latency:** the thinking comes before the answer and is usually hidden, so the **TTFT that the user feels** becomes the whole thinking time: extra wait ≈ thinking tokens × TPOT. Ours: 790 thinking tokens → 53.6 seconds before the first word of the answer, and 141 seconds on average for hard questions.
- **Tail latency:** the model decides how long to think, so the length varies a lot. The same question took 1,758 thinking tokens in one run and 3,438 in another; the slowest hard answer took 320 s against an average of 161 s. Watch the p95 and p99, not only the average.
- **Cost:** thinking tokens are **billed as output tokens**, the expensive kind, even when hidden. Our hard answers had 9 times more tokens (2,410 against 260). On our own card the cost is time: a card busy 9 times longer serves 9 times fewer requests.
- **Context and memory:** thinking tokens take room in the **context window** and in the **KV cache**, so less room is left for long conversations and for other users on the same card.
- **What to do:** use it only where it pays (**routing**), cap it (`max_tokens`, a reasoning-effort setting or a thinking budget), stream the visible answer, show progress ("thinking...") so the wait does not feel broken, and measure accuracy, p95 latency and cost per request together.

#### 4. A small model or a large one: how do you decide?

- **What size changes:** memory (parameters × 2 bytes in fp16: Qwen3-1.7B took 3.2 GiB on our card, Qwen3-8B 15.3 GiB), speed (each token reads all the weights, so the limit is bandwidth ÷ size), price per token (providers charge less for small models), and quality (small models know less and slip more on multi-step tasks).
- **What we measured** on one V100 with Transformers: Qwen3-1.7B took 3.2 GiB against 15.3 GiB for Qwen3-8B and wrote 22.1 tokens per second against 15.1 (not 4.8 times faster: our simple loop spends much of each token on work around the model, which an inference engine would remove). It was as good on easy questions (24 of 24, 1.2 s per answer against 2.9 s) and worse on hard ones (14 of 24 against 17 without thinking). With thinking it got 18 of 24 numbers right, but took 145 s per answer, broke the answer format, and three times thought itself into a loop until the 8,192-token limit.
- **How to decide:** set the quality bar on your own eval set, then take the smallest model (or mode) that passes it at the wait you can accept. A small model with thinking can sometimes replace a large one without it, at the price of many more tokens.
- **Mixed traffic:** **route** (send easy requests to the small model and hard ones to the large one), or **distill** (train the small model on the large model's answers, a later phase). Measure the whole system, not each model alone.

#### 5. Thinking helps on some of Orbit's questions and wastes time on others. How would you build it into the assistant?

- **Default off** for the chat path: our easy questions were all right without it, 8 times faster.
- **A router in front:** a rule (for example, "the question needs a calculation over dates or amounts") or a small, fast classifier decides per request whether to switch thinking on. With vLLM, the switch is per request: `chat_template_kwargs: {"enable_thinking": true}`; with a paid service, the reasoning-effort setting.
- **Background jobs** (refunds overnight, reports) use thinking on, with a `max_tokens` large enough that the reply is never cut off inside the thinking, and a check in code of the final number and its format.
- **The user experience:** stream the answer, and show a "thinking..." state with a time limit; fall back to the fast mode if the limit is hit.
- **Watch it:** log for every request the mode, thinking tokens, wait and cost; track the share of requests that think, the p95 wait per mode, and accuracy on the eval set, and run the eval set again whenever the router or the model changes.

### Answers: practice

These are reasonable choices from our numbers; another answer is fine if you can defend it with numbers.

1. **Chat answers to customers: Qwen3-8B, thinking off.** People wait for every answer. Our easy questions were all right without thinking in about 3 seconds, and took about 23 seconds with it. Qwen3-1.7B was also right on every easy question, in 1.2 seconds, and is worth trying on the assistant's own eval set; but it was clearly weaker on the hard ones, and customers' questions are not all easy. If a chat question needs a calculation (a refund amount), hand that part to code or to the background job below.
2. **The nightly refund job: Qwen3-8B, thinking on**, with `max_tokens` large enough for long thinking (our lab allowed 8,192), the answer format checked in code, and, best of all, the arithmetic done by code. Nobody waits for one answer, and on our hard questions thinking raised the right answers from 17 to 21 of 24. At about 161 seconds per answer on one card, 2,000 tickets would take about 2,000 × 161 ÷ 3,600 ≈ 89 hours on our simple code, far too long for one night: this job needs the faster inference engine of a later phase, or several cards. That too is a finding worth writing down for Sam.
3. **Suggestions while typing: neither of our models, as we run them today.** A suggestion must appear within a fraction of a second, after every key. Thinking is out of the question: even our easy answers without thinking took about 3 seconds. In practice this task needs a much smaller and faster model, or a plain list of popular searches, not a chat model.

---

<!-- nav:start -->
**Previous:** [007 · A client that survives errors](007-a-client-that-survives-errors.md) · **Next:** [009 · Review: talking to a model](009-review-talking-to-a-model.md) · [Phase 00: Talk to a model](README.md) · [Roadmap](../../ROADMAP.md)

**Next milestone:** *Your first model predicts which orders will arrive late.* (The first model, end to end, in 14 iterations)
<!-- nav:end -->
