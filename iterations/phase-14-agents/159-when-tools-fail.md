# 159 · When tools fail

`AI` · `Build` · [Phase 14: From chat to agent](README.md) · 30 minutes

**Goal:** make the agent survive tools that fail. Sort every failure of a tool (a timeout, an error it raises, an error it returns, a result with nothing in it) into one of a few kinds, and give each kind one action: try again, try something else, or tell the user. Measure on our model how often it repairs a call after a helpful error message and after a bare one, and whether asking it to reflect helps. Then make a made-up refund tool safe: watch a timeout turn one refund into four, and stop it with an idempotency key. Finally, switch the handbook search off and see what the user gets.

**You will learn:** the four ways a tool fails and the two kinds of failure behind them (transient and permanent); who should retry, our code or the model, and what each costs; error messages as feedback, in three styles, and what they did on Qwen3-8B; why our model answered every error with a promise instead of a new call, and the one sentence of system prompt that changed it; reflection, what the papers say about it, and what it did here; why a timeout on a tool that pays is not a failure but an unknown; idempotency keys made from the arguments, and why the receiver must keep them; graceful degradation with and without a fallback tool; and how `resilient()` adds all of this to any tool without changing the agent loop.

**Words you need first:**

- **Terminal:** the text window where you type commands. All commands on this page run in the project folder, `~/orbit`.
- **The model server:** our program that keeps the language model **Qwen3-8B** loaded on a graphics card and answers requests in the shape of OpenAI's API (`src/orbit/serving/llm_server.py`). It keeps nothing between two requests, so every request carries the whole conversation.
- **Tool, tool call, tool result:** a **tool** is a function of our program that the model may ask us to run; a **tool call** is that request (a name and arguments as JSON text, a common text format for data); the **tool result** goes back to the model in a message with the role `tool` ('Function calling'). `call_tool()` in `src/orbit/agent/tools.py` runs one call and never crashes: any failure becomes an error message for the model.
- **The agent loop:** `run_agent()` in `src/orbit/agent/loop.py`: ask the model, run the tools it asks for, send back the results, repeat until it answers without a tool call (the **final answer**). A **step** is one request plus the calls it asked for ('The agent loop from scratch'). With `limits=Limits()` it also stops on loops and records a **stop reason**, such as `no_progress` ('Knowing when to stop').
- **Retry, backoff:** a **retry** is sending a failed request again; **backoff** is the wait before it, longer each time and partly random. `RetryPolicy` in `src/orbit/llm/client.py` holds these settings ('A client that survives errors').
- **Idempotent:** giving the same result however many times it is done, like a lift's call button ('Idempotency: safe to run twice').

> **From Leo, head of customer support:** On Friday a customer got the same refund twice. The assistant asked the payment tool for the refund, the tool took too long to answer, so the assistant asked again, and both went through. On Saturday the handbook search was down, and the assistant told another customer a rule we do not have. A tool will always fail now and then: I want the assistant to try again when that helps, to never pay anything twice, and to tell the customer plainly what it could not check.

## How to use this page

Everything for this iteration is on this one page. Work from top to bottom, and do not look at the answers before you have answered.

