# 124 · Threads, processes and async

`Platform` · `Lab` · [Phase 11: Ship the first model](README.md) · 30 minutes

**Goal:** run the same job one after another, in threads, in processes and as async code, for a job that waits (100 calls to a slow service) and for a job that calculates (the nearest of 3,088 sellers for 1,000 customer areas, in plain Python), and see with numbers which helps where. Eight threads made the calculation **2.6 times slower** (5.02 s against 1.92 s) while eight processes made it **5.2 times faster**; the same eight threads made a calculation in NumPy 4.6 times faster and SHA-256 hashing 6.0 times faster. Then measure what processes cost (start-up, sending data), the trap of a blocking call inside async code (100 calls back to 7.01 s), a race on a shared counter (up to 618,174 of 1,600,000 counts lost) and its two fixes, and how Orbit's own servers use all this.

**You will learn:** the difference between I/O-bound and CPU-bound work, and how to tell them apart with "cores busy" (processor time ÷ clock time); what the GIL (global interpreter lock) is, what it protects, when Python lets go of it (waiting, and C code such as hashlib and NumPy), and why CPU-bound threads were even slower than one thread; what a process costs: start-up with fork, forkserver and spawn, the cost per task, and pickling (sending data as bytes); when async code helps (many waits) and when it does nothing (calculation); the blocking-call trap, on the client and on the server, and three ways to catch it (the loop's lag, asyncio's debug mode, the linter); thread safety: a race, a lock, and a better design without contention; how uvicorn and FastAPI run Orbit's servers (one event loop, plus a pool of 40 threads for plain `def` endpoints, which we measured); what the free-threaded build of Python 3.13 and later changes; and the answer to "what is the GIL, and when do you use threads, processes or asyncio?".

**Words you need first:**

- **Terminal, uv:** the terminal is the text window where you type commands; **uv** is the tool that installs Python and the project's libraries, and `uv run python file.py` runs a file with them. All commands run in the project folder, `~/orbit`.
- **Thread, process, GIL (first meeting):** a **thread** is a line of work inside a program; the threads of one program share its memory. A **process** is a separate running program with its own memory. The **GIL** lets only one thread of a Python program run Python code at a time. 'A client that survives errors' introduced all three and measured four calculations: threads did not help, processes did.
- **async, await, event loop, semaphore:** code written with `async def` and `await` runs many tasks in one thread; the **event loop** switches to a task that can go on whenever another one waits at an `await`; a **semaphore** limits how many run at once ('A client that survives errors').
- **HTTP, httpx, FastAPI, uvicorn:** **HTTP** is the set of rules for requests and answers on the web; **httpx** is the Python library that sends them; **FastAPI** is the library for writing a web service; **uvicorn** is the program that runs a FastAPI service on a port ('Serve the model as an API', 'Get data from an API').
- **Haversine:** the formula for the distance between two places along the Earth's surface, from their latitudes and longitudes ('Broadcasting: math without loops').
- **Median, cores busy:** the **median** is the middle value of several timings after sorting ('How fast is your code?'); **cores busy** is processor time ÷ clock time, how many cores (calculating units of the processor) worked on average ('pandas, Polars and DuckDB').

> **From Olu, engineer on call:** The delivery model is about to become a service, and the first time it gets slow, someone will say "add threads" and someone else "use async" or "add processes". Last month a teammate added threads to a slow script and it got slower, and nobody could say why. Before we choose, I want numbers from our own server: which of the three helps for waiting, which for calculating, what each one costs, and which traps can freeze a service without any error.

## How to use this page

Everything for this iteration is on this one page. Work from top to bottom, and do not look at the answers before you have answered.

