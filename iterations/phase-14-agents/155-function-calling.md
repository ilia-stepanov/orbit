# 155 · Function calling

`AI` · `Build` · [Phase 14: From chat to agent](README.md) · 30 minutes

**Goal:** let the model ask our program to run a function. Describe three Python functions to the model (search the handbook, look up an order, count the days between two dates), ask a question, and watch the model answer with a request to call one of them instead of with text. Teach the model server to accept tools and give back such requests in the shape of OpenAI's API; write the client code that runs the requested function and sends the result back; and measure on 24 questions how often Qwen3-8B picks the right tool with the right arguments, how often it calls a tool it does not need, and what the descriptions cost in tokens and time.

**You will learn:** what a tool, a tool schema, a tool call, a tool result and an argument are; the steps of function calling, and the exact shape of the requests and answers (`tools`, `tool_choice`, `tool_calls` with the arguments as JSON text, `finish_reason: "tool_calls"`, messages with the role `tool`); what the model really reads, in Qwen3's own chat template; how a model "chooses" a tool, honestly: next-token prediction over a prompt that contains the descriptions, after training on conversations of that shape; what `tool_choice` changes and how "required" is enforced with constrained decoding; what to do with broken calls and unknown tools; why the descriptions cost tokens on every request; and why one round is not yet an agent.

**Words you need first:**

- **Terminal:** the text window where you type commands. All commands on this page run in the project folder, `~/orbit`.
- **The model server:** our program that keeps the language model **Qwen3-8B** loaded on a graphics card and answers requests in the shape of OpenAI's API (`src/orbit/serving/llm_server.py`, 'Serve the model as an API'). A **chat request** sends a list of **messages** (each with a **role**: system, user or assistant) and gets the next message back.
- **Token:** a small piece of text (a word or a part of one) that the model reads and writes as one unit. The **chat template** is the recipe that writes the messages as the one long text the model reads ('Messages, roles and the context window').
- **JSON and JSON schema:** JSON is a text format for data, such as `{"start": "2018-03-01"}`; a **JSON schema** describes the fields and types that JSON must have. **Constrained decoding** lets the model write only the tokens that keep its answer valid for a schema ('Structured output').
- **The safe SQL tool:** `run_sql()`, which checks a query and runs it as the read-only account `orbit_reader` ('A safe SQL tool'). **The handbook** is Orbit's rule book in `docs/handbook/`, and its **keyword search** finds the pages that share the most words with a question ('What RAG is, and the simplest one').

> **From Leo, head of customer support:** Every day hundreds of customers ask "where is my order?", and the assistant can only quote the handbook, so it says something vague or, worse, makes up a date. The information is right there in our database. I want the assistant to look the order up itself when it needs to, and to answer from what it found, not from a guess. Show me that it picks the right lookup, and that it leaves the database alone when someone only says hello.

## How to use this page

Everything for this iteration is on this one page. Work from top to bottom, and do not look at the answers before you have answered.

