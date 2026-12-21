# 007 · A client that survives errors

`AI` · `Build` · [Phase 00: Talk to a model](README.md) · 30 minutes

**Goal:** write the small piece of Python that every part of Orbit will use to call the language model. It waits a limited time for an answer, tries again politely when something fails that may pass, stops at once when the request itself is wrong, and can send many requests at the same time without flooding the server. Then break the line to the model on purpose and measure what the client saves.

**You will learn:** which failures are worth another try and which are not, what timeouts, retries, exponential backoff and jitter are, what an idempotent request is, how Python waits for many things at once with async and await, and what the GIL is and why threads do not make calculations faster.

**Words you need first:**

- **LLM** (large language model): a program that learned from a huge amount of text to guess what comes next. We run **Qwen3-8B** on our own server.
- **Model server:** the program from 'Serve the model as an API' that keeps Qwen3-8B loaded on a graphics card and answers requests that other programs send it.
- **HTTP:** the rules for requests and answers on the web. Every answer has a **status code**, a three-digit number that says how it went: 200 means OK, 400 "your request is wrong", 500 "something broke on the server".
- **Client:** a program that sends requests to a server. The client of this iteration is a part of Orbit's code that the assistant and every other program will use.
- **httpx:** the Python library that sends HTTP requests, from 'Serve the model as an API'.

> **From Olu, engineer on call:** Last night I restarted the model server for two minutes, and the assistant showed customers an ugly error page for every question in those two minutes, even though nothing was really broken. Another time the server froze, and the assistant waited on it forever, with spinning wheels everywhere. Please give every program one careful way to call the model: wait a sensible time, try again when the trouble may pass, give up cleanly when it will not, and do not hammer the server while it is getting back on its feet.

## How to use this page

Everything for this iteration is on this one page. Work from top to bottom, and do not look at the answers before you have answered.

