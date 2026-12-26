# 087 · Inside a Parquet file

`DE` · `Scratch` · [Phase 08: The first pipeline](README.md) · 30 minutes

**Goal:** open the real month of taxi rides, a Parquet file of 110 MB, and look at every part of it: the four letters at both ends, the footer, the schema, the row group, the column chunks, the pages, the dictionary, the encodings, the codec and the statistics. Read some of them with your own code, byte by byte, and check that pyarrow sees the same. Then find out why a question about one day still reads a third of the file, rewrite the month so that the same question reads 1.9 MB instead of 35.5 MB, and measure it. At the end you can answer "What is inside a Parquet file, and why is reading it fast?" with numbers of your own.

**You will learn:** how a Parquet file is laid out, from the outside in (row groups, column chunks, pages, footer); why the footer sits at the end and how a reader finds it; how dictionary encoding and run-length encoding shrink a column, and when the dictionary gives up; what min/max statistics are, how a reader uses them to skip row groups (predicate pushdown), and where they stop helping; what projection saves; why sorting before writing matters as much as the format; the difference between physical and logical types (a timestamp is a whole number with a unit, a decimal is a whole number with a scale); and how Parquet stores missing values and lists with the definition and repetition levels of Google's Dremel paper.

**Words you need first:**

- **Terminal:** the text window where you type commands. All commands on this page run in the project folder, `~/orbit`.
- **uv:** the tool that installs Python and the libraries the project needs; `uv run python ...` runs a Python file with them ('Setup and first LLM call').
- **Parquet:** a file format that stores a table **column by column**: all values of one column together, then the next column. It is binary (the bytes are numbers as the computer holds them, not readable text) and it carries its schema (the list of columns with their types) ('File formats').
- **pyarrow:** the Python library of Apache Arrow, which reads and writes Parquet; it was added to `pyproject.toml` (the file that lists the libraries the project needs) for this phase ('File formats').
- **Codec:** a method of compression, such as gzip, snappy or zstd ('File formats').
- **Byte, hexadecimal:** a byte is a number from 0 to 255, the smallest piece of a file; hexadecimal writes it as two digits from `00` to `ff` (`50` is 80, the letter P).
- **Median:** the middle of several timings after sorting them ('How fast is your code?').
- **The rides:** the file `data/raw/taxi/yellow_tripdata_2019-01.parquet`, all 7,696,617 yellow taxi trips of New York in January 2019, from the city's Taxi and Limousine Commission. Real New York rides stand in for the rides of Orbit's taxi service. 'Files bigger than memory' downloaded it and confirmed its source and terms of use.

> **From Sam, finance:** Tomás's team asks for the rides of one day, and the program still reads a big part of the whole month. Today that costs us minutes; once the rides live in a cloud warehouse that charges for every byte a query reads, it costs money every single time. Before the nightly pipeline starts writing a year of rides as Parquet, I want to know what is inside these files and how to write them so that a question about one day reads about one day.

## How to use this page

Everything for this iteration is on this one page. Work from top to bottom, and do not look at the answers before you have answered.

