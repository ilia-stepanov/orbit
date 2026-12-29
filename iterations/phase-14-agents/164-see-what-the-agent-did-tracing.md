# 164 · See what the agent did: tracing

`AI` · `Build` · [Phase 14: From chat to agent](README.md) · 30 minutes

**Goal:** when the data agent gives a wrong answer, see every step it took. Build a small tracer that records each run of the agent as a **trace**: one timed **span** for the whole run, one for every request to the model and one for every tool call, with what went in, what came out, the tokens, the time and the cost at an assumed price, saved as one file per run and shown as one timeline in the terminal. Use OpenTelemetry's field names where they fit, without adding any library. Then use it: find the wrong step of the delivery-promise answer from the trace alone, measure what tracing costs and where the time of a run goes, and decide what a trace may hold, because it holds the users' questions and the shop's data.

**You will learn:** why the final answer is not enough to debug an agent; what a trace and a span are (ids, parents, start and end, status, attributes); what OpenTelemetry is, what its GenAI conventions name (`gen_ai.usage.input_tokens`, `gen_ai.tool.call.id`, ...) and why they are marked "Development"; how to record a run without changing the agent loop (wrapping the function that sends requests and the tools); how to read token usage, latency and cost per run from a trace, with the cost formula worked on a real run; the three things our traces showed that the answers hid; what tracing costs (0.38 ms per run) and how big a trace is (about 11 KB); why a trace needs the same care as the data, and three ways to give it (cut, mask, leave out); what the real OpenTelemetry SDK, an exporter and a collector add; and how to answer "how do you monitor and debug agents in production?".

**Words you need first:**

- **Terminal:** the text window where you type commands. All commands on this page run in the project folder, `~/orbit`.
- **The model server:** our program that keeps the language model **Qwen3-8B** loaded on a graphics card and answers requests in the shape of OpenAI's API (`src/orbit/serving/llm_server.py`). It keeps nothing between two requests, so every request carries the whole conversation. Every answer carries a **usage** field: how many **tokens** (small pieces of text) the request read (`prompt_tokens`) and wrote (`completion_tokens`).
- **The data agent:** `src/orbit/agent/data_agent.py` ('The data agent, version one', 'The agent asks a model'): the **agent loop** (ask the model, run the **tools**, functions of our program, that it asks for, send back the results, repeat until it answers without a tool call: the **final answer**) with three tools: `search_handbook` (the handbook search of the RAG phases), `query_database` (one read-only SQL query through the safe SQL tool) and `predict_late_delivery` (the late-delivery prediction service). A **step** is one request to the model plus the calls it asked for.
- **The assumed price:** our model runs on our own card and has no price. `ASSUMED_PRICE` in `src/orbit/agent/limits.py` ('Knowing when to stop') is a made-up price for the arithmetic: $0.50 per million prompt tokens, $2.00 per million completion tokens.
- **JSON:** a common text format for data, with names and values in curly brackets: `{"query": "delivery promise"}`.

> **From Ada, security and privacy:** Last week the assistant told Noor we missed our delivery promise with 6.19% late, and nobody could say which of its steps went wrong: the answer looked confident, and the steps were gone. The engineers now want to "log everything", but every step of the assistant holds a customer's question, a query on our orders and pieces of our handbook. Give us a record of every step that a person can read at a glance, and decide what such a record may hold, and for how long.

## How to use this page

Everything for this iteration is on this one page. Work from top to bottom, and do not look at the answers before you have answered.

