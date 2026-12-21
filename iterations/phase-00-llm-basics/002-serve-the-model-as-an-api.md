# 002 · Serve the model as an API

`AI` · `Build` · [Phase 00: Talk to a model](README.md) · 30 minutes

**Goal:** turn the model into a service: a program that keeps Qwen3-8B loaded on a graphics card and answers questions that other programs send it over the network. Call it from the terminal and from Python, watch the answer arrive word by word, and measure how long people wait.

**You will learn:** what an API and HTTP are, why model servers copy the shape of OpenAI's API, how streaming sends an answer while it is still being written, and the three numbers that describe the speed of a model server: time to first token, time per output token and throughput.

**Words you need first:**

- **LLM** (large language model): a program that learned from a huge amount of text to guess what comes next. We run **Qwen3-8B** on our own server.
- **GPU** (graphics card): the chip that does the model's calculations. Our server has 8 of them, of the type NVIDIA V100.
- **Token:** a small piece of text (a word, part of a word, a digit) that the model reads and writes as one unit. The model writes its answer one token at a time.
- **Prompt:** everything we send to the model: the messages, wrapped in the model's chat format.
- **Transformers:** the Python library that loaded and ran the model in iterations 000 and 001.

> **From Ines, product manager of the assistant:** Today our model only answers when someone types a command on the server. The assistant, the support tools and every other part of Orbit will need to ask it things from their own programs, so please turn it into a service (a program that runs all the time and answers requests). And when people chat with it, show the answer while it is being written: a blank screen for three seconds feels broken, even when the answer is good.

## How to use this page

Everything for this iteration is on this one page. Work from top to bottom, and do not look at the answers before you have answered.