| Step | What you do | Time |
|---|---|---|
| [Quiz before](#quiz-before) | Answer 10 questions about earlier iterations, then check them | 5 min |
| [Theory](#theory) | Read how a Parquet file is built, part by part | 5 min |
| [Practice](#practice) | Open the month, measure skipping, write the encodings by hand | 10 min |
| [Quiz after](#quiz-after) | Answer 10 questions about what you did, then check them | 5 min |
| [Interview questions](#interview-questions) | Answer two out loud, then compare with the model answers | 5 min |
| [Finish](#finish) | Write down your scores and what you measured, and save your work | 2 min |
| [Answers](#answers) | All the answers, at the end of the page | |

## Quiz before

All 10 questions come back to what earlier iterations taught. Most are about what this page opens up: the formats and the Parquet numbers of 'File formats', the month of rides and its single row group in 'Files bigger than memory', the lake's temporary files in 'Idempotency: safe to run twice', and flattening nested JSON in 'Get data from an API'. Three come from further back: min/max statistics and pushdown in 'Indexes and query plans', and how PostgreSQL stores a moment ('Time, dates and missing days'). Each one is marked *review* with the iteration it comes from. Write your answer on the **Your answer** line under each question, or run `uv run python scripts/quiz.py 087` to answer by clicking. Answer all 10 first, and only then check them in [Answers: quiz before](#answers-quiz-before) at the end of this page.

A few words used below: a **columnar** file stores the values of each column together; a **row group** is a big block of rows inside a Parquet file; a **codec** is a method of compression.

**1.** *(review: 'File formats')* A million rides as Parquet without any codec took 23.6 MB; the same file written with `use_dictionary=False` grew to 133.1 MB, bigger than the CSV. What did the dictionary do?

- A. It sorted the rows, so that equal values sat side by side
- B. It removed the columns that nobody reads
- C. It compressed the file with gzip
- D. It wrote each different value of a column once, and a short code per row instead of the value: the million fares had only 3,003 different values

**Your answer:**

**2.** *(review: 'File formats')* Why can a program not add one new ride to the end of an existing Parquet file?

- A. The file is finished with a footer at its end, written last, that lists every row group and where each column starts; a new ride would need a new row group and a new footer, so you write a new file
- B. Parquet files are read-only on Linux
- C. The file is compressed with gzip, which cannot be appended to
- D. A Parquet file may hold only one row group

**Your answer:**

**3.** *(review: 'File formats')* A million rides as Parquet: with gzip 14.3 MB, written in 1.50 s; with zstd 14.7 MB, written in 0.38 s; with snappy 18.5 MB, written in 0.33 s. Which codec did that page recommend as the usual best deal for lake files that are written once and read many times?

- A. gzip, because it is the smallest
- B. No codec, because Parquet's encodings are enough
- C. snappy, because it is the fastest to write
- D. zstd: almost as small as gzip, written about four times faster

**Your answer:**

**4.** *(review: 'Files bigger than memory')* Reading the month with pyarrow's `iter_batches` (100,000 rows at a time) peaked at 422 MB with all 19 columns, although each batch is small. What did that page find?

- A. pyarrow has a memory leak
- B. The file keeps the whole month in one row group, and pyarrow by default fetches that block's compressed data ahead (`pre_buffer`), while its memory allocator keeps freed memory for reuse
- C. Each batch held the whole month
- D. The file is compressed with zstd, which needs a lot of memory

**Your answer:**

**5.** *(review: 'Files bigger than memory')* The month has 2,956,241 rides out of time order, and sorting it in memory with Python's `sorted()` peaked at 5,715 MB. How did the job write the rides sorted by pickup time with about 95 MB?

- A. It sorted only the first 100,000 rides
- B. An external sort: it sorted chunks of 100,000 rides that fit in memory into 77 sorted files (runs), then merged the runs, always taking the smallest front row (`heapq.merge`)
- C. It asked PostgreSQL to sort them
- D. It used a generator, which sorts while it reads

**Your answer:**

**6.** *(review: 'Indexes and query plans')* A file format for analysis, such as Parquet, keeps no B-tree index (the sorted list that finds a few rows quickly). What does it keep for each block of rows, so that a query can read less?

- A. A copy of every table sorted by every column
- B. A hash of every row
- C. The smallest and the largest value of every column in every block of rows (min/max statistics, also called zone maps), so that a block whose range cannot match is skipped
- D. Nothing: they always read everything, only faster

**Your answer:**

**7.** *(review: 'Indexes and query plans')* A query groups all of `geolocation` by zip code inside brackets, and asks for zip code 01037 only outside them. The plan read 4 pages through the index, not the whole table. What did the planner do?

- A. Predicate pushdown: it moved the condition `= '01037'` inside, down to the reading of the table, so that only the matching rows were read and grouped
- B. It computed all 19,015 groups and then picked one
- C. It cached the answer of an earlier query
- D. It ignored the condition

**Your answer:**

**8.** *(review: 'Idempotency: safe to run twice')* The new load writes the day's file first under a name such as `.orders.csv.tmp-3f9a1c2e`, in the same folder, and then renames it to `orders.csv`. Why does the temporary name start with a dot and not end in `.csv`?

- A. Linux does not allow two files ending in `.csv` in one folder
- B. The dot makes the file smaller
- C. So that no reader that takes `*.csv` (a report, DuckDB) ever picks up a half-written copy: with the hidden copy lying next to the real file, DuckDB still counted 347 rows, not 694
- D. To mark the file as compressed

**Your answer:**

**9.** *(review: 'Get data from an API')* An order arrives as nested JSON with its own fields (id, status, customer) and a list of 2 items. Flattened into the table of items, what happens to the order's own fields?

- A. They are dropped
- B. They go into a second table only
- C. They are written once, on the first row, and left empty on the second
- D. They are copied onto each of its 2 rows ("explode"): the table changes from one row per order to one row per item

**Your answer:**

**10.** *(review: 'Time, dates and missing days')* How does PostgreSQL store a value of type `timestamptz` (timestamp with time zone), and how does it show it?

- A. As text with the name of the zone, shown as it was typed
- B. As a moment stored in UTC (the world's reference clock), shown on the clock of the session (`SET TIME ZONE ...`)
- C. As the local time of the server, never converted
- D. As two numbers: the date and the zone's offset

**Your answer:**

**Done?** Check yourself in [Answers: quiz before](#answers-quiz-before), then come back and read the theory.

## Theory

What is in a Parquet file, from the outside in, and how each part lets a reader read less: the footer says where everything is, the encodings make the columns small, the statistics let whole blocks be skipped. Every new word is explained the first time it appears.

### 1. The map of a Parquet file

'File formats' showed that a columnar file reads one column without touching the others. Here is how the file is built so that this works. From the outside in:

```
PAR1                                    4 bytes: "I am a Parquet file"
row group 0                             a block of rows
    column chunk: VendorID              the values of one column in this block
        page: dictionary                the different values (if dictionary encoding is used)
        page: data                      codes or values, ~1 MB or 20,000 values each
        page: data ...
    column chunk: tpep_pickup_datetime
        page ... page
    ... one chunk per column ...
row group 1, row group 2 ...            (our month has only row group 0)
footer                                  schema, row groups, chunks, statistics
footer length                           4 bytes
PAR1                                    4 bytes again
```

- A **row group** is a block of rows (thousands to millions), stored column by column. It is the unit that a parallel reader takes, and the unit that can be skipped.
- A **column chunk** is the values of one column inside one row group, stored one after another in the file.
- A **page** is a piece of a column chunk, the unit that is decompressed and decoded at once. Each page starts with a small **page header**: its type, its size before and after compression, its encoding, how many values it holds.
- The **footer** (also called the **file metadata**) is the map of the whole file: the schema, every row group, and for every column chunk where it starts, how long it is, its codec, its encodings (the ways its values are written, part 4) and its **statistics** (min, max, number of nulls).

Think of a book of tables. Each chapter (row group) covers some thousands of rows; inside a chapter each column has its own section (column chunk), printed on pages; and at the back there is an index (the footer) that says on which page each section starts and what the smallest and largest number in it is. You never read the book from the front: you open the index first.

The real month (`open_parquet.py`, practice step 2): **110,439,634 bytes**, **7,696,617 rows**, **19 columns**, and only **one row group**, holding every ride. Before compression its data takes 201.0 MB; in the file, 110.4 MB.

### 2. The footer, and why it is at the end

A reader opens a Parquet file from the end. The last 8 bytes of our month, in hexadecimal:

```
5c 28 00 00 50 41 52 31
```

- `50 41 52 31` are the letters `PAR1` (the **magic bytes**, the same 4 letters as at the start; a reader checks both to know that the file is complete and really Parquet).
- `5c 28 00 00` is a whole number in **little-endian** order (the smallest byte first): 0x0000285c = 2 × 4,096 + 8 × 256 + 5 × 16 + 12 = **10,332**. That is the length of the footer.

So the footer is the 10,332 bytes right before those last 8: bytes 110,429,294 to 110,439,625. Read it as "footer start = file size − 8 − footer length": 110,439,634 − 8 − 10,332 = 110,429,294. A reader needs two small reads (the last 8 bytes, then the footer) to know everything about a file of any size. On cloud storage, where every read is a request over the network, that matters.

The footer is written in **Thrift** (a library from Facebook that turns records into bytes), in its "compact" form, where every field is written with a small number instead of its name: field 3 of the file metadata is the number of rows, field 4 the list of row groups, field 6 the name of the program that wrote the file. Our own decoder (`parquet_bytes.py`, about 230 lines with its comments) read the footer by hand and found exactly what pyarrow reports: format version 1, 7,696,617 rows, 1 row group, 20 schema elements (a root plus 19 columns), written by `parquet-cpp-arrow version 7.0.0` (pyarrow 7, early 2022), and two extra keys: `pandas` and `ARROW:schema`, notes that let pandas and pyarrow restore their own types exactly (for example a time zone).

**Why at the end?** The writer does not know where each column chunk will start, how long it will be, or what its min and max are, until it has written the data. With the footer at the end, it can write in one pass, from the first row to the last, keeping only the summaries in memory, and add the footer when it closes the file. The price: a file is unreadable until the footer is written (a writer that crashes halfway leaves a file without one), and a file cannot be appended to ('File formats'). It is why the lake's loads write a temporary file and rename it ('Idempotency: safe to run twice').

### 3. Row groups and column chunks

The column chunks of our one row group (the full table is in practice step 2; MB = 1,000,000 bytes):

| Column | Codec | MB in the file | MB before the codec | Pages |
|---|---|---|---|---|
| VendorID | GZIP | 1.0 | 1.9 | 1 dictionary + 3 data |
| tpep_pickup_datetime | GZIP | 26.4 | 60.5 | 1 dictionary + 1 data (dictionary codes) + 56 data (plain) |
| store_and_fwd_flag | GZIP | 0.1 | 0.1 | 1 dictionary + 2 data |
| trip_distance | GZIP | 10.5 | 12.0 | 1 dictionary + 13 data |
| fare_amount | GZIP | 7.8 | 12.4 | 1 dictionary + 13 data |
| tolls_amount | GZIP | 0.7 | 3.6 | 1 dictionary + 10 data |

The two time columns take half of the file. `tolls_amount` shrinks five times under gzip (almost every ride pays 0), `trip_distance` hardly at all (1.1 times: distances are all different).

**How big should a row group be?** It is a trade-off, and the writer decides:

- **One giant row group** (our month) gives a parallel reader one piece only ('File formats'), and a filter can skip nothing inside it: the min and max of a whole month say almost nothing (part 5). 'Files bigger than memory' also paid for it in memory: pyarrow fetched the block ahead and peaked at 422 MB.
- **Tiny row groups** mean many footer entries and many small reads, and each column chunk compresses worse.
- The Parquet documentation recommends "large row groups (512MB - 1GB)", written for Hadoop's big storage blocks. pyarrow 27 cuts at **1,048,576 rows** by default (`row_group_size`): the month written today with the defaults gets 8 row groups. In practice step 3 we use 250,000 rides per group (31 groups of about 3.4 MB) to see skipping on a file of only 110 MB.

### 4. Pages, encodings and the dictionary

Inside a column chunk, the values are **encoded** (written in a compact form) and then **compressed** with the codec, page by page. The encodings that matter:

- **PLAIN:** values one after another as they are: a whole number of 64 bits in 8 bytes, a double in 8 bytes, a text as 4 bytes of length followed by its bytes.
- **Dictionary encoding:** a **dictionary page** at the start of the chunk lists each different value once; the data pages then hold, for every row, a small whole number, its **code** (its position in the dictionary).
- **Run-length encoding (RLE):** a **run** is a stretch of equal values one after another; RLE stores each run as "this value, so many times". `[2, 2, 2, 2, 1]` becomes "2 four times, 1 once". Parquet uses a mix called the **RLE / bit-packing hybrid**: long runs as (count, value), short stretches **bit-packed** (each number in as few bits as it needs, packed tightly). It is used for the dictionary codes and for the levels of part 7.

A tiny made-up file, written without a codec so that we can read its bytes (practice step 2, part 8 of the script), shows both:

```
vendor written:    [1, 1, 2, 2, 2, 2, 1, 2]
dictionary page:   [1, 2]  (16 bytes)
data page codes:   [0, 0, 1, 1, 1, 1, 0, 1]  (bit width 1, 5 bytes in all)
decoded back:      [1, 1, 2, 2, 2, 2, 1, 2]
```

Eight values of 8 bytes would be 64 bytes PLAIN. The dictionary takes 16 bytes, and the eight codes take one bit each.

**How many bits per code?** With d different values, a code needs b bits, where b is the smallest whole number with 2^b ≥ d. Read it as "two to the power b must reach the number of different values". Worked: the month's fares have **6,475** different values (the size of their dictionary page); 2^12 = 4,096 is too few, 2^13 = 8,192 is enough, so b = **13 bits** per ride instead of 64 bits for a double, about 5 times smaller before any codec. `VendorID` has 4 different values and needs 2 bits; `store_and_fwd_flag` has two (`N`, `Y`) and needs 1.

**When the dictionary gives up.** A dictionary helps only when values repeat. The pickup time has 2,247,188 different values in the month, a new second almost every ride. The writer has a limit for the dictionary page (1 MB in pyarrow, `dictionary_pagesize_limit`), and our file shows what happens at the limit:

| Page | Type | Encoding | Values | Bytes before the codec |
|---|---|---|---|---|
| 0 | dictionary | dictionary | 131,463 | 1,051,704 |
| 1 | data | dictionary codes | 364,544 | 820,915 |
| 2 to 56 | data | PLAIN | 131,072 each | 1,048,584 each |
| 57 | data | PLAIN | 123,113 | 984,912 |

The dictionary filled up after 131,463 different times (131,463 × 8 bytes = 1,051,704 bytes, a little over 1 MB = 1,048,576 bytes). The writer then **fell back to PLAIN**: it kept the dictionary for the first 364,544 rides, and wrote the remaining 7.3 million as plain 8-byte numbers, in 56 pages of about 1 MB. This is why the footer lists the encodings of the pickup chunk as `PLAIN_DICTIONARY/PLAIN/RLE/PLAIN`: a reader must be ready for both. Today's pyarrow does the same: written with version 27, the first million rides got 19 pages of dictionary codes and then 32 plain pages for the pickup time.

**What changed since 2022.** We rewrote the first million rides with pyarrow 27 and its defaults (part 7 of the script): pages of **version 2** (`data_page_version="2.0"`, whose header also counts the nulls and keeps the levels uncompressed), at most **20,000 values per page** (`max_rows_per_page`, so 50 pages for a million rides) or 1 MB (`data_page_size`), the dictionary encoding named `RLE_DICTIONARY` instead of the older `PLAIN_DICTIONARY`, codec snappy instead of gzip.

**Then the codec.** After encoding, each page is compressed on its own with the chunk's codec (gzip in our 2019 file). Encoding and compression work together: the codes of a sorted or repetitive column form long runs, which compress to almost nothing.

### 5. Statistics: min, max and nulls

For every column chunk the footer keeps **statistics**: the smallest value (min), the largest (max), and the number of nulls (missing values). Some of ours:

| Column | min | max | nulls |
|---|---|---|---|
| tpep_pickup_datetime | 2001-02-02 14:55:07 | 2088-01-24 00:25:39 | 0 |
| passenger_count | -0.0 | 9.0 | 28,672 |
| fare_amount | -362.0 | 623,259.86 | 0 |
| congestion_surcharge | -0.0 | 2.5 | 4,884,887 |
| airport_fee | (none: the column is all null) | | |

A reader with a filter uses them to **skip** a row group without reading it. For a filter "low ≤ value < high" (low included, high not, like a day from midnight to the next midnight):

> skip a group when **max < low** or **min ≥ high**; otherwise read it.

Read it as "skip when the whole group lies before the range, or the whole group lies after it". Worked, with a group of the sorted copy from practice step 3 (min 2019-01-16 16:16:26, max 2019-01-17 14:37:14) and the filter "15 January" (low = 2019-01-15 00:00, high = 2019-01-16 00:00): min ≥ high, so the group is skipped. The group before it (min 2019-01-15 17:35:49, max 2019-01-16 16:16:25) is neither all before nor all after: it must be read. Statistics say "maybe" or "surely not", never "surely yes".

**Where statistics stop helping.** We found five limits on real files:

- **One wrong value widens the range.** The month's single row group spans 2001 to 2088 because of a few broken rides. Every day between those years "may" be in it. One row group with a wide range is never skipped.
- **Unsorted data.** If the rides of every day are spread over every row group, each group's range covers the whole month, and nothing can be skipped (copy c in practice step 3: 31 of 31 groups read).
- **Text compares byte by byte.** Written as texts, `"10"`, `"9"` and `"100"` got min `"10"` and max `"9"`, because the character `9` comes after `1`. Store numbers as numbers.
- **Long texts get no statistics.** pyarrow 27 kept min and max for a text of 4,096 bytes and wrote none at all for a text of 4,097 bytes, to keep the footer small.
- **Equality on values that are everywhere.** "Fare = 12.50" falls inside the range of every row group, so nothing is skipped even if only 10 rides match. For such questions a writer can add a **Bloom filter** per column chunk (a small bit pattern that answers "surely not here" or "maybe here" for one exact value; `bloom_filter_options` in pyarrow 27 wrote one of 528 bytes for the pickup zones of 100,000 rides, told to expect 300 different values).

**Page statistics and the page index.** Statistics can also exist per page. Our 2019 file keeps a min and max in every page header. pyarrow 27 still does so by default; with `write_page_index=True` it moves them out of the headers into a **page index**, one compact list per column chunk near the footer, so that a reader can find the pages it needs without reading every header. Its documentation adds that "the page index is not yet used on the read side by PyArrow"; other readers can use it to skip pages inside a row group that must be read.

### 6. Predicate pushdown and projection, measured

Two ways for a reader to read less, both decided before any data is read:

- **Projection** (also **column pruning**): read only the columns the question names. The footer says where each column chunk is; the others are never touched. This is what 'File formats' measured: 1.4 MB of 18.5 MB for one column.
- **Predicate pushdown:** a **predicate** is a condition on the rows ("pickup time on 15 January"); pushdown means handing it to the file reader, which compares it with the statistics and skips the row groups that cannot match ('Indexes and query plans' met the word for a database planner). In pyarrow it is the `filters=` argument of `pq.read_table`.

We wrote the month four times, all with zstd, and asked each copy for the pickup time and fare of the rides of 15 January (`skipping.py`, practice step 3). Every copy gave the same answer: 267,370 rides. Medians of 7 timed runs, then the median of three script runs; "MB read" counts the bytes the program asked from the file:

| Copy | Size (MB) | Row groups read | MB read | Time (ms) |
|---|---|---|---|---|
| a. downloaded order, 1 row group | 113.9 | 1 of 1 | 35.5 | 176.0 |
| b. downloaded order, 31 row groups | 108.9 | 15 of 31 | 16.8 | 55.9 |
| c. shuffled, 31 row groups | 168.2 | 31 of 31 | 63.1 | 163.4 |
| d. sorted by pickup time, 31 row groups | 104.1 | **2 of 31** | **1.9** | **13.0** |
| the downloaded file (gzip, 1 row group) | 110.4 | 1 of 1 | 34.2 | 300.2 |
| d, read whole, then filtered (no pushdown) | | 31 of 31 | 29.8 | 119.9 |

What to see:

- **Row groups alone do not help; order does.** The shuffled copy has 31 row groups like the sorted one, but every group holds rides from the whole month, so its statistics skip nothing, and it is the biggest file too (random order breaks the runs that encoding and compression feed on). The downloaded order is half sorted: the rides come roughly in time order with strays, so 15 of 31 groups "may" hold the 15th.
- **Sorted + pushdown:** 2 groups of 31, **19 times fewer bytes** (35.5 ÷ 1.9) and **13.5 times faster** (176.0 ÷ 13.0) than one row group; against reading the same sorted file whole and filtering afterwards, 16 times fewer bytes (29.8 ÷ 1.9) and 9 times faster (119.9 ÷ 13.0). This is the lesson of 'Indexes and query plans' about order on disk, for files.
- **Projection on top:** the same filter on copy d with all 19 columns read 6.7 MB in 61.8 ms, against 1.9 MB in 13.5 ms with two columns.
- **The codec matters less than the layout:** the downloaded file (gzip) and copy a (zstd) read almost the same bytes; gzip only made the reading slower.

**Partitions skip whole files.** The lake keeps one folder per day (`day=2018-08-01`, 'Idempotency: safe to run twice'). A reader asked for one day opens only that folder, before reading any footer: **partition pruning** at the level of files. Sorting and row groups then work inside each file. DuckDB, which 'Row store or column store?' uses, does both kinds of skipping on its own.

### 7. Types: what the bytes are, and what they mean

Parquet separates two ideas. The **physical type** says how the bytes are stored, and there are only a few: `BOOLEAN`, `INT32`, `INT64`, `FLOAT`, `DOUBLE`, `BYTE_ARRAY` (bytes of any length) and `FIXED_LEN_BYTE_ARRAY` (bytes of a fixed length). The **logical type** is a note on top that says what the bytes mean. Our made-up table of types (part 9 of the script):

| Column | Physical type | Logical type | Read back as | The number stored |
|---|---|---|---|---|
| day `2018-08-01` | INT32 | Date | date32 | 17744 (days since 1970-01-01) |
| pickup `2019-01-15 08:30` | INT64 | Timestamp(unit=microseconds, UTC=false) | timestamp[us] | 1547541000000000 |
| the same in nanoseconds | INT64 | Timestamp(unit=nanoseconds, UTC=false) | timestamp[ns] | 1547541000000000000 |
| 13:30 in New York | INT64 | Timestamp(unit=microseconds, UTC=true) | timestamp[us, tz=America/New_York] | 1547559000000000 (18:30 UTC) |
| price `12.50`, decimal(10, 2) | FIXED_LEN_BYTE_ARRAY(5) | Decimal(precision=10, scale=2) | decimal128(10, 2) | 5 bytes |
| the same, `store_decimal_as_integer=True` | INT64 | Decimal(precision=10, scale=2) | decimal128(10, 2) | 1250 |
| passengers, int8 | INT32 | Int(bitWidth=8, isSigned=true) | int8 | 1 |
| zone name | BYTE_ARRAY | String | string | the bytes of the text in UTF-8 (the usual way to write text as bytes) |

- **A timestamp is a whole number with a unit**: microseconds since midnight of 1 January 1970. Worked: 1,547,541,000,000,000 µs (microseconds, millionths of a second) ÷ 1,000,000 = 1,547,541,000 seconds = 17,911 days and 30,600 seconds, which is 2019-01-15 at 08:30. The note `UTC=false` means a wall-clock reading without a zone, like the shop's times and the taxi times; `UTC=true` means a moment stored in UTC, like PostgreSQL's `timestamptz` ('Time, dates and missing days'): the New York reading 13:30 was stored as 18:30 UTC, and the zone name itself is kept only in pyarrow's `ARROW:schema` note. Old files of Spark and Impala (two big-data engines) store times as `INT96`, a 12-byte type that is now deprecated (pyarrow writes it only with `use_deprecated_int96_timestamps=True`).
- **A decimal is a whole number with a scale**: 12.50 with scale 2 is stored as 1250, and read as 1250 ÷ 10² = 12.50. That keeps money exact, as `Decimal` did in 'A small pipeline: read, check, write'. pyarrow stores it as fixed-length bytes by default; with `store_decimal_as_integer=True` as INT32 or INT64 when the digits fit, which readers handle faster.
- **Small whole numbers** (int8, int16) are stored as INT32 with a note; the encodings make them small anyway.
- **Types through pandas** (pandas 3.1 on our server): `pd.read_parquet` turns int64, double, timestamp and string columns into pandas' int64, float64, datetime64 and str. Two traps: a whole-number column **with nulls** comes back as float64 (pandas' classic int64 has no null; `dtype_backend="pyarrow"` keeps it whole), and a dictionary-encoded Arrow column comes back as `category`. A CSV file would have lost the types altogether ('File formats').

### 8. Missing values and lists: Dremel's levels

Parquet comes from the paper of this phase, Google's Dremel (2010). Dremel stores even nested records (records with lists and records inside them) as plain columns, with no copying, by writing two small numbers next to each value. This is called **column striping**.

**Definition levels: where the nulls are.** A **null** is stored nowhere among the values. Instead, each row of an **optional** column (one that may be null) gets a **definition level**: 1 when the value is there, 0 when it is null. The tip column of the tiny file:

```
tip written:       [1.65, None, 0.0, None, None, 2.0, 1.0, None]
definition levels: [1, 0, 1, 0, 0, 1, 1, 0]  (header says 4 nulls)
values stored:     [1.65, 0.0, 2.0, 1.0]  (nulls take no room among the values)
```

The levels take one bit each and are RLE / bit-packed. A column that is mostly null, like the month's `congestion_surcharge` (4,884,887 nulls of 7,696,617), costs almost nothing. A **required** column (never null) has no levels at all. Note that 0.0 is a value, not a null.

**Repetition levels: where a list starts.** A column of lists, such as the made-up extras of four rides, is stored as one column of all the items. In the schema it is a path of three parts: `extras` (optional: a ride may have no list), `list` (repeated: the list's entries), `element` (optional: one entry may be null). Each stored item gets a **repetition level**: 0 = "this item starts a new row", 1 = "this item continues the list of the row before". The definition level now counts how far down the path the value exists:

```
extras written:    [['toll', 'airport'], [], None, ['night', None]]
column path:       extras.list.element, max repetition level 1, max definition level 3
repetition levels: [0, 1, 0, 0, 0, 1]
definition levels: [3, 3, 1, 0, 3, 2]
values stored:     ['toll', 'airport', 'night']
```

Read it item by item: `toll` (new row, fully present: 0, 3); `airport` (same list: 1, 3); `[]` (new row, the list exists but is empty: 0, 1); `None` (new row, no list at all: 0, 0); `night` (new row: 0, 3); and a null entry inside the last list (same list, entry exists but is null: 1, 2). Six pairs of small numbers describe exactly the four rows, with only three texts stored.

Compare 'Get data from an API': flattening the orders copied each order's fields onto every item row, and orders with an empty item list vanished. Dremel's levels keep the nesting, the empty list and the missing list, without copying anything.

### Key terms

| Term | Meaning |
|---|---|
| **Magic bytes** | The 4 letters `PAR1` at the start and the end of every Parquet file, which say what the file is and that it is complete |
| **Footer (file metadata)** | The map at the end of a Parquet file: schema, row groups, and for every column chunk its position, size, codec, encodings and statistics |
| **Footer length** | The 4 bytes before the final `PAR1`: how long the footer is, so a reader can find its start |
| **Row group** | A block of rows inside a Parquet file, stored column by column; the unit that is read in parallel and the unit that can be skipped |
| **Column chunk** | The values of one column inside one row group, stored together |
| **Page** | A piece of a column chunk (about 1 MB or 20,000 values), decompressed and decoded at once; it starts with a page header |
| **Dictionary page** | The first page of a dictionary-encoded column chunk: each different value once |
| **Encoding** | How values are written before compression: PLAIN, dictionary, run-length, bit-packing |
| **Dictionary encoding** | Storing the different values once and a small code per row (its position in the dictionary) |
| **Dictionary fallback** | When the dictionary grows past its limit (1 MB in pyarrow), the writer writes the rest of the chunk PLAIN |
| **Run-length encoding (RLE)** | Storing a run of equal values as the value and how many times it repeats |
| **Bit-packing** | Storing small whole numbers in as few bits as they need, packed tightly |
| **Statistics (min/max)** | The smallest and largest value and the number of nulls of a column chunk (or page), kept in the footer |
| **Predicate pushdown** | Handing a filter to the file reader, which skips the row groups whose statistics prove that no row can match |
| **Projection (column pruning)** | Reading only the columns a question names |
| **Partition pruning** | Skipping whole files or folders by a value in their path, such as `day=2018-08-01` |
| **Bloom filter** | A small bit pattern per column chunk that answers "surely not here" or "maybe here" for one exact value |
| **Page index** | Per-page min/max and positions, kept together near the footer, so a reader can skip pages inside a row group |
| **Physical type** | How the bytes of a value are stored: BOOLEAN, INT32, INT64, FLOAT, DOUBLE, BYTE_ARRAY, FIXED_LEN_BYTE_ARRAY |
| **Logical type** | What the bytes mean: Date, Timestamp with a unit, Decimal with a scale, String |
| **Definition level** | A small number per value: how much of it is present (0 = null); nulls take no room among the values |
| **Repetition level** | A small number per value of a list column: 0 = it starts a new row, more = it continues a list |
| **Column striping** | Dremel's way to store nested records as plain columns plus definition and repetition levels |
| **Thrift (compact protocol)** | The way Parquet writes its footer and page headers: fields numbered instead of named, whole numbers in as few bytes as they need (varints) |

### Common mistakes

- Writing a whole month or year into one row group: no skipping, one piece for parallel readers, and a reader that buffers the whole block (the downloaded rides).
- Thinking that row groups alone make filters fast: unsorted data gives every group the full range (the shuffled copy read 31 of 31).
- Sorting by a column nobody filters on, or not sorting at all, then wondering why pushdown does nothing.
- Reading a whole file and filtering afterwards in pandas, instead of passing `filters=` (or the WHERE clause) to the reader: 29.8 MB instead of 1.9 MB.
- Asking for all columns "in case they are needed": every extra column is read from every kept row group.
- Expecting min/max to help an equality filter on a value that is spread everywhere; that needs sorting, partitioning or a Bloom filter.
- Storing numbers as text: their min/max compare byte by byte, and `"9"` is bigger than `"10"`.
- Assuming every column is dictionary-encoded: columns with many different values fall back to PLAIN.
- Forgetting the unit of a timestamp (micro- or nanoseconds), or whether it is UTC, when files from two writers are combined.
- Storing money as double instead of decimal.
- Reading a half-written Parquet file: without its footer it cannot be read at all; write to a temporary name and rename.
- Trusting pandas' types blindly: a whole-number column with nulls comes back as float64.

### Read more

- Apache Parquet docs: [*File Format*](https://parquet.apache.org/docs/file-format/) (the layout with row groups, column chunks, pages and footer), [*Metadata*](https://parquet.apache.org/docs/file-format/metadata/), [*Encodings*](https://parquet.apache.org/docs/file-format/data-pages/encodings/) (PLAIN, dictionary, the RLE / bit-packing hybrid), [*Page Index*](https://parquet.apache.org/docs/file-format/pageindex/), [*Bloom Filter*](https://parquet.apache.org/docs/file-format/bloomfilter/), [*Nested Encoding*](https://parquet.apache.org/docs/file-format/nestedencoding/) (definition and repetition levels), [*Types*](https://parquet.apache.org/docs/file-format/types/) and [*Configurations*](https://parquet.apache.org/docs/file-format/configurations/) (row group and page sizes).
- parquet-format on GitHub: [*LogicalTypes.md*](https://github.com/apache/parquet-format/blob/master/LogicalTypes.md) (timestamps, decimals, lists) and [*Encodings.md*](https://github.com/apache/parquet-format/blob/master/Encodings.md).
- pyarrow docs: [*ParquetFile*](https://arrow.apache.org/docs/python/generated/pyarrow.parquet.ParquetFile.html) (`metadata`, `iter_batches`), [*read_table*](https://arrow.apache.org/docs/python/generated/pyarrow.parquet.read_table.html) (`columns`, `filters`) and [*write_table*](https://arrow.apache.org/docs/python/generated/pyarrow.parquet.write_table.html) (`row_group_size`, `use_dictionary`, `write_page_index`, `sorting_columns`, `store_decimal_as_integer`, `bloom_filter_options`).
- The paper of this phase: Sergey Melnik, Andrey Gubarev, Jing Jing Long, Geoffrey Romer, Shiva Shivakumar, Matt Tolton and Theo Vassilakis, [*Dremel: Interactive Analysis of Web-Scale Datasets*](https://research.google/pubs/dremel-interactive-analysis-of-web-scale-datasets-2/) (VLDB 2010). Section 4 explains column striping with repetition and definition levels, with the example of a nested Document record.

## Practice

Everything runs in one **terminal** (the text window where you type commands), in the project folder: `cd ~/orbit`. No database, no graphics card and no internet are needed. The scripts read the rides file `data/raw/taxi/yellow_tripdata_2019-01.parquet` (if it is missing, 'Files bigger than memory' shows how to download it) and write their trial files into `data/labs/087-inside-a-parquet-file/` (`data/` is in `.gitignore`, so they never reach git).

This is a **Scratch** iteration that opens something up instead of building it, so it adds nothing to `src/scratch/` (the project's library of ideas built by hand). The scripts that open the file are in [`labs/087-inside-a-parquet-file/`](../../labs/087-inside-a-parquet-file/), with our numbers in [`results.md`](../../labs/087-inside-a-parquet-file/results.md); your task, the encodings and the skipping rule written by hand, is in [`gym/087-inside-a-parquet-file/`](../../gym/087-inside-a-parquet-file/) (the folder of tasks to solve). The solution is in [Answers: practice](#answers-practice); try for the full time before you look.

### 1. The two ends of the file (1 min)

```bash
head -c 4 data/raw/taxi/yellow_tripdata_2019-01.parquet; echo
xxd -s -8 data/raw/taxi/yellow_tripdata_2019-01.parquet
```

- `head -c 4` prints the first 4 bytes: `PAR1`. `echo` adds a line break.
- `xxd` prints bytes as hexadecimal digits with the readable characters on the right; `-s -8` starts 8 bytes before the end. You see `5c28 0000 5041 5231  \(..PAR1`: the footer length 10,332 (little-endian), then `PAR1`.

### 2. Open every part of the month (3 min)

[`open_parquet.py`](../../labs/087-inside-a-parquet-file/open_parquet.py) prints the file part by part, as Markdown tables (tables written as text with `|` between the cells; about 2 seconds):

```bash
uv run python labs/087-inside-a-parquet-file/open_parquet.py
```

It prints ten parts, each with a title `=== N. ... ===`. Read them with the theory next to you:

- **Parts 1 and 2:** the two ends, and the footer decoded by our own code against pyarrow's `ParquetFile(...).metadata` (the same seven facts in both columns).
- **Part 3:** the schema, with the physical and the logical type of every column. `airport_fee` is `INT32` with the logical type `Null`: a column that is empty in all of 2019.
- **Part 4:** the row group (one), and for every column chunk its codec, its encodings as the footer lists them, its size before and after gzip, and its pages, counted by reading every page header with our own code.
- **Part 5:** the statistics of every column chunk (`metadata.row_group(0).column(j).statistics`).
- **Part 6:** the pages of the pickup time: the full dictionary and the fall back to PLAIN.
- **Part 7:** the first million rides written by pyarrow 27 with its defaults, and with `write_page_index=True`.
- **Part 8:** the tiny made-up file decoded byte by byte: dictionary and codes, definition levels, repetition levels.
- **Parts 9 and 10:** the table of types, and the limits of statistics (the 87-year range, texts compared byte by byte, the text of 4,097 bytes without statistics).

Then open the two files and look at:

- [`parquet_bytes.py`](../../labs/087-inside-a-parquet-file/parquet_bytes.py), the helper: `read_footer()` (the last 8 bytes, then the footer), `read_struct()` (Thrift's compact records: a byte per field with its number and kind), `page_headers()` (header, jump over the page, next header), `decode_rle_hybrid()` (the runs of part 4 of the theory). You do not need to follow every line of `read_value()`; the point is that a Parquet file is not magic: a couple of hundred lines with comments read its map.
- `part8_tiny_file_by_hand()` in `open_parquet.py`: where the levels end and the values begin in a page of version 2 (the header gives the byte lengths of the repetition and definition levels).

### 3. Skip row groups, and measure it (2 min)

[`skipping.py`](../../labs/087-inside-a-parquet-file/skipping.py) writes the month four times (a: downloaded order, 1 row group; b: downloaded order, 31 row groups; c: shuffled; d: sorted by pickup time) and asks each for the rides of 15 January. It takes about 30 seconds and needs about 3.6 GB of memory at its peak; `--runs 3` makes it a little quicker:

```bash
uv run python labs/087-inside-a-parquet-file/skipping.py --runs 3
```

Our full run (`uv run python labs/087-inside-a-parquet-file/skipping.py`, 7 timed runs per number, medians of three runs) is the table of theory part 6. Your times will differ a little; the row groups and the bytes read must be the same. Look at:

- The first table: the min and max pickup time of some row groups of copy d. Group 0 starts in 2001 and group 30 ends in 2088: the broken rides land at the two ends once the file is sorted, and spoil only those two groups.
- `groups_that_may_match()`: the skip rule of theory part 5, on the footer; and `groups_pyarrow_keeps()`, which asks pyarrow itself (`fragment.split_by_row_group(filter=...)` keeps only the row groups whose statistics allow a match). The two counts agree for every copy.
- `pq.read_table(path, columns=two_columns, filters=filters)`: projection (`columns`) and predicate pushdown (`filters`) in one call.
- `sorting_columns`: a note "sorted by column 1" in the footer of copy d. The writer does not sort and does not check; we sorted before writing.

### 4. Write the encodings and the skip rule by hand (4 min)

Open [`gym/087-inside-a-parquet-file/task.py`](../../gym/087-inside-a-parquet-file/task.py). Its top explains every word. Six gaps, marked `# YOUR CODE`:

1. **`rle_encode()`**: walk the values; extend the last run when the value repeats, start a new run otherwise. `[2, 2, 2, 1, 1, 2]` gives `[(2, 3), (1, 2), (2, 1)]`.
2. **`rle_decode()`**: repeat each value its number of times.
3. **`dictionary_encode()`**: the dictionary in the order values first appear, and a code per row. Keep a dict from value to position, so that each lookup is fast.
4. **`dictionary_decode()`**: look up every code.
5. **`definition_levels()`**: 1 or 0 per row, and the values that are not `None` (`is None`, because a tip of 0.0 is a value).
6. **`groups_to_read()`**: the positions of the row groups that the filter `low <= value < high` cannot skip (theory part 5).

Run the tests (**pytest** is the tool that runs tests and reports which ones fail):

```bash
uv run pytest gym/087-inside-a-parquet-file
```

Before you write anything, 14 of the 17 tests fail (the three that pass expect an empty answer). The tests compare your RLE with pyarrow's own run-end encoding (`pyarrow.compute.run_end_encode`, which stores where each run ends) on 200 random lists, your dictionary with `pyarrow.compute.dictionary_encode`, and your skip rule with the row groups that pyarrow keeps on real Parquet files written into a temporary folder, sorted and shuffled. When you see `17 passed`, run the file itself:

```bash
uv run python gym/087-inside-a-parquet-file/task.py
```

It prints your functions on a few made-up rides and, because step 3 wrote the sorted copy, the row groups of January that your `groups_to_read()` keeps for 15 January: `[13, 14]`, the same two that pyarrow read.

### 5. Clean up

The two scripts leave about 0.5 GB of trial files. Delete them when you have looked at them:

```bash
du -sh data/labs/087-inside-a-parquet-file    # how much disk they take
rm -r data/labs/087-inside-a-parquet-file
```

### What you built

- A script that opens a real Parquet file and prints all its parts, with a footer and page header reader of our own as a check on pyarrow: [`labs/087-inside-a-parquet-file/open_parquet.py`](../../labs/087-inside-a-parquet-file/open_parquet.py) and [`parquet_bytes.py`](../../labs/087-inside-a-parquet-file/parquet_bytes.py)
- A measurement of row group skipping and projection on the month, with four layouts: [`labs/087-inside-a-parquet-file/skipping.py`](../../labs/087-inside-a-parquet-file/skipping.py), numbers in [`results.md`](../../labs/087-inside-a-parquet-file/results.md)
- Run-length and dictionary encoding, definition levels and the skip rule, written by hand and checked against pyarrow: [`gym/087-inside-a-parquet-file/task.py`](../../gym/087-inside-a-parquet-file/task.py)
- The rule for Orbit's lake: write rides sorted by pickup time, in row groups of a sensible size (not one per month), with zstd, and read them with `columns=` and `filters=`

**For the assistant:** this page changes no product code. When later iterations of this phase write rides or orders as Parquet, they should sort by the column people filter on (the pickup or purchase time), keep pyarrow's default row group size or set one on purpose (never one group per month), and read with `columns=` and `filters=`; quote this page's numbers (1.9 MB and 13.0 ms against 35.5 MB and 176.0 ms) when they explain why.

## Quiz after

These questions are about what you built and saw. Write your answer on the **Your answer** line under each question. Answer all 10 first, and only then check them in [Answers: quiz after](#answers-quiz-after) at the end of this page.

Reminder: a **row group** is a block of rows in a Parquet file; a **column chunk** is one column's values inside a row group; a **page** is a piece of a column chunk; the **footer** is the map at the end of the file; **statistics** are the min, max and number of nulls kept for each column chunk.

**1.** The last 8 bytes of the rides file are `5c 28 00 00 50 41 52 31`. What do they say?

- A. The file has 10,332 rows
- B. The file was written on day 10,332 after 1970
- C. The file is compressed with gzip
- D. The footer is 10,332 bytes long (`5c 28 00 00` read with the smallest byte first), and the file ends with `PAR1`

**Your answer:**

**2.** The downloaded month has one row group, whose pickup times go from 2001-02-02 to 2088-01-24. Asked for the rides of 15 January (two columns), what could the reader skip?

- A. Every page that does not hold the 15th
- B. All row groups but the one of the 15th
- C. No row group: the single group's range contains the 15th, so it read both column chunks whole (34.2 MB)
- D. The whole file: the 15th is not in its range

**Your answer:**

**3.** The sorted copy read 2 row groups of 31 for the 15th, the shuffled copy 31 of 31, although both have 31 row groups. Why?

- A. The shuffled copy was compressed with gzip
- B. In the shuffled copy every row group holds rides from the whole month, so each group's min and max span the month and none can be skipped; sorted, each group covers about one day, and only two touch the 15th
- C. pyarrow does not read statistics of shuffled files
- D. The shuffled copy has fewer rows per group

**Your answer:**

**4.** The pickup time column of the downloaded file has one dictionary page of 131,463 values, one page of dictionary codes, and then 56 PLAIN pages. Why?

- A. The dictionary reached the writer's limit of about 1 MB (131,463 times of 8 bytes), because almost every ride has a new pickup time, so the writer wrote the rest of the column PLAIN
- B. PLAIN is faster to read, so the writer switched to it
- C. The PLAIN pages hold the broken rides
- D. Each page holds the rides of one day

**Your answer:**

**5.** The tiny file's tips `[1.65, None, 0.0, None, None, 2.0, 1.0, None]` were written without a codec. What did the page hold?

- A. The definition levels `[1, 0, 1, 0, 0, 1, 1, 0]` and only the four values `[1.65, 0.0, 2.0, 1.0]`: nulls take no room among the values
- B. Eight values, with 0.0 written for each null
- C. Eight values, with a special NaN number for each null
- D. Four values, and the 0.0 counted as a null

**Your answer:**

**6.** The pickup time `2019-01-15 08:30` is stored as the INT64 number 1547541000000000, with the logical type `Timestamp(unit=microseconds, UTC=false)`. What does the number mean?

- A. The time as text without the separators
- B. Seconds since the year 0
- C. Microseconds since midnight of 1 January 1970, a wall-clock reading with no time zone
- D. Microseconds since midnight of 1 January 1970, always in UTC

**Your answer:**

**7.** With the same filter on the sorted copy, asking for 2 columns read 1.9 MB, and asking for all 19 columns 6.7 MB. What is reading only the named columns called, and why does it save bytes?

- A. Predicate pushdown: the filter removes columns
- B. Projection: the footer says where each column chunk starts, so the reader fetches only the chunks of the named columns in the row groups it keeps
- C. Compression: unread columns are compressed more
- D. Partition pruning: each column is a separate file

**Your answer:**

**8.** The texts `"10"`, `"9"` and `"100"` written to a Parquet column got min `"10"` and max `"9"`. Why?

- A. pyarrow keeps only the first and the last value
- B. The statistics are wrong for short texts
- C. Texts are compared character by character, and `9` comes after `1`; to get number order, store numbers as numbers
- D. The column was sorted backwards

**Your answer:**

**9.** The made-up column `extras = [['toll', 'airport'], [], None, ['night', None]]` was stored with repetition levels `[0, 1, 0, 0, 0, 1]`. What does a repetition level of 0 mean?

- A. The value is null
- B. The item starts a new row; a 1 means it continues the list of the row before
- C. The list is empty
- D. The value is the first in the file

**Your answer:**

**10.** Reading the two columns of the sorted copy whole and filtering afterwards read 29.8 MB in 119.9 ms; passing `filters=` to `pq.read_table` read 1.9 MB in 13.0 ms, with the same 267,370 rides. What made the difference?

- A. `filters=` used more threads
- B. `filters=` read a cached copy of the answer
- C. `filters=` decompressed the file faster
- D. Predicate pushdown: the reader compared the filter with each row group's min and max in the footer and read only the 2 row groups that could match

**Your answer:**

**Done?** Check yourself in [Answers: quiz after](#answers-quiz-after).

## Interview questions

After this iteration you can answer these. Pick two, say your answer out loud in under 2 minutes, then compare with the [model answers](#answers-interview-questions) at the end of this page.

A few words appear in almost every question:

- **Row group / column chunk / page:** a block of rows in a Parquet file / one column's values inside it / a piece of that, decompressed at once.
- **Footer:** the map at the end of the file, with the schema and the statistics.
- **Statistics:** the min, max and number of nulls of each column chunk.
- **Predicate pushdown / projection:** skipping row groups by their statistics / reading only the named columns.

### Data engineering

**1. What is inside a Parquet file, and why is reading it fast?**

*Think from the outside in: magic bytes, footer, row groups, column chunks, pages. Then the three ways it reads less: columns, encodings, statistics.*

**2. Explain predicate pushdown and column pruning in Parquet. When does pushdown not help?**

*Think of min and max per row group, the skip rule, sorted against unsorted data, and the limits you saw.*

**3. How does Parquet store data types? How do they map to pyarrow and pandas?**

*Think of physical and logical types, timestamps with a unit and UTC, decimals with a scale, strings, nulls, and what pandas does with a whole-number column that has nulls.*

**4. You must store a year of rides as Parquet for queries by time. How do you write the files?**

*Think of partitions by day, sorting, row group and file size, the codec, and what to avoid.*

**5. How do dictionary encoding and run-length encoding work, and when does the dictionary not help?**

*Think of a column with few values, the bits per code, runs, and the fall back to PLAIN.*

**6. How does Parquet store nulls and nested data?**

*Think of Dremel: definition levels, repetition levels, and one small example with a list.*

### From the question banks

The folder [questions/](../../questions/) holds three lists of interview questions, with an estimate of how often each one is asked: **AI** (AI engineering), **DE** (data engineering) and **ML** (machine learning engineering). These are the ones this page answers:

| Bank | Question (in our words) | Where the answer is |
|---|---|---|
| DE 176 | How do pyarrow and Parquet handle data types (dtypes)? | Theory part 7 (physical and logical types, timestamps, decimals, pandas types); interview question 3; practice step 2, parts 3 and 9 |
| DE 202 | What are predicate pushdown and pruning in Parquet? | Theory parts 5 and 6 (statistics, the skip rule, the measurement, partition pruning); interview questions 2 and 4; practice step 3 and gap 6 |
| DE 436 | What is inside a Parquet file? | Theory parts 1 to 4 and 8; interview questions 1, 5 and 6; practice step 2 |

## Finish

1. Add a row for this iteration to the [progress table](../README.md#progress), with your two quiz scores and the date, for example:

```
| 087 | [Inside a Parquet file](phase-08-python-pipelines/087-inside-a-parquet-file.md) | Scratch | 6/10 | 9/10 | 2027-03-02 |
```

2. Add what you measured to the [scoreboard](../../docs/scoreboard.md), with your own numbers from step 3 of the practice (put the next free number in the first column):

```
| N | 087 · Inside a Parquet file | The rides of one day (2 columns) from the January month (7,696,617 rides), sorted by pickup time in 31 row groups, zstd, with filters= (median of 7) | 2 of 31 row groups, 1.9 MB read, 13.0 ms | the same month in 1 row group: 35.5 MB, 176.0 ms; sorted but read whole and filtered afterwards: 29.8 MB, 119.9 ms | `uv run python labs/087-inside-a-parquet-file/skipping.py` |
```

3. Update the counts in the README (how many iterations you have finished, how ready you are for each interview, how far the next milestone is):

```bash
uv run python scripts/build_roadmap.py
```

4. Save a snapshot of your work in git (the project's history) and upload it. `git status` first: nothing under `data/` may be in the list (it is in `.gitignore`). Your filled-in `task.py` goes in too: it is your solution.

```bash
git status
git add -A
git commit -m "Iteration 087: Inside a Parquet file"
git push
```

## Answers

Open each part only after you have answered its questions.

### Answers: quiz before

**1. D.** Taught in 'File formats', theory part 3. Dictionary encoding stores each different value of a column once and replaces every value by a short code, its position in that list: the million fares had only 3,003 different values, so a code of 12 bits replaced each 8-byte number. This page opens it up: the dictionary page, the codes, and what happens when a column has too many different values.
*Why not the others:* A: the rows kept their order; nothing was sorted. B: every column was in both files. C: both files had no codec at all; the difference is the encoding.

**2. A.** Taught in 'File formats', theory part 2. A Parquet file ends with its footer, written when the file is closed, listing every row group and the position of every column chunk. One more ride would need a new row group and a new footer, so a pipeline writes a new file instead. This page shows why the footer must come last.
*Why not the others:* B: Linux lets you change any file you may write; the format is the obstacle. C: the codec works inside each page, and that is not the reason. D: a file may hold many row groups; that page wrote one with four.

**3. D.** Taught in 'File formats', theory part 3. zstd gave 14.7 MB against gzip's 14.3 MB, and wrote in 0.38 s against 1.50 s: the usual best deal for files written once and read many times. This page's copies of the month use zstd for that reason.
*Why not the others:* A: gzip saves 0.4 MB and costs four times the writing time. B: without a codec the file was 23.6 MB, much bigger. C: snappy is the default and a safe choice, but its files are larger (18.5 MB).

**4. B.** Taught in 'Files bigger than memory', theory part 4. The month sits in one row group, and pyarrow's default `pre_buffer=True` fetches the block's compressed data ahead, while its allocator (mimalloc) keeps freed memory for reuse. With other settings the same 19 columns streamed at 133 MB. This page shows the single row group in the footer and what it costs a filter too.
*Why not the others:* A: the memory came back to the allocator; no memory was lost. C: each batch held 100,000 rows. D: the downloaded file uses gzip, and the codec was not the cause.

**5. B.** Taught in 'Files bigger than memory', theory part 6. An external sort sorts pieces that fit (77 runs of up to 100,000 rides) and merges them with a heap of the 77 front rows. This page's skipping only works on a file sorted by the column of the filter, which is why sorting before writing matters.
*Why not the others:* A: all 7,696,617 rides were sorted. C: the job used no database. D: a generator hands out rows in the order they come; it does not sort them.

**6. C.** Taught in 'Indexes and query plans', theory part 9. Analytical stores keep the min and max of every block of rows (zone maps) and skip a block whose range cannot match; they sort or partition the data so that the ranges are narrow. In Parquet, those are the statistics of each column chunk in the footer, which this page reads.
*Why not the others:* A: a copy per column would multiply the storage. B: a hash finds exact rows, not ranges, and is not what they keep. D: skipping blocks is the whole point.

**7. A.** Taught in 'Indexes and query plans', theory part 9. Predicate pushdown applies a condition as early as possible, as close to the data as possible: the planner moved `= '01037'` down to the index, and read 4 pages in 0.031 ms. For files, pushdown means handing the filter to the reader, which skips row groups by their statistics, as this page measures.
*Why not the others:* B: that is what the query looks like it does, not what the planner did. C: nothing was cached. D: the answer held only zip code 01037.

**8. C.** Taught in 'Idempotency: safe to run twice', theory part 4. Readers usually take every file that ends in `.csv` (or `.parquet`) in a folder; a hidden name that ends differently is never picked up, so a half-written copy cannot be read by mistake. For Parquet it matters twice: a half-written Parquet file has no footer and cannot be read at all.
*Why not the others:* A: a folder can hold any number of `.csv` files. B: a name does not change a file's size. D: the name says nothing about compression.

**9. D.** Taught in 'Get data from an API', theory part 6. A list inside an object becomes rows ("explode"), and the order's own fields are copied onto every row of its items; orders with an empty list vanish. This page shows Dremel's other way: definition and repetition levels keep the nesting without copying anything.
*Why not the others:* A: the order id and status are needed on every item row. B: the drop file is one table of items with the order fields on each row. C: an empty cell would lose which order the second item belongs to.

**10. B.** Taught in 'Time, dates and missing days', theory part 2. A `timestamptz` is a moment, stored in UTC and shown on the session's clock. Parquet has the same idea: a timestamp with `UTC=true` is a moment stored in UTC, and one with `UTC=false` is a wall-clock reading, like the taxi times.
*Why not the others:* A: the zone name is not stored, only the moment. C: that describes neither type. D: PostgreSQL stores one number of 8 bytes.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress).

Now go back up and read the [theory](#theory).

### Answers: quiz after

**1. D.** A Parquet file ends with the footer's length in 4 bytes, smallest byte first, then `PAR1`. `5c 28 00 00` read backwards is 0x285c = 10,332, so the footer is the 10,332 bytes before the last 8, from byte 110,429,294. A reader needs only these two small reads to find everything.
*Why not the others:* A: the file has 7,696,617 rows; the number of rows is inside the footer. B: no date is stored there. C: the codec is listed in the footer, per column chunk.

**2. C.** A reader can skip a row group only when its max is before the 15th or its min after it. The single group spans 2001 to 2088 (because of a few broken rides), so it must be read: both column chunks whole, 34.2 MB from the downloaded file, 35.5 MB from copy a.
*Why not the others:* A: pyarrow skips by row group: it read both column chunks whole, as the 34.2 MB show, and the file has no page index. B: there are no other row groups. D: the 15th lies inside the range 2001 to 2088.

**3. B.** Statistics help only when each row group covers a narrow range. Shuffled, every group of 250,000 rides holds rides from every day, so every range is the whole month. Sorted, the groups follow one another in time (group 13 ends at 2019-01-15 17:35:48, group 14 starts a second later), and only groups 13 and 14 touch the 15th: 1.9 MB read instead of 63.1 MB.
*Why not the others:* A: all copies used zstd. C: pyarrow read the statistics of every copy; they allowed no skipping. D: both have 250,000 rides per group.

**4. A.** A dictionary helps when values repeat; the pickup time has 2,247,188 different values in the month. When the dictionary page reached about 1 MB (131,463 × 8 = 1,051,704 bytes), the writer stopped adding to it and wrote the remaining rides as plain 8-byte numbers: the fall back to PLAIN.
*Why not the others:* B: the writer falls back because the dictionary is full, not for speed. C: the broken rides are spread over the file. D: the pages are cut by size (about 1 MB), not by day.

**5. A.** An optional column stores a definition level per row (1 = there, 0 = null), RLE / bit-packed in one bit each, and then only the values that are there. The 0.0 tip is a real value with level 1. The page header also counted the nulls: 4.
*Why not the others:* B: that would turn missing tips into zero tips, a different fact. C: NaN is a real double value in Parquet, not a null. D: 0.0 is a value; only None is a null.

**6. C.** A timestamp is a whole number with a unit: 1,547,541,000,000,000 µs ÷ 1,000,000 = 1,547,541,000 s since 1970-01-01 00:00, which is 2019-01-15 08:30. `UTC=false` says it is a reading of a wall clock without a zone, as the taxi times are.
*Why not the others:* A: Parquet stores times as numbers, not text. B: the start is 1970 and the unit microseconds. D: that would be `UTC=true`, like the New York column stored as 18:30 UTC.

**7. B.** Projection (column pruning) reads only the columns a question names. The footer says where each column chunk starts and how long it is; for the 2 kept row groups the reader fetched 2 chunks each instead of 19, and the other columns were never touched.
*Why not the others:* A: pushdown skips row groups by the filter; it does not choose columns. C: unread columns are not touched at all. D: the columns are in the same file; partitions are folders of files.

**8. C.** Statistics of a text column compare the bytes from left to right, as a dictionary orders words: `"10"` < `"100"` < `"9"`, because `1` < `9`. A filter on numbers stored as text gets ranges that make no sense as numbers. Store numbers with a number type.
*Why not the others:* A: the min and max are computed over all values. B: they are right, for text order. D: nothing was sorted; the order of rows does not change min and max.

**9. B.** In a list column, each stored item gets a repetition level: 0 when it starts a new row, 1 when it continues the list of the row before. `toll` (0) starts row 1, `airport` (1) continues it; the next three 0s start the rows `[]`, `None` and `['night', ...]`; the last 1 is the null entry in the list of row 4.
*Why not the others:* A: nulls are marked by the definition level (0 for the missing list). C: the empty list has definition level 1, repetition level 0 like every row start. D: every row start has level 0.

**10. D.** With `filters=`, pyarrow compared the filter with the min and max of each row group's pickup chunk and read only groups 13 and 14. Without it, it read all 31 groups of both columns and threw away all but 267,370 rides in memory.
*Why not the others:* A: both reads ran on one core (`pa.set_cpu_count(1)`). B: each timed run read the file again. C: the same zstd pages are decompressed the same way; fewer of them were read.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress) next to your quiz-before score.

Next: the [interview questions](#interview-questions).

### Answers: interview questions

Read these only after you have answered out loud. The words in **bold** are the proper technical terms: use them in a real interview. The plain explanation next to each one is for you, so you understand what you are saying.

#### 1. What is inside a Parquet file, and why is reading it fast?

- **Layout, outside in:** the magic bytes `PAR1` at both ends; one or more **row groups** (blocks of rows); in each, one **column chunk** per column; each chunk made of **pages** (about 1 MB or 20,000 values) with a small header; at the end the **footer** (file metadata, Thrift compact) and its 4-byte length.
- **The footer** holds the schema (physical and logical types), every row group, and for every column chunk its offset, size, codec, encodings and **statistics** (min, max, null count). A reader reads the last 8 bytes, then the footer, then only what it needs. On our month: a 10,332-byte footer describes 110 MB.
- **Why it is fast:** (1) **columnar**: a query reads only its columns (**projection**); (2) **encodings**: dictionary, RLE / bit-packing, then a codec per page, so less to read (the month's fares need 13 bits per ride instead of 64 before the codec); (3) **statistics**: **predicate pushdown** skips row groups (and, with a page index, pages) whose min/max cannot match; (4) binary types: numbers need no parsing, unlike CSV; (5) row groups are independent, so many readers work in parallel.
- **Measured:** the rides of one day from a sorted month in 31 row groups: 2 groups read, 1.9 MB, 13.0 ms; from the same month in one row group: 35.5 MB, 176.0 ms.
- **The catch:** speed depends on how the file was written: row group size, sort order, statistics. A file written badly (one giant row group, random order) is still columnar but skips nothing.

#### 2. Explain predicate pushdown and column pruning in Parquet. When does pushdown not help?

- **Column pruning (projection):** read only the column chunks of the needed columns, using their offsets in the footer. Always helps; cost grows with the number of columns asked (2 columns 1.9 MB, 19 columns 6.7 MB on the same filter).
- **Predicate pushdown:** the engine hands the WHERE condition to the Parquet reader, which compares it with each row group's min/max (skip when max < low or min ≥ high) and reads only the groups that may match; rows inside them are still filtered exactly afterwards. Further levels: the **page index** (per-page min/max), **Bloom filters** (exact-value "surely not"), and **partition pruning** on folder names like `day=2019-01-15` before any file is opened.
- **When it does not help:** (1) data not sorted or clustered by the filter column: every group's range covers everything (our shuffled copy: 31 of 31 groups, 63.1 MB); (2) one huge row group (the downloaded month: 1 of 1); (3) outliers that widen ranges (rides in 2001 and 2088); (4) filters on expressions the reader cannot map to statistics, such as a function on the column; (5) equality on high-cardinality values spread everywhere (use sorting or Bloom filters); (6) missing statistics: long texts (pyarrow writes none above 4,096 bytes), or writers that disable them; (7) text columns holding numbers, compared byte by byte.
- **How to make it work:** sort or cluster by the columns people filter on (time, then maybe a key), choose sensible row group sizes, partition by day or month, and check with the bytes read, not only the time.

#### 3. How does Parquet store data types? How do they map to pyarrow and pandas?

- **Physical types** (how bytes are stored): BOOLEAN, INT32, INT64, FLOAT, DOUBLE, BYTE_ARRAY, FIXED_LEN_BYTE_ARRAY (INT96 is legacy). **Logical types** annotate them: String on BYTE_ARRAY; Date on INT32 (days since 1970); Timestamp on INT64 with a **unit** (milli-, micro-, nanoseconds) and **isAdjustedToUTC** (a UTC moment or a local wall-clock reading); Decimal with **precision and scale** on INT32/INT64/FIXED_LEN_BYTE_ARRAY (12.50 at scale 2 stored as 1250); Int(8/16, signed or not) on INT32; List and Map as nested groups.
- **Nulls:** every optional column carries **definition levels**; nulls take no room among the values.
- **pyarrow:** maps one to one (int64 ↔ INT64, string ↔ BYTE_ARRAY String, timestamp[us] ↔ INT64 Timestamp(us), decimal128 ↔ Decimal, dictionary ↔ dictionary-encoded). It also stores its own schema in the `ARROW:schema` key, so that details Parquet cannot hold (a time zone name, a duration) come back exactly. Settings: `coerce_timestamps`, `use_deprecated_int96_timestamps` for old Spark readers, `store_decimal_as_integer`, `version` (which logical types are allowed).
- **pandas** (3.1 here): `read_parquet` gives int64, float64, datetime64[us], str; traps: an integer column **with nulls** becomes float64 (use `dtype_backend="pyarrow"` or nullable `Int64`), dictionary columns become `category`, and pandas' own metadata key (`pandas`) restores the index. Writing from pandas: object columns of mixed types fail or become strings; set dtypes before writing.
- **Practice:** decide the types once in the pipeline (decimals for money, timestamps with a known unit and zone policy), and keep them the same across files, or readers that combine files fail on schema mismatches.

#### 4. You must store a year of rides as Parquet for queries by time. How do you write the files?

- **Partition** by day (or month for small volumes): `rides/day=2019-01-15/part-0.parquet`. Readers skip whole folders for date filters (partition pruning). Not by a high-cardinality column, which creates thousands of tiny files.
- **Sort** each file by pickup time (and maybe by zone inside), so that row group statistics are narrow: our sorted month read 2 of 31 groups for one day.
- **Sizes:** files of roughly 100 MB to 1 GB, row groups large enough for efficient reads (pyarrow's default 1,048,576 rows; the Parquet docs suggest 512 MB to 1 GB per group for Hadoop), never one group per month and never thousands of tiny files.
- **Codec:** zstd (or snappy) per 'File formats'; keep statistics on; add a page index or Bloom filters only where a reader uses them.
- **Types and schema:** decimals for money, timestamps with a fixed unit, the same schema in every file.
- **Writing:** write to a temporary name and rename (a Parquet file without footer is unreadable); rewrite a day's partition as a whole when it is re-run (idempotency).
- **Check it:** the bytes and row groups read by a typical query, as on this page.

#### 5. How do dictionary encoding and run-length encoding work, and when does the dictionary not help?

- **Dictionary encoding:** a dictionary page with each different value once, then data pages with a code per row. With d different values the codes need ⌈log₂ d⌉ bits (6,475 fares: 13 bits instead of 64). The codes are written with the **RLE / bit-packing hybrid**.
- **RLE:** a run of equal values is stored as (count, value): a sorted or mostly constant column (`mta_tax` almost always 0.5, `store_and_fwd_flag` almost always N) collapses to a few runs. Short stretches are **bit-packed** instead, 8 values at a time.
- **When it does not help:** many different values (timestamps, IDs, measured distances). The dictionary grows past its limit (1 MB in pyarrow, `dictionary_pagesize_limit`) and the writer **falls back to PLAIN** for the rest of the chunk: in our month the pickup time had 131,463 values in its dictionary, then 56 plain pages. You can see it in the chunk's encodings (`PLAIN` after `PLAIN_DICTIONARY`) and in the page headers.
- **Other encodings** for such columns: DELTA_BINARY_PACKED (differences between neighbours, good for sorted timestamps), BYTE_STREAM_SPLIT (floats), DELTA_BYTE_ARRAY (texts with shared beginnings); pyarrow sets them per column with `column_encoding`.
- **Then the codec** compresses each page; dictionary codes in long runs compress very well, random values barely (trip_distance shrank 1.1 times under gzip, tolls 5.3 times).

#### 6. How does Parquet store nulls and nested data?

- From **Dremel** (Google, 2010): nested records are **striped** into one column per leaf field, and every value carries two small numbers.
- **Definition level:** how many of the optional or repeated fields on the path are present. Flat optional column: 1 = value, 0 = null, and nulls are not stored among the values (tips `[1.65, None, 0.0]` → levels `[1, 0, 1]`, values `[1.65, 0.0]`).
- **Repetition level:** for repeated fields (lists), at which level a new item repeats: 0 = a new row starts, 1 = the same list continues. `[['toll', 'airport'], [], None, ['night', None]]` → repetition `[0, 1, 0, 0, 0, 1]`, definition `[3, 3, 1, 0, 3, 2]` (3 = item present, 2 = null item, 1 = empty list, 0 = no list), values `toll, airport, night`.
- **Why it matters:** nested data (JSON from APIs, events with lists) is stored without flattening and without copying parent fields onto every child (the "explode" of 'Get data from an API'), empty and missing lists stay distinct, and a query that reads one nested field reads only that column. The levels are tiny and RLE-encoded.

### Answers: practice

The six gaps of `gym/087-inside-a-parquet-file/task.py`:

```python
def rle_encode(values):
    """Turn a list into runs: [(value, how many times), ...]."""
    runs = []
    for value in values:
        if runs and runs[-1][0] == value:  # the same as the run before: make it longer
            runs[-1] = (value, runs[-1][1] + 1)
        else:  # a new value (or the first one): a new run of length 1
            runs.append((value, 1))
    return runs


def rle_decode(runs):
    """Turn runs back into the list: [(2, 3), (1, 1)] -> [2, 2, 2, 1]."""
    return [item for value, count in runs for item in [value] * count]


def dictionary_encode(values):
    """Split a list into (dictionary, codes)."""
    dictionary, codes = [], []
    position = {}  # value -> its position in the dictionary
    for value in values:
        if value not in position:  # first time we see it: it gets the next position
            position[value] = len(dictionary)
            dictionary.append(value)
        codes.append(position[value])
    return dictionary, codes


def dictionary_decode(dictionary, codes):
    """Turn (dictionary, codes) back into the list."""
    return [dictionary[code] for code in codes]


def definition_levels(values):
    """Split a column with missing values into (levels, present values)."""
    levels = [0 if value is None else 1 for value in values]
    present = [value for value in values if value is not None]
    return levels, present


def groups_to_read(min_max, low, high):
    """Return the positions of the row groups that may hold a value v with low <= v < high."""
    return [i for i, (lo, hi) in enumerate(min_max) if hi >= low and lo < high]
```

Things to notice:

- **Gap 1:** `runs and ...` checks that a run exists before looking at `runs[-1]`; without it the first value raises `IndexError`. A value that comes back later (the last 2 of `[2, 2, 2, 1, 1, 2]`) starts a new run: RLE merges neighbours only, which is why sorted columns compress so well.
- **Gap 3:** `value in dictionary` would also work, but searching a list is O(n) per value, so a column of a million values with thousands of different ones would take billions of steps; the dict makes each lookup O(1) on average ('Drill: count things with Python'). The order "first seen" is the order pyarrow uses, which the test checks.
- **Gap 5:** `if value` instead of `is not None` would drop the 0.0 tips and count them as nulls; the test `test_definition_levels_keep_zero_and_match_pyarrow` catches it.
- **Gap 6:** `hi >= low and lo < high` is the skip rule turned around: a group is read unless `hi < low` (all before) or `lo >= high` (all after). Writing `lo <= high` would read a group that starts exactly at midnight of the next day, which cannot hold a ride of the 15th; the test with `9 <= v < 10` checks that edge.
- **What the run of `task.py` shows:** on the sorted copy of January, your rule keeps groups `[13, 14]` for 15 January, the same two that `skipping.py` counted and pyarrow read.

<!-- nav:start -->
**Previous:** [086 · File formats](086-file-formats.md) · **Next:** [088 · Row store or column store?](088-row-store-or-column-store.md) · [Phase 08: The first pipeline](README.md) · [Roadmap](../../ROADMAP.md)

**Next milestone:** *Your pipeline runs by itself every night.* (Run it every night: cron, in 5 iterations)
<!-- nav:end -->
