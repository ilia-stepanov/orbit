# 160 · Tools the model uses correctly

`AI` · `Lab` · [Phase 14: From chat to agent](README.md) · 30 minutes

**Goal:** find out how much the words of a tool description decide whether the model uses the tool correctly. Write seven real Orbit tools twice, once badly (vague names, two-word descriptions, free text where a fixed list belongs, no formats) and once well, and measure both on the same 36 questions: does the first answer pick the right tool, with exactly the right arguments, and does the final answer hold the right fact? Then change one part of the description at a time to see what each part is worth. Then give the agent 7, 15, 30 and 50 tools and watch what happens to its choices, its prompt and its time, and try **tool retrieval**: offer only the few tools that fit the question. Last, look at **parallel tool calls**: when Qwen3 asks for several calls in one answer, when that is right, and what it saves.

**You will learn:** what a tool description is for the model (instructions for a new colleague, and nothing else); the five parts of a good description (a clear name, when to use the tool and when not, each argument with its format and an example, an **enum** wherever the values are a fixed list, and only the arguments the tool needs, marked as required); how each part changed the right-tool rate, the valid-argument rate and the final answers on our server; what good descriptions cost in tokens; what happens to tool selection as the number of tools grows; how tool retrieval works with embeddings or keywords, and its risk; when parallel calls are right and when they are a guess; and what the public advice (Anthropic, OpenAI) and the public benchmark (the Berkeley Function Calling Leaderboard) say about the same thing.

**Words you need first:**

- **Terminal:** the text window where you type commands. All commands on this page run in the project folder, `~/orbit`.
- **The model server:** our program that keeps the language model **Qwen3-8B** loaded on a graphics card and answers requests in the shape of OpenAI's API (`src/orbit/serving/llm_server.py`). It is **stateless**: it keeps nothing between two requests, so every request carries the whole conversation. A **token** is a small piece of text that the model reads or writes as one unit.
- **Tool, tool schema, tool call:** a **tool** is a function of our program that the model may ask us to run, described by a name, a description and a **tool schema** (the JSON schema of its arguments: names, types, meanings). A **tool call** is the model's request to run one, with **arguments** (the values the function needs) as JSON text ('Function calling').
- **The agent loop:** `run_agent()` in `src/orbit/agent/loop.py`: ask the model, run the tools it asks for, send back the results, repeat until it answers without a tool call (the **final answer**). A **step** is one request plus the calls it asked for. With `Limits()` the loop also stops on loops and says why ('The agent loop from scratch', 'Knowing when to stop').
- **Embedding:** a list of numbers that stands for the meaning of a text, so that texts with a similar meaning get similar lists; our embedding model is **Qwen3-Embedding-0.6B** ('Embeddings: meaning as numbers'). **Keyword search** ranks texts by the words they share with a question ('What RAG is, and the simplest one').

> **From Maya, head of data:** The assistant asked our late-delivery numbers for "Sao Paulo" instead of "SP", and our order counts for "cancelled" with two l's, so the tables answered with errors and the assistant told a manager it "could not find the data". The data was there; the assistant did not know how to ask for it. Every team now wants to give the assistant its own tools, and I need to know how to describe them so that it calls them right, and what happens when it has fifty of them instead of seven.

## How to use this page

Everything for this iteration is on this one page. Work from top to bottom, and do not look at the answers before you have answered.

