# Results: threads, processes and async

Runs of the lab's scripts on this server on 2026-12-27: a DGX-1 with 80 logical CPUs (2 Intel Xeon E5-2698 v4 processors, 20 cores each, 2 hardware threads per core), Python 3.12.16 (the usual CPython, with the GIL), NumPy 2.5.5, FastAPI 0.168.3, uvicorn 0.58.0, httpx 0.29.0, AnyIO 4.16.0. No graphics card. **The server is shared with other programs** (its load average was about 4 while we measured), so every time is a median: each script times every way several times and prints the median and the range, and each script was run three times, one after another (waits, calculates, race; then again; then again). The tables below give the median of the three runs' medians.

```bash
uv run python labs/124-threads-processes-and-async/waits.py        # about 2.5 minutes; port 8124
uv run python labs/124-threads-processes-and-async/calculates.py   # about 3 minutes; reads the database
uv run python labs/124-threads-processes-and-async/race.py         # about 45 seconds
uv run python labs/124-threads-processes-and-async/catch_the_trap.py   # about 5 seconds
```

`calculates.py` reads the shop's database `orbit` once (SELECT only): 3,088 sellers whose zip code has a position in `geolocation` (7 of the 3,095 have none), 14,836 customer zip code areas with a position, and 1,000 of them picked with the seed 124. Its answers are checked: threads and processes must give exactly the list of the sequential run (median distance to the nearest seller: 2.4 km).

## The waiting job (`waits.py`): 100 calls, the service waits 50 ms per call

Each line is the median of 5 timings in a run.

| Part | Way | Median of the 3 runs (s) | The 3 runs (s) |
|---|---|---|---|
| 2 | a. one after another | 5.26 | 5.26, 5.26, 5.27 |
| 2 | b. threads, 10 in the pool | 0.57 | 0.57, 0.57, 0.57 |
| 2 | b. threads, 100 in the pool | 0.26 | 0.28, 0.26, 0.26 |
| 2 | c. processes, 8 in the pool (with start-up) | 0.74 | 0.74, 0.74, 0.74 |
| 2 | d. async, all at once | 0.32 | 0.32, 0.32, 0.29 |
| 2 | d. async, all at once, service waits 0 ms | 0.27 | 0.27, 0.28, 0.26 |
| 2 | d. async, semaphore of 10 places | 0.61 | 0.61, 0.61, 0.60 |
| 3 | blocking httpx.get() inside async def | 7.01 | 7.01, 7.04, 6.93 |
| 3 | the fix: await asyncio.to_thread(httpx.get) | 0.36 | 0.35, 0.37, 0.36 |
| 4 | /wait: async def + await asyncio.sleep | 0.30 | 0.32, 0.30, 0.30 |
| 4 | /wait-def: plain def: FastAPI's 40 threads | 0.42 | 0.46, 0.42, 0.40 |
| 4 | /wait-blocking: async def + time.sleep: THE TRAP | 5.25 | 5.25, 5.26, 5.24 |
| 5 | /wait-def, 40 requests at once | 0.60 | 0.61, 0.60, 0.60 |
| 5 | /wait-def, 41 requests at once | 1.07 | 1.07, 1.07, 1.07 |

## The calculating job (`calculates.py`)

Each line is the median of 3 timings in a run. Cores busy = processor time of this program and its finished child processes ÷ time on the clock. Part 5 prints no cores busy (with forkserver, the workers are not children of the script, so the operating system does not count them for it).

