# 089 · pandas, Polars and DuckDB

`DE` · `Lab` · [Phase 08: The first pipeline](README.md) · 30 minutes

**Goal:** solve one real report on a month of taxi rides (7.7 million rows) with three popular tools for tables in Python, pandas, Polars and DuckDB, prove that all three give exactly the same answer, and measure on our server the time, the memory and the number of processor cores each one uses. Then make a slow pandas script fast in two ways (drop the loop over rows, choose smaller column types), and write a join of two tables by hand, as two lists of dictionaries, to see what the tools do for you. At the end you can answer the interview question "Join two lists of dictionaries without pandas. What is the complexity?" with code and with numbers of your own.

**You will learn:** what a DataFrame is, and how pandas, Polars and DuckDB differ (eager or lazy, one core or many, Python methods or SQL); how to write a filter, a group-by, a merge, a pivot and a top ten in each; how to check that three tools agree to the cent, and the trap in pandas' CSV reader that made them disagree; how to measure time, peak memory and cores busy fairly when other programs share the server; why a Parquet file with one row group slows DuckDB down; why a loop over rows is hundreds of times slower than a vectorized line; how column types (dtypes) such as category, int16, Int8 and pandas 3's `str` cut memory, and why money must not go into float32; how a nested-loop join and a hash join work, what each costs, how they treat repeated and missing keys; and what the real tools add on top (sort-merge join, parallel hash join, spilling to disk).

**Words you need first:**

- **Terminal:** the text window where you type commands. All commands on this page run in the project folder, `~/orbit`.
- **uv:** the tool that installs Python and the libraries the project needs; `uv run python ...` runs a Python file with them ('Setup and first LLM call').
- **Table, row, column:** data in rows (one record each, here one taxi ride) and columns (one kind of value each, such as the fare), like a sheet of a spreadsheet ('Meet the data: load the shop into Postgres').
- **pandas:** Python's best-known library for tables in memory ('Look before you model').
- **Join:** putting the rows of two tables side by side where a key, such as a customer id, is equal; an **inner join** keeps only the rows that found a partner, a **left join** keeps every row of the left table ('Joins and their traps').
- **Dictionary (hash map):** Python's lookup table of keys and values, `{"237": "Upper East Side South"}`, which finds a key in about the same time however many keys it holds ('Drill: count things with Python').
- **Big O:** how the work grows with the size of the input: O(n) grows like n, O(n²) like n times n ('Drill: count things with Python', 'How fast is your code?').
- **Median:** the middle of several timings after sorting them; one slow run does not move it ('How fast is your code?').
- **Peak memory, VmHWM:** the most memory a program held in RAM at any moment; Linux writes it on the line `VmHWM` of the file `/proc/self/status` ('Files bigger than memory').
- **Parquet:** a file format for analysis that stores a table column by column, so a reader can fetch only the columns it needs ('File formats').
- **The rides:** `data/raw/taxi/yellow_tripdata_2019-01.parquet`, the 7,696,617 yellow taxi trips of New York in January 2019, and `data/raw/taxi/taxi_zone_lookup.csv`, the names of the 265 taxi zones. 'Files bigger than memory' downloaded them and confirmed their source and terms of use.

> **From Maya, head of data:** Three analysts answer the same question about rides, "how many rides start in each zone at each hour?", in three different tools, and on Monday their numbers did not match. One of the scripts also takes minutes and fills the memory of a laptop. Before the nightly pipeline starts producing this report, I want it done in pandas, Polars and DuckDB, the same answer from all three to the last ride and the last cent, and what each one costs in time and memory. And I want the team to understand what a join costs: last month a script joined two lists in a loop and ran all night.

## How to use this page

Everything for this iteration is on this one page. Work from top to bottom, and do not look at the answers before you have answered.

