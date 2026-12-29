# 156 · The agent loop from scratch

`AI` · `Build` · [Phase 14: From chat to agent](README.md) · 30 minutes

**Goal:** turn one round of function calling into an agent. Write the agent loop in plain Python, with no framework: ask the model, run the tools it asks for, show it the results, and repeat until it answers without asking for a tool. Run it on the question that one round got wrong in 'Function calling' (the made-up "1% discount per day"), print every step, and measure on 30 questions how often one round and the loop end with the right answer, and what the loop costs in steps, tokens and seconds.

**You will learn:** what an agent, an agent loop, a step, an observation and a final answer are; what makes a system **agentic** (the model chooses the next step, the control flow); Anthropic's line between workflows and agents, in its own words; what the orchestrator is; the loop of the paper of the phase, ReAct (thought, action, observation); why every step costs more than the one before; what one round does when it is forbidden to call a tool it needs; and what the loop leaves to the next pages (limits, failing tools, traces).

**Words you need first:**

- **Terminal:** the text window where you type commands. All commands on this page run in the project folder, `~/orbit`.
- **The model server:** our program that keeps the language model **Qwen3-8B** loaded on a graphics card and answers requests in the shape of OpenAI's API (`src/orbit/serving/llm_server.py`). It is **stateless**: it keeps nothing between two requests, so every request carries the whole conversation ('Messages, roles and the context window').
- **Tool, tool call, tool result:** a **tool** is a function of our program that the model may ask us to run, described by a name, a description and a schema of its arguments; a **tool call** is the model's request to run one; the **tool result** goes back to the model in a message with the role `tool` ('Function calling').
- **One round:** `ask_with_tools()` of 'Function calling': send the question with the tools; if the model asks for calls, run them, send the results back with `tool_choice: "none"` (no more calls allowed), and take the text it writes. **`tool_choice`** is the request field that says whether the model may call a tool (`"auto"`), must not (`"none"`) or must (`"required"`).
- **The three Orbit tools** of 'Function calling': `search_handbook` (keyword search in Orbit's rule book, `docs/handbook/`), `order_status` (one order from the shop's database, read only) and `days_between` (the days from one date to another).

> **From Ines, product manager of the assistant:** Yesterday's demo told a customer that the handbook gives "a 1% discount for each day late". No such rule exists: the assistant looked the order up, and then it was not allowed to look anything else up, so it made the rule up. Customers ask questions that need two or three lookups in a row, one after the other. I want the assistant to keep looking until it has what it needs, and I want to see every step it took, so that I can trust the answer or see where it went wrong.

## How to use this page

Everything for this iteration is on this one page. Work from top to bottom, and do not look at the answers before you have answered.

