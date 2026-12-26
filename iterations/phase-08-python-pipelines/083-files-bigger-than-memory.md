# 083 · Files bigger than memory

`DE` · `Build` · [Phase 08: The first pipeline](README.md) · 30 minutes

**Goal:** Orbit's taxi service starts, and its first month of rides arrives as one file of 7.7 million trips (real New York taxi trips stand in for Orbit's rides). The job that reads it may use at most 256 MB of memory, and loading the whole month at once needs ten times more. Read the month piece by piece instead, and on the way compute the month's totals, the ten busiest pickup zones and a moving average of trips per hour; sort the rides by time although they do not fit in memory; put the broken rows aside with their reasons; and prove that every answer is exactly right.

**You will learn:** how much memory a file really takes once it is read (much more than its size on disk), and how to measure the peak memory of a program; how to make a memory limit real, so that a program that goes over it is stopped; what an iterator and a generator are, what `yield` does, and why a chain of generators can process any amount of data with the memory of one row (lazy evaluation); generators against lists, measured; which answers can be computed while the data streams past (totals, counts, a top ten, a moving average) and with how much memory; reading in chunks with pandas and pyarrow, and what each way costs in memory and time; the external sort (sorted runs on disk, then a merge of sorted streams with `heapq.merge`) and its cost; and how to check a streaming job against an exact answer computed another way.

**Words you need first:**

- **Terminal:** the text window where you type commands. All commands on this page run in the project folder, `~/orbit`.
- **uv:** the tool that installs Python and the libraries the project needs; `uv run python ...` runs a Python file with them ('Setup and first LLM call').
- **CSV:** a text file that holds a table, one row per line, the values separated by commas, the first line (the **header**) naming the columns ('Meet the data: load the shop into Postgres').
- **The pipeline of 'A small pipeline: read, check, write':** Orbit's first pipeline (a program that fetches data, checks it and stores it, every night, alone). It checks every row against rules, puts a broken row aside with its **reason** (a **rejected** row), stops when the file as a whole is wrong, and writes into Orbit's **data lake**, the folder `data/lake/`, one folder per dataset.
- **Counter and heap:** a `Counter` is a dictionary made for counting, where a missing key counts as 0; a **heap** is a list kept in an order where the smallest item is always at position 0, which keeps the k best of many items cheaply ('Drill: count things with Python').
- **Big O:** a way to say how the work (time) or the memory (space) of a program grows with the size n of its input: O(n) grows like n, O(1) not at all ('Drill: count things with Python', 'How fast is your code?').
- **MB:** a megabyte. On this page 1 MB is 1,048,576 bytes (1,024 × 1,024), the unit Linux uses for the memory of a program.

> **From Tomás, head of rides:** Our taxi service starts next month, and the city's partner sent us a whole month of rides to plan with: one file, 7.7 million trips. I need the month's trips and money, the ten busiest pickup areas, and how busy each hour is, so that drivers are where the riders are. The job runs every night on the small server next to the shop's database, and it may use at most 256 MB of memory there: please make it work within that, and show me that the numbers are right.

## How to use this page

Everything for this iteration is on this one page. Work from top to bottom, and do not look at the answers before you have answered.