| Part | Way | Median of the 3 runs (s) | The 3 runs (s) | Cores busy (median) |
|---|---|---|---|---|
| 2 | a. one after another | 1.92 | 2.00, 1.92, 1.88 | 1.0 |
| 2 | b. 8 threads | 5.02 | 4.71, 5.23, 5.02 | 1.0 |
| 2 | c. 8 processes (with start-up) | 0.37 | 0.39, 0.37, 0.37 | 6.9 |
| 2 | d. async tasks | 1.95 | 2.39, 1.87, 1.95 | 1.0 |
| 2 | e. async tasks + 8 processes | 0.34 | 0.37, 0.32, 0.34 | 7.3 |
| 3 | 1 threads | 2.08 | 2.49, 1.86, 2.08 | 1.0 |
| 3 | 2 threads | 4.74 | 4.74, 4.70, 5.38 | 1.0 |
| 3 | 4 threads | 5.27 | 4.95, 5.27, 5.30 | 1.0 |
| 3 | 8 threads | 5.08 | 5.08, 4.94, 5.17 | 1.0 |
| 3 | 1 processes | 2.05 | 2.05, 2.05, 2.10 | 1.0 |
| 3 | 2 processes | 1.06 | 1.08, 1.06, 1.01 | 2.0 |
| 3 | 4 processes | 0.57 | 0.56, 0.57, 0.57 | 3.9 |
| 3 | 8 processes | 0.33 | 0.33, 0.34, 0.32 | 7.4 |
| 3 | 16 processes | 0.24 | 0.19, 0.24, 0.24 | 13.5 |
| 4 | SHA-256 of 8 x 32 MB, one after another | 0.60 | 0.60, 0.61, 0.57 | 1.0 |
| 4 | SHA-256 of 8 x 32 MB, 8 threads | 0.10 | 0.10, 0.12, 0.10 | 7.3 |
| 4 | NumPy haversine, one after another | 1.66 | 1.77, 1.66, 1.66 | 1.0 |
| 4 | NumPy haversine, 2 threads | 0.92 | 0.94, 0.92, 0.90 | 2.0 |
| 4 | NumPy haversine, 4 threads | 0.52 | 0.52, 0.54, 0.52 | 3.8 |
| 4 | NumPy haversine, 8 threads | 0.36 | 0.35, 0.36, 0.36 | 6.9 |
| 5 | threads | 0.20 | 0.20, 0.20, 0.20 | |
| 5 | processes, fork | 0.26 | 0.26, 0.26, 0.27 | |
| 5 | processes, forkserver | 0.49 | 0.48, 0.50, 0.49 | |
| 5 | processes, spawn | 0.57 | 0.57, 0.57, 0.57 | |
| 6 | 2,000 tiny tasks, 8 threads | 0.02 | 0.03, 0.02, 0.02 | 1.0 |
| 6 | 2,000 tiny tasks, 8 processes | 0.34 | 0.33, 0.34, 0.35 | 2.3 |
| 6 | 2,000 tiny tasks, 8 processes, 250 a send | 0.05 | 0.05, 0.05, 0.05 | 2.5 |
| 6 | c. 8 processes, nearest only (part 2) | 0.39 | 0.39, 0.38, 0.39 | 6.7 |
| 6 | c. 8 processes, every distance back | 0.57 | 0.58, 0.57, 0.56 | 5.3 |

Pickling (size, and the median time of 5 pickle-and-unpickle round trips), and the cost per tiny task, in each run:

```
  per task: threads 14 us, processes 167 us (including the pool's start)
  pickle the job's answer: 1,000 nearest distances        0.01 MB      0.04 ms
  pickle every distance, as lists of Python floats       27.81 MB    219.97 ms
  pickle every distance, as one NumPy array              24.70 MB     19.92 ms
  pickle one piece's input: 63 customers + sellers        0.06 MB      0.72 ms
  per task: threads 11 us, processes 171 us (including the pool's start)
  pickle the job's answer: 1,000 nearest distances        0.01 MB      0.05 ms
  pickle every distance, as lists of Python floats       27.81 MB    191.81 ms
  pickle every distance, as one NumPy array              24.70 MB     18.30 ms
  pickle one piece's input: 63 customers + sellers        0.06 MB      0.73 ms
  per task: threads 10 us, processes 175 us (including the pool's start)
  pickle the job's answer: 1,000 nearest distances        0.01 MB      0.05 ms
  pickle every distance, as lists of Python floats       27.81 MB    226.62 ms
  pickle every distance, as one NumPy array              24.70 MB     18.74 ms
  pickle one piece's input: 63 customers + sellers        0.06 MB      0.75 ms
```

## The race (`race.py`): 8 threads x 200,000 counts = 1,600,000

Each line runs 5 times; the script prints every final count, the lost counts and the median time.

| Way | Lost counts in the 15 runs | Median time in each of the 3 runs (s) |
|---|---|---|
| 1. `counter += 1`, no lock | 0 in all 15 | 0.09, 0.09, 0.11 |
| 2. `stats.get() + 1`, no lock | from 73,037 to 618,174; never 0 | 0.16, 0.14, 0.15 |
| 3. the same inside `with lock:` | 0 in all 15 | 8.93, 9.04, 9.02 |
| 4. count locally, add once under the lock | 0 in all 15 | 0.06, 0.09, 0.08 |