| Step | What you do | Time |
|---|---|---|
| [Quiz before](#quiz-before) | Answer 10 questions about earlier iterations, then check them | 5 min |
| [Theory](#theory) | Read the ideas behind this iteration | 5 min |
| [Practice](#practice) | Compare the two versions of the tools, measure poor against good, many tools and retrieval, and parallel calls | 10 min |
| [Quiz after](#quiz-after) | Answer 10 questions about what you did, then check them | 5 min |
| [Interview questions](#interview-questions) | Answer two out loud, then compare with the model answers | 5 min |
| [Finish](#finish) | Write down your scores and what you measured, and save your work | 2 min |
| [Answers](#answers) | All the answers, at the end of the page | |

## Quiz before

All 10 questions come back to what earlier iterations taught. Most are about what this lab stands on: how tools are described and checked ('Function calling'), the loop and its costs ('The agent loop from scratch'), dependent calls and loop detection ('Knowing when to stop'); three come from further back: the values a database column may hold ('The schema as context'), waiting jobs done at once ('Threads, processes and async') and recall ('Precision and recall'). Each one is marked *review* with the iteration it comes from. Write your answer on the **Your answer** line under each question, or run `uv run python scripts/quiz.py 160` to answer by clicking. Answer all 10 first, and only then check them in [Answers: quiz before](#answers-quiz-before) at the end of this page.

A few words used below: a **tool** is a function of our program that the model may ask us to run; a **tool call** is that request (a name and arguments as JSON text); the **agent loop** asks the model, runs its calls and sends back the results until the model answers in text; a **token** is a small piece of text that the model reads or writes as one unit.

**1.** *(review: 'Function calling')* In "auto" mode (the model decides whether to call), our server does not check a call's arguments against the tool's schema. What does the client's `check_arguments()` in `tools.py` check?

- A. Only that the arguments are valid JSON
- B. That every required argument is there, that there is no unknown argument, that each value has the right type, and that a value with a fixed list of allowed values (`enum`) is one of them
- C. Nothing: the model's arguments are trusted, because constrained decoding already checked them
- D. That the values exist in the database

**Your answer:**

**2.** *(review: 'Function calling')* With `tool_choice: "required"` (the model must call a tool) and several tools offered, our server forces the call with constrained decoding (it lets the model write only tokens that keep the answer valid for a grammar). What does that grammar guarantee?

- A. A call to the right tool, with arguments that fit that tool's schema
- B. As many calls as the question needs, each valid
- C. Exactly one call, as valid JSON `{"name": ..., "arguments": {...}}`, whose name is one of the tools; the arguments may be any JSON object, because the grammar cannot tie them to the name written before them
- D. Nothing more than "auto": the grammar is only used for `response_format`

**Your answer:**

**3.** *(review: 'Function calling')* One of Orbit's three tools alone added 184 to 219 tokens to the prompt, but all three together added only 446 tokens, not 610. Why?

- A. About 82 of the tokens are the fixed instruction of the chat template ("# Tools ... For each function call, return a json object ..."), written once however many tools there are
- B. The server compresses descriptions when there are several
- C. The second and third tools were cut off
- D. Tokens of similar descriptions are counted once

**Your answer:**

**4.** *(review: 'The agent loop from scratch')* On the 17 questions that need one call or none, the loop and one round cost almost the same (medians of 1,289 against 1,270 tokens, 6.75 against 6.87 s). Why?

- A. The loop was faster at writing tokens
- B. The loop skipped the tools on those questions
- C. On a question that needs one call, the loop takes the same two requests as one round (the call, then the answer from its result), because the model stops as soon as it has what it needs
- D. One round sends the tool descriptions twice

**Your answer:**

**5.** *(review: 'The agent loop from scratch')* Where does the agent loop check structured output (data that must have a fixed shape)?

- A. Nowhere: the model's JSON is always valid
- B. Only in the final answer, by asking the model to check itself
- C. In two places: the arguments of every call (`call_tool()` reads them with `json.loads()` and checks them with `check_arguments()`, and a problem goes back to the model as the tool result), and a final answer of a fixed shape (a `final_answer` tool with that schema, or one more request with `response_format`), with the repairs capped
- D. In the server, which refuses every call with wrong arguments with the status code 400

**Your answer:**

**6.** *(review: 'Knowing when to stop')* On chain questions (each order needs a lookup, then a count of days, then a new date, each from the one before), the model without a system prompt got 6 of 30 final dates right. What went wrong, and what helped?

- A. It wrote the calls of later hops in the same answer as the first lookups, before it had the results they needed, and filled the gaps with guessed numbers; one sentence of system prompt, "Make one tool call at a time, and wait for its result ...", took it to 17 of 30
- B. The database was too slow, and the time limit stopped most runs
- C. The tools returned wrong dates; fixing the tools helped
- D. The model refused to make more than one call per question

**Your answer:**

**7.** *(review: 'Knowing when to stop')* The loop detection of `limits.py` turns every call into a **call key**. What is it, and why does it compare calls this way?

- A. The tool's name alone, because a repeated name always means a loop
- B. A random number given to each call
- C. The time at which the call was made
- D. The tool's name and its arguments, read as JSON and written again with the keys sorted (so `{"b": 1, "a": 2}` equals `{"a":2,"b":1}`); full calls, never names alone, because a good chain of six orders repeats the same tool names

**Your answer:**

**8.** *(review: 'The schema as context')* That page added a layer of **value lists** to the schema in the prompt (every value of a column with few values, such as `order_status`). Why is a wrong value called the most silent mistake in SQL?

- A. Because PostgreSQL hides the error message from the model
- B. Because a wrong column name fails with an error that the repair loop can fix, but a wrong value (`'Delivered'` with a capital, `'São Paulo'` for `SP`) matches no row, and the query returns 0 or a smaller number that looks like an answer
- C. Because values are never in the prompt
- D. Because a wrong value makes the query slow

**Your answer:**

**9.** *(review: 'Threads, processes and async')* 100 calls to a service that waits 50 ms (milliseconds) per call took 5.26 s one after another, and 0.61 s with async code and a semaphore (a counter that lets only so many tasks in at once) of 10 places. Where does "about 0.50 s" come from?

- A. 100 × 0.05 s ÷ 100 = 0.05 s, plus start-up
- B. Async code makes each call ten times faster
- C. The processor calculates ten calls at once
- D. With 10 calls on their way at once, 100 calls need ⌈100 ÷ 10⌉ = 10 rounds (⌈x⌉ means x rounded up) of 0.05 s each; the waits overlap, and the rest is the cost of the calls themselves

**Your answer:**

**10.** *(review: 'Precision and recall')* A model flags 8 orders as late. 6 of them are really late, and 10 orders were really late in all. What are its precision and its recall?

- A. Precision 6 ÷ 8 = 0.75 (of the flagged orders, the share that were late); recall 6 ÷ 10 = 0.6 (of the late orders, the share that were flagged)
- B. Precision 0.6, recall 0.75
- C. Both 0.75
- D. Precision 8 ÷ 10 = 0.8, recall 6 ÷ 8 = 0.75

**Your answer:**

**Done?** Check yourself in [Answers: quiz before](#answers-quiz-before), then come back and read the theory.
## Theory

Why the words of a tool description matter, the five parts of a good one, what each part was worth on our server, what happens with many tools, how to offer only the right few, and when several calls in one answer are right. Every number below was measured on our server, Qwen3-8B in fp16 on one Tesla V100, at temperature 0 (the model always takes its most likely next token, so a run can be repeated exactly), unless a run says otherwise. The commands and the full tables are in [`labs/160-tools-the-model-uses-correctly/results.md`](../../labs/160-tools-the-model-uses-correctly/results.md). Every new word is explained the first time it appears.

**Quick reminder.** A **tool** is a function of our program that the model may ask us to run. The model never sees the function's code: it sees only the tool's **name**, its **description** and its **tool schema** (the JSON schema of the arguments), written into its prompt as text by the chat template ('Function calling'). It chooses a tool, and writes the arguments, by predicting the next tokens of that prompt.

### 1. The description is all the model knows

Picture a new colleague on their first day. You hand them a sheet with seven buttons: `search`, `get_order`, `order_info`, `calc`, `stats`, `count`, `sales`, and under each one two words, "Gets stats." A manager asks them "What share of deliveries to Sao Paulo were late in August 2018?". Which button? What do they type into the box labeled `region`: "Sao Paulo", "São Paulo", "SP", "Southeast"? They will guess, and some guesses will be wrong. Now hand them a sheet that says `late_delivery_rate`: "The late delivery rate of one month: of the orders delivered in that month, the share that arrived after the promised date, for all of Brazil or for the customers of one state. Use it for 'what share of orders were late' questions. Not for one order: use order_status", with the box `state`: "the customers' state as its two-letter code, such as SP for Sao Paulo", and a list of the 27 codes to pick from. They will get it right.

The model is that colleague, every time, with no memory of yesterday. Both big model companies give this advice in nearly the same words. OpenAI's function calling guide: "Write clear and detailed function names, parameter descriptions, and instructions", and "Pass the intern test": "Can an intern/human correctly use the function given nothing but what you gave the model?" Anthropic's engineering essay *Writing effective tools for agents — with agents* (Ken A and colleagues, September 2025): "think of how you would describe your tool to a new hire on your team", and "Even small refinements to tool descriptions can yield dramatic improvements". This lab measures how dramatic, on our model and our tools.

### 2. Seven real tools, written twice

The lab's seven tools ([`orbit_tools.py`](../../labs/160-tools-the-model-uses-correctly/orbit_tools.py)) do real work, on the handbook and on the shop's database, read only (through `run_sql()` of 'A safe SQL tool'): `search_handbook`, `order_status` (status and dates of one order), `order_items` (what one order contained and cost), `days_between`, `late_delivery_rate` (the share of a month's deliveries that came late, for Brazil or one state), `count_orders` (orders bought in a month, optionally with one status) and `category_sales` (items sold and revenue of one product category in a month). Each one is written twice, and the difference is split into five **factors** (separate changes, each of which can be switched on or off alone):

| Factor | Poor version | Good version |
|---|---|---|
| **Names** (of the tool and its arguments) | `stats(period, region)`, `get_order(id)`, `order_info(id)`, `calc(a, b)` | `late_delivery_rate(month, state)`, `order_status(order_id)`, `order_items(order_id)`, `days_between(start, end)` |
| **Descriptions** (what it does, when to use it, when not, what comes back) | "Gets stats.", "Gets order data.", "Gets order information." | "... Use it for 'what share of orders were late' questions about a month. Not for one order: use order_status." |
| **Params** (each argument's meaning, format and an example) | `period`: "month" | `month`: "the month of delivery as YYYY-MM, such as 2018-03 for March 2018" |
| **Enums** (a fixed list of allowed values, where one exists) | `region`: any text | `state`: one of the 27 codes `"AC"`, ..., `"SP"`, `"TO"`; `status`: one of the 8 statuses, spelled as in the data (`"canceled"`); `category`: one of the 71 categories (`"health_beauty"`, ...) |
| **Lean** (only the arguments the tool needs, and the `required` list) | extra optional knobs (`group_by`, `format`, `verbose`, `include_history`) and no `required` list | only `month` and `state`, with `"required": ["month"]` |

An **enum** (short for enumeration) is the JSON schema keyword `enum`: the list of every value an argument may take. The model reads the list in its prompt, and `check_arguments()` ('Function calling') refuses any other value. Two of the poor tools overlap on purpose: `get_order` ("Gets order data.") and `order_info` ("Gets order information.") sound the same, while `order_status` and `order_items` say which one has the dates and which one the prices.

The Python function under a tool is the same in every version: the poor name `stats` and the argument `region` are translated back to `late_delivery_rate` and `state` before the call, and the extra knobs are dropped. Only what the model **reads** changes. The errors are the same too, short and plain ("Unknown month 'March 2018'."), because how helpful an error message should be is the topic of 'When tools fail', not of this lab.

**The question set** ([`questions.py`](../../labs/160-tools-the-model-uses-correctly/questions.py)): 36 questions, written the way people talk, not in the tools' formats: 5 for the handbook, 5 for an order's status, 4 for an order's items, 4 for days between dates ("from March 1 to August 15, 2018", "between 14/12/2017 and 22/12/2017"), 5 for late delivery rates ("Sao Paulo", "Minas Gerais"), 5 for order counts ("cancelled", "still on their way", "could not be filled because the product was unavailable"), 4 for category sales ("health and beauty items", "watches"), and 4 that need no tool. Every expected number was worked out with the real functions first (`questions.py` prints them). For each question we count three things:

- **Right tool:** the first answer of the model called exactly the expected tool (or no tool, for the 4 that need none).
- **Right arguments:** the first answer called the right tool with exactly the expected values (`"2018-03"`, `"SP"`, `"canceled"`, the order id, ...), valid for the tool's schema. This is the **valid-argument rate**.
- **Right answer:** the final answer of the agent loop (with `Limits()` of 'Knowing when to stop') contains the expected fact ("13.1", "34", "housewares", ...). The loop lets the model see an error and try again, so a bad first call can still end well.
### 3. Poor against good: what we measured

All seven tools poor, then all seven good, on the 36 questions, with the agent loop (practice step 3):

| Measured (36 questions, temperature 0) | All poor | All good |
|---|---|---|
| Right tool in the first answer (32 questions that need one) | 18 of 32 | **28 of 32** |
| Right arguments in the first answer (the valid-argument rate) | 8 of 32 | **28 of 32** |
| Final answer has the expected fact (34 questions with a fact) | 10 of 34 | **31 of 34** |
| Calls for the 4 questions that need no tool | 0 of 4 | 0 of 4 |
| Calls that failed or answered with an error | 23 | 0 |
| Final answers that only promised a next step ("Let me try ...") | 9 | 0 |
| Prompt tokens of the first request, median | 668 | 1,900 |
| Seconds per question, median | 5.73 | 5.24 |

The same counts came back in a second run at temperature 0 (the run of practice step 3 and the full ablation of part 4 both contain these two versions). By kind of question, right arguments and right final answers:

| Kind (questions) | Right args, poor | Right args, good | Right answer, poor | Right answer, good |
|---|---|---|---|---|
| handbook (5) | 2 | 2 | 2 | 3 |
| order status (5) | 4 | 5 | 3 | 5 |
| order items (4) | 0 | 4 | 0 | 4 |
| days (4) | 1 | 4 | 2 | 4 |
| late delivery rate (5) | 0 | 5 | 0 | 5 |
| order counts (5) | 1 | 5 | 1 | 5 |
| category sales (4) | 0 | 3 | 0 | 3 |

What the poor version did, in the model's own calls (from `runs/desc.json`):

- **Free text where a list belongs.** "How many orders were cancelled in January 2018?" became `count(period="2018-01", kind="cancelled")`: the British spelling of the question, while the data says `canceled`. "health and beauty items" became `sales(cat="health and beauty")`, "watches" became `cat="watches"` (the category is `watches_gifts`). "still on their way" became `kind="in transit"`. Every one of them got "Unknown status ..." or "Unknown category ...". With the enum in the schema, all of them were exact.
- **Formats nobody stated.** `calc(a="March 1, 2018", b="August 15, 2018")` and `count(period="June 2018", ...)`: natural, and wrong for a function that reads `2018-03-01` and `2018-06`. With "as YYYY-MM-DD, such as 2018-03-01" in the description, every date was right, including "14/12/2017", which the model turned into `2017-12-14`.
- **Two tools that sound alike.** All four questions about an order's items went to `get_order` ("Gets order data."), which has no prices or categories, instead of `order_info` ("Gets order information."). The model even asked `get_order` for `fields="products"` and `fields="delivery_fee"`, extra knobs that do nothing, and then wrote "The delivery fee ... is not provided in the response".
- **The right tool never found.** None of the five late-rate questions went to `stats` ("Gets stats."). The model used `count` instead, with invented statuses: `kind="late"`, `"delayed"`, `"late_delivery"`, `"on_time"`, up to four tries per question, and then gave up.
- **Extra knobs filled in.** The poor tools offered optional arguments that the functions do not need; the model filled them in most calls (`"group_by": "region"`, `"verbose": true`, `"inclusive": true`). Harmless here because our wrapper drops them; in a real tool, each one is a chance to do something unasked.
- **Apologies and promises instead of a second try.** After an error, the loop let the model try again, and sometimes it did (`kind="late"`, then `"delivered"`). More often it wrote "It seems there was an issue with the category name. Let me try using a different approach ..." and stopped: text without a call is a final answer, so the promise was never kept. That is the open problem of 'Knowing when to stop' ("text means done"), and it explains why the right answers (10) are barely above the right arguments (8): the loop rarely rescued a bad first call.

And the good version's misses: "How many computer accessories were sold in January 2018?" went to `count_orders` with `status="delivered"` (a count, but of the wrong thing), and three handbook questions got no search at all. "How long is the legal warranty on electronics?" was answered "typically 30 days" from memory (the handbook says 90), and the Orbit Stars question was answered "not covered by the provided functions". A good description raises the odds; it does not make the model use a tool it believes it does not need. 'Workflow or agent?' saw the same: the agent skipped the handbook on 6 of 8 handbook questions. Where a step must always happen, a workflow runs it.

**The price of good descriptions: tokens.** The seven good tools add 1,870 tokens to every request, the poor ones 638 ('Function calling' counted 446 for its three tools). Most of the difference is the enums and the descriptions. One tool alone shows where it goes: `category_sales`, with its list of 71 categories, adds 671 tokens; `days_between`, with no enum, 235. Here the tokens cost no time: the good version was even faster per question (5.24 against 5.73 s), because it took fewer wrong turns. On a paid API, the 1,232 extra tokens per request are billed as input tokens on every request ('Messages, roles and the context window'). Worth it here, by a wide margin; but it is a cost, and part 5 shows how it grows.
### 4. What each part was worth: the ablation

An **ablation** changes one part at a time, everything else equal, to see what each part is worth ('The schema as context' did the same with the layers of a database description). Two directions: take the good version and make **one** factor poor ("good − params": everything good except the argument descriptions), or take the poor version and make **one** factor good ("poor + params"). Twelve versions, 36 questions each, one run at temperature 0 (`measure.py --descriptions --save desc`, about 65 minutes):

| Version | Right tool (of 32) | Right args (of 32) | Right answer (of 34) | Prompt tokens |
|---|---|---|---|---|
| all good | 28 | **28** | **31** | 1,900 |
| good − names | 28 | 28 | 31 | 1,890 |
| good − descriptions | 25 | 25 | 28 | 1,466 |
| good − params | 29 | **12** | **15** | 1,572 |
| good − enums | 28 | 26 | 30 | 1,366 |
| good − lean | 29 | 28 | 31 | 1,976 |
| all poor | 18 | **8** | **10** | 668 |
| poor + names | **26** | 9 | 13 | 678 |
| poor + descriptions | **27** | 13 | 16 | 1,102 |
| poor + params | 19 | **14** | 17 | 996 |
| poor + enums | 14 | 11 | 16 | 1,206 |
| poor + lean | 10 | 0 | 4 | 592 |

How to read it: in the top half, a big drop means "this part is needed even when everything else is good"; in the bottom half, a big rise means "this part alone already helps a lot".

- **Formats with examples were the biggest single part.** Without them, the good version fell from 28 to 12 right arguments and from 31 to 15 right answers, even with the enums in place. Every month question failed the same way: `late_delivery_rate(month="March 2018")`, `count_orders(month="January 2018", status="canceled")` (the enum got the status right, the free-text month was wrong), `category_sales(category="health_beauty", month="May 2018")`. Then the model, reading "Unknown month 'May 2018'.", asked the **user** to "provide the month in the correct format, such as 'May' or '05'": it blamed the person for a format the tool never stated.
- **Names and descriptions decide the choice of tool.** Alone, each one lifted the right-tool count from 18 to 26 or 27: `late_delivery_rate` or a description that says "the share that arrived after the promised date" is enough to find the tool that `stats` hid. But they do not fix the arguments (9 and 13 of 32). In the good version, removing the names cost nothing (the descriptions name the tools' jobs anyway), while removing the descriptions cost 3 questions: two item questions went to `order_status` ("the delivery fee ... is not explicitly provided in the order status details") and one more handbook question was skipped.
- **Enums fix values, not formats.** Alone they lifted the right arguments only from 8 to 11, because months and dates have no enum. In the good version, removing them cost 2 (26 instead of 28): "watches" became `category="watches"` again, and "still on their way" became `status="on_the_way"` before the model corrected itself to `shipped` after the error. The good argument descriptions ("canceled is spelled with one l", "such as health_beauty") had already caught most of what the enums catch. Both together are safest: the description explains, the enum enforces.
- **"Lean" made no difference here, and its poor version taught something else.** Removing the extra knobs from the good tools changed nothing (28 and 28). Adding the `required` list and removing the knobs from the poor tools made things **worse** (10 right tools, 0 right arguments): with nothing but `get_order(id)` "Gets order data." and `order_info(id)` "Gets order information.", the two tools became indistinguishable, and the model sent all five status questions to `order_info`; the poor knob `include_history` of `get_order` had been the only hint that it was about the order's progress. And `calc(a, b)` "Calculates." caught "What is 15% of 80?" (`calc(a="15", b="80")`). When the descriptions are poor, the model clutches at any word it can find, even an accidental one.
- **The cost.** Each part adds tokens: the descriptions about 430, the formats about 330, the enums about 530 (most of them the 71 categories). All good is 1,900 prompt tokens against 668. The time per question did not grow with them (5.24 s all good, 5.73 s all poor, 6.3 to 7.1 s for most mixed versions), because wrong turns cost more time than reading.
- **How sure are these numbers?** One run per version, 32 questions. At temperature 0 a run repeats exactly (all poor and all good gave the same counts in two separate runs), so the noise is not in the sampling; it is in the prompt. Two tools that look alike are a coin flip that any small change of the prompt can turn over, as the lean versions showed. Read differences of 1 to 3 questions as "about the same", and differences of 10 or more (formats, names, descriptions) as real. Part 8 has the runs with randomness switched on.
### 5. Many tools

A real assistant does not stop at seven tools. Every team wants its own: tracking, refunds, e-mails, gift cards, rides. [`distractors.py`](../../labs/160-tools-the-model-uses-correctly/distractors.py) has 43 believable Orbit tools, all described the good way, some of them close neighbors of the real ones on purpose: `track_parcel` next to `order_status`, `read_handbook_page` and `faq_answer` next to `search_handbook`, `seller_late_rate` next to `late_delivery_rate`, `monthly_revenue` next to `category_sales`. A **distractor** is a tool that is offered but not needed: none of the 36 questions needs one. The seven good real tools were mixed with 8, 23 and 43 distractors, in a fixed shuffled order, and each question was asked once, first request only (`measure.py --many`, practice step 4):

| Tools offered | Right tool (of 32) | Right args (of 32) | Calls without need (of 4) | Prompt tokens, median | First request, median | Reading the prompt (1 token written), median |
|---|---|---|---|---|---|---|
| 7 | 32 | 32 | 0 | 1,900 | 3.34 s | 485 ms |
| 15 | 29 | 29 | 0 | 2,858 | 3.82 s | 804 ms |
| 30 | 29 | 29 | 1 | 4,460 | 5.06 s | 1,288 ms |
| 50 | 29 | 29 | 1 | 6,236 | 6.51 s | 1,978 ms |

(The reading time is the median of 20 requests per size that read the prompt and write one token, `max_tokens=1`: almost all of their time is reading, the **prefill**.)

What it shows, honestly:

- **The tokens and the time grow in a straight line; the accuracy, here, barely moves.** Each well-described tool costs about 100 to 280 tokens (6,236 − 1,900 = 4,336 tokens for 43 distractors, about 101 each, because they are shorter than the real seven), on every request. Reading 50 tool descriptions took about 2 seconds before the model wrote anything, four times the 485 ms of seven tools, and the first request took twice as long (6.51 against 3.34 s). On a paid API those tokens are billed on every request of every conversation.
- **The model was not tricked by the lookalikes.** Not one question went to `track_parcel`, `seller_late_rate` or `monthly_revenue`. The three questions lost from 15 tools on were the same three handbook questions as before (the warranty, Orbit Stars, the gift card), answered from memory instead of searched: "typically 30 days" (the handbook says 90), "typically 12 months" or "18 months" (it says 24). The "call without need" was `translate_text` for "Translate 'thank you for your order' into Portuguese", which is a fair use of a translation tool.
- **The order of the tools mattered as much as their number.** With exactly the same seven good tools, the order of the ablation (part 3) gave 28 right tools of 32; the shuffled order of this table gave 32, and the whole loop in the shuffled order (`measure.py --descriptions --variants good --shuffle`) answered all 34 questions with a fact right, against 31 in the first order. The difference was handbook questions searched in one order and answered from memory in the other. At temperature 0 nothing is random, yet a borderline choice ("search, or answer from what I believe?") turns on details of the prompt as small as the position of a description.

Our real tools were described well, and that is why the number of tools barely mattered. With poor real tools the picture changes (below). The public benchmark for this skill, the **Berkeley Function Calling Leaderboard** (BFCL; Shishir G. Patil and others, ICML 2025), tests it in categories with those very names: "simple" (one function), "multiple" (a question that "only invokes one function call out of 2 to 4" offered), "parallel" (several calls for one question), and "relevance detection" ("scenarios where none of the provided functions are relevant and supposed to be invoked"), the same four things our question set checks. OpenAI's guide gives a rule of thumb: "Aim for fewer than 20 functions available at the start of a turn at any one time", and calls it "a soft suggestion".

**The same test with the poor real tools** among the same good distractors (`measure.py --many --variants poor`):

| Tools offered | Right tool (of 32) | Right args (of 32) | Calls without need (of 4) | Questions sent to a distractor | Prompt tokens, median |
|---|---|---|---|---|---|
| 7 | 18 | 5 | 0 | 0 | 668 |
| 15 | 14 | 7 | 0 | 2 | 1,626 |
| 30 | 12 | 4 | 2 | 3 | 3,228 |
| 50 | **8** | **2** | 1 | 4 | 5,004 |

Here the drop is steep: from 18 right tools to 8. A well-described lookalike beats a poorly described real tool. "How often were deliveries to Bahia late in November 2017?" went to `seller_late_rate(seller_id="Bahia")`, a state written into a seller id; "How much revenue did watches bring in March 2018?" to `monthly_revenue(month="2018-03")`, all of Orbit's revenue instead of one category's; "Was order 001c85b5... delivered on time?" to `predict_late_delivery`; "How much was the delivery fee of order 00018f77...?" to `shipping_quote` with invented zip codes "00001". More often the model gave up on the vague real tools and called nothing: "None of the provided functions can calculate the share of late deliveries" (while `stats` was right there), or it counted days in its head, "166 days" from March 1 to August 15, 2018 (the right answer is 167). So the lesson of part 3 grows with the number of tools: **every vague description is a weak spot, and each new tool is another chance for a clearer neighbor to win it.**

### 6. Tool retrieval: offer only the few that fit

If most tools are not needed for a question, why send all of them? **Tool retrieval** chooses the few tools that fit the question before the model sees anything, and offers only those: the same idea as retrieving handbook pages for RAG, applied to tool descriptions. Two ways, each from an earlier phase:

- **By embeddings:** embed each tool's text (its name in words, its description and the descriptions of its arguments) once, embed the question with an instruction in front ("Given a user's question, retrieve the tool that can answer it"), and rank the tools by **cosine similarity** (how closely the two vectors point the same way; 1 is the same direction). Qwen3-Embedding-0.6B on the same graphics card: loading the model took 11.6 s (once), embedding the 50 tool texts 0.74 s (once), and one question 43 ms (median).
- **By keywords:** rank the tools by the words they share with the question, with `keyword_search()` of the RAG phases (a word in the tool's name counts twice). No model at all.

Then the model gets only the top k tools. **Recall@k** ("recall at k") is the share of questions whose right tool is among the k: the same recall as in 'Precision and recall', with "the right tool was retrieved" as a hit. A tool that is not offered cannot be called, so recall@k is a ceiling for everything after it. From the 50 tools (`measure.py --retrieval`, practice step 4):

| Retrieval | k | Recall@k (of 32) | Right tool (of 32) | Right args (of 32) | Calls without need (of 4) | Prompt tokens, median | First request, median |
|---|---|---|---|---|---|---|---|
| none: all 50 tools | 50 | 32 | 29 | 29 | 1 | 6,236 | 6.51 s |
| embeddings | 3 | 27 | 27 | 27 | 1 | 618 | 2.91 s |
| embeddings | 5 | 27 | 27 | 27 | 1 | 860 | 2.81 s |
| keywords | 3 | 31 | 28 | 28 | 0 | 654 | 2.78 s |
| keywords | 5 | **32** | **29** | **29** | 1 | 994 | 3.31 s |
| hybrid: both rankings merged | 3 | 29 | 27 | 27 | 1 | 638 | 2.98 s |
| hybrid: both rankings merged | 5 | **32** | **29** | **29** | 1 | 936 | 2.88 s |
| embeddings + `search_handbook` pinned | 3 (+1) | **32** | **30** | **30** | 1 | 782 | 2.85 s |
| embeddings + `search_handbook` pinned | 5 (+1) | **32** | **29** | **29** | 1 | 1,024 | 3.06 s |

(**Hybrid** retrieval merges the two rankings by **reciprocal rank fusion**: each tool gets 1/(60 + its place) from each ranking, and the sums are sorted. A tool that is third by embeddings and first by keywords gets 1/63 + 1/61 = 0.0323, more than a tool that is first by embeddings and tenth by keywords: 1/61 + 1/70 = 0.0307. The 60 is the usual constant; it keeps one first place from outweighing everything else. **Pinning** always offers `search_handbook`, plus the top k by embeddings. `measure.py --retrieval --methods hybrid pin`.)

- **Retrieval cut the prompt by a factor of 6 to 10 and the first request by half, at the same accuracy** (keywords with k = 5: 29 of 32, like all 50 tools, with 994 prompt tokens instead of 6,236).
- **Embeddings missed every handbook question, even at k = 5.** For "How many Orbit Stars do you need before you can use them?" they offered `stars_balance`, `gift_card_balance` and `store_hours`; for "How long is an Orbit gift card valid?" `gift_card_balance`. A narrow tool whose name sounds like the question beats a broad tool that covers it: `search_handbook`'s description lists ten topics, so its vector is a blur of all of them. The model then answered from memory ("Orbit gift cards typically have a validity period of 3 years", the truth is 24 months). Keywords found the handbook tool every time, because its description contains the question's words ("warranty", "Stars", "gift cards").
- **Recall is a ceiling, not a guarantee.** Hybrid with k = 5 and pinning brought the recall to 32 of 32, and the right tools only to 29 or 30, the same as all 50 tools. The misses were the same handbook questions as in part 5: `search_handbook` was offered, and the model answered from memory anyway ("The legal warranty on electronics ... is typically 1 year", the handbook says 90 days). Retrieval can only remove the reason "the tool was not there"; the reason "the model thought it knew" stays, and needs the description, a system prompt, or a workflow step.
- **The fixes are design choices:** always offer the few general tools (**pinning**), merge two rankings (**hybrid** retrieval), write example questions into the text that is embedded, or group tools by topic and let the model pick a group first. Anthropic and OpenAI now offer tool search on their platforms for the same reason: Anthropic's *Tool Search Tool* keeps tools out of the prompt until a search finds them ("regex-based and BM25-based search tools out of the box", or your own "using embeddings"), and OpenAI's guide suggests to "defer large or infrequently used parts of your tool surface instead of exposing everything up front" with `tool_search`, and to use **namespaces** ("group related tools by domain, such as `crm`, `billing`, or `shipping`"). Anthropic's essay recommends namespacing too: common prefixes "can help delineate boundaries between lots of tools".
- **Measure the recall first.** It is cheap (no language model needed) and it is the ceiling. Our embeddings looked fine on most questions and failed silently on a whole kind of question.
### 7. Parallel tool calls

**Parallel tool calls** are several tool calls in one answer of the model, each with its own id and its own result ('Function calling' showed two in one answer). They are right when the calls are **independent**: none needs another's result. "What are the statuses of orders A and B?" needs two lookups that can go out together. They are wrong when a call is **dependent**: its arguments come from an earlier result. "How many days late was order A?" needs the order's dates before `days_between` can be called, and writing both calls at once means guessing the dates, which is exactly what 'Knowing when to stop' caught the model doing on long chains.

What one answer with several calls saves is **steps**. Each step is one more request, which re-reads the whole conversation (the prefill) and costs its fixed overhead; the tokens of the calls themselves are the same either way. Picture a shopping list: one trip with the whole list, or one trip per item.

We asked 8 questions with independent parts (two or three orders, two states, two months, an order and a rule, ...) and 4 with dependent parts, with the seven good tools and three system prompts (instructions at the start of the conversation): none; `ONE_AT_A_TIME` of 'Knowing when to stop' ("Make one tool call at a time, and wait for its result before you choose the next call. Never guess a number or a date that a tool can give you."); and `PARALLEL` ("When a question needs several lookups that do not depend on each other, ask for all of them in one answer. When a lookup needs the result of another one, wait for that result first. Never guess ..."). Three runs at temperature 0 (`measure.py --parallel --runs 3`, practice step 5):

| System prompt | Questions | First answer had 2 or more calls | Right final answer | Steps, median | Tokens, median | Seconds, median |
|---|---|---|---|---|---|---|
| none | independent (24 answers) | **24 of 24** | 24 of 24 | 2 | 4,346 | 17.25 |
| `ONE_AT_A_TIME` | independent (24) | 0 of 24 | 21 of 24 | 3 | 6,436 | 16.42 |
| `PARALLEL` | independent (24) | 24 of 24 | 24 of 24 | 2 | 4,455 | 17.61 |
| none | dependent (12) | 0 of 12 | 6 of 12 | 3 | 6,280 | 11.78 |
| `ONE_AT_A_TIME` | dependent (12) | 0 of 12 | 9 of 12 | 4 | 7,573 | 11.31 |
| `PARALLEL` | dependent (12) | 0 of 12 | 9 of 12 | 4 | 7,643 | 11.59 |

The three runs gave the same calls and answers; only the seconds moved (by up to about 2 s on one question).

- **Qwen3 makes parallel calls by itself, and only where they fit.** With no system prompt, every independent question got all its calls in the first answer (three `order_status` calls for three orders), and no dependent question did: it looked the order up first and counted the days after. The `PARALLEL` prompt changed nothing on the independent questions, because the model did it already. (Our longer chains in 'Knowing when to stop' were different: there, without a prompt, it did write dependent calls at once. Short, clear questions are easier.)
- **What it saved: one step, a third of the tokens, a second or two.** One at a time took 3 steps instead of 2 and 6,436 tokens instead of 4,346 (each extra step re-reads the conversation with its first results). The seconds look the same in the medians, but those mix very different questions; question by question, the parallel answer was faster on 6 of the 7 independent questions that both versions answered right, by 0.2 to 2.3 s (median of three runs each), for example 14.7 against 16.9 s for two orders and 23.5 against 25.8 s for three. One more run that keeps every step (`--parallel --runs 1 --save par_steps`) shows where the time goes. Two orders in parallel: 2 requests that read 4,137 tokens and wrote 179, 11.4 s. One at a time: 3 requests that read 6,320 tokens and wrote 190, 16.4 s. (The seconds are the shakiest number here: other jobs shared the server, and the `PARALLEL` prompt, with the same two calls, took 15.8 s in that run. Trust the steps and the tokens more.) The tokens written are almost the same (the calls must be written either way); the extra request re-reads the conversation and has its own overhead. The one exception, the order-and-handbook question, was slower in parallel only because its final answer came out longer (223 tokens written, against 152).
- **"Never guess" mattered more than "parallel".** The dependent question "How many items of the same category as order 000229ec... were sold in the month that order was bought?" went, without a system prompt, `order_items` (the category: `furniture_decor`), then `count_orders(month="2023-10", status="delivered")`: a month out of nowhere, instead of looking the order's date up. Both prompts that say "Never guess a number or a date that a tool can give you" made it call `order_status` for the date and `category_sales` for the count: 612, right. That one question is the whole difference between 6 and 9 of 12.
- **A bug in our own schema showed up here.** "Compare the late delivery rate of all of Brazil in March 2018 with April 2018" was called with `"state": null`. Our schema allowed it (`"type": ["string", "null"]`), but the `enum` of 27 codes did not contain null, so `check_arguments()` refused the value, as JSON schema says it must. With no prompt, the model sent the same two calls once more, then left `state` out and answered right in 4 steps (33 s); with `ONE_AT_A_TIME` it tried `null`, then `""`, then `null` again, and `no_progress` stopped it with no answer (the 3 misses of 24). A schema that contradicts itself is a trap for the model and the code alike; the fix is to put `null` into the enum, or to drop `"null"` from the type and let the argument be left out. We kept the schema as it was measured, and marked it in `orbit_tools.py`.
- **When to switch parallel calls off.** OpenAI's API has a request field for it: "You can prevent this by setting `parallel_tool_calls` to `false`, which ensures exactly zero or one tool is called." Do it for tools that act and must happen in order (refund, then e-mail the customer), and for weak models that guess dependent values. Our server does not have that field (it ignores unknown fields), so a system prompt like `ONE_AT_A_TIME` is our switch, and it costs a step per extra call.
- **Our loop runs the parallel calls one after another.** The model asks for them together, but `run_agent()` runs them in order, because our tools take milliseconds. With slow tools (a web service that takes 1 s each), the loop could run them at the same time with threads or async code ('Threads, processes and async'), and three calls would take about 1 s instead of 3. The results must still go back in the order of the calls, because Qwen3 pairs them by order ('Function calling').
### 8. How sure are we? Randomness, and the limits of this lab

Temperature 0 makes every run repeat exactly, which is good for comparing versions and bad for knowing how much luck is in a count. So the two ends, all poor and all good, were also run three times at temperature 0.7 (our server's default: the model samples among likely tokens, so each run can differ):

| Temperature 0.7, three runs | All poor | All good |
|---|---|---|
| Right tool (of 32) | 19, 18, 18 | 27, 27, 28 |
| Right arguments (of 32) | 9, 8, 7 | 27, 27, 28 |
| Right answer (of 34) | 12, 11, 11 | 30, 30, 31 |
| Questions whose right or wrong answer changed between the three runs | 3 of 36 | 1 of 36 |
| Seconds per question, median of each run | 6.92, 7.51, 7.76 | 6.63, 6.35, 6.64 |

With randomness, each count moved by one or two questions between runs, and the gap between poor and good (about 20 right answers of 34) is ten times larger than that wobble. The poor version also wobbled more: three questions flipped between right and wrong across its runs (a gift card answer, an item question, a date question), against one for the good version (the Orbit Stars question, searched in one run and not in the others). Clear descriptions make the model not only more often right, but also more predictable. (The seconds of these runs are higher than those of the temperature-0 runs earlier in the day, for both versions; the server's other graphics cards were busy with other work, so compare seconds only within one table.)

**The limits.** One model (Qwen3-8B, thinking off), seven tools, 36 questions written by us, a fact check that looks for words in the answer, one run per version for the ablation. The questions were written before the good descriptions were tuned, and the good descriptions were not tuned on the answers (one version, written once), but the same person wrote both: a stranger's tools and a stranger's questions would show more failures. Larger and newer models make fewer of these mistakes; the Berkeley Function Calling Leaderboard compares hundreds of models on the same skills. The direction of every finding here agrees with the public advice of Anthropic and OpenAI quoted above; the sizes are ours.

**A checklist, from what we measured:**

1. A name that says the job, for the tool and every argument (`order_id`, not `id`).
2. A description: what it does, when to use it, **when not** (name the other tool), what comes back.
3. Every argument: meaning, **format and an example**.
4. An **enum** for every fixed list the data spells its own way; null in the enum if the argument may be null.
5. Only the arguments the tool needs, with the `required` list; no knobs "for later".
6. Short results and clear errors ('When tools fail').
7. A question set with the expected tool, arguments and fact, including questions that need no tool; measure, change one thing, measure again.
8. Many tools: count the tokens, measure the right-tool rate as the list grows, and retrieve or group them; measure the recall of the retrieval before you trust it.
9. Parallel calls for independent reads; one call at a time for dependent steps and for actions that must happen in order.
### Key terms

| Term | Meaning |
|---|---|
| **Tool description** | The text the model reads about a tool: what it does, when to use it and when not, and what comes back; with the name and the schema, all the model knows about the tool |
| **Tool parameter** | One argument of a tool, described in its schema by a name, a type, a meaning, and often a format, an example or an enum |
| **Enum** | The JSON schema keyword for a fixed list of allowed values, such as the 27 state codes; the model reads the list, and a check refuses any other value |
| **Required** | The schema's list of arguments that every call must give |
| **Tool selection** | The model's choice of which tool to call for a question, or of no tool |
| **Valid-argument rate** | The share of calls whose arguments are exactly right and fit the schema |
| **Ablation** | A test that changes one part at a time, everything else equal, to see what each part is worth |
| **Distractor** | A tool that is offered but not needed for the question; it tests whether the model is led astray |
| **Tool retrieval** | Choosing the few tools that fit a question (by embeddings or keywords) and offering only those to the model |
| **Recall@k** | The share of questions whose right tool is among the k tools that retrieval chose |
| **Hybrid retrieval** | Merging two rankings, such as embeddings and keywords, into one, here by reciprocal rank fusion (each ranking gives a tool 1/(60 + its place), and the sums are sorted) |
| **Pinning** | Always offering a few general tools, whatever retrieval chose, so that a broad tool cannot be lost to narrow lookalikes |
| **Namespacing** | Giving related tools a common prefix (`orders_status`, `orders_items`), so that their boundaries are clear among many tools |
| **Parallel tool calls** | Several tool calls in one answer of the model; right when the calls do not depend on each other |
| **Dependent call** | A call whose arguments come from the result of an earlier call; it cannot be made in parallel with it |

### Common mistakes

- Writing a tool for yourself instead of for the model. "Gets stats." is clear to its author and useless to a reader who has only those two words.
- Free text where the values are a fixed list. "Sao Paulo" for `SP` and "cancelled" for `canceled` failed on our server; an enum (or at least the format in the description) prevents it.
- Ambiguous formats. Write the format and an example for every date, month, id and amount ("as YYYY-MM, such as 2018-03"); "14/12/2017" could be December 14 or nobody knows what.
- Two tools that sound alike. `get_order` and `order_info` sent four of four item questions to the wrong tool; say in each description when to use the OTHER one.
- Extra optional knobs "for flexibility". The model fills them anyway (`"group_by": "status"`, `"verbose": true`), and each one is a chance to be wrong.
- Believing a good description guarantees a call. The good handbook tool was still skipped on questions the model thought it knew; measure, and use a workflow where a step must always happen ('Workflow or agent?').
- Measuring tool use without questions that need no tool. A model that calls something for everything looks perfect on the other questions.
- Offering every tool on every request. Each description is paid for on every request, and lookalikes confuse; retrieve the few that fit, but measure the recall, because a tool that is not offered cannot be called.
- Running dependent calls in parallel. Several calls in one answer are right only when none needs another's result; otherwise the model guesses the missing values ('Knowing when to stop').
- A schema that contradicts itself. Ours allowed `"state": null` in the type but not in the enum, so the check refused what the schema invited; put null into the enum, or let the argument be left out instead.
- Judging a tool by its first call only. Errors let the model try again in the loop, but on our server a bad first call usually ended in an apology or a promise ("Let me try a different approach"), not in a second call.

### Read more

- Ken A and colleagues (Anthropic), [*Writing effective tools for agents — with agents*](https://www.anthropic.com/engineering/writing-tools-for-agents) (September 2025): choosing tools, namespacing, unambiguous parameter names, meaningful results, token efficiency, and evaluating tools with an agent.
- OpenAI API docs, [*Function calling*](https://developers.openai.com/api/docs/guides/function-calling): "Best practices for defining functions" (the intern test, enums, fewer than 20 functions), `parallel_tool_calls`, namespaces and tool search.
- Bin Wu and colleagues (Anthropic), [*Introducing advanced tool use on the Claude Developer Platform*](https://www.anthropic.com/engineering/advanced-tool-use) (November 2025): the Tool Search Tool (tool retrieval as a tool) and tool use examples.
- Shishir G. Patil and others, [*The Berkeley Function Calling Leaderboard*](https://gorilla.cs.berkeley.edu/leaderboard.html) (ICML 2025), and its [first blog post](https://gorilla.cs.berkeley.edu/blogs/8_berkeley_function_calling_leaderboard.html): the public benchmark of the same skills, with simple, multiple, parallel and irrelevance categories.
- The paper of the phase: Shunyu Yao and others, [*ReAct: Synergizing Reasoning and Acting in Language Models*](https://arxiv.org/abs/2210.03629) (2022, ICLR 2023): its actions (`search[entity]`, `lookup[string]`, `finish[answer]`) were a tiny, carefully described tool set.
## Practice

You need **two terminals** (text windows where you type commands): one for the model server, which keeps running, and one for everything else. In both, go to the project folder: `cd ~/orbit`. The tools read the shop's database, so PostgreSQL (the database, in its container `orbit-postgres`) must be running too. Everything in this lab only reads.

### 1. Start the server (1 min)

```bash
CUDA_VISIBLE_DEVICES=0 uv run uvicorn orbit.serving.llm_server:app --port 8000
```

(`CUDA_VISIBLE_DEVICES=0`: use only GPU 0, the first graphics card. **uvicorn** is the program that runs the server and listens at door number 8000, the **port**.) Wait for `Application startup complete.`, about 20 seconds.

### 2. Read the two versions, and count their tokens (2 min)

Open [`labs/160-tools-the-model-uses-correctly/orbit_tools.py`](../../labs/160-tools-the-model-uses-correctly/orbit_tools.py) and find `TOOL_DEFS`: every tool with its good and poor name, its good and poor description, and each argument (`Param`) with its two names, two descriptions and its enum. `build_tool()` makes the version the model sees from the factors that are switched on. Then, in the second terminal:

```bash
uv run python labs/160-tools-the-model-uses-correctly/measure.py --prompt
```

`--prompt` asks the server's `/tokenize` address (which shows the exact prompt the model would read) how many tokens each version adds:

```
prompt without tools: 28 tokens
  poor             seven tools add 638 tokens
  good             seven tools add 1870 tokens
  poor+names       seven tools add 647 tokens
  poor+descriptions seven tools add 1072 tokens
  poor+params      seven tools add 966 tokens
  poor+enums       seven tools add 1175 tokens
  poor+lean        seven tools add 562 tokens
  good search_handbook      alone adds 247 tokens
  good order_status         alone adds 277 tokens
  good order_items          alone adds 282 tokens
  good days_between         alone adds 235 tokens
  good late_delivery_rate   alone adds 368 tokens
  good count_orders         alone adds 282 tokens
  good category_sales       alone adds 671 tokens
   7 tools (seven good + distractors) add 1870
  15 tools (seven good + distractors) add 2827
  30 tools (seven good + distractors) add 4429
  50 tools (seven good + distractors) add 6205
```

### 3. Poor against good (3 min)

```bash
uv run python labs/160-tools-the-model-uses-correctly/measure.py --descriptions --variants poor good --every 3
```

`--descriptions` runs the agent loop on the questions with each version of the tools; `--variants poor good` takes the two ends; `--every 3` asks only every third question (12 of 36), so it takes about two minutes. It prints one row per version, the same columns as the table of theory part 3. Then look at what the poor version did, from the saved full run of this page, without the model:

```bash
uv run python labs/160-tools-the-model-uses-correctly/measure.py --report desc
```

The full runs take longer; their commands, for when you have the time:

```bash
uv run python labs/160-tools-the-model-uses-correctly/measure.py --descriptions --save desc                 # 12 versions x 36 questions, about 60 minutes
uv run python labs/160-tools-the-model-uses-correctly/measure.py --descriptions --variants poor good --runs 3 --temperature 0.7 --save desc_t07
```

### 4. Many tools, and tool retrieval (2 min)

```bash
uv run python labs/160-tools-the-model-uses-correctly/measure.py --many --every 3 --sizes 7 50
CUDA_VISIBLE_DEVICES=0 uv run python labs/160-tools-the-model-uses-correctly/measure.py --retrieval --every 3 --k 3
```

`--many` sends only the first request of each question, with 7 and with 50 tools (the seven good ones mixed with distractors from [`distractors.py`](../../labs/160-tools-the-model-uses-correctly/distractors.py)), and then times how long the server takes to read each prompt. `--retrieval` loads the embedding model (on GPU 0 too: the 0.6-billion-number model takes about 1.2 GB next to the 16 GB of Qwen3-8B), ranks the 50 tools for each question by embeddings and by keywords, and offers only the top 3. Compare the prompt tokens and the right-tool counts with the tables of theory parts 5 and 6.

### 5. Parallel calls (2 min)

```bash
uv run python labs/160-tools-the-model-uses-correctly/measure.py --parallel --every 2 --systems none one_at_a_time
```

Six of the twelve questions (four whose parts are independent, two whose parts depend on each other), with no system prompt and with `ONE_AT_A_TIME`. Look at the column "first answer had 2+ calls" and at the steps and seconds, and compare with theory part 7. Then stop the server with **Ctrl+C** in its terminal.

### What you built

- [`labs/160-tools-the-model-uses-correctly/`](../../labs/160-tools-the-model-uses-correctly/): seven real Orbit tools written twice and split into five factors (`orbit_tools.py`), 36 questions plus 12 for parallel calls, with every expected fact worked out from the database (`questions.py`), 43 believable distractor tools (`distractors.py`), the measurement of descriptions, many tools, retrieval and parallel calls (`measure.py`), its tests (`test_lab.py`, no model needed: `uv run pytest labs/160-tools-the-model-uses-correctly/test_lab.py`), the saved answers of every run (`runs/`) and [`results.md`](../../labs/160-tools-the-model-uses-correctly/results.md) with every number and its command.
- No change to the product's code: the lab uses `run_agent()`, `Limits()`, `check_arguments()` and the embedding model as they are.

**For the assistant:** every tool the data agent gets from now on ('The data agent, version one', 'The agent asks a model') is written the good way: a clear name, when to use it and when not, formats with examples, enums for fixed lists, few arguments. And it is measured on questions before it is trusted.
## Quiz after

These questions are about what you built and measured. Write your answer on the **Your answer** line under each question. Answer all 10 first, and only then check them in [Answers: quiz after](#answers-quiz-after) at the end of this page.

Reminder: a **tool description** is what the model reads about a tool (its name, what it does, when to use it, and the schema of its arguments); an **enum** is a fixed list of allowed values for an argument; the **valid-argument rate** is the share of calls with exactly the right arguments; **tool retrieval** offers the model only the few tools that fit the question.

**1.** With the poor tools, "How many orders were cancelled in January 2018?" became `count(period="2018-01", kind="cancelled")` and failed. What made the good version get `status="canceled"`?

- A. A longer system prompt
- B. A higher temperature
- C. Nothing: the good version failed too
- D. The argument's description ("canceled is spelled with one l") and an enum of the 8 statuses as the data spells them; the model picks from the list instead of copying the question's spelling

**Your answer:**

**2.** In the ablation, "good − params" (everything good except the argument descriptions with formats and examples) fell from 28 to 12 right arguments of 32. What happened?

- A. The model chose the wrong tools
- B. The enums were removed too
- C. The server refused the requests
- D. Months were written as "March 2018" instead of "2018-03", and every month question failed; reading "Unknown month 'May 2018'.", the model then asked the user to give the month "in the correct format, such as 'May'"

**Your answer:**

**3.** "poor + names" and "poor + descriptions" lifted the right-tool count from 18 to 26 and 27 of 32, but the right arguments only from 8 to 9 and 13. What does that say?

- A. Names and descriptions are useless
- B. Names and descriptions decide which tool is chosen; formats and enums decide whether its arguments are right; a tool needs both
- C. The model ignores descriptions
- D. Arguments matter only for the handbook tool

**Your answer:**

**4.** With the poor tools, all four questions about what an order contained went to `get_order` ("Gets order data.") instead of `order_info` ("Gets order information."). What is the lesson?

- A. The model always picks the first tool in the list
- B. Two tools whose descriptions sound alike are a coin flip for the model; each description must say what it returns and when to use the other tool ("Not for what the order contained: use order_items")
- C. Order tools should never have ids
- D. The database was missing the items

**Your answer:**

**5.** The seven good tools added 1,870 prompt tokens to every request, the poor ones 638. What did that cost here, and why?

- A. No extra time per question (5.24 s good against 5.73 s poor, medians), because the poor version lost more time on wrong calls, errors and retries than the good one spent reading; on a paid API the extra tokens are still billed on every request
- B. Twice the time per question, because reading is as slow as writing
- C. Nothing at all, because descriptions are free
- D. The good version did not fit into the context window

**Your answer:**

**6.** From 7 to 50 well-described tools, what changed on our server?

- A. Right tools fell from 32 to 5 of 32: the model was lost among the distractors
- B. Nothing at all
- C. The prompt grew from 1,900 to 6,236 tokens and reading it from 485 to 1,978 ms; the right tools went from 32 to 29 of 32, and the 3 misses were handbook questions answered from memory, not lookalike tools chosen by mistake
- D. The server ran out of memory at 30 tools

**Your answer:**

**7.** Tool retrieval by embeddings never offered `search_handbook` for the 5 handbook questions, even with k = 5. What does that show?

- A. A tool that is not offered cannot be called, so recall@k (the share of questions whose right tool is among the k) is the ceiling of everything after it; a broad tool lost to narrow tools whose names sounded like the question (`stars_balance`, `gift_card_balance`), and pinning general tools, keywords or hybrid retrieval are the fixes to measure
- B. Embeddings are always worse than keywords
- C. k = 5 was too small; k = 6 would have found it
- D. The handbook tool's description was poor

**Your answer:**

**8.** On 8 questions with independent parts, Qwen3 with no system prompt put all the calls in its first answer every time. What did that save against `ONE_AT_A_TIME`?

- A. Nothing: the same steps and tokens
- B. One step per question (2 instead of 3) and about a third of the tokens (4,346 against 6,436, medians), because each extra step re-reads the conversation; a second or two on most questions
- C. Half the tokens of the tool calls themselves
- D. All the time of the tools, because they ran at the same time

**Your answer:**

**9.** Why are parallel calls wrong for "How many days late was order 001c85b5f68d2be0cb0797afc9e8ce9a?"

- A. Because `days_between` cannot be called twice
- B. Because our server refuses two calls in one answer
- C. Because the second call needs the result of the first (the promised and delivered dates); written at once, its dates would be guesses. Qwen3 did not make that mistake on our 4 dependent questions, but "never guess a date that a tool can give you" still fixed a guessed month on one of them
- D. Because parallel calls are always slower

**Your answer:**

**10.** The good tools still skipped the handbook search on three questions (the warranty, Orbit Stars, the gift card) and answered "typically 30 days" where the handbook says 90. What does that teach?

- A. The handbook tool is broken
- B. Temperature 0 makes the model skip tools
- C. Good descriptions are useless for search tools
- D. A good description raises the odds of a call but cannot force one on a question the model thinks it knows; measure it, and where a step must always happen, run it in a workflow (or force it) instead of hoping

**Your answer:**
## Interview questions

After this iteration you can answer these. Pick two, say your answer out loud in under 2 minutes, then compare with the [model answers](#answers-interview-questions) at the end of this page.

A few words appear in almost every question:

- **LLM** (large language model): a program that learned from a huge amount of text to guess the next piece of text, one **token** (a small piece of text) at a time.
- **Tool:** a function of your program that the model may ask you to run, described by a name, a description and a **schema** (the JSON description of its arguments); a **tool call** is that request.
- **Agent:** a program in which the model chooses the next step (which tool, with what, and when to stop), in a loop.

### AI engineering

**1. How do you design tool schemas that a model uses correctly?**

*Think of a new colleague with only the sheet you gave them: names, when to use and when not, formats, fixed lists, few arguments. And how you would prove it works.*

**2. Your agent has fifty tools and starts picking the wrong ones. What do you do?**

*What grows with the number of tools, which tools confuse it, and how to offer fewer per request without hiding the right one.*

**3. When should a model make several tool calls in one answer, and what does it save?**

*Independent and dependent calls, what one answer saves in requests and seconds, and when you would switch it off.*

**4. How do you know whether a tool description is good?**

*A question set, the three rates, questions that need no tool, one change at a time.*

**5. Enum or free text for an argument: how do you decide?**

*What each one costs in tokens and what each one risks in silent mistakes.*

### From the question banks

The folder [questions/](../../questions/) holds three lists of interview questions, with an estimate of how often each one is asked: **AI** (AI engineering), **DE** (data engineering) and **ML** (machine learning engineering). The number is the question's number in its list. This iteration prepares you for the questions below. Ask yourself each one. The last column says where on this page the answer is.

| Bank | Question | Where the answer is |
|---|---|---|
| AI 125 | How do you design tool schemas that a model uses correctly? | [Interview question 1](#answers-interview-questions), [Theory, parts 1 to 4](#1-the-description-is-all-the-model-knows) |
| AI 126 | There are too many tools: how do you select or retrieve the right ones? | [Interview question 2](#answers-interview-questions), [Theory, parts 5 and 6](#5-many-tools) |
| AI 156 | Parallel tool calls: when are they right, and how do dependencies between calls change that? | [Interview question 3](#answers-interview-questions), [Theory, part 7](#7-parallel-tool-calls) |
## Finish

1. Add a row for this iteration to the [progress table](../README.md#progress), with your two quiz scores and the date, for example:

```
| 160 | [Tools the model uses correctly](phase-14-agents/160-tools-the-model-uses-correctly.md) | Lab | 7/10 | 9/10 | 2027-08-07 |
```

2. Add what you measured to the [scoreboard](../../docs/scoreboard.md), with your own numbers from the practice (put the next free number in the first column):

```
| N | 160 · Tools the model uses correctly | Qwen3-8B, 7 real tools (handbook, orders, dates, rates, counts, sales) written poor and good, 36 questions (32 need one tool, 4 none), temperature 0: right tool, right arguments, right final answer; ablation of 5 factors; 7 to 50 tools; tool retrieval from 50; 12 parallel and dependent questions × 3 system prompts, 3 runs | good tools: 28/32 right tool, 28/32 right args, 31/34 right answers, 0 failed calls, 1,900 prompt tokens; 50 good tools: 29/32 with 6,236 tokens; keyword retrieval k = 5: 29/32 with 994 tokens; parallel on 8/8 independent questions: 2 steps, 4,346 tokens | poor tools: 18/32, 8/32, 10/34, 23 failed or error calls, 668 tokens; good without formats: 12/32 right args; 50 tools with poor real ones: 8/32; embedding retrieval: recall 27/32; one call at a time: 3 steps, 6,436 tokens | `uv run python labs/160-tools-the-model-uses-correctly/measure.py --report desc many many_poor retr retr2 par` (runs: `--descriptions --save desc`, `--many --save many`, `--retrieval --save retr`, `--parallel --runs 3 --save par`) |
```

3. Update the counts in the README (how many iterations you have finished, how ready you are for each interview, how far the next milestone is):

```bash
uv run python scripts/build_roadmap.py
```

4. Save a snapshot of your work in git (the project's history) and upload it:

```bash
git status
git add -A
git commit -m "Iteration 160: Tools the model uses correctly"
git push
```
## Answers

Open each part only after you have answered its questions.

### Answers: quiz before

**1. B.** Taught in 'Function calling': in "auto" mode the server only reads the calls out of the model's text, so the client checks them. `check_arguments()` looks for missing required arguments, unknown arguments, values of the wrong type (a number where text belongs) and values outside an `enum`, and `call_tool()` sends every problem back to the model as the tool result. On this page that check is what turns `kind="cancelled"` into an error the model can read, and an enum in the schema is what lets it catch the wrong value at all.
*Why not the others:* A: valid JSON can still miss an argument or use the wrong type. C: constrained decoding is used only for the forced modes, not for "auto". D: the database is the tool's business; the schema check knows nothing about rows.

**2. C.** Taught in 'Function calling': the server prefills `<tool_call>` and lets the model write only `{"name": ..., "arguments": {...}}` with a name from the list. With several tools, the grammar cannot know which tool's schema applies until the name is written, so the arguments may be any JSON object; with exactly one tool, they follow its schema. And the forced answer is exactly one call. So a valid call is guaranteed, not a sensible one.
*Why not the others:* A: only with one possible tool are the arguments tied to its schema. B: the forced answer is exactly one call; the two-call questions lost their second call. D: the grammar was added for forced tool calls too.

**3. A.** Taught in 'Function calling': Qwen3's chat template writes a fixed instruction once ("# Tools", "You may call one or more functions ...", the format of a call), about 82 tokens, and then one JSON line per tool. So the first tool costs its own line plus the instruction, and each further tool only its line. On this page, the seven good tools add 1,870 tokens and 50 tools 6,205: the instruction is a small part, the descriptions are the rest.
*Why not the others:* B: nothing is compressed; the template writes every description in full. C: no description was cut. D: tokens are counted as written, however similar the texts are.

**4. C.** Taught in 'The agent loop from scratch': the loop ends when the model answers without a call. On a question that needs one call, that happens on the second request, exactly as in one round. Only questions that need two or more calls in a row take more steps (and more tokens). This page uses the same loop, so a question with good tools usually takes 2 steps.
*Why not the others:* A: both ways ran on the same server at the same speed. B: the loop made the same calls. D: one round sends the descriptions with each of its two requests, like the loop.

**5. C.** Taught in 'The agent loop from scratch': the arguments of a call are checked in `call_tool()` (JSON, then the schema), and a problem becomes the model's next observation, such as `{"error": "Wrong arguments for days_between: missing argument 'end'."}`. A final answer of a fixed shape is checked separately, with a `final_answer` tool or one more request with `response_format`, and the repairs are capped. This page measures how often the arguments are right in the first place.
*Why not the others:* A: the model can write broken or wrong JSON at any time. B: asking the model to check itself is not a check. D: in "auto" mode the server passes calls on; the client checks them.

**6. A.** Taught in 'Knowing when to stop': calls that depend on each other must wait for each other's results. Without instructions the model wrote the later calls at once and guessed the dates they needed, so whole chains went wrong together; the one-sentence system prompt `ONE_AT_A_TIME` made it go step by step, 17 of 30 right. On this page the same prompt meets questions whose parts are independent, where waiting is not needed.
*Why not the others:* B: no time limit was set on those runs. C: the tools returned the database's real dates. D: the model made many calls per answer; that was the problem.

**7. D.** Taught in 'Knowing when to stop': the call key is the tool's name plus its arguments as canonical JSON (keys sorted), so the same call written two ways counts as one. Comparing names alone would stop good runs, because a chain over several orders calls `order_status` again and again with different ids. On this page, the same reasoning applies to scoring: a call is right only with exactly the expected arguments, not only the right name.
*Why not the others:* A: names alone give false alarms on good chains. B: a random number would make every call different. C: the time says nothing about whether the call is the same.

**8. B.** Taught in 'The schema as context': an error is loud and gets repaired; a wrong value in a filter quietly matches nothing, and 0 looks like an answer. That is why the value list of `order_status` went into the schema text. On this page the same values come back as the `enum` of `count_orders`, and `"cancelled"` (two l's) against `canceled` is the same silent kind of mistake, caught by the enum.
*Why not the others:* A: PostgreSQL's errors were passed to the model on that page. C: the value lists were put into the prompt on purpose. D: a filter on a wrong value is as fast as on a right one.

**9. D.** Taught in 'Threads, processes and async': the calls spend their time waiting (I/O-bound), so 10 at once need ⌈100 ÷ 10⌉ = 10 rounds of 50 ms, about 0.50 s; the measured 0.61 s adds the cost of the calls themselves. On this page, parallel tool calls give an agent the chance to run several waiting tools at once in the same way, if its loop runs them concurrently (ours runs them one after another).
*Why not the others:* A: that is "all 100 at once", not 10. B: each call still waits 50 ms; only the waits overlap. C: waiting jobs do not use the processor; that is why threads and async help here.

**10. A.** Taught in 'Precision and recall': precision = TP ÷ (TP + FP) = 6 ÷ 8 = 0.75 (of what was flagged, the share that was right), recall = TP ÷ (TP + FN) = 6 ÷ 10 = 0.6 (of what was really late, the share that was caught), where TP (true positives) are flagged orders that were late. On this page recall comes back as recall@k: of the questions that need a tool, the share whose right tool was among the k retrieved.
*Why not the others:* B: the two are swapped. C: recall divides by all 10 late orders, not by the 8 flagged. D: 8 ÷ 10 mixes flagged orders with late orders, which is neither.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress).

Now go back up and read the [theory](#theory).
### Answers: quiz after

**1. D.** The poor `kind` argument was free text described as "status", so the model copied the question's word, "cancelled", with two l's; the data says `canceled`. The good `status` argument says "canceled is spelled with one l" and lists the 8 allowed values, so the model picks `"canceled"` from the list, and `check_arguments()` would refuse anything else. In the ablation, the description alone and the enum alone each caught most of these values; both together caught all of them.
*Why not the others:* A: no system prompt was used in the description runs. B: the runs were at temperature 0; randomness does not fix spelling. C: the good version got all 5 count questions right.

**2. D.** The enums stayed, so `status="canceled"` and `category="health_beauty"` were right, but no description said how to write a month, and the model wrote it the way the question did: "March 2018", "January 2018", "May 2018". The function wants `2018-03`, so every month question failed: 12 of 32 right arguments, 15 of 34 right answers. Worse, the model blamed the person: "Please provide the month in the correct format, such as 'May' or '05'". Formats with an example were the single most valuable part.
*Why not the others:* A: the right-tool count stayed at 29 of 32; the tools were right, the arguments wrong. B: only the argument descriptions were made poor. C: every request was answered; the errors came from the tool.

**3. B.** A name such as `late_delivery_rate`, or a description that says "the share that arrived after the promised date", is enough to find the right tool among seven, so the right-tool count jumped. But the arguments still had no formats or lists, so "March 2018" and "cancelled" kept failing. Choosing the tool and filling it in are two different skills, fed by different parts of the description.
*Why not the others:* A: each of them lifted the right-tool count by 8 or 9 questions. C: the jump shows the model reads them closely. D: the arguments failed across months, dates, statuses and categories.

**4. B.** "Gets order data." and "Gets order information." say the same thing in other words, so the model had no way to know that only one of them has the prices and categories; it chose `get_order` every time, and then wrote "the delivery fee ... is not provided in the response". The good descriptions say what each one returns and when to use the other. Anthropic's essay warns of the same: "Too many tools or overlapping tools can also distract agents".
*Why not the others:* A: `get_order` was the second tool in the list, and in other versions the model chose other positions. C: both tools need the order id, and both got it right. D: the items are in the database; `order_info` returned them when it was called.

**5. A.** The good version's prompt was about three times longer (1,900 against 668 tokens of the first request), and reading 1,232 more tokens takes a few hundred milliseconds on our card. But the poor version made wrong calls, got errors and tried again (23 failed or error calls, against 0), and that cost more than the reading. On a paid API, every token is still billed as input on every request, so the cost is real even when the time is not.
*Why not the others:* B: reading (the prefill) is far faster per token than writing, and the good version was not slower. C: tokens are paid for in time and, on a paid API, in money. D: 1,900 tokens is far below the 40,960-token window.

**6. C.** Each well-described tool adds about 100 tokens or more on every request, so 50 tools made a prompt of 6,236 tokens that took about 2 seconds to read before the first word, and the first request took twice as long (6.51 against 3.34 s). The model was not tricked by `track_parcel` or `seller_late_rate`: the 3 questions lost were handbook questions that it answered from memory. Our distractors were well written; poor ones would hurt more.
*Why not the others:* A: 29 of 32 stayed right. B: tokens and time grew in a straight line. D: 6,236 tokens fit easily on a 32 GB card.

**7. A.** Retrieval happens before the model sees anything, so a missed tool is gone. The handbook tool's description lists ten topics, so its embedding is an average of all of them, while `stars_balance` and `gift_card_balance` sound like the questions; keywords found the handbook every time because the question's words are in its description. Pinning (always offering a few general tools), hybrid retrieval and example questions in the embedded text are the fixes; recall@k, which needs no language model, says whether they work.
*Why not the others:* B: embeddings and keywords each have their failure kinds ('Search by meaning in NumPy'); here keywords won, on other questions meaning wins. C: at k = 5 it was not among the top 5; nothing says it would be 6th. D: the same description worked perfectly when the tool was offered.

**8. B.** With all calls in one answer, the model needs 2 steps (the calls, then the answer); one at a time needs one step per call plus the answer. Each extra step re-reads the conversation with the results so far, so the tokens grew from 4,346 to 6,436 (medians), and the parallel answer was faster on 6 of the 7 independent questions that both ways answered right, by 0.2 to 2.3 s.
*Why not the others:* A: steps and tokens fell. C: the calls are written either way; the saving is the re-reading. D: our loop runs the calls one after another; with slow tools, running them at the same time would save their waiting too.

**9. C.** `days_between` needs the promised and the delivered date, which only `order_status` returns. A model that writes both calls at once must guess those dates. On our 4 dependent questions Qwen3 always waited for the first result, but on one of them it guessed a month for its next call ("2023-10") instead of looking it up; the prompts that say "Never guess a number or a date that a tool can give you" fixed that one.
*Why not the others:* A: a tool can be called any number of times. B: our server accepts several calls in one answer. D: on independent questions parallel calls were faster.

**10. D.** Choosing to call a tool is the model's judgment, and a question it believes it knows ("how long is a warranty?") may get an answer from memory, however good the description. The same three questions were skipped with 15, 30 and 50 tools, and searched in another order of the same seven tools: a borderline choice. 'Workflow or agent?' saw the agent skip the handbook on 6 of 8 handbook questions. Measure it on your question set; where a step must always happen, put it in a workflow or force the call.
*Why not the others:* A: the tool worked every time it was called. B: at temperature 0 the model is repeatable, not lazier; the order of the tools changed the result. C: the good descriptions lifted the right tools from 18 to 28 of 32.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress) next to your quiz-before score.

Next: the [interview questions](#interview-questions).
### Answers: interview questions

Read these only after you have answered out loud. The words in **bold** are the proper technical terms: use them in a real interview. The plain explanation next to each one is for you, so you understand what you are saying.

#### 1. How do you design tool schemas that a model uses correctly?

- **Write for a new colleague who has nothing but the sheet.** The model sees only the **name**, the **description** and the **JSON schema**; OpenAI calls this the "intern test", Anthropic says "describe your tool to a new hire".
- **Five parts, each measured on our server** (Qwen3-8B, 7 Orbit tools, 36 questions): a clear **name** for the tool and its arguments (`late_delivery_rate(month, state)`, not `stats(period, region)`); a **description** with what it does, **when to use it, when not** (naming the other tool), and what it returns; every **parameter** with its meaning, **format and an example** ("as YYYY-MM, such as 2018-03"); an **enum** wherever the values are a fixed list (27 state codes, 8 statuses spelled as in the data); only the arguments it needs, with the **required** list. All poor: 8 of 32 calls with exactly the right arguments and 10 of 34 right answers; all good: 28 of 32 and 31 of 34.
- **What each part did:** names and descriptions decide **tool selection** (alone, 18 → 26 or 27 of 32 right tools); formats and enums decide the **arguments** (without formats, the good version fell to 12 of 32: "March 2018" instead of "2018-03"). Overlapping tools ("Gets order data." / "Gets order information.") sent all item questions to the wrong one.
- **Keep the schema consistent and the results useful:** our own `["string", "null"]` type with an enum that lacked null made the check refuse the model's `null`. Return short, high-signal results and clear errors ('When tools fail'). Combine tools that are always called in sequence; do not ask the model for values your code already knows.
- **Prove it:** a question set with expected tool, arguments and final fact, including questions that need no tool; change one part at a time (an **ablation**); look at the failed calls, they tell you which words to fix.

#### 2. Your agent has fifty tools and starts picking the wrong ones. What do you do?

- **Measure first:** right-tool rate, valid-argument rate and calls without need, by kind of question, and which tools are confused with which. Our 50 well-described tools cost 6,236 prompt tokens per request (1,900 for 7) and about 2 s of reading; the right tools fell only from 32 to 29 of 32, and the misses were searches skipped, not lookalikes chosen. Poor descriptions make the drop steep: with our poor real tools among the same good distractors, the right tools fell from 18 of 32 (7 tools) to 8 of 32 (50 tools), because well-described lookalikes (`seller_late_rate`, `monthly_revenue`) won the questions or the model called nothing.
- **Fix the descriptions of the confused pairs:** say when to use the other tool; merge tools that overlap; **namespace** related tools with a common prefix (`orders_status`, `orders_items`), as both Anthropic and OpenAI suggest.
- **Offer fewer tools per request: tool retrieval.** Rank the tools for each question by **embeddings** or **keywords** (BM25 on the descriptions) and offer the top k. Ours: keywords with k = 5 kept 29 of 32 with 994 tokens instead of 6,236 and half the time. Measure **recall@k** first: embeddings never retrieved the broad handbook tool for handbook questions (narrow `stars_balance` and `gift_card_balance` won), and a tool that is not offered cannot be called. Fixes: **pin** a few general tools, **hybrid** retrieval (embeddings and keywords merged: recall 32 of 32 with k = 5), example questions in the embedded text, or a two-level choice (pick a group, then a tool). Recall is a ceiling, not a guarantee: with the handbook tool offered every time, the model still answered the same three handbook questions from memory (29 or 30 of 32).
- **Platform features do the same:** Anthropic's Tool Search Tool (tools "discoverable on-demand" with `defer_loading`), OpenAI's `tool_search` and namespaces. OpenAI's rule of thumb: "Aim for fewer than 20 functions available at the start of a turn".
- **Or split the work:** a router (or a workflow) that sends a question to a smaller agent with the tools of its area ('Workflow or agent?').

#### 3. When should a model make several tool calls in one answer, and what does it save?

- **Parallel tool calls** are right when the calls are **independent**: two orders' statuses, two states' rates, an order and a rule. They are wrong when a call is **dependent** (its arguments come from another call's result: the dates of an order before counting days), because the model would have to guess.
- **What they save:** steps. Each step is a request that re-reads the whole conversation. Ours: 8 independent questions, all calls in the first answer, 2 steps instead of 3, 4,346 instead of 6,436 tokens (medians), and 0.2 to 2.3 s faster on 6 of 7 questions. The tokens of the calls are the same either way. If the tools are slow (web services), run the calls concurrently with threads or async code and save their waiting too, but send the results back in the order of the calls.
- **What Qwen3 did:** parallel by itself on every independent question, never on our 4 short dependent ones; on long chains ('Knowing when to stop') it did write dependent calls at once with guessed numbers. "Never guess a number or a date that a tool can give you" in the system prompt fixed a guessed month (6 → 9 of 12 right on the dependent questions).
- **When to switch it off:** tools that act and must happen in order (refund, then notify), weak models that guess. OpenAI: `parallel_tool_calls: false` "ensures exactly zero or one tool is called"; on a server without that field, a system prompt such as "one tool call at a time", at the price of a step per call.
- **The public benchmark:** the Berkeley Function Calling Leaderboard has "parallel" and "parallel multiple" categories, scored all or nothing.

#### 4. How do you know whether a tool description is good?

- **A question set** written the way users talk ("March 2018", "cancelled", "Sao Paulo"), each with the expected tool, the exact expected arguments and the fact the final answer must contain; plus questions that need no tool (**relevance detection**: a model that calls something for everything looks perfect otherwise).
- **Three rates:** right tool in the first answer (**tool selection**), right arguments (the **valid-argument rate**: exact values that fit the schema), right final answer (the whole loop, which can recover from an error, though ours rarely did: it often ended on "Let me try a different approach ..." without a call).
- **One change at a time** (an **ablation**), at temperature 0 so runs repeat; then runs with randomness for the variance. Read small differences (1 to 3 of 32) as noise: two lookalike tools are a coin flip that a small prompt change turns over, and even the order of the tools moved 4 of 32 on ours.
- **Read the failed calls.** They say which words were missing: a format ("March 2018"), a value list ("cancelled"), a boundary between two tools.
- **Count the cost too:** prompt tokens per request (our good tools: 1,870 against 638) and time.

#### 5. Enum or free text for an argument: how do you decide?

- **Enum when the values are a fixed, short list** that the data spells its own way: states (`SP`, not "Sao Paulo"), statuses (`canceled`), categories (`watches_gifts`, not "watches"). A wrong value is the most silent mistake ('The schema as context'): no error, zero rows. The enum shows the model every option and lets your code refuse anything else.
- **The cost is tokens on every request:** our list of 71 categories made `category_sales` cost 671 tokens, against 235 for `days_between`. A list of thousands of product ids would be absurd: there, describe the format ("32 characters, 0-9 and a-f") and validate in code, or add a lookup tool that finds the id.
- **Free text with a format and an example** for open values: dates, months, amounts, search words. Without the format, ours wrote "March 1, 2018" and "May 2018" and failed.
- **Both together are safest:** the description explains ("canceled is spelled with one l"), the enum enforces. On ours, either one alone caught most wrong values; together they caught all of them.
- **Keep it consistent:** if an argument may be null or left out, the enum must allow it (ours did not, and the check refused `null`).

---

<!-- nav:start -->
**Previous:** [159 · When tools fail](159-when-tools-fail.md) · **Next:** [161 · Think first or act first?](161-think-first-or-act-first.md) · [Phase 14: From chat to agent](README.md) · [Roadmap](../../ROADMAP.md)

**Next milestone:** *The assistant asks your own model about a delivery.* (The agent asks a model, in 3 iterations)
<!-- nav:end -->
