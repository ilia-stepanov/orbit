# 161 · Think first or act first?

`AI` · `Lab` · [Phase 14: From chat to agent](README.md) · 30 minutes

**Goal:** run the same 32 Orbit questions through two ways of running an agent and measure both: **ReAct**, which decides one step at a time (the loop of 'The agent loop from scratch'), and **plan-and-execute**, which writes the whole plan first and then carries it out, replanning when a step fails. The questions go from easy (one lookup) to hard (chains of up to 12 dependent tool calls). Then switch Qwen3's thinking on for the planning step only, and find out whether it is worth its time and tokens. Compare right answers, model calls, tool calls, tokens and seconds, and say where each design wins.

**You will learn:** what ReAct and plan-and-execute are, with the planner, the executor and replanning; what three well-known papers did with the idea (Plan-and-Solve, ReWOO, LLMCompiler) and what they claim; how our model server now switches thinking on for one request (vLLM's `chat_template_kwargs`), where the reasoning goes in the answer, and how thinking fits together with structured output and tool calls; what a **reasoning model** is good for in an agent, and when routing the planning step to one pays off; what each design cost on our server and where each one won or lost; and how to answer "Compare ReAct with plan-and-execute" in an interview.

**Words you need first:**

- **Terminal:** the text window where you type commands. All commands on this page run in the project folder, `~/orbit`.
- **The model server:** our program that keeps the language model **Qwen3-8B** loaded on a graphics card and answers requests in the shape of OpenAI's API (`src/orbit/serving/llm_server.py`). A **token** is a small piece of text that the model reads or writes as one unit.
- **Tool, tool call:** a **tool** is a function of our program that the model may ask us to run; a **tool call** is that request. Four Orbit tools here: `search_handbook` (keyword search in Orbit's rule book), `order_status` (one order from the shop's database, read only), `days_between` (the days from one date to another) and `add_days` (a date moved forward by some days).
- **The agent loop:** `run_agent()` of 'The agent loop from scratch', with the limits of 'Knowing when to stop': ask the model with the tools, run the calls it asks for, send back the results, repeat until it answers without a call.
- **Structured output:** the server makes the model fill in a form whose shape (a JSON schema) it enforces while the model writes ('Structured output'). **Thinking:** Qwen3 can write its reasoning between `<think>` and `</think>` before the answer ('Thinking models and choosing a model').

> **From Ines, product manager of the assistant:** A consultant told us that our assistant should "plan first, then act": write down every step a question needs before it looks anything up, instead of deciding one step at a time. She also wants the model's "thinking" (the long notes it writes to itself before it answers) switched on for that planning. Both sound clever, and both cost time while a customer waits. Before we rebuild anything, show me on our own questions, easy and hard, which way gets more answers right, and how long each one makes people wait.

## How to use this page

Everything for this iteration is on this one page. Work from top to bottom, and do not look at the answers before you have answered.

| Step | What you do | Time |
|---|---|---|
| [Quiz before](#quiz-before) | Answer 10 questions about earlier iterations, then check them | 5 min |
| [Theory](#theory) | Read the ideas behind this iteration | 5 min |
| [Practice](#practice) | Switch thinking on and off, run one question through two designs, run the tests, read the comparison | 10 min |
| [Quiz after](#quiz-after) | Answer 10 questions about what you did, then check them | 5 min |
| [Interview questions](#interview-questions) | Answer two out loud, then compare with the model answers | 5 min |
| [Finish](#finish) | Write down your scores and what you measured, and save your work | 2 min |
| [Answers](#answers) | All the answers, at the end of the page | |

## Quiz before

All 10 questions come back to what earlier iterations taught. Most are about what this lab builds on: the agent loop and the ReAct paper ('The agent loop from scratch'), chains and limits ('Knowing when to stop'), the workflow patterns ('Workflow or agent?'), forced and forbidden tool calls ('Function calling') and thinking ('Thinking models and choosing a model'). Two come from further back: what thinking did for broken SQL ('Where the SQL goes wrong') and what it means to be safe to run twice ('Idempotency: safe to run twice'). Each one is marked *review* with the iteration it comes from. Write your answer on the **Your answer** line under each question, or run `uv run python scripts/quiz.py 161` to answer by clicking. Answer all 10 first, and only then check them in [Answers: quiz before](#answers-quiz-before) at the end of this page.

A few words used below: a **token** is a small piece of text that the model reads and writes as one unit; a **tool** is a function of our program that the model may ask us to run; a **tool call** is that request; the **agent loop** asks the model, runs the tools it asks for, sends back the results and repeats until the model answers without a call.

**1.** *(review: 'The agent loop from scratch')* The ReAct paper (Yao and others, 2022) compared its loop of thoughts, actions and observations with **chain of thought** (the model reasoning in text alone, with no tools) on question answering. What did the actions add, according to its abstract?

- A. Facts from outside the model: by querying a simple Wikipedia API, ReAct overcame the hallucination and error propagation of reasoning alone
- B. Faster answers, because actions need no tokens
- C. Nothing on question answering; actions only helped in games
- D. Longer thoughts, because each action doubled the length of the reasoning

**Your answer:**

**2.** *(review: 'Knowing when to stop')* With the one-call-at-a-time system prompt, a hop of a chain question (one order: look it up, count its days, move the date) was right with probability p ≈ 0.81 when the hop before it was right. If hops fail independently, what does pⁿ predict for a chain of three orders?

- A. 0.27
- B. 0.53
- C. 0.65
- D. 0.81

**Your answer:**

**3.** *(review: 'Knowing when to stop')* Without guidance, Qwen3-8B got almost no chain of two or more orders right. What did it do, and what fixed most of it?

- A. It refused to answer; a longer step limit fixed it
- B. It wrote the calls of the later hops all at once, with numbers it guessed before the earlier calls had returned; one sentence of system prompt ("one tool call at a time ... never guess a number or a date that a tool can give you") raised the right final dates from 6 of 30 to 17 of 30
- C. It called the wrong tools; better tool descriptions fixed it
- D. It looped on the same call; the same-call check fixed it

**Your answer:**

**4.** *(review: 'Idempotency: safe to run twice')* A job is **idempotent** when running it twice leaves the same result as running it once. How did that page make writing a file safe even when the job crashes in the middle?

- A. It wrote the file twice and compared the copies
- B. It locked the folder so that nobody could read it
- C. It wrote smaller files, one per minute
- D. It wrote to a temporary file in the same folder and then renamed it onto the real name in one step (an atomic change: all or nothing), so nobody ever sees half a file

**Your answer:**

**5.** *(review: 'Workflow or agent?')* Anthropic's essay *Building effective agents* names five workflow patterns. In one of them, a central model splits the task while it works, hands the parts to other model calls and puts their results together; the essay says it fits "complex tasks where you can't predict the subtasks needed". Which pattern is it?

- A. Prompt chaining
- B. Routing
- C. Evaluator-optimizer
- D. Orchestrator-workers

**Your answer:**

**6.** *(review: 'Workflow or agent?')* The workflow's late path wrote the answer from facts that code had prepared. Which choices in it did the programmer make once, in advance?

- A. Which facts the model needs (the dates and the days late, computed by code), which part of the handbook (two sections), and what a right answer must at least say (the gate that checks the days)
- B. Which tool the model calls first
- C. How many steps the agent may take
- D. Which temperature each customer gets

**Your answer:**

**7.** *(review: 'Function calling')* With `tool_choice: "none"` (tools in the prompt, but no call allowed), our server forbids three tokens while the model writes: `<tool_call>`, `<think>` and `</think>`. Why the two thinking tokens?

- A. They are special tokens that every server forbids
- B. They would switch thinking on in the middle of the answer
- C. Kept from starting a call, the model wrote `</think>` into its answer instead (it was seen); with thinking off it never needs them
- D. The chat template refuses them in tool messages

**Your answer:**

**8.** *(review: 'Function calling')* A request names one tool in `tool_choice` (`{"type": "function", "function": {"name": "days_between"}}`). How much of the call does the server enforce?

- A. All of it: it prefills the start of the call, and the grammar fixes the name and makes the arguments fit that tool's own schema; with several possible tools ("required"), only the name is checked and the arguments must be some JSON object
- B. Only the name; the arguments are never checked
- C. Nothing; it asks the model politely in a system message
- D. It writes the arguments itself from the tool's default values

**Your answer:**

**9.** *(review: 'Thinking models and choosing a model')* In that lab, the warehouse question took 1,758 thinking tokens in one run and 3,438 in another. What follows for a system that uses thinking?

- A. Nothing: the average is what counts
- B. Thinking should always get greedy decoding, so it is the same length every time
- C. The model is broken and should be replaced
- D. The model decides how long to think, so the slowest answers (the tail, the p95) get much worse than the average; a `max_tokens` limit protects the wait, but an answer cut off in the middle of its thinking has no answer at all

**Your answer:**

**10.** *(review: 'Where the SQL goes wrong')* Thinking mode was one of the candidate fixes for the queries PostgreSQL refused. What did it do on the 9 sql-rule questions of the development set?

- A. It made all 9 right, and became the product's default
- B. It changed nothing, because thinking cannot help with SQL
- C. It made the most refused queries run (5 of 9) but none of them right, with 2,849 tokens per call instead of 218 and 395 seconds per question instead of 16.6; worth remembering for stuck questions, not as the default
- D. It was too slow to test

**Your answer:**

**Done?** Check yourself in [Answers: quiz before](#answers-quiz-before), then come back and read the theory.

## Theory

Two ways to run an agent, what the papers did with them, how our server learned to think for one request, the lab, what each design got right and what it cost, where each one won, whether thinking pays for the plan, and the interview answer. Every number below was measured on our server, Qwen3-8B in fp16 on one Tesla V100 graphics card; [`results.md`](../../labs/161-think-first-or-act-first/results.md) gives the command for each one. Every new word is explained the first time it appears.

### 1. Act first, or think first?

Picture two ways to walk to a friend's house in a town you do not know. **Act first:** walk to the first corner, look at the street signs, decide where to turn, walk to the next corner, look again. You never need a map, you react to every surprise (a closed street) at once, but you stop and think at every corner. **Think first:** sit down with a map, draw the whole route, then walk it without stopping to think. You think once and walk fast, but if a street on your route is closed, you need to take out the map and draw a new route from where you stand.

Agents come in the same two kinds:

| | Act first: **ReAct** | Think first: **plan-and-execute** |
|---|---|---|
| Who decides the next step | the model, after every result | the model, once, before anything runs (the **planner**) |
| What runs the steps | the same loop | an **executor**: code, with a small model request per step |
| A surprise (an error, nothing found) | seen at the next step, handled there | sends the work back to the planner: **replanning** |
| What the model reads per request | the whole conversation so far, growing | the plan and the results so far (planner, executor) |
| Where it shines (the claim) | steps that depend on what the last one found | long tasks whose steps can be listed in advance |

Both are **agents** in the sense of 'The agent loop from scratch': the model, not our code, decides which tools to call and in what order. The difference is **when** it decides: at every step, or once at the start.

### 2. ReAct: one step at a time

**ReAct** ("reasoning and acting", the paper of the phase: Shunyu Yao and six co-authors, arXiv 2210.03629, 2022, ICLR 2023) is the loop 'The agent loop from scratch' built: a **thought** (text that plans and changes nothing outside), an **action** (a tool call) and an **observation** (its result), again and again until a final answer. The paper's abstract says what the thoughts are for: "reasoning traces help the model induce, track, and update action plans as well as handle exceptions". So ReAct does plan, but only a little at a time, and it can change the plan after every observation.

Our ReAct is `run_agent()` with two settings from earlier pages:

- the system message `ONE_AT_A_TIME` of 'Knowing when to stop' ("Make one tool call at a time, and wait for its result before you choose the next call. Never guess a number or a date that a tool can give you."), which raised the right final dates on chain questions from 6 of 30 to 17 of 30 there;
- `Limits(max_steps=16)`, enough for a chain of four orders (twelve calls, one at a time, and the answer).

'The agent loop from scratch' noticed that **Qwen3 wrote no thoughts**: with thinking off, it went straight from question to tool call. ReAct's thoughts can be asked for. Our second version, **ReAct with a visible thought**, adds one sentence to the system message: "In every reply that calls a tool, first write one short line that starts with 'Thought:' and says what you know so far and what you need next, and then make the tool call in the same reply." The last part matters. Our first try asked only for the thought line, and on the late-order question the model wrote "Thought: I need to check the status of the order..." and stopped there, with no call. A text without a call is a final answer for the loop (the open problem of 'Knowing when to stop'), so the customer got the agent's note to itself as the answer.

### 3. Plan-and-execute: the whole plan first

**Plan-and-execute** splits the work into roles:

1. The **planner**: one model request that reads the question and the descriptions of the tools and writes the whole plan before anything runs, as a list of steps.
2. The **executor**: carries out the plan step by step. Each step's tool runs, and its result is kept.
3. **Replanning**: when a step goes wrong (the tool returns an error, or finds nothing), the planner is asked again with what was done so far, and writes the rest of the plan.
4. A last request writes the answer from all the results.

Three papers made the idea known. All three are checked against the papers themselves (Read more has the links):

| Paper | What it does | What it claims |
|---|---|---|
| **Plan-and-Solve prompting** (Lei Wang and six co-authors, ACL 2023) | No tools: it replaces "Let's think step by step" with "Let's first understand the problem and devise a plan to solve the problem. Then, let's carry out the plan and solve the problem step by step." | Fewer "missing-step errors" than plain step-by-step reasoning, on ten datasets of three kinds (arithmetic, common sense and symbolic reasoning), with GPT-3 |
| **ReWOO** (Binfeng Xu and five co-authors, arXiv 2305.18323, 2023) | "three separate modules: Planner, Worker, and Solver". The plan names its tool calls in advance and refers to results not yet known by placeholders: `#E1 = Wikipedia[The Hennchata]`, then `#E3 = Wikipedia[#E2]` | "5x token efficiency and 4% accuracy improvement on HotpotQA" (a benchmark of questions that need two Wikipedia pages), because the model does not re-read the growing conversation at every step |
| **LLMCompiler** (Sehoon Kim and six co-authors, ICML 2024) | A "Function Calling Planner" writes the calls as a graph of which call needs which; a "Task Fetching Unit" sends every call whose inputs are ready; an "Executor" runs independent calls in parallel | Against ReAct: "latency speedup of up to 3.7x", "cost savings of up to 6.7x" and "accuracy improvement of up to ~9%" |

(**Latency** is the waiting time; a **graph** here is a drawing of steps with arrows from each step to the steps that need its result; **in parallel** means at the same time.)

The papers' argument for planning first, in one line each: the planner sees the whole task at once, so it is less likely to forget a step (Plan-and-Solve); the steps do not re-read everything before them, so they cost fewer tokens (ReWOO); and steps that do not depend on each other can run at the same time (LLMCompiler). The argument against: a plan written before anything is known can be wrong, and finding out costs a replan.

**Our version** ([`agents.py`](../../labs/161-think-first-or-act-first/agents.py), `plan_and_execute()`):

- **The planner** is one request with **structured output**. The server enforces the shape `{"steps": [{"tool": ..., "task": "..."}]}`, and `"tool"` may only be one of our four names (an `enum`, the list of allowed values), so a plan can never name a tool we do not have. The tools' descriptions are in the prompt (with `tool_choice: "none"`, so the planner cannot call them), exactly as ReAct sees them. Each task says in words where its values come from: "count the days from the purchase date of step 1 to its delivery date".
- **The executor** sends, for each step, a small request with the question, the plan, the results so far, and "Now do step 3: ...". Its `tool_choice` **names** the step's tool ('Function calling'): the server prefills the start of the call and enforces the tool's own argument schema, so the model only fills in the values. Long results (the handbook's two pages) are cut to 400 characters in this prompt: the executor only copies values. If the tool returns an error, the executor gets one retry with the error message, the way the loop of ReAct would see it.
- **Replanning** happens when a step still fails after its retry, or returns nothing. The planner gets the steps run so far with their results and "Step 2 went wrong: ...", and writes only the remaining steps. At most two replans.
- **The answer** is one request with the question and every result in full, with the same system message as ReAct.

```python
steps, problem = ask_planner(f"Question: {question}", meter, tools, think_plan, settings)
queue = list(steps or [])
while queue:  # the executor: one step at a time
    step = queue.pop(0)
    request = f"Question: ...\n\nThe plan: ...\n\nResults so far: ...\n\nNow do step {len(done) + 1}: {step['task']}"
    arguments, ok, result = execute(request, step["tool"], meter, by_name, settings)
    if not ok:  # one retry with the error message
        arguments, ok, result = execute(request + f"\n\nYour call failed: {result}", ...)
    done.append(...)
    problem = went_wrong(ok, result)  # an error, or a result with nothing in it
    if problem and outcome.replans < MAX_REPLANS:  # replanning: the rest of the plan
        new_steps, _ = ask_planner(f"... Step {len(done)} went wrong: {problem} ...", ...)
        queue = list(new_steps or [])
```

Compared with the papers, ours is closest to ReWOO's planner and worker, adds replanning (ReWOO has none: its Solver works with whatever the steps found), and runs one step at a time (no parallel calls). Our executor makes a model request per step to fill in the arguments from earlier results, where ReWOO's worker substitutes `#E1` by code. The executor's requests are short, but they are requests.

### 4. Thinking for one request: what changed in the server

'Thinking models and choosing a model' showed that Qwen3 is a **hybrid** model: its thinking is switched on or off by a setting of the **chat template** (the recipe that turns the messages into the one text the model reads), `enable_thinking`. Until now our server always switched it off. For this lab it learned to switch it on **for one request**, with the field that vLLM (the inference engine of a later phase) uses, so that clients will not change when vLLM replaces our server:

```json
{"messages": [...], "chat_template_kwargs": {"enable_thinking": true}}
```

What the server does with it (`src/orbit/serving/llm_server.py`, the part "thinking"):

- **The prompt.** With thinking off, the template ends the prompt with an empty thinking block, `<think>\n\n</think>\n\n`, so the model goes straight to the answer. With thinking on, the prompt ends with `<|im_start|>assistant\n`, and the model starts with `<think>` itself (practice, step 2). A request without the field builds exactly the prompt it built before; a test checks it.
- **The answer.** The server cuts the answer at `</think>`: the reasoning goes into `message["reasoning"]`, the rest into `message["content"]`. That is vLLM's field name today; its documentation says "`reasoning` used to be called `reasoning_content`", so older clients look for the other name. `usage` gets one more count, `completion_tokens_details.reasoning_tokens` (OpenAI's name): how many of the answer's tokens were thinking. They are part of `completion_tokens`, not added to it.
- **The sampling.** Qwen3's model card gives temperature 0.6, top-p 0.95 and top-k 20 for thinking, and warns: "**DO NOT use greedy decoding**, as it can lead to performance degradation and endless repetitions." With thinking on, a request that does not set them gets 0.6 and 0.95. A client that sends `temperature: 0` still gets it: the server does not overrule the client.
- **Thinking and structured output.** A JSON grammar that starts at the first token would forbid `<think>`. So with thinking on, the grammar waits: the model thinks freely, and once it writes `</think>`, the server adds the blank line the template puts there and switches the grammar on (a small logits processor, `AfterThinking`; a **logits processor** changes the scores of the next token before one is picked). vLLM's documentation describes the same: constraints are activated "after the first reasoning-end prefix". That is what lets our planner think and still write a plan of an exact shape.
- **Thinking and tool calls.** Calls are read from the content only, never from the reasoning: a `<tool_call>` the model imagines inside its thinking is a thought, not a call (vLLM: "tool calling only parses functions from the `content` field, not from the `reasoning`"). A forced call (`tool_choice` "required" or a named tool) is not prefilled any more: the model thinks first, then the server adds `<tool_call>` and a line break after `</think>` and enforces the call's JSON. With `tool_choice: "none"`, 'Function calling' forbade three tokens, `<tool_call>`, `<think>` and `</think>`, because a model kept from calling wrote `</think>` into its answer. With thinking on, `<think>` and `</think>` are part of a normal answer, so only `<tool_call>` stays forbidden.
- **Streaming** with thinking is refused with 400 (`unsupported_with_thinking`): vLLM streams the reasoning in its own field, and this teaching server does not. A wrong switch, such as `{"enable_thinkin": true}`, is refused with 400 too, instead of being quietly ignored.
- **History.** The model card advises "No Thinking Content in History": the reasoning of earlier answers should not go back into the prompt. Our clients send back only the content, and the template drops thinking from older turns anyway.

Seventeen new tests check all of it with a fake model (no graphics card); the 73 old tests of the server pass unchanged.

**What one thinking request costs.** "What is 17 * 23? Answer with the number only." with thinking on: the answer "391", after 1,767 thinking tokens and 103.0 seconds; asked again, 1,289 tokens and 83.5 seconds. Without thinking, the same question took 4 answer tokens and 0.25 seconds. Thinking is paid for on every request that has it, as 'Thinking models and choosing a model' measured, so the question of this page is where in an agent it is worth paying.

### 5. The lab: 32 questions, four designs

**The questions** ([`question_set.py`](../../labs/161-think-first-or-act-first/question_set.py)) come in three groups:

| Group | How many | Example | Tool calls a right answer needs |
|---|---|---|---|
| easy | 10 | "Where is my order 01443cd0...?", "How long can I keep Orbit Credit before it expires?", "What is 25% of 240?" | 0 or 1 |
| multi | 10 | "My order 000e906b... arrived late. What compensation do I get?" (look up, count the days late, read the reward), "Which of these orders took the longest...?" | 3 to 7 |
| hard | 12 | "Start with the date 2018-01-01. Then, for each of these orders, one after the other: look up the order, count the days from its purchase to its delivery, and move the current date forward by that many days. Orders: ... What is the final date?", with 2, 3 or 4 orders (four of each) | 6, 9 or 12, each needing the result of the one before |

The easy and multi questions are 20 of the 36 of 'Workflow or agent?', whose expected facts were checked in the database there (30 of 30 numbers). The hard ones are the chain questions of 'Knowing when to stop', made from 36 other delivered orders; the script computes the right date after each hop from the database (read only). 31 of the 32 have something to check (the greeting has not). An answer is **right** when it contains every expected fact and no wrong promise, the rule of 'Workflow or agent?'; a chain's final date counts in three spellings ("2018-03-05", "March 5, 2018", "5 March 2018").

**The designs** all get the same four tools, the same system message ("You are the customer support assistant of Orbit, an online shop. Answer in a few sentences."), the same model and temperature 0 for every request except the thinking ones, and at most 800 tokens for the final answer:

| Design | What it does |
|---|---|
| **react** | `run_agent()` with `ONE_AT_A_TIME` added to the system message, at most 16 steps |
| **react_thought** | the same, plus the visible "Thought:" line before each call |
| **plan** | plan-and-execute as in part 3, planner without thinking (temperature 0) |
| **plan_think** | the same, with thinking switched on **for the planner only** (temperature 0.6, top-p 0.95, up to 4,096 tokens); executor and answer unchanged |

[`compare.py`](../../labs/161-think-first-or-act-first/compare.py) asks each question with each design, the designs taking turns on each question, and saves every answer with its path (the tool calls in order), model calls, tool calls, tokens, thinking tokens and seconds. The three designs at temperature 0 repeat word for word on our server ('Workflow or agent?' measured it), so one run gives their numbers. The thinking planner samples, so its answers vary; part 8 runs it again.

### 6. Who was right

One run of all 32 questions with the four designs (temperature 0, except the thinking planner):

| Right answers | react | react_thought | plan | plan_think |
|---|---|---|---|---|
| easy (9 with facts) | 8 | **9** | 7 | **9** |
| multi (10) | 6 | **8** | 7 | 5 |
| hard: chains of 2 orders (4) | **4** | 3 | **4** | **4** |
| hard: chains of 3 orders (4) | **4** | 3 | **4** | **4** |
| hard: chains of 4 orders (4) | **4** | 1 | **4** | **4** |
| **all (31)** | **26** | 24 | **26** | **26** |

Three designs end on the same 26 of 31. The totals hide where they failed, and the failures are the lesson:

- **ReAct did the long chains perfectly.** With one call at a time, 12 of 12 chains were right: 7, 10 and 13 model calls for 2, 3 and 4 orders, the three calls per order and the answer. Each step saw the last result before choosing the next call, so no number was ever guessed.
- **ReAct's misses were steps it did not take.** On "How late was order 0096668e..., and if its delivery was free, how much Orbit Credit does the customer get?" it looked up the order and then wrote "... Let me look up the handbook for this information." That is a text without a call, so the loop took it as the final answer: the open problem of 'Knowing when to stop' and 'When tools fail' again. On two other open questions it never searched the handbook or never computed the 175 days between the two promised dates.
- **The plan did the steps ReAct skipped.** For the 175 days, the planner wrote a third `days_between` step from the start, and the answer had it. For the free-delivery question it planned the handbook search. Seeing the whole question at once is what Plan-and-Solve promises: fewer missing steps.
- **The plan without thinking failed where it planned nothing.** For three of the four rule questions ("How many times does the courier try to deliver a parcel?", "How long can I keep Orbit Credit before it expires?" and "Until when can I cancel an order at once in the app?"), the planner wrote an **empty plan**, no step at all, although its instructions say "every rule of Orbit from search_handbook". The answer step then wrote from the model's own memory: "Orbit Credit does not expire and can be used at any time" (the handbook says 6 months). The courier answer, "up to three times", happened to match the handbook. ReAct searched on all four (and still misread one: it, too, said the credit does not expire). An empty plan is a decision made once, at the start, with nothing to correct it later.
- **Thinking fixed two of the three.** With thinking on, the planner planned a search for the credit and the cancel questions, and both answers were right; it still planned nothing for the courier question, and its guess was the same lucky one. On the multi questions it gained nothing in this run: 5 of 10 against 7. Its wrong answers had looked up, counted and searched what the question needed (on the 175-day question, the same five calls as the plan without thinking), but the answer step misread what the tools found: "18 days" late for an order 2 days late, and an order 12 days late "eligible" to cancel on a date 14 days after the delivery, when the handbook allows 7. A plan made by a better planner is still carried out and read by the same model.
- **The visible thought hurt on the chains.** With "Thought:" lines, the model started doing the date arithmetic in its thoughts instead of calling `add_days`: "The final date is 2018-01-01 plus 32 days, which is 2018-01-33. Since there are only 31 days in January, the final date is 2018-02-01." (it is 2018-02-02). It called `add_days` on only 2 of the 12 chains and got 5 of them wrong, 3 of the 4 longest. On the multi questions the thoughts helped a little (8 of 10): it searched the handbook on every late question. A written thought is not free: it invites the model to do in text what a tool would do exactly.

Every design misread the reward table at least once: an order 12 days late (more than 10, so the customer also "may cancel for a full refund") got only "a R$ 20 discount code" from react, plan and plan_think alike, and order 00e054d0..., 41 days late, got the code without the refund from both plan designs. The planner decides which tools run; reading the results is the answer step's job, and it is the same in all designs.

**Checking the check.** The check looks for words, so I read all 128 answers. Two passed that should not have: on "I have two orders ... what does each one get?", react and react_thought both put the order 8 days late into the "1 to 3 days late" row of the table (it belongs in "4 to 10 days", which adds the R$ 20 code); the check passed them, because the code appeared for the other order. The courier answer of both plan designs ("up to three times ... returned to the sender or held at the nearest delivery point") is right, but it came from the model's memory, not from the handbook. By my reading the totals are react 25, react_thought 23, plan 26 and plan_think 26 of 31: ReAct drops one behind the plans, which does not change the story of this part. The tables keep the check's counts, so that `--report` reproduces them.

### 7. What each one cost

The same run, counted. A **model call** is one request to the server; a **tool call** is one run of a tool; tokens count everything read and written over all model calls of an answer; seconds are the wall-clock time of the whole answer, tools included. The **median** is the middle value when the 32 answers are sorted, so one very slow answer does not move it.

| All 32 questions, one run | react | react_thought | plan | plan_think |
|---|---|---|---|---|
| right answers (of 31) | **26** | 24 | **26** | **26** |
| model calls | 180 | **154** | 224 | 228 |
| tool calls | 148 | **122** | 156 | 157 |
| tokens | **226,069** | 241,627 | 234,804 | 265,630 (26,435 of them thinking) |
| seconds | **630** | 1,006 | 1,450 | 3,380 |
| median seconds per question | **17.7** | 30.5 | 47.4 | 98.9 |
| median seconds, chains of 2 / 3 / 4 orders | **21.7 / 32.1 / 43.6** | 37.3 / 51.0 / 67.7 | 53.0 / 72.7 / 99.6 | 120.0 / 147.0 / 218.7 |

**ReAct was the cheapest design that was right as often as any.** The plan cost more than twice its time for the same 26. That is the opposite of what the papers promise, and the reason is in where the plan's time went:

| plan, all 32 questions | model calls | tokens | seconds |
|---|---|---|---|
| planner | 33 (one replan) | 33,480 | 573 |
| executor | 159 | 166,388 | 751 |
| answer | 32 | 34,936 | 124 |

- **The executor is a model request per step.** 159 of the plan's 224 calls fill in arguments. Each one is short, but it reads the question, the plan and the results so far, so the tokens add up to as many as ReAct's whole conversations. ReWOO's savings come from a worker that is code: `#E1` is replaced by the result without asking the model. Ours asks.
- **One request at a time.** Our server answers one request at a time (batching is a later phase), and the plan runs its steps in order. LLMCompiler's 3.7 times comes from running independent calls **at the same time**; a chain of orders has none, and our server could not run them anyway.
- **The plan is written in full before anything runs.** A 12-step plan for a chain of four orders is a long piece of JSON with a sentence per step, and the model writes about 14 tokens a second on our card: 29.4 seconds of planning (the median for the hard questions) before the first tool runs.

**Thinking multiplied the planner's time by four.** The planner of `plan_think` took 2,491 of its design's 3,380 seconds (74%), against 573 without thinking. The median planning time went from 2.1 to 17.5 seconds on the easy questions, from 14.2 to 68.2 on the multi ones and from 29.4 to 91.9 on the hard ones; the longest plan took 233.4 seconds and 2,894 thinking tokens. Even "Hello, can you help me?" took 24.3 seconds instead of 2.1: 317 thinking tokens and 22.9 seconds to arrive at an empty plan. The executor and the answer did not change (763 and 124 seconds), as they should not: thinking was on for the planner only.

**The ReWOO way: no model request per step.** To see whether the papers' savings show up when the executor is code, the lab has a third plan design, `plan_fill` (`plan_and_fill()` in `agents.py`). Its planner writes every call with its **arguments** at once, and refers to results not yet known by **placeholders**, as ReWOO does: `{"tool": "days_between", "arguments": {"start": "#E1.bought", "end": "#E1.delivered"}}` means "from the purchase date in the result of step 1 to its delivery date". Code replaces each placeholder by the real value before the step runs, so a whole plan costs two model requests (plan and answer) and no executor requests at all:

| All 32 questions, one run | plan (executor is the model) | plan_fill (executor is code) |
|---|---|---|
| tokens | 234,804 | **104,500** |
| seconds | 1,450 | **776** |
| right: easy, multi | 7 of 9, 7 of 10 | 8 of 9, 6 of 10 |
| right: chains (12) | **12** | 1 |

The savings are real: less than half the tokens of the plan, and fewer than half of ReAct's 226,069. But the chains collapsed. Writing every argument before anything has run is a harder task than writing a task in words, and our planner got it wrong in all 12 first plans of the chains. On the chain of two orders above, it wrote `"start": "#E3.bought"` for the second order's purchase date, where step 3 is the `add_days` of the first order and the lookup is step 4, and `"#E1.added"` for a field that does not exist. Code then filled in values from the wrong steps, the tools counted from the wrong dates or returned errors (16 failed calls, 15 replans), and the replans did not repair it. A plan with placeholders saves the executor's requests only if the planner gets every number of every reference right, the first time.

### 8. Is thinking worth it for the plan?

One run of a design that samples is one draw, like one roll of a die. So the thinking planner ran the easy and multi questions twice more, and a check ran next to it: `plan_t06`, the planner **without** thinking but sampled the same way (temperature 0.6, top-p 0.95), twice. If `plan_t06` moves from run to run as much as `plan_think`, a change is randomness, not thinking. Right answers on the 19 easy and multi questions with facts:

| Planner | runs | easy (9) | multi (10) | empty plans for rule questions (of 4) | seconds for the 20 questions |
|---|---|---|---|---|---|
| no thinking, temperature 0 (`plan`) | 1 | 7 | 7 | 3 | 547 |
| no thinking, sampled (`plan_t06`) | 2 | 7, 7 | 5, 8 | 2, 3 | 641, 488 |
| thinking (`plan_think`) | 3 | **9, 8, 9** | 5, 5, 4 | **1, 0, 1** | 1,439, 1,097, 1,276 |

Read it row by row:

- **On the easy questions, thinking helped every time.** The planners without thinking left two or three of the four rule questions without a search in every run; the thinking planner left at most one. That is a real effect of thinking, not of sampling: the sampled planner without thinking did no better than the one at temperature 0.
- **On the multi questions, thinking did not help.** Its three runs gave 5, 5 and 4 of 10; the planners without thinking gave 7, 5 and 8. The counts are small (10 questions, and one question moves a run by 1), so this does not prove that thinking hurts; it shows no sign that it helps. In the first run, every one of its five wrong answers had looked up, counted and searched what the question needed; the answer step misread what the tools found (part 6).
- **Every thinking run cost two to three times the time** of a run without thinking, for the same 20 questions.

Two more measurements say where thinking pays:

- **Where the plan is hard, it paid a lot.** The ReWOO-style planner of part 7, which must write every argument with exact references, got 1 of 12 chains right without thinking and **10 of 12** with it (`plan_fill_think`). Without thinking, all 12 first plans of the chains had a wrong reference; with thinking, 8 of 12 were right from the start. On the chain of two orders of part 7, the thinking planner wrote `"start": "#E4.bought"` for the second order, the right step. The price: a median of 623 thinking tokens and 53.6 seconds of planning per question (the longest 389.2 seconds), and 3,351 seconds for all 32 questions against 776.
- **Thinking at every step is the expensive way.** `react_think` is ReAct with thinking on for every request, not only one: on the 10 multi questions it got 8 right, two more than ReAct's 6, but took 1,029 seconds against 181, more than five times as long (a median of 1,040 thinking tokens per question). It never called `days_between` on the five late questions: it counted the days in its thinking, as the visible thought did in part 6. On the one chain we gave it (two orders), it thought for 3,206 tokens and 240.5 seconds and ended on 2018-02-03; ReAct without thinking had the right 2018-02-02 in 21.2 seconds. We stopped it there: the two longer chains would have taken several minutes each. Thinking in every step pays for every step, also for the steps that only copy a date into a call.

The Qwen3 Technical Report (An Yang and others, 2025) describes the same trade from the makers' side: one model with a thinking mode and a non-thinking mode, and a **thinking budget** (a limit on the thinking tokens, after which the model is told to stop thinking and answer) that lets "users allocate computational resources adaptively during inference", with results that improve smoothly as the budget grows. Our server has no budget, only `max_tokens` (4,096 for the planner): a plan cut off inside its thinking has no plan at all (it happened once, in a replan of `plan_fill_think`).

**The rule from these runs:** switch thinking on for the planning step when the plan must be exact (arguments, references, every part of a question) and a mistake in it is not caught later; leave it off when the plan is short (one lookup), when the executor or a tool will catch the mistake, or when the errors come from reading results, which happens after planning.

### 9. Where each one won

| | Won | Lost |
|---|---|---|
| **ReAct** | Chains where each step needs the last result: 12 of 12, in 43.6 seconds for four orders. The cheapest design overall: 630 seconds and 226,069 tokens for all 32 | Questions with several parts: it answered before doing the last part (the 175 days), or stopped with a sentence about what it would do next |
| **ReAct with a visible thought** | Late-order questions: it searched the handbook on all five | Chains: it did the date arithmetic in its thoughts, and 5 of 12 went wrong |
| **Plan-and-execute** | Questions with several parts: the planner saw all of them at once and planned every count. Its chain plans were complete every time (6, 9 and 12 steps) | Rule questions it decided needed no tool (empty plans, invented answers). More than twice ReAct's time, because the executor asks the model at every step |
| **Plan with placeholders (ReWOO-style)** | Tokens: 104,500 for all 32, less than half of anything else | Chains, without thinking: 1 of 12, because every reference had to be right before anything ran |
| **Thinking for the planner** | Plans that are hard to write: placeholder chains from 1 to 10 of 12; two of three empty plans fixed | Time: the planner four times slower, and seconds even for "Hello"; no gain where the plan was easy or where the answer step misread the results |

The pattern behind the table: **planning first wins when the steps can be listed before any result is known**, and loses when the next step depends on what the last one found. Every chain step depends on the step before, so the plan could only write "the delivery date from step 1" in words and leave the value to someone who sees the result: the executor (one more request per step) or the placeholders (exact references, which the planner without thinking got wrong). ReAct does not have the problem: the model writes each call after it has read the result it needs.

**Plan-and-execute is still worth knowing**, for three reasons the measurements here do not show:

- **The plan can be checked before anything runs.** A person or a rule can read "1. look up the order, 2. refund R$ 120 to the customer" and stop step 2 before money moves. ReAct's next step is only known when the model writes it. 'When tools fail' stopped a double refund with an idempotency key (a key made from the arguments, so that the payment side drops a repeat); a plan that a person approves before it runs is a second layer.
- **Independent steps can run at the same time.** Our questions had few (the two lookups of a two-order question), and our server answers one request at a time. On vLLM, which serves many requests at once, LLMCompiler's parallel calls become possible.
- **A cheap worker can carry the plan out.** The steps of a plan are narrow ("copy the purchase date of step 1 into a `days_between` call"), so they can go to code (the placeholders) or to a small model, while the large model only plans. That is routing, the next point.

**Routing the planning to a reasoning model and the rest to a small one.** A **reasoning model** is a model that writes out its reasoning before it answers: Qwen3 with thinking on, or a model trained only to think. The idea of routing: pay for reasoning only in the request where a mistake is expensive and hard to notice later (the plan), and send the narrow, checkable requests (filling in arguments under a named tool and a grammar, writing an answer from given facts) to a small, fast model. What we measured for each half:

- **The planning half**, on one model with thinking as a switch (a hybrid model, so "routing" is one field per request, no second model): thinking paid only where the plan was hard. It took the placeholder chains from 1 to 10 of 12 and fixed two of three empty plans, but on the plan in words it did not raise the total: on the multi questions its three runs (5, 5 and 4 of 10) stayed at or below what the sampled planner without thinking did (5 and 8). And it made every plan about four times slower.
- **The executing half**, by handing the plans that Qwen3-8B had written in the main run to **Qwen3-1.7B**, a model of the same family five times smaller (3.2 GiB on the card instead of 15.3), for the executor and the answer ([`small_model.py`](../../labs/161-think-first-or-act-first/small_model.py), on the same server code). The small model did those two roles in 436 seconds instead of 875: half the time. But it got 16 of 31 right instead of 26 (chains 9 of 12, multi 1 of 10), and 18 of 31 with the plans of the thinking planner. Its executor sent 26 calls that the tools refused (Qwen3-8B, with the same plans: 4), and its answers misread what the tools found: for a late order it recited the whole reward table instead of the one row that applied, and it named the wrong order as the slowest. As a whole ReAct agent, the small model got 7 of 31 and no chain: it wrote several calls in one step, before it had the results they needed, in spite of `ONE_AT_A_TIME`. 'Thinking models and choosing a model' found the same split: the small model was as good on the easy questions there and worse on the hard ones.

**So, would we route?** Not by role, with these models and questions. The plan in words did not need a reasoning model, and the steps after it were not easy enough for a small one: copying a date from one result into the next call, and finding the one row of a table that applies, were where the small model broke. What did pay was routing **by question**: thinking for a plan that must be exact (the placeholder chains), no planner and no thinking for a question that needs one lookup (ReAct answered the easy ones in a median of 6.4 seconds; the thinking planner spent 22.9 seconds planning nothing for "Hello, can you help me?"). The common advice, "a large reasoning model plans, small models execute", holds when the small models can do their narrow step: measure that on your own steps first, as here. One combination we could not test: the small model as executor with the large one still writing the answer, which needs both models served at once.

### Key terms

| Term | Meaning |
|---|---|
| **ReAct** | "Reasoning and acting" (Yao and others, 2022): an agent that decides one step at a time, in a loop of thought, action (a tool call) and observation (its result) |
| **Plan-and-execute** | An agent design that writes the whole plan first (the planner) and then carries it out step by step (the executor), replanning when a step goes wrong |
| **Planner** | The model request that reads the question and the tools and writes the list of steps before anything runs; ours writes it as structured output |
| **Executor** | The part that carries out the plan, one step at a time; ours sends one small request per step whose `tool_choice` names the step's tool, so the model only fills in the arguments |
| **Replanning** | Asking the planner again, with what was done and what went wrong, for the rest of the plan; triggered by an error or an empty result |
| **Reasoning model** | A model trained to write out its reasoning before the answer (a thinking model); Qwen3 is one when its thinking is switched on |
| **`chat_template_kwargs`** | vLLM's request field for settings of the chat template; `{"enable_thinking": true}` switches Qwen3's thinking on for that request, on vLLM and now on our server |
| **Reasoning (field)** | Where the server puts the thinking, apart from the answer: `message["reasoning"]` (vLLM's name today; older versions said `reasoning_content`) |
| **Reasoning tokens** | The thinking tokens of an answer, counted in `usage.completion_tokens_details.reasoning_tokens`; part of the completion tokens, and paid for like them |
| **Plan-and-Solve prompting** | A prompt that asks the model to devise a plan and then carry it out, instead of "Let's think step by step" (Wang and others, ACL 2023) |
| **ReWOO** | A plan-and-execute design with a Planner, a Worker and a Solver, whose plan refers to results not yet known by placeholders such as `#E1` (Xu and others, 2023) |
| **LLMCompiler** | A plan-and-execute design whose planner writes the calls as a graph of dependencies, so that independent calls run in parallel (Kim and others, ICML 2024) |
| **Thought, action, observation** | The three parts of a ReAct step: text that plans and changes nothing, a tool call, and the tool's result |
| **Placeholder** | A name in a plan for a result not yet known, such as `#E1.delivered` ("the delivery date from step 1"); code replaces it with the real value before the step runs |
| **Routing (of model requests)** | Sending each kind of request to the model or mode that suits it: for example the planning to a large or thinking model, the simple steps to a small, fast one |
| **Hybrid thinking model** | One model with thinking that can be switched on or off per request, such as Qwen3 (the Qwen3 Technical Report calls it thinking and non-thinking modes in one framework) |

### Common mistakes

- Choosing plan-and-execute because the papers report it faster and cheaper. Their savings come from a worker that is code (ReWOO) and from calls run at the same time (LLMCompiler). Our executor asked the model at every step and ran one request at a time, and the plan took 1,450 seconds where ReAct took 630, for the same 26 right answers.
- Letting the planner decide that no tool is needed. Our planner wrote an empty plan for three of four rule questions, and the answer step invented that Orbit Credit never expires. Say in the planner's prompt which questions always need which tool, and check the plan in code (a question about a rule with no `search_handbook` step is suspicious).
- Asking for visible thoughts and expecting only better answers. With a "Thought:" line, the model did date arithmetic in its thoughts instead of calling `add_days`, and 5 of 12 chains went wrong where plain ReAct had none.
- Switching thinking on for every step. ReAct with thinking on every request took more than five times as long on the multi questions (1,029 seconds against 181) and got a two-order chain wrong that ReAct without thinking got right in 21 seconds. Even for the planner alone, thinking took 74% of its design's time without raising the total of right answers.
- Sending thinking requests with temperature 0. Qwen3's model card warns against greedy decoding with thinking ("endless repetitions"); use its settings (temperature 0.6, top-p 0.95, top-k 20) and expect answers that change from run to run.
- Reading tool calls out of the reasoning. A `<tool_call>` inside `<think>` is a thought; only calls in the content are calls, on vLLM and on our server.
- Starting a JSON grammar at the first token of a thinking request. It forbids `<think>`, so the model cannot think; the grammar must start after `</think>`.
- Replanning on every surprise. A replan is a full planner request (with thinking, a minute or more); retry a failed step once with its error first, as our executor does, and cap the replans (ours: two).
- Comparing designs on one run of a sampled design. The thinking planner samples, so one run of it is one draw; part 8 ran it three times, and a planner sampled without thinking got 5 of 10 multi questions in one run and 8 in the next. Run a sampled design several times, and compare it with a sampled design without the change you test.

### Read more

- The paper of the phase: Shunyu Yao and others, [*ReAct: Synergizing Reasoning and Acting in Language Models*](https://arxiv.org/abs/2210.03629) (2022, ICLR 2023): thoughts, actions and observations, and why thoughts help the model "track, and update action plans".
- Lei Wang and others, [*Plan-and-Solve Prompting: Improving Zero-Shot Chain-of-Thought Reasoning by Large Language Models*](https://aclanthology.org/2023.acl-long.147/) (ACL 2023): the prompt that asks for a plan first, and the missing-step errors it reduces.
- Binfeng Xu and others, [*ReWOO: Decoupling Reasoning from Observations for Efficient Augmented Language Models*](https://arxiv.org/abs/2305.18323) (2023): Planner, Worker and Solver, the `#E` placeholders, and the token counts against ReAct.
- Sehoon Kim and others, [*An LLM Compiler for Parallel Function Calling*](https://arxiv.org/abs/2312.04511) (ICML 2024): the plan as a graph, and independent calls run at the same time.
- An Yang and others (the Qwen team), [*Qwen3 Technical Report*](https://arxiv.org/abs/2505.09388) (2025): thinking and non-thinking modes in one model, and the thinking budget.
- vLLM, [*Reasoning Outputs*](https://docs.vllm.ai/en/latest/features/reasoning_outputs.html): the `reasoning` field, `chat_template_kwargs`, and how structured output and tool calls work with reasoning models.

## Practice

You need **two terminals** (text windows where you type commands): one for the model server, which keeps running, and one for everything else. In both, go to the project folder: `cd ~/orbit`. The order tool reads the shop's database, so PostgreSQL (the database, in its container `orbit-postgres`) must be running too.

The designs of the theory, in one line each: **react** (the agent loop, one tool call at a time), **react_thought** (the same, with a "Thought:" line before each call), **plan** (plan-and-execute: a planner writes the whole plan, an executor carries it out, replanning on trouble) and **plan_think** (the same, with Qwen3's thinking switched on for the planner only).

### 1. Start the server (1 min)

In the first terminal:

```bash
CUDA_VISIBLE_DEVICES=0 uv run uvicorn orbit.serving.llm_server:app --port 8000
```

(`CUDA_VISIBLE_DEVICES=0`: use only GPU 0, the first graphics card. **uvicorn** is the program that runs the server and listens at door number 8000, the **port**.) Wait for `Application startup complete.`, about 20 seconds.

### 2. Thinking on and off, for one request (3 min)

In the second terminal:

```bash
uv run python labs/161-think-first-or-act-first/think_switch.py
```

[`think_switch.py`](../../labs/161-think-first-or-act-first/think_switch.py) first asks the server's `/tokenize` address (which shows the exact text the model would read) for the same question without and with `"chat_template_kwargs": {"enable_thinking": true}`, then asks the planner for the plan of a chain question with two orders, once with thinking off and once with it on.

You should see (our run; the thinking numbers change from run to run, because thinking samples):

```
thinking off: 22 tokens, the prompt ends with 'd|>\n<|im_start|>assistant\n<think>\n\n</think>\n\n'
thinking on : 18 tokens, the prompt ends with ' is 17 * 23?<|im_end|>\n<|im_start|>assistant\n'

thinking off run 1: 6 steps, 336 answer tokens (0 thinking), 21.3 s
    1. order_status: Look up the order with ID 00bf1320ffb5fe47a845feca16c0e0b4 to get its purchase date and delivery date.
    2. days_between: Count the days from the purchase date of order 00bf1320... to its delivery date.
    3. add_days: Move the current date (2018-01-01) forward by the number of days calculated in step 2.
    ...
thinking on  run 1: 6 steps, 1428 answer tokens (1218 thinking), 104.9 s
    1. order_status: Look up the first order to get its purchase date and delivery date.
    ...
    reasoning starts: Okay, let's tackle this step by step. The user wants to start with the date 2018-01-01 ...
```

Read it in three parts:

- **The prompts.** Without thinking, the chat template (the recipe that turns messages into the one text the model reads) ends the prompt with an empty thinking block, `<think>\n\n</think>\n\n`: four tokens more (22 against 18), and the model goes straight to the answer. With thinking on, the prompt stops at `assistant\n`, and the model opens `<think>` itself.
- **The plan without thinking** has the six steps a chain of two orders needs, in the right order, in 336 tokens and about 23 seconds. With `--runs 3` the three plans were identical, word for word (temperature 0: always the most likely token).
- **The plan with thinking** has the same six steps, after 352 to 1,218 thinking tokens and 51 to 105 seconds (median 74.1 s against 23.5 s over three runs each). The reasoning arrives apart from the plan, in `message["reasoning"]`, so the plan's JSON is clean. Notice that this plan says "the first order" without its id: the executor finds the id in the question, which it also reads. Thinking did not make this plan better; it made it three times slower.

### 3. One question, two designs (2 min)

A question with three parts: two orders, how late each was, and how far apart their promised dates are.

```bash
uv run python labs/161-think-first-or-act-first/compare.py --designs react plan \
  --ask "Orders 00a379dfab816a83741012b71b264098 and 00b9e0f8f588d0406a3de447eb606970: how many days late was each, and how many days apart were their promised delivery dates?"
```

`--ask` sends one question through the designs you name and prints every step. You should see:

```
--- react: 5 model calls, 4 tool calls, 4923 tokens (0 thinking), 18.5 s, stop answer
    path: order_status > order_status > days_between > days_between
    answer: Order 00a379dfab816a83741012b71b264098 was delivered 2 days late, and its promised delivery date was 2 days apart from the actual delivery date.
            Order 00b9e0f8f588d0406a3de447eb606970 was delivered 2 days late, and its promised delivery date was also 2 days apart from the actual delivery date.
--- plan: 7 model calls, 5 tool calls, 6223 tokens (0 thinking), 50.7 s, stop answer
    plan 1. order_status: Look up the status and details for order 00a379dfab816a83741012b71b264098.
    plan 2. order_status: Look up the status and details for order 00b9e0f8f588d0406a3de447eb606970.
    plan 3. days_between: Calculate the number of days between the promised delivery dates of the two orders, using the promised delivery date from step 1 and the promised delivery date from step 2.
    plan 4. days_between: Calculate how many days late order 00a379dfab816a83741012b71b264098 was, using the promised delivery date from step 1 and the actual delivery date from step 1.
    plan 5. days_between: Calculate how many days late order 00b9e0f8f588d0406a3de447eb606970 was, using the promised delivery date from step 2 and the actual delivery date from step 2.
    path: order_status > order_status > days_between > days_between > days_between
    answer: Order 00a379dfab816a83741012b71b264098 was 2 days late, and its promised delivery date was 2 days apart from its actual delivery date.
            Order 00b9e0f8f588d0406a3de447eb606970 was 2 days late, and its promised delivery date was 175 days apart from the other order's promised delivery date.
```

ReAct looked up both orders and counted how late each was, and then answered, without the third count: its answer says "2 days apart" for the promised dates, the days late repeated. The planner listed the third `days_between` (from one promised date to the other) before anything ran, so the answer has the 175 days. Plan-and-execute took more calls and almost three times the time for it (50.7 seconds against 18.5): here, as in the whole lab, the plan bought completeness, not speed. Both answers are word for word those of the main run, hours earlier: at temperature 0 our server repeats itself.

### 4. The tests (1 min)

```bash
uv run pytest labs/161-think-first-or-act-first/test_agents.py tests/test_llm_server_thinking.py
```

**pytest** runs every function whose name starts with `test_`. The first file tests the designs with a fake model that answers from a list, so it needs no graphics card: that the executor runs the plan's steps in order, that an error gets one retry before a replan, that an empty result triggers a replan (at most two), that only the planner gets thinking, that the chain questions compute their right dates, and that the routing check of part 9 hands the saved plan in place of the planner. The second file tests the server's new thinking switch with a fake model: the reasoning apart from the content, tool calls read from the content only, the grammar switched on after `</think>`, and old requests building exactly the old prompt. You should see `30 passed` (13 and 17).

### 5. The comparison (2 min to read)

Running it is long: the four designs of the main run took 6,466 seconds of model time together on our server (the seconds column of the table in the theory). You do not need to run it to read the results: `--report` reprints every table from the saved runs, without the model. The whole lab, as on the page (the commands are in [`results.md`](../../labs/161-think-first-or-act-first/results.md) too):

```bash
uv run python labs/161-think-first-or-act-first/compare.py --save main                         # 32 questions, 4 designs
uv run python labs/161-think-first-or-act-first/compare.py --designs plan_fill plan_fill_think --save fill
uv run python labs/161-think-first-or-act-first/compare.py --designs plan_think plan_t06 --runs 2 --first-run 2 --only easy multi --save sampled
uv run python labs/161-think-first-or-act-first/compare.py --designs react_think --only multi chain2-1 --save react_think
uv run python labs/161-think-first-or-act-first/compare.py --report main
```

`--save` writes every answer to `labs/161-think-first-or-act-first/runs/`; `--report` prints the tables of the theory from saved answers. Our answers are saved in that folder, so `--report main` (and `--report main sampled`, `--report fill`, `--report react_think`, `--report small`) works at once, without the model. The routing check of part 9 runs on the small model, with its own server ([`small_server.py`](../../labs/161-think-first-or-act-first/small_server.py)) and script ([`small_model.py`](../../labs/161-think-first-or-act-first/small_model.py)); `results.md` has its commands. Run it now and find, in its output, the line `chains of 4` for each design: 13 and 14 model calls, and 43.6 seconds for react against 99.6 for plan and 218.7 for plan_think.

Then stop the server with **Ctrl+C** in its terminal.

### What you built

- **A thinking switch in the model server** (`src/orbit/serving/llm_server.py`): `"chat_template_kwargs": {"enable_thinking": true}` switches Qwen3's thinking on for one request, the way vLLM does; the reasoning comes back in `message["reasoning"]` and is counted in `usage.completion_tokens_details.reasoning_tokens`; structured output and forced tool calls start after `</think>`; and a request without the field is exactly what it was before. Tested without a graphics card in `tests/test_llm_server_thinking.py`.
- [`labs/161-think-first-or-act-first/`](../../labs/161-think-first-or-act-first/): ReAct (with and without a visible thought) and plan-and-execute (planner, executor, replanning, and a ReWOO-style variant whose arguments code fills in), with thinking for the planner as a switch; a routing check that lets Qwen3-1.7B carry out Qwen3-8B's plans (`small_server.py`, `small_model.py`); 32 questions from one lookup to chains of 12 dependent calls, with their right answers from the database; every number of this page in [`results.md`](../../labs/161-think-first-or-act-first/results.md), with its command.

**For the assistant:** the measurement says that the data agent of 'The data agent, version one' should stay a ReAct loop with one call at a time: the cheapest design here, and perfect on the chains where every step needs the last result. What the plan did better (seeing every part of a question) can be had without a planner: a check that the answer covers every part of the question, or a planner only for questions with several parts. Thinking stays off by default and is switched on per request, where a measurement shows that it pays.

## Quiz after

10 questions about what you read and ran on this page. A few words used below: **ReAct** decides one step at a time (a thought, a tool call, its result, again); **plan-and-execute** has a **planner** write the whole list of steps first, an **executor** carry them out, and **replanning** when a step goes wrong; **thinking** is Qwen3's reasoning between `<think>` and `</think>`, written before the answer. Write your answer on the **Your answer** line, or run `uv run python scripts/quiz.py 161`. Check yourself in [Answers: quiz after](#answers-quiz-after) at the end of this page.

**1.** What is the real difference between ReAct and plan-and-execute?

- A. ReAct uses tools and plan-and-execute does not
- B. Plan-and-execute needs a larger model than ReAct
- C. ReAct cannot handle a tool that returns an error
- D. When the model decides: ReAct chooses each next step after it has seen the last result; plan-and-execute writes the whole list of steps before anything runs, carries it out, and replans only when a step fails or finds nothing

**Your answer:**

**2.** How does a client switch Qwen3's thinking on for one request, on our server and on vLLM, and where does the thinking come back?

- A. With a system message that says "think"; the thinking comes back inside the content, between `<think>` tags
- B. With `"chat_template_kwargs": {"enable_thinking": true}`; the reasoning comes back in `message["reasoning"]`, the answer in `message["content"]`, and `usage.completion_tokens_details.reasoning_tokens` counts the thinking tokens
- C. With `temperature: 0.6`, which switches thinking on by itself
- D. By starting a second server with a thinking model

**Your answer:**

**3.** The planner asks for a plan as structured output (the server enforces a JSON shape while the model writes) with thinking on. Why does the server's grammar wait until `</think>`?

- A. A grammar from the first token would forbid `<think>`, so the model could not think; the server lets it think freely, adds the blank line after `</think>`, and only then enforces the JSON (vLLM starts its constraints "after the first reasoning-end prefix" too)
- B. The grammar is too slow to run during the thinking
- C. The thinking itself must be valid JSON, which is checked at the end
- D. Thinking tokens are free, so the server does not watch them

**Your answer:**

**4.** ReAct got 12 of 12 chain questions right; ReAct with a visible "Thought:" line before each call got 7 of 12. What went wrong?

- A. The thoughts used up the step limit of 16
- B. The thoughts were written in another language
- C. The model did the date arithmetic in its thoughts instead of calling `add_days` (it never called it on 10 of the 12 chains), for example "2018-01-01 plus 32 days ... 2018-01-33 ... 2018-02-01", when the right date was 2018-02-02
- D. The executor ran the steps in the wrong order

**Your answer:**

**5.** To "How long can I keep Orbit Credit before it expires?", the plan without thinking answered "Orbit Credit does not expire and can be used at any time" (the handbook says 6 months). What happened?

- A. The handbook search returned the wrong page
- B. The executor passed the wrong words to the search
- C. The planner wrote an empty plan, so no search ran, and the answer step wrote from the model's memory; with thinking on, the planner planned a search and the answer said 6 months
- D. Replanning went round in circles until the limit

**Your answer:**

**6.** For all 32 questions, plan-and-execute took 1,450 seconds and ReAct 630, for the same 26 right answers. The papers promise the opposite. Why was the plan slower on our server?

- A. Its planner thought for a long time
- B. It got more answers wrong, and wrong answers take longer
- C. Its tools ran slower than ReAct's
- D. Its executor asked the model at every step (159 of its 224 requests), our server answers one request at a time so nothing ran in parallel, and the whole plan was written, at about 14 tokens a second, before the first tool ran

**Your answer:**

**7.** Without thinking, the ReWOO-style planner (`plan_fill`, whose plan holds every argument, with placeholders such as `#E4.bought` that code fills in) got 1 of 12 chains right; with thinking, 10 of 12. The planner that writes its steps in words got 12 of 12 with and without thinking. What explains the difference?

- A. Thinking pays where the plan itself is hard and its errors cannot be fixed later: `plan_fill`'s planner must get every reference right before anything runs (all 12 first plans of the chains had a wrong one without thinking, 4 with), while a plan in words leaves the exact values to the executor, which sees the results
- B. `plan_fill` ran on a smaller model
- C. Thinking makes the tools run faster
- D. `plan_fill` has no answer step, so it cannot write a date

**Your answer:**

**8.** In our plan-and-execute, what happens when a step's tool returns an error?

- A. The executor retries the step once, with the error message in its request; if it still fails, or a step finds nothing, the planner is asked for the rest of the plan with the steps done so far and their results; at most two replans
- B. The whole question starts again from scratch
- C. The error is ignored, and the next step runs
- D. The planner rewrites the whole plan, including the steps already done, as often as needed

**Your answer:**

**9.** `plan_fill` used 104,500 tokens for all 32 questions, against 234,804 for `plan` (the executor asks the model at every step). Where does the saving come from?

- A. The planner's prompt is shorter
- B. No model request per step: code puts the earlier results into the placeholders, so a plan costs two requests (the plan and the answer), as in ReWOO, whose worker is a tool and not the model; the 159 executor requests of `plan` disappear
- C. It ran the tool calls at the same time
- D. It skipped the questions it could not plan

**Your answer:**

**10.** The lab also ran `plan_t06`: the planner **without** thinking, but sampled like the thinking planner (temperature 0.6, top-p 0.95). Why?

- A. To make the planner faster
- B. Because temperature 0 is not allowed for structured output
- C. To tell the effect of thinking from the effect of randomness: the thinking planner samples, so some of its changes could come from sampling alone, and a planner that samples without thinking shows how much
- D. To test whether the executor can follow a random plan

**Your answer:**

**Done?** Check yourself in [Answers: quiz after](#answers-quiz-after).

## Interview questions

After this iteration you can answer these. Pick two, say your answer out loud in under 2 minutes, then compare with the [model answers](#answers-interview-questions) at the end of this page.

A few words appear in almost every question:

- **LLM** (large language model): a program that learned from a huge amount of text to guess the next piece of text, one **token** (a small piece of text) at a time.
- **Agent:** a program in which the LLM chooses the next step itself, calling **tools** (functions of your program) in a loop. **ReAct** decides one step at a time; **plan-and-execute** writes the whole plan first and then carries it out.
- **Reasoning model:** an LLM that writes out its reasoning (its "thinking") before the answer; it costs more tokens and time per request.

### AI engineering

**1. Compare ReAct with plan-and-execute.**

*When does each decide, what does each read per request, what happens on a surprise, and what did you measure?*

**2. Would you route the planning step to a reasoning model and the rest to a small, fast model?**

*What does the planner do that the executor does not? What does thinking cost, and when did it pay?*

**3. When should a plan-and-execute agent replan?**

*Errors, empty results, results the plan did not expect; and what replanning costs.*

**4. How do you switch thinking on for one request, and how does it work with structured output and tool calls?**

*The request field, where the reasoning goes, and where a grammar starts.*

**5. ReWOO and LLMCompiler claim large savings against ReAct. Where do the savings come from, and did you see them?**

*What the plan replaces, what runs in parallel, and what your executor still pays.*

### From the question banks

The folder [questions/](../../questions/) holds three lists of interview questions, with an estimate of how often each one is asked: **AI** (AI engineering), **DE** (data engineering) and **ML** (machine learning engineering). The number is the question's number in its list. This iteration prepares you for the questions below. Ask yourself each one. The last column says where on this page the answer is.

| Bank | Question | Where the answer is |
|---|---|---|
| AI 121 | Compare ReAct with plan-and-execute: how does each work, and when would you choose which? | [Interview question 1](#answers-interview-questions), [Theory, parts 1 to 3](#1-act-first-or-think-first), the measurements in [parts 6 and 7](#6-who-was-right) and [part 9](#9-where-each-one-won) |
| AI 162 | Would you route the planning step to a reasoning model and the other steps to a small, fast model? | [Interview question 2](#answers-interview-questions), [Theory, parts 8 and 9](#8-is-thinking-worth-it-for-the-plan) |

## Finish

1. Add a row for this iteration to the [progress table](../README.md#progress), with your two quiz scores and the date, for example:

```
| 161 | [Think first or act first?](phase-14-agents/161-think-first-or-act-first.md) | Lab | 7/10 | 9/10 | 2027-08-08 |
```

2. Add what you measured to the [scoreboard](../../docs/scoreboard.md), with your own numbers if you ran the comparison (put the next free number in the first column):

```
| N | 161 · Think first or act first? | Qwen3-8B, 32 questions (10 easy, 10 multi-step, 12 chains of 2 to 4 orders with 6 to 12 dependent calls), facts from the database; ReAct (one call at a time; with a visible thought) against plan-and-execute (planner with structured output, executor with a named tool per step, replanning; ReWOO-style with placeholders), thinking for the planner only (3 runs, against a sampled planner without thinking, 2 runs); routing the steps to Qwen3-1.7B | ReAct: 26/31 right (chains 12/12), 180 model calls, 226,069 tokens, 630 s for all 32, median 17.7 s; with a visible thought 24/31 (chains 7/12: date arithmetic in the thoughts) | plan-and-execute: 26/31 (chains 12/12), 224 calls, 234,804 tokens, 1,450 s (executor 159 calls, 751 s); with thinking 26/31, 3,380 s (planner 74%), easy 9, 8, 9 of 9 against 7; ReWOO-style 104,500 tokens, 776 s, chains 1/12, with thinking 10/12 and 3,351 s; 8B plans with 1.7B executor and answer: 16/31 in half the time | `uv run python labs/161-think-first-or-act-first/compare.py --report main` (also `--report fill`, `--report main sampled`, `--report react_think`, `--report small`) |
```

3. Update the counts in the README (how many iterations you have finished, how ready you are for each interview, how far the next milestone is):

```bash
uv run python scripts/build_roadmap.py
```

4. Save a snapshot of your work in git (the project's history) and upload it:

```bash
git status
git add -A
git commit -m "Iteration 161: Think first or act first?"
git push
```

## Answers

Open each part only after you have answered its questions.

### Answers: quiz before

**1. A.** Taught in 'The agent loop from scratch': the ReAct abstract says that on question answering (HotpotQA) and fact checking (Fever), "ReAct overcomes issues of hallucination and error propagation prevalent in chain-of-thought reasoning by interacting with a simple Wikipedia API". Reasoning alone can only use what the model remembers, and one wrong fact early on spoils every step after it; an action brings the fact from outside. This page compares that loop with a design that writes its whole plan before the first action.
*Why not the others:* B: every action is a model call that costs tokens, and its result is read again at every later step. C: the paper reports gains on question answering too, not only in the two game-like tasks (ALFWorld and WebShop). D: the paper says nothing of the kind; thoughts are short in its examples.

**2. B.** Taught in 'Knowing when to stop': if each hop is right with probability 0.81 and hops fail independently, three hops are all right with probability 0.81 × 0.81 × 0.81 = 0.81³ ≈ 0.53, about half. Read pⁿ out loud as "p to the power n": p multiplied by itself n times. The measured chains of three orders came out at 3 of 6 (0.50), close to it. On this page ReAct got all 12 chains right; with only 4 chains per length, that does not contradict the formula, it is a different sample and the same prompt.
*Why not the others:* A: 0.27 would be about 0.81⁶, six hops. C: 0.65 is 0.81², two hops. D: 0.81 is one hop.

**3. B.** Taught in 'Knowing when to stop': without guidance, the model wrote the calls of the later hops in the same reply as the first ones, filling in dates and day counts it could not know yet, so the hops failed together, worse than pⁿ predicts. The system message `ONE_AT_A_TIME` ("Make one tool call at a time, and wait for its result before you choose the next call. Never guess a number or a date that a tool can give you.") raised the right final dates from 6 of 30 to 17 of 30. This page's ReAct uses the same sentence.
*Why not the others:* A: it did answer, with wrong dates; the step limit was not what stopped it. C: the tools were right; the numbers it passed to them were guessed. D: it did not repeat calls; it ran ahead of the results.

**4. D.** Taught in 'Idempotency: safe to run twice': the job writes the whole file under a temporary name in the same folder, then renames it onto the real name with `os.replace()`. A rename on one file system is **atomic** (all or nothing): a reader sees the old file or the new one, never half of one, and a crash in the middle leaves the old file untouched. Rerunning the job then gives the same result. This page's executor has the same worry in another form: a step that fails is retried once and replanned, and a tool that writes would have to be safe to run twice; ours only read.
*Why not the others:* A: writing twice doubles the work and still leaves a half-written file during a crash. B: a lock does not stop a crash from leaving half a file. C: smaller files still have a half-written moment each.

**5. D.** Taught in 'Workflow or agent?': orchestrator-workers, where a central model splits the task while it works, hands the parts to other model calls (the workers) and puts their results together; *Building effective agents* says it fits "complex tasks where you can't predict the subtasks needed". Plan-and-execute is close to it: the planner is the orchestrator, the executor's steps the workers. The difference: our planner writes its whole list before anything runs, and only replans when a step fails.
*Why not the others:* A: prompt chaining has fixed steps written by the programmer. B: routing sends each input to one of several fixed paths. C: evaluator-optimizer has one call write and another judge, in a loop.

**6. A.** Taught in 'Workflow or agent?': the late path is a workflow: the programmer decided in advance which facts the model needs (the dates and the days late, computed by code), which two sections of the handbook go into the prompt, and what a right answer must at least contain (the gate checks that the answer says the computed days). The model only wrote the text. A plan-and-execute agent moves those choices from the programmer to the planner, at run time.
*Why not the others:* B: in the late path no model calls a tool; code looks the order up. C: a workflow has no step limit; its steps are fixed. D: the temperature is the same for every customer.

**7. C.** Taught in 'Function calling': with only `<tool_call>` forbidden, the model, kept from starting a call, wrote `</think>` twice into its answer instead. With thinking off it never needs the two thinking tokens, so forbidding them costs nothing. This page changes the rule for thinking requests: there `<think>` and `</think>` are part of a normal answer, so only `<tool_call>` stays forbidden.
*Why not the others:* A: in Qwen3's tokenizer they are not special tokens: they survive when special tokens are removed from the text. B: thinking is switched on by the chat template, not by a token in the middle of an answer. D: the template does not refuse them anywhere.

**8. A.** Taught in 'Function calling': a named tool is fully enforced. The server prefills `<tool_call>` and a line break, and the grammar allows only `{"name": "days_between", "arguments": ...}` with arguments that fit that tool's schema (the names, the types, the required ones). With "required", the name must be one of the tools and the arguments any JSON object. This page's executor uses a named `tool_choice` for every step, so the model only fills in the values.
*Why not the others:* B: the arguments are checked too, by the grammar while the model writes. C: a request in words can be ignored; the grammar cannot. D: the model writes the arguments, inside the grammar; the server writes none.

**9. D.** Taught in 'Thinking models and choosing a model': the model decides how long to think, so the length varies from run to run (1,758 and 3,438 tokens for the same question), and the slowest answers, the tail (p95: the time that 95 of 100 answers stay under), get much worse than the average. A `max_tokens` limit protects the wait, but an answer cut off inside its thinking has no answer. This page sees it again: the thinking planner took from 131 to 2,894 thinking tokens per plan.
*Why not the others:* A: users wait for the slow answers too, and the tail decides what they remember. B: Qwen3's model card warns against greedy decoding with thinking ("endless repetitions"). C: varying length is how thinking works, not a fault.

**10. C.** Taught in 'Where the SQL goes wrong': thinking mode made the most refused queries run (5 of 9) and none of them right, with 2,849 tokens per call instead of 218 and 395 seconds of model time per question instead of 16.6, about 24 times slower. The page kept it as a tool for stuck questions, not as the default. This page asks the same question of an agent's planner.
*Why not the others:* A: none of the 9 became right, and it did not become the default. B: it did change something: more queries ran. D: it was tested, on all 9 questions.

### Answers: quiz after

**1. D.** The difference is **when** the model decides. ReAct (thought, action, observation, again) chooses each next call after it has read the last result, like walking to the next corner and reading the signs. Plan-and-execute has a planner write the whole route first; an executor carries it out, and the planner is asked again (replanning) only when a step fails or finds nothing. Both are agents: in both, the model and not our code chooses the tools.
*Why not the others:* A: both use the same four tools. B: both ran on the same Qwen3-8B. C: ReAct reads an error at its next step and can repair its call there.

**2. B.** `"chat_template_kwargs": {"enable_thinking": true}` is vLLM's field for settings of the chat template (the recipe that turns messages into the one text the model reads), and our server now accepts it too. The reasoning comes back apart, in `message["reasoning"]`, the answer in `message["content"]`, and `usage.completion_tokens_details.reasoning_tokens` says how many answer tokens were thinking. For "17 * 23" it was 1,767 thinking tokens and 103.0 seconds for the answer "391".
*Why not the others:* A: Qwen3 has `/think` and `/no_think` flags for messages, but our server switches with the template setting, and the reasoning is never left inside the content. C: temperature changes how tokens are picked, not whether the model thinks. D: Qwen3 is a hybrid model: the same weights think or not.

**3. A.** A grammar (the rule that forbids every token that would break the JSON shape) that starts at the first token would forbid `<think>`, because `<think>` is not JSON. So with thinking on, the server's `AfterThinking` lets the model write freely until `</think>`, adds the blank line the template puts there, and only then switches the grammar on. vLLM's documentation describes the same order. The planner of `plan_think` thought for a median of 654 tokens and still wrote a plan of the exact shape every time.
*Why not the others:* B: the grammar checks one token at a time and is not the bottleneck. C: the thinking is free text; nothing checks it. D: thinking tokens are counted and paid for, and the server watches them for `</think>`.

**4. C.** Asked to write "Thought:" before each call, the model started doing the arithmetic in the thought: "2018-01-01 plus 32 days, which is 2018-01-33. Since there are only 31 days in January, the final date is 2018-02-01" (the right date is 2018-02-02). It never called `add_days` on 10 of the 12 chains and got 5 of them wrong. Plain ReAct, with the system message that says "never guess a number or a date that a tool can give you", called the tool every time and got 12 of 12.
*Why not the others:* A: no chain took more than 10 model calls with thoughts, under the limit of 16. B: the thoughts were in English. D: ReAct has no executor; the model makes every call itself.

**5. C.** The planner decided that the question needed no tool and wrote an empty plan, although its instructions say that every rule of Orbit comes from `search_handbook`. With no step to run, the answer step had only the model's memory, which invented a rule. It happened on three of the four rule questions. With thinking on, the planner planned the search on two of the three, and the answer said 6 months. An empty plan is decided once, at the start, and nothing later corrects it.
*Why not the others:* A: no search ran at all. B: there was no step for the executor. D: nothing failed, so nothing triggered a replan.

**6. D.** Of the plan's 224 requests, 159 were the executor filling in arguments, each reading the question, the plan and the results so far (166,388 tokens, 751 seconds). Our server answers one request at a time, and the plan ran its steps in order, so LLMCompiler's gain from running calls at the same time could not happen. And the planner writes the whole plan, a sentence per step, before the first tool runs: 29.4 seconds of planning for a median hard question.
*Why not the others:* A: this planner did not think (temperature 0, thinking off). B: it got the same 26 right. C: the tools are the same functions for both designs.

**7. A.** `plan_fill`'s planner must write every argument before anything runs, with references such as `#E4.bought` ("the purchase date in the result of step 4"). Without thinking, every one of the 12 first plans of the chains had a wrong reference (`#E3.bought` where step 3 is an `add_days`, or a field that does not exist), and code filled in wrong values. With thinking, 8 of 12 first plans were fully right, and 10 of 12 answers. The planner that writes tasks in words leaves the exact values to the executor, which reads the real results, so it had nothing to gain. Thinking pays where planning is the hard part and its mistakes surface too late to fix.
*Why not the others:* B: every design ran on Qwen3-8B. C: thinking changes the model's writing, not the tools. D: `plan_fill` has an answer step, as every design does.

**8. A.** The executor retries a failed step once, with the error message in its request (for example "Dates must be YYYY-MM-DD" after it passed a timestamp), because a retry is one short request and a replan is a full planner request. If the step still fails, or returns nothing, the planner gets the steps done so far with their results and writes only the rest. At most two replans; in the 128 answers of the four main designs, the plans replanned twice in all.
*Why not the others:* B: the steps already done are kept, and the planner writes only the rest. C: an error is retried and can trigger a replan. D: replans are capped at two, and the done steps are not rewritten.

**9. B.** ReWOO's worker is a tool, not a model request: the plan names every call with placeholders, and code fills them in. Our `plan_fill` does the same, so a whole question costs two model requests (plan and answer) instead of `plan`'s median of 7. The 159 executor requests disappear, and with them 130,304 tokens (234,804 − 104,500): less than half the tokens, and 776 seconds instead of 1,450. The price was the chains, which only the thinking planner could plan this way.
*Why not the others:* A: the planner's prompt is about as long; the difference is the requests that are no longer sent. C: our server answers one request at a time; nothing ran at the same time. D: `plan_fill` answered all 32 questions.

**10. C.** The thinking planner samples (temperature 0.6, top-p 0.95, the model card's settings), so two runs of it can differ even without any effect of thinking. `plan_t06` keeps everything of the plan without thinking but samples its planner the same way. If `plan_t06` moves as much from run to run as `plan_think`, the changes are randomness, not thinking. In our runs, the sampled planner without thinking got 5 and 8 of the 10 multi questions, so the thinking planner's 5, 5 and 4 are no clear loss; on the easy questions, the thinking planner's 9, 8 and 9 against 7 and 7 are an effect of thinking (fewer empty plans), not of sampling.
*Why not the others:* A: sampling does not make the planner faster. B: temperature 0 works with structured output; `plan` used it. D: the plans of `plan_t06` are sampled, not random; it tests the planner, not the executor.

### Answers: interview questions

#### 1. Compare ReAct with plan-and-execute.

- **ReAct** (Yao and others, 2022) decides one step at a time: a thought, an action (a tool call), an observation (its result), and again, until a final answer. The model reads the whole conversation at every step, so it can react to every surprise at once, but each step costs a full request that re-reads everything before it.
- **Plan-and-execute** decides once: a **planner** writes the whole list of steps before anything runs, an **executor** carries them out, and **replanning** asks the planner again when a step fails or finds nothing. A last request writes the answer. The papers behind it: Plan-and-Solve (fewer missing steps), ReWOO (a worker that is code and placeholders like `#E1`, about 5 times fewer tokens on HotpotQA) and LLMCompiler (independent calls at the same time, up to 3.7 times faster).
- **What we measured** (Qwen3-8B, 32 questions from one lookup to chains of 12 dependent calls): both right on 26 of 31 by the check. ReAct got all 12 chains right and was the cheapest (630 s and 226,069 tokens for everything); the plan took 1,450 s, because our executor asked the model at every step (159 of 224 requests) and ran one request at a time. The plan won on questions with several parts (it planned the third count that ReAct forgot); it lost where its planner wrote an empty plan for a rule question and the answer was invented.
- **When to choose which:** ReAct when each step depends on what the last one found, or when you cannot list the steps in advance; plan-and-execute when the steps can be listed up front, when a cheap worker (code, or a small model) can do them, or when independent steps can run at the same time. In both, check the plan or the answer in code for the parts of the question it must cover.

#### 2. Would you route the planning step to a reasoning model and the rest to a small, fast model?

- **The idea:** pay for reasoning only where a mistake is expensive and hard to notice later, the plan, and send the narrow, checkable steps (filling in a tool call's arguments, writing an answer from given facts) to a small, fast, cheap model. With a hybrid model such as Qwen3, "the reasoning model" is one switch per request (`enable_thinking`), so the planning half needs no second model.
- **What thinking bought for the plan:** it depended on how hard the plan was. For plans written as tasks in words, nothing on the chains (12 of 12 either way), fewer empty plans on rule questions (easy questions 9, 8, 9 of 9 against 7), and nothing on multi-step questions (5, 5, 4 of 10 against 5 to 8). For plans with exact references (`#E4.bought`), everything: chains from 1 to 10 of 12. The price: the planner about four times slower (median 17.5 s instead of 2.1 s even on easy questions), and 22.9 seconds to plan nothing for "Hello".
- **What the small model did with the rest:** Qwen3-1.7B carried out Qwen3-8B's plans and wrote the answers in half the time (436 s instead of 875), but got 16 of 31 right instead of 26: 26 refused tool calls, and answers that recited the whole reward table or named the wrong order. As a whole agent it got 7 of 31.
- **So:** I would route by question before routing by role: no planner and no thinking for one-lookup questions, thinking for plans that must be exact, and a small model only for steps where it passes an eval of that very step. The pattern "large model plans, small models execute" is sound, but the executor's step must be narrow enough for the small model, and you only know that by measuring it.

#### 3. When should a plan-and-execute agent replan?

- **On an error** that a retry does not fix: our executor first retries a failed step once with the error message (a timestamp passed where a date was wanted), because a replan is a full planner request, and only then replans.
- **On an empty result**: a lookup that finds nothing, a search with no pages. The plan was written on the assumption that it would find something, so the rest of the plan may be wrong.
- **On a result the plan did not expect**: an order that was never delivered, when the next step counts days to its delivery date. Our code catches errors and empty results; a result of the wrong kind usually shows up as an error at the next step.
- **What it costs:** one planner request each time, with the steps done so far and their results; with thinking on, that is a minute or more on our server. So cap it (ours: two replans), and keep the steps done so far, so that the planner writes only the rest.
- **What we saw:** in 128 answers of the four main designs, the plans replanned twice in all; most trouble was fixed by the retry. The bigger risk was the opposite: a plan that was wrong from the start without any step failing (an empty plan), which no replanning rule catches.

#### 4. How do you switch thinking on for one request, and how does it work with structured output and tool calls?

- **The switch:** on vLLM (and now on our server) the request carries `"chat_template_kwargs": {"enable_thinking": true}`. Qwen3's chat template then ends the prompt with `<|im_start|>assistant\n` instead of an empty thinking block, and the model starts with `<think>`. A request without the field builds exactly the old prompt.
- **The answer:** the reasoning comes back apart, in `message["reasoning"]` (vLLM's name today; it was `reasoning_content`), and the answer in `message["content"]`. `usage.completion_tokens_details.reasoning_tokens` says how many of the answer's tokens were thinking; they are paid for like the rest.
- **Sampling:** Qwen3's model card asks for temperature 0.6, top-p 0.95, top-k 20 with thinking, and warns against greedy decoding ("endless repetitions"). So answers change from run to run.
- **Structured output:** a JSON grammar from the first token would forbid `<think>`. So the grammar waits until `</think>`, then starts (vLLM: constraints start "after the first reasoning-end prefix"). Our planner thinks freely, then writes a plan of an exact shape.
- **Tool calls:** read from the content only; a `<tool_call>` inside the thinking is a thought (vLLM: "tool calling only parses functions from the `content` field, not from the `reasoning`"). A forced call is not prefilled any more: the model thinks first, and the call starts after `</think>`.

#### 5. ReWOO and LLMCompiler claim large savings against ReAct. Where do the savings come from, and did you see them?

- **ReWOO's savings** come from not re-reading. ReAct sends the whole growing conversation at every step; ReWOO's planner writes every call at once, with placeholders for results not yet known (`#E1`, `#E2`), its workers are tools that code fills in, and one Solver reads everything at the end: "5x token efficiency" on HotpotQA.
- **LLMCompiler's savings** come from running independent calls at the same time: its planner writes a graph of which call needs which, and every call whose inputs are ready is sent at once: up to 3.7 times less waiting.
- **What we saw:** neither, with our first plan-and-execute. Its executor asked the model to fill in each step's arguments (159 requests, 166,388 tokens), so it read about as much as ReAct, and our server answers one request at a time, so nothing ran in parallel (and a chain of orders has nothing independent to run). A second design, `plan_fill`, made the worker code, ReWOO's way: its planner wrote every argument with placeholders such as `#E1.delivered`. Then the savings appeared: 104,500 tokens for all 32 questions against 234,804, and 776 seconds against 1,450. But without thinking the planner got the placeholders of the chains wrong (1 of 12 right); with thinking, 10 of 12, at four times the time.
- **The lesson:** the savings are real, but they come from specific choices (a code worker, parallel calls, a planner that writes exact arguments), not from "planning" as such, and they depend on tasks whose steps can be written before any result is known.

<!-- nav:start -->
**Previous:** [160 · Tools the model uses correctly](160-tools-the-model-uses-correctly.md) · **Next:** [162 · The data agent, version one](162-the-data-agent-version-one.md) · [Phase 14: From chat to agent](README.md) · [Roadmap](../../ROADMAP.md)

**Next milestone:** *The assistant asks your own model about a delivery.* (The agent asks a model, in 2 iterations)
<!-- nav:end -->