Line 1 coming out right is a detail of CPython 3.12 (it does not hand the GIL over inside `counter += 1`), not a promise of the language.

## Catching the trap (`catch_the_trap.py`)

The lag numbers were the same in each of our five runs (the debug-mode line too):

```
=== 1. The lag of the event loop (the worst wake-up, in ms) ===
  await asyncio.sleep(0.2): worst lag    0.4 ms
  time.sleep(0.2):          worst lag  200.4 ms

=== 2. asyncio's debug mode names the task that blocked ===
  log: Executing <Task finished name='blocking_job' coro=<blocking_job() done, defined at ~/orbit/labs/124-threads-processes-and-async/catch_the_trap.py:60> result=None created at .../python3.12/asyncio/tasks.py:420> took 0.200 seconds

=== 3. The linter catches it before the code runs ===
  uv run ruff check  ->  ASYNC251 Async functions should not call `time.sleep`
```

## One prediction of the late-delivery model

The command of practice step 2 on the page (the model file `models/delivery/first_model.joblib`; one made-up order; the median of 200 calls of `late_probability`), run three times: 1,701 µs, 1,834 µs and 1,789 µs.

## What was not measured

The free-threaded build of Python (3.13t, 3.14t): it is a separate Python that uv would download, and nothing outside the project was installed for this lab. The page gives the command to try it.

## Full output of every run

## waits.py

### Run 1

```
=== 1. Start the stand-in service on port 8124 ===
  ready; each call waits 50 ms on the service; medians of 5 runs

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

The service is stopped.
```

### Run 2

```
=== 1. Start the stand-in service on port 8124 ===
  ready; each call waits 50 ms on the service; medians of 5 runs

=== 2. The job: 100 calls of GET /wait?ms=50 ===
  a. one after another                           5.26 s   (runs 5.25 to 5.27 s)   expected about 5.00 s
  b. threads, 10 in the pool                     0.57 s   (runs 0.56 to 0.57 s)   expected about 0.50 s
  b. threads, 100 in the pool                    0.26 s   (runs 0.24 to 0.29 s)   expected about 0.05 s
  c. processes, 8 in the pool (with start-up)    0.74 s   (runs 0.74 to 0.90 s)   expected about 0.65 s
  d. async, all at once                          0.32 s   (runs 0.30 to 0.46 s)   expected about 0.05 s
  d. async, all at once, service waits 0 ms      0.28 s   (runs 0.25 to 0.29 s)
  d. async, semaphore of 10 places               0.61 s   (runs 0.59 to 0.61 s)   expected about 0.50 s

=== 3. The trap on the client side: a blocking call inside async code ===
  blocking httpx.get() inside async def          7.04 s   (runs 7.01 to 7.06 s)   expected about 5.00 s
  the fix: await asyncio.to_thread(httpx.get)    0.37 s   (runs 0.36 to 0.39 s)   expected about 0.20 s

=== 4. The server side: 100 requests sent at once to each endpoint ===
  /wait           async def + await asyncio.sleep   0.30 s   (runs 0.29 to 0.48 s)   expected about 0.05 s
  /wait-def       plain def: FastAPI's 40 threads   0.42 s   (runs 0.40 to 0.51 s)   expected about 0.15 s
  /wait-blocking  async def + time.sleep: THE TRAP   5.26 s   (runs 5.21 to 5.29 s)   expected about 5.00 s

=== 5. The size of FastAPI's thread pool: 40 and 41 requests of 500 ms ===
  /wait-def, 40 requests at once                 0.60 s   (runs 0.60 to 0.65 s)   expected about 0.50 s
  /wait-def, 41 requests at once                 1.07 s   (runs 1.06 to 1.09 s)   expected about 1.00 s

The service is stopped.
```

### Run 3

