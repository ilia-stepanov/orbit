# 082 · Get data from an API

`DE` · `Build` · [Phase 08: The first pipeline](README.md) · 30 minutes

**Goal:** fetch one day of orders from another company's service instead of a file in a folder. A small server on our own computer plays that service: it hands out the orders as nested JSON, page by page, wants a password with every request, says "too many requests" when we ask too fast, and fails now and then. Our client fetches every page, waits and tries again when that may help, gives up with a clear message when it does not, keeps the password out of the code, and flattens the answer into the table that the pipeline of 'A small pipeline: read, check, write' already checks and stores.

**You will learn:** what an API and an endpoint are; how pagination works, the difference between page numbers and cursors, and why page numbers repeat or skip rows when new rows arrive during the fetch; what a rate limit is, what the answer 429 and its `Retry-After` header mean, and how a rate limit decides how long a fetch takes; how the retries, backoff, jitter and timeouts of 'A client that survives errors' carry over to a data pipeline, and which failures must not be retried; what a secret is and where it lives (an environment variable, the git-ignored `.env`), and where it must never be; how to flatten nested JSON into rows, and what gets lost or doubled on the way.

**Words you need first:**

- **Terminal:** the text window where you type commands. All commands on this page run in the project folder, `~/orbit`.
- **uv:** the tool that installs Python and the libraries the project needs; `uv run python ...` runs a Python file with them ('Setup and first LLM call').
- **Server and client:** a server is a program that waits for requests and answers them; a client is a program that sends requests ('Serve the model as an API').
- **HTTP and status code:** the rules for requests and answers on the web; every answer carries a three-digit status code, such as 200 (OK), 404 (not found) or 503 (unavailable right now) ('Serve the model as an API').
- **JSON:** a text format for data with names and values, such as `{"status": "delivered"}` ('Structured output').
- **The pipeline of 'A small pipeline: read, check, write':** our program [`orders_pipeline.py`](../../src/orbit/pipelines/orders_pipeline.py), which reads a day's file of orders (a **drop**), checks every row, and writes the good rows into Orbit's **data lake**, the folder `data/lake/`.

> **From Priya, head of the shop:** The order system of our shop is rented from another company, and from next month they stop leaving us a file every night. Instead they give us an API: our programs ask their service for the orders, a page at a time, with a key that proves it is us. Their service limits how often we may ask and is down now and then, and on those nights the reports must still be complete, and our key must never end up anywhere a stranger could read it. Please build the piece that fetches a whole day from them and hands it to Maya's pipeline as if it were the old file.

## How to use this page

Everything for this iteration is on this one page. Work from top to bottom, and do not look at the answers before you have answered.

