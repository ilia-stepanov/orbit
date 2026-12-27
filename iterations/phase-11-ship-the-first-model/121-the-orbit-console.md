# 121 · The Orbit console

`Platform` · `Build` · [Phase 11: Ship the first model](README.md) · 30 minutes

**Goal:** give Orbit one web page where its employees can use everything built so far: the console. It has three tabs. **Handbook** asks the handbook assistant and shows the answer with the pieces of the handbook it came from. **Data** asks the data assistant a question about the shop's numbers and shows the trusted answer of 'Numbers you can trust: tables and charts': the table, the query, where the numbers come from, the checks, a chart, or a question back. **Late deliveries** lets the late-delivery model judge an order, with the stamp of the model version in every answer. The page is three small files (HTML, JavaScript and CSS) served by one FastAPI program, so nothing new is installed: no Node.js, no build step, nothing downloaded from the internet. Then measure each tab (handbook 1.83 s per answer, data 11.29 s, late deliveries 11.68 ms, medians of 3 runs), show that one slow tab does not block the others, stop the language model's server on purpose, and see what the page says.

**You will learn:** what an internal tool is, what one for a data and machine learning team should show and why it is worth building early; what a web page is made of (HTML for the content, CSS for the look, JavaScript for the behavior) and how a browser gets it; what the front end and the back end are, and why the browser never talks to the model or the database itself; how one FastAPI program serves the page and answers its tabs, and how it reuses the product's code without a second copy (it mounts the prediction service as it is); how to keep a page honest about slow parts (a waiting state with a clock, the error in the page with its reason) and why the slow endpoints are plain `def`; why each part starts on its own, so one broken part does not take the others down; what each tab shows so that a person can check it; why the page writes the model's words with `textContent` and never `innerHTML`; and what was checked without a browser, and what was not.

**Words you need first:**

- **Terminal, uv:** the terminal is the text window where you type commands; **uv** is the tool that installs Python and the libraries the project needs, and `uv run ...` runs a command with them ('Setup and first LLM call'). All commands on this page run in the project folder, `~/orbit`.
- **Server, API, HTTP, endpoint, JSON, FastAPI, uvicorn:** a **server** is a program that waits for requests from other programs; an **API** is the agreed way to ask it; **HTTP** is the language of these requests (a method such as GET or POST, a path, headers, a body) and of the answers (a status code such as 200 "fine" or 503 "not available right now"); an **endpoint** is one address of a server; **JSON** is the text format of names and values the requests and answers are written in; **FastAPI** is the Python library we write servers with, and **uvicorn** the program that runs one on a port ('Serve the model as an API').
- **The model server:** our server for Qwen3-8B, the language model, on port 8000 of the graphics card GPU 0 ('Serve the model as an API').
- **The handbook assistant:** the pipeline of 'The whole RAG pipeline' with the grounded answers of 'Grounded answers and citations': it finds the pieces (**chunks**) of Orbit's handbook closest in meaning to the question, gives them to the model with labels such as `[2]`, and the model answers only from them and cites them, or says it does not know.
- **The data assistant and the trusted answer:** the assistant of the Text-to-SQL phase writes SQL (the language for asking a database questions) from a question in plain English, runs it through the **safe SQL tool** as the read-only account `orbit_reader` ('A safe SQL tool'), and `answer()` turns the result into a **trusted answer**: table, query, provenance (where the numbers come from), facts computed by code, checks, chart, or a question back ('Numbers you can trust: tables and charts').
- **The prediction service and the stamp:** the FastAPI app of 'A prediction service', with `POST /predict`; it loads the champion of the registry once, and every answer carries the **stamp**: the model's name, version and the run that trained it ('Which model is the real one? A registry').
- **Thread, event loop, `async def`:** a **thread** is a line of work inside a program; the **event loop** is the one thread that switches between `async def` tasks while each waits ('A client that survives errors'); FastAPI runs a plain `def` endpoint in a **thread pool** (a set of ready threads), and an `async def` one in the event loop ('A prediction service').

> **From Noor, chief executive:** Every time I ask what we have built, someone opens a black terminal window and types commands I cannot follow. Our support people, Leo's team and I need one page we can open in a browser: ask the handbook, ask the numbers, see which orders will be late. And I want to see on that page where each answer comes from, because I will repeat these numbers to the board.

## How to use this page

Everything for this iteration is on this one page. Work from top to bottom, and do not look at the answers before you have answered.