```
=== 1. Start the stand-in service on port 8124 ===
  ready; each call waits 50 ms on the service; medians of 5 runs

=== 2. The job: 100 calls of GET /wait?ms=50 ===
  a. one after another                           5.27 s   (runs 5.23 to 5.28 s)   expected about 5.00 s
  b. threads, 10 in the pool                     0.57 s   (runs 0.56 to 0.57 s)   expected about 0.50 s
  b. threads, 100 in the pool                    0.26 s   (runs 0.25 to 0.32 s)   expected about 0.05 s
  c. processes, 8 in the pool (with start-up)    0.74 s   (runs 0.74 to 0.90 s)   expected about 0.65 s
  d. async, all at once                          0.29 s   (runs 0.29 to 0.47 s)   expected about 0.05 s
  d. async, all at once, service waits 0 ms      0.26 s   (runs 0.25 to 0.31 s)
  d. async, semaphore of 10 places               0.60 s   (runs 0.58 to 0.61 s)   expected about 0.50 s

=== 3. The trap on the client side: a blocking call inside async code ===
  blocking httpx.get() inside async def          6.93 s   (runs 6.35 to 7.04 s)   expected about 5.00 s
  the fix: await asyncio.to_thread(httpx.get)    0.36 s   (runs 0.33 to 0.39 s)   expected about 0.20 s

=== 4. The server side: 100 requests sent at once to each endpoint ===
  /wait           async def + await asyncio.sleep   0.30 s   (runs 0.29 to 0.47 s)   expected about 0.05 s
  /wait-def       plain def: FastAPI's 40 threads   0.40 s   (runs 0.40 to 0.44 s)   expected about 0.15 s
  /wait-blocking  async def + time.sleep: THE TRAP   5.24 s   (runs 5.19 to 5.27 s)   expected about 5.00 s

=== 5. The size of FastAPI's thread pool: 40 and 41 requests of 500 ms ===
  /wait-def, 40 requests at once                 0.60 s   (runs 0.60 to 0.64 s)   expected about 0.50 s
  /wait-def, 41 requests at once                 1.07 s   (runs 1.05 to 1.07 s)   expected about 1.00 s

The service is stopped.
```

## calculates.py

### Run 1

```
=== 1. The places ===
  3,088 sellers, 1,000 customer areas (seed 124), 3,088,000 distances; 16 pieces
  Python's switch interval (how long a thread may keep the GIL when another thread wants it): 5 ms

=== 2. The job four ways (medians of 3 runs) ===
  check: median distance to the nearest seller 2.4 km
  a. one after another                         2.00 s  (runs 1.97 to 2.18)  cores busy  1.0
  b. 8 threads                                 4.71 s  (runs 4.28 to 4.92)  cores busy  1.0  x0.4
  c. 8 processes (with start-up)               0.39 s  (runs 0.36 to 0.40)  cores busy  6.6  x5.1
  d. async tasks                               2.39 s  (runs 2.35 to 2.49)  cores busy  1.0  x0.8
  e. async tasks + 8 processes                 0.37 s  (runs 0.32 to 0.42)  cores busy  7.1  x5.4

=== 3. More threads, more processes ===
   1 threads                                   2.49 s  (runs 2.44 to 2.54)  cores busy  1.0  x0.8
   2 threads                                   4.74 s  (runs 4.64 to 4.95)  cores busy  1.0  x0.4
   4 threads                                   4.95 s  (runs 4.82 to 5.26)  cores busy  1.0  x0.4
   8 threads                                   5.08 s  (runs 5.05 to 5.27)  cores busy  1.0  x0.4
   1 processes                                 2.05 s  (runs 2.02 to 2.39)  cores busy  1.0  x1.0
   2 processes                                 1.08 s  (runs 1.04 to 1.08)  cores busy  2.0  x1.9
   4 processes                                 0.56 s  (runs 0.56 to 0.56)  cores busy  3.9  x3.6
   8 processes                                 0.33 s  (runs 0.32 to 0.34)  cores busy  7.4  x6.1
  16 processes                                 0.19 s  (runs 0.19 to 0.23)  cores busy 13.5  x10.6

=== 4. Calculations that let go of the GIL, in threads ===
  SHA-256 of 8 x 32 MB, one after another      0.60 s  (runs 0.60 to 0.62)  cores busy  1.0
  SHA-256 of 8 x 32 MB, 8 threads              0.10 s  (runs 0.10 to 0.10)  cores busy  7.6  x5.8
  NumPy job: 14,836 customer areas x 3,088 sellers = 45,813,568 distances, in 16 pieces
  NumPy haversine, one after another           1.77 s  (runs 1.76 to 1.77)  cores busy  1.0
  NumPy haversine, 2 threads                   0.94 s  (runs 0.93 to 0.94)  cores busy  2.0  x1.9
  NumPy haversine, 4 threads                   0.52 s  (runs 0.52 to 0.52)  cores busy  3.8  x3.4
  NumPy haversine, 8 threads                   0.35 s  (runs 0.35 to 0.36)  cores busy  7.0  x5.0

=== 5. Starting a pool of 8 and running 8 tasks of 0.2 s ===
  (the time minus 0.2 s is what starting and stopping the pool cost)
  threads                                      0.20 s  (runs 0.20 to 0.21)
  processes, fork                              0.26 s  (runs 0.26 to 0.27)
  processes, forkserver                        0.48 s  (runs 0.48 to 0.56)
  processes, spawn                             0.57 s  (runs 0.56 to 0.57)

=== 6. Sending data to a process and back: pickling ===
  2,000 tiny tasks, 8 threads                  0.03 s  (runs 0.03 to 0.04)  cores busy  1.0
  2,000 tiny tasks, 8 processes                0.33 s  (runs 0.33 to 0.34)  cores busy  2.3
  2,000 tiny tasks, 8 processes, 250 a send    0.05 s  (runs 0.04 to 0.06)  cores busy  2.5
  per task: threads 14 us, processes 167 us (including the pool's start)
  pickle the job's answer: 1,000 nearest distances        0.01 MB      0.04 ms
  pickle every distance, as lists of Python floats       27.81 MB    219.97 ms
  pickle every distance, as one NumPy array              24.70 MB     19.92 ms
  pickle one piece's input: 63 customers + sellers        0.06 MB      0.72 ms
  c. 8 processes, nearest only (part 2)        0.39 s  (runs 0.37 to 0.39)  cores busy  6.7
  c. 8 processes, every distance back          0.58 s  (runs 0.58 to 0.62)  cores busy  5.1
```

