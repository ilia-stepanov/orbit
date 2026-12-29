# 158 · Knowing when to stop

`AI` · `Build` · [Phase 14: From chat to agent](README.md) · 30 minutes

**Goal:** make the agent loop stop for good reasons, and say why it stopped. Provoke real loops on our model (a search that always says "more pages", a request setting that forbids a final answer, an answer that runs into the length limit), add the guards that catch them (limits on steps, time, tokens and money, and loop detection), record a **stop reason** in every run, and give the user an honest partial answer instead of silence. Then measure how small mistakes pile up over many steps, on chain questions of growing length.

**You will learn:** what a termination condition is, and why the model's own final answer is not enough; a step limit, a time limit (wall clock), a token budget and a money budget (tokens × an assumed price), and why each is checked **before** the next step; a timeout for one model call, and what our server does with an answer nobody waits for any more; three kinds of loop detection (the same call again, a ping-pong of two calls, steps that bring nothing new) and their false alarms; what the user should see when the agent stops without an answer; compounding error, the formula p^n read out loud, and a real check on chains of 1 to 6 orders; how to choose the numbers; and how frameworks (the OpenAI Agents SDK, LangGraph) do the same.

**Words you need first:**

- **Terminal:** the text window where you type commands. All commands on this page run in the project folder, `~/orbit`.
- **The model server:** our program that keeps the language model **Qwen3-8B** loaded on a graphics card and answers requests in the shape of OpenAI's API (`src/orbit/serving/llm_server.py`). It is **stateless**: it keeps nothing between two requests, so every request carries the whole conversation. It writes one **token** (a small piece of text) at a time, and stops at `max_tokens`, the most tokens an answer may have ('Messages, roles and the context window').
- **Tool, tool call, tool result:** a **tool** is a function of our program that the model may ask us to run; a **tool call** is that request (a name and arguments as JSON text); the **tool result** goes back in a message with the role `tool`. **`tool_choice`** says whether the model may call (`"auto"`), must not (`"none"`) or must (`"required"`) ('Function calling').
- **The agent loop:** `run_agent()` in `src/orbit/agent/loop.py`: ask the model, run the tools it asks for, send back the results, repeat until it answers without a tool call (the **final answer**), or until `max_steps` requests. A **step** is one request plus the calls it asked for ('The agent loop from scratch').
- **Median:** the middle value when the values are sorted. Unlike the average, one slow run does not move it much.

> **From Olu, engineer on call:** Last night the test assistant kept one customer waiting while it asked a ticket search for page 2, page 3, page 4, all of them empty, until it hit its step limit and then said nothing at all. Another run asked for the same lookup eight times in a row. I want hard limits on how long and how much one question may take, a clear note in every run of why it stopped, and an honest message to the customer when it stops without an answer, so that nobody waits in silence and nobody pays for a loop.

## How to use this page

Everything for this iteration is on this one page. Work from top to bottom, and do not look at the answers before you have answered.

