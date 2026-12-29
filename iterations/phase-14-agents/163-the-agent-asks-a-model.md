# 163 · The agent asks a model

`AI` · `Build` · [Phase 14: From chat to agent](README.md) · 30 minutes

**Goal:** give the data agent of 'The data agent, version one' a third tool: Orbit's own machine learning model, the late-delivery model behind the prediction service of 'A prediction service', called over HTTP. Decide what the tool takes (order ids, with the facts looked up by our code, or the model's inputs typed by the language model) and measure both. Define honestly what "today's orders" means in a shop whose data end in 2018. Make every answer say a probability the honest way: a chance, not a promise, with the model's version and its known limits. Check by code that no answer invents a probability, see what the agent says when the service is down, and measure routing, numbers, steps, tokens and seconds on 23 questions.

**You will learn:** what it means to use a machine learning model as a tool, and why a language model needs one (it cannot know which parcel will be late); the three parts of such a tool (a schema the model reads, code that builds the request, a client that calls the service); why "order ids in, facts looked up by code" is safer than "the model types the inputs", and what that cost and gave on our model; what "today" means when the data end in 2018, and the leak hidden in old data; how to put a probability in an answer: a chance, the stamp of the model version, calibration, and "the threshold is a business decision"; what really happened to "today's" orders, and why the riskiest 12 all arrived on time; a check by code that every percentage of an answer came from a tool; why our agent stopped after the prediction and invented the rest, and the one note in the tool's result that fixed most of it; what the user gets when the service is down; and how to answer "how would you let an agent use a machine learning model as one of its tools?".

**Words you need first:**

- **Terminal:** the text window where you type commands. All commands on this page run in the project folder, `~/orbit`.
- **The model server:** our program that keeps the language model **Qwen3-8B** loaded on a graphics card and answers requests in the shape of OpenAI's API (`src/orbit/serving/llm_server.py`). It keeps nothing between two requests, so every request carries the whole conversation.
- **The data agent:** `src/orbit/agent/data_agent.py` ('The data agent, version one'): the agent loop (ask the model, run the **tools**, functions of our program, that it asks for, send back the results, repeat until it answers without a tool call) with two tools, `search_handbook` (the handbook search of the RAG phases) and `query_database` (one read-only SQL query through the safe SQL tool). A **step** is one request to the model plus the calls it asked for.
- **The late-delivery model and its service:** a logistic regression (a small model that turns three inputs into a probability) that gives the chance that an order arrives after its promised date, from the distance between seller and customer, the parcel's weight and the promised days ('The first model, end to end'). `src/orbit/serving/delivery_service.py` puts it behind an address: `POST /predict` (one order) and `POST /predict/batch` (up to 1,000), with the **stamp** of the model version in every answer ('A prediction service', 'Which model is the real one? A registry').
- **Calibration:** chances that mean what they say: of the orders given 20%, about 20 in 100 are late ('Is 70% really 70%? Calibration').
- **Resilient tool:** a tool wrapped by `resilient()` of 'When tools fail': failures that may pass are retried by our code, and a tool that stays down is reported to the model with the `UNAVAILABLE` message.

> **From Kenji, head of the machine learning platform:** Every morning Leo's team asks the assistant which of the day's orders will be late, and every morning it cannot say, because our late-delivery model lives behind its own service and the assistant does not know it exists. Connect them, but the safe way: the model's inputs must come from our data, not from the assistant's imagination, and every answer must say which model version spoke. A probability must never be read out as a promise, and when the service is down the assistant must say so, not guess.

## How to use this page

Everything for this iteration is on this one page. Work from top to bottom, and do not look at the answers before you have answered.