### Run 2

```
=== 1. The places ===
  3,088 sellers, 1,000 customer areas (seed 124), 3,088,000 distances; 16 pieces
  Python's switch interval (how long a thread may keep the GIL when another thread wants it): 5 ms

=== 2. The job four ways (medians of 3 runs) ===
  check: median distance to the nearest seller 2.4 km
  a. one after another                         1.92 s  (runs 1.91 to 2.13)  cores busy  1.0
  b. 8 threads                                 5.23 s  (runs 5.15 to 5.25)  cores busy  1.0  x0.4
  c. 8 processes (with start-up)               0.37 s  (runs 0.33 to 0.40)  cores busy  7.2  x5.3
  d. async tasks                               1.87 s  (runs 1.86 to 2.10)  cores busy  1.0  x1.0
  e. async tasks + 8 processes                 0.32 s  (runs 0.32 to 0.32)  cores busy  7.5  x6.0

=== 3. More threads, more processes ===
   1 threads                                   1.86 s  (runs 1.85 to 1.89)  cores busy  1.0  x1.0
   2 threads                                   4.70 s  (runs 1.87 to 5.31)  cores busy  1.0  x0.4
   4 threads                                   5.27 s  (runs 5.20 to 5.29)  cores busy  1.0  x0.4
   8 threads                                   4.94 s  (runs 4.86 to 5.10)  cores busy  1.0  x0.4
   1 processes                                 2.05 s  (runs 2.04 to 2.17)  cores busy  1.0  x0.9
   2 processes                                 1.06 s  (runs 1.05 to 1.09)  cores busy  2.0  x1.8
   4 processes                                 0.57 s  (runs 0.57 to 0.58)  cores busy  3.9  x3.4
   8 processes                                 0.34 s  (runs 0.33 to 0.34)  cores busy  7.4  x5.7
  16 processes                                 0.24 s  (runs 0.22 to 0.24)  cores busy 11.6  x8.1

=== 4. Calculations that let go of the GIL, in threads ===
  SHA-256 of 8 x 32 MB, one after another      0.61 s  (runs 0.59 to 0.61)  cores busy  1.0
  SHA-256 of 8 x 32 MB, 8 threads              0.12 s  (runs 0.11 to 0.12)  cores busy  7.3  x5.3
  NumPy job: 14,836 customer areas x 3,088 sellers = 45,813,568 distances, in 16 pieces
  NumPy haversine, one after another           1.66 s  (runs 1.65 to 1.74)  cores busy  1.0
  NumPy haversine, 2 threads                   0.92 s  (runs 0.91 to 0.93)  cores busy  2.0  x1.8
  NumPy haversine, 4 threads                   0.54 s  (runs 0.53 to 0.55)  cores busy  3.8  x3.1
  NumPy haversine, 8 threads                   0.36 s  (runs 0.35 to 0.36)  cores busy  6.9  x4.6

=== 5. Starting a pool of 8 and running 8 tasks of 0.2 s ===
  (the time minus 0.2 s is what starting and stopping the pool cost)
  threads                                      0.20 s  (runs 0.20 to 0.21)
  processes, fork                              0.26 s  (runs 0.26 to 0.27)
  processes, forkserver                        0.50 s  (runs 0.49 to 0.56)
  processes, spawn                             0.57 s  (runs 0.56 to 0.58)

=== 6. Sending data to a process and back: pickling ===
  2,000 tiny tasks, 8 threads                  0.02 s  (runs 0.02 to 0.04)  cores busy  1.0
  2,000 tiny tasks, 8 processes                0.34 s  (runs 0.30 to 0.36)  cores busy  2.3
  2,000 tiny tasks, 8 processes, 250 a send    0.05 s  (runs 0.04 to 0.06)  cores busy  2.3
  per task: threads 11 us, processes 171 us (including the pool's start)
  pickle the job's answer: 1,000 nearest distances        0.01 MB      0.05 ms
  pickle every distance, as lists of Python floats       27.81 MB    191.81 ms
  pickle every distance, as one NumPy array              24.70 MB     18.30 ms
  pickle one piece's input: 63 customers + sellers        0.06 MB      0.73 ms
  c. 8 processes, nearest only (part 2)        0.38 s  (runs 0.36 to 0.39)  cores busy  6.7
  c. 8 processes, every distance back          0.57 s  (runs 0.54 to 0.59)  cores busy  5.3
```