| Step | What you do | Time |
|---|---|---|
| [Quiz before](#quiz-before) | Answer 10 questions about earlier iterations, then check them | 5 min |
| [Theory](#theory) | Read the ideas behind this iteration | 5 min |
| [Practice](#practice) | Run the same report in three tools, speed up a slow pandas script, join two tables by hand | 10 min |
| [Quiz after](#quiz-after) | Answer 10 questions about what you did, then check them | 5 min |
| [Interview questions](#interview-questions) | Answer two out loud, then compare with the model answers | 5 min |
| [Finish](#finish) | Write down your scores and what you measured, and save your work | 2 min |
| [Answers](#answers) | All the answers, at the end of the page | |

## Quiz before

All 10 questions come back to what earlier iterations taught. Five are about the pages right before this one: memory and streaming on the same month of rides ('Files bigger than memory') and Parquet files ('File formats'). Five come from further back, from pages whose ideas this lab uses again: joins ('Joins and their traps'), timing ('How fast is your code?'), hash maps ('Drill: two numbers that add up') and pandas' group-by ('Look before you model'). Each one is marked *review* with the iteration it comes from. Write your answer on the **Your answer** line under each question, or run `uv run python scripts/quiz.py 089` to answer by clicking. Answer all 10 first, and only then check them in [Answers: quiz before](#answers-quiz-before) at the end of this page.

A few words used below: a **DataFrame** is pandas' table in memory; a **process** is one running program; **RAM** is the computer's fast working memory.

**1.** *(review: 'Files bigger than memory')* To know whether the whole rides job fits into 256 MB, that page read the line `VmHWM` of `/proc/self/status` (the most memory the process has held in RAM), and not `tracemalloc` (Python's tool that counts the memory of Python objects). Why?

- A. tracemalloc works only on Windows
- B. VmHWM is more precise for small lists
- C. tracemalloc also counts the files on the disk, which do not take RAM
- D. tracemalloc counts only the Python objects made while it runs; it misses Python itself, the libraries, and the memory that libraries such as pyarrow take outside Python's objects

**Your answer:**

**2.** *(review: 'Files bigger than memory')* What does `pd.read_csv(path, chunksize=100_000)` give back?

- A. An iterator of DataFrames of up to 100,000 rows each: you handle one chunk, add its results to running totals and forget it, so memory holds one chunk, not the whole file
- B. One DataFrame with all the rows, read 100,000 at a time to go faster
- C. The first 100,000 rows of the file, and nothing else
- D. A list that holds all the chunks at once

**Your answer:**

**3.** *(review: 'Files bigger than memory')* With the same rules, the csv module (one row at a time) took 32.67 s and 19 MB for the month, and pandas `read_csv` in chunks of 100,000 rows took 3.58 s and 156 MB. Where does the ninefold speed of pandas come from?

- A. pandas skips the broken rows without checking them
- B. pandas works on a whole chunk at once in fast compiled library code, while the csv module runs Python code for every value of every row
- C. pandas reads the Parquet file instead of the CSV file
- D. The csv module reads the file twice

**Your answer:**

**4.** *(review: 'File formats')* The downloaded January file keeps all 7,696,617 rides in **one** row group (a block of rows stored column by column inside a Parquet file). What does that mean for several readers that want to share the work?

- A. The file cannot be read by pyarrow
- B. Each reader takes one column, so 19 readers can share it
- C. The file must be compressed with gzip
- D. It is one piece only: row groups are the pieces that workers share, so one reader does the reading; the writer of a file decides how splittable it is

**Your answer:**

**5.** *(review: 'File formats')* Written with `use_dictionary=False`, the Parquet file of a million rides grew from 23.6 MB to 133.1 MB. Why?

- A. Without a dictionary, Parquet uses no compression codec
- B. The dictionary is where Parquet keeps the schema
- C. Dictionary encoding stores each different value of a column once and a short code per row; the million fares have only 3,003 different values, so a 12-bit code replaced each 8-byte number
- D. Without a dictionary, Parquet writes the numbers as text

**Your answer:**

**6.** *(review: 'Joins and their traps')* Two systems should hold the same orders. Which join lists exactly the orders on which they differ?

- A. A FULL JOIN on the order id: the rows with NULL on one side are the orders that only one system has
- B. An INNER JOIN on the order id
- C. A CROSS JOIN (every row with every row)
- D. A LEFT JOIN, from either side: it gives the same rows

**Your answer:**

**7.** *(review: 'Joins and their traps')* The payments per order were joined with the item prices per order (an INNER JOIN, `order_id` unique on both sides, so no row repeated). The payments now added up to 15,846,280.17, not 16,008,872.12. Where did 162,591.95 reais go?

- A. Rounding errors of decimal numbers
- B. `sum(DISTINCT ...)` threw away payments of the same amount
- C. Fan-out: a payment stood on several rows
- D. The inner join dropped the orders that are only on one side: 775 orders have payments but no items; an inner join changes totals in both directions, fan-out adds and missing partners subtract

**Your answer:**

**8.** *(review: 'How fast is your code?')* One call of a function takes about 300 ns (billionths of a second). How do you time it so that the number means something?

- A. Time it once with `time.time()`
- B. Put many calls (say a million) into one timing and divide, because reading the clock costs time too (45 ns on our server); `timeit`'s autorange raises the number of calls until one timing lasts 0.2 s
- C. Time it 31 times one by one and give the mean
- D. It cannot be timed: it is too fast

**Your answer:**

**9.** *(review: 'Drill: two numbers that add up')* In the one-pass two sum (a dictionary `seen` of the numbers met so far, number → position), someone writes `if seen.get(partner):` instead of `if partner in seen:`. Which input breaks it?

- A. An empty list
- B. A list of negative numbers only
- C. A pair whose partner sits at position 0: `seen.get(partner)` gives 0, and 0 counts as false, so the pair is missed
- D. A very long list

**Your answer:**

**10.** *(review: 'Look before you model')* `orders.groupby(day)["late"].mean()`, where `late` is 1 for a late order and 0 for one on time, and `day` is the day of the week of each order. What does it give?

- A. The mean of the days of the week
- B. One number per day of the week: the share of late orders among that day's orders; in SQL, `GROUP BY day` with `avg(late)`
- C. The orders sorted by day
- D. One number for the whole table

**Your answer:**

**Done?** Check yourself in [Answers: quiz before](#answers-quiz-before), then come back and read the theory.

## Theory

Three tools that solve the same problem in different ways, how to compare them fairly, why a loop over rows is slow, how column types change memory, and what a join does inside. Every new word is explained the first time it appears.

### 1. Three tools for tables

A **DataFrame** is a table in a program's memory: named columns, each holding values of one type, one row per record. Think of one sheet of a spreadsheet that a program can compute with. Three tools are popular for such tables in Python:

- **pandas** (since 2008) is the oldest and the most used. Each line of pandas code runs at once and gives a finished table: it is **eager**. Most of its work runs on **one core** (one of the processor's parts that each run one piece of work at a time; our server has 80). Since pandas 3 (we have 3.1), a new table made from an old one never changes the old one (**copy-on-write**, 'Python traps that interviewers love' shows the traps), and text columns have their own type, `str`, instead of general Python objects (part 7).
- **Polars** (since 2020) is written in Rust, a fast compiled language, and keeps each column as a packed **Arrow** array (the in-memory column format of 'Files bigger than memory'). It describes work as **expressions** on whole columns, such as `pl.col("fare_amount") > 0`, and spreads them over **threads** (parts of one program that run at the same time, on several cores). It can be eager (a `DataFrame`) or **lazy** (a `LazyFrame`): the lines only describe the work, and nothing runs until you call `collect()`, so Polars can plan the whole job first (part 5). We have Polars 2.2.
- **DuckDB** (since 2019) is a database that runs inside your Python program: no server to start, no password, nothing to install besides the library. You ask it in SQL (the language of databases, as in 'SELECT and the order of execution'), and it reads Parquet and CSV files, and pandas and Polars DataFrames, directly. Why a database built for such questions is fast is the subject of 'Row store or column store?'. We have DuckDB 2.0.

Polars and DuckDB were added to the project's list of libraries, `pyproject.toml`, for this phase, together with pyarrow (the Python library of Arrow, which also reads Parquet) and fastavro; `uv sync` installs them.

An everyday picture: pandas is a skilled cook who does one step at a time, by hand, exactly as told. Polars in lazy mode is a head chef who reads the whole recipe first, then hands the steps to a team. DuckDB is a restaurant you phone: you say what you want (SQL), and it decides how to cook it.

### 2. One report, written three times

Maya's report, the task of this lab, has six steps:

1. **Read** the month of rides, only the 4 columns the report needs: pickup time, pickup zone (`PULocationID`), distance and fare.
2. **Filter** the dirty rows: a pickup outside January 2019, a fare of zero or less, a distance of zero or less. (The rides job of 'Files bigger than memory' keeps the 53,627 trips of zero miles, because they can be real; a report of ordinary rides leaves them out, and says so.)
3. **Group by** pickup zone and hour of the day: put the rides of each (zone, hour) pair together and compute, for each group, the number of rides and the sum of the fares. A **group-by** is SQL's `GROUP BY`: one row per group.
4. **Join** the zone names from the zone list. In pandas this is called a **merge**.
5. **Pivot**: one row per **borough** (the five parts of New York, plus "EWR", Newark airport, and "Unknown" and "N/A"), one column per hour, rides in the cells. A **pivot** turns the values of one column (the hours) into column names, like a spreadsheet's pivot table.
6. **Top ten**: the ten (zone, hour) pairs with the most rides.

Here are steps 2 to 4 in each tool, shortened from [`same_task.py`](../../labs/089-pandas-polars-and-duckdb/same_task.py). **pandas:**

```python
rides = pd.read_parquet(RIDES, columns=COLUMNS)  # 4 of 19 columns, into memory
pickup = rides["tpep_pickup_datetime"]
clean = (  # a mask: one True or False per row, computed from whole columns at once
    (pickup >= pd.Timestamp("2019-01-01"))
    & (pickup < pd.Timestamp("2019-02-01"))
    & (rides["fare_amount"] > 0)
    & (rides["trip_distance"] > 0)
)
rides = rides.loc[clean, ["PULocationID"]].assign(
    hour=pickup[clean].dt.hour,
    fare_cents=(rides.loc[clean, "fare_amount"] * 100).round().astype("int64"),
)
by_zone_hour = rides.groupby(["PULocationID", "hour"], as_index=False).agg(
    rides=("fare_cents", "size"), fare_cents=("fare_cents", "sum")
)
by_zone_hour = by_zone_hour.merge(zones, how="left", left_on="PULocationID", right_on="LocationID")
```

**Polars, lazy:** the same steps as expressions, on `scan_parquet` (which reads nothing yet):

```python
pickup = pl.col("tpep_pickup_datetime")
by_zone_hour = (
    pl.scan_parquet(RIDES)
    .filter(
        (pickup >= pl.datetime(2019, 1, 1))
        & (pickup < pl.datetime(2019, 2, 1))
        & (pl.col("fare_amount") > 0)
        & (pl.col("trip_distance") > 0)
    )
    .with_columns(
        hour=pickup.dt.hour(),
        fare_cents=(pl.col("fare_amount") * 100).round().cast(pl.Int64),
    )
    .group_by("PULocationID", "hour")
    .agg(rides=pl.len(), fare_cents=pl.col("fare_cents").sum())
    .join(pl.scan_csv(ZONES), left_on="PULocationID", right_on="LocationID", how="left")
    .collect()  # only now does anything run
)
```

The eager version is the same code on `pl.read_parquet(RIDES, columns=COLUMNS)`, without `collect()`.

**DuckDB:** SQL, with the file's name where a table's name would be:

```sql
WITH clean AS (
    SELECT PULocationID, hour(tpep_pickup_datetime) AS hour,
           CAST(round(fare_amount * 100) AS BIGINT) AS fare_cents
    FROM read_parquet('data/raw/taxi/yellow_tripdata_2019-01.parquet')
    WHERE tpep_pickup_datetime >= TIMESTAMP '2019-01-01'
      AND tpep_pickup_datetime <  TIMESTAMP '2019-02-01'
      AND fare_amount > 0 AND trip_distance > 0
)
SELECT c.PULocationID, c.hour, count(*) AS rides, sum(c.fare_cents) AS fare_cents,
       z.Borough, z.Zone
FROM clean c
LEFT JOIN read_csv('data/raw/taxi/taxi_zone_lookup.csv') z ON z.LocationID = c.PULocationID
GROUP BY c.PULocationID, c.hour, z.Borough, z.Zone
```

The pivot and the top ten, side by side:

| Step | pandas | Polars | DuckDB |
|---|---|---|---|
| Pivot | `df.pivot_table(index="Borough", columns="hour", values="rides", aggfunc="sum", fill_value=0)` | `df.pivot(on="hour", index="Borough", values="rides", aggregate_function="sum").fill_null(0)` (eager only) | `PIVOT by_zone_hour ON hour USING sum(rides) GROUP BY Borough` |
| Top ten | `df.sort_values(["rides", "PULocationID", "hour"], ascending=[False, True, True]).head(10)` | `df.sort(["rides", "PULocationID", "hour"], descending=[True, False, False]).head(10)` | `ORDER BY rides DESC, PULocationID, hour LIMIT 10` |

Three things to notice. The ideas are the same in all three (filter, group, join, pivot, sort); only the words change. The top ten sorts by the zone and the hour after the rides, so that two pairs with the same number of rides come out in the same order in every tool (a **tie-break**). And a missing cell of the pivot (a borough with no ride at some hour) is 0 in pandas because of `fill_value=0`, null in Polars until `fill_null(0)`, and NULL in DuckDB: the script turns all of them into 0 before comparing.

DuckDB can also run the same SQL **on a pandas DataFrame**: `con.register("rides", rides)` gives the DataFrame a table name inside DuckDB, and DuckDB reads pandas' columns where they lie in memory. (Without `register`, `duckdb.sql("SELECT ... FROM rides")` also finds a Python variable called `rides` in the function that runs the query.)

### 3. Same answer? Prove it, to the cent

Three tools that disagree are worse than one: nobody knows which to believe. That is what happened to Maya's analysts. Two habits make the comparison strict:

- **Sum whole cents, not dollars.** 0.1 + 0.2 is not exactly 0.3 in a computer ('Drill: two numbers that add up'), and adding 7.6 million fares in a different order (each tool adds in its own order, on its own threads) can change the last digits of the sum. So each tool turns every fare into whole cents first (`round(fare × 100)`, 9.95 → 995) and adds whole numbers, which is exact in any order. Then "the same" means **exactly** the same, not "close enough".
- **Bring every answer into one plain form** (sorted lists of plain numbers and texts) and compare them with `==`. `canonical()` in the script does that; the parent process stops with an error if any run of any tool differs.

Our result: all 6 ways, 5 runs each, gave the same 5,661 (zone, hour) groups, the same 7,634,272 rides kept (62,345 of 7,696,617 dropped as dirty) and the same cents in every group, the same pivot and the same top ten. The busiest pair was zone 236, Upper East Side North, at 15:00 (3 in the afternoon), with 27,203 rides in the month.

**But the first version did not agree.** pandas gave a pivot of 7 boroughs, Polars and DuckDB 8. The zone list has these two lines:

```
264,"Unknown","N/A","N/A"
265,"N/A","Outside of NYC","N/A"
```

`pd.read_csv` treats a list of texts as "no value" unless told otherwise: the empty text, `NA`, `N/A`, `NULL`, `NaN` and others (pandas' documentation lists them under `na_values`). So the borough `N/A` of zone 265 became **NaN** (not a number: pandas' mark for a missing value). Then `groupby` and `pivot_table` dropped the rows whose key is missing, as they do by default (`dropna=True`), and the **2,104 rides** from outside New York vanished from the pivot without a warning. Polars' and DuckDB's CSV readers keep `N/A` as text. The fix: `pd.read_csv(ZONES, keep_default_na=False, na_values=[""])`: only an empty field means "missing". The script shows this trap at the end of every run.

Two lessons. First, a difference between tools is a gift: it points at a hidden assumption. Second, the zone **name** is a bad key in general: two names are shared by several zone ids (`Corona` is zones 56 and 57; `Governor's Island/Ellis Island/Liberty Island` is zones 103, 104 and 105), so grouping by the name would merge zones. Group by the id, and join the name at the end, as the report does.

### 4. Time, memory and threads

**How we measured, and why that way.** Each way ran in a **fresh process** (a new Python), five times. Peak memory only grows during the life of a process, so two tools measured in one process would mix up their peaks. Inside, the script reads:

- **time:** `time.perf_counter()` around steps 1 to 6, after the imports (we time the work, not the start of Python);
- **peak memory:** `VmHWM` from `/proc/self/status` (MB here means 1,048,576 bytes, as Linux counts); **baseline** is the memory after the imports, before reading any data;
- **CPU time:** the time the cores of the processor (the CPU) spent working for the process, all threads added up (`resource.getrusage`: user time + system time). **CPU time ÷ wall time** (wall time is the time on a clock on the wall) is how many cores were busy on average. A program that keeps 4 cores busy for 1 second uses 4 CPU-seconds.

Other programs shared the 80 cores while we measured, so the times move a little from run to run (the script prints every run). **Compare ratios, not seconds**: "DuckDB was 1.7 times faster than pandas" holds on another computer far better than "0.83 s" does.

The result, with each tool's default number of threads (`uv run python labs/089-pandas-polars-and-duckdb/same_task.py`, median of 5 fresh processes each):

| Way | Time (s) | Faster than pandas | CPU time (s) | Cores busy | Baseline (MB) | Peak (MB) |
|---|---|---|---|---|---|---|
| pandas | 1.39 | 1.0× | 1.76 | 1.3 | 97 | 1,212 |
| Polars, eager | 0.60 | 2.3× | 13.94 | 23.1 | 82 | 1,243 |
| Polars, lazy | 0.65 | 2.1× | 6.59 | 10.1 | 82 | 645 |
| DuckDB on the Parquet file | 0.83 | 1.7× | 1.09 | 1.3 | 111 | 244 |
| DuckDB on a pandas DataFrame | 0.49 | 2.8× | 2.32 | 4.7 | 111 | 833 |
| DuckDB on a copy with 63 row groups | 0.21 | 6.8× | 2.88 | 14.0 | 111 | 348 |

What it says:

- **pandas** is the slowest and keeps the 4 columns of 7.7 million rides in memory, plus the copies made by the filter and the new columns: 1,212 MB. It used 1.3 cores: pyarrow reads the file with several threads, the rest is one core.
- **Polars** was 2.3 times faster than pandas, but kept **23 cores** busy to get there: 13.94 CPU-seconds against pandas' 1.76. On a laptop that is the whole machine; on a shared server, it is other people's cores. Speed bought with parallel work is real, but it is not free.
- **Lazy Polars needed half the memory of eager Polars** (645 MB against 1,243 MB), for the same answer in about the same time: it read only the rows that pass the filter, and worked through the file in pieces (part 5).
- **DuckDB on the Parquet file** needed the least memory by far, **244 MB**, five times less than pandas: it never holds the month, it streams the 4 columns through the query. But it kept only 1.3 cores busy. Why? DuckDB's documentation: it "can only parallelize over row groups – so if a Parquet file has a single giant row group it can only be processed by a single thread". Our downloaded file has one **row group** (a block of rows stored column by column inside a Parquet file, 'File formats') for all 7.7 million rides. We wrote the 4 columns again, with the same compression method (gzip, the **codec** of the original), in row groups of 122,880 rows (DuckDB's own size), into `data/labs/089-pandas-polars-and-duckdb/rides_groups.parquet`: 63 row groups. On that copy, DuckDB kept 14.0 cores busy and finished in **0.21 s**, 4.0 times faster than on the original and 6.8 times faster than pandas, still with 348 MB. With one thread each (the next table), the copy was only 1.2 times faster than the original (0.66 against 0.81 s): the gain comes from the threads that the row groups let DuckDB use. The writer of a file decides how fast it can be read.
- **DuckDB on a pandas DataFrame** was fast too, but the memory is pandas' (833 MB): someone must read the whole table into memory first.

**With one thread each** (`... same_task.py --threads 1`: `POLARS_MAX_THREADS=1`, DuckDB's `SET threads = 1`, pyarrow's `set_cpu_count(1)`), the comparison is about the tools' code, not about how many cores they grab:

| Way | Time (s) | Faster than pandas | Cores busy | Peak (MB) |
|---|---|---|---|---|
| pandas | 1.66 | 1.0× | 1.0 | 1,210 |
| Polars, eager | 1.25 | 1.3× | 3.8 | 884 |
| Polars, lazy | 0.83 | 2.0× | 5.1 | 486 |
| DuckDB on the Parquet file | 0.81 | 2.0× | 1.7 | 226 |
| DuckDB on a pandas DataFrame | 0.97 | 1.7× | 1.5 | 739 |
| DuckDB on a copy with 63 row groups | 0.66 | 2.5× | 1.3 | 218 |

On one thread, DuckDB on Parquet beats pandas 2.0 times with a fifth of the memory, and Polars' lead shrinks to 1.3 times (eager) and 2.0 times (lazy). The settings cap each tool's main pool of threads, but not every helper thread: Polars still kept 3.8 to 5.1 cores busy on average. Say so when you quote such a number.

### 5. Eager and lazy

**Eager** code runs each line at once. **Lazy** code first builds a **query plan** (the list of steps the library will run, in the order it chooses) and runs it at `collect()`. Because a lazy library sees the whole job before it starts, it can change the order of the work without changing the answer. Polars shows its plan with `.explain()`; for our report (shortened):

```
LEFT JOIN:
LEFT PLAN ON: [col("PULocationID")]
  AGGREGATE ... BY [col("PULocationID"), col("hour")]
       WITH_COLUMNS: [col("tpep_pickup_datetime").dt.hour().alias("hour"), ...]
          Parquet SCAN [.../yellow_tripdata_2019-01.parquet]
          PROJECT 4/19 COLUMNS
          SELECTION: ((col("fare_amount") > 0.0) & ... & (col("trip_distance") > 0.0)
RIGHT PLAN ON: [col("LocationID")]
  Csv SCAN [.../taxi_zone_lookup.csv]
  PROJECT 3/4 COLUMNS
```

Read it from the bottom up, as the data flows. Two things happened that we never wrote:

- **Projection pushdown:** `PROJECT 4/19 COLUMNS`. We never said "read only 4 columns" in the lazy version; Polars saw which columns the later steps use and read only those, from the zone list too (3 of 4).
- **Predicate pushdown:** the filter (a **predicate** is a condition that is true or false for each row) moved down into the scan, `SELECTION`, so rows that fail it are dropped while the file is read, before they take memory. 'Inside a Parquet file' shows how a Parquet reader can even skip whole blocks this way.

In Polars 2, `collect()` uses the **streaming engine** by default: it works through the data in batches instead of all at once, which is why lazy Polars stayed at 645 MB. DuckDB is lazy in the same sense, always: SQL says *what* you want, and the database plans *how*. pandas is always eager: each line makes a full new table, and the filter runs only after all 7.7 million rows are in memory.

### 6. A slow pandas script, made fast: drop the loop over rows

The analyst's slow script looked like this: a Python function with the rule for one ride, called for every row.

```python
def ride_cents(pickup, distance, fare):
    if START <= pickup < END and fare > 0 and distance > 0:
        return round(fare * 100)
    return 0


for _, row in df.iterrows():  # a loop over the rows
    cents += ride_cents(row["tpep_pickup_datetime"], row["trip_distance"], row["fare_amount"])
```

A **vectorized operation** is one call that does the work for a whole column inside compiled code (code turned into the processor's own instructions before it runs, here pandas' and NumPy's), instead of Python running once per row. The same rule, vectorized:

```python
clean = (pickup >= START) & (pickup < END) & (df["fare_amount"] > 0) & (df["trip_distance"] > 0)
cents = (df.loc[clean, "fare_amount"] * 100).round().astype("int64").sum()
```

We timed five ways on the first 100,000 rides, all with the same answer (98,542 clean rides, 132,857,404 cents; `uv run python labs/089-pandas-polars-and-duckdb/slow_pandas.py --part loops`, median of 5 runs after a warm-up):

| Way | 100,000 rides | Slower than vectorized | The month (7.7 M rides), estimated |
|---|---|---|---|
| `iterrows()` | 4,774 ms | 2,209× | 367 s |
| `apply(..., axis=1)` | 879 ms | 407× | 68 s |
| `itertuples()` | 169 ms | 78× | 13 s |
| plain lists and `zip` | 139 ms | 64× | 11 s |
| vectorized | 2.2 ms | 1× | 0.2 s (measured: 0.26 s) |

The estimate for the month multiplies the time per row by 7,696,617 rows; only the vectorized line was run on the whole month.

Why the loops are so slow:

- **`iterrows()`** builds a whole pandas **Series** (one row as a little table, with its own index and type) for every row: 100,000 new objects, each costing far more than the rule itself. It is also a trap for types: a row mixes a time and numbers, so the Series holds them as general Python objects.
- **`apply(func, axis=1)`** (`axis=1` means "pass each row", `axis=0` would pass each column) looks vectorized, but it is a loop in disguise: it calls the Python function once per row, with a Series each time.
- **`itertuples()`** and **plain lists** hand out light tuples or plain Python values, so they are about 30 times faster than `iterrows()`, and still 64 to 78 times slower than one vectorized line: Python itself runs the rule 100,000 times, checking the type of every value, finding how to compare it, making a new number for every result. That is the **interpreter's bookkeeping** that 'Broadcasting: math without loops' measured.

The rule of thumb: **in pandas, a `for` loop over rows is almost always the wrong tool.** Write the rule with column operations: comparisons and `&` / `|` for conditions, `np.where(condition, a, b)` for "if ... else", `.map(dictionary)` to look up a value per row, `groupby` instead of a loop over groups, `merge` instead of a loop that looks up another table. When a rule really cannot be vectorized, use `itertuples()` or lists, never `iterrows()`, or move the job to Polars or DuckDB.

### 7. Column types: the same table in less memory

The **dtype** of a column is the type of its values, and it decides how many bytes each value takes. `df.memory_usage(deep=True)` measures each column; `deep=True` also counts the text inside text columns, not only the 8-byte **pointers** (addresses in memory) to it. We read the whole month (18 columns, without the empty `airport_fee`), measured, changed each column to a smaller type, and measured again (`... slow_pandas.py --part types`):

| Column | Type before | MB | Type after | MB | Why that type |
|---|---|---|---|---|---|
| VendorID | int64 | 58.7 | int8 | 7.3 | values 1, 2, 4, 5: one byte holds −128 to 127 |
| payment_type | int64 | 58.7 | int8 | 7.3 | values 0 to 4 |
| PULocationID, DOLocationID | int64 | 58.7 each | int16 | 14.7 each | values 1 to 265; int8 stops at 127, int16 at 32,767 |
| passenger_count, RatecodeID | float64 | 58.7 each | Int8 | 14.7 each | whole numbers with 28,672 missing values: float64 only because NaN is a float |
| store_and_fwd_flag | str | 67.0 | category | 7.3 | two different texts, `N` and `Y`, in 7.7 million rows |
| trip_distance | float64 | 58.7 | float32 | 29.4 | miles need about 7 digits, not 16 |
| the two times | datetime64[us] | 58.7 each | the same | 58.7 each | already 8 bytes per value |
| the 8 money columns | float64 | 58.7 each | float64 | 58.7 each | see below |
| **all 18 columns** | | **1,065.2** | | **697.3** | 1.5 times smaller |

The types used:

- **int8, int16, int32, int64:** whole numbers in 1, 2, 4 or 8 bytes. pandas' default is int64; most columns need far less. Check the smallest and the largest value first: a value that does not fit is an error (`astype` raises it) or, in some tools, a silent wrap-around.
- **Int8** (with a capital I): pandas' **nullable** integer, a whole number that can also be missing. It keeps 1 byte for the value and 1 byte that says "missing or not". The plain int8 cannot hold a missing value, so a column with gaps comes out of Parquet as float64, which takes 8 bytes and hides that these were counts.
- **category:** a small table of the distinct values, stored once, plus a short whole-number **code** per row that points into it. It is the dictionary encoding of 'File formats', inside pandas. For `N` and `Y`: 7.3 MB instead of 67.0 MB.
- **float32:** a decimal number in 4 bytes, with about 7 significant digits instead of about 16.

**Money in float32: no.** float32 rounds each value to the nearest number it can hold. 9.95 becomes 9.949999809265137; the biggest total of the month, 623,261.66, became 623,261.6875. The month's sum of `total_amount` moved by 3 cents (121,688,527.92 against 121,688,527.95). Small, but a revenue report must be exact. The right small type for money is **whole cents in an integer**: as int32 (4 bytes, room for up to about 21 million dollars per value), the 8 money columns brought the whole table to **469.8 MB, 2.3 times smaller than at the start**, and the month's sum in cents was exact. (`congestion_surcharge` is empty in 4,884,887 rides, so it needs the nullable `Int32`.)

**Text: three ways in pandas.** We gave every ride its zone name, 7.7 million short texts, 261 of them different:

| Type | Memory | Group-by on it (mean fare per zone, median of 5) |
|---|---|---|
| object (one Python text object per row; the default before pandas 3) | 478.1 MB | 599 ms |
| str (pandas 3's default: the texts packed one after another, Arrow style) | 178.0 MB | 258 ms |
| category (261 names once, a 2-byte code per row) | 14.7 MB | 136 ms |
| for comparison: the zone id as int64 / int16 | 58.7 / 14.7 MB | 124 / 121 ms |

pandas 3's `str` type already took memory down 2.7 times from `object`; `category` 32 times, and a group-by on it was 4.4 times faster than on `object`, as fast as on the whole-number id. **Choose category** for a text column with few different values (zones, statuses, countries); keep `str` for texts that are mostly different (comments, names of people).

Where to set the types: when reading (`pd.read_csv(..., dtype={"VendorID": "int8"})`, or Parquet files that already store small types), so that the big version never exists in memory. Converting after reading saves memory for the rest of the job, but the peak while reading stays.

### 8. A join by hand: nested loop and hash join

What does `merge` do inside? Write it yourself, on two **lists of dictionaries** (one dictionary per row), with the shop's CSV files read by Python's `csv` module ([`join_by_hand.py`](../../labs/089-pandas-polars-and-duckdb/join_by_hand.py)).

**The nested-loop join:** for every left row, look at every right row.

```python
def nested_loop_join(left, right, key, how="inner"):
    right_columns = [c for c in right[0] if c != key] if right else []
    out = []
    for lrow in left:
        matched = False
        for rrow in right:  # m steps for EVERY left row
            if lrow[key] not in (None, "") and lrow[key] == rrow[key]:
                out.append({**lrow, **rrow})  # the two rows as one dictionary
                matched = True
        if how == "left" and not matched:
            out.append({**lrow, **dict.fromkeys(right_columns)})  # partner columns = None
    return out
```

With n left rows and m right rows it makes **n × m** comparisons: time **O(n·m)**, read "order n times m". For 8,000 orders and their 8,000 customers that is 64 million comparisons. No extra memory besides the answer. (`{**a, **b}` makes one new dictionary with the keys of both; `dict.fromkeys(columns)` makes a dictionary with every column set to None.)

**The hash join:** two steps.

1. **Build:** put one table into a dictionary, from each key to the **list** of rows with that key. A list, because a key may repeat: an order with three items has three rows with the same `order_id`, and every one of them must meet its partners.
2. **Probe:** walk through the other table once, and look up each row's key in the dictionary: one lookup, O(1) on average.

```python
def build(rows, key):
    table = defaultdict(list)  # a missing key starts as an empty list
    for row in rows:
        if row[key] not in (None, ""):  # a missing key never matches, as NULL in SQL
            table[row[key]].append(row)
    return table


def hash_join(left, right, key, how="inner"):
    table = build(right, key)  # the build side
    right_columns = [c for c in right[0] if c != key] if right else []
    out = []
    for lrow in left:  # the probe side: one lookup per row
        partners = table.get(lrow[key], [])
        for rrow in partners:
            out.append({**lrow, **rrow})
        if how == "left" and not partners:
            out.append({**lrow, **dict.fromkeys(right_columns)})
    return out
```

Time **O(n + m)** on average: m steps to build, n lookups to probe, plus the size of the answer; extra memory **O(m)** for the dictionary of the build side. (The dictionary holds references to the rows, not copies: for 99,441 customers, 12.0 MB, measured with `tracemalloc`.) Worst case O(n·m), when every key hashes to the same slot ('How fast is your code?'), or when every row has the same key and the answer itself has n × m rows.

Which side to build on? For an **inner join**, the **smaller** table, so that the dictionary is as small as possible: our full version checks the sizes and swaps. For a **left join**, build on the right table: every left row must come out, matched or not, and the probe loop is where we see each left row once. (A database can also build on the left side and mark each built row as "matched" while probing, then output the unmatched ones at the end.)

**The semantics, checked against pandas.** The same rows as `merge`, on three kinds of key:

| Tables (key) | Kind | Inner join | Left join | Same as pandas |
|---|---|---|---|---|
| orders × customers (`customer_id`) | one to one | 99,441 | 99,441 | yes |
| orders × items (`order_id`) | one to many; 775 orders have no item | 112,650 | 113,425 | yes |
| items × payments (`order_id`) | many to many | 117,601 | 117,604 | yes |

These are the counts of 'Joins and their traps', now from 40 lines of Python: the 775 orders without items appear only in the left join, and the many-to-many join **fans out**: a row that meets several partners appears once for each of them (an order with 2 items and 2 payments gives 4 rows). The 3 extra rows of the last left join are the 3 items of the one order that has no payment.

**A missing key.** In SQL, NULL never equals anything, so a row with a missing key never finds a partner; our join does the same. pandas does not: its documentation says "If both key columns contain rows where the key is a null value, those rows will be matched against each other. This is different from usual SQL join behaviour". Two made-up rows on each side, one key missing on each:

```
our hash join : [{'k': 'x', 'a': 1, 'b': 20}]
pandas merge  : [{'k': 'x', 'a': 1, 'b': 20}, {'k': nan, 'a': 2, 'b': 10}]
```

Drop or fill missing keys on purpose before a `merge`.

**How the time grows.** n orders joined with their n customers, shuffled, left join (median of 5 runs; 3 for the nested loop at 8,000):

| Orders n | Comparisons n × n | Nested loop | × per doubling | Hash join | × per doubling | Nested ÷ hash |
|---|---|---|---|---|---|---|
| 1,000 | 1,000,000 | 133 ms | | 0.8 ms | | 164× |
| 2,000 | 4,000,000 | 560 ms | 4.2× | 1.7 ms | 2.1× | 329× |
| 4,000 | 16,000,000 | 2,198 ms | 3.9× | 3.5 ms | 2.0× | 632× |
| 8,000 | 64,000,000 | 8,957 ms | 4.1× | 7.3 ms | 2.1× | 1,224× |
| 16,000 | 256,000,000 | | | 15.1 ms | 2.1× | |
| 32,000 | 1,024,000,000 | | | 72.8 ms | 4.8× | |
| 64,000 | 4,096,000,000 | | | 144.1 ms | 2.0× | |
| 99,441 | 9,888,512,481 | | | 252.8 ms | | |

The nested loop grows **4 times per doubling**: twice the orders, four times the comparisons, O(n²). The hash join grows about **2 times per doubling**: O(n). The gap itself grows with n: 164 times at 1,000 orders, 1,224 times at 8,000. Extrapolated with the formula of 'How fast is your code?', t₂ = t₁ × (n₂ ÷ n₁)² (read: the new time is the old time times the square of how many times bigger the input is), the nested loop on all 99,441 orders would take 8.957 s × (99,441 ÷ 8,000)² = 8.957 s × 12.43² ≈ 8.957 s × 154.5 ≈ 1,384 s, about 23 minutes, against 0.25 s for the hash join. That is the script that "ran all night", with bigger tables. The hash join is not perfectly linear either: from 1,000 to 99,441 orders (99 times more) it got about 300 times slower, with a jump between 16,000 and 32,000 that came back in every run. We switched off the **garbage collector** (the part of Python that now and then pauses to free unused objects) to check: no change. So it is most likely the **caches** (the processor's small fast memories, 'How fast is your code?'): the dictionary and the rows it points to stop fitting, and the shuffled probes wait for main memory.

**GROUP BY without pandas** is the same idea as the build step: one pass, and a dictionary from each key to a running total.

```python
def group_by(rows, key, value):
    totals = {}  # key -> [number of rows, sum of the value in cents]
    for row in rows:
        cents = round(float(row[value]) * 100)
        if row[key] in totals:
            totals[row[key]][0] += 1
            totals[row[key]][1] += cents
        else:
            totals[row[key]] = [1, cents]
    return totals
```

On the 112,650 items: 98,666 orders, the biggest with 21 items, the same as pandas' `groupby("order_id").agg(["size", "sum"])`. O(n) time, O(u) memory for u different keys.

**What the real tools add.** Our hash join is the heart of what pandas, Polars and DuckDB do, without four things:

- **Sort-merge join:** sort both tables by the key, then walk through both with two pointers, as in the two-pointer two sum ('Drill: two numbers that add up'). O(n log n + m log m) for the sorts, then O(n + m), and little extra memory; the right choice when both sides are already sorted or too big for a dictionary, and for conditions such as `<` that a hash cannot look up. DuckDB and PostgreSQL pick between hash join, sort-merge and nested loop by themselves; DuckDB's plan for `orders JOIN customers` says `Hash Join`.
- **Parallel hash join:** cut both tables into parts by the hash of the key, so that equal keys always land in the same part, and let each thread build and probe its own part. That is how Polars and DuckDB keep many cores busy on a join.
- **Spilling to disk:** when the build side does not fit into the memory allowed, write parts of it to disk and join them one part at a time. DuckDB does this by itself (its documentation calls it "larger-than-memory workloads"); pandas cannot, and stops with an out-of-memory error.
- **Columns, not dictionaries:** the tools keep keys in packed arrays and hash them in compiled code, without a Python dictionary per row. Our `hash_join` on 99,441 orders took 252.8 ms; pandas' `merge` on the same two tables took 26.8 ms, 9 times less.

### 9. Which tool when

| Tool | Choose it when | Watch out for |
|---|---|---|
| **pandas** | the data fits comfortably in memory (up to a few million rows); you need its huge world of other libraries (scikit-learn, plotting); quick exploration | one core; every step makes a full copy; loops over rows; types (use category, small ints, `str`); `read_csv`'s missing-value texts; NaN keys match in `merge` |
| **Polars** | DataFrame code in Python that must be fast; lazy plans with pushdown; data larger than memory with its streaming engine | it takes all the cores by default; its API differs from pandas' (no index, expressions); some libraries still expect pandas (`.to_pandas()` converts) |
| **DuckDB** | questions that are naturally SQL; reading Parquet or CSV files directly, with very little memory; data larger than memory (it spills to disk); a report in a pipeline | parallel only over row groups: write Parquet with many row groups; results that must go back to Python come out as pandas or Polars (`.df()`, `.pl()`) |

For Maya and for the nightly pipeline: the reports read the lake's Parquet files with **DuckDB** (here 244 MB and 0.83 s on the downloaded file, 0.21 s on a file with proper row groups, against pandas' 1,212 MB and 1.39 s), and the pipeline writes its Parquet files with row groups of about 100,000 rows or more, never one giant one. 'Row store or column store?' moves the pipeline's heavy reports there and explains why such a database is fast. pandas stays for small tables and for the machine learning code that expects it; Polars is the choice for DataFrame code that must be fast.

### Key terms

| Term | Meaning |
|---|---|
| **DataFrame** | A table in a program's memory: named columns, each of one type, one row per record (pandas, Polars) |
| **pandas** | Python's oldest and most used DataFrame library: eager, mostly one core, copy-on-write since version 3 |
| **Polars** | A DataFrame library written in Rust on Arrow columns: expressions, many threads, eager or lazy |
| **DuckDB** | A database that runs inside your program and answers SQL on Parquet and CSV files and on DataFrames |
| **Eager / lazy** | Running each step at once / describing the steps first and running a planned whole at `collect()` |
| **Query plan** | The list of steps a lazy library or a database will run, in the order it chose; `.explain()` or `EXPLAIN` shows it |
| **Projection / predicate pushdown** | Moving "only these columns" / "only rows that pass this condition" down into the reading of the file |
| **Group-by** | Putting rows with the same key together and computing one result per group (SQL's `GROUP BY`) |
| **Merge** | pandas' word for a join |
| **Pivot** | Turning the values of one column into column names, with a computed value in each cell |
| **Tie-break** | An extra sort column that decides the order of rows with equal values, so every tool gives the same order |
| **Vectorized operation** | One call that does the work for a whole column in compiled code, instead of a Python loop per row |
| **iterrows / itertuples / apply(axis=1)** | pandas' loops over rows: a Series per row / a tuple per row / a function called per row; all slow |
| **dtype (column type)** | The type of a column's values, which decides the bytes per value: int8 to int64, float32, float64, category, str, object |
| **Nullable integer (Int8, Int32)** | pandas' whole-number type that can hold a missing value, with one extra byte per value |
| **category** | A dtype that stores the distinct values once and a short code per row |
| **memory_usage(deep=True)** | pandas' measure of the bytes of each column, including the text inside text columns |
| **CPU time / cores busy** | The time all cores spent working for a program / CPU time divided by wall time |
| **Nested-loop join** | A join that compares every left row with every right row: O(n·m) |
| **Hash join** | A join that builds a hash table of one side and probes it with the other: O(n + m) on average |
| **Build side / probe side** | The table put into the hash table / the table whose rows look up their partners in it |
| **Sort-merge join** | A join that sorts both sides by the key and walks through them together |
| **Spilling to disk** | Writing part of the work to disk when it does not fit into memory, and finishing it piece by piece |

### Common mistakes

- Comparing tools by one run, in one process, without saying how many cores each used. Use fresh processes, medians, and CPU time next to wall time.
- Calling a tool "faster" when it used 23 cores against 1. Say both numbers, or compare on one thread too.
- Trusting that two tools give the same answer. Compare them exactly (whole cents, sorted rows, `==`); a difference points at a hidden assumption.
- `pd.read_csv` on a file where `N/A`, `NA` or `null` are real values: they become NaN, and `groupby` drops them silently. Use `keep_default_na=False`.
- Grouping by a name instead of an id: two zones with the same name are merged.
- A `for` loop with `iterrows()` or `apply(axis=1)` over millions of rows. Vectorize; if you cannot, use `itertuples()` or lists.
- Thinking `apply` is vectorized: it calls a Python function once per row.
- Leaving every column as int64, float64 and text: check the ranges and use small ints, category, nullable Int types.
- Storing money as float32 (or float64, when exactness matters): use whole cents in an integer.
- Converting types after reading a huge file: the peak happened while reading. Set the types when reading.
- A Parquet file with one giant row group: DuckDB reads it with one thread.
- Joining in Python with two nested loops: O(n·m). Build a dictionary of one side.
- A hash join that maps each key to one row instead of a list of rows: repeated keys lose partners.
- Forgetting that pandas' `merge` matches missing keys with each other, unlike SQL.
- Pivoting without filling missing cells: pandas needs `fill_value=0`, Polars `fill_null(0)`, DuckDB `coalesce`.

### Read more

- pandas docs: [*Scaling to large datasets*](https://pandas.pydata.org/docs/user_guide/scale.html) (load less, smaller types, category, chunks), [*Categorical data*](https://pandas.pydata.org/docs/user_guide/categorical.html), [*Enhancing performance*](https://pandas.pydata.org/docs/user_guide/enhancingperf.html) (why loops are slow), [*read_csv*](https://pandas.pydata.org/docs/reference/api/pandas.read_csv.html) (`na_values`, `keep_default_na`) and [*DataFrame.merge*](https://pandas.pydata.org/docs/reference/api/pandas.DataFrame.merge.html) (the note on null keys).
- Polars user guide: [*Lazy API*](https://docs.pola.rs/user-guide/lazy/) (plans, `explain()`, pushdown) and [*Streaming*](https://docs.pola.rs/user-guide/concepts/streaming/).
- DuckDB docs: [*Python API*](https://duckdb.org/docs/stable/clients/python/overview), [*SQL on pandas*](https://duckdb.org/docs/stable/guides/python/sql_on_pandas), [*PIVOT statement*](https://duckdb.org/docs/stable/sql/statements/pivot), [*File formats*](https://duckdb.org/docs/2.0/guides/performance/file_formats.html) (row group sizes and parallelism) and [*Tuning workloads*](https://duckdb.org/docs/stable/guides/performance/how_to_tune_workloads) (threads, spilling to disk).
- Wikipedia, [*Hash join*](https://en.wikipedia.org/wiki/Hash_join): the build and probe phases, and the variants that spill to disk (grace hash join).
- The paper of this phase, Sergey Melnik and others, *Dremel: Interactive Analysis of Web-Scale Datasets* (VLDB 2010): the ideas behind the columnar files that Polars and DuckDB read so fast.

## Practice

Everything runs in one **terminal** (the text window where you type commands), in the project folder: `cd ~/orbit`. No graphics card, no database server and no internet are needed. The lab reads the rides (`data/raw/taxi/`; if they are missing, 'Files bigger than memory' shows how to download them) and the shop's CSV files in `data/raw/olist/`. It writes one trial file, `data/labs/089-pandas-polars-and-duckdb/rides_groups.parquet` (48 MB; `data/` is in `.gitignore`, so it never reaches git). The three scripts are in [`labs/089-pandas-polars-and-duckdb/`](../../labs/089-pandas-polars-and-duckdb/); the numbers of this page and the commands are in [`results.md`](../../labs/089-pandas-polars-and-duckdb/results.md) there.

### 1. The same report in three tools (3 min)

[`same_task.py`](../../labs/089-pandas-polars-and-duckdb/same_task.py) runs the report of theory part 2 six ways: pandas, Polars eager, Polars lazy, DuckDB on the Parquet file, DuckDB on a pandas DataFrame, and DuckDB on a copy with 63 row groups (written the first time). Each way runs in a fresh Python **process** (a new running program), so that its peak memory is its own. Start a quick run, one process per way (about 10 seconds; the first run also writes the copy with 63 row groups):

```bash
uv run python labs/089-pandas-polars-and-duckdb/same_task.py --runs 1
```

While it runs, open the script. The text at the top lists its steps and explains the words. Look at:

- `pandas_answers()`, `polars_steps()` with `polars_finish()`, and `DUCKDB_SQL`: the same six steps in three tools.
- `canonical()`: every answer becomes plain sorted lists, so `==` can compare them.
- `run_one()`: the clock and the memory around the work; `run_fresh()`: a new process for every run, with `POLARS_MAX_THREADS` and `LAB_THREADS` set when you ask for `--threads 1`.

It prints a table like theory part 4 (your seconds will differ; the ratios are what to compare), "same three answers from every way and every run: yes", and the `N/A` trap. Then look at the answer itself:

```bash
uv run python labs/089-pandas-polars-and-duckdb/same_task.py --show
```

Our run, with 4 of the 24 hour columns kept and the top ten cut to its first three rows:

```
pivot (rides per borough and hour):
                     0      8     15     20
  Bronx            303   1400    847    421
  Brooklyn        3720   6805   3708   3366
  EWR                0      4     21      3
  Manhattan     182018 336942 406973 380626
  N/A               75    107    103     78
  Queens         15753  18820  27979  27552
  Staten Island      4     34     12      4
  Unknown         3696   7204   9200   8339
top ten (zone id, zone, hour, rides, fare in cents):
   [236, 'Upper East Side North', 15, 27203, 25215198]
   [237, 'Upper East Side South', 15, 25260, 22582081]
   [237, 'Upper East Side South', 14, 25192, 22478684]
groups (zone, hour): 5,661; rides kept: 7,634,272
```

Manhattan has most of the rides at every hour; its quietest hour is 04:00 and its busiest 18:00 (469,531 rides in the month). The row `N/A` (zone 265, outside New York) is the one that pandas' default CSV reader loses (theory part 3). The top ten is mostly the Upper East Side in the afternoon.

### 2. Read a lazy plan (1 min)

Ask Polars for its plan without running it:

```bash
uv run python -c "
import sys; sys.path.insert(0, 'labs/089-pandas-polars-and-duckdb')
import polars as pl, same_task as s
print(s.polars_steps(pl.scan_parquet(s.RIDES), pl.scan_csv(s.ZONES)).explain())
"
```

`sys.path.insert(0, ...)` lets Python find the lab's script as a module; `scan_parquet` and `scan_csv` read nothing, they only describe the source. Find `PROJECT 4/19 COLUMNS` (projection pushdown) and `SELECTION:` (the filter, pushed into the scan) in the output, as in theory part 5.

### 3. Make the slow pandas script fast (3 min)

[`slow_pandas.py`](../../labs/089-pandas-polars-and-duckdb/slow_pandas.py) has two parts. Run part 1 on 20,000 rides, 3 runs per way, so that `iterrows()` takes seconds, not minutes:

```bash
uv run python labs/089-pandas-polars-and-duckdb/slow_pandas.py --part loops --rows 20000 --runs 3
```

Open the five functions `with_iterrows()` to `vectorized()`: the same rule five times. Check the column "vs vectorized". With 20,000 rides the vectorized line is so short that its fixed costs (starting each column operation) weigh more, so the ratios come out smaller than the page's: in our quick run `iterrows()` was 778 times slower and `itertuples()` and lists 19 to 26 times, while the loops' time per row stayed the same (their estimates for the month, 9 to 376 s, match the page). The estimate for the vectorized line, 0.5 s, is twice the 0.25 s measured on the whole month, for the same reason.

Then part 2, the column types on the whole month (about 8 seconds; it holds the month several times, about 4 GB of memory):

```bash
uv run python labs/089-pandas-polars-and-duckdb/slow_pandas.py --part types --runs 1
```

Read `smaller_types()`: one line per column, with the reason for each type in a comment. Find in the output the memory before and after (1,065.2 MB and 697.3 MB in our run), the float32 total that is 3 cents off, the three sizes of the zone names, and the two names shared by several zones.

### 4. Join two tables by hand (3 min)

[`join_by_hand.py`](../../labs/089-pandas-polars-and-duckdb/join_by_hand.py) reads four of the shop's CSV files into lists of dictionaries, joins them with the hash join, checks every result against pandas' `merge`, groups by hand, shows the missing-key difference, and times the nested loop against the hash join. A quicker run, with the nested loop up to 4,000 orders and 3 runs per number (about 25 seconds):

```bash
uv run python labs/089-pandas-polars-and-duckdb/join_by_hand.py --max-nested 4000 --runs 3
```

Read `nested_loop_join()`, `build()` and `hash_join()` side by side: the only difference is that the inner loop over all right rows became one dictionary lookup. In the output, check "same as pandas: True" six times, then the column "× per doubling": about 4 for the nested loop, about 2 for the hash join. At the end, DuckDB's plan for the same join names its method: `Hash Join`.

When you have looked at everything, delete the trial file:

```bash
rm -r data/labs/089-pandas-polars-and-duckdb
```

### What you built

- The same report (filter, group by zone and hour, join, pivot, top ten) in pandas, Polars eager and lazy, and DuckDB on a file and on a DataFrame, with the proof that all give exactly the same answer and the time, memory and cores of each: [`labs/089-pandas-polars-and-duckdb/same_task.py`](../../labs/089-pandas-polars-and-duckdb/same_task.py)
- A slow pandas script made fast: loops against vectorized code, and smaller column types: [`labs/089-pandas-polars-and-duckdb/slow_pandas.py`](../../labs/089-pandas-polars-and-duckdb/slow_pandas.py)
- A nested-loop join, a hash join and a group-by in plain Python, checked against pandas and timed on growing sizes: [`labs/089-pandas-polars-and-duckdb/join_by_hand.py`](../../labs/089-pandas-polars-and-duckdb/join_by_hand.py)
- The numbers with their commands: [`labs/089-pandas-polars-and-duckdb/results.md`](../../labs/089-pandas-polars-and-duckdb/results.md)
- The choice for the pipeline's reports: DuckDB on Parquet files written with sensible row groups

**For the assistant:** this lab changes no product code. 'Row store or column store?' moves the pipeline's heavy reports to DuckDB on Parquet; it can quote this page's numbers (DuckDB on Parquet: 244 MB against pandas' 1,212 MB; one row group limits DuckDB to one thread, 0.83 s against 0.21 s with 63 row groups). Any Parquet file the pipeline writes should have row groups of about 100,000 rows or more, not one giant one. When pandas reads the zone list, use `keep_default_na=False`.

## Quiz after

These questions are about what you built and saw. Write your answer on the **Your answer** line under each question. Answer all 10 first, and only then check them in [Answers: quiz after](#answers-quiz-after) at the end of this page.

Reminder: a **DataFrame** is a table in memory; **eager** code runs each step at once, **lazy** code plans the whole job and runs it at `collect()`; a **vectorized** operation works on a whole column in compiled code; a **row group** is a block of rows inside a Parquet file, the piece that readers share; a **dtype** is the type of a column; a **hash join** builds a dictionary of one table and looks up the rows of the other in it.

**1.** With their default settings, Polars (eager) did the report in 0.60 s using 13.94 CPU-seconds (the time all cores worked, added up), and pandas in 1.39 s using 1.76 CPU-seconds. Which statement is honest?

- A. Polars is 2.3 times more efficient than pandas in every way
- B. pandas wasted CPU time by waiting for the disk
- C. CPU time does not matter; only the clock counts
- D. Polars was 2.3 times faster on the clock, but kept 23 cores busy on average and used about 8 times the CPU time; on one thread each it was 1.3 times faster

**Your answer:**

**2.** pandas' pivot had 7 boroughs, Polars' and DuckDB's had 8. What happened?

- A. pandas counts the rides of each borough twice
- B. Polars and DuckDB invented a borough
- C. pandas' pivot_table can hold at most 7 rows
- D. `pd.read_csv` turned the text `N/A` (the borough of zone 265) into a missing value, and `groupby` and `pivot_table` drop missing keys by default: 2,104 rides vanished without a warning; `keep_default_na=False` fixes it

**Your answer:**

**3.** DuckDB on the downloaded Parquet file kept 1.3 cores busy and took 0.83 s; on a copy with 63 row groups (and the same codec) it kept 14.0 cores busy and took 0.21 s. Why?

- A. The copy is compressed with a faster codec, so it is quicker to unpack
- B. DuckDB shares the work among threads only by row groups, and the downloaded file has all 7.7 million rides in one row group, so one thread did the reading
- C. DuckDB keeps the copy in a cache after the first run
- D. The copy has fewer rides

**Your answer:**

**4.** Lazy Polars gave the same answer as eager Polars with about half the peak memory (645 MB against 1,243 MB). Why?

- A. Lazy mode stores numbers as float32
- B. Lazy mode skips the join
- C. It planned the whole job before reading: it read only the 4 needed columns (projection pushdown), dropped dirty rows while reading (predicate pushdown), and its streaming engine worked through the file in batches
- D. The garbage collector runs more often in lazy mode

**Your answer:**

**5.** On 100,000 rides, the loop with `iterrows()` took 4,774 ms and the vectorized line 2.2 ms, for the same answer. What is the main reason?

- A. `iterrows()` builds a whole pandas Series for every row and Python runs the rule once per row; the vectorized line compares whole columns inside compiled code
- B. `iterrows()` reads the file again for every row
- C. The vectorized line skips the dirty rows without checking them
- D. `iterrows()` runs on one core and the vectorized line on 80

**Your answer:**

**6.** The column `store_and_fwd_flag` took 67.0 MB as `str` and 7.3 MB as `category`. How?

- A. category compresses the texts with gzip
- B. category drops the rows with `N`
- C. The column has only two different texts, `N` and `Y`: category stores them once and keeps a 1-byte code per row
- D. category keeps only the first letter of each text

**Your answer:**

**7.** Why does the lab keep `total_amount` out of float32, although float32 halves its memory?

- A. pandas cannot store float32
- B. float32 keeps only about 7 significant digits, so values are rounded: 623,261.66 became 623,261.6875 and the month's total moved by 3 cents; whole cents in int32 also take 4 bytes and stay exact
- C. float32 is slower to add up
- D. float32 cannot hold negative amounts

**Your answer:**

**8.** From 4,000 to 8,000 orders, the nested-loop join got 4.1 times slower and the hash join 2.1 times. What does that say?

- A. The nested loop is O(n·m), here n × n comparisons, so twice the orders means four times the work; the hash join is O(n + m), so twice the orders means about twice the work
- B. Both are O(n²); the hash join only has a smaller constant
- C. The hash join is O(log n)
- D. The nested loop was disturbed by other programs; both are linear

**Your answer:**

**9.** The build step of the hash join maps each key to a **list** of rows, not to one row. Why?

- A. Lists are faster to look up than dictionaries
- B. Python dictionaries cannot hold dictionaries as values
- C. Keys repeat (an order with three items has three rows with its `order_id`); with one row per key, later rows would replace earlier ones and lose their partners, and items × payments would give fewer than 117,601 rows
- D. To keep the rows sorted

**Your answer:**

**10.** Two made-up rows with a missing key on each side: our hash join found no partner for them, as SQL would, but pandas' `merge` matched them with each other. What do you do before a `merge`?

- A. Decide on purpose what a missing key means: drop those rows or fill the key before merging, because pandas matches missing keys with each other, unlike SQL
- B. Nothing: pandas is right and SQL is wrong
- C. Use a nested-loop join instead
- D. Turn the keys into category

**Your answer:**

**Done?** Check yourself in [Answers: quiz after](#answers-quiz-after).

## Interview questions

After this iteration you can answer these. Pick two, say your answer out loud in under 2 minutes, then compare with the [model answers](#answers-interview-questions) at the end of this page. Questions 1 to 3 and 7 are coding questions: write the code on paper first.

A few words appear in almost every question:

- **DataFrame:** a table in memory with named columns (pandas, Polars).
- **Group-by / merge / pivot:** one result per group of rows with the same key / pandas' word for a join / the values of one column turned into column names.
- **Hash join:** build a dictionary of one table by key, then look up each row of the other table in it.
- **Vectorized:** one call that works on a whole column in compiled code, instead of a Python loop per row.
- **dtype:** the type of a column, which decides how many bytes each value takes.

### Data engineering

**1. Join two lists of dictionaries without pandas. What is the complexity?**

*Think of the nested loop and its n × m comparisons, then a dictionary from key to a list of rows; inner and left; repeated keys, missing keys, columns with the same name; which side to build on; and what to do when the build side does not fit into memory.*

**2. Write a GROUP BY without pandas: the number of rows and the total per key.**

*Think of one pass and a dictionary of running totals; money as whole cents; several aggregates at once; and what to do when the keys do not fit into memory.*

**3. In pandas: count the rides per pickup zone and hour, add the zone names, and make a table with one row per borough and one column per hour. Write the code.**

*Think of a boolean mask for the filter, `groupby` with named aggregation, `merge` with `how="left"`, `pivot_table` with `fill_value`, and the traps: missing-value texts in `read_csv` and NaN keys.*

**4. A pandas DataFrame barely fits in memory, or does not. What do you do, and when would you move to Polars?**

*Think of reading fewer columns, smaller dtypes set while reading (category, small ints, nullable ints, no float32 for money), chunks, and lazy plans with pushdown and streaming.*

**5. pandas, Polars or DuckDB: how do you choose one for a pipeline's reports?**

*Think of the size of the data, SQL or Python, memory, cores, files read directly, data larger than memory, and the row groups of the files.*

### Machine learning engineering

**6. A feature script with `groupby` and `merge` in pandas takes too long. How do you make it fast?**

*Think of measuring first, loops over rows, `apply`, the type of the key columns, merging only the columns you need, repeated work, and moving the heavy part to Polars or DuckDB.*

### AI engineering

**7. You have a table of evaluation results: one row per model, prompt and test case, with a score and a latency. Compute, for each model and prompt, the mean score, the median latency and the number of cases, and pick the best prompt for each model. Write it in pandas.**

*Think of `groupby` on two columns with named aggregation, then a sort and `groupby(...).head(1)` (or `idxmax`), and a pivot to show models against prompts.*

### From the question banks

The folder [questions/](../../questions/) holds three lists of interview questions, with an estimate of how often each one is asked: **AI** (AI engineering), **DE** (data engineering) and **ML** (machine learning engineering). The number is the question's number in its list. This iteration prepares you for the questions below. Ask yourself each one. The last column says where on this page the answer is.

| Bank | Question | Where the answer is |
|---|---|---|
| DE 154 | pandas: write a group-by, a merge and a pivot. | [Interview question 3](#answers-interview-questions), [Theory, part 2](#2-one-report-written-three-times), [Practice, step 1](#1-the-same-report-in-three-tools-3-min) |
| DE 174 | Write a hash join of two lists of dictionaries. | [Interview question 1](#answers-interview-questions), [Theory, part 8](#8-a-join-by-hand-nested-loop-and-hash-join), [Practice, step 4](#4-join-two-tables-by-hand-3-min) |
| DE 175 | Write a GROUP BY without pandas. | [Interview question 2](#answers-interview-questions), [Theory, part 8](#8-a-join-by-hand-nested-loop-and-hash-join) |
| DE 178 | pandas' memory use, and when Polars helps. | [Interview questions 4 and 5](#answers-interview-questions), [Theory, parts 4, 5 and 7](#7-column-types-the-same-table-in-less-memory), [Practice, step 3](#3-make-the-slow-pandas-script-fast-3-min) |
| AI 429 | Data manipulation in pandas: a group-by on a table of results. | [Interview question 7](#answers-interview-questions), [Theory, part 2](#2-one-report-written-three-times) |
| ML 463 | How fast are pandas' groupby and merge, and how do you speed them up? | [Interview question 6](#answers-interview-questions), [Theory, parts 6, 7 and 8](#6-a-slow-pandas-script-made-fast-drop-the-loop-over-rows) |

## Finish

1. Add a row for this iteration to the [progress table](../README.md#progress), with your two quiz scores and the date, for example:

```
| 089 | [pandas, Polars and DuckDB](phase-08-python-pipelines/089-pandas-polars-and-duckdb.md) | Lab | 6/10 | 9/10 | 2027-03-01 |
```

2. Add what you measured to the [scoreboard](../../docs/scoreboard.md), with your own numbers from practice step 1 (put the next free number in the first column):

```
| N | 089 · pandas, Polars and DuckDB | One report on 7,696,617 taxi rides (filter, group by zone and hour, join names, pivot, top ten), same answer in every tool: time and peak memory (median of 5 fresh processes) | DuckDB on Parquet: 0.83 s, 244 MB (0.21 s, 348 MB with 63 row groups) | pandas: 1.39 s, 1,212 MB; Polars lazy: 0.65 s, 645 MB on 10.1 cores | `uv run python labs/089-pandas-polars-and-duckdb/same_task.py` |
```

3. Update the counts in the README (how many iterations you have finished, how ready you are for each interview, how far the next milestone is):

```bash
uv run python scripts/build_roadmap.py
```

4. Save a snapshot of your work in git (the project's history) and upload it. `git status` first: nothing under `data/` may be in the list (it is in `.gitignore`):

```bash
git status
git add -A
git commit -m "Iteration 089: pandas, Polars and DuckDB"
git push
```

## Answers

Open each part only after you have answered its questions.

### Answers: quiz before

**1. D.** Taught in 'Files bigger than memory', theory part 1. `tracemalloc` sees only the Python objects created while it is on: right for "how big is this list", wrong for "does the program fit". `VmHWM` is the peak of everything the process held in RAM: Python, pandas, pyarrow's buffers. This lab reads `VmHWM` in a fresh process for every run for the same reason: pyarrow, Polars and DuckDB keep most of their data outside Python's objects, where `tracemalloc` cannot see it.
*Why not the others:* A: tracemalloc is part of Python on every system. B: for small lists tracemalloc is the precise tool; the point is what it leaves out. C: tracemalloc counts no files at all.

**2. A.** Taught in 'Files bigger than memory', theory part 4. With `chunksize`, `read_csv` returns an iterator: each `next()` reads the next 100,000 rows as a small DataFrame. You compute on the chunk, add its results to running totals, and the chunk can be forgotten, so memory holds one chunk (156 MB for the month there). This lab instead reads 4 columns whole, because the month's 4 columns fit easily; the chunked way is for files that do not.
*Why not the others:* B: no single DataFrame of all rows is made. C: the iterator goes on to the end of the file. D: a list of all chunks would hold the whole file again.

**3. B.** Taught in 'Files bigger than memory', theory part 4 ("compute on the whole chunk at once with fast library code"). The csv module hands Python one row at a time, and Python's own code runs the rules on every value. pandas parses and checks 100,000 rows at a time inside compiled code. This lab measures the same effect inside pandas itself: a loop over rows against one vectorized line, 64 to 2,209 times slower.
*Why not the others:* A: both applied the same rules to every row. C: both read the CSV month. D: the csv module reads the file once.

**4. D.** Taught in 'File formats', theory part 4. Row groups are the unit that parallel readers share: each worker reads the footer and takes its own groups. One row group means one piece. This lab met the consequence: DuckDB, which parallelizes only over row groups, kept 1.3 cores busy on the downloaded file and 14.0 on a copy with 63 row groups, and became 4.0 times faster.
*Why not the others:* A: pyarrow, pandas, Polars and DuckDB all read it. B: workers share rows (row groups), not columns. C: the codec has nothing to do with the number of row groups.

**5. C.** Taught in 'File formats', theory part 3. A dictionary lists each different value once and stores a short code per row; with 3,003 different fares a code of 12 bits replaces each 8-byte number. pandas' `category` dtype is the same idea in memory: the column `store_and_fwd_flag` (only `N` and `Y`) went from 67.0 MB to 7.3 MB in this lab.
*Why not the others:* A: the codec is a separate setting. B: the schema lives in the footer. D: Parquet always writes numbers in binary.

**6. A.** Taught in 'Joins and their traps', theory part 2. A FULL JOIN keeps the matched pairs and the unmatched rows of both sides, each with NULLs on the other side, so the rows with a NULL side are exactly the differences. Our hand-written join supports inner and left; a full join adds a second pass over the build side for the rows that never matched.
*Why not the others:* B: an inner join keeps only the orders both systems have, so it hides the differences. C: a cross join pairs every row with every row. D: a left join shows only one direction of differences, and the two directions give different rows.

**7. D.** Taught in 'Joins and their traps', theory part 5. Both sides were brought to the grain "one order" first, so nothing repeated; but an inner join drops every order without a partner. 775 orders have payments but no items: 162,591.95 reais. In this lab, the same 775 orders are the difference between the inner join (112,650 rows) and the left join (113,425 rows) of orders and items, by hand and in pandas.
*Why not the others:* A: the sums are exact to the cent; rounding gives fractions of a cent. B: no `DISTINCT` was used. C: the keys were unique on both sides, so nothing fanned out.

**8. B.** Taught in 'How fast is your code?', theory part 3 (rule 5). Reading the clock costs about 45 ns on our server, a large share of a 300-ns call; many calls per timing make that share tiny. `timeit`'s autorange tries 1, 2, 5, 10, ... calls until one timing lasts at least 0.2 s. This lab's timings are long (milliseconds to seconds), so one call per timing is enough, with a warm-up and the median of several runs.
*Why not the others:* A: once, and with the wall clock, is the worst of both. C: alone, the short call looked 54% slower than it is; and a mean is pulled up by one disturbed run. D: it can be timed, with many calls per timing.

**9. C.** Taught in 'Drill: two numbers that add up', theory part 3 (the table of edge cases). `seen.get(partner)` returns the stored position; position 0 is a real answer, but `if 0:` is false. `partner in seen` asks the right question: is the key there? The hash join of this lab uses the same care: `table.get(key, [])` returns a list, and an empty list means "no partner", never a position.
*Why not the others:* A: an empty list gives no pair either way, correctly. B: negative numbers are stored and found like any others. D: length does not matter; position 0 does.

**10. B.** Taught in 'Look before you model', theory part 2. `groupby(day)` puts the orders of each day of the week together; `["late"].mean()` takes the mean of the 0s and 1s of each group, which is the share of 1s: one late share per day. In SQL: `SELECT day, avg(late) ... GROUP BY day`. This lab's report is the same with two keys (zone and hour) and two results (`size` and `sum`), in three tools.
*Why not the others:* A: the days are the groups, not the values averaged. C: a group-by computes one row per group; sorting is `sort_values`. D: `orders["late"].mean()` without `groupby` would give one number.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress).

Now go back up and read the [theory](#theory).

### Answers: quiz after

**1. D.** Theory part 4. Wall time and CPU time tell two different stories: Polars bought its 2.3 times with 13.94 CPU-seconds against pandas' 1.76, an average of 23 busy cores. On a laptop that is the whole machine, on a shared server it is other people's cores. With one thread each, Polars eager was 1.3 times faster and lazy Polars 2.0 times. Quote both numbers.
*Why not the others:* A: it used about 8 times the processor time. B: pandas kept 1.3 cores busy, working, not waiting. C: on a shared server, and in a cloud bill, CPU time is what you pay for.

**2. D.** Theory part 3. pandas' default list of "missing" texts includes `N/A`; the borough of zone 265 became NaN, and the group-by and the pivot dropped it (`dropna=True` by default). Polars and DuckDB keep `N/A` as text. Comparing the three answers exactly is what caught it: the difference pointed at a hidden assumption.
*Why not the others:* A: the counts of the other boroughs were exactly the same in all tools. B: `N/A` is a real line of the zone list. C: a pivot can have any number of rows.

**3. B.** Theory part 4. DuckDB's documentation: it "can only parallelize over row groups – so if a Parquet file has a single giant row group it can only be processed by a single thread". Rewritten in row groups of 122,880 rows, the same 4 columns gave 63 pieces, 14.0 busy cores, and a 4.0 times faster report; with one thread each, the copy was only 1.2 times faster. The writer of a file decides how fast it can be read.
*Why not the others:* A: the copy was written with gzip, the codec of the downloaded file, so that the number of row groups is the only real difference. C: every run was a fresh process, so nothing was kept between runs. D: the copy has all 7,696,617 rides; the answers were identical.

**4. C.** Theory part 5. The plan showed `PROJECT 4/19 COLUMNS` and `SELECTION: ...` inside the Parquet scan: only the needed columns and rows were read, and Polars 2's default streaming engine processed the data in batches instead of holding it all.
*Why not the others:* A: the types were the same; the cents and counts were exactly equal. B: the zone names were joined in both. D: Polars' memory is not managed by Python's garbage collector.

**5. A.** Theory part 6. For each of the 100,000 rows, `iterrows()` makes a new Series and Python runs the rule with all its bookkeeping (checking types, making new objects). The vectorized line does four comparisons on whole columns and one sum, each one loop inside compiled code. Even plain lists and `zip` were 64 times slower than vectorized.
*Why not the others:* B: the rides were already in memory. C: every way found the same 98,542 clean rides. D: pandas' vectorized operations also run on one core; the difference is Python per row against compiled code per column.

**6. C.** Theory part 7. A category column keeps a table of its distinct values and, for every row, a small whole-number code pointing into it; for two values, one byte per row. It is the dictionary encoding of Parquet, in memory. It also made group-bys faster: on the zone names, 136 ms against 599 ms as `object`.
*Why not the others:* A: no compression is involved. B: every row is kept; the `N` rows are 7,630,295 of them. D: the full texts are in the category table.

**7. B.** Theory part 7. float32 rounds each value to the nearest number it can represent, with about 7 significant digits; for 623,261.66, the nearest is 623,261.6875. A revenue report must be exact to the cent. The 8 money columns as int32 cents took 4 bytes each too, brought the table to 469.8 MB (2.3 times smaller than at the start), and summed exactly.
*Why not the others:* A: pandas stores float32 (we used it for `trip_distance`). C: speed is not the problem; exactness is. D: float32 holds negative numbers.

**8. A.** Theory part 8. The nested loop compares every left row with every right row: n × m, here 64 million comparisons at 8,000 orders. The hash join builds a dictionary once (m steps) and does one lookup per left row (n steps). The gap grows with n: 164 times at 1,000 orders, 1,224 times at 8,000, and about 23 minutes against 0.25 s extrapolated to all 99,441 orders.
*Why not the others:* B: a constant factor would not change the growth per doubling. C: a hash join must read every row at least once, so it cannot be below O(n). D: the factor of 4 came back at every doubling and in every run.

**9. C.** Theory part 8. A join must pair every left row with **every** right row of the same key. `defaultdict(list)` collects all rows of a key; a plain `table[key] = row` would keep only the last one. The many-to-many join of items and payments (117,601 rows, the same as pandas) needs all of them.
*Why not the others:* A: the lookup is still a dictionary lookup; the list holds the partners found. B: dictionary values can be anything, also dictionaries. D: the order of rows inside a list is the order of the file; nothing is sorted.

**10. A.** Theory part 8. pandas' documentation says that null keys "will be matched against each other. This is different from usual SQL join behaviour". In SQL (and in our join), NULL never equals anything, so such rows find no partner. Decide what a missing key means in your data, and drop or fill it before the `merge`.
*Why not the others:* B: neither is "right"; the rules differ, and the code must say which one it wants. C: a nested loop would give the same answer as our hash join, only slower. D: the type of the key does not change how missing keys are matched.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress) next to your quiz-before score.

Next: the [interview questions](#interview-questions).

### Answers: interview questions

Read these only after you have answered out loud. The words in **bold** are the proper technical terms: use them in a real interview. The plain explanation next to each one is for you, so you understand what you are saying.

#### 1. Join two lists of dictionaries without pandas. What is the complexity?

Start with the clarifying questions: inner or left join? Can a key repeat on either side? Can a key be missing? What if both rows have a column with the same name? Then say the **brute force**, a **nested-loop join**: for each of the n left rows, scan all m right rows: **O(n·m)** time, O(1) extra memory. Then the **hash join**:

```python
from collections import defaultdict


def hash_join(left, right, key, how="inner"):
    """Join two lists of dicts on `key`. how = "inner" or "left"."""
    table = defaultdict(list)  # build: key -> every right row with that key
    for row in right:
        if row.get(key) is not None:  # a missing key never matches (as NULL in SQL)
            table[row[key]].append(row)
    right_columns = {c for row in right for c in row} - {key}
    out = []
    for lrow in left:  # probe: one dictionary lookup per left row
        partners = table.get(lrow.get(key), [])
        for rrow in partners:  # a repeated key gives every pair (many to many)
            out.append({**lrow, **rrow})
        if how == "left" and not partners:
            out.append({**lrow, **dict.fromkeys(right_columns)})  # None for the right side
    return out
```

- **Complexity:** **O(n + m)** time on average (m inserts to **build**, n lookups to **probe**), plus the size of the output, which for repeated keys can be as large as n × m; **O(m)** extra memory for the dictionary (references to the rows, not copies). Worst case O(n·m) if all keys collide.
- **Which side to build:** for an inner join, the smaller one (swap if needed); for a left join, the right one, so every left row is seen once while probing.
- **Edge cases:** repeated keys (a **list** per key, never one row); missing keys (skip them, or decide on purpose: pandas' `merge` matches NaN keys with each other); columns with the same name (`{**l, **r}` lets the right value win: rename or prefix, as pandas' `suffixes=("_x", "_y")`).
- **Measured:** on the shop's orders and customers, 8,000 rows each: nested loop 8,957 ms, hash join 7.3 ms; doubling the rows made the nested loop 4 times slower and the hash join 2 times. On all 99,441 orders the hash join took 0.25 s (the nested loop would need about 23 minutes); pandas' `merge`, 26.8 ms. Every result matched pandas: 113,425 rows for orders left join items, 117,601 for items × payments.
- **If the build side does not fit into memory:** partition both lists by `hash(key) % k` into k files, then join file i with file i (a **grace hash join**); or sort both by the key and walk them together (a **sort-merge join**, O(n log n + m log m), which also handles `<` conditions). Databases choose among these and **spill to disk** by themselves.

#### 2. Write a GROUP BY without pandas: the number of rows and the total per key.

```python
def group_by(rows, key, value):
    """SELECT key, count(*), sum(value) GROUP BY key, on a list of dicts."""
    totals = {}  # key -> [count, sum in cents]
    for row in rows:
        cents = round(float(row[value]) * 100)  # money as whole cents: exact sums
        entry = totals.setdefault(row[key], [0, 0])  # a new key starts at [0, 0]
        entry[0] += 1
        entry[1] += cents
    return totals
```

- **One pass**, O(n) time on average, O(u) memory for u different keys. On the shop's 112,650 items: 98,666 orders, the biggest with 21 items, exactly as pandas' `groupby("order_id").agg(["size", "sum"])`.
- More aggregates at once: keep more numbers per key (count, sum, min, max); an average is sum ÷ count at the end; a **median** cannot be kept as a running number: keep the values, or use an approximate summary.
- `collections.Counter` for counts only; `defaultdict(list)` if you need the rows of each group; `itertools.groupby` only on input already **sorted** by the key (it groups neighbours).
- Too many keys for memory: split the rows by `hash(key) % k` into k files and group each file on its own ('Files bigger than memory'), or sort by key and stream through.

#### 3. In pandas: count the rides per pickup zone and hour, add the zone names, and make a table with one row per borough and one column per hour. Write the code.

```python
rides = pd.read_parquet(
    RIDES, columns=["tpep_pickup_datetime", "PULocationID", "trip_distance", "fare_amount"]
)
zones = pd.read_csv(ZONES, keep_default_na=False, na_values=[""])  # keep "N/A" as text

t = rides["tpep_pickup_datetime"]
clean = (
    (t >= "2019-01-01")
    & (t < "2019-02-01")
    & (rides["fare_amount"] > 0)
    & (rides["trip_distance"] > 0)
)
by_zone_hour = (
    rides[clean]
    .assign(hour=t[clean].dt.hour)
    .groupby(["PULocationID", "hour"], as_index=False)
    .agg(rides=("fare_amount", "size"), fare=("fare_amount", "sum"))
    .merge(zones, how="left", left_on="PULocationID", right_on="LocationID")
)
pivot = by_zone_hour.pivot_table(
    index="Borough", columns="hour", values="rides", aggfunc="sum", fill_value=0
)
top_ten = by_zone_hour.nlargest(10, "rides")
```

- **Filter** with a boolean mask (no loop), **group-by** on two keys with **named aggregation** (`new_name=(column, function)`), **left merge** so that no group is lost, **pivot_table** with `fill_value=0` for empty cells. `pivot` (without `_table`) only reshapes and fails on repeated index/column pairs; `pivot_table` aggregates them.
- Traps: `read_csv` turns `N/A`, `NA`, `null` into NaN, and `groupby` and `pivot_table` drop NaN keys by default (`dropna=True`): our pivot lost 2,104 rides that way until `keep_default_na=False`. `merge` matches NaN keys with each other. Check row counts after each merge (`validate="many_to_one"` makes pandas check the key for you).
- Ours took 1.39 s and peaked at 1,212 MB on 7.7 million rides; the same report in DuckDB took 0.83 s and 244 MB, with exactly the same numbers.

#### 4. A pandas DataFrame barely fits in memory, or does not. What do you do, and when would you move to Polars?

1. **Measure:** `df.memory_usage(deep=True)` per column; the process's peak (`VmHWM`). Our month: 1,065 MB for 18 columns in memory, a 1,212 MB peak for the report.
2. **Load less:** only the needed columns (`columns=` / `usecols=`), only the needed rows (filters in `read_parquet`).
3. **Smaller dtypes, set while reading:** int8/int16 for small whole numbers, nullable `Int8` instead of float64 for counts with gaps, `category` for repeated texts (67.0 MB → 7.3 MB for a two-value flag; 478 MB → 14.7 MB for zone names), pandas 3's `str` instead of `object`, float32 only where 7 digits are enough, and **money as integer cents**, never float32 (623,261.66 became 623,261.6875). Our month went from 1,065 to 470 MB.
4. **Process in chunks** (`read_csv(chunksize=...)`, pyarrow `iter_batches`) and combine partial results ('Files bigger than memory').
5. **Change tools** when that is still too much or too slow: **Polars lazy** reads only what the plan needs and streams (645 MB against eager's 1,243 MB for our report, 2.1 times faster than pandas, but on many cores); **DuckDB** streams through Parquet files and spills to disk (244 MB). Both handle data larger than memory; pandas does not.

#### 5. pandas, Polars or DuckDB: how do you choose one for a pipeline's reports?

- **Same answer first:** run the candidates on the same data and compare exactly (integer cents, sorted rows); our three agreed only after fixing a `read_csv` default.
- **Measure fairly:** fresh process per run, median of several, peak memory, and CPU time next to wall time. Ours: pandas 1.39 s / 1,212 MB / 1.3 cores; Polars eager 0.60 s / 1,243 MB / 23 cores; Polars lazy 0.65 s / 645 MB / 10 cores; DuckDB on Parquet 0.83 s / 244 MB / 1.3 cores, and 0.21 s on a file with 63 row groups.
- **Choose by the job:** DuckDB when the report is SQL over files in a lake, memory is tight, or data can outgrow memory; Polars when the logic is Python DataFrame code that must be fast; pandas for small data and when the next step (scikit-learn, plotting) wants pandas.
- **Fix the files too:** DuckDB parallelizes over Parquet row groups, so the pipeline must write row groups of about 100,000 rows or more, never one giant group.
- For Orbit: DuckDB on the lake's Parquet files ('Row store or column store?' moves the heavy reports there).

#### 6. A feature script with `groupby` and `merge` in pandas takes too long. How do you make it fast?

- **Profile first:** time each step on a sample; the slow part is often one line.
- **Kill row loops:** `iterrows`, `apply(axis=1)`, Python loops over groups. Replace them with column operations, `np.where`, `.map(dict)`, `groupby().agg/transform`, `merge`. Ours: 4,774 ms with `iterrows` against 2.2 ms vectorized on 100,000 rows (2,209 times), and `apply` was 407 times slower: it is a loop.
- **Fix the key types:** group and merge on integer or `category` keys, not `object` text: a group-by on zone names took 599 ms as `object`, 258 ms as `str`, 136 ms as `category`, 124 ms on the integer id.
- **Merge less:** only the columns you need, keys already of the same dtype on both sides, the smaller table on the right, one merge instead of many in a loop; check the row count (`validate=`) to catch a fan-out that multiplies the work.
- **Avoid repeated work:** compute a group statistic once and `merge` or `transform` it back, instead of filtering the table once per group (that is a nested loop again).
- **Move the heavy part** to Polars (lazy, multi-threaded) or DuckDB (SQL on Parquet), and return a small result to pandas for the model. In ML pipelines, make sure the same code runs in training and serving.

#### 7. You have a table of evaluation results: one row per model, prompt and test case, with a score and a latency. Compute, for each model and prompt, the mean score, the median latency and the number of cases, and pick the best prompt for each model. Write it in pandas.

```python
summary = evals.groupby(["model", "prompt"], as_index=False).agg(
    mean_score=("score", "mean"),
    p50_latency_s=("latency_s", "median"),
    cases=("case_id", "nunique"),
)
best = (
    summary.sort_values(["model", "mean_score", "p50_latency_s"], ascending=[True, False, True])
    .groupby("model")
    .head(1)  # the first row of each model after the sort: its best prompt
)
table = summary.pivot_table(index="model", columns="prompt", values="mean_score")
```

- **Named aggregation** gives each result a clear name; `nunique` counts different cases, so a case logged twice does not count twice (check that each model and prompt saw the same cases, or the means are not comparable).
- **Best per group:** sort, then `groupby(...).head(1)`; a tie-break column (here the latency) makes the choice deterministic. `summary.loc[summary.groupby("model")["mean_score"].idxmax()]` is the other usual way.
- `transform("mean")` puts a group's mean back on every row (for "score minus the model's average"); `pivot_table` shows models against prompts.
- Say what the numbers cannot tell: with a few dozen cases, a difference of 0.02 in mean score may be noise ('Is the difference real?').

---

<!-- nav:start -->
**Previous:** [088 · Row store or column store?](088-row-store-or-column-store.md) · **Next:** [090 · Python traps that interviewers love](090-python-traps-that-interviewers-love.md) · [Phase 08: The first pipeline](README.md) · [Roadmap](../../ROADMAP.md)

**Next milestone:** *Your pipeline runs by itself every night.* (Run it every night: cron, in 3 iterations)
<!-- nav:end -->