| Step | What you do | Time |
|---|---|---|
| [Quiz before](#quiz-before) | Answer 10 questions about earlier iterations, then check them | 5 min |
| [Theory](#theory) | Read what we measured and why it came out that way | 5 min |
| [Practice](#practice) | Run the four scripts of the lab and read their numbers | 10 min |
| [Quiz after](#quiz-after) | Answer 10 questions about what you did, then check them | 5 min |
| [Interview questions](#interview-questions) | Answer two out loud, then compare with the model answers | 5 min |
| [Finish](#finish) | Write down your scores and what you measured, and save your work | 2 min |
| [Answers](#answers) | All the answers, at the end of the page | |

## Quiz before

All 10 questions come back to what earlier iterations taught. Two come from 'A client that survives errors' (what calling an `async def` function does, and what the event loop does at an `await`), two from 'Get data from an API' (why the partner's pages were fetched one at a time, and what uvicorn is), two from 'Generators, decorators and context managers' (what a `with` block guarantees, and what `@` above a function does), and one each from 'How fast is your code?' (repeating whole runs), 'pandas, Polars and DuckDB' (cores busy), 'Python traps that interviewers love' (two names for one object) and 'Run it every night: cron' (the run lock). Each one is marked *review* with the iteration it comes from. Write your answer on the **Your answer** line under each question, or run `uv run python scripts/quiz.py 124` to answer by clicking. Answer all 10 first, and only then check them in [Answers: quiz before](#answers-quiz-before) at the end of this page.

**1.** *(review: 'A client that survives errors')* `ModelClient.apost_many()` is written with `async def`. What happens at the moment a program calls an `async def` function, for example `job = fetch_all()`, without `await`?

- A. The function runs at once to its end, in a new thread
- B. Nothing runs yet: the call gives back a coroutine, an object that runs only when it is awaited or handed to an event loop (with `asyncio.run()` or `asyncio.gather()`)
- C. The function starts in a new process, with its own memory
- D. Python raises an error, because `async def` functions may be called only inside a thread

**Your answer:**

**2.** *(review: 'A client that survives errors')* An async task reaches `await client.get(url)`, and the answer from the server is not there yet. What does the event loop (the part of asyncio that switches between tasks) do?

- A. It waits, doing nothing, until this answer arrives
- B. It pauses this task and runs another task that can go on; it comes back to this one when its answer has arrived
- C. It starts a new thread for this request and waits for the thread
- D. It cancels the task and sends the request again later

**Your answer:**

**3.** *(review: 'Get data from an API')* That page fetched the partner's orders one request at a time, and noted that fetching several days side by side with async code would not make the job faster. Why not?

- A. httpx (the library that sends the requests) cannot have two requests on their way at once
- B. Async code works only with Orbit's language model server
- C. The partner's server accepts only one connection at a time
- D. The partner's rate limit (the most requests allowed, 3 per second) counts per API key (the password of a client), not per connection: more requests at once only reach the limit sooner and get the answer 429 "too many requests"

**Your answer:**

**4.** *(review: 'Get data from an API')* The partner's stand-in service was started with `uv run uvicorn orbit.pipelines.partner_api:app_from_env --factory --port 8000`. What is uvicorn?

- A. A library that sends HTTP requests, like httpx
- B. The database that holds the partner's orders
- C. The program that runs a FastAPI service: it listens on the port, reads the requests and hands them to the app; `--factory` says that `app_from_env` is a function that builds the app
- D. A tool that checks the style of Python code

**Your answer:**

**5.** *(review: 'Generators, decorators and context managers')* Code uses a resource inside a `with` block, for example `with open(path) as f:`. The block raises an error halfway. What does the `with` statement guarantee?

- A. The error is always hidden, and the program goes on after the block
- B. The block runs again from its first line
- C. Nothing: the cleanup happens only when the block ends without an error
- D. The context manager's exit code (`__exit__`) runs anyway, so the file is closed; then the error goes on, unless `__exit__` returns True

**Your answer:**

**6.** *(review: 'Generators, decorators and context managers')* What does the line `@timed` written above `def total_fares(rides):` do?

- A. It runs `total_fares` once, at once, and prints how long it took
- B. It makes `total_fares` run in a separate thread
- C. It does the same as writing `total_fares = timed(total_fares)` after the function: the name now points to the wrapper that `timed` returned, and the wrapper calls the original inside
- D. It adds type hints (notes about the types of the arguments) to `total_fares`

**Your answer:**

**7.** *(review: 'How fast is your code?')* That page ran its timing script seven times, at different moments. The median of the same set search went from 837 µs (microseconds, millionths of a second) in one run to 998 µs in another. What does that teach?

- A. The median protects against one slow call inside a run, but not against a slow moment that lasts the whole run (another program busy for minutes); so repeat whole runs at different moments, and give the median with the range
- B. The timer was broken in some of the runs
- C. A set search takes a random number of steps
- D. Only the first run of a script counts; the others are warm-ups

**Your answer:**

**8.** *(review: 'pandas, Polars and DuckDB')* That page measured each tool's processor time (CPU time: the time all cores worked for the program, added up) and its wall time (the time on a clock on the wall). How do you get the number of cores the program kept busy on average?

- A. CPU time ÷ wall time: Polars used 13.94 CPU-seconds in 0.60 s, so about 23 cores were busy
- B. Wall time ÷ CPU time
- C. CPU time − wall time
- D. It cannot be measured from outside the program

**Your answer:**

**9.** *(review: 'Python traps that interviewers love')* A job writes `job_settings = DEFAULT_SETTINGS`, and then `job_settings["skip_rules"].append("rule 7")`. What happens to `DEFAULT_SETTINGS`?

- A. Nothing: `=` makes a copy of the dictionary
- B. Python raises an error, because the defaults may not change
- C. Only its top level is copied, so the list inside is safe
- D. It changes too: `=` sticks a second name on the same dictionary (an alias), so every later job in the same program sees "rule 7"

**Your answer:**

**10.** *(review: 'Run it every night: cron')* The nightly script takes a run lock with `flock --nonblock` (a file that only one process can hold at a time). When another run holds the lock, the script leaves at once with exit code 75 instead of waiting for the lock. Why?

- A. flock cannot wait for a lock
- B. Exit code 75 tells cron to start the job again one minute later
- C. If the first run hangs, waiting runs would pile up behind it, one per scheduled time, without anyone noticing; leaving is safe because the job is idempotent, so the next run or a person tries again
- D. Waiting would delete the lock file

**Your answer:**

**Done?** Check yourself in [Answers: quiz before](#answers-quiz-before), then come back and read the theory.

## Theory

Two kinds of slow work, the GIL with numbers, what processes cost, async code and its trap, thread safety, how Orbit's servers use all this, Python without the GIL, and the rule for choosing. Every new word is explained the first time it appears. Every number comes from the four scripts in [`labs/124-threads-processes-and-async/`](../../labs/124-threads-processes-and-async/), run on this server (Python 3.12.16, 80 logical CPUs: 2 processors of 20 cores, each core running two threads of instructions). The server is shared with other programs, so every time is the median of several timings, and the scripts were run three times at different moments; [`results.md`](../../labs/124-threads-processes-and-async/results.md) has every run.

### 1. Two kinds of slow: waiting and calculating

A program can be slow for two very different reasons.

- **I/O-bound** work is slow because it **waits** for input and output (I/O): an answer over the network, a row from a database, a file from the disk. The processor has nothing to do meanwhile. Example: 100 calls to a service that takes 50 ms (milliseconds, thousandths of a second) to answer. One after another they took **5.26 s**, and almost all of it was waiting.
- **CPU-bound** work is slow because it **calculates**: the CPU (the central processing unit, the processor) is busy all the time. Example: for each of 1,000 customer areas of the shop, find the nearest of its 3,088 sellers with the haversine formula in plain Python, 3,088,000 distances. One after another: **1.92 s**, all of it calculation.

An analogy: a restaurant kitchen. Waiting is the oven: a cook who puts a cake in the oven and stands in front of it wastes an hour; a good cook starts other dishes meanwhile. Calculating is chopping: one cook chops at one speed, and only more hands make it faster.

**How to tell them apart: cores busy.** 'pandas, Polars and DuckDB' measured it: **cores busy = CPU time ÷ wall time**, where CPU time is the processor time the program used (all its threads and its child processes added up) and wall time the time on a clock. Read it out loud: "the processor seconds used, divided by the clock seconds". The calculation used about 1.92 CPU-seconds in 1.92 s: cores busy **1.0**, one core working all the time. The 100 calls used a small fraction of a CPU-second in 5.26 s: cores busy far below 1, the program was mostly asleep. A number near 1.0 for one thread means CPU-bound; a number near 0 means I/O-bound.

The two kinds need different tools, and Python has three: threads, processes and async code. 'A client that survives errors' introduced them; this page measures each one on each kind of work.

### 2. The GIL, shown with numbers

In the usual Python, called **CPython** (the program, written in the language C, that runs Python code; ours is 3.12), every running program has one **GIL**, the global interpreter lock. A **lock** is a key that only one thread can hold at a time, and the GIL is the key to the interpreter itself: only the thread that holds it may run Python code. Why it exists: CPython keeps, inside every object, a count of the names and lists that point to it (the **reference count**), and frees the object when the count reaches zero. If two threads changed one count at the same moment, a count could come out wrong, and an object would be freed while still in use, or never. One big lock is the simplest way to keep every count right, and it makes single-threaded code fast.

**The measurement.** The nearest-seller job, cut into 16 equal pieces, run four ways (`calculates.py`, part 2; medians):

```
a. one after another                1.92 s   cores busy 1.0
b. 8 threads                        5.02 s   cores busy 1.0   x0.38
c. 8 processes (with start-up)      0.37 s   cores busy 6.9   x5.2
d. async tasks                      1.95 s   cores busy 1.0   x0.98
```

"x0.38" means 0.38 times the speed of one after another: 1.92 ÷ 5.02 = 0.38, more than two and a half times as slow. And with more threads (part 3): 1 thread 2.08 s, 2 threads 4.74 s, 4 threads 5.27 s, 8 threads 5.08 s, cores busy **1.0 every time**. Eight threads, and still exactly one core of work: that is the GIL, in one number.

**Why threads were even slower than one thread.** A thread that wants the GIL asks for it; the holder keeps it for at most the **switch interval** (`sys.getswitchinterval()`: 5 ms on our Python), then lets go at the next safe point. Each hand-over costs: the operating system must wake the waiting thread, often on another core, whose fast memory (the cache) does not hold the data yet. With one thread nobody asks, and nothing is handed over. With two or more CPU-bound threads, the GIL travels back and forth all the time, and the job got about 2.6 times slower.

**When Python lets go of the GIL.** A thread gives up the GIL while it does not need the interpreter:

- **while it waits:** for the network, the disk, a database, or in `time.sleep()`. That is why threads help I/O-bound work (part 4).
- **while C code runs that does not touch Python objects.** hashlib, Python's module for **hashes** (fingerprints of data, such as SHA-256), lets go of the GIL while it hashes more than 2,047 bytes. NumPy lets go while its loops in C run over large arrays.

We measured both (`calculates.py`, part 4):

```
SHA-256 of 8 blocks of 32 MB, one after another   0.60 s   cores busy 1.0
SHA-256 of 8 blocks of 32 MB, 8 threads            0.10 s   cores busy 7.3   x6.0
NumPy haversine, 45,813,568 distances, 1 thread   1.66 s   cores busy 1.0
NumPy haversine, 2 threads                        0.92 s   cores busy 2.0   x1.8
NumPy haversine, 4 threads                        0.52 s   cores busy 3.8   x3.2
NumPy haversine, 8 threads                        0.36 s   cores busy 6.9   x4.6
```

The same eight threads that made the plain-Python job 2.6 times slower made these 4.6 to 6 times faster: the threads spent their time in C, without the GIL. (Why not 8 times? Each thread still needs the GIL for the Python lines around the C code, and eight threads share the memory's speed.) Notice also how much faster NumPy is at all: 14,836 customer areas instead of 1,000 in 1.66 s, against 1.92 s for the plain loop. **Vectorize first** (NumPy, 'Broadcasting: math without loops'), then think about threads or processes.

**Async code does not calculate in parallel.** In line d, each async task ran the calculation with no `await` inside it, so each task ran to its end before the event loop could start the next one: 1.95 s, cores busy 1.0, the same as one after another. Async code is one thread; it helps only where there is something to wait for.

### 3. Processes: real parallel work, at a price

A **process** has its own memory and its own Python, so its own GIL: eight processes can run Python code on eight cores at the same time. `concurrent.futures.ProcessPoolExecutor` is a **process pool**: a fixed group of worker processes that take tasks from a queue (`ThreadPoolExecutor` is the same with threads, and both have the same `map()` and `submit()`). With 1, 2, 4, 8 and 16 processes, the job took 2.05, 1.06, 0.57, 0.33 and 0.24 s: cores busy 1.0, 2.0, 3.9, 7.4 and 13.5, and **8 times faster** with 16 (1.92 ÷ 0.24). The last doubling gained less, because starting the processes and sending the pieces is now a large part of a quarter of a second. The price comes in three parts.

**1. Starting the processes.** Python has three **start methods** for a new worker process (`calculates.py`, part 5: a pool of 8 runs 8 tasks of 0.2 s, so the time above 0.2 s is the pool's own cost):

```
threads                0.20 s   almost nothing to start
processes, fork        0.26 s   about 0.06 s
processes, forkserver  0.49 s   about 0.29 s
processes, spawn       0.57 s   about 0.37 s
```

- **fork** copies the running process: memory, imported modules and all. Fast, and the workers see the data the main program already had. But copying a process that has other threads running is unsafe (a lock held by another thread at that moment is copied as held, forever), and Python 3.12 warns about it.
- **spawn** starts a fresh Python, which imports the script's modules again (here NumPy and psycopg): slow, but safe. It is the default on Windows and macOS.
- **forkserver** starts one small, clean helper process first, and copies that helper for each worker: safe like spawn, and cheaper per worker once the helper runs.

The default on Linux is **fork in Python 3.12** (ours) and **forkserver from Python 3.14**: "On Unix platforms other than macOS, 'forkserver' is now the default start method (replacing 'fork')", says *What's New in Python 3.14*. With spawn and forkserver, the script must start its work under `if __name__ == "__main__":`, because each worker imports the script again, and without that line it would start the job again itself. And because starting costs this much, a pool is made **once** and reused, never once per request.

**2. Sending every task and its answer.** A worker cannot see the main program's memory, so every task (the function's name and its arguments) and every answer are turned into bytes, sent through a pipe, and turned back into objects. Turning an object into bytes is **pickling** (Python's module `pickle`). The function travels by its name, so it must be defined at the top level of a module: "a function defined in a REPL or a lambda should not be expected to work" (the Python docs of `concurrent.futures`). Part 6 measured the cost:

```
2,000 tiny tasks (add one), 8 threads                 0.02 s   about 11 µs per task
2,000 tiny tasks, 8 processes                         0.34 s   about 171 µs per task
2,000 tiny tasks, 8 processes, 250 tasks per send     0.05 s
```

A tiny task in a process costs about 15 times more than in a thread, almost all of it sending. `map(..., chunksize=250)` sends the tasks in batches of 250, and the cost almost disappears. Rule: **give each process a big piece of work**, not many small ones.

**3. The size of what you send.** The same results, pickled and unpickled once:

```
the job's answer: 1,000 nearest distances               0.01 MB      0.05 ms
every distance, as lists of Python floats              27.81 MB    219.97 ms
every distance, as one NumPy array                     24.70 MB     18.74 ms
```

Lists of 3,088,000 Python numbers took almost 12 times longer to pickle than the same numbers in one NumPy array: each Python float is a separate object to write, while an array is one block of bytes. When the processes gave back every distance instead of only the nearest, the whole job went from **0.39 s to 0.57 s**. Rule: **send little, calculate a lot**: reduce inside the worker (the minimum, a sum, a count), and give back the small result.

### 4. Waiting jobs: threads and async code

The 100 calls to a stand-in service that waits 50 ms per call (`slow_service.py`, a small FastAPI service on port 8124; `waits.py`, part 2; medians):

```
a. one after another                          5.26 s   expected about 5.00 s
b. threads, 10 in the pool                    0.57 s   expected about 0.50 s
b. threads, 100 in the pool                   0.26 s   expected about 0.05 s
c. processes, 8 in the pool (with start-up)   0.74 s   expected about 0.65 s
d. async, all at once                         0.32 s   expected about 0.05 s
d. async, all at once, service waits 0 ms     0.27 s
d. async, semaphore of 10 places              0.61 s   expected about 0.50 s
```

**The arithmetic.** With w calls on their way at once, 100 calls need about ⌈100 ÷ w⌉ rounds of 50 ms. (⌈x⌉, "the ceiling of x", is x rounded up: ⌈100 ÷ 8⌉ = ⌈12.5⌉ = 13.) Ten threads: ⌈100 ÷ 10⌉ = 10 rounds × 0.05 s = 0.50 s; measured 0.57 s. Eight processes: 13 rounds × 0.05 s = 0.65 s, plus starting them; measured 0.74 s.

**Where the rest of the time goes.** With all 100 calls at once, the waits overlap completely, so only one 50 ms is left. But 0.32 s was measured, and the line with **no wait at all** shows why: 100 calls that wait 0 ms took 0.27 s. That is the cost of the calls themselves: opening 100 connections, and the service, whose one thread reads 100 requests, checks them and writes 100 answers (about 2.7 ms of work per call). The same floor explains 100 threads (0.26 s instead of 0.05 s), plus the time to start 100 threads. Async code and threads remove the waiting; they cannot remove work.

**What each tool costs here.** All three overlap the waits; they differ in price.

- **Threads** need no new libraries: the ordinary httpx works. Each thread is a real thread of the operating system, with its own stack (the memory for its function calls; up to 8 MB is set aside for each on this server, `ulimit -s` prints 8192 kB), so thousands of them become heavy. Fine for tens of waits; the pool limits how many.
- **Processes** work, but are the wrong tool: eight whole Pythons were started to wait, and the job was slower than ten threads.
- **Async code** waits for thousands of things in one thread, each task being one small Python object. But every waiting call must be written for async: `httpx.AsyncClient` instead of `httpx.Client`, psycopg's `AsyncConnection` instead of its `Connection`. A semaphore is how you choose how many at once (10 places: ⌈100 ÷ 10⌉ = 10 rounds, 0.61 s), as 'A client that survives errors' did for the model server.

### 5. The trap: a blocking call inside async code

A **blocking** call waits without giving control back to the event loop: `time.sleep()`, the ordinary `httpx.get()`, a database call that is not async, or a long calculation. Inside `async def`, it freezes the one thread of the event loop, and every other task with it. Nothing crashes; everything is only slower. We measured it on both sides.

**On the client** (`waits.py`, part 3): 100 async tasks, each calling the ordinary `httpx.get()` inside `async def`:

```
blocking httpx.get() inside async def          7.01 s
the fix: await asyncio.to_thread(httpx.get)    0.36 s
```

7.01 s: worse than one after another (5.26 s), because `httpx.get()` also opens a new connection for every call. The tasks were async in name only. `await asyncio.to_thread(f, x)` runs `f(x)` in a worker thread and pauses only this task: the same blocking library, made safe. asyncio's default pool has min(32, CPUs + 4) threads, 32 here.

**On the server** (`waits.py`, part 4): 100 requests at once to three endpoints of the stand-in service, each waiting 50 ms in a different way:

```
/wait            async def + await asyncio.sleep     0.30 s
/wait-def        plain def + time.sleep              0.42 s
/wait-blocking   async def + time.sleep (THE TRAP)   5.25 s
```

The trap turned one service into a queue of one: 100 × 50 ms = 5 s. The `def` version was fine, for a reason explained in part 7.

**How to catch it** (`catch_the_trap.py`):

- **The loop's lag.** A small task that wants to wake up every 10 ms notes how late it actually wakes up. Next to a task that waits with `await asyncio.sleep(0.2)`, the worst lag was **0.4 ms**; next to one that blocks with `time.sleep(0.2)`, **200.4 ms**. A service can report this number all the time.
- **asyncio's debug mode** (`asyncio.run(main(), debug=True)`) logs every step of a task that held the loop longer than `loop.slow_callback_duration` (100 ms by default). It printed `Executing <Task ... name='blocking_job' ...> took 0.200 seconds`: the name of the guilty task.
- **The linter.** ruff (the project's code checker) has rules from flake8-async: ASYNC251 flags `time.sleep` inside `async def`, ASYNC210 a blocking HTTP call. Both are on in our ruff 0.17.8, and both fired on the lab's deliberate traps until we marked them with a `noqa` comment ("no quality assurance": skip this rule on this line).

**The fixes:** use the async version of the library (`await asyncio.sleep`, `httpx.AsyncClient`); or hand the blocking call to a thread (`asyncio.to_thread`); or, for a long calculation, to a process pool with `loop.run_in_executor(pool, f, x)`. That last one ran the nearest-seller job as async tasks in **0.34 s** (x5.6, `calculates.py`, part 2, line e), while the event loop stayed free.

### 6. Thread safety: a race, and two fixes

Threads share memory, and that is both their strength and their danger. A **race condition** (a race) is a bug whose result depends on the order in which threads happen to run. The classic one: two threads add one to a shared counter. Each one reads the old value, adds one, and writes; if both read 41 before either writes, both write 42, and one count is lost. It is the **lost update** of 'Transactions and isolation', with threads instead of database sessions.

`race.py`: 8 threads each count 200,000 requests in a shared dictionary `stats["requests"]`, so the end must be 1,600,000 (5 runs of each line in each of three runs of the script, 15 in all; the time is the median):

```
1. counter += 1, no lock          lost 0 every time                    0.09 s
2. stats.get() + 1, no lock       lost 73,037 to 618,174 every time    0.15 s
3. the same inside `with lock:`   lost 0 every time                    9.02 s
4. count locally, add once        lost 0 every time                    0.08 s
```

- **Line 2 is the race.** `stats["requests"] = stats.get("requests", 0) + 1` reads, calls `.get()`, adds and writes. The GIL does not prevent it: the GIL keeps Python's own bookkeeping right, not your read-add-write. A thread can lose the GIL between the read and the write, and in every one of the 15 runs counts vanished: from 73,037 up to 618,174 (39%).
- **Line 1 came out right, by luck.** CPython 3.12 checks whether to hand over the GIL only at certain points (such as the jump back to the top of a loop and the return from a call), and there is no such point inside `counter += 1`. Nothing in the language promises this: it is a detail of this version, and it breaks on Python without the GIL (part 8). Treat every read-change-write of shared data as unsafe.
- **Line 3, a lock.** `threading.Lock()` and `with lock:` let only one thread at a time run the block (the `with` gives the key back even if the block raises). Always right, but **9.02 s**: 1,600,000 times, eight threads queued for one key. When many threads want the same lock all the time, it is **contended**, and the threads spend their time waiting for each other.
- **Line 4, a better design.** Each thread counts in its own local variable, which no other thread can see, and adds its total once, under the lock: 8 locked updates instead of 1,600,000. Right, and as fast as the unsafe versions (0.08 s). Share as little as possible, and lock the rare moments you must.

Async code has fewer races, because a task can lose control only at an `await`. But a read-`await`-write in a task is a race too.

### 7. How Orbit's servers use all this

- **uvicorn runs one process with one event loop.** Every `async def` endpoint runs in that loop, in one thread. Our uvicorn uses asyncio's own loop (the faster uvloop is not installed). `uvicorn --workers 4` would start 4 processes, each with its own loop and its own copy of the app (the default is 1).
- **FastAPI runs a plain `def` endpoint in a thread pool.** Its docs: "When you declare a path operation function with normal `def` instead of `async def`, it is run in an external threadpool that is then awaited, instead of being called directly (as it would block the server)." The pool comes from AnyIO (the library under FastAPI that runs functions in threads): "The default AnyIO worker thread limiter has a value of 40". We measured the 40 (`waits.py`, part 5): 40 requests of 500 ms at once to `/wait-def` took **0.60 s** (one round), 41 requests **1.07 s** (two rounds: the 41st waited for a free thread). That is why `/wait-def` survived `time.sleep` in part 5, and why the trap needs `async def`.
- **The language model server** (`src/orbit/serving/llm_server.py`, from 'Serve the model as an API') declares `chat_completions` with plain `def`, so the long, blocking `generate()` runs in a pool thread while the loop keeps accepting requests. A `threading.Lock` lets only one request use the model at a time, and the streaming part waits for each piece with `await run_in_threadpool(next, pieces, None)`. PyTorch lets go of the GIL inside its calculations on the graphics card, so threads are enough here.
- **The partner's stand-in service** (`src/orbit/pipelines/partner_api.py`, from 'Get data from an API') has plain `def` endpoints that share a dictionary of rate-limit counters, so it guards them with `lock = threading.Lock()` and the comment "FastAPI may run two requests at once in two threads". Exactly the race of part 6, prevented.
- **A model's prediction** is CPU-bound. One prediction of the late-delivery model for one order took a median of **1.8 ms** (1,701 to 1,834 µs in three runs of the command in practice step 2), and most of it is scikit-learn checking the input in Python, which holds the GIL. A plain `def` endpoint looks like the safe choice: it runs in a pool thread and never freezes the loop. But 'A prediction service' measured the opposite for this short work: with 8 requests at once, the thread pool gave 51 requests per second against 146 for `async def`, because the threads take turns on the GIL and every switch costs time (the features step grew from about 4 ms to 32 ms per request). For CPU work of a few milliseconds, running it directly in the loop was faster; for a long blocking call, the pool is still the right place. Either way one process has one GIL, so it can give at most about 1 ÷ 0.0018 s ≈ 550 model predictions per second, fewer with the features, however many threads it has. Beyond that, the answer is more processes: `uvicorn --workers N`, one per core you can spare, each with its own GIL.

### 8. Python without the GIL: the free-threaded build

Since Python 3.13 there is a second **build** of CPython (a version of the program compiled with other settings), called **free-threaded**, in which the GIL is switched off: "Free-threaded execution allows for full utilization of the available processing power by running threads in parallel on available CPU cores" (the Python docs, *Python support for free threading*). What it changes, from the docs:

- **Threads run Python code in parallel.** Our line b (8 threads, 5.02 s) would become a real speed-up, as processes are today, but with shared memory and no pickling.
- **It is a separate program, and optional.** In 3.13 it was experimental. PEP 779 made it "officially supported but still optional" in 3.14; making it the default is left to a future decision. You recognize it by `python -VV` saying "free-threading build", and `sys._is_gil_enabled()` says whether the GIL is off in the running program.
- **It costs speed on one thread**: "roughly 5-10%" in 3.14 (*What's New in Python 3.14*), because the reference counts and other bookkeeping must now be safe without one big lock.
- **Libraries must support it.** Importing a C extension (a library written in C, such as many data libraries) that is not marked as safe without the GIL switches the GIL back on, with a warning. The environment variable `PYTHON_GIL` or the option `-X gil` can force it on or off.
- **Races become more likely, not less.** Our line 1, `counter += 1`, was right by luck under the GIL; without it, threads truly run at the same moment. Locks matter more.

**Orbit stays on 3.12 for now:** `uv run python -VV` prints `Python 3.12.16`, and `pyproject.toml` (the file that lists what the project needs) says `requires-python = ">=3.12,<3.13"`. We did not measure the free-threaded build: it is a separate Python that uv would download, and nothing outside the project is installed in this course without a reason. To try it yourself one day: `uv run --python 3.14t --no-project python labs/124-threads-processes-and-async/race.py` (the "t" asks for the free-threaded build).

### 9. The rule for choosing

| The work | Use | Why (our number) |
|---|---|---|
| Waiting, a few to tens of calls, ordinary libraries | **Threads** (`ThreadPoolExecutor`) | waits overlap: 5.26 s → 0.57 s with 10 threads |
| Waiting, hundreds to thousands of calls, async libraries exist | **Async code** (`asyncio`, `httpx.AsyncClient`, a semaphore) | one thread, cheap tasks: 5.26 s → 0.32 s |
| Calculation in plain Python | **Vectorize first**, then **processes** (`ProcessPoolExecutor`, big pieces, small results) | threads x0.38, processes x5.2 with 8, x8 with 16 |
| Calculation in C that lets go of the GIL (NumPy, hashlib, PyTorch) | **Threads** are enough | NumPy x4.6, SHA-256 x6.0 with 8 threads |
| A blocking call inside async code | `asyncio.to_thread` (waiting) or `run_in_executor` with a process pool (calculating) | 7.01 s → 0.36 s; the job in 0.34 s with the loop free |
| A web service | `async def` with async libraries, or plain `def` (FastAPI's 40 threads); more processes with `--workers` | 40 requests one round, the 41st waits |

And always: measure cores busy first, to know which kind of slow you have.

### Key terms

| Term | Meaning |
|---|---|
| **I/O-bound** | Slow because it waits for input and output (network, disk, database), not because it calculates; cores busy far below 1 |
| **CPU-bound** | Slow because it calculates: the processor is busy all the time; cores busy 1.0 per thread |
| **GIL** | Global interpreter lock: in the usual CPython, only the thread holding it runs Python code; it keeps the reference counts of objects right |
| **Reference count** | The number of names and lists that point to an object; CPython frees the object when it reaches zero |
| **Switch interval** | How long a thread may keep the GIL when another thread asks for it: 5 ms by default (`sys.getswitchinterval()`) |
| **Releasing the GIL** | What a thread does while it waits, or while C code runs without Python objects (hashlib on large data, NumPy loops), so other threads can run |
| **Thread pool / process pool** | A fixed group of threads or processes that take tasks from a queue: `ThreadPoolExecutor`, `ProcessPoolExecutor` |
| **Start method** | How Python makes a worker process: fork (copy this process), spawn (a fresh Python), forkserver (copy a clean helper); fork is Linux's default in 3.12, forkserver from 3.14 |
| **Pickling** | Turning a Python object into bytes (module `pickle`) to send it to another process, and back |
| **Chunksize** | How many tasks a process pool sends to a worker in one message; bigger chunks, less sending |
| **Blocking call** | A call that waits without giving control back to the event loop, such as `time.sleep()` or the ordinary `httpx.get()` |
| **Event loop lag** | How much later than planned a task gets to run; a jump means something blocked the loop |
| **asyncio.to_thread** | Runs a blocking function in a worker thread and lets the task await it, so the event loop stays free |
| **Race condition** | A bug whose result depends on the order in which threads happen to run, such as two threads adding to one counter |
| **Contention** | Many threads wanting the same lock at the same time, so they spend their time waiting for each other |
| **Free-threaded build** | A separate build of CPython (3.13 and later) without the GIL; threads run Python code in parallel, at some cost on one thread |

### Common mistakes

- Adding threads to make plain-Python calculation faster: the GIL lets one thread run at a time, and our job got 2.6 times slower.
- Using processes for many tiny tasks: each one is pickled and sent (about 171 µs against 11 µs in a thread). Send big pieces, or set `chunksize`.
- Giving back big results from a process: 3 million Python floats took 220 ms to pickle. Reduce inside the worker.
- Creating a process pool per request, or forgetting `if __name__ == "__main__":` with spawn or forkserver.
- Calling a blocking function inside `async def`: `time.sleep`, `requests.get`, an ordinary database call, a long calculation. One task freezes all of them (100 requests took 5.25 s instead of 0.30 s).
- Writing `async def` for a FastAPI endpoint that uses a blocking library: plain `def` would have run it in the thread pool.
- Believing the GIL makes your code thread-safe: it protects Python's bookkeeping, not your read-change-write (39% of counts lost).
- Locking every tiny update when the threads could keep their own counts: correct, but about 110 times slower than counting locally (9.02 s against 0.08 s).
- Timing parallel code once on a shared server: other programs move the numbers; repeat and give medians.

### Read more

- Python docs, [*concurrent.futures*](https://docs.python.org/3/library/concurrent.futures.html): the two pools, their default sizes, and what must be picklable.
- Python docs, [*Developing with asyncio*](https://docs.python.org/3/library/asyncio-dev.html): running blocking code, debug mode and slow callbacks.
- Python docs, [*Python support for free threading*](https://docs.python.org/3/howto/free-threading-python.html), and [*What's New in Python 3.14*](https://docs.python.org/3/whatsnew/3.14.html) (the free-threaded build, and the new default start method).
- [PEP 703](https://peps.python.org/pep-0703/), *Making the Global Interpreter Lock Optional in CPython*, and [PEP 779](https://peps.python.org/pep-0779/), *Criteria for supported status for free-threaded Python*.
- FastAPI docs, [*Concurrency and async / await*](https://fastapi.tiangolo.com/async/): when to write `def` and when `async def`.
- AnyIO docs, [*Working with threads*](https://anyio.readthedocs.io/en/stable/threads.html): the pool of 40 threads under FastAPI.
- uvicorn docs, [*Settings*](https://uvicorn.dev/settings/): `--workers` and the event loop.

## Practice

Everything runs in one **terminal** (the text window where you type commands), in the project folder: `cd ~/orbit`. No graphics card is needed. Only `calculates.py` reads the shop's database (the PostgreSQL container `orbit-postgres` must be running), and only with SELECT queries: nothing is written anywhere.

This is a **Lab** iteration: the experiment is ready, in [`labs/124-threads-processes-and-async/`](../../labs/124-threads-processes-and-async/) (`labs/` holds one folder per experiment, with its scripts and its results). You run the four scripts and read what each number says. The server is shared, so your times will differ a little from ours; the ratios ("x5.2") hold far better than the seconds.

### 1. The waiting job, four ways (3 min)

```bash
uv run python labs/124-threads-processes-and-async/waits.py
```

`uv run` runs the script with the project's libraries. It takes about two and a half minutes (`--repeats 2` makes it faster). It starts the stand-in service [`slow_service.py`](../../labs/124-threads-processes-and-async/slow_service.py) on port 8124 (a **port** is the numbered door of a computer that a service listens on; `--port 8200` picks another if 8124 is taken) and stops it at the end. While it runs, open [`waits.py`](../../labs/124-threads-processes-and-async/waits.py): the four ways are four short functions, `sequential()`, `with_threads()`, `with_processes()` and `all_at_once()`. Our first run (the theory gives the medians of three runs; all three are in `results.md`):

```
=== 2. The job: 100 calls of GET /wait?ms=50 ===
  a. one after another                           5.26 s   (runs 5.24 to 5.27 s)   expected about 5.00 s
  b. threads, 10 in the pool                     0.57 s   (runs 0.56 to 0.57 s)   expected about 0.50 s
  b. threads, 100 in the pool                    0.28 s   (runs 0.25 to 0.30 s)   expected about 0.05 s
  c. processes, 8 in the pool (with start-up)    0.74 s   (runs 0.73 to 0.91 s)   expected about 0.65 s
  d. async, all at once                          0.32 s   (runs 0.31 to 0.47 s)   expected about 0.05 s
  d. async, all at once, service waits 0 ms      0.27 s   (runs 0.27 to 0.30 s)
  d. async, semaphore of 10 places               0.61 s   (runs 0.59 to 0.61 s)   expected about 0.50 s

=== 3. The trap on the client side: a blocking call inside async code ===
  blocking httpx.get() inside async def          7.01 s   (runs 7.00 to 7.10 s)   expected about 5.00 s
  the fix: await asyncio.to_thread(httpx.get)    0.35 s   (runs 0.33 to 0.38 s)   expected about 0.20 s

=== 4. The server side: 100 requests sent at once to each endpoint ===
  /wait           async def + await asyncio.sleep   0.32 s   (runs 0.31 to 0.41 s)   expected about 0.05 s
  /wait-def       plain def: FastAPI's 40 threads   0.46 s   (runs 0.44 to 0.48 s)   expected about 0.15 s
  /wait-blocking  async def + time.sleep: THE TRAP   5.25 s   (runs 5.22 to 5.25 s)   expected about 5.00 s

=== 5. The size of FastAPI's thread pool: 40 and 41 requests of 500 ms ===
  /wait-def, 40 requests at once                 0.61 s   (runs 0.60 to 0.64 s)   expected about 0.50 s
  /wait-def, 41 requests at once                 1.07 s   (runs 1.05 to 1.10 s)   expected about 1.00 s
```

Look at: the "expected" column, which is ⌈100 ÷ w⌉ rounds of 50 ms; the line with 0 ms, the floor that async code cannot go below; the trap at 7.01 s and 5.25 s; and the jump from 40 to 41 requests.

### 2. The calculating job, four ways, and the price of processes (4 min)

```bash
uv run python labs/124-threads-processes-and-async/calculates.py
```

About three minutes. It reads the positions of the sellers and of the customer areas from the database once (the average of each zip code's rows in the table `geolocation`, without the few rows that lie outside Brazil, as in 'Broadcasting: math without loops'), then times every way 3 times. While it runs, read `nearest_sellers()` in [`calculates.py`](../../labs/124-threads-processes-and-async/calculates.py): two plain Python loops and the haversine formula, so the thread that runs it needs the GIL (the global interpreter lock: only the thread that holds it runs Python code) all the time. Then `cpu_seconds()`: `resource.getrusage()` asks the operating system for the processor time of this program and of its finished child processes, which gives "cores busy". Our first run, shortened (the theory gives the medians of three runs; all three are in [`results.md`](../../labs/124-threads-processes-and-async/results.md)):

```
=== 2. The job four ways (medians of 3 runs) ===
  a. one after another                         2.00 s  (runs 1.97 to 2.18)  cores busy  1.0
  b. 8 threads                                 4.71 s  (runs 4.28 to 4.92)  cores busy  1.0  x0.4
  c. 8 processes (with start-up)               0.39 s  (runs 0.36 to 0.40)  cores busy  6.6  x5.1
  d. async tasks                               2.39 s  (runs 2.35 to 2.49)  cores busy  1.0  x0.8
  e. async tasks + 8 processes                 0.37 s  (runs 0.32 to 0.42)  cores busy  7.1  x5.4

=== 4. Calculations that let go of the GIL, in threads ===
  SHA-256 of 8 x 32 MB, one after another      0.60 s  (runs 0.60 to 0.62)  cores busy  1.0
  SHA-256 of 8 x 32 MB, 8 threads              0.10 s  (runs 0.10 to 0.10)  cores busy  7.6  x5.8
  NumPy haversine, one after another           1.77 s  (runs 1.76 to 1.77)  cores busy  1.0
  NumPy haversine, 8 threads                   0.35 s  (runs 0.35 to 0.36)  cores busy  7.0  x5.0

=== 6. Sending data to a process and back: pickling ===
  2,000 tiny tasks, 8 threads                  0.03 s  (runs 0.03 to 0.04)  cores busy  1.0
  2,000 tiny tasks, 8 processes                0.33 s  (runs 0.33 to 0.34)  cores busy  2.3
  2,000 tiny tasks, 8 processes, 250 a send    0.05 s  (runs 0.04 to 0.06)  cores busy  2.5
  pickle every distance, as lists of Python floats       27.81 MB    219.97 ms
  pickle every distance, as one NumPy array              24.70 MB     19.92 ms
  c. 8 processes, nearest only (part 2)        0.39 s  (runs 0.37 to 0.39)  cores busy  6.7
  c. 8 processes, every distance back          0.58 s  (runs 0.58 to 0.62)  cores busy  5.1
```

Look at: "cores busy 1.0" next to 8 threads (the GIL, in one number); the same 8 threads at 7.0 and 7.6 cores busy in part 4 (C code without the GIL); and in part 6, how the size and the shape of what is sent change the time. The first line of part 2 checks the answer: the median distance from a customer area to its nearest seller is 2.4 km, and the threads and the processes must give exactly the same list (the script stops with an error if they do not).

Then time one prediction of the late-delivery model, the number that part 7 of the theory uses. It loads `models/delivery/first_model.joblib`, the model file of 'The first model, end to end' (if it is missing, `uv run python -m orbit.models.delivery.train` makes it again). About 5 seconds:

```bash
uv run python -c "
from orbit.models.delivery.train import MODEL_FILE, load_model, made_up_orders, time_one_order
model = load_model(MODEL_FILE)            # the saved pipeline: fill holes, scale, logistic regression
order = made_up_orders().iloc[:1]         # one made-up order, as a live service gets it
print(f'one prediction: {1e6 * time_one_order(model, order, repeats=200):.0f} us')  # median of 200
"
```

We got 1,701, 1,834 and 1,789 µs in three runs: about 1.8 ms.

### 3. The race and its fixes (2 min)

```bash
uv run python labs/124-threads-processes-and-async/race.py
```

About 45 seconds, most of it in the locked version, which is slow on purpose. Open [`race.py`](../../labs/124-threads-processes-and-async/race.py) and compare `get_plus_one()` with `count_locally_then_add()`: the same counting, with a shared value touched 200,000 times per thread, or once. Your lost counts will be different numbers from ours (a race depends on timing), but line 2 should lose counts in every run, and lines 3 and 4 never.

### 4. Catch the trap (1 min)

```bash
uv run python labs/124-threads-processes-and-async/catch_the_trap.py
```

About five seconds. It runs a task that blocks the **event loop** (the part of asyncio that switches between tasks) next to a small watcher task, and reports the **lag**: how much later than planned the watcher got to run. Our output (the same in three runs):

```
=== 1. The lag of the event loop (the worst wake-up, in ms) ===
  await asyncio.sleep(0.2): worst lag    0.4 ms
  time.sleep(0.2):          worst lag  200.4 ms

=== 2. asyncio's debug mode names the task that blocked ===
  log: Executing <Task finished name='blocking_job' coro=<blocking_job() done, defined at .../catch_the_trap.py:60> ...> took 0.200 seconds
```

Then see the linter (ruff, the program that checks the project's code for mistakes and style) catch the same trap. Remove `  # noqa: ASYNC251  (the trap, on purpose)` from the line `time.sleep(0.2)` in `catch_the_trap.py`, run `uv run ruff check labs/124-threads-processes-and-async/`, read the message `ASYNC251 Async functions should not call time.sleep`, and put the comment back (`git checkout labs/124-threads-processes-and-async/catch_the_trap.py` restores the file).

### What you built

- A lab that runs one waiting job and one calculating job one after another, in threads, in processes and as async code, with the command for every number: [`labs/124-threads-processes-and-async/`](../../labs/124-threads-processes-and-async/) (`waits.py`, `calculates.py`, `race.py`, `catch_the_trap.py`, the stand-in service `slow_service.py`, and `results.md`)
- Numbers for the GIL (8 threads: cores busy 1.0, 2.6 times slower), for C code without it (4.6 to 6 times faster in threads), for the cost of processes (start-up, sending, pickling), for the blocking-call trap on both sides, and for a race and its two fixes
- The measured size of FastAPI's thread pool (40), and the rule for choosing, which 'A prediction service' and 'Review: ship the first model' build on

## Quiz after

Ten questions about what you ran and read. A few words used below: a **thread** is a line of work inside a program, sharing its memory; a **process** is a separate running program with its own memory; the **GIL** (global interpreter lock) lets only one thread of a Python program run Python code at a time; **async code** runs many tasks in one thread, and its **event loop** switches between them at each `await`; **cores busy** is processor time ÷ clock time. Answer all 10 first, then check them in [Answers: quiz after](#answers-quiz-after).

**1.** The nearest-seller job in plain Python took 1.92 s one after another and 5.02 s in 8 threads, with cores busy 1.0 in both. What explains it?

- A. The GIL: only one thread runs Python code at a time, so the 8 threads used one core between them, and handing the GIL back and forth every few milliseconds cost extra time
- B. The server has only one core
- C. Each thread calculated the whole job again, 8 times
- D. Threads cannot calculate; they can only wait for the network

**Your answer:**

**2.** In the same script, 8 threads made SHA-256 hashing 6.0 times faster (cores busy 7.3). Why did threads help here and not in question 1?

- A. SHA-256 is an I/O-bound job that waits for the disk
- B. hashlib starts a separate process for each block
- C. The blocks were smaller than the switch interval
- D. hashlib does its work in C and lets go of the GIL while it hashes data longer than 2,047 bytes, so the 8 threads really ran at the same time

**Your answer:**

**3.** 100 async tasks that each called the ordinary `httpx.get()` inside `async def` took 7.01 s, longer than one after another (5.26 s). What happened?

- A. The service refused async clients and answered slowly on purpose
- B. The semaphore allowed only one call at a time
- C. asyncio ran out of threads
- D. `httpx.get()` blocks without an `await`, so the event loop never got control back and the calls ran one after another; each also opened a new connection, which made it slower than one reused client

**Your answer:**

**4.** 40 requests of 500 ms at once to the plain `def` endpoint `/wait-def` took 0.60 s; 41 requests took 1.07 s. Why the jump?

- A. The 41st request was refused and sent again
- B. uvicorn handles at most 40 connections
- C. FastAPI runs plain `def` endpoints in a pool of 40 threads (AnyIO's default limit); the 41st request waited for a free thread, so the job needed two rounds of 500 ms instead of one
- D. The event loop was blocked by the 41st request's `time.sleep`

**Your answer:**

**5.** With 8 processes, giving back every distance instead of only the nearest made the job go from 0.39 s to 0.57 s. Why?

- A. The processes calculated more distances
- B. The workers ran out of memory and slowed down
- C. The start method changed from fork to spawn
- D. Every answer is pickled (turned into bytes) in the worker, sent, and unpickled: 3 million Python floats in lists are 27.8 MB that took about 220 ms to pickle and unpickle, against 0.01 MB for the nearest distances

**Your answer:**

**6.** A pool of 8 processes cost about 0.06 s to start with fork, and about 0.37 s with spawn. Why is spawn slower?

- A. spawn starts a fresh Python for each worker, which imports the script's modules again (NumPy, psycopg); fork copies the running process, with everything already imported
- B. spawn runs the tasks twice to check them
- C. spawn starts 80 workers instead of 8
- D. fork does not really start new processes; it uses threads

**Your answer:**

**7.** Without a lock, `stats["requests"] = stats.get("requests", 0) + 1` lost up to 618,174 of 1,600,000 counts, while `counter += 1` lost none on our Python 3.12. What is the right conclusion?

- A. `+=` is always safe in Python, and `.get()` is not
- B. The GIL makes all code safe; the lost counts were a bug of the dictionary
- C. Both are races: a thread can lose the GIL between reading and writing; `+=` came out right only because of where CPython 3.12 happens to hand the GIL over, which nothing promises and which fails without the GIL
- D. The counter must be a global variable to be safe

**Your answer:**

**8.** Putting the update inside `with lock:` gave the right count in 9.02 s; letting each thread count locally and add its total once under the lock gave the right count in 0.08 s. Why so different?

- A. The second way skips some counts
- B. In the first way, 8 threads queued for one lock 1,600,000 times (contention); in the second, each thread took the lock once, 8 times in all
- C. `with lock:` turns the threads into processes
- D. Local variables are calculated in C

**Your answer:**

**9.** The nearest-seller job as async tasks (`async def` pieces run with `asyncio.gather`) took about as long as one after another, with cores busy 1.0. Why did async code not help?

- A. asyncio.gather runs the tasks in reverse order
- B. Async code needs a semaphore to run in parallel
- C. Async code is one thread that switches tasks only at an `await`; the calculation has no `await` and nothing to wait for, so the pieces ran one after another
- D. The event loop runs tasks in processes, and their start-up took the time

**Your answer:**

**10.** 2,000 tiny tasks (add one to a number) took 0.02 s in 8 threads, 0.34 s in 8 processes, and 0.05 s in 8 processes with `chunksize=250`. What does that show?

- A. Processes calculate additions more slowly than threads
- B. In a process pool every task and every answer is pickled and sent through a pipe; with a tiny task that sending is almost all the cost, and sending 250 tasks per message removes most of it
- C. `chunksize` makes each worker use more cores
- D. Threads are always faster than processes

**Your answer:**

**Done?** Check yourself in [Answers: quiz after](#answers-quiz-after).

## Interview questions

After this iteration you can answer these. Pick two, say your answer out loud in under 2 minutes, then compare with the [model answers](#answers-interview-questions) at the end of this page.

A few words appear in almost every question:

- **Thread / process:** a line of work inside a program, sharing its memory / a separate running program with its own memory.
- **GIL:** the global interpreter lock of CPython (the usual Python): only one thread of a program runs Python code at a time.
- **I/O-bound / CPU-bound:** slow because it waits (network, disk, database) / slow because it calculates.
- **asyncio:** Python's library for async code: one thread, an event loop that switches between tasks at each `await`.

### Python and serving

**1. What is the GIL? When do you use threads, processes or asyncio?**

*Think of the reference counts the GIL protects, of when it is let go (waiting, C code), of our three numbers (8 threads x0.38, 8 processes x5.2, NumPy in threads x4.6), and of the cost of each tool.*

**2. Your FastAPI endpoint is `async def` and calls a library that blocks. What happens under load, and how do you fix it?**

*Think of one event loop in one thread, of 100 requests that took 5.25 s instead of 0.30 s, of plain `def` and its pool of 40 threads, of `asyncio.to_thread`, and of how you would find the problem (lag, debug mode, the linter).*

**3. A feature takes 30 minutes to compute in pure Python on one core. How would you make it faster?**

*Think of vectorizing first, then processes; of the size of each piece, chunksize, and what is sent back; of start methods and reusing one pool; and of measuring cores busy before and after.*

**4. What is a race condition? Show one and fix it.**

*Think of read-change-write on shared data, of why the GIL does not prevent it, of a lock and its cost under contention, and of a design that shares less (local counts, a queue, one owner).*

**5. How many workers should a pool have?**

*Think of CPU-bound (about the cores you may use; Python's default for processes is all of them) against I/O-bound (as many waits as the other side allows: a semaphore, a rate limit), and of uvicorn's `--workers`.*

**6. What changes with free-threaded Python?**

*Think of 3.13 (experimental), 3.14 (supported, optional, PEP 779), the cost on one thread, C extensions that switch the GIL back on, and races that become more likely.*

### From the question banks

The folder [questions/](../../questions/) holds three lists of interview questions, with an estimate of how often each one is asked: **AI** (AI engineering), **DE** (data engineering) and **ML** (machine learning engineering). This is the one this page answers:

| Bank | Question (in our words) | Where the answer is |
|---|---|---|
| ML 460 | What is the GIL, and when do you use threading, multiprocessing or asyncio? | Theory parts 1 to 5 and 9; interview questions 1 and 2; practice steps 1 and 2 |

## Finish

1. Add a row for this iteration to the [progress table](../README.md#progress), with your two quiz scores and the date, for example:

```
| 124 | [Threads, processes and async](phase-11-ship-the-first-model/124-threads-processes-and-async.md) | Lab | 7/10 | 9/10 | 2027-05-20 |
```

2. Add what you measured to the [scoreboard](../../docs/scoreboard.md), with your own numbers from the practice (put the next free number in the first column):

```
| N | 124 · Threads, processes and async | Waiting job: 100 calls to a stand-in service that waits 50 ms; calculating job: nearest of 3,088 sellers for 1,000 customer areas in plain Python; Python 3.12.16, 80 logical CPUs, shared server, medians of 3 runs | waiting: one after another 5.26 s, 10 threads 0.57 s, 8 processes 0.74 s, async 0.32 s (floor 0.27 s); calculating: one after another 1.92 s, 8 threads 5.02 s (cores busy 1.0), 8 processes 0.37 s, 16 processes 0.24 s; NumPy 8 threads x4.6, SHA-256 8 threads x6.0 | blocking call in async: client 7.01 s, server 5.25 s; FastAPI pool: 40 requests 0.60 s, 41 requests 1.07 s; race: 73,037 to 618,174 of 1,600,000 lost, lock 9.02 s, local counts 0.08 s; one prediction 1.8 ms | `uv run python labs/124-threads-processes-and-async/waits.py` (also `calculates.py`, `race.py`) |
```

3. Update the counts in the README (how many iterations you have finished, how ready you are for each interview, how far the next milestone is):

```bash
uv run python scripts/build_roadmap.py
```

4. Save a snapshot of your work in git (the project's history) and upload it:

```bash
git status
git add -A
git commit -m "Iteration 124: threads, processes and async"
git push
```

## Answers

The answers to both quizzes and the model answers to the interview questions.

### Answers: quiz before

**1. B.** Taught in 'A client that survives errors': a function written with `async def` is a coroutine function; calling it does not run its body, it makes a coroutine object, a task that can be paused and resumed. It runs only when something awaits it or hands it to an event loop (`asyncio.run(job)`, `asyncio.gather(...)`). Forgetting the `await` is a classic bug: Python warns "coroutine ... was never awaited", and nothing happened.
*Why not the others:* A: async code runs in one thread, and nothing runs at the call. C: processes are a different tool (`ProcessPoolExecutor`). D: calling it anywhere is allowed; it only does not run yet.

**2. B.** Taught in 'A client that survives errors': at an `await` on something that is not ready, the task gives control back to the event loop, which runs another task that can go on, and resumes the first one when its answer has arrived. Like a waiter who hands an order to the kitchen and serves other tables while it cooks.
*Why not the others:* A: that is what blocking code does, and it is exactly what async code avoids. C: no thread is started; it is all one thread. D: nothing is canceled or retried at an `await`.

**3. D.** Taught in 'Get data from an API': the partner allows 3 requests per second for each key, whatever the number of connections. Sending more at once only meets the limit sooner and collects 429 answers with `Retry-After`. Concurrency helps only when the other side can and may serve more.
*Why not the others:* A: httpx can send many requests at once (`AsyncClient`, or several threads). B: async code works with any server. C: the partner's server is a FastAPI service that accepts many connections; the limit is the rate, per key.

**4. C.** Taught in 'Get data from an API': uvicorn is the program that runs a FastAPI server. It listens on a port, reads each request, hands it to the app and sends back the answer; `--factory` tells it that `app_from_env` is a function that builds the app (after reading the settings from the environment), and `--port 8000` is the door.
*Why not the others:* A: httpx is the client that sends requests; uvicorn is on the server's side. B: the stand-in service reads the shop's CSV files; uvicorn holds no data. D: that is ruff, the linter.

**5. D.** Taught in 'Generators, decorators and context managers': `with` calls `__enter__` at the start and `__exit__` at the end however the block ends, with an error or without. So the file is closed (and `with lock:` gives the lock back) even when the block raises. The error then goes on, unless `__exit__` returns True, which suppresses it.
*Why not the others:* A: the error is hidden only if `__exit__` returns True. B: nothing is run again. C: running the cleanup in every case is the whole point of `with`.

**6. C.** Taught in 'Generators, decorators and context managers': `@timed` above a `def` is a short way of writing `total_fares = timed(total_fares)`. `timed` takes the function and returns a wrapper; from then on the name `total_fares` points to the wrapper, which starts the clock, calls the original and writes the time.
*Why not the others:* A: nothing runs when the function is defined; the timing happens at each later call. B: a decorator can do anything its code says, but `@timed` adds no thread. D: type hints are written in the `def` line, not by a decorator.

**7. A.** Taught in 'How fast is your code?': inside one run, the median ignores a few slow calls; but if the whole run happens during a busy moment of the server, every timing in it is slow, and the median moves too. So repeat the whole measurement at different moments and give the median with the range. This page did that: three runs of each script.
*Why not the others:* B: the timer was the same in every run; the server was not. C: a set search does the same steps for the same input. D: the warm-up is one untimed call inside each run, not whole runs.

**8. A.** Taught in 'pandas, Polars and DuckDB': CPU time counts the work of all cores added up, and wall time the time that passed, so their ratio is how many cores worked on average: 13.94 ÷ 0.60 ≈ 23. This page uses the same number: 8 threads in plain Python gave 1.0, 8 processes 6.9.
*Why not the others:* B: that is the inverse, below 1 for parallel work. C: a difference of seconds says nothing about how many cores. D: the operating system reports both times (`resource.getrusage`).

**9. D.** Taught in 'Python traps that interviewers love': `=` never copies; it sticks one more name on the same object. Changing the dictionary through `job_settings` changes what `DEFAULT_SETTINGS` shows, for every later job in the same program. The same idea is behind this page's races: threads share one memory, so a shared object is changed for all of them.
*Why not the others:* A: `=` does not copy (`copy.deepcopy` would). B: a dictionary can change, so there is no error. C: nothing was copied at any level.

**10. C.** Taught in 'Run it every night: cron': with `--nonblock`, a second run leaves at once with exit code 75 instead of waiting. If the first run hangs, waiting runs would pile up behind it unseen; since the job is idempotent (running it again gives the same result), a run that did not happen loses nothing, and the next scheduled run or a person tries again. (`flock --wait 600` is the middle way.)
*Why not the others:* A: without `--nonblock`, flock waits. B: cron does not read exit codes to restart jobs. D: waiting does not touch the lock file.

### Answers: quiz after

**1. A.** The GIL lets one thread run Python code at a time. Eight threads took turns on one core (cores busy 1.0), and each hand-over of the GIL (at most every 5 ms, the switch interval) made the operating system wake another thread, often on another core with a cold cache. So 5.02 s against 1.92 s.
*Why not the others:* B: 8 processes kept 6.9 cores busy, and 16 kept 13.5: the server has many cores. C: the 16 pieces were shared out, and the answer was checked against the sequential one. D: threads calculate fine; they cannot run Python code at the same moment.

**2. D.** hashlib hashes in C and lets go of the GIL for data longer than 2,047 bytes; while one thread hashes its 32 MB block, the others hash theirs on other cores. Cores busy 7.3, and 0.60 s became 0.10 s. NumPy's loops did the same (x4.6).
*Why not the others:* A: the blocks were already in memory; the job only calculated (cores busy 1.0 alone). B: no process was started; they were 8 threads. C: hashing a 32 MB block takes far longer than 5 ms; it is the C code, not the size, that matters.

**3. D.** `httpx.get()` waits for the answer without `await`, so the one thread of the event loop is stuck in it, and no other task can run: the 100 calls ran one after another. Each call also built a new client and opened a new connection, which the sequential version (one reused client) did not, so it was even slower. The fix, `await asyncio.to_thread(httpx.get, url)`, took 0.36 s.
*Why not the others:* A: the service answered every call after 50 ms, as always. B: there was no semaphore in that test. C: no thread was used at all; that was the problem.

**4. C.** FastAPI runs plain `def` endpoints in AnyIO's pool, which allows 40 threads by default. 40 requests got a thread each and all waited their 500 ms together (0.60 s); with 41, one request waited for the first free thread and then its own 500 ms (1.07 s).
*Why not the others:* A: no request was refused; all answered 200. B: uvicorn accepted 100 connections at once in part 4 without trouble. D: in a plain `def` endpoint, `time.sleep` blocks only its pool thread, not the event loop.

**5. D.** A process pool sends answers as pickled bytes. The nearest distances are 1,000 numbers (0.01 MB); every distance is 3,088,000 Python floats in lists, 27.8 MB, which took about 220 ms to pickle and unpickle, plus the sending. Reduce inside the worker, and send the small result.
*Why not the others:* A: both versions calculated exactly the same 3,088,000 distances. B: 28 MB is small for this server. C: the start method was the default (fork) in both.

**6. A.** spawn starts a new Python for each worker, which must import the script's modules again before it can run a task. fork copies the running process with everything already loaded, so its workers are ready almost at once. forkserver is between the two (0.29 s): it copies a small clean helper. From Python 3.14, Linux's default is forkserver.
*Why not the others:* B: tasks run once in every start method. C: the pool had 8 workers in each case (`ProcessPoolExecutor(8)`). D: fork creates real processes, each with its own memory and GIL.

**7. C.** Both lines read a shared value, add one and write it back, and another thread can run in between. With `.get()`, a call comes between the read and the write, where CPython 3.12 may hand the GIL over, and counts got lost. `counter += 1` has no such point inside it on this version, so it happened to come out right. That is a detail of one version, not a promise, and it fails on the free-threaded build. Protect every read-change-write of shared data.
*Why not the others:* A: `+=` is not safe on shared data; it was lucky here. B: the GIL protects Python's own bookkeeping (reference counts), not your logic. D: `counter` was a global, and that does not make it safe.

**8. B.** A lock that 8 threads want 1,600,000 times is contended: most of the time is spent waiting, waking and handing over. Counting in a local variable needs no lock at all, and the 8 totals are added under the lock, 8 locked updates in all. Same right answer, 0.08 s against 9.02 s.
*Why not the others:* A: both ways gave exactly 1,600,000 in every run. C: a lock does not start processes. D: both ways are plain Python; the difference is the number of lock hand-overs.

**9. C.** asyncio runs all its tasks in one thread and switches only when a task reaches an `await`. A calculation with no `await` runs from start to end before any other task can start, so the pieces ran one after another (cores busy 1.0). Async code helps only when there is something to wait for; to calculate in parallel, hand the pieces to a process pool (`run_in_executor`: 0.34 s).
*Why not the others:* A: the order changes nothing, and gather keeps the order. B: a semaphore only limits how many tasks run; it cannot make one thread calculate twice. D: the event loop runs tasks in its own thread, not in processes.

**10. B.** Each task in a process pool is pickled, sent through a pipe, unpickled, run, and its answer sent back the same way. For a tiny addition that sending is nearly all of the cost (about 171 µs per task, against 11 µs in a thread). With `chunksize=250`, 250 tasks travel in one message, and the cost almost disappears (0.05 s).
*Why not the others:* A: an addition takes the same time in any process; the difference is the sending. C: each worker is still one process with one GIL. D: for the calculating job, 8 processes were more than 13 times faster than 8 threads (0.37 s against 5.02 s).

### Answers: interview questions

Read these only after you have answered out loud. The words in **bold** are the proper technical terms: use them in a real interview. The plain explanation next to each one is for you, so you understand what you are saying.

#### 1. What is the GIL? When do you use threads, processes or asyncio?

- **The GIL** (global interpreter lock) is a mutex in **CPython**: only the thread that holds it executes Python **bytecode** (the small instructions Python code is turned into). It protects the interpreter's internal state, above all **reference counting**, and keeps single-threaded code and C extensions simple and fast. The holder is asked to release it after the **switch interval** (5 ms) when another thread waits.
- **It is released** during blocking I/O (sockets, files, `time.sleep`) and by C code that does not touch Python objects: hashlib on large buffers, NumPy's loops, PyTorch kernels, many compression and database drivers.
- **Consequences, measured on our server** (80 logical CPUs, Python 3.12): pure-Python CPU work in 8 threads took 5.02 s against 1.92 s sequential (cores busy 1.0: GIL contention); in 8 processes 0.37 s (x5.2), 16 processes x8. NumPy haversine in 8 threads x4.6, SHA-256 x6.0.
- **Choose:**
  - **I/O-bound, moderate concurrency, blocking libraries:** **threads** (`ThreadPoolExecutor`): 100 calls of 50 ms, 5.26 s → 0.57 s with 10 threads.
  - **I/O-bound, high concurrency:** **asyncio** with async libraries (`httpx.AsyncClient`, `asyncpg` or psycopg's async connection), a **semaphore** to bound in-flight requests: 0.32 s, with a floor of 0.27 s set by the per-request work.
  - **CPU-bound pure Python:** vectorize first; then **processes** (`ProcessPoolExecutor`), with big chunks and small results; mind **pickling** and **start-up** (fork 0.06 s, spawn 0.37 s for 8 workers); reuse one pool.
  - **CPU-bound in GIL-releasing C code:** threads are enough, and share memory.
  - **Mixing:** in async code, `asyncio.to_thread` for blocking calls and `loop.run_in_executor(process_pool, ...)` for CPU work.
- **Future:** the **free-threaded build** (3.13 experimental, 3.14 officially supported but optional, PEP 779) removes the GIL, at roughly 5-10% single-thread cost, with C extensions needing to opt in.

#### 2. Your FastAPI endpoint is `async def` and calls a library that blocks. What happens under load, and how do you fix it?

- **What happens:** uvicorn runs one **event loop** per worker process, in one thread, and FastAPI calls `async def` endpoints directly in it. A blocking call (sync HTTP client, sync DB driver, `time.sleep`, heavy CPU) holds that thread, so every other request, and even health checks, waits. Throughput collapses to one request at a time: our 100 requests of 50 ms took **5.25 s** instead of 0.30 s. No error, only latency, often seen as p99 spikes and timeouts.
- **Fixes:**
  - Use an async library and `await` it (`httpx.AsyncClient`, async DB driver).
  - Or declare the endpoint with plain **`def`**: FastAPI then runs it in AnyIO's **thread pool** (40 threads by default; we measured 40 requests in one round, 41 in two). Raise the limit with `to_thread.current_default_thread_limiter().total_tokens` if needed.
  - Or wrap the call: `await asyncio.to_thread(f, ...)` / `run_in_threadpool`.
  - For CPU-heavy work: a **process pool** (`run_in_executor`), or more uvicorn **workers**, or move it to a separate service or queue.
- **Finding it:** event-loop **lag** monitoring (ours: 0.4 ms normal, 200 ms with a blocking sleep), asyncio **debug mode** (`slow_callback_duration`, which names the task), the linter (ruff's **ASYNC** rules, such as ASYNC210 and ASYNC251), and profiling (py-spy shows the loop thread stuck in a sync call).

#### 3. A feature takes 30 minutes to compute in pure Python on one core. How would you make it faster?

- **Measure first:** is it CPU-bound (cores busy ≈ 1.0) or waiting? Profile to find the hot loop.
- **Vectorize** with NumPy, pandas, Polars or SQL: often the biggest win (here, the NumPy haversine did 14.8 times more distances in less time than the plain loop; 'Broadcasting: math without loops' measured 15 times on its table).
- **Then parallelize with processes** if it is still CPU-bound pure Python: `ProcessPoolExecutor` with as many workers as cores you may use (Python's default is all of them, 80 here, which is rude on a shared server), **big chunks** (`chunksize`, or pieces of rows), **reduce in the worker** and return small results (returning all distances cost 0.39 → 0.57 s), avoid sending big inputs per task (fork inheritance, `initializer`, shared memory, or each worker reads its own slice from disk).
- **Create the pool once**, guard with `if __name__ == "__main__":`, mind the start method (fork is fast but unsafe with threads; forkserver is the default from 3.14).
- **Beyond one machine:** Spark or Dask; or compiled code (Numba, Cython, Rust) that releases the GIL, then threads.
- **Check the speed-up honestly:** medians of several runs on a shared server, and the same answer as the sequential version.

#### 4. What is a race condition? Show one and fix it.

- **Definition:** the result depends on the **interleaving** of threads accessing shared mutable state without synchronization. Classic: `count = count + 1` is read, modify, write; two threads read the same value and one update is lost (the lost update of databases).
- **Ours:** 8 threads × 200,000 increments of `stats["requests"] = stats.get("requests", 0) + 1` lost 73,037 to 618,174 of 1,600,000 (15 runs). `counter += 1` lost none on CPython 3.12, but only because 3.12 does not switch threads inside that statement: an implementation detail, not a guarantee, and not true on the free-threaded build.
- **The GIL does not help:** it makes single bytecodes and the interpreter's bookkeeping safe, not multi-step logic.
- **Fixes:**
  - **A lock** around the critical section (`with lock:`): correct, but under **contention** slow (9.02 s).
  - **Share less**: thread-local counts merged once (0.08 s), or one owner thread fed by a `queue.Queue`, or immutable data.
  - Atomic primitives where available (`itertools.count` is a known CPython trick; databases: `UPDATE ... SET n = n + 1`, or `SELECT ... FOR UPDATE`).
- **In async code:** races are rarer (switches only at `await`), but a read-`await`-write is still one; use `asyncio.Lock`.
- Locks bring their own bugs: **deadlock** (two threads each hold one lock and wait for the other's); keep critical sections small and take locks in a fixed order.

#### 5. How many workers should a pool have?

- **CPU-bound:** about the number of cores you can use; more only adds switching. Our job: 8 processes x5.8, 16 processes x8, on a server with 40 cores shared with others. Python's default `ProcessPoolExecutor()` uses `os.cpu_count()` (80 here), too many on a shared machine. In containers, check the CPU limit, not the machine's count.
- **I/O-bound:** limited by the other side, not by cores: the service's capacity, its **rate limit**, the database's connection limit. Threads: `ThreadPoolExecutor`'s default is min(32, CPUs + 4); async: a **semaphore** sized from the limits. Little's law gives a start: in-flight = rate × latency (for example 200 requests per second × 0.05 s = 10 in flight).
- **Web servers:** uvicorn `--workers N` processes (often about one per core for CPU-heavy apps), each with an event loop and, for `def` endpoints, a pool of 40 threads. Measure p50 and p99 under load and adjust.

#### 6. What changes with free-threaded Python?

- Since **3.13**, CPython can be built without the GIL (`--disable-gil`; executables like `python3.13t`). In 3.13 it was **experimental**; **PEP 779** made it **officially supported but optional** in 3.14. It is not the default.
- **Gains:** CPU-bound threads run in parallel with shared memory, no pickling and no process start-up.
- **Costs:** single-thread slowdown of roughly 5-10% in 3.14, more memory; C extensions must declare support, or importing them re-enables the GIL (with a warning); `PYTHON_GIL=0/1` or `-X gil` to force. Check with `sys._is_gil_enabled()`.
- **Code impact:** latent races appear (code that was right by luck under the GIL); libraries must be thread-safe; the switch interval no longer serializes everything.
- **Our project:** Python 3.12.16, `requires-python = ">=3.12,<3.13"`, so not yet. Asyncio and processes remain the right tools for I/O and for isolation.

<!-- nav:start -->
**Previous:** [123 · One feature, two codes: training-serving skew](123-one-feature-two-codes-training-serving-skew.md) · **Next:** [125 · Drill: an LRU cache](125-drill-an-lru-cache.md) · [Phase 11: Ship the first model](README.md) · [Roadmap](../../ROADMAP.md)

**Next milestone:** *The assistant asks your own model about a delivery.* (The agent asks a model, in 39 iterations)
<!-- nav:end -->
