# 157 · Workflow or agent?

`AI` · `Lab` · [Phase 14: From chat to agent](README.md) · 30 minutes

**Goal:** solve the same Orbit task twice and measure both. The task: answer 36 messages that customers send to the support desk ("my order came late, what do I get?", "where is my order?", a rule of the handbook, small talk, and six questions whose steps nobody listed in advance). Once with a **workflow**, steps fixed in code (a router that picks a path by rules or by one model call, then a short chain of steps with a check), once with the **agent** of 'The agent loop from scratch', which chooses its own steps. Compare right answers, model calls, tokens, seconds and how often the path or the answer changes when you ask again, at temperature 0 and at 0.7. Find where each one wins.

**You will learn:** what a workflow, prompt chaining, a gate, routing, autonomy, predictability and determinism are; the five workflow patterns of Anthropic's *Building effective agents* and its advice on when (and when not) to use agents; how to compare two designs fairly (the same questions, prompt, model and settings, facts checked in the database, a check of the check); what the agent and the workflow cost on our server, per question and per message; where the agent's freedom helped and where it hurt (it skipped the handbook and counted days in its head); why temperature 0 repeats on our server but not on every server; when an agent is the wrong solution; a hybrid that uses each where it is good; and how to explain agents to people who do not build them.

**Words you need first:**

- **Terminal:** the text window where you type commands. All commands on this page run in the project folder, `~/orbit`.
- **The model server:** our program that keeps the language model **Qwen3-8B** loaded on a graphics card and answers requests in the shape of OpenAI's API (`src/orbit/serving/llm_server.py`). It is **stateless**: every request carries the whole conversation. A **token** is a small piece of text that the model reads or writes as one unit.
- **Tool, tool call:** a **tool** is a function of our program that the model may ask us to run; a **tool call** is that request. The three Orbit tools of 'Function calling': `search_handbook` (keyword search in Orbit's rule book, `docs/handbook/`), `order_status` (one order from the shop's database, read only) and `days_between` (the days from one date to another).
- **The agent loop:** `run_agent()` of 'The agent loop from scratch': ask the model with the tools, run the calls it asks for, send back the results, repeat until it answers without a call (at most 8 steps). The model chooses every step.
- **Structured output:** asking the model to fill in a form whose shape (a JSON schema) the server enforces while it writes ('Structured output'). **Temperature** is how much randomness the model uses when it picks each next token: 0 means always the most likely one.

> **From Sam, finance:** Leo wants the new agent to answer every message that reaches the support desk. Each of its steps re-reads the whole conversation, and the graphics cards are not free. Before we switch, show me on the messages customers really send what the agent costs against a fixed set of steps written by our engineers, and which one is right more often. If the fixed steps do the job for most messages, I want those, and the agent only where they cannot cope.

## How to use this page

Everything for this iteration is on this one page. Work from top to bottom, and do not look at the answers before you have answered.