| Step | What you do | Time |
|---|---|---|
| [Quiz before](#quiz-before) | Answer 10 questions about earlier iterations, then check them | 5 min |
| [Theory](#theory) | Read what a web page is made of, and how the console is built | 5 min |
| [Practice](#practice) | Start the console, use its three tabs, look under the page, break it on purpose | 10 min |
| [Quiz after](#quiz-after) | Answer 10 questions about what you did, then check them | 5 min |
| [Interview questions](#interview-questions) | Answer two out loud, then compare with the model answers | 5 min |
| [Finish](#finish) | Write down your scores and what you measured, and save your work | 2 min |
| [Answers](#answers) | All the answers, at the end of the page | |

## Quiz before

All 10 questions come back to what earlier iterations taught. Three come from 'A prediction service' and 'Which model is the real one? A registry', which the late-delivery tab runs; four from the Text-to-SQL phase ('Numbers you can trust: tables and charts', 'Where the SQL goes wrong', 'Examples that fit the question'), whose product the data tab runs; and three from further back: 'A small pipeline: read, check, write' (what a program does with an error it did not expect), 'Hallucinations: measure and reduce' (the handbook tab's answers) and 'ROC-AUC by hand' (how to read the late-delivery model's scores). Each one is marked *review* with the iteration it comes from. Write your answer on the **Your answer** line under each question, or run `uv run python scripts/quiz.py 121` to answer by clicking. Answer all 10 first, and only then check them in [Answers: quiz before](#answers-quiz-before) at the end of this page.

A few words used below: an **endpoint** is one address of a server, such as `POST /predict`; the **event loop** is the one thread that switches between `async def` tasks; the **champion** is the model version marked `@champion` in the registry (MLflow's catalog of trained models); a **chunk** is a piece of the handbook.

**1.** *(review: 'A prediction service')* The service's `POST /predict` is written with `async def` and calculates for about 6 ms. A colleague adds a database lookup inside it with a normal library that waits 50 ms for the answer without `await`. What happens to the other requests while that lookup waits?

- A. Nothing: FastAPI moves the waiting endpoint to its thread pool by itself
- B. Only other requests to `/predict` wait; `/health` and `/model` answer at once
- C. Every request to the service waits: the endpoint runs in the event loop, and a call that blocks freezes the one thread that answers everyone
- D. The request fails with 503, because `async def` endpoints may not wait

**Your answer:**

**2.** *(review: 'A prediction service')* An answer of the service carries the header `Server-Timing: features;dur=4.2, model;dur=1.8, answer;dur=0.1, app;dur=6.5`. Where does the `app` part come from?

- A. From a small middleware, `TimeEachRequest`: it notes the time when the request reaches the app and adds the time until the answer starts to leave
- B. From the client, which measures the whole request and writes it into the header
- C. From uvicorn, which adds the time it spent reading the bytes from the network
- D. From MLflow, which reports how long the model took to load

**Your answer:**

**3.** *(review: 'Which model is the real one? A registry')* `load_in_use()` writes a small pointer file, `models/delivery/registry/champion.json`. When is it written again?

- A. Only once, when the model is registered for the first time
- B. Every time the champion is loaded from the registry: it records the version, the run, the file, its SHA-256 and when the registry confirmed it, so the local copy is always the last champion seen
- C. Every time the service answers a prediction, to count the requests
- D. Only when the registry is down, as a log of the failure

**Your answer:**

**4.** *(review: 'Numbers you can trust: tables and charts')* In a trusted answer, the model that writes the two or three sentences of explanation gets the question, the first rows of the table and the facts computed by code. It does not get the SQL or the database. Why?

- A. The SQL is too long for the model's context window
- B. So it can only describe the result it was given, not look up or invent other numbers; and code checks every number in its text afterwards
- C. Because the model cannot read SQL at all
- D. To save money: the explanation is written by a smaller model

**Your answer:**

**5.** *(review: 'Numbers you can trust: tables and charts')* Orders per day fall from 256 on 20 August 2018 to 14 on the 29th, and `THIN_FROM` is set to 20 August 2018. What does a trusted answer do with a question about the last week of August 2018?

- A. It answers normally: a drop of that size is a real event the shop must hear about
- B. It refuses every question about 2018
- C. It warns that those days are incomplete (the public data set ends there; the shop did not stop selling), or asks back
- D. It fills the missing days with the average of the month

**Your answer:**

**6.** *(review: 'Where the SQL goes wrong')* That page chose the variant `shots-embed-3-hints` for the product. What are its three parts?

- A. Sample rows of every table, five random examples, and five tries
- B. The data dictionary without sample rows, three solved examples chosen by meaning, and repair hints (when a query fails, a hint about the likely rule it broke)
- C. The whole database dump, one fixed example, and a bigger model
- D. Only the list of table names, and a retry without any hint

**Your answer:**

**7.** *(review: 'Examples that fit the question')* The three solved examples chosen for a question reach the model in a fixed form. Which?

- A. As earlier turns of the chat: a `user` message with the example's question, an `assistant` message with its SQL, the closest example last, then the real question
- B. As one long list at the end of the system prompt, in random order
- C. As a table in the database that the model is told to read
- D. As a separate request before the real question, whose answer is thrown away

**Your answer:**

**8.** *(review: 'A small pipeline: read, check, write')* The pipeline's `main()` catches the two kinds of error it expects and ends with exit code 1. What does it do with any other exception?

- A. It logs it with its traceback (the list of calls that led to the error) and raises it again, so the run still fails loudly
- B. It ignores it and writes the rows it has so far
- C. It retries the whole run three times
- D. It turns it into a warning and ends with exit code 0

**Your answer:**

**9.** *(review: 'Hallucinations: measure and reduce')* For the product's assistant on the fifty cases, 8 of 50 answers had at least one unsupported statement (16%), but only 4 of 67 claims were unsupported (about 6%). Why is the per-claim rate smaller?

- A. Because the grader counted the claims twice
- B. Because claims are only counted in answers that cite a chunk
- C. Because 67 is a smaller number than 50
- D. Because most hallucinating answers are mostly right: an answer with three claims can have one wrong one

**Your answer:**

**10.** *(review: 'ROC-AUC by hand')* Six orders: three late ones got the probabilities 0.131, 0.100 and 0.091, three on-time ones got 0.104, 0.067 and 0.063. What is their ROC-AUC, the share of (late, on-time) pairs in which the late order got the higher probability?

- A. 3/9 ≈ 0.33
- B. 5/9 ≈ 0.56
- C. 6/9 ≈ 0.67
- D. 7/9 ≈ 0.78

**Your answer:**

## Theory

What an internal tool is and what it should show, what a web page is made of, the front end and the back end, how one program serves the console, the slow parts and the errors, what each tab shows so people can check it, safety and access for everyone, and the measured numbers. Every new word is explained the first time it appears. The code is in [`src/orbit/console/app.py`](../../src/orbit/console/app.py) (the back end) and [`ui/console/`](../../ui/console/) (the page); every number comes from [`labs/121-the-orbit-console/`](../../labs/121-the-orbit-console/), measured on our server, with its commands in [`results.md`](../../labs/121-the-orbit-console/results.md).

### 1. An internal tool: what it should show, and why build it early

An **internal tool** is a program a company builds for its own employees, not for its customers: an admin page, a dashboard, a console. Nobody pays for it, so it does not have to be pretty. It has to be **useful and honest**: the people who open it decide things with what it shows.

Until now every part of Orbit answered only in a terminal. Noor, Leo's team and the support people cannot use a terminal, so for them the handbook assistant, the data assistant and the late-delivery model did not exist. The **console** is Orbit's internal tool: one web page with one tab for each part.

**What an internal tool for a data and machine learning team should show.** Not only answers, but the facts a person needs to trust or doubt them:

| Show | Why | On the console |
|---|---|---|
| **The answer, and where it comes from** | A number nobody can trace is a number nobody can defend in front of the board | the handbook chunks behind each answer; the SQL, the tables and the period behind each number |
| **Which version answered** | When a prediction looks wrong, the first question is "which model said that?" | the stamp: model `late-delivery`, version 1, its run |
| **How sure, and what is unknown** | A probability is not a verdict; a missing weight is not a zero | "32.0% chance of arriving late", the notes about filled-in values, "a chance, not a verdict" |
| **What was checked, and what failed** | A check that passed silently and one that was never run look the same | the citation check, the sanity checks, the numbers removed from the model's text |
| **Which parts work right now** | A broken part must say so, not answer nonsense | the status line: each part ready or unavailable, with the reason |
| **How long it takes** | People wait for slow parts only if they know they are slow | a clock while waiting; the time of each answer |

**Why build it early**, in the second stage, before the parts are finished:

- **Feedback.** People who are not engineers find problems engineers do not see, but only if they can try the system. A wrong answer seen by Leo in the first month costs less than one found by a customer a year later.
- **One place shows how the parts fit.** Building the console forced three parts written separately into one program; the problems of that (one part slow, one part down, different error styles) show up now, while they are small.
- **It grows with the system.** From now on every stage adds a tab, and the evolution log in the roadmap lists them. A tool started late is usually a pile of separate pages that nobody keeps up.
- **It is cheap now.** Three small files and one Python module, because the parts already exist; the console only shows them.

### 2. What a web page is made of

A **web page** is a document that a **browser** (Firefox, Chrome, Safari: the program that shows web pages) downloads from a server and shows. Three languages work together, like the parts of a house:

- **HTML** (HyperText Markup Language) is the content and its structure, the walls and rooms: a heading, a paragraph, a form, a button. Each piece is an **element**, written between **tags**: `<button>Ask</button>` is a button with the word "Ask". An element can have an `id`, a name that the script uses to find it.
- **CSS** (Cascading Style Sheets) is the look, the paint and the furniture: colors, sizes, spacing. A **style sheet** is a file of rules such as `button { padding: 0.4rem 1rem; }`.
- **JavaScript** is the behavior, the electricity: code that runs **inside the browser** and reacts to clicks. It can change the page while you look at it, and it can send requests to the server with `fetch()` without loading a new page.

A small piece of the console's page, [`ui/console/index.html`](../../ui/console/index.html):

```html
<form id="form-handbook" data-api="/api/handbook">
  <label for="q-handbook">Your question</label>
  <input id="q-handbook" name="question" maxlength="500" required>
  <button type="submit">Ask</button>
</form>
<div id="out-handbook" aria-live="polite"></div>
```

A form with a label, a text box and a button, and an empty `div` (a box) where the answer will appear. When you click **Ask**, the script [`ui/console/console.js`](../../ui/console/console.js) stops the browser's old-style form sending, takes the text, and sends it to the server:

```javascript
response = await fetch("/api/handbook", {
  method: "POST",
  headers: {"Content-Type": "application/json"},
  body: JSON.stringify({question}),
});
data = await response.json();
```

`fetch()` sends an HTTP request and gives back the answer; `await` waits for it without freezing the page (the same idea as `await` in Python's `async def`); `JSON.stringify` turns the question into JSON text, and `response.json()` turns the answer back into data. The script then builds the answer's elements and puts them into the empty `div`.

**How a browser gets the page:** it asks `GET /` and receives the HTML. The HTML names two more files, `/static/console.css` and `/static/console.js`, so the browser asks for those too. Files that the server sends as they are, unchanged, are **static files**. Our three are 6,702, 19,885 and 3,861 bytes, and each arrives in about 3.5 ms on the same computer.

### 3. Front end, back end, and why the browser does not talk to the model

The **front end** is everything that runs in the user's browser: the HTML, the CSS and the JavaScript. The **back end** is everything that runs on the server: here one Python program, [`src/orbit/console/app.py`](../../src/orbit/console/app.py), that does the work and answers in JSON. Between them is the **API**: the agreed requests and answers. A restaurant is a good picture: the front end is the dining room and the menu, the back end is the kitchen, and the API is the order slip passed through the hatch. The guest never walks into the kitchen.

The console's API:

| Method and path | What the front end sends | What comes back |
|---|---|---|
| `GET /` and `GET /static/...` | nothing | the page, its script, its style sheet |
| `POST /api/handbook` | `{"question": "..."}` | the answer, every chunk it read (page, section, score, cited or not, the text), the citation check, the time of each step |
| `POST /api/data` | `{"question": "..."}` | the trusted answer: status (answered, or a question back), table (at most 200 rows, with the true row count), SQL, provenance, facts, checks, chart, the examples used, the number of tries |
| `GET /api/real-orders` | nothing, or `?order_id=...` | six real orders of 11 June 2018 in the form `/predict` takes, with what really happened |
| `POST /api/delivery/predict` | one order | the prediction service's own answer: probability, inputs, notes, stamp |
| `GET /api/status` | nothing | which parts are ready, and whether the model server and the database answer right now |

**Why the browser never asks the model server or the database itself**, although both are only an address away:

- **Secrets stay on the server.** The database password of `orbit_reader` is in `.env`, a file on the server. Anything the browser knows, every user of the page can read in its developer tools.
- **The checks live in one place.** The safe SQL tool, the read-only account, the sanity checks, the check of every number in the model's text, the staff filter on the handbook: all are Python code in the back end. A browser that sent SQL to the database would skip all of them, and anyone could change the script in their own browser.
- **The services stay closed.** The model server, the database and the console listen only on `127.0.0.1` (the computer's own address, which other computers cannot reach). Only the console is meant to be opened, and only through a tunnel (practice step 2).
- **One place to change.** When the data assistant improves, the back end changes; the page does not.

### 4. One program, and no second copy of anything

The console is one FastAPI program. It serves the page and answers the tabs, so there is one thing to start and one port, 8080 (8000 is the model server, 8120 was the prediction service on its own, 5050 the tracking server).

**It reuses the product; it does not copy it.** A second copy of a piece of logic is a second place to forget a fix:

- **Handbook:** `RagPipeline` of 'The whole RAG pipeline', unchanged, with its grounded prompt, 10 chunks within 1,000 tokens, and its log `data/rag/answers.jsonl`.
- **Data:** `answer()` of 'Numbers you can trust: tables and charts', fed with the product of 'Where the SQL goes wrong': the data dictionary without samples, three solved examples chosen by meaning, repair hints. `answer()` had no way to pass repair hints on, so it got one optional setting, `repair_hints=None`; without it, it behaves as before, and its tests still pass.
- **Late deliveries:** the prediction service's own FastAPI app, **mounted** under `/api/delivery`. To **mount** an app is to attach a whole app under a path: every request whose path starts with `/api/delivery` goes to the service, which sees `/predict`. The same request schema refuses a wrong order with 422, the same `score()` computes the inputs with the training code, the same stamp and Server-Timing come back. The console computes no input of the model itself: the later page 'One feature, two codes: training-serving skew' shows why that matters.
- **The six real orders:** the labeled-orders SQL of the training data and the raw-facts SQL of the consistency check, used as they are inside a subquery; the late label from the same `add_late_label()`.

**One trap with mounting.** A FastAPI app has a **lifespan**: code that runs once when the program starts (the service loads the champion, the zip map, and warms up) and once when it stops. Starlette, the library under FastAPI, runs only the lifespan of the top app; the lifespan of a mounted app is never run (we read it in Starlette's source). A mounted service would start without a model. So the console enters the service's lifespan itself, inside its own:

```python
@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    async with AsyncExitStack() as stack:
        # the prediction service's own lifespan: champion, zip map, warm-up
        await stack.enter_async_context(delivery_app.router.lifespan_context(delivery_app))
        yield  # the console runs here; when it stops, the service's lifespan ends too


app = FastAPI(title="Orbit console", lifespan=lifespan)
app.mount("/api/delivery", delivery_app)
```

**Where the files live.** The page is in `ui/console/` (the product's folder for user interfaces), the back end in `src/orbit/console/` with the rest of the Python code. **No Node.js** (a program that runs JavaScript outside a browser, needed by most front-end tools), no **build step** (a tool that turns source files into the files the browser gets), no **CDN** (a server on the internet that hands out common libraries): the three files are written by hand and sent as they are. For three tabs this is enough, and nothing can break because a download failed. If the page grows to dozens of screens, a front-end framework may pay for its weight; that would be a measured decision, not a starting point.

### 5. Slow parts, waiting and errors

The three tabs differ in speed by a factor of a thousand: a handbook answer takes about 2 seconds, a data answer about 11 seconds, a prediction about 12 milliseconds. Three rules keep the page honest about that.

**1. A slow tab must not block a fast one.** The handbook and data endpoints are plain `def`. FastAPI runs each in a thread of its **thread pool** (40 ready threads), so the event loop, the one thread that receives every request, stays free while an endpoint waits seconds for the language model. While a thread waits for the network, it lets go of the GIL (global interpreter lock: only one thread runs Python code at a time), so the others can run. The prediction service's `/predict` stays `async def`, as 'A prediction service' measured: its 6 ms of calculation run in the event loop. Measured: while one data question waited 7.3 s for the model, 20 predictions were answered one after another with a median of 11.68 ms, the same as without the question (11.68 ms). Had the data endpoint been `async def` with a blocking model call inside, every request, the page itself included, would have waited the full 7 seconds.

**2. Show that something is happening.** While a tab waits, its button is disabled (no second click sends a second question), and the answer box says what is happening, with a clock: *The assistant is writing and checking a query... 4 s*. Every answer ends with its time. The data tab also says when its answer came from the **reply cache** (the file `data/text_to_sql/model-cache.jsonl` of 'Text-to-SQL, version one', which keeps every reply of the model to a request: the same request at temperature 0 gets the same reply at once): *model replies from the cache: asked before*, 0.13 s instead of 11 s. Start the console with `--fresh` to ask the model again.

**3. Show errors in the page, with the reason.** Every failure becomes JSON with a status code and a message, and the page shows it in a red box marked as an alert:

| Status | When | Example message |
|---|---|---|
| **422** | the request breaks the form: an empty question, more than 500 characters, an unknown field, an order with a four-digit zip code | `question: String should have at least 1 character` |
| **503** | a service the tab needs is down: the model server, the database, a part that did not start | `the language model's server at http://127.0.0.1:8000 does not answer (ConnectError: [Errno 111] Connection refused). Start it: CUDA_VISIBLE_DEVICES=0 uv run uvicorn orbit.serving.llm_server:app --port 8000` |
| **500** | a bug of ours | the type of the error and its message; the traceback goes into the console's log |

Two details make the errors fast and useful. Before asking the model, the back end asks the model server `GET /v1/models` with a 1-second limit (`require_llm()`): without it, the model client would try four times with growing pauses (its retries of 'A client that survives errors') before giving up. Measured with the model server stopped: the handbook tab answered 503 in 13 to 20 ms, the data tab in 11 ms. And the product's code ends with `SystemExit` for a missing setting (no password in `.env`); in a web program that must become a message, not the end of the program, so the console turns it into 503 too.

**One click, step by step.** What happens between clicking **Ask** on the data tab and seeing the answer, with the medians of our runs:

| # | Step | Where | Time |
|---|---|---|---|
| 1 | The script disables the button, starts the clock, and sends `{"question": ...}` with `fetch()` | browser | not measured apart |
| 2 | uvicorn reads the request; FastAPI checks it against the form `Question` (1 to 500 characters, no other field): a wrong request stops here with 422 | back end, event loop | not measured apart |
| 3 | FastAPI hands the plain `def` endpoint to a thread of its pool; the event loop goes back to other requests | back end | |
| 4 | A quick check that the model server answers (1-second limit) | back end → model server | not measured apart |
| 5 | Three solved examples are chosen by meaning (the embedding model compares the question with the 43 examples) | back end, graphics card | not measured apart |
| 6 | `answer()`: is the question clear? (a question back stops here) | model server | 1.71 s |
| 7 | `answer()`: the model writes the SQL; the safe tool runs it as `orbit_reader`; a failed query gets a repair hint and another try (at most three) | model server, database | 5.19 s |
| 8 | `answer()`: provenance, facts and sanity checks by code; the model writes the explanation; code checks its numbers | back end, model server | 2.91 s |
| 9 | The trusted answer becomes JSON (the table cut at 200 rows) and goes back | back end | not measured apart |
| 10 | The script stops the clock and builds the answer's elements with `textContent` | browser | not measured apart |

The medians of the three model steps add up to 9.8 s of the 11.3 s; everything else together, the page included, is the rest. Nothing the page does can make the model calls shorter; it can only be honest about them.

**Each part starts on its own.** When the console starts, it prepares the handbook (19 pages, the embedding model, one warm-up search: about 13 s, most of it loading the embedding model), then the prediction service (the champion, the zip map: 0.2 s). The data part builds itself on its first question (schema, context, examples), and builds again on the next question if that failed. A part that fails is marked *unavailable* with its reason, and the others start anyway. A small gate in front of the mounted service, `WhenReady`, answers 503 with the reason when the service did not start, instead of a crash on the missing model. Measured with no tracking server and no local champion: the console started in 0.02 s, the late-delivery tab answered 503 *no champion could be loaded ...*, and the page and the data tab worked.

### 6. What each tab shows, so a person can check it

**Handbook.** The answer with its labels (`[1]`), and under it every chunk the model read: page, section, similarity score, and *cited* or *not cited*, with the chunk's text one click away, so anyone can compare the sentence with its source. Below that, the citation check: labels the model invented, sentences without a label. The console searches **as staff**: chunks of pages marked "managers only" are left out before the model sees anything, the rule of 'Keep the vectors in a database'. Where are the vectors? In PostgreSQL if the table `handbook_chunks` exists; the console checks that with a plain read query first, because the store's own setup would create the table, and the console must never write. Our database copy has no such table, so the console read the index file `data/rag/handbook_index.npz` of 'The whole RAG pipeline'. The file cannot filter while searching, so a small wrapper, `StaffOnly`, asks the file for every chunk, best first, and keeps the first 10 that staff may read (108 chunks: well under 1 ms). The status line says which store is used.

**Data.** The status (*answered*, *asked back*, or *no answer*); the question back with its reason, when the question is unclear ("top customers by what, and when?"); the sentences of explanation, after code removed any number not in the table; the table; the chart (bars drawn by the page from the chart's points, a single number in large type, or the chart drawn with characters for a long time series); *Where the numbers come from* (tables, filters, period, definitions); *Computed by code* (the facts); the checks with their results; the SQL; the solved examples that went into the prompt; the number of tries; the model's time per step. The page writes nothing of its own about the numbers: everything comes from `answer()`.

**Late deliveries.** A form for one order (customer zip code, purchase time, promised day, one line per item: seller zip code and weight in grams, `?` for unknown), and a button that loads six real orders of 11 June 2018, three late and three on time. The answer shows the probability as a number and a bar, the three inputs the service computed, the notes (a filled-in weight), the stamp, the time inside the service from its Server-Timing header, and *the model gives a chance, not a verdict*. For a real order it adds what really happened, and whether the model learned from that order: all six were bought after the cut date of 1 June 2018, so the model never saw them. They show the model's limits plainly: the late order 6e0cccf3... got 0.100, while the on-time order 843ad442... got 0.104.

### 7. Safety, and a page everyone can use

**Text from the model stays text.** The script builds every element with `document.createElement` and fills it with `textContent`, which shows text as text. It never uses `innerHTML`, which reads text as HTML. Why it matters: the model's answer, a chunk of the handbook or a product name in the database could contain `<img src=x onerror="...">`; written with `innerHTML`, the browser would create the image, fail to load it, and run the code in `onerror` with the rights of the page. That attack is **cross-site scripting** (XSS). A test checks that the script contains no `innerHTML`.

**Nothing writes.** The data tab runs every query as `orbit_reader` through the safe tool; the real orders are read in a `READ ONLY` transaction; the handbook store is checked with a plain query before anything that could create a table. The console writes only to the logs that the parts already keep (the handbook's answers, the model's reply cache).

**No login yet.** The console listens on `127.0.0.1`, so only someone already on the server, or with a tunnel to it, can open it. A real login comes in 'Login, tenants and quotas'. Until then, never make it listen on `0.0.0.0` (every network card of the server) on a shared network.

**Accessible.** A page is **accessible** when people who use a keyboard or a **screen reader** (a program that reads the page aloud to blind users) can use it too. The tabs follow the tab pattern of the W3C (the body that writes web standards): the bar is a `tablist`, each tab a `tab`, each panel a `tabpanel`, and the left and right arrow keys move between tabs. Each answer box is a **live region** (`aria-live`): a screen reader announces the answer when it arrives, and `aria-busy` while it is being written. Errors are marked `role="alert"`. Every color comes with a word (*late*, *on time*, *ready*, *unavailable*), so the page works without seeing colors. The focused element has a visible outline.

### 8. The measured numbers, and what was not seen

Three runs of `labs/121-the-orbit-console/time_tabs.py` against the real console (Qwen3-8B on one Tesla V100, the champion version 1 from the registry, `--fresh`, so every data question really asked the model); medians of the three runs:

| What | Median | Notes |
|---|---|---|
| The page, `GET /` | 3.4 ms | the script and the style sheet 3.6 ms each |
| `GET /api/status` | 42.6 ms | asks the model server and opens a database connection |
| Handbook, per answer | 1.83 s | 15 answers per run; the model 1.76 s of it; slowest 2.69 s; every answer cited 1 chunk |
| Data, per answer | 11.29 s | 10 answers per run; the model's steps: question back or not 1.71 s, SQL 5.19 s, explanation 2.91 s; slowest 16.1 s |
| Data, from the reply cache | 0.13 s | the same five questions asked again, one run |
| Late deliveries, per prediction | 11.68 ms | 50 per run; inside the service 9.56 ms; slowest about 20 ms |
| Late deliveries while a data question waits | 11.68 ms | 20 predictions during a 7.3 s data question |
| Start of the console | 13.46 s | the handbook part 13.2 s (the embedding model); the console uses 1,542 MiB of the graphics card |

So the language model is almost all of the waiting: 96% of a handbook answer, and three model calls in a row for a data answer. The page and the console's own work are milliseconds. One open question: inside the service, a prediction took 9.56 ms here, against 6.0 ms when 'A prediction service' ran the service alone; we did not find out why.

**What was not seen.** No browser runs on our server, so nobody has looked at the page while writing this. Checked without a browser: the three files are served; every element the script looks up by its `id` is in the page; every `/api/...` address the script calls exists; there is no `innerHTML`; every API answer the page draws was fetched and read as JSON, for all three tabs and for the errors. Not checked: how the page looks, whether the bars and the tables are readable, how the keyboard and a screen reader really behave. Practice step 3 is the first time anyone sees it: note what looks wrong.

### Key terms

| Term | Meaning |
|---|---|
| **Internal tool** | A program a company builds for its own employees, such as an admin page or a console; it must be useful and honest more than pretty |
| **Web page** | A document a browser downloads from a server and shows; made of HTML, CSS and JavaScript |
| **Browser** | The program that downloads web pages and shows them, such as Firefox or Chrome |
| **HTML** | HyperText Markup Language: the content and structure of a page, written as elements between tags, such as `<button>Ask</button>` |
| **CSS** | Cascading Style Sheets: the rules for how a page looks (colors, sizes, spacing) |
| **JavaScript** | The language that runs inside the browser and makes a page react: it changes the page and sends requests with `fetch()` |
| **Front end** | What runs in the user's browser: the page, its look and its behavior |
| **Back end** | What runs on the server: the program that does the work, keeps the secrets and the checks, and answers the front end |
| **Static file** | A file the server sends as it is, unchanged, such as the page, its script and its style sheet |
| **fetch()** | The browser's JavaScript function that sends an HTTP request and gives back the answer, without loading a new page |
| **Mount** | Attaching a whole app under a path, so every request under that path goes to it; the console mounts the prediction service under `/api/delivery` |
| **Waiting state** | What a page shows while an answer is on its way: a disabled button, what is happening, a clock |
| **Cross-site scripting (XSS)** | An attack in which text that reaches a page is read as code and runs with the page's rights; prevented by writing text with `textContent` |
| **Accessibility** | Making a page usable for everyone, including people who use only a keyboard or a screen reader |
| **Live region** | A part of a page marked `aria-live`, whose changes a screen reader announces |
| **Node.js** | A program that runs JavaScript outside a browser; most front-end tools need it, the console does not |

### Common mistakes

- Letting the browser call the database or the model server. The password ends up in the page, and every check in the back end is skipped.
- Copying the product's logic into the tool "to keep it simple". Two copies drift apart; reuse the functions, mount the service.
- Mounting an app and forgetting its lifespan. Starlette runs only the top app's lifespan: the mounted service starts without its model.
- Writing a slow endpoint as `async def` with a blocking call inside. The whole program waits, the page included. Use plain `def` (the thread pool) or a truly async client.
- A spinner with no words and no clock, or no waiting state at all. People click again, and send the question twice.
- Swallowing errors, or showing "Something went wrong". Show the status and the reason, and say what to do (start the model server, with the command).
- Letting one broken part stop the whole tool. Start each part on its own, and mark the broken one with its reason.
- Writing the model's text with `innerHTML`. Any `<img onerror=...>` in an answer runs as code.
- Showing a number without where it comes from, or a prediction without the model version.
- Saying "it works" about a page nobody opened in a browser. Say what was checked and what was not.

### Read more

- MDN Web Docs, [*Using the Fetch API*](https://developer.mozilla.org/en-US/docs/Web/API/Fetch_API/Using_Fetch): how a page sends requests to its back end.
- FastAPI documentation, [*Static Files*](https://fastapi.tiangolo.com/tutorial/static-files/) and [*Sub Applications - Mounts*](https://fastapi.tiangolo.com/advanced/sub-applications/): serving the page, and mounting one app in another.
- W3C, ARIA Authoring Practices Guide, [*Tabs Pattern*](https://www.w3.org/WAI/ARIA/apg/patterns/tabs/): the roles and keys of the console's tabs.
- OWASP, [*Cross Site Scripting Prevention Cheat Sheet*](https://cheatsheetseries.owasp.org/cheatsheets/Cross_Site_Scripting_Prevention_Cheat_Sheet.html): why text goes into `textContent`.

## Practice

Everything runs in the **terminal** (the text window where you type commands), in the project folder: `cd ~/orbit`. You need **two terminals** on the server, and a browser on your own computer. The console reads the shop's database (PostgreSQL, in the container `orbit-postgres`) as the read-only account `orbit_reader`, whose password is in `.env` ('A safe SQL tool'); it writes nothing to the database. Your times will differ from ours a little: the server is shared.

### 1. Start the model server and the console (3 min)

In the **first terminal**, start the model server of 'Serve the model as an API' on the graphics card GPU 0 (`CUDA_VISIBLE_DEVICES=0` lets the program see only that card):

```bash
CUDA_VISIBLE_DEVICES=0 uv run uvicorn orbit.serving.llm_server:app --port 8000
```

Wait for `Application startup complete`: Qwen3-8B, about 17 GB, is loaded onto the card first. The late-delivery tab needs the champion: from the registry, if you start the tracking server as in 'Which model is the real one? A registry' (`uvx ... mlflow server ... --port 5050`) and set `export MLFLOW_TRACKING_URI=http://127.0.0.1:5050` in the console's terminal; without it, from the local copy the registry left in `models/delivery/registry/`.

In the **second terminal**, start the console on port 8080 (it uses about 1.5 GB of the same card, for the embedding model that compares questions with the handbook):

```bash
CUDA_VISIBLE_DEVICES=0 uv run python -m orbit.console.app --port 8080
```

After about 15 seconds it prints one line per part and `Uvicorn running on http://127.0.0.1:8080`. Ours:

```
INFO:     handbook: ready (19 pages; vectors from the index file data/rag/handbook_index.npz (the database has no table handbook_chunks); ready in 12.8 s)
INFO:     data: ready (connects to the database and the model on the first question)
INFO:     delivery: ready (model late-delivery version 1 from the registry)
```

If your database has the table `handbook_chunks` of 'Keep the vectors in a database', the handbook line names PostgreSQL instead.

### 2. Open the page (1 min)

The console listens only on the server's own address, `127.0.0.1`. If your browser runs on the server, open `http://127.0.0.1:8080`. If it runs on your laptop, open a **tunnel** in a terminal of your laptop: an SSH connection (the secure link you already use to log in to the server) that carries your laptop's port 8080 to the server's port 8080:

```bash
ssh -L 8080:127.0.0.1:8080 you@the-server
```

Replace `you@the-server` with how you log in. Keep that terminal open, and open `http://127.0.0.1:8080` in the laptop's browser. You should see the heading *Orbit console*, a status line, and three tabs.

### 3. Use the three tabs (2 min)

- **Handbook:** click the example *How long is an Orbit gift card valid?*, then **Ask**. Watch the clock, then find the label in the answer and open its chunk below: does the sentence say what the chunk says?
- **Data:** click *How many orders were placed each month in 2017?* and **Ask**. About 11 seconds. Find the chart, *Where the numbers come from*, the SQL and the three solved examples. Ask the same question again: *model replies from the cache*, almost at once. Then click *Who are our top customers?*: the assistant should ask back what "top" means (the clarifier of 'Numbers you can trust: tables and charts' caught 22 of 22 unclear questions; if it answers instead, note it).
- **Late deliveries:** click **Show six real orders of 11 June 2018**, pick one, then **Judge this order**. Read the probability, the stamp and what really happened. Change a weight to `abc` and judge again: the 422 and its reason appear in red.
- Move between the tabs with the **left and right arrow keys**. Note anything that looks wrong: this is the first time the page is seen in a browser.

### 4. Look under the page (1 min)

The page is only a client of the back end's API, so you can ask the API yourself with **curl** (a command that sends HTTP requests). Open a third terminal on the server:

```bash
curl -s http://127.0.0.1:8080/api/status | python -m json.tool | head -30
curl -s -X POST http://127.0.0.1:8080/api/handbook -H 'Content-Type: application/json' \
  -d '{"question": "When is the support chat open?"}' | python -m json.tool | head -20
curl -s http://127.0.0.1:8080/api/delivery/model
```

`python -m json.tool` prints JSON with indents. In the browser, the **developer tools** (F12, then the *Network* tab) show the same requests the page sends, with their times and answers.

### 5. Break it on purpose (1 min)

Stop the model server: press `Ctrl+C` in the first terminal. In the page, ask the handbook a question. Within a few tens of milliseconds a red box says the model server does not answer, and gives the command to start it. Judge an order on the late-delivery tab: it still works, because the model of that tab runs inside the console. The status line (it refreshes every 30 seconds) says *Language model: does not answer*. Start the model server again; the next question works, with no restart of the console.

### 6. Run the tests and measure (2 min)

The tests of the console need no model, no graphics card and no database: they hand in fakes (a fake language model, a fake embedding model, a fake safe SQL tool, a prediction service with a model trained on made-up orders):

```bash
uv run pytest -q tests/test_console.py
```

We got `25 passed`. With the database down, the one test that reads real orders is skipped: `24 passed, 1 skipped`. Then, with the model server running again, measure the tabs as the page asks them (about 5 minutes; add `--fresh` to the console's command first, or the data questions come from the cache):

```bash
uv run python labs/121-the-orbit-console/time_tabs.py
```

It prints the five parts of the theory's table. Stop both servers with `Ctrl+C` when you are done.

### What you built

- [`src/orbit/console/app.py`](../../src/orbit/console/app.py): the back end. One FastAPI program that serves the page and answers `POST /api/handbook` (the grounded answer with its chunks), `POST /api/data` (the trusted answer), `GET /api/real-orders`, `GET /api/status`, and mounts the prediction service under `/api/delivery` with its lifespan; every part starts on its own; every failure becomes 422, 503 or 500 with its reason; `python -m orbit.console.app --port --llm-server --handbook-store --fresh`.
- [`ui/console/`](../../ui/console/): the front end. `index.html` (three tabs with ARIA roles), `console.js` (the requests, the waiting states, the drawing of each answer, all with `textContent`), `console.css`.
- A small change to [`src/orbit/text_to_sql/answer.py`](../../src/orbit/text_to_sql/answer.py): `answer()` takes an optional `repair_hints`, so the data tab runs the full product.
- [`tests/test_console.py`](../../tests/test_console.py): 25 tests with fakes, including "every element the script needs is in the page" and "no `innerHTML`".
- [`labs/121-the-orbit-console/time_tabs.py`](../../labs/121-the-orbit-console/time_tabs.py) and [`results.md`](../../labs/121-the-orbit-console/results.md): the measurements.

## Quiz after

Ten questions about what you built and measured. The **front end** is the page in the browser (HTML, CSS, JavaScript); the **back end** is the console's Python program on the server; **503** means "a service I need is not available right now". Write your answer on the **Your answer** line, then check in [Answers: quiz after](#answers-quiz-after).

**1.** You ask the data tab a question. Where does `answer()` (the function that builds the trusted answer) run?

- A. In the browser: `console.js` contains a copy of `answer()` written in JavaScript
- B. On the server: the page's JavaScript sends the question with `fetch()` to `POST /api/data`, and the back end runs `answer()`, which talks to the model server and the database, and sends back JSON
- C. In the model server, which runs SQL itself
- D. In the database, as a stored procedure

**Your answer:**

**2.** Why does the page not ask the model server (port 8000) and the database directly, which would save one step?

- A. Browsers cannot send requests to port 8000
- B. JSON cannot be sent from a browser to a database
- C. It would be slower, because the back end caches everything
- D. The browser would need the database password, and anyone could change the script and skip the checks (safe tool, read-only account, number check, staff filter); in the back end the secrets and the checks stay in one place, and the services listen only on 127.0.0.1

**Your answer:**

**3.** While one data question waited 7.3 s for the model, 20 predictions took a median of 11.68 ms, the same as without it. What made that possible?

- A. The data question was sent to another computer
- B. The data endpoint is plain `def`, so FastAPI ran it in a thread of its thread pool; the event loop stayed free and answered the predictions (whose `/predict` is `async def`) in the meantime
- C. The console starts a new process for each request
- D. The browser queued the predictions until the data answer arrived

**Your answer:**

**4.** How does the late-delivery tab get its predictions?

- A. `console.js` contains the model's weights and computes the probability itself
- B. The console copied the code of `score()` into its own file
- C. The console mounts the prediction service's own app under `/api/delivery` and enters its lifespan itself, so the same checks (422), the same inputs from the training code, the same stamp and Server-Timing come back, with no second copy
- D. The console starts the prediction service as a second program on port 8120 and forwards each request

**Your answer:**

**5.** With the model server stopped, what did the console do?

- A. It crashed, and the page did not load
- B. Every tab waited about a minute, then showed "Something went wrong"
- C. The handbook tab answered from a cache of old answers
- D. The handbook and data tabs answered 503 within about 11 to 20 ms, with the reason and the command to start the model server; the late-delivery tab still answered (200 in 23 ms), and the page loaded as usual

**Your answer:**

**6.** Why does `console.js` write the model's answer with `textContent` and never with `innerHTML`?

- A. Because the answer could contain HTML such as `<img src=x onerror="...">`; `innerHTML` would make the browser run that code with the page's rights (cross-site scripting), while `textContent` shows it as plain text
- B. Because `textContent` is faster for long texts
- C. Because `innerHTML` does not work with UTF-8 characters
- D. Because screen readers cannot read elements made with `innerHTML`

**Your answer:**

**7.** Our database had no table `handbook_chunks`. What did the console do for the handbook tab?

- A. It created the table and filled it at start
- B. It refused to start until the table was created
- C. It searched the index file and let the model see the managers-only chunks too
- D. It checked with a plain read query (the store's own setup would create the table, and the console never writes), then searched the index file through `StaffOnly`, which keeps the first 10 chunks that staff may read; the status line says which store is used

**Your answer:**

**8.** No browser runs on our server. What was checked about the page, and what was not?

- A. Checked: the files are served, every `id` the script looks up is in the page, every address it calls exists, no `innerHTML`, every API answer read as JSON; not checked: how the page looks and how the keyboard and a screen reader behave
- B. Everything was checked, because the tests run a browser without a screen
- C. Nothing was checked: without a browser no part of a page can be tested
- D. Only the Python code was checked; the page's files were never served

**Your answer:**

**9.** Which medians did we measure for the three tabs (three runs, `--fresh`)?

- A. Handbook 1.83 s, data 11.29 s, late deliveries 11.68 ms
- B. Handbook 11.29 s, data 1.83 s, late deliveries 11.68 ms
- C. Handbook 1.83 s, data 11.68 ms, late deliveries 11.29 s
- D. All three about 2 s, because the language model is in every tab

**Your answer:**

**10.** The data tab answers in 0.13 s and says *model replies from the cache: asked before*. What does that mean?

- A. The model server got faster after the first question
- B. The database kept the result of the query
- C. Every reply came from the reply cache of 'Text-to-SQL, version one': the same request was asked before, and at temperature 0 the same reply comes back at once; it is not a new answer of the model, and `--fresh` asks again
- D. The browser kept the old answer and did not ask the server at all

**Your answer:**

## Interview questions

Answer each one out loud, as in an interview, then compare with the model answers in [Answers: interview questions](#answers-interview-questions). An **internal tool** is a program a company builds for its own employees; the **front end** is the part in the browser, the **back end** the part on the server; a **503** answer means "not available right now".

### Building an internal tool

**1. What should an internal tool for a data and machine learning team show, and why build it early?**
Hint: answers with their sources, the model version, how sure, what was checked, which parts work, how long; feedback from people who are not engineers; problems of fitting the parts together found early; it grows with the system.

**2. What is the difference between the front end and the back end, and why should the browser not talk to the model or the database directly?**
Hint: what runs where; the API between them; secrets; checks in one place; closed services; one place to change.

**3. One tab calls a language model that takes 10 seconds. How do you keep the page and the server responsive?**
Hint: `def` in the thread pool or a truly async client; never a blocking call in `async def`; what we measured; the waiting state; no double clicks; a fast check before a slow failure; streaming later.

**4. How do you build an internal tool on top of existing services without duplicating their logic?**
Hint: call the same functions, mount the same app (and its lifespan), one SQL text, a backward-compatible option; why copies drift.

**5. The page shows text written by a language model. What can go wrong, and how do you prevent it?**
Hint: cross-site scripting; `textContent` against `innerHTML`; a test; the model's text is user input; secrets never in the page.

**6. One part of the system is down. What should the tool do?**
Hint: start each part on its own; status per part with the reason; 503 with a message and what to do; fail fast; recover without a restart; the other tabs keep working.

### From the question banks

The folder [questions/](../../questions/) holds three lists of interview questions, with an estimate of how often each one is asked: **AI** (AI engineering), **DE** (data engineering) and **ML** (machine learning engineering). The plan gives this iteration no question from the banks: its interview question is the plan's own, *What should an internal tool for a data and machine learning team show, and why build it early?*, interview question 1 above, answered in theory part 1. The bank questions about serving a model are answered by the pages around this one: 'A prediction service' before it, and 'Online or batch?' and 'One feature, two codes: training-serving skew' after it.

## Finish

1. Add a row for this iteration to the [progress table](../README.md#progress), with your two quiz scores and the date, for example:

```
| 121 | [The Orbit console](phase-11-ship-the-first-model/121-the-orbit-console.md) | Build | 7/10 | 9/10 | 2027-05-10 |
```

2. Add what you measured to the [scoreboard](../../docs/scoreboard.md), with your own numbers from step 6 of the practice (put the next free number in the first column):

```
| N | 121 · The Orbit console | The console: one FastAPI program serving a page of plain HTML, JavaScript and CSS with three tabs (handbook, data, late deliveries); time per answer as the page asks, Qwen3-8B on one V100, `--fresh`, medians of 3 runs | handbook 1.83 s (model 1.76 s, n = 15 per run), data 11.29 s (n = 10; clarify 1.71, SQL 5.19, explain 2.91 s), late deliveries 11.68 ms (n = 50; inside the service 9.56 ms); page 3.4 ms; start 13.46 s | 20 predictions while a data question waited 7.3 s: 11.68 ms (no blocking); data from the reply cache 0.13 s; model server stopped: 503 in 11 to 20 ms, late deliveries still 200; the prediction service alone ('A prediction service') 6.0 ms inside | `uv run python labs/121-the-orbit-console/time_tabs.py` (console on port 8080 with `--fresh`) |
```

3. Update the counts in the README (how many iterations you have finished, how ready you are for each interview, how far the next milestone is):

```bash
uv run python scripts/build_roadmap.py
```

4. Save a snapshot of your work in git (the project's history) and upload it:

```bash
git status
git add -A
git commit -m "Iteration 121: the Orbit console, one page with three tabs"
git push
```

## Answers

Open each part only after you have answered its questions.

### Answers: quiz before

**1. C.** Taught in 'A prediction service', theory part 8, and the rule of 'A client that survives errors': an `async def` endpoint runs in the event loop, the one thread that receives and answers every request. A call that blocks for 50 ms stops that thread, so `/health`, `/model` and every other `/predict` wait too. The cure is an async library with `await`, or a plain `def` endpoint, which FastAPI runs in its thread pool; the console's slow tabs are plain `def` for that reason.
*Why not the others:* A: FastAPI moves only plain `def` endpoints to the thread pool; it cannot see that an `async def` one blocks. B: the event loop is shared by every endpoint, so all of them wait. D: nothing forbids waiting; it is slow, not refused.

**2. A.** Taught in 'A prediction service', theory part 5: `features`, `model` and `answer` are measured inside `score()`; `app` comes from the middleware `TimeEachRequest`, which notes the time when the request reaches the app and adds the time when the answer starts to leave. The console's late-delivery tab shows this header, because it mounts the same app with its middleware.
*Why not the others:* B: the client cannot write into the server's answer; it measures the whole request on its own side. C: uvicorn's reading of the bytes happens before the app and is part of "outside". D: MLflow is not asked during a request; the model was loaded once at start.

**3. B.** Taught in 'Which model is the real one? A registry', theory part 8: each time the champion is loaded from the registry, `load_in_use()` writes the pointer file with the version, the run, the file, its SHA-256 and `confirmed_at`. When the registry does not answer, the file names the last champion seen, which the service loads after checking its SHA-256.
*Why not the others:* A: a file written once would not follow a moved `@champion`. C: predictions write nothing to the registry's folder. D: the file is written when the registry answers; when it is down, the file is read.

**4. B.** Taught in 'Numbers you can trust: tables and charts', theory part 5: the model "does not see the SQL or the database: it can only describe the result". A rule in a prompt is a request, though, so code also checks every number in the text against the table and removes sentences with a number that is not there (4 of 43 explanations held one).
*Why not the others:* A: the SQL is short, a few hundred characters. C: the same model writes the SQL. D: the same model, Qwen3-8B, writes both.

**5. C.** Taught in 'Numbers you can trust: tables and charts', theory parts 1 and 6: the public data set (Olist) ends there, with only 25 stray orders after August, so any period that touches those days is incomplete; the sanity check says so in the answer, and an unclear period gets a question back.
*Why not the others:* A: the drop is the end of the data, not of the shop; reporting it as real would be the "wrong number that looks right". B: the rest of 2018 is complete and answered normally. D: invented days are invented numbers.

**6. B.** Taught in 'Where the SQL goes wrong', theory part 8: on top of the product's context (`ctx-no-samples`, the data dictionary without sample rows) and three examples chosen by meaning (`shots-embed-3`), the repair hints won; they made more queries run and cannot break a question whose first query ran. The console's data tab runs exactly this product.
*Why not the others:* A: sample rows did nothing for their cost in 'The schema as context' and were left out, five examples lost questions in 'Examples that fit the question', and the product keeps three tries. C: a whole database does not fit into a prompt, and the model stayed Qwen3-8B. D: names alone were version one, which the data dictionary beat.

**7. A.** Taught in 'Examples that fit the question', theory part 3: each example is a `user` message with its question and an `assistant` message with its SQL in a code block, "as if the model had already answered it", the closest one last, right before the real question.
*Why not the others:* B: the order matters (the closest last), and the form is the answer's own form. C: the model cannot read the database; it only writes SQL. D: the examples are part of the same request.

**8. A.** Taught in 'A small pipeline: read, check, write', theory part 5: "Anything else is a bug: `main()` logs it with its traceback and raises it again, so the program still fails loudly." The console follows the same rule: a failure it does not expect becomes a 500 in the page and a traceback in its log, never silence.
*Why not the others:* B: writing half the rows hides a bug in the data. C: a bug fails the same way every time; retrying helps only with failures that pass. D: exit code 0 means success, so the scheduler would never know.

**9. D.** Taught in 'Hallucinations: measure and reduce', theory part 2: H/N = 8/50 = 16% counts answers with at least one unsupported statement; U/C = 4/67 ≈ 6% counts claims. One wrong claim among three makes a whole answer count, so the per-answer rate is higher.
*Why not the others:* A: each claim was counted once. B: claims were counted in every answer. C: the rates are shares, not counts; the two numbers measure different things.

**10. D.** Taught in 'ROC-AUC by hand', theory part 4: count the 3 × 3 = 9 pairs of one late and one on-time order. The late order with 0.131 beats all three on-time ones (3 pairs). The late orders with 0.100 and 0.091 each beat 0.067 and 0.063 but lose to 0.104 (2 pairs each). 3 + 2 + 2 = 7 of 9 pairs won: 7/9 ≈ 0.78, close to the model's 0.734 on the whole exam. These are the six real orders of this page's late-delivery tab.
*Why not the others:* A: 3/9 counts only the pairs of the first late order. B: 5/9 forgets that 0.091 beats 0.067 and 0.063. C: 6/9 counts the pair (0.100, 0.104) as won; 0.104 is higher, so it is lost.

### Answers: quiz after

**1. B.** Theory parts 2 and 3: the browser runs only the front end, the page and its script. The script sends the question with `fetch()`; the back end runs the product's own `answer()`, which asks the model server and runs the query as `orbit_reader`, and sends the trusted answer back as JSON. The script only draws it.
*Why not the others:* A: there is no JavaScript copy; the page writes nothing of its own about the numbers. C: the model only writes text; the safe tool runs the SQL. D: nothing is stored in the database; the console never writes.

**2. D.** Theory part 3: anything the browser knows, every user can read, including a password; anyone can change the script in their own browser, so a check written in the page is no check. The back end keeps the password in `.env`, runs every check in Python, and the model server and the database listen only on `127.0.0.1`.
*Why not the others:* A: a browser can send requests to any port it can reach. B: the problem is not the format but the secrets and the checks. C: the back end caches only the model's replies; speed is not the reason.

**3. B.** Theory part 5: FastAPI runs a plain `def` endpoint in a thread of its thread pool; while that thread waits for the model's server (network waiting lets go of the GIL), the event loop receives other requests, and the async `/predict` runs in it for its 6 ms. The 20 predictions took 11.68 ms, the same as without the data question.
*Why not the others:* A: everything ran on one computer, in one program. C: uvicorn runs one process here; the thread pool is inside it. D: the browser sends each request on its own; nothing waited.

**4. C.** Theory part 4: the console mounts the service's own FastAPI app; because Starlette runs only the top app's lifespan, the console enters the service's lifespan itself (champion, zip map, warm-up). So the same schema refuses a wrong order with 422, the same `score()` computes the inputs, and the same stamp and Server-Timing come back.
*Why not the others:* A: the page computes nothing; the model runs in the back end. B: a copy of `score()` would be a second place to forget a fix, and the skew the later page about training-serving skew warns about. D: one program and one port; no forwarding.

**5. D.** Theory part 5, and practice step 5: `require_llm()` asks the model server with a 1-second limit before any work, so the answer comes at once (13 to 20 ms for the handbook, 11 ms for the data tab), with the reason and the command to start the server. The late-delivery model runs inside the console, so that tab still answered (200 in 23 ms).
*Why not the others:* A: no part stops the program; failures become messages. B: without the quick check the model client would retry four times with growing pauses; with it, no waiting, and the message is precise. C: the handbook tab keeps no cache of answers.

**6. A.** Theory part 7: `innerHTML` reads text as HTML, so an `<img src=x onerror="...">` in a model's answer, a chunk or a database value would run as code with the page's rights (cross-site scripting). `textContent` shows the same characters as text. A test checks that the script contains no `innerHTML`.
*Why not the others:* B: speed is not the reason; both are fast for our texts. C: both handle UTF-8. D: screen readers read both; the danger is code, not reading.

**7. D.** Theory part 6: the store's own setup creates its extension and tables when they are missing, so the console first asks `to_regclass('handbook_chunks')` with a plain query. There was no table, so it read the index file; the file cannot filter during the search, so `StaffOnly` asks for every chunk, best first, and keeps the first 10 that staff may read. The status line names the store.
*Why not the others:* A: the console never writes. B: one missing store must not stop the tool; there is a second store. C: the staff filter is kept with the file too.

**8. A.** Theory part 8: the tests check that the files are served, that every `id` the script looks up is in the page, that every `/api/...` address it calls exists and that there is no `innerHTML`; every API answer was fetched and read as JSON. How the page looks and how keyboard and screen reader behave were not seen; practice step 3 is the first look.
*Why not the others:* B: no browser, with or without a screen, runs on our server. C: much of a page can be checked through its files and its API. D: the files were served and fetched, in the tests and in the measurement.

**9. A.** Theory part 8: handbook 1.83 s per answer (one model call), data 11.29 s (three model calls in a row: question back or not, SQL, explanation), late deliveries 11.68 ms (no language model at all).
*Why not the others:* B: swaps the two assistants; the data tab makes three model calls, the handbook one. C: milliseconds for a data answer is impossible with three model calls. D: the late-delivery model is a small logistic regression, not the language model.

**10. C.** Theory part 5: the reply cache keeps the model's reply to each request; at temperature 0 the same request gets the same reply, so the console takes it from the file (0.13 s instead of 11 s). The page says so, because a cached answer is not a fresh check of the model. `--fresh` makes the console ask again.
*Why not the others:* A: the model's speed does not change between questions. B: the query runs in the database every time; the cache holds the model's replies. D: the browser sent the request; the server answered from the cache.

### Answers: interview questions

#### 1. What should an internal tool for a data and machine learning team show, and why build it early?

- **What it shows:** the answer and where it comes from (sources, the query, the tables, the period), which model version answered (the stamp), how sure it is and what is unknown (a probability, filled-in values), what was checked and what failed, which parts work right now and why not, and how long things take. A number without its source cannot be defended; a prediction without its version cannot be traced.
- **For whom:** people who are not engineers, so plain words, one page, no terminal; and engineers, who use the same page to debug (the SQL, the chunks, the times).
- **Why early:** feedback from real users while mistakes are cheap; the problems of fitting the parts together (one slow, one down, different errors) appear while they are small; it grows a tab with each new part instead of becoming a pile of pages; and it is cheap when the parts exist: our console is three files and one Python module.
- **Our example:** Orbit's console, three tabs; it showed at once that the data tab takes 11 s and needs a waiting state, and that the handbook store had to fall back to the index file.

#### 2. What is the difference between the front end and the back end, and why should the browser not talk to the model or the database directly?

- **Front end:** what runs in the browser: HTML (content), CSS (look), JavaScript (behavior; sends requests with `fetch()`). **Back end:** the program on the server that does the work and answers in JSON. **API:** the agreed requests and answers between them.
- **Not directly, because:** secrets (the database password) would be in the page, readable by anyone; checks in the page can be changed by anyone, so the safe SQL tool, the read-only account, the number check and the staff filter must run on the server; the model server and the database stay closed (127.0.0.1); and one place changes when the product improves.
- **Our console:** one FastAPI program serves the page and the API; the browser never knows where the model or the database is.

#### 3. One tab calls a language model that takes 10 seconds. How do you keep the page and the server responsive?

- **Server:** never block the event loop. Either a plain `def` endpoint (FastAPI's thread pool: our data endpoint) or `async def` with a truly async client. Measured: 20 predictions took 11.68 ms while a data question waited 7.3 s. A blocking call inside `async def` would have frozen every request for those 7 seconds.
- **Fail fast:** check the model server with a short limit before the slow work (our 1-second check: 503 in 11 to 20 ms instead of several retries).
- **Page:** a waiting state with words and a clock, the button disabled (no second question), the time of each answer, the error in the page with its reason.
- **Further:** stream the answer word by word (the model server can), cache repeated requests (our 0.13 s), and for many users, more processes or a queue; limit the threads if the model server can handle only a few requests at once.

#### 4. How do you build an internal tool on top of existing services without duplicating their logic?

- Call the **same functions** (`RagPipeline.answer`, `answer()`), not a rewrite; **mount the same app** (the prediction service under `/api/delivery`), remembering that a mounted app's lifespan must be entered by hand; use the **same SQL text** inside a subquery instead of a second query.
- When a function lacks a setting the tool needs, add an **optional, backward-compatible** one (`repair_hints=None`), with the old tests still passing.
- Why: copies drift, and a fix made in one place is forgotten in the other; for a model, a second copy of the inputs is training-serving skew.
- Test the seams: a test that every address the page calls exists, and tests with fakes for every outside service.

#### 5. The page shows text written by a language model. What can go wrong, and how do you prevent it?

- **Cross-site scripting:** the model's text is input from outside, like anything a user types; it may contain HTML, by accident or because someone put it into a document the model reads (a prompt injection). Written with `innerHTML`, `<img src=x onerror="...">` runs as code with the page's rights.
- **Prevent:** build elements and fill them with `textContent`; never `innerHTML` with outside text; a test that fails if `innerHTML` appears; a Content Security Policy (a header that tells the browser which scripts it may run) as a second fence.
- **Also:** no secrets in the page; the model's numbers checked against the data before they are shown; label model text as model text.

#### 6. One part of the system is down. What should the tool do?

- **Start each part on its own:** a failure marks only that part *unavailable*, with its reason; the others start (our console started in 0.02 s with two parts down and the data tab working).
- **Say it, precisely:** a status per part, and requests to the broken part answered with 503 and a message that says what to do ("start the model server: the command"), not "Something went wrong" and not a crash (500).
- **Fail fast:** a quick health check with a short limit instead of a long series of retries.
- **Recover without a restart:** the next request tries again (our data part builds itself on the next question; the handbook works again as soon as the model server is back).
- **Keep the rest working:** the late-delivery tab answered in 23 ms while the model server was down.

<!-- nav:start -->
**Previous:** [120 · A prediction service](120-a-prediction-service.md) · **Next:** [122 · Online or batch?](122-online-or-batch.md) · [Phase 11: Ship the first model](README.md) · [Roadmap](../../ROADMAP.md)

**Next milestone:** *The assistant asks your own model about a delivery.* (The agent asks a model, in 42 iterations)
<!-- nav:end -->