| Step | What you do | Time |
|---|---|---|
| [Quiz before](#quiz-before) | Answer 10 review questions about earlier iterations, then check them | 5 min |
| [Theory](#theory) | Read the ideas behind this iteration | 5 min |
| [Practice](#practice) | Start the server, call it, measure it | 10 min |
| [Quiz after](#quiz-after) | Answer 10 questions about what you did, then check them | 5 min |
| [Interview questions](#interview-questions) | Answer two out loud, then compare with the model answers | 5 min |
| [Finish](#finish) | Write down your scores and what you measured, and save your work | 2 min |
| [Answers](#answers) | All the answers, at the end of the page | |

## Quiz before

These 10 questions review what 'Setup and first LLM call' and 'Tokens and generation' taught: the ideas that this iteration builds on. Each question names the iteration it comes from, and nothing in it is new. Write your answer on the **Your answer** line under each question, or run `uv run python scripts/quiz.py 002` to answer by clicking. Answer all 10 first, and only then check them in [Answers: quiz before](#answers-quiz-before) at the end of this page. If you are not sure, guess: the answers say where each idea was taught, so you can read it again.

A few words used below: an **LLM** (large language model) is a program that learned from lots of text to guess what comes next. A **token** is a small piece of text that the model reads and writes as one unit. The **weights** (also called **parameters**) are the numbers the model learned in training; Qwen3-8B, the model we run, has about 8 billion of them. A **GPU** (graphics card) is the chip that runs the model.

**1.** *(review: 'Setup and first LLM call')* After loading Qwen3-8B, `hello_llm.py` (the script that asked the model its first question) reported 15.3 GiB of GPU memory in use. (A GiB is a unit of memory, 1,073,741,824 bytes, a little more than a GB, which is 1,000,000,000 bytes.) Where does that number come from?

- A. Half of the card's 32 GB, which PyTorch (the library that runs the model) always reserves
- B. The weights: 8.2 billion parameters × 4 bytes (fp32), counted in GiB
- C. The KV cache (the model's notes about the tokens it has read) for the 29-token prompt
- D. The weights: 8.2 billion parameters × 2 bytes (fp16), counted in GiB

**Your answer:**

**2.** *(review: 'Setup and first LLM call')* The V100 graphics card reads about 900 GB per second from its memory (its memory bandwidth). Qwen3-8B's weights take 16 GB in fp16 (2 bytes per number), and the card must read all of them once for every token it writes. At best, about how many tokens per second can it write for one request?

- A. About 9
- B. About 56
- C. About 900
- D. About 14,400

**Your answer:**

**3.** *(review: 'Setup and first LLM call')* `check_gpu.py` (the script that measures the speed of the graphics cards) runs one matrix multiplication (multiplying two big tables of numbers) before it starts the timer. Why?

- A. The first run pays one-time costs, such as loading the small GPU programs (kernels) and reserving memory, so it is slower than the runs after it
- B. The card must get warm, like a car engine, before it reaches full speed
- C. To check that the multiplication gives the right result before timing it
- D. To copy the model's weights onto the card before the timer starts

**Your answer:**

**4.** *(review: 'Setup and first LLM call')* 'Setup and first LLM call' named batching as one way to make a model server faster. What is batching, and what does it improve?

- A. Storing the weights in fewer bits (int8, int4), so the model gets smaller and each answer gets faster
- B. Splitting the model over several graphics cards, so each card does a part of every layer
- C. Keeping the answers to questions asked before, so a repeated question is answered at once
- D. Answering many requests with each read of the weights, so the total tokens per second goes up, while a single answer is not faster

**Your answer:**

**5.** *(review: 'Setup and first LLM call')* You add a package (ready-made code written by others) to the project, and then run `uv sync`. (uv is the tool that installs Python and the packages a project needs.) What does `uv sync` do?

- A. Saves the project in git (the project's history) and uploads it
- B. Installs the newest version of every package, whatever was written down before
- C. Checks that the graphics cards work and measures their speed
- D. Makes `.venv` (the project's private folder of packages) match the exact versions written in the lock file, `uv.lock`

**Your answer:**

**6.** *(review: 'Tokens and generation')* Writing an answer has two phases, called prefill and decode. Which sentence is right?

- A. Decode reads the whole prompt at once; prefill writes the answer
- B. Prefill reads the whole prompt at once, in parallel; decode writes the answer one token after another
- C. Both phases work one token at a time
- D. Prefill only happens while the model is being trained

**Your answer:**

**7.** *(review: 'Tokens and generation')* Two numbers describe how fast a model answers: TTFT (time to first token: how long until the first word appears) and tokens per second. Which part of the work mostly decides the TTFT?

- A. The decode, because every token of the answer is a separate trip through the model
- B. Loading the model from the disk, which happens before every answer
- C. The prefill: the model must read the whole prompt before the first token can come out
- D. The tokenizer, which turns the finished answer back into text

**Your answer:**

**8.** *(review: 'Tokens and generation')* For SQL (the language for asking databases questions) and other tasks with one right answer, we use greedy decoding (`do_sample=False`, which is what temperature 0 does). What does it do?

- A. It picks a token at random, weighted by the chances, so every answer is different
- B. It always takes the most likely next token, so the same prompt always gives the same answer
- C. It keeps only the most likely tokens whose chances add up to 90%, and picks among them
- D. It writes the whole answer at once instead of one token at a time

**Your answer:**

**9.** *(review: 'Tokens and generation')* The model writes its answer one token at a time. When does it stop?

- A. When it writes the end-of-turn token (`<|im_end|>` for Qwen), or when it reaches the limit `max_new_tokens`
- B. After a fixed time, about 10 seconds
- C. When the answer has as many tokens as the prompt
- D. When it writes a full stop, the token `.`

**Your answer:**

**10.** *(review: 'Tokens and generation')* In a chat, every message has a role: who is speaking. What is the message with the role `system`?

- A. One of the model's own earlier answers
- B. The question that the person typed
- C. Background instructions from the people who build the app, such as "You are a SQL expert", sent as the first message
- D. A note from the operating system (Linux or Windows) about an error

**Your answer:**

**Done?** Check yourself in [Answers: quiz before](#answers-quiz-before), then come back and read the theory.

## Theory

How a model on one graphics card becomes a service that any program can call, and how to measure what people wait for. Every new word is explained the first time it appears.

**Quick reminder.** An **LLM** (large language model) is a program that has read a huge amount of text and learned one skill: given some text, guess the next **token** (a small piece of text, often part of a word). Qwen3-8B, the model we run, has 8 billion learned numbers inside, called **weights**. In iterations 000 and 001 we ran it from scripts: start, load, answer one question, stop.

### 1. From a script to a service

A script loads the model, answers one question and ends. Loading Qwen3-8B takes 15 to 25 seconds on our server (we measured 16.0 s), and answering a short question about 3 seconds. If every question started a new script, people would wait more for the loading than for the answer.

A **server** is a program that starts once, loads the model once, and then waits. Other programs, called **clients**, send it **requests** (questions) and get back **responses** (answers). The weights stay in the graphics card's memory between requests. Think of a restaurant: a script is cooking at home, where you buy the food, cook, eat and wash up for every meal. A server is a restaurant kitchen that stays open all day: the ovens are already hot, and each order only needs cooking.

How do the client and the server agree on what to send? Through an **API** (application programming interface): the agreed way in which one program asks another for something. An API says which address to call, what to send and what comes back. Putting a model behind an API, so that programs can ask it, is called **serving** the model, and a server that does it is a **model server**.

Where does the server wait? On a **port**: a numbered door on a computer. One computer can run many servers, each listening at its own door. Ours listens on port 8000. The address **127.0.0.1** (also called **localhost**) means "this same computer". A server that listens on `127.0.0.1:8000` can only be reached by programs on the same computer, which is what we want for now: our server has no login yet, so nobody else should reach it.

### 2. HTTP in five minutes

Clients and servers on the web talk in **HTTP** (hypertext transfer protocol): a set of rules for what a request and a response look like. A request has:

- a **method**: what the client wants. `GET` means "give me something" (a page, a list). `POST` means "here is some data, work on it".
- a **path**: which address on the server, such as `/v1/chat/completions`. One address of a server is called an **endpoint**.
- **headers**: short notes about the request, such as `Content-Type: application/json` ("the body is JSON").
- a **body**: the data itself. Only some methods, like POST, carry one.

The data travels as **JSON** (JavaScript object notation): a text format for data with names and values in curly brackets, such as `{"role": "user", "content": "Hi"}`. Almost every web API uses it, from any programming language.

A response has a **status code**, a three-digit number that says how it went, and a body:

| Code | Meaning | When our server gives it |
|---|---|---|
| 200 | OK | The answer is in the body |
| 404 | Not found | The path does not exist, for example a typo in the address |
| 422 | Unprocessable: "I understood you, but the request is not valid" | A field is missing or has the wrong type, for example no messages at all |
| 500 | Server error | Something broke inside the server |

Our server is written with **FastAPI**, a Python library for web servers: you write a function, and FastAPI calls it when a request for its path arrives. FastAPI uses **Pydantic**, a library that checks data against a description. We describe what a valid request looks like (a list of at least one message, a number for `max_tokens`, and so on), and Pydantic refuses everything else with 422 before our code runs. **uvicorn** is the program that runs the server: it listens on the port, reads the HTTP requests and hands them to FastAPI.

### 3. The OpenAI-compatible chat API

OpenAI's API for chat became the shape that almost the whole industry copies. A server that accepts the same requests and gives the same responses is **OpenAI-compatible**. vLLM, llama.cpp, Ollama and most paid model services offer this shape. Any program, library or tool written for OpenAI's API then works with our server too: only the address changes. We checked this with OpenAI's own Python library. Pointed at our server, it got answers, streamed answers and the list of models, with no other change:

```python
from openai import OpenAI  # OpenAI's own library for calling its API

# base_url: our server instead of OpenAI's. Our server checks no key, so any text will do.
client = OpenAI(base_url="http://127.0.0.1:8000/v1", api_key="not-needed")
answer = client.chat.completions.create(
    model="qwen3-8b", messages=[{"role": "user", "content": "Name one famous database."}]
)
print(answer.choices[0].message.content)
```

(We ran it with `uv run --with openai python <file>`: `--with` adds a package for this one run, without adding it to the project.)

The main request is a **chat completion**: a conversation goes in, the next message comes out. The request:

```json
{
  "model": "qwen3-8b",
  "messages": [{"role": "user", "content": "Name one famous database."}],
  "max_tokens": 200,
  "temperature": 0,
  "stream": false
}
```

- `messages`: the conversation. Each message has a **role** (`system` for background instructions, `user` for the person, `assistant` for the model) and its `content`.
- `max_tokens`: the longest answer allowed, in tokens.
- `temperature` and `top_p`: the sampling settings from 'Tokens and generation'. `temperature: 0` means **greedy decoding**: always take the most likely token, so the same question gets the same answer. Our server's defaults, when the client sends none, are temperature 0.7 and top_p 0.8, the values the makers of Qwen3 recommend for answers without thinking.
- `stream`: `true` to get the answer in pieces (part 4).

The response (shortened a little):

```json
{
  "id": "chatcmpl-319365b05a36",
  "object": "chat.completion",
  "model": "qwen3-8b",
  "choices": [{"index": 0,
               "message": {"role": "assistant", "content": "Hello, I'm Orbit. How can I help?"},
               "finish_reason": "stop"}],
  "usage": {"prompt_tokens": 20, "completion_tokens": 12, "total_tokens": 32}
}
```

- `finish_reason`: why the answer ended. `stop`: the model wrote its end-of-turn token, the answer is complete. `length`: it hit `max_tokens`, so the answer is cut off.
- `usage`: how many tokens went in and came out. Paid services bill by these numbers, and we use them to measure speed.

Why this matters for Orbit: later, an **inference engine** (a program built only to run models fast, vLLM in our case) replaces this server, and a **gateway** (one door in front of all models, which adds logins, limits and a record of every call) stands before it. Because every program talks the same API, none of them has to change when that happens.

### 4. Streaming and server-sent events

Without streaming, the server waits until the whole answer is written, then sends it at once. We measured a 51-token answer: **nothing to read for 2.89 s, then everything**. With **streaming**, the server sends each piece of text as soon as the model has written it. The first words appeared after **0.08 s**, the last after 2.86 s. The model did not write any faster. The person only started reading 2.8 seconds earlier, which is what Ines asked for.

The pieces travel as **server-sent events** (**SSE**): a simple text format on top of ordinary HTTP. The response stays open, and the server writes one line for each piece, `data: ` and then some JSON, followed by an empty line. With OpenAI's shape, each piece is a **chunk**: like a full answer, but with a `delta` (only the new text) in place of the whole message. The real stream from our server, shortened:

```
data: {"object": "chat.completion.chunk", "choices": [{"index": 0, "delta": {"role": "assistant"}, "finish_reason": null}]}

data: {"object": "chat.completion.chunk", "choices": [{"index": 0, "delta": {"content": "Hello"}, "finish_reason": null}]}

data: {"object": "chat.completion.chunk", "choices": [{"index": 0, "delta": {"content": ", "}, "finish_reason": null}]}

data: {"object": "chat.completion.chunk", "choices": [{"index": 0, "delta": {}, "finish_reason": "stop"}]}

data: [DONE]
```

The first chunk only says who speaks. Then one chunk per piece of text. The last chunk carries the `finish_reason`, and `data: [DONE]` says the stream is over. If the client asks for it (`"stream_options": {"include_usage": true}`), one more chunk before `[DONE]` carries the token counts.

**How the server streams.** Transformers' `generate()` (the function that writes the answer) only returns when the whole answer is finished. So it runs in a second **thread**: a second line of work inside the same program, running side by side with the first. `generate()` puts each new token into a **streamer**, a queue (a waiting line) between the two threads, and the first thread takes the pieces out and sends them on. The streamer also turns tokens back into text, and it holds a piece back while it may still be incomplete: a character that needs two tokens (an emoji, for example), or a symbol such as a comma that may be the start of something longer. That is why `, ` arrived as one piece, together with the space after it.

**Three things that streaming makes harder:**

- **Errors in the middle.** The status code (200) goes out with the first chunk. If the model fails after that, it is too late for a 500. The only way to tell the client is a chunk with an error in it, which the client must look for.
- **A client that goes away.** If the person closes the page, the server should stop the model at once, or the card keeps writing an answer nobody reads while others wait. Our server raises a flag that `generate()` checks after every token. We tested it: we cut a 600-token request off after 2 seconds, and the next request waited only 0.07 s for the card.
- **Things in between.** A **proxy** (a program that passes traffic on, for example a company's firewall) may collect the whole response before passing it on, and the stream arrives in one piece at the end. Streaming servers often switch that off with a header.

SSE goes one way only, from the server to the client, which fits an answer that is being written. **WebSockets** are the other common choice: a connection on which both sides can send at any time, useful for voice or live collaboration, but more work to run.

### 5. Where the time goes, from the request to the first word

Here is everything that happens to one request on our server, in order:

1. **The network.** The request travels from the client to port 8000. On the same computer this takes almost no time: the client measured 0.08 s to the first word, the server 0.07 s, so the trip both ways cost about 0.01 s.
2. **The check.** FastAPI reads the JSON and Pydantic checks it. A broken request ends here with 422.
3. **The queue.** The request waits until the model is free. Our server writes one answer at a time, so this wait is zero when nobody else is asking, and grows with every request in front (part 6).
4. **The prompt.** The messages are put into the model's chat format (the **chat template**) and the **tokenizer** turns the text into token numbers (29 tokens for our question).
5. **Prefill.** The model reads the whole prompt in one go, all tokens in parallel, and keeps notes about each of them in memory (the **KV cache**, from 'Tokens and generation'). At its end comes the first new token.
6. **The first piece goes out.** The streamer turns the token into text, the server wraps it into an SSE chunk, and it travels back to the client.

**TTFT** (time to first token) is the time from sending the request to the first piece of the answer: steps 1 to 6. With a short prompt and an empty queue it is small (0.08 s). It grows with the length of the prompt, because prefill has more to read, and above all with the queue.

After the first token comes **decode**: one token after another, each one a full trip through the model. The time between two tokens is **TPOT** (time per output token, also called **inter-token latency**). We measured 56 ms, which is 18.0 tokens per second. Together:

```
total time ≈ TTFT + (N − 1) × TPOT
```

How to read it: the whole answer takes the time to the first token, plus one TPOT for every token after the first. N is the number of tokens in the answer. Example with our numbers: a 500-token answer would take about 0.08 + 499 × 0.056 ≈ 28 seconds. Streaming does not shorten those 28 seconds, but the person reads from the first tenth of a second.

**Why 18 tokens per second and not more?** In 'Setup and first LLM call' we worked out the limit: to write each token, the card must read all 16 GB of weights once, and it reads about 900 GB per second, so at best 900 ÷ 16 ≈ 56 tokens per second for one request. Transformers' `generate()` is simple code, not an inference engine: it does extra work around every token, in Python and in many small steps on the card, so the card spends part of each step not reading memory. We get about a third of the limit.

**The first request after a start is slower.** On a freshly started server, a one-token request took 1.70 s; after that, a similar one took 0.09 s. The first request does one-time work: the card loads and prepares the small programs it runs (called **kernels**). This is called a **cold start**, and the usual cure is a **warm-up**: the server, or whoever starts it, sends one small request before real users arrive. The same effect explains the slower speed in 'Setup and first LLM call': its script timed the very first call. When we ran `scripts/hello_llm.py` again for this page, the same 51-token answer took 4.5 s there, against 2.9 s on the warm server.

### 6. Many users: the queue, throughput and percentiles

Our server writes one answer at a time. Two answers at once would fight over the same card and memory, and Transformers' `generate()` is not built for that. So the server has a **lock**: a key that only one request can hold at a time. A request that wants the model waits until the holder gives the key back. The waiting requests form a **queue**.

We sent ten short requests (30 tokens each) at the same moment. Seconds until each user saw the first word, from fastest to slowest:

```
0.1  2.0  3.9  5.7  7.6  9.8  11.7  13.6  15.4  17.3
```

Each answer took about 1.9 seconds, and each user waited for all the answers in front of them. The last one waited 17.3 seconds for the first word, for an answer that takes 1.9.

**Throughput** is how much work the server does per second for everyone together: here 300 tokens in 19.0 s = **15.7 tokens per second**. That is no more than one user alone gets (18). More users only make the queue longer. An inference engine fixes this with **batching**: it writes the answers of many users in the same steps, so that each read of the 16 GB of weights serves all of them, like a bus instead of a car. That is the job of vLLM later in the course.

**Latency** is the time one request waits. With many requests there are many latencies, and one number must sum them up. The average hides the people who wait longest, so servers report **percentiles**. The **p50** (50th percentile, also called the **median**) is the value that half of the requests stay under. The **p90** is the value that 90 out of 100 requests stay under, **p95** 95 out of 100, **p99** 99 out of 100. One way to compute it, the **nearest-rank method**:

```
p-th percentile = the value at place ⌈p/100 × n⌉ in the sorted list
```

How to read it: sort the n values from small to large, multiply n by p/100, round up (that is what ⌈ ⌉ means), and take the value at that place, counting from 1. Example with our ten waits: p50 is at place ⌈0.5 × 10⌉ = 5, so **7.6 s**; p90 is at place ⌈0.9 × 10⌉ = 9, so **15.4 s**. The average is 87.1 ÷ 10 = 8.7 s, which says nothing about the user who waited 17.3 s. A server is usually judged by its p95 or p99, the "tail", because those are the users who complain and leave. With only ten requests the p99 is the slowest one: a real measurement uses hundreds.

### 7. What this server is not, yet

This server is simple on purpose, and it is honest to say what it lacks:

- **One answer at a time.** The queue above. vLLM replaces this server in 'From our loop to an inference engine'.
- **No login and no limits.** Anyone who can reach the port can use the card. That is why it listens only on 127.0.0.1. The gateway adds logins, limits per team and a record of every call, in a later phase.
- **No thinking.** It always switches Qwen3's written reasoning off (`enable_thinking=False`), for short and fast answers. 'Thinking models and choosing a model' looks at what thinking costs and buys.
- **No retries on the client side.** When the server is busy or down, a caller should wait a limited time and try again politely. That is 'A client that survives errors'.

### Key terms

| Term | Meaning |
|---|---|
| **Server / client** | A program that runs all the time and answers requests / a program that sends them |
| **Model server** | A server that keeps a model loaded and answers requests to it; running it is called serving the model |
| **API** | Application programming interface: the agreed way in which one program asks another for something |
| **HTTP** | The rules for requests and responses on the web: a method, a path, headers, a body, a status code |
| **GET / POST** | The HTTP methods for "give me something" / "here is some data, work on it" |
| **Endpoint** | One address (path) of a server, such as /v1/chat/completions |
| **Status code** | The three-digit number in a response that says how it went: 200 OK, 404 not found, 422 invalid request, 500 server error |
| **Port** | A numbered door on a computer at which one server listens, such as 8000 |
| **Localhost (127.0.0.1)** | The address that means "this same computer" |
| **JSON** | A text format for data with names and values, such as {"role": "user"} |
| **FastAPI / uvicorn** | A Python library for writing web servers / the program that runs such a server and listens on its port |
| **OpenAI-compatible API** | An API with the same requests and responses as OpenAI's, so programs written for OpenAI work with it |
| **Chat completion** | The request in which a conversation goes in and the next message comes out |
| **finish_reason** | Why an answer ended: stop (the model finished) or length (it hit max_tokens) |
| **Streaming** | Sending the answer in pieces while it is still being written |
| **Server-sent events (SSE)** | A text format for a stream: each piece is a line "data: ..." followed by an empty line |
| **Chunk / delta** | One piece of a streamed answer / the new text inside it |
| **Thread** | A second line of work inside the same program, running side by side with the first |
| **TTFT** | Time to first token: from sending the request to the first piece of the answer |
| **TPOT** | Time per output token: the time between two tokens of an answer, also called inter-token latency |
| **Throughput** | How much work a server does per second for all users together, for example tokens per second |
| **Latency** | How long one request waits for its answer |
| **Percentile (p50, p90, p99)** | The value that 50, 90 or 99 out of 100 requests stay under |
| **Queue / lock** | Requests waiting for their turn / the key that lets only one request use the model at a time |
| **Cold start / warm-up** | The first request after a start, which is slower because of one-time work / a small request sent first to do that work |

### Common mistakes

- Loading the model inside the request function, so every request pays the 16 seconds of loading.
- Measuring only the average latency. The average hides the users in the tail; report p50 together with p95 or p99.
- Timing the first request after a start and taking it as the speed of the server (the cold start).
- Thinking that streaming makes the answer faster. It makes the first words come sooner; the last word comes at the same time.
- Measuring TTFT at the first chunk of the stream. Our first chunk only says who speaks and has no text; TTFT is the first chunk with text.
- Letting a model server listen on every network address (`--host 0.0.0.0`) before it has a login.
- Forgetting the client that goes away: without a stop, the card keeps writing for nobody while the queue grows.

### Read more

- FastAPI docs, [*First steps*](https://fastapi.tiangolo.com/tutorial/first-steps/) and [*Server-sent events*](https://fastapi.tiangolo.com/tutorial/server-sent-events/).
- OpenAI API reference, [*Chat completions*](https://platform.openai.com/docs/api-reference/chat): every field of the request and the response, and the streaming format.
- MDN Web Docs, [*Using server-sent events*](https://developer.mozilla.org/en-US/docs/Web/API/Server-sent_events/Using_server-sent_events).
- Hugging Face Transformers docs, [*`TextIteratorStreamer`*](https://huggingface.co/docs/transformers/internal/generation_utils#transformers.TextIteratorStreamer): the streamer, with an example of the second thread.

## Practice

You need **two terminals** (text windows where you type commands): one for the server, which keeps running, and one for the clients. Open a second terminal now (in Cursor or VS Code: the **+** button of the terminal panel). In both, go to the project folder: `cd ~/orbit`.

### 1. Install the new packages (1 min)

This iteration needs three new **packages** (ready-made code written by other people):

- **FastAPI**: a library for writing web servers in Python.
- **uvicorn**: the program that runs a FastAPI server and listens on its port.
- **httpx**: a library for sending HTTP requests from Python.

They were added to the project's list of packages, [`pyproject.toml`](../../pyproject.toml), with the command `uv add fastapi uvicorn httpx`. (**uv** is the tool that installs Python packages, from iteration 000; `uv add` writes a package into that list and into the lock file `uv.lock`.) Install them:

```bash
uv sync
```

### 2. Start the server (2 min)

In the first terminal:

```bash
CUDA_VISIBLE_DEVICES=0 uv run uvicorn orbit.serving.llm_server:app --port 8000
```

- `CUDA_VISIBLE_DEVICES=0`: the server may only use GPU number 0.
- `uv run uvicorn`: start uvicorn inside the project's environment.
- `orbit.serving.llm_server:app`: in the file `src/orbit/serving/llm_server.py`, take the object called `app`. That is our FastAPI server.
- `--port 8000`: listen at door number 8000. uvicorn listens on 127.0.0.1 (this computer only) unless told otherwise.

After about 20 seconds you will see (above these lines there may be progress bars and a warning about the "HF Hub", the website that hosts models: Transformers fetches a few small ready-made GPU programs from there; it is harmless):

```
INFO:     Model loaded in 16.0 s, GPU memory 15.3 GiB
INFO:     Application startup complete.
INFO:     Uvicorn running on http://127.0.0.1:8000 (Press CTRL+C to quit)
```

The server now waits. It holds 15.3 GiB of the card's memory the whole time, whether anyone asks or not (`nvidia-smi`, the tool that shows the cards, reported 16,042 MiB on GPU 1 when we ran it there: the weights plus PyTorch's own working memory). Leave this terminal alone: every request will add a line here.

Open [`src/orbit/serving/llm_server.py`](../../src/orbit/serving/llm_server.py) and read the text at the top: it lists the three **endpoints** (addresses) of the server and the words the code uses.

### 3. Call it from the terminal (2 min)

In the second terminal. **curl** is a program that sends an HTTP request from the terminal and prints the response.

```bash
curl http://127.0.0.1:8000/health
```

`{"status":"ok"}`: the server is alive. Now a chat completion (`-H` adds a header, `-d` gives the body, which makes it a POST):

```bash
curl http://127.0.0.1:8000/v1/chat/completions -H "Content-Type: application/json" \
  -d '{"messages": [{"role": "user", "content": "Say hello to Orbit in five words."}], "temperature": 0}'
```

You get one JSON response, after a moment, with the answer in `choices[0].message.content` and the token counts in `usage`. Now the same with streaming (`-N` tells curl to print each piece as it arrives, instead of collecting them):

```bash
curl -N http://127.0.0.1:8000/v1/chat/completions -H "Content-Type: application/json" \
  -d '{"messages": [{"role": "user", "content": "Say hello to Orbit in five words."}], "temperature": 0, "stream": true}'
```

You see the server-sent events from the theory, one `data:` line per piece, ending with `data: [DONE]`. Last, a broken request, with no messages and a word where a number belongs:

```bash
curl -i http://127.0.0.1:8000/v1/chat/completions -H "Content-Type: application/json" \
  -d '{"messages": [], "max_tokens": "many"}'
```

`-i` prints the status line too: `HTTP/1.1 422 Unprocessable Entity`, and a body that names both problems. FastAPI refused the request before our code or the model saw it.

### 4. Call it from Python and measure (4 min)

```bash
uv run python scripts/call_server.py
```

Read [`scripts/call_server.py`](../../scripts/call_server.py) while it runs (about 30 seconds). It sends a warm-up request, asks the question from iteration 000 without and with streaming, and then plays ten users who ask at the same moment. What we saw:

```
Health: {'status': 'ok'}
Warm-up request: 1.70 s

--- Without streaming ---
A data warehouse is structured for efficient querying and analysis of structured data, ...
Nothing to read for 2.89 s, then all 51 tokens at once (17.7 tokens/s)

--- With streaming ---
A data warehouse is structured for efficient querying and analysis of structured data, ...
First text after 0.08 s (TTFT), whole answer after 2.86 s, 51 tokens
Time per token after the first (TPOT): 56 ms = 18.0 tokens/s

--- 10 users at the same moment ---
Seconds to the first word, for each user: 0.1 2.0 3.9 5.7 7.6 9.8 11.7 13.6 15.4 17.3
TTFT p50 7.57 s, p90 15.42 s, max 17.31 s
Throughput: 300 tokens in 19.0 s = 15.7 tokens/s for all users together
```

Notice:

- **Streaming does not make the answer faster.** The whole answer came after 2.86 s with streaming and 2.89 s without. But with streaming the first words came after 0.08 s (**TTFT**, time to first token) instead of 2.89 s.
- **TPOT** (time per output token) is 56 ms: the card writes about 18 tokens per second, a third of the limit of 56 that we worked out in iteration 000.
- **The ten users wait in a line.** Each answer takes about 1.9 s, and the server writes one at a time, so the tenth user waits 17.3 s for the first word. The **p90** (the wait that 9 users out of 10 stay under) is 15.4 s, much worse than the **p50** (half stay under it) of 7.6 s.
- **Throughput** (tokens per second for everyone together) stays at about 16, no better than one user alone. More users only make the line longer.
- Run the script a second time: the warm-up now takes about 0.1 s, because the one-time work is done.

Now look at the server's terminal. Each request left a line like this one:

```
INFO:     chatcmpl-5cf6a572b808: 29 prompt tokens, 51 answer tokens (stop), waited 0.00 s, first text after 0.07 s, total 2.85 s, 17.9 tokens/s
```

For the ten users, the `waited` column grows: 0.00, 1.68, 3.43 seconds and so on. That is the queue, seen from the server.

### 5. Read the heart of the server, and stop it (1 min)

In `llm_server.py`, read two functions:

- `LocalModel.write()` (called by `LocalModel.stream()`): the **lock** (only one answer at a time), the **thread** in which `generate()` writes, and the **streamer** through which the pieces come out.
- `stream_events()`: how each piece becomes a `data:` line, and the `finally` part that stops the model when the client goes away.

Then go to the server's terminal and press **Ctrl+C**. The server stops and gives the card's memory back. A server that you forget keeps 15 GiB of GPU 0 busy.

### What you built

- Orbit's first model server, [`src/orbit/serving/llm_server.py`](../../src/orbit/serving/llm_server.py): Qwen3-8B behind an OpenAI-compatible API, with and without streaming, that refuses broken requests and stops writing when the client goes away
- Tests for it that need no graphics card, in [`tests/test_llm_server.py`](../../tests/test_llm_server.py): they put a fake model into the server (`uv run pytest tests/test_llm_server.py`)
- A script that calls the server and measures time to first token, time per token, percentiles and throughput

**For the assistant:** from now on, every part of Orbit that needs the language model calls this API. The next iterations build on it: a chat that remembers the conversation, answers in an exact shape, and a client that survives errors.

## Quiz after

These questions are about what you built and measured. Write your answer on the **Your answer** line under each question. Answer all 10 first, and only then check them in [Answers: quiz after](#answers-quiz-after) at the end of this page.

Reminder: the **server** is the program that keeps the model loaded and answers requests; **streaming** means sending the answer in pieces while it is being written; **TTFT** (time to first token) is the time until the first piece arrives.

**1.** Without streaming we waited 2.89 s and then got all 51 tokens at once. With streaming the first text came after 0.08 s and the last after 2.86 s. What did streaming change?

- A. It made the model write about 35 times faster
- B. It made the answer shorter
- C. The whole answer took about as long, but the first words appeared after 0.08 s instead of 2.89 s
- D. Nothing that a person would notice

**Your answer:**

**2.** Ten users asked at the same moment. They saw their first word after 0.1, 2.0, 3.9 ... 17.3 seconds. Why so different?

- A. The network got slower with every request
- B. Each of the ten questions was longer than the one before
- C. The graphics card slowed down as it got warm
- D. The server writes one answer at a time, so each request waits in line for all the ones before it

**Your answer:**

**3.** The ten users together got 15.7 tokens per second (the throughput), no more than one user alone gets (about 18). What would raise the throughput the most?

- A. A faster network connection
- B. Turning streaming on for every user
- C. An inference engine that writes the answers of many users in the same steps (batching), so that each read of the weights serves all of them
- D. A higher max_tokens

**Your answer:**

**4.** For the ten users, the time to the first word had a p50 of 7.57 s, a p90 of 15.42 s and an average of 8.7 s. What does the p90 tell you?

- A. 9 users out of 10 saw their first word within 15.42 s; one in ten waited longer
- B. 90% of each answer had arrived after 15.42 s
- C. The average of the nine fastest users
- D. The first 90 tokens took 15.42 s

**Your answer:**

**5.** A request with `"messages": []` and `"max_tokens": "many"` got the answer 422. Who refused it?

- A. The model, because it cannot answer an empty conversation
- B. The graphics card, because it was busy
- C. curl, before sending it
- D. FastAPI, which checked the body against the description of a valid request and refused it before our code or the model ran

**Your answer:**

**6.** In `LocalModel.write()`, `generate()` (the function that writes the answer) runs in a second thread (a second line of work inside the same program). Why?

- A. To use two graphics cards
- B. `generate()` only returns when the whole answer is finished; in its own thread it can keep writing while the first thread passes on each piece that comes out of the streamer
- C. Python needs a new thread for every call to the graphics card
- D. To write two answers at the same time

**Your answer:**

**7.** On a freshly started server, the warm-up request (one token) took 1.70 s. On the second run of the script it took about 0.1 s. Why?

- A. The first request after a start does one-time work: the card loads and prepares the small programs it runs (kernels)
- B. The model was still being loaded from the disk
- C. The first answer was much longer
- D. The second time, the answer came from a saved copy

**Your answer:**

**8.** In the streamed answer, the comma arrived together with the space after it, as one piece `", "`, and not on its own. Why does the streamer sometimes hold text back?

- A. To use less of the network
- B. A piece may still be incomplete: a symbol may be the start of something longer, and some characters need two tokens, so it waits for the next token to be sure
- C. A comma is a special token
- D. It is random

**Your answer:**

**9.** The server listens on `127.0.0.1:8000`. What does that mean?

- A. Anyone on the internet can call it
- B. Only programs on this same computer can reach it (127.0.0.1 means "this computer"), at door number 8000 (the port)
- C. It uses GPU 0 and 8000 MB of memory
- D. It can serve 8000 users at a time

**Your answer:**

**10.** The time per output token (TPOT) was 56 ms, about 18 tokens per second, but in iteration 000 we worked out a limit of about 56 tokens per second for this card. Why are we so far below it?

- A. Transformers' `generate()` is simple code, not an inference engine: it does extra work around every token, so the card does not spend all its time reading memory
- B. Streaming slows the model down
- C. HTTP limits the speed to 18 tokens per second
- D. The V100 has only 16 GB of memory

**Your answer:**

**Done?** Check yourself in [Answers: quiz after](#answers-quiz-after).

## Interview questions

After this iteration you can answer these. Pick two, say your answer out loud in under 2 minutes, then compare with the [model answers](#answers-interview-questions) at the end of this page.

A few words appear in almost every question:

- **LLM** (large language model): a program that learned from a huge amount of text to guess the next piece of text. Qwen3-8B, the model we run, is one.
- **Token:** a small piece of text that the model reads and writes. The model writes its answer one token at a time.
- **Server:** a program that runs all the time and answers requests from other programs. A **model server** keeps a model loaded and answers requests to it.

### AI engineering

**1. What happens between a request arriving at the server and the first word of the answer coming back?**

*Name every step, in order, and say which ones take time and when.*

**2. What are TTFT, TPOT and throughput, and why do we report percentiles and not the average?**

*TTFT = time to first token, TPOT = time per output token, throughput = work done per second for all users together. A percentile such as p95 is the value that 95 out of 100 requests stay under.*

**3. How would you implement streaming responses for an LLM API? What can go wrong?**

*Streaming = sending the answer in pieces while it is being written.*

**4. Why do teams make their model servers OpenAI-compatible?**

*OpenAI-compatible = the requests and responses have the same shape as those of OpenAI's API.*

### Platform

**5. Your model server answers one request at a time. Ten users arrive together. What do they see, and how do you fix it?**

*Think about the line of waiting requests (the queue), and what the server could do with the card instead.*

### From the question banks

The folder [questions/](../../questions/) holds three lists of interview questions, with an estimate of how often each one is asked: **AI** (AI engineering), **DE** (data engineering) and **ML** (machine learning engineering). The number is the question's number in its list. This iteration prepares you for the questions below. Ask yourself each one. The last column says where on this page the answer is.

| Bank | Question | Where the answer is |
|---|---|---|
| AI 217 · ML 305 | What are TTFT, TPOT and throughput, and why look at percentiles? | [Interview question 2](#answers-interview-questions), [Theory, part 5](#5-where-the-time-goes-from-the-request-to-the-first-word) and [part 6](#6-many-users-the-queue-throughput-and-percentiles) |
| AI 218 · ML 313 | How do you implement streaming responses? | [Interview question 3](#answers-interview-questions), [Theory, part 4](#4-streaming-and-server-sent-events) and [Practice, step 3](#3-call-it-from-the-terminal-2-min) |

## Finish

1. Add a row for this iteration to the [progress table](../README.md#progress), with your two quiz scores and the date, for example:

```
| 002 | [Serve the model as an API](phase-00-llm-basics/002-serve-the-model-as-an-api.md) | Build | 6/10 | 9/10 | 2026-12-21 |
```

2. Add what you measured to the [scoreboard](../../docs/scoreboard.md), with your own numbers from step 4 of the practice. A row there always says what it was compared with; here, streaming against the same server without streaming:

```
| 1 | 002 · Serve the model as an API | Seconds until the first words of a 51-token answer appear (Qwen3-8B, one V100, Transformers) | 0.08 s with streaming | 2.89 s without streaming | `uv run python scripts/call_server.py`, with the server running |
```

3. Update the counts in the README (how many iterations you have finished, how ready you are for each interview, how far the next milestone is):

```bash
uv run python scripts/build_roadmap.py
```

4. Save a snapshot of your work in git (the project's history) and upload it:

```bash
git add -A
git commit -m "Iteration 002: serve the model as an API"
git push
```

## Answers

Open each part only after you have answered its questions.

### Answers: quiz before

**1. D.** Taught in 'Setup and first LLM call': memory for the weights = number of parameters × bytes per parameter. Qwen3-8B has 8.2 billion parameters, and fp16 stores each in 2 bytes: 8.2 billion × 2 = 16.4 billion bytes = 16.4 GB. PyTorch counts in GiB, which are a little bigger: 16.4 ÷ 1.074 = 15.3 GiB. Same amount, different unit, like miles and kilometers. Our model server keeps exactly these 15.3 GiB on the card the whole time it runs.
*Why not the others:* A: PyTorch takes what the model needs, not half of the card; the 32 GB is the card's size. B: 4 bytes per parameter would be about 33 GB (30.5 GiB), twice what we saw. C: the KV cache of 29 tokens is tiny next to the weights; it only becomes big with long conversations and many users.

**2. B.** Taught in 'Setup and first LLM call': for every token, the card reads all the weights once. It reads 900 GB per second and the weights are 16 GB, so it can do that 900 ÷ 16 ≈ 56 times per second: at best about 56 tokens per second for one request, however fast it calculates. Like a librarian who walks through the whole library for every word they write: walking speed decides writing speed.
*Why not the others:* A: about 9 is what `hello_llm.py` measured with the simple `generate()` function, not the best possible. C: 900 is the bandwidth in GB per second, not tokens. D: 14,400 is 900 × 16; the bandwidth must be divided by the size of the weights, not multiplied by it.

**3. A.** Taught in 'Setup and first LLM call': the very first run is slow for reasons that have nothing to do with normal speed. The small GPU programs (kernels) are loaded, memory is reserved, and the best method for this size is chosen. So the script runs once without timing (the warm-up), then measures. Like the first time you open an app on your phone. A model server has the same first-time cost on its first request.
*Why not the others:* B: a graphics card does not need to warm up physically. C: the script never checks the result. D: `check_gpu.py` loads no model at all; it only multiplies random tables of numbers.

**4. D.** Taught in 'Setup and first LLM call': for every token, the card reads all 16 GB of weights. Batching uses that one read for many requests at once: like a bus instead of a car, the trip takes as long, but many people travel. The total tokens per second for everyone goes up a lot, but each single answer is not faster. Inference engines (programs built only to run models fast, such as vLLM) do this.
*Why not the others:* A: that is quantization, a different way to go faster. B: that is tensor parallelism, used when a model does not fit on one card. C: keeping old answers is a cache of answers, not batching; 'Setup and first LLM call' did not use it.

**5. D.** Taught in 'Setup and first LLM call': `pyproject.toml` (the project's settings file) lists the packages with allowed ranges, such as `torch>=2.6`. The lock file `uv.lock` records the exact version chosen for each one, and `uv sync` installs exactly those versions into `.venv`. So everyone who runs it gets the same setup, like a recipe that says "Brand X flour, 500 g" instead of "some flour". `uv add` writes a new package into both files first.
*Why not the others:* A: saving and uploading is `git commit` and `git push`. B: the point of the lock file is the opposite: the same versions every time, not the newest ones. C: that is what `scripts/check_gpu.py` does.

**6. B.** Taught in 'Tokens and generation': prefill reads all the prompt tokens in one go, in parallel, so it is fast, and keeps notes about them (the KV cache). Decode then writes the answer one token after another, because every new token depends on the ones before it. This is why a long answer takes longer than a short one: each token is one more trip through the model.
*Why not the others:* A: it is the other way round. C: prefill handles the whole prompt at once; only decode goes one token at a time. D: prefill happens every time the model answers, not only in training.

**7. C.** Taught in 'Tokens and generation': TTFT is how long until the first word appears, and it is mostly the prefill. The model cannot write its first token before it has read the whole prompt. After that, the speed of the rest of the answer is the decode, measured in tokens per second. So a person waits through the prefill, then watches the decode.
*Why not the others:* A: the decode decides the tokens per second, the speed after the first token. B: the model is loaded once, before the first question, not again for each answer. D: turning tokens back into text is a quick lookup on the CPU (the computer's main processor).

**8. B.** Taught in 'Tokens and generation': greedy decoding has no dice roll. At every step it takes the token with the highest score. The same text always gives the same scores, so the same token wins every time, and the whole answer comes out the same. In our run, greedy gave the same text all three times. (A small caveat from the same page: on a busy server, tiny rounding differences can very rarely flip the top token.)
*Why not the others:* A: that is sampling, which greedy turns off. C: that is top-p, a filter used with sampling. D: every way of picking writes one token at a time; that is how generation works (autoregressive).

**9. A.** Taught in 'Tokens and generation': the model learned to write `<|im_end|>` when its answer is finished, the way you stop talking at the end of your sentence, and the program stops when it sees it. If the answer gets too long first, the limit `max_new_tokens` (the longest answer allowed) stops it, and the answer is cut off.
*Why not the others:* B: there is no time limit in `generate()`; a slow card only takes longer. C: the length of the prompt does not set the length of the answer. D: a full stop is an ordinary token; an answer can have many sentences.

**10. C.** Taught in 'Tokens and generation': there are three roles. `system` holds the background instructions from the app's developer ("You are a SQL expert"), sent first; `user` is the person; `assistant` is the model. The chat template writes all of them into one text with special tokens, and the model learned to follow the system message.
*Why not the others:* A: the model's answers have the role `assistant`. B: the person's messages have the role `user`. D: "system" here means the app's instructions to the model, nothing from Linux or Windows.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress).

Now go back up and read the [theory](#theory).

### Answers: quiz after

**1. C.** The model wrote the 51 tokens in about the same time both ways (2.86 s and 2.89 s). Streaming only changes *when the person sees the text*: from the first piece on, after 0.08 s, instead of everything at the end. That is why every chat app streams: a three-second blank screen feels broken, three seconds of text appearing feels fast.
*Why not the others:* A: 0.08 s is when the first piece came, not the whole answer; the model writes at the same speed. B: both answers were the same 51 tokens, word for word, because we used temperature 0. D: 2.8 seconds less of a blank screen is very noticeable.

**2. D.** The server has a lock: only one request at a time may use the model. The ten requests arrived together, one got the lock, and the other nine waited in a queue. Each answer took about 1.9 s, so the second user waited 2.0 s for the first word, the third 3.9 s, and the tenth 17.3 s. The server's own log showed the same thing in its `waited` column.
*Why not the others:* A: all requests ran on the same computer; the network part was about 0.01 s. B: all ten sent the same short question. C: the card's speed per token stayed the same (about 16 to 18 tokens per second for each answer, in the server's log).

**3. C.** For every token, the card must read all 16 GB of weights once. If it writes one token for each of ten users in the same step, that one read serves ten users, and the throughput can grow almost ten times, while each user's speed stays about the same. That is batching, and it is the main job of an inference engine such as vLLM, which replaces our server later.
*Why not the others:* A: the network was not the limit; the card was. B: streaming changes when each user sees the text, not how much the card writes per second. D: longer answers make each user hold the lock longer; the total speed stays the same.

**4. A.** The p90 is the value that 90 out of 100 requests stay under. With our ten waits sorted (0.1, 2.0, 3.9, 5.7, 7.6, 9.8, 11.7, 13.6, 15.4, 17.3), the nearest-rank method takes place ⌈0.9 × 10⌉ = 9, which is 15.4 s. So 9 users out of 10 waited 15.4 s or less, and the tenth waited longer. The average of 8.7 s sounds much better, which is exactly why servers are judged by percentiles.
*Why not the others:* B: the percentile is taken over the users, not over the parts of one answer. C: the p90 is one value from the sorted list, not an average of several. D: it has nothing to do with the number of tokens; each answer here had 30.

**5. D.** FastAPI reads the body into the class `ChatRequest`, which says that `messages` must have at least one message and `max_tokens` must be a whole number. Pydantic (the library that does the checking) found both problems and FastAPI answered 422 at once. Our function never ran and the card did no work, which is how a server should treat a broken request: refuse it cheaply, and say why.
*Why not the others:* A: the model never saw the request. B: the card was free, and a busy server makes requests wait, it does not refuse them with 422. C: curl sends whatever you give it; the answer came from the server.

**6. B.** `generate()` writes the whole answer and only then returns. If we called it directly, we could not send anything until it was finished, which is the 2.89 s blank screen. So it runs in a second thread and puts each new piece into the streamer, a queue between the two threads. The first thread takes the pieces out as they come and sends them to the client. Both threads run side by side.
*Why not the others:* A: both threads use the same single card (GPU 0). C: Python can call the card from any thread, including the main one; the second thread is there for streaming. D: the lock makes sure only one answer is written at a time.

**7. A.** The first request after a start pays one-time costs: the card loads and prepares the small programs it runs (kernels), and memory is set up for the first time. After that, they are ready. This is called a cold start, and the cure is a warm-up request before real users arrive, which is why our script sends one first. It also explains why iteration 000 measured a lower speed: its script timed the very first call.
*Why not the others:* B: the model was fully loaded before the server said "Application startup complete". C: the warm-up asks for one token both times. D: our server keeps no saved answers; it writes every answer again.

**8. B.** The streamer turns tokens into text, and it must not send something it may have to take back. A symbol like a comma may be the start of something longer, and some characters (an emoji, many Chinese characters) are split over two tokens, so half of them is not yet a readable character. The streamer sends letters and digits at once, and holds such pieces until the next token makes them clear. So `,` waited for the space after it, and went out as `", "`.
*Why not the others:* A: saving network is not the reason; each piece is a tiny line anyway. C: a comma is ordinary text; special tokens are markers like `<|im_end|>`, which are left out. D: the rule is fixed and the same every time.

**9. B.** 127.0.0.1 (localhost) is the address that always means "this computer". A server that listens there can only be reached by programs running on the same machine. 8000 is the port, the numbered door at which this server listens; another server could use 8001 on the same computer. Because our server has no login yet, listening only on localhost keeps others away from the card.
*Why not the others:* A: for that it would have to listen on the computer's network addresses (for example with `--host 0.0.0.0`), and the network would have to let people in. C: the GPU is chosen by `CUDA_VISIBLE_DEVICES`, and the port has nothing to do with memory. D: the port number says nothing about users; our server serves one request at a time.

**10. A.** The limit of 56 tokens per second assumes that the card does nothing but read its weights, at full speed, for every token. Transformers' `generate()` is general and simple: around each token it runs Python code and many small steps on the card, and the card waits during some of them. An inference engine does that work much more efficiently, and gets much closer to the limit, and it batches many users on top.
*Why not the others:* B: without streaming the speed was the same (17.7 tokens per second against 18.0). C: HTTP carries a few hundred bytes per piece, which is nothing for a connection inside one computer. D: the V100 has 32 GB; 16 GB is the size of the weights.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress) next to your quiz-before score.

Next: the [interview questions](#interview-questions).

### Answers: interview questions

Read these only after you have answered out loud. The words in **bold** are the proper technical terms: use them in a real interview. The plain explanation next to each one is for you, so you understand what you are saying.

#### 1. What happens between a request arriving at the server and the first word of the answer coming back?

1. **Network and HTTP.** The request arrives at the server's **port** (the numbered door it listens at). The web server (uvicorn for us) reads the **HTTP** request: method, path, headers, body.
2. **Validation.** The body is parsed from **JSON** (a text format for data) and checked against the expected shape. A broken request is refused here with **422**, and costs nothing else. In a real system, the **gateway** (one door in front of all models) also checks the login and the limits here.
3. **Queueing.** The request waits for the model. In our simple server only one answer is written at a time, so it waits for the requests in front. In an **inference engine** such as vLLM, a **scheduler** (the part that decides what runs next) adds it to the running **batch** (the group of requests written together) as soon as there is room in memory.
4. **Prompt building and tokenization.** The messages go into the model's **chat template** (its exact chat format) and the **tokenizer** turns the text into token IDs (29 tokens for our question).
5. **Prefill.** One pass of the model over the whole prompt, all tokens in parallel. It fills the **KV cache** (the notes the model keeps about every token, so it never re-reads them) and gives the scores for the first new token, which is then **sampled** (picked, by the temperature and top-p settings).
6. **Detokenize and send.** The first token becomes text (a **streamer** may hold it back until it is a complete character or word), is wrapped into a **server-sent event** (a `data: ...` line) and travels back.

**What takes time:** the **queue** under load (on our server, 17 seconds for the tenth of ten users), and the **prefill** for long prompts, which grows with the prompt length. On an empty server with a short prompt we measured 0.07 s inside the server and 0.08 s at the client. The sum of all six steps is the **TTFT** (time to first token). Ways to cut it: batching instead of a queue, a shorter prompt, and **prefix caching** (keeping the KV cache of a prompt start that many requests share, so its prefill is done once).

#### 2. What are TTFT, TPOT and throughput, and why do we report percentiles and not the average?

- **TTFT** (time to first token): from sending the request to the first piece of the answer. It is what the user feels as "it responds". Mostly queueing plus prefill. Ours: 0.08 s with an empty queue.
- **TPOT** (time per output token, also called **inter-token latency**): the time between two tokens after the first. It sets the reading speed of the stream. Ours: 56 ms, which is 18 tokens per second, faster than people read (about 250 words a minute, roughly 5 tokens a second).
- **End-to-end latency**: the whole request, about TTFT + (N − 1) × TPOT, where N is the number of tokens in the answer. For 500 tokens on our server: 0.08 + 499 × 0.056 ≈ 28 s.
- **Throughput**: total output tokens per second for all users together (or requests per second). Ours: 15.7 tokens per second with ten users, no better than one user, because the server has no batching.

The trade-off: **batching** raises throughput a lot, but each user's TPOT gets a little worse, because every step does more work. A chat product cares about TTFT and TPOT; an overnight job over a million documents cares about throughput and cost.

**Percentiles:** latencies have a long tail (a few requests wait much longer than most), and the **average** hides it. Report **p50** (the **median**, the value half of the requests stay under) together with **p95** or **p99** (95 or 99 out of 100 stay under it). Our ten users: average 8.7 s, p50 7.6 s, p90 15.4 s, slowest 17.3 s. A **service-level objective** (SLO, a promise about speed) is written with percentiles, for example "TTFT p95 under 1 second".

#### 3. How would you implement streaming responses for an LLM API? What can go wrong?

**How:**

- The model writes into a **queue** (the streamer), token by token. Generation runs in its own thread or task, so the server can pass pieces on while it writes.
- The server answers with an HTTP response that stays open, of type `text/event-stream`, and writes **server-sent events**: `data: {chunk}` plus an empty line for each piece. In the OpenAI shape, the first chunk carries the role, then one chunk per piece with a `delta` (the new text only), then a chunk with the `finish_reason`, optionally one with the token counts (`usage`), and `data: [DONE]`.
- **Detokenize carefully:** never send half a character. A character can be split over two tokens, so the streamer holds such pieces back until they are complete.
- The client reads line by line and shows each piece at once. Measure TTFT at the first chunk that has text.

**What can go wrong:**

- **Errors after the start.** The status code 200 went out with the first chunk, so a later failure must be sent as an error event, and the client must check for it.
- **The client goes away.** Stop generating at once, or the card works for nobody while others wait. We raise a flag that `generate()` checks after every token; in our test, the next request waited only 0.07 s.
- **Proxies and load balancers** (programs that pass traffic on, or spread it over servers) may buffer the whole response, or cut a connection that stays quiet too long. Turn buffering off (for example the header `X-Accel-Buffering: no` for nginx) and send small keep-alive messages during long pauses.
- **Structured output.** A half-written JSON cannot be checked until it is complete, so a stream of JSON needs a parser that accepts partial input, or is checked at the end.
- **Logging and billing** must count the tokens of streamed answers too, which is what the usage chunk is for.

SSE is one-way (server to client) over plain HTTP, which fits chat. **WebSockets** are two-way, for voice or live collaboration, at the cost of more complex servers.

#### 4. Why do teams make their model servers OpenAI-compatible?

- **One shape, many tools.** OpenAI's chat completion API became the common language: SDKs (ready-made client libraries) in every programming language, agent frameworks, evaluation tools and gateways all speak it. A compatible server works with all of them on day one. We checked: OpenAI's own Python library worked with our server after changing only `base_url` (the address).
- **The model becomes a setting.** Moving between a self-hosted model (vLLM, llama.cpp, our own server), a paid service, or a **gateway** (one door in front of all models, such as LiteLLM) changes an address and a model name, not code. This makes **fallbacks** (a second model when the first fails) and A/B tests (comparing two models on real traffic) cheap.
- **No lock-in** (being stuck with one vendor): you can leave a provider without rewriting the callers.

**The limits:** compatibility is usually partial. Servers differ in the details: which fields they support (tools, JSON mode, `logprobs`), how they count tokens, and their error messages. Test the features you use against each server, and keep a thin client of your own in between, so that a difference is fixed in one place.

#### 5. Your model server answers one request at a time. Ten users arrive together. What do they see, and how do you fix it?

**What they see:** a **queue**. On our server each short answer took about 1.9 s, so the first user saw the first word after 0.1 s and the tenth after 17.3 s (p50 7.6 s, p90 15.4 s). The throughput stayed at about 16 tokens per second, the same as for one user. The card is the bottleneck, but it is badly used: for every token it reads 16 GB of weights to serve a single user.

**How to fix it, in order of impact:**

1. **Continuous batching in an inference engine** (vLLM, SGLang, TGI): write the tokens of many requests in the same step, so that each read of the weights serves all of them. A new request joins the running batch at the next step, instead of waiting for whole answers to finish. Throughput grows many times over on the same card; each user's TPOT gets a little worse.
2. **Better use of memory:** **PagedAttention** (vLLM's way of storing the KV cache in small blocks, so that more requests fit), and **prefix caching** for prompt starts that many requests share.
3. **Protect the users who wait:** limit the queue length, answer **429** ("too many requests, try again later") or **503** ("not available right now") when it is full, set a time limit on each request and a `max_tokens` cap, so that one long answer cannot block everyone.
4. **Scale out:** more copies of the model on more cards, behind a **load balancer** (a program that spreads requests over the copies). Choose the number of copies from the p95 TTFT that you promise, not from the average.
5. **Measure it:** track queue length, TTFT p50 and p95, TPOT and throughput on a dashboard, and add copies when the p95 rises.

---

<!-- nav:start (written by scripts/build_roadmap.py, do not edit by hand) -->
**Previous:** [001 · Tokens and generation](001-tokens-and-generation.md) · **Next:** [003 · Messages, roles and the context window](003-messages-roles-and-the-context-window.md) · [Phase 00: Talk to a model](README.md) · [Roadmap](../../ROADMAP.md)

**Next milestone:** *Your first model predicts which orders will arrive late.* (The first model, end to end, in 20 iterations)
<!-- nav:end -->