| Step | What you do | Time |
|---|---|---|
| [Quiz before](#quiz-before) | Answer 10 questions about earlier iterations, then check them | 5 min |
| [Theory](#theory) | Read the ideas behind this iteration | 5 min |
| [Practice](#practice) | Get the rides, hit the memory limit, run the streaming job inside it, check it | 10 min |
| [Quiz after](#quiz-after) | Answer 10 questions about what you did, then check them | 5 min |
| [Interview questions](#interview-questions) | Answer two out loud, then compare with the model answers | 5 min |
| [Finish](#finish) | Write down your scores and what you measured, and save your work | 2 min |
| [Answers](#answers) | All the answers, at the end of the page | |

## Quiz before

All 10 questions come back to what earlier iterations taught. Most are about the pipeline this page grows: exceptions and logging ('A small pipeline: read, check, write'), and reading a long list in pages ('Get data from an API'). Then measuring code and reading files ('How fast is your code?', 'Drill: count things with Python') and running totals ('Drill: running totals'). Two come from further away: time ranges ('Time, dates and missing days') and fingerprints of rows ('Duplicates and upserts'). Each one is marked *review* with the iteration it comes from. Write your answer on the **Your answer** line under each question, or run `uv run python scripts/quiz.py 083` to answer by clicking. Answer all 10 first, and only then check them in [Answers: quiz before](#answers-quiz-before) at the end of this page.

A few words used below: an **exception** is Python's signal that something cannot go on; a **log** is a file of time-stamped lines that says what a program did; an **API** is a service that other programs ask for data, over the web.

**1.** *(review: 'A small pipeline: read, check, write')* A check is written `try: ... except ValueError: ... else: ...`. When does the `else:` block run?

- A. When the `try` block raised a `ValueError`
- B. Always, at the end, whatever happened (for cleaning up)
- C. Only when the `try` block raised nothing at all
- D. When the `try` block raised any exception other than `ValueError`

**Your answer:**

**2.** *(review: 'A small pipeline: read, check, write')* The pipeline writes `log.info("in=%d good=%d", rows_in, rows_good)` and not `log.info(f"in={rows_in} good={rows_good}")`. Why pass the values separately?

- A. f-strings are not allowed inside a log call
- B. `%d` rounds the numbers, which an f-string cannot do
- C. The values are written into the log file in a separate column
- D. The logging module fills the values in only when the line is really written, which saves work for the many lines that are skipped (DEBUG lines at level INFO)

**Your answer:**

**3.** *(review: 'A small pipeline: read, check, write')* Who decides where the log lines of the module `orders_pipeline` go (a file, the terminal)?

- A. The module itself, at the top of the file, so that every program that imports it logs the same way
- B. Python decides alone: every log line always goes to the terminal
- C. The program that runs it: a module only writes to its logger, and `main()` (through `setup_logging()`) connects the loggers to a file and the terminal
- D. The operating system, through the exit code

**Your answer:**

**4.** *(review: 'Get data from an API')* Behind an API that pages by page numbers, the database runs `OFFSET 100000 LIMIT 50` for a deep page. Why do deep pages get slower and slower, while a cursor does not?

- A. The database reads 100,050 rows and throws away the first 100,000; a cursor becomes `WHERE (time, id) < (...) ... LIMIT 50`, which an index answers by reading about 50 rows
- B. The network is slower for large page numbers
- C. The rate limit allows fewer requests for deep pages
- D. A cursor keeps the whole list in the client's memory

**Your answer:**

**5.** *(review: 'Get data from an API')* A client stops paging when "a page is shorter than the limit". What is wrong with that rule?

- A. Nothing: a short page always means the end
- B. It fails when the last page is exactly full (300 orders in pages of 50), and some APIs send short pages in the middle; follow the signal the API documents, such as `"next_cursor": null`
- C. It makes the client fetch every page twice
- D. Short pages only happen when the server fails

**Your answer:**

**6.** *(review: 'How fast is your code?')* Why should code never be timed while `tracemalloc` (Python's tool that counts the memory of its objects) is switched on?

- A. tracemalloc changes the results of the code
- B. tracemalloc stops the clock `time.perf_counter()`
- C. It slows down the making of every new object, so the timing measures tracemalloc as well as the code
- D. tracemalloc and timing use the same memory, so one of them crashes

**Your answer:**

**7.** *(review: 'Drill: count things with Python')* On the log of a million lines, cutting each line only at its first space took 164 ms, and cutting it into all 13 fields took 438 ms. What did the drill conclude?

- A. Parsing, not counting, was the expensive part: cut only what you need, and read the file once
- B. A dictionary is slow for a million keys
- C. Reading a file line by line is slower than `readlines()`
- D. The 13 fields must be cut with a regular expression

**Your answer:**

**8.** *(review: 'Drill: running totals')* The prefix sums of `[3, 4, 7, 2]` are P = `[0, 3, 7, 14, 16]`. What does `list(itertools.accumulate([3, 4, 7, 2]))` give?

- A. `[0, 3, 7, 14, 16]`
- B. `16`, the sum of the list
- C. `[2, 9, 13, 16]`, the running total from the right
- D. `[3, 7, 14, 16]`: the running total without the 0 in front

**Your answer:**

**9.** *(review: 'Time, dates and missing days')* A day is written as a **half-open range** `[start, end)`, for example from midnight of 16 May included to midnight of 17 May not included. Why that way?

- A. Because a day has 23 or 25 hours when the clocks change
- B. The next midnight belongs to the next day, so no event is counted in two days and none falls between them
- C. Because `end` may be NULL
- D. Because SQL cannot compare a time with its end

**Your answer:**

**10.** *(review: 'Duplicates and upserts')* A row hash uses md5, a **hash function** (a function that turns any text into a fixed-length code). Which property lets two runs, on two different days, compare the fingerprints of a row?

- A. The same text always gives the same code, and a change in any value changes the code
- B. md5 codes are shorter for shorter rows
- C. md5 can turn the code back into the row
- D. md5 gives a different code every time it runs, so no two rows look the same

**Your answer:**

**Done?** Check yourself in [Answers: quiz before](#answers-quiz-before), then come back and read the theory.

## Theory

What the rides are, how much memory a file takes once it is read, how to make a memory limit real, how generators read a file of any size with the memory of one row, what can be computed while the data streams past, how to sort data that does not fit, and how to prove the answers right. Every new word is explained the first time it appears.

### 1. The rides, and the memory a file really takes

**The data.** Orbit's taxi service is new, so real data stands in for its rides: the **trip records** of New York City's yellow taxis for January 2019, published by the city's **Taxi and Limousine Commission** (TLC). We checked on 2026-12-26:

| | |
|---|---|
| Source | the TLC's [trip record data page](https://www.nyc.gov/site/tlc/about/tlc-trip-record-data.page), which links the monthly files; the files themselves come from `https://d37ci6vzurychx.cloudfront.net/trip-data/` |
| The month | `yellow_tripdata_2019-01.parquet`: 110,439,634 bytes (105 MB), 7,696,617 trips, 19 columns, stored as **one** row group (one block of rows; 'Inside a Parquet file' explains what that means) |
| The zones | `taxi_zone_lookup.csv`: 12,331 bytes, 265 rows: the 263 **taxi zones** of the city (areas with a number, such as zone 237, "Upper East Side South" in Manhattan), plus 264 "Unknown" and 265 "Outside of NYC" |
| Terms | No login, no key. The TLC page sets no license of its own; the same data is published on [NYC Open Data](https://data.cityofnewyork.us/Transportation/2019-Yellow-Taxi-Trip-Data/2upf-qytp) ("2019 Yellow Taxi Trip Data", attributed to the TLC, no license field), and New York City's law on open data says that public data sets "shall be made available without any registration requirement, license requirement or restrictions on their use" ([NYC Administrative Code § 23-502(d)](https://nycadmincode.readthedocs.io/t23/c05/index.html)); the city may ask that whoever republishes them names the source and the changes. So: free to use, also for this course; we name the source here. |
| Accuracy | The TLC page warns that the trip data "was not created by the TLC" (taxi technology companies send it) and that "TLC makes no representations as to the accuracy of these data". Part 5 shows what that means. |

Each trip has a pickup and a drop-off time (`tpep_pickup_datetime`, `tpep_dropoff_datetime`; "tpep" is the name of the taximeter system), the pickup and drop-off zones (`PULocationID`, `DOLocationID`), the distance in miles, the fare (`fare_amount`, what the meter charged), extras, tip, tolls and taxes, and `total_amount`, what the rider paid in all, in US dollars. The column `airport_fee` is empty in 2019.

The month came as a **Parquet** file, a file format built for analysis that stores a table column by column and compresses it ('File formats' and 'Inside a Parquet file' open it up). For this page we also wrote it once as a plain CSV file, `yellow_tripdata_2019-01.csv`: **702,894,041 bytes (670 MB)**, 91 bytes per trip. Part 4 says why.

**The budget.** Tomás allows the job 256 MB of memory. Memory here means **RAM**, the fast working memory of the computer, in which a program keeps everything it is working on; the files on disk do not count until they are read. A program's **memory footprint** is how much RAM it holds; its **peak** is the most it held at any one moment, and the peak decides whether it fits.

**How much is "the whole month at once"?** We loaded the month with pandas (Python's most common library for tables in memory; a table in pandas is a **DataFrame**) and measured the peak (practice step 6; median of 5 runs each):

| Way | Peak memory | Time |
|---|---|---|
| pandas, the whole Parquet month | **2,459 MB** | 0.44 s |
| pandas, the whole Parquet month, only 4 columns | 672 MB | 0.33 s |
| pandas, the whole CSV month | **2,800 MB** | 5.82 s |
| pandas, the whole CSV month, then sorted by pickup time (3 runs) | 4,605 MB | 11.6 s |

A file of 105 MB became 2,459 MB in memory: 23 times its size, and ten times the budget. Three reasons, each measured:

- **The file is packed.** Parquet compresses its columns and writes repeated values once. Unpacked into **Arrow** (the in-memory column format that pyarrow, the library that reads Parquet, uses), the month took 1,051 MB: 19 columns × 7.7 million values × about 8 bytes each.
- **Two copies for a moment.** pandas first reads the file into an Arrow table and then converts it into a DataFrame (1,241 MB). The peak, 2,445 MB in that measurement, was reached while both existed.
- **Python objects are big.** A row of the CSV takes 91 bytes in the file, but as a Python list of 19 texts, **721 bytes**; as a dictionary (`csv.DictReader`), 937 bytes. A fare is 8 bytes in a packed array, and 32 bytes in a Python list (a float object of 24 bytes, plus the 8-byte **reference**, the address of the object, that the list keeps). (Measured on 100,000 rows with `tracemalloc`: `uv run python labs/083-files-bigger-than-memory/bytes_per_row.py`.)

So "will it fit?" is never answered by the size of the file. Measure the peak.

**How to measure the peak of a whole program.** Linux keeps a small text file for every running program (every **process**): `/proc/self/status`, where "self" means "the process that reads it". Its line `VmHWM` ("high water mark") holds the peak of the **resident set**, the memory pages the process really holds in RAM. Our module reads it in `peak_memory_mb()`. Two traps we met:

- `resource.getrusage(resource.RUSAGE_SELF).ru_maxrss`, the other usual way, survives the moment one program replaces itself with another. `uv run` starts Python that way, so a Python that had read nothing showed 30 MB of `ru_maxrss` (uv's own memory) and 11 MB of `VmHWM`. We use `VmHWM`.
- `tracemalloc` ('Drill: count things with Python', 'How fast is your code?') counts only the Python objects that were made while it ran. Right for "how big is this list"; wrong for "does the program fit", because it misses Python itself, the libraries and memory that libraries such as pyarrow take outside Python's objects.

### 2. Make the limit real: a fence that stops the program

A budget that nobody enforces is a wish. On a real server, the job would run in a **container** (a fenced-off box for one program, like Docker) with a memory limit, and a program that goes over it is stopped. Linux builds such fences with **cgroups** (control groups): a group of processes that the kernel (the core of the operating system) watches together, with a cap on their memory. When the group needs more than the cap, the kernel's **out-of-memory killer** (OOM killer) ends a process of the group at once, with signal 9 (SIGKILL, "stop now", which the program cannot catch).

On this server you can make such a fence for one command, without installing anything:

```bash
systemd-run --user --scope --quiet -p MemoryMax=256M -p MemorySwapMax=0 COMMAND
```

- `systemd-run` asks **systemd** (the program that starts and watches services on Linux) to run COMMAND; `--user` as you, no administrator rights needed; `--scope` in the terminal, as usual, but inside a fresh cgroup, which disappears when the command ends.
- `-p MemoryMax=256M`: the cap, 256 MB.
- `-p MemorySwapMax=0`: no **swap** (disk space used as overflow when RAM is full). Without this, the program would not be stopped but would crawl.

The whole month in pandas, inside the fence: the program died, with **exit code 137**, and printed nothing. An **exit code** is the number a program gives back when it ends (0 means success); 137 is 128 + 9: "killed by signal 9". Pages the program read from files count against the cap too, but the kernel drops those first when room is needed, so a job that streams through a 670 MB file still fits.

Why not the older way, `ulimit -v` or `prlimit --as` (a cap on the **address space**, all the memory addresses a program has reserved)? Libraries reserve far more addresses than they use: `import pandas` alone reserved 2,846 MB of addresses while using 96 MB, and under a cap of 256 MB it failed at once with "OpenBLAS error: Memory allocation still failed". That fence measures the wrong thing.

### 3. Iterators and generators: one row at a time

The way out is old and simple: **do not hold the month at all**. Read one row, use it, forget it, read the next. Processing data while it flows past, keeping only a small summary, is called **streaming**.

**Iterators.** An **iterator** is anything that hands out values one at a time, each time the next one is asked for (with `next()`, which a `for` loop calls for you). An open file is one: `for line in file:` reads one line at a time, through a buffer (a small piece of memory the file is read into, 8 kB here). `csv.reader(file)` is one: it hands out one row, a list of texts, at a time. Neither ever holds the whole file.

**Generators.** A **generator** is the easiest way to write your own iterator: a function with `yield` in it. Ours, a shortened `read_rows()` from [`rides_stream.py`](../../src/orbit/pipelines/rides_stream.py):

```python
def read_rows(path):
    with open(path, newline="", encoding="utf-8") as file:
        reader = csv.reader(file)  # an iterator over the rows
        header = next(reader, None)
        if header is None or tuple(header) != COLUMNS:
            raise PipelineError(f"the header is {header}")
        yield from enumerate(reader, start=2)  # (line number, row), one at a time
```

- **Calling it runs nothing.** `rows = read_rows(path)` returns a generator object at once; not one line of the function has run, not even `open()`. So a missing file raises `FileNotFoundError` only at the first `next(rows)`. Our test `test_read_rows_missing_file_raises_only_when_asked` checks exactly that.
- **`yield` hands out one value and pauses.** The function stops right there, with all its local variables kept, until the next value is asked for; then it goes on from that line. `yield from other` hands out every value of another iterator, one at a time.
- **When the function ends, the generator is used up.** A second `for` loop over the same generator gets nothing. A list can be read again and again; a generator, once.

This is called **lazy evaluation**: nothing is computed before somebody needs it. Its opposite, computing everything first, is **eager**. A list comprehension `[f(x) for x in rows]` is eager; the same with round brackets, `(f(x) for x in rows)`, is a **generator expression**, lazy.

**Generators against lists, measured.** The sum of all 7.7 million fares, two ways (practice step 6, median of 3 runs each):

```python
fares = [float(row[10]) for row in reader]  # a list: 7.7 million floats first
total = sum(fares)

total = sum(float(row[10]) for row in reader)  # a generator: one float at a time
```

| | Peak memory | Time |
|---|---|---|
| list | **315 MB** | 10.59 s |
| generator | **19 MB** | 10.13 s |

The same answer, $96,436,123.29, in the same time; the list alone broke the budget (7.7 million floats × 32 bytes is 235 MB, plus the room a list keeps free to grow). Use a list when you need the values more than once, in any order, or their count before the end; use a generator when you pass through them once.

**A pipeline of generators.** Generators can feed each other, each one doing one small step, like stations on an assembly line: `read_rows()` hands rows to `good_rides()`, which checks each one and hands on only the good ones, which the next step sorts or counts. Each station holds one row at a time, so the whole chain holds a few rows, whether the file has a thousand rows or a billion. Nothing moves until the last station asks for a row: the consumer pulls the data through the chain. (How a generator keeps its place while it pauses, and how to write your own iterator class, is the subject of 'Generators, decorators and context managers'. Here we use them.)

### 4. What you can compute while the data streams past, and with how much memory

A stream lets you see each row once, in the order it comes. Some answers need nothing more:

**Totals.** A running sum: `fare_cents += to_cents(row[FARE])`. Memory O(1): one number, whatever n. We add **cents** as whole numbers (9.95 dollars = 995 cents), so that 7.7 million additions are exact; `round()` repairs the tiny error of `float("9.95") * 100`, which is 994.9999999999999.

**Counts and the top ten.** `zones[int(row[ZONE])] += 1` in a `Counter`. Memory O(u), u = the number of different keys: 265 zones at most, however many trips. At the end, `zones.most_common(10)`, which uses `heapq.nlargest`: it walks once through the u counts and keeps only the 10 best in a heap, O(u log k) time with k = 10, O(k) extra memory ('Drill: count things with Python'). If u were huge (a billion different web addresses), the Counter itself would not fit: the interview answers show how to split it.

**A moving average.** A **moving average** (also **rolling average**) is the average of the last w values of a stream, recomputed as each new value arrives; w is the **window**. Ours: trips per hour, averaged over the last 24 hours. The class `MovingAverage` keeps the window in a **deque** (from `collections`: a list that is fast to change at both ends; with `maxlen=24` it forgets its oldest value by itself when a new one comes in) and a running sum of it:

```python
class MovingAverage:
    def __init__(self, window):
        self.window, self.values, self.total = window, deque(maxlen=window), 0

    def add(self, value):
        if len(self.values) == self.window:
            self.total -= self.values[0]  # the oldest value is about to fall out
        self.values.append(value)
        self.total += value
        return self.total / self.window if len(self.values) == self.window else None
```

In words: **the new window sum is the old sum, minus the value that falls out, plus the value that comes in; the average is that sum divided by w.** Worked with our numbers: the 24 hours of 1 January had 189,195 trips, so the average at 23:00 was 189,195 ÷ 24 = **7,883.125** trips per hour. The next hour, 00:00 on 2 January, had 2,876 trips, and the hour that falls out, 00:00 on 1 January (New Year's night), had 13,414: the new sum is 189,195 − 13,414 + 2,876 = 178,657, and the average 178,657 ÷ 24 = **7,444.04**. One subtraction and one addition per step, whatever the window: O(1) time per value, O(w) memory. (It is the prefix sum idea of 'Drill: running totals', moved along. With whole numbers the running sum stays exact; with floats, rounding errors pile up over a long stream, so re-add the window now and then.) Until 24 values have arrived, `add()` returns None, like pandas' `rolling(24).mean()`, which the test compares ours with.

Two conditions make it right: the values must come **in time order** (the window is "the last 24 hours", not "the last 24 rows that happened to come"), and **every hour must be there**, the empty ones as 0: an hour with no trips that is skipped would make the window reach 25 hours back. Our generator `hourly_counts()` turns a time-ordered stream of pickup times into one (hour, count) pair for every hour, empty hours included, and refuses times that go back. 'Time, dates and missing days' did the same with a spine of days in SQL. The file is not in time order: **2,956,241 rows** (38%) have an earlier pickup than the row before them. So the moving average needs the rides sorted first: part 6.

**What a stream cannot do cheaply.** An exact median (you would need all values, or a second pass), the number of different values when there are billions of them, anything that needs the rows in another order than they come. For those: sort first (part 6), split the data by key (the interview answers), or accept an approximate answer from a small summary such as a **sketch** (a small fixed-size table that estimates counts, such as the Count-Min sketch of 'Drill: count things with Python').

**Chunks: a middle way.** Instead of one row at a time, read a **chunk** of many rows (100,000, say) into a small table, compute on the whole chunk at once with fast library code, add the chunk's results to the running totals, and forget the chunk. pandas does it with `pd.read_csv(path, chunksize=100_000)`, which returns an iterator of DataFrames; pyarrow with `ParquetFile(path).iter_batches(batch_size=100_000)`, an iterator of **record batches** (small Arrow tables). Memory: one chunk, not the month. We measured all of them on the same month (practice step 6; "Python alone" is the peak after the imports, before reading anything; medians of 3 or 5 runs):

| Way | Python alone | Peak | Time |
|---|---|---|---|
| csv module, one row at a time (`summarize()`: rules, totals, zones) | 18 MB | **19 MB** | 32.67 s |
| pandas `read_csv(chunksize=100_000)`: the same rules, totals, zones | 97 MB | 156 MB | 3.58 s |
| pyarrow `iter_batches`, 4 columns | 74 MB | 155 MB | 0.77 s |
| pyarrow `iter_batches`, all 19 columns, default settings | 74 MB | **422 MB** | 1.07 s |
| pyarrow `iter_batches`, all 19 columns, three settings changed | 74 MB | 133 MB | 1.96 s |

The batches of the Parquet file needed 422 MB with all 19 columns, although each batch holds only 100,000 rows. We checked, as the ticket of this page asked: this file keeps the whole month in one row group, and with its default settings pyarrow fetches that block's compressed data ahead (`pre_buffer=True`), and its memory **allocator** (the part that hands out and takes back memory; pyarrow's default is called mimalloc) keeps freed memory for reuse instead of giving it back. With `pre_buffer=False`, `buffer_size=1 MB` (read the file in 1 MB pieces), smaller batches and the system's allocator (`ARROW_DEFAULT_MEMORY_POOL=system`), the same 19 columns streamed at 133 MB; with only the 4 needed columns, 155 MB with the defaults. Inside the fence of part 2, the 19 columns with default settings were killed (exit code 137), the 4 columns passed.

**Our choice for the job: the CSV file, read with the csv module, one row at a time.** By far the smallest memory (19 MB, almost nothing above Python itself), the same in every setting and for a file of any size, every row passes through the same Python rules as in 'A small pipeline: read, check, write', and the code needs no library at all. The price is time: 33 s against 3.6 s for pandas chunks and 0.8 s for pyarrow on 4 columns. For a nightly job that is fine. pandas chunks would also fit the budget and are nine times faster: a good second choice. Which format and which tool the pipeline should keep for good is measured again in 'File formats', 'Inside a Parquet file' and 'pandas, Polars and DuckDB'.

### 5. Broken rows in a stream

The TLC warned that it does not vouch for the data, and the month has broken rows. The function `check_ride()` asks of every ride the question of 'A small pipeline: read, check, write': "can this be a real trip of this month?", not "is it unusual?":

| Reason | A ride breaks it when ... | In January 2019 |
|---|---|---|
| `wrong_month` | its pickup is not in the file's month | 537: 1 in 2001, 2 in 2003, 22 in 2008, 50 in 2009, 366 in 2018, 2 in 2088, 94 in February 2019 |
| `negative:fare_amount` | the fare is below 0 | 7,129 |
| `negative:total_amount` | the total paid is below 0 | 7,127 |
| `dropoff_before_pickup` | the trip ends before it starts | 4 |
| `bad_time`, `not_a_number:<column>`, `wrong_field_count` | a time or number that cannot be read, a line with the wrong number of values | 0 |

**7,670 rows** broke at least one rule (a negative fare usually comes with a negative total: one row, two reasons), 0.10% of 7,696,617. A negative fare is most likely the correction of an earlier charge, not a trip: counted as a trip, it would lower the money and add a trip that never happened. A revenue report would have to handle corrections on purpose, so the rows are not thrown away.

What the job does with them, as in 'A small pipeline: read, check, write':

- **Reject with the reason, and keep.** Each broken row is written to `data/lake/rides_rejected/rides_rejected_2019-01.csv` with its line number and reasons, the moment it streams past; it is counted, and the stream goes on. Nothing about it stays in memory.
- **A rule for the whole file.** More than 10% rejected would mean the file itself is wrong (`check_file()` of the orders pipeline, imported); the run then stops. In a stream, that can only be known at the end, after some rows were already written. So the job writes everything into a temporary folder first and moves the files into the lake only when the whole run has worked: a refused file still leaves nothing in the lake. The month's file is replaced by each run, never added to.
- **Kept, but worth a look.** 53,627 trips have a distance of 0. That can be real (a trip cancelled after the meter started), so they stay, and the summary counts them. Likewise the 2,956,241 rows out of time order: an untidy file, not a broken row.

### 6. Sorting a file bigger than memory: the external sort

The moving average needs the rides in time order, and a lake file sorted by time is useful for everyone after us (the rides of one day sit together). Sorting in memory is not an option: Python's `sorted()` on the whole month as lists peaked at **5,715 MB** (30.8 s, one run), pandas' `sort_values` at **4,605 MB**.

An **external sort** sorts data bigger than memory with the disk as helper, in two steps:

1. **Sorted runs.** Read the stream in chunks of m rows that do fit, sort each chunk in memory, and write it to its own file: a **sorted run**. `write_sorted_runs()` does it with runs of m = 100,000 rides: the month made **77 runs** (76 full ones and one of 88,947), 77 small files in a temporary folder.
2. **Merge.** Open all runs at once and read them together, one row from each: the smallest of the 77 front rows is the smallest row of all, so hand it out, take the next row from the run it came from, and repeat. This is a **merge of sorted streams**, and Python has it: `heapq.merge(*runs, key=pickup_time)`. It keeps the 77 front rows in a heap, so finding the smallest costs about log₂ 77 ≈ 6 comparisons. Rows with equal keys come out in the order of the runs, so the merge is **stable** (equal rows keep their order).

Picture a library that must put 77 boxes of cards in alphabetical order on a table that holds one box at a time: sort each box alone, then put all 77 sorted boxes side by side and keep taking the front card that comes first in the alphabet.

The sort key is the pickup time as text, `"2019-01-01 00:46:40"`. Times written year-month-day-hour-minute-second, with leading zeros, sort as text exactly as they sort as times, so no conversion is needed.

**Memory: about one run.** A ride as a Python list takes 721 bytes (part 1), so a run of m rows takes about m × 721 bytes. Read it as "memory is the rows per run times the bytes per row". Worked: 100,000 × 721 = 72,100,000 bytes, 69 MB; plus Python and the module, 18 MB, makes about 87 MB. Measured: **95 MB**. The merge itself holds only 77 rows and 77 file buffers. The run size is the knob (practice step 6):

| Rows per run | Runs | Peak memory | Time of the whole job |
|---|---|---|---|
| 20,000 | 385 | 41 MB | 96.8 s (1 run) |
| 100,000 (our default) | 77 | **95 MB** | 102.8 s (median of 3) |
| 500,000 | 16 | **389 MB**: over the budget | 102.8 s (1 run) |

Smaller runs: less memory, more files open at once during the merge (an operating system limits how many files one program may open: `ulimit -n` says 1,048,576 on this server, and many systems allow only 1,024; with more runs than that, merge in rounds: merge groups of runs into longer runs, then merge those). The time hardly changed: it is spent on reading and writing rows, not on comparing them.

**The cost, in words.** Every row is read twice and written twice (the input and the runs, then the runs and the output): **two passes** over the data, which on a disk is the expensive part. The comparisons add up to O(n log n), like any sort by comparing: sorting the runs costs about n × log₂ m, the merge about n × log₂ r, r = n / m runs, and log₂ m + log₂ r = log₂ n. Memory O(m + r) instead of O(n). In SQL you meet the same thing: when a sort does not fit into its memory (`work_mem`), PostgreSQL writes sorted runs to disk and merges them, and `EXPLAIN ANALYZE` says `Sort Method: external merge`.

**The whole job is one chain of generators.** `run()` in [`rides_stream.py`](../../src/orbit/pipelines/rides_stream.py):

```
read_rows -> good_rides (check, reject, add to the Summary) -> write_sorted_runs     pass 1
merge_sorted (heapq.merge) -> write the lake file -> hourly_counts -> MovingAverage  pass 2
```

It took **102.8 s** (median of 3) with a peak of **95 MB**; inside the 256 MB fence it ran the same (94 MB, 101.4 s).

### 7. Is it right? Check against an exact answer computed another way

A streaming job has many places to go subtly wrong: a row lost at the edge of a chunk, an hour skipped in the window, a run forgotten in the merge. Testing it on tiny files catches the logic (`tests/test_pipelines_rides_stream.py`: an external sort of 500 rows against `sorted()`, the moving average against pandas, and more). On the real month we compared every answer with an **independent** computation: a different program reading a different file. The script [`check_exact.py`](../../labs/083-files-bigger-than-memory/check_exact.py) asks **DuckDB** (a small database that runs inside Python and reads Parquet files directly; added to `pyproject.toml` for this phase, `uv sync` installs it; 'Row store or column store?' looks at it closely) the same questions, from the original Parquet file, with the same rules written in SQL, and reads the whole month once with pandas (2.4 GB: outside the budget on purpose, for the check only). **19 of 19 checks agreed** exactly: the counts, every reason, the money to the cent, the top ten, all 744 hours, the busiest and quietest windows, the 31 daily averages, and the lake file (0 rows out of order; the same count, fares, pickup times and zones as the good rows of the Parquet file).

The answers for Tomás:

- **7,688,947 trips**, fares **$96,499,088.83**, paid in all **$121,758,620.81**; 7,670 rows rejected.
- **Trips per hour, 24-hour moving average**: busiest window ends at 04:00 on Saturday 26 January (13,058 trips per hour over Friday's day and night), quietest ends at 05:00 on 2 January (5,659, after New Year's Day). The busiest single hour: 18:00 on Friday 11 January, 20,726 trips; the quietest: 03:00 on 22 January, 661.
- **The ten busiest pickup zones**, all in Manhattan:

| # | Zone | Pickups |
|---|---|---|
| 1 | Upper East Side South (237) | 332,541 |
| 2 | Upper East Side North (236) | 323,104 |
| 3 | Midtown Center (161) | 312,644 |
| 4 | Midtown East (162) | 277,281 |
| 5 | Times Sq/Theatre District (230) | 263,902 |
| 6 | Penn Station/Madison Sq West (186) | 260,829 |
| 7 | Clinton East (48) | 241,115 |
| 8 | Murray Hill (170) | 239,460 |
| 9 | Union Sq (234) | 237,750 |
| 10 | Lincoln Square East (142) | 235,432 |

### Key terms

| Term | Meaning |
|---|---|
| **Memory footprint** | How much RAM (the computer's fast working memory) a program holds; its **peak** is the most it held at one moment |
| **VmHWM** | The peak resident memory of a process, from Linux's file /proc/self/status ("high water mark") |
| **cgroup** | Linux's fence around a group of processes, with a cap on their memory; over the cap, the kernel's OOM killer ends a process (exit code 137) |
| **OOM killer** | The part of Linux that ends a process with signal 9 when memory runs out (out of memory) |
| **Iterator** | An object that hands out values one at a time, when the next one is asked for (an open file, csv.reader) |
| **Python generator** | A function with yield: calling it runs nothing; each next() runs it to the next yield, which hands out a value and pauses |
| **yield / yield from** | Hand out one value and pause here / hand out every value of another iterator |
| **Generator expression** | `(f(x) for x in xs)`: like a list comprehension, but lazy, one value at a time |
| **Lazy evaluation** | Computing a value only when somebody asks for it; its opposite, computing everything first, is eager |
| **Streaming** | Processing data while it flows past, one piece at a time, keeping only a small summary |
| **Chunk (batch)** | A piece of the data that fits in memory, read and processed at once (pandas chunksize, pyarrow iter_batches) |
| **Moving average (rolling average)** | The average of the last w values of a stream, recomputed as each value arrives; w is the window |
| **deque** | A list that is fast at both ends; with maxlen it forgets its oldest item when a new one comes in |
| **External sort** | Sorting data bigger than memory: sort chunks into sorted runs on disk, then merge the runs |
| **Sorted run** | A chunk that was sorted in memory and written to its own file |
| **Merge of sorted streams** | Combining streams that are each sorted into one sorted stream by always taking the smallest front item (heapq.merge) |
| **Stable (sort, merge)** | Items with equal keys keep the order they had |
| **Cents** | Money as a whole number of cents, so that adding millions of amounts stays exact |

### Common mistakes

- Judging "will it fit?" by the size of the file: our 105 MB file took 2,459 MB in pandas.
- Measuring the memory of a whole program with tracemalloc, which sees only Python's own objects; or with ru_maxrss under `uv run`, which can show uv's memory.
- A memory limit nobody enforces; or an address-space limit (`ulimit -v`), which kills programs that only reserve addresses.
- `[... for row in rows]` where `(... for row in rows)` would do: a list of 7.7 million floats alone broke the budget.
- Reading a generator twice: the second loop gets nothing, silently.
- Expecting an error at the call of a generator: a missing file raises only at the first `next()`.
- A moving average over rows instead of time: skipping empty hours, or feeding rows that are not in time order.
- Summing money in floats over millions of rows instead of whole cents.
- Assuming a library's "read in batches" keeps memory small: measure it (422 MB with this file's single row group).
- Throwing broken rows away in a stream, or writing the output straight into the lake before the file rule has been checked.
- Runs too big for the budget (500,000 rows: 389 MB), or so many runs that the program runs out of open files.
- Trusting a streaming result without an independent check.

### Read more

- Python docs, [*Functional Programming HOWTO: Generators*](https://docs.python.org/3/howto/functional.html#generators): iterators, generator expressions and `yield`.
- Python docs, [*heapq*](https://docs.python.org/3/library/heapq.html): `merge`, `nlargest`, and how a heap works; [*collections.deque*](https://docs.python.org/3/library/collections.html#collections.deque).
- pandas docs, [*Scaling to large datasets*](https://pandas.pydata.org/docs/user_guide/scale.html): load less data, use smaller types, use chunking.
- Apache Arrow docs, [*pyarrow.parquet.ParquetFile*](https://arrow.apache.org/docs/python/generated/pyarrow.parquet.ParquetFile.html): `iter_batches`, `pre_buffer`, `buffer_size`.
- Wikipedia, [*External sorting*](https://en.wikipedia.org/wiki/External_sorting): runs, the k-way merge, and merging in several passes.
- Linux kernel docs, [*Control Group v2*](https://docs.kernel.org/admin-guide/cgroup-v2.html): `memory.max` and the OOM killer, the fence behind `MemoryMax`.
- The paper of this phase: Sergey Melnik and others, [*Dremel: Interactive Analysis of Web-Scale Datasets*](https://research.google/pubs/dremel-interactive-analysis-of-web-scale-datasets-2/) (VLDB 2010): how a columnar format lets a query read only the columns it needs, which is why the 4-column reads above were so much smaller.

## Practice

Everything runs in one **terminal** (the text window where you type commands), in the project folder: `cd ~/orbit`. No graphics card, no database and no port are needed. The **module** (a file of Python code) of this iteration is [`src/orbit/pipelines/rides_stream.py`](../../src/orbit/pipelines/rides_stream.py); the measuring scripts are in [`labs/083-files-bigger-than-memory/`](../../labs/083-files-bigger-than-memory/), with all numbers in [`results.md`](../../labs/083-files-bigger-than-memory/results.md) there.

### 1. Get the rides (1 min)

Download the month and the list of zones into `data/raw/taxi/` (no login; `data/` is in `.gitignore`, so the files never reach git). `curl` is a program that downloads a web address; `-L` follows a redirect, `-o` names the file to write:

```bash
mkdir -p data/raw/taxi
curl -L -o data/raw/taxi/yellow_tripdata_2019-01.parquet https://d37ci6vzurychx.cloudfront.net/trip-data/yellow_tripdata_2019-01.parquet
curl -L -o data/raw/taxi/taxi_zone_lookup.csv https://d37ci6vzurychx.cloudfront.net/misc/taxi_zone_lookup.csv
```

Then write the same month once as a CSV file (the **Parquet** file is packed and stored by columns; the CSV is plain text, one trip per line):

```bash
uv run python -m orbit.pipelines.rides_stream make-csv
ls -l data/raw/taxi/
```

`make-csv` reads the Parquet file in batches with pyarrow and writes `yellow_tripdata_2019-01.csv`: 7,696,617 rows, 702,894,041 bytes, in 10.6 s (one run), peak 314 MB. That is above the budget, and fine: it is a one-time step that stands in for the month arriving as CSV, not part of the nightly job. `ls -l` should show 110,439,634 bytes for the Parquet file and 12,331 for the zones.

### 2. Hit the limit (2 min)

First the whole month at once, inside a fence of 256 MB. `systemd-run --user --scope -p MemoryMax=256M -p MemorySwapMax=0` runs a command in a temporary **cgroup** (Linux's fence around a group of programs, with a memory cap) with no swap (no disk as overflow memory); `measure.py --one WAY` reads the month one way and prints its peak memory:

```bash
systemd-run --user --scope --quiet -p MemoryMax=256M -p MemorySwapMax=0 \
  uv run python labs/083-files-bigger-than-memory/measure.py --one pandas_parquet
echo "exit code: $?"
```

Nothing printed, and `exit code: 137`: the kernel killed the program with signal 9 (137 = 128 + 9) when it went over 256 MB. Without the fence it prints its peak, about 2,459 MB:

```bash
uv run python labs/083-files-bigger-than-memory/measure.py --one pandas_parquet
```

Now the same month streamed, in the same fence: the four needed columns of the Parquet file in batches (`arrow_batches_four`), which passes with a peak of about 155 MB, while all 19 columns with default settings (`arrow_batches`) are killed like pandas. Try both.

### 3. Read the code (2 min)

Open [`rides_stream.py`](../../src/orbit/pipelines/rides_stream.py). The text at the top lists the steps of a run. Then read, in this order:

- `read_rows()`: a **generator** (a function with `yield`, which hands out one value at a time and pauses in between). It checks the header and hands out one (line number, row) pair at a time.
- `check_ride()`: the rules; it returns a list of reasons, empty for a good ride. `Summary.add()` and `Summary.reject()`: the running totals, the counts per zone and per reason.
- `good_rides()`: the station of the chain that rejects and counts on the way and hands on only good rides.
- `write_sorted_runs()`, `read_run()`, `merge_sorted()`, `external_sort()`: the **external sort** (sorted chunks on disk, then one merge with `heapq.merge`).
- `hourly_counts()` and `MovingAverage`: trips per hour, empty hours included, and the **deque** (a list that forgets its oldest item) of the last 24 hours.
- `run()`: the chain, in two passes, and the move of the finished files into the lake.

### 4. Run the job inside the budget (3 min)

```bash
systemd-run --user --scope --quiet -p MemoryMax=256M -p MemorySwapMax=0 \
  uv run python -m orbit.pipelines.rides_stream run
echo "exit code: $?"
```

(Without a file name, `run` reads `data/raw/taxi/yellow_tripdata_2019-01.csv`.) It takes about 100 seconds. What we got (the times shortened):

```
... INFO orbit.pipelines.rides_stream run done: file=yellow_tripdata_2019-01.csv month=2019-01 in=7696617 good=7688947 rejected=7670 runs=77 fare=96499088.83 total=121758620.81 seconds=101.4 peak_mb=94
... WARNING orbit.pipelines.rides_stream rejected 7670 rows: dropoff_before_pickup=4, negative:fare_amount=7129, negative:total_amount=7127, wrong_month=537
trips 7,688,947, fares $96,499,088.83, paid in all $121,758,620.81
rejected 7,670 of 7,696,617: negative:fare_amount=7129, negative:total_amount=7127, wrong_month=537, dropoff_before_pickup=4
kept but suspicious: zero distance 53,627; out of time order in the file 2,956,241
trips per hour, 24-hour moving average: busiest window ends 2019-01-26 04h (13,058), quietest ends 2019-01-02 05h (5,659)
busiest pickup zones:
   1. Manhattan: Upper East Side South (zone 237): 332,541
   2. Manhattan: Upper East Side North (zone 236): 323,104
   ...
  10. Manhattan: Lincoln Square East (zone 142): 235,432
exit code: 0
```

7.7 million rides in a peak of 94 MB, inside the fence. Look at what it wrote:

```bash
ls -l data/lake/rides data/lake/rides_rejected
head -3 data/lake/rides/rides_2019-01.csv
cut -d, -f1-5 data/lake/rides_rejected/rides_rejected_2019-01.csv | head -4
```

`data/lake/rides/rides_2019-01.csv` (694,550,362 bytes) holds the good rides sorted by pickup time: its first ride starts at 2019-01-01 00:00:00. `cut -d, -f1-5` shows the first five columns of the rejected file: the source file, the line, the reasons, then the ride's own values. The 77 sorted runs were written to `data/tmp/` while the job worked and are gone. The log of every run is in `data/logs/rides_stream.log`.

### 5. Check it, and run the tests (1 min)

```bash
uv run python labs/083-files-bigger-than-memory/check_exact.py
uv run pytest tests/test_pipelines_rides_stream.py
```

`check_exact.py` (about 2 minutes; its full pandas read needs more than 2 GB of memory, so it runs outside the fence on purpose) runs the job into a temporary lake and compares every answer with **DuckDB** (a small database inside Python that reads the Parquet file directly) and with pandas. It printed one line per check and `19 of 19 checks agree`. The tests (32, 0.5 s) write tiny files into a fresh temporary folder, never the real month: laziness, every rule, the summary, the external sort against `sorted()`, the moving average against pandas' `rolling().mean()`, empty hours, a whole run, a run twice, a refused run that writes nothing, and `make-csv`.

### 6. Measure every way (1 min to start)

```bash
uv run python labs/083-files-bigger-than-memory/measure.py csv_stream pandas_chunks arrow_batches_four
```

Each way runs several times, each time in a **fresh** Python process (the peak of a process only grows, so two ways in one process would mix their peaks), and the script prints the medians of peak memory and time. Without names it runs all 15 ways (about 15 minutes). `uv run python labs/083-files-bigger-than-memory/bytes_per_row.py` measures the bytes of one ride in the file and in Python structures. Our numbers are in the tables of the theory and in [`results.md`](../../labs/083-files-bigger-than-memory/results.md).

### What you built

- [`src/orbit/pipelines/rides_stream.py`](../../src/orbit/pipelines/rides_stream.py): a chain of generators that reads a month of rides of any size with the memory of a few rows; the rules and the rejected file; a streaming summary (totals in cents, pickups per zone, top ten); an external sort with `heapq.merge`; a 24-hour moving average over a time-ordered stream; and the commands `make-csv` and `run`
- The rides in the lake: `data/lake/rides/rides_2019-01.csv` (good rides, sorted by pickup time) and `data/lake/rides_rejected/rides_rejected_2019-01.csv`
- The memory budget made real with a cgroup, and the measurements of 15 ways to read the month: [`labs/083-files-bigger-than-memory/`](../../labs/083-files-bigger-than-memory/)
- An independent check that agrees on 19 of 19 answers, and tests on tiny files: [`tests/test_pipelines_rides_stream.py`](../../tests/test_pipelines_rides_stream.py)

**For the assistant:** later iterations import `from orbit.pipelines import rides_stream` and reuse `read_rows`, `check_ride`, `Summary`, `external_sort`, `merge_sorted`, `hourly_counts`, `MovingAverage`, `peak_memory_mb` and `run`; the CSV month is `rides_stream.CSV_FILE`, the lake layout `data/lake/rides/rides_YYYY-MM.csv` and `data/lake/rides_rejected/rides_rejected_YYYY-MM.csv`, kept unless a page changes it on purpose and says so.

## Quiz after

These questions are about what you built and saw. Write your answer on the **Your answer** line under each question. Answer all 10 first, and only then check them in [Answers: quiz after](#answers-quiz-after) at the end of this page.

Reminder: a **generator** is a function with `yield` that hands out one value at a time; **streaming** means processing data while it flows past, keeping only a small summary; the **peak** memory is the most memory a program held at one moment; an **external sort** sorts data bigger than memory with sorted pieces on disk.

**1.** The Parquet month is 105 MB on disk, yet `pd.read_parquet()` peaked at 2,459 MB. Why?

- A. pandas reads every file three times
- B. The file was downloaded incompletely
- C. pandas keeps a copy of the file on disk in memory as well
- D. The file is compressed and packed; unpacked, 19 columns × 7.7 million values take about 1 GB, and for a moment the Arrow table and the pandas DataFrame both exist

**Your answer:**

**2.** `rows = read_rows(Path("missing_2019-01.csv"))` runs without an error. When does the `FileNotFoundError` come?

- A. At the first `next(rows)` (or the first step of a `for` loop): calling a generator runs none of its code
- B. Never: generators ignore errors
- C. When the program ends
- D. When `rows` is printed

**Your answer:**

**3.** `summarize()` streamed all 7.7 million rows with a peak of 19 MB, 1 MB above Python alone. What does its memory grow with?

- A. With the number of different keys it counts (265 zones, a few reasons), not with the number of rows
- B. With the number of rows: about 1 MB per million rows
- C. With the size of the file on disk
- D. With the number of columns of the file

**Your answer:**

**4.** The 24 hours of 1 January had 189,195 trips. The next hour had 2,876 trips, and the hour that falls out of the window had 13,414. What is the new 24-hour average?

- A. (189,195 + 2,876) ÷ 25 = 7,682.84
- B. (189,195 − 13,414 + 2,876) ÷ 24 = 7,444.04
- C. 189,195 ÷ 24 = 7,883.13
- D. (13,414 + 2,876) ÷ 2 = 8,145

**Your answer:**

**5.** `hourly_counts()` hands out a count of 0 for an hour with no trips instead of skipping it. Why?

- A. To make the output file longer
- B. Because a deque cannot hold a missing value
- C. A skipped hour would make the window of 24 values reach 25 hours back, so the average would be over the wrong hours
- D. Because DuckDB needs it

**Your answer:**

**6.** The job with runs of 500,000 rows peaked at 389 MB; with runs of 100,000, at 95 MB. Why?

- A. Bigger runs make more run files
- B. The merge holds every row of every run
- C. Memory is about the rows per run times the bytes per row in Python: 500,000 × 721 bytes is about 344 MB, plus Python
- D. Big runs switch the sort to another algorithm

**Your answer:**

**7.** During the merge of the 77 runs, what does `heapq.merge` hold in memory?

- A. One row from each run (77 rows) in a heap, plus the file buffers; each step hands out the smallest and takes the next row from the same run
- B. All 7.7 million rows, sorted
- C. One whole run at a time
- D. Nothing: it reads the rows straight from the CSV file of the month

**Your answer:**

**8.** Inside `systemd-run ... -p MemoryMax=256M`, pandas ended with exit code 137 and printed nothing. What happened?

- A. pandas found an error in the file
- B. The disk was full
- C. systemd ran out of time
- D. The cgroup's cap was reached and the kernel's OOM killer ended the process with signal 9: 137 is 128 + 9

**Your answer:**

**9.** 7,129 rides have a negative fare. What does the job do with them?

- A. Turns them into positive fares
- B. Rejects them with the reason `negative:fare_amount` into the rejected file, counts them, and goes on; they are most likely corrections of a charge, not trips
- C. Stops the run, because a negative fare is impossible
- D. Keeps them in the totals, because they are real data

**Your answer:**

**10.** How does the page show that the streamed answers are exactly right?

- A. By running the job twice and comparing the two results
- B. With the tests on tiny files, which cover the real month
- C. DuckDB, a different program, answers the same questions from the original Parquet file with the same rules in SQL, and pandas reads the whole month once; all 19 answers agree
- D. By comparing the size of the lake file with the size of the CSV file

**Your answer:**

**Done?** Check yourself in [Answers: quiz after](#answers-quiz-after).

## Interview questions

After this iteration you can answer these. Pick two, say your answer out loud in under 2 minutes, then compare with the [model answers](#answers-interview-questions) at the end of this page.

A few words appear in almost every question:

- **Generator:** a Python function with `yield`, which hands out one value at a time and pauses in between; nothing is computed before it is asked for (lazy).
- **Streaming:** processing data while it flows past, keeping only a small summary, instead of loading all of it.
- **External sort:** sorting data bigger than memory by sorting pieces into files and merging them.

### Data engineering and Python

**1. How do you process a file that does not fit in memory?**

*Think of measuring first, reading fewer columns and smaller types, streaming with generators, chunks, what a stream can compute, sorting and splitting by key, and tools that do it for you.*

**2. Write a generator that reads a huge file and compute something with it. Generators or lists: when each?**

*Think of yield, laziness, a chain of generators, using a generator only once, and the memory you measured.*

**3. Merge two sorted streams into one sorted stream. Then k streams.**

*Think of two pointers, what happens when one stream ends, equal values, and a heap for k streams.*

**4. Compute a moving average over a stream.**

*Think of a deque with a fixed length, a running sum, the cost per value, missing time steps, and floats.*

**5. Find the 10 most requested URLs in a 10 GB log with little memory.**

*Think of what grows with the number of different URLs, splitting by the hash of the key, and a heap of 10.*

**6. Sort a file bigger than memory. What does it cost?**

*Think of runs, the merge, the run size, open files, and the number of passes over the disk.*

### Machine learning and Python

**7. What are iterators and generators in Python, and where do you use them in machine learning code?**

*Think of next(), StopIteration, yield, and feeding a model in batches.*

**8. Which data structures do you use to keep large amounts of data in memory?**

*Think of the bytes of a Python object, packed arrays, smaller types, categories, and structures that keep only a summary.*

### From the question banks

The folder [questions/](../../questions/) holds three lists of interview questions, with an estimate of how often each one is asked: **AI** (AI engineering), **DE** (data engineering) and **ML** (machine learning engineering). The number is the question's number in its list. This iteration prepares you for the questions below. Ask yourself each one. The last column says where on this page the answer is.

| Bank | Question | Where the answer is |
|---|---|---|
| DE 151 · ML 465 | A file (or a dataset) is bigger than memory: how do you process it? | [Interview question 1](#answers-interview-questions), [Theory, parts 1 to 6](#1-the-rides-and-the-memory-a-file-really-takes), [Practice, steps 2 and 4](#2-hit-the-limit-2-min) |
| DE 152 | Merge two sorted streams. | [Interview questions 3 and 6](#answers-interview-questions), [Theory, part 6](#6-sorting-a-file-bigger-than-memory-the-external-sort) |
| DE 155 | Generators or lists? | [Interview question 2](#answers-interview-questions), [Theory, part 3](#3-iterators-and-generators-one-row-at-a-time) |
| DE 157 | A moving average over a stream. | [Interview question 4](#answers-interview-questions), [Theory, part 4](#4-what-you-can-compute-while-the-data-streams-past-and-with-how-much-memory) |
| ML 57 | A 10 GB log: the top 10 URLs with limited memory. | [Interview question 5](#answers-interview-questions), [Theory, part 4](#4-what-you-can-compute-while-the-data-streams-past-and-with-how-much-memory) |
| ML 459 | Generators and iterators. | [Interview questions 2 and 7](#answers-interview-questions), [Theory, part 3](#3-iterators-and-generators-one-row-at-a-time) |
| ML 464 | Data structures for large volumes in memory. | [Interview question 8](#answers-interview-questions), [Theory, part 1](#1-the-rides-and-the-memory-a-file-really-takes) |

## Finish

1. Add a row for this iteration to the [progress table](../README.md#progress), with your two quiz scores and the date, for example:

```
| 083 | [Files bigger than memory](phase-08-python-pipelines/083-files-bigger-than-memory.md) | Build | 6/10 | 9/10 | 2027-02-23 |
```

2. Add what you measured to the [scoreboard](../../docs/scoreboard.md), with your own numbers from practice steps 4 and 6 (put the next free number in the first column):

```
| N | 083 · Files bigger than memory | One month of taxi rides (7,696,617 trips, CSV 670 MB): check, totals, top ten zones, 24-hour moving average, external sort by pickup time, inside a 256 MB memory cap | the streaming job: peak 95 MB, 102.8 s (median of 3); the summary alone: 19 MB, 32.7 s; 19 of 19 answers equal to DuckDB | pandas, the whole month at once: 2,459 MB (Parquet), 2,800 MB (CSV), killed by the cap; pandas chunks 156 MB, 3.6 s | labs/083-files-bigger-than-memory/measure.py and check_exact.py |
```

3. Update the counts in the README (how many iterations you have finished, how ready you are for each interview, how far the next milestone is):

```bash
uv run python scripts/build_roadmap.py
```

4. Save a snapshot of your work in git (the project's history) and upload it. `git status` first: nothing under `data/` may be in the list (it is in `.gitignore`), and `labs/083-files-bigger-than-memory/runs.jsonl` is the saved measurement:

```bash
git status
git add -A
git commit -m "Iteration 083: Files bigger than memory"
git push
```

## Answers

Open each part only after you have answered its questions.

### Answers: quiz before

**1. C.** Taught in 'A small pipeline: read, check, write', theory part 5. `else:` runs only when the `try` block raised nothing; it keeps the code that must not be protected by the `except` out of the `try`. In that page, the check "is the purchase on the file's day?" sits in `else:`, after the time was read. Our `check_ride()` does the same with the pickup time.
*Why not the others:* A: that is the `except ValueError:` block. B: that is `finally:`. D: an exception that is not caught travels up and skips `else:`.

**2. D.** Taught in 'A small pipeline: read, check, write', theory part 6. With `log.info("in=%d", n)` the logging module builds the text only when the line passes the level; an f-string builds it before the call, even for a DEBUG line that is then thrown away. In a stream of 7.7 million rows, a DEBUG line per rejected row built for nothing would cost real time.
*Why not the others:* A: f-strings are allowed, only wasteful. B: `%d` writes a whole number, but that is not the reason. C: the line is one text; there are no columns.

**3. C.** Taught in 'A small pipeline: read, check, write', theory part 6. A module only writes to its logger; the program decides where the lines go, once, at its start. Our `rides_stream.main()` calls the same `setup_logging()` of the orders pipeline, and the lines go to `data/logs/rides_stream.log` and the terminal.
*Why not the others:* A: a module that configures logging forces its choice on every program that imports it. B: Python prints only WARNING and above through its last-resort handler when nobody configured anything. D: the exit code says how the program ended, not where its log goes.

**4. A.** Taught in 'Get data from an API', theory part 2. `OFFSET` means "skip": the database still reads every skipped row. A cursor says where to start, and an index on (time, id) goes there directly. The same idea makes a stream cheap: never read again what you have already passed.
*Why not the others:* B: the answer has 50 rows either way. C: the rate limit counts requests, not their depth. D: a cursor is a small bookmark, not a list.

**5. B.** Taught in 'Get data from an API', theory part 2. The last page can be exactly full, and some APIs send short pages in the middle; the documented signal (`"next_cursor": null` for that partner) is the only safe end.
*Why not the others:* A: see above. C: the rule does not cause repeats. D: short pages are normal at the end of a list.

**6. C.** Taught in 'How fast is your code?', theory part 3, rule 6. tracemalloc records every new object, which slows the code down; the timing would include that work. Measure memory and time in separate runs, as our `measure.py` keeps them apart (it uses VmHWM, which costs nothing while the code runs).
*Why not the others:* A: the results stay the same, only slower. B: the clock keeps running. D: nothing crashes.

**7. A.** Taught in 'Drill: count things with Python', theory part 7. Cutting text into pieces is the expensive part of reading a file in Python. That is why our job reads the file once and why `summarize()` (33 s) is slower than a vectorized chunk reader (3.6 s): it parses every value of every row in Python.
*Why not the others:* B: the dictionary held 155,155 keys quickly. C: line by line was the cheap way in memory, and fast. D: a regular expression would be slower still.

**8. D.** Taught in 'Drill: running totals', theory part 1. `itertools.accumulate` hands out the running totals 3, 7, 14, 16, without the 0 in front. It is also an iterator: lazy, one value at a time, like the generators of this page.
*Why not the others:* A: those are the prefix sums P with the 0 in front. B: `sum()` gives 16. C: accumulate runs from the left.

**9. B.** Taught in 'Time, dates and missing days', theory part 2. With `[start, end)` every moment belongs to exactly one day. Our month rule is the same idea written as text: the pickup's first seven characters must be "2019-01", so 2019-02-01 00:00:00 belongs to February.
*Why not the others:* A: the half-open range is right on every day, with or without a clock change. C: the end is a real time. D: SQL compares times with `<` and `>=` without trouble.

**10. A.** Taught in 'Duplicates and upserts', theory part 7. A hash function is **deterministic** (the same text always gives the same code) and spreads different texts apart. The same property splits a huge log into files by the hash of the URL, so that all lines of one URL land in the same file (interview question 5).
*Why not the others:* B: md5 codes always have 32 hexadecimal characters. C: a hash cannot be turned back. D: then no two runs could ever be compared.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress).

Now go back up and read the [theory](#theory).

### Answers: quiz after

**1. D.** Theory part 1. Parquet compresses columns and writes repeated values once; unpacked into Arrow the month took 1,051 MB, the DataFrame 1,241 MB, and the peak (2,445 to 2,459 MB) came while both existed during the conversion. The size of a file on disk does not say how much memory it needs.
*Why not the others:* A: it reads the file once. B: the file has all 7,696,617 rows (DuckDB counted them too). C: pandas keeps no copy of the file's bytes.

**2. A.** Theory part 3. Calling a generator returns a generator object without running any of its code, not even `open()`. The first `next()` runs it to its first `yield`, and that is where the missing file is found. The test `test_read_rows_missing_file_raises_only_when_asked` checks it.
*Why not the others:* B: errors inside a generator travel up as usual, at the moment the code runs. C and D: printing a generator shows `<generator object ...>` and runs nothing; the error comes at the first value asked for.

**3. A.** Theory part 4. A stream keeps only its summary: a few numbers, one count per reason and one per zone (at most 265). Ten times the rows would need ten times the time and the same memory.
*Why not the others:* B: the rows are forgotten as soon as they are counted. C: the file is read through an 8 kB buffer. D: the columns of a row are held only while that one row is checked.

**4. B.** Theory part 4. The new window sum is the old one minus the value that falls out plus the value that comes in: 189,195 − 13,414 + 2,876 = 178,657, divided by the window of 24: 7,444.04.
*Why not the others:* A: the window stays 24 hours; nothing falls out there. C: that is the old average. D: two hours are not a window of 24.

**5. C.** Theory part 4. The window must be the last 24 hours, so it must hold 24 consecutive hours. Without the empty hours as 0, 24 values could cover 25 hours or more. Every hour of January 2019 had trips (744 hours), but the test `test_hourly_counts_fills_empty_hours_and_crosses_days` shows the rule.
*Why not the others:* A: the counts are not written to a file. B: a deque can hold any value. D: DuckDB built its own list of all hours to check ours.

**6. C.** Theory part 6. While pass 1 builds a run, the whole run is in memory as Python lists, about 721 bytes per ride. 500,000 × 721 bytes is 344 MB, plus about 18 MB of Python and the module, plus the room a growing list keeps free: 389 MB measured, over the 256 MB budget. 100,000 rows: about 87 MB expected, 95 MB measured.
*Why not the others:* A: bigger runs make fewer files (16 instead of 77). B: the merge holds one row per run. D: every run is sorted the same way, with Python's sort.

**7. A.** Theory part 6. A merge only needs the front row of each run: the smallest of them is the smallest of all. The heap finds it in about log₂ 77 ≈ 6 comparisons, then the next row of that run takes its place. O(r) memory for r runs.
*Why not the others:* B: that is what the external sort avoids (5,715 MB with `sorted()`). C: that is pass 1, while the runs are made. D: the merge reads the run files, which are sorted; the month's file is not.

**8. D.** Theory part 2. The cgroup's cap is enforced by the kernel: over it, the OOM killer sends signal 9, which the program cannot catch, so it cannot even print an error. The shell shows 128 + the signal number.
*Why not the others:* A: an error in the file would print a traceback and give exit code 1. B: nothing was written to disk. C: there is no time limit in the command.

**9. B.** Theory part 5. A negative fare cannot be the price of a trip; it is most likely a correction. The job rejects it with its reason, keeps it in `rides_rejected_2019-01.csv` where nothing is lost, and goes on: 7,670 rejected rows are 0.10%, far below the 10% that would stop the run.
*Why not the others:* A: making the fare positive would be a guess and would count a correction as a second trip. C: one bad row never stops the run; only a bad file does. D: kept in the totals, they would lower the money and add trips that did not happen.

**10. C.** Theory part 7. An independent check uses a different program and a different file: DuckDB reads the original Parquet file with the rules written again in SQL; pandas reads the whole month once (outside the budget, for the check only). All 19 answers agreed: counts, reasons, cents, the top ten, all 744 hours, the windows, the 31 daily averages and the lake file.
*Why not the others:* A: the same code twice repeats the same mistake. B: the tests prove the logic on tiny files, not the numbers of the real month. D: the sizes differ anyway (the rejected rows are not in the lake file) and say nothing about the values.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress) next to your quiz-before score.

Next: the [interview questions](#interview-questions).

### Answers: interview questions

Read these only after you have answered out loud. The words in **bold** are the proper technical terms: use them in a real interview. The plain explanation next to each one is for you, so you understand what you are saying.

#### 1. How do you process a file that does not fit in memory?

First ask: how big is it (rows, columns, on disk and in memory), what is the answer (a total, a top list, a sorted file, a model), how often, and how much memory and time do we have? Then go down this ladder and stop at the first step that fits:

1. **Measure, do not guess.** A 105 MB Parquet file took 2,459 MB in pandas. Measure the **peak** (VmHWM, not tracemalloc), and make the limit real (a container or cgroup memory cap) so a test fails the way production would.
2. **Load less.** Only the columns you need (4 of 19 columns: 672 MB instead of 2,459 MB in pandas), only the rows you need (filters pushed down to the reader), smaller types (float32 instead of float64, a category or a small integer instead of a text).
3. **Stream.** Read row by row with **generators** or in **chunks** (`pd.read_csv(chunksize=...)`, `pyarrow.parquet.ParquetFile.iter_batches()`), keep only a running summary: totals, counts, a top k with a heap, a moving average with a deque. Memory O(1) or O(number of keys) instead of O(n). Ours: 7.7 million rides in 19 MB with the csv module, 156 MB with pandas chunks (nine times faster).
4. **When the answer needs another order or all keys:** an **external sort** (sorted runs on disk, then `heapq.merge`), or **split by key** (hash-partition the rows into files so that each key's rows land in one file, process each file alone).
5. **Let a tool do it.** DuckDB and Polars process data bigger than memory and spill to disk; at the size of many machines, Spark (later phases).
6. **Approximate** when exact is not needed: a sample, or a sketch (Count-Min for frequencies, HyperLogLog for distinct counts).

Then prove the result: compare with an exact answer from another tool on a sample or once on a big machine (we matched DuckDB on 19 of 19 answers).

#### 2. Write a generator that reads a huge file and compute something with it. Generators or lists: when each?

```python
import csv


def rows(path):
    with open(path, newline="") as file:
        reader = csv.reader(file)
        next(reader)  # the header
        yield from reader  # one row at a time


def fares(rows):
    for row in rows:
        fare = float(row[10])
        if fare >= 0:  # skip corrections
            yield fare


total = sum(fares(rows("yellow_tripdata_2019-01.csv")))  # pulls the rows through the chain
```

- A **generator** runs only when the next value is asked for, hands out one value with `yield`, and pauses. The chain holds one row at a time, so memory does not grow with the file.
- Measured on 7.7 million fares: the sum from a list peaked at 315 MB, from a generator expression at 19 MB, in the same time (10.6 and 10.1 s).
- **List** when you need the values several times, in any order, by position, or their length before the end; when the data is small. **Generator** when you pass once, when the data is big or endless (a stream of events), or when you may stop early (`next()` of the first match).
- Traps: a generator is **used up** after one pass; errors appear at the first `next()`, not at the call; `len()` does not work on it.

#### 3. Merge two sorted streams into one sorted stream. Then k streams.

```python
def merge_two(left, right):
    left, right = iter(left), iter(right)
    end = object()  # a marker no real value can be equal to (None might be a real value)
    a, b = next(left, end), next(right, end)
    while a is not end and b is not end:
        if b < a:  # take from the right only when strictly smaller: equal values keep their order
            yield b
            b = next(right, end)
        else:
            yield a
            a = next(left, end)
    while a is not end:  # one stream ended: the rest of the other follows as it is
        yield a
        a = next(left, end)
    while b is not end:
        yield b
        b = next(right, end)
```

- Two pointers, one per stream; each step hands out the smaller front value. O(n + m) time, O(1) memory, and it works on endless streams because it is a generator.
- Edge cases: an empty stream, equal values (taking from the left on ties makes it **stable**), values that may be `None` (hence the marker).
- **k streams:** keep the k front values in a heap; each step pops the smallest and pushes the next value of the same stream: O(n log k). That is `heapq.merge(*streams, key=...)`, which our external sort uses for 77 runs. (Merging pairs again and again also gives O(n log k).)
- Checked: our `merge_two` gives the same as `sorted(a + b)` and `heapq.merge(a, b)` on 200 random pairs of lists.

#### 4. Compute a moving average over a stream.

```python
from collections import deque


def moving_average(values, window):
    recent, total = deque(maxlen=window), 0
    for value in values:
        if len(recent) == window:
            total -= recent[0]  # the oldest value falls out
        recent.append(value)  # maxlen drops the oldest by itself
        total += value
        if len(recent) == window:
            yield total / window
```

- O(1) per value (one subtraction, one addition), O(w) memory. Recomputing `sum(recent)` each time would be O(w) per value.
- Ask: a window of the last w **values** or the last w **minutes**? For time windows, the stream must be in time order and empty time steps must count as 0 (or keep (time, value) pairs and drop from the left while the oldest is older than the window).
- Floats: a running sum drifts slowly over millions of values; re-sum the window now and then (`math.fsum`), or keep integers (counts, cents).
- Variants: an **exponential moving average**, `avg = α × value + (1 − α) × avg`, needs O(1) memory and no window at all; a moving **median** needs two heaps.
- Ours: trips per hour over 24 hours, 744 hours of January 2019, equal to DuckDB's `avg() OVER (ROWS BETWEEN 23 PRECEDING AND CURRENT ROW)` to the sixth decimal, and to pandas' `rolling(24).mean()` in the tests.

#### 5. Find the 10 most requested URLs in a 10 GB log with little memory.

Reading line by line is not the problem; the **Counter** of all different URLs is, if there are hundreds of millions of them. Split the work by the **hash** of the URL, so that every line of one URL lands in the same part:

```python
import hashlib
import heapq
import os
from collections import Counter


def top_urls(log_path, folder, k=10, parts=64):
    files = [open(f"{folder}/part_{i:03d}.txt", "w") for i in range(parts)]
    with open(log_path) as log:
        for line in log:  # pass 1: send every URL to the file chosen by its hash
            url = line.split()[6]  # the 7th field of a common web-server log line
            part = int(hashlib.md5(url.encode()).hexdigest(), 16) % parts
            files[part].write(url + "\n")
    for file in files:
        file.close()
    best = []  # pass 2: count one part at a time, keep the k best in a heap
    for i in range(parts):
        path = f"{folder}/part_{i:03d}.txt"
        with open(path) as part:
            counts = Counter(line.rstrip("\n") for line in part)
        for url, n in counts.items():
            if len(best) < k:
                heapq.heappush(best, (n, url))
            elif n > best[0][0]:
                heapq.heapreplace(best, (n, url))
        os.remove(path)
    return sorted(best, reverse=True)
```

- Each part holds about 1/64 of the different URLs, so one part's Counter fits; a URL is never split between parts, so its count in its part is its full count. The heap holds 10 pairs.
- Cost: the log read once, written once into parts, read again: O(n) time, O(u / parts + k) memory. Choose the number of parts so that one part's Counter fits.
- Use a stable hash (md5), not Python's `hash()`, which changes between runs for texts.
- If few URLs repeat a lot, one pass with a Counter may already fit: measure first. If an approximate answer is enough: a **Count-Min sketch** with a heap, in fixed memory. At the size of many machines: the same split is MapReduce or Spark's `groupBy`.
- Checked on a made-up log of 20,000 lines against `Counter.most_common`.

#### 6. Sort a file bigger than memory. What does it cost?

- **Pass 1, sorted runs:** read chunks of m rows that fit, sort each in memory, write each to a file. **Pass 2, merge:** open all r = n / m runs, merge with a heap of their front rows (`heapq.merge`), write the output.
- **Time:** O(n log n) comparisons in all (n log m for the runs, n log r for the merge); in practice the disk dominates: every row is read twice and written twice. **Memory:** O(m) during pass 1, O(r) during the merge.
- **The run size** is the knob: on our month, runs of 20,000 / 100,000 / 500,000 rows peaked at 41 / 95 / 389 MB, in about the same time.
- **Too many runs** for the open-file limit: merge in rounds (groups of runs into longer runs). Each round is one more pass over the data.
- **Tricks:** choose a sort key that is cheap to compare (ISO times sort as text); write runs compactly; keep the sort stable if equal keys must keep their order; often you do not need a full sort at all (a top k needs a heap, a group-by can hash-partition).
- In databases the same happens when a sort exceeds its memory: PostgreSQL's `Sort Method: external merge` in `EXPLAIN ANALYZE`.

#### 7. What are iterators and generators in Python, and where do you use them in machine learning code?

- An **iterable** is anything a `for` loop can walk (a list, a file); calling `iter()` on it gives an **iterator**, an object with `__next__()` that hands out the next value and raises `StopIteration` when there is none. A `for` loop calls `next()` until `StopIteration`.
- A **generator** function (with `yield`) is the short way to write an iterator: Python keeps its local variables and its place between values. A generator expression `(x * 2 for x in xs)` is the one-line form.
- Properties: **lazy** (nothing is computed before it is asked for), one pass, memory of one item, can be endless, can be chained (`itertools` has `islice`, `chain`, `batched` and more).
- In machine learning: feeding training data in **batches** (a PyTorch `DataLoader` is an iterable; a generator that reads files and yields batches of examples lets a model train on more data than fits in memory), streaming predictions over a large table, reading a dataset that is too big to load (Hugging Face datasets in streaming mode). 'Generators, decorators and context managers' looks at how they work inside and writes one that feeds batches.

#### 8. Which data structures do you use to keep large amounts of data in memory?

- **Know the cost of a Python object.** Measured on our rides: a row is 91 bytes in the CSV and 721 bytes as a list of texts, 665 as a tuple, 937 as a dictionary. A float in a list costs 32 bytes, in a packed array 8.
- **Packed arrays instead of objects:** NumPy arrays, `array.array`, Arrow and pandas columns hold numbers side by side without an object each: 8 bytes per float64, 4 per float32, 2 for a zone number in uint16. Columns instead of rows.
- **Smaller types:** float32 instead of float64 where the precision is enough, the smallest integer type that holds the values, **categories** (dictionary encoding: store each repeated text once and a small number per row), booleans as bits.
- **Rows as tuples or classes with `__slots__`** rather than dictionaries when you must keep Python objects; one dictionary per row repeats every column name's reference.
- **Keep a summary, not the data:** a Counter of keys, a heap of the top k, a deque of the last w, running totals.
- **Probabilistic structures** for huge key sets: a **Bloom filter** ("have I seen this key?" with a small chance of a false yes, in a few bits per key), Count-Min sketch (frequencies), HyperLogLog (distinct counts).
- **Memory-mapped files** (`numpy.memmap`, Arrow files): the operating system loads only the pages you touch.

---

<!-- nav:start -->
**Previous:** [082 · Get data from an API](082-get-data-from-an-api.md) · **Next:** [084 · Test the pipeline](084-test-the-pipeline.md) · [Phase 08: The first pipeline](README.md) · [Roadmap](../../ROADMAP.md)

**Next milestone:** *Your pipeline runs by itself every night.* (Run it every night: cron, in 9 iterations)
<!-- nav:end -->