### Run 3

```
=== 1. The places ===
  3,088 sellers, 1,000 customer areas (seed 124), 3,088,000 distances; 16 pieces
  Python's switch interval (how long a thread may keep the GIL when another thread wants it): 5 ms

=== 2. The job four ways (medians of 3 runs) ===
  check: median distance to the nearest seller 2.4 km
  a. one after another                         1.88 s  (runs 1.87 to 2.16)  cores busy  1.0
  b. 8 threads                                 5.02 s  (runs 4.99 to 5.31)  cores busy  1.0  x0.4
  c. 8 processes (with start-up)               0.37 s  (runs 0.33 to 0.37)  cores busy  6.9  x5.1
  d. async tasks                               1.95 s  (runs 1.90 to 2.00)  cores busy  1.0  x1.0
  e. async tasks + 8 processes                 0.34 s  (runs 0.33 to 0.35)  cores busy  7.3  x5.5

=== 3. More threads, more processes ===
   1 threads                                   2.08 s  (runs 1.91 to 2.16)  cores busy  1.0  x0.9
   2 threads                                   5.38 s  (runs 5.00 to 5.38)  cores busy  1.0  x0.3
   4 threads                                   5.30 s  (runs 5.30 to 5.39)  cores busy  1.0  x0.4
   8 threads                                   5.17 s  (runs 5.17 to 5.17)  cores busy  1.0  x0.4
   1 processes                                 2.10 s  (runs 1.96 to 2.11)  cores busy  1.0  x0.9
   2 processes                                 1.01 s  (runs 1.01 to 1.07)  cores busy  2.0  x1.9
   4 processes                                 0.57 s  (runs 0.56 to 0.57)  cores busy  3.9  x3.3
   8 processes                                 0.32 s  (runs 0.32 to 0.33)  cores busy  7.5  x5.8
  16 processes                                 0.24 s  (runs 0.18 to 0.26)  cores busy 13.9  x7.8

=== 4. Calculations that let go of the GIL, in threads ===
  SHA-256 of 8 x 32 MB, one after another      0.57 s  (runs 0.57 to 0.58)  cores busy  1.0
  SHA-256 of 8 x 32 MB, 8 threads              0.10 s  (runs 0.10 to 0.10)  cores busy  7.3  x5.5
  NumPy job: 14,836 customer areas x 3,088 sellers = 45,813,568 distances, in 16 pieces
  NumPy haversine, one after another           1.66 s  (runs 1.62 to 1.68)  cores busy  1.0
  NumPy haversine, 2 threads                   0.90 s  (runs 0.83 to 0.90)  cores busy  2.0  x1.8
  NumPy haversine, 4 threads                   0.52 s  (runs 0.51 to 0.52)  cores busy  3.8  x3.2
  NumPy haversine, 8 threads                   0.36 s  (runs 0.36 to 0.37)  cores busy  6.9  x4.6

=== 5. Starting a pool of 8 and running 8 tasks of 0.2 s ===
  (the time minus 0.2 s is what starting and stopping the pool cost)
  threads                                      0.20 s  (runs 0.20 to 0.21)
  processes, fork                              0.27 s  (runs 0.27 to 0.27)
  processes, forkserver                        0.49 s  (runs 0.49 to 0.60)
  processes, spawn                             0.57 s  (runs 0.56 to 0.58)

=== 6. Sending data to a process and back: pickling ===
  2,000 tiny tasks, 8 threads                  0.02 s  (runs 0.02 to 0.04)  cores busy  1.0
  2,000 tiny tasks, 8 processes                0.35 s  (runs 0.30 to 0.35)  cores busy  2.3
  2,000 tiny tasks, 8 processes, 250 a send    0.05 s  (runs 0.05 to 0.06)  cores busy  2.5
  per task: threads 10 us, processes 175 us (including the pool's start)
  pickle the job's answer: 1,000 nearest distances        0.01 MB      0.05 ms
  pickle every distance, as lists of Python floats       27.81 MB    226.62 ms
  pickle every distance, as one NumPy array              24.70 MB     18.74 ms
  pickle one piece's input: 63 customers + sellers        0.06 MB      0.75 ms
  c. 8 processes, nearest only (part 2)        0.39 s  (runs 0.36 to 0.40)  cores busy  6.7
  c. 8 processes, every distance back          0.56 s  (runs 0.55 to 0.57)  cores busy  5.3
```