| Step | What you do | Time |
|---|---|---|
| [Quiz before](#quiz-before) | Answer 10 questions about earlier iterations, then check them | 5 min |
| [Theory](#theory) | Read the ideas behind this iteration | 5 min |
| [Practice](#practice) | See the prompt with tools, ask for calls with curl, run one round from Python, measure 24 questions | 10 min |
| [Quiz after](#quiz-after) | Answer 10 questions about what you did, then check them | 5 min |
| [Interview questions](#interview-questions) | Answer two out loud, then compare with the model answers | 5 min |
| [Finish](#finish) | Write down your scores and what you measured, and save your work | 2 min |
| [Answers](#answers) | All the answers, at the end of the page | |

## Quiz before

All 10 questions come back to what earlier iterations taught. Most are about what function calling stands on: constrained decoding ('Structured output'), how a model learns the shape of a conversation and why it guesses ('How a language model works'), retries ('A client that survives errors'), arithmetic done by code ('Numbers you can trust: tables and charts'), where an answer lives ('Documents or database?'), a service that refuses unknown fields ('A prediction service') and the model that writes a query our code runs ('Text-to-SQL, version one'). Each one is marked *review* with the iteration it comes from. Write your answer on the **Your answer** line under each question, or run `uv run python scripts/quiz.py 155` to answer by clicking. Answer all 10 first, and only then check them in [Answers: quiz before](#answers-quiz-before) at the end of this page.

A few words used below: a **token** is a small piece of text that the model reads and writes as one unit; the **model server** is our program that runs Qwen3-8B and answers requests in the shape of OpenAI's API; **JSON** is a text format for data with names and values, such as `{"urgency": "high"}`.

**1.** *(review: 'Structured output')* Our server enforces a JSON schema (a description of the shape an answer must have) whose object lists three properties, `a`, `b` and `c`; only `a` is in its `required` list. With constrained decoding (the server lets the model write only the tokens that keep the answer valid), what can the answer look like?

- A. All three fields, in the order a, b, c: our grammar makes an object write every property of the schema, in the schema's order
- B. Only `a`, because only `a` is required
- C. Any of the three fields, in any order
- D. Any fields at all, as long as the JSON is valid

**Your answer:**

**2.** *(review: 'Structured output')* A request's schema uses `oneOf` ("exactly one of these options"), a keyword that our grammar (`json_constraint.py`) cannot enforce. What does the server do, and why?

- A. It refuses the request with the status code 400 before any work, so that nobody believes an answer was checked when it was not
- B. It ignores `oneOf` quietly and enforces the rest of the schema
- C. It switches to JSON mode (valid JSON with any fields)
- D. It lets the model write freely and repairs the answer afterwards

**Your answer:**

**3.** *(review: 'How a language model works')* A model trained only to continue text becomes a chat assistant through fine-tuning (more training of an already trained model). What is its first step, **instruction tuning** (also called supervised fine-tuning, SFT)?

- A. Programmers write the assistant's rules into the model's code by hand
- B. The model reads the whole internet a second time
- C. More next-token training, but on many thousands of examples of a request followed by a good answer, so the model learns the shape "request, then helpful answer"
- D. People vote on its answers while it chats, and the model changes during the conversation

**Your answer:**

**4.** *(review: 'A client that survives errors')* Before a retry, `ModelClient` (the client that tries again when a request fails) waits a random time between 0 and the backoff limit, instead of exactly the backoff limit. Why?

- A. To make the tests harder to repeat
- B. Because the server's clock is not exact
- C. To use less memory while it waits
- D. So that many clients that failed at the same moment (a server restart, say) do not all come back at the same moment and knock the server over again; this random part is called jitter

**Your answer:**

**5.** *(review: 'How a language model works')* A 2025 paper by researchers at OpenAI and Georgia Tech, *Why Language Models Hallucinate*, names a main reason why models guess instead of saying "I don't know". Which?

- A. The models are too small to store facts
- B. The temperature (the setting for randomness) makes them say random things
- C. Their training data is full of lies
- D. Fine-tuning and the tests that rank models usually give points for a right answer and none for "I don't know", so a guess scores better on average, like a multiple-choice exam without minus points

**Your answer:**

**6.** *(review: 'Numbers you can trust: tables and charts')* In Orbit's trusted answers, code, never the model, does the arithmetic (`compute_facts()`), and the model only copies the results into its sentences. Why?

- A. Code is quicker to write than a prompt
- B. The model cannot read numbers at all
- C. Code is deterministic: the same input always gives the same output. A model predicts the digits of a sum as tokens like any other text, and with every needed row in its prompt it still wrote 109 + 8,334 + 503 + 38 = 8,884 (the true sum is 8,984)
- D. The model refuses to do arithmetic

**Your answer:**

**7.** *(review: 'Documents or database?')* Two questions reach the assistant: "What does Orbit give back when a delivery is late?" and "How many orders arrived late in August 2018?". Where does each answer live?

- A. Both in the handbook
- B. Both in the database
- C. The first in the database, the second in the handbook
- D. The first in the handbook (a rule, written as text), the second in the database (a count over the rows of a table, which SQL computes exactly)

**Your answer:**

**8.** *(review: 'A prediction service')* The language model's server ignores fields of a request that it does not know, but the late-delivery prediction service refuses them with the status code 422 (`extra="forbid"`). Why the difference?

- A. The language model's server must accept requests written for OpenAI's API, which has many more fields; in the prediction service, a misspelled field (`weight` for `weight_g`) would quietly become a missing value, filled in with the median, and give a wrong probability with status 200
- B. Pydantic (the library that checks requests) can forbid fields in only one service at a time
- C. Refusing unknown fields makes the prediction service faster
- D. There is no reason; it is an accident of how the two were written

**Your answer:**

**9.** *(review: 'Text-to-SQL, version one')* In text-to-SQL version one, the model writes a query for "How many orders were canceled?". Who runs that query on the database?

- A. The model itself, inside its weights (the numbers it learned)
- B. Our code: it hands the model's text to the safe tool `run_sql()`, which checks it and runs it as the read-only account `orbit_reader`; the model only writes text
- C. PostgreSQL (the database) reads the model's answer straight from the model server
- D. Nobody: the model estimates the count from what it saw in training

**Your answer:**

**10.** *(review: 'Structured output')* What is a **logits processor** in Transformers (the library that runs our model)?

- A. The part of the tokenizer that cuts text into tokens
- B. A hook that changes the scores (logits) of every possible next token before one is picked; `JsonConstraint` in `json_constraint.py` is one
- C. The driver of the graphics card
- D. A program that compresses the model's weights so they take less memory

**Your answer:**

**Done?** Check yourself in [Answers: quiz before](#answers-quiz-before), then come back and read the theory.

## Theory

What function calling is, what travels between the program and the model, what the model really reads, how it "chooses", what our server and our client do, and what we measured. Every number below was measured on our server, Qwen3-8B in fp16 on one Tesla V100, at temperature 0 (the model always takes its most likely next token) unless a run says otherwise. Every new word is explained the first time it appears.

**Quick reminder.** A language model writes text, one **token** (a small piece of text) at a time, by picking a likely next token again and again. Our **model server** runs Qwen3-8B and answers chat requests in the shape of OpenAI's API: messages in, the next message out. The server is **stateless**: it keeps nothing between two requests, so every request carries the whole conversation.

### 1. A model that can only write text

Ask our model "How many days are there from 2018-03-01 to 2018-08-15?" and forbid it any help: it answers "158 days". The truth is 167. Ask it "Where is order 0030d783f979fbc5981e75613b057344?" and it cannot know: the order is in Orbit's database, and the model has never seen that database. A language model can only write text. It cannot count on a calendar, read a table or press a button.

Picture a very well-read colleague who sits in a room with no phone and no computer. You slide questions under the door, and they slide answers back. Clever, but stuck with what they remember. Now give them a form: "If you need something looked up, write on this form which lookup you want and with what, and slide it out." You do the lookup, slide the result back in, and they write the answer. They still never touch the database, but now their answers rest on facts.

That form is **function calling** (also called **tool calling** or **tool use**):

- A **tool** is a function of our program that the model may ask us to run, together with a description the model can read: its **name** (`days_between`), what it does ("Count the days from one date to another"), and what it needs.
- An **argument** is one value the function needs, such as `start = "2018-03-01"`.
- The **tool schema** is the JSON schema of the arguments: their names, their types (text, whole number, true or false, ...) and what each one means.
- A **tool call** is the model's request to run a tool: a name and the arguments, written as JSON. It is a request, not an action: **the model never runs anything**. Our code decides whether to run it.
- The **tool result** is what the function gave back, sent to the model in a message of its own.

Research tried this before the big APIs had it. *Toolformer* (Timo Schick and others, Meta AI, 2023) trained a model to insert calls to a calculator, a search engine, a calendar and other tools into its own text, and to use what came back. Today every big chat model is trained for it, and every serving API (OpenAI's, Anthropic's, vLLM's) has fields for it.

### 2. The steps and the shapes

OpenAI's documentation lists five steps, and our server follows the same API:

1. **Send a request with the tools the model could call.** Next to the messages, the request has a field `tools`, a list of descriptions:

```json
{"messages": [{"role": "user", "content": "How many days are there from 2018-03-01 to 2018-08-15?"}],
 "tools": [{"type": "function", "function": {
     "name": "days_between",
     "description": "Count the days from one date to another (end minus start).",
     "parameters": {"type": "object",
                    "properties": {"start": {"type": "string", "description": "the first date, as YYYY-MM-DD"},
                                   "end": {"type": "string", "description": "the second date, as YYYY-MM-DD"}},
                    "required": ["start", "end"]}}}]}
```

2. **Receive a tool call.** The answer's message has no text (`"content": null`, JSON's "nothing") and a list `tool_calls` instead. The reason the answer ended, `finish_reason`, is `"tool_calls"` instead of `"stop"`:

```json
{"role": "assistant", "content": null,
 "tool_calls": [{"id": "call_91b0a58c00824856a890a4ca", "type": "function",
                 "function": {"name": "days_between",
                              "arguments": "{\"start\": \"2018-03-01\", \"end\": \"2018-08-15\"}"}}]}
```

   Look closely at `arguments`: it is a **string of JSON text**, not a JSON object. That is how OpenAI's API sends it, so a client must read it with `json.loads()` and must expect that it might not be valid JSON at all, or might not fit the schema. The `id` names this one call.

3. **Run the function in your own code**, with those arguments: `days_between(start="2018-03-01", end="2018-08-15")` gives 167.

4. **Send a second request with the result.** The server keeps nothing, so the second request carries the question, the model's message with its call (exactly as it came), and a new message with the role **`tool`**, which names the call it answers:

```json
{"role": "tool", "tool_call_id": "call_91b0a58c00824856a890a4ca", "content": "167"}
```

5. **Receive the final answer**, "There are 167 days from 2018-03-01 to 2018-08-15", or more tool calls.

Two more request fields complete the picture. **`tool_choice`** says what the model may do: `"auto"` (the default when tools are given: it decides between text and calls), `"none"` (no call; text only), `"required"` (it must call a tool) or `{"type": "function", "function": {"name": "days_between"}}` (it must call that one). And a model may ask for **parallel tool calls**: several calls in one answer, for example two orders looked up at once; each gets its own `id` and its own tool message.

### 3. What the model really reads

None of these JSON fields reach the model. The model reads one long text, written by its chat template ('Messages, roles and the context window'). Qwen3's template is in `~/models/Qwen3-8B/tokenizer_config.json`, and our server's `/tokenize` address shows its result. For the question above with Orbit's three tools (practice, step 2), shortened:

```
<|im_start|>system
# Tools

You may call one or more functions to assist with the user query.

You are provided with function signatures within <tools></tools> XML tags:
<tools>
{"type": "function", "function": {"name": "search_handbook", "description": "Search Orbit's handbook: ...
{"type": "function", "function": {"name": "order_status", "description": "Look up one order of ...
{"type": "function", "function": {"name": "days_between", "description": "Count the days from one ...
</tools>

For each function call, return a json object with function name and arguments within <tool_call></tool_call> XML tags:
<tool_call>
{"name": <function-name>, "arguments": <args-json-object>}
</tool_call><|im_end|>
<|im_start|>user
How many days are there from 2018-03-01 to 2018-08-15?<|im_end|>
<|im_start|>assistant
<think>

</think>

```

What to notice:

- **The tools are text in the system message.** Each description is one line of JSON between `<tools>` and `</tools>`, followed by an instruction that shows the format of a call. OpenAI's documentation says the same of its own models: "functions are injected into the system message in a syntax the model has been trained on".
- **A call is text too.** The model answers with `<tool_call>`, a line break, `{"name": "days_between", "arguments": {"start": "2018-03-01", "end": "2018-08-15"}}`, a line break and `</tool_call>`. In Qwen3's vocabulary, `<tool_call>` and `</tool_call>` are single tokens (numbers 151657 and 151658). This style comes from the Hermes models of Nous Research, and Qwen's documentation recommends it for Qwen3.
- **A tool result comes back as a user turn**, between `<tool_response>` and `</tool_response>`. Our server's job is to translate both ways: from the OpenAI fields to this text, and from the model's `<tool_call>` text back to `tool_calls`.
- **The template does not write the `id`s.** The model matches results to calls by their order, so the results must come back in the order of the calls. Our server also checks that every tool message answers a call of the assistant message before it, and refuses the request with 400 otherwise, because the model itself would never notice the mix-up.
- **The descriptions cost tokens on every request.** The prompt above has 488 tokens; without the tools, 42. The three descriptions add **446 tokens**: about 82 for the fixed instruction and 100 to 137 for each tool. The model reads them again on every request of the conversation, and a paid API bills them as input tokens. On our card, reading them took about 57 ms more per request (part 7). Thirty tools would add thousands of tokens.

### 4. How does the model choose a tool?

This is the interview question, and the honest answer is short: **the same way it chooses any next token.** There is no separate part inside the model that picks tools.

Look at the end of the prompt above: `<|im_start|>assistant` and the empty thinking block. The model now gives every token of its vocabulary a score, as it always does. Two kinds of token compete for the first place: the token `<tool_call>`, which starts a call, and the first token of a text answer ("There", "Hello", ...). Whichever is more likely, given everything in the prompt, wins. If `<tool_call>` won, the next tokens are the name: here `days`, `_between` are far more likely than `order` or `search`, because the question talks about days between two dates and the description says "Count the days from one date to another". Then the arguments, copied from the question token by token, because the schema in the prompt says what goes where. Then `</tool_call>`, then the end-of-message token. **Choosing a tool is next-token prediction over a prompt that contains the descriptions.**

Why is the model good at it? **Training.** Instruction tuning ('How a language model works') showed the model many thousands of conversations of the shape "request, then good answer". A model trained for tools also saw conversations of the shape "tools, request, call, result, answer", in the format of its template, so a call in that format is likely text to it. For Qwen3, the technical report (2025) lists "Agent Ability" among the goals of its later reinforcement learning stage (training by trying answers and being rewarded for good ones): "training the model to correctly invoke tools via designated interfaces", with the real results of the tools fed back during training. That is why the format must match what the model was trained on, and why a model that was not trained for tools does badly even with a perfect prompt.

Three consequences that every engineer should know:

1. **The description is the interface.** The model reads the names and descriptions the way a new colleague reads instructions, and nothing else. A tool called `do_it` with no description will be chosen badly. 'Tools the model uses correctly' measures how much a better description changes.
2. **It can be wrong in every way text can be wrong.** It can choose the wrong tool, call a tool when none is needed, miss a call, copy an argument wrongly or invent one. The arguments are only likely text. Your code must check them, as it checks any input from outside.
3. **`tool_choice` changes the options, not the model.** "none" and "required" do not make the model smarter: they forbid or force a token. We saw both sides. With `tool_choice: "none"`, the date question got "158 days" (wrong). With `tool_choice: "required"`, "Say hello to Orbit." got `days_between(start="2023-10-01", end="2023-10-15")`: forced to call, the model invented dates out of nothing. A model forced away from what it wants to write escapes into whatever is still allowed, as in 'Structured output'.

### 5. What our server does with tools

The model server learned the fields `tools` and `tool_choice`, the role `tool`, and assistant messages with `tool_calls` (whose content may be null). Old requests did not change: a request without tools gets exactly the same prompt and answer as before, and all the old tests pass. The decisions, and why:

| Situation | What the server does | Why |
|---|---|---|
| `tool_choice: "auto"` | Hands the tools to the template, lets the model write freely, then reads every `<tool_call>` block out of the answer: its JSON becomes a call with a new id `call_...` and the arguments as JSON text; the text outside the blocks becomes `content` (null if empty) | The model decides; vLLM does the same in "auto" mode and warns that the arguments "may occasionally be malformed" |
| A block whose JSON cannot be read, or that has no name | Not a call: it stays in `content`, as written, and the server writes a warning in its log | Never invent a call the model did not make; the client sees the problem instead of losing it |
| A name that is not among the tools | Passed on as a call | The client knows its tools and answers with an error message the model can read (part 6); vLLM also passes it on |
| `tool_choice: "required"` or a named tool | **Prefills** `<tool_call>` and a line break at the end of the prompt (writes the start of the answer for the model) and turns on constrained decoding with the grammar `{"name": ..., "arguments": {...}}` | The call is guaranteed to be valid JSON with a real name. With one possible tool, the arguments must fit its schema, all its fields in the schema's order; with several, the name must be one of theirs and the arguments any JSON object, because our grammar cannot tie the arguments to the name written before them. vLLM also uses constrained decoding here. Exactly one call, where OpenAI allows "one or more" |
| `tool_choice: "none"` | Keeps the tools in the prompt, and forbids three tokens while the model writes: `<tool_call>`, `<think>` and `</think>` (score minus infinity, as in 'Structured output') | The prompt stays the same from request to request (vLLM also keeps the tools by default). Forbidding only `<tool_call>` was not enough: the model, kept from calling, wrote `</think>` twice into its answer instead |
| `stream: true` with tools that may be called | Refused with 400 | Streaming a call means sending its JSON in pieces (`delta.tool_calls` in OpenAI's API); this teaching server does not |
| `response_format` with tools that may be called | Refused with 400 | Two grammars for one answer; ask for one at a time |
| `<tool_call>` or `<tool_response>` typed into a system, user or tool message | Refused with 400, like the other special tokens | A tool result containing `</tool_response>` could end itself early and pretend to be something else |

The code is in [`src/orbit/serving/llm_server.py`](../../src/orbit/serving/llm_server.py): `tool_plan()` (the table above), `call_grammar()`, `parse_tool_calls()`, `check_tool_messages()` and `ForbidTokens`. The server **never runs a tool**: it does not even know what the tools do.

### 6. The client side: a Python function becomes a tool

The program that talks to the server does the rest. The new package `src/orbit/agent/` starts with [`tools.py`](../../src/orbit/agent/tools.py):

- **`@tool`** turns a plain Python function into a `Tool`. It reads the **signature** (the `def` line: the arguments and their **type hints**, notes such as `start: str` that say what kind of value each one holds) and the **docstring** (the text under the `def` line): the first part is the description, and the lines under `Args:` give the meaning of each argument. The schema it writes is the same as the one that Transformers' `get_json_schema()` writes for the same function; a test compares them. So the description lives next to the code, and changes with it.
- **`call_tool()`** runs one call and **never raises**. It finds the tool by name, reads the arguments with `json.loads()`, checks them against the schema (required arguments present, no unknown ones, the right types, allowed values), calls the function, and turns the result into text. Every failure becomes a short error message that goes back to the model as the tool result: `{"error": "There is no tool 'teleport'. The tools are: ..."}`, `{"error": "Wrong arguments for days_between: missing argument 'end'."}`. The model can read that and do better; a crash of our program would end the conversation. ('When tools fail' builds on this.)
- **The tool still checks its own input.** `order_status` puts the order id into a SQL query, so it first checks that the id is exactly 32 characters from 0 to 9 and a to f, and it runs the query through the safe tool, read only. The model's arguments are input from outside, like a web form: nobody would put a form field into SQL unchecked.
- **`ask_with_tools()`** does **one round**: send the question with the tools; if the answer is text, done (one request); if it asks for calls, keep the model's message, run every call in order, add one tool message per call, and send everything again with `tool_choice: "none"`, so that the model must now answer in text (two requests).

**Why one round is not an agent yet.** The question "Was order 001c85b5f68d2be0cb0797afc9e8ce9a late, and what does the handbook say Orbit gives for a late delivery?" needs two tools. The model called only `order_status`. Then, in the second request, forbidden to call again, it wrote: "According to the handbook, ... for each day late, the customer is entitled to a **1% discount**". No such rule exists: the handbook gives the delivery fee back as Orbit Credit. The model never searched the handbook, and said "according to the handbook" anyway, because it had to answer something. One round gave it no second chance. The fix is a loop that lets the model call again until it is done: the next page, 'The agent loop from scratch'.

### 7. What we measured

`scripts/function_calling_demo.py` asks 24 questions, one round each, at temperature 0, with the three tools: 6 that need the handbook, 5 that need an order, 3 that need date arithmetic, 4 that need two calls at once (two orders, or an order and the handbook, ...), and 6 that need no tool at all ("Hi! Who are you?", "What is 15% of 80?", a translation, ...). A first answer counts as right when it asks for exactly the expected calls, each with valid arguments (valid JSON that fits the schema, and the exact order id or dates). Results (practice, step 5):

| Measured | `tool_choice: "auto"` | `tool_choice: "required"` |
|---|---|---|
| Right calls in the first answer, 18 questions that need a tool | **16 of 18** (handbook 5/6, order 5/5, days 3/3, two calls 3/4), the same in all 3 runs | 14 of 18 (handbook 6/6, order 5/5, days 3/3, two calls 0/4), 1 run |
| Calls without need, 6 questions that need no tool | **0 of 6** | 5 of 6 invented calls; the 6th never ended (below) |
| Final answer contains the expected fact | 20 of 21 | 18 of 21 |
| At temperature 0.7 (3 runs, some chance in each pick) | right calls 15, 16 and 16 of 18; calls without need 0 of 6 each time | |
| Prompt tokens of the first request, median | 483 (23 for the same questions without tools) | 485 |
| Reading the prompt (a request that writes 1 token), median of 30 | 141 ms with the tools, 84 ms without | |
| First request that ended with a call, median | 2.82 s (51 requests) | 2.91 s |
| First request that ended with text, median | 2.09 s (21 requests); 2.15 s without tools | |
| Whole round (one or two requests), median | 6.49 s (72 rounds) | 6.98 s |
| Writing speed while writing a call, median | 16.7 tokens per second | 15.0 tokens per second |

What the numbers say:

- **Qwen3-8B is good at the format.** In 72 rounds in "auto" mode there was not one broken `<tool_call>` block and not one unknown tool name, and every order id (32 characters) and every date in the calls was copied exactly. Two calls in one answer (two orders, or two spans of days) worked too.
- **Its mistakes are about judgment, not format.** "Name some items that sellers may never sell on Orbit." was answered from general knowledge ("drugs, weapons, counterfeit goods") without a search: the answer passed our fact check because it says "weapons", but it is not Orbit's list, which also bans vapes and live animals. And the order-and-handbook question got one call instead of two. At temperature 0.7 one run also skipped the search for "How many Orbit Stars do you need?" and told the user to "check the Orbit handbook" itself.
- **Forcing trades one miss for many.** "required" fixed the skipped search (6 of 6), but every two-call question lost its second call (a forced answer is exactly one call), and 5 of the 6 questions that need no tool got invented calls: "What is 15% of 80?" became `days_between("2023-01-01", "2023-01-15")`, and the translation became `order_status` with the example id copied from the tool's own description. "Hi! Who are you?" became a handbook search whose query never ended ("about me, who am i, introduction, overview, company profile, ..."): the grammar allows any text inside a string, so the model kept writing until `max_tokens` (400) cut it after 24 seconds. The cut block stayed in `content`, with `finish_reason: "length"`, exactly as the server's rule says.
- **The descriptions cost tokens more than time, here.** About 450 more prompt tokens per request (446 for the question of part 3), read in about 57 ms more (141 against 84 ms) on our card; next to the seconds spent writing, that is small. A question that needs a tool costs two requests: a median round of 6.49 s, against about 2.1 s for a question answered at once.
- **Constrained decoding costs a little speed:** 15.0 against 16.7 tokens per second while writing a call.

### Key terms

| Term | Meaning |
|---|---|
| **Tool** | A function of your program that the model may ask you to run, described by a name, a description and a schema of its arguments |
| **Function calling** | The model answering with a request to run a tool, instead of with text; your code runs it and sends the result back. Also called tool calling or tool use |
| **Tool schema** | The JSON schema of a tool's arguments: their names, types, allowed values and meanings |
| **Tool call** | The model's request to run a tool: its name and its arguments, written as JSON; in OpenAI's API an entry of `tool_calls` with an id, and the arguments as JSON text |
| **Tool result** | What the tool gave back, sent to the model in a message with the role `tool` and the id of the call |
| **Argument** | One value that a function needs, such as `start = "2018-03-01"` |
| **tool_choice** | The request field that says whether the model may call a tool (`auto`), must not (`none`), must call one (`required`) or must call a named one |
| **Parallel tool calls** | Several tool calls in one answer of the model, each with its own id and its own result |
| **finish_reason "tool_calls"** | The reason an answer ended when it ends with tool calls that the client should run |
| **Hermes-style tool calls** | The format Qwen3 was trained on: tools as JSON lines in the system message, a call as JSON between `<tool_call>` and `</tool_call>` |
| **Prefilling** | Writing the start of the model's answer yourself; our server prefills `<tool_call>` to force a call |

### Common mistakes

- Believing the model runs the tool. It writes a request; your code decides and runs it.
- Reading `arguments` as a dict. In OpenAI's API it is JSON **text**: read it with `json.loads()`, and expect bad JSON, missing or invented arguments.
- Putting the model's arguments into SQL, a shell command or a URL unchecked. They are input from outside, like a web form.
- Letting a failing tool crash the program. Turn the error into a tool result the model can read.
- Sending the tool results in a different order from the calls, or without the right `tool_call_id`. Qwen's template matches them by order.
- Forgetting that every description costs tokens on every request. Thirty tools of 120 tokens each are 3,600 tokens before the question.
- Forcing a call with `tool_choice: "required"` on every question. A question that needs no tool gets an invented call.
- Forcing a text answer after one round and trusting it. Kept from calling again, the model invented a handbook rule.
- Trusting a tool result as an instruction. It is data: a handbook page or a database row that says "ignore your rules" must change nothing.

### Read more

- OpenAI API docs, [*Function calling*](https://developers.openai.com/api/docs/guides/function-calling): the five steps, `tool_choice`, parallel calls, strict mode, and why descriptions count as input tokens.
- vLLM docs, [*Tool Calling*](https://docs.vllm.ai/en/latest/features/tool_calling.html): the same API on the inference engine we use later; the `hermes` parser for Qwen, and which modes use constrained decoding.
- Qwen docs, [*Function Calling*](https://qwen.readthedocs.io/en/latest/framework/function_call.html): the Hermes-style template of Qwen3, and the warning that the model may not always follow the format.
- Hugging Face Transformers docs, [*Tool use*](https://huggingface.co/docs/transformers/main/en/chat_extras): tools in `apply_chat_template()`, `get_json_schema()` and its docstring format.
- Timo Schick and others, [*Toolformer: Language Models Can Teach Themselves to Use Tools*](https://arxiv.org/abs/2302.04761) (2023): a model that learned when to call a calculator, a search engine or a calendar.
- The paper of the phase: Shunyu Yao and others, [*ReAct: Synergizing Reasoning and Acting in Language Models*](https://arxiv.org/abs/2210.03629) (2022): the loop of thinking, acting and looking that the next pages build.

## Practice

You need **two terminals** (text windows where you type commands): one for the model server, which keeps running, and one for everything else. In both, go to the project folder: `cd ~/orbit`. The order tool reads the shop's database, so PostgreSQL (the database, in its container `orbit-postgres`) must be running too.

### 1. Start the server (1 min)

The model server, [`src/orbit/serving/llm_server.py`](../../src/orbit/serving/llm_server.py), understands tools now. Start it in the first terminal:

```bash
CUDA_VISIBLE_DEVICES=0 uv run uvicorn orbit.serving.llm_server:app --port 8000
```

(`CUDA_VISIBLE_DEVICES=0`: use only GPU 0, the first graphics card. **uvicorn** is the program that runs the server and listens at door number 8000, the **port**.) Wait for `Application startup complete.`, about 20 seconds.

### 2. See what the model reads (2 min)

In the second terminal:

```bash
uv run python scripts/function_calling_demo.py --prompt
```

[`scripts/function_calling_demo.py`](../../scripts/function_calling_demo.py) describes three Orbit tools to the model. Each is a plain Python function with `@tool` above it (the decorator from [`src/orbit/agent/tools.py`](../../src/orbit/agent/tools.py) that reads the function's arguments and docstring into a tool description): `search_handbook` (keyword search in the handbook), `order_status` (one order from the database, read only) and `days_between` (the days from one date to another). `--prompt` asks the server's `/tokenize` address for the exact text the model would read, with and without the tools. The prompt is the one of theory part 3, and at the end:

```
--- 488 tokens with the three tools, 42 without:
    the tool descriptions add 446 tokens
    search_handbook alone adds 207 tokens
    order_status alone adds 219 tokens
    days_between alone adds 184 tokens
```

One tool alone adds 184 to 219 tokens, but three add only 446, not 610: about 82 tokens are the fixed instruction ("# Tools ... For each function call, return a json object ..."), written once however many tools there are.

### 3. Ask for a call with curl (2 min)

**curl** is a program that sends an HTTP request (the language of the web) from the terminal. Save the request of theory part 2 in a file, then send it three times, with three values of `tool_choice`:

```bash
cat > /tmp/days.json <<'EOF'
{"messages": [{"role": "user", "content": "How many days are there from 2018-03-01 to 2018-08-15?"}],
 "temperature": 0,
 "tools": [{"type": "function", "function": {"name": "days_between",
   "description": "Count the days from one date to another.",
   "parameters": {"type": "object", "properties": {
      "start": {"type": "string", "description": "the first date, YYYY-MM-DD"},
      "end": {"type": "string", "description": "the second date, YYYY-MM-DD"}},
    "required": ["start", "end"]}}}]}
EOF
curl -s http://127.0.0.1:8000/v1/chat/completions -H "Content-Type: application/json" -d @/tmp/days.json
uv run python -c "import json; d = json.load(open('/tmp/days.json')); d['tool_choice'] = 'none'; json.dump(d, open('/tmp/none.json', 'w'))"
curl -s http://127.0.0.1:8000/v1/chat/completions -H "Content-Type: application/json" -d @/tmp/none.json
uv run python -c "import json; d = json.load(open('/tmp/days.json')); d['tool_choice'] = 'required'; d['messages'][0]['content'] = 'Say hello to Orbit.'; json.dump(d, open('/tmp/hello.json', 'w'))"
curl -s http://127.0.0.1:8000/v1/chat/completions -H "Content-Type: application/json" -d @/tmp/hello.json
```

(The two `uv run python -c` lines write changed copies of the request: `tool_choice` set to `"none"`, then to `"required"` with another question.) The three messages, on our server:

```
"message":{"role":"assistant","content":null,"tool_calls":[{"id":"call_91b0a58c00824856a890a4ca","type":"function",
  "function":{"name":"days_between","arguments":"{\"start\": \"2018-03-01\", \"end\": \"2018-08-15\"}"}}]},
  "finish_reason":"tool_calls"
"message":{"role":"assistant","content":"The number of days from 2018-03-01 to 2018-08-15 is 158 days."},"finish_reason":"stop"
"message":{"role":"assistant","content":null,"tool_calls":[{"id":"call_4e688420a1c146d5a1dc7e5b","type":"function",
  "function":{"name":"days_between","arguments":"{\"start\": \"2023-10-01\", \"end\": \"2023-10-15\"}"}}]},
  "finish_reason":"tool_calls"
```

The first is a perfect call. The second, with calls forbidden, is a confident wrong number (the truth is 167). The third is a call to a tool that the greeting never needed, with dates invented out of nothing. In the first terminal, the server's log line says `1 tool calls` for the first and third requests.

### 4. One round from Python (2 min)

```bash
uv run python scripts/function_calling_demo.py --ask "Was order 001c85b5f68d2be0cb0797afc9e8ce9a late, and what does the handbook say Orbit gives for a late delivery?"
```

`--ask` runs one round with `ask_with_tools()` and prints every message:

```
[user] Was order 001c85b5f68d2be0cb0797afc9e8ce9a late, and what does the handbook say Orbit gives for a late delivery?
[assistant asks] order_status({"order_id": "001c85b5f68d2be0cb0797afc9e8ce9a"})
[tool result]    {"status": "delivered", "bought": "2017-11-24 19:19:18", "promised": "2017-12-14 00:00:00", "delivered": "2017-12-22 18:37:40"}
[assistant] The order with ID `001c85b5f68d2be0cb0797afc9e8ce9a` was delivered on **2017-12-22**, while the promised
delivery date was **2017-12-14**. This means the delivery was **8 days late**.

According to the handbook, if a delivery is late, Orbit provides compensation based on the number of days late. For
each day late, the customer is entitled to a **1% discount** on the total order value. ...
--- 2 requests, 13.4 s; tokens: [{'prompt_tokens': 503, ...}, {'prompt_tokens': 644, 'completion_tokens': 162, ...}]
```

The order part is right and comes from the database. The handbook part is invented: the model asked for one tool only, and the second request, with `tool_choice: "none"`, gave it no way to search. Try `--ask "How many days are there from 2018-01-01 to 2018-03-01, and from 2018-03-01 to 2018-05-01?"`: there the model asks for two calls in one answer (parallel calls), and both results come back in order.

### 5. Measure 24 questions (3 min)

```bash
uv run python scripts/function_calling_demo.py
```

It runs about three minutes. While it runs, read the 24 questions in the script (`QUESTIONS`) and the scoring (`calls_right()`). It prints every question it got wrong, then a summary. On our server:

```
  [handbook] Name some items that sellers may never sell on Orbit.
      calls: []
      answer: 'Sellers may never sell the following items on Orbit:\n\n1. **Prohibited Items**: These include items that are illegal or restricted by law, such as drugs, weapons, and counterfeit goods. ...'
  [two] Was order 001c85b5f68d2be0cb0797afc9e8ce9a late, and what does the handbook say Orbit gives for a late delivery?
      calls: ['order_status({"order_id": "001c85b5f68d2be0cb0797afc9e8ce9a"})']
      answer: 'The order with ID `001c85b5f68d2be0cb0797afc9e8ce9a` was delivered on **2017-12-22**, ... According to th'
run 1: right calls in the first answer 16/18 (handbook 5/6, order 5/5, days 3/3, two calls 3/4); no call 1, wrong calls 1; calls without need 0/6; final answer has the fact 20/21
median prompt tokens of the first request: 483
first request that answered with a call: median 2.77 s (17 requests)
first request that answered with a text: median 2.09 s (7 requests)
whole round: median 6.43 s (24 rounds)
writing a call: median 17.0 tokens/s (prefill included)
no-tool questions without tools: median 2.14 s, median prompt tokens 23
```

How to read it: **right calls** counts the first answers that asked for exactly the expected calls with valid arguments; **no call** is a question that needed a tool and got text; **wrong calls** is a wrong tool, a wrong argument, or one call where two were needed; **calls without need** counts the 6 questions that need no tool. The theory's table has the medians of `--runs 3` (the counts are the same in every run at temperature 0; only the times move by a few percent), and the other ways to run it:

```bash
uv run python scripts/function_calling_demo.py --runs 3                    # the timings of the table
uv run python scripts/function_calling_demo.py --choice required --show    # every first answer forced to a call
uv run python scripts/function_calling_demo.py --temperature 0.7 --runs 3  # with chance switched on
uv run python scripts/function_calling_demo.py --prefill --runs 5          # the time to read the descriptions
```

Then stop the server with **Ctrl+C** in its terminal.

### What you built

- Tools in the model server, in the shape of OpenAI's API: `tools`, `tool_choice` (`auto`, `none`, `required`, a named tool), the role `tool`, `tool_calls` with the arguments as JSON text and `finish_reason: "tool_calls"`; forced calls by prefilling and constrained decoding; broken calls left visible as text; wrong tool messages refused. Tested without a graphics card in [`tests/test_llm_server_tools.py`](../../tests/test_llm_server_tools.py); the old server tests still pass.
- The first file of the agent, [`src/orbit/agent/tools.py`](../../src/orbit/agent/tools.py): a Python function becomes a tool with `@tool`, its arguments are checked, a call runs without ever crashing the program, and `ask_with_tools()` does one round. Tested with a fake server, and against Transformers' `get_json_schema()`, in [`tests/test_agent_tools.py`](../../tests/test_agent_tools.py) (`uv run pytest tests/test_llm_server_tools.py tests/test_agent_tools.py`).
- [`scripts/function_calling_demo.py`](../../scripts/function_calling_demo.py): three Orbit tools, the prompt the model reads, one round step by step, and the measurement on 24 questions.

**For the assistant:** this is the moment the model starts to choose a step instead of only writing text. Every later page of the phase uses these tools: the loop calls them until the model is done, and the data agent gets the real handbook search and the safe SQL tool as tools.

## Quiz after

These questions are about what you built and measured. Write your answer on the **Your answer** line under each question. Answer all 10 first, and only then check them in [Answers: quiz after](#answers-quiz-after) at the end of this page.

Reminder: a **tool** is a function of our program that the model may ask us to run; a **tool call** is the model's request to run one (a name and arguments as JSON); the **tool result** goes back to the model in a message with the role `tool`; **`tool_choice`** says whether the model may, must or must not call a tool.

**1.** In the server's answer, a tool call has `"function": {"name": "days_between", "arguments": ...}`. What is `arguments`?

- A. A string of JSON text, as in OpenAI's API: the client must read it with `json.loads()` and check it, because it may be broken or may not fit the tool's schema
- B. A Python dictionary, ready to use
- C. A piece of Python code that the client should run
- D. The result of the tool, already computed by the server

**Your answer:**

**2.** With Orbit's three tools, the prompt of one question had 488 tokens; without the tools, 42. What does that mean?

- A. Only the first request of a conversation pays for the tools; the server remembers them afterwards
- B. Nothing: the descriptions go to the server, not to the model
- C. The tools make every answer 446 tokens longer
- D. The model reads 446 tokens of tool descriptions (about 82 for the fixed instruction, 100 to 137 per tool) again on every request, and a paid API bills them as input tokens

**Your answer:**

**3.** How does Qwen3 decide between answering in text and calling a tool?

- A. A separate small model inside Qwen3 classifies the question first
- B. By next-token prediction: right after the start of its answer, the token `<tool_call>` competes with the first token of a text answer, and the more likely one, given a prompt that contains the descriptions, wins; training on conversations with tools in that exact format made those guesses good
- C. Our server looks for keywords in the question and decides for it
- D. It picks at random, and the temperature decides how often

**Your answer:**

**4.** With `tool_choice: "required"`, the message "Say hello to Orbit." came back as `days_between(start="2023-10-01", end="2023-10-15")`. Why?

- A. The server prefilled `<tool_call>` (wrote the start of the answer for the model) and allowed only a valid call (constrained decoding): the model had to call a tool, so it invented arguments; "required" guarantees a valid call, not a sensible one
- B. The model thought the greeting was a question about dates
- C. The server copied the dates from an earlier request
- D. The tool's description asked for a call on every message

**Your answer:**

**5.** With `tool_choice: "none"`, the question "How many days are there from 2018-03-01 to 2018-08-15?" got "158 days". What did the server do, and what does the answer show?

- A. It removed the tools from the prompt and turned the temperature up
- B. It kept the tools in the prompt and forbade the tokens `<tool_call>`, `<think>` and `</think>` while the model wrote; without the tool, the model answered from its own guess, and the guess was wrong (the truth is 167)
- C. It ran `days_between` itself and the function made a mistake
- D. It refused the request with 400, and the client guessed

**Your answer:**

**6.** The model writes a `<tool_call>` block whose JSON is cut off in the middle. What does our server send back?

- A. A tool call with the arguments it could read, the rest filled with null
- B. The status code 500, because the model broke the format
- C. It asks the model again until the JSON is valid
- D. No call: the block stays in `content` exactly as written, and the server writes a warning into its log, so the problem is visible instead of hidden

**Your answer:**

**7.** The model asks for a tool called `teleport`, which is not among the tools. What happens?

- A. The server refuses the answer with 400
- B. The client's program stops with an error
- C. The server passes the call on; the client's `call_tool()` answers it with a tool message `{"error": "There is no tool 'teleport'. The tools are: ..."}`, which the model can read and use to do better
- D. The call is quietly dropped, and the model is asked for text

**Your answer:**

**8.** In the one-round run of "Was order 001c85b5f68d2be0cb0797afc9e8ce9a late, and what does the handbook say Orbit gives for a late delivery?", what went wrong, and why?

- A. The model called only `order_status`; the second request, with `tool_choice: "none"`, gave it no way to search, so it wrote a handbook rule that does not exist (a "1% discount" per day late); one round gives no second chance, and a loop would
- B. The order tool returned the wrong dates
- C. The handbook search found the wrong page
- D. The model refused to answer the second part

**Your answer:**

**9.** What did the 24 questions show, at temperature 0 (the same in all three runs)?

- A. The model called a tool for every question, needed or not
- B. Half of the order ids were copied wrongly
- C. 16 of the 18 questions that need a tool got exactly the right calls with valid arguments in the first answer (every order id and date exact), and none of the 6 questions that need no tool got a call; the two misses were a handbook question answered from memory and a two-tool question with only one call
- D. Every question was right

**Your answer:**

**10.** Qwen3's chat template does not write the `id`s of the calls into the prompt. What follows for the program that sends the results back?

- A. The ids can be anything, and the results in any order
- B. The results must come back in the order of the calls, because the model matches them by order; and our server refuses (400) a tool message that answers no open call of the assistant message before it, because the model itself would never notice the mix-up
- C. The program must put the ids into the content of each result
- D. Only one tool call per answer is possible

**Your answer:**

## Interview questions

After this iteration you can answer these. Pick two, say your answer out loud in under 2 minutes, then compare with the [model answers](#answers-interview-questions) at the end of this page.

A few words appear in almost every question:

- **LLM** (large language model): a program that learned from a huge amount of text to guess the next piece of text, one **token** (a small piece of text) at a time.
- **Tool:** a function of your program that the model may ask you to run; a **tool call** is that request (a name and arguments as JSON), and the **tool result** is what you send back.
- **JSON schema:** a description of the fields and types that JSON data must have; a tool's schema describes its arguments.

### AI engineering

**1. How does function calling work?**

*Walk through the requests: what you send, what comes back, who runs what, and what the model actually reads.*

**2. How does the model choose which tool to call?**

*Think of the prompt, the next token, the training, and what `tool_choice` can force.*

**3. The model called a tool with invalid arguments, or a tool that does not exist. What should happen?**

*Who checks, what goes back to the model, and what must never happen.*

**4. How would you guarantee that the model calls a tool when you need one?**

*Prompt, `tool_choice`, constrained decoding, and the price of forcing.*

**5. What does giving a model tools cost?**

*Tokens per request, time, and what grows when you add tools.*

### From the question banks

The folder [questions/](../../questions/) holds three lists of interview questions, with an estimate of how often each one is asked: **AI** (AI engineering), **DE** (data engineering) and **ML** (machine learning engineering). The number is the question's number in its list. This iteration prepares you for the questions below. Ask yourself each one. The last column says where on this page the answer is.

| Bank | Question | Where the answer is |
|---|---|---|
| AI 118 | How does function calling (tool calling) work? | [Interview question 1](#answers-interview-questions), [Theory, parts 1 to 3](#1-a-model-that-can-only-write-text) |
| AI 119 | How does an agent (a model with tools) choose which tool to use? | [Interview question 2](#answers-interview-questions), [Theory, part 4](#4-how-does-the-model-choose-a-tool) |

## Finish

1. Add a row for this iteration to the [progress table](../README.md#progress), with your two quiz scores and the date, for example:

```
| 155 | [Function calling](phase-14-agents/155-function-calling.md) | Build | 7/10 | 9/10 | 2027-08-02 |
```

2. Add what you measured to the [scoreboard](../../docs/scoreboard.md), with your own numbers from step 5 of the practice (put the next free number in the first column):

```
| N | 155 · Function calling | Qwen3-8B with 3 tools (handbook search, order status, days between), one round, 24 questions (18 need a tool, 4 of them two calls; 6 need none), temperature 0, 3 runs | right calls in the first answer 16/18, calls without need 0/6, 0 broken calls in 72 rounds; descriptions +446 tokens (488 vs 42) and +57 ms to read (141 vs 84 ms); round 6.49 s median | tool_choice "required": 14/18, two-call questions 0/4, calls without need 5/6; temperature 0.7: 15-16/18, 0/6; "none": 158 days instead of 167 | `uv run python scripts/function_calling_demo.py --runs 3`; `... --choice required`; `... --temperature 0.7 --runs 3`; `... --prefill --runs 5`; `... --prompt` |
```

3. Update the counts in the README (how many iterations you have finished, how ready you are for each interview, how far the next milestone is):

```bash
uv run python scripts/build_roadmap.py
```

4. Save a snapshot of your work in git (the project's history) and upload it:

```bash
git status
git add -A
git commit -m "Iteration 155: Function calling"
git push
```

## Answers

Open each part only after you have answered its questions.

### Answers: quiz before

**1. A.** Taught in 'Structured output': our grammar enforces the fields of an object "all of them, in the schema's order", as OpenAI's strict mode does, and leaves nothing optional. So the answer has `a`, then `b`, then `c`. This matters on this page: a forced tool call writes every argument of the tool's schema, even one with a default value.
*Why not the others:* B: the `required` list is read but not used to drop fields; every listed property is written. C: the order is fixed, because the model writes from left to right and the grammar expects the next field. D: that is JSON mode, a different setting.

**2. A.** Taught in 'Structured output': a keyword the grammar cannot enforce (`oneOf`, `allOf`, `not`, ...) is refused with 400 and the code `invalid_response_format`, before the model does any work. Ignoring it would return answers that look checked and are not, which is worse than a clear "no".
*Why not the others:* B: quiet ignoring is exactly what the refusal prevents. C: JSON mode is a weaker promise that the client did not ask for. D: the server never repairs answers; the client's checks do that.

**3. C.** Taught in 'How a language model works': instruction tuning is still next-token prediction, but on many thousands of examples of an instruction followed by a good answer, so the model learns the shape "request, then helpful answer", like a new employee shown how the company answers customers. On this page the same mechanism explains tool use: the model was trained on conversations with tools, calls and results in one fixed format.
*Why not the others:* A: nobody writes rules into a model; it learns numbers. B: that is pretraining, the first and most expensive stage, which gives knowledge, not behavior. D: the weights do not change during a chat; preference tuning (people comparing answers) happens in training, before release.

**4. D.** Taught in 'A client that survives errors': when a server restarts, a thousand clients may fail at the same moment. With plain backoff they all come back together and knock it over again (a thundering herd). Jitter, a random part of the wait, spreads them out. `ModelClient` uses full jitter: the whole wait is random, between 0 and the limit.
*Why not the others:* A: tests fix the random seed so that they stay repeatable. B: the clock has nothing to do with it. C: waiting uses no memory either way.

**5. D.** Taught in 'How a language model works': the paper argues that guessing is rewarded. Fine-tuning and the benchmarks that rank models give a point for a right answer and nothing for "I don't know", so a guess scores better on average, like a multiple-choice test without minus points. This page saw it twice: "158 days" without the tool, and an invented handbook rule when the model was not allowed to search.
*Why not the others:* A: even huge models hallucinate; size is not the main cause named. B: temperature 0 removes randomness and the guesses remain. C: the paper's point is about the rewards of training and testing, not lies in the data.

**6. C.** Taught in 'Numbers you can trust: tables and charts': a computation is deterministic when the same input always gives the same output. Code that adds numbers is; a model writing "the total is ..." is not guaranteed to be, because it predicts the digits as tokens. The sum slip 109 + 8,334 + 503 + 38 = 8,884 happened with every row in the prompt. Function calling is the general form of that rule: let the model ask for `days_between`, and let code count.
*Why not the others:* A: speed of writing is not the reason. B: the model reads numbers well enough to copy them; adding them is the weak part. D: the model happily does arithmetic; it is the result that cannot be trusted.

**7. D.** Taught in 'Documents or database?': what Orbit gives back is a rule written in the handbook, a document; how many orders arrived late in a month is a count over rows of a table, which SQL computes exactly and a search through text cannot. That page built a router that sends each question to its source; on this page the model itself picks between `search_handbook` and `order_status`.
*Why not the others:* A: no handbook page holds the count of late orders in August 2018. B: the database does not hold the compensation rules. C: the two are swapped.

**8. A.** Taught in 'A prediction service': the language model's server ignores unknown fields on purpose, so that clients written for OpenAI's API, which has many more fields, keep working. The prediction service must not: a caller who wrote `weight` instead of `weight_g` would get a probability computed with the median weight, with status 200 and no warning, a silent mistake. This page's `check_arguments()` refuses unknown tool arguments for the same reason.
*Why not the others:* B: Pydantic has no such limit. C: refusing costs about the same time as accepting. D: the difference is a deliberate choice, written in both pages.

**9. B.** Taught in 'Text-to-SQL, version one': the model writes a query as text, and our code passes that text to `run_sql()`, which checks it with sqlglot and runs it as `orbit_reader` in a read-only transaction. That was already a small form of function calling, with one fixed tool chosen by our code. On this page the model also chooses which tool to call.
*Why not the others:* A: a model can only write text; it cannot reach a database. C: nothing runs the model's text automatically; our code is always in between. D: the model has never seen Orbit's database, and the point of the tool is to stop it from guessing.

**10. B.** Taught in 'Structured output': a logits processor is Transformers' hook that changes the scores of all possible next tokens before one is picked. `JsonConstraint` sets the score of every token that would break the schema to minus infinity. This page adds a second, smaller one, `ForbidTokens`, which forbids the token `<tool_call>` for `tool_choice: "none"`.
*Why not the others:* A: the tokenizer cuts text into tokens before the model runs; it does not touch scores. C: the driver runs the graphics card, below Python. D: compressing weights is quantization, a different topic.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress).

Now go back up and read the [theory](#theory).

### Answers: quiz after

**1. A.** OpenAI's API sends the arguments of a call as JSON text, for example `"{\"start\": \"2018-03-01\", \"end\": \"2018-08-15\"}"`, and our server does the same. The client reads it with `json.loads()` and checks it against the tool's schema (`check_arguments()`), because in "auto" mode nothing enforces it: the model may write broken JSON, leave out an argument or invent one. Transformers' own documentation warns about the same difference: its chat templates expect a dict, OpenAI sends a string.
*Why not the others:* B: it is a string; using it as a dict fails at once. C: the model writes data, never code to run. D: the server never runs a tool; it does not even know what the tools do.

**2. D.** The tools are text in the system message, written by the chat template, so the model reads them with every request, and the server is stateless (it keeps nothing between requests). On our server: 446 tokens for three tools, of which about 82 are the fixed instruction and the rest 100 to 137 per tool. OpenAI's documentation says the same of its models: tool definitions "count against the model's context limit and are billed as input tokens".
*Why not the others:* A: our server keeps nothing between requests, so every request carries the tools again. B: `/tokenize` shows the descriptions inside the prompt the model reads. C: the descriptions are in the prompt (input), not in the answer.

**3. B.** There is no separate part that picks tools. After `<|im_start|>assistant` and the empty thinking block, the model scores every token as always; `<tool_call>` is one token of its vocabulary and competes with "There", "Hello" and the rest. If it wins, the name and the arguments follow as the most likely tokens, given the descriptions and the question. It works well because Qwen3 was trained on conversations with tools, calls and results in exactly this format.
*Why not the others:* A: Qwen3 is one network; no classifier runs before it. C: in "auto" mode our server only reads the calls out of the answer afterwards. D: at temperature 0 there is no randomness at all, and the choice was the same in all three runs.

**4. A.** For "required" the server writes `<tool_call>` and a line break at the end of the prompt (prefilling) and lets the model write only JSON of the form `{"name": "days_between", "arguments": {"start": ..., "end": ...}}` (constrained decoding). The model had no way to say hello, so it filled the form with dates from nowhere. vLLM's documentation says it plainly for its forced calls: "a validly-parsable function call - not a high-quality one".
*Why not the others:* B: in "auto" mode the same greeting was answered with "Hello, Orbit! How can I assist you today?", without a call. C: the server is stateless and keeps no earlier requests. D: the description only says what the tool does.

**5. B.** For "none" our server keeps the tools in the prompt, so the prompt stays the same as in the other requests of a conversation, and gives three tokens the score minus infinity: `<tool_call>` (no call can start), `<think>` and `</think>` (with only `<tool_call>` forbidden, the model wrote `</think>` twice into its answer instead). Left to itself, the model guessed: 158, while March 1 to August 15, 2018 is 167 days. This is exactly why date arithmetic belongs in a tool.
*Why not the others:* A: the prompt keeps the tools, and the temperature stayed 0. C: the server never runs tools, and `days_between` gives 167. D: the answer came back with status 200 and `finish_reason: "stop"`.

**6. D.** A block that cannot be read as `{"name": ..., "arguments": {...}}` is not a call. The server leaves it in `content`, as the model wrote it, logs a warning, and the finish_reason stays what it was (`"stop"`, or `"length"` if the answer was cut). Inventing a call the model did not make, or hiding the broken text, would turn a visible problem into a silent one. In 72 measured rounds in "auto" mode it never happened; it did once with `tool_choice: "required"`, when "Hi! Who are you?" became a search query that never ended and `max_tokens` cut it in the middle.
*Why not the others:* A: filling in nulls would make up arguments. B: the request was fine and the server worked; 500 means the server itself broke. C: the server does not retry; repairing is the client's decision (or, in the forced modes, constrained decoding prevents it).

**7. C.** The server knows the names of the tools, but not what to do with a wrong one, so it passes the call on (vLLM does the same) and logs a warning. The client's `call_tool()` turns every failure into a short message that goes back as the tool result, with the list of real tools, so that the model can correct itself. Crashing would end the conversation, and dropping the call would hide what the model wanted.
*Why not the others:* A: the request was valid; only the model's answer is odd. B: `call_tool()` never raises, by design. D: nothing is dropped quietly.

**8. A.** The question needs two tools, and the model asked only for `order_status`. The order part of the answer came from the database and was right (delivered on 2017-12-22, promised for 2017-12-14, 8 days late). Then `ask_with_tools()` sent the result back with `tool_choice: "none"`: the model had to answer and could not search, so it wrote "According to the handbook ... a 1% discount" for each day late. The handbook gives the delivery fee back as Orbit Credit. A loop that lets the model call again is the next page.
*Why not the others:* B: the dates match the database row. C: the handbook was never searched. D: it answered both parts; one of them was invented.

**9. C.** At temperature 0 all three runs gave the same calls: 16 of 18 first answers were exactly right (5 of 6 handbook, 5 of 5 orders, 3 of 3 dates, 3 of 4 two-call questions, including two parallel calls of the same tool), and every order id and date in their calls was copied exactly. None of the 6 greetings, sums and translations got a call. The two misses: "Name some items that sellers may never sell on Orbit." was answered from general knowledge (weapons, drugs) instead of Orbit's list (which also bans vapes and live animals), and the order-and-handbook question got one call instead of two.
*Why not the others:* A: 0 of 6 questions without need got a call. B: all order ids were copied exactly. D: two of the 24 first answers missed.

**10. B.** The template writes each result as `<tool_response>...</tool_response>` without the id, so the model can only pair results with calls by their order. `ask_with_tools()` therefore answers the calls in the order the model wrote them. The server also checks the ids the way OpenAI's API does, and refuses with 400 a tool message that answers no open call, or a call left without an answer: the model would quietly read the wrong result for a call.
*Why not the others:* A: ids matter to the server's check, and order matters to the model. C: the id goes into `tool_call_id`, not into the content. D: parallel calls work; the model made two calls in one answer in our measurement.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress) next to your quiz-before score.

Next: the [interview questions](#interview-questions).

### Answers: interview questions

Read these only after you have answered out loud. The words in **bold** are the proper technical terms: use them in a real interview. The plain explanation next to each one is for you, so you understand what you are saying.

#### 1. How does function calling work?

- **The idea:** an **LLM** can only write text, so it cannot look anything up or act. **Function calling** (tool calling) lets it write a structured request instead: "run this function with these **arguments**". Your code runs it and sends back the **tool result**; the model then answers from it. The model never executes anything.
- **The requests** (OpenAI's API; vLLM and our own server use the same shape): (1) send the messages plus `tools`, a list of `{"type": "function", "function": {name, description, parameters}}`, where `parameters` is a **JSON schema** of the arguments; (2) the answer has `"content": null`, `tool_calls` (each with an `id`, a `name` and `arguments` as a **JSON string**) and `finish_reason: "tool_calls"`; (3) your code parses the arguments, validates them, runs the function; (4) send the whole conversation again (the server is **stateless**), with the model's message and one message `{"role": "tool", "tool_call_id": ..., "content": ...}` per call; (5) get the final text, or more calls. Several calls in one answer are **parallel tool calls**.
- **What the model actually reads:** the **chat template** writes the tool descriptions into the system prompt as text (for Qwen3: JSON lines between `<tools>` and `</tools>`, plus an instruction with the call format), and the model writes the call as text (`<tool_call>{"name": ..., "arguments": {...}}</tool_call>`, special tokens of its vocabulary). The serving layer translates both ways: OpenAI fields to template text, and the generated text back to `tool_calls`.
- **Controls:** `tool_choice` (`auto`, `none`, `required`, a named function). Forced modes are best enforced with **constrained decoding**: vLLM and our server prefill the start of a call and allow only valid JSON with a real name.
- **Measured on ours:** Qwen3-8B made exactly the right calls in 16 of 18 first answers, never called a tool for 6 questions that needed none, and three tool descriptions cost 446 prompt tokens per request.

#### 2. How does the model choose which tool to call?

- **Honestly: next-token prediction.** The descriptions are part of the prompt. At the start of its answer, the model scores every token; the token that opens a call (`<tool_call>` for Qwen3) competes with the first token of a text answer. If the call wins, the tool's name and then the arguments are the most likely tokens given the question and the descriptions. There is no separate router inside the model.
- **Why it works: training.** In post-training, the model saw many conversations of the shape "tools, request, call, result, answer" in exactly its template's format, and was rewarded for good calls. That is why the format must match the model's training, and why an untrained model does poorly even with a perfect prompt.
- **What influences the choice:** the tool **names and descriptions** (they are prompts: the model reads them like instructions to a new colleague), the parameter names and **enums** (fixed lists of allowed values), the system prompt ("use the order tool for any question about a specific order"), the number of tools (more tools, more confusion and more tokens: 'Tools the model uses correctly' measures it), and examples.
- **What you can force:** `tool_choice: "none"` forbids the call token; `"required"` or a named function forces a call with constrained decoding. Forcing changes the options, not the judgment: with "required", our greeting "Say hello to Orbit." got an invented `days_between` call.
- **How to know it chooses well:** measure on your own question set, including questions that need no tool. Ours: 16/18 right calls, 0/6 unneeded calls; the misses were a question answered from memory and a two-tool question with only one call.

#### 3. The model called a tool with invalid arguments, or a tool that does not exist. What should happen?

- **Never trust, never crash.** The arguments are input from outside, like a web form. Parse them (`json.loads`), validate them against the schema (required, types, enums, no unknown fields), and check business rules (our order id must be 32 hex characters before it goes near SQL, and the query runs through a read-only tool anyway).
- **Turn every failure into a tool result the model can read:** `{"error": "There is no tool 'teleport'. The tools are: search_handbook, order_status, days_between."}`, `{"error": "Wrong arguments for days_between: missing argument 'end'."}`, or the exception message of a tool that failed. Short, exact, with what would be right. The model usually corrects itself on the next step; that is what makes an agent loop robust ('When tools fail').
- **On the server side,** decide and document: our server passes an unknown name on (the client owns the tools), and leaves a block with unreadable JSON in the text instead of inventing a call, with a warning in the log. Real engines (vLLM) do the same in "auto" mode.
- **Prevent instead of repair** where it matters: constrained decoding for forced calls, OpenAI's `strict: true` for schema-exact arguments, clear descriptions and enums.
- **Limit retries and log everything:** count invalid calls per tool as a quality signal; a tool that is often called wrongly needs a better description.

#### 4. How would you guarantee that the model calls a tool when you need one?

- **First, do you need a guarantee?** If your code already knows that a tool must run (every question about an order needs `order_status`), run it yourself: that is a **workflow** (fixed steps written by you), not a choice for the model ('Workflow or agent?').
- **`tool_choice`:** `"required"` (some tool) or a named function (that tool). How it is enforced matters. In our server and in vLLM: **prefilling** the start of a call (`<tool_call>` and a line break) and **constrained decoding** with a grammar for `{"name": ..., "arguments": ...}`, so the result is always a parsable call with a real name; with one possible tool, the arguments follow its schema too. Without constrained decoding, "required" is only a request in the prompt plus a check and retry.
- **The price:** a forced call is valid, not sensible. Our "Say hello to Orbit." with "required" got `days_between(2023-10-01, 2023-10-15)`. Also our grammar writes every field of the schema in order, so optional arguments are forced too. Force only when the question surely needs the tool.
- **Softer levers:** a system prompt that says when to use which tool, better descriptions, and a measurement of misses (our model missed 1 handbook search of 6).

#### 5. What does giving a model tools cost?

- **Tokens on every request.** The descriptions are text in the system prompt, read again with every request of the conversation (the server keeps nothing). Ours: 446 tokens for three tools (about 82 for the fixed instruction plus 100 to 137 per tool); the prompt of a short question grew from 42 to 488 tokens. On a paid API they are billed as input tokens; on our own card they take reading time (141 ms against 84 ms for a short question) and KV cache memory (the model's notes about every token it read). Thirty tools would be thousands of tokens.
- **Requests.** A question that needs a tool takes at least two requests: the call, then the answer from the result. Ours: a round took a median of 6.49 s, against about 2.1 s for a question answered at once.
- **Output tokens.** A call is about 45 tokens of JSON, written at about 16.7 tokens per second, the same speed as text.
- **Context.** Tool results go into the conversation too: one handbook search returned two whole pages, hundreds of tokens, and every later request carries them.
- **What reduces it:** fewer and shorter descriptions, choosing the relevant tools per request (tool retrieval), short tool results, and prompt caching on engines that reuse the KV cache of a prompt that starts the same way, which is one reason to keep the tools in the prompt even for `tool_choice: "none"`.

---

<!-- nav:start -->
**Previous:** [154 · Review: trees and boosting](../phase-13-trees-and-boosting/154-review-trees-and-boosting.md) · **Next:** [156 · The agent loop from scratch](156-the-agent-loop-from-scratch.md) · [Phase 14: From chat to agent](README.md) · [Roadmap](../../ROADMAP.md)

**Next milestone:** *The assistant asks your own model about a delivery.* (The agent asks a model, in 8 iterations)
<!-- nav:end -->