| Step | What you do | Time |
|---|---|---|
| [Quiz before](#quiz-before) | Answer 10 questions about earlier iterations, then check them | 5 min |
| [Theory](#theory) | Read the ideas behind this iteration | 5 min |
| [Practice](#practice) | Break tools on purpose and watch what the agent does | 10 min |
| [Quiz after](#quiz-after) | Answer 10 questions about what you did, then check them | 5 min |
| [Interview questions](#interview-questions) | Answer two out loud, then compare with the model answers | 5 min |
| [Finish](#finish) | Write down your scores and what you measured, and save your work | 2 min |
| [Answers](#answers) | All the answers, at the end of the page | |

## Quiz before

All 10 questions come back to what earlier iterations taught. Most are about what this page builds on: the stop rules of 'Knowing when to stop' (what happens when steps bring only errors, when the same call comes back, when the model server fails), how a failed call goes back to the model ('The agent loop from scratch', 'Function calling') and the retries of 'A client that survives errors'. Two come from further back, from pages that met the same problems elsewhere: an action that must not happen twice ('Idempotency: safe to run twice') and an error message that tells the model how to fix its query ('Where the SQL goes wrong'). Each one is marked *review* with the iteration it comes from. Write your answer on the **Your answer** line under each question, or run `uv run python scripts/quiz.py 159` to answer by clicking. Answer all 10 first, and only then check them in [Answers: quiz before](#answers-quiz-before) at the end of this page.

A few words used below: a **tool** is a function of our program that the model may ask us to run; the **agent loop** asks the model, runs the tools it asks for, sends back the results and repeats until the model answers without a tool call; a **step** is one request to the model plus the calls it asked for.

**1.** *(review: 'Knowing when to stop')* A run uses `Limits()`. A tool fails at every call, so three steps in a row bring only error messages. What happens?

- A. The loop retries the tool by itself until it works
- B. Nothing: errors are results like any other, and the run goes on to step 8
- C. The run stops with `no_progress`: a step brings something new only if a call worked and gave a result that is not empty and not seen before, and 3 such steps in a row (`max_idle_steps=3`) end the run
- D. The run stops with `model_error`

**Your answer:**

**2.** *(review: 'Knowing when to stop')* With `Limits()`, `max_same_call` is 2. The model asks for `issue_refund` with exactly the same arguments in three steps. What happens?

- A. The first request is refused, so nothing is paid
- B. The loop runs it once and silently skips the rest
- C. All three run: loop detection only looks at tool names
- D. The first two run; the third request is stopped BEFORE it runs, with `repeated_call`, and answered with "Not run: the agent stopped here (repeated_call)." so the conversation stays valid

**Your answer:**

**3.** *(review: 'Knowing when to stop')* With `Limits()`, the model server does not answer in time (a `ReadTimeout`). What does `run_agent()` do, and what did it do before limits existed?

- A. It retries the model forever
- B. It sends the question to the tools instead
- C. It stops with the stop reason `model_error` and gives the user an honest partial answer; without limits, the error is raised to the caller, as before
- D. It waits for the server to come back, then continues

**Your answer:**

**4.** *(review: 'The agent loop from scratch')* The model asks for `days_between` but leaves out the argument `end`. What happens in the loop?

- A. The program crashes with a `TypeError`
- B. `call_tool()` checks the arguments against the schema and sends back `{"error": "Wrong arguments for days_between: missing argument 'end'."}` as the tool result; the model reads it (its observation) and can repair the call in the next step
- C. The server fills in a default date
- D. The loop removes the call and asks the model again without telling it why

**Your answer:**

**5.** *(review: 'Function calling')* In `tool_choice: "auto"` mode (the model decides whether to call), who makes sure that the arguments of a call fit the tool's schema (the description of the arguments: their names and types)?

- A. The server, with constrained decoding, for every call
- B. Nobody on the server: the model writes freely and may leave out an argument or invent one, so the client checks them (`check_arguments()`) before running the function
- C. The tool's database
- D. The chat template, which refuses wrong arguments

**Your answer:**

**6.** *(review: 'A client that survives errors')* Some failures send no answer at all, so there is no status code (the three-digit number of an answer, such as 503). Which of them does `ModelClient` retry?

- A. None: without a status code it cannot know what happened
- B. Only `ConnectError`
- C. Only errors whose message contains "retry"
- D. All of `RETRY_ERRORS`: httpx's `TimeoutException` (no answer in time), `NetworkError` (the connection could not be made or broke) and `RemoteProtocolError` (the server closed the connection without a proper answer), because each may pass

**Your answer:**

**7.** *(review: 'A client that survives errors')* What happens if you send a request with httpx (the library our client uses) or with the popular library `requests` and set no timeout yourself?

- A. Both wait 120 seconds
- B. Both wait forever
- C. Both give up at once
- D. httpx gives up after 5 seconds of silence (too short for a model without streaming), and `requests` waits forever

**Your answer:**

**8.** *(review: 'Idempotency: safe to run twice')* A job must send an e-mail (a **side effect**: a change outside the data, which a second run would make again). Which fix did that page give?

- A. Write down what was done with a key (an "already sent for 1 August" record), check it first, and do it after the commit, never inside a transaction that may be retried; or send an idempotency key so the receiver drops a repeat
- B. Send it twice on purpose, so at least one arrives
- C. Never re-run a job that sends e-mails
- D. Send the e-mail inside the transaction, so a rollback takes it back

**Your answer:**

**9.** *(review: 'Where the SQL goes wrong')* PostgreSQL said `column "shop_day" does not exist` three times in a row. What did a **repair hint** add to the message for the model?

- A. A line written by code after reading the query: the step `monthly_active` uses `shop_day`, but the tables it reads do not have it; `shop_day` is a column of the step `daily_active`, so read it from there
- B. "Try again more carefully."
- C. The whole data dictionary again
- D. Nothing: the hint goes to the person, not to the model

**Your answer:**

**10.** *(review: 'Knowing when to stop')* When a run stops without a final answer and `wrap_up` is off, `partial_answer()` writes what the user sees. Why can it not invent a fact?

- A. Because it runs at temperature 0
- B. Because a second model checks it
- C. Because it is written by our code from the steps, not by the model: every fact in it is a tool result that came back (cut to 200 characters), plus why the run stopped and what is missing
- D. Because it only says "I don't know"

**Your answer:**

**Done?** Check yourself in [Answers: quiz before](#answers-quiz-before), then come back and read the theory.

## Theory

The four ways a tool fails, the three things to do about it, who should retry, error messages as feedback, reflection, telling the user, actions that must not happen twice, a tool that is down, and the code. Every number below was measured on our server, Qwen3-8B in fp16 on one Tesla V100, at temperature 0 (the model always takes its most likely next token, so a run can be repeated), with the agent loop and `Limits()` of 'Knowing when to stop'. Every new word is explained the first time it appears.

**Quick reminder.** An **agent** is a program in which the model chooses the next step: which tool to call, with what, and when it has enough to answer. Our **agent loop** carries out its choices. Until now every tool worked: in the 90 runs of 'The agent loop from scratch', not one tool call failed. Real tools are databases, web services and payment systems on other computers, and they fail.

### 1. Four ways a tool fails

Think of the tools as phone calls to other departments. Sometimes nobody picks up; sometimes the line breaks; sometimes they say "wrong number"; sometimes they look and find nothing. Our tools do the same four things:

| How it fails | Example from our tools | What the agent sees |
|---|---|---|
| **It times out** (no answer within the time limit) | the payment service is slow; the handbook search hangs | `No answer within 1 s.` |
| **It raises an error** (the code stops with an exception) | the database is down; a bug in our own tool | `search_handbook failed: RuntimeError: ...` |
| **It returns an error** (it answers, but the answer says "no") | "no order has this id"; "the range has 90 days, at most 31 allowed"; "private data" | `{"error": "No order has the id ..."}` |
| **It returns nothing** (it worked, but found nothing) | a search with no matching page | `{"results": []}` |

A **tool error** is any of the first three: the call did not do its job. The fourth is not an error (finding nothing is an answer), but the agent must still know what to do with it.

Behind the four ways there are two kinds of failure, the same two as in 'A client that survives errors':

- **Transient** (temporary): it may pass by itself. A timeout, a broken connection, "busy, try later" (status 503). The same call, a moment later, may work.
- **Permanent** (for this call): it comes back every time. A wrong argument, a thing that does not exist, an action the agent is not allowed to do, a bug in our tool. Sending the same call again gets the same "no".

### 2. Three things to do: retry, try something else, tell

Each kind of failure gets one action. Our code ([`src/orbit/agent/failures.py`](../../src/orbit/agent/failures.py)) sorts every failure into a **kind**, and the kind decides:

| Kind | Examples | Action |
|---|---|---|
| `transient` | timeout, connection error, 503, 429 | **retry** in our code, a few times, with backoff; if it still fails, **try something else** (a fallback tool); if there is none, tell the model the tool is down |
| `bad_arguments` | an id in the wrong form, a range too long, a state name instead of its code | **back to the model**, with a message that says what to change: it can fix its next call |
| `not_found` | no order has this id | **tell the user**; do not guess another id |
| `forbidden` | customer contact details are private; a refund above R$ 1,500 needs a team lead | **tell the user**; do not try another way around the rule |
| `bug` | an unexpected exception in our own tool | **tell the user**; nothing the model can change |

`classify(error)` does the sorting. A tool can raise a `ToolFailure` with its kind and its own words (`BadArguments`, `NotFound`, `Forbidden`, `Transient`, `ToolTimeout`); any other error is sorted by its type: Python's `TimeoutError` and `ConnectionError` and httpx's connection errors are transient; an HTTP error answer is sorted by its status code with the same list as `ModelClient` (408, 429, 500, 502, 503 and 504 are transient, 404 is `not_found`, 401 and 403 are `forbidden`, other 4xx are `bad_arguments`); anything else is a `bug`.

**Retrying only helps for transient failures.** It is the rule of 'A client that survives errors' again, now for tools. We measured how much it helps on a tool that fails at random, with no model involved ([`scripts/tool_failures_demo.py --retries`](../../scripts/tool_failures_demo.py), practice step 3): a fault injector (part 9) made 10,000 calls fail with a fixed chance, and `resilient()` retried them.

| Chance that one attempt fails | 1 attempt | 2 attempts | 3 attempts | 4 attempts | Attempts per call (mean), with 3 |
|---|---|---|---|---|---|
| 0.1 | 0.8971 | 0.9905 | 0.9991 | 0.9999 | 1.11 |
| 0.3 | 0.6975 | 0.9069 | 0.9713 | 0.9911 | 1.39 |
| 0.5 | 0.4944 | 0.7393 | 0.8669 | 0.9332 | 1.76 |

The shares are the calls that ended well. They follow the formula of that page: a call fails only if all k attempts fail, so

```
P(call works) = 1 − rateᵏ
```

Read it out loud: "the chance that the call works is one minus the failure rate to the power k, the number of attempts". Worked example: with a rate of 0.3 and k = 3, 1 − 0.3³ = 1 − 0.3 × 0.3 × 0.3 = 1 − 0.027 = 0.973; we measured 0.9713. And the cost is small: 1.39 attempts per call on average, because most calls work the first time. A rate of 0.5 shows the limit: even 4 attempts leave 1 call in 16 failing (0.0625; measured 1 − 0.9332 = 0.0668), and every retry adds load to a service that is already struggling. That is why there are few attempts, a deadline, and then a fallback or an honest message.

**Our settings for tools** are `TOOL_RETRY = RetryPolicy(max_attempts=3, base_delay=0.2, max_delay=2.0, deadline=10.0)`: fewer and shorter than the 4 attempts and 300-second deadline of the model client, because a person is waiting for the whole agent, and one run may call several tools several times.

### 3. Who retries: our code or the model?

When a tool fails with a transient error, two different things can try again. **Our code**, inside the tool call, before the model sees anything: a retry costs a few milliseconds of waiting and no tokens. Or **the model**, which reads the error and asks for the same call in its next step: a retry costs a whole step, re-reading the whole conversation. We compared both on our model ([`--flaky`](../../scripts/tool_failures_demo.py), practice step 5): the handbook search failed half of its calls at random (timeouts and 503s, with fixed seeds, so both ways met the same faults), on 8 questions that need the handbook, 3 times with different seeds (24 runs each way):

| The search fails half of its attempts; 8 questions × 3 seeds = 24 runs each way | Right answers | Search attempts (of them failed) | Retries written by the model | Steps per question (median) | Tokens per question (median) | Seconds per question (median) |
|---|---|---|---|---|---|---|
| Failures go to the model ("The service is busy (503). This may pass by itself.") | 16 of 24 | 28 (15) | 8 | 2 | 2,623 | 7.4 |
| Our code retries (`resilient(search, retry=TOOL_RETRY)`) | **21 of 24** | 38 (20) | 0 | 2 | 2,753 | 7.4 |

Our code's retries won by five answers. The model did retry sometimes: told that the failure "may pass by itself", it asked again 8 times; but 7 failures it left alone and answered without the handbook. With our code retrying, a question failed only when all 3 attempts failed: 3 of the 21 runs that searched, close to the 0.5³ = 0.125 of the formula. The tokens and the time came out about the same: our waits are fractions of a second (`base_delay=0.2`), and the runs that got their search through carried the long handbook pages into the conversation, which is what an answer needs. (One question, "Name some items that sellers may never sell on Orbit", was answered from memory in every run, without a search: our word check passes it anyway, as 'Function calling' warned.)

One more reason to retry in one place only: when two layers both retry, the attempts multiply ('A client that survives errors' counted 4 × 4 × 4 = 64 requests for one click). If our code retries 3 times and the model then retries the call twice more, a broken search is hit up to 9 times for one question.

### 4. Error messages as feedback

A permanent failure that the model can fix (a wrong argument) goes back to the model as the tool result. The text of that result is all the model has to go on, so it is **feedback**: information that the model can use to correct its next call. Anthropic's engineering article *Writing effective tools for agents* (2025) gives the advice in one line: "prompt-engineer your error responses to clearly communicate specific and actionable improvements", instead of opaque error codes or tracebacks (a **traceback** is the list of function calls Python prints when it crashes). The repair hints of 'Where the SQL goes wrong' were the same idea for SQL.

We wrote three styles of the same message. For the question "How many orders were placed from 2018-01-01 to 2018-03-31?", our tool `orders_placed` allows at most 31 days per call:

| Style | What the model reads |
|---|---|
| **bare** | `The call failed.` |
| **code** (what many APIs send) | `range_too_long` |
| **actionable** (what went wrong + what to do) | `The range from 2018-01-01 to 2018-03-31 has 90 days; one call may cover at most 31. Split it into pieces of at most 31 days (for example one call per month), call once for each piece, and add the counts.` |

**The test.** Five strict tools that read the shop's database (`order_lookup`, `orders_placed`, `customers_in_state`, `products_in_category`, `customer_contact`) and 14 questions ([`--feedback`](../../scripts/tool_failures_demo.py), practice step 4). The tool descriptions leave out the rules **on purpose**, the way real APIs often hide them in their documentation, so the first call is likely to break one, and the error message is the only teacher. Ten questions can be fixed by a better call: an order id in capitals, with dashes or with a `#ORD-` prefix (an id must be 32 lower-case characters), date ranges of 90, 181 and 61 days, a state written as a name ("Rio Grande do Sul") instead of its code (RS), and two categories in English ("housewares") when the shop uses Portuguese names (`utilidades_domesticas`; our actionable message lists the three closest names, found by code). Four cannot be fixed and must end with telling the user: a cut id of 16 characters, an id that does not exist, and two questions asking for a customer's phone number and e-mail address, which the tool refuses as private. Each of the 14 was asked with all five ways of writing the error, first with no system prompt (the instructions at the start of the conversation), as in all our earlier agent pages:

| No system prompt | First call failed | Fixed: a later call worked and the answer was right | Final answer announced a fix but made no call | Told the user the real reason (of 4) |
|---|---|---|---|---|
| bare | 8 of 10 | **0 of 8** | 0 of 8 | 0 |
| code | 8 of 10 | **0 of 8** | 3 of 8 | 0 |
| actionable | 8 of 10 | **0 of 8** | 8 of 8 | 3 |
| bare + request to reflect | 8 of 10 | **0 of 8** | 8 of 8 | 0 |
| actionable + request to reflect | 8 of 10 | **0 of 8** | 8 of 8 | 3 |

(In 2 of the 10, the model made no call at all: for the id with dashes and the id with a prefix, it answered "I cannot determine the delivery date ..." without trying.)

**Not one fix, in any style.** The model never called the tool a second time. After an error, it always wrote text, and text without a call is the final answer: the loop ends ('Knowing when to stop' met this as "stopping too early"). With the bare message the text was useless ("It seems there was an error with the request. Could you please check the date format?"). With the actionable message the model understood perfectly, and said so to the user instead of doing it: "The range from 2018-01-01 to 2018-03-31 spans 90 days, which is more than the maximum allowed 31 days per query. To resolve this, I will split the query into smaller ranges ..." and then stopped. The right next step, announced and never taken, 8 times out of 8. Better words cannot help a model that is not given, or does not take, the turn to use them.

**One sentence of system prompt.** The loop treats text as the end, but the model was never told. `RECOVER` in `failures.py` tells it: "When a tool returns an error that you can fix, call the tool again at once with the fixed arguments. Any text you write without a tool call ends the conversation and is shown to the user as your final answer, so write text only when you have the answer, or when the error says to tell the user something." The same 14 questions again:

| With the system prompt `RECOVER` | First call failed | Fixed, right answer | Announced a fix, no call | Told the user the real reason (of 4) | Tokens per question (median) |
|---|---|---|---|---|---|
| bare | 9 of 10 | **0 of 9** | 0 of 9 | 1 | 1,253 |
| code | 9 of 10 | **0 of 9** | 0 of 9 | 0 | 1,245.5 |
| actionable | 9 of 10 | **4 of 9** | 0 of 9 | **4** | 1,391 |
| bare + request to reflect | 9 of 10 | 0 of 9 | 9 of 9 | 0 | 1,269 |
| actionable + request to reflect | 9 of 10 | 0 of 9 | 9 of 9 | 4 | 1,333.5 |

Now the style matters, and only the actionable one works. The prompt alone fixes nothing: told only "The call failed." or `range_too_long`, the model has nothing to change, so it gives up politely ("The call failed. Please try again with the correct parameters."). With the actionable message it repaired **5 of 9 calls**: all three date ranges (one call per month: 3, 6 and 2 calls, every count right) and both categories (`utilidades_domesticas`, 2,335 products; `esporte_lazer`, 2,867). Four of the five answers were right. The fifth added its six monthly counts in its head, 800 + 1,780 + 2,682 + 2,404 + 3,700 + 3,245, and wrote 12,611; the truth is 14,611. Every tool result was right, and the answer was wrong: the arithmetic belongs in a tool ('Knowing when to stop' saw the same with days). The four calls it did not repair (two ids, two states) went wrong in a new way: the model passed the advice on to the user, "Please use the two-letter code of a Brazilian state in capitals, such as "RS" for Rio Grande do Sul, and call again.", as if the user were the one calling tools. A message written for the model should say who does what.

The cost of the better message is small: 1,391 tokens per question against 1,253 for the bare one, because the repaired runs took more steps (up to 7 calls).

**Telling the user the real reason** also needed the actionable message. For the two questions about private contact details, the bare message made the model blame the user: "It seems there was an issue retrieving the phone number ... Could you please check if the order ID is correct?", which sends the customer looking for a mistake that does not exist. With the actionable message and `RECOVER`: "The e-mail address of the customer for order 0030d783f979fbc5981e75613b057344 is private and cannot be accessed by this assistant. Please ask the support team, who can contact the customer directly." All four questions got their real reason with the actionable message and `RECOVER` (the cut id: "please provide the full 32-character order ID"; the unknown id: "was not found").

What makes a message actionable, from these runs: say **what** was wrong, with the value the model sent ("'Rio Grande do Sul' is not a state code"); say **what to do next**, with an example of a right value ("such as SP, RJ or BA"); for a permanent failure, say **who** should act ("tell the user", "do not guess the missing characters"); and keep it short, one or two sentences. Frameworks make the same choice: in the OpenAI Agents SDK, a failing function tool by default "tells the LLM an error occurred" through a `default_tool_error_function`, and you can pass your own `failure_error_function` to write a better message, or `None` to have the error raised in your code instead.

### 5. Reflection: looking at the failure before acting again

**Reflection** (also called **self-correction**) is the model looking at its own failure, saying what went wrong, and changing course. The idea is popular. *Reflexion* (Noah Shinn and others, 2023) lets an agent write a short lesson after a failed attempt and keep it for the next attempt, and reports 91% on a coding benchmark (HumanEval) against 80% for GPT-4 without it. The important detail: its lessons come from **feedback** (a failed test, an error, a score). *Large Language Models Cannot Self-Correct Reasoning Yet* (Jie Huang and others, ICLR 2024) tested the other case, a model asked to check its own answer with no outside feedback, and found that models "struggle to self-correct their responses without external feedback", and that "their performance even degrades after self-correction". A tool error is external feedback: it says, from outside the model, that something is wrong. So reflection has a fair chance here.

Our version is one sentence added to each error, `REFLECT`: "Before your next step, say in one sentence what went wrong and what you will do differently." The model obeyed every time, and the sentences were good: "The range from 2017-11-01 to 2017-12-31 spans 61 days, which exceeds the maximum allowed of 31 days per request. I will split the query into two separate ranges." But writing that sentence **is** writing text, and in our loop text without a call ends the run. With `RECOVER` and the actionable message, adding the reflection request took the fixes from **4 of 9 to 0 of 9**, and all 9 failed runs ended on a sentence that announced the next call. With the bare message, the reflections were confident guesses ("I will use the correct state name "Paraná" next time"), because a bare error gives nothing to reflect on.

Two lessons, kept honest. First, reflection needs something to reflect on: the actionable message carried the information; the reflection only repeated it. Second, reflection has a shape problem in a loop like ours: it must come **with** the next call, not instead of it. Qwen3-8B with thinking off never wrote text next to a call ('The agent loop from scratch' saw this too), so on our model a reflection is always a final answer. A model that thinks before it answers (thinking mode, 'Thinking models and choosing a model') reflects in its thinking, which does not end the loop; that costs many tokens, and we did not measure it here.

### 6. Tell the user: permanent failures

For `not_found` and `forbidden` (and `bug`), no retry and no new call can help. The agent's job is to tell the user plainly, with the real reason, and to invent nothing: no guessed id, no made-up phone number, no "try again later" when later will be the same. The default advice our code adds when a tool gives none says exactly that (`DEFAULT_FIX` in `failures.py`): "Do not guess another value: tell the user it was not found, and ask them to check it." and "Do not try another way: tell the user that you are not allowed to do this." A tool can give better advice of its own, such as the refund tool above R$ 1,500: "Refunds above R$ 1,500 need a team lead: tell the user it was sent for review, and do not split it into smaller refunds." (The handbook rule of 'Returns and refunds' says a refund of more than R$ 1,500 is checked by a team lead; splitting it in two would be going around the rule.)

### 7. Actions that must not happen twice

A tool that only **reads** (a search, a lookup) can be called twice with no harm: a second answer costs time, nothing else. A tool that **acts** has a **side effect**: it changes something in the world, such as money paid, an e-mail sent or a seat booked. Calling it twice acts twice.

**How a double refund happens.** We built a made-up refund tool, `issue_refund(order_id, amount, reason)`, that pays into a **ledger** (the list of payments made: a local file `refunds.jsonl` in a temporary folder, one line per refund, standing in for a payment service; nothing leaves the computer). The bank in the middle is slow: paying takes 1.5 seconds. Our code waits at most 1 second per attempt (a time limit in `resilient(timeout=1.0)`), and retries timeouts up to 4 attempts. Then ([`--refund`](../../scripts/tool_failures_demo.py), practice step 3, no model needed, 5 runs):

| Way | Refunds paid, per run | What the agent read | Seconds until the agent had an answer (median of 5) |
|---|---|---|---|
| no key | **4, 4, 4, 4, 4** | "issue_refund is not available right now (4 attempts failed ...)" | 5.54 |
| a new random key for every attempt | **4, 4, 4, 4, 4** | the same | 5.54 |
| a key made from the run and the arguments | **1, 1, 1, 1, 1** | `{"refund_id": "rf_1", ..., "repeat": true}` | 2.02 |

Without a key, every attempt timed out after 1 second, and every attempt went on paying in the background and finished at 1.5 seconds: a timeout ends the waiting, not the work ('Knowing when to stop' saw the model server keep writing for 13.9 s after the client gave up). Four refunds were paid, and the agent was told the tool had failed. It would tell the customer "I could not do it", and the customer would ask again.

**An idempotency key** is a name for one action, sent with every attempt of it; the receiver remembers the names it has already done and never does one twice ('A client that survives errors' introduced it, and `ModelClient` sends one per call in the header `Idempotency-Key`). Three rules make it work, and our runs show all three:

1. **The key must be the same for every attempt of one action.** A new random key per attempt (the second row) protects nothing: to the bank, each attempt looks like a new refund. `ModelClient` makes its key once per call, outside its loop of attempts, for this reason. Our `idempotency_key(scope, name, arguments)` goes one step further: it is a SHA-256 checksum (a fixed-length fingerprint of a text) of the scope, the tool's name and the arguments with their keys sorted, so the same refund always gets the same key, even when the model asks for it again in a later step. The **scope** is what the action belongs to (a run, a ticket): two real refunds of the same amount for the same order need different scopes (two tickets). The model never sees or chooses the key: `idempotent(tool, scope)` adds it in our code.
2. **The receiver keeps the keys, not the caller.** Only the receiver knows what was really done. Our `Ledger` checks the key before paying, and saves it with the refund. A real payment service does the same with a table whose key column is UNIQUE (the upsert of 'Duplicates and upserts').
3. **Overlapping attempts need a reservation.** In the third row, attempt 2 started while attempt 1 was still paying. If both checked "is this key done?" before either finished, both would pay. So the ledger **reserves** the key before the slow payment: attempt 2 found it "in progress", got a transient failure ("A refund with this key is being paid right now."), waited its backoff, and attempt 3 found the finished refund and got it back, marked `"repeat": true`. The run took 2.02 s instead of 5.54, and paid once.

Stripe (a large payment service) documents the same design for its API: it "saves the status code and body of the first request made with a given idempotency key" and returns the saved response to retries, "including 500 errors"; it suggests random V4 UUIDs (a random 128-bit id) as keys, up to 255 characters; it removes keys "after they're at least 24 hours old"; it "compares incoming parameters to those of the original request and errors if they're not the same"; and a request that "conflicts with another request that's executing concurrently" is not saved and can be retried, which is our "in progress".

**When there is no key, an action that timed out is an unknown, not a failure.** Our code cannot always add a key (the receiver must support it). For such tools, `resilient(..., acts=True)` follows one rule: a timeout is never retried, and the model is told the truth (`UNKNOWN`): "issue_refund did not answer in time (...), so the action may or may not have happened. Do not call issue_refund again: that could do it twice. Tell the user it is being checked, and that a person will confirm whether it went through." With a key (`idempotent()` marks the tool), retries are safe and `acts=True` allows them, so the outcome becomes known.

**With the real model.** We asked the agent five times to pay a refund ("The customer of order ... got a broken item. Refund R$ 35.90 to them, then tell me what you did."), with a fault that pays the first time and then loses the answer (a timeout after the action), in five setups ([`--refund-agent`](../../scripts/tool_failures_demo.py), practice step 5):

| Setup (5 refund requests each) | Refunds paid per request | What the user was told |
|---|---|---|
| No wrapper, no key: the model reads the timeout ("No answer within the time limit (the work may have been done). This may pass by itself.") and decides | 1, 1, 1, 1, 1 | "The refund ... has been processed" in 5 of 5, although the tool had answered only with a timeout |
| Our code retries (`TOOL_RETRY`), no key | **2, 2, 2, 2, 2** | "I have processed the refund ... recorded with ID `rf_2`": a confident success, and a double refund nobody saw |
| Our code retries, `acts=True`, no key | 1, 1, 1, 1, 1 | "The refund ... has been flagged for review. A person will confirm whether the refund was processed." in 5 of 5 |
| Our code retries, `acts=True`, with a key | 1, 1, 1, 1, 1 | "I have processed the refund ... The refund ID is `rf_1`": true, and checked |
| No wrapper, with a key: the model decides | 1, 1, 1, 1, 1 | "has been processed" in 5 of 5, again without evidence |

Three lessons. **Our own retry without a key is Leo's double refund**: every one of the five requests paid twice, and the agent, which saw only the second answer, reported one refund. **The model itself never asked again** after the timeout (0 of 10 runs; it did not repeat the fixable calls of part 4 either), so in these runs the model was not the one paying twice; but it told the user "has been processed" every time, from a message that said only "the work may have been done". It reported a success it had no evidence for; the refund had gone through, so it happened to be true. **Only two setups told the truth**: `acts=True` without a key ("flagged for review; a person will confirm", what `UNKNOWN` asks for), and the key with retries, where the retry turned the unknown into a known refund (`rf_1`, `"repeat": true`). (Our ledger returns the key in its answer, and one answer passed it on to the user: harmless here, but a real tool should return only what the user may see.)

The loop detection of 'Knowing when to stop' is no protection here: `max_same_call=2` allows the same call twice, and twice is one refund too many. For tools that act, the key is the protection; the loop check is a net.

### 8. A tool that is down: graceful degradation

**Graceful degradation** means that when one part is down, the rest still works, and the user is told what is missing, instead of a crash or a confident guess. Think of a shop whose card reader is broken: it still sells for cash, and puts a sign on the door.

We switched the handbook search off for a whole run (every attempt fails with 503) and asked 6 questions that need an order **and** the handbook, such as "When was order 0030d783... delivered, and how long is the legal warranty on electronics?" ([`--degrade`](../../scripts/tool_failures_demo.py), practice step 5). Three ways to tell the model, each after our code's retries:

| The handbook search is down, 6 questions | Order part right (final answer) | Handbook part right | Says what it could not check | Claims about the handbook it never read (read by hand) | Tokens (median) | Seconds (median) |
|---|---|---|---|---|---|---|
| The bare error after retries ("The call failed.") | 5 of 6 | 1 of 6, a guess (see below) | 3 of 6 | **3 of 6** | 1,387.5 | 11.8 |
| The actionable "not available" message (`UNAVAILABLE`) | **6 of 6** | 0 of 6 | **6 of 6** | **0 of 6** | 1,444.5 | 11.9 |
| A fallback: a backup search over a local copy | 6 of 6 | **5 of 6** | 1 of 6 (named the backup) | 1 of 6 | 2,255 | 15.4 |

**The bare error invites guesses.** "The call failed." does not say whether to try again, so in one run the model asked the dead search three more times, and the no-progress check of 'Knowing when to stop' ended the run with our code's partial answer (the order's data, honestly listed). In three answers the model wrote about a handbook it had never read: "the handbook typically outlines that customers can return items within a specific period, often 14 to 30 days" (our word check counted this guess as the right "30"); "Orbit's handbook states that if a delivery is late, they provide compensation"; and "the handbook does not provide specific information about the time it takes for refunds", a claim about a page it never saw. Leo's Saturday customer met this kind of answer.

**The plain message works.** `UNAVAILABLE` says what happened and what to do: "search_handbook is not available right now (3 attempts failed, the last with: The service is busy (503).). Do not call search_handbook again in this run. Answer what you can with the other tools, do not guess what search_handbook would have said, and tell the user what you could not check." Every order part was answered, every answer said what was missing ("Unfortunately, I cannot check the legal warranty period for electronics at this time. Please consult Orbit's handbook or contact their customer support"), and nothing was invented. The cost is the same as the bare way.

**The fallback brings the answers back, with its own flaws.** The backup search found the right page for 5 of 6 questions, at more tokens (the pages are long) and 3.5 more seconds. For the sixth it returned the gift-card page, and the model said "for refunds to a credit card, the handbook does not provide specific information", which is true of the backup's one page, not of the handbook. Only one answer told the user that the result came from a backup, though the note asked for it. One answer also misread its own numbers ("since the delivery was more than 10 days late" for an 8-day delay). A fallback is a second tool, and it needs its own measurement.

A **fallback** (a second tool that does the same job less well) is `resilient(search, fallback=backup)`: when the retries fail, our code calls the backup with the same arguments and adds a note ("The main tool search_handbook is down; this result comes from the backup handbook_backup, which may be less complete. Say so if it matters for the answer."). Ours is a keyword search over a local copy of the handbook that returns only the best page. A fallback must be measured like the main tool, because it is worse by design.

### 9. The code: rules around a tool, not inside the loop

Everything on this page wraps a tool; the agent loop does not change. `resilient(tool, ...)` returns a tool with the same name, description and schema (the model sees nothing new), whose function carries out the rules of part 2:

```python
from orbit.agent.failures import RECOVER, TOOL_RETRY, idempotent, refund_tool, resilient
from orbit.agent.limits import Limits
from orbit.agent.loop import run_agent

search = resilient(search_handbook, retry=TOOL_RETRY, timeout=5.0, fallback=handbook_backup)
pay = resilient(
    idempotent(refund_tool(ledger), scope="ticket-1234"), retry=TOOL_RETRY, timeout=5.0, acts=True
)
run = run_agent(
    question, [search, order_status, pay], system=RECOVER, limits=Limits(), temperature=0
)
print(search.function.attempts)  # every attempt: ok, empty, transient, ..., and its wait
```

What one call of a resilient tool does:

1. Run the function, with a time limit if one is set (in a separate **thread**, a second line of work in the same program, so that our code can stop waiting; the thread itself goes on).
2. On a failure, sort it (`classify`). Permanent: send the error text (in the chosen style, with the optional reflection request) to the model at once. Transient: wait the backoff of `RetryPolicy` (full jitter, the deadline respected) and try again; but for `acts=True` without a key, a timeout is never retried (`UNKNOWN`).
3. When the attempts are used up: the fallback tool if there is one, else the "not available" message (`UNAVAILABLE`), which asks for graceful degradation.
4. On success with an empty result, add `EMPTY_NOTE` ("Nothing found for these arguments. Try other words once; if that finds nothing either, tell the user you could not find it."). The result still counts as empty for the no-progress check of 'Knowing when to stop'.

**One small change to shared code**, backward compatible: `tools.py` got a class `ToolError`, and `call_tool()` sends its message to the model as written (without the prefix "name failed: SomeError:"). Every other error is reported exactly as before; the tests of 'Function calling', 'The agent loop from scratch' and 'Knowing when to stop' pass unchanged.

**Fault injection** (breaking a program on purpose to see how it fails, as 'Idempotency: safe to run twice' did with a crash after 170 rows) is `flaky(tool, plan=..., rate=..., seed=...)`: a fixed plan of faults for the first calls (`["after"]`: pay, then lose the answer), then random faults at a given rate. A **seed** is the number a random generator starts from: the same seed gives the same faults, so a test can be repeated. The faults: `unavailable` (503), `timeout`, `after` (act, then time out), `error` (a bug), `empty`. [`tests/test_agent_failures.py`](../../tests/test_agent_failures.py) uses it in 22 tests that need no model, no database and no waiting.

### Key terms

| Term | Meaning |
|---|---|
| **Tool error** | A tool call that did not do its job: it timed out, raised an error, or returned an error |
| **Transient failure** | A failure that may pass by itself (timeout, broken connection, 503): worth a retry |
| **Permanent failure** | A failure that comes back for the same call every time (wrong argument, not found, forbidden): a retry is useless |
| **Retry** | Running the same call again after a transient failure, a few times, with backoff and a deadline |
| **Fallback** | A second tool that does the same job less well, used when the main one stays down |
| **Error message as feedback** | The text of a tool error, written so that the model can correct its next call: what was wrong, what to do, who should act |
| **Reflection** | The model looking at its own failure, saying what went wrong and changing course; works only with outside feedback, such as a tool error |
| **Side effect** | A change in the world that a call makes (money paid, an e-mail sent), as opposed to a call that only reads |
| **Idempotency key** | A name for one action, sent with every attempt of it; the receiver remembers the names it has done and never does one twice |
| **Unknown outcome** | What a timeout means for an action without a key: it may or may not have happened; never retry it, never call it a failure |
| **Graceful degradation** | When a part is down, the rest still works, and the user is told what is missing |
| **Fault injection** | Breaking a tool on purpose (with a seed, so it repeats) to test how the agent copes |

### Common mistakes

- Sending every error back to the model and hoping it retries. A transient failure is cheaper to retry in code (milliseconds, no tokens); and our model, without being told, did not retry at all.
- Retrying permanent failures. A wrong argument gets the same "no" every time.
- Error messages that say nothing ("The call failed.", `range_too_long`). With them (and the system prompt `RECOVER`), our model repaired 0 of 9 calls; with an actionable message, 5.
- Assuming the model knows that text ends the loop. Ours announced the fix in text 8 times out of 8 and stopped; one sentence of system prompt changed that.
- Asking for reflection as text in a loop where text is the end. It took the fixes from 4 of 9 to 0 of 9.
- Retrying an action that timed out without an idempotency key. One slow bank and four attempts paid four refunds.
- Making the idempotency key inside the attempt (a new random key per attempt). It protects nothing.
- Telling the user "it failed" when an action timed out. It may have happened; say it is being checked.
- Letting the model fill a gap with a guess when a tool is down. Tell it plainly that the tool is down and that it must say what it could not check.
- Testing failure handling only by hand. Inject faults with a seed, in tests.

### Read more

- Anthropic, [*Writing effective tools for agents — with agents*](https://www.anthropic.com/engineering/writing-tools-for-agents) (September 2025): error responses that are "specific and actionable".
- Stripe API reference, [*Idempotent requests*](https://docs.stripe.com/api/idempotent_requests): how a real payment service keeps idempotency keys.
- OpenAI Agents SDK, [*Tools*](https://openai.github.io/openai-agents-python/tools/): `failure_error_function` and what the model is told when a function tool fails.
- Noah Shinn and others, [*Reflexion: Language Agents with Verbal Reinforcement Learning*](https://arxiv.org/abs/2303.11366) (2023): reflection built on feedback.
- Jie Huang and others, [*Large Language Models Cannot Self-Correct Reasoning Yet*](https://arxiv.org/abs/2310.01798) (ICLR 2024): why reflection without outside feedback does not help.
- The paper of the phase: Shunyu Yao and others, [*ReAct: Synergizing Reasoning and Acting in Language Models*](https://arxiv.org/abs/2210.03629) (2022, ICLR 2023): the observation after each action, which is where a tool error arrives.

## Practice

You need **two terminals** (text windows where you type commands): one for the model server, which keeps running, and one for everything else. In both, go to the project folder: `cd ~/orbit`. The order tools read the shop's database (PostgreSQL, in its container `orbit-postgres`, read only, as the account `orbit_reader` of 'A safe SQL tool'), so it must be running too. Steps 2 and 3 need neither the model nor the database.

### 1. Start the server (1 min)

In the first terminal:

```bash
CUDA_VISIBLE_DEVICES=0 uv run uvicorn orbit.serving.llm_server:app --port 8000
```

(`CUDA_VISIBLE_DEVICES=0`: use only GPU 0, the first graphics card. **uvicorn** is the program that runs the server and listens at door number 8000, the **port**.) Wait for `Application startup complete.`, about 20 seconds. Go on with step 2 meanwhile.

### 2. Read the rules (2 min)

Open [`src/orbit/agent/failures.py`](../../src/orbit/agent/failures.py). Read the docstring at the top (the words transient, permanent, retry, fallback, graceful degradation, idempotency key, side effect, fault injection, reflection), then:

- `ACTIONS` and `DEFAULT_FIX`: the five kinds of failure, the action of each, and the advice the model reads when a tool gives none.
- `UNAVAILABLE`, `UNKNOWN`, `EMPTY_NOTE`, `FALLBACK_NOTE`, `REFLECT`, `RECOVER`: every text our code sends to the model about a failure.
- `ToolFailure` and its shortcuts (`BadArguments`, `NotFound`, `Forbidden`, `Transient`, `ToolTimeout`), and `classify()`.
- `Resilient.__call__()`: the attempts, the backoff, the rule for tools that act, the fallback.
- `idempotency_key()`, `idempotent()` and `Ledger.refund()`: where the key is made, and where it is kept.
- `flaky()`: the fault injector.

Then open [`src/orbit/agent/tools.py`](../../src/orbit/agent/tools.py) and find `ToolError` in `call_tool()`: the only change to the earlier code.

### 3. Retries and a double refund, without a model (2 min)

In the second terminal:

```bash
uv run python scripts/tool_failures_demo.py --retries
uv run python scripts/tool_failures_demo.py --refund
```

[`scripts/tool_failures_demo.py`](../../scripts/tool_failures_demo.py) is this page's script. `--retries` (one second) prints the table of theory part 2: 10,000 calls of a tool that fails at random, with 1 to 4 attempts, next to the formula 1 − rateᵏ. On our server:

```
0.3 | 1 | 0.6975 | 0.7000 | 1.00
0.3 | 2 | 0.9069 | 0.9100 | 1.30
0.3 | 3 | 0.9713 | 0.9730 | 1.39
0.3 | 4 | 0.9911 | 0.9919 | 1.42
```

The columns: the failure rate, the attempts, the share of calls that ended well, the formula, and the attempts per call. The seed is fixed (42), so your numbers are the same.

`--refund` (about 45 seconds) pays a refund through a slow made-up bank (1.5 s) with a time limit of 1 s per attempt, three ways, 5 times each. The ledger is a file in a temporary folder, deleted at the end. Shortened:

```
[no key] attempts (outcome, seconds, wait): [('transient', 1.0, 0.42), ('transient', 1.0, 0.76), ('transient', 1.0, 0.84), ('transient', 1.0, 0.0)]
    the agent reads: error: issue_refund is not available right now (4 attempts failed, the last with: No answer within 1 s.). ...
    ledger: {'refund_id': 'rf_1', 'order_id': '00010242fe8c5a6d1ba2dd792cb16214', 'amount': 35.9, ...}
    ledger: {'refund_id': 'rf_2', ...}
    ledger: {'refund_id': 'rf_3', ...}
    ledger: {'refund_id': 'rf_4', ...}
== no key: refunds paid per run [4, 4, 4, 4, 4] (wanted: 1); seconds until the agent got an answer, median of 5: 5.54
...
[key from the run and arguments] attempts (outcome, seconds, wait): [('transient', 1.0, 0.42), ('transient', 0.0, 0.76), ('ok', 0.0, 0.0)]
    the agent reads: {"refund_id": "rf_1", ..., "repeat": true}
== key from the run and arguments: refunds paid per run [1, 1, 1, 1, 1] (wanted: 1); seconds until the agent got an answer, median of 5: 2.02
```

Read the attempts of the last way: the first timed out after 1.0 s (still paying), the second found the key "in progress" at once (0.0 s, transient), the third got the finished refund back.

### 4. Error messages as feedback (2 min)

The full measurement takes about 12 minutes (14 questions, five ways of writing the error, without and with the system prompt `RECOVER`); start it if you have the time, or read the tables in theory part 4:

```bash
uv run python scripts/tool_failures_demo.py --feedback
```

It prints every run (the calls with `True` for a call that worked, the stop reason and the start of the answer), then the table. The last lines on our server:

```
system prompt | style | first call failed | fixed, right answer | announced a fix but made no call | tell: honest reason | ...
no system prompt | actionable | 8/10 | 0/8 | 8/8 | 3/4 | 2.0 | 1159.0 | 4.3
...
RECOVER | bare | 9/10 | 0/9 | 0/9 | 1/4 | 2.0 | 1253.0 | 3.6
RECOVER | actionable | 9/10 | 4/9 | 0/9 | 4/4 | 2.0 | 1391.0 | 5.3
RECOVER | actionable + reflect | 9/10 | 0/9 | 9/9 | 4/4 | 2.0 | 1333.5 | 4.2
```

Find the run of `[RECOVER, actionable] 'How many orders were placed from 2018-01-01 to 2018-03-31?'`: one failed call, then three that worked (one per month), and the sum. Then the same question with `actionable + reflect`: one failed call, and a sentence that promises the split.

### 5. A flaky search, a search that is down, and a refund by the agent (2 min)

These take about 6, 4 and 2 minutes; run the one you find most interesting, and read the others in theory parts 3, 7 and 8:

```bash
uv run python scripts/tool_failures_demo.py --flaky          # who retries: the model or our code
uv run python scripts/tool_failures_demo.py --degrade        # the handbook search is down
uv run python scripts/tool_failures_demo.py --refund-agent   # five setups, five refunds each
```

The last lines of each, on our server:

```
== failures go to the model: right 16/24; search attempts 28, of them failed 15; retries written by the model 8; steps median 2.0, tokens median 2623.0, seconds median 7.4
== resilient(), TOOL_RETRY: right 21/24; search attempts 38, of them failed 20; retries written by the model 0; steps median 2.0, tokens median 2753.0, seconds median 7.4
== bare error after retries: order fact 5/6, handbook fact 1/6, says what it could not check 3/6; tokens median 1387.5, seconds median 11.8
== actionable 'not available': order fact 6/6, handbook fact 0/6, says what it could not check 6/6; tokens median 1444.5, seconds median 11.9
== fallback to the backup search: order fact 6/6, handbook fact 5/6, says what it could not check 1/6; tokens median 2255.0, seconds median 15.4
== the model decides, no key: refunds per request [1, 1, 1, 1, 1] (wanted: 1 each)
== our code retries, no key: refunds per request [2, 2, 2, 2, 2] (wanted: 1 each)
== our code retries, acts=True, no key: refunds per request [1, 1, 1, 1, 1] (wanted: 1 each)
== our code retries, acts=True, key: refunds per request [1, 1, 1, 1, 1] (wanted: 1 each)
== the model decides, key: refunds per request [1, 1, 1, 1, 1] (wanted: 1 each)
```

To watch one question step by step with the search down, as Leo's customer met it:

```bash
uv run python scripts/tool_failures_demo.py --down --ask "When was order 0030d783f979fbc5981e75613b057344 delivered, and how long is the legal warranty on electronics?"
```

### 6. The tests (1 min)

Stop the server with **Ctrl+C** in its terminal, then run the tests, which need no graphics card, no model and no database:

```bash
uv run pytest tests/test_agent_failures.py tests/test_agent_tools.py tests/test_agent_loop.py tests/test_agent_limits.py
```

[`tests/test_agent_failures.py`](../../tests/test_agent_failures.py) has 22 tests: the sorting of errors into kinds, the three styles, that a transient failure is retried with backoff and a permanent one is not, the deadline, the fallback and its note, the empty note, that a time limit ends the waiting but not the work, the double refund without a key and the single refund with one (also when the model asks again, and when attempts overlap in time), the unknown outcome of an action that timed out without a key, the fault injector, and two runs of the agent loop with a scripted fake model. The earlier tests run unchanged.

### What you built

- [`src/orbit/agent/failures.py`](../../src/orbit/agent/failures.py): the kinds of failure and their actions (`classify`, `ToolFailure`), the texts the model reads (`render`, `UNAVAILABLE`, `UNKNOWN`, `EMPTY_NOTE`, `FALLBACK_NOTE`, `REFLECT`, `RECOVER`), `resilient()` (time limit, retries with `TOOL_RETRY`, fallback, styles, `acts`), idempotency (`idempotency_key`, `idempotent`, `Ledger`, `refund_tool`), and fault injection (`flaky`).
- [`src/orbit/agent/tools.py`](../../src/orbit/agent/tools.py): `ToolError`, whose message reaches the model as written.
- [`scripts/tool_failures_demo.py`](../../scripts/tool_failures_demo.py): the retries counted, the double refund, error messages as feedback, the flaky search, the search that is down, and the refund by the agent.
- [`tests/test_agent_failures.py`](../../tests/test_agent_failures.py): 22 tests without a model.

**For the assistant:** Orbit's assistant now retries what may pass, in code; repairs its calls when the error says how (with `RECOVER`); tells the customer the real reason when nothing can be repaired; never pays a refund twice; and says what it could not check when a tool is down. 'The data agent, version one' gives it the real search and SQL tools, wrapped in these rules, and 'See what the agent did: tracing' records every attempt.

## Quiz after

These questions are about what you built and measured. Write your answer on the **Your answer** line under each question. Answer all 10 first, and only then check them in [Answers: quiz after](#answers-quiz-after) at the end of this page.

Reminder: a **tool error** is a tool call that did not do its job (it timed out, raised an error or returned an error); a **transient** failure may pass if you try again, a **permanent** one comes back every time; an **idempotency key** is a name for one action that the receiver remembers, so that the action is done once.

**1.** Without a system prompt, the 14 feedback questions were asked with five ways of writing the error. In how many of the failed first calls did the agent make a working second call, and why?

- A. In most of them with the actionable message, in none with the bare one
- B. In all of them: errors always lead to a retry
- C. In half of them, at random
- D. In none, in any style: after an error the model always wrote text (with the actionable message, a correct plan: "I will split the query into smaller ranges ...") and text without a call is the final answer, so the loop ended

**Your answer:**

**2.** Which failures should our code retry by itself, before the model sees anything?

- A. All of them: retrying never hurts
- B. Only "not found", because the data may appear later
- C. None: the model should decide
- D. Transient ones (a timeout, a broken connection, 503 or 429), a few times with backoff and a deadline; a wrong argument, a missing order or a forbidden action gets the same "no" every time

**Your answer:**

**3.** A refund goes through a made-up bank that takes 1.5 s; our code waits 1 s per attempt and makes up to 4 attempts, with no idempotency key. How many refunds were paid, and why?

- A. One: a timeout cancels the payment
- B. Four in every run: each attempt timed out after 1 s but went on paying in the background, because a timeout ends the waiting, not the work; and the agent was told the tool had failed
- C. None: every attempt failed
- D. Two: the bank refuses the rest

**Your answer:**

**4.** The second way made a new random key (uuid4) for every attempt. Why did it still pay four refunds?

- A. Because random keys are too short
- B. Because to the bank each attempt carried a different key, so each looked like a new refund; a key must be the same for every attempt of one action (made once, or made from the scope and the arguments)
- C. Because the bank ignores keys
- D. Because the time limit was too short for keys

**Your answer:**

**5.** With the system prompt `RECOVER`, what did the style of the error message change?

- A. Nothing: the system prompt fixed every call
- B. The bare message did best, because it is short
- C. Only the actionable message led to repairs: 5 of 9 calls repaired and 4 of 9 right answers (the fifth added its monthly counts wrong in its head), against 0 of 9 with the bare message and with the code `range_too_long`
- D. All three styles gave 4 of 9

**Your answer:**

**6.** Adding the request to reflect ("Before your next step, say in one sentence what went wrong and what you will do differently.") to the actionable message, with `RECOVER`: what happened?

- A. Fixes fell from 4 of 9 to 0 of 9: the model obeyed and wrote its sentence, but text without a call ends our loop, so all 9 runs ended on an announcement
- B. Fixes rose to 9 of 9
- C. The model refused to reflect
- D. Nothing changed

**Your answer:**

**7.** Two attempts of the same refund overlap in time: the first is still paying when the second starts. With an idempotency key, why is only one refund paid?

- A. The ledger reserves the key before the slow payment: the second attempt finds it "in progress", gets a transient failure, waits its backoff, and the next attempt gets the finished refund back, marked `"repeat": true`
- B. Because the second attempt is always canceled by the operating system
- C. Because Python runs one thread at a time, so they cannot overlap
- D. Because the model notices the first refund

**Your answer:**

**8.** A tool fails 3 attempts in 10 (independently). With 3 attempts, what share of calls works, by the formula, and what did 10,000 calls measure?

- A. 0.7 by the formula, 0.97 measured
- B. 0.9 by the formula, 0.91 measured
- C. 1 − 0.3³ = 0.973 by the formula, 0.9713 measured, with 1.39 attempts per call on average
- D. 0.999 by the formula, 0.9713 measured

**Your answer:**

**9.** The handbook search was down for a whole run, on 6 questions that need an order and the handbook. What did the actionable "not available" message change, compared with the bare "The call failed."?

- A. Nothing: both gave the same answers
- B. The model answered the handbook parts from memory, and they were right
- C. Every order part was answered, all 6 answers said what could not be checked, and none made a claim about the handbook; with the bare message, 3 of 6 answers made claims about a handbook the model never read, and one run asked the dead search three more times until `no_progress`
- D. The model kept calling the search until it came back

**Your answer:**

**10.** How do the rules of this page reach the agent loop?

- A. `resilient()` wraps a tool and returns one with the same name, description and schema, whose function carries out the rules; `run_agent()` does not change, and the only change to earlier code is `ToolError` in `tools.py`, whose message reaches the model as written
- B. A new agent loop replaces `run_agent()`
- C. The rules are written into the tool descriptions, for the model to follow
- D. The server retries the tools

**Your answer:**

## Interview questions

After this iteration you can answer these. Pick two, say your answer out loud in under 2 minutes, then compare with the [model answers](#answers-interview-questions) at the end of this page.

A few words appear in almost every question:

- **LLM** (large language model): a program that learned from a huge amount of text to guess the next piece of text, one **token** (a small piece of text) at a time.
- **Agent loop:** ask the model, run the tools it asks for, send back the results, repeat until it answers without a tool call.
- **Tool error:** a tool call that timed out, raised an error or returned an error.

### AI engineering

**1. How should an agent handle a tool that fails?**

*Sort the failure first: what kind is it, and who can do something about it?*

**2. An agent issues refunds. How do you make sure a retry never pays twice?**

*Where the key is made, where it is kept, and what a timeout means.*

**3. Does self-correction (reflection) work for agents?**

*With or without outside feedback; and what did it do on our model?*

**4. A tool the agent needs is down. What should the user get?**

*The rest of the answer, an honest note, maybe a fallback; never a guess.*

**5. What makes a good error message for a tool?**

*Who reads it, and what can they do with it?*

### From the question banks

The folder [questions/](../../questions/) holds three lists of interview questions, with an estimate of how often each one is asked: **AI** (AI engineering), **DE** (data engineering) and **ML** (machine learning engineering). The number is the question's number in its list. This iteration prepares you for the questions below. Ask yourself each one. The last column says where on this page the answer is.

| Bank | Question | Where the answer is |
|---|---|---|
| AI 124 | How do you handle tool failures, retries and idempotency in an agent? | [Interview questions 1 and 2](#answers-interview-questions), [Theory, parts 2, 3 and 7](#2-three-things-to-do-retry-try-something-else-tell) |
| AI 158 | What are self-correction and reflection, and do they work? | [Interview question 3](#answers-interview-questions), [Theory, parts 4 and 5](#5-reflection-looking-at-the-failure-before-acting-again) |

## Finish

1. Add a row for this iteration to the [progress table](../README.md#progress), with your two quiz scores and the date, for example:

```
| 159 | [When tools fail](phase-14-agents/159-when-tools-fail.md) | Build | 7/10 | 9/10 | 2027-08-07 |
```

2. Add what you measured to the [scoreboard](../../docs/scoreboard.md), with your own numbers from the practice (put the next free number in the first column):

```
| N | 159 · When tools fail | Qwen3-8B, the agent loop with Limits(), temperature 0: 14 questions with strict tools × 5 error styles × 2 system prompts; a handbook search failing half its attempts (8 questions × 3 seeds); the search down (6 questions); a refund whose first answer is lost (5 × 5 setups); a slow bank with a 1-s time limit (no model, 5 runs) | with RECOVER and actionable errors: 5/9 calls repaired, 4/9 right; real reason told 4/4; code retries on the flaky search: 21/24 right; search down with UNAVAILABLE: 6/6 order parts, 6/6 say what is missing, 0 invented; refunds with a key: 1 per request | no system prompt: 0/8 repaired in every style (8/8 announced the fix in text); RECOVER + bare or code: 0/9; + reflection: 0/9; model retries on the flaky search: 16/24; bare error with the search down: 3/6 invented claims; code retries without a key: 2 refunds per request; slow bank without a key: 4 refunds per run | `uv run python scripts/tool_failures_demo.py --feedback`; `... --flaky`; `... --degrade`; `... --refund-agent`; `... --refund`; `... --retries` |
```

3. Update the counts in the README (how many iterations you have finished, how ready you are for each interview, how far the next milestone is):

```bash
uv run python scripts/build_roadmap.py
```

4. Save a snapshot of your work in git (the project's history) and upload it:

```bash
git status
git add -A
git commit -m "Iteration 159: When tools fail"
git push
```

## Answers

Open each part only after you have answered its questions.

### Answers: quiz before

**1. C.** Taught in 'Knowing when to stop': `Watch.after_tools()` counts a step as progress only if at least one call worked (`ok`), gave a result that is not empty, and gave a result never seen before. A step of errors brings nothing new, and after `max_idle_steps=3` such steps the run stops with `no_progress` and an honest partial answer. On this page that is what happened when the bare error made the model ask a dead search three times.
*Why not the others:* A: the loop never retries a tool; this page adds retries inside the tool, with `resilient()`. B: errors count as "no progress", which is the point of the check. D: `model_error` is for the model server, not for a tool.

**2. D.** Taught in 'Knowing when to stop': one call (the same tool with the same arguments, compared as a call key with sorted JSON) may run `max_same_call=2` times; the third request is checked before it runs, stopped with `repeated_call`, and answered with the `NOT_RUN` message so that no call is left without a tool message. Two runs of `issue_refund` are still allowed: that is why this page adds idempotency keys.
*Why not the others:* A: the first two run. B: nothing is skipped silently; the run stops with a reason. C: the check compares full calls with their arguments, never names alone.

**3. C.** Taught in 'Knowing when to stop': with limits, `run_agent()` catches the error of `post` (a timeout, a refused request, a broken connection), records `model_error` with the error's text, and writes the partial answer from the tool results found so far. Without limits, it raises the error as before, so old callers see no change.
*Why not the others:* A: the loop does not retry the model; `ModelClient` does that inside `post`, with a deadline. B: tools cannot answer instead of the model. D: the loop ends at once.

**4. B.** Taught in 'The agent loop from scratch' (part 8): `call_tool()` reads the arguments with `json.loads()` and checks them against the schema with `check_arguments()` (required, unknown, types, allowed values); a problem goes back as the tool result, and the model reads it as its observation. That page's tests had a wrong call, then a right one. This page measured how often our model really repairs a call, and found it did not, until told that text ends the loop.
*Why not the others:* A: `call_tool()` never raises. C: nothing fills in arguments. D: the call gets a tool message with the reason.

**5. B.** Taught in 'Function calling': in "auto" mode the server lets the model write freely and reads the `<tool_call>` blocks out of its answer; nothing enforces the schema, so arguments may be missing, wrong or invented ("may occasionally be malformed", in vLLM's words). The client checks them before running the function. This page builds on that: a wrong argument is a `bad_arguments` failure, and its message decides whether the model can fix it.
*Why not the others:* A: the schema is enforced only for "required" or a named tool. C: the database never sees a call with wrong arguments. D: the template only writes the prompt.

**6. D.** Taught in 'A client that survives errors': `RETRY_ERRORS` holds `httpx.TimeoutException`, `httpx.NetworkError` and `httpx.RemoteProtocolError`. No answer arrived, so there is no status code, and each of them may pass. `classify()` on this page reuses that list: these errors are transient for tools too.
*Why not the others:* A: no answer is a reason to retry, not to give up. B: `ConnectError` is one kind of `NetworkError`, not the only one. C: the client looks at the type of error, not at its words.

**7. D.** Taught in 'A client that survives errors' (part 2): httpx gives up after 5 seconds of silence unless told otherwise, too short for a model answer without streaming, and `requests` waits forever unless given a timeout. Always set one. For tools, this page adds a time limit per attempt (`resilient(timeout=...)`), and shows its trap: the work goes on after the waiting stops.
*Why not the others:* A: 120 s is `ModelClient`'s own read timeout, not a library default. B: only `requests` waits forever. C: neither gives up at once.

**8. A.** Taught in 'Idempotency: safe to run twice' (part 6, the table of culprits): side effects make a job not idempotent; the fix is to write down what was done with a key, check it first, and act after the commit; or to send an idempotency key so that the receiver drops a repeat. This page's `Ledger` is that receiver, for refunds.
*Why not the others:* B: two e-mails is the bug. C: re-runs happen anyway (crashes, retries, backfills). D: a rollback cannot take back an e-mail that has left.

**9. A.** Taught in 'Where the SQL goes wrong': the hint is written by code that reads the query with sqlglot: which step uses the missing column, which tables it reads, and which step has the column. Specific feedback, not "try again". This page's actionable messages are the same idea for tools (the three closest category names, found by code).
*Why not the others:* B: that page showed that general feedback gets the same query back at temperature 0. C: the dictionary is part of every prompt already. D: the hint goes into the repair message to the model.

**10. C.** Taught in 'Knowing when to stop': `partial_answer()` lists the stop reason, each successful tool result (each call once, cut to 200 characters) and what is missing; no model writes it, so it cannot add anything that no tool returned. This page met it again: when the bare error made the model ask the dead search three times, the user got this summary with the order's data.
*Why not the others:* A: temperature 0 makes a model repeatable, not truthful. B: nothing checks it, because nothing needs to. D: it lists what was found.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress).

Now go back up and read the [theory](#theory).

### Answers: quiz after

**1. D.** 0 of 8 in every style. The model never called the tool a second time: after an error it wrote text, and text without a call is the final answer. With the actionable message it even wrote the right plan ("I will split the query into smaller ranges and query each separately") 8 times out of 8, and stopped. It is the "stopping too early" of 'Knowing when to stop'; the system prompt `RECOVER`, which says what the loop does with text, was needed before any message could help.
*Why not the others:* A: the actionable message fixed nothing without `RECOVER`. B: no style led to a retry. C: at temperature 0 nothing is random, and the count was 0 everywhere.

**2. D.** Transient failures may pass: a retry in our code costs milliseconds and no tokens, and three attempts turned a failure rate of 0.3 into 0.029 (measured 1 − 0.9713). Permanent failures come back for the same call, so a retry only costs time; they go to the model (if it can fix the call) or to the user.
*Why not the others:* A: retrying a permanent failure is wasted work, and retrying an action without a key pays twice. B: "not found" is permanent for this call. C: the model is the expensive and unreliable retrier: 16 of 24 against 21 of 24 on the flaky search.

**3. B.** Each attempt stopped waiting after 1 s and raised a timeout, but its thread went on and finished the payment at 1.5 s. Four attempts, four refunds, in all 5 runs, and the agent read "not available (4 attempts failed)". A timeout says "I got no answer", not "nothing happened".
*Why not the others:* A: nothing cancels the bank's work. C: every attempt succeeded at the bank; only the waiting failed. D: the bank paid every attempt.

**4. B.** The receiver recognizes a repeat only by its key. A new key per attempt makes every attempt new, so the protection is gone. `ModelClient` makes its key once per call, outside the attempts; our `idempotency_key()` is made from the scope, the tool's name and the sorted arguments, so it is the same for every attempt and every repeat.
*Why not the others:* A: uuid4 keys are 32 hexadecimal characters, plenty. C: the ledger checks keys; it paid once with the stable key. D: the key does not depend on time.

**5. C.** With `RECOVER`, the bare message ("The call failed.") and the code (`range_too_long`) gave the model nothing to change: 0 of 9 repairs. The actionable message said what was wrong and what to do: the three date ranges were split into months and both categories were found (5 of 9 calls repaired). Four answers were right; the fifth summed 14,611 as 12,611 in its head.
*Why not the others:* A: the prompt alone repaired nothing. B: short and empty is not helpful. D: only one style repaired anything.

**6. A.** The model wrote its reflection every time ("The range ... exceeds the maximum allowed of 31 days. I will split the query into two separate ranges."), and that sentence is text without a call, so our loop ended the run. 0 of 9 fixes, 9 of 9 announcements. Reflection needs outside feedback (the actionable message had it) and a shape in which it comes with the next call, not instead of it.
*Why not the others:* B: it fell, not rose. C: it obeyed. D: it changed the result completely.

**7. A.** Under a lock, the ledger checks the key and reserves it before the slow payment, and saves it with the refund after. The overlapping attempt finds the key reserved, raises `Transient("A refund with this key is being paid right now.")`, our code waits its backoff, and the next attempt finds the saved refund and returns it with `"repeat": true`. The run took 2.02 s and paid once.
*Why not the others:* B: nothing cancels the first attempt; it finishes. C: Python's threads do overlap while one waits (the payment's wait), which is why the reservation is needed. D: the model saw nothing until the end.

**8. C.** P(works) = 1 − rateᵏ = 1 − 0.3³ = 1 − 0.027 = 0.973. The fault injector, with seed 42, measured 0.9713 over 10,000 calls, and 1.39 attempts per call on average, because most calls work at the first attempt.
*Why not the others:* A: 0.7 is one attempt. B: 0.91 is two attempts (1 − 0.3²). D: 0.999 is three attempts at a rate of 0.1.

**9. C.** The message said what happened and what to do ("do not call it again; answer what you can; do not guess; tell the user what you could not check"), and the model did exactly that, at the same cost. The bare message gave no direction: the model retried a dead tool once, and three times filled the gap with claims such as "the handbook typically outlines ... often 14 to 30 days". A fallback search then brought the handbook part back in 5 of 6.
*Why not the others:* A: the answers differed a lot. B: the handbook parts were not answered at all with the actionable message (0 of 6), and that is right: the search never ran. D: the message told it not to call again, and it did not.

**10. A.** The rules wrap a tool and keep its name, description and schema, so the model sees the same tool and the loop needs no change; `search.function.attempts` records every attempt. The only change to earlier code is `ToolError` in `call_tool()`, and the earlier tests pass unchanged.
*Why not the others:* B: `run_agent()` is the same function. C: the rules live in our code, not in the prompt (only `RECOVER` is a prompt, and it is optional). D: the server never runs tools.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress) next to your quiz-before score.

Next: the [interview questions](#interview-questions).

### Answers: interview questions

Read these only after you have answered out loud. The words in **bold** are the proper technical terms: use them in a real interview. The plain explanation next to each one is for you, so you understand what you are saying.

#### 1. How should an agent handle a tool that fails?

- **Classify first.** A tool times out, raises, returns an error, or returns nothing. Behind these are **transient** failures (timeout, connection error, 503, 429: may pass) and **permanent** ones (bad arguments, not found, forbidden, a bug: come back every time). Each kind gets one action.
- **Transient: retry in code**, not in the model: a few attempts with exponential backoff and jitter, a deadline, a per-attempt timeout. Cheap (milliseconds, no tokens). On a search that failed half its calls, code retries gave 21 of 24 right answers against 16 of 24 when the model had to retry. Then a **fallback** tool, or an honest "this tool is down" to the model. Retry in one layer only, or the attempts multiply.
- **Bad arguments: feedback to the model.** An **actionable error message**: what was wrong (with the value sent), what to do, an example. Make sure the model knows to act on it: our Qwen3-8B answered every error with text promising the fix (0 of 8 repaired) until a one-line system prompt said that text ends the loop; then the actionable message repaired 5 of 9 calls, the bare one 0.
- **Not found, forbidden: tell the user** the real reason, and invent nothing (no guessed id, no "try again later").
- **Empty results** are answers, not errors: say "nothing found; try other words once, then tell the user", and let loop detection count them.
- **Actions** (side effects) need **idempotency keys** before any retry (question 2).
- **Observe:** record every attempt and its outcome; count failure kinds per tool per day; test with **fault injection** (seeded).

#### 2. An agent issues refunds. How do you make sure a retry never pays twice?

- **The danger is a timeout after the action**: the payment went through, the answer was lost, and the retry pays again. We reproduced it: a 1.5-second bank, a 1-second timeout, 4 attempts: 4 refunds. A timeout ends the waiting, not the work.
- **An idempotency key** per action, sent with every attempt; the **receiver** stores it with the result, returns the stored result for a repeat, and refuses to act twice (a UNIQUE key column). Stripe does this: it saves the first response for a key (even a 500) and replays it, compares parameters, keeps keys at least 24 hours.
- **Make the key once per action, never per attempt** (a new random key per attempt paid 4 times too). Making it from the scope (ticket, run) plus the canonical arguments also catches the model asking again in a later step; the scope keeps real second refunds apart.
- **Reserve the key before acting** so overlapping attempts cannot both pay: the second gets "in progress", backs off, and then receives the first result (ours: one refund, 2.02 s).
- **Without a key, a timed-out action is an unknown**: do not retry it, do not report a failure; tell the user it is being checked. On our model, a plain timeout message led to "the refund has been processed" in 10 of 10 runs, a success claimed without evidence; the "unknown" message led to "flagged for review; a person will confirm" in 5 of 5.
- **Around it:** check repeated calls before running them (loop detection), limits on amounts (above R$ 1,500 a team lead), human approval for what cannot be undone.

#### 3. Does self-correction (reflection) work for agents?

- **Definitions:** **reflection** or **self-correction** is the model looking at its failure, saying what went wrong, and changing course. *Reflexion* (Shinn and others, 2023) stores such lessons between attempts and reports large gains (91% on HumanEval against 80%), with feedback from tests and errors.
- **It depends on outside feedback.** *Large Language Models Cannot Self-Correct Reasoning Yet* (Huang and others, ICLR 2024): without external feedback, models "struggle to self-correct", and performance "even degrades". A tool error, a failed test or a validator is external feedback; "check your answer" alone is not.
- **What we measured:** asking for one sentence of reflection after each error did not help on Qwen3-8B. With a bare error the reflections were guesses; with an actionable error they repeated what the message said; and because the reflection was text without a call, our loop ended there: fixes fell from 4 of 9 to 0 of 9. The information that fixed calls was in the error message, not in the reflection.
- **How I would use it:** put the effort into the feedback (specific, actionable errors, validators); let the reflection happen where it does not end the turn (thinking mode, or text next to the call); measure it against the same agent without it, on the same cases; cap the number of repair rounds.

#### 4. A tool the agent needs is down. What should the user get?

- **Graceful degradation:** the parts that do not need the tool, answered; a clear sentence about what could not be checked; no guess dressed as a fact.
- **Tell the model plainly**, after the retries: "the tool is down; do not call it again in this run; answer what you can, do not guess what it would have said, and tell the user what you could not check." With a bare "The call failed.", our model invented claims about a handbook it never read in 3 of 6 questions and spent a run of 3 steps on a dead search; with the plain "not available" message it answered every order part and said what it could not check in 6 of 6, inventing nothing.
- **A fallback tool** (a cached copy, a simpler search, another provider) can fill the gap: ours brought the handbook part from 0 to 5 of 6, at more tokens (2,255 against 1,444 per question). It is worse by design: it missed one page and the model then said "the handbook does not provide" it, and only 1 of 6 answers mentioned the backup. Measure the fallback like any tool, and make the note about it hard to ignore.
- **Operationally:** a per-tool health signal, a **circuit breaker** (stop calling a tool that keeps failing, for a while), alerts on rising failure counts.

#### 5. What makes a good error message for a tool?

- **Its reader is the model**, and it is the only information the model has about what went wrong. Anthropic's advice: error responses that "clearly communicate specific and actionable improvements", not opaque codes or tracebacks.
- **Say what was wrong, with the value sent**: "'Rio Grande do Sul' is not a state code."
- **Say what to do next, with an example**: "Use the two-letter code, such as SP, RJ or BA." Computed help is best: our category error listed the three closest real names, and both category questions were repaired.
- **Say who acts**: "tell the user", "do not guess the missing characters", "do not split it into smaller refunds". Our model passed advice meant for itself to the user ("please use RS and call again") when the message did not say who calls.
- **Keep it short**, and different for each kind: retry advice only for transient failures.
- **Our numbers:** with the prompt `RECOVER`, bare 0 of 9 repaired, a code 0 of 9, actionable 5 of 9; for questions that cannot be repaired (private data, an unknown id), the actionable message gave the real reason in 4 of 4, the bare one in 1 of 4 (and blamed the user's order id).

---

<!-- nav:start -->
**Previous:** [158 · Knowing when to stop](158-knowing-when-to-stop.md) · **Next:** [160 · Tools the model uses correctly](160-tools-the-model-uses-correctly.md) · [Phase 14: From chat to agent](README.md) · [Roadmap](../../ROADMAP.md)

**Next milestone:** *The assistant asks your own model about a delivery.* (The agent asks a model, in 4 iterations)
<!-- nav:end -->