| Step | What you do | Time |
|---|---|---|
| [Quiz before](#quiz-before) | Answer 10 questions about earlier iterations, then check them | 5 min |
| [Theory](#theory) | Read the ideas behind this iteration | 5 min |
| [Practice](#practice) | Read the client, break the line on purpose, measure what the client saves | 10 min |
| [Quiz after](#quiz-after) | Answer 10 questions about what you did, then check them | 5 min |
| [Interview questions](#interview-questions) | Answer two out loud, then compare with the model answers | 5 min |
| [Finish](#finish) | Write down your scores and what you measured, and save your work | 2 min |
| [Answers](#answers) | All the answers, at the end of the page | |

## Quiz before

All 10 questions come back to what earlier iterations taught, above all 'Serve the model as an API', whose server this iteration's client calls. Each one is marked *review* with the iteration it comes from. Write your answer on the **Your answer** line under each question, or run `uv run python scripts/quiz.py 007` to answer by clicking. Answer all 10 first, and only then check them in [Answers: quiz before](#answers-quiz-before) at the end of this page. If one feels lost, the answer says where to read it again.

A few words used below: a **server** is a program that runs all the time and answers requests from other programs; a **client** is a program that sends them. A **request** is one question sent over **HTTP** (the language of the web). A **token** is a small piece of text that the model reads and writes as one unit.

**1.** *(review: 'Serve the model as an API')* Every HTTP answer carries a **status code**, a three-digit number. What does it tell the client?

- A. Which port the server listens on
- B. How many tokens the answer has
- C. Which model wrote the answer
- D. How the request went: for example 200 OK, 422 "your request is not valid", 500 "something broke inside the server"

**Your answer:**

**2.** *(review: 'Serve the model as an API')* Ten users sent a short question to our model server at the same moment. The first saw the first word after 0.1 s, the tenth after 17.3 s. Why?

- A. The network got slower with every request
- B. The server writes one answer at a time, so each request waits in a queue (a waiting line) for all the ones before it
- C. The graphics card slowed down as it got warm
- D. Each question was longer than the one before

**Your answer:**

**3.** *(review: 'Serve the model as an API')* A person closes the chat page while the server is still streaming (sending in pieces) the answer. What did we build our server to do?

- A. Notice that the connection closed and stop the model after its next token, so the graphics card is free for the next request
- B. Finish the answer and keep it for the next time the person comes back
- C. Send the rest of the answer by email
- D. Restart itself

**Your answer:**

**4.** *(review: 'Messages, roles and the context window')* Our server answers 400 ("bad request") when the conversation is longer than the model's context window (the most tokens the model can handle at once). What should the client do?

- A. Wait a few seconds and send the same conversation again: it will fit later
- B. Nothing: the model forgets the oldest messages by itself and answers
- C. Change the request, by dropping old turns or lowering max_tokens: the same request would be refused again
- D. Send it to the server many times at once, so that one of them gets through

**Your answer:**

**5.** *(review: 'Messages, roles and the context window')* Our model server is **stateless**. What does that mean?

- A. It has no graphics card
- B. It keeps nothing from one request to the next, so every request must carry the whole conversation
- C. It cannot answer two questions in one day
- D. It forgets the model's weights after each answer

**Your answer:**

**6.** *(review: 'Tokens and generation')* What does a **temperature** of 0 do when the model picks its next token?

- A. It makes the model write faster
- B. It picks a token at random, each with the same chance
- C. It always takes the most likely token (greedy decoding), so the same prompt gets the same answer every time
- D. It stops the model after the first token

**Your answer:**

**7.** *(review: 'Serve the model as an API')* An answer from our server ends with `"finish_reason": "length"`. What does that mean?

- A. The answer hit max_tokens (the longest answer allowed) and was cut off
- B. The model finished its answer on its own
- C. The prompt was too long to read
- D. The server ran out of memory

**Your answer:**

**8.** *(review: 'Setup and first LLM call')* Qwen3-8B has about 8 billion weights (the numbers the model learned), stored in fp16, a number format of 2 bytes each. About how much memory do the weights take?

- A. 4 GB
- B. 8 GB
- C. 16 GB
- D. 32 GB

**Your answer:**

**9.** *(review: 'How a language model works')* What is a **hallucination** of a language model?

- A. An answer that is cut off in the middle
- B. An answer in the wrong language
- C. An answer that takes very long to arrive
- D. An answer that sounds sure and fluent but is false, such as a made-up phone number for Orbit's support

**Your answer:**

**10.** *(review: 'Serve the model as an API')* Our server writes about 18 tokens per second. About how long does it take to write an answer of 512 tokens, the longest it allows by default?

- A. About 3 seconds
- B. About 10 seconds
- C. About 15 seconds
- D. About 28 seconds

**Your answer:**

**Done?** Check yourself in [Answers: quiz before](#answers-quiz-before), then come back and read the theory.

## Theory

How a careful client calls a server that sometimes fails, and how one Python program waits for many answers at once. Every new word is explained the first time it appears.

**Quick reminder.** Our **model server** (from 'Serve the model as an API') keeps Qwen3-8B on a graphics card and answers **requests**: a program sends some messages over **HTTP** (the language of the web) and gets the next message back. The program that sends is the **client**. So far our client was one line, `httpx.post(...)`: send once, and if anything goes wrong, crash. This iteration replaces it with `ModelClient`, in [`src/orbit/llm/client.py`](../../src/orbit/llm/client.py).

### 1. What goes wrong, and which failures may pass

Calling a server over a network is like phoning a shop. Most calls go through. Sometimes the line is busy, sometimes the call drops in the middle, sometimes nobody picks up, and sometimes you dialled a wrong number. A good caller treats these differently: a busy line is worth another try in a minute; a wrong number is not, however often you dial it.

A server says what happened with the **status code** of its answer. Some failures send no answer at all: the connection breaks, or the server goes silent. Here is what each one means and whether a client should try again:

| What happened | How the client sees it | Try again? |
|---|---|---|
| The server is busy, starting up or restarting | **503** Service Unavailable | Yes, after a wait |
| The client sends too much, too fast | **429** Too Many Requests | Yes, after a longer wait |
| Something broke inside the server | **500** Internal Server Error | Yes, a few times: it may have been a one-off |
| A program in between (a **proxy**, which passes traffic on) got no good answer | **502** Bad Gateway, **504** Gateway Timeout | Yes |
| The server crashed, or the connection broke | No answer; httpx raises `RemoteProtocolError` or `ConnectError` | Yes |
| The server froze and says nothing | No answer within the timeout; httpx raises `ReadTimeout` | Yes, a limited number of times |
| The request itself is wrong: a missing field, a typo in the address, a conversation that does not fit | **400**, **404**, **422** | **No**: the same request gets the same answer |

A failure that may pass on its own is called **transient** (temporary). A failure that will not pass is **permanent** for that request: the request must change before it can succeed. The rule of a good client: **try again after transient failures, stop at once after permanent ones.** Retrying a 422 a hundred times gets a hundred 422s, and costs the server a hundred pieces of work.

### 2. Timeouts: never wait forever

A **timeout** is the longest time a client waits for something before it gives up and treats the request as failed. Without one, a client whose server froze waits forever, and so does the person in front of the screen: Olu's spinning wheels.

httpx has four timeouts for one request, because a request has four places where it can get stuck:

- **connect**: making the connection. Our server is on the same computer, so this takes a moment; 5 seconds is generous.
- **write**: sending the request.
- **read**: the longest **silence** while the answer arrives. It is not the total time: a server that sends a little every few seconds never hits it.
- **pool**: waiting for a free connection inside httpx's own pool (a set of open connections that it reuses).

How long should the read timeout be? Without **streaming** (sending the answer in pieces while it is written), our server sends nothing until the whole answer is written, so the silence lasts the whole answer. 'Serve the model as an API' measured about 18 tokens per second, so the longest answer we allow, 512 tokens, takes about 512 ÷ 18 ≈ 28 seconds, plus the time in the server's queue behind other requests. `ModelClient` waits up to 120 seconds by default. Too short is as bad as too long: a timeout that fires on normal answers turns every slow answer into a failure, and (part 3) into a retry.

Defaults differ, so always set a timeout yourself: httpx gives up after **5 seconds** of silence unless told otherwise, which is too short for an LLM without streaming, and the popular library `requests` waits **forever** unless you give it a timeout.

A timeout limits one try. A **deadline** limits the whole call: all its tries and the waits between them. `ModelClient` gives every call a deadline of 300 seconds, and does not start a wait that would end after it.

**A timeout does not stop the server.** When the client gives up, it only stops listening. We measured it on our server: a client asked for a 300-token answer without streaming and gave up after 2 seconds. The server did not notice, and wrote all 300 tokens for nobody; its log said `300 answer tokens (length) ... total 18.18 s`. The next request had to wait **16 to 19 seconds** for the graphics card. With streaming, the server notices when the connection closes and stops writing ('Serve the model as an API' built that), and the next request waited only **0.23 s**. Remember this for the next part: a retry after a timeout can leave the server writing two answers, one of them for nobody.

### 3. Retries, exponential backoff and jitter

A **retry** is sending the same request again after it failed. Each send, the first one included, is an **attempt**. Three questions decide whether retries help or hurt: how long to wait before each retry, how many attempts at most, and whether many clients retry at the same moment.

**Wait longer each time.** A server that answered 503 is busy or restarting. Coming back at once only adds to the crowd. **Exponential backoff** waits about twice as long before each new retry: 0.5 seconds, then 1, then 2, then 4. Like knocking on a door: knock, wait a moment, knock again, wait a bit longer. A **cap** (an upper limit, 8 seconds for us) stops the waits from growing without end, and a maximum number of attempts (4 for us) ends the call.

**Add a random part.** Imagine the server restarts, and a thousand clients all get a 503 at 12:00:00. With plain backoff, all of them come back together at 12:00:00.5, then again together at 12:00:01.5, and knock the server over each time it gets up. This is called a **thundering herd**. **Jitter** is a random part of each wait that spreads them out. `ModelClient` uses the simplest kind, **full jitter**: the whole wait is random, between 0 and the backoff limit.

```
wait before retry n = a random number between 0 and min(cap, base × 2^(n−1))
```

How to read it: n is the number of the retry (1 for the first retry). base is the first limit (0.5 s), cap the largest wait (8 s). 2^(n−1) means 2 multiplied by itself n−1 times: 1, 2, 4, 8, ... So the limit doubles with every retry until it reaches the cap, and the wait is drawn at random below it. Example for the third retry: min(8, 0.5 × 2²) = min(8, 2) = 2, so the wait is a random number between 0 and 2 seconds. Our demonstration drew these waits for three clients (step 2 of the practice):

```
upper limit:  0.5   1.0   2.0   4.0   8.0   8.0
client 1:     0.1   0.8   1.5   1.0   4.0   3.6
client 2:     0.5   0.9   0.1   0.3   6.7   5.9
client 3:     0.1   0.5   0.7   2.4   5.0   0.5
```

The limits grow, and the three clients never come back at the same moment.

**Listen to the server.** A server that answers 429 or 503 may add a **Retry-After** header (a short note in the answer): `Retry-After: 1` means "come back in 1 second". A polite client never comes back sooner: `ModelClient` waits for the longer of its own backoff and the server's wish.

**How much do retries buy?** If each attempt fails with a chance of 0.3 (3 in 10), and the failures do not depend on each other, then all 4 attempts fail with a chance of

```
0.3 × 0.3 × 0.3 × 0.3 = 0.3⁴ ≈ 0.008
```

How to read it: the chance that several independent things all happen is the product of their chances. So 4 failures in a row happen about 8 times in 1,000 calls, against 300 in 1,000 with a single try. We measured it on a line that breaks 3 requests in 10 (practice, step 2): a plain call answered **14 of 20** questions; `ModelClient` answered **20 of 20**, and sent 35 requests to do so. One question needed all four attempts, and in a run with other random numbers one question of 20 failed all four: retries make failures rare, not impossible.

**When retries hurt.** Every retry is more work for a server that is already in trouble. If a server fails because it is overloaded, every client that retries three times turns its load into four times the load: a **retry storm**. Worse, when several layers each retry (the browser, the app, the client, the gateway), the numbers multiply: three layers with 4 attempts each can send 4 × 4 × 4 = 64 requests for one click. So: retry in one layer only, keep the number of attempts small, and use a deadline. Large systems add a **circuit breaker**: after many failures in a row, the client stops calling the server for a while and fails at once, like a fuse that cuts the power, so the server can recover. Our client does not have one yet; the gateway in a later phase does.

### 4. Idempotent requests: is a retry safe?

A retry is only safe if doing the request twice is no worse than doing it once. A request with this property is **idempotent**: one time or many times, the effect is the same. "What is the price of this item?" is idempotent: ask it five times, nothing changes. "Charge the customer 10 euros" is not: if the first attempt did reach the server, and only its answer got lost on the way back, a retry charges the customer twice.

The client often cannot tell which of the two happened. A timeout or a dropped connection says "I got no answer", not "the server did nothing". That is the hard case: the work may or may not have been done.

HTTP gives a hint through the **method** (the kind of request): `GET` ("give me something") is meant to be idempotent, `POST` ("here is some data, work on it") is not, in general. A call to our model is a POST, but it changes nothing on the server: a retry costs one more answer (time on the card, and money with a paid service), and may give a different answer when the temperature is above 0. So retrying it is safe.

That changes when a model call **does** something, for example when an agent (a later phase) uses the model's answer to send an email or issue a refund. The usual cure is an **idempotency key**: the client makes up a random name for the operation and sends it with every attempt, and the server remembers which keys it has already done. A second attempt with the same key gets the first result back, and nothing is done twice. Payment services such as Stripe work this way. `ModelClient` already sends the header `Idempotency-Key`, the same for all attempts of one call and new for the next call. Our server ignores it, which is harmless.

### 5. Giving up cleanly, and the fallback

After the last attempt, or at the deadline, the client gives up. It should give up with a clear error that says what happened: `ModelClient` raises `ModelUnavailable`, which says how many attempts it made and what the last error was, and for a wrong request `RequestRefused`, with the server's own explanation. The program that called it can then show a friendly message ("the assistant is busy, please try again in a minute") instead of a crash.

Before giving up, a client can ask somewhere else: a **fallback** is a second server, or a second model, to use when the first one fails. `ModelClient(fallback=ModelClient(server=...))` does that. The trade-off: the fallback may be a different model, smaller or more expensive, so its answers differ, and that must be measured, not assumed. In a later phase the **gateway** (one door in front of all models) takes over fallbacks and limits for the whole company, so that every program does not have to know about them.

### 6. Many requests at once: threads, processes and async

Orbit will often need many answers at once, for example to label 1,000 support tickets. One after another, 1,000 requests of half a second each take 500 seconds. But a client that waits for the network does almost nothing: it sends, and then it waits. The work is **I/O-bound**: limited by waiting for input and output (the network, the disk), not by calculation. Work limited by calculation is **CPU-bound** (the CPU is the main processor of the computer). The two need different tools.

**Threads and the GIL.** A **thread** is a line of work inside a program; one program can run several side by side, sharing the same memory. In the usual version of Python (called CPython; ours is 3.12) a lock called the **GIL** (global interpreter lock) lets only **one thread run Python code at any moment**. It keeps Python's own bookkeeping of memory safe. A thread that waits for the network lets go of the GIL, so threads do help with I/O-bound work: while one waits, another runs. But for calculation they take turns, and they do not run faster. We measured it (practice, step 2), with four equal pieces of pure calculation:

```
one after another:  2.1 s
4 threads:          5.4 s
4 processes:        0.7 s
```

Four threads were even slower than one after another: they spent time passing the GIL between them. A **process** is a separate running program, with its own memory and its own Python, and so its own GIL. Four processes ran on four CPU cores (a core is one calculating unit of the processor) at the same time: three times faster. The price: processes take longer to start, and they do not share memory, so data must be copied between them. Python 3.13 added a separate "free-threaded" build without the GIL; it is still being adopted, and we do not use it.

**async and await.** For waiting on many network requests there is a third way, **asyncio**, Python's library for **async** code. Think of a waiter in a restaurant. A waiter who stands at the kitchen door until each dish is ready serves one table at a time. A good waiter takes an order, hands it to the kitchen, and serves other tables while it cooks. Async code is that waiter: **one thread** that switches between many tasks, always to one that has something to do.

- A function written with `async def` is a **coroutine**: calling it does not run it, it makes a task that can be paused and resumed.
- `await` marks the places where the task may pause: "I am waiting for the network now; run other tasks, and come back to me when my answer is here".
- The **event loop** is the part of asyncio that does the switching: it keeps the list of tasks, notices which ones can go on (an answer has arrived, a timer has run out), and runs them one after another until they pause at their next `await`. `asyncio.run()` starts an event loop, runs a coroutine to its end, and stops the loop.
- `asyncio.gather()` starts many tasks and waits until all of them are done.

One rule matters: inside async code, never use something that blocks (waits without `await`), such as `time.sleep()`. It freezes the one thread, and every other task with it. Use `await asyncio.sleep()`, which pauses only this task.

**A semaphore limits how many at once.** Sending 1,000 requests at the same moment would flood the server, and paid services answer 429 to clients that do. A **semaphore** is a counter of free places, like a shop that lets 4 customers in at a time while the rest wait at the door. A task takes a place before it sends its request and gives it back when it is done. `ModelClient.post_many()` uses one, with 4 places by default.

What it bought on the fake model, which takes 0.5 s per answer and can answer many at once (practice, step 2):

```
20 requests one after another:    10.4 s
async, at most 4 at once:          2.7 s   (20 ÷ 4 = 5 rounds × 0.5 s = 2.5 s, plus a little)
async, at most 20 at once:         0.6 s
```

And on our real model server: **no gain at all** (2.4 s, 2.5 s, 2.4 s for 8 short requests), because our server writes one answer at a time. The requests only moved from the client's waiting line into the server's queue: its log showed each one waiting a little longer (0.40 s, 0.58 s, 0.77 s, ...). Sending at once pays off when the server can work on many requests together, which an inference engine (vLLM, in 'From our loop to an inference engine') does. The client is ready for it.

### 7. The client in Orbit

`ModelClient` has the same `post(path, body)` shape as the function that the chat from 'Messages, roles and the context window' uses to send its requests, so it fits straight in: `Chat(post=ModelClient().post)`. Its errors are built so that old code keeps working: `RequestRefused` is a kind of `ChatError`, the error that the chat's scripts already catch.

What it does not do, on purpose:

- **No retries in the middle of a stream.** Once the first pieces of a streamed answer are on the screen, a retry would write a new answer from the start, and the person would see text twice. `ModelClient` makes requests without streaming; a streamed request may be retried only before its first piece arrives.
- **No circuit breaker and no limits shared across programs.** Each client only knows about its own requests. The gateway, later, sees everyone's.

### Key terms

| Term | Meaning |
|---|---|
| **Timeout** | The longest time a client waits for something before it gives up on it |
| **Read timeout** | The longest silence allowed while an answer arrives; not the total time |
| **Deadline** | The latest moment by which a whole call, all its attempts and waits included, must end |
| **Transient / permanent failure** | A failure that may pass on its own (503, a dropped connection) / one that will not pass until the request changes (400, 422) |
| **Retry / attempt** | Sending the same request again after a failure / one send of a request, the first one included |
| **Exponential backoff** | Waiting about twice as long before each new retry, up to a cap |
| **Jitter** | A random part of each wait, so that clients that failed together do not retry together |
| **Retry-After** | A header in which a server says how many seconds a client should wait before trying again |
| **Thundering herd / retry storm** | Many clients coming back at the same moment / retries that multiply the load on a server that is already in trouble |
| **Circuit breaker** | A switch that stops calling a failing server for a while, so that it can recover |
| **Idempotent request** | A request that has the same effect whether it is sent once or many times |
| **Idempotency key** | A name for one operation, sent with every attempt, so the server can do it only once |
| **Fallback** | A second server or model to ask when the first one gives up |
| **I/O-bound / CPU-bound** | Work limited by waiting for the network or the disk / work limited by calculation |
| **Thread / process** | A line of work inside a program, sharing its memory / a separate running program with its own memory |
| **GIL** | Global interpreter lock: in the usual Python, only one thread of a program runs Python code at any moment |
| **async / await** | Code that waits for many things at once in one thread; await marks where a task may pause |
| **Coroutine** | A function written with async def: calling it makes a task that can pause and resume |
| **Event loop** | The part of asyncio that switches between tasks, running whichever one can go on |
| **Semaphore** | A counter of free places that limits how many tasks run something at the same time |

### Common mistakes

- No timeout at all, or the library's default without checking it: `requests` waits forever, httpx gives up after 5 seconds of silence, which cuts off long LLM answers.
- Retrying everything, including 400 and 422. The same wrong request gets the same "no", and the server does the work of refusing it again.
- Retrying at once, or after a fixed wait, without jitter: all clients come back together and knock the server over again.
- Retrying in several layers at once, so that one click becomes dozens of requests.
- Forgetting that a timeout does not stop the server: a short timeout plus a retry can leave the server writing two answers.
- Retrying requests that change something (a payment, an email) without an idempotency key.
- Calling `time.sleep()` or another blocking function inside async code: every task freezes.
- Using threads to speed up calculation in Python: because of the GIL, use processes.
- Sending a thousand requests at once without a limit, and getting a wall of 429s.

### Read more

- httpx docs, [*Timeouts*](https://www.python-httpx.org/advanced/timeouts/): the four timeouts and the default of 5 seconds.
- Marc Brooker, AWS Architecture Blog, [*Exponential Backoff And Jitter*](https://aws.amazon.com/blogs/architecture/exponential-backoff-and-jitter/): the measurements behind full jitter.
- Amazon Builders' Library, [*Timeouts, retries, and backoff with jitter*](https://aws.amazon.com/builders-library/timeouts-retries-and-backoff-with-jitter/): retry storms and retrying in one layer only.
- MDN Web Docs, [*Retry-After*](https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Retry-After).
- Python docs, [*Coroutines and tasks*](https://docs.python.org/3/library/asyncio-task.html) and [*Synchronization primitives*](https://docs.python.org/3/library/asyncio-sync.html) (the semaphore), and [*Python support for free threading*](https://docs.python.org/3/howto/free-threading-python.html) (Python without the GIL).

## Practice

You need **two terminals** (text windows where you type commands) for step 3: one for the model server, which keeps running, and one for everything else. In both, go to the project folder: `cd ~/orbit`. Steps 1 and 2 need no graphics card.

### 1. Read the client (2 min)

Open [`src/orbit/llm/client.py`](../../src/orbit/llm/client.py), the client that every part of Orbit will use to call the model. Read, in this order:

- `RETRY_STATUS` and `RETRY_ERRORS` near the top: the **status codes** (the three-digit numbers of HTTP answers) and the connection errors worth a **retry** (another try). Everything else is a wrong request, refused at once.
- `DEFAULT_TIMEOUT`: the four **timeouts** (the longest waits) of one attempt, and why the read timeout is 120 seconds.
- `RetryPolicy.backoff()`: **exponential backoff with full jitter** in two lines: the limit doubles with each retry up to a cap, and the wait is a random number below it.
- `ModelClient.post()`: the loop of attempts. Success returns; a wrong request raises `RequestRefused`; a failure that may pass leads to `next_delay()`, which also reads the server's `Retry-After` and checks the **deadline** (the time limit of the whole call).
- `ModelClient.apost_many()`: the **semaphore** (a counter of free places, here 4) and `asyncio.gather()`, which runs all the requests as **async** tasks in one thread.

### 2. Break the line on purpose, with a fake model (3 min)

To see errors, we need a server that fails. [`scripts/flaky_proxy.py`](../../scripts/flaky_proxy.py) is a **proxy** (a program that stands between the client and the server and passes requests on) that breaks 3 requests in 10 on purpose: it answers 503 (with `Retry-After: 1`) or 500, closes the connection without a word (a **drop**), or stays silent longer than the client's timeout (a **hang**). Without a real server behind it, it plays the model itself: it answers every question with the same short text after half a second. [`scripts/client_demo.py`](../../scripts/client_demo.py) starts the proxy inside its own program and runs its experiments:

```bash
uv run python scripts/client_demo.py
```

It takes about a minute. Lines that start with `client:` are the client's own messages about its retries, for example:

```
    client: attempt 1 failed (503 fault injected by the proxy: 503); retrying in 1.00 s
    client: attempt 1 failed (ReadTimeout); retrying in 0.38 s
    client: attempt 3 failed (RemoteProtocolError); retrying in 0.61 s
```

`ReadTimeout` is a hang that hit the timeout; `RemoteProtocolError` is a drop ("the server closed the connection without an answer"). The results on our server:

```
=== 2. 20 questions through a line where 3 in 10 requests fail ===
Plain call:  14/20 answered in 11.4 s, errors {'HTTPStatusError': 3, 'ReadTimeout': 2, 'RemoteProtocolError': 1}
  the plain call sent 20 requests: {'ok': 14, '503': 1, 'hang': 2, '500': 2, 'drop': 1}
ModelClient: 20/20 answered in 22.3 s, errors {}
  the client sent 35 requests for 20 questions: {'ok': 20, '503': 3, 'hang': 2, '500': 4, 'drop': 6}

=== 3. A request that is wrong: no messages at all ===
Refused with 422, after 1 attempt(s)

=== 4. Waits before retries 1 to 6 (base 0.5 s, cap 8 s), three clients ===
upper limit:  0.5   1.0   2.0   4.0   8.0   8.0
client 1:     0.1   0.8   1.5   1.0   4.0   3.6
client 2:     0.5   0.9   0.1   0.3   6.7   5.9
client 3:     0.1   0.5   0.7   2.4   5.0   0.5

=== 5. 20 requests: one after another, then at the same time ===
one after another:           10.4 s
async, at most  4 at once:   2.7 s (20 answered)
async, at most 20 at once:   0.6 s (20 answered)

=== 6. Four calculations: one after another, in 4 threads, in 4 processes ===
one after another:  2.1 s
4 threads:          5.3 s
4 processes:        0.8 s
```

Notice:

- **Part 2:** the plain call (the one-try `http_post` from 'Messages, roles and the context window') lost every request that met a fault: 6 of 20. `ModelClient` answered all 20, but sent 35 requests and took twice as long. Reliability costs requests and time.
- **Part 3:** a wrong request is refused after **one** attempt: no retry, no wait.
- **Part 4:** the upper limits double up to the cap of 8 s; the waits below them are random, and differ from client to client.
- **Part 5:** the fake model can answer many requests together, so the time falls from 10.4 s to 2.7 s with 4 places in the semaphore and 0.6 s with 20.
- **Part 6:** threads did not speed up the calculation (the **GIL**, global interpreter lock: one thread runs Python at a time); processes did. Over four runs: 5.2 to 5.4 s in threads, 0.7 to 0.9 s in processes.

### 3. The same, with the real model (4 min)

In the first terminal, start the model server:

```bash
CUDA_VISIBLE_DEVICES=0 uv run uvicorn orbit.serving.llm_server:app --port 8000
```

(`CUDA_VISIBLE_DEVICES=0`: use only GPU 0. **uvicorn** is the program that runs the server at door number 8000, the **port**.) Wait for `Application startup complete.` Then in the second terminal, with `--server` telling the demonstration to put the proxy in front of the real server:

```bash
uv run python scripts/client_demo.py --server http://127.0.0.1:8000
```

It takes about two minutes, because the timeout for one attempt is now 10 seconds and each hang costs that much. What we got on our server (the same in two runs, except where two numbers are given):

```
=== 2. 20 questions through a line where 3 in 10 requests fail ===
Plain call:  14/20 answered in 24.3 s, errors {'HTTPStatusError': 3, 'ReadTimeout': 2, 'RemoteProtocolError': 1}
ModelClient: 20/20 answered in 33.6 s, errors {}
  the client sent 35 requests for 20 questions: {'ok': 20, '503': 3, 'hang': 2, '500': 4, 'drop': 6}

=== 5. 8 requests: one after another, then at the same time ===
one after another:            2.4 s
async, at most  4 at once:   2.5 s (8 answered)
async, at most  8 at once:   2.4 s (8 answered)

=== 7. The client gives up after 2 s on a 300-token answer. Is the card free? ===
after giving up on a not streamed request, the next one took 16.29 s     (19.35 s in the other run)
after giving up on a streamed request, the next one took 0.23 s          (0.26 s)
```

Notice:

- **Part 2:** the same result as with the fake model: the proxy uses the same random numbers (a fixed seed), so both runs meet the same faults in the same order.
- **Part 5:** sending at the same time buys **nothing** here. Look at the server's terminal: the lines of these requests show `waited 0.40 s`, `waited 0.58 s`, `waited 0.77 s` and so on. Our server writes one answer at a time, so the requests only queue up inside it.
- **Part 7:** the client gave up after 2 seconds, but the server did not. Its terminal shows `300 answer tokens (length) ... total 18.18 s` for a request whose client had long gone, and the next request `waited 16.16 s`. With streaming, the server noticed that the client left, stopped, and the next request went through at once.

Stop the server with **Ctrl+C** in its terminal.

### 4. Run the tests, and use the client in the chat (1 min)

```bash
uv run pytest tests/test_client.py
```

[`tests/test_client.py`](../../tests/test_client.py) needs no server: `httpx.MockTransport` is a fake network, where a small function of the test plays the server and answers whatever the test needs (a 503, a broken connection, a good answer). The tests check every rule of this page: which failures are retried, that 400 is not, that `Retry-After` is respected, the deadline, the semaphore's limit, the same idempotency key on every attempt, the fallback, and that the chat works with the client inside:

```python
from orbit.llm.chat import Chat
from orbit.llm.client import ModelClient

chat = Chat(post=ModelClient().post)  # the chat from 'Messages, roles and the context window'
```

### What you built

- Orbit's model client, [`src/orbit/llm/client.py`](../../src/orbit/llm/client.py): timeouts for every attempt and a deadline for the whole call; retries with exponential backoff, full jitter and respect for `Retry-After`; no retry for wrong requests; an idempotency key; a fallback; and many requests at once with async and a semaphore
- Tests that need no server, in [`tests/test_client.py`](../../tests/test_client.py)
- A proxy that breaks requests on purpose, [`scripts/flaky_proxy.py`](../../scripts/flaky_proxy.py), and a demonstration that measures what the client saves, [`scripts/client_demo.py`](../../scripts/client_demo.py)

**For the assistant:** from now on, every new piece of Orbit that calls the model goes through `ModelClient`, not through a bare `httpx.post`. When the gateway arrives in a later phase, the client points at the gateway instead of the server, and the gateway takes over fallbacks and limits shared by everyone.

## Quiz after

These questions are about what you built and measured. Write your answer on the **Your answer** line under each question. Answer all 10 first, and only then check them in [Answers: quiz after](#answers-quiz-after) at the end of this page.

Reminder: a **retry** is sending the same request again after it failed; a **timeout** is the longest time to wait before giving up; the **proxy** in the practice is the program that broke 3 requests in 10 on purpose.

**1.** Through the proxy, the plain call answered 14 of 20 questions and `ModelClient` answered 20 of 20. How did the client do it?

- A. It tried again after each failure that may pass, after a short wait; it sent 35 requests for the 20 questions
- B. It sent every question to a second server at the same time
- C. It made the proxy break fewer requests
- D. It used a longer timeout, so no request failed

**Your answer:**

**2.** With the real model, the plain call took 24.3 s and `ModelClient` 33.6 s. Where did the extra time go?

- A. The client's answers were longer
- B. The client's code is slow
- C. To the extra requests and the waits between attempts: the backoff, and one second each time the server asked for it with Retry-After
- D. The model got slower during the run

**Your answer:**

**3.** A request with no messages was refused with 422 after one attempt. Why did the client not try again?

- A. The request itself is wrong, so the same request would get the same "no"; a retry only adds work for the server
- B. It had used up its deadline
- C. The semaphore was full
- D. 422 means the server is down for good

**Your answer:**

**4.** After a 503, the client's log said `retrying in 1.00 s`, while after a 500 it waited only about 0.2 s. Why the difference?

- A. HTTP always requires a wait of exactly 1 second after a 503
- B. The client waits longer after a 503 because it is more serious than a 500
- C. The 503 came with `Retry-After: 1`, and the client never comes back sooner than the server asked
- D. It is random: it could have been the other way round

**Your answer:**

**5.** With the fake model, 20 requests took 10.4 s one after another, 2.7 s async with at most 4 at once, and 0.6 s with at most 20. Why did async help so much?

- A. Async makes the processor calculate faster
- B. Each request mostly waits for the server; one async thread can wait for many requests at the same time, so with 4 places 20 requests take about 5 rounds of 0.5 s
- C. The client compressed the requests
- D. The fake model gave shorter answers to async requests

**Your answer:**

**6.** With the real model, 8 requests took 2.4 s one after another and 2.4 s when sent all at once. Why no gain?

- A. The semaphore did not work with the real server
- B. Our server writes one answer at a time, so the requests only waited in its queue instead of the client's
- C. The network between the client and the server is too slow
- D. Async only works with the fake model

**Your answer:**

**7.** Four equal calculations took 2.1 s one after another, 5.4 s in 4 threads and 0.7 s in 4 processes. Why did threads not help?

- A. The computer has only one processor core
- B. Threads can only wait for the network, they cannot calculate
- C. The four threads calculated four different things
- D. Because of the GIL (global interpreter lock), only one thread runs Python code at a time; the threads took turns and lost time passing the lock, while each process has its own Python and runs on its own core

**Your answer:**

**8.** The client gave up after 2 seconds on a 300-token answer without streaming. The next request took 16 to 19 seconds. Why?

- A. The client was still waiting for the first answer
- B. The server restarted after the timeout
- C. The second request was much longer
- D. The server did not notice that the client had left, and kept writing all 300 tokens for nobody; the next request waited for the card

**Your answer:**

**9.** What does that measurement teach about timeouts and retries for our server?

- A. A timeout shorter than a normal answer makes things worse: the server still writes the abandoned answer, and a retry adds another one for it to write
- B. Timeouts should be as short as possible
- C. Retries are never useful with a model server
- D. Streaming makes the answer itself faster

**Your answer:**

**10.** `ModelClient` sends the same `Idempotency-Key` header with every attempt of one call. What is it for?

- A. It makes the request faster
- B. It lets a server that supports it see that a retry is the same request again, so that an action (such as a refund) is done only once
- C. It logs the user in
- D. It tells the server which model to use

**Your answer:**

**Done?** Check yourself in [Answers: quiz after](#answers-quiz-after).

## Interview questions

After this iteration you can answer these. Pick two, say your answer out loud in under 2 minutes, then compare with the [model answers](#answers-interview-questions) at the end of this page.

A few words appear in almost every question:

- **LLM** (large language model): a program that learned from a huge amount of text to guess the next piece of text. A **model API** is the address where programs send it requests.
- **Retry:** sending the same request again after it failed. **Backoff:** waiting before the retry, longer each time.
- **Timeout:** the longest time a client waits for an answer before it gives up.

### AI engineering

**1. Write a client for a model API with timeouts, retries and backoff.**

*Say which errors you retry, how long you wait between tries, when you give up, and what you do then (a fallback is a second server or model to ask).*

**2. Which failures of an LLM call do you retry, and what makes a retry safe?**

*Think of status codes such as 400, 429 and 503, of timeouts, and of idempotent requests: requests that have the same effect sent once or twice.*

**3. You must send 10,000 prompts to a paid LLM service as fast as possible. How do you do it without being blocked?**

*Think of async code, a semaphore (a limit on how many requests are on their way at once), the 429 answer "too many requests", and backoff.*

**4. Your client's timeout fires and it retries. What happens on the server, and how can retries make an outage worse?**

*Think of what our server did after the client gave up, and of many clients retrying at the same moment.*

### Python

**5. Threads, processes or asyncio: when do you use which? What is the GIL?**

*The GIL (global interpreter lock) lets only one thread of a Python program run Python code at a time. Think of work that waits for the network against work that calculates.*

**6. How does asyncio's event loop work?**

*The event loop is the part of Python's asyncio that switches between tasks. What happens at an await?*

### From the question banks

The folder [questions/](../../questions/) holds three lists of interview questions, with an estimate of how often each one is asked: **AI** (AI engineering), **DE** (data engineering) and **ML** (machine learning engineering). The number is the question's number in its list. This iteration prepares you for the questions below. Ask yourself each one. The last column says where on this page the answer is.

| Bank | Question | Where the answer is |
|---|---|---|
| AI 319 | How do you handle retries, backoff and idempotency for LLM calls? | [Interview questions 2 and 4](#answers-interview-questions), [Theory, part 3](#3-retries-exponential-backoff-and-jitter) and [part 4](#4-idempotent-requests-is-a-retry-safe) |
| AI 365 | Write an LLM client with retries, timeouts and a fallback | [Interview question 1](#answers-interview-questions), [Theory, parts 2 to 5](#2-timeouts-never-wait-forever) and [Practice, step 1](#1-read-the-client-2-min) |
| AI 424 | How do Python's asyncio and its event loop work? | [Interview question 6](#answers-interview-questions) and [Theory, part 6](#6-many-requests-at-once-threads-processes-and-async) |
| AI 425 · DE 163 · ML 460 | Threads, processes or asyncio, and what is the GIL? | [Interview question 5](#answers-interview-questions), [Theory, part 6](#6-many-requests-at-once-threads-processes-and-async) and [Practice, step 2](#2-break-the-line-on-purpose-with-a-fake-model-3-min) |
| AI 426 | How do you make many LLM calls at once, with a semaphore and backoff? | [Interview question 3](#answers-interview-questions), [Theory, part 6](#6-many-requests-at-once-threads-processes-and-async) and [Practice, step 3](#3-the-same-with-the-real-model-4-min) |

## Finish

1. Add a row for this iteration to the [progress table](../README.md#progress), with your two quiz scores and the date, for example:

```
| 007 | [A client that survives errors](phase-00-llm-basics/007-a-client-that-survives-errors.md) | Build | 6/10 | 9/10 | 2026-12-28 |
```

2. Add what you measured to the [scoreboard](../../docs/scoreboard.md), with your own numbers from step 3 of the practice (put the next free number in the first column). A row there always says what it was compared with; here, the client against a plain call through the same broken line:

```
| N | 007 · A client that survives errors | Questions answered out of 20 through a line that breaks 3 requests in 10 (Qwen3-8B, one V100) | 20/20 with ModelClient (35 requests, 33.6 s) | 14/20 with a plain call (20 requests, 24.3 s) | `uv run python scripts/client_demo.py --server http://127.0.0.1:8000`, with the server running |
```

3. Update the counts in the README (how many iterations you have finished, how ready you are for each interview, how far the next milestone is):

```bash
uv run python scripts/build_roadmap.py
```

4. Save a snapshot of your work in git (the project's history) and upload it:

```bash
git add -A
git commit -m "Iteration 007: a client that survives errors"
git push
```

## Answers

Open each part only after you have answered its questions.

### Answers: quiz before

**1. D.** Taught in 'Serve the model as an API', theory part 2. The status code is the server's short report on the request: 200 means OK and the answer is in the body, 404 that the address does not exist, 422 that the request was understood but is not valid, 500 that something broke inside the server. This iteration's client decides from that number whether to try again.
*Why not the others:* A: the port is part of the address the client calls, chosen before the request is sent. B: the token counts are in the body, in the field `usage`. C: the model's name is in the body, in the field `model`.

**2. B.** Taught in 'Serve the model as an API', theory part 6. The server has a lock (a key that only one request can hold), so it writes one answer at a time. Each answer took about 1.9 s, and each user waited for all the answers in front of them: the tenth waited 17.3 s for the first word. This iteration's client meets the same queue when it sends many requests at once.
*Why not the others:* A: client and server were on the same computer; the network took about 0.01 s. C: the speed per token stayed the same for each answer, in the server's log. D: all ten users sent the same short question.

**3. A.** Taught in 'Serve the model as an API', theory part 4. The server raises a flag when the client goes away, and `generate()` (the function that writes the answer) checks it after every token and stops. In that test the next request waited only 0.07 s for the card. This iteration measures what happens when the request was not streamed.
*Why not the others:* B: the server keeps no answers; every request is answered anew. C: the server knows nothing about email. D: the server keeps running; restarting would cost about 16 seconds of loading.

**4. C.** Taught in 'Messages, roles and the context window', theory part 6. The conversation and the longest answer do not fit together into the context window, and they will not fit later either: the same request is refused again. The client must change it, for example by dropping the oldest turns, as the chat does, or by lowering max_tokens.
*Why not the others:* A: waiting does not make a conversation shorter. B: our server refuses it instead of cutting it, on purpose, so that nothing is forgotten silently. D: sending it many times gets many refusals and loads the server for nothing.

**5. B.** Taught in 'Messages, roles and the context window', theory part 1. The model and the server keep nothing between two requests; the chat gives the model a memory by sending the whole conversation every time. For this iteration it means that a retry is complete on its own: it carries everything the model needs, and any copy of the server could answer it.
*Why not the others:* A: the server runs the model on a graphics card. C: it answers as many questions as it is sent, one after another. D: the weights stay in the card's memory, loaded once when the server starts.

**6. C.** Taught in 'Tokens and generation', theory part 4. The model gives every possible next token a score; temperature 0 means greedy decoding: always take the token with the highest score, so the same prompt always gives the same answer. With a temperature above 0 the token is drawn at random by the chances, and a repeated request can get a different answer.
*Why not the others:* A: the temperature changes which token is picked, not how fast. B: picking every token with the same chance would be a very high temperature, not 0. D: the length is set by max_tokens and the end token.

**7. A.** Taught in 'Serve the model as an API', theory part 3. `finish_reason` says why an answer ended: `stop` when the model wrote its end-of-turn token, `length` when it reached `max_tokens` and was cut off. A program that needs a complete answer must check it.
*Why not the others:* B: that is `stop`. C: a prompt that is too long is refused with 400 before the model writes anything. D: running out of memory would be a server error, not a normal answer.

**8. C.** Taught in 'Setup and first LLM call', theory part 4. 8 billion weights × 2 bytes = 16 billion bytes = 16 GB. On our server the model takes 15.3 GiB of the card's 32 GB, which is why one model server holds a whole card while it waits for requests.
*Why not the others:* A: 4 GB would be half a byte per weight (int4). B: 8 GB would be one byte per weight (int8). D: 32 GB would be 4 bytes per weight (fp32), or the whole memory of a V100.

**9. D.** Taught in 'How a language model works', theory part 6. A hallucination is a confident, fluent answer that is false. With a plain support prompt our model invented a phone number, a founding year and a loyalty program for Orbit, and admitted not knowing 0 times out of 8. It was trained to write likely text, not true text.
*Why not the others:* A: a cut-off answer is `finish_reason: "length"`. B: the wrong language is an instruction not followed. C: slowness is about speed, not truth.

**10. D.** Taught in 'Serve the model as an API', theory part 5. The time of a whole answer is about the time to the first token plus one time per token for every token after it: about 0.08 + 511 × 0.056 ≈ 28.7 seconds, or 512 ÷ 18 ≈ 28 seconds. This iteration uses that number to choose the client's timeout: it must be longer than the slowest normal answer.
*Why not the others:* A: 3 seconds was a 51-token answer. B: 10 seconds would need about 51 tokens per second, close to the card's limit, not our server's speed. C: 15 seconds would need about 34 tokens per second.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress).

Now go back up and read the [theory](#theory).

### Answers: quiz after

**1. A.** Six of the first 20 requests met a fault. The plain call tried once and lost all six. `ModelClient` waited a short random time and tried again, up to four attempts per question, so each question had several chances; in total it sent 35 requests for 20 questions. One question needed all four.
*Why not the others:* B: the client sends to one server; a second server would be the fallback, which was not set. C: the proxy broke 3 in 10 for both; it does not know who is calling. D: the timeout was the same (10 s); the hangs still timed out, and the client retried them.

**2. C.** Reliability costs time: 15 extra requests, a random wait before each retry, and a full second after each 503, because the server asked for it with `Retry-After: 1`. The plain call was faster only because it gave up on 6 questions.
*Why not the others:* A: both asked the same questions with the same limit of 20 tokens and temperature 0, so the answers were the same. B: the client's own work takes far less than a millisecond per request. D: the server's log showed the same speed throughout.

**3. A.** 422 means "your request is not valid", here because the list of messages is empty. Nothing about it will change by waiting. The client raised `RequestRefused` at once, with the server's own explanation, and the proxy counted exactly one request.
*Why not the others:* B: the deadline is 300 seconds; the call took a fraction of one. C: the semaphore is used only by `post_many()`; this was one request. D: 422 says nothing about the server being down: the server answered, and quickly.

**4. C.** The proxy's 503 carried the header `Retry-After: 1`. `ModelClient` takes the longer of its own backoff (a random wait, below 0.5 s for the first retry) and the server's wish, so it waited exactly 1.00 s. After a 500, without that header, it used its backoff alone.
*Why not the others:* A: HTTP sets no fixed wait for 503; the server may or may not send Retry-After. B: the client treats 500 and 503 the same; only the header made the difference. D: the backoff is random, but it can never be above 0.5 s for the first retry, so 1.00 s came from the header.

**5. B.** The client spends almost all its time waiting for answers. Async code waits for many of them at the same time, in one thread: with 4 places, 20 requests run in about 20 ÷ 4 = 5 rounds of 0.5 s, so about 2.5 s; we measured 2.7 s. With 20 places, all in one round: 0.6 s.
*Why not the others:* A: async does not calculate anything faster; it waits for several things at once. C: nothing was compressed. D: the fake model always answers the same text after the same 0.5 s.

**6. B.** Our server has a lock: one answer at a time. The 8 requests arrived together, and 7 of them waited inside the server; its log showed `waited` growing from 0.40 s to almost 2 s. The work is the same, so the total time is the same. An inference engine, which writes many answers together, would turn the same client code into a real gain.
*Why not the others:* A: the semaphore worked: all 8 answers came back. C: client and server are on the same computer; the network took almost no time. D: async works with any server; this server cannot work on two requests at once.

**7. D.** Pure calculation in Python needs the GIL all the time. Four threads in one program take turns holding it, so they are no faster than one after another, and passing the lock back and forth cost extra (5.4 s against 2.1 s). Four processes are four separate Pythons with four GILs, on four cores: 0.7 s.
*Why not the others:* A: the processes ran three times faster, so the computer has several cores. B: threads can calculate; they only cannot run Python code at the same moment. C: all four calculations were the same (count the primes below 200,000).

**8. D.** Without streaming, our server collects the whole answer before it sends anything, and it does not look at the connection while it writes. The client's timeout closed the connection after 2 seconds, but the server went on to write all 300 tokens (its log: `300 answer tokens (length) ... total 18.18 s`), and the next request waited for the card: `waited 16.16 s`. With streaming, the server noticed the closed connection and stopped.
*Why not the others:* A: the client had given up; it was not waiting any more. B: the server kept running; its log shows both requests. C: the second request asked for one token.

**9. A.** A timeout ends the client's waiting, not the server's work. If the timeout is shorter than a normal answer, every slow answer becomes a failure, the retry adds a second answer to write, and the server falls further behind: a small retry storm made by one client. So set the timeout above the slowest normal answer (plus the queue), and prefer requests that the server can stop, such as streamed ones.
*Why not the others:* B: a very short timeout causes exactly the problem of part 7. C: retries saved 6 of 20 questions in part 2. D: streaming does not make the answer faster; here it let the server stop writing for nobody.

**10. B.** An idempotency key names one operation. Every attempt of the same call carries the same key; a server that supports it remembers the keys it has done, and answers a repeated key with the first result instead of doing the work again. That makes retries safe for requests that change something, such as payments. Our server ignores the header, which is harmless.
*Why not the others:* A: a header of 32 characters does not change the speed. C: logging in uses other headers (such as a key or a token). D: the model is named in the body of the request, in the field `model`.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress) next to your quiz-before score.

Next: the [interview questions](#interview-questions).

### Answers: interview questions

Read these only after you have answered out loud. The words in **bold** are the proper technical terms: use them in a real interview. The plain explanation next to each one is for you, so you understand what you are saying.

#### 1. Write a client for a model API with timeouts, retries and backoff.

The core, as in Orbit's `ModelClient` (shortened):

```python
RETRY_STATUS = {408, 429, 500, 502, 503, 504}
RETRY_ERRORS = (httpx.TimeoutException, httpx.NetworkError, httpx.RemoteProtocolError)


def post(self, path, body):
    headers = {"Idempotency-Key": uuid.uuid4().hex}  # the same for every attempt
    started = time.monotonic()
    with httpx.Client(timeout=self.timeout) as http:  # connect, read, write, pool
        for attempt in range(1, self.retry.max_attempts + 1):
            try:
                response = http.post(self.server + path, json=body, headers=headers)
            except RETRY_ERRORS as error:
                last_error, asked = type(error).__name__, None
            else:
                if response.status_code < 400:
                    return response.json()
                if response.status_code not in RETRY_STATUS:
                    raise RequestRefused(response.status_code, error_message(response))
                last_error, asked = response.status_code, retry_after(response)
            if attempt == self.retry.max_attempts:
                break
            delay = random.uniform(0, min(cap, base * 2 ** (attempt - 1)))  # full jitter
            delay = max(delay, asked or 0)  # Retry-After
            if time.monotonic() - started + delay > self.retry.deadline:
                break
            time.sleep(delay)
    if self.fallback:
        return self.fallback.post(path, body)
    raise ModelUnavailable(..., attempt, last_error)
```

The points to say out loud:

- **Timeouts on every attempt**, split into connect, read, write and pool, and a **deadline** for the whole call. The read timeout must cover the slowest normal answer plus queueing (without streaming, nothing arrives until the end).
- **Classify errors.** Retry the **transient** ones: 408, 429, 5xx, timeouts, refused or dropped connections. Never retry 400, 401, 403, 404, 422: the request is wrong, and the answer will not change.
- **Exponential backoff with jitter** and a cap, and a small **maximum number of attempts** (3 to 5). Respect **Retry-After**.
- **Idempotency:** retry only what is safe to repeat; send an **idempotency key** for anything with side effects.
- **Give up cleanly:** a typed error with the number of attempts and the last error, then a **fallback** (a second server or model) if there is one.
- **Observe it:** log every retry, and count retries per minute. A rising retry rate is an early warning that the server is in trouble.
- In production you would not write the loop by hand every time: the official SDKs (ready-made client libraries) of the paid services have retries built in, libraries such as tenacity add them to any function, and a **gateway** does it for a whole company. Writing it once by hand is how you learn what those settings mean.

#### 2. Which failures of an LLM call do you retry, and what makes a retry safe?

- **Retry:** 429 (rate limit; wait at least `Retry-After`), 503 and 502/504 (overloaded, restarting, or a proxy in between got no answer), 500 a few times (it may be a one-off), timeouts, and broken connections.
- **Do not retry:** 400 (bad request, including "the context is too long"), 401/403 (not logged in or not allowed), 404, 422 (invalid body). Fix the request instead: shorten the prompt, fix the field, renew the key.
- **Special cases with LLMs:** a 400 for "context length exceeded" needs a shorter prompt, not a retry. A 200 whose content is wrong (bad JSON, a refusal) is not an HTTP failure; repairing it is a separate loop, with the error fed back to the model ('Structured output').
- **What makes a retry safe: idempotency.** An **idempotent** request has the same effect once or many times. After a timeout, the client does not know whether the server did the work. A plain chat completion changes nothing on the server, so a retry only costs tokens and may give a different text when sampling. A call that *acts* (sends an email, issues a refund, through a tool) needs an **idempotency key**: one random name per operation, sent with every attempt, so the server does it once and answers repeats with the first result.
- **Streaming:** retry only before the first piece arrives; after that, a retry would show the person a second answer.

#### 3. You must send 10,000 prompts to a paid LLM service as fast as possible. How do you do it without being blocked?

- **Async I/O:** the work is **I/O-bound** (waiting for the network), so one thread with **asyncio** can keep hundreds of requests in flight. Use an async HTTP client (httpx's `AsyncClient`, or the SDK's async client) and share one client, so connections are reused.
- **A semaphore** limits the requests in flight (say 50). Choose the number from the service's **rate limits** (requests and tokens per minute), not from how many you have.
- **Backoff on 429**, with jitter, respecting `Retry-After`. If 429s keep coming, lower the concurrency: adaptive limits slowly raise it while all goes well and cut it on 429s.
- **Collect results without losing them:** `asyncio.gather(..., return_exceptions=True)`, so one failure does not cancel the rest; keep the order; save results as they arrive, so a crash at prompt 9,000 does not lose the first 8,999, and re-run only the failures.
- **Count tokens and cost** as you go, and set a budget.
- **Consider a batch API:** many providers accept a file of requests and answer within hours at a lower price. For 10,000 prompts that are not urgent, it is often the better choice.
- On our own server, more concurrency bought nothing (2.4 s either way for 8 requests), because it writes one answer at a time. With an inference engine that batches, the same client code becomes much faster.

#### 4. Your client's timeout fires and it retries. What happens on the server, and how can retries make an outage worse?

- **A timeout only stops the client from waiting.** The server may go on working. We measured it: our server, without streaming, wrote all 300 tokens of an abandoned answer (18 s), and the next request waited 16 to 19 seconds. A retry then adds a *second* answer to write: twice the work for one question.
- **Retry storms.** When a server slows down, timeouts fire, every client retries, and the load doubles or triples exactly when the server can handle it least. Several layers that each retry multiply the effect (3 layers × 4 attempts = 64 requests per click).
- **How to prevent it:**
  - timeouts above the slowest normal answer, from measured p99 latencies (the waiting time that 99 out of 100 requests stay under);
  - retries in **one layer** only, with a small maximum, exponential backoff and **jitter**;
  - a **retry budget**: retries may add at most, say, 10% to the normal traffic;
  - a **circuit breaker**: after many failures, stop calling the server for a while and fail fast, so it can recover;
  - **cancellation**: let the server stop work whose client has left (streaming did that on our server: 0.23 s for the next request), and give requests a deadline that the server can see;
  - **load shedding** on the server: answer 503 quickly when the queue is too long, instead of accepting work that will time out anyway.

#### 5. Threads, processes or asyncio: when do you use which? What is the GIL?

- **The GIL** (global interpreter lock): in CPython, the usual Python, only one thread per process runs Python code at a time. It protects the interpreter's internal state (such as the counts that track which objects are still used). A thread that waits for I/O, or runs C code that releases the lock (much of NumPy and PyTorch), lets others run.
- **I/O-bound work** (HTTP calls, database queries, files): **asyncio** for many concurrent waits with little memory per task; **threads** when the libraries are not async, or for a few calls. Both overlap the waiting.
- **CPU-bound work in pure Python** (parsing, feature calculation): **processes** (`ProcessPoolExecutor`, `multiprocessing`), one per core. They cost start-up time and copying data between them.
- **Our measurement:** four pure-Python calculations took 2.1 s one after another, 5.4 s in four threads (slower, because the threads fought over the GIL) and 0.7 s in four processes. For I/O, async took 20 requests from 10.4 s to 0.6 s in one thread.
- **What is changing:** since Python 3.13 there is a separate **free-threaded** build without the GIL. It is still being adopted, and libraries must support it; most production code still runs with the GIL.

#### 6. How does asyncio's event loop work?

- An `async def` function is a **coroutine**: calling it makes an object that can run, pause and resume. `asyncio.run()` starts an **event loop** and runs the first coroutine in it; `asyncio.create_task()` or `gather()` add more **tasks**.
- The loop runs **one task at a time, in one thread**. A task runs until it reaches an `await` on something that is not ready (data from a socket, a timer). Then it gives control back to the loop.
- The loop asks the operating system which **sockets** (the ends of network connections) have data (with `epoll` on Linux: one call that watches thousands of connections) and which timers have run out, and resumes the tasks that can go on.
- **Consequences:** switching happens only at `await`, so there are no surprises in between (fewer race conditions than threads). But one task that blocks without `await` (`time.sleep`, a slow calculation, a library that is not async) freezes **all** tasks. Push such work to a thread (`asyncio.to_thread`) or a process.
- **Tools:** `asyncio.Semaphore` limits concurrency, `asyncio.wait_for` or `asyncio.timeout` set time limits, `gather(..., return_exceptions=True)` collects results without one failure cancelling the rest, and `TaskGroup` (since Python 3.11) cancels the siblings when one task fails.
- An analogy: one waiter for many tables. They take an order to the kitchen (`await`), serve other tables while it cooks, and come back when the dish is ready. A waiter who stands at the kitchen door (a blocking call) leaves every table waiting.

---

<!-- nav:start -->
**Previous:** [006 · Structured output](006-structured-output.md) · **Next:** [008 · Thinking models and choosing a model](008-thinking-models-and-choosing-a-model.md) · [Phase 00: Talk to a model](README.md) · [Roadmap](../../ROADMAP.md)

**Next milestone:** *Your first model predicts which orders will arrive late.* (The first model, end to end, in 15 iterations)
<!-- nav:end -->