## race.py

### Run 1

```
8 threads x 200,000 = 1,600,000 counts expected; 5 runs each

1. counter += 1, no lock
   final counts: 1,600,000, 1,600,000, 1,600,000, 1,600,000, 1,600,000
   lost counts:  0, 0, 0, 0, 0   median time 0.09 s

2. stats.get() + 1, no lock
   final counts: 1,351,549, 1,394,901, 1,255,834, 981,826, 1,084,843
   lost counts:  248,451, 205,099, 344,166, 618,174, 515,157   median time 0.16 s

3. the same inside `with lock:`
   final counts: 1,600,000, 1,600,000, 1,600,000, 1,600,000, 1,600,000
   lost counts:  0, 0, 0, 0, 0   median time 8.93 s

4. count locally, add once
   final counts: 1,600,000, 1,600,000, 1,600,000, 1,600,000, 1,600,000
   lost counts:  0, 0, 0, 0, 0   median time 0.06 s
```

### Run 2

```
8 threads x 200,000 = 1,600,000 counts expected; 5 runs each

1. counter += 1, no lock
   final counts: 1,600,000, 1,600,000, 1,600,000, 1,600,000, 1,600,000
   lost counts:  0, 0, 0, 0, 0   median time 0.09 s

2. stats.get() + 1, no lock
   final counts: 1,074,312, 1,333,162, 1,135,900, 1,509,614, 1,526,963
   lost counts:  525,688, 266,838, 464,100, 90,386, 73,037   median time 0.14 s

3. the same inside `with lock:`
   final counts: 1,600,000, 1,600,000, 1,600,000, 1,600,000, 1,600,000
   lost counts:  0, 0, 0, 0, 0   median time 9.04 s

4. count locally, add once
   final counts: 1,600,000, 1,600,000, 1,600,000, 1,600,000, 1,600,000
   lost counts:  0, 0, 0, 0, 0   median time 0.09 s
```

### Run 3

```
8 threads x 200,000 = 1,600,000 counts expected; 5 runs each

1. counter += 1, no lock
   final counts: 1,600,000, 1,600,000, 1,600,000, 1,600,000, 1,600,000
   lost counts:  0, 0, 0, 0, 0   median time 0.11 s

2. stats.get() + 1, no lock
   final counts: 1,444,106, 1,166,110, 1,343,383, 1,371,281, 1,294,247
   lost counts:  155,894, 433,890, 256,617, 228,719, 305,753   median time 0.15 s

3. the same inside `with lock:`
   final counts: 1,600,000, 1,600,000, 1,600,000, 1,600,000, 1,600,000
   lost counts:  0, 0, 0, 0, 0   median time 9.02 s

4. count locally, add once
   final counts: 1,600,000, 1,600,000, 1,600,000, 1,600,000, 1,600,000
   lost counts:  0, 0, 0, 0, 0   median time 0.08 s
```