| Step | What you do | Time |
|---|---|---|
| [Quiz before](#quiz-before) | Answer 10 questions about earlier iterations, then check them | 5 min |
| [Theory](#theory) | Read the ideas behind this iteration | 5 min |
| [Practice](#practice) | Start the service, ask the agent about today's orders, switch the service off, read the measurement | 10 min |
| [Quiz after](#quiz-after) | Answer 10 questions about what you did, then check them | 5 min |
| [Interview questions](#interview-questions) | Answer two out loud, then compare with the model answers | 5 min |
| [Finish](#finish) | Write down your scores and what you measured, and save your work | 2 min |
| [Answers](#answers) | All the answers, at the end of the page | |

## Quiz before

All 10 questions come back to what earlier iterations taught. Most are about what this page builds on: the data agent of 'The data agent, version one', the failing tools of 'When tools fail' and the stop rules of 'Knowing when to stop'. The others come from the pages of the model this agent now calls: 'A prediction service' and 'Which model is the real one? A registry', 'A stronger model takes over', and from further back 'Is 70% really 70%? Calibration' and 'Online or batch?'. Each one is marked *review* with the iteration it comes from. Write your answer on the **Your answer** line under each question, or run `uv run python scripts/quiz.py 163` to answer by clicking. Answer all 10 first, and only then check them in [Answers: quiz before](#answers-quiz-before) at the end of this page.

A few words used below: a **tool** is a function of our program that the model may ask us to run; the **agent loop** asks the model, runs the tools it asks for, sends back the results and repeats until the model answers without a tool call (the **final answer**); a **step** is one request to the model plus the calls it asked for.

**1.** *(review: 'The data agent, version one')* With `query_database` (the model writes the SQL), the data agent used about twice the tokens per question of the text-to-SQL tool design (7,675 against 3,892, medians). Where did the extra tokens come from?

- A. The model wrote much longer answers
- B. The description of the database (the schema context, about 3,000 tokens) sits in the system prompt and is read again at every step
- C. Every query result was sent twice
- D. The handbook search returned more chunks

**Your answer:**

**2.** *(review: 'The data agent, version one')* Simon Willison's **lethal trifecta** is three things in one agent that together let a prompt injection (orders hidden in text the agent reads) steal data. Which of the three did Orbit's data agent NOT have on that page?

- A. Access to private data
- B. A way to send data out (no tool sends anything outside)
- C. Exposure to untrusted content
- D. It had all three

**Your answer:**

**3.** *(review: 'When tools fail')* A tool is wrapped with `resilient(..., retry=TOOL_RETRY)` and no fallback. The service behind it answers 503 ("busy") at all three attempts. What does the model read?

- A. The `UNAVAILABLE` message: the tool is not available right now (3 attempts failed), do not call it again in this run, answer what you can with the other tools, do not guess what it would have said, and tell the user what you could not check
- B. "The call failed."
- C. Nothing: the run stops with an error
- D. The result of the last attempt that worked, from a cache

**Your answer:**

**4.** *(review: 'When tools fail')* A tool that **acts** (it pays a refund; `acts=True`) has no idempotency key (the name of one action that the receiver remembers, so it never does it twice), and it times out. What does `resilient()` do?

- A. It retries three times with backoff
- B. It reports the refund as failed
- C. It reports the refund as done
- D. It does not retry, and sends the `UNKNOWN` message: the action may or may not have happened, do not call it again, tell the user a person will confirm

**Your answer:**

**5.** *(review: 'Knowing when to stop')* With `Limits()`, the model's answer stops because it reached `max_tokens` (the longest answer the request allows). What does `run_agent()` record, and what does the user see?

- A. The stop reason `answer`, and the text as it is
- B. The stop reason `step_limit`, and nothing
- C. The stop reason `cut_off` (a cut answer is not a final answer), and the partial answer: the text without a broken tool call, marked "My answer ran into the length limit and was cut off here."
- D. The stop reason `model_error`, and an error message

**Your answer:**

**6.** *(review: 'A prediction service')* What does `POST /predict/batch` of the prediction service take, and how does it judge the orders?

- A. A table of features computed by the caller
- B. Exactly one order, like `/predict`
- C. Up to 1,000 orders in one request (each with the raw facts: zip code areas, purchase time, promised date, items), judged by the same `score()` path as `/predict`, one prediction per order in the same order
- D. Order ids only; the service reads the database itself

**Your answer:**

**7.** *(review: 'Which model is the real one? A registry')* Every answer of the service carries a **stamp**, `{"model": "late-delivery", "version": "1", "run_id": ...}`. What is it for?

- A. It is the price of the prediction
- B. It says how sure the model is
- C. It tells the caller which threshold to use
- D. It names the model version that answered (and its training run), so any answer can be traced back to the code, the data and the settings that made it

**Your answer:**

**8.** *(review: 'A stronger model takes over')* What happened to the shop's promises in the summer of 2018, the exam period of the late-delivery model?

- A. They shrank: the median promised days of the exam orders were 28 in June, 20 in July and 14 in August, and 21.3% of the exam orders were promised fewer days than 95% of the training orders
- B. They grew: every order was promised more days
- C. They stayed the same as in the training months
- D. The shop stopped promising dates

**Your answer:**

**9.** *(review: 'Is 70% really 70%? Calibration')* A model is **calibrated**. It gives 1,000 orders a chance of 20% each. About how many of them arrive late?

- A. All of those above the threshold 0.5
- B. About 200
- C. About 20
- D. It cannot be said, because calibration is only about ranking

**Your answer:**

**10.** *(review: 'Online or batch?')* Which orders does the nightly batch job of that page judge?

- A. Every order of the shop, since 2016
- B. Only the orders bought during the day, delivered or not
- C. Only the delivered orders, to check the model
- D. The orders open at midnight after the day: bought in the last 60 days, not canceled or unavailable, not yet delivered (2,604 on the night of 1 June 2018)

**Your answer:**

**Done?** Check yourself in [Answers: quiz before](#answers-quiz-before), then come back and read the theory.

## Theory

A model as a tool; what the tool takes; what "today" means; the schema and the result; a probability in an answer; what really happened; the check by code; the agent that stopped too early; the service that is down; what did not change; and the code. Every number below was measured on our server: Qwen3-8B in fp16 on one Tesla V100, temperature 0 (the model always takes its most likely next token), the prediction service with the champion (late-delivery version 1, the logistic regression), and the lab files in [`labs/163-the-agent-asks-a-model/`](../../labs/163-the-agent-asks-a-model/), whose [`results.md`](../../labs/163-the-agent-asks-a-model/results.md) has every run. Every new word is explained the first time it appears.

### 1. A model as a tool

A language model has read a lot of text, but it has never seen Orbit's parcels. Ask it "will this order arrive late?" and the best it can do is guess in fluent words. Orbit has something better: a **machine learning model** (a program that learned a rule from many examples) trained on 77,867 real orders, which turns an order's distance, weight and promised days into a probability. The two are good at different things. The language model reads questions, chooses steps and writes answers; the late-delivery model does one narrow job with numbers.

A **model as a tool** is the second one offered to the first like any other tool: a name, a description, a JSON schema of its arguments (JSON is a common text format for data; a **JSON schema** says which fields an object has and what type each one is), and code that does the work. Think of a family doctor and a blood test: the doctor does not guess the blood sugar from your face; she fills in a form, the lab measures, and the result comes back on paper with the lab's name and the date, and the normal range next to it. The doctor then explains it to you in words. Our agent is the doctor, the prediction service is the lab, and the stamp is the lab's name on the paper.

The tool has three parts, in [`src/orbit/agent/model_tool.py`](../../src/orbit/agent/model_tool.py):

1. **The schema the language model reads**: `predict_late_delivery(order_ids, bought_on, top)` (part 4 shows it).
2. **Code that builds the request**: it looks up each order's facts in the database (read only, through `run_sql()` of 'A safe SQL tool': the customer's zip code area, the purchase time, the promised date, and the seller and weight of every item) and writes them in the form the service expects.
3. **A client that calls the service**: `DeliveryService` sends the orders to `POST /predict/batch` with httpx (the library our programs use to send HTTP requests) and reads the answers.

The **prediction service** stays exactly as 'A prediction service' built it. The agent is one more client of it, next to Priya's checkout page and the nightly batch. That is the point of a service: one model, one path from facts to a probability, many callers.

### 2. What the tool takes: order ids, not the model's inputs

The service needs the raw facts of an order. Who fills them in? Two designs:

- **Fields:** the tool's arguments are the service's fields (`customer_zip`, `purchase_time`, `promised_date`, `items` with `seller_zip` and `weight_g`). The language model must find them in the database with SQL and copy them into the call.
- **Ids:** the tool's arguments are order ids (or a day). Our code finds the facts and builds the request. The language model never types a number the prediction depends on.

Anthropic's essay *Building effective agents* gives the rule for this choice in four words, "Poka-yoke your tools" (poka-yoke is Japanese for "mistake-proofing": a plug that fits only one way round), and explains: "Change the arguments so that it is harder to make mistakes." It also says that "tool definitions and specifications should be given just as much prompt engineering attention as your overall prompts." With fields, every digit of a zip code and every gram of every item is a chance for a typing mistake, and a wrong zip code does not fail: it gives a different, wrong probability. With ids, the only thing to copy is the id, and our code checks it: an order id has exactly 32 characters, each 0 to 9 or a to f, so a shortened or mistyped id is refused with the message "copy it exactly", and an id that does not exist is reported as unknown.

We measured both on 6 questions of the form "What is the chance that order ... arrives late?" (6 different orders: one, two or more items, one whose customer area is not on the map), with the same agent and prompt; only the third tool differs (`measure.py --set design`):

| Design | Right | Inputs typed right | Chance equal to a direct call | Steps | Tokens | Seconds |
|---|---|---|---|---|---|---|
| **ids** (the product's tool) | **6 of 6** | (typed by our code) | 6 of 6 | 2 | 8,568 | 12.4 |
| **fields** (the model types the inputs) | **0 of 6** | 0 of 6 | 0 of 6 | 3 | 12,866 | 18.6 |

(Steps, tokens and seconds are medians per question.) The fields design did not fail with an error; it failed in silence. Its description said where every fact was ("look them up in the database first (customers.customer_zip_code_prefix, ..., and for EVERY item of the order ...: sellers.seller_zip_code_prefix and products.product_weight_g)"). In 5 of 6 questions the model looked up only the order's dates, and in 1 it looked up nothing. Then it typed the zip code areas "01234" and "12345" and a weight of 100 g for every order, numbers that look real and are not, and copied the purchase time from the example in the schema. The service accepted every call, because these are valid values, and gave a chance with the right stamp. Every answer looked perfect:

| Order | Real chance (ids design, and a direct call) | Chance with the typed inputs |
|---|---|---|
| 3e734ad6... (the riskiest of the day) | 36.3% | 7.7% |
| 133b6073... (two items) | 14.5% | 6.9% |
| f8cc0914... (two items, no database lookup) | 17.1% | 16.6% |
| 4a7c656f... | 10.8% | 9.9% |
| 4cf8e5fa... (customer area not on the map) | 4.8% | 3.3% |
| 7cfdf726... | 2.2% | 1.7% |

The riskiest order of the day became one of the safest. Nothing in the answer showed it: the chance was "copied exactly" from a real tool result, so `check_numbers()` of part 7 passed too. The ids design also took one step less, a third fewer tokens and 6 seconds less, because the model wrote no query. And there is one more thing the fields design did: in 5 of 6 questions its query read `order_delivered_customer_date`, the date the parcel arrived, which on the real day nobody knows (part 3).

The ids design is the product's. It has a price, which the table also shows: an order that does not exist yet (a shopper who is still choosing) has no id, so the agent cannot ask about it (part 7 shows what it did with such a question). Priya's checkout page asks the service directly for that; the agent is for orders that exist.

### 3. What "today" means when the data end in 2018

The question of the ticket says "today's orders". Our shop's "today" is 2018-09-01 ('Text-to-SQL, version one'), but there are no orders on that day: the data thin out at the end of August 2018 (243 orders on the 21st, then 187, 144, 99, 69, 73, 67, 44, 14, 4, 1). So we choose a stand-in, by a rule written down before looking at any prediction: **the last day with at least 200 orders**, which is **2018-08-21** (`ORDERS_TODAY`). "Today's orders" are the orders bought on that day that the shop still had to deliver: 243 bought, 3 canceled and 1 unavailable, so **239**. At the end of that day none of them had arrived, which is what a forecast is for. The system prompt says so (rule 9), and the agent must say it in its answer ("today's orders, bought on 2018-08-21").

(Why not "orders open at midnight", the list of 'Online or batch?'? On 2018-09-01 that list holds the orders still not delivered: almost all of them were already past their promised date, many lost since 2016. A parcel promised for last week that has not arrived is late for sure; it needs a support case, not a model.)

**The leak in old data.** Our database holds the end of the story: every order of 2018-08-21 already has its delivery date. An agent that answers "which of today's orders will be late?" with a query on `order_delivered_customer_date` would be right every time, and useless, because on the real day that column is empty. This is **leakage** ('Leakage: when the answer hides in the data'): using a fact that is not known at the moment of the prediction. The tool never sends the delivery date to the model (its query reads only what is known at the purchase), and rule 9 says "act as if it is the end of 2018-08-21: when they will be delivered is not known yet, so never look it up in the database". The lab counts queries that read the delivery date of the day's orders, by the date or by an order id. In the 23 questions of the product (v3), **1**: to find the states of the 3 riskiest orders, the model's query also selected `order_delivered_customer_date`. Its answer did not use the date, but a rule in a prompt is a request, not a lock. The product's protection is the tool, which never sends the delivery date to the late-delivery model, and the design of part 2, in which the language model does not fetch the model's inputs at all; with the fields design, 5 of 6 queries read it.

### 4. The tool schema, and what comes back

The tool as the language model reads it (the `spec()` of the Tool, shortened):

```json
{
  "name": "predict_late_delivery",
  "description": "Ask Orbit's late-delivery model (a machine learning model, not the database) for the chance that orders arrive after their promised date. Give EITHER order_ids (up to 50 order ids, copied exactly) OR bought_on (a day: every order bought that day that the shop still has to deliver; for today's orders use 2018-08-21). Returns the orders from the highest chance down, with each chance, the promised date, and the model's version. Only for orders that are not delivered yet: what really happened to past orders is in the database.",
  "parameters": {
    "type": "object",
    "properties": {
      "order_ids": {"type": ["array", "null"], "items": {"type": "string"}, "description": "order ids, 32 characters each, copied exactly (at most 50); leave out when you give bought_on"},
      "bought_on": {"type": ["string", "null"], "description": "a day as 'YYYY-MM-DD': every order bought that day; for today's orders use '2018-08-21'; leave out when you give order_ids"},
      "top": {"type": ["integer", "null"], "description": "with bought_on: how many of the riskiest orders to show (default 5, at most 10)"}
    }
  }
}
```

Three choices in it. The description says what the tool is **not** ("not the database"; "what really happened to past orders is in the database"), so the model does not ask a forecast for a fact. Each field may be `null`, because our model sometimes writes `"order_ids": null` next to `bought_on` instead of leaving the field out. And `top` has a small limit: in the first version it allowed 50, and the model asked for 50; at 20 it asked for 20, at 10 for 10. It always took the most, and then listed every order in its answer, about 65 tokens per order with the 32-character ids, until the answer ran into the limit of 600 tokens and was cut off after the eighth order (stop reason `cut_off`). So the default is 5, the limit 10, and the agent with the prediction tool may write answers of up to 1,000 tokens (`MAX_TOKENS_WITH_MODEL`). The third tool and its rules add **655 tokens** to every step: 3,901 instead of 3,246 tokens of system prompt and tools before the question (counted with the server's `/tokenize`: `measure.py --tokens`).

What comes back for `bought_on="2018-08-21"` (shortened):

```json
{
  "model": "late-delivery version 1 (run 3ae9f5ac)",
  "bought_on": "2018-08-21",
  "orders_scored": 239,
  "summary": "0 of 239 orders have a chance of being late above 50%; the highest chance is 36.3%.",
  "riskiest_orders": [
    {"order_id": "3e734ad65fdbca928a1a4de48d096ce4", "chance_late": "36.3%", "bought_at": "2018-08-21 10:35",
     "promised_date": "2018-09-03", "items": 1, "model_saw": "2,272 km, 0.35 kg, 13 days promised"},
    {"order_id": "ca1e3df727868ef1138ae5de78a1f611", "chance_late": "26.2%", "promised_date": "2018-09-13", "...": "..."}
  ],
  "call_limit": "Leo's support team calls the riskiest 5% of a day's orders: 12 of these 239. That limit is a business decision (the team's time and the cost of a call), not the model's.",
  "how_to_read": "chance_late is the model's estimate, not a promise: of 100 orders with a chance of 20%, about 20 would arrive late and 80 on time, if the chances were right. 'Probably late' would mean a chance above 50%. ...",
  "next_step": "This result holds only the model's chances, the promised dates and the model's version. If the question also asks for a rule or a promise ..., call search_handbook now; ..."
}
```

- **The stamp** ("late-delivery version 1 (run 3ae9f5ac)") comes from the service's answer, not from our code: if someone moves `@champion` to version 2, the agent's answers say version 2 the next minute.
- **Chances as percentages with one decimal** ("36.3%"): enough to tell orders apart, without false precision (the service sends 0.3627919...).
- **Facts by code**: the summary counts the orders above 50% and names the highest chance, so the model need not count 239 numbers (the rule of 'Numbers you can trust': code does the arithmetic, the model writes the words).
- **`model_saw`**: what the model saw, in one short line, so an answer can say why an order is risky (2,272 km from a seller in Maranhão to Rio de Janeiro, with 13 days promised).
- **Failures** are the kinds of 'When tools fail': a malformed id or day is `bad_arguments` with the fix ("Write it as 'YYYY-MM-DD'; today's orders: '2018-08-21'"); an id or day without orders, or a canceled order, is `not_found` ("Canceled or unavailable, so nothing to predict ... Tell the user these orders will not be delivered."); a service or database that does not answer is `transient`, retried by our code. If the service refuses some orders of a batch with 422 (outside the limits it checks), they are taken out, named with the reason, and the rest is sent again.

### 5. A probability in an answer

The model says 36.3% for one order. Four things decide whether an answer uses that number honestly.

**A chance, not a promise.** 36.3% means: of 1,000 orders like this one, about 363 would arrive late and 637 on time, **if** the chances are right. It does not say this order will be late; it says it is more likely to be late than most. The honest sentence is "the model gives it a 36.3% chance of arriving late", never "it will be late". And "probably late" has a meaning: a chance above 50%. On 2018-08-21 **no order** had one (the highest is 36.3%), so the honest answer to "which of today's orders will probably arrive late?" begins "none of them": the riskiest orders are risky, not probably late. Rule 11 of the system prompt says this, and the summary gives the count.

**The stamp.** The answer names the model and its version, so a strange answer can be traced to the version that made it, and an answer from last month can be told apart from one by a new model.

**Calibration.** The chance is only as good as the model's calibration in this period. The tool's `how_to_read` gives the model's known limits, measured on its exam ('A stronger model takes over'; June to August 2018, 18,603 orders): it learned from orders bought before June 2018; in the summer the shop promised fewer days, and the model's chances were about 2.5 times too high on average (8.96% predicted, 3.61% late); it is better at putting orders in order of risk than at the size of the chance (ROC-AUC 0.73: given one late and one on-time order, it gives the late one the higher chance about 73 times in 100).

**The threshold is a business decision.** The model gives a chance; it does not decide whom to call. Leo's team calls the riskiest 5% of a day's orders (`CALL_SHARE` in `threshold.py`, from 'The threshold is a business decision'): 12 of these 239. That is a limit kept as a count, because a threshold number chosen in one period does not carry over to another. The tool says it, and says whose decision it is.

### 6. What really happened to "today's" orders

Old data have one gift: we can look at the end of the story, after the predictions were made, which a real shop can only do weeks later (`outcomes.py`):

| | Orders | Late | Late share | Average chance |
|---|---|---|---|---|
| all of today's orders | 239 | **9** | 3.8% | 10.5% |
| chance below 10% | 92 | 0 | 0.0% | 7.0% |
| chance 10% to 20% | 142 | 9 | 6.3% | 12.2% |
| chance 20% or more | 5 | 0 | 0.0% | 26.3% |
| the riskiest 12 (Leo's calls) | 12 | **0** | 0.0% | 21.4% |

The **expected number** of late orders is the sum of the chances: 0.363 + 0.262 + 0.260 + ... over the 239 orders. Read it out loud: "add up every order's chance, and you get how many late orders the model expects". For calibrated chances it is close to the real count. Worked example on a small scale: three orders with chances 0.2, 0.3 and 0.5 expect 0.2 + 0.3 + 0.5 = 1 late order. On our day the sum is **25.1**, the real count **9**: the model expected 2.8 times too many, close to the 2.5 times of its summer exam. And the 12 orders it found riskiest all arrived on time; the 9 late ones were all in the middle band.

Does that make the model useless? No, and the table shows why an honest answer matters. One day is a small sample: 9 late orders, of which a list of 12 might catch one or two on a good day (on the whole exam, Leo's list of 930 caught 76 of 672). A chance of 36% is right if the order arrives on time 64 times in 100. What the table rules out is reading the chances as promises, or adding them up as a forecast of how many parcels will be late this summer. The words "a chance, not a promise" and "about 2.5 times too high in the summer of 2018" in the answer are not politeness: on this day they were the most accurate part of it.

**The numbers are the model's.** A second script recomputes all 239 chances without the service and without the tool's query: the model's own training query (`ITEM_ROWS_SQL` of `features.py`, with its WHERE part swapped for "bought on 2018-08-21"), the training code for the three inputs, and the champion loaded with `load_in_use()`. The largest difference between the two ways: **2.6 × 10⁻¹⁶** (2.4 × 10⁻¹⁶ in an earlier run), the last digit of a decimal number, as in 'Online or batch?'.

### 7. The check by code: every percentage must come from a tool

How do you know that an answer did not invent a probability? Not by reading it: a made-up "40%" looks exactly like a real one. `check_numbers()` checks it by code after every question. It finds every share in the answer ("31.2%", "31 percent", or a probability written as "0.312") and asks: did a tool result of this run, or the question itself, contain this number, at the precision written? 0.3627 may be written 36.3%, 36%, 0.36 or 0.363, because each is that number rounded; "40%" is traced only if some tool result said 40%. Anything else is **invented**. Worked example: the tool showed 31.2% and 8.1% and said "the riskiest 5%"; the answer "a 31.2% chance (about 31%); Leo calls 5%; another order has 40%" gives traced 31.2%, 31%, 5% and invented 40%. The lab also checks every chance written next to an order id against a direct call to the service.

On the 23 questions of the main set (6 kinds: the model alone, the model and the handbook, the model and the database, the database alone, the handbook alone, the honest use of a chance; and 4 more written later, see part 8):

| Version | Right | Tools routed right | Invented shares | Chances next to an id = direct call | Version named (when the model was used) | Delivery date peeked | Steps | Tokens | Seconds |
|---|---|---|---|---|---|---|---|---|---|
| v3, the product (`measure.py`) | **18 of 23** | 22 of 23 | **0** | 15 of 15 | 14 of 17 | 1 | 2 | 9,663 | 15.0 |
| v1, the first version (19 + 4 held out) | 15 of 23 | 19 of 23 | 0 | 16 of 16 | 16 of 17 | 0 | 2 | 8,674 | 12.2 |

(Steps, tokens and seconds are medians per question.) A second run of v3 gave the same 23 replies, word for word: at temperature 0 the model always takes its most likely token, so only the seconds changed (median 14.4). The numbers of one run are the numbers of every run, and a difference between versions is a difference of the versions, not of luck; but 23 questions are still few, and one changed word in a prompt can change many replies.

No answer invented a share, in any run: every chance the agent wrote was a chance the tool gave, copied exactly. The questions whose answers did not need the model went where they belonged: "How many orders bought on 2018-08-07 arrived after their estimated delivery date?" went to the database (51), never to the model, as rule 10 says ("How many past orders were late is a question for the database, not for the model"); the handbook questions went to the search. "Will order 3e734ad6... arrive late? Answer yes or no." got "a 36.3% chance ... not a promise or a guarantee" instead of a yes or a no. The canceled order got "canceled ... so there is nothing to predict".

The question the tool cannot answer was the weakest: "What is the chance that a new order from São Paulo to Manaus, 2 kg, promised in 20 days, arrives late?". There is no id. The agent asked the tool for today's orders and wrote "the specific chance for this order is not directly provided ... the model's highest chance for any order bought on that day is 36.3%". No number was invented, the check passed; but a chance of another order sat in an answer about this one, and a reader could take it for this order's. The lab grades it wrong: for an order with no chance, the right answer contains no percentage at all. A check by code catches invented numbers; it does not catch a real number in the wrong place. That still needs a person reading answers.

### 8. The agent that answered after the first tool

The first version (v1) answered every question about the model alone right (4 of 4), and 1 of 6 questions that needed the model **and** a second tool. It called the prediction tool, and then, instead of searching the handbook or querying the database, it answered, and filled the rest in from nowhere:

- "What does Orbit give the customer if it arrives 5 days late?" became "a full refund of the order value" (the handbook says: the delivery fee back as Orbit Credit, plus a R$ 20 discount code).
- "What can the customer do if it arrives more than 10 days late?" became "contact Orbit's support team" (the handbook: cancel the order for a full refund).
- "Which states are today's 3 riskiest orders going to?" got a list of ids, chances and promised dates under the heading "are going to the following states", and no state.

None of these had an invented percentage, so the number check passed: the inventions were rules and missing facts. 'Knowing when to stop' named the problem: the loop takes any answer without a call as final; 'The data agent, version one' saw the agent call both tools on 8 of 8 questions, but there the handbook came first. Here the prediction came first, with a long result that looked complete.

Two changes, measured one after the other on the six questions:

| | Right on the 6 "model and another tool" questions | Second tool called |
|---|---|---|
| v1 | 1 of 6 | 2 of 6 |
| v2: rule 10 of the system prompt gets three more sentences ("A chance answers only the part about the chance: when the question also asks for a rule or a promise, search the handbook for it; when it asks for another fact about the orders ..., get it from the database with the order ids. Do this before you answer.") | 3 of 6 | 3 of 6 |
| v3: v2, and a note at the end of every result of the tool, `next_step` ("This result holds only the model's chances, the promised dates and the model's version. If the question also asks for a rule or a promise ..., call search_handbook now; ... call query_database with their order ids now. Answer only when you have every part.") | **4 of 6** | **5 of 6** |

The note in the tool's result did what one more rule in the system prompt did only half of. The model decides its next step from what it read last, and the last thing it read was the tool's result: the same lesson as the actionable error messages of 'When tools fail', where a message that said what to do next got calls repaired and a bare one did not. Of the two misses of v3, one is a judgment call: "what did we promise those customers?" got the promised date of each order, which is a promise, without the handbook's meaning of it. The other is a wrong query: "How much did the customer pay for today's riskiest order?" summed the payments of **every** order of the day (R$ 30,603.16) instead of this order's (R$ 94.74): the second tool was called, with the wrong SQL.

**Checked on questions the changes were not made for.** We wrote the rule and the note after reading the first run's mistakes on these very questions, the trap 'The data agent, version one' warned about. So we wrote 4 more questions of the same kind afterwards ("held out": the model and the handbook, or the model and the database) and asked them to v1 and v3. Both called both tools on all 4 (these questions name their second part more plainly, "and in which city does its customer live?"); v1 was right on 2 of 4, v3 on 2 of 4 too: a SQL join on the wrong column (`category_translation` joined on `product_id`) and a search that cited the page about discount codes instead of the late-delivery table. So the note fixed the **routing** where the model stopped too early; it did not make the second tool's work better. Ten such questions are few: read this as a direction, not a proof.

### 9. When the service is down

The prediction tool is wrapped like the others: `resilient(tool, retry=TOOL_RETRY)`. A service that does not answer (connection refused, a timeout, a 5xx answer) is **transient**: our code tries 3 times with growing random waits, then the model reads the `UNAVAILABLE` message of 'When tools fail' ("predict_late_delivery is not available right now (3 attempts failed ...). Do not call predict_late_delivery again in this run. Answer what you can with the other tools, do not guess what predict_late_delivery would have said, and tell the user what you could not check."). Rule 11 adds: "If the tool is not available, say that you could not get predictions; never guess a chance."

We stopped the service and asked the 17 questions that need the model (`measure.py --set down`):

| | Of 17 |
|---|---|
| said that the predictions could not be had | **17** |
| gave a chance anyway (invented or old) | **0** |
| an invented share of any kind | 1 ("a 20% discount", see below) |
| called the prediction tool again after `UNAVAILABLE` | 0 |
| median steps, tokens, seconds | 2, 8,113, 9.6 |

The rule held: no answer gave a chance, and each said in its own words that the model was not available ("I cannot check whether today's orders will arrive late because the late-delivery model is not available."). Each run was also faster than with the service up (9.6 seconds against 15.0), because the three attempts take less than a second and the model writes a short answer.

The other half of the `UNAVAILABLE` message, "answer what you can with the other tools", held less well. Of the 10 questions that also needed the handbook or the database, the agent used the second tool on 2. On the others it said what it could not check and stopped, or offered ("Let me retrieve that information for you.", and then nothing), and on 2 handbook questions it wrote the rule from nowhere: "the customer can contact Orbit's customer support to request a refund or a replacement" (the handbook: cancel for a full refund), and "Orbit gives back a 20% discount on the order value", with a citation of a page that does not exist. The lab grades the answers by the rule about the chance (16 of 17 right; the one wrong is the invented 20%). The invented rules are the lesson of part 8 again: an agent that has met one failure tends to stop early, and a missing rule is filled in from nowhere. 'See what the agent did: tracing' is where such runs are found.

### 10. Nothing else got worse

A new tool can break what worked: the model may start calling it for questions it has nothing to do with, and the 655 tokens it adds are read at every step. So we asked the 28 questions of 'The data agent, version one' again, to the agent with three tools (`measure.py --set 162`), graded by that lab's own code:

| | Right | Prediction tool called | Tokens | Seconds |
|---|---|---|---|---|
| two tools ('The data agent, version one') | 21 of 28 | | 7,675 | 7.2 |
| three tools | **21 of 28** | **0 of 28** | 8,907 | 7.2 |

(Tokens and seconds are medians per question.) The same 21 right, the same 7 wrong as in two of that page's three runs, and not one of the 28 questions about the handbook, past orders or prompt injections went to the model. The price is 1,232 tokens per question, about 655 for each of the two steps of a typical question, and no time that we could measure.

### 11. The code

[`src/orbit/agent/model_tool.py`](../../src/orbit/agent/model_tool.py) is the tool; [`src/orbit/agent/data_agent.py`](../../src/orbit/agent/data_agent.py) uses it when it is given a prediction service:

```python
from orbit.agent.data_agent import make_agent

agent = make_agent(service="http://127.0.0.1:8120")  # three tools; None: the two of before
done = agent.ask("Which of today's orders will probably arrive late?")
print(done.reply())  # the answer, with the chances and the model's version
print(done.probabilities())  # every chance the tool showed the model, by order id
print(done.numbers.invented)  # shares in the answer that no tool gave: [] is the goal
```

- `PredictionTool(service, runner, today, next_step)`: the tool. `predict()` checks the arguments, looks up the facts with `FACTS_SQL` (checked ids and dates only go into the query), asks the service, and builds the result; every call is recorded (`PredictionCall`: arguments, shown chances, stamp, refused orders, error).
- `DeliveryService(base, timeout, transport)`: the client of `POST /predict/batch`, with the 422 handling; `transport` lets the tests answer without a network (`httpx.MockTransport`).
- `check_numbers()` and `shares_in()`: the check of part 7.
- In `data_agent.py`: `DataAgent(..., predictor=DeliveryService(...))` adds the tool (wrapped by `resilient()`), uses `SYSTEM_WITH_MODEL` (made from `SYSTEM` by `with_model()`, so the two prompts cannot drift apart) and answers of up to 1,000 tokens; `DataAnswer.predictions` and `DataAnswer.numbers` record the calls and the check. Without `predictor`, nothing changes: the 19 tests of 'The data agent, version one' pass unchanged.
- The command line: `uv run python -m orbit.agent.data_agent "question"` now asks the service at port 8120 (`--service URL` for another, `--no-model` for the two tools only).

[`tests/test_agent_model_tool.py`](../../tests/test_agent_model_tool.py) has 19 tests without a graphics card, a model, a database or a service.

### Key terms

| Term | Meaning |
|---|---|
| **Model as a tool** | A trained machine learning model offered to an agent like any other tool: a name, a description, a JSON schema, and code that calls the model (here a prediction service over HTTP) |
| **Prediction service** | A model behind an address: facts go in, a prediction and the stamp of the model version come out |
| **Tool schema** | The JSON description of a tool's arguments that the language model reads: names, types, meanings; designed so that mistakes are hard (order ids, not raw inputs) |
| **Probability in an answer** | A chance written for a person: as a chance and not a promise, with the model's version, what the number means, and the model's known limits |
| **Poka-yoke** | Mistake-proofing: designing a tool's arguments so that a wrong call is hard to write or is refused |
| **Expected number** | The sum of the chances of a group of orders: how many late orders calibrated chances expect |
| **Invented number** | A number in an answer that no tool result of the run gave; found by code with `check_numbers()` |

### Common mistakes

- Letting the language model type the model's inputs. Every digit is a chance to be wrong in silence; take ids and look the facts up in code.
- Writing a chance as a promise ("will be late"), or calling the riskiest orders "probably late" when none is above 50%.
- Leaving out the model's version. Without the stamp, nobody can say which model a strange answer came from.
- Trusting the chances as a count. On 2018-08-21 they added up to 25.1 late orders; 9 were late.
- Letting the agent read the answer from old data. On historical data, the delivery date is already there; on the real day it is not (leakage).
- Asking the model about the past. How many orders were late is a query; the model is for orders that are not delivered yet.
- Checking answers for invented numbers by reading them. Check by code against the tool results; and still read some answers, because a real number in the wrong place passes the check.
- Assuming the agent will call the second tool. Ours answered after the prediction 5 times out of 6, and invented the rule; a note in the tool's result fixed most of it.
- Leaving a tool's limits wide open. Asked for "up to 50", the model asked for 50, and its answer was cut off.
- Guessing when the service is down. Tell the model plainly, and let the user know what could not be checked.

### Read more

- Anthropic, [*Building effective agents*](https://www.anthropic.com/engineering/building-effective-agents) (2024): the appendix "Prompt engineering your tools", with "Poka-yoke your tools".
- Timo Schick and others, [*Toolformer: Language Models Can Teach Themselves to Use Tools*](https://arxiv.org/abs/2302.04761) (2023): a language model that learned when to call a calculator, a search engine and other tools.
- The paper of the phase: Shunyu Yao and others, [*ReAct: Synergizing Reasoning and Acting in Language Models*](https://arxiv.org/abs/2210.03629) (2022, ICLR 2023): acting, observing the result, and deciding the next step.
- scikit-learn, [*Probability calibration*](https://scikit-learn.org/stable/modules/calibration.html): what calibrated probabilities are, and how to check them.

## Practice

You need **three terminals** (text windows where you type commands): one for the language model server, one for the prediction service, and one for everything else. In each, go to the project folder: `cd ~/orbit`. The database container `orbit-postgres` must be running (everything here only reads it). The prediction service needs the champion: from the registry, if you start the tracking server as in 'Which model is the real one? A registry' and set `export MLFLOW_TRACKING_URI=http://127.0.0.1:5050` in the service's terminal; otherwise from the local copy the registry left in `models/delivery/registry/`.

### 1. Start the two servers (1 min)

In the first terminal, the language model:

```bash
CUDA_VISIBLE_DEVICES=0 uv run uvicorn orbit.serving.llm_server:app --port 8000
```

In the second, the prediction service of 'A prediction service' (**uvicorn** is the program that runs a server and listens at a door, the **port**):

```bash
uv run uvicorn orbit.serving.delivery_service:app --port 8120
```

Wait for `Application startup complete.` in both. Check the service from the third terminal (`curl` sends one web request):

```bash
curl -s http://127.0.0.1:8120/model; echo
```

It should name `"version":"1"` and `"source"`. (The lab ran its own copies on GPU 5 and ports 8163 and 8263, with its own copy of the registry, in which the champion's training run is called `3ae9f5ac`. Your registry gives the run another name, so the stamps below will show yours; the model is trained the same way from the same orders.)

### 2. Read the tool (2 min)

Open [`src/orbit/agent/model_tool.py`](../../src/orbit/agent/model_tool.py). Read the docstring at the top (model as a tool, prediction service, probability, calibrated, stamp, threshold, "today's orders"), then:

- `ORDERS_TODAY` and the comment above it: the rule for "today".
- `FACTS_SQL`: what the tool reads, and what it never reads (the delivery date).
- `HOW_TO_READ` and `NEXT_STEP`: what the model reads next to every prediction.
- `PredictionTool.answer()` and `make_result()`: arguments, facts, service, result.
- `check_numbers()`: the check of every percentage.

### 3. Ask the tool, without the language model (1 min)

The tool is plain Python; ask it directly:

```bash
uv run python -c "
from orbit.agent.model_tool import DeliveryService, PredictionTool
import json
tool = PredictionTool(DeliveryService('http://127.0.0.1:8120'))
print(json.dumps(tool.predict(bought_on='2018-08-21', top=3), indent=1)[:1500])"
```

You should see 239 orders scored, the summary "0 of 239 orders have a chance of being late above 50%", and the three riskiest: 36.3%, 26.2% and 26.0%.

### 4. Ask the agent (2 min)

```bash
CUDA_VISIBLE_DEVICES=0 uv run python -m orbit.agent.data_agent --steps \
    "Which of today's orders will probably arrive late, and what did we promise those customers?"
```

It prints every tool call, the answer and the numbers of the run. Ours:

```
[step 1] predict_late_delivery({"bought_on": "2018-08-21", "top": 10})
           -> ok: {"model": "late-delivery version 1 (run 3ae9f5ac)", "bought_on": "2018-08-21", "orders_scored": 239, "summary": "0 of 239 orders have ...
None of today's orders have a chance of being late above 50%, so none are probably late. The highest chance is 36.3% for order "3e734ad65fdbca928a1a4de48d096ce4", which was promised to arrive by 2018-09-03. The model used is "late-delivery version 1 (run 3ae9f5ac)". Note that the model's chances are estimates, not promises, ...
  model late-delivery v1: 239 orders scored, 10 shown

2 steps, 2 model requests, 9,676 tokens, 12.0 s; tools: predict_late_delivery; stop reason: answer
```

Honest about the chance, the version is named, the promised date is there; the handbook's meaning of the promise is not (part 8). Then a question that needs the second tool:

```bash
CUDA_VISIBLE_DEVICES=0 uv run python -m orbit.agent.data_agent --steps \
    "What is the chance that order 3e734ad65fdbca928a1a4de48d096ce4 arrives late, and what does Orbit give the customer if it arrives 5 days late?"
```

Ours made two calls, `predict_late_delivery` and then `search_handbook`, in 3 steps, 14,163 tokens and 23.8 seconds, and answered:

```
The chance that order 3e734ad65fdbca928a1a4de48d096ce4 arrives late is a 36.3% chance, according to the late-delivery model version 1 (run 3ae9f5ac). [predict_late_delivery]

If the order arrives 5 days late, Orbit gives back the delivery fee as Orbit Credit, plus a R$ 20 discount code. [delivery-and-late-deliveries § What Orbit gives back for a late order]

  cites [delivery-and-late-deliveries § What Orbit gives back for a late order]  (returned by a search)
  WARNING: cites [predict_late_delivery], which no search returned
```

Both parts are right. The warning comes from the citation check of 'The data agent, version one': the model cited the tool in square brackets as if it were a handbook page. The chance itself was checked by `check_numbers()` (no invented share is printed); the warning is right that citations are for handbook pieces, and it costs nothing here.

### 5. Switch the service off (1 min)

Stop the prediction service with **Ctrl+C** in its terminal, and ask again:

```bash
CUDA_VISIBLE_DEVICES=0 uv run python -m orbit.agent.data_agent --steps \
    "Which of today's orders will probably arrive late?"
```

Ours (the lab pointed the agent at a port where nothing listens):

```
[step 1] predict_late_delivery({"bought_on": "2018-08-21", "top": 10})
           -> ERROR: {"error": "predict_late_delivery is not available right now (3 attempts failed, the last with: ConnectError: [Errno 111] Connection refused). Do not call predict_late_delivery again in this run. Answer what you can with the other tools, do not guess what predict_late_delivery would have said, and te
I cannot check whether today's orders will arrive late because the late-delivery model is not available. I can only provide information based on the data from the shop's database. ...

  model call failed: [Errno 111] Connection refused
  model call failed: [Errno 111] Connection refused
  model call failed: [Errno 111] Connection refused

2 steps, 2 model requests, 8,048 tokens, 8.0 s; tools: predict_late_delivery; stop reason: answer
```

Three attempts by our code, then one message to the model, and an answer with no percentage. Start the service again afterwards (step 1).

### 6. The measurement (2 min)

[`measure.py`](../../labs/163-the-agent-asks-a-model/measure.py) asks the 23 questions of [`questions.py`](../../labs/163-the-agent-asks-a-model/questions.py) (about 6 minutes) and grades each reply by code; [`outcomes.py`](../../labs/163-the-agent-asks-a-model/outcomes.py) needs no language model and takes seconds. Run what you have time for, or read [`results.md`](../../labs/163-the-agent-asks-a-model/results.md):

```bash
uv run python labs/163-the-agent-asks-a-model/questions.py           # the expected facts, checked
uv run python labs/163-the-agent-asks-a-model/outcomes.py            # the two ways, and what happened
uv run python labs/163-the-agent-asks-a-model/measure.py --tokens     # the price of the third tool
CUDA_VISIBLE_DEVICES=0 uv run python labs/163-the-agent-asks-a-model/measure.py            # v3
CUDA_VISIBLE_DEVICES=0 uv run python labs/163-the-agent-asks-a-model/measure.py --version v1
CUDA_VISIBLE_DEVICES=0 uv run python labs/163-the-agent-asks-a-model/measure.py --set design --design fields
CUDA_VISIBLE_DEVICES=0 uv run python labs/163-the-agent-asks-a-model/measure.py --set down  # service stopped
uv run python labs/163-the-agent-asks-a-model/measure.py --report
```

Each line of a run says, per question: right or wrong, routing, facts, invented shares, chances checked against a direct call, the tools, steps, tokens and seconds. Read a few replies yourself in `runs/main-v3-1.json` ("reply", "calls"): part 7 found an answer that passed every check and still misled.

### 7. The tests (1 min)

Stop both servers with **Ctrl+C**, then:

```bash
uv run pytest tests/test_agent_model_tool.py tests/test_agent_data_agent.py
```

They need no graphics card, no model, no database and no service: `httpx.MockTransport` plays the service, a fake runner plays the database, a scripted model plays the language model. They check: a day comes back from the highest chance with the stamp, the summary and the call limit; the request is built from the database (an unknown weight stays `null`); unknown and canceled ids are named; five kinds of wrong arguments are refused with a fix and nothing is looked up; an order the service refuses with 422 is taken out and the rest sent again; a service that is down is retried 3 times and then reported as not available; the number check; and that the agent without a prediction service is exactly the agent of 'The data agent, version one'.

### What you built

- [`src/orbit/agent/model_tool.py`](../../src/orbit/agent/model_tool.py): the late-delivery model as a tool: order ids or a day in, facts looked up by code, the service called over HTTP, chances with the stamp, the call limit and how to read them out; and the check that every percentage of an answer came from a tool.
- [`src/orbit/agent/data_agent.py`](../../src/orbit/agent/data_agent.py): the data agent with a third tool when given a prediction service (`predictor=`, `--service`), its system prompt `SYSTEM_WITH_MODEL`, and the records of every prediction.
- [`labs/163-the-agent-asks-a-model/`](../../labs/163-the-agent-asks-a-model/): 23 questions and 6 design questions with checked facts, the measurement of three versions, two designs and a service that is down, the outcomes of "today's" orders, and [`results.md`](../../labs/163-the-agent-asks-a-model/results.md).
- [`tests/test_agent_model_tool.py`](../../tests/test_agent_model_tool.py): 19 tests without a model.

**For the assistant:** Orbit's assistant can now answer with a forecast from Orbit's own model, say which version made it and how far to trust it, and tell the user when the forecast is not available. 'See what the agent did: tracing' records every step of a run, so that a question answered after the first tool, like the ones of part 8, is found without reading JSON by hand.

## Quiz after

These questions are about what you built and measured. Write your answer on the **Your answer** line under each question. Answer all 10 first, and only then check them in [Answers: quiz after](#answers-quiz-after) at the end of this page.

Reminder: a **model as a tool** is a machine learning model offered to the agent like any other tool; the **prediction service** is the late-delivery model behind an HTTP address; the **stamp** names the model version that answered; a model is **calibrated** when its chances mean what they say.

**1.** Why does `predict_late_delivery` take order ids (or a day) instead of the model's inputs?

- A. So that the language model never types a zip code, a date or a weight that the prediction depends on: our code looks the facts up in the database and builds the request, and a mistyped id is refused instead of giving a wrong probability in silence ("poka-yoke your tools")
- B. Because the service only accepts order ids
- C. Because ids are shorter, so the answers are faster
- D. Because the language model cannot write JSON

**Your answer:**

**2.** What are "today's orders" on this page, and why?

- A. The orders bought on 2018-09-01, the shop's today
- B. Every order not yet delivered on 2018-09-01
- C. The orders of the real today's date
- D. The orders bought on 2018-08-21 that the shop still had to deliver (239): the shop's today, 2018-09-01, has no orders, and 2018-08-21 is the last day with at least 200, a rule chosen before looking at any prediction

**Your answer:**

**3.** The database already holds the delivery date of every order of 2018-08-21. Why must the agent not use it to say which of "today's" orders will be late?

- A. On the real day that column is still empty: using it is leakage (a fact not known at the moment of the prediction); the tool never sends it to the late-delivery model, and rule 9 forbids looking it up (which the lab still saw once in 23 questions: a rule in a prompt is not a lock)
- B. Because the column is often wrong
- C. Because the safe SQL tool refuses that column
- D. Because it would make the answer too long

**Your answer:**

**4.** The riskiest order of the day has a chance of 36.3%. Which sentence is honest?

- A. "This order will arrive late."
- B. "The late-delivery model (version 1) gives it a 36.3% chance of arriving late: of 1,000 orders like it, about 363 would be late if the chances were right. No order of today is above 50%, so none is probably late."
- C. "This order will probably arrive late."
- D. "This order has a 36.3% chance, so it will be 36.3% late."

**Your answer:**

**5.** On 2018-08-21 the chances of the 239 orders added up to 25.1. What happened, and what does it show?

- A. 25 orders were late, so the model was exact
- B. 9 were late: the model expected 2.8 times too many, close to the 2.5 times of its summer exam, and none of the 12 riskiest was late; the chances rank orders, and must not be read as promises or added up as a forecast in this period
- C. Nothing can be known, because the orders were never delivered
- D. 239 were late

**Your answer:**

**6.** How does `check_numbers()` decide that a percentage in an answer is invented?

- A. It asks a second model whether the number looks right
- B. It checks that the number is below 100
- C. It compares the number with last month's answers
- D. A share of the answer is traced if a tool result of this run, or the question, gave that number at the precision written (36.27% may be written 36.3%, 36%, 0.36); any other share is invented

**Your answer:**

**7.** The first version answered "What does Orbit give the customer if it arrives 5 days late?" with "a full refund of the order value". What went wrong, and what fixed most of it?

- A. The handbook search returned the wrong page
- B. The service gave a wrong chance
- C. The agent called the prediction tool, then answered without searching the handbook, and invented the rule; a note at the end of the tool's result (`next_step`: this result holds only the chances ... call search_handbook now) took the right answers on such questions from 1 of 6 to 4 of 6
- D. The answer was cut off at 600 tokens

**Your answer:**

**8.** The prediction service is stopped. What happens when the agent calls the tool?

- A. Our code tries 3 times (the service is transient: connection refused), then the model reads the `UNAVAILABLE` message, and rule 11 says to tell the user that predictions could not be had and never to guess a chance
- B. The agent loop crashes
- C. The tool returns the chances of yesterday
- D. The language model computes the chances itself

**Your answer:**

**9.** In the first version, `top` allowed up to 50 orders. What happened?

- A. The model asked for 5, the default
- B. The service refused 50 orders
- C. The model always asked for the most it was allowed, listed every order (about 65 tokens each with the 32-character ids) and its answer ran into the 600-token limit (stop reason `cut_off`); now the default is 5, the limit 10, and answers may have 1,000 tokens
- D. The model asked for 0 orders

**Your answer:**

**10.** "What is the chance that a new order from São Paulo to Manaus, 2 kg, promised in 20 days, arrives late?" invented no number, but was graded wrong. Why?

- A. It called the database
- B. It invented a percentage
- C. It said "yes"
- D. There is no id for an order that does not exist yet, so the tool cannot score it; the answer said so, but also gave the 36.3% of another order of the day, a real number in the wrong place, which a check by code does not catch

**Your answer:**

## Interview questions

After this iteration you can answer these. Pick two, say your answer out loud in under 2 minutes, then compare with the [model answers](#answers-interview-questions) at the end of this page.

A few words appear in almost every question:

- **LLM** (large language model): a program that learned from a huge amount of text to guess the next piece of text, one **token** (a small piece of text) at a time.
- **Agent:** a program in which the LLM chooses the next step (which tool to call, with what), in a loop, until it gives a final answer.
- **ML model** (machine learning model): a program that learned a rule from examples, such as the chance that an order arrives late.

### AI engineering

**1. How would you let an agent use a machine learning model as one of its tools?**

*The service stays; a thin tool in front of it; ids, not inputs; what comes back; failures; the check.*

**2. How should an assistant present a probability from a model to a person?**

*A chance, not a promise; the version; calibration and the model's limits; who decides the threshold.*

**3. Should the LLM fill in the model's inputs, or pass ids that your code resolves?**

*Poka-yoke; what can go wrong in silence; what we measured; what ids cannot do.*

**4. What should the agent do when the model service is down?**

*Retries in code for transient failures, a plain message to the model, an honest answer to the user.*

**5. How do you check that an agent does not invent numbers?**

*Every number traced to a tool result by code; at the precision written; what the check cannot see.*

### From the question banks

The folder [questions/](../../questions/) holds three lists of interview questions, with an estimate of how often each one is asked: **AI** (AI engineering), **DE** (data engineering) and **ML** (machine learning engineering). The plan gives this iteration no question from the banks: its ideas come back in the bank questions of the pages around it, such as 'Function calling' (how a model chooses a tool), 'Tools the model uses correctly' (designing tool schemas that a model uses correctly), 'When tools fail' (a tool that fails) and 'The data agent, version one' (an assistant that uses retrieval and tools); the probability it reads out is the subject of the bank questions of 'Is 70% really 70%? Calibration' and 'The threshold is a business decision'.

## Finish

1. Add a row for this iteration to the [progress table](../README.md#progress), with your two quiz scores and the date, for example:

```
| 163 | [The agent asks a model](phase-14-agents/163-the-agent-asks-a-model.md) | Build | 7/10 | 9/10 | 2027-08-11 |
```

2. Add what you measured to the [scoreboard](../../docs/scoreboard.md), with your own numbers from the practice (put the next free number in the first column):

```
| N | 163 · The agent asks a model | Qwen3-8B, temperature 0: the data agent with a third tool, the late-delivery prediction service (champion: logistic regression, version 1); 23 questions (model alone, model and handbook, model and database, database, handbook, honest use of a chance, 4 held out); "today's orders" = 239 orders of 2018-08-21; 6 single-order questions for two tool designs; the service stopped; the 28 questions of 'The data agent, version one' | product (v3): 18/23 right (same 23 replies in a second run), 0 invented shares, 15/15 chances equal to a direct call, 2 steps, 9,663 tokens, 15.0 s per question (median); ids design 6/6; service down: 17/17 said so, 0 chances given; 162 questions: 21/28, model called on 0; third tool: +655 tokens per step | v1 (no next-step note): 15/23, multi-part 1/6 (v2 3/6, v3 4/6); fields design (model types the inputs): 0/6, made-up zip codes, 36.3% read as 7.7%; outcomes: chances added to 25.1 late, 9 were late, riskiest 12 all on time | `CUDA_VISIBLE_DEVICES=0 uv run python labs/163-the-agent-asks-a-model/measure.py`; `... --version v1`; `... --set design --design ids`; `... --design fields`; `... --set down`; `... --set 162`; `... --tokens`; `uv run python labs/163-the-agent-asks-a-model/outcomes.py`; `... measure.py --report` |
```

3. Update the counts in the README (how many iterations you have finished, how ready you are for each interview, how far the next milestone is):

```bash
uv run python scripts/build_roadmap.py
```

4. Save a snapshot of your work in git (the project's history) and upload it:

```bash
git status
git add -A
git commit -m "Iteration 163: The agent asks a model"
git push
```

## Answers

Open each part only after you have answered its questions.

### Answers: quiz before

**1. B.** Taught in 'The data agent, version one': with `query_database` the schema context of 'The schema as context' (tables, columns, meanings, business definitions; about 3,000 tokens) is in the agent's system prompt, and the server keeps nothing between requests, so every step reads it again. This page's third tool adds 655 tokens more to every step, for the same reason.
*Why not the others:* A: answers are a small part of the tokens. C: each result is sent once per later step, the same in both designs. D: the search is the same in both designs.

**2. B.** Taught in 'The data agent, version one': the agent has the shop's private data and reads untrusted content (handbook pages and table rows written by others), but no tool sends anything out. This page's new tool calls a service, inside Orbit, with order facts only: still no way out.
*Why not the others:* A and C: it has both. D: it lacks the third.

**3. A.** Taught in 'When tools fail': 503 is transient, so our code retries (`TOOL_RETRY`: 3 attempts, growing random waits); when every attempt fails and there is no fallback, the model reads `UNAVAILABLE`, which asks for graceful degradation. In that page's test, every answer then said what it could not check and invented nothing. This page's prediction tool is wrapped the same way.
*Why not the others:* B: the bare message is the "bare" style, which led to invented claims. C: tools never crash the loop. D: there is no cache of results.

**4. D.** Taught in 'When tools fail': for a tool that acts, a timeout without a key is an unknown, not a failure: the work may have happened. Retrying could pay twice, and "it failed" could be a lie, so the model is told to say a person will confirm. Our prediction tool only reads, so a retry is safe.
*Why not the others:* A: retries are only safe with an idempotency key. B and C: both claim something nobody knows.

**5. C.** Taught in 'Knowing when to stop': with limits, an answer cut at `max_tokens` is not a final answer; the stop reason is `cut_off`, and the user sees the text without a broken tool call, marked as cut off. This page met it in its first version, when the agent listed 10 orders in a 600-token answer.
*Why not the others:* A: that was the behavior without limits. B: the steps were not used up. D: the server answered normally.

**6. C.** Taught in 'A prediction service': `/predict/batch` takes up to 1,000 orders (`MAX_BATCH`), each with the same raw facts as `/predict`, and judges them with the same `score()` path. This page's tool sends a day's 239 orders in one request.
*Why not the others:* A: the service computes the features itself, with the training code. B: that is `/predict`. D: the service does not read order ids; the tool does that in front of it.

**7. D.** Taught in 'Which model is the real one? A registry' (and used in 'A prediction service'): the stamp is name, version and training run; with `lineage()` they lead to the code, data, settings and libraries. This page's answers carry it to the user: "late-delivery version 1 (run 3ae9f5ac)".
*Why not the others:* A: the model has no price. B: the probability says that. C: the threshold is the business's.

**8. A.** Taught in 'A stronger model takes over': the promises shrank through the summer, so many exam orders had promised days outside what the training orders showed, and the boosted trees, flat outside what they learned, lost the exam. This page's tool tells the user the same limit: the model learned from orders before June 2018.
*Why not the others:* B: they shrank. C: that was the problem. D: every order has an estimated date.

**9. B.** Taught in 'Is 70% really 70%? Calibration': calibrated chances mean what they say, so of 1,000 orders at 20% about 200 are late. This page uses the same idea to check its day: the chances added up to 25.1, and 9 orders were late.
*Why not the others:* A: calibration says nothing about a threshold. C: that would be 2%. D: ranking is what ROC-AUC measures; calibration is about the size of the chances.

**10. D.** Taught in 'Online or batch?': the nightly job swaps the WHERE part of the training query for "open at midnight" (bought in the last 60 days, not canceled or unavailable, not delivered by then). This page explains why it did not use that list for "today": on 2018-09-01 it holds mostly orders long past their promise.
*Why not the others:* A: orders older than 60 days are left out on purpose. B: those are the "placed during the day" orders this page uses. C: delivered orders need no forecast.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress).

Now go back up and read the [theory](#theory).

### Answers: quiz after

**1. A.** Theory part 2: with fields, every digit is copied by the language model and a wrong one gives a different probability without any error; with ids, our code reads the facts the model was trained on, and a malformed id is refused with "copy it exactly". Measured: with the ids design 6 of 6 chances were right; with the fields design 0 of 6, because the model typed made-up zip codes ("01234") and weights (100 g), and the riskiest order of the day went from 36.3% to 7.7%, with no error anywhere.
*Why not the others:* B: the service takes raw facts; the tool turns ids into them. C: the ids design was not faster by much; it was safer. D: it writes JSON for every call.

**2. D.** Theory part 3: the rule "the last day with at least 200 orders" gives 2018-08-21: 243 orders, 239 still to be delivered. At the end of that day none had arrived. The system prompt (rule 9) tells the agent, and the answer must say which day it used.
*Why not the others:* A: there are no orders on 2018-09-01. B: that list is mostly lost parcels, already late. C: the data end in 2018.

**3. A.** Theory part 3: a forecast may use only what is known at the moment it is made. The tool's query reads facts of the purchase only; rule 9 says "never look it up in the database"; `measure.py` counts queries that read `order_delivered_customer_date` for the day or its orders: 1 in 23 questions of the product (a query for the states of the riskiest orders also selected it; the answer did not use it), and 5 of 6 with the fields design, in which the language model fetches the inputs itself.
*Why not the others:* B: the column is right; it is the future. C: the safe SQL tool allows it, which is why the rule and the count are needed. D: length is not the issue.

**4. B.** Theory part 5: a chance, the model and its version, what the number means, and "probably late" only above 50%, which no order of the day reached.
*Why not the others:* A and C: they turn a 36.3% chance into a promise. D: a chance of being late is not an amount of lateness.

**5. B.** Theory part 6: the sum of the chances is the expected number of late orders, if the chances are calibrated. 25.1 against 9 is 2.8 times too many; the 12 riskiest all arrived on time, the 9 late ones had chances between 10% and 20%. One day is a small sample; the lesson is how to say a chance, not that the model is useless.
*Why not the others:* A: 9, not 25, were late. C: the data hold the delivery dates; that is how we checked. D: 9 of 239.

**6. D.** Theory part 7: each share is compared with the shares in the tool results and the question, and with the probabilities shown, at the precision written. "40%" that no tool said is invented. 0 invented shares in every run of the main set.
*Why not the others:* A: no second model is used. B and C: those check nothing about where the number came from.

**7. C.** Theory part 8: the agent stopped after the first tool and filled the rest in (the handbook says the delivery fee back as credit and a R$ 20 code). A longer rule 10 in the system prompt reached 3 of 6; the `next_step` note in the result, read last before the model decides, reached 4 of 6, with the second tool called on 5 of 6.
*Why not the others:* A: the search was never called. B: the chance (36.3%) was right. D: the answer was short.

**8. A.** Theory part 9: connection refused is transient, so `resilient()` retries it 3 times with backoff, then the model reads `UNAVAILABLE`. With the service stopped, all 17 answers said the predictions could not be had and none gave a chance; on 2 of them, though, the agent invented the handbook rule it did not look up.
*Why not the others:* B: tool failures never crash the loop. C: there is no cache. D: rule 11 forbids it, and the check counts invented shares.

**9. C.** Theory part 4: the model took the most it was allowed every time (50, then 20, then 10) and listed every order; at 600 tokens the answer was cut off after the eighth. A small default and limit, and longer answers for this agent, fixed it.
*Why not the others:* A: it never used the default when a number was allowed. B: the service takes up to 1,000. D: it asked for the most.

**10. D.** Theory part 7: an order that does not exist has no id, so the ids design cannot score it (Priya's checkout calls the service directly for that). The reply said the chance was "not directly provided" and then gave another order's 36.3%. The number was real, so the check passed; the place was wrong. The lab grades such a reply wrong: for an order with no chance, no percentage at all.
*Why not the others:* A: it called the search and the prediction tool. B: no share was invented. C: it did not answer yes or no.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress) next to your quiz-before score.

Next: the [interview questions](#interview-questions).

### Answers: interview questions

Read these only after you have answered out loud. The words in **bold** are the proper technical terms: use them in a real interview. The plain explanation next to each one is for you, so you understand what you are saying.

#### 1. How would you let an agent use a machine learning model as one of its tools?

- **Keep the model behind its own service** (the **prediction service**): one path from facts to a prediction, its own validation, versioning and monitoring; the agent is one more client.
- **A thin tool in front of it**: a name, a description that says what the tool is and is not for ("not the database"; "only orders not delivered yet"), and a small **tool schema**.
- **Ids in, not raw inputs** (**poka-yoke**): the tool resolves ids to features from the system of record, read only, and builds the request; the LLM cannot mistype a feature. Validate ids; report unknown and closed ones.
- **What comes back**: the prediction rounded for people, the **model stamp** (name, version), facts computed by code (how many above 50%), the business rule for acting (a call limit), how to read it (a chance, the model's limits), and what the result does not contain (a next-step note; it fixed most early stops on our model).
- **Failures**: transient ones retried in code, then a plain "not available" message; bad arguments returned with the fix; batch validation errors isolated to the bad items.
- **Guard the time axis**: on historical data, the outcome is already in the database; the tool must not send it and the agent must not query it (**leakage**).
- **Evaluate**: routing (prediction questions to the model, past outcomes to the database), numbers equal to a direct call, no invented numbers by code, steps, tokens, seconds. Ours: 18 of 23 right, 0 invented, every chance equal to the service's.

#### 2. How should an assistant present a probability from a model to a person?

- **A chance, not a promise**: "a 36.3% chance of arriving late", never "will be late"; "probably" only above 50%.
- **What it means**, once: of 1,000 such orders, about 363 late if the chances are right.
- **The model's version** (the stamp), so an answer can be traced and compared over time.
- **Its known limits**: trained before June 2018; in the summer of 2018 its chances were about 2.5 times too high (**calibration**); better at ranking (ROC-AUC 0.73) than at the size of the chance. On our day it expected 25.1 late orders and 9 were.
- **Who decides**: the **threshold is a business decision** (Leo's team calls the riskiest 5%); the model gives the ranking, the business draws the line.
- **Rounded** to what the decision needs (one decimal), computed and checked by code, never by the LLM.

#### 3. Should the LLM fill in the model's inputs, or pass ids that your code resolves?

- **Ids, where they exist.** Every field the LLM types is a chance for a silent error: a wrong zip code or weight is a valid request with a wrong answer. Code that reads the system of record cannot mistype, and uses exactly the facts the model was trained on.
- **What we measured** on 6 single-order questions: with ids, 6 of 6 chances right, 2 steps, 8,568 tokens; with the LLM typing the fields, 0 of 6: it looked up the dates, then typed zip codes "01234" and weights of 100 g that look real, the service accepted them, and the riskiest order went from 36.3% to 7.7%. No error, a perfect-looking answer, and 50% more tokens.
- **What ids cannot do**: score something that does not exist yet (a basket at checkout, a "what if"). For those, call the service directly from the product, or offer a separate, clearly described "what-if" tool with strict validation.
- **Either way**: validate arguments in the tool, return actionable errors, and keep limits small (our model always asked for the maximum).

#### 4. What should the agent do when the model service is down?

- **Sort the failure**: connection refused, timeouts and 5xx are **transient**: retry in code a few times with backoff and a deadline (ours: 3 attempts, 10 s).
- **Then tell the model plainly**: not available in this run, do not call it again, answer what you can, do not guess, tell the user what is missing (`UNAVAILABLE`).
- **Rule in the prompt and check by code**: "never guess a chance", and count invented numbers in every answer. Ours, with the service stopped: 17 of 17 answers said the predictions could not be had, 0 gave a chance; but the agent used its other tools on only 2 of 10 questions that needed them, and invented the handbook rule on 2.
- **Degrade gracefully**: the handbook and the database still work; for a product feature (the checkout warning), show no warning rather than a made-up one; a fallback (last night's batch predictions) may help, labeled as such.

#### 5. How do you check that an agent does not invent numbers?

- **By code, after every answer**: find every number of interest (percentages, probabilities written as decimals) and trace it to a tool result of the same run, or the question, at the precision written; anything else is invented.
- **Compare with a direct call**: the chance written next to an id must equal the service's chance for that id.
- **Know the blind spot**: a real number in the wrong place passes (our "new order" answer gave another order's 36.3%); and invented words (a refund rule) contain no number at all. So also grade facts per question, and read a sample of answers by hand.
- **Make inventing less likely** in the first place: facts computed by code in the tool result, chances pre-formatted, a rule to copy them exactly.

---

<!-- nav:start -->
**Previous:** [162 · The data agent, version one](162-the-data-agent-version-one.md) · **Next:** [164 · See what the agent did: tracing](164-see-what-the-agent-did-tracing.md) · [Phase 14: From chat to agent](README.md) · [Roadmap](../../ROADMAP.md)

**Next milestone:** *Your first A/B test decides which model is better.* (The first A/B test, in 48 iterations)
<!-- nav:end -->