| Step | What you do | Time |
|---|---|---|
| [Quiz before](#quiz-before) | Answer 10 questions about earlier iterations, then check them | 5 min |
| [Theory](#theory) | Read the ideas behind this iteration | 5 min |
| [Practice](#practice) | Provoke loops, watch the limits catch them, measure compounding error | 10 min |
| [Quiz after](#quiz-after) | Answer 10 questions about what you did, then check them | 5 min |
| [Interview questions](#interview-questions) | Answer two out loud, then compare with the model answers | 5 min |
| [Finish](#finish) | Write down your scores and what you measured, and save your work | 2 min |
| [Answers](#answers) | All the answers, at the end of the page | |

## Quiz before

All 10 questions come back to what earlier iterations taught. Most are about the loop that this page puts limits on ('The agent loop from scratch': its guard, its cost per step, its stopping signal, and the warning about agents in Anthropic's essay) and about forced calls ('Function calling'); one is about the room a conversation has ('Messages, roles and the context window'). Three come from further back, from pages that met the same question, "when does this loop end?", in other places: the last page of an API ('Get data from an API'), the proof that binary search ends ('Drill: binary search without mistakes') and the brakes of a decision tree ('Grow the tree, then stop it'). Each one is marked *review* with the iteration it comes from. Write your answer on the **Your answer** line under each question, or run `uv run python scripts/quiz.py 158` to answer by clicking. Answer all 10 first, and only then check them in [Answers: quiz before](#answers-quiz-before) at the end of this page.

A few words used below: the **agent loop** asks the model, runs the tools it asks for, sends back the results and repeats until the model answers without a tool call; a **step** is one request to the model plus the calls it asked for; a **token** is a small piece of text that the model reads or writes as one unit.

**1.** *(review: 'The agent loop from scratch')* `run_agent()` has a guard, `max_steps=8`. On the 30 questions of that page, asked 3 times each with the loop (90 runs), how often did the guard fire, and what was the most steps a run took?

- A. It fired on every chain question, at 8 steps
- B. It fired 6 times; the most was 8 steps
- C. It fired once, on the greeting
- D. It never fired; the most was 4 steps

**Your answer:**

**2.** *(review: 'The agent loop from scratch')* The four steps of one run read 503, 644, 2,633 and 2,691 prompt tokens. How many tokens did the model read in the whole run?

- A. 2,691
- B. 3,838
- C. 4,000
- D. 6,471

**Your answer:**

**3.** *(review: 'The agent loop from scratch')* In `run_agent()`, what is the one signal that the model is done?

- A. Its answer has text and no `tool_calls`: that text is the final answer, and the loop returns
- B. The loop counts the tools: when each tool was used once, it stops
- C. The model writes the word "FINISH"
- D. The tool results stop changing

**Your answer:**

**4.** *(review: 'Function calling')* With `tool_choice: "required"` (every answer must be a tool call), "Hi! Who are you?" became a handbook search whose query never ended ("about me, who am i, introduction, overview, ..."). Why could it go on, and how did it end?

- A. The server ran the search again and again until it found something
- B. The grammar of a forced call allows any text inside a string, so the model kept writing until `max_tokens` (400) cut it after 24 seconds; the cut block stayed in `content` with `finish_reason: "length"`
- C. The handbook search returned the query back to the model, which repeated it
- D. The model wrote a closing bracket, but the server ignored it

**Your answer:**

**5.** *(review: 'The agent loop from scratch')* On the 10 questions that need two or more calls, what did the loop cost compared with one round, and why?

- A. Fewer tokens, because the loop sends the tool descriptions only once
- B. About 54% more tokens (a median of 2,262 against 1,465), because every step re-reads the growing conversation; the time was about the same, because one round's failures were slow too
- C. Exactly twice the tokens, because it always takes two rounds
- D. The same tokens, because the server keeps the conversation between requests

**Your answer:**

**6.** *(review: 'Messages, roles and the context window')* Qwen3-8B's context window (the most tokens it handles at once, prompt and answer together) is 40,960 tokens. Our chat keeps 512 tokens for the answer. How far may the conversation grow?

- A. 40,448 tokens
- B. 40,960 tokens
- C. 41,472 tokens
- D. 81,920 tokens

**Your answer:**

**7.** *(review: 'The agent loop from scratch')* Anthropic's essay *Building effective agents* warns about one price of an agent's autonomy (the model choosing its own steps). Which?

- A. That agents cannot use tools
- B. That agents always need a framework
- C. That agents must run at temperature 1
- D. "The autonomous nature of agents means higher costs, and the potential for compounding errors"

**Your answer:**

**8.** *(review: 'Get data from an API')* Our client fetches a long list from a partner's API page by page. How does it know it has the last page, and what guards it against a server that never stops sending pages?

- A. It stops at the first page shorter than the limit, and has no other guard
- B. It follows the API's own signal (our partner sends `"next_cursor": null`), stops with an error if the same cursor comes back twice, and stops after 10,000 pages
- C. It stops after 60 seconds, whatever it has
- D. It asks for pages until the server answers 404

**Your answer:**

**9.** *(review: 'Drill: binary search without mistakes')* Why does the loop `while lo < hi:` of `lower_bound` always end?

- A. Because Python stops every loop after 1,000 rounds
- B. Because the list is sorted
- C. Inside the loop lo ≤ mid < hi, so `lo = mid + 1` or `hi = mid` makes the size hi − lo smaller by at least one in every round, and a whole number at least 0 cannot shrink forever
- D. Because mid is always exactly in the middle

**Your answer:**

**10.** *(review: 'Grow the tree, then stop it')* scikit-learn's decision tree has four brakes (`max_depth`, `min_samples_split`, `min_samples_leaf`, `min_impurity_decrease`). What are their default values, and what happens with them?

- A. `max_depth=5` and the others small, so the default tree is small
- B. They are chosen automatically on validation data
- C. All off (`max_depth=None`, `min_samples_split=2`, `min_samples_leaf=1`, `min_impurity_decrease=0.0`): the tree grows until its leaves are pure, 6,906 leaves on our orders, and learns them by heart
- D. `max_depth=10`, which stops every tree at ten questions

**Your answer:**

**Done?** Check yourself in [Answers: quiz before](#answers-quiz-before), then come back and read the theory.

## Theory

Why an agent may not stop, the rules that stop it, three ways to notice a loop, what the user sees, the code, what we measured, how mistakes pile up over many steps, and how to choose the numbers. Every number below was measured on our server, Qwen3-8B in fp16 on one Tesla V100, at temperature 0 (the model always takes its most likely next token, so a run can be repeated). Every new word is explained the first time it appears.

**Quick reminder.** An **agent** is a program in which the model chooses the next step: which tool to call, with what, and when it has enough to answer. Our **agent loop** carries out its choices: ask the model, run the calls, send back the results, again and again. The loop ends when the model answers without a tool call.

### 1. An agent that does not stop

The loop of 'The agent loop from scratch' trusts the model to stop. On its 30 questions that worked: the most steps were 4, and the guard of 8 steps never fired. But the model stops only when it believes it is done, and some situations never let it believe that. We built three of them on purpose, each a real kind of bug ([`scripts/agent_limits_demo.py`](../../scripts/agent_limits_demo.py), practice step 3):

- **A tool that always says "there is more".** A made-up ticket search, `search_tickets(query, page)`, that never finds anything but always answers `{"results": [], "page": 2, "more_pages": true}`, with a system prompt (the instructions at the start of the conversation) of the kind many agents get: "If a search finds nothing, search again with other words or the next page. Only answer when you have found it." Qwen3 asked for page 1, page 2, page 3, ... page 8, and the guard stopped it with no answer. (Without that system prompt it gave up after one empty page and asked the user what to do: the instructions made the loop.)
- **A setting that forbids a final answer.** `tool_choice: "required"` in every request of the loop means the model **must** call a tool every time, so it can never write a final answer. On "How many days are there from 2018-03-01 to 2018-08-15?" it called `days_between("2018-03-01", "2018-08-15")`, got 167, and called it again, eight times, with the same arguments. Code that sets "required" to make sure the model uses its tools makes this mistake.
- **An answer that runs into the length limit.** The same setting on "What is the status of order 00010242fe8c5a6d1ba2dd792cb16214?" went order, days, and then a handbook search whose query never ended ("late delivery compensation and returns and refunds ... and what Orbit gives back and what Orbit gives back ...") until `max_tokens` (400) cut it. The server could not read the cut call, so it sent it back as text with `finish_reason: "length"`, and the old loop took that broken text for the final answer and showed it to the user.

The numbers of the first two, with the old loop:

| Provoked loop (old loop, `max_steps=8`) | Steps | Tokens | Seconds (median of 3) | What the user saw |
|---|---|---|---|---|
| Ticket search that always says "more pages" | 8 | 3,764 | 12.5 | nothing |
| `tool_choice: "required"` | 8 | 5,937 | 22.1 | nothing |

A guard of 8 steps limits the damage, but it is blunt: it waits for step 8 even when step 3 already shows the loop, and it says nothing about why. And our model is small and fast; a paid model with a big context and slow tools would spend minutes and money in the same circles. An agent can also go wrong the other way, by **stopping too early**: part 4 shows a run that ended with "I will now call `delivery_rule` ..." and never called it.

### 2. Termination conditions

A **termination condition** is a rule that ends the loop. The normal one is the model's final answer. The others are guards for when the model does not stop by itself. Anthropic's essay *Building effective agents* says it in one sentence: "The task often terminates upon completion, but it's also common to include stopping conditions (such as a maximum number of iterations) to maintain control." The guards of our loop, in [`src/orbit/agent/limits.py`](../../src/orbit/agent/limits.py):

| Guard | Limits | Our setting (`Limits()`) | Everyday picture |
|---|---|---|---|
| **Step limit** (`max_steps`) | requests to the model | 8 | "you may ask at most 8 questions" |
| **Time limit** (`max_seconds`) | seconds on the wall clock for the whole run | off by default | a parking meter |
| **Token budget** (`token_budget`) | all tokens read and written by all requests | off by default | a phone plan with so many minutes |
| **Money budget** (`money_budget`) | dollars, at a price per token | off by default | pocket money |
| **Timeout** of one model call | seconds of waiting for one answer | the client's setting | a kitchen timer for one dish |

The **wall clock** is the clock on the wall: real seconds, with every wait included (the model, the tools, the network). A time limit on the wall clock is what a user feels.

**Check before the step, not after.** Each step re-reads the whole conversation, so it costs at least as much as the one before ('The agent loop from scratch'). The loop therefore asks, before every request: "would the next step cross the line?"

```
stop if   tokens spent + (last prompt + last completion) > token budget
```

Read it out loud: "stop if the tokens spent so far, plus the tokens the last request read and wrote, are more than the budget". The next request reads everything the last one read, plus what the model wrote, plus the new tool results, so the last prompt plus the last completion is a lower bound on the next prompt (a lower bound is a value the real number cannot be below). Worked example, the ticket loop: its eight requests read 251, 306, 361, ..., 636 tokens (each 55 more than the one before) and wrote about 27 each. With a budget of 1,000 tokens: after two steps 251 + 306 + 54 = 611 tokens are spent (54 written in all), and the next step would read at least 306 + 27 = 333 more; 611 + 333 = 944 is under 1,000, so step 3 goes. After three steps about 999 are spent, and 999 + 388 > 1,000: stop before step 4, not after it. The time limit works the same way, with the seconds of the last step as the guess for the next one.

**Money is tokens times a price.** Our model runs on our own card and has no price. To talk about money, the code uses an **assumed** price, made up and round so that the arithmetic is easy: $0.50 per million prompt tokens (read) and $2.00 per million completion tokens (written). These are not the prices of any real service; written tokens cost more than read ones on most paid services, so they cost more here too.

```
cost = prompt tokens × 0.50 / 1,000,000 + completion tokens × 2.00 / 1,000,000   (dollars, ASSUMED prices)
```

Read it out loud: "the cost is the tokens read times fifty cents per million, plus the tokens written times two dollars per million". Worked example, the ticket loop with the old loop: it read 3,548 tokens and wrote 216 (3,764 in all), so cost = 3,548 × 0.50 / 1,000,000 + 216 × 2.00 / 1,000,000 = $0.001774 + $0.000432 = **$0.002206**. One loop costs a fifth of a cent. A thousand customers a day, each caught in such a loop, cost $2.21 a day for nothing at these prices; a larger model with a higher price, longer tool results or more steps multiplies that. A budget turns "this question may cost at most ..." into a rule.

**The timeout of one model call** belongs to the client that sends the request, not to the loop: our `http_post(server, timeout=...)` and `ModelClient(timeout=...)` give up waiting after so many seconds ('A client that survives errors'). With limits, the loop catches that error and stops with the reason `model_error`, instead of crashing. We measured what happens behind it (practice step 5): a client that waits 2 seconds for a 250-word letter gave up after 2.0 s, and a tiny request sent right after waited **13.9 s**, because our server, which answers one request at a time, kept writing the letter that nobody was waiting for any more. A timeout ends the waiting, not the work. That is why `max_tokens` matters too: it is the limit the server itself obeys.

### 3. Loop detection

A step limit fires late. **Loop detection** notices the circle itself, earlier. Our `Watch` class checks three patterns:

1. **The same call again** (`repeated_call`). Every call is written as one fixed text, its **call key**: the tool's name and its arguments, read as JSON and written again with the keys sorted, so that `{"b": 1, "a": 2}` and `{"a":2,"b":1}` count as the same. One call may run `max_same_call` times (2 by default); when the model asks for it a third time, the run stops. At temperature 0, the same call gives the same result, so asking a third time cannot teach the model anything new.
2. **A ping-pong** (`ping_pong`). The last four steps go A, B, A, B: two different steps in turn, like two people each holding a door for the other. The check compares whole steps (all the call keys of a step), so it fires at the fourth step, one step before the third A would.
3. **No progress** (`no_progress`). A step brings something new if at least one of its calls worked, gave a result that is not **empty**, and gave a result never seen before in the run. Empty means no data: `""`, `[]`, `{}`, `null`, or JSON whose lists are all empty, such as `{"results": [], "page": 2, "more_pages": true}`. After `max_idle_steps` steps in a row with nothing new (3 by default), the run stops: the agent is busy, but not getting closer.

**Check the calls before running them.** The checks of 1 and 2 run on the calls the model asked for, before our code runs them. A call that is not run still gets a tool message ("Not run: the agent stopped here (repeated_call)."), because the server refuses a conversation with a call left unanswered. Checking first matters most for tools that act: a third refund that never happens is better than a third refund that is noticed afterwards ('When tools fail' adds idempotency keys for the same reason).

What each one caught (practice step 3):

| Provoked loop | Old loop: steps, tokens, seconds | With `Limits()`: steps, tokens, seconds | Stop reason |
|---|---|---|---|
| Ticket search, always "more pages" | 8, 3,764, 12.5 s | **3, 999, 4.7 s** | `no_progress`: 3 steps with only empty results |
| `tool_choice: "required"` | 8, 5,937, 22.1 s | **3, 1,777, 9.8 s** | `repeated_call`: the same `days_between` a third time |
| `"required"` on the order question | 3, 2,320, 29.2 s; broken text shown | 3, 2,320, 29.4 s | `cut_off`: the answer ran into `max_tokens` |
| The normal 4-step question of 'The agent loop from scratch' | 4, 6,688, 13.7 s | 4, 6,688, 13.7 s | `answer`: nothing changed |

The ticket search changed its arguments at every step (page 1, 2, 3), so the same-call check could not see it; the no-progress check did. The "required" loop repeated one call exactly, so the same-call check caught it first. And the normal question ran exactly as before, with the same answer and the same tokens: the guards cost nothing when nothing is wrong. The time columns are medians of 3 runs; the steps and tokens were the same in all three.

**False alarms and misses.** Every detector makes two kinds of mistake. A **false alarm** stops a run that was fine: a legitimate chain of the same three tools for six orders looks like a repeating pattern by tool **names**, which is why our checks compare full calls with their arguments, never names alone. The no-progress check has its own false alarm: two orders that both took 13 days give the same result, "13", and the second one counts as "seen before" (it takes three such steps in a row to stop a run, and the chain questions of part 6 switch this check off). A **miss** lets a loop run on: the ticket search escaped the first two checks by changing its page number, and a tool that answered "busy, try again in 5 s", then "... in 10 s" (new, not empty, useless) would escape the third as well. The step limit stays the net under every other rule. Our circle of two made-up tools (`seller_state` says "now call `delivery_rule`", `delivery_rule` says "call `seller_state` first") went `delivery_rule("BA")`, `seller_state`, `delivery_rule("BA")` again: the same call twice is allowed (`max_same_call=2`), and one more `seller_state` would have made A, B, A, B and stopped the run as a ping-pong. The model left the circle by itself instead (part 4 shows how badly). Tune the detectors on your own traces: count how often each fired on runs that a person marked as good or bad.

### 4. The stop reason, and what the user sees

Every run now records **why it stopped**, in `AgentRun.stop_reason`, with the numbers in `stop_detail`:

| `stop_reason` | Meaning | `stop_detail`, an example from our runs |
|---|---|---|
| `answer` | the model gave a final answer (the normal end) | |
| `step_limit` | `max_steps` requests and no final answer | 8 of 8 steps used |
| `time_limit` | the time is used up, or the next step would cross it | 20.0 s used, the next step needs about 10.0 s more, the limit is 25 s |
| `budget` | the tokens or dollars are used up, or the next step would cross the budget | 320 tokens used, the next step reads at least 220 more, the budget is 500 |
| `repeated_call` | the same call asked for once too often | days_between({"end": "2018-08-15", "start": "2018-03-01"}) asked for the 3rd time |
| `ping_pong` | two steps in turn, twice | |
| `no_progress` | `max_idle_steps` steps in a row with nothing new | 3 steps in a row with only errors, empty or old results |
| `cut_off` | the answer ran into `max_tokens` | 400 tokens written |
| `model_error` | the model server did not answer in time, or failed | ReadTimeout: timed out |

The stop reason is what Olu needs at night: count the reasons per day, and a jump in `no_progress` or `repeated_call` is a broken tool or a bad prompt, found before the customers complain. 'See what the agent did: tracing' saves it with every run.

**What the user sees.** A run that stops without an answer must not end in silence. `AgentRun.reply()` gives the final answer, or else `AgentRun.partial`, an honest **partial answer**: that the agent stopped and why, what it found, and what is missing. There are two ways to write it, and we measured both (practice step 4):

- **Our code writes it** from the steps (`partial_answer()`): free, instant, and it cannot invent anything, because every fact in it is a tool result. On the "required" loop the user read: "I could not finish this question: I asked for the same lookup with the same values again and again (...). What I found before stopping: - days_between(...): 167. I did not get to a final answer from these results." Honest, but raw: it does not do the last bit of work.
- **The model writes it** (`Limits(wrap_up=True)`): one more request without tools, `tool_choice: "none"`. How you ask matters. We stopped the 6 chain questions of 'The agent loop from scratch' after one step and asked both ways:

| Asking for an answer after a stop, 6 chain questions | Cut off or repeating | Right fact in the answer |
|---|---|---|
| `tool_choice: "none"` and nothing else (as one round did) | 2 of 6 (" touchdowns" until `max_tokens`) | 1 of 6 |
| `tool_choice: "none"` plus the `WRAP_UP` message: "Stop calling tools now. Using only the tool results above, answer the question as far as you can, and say clearly what you could not find out." | **0 of 6** | 3 of 6 |
| Our code's summary from the steps | 0 of 6 | 0 of 6 (it only lists what the tools returned) |

Without the message, the model still wanted to call `days_between` and, forbidden, escaped into " touchdowns" exactly as one round did in 'The agent loop from scratch'. With the message, it knew the rules had changed: it worked out what it could from the results and said what it could not. On the two questions that also needed the handbook it wrote the days and then "I could not find specific information from the handbook about what compensation ...": no invented rule this time, unlike the "1% discount" of one round. Its weak spot was arithmetic in its head: 44 days where the truth is 43 (the tool would have said 43), and the plain request said "8 days before" where the truth is 9. A wrap-up answer is the model's best guess from what it has, so mark it as such. One plain request also announced a step it could not take ("I will now search the handbook ...") and stopped there. So: with `wrap_up=True` our loop sends the `WRAP_UP` message, checks the answer (`finish_reason` must not be `"length"`, and `trim_repetition()` must find no tail of the same words repeated), and falls back to our own summary if the check fails. The wrap-up is one more request: it costs tokens and time beyond the budget that stopped the run, so it has its own `max_tokens` (`wrap_up_tokens`, 400).

**A cut answer is not a final answer.** With limits, an answer that ends with `finish_reason: "length"` stops the run with `cut_off`, and the user gets what was written without a broken `<tool_call>` block and without a repeated tail (`trim_repetition()` cuts a group of 1 to 6 words repeated at least 5 times at the end), marked "(My answer ran into the length limit and was cut off here.)", or, if nothing useful is left, the summary of the tool results.

**Stopping too early.** The opposite failure exists too. In our circle of two tools, the run ended after 4 steps with "Therefore, I will now call the `delivery_rule` function with the seller's state, **SP**.": text without a call, so the loop took it as the final answer, and the promised call never happened. Earlier tries gave "Let me try searching with different keywords." and "I'll check again shortly. Please wait." as final answers. Our stopping rule ("text means done") cannot tell a promise from an answer. Fixes exist (tell the model in the system prompt that text ends the conversation; check the final answer with a pattern or a grader model and send "go on" once), and each needs measuring; this page records the problem.

### 5. The code: limits as a small module

The loop stays readable: the rules live in [`src/orbit/agent/limits.py`](../../src/orbit/agent/limits.py), and `run_agent()` calls them at three points:

```python
while True:
    reason = watch.before_request(run.steps)  # 0. steps, time, budget: may we take a step?
    if reason:
        return stop(*reason)
    ...  # 1. ask the model (a timeout or error ends the run with "model_error")
    if not calls:  # 3. a final answer, unless it was cut off at max_tokens
        ...
    reason = watch.check_calls(calls)  # 2. the same call again? a ping-pong? before running
    for call in calls:
        ...  # run the call, or answer it with "Not run: the agent stopped here (...)"
    reason = reason or watch.after_tools(step.calls)  # did this step bring anything new?
    if reason:
        return stop(*reason)
```

`stop()` records the reason and writes the partial answer. Using it:

```python
from orbit.agent.limits import Limits
from orbit.agent.loop import run_agent

limits = Limits(max_steps=8, max_seconds=60, token_budget=20_000, money_budget=0.01)
run = run_agent(question, tools, limits=limits, temperature=0, max_tokens=400)
print(run.stop_reason, run.stop_detail)  # "answer", or why it stopped, with the numbers
print(run.reply())  # the final answer, or the honest partial answer
print(run.cost())  # dollars at the ASSUMED prices
```

**Backward compatible** (old calls behave exactly as before). Without `limits`, `run_agent()` uses only `max_steps`, checks no loops, and lets an error of the server raise, as before; a cut answer is still returned as the answer. What is new for old calls is only added information: `stop_reason` (`"answer"`, `"step_limit"` or `"cut_off"`), `partial` when there is no answer, and `finish_reason` in every step. The 11 tests of 'The agent loop from scratch' pass unchanged, and 21 new tests in [`tests/test_agent_limits.py`](../../tests/test_agent_limits.py) check every rule with a fake model and a **fake clock** (a clock that moves only when the test says so, so that a 25-second time limit is tested in a millisecond).

### 6. Compounding error: small mistakes pile up

**Compounding error** is what happens to small chances of a mistake over many steps: each step must be right for the end to be right, so the chances multiply. If each step is right with probability p (a number between 0 and 1: 0.9 means right 9 times in 10), and the steps are independent (one step's luck does not change the next one's), then

```
P(all n steps right) = p × p × ... × p  (n times)  =  pⁿ
```

Read it out loud: "the chance that all n steps are right is p to the power n: p multiplied by itself n times". Worked example with a number we measured in 'Function calling': the model's first answer asked for exactly the right calls in 16 of 18 questions, so p = 16 ÷ 18 ≈ 0.889. A task of 5 such steps in a row would be right with probability 0.889⁵ = 0.889 × 0.889 × 0.889 × 0.889 × 0.889 ≈ 0.56: a coin toss, from steps that each look "almost always right". Turned around: to finish 10 steps right 9 times in 10, each step must be right with p = 0.9^(1/10) ≈ 0.990, "the tenth root of 0.9", 99 times in 100.

This is why the essay warns of "the potential for compounding errors", and why long agent runs are fragile: a wrong number at step 2 is not only one mistake; every later step builds on it.

**A real check.** We asked chain questions of growing length ([`scripts/agent_limits_demo.py --chains`](../../scripts/agent_limits_demo.py), practice step 6): "Start with the date 2018-01-01. Then, for each of these orders, one after the other: look up the order, count the days from its purchase to its delivery, and move the current date forward by that many days. Orders: ... What is the final date?" Each order is one **hop**: three calls (`order_status`, `days_between`, and a new tool `add_days`), each needing the one before, and each hop needing the date of the hop before. The right dates were worked out from the database first. Six questions for each length, every order used once, at temperature 0:

| Orders in the chain (hops) | 1 | 2 | 3 | 4 | 6 |
|---|---|---|---|---|---|
| Final date right, no system prompt | 5 of 6 | 0 of 6 | 0 of 6 | 0 of 6 | 1 of 6 |
| Final date right, with the system prompt `ONE_AT_A_TIME` | 4 of 6 | 4 of 6 | 3 of 6 | 1 of 6 | 5 of 6 |
| pⁿ with p = 0.81 (measured per hop, with the prompt) | 0.81 | 0.65 | 0.53 | 0.43 | 0.28 |
| Steps per question, median (with the prompt) | 4 | 7 | 10 | 13 | 19 |
| Seconds per question, median (with the prompt) | 9.1 | 16.6 | 25.3 | 34.8 | 55.5 |

**Without a system prompt, the model fell off a cliff, not a slope.** One order: 5 of 6 right. Two or more: almost nothing. The steps show why: after looking up all the orders at once (that part is fine: the lookups do not depend on each other), it wrote the calls of every later hop **in one answer**, before it had the results they needed, and filled the gaps with guesses: `days_between("2018-01-01", "2018-03-21")` (the start date mixed with an order's date), then `add_days("2018-03-21", 16)` on the wrong date; or `add_days("2018-08-02", 155)`, a number no tool had returned. The final answers then stated the wrong date with confidence. These mistakes are not independent coin flips: a longer question changed the model's way of working, and all the hops after the first went wrong together. pⁿ assumes independent steps, so it is the **optimistic** case. Four of the twelve runs with 4 or 6 orders did not even end by themselves: lost among its own guesses, the model asked for the same `add_days` a third time (for example `add_days("2018-01-01", 17)`), and `repeated_call` stopped them.

**With one sentence of system prompt, it went step by step.** `ONE_AT_A_TIME` says "Make one tool call at a time, and wait for its result before you choose the next call. Never guess a number or a date that a tool can give you." The model then took about three steps per order (median 4, 7, 10, 13 and 19 steps), and got 17 of 30 final dates right instead of 6 of 30. We counted the hops too: a hop counts as right when the right date after it appears in the run, and it is only counted when the hop before it was right. With the prompt, 55 of 68 such hops were right: p = 55 ÷ 68 ≈ 0.81 per hop. Worked example: four hops in a row are all right with probability 0.81⁴ = 0.81 × 0.81 × 0.81 × 0.81 ≈ 0.43, a bit less than half; the chains of 4 orders came out at 1 of 6 (0.17). The first four lengths fall about as the formula says (0.67, 0.67, 0.50, 0.17 against 0.81, 0.65, 0.53, 0.43); the six-order chains came out at 5 of 6, better than all the others. With 6 questions per length, one question more or less moves a share by 0.17, so these counts are a rough check of the idea, not a measurement of the curve: that would take hundreds of questions per length.

What the check teaches, beyond the formula: long chains fail in two ways, by small independent slips that multiply (pⁿ) and by a change of behavior that breaks every later step at once; and the cheapest fixes are structural: one call at a time for steps that depend on each other, tools for every number (the wrap-up's "44 days" came from counting in its head), fewer steps where a workflow can do the fixed part, and a check after each step before the next one builds on it. The time grows with the steps as well: 55.5 s for six orders.

### 7. Choosing the numbers

Limits that are too tight stop good runs (false alarms); limits that are too loose let loops spend. Choose them from measurements, not from taste:

- **Steps:** look at the steps of good runs. Our 90 good runs of 'The agent loop from scratch' took a median of 2 steps and at most 4, so 8 leaves room; a chain of 6 orders needs about 20, so a task like that needs its own, larger limit (our chain runs used 3 × orders + 3). One fixed number for every question is a compromise.
- **Tokens and money:** take a high percentile of good runs (a percentile is the value below which that share of the runs falls: 95% of runs cost less than the 95th percentile) and add room. Our normal 4-step question took 6,688 tokens; a budget of 20,000 would never touch it, but stops a loop long before the context window (40,960 tokens) is full.
- **Time:** start from the user. A person in a chat waits seconds, not minutes; a report written overnight can take an hour. Our normal question took 13.7 s.
- **Loop detection:** start strict on calls that act (refunds, e-mails: never the same call twice) and looser on calls that read.
- **Watch the reasons.** Count the stop reasons per day. A run that stops is not a failure of the guard; it is the guard doing its job, and the count says which tool or prompt to fix.

Frameworks do the same with other names. The OpenAI Agents SDK's runner counts **turns**: "Each turn counts toward `max_turns` (10 by default)", and when another turn would exceed it, "the runner raises `MaxTurnsExceeded` by default". LangGraph (a library that runs agents as graphs of steps) has a `recursion_limit` on its steps: "When the limit is exceeded, LangGraph raises `GraphRecursionError`", with a default of 10,007 steps since its version 1.1.4, high enough that it is a net, not a rule. Neither replaces knowing why your agent loops.

### Key terms

| Term | Meaning |
|---|---|
| **Termination condition** | A rule that ends the agent loop: the model's final answer, or a guard (steps, time, budget, a detected loop) |
| **Step limit** | The most requests to the model in one run (`max_steps`); the simplest guard, and the net under all the others |
| **Time limit** | The most wall-clock seconds for one run; checked before each step |
| **Budget** | The most tokens, or dollars (tokens × a price), that one run may spend; checked before each step with the next step's least cost |
| **Loop detection** | Noticing that an agent goes round in circles: the same call again, two steps in turn (ping-pong), or steps that bring nothing new |
| **Call key** | One call written as a fixed text (name and arguments with sorted keys), so that equal calls can be counted |
| **No progress** | A step whose calls gave only errors, empty results or results seen before |
| **Stop reason** | The word that says why a run ended, such as `answer`, `step_limit` or `repeated_call`, recorded with the numbers |
| **Partial answer** | What the user gets when the run stops early: why it stopped, what was found, what is missing |
| **Timeout** | The longest wait for one thing, such as one answer of the model server; it ends the waiting, not the server's work |
| **Compounding error** | Small chances of a mistake at each step that multiply over many steps: pⁿ for n independent steps |
| **Wall clock** | Real time, every wait included, as a user feels it |

### Common mistakes

- Relying on `max_steps` alone. It fires late, says nothing about why, and the user gets silence.
- Setting `tool_choice: "required"` inside an agent loop. The model can never give a final answer; ours called the same tool eight times.
- Checking the budget after the step. The next step re-reads everything, so it is the most expensive one so far: check before you send it.
- Comparing tool names to detect loops. A good chain repeats names; compare the full calls with their arguments.
- Showing a cut answer as the final answer. `finish_reason: "length"` means it is not finished; ours was a broken tool call.
- Asking for a last answer with `tool_choice: "none"` and nothing else. Without a message that says "stop and sum up", our model wrote " touchdowns" until the length limit in 2 of 6 cases.
- Believing a timeout stops the server. Ours kept writing for 13.9 s after the client gave up.
- Trusting "almost always right" steps over many steps. 0.889 per step is 0.56 over five steps.
- Letting the model write dependent calls in one answer. Ours guessed the numbers that earlier calls had not returned yet; "one tool call at a time" in the system prompt took the chains from 6 to 17 right out of 30.
- Treating every stop as a bug of the guard. A stop is information: count the reasons, fix the tool or prompt behind them.

### Read more

- Erik S. and Barry Zhang (Anthropic), [*Building effective agents*](https://www.anthropic.com/engineering/building-effective-agents) (December 2024): stopping conditions, and the warning about compounding errors.
- OpenAI Agents SDK, [*Running agents*](https://openai.github.io/openai-agents-python/running_agents/): `max_turns`, `MaxTurnsExceeded` and error handlers that return a final output instead.
- LangGraph, [*Graph API: recursion limit*](https://docs.langchain.com/oss/python/langgraph/graph-api): the step limit of a graph and `GraphRecursionError`.
- The paper of the phase: Shunyu Yao and others, [*ReAct: Synergizing Reasoning and Acting in Language Models*](https://arxiv.org/abs/2210.03629) (2022, ICLR 2023): its agents end with `finish[answer]`, the model's own termination condition.

## Practice

You need **two terminals** (text windows where you type commands): one for the model server, which keeps running, and one for everything else. In both, go to the project folder: `cd ~/orbit`. The order tool reads the shop's database (PostgreSQL, in its container `orbit-postgres`, read only), so it must be running too.

### 1. Start the server (1 min)

In the first terminal:

```bash
CUDA_VISIBLE_DEVICES=0 uv run uvicorn orbit.serving.llm_server:app --port 8000
```

(`CUDA_VISIBLE_DEVICES=0`: use only GPU 0, the first graphics card. **uvicorn** is the program that runs the server and listens at door number 8000, the **port**.) Wait for `Application startup complete.`, about 20 seconds.

### 2. Read the limits (2 min)

Open [`src/orbit/agent/limits.py`](../../src/orbit/agent/limits.py). Read the docstring at the top (the words termination condition, step limit, budget, loop detection, timeout, stop reason), then:

- `STOP_REASONS`: every reason a run can end, with the words the user reads.
- `ASSUMED_PRICE`: the made-up prices, and the comment that says so.
- `Limits`: the settings, each explained.
- `Watch.before_request()`, `check_calls()` and `after_tools()`: the three checks, and where each one looks.
- `partial_answer()` and `trim_repetition()`: what the user sees.

Then find the three calls of `watch` in `run_agent()` in [`src/orbit/agent/loop.py`](../../src/orbit/agent/loop.py), and the function `finish()` below it.

### 3. Provoke loops and catch them (3 min)

In the second terminal:

```bash
uv run python scripts/agent_limits_demo.py --loops
```

[`scripts/agent_limits_demo.py`](../../scripts/agent_limits_demo.py) asks five questions twice, with the old loop (only `max_steps=8`) and with `Limits()`: the ticket search that always says "more pages", `tool_choice: "required"` on a days question and on an order question, the circle of two tools, and the normal 4-step question. About three minutes. On our server (shortened):

```
[tickets, old loop] 8 steps, calls ['search_tickets', 'search_tickets', ... 8 times]
    stop reason step_limit (8 of 8 steps used); 3764 tokens, $0.002206 at ASSUMED prices
[tickets, limits] 3 steps, calls ['search_tickets', 'search_tickets', 'search_tickets']
    stop reason no_progress (3 steps in a row with only errors, empty or old results); 999 tokens, $0.000621 at ASSUMED prices
[required, old loop] 8 steps, calls ['days_between', ... 8 times]
    stop reason step_limit (8 of 8 steps used); 5937 tokens, $0.003474 at ASSUMED prices
[required, limits] 3 steps, calls ['days_between', 'days_between', 'days_between']
    stop reason repeated_call (days_between({"end": "2018-08-15", "start": "2018-03-01"}) asked for the 3rd time); 1777 tokens, $0.001079 at ASSUMED prices
...
[normal, old loop] 4 steps, calls ['order_status', 'search_handbook', 'days_between']
    stop reason answer (); 6688 tokens, $0.003670 at ASSUMED prices
[normal, limits] 4 steps, calls ['order_status', 'search_handbook', 'days_between']
    stop reason answer (); 6688 tokens, $0.003670 at ASSUMED prices
```

Each run also prints "the user sees:": nothing useful from the old loop, an honest partial answer from the limits. `--runs 3` repeats everything three times for the medians of the timings in the theory (about nine minutes).

Two more cases to read in the output. **required-order**: the old loop shows the user the broken call (`<tool_call>\n{"name": "search_handbook", "arguments": {"query": "late delivery compensation and ... and what Orbit gives back and what Orbit gives back ...`), while the limits stop with `cut_off (400 tokens written)` and show what the tools found:

```
I could not finish this question: my answer ran into the length limit and was cut off (400 tokens written).
What I found before stopping:
- order_status({"order_id": "00010242fe8c5a6d1ba2dd792cb16214"}): {"status": "delivered", "bought": "2017-09-13 08:59:02", "promised": "2017-09-29 00:00:00", "delivered": "2017-09-20 23:43:48"}
- days_between({"end": "2017-09-20", "start": "2017-09-29"}): -9
I did not get to a final answer from these results.
```

**circle**: both ways end after 4 steps with "Therefore, I will now call the `delivery_rule` function with the seller's state, **SP**.", a promise taken for an answer (theory part 4).

### 4. What the user sees after a stop (2 min)

```bash
uv run python scripts/agent_limits_demo.py --wrap-up
```

It stops each of the 6 chain questions of 'The agent loop from scratch' after one step (`max_steps=1`), then asks for an answer in three ways: `tool_choice: "none"` alone, the same with the `WRAP_UP` message, and our own summary. About two minutes. The last lines:

```
plain none: degenerate (cut off or repeating) 2/6, has the expected fact 1/6
WRAP_UP message: degenerate (cut off or repeating) 0/6, has the expected fact 3/6
our own summary: degenerate (cut off or repeating) 0/6, has the expected fact 0/6
```

Read the first question's three answers above those lines: " touchdowns" without the message, "8 days late" with it.

### 5. A model call that takes too long (1 min)

```bash
uv run python scripts/agent_limits_demo.py --timeout
```

```
stop reason model_error (ReadTimeout: timed out) after 2.0 s
the user sees: 'I could not finish this question: the model server did not answer in time, or failed (ReadTimeout: timed out). ...'
a 1-token request sent right after waited 13.9 s
```

The client stopped waiting after 2 seconds; the server did not stop writing. **ReadTimeout** is the error of httpx (the library that sends our requests) when no answer arrives in time.

### 6. Compounding error, and the tests (1 min)

The chain measurement takes about 20 to 25 minutes for each way (without and with the system prompt `ONE_AT_A_TIME`); start it if you have the time, or read the numbers in theory part 6:

```bash
uv run python scripts/agent_limits_demo.py --chains              # no system prompt
uv run python scripts/agent_limits_demo.py --chains --one-call   # one call at a time
```

The last lines of the second run:

```
chains of 4: final date right 1/6; steps median 13.0, seconds median 34.8; stop reasons ['answer']
chains of 6: final date right 5/6; steps median 19.0, seconds median 55.5; stop reasons ['answer']
hops right when the hop before was right: 55/68 = p 0.809
    p^1 = 0.81
    p^2 = 0.65
    p^3 = 0.53
    p^4 = 0.43
    p^6 = 0.28
```

Then stop the server with **Ctrl+C** in its terminal, and run the tests, which need no graphics card, no model and no database:

```bash
uv run pytest tests/test_agent_limits.py tests/test_agent_loop.py
```

[`tests/test_agent_limits.py`](../../tests/test_agent_limits.py) plays the model with prepared answers and the time with a fake clock. Its 21 tests check every stop reason, that a repeated call is not run, that the budget and the time limit stop before the step that would cross them, that a cut answer and a broken call never reach the user, that the wrap-up falls back to our own summary when it repeats itself, and that old calls behave as before. The 11 tests of 'The agent loop from scratch' run unchanged.

### What you built

- [`src/orbit/agent/limits.py`](../../src/orbit/agent/limits.py): `Limits` (steps, seconds, tokens, dollars at assumed prices, repeated calls, ping-pong, steps with no progress, wrap-up), `Watch` (the checks of one run), `STOP_REASONS`, `partial_answer()`, `trim_repetition()`, `cost()`.
- [`src/orbit/agent/loop.py`](../../src/orbit/agent/loop.py): `run_agent(..., limits=...)` stops for every one of these reasons, records `stop_reason` and `stop_detail`, and gives the user `reply()`: the final answer or an honest partial one. Without `limits`, it behaves as before.
- [`scripts/agent_limits_demo.py`](../../scripts/agent_limits_demo.py): the provoked loops, the three ways to answer after a stop, the timeout, and the chain measurement.
- [`tests/test_agent_limits.py`](../../tests/test_agent_limits.py): 21 tests with a fake model and a fake clock.

**For the assistant:** Orbit's assistant now stops for a reason it can name, within limits that someone chose, and never leaves a customer in silence. 'When tools fail' handles the failing tool behind many of these loops, and 'See what the agent did: tracing' saves the stop reason of every run.

## Quiz after

These questions are about what you built and measured. Write your answer on the **Your answer** line under each question. Answer all 10 first, and only then check them in [Answers: quiz after](#answers-quiz-after) at the end of this page.

Reminder: the **agent loop** asks the model, runs the tools it asks for and repeats until the model answers without a tool call (the **final answer**); a **step** is one request to the model plus its calls; a **termination condition** is a rule that ends the loop; the **stop reason** says which rule ended a run.

**1.** The ticket search always answered `{"results": [], "page": N, "more_pages": true}`, and the model asked for page 1, 2, 3, ... With `Limits()`, which rule stopped it, and why not the same-call check?

- A. `repeated_call`, because the model asked for the same page three times
- B. `no_progress`: three steps in a row brought only empty results; the same-call check could not see it, because the page number changed at every step
- C. `step_limit`, after 8 steps
- D. `budget`, because each page cost many tokens

**Your answer:**

**2.** Why did the loop with `tool_choice: "required"` in every request never give a final answer, and what stopped it with `Limits()`?

- A. The model was too slow; the time limit stopped it
- B. The days tool failed every time; the no-progress check stopped it
- C. The server refused the requests; the run ended with `model_error`
- D. "required" forces a tool call in every answer, so the model can never write a final answer; it called `days_between` with the same arguments again, and the same-call check stopped it when it asked a third time (3 steps, 1,777 tokens instead of 8 steps and 5,937)

**Your answer:**

**3.** The loop checks a token budget **before** each request with "tokens spent + (last prompt + last completion) > budget". Why the last prompt plus the last completion?

- A. Because every request costs exactly the same
- B. Because the next request re-reads everything the last one read, plus what the model wrote, plus new results: last prompt + last completion is the least the next request can read
- C. Because the server tells us the cost of the next request in advance
- D. Because a completion is always as long as the prompt

**Your answer:**

**4.** At the ASSUMED prices of `limits.py` ($0.50 per million prompt tokens, $2.00 per million completion tokens), what do 1,000,000 prompt tokens and 100,000 completion tokens cost?

- A. $0.25
- B. $0.50
- C. $0.70
- D. $2.20

**Your answer:**

**5.** Each step of a task is right with probability 0.95, and the steps are independent. About how likely is it that all 10 steps are right?

- A. 0.05
- B. 0.50
- C. 0.60
- D. 0.95

**Your answer:**

**6.** We stopped the 6 chain questions after one step and asked for an answer with `tool_choice: "none"`. What did adding the `WRAP_UP` message ("Stop calling tools now. Using only the tool results above, answer ... and say clearly what you could not find out.") change?

- A. Nothing: the answers were the same
- B. Without it, 2 of 6 answers ran into the length limit with " touchdowns"; with it, none did, and 3 of 6 had the expected fact instead of 1
- C. With it, the model called more tools
- D. With it, every answer was right

**Your answer:**

**7.** Why does `run_agent()` check for a repeated call or a ping-pong **before** running the calls the model asked for?

- A. Because the model may change its mind after the check
- B. Because the server needs the check to accept the request
- C. So that a call that would repeat is never run: for a tool that acts (a refund, an e-mail), a third refund that never happens beats one noticed afterwards. The call still gets a tool message ("Not run: ..."), so the conversation stays valid
- D. Because running a tool is always slower than asking the model

**Your answer:**

**8.** A client waited at most 2 seconds for an answer of our server, gave up (`ReadTimeout`), and a 1-token request sent right after waited 13.9 s. What does that show?

- A. A timeout ends the client's waiting, not the server's work: our server, which answers one request at a time, kept writing the answer nobody waited for. `max_tokens` is the limit the server itself obeys
- B. The server crashed and restarted
- C. The second request was larger than the first
- D. The timeout of 2 seconds also applied to the second request

**Your answer:**

**9.** What does `run_agent()` do when it is called without `limits`, as in 'The agent loop from scratch'?

- A. It uses `Limits()` with every check switched on
- B. It refuses to run without limits
- C. It never stops until the model answers
- D. Exactly what it did before: only `max_steps`, no loop checks, an error of the server still raises, a cut answer is still the answer; only information is added (`stop_reason`, `partial` when there is no answer, `finish_reason` in each step)

**Your answer:**

**10.** In the circle of two made-up tools (`seller_state` says "now call `delivery_rule`", `delivery_rule` says "call `seller_state` first"), the run ended after 4 steps with "Therefore, I will now call the `delivery_rule` function ...". What went wrong?

- A. The model stopped too early: text without a call counts as the final answer, so the loop ended on a promise of a call that never happened. No loop rule fired: `delivery_rule("BA")` ran twice, which is allowed, and the run ended by itself before a third call or a ping-pong
- B. The ping-pong check stopped it at step 4
- C. The step limit stopped it
- D. The server cut the answer at `max_tokens`

**Your answer:**

## Interview questions

After this iteration you can answer these. Pick two, say your answer out loud in under 2 minutes, then compare with the [model answers](#answers-interview-questions) at the end of this page.

A few words appear in almost every question:

- **LLM** (large language model): a program that learned from a huge amount of text to guess the next piece of text, one **token** (a small piece of text) at a time.
- **Agent loop:** ask the model, run the tools it asks for, send back the results, repeat until it answers without a tool call.
- **Termination condition:** a rule that ends the loop, the model's final answer or a guard such as a step limit.

### AI engineering

**1. How do you detect and stop an agent that is stuck in a loop?**

*What patterns does a loop leave in the steps, and when do you check them?*

**2. What termination conditions does a production agent need?**

*The normal end, the guards, and what happens when a guard fires.*

**3. Here is an agent stuck in a loop. Debug it.**

*Read the steps first. Find the repeated call, then the reason behind it, then the guard.*

**4. What is compounding error in multi-step agents, and how do you reduce it?**

*A formula with one example, and three things that make long runs safer.*

**5. How do agents fail, and which guardrails do you put around them?**

*Too long, too early, too expensive, wrong; and a guard for each.*

### From the question banks

The folder [questions/](../../questions/) holds three lists of interview questions, with an estimate of how often each one is asked: **AI** (AI engineering), **DE** (data engineering) and **ML** (machine learning engineering). The number is the question's number in its list. This iteration prepares you for the questions below. Ask yourself each one. The last column says where on this page the answer is.

| Bank | Question | Where the answer is |
|---|---|---|
| AI 122 | How do you detect and stop an agent that loops forever? | [Interview question 1](#answers-interview-questions), [Theory, part 3](#3-loop-detection) |
| AI 123 | Which limits end an agent's run: steps, time, budget? | [Interview question 2](#answers-interview-questions), [Theory, part 2](#2-termination-conditions) |
| AI 153 | Debug an agent that is stuck in a loop. | [Interview question 3](#answers-interview-questions), [Theory, parts 1 and 3](#1-an-agent-that-does-not-stop), practice step 3 |
| AI 159 | How does error compound over many steps of an agent? | [Interview question 4](#answers-interview-questions), [Theory, part 6](#6-compounding-error-small-mistakes-pile-up) |
| ML 281 | How do agents fail, and which guardrails and step limits help? | [Interview question 5](#answers-interview-questions), [Theory, parts 2 to 4](#4-the-stop-reason-and-what-the-user-sees) |

## Finish

1. Add a row for this iteration to the [progress table](../README.md#progress), with your two quiz scores and the date, for example:

```
| 158 | [Knowing when to stop](phase-14-agents/158-knowing-when-to-stop.md) | Build | 7/10 | 9/10 | 2027-08-05 |
```

2. Add what you measured to the [scoreboard](../../docs/scoreboard.md), with your own numbers from the practice (put the next free number in the first column):

```
| N | 158 · Knowing when to stop | Qwen3-8B, the agent loop with `Limits()` against only `max_steps=8`, 5 questions (3 made to loop), temperature 0, 3 runs; 6 chain questions stopped after one step; chain questions of 1, 2, 3, 4 and 6 orders (6 each) | ticket search stopped by no_progress after 3 steps (999 tokens, 4.7 s); "required" stopped by repeated_call after 3 steps (1,777 tokens, 9.8 s); normal question unchanged (4 steps, 6,688 tokens, 13.7 s); wrap-up with the WRAP_UP message: 0/6 degenerate, 3/6 with the fact; chains with ONE_AT_A_TIME: 17/30 right, 0.81 per hop | old loop: 8 steps, 3,764 tokens, 12.5 s and 8 steps, 5,937 tokens, 22.1 s, no answer; plain tool_choice "none": 2/6 degenerate, 1/6; chains without the prompt: 6/30; a 2-s client timeout left the server busy 13.9 s more | `uv run python scripts/agent_limits_demo.py --loops --runs 3`; `... --wrap-up`; `... --timeout`; `... --chains`; `... --chains --one-call` |
```

3. Update the counts in the README (how many iterations you have finished, how ready you are for each interview, how far the next milestone is):

```bash
uv run python scripts/build_roadmap.py
```

4. Save a snapshot of your work in git (the project's history) and upload it:

```bash
git status
git add -A
git commit -m "Iteration 158: Knowing when to stop"
git push
```

## Answers

Open each part only after you have answered its questions.

### Answers: quiz before

**1. D.** Taught in 'The agent loop from scratch': in 90 runs of the loop (30 questions, 3 times each) the guard of 8 steps never fired, and the most steps were 4 (the late-order question with the handbook). The model stopped by itself every time. This page provokes the cases where it does not.
*Why not the others:* A: the 6 chain questions took 3 or 4 steps each. B and C: the guard fired in none of the runs.

**2. D.** Taught in 'The agent loop from scratch': the tokens read in a run are the prompts of all its steps added up, p1 + p2 + p3 + p4 = 503 + 644 + 2,633 + 2,691 = 6,471. With the 217 tokens written, 6,688, the number the run printed. Each step re-reads the conversation, so the sum grows faster than the steps; that is why this page checks the budget before each step.
*Why not the others:* A: 2,691 is only the last step. B and C: they are not the sum of the four prompts.

**3. A.** Taught in 'The agent loop from scratch': the shape of the answer is the only signal. An answer with `tool_calls` means "I need more"; text without calls is the final answer, and the loop returns it. This page adds other reasons to stop, and shows the weak side of this signal: a text that promises a call ("I will now call ...") also ends the loop.
*Why not the others:* B: the loop never counts tools. C: there is no such word in our loop (ReAct's `finish[answer]` was an action of that paper). D: the loop of that page did not look at the results; this page's no-progress check does.

**4. B.** Taught in 'Function calling': for "required", the server forces the shape of a call with a grammar, but inside the string of the query any text is allowed, so the model kept adding words until `max_tokens` (400) cut it after 24 seconds. The server could not read the cut block, so it stayed in `content` with `finish_reason: "length"`. In this page, the same thing happened inside the loop, and the old loop showed that broken text to the user as its final answer.
*Why not the others:* A: the server never runs tools. C: the search never ran; the call was never finished. D: the model never wrote a closing bracket; that was the problem.

**5. B.** Taught in 'The agent loop from scratch': on the 10 questions that need two or more calls, the loop took a median of 2,262 tokens against 1,465 for one round, about 54% more, because each step re-reads the growing conversation. The time was about the same (14.50 against 13.48 s), because one round's failures wrote 400 tokens of nonsense. Steps cost tokens, so steps that loop cost tokens for nothing.
*Why not the others:* A: the descriptions go out with every request. C: the loop took a median of 3 steps there, not two rounds. D: the server is stateless and keeps nothing.

**6. A.** Taught in 'Messages, roles and the context window': prompt budget = context window − max_tokens = 40,960 − 512 = 40,448 tokens. The answer is written into the same window, so its room is kept free. An agent's conversation grows at every step, so a loop with no limit would run into this wall, as a refusal (400) of the request.
*Why not the others:* B: that is the whole window, with no room left for the answer. C: the answer's room is taken away, not added. D: that would be two windows.

**7. D.** Taught in 'The agent loop from scratch', which quoted the essay (Erik S. and Barry Zhang, Anthropic, December 2024): "The autonomous nature of agents means higher costs, and the potential for compounding errors." This page measures both: the cost of loops, and how mistakes multiply over steps (part 6).
*Why not the others:* A: tools are what agents use. B: the essay recommends starting without frameworks. C: the essay says nothing of the kind.

**8. B.** Taught in 'Get data from an API': each API says "last page" its own way, and our partner sends `"next_cursor": null`; the client follows exactly that signal. Against a server that loops, it stops with an error if the same cursor comes back twice, and after 10,000 pages. The same two guards as this page: a repeated value (the same call key) and a hard cap (the step limit).
*Why not the others:* A: "a page shorter than the limit is the last one" fails when the last page is exactly full, and some APIs send short pages in the middle. C: the client has timeouts and a deadline per page, not a time limit that cuts a fetch in half; a half day is never written. D: our partner never answers 404 for the end.

**9. C.** Taught in 'Drill: binary search without mistakes': inside the loop lo < hi, so lo ≤ mid < hi; then `lo = mid + 1` raises lo or `hi = mid` lowers hi, so the size hi − lo shrinks by at least one in every round, and a whole number at least 0 cannot shrink forever. A loop ends when something measurable gets closer to the end in every round; this page's no-progress check asks the same of an agent: did this step bring anything new?
*Why not the others:* A: Python has no such limit for loops (its limit of about 1,000 is for recursion, waiting function calls). B: sorting makes the answer right, not the loop short. D: mid is only near the middle, and the proof does not need it exactly there.

**10. C.** Taught in 'Grow the tree, then stop it': all four brakes are off by default, so the tree keeps asking until every leaf is pure: 6,906 leaves on the 57,317 orders, 46% of them holding one order, an AUC of 1.0000 on those orders and 0.52 on new ones. Without a stopping rule a tree grows too far; without one, an agent does too. In both, the numbers are chosen by measuring.
*Why not the others:* A and D: the defaults are None, 2, 1 and 0.0, so nothing stops the tree early. B: scikit-learn never tunes them by itself; that page chose them on the spring months.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress).

Now go back up and read the [theory](#theory).

### Answers: quiz after

**1. B.** A step brings something new if a call worked and gave a result that is not empty and never seen before. `{"results": [], ...}` has only empty lists, so it is empty, and after 3 such steps the run stopped with `no_progress`: 3 steps, 999 tokens, 4.7 s, instead of 8 steps, 3,764 tokens and 12.5 s. The call keys were `search_tickets(page 1)`, `(page 2)`, `(page 3)`: all different.
*Why not the others:* A: the page changed every time, so no call repeated. C: that was the old loop, at step 8. D: no budget was set; the run was cheap.

**2. D.** "required" makes the server force a call in every answer: there is no way left to write text, so no final answer can ever come. The model called `days_between("2018-03-01", "2018-08-15")`, got 167, and asked again. The same call may run twice; the third request for it stopped the run before it ran, with `repeated_call`: 3 steps, 1,777 tokens, 9.8 s, against 8 steps, 5,937 tokens and 22.1 s for the old loop.
*Why not the others:* A: no time limit was set, and each step took about 3 s. B: the tool worked: it returned 167 every time. C: the server answered every request.

**3. B.** Each request carries the whole conversation, and the conversation only grows: the next prompt is the last prompt, plus the model's last answer, plus the new tool results. So the last prompt plus the last completion is a lower bound, and if even that crosses the budget, the next step cannot fit. In the ticket loop: after three steps 999 tokens were spent, and the next would read at least 361 + 27 = 388, so a budget of 1,000 stops before step 4.
*Why not the others:* A: each step reads more than the one before (251, 306, 361, ...). C: the server says the cost only after it answers. D: completions are short here (about 27 tokens) next to prompts of hundreds.

**4. C.** cost = 1,000,000 × 0.50 / 1,000,000 + 100,000 × 2.00 / 1,000,000 = $0.50 + $0.20 = $0.70. The prices are made up for the arithmetic; our model has no price. Written tokens cost four times more here, as they cost more than read ones on most paid services.
*Why not the others:* A: that is half the prompt part only. B: that leaves out the completion tokens. D: that counts every token, read or written, at the completion price: 1,100,000 × $2.00 / 1,000,000.

**5. C.** P(all right) = p¹⁰ = 0.95¹⁰ ≈ 0.60: 0.95 multiplied by itself ten times. Each step fails only once in 20, but ten of them in a row fail about 4 times in 10. That is compounding error, and why long chains need steps that are much more reliable than they look, or fewer steps.
*Why not the others:* A: 0.05 is the chance that one step fails. B: that would need p ≈ 0.933. D: that is the chance of one step, not of ten.

**6. B.** Without the message, the model still wanted to call `days_between`; `"none"` forbade the call, and it escaped into " touchdowns" until `max_tokens` in 2 of 6 cases, and gave the expected fact in 1 of 6 (one plain answer even said "8 days before" where the truth is 9). With the message it knew the rules had changed: 0 of 6 cut off or repeating, 3 of 6 with the fact. Our loop also checks the wrap-up, and falls back to the code's own summary if it is cut or repeats itself.
*Why not the others:* A: the answers changed a lot. C: `"none"` forbids calls in both cases. D: 3 of 6 had the fact, not all.

**7. C.** A check after running would come one call too late. Before running, the repeated call is never made; it still gets a tool message ("Not run: the agent stopped here (repeated_call)."), because the server refuses a conversation in which a call has no answer. For tools that only read, checking first saves time; for tools that act, it prevents a repeated action ('When tools fail' adds idempotency keys for that).
*Why not the others:* A: the model has already written its calls; it cannot change them. B: the server knows nothing about our checks. D: our tools are much faster than the model; that is not the reason.

**8. A.** The 2-second timeout ended the client's waiting at 2.0 s, and the run stopped with `model_error` and an honest message. But nothing told the server: it went on writing the 400-token letter, and the next request waited 13.9 s behind it. So a timeout needs `max_tokens` beside it, and a server that can cancel work when the client is gone would be better still (ours cannot).
*Why not the others:* B: the server answered the second request normally. C: the second request asked for 1 token. D: the second client had the default timeout of 300 s and waited.

**9. D.** Backward compatible: without `limits`, `run_agent()` builds `old_guard(max_steps)`, which has every new check switched off, and keeps the old behavior for errors and cut answers. The 11 tests of 'The agent loop from scratch' pass unchanged. Only information is added, which no old code reads.
*Why not the others:* A: `Limits()` is used only when it is passed. B: limits are optional. C: `max_steps` still stops it.

**10. A.** The stopping rule "text means done" took a promise for an answer: the model wrote what it would do next, without the call, and the loop ended. The steps were `delivery_rule("BA")`, `seller_state`, `delivery_rule("BA")`: the same call twice is allowed, a third time or one more `seller_state` (A, B, A, B: a ping-pong) would have stopped the run, but the model wrote text first, and text ends the loop. It is the opposite failure of a loop, stopping too early, and it needs another check, such as a system prompt that says text ends the conversation, or a check of the final answer.
*Why not the others:* B: a ping-pong needs four steps A, B, A, B; the fourth step was text. C: 4 steps is below 8. D: the answer ended with `finish_reason: "stop"`.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress) next to your quiz-before score.

Next: the [interview questions](#interview-questions).

### Answers: interview questions

Read these only after you have answered out loud. The words in **bold** are the proper technical terms: use them in a real interview. The plain explanation next to each one is for you, so you understand what you are saying.

#### 1. How do you detect and stop an agent that is stuck in a loop?

- **Three patterns in the steps.** The **same call again** (same tool, same arguments: compare a canonical form, JSON with sorted keys); a **cycle** of two or more steps (A, B, A, B); and **no progress**, steps whose results are errors, empty, or already seen. Compare full calls, never tool names alone: a good chain repeats names.
- **Check before acting.** Run the checks on the calls the model asked for, before running them, and answer a blocked call with a tool message ("not run") so the conversation stays valid.
- **Hard caps underneath:** a step limit, a time limit and a token or money budget, checked before each step (the next step costs at least what the last one read and wrote). Detection is fast but can miss; the caps always fire.
- **On a stop:** record a **stop reason** with the numbers, give the user an honest partial answer (what was found, what is missing), and count the reasons per day as a monitoring signal.
- **Our numbers:** a search that always said "more pages" ran 8 steps and 3,764 tokens until the step limit; the no-progress check stopped it after 3 steps and 999 tokens. `tool_choice: "required"` repeated one call 8 times (5,937 tokens); the same-call check stopped it at the third request (1,777).

#### 2. What termination conditions does a production agent need?

- **The normal end:** the model's final answer, checked: an answer cut at `max_tokens` (`finish_reason: "length"`) is not final, and a text that only announces an action ("I will now call ...") is a premature stop worth catching.
- **Guards:** a **step limit** (from the steps of good runs; ours: median 2, at most 4, limit 8), a **wall-clock time limit** (from what the user will wait), a **token budget** and a **money budget** (tokens × price; a high percentile of good runs plus room), a **timeout** per model and tool call (in the client, with `max_tokens` beside it, because the server keeps working after the client gives up: ours kept writing for 13.9 s), and **loop detection**.
- **Check before each step**, with a lower bound for the next step's cost, so the run stops before the step that would cross the line.
- **What happens on a stop:** a recorded **stop reason**; a partial answer for the user, written by code from the tool results (cannot invent) or by one last model call without tools and with an explicit "stop and sum up" message (ours degenerated in 2 of 6 cases without that message, 0 of 6 with it); escalation to a person where it matters.
- **Frameworks** have the same: the OpenAI Agents SDK's `max_turns` (10 by default, `MaxTurnsExceeded`), LangGraph's `recursion_limit` (`GraphRecursionError`).

#### 3. Here is an agent stuck in a loop. Debug it.

- **Look at the trace first:** the calls of every step with their arguments and results, the tokens per step, the stop reason. Ours showed `search_tickets(page=1)`, `(page=2)`, ... each returning `{"results": [], "more_pages": true}`.
- **Classify:** the same call (the model learns nothing new: a tool that says "try again", or a forced `tool_choice: "required"`), changing arguments with empty results (a tool that cannot answer, or a prompt that forbids giving up: ours said "Only answer when you have found it"), two calls sending the model to each other (circular tool instructions), or an answer cut at the length limit.
- **Fix the cause, then add the guard:** a tool that returns a clear "no results; do not ask again" instead of "more pages"; a prompt that allows "I could not find it"; `tool_choice: "auto"` in the loop; tool descriptions that do not send the model in circles. Then the guard that would have caught it (no-progress, same-call, step limit), and a test with a scripted fake model that reproduces the loop.
- **Verify** on the same question: our ticket loop went from 8 steps to 3, and the normal questions ran exactly as before (same steps, same tokens).

#### 4. What is compounding error in multi-step agents, and how do you reduce it?

- **The idea:** if each step is right with probability p and the steps are independent, all n steps are right with probability **pⁿ**. With p = 16/18 ≈ 0.889 (the right-call rate we measured for one request), five steps give 0.889⁵ ≈ 0.56. To finish 10 steps right 90% of the time, each step needs p ≈ 0.990.
- **Our check:** chain questions where each order needs three dependent calls. Without guidance, Qwen3-8B got 5 of 6 one-order chains right and almost none with two or more orders: it wrote the later calls all at once with guessed numbers, so the hops failed together, worse than pⁿ. With a one-line system prompt ("one tool call at a time; never guess a number a tool can give you"), 17 of 30 instead of 6 of 30, and about 0.81 per hop; 0.81⁴ ≈ 0.43 predicted for four hops, 1 of 6 observed (small samples: 6 per length).
- **Caveats:** steps are not really independent (a model that misreads one result may misread the next; one that notices a mistake may correct it), and not every mistake is fatal. The formula is a warning, not a forecast.
- **What reduces it:** fewer steps (a workflow for the fixed part, parallel calls where the steps do not depend on each other), tools for exact work (dates, arithmetic) instead of the model's head, checks after steps (validate a result before it feeds the next step), short contexts, a planner that the code verifies, and human checkpoints before actions that cannot be undone.

#### 5. How do agents fail, and which guardrails do you put around them?

- **Too long:** loops of the same call, cycles, endless searching. Guards: step, time and token limits; loop detection; a stop reason; an honest partial answer.
- **Too early:** a final answer that only promises the next step ("I will now call ..."), or an answer cut at `max_tokens`. Guards: treat `finish_reason: "length"` as not final; check the final answer (a pattern, a grader model) and nudge once; a system prompt that says text ends the conversation.
- **Too expensive:** every step re-reads the conversation. Guards: a token and money budget checked before each step; short tool results.
- **Wrong:** compounding error, invented facts when forced to answer without the data (one round's "1% discount"), wrong tool arguments. Guards: schema checks on arguments, tools for exact work, evals on a question set, traces.
- **Harmful:** a repeated action (two refunds), an action outside its rights. Guards: check calls before running them, idempotency keys ('When tools fail'), least privilege (our order tool reads as `orbit_reader`), human approval for actions that cannot be undone.

---

<!-- nav:start -->
**Previous:** [157 · Workflow or agent?](157-workflow-or-agent.md) · **Next:** [159 · When tools fail](159-when-tools-fail.md) · [Phase 14: From chat to agent](README.md) · [Roadmap](../../ROADMAP.md)

**Next milestone:** *The assistant asks your own model about a delivery.* (The agent asks a model, in 5 iterations)
<!-- nav:end -->