| Step | What you do | Time |
|---|---|---|
| [Quiz before](#quiz-before) | Answer 10 questions about earlier iterations, then check them | 5 min |
| [Theory](#theory) | Read the ideas behind this iteration | 5 min |
| [Practice](#practice) | Trace the promise question, find its wrong step, mask the ids, read the measurement | 10 min |
| [Quiz after](#quiz-after) | Answer 10 questions about what you did, then check them | 5 min |
| [Interview questions](#interview-questions) | Answer two out loud, then compare with the model answers | 5 min |
| [Finish](#finish) | Write down your scores and what you measured, and save your work | 2 min |
| [Answers](#answers) | All the answers, at the end of the page | |

## Quiz before

All 10 questions come back to what earlier iterations taught. Most are about what this page records: the calls of 'Function calling', the steps of 'The agent loop from scratch', the paths of 'Workflow or agent?', the prices of 'Knowing when to stop', the attempts of 'When tools fail', the tool descriptions of 'Tools the model uses correctly', and the answers of 'The data agent, version one' and 'The agent asks a model'. Two come from further back: 'A prediction service' (where the time of a request goes) and 'Generators, decorators and context managers' (code that wraps other code). Each one is marked *review* with the iteration it comes from. Write your answer on the **Your answer** line under each question, or run `uv run python scripts/quiz.py 164` to answer by clicking. Answer all 10 first, and only then check them in [Answers: quiz before](#answers-quiz-before) at the end of this page.

A few words used below: a **tool** is a function of our program that the model may ask us to run; a **tool call** is the model's request to run one, with a name and arguments; the **agent loop** asks the model, runs the tools it asks for, sends back the results and repeats until the model answers without a tool call; a **step** is one request to the model plus the calls it asked for.

**1.** *(review: 'Function calling')* Every tool call in an answer of our server has an `id`, such as `call_91b0a58c00824856a890a4ca`. What is it for?

- A. It is the price of the call, in tokens
- B. It tells the model which tool is the fastest
- C. It numbers the tools in the order of the request's `tools` list
- D. Our code sends it back with the call's result, in the tool message's `tool_call_id`, so that each result belongs to its call (the server refuses a conversation in which a call is left unanswered)

**Your answer:**

**2.** *(review: 'The agent loop from scratch')* `run_agent()` returns an `AgentRun` with a list of `Step`s. What does one `Step` record?

- A. Only the final answer
- B. What the model wrote, the calls it asked for with each result, the token counts of the request (from the server's usage field), the seconds of the request and the seconds of the tools
- C. The whole prompt as the model's chat template wrote it, token by token
- D. The memory of the graphics card at that moment

**Your answer:**

**3.** *(review: 'Workflow or agent?')* At temperature 0.7 (the model picks among the likely next tokens at random), three runs of the 36 support questions changed the **path** (the steps taken) of 0 questions with the rules workflow and of 4 with the agent, and the agent was right in one run and wrong in another on 8 questions. What does that say?

- A. The agent is broken and should be switched off
- B. Temperature changes only the words, never the steps
- C. The rules workflow made more mistakes than the agent
- D. In an agent every step is the model's choice, so the same question can take different steps from run to run, with a different cost and answer; in a workflow the steps are code

**Your answer:**

**4.** *(review: 'Knowing when to stop')* `cost()` turns tokens into dollars at `ASSUMED_PRICE`: $0.50 per million prompt tokens and $2.00 per million completion tokens. A run reads 10,000 prompt tokens and writes 200. What does it cost?

- A. $0.0054
- B. $0.0102
- C. $0.0201
- D. $5.40

**Your answer:**

**5.** *(review: 'When tools fail')* A tool wrapped with `resilient()` keeps a list in `tool.function.attempts`. What does one entry of it hold?

- A. Only the failed attempts, with their error messages
- B. The arguments and the full result of the call
- C. The tool's name, the number of the attempt (1, 2, 3), its outcome ("ok", "empty", "transient", "not_found", ...), the seconds it took and the wait after it
- D. Nothing: it only counts how many calls there were

**Your answer:**

**6.** *(review: 'Tools the model uses correctly')* With 50 well-described tools instead of 7, the prompt grew from 1,900 to 6,236 tokens and the time to read it (the **prefill**) from 485 to 1,978 ms, while the right tool was chosen on 29 instead of 32 of 32 questions. What does that say about tool descriptions?

- A. More tools make the model much more accurate
- B. Tool descriptions cost nothing once the model has seen them
- C. Every description is read again on every request: tokens and reading time grow in a straight line with the number of tools, even when accuracy barely moves
- D. Only the tools the model calls are counted in the prompt

**Your answer:**

**7.** *(review: 'The data agent, version one')* Three runs of the product agent at temperature 0 gave the same grade on all 28 questions, but three answers changed their wording, and in two runs the Northeast question wrote the count for all of Brazil (393) as the Northeast's. What did the page conclude?

- A. Temperature 0 makes every run identical, so one run is enough
- B. A grade can stay the same while the answer gets worse: read answers, not only scores (temperature 0 fixes the rule for choosing each token, but the graphics card does not always add numbers in the same order)
- C. The grading code was broken
- D. The database changed between runs

**Your answer:**

**8.** *(review: 'The agent asks a model')* `check_numbers()` checks by code that every percentage of an answer came from a tool result of the same run. What can it NOT see?

- A. A percentage that no tool gave
- B. A share the model computed itself from a tool's counts, such as 393 ÷ 6,351 = 6.19%
- C. A real number in the wrong place (another order's 36.3%), and an invented rule that contains no number at all
- D. A percentage copied from the question

**Your answer:**

**9.** *(review: 'A prediction service')* In every load run, one request in 2,000 took about 40 ms more, always at the same count, never at the same time, and the service's Server-Timing header said the time was spent outside the service. What was it?

- A. A pause of the load script itself: a garbage collection (Python freeing unused objects) of 40 to 42 ms in the measuring program. Before you blame the service, check the client
- B. A slow query on the database
- C. The model being loaded again
- D. A lost network packet

**Your answer:**

**10.** *(review: 'Generators, decorators and context managers')* A partner service fails twice, then answers; each attempt takes 10 ms. With `@timed` written above `@retry(times=3)`, the log got one line, `took 30.4 ms`; with the two swapped, three lines of `took 10.1 ms`. Why?

- A. `@timed` is broken when it is not the only decorator
- B. The partner was faster the second time
- C. `@retry` hides the time of failed attempts
- D. Decorators are applied from the bottom up, so the top one is the outermost wrapper: `@timed` outside measures the whole call with its three attempts, `@timed` inside measures each attempt

**Your answer:**

**Done?** Check yourself in [Answers: quiz before](#answers-quiz-before), then come back and read the theory.

## Theory

Why the answer is not enough; traces and spans; what our spans hold, in OpenTelemetry's words; recording without changing the loop; tokens, time and cost per run; three things the traces showed; what tracing costs; what a trace may hold; the real OpenTelemetry; monitoring in production; and the code. Every number below was measured on our server: Qwen3-8B in fp16 on one Tesla V100, temperature 0 (the model always takes its most likely next token), the data agent with its three tools, the prediction service with the champion (late-delivery version 1). Every command is in the practice. Every new word is explained the first time it appears.

### 1. The answer is not enough

'The data agent, version one' asked the agent "Did we keep our delivery promise last month?" and got a confident, wrong answer: "Last month, we had 6,351 delivered orders, out of which 393 were late ... 6.19%". The right answer is 553 late of 8,314 (6.65%). From the answer alone you cannot tell what went wrong. Did the agent skip the handbook? Find the wrong page? Read the right page and write the wrong query? Get a wrong table back? Each cause has a different fix: a better tool description, a better search, a better system prompt, or a bug in a tool.

'Look at the answers first' met the same problem with the RAG pipeline and solved it with a **trace**: the record of everything that happened for one answer (the chunks found, their ranks, the prompt's size, the times). A flight recorder does the same for a plane. That trace was one line per answer, because the pipeline's steps were always the same: embed, search, cut to the budget, write. An agent is different. The model chooses the steps, so one question takes one step and the next takes five; a tool may fail, be retried, or be blocked by a stop rule; a tool may itself ask the model (the text-to-SQL tool does). 'Workflow or agent?' measured it: at temperature 0.7, the agent's path changed between runs on 4 of 36 questions. So an agent's record must be a list of whatever steps this run took, each with its own time, inputs and outputs, nested where one piece of work happened inside another.

**Observability** is the name for this ability: to tell what a running system did, and why, from what it records, without changing it or stopping it to look. The three usual kinds of record are **logs** (lines of text with a time, as 'A small pipeline: read, check, write' wrote), **metrics** (numbers counted over time, such as requests per minute) and **traces** (the path of one request through the system, as timed pieces). This page builds the third kind for the agent.

### 2. Traces and spans

A **trace** is made of **spans**. A span is one timed piece of work: it starts, it ends, and in between something happened. Think of a relay race filmed with a stopwatch per runner: the whole race is one span, each runner's lap is a span inside it, and a runner who drops the baton and picks it up again has two tries inside his lap. Every span has:

- a **name**: `invoke_agent orbit-data-agent` (the whole run), `chat qwen3-8b` (one request to the model), `execute_tool query_database` (one tool call), `attempt 2 search_handbook` (one try of a tool that was retried);
- a **trace id**, the same for every span of the run: 32 hexadecimal digits (the digits 0 to 9 and the letters a to f), such as `bcdcf9a2139beb8dfcda22d8b661f6ea`;
- a **span id** of its own, 16 hexadecimal digits, and the **parent id**: the span id of the span it happened inside. The span with no parent is the **root span**. The parent ids turn a flat list of spans into a tree;
- a **start** and an **end** time, so a **duration** (how long it took, its **latency**);
- a **status**: ok, or error with a short message saying what went wrong;
- **attributes**: everything else, as names and values, such as `gen_ai.usage.input_tokens = 3909`.

The sizes of the ids are not ours: they come from the W3C Trace Context standard (the W3C writes the web's standards), which defines a trace id as 16 bytes and a span id (it calls it parent-id) as 8 bytes. Written in hexadecimal, two digits per byte, that is 32 and 16 digits. Random ids of that size never collide in practice, so spans made by different programs can be put together later.

A trace of the promise question, drawn as our viewer draws it (practice step 3):

```text
span                                   time (0 to 17.9 s)                     ms  tokens share        cost $
invoke_agent orbit-data-agent          |██████████████████████████████| 17,901.9   14310             0.00752
  chat qwen3-8b                        |████                          |  2,095.6    3931 ▇▇▇         0.00200
      3,909 in / 22 out, tool_calls: asks search_handbook({"query": "delivery promise"})
  execute_tool search_handbook         |   █                          |     89.7
      {"query": "delivery promise"} -> {"pieces": [{"label": "delivery-and-late-deliveries § The promised d...
  chat qwen3-8b                        |   ███████████████            |  8,996.9    5059 ▇▇▇▇        0.00272
      4,933 in / 126 out, tool_calls: asks query_database({"sql": "SELECT COUNT(*) AS total_delivered_order...
  execute_tool query_database          |                  █           |     40.3
      {"sql": "SELECT COUNT(*) AS total_delivered_orders, SUM(CASE WHEN order_delivered_customer_date::date...
  chat qwen3-8b                        |                  ███████████ |  6,677.7    5320 ▇▇▇▇        0.00280
      5,227 in / 93 out, stop: Last month, we had 6,351 delivered orders, out of which 393 were late. This ...
```

Read it like a calendar turned on its side: each line is a span, indented under its parent; the bar shows where in the 17.9 seconds of the run it happened; then its milliseconds, tokens, its share of the run's tokens (one ▇ per tenth) and its cost; and under it one line of what went in and came out. Six spans: the run, three requests to the model, two tool calls. The bars say at a glance that the model's requests took almost all the time, and the tools almost none.

### 3. What our spans hold, in OpenTelemetry's words

**OpenTelemetry** (often written OTel) is an open standard, with libraries for many languages, for producing traces, metrics and logs in one shape that many tools can read. Its **semantic conventions** are agreed names for attributes, so that "the number of prompt tokens" is called the same in every program: for generative AI (GenAI, models that write text or images) the names start with `gen_ai.`. We checked the current documents before using them: the GenAI conventions now live in their own repository (`open-telemetry/semantic-conventions-genai`), and every GenAI span and every `gen_ai.` attribute in them is marked **Development**, meaning the names may still change (a few general names they reuse, such as `error.type`, are stable). So our tracer uses those names where they fit, and names starting with `orbit.` for everything they do not cover.

| Span (name) | Kind | What it records |
|---|---|---|
| **The run**: `invoke_agent <agent>` | INTERNAL | `gen_ai.operation.name` = `invoke_agent`, `gen_ai.agent.name`; the question (`orbit.question`); the system prompt (`gen_ai.system_instructions`, cut short) and its **fingerprint** (`orbit.system.fingerprint`: the first 12 hexadecimal digits of its SHA-256, a function that turns any text into 64 hexadecimal digits, always the same for the same text and practically never the same for two different texts; so two traces with the same value used the same prompt, even when the text is not kept); at the end: `orbit.stop_reason` and `orbit.stop_detail` (from 'Knowing when to stop'), `orbit.steps`, the totals `gen_ai.usage.input_tokens` and `gen_ai.usage.output_tokens`, `orbit.cost.usd_assumed`, the answer, and for the data agent its checks (`orbit.citations.invented`, `orbit.numbers.invented`, `orbit.queries`) |
| **A request to the model**: `chat qwen3-8b` | CLIENT | `gen_ai.operation.name` = `chat`, `gen_ai.provider.name` = `orbit` (our own server is none of the convention's well-known providers, which allows a value of one's own); the settings `gen_ai.request.temperature`, `gen_ai.request.max_tokens`, `orbit.request.tool_choice`; `orbit.step` (1, 2, 3 for the loop's requests); the server's `gen_ai.response.id` and `gen_ai.response.model`; `gen_ai.response.finish_reasons` (why the answer ended: `stop`, `tool_calls`, `length`); `gen_ai.usage.input_tokens` and `gen_ai.usage.output_tokens` (the usage field); the calls it asked for; `gen_ai.output.messages` (what it wrote); its cost |
| **A tool call**: `execute_tool <tool>` | INTERNAL | `gen_ai.operation.name` = `execute_tool`, `gen_ai.tool.name`, `gen_ai.tool.type` = `function`; `gen_ai.tool.call.id` (the id the model wrote, which pairs the call with its result); `gen_ai.tool.call.arguments`; `gen_ai.tool.call.result` (the text the model read, cut at 2,000 characters) and `orbit.result.chars` (its full size); `error.type` when it failed; for a tool wrapped by `resilient()`, `orbit.attempts` and `orbit.attempt.outcomes` |
| **One try of a retried tool**: `attempt <n> <tool>` | INTERNAL | only when a call took more than one attempt: `orbit.attempt.number`, `orbit.attempt.outcome`, `orbit.attempt.wait_s` (the backoff after it: the wait before the next try), placed in time from the seconds and waits that `resilient()` records |

The **kind** says where the work happened: `CLIENT` is a request to another program (the model server), `INTERNAL` is work inside our own program; both words are OpenTelemetry's. The span names follow the conventions too: `{operation} {model}` for a request, `{operation} {tool}` for a tool call, `{operation} {agent}` for the run.

**Spans for calls that never ran.** Some calls never reach a tool: the model named a tool that does not exist, wrote wrong arguments, or asked for a call that a stop rule of 'Knowing when to stop' blocked (the same call a third time). The tracer still gives each one a span, of zero length, with `orbit.not_run = true`, status error, and the message the model read instead ("There is no tool 'refund'", "missing argument 'end'", "Not run: ..."). A blocked call is exactly what you look for when a run ended early, so it must not be invisible.

**Messages are not copied into every span.** The loop sends the whole conversation with every request. Copying it into every chat span would store the system prompt (12,896 characters with the description of the database) three times per run and every tool result twice. So each piece is kept once: the system prompt on the root span, each answer of the model on its own chat span, each tool result on its tool span; a chat span keeps only the new user message (`gen_ai.input.messages`, in the convention's shape `{"role": "user", "parts": [{"type": "text", "content": ...}]}`).

### 4. Recording without changing the loop

The agent loop of 'The agent loop from scratch' does not know about traces, and it should stay that way: it is the core of the agent, and every page of this phase kept it small. The tracer records from the outside, with the idea of 'Generators, decorators and context managers': a **wrapper** is a function that does something before and after calling another function. The loop talks to the world through exactly two kinds of functions, so the tracer wraps those:

1. **The `post` function**, which sends one request to the model server. `wrap_post()` returns a function that opens a chat span, sends the request, reads the answer's usage, finish reason and calls into the span, and closes it (or marks it as an error and lets the error through).
2. **Each tool's function.** `wrap_tools()` returns the same tools (same name, description and schema, so the model sees no difference), whose functions open an execute_tool span, call the real function, note the result or the error, and close it.

`run_agent()` gained one optional setting: `run_agent(question, tools, tracer=Tracer())`. With a tracer, it hands the same question to `tracer.run()`, which opens the root span, wraps `post` and the tools, calls `run_agent()` again without the tracer, and puts the outcome (stop reason, steps, answer) on the root span. Without a tracer nothing changes: the 110 tests of the agent that existed before this page pass unchanged.

Three details make the tree right:

- **Which span is the parent?** The tracer keeps a **stack** of the spans open right now (a stack is a pile: the last one put on is the first one taken off). A new span's parent is the top of the pile. When the text-to-SQL tool asks the model from inside its own call, that request becomes a chat span *inside* the tool's span, and its tokens count in the run's total.
- **Which call does a tool run answer?** The function of a tool gets only its arguments, not the call's id. The chat span remembers every call the model asked for; when a tool runs, the tracer takes the first call not yet answered with the same tool name and the same arguments, and writes its id on the span.
- **Calls that never ran** are found at the end of the run, in the tool messages of the conversation: every call id the model asked for that no tool run answered gets its zero-length span (part 3).

The **data agent** opens the trace itself (`DataAgent(..., tracer=...)`, or `--trace` on the command line), so that its own checks, made after the loop (invented citations, invented percentages, the number of queries), land on the same root span. When the trace ends, its spans are sorted by their start time and written to `data/traces/<date>-<time>-<first 8 digits of the trace id>.jsonl`: **JSONL** (JSON Lines) is a text file with one JSON object per line, here one span per line. `data/` is ignored by git, so traces never land in the project's history.

### 5. Tokens, time and cost per run

**Token usage** is read from the server, never estimated: every answer's usage field says how many tokens the request read and wrote, and the tracer copies them onto the chat span. The root span adds up all chat spans of the run, including requests made inside a tool, which `AgentRun.tokens()` of the loop does not see.

**Cost per run** is the dollars of all requests of one run. With the assumed prices:

> cost = (prompt tokens × prompt price + completion tokens × completion price) ÷ 1,000,000

Read it out loud: "the cost is the prompt tokens times the price of a million prompt tokens, plus the completion tokens times the price of a million completion tokens, all divided by a million". The promise question's run: its three requests read 3,909 + 4,933 + 5,227 = 14,069 prompt tokens and wrote 22 + 126 + 93 = 241 completion tokens. So cost = (14,069 × 0.50 + 241 × 2.00) ÷ 1,000,000 = (7,034.5 + 482) ÷ 1,000,000 = $0.0075. The prompt tokens are 94% of it, although each one is four times cheaper: every step reads the system prompt with the description of the database (about 3,500 tokens) and the whole conversation again. At this assumed price, 10,000 such questions would cost about $75. The price is made up; the shape is not: on a paid service, an agent's cost is mostly reading.

**Latency** is the time of one piece of work. The trace splits a run's time exactly: over 18 runs of 6 questions (part 7), the median share of a run spent in requests to the model was **99.2%**, in tools **0.7%**, and in our own code less than 0.1%. The tools took 20 to 135 ms each (a query 20 to 50 ms, a handbook search 46 to 108 ms, a prediction 34 to 135 ms); one request to the model took 2 to 9 seconds. And the chat spans of the promise question show what decides a request's time: the first request read 3,909 tokens and wrote 22, in 2.1 s; the second read 4,933 and wrote 126, in 9.0 s. Reading is fast (all the prompt's tokens are read in parallel), writing is slow (one token after another, about 14 per second on our card: the server's log said "14.0 tokens/s"). (The first request, which read 3,909 tokens and wrote 22, took 2.1 s in all: reading thousands of tokens costs less time than writing a hundred.) So the money follows the tokens read, and the time follows the tokens written and the number of steps. To make the agent faster, cut steps and the length of what the model writes; to make it cheaper, cut what it reads at every step.

**The trace and the server's log meet.** Every chat span keeps `gen_ai.response.id`, the name our server gives each request, such as `chatcmpl-386ac51b3a85`. The server writes the same name in its own log line: `chatcmpl-386ac51b3a85: 4933 prompt tokens, 126 answer tokens (stop), 1 tool calls, waited 0.00 s, total 8.98 s, 14.0 tokens/s`. The span measured 8,997 ms from the client's side, the server 8.98 s from its side: about 17 ms were spent on the way (HTTP, the protocol of web requests, and the client library), the "outside" part of 'A prediction service'. A shared id is what lets two programs' records be joined.

### 6. Three things the traces showed that the answers hid

**The wrong step of the promise question.** The answer cites `[definitions-of-numbers § Delivery]`, which looks right. In the trace, step 1's tool span `search_handbook` returned that piece, and its text (kept in `gen_ai.tool.call.result`) says: "**Late delivery rate**: late deliveries divided by delivered orders, counted in the **month of the delivery**". Step 2's span `query_database` shows the SQL the model wrote right after reading it: `... AND order_purchase_timestamp::date >= '2018-08-01' AND order_purchase_timestamp::date < '2018-09-01'`, the month of the **purchase**. The search was right, the page was right, the tool did what it was asked: the wrong step is the model's query, made with the right definition in front of it. That points at the fix 'The data agent, version one' named: the description of the database (the data dictionary, which says the day of an order is its purchase date) and the handbook disagree, and the description, read at every step, wins. The trace also shows a second fault: the final answer says the rate "exceeded the expected threshold", but no tool result of the run contains a threshold. Found from the trace, not guessed.

**A failure inside a right answer.** "How many orders were placed in August 2018?" was answered right, 6,512, in all three runs. The trace showed that every time the first query failed: the model wrote `BETWEEN '2018-08-01' AND '2018-09-01' - INTERVAL '1 day'`, PostgreSQL (the shop's database) refused it ("invalid input syntax for type interval"), the error went back to the model as feedback ('When tools fail'), and the second query worked. The answer is right, but the run paid one extra step for it: 4,205 tokens and 5.0 of its 12.5 seconds, about 40% of the run. Nothing in the answer shows it. Counted over all traces, `stats` lists it as "query_database: 12 calls, 3 failed": a tool error rate that a dashboard can watch.

**A cold start.** The very first trace of a fresh program had a handbook search of **9,802 ms**; in every later run it took 46 to 108 ms. The first search loads the embedding model (the small model that turns text into numbers for the handbook search) onto the graphics card (the **cold start** of 'Serve the model as an API'). For one user that is a ten-second wait; for the measurement it is a trap, which is why the measuring script warms up first.

### 7. What tracing costs, and how big a trace is

A tracer must not change what the agent does, and must not slow it down. Both were measured with `scripts/agent_tracing_demo.py`: the same 6 questions (from the question sets of 'The data agent, version one' and 'The agent asks a model') asked to the agent without and with the tracer, 3 times, in alternating order:

| | Without tracer | With tracer |
|---|---|---|
| Seconds per question (median of 18) | 14.20 | 14.43 |
| Tokens | the same in 18 of 18 pairs | |
| Replies | the same in 18 of 18 pairs | |

The difference of the medians, +0.14 s, is noise, not the tracer: the difference per pair went from −2.99 s to +1.84 s, and the same question with the same tokens took 17.0, 18.5 and 19.0 s in three runs without any tracer. To see the tracer's own cost, the script's `--micro` mode runs the loop on a fake model that answers instantly (3 requests, 2 tool calls), 2,000 times without and with the tracer: **0.38 ms per run** more (three runs: 0.376, 0.380, 0.387), about 63 µs (millionths of a second) per span, most of it writing the file. Against a run of 14 seconds that is 0.003%.

**Size.** A trace of these runs, with every text kept and cut at 2,000 characters, was a median of **10,856 bytes** (8,576 to 12,538) with 4 to 6 spans. At about 11 KB per question, 10,000 questions a day make about 110 MB a day: small for one server, not small for a year, which is one more reason for part 8.

### 8. A trace holds the users' data

Read a trace of the promise question again and list what is in it: the user's question, word for word; the whole system prompt; the SQL the agent ran on the orders; pieces of the handbook; the rows that came back; the order ids of the predictions; the final answer. Some questions name a customer's order. Whoever can read the traces can read all of that, so traces need the same care as the data itself. OpenTelemetry's GenAI conventions say it plainly: model instructions, user messages and model outputs "are considered sensitive", and instrumentations should not capture them by default; capturing them is opt-in, with the setting `OTEL_INSTRUMENTATION_GENAI_CAPTURE_CONTENT` (default `NO_CONTENT`).

Our tracer gives four controls, from mild to strict:

- **Cut** (`max_chars`, 2,000 by default): every text is cut, with a note of how much was cut ("... [cut: 2,214 more characters]"), and the full size is kept (`orbit.result.chars`). It keeps traces small. The price: what was cut is gone. In the promise trace, the definition that convicts the query is in the first 2,000 characters of the search result; a cut at 500 would have hidden it.
- **Mask** (`redact=mask_ids`, `--redact`): every 32-character id (the shape of every id of the shop) is replaced by `id#` and the first 8 digits of its SHA-256, such as `id#c68fc2da` for order 3e734ad65fdbca928a1a4de48d096ce4. The same id always gives the same mask, so one order can still be followed from the question to the tool call to the answer, but the mask cannot be turned back into the id. This is **pseudonymization** (replacing a name with a stable stand-in); it is weaker than removing, because whoever has the list of ids can compute every mask.
- **Leave out** (`content=False`, `--no-content` in the script): no text at all, only names, times, sizes, token counts, statuses and the prompt's fingerprint: enough for "where did the time and the money go?", not for "why was the answer wrong?". This is OpenTelemetry's default.
- **Delete** (`prune --days 30`): a **retention** rule, how long traces are kept. A trace that is gone cannot leak.

Measured on the same 6 questions, one run each (`--redact`, `--no-content` in practice step 6): with ids masked, the median trace stayed at 10,856 bytes (only the two prediction questions name orders; their traces shrank from 9,221 to 9,201 and from 12,536 to 12,390 bytes, because a mask has 11 characters and an id 32), and `grep` found the order id in none of them; with no texts, the median was **4,896 bytes** (3,328 to 4,939), 45% of the full trace. In every case the tokens and replies were the same as without a tracer.

For production, the convention's documents describe a third way: store the texts in a separate place with its own access rules, and keep on the span only a reference to them (`gen_ai.input.messages_ref`). And beyond the tracer: who may open the traces (access control), whether they leave the company (a hosted tracing service is one more company holding your users' data), and whether users were told. Our tracer writes only to the server's own disk.

### 9. From our tracer to OpenTelemetry in production

Our tracer is one file of Python's standard library (about 850 lines, of which about 560 are code and the rest explanations): enough to learn what a trace is and to debug our agent. This page adds no OpenTelemetry library on purpose: writing the small version teaches what the big one does. In a real product you would use them, because they add four things that are hard to write well:

- **The SDK** (`opentelemetry-api` and `opentelemetry-sdk`, version 1.46.2 when we checked): a `TracerProvider`, `tracer.start_as_current_span("name")` to open a span as a `with` block, and **context propagation**: the "current span" follows the work across threads (several lines of work in one program) and async code (code that waits for several things at once), and travels to other programs in an HTTP header (`traceparent`, from W3C Trace Context), so that the prediction service's own spans become children of the agent's tool span in the same trace. Our tracer has one stack in one thread, and its trace ends at the edge of our program.
- **Instrumentations**: ready-made wrappers for libraries (HTTP clients, web frameworks, database drivers, some model clients) that make spans without changing your code, as our `wrap_post` does by hand.
- **An exporter** sends finished spans out of the program, usually in batches in the background (`BatchSpanProcessor`), with the protocol **OTLP** (the OpenTelemetry Protocol; port 4317 for its gRPC form, another way for programs to call each other, and 4318 for HTTP). Our tracer writes a file at the end of the run instead.
- **A collector**, a separate program that receives spans from many programs, processes them (for example drops or masks attributes, or keeps only some traces: **sampling**) and exports them to a **backend**, the program that stores traces, searches them and draws timelines. Sampling comes in two kinds: **head sampling** decides when a trace starts (keep 1 in 10, chosen from the trace id, so whole traces are kept or dropped), **tail sampling** decides when it has ended (keep every trace with an error, or slower than 30 seconds), which needs a collector that holds whole traces in memory until they end.

Our JSONL maps onto OTLP almost field by field:

| Our record | OTLP span |
|---|---|
| `trace_id`, `span_id`, `parent_id` (hexadecimal) | `traceId`, `spanId`, `parentSpanId` (OTLP's JSON writes them in hexadecimal too) |
| `name`, `kind` | `name`, `kind` (`SPAN_KIND_CLIENT`, `SPAN_KIND_INTERNAL`; written as numbers in OTLP's JSON) |
| `start_ns`, `end_ns` (nanoseconds since 1970) | `startTimeUnixNano`, `endTimeUnixNano` |
| `status` "ok" / "error", `message` | `status.code` (`STATUS_CODE_OK`, `STATUS_CODE_ERROR`), `status.message` |
| `attributes` | `attributes` (a list of key and typed value) |

So moving to OpenTelemetry later means replacing `Span` and the file with the SDK and an exporter, and keeping the attribute names. That is the point of using the convention's names now.

### 10. Monitoring and debugging agents in production

A trace answers "what happened in this run?". In production you also need "is the agent healthy right now?". The two are built from the same records:

- **Debug one run** from its trace: the steps, the inputs and outputs of each, where it went wrong (part 6). Link every user-facing answer to its trace id, so that a complaint ("the assistant told me 6.19%") leads to the run.
- **Monitor many runs** with numbers computed from the traces: runs per minute, the **p50 and p95 latency** of a run (the time half and 95 of 100 runs stay under, 'Serve the model as an API'), steps per run, tokens and cost per run, stop reasons (how many runs end on a limit instead of an answer), the error rate of each tool, and invented citations or numbers per run. Our `stats` command prints a small version of that dashboard; 'Watching a live AI system' builds the real one, with alerts.
- **Quality**: a trace says what happened, not whether the answer was right. Score samples of traced runs with the evals of phase 06 ('The eval harness and the gate') and the checks of the data agent; 'Evaluating agents' scores whole trajectories (the list of steps of a run), and 'Replay: the same run again' runs a recorded trace again after a change.
- **Control cost and latency** with what the traces measured: limits per run ('Knowing when to stop': steps, seconds, tokens, money), a smaller prompt read at every step (the database description is most of our tokens), fewer tools in the prompt ('Tools the model uses correctly'), shorter answers, fewer failed steps (the failed query cost 40% of its run), parallel tool calls where they are independent, caching ('Caching: exact, then by meaning'), and a smaller model for easy steps ('A small model or a large one?').

**Where tool use and retrieval race.** Our agent has two sources for the same kind of fact: the handbook (retrieval) and the database with its description (a tool, and the schema text in the prompt). On the promise question they disagreed about which date decides the month, and the source read at every step won, silently: no tool failed, no error was raised, and the answer cited the right page. Failures like this become **observable** only if each step's inputs and outputs are recorded: the trace shows which source each claim came from, and a check can compare them (here: the definition in the search result says "month of the delivery"; the SQL filters on the purchase date). The same holds for the other quiet failures of this phase: an empty search the model ignores, a tool that was down and an answer written without it, a stop rule that blocked a call.

### 11. The code

[`src/orbit/agent/tracing.py`](../../src/orbit/agent/tracing.py) is the tracer and the viewer:

```python
from orbit.agent.loop import run_agent
from orbit.agent.tracing import Tracer, mask_ids

tracer = Tracer(redact=mask_ids)  # traces in data/traces/, order ids masked
run = run_agent(question, tools, tracer=tracer, temperature=0)
print(tracer.last_path)  # the JSONL file of this run
```

- `Span`: one span (ids, name, kind, start and end in nanoseconds, status, attributes); `record()` is its line in the file.
- `Tracer(folder, content, max_chars, redact, price, agent, ...)`: `begin()` and `end()` (a trace), `start()` and `finish()` (a span), `wrap_post()` and `wrap_tools()` (the wrappers of part 4), `run()` (one traced run of the loop), `record_run()` (the outcome and the calls that never ran).
- `mask_ids()`, `clip()`, `fingerprint()`, `as_parts()` (a message in the convention's shape).
- `load()`, `show()` (the timeline), `stats()` (many traces), `prune()` (retention), and the command line: `python -m orbit.agent.tracing show|stats|prune`.
- In [`loop.py`](../../src/orbit/agent/loop.py): `run_agent(..., tracer=None)`, three lines. In [`data_agent.py`](../../src/orbit/agent/data_agent.py): `DataAgent(..., tracer=None)` opens the trace and adds its checks; the command line has `--trace` and `--redact`.

[`tests/test_agent_tracing.py`](../../tests/test_agent_tracing.py) has 18 tests without a graphics card, a model or a database.

### Key terms

| Term | Meaning |
|---|---|
| **Trace** | The record of one run: every piece of work it did (model requests, tool calls, attempts), each timed, in a tree, under one trace id |
| **Span** | One timed piece of work in a trace: a name, a start and an end, a status (ok or error), attributes, its own id and the id of its parent |
| **Root span** | The span with no parent: for us, the whole run of the agent |
| **Attribute** | One named value on a span, such as `gen_ai.usage.input_tokens = 3909` |
| **Observability** | Being able to tell what a running system did and why from what it records (logs, metrics, traces), without changing it or stopping it |
| **OpenTelemetry** | An open standard and set of libraries for traces, metrics and logs; its GenAI semantic conventions (marked Development) name the attributes of model, agent and tool spans |
| **Semantic convention** | An agreed name for an attribute, so that every program writes the same thing under the same name |
| **Token usage** | The tokens a request read (prompt) and wrote (completion), as the server reports them in its usage field |
| **Latency** | How long one piece of work took, from its start to its end |
| **Cost per run** | The money of all model requests of one run: prompt tokens × prompt price + completion tokens × completion price; for us at a made-up price |
| **Exporter, collector** | The part of a program that sends finished spans out (with OTLP), and the separate program that receives, processes and forwards them to a backend |
| **Sampling** | Keeping only some traces: decided when a trace starts (head) or after it ended (tail) |
| **Pseudonymization** | Replacing a sensitive value with a stable stand-in (our id masks): the same value gives the same mask, but the mask does not show the value |

### Common mistakes

- Debugging an agent from its final answer. The answer does not say which step went wrong; the trace does.
- Logging only failures. The promise answer had no failure at all, and the right August answer hid one.
- Estimating tokens instead of reading the server's usage field. The bill is computed from usage.
- Forgetting the requests made inside a tool. The text-to-SQL tool asks the model too; a run's cost must count them.
- Changing the agent to trace it. Wrap its edges (the request function, the tools), and check that tokens and replies stay the same.
- Copying the whole conversation into every span. It multiplies the size; keep each piece once.
- Keeping everything forever, readable by everyone. Traces hold users' questions and company data: cut, mask or leave out texts, limit who reads them, and delete old ones.
- Cutting texts too short. The evidence may be in the part you cut.
- Timing the first run of a fresh program. The cold start (9.8 s for the first search) is not the agent's usual speed.
- Trusting a trace's names as final. OpenTelemetry's GenAI conventions are marked Development; keep the mapping in one place.

### Read more

- OpenTelemetry, [*Traces*](https://opentelemetry.io/docs/concepts/signals/traces/): spans, span context, attributes, events, status and kind, with examples.
- OpenTelemetry GenAI semantic conventions: the spans [*gen_ai.client.inference*](https://github.com/open-telemetry/semantic-conventions-genai/blob/main/docs/gen-ai/registry/spans/gen_ai.client.inference.md) (a model request), [*gen_ai.execute_tool*](https://github.com/open-telemetry/semantic-conventions-genai/blob/main/docs/gen-ai/registry/spans/gen_ai.execute_tool.md) and [*gen_ai.invoke_agent.internal*](https://github.com/open-telemetry/semantic-conventions-genai/blob/main/docs/gen-ai/registry/spans/gen_ai.invoke_agent.internal.md), and [*the overview*](https://github.com/open-telemetry/semantic-conventions-genai/blob/main/docs/README.md) with "Capturing instructions, inputs, and outputs".
- W3C, [*Trace Context*](https://www.w3.org/TR/trace-context/): the trace id and parent id, and the `traceparent` header.
- OpenTelemetry, [*Sampling*](https://opentelemetry.io/docs/concepts/sampling/) (head and tail sampling) and [*Collector*](https://opentelemetry.io/docs/collector/).
- The paper of the phase: Shunyu Yao and others, [*ReAct: Synergizing Reasoning and Acting in Language Models*](https://arxiv.org/abs/2210.03629) (2022, ICLR 2023): its agents write a thought, an action and an observation per step, a trace in plain text.

## Practice

You need **three terminals** (text windows where you type commands): one for the language model server, one for the prediction service, and one for everything else. In each, go to the project folder: `cd ~/orbit`. The database container `orbit-postgres` must be running (everything here only reads it). Reminder: a **trace** is the record of one run of the agent, made of **spans**, timed pieces of work (the run, each request to the model, each tool call) with their inputs, outputs, tokens and times; our tracer writes one trace per run as a JSONL file (one JSON object per line, one span per line) in `data/traces/`.

### 1. Start the two servers (1 min)

In the first terminal, the language model (**uvicorn** is the program that runs a server and listens at a door, the **port**):

```bash
CUDA_VISIBLE_DEVICES=0 uv run uvicorn orbit.serving.llm_server:app --port 8000
```

In the second, the prediction service of 'A prediction service' (with the registry of 'Which model is the real one? A registry', or its local copy, as in 'The agent asks a model'):

```bash
uv run uvicorn orbit.serving.delivery_service:app --port 8120
```

Wait for `Application startup complete.` in both. (This page's runs used GPU 5, ports 8164 and 8264, and a private copy of the registry, in which the champion's run is called `d0915704`; your numbers of seconds will differ a little, your tokens should not.)

### 2. Read the tracer (2 min)

Open [`src/orbit/agent/tracing.py`](../../src/orbit/agent/tracing.py). Read the docstring at the top (trace, span, attribute, observability, OpenTelemetry, latency, cost per run, redaction), then:

- `Span` and `record()`: what one line of a trace file holds.
- `Tracer.wrap_post()`, `start_chat()` and `end_chat()`: a request to the model as a span, and which messages are kept.
- `Tracer.traced_function()` and `match_call()`: a tool call as a span, with the call's id.
- `Tracer.record_run()`: the outcome of the run and the calls that never ran.
- `mask_ids()` and `Tracer.text()`: what a trace may keep.

Then the three lines in `run_agent()` of [`loop.py`](../../src/orbit/agent/loop.py) that start with `if tracer is not None`.

### 3. Trace the promise question (2 min)

```bash
CUDA_VISIBLE_DEVICES=0 uv run python -m orbit.agent.data_agent --trace \
    "Did we keep our delivery promise last month?"
```

It prints the answer as before, then the trace's file. Ours ended with (the answer shortened):

```text
Last month, we had 6,351 delivered orders, out of which 393 were late. This means that the late delivery rate was ... 6.19% [definitions-of-numbers § Delivery]. ...
3 steps, 3 model requests, 14,310 tokens, 17.9 s; tools: search_handbook, query_database; stop reason: answer
trace: /home/ztadmin/orbit/data/traces/20261228-104042-bcdcf9a2.jsonl
```

Look at it as a timeline (without a file name, `show` takes the newest trace):

```bash
uv run python -m orbit.agent.tracing show
```

You should see the tree of theory part 2: one root, three `chat qwen3-8b`, `execute_tool search_handbook`, `execute_tool query_database`. If this is the first question since the program started, the search takes about 10 seconds (the cold start of part 6). Open the file itself too, to see what a span looks like on disk:

```bash
head -c 1500 "$(ls -t data/traces/*.jsonl | head -1)"; echo
```

### 4. Find the wrong step (2 min)

The timeline shows one line per span. To read every attribute, add `--full`, and look at the two tool spans:

```bash
uv run python -m orbit.agent.tracing show --full | grep -E "^--- execute_tool|tool.call.(arguments|result)" | cut -c1-1500
```

In the result of `search_handbook`, find the sentence about the **late delivery rate**: which month does it count in? In the arguments of `query_database`, find the WHERE part: which date does it filter on? Write down which step is wrong, and why the answer's citation does not prove it right. Then look at the last chat span's output: is the "expected threshold" in any tool result? (The answer is in [Answers: practice](#answers-practice).)

Now a question that is answered right:

```bash
CUDA_VISIBLE_DEVICES=0 uv run python -m orbit.agent.data_agent --trace "How many orders were placed in August 2018?"
uv run python -m orbit.agent.tracing show
```

Ours answered 6,512 (right) and the timeline had an `ERROR` on the first `execute_tool query_database`: a query PostgreSQL refused, repaired in the next step (theory part 6). Look for the same in yours.

### 5. Mask the ids (1 min)

```bash
CUDA_VISIBLE_DEVICES=0 uv run python -m orbit.agent.data_agent --trace --redact \
    "What is the chance that order 3e734ad65fdbca928a1a4de48d096ce4 arrives late?"
grep -c 3e734ad65fdbca928a1a4de48d096ce4 "$(ls -t data/traces/*.jsonl | head -1)"
uv run python -m orbit.agent.tracing show
```

The `grep -c` (count the lines that contain the text) should print `0`: the id is in no span. The timeline shows `id#` masks in the question, the tool's arguments and the answer, the same mask each time. The answer you see on the screen still has the real id: only the trace is masked.

### 6. The measurement and the summary (1 min)

[`scripts/agent_tracing_demo.py`](../../scripts/agent_tracing_demo.py) asks 6 questions without and with the tracer, 3 times (36 runs of the agent: run what you have time for, or read our numbers in theory part 7); `--micro` needs no model:

```bash
uv run python scripts/agent_tracing_demo.py --micro
CUDA_VISIBLE_DEVICES=0 uv run python scripts/agent_tracing_demo.py
CUDA_VISIBLE_DEVICES=0 uv run python scripts/agent_tracing_demo.py --runs 1 --redact
CUDA_VISIBLE_DEVICES=0 uv run python scripts/agent_tracing_demo.py --runs 1 --no-content
uv run python -m orbit.agent.tracing stats
```

Each line of the measurement is one question asked twice: the seconds without and with the tracer, the tokens of both, whether the replies are the same, the trace's size and spans, the shares of time and the assumed cost. At the end it prints the medians, then `stats()` over the traces it wrote (copied to a temporary folder). Ours, over its 18 traced runs:

```text
18 runs in /tmp/tmpcxvexcxu
  stop reasons: answer 18
  seconds per run: median 14.4, slowest 19.6
  tokens per run: median 13,328
  cost per run at the ASSUMED price: median $0.0069, all runs $0.1157
  time in model requests 99.2%, in tools 0.7%, rest (our code) 0.0%
  predict_late_delivery: 6 calls, 0 failed or not run
  query_database: 12 calls, 3 failed or not run
  search_handbook: 12 calls, 0 failed or not run
```

`uv run python -m orbit.agent.tracing stats` prints the same summary for every trace in `data/traces/`. When you are done, delete the traces you do not need (they hold the questions you asked): `uv run python -m orbit.agent.tracing prune --days 0`.

### 7. The tests (1 min)

Stop both servers with **Ctrl+C**, then:

```bash
uv run pytest tests/test_agent_tracing.py tests/test_agent_loop.py tests/test_agent_data_agent.py
```

They need no graphics card, no model and no database: a scripted fake model answers, fake tools and a fake database play the rest. They check: a traced run is the same run (answer, tokens, the requests the model saw); the tree (one root, chat and tool spans under it, sorted by time, ids of 32 and 16 hexadecimal digits); the attributes of chat and tool spans, with the call's id; a failing tool, calls that never ran, a call blocked by a stop rule; retries as attempt spans; a model server that fails, with and without limits; `content=False`, masking and cutting; one file per run; the viewer, the summary and the retention rule; and the data agent's trace, with a request made inside the text-to-SQL tool nested under the tool's span.

### What you built

- [`src/orbit/agent/tracing.py`](../../src/orbit/agent/tracing.py): a tracer of our own (standard library only, OpenTelemetry's GenAI names where they fit): one trace per run, spans for the run, every model request, every tool call, every retry and every call that never ran; tokens, latency and the assumed cost; texts cut, masked or left out; a timeline in the terminal, a summary of many traces, and a retention rule.
- [`src/orbit/agent/loop.py`](../../src/orbit/agent/loop.py) and [`src/orbit/agent/data_agent.py`](../../src/orbit/agent/data_agent.py): `tracer=` (and `--trace`, `--redact`), with nothing changed when it is not given.
- [`scripts/agent_tracing_demo.py`](../../scripts/agent_tracing_demo.py): the measurement of the overhead, the size and where the time goes.
- [`tests/test_agent_tracing.py`](../../tests/test_agent_tracing.py): 18 tests without a model.

**For the assistant:** every answer of Orbit's assistant can now be followed step by step, with its tokens, time and cost, and a wrong answer leads to the step that made it. 'Review: agents' closes the phase; later, 'Watching a live AI system' turns the same records into a dashboard with alerts, and 'Evaluating agents' grades whole runs.

## Quiz after

These questions are about what you built and measured. Write your answer on the **Your answer** line under each question. Answer all 10 first, and only then check them in [Answers: quiz after](#answers-quiz-after) at the end of this page.

Reminder: a **trace** is the record of one run of the agent; a **span** is one timed piece of it (the run, a model request, a tool call), with its own id and its parent's id; an **attribute** is a named value on a span; **OpenTelemetry** is the open standard whose GenAI conventions name the attributes.

**1.** What makes the spans of one run a tree?

- A. They are written to the file in the order they ended
- B. Every span has the same name
- C. Every span carries the run's trace id and the span id of the span it happened inside (its parent); the root span has none
- D. The viewer guesses the tree from the times

**Your answer:**

**2.** How does the tracer record a run without changing the agent loop?

- A. It wraps the two kinds of functions the loop calls (the one that sends a request to the model, and each tool's function) with code that opens a span before and closes it after; `run_agent(..., tracer=...)` hands the run to `tracer.run()`, which calls the loop again with the wrapped functions
- B. It reads the model server's log file after the run
- C. It asks the model to describe its steps at the end
- D. It copies the loop's code and adds a span after every line

**Your answer:**

**3.** Where do the token counts on a chat span (`gen_ai.usage.input_tokens`, `gen_ai.usage.output_tokens`) come from?

- A. From counting the words of the messages
- B. From the usage field of the server's answer (`prompt_tokens`, `completion_tokens`)
- C. From the assumed price
- D. From the size of the trace file

**Your answer:**

**4.** One run read 14,069 prompt tokens and wrote 241 completion tokens. At the assumed prices ($0.50 per million prompt tokens, $2.00 per million completion tokens), what did it cost?

- A. $0.0075
- B. $0.0143
- C. $0.0286
- D. $7.52

**Your answer:**

**5.** In the trace of the promise question (6.19%, while the right answer is 6.65%), which step was wrong?

- A. The search: it returned the wrong page
- B. The query of step 2: the search result right before it said the rate is counted in the month of the delivery, and the SQL filtered on the purchase date
- C. The database: it returned wrong numbers
- D. No step: the trace cannot show it

**Your answer:**

**6.** How much time does our tracer add to a run, and how was that found?

- A. About 1 second per run, from the real runs
- B. About 0.38 ms per run, measured on a fake model that answers instantly; on the real runs the difference (+0.14 s of medians) was smaller than the noise between runs of the same question
- C. Nothing at all: wrapping a function costs no time
- D. About 10% of every run

**Your answer:**

**7.** Over 18 runs, where did the time of a run go, and what follows for making the agent faster?

- A. About 99% into requests to the model (tools 20 to 135 ms each); and within a request, writing is slow (about 14 tokens per second) while reading is fast, so cut steps and the length of what the model writes
- B. Mostly into the tools; make the database faster
- C. Mostly into the tracer; switch it off
- D. Equally into the model and the tools

**Your answer:**

**8.** A trace of the data agent holds the user's question, the SQL, pieces of the handbook and order ids. What does `content=False` keep?

- A. Everything, but encrypted
- B. Only the final answer
- C. Names, times, sizes, token counts, statuses and the prompt's fingerprint, but no text: enough to see where time and money went, not why an answer was wrong
- D. Nothing at all: no file is written

**Your answer:**

**9.** Our spans use names such as `gen_ai.usage.input_tokens` and `gen_ai.tool.call.id`. What did the current OpenTelemetry documents say about them?

- A. They are stable and will never change
- B. They belong to one company's product
- C. They were removed from OpenTelemetry
- D. They are OpenTelemetry's GenAI semantic conventions, now in their own repository and marked Development (the names may still change); we use them where they fit and `orbit.` names for the rest

**Your answer:**

**10.** The model asks for the same call a third time, and the stop rule of 'Knowing when to stop' blocks it before it runs. How does it appear in the trace?

- A. It does not appear: only calls that ran have spans
- B. As a chat span with an error
- C. As a span of normal length with status ok
- D. As an `execute_tool` span of zero length with `orbit.not_run = true`, status error, and the "Not run" message the model read; the root span's stop reason is `repeated_call`

**Your answer:**

**Done?** Check yourself in [Answers: quiz after](#answers-quiz-after).

## Interview questions

After this iteration you can answer these. Pick two, say your answer out loud in under 2 minutes, then compare with the [model answers](#answers-interview-questions) at the end of this page.

A few words appear in almost every question:

- **LLM** (large language model): a program that learned from a huge amount of text to guess the next piece of text, one **token** (a small piece of text) at a time.
- **Agent:** a program in which the LLM chooses the next step (which tool to call, with what), in a loop, until it gives a final answer.
- **Trace, span:** the record of one run, made of timed pieces (the run, each model request, each tool call) in a tree.

### AI engineering

**1. How do you monitor and debug agents in production?**

*A trace per run with spans; what each span holds; linking answers to traces; numbers from many traces; alerts; quality checks on samples.*

**2. How do you keep an agent's cost and latency under control?**

*Measure first (tokens read and written, steps, time per span); where our money and time went; limits; fewer tokens per step; fewer steps; caching and smaller models.*

**3. What do you record for one LLM call and one tool call?**

*Ids and parent; times; model, settings, usage, finish reason; tool name, call id, arguments, result, attempts, errors; what you do not copy.*

**4. What is sensitive in an agent's traces, and what do you do about it?**

*Questions, prompts, results, ids; cut, mask, leave out; access, retention, external storage; OpenTelemetry's opt-in.*

**5. Your agent uses both retrieval and tools. Where can the two collide, and how do you make such failures visible?**

*Two sources for one fact; the promise question; quiet failures; traces and checks that compare sources.*

**6. Would you write your own tracer or use OpenTelemetry?**

*What ours taught; what the SDK, exporters and collectors add; keep the convention's names; Development status.*

### From the question banks

The folder [questions/](../../questions/) holds three lists of interview questions, with an estimate of how often each one is asked: **AI** (AI engineering), **DE** (data engineering) and **ML** (machine learning engineering). The plan gives this iteration three questions from the AI bank:

| Question | In plain words | Where the answer is |
|---|---|---|
| AI 143 | How do you monitor and trace an agent in production? | [Interview question 1](#1-how-do-you-monitor-and-debug-agents-in-production), [Theory, parts 2, 3 and 10](#10-monitoring-and-debugging-agents-in-production) |
| AI 144 | How do you keep an agent's cost and latency under control? | [Interview question 2](#2-how-do-you-keep-an-agents-cost-and-latency-under-control), [Theory, parts 5 and 10](#5-tokens-time-and-cost-per-run) |
| AI 145 | In an agent with both retrieval and tools, where do the two compete, and how do you make failures observable? | [Interview question 5](#5-your-agent-uses-both-retrieval-and-tools-where-can-the-two-collide-and-how-do-you-make-such-failures-visible), [Theory, parts 6 and 10](#6-three-things-the-traces-showed-that-the-answers-hid) |

## Finish

1. Add a row for this iteration to the [progress table](../README.md#progress), with your two quiz scores and the date, for example:

```
| 164 | [See what the agent did: tracing](phase-14-agents/164-see-what-the-agent-did-tracing.md) | Build | 7/10 | 9/10 | 2027-08-12 |
```

2. Add what you measured to the [scoreboard](../../docs/scoreboard.md), with your own numbers from the practice (put the next free number in the first column):

```
| N | 164 · See what the agent did: tracing | Qwen3-8B, temperature 0: the data agent (handbook, SQL, prediction service) with and without our tracer (standard library, OpenTelemetry GenAI names); 6 questions from labs 162 and 163 × 3 runs; a fake model for the tracer alone | tokens and replies identical in 18 of 18 pairs; tracer alone +0.38 ms per run (63 µs per span); trace median 10,856 bytes (4 to 6 spans); time in model requests 99.2%, tools 0.7%; cost per run $0.0069 at the ASSUMED price (median); promise question: wrong step found from the trace (SQL on the purchase date after a search result that said "month of the delivery") | real runs: medians 14.20 s without, 14.43 s with (difference per pair −2.99 to +1.84 s: noise); first search of a fresh program 9.8 s (cold start); a right answer hid a failed query in 3 of 3 runs (40% of its time); no texts 4,896 bytes (45%); masked ids: no id left in any trace | `uv run python scripts/agent_tracing_demo.py --micro`; `CUDA_VISIBLE_DEVICES=0 uv run python scripts/agent_tracing_demo.py`; `... --runs 1 --redact`; `... --runs 1 --no-content`; `uv run python -m orbit.agent.tracing stats` |
```

3. Update the counts in the README (how many iterations you have finished, how ready you are for each interview, how far the next milestone is):

```bash
uv run python scripts/build_roadmap.py
```

4. Save a snapshot of your work in git (the project's history) and upload it:

```bash
git status
git add -A
git commit -m "Iteration 164: See what the agent did: tracing"
git push
```

## Answers

Open each part only after you have answered its questions.

### Answers: quiz before

**1. D.** Taught in 'Function calling': each call in `message.tool_calls` has an id (`call_` and 24 hexadecimal digits on our server); the client answers each call with a message `{"role": "tool", "tool_call_id": ..., "content": ...}`, and the server refuses tool messages that answer no open call, or calls left unanswered. (Qwen's template pairs results with calls by their order, so the order matters too.) This page writes the same id on each tool span as `gen_ai.tool.call.id`.
*Why not the others:* A: the id says nothing about tokens. B: the model learns nothing about speed from it. C: it names one call, not a place in the list of tools.

**2. B.** Taught in 'The agent loop from scratch' (and 'Knowing when to stop' added `finish_reason`): a `Step` has `text`, `calls` (each a `ToolUse` with name, arguments, ok and result), `usage` from the server, `seconds` of the request and `tool_seconds` of the tools. It is the loop's own short record; this page's trace adds ids, a tree, times per tool call, attempts and requests inside tools.
*Why not the others:* A: the final answer is one field of the run, not of a step. C: the loop never sees the template's tokens; the server does. D: nothing in the loop reads the graphics card.

**3. D.** Taught in 'Workflow or agent?': the rules workflow never changed its path (its routing is code), the agent changed it on 4 questions and flipped between right and wrong on 8, because each step is its own choice each time (on one run it called `days_between` and was right, on others it counted in its head and was wrong). So to know what an agent did, you must record each run's steps: one run tells you nothing certain about the next.
*Why not the others:* A: the agent won where no path existed (the open questions). B: the agent's path changed. C: the rules workflow was right more often.

**4. A.** Taught in 'Knowing when to stop': cost = (10,000 × 0.50 + 200 × 2.00) ÷ 1,000,000 = (5,000 + 400) ÷ 1,000,000 = $0.0054.
*Why not the others:* B: all 10,200 tokens at $1.00 per million. C: the two prices swapped (10,000 × 2.00 + 200 × 0.50). D: dividing by a thousand instead of a million.

**5. C.** Taught in 'When tools fail': `Attempt(tool, number, outcome, seconds, wait)`, one per attempt of every call, in order, including the fallback tool's. This page reads the new entries after each call and puts them on the tool span (`orbit.attempts`, `orbit.attempt.outcomes`), with one child span per attempt when there were several.
*Why not the others:* A: successful attempts are recorded too ("ok", "empty"). B: the arguments and results are not in it. D: it holds a record per attempt, not a counter.

**6. C.** Taught in 'Tools the model uses correctly': each well-described tool costs about 100 to 280 tokens on every request, and reading 50 tool descriptions took about 2 seconds before the model wrote anything, four times the time of 7 tools, while accuracy moved from 32 to 29. On a paid service those tokens are billed on every request of every conversation. This page's traces show the same effect for the system prompt: prompt tokens are 94% of a run's cost.
*Why not the others:* A: accuracy went down a little. B: the server is stateless; every request carries the tools again. D: every offered tool is in the prompt, called or not.

**7. B.** Taught in 'The data agent, version one': three runs gave 21 of 28 each time, but the wording of three answers changed, and one change made an answer worse while its grade stayed the same. Temperature 0 fixes the rule for choosing the token; the graphics card does not always add numbers in the same order, and a tiny difference can tip a close choice. So read answers (and, from this page on, their traces), not only scores.
*Why not the others:* A: the runs were not identical. C: the grades were right by the grading rules; the answer was worse in a way the rule did not test. D: the database is read only and did not change.

**8. C.** Taught in 'The agent asks a model': the check finds percentages that no tool gave, at the precision written; it cannot see a real number put in the wrong place (an answer gave another order's 36.3%), and an invented rule with no number passes. So the page also graded facts per question and read answers. A trace makes such a reading fast: each number can be followed to the span that produced it.
*Why not the others:* A: that is exactly what it finds. B: no tool gave 6.19%, so the check marks it as invented (the arithmetic should be done by the database or by code). D: numbers from the question are allowed on purpose.

**9. A.** Taught in 'A prediction service', part 7: the load script asked Python to report its garbage collector, and the slow request contained a collection of the oldest generation of 40 to 42 ms in the load script, not in the service. Lesson: before you blame the service, check the client. Our trace has the same lesson at a larger scale: the span measures from the client's side, the server's log from its side, and the difference is the way between them.
*Why not the others:* B: Server-Timing showed the time outside the service, and `/health`, which reads nothing, had it too. C: the model is loaded once, at the start. D: everything ran on one computer, and the slow request came at the same count every run, not at random.

**10. D.** Taught in 'Generators, decorators and context managers': `@timed` above `@retry` is `timed(retry(...)(f))`, so the timer is outside and sees one call of 30.4 ms; swapped, the retry is outside and calls the timed function three times. Neither is wrong: decide whether you want the time of the step for the caller or of each try. This page's tool span is the outer timer (the whole call with all attempts), and its attempt spans are the inner ones.
*Why not the others:* A: it works in both places; it measures different things. B: each attempt took about 10 ms. C: the inner timer showed every attempt.

### Answers: quiz after

**1. C.** Theory part 2: every span has the trace id of its run, its own span id and its parent's span id; the root span (the whole run) has no parent. The viewer builds the tree from the parent ids, and draws it in the order of the start times.
*Why not the others:* A: the file is sorted by start time, and order alone cannot show nesting. B: the names differ (run, chat, execute_tool, attempt). D: the times only place the bars; the parents make the tree.

**2. A.** Theory part 4: the loop talks to the world through `post` and the tools' functions; `wrap_post()` and `wrap_tools()` put a span around each, the idea of a wrapper from 'Generators, decorators and context managers'. The loop's code is unchanged; with `tracer=None` nothing changes, and the old tests pass.
*Why not the others:* B: the server's log has no tool calls and no tree. C: the model's description could be wrong; the record must come from code. D: no copy of the loop exists.

**3. B.** Theory part 5: every answer of the server carries `usage` with `prompt_tokens` and `completion_tokens`; `end_chat()` copies them. The root span adds up all chat spans, including requests made inside a tool.
*Why not the others:* A: words are not tokens; never estimate what the server reports. C: the price turns tokens into dollars, not the other way. D: the file's size has nothing to do with the tokens.

**4. A.** Theory part 5: (14,069 × 0.50 + 241 × 2.00) ÷ 1,000,000 = (7,034.5 + 482) ÷ 1,000,000 = $0.0075. The prompt tokens are 94% of it.
*Why not the others:* B: all 14,310 tokens at $1.00 per million. C: all tokens at the completion price. D: divided by a thousand instead of a million.

**5. B.** Theory part 6: the `search_handbook` span's result contains "counted in the **month of the delivery**"; the next `query_database` span's arguments filter on `order_purchase_timestamp` in August. The search and the tool did their jobs; the model wrote the wrong query with the right definition in front of it (because the description of the database, read at every step, says the day of an order is its purchase date).
*Why not the others:* A: the right page was found and cited. C: the database returned exactly what the query asked for (393 of 6,351 for orders bought in August). D: the trace shows it in two spans.

**6. B.** Theory part 7: `--micro` ran 2,000 runs of a fake model without and with the tracer: 0.38 ms more per run (three runs: 0.376, 0.380, 0.387), about 63 µs per span, most of it writing the file. The real runs had medians of 14.20 and 14.43 s, but the difference per pair ranged from −2.99 to +1.84 s, and the same question took 17.0 to 19.0 s without any tracer: noise much larger than the tracer.
*Why not the others:* A: a second per run is noise, not the tracer. C: wrapping and writing cost a little time; it was measured. D: 0.38 ms of a 14-second run is about 0.003%.

**7. A.** Theory part 5: median shares 99.2% in model requests and 0.7% in tools; tools took 20 to 135 ms; a request 2 to 9 s. The request that wrote 126 tokens took 9.0 s; the one that read 3,909 tokens and wrote 22 took 2.1 s in all. So time follows steps and written tokens; money follows read tokens.
*Why not the others:* B: tools were under 1%. C: the tracer adds 0.38 ms per run. D: the model took more than a hundred times the tools' time.

**8. C.** Theory part 8: `content=False` keeps no text (no question, no SQL, no handbook text, no ids), but keeps names, times, sizes, tokens, statuses and the system prompt's fingerprint. That is OpenTelemetry's default for GenAI content. It answers "where did the time and money go?", not "why was this answer wrong?"; masking (`mask_ids`) and cutting are the steps in between.
*Why not the others:* A: our tracer encrypts nothing; it leaves texts out. B: the answer is text, so it is left out too. D: the file is written, without texts.

**9. D.** Theory part 3: the GenAI conventions moved to the repository `semantic-conventions-genai`, and every GenAI span and `gen_ai.` attribute there is marked Development. Our tracer uses their names where they fit (`gen_ai.operation.name`, `gen_ai.usage.input_tokens`, `gen_ai.tool.call.id`, ...) and `orbit.` names for what they do not cover (`orbit.step`, `orbit.cost.usd_assumed`, `orbit.not_run`).
*Why not the others:* A: Development means they may still change. B: they are an open standard, not a product. C: they moved, they were not removed.

**10. D.** Theory part 3: a blocked call never reaches its tool, so no wrapper sees it; `record_run()` finds its id in the tool messages of the conversation and adds a span of zero length, marked `orbit.not_run`, with the message the model read. The test `test_a_call_blocked_by_a_stop_rule_is_seen_in_the_trace` checks it.
*Why not the others:* A: that would hide exactly what you look for when a run ends early. B: the chat span that asked for it is ok; the call is the problem. C: it never ran, so it has no length, and it did not succeed.

### Answers: interview questions

Read these only after you have answered out loud. The words in **bold** are the proper technical terms: use them in a real interview. The plain explanation next to each one is for you, so you understand what you are saying.

#### 1. How do you monitor and debug agents in production?

- **A trace per run**, made of **spans** in a tree: the run (root), every LLM call, every tool call, retries, and calls that were blocked or never ran. Each span: trace id, span id, parent id, start and end, status, attributes.
- **What a span holds**: for an LLM call, model, settings, **token usage** from the provider, finish reason, the calls requested, the response id (to join the provider's logs); for a tool call, the tool, the **call id**, arguments, result (truncated), attempts, error type. Use **OpenTelemetry**'s GenAI semantic conventions for the names (they are marked Development).
- **Instrument at the edges**: wrap the LLM client and the tools; the agent loop stays unchanged. Check that tokens and outputs are identical with tracing on (ours: 18 of 18) and measure the overhead (ours: 0.38 ms per run).
- **Debug** from the trace: which step went wrong. Our wrong "6.19%" answer: the search returned the right definition ("month of the delivery") and the next SQL filtered on the purchase date. Link every answer to its trace id, so a complaint leads to the run.
- **Monitor** with metrics from traces: runs per minute, **p50/p95 latency** per run, steps, tokens and **cost per run**, stop reasons, tool error rates (ours: 3 of 12 queries failed, all repaired), invented citations or numbers; dashboards and alerts on them.
- **Quality**: traces say what happened, not whether it was right: score samples with evals and judges, grade trajectories, replay traces after a change.
- **Production plumbing**: the SDK, an **exporter** (OTLP), a **collector** with **sampling** (head, or tail: keep all errors and slow runs) and redaction, a backend to search and draw traces; **content capture opt-in**, access control and retention.

#### 2. How do you keep an agent's cost and latency under control?

- **Measure per span first**: tokens read and written per request, steps per run, time per span. Ours: 99% of the time in LLM requests; tools 20 to 135 ms. Prompt tokens were 94% of the cost; writing (about 14 tokens per second) decided the time.
- **Cost follows tokens read**: every step re-reads the system prompt and the conversation. Shrink what is read every step (our database description is about 3,500 tokens; fewer tool descriptions; retrieved tools), and use the provider's prompt caching where it exists.
- **Latency follows steps and tokens written**: fewer steps (fix failing tool calls: one failed query cost 40% of a run), shorter answers (max_tokens, concise instructions), parallel tool calls for independent lookups, streaming the final answer.
- **Hard limits per run**: steps, wall-clock seconds, a token or money budget, with an honest partial answer when hit ('Knowing when to stop').
- **Route**: a workflow or a smaller model for the easy, frequent cases; the agent only for open-ended ones; cache answers to repeated questions.
- **Watch it**: cost and p95 latency per run on a dashboard, with budgets per team or user and alerts.

#### 3. What do you record for one LLM call and one tool call?

- **Both**: trace id, span id, parent id, name (`chat <model>`, `execute_tool <tool>`), kind (CLIENT for the call to the model server, INTERNAL for our tool), start and end time, status and error type.
- **LLM call**: provider and model, request settings (temperature, max tokens, tool choice), the tools offered (names), the response id and model, finish reasons, input and output tokens, the tool calls it asked for, the output text, the cost at your price.
- **Tool call**: tool name and type, the call id the model wrote, the arguments, the result as the model read it (truncated, with its full size), the number and outcome of attempts (with a child span per retry), and calls that never ran (zero-length spans with the message the model got).
- **Not copied everywhere**: the conversation is resent on every request; store each piece once (system prompt on the root, each output on its LLM span, each result on its tool span), or store content externally with a reference.

#### 4. What is sensitive in an agent's traces, and what do you do about it?

- **What is in them**: user questions, the system prompt, retrieved documents, SQL and rows from company data, ids of customers and orders, model outputs. OpenTelemetry treats instructions, inputs and outputs as sensitive and makes capturing them **opt-in** (`OTEL_INSTRUMENTATION_GENAI_CAPTURE_CONTENT`, default `NO_CONTENT`).
- **Controls**: truncate (a size cap, with the full size kept; beware of cutting the evidence), **mask or pseudonymize** ids (our stable SHA-256 masks: the same order can be followed, not read), leave content out in production (names, times, tokens, statuses, a prompt fingerprint), or store content in a separate store with its own access rules and keep only references on spans.
- **Around them**: access control on the tracing backend, **retention** (delete after N days), redaction in the collector, care with hosted tracing vendors (another processor of user data), and telling users.

#### 5. Your agent uses both retrieval and tools. Where can the two collide, and how do you make such failures visible?

- **Two sources for one fact**: retrieved documents (our handbook: "counted in the month of the delivery") and a tool with its own description (the database's schema text: "the day of an order is its purchase date"). When they disagree, the model may follow either; ours followed the one read at every step, and cited the other.
- **Quiet failures**: nothing crashes. Other examples: an empty search the model ignores and answers from memory; a tool that is down and an answer written without it; a stop rule that blocked a call; a failed query silently repaired.
- **Make them observable**: record each step's inputs and outputs (traces), attribute each claim to its source (citations checked against what this run retrieved; numbers checked against tool results), and compare sources by code where possible (a rule's definition vs the SQL's filter). Count these events per run and alert on them.
- **Fix the cause**: one source of truth for definitions (keep the schema description consistent with the documents), and a rule in the prompt for which source wins.

#### 6. Would you write your own tracer or use OpenTelemetry?

- **Own, to learn and for a small tool**: ours is about 560 lines of code on the standard library; it taught the model (spans, ids, parents, attributes), it debugs our agent, and it writes JSONL.
- **OpenTelemetry for a product**: the SDK propagates context across threads, async code and services (the `traceparent` header), instrumentations cover libraries for free, exporters batch and send with OTLP, collectors sample and redact, and many backends can read the result.
- **Either way**: use the GenAI semantic convention's names, so moving is a change of plumbing, not of meaning; and keep the mapping in one place, because the conventions are still marked Development.

### Answers: practice

**Step 4.** The search result says the late delivery rate is "counted in the **month of the delivery**"; the query filters on `order_purchase_timestamp` between 2018-08-01 and 2018-09-01, the month of the **purchase**. The wrong step is the model's query in step 2: it had the right definition in front of it. The citation `[definitions-of-numbers § Delivery]` only shows that a search returned that piece, not that the query followed it. The "expected threshold" of the final answer is in no tool result: the model added it. The right count, 553 late of 8,314 delivered (6.65%), comes from the same query with `order_delivered_customer_date` in August.

---

<!-- nav:start -->
**Previous:** [163 · The agent asks a model](163-the-agent-asks-a-model.md) · **Next:** [165 · Review: agents](165-review-agents.md) · [Phase 14: From chat to agent](README.md) · [Roadmap](../../ROADMAP.md)

**Next milestone:** *Your first A/B test decides which model is better.* (The first A/B test, in 47 iterations)
<!-- nav:end -->
