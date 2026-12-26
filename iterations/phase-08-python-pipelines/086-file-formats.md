# 086 · File formats

`DE` · `Lab` · [Phase 08: The first pipeline](README.md) · 30 minutes

**Goal:** save the same table, one million real taxi rides, as CSV, JSON Lines, Avro, Parquet and ORC, with and without compression, and measure on our server how big each file is, how long it takes to write, to read whole, and to read one column. Then find out which of these files can be cut into pieces that several processes read at the same time, and which ones remember the types of their columns. At the end you can answer the interview question "Parquet, Avro, ORC, JSON or CSV: when would you choose each?" with numbers of your own.

**You will learn:** what each of the five formats looks like inside, and the difference between text and binary files; the difference between a row-based and a columnar format, and why a columnar file gives you one column while reading a tiny part of the file; what a compression codec is, and what snappy, zstd, gzip, deflate and zlib cost and save; what makes a file splittable, why gzip breaks it, why a line break inside a CSV value breaks it, and how Avro's sync markers and Parquet's row groups keep it; which formats carry a schema, what a CSV file loses on a round trip, and how Avro lets the schema change over time; and how to choose a format for a job.

**Words you need first:**

- **Terminal:** the text window where you type commands. All commands on this page run in the project folder, `~/orbit`.
- **uv:** the tool that installs Python and the libraries the project needs; `uv run python ...` runs a Python file with them ('Setup and first LLM call').
- **Table, row, column:** data in rows (one record each, here one taxi ride) and columns (one kind of value each, such as the fare), like a sheet of a spreadsheet ('Meet the data: load the shop into Postgres').
- **CSV:** a text file that holds a table, one row per line, values separated by commas, the first line (the **header**) naming the columns ('Meet the data: load the shop into Postgres').
- **JSON:** a text format for data with names and values, `{"fare_amount": 7.0}` ('Structured output').
- **Byte, MB:** a byte is the smallest piece of a file, room for one letter of plain English text. 1 MB here is 1,000,000 bytes.
- **Median, warm-up:** the middle of several timings after sorting them, and an untimed first run that pays one-time costs ('How fast is your code?').
- **The rides:** the file `data/raw/taxi/yellow_tripdata_2019-01.parquet`, all 7,696,617 yellow taxi trips of New York in January 2019, from the city's Taxi and Limousine Commission (TLC). Real New York rides stand in for the rides of Orbit's new taxi service. 'Files bigger than memory' downloaded it and confirmed its source and terms of use.

> **From Tomás, head of rides:** Every analysis of our rides starts with a long wait. Yesterday someone added up the fares of one month from the 400 MB export the ride system gives us, and the program read the whole file to get one column out of eighteen. Before the nightly pipeline starts storing rides, I want to know which file format to keep them in: how much disk each one takes, how fast we can read the part we need, and whether several computers can share the work on one big file.

## How to use this page

Everything for this iteration is on this one page. Work from top to bottom, and do not look at the answers before you have answered.