| Step | What you do | Time |
|---|---|---|
| [Quiz before](#quiz-before) | Answer 10 questions about earlier iterations, then check them | 5 min |
| [Theory](#theory) | Read the ideas behind this iteration | 5 min |
| [Practice](#practice) | Start the partner's service, fetch a day, load it, break it on purpose, run the tests | 10 min |
| [Quiz after](#quiz-after) | Answer 10 questions about what you did, then check them | 5 min |
| [Interview questions](#interview-questions) | Answer two out loud, then compare with the model answers | 5 min |
| [Finish](#finish) | Write down your scores and what you measured, and save your work | 2 min |
| [Answers](#answers) | All the answers, at the end of the page | |

## Quiz before

All 10 questions come back to what earlier iterations taught. Most are about what a fetch from an API needs: the pipeline it feeds ('A small pipeline: read, check, write'), clients that retry ('A client that survives errors'), HTTP ('Serve the model as an API'), where a password lives ('Meet the data: load the shop into Postgres'), tables built from nested data ('Keys and normal forms'), indexes ('Indexes and query plans') and JSON ('Structured output'). Each one is marked *review* with the iteration it comes from. Write your answer on the **Your answer** line under each question, or run `uv run python scripts/quiz.py 082` to answer by clicking. Answer all 10 first, and only then check them in [Answers: quiz before](#answers-quiz-before) at the end of this page.

A few words used below: a **pipeline** is a program that fetches, checks and stores data again and again; an **exception** is Python's signal that something cannot go on; a **client** sends requests to a **server**, which answers them.

**1.** *(review: 'A small pipeline: read, check, write')* A colleague wraps the check of every row in `try: process(row)` and `except Exception: pass` (catch every kind of error and do nothing), "so that the pipeline never crashes". What is wrong with it?

- A. It swallows every error, bugs included: the run "succeeds", rows silently go missing, and nobody learns why. Catch the narrowest error you expect, where you know what to do with it, and let the rest travel up
- B. Nothing: a pipeline must never stop
- C. It makes the pipeline slower, which is the only problem
- D. `except Exception` catches nothing, because Python has no class called Exception

**Your answer:**

**2.** *(review: 'A small pipeline: read, check, write')* Which of these must never be written into a pipeline's log (its file of time-stamped lines about each run)?

- A. Passwords, keys and personal data such as names and addresses: a log is read by many people and kept for a long time
- B. The number of rows that came in and went out
- C. The reasons why rows were rejected, with their counts
- D. How many seconds the run took

**Your answer:**

**3.** *(review: 'A small pipeline: read, check, write')* Our pipeline is an ETL (it checks and cleans the data before storing it), but it never changes the drop file, and it keeps the rejected rows exactly as they came. Which idea of ELT (store the raw data first, transform it later) is that, and what does it buy?

- A. None: an ETL must delete its input after reading it
- B. Keeping the raw data: when a bug in the checks or the transform is found later, the stored raw data can be processed again, without asking the source for it a second time
- C. Speed: keeping the file makes the next run faster
- D. It lets the warehouse run the transform in SQL

**Your answer:**

**4.** *(review: 'A client that survives errors')* Each attempt of a request fails with a chance of 0.3 (3 in 10), and the failures do not depend on each other. About how likely is it that all 4 attempts fail?

- A. About 0.008 (8 in 1,000)
- B. About 0.09
- C. 0.3, the same as one attempt
- D. 1.2, so failure is certain

**Your answer:**

**5.** *(review: 'A client that survives errors')* `ModelClient` (the client of that page) never retries a request once the first pieces of a streamed answer (an answer sent in pieces while it is written) have arrived. Why?

- A. A streamed answer cannot fail once it has started
- B. httpx (the library that sends the requests) forbids retries of streams
- C. A retry would write a new answer from the start, and the person would see text twice
- D. Streams are always faster than retries

**Your answer:**

**6.** *(review: 'Serve the model as an API')* An HTTP request has a method, such as `GET` or `POST`. What is the difference between the two?

- A. `GET` is for small requests, `POST` for big ones
- B. `GET` is safe, `POST` is encrypted
- C. `GET` means "give me something" (a page, a list) and carries no body; `POST` means "here is some data, work on it" and carries the data in its body
- D. There is none: servers treat them the same

**Your answer:**

**7.** *(review: 'Meet the data: load the shop into Postgres')* The project keeps a file `.env.example` in git, and the real file `.env` only on the server (it is listed in `.gitignore`, the list of files git must skip). Why both?

- A. `.env.example` is a backup of `.env`, in case the server breaks
- B. Git cannot store files whose name starts with a dot
- C. Docker reads `.env.example` and the programs read `.env`
- D. `.env` holds the real passwords, which must never go into git; `.env.example` has the same names with placeholder values, so a new person knows what to fill in

**Your answer:**

**8.** *(review: 'Keys and normal forms')* A table has one row per order item, with the key (`order_id`, `order_item_id`), and also the column `customer_city`, which depends only on `order_id` (every item of one order has the same city). Which rule does that break?

- A. First normal form: a cell holds a list
- B. Second normal form: a column outside the key depends on only part of the key (a partial dependency), so the city is written again on every item of the order
- C. Third normal form: the city depends on the item's price
- D. None: a table may repeat any value it likes

**Your answer:**

**9.** *(review: 'Indexes and query plans')* `order_items` has a B-tree index (a sorted list of a column's values that points to the rows) on `order_id`. A query asks for `WHERE order_id > 'f00' ORDER BY order_id LIMIT 100`. What can PostgreSQL do?

- A. Nothing useful: an index only helps with `=`
- B. It must read the whole table and sort it, because of the ORDER BY
- C. It must read the 100 rows first and then the index
- D. Go into the index at `'f00'`, read the next 100 entries in their sorted order, and stop: it reads a few pages, however big the table is

**Your answer:**

**10.** *(review: 'Structured output')* In the JSON `{"id": "o1", "items": [{"price": 58.9}, {"price": 5.0}]}`, what is the value of `items`?

- A. A string (text in double quotes)
- B. A number
- C. An object (named fields in curly brackets)
- D. An array (a list, in square brackets) of two objects

**Your answer:**

**Done?** Check yourself in [Answers: quiz before](#answers-quiz-before), then come back and read the theory.

## Theory

What an API is, how it hands out a long list, how it protects itself, how a client survives its failures, where the password lives, and how nested data becomes a table. Every new word is explained the first time it appears.

### 1. APIs: data that you ask for

The pipeline of 'A small pipeline: read, check, write' waited for a file in a folder. Much data does not arrive that way. It sits in another company's system, and you ask that system for it. The menu of what you may ask, and what you get back, is an **API** (application programming interface: the requests one program may send to another, and the answers it returns). Think of a restaurant: you do not walk into the kitchen; you order from the menu, and the waiter brings what you ordered. Payment services, shop systems, weather services and advertising platforms all hand out their data through APIs.

Most APIs speak HTTP, the language of 'Serve the model as an API'. One address of an API is an **endpoint**: our partner has `/v1/orders` (the orders) and `/health` (is the service up?). A request for data usually uses the method `GET` ("give me something"), and says what it wants in **query parameters**, the part of the address after the `?`, as `name=value` pairs joined by `&`:

```
GET /v1/orders?day=2018-08-02&limit=50
X-API-Key: demo-key-082
```

`day=2018-08-02` asks for the orders of that day, `limit=50` for at most 50 of them. The second line is a **header**, a short note sent with the request; this one carries the password (part 5). The answer comes back as JSON with a status code, as in 'Serve the model as an API'.

In Orbit the service is played by a small server on our own computer, [`partner_api.py`](../../src/orbit/pipelines/partner_api.py), built with **FastAPI** (the Python library for web servers of 'Serve the model as an API') from the shop's real orders in `data/raw/olist/` (the Olist files, Kaggle, license CC BY-NC-SA 4.0, confirmed in 'Meet the data: load the shop into Postgres'). It needs no database. It behaves the way real services do, on purpose, and each of its habits is a part of this theory.

### 2. Pagination: a long list in pages

The partner has 302 orders for 2 August 2018. It could send them all in one answer, but a service with millions of rows cannot: one answer that big takes long to build, long to send, and much memory on both sides. So APIs hand out long lists in **pages**, a limited number of rows per request (at most 100 for our partner), and the client asks again for the next page until there is none. This is **pagination**. There are two common ways to say "the next page".

**Page numbers (offset pagination).** The client asks for `page=1`, `page=2`, `page=3`. The server skips `(page − 1) × limit` rows and sends the next `limit` rows. The number of rows skipped is the **offset**: page 3 with a limit of 50 skips (3 − 1) × 50 = 100 rows and sends rows 101 to 150. It is easy to understand and lets you jump to any page, like the page numbers of a book.

**Cursors (keyset pagination).** With each page, the server sends a **cursor**: a bookmark that names the last row of the page. The client sends it back to get the rows after that row. Our partner sorts the orders newest first, by purchase time and then by order id, and the cursor holds the time and id of the last order sent. "The next page" means "the orders older than this one". The client must treat the cursor as an **opaque** text (a text whose inside it does not read or build itself): only the server knows what it means, and may change it. Ours is the time and id packed with **base64** (a way to write any bytes with letters and digits, safe inside an address).

**The trap of page numbers: rows that move while you read.** A page number does not name rows; it names a position in a list. If the list changes between two requests, the positions change under you. Our partner lists the newest orders first, so a new order goes to the top and pushes every other order one place down:

```
before page 1:   A  B  C  D  E  F      page 1 (limit 3) = A B C
a new order N arrives at the top
before page 2:   N  A  B  C  D  E  F   page 2 = skip 3, send C D E    <- C comes a second time
```

C comes twice, and N is never seen in this fetch. The opposite happens when rows leave the list (an order is deleted, or no longer matches a filter): every later row moves one place up, and one row is **skipped**, silently. Skips are worse than repeats: a repeat can be seen and removed, a skipped row is missing and nothing says so. A cursor does not have this problem: "older than C" means the same rows whatever arrives at the top.

We measured it. The partner can hold back its 10 newest orders at the start and let one "arrive" after each page it serves (`PARTNER_ARRIVALS=10`). With pages of 50:

| Way of paging | Pages | Orders received | Came twice | Unique orders |
|---|---|---|---|---|
| Page numbers (`--mode page`) | 6 | 297 | **5** | 292 |
| Cursor (`--mode cursor`, the default) | 6 | 292 | 0 | 292 |

Five orders came twice with page numbers, one for each order that arrived after page 1. Our client drops an order whose id it has already seen and logs a WARNING, so the drop file was right in both cases; without that guard, the pipeline of 'A small pipeline' would have stored the items of those five orders twice, because its rules check single rows and know nothing of repeats. Neither fetch saw the orders that arrived during it: those are newer than the moment the fetch started, and belong to the next fetch (part 7).

**Two more reasons to prefer cursors.** In the database behind the API, page numbers become `OFFSET 100000 LIMIT 50`: the database reads 100,050 rows and throws away 100,000, so deep pages get slower and slower. A cursor becomes `WHERE (time, id) < (...) ORDER BY time DESC, id DESC LIMIT 50`, which a B-tree index on (time, id) answers by reading about 50 rows, however deep the page ('Indexes and query plans'). And the sort needs a **tie-breaker**, a unique column at the end (the id): two orders bought in the same second must always come in the same order, or a bookmark between them would be ambiguous ('SELECT and the order of execution'). The price of cursors: you cannot jump to page 40; you must walk the pages in order.

**How do you know you are on the last page?** Each API says it its own way: our partner sends `"next_cursor": null` (or `"has_more": false` with page numbers); others send an empty page, a link header, or a total count. Read the API's documentation and follow exactly that signal. A trap: "a page shorter than the limit is the last one" fails when the last page is exactly full (300 orders in pages of 50), and some APIs return short pages in the middle. A guard against a server that loops: our client stops with an error if the same cursor comes back twice, and after 10,000 pages.

### 3. Rate limits: the service protects itself

A service shared by many clients cannot let one of them send thousands of requests a second. It sets a **rate limit**: the most requests a client may send in a given time. Our partner allows each key 3 requests per second. Over the limit, it answers **429 Too Many Requests** with the header **`Retry-After: 1`**: "come back in 1 second". (`Retry-After` holds whole seconds, or a date; our partner rounds up, so it never asks for less time than needed.)

Two common ways to count:

- **Fixed window** (ours): the first request opens a window of one second; the first 3 requests in it pass, the rest get 429 until the window ends. Simple, but a client can send 3 requests at the end of one window and 3 at the start of the next, 6 in a moment.
- **Token bucket**: a bucket holds tokens, which drip in at a steady rate (3 per second) up to a maximum (the **burst**, say 10). Each request takes one token; an empty bucket means 429. Short bursts pass, and the long-run rate stays at 3 per second. Many large services work this way, and some tell the client how much is left in headers such as `X-RateLimit-Remaining`.

**The rate limit decides how long a fetch takes.** We fetched the 7 pages of 2 August, 7 times each (median of 7 runs):

| The partner's settings | Requests per fetch | 429 answers per fetch | Time of a fetch |
|---|---|---|---|
| No rate limit (`PARTNER_RATE_LIMIT=0`) | 7 | 0 | **0.06 s** |
| 3 requests per second (the default) | 9 or 10 | 2 or 3 | **2.07 s** |

About 35 times longer, and nearly all of it is waiting: each 429 cost exactly 1.00 s, the `Retry-After`. Seven requests at 3 per second need at least three windows (3 + 3 + 1), so about 2 seconds is the least the partner allows; the network and the server took 0.06 s of it. A good client therefore does not try to be faster than the limit. It respects `Retry-After`, and a careful one paces itself (sends at most 3 requests per second on its own) so that it never meets a 429. For a nightly job that runs while everyone sleeps, a few seconds do not matter; for a backfill of three years (1,000 days), 2 seconds per day is 2,000 seconds, about 35 minutes, and a limit like that must be planned for.

### 4. Retries, backoff and timeouts: the client of 'A client that survives errors', for data

'A client that survives errors' built `ModelClient` for the language model, and taught the ideas this client reuses. A short reminder, with what is different here:

- **Transient or permanent?** A failure that may pass on its own (**transient**: 429, 500, 502, 503, 504, a timeout, a broken connection) is worth a **retry**, sending the same request again. A failure that will not pass (**permanent**: 400 bad request, 401 wrong key, 404 not found) is not: the same request gets the same "no". Our client stops at once on 401: we saw it make exactly one attempt with a wrong key.
- **Exponential backoff with full jitter.** Before retry n, wait a random time between 0 and min(cap, base × 2^(n−1)). Read it as: "the upper limit doubles with every retry, until it reaches the cap, and the wait is drawn at random below it". With our base of 0.5 s and cap of 8 s, the limits before retries 1, 2, 3 and 4 are min(8, 0.5 × 1) = 0.5, then 1, 2 and 4 seconds. The random part (the **jitter**) keeps clients that failed together from coming back together.
- **Never sooner than the server asked.** The wait is the longer of the backoff and `Retry-After`. That is why every 429 above cost exactly 1.00 s: the backoff before a first retry is at most 0.5 s, and `Retry-After` asked for 1.
- **Timeouts** limit one request: 3 s to connect, 10 s of silence while reading. A page of 50 orders arrives in milliseconds, so 10 s of silence means something is wrong. A **deadline** of 60 s limits all the attempts at one page together.
- **Give up cleanly.** After 5 attempts at one page, the client raises `ApiUnavailable`, which says how many attempts it made and what the last error was, and the program ends with exit code 1. A night with a broken partner must end in a clear failure that someone sees in the morning, not in a hang or a half-empty table.

The code reuses the pieces of [`src/orbit/llm/client.py`](../../src/orbit/llm/client.py) instead of copying them: the list of status codes worth a retry (`RETRY_STATUS`), the connection errors worth a retry (`RETRY_ERRORS`), the backoff (`RetryPolicy`), and the reading of `Retry-After`. Only the loop is written again, for `GET`, because it counts what it meets for the log.

**Is a retry safe here?** 'A client that survives errors' asked whether a request is **idempotent**: doing it twice has the same effect as once. Reading a page is: a `GET` changes nothing on the partner's side, so a retry after a timeout can do no harm. (Sending data to an API, such as creating an order, is not, and needs the idempotency key of that page.)

**Two habits that keep a fetch honest.**

- **Write only when everything has arrived.** Our client keeps the pages in memory and writes its files only after the last page. A fetch that gives up on page 5 writes nothing, so a half day can never be loaded as if it were complete: the same rule as "all checks before the first write" in 'A small pipeline'. For a fetch too big for memory, pages go into a temporary folder that is renamed when the fetch is complete ('Idempotency: safe to run twice' teaches that trick).
- **Repeatable failures.** The partner can fail at random with 503 (`PARTNER_FAIL_RATE=0.2`: 2 requests in 10), from a random number generator started with a fixed **seed** (`PARTNER_SEED=82`). The same server, asked the same way, fails at the same requests: two batches of 7 fetches met 1, 3, 2, 1, 4, 0 and 2 failures, both times. So a test of the retries is repeatable, as in 'Randomness you can repeat'. With 2 failures in 10 and the rate limit on, a fetch met 13 failures and 18 rate-limit answers in 80 requests over its 7 runs, still delivered all 302 orders every time, and took 3.49 s (median of 7 runs, 2.07 to 5.58 s).

### 5. Secrets: the key stays out of the code

A **secret** is a value that gives access: a password, an API key, a token. Whoever holds our partner's key can read our orders, and, with many APIs, change things or spend our money. The partner's server checks the key in the header `X-API-Key` of every request and answers **401 Unauthorized** without it. Where the key may be, and where it may not:

| Place | OK? | Why |
|---|---|---|
| In the code (`API_KEY = "sk-..."`) | **Never** | The code goes into git, and git keeps every version forever: a key in any old commit is readable by everyone who can read the repository, today and later |
| In the address (`?api_key=...`) | **Never** | Addresses are written into access logs, browser histories and proxies (programs in between). Our partner's server writes every address into its log: try it in the practice |
| In a log line or an error message | **Never** | Logs are read by many and kept long ('A small pipeline'). Our client's messages name the variable, never its value |
| In an **environment variable** | Yes | A named value that a program gets from the shell that starts it, such as `PARTNER_API_KEY=...`. It lives in the program's memory, not in a file in git |
| In the file `.env` | Yes, if git-ignored | The file of settings and secrets of 'Meet the data: load the shop into Postgres'. It is listed in `.gitignore`, so it never leaves the server; `.env.example`, in git, lists the names with placeholder values |
| In a **secret manager** | Best, later | A service that stores secrets, hands each program only the ones it needs, records who read them, and can change them (HashiCorp Vault, the secret stores of the clouds). The platform phases use one |

Our client reads the key the same way `connect()` reads the database password in `src/orbit/data/shop_db.py`: from the environment variable `PARTNER_API_KEY`, or from a line `PARTNER_API_KEY=...` in `.env`, and a variable set in the shell wins over the file. On this page the key is given on the command line (`PARTNER_API_KEY=demo-key-082 uv run ...`): a made-up key for a made-up partner, so nothing is lost if it is seen. A real key goes into `.env`, and the commands stay the same without the first part. (The word in front of a command sets the variable for that one command only. It is also kept in the shell's history file, which is one more reason why real keys go into `.env`.)

**When a key leaks** (it was committed, printed in a log, pasted into a chat): **rotate** it. Ask the partner for a new key, switch the programs to it, and make the old one stop working. Deleting the file in the next commit does not help: the old commit still holds the key.

Two more habits: give each program its own key with only the rights it needs (**least privilege**: our fetch only reads, so its key should only read), so that a leaked key does little harm and can be rotated alone. And on the server side, compare keys with `secrets.compare_digest()`, which takes the same time however many first letters match, so that a stranger cannot guess a key letter by letter by timing the answers (our partner does).

### 6. Nested JSON, and how to flatten it

The partner sends an order as **nested JSON**: objects and lists inside an object. One order of 2 August, shortened:

```json
{"id": "826781a8...", "status": "delivered", "purchased_at": "2018-08-02T23:15:49-03:00",
 "customer": {"id": "8d8e4f79...", "city": "itaquaquecetuba", "state": "SP"},
 "items": [{"line": 1, "product_id": "cd46fbff...", "seller_id": "d9bd9481...",
            "price": 151.56, "freight": 8.32}]}
```

The customer is an object inside the order, and the items are a list of objects inside it. The pipeline wants a flat table: one value per cell, the nine columns of a drop file. Turning nested data into such rows is called **flattening**. Two moves do it:

- **An object inside an object becomes columns.** `customer.id` becomes a column of its own (ours is named `customer_id`). This changes nothing about how many rows there are.
- **A list inside an object becomes rows.** Each item of `items` becomes one row, and the order's own fields (id, status, time, customer) are copied onto every one of its rows. This is often called **explode** (one row bursts into several). It changes the **grain** of the table (what one row stands for, 'Joins and their traps'): from one row per order to one row per item. This is first normal form at work ('Keys and normal forms': a cell holds one value, not a list); the copied order fields are the partial dependency of second normal form, which is fine for a file that is only read.

On 2 August: **302 orders** became **336 rows**, one per item, the same number of items the shop's database has for that day.

**What can go wrong when flattening:**

- **Empty lists disappear.** An order with no items explodes into zero rows, like an order with no partner in an inner join. On 2 August, **3 orders** had no items (2 `unavailable`, 1 `canceled`), so they are not in the drop file. That is right for a table of items (there is no item to describe), but a count of orders made from that table would be 3 short. Our client counts them in its log line (`without_items=3`), and keeps them in a second file (below). pandas' `json_normalize` (pandas' ready-made flattener) drops them the same way.
- **Two lists in one object multiply.** If an order carried a list of 3 items and a list of 2 payments, exploding both into one table gives 3 × 2 = 6 rows, and a sum of prices over them counts each item twice: the fan-out of 'Joins and their traps'. Explode each list into its own table (items, payments), each keyed by the order id.
- **Names and types.** The partner's names are not ours: `id` is our `order_id`, `line` our `order_item_id`, `freight` our `freight_value`. The **mapping** (which field becomes which column) is written once, in `flatten()`. Prices arrive as JSON numbers, which most programs read as floating-point numbers (`float`), where 0.1 + 0.2 is 0.30000000000000004. Our client reads them as exact decimals: `response.json(parse_float=Decimal)` tells Python's JSON reader to turn every number with a decimal point into a `Decimal`. Times arrive in ISO 8601 with their distance from UTC (`2018-08-02T23:15:49-03:00`, 'Time, dates and missing days'); the client converts them to the shop's clock and the format of the drop files (`2018-08-02 23:15:49`), so that the rule `wrong_day` of the pipeline compares like with like.
- **Missing fields.** A field that is not there becomes an empty cell, not a crash. Flattening does not judge the data; the rules of `validate_row()` in 'A small pipeline' do (`missing:customer_id`). The checks stay in one place.

The fields we do not need in the drop (the customer's city and state) are not thrown away. The client also writes the answer as it came, one order per line, as **JSON Lines** (a file with one JSON object per line): `orders_2018-08-02.jsonl`, 302 lines, the 3 orders without items included. If the mapping had a bug, or a later page wants the city, the orders can be flattened again without asking the partner: the ELT idea of keeping the raw data, from 'A small pipeline'.

### 7. Where the result goes, and what comes next

```
data/drops/orders_api/orders_2018-08-02.csv     the flat table: a drop file, same nine columns
data/drops/orders_api/orders_2018-08-02.jsonl   the answer as it came, one order per line
data/logs/orders_api.log                        the log of every fetch
```

The drop file has exactly the columns and the name pattern (`orders_YYYY-MM-DD.csv`) of the files of 'A small pipeline', so its `run` takes it unchanged, and adds the good rows to `data/lake/orders/orders.csv`. `fetch 2018-08-02 --load` does both in one command. The API's drops have their own folder, `data/drops/orders_api/`, next to the old `data/drops/orders/`: one folder per source, so the two never overwrite each other. (We fetch 2 August because the drop of 'A small pipeline' holds 1 August: both come from the same shop, and loading the same day from both sources would store its orders twice.)

What this first version does not do yet:

- **New orders that arrive during the fetch** are left for the next fetch. A real nightly job fetches a day after it has ended (at two in the morning, the day before is complete), or asks for "everything changed since my last fetch" with a parameter such as `updated_since` (the time of the newest row it has, called a **high-water mark**), and removes the repeats. Our partner only offers whole days.
- **Running it twice loads the day twice**, as in 'A small pipeline': 'Idempotency: safe to run twice' fixes that for both sources.
- **Somebody has to start it**: 'Run it every night: cron'.
- **One request at a time.** Fetching several days side by side (with the async code of 'A client that survives errors') would only meet the rate limit sooner: the limit is per key, not per connection.

### Key terms

| Term | Meaning |
|---|---|
| **API** | Application programming interface: the requests one program may send to another, and the answers it returns |
| **Endpoint** | One address of an API, such as /v1/orders |
| **Query parameter** | A name=value pair in the address after the ?, such as ?day=2018-08-02&limit=50 |
| **Pagination** | Handing out a long list in pages, one page per request |
| **Offset (page-number) pagination** | Asking for page 1, 2, 3; the server skips (page − 1) × limit rows. Rows that arrive or leave during the fetch make it repeat or skip rows |
| **Cursor (keyset) pagination** | Each page carries a bookmark naming its last row; the next request asks for the rows after it, so new rows cannot shift the pages |
| **Opaque cursor** | A cursor the client sends back unchanged without reading or building it; only the server knows its meaning |
| **Rate limit** | The most requests a client may send in a given time |
| **429 Too Many Requests** | The answer of a service to a client over its rate limit, often with Retry-After |
| **Retry-After** | A header in which the server says how many seconds to wait before trying again |
| **Fixed window / token bucket** | Two ways to count for a rate limit: so many requests per window of time / tokens that drip in at a steady rate, one taken per request, allowing short bursts |
| **Retry, backoff, jitter** | Sending a failed request again / waiting longer before each retry / a random part of each wait (from 'A client that survives errors') |
| **Secret** | A value that gives access, such as a password or an API key; never in code, addresses, logs or git |
| **API key** | A long secret text that a client sends with every request to prove who it is |
| **Environment variable** | A named value that a program gets from the shell that starts it, such as PARTNER_API_KEY |
| **Rotate a key** | Replace a key with a new one and make the old one stop working, for example after a leak |
| **Least privilege** | Giving each program only the rights it needs, so a leak does little harm |
| **Nested JSON** | JSON with objects and lists inside objects, such as an order with its customer and its list of items |
| **Flatten** | Turn nested data into a flat table: inner objects become columns, inner lists become rows |
| **Explode** | Turn one row with a list into one row per element of the list, copying the other fields |
| **JSON Lines** | A file with one JSON object per line |
| **High-water mark** | The time (or id) of the newest row already fetched; the next fetch asks only for what is newer |

### Common mistakes

- Page numbers on a list that changes during the fetch, sorted newest first: rows repeat, and rows that leave the list make others be skipped silently.
- Stopping at "a page shorter than the limit" instead of the API's own signal for the last page.
- No guard against a server that sends the same cursor forever.
- Retrying 401 or 400: the same request gets the same "no", and a wrong key may get locked out.
- Retrying 429 at once, or after a fixed short wait, instead of waiting at least `Retry-After`.
- No timeout: one silent request hangs the nightly job until somebody notices.
- Retrying forever instead of giving up after a fixed number of attempts with a clear error and a non-zero exit code.
- Writing the pages as they come, so a fetch that fails on page 5 leaves four pages that look like a whole day.
- The key in the code, in the address, in a log line or in an error message. Deleting it in the next commit instead of rotating it.
- Committing `.env`, or one key shared by every program.
- Flattening that silently drops the orders with empty lists, or explodes two lists into one table and doubles every sum.
- Reading money from JSON as `float`.
- Throwing away the raw answer, so that a bug in the mapping means asking the partner for everything again.

### Read more

- AWS Builders' Library, [*Timeouts, retries, and backoff with jitter*](https://aws.amazon.com/builders-library/timeouts-retries-and-backoff-with-jitter/): why every retry needs a limit, a backoff and jitter, by the people who run one of the biggest APIs.
- Slack Engineering, [*Evolving API Pagination at Slack*](https://slack.engineering/evolving-api-pagination-at-slack/): why a large service moved from page numbers to cursors.
- RFC 6585, [*Additional HTTP Status Codes*](https://www.rfc-editor.org/rfc/rfc6585): the definition of 429, and RFC 9110, [*Retry-After*](https://www.rfc-editor.org/rfc/rfc9110#field.retry-after): seconds or a date.
- httpx docs, [*Timeouts*](https://www.python-httpx.org/advanced/timeouts/): the four timeouts and their default of 5 seconds.
- FastAPI docs, [*Header Parameters*](https://fastapi.tiangolo.com/tutorial/header-params/): how `x_api_key` in Python becomes the header `X-API-Key`.
- [*The Twelve-Factor App: Config*](https://12factor.net/config): keep settings and secrets in the environment, not in the code.
- Python docs, [*secrets*](https://docs.python.org/3/library/secrets.html): making keys and comparing them with `compare_digest`.
- pandas docs, [*json_normalize*](https://pandas.pydata.org/docs/reference/api/pandas.json_normalize.html): pandas' flattener, with `record_path` for a list and `meta` for the fields to copy.
- The paper of this phase: Sergey Melnik and others, [*Dremel: Interactive Analysis of Web-Scale Datasets*](https://research.google/pubs/dremel-interactive-analysis-of-web-scale-datasets-2/) (VLDB 2010). It stores nested records like our orders column by column without flattening them: 'Inside a Parquet file' shows how.

## Practice

Everything runs in two **terminals** (text windows where you type commands), both in the project folder: `cd ~/orbit`. One runs the partner's server, the other the client. No graphics card and no database are needed. The server reads the shop's CSV files in `data/raw/olist/` (if that folder is empty, `uv run python -m orbit.data.olist` downloads them, as in 'Meet the data: load the shop into Postgres').

**A note on the port** (the numbered door at which a server listens, 'Serve the model as an API'): the commands use port **8000**, the client's default. If 8000 is taken, for example by the model server, use another one, such as 8082, in the server's command, and add `--base-url http://127.0.0.1:8082` to every client command. We ran everything on 8082, because the server is shared.

### 1. Start the partner's service (2 min)

The stand-in partner is [`src/orbit/pipelines/partner_api.py`](../../src/orbit/pipelines/partner_api.py). In the first terminal:

```bash
PARTNER_API_KEY=demo-key-082 uv run uvicorn orbit.pipelines.partner_api:app_from_env --factory --port 8000
```

- `PARTNER_API_KEY=demo-key-082` sets an **environment variable** (a named value the program gets from the shell) for this one command: the key the server will demand. A made-up key, so it may be seen.
- `uvicorn` is the program that runs a FastAPI server; `--factory` tells it that `app_from_env` is a function that builds the server (it reads the settings from the environment first); `--port 8000` is the door.

Leave it running: every request will add a line here. In the second terminal, ask it three things:

```bash
curl -s http://127.0.0.1:8000/health
curl -s "http://127.0.0.1:8000/v1/orders?day=2018-08-02&limit=1"
curl -s "http://127.0.0.1:8000/v1/orders?day=2018-08-02&limit=1" -H "X-API-Key: demo-key-082"
```

(`curl` sends one HTTP request from the terminal; `-s` hides its progress bar; `-H` adds a header.) What we got: `{"status":"ok"}`, then `{"error":{"message":"missing or wrong API key (send it in the X-API-Key header)"}}` with status 401, then one order, with its customer and its list of items inside, and a `next_cursor`, the bookmark for the next page:

```
{"data":[{"id":"826781a83e7fab9989e0882180d2adc2","status":"delivered","purchased_at":"2018-08-02T23:15:49-03:00",
"customer":{"id":"8d8e4f7961914580fefe9e4ccb4df76f","city":"itaquaquecetuba","state":"SP"},"items":[{"line":1,
"product_id":"cd46fbff1f4a0d9b923f70e332add4b5","seller_id":"d9bd94811c3338dceb4181f3dbc0c73e","price":151.56,
"freight":8.32}]}],"next_cursor":"WyIyMDE4LTA4LTAzVDAyOjE1OjQ5KzAwOjAwIiwgIjgyNjc4MWE4M2U3ZmFiOTk4OWUwODgyMTgwZDJhZGMyIl0="}
```

The third request took 0.93 s (measured with curl's `-w "%{time_total}"`), because the first request for a day on a fresh server reads the shop's CSV files once for that day and keeps the orders in memory.

### 2. Fetch every page (2 min)

The client is [`src/orbit/pipelines/orders_api.py`](../../src/orbit/pipelines/orders_api.py). Open it and read `get_page()` (the retry loop: compare it with `ModelClient.post()` in `src/orbit/llm/client.py`), `fetch_day()` (the loop over the pages) and `flatten()` (one row per item, with the mapping in its docstring). Then run it:

```bash
PARTNER_API_KEY=demo-key-082 uv run python -m orbit.pipelines.orders_api fetch 2018-08-02
echo "exit code: $?"
```

(`$?` holds the **exit code** of the last command: 0 for success.) What we got:

```
INFO orbit.pipelines.orders_api fetch start: day=2018-08-02 base_url=http://127.0.0.1:8082 mode=cursor
INFO orbit.pipelines.orders_api attempt 1 failed (429 rate limit: at most 3 requests per 1 s); retrying in 1.00 s
INFO orbit.pipelines.orders_api attempt 1 failed (429 rate limit: at most 3 requests per 1 s); retrying in 1.00 s
INFO orbit.pipelines.orders_api fetch done: day=2018-08-02 pages=7 orders=302 rows=336 without_items=3 repeats=0 requests=9 retries=2 answers=[200=7, 429=2] waited=2.00 seconds=2.06
INFO orbit.pipelines.orders_api drop written: .../data/drops/orders_api/orders_2018-08-02.csv
exit code: 0
```

Seven pages, two of them first refused with 429 and fetched after the 1 second the server asked for; 302 orders became 336 rows, and 3 orders had no items. In the server's terminal, each request has a line with its full address and its status: the cursor is in the address, and the key is not. Look at the two files:

```bash
head -2 data/drops/orders_api/orders_2018-08-02.csv
wc -l data/drops/orders_api/orders_2018-08-02.csv data/drops/orders_api/orders_2018-08-02.jsonl
grep '"items": \[\]' data/drops/orders_api/orders_2018-08-02.jsonl | cut -c1-90
```

The drop file has the header of 'A small pipeline' and 337 lines (336 rows and the header); the JSON Lines file has 302 lines, one per order. `grep` finds the three orders with an empty list of items, and `cut -c1-90` shows the first 90 characters of each. Note the price `119.0` on one row: the JSON number lost its second zero on the way, and the pipeline's transform writes it back as `119.00`.

### 3. Load it into the lake (1 min)

```bash
uv run python -m orbit.pipelines.orders_pipeline run data/drops/orders_api/orders_2018-08-02.csv
```

```
INFO orbit.pipelines.orders_pipeline run done: file=orders_2018-08-02.csv day=2018-08-02 in=336 good=336 rejected=0 seconds=0.011
```

The pipeline of 'A small pipeline' took the API's drop like any other: 336 rows in, 336 good (these are real rows, without the made-up broken ones of 1 August), added to `data/lake/orders/orders.csv`. (With the code as it is after 'Idempotency: safe to run twice', they go into a folder of their own day instead, `data/lake/orders/day=2018-08-02/`, and the log line ends with `mode=replace`.) Next time, `fetch 2018-08-02 --load` does the fetch and the load in one command. Do not run the load twice: it would store the day twice ('Idempotency: safe to run twice').

### 4. Break it on purpose (4 min)

**Random failures.** Stop the server (Ctrl+C in its terminal) and start it again with 2 failures in 10 requests:

```bash
PARTNER_API_KEY=demo-key-082 PARTNER_FAIL_RATE=0.2 uv run uvicorn orbit.pipelines.partner_api:app_from_env --factory --port 8000
```

Then fetch the day 7 times and print what each fetch met (the files go into a temporary folder, deleted afterwards):

```bash
PARTNER_API_KEY=demo-key-082 uv run python -c "
import statistics, tempfile
from datetime import date
from pathlib import Path
from orbit.pipelines.orders_api import OrdersApiClient, api_key_from_env, fetch

client = OrdersApiClient(api_key=api_key_from_env(), base_url='http://127.0.0.1:8000')
times = []
for run in range(7):
    with tempfile.TemporaryDirectory() as drops:  # a fresh folder, deleted afterwards
        stats = fetch(date(2018, 8, 2), client, Path(drops)).stats
    times.append(stats.seconds)
    print(f'run {run + 1}: pages={stats.pages} orders={stats.orders} requests={stats.requests} '
          f'retries={stats.retries} answers={dict(stats.statuses)} {stats.seconds:.2f} s')
print(f'median of 7 runs: {statistics.median(times):.2f} s')
" 2>/dev/null
```

(`2>/dev/null` hides the log lines, which go to the error channel of the terminal.) What we got, after one request to load the day:

```
run 1: pages=7 orders=302 requests=10 retries=3 answers={200: 7, 429: 2, 503: 1} 2.14 s
run 2: pages=7 orders=302 requests=13 retries=6 answers={200: 7, 429: 3, 503: 3} 5.53 s
run 3: pages=7 orders=302 requests=12 retries=5 answers={503: 2, 429: 3, 200: 7} 3.49 s
run 4: pages=7 orders=302 requests=10 retries=3 answers={200: 7, 429: 2, 503: 1} 2.23 s
run 5: pages=7 orders=302 requests=14 retries=7 answers={429: 3, 200: 7, 503: 4} 5.58 s
run 6: pages=7 orders=302 requests=9 retries=2 answers={200: 7, 429: 2} 2.07 s
run 7: pages=7 orders=302 requests=12 retries=5 answers={200: 7, 429: 3, 503: 2} 3.91 s
median of 7 runs: 3.49 s
```

Every fetch delivered all 302 orders. A fresh server with the same seed failed at the same requests again (1, 3, 2, 1, 4, 0, 2 failures); the times differ a little between batches, because the client's jitter is random. The same snippet against a server started with `PARTNER_FAIL_RATE=0` gave a median of 2.07 s, and with `PARTNER_RATE_LIMIT=0` 0.06 s (7 runs each).

**A partner that is down.** Restart the server with `PARTNER_FAIL_RATE=1` (every request fails), and fetch:

```
INFO ... attempt 1 failed (503 temporarily unavailable, try again); retrying in 0.16 s
INFO ... attempt 2 failed (503 temporarily unavailable, try again); retrying in 0.34 s
INFO ... attempt 3 failed (503 temporarily unavailable, try again); retrying in 1.48 s
INFO ... attempt 4 failed (503 temporarily unavailable, try again); retrying in 1.23 s
ERROR ... fetch failed: gave up after 5 attempt(s); last error: 503 temporarily unavailable, try again
```

Exit code 1, after about 3.3 seconds, and no file written. The waits grew within their limits of 0.5, 1, 2 and 4 seconds. With the server stopped altogether, the client met `ConnectError` five times and ended the same way.

**A wrong key and no key:**

```bash
PARTNER_API_KEY=wrong uv run python -m orbit.pipelines.orders_api fetch 2018-08-02
env -u PARTNER_API_KEY uv run python -m orbit.pipelines.orders_api fetch 2018-08-02
```

(`env -u NAME` runs the command with that variable removed.) The first stopped after **one** attempt: `the partner refused the request: 401 missing or wrong API key`. The second did not send anything: `set PARTNER_API_KEY (in the shell or in .env) to the partner's API key`. Neither message shows a key.

**Page numbers on a moving list.** Restart the server with `PARTNER_RATE_LIMIT=0 PARTNER_ARRIVALS=10` (no rate limit; the 10 newest orders arrive one by one, one after each page served), and fetch with `--mode page`; then restart it the same way and fetch with the default cursor:

```bash
PARTNER_API_KEY=demo-key-082 uv run python -m orbit.pipelines.orders_api fetch 2018-08-02 --mode page
```

```
INFO ... fetch done: day=2018-08-02 pages=6 orders=292 rows=322 without_items=3 repeats=5 ...
WARNING ... dropped 5 orders that came twice (page numbers on a moving list?)
```

With the cursor: `orders=292 ... repeats=0`. (Restart the server between the two: the held-back orders arrive only once.)

**To use a real key** one day: add a line `PARTNER_API_KEY=...` to your `.env` (git-ignored), and leave out the `PARTNER_API_KEY=...` in front of the client's commands: the client reads `.env` itself, as `connect()` does for the database.

### 5. The tests, and stop the server (1 min)

```bash
uv run pytest tests/test_pipelines_partner_api.py tests/test_pipelines_orders_api.py
```

[`tests/test_pipelines_partner_api.py`](../../tests/test_pipelines_partner_api.py) talks to the server through FastAPI's **TestClient** (a pretend client that sends requests to the server inside the same Python program), with a few made-up orders and a fake clock: 401 without a key, every order exactly once over the cursor pages, a last page that is exactly full, the repeats of page numbers when orders arrive and none with cursors, 429 with `Retry-After` until the window ends, the same failures from the same seed, and the nesting read from tiny CSV files. [`tests/test_pipelines_orders_api.py`](../../tests/test_pipelines_orders_api.py) gives the client a fake network (`httpx.MockTransport`, as in 'A client that survives errors') and a `sleep` that only writes the wait down: a 429 then success (the wait is at least `Retry-After`), a streak of 5xx that gives up after the last attempt, timeouts that are retried, refusals that are not, the last page, a cursor that does not move, the key in the header and not in the address, the flattening and its mapping, a failed fetch that writes nothing, and a whole fetch through the stand-in server whose drop file goes through the pipeline of 'A small pipeline'. 31 tests, under a second, no network.

Then stop the server: Ctrl+C in its terminal.

### What you built

- A stand-in for a partner's API, [`src/orbit/pipelines/partner_api.py`](../../src/orbit/pipelines/partner_api.py): nested orders from the shop's real data, cursor and page-number pagination, a key in a header, a rate limit with 429 and `Retry-After`, seeded random 503s, and orders that can arrive during a fetch
- The client, [`src/orbit/pipelines/orders_api.py`](../../src/orbit/pipelines/orders_api.py): every page, retries with backoff and jitter reused from `src/orbit/llm/client.py`, timeouts, a clear error after 5 attempts, the key from the environment or `.env`, repeats dropped, nested orders flattened into a drop file plus the raw answer as JSON Lines, and `--load` into the pipeline of 'A small pipeline'
- The layout: `data/drops/orders_api/orders_YYYY-MM-DD.csv` (the drop file, columns of `orders_pipeline.COLUMNS`) and `.jsonl` (the raw answer), the log `data/logs/orders_api.log`
- Tests that need no network: [`tests/test_pipelines_partner_api.py`](../../tests/test_pipelines_partner_api.py), [`tests/test_pipelines_orders_api.py`](../../tests/test_pipelines_orders_api.py)

**For the assistant:** later iterations use `orders_api.fetch(day, client, drops)` (returns a `FetchResult` with `drop_path`, `raw_path`, `rows`, `without_items` and `stats`) and `flatten(order)`, and treat `data/drops/orders_api/` as a second source of drops for `orders_pipeline.run()`. The stand-in partner is `create_app(PartnerSettings(...), orders=...)` for tests, `app_from_env` for uvicorn.

## Quiz after

These questions are about what you built and saw. Write your answer on the **Your answer** line under each question. Answer all 10 first, and only then check them in [Answers: quiz after](#answers-quiz-after) at the end of this page.

Reminder: an **API** is the set of requests one program may send to another; **pagination** hands out a long list in pages; a **rate limit** is the most requests allowed in a given time; a **secret** is a value that gives access, such as an API key.

**1.** With 10 orders arriving during the fetch (one after each page served), page numbers received 5 orders twice, and the cursor none. Why?

- A. The cursor fetched faster, so fewer orders arrived
- B. Page numbers ask for more orders per page
- C. The server sends the newest orders twice on purpose
- D. A page number names a position in the list; each new order at the top pushed every order one place down, so the next page started with the last order of the page before. A cursor names the last order itself, so "older than this one" stays the same

**Your answer:**

**2.** After each 429, the client's log said `retrying in 1.00 s`, while after a 503 it waited 0.16 s or 0.34 s. Why the difference?

- A. 429 is a more serious error than 503
- B. The client waits longer for every retry, whatever the error
- C. The 429 came with `Retry-After: 1`, and the client waits for the longer of its backoff (at most 0.5 s before a first retry) and the server's wish; the 503 had no `Retry-After`, so only the random backoff counted
- D. The rate limit adds 1 second to every answer

**Your answer:**

**3.** A fetch of 7 pages took 0.06 s without the rate limit and 2.07 s with 3 requests per second (medians of 7 runs). What took the time?

- A. Waiting for the rate limit: 7 requests at 3 per second need at least three windows (3 + 3 + 1), and each 429 cost the 1 second of `Retry-After`; the network and the server took 0.06 s
- B. The server reads the CSV files again for every page
- C. The flattening of 302 orders
- D. The retries after random 503 errors

**Your answer:**

**4.** With a wrong key, the client stopped after one attempt, while with 503 it tried 5 times. Why?

- A. 401 is permanent: the same request with the same wrong key gets the same "no", so a retry only adds load (and some services lock out a key after many wrong tries). 503 is transient and may pass
- B. The client tries 5 times only when the server is on the same computer
- C. A 401 answer takes longer to arrive
- D. The rate limit stopped the retries

**Your answer:**

**5.** The key travels in the header `X-API-Key`, not in the address as `?api_key=...`. Why?

- A. Headers are encrypted and addresses are not
- B. Addresses are written into access logs, histories and proxies: our server's log printed every address, cursor included, so a key in the address would have landed in a log file
- C. Addresses cannot hold letters and digits
- D. FastAPI cannot read query parameters

**Your answer:**

**6.** 302 orders became 336 rows in the drop file, and 3 orders are not in it at all. What happened to those 3?

- A. The pipeline rejected them
- B. They were repeats and were dropped
- C. They had no items: exploding an empty list gives zero rows, as an order without partners vanishes in an inner join. The log counts them (`without_items=3`) and the JSON Lines file keeps them
- D. The rate limit stopped their pages

**Your answer:**

**7.** The client reads the answer with `response.json(parse_float=Decimal)`. What does that do, and why?

- A. It makes the request faster
- B. It checks that every price is positive
- C. Every number with a decimal point becomes an exact `Decimal` instead of a `float`, in which money can be slightly wrong (0.1 + 0.2 is 0.30000000000000004 as floats)
- D. It turns the prices into text for the CSV file

**Your answer:**

**8.** Two batches of 7 fetches against a fresh server with `PARTNER_FAIL_RATE=0.2` met 1, 3, 2, 1, 4, 0 and 2 failures, both times. Why the same?

- A. The client remembers which requests failed last time
- B. The failures come from a random number generator started with a fixed seed (82), so the same server, asked the same way, fails at the same requests; a test of the retries is repeatable
- C. A failure rate of 0.2 always gives exactly these numbers on every server
- D. It is a coincidence

**Your answer:**

**9.** When the partner failed every request, the client gave up after 5 attempts at the first page. What was in `data/drops/orders_api/` afterwards?

- A. An empty drop file with only the header
- B. Nothing from this fetch: the client writes its files only after the last page has arrived, so a fetch that stops can never be loaded as a complete day
- C. The pages that had arrived before the error
- D. A file with an error message instead of rows

**Your answer:**

**10.** A colleague commits a real API key in a script, notices an hour later, and deletes the line in the next commit. What should happen now?

- A. Nothing: the key is no longer in the code
- B. Make the repository private for a day
- C. Move the key into a comment
- D. Rotate the key: get a new one, switch the programs to it, and make the old one stop working, because git keeps every old commit, and the key in it stays readable

**Your answer:**

**Done?** Check yourself in [Answers: quiz after](#answers-quiz-after).

## Interview questions

After this iteration you can answer these. Pick two, say your answer out loud in under 2 minutes, then compare with the [model answers](#answers-interview-questions) at the end of this page.

A few words appear in almost every question:

- **API:** the set of requests one program may send to another; **pagination** hands out a long list in pages; a **cursor** is the bookmark for the next page.
- **Rate limit:** the most requests allowed in a given time; over it the service answers **429** with **Retry-After**. **Backoff** is a wait that grows with every retry, **jitter** a random part of it.
- **Secret:** a password or key; **nested JSON** has lists and objects inside objects; **flattening** turns it into rows.

### Data engineering

**1. How do you pull data from a paginated API that sometimes fails?**

*Think of the paging (and which kind), the last page, retries on what, the waits, timeouts, giving up, when to write, and what to log.*

**2. Offset or cursor pagination: what is the difference, and what goes wrong with offsets?**

*Think of rows that arrive or leave while you read, and of what the database behind the API has to do for page 2,000.*

**3. How do you flatten nested JSON into a table? Write it.**

*Think of objects inside objects, lists inside objects, empty lists, two lists in one record, and types.*

**4. How do you handle secrets, such as API keys and passwords, in a data pipeline?**

*Think of where they live, where they must never be, what to do after a leak, and who may read them.*

**5. How do you respect an API's rate limit when you have a lot to fetch?**

*Think of Retry-After, pacing yourself, how the limit is counted, and what parallel requests change.*

**6. How do you make an API extract incremental, so that each night fetches only what is new?**

*Think of a high-water mark, an overlap, late changes, repeats, and the first full load.*

### From the question banks

The folder [questions/](../../questions/) holds three lists of interview questions, with an estimate of how often each one is asked: **AI** (AI engineering), **DE** (data engineering) and **ML** (machine learning engineering). The number is the question's number in its list. This iteration prepares you for the questions below. Ask yourself each one. The last column says where on this page the answer is.

| Bank | Question | Where the answer is |
|---|---|---|
| DE 148 | Flatten a nested JSON record into a table. | [Interview question 3](#answers-interview-questions), [Theory, part 6](#6-nested-json-and-how-to-flatten-it), `flatten()` in [orders_api.py](../../src/orbit/pipelines/orders_api.py) |
| DE 156 | Pull data from an API: pagination, retries, backoff. | [Interview questions 1, 2 and 5](#answers-interview-questions), [Theory, parts 2 to 4](#2-pagination-a-long-list-in-pages), [Practice, steps 2 and 4](#2-fetch-every-page-2-min) |
| DE 314 | How do you handle secrets? | [Interview question 4](#answers-interview-questions), [Theory, part 5](#5-secrets-the-key-stays-out-of-the-code), [Practice, step 4](#4-break-it-on-purpose-4-min) |

## Finish

1. Add a row for this iteration to the [progress table](../README.md#progress), with your two quiz scores and the date, for example:

```
| 082 | [Get data from an API](phase-08-python-pipelines/082-get-data-from-an-api.md) | Build | 6/10 | 9/10 | 2027-02-22 |
```

2. Add what you measured to the [scoreboard](../../docs/scoreboard.md), with your own numbers from step 4 of the practice (put the next free number in the first column):

```
| N | 082 · Get data from an API | One day of orders (2018-08-02: 7 pages, 302 orders, 336 item rows) fetched from the stand-in partner, rate limit 3 requests per second, median of 7 runs | 2.07 s (0.06 s without the limit); with 2 failures in 10: 3.49 s, every order delivered | 2 or 3 answers 429 per fetch; 13 failures and 18 answers 429 in 80 requests over 7 runs | the snippet of practice step 4 |
```

3. Update the counts in the README (how many iterations you have finished, how ready you are for each interview, how far the next milestone is):

```bash
uv run python scripts/build_roadmap.py
```

4. Save a snapshot of your work in git (the project's history) and upload it. `git status` first: nothing under `data/` and no `.env` may be in the list (both are in `.gitignore`):

```bash
git status
git add -A
git commit -m "Iteration 082: Get data from an API"
git push
```

## Answers

Open each part only after you have answered its questions.

### Answers: quiz before

**1. A.** Taught in 'A small pipeline: read, check, write', theory part 5. `except Exception: pass` **swallows** every error, the bugs too: the run reports success while rows disappear. Catch the narrow exception you expect where you can act on it (a row check catches the `ValueError` of a date parser and turns it into a reason), and let everything else travel up to `main()`, which logs it and fails. This page's client does the same: it catches exactly the connection errors worth a retry, and nothing else.
*Why not the others:* B: a pipeline must stop when the input or the code is wrong; going on produces wrong data silently. C: speed is not the problem; hidden failures are. D: `Exception` is the parent of almost every Python error, which is exactly why it catches too much.

**2. A.** Taught in 'A small pipeline: read, check, write', theory part 6. A good log line has the counts, the reasons and the time, and never passwords, keys or personal data: many people read logs, and logs are kept for a long time. This page applies it to the API key: no message of the client shows it.
*Why not the others:* B, C and D: these are exactly what a good log line must contain (in, good, rejected, reasons, seconds).

**3. B.** Taught in 'A small pipeline: read, check, write', theory part 2. ELT stores the raw data first, so a buggy transform can be run again on it. Our ETL borrows that: the drop file stays as it came, and the rejected rows keep their original values. This page does the same with the JSON Lines file of the raw answer.
*Why not the others:* A: deleting the input would make a mistake impossible to repair without the source. C: the next run reads a new file; keeping the old one does not speed it up. D: our pipeline has no warehouse; the transform runs in Python.

**4. A.** Taught in 'A client that survives errors', theory part 3. The chance that independent things all happen is the product of their chances: 0.3 × 0.3 × 0.3 × 0.3 = 0.3⁴ = 0.0081, about 8 in 1,000, against 300 in 1,000 with a single try. Retries make failures rare, not impossible: this page's client still gives up after 5 attempts.
*Why not the others:* B: 0.09 is 0.3², two attempts. C: more attempts lower the chance that all of them fail. D: a chance is never above 1; 1.2 is 4 × 0.3, adding instead of multiplying.

**5. C.** Taught in 'A client that survives errors', theory part 7. Once pieces of the answer are on the screen, a retry starts a new answer from the beginning, and the person sees text twice. A streamed request may be retried only before its first piece arrives. A page of an API is different: it arrives whole, or not at all, so it can always be retried.
*Why not the others:* A: a stream can break in the middle like any connection. B: httpx allows it; the client chooses not to. D: speed is not the reason.

**6. C.** Taught in 'Serve the model as an API', theory part 2. `GET` asks for something and has no body; `POST` sends data in its body for the server to work on. This page's client reads pages with `GET`, and puts what it wants in the query parameters after the `?`.
*Why not the others:* A: size is not the difference; GET has no body at all. B: neither method encrypts; HTTPS does that for both. D: servers route by method; `GET /v1/orders` and `POST /v1/orders` can be different endpoints.

**7. D.** Taught in 'Meet the data: load the shop into Postgres', theory parts 5 and 7. The real passwords live in the git-ignored `.env`; the committed `.env.example` has the same names with placeholders, so a new person knows what to fill in. This page's client reads `PARTNER_API_KEY` from `.env` too.
*Why not the others:* A: `.env.example` holds placeholders, not the real values, so it cannot restore anything. B: git stores dot files (`.gitignore` itself is one). C: Docker reads `.env`; `.env.example` is only a template.

**8. B.** Taught in 'Keys and normal forms', theory part 5. The key has two columns, and `customer_city` depends on only one of them (`order_id`): a **partial dependency**, which second normal form forbids, because the city is written again on every item. Flattening an order into one row per item makes exactly such a table; it is fine for a file that is only read, but a database would keep the customer in its own table.
*Why not the others:* A: every cell holds one value; no list. C: the city does not depend on the price. D: repeating a fact on many rows is what the normal forms are about: change one copy and the table contradicts itself.

**9. D.** Taught in 'Indexes and query plans', theory part 5. A B-tree keeps the values sorted, so it serves ranges (`>`) and `ORDER BY` too: PostgreSQL goes to `'f00'` in the index and reads the next 100 entries, a few pages, whatever the size of the table. This is what makes cursor pagination fast on the server: "the rows after this bookmark".
*Why not the others:* A: a B-tree also serves `<`, `>`, `BETWEEN` and `ORDER BY`. B: the index hands the rows out already sorted, so no sort of the whole table is needed. C: the index is read first; it says where the rows are.

**10. D.** Taught in 'Structured output', theory part 2. Square brackets make an **array** (a list); each element here is an **object** with a field `price`. A nested order like this is what this page flattens: one row per element of the array.
*Why not the others:* A: a string is text in double quotes; `items` holds a list. B: the prices inside are numbers, not `items` itself. C: an object has curly brackets; `items` has square ones (its elements are objects).

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress).

Now go back up and read the [theory](#theory).

### Answers: quiz after

**1. D.** Theory part 2. Page 2 means "skip 50, send the next 50": when an order arrives at the top (the list is newest first), every order moves one place down, and the 50th order of page 1 becomes the 51st, the first of page 2. Five arrivals after page 1, five repeats. The cursor says "older than this order", which new orders at the top do not change.
*Why not the others:* A: both fetches made 6 requests and met the same arrivals. B: both used pages of 50. C: the server sent each page honestly; the positions moved under the page numbers.

**2. C.** Theory parts 3 and 4. The wait is the longer of the backoff and `Retry-After`. Before a first retry the backoff is a random number below 0.5 s, and `Retry-After: 1` asks for 1 s, so every 429 cost exactly 1.00 s. A 503 without `Retry-After` gets only the random backoff: 0.16 s, then 0.34 s, below their limits of 0.5 and 1 s.
*Why not the others:* A: 429 says "too fast", not "worse". B: both waits were for a first or second retry; the difference came from the header. D: answers inside the limit came in milliseconds.

**3. A.** Theory part 3. Without the limit, 7 pages took 0.06 s. With 3 requests per second, the client met 2 or 3 answers 429 per fetch and waited 1 s for each: about 2 s is the least the partner allows for 7 requests. The limit, not the network, sets the time.
*Why not the others:* B: the server reads the files once per day and keeps the orders in memory (0.9 s, once). C: flattening is part of the 0.06 s. D: this measurement had no random failures (`PARTNER_FAIL_RATE=0`).

**4. A.** Theory part 4. 401 means the key is wrong, which no wait will change: a permanent failure, so `ApiRefused` stops at once. 503 means "unavailable right now", a transient failure worth up to 5 attempts.
*Why not the others:* B: the place of the server does not matter. C: the 401 came at once. D: the rate limit counts only requests with a valid key, and was not reached.

**5. B.** Theory part 5. Addresses end up in many places: our server's terminal printed every address it received, cursors included. A key in the address would be in that log, in proxies and in browser histories. A header is not written there.
*Why not the others:* A: headers and addresses are protected the same way (by HTTPS, which encrypts the whole request); the difference is where they are written down. C: addresses hold letters and digits fine; our cursor is in one. D: FastAPI reads query parameters (`day`, `limit`, `cursor`).

**6. C.** Theory part 6. Flattening makes one row per item; an order with an empty list of items gives no row. That is right for a table of items, but it would make a count of orders from that table 3 short, so the client counts them and keeps them in the JSON Lines file.
*Why not the others:* A: the pipeline received 336 rows and rejected none. B: `repeats=0` in that fetch. D: all 7 pages arrived.

**7. C.** Theory part 6. Python's JSON reader turns numbers with a decimal point into `float` unless told otherwise; `parse_float=Decimal` gives exact decimals, right for money. The test feeds the number 0.1 and checks that it arrives as `Decimal("0.1")`.
*Why not the others:* A: speed is not the point. B: the rule `negative:price` of the pipeline checks the sign. D: the conversion to text happens later, when the CSV file is written.

**8. B.** Theory part 4. The partner draws its failures from `random.Random(82)`: a fixed seed gives the same list of random numbers every time ('Randomness you can repeat'), so a fresh server asked the same requests fails at the same ones. (The number of 429s can still vary a little, because it depends on time.)
*Why not the others:* A: the client keeps nothing between fetches. C: another seed gives other failures; 0.2 is only the average share. D: the same seven numbers twice in a row are no coincidence.

**9. B.** Theory part 4 and practice step 4. `fetch()` keeps the pages in memory and writes the two files only after the last page. A fetch that gives up raises `ApiUnavailable` before any write, so a half day can never be loaded as a whole one. A test checks that the folder stays empty.
*Why not the others:* A: an empty drop is not written either; even a fetch with no orders at all stops with an error. C: pages that arrived are thrown away with the failed fetch. D: errors go to the log, not into data files.

**10. D.** Theory part 5. Git keeps every commit: the key is still readable in the old one, by everyone who can read the repository, now and later. The only cure is to **rotate**: a new key, the programs switched to it, the old key turned off. Then make it impossible to happen again: the key in `.env` or a secret manager.
*Why not the others:* A: the old commit still holds it. B: the key may already have been copied, and the history stays. C: a comment is still in the code and in git.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress) next to your quiz-before score.

Next: the [interview questions](#interview-questions).

### Answers: interview questions

Read these only after you have answered out loud. The words in **bold** are the proper technical terms: use them in a real interview. The plain explanation next to each one is for you, so you understand what you are saying.

#### 1. How do you pull data from a paginated API that sometimes fails?

First ask: how much data (rows per day, pages), what the API offers (cursor or page numbers, a filter such as `updated_since`), its **rate limit**, and how fresh the data must be. Then:

- **Paging:** prefer **cursor** pagination; follow the API's own signal for the last page (`next_cursor: null`, `has_more: false`), not "a short page". Guard against loops (the same cursor twice, a maximum number of pages).
- **Timeouts** on every request (connect, read), and a **deadline** for all attempts at one page.
- **Retry only what may pass:** 429, 5xx, timeouts, broken connections. Never 400, 401, 403, 404. Reading is **idempotent** (a `GET` changes nothing), so a retry is safe.
- **Exponential backoff with jitter**, capped, and never sooner than **Retry-After**. A fixed number of attempts, then **give up** with a clear error and a non-zero exit code, so the scheduler alerts someone.
- **Write when complete:** keep the pages (in memory, or in a temporary folder renamed at the end), so a failed fetch leaves nothing that looks like a whole day. **Keep the raw answer** (JSON Lines) next to the flat table.
- **Dedupe** by key, in case the API repeats rows; **log** pages, rows, requests, retries, answers by status, time.
- **Respect the limit** proactively when there is a lot to fetch (part of question 5), and keep the key in the environment or a secret manager.

In Orbit: 7 pages, 302 orders; with 2 failures in 10 requests and 3 requests per second, every fetch delivered everything, in a median of 3.49 s; with every request failing, it gave up after 5 attempts and wrote nothing. The core of the loop:

```python
def get_page(http, url, params, headers, max_attempts=5, base=0.5, cap=8.0):
    for attempt in range(1, max_attempts + 1):
        try:
            response = http.get(url, params=params, headers=headers, timeout=10)
        except (httpx.TimeoutException, httpx.NetworkError):
            asked = None  # no answer: worth a retry
        else:
            if response.status_code < 400:
                return response.json(parse_float=Decimal)
            if response.status_code not in {429, 500, 502, 503, 504}:
                response.raise_for_status()  # 400, 401, 404: do not retry
            asked = float(response.headers.get("Retry-After", 0))
        if attempt == max_attempts:
            raise RuntimeError(f"gave up after {attempt} attempts")
        time.sleep(max(random.uniform(0, min(cap, base * 2 ** (attempt - 1))), asked or 0))


def fetch_all(http, url, headers, day):
    rows, params = [], {"day": day, "limit": 50}
    while True:
        page = get_page(http, url, params, headers)
        rows += page["data"]
        if not page.get("next_cursor"):
            return rows
        params["cursor"] = page["next_cursor"]
```

#### 2. Offset or cursor pagination: what is the difference, and what goes wrong with offsets?

- **Offset (page numbers):** `page=3` means "skip (3 − 1) × limit rows". Easy, lets you jump to any page, shows "page 3 of 40".
- **Cursor (keyset):** each page carries a bookmark of its last row (its sort key, for example time and id); the next request asks for the rows after it. You cannot jump, only walk forward.
- **What goes wrong with offsets:** they name positions, not rows. Rows that **arrive** before your position push the others down, so rows **repeat**; rows that **leave** pull them up, so rows are **skipped** silently. We measured it: with 10 orders arriving during a fetch sorted newest first, page numbers gave 5 repeats, the cursor none.
- **Cost on the server:** `OFFSET 100000 LIMIT 50` reads and throws away 100,000 rows, so deep pages get slower; a cursor is `WHERE (time, id) < (:t, :id) ORDER BY time DESC, id DESC LIMIT 50`, answered by an index in about 50 rows.
- **Details:** the sort must be unique (add a **tie-breaker** such as the id); the cursor should be **opaque** (the server may change its inside); rows that change their sort key during the fetch (an `updated_at` order) can still move, so fetch up to a fixed moment and dedupe by key.

#### 3. How do you flatten nested JSON into a table? Write it.

Two moves: an object inside an object becomes columns (`customer.city` becomes `customer_city`); a list inside an object becomes rows (**explode**: one row per element, with the parent's fields copied). Decide the **grain** first (one row per order? per item?).

```python
def flatten_object(record: dict, prefix: str = "") -> dict:
    """Nested objects become columns with dotted names; lists are left alone."""
    flat = {}
    for key, value in record.items():
        name = f"{prefix}{key}"
        if isinstance(value, dict):
            flat.update(flatten_object(value, prefix=f"{name}."))
        else:
            flat[name] = value
    return flat


def explode(record: dict, list_field: str) -> list[dict]:
    """One row per element of record[list_field], the other fields copied onto each."""
    parent = flatten_object({k: v for k, v in record.items() if k != list_field})
    return [
        {**parent, **flatten_object(item, prefix=f"{list_field}.")}
        for item in record.get(list_field) or []
    ]


order = {"id": "o1", "customer": {"id": "c1", "city": "sao paulo"},
         "items": [{"line": 1, "price": 58.9}, {"line": 2, "price": 5.0}]}  # fmt: skip
explode(order, "items")
# [{'id': 'o1', 'customer.id': 'c1', 'customer.city': 'sao paulo', 'items.line': 1, 'items.price': 58.9},
#  {'id': 'o1', 'customer.id': 'c1', 'customer.city': 'sao paulo', 'items.line': 2, 'items.price': 5.0}]
```

With pandas: `pd.json_normalize(orders, record_path="items", meta=["id", ["customer", "city"]])`. Points to say:

- **Empty lists vanish** (3 of our 302 orders): count them, or keep a row with empty item fields if the table must have every order.
- **Two lists in one record multiply** (items × payments): explode each into its own table, keyed by the parent's id.
- **Types:** money as `Decimal` (`json.loads(..., parse_float=Decimal)`), times with their offset converted to one clock; missing fields become nulls that the validation rules catch.
- **Schema drift:** a new field appears, a field changes type: decide whether new fields are ignored, added, or stop the run; keep the **raw JSON** so you can flatten again.
- At scale: Spark's `explode()` and `col("customer.city")`, DuckDB's `unnest()`, or keep the nesting in Parquet, which stores nested columns natively (the Dremel paper of this phase).

#### 4. How do you handle secrets, such as API keys and passwords, in a data pipeline?

- **Never in code, in git, in addresses, in logs or in error messages.** Git keeps every commit; addresses and logs are copied everywhere.
- **Inject them at run time:** environment variables, a git-ignored `.env` for development (with a committed `.env.example` of names only), and in production a **secret manager** (HashiCorp Vault, AWS Secrets Manager, GCP Secret Manager, Kubernetes secrets) that hands each job only its own secrets and records who read them. A scheduler such as Airflow has its own encrypted connections that read from such a store.
- **Least privilege:** one key per job, with only the rights it needs (a read-only key for an extract), so a leak does little harm and can be **rotated** alone.
- **Rotation:** change keys on a schedule and at once after a leak; deleting a committed key is not enough. Prefer short-lived credentials (tokens that expire in an hour, cloud roles) over keys that live for years.
- **Guards:** a secret scanner in the commit hooks and the CI (gitleaks, GitHub's secret scanning), masking in logs, no secrets in notebooks.
- In Orbit: `PARTNER_API_KEY` from the shell or `.env`, read the way `connect()` reads the database password; the client's messages name the variable, never the value; the server compares keys with `secrets.compare_digest`.

#### 5. How do you respect an API's rate limit when you have a lot to fetch?

- **Know the limit:** read the documentation and the headers (`Retry-After`, `X-RateLimit-Limit`, `X-RateLimit-Remaining`, `X-RateLimit-Reset`); know how it is counted (per key, per endpoint; **fixed window** or **token bucket**).
- **Pace yourself:** a client-side limiter (a token bucket of your own) that sends slightly below the limit, so you seldom meet a 429. On a 429, wait at least `Retry-After`, with backoff and jitter if there is none.
- **Parallel requests do not beat a limit per key:** they only meet it sooner. Use a small fixed concurrency (a semaphore) if the limit allows it, and share one limiter across all workers.
- **Fetch less:** incremental fetches (`updated_since`), bigger pages (up to the maximum), only the fields you need, bulk or export endpoints for backfills.
- **Plan the time:** at 3 requests per second, our 7 pages need about 2 s (we measured 2.07 s, against 0.06 s without the limit); 1,000 days of backfill would take about 35 minutes. Ask the partner for a higher limit for a backfill if needed.

#### 6. How do you make an API extract incremental, so that each night fetches only what is new?

- **High-water mark:** store the newest `updated_at` (or id) you have loaded; the next run asks for `updated_since=<mark>`. Advance the mark only after the load succeeded.
- **Overlap:** ask from a little before the mark (say an hour), because clocks differ and rows can be committed late; then **dedupe** by key, keeping the newest version (an **upsert**, 'Duplicates and upserts').
- **Prefer `updated_at` to `created_at`:** orders change after they are created (status, refunds), and a created-only extract misses the changes. Deleted rows need a separate signal (a deleted flag, a change feed).
- **Closed periods:** if the API only filters by day, fetch a day after it has ended, and re-fetch the last few days for late changes.
- **The first load** is a backfill, done in chunks within the rate limit; then the incremental runs take over.
- **Idempotent loads:** running the same night twice must give the same result ('Idempotency: safe to run twice').

---

<!-- nav:start -->
**Previous:** [081 · A small pipeline: read, check, write](081-a-small-pipeline-read-check-write.md) · **Next:** [083 · Files bigger than memory](083-files-bigger-than-memory.md) · [Phase 08: The first pipeline](README.md) · [Roadmap](../../ROADMAP.md)

**Next milestone:** *Your pipeline runs by itself every night.* (Run it every night: cron, in 10 iterations)
<!-- nav:end -->