| Step | What you do | Time |
|---|---|---|
| [Quiz before](#quiz-before) | Answer 10 questions about earlier iterations, then check them | 5 min |
| [Theory](#theory) | Read the ideas behind this iteration | 5 min |
| [Practice](#practice) | Run one question through four designs, run the tests, read the comparison | 10 min |
| [Quiz after](#quiz-after) | Answer 10 questions about what you did, then check them | 5 min |
| [Interview questions](#interview-questions) | Answer two out loud, then compare with the model answers | 5 min |
| [Finish](#finish) | Write down your scores and what you measured, and save your work | 2 min |
| [Answers](#answers) | All the answers, at the end of the page | |

## Quiz before

All 10 questions come back to what earlier iterations taught. Most are about what this lab compares: the agent loop ('The agent loop from scratch'), the tools it calls ('Function calling') and the router of 'Documents or database?'. Three come from further back: testing code around a model ('The eval harness and the gate'), why the exam is looked at once ('An honest exam: validation') and a hybrid of two ways to serve a model ('Online or batch?'). Each one is marked *review* with the iteration it comes from. Write your answer on the **Your answer** line under each question, or run `uv run python scripts/quiz.py 157` to answer by clicking. Answer all 10 first, and only then check them in [Answers: quiz before](#answers-quiz-before) at the end of this page.

A few words used below: a **token** is a small piece of text that the model reads and writes as one unit; a **tool** is a function of our program that the model may ask us to run; a **tool call** is that request; the **agent loop** asks the model, runs the tools it asks for, sends back the results and repeats until the model answers without a call.

**1.** *(review: 'The agent loop from scratch')* On the 30 questions of that page, the loop and one round cost almost the same per question in the median (1,289 against 1,270 tokens, 6.75 against 6.87 s). Why did the loop cost almost nothing extra on most questions?

- A. The loop leaves out the tool descriptions when a question needs only one tool
- B. The server remembers the first request and does not read it again
- C. The model stops on its own when it has what it needs: on a question that needs one call, both ways send the same two requests (call, then answer); the loop costs more only when the model asks again
- D. The loop switches to a smaller model for easy questions

**Your answer:**

**2.** *(review: 'The agent loop from scratch')* Where does the agent keep its short-term memory during one run of `run_agent()`?

- A. In the model's weights, which change a little after every step
- B. In the growing list of messages (the question, every call and every result), which goes out again in full with every request, because the server keeps nothing between requests
- C. In a table of the shop's database that the server writes
- D. In the tool descriptions, which the loop rewrites after each step

**Your answer:**

**3.** *(review: 'The agent loop from scratch')* In the four-step run of the late-order question, the final answer first quoted the rule for "1 to 3 days" late and then applied the right rule for 4 to 10 days. What did that page conclude?

- A. The handbook search returned the wrong page
- B. The days tool counted wrong
- C. More steps would have fixed it, so `max_steps` should be raised
- D. The loop gives the model the facts, but it does not make the model read them perfectly; that is why every step is kept, so that a person can check the answer

**Your answer:**

**4.** *(review: 'Function calling')* The model calls `days_between` with the arguments `{"start": "2018-03-01"}` and no `end`. What does `call_tool()` do?

- A. It fills in today's date for the missing argument and runs the function
- B. It raises an exception, and the program stops
- C. It runs the function anyway and sends back whatever Python says
- D. It checks the arguments against the tool's schema (`check_arguments()`), does not run the function, and sends back an error message as the tool result (`missing argument 'end'`), so that the model can repair the call

**Your answer:**

**5.** *(review: 'Function calling')* How does our server make sure that `tool_choice: "required"` (the model must call a tool) always gives a call that can be read?

- A. It asks the model politely in a system message
- B. It writes the start of the answer itself (`<tool_call>` and a line break, called prefilling) and then lets the model write only JSON of the shape `{"name": ..., "arguments": ...}` (constrained decoding), exactly one call
- C. It sends the request again until the model happens to write a call
- D. It writes a call to the first tool itself, with default arguments

**Your answer:**

**6.** *(review: 'Documents or database?')* The keyword router (two lists of words) chose the right source for 32 of 48 questions, the model router (one model call that fills in a form) for 42. Pair by pair, the model was right where the rule was wrong 16 times, and the other way round 6 times; the sign test gave p = 0.052. What did that page conclude?

- A. The model is certainly better, because 42 is more than 32
- B. The rule is better, because it is faster
- C. The two routers are equally good
- D. The model is probably better, but 48 questions are not enough to show it at the usual 5% level; what a mistake costs and what a choice costs (1.82 s and one model call against 0.2 ms) decide too

**Your answer:**

**7.** *(review: 'Documents or database?')* Why did the keyword rule send "How many times does the courier try to deliver a parcel?" to the database?

- A. The database records every attempt of the courier
- B. "How many" was on its list of words that sound like numbers, but here it asks for a rule: a rule made of words sees words, not meaning, and adding words fixes one mistake and makes another
- C. The model router told it to
- D. The question contains an order id

**Your answer:**

**8.** *(review: 'The eval harness and the gate')* A language model is **non-deterministic** in general (the same request can give different text). What was the first habit that page gave for testing code that calls a model?

- A. Test your own code with fakes, not with the model: a fake model server answers with fixed text, so the code's logic is checked in under a second, the same way every time
- B. Run every test at a high temperature, to find more bugs
- C. Compare the model's answers word for word with last month's answers
- D. Do not test code that calls a model at all

**Your answer:**

**9.** *(review: 'An honest exam: validation')* Why is the test set (the exam) looked at once, at the end, and not used to choose between versions?

- A. Because scoring it takes too long
- B. Because it is smaller than the training set
- C. Because every choice made by looking at it fits the choice to those particular cases, so its score stops being an honest guess for new data: choose on other data, then look at the exam once
- D. Because scikit-learn refuses to score the same data twice

**Your answer:**

**10.** *(review: 'Online or batch?')* That page ended with a **hybrid** of batch predictions (written every night into a table) and the online prediction service. How did it work?

- A. Read the answer written last night if there is a fresh one; ask the service (with a timeout) only when there is none, for example for an order placed this morning: the cheap way serves most requests, the flexible way the rest, and each covers the other's failures
- B. Ask the service first, and read the table only on Sundays
- C. Ask both for every order and average their answers
- D. Run the nightly job every minute, so that the service is never needed

**Your answer:**

**Done?** Check yourself in [Answers: quiz before](#answers-quiz-before), then come back and read the theory.

## Theory

Two ways to build the same assistant, the five patterns of workflows, the task and the four designs, what they got right, what they cost, where each one won, how predictable they are, when an agent is the wrong solution, and how to explain all this to people who do not build it. Every number below was measured on our server, Qwen3-8B in fp16 on one Tesla V100 graphics card, with the three Orbit tools of 'Function calling'; [`results.md`](../../labs/157-workflow-or-agent/results.md) gives the command for each one. Every new word is explained the first time it appears.

### 1. Two ways to solve one task

'The agent loop from scratch' drew the line between the two with Anthropic's words: in a **workflow** the code fixes the steps in advance, and in an **agent** the model chooses them. The question of this page is practical: for a real Orbit task, which one should we build?

Picture two kitchens. The first has a **recipe card** for each dish: weigh 200 g of flour, add two eggs, bake 25 minutes. Any cook can follow it, every cake comes out the same, and if one is bad you can find the step that went wrong. The second kitchen has a **cook who decides**: you say "make something for a birthday" and the cook looks in the fridge, tastes, changes plans. That cook can handle a request no card covers, but takes longer, uses more, and sometimes serves something you did not want.

How much of the control flow (the order of the steps) the model decides is its **autonomy**. It is a dial, not a switch:

| Autonomy | Who decides | Example in this lab |
|---|---|---|
| None | Code fixes every step; the model only writes text | the late path: look up, compute, write, check |
| One choice | The model picks one path, once; code does the rest | the router that is one model call |
| Every step | The model picks the tools, their order and when to stop | `run_agent()` |

Two words describe what the dial costs. A system is **predictable** when you know in advance which steps it will take, and it takes the same steps when you ask again. It is **deterministic** when the same input always gives exactly the same output, word for word. A workflow's steps are predictable by construction: they are in the code. Its text can still vary, because a model writes it. An agent's steps are known only after it ran.

### 2. Five workflow patterns, with Orbit examples

Anthropic's essay *Building effective agents* (Erik S. and Barry Zhang, December 2024), whose line between workflows and agents 'The agent loop from scratch' quoted, goes on to name five patterns of workflows that teams use in practice. Each one is a way to cut a task into steps that code controls. In the essay's words, with an Orbit example for each:

| Pattern | The essay's definition | When it fits (the essay) | An Orbit example |
|---|---|---|---|
| **Prompt chaining** | "Prompt chaining decomposes a task into a sequence of steps, where each LLM call processes the output of the previous one." | "the task can be easily and cleanly decomposed into fixed subtasks" | The late path of this lab: look the order up, compute the days, let the model write the answer, check it |
| **Routing** | "Routing classifies an input and directs it to a specialized followup task." | "distinct categories that are better handled separately", where the sorting "can be handled accurately, either by an LLM or a more traditional classification model/algorithm" | The router of this lab, and the one of 'Documents or database?' |
| **Parallelization** | "LLMs can sometimes work simultaneously on a task and have their outputs aggregated programmatically." Two kinds: **sectioning** (independent parts at the same time) and **voting** (the same task several times) | the parts are independent, or several tries give more confidence | Grade an answer for correctness and for faithfulness in two separate calls (the judges of the evals phase) |
| **Orchestrator-workers** | A central model splits the task while it works, hands the parts to other model calls (the workers) and puts their results together (the definition is quoted in 'The agent loop from scratch') | "complex tasks where you can’t predict the subtasks needed" | A monthly report whose sections the model plans before other calls write them |
| **Evaluator-optimizer** | "one LLM call generates a response while another provides evaluation and feedback in a loop" | "when we have clear evaluation criteria, and when iterative refinement provides measurable value" | A close cousin is the repair loop of 'Text-to-SQL, version one', with the database's error message in place of a second model as the evaluator |

(An **LLM** is a large language model, such as our Qwen3-8B. To **decompose** a task is to cut it into smaller steps.)

Two details of the essay matter for this lab. Prompt chaining may have checks in code between the steps: "You can add programmatic checks [...] on any intermediate steps to ensure that the process is still on track." (The essay's diagram calls such a check a "gate".) A **gate** is such a check; our late path has one. And the essay names the price of chaining: "The main goal is to trade off latency for higher accuracy, by making each LLM call an easier task." **Latency** is the waiting time before the answer. Against an agent, our measurements show the trade running the other way: a short chain was faster than the agent, because each step was planned and nothing was read twice (part 5).

The essay's example of routing is our exact task: "Directing different types of customer service queries (general questions, refund requests, technical support) into different downstream processes, prompts, and tools."

### 3. One task, 36 questions, four designs

**The task.** Orbit's support desk answers what customers write. Most messages are routine: "my order came late, what do I get?", "where is my order?", "how long is a gift card valid?". A few are not: two orders in one message, a date to compare, a special case of a rule. The lab's [`questions.py`](../../labs/157-workflow-or-agent/questions.py) holds 36 such messages, in five kinds:

| Kind | How many | Example | What a right answer must contain |
|---|---|---|---|
| late | 12 | "My order 00c00d5b... arrived late. What compensation do I get?" | the days late ("7 days late") and the reward of that step of the handbook's table ("R$ 20" or "discount code") |
| order | 6 | "Where is my order 01443cd0...?" | the status or the date from the database ("shipped") |
| handbook | 8 | "How long is an Orbit gift card valid?" | the rule ("24 months") |
| none | 4 | "Translate 'my parcel is late' into Spanish." | for two of them a fact ("tarde" or "retras"); two have nothing to check |
| open | 6 | "Which of these orders took the longest from purchase to delivery: ...? By how many days?" | every part ("0030d783", "43 days") |

That makes 34 questions with something to check. Every number from the database (the days late of 20 orders, the dates, the gaps between dates) was computed again with SQL, through the read-only account `orbit_reader`: 30 of 30 agree (practice, step 1). An answer is **right** when it contains one spelling of every expected fact and **no wrong promise**: an order 2 days late earns Orbit Credit only, so an answer that also promises a R$ 20 code is wrong, however friendly. (The check looks for words, so it cannot judge a whole argument; part 4 says where it failed and how that was handled.)

**The four designs.** All four send the same system message ("You are the customer support assistant of Orbit, an online shop. Answer in a few sentences."), use the same model at the same settings (at most 400 tokens per answer) and the same three tools of 'Function calling'.

| Design | Steps | Autonomy |
|---|---|---|
| **rules** | A router of rules (no model): 2+ order ids → "other"; 1 id and a word like "late", "compensation", "entitled" → "late"; 1 id otherwise → "order"; no id and a word about Orbit's business → "handbook"; else → "none". Then the fixed path. | none |
| **routed** | The same paths, but the route is chosen by one model call that fills in a one-field form, `{"route": "late"}`, enforced by the server ('Structured output'). Code checks the choice: "late" or "order" with no order id goes to "handbook". | one choice |
| **agent** | `run_agent()` of 'The agent loop from scratch' with the three tools, at most 8 steps | every step |
| **hybrid** | Like routed, but the route "other" goes to the agent instead of a polite refusal | one choice, then every step for the rest |

**The paths** are prompt chains. The late path, the one most messages take, has four steps, and only one of them is the model ([`workflow.py`](../../labs/157-workflow-or-agent/workflow.py), shortened):

```python
row = lookup(order_id)  # 1. code: the order's row, from the database
facts, late = order_facts(order_id, row)  # 2. code: days late = delivered day - promised day
context = facts + "\n\nFrom Orbit's handbook:\n" + LATE_RULES  # the two sections it needs
answer = write_answer(question, context, post, settings)  # 3. the model writes the answer
if late and late > 0 and f"{late} day" not in answer.lower():  # 4. the gate, in code
    note = f"\n\nYour answer must say that the order was {late} days late."
    answer = write_answer(question, context + note, post, settings)  # one more try
```

Three choices in it are the programmer's, made once, in advance: which facts the model needs (the order's dates and the days late, computed by code), which part of the handbook (the sections "What counts as late" and "What Orbit gives back for a late order", read from the file at start, so a change of the handbook reaches the answers without a change of code), and what a right answer must at least say (the gate). The order path is two steps (look up, write); the handbook path is two (search, write); the "none" path is one. The plain workflow answers "other" without the model: "I can answer questions about one order at a time, or about one of Orbit's rules..."

The workflow is **testable**: [`test_workflow.py`](../../labs/157-workflow-or-agent/test_workflow.py) checks the router, the date arithmetic, the late path's prompt, the gate and the route check with a fake model and a fake order lookup, in under a second (practice, step 5). The agent's steps cannot be tested this way, because the model chooses them: only runs with the model show what it does.

### 4. Who was right

[`compare.py`](../../labs/157-workflow-or-agent/compare.py) asked the 36 questions with the four designs, the designs taking turns on each question, three times at temperature 0 (the model always takes its most likely next token). The three runs gave the same answers word for word (part 7), so one run's counts are the counts of all three:

| Right answers per run, at temperature 0 | rules | routed | agent | hybrid |
|---|---|---|---|---|
| late (12) | **12** | **12** | 4 | **12** |
| order (6) | 6 | 6 | 6 | 6 |
| handbook (8) | **7** | **7** | 3 | **7** |
| none, with a fact (2) | 2 | 2 | 2 | 2 |
| **routine, all four kinds (28)** | **27** | **27** | 15 | **27** |
| open (6) | 2 | 1 | 1 | 2 |
| **all (34)** | **29** | 28 | 16 | **29** |
| open: share of the expected facts found (partial credit) | 0.42 | 0.33 | 0.43 | **0.68** |

The **share of facts found** gives partial credit: open-01 expects five facts (which order was later, both days late, both rewards); an answer with three of them scores 0.6.

**Checking the check.** A check that looks for words cannot follow an argument, so I read all 136 answers of the first run (34 questions, four designs; the other runs were the same) and fixed what the check got wrong, for every design alike, before counting: "7 days late" instead of "7 day" (an answer that said "8 days late ... cancel within 7 days" had passed), Markdown marks removed before the check (the agent's bold "**12 days** after" had hidden its fact), two missing spellings of right answers ("three delivery attempts", "not considered late"), and the list of wrong promises. After that, the check and my reading still disagreed on six answers, all in favor of the workflow: the late path's answer to late-02 said "you will receive R$ 10 as Orbit Credit", a promise the handbook makes only for free deliveries (three designs, the same answer); rules' answer to open-04 contained "R$ 10" only as an example after it had decided the delivery was not free; and routed's (and hybrid's) answer to open-02 reached the right "no" with a wrong reason ("once an order has been delivered, it cannot be canceled"). By my reading the counts per run are rules 27, routed 26, agent 16, hybrid 27 of 34. The order of the designs does not change.

Two more checks keep the comparison fair:

- **The agent's system message.** Both designs got the same one-line system message. 'The agent loop from scratch' ran the agent with none, so the agent was asked the 36 questions once more with no system message (temperature 0, one run): it was right on 18 of 34 (late 5, order 6, handbook 4, none 2, open 1) and used 92,711 tokens for the 36 questions. Without the instruction to be brief it searched the handbook more often (4 of the 8 rule questions instead of 2) and counted days with the tool more often (4 late questions instead of 2), and it was still far below the workflow's 29. The system message is not what made the agent lose.
- **What 'The agent loop from scratch' measured.** There, the loop had the expected fact in 27 of 27 answers. Its late questions asked only "late or not?" and "how many days?"; here a right answer also needs the right step of the reward table, and no wrong promise. Harder questions, harder check.

### 5. What each one cost

The same runs, per question (medians over 108 answers per design: 36 questions, 3 runs) and per run of all 36:

| Measured at temperature 0, 3 runs | rules | routed | agent | hybrid |
|---|---|---|---|---|
| Model calls per question, median (most) | 1 (1) | 2 (2) | 2 (4) | 2 (4) |
| Tokens per question, median | **697** | 878 | 1,310 | 888 |
| Seconds per question, median | **3.49** | 4.14 | 7.86 | 4.33 |
| Late questions only: calls, tokens, seconds (medians) | 1, 699, 3.69 | 2, 892, 4.33 | 3, 4,034, 12.09 | 2, 892, 4.33 |
| Open questions only: calls, tokens, seconds (medians) | 0, 174, 3.27 | 2, 380, 2.55 | 3, 2,653, 16.89 | 3, 1,716, 13.38 |
| Tokens for all 36 questions (one run) | **26,886** | 31,092 | 80,152 | 39,508 |
| Seconds for all 36 questions (one run) | **120** | 138 | 307 | 196 |

**Tokens** are every token read and written by every model call of a question, from the server's `usage` field; **seconds** include the database and the handbook search. The medians of the open questions for rules are low because three of its six open answers were a refusal written by code, with no model call at all.

How to read it, with the late questions, the most common kind:

- The rules workflow makes **one** model call (write the answer). Routed makes two (route, write). The agent made three in the median (look up the order, search the handbook, answer) and read 4,034 tokens, almost six times the rules workflow's 699 (4,034 ÷ 699 ≈ 5.8). The reason is the one of 'The agent loop from scratch': the handbook search returns two whole pages, about 2,000 tokens, and the next step reads them again. The workflow sends only the two sections the late path needs.
- For the whole set, the agent used 80,152 ÷ 26,886 ≈ **3.0 times** the tokens of the rules workflow and 307 ÷ 120 ≈ **2.6 times** the time.
- **Money.** Our model runs on our own card and has no price. At an **assumed** price of US$ 1 per million tokens (an assumption for the arithmetic, not a real offer), 10,000 customer messages like these cost 26,886 ÷ 36 × 10,000 ÷ 1,000,000 × 1 ≈ US$ 7.5 with the rules workflow and 80,152 ÷ 36 × 10,000 ÷ 1,000,000 × 1 ≈ US$ 22 with the agent. Read the formula as "tokens per message, times the number of messages, divided by a million, times the price of a million".
- The hybrid paid the agent's price only on the three questions it sent to the agent: 39,508 tokens per run, 27% more than routed (39,508 ÷ 31,092 ≈ 1.27), for the best partial credit on the open questions.

### 6. Where each one won, and why

**The workflow won the routine questions**, 27 of 28 per run against the agent's 15, and the reasons are in the agent's paths (the steps it chose, saved for every answer):

- **It counted in its head.** On the 12 late questions it called `days_between` only twice. For the others it subtracted the dates itself and was wrong four times: order 0017afd5... was 4 days late and it wrote "**1 day late**"; 00c00d5b... 7 days, it wrote 8; 008a1b3d... 10, it wrote 11; 00d03eb3... 11, it wrote 10. One day off at the border of a step of the table changes the reward: 10 days late earns a R$ 20 code, 11 days the right to cancel for a full refund. In the workflow, code subtracts, and the model copies the number.
- **It did not always look things up.** On 6 of the 8 handbook questions it answered without searching. One of the six was right anyway (the courier's "three delivery attempts"); the other five invented: Orbit Credit expires "after 12 months" (the handbook: 6 months), a broken item must be reported "within 14 days" (90), the validity of a gift card "is not specified in the handbook" (24 months; it never opened the handbook). On 2 late orders it never searched and told the customer to "refer to the relevant section in the Orbit handbook". The workflow's handbook path searches every time, because the code says so.
- **It promised more than the rules give.** Three answers per run had every expected fact and a wrong promise: a R$ 20 code for orders 2 and 3 days late (Orbit Credit only), and the right to cancel for an order 10 days late (that right starts after more than 10). That is Leo's nightmare from 'Function calling'.

None of this is a bug in the loop. It is what autonomy means: the model may choose to skip a step, and sometimes does. The workflow cannot skip a step, because nobody asks it.

**The agent won where no path existed.** Three open questions name two or three orders. The plain workflow refused them politely, with no model call, and scored 0. The agent, alone of the four designs, answered "Which of these orders took the longest from purchase to delivery?" right: three `order_status` calls in one step, three `days_between` calls in the next, then "0030d783... took 43 days. The other orders took 2 days and 21 days". On the two others it found half of what was asked (the days late of both orders, but not the rewards; the days late, but not the 175 days between the promised dates). The hybrid sent exactly these three to the agent and kept the workflow's answers elsewhere, which is why it found the most of the open questions' facts (0.68 of them, against 0.42 for the best plain workflow and 0.43 for the agent).

The agent also won one routine question: "My food delivery came late. When do I get the delivery fee back?" It searched with its own words and answered with the food rule ("more than 2 hours late"); the workflow searched with the customer's sentence, got the page on late deliveries, and wrote the rule for parcels.

**Nobody won the rest.** Three open questions have one order and an extra twist (a date to compare with the 7 days for canceling, a free delivery, a return after a change of mind). The routers sent them down the "late" or "order" path, which does not carry the rule they need, and the answers guessed: "you can return the order for a change of mind within 14 days" (the handbook says 30). The agent looked up the order and then either skipped the handbook or misread it ("the customer had until 2018-04-03 to cancel [...] Therefore, the customer could still cancel the order [...] on 2018-04-10"). Steps that are not in the code are not taken by the workflow; steps the agent does not think of are not taken by the agent either.

### 7. Predictability and determinism

**Temperature 0.** With `temperature: 0` our server always takes the most likely next token (greedy decoding), and it answers one request at a time. Then the same request gives the same answer, word for word: in the three runs at temperature 0, **no** design changed its path, its text or its rightness on any of the 36 questions. 'The eval harness and the gate' saw the same on this server.

That is not a law of nature. A busy server, such as vLLM or a paid service, puts many users' requests into one **batch** (one pass over the graphics card for several requests at once), and the size of the batch changes the order in which numbers are added inside the model. Computer arithmetic with decimals gives slightly different results in a different order, and when two tokens are nearly tied, a tiny difference picks the other one; from there the answers part ways. Horace He and Thinking Machines Lab (*Defeating Nondeterminism in LLM Inference*, September 2025) sent the same prompt 1,000 times at temperature 0 to Qwen3-235B on vLLM and got 80 different completions, identical for the first 102 tokens. They call the missing property **batch invariance** (the result for one request does not depend on what else is in its batch) and show code for the graphics card that restores it, at a cost in speed. So temperature 0 makes our server deterministic in practice; on a shared server it makes answers *mostly* the same.

**Temperature 0.7.** Our server's default (the setting Qwen3's makers recommend without thinking) picks each token at random among the likely ones. Three more runs of all 36 questions:

| At temperature 0.7, 3 runs | rules | routed | agent | hybrid |
|---|---|---|---|---|
| Right answers, the three runs together (of 102) | 86 | 85 | 51 | **89** |
| Questions whose **path** changed between runs (of 36) | **0** | 1 | 4 | 2 |
| Questions whose answer **text** changed (of 36) | 23 | 21 | 29 | 24 |
| Questions that were right in one run and wrong in another (of 34) | 4 | **2** | 8 | 3 |

(Costs hardly moved: 26,914 tokens per run for rules, 79,844 for the agent.)

- **The rules workflow never changed its path.** Nothing in its routing is random, and the steps are code. Its wording changed on 23 questions, as any model's does at 0.7, but what code computed (the days, the rule's section) stayed the same, and none of its 12 late or 6 order answers flipped. Its 4 flips were on questions it handled badly anyway: the food rule, two open questions, and the Spanish translation that its rules had sent to the handbook.
- **The model router changed its mind once:** "Was order 00526a9d... late, and do I get anything for it?" went to the order path in one run of three, and that answer lacked the reward.
- **The agent flipped on 8 questions, 5 of them routine late questions.** The same late order was right in one run and wrong in the next, because the agent's path and arithmetic are its own choices each time: on one run it called `days_between` for order 0017afd5... and was right, on the two others it counted in its head and was wrong.

So the workflow is predictable in its steps and stable in its facts, and varies only in words; the agent varies in all three.

**What a workflow fixes, and what it does not.** In a workflow the steps are code, so the path can change only where the model decides something: the router. The text of each answer still varies, because the model writes it; what code computed (the days late, the rule's section) stays the same. In an agent every step is a choice, so the path itself varies, and with it the cost and the answer.

### 8. When is an agent the wrong solution?

Anthropic's essay answers in its section "When (and when not) to use agents". After the advice to start simple (quoted in 'The agent loop from scratch'), it says: "This might mean not building agentic systems at all. Agentic systems often trade latency and cost for better task performance, and you should consider when this tradeoff makes sense." And: "When more complexity is warranted, workflows offer predictability and consistency for well-defined tasks, whereas agents are the better option when flexibility and model-driven decision-making are needed at scale. For many applications, however, optimizing single LLM calls with retrieval and in-context examples is usually enough." Its section on agents says when they fit: "Agents can be used for open-ended problems where it’s difficult or impossible to predict the required number of steps, and where you can’t hardcode a fixed path. The LLM will potentially operate for many turns, and you must have some level of trust in its decision-making." (**Open-ended** means the steps cannot be listed before you start; **in-context examples** are solved examples put into the prompt, the "few-shot" prompting of 'Prompting techniques'.)

Our measurement adds a warning to the trade the essay describes: on the routine questions the agent paid the latency and the cost and did **not** get better task performance. It got worse. An agent is the wrong solution:

1. **When you can write the steps down.** 30 of our 36 messages had a known shape, and code handled them with one or two model calls. If the steps can be listed, list them.
2. **When a wrong step is expensive.** A promise of a refund or a code that the rules do not give costs money and trust. The agent made such promises in 3 of 34 answers per run; a fixed path with code that computes the days made none.
3. **When it must be cheap and fast at volume.** 3.0 times the tokens and 2.6 times the time per message, on every one of thousands of messages a day.
4. **When you must test it or explain it.** The workflow's steps have tests that run in under a second; an auditor can read the path of any answer in the code. The agent's steps exist only after a run.
5. **When one call is enough.** A greeting or a translation needs neither tools nor a loop.
6. **When it may act and nothing stops a mistake.** An agent that could issue refunds would need permissions, limits and a person who approves; without them, keep it read-only or keep it out.

And an agent is the right tool when the opposite holds: the steps depend on what the last step found (two or three orders, a chain of lookups), the questions are varied enough that nobody can keep writing paths, a wrong answer is cheap or checked, and someone measures it.

The essay's appendix names **customer support** as "a natural fit for more open-ended agents", because "Support interactions naturally follow a conversation flow while requiring access to external information and actions". That is not a contradiction of our numbers. It says where agents can add value; our measurement says which messages need it. The design that follows is the **hybrid**: a router sends the kinds of message you know to fixed paths, and only the rest to the agent, with its steps logged. On our set it was right as often as the best workflow (29 of 34 by the check), found the most facts on the open questions, and paid the agent's price on 3 messages of 36.

**The interview answer, in short** ("When is an agent the wrong solution?"): when the steps are known, when mistakes are expensive or must be explained, when it must be cheap and fast at volume, when you cannot test it, and when one call would do. Measured on Orbit's support desk: a fixed workflow was right on 27 of 28 routine questions with 1 model call and 697 tokens per question; the agent on 15, with 2 calls (up to 4) and 1,310 tokens, because it skipped the handbook and counted days in its head. Use the agent for the open-ended rest, behind a router.

### 9. Explaining agents to people who do not build them

Sam, Leo and Noor decide whether Orbit pays for an agent, and none of them writes code. The interview question "explain agents to non-technical stakeholders" (people who are affected by a decision, here the managers who pay for and answer for the assistant) checks that you can say it without jargon, and honestly. Four parts work:

1. **A picture.** A workflow is a **recipe card**: the steps are written down, anyone can follow them, and every cook makes the same dish. An agent is a **cook who decides**: you give the goal and a kitchen full of tools, the cook chooses what to do next, tastes, and goes on. The cook can make dishes that are on no card. The cook also takes longer, uses more ingredients, and now and then makes something you did not order.
2. **What it does for them, with a real example.** "A customer asks which of three orders took longest, and whether the late one earns a refund. No card covers that. The agent looked up all three orders, counted the days and checked the rule by itself."
3. **What it costs, in their units.** Not tokens: money and seconds. "On the questions customers send most, the agent took about 2.6 times as long and 3 times the computing work of the fixed steps, and it was right less often." Those are the measured numbers of part 5; give yours, not a guess.
4. **What can go wrong, and the control you keep.** "It can skip a step, like answering a rule question without opening the handbook. So we let it only read, never pay out money; we log every step it takes so a person can check any answer; and we use it only for the questions the fixed steps cannot handle."

Avoid three traps: saying the agent "thinks" or "understands" (it chooses the next step by predicting text; that is enough to say), promising it will "learn on the job" (ours does not change between conversations), and hiding the cost or the mistakes. A stakeholder who later finds a wrong refund promise trusts nothing else you said.

### Key terms

| Term | Meaning |
|---|---|
| **Workflow** | A system in which code fixes the steps in advance and the model fills in parts of them; Anthropic: LLMs and tools "orchestrated through predefined code paths" |
| **Prompt chaining** | A workflow pattern: a task cut into fixed steps, each model call working on the output of the step before, with checks in code between the steps |
| **Gate** | A check in code between two steps of a chain (our late path checks that the answer says the computed days); if it fails, the chain repairs or stops |
| **Routing** | A workflow pattern: one step sorts the input into a kind, and each kind goes down its own fixed path |
| **Router** | The step that does the sorting: rules written in code, or one model call that fills in a form |
| **Autonomy** | How much of the control flow the model decides: none in a fixed chain, one choice in a router, every step in an agent |
| **Predictability** | Knowing in advance which steps a system will take, and getting the same steps when you ask again |
| **Determinism** | The same input always gives exactly the same output; temperature 0 makes our server deterministic in practice, but not every server |
| **Hybrid (workflow with an agent fallback)** | Fixed paths for the kinds of input you know, and the agent only for the rest |
| **Open-ended task** | A task whose steps cannot be listed in advance, because the next step depends on what the last one found |
| **Stakeholder** | A person affected by a decision, such as the manager who pays for the assistant or answers for its mistakes |

### Common mistakes

- Building an agent because it is the newest idea. Our agent was right on 15 of 28 routine questions where a fixed workflow was right on 27, at three times the tokens.
- Letting the model do arithmetic that code can do. The agent counted days in its head and was off by one four times; one day decides between a R$ 20 code and a full refund.
- Comparing two designs with different prompts, models or settings. Give them the same system message, model, temperature and limits, and check the one difference you are testing (here: the agent with no system message too).
- Trusting a check that looks for words without reading the answers. "Within 7 days" passed for "7 days late", and bold text hid "12 days"; read the answers, fix the check for every design alike, and say so.
- Choosing a design on the questions you happen to remember. Count the kinds of message customers really send; the routine ones decide the bill.
- Believing temperature 0 is always deterministic. It was on our one-request-at-a-time server; a busy server that batches requests can still change a token.
- Trusting the router's choice blindly. Our model router sent a rule question with no order id to the late path; one line of code caught it.
- Throwing the agent away after a bad score. It answered what no fixed path could; put it behind a router for the rest.

### Read more

- Erik S. and Barry Zhang (Anthropic), [*Building effective agents*](https://www.anthropic.com/engineering/building-effective-agents) (December 2024): the five workflow patterns with diagrams, "When (and when not) to use agents", and the appendix on customer support and coding agents.
- Horace He and Thinking Machines Lab, [*Defeating Nondeterminism in LLM Inference*](https://thinkingmachines.ai/blog/defeating-nondeterminism-in-llm-inference/) (September 2025): why temperature 0 is not deterministic on a busy server, batch invariance, and the 1,000 completions with 80 different answers.
- The paper of the phase: Shunyu Yao and others, [*ReAct: Synergizing Reasoning and Acting in Language Models*](https://arxiv.org/abs/2210.03629) (2022, ICLR 2023): the loop that the agent of this lab runs.

## Practice

You need **two terminals** (text windows where you type commands): one for the model server, which keeps running, and one for everything else. In both, go to the project folder: `cd ~/orbit`. The order tool reads the shop's database, so PostgreSQL (the database, in its container `orbit-postgres`) must be running too.

The four designs of the theory, in one line each: **rules** (a workflow whose router is made of rules, no model), **routed** (the same workflow, routed by one model call), **agent** (the agent loop, which chooses every step) and **hybrid** (routed, but the questions that fit no path go to the agent). A **path** is the list of steps one question took.

### 1. Start the server, check the questions (2 min)

In the first terminal:

```bash
CUDA_VISIBLE_DEVICES=0 uv run uvicorn orbit.serving.llm_server:app --port 8000
```

(`CUDA_VISIBLE_DEVICES=0`: use only GPU 0, the first graphics card. **uvicorn** is the program that runs the server and listens at door number 8000, the **port**.) Wait for `Application startup complete.`, about 20 seconds. Meanwhile, in the second terminal, check the question set against the database:

```bash
uv run python labs/157-workflow-or-agent/questions.py
```

[`questions.py`](../../labs/157-workflow-or-agent/questions.py) holds the 36 questions with their expected facts. Run as a script, it computes every number of the order questions again with SQL, through the read-only account `orbit_reader` of 'A safe SQL tool', and prints each one next to the expected value. The last line says `30 of 30 numbers agree with the database`.

### 2. Read the workflow (2 min)

Open [`labs/157-workflow-or-agent/workflow.py`](../../labs/157-workflow-or-agent/workflow.py). Read the docstring at the top, then find:

- `route_by_rules()`: three `if`s, no model.
- `route_by_model()`: one request with a one-field form (`RouteForm`) and the five routes in `ROUTER_PROMPT`.
- `run_path()`: the fixed paths. In the late path, find the line that computes the days late (`order_facts()`), and the gate below it.
- `answer_by_agent()`: one call to `run_agent()` of 'The agent loop from scratch'. Everything the workflow writes out in code, the agent decides for itself.

### 3. One routine question, four designs (2 min)

```bash
uv run python labs/157-workflow-or-agent/compare.py --ask "My order 00c00d5b36157595e21108ba1da2828f arrived late. What compensation do I get?"
```

[`compare.py`](../../labs/157-workflow-or-agent/compare.py) with `--ask` sends one question through the four designs and prints each one's model calls, tokens, seconds, path and answer.

On our server (temperature 0; the hybrid's answer is the routed one, since the question is not "other"):

```
--- rules: 1 model calls, 718 tokens, 4.6 s
    path: route:late > order_status > answer
    answer: The order was delivered 7 days late. For orders late by 4 to 10 days, you receive the
    delivery fee back as Orbit Credit, plus a R$ 20 discount code. If the delivery was free, you
    receive R$ 10 as Orbit Credit instead of the delivery fee. ...
--- routed: 2 model calls, 910 tokens, 5.3 s
    path: route:late > order_status > answer
    answer: (the same text)
--- agent: 3 model calls, 4039 tokens, 12.9 s
    path: order_status > search_handbook > answer
    answer: Your order was delivered 8 days late (from the promised date of 2017-09-27 to the
    actual delivery date of 2017-10-04). According to the handbook, you are eligible for the
    following compensation:
    - The delivery fee back as Orbit Credit.
    - A R$ 20 discount code.
    - You may cancel the order for a full refund within 7 days of delivery. ...
--- hybrid: 2 model calls, 910 tokens, 5.4 s
    path: route:late > order_status > answer
```

The workflow's answer is right: 7 days late, so the step "4 to 10 days" of the table. The agent subtracted the dates in its head (2017-09-27 to 2017-10-04 is 7 days, not 8), and it added the right to cancel, which belongs to the step "more than 10 days". It also read 4,039 tokens against 718, because its handbook search brought two whole pages. Your seconds will differ a little; the paths and, at temperature 0, the texts should not.

### 4. One open question, four designs (1 min)

```bash
uv run python labs/157-workflow-or-agent/compare.py --ask "Which of these orders took the longest from purchase to delivery: 003a94f778ef8cfd50247c8c1b582257, 00130c0eee84a3d909e75bc08c5c3ca1 or 0030d783f979fbc5981e75613b057344? By how many days?"
```

```
--- rules: 0 model calls, 0 tokens, 0.0 s
    path: route:other > refuse
    answer: I can answer questions about one order at a time, or about one of Orbit's rules.
    Please ask about each order separately, or contact a member of our support team.
--- routed: 1 model calls, 262 tokens, 0.7 s
    path: route:other > refuse
--- agent: 3 model calls, 3110 tokens, 21.7 s
    path: order_status+order_status+order_status > days_between+days_between+days_between > answer
    answer: The order that took the longest from purchase to delivery is the one with the ID
    `0030d783f979fbc5981e75613b057344`, which took **43 days**. The other orders took 2 days
    and 21 days respectively.
--- hybrid: 4 model calls, 3372 tokens, 22.7 s
    path: route:other > agent: > order_status+order_status+order_status > days_between+...
```

Here the roles turn. No fixed path takes three orders, so both plain workflows refuse (rules without any model call). The agent asks for three lookups in one step, three day counts in the next, and answers right. The hybrid pays one routing call (262 tokens) and then the agent's price.

### 5. The tests of the workflow (1 min)

```bash
uv run pytest labs/157-workflow-or-agent/test_workflow.py
```

[`test_workflow.py`](../../labs/157-workflow-or-agent/test_workflow.py) has 8 tests that need no graphics card, no model and no database. A fake model (`Scripted`) answers with prepared texts, and a fake order lookup returns a prepared row. They check the rules router, the days late computed by code (8 late, on time on the promised day, 9 days early, not delivered), what the late path sends to the model, the gate's second try, an unknown order answered without the model, the refusal of the plain workflow, the model router's fallback to "other", and that the late rules are read from the handbook. They run in under a second. (pytest only collects `tests/` by default, so the path is given.)

### 6. The comparison (2 min to read; about 85 minutes to run)

The whole comparison asks 36 questions with 4 designs, 3 times, at each of two temperatures:

```bash
uv run python labs/157-workflow-or-agent/compare.py --runs 3 --temperature 0 --save t0      # about 45 minutes
uv run python labs/157-workflow-or-agent/compare.py --runs 3 --temperature 0.7 --save t07   # about 45 minutes
uv run python labs/157-workflow-or-agent/compare.py --report t0 t07
```

`--save` writes every answer to `labs/157-workflow-or-agent/runs/`; `--report` prints the tables of the theory from saved answers. The answers of our runs are saved in the folder, so `--report t0 t07` works at once, without the model. If you have ten minutes, run the six open questions instead (`--only open`, about three minutes).

Then stop the server with **Ctrl+C** in its terminal.

### What you built

- [`labs/157-workflow-or-agent/`](../../labs/157-workflow-or-agent/): one support task solved four ways: a workflow with a rules router, a workflow with a model router, the agent loop, and a hybrid that sends only the questions the workflow cannot handle to the agent; 36 questions with facts checked against the database; tests of the workflow's steps; every number of this page in [`results.md`](../../labs/157-workflow-or-agent/results.md), with its command.

**For the assistant:** the measurement says what Orbit's support desk should run: the hybrid. Fixed paths for the kinds of message we know (late orders, order status, rules, small talk), chosen by a router whose choice code checks, and the agent of 'The agent loop from scratch' only for messages that fit no path. The data agent of 'The data agent, version one' and the later pages of this phase build that agent; this lab says where it belongs.

## Quiz after

These questions are about what you measured. Write your answer on the **Your answer** line under each question. Answer all 10 first, and only then check them in [Answers: quiz after](#answers-quiz-after) at the end of this page.

Reminder: a **workflow** fixes the steps in code and the model fills in parts of them; an **agent** lets the model choose its steps, calling **tools** (functions of our program) in a loop; a **token** is a small piece of text the model reads or writes as one unit.

**1.** In the workflow's late path, who works out how many days late an order was?

- A. The model, from the dates in the order's row
- B. Code: the delivery day minus the promised day, from the database row; the model only copies the number into its answer, and a gate in code checks that the answer says it
- C. The handbook search, which returns the number
- D. The router, while it picks the path

**Your answer:**

**2.** On the 12 late questions at temperature 0, the workflow was right 12 times per run and the agent 4 times. What did the agent's saved paths show?

- A. The agent ran out of steps (the guard of 8 stopped it)
- B. It called `days_between` on only 2 of the 12 and subtracted the dates in its head, off by one day four times; and on some questions it never opened the handbook or promised a reward the rules do not give
- C. The order tool returned wrong dates to the agent
- D. The agent used a smaller model than the workflow

**Your answer:**

**3.** On 6 of the 8 handbook questions the agent answered without searching. What happened to those answers?

- A. Five were wrong, with invented rules such as Orbit Credit expiring "after 12 months" (the handbook says 6) or a broken item reported "within 14 days" (90); one was right by luck or memory ("three delivery attempts")
- B. All six were right, because the model knows Orbit's handbook from its training
- C. The server refused them
- D. They were all "I do not know"

**Your answer:**

**4.** What is **prompt chaining**?

- A. Sending the same prompt to several models and taking a vote
- B. A model that plans subtasks while it works and hands them to other model calls
- C. A task cut into fixed steps written in code, each model call working on the output of the step before, with checks in code (gates) between the steps where needed
- D. Putting every earlier answer into one very long prompt

**Your answer:**

**5.** Three open questions named two or three orders. What did the plain workflow and the hybrid do with them?

- A. The plain workflow refused politely, with no model call (a dead end, scored wrong); the hybrid sent them to the agent, which answered one fully ("0030d783... took 43 days") and half of the two others
- B. Both refused them
- C. Both looked up only the first order and answered about it
- D. The plain workflow looked up every order with a loop written in code

**Your answer:**

**6.** Across the three runs at temperature 0, how often did a design take a different path or write a different answer to the same question?

- A. About one question in ten, for every design
- B. Often for the agent, never for the workflows
- C. Never: 0 of 36 questions changed path, text or rightness, for all four designs, because our server takes the most likely token and answers one request at a time
- D. Only the router's choices changed

**Your answer:**

**7.** Why can temperature 0 still give different answers on a busy server, such as vLLM serving many users?

- A. Busy servers ignore the temperature setting
- B. The model's weights change while it serves
- C. Each user gets a different copy of the model
- D. The server batches requests, and the size of the batch changes the order in which numbers are added inside the model; decimal arithmetic in another order differs slightly, and a near tie can tip to another token (80 different completions of 1,000 in the Thinking Machines test)

**Your answer:**

**8.** For one run of all 36 questions, the rules workflow used 26,886 tokens and the agent 80,152. About how many times as many is that?

- A. About 1.5 times
- B. About 3 times
- C. About 10 times
- D. About 30 times

**Your answer:**

**9.** Which of these is from the section "When (and when not) to use agents" of Anthropic's *Building effective agents*?

- A. "Agents should replace workflows in every production system."
- B. "Always start with the most capable agent framework."
- C. "workflows offer predictability and consistency for well-defined tasks, whereas agents are the better option when flexibility and model-driven decision-making are needed at scale"
- D. "Routing should always be done by the largest model available."

**Your answer:**

**10.** In three runs at temperature 0.7 (our server's default), what happened to the paths and the answers?

- A. Every design changed its path on most questions
- B. Nothing changed, as at temperature 0
- C. Only the agent's wording changed; the workflows wrote the same text every time
- D. The rules workflow never changed its path, but its wording changed on 23 of 36 questions; the agent changed its path on 4 questions and was right in one run and wrong in another on 8, five of them routine late questions

**Your answer:**

## Interview questions

After this iteration you can answer these. Pick two, say your answer out loud in under 2 minutes, then compare with the [model answers](#answers-interview-questions) at the end of this page.

A few words appear in almost every question:

- **LLM** (large language model): a program that learned from a huge amount of text to guess the next piece of text, one **token** (a small piece of text) at a time.
- **Workflow:** a program in which code fixes the steps and the LLM fills in parts of them. **Agent:** a program in which the LLM chooses the next step itself, calling **tools** (functions of your program) in a loop.

### AI engineering

**1. When is an agent the wrong solution?**

*Think of the kinds of task where the steps are known, and of what an agent costs and risks. Give a number you measured.*

**2. Explain agents to a non-technical stakeholder.**

*A picture, a real example, the cost in their units, and what you keep under control.*

**3. What are prompt chaining and routing? Give an example of each.**

*Two of the five workflow patterns. Where do checks in code go?*

**4. How do you make an LLM system predictable, and how do you test it?**

*Temperature, fixed steps, checks in code, fakes in tests; and what still varies.*

**5. Orbit's support desk gets thousands of messages a day. Would you build it as an agent?**

*Which messages are routine, which are not; what would you put in front of the agent?*

### From the question banks

The folder [questions/](../../questions/) holds three lists of interview questions, with an estimate of how often each one is asked: **AI** (AI engineering), **DE** (data engineering) and **ML** (machine learning engineering). The number is the question's number in its list. This iteration prepares you for the questions below. Ask yourself each one. The last column says where on this page the answer is.

| Bank | Question | Where the answer is |
|---|---|---|
| AI 120 | When is an agent the wrong solution? Workflow or agent? | [Interview question 1](#answers-interview-questions), [Theory, part 8](#8-when-is-an-agent-the-wrong-solution), the measurements in [parts 4 to 6](#4-who-was-right) |
| AI 155 | Explain agents to non-technical stakeholders. | [Interview question 2](#answers-interview-questions), [Theory, part 9](#9-explaining-agents-to-people-who-do-not-build-them) |

## Finish

1. Add a row for this iteration to the [progress table](../README.md#progress), with your two quiz scores and the date, for example:

```
| 157 | [Workflow or agent?](phase-14-agents/157-workflow-or-agent.md) | Lab | 7/10 | 9/10 | 2027-08-04 |
```

2. Add what you measured to the [scoreboard](../../docs/scoreboard.md), with your own numbers if you ran the comparison (put the next free number in the first column):

```
| N | 157 · Workflow or agent? | 36 support messages (12 late orders, 6 order status, 8 handbook rules, 4 no tool, 6 open-ended), facts checked in the database, Qwen3-8B, temperature 0 (3 runs, identical) and 0.7 (3 runs): right answers, model calls, tokens, seconds, changed paths | workflow (rules router): 29/34 right (routine 27/28, open 2/6); median 1 call, 697 tokens, 3.49 s per message; 26,886 tokens and 120 s for all 36; at 0.7 path changed on 0/36, right/wrong flipped on 4. Hybrid (model router, agent for "other"): 29/34, 39,508 tokens | agent loop: 16/34 (routine 15/28, open 1/6); median 2 calls (most 4), 1,310 tokens, 7.86 s; 80,152 tokens and 307 s for all 36; at 0.7 path changed on 4/36, flipped on 8 | `uv run python labs/157-workflow-or-agent/compare.py --report t0 t07` (runs: `--runs 3 --temperature 0 --save t0`, `--temperature 0.7 --save t07`) |
```

3. Update the counts in the README (how many iterations you have finished, how ready you are for each interview, how far the next milestone is):

```bash
uv run python scripts/build_roadmap.py
```

4. Save a snapshot of your work in git (the project's history) and upload it:

```bash
git status
git add -A
git commit -m "Iteration 157: Workflow or agent?"
git push
```

## Answers

Open each part only after you have answered its questions.

### Answers: quiz before

**1. C.** Taught in 'The agent loop from scratch': nothing in the loop counts tools; the model decides. On a question that needs one call, it asks for the call, reads the result and answers, two requests, exactly what one round sends. The loop only costs more where the model asks again: on the 10 questions that need two or more calls, it took a median of 3 steps and 2,262 tokens against 1,465. This page asks the next question: what does the agent cost against steps written in code, which may send even fewer requests?
*Why not the others:* A: the descriptions go into every request, with every tool. B: the server is stateless; every request is read in full. D: both ways used Qwen3-8B on the same server.

**2. B.** Taught in 'The agent loop from scratch': within one run, the conversation is the agent's short-term memory: the question, each assistant message with its calls, and one tool message per call. The server keeps nothing between requests, so the loop sends the whole list every time, and each step reads more than the one before. That is also why a long handbook result is paid for on every later step, which this page measures again.
*Why not the others:* A: the weights never change while the model answers. C: the server writes no database; the order tool only reads. D: the descriptions stay the same from step to step.

**3. D.** Taught in 'The agent loop from scratch': the loop fixed the invented "1% discount" by letting the model search the handbook, but the answer still wobbled between two rules. Tools bring facts; reading them is still up to the model. The page kept every step so that Ines can check an answer. On this page the workflow takes the other road: code computes the days late and hands the model only the facts it needs.
*Why not the others:* A: the search returned the right page, `delivery-and-late-deliveries.md`. B: `days_between` returned 8, the right number. C: the run had ended with an answer in 4 steps; more steps would not change how it read the table.

**4. D.** Taught in 'Function calling': `call_tool()` never raises. It reads the arguments as JSON, checks them against the tool's schema with `check_arguments()` (required arguments, unknown ones, types, allowed values), and on a problem it does not run the function: it returns `{"error": "Wrong arguments for days_between: missing argument 'end'."}` as the tool result. In the agent loop the model reads that error and repairs its call on the next step.
*Why not the others:* A: the tool never guesses a value. B: that is exactly what `call_tool()` prevents. C: the function is not run with missing arguments.

**5. B.** Taught in 'Function calling': for "required" (and for a named tool) the server prefills `<tool_call>` and a line break, the start of a call, and then the constraint of `json_constraint.py` lets the model write only an object with a real tool name and arguments. The result is always one readable call, though not always a sensible one: "Say hello to Orbit." became an invented `days_between` call.
*Why not the others:* A: a request in words can be ignored; the grammar cannot. C: the server does not retry; constrained decoding makes a retry unnecessary. D: the server never writes the arguments; the model does, inside the grammar.

**6. D.** Taught in 'Documents or database?': the model router was right on 16 questions where the rule was wrong, the rule on 6 where the model was wrong. The sign test asks how often 22 fair coin tosses split at least that unevenly, and the answer, 0.052, is a little above the usual 5% line. The page also weighed what each choice costs. This page uses both kinds of router again, as the first step of a workflow.
*Why not the others:* A: 42 against 32 on 48 questions can still be partly luck; that is what the test measures. B: speed is one side of the trade, not the verdict. C: 16 against 6 is not equal, only not proven at 5%.

**7. B.** Taught in 'Documents or database?': the rule saw "how many" and chose the database, though the answer (3 attempts) is a rule in the handbook. "How many" belongs to rules and to counts, so a list of words cannot tell them apart. The rules router of this page avoids that trap by a different first question (is there an order id?), and still has its own blind spots, measured below.
*Why not the others:* A: the shop's tables have no column for delivery attempts. C: the two routers ran separately. D: the question has no order id.

**8. A.** Taught in 'The eval harness and the gate': the first of its five habits is to test your own code with fakes; the code is deterministic even when the model is not. Then pin what you can (temperature 0, versions), check properties instead of exact text, allow slack where the noise is, and measure the noise. This page's `test_workflow.py` does the first habit for the workflow; the agent's steps cannot be tested that way, because the model chooses them.
*Why not the others:* B: a high temperature adds noise; it finds no bugs in our code. C: exact text breaks on any change of wording, even a harmless one. D: the code around a model is ordinary code and can be tested.

**9. C.** Taught in 'An honest exam: validation': a score is an honest guess for new data only if nothing was chosen by looking at it. Each look that changes a decision fits the decision to those cases. This page has the same trap: its fact lists were written before the runs, and the one change made after seeing answers (a check that a wrong answer passed) was applied to every design alike and is reported.
*Why not the others:* A: scoring the exam is fast. B: its size is not the reason. D: scikit-learn scores anything as often as asked.

**10. A.** Taught in 'Online or batch?': the hybrid read the stored prediction when last night's run had written it, and asked the service only otherwise, with a timeout of 0.3 s. Most reads were cheap table lookups, the service covered new orders, and each way covered the other's failure. The hybrid design of this page has the same shape: the cheap fixed workflow for the questions it knows, and the agent only for the rest.
*Why not the others:* B: the table comes first, because it is the cheap way. C: averaging would pay for both ways on every order. D: a run every minute would cost more than the service it replaces.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress).

Now go back up and read the [theory](#theory).

### Answers: quiz after

**1. B.** `order_facts()` subtracts the promised day from the delivery day, the same subtraction as `days_between`, and writes "Computed by Orbit's system: the order was 8 days late" into the facts the model gets. The model's only job is to write the answer from them; the gate checks that the answer contains "8 day" and gives one more try if not. At temperature 0 the gate never fired: the model always copied the number.
*Why not the others:* A: that is what the agent did, and it was off by one day four times. C: the handbook holds the rules, not the order's dates. D: the router only picks the path.

**2. B.** The agent's paths are saved with every answer: on the late questions it called `days_between` twice in 12, subtracted the dates itself otherwise, and was off by one day on four orders (4 days became "1 day late", 7 became 8, 10 became 11, 11 became 10). It never searched the handbook for two of the late orders, and three answers promised a reward of a higher step than the order earned. All of it is autonomy: the model may skip a step, and did.
*Why not the others:* A: the most steps it took was 4; the guard of 8 never came near. C: both designs read the same row through the same tool. D: both used Qwen3-8B on the same server, with the same settings.

**3. A.** The model chose to answer from what it seemed to remember, and invented rules that sound right: "12 months" for Orbit Credit (6 in the handbook), "within 14 days" for a broken item (90), and "not specified in the handbook" for gift cards, a handbook it never opened (24 months). One of the six, the courier's three attempts, happened to be right. The workflow's handbook path searches every time, because the code says so, and was right on 7 of 8.
*Why not the others:* B: Orbit's handbook is made up for this course; no model saw it in training. C: the server answered every request. D: the model wrote confident rules, not "I do not know".

**4. C.** In Anthropic's words, "Prompt chaining decomposes a task into a sequence of steps, where each LLM call processes the output of the previous one", and "programmatic checks" may sit between the steps. Our late path is a chain: look up (code), compute the days (code), write (model), check the days are in the answer (code, the gate).
*Why not the others:* A: that is parallelization by voting. B: that is orchestrator-workers. D: a long prompt is not a sequence of steps.

**5. A.** The router saw two or more order ids and chose "other". The plain workflow answers "other" with a fixed text written by code: honest, free (0 tokens for rules, one routing call for routed) and no help. The hybrid hands the same three to the agent: on "which order took the longest" it made three lookups at once, three day counts at once, and answered 43 days, right; on the other two it found the days late but missed the rewards or the 175 days between the promised dates.
*Why not the others:* B: only the plain workflow refused. C: no path looks up "the first" order; the route check sends two ids to "other". D: no loop over orders was written; that would be one more path to build, test and keep.

**6. C.** In three runs at temperature 0, every design gave the same 36 answers word for word, with the same paths. Greedy decoding (always the most likely token) on a server that answers one request at a time has nothing left to vary. 'The eval harness and the gate' saw the same on this server.
*Why not the others:* A and B: the count was zero for every design. D: the routers' choices were the same in every run too.

**7. D.** Horace He and Thinking Machines Lab (September 2025) showed that the missing property is **batch invariance**: the result for one request depends on how many other requests share its batch, because the order of the additions changes, and decimal arithmetic in a different order can differ in the last digits. Where two tokens are nearly tied, that flips the choice. Their test: 1,000 completions at temperature 0 on vLLM, 80 different ones.
*Why not the others:* A: the setting is used; the arithmetic underneath varies. B: the weights do not change while serving. C: all requests share one copy of the model.

**8. B.** 80,152 ÷ 26,886 ≈ 2.98, about 3 times. The time ratio was similar: 307 ÷ 120 ≈ 2.6. On late questions alone the gap was larger, 4,034 ÷ 699 ≈ 5.8 times the tokens, because the agent's handbook search brought two whole pages that the next step read again.
*Why not the others:* A: 1.5 would be about 40,000 tokens. C and D: 10 or 30 times would be 270,000 or 800,000 tokens.

**9. C.** That is the essay's sentence, together with "This might mean not building agentic systems at all" and "For many applications, however, optimizing single LLM calls with retrieval and in-context examples is usually enough." The essay is written by people who build agents, and it still says to start without them.
*Why not the others:* A, B and D: made up; the essay recommends the opposite: the simplest thing that works, and frameworks only when they help.

**10. D.** At 0.7 the model picks each token at random among the likely ones, so every design's wording varies. What differs is what else varies: the rules workflow's steps are code, so its path never changed and its late and order answers never flipped; the model router changed its choice once (late-03 to the order path); the agent changed its path on 4 questions and its rightness on 8, for example order 0017afd5..., right in the one run where it called `days_between` and wrong in the two where it counted in its head.
*Why not the others:* A: paths changed on at most 4 of 36 questions. B: that holds at temperature 0 only. C: the workflows' wording changed too (23 and 21 questions); their steps did not.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress) next to your quiz-before score.

Next: the [interview questions](#interview-questions).

### Answers: interview questions

Read these only after you have answered out loud. The words in **bold** are the proper technical terms: use them in a real interview. The plain explanation next to each one is for you, so you understand what you are saying.

#### 1. When is an agent the wrong solution?

- **When the steps are known.** If you can write the **control flow** (the order of the steps) down, a **workflow** does the job with fewer model calls, and each step can be tested. Most support messages have a known shape: "late order, what do I get?" is look up, compute, write.
- **When mistakes are expensive or must be explained.** An agent can skip a step or promise what the rules do not give; a workflow's path is in the code, and an auditor can follow it.
- **When cost and latency matter at volume.** Each agent step re-reads the growing conversation.
- **When you cannot evaluate it.** No eval set, no agent: its behavior is only known from runs.
- **When one call with retrieval is enough** (Anthropic: "optimizing single LLM calls with retrieval and in-context examples is usually enough"), and **when it can act without guardrails** (permissions, limits, human approval).
- **Evidence from Orbit:** on 28 routine support questions a fixed workflow was right on 27, the agent on 15; per question 1 model call and 697 tokens against 2 calls (up to 4) and 1,310 tokens; all 36 questions took 3.0 times the tokens and 2.6 times the time with the agent. The agent counted days in its head (off by one four times) and skipped the handbook on 6 of 8 rule questions.
- **When it is right:** open-ended tasks whose steps depend on what the last step found. On questions about two or three orders, only the agent got anywhere; behind a router (the **hybrid**) it handled those 3 of 36 messages, and the workflow the rest.

#### 2. Explain agents to a non-technical stakeholder.

- **The picture:** a workflow is a recipe card, an agent is a cook who decides. "We give the assistant a goal and a few tools (look up an order, search our rule book, count days). It decides what to look up next, reads the result, and decides again, until it can answer."
- **What it is good for, with an example:** "A customer asks which of three orders took longest. No fixed procedure covers that; the agent looked up all three and counted the days."
- **What it costs, in their units:** "On ordinary messages it takes about three times the computing work and more than twice the time of our fixed procedures, and it was right less often: 15 of 28 against 27."
- **The risks and your controls:** "It can skip a step, like answering a rule question without opening the rule book. So it only reads, never pays out; we log every step; and we use it only where the fixed procedures cannot cope."
- **Avoid:** "it thinks", "it learns on the job" (ours does not change between conversations), and hiding the cost or the misses.

#### 3. What are prompt chaining and routing? Give an example of each.

- **Prompt chaining:** a task cut into fixed steps, each model call working on the output of the one before, with **gates** (checks in code) between them. Orbit: look up the order (code), compute the days late (code), write the answer from these facts and the two handbook sections on late deliveries (model), check that the answer states the days (code; one retry). Anthropic: fits when "the task can be easily and cleanly decomposed into fixed subtasks", and makes each model call an easier task.
- **Routing:** "classifies an input and directs it to a specialized followup task". Orbit: late / order / handbook / none / other, by rules (an order id and a few words, no model) or by one model call that fills in a one-field form enforced by the server. Check the router's choice in code: ours sent a rule question with no order id to the late path once, and one line caught it.
- **The other three patterns:** parallelization (sectioning, voting), orchestrator-workers, evaluator-optimizer. Patterns combine: our hybrid is routing, with chains and an agent as the destinations.

#### 4. How do you make an LLM system predictable, and how do you test it?

- **Fix what you can in code:** the steps (a workflow), the arithmetic (code computes, the model copies), the context (the two sections the step needs, not two whole pages), and a gate after the model's step.
- **Fix the sampling:** temperature 0. On our server, three runs gave the same answers word for word for every design. On batched servers, temperature 0 is not fully deterministic (**batch invariance**, Thinking Machines 2025): measure, do not assume.
- **Measure the rest:** run each question several times at the production temperature and count changed paths, changed answers and right/wrong flips (part 7).
- **Test the code with fakes:** a scripted fake model and a fake database row test the router, the arithmetic, the prompt, the gate and the route check in under a second (`test_workflow.py`, 9 tests). Test the model's part with an eval set that checks properties (facts present, no wrong promise), and read a sample of answers to check the check.

#### 5. Orbit's support desk gets thousands of messages a day. Would you build it as an agent?

- **Not all of it.** Count the kinds of message first. In our set, 30 of 36 had a known shape. Route those to fixed paths: right on 27 of 28 routine questions, one or two model calls, testable.
- **A router in front**, by rules where they are reliable (order ids), by a model call where meaning matters, with a check of its choice in code.
- **The agent for the rest:** several orders, chains of lookups, questions nobody anticipated. Read-only tools, a step limit, every step logged, and a handover to a person when it is unsure.
- **Measure and move:** keep an eval set of real messages; when a kind of message shows up often in the agent's share, write a fixed path for it; when a fixed path's kind turns out more varied than thought, let the agent take it.
- **Cost:** with the measured tokens and an assumed price of US$ 1 per million tokens, 10,000 messages cost about US$ 7.5 with the rules workflow and US$ 22 with the agent; the hybrid pays the agent's price only on its share.

---

<!-- nav:start -->
**Previous:** [156 · The agent loop from scratch](156-the-agent-loop-from-scratch.md) · **Next:** [158 · Knowing when to stop](158-knowing-when-to-stop.md) · [Phase 14: From chat to agent](README.md) · [Roadmap](../../ROADMAP.md)

**Next milestone:** *The assistant asks your own model about a delivery.* (The agent asks a model, in 6 iterations)
<!-- nav:end -->