| Step | What you do | Time |
|---|---|---|
| [Quiz before](#quiz-before) | Answer 10 questions about earlier iterations, then check them | 5 min |
| [Theory](#theory) | Read the ideas behind this iteration | 5 min |
| [Practice](#practice) | Write the rides in five formats, look inside the files, cut them into pieces, watch the types | 10 min |
| [Quiz after](#quiz-after) | Answer 10 questions about what you did, then check them | 5 min |
| [Interview questions](#interview-questions) | Answer two out loud, then compare with the model answers | 5 min |
| [Finish](#finish) | Write down your scores and what you measured, and save your work | 2 min |
| [Answers](#answers) | All the answers, at the end of the page | |

## Quiz before

All 10 questions come back to what earlier iterations taught. Most are about what this lab uses: the first pipeline and its CSV files ('A small pipeline: read, check, write'), CSV files and types in the shop's database ('Meet the data: load the shop into Postgres'), how PostgreSQL reads a table ('Indexes and query plans'), and how to time code ('How fast is your code?'). Three come from further away: JSON ('Structured output') and times without a time zone ('Time, dates and missing days'). Each one is marked *review* with the iteration it comes from. Write your answer on the **Your answer** line under each question, or run `uv run python scripts/quiz.py 086` to answer by clicking. Answer all 10 first, and only then check them in [Answers: quiz before](#answers-quiz-before) at the end of this page.

A few words used below: a **pipeline** is a program that fetches data, checks it and stores it, again and again, without anyone watching; a **CSV** file holds a table as text, one row per line; **JSON** is a text format for data with names and values.

**1.** *(review: 'A small pipeline: read, check, write')* What is the difference between **ETL** and **ELT** (E: extract, read the data from its source; T: transform, check and change it; L: load, write it where it is kept)?

- A. ETL runs every night, ELT only once
- B. ELT has no transform step
- C. In ETL the data is checked and changed before it is stored; in ELT the raw data is stored first and transformed later, inside the warehouse
- D. ETL is for files, ELT for databases

**Your answer:**

**2.** *(review: 'A small pipeline: read, check, write')* A row of the day's file has the price `897,00`, with a comma as Brazilians write decimals. What does the first pipeline do with it?

- A. It reads it as 897.00, because that is almost surely what was meant
- B. It reads it as 89,700.00
- C. It rejects the row with the reason `not_a_number:price` and keeps it aside: "probably 897.00" is a guess, and a guess in a revenue report is worse than a gap
- D. It stops the whole run

**Your answer:**

**3.** *(review: 'A small pipeline: read, check, write')* Before it reads any row, the pipeline checks that the header of the day's CSV file names exactly the nine expected columns, in the same order. What could go wrong without that check?

- A. Nothing: the csv module finds the columns by their values
- B. The file would be read twice
- C. The pipeline would run more slowly
- D. If a column were renamed or moved, values would silently land in the wrong column, such as a delivery cost read as a price, because a CSV row knows its values only by their position

**Your answer:**

**4.** *(review: 'Meet the data: load the shop into Postgres')* In the shop's CSV file, the purchase time `2017-10-02 10:56:33` takes 19 characters. How much space does it take in PostgreSQL, in a column of type `timestamp` (a date and a time of day)?

- A. 19 bytes, one per character
- B. 8 bytes: the database stores the time as one number, not as text
- C. 38 bytes, because the database keeps a copy
- D. Nothing, because the database computes it when asked

**Your answer:**

**5.** *(review: 'Indexes and query plans')* The table `geolocation` has no index on the latitude. You ask for the average latitude of all 1,000,163 rows. What does PostgreSQL read?

- A. Every page of the table (8,647 pages of 8 kB), because a page holds whole rows, so it cannot read the latitudes without reading the rows around them
- B. Only the latitude column, stored in its own file
- C. Only the first page, and it estimates the rest
- D. Only the pages of the index on the primary key

**Your answer:**

**6.** *(review: 'How fast is your code?')* Our timer runs a function once without timing it, and only then times it several times. Why?

- A. The first call pays one-time costs (memory asked from the system for the first time, data not yet in the caches, files not yet in the operating system's memory), so it would make the timings unlike each other
- B. The first call is always wrong
- C. Python refuses to time a function it has never run
- D. To make the median smaller on purpose

**Your answer:**

**7.** *(review: 'How fast is your code?')* You want to time how long a function takes to save a list of a million rows to a file. Making the list takes four seconds, longer than saving it. Where does the making of the list go?

- A. Inside the timed part, so that the time is honest
- B. Inside, but divided by the number of rows
- C. Nowhere: time the whole program with a stopwatch
- D. Before the clock starts: time only the thing you want to measure

**Your answer:**

**8.** *(review: 'Structured output')* How does JSON write a line break that is part of a text value, such as a comment of two lines?

- A. As the two characters `\n` (a backslash and an n), so that the program reading it knows where the text ends
- B. As a real line break, like CSV inside quotes
- C. It cannot: JSON text values may not contain line breaks at all
- D. As the word `newline`

**Your answer:**

**9.** *(review: 'Time, dates and missing days')* The Olist order times are stored as `timestamp` without time zone, such as `2018-05-07 16:17:00`. What does such a value not tell you?

- A. The date
- B. The minutes
- C. On which clock it was read: the same reading is a different moment in Sao Paulo and in Manaus
- D. Whether it is in the past

**Your answer:**

**10.** *(review: 'Structured output')* JSON has six kinds of value. Which of these is **not** one of them?

- A. A number, such as `-3.5`
- B. A date, such as 2019-01-01
- C. `null`, meaning "no value"
- D. A list (an array), such as `["a", "b"]`

**Your answer:**

**Done?** Check yourself in [Answers: quiz before](#answers-quiz-before), then come back and read the theory.

## Theory

How the same table looks in five file formats, why some read one column in a blink and others cannot, what compression saves, which files can be shared among many readers, and which files remember their types. Every new word is explained the first time it appears.

### 1. One table, five ways to write it down

A **file format** is the set of rules that says how the data of a file is laid out in bytes, so that any program that knows the rules can read it back. Our table is the first **1,000,000 rides** of January 2019, with **18 columns**: the taxi company (`VendorID`), the pickup and drop-off times, the number of passengers, the distance in miles, the zones where the ride started and ended, how it was paid, the fare, the tip, the tolls, the total and a few surcharges. (The file has a 19th column, `airport_fee`, which is empty in every row of 2019; we drop it, because a column of type "nothing" cannot be stored in ORC: pyarrow refuses it with `Unknown or unsupported Arrow type: null`.) In the computer's memory the table takes 143.2 MB.

Two libraries were added to the project's list of libraries, `pyproject.toml`, for this phase (`uv sync` installs them):

- **pyarrow**, the Python library of **Apache Arrow**: a way to keep a table in memory column by column, with readers and writers for CSV, JSON, Parquet and ORC.
- **fastavro**, a library that reads and writes Avro files.

Here is the first ride in each format, as our lab wrote it.

**CSV** (comma-separated values): text, one line per ride, the values in the order of the header line.

```
"VendorID","tpep_pickup_datetime","tpep_dropoff_datetime","passenger_count",...,"congestion_surcharge"
1,2019-01-01 00:46:40.000000,2019-01-01 00:53:20.000000,1,1.5,1,"N",151,239,1,7,0.5,0.5,1.65,0,0.3,9.95,
```

The last value is empty: this ride paid no congestion surcharge (the charge did not exist yet; 999,991 of our million rides have none).

**JSON** comes in two flavours, and the difference matters:

- **One JSON array**: the whole file is one value, `[{...}, {...}, ...]`, from the first `[` to the last `]`. A reader must parse it from the start, and you cannot add a ride at the end without rewriting the closing bracket.
- **JSON Lines** (also called NDJSON, newline-delimited JSON): one JSON object per line, nothing around them. A reader can start at any line, and a new ride is one more line at the end. We use this one.

```
{"VendorID":1,"tpep_pickup_datetime":"2019-01-01T00:46:40.000000","tpep_dropoff_datetime":"2019-01-01T00:53:20.000000","passenger_count":1.0,"trip_distance":1.5,...,"total_amount":9.95,"congestion_surcharge":null}
```

Every line repeats all 18 column names. That is why the JSON file is four times the size of the CSV.

**Avro**: a **binary** format. Binary means the bytes are not readable text: a number is stored as the computer holds it in memory, not as digits. The first bytes of our Avro file, shown by `xxd` (a tool that prints each byte as two hexadecimal digits, with the readable characters on the right):

```
00000000: 4f62 6a01 0414 6176 726f 2e63 6f64 6563  Obj...avro.codec
00000010: 086e 756c 6c16 6176 726f 2e73 6368 656d  .null.avro.schem
00000020: 6182 0f7b 2274 7970 6522 3a20 2272 6563  a..{"type": "rec
00000030: 6f72 6422 2c20 226e 616d 6522 3a20 2252  ord", "name": "R
```

It starts with the four bytes `Obj` and 1 (the "magic number" that says "I am an Avro file"), then the **schema** (the list of columns and their types) written once, as JSON text, then 16 random bytes, the **sync marker**. After this **header** come the rides, row after row, in **blocks** of about 16,000 bytes, each block followed by the same 16-byte sync marker.

**Parquet** and **ORC** (Optimized Row Columnar): binary formats that store the table **column by column**. A Parquet file starts and ends with the four letters `PAR1`; an ORC file starts with `ORC`. Right before the end of each sits a **footer**: a small summary of the file, with the schema and the byte position where every column starts. Parquet came from Twitter and Cloudera in 2013 and builds on Google's Dremel paper, the paper of this phase; ORC came the same year from Hortonworks, for Hive, a database of the Hadoop world (Hadoop: the first popular system for storing and processing data on many computers).

**Text or binary: which is smaller?** Not always the binary one. The fare `7` is one character in CSV, while Avro stores every `double` (a number with a decimal point) in 8 bytes, always. A timestamp is the other way round: `2019-01-01 00:46:40.000000` is 26 characters of text, but Avro stores it as one whole number, the microseconds since 1970, which takes 8 bytes or less (Avro writes whole numbers in a **variable-length** form: small numbers take fewer bytes). In our table the two effects cancel out: the CSV file has 103.7 MB and the Avro file 104.9 MB. Parquet without any compression has only 23.6 MB, for reasons the next two parts explain.

### 2. Rows or columns

The five formats split into two families by the order in which they write the values.

- A **row-based format** writes all values of ride 1, then all values of ride 2, and so on. CSV, JSON Lines and Avro are row-based.
- A **columnar format** writes all values of the first column, then all values of the second, and so on. Parquet and ORC are columnar. (For a big table they do this in big pieces of rows, called **row groups** in Parquet and **stripes** in ORC: inside each piece, column after column.)

```
row-based:  [1, 00:46:40, 00:53:20, 1, 1.5, ... 9.95] [1, 00:59:47, 01:18:59, 1, 2.6, ... 16.3] [...]
columnar:   VendorID: [1, 1, 2, ...]   pickup: [00:46:40, 00:59:47, ...]   ...   fare_amount: [7, 14, ...]
```

Think of a school's marks. A row-based school keeps one card per pupil, with all of that pupil's marks on it. A columnar school keeps one sheet per subject, with every pupil's mark in that subject. "Show me everything about Ana" is easy with the cards: one card. "What is the average mark in maths?" is easy with the sheets: one sheet. With the cards you take out every single card to read one line of it.

**Reading one column.** Tomás's colleague wanted only `fare_amount`, one column of 18. Our lab read it from every file and counted the bytes the program asked for (Linux keeps this count for every program, in a counter called `rchar`):

| Format | Size of the file (MB) | Bytes read to get the fares (MB) | Time (ms, median of 5) |
|---|---|---|---|
| CSV | 103.7 | 103.7 | 227.6 |
| JSON Lines | 416.2 | 416.2 | 1199.6 |
| Avro | 104.9 | 104.9 | 5566.9 |
| Parquet + snappy | 18.5 | 1.4 | 4.3 |
| ORC + zstd | 16.0 | 1.0 | 11.6 |

The row formats read **the whole file**, every time. They have no choice: in CSV the values have different lengths (`7`, `14`, `52.5`), so the only way to find the 11th value of a line is to walk along it and count ten commas, and the only way to find the next line is to look for the line break. Avro's values have different lengths too (texts, variable-length numbers), and it keeps no table of where each field starts. Even when we told fastavro that we want only the fare (with a **reader schema** that lists one field), it still had to step through every byte of every ride to find the next fare.

A columnar reader reads the footer first, finds "fare_amount starts at byte X and is Y bytes long", jumps there and reads those bytes only. The rest of the file is never touched. That is the whole trick, and it is why Parquet is the usual format for **analysis**: questions such as "the total fare per day" that read a few columns of millions of rows.

**What the row formats are good at.** Writing one record at a time. A program that receives rides one by one, as they happen, can add each to the end of a CSV, JSON Lines or Avro file at once. A Parquet or ORC file must collect many rows first, to fill a row group column by column, and writes its footer only when the file is finished: you cannot add one row to a Parquet file, you write a new file. And when you always need every column of a record (one whole ride, to show it on a screen), the row layout keeps the record in one place. The same idea, rows or columns, decides how databases store their tables; 'Row store or column store?' measures it on PostgreSQL and a columnar database.

### 3. Compression and codecs

**Compression** makes a file smaller by writing repeated patterns once, and the reader gets back exactly the same bytes (this is **lossless** compression; photos and music often use lossy compression, which throws away details, but data must never change). A **codec** (from coder-decoder) is one method of compression. The ones we tried:

| Codec | What it is | Used where |
|---|---|---|
| **gzip** | The old standard of the internet (1992), built on the method **deflate**. Slow to write, small files. It has levels from 1 (fast) to 9 (small); we used 6, the default of the `gzip` command | `.csv.gz`, `.jsonl.gz`, Parquet |
| **deflate** | The method inside gzip, without gzip's header | Avro |
| **zlib** | The library that implements deflate; ORC calls the same method by this name | ORC |
| **snappy** | From Google (2011): fast to write and read, files a bit larger | the default of Parquet in pyarrow and in Spark (a big-data engine of a later phase) |
| **zstd** | Zstandard, from Facebook (2016): files as small as gzip's or smaller, much faster | Parquet, ORC |

(pyarrow also offers lz4 and brotli; fastavro would need extra libraries for snappy and zstd in Avro, which this project does not install.)

**Compression ratio** = size without compression ÷ size with compression. Read it as "how many times smaller". For the CSV with gzip: 103.7 ÷ 18.1 ≈ 5.7, so the gzipped file is about six times smaller.

What we measured (sizes in MB; the full table with the times is in practice step 1):

| Format | none | snappy | zstd | gzip / deflate / zlib |
|---|---|---|---|---|
| CSV | 103.7 | | | 18.1 |
| JSON Lines | 416.2 | | | 25.7 |
| Avro | 104.9 | | | 28.3 |
| Parquet | 23.6 | 18.5 | 14.7 | 14.3 |
| ORC | 94.3 | 25.0 | 16.0 | 16.4 |

Four things to see:

- **Columnar files compress better.** A column holds similar values side by side: `VendorID` is 1 or 2, `store_and_fwd_flag` is `N` in 995,934 of a million rides, `mta_tax` is almost always 0.5. Long runs of alike values are exactly what compression feeds on. A row mixes a time, a distance, a flag and a price, and the patterns are harder to find.
- **Parquet is small even without a codec.** 23.6 MB against the CSV's 103.7 MB, before any compression. Parquet **encodes** each column first: it makes a **dictionary** of the different values of a column and stores short codes instead of the values (the million fares have only 3,003 different values, so a code of 12 bits replaces each 8-byte number), and it stores a run of equal values as "this value, so many times". Written with `use_dictionary=False`, the same Parquet file grew to 133.1 MB, bigger than the CSV. 'Inside a Parquet file' opens these encodings up. Our ORC file without a codec is much larger (94.3 MB) because ORC makes dictionaries only for text columns: its 11 decimal-number columns are stored as plain 8-byte values.
- **gzip is slow to write.** The CSV took 1.24 s to write plainly and 4.40 s with gzip. Reading it back cost almost nothing extra (0.64 s against 0.64 s): decompressing deflate is much faster than compressing it, and pyarrow decompresses in a second thread while it parses.
- **zstd is the usual best deal** for files that are written once and read many times: the smallest Parquet file after gzip's, written almost as fast as snappy's. Snappy is still the default in pyarrow and Spark: fast, and read by every tool.

### 4. Splittable files: many readers, one file

A big file is read faster by many workers at once: 4 **processes** (running programs) on 4 **cores** (the parts of the processor that each run one program at a time), or 100 computers in a cluster (a group of computers that work together). Each worker takes one piece. **Splittable** means: a worker can be given a stretch of bytes in the middle of the file ("from byte 50,000,000 to byte 75,000,000") and read the records in it **on its own**, without reading the file from the start. Big-data engines cut files into pieces of about 128 MB this way.

**Uncompressed CSV and JSON Lines: yes, at line breaks.** A worker that jumps to byte 50,000,000 lands somewhere inside a line. The rule that Hadoop and Spark use: **a line belongs to the piece in which it starts.** So the worker skips forward to the next line break and starts there, and at the end of its stretch it finishes the line it is in, even past its last byte. No line is read twice and none is lost. We cut the rides CSV into 1, 2 and 4 pieces, one process each, and added up the rides and the fares:

| Pieces (processes) | CSV (s) | JSON Lines (s) | Rides and total fare |
|---|---|---|---|
| 1 | 0.36 | 1.95 | 1,000,000 and 12,668,618.75 |
| 2 | 0.20 | 1.10 | the same |
| 4 | 0.08 | 0.63 | the same |

Four processes were three to four times faster than one, with exactly the same answer. (One process took less time here than pyarrow's full read of the CSV in the practice, because each piece turns only the fare column into numbers.) pyarrow does the same inside one program: its CSV reader cuts the file into blocks and gives them to several **threads** (parts of one program that run at the same time) (0.10 s with 8 threads against 0.61 s with one).

**But not when a value contains a line break.** A CSV value in quotes may hold a line break ('Meet the data: load the shop into Postgres': the shop's reviews file has 104,719 lines after its header, but 99,224 records). A worker that jumps into the middle of such a comment cannot tell that it is inside quotes: it takes the second line of the comment for the start of a record. We cut the reviews file into ever more pieces: cut into 2 or 8 pieces, every record came out right, by luck (about one line in twenty lies inside a comment, and no cut landed on one); cut into 64 pieces, 6 pieces started inside a comment, and the count became 99,227 records instead of 99,224, 7 of them with the wrong number of fields; cut into 256, 99,231 records, 12 broken. A pipeline cannot count on luck. A reader that is told values may contain line breaks (pyarrow's `newlines_in_values=True`) must be more careful when it cuts, and it was slower on the rides: 0.17 s against 0.10 s. JSON Lines does not have this problem: JSON writes a line break inside a text as the two characters `\n`, so a real line break only ever ends a record.

**gzip: no.** Deflate describes the data as "repeat the 12 bytes you wrote 3,000 bytes ago", and so on, so every byte depends on what came before it. There is no place in the middle where a reader can start. We tried to decompress `rides.csv.gz` from its middle byte: `incorrect header check` (read as gzip) and `invalid block type` (read as raw deflate). The only way in is from byte 0, on one core, in order (0.34 s for the whole 18.1 MB). So a big `.csv.gz` file is read by one worker, however many you have. Two ways around it: compress many smaller files instead of one big one (each file is a piece), or use **bzip2**, a slower codec that compresses in independent blocks with a marker at the start of each, which Hadoop can split.

**One JSON array: no.** It is one value from `[` to `]`, so a reader in the middle does not know how deep inside the brackets it is.

**Avro: yes, thanks to the sync marker.** A worker that lands anywhere searches for the file's 16-byte sync marker; right after it a block begins. 16 random bytes appear by chance about once in 2¹²⁸ tries, so a false find never happens in practice. Our file with deflate had 6,536 blocks of 153 rides each. **Each block is compressed on its own**, so a compressed Avro file stays splittable. Four processes, each taking the blocks that start in its quarter of the file, read it in 2.13 s, against 8.00 s for one, with the same answer.

**Parquet and ORC: yes, by row groups and stripes.** The footer lists every row group (Parquet) or stripe (ORC) with its byte position, so each worker reads the footer and takes its own groups. Compression happens inside each column of each group, so compressed files stay splittable too. We wrote the rides with 250,000 rows per row group, got 4 row groups, and 4 processes read one each: same answer. One catch: the downloaded January file holds all 7,696,617 rides in **one** row group, so it is one piece only. The writer of a file decides how splittable it is. 'Inside a Parquet file' opens the row groups and the footer.

| Format | Splittable? | Why |
|---|---|---|
| CSV, uncompressed | yes, if no value has a line break | cut at line breaks |
| JSON Lines, uncompressed | yes | cut at line breaks; `\n` inside texts is escaped |
| One JSON array | no | one value from `[` to `]` |
| CSV or JSON Lines with gzip | no | deflate must start at byte 0 |
| CSV or JSON Lines with bzip2 | yes, slowly | independent blocks with markers |
| Avro (any codec) | yes | sync markers; each block compressed alone |
| Parquet, ORC (any codec) | yes, by row group / stripe | the footer lists them; compression inside each |

### 5. Schema: which files know their types

A **schema** is the list of a table's columns with their **types**: `fare_amount` is a `double`, `tpep_pickup_datetime` is a `timestamp`, `store_and_fwd_flag` is a `string` (text). A format either stores the schema in the file, or leaves the reader to guess.

**CSV stores no types.** Everything is text, and every reader guesses in its own way. We saved 99,441 orders of the shop with a zip code that starts with 0 (`03149`, stored as text) and a purchase time (a real timestamp), and read the files back with the usual readers:

| Read with | The zip code `03149` came back as | The purchase time came back as |
|---|---|---|
| CSV, pandas `read_csv` | `3149`, a whole number | text |
| CSV, pyarrow `read_csv` | `3149`, a whole number | a timestamp |
| CSV, Python's `csv` module | `'03149'`, text | text |
| JSON Lines, pyarrow | `'03149'`, text | text |
| Avro, fastavro | `'03149'`, text | a date and time |
| Parquet, pyarrow | `'03149'`, text | a timestamp |
| ORC, pyarrow | `'03149'`, text | a timestamp |

The same CSV file gave three different answers to three readers, and two of them lost the leading zero: the zip code `03149` is now a different number from the one stored as text elsewhere. (pandas is the table library of the earlier phases.)

**JSON knows a little.** It tells text (`"03149"`) from numbers (`3149`), and `true`, `false` and `null`, so the zip code survived. But it has no date type, so the time came back as text, and it does not tell a whole number from a decimal one.

**Avro, Parquet and ORC store the schema.** Avro writes it at the top of the file, as JSON; Parquet and ORC in the footer. Every reader uses it, so the types come back exactly as they were written, every time. (Our ORC times came back in nanoseconds instead of microseconds: the same moments, with more room for detail.)

**Schema evolution: Avro's strength.** Schemas change: next month the orders get a `currency` field. Avro reads a file with two schemas: the **writer schema** (the one in the file, used when the file was written) and the **reader schema** (the one the reading program wants now). It matches the fields by name: a field the reader does not want is skipped, and a field the file does not have gets the reader schema's **default value**. We wrote three made-up orders with the fields `order_id` and `price`, and read them with a schema that adds `currency` with the default `"BRL"`: each came back with `'currency': 'BRL'`. A new field **without** a default fails: `SchemaResolutionError: No default value for field seller_id in Order`. This is why streams of events often carry Avro (for example in Kafka, a system that carries streams of messages between programs, in a later phase): old and new programs keep reading each other's records while the schema grows. Parquet handles the simpler case: a new column appears in new files, and a reader that combines old and new files fills the missing column with nulls.

### 6. When to choose which

The answer to the interview question, with the numbers of our million rides (median of 5 runs; read one column = `fare_amount`):

| Format | Layout | Types | Splittable | Size, best codec (MB) | Read one column (ms) | Choose it for | Avoid it for |
|---|---|---|---|---|---|---|---|
| **CSV** | rows, text | none | uncompressed, no line breaks in values | 18.1 (gzip, then not splittable) | 227.6 | exchange with people, spreadsheets and old systems; small files | big data, analysis, anything with types |
| **JSON Lines** | rows, text | text, numbers, true/false, null | uncompressed | 25.7 (gzip) | 1199.6 | logs, answers of web services, nested records, raw data kept exactly as it came | big tables: every row repeats every column name |
| **Avro** | rows, binary | full schema in the header | yes, any codec | 28.3 (deflate) | 5566.9 | records written one at a time: streams of events, landing raw records, schemas that change | questions that read a few columns of many rows |
| **Parquet** | columns, binary | full schema in the footer | yes, by row groups | 14.7 (zstd) | 4.8 | analysis, the data lake, the files that DuckDB (a small database for analysis, later in this phase), Spark and warehouses read | adding one row at a time; tiny files |
| **ORC** | columns, binary | full schema in the footer | yes, by stripes | 16.0 (zstd) | 11.6 | the same as Parquet, where the Hadoop tool Hive is the main reader | outside the Hadoop world: fewer tools read it |

The rule of thumb: **Parquet for anything that is analyzed, Avro for records that flow one by one, JSON Lines for raw data as it came, CSV for people.** For Tomás: the nightly pipeline should keep the rides as Parquet with snappy or zstd. With zstd, against the 416 MB JSON export, that is about 28 times less disk and about 250 times faster to read the fares.

### Key terms

| Term | Meaning |
|---|---|
| **File format** | The rules that say how the data of a file is laid out in bytes, so that any program that knows them can read it back |
| **Binary format** | A format that stores values as the computer holds them (a double in 8 bytes), not as readable text |
| **CSV** | Comma-separated values: a text file, one row per line, values between commas, no types |
| **JSON Lines** | A text file with one JSON object per line (also NDJSON); unlike one big JSON array, a reader can start at any line |
| **Avro** | A binary row-based format with its schema in the header and blocks of rows separated by sync markers |
| **Parquet** | A binary columnar format with row groups, column chunks and a footer that holds the schema and where every column starts |
| **ORC** | Optimized Row Columnar: a binary columnar format from the Hadoop world, with stripes and a footer |
| **Row-based format** | A format that writes all values of one record, then of the next: CSV, JSON Lines, Avro |
| **Columnar format** | A format that writes the values of one column together: Parquet, ORC; it reads one column without the others |
| **Row group / stripe** | A big piece of rows inside a Parquet / ORC file, stored column by column; the unit that a worker reads |
| **Footer** | The summary at the end of a Parquet or ORC file: schema, row groups, and the byte position of every column |
| **Compression codec** | One method of lossless compression: gzip, deflate, zlib, snappy, zstd, lz4, bzip2 |
| **Compression ratio** | Size without compression divided by size with it: how many times smaller |
| **Encoding** | A way to write a column's values more compactly before compression, such as a dictionary of the few different values |
| **Splittable file** | A file that can be cut into byte ranges that different workers read on their own, without reading from the start |
| **Sync marker** | 16 random bytes that an Avro file writes after its header and after every block, so that a reader can find the next block from anywhere |
| **Schema** | The list of a table's columns and their types |
| **Schema evolution** | Changing a schema over time (adding, removing fields) while old and new files can still be read |
| **Writer schema / reader schema** | (Avro) the schema a file was written with / the schema the reading program wants; fields are matched by name, defaults fill the gaps |
| **pyarrow / fastavro** | The Python libraries this phase uses for CSV, JSON, Parquet and ORC / for Avro |

### Common mistakes

- Storing big tables for analysis as CSV or JSON: every question reads the whole file, and the types are lost on the way.
- Thinking that reading one column of a CSV file is cheaper: the reader still scans every byte (103.7 MB for one column of 18).
- Calling a file "JSON" without saying which: one big array cannot be split or appended to; JSON Lines can.
- One huge `.csv.gz` or `.json.gz` file as the input of a parallel job: gzip is not splittable, so one worker reads it all.
- Cutting a CSV file at line breaks when values may contain line breaks (comments, addresses).
- Believing that compression always makes a file unsplittable: Avro, Parquet and ORC compress inside their blocks and stay splittable.
- Writing a Parquet file with one giant row group (like the downloaded rides file), or thousands of tiny files: both are bad for parallel readers.
- Trusting the types that a reader guessed from a CSV file: zip codes lose their leading zeros, dates stay text.
- Comparing formats with timings only, without counting the bytes read: a fast library can hide a format that reads too much.
- Comparing gzip at level 9 with snappy, or one library's reader with another's, and calling it a comparison of formats.
- Adding a field to an Avro schema without a default value: old files can no longer be read with the new schema.
- Appending to a Parquet file: it cannot be done; write a new file.

### Read more

- Apache Parquet docs, [*File Format*](https://parquet.apache.org/docs/file-format/): row groups, column chunks, pages and the footer, with the picture of the layout.
- Apache Avro, [*Specification 1.12.0*](https://avro.apache.org/docs/1.12.0/specification/): the section *Object Container Files* (header, blocks, the 16-byte sync marker) and *Schema Resolution* (writer and reader schemas).
- Apache ORC, [*ORC Specification v1*](https://orc.apache.org/specification/ORCv1/): stripes, the footer and the postscript.
- [*JSON Lines*](https://jsonlines.org/): the one-page definition of the format.
- IETF, [*RFC 4180*](https://www.rfc-editor.org/rfc/rfc4180): the closest thing CSV has to a standard, including quotes and line breaks inside values.
- pyarrow docs: [*Reading CSV files*](https://arrow.apache.org/docs/python/csv.html) (`newlines_in_values`, `include_columns`), [*Reading JSON files*](https://arrow.apache.org/docs/python/json.html), [*ORC*](https://arrow.apache.org/docs/python/orc.html), and [*write_table*](https://arrow.apache.org/docs/python/generated/pyarrow.parquet.write_table.html) for Parquet's settings (`compression`, `row_group_size`).
- [*fastavro*](https://fastavro.readthedocs.io/en/latest/): `writer`, `reader` with a `reader_schema`, and `block_reader`.
- The paper of this phase: Sergey Melnik and others, [*Dremel: Interactive Analysis of Web-Scale Datasets*](https://research.google/pubs/dremel-interactive-analysis-of-web-scale-datasets-2/) (VLDB 2010). It explains why storing data column by column makes questions over a few columns fast, also for nested records; Parquet is built on its ideas.

## Practice

Everything runs in one **terminal** (the text window where you type commands), in the project folder: `cd ~/orbit`. No graphics card, no database and no internet are needed. The lab reads the rides file `data/raw/taxi/yellow_tripdata_2019-01.parquet` (if it is missing, 'Files bigger than memory' shows how to download it) and the shop's CSV files in `data/raw/olist/`. It writes its trial files into `data/labs/086-file-formats/` (`data/` is in `.gitignore`, so they never reach git). The two scripts are in [`labs/086-file-formats/`](../../labs/086-file-formats/); the numbers of this page are in [`results.md`](../../labs/086-file-formats/results.md) there.

### 1. Write the rides in five formats (3 min)

[`formats.py`](../../labs/086-file-formats/formats.py) writes the table in 14 variants (5 formats, each with and without codecs), and for each one measures the size, the time to write, the time to read the whole table, and the time and bytes to read one column. The full run takes about 9.5 minutes, so start the quick one, with 200,000 rides and 3 runs per timing (about 1.5 minutes):

```bash
uv run python labs/086-file-formats/formats.py --rows 200000 --runs 3
```

While it runs, open the script. The text at the top lists its five steps and explains the words. Look at:

- `csv_formats()` and the other four functions like it: each returns, for each variant, a function that writes, one that reads all, and one that reads one column. The comments say what each setting does (`include_columns`, `explicit_schema`, `reader_schema`, `columns=`).
- `median_time()`: one warm-up run, then the median of the timed runs.
- `bytes_touched()`: reads the counter `rchar` from `/proc/self/io` (a file that Linux fills in for every program) before and after a read. The difference is how many bytes the reader asked for.
- `main()`: `pa.set_cpu_count(1)` gives every pyarrow reader one core, as fastavro has, so that the comparison is about formats and not about how many cores a library uses.

The full run on our server (`uv run python labs/086-file-formats/formats.py`, 1,000,000 rides, median of 5 timed runs each; the medians of three such runs):

| Format | Size (MB) | Size vs CSV | Write (s) | Read all (s) | Read one column (ms) | Bytes read for one column (MB) |
|---|---|---|---|---|---|---|
| CSV | 103.7 | 1.00 | 1.24 | 0.64 | 227.6 | 103.7 |
| CSV + gzip | 18.1 | 0.17 | 4.40 | 0.64 | 256.4 | 18.1 |
| JSON Lines | 416.2 | 4.01 | 6.24 | 2.52 | 1199.6 | 416.2 |
| JSON Lines + gzip | 25.7 | 0.25 | 9.38 | 2.52 | 1221.8 | 25.7 |
| Avro | 104.9 | 1.01 | 10.85 | 7.96 | 5566.9 | 104.9 |
| Avro + deflate | 28.3 | 0.27 | 13.83 | 8.24 | 5833.4 | 28.3 |
| Parquet | 23.6 | 0.23 | 0.29 | 0.06 | 3.5 | 1.5 |
| Parquet + snappy | 18.5 | 0.18 | 0.33 | 0.09 | 4.3 | 1.4 |
| Parquet + zstd | 14.7 | 0.14 | 0.38 | 0.09 | 4.8 | 1.0 |
| Parquet + gzip | 14.3 | 0.14 | 1.50 | 0.16 | 11.3 | 1.0 |
| ORC | 94.3 | 0.91 | 0.67 | 0.11 | 1.6 | 8.0 |
| ORC + snappy | 25.0 | 0.24 | 0.62 | 0.18 | 8.9 | 2.1 |
| ORC + zstd | 16.0 | 0.15 | 0.73 | 0.17 | 11.6 | 1.0 |
| ORC + zlib | 16.4 | 0.16 | 1.16 | 0.24 | 14.6 | 1.5 |

Your quick run has a fifth of the rows, so its sizes and times are about a fifth of these; the ratios between formats are what to compare. What to notice:

- **Size:** JSON Lines is the biggest by far (every line repeats 18 column names); Parquet and ORC with zstd are the smallest, about 7 times smaller than the CSV.
- **Read one column:** every row format reads its whole file; Parquet and ORC read one or two MB, and are tens of times faster than the CSV and hundreds of times faster than JSON Lines and Avro.
- **Avro's times** are large because fastavro builds a Python dictionary for every ride, a million times. That is the library, not only the format: a reader in a compiled language would be faster. But the bytes column does not depend on the library: Avro must read all 104.9 MB for one column, whoever reads it.
- **Write:** gzip makes writing slower (the CSV 3.5 times, Parquet about 4.5 times against snappy); snappy and zstd cost Parquet almost nothing over no codec at all.

### 2. Look inside the files (2 min)

```bash
cd data/labs/086-file-formats
head -c 300 rides.csv; echo
head -n 1 rides.jsonl
xxd rides.avro | head -4
head -c 4 rides.snappy.parquet; echo; tail -c 4 rides.snappy.parquet; echo
head -c 3 rides.none.orc; echo
cd ~/orbit
```

- `head -c 300` prints the first 300 bytes; `head -n 1` the first line; `echo` adds a line break.
- `xxd ... | head -4` prints the first 64 bytes as hexadecimal digits, with the readable characters on the right: `Obj`, `avro.codec`, `avro.schema` and the start of the schema as JSON.
- `tail -c 4` prints the last 4 bytes: a Parquet file ends with `PAR1` as it starts. The footer sits right before those last bytes.

Then print the footer of the Parquet file with pyarrow:

```bash
uv run python -c "
import pyarrow.parquet as pq
meta = pq.ParquetFile('data/labs/086-file-formats/rides.snappy.parquet').metadata
print(meta)
print(meta.schema)
"
```

It prints the number of rows, columns and row groups, and the schema with every column's type. 'Inside a Parquet file' opens the rest of the footer.

### 3. Cut the files into pieces, and watch the types (4 min)

[`split_and_schema.py`](../../labs/086-file-formats/split_and_schema.py) shows parts 4 and 5 of the theory on the real files. It takes about 2 minutes:

```bash
uv run python labs/086-file-formats/split_and_schema.py
```

What our run printed (shortened; the full output is in `results.md`):

```
1,000,000 rides, 18 columns

=== Part 1: CSV and JSON Lines, cut into byte ranges at line breaks ===
  the answer to find: 1,000,000 rides, total fare 12,668,618.75
  CSV        1 process(es):  0.36 s (median of 5), same answer
  CSV        2 process(es):  0.19 s (median of 5), same answer
  CSV        4 process(es):  0.08 s (median of 5), same answer
  JSON Lines 1 process(es):  1.82 s (median of 5), same answer
  JSON Lines 2 process(es):  1.10 s (median of 5), same answer
  JSON Lines 4 process(es):  0.63 s (median of 5), same answer

=== Part 2: the same CSV compressed with gzip ===
  rides.csv.gz: 18,133,644 bytes; try to decompress from byte 9,066,822
  as gzip: zlib.error: Error -3 while decompressing data: incorrect header check
  as raw deflate: zlib.error: Error -3 while decompressing data: invalid block type
  from byte 0: 103,740,690 bytes of text in 0.34 s, one core, in order

=== Part 3: a CSV file whose values contain line breaks (the shop's reviews) ===
  data/raw/olist/olist_order_reviews_dataset.csv: 104,719 lines after the header, but 99,224 records
  cut into   2: 99,224 records, 0 broken, in 0 of the 2 pieces
  cut into   8: 99,224 records, 0 broken, in 0 of the 8 pieces
  cut into  64: 99,227 records, 7 broken, in 6 of the 64 pieces
  cut into 256: 99,231 records, 12 broken, in 8 of the 256 pieces
  a broken record: ['32301d938b0be55ff998110fa2de27c6', '0ff91985e1cbf76b8e97b408d735f7b6', '3', '']

=== Part 4: pyarrow's CSV reader with 8 threads ===
  newlines_in_values=False: 0.10 s (median of 5)
  newlines_in_values=True : 0.17 s (median of 5)
  one thread, for comparison:  0.61 s (median of 5)

=== Part 5: Avro: blocks, sync markers, and 4 processes ===
  data/labs/086-file-formats/split/rides.deflate.avro: 28,325,300 bytes, header 1,016 bytes
  sync marker (16 random bytes, written after the header and every block): 21a03404d2e0834142f09a093a69b919
  6,536 blocks; the first three: 153 rides at byte 1,016, 153 rides at byte 5,353, 153 rides at byte 9,676
  every block is compressed with deflate on its own, so the file stays splittable
  1 process(es):  8.28 s (median of 3), same answer
  4 process(es):  2.23 s (median of 3), same answer

=== Part 6: Parquet row groups and ORC stripes ===
  the downloaded rides file: 7,696,617 rows in 1 row group: one piece, so one reader
  row group 0: 250,000 rows, starts at byte 4
  row group 1: 250,000 rows, starts at byte 4,429,084
  row group 2: 250,000 rows, starts at byte 8,701,960
  row group 3: 250,000 rows, starts at byte 12,907,968
  4 processes, one row group each: same answer
  ORC with 8 MB stripes: 2 stripes of [527360, 472640] rows; 2 processes: same answer

=== Part 7: which formats keep the types (the shop's orders) ===
  99,441 orders; written: customer_zip_code_prefix = 03149 (string), order_purchase_timestamp (timestamp[us])
  CSV, pandas.read_csv               zip 3149      int64    | time '2017-10-02 10:56:33.000000'   str
  CSV, pyarrow.csv.read_csv          zip 3149      int64    | time '2017-10-02 10:56:33'          timestamp[ns]
  CSV, Python's csv module           zip '03149'   str      | time '2017-10-02 10:56:33.000000'   str
  JSON Lines, pyarrow.json.read_json zip '03149'   string   | time '2017-10-02T10:56:33.000'      string
  Avro, fastavro                     zip '03149'   str      | time '2017-10-02 10:56:33'          datetime
  Parquet, pyarrow                   zip '03149'   string   | time '2017-10-02 10:56:33'          timestamp[us]
  ORC, pyarrow                       zip '03149'   string   | time '2017-10-02 10:56:33'          timestamp[ns]

=== Part 8: Avro schema evolution (three made-up orders) ===
  old file, read with the new schema: [{'order_id': 'o1', 'price': 10.0, 'currency': 'BRL'}, ...]
  a new field without a default: SchemaResolutionError: No default value for field seller_id in Order
```

Read it part by part:

- **Part 1:** 1, 2 and 4 **processes** (running programs, one per CPU core, which really work at the same time) each read one byte range of the uncompressed CSV and JSON Lines files. The answer is the same every time; the time falls almost in proportion.
- **Part 2:** the middle of a gzip file cannot be decompressed: there is no place to start.
- **Part 3:** cutting the reviews file at line breaks: some pieces start inside a comment, and their first "records" are broken.
- **Part 4:** pyarrow's own reader shares the CSV among 8 threads; told that values may hold line breaks, it is slower.
- **Part 5:** Avro's 16-byte sync marker, the blocks of 153 rides, and 4 processes that each find the first sync marker in their quarter.
- **Part 6:** 4 row groups for 4 processes (row group 0 starts at byte 4, right after the letters `PAR1`); the downloaded rides file has one row group, so one piece.
- **Part 7:** the zip code `03149` comes back as `3149` from two CSV readers, and the time as text from two; Avro, Parquet and ORC give back exactly what was written.
- **Part 8:** an old Avro file read with a newer schema; a new field without a default fails.

Open the script and read `whole_lines_in_range()`: the rule "a line belongs to the piece in which it starts" in about 15 lines. And `read_avro_piece()`: the header of an Avro file followed by any run of whole blocks is again a valid Avro file, which is how a worker reads its piece.

### 4. Clean up (1 min)

The quick run and the splits leave about 0.8 GB of trial files (a full run of `formats.py` adds about 0.9 GB). Delete them when you have looked at them:

```bash
du -sh data/labs/086-file-formats    # how much disk they take
rm -r data/labs/086-file-formats
```

### What you built

- A measurement of five file formats and their codecs on 1,000,000 real taxi rides, with the bytes each one reads for one column: [`labs/086-file-formats/formats.py`](../../labs/086-file-formats/formats.py)
- A demonstration of splitting (CSV and JSON Lines at line breaks, gzip, values with line breaks, Avro sync markers, Parquet row groups, ORC stripes) and of schemas (a round trip through every format, Avro schema evolution): [`labs/086-file-formats/split_and_schema.py`](../../labs/086-file-formats/split_and_schema.py)
- The numbers of three runs, with the commands: [`labs/086-file-formats/results.md`](../../labs/086-file-formats/results.md)
- The choice for Orbit's lake: Parquet with snappy or zstd for everything that is analyzed

**For the assistant:** this lab changes no product code. Later iterations of this phase that store rides or orders for analysis should write Parquet (pyarrow's `pq.write_table`, snappy or zstd, row groups of a sensible size rather than one giant one), and quote this page's numbers when they explain the choice.

## Quiz after

These questions are about what you built and saw. Write your answer on the **Your answer** line under each question. Answer all 10 first, and only then check them in [Answers: quiz after](#answers-quiz-after) at the end of this page.

Reminder: a **row-based** format (CSV, JSON Lines, Avro) writes one record after another; a **columnar** format (Parquet, ORC) writes the values of each column together; a **codec** is a method of compression; a **splittable** file can be cut into pieces that several workers read on their own; a **schema** is the list of columns with their types.

**1.** Reading only the column `fare_amount` from the CSV file of a million rides, how many bytes did the reader ask for?

- A. About one eighteenth of the file, because there are 18 columns
- B. Only the header line
- C. About half of the file
- D. All 103.7 MB: to find the 11th value of each line it must walk through the line and count commas, and to find each line it must find the line breaks

**Your answer:**

**2.** Parquet with snappy gave the fares after reading about 1.4 MB of its 18.5 MB. How does it know where to look?

- A. It reads the file from the end backwards until it finds fares
- B. It guesses from the size of the file
- C. All values of a column are stored together, and the footer at the end of the file says at which byte each column starts and how long it is
- D. Parquet files are sorted by fare

**Your answer:**

**3.** We gave fastavro a reader schema with only `fare_amount`. It still read all 104.9 MB and took 5566.9 ms. Why?

- A. fastavro ignores reader schemas
- B. Avro is row-based: each ride's values follow one another, with different lengths, so the only way to the next fare is through all the other values of the ride
- C. The file was compressed
- D. The fares are stored at the end of the file

**Your answer:**

**4.** The gzip CSV is about six times smaller than the plain CSV. Why can a big job not give its halves to two workers?

- A. gzip files cannot be larger than 2 GB
- B. The two workers would get different answers
- C. Deflate describes each byte with the help of the bytes before it, so a reader cannot start in the middle: decompressing from the middle failed with `incorrect header check`
- D. gzip mixes the order of the lines

**Your answer:**

**5.** The Avro file with deflate is compressed too. Why could 4 processes read it in pieces?

- A. Each block of about 16,000 bytes is compressed on its own and followed by the 16-byte sync marker, so a worker that lands anywhere searches for the marker and starts at the next block
- B. deflate is splittable, unlike gzip
- C. fastavro decompresses the whole file first, then splits it
- D. Avro files are always small enough for one worker

**Your answer:**

**6.** Cut into pieces at line breaks, the rides CSV gave exactly the right answer, but the shop's reviews file gave broken records in some pieces. What is different about the reviews?

- A. The reviews file is smaller
- B. It uses semicolons instead of commas
- C. It is compressed
- D. Some comments, in quotes, contain line breaks, and a worker that lands inside such a comment takes its second line for the start of a record

**Your answer:**

**7.** Why does JSON Lines not have the problem of question 6?

- A. JSON Lines files are never cut
- B. JSON has no text values
- C. A JSON Lines file is always compressed
- D. JSON writes a line break inside a text as the two characters `\n`, so a real line break only ever ends a record

**Your answer:**

**8.** The shop's zip code `03149` was saved as text in every format. pandas read the CSV back as `3149`. Why?

- A. pandas removes zeros from all numbers to save memory
- B. A CSV file stores no types; the reader saw only digits and guessed "whole number", and a whole number has no leading zero
- C. The CSV writer dropped the zero
- D. The zip code was wrong in the shop's data

**Your answer:**

**9.** Three old Avro orders with `order_id` and `price` were read with a new reader schema that adds `currency`, with the default value `"BRL"`. What came back?

- A. The three orders, each with `'currency': 'BRL'`; a new field without a default would have failed with `SchemaResolutionError`
- B. An error, because the schemas differ
- C. The three orders without `currency`
- D. The three orders with `'currency': None`

**Your answer:**

**10.** The nightly pipeline will store a day of rides for reports that add up a few columns over millions of rows. Which format fits best?

- A. CSV with gzip: the smallest text file
- B. Parquet with snappy or zstd: columnar, so a report reads only its columns; small; it keeps the types; splittable by row groups
- C. JSON Lines: easy to read for people
- D. Avro without compression: the fastest to write

**Your answer:**

**Done?** Check yourself in [Answers: quiz after](#answers-quiz-after).

## Interview questions

After this iteration you can answer these. Pick two, say your answer out loud in under 2 minutes, then compare with the [model answers](#answers-interview-questions) at the end of this page.

A few words appear in almost every question:

- **Row-based / columnar format:** a file that stores one record after another (CSV, JSON, Avro) / the values of each column together (Parquet, ORC).
- **Codec:** a method of compression, such as gzip, snappy or zstd.
- **Splittable:** a file that can be cut into pieces that several workers read at the same time, each on its own.
- **Schema:** the list of columns and their types.

### Data engineering

**1. Compare Parquet, Avro, ORC, JSON and CSV. When would you choose each?**

*Think of rows or columns, text or binary, whether the file knows its types, whether it can be split, how big it gets, and what kind of reading and writing each one suits.*

**2. What makes a file splittable, and which compression codecs keep it splittable?**

*Think of where a reader can start in the middle: line breaks, sync markers, row groups. Then think of gzip against compression inside blocks.*

**3. Why does a columnar format read one column so much faster, and when is a row format the better choice?**

*Think of the footer and the bytes read for one column. Then think of writing one record at a time, and of needing every column of one record.*

**4. Which codec would you choose for Parquet files in a data lake, and why?**

*Think of the size, the time to write, the time to read, and how often the files are written and read.*

**5. What is schema evolution? How do Avro and Parquet handle a new field?**

*Think of writer and reader schemas, default values, and files with and without a column.*

### Python

**6. How would you read one 10 GB CSV file with 8 processes in Python?**

*Think of byte ranges, the rule "a line belongs to the piece in which it starts", quotes with line breaks, and how the 8 answers are combined.*

### From the question banks

The folder [questions/](../../questions/) holds three lists of interview questions, with an estimate of how often each one is asked: **AI** (AI engineering), **DE** (data engineering) and **ML** (machine learning engineering). The number is the question's number in its list. This iteration prepares you for the questions below. Ask yourself each one. The last column says where on this page the answer is.

| Bank | Question | Where the answer is |
|---|---|---|
| DE 232 | Compare Parquet, ORC, Avro, JSON and CSV. When would you choose each? | [Interview question 1](#answers-interview-questions), [Theory, parts 1, 2 and 6](#6-when-to-choose-which), [Practice, step 1](#1-write-the-rides-in-five-formats-3-min) |
| DE 233 | Compression codecs and splittability: which codecs keep a file splittable? | [Interview questions 2 and 4](#answers-interview-questions), [Theory, parts 3 and 4](#4-splittable-files-many-readers-one-file), [Practice, step 3](#3-cut-the-files-into-pieces-and-watch-the-types-4-min) |

## Finish

1. Add a row for this iteration to the [progress table](../README.md#progress), with your two quiz scores and the date, for example:

```
| 086 | [File formats](phase-08-python-pipelines/086-file-formats.md) | Lab | 6/10 | 9/10 | 2027-02-26 |
```

2. Add what you measured to the [scoreboard](../../docs/scoreboard.md), with your own numbers from step 1 of the practice (put the next free number in the first column):

```
| N | 086 · File formats | 1,000,000 taxi rides (18 columns) as Parquet with zstd: file size, and reading the column fare_amount (median of 5) | 14.7 MB, 4.8 ms, 1.0 MB read | CSV: 103.7 MB, 227.6 ms, 103.7 MB read | `uv run python labs/086-file-formats/formats.py` |
```

3. Update the counts in the README (how many iterations you have finished, how ready you are for each interview, how far the next milestone is):

```bash
uv run python scripts/build_roadmap.py
```

4. Save a snapshot of your work in git (the project's history) and upload it. `git status` first: nothing under `data/` may be in the list (it is in `.gitignore`):

```bash
git status
git add -A
git commit -m "Iteration 086: File formats"
git push
```

## Answers

Open each part only after you have answered its questions.

### Answers: quiz before

**1. C.** Taught in 'A small pipeline: read, check, write', theory part 2. ETL cleans the data in the pipeline's own program before it is stored, so only checked data reaches the storage; ELT stores the raw data first and transforms it later inside the warehouse, usually in SQL. The format question of this page matters for both: the raw data of ELT is often kept as JSON Lines exactly as it came, and the clean tables as Parquet.
*Why not the others:* A: both can run every night; the difference is the order of the steps. B: ELT transforms too, only later. D: both can read files and write to databases.

**2. C.** Taught in 'A small pipeline: read, check, write', theory part 4. The pipeline repairs only what is certain (` Delivered ` is surely `delivered`) and rejects guesses, keeping the row aside with its reason. The comma also shows a weakness of CSV that this page measures: a CSV file has no types, so a number is only text that a reader must interpret.
*Why not the others:* A: "almost surely" is a guess, and a guess in a revenue report is worse than a gap. B: that would be a worse guess. D: one bad row is normal; only problems with the whole file stop the run.

**3. D.** Taught in 'A small pipeline: read, check, write', theory part 4. A CSV row is only a list of texts in order; the header is the only thing that says which text is which column. If the order system renamed or moved a column, every value would shift without any error. Avro, Parquet and ORC carry a schema with names and types, which makes such a mix-up much harder.
*Why not the others:* A: the csv module matches values to columns by position, not by looking at the values. B: the check reads one line. C: the check is about correctness, not speed.

**4. B.** Taught in 'Meet the data: load the shop into Postgres', practice step 2. A `timestamp` is stored as one number of 8 bytes (the microseconds since a fixed day), not as 19 characters. Binary file formats do the same: Avro, Parquet and ORC store a time as a number, while CSV and JSON write it as text of 19 to 26 characters.
*Why not the others:* A: that is how a text file stores it. C: the database stores it once. D: a stored value takes space; only a view computes values when asked.

**5. A.** Taught in 'Indexes and query plans', theory part 4. PostgreSQL stores a table in pages of 8 kB, each holding whole rows, and reads whole pages, never single values. Without an index that holds the latitude, it reads all 8,647 pages to get one column. That is the same reason a row-based file must be read whole to get one column, which this page measures.
*Why not the others:* B: PostgreSQL keeps the columns of a row together, not in separate files. C: an average needs every value. D: the primary key's index holds the key, not the latitude.

**6. A.** Taught in 'How fast is your code?', theory part 3. The warm-up pays the one-time costs so that the timed runs are alike. In this lab it also brings the file into the operating system's memory (its **page cache**), so every timed read comes from memory, and the numbers compare formats, not the speed of the disk.
*Why not the others:* B: the first call gives the same result, only more slowly. C: Python can time anything at any moment. D: the warm-up is not counted at all; it makes the timings fair, not smaller.

**7. D.** Taught in 'How fast is your code?', theory part 3 ("time only the thing"). Make the input before the clock starts. This lab makes the list of a million dictionaries for fastavro and the table for pandas once, outside every timing, so the times are the formats' writes only.
*Why not the others:* A: then you would be timing the making of the list, not the saving. B: dividing does not remove the cost. C: a stopwatch around the whole program also counts Python's start and the imports.

**8. A.** Taught in 'Structured output', theory part 2. Inside a JSON string, a line break is written as `\n` and a quote as `\"`. So in a JSON Lines file a real line break can only be the end of a record, which is what makes JSON Lines safe to cut at line breaks, as this page shows.
*Why not the others:* B: that is CSV's way, and it is why CSV files with comments are hard to cut. C: they may contain line breaks, escaped. D: no such word exists in JSON.

**9. C.** Taught in 'Time, dates and missing days', theory part 2. A `timestamp` without time zone is a wall-clock reading, like a photo of a clock without the city. The taxi times are the same kind (New York's clock, but the file does not say so), which is why the lab's Avro schema calls them `local-timestamp-micros`: "local", not a moment in UTC.
*Why not the others:* A and B: the date and the minutes are in the value. D: any moment can be compared with now; what is missing is the clock.

**10. B.** Taught in 'Structured output', theory part 2. JSON has objects, arrays, strings, numbers, true and false, and null. A date must be written as a string, such as `"2019-01-01"`, and a reader sees only text. That is why the taxi times came back from JSON Lines as text in this lab.
*Why not the others:* A, C and D: all three are kinds of JSON value.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress).

Now go back up and read the [theory](#theory).

### Answers: quiz after

**1. D.** The counter `rchar` grew by 103.7 MB, the whole file. `include_columns` saves the work of turning the other 17 columns into numbers (reading one column took 227.6 ms, reading all 0.64 s), but not the reading: in a text row format the values of a line have different lengths, so nothing says where the 11th value starts without walking through the first ten.
*Why not the others:* A: that would need each column stored apart, which is what a columnar format does. B: the header names the columns but does not say where their values are. C: the fares are spread over every line, from the first to the last.

**2. C.** A columnar file keeps all fares together (in each row group), and the footer records the byte position and length of every column. The reader reads the footer, jumps to the fares, and reads only them: 1.4 MB of 18.5 MB, in 4.3 ms.
*Why not the others:* A: it reads the footer at the end, then jumps; it does not search. B: the footer gives exact positions, not guesses. D: nothing was sorted; the rides are in the order of the original file.

**3. B.** In Avro, the 18 values of a ride follow one another, and texts and whole numbers have different lengths. A reader schema tells fastavro to skip the other fields, but skipping a field means reading its length first, so every byte is still read. Columnar formats exist because of this.
*Why not the others:* A: it used the reader schema; the result had only fares. C: this was the file without compression. D: in a row format the fares are spread over the file, one per ride.

**4. C.** Deflate, the method inside gzip, refers back to earlier bytes ("repeat the 12 bytes from 3,000 bytes ago"), so a reader can only start at byte 0. Our attempt to decompress from the middle failed with `incorrect header check` (as gzip) and `invalid block type` (as raw deflate). So a single big `.csv.gz` is read by one worker; many smaller gzip files, or bzip2, get around it.
*Why not the others:* A: gzip has no such limit that matters here. B: they would not get any answer: the second could not start. D: gzip keeps the bytes exactly in order.

**5. A.** Avro compresses each block separately and writes the 16-byte sync marker after each one. A worker searches for the marker from the start of its byte range and starts at the next block; the file's header plus whole blocks is again a valid Avro file. Four processes read it in 2.13 s against 8.00 s, with the same total fare.
*Why not the others:* B: deflate on a whole file is not splittable either; here it was applied block by block. C: each worker decompressed only its own blocks. D: the file had 6,536 blocks; size has nothing to do with it.

**6. D.** In CSV, a value in quotes may contain line breaks, and many review comments do: 104,719 lines but 99,224 records. A worker that starts at a line break cannot know whether it is inside quotes, so it reads the rest of a comment as if it were a record, and gets the wrong number of fields: cut into 64 pieces, 6 pieces started inside a comment, and 99,227 records came out instead of 99,224, 7 of them broken.
*Why not the others:* A: size does not matter; the content does. B: it uses commas, like the rides file. C: neither file was compressed.

**7. D.** JSON escapes a line break inside a string as `\n`, so the raw line-break byte appears only between records. A worker that starts after any line break starts at a real record.
*Why not the others:* A: we cut it into 1, 2 and 4 pieces and got the right answer. B: JSON has text values (strings), and the times were strings. C: our JSON Lines file was not compressed; compressed with gzip it would not be splittable at all.

**8. B.** CSV has no schema: `03149` is five characters, and pandas saw only digits, so it guessed a whole number, and 3149 is that number. pyarrow's CSV reader guessed the same; Python's `csv` module, which never guesses, gave back the text `'03149'`. Avro, Parquet and ORC stored the type "string" and gave back `'03149'`.
*Why not the others:* A: pandas keeps leading zeros in text columns; the problem is the guess of the type. C: the CSV file holds `03149`; you can see it with `head`. D: Brazilian zip codes can start with 0; the shop's data is right.

**9. A.** Avro matched the fields by name: `order_id` and `price` from the file, and `currency`, which the file does not have, from the reader schema's default. A new field without a default would leave old records with nothing to fill in, and fastavro raised `SchemaResolutionError: No default value for field seller_id in Order`.
*Why not the others:* B: different schemas are allowed as long as they can be matched; that is schema evolution. C: the reader schema asked for `currency`, so it is there. D: the default was "BRL", not nothing.

**10. B.** Reports that add up a few columns over many rows are the case columnar files are built for: Parquet with zstd was 14.7 MB against 103.7 MB for CSV, and read the fares in 4.8 ms against 227.6 ms. It also keeps the types, and row groups let several workers share a big file.
*Why not the others:* A: gzip CSV is small but must be read whole, has no types, and cannot be split. C: JSON Lines was the biggest file (416.2 MB) and the slowest text format to read. D: Avro reads whole rows; it suits records that flow one by one, not reports over columns.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress) next to your quiz-before score.

Next: the [interview questions](#interview-questions).

### Answers: interview questions

Read these only after you have answered out loud. The words in **bold** are the proper technical terms: use them in a real interview. The plain explanation next to each one is for you, so you understand what you are saying.

#### 1. Compare Parquet, Avro, ORC, JSON and CSV. When would you choose each?

Sort them along four questions: **row or column**, **text or binary**, **schema or not**, **splittable or not**.

- **CSV:** row-based text, **no schema** (every value is text, readers guess types: leading zeros vanish, dates stay text), splittable only uncompressed and without line breaks in values. Use it to exchange data with people, spreadsheets and old systems, and for small files. On our million rides: 103.7 MB, 227.6 ms to read one column.
- **JSON Lines:** row-based text, one object per line, **self-describing** field names but weak types (no dates, no int vs float). Good for **nested** records, logs, API responses and raw landing zones where you keep data exactly as it came. Big (every row repeats the names: 416.2 MB, 4× the CSV) and slow to parse. One big JSON array is worse: not splittable, not appendable.
- **Avro:** row-based **binary**, the **schema in the header** (JSON), blocks with **sync markers**, so splittable even when compressed. Its strength is **schema evolution** with writer and reader schemas and defaults, which is why it is the usual format for **Kafka** messages with a **schema registry** (a service that stores the versions of each schema) and for landing records written one at a time. Weak for analytics: reading one column reads every byte (104.9 MB of 104.9 MB).
- **Parquet:** **columnar** binary, schema and statistics in the **footer**, **row groups** for parallel reads, per-column **encodings** (dictionary, run-length) and codecs. **Column pruning** (reading only the needed columns) and skipping row groups by their min and max values make analytical queries fast: 14.7 MB with zstd, one column in 4.8 ms. The default for data lakes, Spark, DuckDB, and table formats such as Iceberg and Delta Lake. Not for row-at-a-time writes: files are immutable, write many rows per file.
- **ORC:** columnar like Parquet, with **stripes**, a footer, light indexes and bloom filters, born in the **Hive** world (Hive's transactional tables use it). Similar size and speed (16.0 MB with zstd here). Choose it when the stack is Hive-centred; elsewhere Parquet has wider tool support.
- **Rule of thumb:** Parquet for analysis, Avro for streams and evolving records, JSON Lines for raw and nested data, CSV for humans. Often all appear in one pipeline: JSON from an API lands as JSON Lines, events flow as Avro, and the cleaned tables live as Parquet.

#### 2. What makes a file splittable, and which compression codecs keep it splittable?

- **Splittable** = a reader can be handed a byte range in the middle of the file and find whole records in it on its own. Engines like Spark and Hadoop cut big files into ranges of about 128 MB and give each to a task.
- **Text files** (CSV, JSON Lines) split at **line breaks**: a record belongs to the range in which it starts; the reader skips the partial line at the start and finishes the one at the end. This breaks if values contain line breaks (quoted CSV fields; JSON escapes them, so JSON Lines is safe). We read a million rides in 4 pieces in 0.08 s against 0.36 s, with the same answer.
- **Whole-file compression:** **gzip** (deflate) is **not splittable**: every byte depends on the bytes before it, so decoding must start at byte 0; we got `incorrect header check` from the middle. **bzip2** is splittable (independent blocks with a known marker) but slow. **snappy**, **lz4** and **zstd** on a whole text file are not splittable in common practice either (zstd can be written in independent frames, but most tools do not split it).
- **Block-compressed container formats** stay splittable with any codec, because the codec is applied inside the unit of splitting: **Avro** blocks with **sync markers**, **Parquet** pages inside **row groups**, **ORC** streams inside **stripes**. So "Parquet + snappy" or "Avro + deflate" is splittable, while "CSV + gzip" is not.
- **Practical advice:** do not land one huge `.gz` file; write many files of 100 MB to 1 GB, or convert to Parquet early. Mind the opposite problem too: thousands of tiny files cost more in opening and listing than in reading. And a Parquet file with one giant row group (like the downloaded January rides: 7.7 million rows in one group) gives a parallel reader one piece only.

#### 3. Why does a columnar format read one column so much faster, and when is a row format the better choice?

- In a **row format**, the values of one record sit together and have different lengths, so getting one field of every record means scanning every byte: our CSV read all 103.7 MB for one column, Avro all 104.9 MB.
- In a **columnar format**, the values of one column sit together, and the **footer** gives each column chunk's byte offset and length. The reader fetches only those bytes: Parquet with snappy read 1.4 MB (4.3 ms against 227.6 ms for CSV). On cloud storage, fewer bytes also means fewer and smaller requests, which is money.
- Columns also **compress better** (similar values side by side, dictionary and run-length encoding) and allow **vectorized** processing (the processor works on a whole array of numbers at a time).
- **Row formats win** when records are written one at a time (append to a log, a stream, a landing file), when each read needs whole records (fetch one ride with all its fields), and when the schema changes often per record (Avro). Columnar files need batches: you cannot append one row to a Parquet file.

#### 4. Which codec would you choose for Parquet files in a data lake, and why?

- Compare on three axes: **size**, **write cost**, **read cost**, weighted by how often files are written and read. Lake files are written once and read many times.
- Our numbers for a million rides: Parquet none 23.6 MB, snappy 18.5 MB, zstd 14.7 MB, gzip 14.3 MB; write 0.33 s (snappy), 0.38 s (zstd), 1.50 s (gzip).
- **zstd** is the usual choice today: close to gzip's size, much faster, and it has levels to trade size for speed. **snappy** is the safe default (pyarrow's and Spark's), fastest to decode, a bit larger. **gzip** only for compatibility with old readers. **Uncompressed** is rarely worth it: Parquet's own encodings already shrink it, and the disk and network are usually slower than decompressing.
- Whatever the codec, a Parquet file stays splittable, because compression happens per page inside each column chunk.
- Measure on your own data: columns of random IDs compress little, columns of repeated values compress a lot.

#### 5. What is schema evolution? How do Avro and Parquet handle a new field?

- **Schema evolution** is changing the schema over time (adding, removing or renaming fields, widening types) while old data stays readable and old and new programs keep working.
- **Avro:** every file (or message) is read with the **writer schema** (stored in the file header, or in a schema registry for Kafka) and the **reader schema** (what the program wants). Fields are matched by name; fields only in the writer schema are skipped; fields only in the reader schema take their **default**. Our three old orders read with a schema that added `currency` (default `"BRL"`) came back with `'currency': 'BRL'`; a field without a default raised `SchemaResolutionError`. Registries enforce **compatibility rules**: backward (new readers read old data), forward (old readers read new data), full (both).
- **Parquet:** each file has its own schema in the footer. New files can add a column; a reader that combines old and new files merges the schemas and fills the missing column with nulls. Renaming or changing a type is harder; table formats such as **Iceberg** and **Delta Lake** track columns by id and add proper schema evolution on top of Parquet files.
- **CSV and JSON** have no schema to evolve: a new column shifts CSV positions (dangerous), and a new JSON field appears silently.

#### 6. How would you read one 10 GB CSV file with 8 processes in Python?

- Check first: is it **uncompressed**, and can values contain **line breaks**? If it is gzipped, decompress it once (or re-save it in pieces) first; if values can contain line breaks, a byte split is unsafe, and you read it once, convert it to Parquet, and parallelize on that.
- Cut the file size into 8 **byte ranges**. Each worker, in its own **process** (`multiprocessing.Pool`, because Python threads share one interpreter lock for Python code), finds the whole lines that **start** in its range: seek to `start - 1`, skip to the end of that line, then read until the line that holds byte `end - 1` is finished. The first worker skips the header and every worker gets the column names.
- Each worker parses its bytes (the `csv` module, or pyarrow's CSV reader on the bytes) and returns a small result: counts and sums, not the rows themselves, because sending millions of rows between processes costs more than the work.
- The parent **combines** the 8 results (add counts and sums; for an average add sums and counts, then divide).
- Check the result against a single-process run on a sample. Our lab did exactly this: 4 processes, 0.08 s against 0.36 s, same rides and same total fare (`whole_lines_in_range()` in `split_and_schema.py`).
- In practice pyarrow's CSV reader already splits a file among threads in C++ (0.10 s with 8 threads), and DuckDB and Polars do too; write your own split when you need custom logic or several machines.

---

<!-- nav:start -->
**Previous:** [085 · Idempotency: safe to run twice](085-idempotency-safe-to-run-twice.md) · **Next:** [087 · Inside a Parquet file](087-inside-a-parquet-file.md) · [Phase 08: The first pipeline](README.md) · [Roadmap](../../ROADMAP.md)

**Next milestone:** *Your pipeline runs by itself every night.* (Run it every night: cron, in 6 iterations)
<!-- nav:end -->