| Step | What you do | Time |
|---|---|---|
| [Quiz before](#quiz-before) | Answer 10 questions about earlier iterations, then check them | 5 min |
| [Theory](#theory) | Read the ideas behind this iteration | 5 min |
| [Practice](#practice) | Read the loop, run it step by step on real questions, compare it with one round | 10 min |
| [Quiz after](#quiz-after) | Answer 10 questions about what you did, then check them | 5 min |
| [Interview questions](#interview-questions) | Answer two out loud, then compare with the model answers | 5 min |
| [Finish](#finish) | Write down your scores and what you measured, and save your work | 2 min |
| [Answers](#answers) | All the answers, at the end of the page | |

## Quiz before

All 10 questions come back to what earlier iterations taught. Most are about what the loop stands on: one round of function calling ('Function calling'), a loop that our code controls (the repair loop of 'Text-to-SQL, version one'), why reading grows with every turn ('Messages, roles and the context window'), when a retry is safe ('A client that survives errors') and what thinking costs ('Thinking models and choosing a model'). Three come from further back: waiting versus calculating ('Threads, processes and async'), questions that need two sources ('Documents or database?') and tests that are checked by planting bugs ('Tests for machine learning code'). Each one is marked *review* with the iteration it comes from. Write your answer on the **Your answer** line under each question, or run `uv run python scripts/quiz.py 156` to answer by clicking. Answer all 10 first, and only then check them in [Answers: quiz before](#answers-quiz-before) at the end of this page.

A few words used below: a **token** is a small piece of text that the model reads and writes as one unit; the **model server** is our program that runs Qwen3-8B and answers requests in the shape of OpenAI's API; a **tool** is a function of our program that the model may ask us to run.

**1.** *(review: 'Function calling')* In `ask_with_tools()` (one round of function calling), after the tools the model asked for have run, the second request is sent with `tool_choice: "none"`. What does that do?

- A. It lets the model call more tools if it still needs them
- B. It removes the tool descriptions from the prompt to save tokens
- C. It forbids any further call, so the model must answer in text from the results it has: the round ends after at most one batch of calls and two requests
- D. It asks the server to run the remaining tools by itself

**Your answer:**

**2.** *(review: 'Function calling')* The order tool raises an exception inside `call_tool()` (for example, the database is unreachable). What happens?

- A. `call_tool()` catches it and returns `(False, '{"error": "order_status failed: ..."}')`; that text goes back to the model as the tool result, and the program keeps running
- B. The program stops with the exception, and the conversation is lost
- C. The model server notices the exception and retries the tool
- D. The call is dropped quietly, and the model is never told

**Your answer:**

**3.** *(review: 'Function calling')* An answer of our server ends with `"finish_reason": "tool_calls"`. What does that tell the client?

- A. The server has already run the tools, and their results are in `content`
- B. The answer was cut at `max_tokens` in the middle of a call
- C. The model refused to answer the question
- D. The model ended its answer on its own with one or more tool calls in `message.tool_calls` (its `content` may be null), which the client should run and answer

**Your answer:**

**4.** *(review: 'Text-to-SQL, version one')* In text-to-SQL version one, PostgreSQL (the database) refuses the model's query. Who decides that the model gets another try, and how many tries are there at most?

- A. The model decides by itself how often to try
- B. Our code: it sends the error back to the model and asks for a new query, up to three tries in all (the first query and up to two repairs); the model only writes queries
- C. PostgreSQL repairs the query and runs it again
- D. Nobody: there is one try, and a refused query ends the question

**Your answer:**

**5.** *(review: 'Messages, roles and the context window')* Every request carries the whole conversation, so the model reads the old messages again with every turn. When each turn adds about the same number of tokens, how does the total reading grow if the conversation has twice as many turns?

- A. It stays the same
- B. About twice as much
- C. About four times as much: it grows with the square of the number of turns
- D. About eight times as much

**Your answer:**

**6.** *(review: 'A client that survives errors')* A call to our model is an HTTP `POST`, and a `POST` is not idempotent in general (doing it twice may be worse than doing it once). Why did that page call a retry of a model call safe, and when would that change?

- A. Because the server deletes the first answer when the second request arrives
- B. Because `POST` requests are never repeated by the network
- C. Because a call to our model changes nothing on the server: a retry costs one more answer (time on the card, money on a paid service). It changes when a model call does something, such as sending an email or a refund through an agent
- D. It is never safe, so `ModelClient` never retries

**Your answer:**

**7.** *(review: 'Thinking models and choosing a model')* How do model services charge for thinking tokens (the reasoning a thinking model writes before its answer)?

- A. Not at all, because the thinking is hidden
- B. As input tokens, at the lower price
- C. A fixed fee per question, whatever the length
- D. As output tokens, even when you never see them; they also add waiting time: 790 thinking tokens added about 53 seconds before the answer on our card

**Your answer:**

**8.** *(review: 'Threads, processes and async')* An agent spends most of its time waiting: for the model server's answer over the network, and for the database. Which kind of work is that, and what would show it?

- A. CPU-bound work: the processor calculates all the time
- B. I/O-bound work: the program waits for input and output, and "cores busy" (processor seconds divided by clock seconds) stays far below 1
- C. Memory-bound work: the program runs out of memory
- D. GPU-bound work on our side of the connection

**Your answer:**

**9.** *(review: 'Documents or database?')* That page sorted questions by where their answer lives: documents, database, both or neither. What does a question of the kind **both** need?

- A. A rule from the handbook and numbers from the tables, often in an order (the rule feeds the query), so a router that picks one tool cannot answer it
- B. Two searches of the handbook with different words
- C. Two SQL queries that are added together
- D. A question that is asked twice

**Your answer:**

**10.** *(review: 'Tests for machine learning code')* "A test that never fails proves nothing." What does **mutation testing** do about it?

- A. It runs every test twice to find flaky ones
- B. It plants realistic bugs in the code on purpose, one at a time, runs the tests, and lists the bugs that no test noticed (the ones that **survive**)
- C. It writes new tests automatically from the code
- D. It measures how many lines of code the tests run

**Your answer:**

**Done?** Check yourself in [Answers: quiz before](#answers-quiz-before), then come back and read the theory.

## Theory

Why one round is not enough, the loop that fixes it, what makes a system agentic, the loop of the ReAct paper, what each step costs, and what we measured. Every number below was measured on our server, Qwen3-8B in fp16 on one Tesla V100, at temperature 0 (the model always takes its most likely next token), with the three Orbit tools of 'Function calling'. Every new word is explained the first time it appears.

**Quick reminder.** A language model writes text, one **token** (a small piece of text) at a time. With **function calling**, it can also write a **tool call**: a request to run one of our functions (a **tool**), with a name and **arguments** (the values the function needs) as JSON text. Our code runs the function and sends the **tool result** back in a message with the role `tool`. The model never runs anything itself.

### 1. One round is not enough

'Function calling' ended with a failure. The question "Was order 001c85b5f68d2be0cb0797afc9e8ce9a late, and what does the handbook say Orbit gives for a late delivery?" needs two tools. In one round, the model asked only for `order_status`. The second request came with `tool_choice: "none"`, so it could not search, and it wrote "for each day late, the customer is entitled to a **1% discount**". The handbook says nothing of the kind.

Some questions are worse: the second call **depends on** the result of the first. "How many days late was order 001c85b5f68d2be0cb0797afc9e8ce9a?" needs `order_status` first (to learn that the order was promised for 2017-12-14 and delivered on 2017-12-22), and only then `days_between("2017-12-14", "2017-12-22")`. The model cannot ask for both at once: before the first result comes back, it does not know the dates. Calls that must come one after the other, because each needs what the one before gave back, are a **chain**.

We measured what one round does with such questions. On this one, after the order's dates came back, the model wrote "Let me calculate the days between these dates." and then, forbidden to write a call, it wrote the word " touchdowns" again and again, about 160 times, until the length limit (`max_tokens`, 400 tokens) cut it off. Kept from the token it wanted (`<tool_call>`), it escaped into nonsense, the same escape that 'Structured output' and 'Function calling' saw when a grammar or a ban stood in the way. Of 6 questions that need a chain, one round got 1 right.

Picture the well-read colleague from 'Function calling', in a room with no phone. You slide questions under the door; they may slide out a form, "please look this up", and you slide the result back. One round means: one batch of forms, then they must answer, finished or not. The fix is easy to say: let them send another form after reading the first answer, as many times as they need. That is the agent loop.

### 2. The agent loop

An **agent** is a program in which the model chooses the next step: which tool to call, with what, and when it has enough to answer. Our code only carries out those choices. The **agent loop** is the code that makes this possible:

1. Send the conversation and the tool descriptions to the model, with `tool_choice: "auto"` (the model decides between calling and answering).
2. If the answer asks for tool calls: keep the model's message exactly as it came, run every call, add one tool message per call to the conversation, and go back to 1.
3. If the answer is text without calls: that text is the **final answer**. Stop.
4. A guard: if the model has not answered after a fixed number of requests (`max_steps`), stop anyway, with no answer.

One pass through it, one request to the model plus the tools it asked for, is a **step**. A question answered at once takes one step; the chain question above takes three (look up the order, count the days, answer). What the model sees after it acts, here the tool results, is its **observation**: the word comes from research on agents that act in a world, where an agent "observes" what its action changed.

The loop is [`src/orbit/agent/loop.py`](../../src/orbit/agent/loop.py). As this page writes it, its function `run_agent()` is 37 lines of code without the comments and docstrings ('Knowing when to stop' adds the stopping rules to it later, so the file grows), and this is its heart:

```python
for _ in range(max_steps):
    # 1. Ask the model, with the conversation so far and the tools. "auto": it decides.
    started = time.perf_counter()
    reply = post("/v1/chat/completions", {"messages": messages, **extra, **settings})
    message = reply["choices"][0]["message"]
    step = Step(message.get("content"), usage=reply.get("usage", {}))
    step.seconds = time.perf_counter() - started
    run.steps.append(step)
    calls = message.get("tool_calls") or []

    # 3. No call: the model has answered. This is the final answer.
    if not calls:
        messages.append({"role": "assistant", "content": message.get("content") or ""})
        run.answer = message.get("content")
        return run

    # 2. Calls: keep the model's message as it came, run each call in order, add its result.
    messages.append({"role": "assistant", "content": step.text, "tool_calls": calls})
    started = time.perf_counter()
    for call in calls:
        name, arguments = call["function"]["name"], call["function"]["arguments"]
        ok, content = call_tool(name, arguments, by_name)
        messages.append({"role": "tool", "tool_call_id": call["id"], "content": content})
        step.calls.append(ToolUse(name, arguments, ok, content))
    step.tool_seconds = time.perf_counter() - started

# 4. The guard: max_steps requests and still no final answer. Stop, with no answer.
return run
```

Four things to notice:

- **The model decides when to stop.** Nothing in the loop counts the tools or checks the question. The only signal is the shape of the answer: calls mean "I need more", text means "I am done".
- **Every request carries everything.** The server is stateless, so the conversation grows by one assistant message and one tool message per call at every step, and the whole of it goes out again. Part 6 shows what that costs.
- **Results go back in the order of the calls.** Qwen3's chat template (the recipe that turns the messages into the text the model reads) does not write the ids of the calls, so the model pairs results with calls by their order ('Function calling').
- **Nothing crashes.** `call_tool()` from [`tools.py`](../../src/orbit/agent/tools.py) turns every failure (an unknown tool, arguments that do not fit the schema, an exception inside the tool) into a short error message, and the loop sends it to the model like any other result. The model reads it and can try again. 'When tools fail' builds on this.

No framework is needed: a framework such as LangGraph or the OpenAI Agents SDK runs the same loop, with more around it (limits, memory, traces, many agents). Writing it once by hand makes it clear that nothing magic happens inside them.

### 3. Steps, and what each one records

`run_agent()` returns an `AgentRun`: the final answer (or `None` if the guard stopped it), the whole conversation, and the list of steps. Each `Step` records what the model wrote besides its calls (`text`), the calls with their results (`calls`, each with `ok`: did it work?), the token counts the server reported (`usage`), and two times: the model's request (`seconds`) and running the tools (`tool_seconds`). On the question that one round got wrong:

```
--- step 1: 503 tokens read, 47 written, 4.5 s
  [model asks]   order_status({"order_id": "001c85b5f68d2be0cb0797afc9e8ce9a"})
  [tool result] {"status": "delivered", "bought": "2017-11-24 19:19:18", "promised": "2017-12-14 00:00:00", ...
--- step 2: 644 tokens read, 23 written, 1.4 s
  [model asks]   search_handbook({"query": "late delivery compensation"})
  [tool result] {"pages": [{"page": "delivery-and-late-deliveries.md", "text": "# Delivery promise and late ...
--- step 3: 2633 tokens read, 44 written, 3.1 s
  [model asks]   days_between({"start": "2017-12-14", "end": "2017-12-22"})
  [tool result] 8
--- step 4: 2691 tokens read, 103 written, 6.5 s
  [final answer] The order 001c85b5f68d2be0cb0797afc9e8ce9a was delivered 8 days after the promised date. ...
                 Since this order was late by 8 days, you would be eligible for the compensation of the
                 delivery fee as Orbit Credit, plus a R$ 20 discount code.
--- 4 steps, 6688 tokens, 15.7 s in all
```

The loop fixed the invented rule: after the order came back, the model asked for the handbook on its own, then counted the days with the tool instead of in its head, and answered with the real rule for 4 to 10 days late (the delivery fee back as Orbit Credit, plus a R$ 20 discount code). Nobody told it the order of the steps.

Read the answer closely and you find a wobble: it first quotes the rule for "1 to 3 days" and then applies the rule for 4 to 10 days. The loop gives the model the facts; it does not make the model read them perfectly. That is why the steps are kept: they are the evidence that lets Ines check an answer, and they are what the later pages build on. 'Knowing when to stop' adds limits on time and tokens to the same loop, 'When tools fail' uses the `ok` of every call, and 'See what the agent did: tracing' saves the steps of every run and shows them as a timeline.

### 4. What makes a system agentic

The interview question "what makes a system agentic?" has a short answer: **who decides the next step**. The order in which a program's steps run is its **control flow**. In an ordinary program, the programmer wrote it in advance: first this, then that, if X then Y. A system is **agentic** to the degree that the model chooses the control flow: which tool comes next, how many steps there are, and when to stop.

Anthropic's essay *Building effective agents* (Erik S. and Barry Zhang, December 2024) draws the line in two sentences. "**Workflows** are systems where LLMs and tools are orchestrated through predefined code paths." "**Agents**, on the other hand, are systems where LLMs dynamically direct their own processes and tool usage, maintaining control over how they accomplish tasks." (An **LLM** is a large language model, such as Qwen3-8B.) Both are "agentic systems" in its words. It also says what agents usually are, in practice: "LLMs using tools based on environmental feedback in a loop". Simon Willison, who collected many definitions, settled in 2025 on one sentence: "An LLM agent runs tools in a loop to achieve a goal."

The course already built several steps on that scale, and it helps to place them:

| What we built | Who decides the next step | Workflow or agent? |
|---|---|---|
| Grounded answers of the RAG phases: search, then answer | Our code: always search, then always answer | Workflow |
| The router of 'Documents or database?' | The model picks one path, once; our code fixed everything after | Workflow (routing) |
| The repair loop of 'Text-to-SQL, version one' | Our code: on an error, try again, at most three tries | Workflow with a loop |
| One round, `ask_with_tools()` | The model picks the tools of one batch; our code forces the answer after it | A small step toward an agent |
| `run_agent()` | The model picks every tool, the number of steps and the moment to stop | Agent |

The repair loop is a loop, but not an agent: our code decided when to try again and how often. In `run_agent()` the code decides nothing about the question; the model does. What stays in code is the **orchestrator**: the part that sends the requests, runs the tools, keeps the conversation and enforces the guard. Our orchestrator is `run_agent()`, plain code that obeys the model's choices. (The word has a second use. In Anthropic's pattern "orchestrator-workers", the orchestrator is itself a model: "a central LLM dynamically breaks down tasks, delegates them to worker LLMs, and synthesizes their results". Say which one you mean.)

An agent is more than the model. The essay calls its basic building block "an LLM enhanced with augmentations such as retrieval, tools, and memory". The parts, with where each one lives in Orbit:

- **The model**, which decides (Qwen3-8B behind our server).
- **The tools**, with their descriptions, which the model reads like instructions ([`tools.py`](../../src/orbit/agent/tools.py), and the three Orbit tools in [`scripts/function_calling_demo.py`](../../scripts/function_calling_demo.py)).
- **The orchestrator**, the loop itself (`run_agent()`).
- **Memory**: within one run, the growing conversation is the agent's short-term memory; anything kept between conversations is long-term memory (later in the course).
- **Instructions**: the system prompt (here none yet; the data agent of 'The data agent, version one' gets one).
- **Limits and guards**: `max_steps` today; time, tokens and loop detection in 'Knowing when to stop'; permissions (our order tool can only read, as `orbit_reader`).
- **Records and checks**: the steps (traces in 'See what the agent did: tracing') and evals (measured question sets, as in part 7).

Agentic is not better by itself. The same essay warns: "The autonomous nature of agents means higher costs, and the potential for compounding errors", and recommends "finding the simplest solution possible, and only increasing complexity when needed". The next page, 'Workflow or agent?', measures exactly that trade.

### 5. The loop of the ReAct paper

The paper of the phase is *ReAct: Synergizing Reasoning and Acting in Language Models* (Shunyu Yao, Jeffrey Zhao, Dian Yu, Nan Du, Izhak Shafran, Karthik Narasimhan and Yuan Cao; arXiv 2210.03629, 2022; published at ICLR 2023, a large conference on machine learning). It came out before chat models had function calling, and it gave the loop its classic shape.

The setup: at every time step an agent receives an **observation** from its environment (the world it acts in) and takes an **action**. ReAct's idea, in the paper's words: "we augment the agent's action space to Â = A ∪ L, where L is the space of language." Read it out loud: "the new set of things the agent can do, A-hat, is the old set of actions, A, together with (∪, 'union') all of language, L". An action in language is a **thought**, which "does not affect the external environment, thus leading to no observation feedback". It only adds to the agent's own context, to plan, to track progress or to handle a surprise.

So a ReAct trajectory (the record of one task) alternates three kinds of line. For a question about Wikipedia, the actions were `search[entity]` (the first sentences of a page), `lookup[string]` (the next sentence that contains a word) and `finish[answer]`, which "would finish the current task with answer". The shape of a trajectory (the content here is made up; the paper's appendix has real ones):

```
Thought 1   I need to find X, then look up Y on its page.
Action 1    Search[X]
Observation 1  X is ...
Thought 2   The page does not say Y; I should look up ...
Action 2    Lookup[Y]
Observation 2  ...
Action 3    Finish[the answer]
```

The model was PaLM-540B, prompted with a few written examples of such trajectories, and our code's job was played by a small program that read each `Action` line, ran it, and pasted the result in as the next `Observation`. In the abstract, ReAct beat imitation and reinforcement learning methods on two decision-making benchmarks "by an absolute success rate of 34% and 10%" (ALFWorld, a text game of household tasks, and WebShop, a simulated online shop), and on question answering it "overcomes issues of hallucination and error propagation prevalent in chain-of-thought reasoning", because the facts came from the search, not from memory.

Our loop is the same loop with today's parts:

| ReAct (2022) | Our loop (2026) |
|---|---|
| An `Action` line written as text, read by a parser | A tool call in `tool_calls`, with arguments as JSON that `call_tool()` checks |
| `Observation` pasted into the prompt | A message with the role `tool` |
| `Finish[answer]` | An answer without tool calls: the final answer |
| `Thought` lines written before actions | Text next to the calls, in `content`, if the model writes any; or the model's hidden thinking |

One difference showed up in our runs: **Qwen3 wrote no thoughts.** In 14 steps with calls on the chain questions, its `content` was empty every time: with thinking switched off (our server always calls the template with `enable_thinking=False`), it went straight from question to action. The steps show what it did, not why. Whether a written plan or switched-on thinking helps is the topic of 'Think first or act first?'.

### 6. Every step costs more than the one before

Each step sends the whole conversation again, and the conversation grows with every step. The tokens the model reads in one run are

```
tokens read = p1 + p2 + ... + pn
```

Read it out loud: "the prompt tokens of step 1, plus those of step 2, and so on up to the last step, n". Each p is at least as large as the one before, because every step adds the model's call and the tool's result. If every step adds about the same t tokens to a first prompt of s tokens, the sum is n × s + t × n × (n − 1) ÷ 2, the formula of 'Messages, roles and the context window': twice as many steps, about four times as much reading.

Worked example, the run of part 3: the four steps read 503, 644, 2,633 and 2,691 tokens, so tokens read = 503 + 644 + 2,633 + 2,691 = 6,471. The model wrote 47 + 23 + 44 + 103 = 217 tokens. Together 6,688, the number the run printed. The jump at step 3 is the handbook search: it returned two whole pages, almost 2,000 tokens, and every later request carried them again. A big tool result is paid for on every remaining step, which is why short tool results matter as much as short descriptions.

The time follows the same pattern: 4.5 + 1.4 + 3.1 + 6.5 = 15.5 s for the model, plus a fraction of a second for the tools. Each step is a full request, so a question that needs four steps takes about four requests' worth of time.

### 7. What we measured

[`scripts/agent_loop_demo.py`](../../scripts/agent_loop_demo.py) asks 30 questions twice, once with one round (`ask_with_tools()`) and once with the loop (`run_agent()`, at most 8 steps). The questions are the 24 of 'Function calling' (6 for the handbook, 5 for one order, 3 for date arithmetic, 4 that need two calls at once, 6 that need no tool) and 6 new ones that need a chain, each checked in the database first (for example, order 0030d783... was bought on 2017-11-24 and delivered on 2018-01-06: 43 days). A final answer counts as right when it contains the expected fact ("8 days", "43 days", "cancel" for the rule of more than 10 days late, ...); 27 of the 30 questions have such a fact. Three runs at temperature 0 (practice, step 5):

| Measured (3 runs at temperature 0) | One round | The loop |
|---|---|---|
| Final answer has the expected fact, 27 questions | 21 of 27 | **27 of 27** |
| of them: the 6 that need a chain | 1 of 6 | **6 of 6** |
| of them: the 4 that need two calls at once | 3 of 4 | 4 of 4 |
| of them: the 17 that need one call or none (handbook 6, order 5, days 3, no tool 3) | 17 of 17 | 17 of 17 |
| Steps (requests to the model) per question: median, and the most | 2, at most 2 | 2, at most 4 |
| Tool calls per question, median | 1 | 1 |
| Tokens per question (read and written, all requests added up), median | 1,270 | 1,289 |
| Seconds per question, median | 6.87 s | 6.75 s |
| The 10 questions that need two or more calls: steps, calls, tokens, seconds (medians) | 2, 1, 1,465, 13.48 s | 3, 2, 2,262, 14.50 s |
| Failed tool calls; runs stopped by the guard | 0; 0 | 0; 0 |
| Calls for the 6 questions that need no tool (18 answers) | 0 | 0 |

The counts were the same in all three runs. The medians are over 90 answers per way (30 for the row of the questions with two or more calls).

What the numbers say:

- **The loop fixed every miss of one round, and broke nothing.** 27 of 27 against 21 of 27, in every run. The 17 questions that need one call or none were answered right both ways.
- **How one round failed the chain questions** (the answers are in the run's output): two ended in " touchdowns" until `max_tokens`; one wrote a handbook call as plain text into its answer (`{"name": "search_handbook", ...}</tool_call>`), which nobody runs, and stopped there; one invented another rule that does not exist ("a compensation of 10% of the order value"); one counted the days in its head and said 8 where the truth is 9. Only the comparison of two orders came out right: two lookups at once, and 21 − 2 = 19 counted in its head.
- **The loop costs almost nothing where it is not needed.** On a question that needs one call, it takes the same two requests as one round (call, then answer), so the medians over all questions are nearly equal: 1,289 against 1,270 tokens, 6.75 against 6.87 s. The model stops when it has what it needs.
- **Where it is needed, it costs tokens.** On the 10 questions that need two or more calls, the loop took a median of 3 steps and 2,262 tokens, 54% more than one round (2,262 ÷ 1,465 ≈ 1.54), because every step re-reads the growing conversation (part 6). The time was about the same, 14.50 against 13.48 s, because one round's failures were slow too: writing 400 tokens of " touchdowns" took most of a 26.6-second round. A wrong answer is not even cheap.
- **Nothing ran away.** The most steps were 4, the guard of 8 never fired, no tool call failed, and no question that needs no tool got a call.
- **The limits of this test.** 30 questions, one model, temperature 0, and a fact check that looks for words in the answer (it would pass "weapons" even if the model never searched, as 'Function calling' saw). 'The data agent, version one' measures the loop with real tools on a larger, harder set.

### 8. What the loop leaves for later, and how to check outputs inside it

The loop is small on purpose, so the next pages can add to it without rewriting it:

- **Stopping.** The only guard is `max_steps` (8 by default): after 8 requests without a final answer, `run_agent()` returns `answer=None`. In our 90 runs of the loop it never fired. It does not notice the same call asked again and again, a run that takes too long, or one that spends too many tokens. Those rules, and recording why a run stopped, are 'Knowing when to stop'.
- **Failing tools.** A failure comes back to the model as an error message today, and it worked in the tests: wrong arguments, then a tool that raised, then a right call, and the loop went on. Retries with waiting, and tools that must not act twice (a refund), are 'When tools fail'.
- **Traces.** Every step already has its calls, results, tokens and seconds. Saving them per run and showing them as one timeline is 'See what the agent did: tracing'.

**Checking structured output inside the loop.** Two places need a check, and the loop has both. First, the arguments of every call: `call_tool()` reads them with `json.loads()` and checks them against the tool's schema (required arguments, unknown ones, types, allowed values) with `check_arguments()`, and a problem goes back as the tool result, such as `{"error": "Wrong arguments for days_between: missing argument 'end'."}`. The model repairs the call on the next step: the error is its observation. Second, a final answer that must have a fixed shape (for example `{"late_days": 8, "compensation": "..."}`): either give the model a tool named `final_answer` whose schema is that shape, and stop when it calls it (its arguments are checked like any call), or, after the loop, send one more request with `response_format` and a JSON schema, which our server enforces with constrained decoding ('Structured output'; the server refuses `response_format` and `tools` in the same request, so it is a separate request). In both cases, check the result with code, send the problems back, and cap the number of repairs, as the repair loop of 'Text-to-SQL, version one' capped its tries.

### Key terms

| Term | Meaning |
|---|---|
| **Agent** | A program in which the model chooses the next step: which tool to call, with what, and when to stop; the code carries out its choices |
| **Agent loop** | Ask the model; if it asks for tools, run them and send back the results; repeat until it answers without a tool call |
| **Step** | One pass of the loop: one request to the model, plus the tool calls it asked for and their results |
| **Observation** | What the agent sees after it acts; in our loop, the tool results |
| **Final answer** | The first answer of the model that asks for no tool: the text for the user |
| **Agentic system** | A system in which a model decides part of the control flow; Anthropic counts both workflows and agents as agentic systems |
| **Control flow** | The order in which a program's steps run, and who decides it |
| **Orchestrator** | The part that runs the loop: sends the requests, runs the tools, keeps the conversation and the guards (our `run_agent()`); in the orchestrator-workers pattern, a model that hands parts of a task to other models |
| **Workflow** | LLMs and tools "orchestrated through predefined code paths": the steps are written in code in advance |
| **Thought** | In ReAct, an action in language that changes nothing outside and only adds to the agent's context (a plan, a note) |
| **Chain of calls** | Tool calls that must come one after the other, because each needs the result of the one before |
| **max_steps** | The simplest guard of an agent loop: the most requests it may send before it stops without an answer |

### Common mistakes

- Calling any program with a model in it an agent. If your code decides every step, it is a workflow, even when it loops.
- Forcing a text answer after one round and trusting it. Kept from calling, the model invented a handbook rule, or wrote " touchdowns" until the length limit.
- Running a loop with no guard. A model that keeps calling would run forever; at least cap the steps.
- Dropping the model's assistant message, or sending results without their `tool_call_id`, between steps. The next request must carry the calls and their results exactly.
- Letting a failing tool crash the loop. Turn the error into a result the model can read.
- Forgetting that each step re-reads everything. A tool that returns two whole pages is paid for on every later step.
- Trusting the final answer because the tools were right. The model can still misread a correct result (our answer quoted the 1-to-3-day rule before applying the right one): keep the steps and check them.
- Reaching for a framework before you can write the loop. The loop is 37 lines; know what the framework does for you.

### Read more

- Erik S. and Barry Zhang (Anthropic), [*Building effective agents*](https://www.anthropic.com/engineering/building-effective-agents) (December 2024): workflows versus agents, the five workflow patterns, and when to use neither.
- The paper of the phase: Shunyu Yao and others, [*ReAct: Synergizing Reasoning and Acting in Language Models*](https://arxiv.org/abs/2210.03629) (2022, ICLR 2023): thought, action, observation, and the examples of full trajectories in its appendix.
- Simon Willison, [*I think "agent" may finally have a widely enough agreed upon definition to be useful jargon now*](https://simonwillison.net/2025/Sep/18/agents/) (September 2025): "tools in a loop to achieve a goal".
- Lilian Weng, [*LLM Powered Autonomous Agents*](https://lilianweng.github.io/posts/2023-06-23-agent/) (2023): planning, memory and tool use as the parts of an agent, with many early systems.
- OpenAI API docs, [*Function calling*](https://developers.openai.com/api/docs/guides/function-calling): the request and answer shapes that our loop sends again and again.

## Practice

You need **two terminals** (text windows where you type commands): one for the model server, which keeps running, and one for everything else. In both, go to the project folder: `cd ~/orbit`. The order tool reads the shop's database, so PostgreSQL (the database, in its container `orbit-postgres`) must be running too.

### 1. Start the server (1 min)

In the first terminal:

```bash
CUDA_VISIBLE_DEVICES=0 uv run uvicorn orbit.serving.llm_server:app --port 8000
```

(`CUDA_VISIBLE_DEVICES=0`: use only GPU 0, the first graphics card. **uvicorn** is the program that runs the server and listens at door number 8000, the **port**.) Wait for `Application startup complete.`, about 20 seconds.

### 2. Read the loop (2 min)

Open [`src/orbit/agent/loop.py`](../../src/orbit/agent/loop.py). Read the docstring at the top (what the file does, and the words agent, step, observation and final answer), then `run_agent()`. Find the four numbered comments: 1 asks the model, 2 runs the calls, 3 returns the final answer, 4 is the guard. Look at what is **not** there: no `if` about the question, no list of which tool comes after which. The only decision in the code is "did the answer ask for tools?".

Then look at `Step` and `AgentRun` above it: the fields that every step records, and the two sums `tokens()` and `seconds()`.

### 3. The question that one round got wrong (2 min)

In the second terminal:

```bash
uv run python scripts/agent_loop_demo.py --ask "Was order 001c85b5f68d2be0cb0797afc9e8ce9a late, and what does the handbook say Orbit gives for a late delivery?"
```

[`scripts/agent_loop_demo.py`](../../scripts/agent_loop_demo.py) uses the three tools of 'Function calling' (it imports them from `scripts/function_calling_demo.py`). `--ask` runs `run_agent()` on one question and prints every step: the tokens the model read and wrote, the seconds, each call and its result, and the final answer. You get the four steps of theory part 3. Compare with the same question in one round, from 'Function calling':

```bash
uv run python scripts/function_calling_demo.py --ask "Was order 001c85b5f68d2be0cb0797afc9e8ce9a late, and what does the handbook say Orbit gives for a late delivery?"
```

One round: one call, then the invented "1% discount". The loop: three calls, and the real rule.

### 4. A chain, and a question that needs no tool (1 min)

```bash
uv run python scripts/agent_loop_demo.py --ask "How many days late was order 001c85b5f68d2be0cb0797afc9e8ce9a?"
uv run python scripts/agent_loop_demo.py --ask "Hi! Who are you?"
```

On our server:

```
--- step 1: 493 tokens read, 47 written, 2.9 s
  [model asks]   order_status({"order_id": "001c85b5f68d2be0cb0797afc9e8ce9a"})
  [tool result] {"status": "delivered", "bought": "2017-11-24 19:19:18", "promised": "2017-12-14 00:00:00", "delivered": "2017-12-22 18:37:40"}
--- step 2: 634 tokens read, 44 written, 2.7 s
  [model asks]   days_between({"start": "2017-12-14", "end": "2017-12-22"})
  [tool result] 8
--- step 3: 692 tokens read, 9 written, 0.6 s
  [final answer] The order was 8 days late.
--- 3 steps, 1919 tokens, 6.4 s in all
--- step 1: 464 tokens read, 38 written, 2.3 s
  [final answer] Hello! I am a helpful assistant designed to provide information and support regarding Orbit's shop, including handbook rules, order statuses, and other related queries. How can I assist you today?
--- 1 steps, 502 tokens, 2.3 s in all
```

The chain takes three steps: the second call uses the dates that the first one returned. The greeting takes one step and no tool: with `tool_choice: "auto"`, the model answers at once when nothing needs looking up, and the loop ends at the first answer without calls.

Now the same chain question in one round:

```bash
uv run python scripts/function_calling_demo.py --ask "How many days late was order 001c85b5f68d2be0cb0797afc9e8ce9a?"
```

```
[assistant asks] order_status({"order_id": "001c85b5f68d2be0cb0797afc9e8ce9a"})
[tool result]    {"status": "delivered", "bought": "2017-11-24 19:19:18", "promised": "2017-12-14 00:00:00", ...}
[assistant] The order was promised to be delivered by December 14, 2017, but it was actually delivered on
December 22, 2017. To calculate the number of days late:
...
Let me calculate the days between these dates.
 touchdowns

 touchdowns
...                                   (158 lines of " touchdowns")
--- 2 requests, 26.6 s; tokens: [{'prompt_tokens': 493, 'completion_tokens': 47, ...},
                                 {'prompt_tokens': 634, 'completion_tokens': 400, 'total_tokens': 1034}]
```

The second request wrote all 400 tokens it was allowed (`completion_tokens: 400`): the model wanted to call `days_between`, `tool_choice: "none"` forbade it, and it escaped into nonsense. The round took 26.6 s, four times the loop's 6.4 s, and gave no answer.

### 5. Measure: one round against the loop (3 min)

```bash
uv run python scripts/agent_loop_demo.py --only chain
```

`--only chain` asks only the 6 chain questions, once with one round and once with the loop (about three minutes). It prints each question whose final answer missed the expected fact, then the counts and the medians:

```
  [one round, chain] How many days late was order 001c85b5f68d2be0cb0797afc9e8ce9a?
      2 steps, 1 calls; answer: 'The order was promised to be delivered by December 14, 2017, ...
  [one round, chain] How many days did order 0030d783f979fbc5981e75613b057344 take from purchase to delivery?
      2 steps, 1 calls; answer: 'The order was purchased on 2017-11-24 and delivered on 2018-01-06. ...
  [one round, chain] How many days before the promised date did order 00010242fe8c5a6d1ba2dd792cb16214 arrive?
      2 steps, 1 calls; answer: 'The order was delivered 8 days before the promised date.'
  [one round, chain] How many days late was order 0032d07457ae9c806c79368d7d9ce96b, and what does ...
      2 steps, 1 calls; answer: 'The order was delivered 12 days late (...). To determine what the customer gets ...
  [one round, chain] Was order 001c85b5f68d2be0cb0797afc9e8ce9a late? If so, by how many days, and ...
      2 steps, 1 calls; answer: 'The order was delivered late. ...
one round, run 1: final answer has the fact 1/6 (chain 1/6)
one round: per question, median over 6 answers: steps 2 (max 2), tool calls 1, tokens 1460, seconds 15.66
...
loop, run 1: final answer has the fact 6/6 (chain 6/6)
loop: per question, median over 6 answers: steps 3 (max 4), tool calls 2, tokens 2262, seconds 10.56
...
loop: failed tool calls 0, stopped by the guard 0, calls without need 0/0
```

How to read it: **final answer has the fact** counts the answers that contain the expected fact ("8 days", "43 days", ...); **steps** are requests to the model; **tokens** are all tokens read and written by all requests of a question; **failed tool calls** counts results with an error; **stopped by the guard** counts runs that reached `max_steps`. (The "0/0" at the end: the chain questions include no question that needs no tool.) On these six, the loop was right 6 times against 1, and even faster in the median (10.56 against 15.66 s), because one round spent its time writing nonsense.

The whole set of 30 questions takes about twelve minutes; `--runs 3` repeats it three times for the timings of the theory's table (about 35 minutes; the counts are the same in every run at temperature 0):

```bash
uv run python scripts/agent_loop_demo.py              # 30 questions, one round and loop, once
uv run python scripts/agent_loop_demo.py --runs 3     # the table of theory part 7
```

Then stop the server with **Ctrl+C** in its terminal.

### 6. The tests (1 min)

```bash
uv run pytest tests/test_agent_loop.py
```

[`tests/test_agent_loop.py`](../../tests/test_agent_loop.py) needs no graphics card, no model and no database. A fake model (`ScriptedModel`) answers with prepared messages, one per request, and checks every request the way the real server would (`ChatRequest` and `check_tool_messages()` from the server), so a conversation the server would refuse fails the test. The 11 tests check: a chain of three steps, that every request carries the whole conversation, one step for a text answer, parallel calls answered in order, failed calls sent back while the loop goes on, the model's text next to its calls, the guard, and the token sums.

### What you built

- [`src/orbit/agent/loop.py`](../../src/orbit/agent/loop.py): the agent loop in 37 lines of code, no framework (the version of this page; later pages of the phase add to it). The model chooses the tools, the number of steps and when to stop; `run_agent()` returns the final answer and every step (calls, results, tokens, seconds), with a `max_steps` guard. Tested with a scripted fake model in [`tests/test_agent_loop.py`](../../tests/test_agent_loop.py).
- [`scripts/agent_loop_demo.py`](../../scripts/agent_loop_demo.py): one question step by step, and the comparison of one round and the loop on 30 questions (the 24 of 'Function calling' and 6 that need a chain).

**For the assistant:** from now on Orbit's assistant can keep looking until it has what it needs. Every later page of the phase uses this loop: 'Knowing when to stop' adds limits, 'When tools fail' handles errors, 'The data agent, version one' gives it the real handbook search and the safe SQL tool, and 'See what the agent did: tracing' saves its steps.

## Quiz after

These questions are about what you built and measured. Write your answer on the **Your answer** line under each question. Answer all 10 first, and only then check them in [Answers: quiz after](#answers-quiz-after) at the end of this page.

Reminder: the **agent loop** asks the model, runs the tools it asks for, sends back the results and repeats until the model answers without a tool call (the **final answer**); a **step** is one request to the model plus the calls it asked for; a **tool call** is the model's request to run one of our functions.

**1.** In `run_agent()`, the model's answer has text and no `tool_calls`. What does the loop do?

- A. It takes that text as the final answer, adds it to the conversation and returns it with the list of steps: the run is over
- B. It asks the model again with `tool_choice: "required"` to make sure no tool was forgotten
- C. It runs every tool once to check the answer
- D. It goes on until `max_steps` is reached

**Your answer:**

**2.** What makes a system **agentic**?

- A. It uses a large language model somewhere
- B. It runs in a loop
- C. The model chooses the control flow (the order of the steps): which tool comes next, how many steps there are, and when to stop; the code carries out its choices
- D. It has more than three tools

**Your answer:**

**3.** How does Anthropic's essay *Building effective agents* tell workflows and agents apart?

- A. Workflows use small models, agents use large ones
- B. In workflows, "LLMs and tools are orchestrated through predefined code paths"; in agents, "LLMs dynamically direct their own processes and tool usage"
- C. Workflows run at night, agents during the day
- D. Workflows have no tools; agents have tools

**Your answer:**

**4.** For "How many days late was order 001c85b5f68d2be0cb0797afc9e8ce9a?", one round failed and the loop answered "8 days" in three steps. Why could one round not do it?

- A. One round cannot use the order tool
- B. The order tool gave different dates in one round
- C. The second call (`days_between`) needs the dates that the first call (`order_status`) returns, so the calls must come one after the other; one round allows one batch of calls and then forces a text answer
- D. One round uses a different model

**Your answer:**

**5.** In one round, after the order's dates came back, the request with `tool_choice: "none"` got "Let me calculate the days between these dates." followed by the word " touchdowns" about 160 times. What happened?

- A. The model wanted to call `days_between`, but the call token was forbidden; it escaped into a nonsense token and repeated it until `max_tokens` (400) cut the answer. Forbidding a call does not give the model a way to answer
- B. The order tool returned the word " touchdowns"
- C. The server mixed up two requests
- D. The temperature was too high

**Your answer:**

**6.** In the ReAct paper, what are a thought, an action and an observation?

- A. Three models that vote on the answer
- B. A thought is language the model writes that changes nothing outside and only adds to its context; an action acts on the environment (such as `search[entity]`); the observation is what comes back; `finish[answer]` ends the task
- C. The three phases of training a model
- D. A thought is a tool call, an action is the final answer, an observation is the user's question

**Your answer:**

**7.** On the chain questions, in how many of the 14 steps with tool calls did Qwen3 write any text (a thought) next to its calls, and why?

- A. In all 14: the server adds the thoughts
- B. In 7 of 14, by chance
- C. In 13 of 14: only the last call had none
- D. In none: with thinking switched off (`enable_thinking=False`), it went straight from the question to the calls, so the steps show what it did, not why

**Your answer:**

**8.** In the four-step run of the late-order question, the model read 503, 644, 2,633 and 2,691 tokens. Why the jump at step 3?

- A. The model started to think at step 3
- B. The tool descriptions are sent only from step 3 on
- C. The handbook search of step 2 returned two whole pages, almost 2,000 tokens, and the server is stateless, so every later request carries them again
- D. The days tool returned a long table

**Your answer:**

**9.** What does `max_steps=8` do in `run_agent()`, and what does it not do?

- A. It stops the loop after 8 requests without a final answer and returns `answer=None`; it does not notice repeated calls, long runs or many tokens (that is 'Knowing when to stop')
- B. It allows at most 8 tool calls in one answer
- C. It makes every answer at most 8 sentences long
- D. It retries a failing tool 8 times

**Your answer:**

**10.** What is the **orchestrator** in our loop?

- A. The model, because it decides
- B. PostgreSQL, because it holds the data
- C. The system prompt
- D. `run_agent()`: the code that sends the requests, runs the tools, keeps the conversation and enforces the guard, while the model makes the choices

**Your answer:**

## Interview questions

After this iteration you can answer these. Pick two, say your answer out loud in under 2 minutes, then compare with the [model answers](#answers-interview-questions) at the end of this page.

A few words appear in almost every question:

- **LLM** (large language model): a program that learned from a huge amount of text to guess the next piece of text, one **token** (a small piece of text) at a time.
- **Tool:** a function of your program that the model may ask you to run; a **tool call** is that request (a name and arguments as JSON), and the **tool result** is what you send back.
- **Agent loop:** ask the model, run the tools it asks for, send back the results, repeat until it answers without a tool call.

### AI engineering

**1. Implement a tool-calling agent loop from scratch.**

*Write the loop on the whiteboard: what goes in each request, what you do with calls, when you stop, what you keep.*

**2. What makes a system agentic?**

*Who decides the next step? Place a few systems on a scale from fixed code to agent.*

**3. What does an agent need besides the LLM?**

*List the parts around the model and what each one is for.*

**4. How do you validate structured output inside a tool loop?**

*Two places: the arguments of every call, and a final answer with a fixed shape. What happens when a check fails?*

**5. What is ReAct, and how does it relate to today's tool calling?**

*Thought, action, observation; and what function calling changed.*

### From the question banks

The folder [questions/](../../questions/) holds three lists of interview questions, with an estimate of how often each one is asked: **AI** (AI engineering), **DE** (data engineering) and **ML** (machine learning engineering). The number is the question's number in its list. This iteration prepares you for the questions below. Ask yourself each one. The last column says where on this page the answer is.

| Bank | Question | Where the answer is |
|---|---|---|
| AI 116 | What makes a system agentic? | [Interview question 2](#answers-interview-questions), [Theory, part 4](#4-what-makes-a-system-agentic) |
| AI 117 | Which components does an agent have besides the LLM? | [Interview question 3](#answers-interview-questions), [Theory, part 4](#4-what-makes-a-system-agentic) |
| AI 151 | Implement a tool-calling agent loop from scratch. | [Interview question 1](#answers-interview-questions), [Theory, part 2](#2-the-agent-loop), [`loop.py`](../../src/orbit/agent/loop.py) |
| AI 152 | Build a tool loop that validates structured output. | [Interview question 4](#answers-interview-questions), [Theory, part 8](#8-what-the-loop-leaves-for-later-and-how-to-check-outputs-inside-it) |
| ML 280 | Agents: ReAct and the tool-use loop. | [Interview question 5](#answers-interview-questions), [Theory, parts 2 and 5](#5-the-loop-of-the-react-paper) |

## Finish

1. Add a row for this iteration to the [progress table](../README.md#progress), with your two quiz scores and the date, for example:

```
| 156 | [The agent loop from scratch](phase-14-agents/156-the-agent-loop-from-scratch.md) | Build | 7/10 | 9/10 | 2027-08-03 |
```

2. Add what you measured to the [scoreboard](../../docs/scoreboard.md), with your own numbers from step 5 of the practice (put the next free number in the first column):

```
| N | 156 · The agent loop from scratch | Qwen3-8B with 3 tools, 30 questions (the 24 of 'Function calling' and 6 that need a chain of calls), temperature 0, 3 runs: final answers with the expected fact, steps, tokens and seconds per question | loop: 27/27 (chain 6/6, two calls 4/4); median 2 steps (most 4), 1,289 tokens, 6.75 s per question; questions with 2+ calls: 3 steps, 2,262 tokens, 14.50 s; guard (8 steps) never fired | one round: 21/27 (chain 1/6, two calls 3/4); 1,270 tokens, 6.87 s; questions with 2+ calls: 1,465 tokens, 13.48 s | `uv run python scripts/agent_loop_demo.py --runs 3`; `... --only chain`; `... --ask "..."` |
```

3. Update the counts in the README (how many iterations you have finished, how ready you are for each interview, how far the next milestone is):

```bash
uv run python scripts/build_roadmap.py
```

4. Save a snapshot of your work in git (the project's history) and upload it:

```bash
git status
git add -A
git commit -m "Iteration 156: The agent loop from scratch"
git push
```

## Answers

Open each part only after you have answered its questions.

### Answers: quiz before

**1. C.** Taught in 'Function calling': `ask_with_tools()` does one round. If the first answer asks for calls, it runs them, adds the results, and sends everything again with `tool_choice: "none"`, so the server forbids the token that starts a call and the model must answer in text. That is why one round has at most two requests, and why the model had no way to search the handbook after the order lookup. This page removes that limit.
*Why not the others:* A: "none" forbids calls; "auto" would allow them. B: the server keeps the tools in the prompt for "none", so the prompt stays the same from request to request. D: the server never runs a tool; it does not even know what the tools do.

**2. A.** Taught in 'Function calling': `call_tool()` never raises. Every failure (an unknown tool, arguments that are not JSON or do not fit the schema, an exception inside the function) becomes a short message such as `{"error": "order_status failed: OperationalError: ..."}`, which goes back to the model as the tool result. A crash would end the conversation; a message can be read, and the model can try something else. In this page's loop, that message is the model's next observation.
*Why not the others:* B: that is exactly what `call_tool()` prevents. C: the server never runs tools, so it cannot retry them. D: nothing is dropped; the model always gets an answer for every call.

**3. D.** Taught in 'Function calling': `finish_reason` says why an answer ended. `"tool_calls"` means the model stopped on its own after writing one or more calls, which the server parsed into `message.tool_calls` (each with an id, a name and the arguments as JSON text), and `content` may be null. The client should run them and send one tool message per call. In this page's loop, it is the signal to go round once more.
*Why not the others:* A: the server never runs tools. B: an answer cut at `max_tokens` ends with `"length"`, and a cut block is not a call. C: a refusal would be ordinary text with `"stop"`.

**4. B.** Taught in 'Text-to-SQL, version one': when the safe tool or PostgreSQL refuses a query, our code sends the error back to the model and asks for a new query, and stops after `MAX_TRIES`, three tries in all (the first query and up to two repairs). It is a loop, but our code controls it: the model never decides to try again or to stop. This page's loop hands that decision to the model.
*Why not the others:* A: the model writes queries; the code decides about tries. C: PostgreSQL only says what is wrong; it never rewrites a query. D: the repair loop gives up to three tries.

**5. C.** Taught in 'Messages, roles and the context window': with n turns, a first prompt of s tokens and about t tokens added per turn, the total read is about n × s + t × n × (n − 1) ÷ 2. The second part grows with the square of n: twice as many turns, about four times as much reading. The six-turn chat of that page read 1,538 tokens for a conversation of 416. An agent's steps are turns too, which is why each step costs more than the one before.
*Why not the others:* A: every turn re-reads the old messages, so the total grows. B: that would hold only if each request read only its own new tokens. D: eight times would be the cube, which no part of the formula has.

**6. C.** Taught in 'A client that survives errors': a request is idempotent when doing it twice is no worse than doing it once. A model call is a `POST`, but it changes nothing on the server; a retry costs one more answer, and may give a different one at a temperature above 0. That changes once the model's answer **does** something, for example when an agent sends an email or a refund: then a retry could act twice, and an idempotency key is needed. 'When tools fail' comes back to this for the agent's tools.
*Why not the others:* A: our server keeps nothing between requests, and deletes nothing. B: retries can happen at many levels, by clients, proxies or people. D: `ModelClient` does retry, with backoff and jitter.

**7. D.** Taught in 'Thinking models and choosing a model': services bill thinking tokens as output tokens, usually the more expensive kind, even when they hide the thinking. They also cost time: each one takes as long to write as any other token, so 790 thinking tokens added about 53 s before the first word of the answer. In an agent loop that cost would come at every step, which is one reason our loop runs with thinking off.
*Why not the others:* A: hidden is not free. B: they are written by the model, so they are output. C: the cost grows with the number of tokens.

**8. B.** Taught in 'Threads, processes and async': I/O-bound work waits for input and output (the network, a database, a disk), and the processor has nothing to do meanwhile; "cores busy" (CPU time divided by wall time) is far below 1. An agent run is almost all waiting: 15.7 s for the four-step run, of which the tools took a fraction of a second and our program calculated almost nothing. To serve many users at once, threads or async code help; more processor cores would not.
*Why not the others:* A: our side calculates almost nothing. C: the conversation is small for a computer's memory. D: the graphics card works on the server's side; the agent's program only waits for it.

**9. A.** Taught in 'Documents or database?': "Did we keep our usual delivery time to the Northeast in 2018?" needs the promise from the handbook, and then the real delivery times from the tables, compared with that promise. The rule feeds the query, so it needs several steps in an order, which a router that picks one tool cannot carry out. That page said the model would learn it once it can choose its tools one after another, which starts with this page's loop.
*Why not the others:* B and C: "both" means both sources, documents and database. D: "both" is about where the answer lives.

**10. B.** Taught in 'Tests for machine learning code': mutation testing breaks the code on purpose with realistic bugs, one at a time, runs the tests, and lists the bugs that no test caught. On the late-delivery model, 13 planted bugs were all caught once the new tests were added; the older tests had missed five training mistakes. This page's test file has a test of the same spirit: it checks that the fake server really refuses what the real one refuses, so the other tests cannot pass by accident.
*Why not the others:* A: that finds flaky tests, a different problem. C: it changes the code, not the tests. D: that is test coverage, which says which lines run, not whether a broken line is noticed.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress).

Now go back up and read the [theory](#theory).

### Answers: quiz after

**1. A.** An answer without tool calls is the model saying "I am done": `run_agent()` adds it to the conversation as an assistant message, sets `run.answer`, and returns the `AgentRun` with all its steps. The greeting "Hi! Who are you?" ended this way after one step; the chain question after three.
*Why not the others:* B: "required" would force an invented call on a question that needs none, as 'Function calling' measured (5 of 6). C: the loop never runs a tool the model did not ask for. D: `max_steps` is only a guard for a model that never answers.

**2. C.** The control flow is the order of the steps and who decides it. In a workflow the programmer wrote it; in an agent the model chooses which tool comes next, how many steps there are and when to stop. Our repair loop of text-to-SQL was a loop and used a model, but our code decided every try, so it was a workflow.
*Why not the others:* A: a chatbot with a fixed prompt uses a model and decides nothing. B: the repair loop loops and is not an agent. D: an agent with one tool can still choose when and how often to use it.

**3. B.** These are the essay's own sentences (Erik S. and Barry Zhang, Anthropic, December 2024). It calls both "agentic systems", says agents are, typically, "LLMs using tools based on environmental feedback in a loop", and recommends the simplest solution that works.
*Why not the others:* A: the size of the model is not the line. C: when it runs is not the line. D: workflows use tools too (the essay's "augmented LLM" has retrieval, tools and memory).

**4. C.** Before `order_status` answered, the model did not know the dates, so it could not ask for `days_between` in the same answer. One round runs one batch of calls and then sends `tool_choice: "none"`: the model had the dates but no tool to count them. The loop sent the result back with `"auto"`, the model asked for `days_between("2017-12-14", "2017-12-22")`, got 8, and answered "The order was 8 days late."
*Why not the others:* A: one round did call the order tool. B: both ways got the same row of the database. D: both ways used Qwen3-8B on the same server.

**5. A.** The model's most likely next token was `<tool_call>`, and "none" gives it the score minus infinity. With its favorite gone, the model picked among what was left, landed on a token that does not fit, and, at temperature 0, repeated it until 400 tokens were written; the whole round took 26.6 s, most of it spent writing that nonsense. Forbidding a token changes the options, not what the model wants to do, the lesson of 'Function calling' and 'Structured output'.
*Why not the others:* B: the tool returned the order's row. C: the server handles one request at a time and keeps nothing. D: the runs were at temperature 0.

**6. B.** ReAct (Shunyu Yao and others, 2022) adds language to the agent's possible actions: a thought "does not affect the external environment, thus leading to no observation feedback", but it plans and tracks progress in the agent's context. An action such as `search[entity]` goes to the environment, its result comes back as the observation, and `finish[answer]` ends the task. In our loop, a tool call is the action, the tool message is the observation, and an answer without calls is the finish.
*Why not the others:* A: one model writes all three. C: they are lines of a trajectory, not training stages. D: the roles are mixed up.

**7. D.** In all 14 steps with calls, `content` was empty. Our server always uses Qwen3's template with `enable_thinking=False`, and without a request for a plan the model went straight to action. So the steps record the actions and observations, and the "why" stays invisible; 'Think first or act first?' tests whether thinking or a written plan pays off.
*Why not the others:* A: the server never adds text to an answer. B and C: the count was zero, the same at temperature 0 in every run.

**8. C.** Each step sends the whole conversation (the server keeps nothing), and the conversation grows by every call and result. The handbook search returned two whole pages, so from step 3 on, every request carried almost 2,000 more tokens. Tokens read in the run: 503 + 644 + 2,633 + 2,691 = 6,471.
*Why not the others:* A: thinking is off. B: the descriptions are in every request, from step 1. D: `days_between` returned one number, 8.

**9. A.** The guard counts requests: after `max_steps` of them without a final answer, the loop stops and returns `answer=None`, so a model that keeps calling cannot run forever. In our 90 runs of the loop it never fired (the most steps were 4). It is the simplest stopping rule; time, token and money budgets, loop detection and the recorded reason for stopping come in 'Knowing when to stop'.
*Why not the others:* B: the number of calls in one answer is not limited. C: answer length is `max_tokens`. D: the loop never retries a tool by itself.

**10. D.** The orchestrator is the part that runs the loop: our `run_agent()`. It sends each request, runs each call through `call_tool()`, keeps the messages and enforces `max_steps`, and it decides nothing about the question. In Anthropic's "orchestrator-workers" pattern the word means a model that hands parts of a task to other models; say which one you mean.
*Why not the others:* A: the model makes the choices, but it does not run anything. B: the database is behind one tool. C: the system prompt is instructions, not the code that runs the loop.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress) next to your quiz-before score.

Next: the [interview questions](#interview-questions).

### Answers: interview questions

Read these only after you have answered out loud. The words in **bold** are the proper technical terms: use them in a real interview. The plain explanation next to each one is for you, so you understand what you are saying.

#### 1. Implement a tool-calling agent loop from scratch.

- **The loop**, in words: `messages = [system?, user]`; then up to `max_steps` times: send `messages` with `tools` and `tool_choice: "auto"`; read the assistant message; if it has no `tool_calls`, it is the **final answer**: return it; otherwise append the assistant message **exactly as received**, run each call in order, append one `{"role": "tool", "tool_call_id": ..., "content": ...}` per call, and loop. After the last allowed step, stop with no answer (or a clear "I could not finish").
- **In code** (ours was 37 lines when this page wrote it, `run_agent()` in `src/orbit/agent/loop.py`):

```python
body = {"tools": specs, "tool_choice": "auto"}  # the tool descriptions; the model decides
for _ in range(max_steps):
    reply = post("/v1/chat/completions", {"messages": messages, **body})
    message = reply["choices"][0]["message"]
    calls = message.get("tool_calls") or []
    if not calls:
        return message["content"]  # the final answer
    messages.append({"role": "assistant", "content": message.get("content"), "tool_calls": calls})
    for call in calls:
        ok, content = call_tool(call["function"]["name"], call["function"]["arguments"], tools)
        messages.append({"role": "tool", "tool_call_id": call["id"], "content": content})
return None  # the guard: no final answer within max_steps
```

- **The details that interviewers look for:** the arguments are a **JSON string**, so parse and **validate** them against the schema before running; a failing tool becomes an error message the model reads, never a crash; results go back in the order of the calls with the right ids (parallel calls); the server is **stateless**, so every step resends everything; a **step guard** at least, and ideally time and token budgets and repeat detection; record every **step** (calls, results, tokens, latency) for debugging and evals.
- **What it bought us:** on 30 questions at temperature 0, the right fact in 21 of 27 final answers with one round and 27 of 27 with the loop; the chain questions (a second call that needs the first one's result) went from 1 of 6 to 6 of 6.

#### 2. What makes a system agentic?

- **Who decides the control flow.** A system is agentic to the degree that the **LLM** chooses the next step: which tool, with which arguments, how many steps, and when it is done. The code becomes an **orchestrator** that carries out the choices.
- **Anthropic's line** (*Building effective agents*, 2024): **workflows** are "systems where LLMs and tools are orchestrated through predefined code paths"; **agents** are systems where "LLMs dynamically direct their own processes and tool usage". Both are agentic systems. Short version: an agent "runs tools in a loop to achieve a goal" (Simon Willison).
- **A scale, with examples:** a fixed RAG pipeline (always search, then answer) → a router (the model picks one path, once) → a repair loop (code retries on error, at most three times) → one round of function calling (the model picks one batch of tools) → an agent loop (the model picks everything, including when to stop).
- **The trade:** autonomy handles open-ended tasks where you cannot predict the steps, at the price of cost, latency, less predictability and **compounding errors**. Start with the simplest thing that works; add autonomy when a measurement says it pays.

#### 3. What does an agent need besides the LLM?

- **Tools** with good names, descriptions and schemas (the model reads them like instructions), and their implementations, which validate their own input and run with **least privilege** (our order tool reads as a read-only database account).
- **The orchestrator / loop**: sends requests, parses calls, runs tools, appends results, enforces limits.
- **Memory**: the conversation within a run (short-term), stored facts across runs (long-term), and context management when it grows (summaries, trimming).
- **Instructions**: a system prompt that says the goal, the rules and when to use which tool.
- **Guardrails and limits**: step, time and token budgets, loop detection, permissions, human approval for irreversible actions, input and output checks.
- **Error handling**: errors as observations, retries with backoff for transient failures, idempotency for actions.
- **Observability and evaluation**: a **trace** of every step (calls, results, tokens, latency, cost), and eval sets that score final answers and the steps taken.
- On our server today: tools (`tools.py`), the loop (`loop.py`), a step guard and the step records; the rest arrives over the phase.

#### 4. How do you validate structured output inside a tool loop?

- **Arguments of every call:** parse the JSON string, validate it against the tool's schema (required, unknown fields, types, enums) and the tool's own rules (our order id must be 32 hexadecimal characters before it goes near SQL). On failure, do not run the tool: return a precise error as the tool result (`{"error": "Wrong arguments for days_between: missing argument 'end'."}`), so the model repairs the call on the next step. Our test runs exactly that: a call missing an argument, then a tool that raises, then a right call, and the loop finishes.
- **Prevent where you can:** constrained decoding for forced calls (our server enforces the call's grammar for `tool_choice: "required"`), or strict schemas on APIs that support them.
- **A final answer with a fixed shape:** either a `final_answer` tool whose schema is the shape (the loop stops when it is called, after its arguments pass the check), or a last request with `response_format` and a JSON schema (on our server a separate request, because it refuses `response_format` with `tools`). Validate with code (a Pydantic model, say), feed the problems back, retry.
- **Cap the repairs** (the text-to-SQL repair loop stopped at three tries), count validation failures per tool as a quality signal, and log them in the trace.

#### 5. What is ReAct, and how does it relate to today's tool calling?

- **ReAct** (Yao and others, 2022, ICLR 2023): prompt the model to interleave **thoughts** (free text that plans and tracks progress, with no effect on the environment), **actions** (such as `search[entity]`, `lookup[string]`, `finish[answer]`) and **observations** (what the environment returned). Formally, the action space becomes Â = A ∪ L: the old actions plus language.
- **Why it mattered:** grounding reasoning in looked-up facts reduced hallucination compared with chain-of-thought alone, and the thoughts helped on long decision tasks: +34 and +10 points of absolute success rate on ALFWorld and WebShop over imitation and reinforcement learning baselines.
- **Today:** the same loop, with **function calling** instead of parsing `Action:` lines: the action is a structured tool call validated against a schema, the observation is a `tool` message, the finish is an answer without calls, and the thought is either text next to the calls or the model's hidden reasoning. Our Qwen3-8B with thinking off wrote no visible thoughts at all in 14 steps with calls.
- **Variants:** plan first and then execute (compared in 'Think first or act first?'), reflection after failures, and limits on how many steps a run may take.

---

<!-- nav:start -->
**Previous:** [155 · Function calling](155-function-calling.md) · **Next:** [157 · Workflow or agent?](157-workflow-or-agent.md) · [Phase 14: From chat to agent](README.md) · [Roadmap](../../ROADMAP.md)

**Next milestone:** *The assistant asks your own model about a delivery.* (The agent asks a model, in 7 iterations)
<!-- nav:end -->
