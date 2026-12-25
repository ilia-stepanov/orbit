# 018 · Drill: count things with Python

`DE` · `Drill` · [Phase 01: The shop's database](README.md) · 30 minutes

**Goal:** solve the most common Python task of data engineering interviews against the clock: read a log file of a million lines, count the requests of every address with a dictionary, and find the ten busiest. Then measure on this server how the running time and the memory grow with the size of the input, and say it in big O notation.

**You will learn:** how a dictionary (a hash map) finds a key in the same short time whether it holds ten keys or a million; four ways to count with it (`get`, `if ... in`, `defaultdict`, `Counter`); how to find the top k by sorting everything or with a heap, and why the heap wins; the "two sum" puzzle and how a dictionary turns a slow answer into a fast one; what big O notation, time complexity and space complexity mean, and the complexity of the everyday operations on lists and dictionaries; why reading a file line by line keeps the memory small.

**Words you need first:**

- **Python, list, loop, function:** Python is the programming language of this course. A **list** holds values in order, `[300, 120, 500]`; a **for loop** does the same steps for each value of a list; a **function** is a named piece of code that takes values in and gives a value back (`def name(...)`, `return ...`).
- **pytest:** the tool that runs tests, small functions that check that code gives the right answers. `uv run pytest FOLDER` runs the tests of one folder (`uv` is the tool that runs Python with the project's packages).
- **IP address:** the number that names a computer on a network, written as four numbers with dots, such as `10.37.201.18`.
- **Status code:** the three-digit number at the start of every answer of a web server: 200 OK, 422 the request is not valid, 500 something broke in the server ('Serve the model as an API').
- **GROUP BY:** the SQL clause that puts rows with the same value into one group, so that `count(*)` counts each group ('SELECT and the order of execution'). This page does the same in Python.
- **Hash table:** a lookup table that says quickly whether a value is in it; PostgreSQL built one for `UNION` and for `NOT IN` ('Joins and their traps', 'NULL: the value that is not there'). This page opens it up.
- **Median:** the middle value of several measurements after sorting them, so that one slow run does not count much.

> **From Ada, security and privacy:** Since the assistant answers shoppers on our website, the model server writes one line for every request into its access log, with the address of the computer that sent it. Last week the server got slow, and I suspect that a few addresses send far more requests than any person could: a bot copying our answers, or a program stuck in a loop. Please find the ten addresses with the most requests in this week's log, a million lines, and tell me whether your script will still be fast when the log is ten times bigger.

## How to use this page

Everything for this iteration is on this one page. Work from top to bottom, and do not look at the answers before you have answered.

| Step | What you do | Time |
|---|---|---|
| [Quiz before](#quiz-before) | Answer 10 questions about earlier iterations, then check them | 5 min |
| [Theory](#theory) | Read the ideas behind this iteration | 5 min |
| [Practice](#practice) | Make the log, fill six gaps against the clock, run them on a million lines, read the timings | 10 min |
| [Quiz after](#quiz-after) | Answer 10 questions about what you did, then check them | 5 min |
| [Interview questions](#interview-questions) | Answer two out loud, then compare with the model answers | 5 min |
| [Finish](#finish) | Write down your scores and what you measured, and save your work | 2 min |
| [Answers](#answers) | All the answers, at the end of the page | |

## Quiz before

All 10 questions come back to what earlier iterations taught. Most are from this phase, because this drill does in Python what the database did for us: counting in groups, hash tables, indexes, doing work once instead of once per row. Three come from further back: how the model writes its answer, what a status code says, and why retrying at once hurts a server. Each one is marked *review* with the iteration it comes from. Write your answer on the **Your answer** line under each question, or run `uv run python scripts/quiz.py 018` to answer by clicking. Answer all 10 first, and only then check them in [Answers: quiz before](#answers-quiz-before) at the end of this page.

A few words used below: a **table** of a database holds data in rows (records) and columns (kinds of values); a **query** is a question written in SQL, the language of databases; a **client** is a program that sends requests to a **server**, a program that runs all the time and answers them.

**1.** *(review: 'Transactions and isolation')* Two programs count visits in the same row of a table. Each one reads the counter (100), adds 1 in its own memory, and writes 101 back. Two visits happened, but the counter says 101. What is this called?

- A. A dirty read
- B. A lost update: both read the same old value, and the second write wiped out the first
- C. A deadlock
- D. A phantom read

**Your answer:**

**2.** *(review: 'SELECT and the order of execution')* `ORDER BY items_sold DESC LIMIT 10` lists the ten best sellers. The sellers in places 10 and 11 both sold 50 items. What can happen, and what fixes it?

- A. Either of the two may be the one shown, and another day the other one; a **tie-breaker** (a unique column added at the end of ORDER BY, such as `seller_id`) makes the order always the same
- B. Both are shown, so the answer has 11 rows
- C. The database stops with an error about equal values
- D. The seller who was added to the table first is always shown

**Your answer:**

**3.** *(review: 'NULL: the value that is not there')* "Orders without a review" with `NOT IN` took 96 ms while the list of reviewed orders fitted into a **hash table** in memory. With less memory allowed, the same query was stopped after 120 seconds, unfinished. Why such a difference?

- A. With less memory the database read the table from disk a thousand times
- B. The second query had a NULL in its list and went round in a loop
- C. 120 seconds is the time it takes to load more memory
- D. With the hash table, "is this order in the list?" is one quick lookup; without it, each of 99,441 orders was compared with up to 99,224 ids one by one, about 10 billion comparisons

**Your answer:**

**4.** *(review: 'Joins and their traps')* You join `orders` with `order_items` and then count rows per customer to find the most active ones. A customer with one order of three items gets the count 3. Why?

- A. The join counts every customer three times
- B. The customer placed three orders
- C. **Fan-out**: the order meets three partner rows in `order_items` and appears once for each of them, so a count of rows after the join counts items, not orders
- D. count(*) counts the columns, not the rows

**Your answer:**

**5.** *(review: 'Joins and their traps')* On the cities of customers and sellers, `UNION` took 26.9 ms and `UNION ALL` 6.7 ms. (Both put the rows of two queries one under the other.) Why is `UNION` slower?

- A. UNION reads both tables twice
- B. UNION must remove repeated rows, so it builds a hash table of all 102,536 cities to find the repeats; UNION ALL keeps every row and does no such work
- C. UNION ALL uses an index and UNION cannot
- D. UNION sorts the answer by city name for the user

**Your answer:**

**6.** *(review: 'Indexes and query plans')* Looking for one zip code area among the 1,000,163 rows of `geolocation`, the query read 8,647 pages (blocks of 8 kB) without an index, and 4 pages with a **B-tree** index. How can 4 pages be enough?

- A. The index keeps the answers of earlier queries
- B. The index keeps the values sorted in a short, wide tree: from the root, each step chooses one page one level lower, so a million rows need only about three levels
- C. The index holds a copy of the whole table, compressed
- D. The database guessed the right page from the statistics

**Your answer:**

**7.** *(review: 'CTEs, subqueries and views')* "Sellers with at least 100 items" took 20.3 seconds as a **correlated subquery** (a query inside a query that uses the outer query's current row) and 21.4 ms with `GROUP BY`. What made the first one so slow?

- A. Subqueries are always slower than GROUP BY
- B. The subquery returned too many columns
- C. The inner count ran once for each of the 3,095 sellers and read all 112,650 items each time, about 349 million rows; GROUP BY read the items once and counted every seller in the same pass
- D. GROUP BY used a materialized view

**Your answer:**

**8.** *(review: 'Tokens and generation')* One request to the model server had a prompt of 1,000 **tokens** (the pieces of text a model reads and writes) and an answer of 100 tokens. Which part takes most of the time, and why?

- A. Reading the prompt, because it has ten times more tokens
- B. Both take the same time, because each token costs the same
- C. Writing the answer: the model writes one token after another, each needing the one before, while it reads the whole prompt at once, in parallel
- D. Cutting the text into tokens

**Your answer:**

**9.** *(review: 'Serve the model as an API')* Which status code in an access log says that something broke inside the server itself, not that the request was wrong?

- A. 500
- B. 200
- C. 404
- D. 422

**Your answer:**

**10.** *(review: 'A client that survives errors')* A client gets the answer 503 ("too busy") and sends the same request again at once, again and again, without waiting. What does that do?

- A. Nothing: the server answers each copy the same way
- B. It gets the answer faster, because the server sees the client is in a hurry
- C. It makes the requests **idempotent** (safe to repeat)
- D. It adds load to a server that is already overloaded; many such clients make a **retry storm**. The fix is to wait longer after each failure (**exponential backoff**), with a random part (**jitter**), and to stop after a few attempts

**Your answer:**

**Done?** Check yourself in [Answers: quiz before](#answers-quiz-before), then come back and read the theory.

## Theory

How to count with a dictionary, how to find the top ten, how to say how fast a solution is, and what that looks like on a real log of a million lines. Every new word is explained the first time it appears.

### 1. The task, and the questions to ask before you write code

An **access log** is a text file in which a web server writes one line for every request it answers. Ours comes from the model server of 'Serve the model as an API', at a time when the assistant answers shoppers. It is made up, by a script with a fixed start for its random numbers, so everyone gets the same file; its addresses come from the private range `10.x.x.x`, which never appears on the public internet, so no real person's address is in it. One line:

```
10.37.201.18 - - [07/Dec/2026:00:01:06 +0000] "POST /v1/chat/completions HTTP/1.1" 200 1762 318 353 19.799
```

From left to right: the **IP address** of the sender; two fields web servers keep for old reasons (always `-`); the time; the request (the method `POST`, the path `/v1/chat/completions`, the version of HTTP, the language of the web); the status code `200`; the size of the answer in bytes; and three fields of our own: the prompt tokens, the answer tokens and the seconds the request took. Up to the size, this is the **common log format** that web servers such as Apache and nginx have written for decades, so interview logs look like this too.

The task of the interview: *"Parse this log file and return the ten most frequent IP addresses. What is the complexity?"* **Parse** means cutting a line into its fields. Before writing code, a good candidate asks a few short questions, because each answer changes the code:

- **Count what?** All lines, or only the chat requests? The health check (a monitor that asks "are you alive?" every few seconds) is not a person.
- **Equal counts?** If places 10 and 11 have the same count, which one is shown? We choose: equal counts are ordered by the address, as text, smallest first: a tie-breaker, as in ORDER BY.
- **How big?** Does the file fit into memory? A million lines do; a year of logs may not.
- **Bad lines?** A half-written last line, an empty line: skip them or stop?
- **One address is not one person.** A mobile network puts thousands of phones behind one address; a company's office shows as one address too.

### 2. The dictionary, a hash map

A Python **dictionary** (`dict`) stores pairs of a **key** and a **value**: `{"10.0.0.2": 40320, "10.37.201.18": 31870}`. You give it a key, it gives you the value: `counts["10.0.0.2"]` is 40320.

Inside, a dictionary is a **hash map** (also called a **hash table**). Picture a cloakroom with 1,000 numbered hooks and a rule that turns any name into a hook number. You give your coat, the attendant computes the number from your name and hangs it there. When you come back, the attendant computes the same number and goes straight to that hook. Nobody walks along all the hooks.

- The rule is the **hash function**: it turns a key into a big whole number, its **hash**, always the same for the same key. `hash("10.0.0.2")` is one fixed number (Python changes it each time Python starts, for safety, but within one run it never changes).
- The dictionary keeps a table of **slots** and puts each pair into slot number *hash modulo the number of slots* ("modulo" is the remainder of a division: 23 modulo 8 is 7).
- Two keys can land on the same slot: a **collision**. Python then tries other slots in a fixed order until it finds the key or an empty slot. With a good hash function collisions are rare and short.
- When the table gets about two-thirds full, Python makes a bigger table and moves every pair over. That one move is slow, but it happens rarely, so on average adding a key stays fast.

So a lookup takes about the same time for 10 keys or 10 million: compute the hash, go to the slot, compare one or two keys. We measured it (practice, step 4): asking whether an address that is not there is in the list of the first 10,000 addresses took **112.5 µs** (microseconds, millionths of a second), because a list has no such rule and must compare the address with every item; with 1,000,000 items, **12,679 µs**: a hundred times more items, a hundred times more time. The same question to a dictionary took **30 ns** (nanoseconds, billionths of a second) with 10,000 keys and **35 ns** with a million.

Two limits: a key must be **hashable**, that is, it must never change (text, numbers and **tuples**, fixed groups of values in round brackets such as `(318, 353)`, can be keys; a list cannot, because changing it would change its hash and lose it in the table). And "fast on average" is not "fast always": if many keys had the same hash, every lookup would walk through all of them. That is the **worst case**, and attackers have used it against web servers by sending keys made to collide; this is why Python mixes a random number into the hash of text at each start.

### 3. Counting with a dictionary

Counting is the same idea as `GROUP BY ... count(*)` in SQL, and PostgreSQL often runs it the same way, with a hash table: one row (here one line) at a time, find the group's counter, add 1.

```python
counts = {}
for line in lines:
    ip = line.split(" ", 1)[0]  # the text before the first space: the address
    counts[ip] = counts.get(ip, 0) + 1  # get(ip, 0): its count so far, or 0 if new
```

`counts[ip] += 1` alone fails the first time an address appears, with a `KeyError` (the error "this key is not in the dictionary"), because there is nothing to add 1 to yet. Four ways around it, all correct:

| Way | Code | 1,000,000 addresses (median of 7) |
|---|---|---|
| `get` with a start value | `counts[ip] = counts.get(ip, 0) + 1` | 158 ms |
| Ask first | `if ip in counts: counts[ip] += 1` / `else: counts[ip] = 1` | 166 ms |
| `defaultdict` | `counts = defaultdict(int)`, then `counts[ip] += 1` | 176 ms |
| `Counter` | `counts = Counter(ips)` | 132 ms |
| No dictionary: sort, then count runs | `sorted(ips)`, then count each run of equal neighbours | 603 ms |

A **defaultdict** is a dictionary that creates a missing key itself, with the value its maker function gives: `int()` is 0. A **Counter** is a dictionary made for counting, from Python's **module** (a file of ready-made code that a program loads with `import`) `collections`, which holds extra kinds of containers and comes with Python: `Counter(ips)` counts a whole list in one call, a missing key counts as 0, and `most_common(10)` gives the ten biggest counts. It was the fastest here because its counting loop is written in C (the language Python itself is written in). In an interview, write `Counter` and say that you know the plain loop behind it.

The last row counts without a dictionary: sort all addresses so that equal ones sit next to each other, then count each run, which is what the commands `sort | uniq -c` of the shell (the command line of the terminal) do. It works, and it needs no table in memory beyond the sorted list, but sorting costs more than counting: 603 ms.

### 4. Big O notation: how the work grows

**Time complexity** says how the number of steps of a solution grows when the input grows. **Space complexity** says the same about the memory it needs. Both are written in **big O notation**: O(n) is read "O of n" or "order n", where n is the size of the input (here, the number of lines).

| Notation | Read it | Twice the input means | Example from this page |
|---|---|---|---|
| O(1) | "constant" | the same time | looking up a key in a dictionary: 30 to 35 ns at every size |
| O(log n) | "log n" | one step more | finding a value in a B-tree or by halving a sorted list |
| O(n) | "linear" | twice the time | counting with a dictionary; `x in list` |
| O(n log n) | "n log n" | a little more than twice | sorting |
| O(n²) | "n squared" | four times the time | two sum with two loops inside each other |

**log n** here means log base 2: how many times you can halve n until 1 is left. log₂ 8 = 3 (8, 4, 2, 1). log₂ 1,000,000 ≈ 20. So for a million lines: O(n) is about a million steps, O(n log n) about 20 million, O(n²) a million million (10¹²), which in Python would take days.

Three rules for reading and writing big O:

- **Keep only the part that grows fastest, and drop constant factors.** A solution that reads the file twice does 2n steps: still O(n). n² + n is O(n²), because for big n the n² part is almost everything. Big O tells how the time *grows*, not how many seconds it takes.
- **Name every size.** Our log has n lines and u different addresses (u for "unique"). Counting is O(n); sorting the counts is O(u log u). The whole solution is O(n + u log u). Since u is at most n, you may say O(n log n) in the worst case, but on our log u = 155,155 and n = 1,000,000.
- **Say the average and the worst case.** A dictionary lookup is O(1) on average and O(n) in the worst case, when all keys collide.

**What the measurement adds.** Big O counts steps, but steps do not all cost the same. Counting 10,000 addresses took 80 ns per line; counting a million took 144 ns per line (practice, step 4). Linear growth would give the same time per line at every size. The most likely reason: the processor keeps recently used memory in small, very fast **caches**, near the processor. A table of 8,070 addresses mostly fits into them; 155,155 addresses and the million separate text objects of the addresses do not, so more lookups wait for the slower main memory. Sorting and counting grew from 508 to 563 ns per line: log₂ n grows from 13.3 to 19.9 between these sizes, but most of the work per line (building and comparing text objects) does not depend on n, so the growth is small. Big O still decides the big picture: in part 2, a hundred times more items made the list a hundred times slower and the dictionary no slower at all.

**The everyday operations** (from the Python wiki's page on time complexity, for CPython, the usual Python):

| Operation | List | Dictionary or set |
|---|---|---|
| Read or write item i, `a[i]` / value of key, `d[k]` | O(1) | O(1) on average |
| Add at the end, `a.append(x)` / add a key, `d[k] = v` | O(1) on average ("amortized": now and then a slow move to a bigger block, rarely enough that the average stays O(1)) | O(1) on average |
| Is it there? `x in a` / `k in d` | O(n): compares item by item | O(1) on average |
| Remove the last, `a.pop()` / remove a key, `del d[k]` | O(1) | O(1) on average |
| Insert or remove at the front, `a.insert(0, x)`, `a.pop(0)` | O(n): every item moves one place | does not apply |
| Sort, `sorted(a)` | O(n log n) | does not apply |

A **set** is a dictionary with keys only, `{"10.0.0.2", "10.0.0.12"}`: the fast answer to "have I seen this before?".

### 5. The top k: sort everything, or keep only the best k

After counting we have u = 155,155 pairs (address, count) and want the ten biggest: the **top k**, with k = 10.

**Sort everything:** `sorted(counts.items(), key=lambda pair: (-pair[1], pair[0]))[:10]`. `counts.items()` gives the (address, count) pairs. `key=` tells `sorted` what to compare: a `lambda` is a small function written in one line, here "for each pair, give (minus the count, the address)". Sorting puts small values first, so minus the count brings the biggest count to the front, and for equal counts the address decides, as text: `"10.0.0.11"` comes before `"10.0.0.2"`, because text is compared letter by letter and `"1"` comes before `"2"`. `[:10]` keeps the first ten. Time O(u log u), even though we throw away all but ten.

**A heap:** a **heap** is a list kept in a special order, a tree written row by row into the list: the item at position i has its two children at positions 2i + 1 and 2i + 2, and every item is smaller than its children. So the smallest item is always at position 0, and adding an item or removing the smallest takes about log₂(size) steps: the item moves up or down one row at a time. Python's module `heapq` keeps a list in this order.

To find the ten biggest counts, keep a heap of at most ten items. Its top, position 0, is the weakest of the ten best so far, like a club with ten seats where the weakest member sits by the door. For each new count: if it is not bigger than the weakest member, it is thrown away after one comparison, which is what happens to almost all of them; if it is bigger, the weakest leaves and the new one takes a seat, about log₂ 10 ≈ 3 steps. Time O(u log k), and memory for only k items: O(k).

```python
heap = []  # at most k (count, address) pairs
for ip, n in counts.items():
    if len(heap) < k:
        heapq.heappush(heap, (n, ip))  # not full yet: take it
    elif n > heap[0][0]:  # beats the weakest of the k best?
        heapq.heapreplace(heap, (n, ip))  # the weakest leaves, the new one comes in
top = sorted(heap, reverse=True)  # sort only the k winners
```

`heapq.nsmallest(k, items, key=...)` does the same in one call. With the key (minus the count, the address), "smallest" means "the most requests", and Python's documentation promises the same result as `sorted(items, key=key)[:k]`. `Counter.most_common(k)` uses `heapq.nlargest`, the mirror function, with the count as key; it orders equal counts by the order in which they were first seen, not by our rule.

Measured on our 155,155 counts (practice, step 4), medians of 7 runs: sort everything **189 ms**, `heapq.nsmallest` **21 ms**, the hand-written heap **9.7 ms**, `Counter.most_common(10)` **8.3 ms**. The last two are faster than `nsmallest` because they do not build a (minus count, address) pair for every item.

**One more way, for "top k frequent" puzzles:** **bucket sort by count**. A count can be at most n, so make a list of n + 1 buckets, put each key into the bucket of its count, and walk from the biggest bucket down until you have k keys. Time O(n), with memory for n + 1 buckets. It is the textbook answer to the puzzle *Top K Frequent Elements* on LeetCode (a website of coding puzzles that people use to practice for interviews); in real work, `Counter.most_common` or a heap is the usual choice.

### 6. Two sum: trade memory for time

The classic of coding interviews: given a list of numbers and a target, find two positions whose numbers add up to the target. The Orbit version: the numbers are the token counts of waiting requests, and the target is the room left in a batch.

**Two loops inside each other** try every pair: for 1,000 numbers about 1,000 × 999 / 2 ≈ 500,000 pairs. Time O(n²), memory O(1) (nothing extra). Measured with lists that have no answer, so every pair must be tried: 1,000 numbers **22.5 ms**, 2,000 **94.5 ms**, 4,000 **390 ms**. Each doubling made it about four times slower, as n² says.

**One pass with a dictionary:** walk through the list once. For each number, the partner it needs is *target − number*. If the partner was already seen, the pair is found; if not, remember this number and its position in a dictionary `seen`.

```python
seen = {}  # number already passed -> its position
for j, number in enumerate(numbers):  # enumerate gives the position j too
    partner = target - number
    if partner in seen:  # O(1) on average
        return (seen[partner], j)
    seen[number] = j
return None
```

Worked example: numbers [300, 120, 500, 380], target 500. j = 0: partner 200, not seen; remember 300. j = 1: partner 380, not seen; remember 120. j = 2: partner 0, not seen; remember 500. j = 3: partner 120, seen at position 1: the answer is (1, 3), and 120 + 380 = 500.

Time O(n), memory O(n): the dictionary may hold every number. Measured: 1,000 numbers **0.11 ms**, 2,000 **0.23 ms**, 4,000 **0.46 ms**: twice the input, twice the time, and at 4,000 numbers about 850 times faster than two loops. This is the most common trade in coding rounds: spend memory on a dictionary to save time.

**3Sum** (three numbers that add up to zero) is the next step: sort the list (O(n log n)), then for each number walk two pointers, one from the left and one from the right of the rest, moving the left one up when the sum is too small and the right one down when it is too big. Time O(n²), better than the O(n³) of three loops.

### 7. Big files: read line by line, cut only what you need

Two lessons from the measurements (practice, step 4):

**Memory.** `file.readlines()` puts every line into one list: **153.8 MB** of Python objects for our 104 MB file (each text object carries about 50 bytes of bookkeeping besides its letters). The list of the million addresses alone took **61.9 MB**. A `for line in file:` loop instead reads one line at a time; only the dictionary of counts stays, **12.2 MB** for 155,155 addresses. So the space complexity of the streaming solution is O(u), not O(n): it grows with the number of different addresses, not with the number of lines. The top ten itself is O(k): 10 pairs. An object that gives values one at a time, like an open file, is an **iterator**; a function that does so with `yield` (hand out one value, pause, go on when the next is asked for) is a **generator**.

**Cutting.** Reading the million lines took **100 ms**. Cutting each line only at its first space, `line.split(" ", 1)[0]`, took **164 ms**; cutting each into all 13 fields, `line.split()`, **438 ms**. The whole job (read, cut once, count, top ten) took **427 ms**. The `task.py` of the practice cuts every line into all its fields and builds a record from them, and reads the file twice (once for requests, once for tokens): **3.8 s** (median of 5 runs of the solution). Parsing, not counting, was the expensive part. Cut only what you need, and read the file once.

**Ten times bigger?** The work is O(n) in the lines and O(u) in memory, so ten times the lines means about ten times the time. We checked with a log of 10 million lines (1,044 MB) made by the same script: the whole job took **4.19 s** (median of 3 runs), 9.8 times the 427 ms of a million lines, and the dictionary grew only from 12.2 to **18.5 MB**, because the 10 million lines come from 197,822 different addresses. The list of all lines would have taken 1,543 MB.

**Bigger than memory?** When even the dictionary does not fit (billions of different keys), split the work: send each line to one of, say, 100 files chosen by the hash of its key, so that all lines of one address land in the same file; count each file on its own and merge the top tens. This is what MapReduce and Spark (systems that split such work over many computers) do, and what `GROUP BY` does when PostgreSQL's hash table runs out of `work_mem` (the memory one step of a query may use). If an approximate answer is enough, small summaries such as the **Count-Min sketch** (a small table of counters filled through several hash functions) find the most frequent keys in a fixed amount of memory.

### Key terms

| Term | Meaning |
|---|---|
| **Access log** | A text file in which a web server writes one line for every request: who, when, what, and how it went |
| **Common log format** | The layout of access log lines that Apache and nginx have used for decades: address, two dashes, time, request, status, size |
| **Parse** | Cut a line of text into its fields |
| **Dictionary (dict)** | Python's table of key -> value pairs, built as a hash map |
| **Hash map / hash table** | A table that computes from each key the slot where it lives, so a lookup takes about the same time at any size |
| **Hash function / hash** | The rule that turns a key into a big whole number / that number; always the same for the same key |
| **Collision** | Two keys that land on the same slot of a hash table; the table then tries other slots |
| **Hashable** | A value that never changes, so it can be a key: text, numbers, tuples; not lists |
| **Set** | A dictionary with keys only: the fast answer to "have I seen this?" |
| **defaultdict** | A dictionary that creates a missing key with a start value, such as 0 for defaultdict(int) |
| **Counter** | A dictionary from collections made for counting; most_common(k) gives the k biggest counts |
| **Heap** | A list kept as a tree in which every item is smaller than its children, so the smallest is at position 0; adding or removing takes about log₂(size) steps |
| **heapq** | Python's module that keeps a list in heap order: heappush, heapreplace, nsmallest, nlargest |
| **Top k** | The k items with the biggest (or smallest) values, such as the ten busiest addresses |
| **Bucket sort by count** | Putting each key into a bucket numbered by its count, then reading the buckets from the biggest; O(n) top k |
| **Big O notation** | O(...): how the work grows with the size n of the input, keeping only the fastest-growing part, without constant factors |
| **Time complexity / space complexity** | How the number of steps / the memory grows with the input |
| **O(1), O(log n), O(n), O(n log n), O(n²)** | Constant, logarithmic, linear, "n log n" (sorting), quadratic (every pair) |
| **Average case / worst case** | The usual cost / the cost on the most unlucky input, such as a dictionary whose keys all collide |
| **Amortized** | On average over many operations, although one of them is now and then slow, such as list.append |
| **Two sum** | The puzzle of finding two numbers with a given sum; one pass with a dictionary, O(n) |
| **Cache (of the processor)** | Small, very fast memory near the processor for recently used data; a table that no longer fits gets slower per step |
| **Iterator / generator** | An object that gives its values one at a time, such as an open file / a function that does so with yield |

### Common mistakes

- Writing `counts[ip] += 1` on a plain dictionary: the first new address raises `KeyError`. Use `get(ip, 0)`, `defaultdict(int)` or `Counter`.
- Checking `if ip in some_list` inside the loop: that is O(n) for each line, O(n²) in total. Use a set or a dictionary.
- Sorting all counts to keep ten. It works, but it is O(u log u); a heap is O(u log k), nine times faster on our counts.
- Forgetting the tie rule. `Counter.most_common` orders equal counts by first appearance; if the order matters, say your rule and sort by (minus count, key).
- Reading the whole file with `readlines()` or `read()` when a `for line in file` loop is enough: 153.8 MB instead of 12.2 MB here, and a crash for a file bigger than memory.
- Cutting every line into all its fields when you need one: `split()` took 438 ms, `split(" ", 1)` 164 ms.
- Saying "O(n)" without saying what n is. Name the sizes: n lines, u different keys, k results.
- Saying a dictionary is "always O(1)". It is O(1) on average; the worst case, with many collisions, is O(n).
- Counting the health check as a person. Ask what should be counted before you count it.
- Using a list as a dictionary key: a list can change, so it is not hashable; use a tuple.

### Read more

- Python documentation, [*collections*](https://docs.python.org/3/library/collections.html): `Counter`, `defaultdict` and the rest.
- Python documentation, [*heapq: Heap queue algorithm*](https://docs.python.org/3/library/heapq.html): the heap functions, with the promise that `nsmallest` equals `sorted(...)[:n]`.
- Python wiki, [*TimeComplexity*](https://wiki.python.org/moin/TimeComplexity): the cost of every operation on lists, dictionaries and sets in CPython.
- Python tutorial, [*Data Structures*](https://docs.python.org/3/tutorial/datastructures.html): lists, sets, dictionaries and looping over them.

## Practice

Everything runs in one **terminal** (the text window where you type commands), in the project folder: `cd ~/orbit`. No database and no graphics card are needed.

This is a drill: you write the key lines yourself, against the clock. The task is the file [`gym/018-drill-count-things-with-python/task.py`](../../gym/018-drill-count-things-with-python/task.py), with six gaps marked `# YOUR CODE`, and its tests are in [`test_task.py`](../../gym/018-drill-count-things-with-python/test_task.py) next to it. The solution is in [Answers: practice](#answers-practice); try for the full time before you look.

### 1. Make the log (1 min)

[`make_log.py`](../../labs/018-drill-count-things-with-python/make_log.py) writes the made-up access log of a week: one million lines, always the same ones, because its random numbers start from a fixed **seed** (the start value of a random number generator). It plants five special clients for you to find, and lets 200,000 shoppers send the rest, some much more than others. The file goes to `data/logs/access.log`; the folder `data/` is left out of git (`.gitignore` says so), so the 104 MB stay on this computer.

```bash
uv run python labs/018-drill-count-things-with-python/make_log.py
head -3 data/logs/access.log
```

`head -3` prints the first three lines of a file. What we got:

```
Wrote 1,000,000 lines (104 MB) to data/logs/access.log in 7.4 s
10.108.114.161 - - [07/Dec/2026:00:00:00 +0000] "POST /v1/chat/completions HTTP/1.1" 200 618 313 67 5.035
10.119.206.250 - - [07/Dec/2026:00:00:00 +0000] "POST /v1/chat/completions HTTP/1.1" 200 826 286 119 6.943
10.197.248.158 - - [07/Dec/2026:00:00:01 +0000] "POST /v1/chat/completions HTTP/1.1" 200 1406 387 264 14.924
```

### 2. Fill the six gaps, against the clock (6 min)

Set a timer for six minutes: in an interview this part has to be quick. Open `task.py`. `parse_line()` is ready: it cuts a line into a `Request` with the fields `ip`, `method`, `path`, `status`, `prompt_tokens`, `answer_tokens` and `seconds`. The gaps, each one to three lines:

1. `count_requests_per_ip`: count with a plain **dictionary** (Python's table of key -> value) and `get`.
2. `count_with_counter`: the same in one line with **Counter** (a dictionary made for counting).
3. `tokens_per_ip`: a sum per address instead of a count.
4. `top_k_by_sorting`: sort all pairs by (minus count, address) and keep k.
5. `top_k_with_heap`: the same answer with `heapq.nsmallest`, which keeps only k items in a **heap** (a list whose smallest item is always first).
6. `find_pair_with_sum`: two sum in one pass, with a dictionary of the numbers already seen.

Run the tests as often as you like:

```bash
uv run pytest gym/018-drill-count-things-with-python
```

**pytest** (the tool that runs tests) prints a dot for each test that passes and an `F` for each that fails, with the line that failed. Before you write anything: `13 failed, 3 passed` (the three that pass test the ready `parse_line` and the cases where an empty answer happens to be right). When all your lines are right: `16 passed`. Two tests check more than the answer: one replaces `sorted` inside `task.py` with a trap during the test, so `top_k_with_heap` fails if it sorts everything; one gives `find_pair_with_sum` 20,000 numbers and fails if it takes a second or more (two loops inside each other took about 10 seconds there).

### 3. Run it on a million lines (1 min)

```bash
uv run python gym/018-drill-count-things-with-python/task.py data/logs/access.log
```

```
1,000,000 requests from 155,155 addresses
address           requests        tokens
10.0.0.2            40,320             0
10.37.201.18        31,870    20,701,413
10.0.0.12           24,610    17,731,748
10.88.4.150         18,340     1,194,736
10.140.0.1          12,090     8,726,712
10.204.98.31           368       203,799
10.72.185.151          366       214,671
10.121.132.55          285       168,953
10.37.213.158          260       169,056
10.154.167.150         254       106,347
Two passes over the file and the top ten took 3.8 s
```

Read it as Ada would. The top five are far above everyone else, but they are not all attackers (the generator planted them, and its comments say what each one is; check yourself with `grep -m 3 ADDRESS data/logs/access.log`, which prints the first three lines that contain the address):

- `10.0.0.2`: 40,320 requests and 0 tokens. All `GET /health`, every 15 seconds for a week (7 × 24 × 3600 / 15 = 40,320): the health check. Not a person; leave it out of the count.
- `10.37.201.18`: 31,870 chat requests, day and night, with long answers: 20.7 million tokens, more than anyone. The bot Ada suspected.
- `10.0.0.12`: Orbit's own support tool (addresses `10.0.x.x` are Orbit's machines). Busy, but allowed.
- `10.88.4.150`: 18,340 requests but only 1.2 million tokens: most of its lines end in `503`, and it tries again at once. The program stuck retrying, the retry storm of 'A client that survives errors'.
- `10.140.0.1`: a mobile network, thousands of shoppers behind one address. Blocking it would block real customers.
- Then the busiest real shoppers, with a few hundred requests each in a week.

### 4. Measure (2 min)

[`time_counting.py`](../../labs/018-drill-count-things-with-python/time_counting.py) has its own finished versions of every way to count and to take the top ten, so it works before you fill your gaps, and it times them on the same log. Every time is a **median** (the middle value after sorting) of 7 runs, because other programs share this server. It takes under a minute:

```bash
uv run python labs/018-drill-count-things-with-python/time_counting.py
```

Ours (shortened):

```
1. The whole job on data/logs/access.log (median of 7 runs)
   read + count + top ten (cut at the first space)      427 ms
   only reading the lines                               100 ms
   only cutting: split(' ', 1)[0] (one cut)             164 ms
   only cutting: split() (all 13 pieces)                438 ms
2. Counting 1,000,000 addresses (median of 7 runs)
   dict with get()                        158 ms
   dict with "if in"                      166 ms
   defaultdict(int)                       176 ms
   Counter(ips)                           132 ms
   sort everything, count the runs        603 ms
3. The top ten of 155,155 counts (median of 7 runs)
   sort everything, keep 10             189.2 ms
   heapq.nsmallest(10, ...)              21.0 ms
   Counter.most_common(10)                8.3 ms
   a heap of 10, by hand                  9.7 ms
4. Growth: the first n lines (median of 7 runs; ns = nanoseconds per line)
           n  addresses  dict count         sort+count          top: sort  top: heap
      10,000     8,070      0.8 ms  80 ns      5.1 ms  508 ns      6.2 ms      1.0 ms
     100,000    53,686     12.7 ms 127 ns     50.4 ms  504 ns     50.9 ms      6.5 ms
   1,000,000   155,155    144.0 ms 144 ns    562.5 ms  563 ns    188.6 ms     20.9 ms
5. Is a missing address there? (median of 7 runs of 100 lookups, per lookup)
      10,000 items   list     112.5 µs   dict     30 ns
     100,000 items   list    1093.4 µs   dict     30 ns
   1,000,000 items   list   12678.5 µs   dict     35 ns
6. Two sum with no answer (every pair must be ruled out; median of 3 runs)
    1,000 numbers   two loops     22.5 ms   dictionary   0.11 ms
    2,000 numbers   two loops     94.5 ms   dictionary   0.23 ms
    4,000 numbers   two loops    390.0 ms   dictionary   0.46 ms
7. Memory (tracemalloc: what Python's objects take)
   all 1,000,000 lines in a list                    153.8 MB
   the list of 1,000,000 addresses                   61.9 MB
   the dict of 155,155 counts, read line by line  12.2 MB
   the top ten (10 pairs)                            0.1 kB
```

We ran it twice. Most numbers of the second run stayed within about 10% of the first (for example `dict with get()` 142 ms, `sort everything, count the runs` 551 ms, `heapq.nsmallest` 20.5 ms, two loops at 4,000 numbers 386.7 ms); the biggest change was in part 4, where sorting and counting a million addresses took 658 ms instead of 563 ms. The memory numbers were the same to the decimal. Yours will differ a little. **tracemalloc** is Python's own tool that counts the memory its objects take. What to look at:

- **Part 5** is big O in its purest form: the list's time grows with its size (O(n)), the dictionary's does not (O(1)).
- **Part 6:** two loops become four times slower when the input doubles (O(n²)); the dictionary becomes twice as slow (O(n)).
- **Part 3:** sorting 155,155 counts to keep ten is nine times slower than the heap.
- **Part 4:** a hundred times more lines took 180 times longer to count with a dictionary (80 to 144 ns per line: the processor's caches, theory part 4), and 110 times longer to sort and count.
- **Parts 1 and 7:** reading and cutting cost more than counting, and the streaming dictionary needs 12.2 MB where the list of lines needs 153.8 MB.

Ada's second question, ten times bigger. We made a log of 10 million lines and ran the same script on it. You can repeat it if you have ten minutes to spare: making the file takes about two minutes, measuring about five, and the file takes 1 GB, so delete it afterwards (`rm` deletes a file):

```bash
uv run python labs/018-drill-count-things-with-python/make_log.py --lines 10000000 --out data/logs/access10m.log
uv run python labs/018-drill-count-things-with-python/time_counting.py --log data/logs/access10m.log --runs 3
rm data/logs/access10m.log
```

The whole job took 4,191 ms (median of 3 runs): 9.8 times as long for 10 times the lines, linear, as O(n) says. The dictionary of counts grew from 12.2 MB to 18.5 MB (197,822 different addresses), while the list of all lines would need 1,543 MB. The answer for Ada: yes, about 4 seconds for 10 million lines, and the memory grows with the number of different addresses, not with the size of the log.

### What you built

- The made-up access log of a week, with five planted clients: [`labs/018-drill-count-things-with-python/make_log.py`](../../labs/018-drill-count-things-with-python/make_log.py)
- Your counting, top-k and two-sum functions, checked by tests: [`gym/018-drill-count-things-with-python/`](../../gym/018-drill-count-things-with-python/)
- The timing of every way to count and to choose the top ten, with growth and memory: [`labs/018-drill-count-things-with-python/time_counting.py`](../../labs/018-drill-count-things-with-python/time_counting.py)
- An answer for Ada: the bot `10.37.201.18` and the stuck client `10.88.4.150`, with the health check, the support tool and the mobile network explained, and a script that stays linear in the size of the log.

## Quiz after

These questions are about what you built and saw. Write your answer on the **Your answer** line under each question. Answer all 10 first, and only then check them in [Answers: quiz after](#answers-quiz-after) at the end of this page.

Reminder: a **dictionary** is Python's table of key -> value pairs, built as a **hash map** (the key itself says where it is stored); a **heap** is a list kept in an order in which the smallest item is always first; **big O** says how the work grows with the size n of the input.

**1.** `counts[ip] = counts.get(ip, 0) + 1` counts correctly, but `counts[ip] += 1` on a plain dictionary fails at the first line. Why?

- A. `counts[ip] += 1` must first read the count of ip, and a new address has none yet, so Python raises KeyError; `get(ip, 0)` gives 0 for a missing key
- B. `+=` does not work on dictionaries at all
- C. `get` sorts the dictionary first
- D. `counts[ip] += 1` adds 1 to every key

**Your answer:**

**2.** Is an address that is not there in the collection? With 10,000 items a list took 112.5 µs and with 1,000,000 items 12,679 µs; a dictionary took 30 ns and 35 ns. Why?

- A. The dictionary was already in memory and the list was on disk
- B. The list compares the address with its items one by one, O(n); the dictionary computes from the address's hash the one slot to look at, O(1) on average
- C. The list was not sorted
- D. Dictionaries keep the answer of the last question

**Your answer:**

**3.** Two sum with two loops inside each other took 22.5 ms for 1,000 numbers, 94.5 ms for 2,000 and 390 ms for 4,000. What explains the factor of four?

- A. Python gets slower when a program runs longer
- B. Bigger numbers take longer to add
- C. The lists of 2,000 and 4,000 numbers did not fit into memory
- D. The loops try every pair, about n × n / 2 of them: twice the numbers make four times the pairs, O(n²)

**Your answer:**

**4.** On 155,155 counts, sorting everything and keeping ten took 189 ms; `heapq.nsmallest(10, ...)` took 21 ms. Why is the heap faster?

- A. It keeps only 10 items: most counts are compared once with the weakest of the ten best and thrown away, O(u log k) instead of the O(u log u) of putting all 155,155 in order
- B. heapq uses the graphics card
- C. The heap gives a different, less exact answer
- D. Sorting is O(n²) in Python

**Your answer:**

**5.** The whole job in `time_counting.py` (read, count, top ten) took 427 ms; your `task.py` took 3.8 s on the same file. Where does the difference come from?

- A. task.py uses a slower kind of dictionary
- B. task.py sorts all the counts
- C. task.py cuts every line into all its fields and builds a record from them, and reads the file twice; time_counting.py cuts each line once, at the first space, and reads it once
- D. task.py prints more lines

**Your answer:**

**6.** Reading the file with `readlines()` took 153.8 MB; counting it line by line kept a dictionary of 12.2 MB. What does the size of the streaming solution depend on?

- A. On the number of different addresses, u = 155,155: space O(u), not on the number of lines
- B. On the size of the file in bytes
- C. On the number of lines, a million
- D. On k, the ten results

**Your answer:**

**7.** The busiest address, `10.0.0.2`, sent 40,320 requests and used 0 tokens. What is it, and what should the count do with it?

- A. The bot that copies our answers: block it first
- B. A shopper with a very good connection
- C. The health check, `GET /health` every 15 seconds for a week; it is not a person, so count only the chat requests, which is a question to ask before writing code
- D. A bug in the log: drop all its lines from the file

**Your answer:**

**8.** Counting with a dictionary took 80 ns per line for 10,000 lines and 144 ns per line for 1,000,000. Which statement is right?

- A. A dictionary is O(n²)
- B. The measurement must be wrong, because O(n) means exactly the same time per line
- C. Python slows down after a million operations
- D. Counting is still O(n) in steps, but a big table and a million text objects no longer fit into the processor's fast caches, so each step waits longer for memory; big O counts steps, not nanoseconds

**Your answer:**

**9.** `sorted(counts.items(), key=lambda pair: (-pair[1], pair[0]))` sorts the (address, count) pairs. What does the key do?

- A. It removes the pairs with a negative count
- B. Sorting puts small values first; minus the count brings the biggest count to the front, and for equal counts the address, as text, decides, so the order is always the same
- C. It sorts by address first and count second
- D. It makes the sort O(n)

**Your answer:**

**10.** The dictionary version of two sum was about 850 times faster than two loops at 4,000 numbers. What does it pay for that?

- A. Nothing: it is better in every way
- B. It can give a wrong pair
- C. Memory: the dictionary `seen` may hold every number, O(n) space, where the two loops need O(1)
- D. It needs the numbers to be sorted first

**Your answer:**

**Done?** Check yourself in [Answers: quiz after](#answers-quiz-after).

## Interview questions

After this iteration you can answer these. Pick two, say your answer out loud in under 2 minutes, then compare with the [model answers](#answers-interview-questions) at the end of this page. In a coding round, also write the code: the model answers have it.

A few words appear in almost every question:

- **Dictionary / hash map:** a table of key -> value pairs in which the key itself, through a **hash function** (a rule that turns it into a number), says where it is stored; a lookup is O(1) on average.
- **Heap:** a list kept as a tree in which the smallest item is always first; adding or removing takes about log₂(size) steps.
- **Big O:** how the time (**time complexity**) or the memory (**space complexity**) grows with the size n of the input: O(1) constant, O(n) linear, O(n log n) sorting, O(n²) every pair.

### Data engineering

**1. Parse this log file and return the ten most frequent IP addresses. What is the complexity?**

*Ask your questions first (what counts, ties, size). Then: read line by line, cut out the address, count, choose the top ten. Give time and space with names for the sizes.*

**2. The log is 200 GB and does not fit into memory. What changes?**

*Reading line by line already keeps the lines out of memory. What if the dictionary itself does not fit? Think of splitting by the hash of the key, and of answers that may be approximate.*

### Coding round (AI and machine learning engineering too)

**3. How does a hash map work? Why is a lookup O(1) on average, and when is it not?**

*Think of the cloakroom: the hash function, the slots, collisions, growing the table, and what an attacker could do.*

**4. Find the k most frequent elements of a list. Would you sort, use a heap, or use buckets?**

*Count first. Then compare O(u log u), O(u log k) and O(n), and say which you would write in an interview and which in real code.*

**5. Two sum: find two numbers in a list that add up to a target. And three numbers that add up to zero?**

*From two loops to one pass with a dictionary. For three numbers, think of sorting first.*

**6. What is the time complexity of the common operations on a Python list, dictionary and set?**

*Indexing, appending, `in`, inserting at the front, sorting; and the words "on average" and "amortized".*

### From the question banks

The folder [questions/](../../questions/) holds three lists of interview questions, with an estimate of how often each one is asked: **AI** (AI engineering), **DE** (data engineering) and **ML** (machine learning engineering). The number is the question's number in its list. This iteration prepares you for the questions below. Ask yourself each one. The last column says where on this page the answer is.

| Bank | Question | Where the answer is |
|---|---|---|
| DE 146 | Parse a log file and aggregate it with a dictionary | [Interview question 1](#answers-interview-questions), [Theory, parts 1 and 3](#1-the-task-and-the-questions-to-ask-before-you-write-code), [Practice, steps 2 and 3](#2-fill-the-six-gaps-against-the-clock-6-min) |
| DE 147 · AI 414 · ML 6 | The top k most frequent elements, with Counter or a heap | [Interview question 4](#answers-interview-questions), [Theory, part 5](#5-the-top-k-sort-everything-or-keep-only-the-best-k), [Practice, step 4](#4-measure-2-min) |
| DE 150 · AI 411 · ML 9 | Two sum and other array puzzles solved with a hash map; 3Sum | [Interview questions 3 and 5](#answers-interview-questions), [Theory, parts 2 and 6](#6-two-sum-trade-memory-for-time) |
| DE 160 · AI 444 · ML 65 | Big O: the complexity of dictionary and list operations, and the time and space of your own solution | [Interview questions 1 and 6](#answers-interview-questions), [Theory, part 4](#4-big-o-notation-how-the-work-grows), [Practice, step 4](#4-measure-2-min) |

## Finish

1. Add a row for this iteration to the [progress table](../README.md#progress), with your two quiz scores and the date, for example:

```
| 018 | [Drill: count things with Python](phase-01-sql-basics/018-drill-count-things-with-python.md) | Drill | 6/10 | 9/10 | 2027-01-12 |
```

2. Add what you measured to the [scoreboard](../../docs/scoreboard.md), with your own numbers from step 4 of the practice (put the next free number in the first column):

```
| N | 018 · Drill: count things with Python | Top ten addresses of a 1,000,000-line access log in Python: read line by line, cut at the first space, count with a dict, heap | 0.43 s | every line cut into all fields, two passes: 3.8 s | `uv run python labs/018-drill-count-things-with-python/time_counting.py` |
| N+1 | 018 · Drill: count things with Python | Top ten of 155,155 counts with heapq.nsmallest | 21 ms | sorting all counts: 189 ms | `uv run python labs/018-drill-count-things-with-python/time_counting.py` |
```

3. Update the counts in the README (how many iterations you have finished, how ready you are for each interview, how far the next milestone is):

```bash
uv run python scripts/build_roadmap.py
```

4. Save a snapshot of your work in git (the project's history) and upload it. The log in `data/` stays out of git on its own:

```bash
git status
git add -A
git commit -m "Iteration 018: drill, count things with Python"
git push
```

## Answers

Open each part only after you have answered its questions.

### Answers: quiz before

**1. B.** Taught in 'Transactions and isolation', theory parts 2 and 5: a **lost update** happens when two transactions read the same value, each computes a new one from it, and the second write wipes out the first. The fix there was one atomic `UPDATE ... SET n = n + 1`, or a lock. This drill counts in one program, one line after another, so it cannot happen here; it comes back when several workers count at the same time.
*Why not the others:* A: a dirty read is reading a change nobody has committed yet; both programs read a committed 100. C: a deadlock is two transactions waiting for each other forever; nobody waited here. D: a phantom read is a search that finds a different set of rows the second time.

**2. A.** Taught in 'SELECT and the order of execution', theory part 6: rows with equal values have no promised order, so `LIMIT` may cut between them differently each time. A **tie-breaker**, a unique column at the end of `ORDER BY`, fixes the order. This drill does the same in Python: equal counts are ordered by the address.
*Why not the others:* B: LIMIT 10 returns exactly 10 rows; it does not add the tied ones (that would be `FETCH FIRST 10 ROWS WITH TIES`). C: equal values are normal; nothing fails. D: tables have no promised order of insertion.

**3. D.** Taught in 'NULL: the value that is not there', theory part 8. A **hash table** answers "is this id in the list?" in about one step, whatever the size of the list. Without it, each order was compared with the ids one by one: 99,441 × 99,224 ≈ 10 billion comparisons. This drill's dictionary is the same hash table, in Python.
*Why not the others:* A: the table was read once; the work was the comparisons. B: the list was built so that it could hold a NULL, but nothing looped. C: memory is not "loaded" over time; the query was stopped by its time limit.

**4. C.** Taught in 'Joins and their traps', theory part 4: **fan-out** is one row meeting several partners and appearing once for each. After joining orders with items, a count of rows counts items. In this drill there is no join: each line of the log is one request, so a count of lines is a count of requests.
*Why not the others:* A: only the customer with three items gets 3; a customer with one item gets 1. B: every customer here has one order ('Meet the data: load the shop into Postgres'). D: count(*) counts rows.

**5. B.** Taught in 'Joins and their traps', theory part 7: UNION removes repeats, and to find them PostgreSQL built a hash table of all 102,536 cities; UNION ALL keeps all rows and does no such work. Finding repeats with a hash table is what a Python `set` does, and counting them is what a dictionary does in this drill.
*Why not the others:* A: each table is read once in both. C: neither used an index. D: UNION promises no order; only ORDER BY does.

**6. B.** Taught in 'Indexes and query plans', theory part 5. A **B-tree** keeps the values sorted in a tree of pages; each inner page says which page below holds which values, so the search goes down one level per step: the root, an inner page, a leaf page, then the table's page with the rows. That is O(log n) work, the "one step more when the input doubles" row of this page's big O table.
*Why not the others:* A: PostgreSQL keeps no answers of earlier queries; it ran the search again each time. C: the index holds the values and the addresses of their rows, not the table. D: the statistics help choose a plan, not find a row.

**7. C.** Taught in 'CTEs, subqueries and views', theory part 2: the inner query used the seller of the outer row, so it ran 3,095 times, each time reading all items: 3,095 × 112,650 = 348,651,750 rows. `GROUP BY` read the items once. That is O(n × m) against O(n + m), the same difference as two sum with two loops against one pass with a dictionary on this page.
*Why not the others:* A: a subquery that runs once is as fast as anything else. B: it returned one number. D: there was no materialized view in that comparison.

**8. C.** Taught in 'Tokens and generation', theory part 5: **prefill** reads the whole prompt at once, in parallel, which is fast; **decode** writes one token after another, each needing the one before, which is slow. In this drill's log the column `seconds` grows with the answer tokens for this reason: the generator uses 0.056 s per answer token, the speed we measured in 'Serve the model as an API'.
*Why not the others:* A: the prompt has more tokens, but they are processed together. B: an answer token costs far more time than a prompt token. D: cutting text into tokens takes a tiny part of a millisecond.

**9. A.** Taught in 'Serve the model as an API', theory part 2: 500 means "server error", something broke inside the server. In this drill's log the stuck client gets 503, "too busy", another code of the same family: codes from 500 to 599 say that the server could not do it.
*Why not the others:* B: 200 is OK. C: 404 is "not found": the path does not exist, the client's mistake. D: 422 is "the request is not valid", also the client's side.

**10. D.** Taught in 'A client that survives errors', theory part 3: retrying at once adds load to a server that is already in trouble, and many such clients make a **retry storm**. Exponential backoff with jitter and a limit on attempts spread the retries out. The client `10.88.4.150` in this drill's log is such a client: 18,340 requests, most of them answered 503.
*Why not the others:* A: each copy costs the server work, even to refuse. B: servers do not reward hurry; the copies only make the queue longer. C: idempotent means that repeating a request is safe; it is a property of the request, not something retrying creates.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress).

Now go back up and read the [theory](#theory).

### Answers: quiz after

**1. A.** `counts[ip] += 1` means `counts[ip] = counts[ip] + 1`, and reading `counts[ip]` for an address that is not there raises `KeyError`. `counts.get(ip, 0)` gives 0 for a missing key, so the first time the count becomes 1. `defaultdict(int)` and `Counter` solve the same problem by creating the missing key with 0.
*Why not the others:* B: `+=` works on any existing key. C: dictionaries are not sorted by `get`. D: it changes one key only.

**2. B.** A list has no rule for where a value is, so `x in list` compares x with item after item; a missing address means all items: a hundred times more items, a hundred times more time (112.5 µs to 12,679 µs). A dictionary computes the slot from the hash of the key and compares one or two keys: 30 ns at 10,000 keys and 35 ns at a million.
*Why not the others:* A: both were in memory. C: sorting would let you halve the list each step (O(log n)), but `in` does not use it either way. D: the dictionary computes the answer every time.

**3. D.** Two loops inside each other try about n × (n − 1) / 2 pairs: 499,500 for 1,000 numbers, 1,999,000 for 2,000, 7,998,000 for 4,000. Twice the numbers, four times the pairs: O(n²). The dictionary version grew from 0.11 to 0.23 to 0.46 ms: twice, O(n).
*Why not the others:* A: each run was timed on its own; the time follows the pairs. B: adding numbers below a million always costs the same. C: 4,000 numbers take a few dozen kilobytes.

**4. A.** The heap of ten keeps the weakest of the ten best at its top. For almost every count, one comparison says "not better" and it is thrown away; only the few that enter cost about log₂ 10 ≈ 3 more steps. Sorting puts all 155,155 counts in order, about 155,155 × 17 comparisons, to keep ten.
*Why not the others:* B: everything here runs on the processor. C: the script checks that both give exactly the same ten pairs in the same order. D: Python's sort is O(n log n).

**5. C.** `parse_line()` cuts each line into 13 pieces and turns five of them into numbers and a record, for each of a million lines, twice (one pass for requests, one for tokens). `time_counting.py` cuts once at the first space (164 ms for all lines, against 438 ms for a full cut) and reads the file once. The counting itself is a small part of either.
*Why not the others:* A: both use a plain dict. B: task.py takes the top ten with a heap. D: both print a dozen lines.

**6. A.** Reading line by line, only the current line and the dictionary are in memory. The dictionary has one entry per different address, 155,155 of them, so its size grows with u, not with the million lines: space O(u). With `readlines()`, every line is kept: O(n).
*Why not the others:* B: the file's size matters for `readlines()`, not for the streaming loop. C: that is the list of lines. D: the top ten took 0.1 kB.

**7. C.** All its lines are `GET /health`, and 7 × 24 × 3600 / 15 = 40,320: a monitor asking "are you alive?" every 15 seconds for a week. Counting what Ada asked for (people sending chat requests) means filtering on the path. Asking "what should be counted?" before coding is exactly this.
*Why not the others:* A: the bot is `10.37.201.18`, with chat requests and 20.7 million tokens. B: no person asks every 15 seconds for a week, with no tokens. D: the lines are true; they answer another question.

**8. D.** Big O counts steps: counting does one dictionary step per line at every size. But a step's cost depends on where the data is. A table of 8,070 addresses sits in the processor's fast caches; 155,155 addresses and a million separate text objects do not, so more steps wait for main memory. The growth is still roughly linear: a hundred times the lines took 180 times as long, not 10,000 times.
*Why not the others:* A: O(n²) would be 10,000 times slower for 100 times the lines. B: big O promises the shape of growth, not equal nanoseconds. C: Python has no such limit.

**9. B.** `key=` says what `sorted` compares: for each pair, the tuple (minus the count, the address). Tuples are compared item by item, small first: minus the count puts the biggest count first; equal counts compare the addresses as text, smallest first. The order is then always the same, the tie-breaker of ORDER BY.
*Why not the others:* A: no pair is removed; counts are never negative, only the key is. C: the count comes first in the key. D: a key does not change the cost of sorting, O(n log n).

**10. C.** The dictionary `seen` may end up holding every number and its position, so the fast version needs memory that grows with n, O(n). The two loops need nothing extra, O(1), and pay with O(n²) time. Spending memory to save time is the usual trade of a hash map.
*Why not the others:* A: it costs memory. B: it returns a pair only after checking that the partner is there. D: it works on any order; sorting is the idea for 3Sum.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress) next to your quiz-before score.

Next: the [interview questions](#interview-questions).

### Answers: interview questions

Read these only after you have answered out loud. The words in **bold** are the proper technical terms: use them in a real interview. The plain explanation next to each one is for you, so you understand what you are saying.

#### 1. Parse this log file and return the ten most frequent IP addresses. What is the complexity?

- **Clarify first** (half a minute): count all lines or only some (health checks, failed requests)? How to order equal counts? Does the file fit into memory? What to do with bad lines? One address can be many people (a mobile network) or a machine (a health check).
- **Code:**

```python
import heapq
from collections import Counter


def top_ips(path, k=10):
    counts = Counter()
    with open(path) as f:  # stream: one line at a time
        for line in f:
            ip, _, rest = line.partition(" ")  # cut once, at the first space
            if ip:  # skip empty lines
                counts[ip] += 1
    # ties broken by the address, so the answer is always the same
    return heapq.nsmallest(k, counts.items(), key=lambda kv: (-kv[1], kv[0]))
```

- **Complexity:** with n lines, u different addresses and k results: counting is **O(n)** time (one dictionary step per line, O(1) on average), the heap is **O(u log k)**, so **O(n + u log k)** in total, effectively O(n). Memory **O(u)** for the counts plus O(k) for the heap; the lines are never all in memory. Sorting the counts instead would be O(u log u), still fine for most logs.
- **Our numbers:** 1,000,000 lines, 155,155 addresses: 0.43 s for the whole job, 12.2 MB for the dictionary; the heap took 21 ms where sorting all counts took 189 ms. Ten times the log means about ten times the time.
- **Say what costs most:** reading and cutting the lines, not counting. On the command line the same answer is `cut -d' ' -f1 access.log | sort | uniq -c | sort -rn | head -10`, which sorts all n addresses: O(n log n).

#### 2. The log is 200 GB and does not fit into memory. What changes?

- **The lines were never in memory:** a `for line in file` loop reads one at a time, so the file's size alone changes only the time: O(n), about 0.43 s per million lines here.
- **If the dictionary of counts fits** (it holds one entry per different key: 12.2 MB for 155,155 addresses), nothing else changes.
- **If it does not fit** (billions of different keys): **partition by hash**. Pass 1: write each line to one of, say, 256 files chosen by `hash(key) % 256`, so all lines of one key land in one file. Pass 2: count each file on its own, which fits, take its top k, and merge the 256 small top-k lists with a heap. This is the idea of **MapReduce** and of Spark's shuffle, and what a database does when a `GROUP BY` runs out of `work_mem` (it spills to disk in batches).
- **Many machines:** each machine counts its part of the log; the partial counts are added up by key (in Spark, `reduceByKey`). For the top k, each machine sends only its counts per key, not its lines.
- **If an approximate answer is enough:** a **Count-Min sketch** (a small table of counters filled through several hash functions) plus a heap finds the heavy hitters in fixed memory; it may overcount a little, never undercount.
- **In a real company** the log would go into a table, and the question becomes `SELECT ip, count(*) ... GROUP BY ip ORDER BY count(*) DESC LIMIT 10` in a warehouse built for it.

#### 3. How does a hash map work? Why is a lookup O(1) on average, and when is it not?

- A **hash function** turns the key into a big number, always the same for the same key; the map keeps an array of **slots** and puts the pair at `hash % number_of_slots`. A lookup computes the hash, goes to that slot and compares the key there: a constant number of steps, whatever the size.
- **Collisions** (two keys, one slot) are solved by **chaining** (a small list per slot, as in Java's HashMap) or by **open addressing** (try other slots in a fixed order, as Python's dict does). The map grows when it gets too full (Python at about two-thirds), copying everything to a bigger array: one slow step now and then, so insertion is **amortized O(1)**.
- **Worst case O(n):** if many keys share a slot (a bad hash function, or keys an attacker made to collide), each lookup walks through all of them. Python mixes a random number into the hash of text at each start against such attacks ("hash randomization"); Java turns long chains into trees, O(log n).
- **Keys must be hashable and must not change:** a key whose value changed would be in the wrong slot. In Python, text, numbers and tuples can be keys, lists cannot.
- **Our measurement:** "is this address there?" took 30 ns with 10,000 keys and 35 ns with a million; in a list, 112.5 µs and 12,679 µs.

#### 4. Find the k most frequent elements of a list. Would you sort, use a heap, or use buckets?

- **Count first,** with a hash map: O(n) time, O(u) memory (`Counter(items)`).
- **Sort the counts:** O(u log u). Simplest code; fine when u is small.
- **Min-heap of size k:** O(u log k) time, O(k) extra memory. Keep the k best seen so far with the weakest on top; a new count enters only if it beats the top (`heapq.nlargest` / `nsmallest`, or `Counter.most_common(k)`, which uses `heapq.nlargest`). Best when k is much smaller than u, and it also works on a stream.
- **Bucket sort by count:** counts are between 1 and n, so put each key into bucket[count] and read the buckets from n down until k keys are found: **O(n)** time and memory. The textbook answer to LeetCode's *Top K Frequent Elements*.
- **Quickselect** (partition the counts around a pivot until the k-th biggest is found) is O(u) on average, O(u²) in the worst case.
- **What I would say:** "Counter plus a heap, O(n + u log k); in an interview I can also write the bucket version for O(n)." Then the edge cases: ties (say the rule), k bigger than u (return all), empty input. Our measurement: on 155,155 counts, sorting took 189 ms, `nsmallest` 21 ms, `most_common` 8.3 ms.
- For words instead of numbers (*Top K Frequent Words*), the tie rule is usually "alphabetical", which is the key (−count, word) of this page.

#### 5. Two sum: find two numbers in a list that add up to a target. And three numbers that add up to zero?

- **Brute force:** two loops over all pairs, O(n²) time, O(1) memory. Say it first, then improve it.
- **Hash map, one pass:** for each number x at position j, look for `target - x` in a dictionary of the numbers already seen; if it is there, return the two positions; otherwise store `x -> j`. **O(n) time, O(n) memory.** Storing after the check means a number is never paired with itself, and duplicates work ([5, 5] with target 10 gives (0, 1)).

```python
def two_sum(nums, target):
    seen = {}
    for j, x in enumerate(nums):
        if target - x in seen:
            return seen[target - x], j
        seen[x] = j
    return None
```

- **If the list is sorted:** two pointers, one at each end; move the left one right when the sum is too small, the right one left when it is too big: O(n) time, O(1) memory.
- **3Sum:** sort (O(n log n)), then for each i run the two-pointer search on the part after i for the target −nums[i]; skip equal neighbours to avoid repeated triples. **O(n²) time**, O(1) extra memory besides the sort; three loops would be O(n³).
- **Our measurement:** with no answer in the list, two loops took 22.5, 94.5 and 390 ms for 1,000, 2,000 and 4,000 numbers (four times per doubling); the dictionary 0.11, 0.23 and 0.46 ms (twice per doubling).

#### 6. What is the time complexity of the common operations on a Python list, dictionary and set?

- **List** (an array of references in one block of memory): indexing `a[i]` and `a[i] = x` O(1); `append` and `pop()` at the end **amortized O(1)** (the block is now and then moved to a bigger one); `insert(0, x)`, `pop(0)` and removing from the middle O(n), because the items after it move; `x in a`, `a.index(x)`, `a.count(x)` O(n); `sorted(a)` / `a.sort()` O(n log n); slicing `a[i:j]` O(j − i).
- **Dictionary and set** (hash tables): get, set, `in`, delete **O(1) on average**, O(n) in the worst case; walking through all items O(n). Set operations: `s & t` (in both) about O(min(len(s), len(t))), `s | t` (in either) O(len(s) + len(t)).
- **collections.deque** (a double-ended queue): adding or removing at either end O(1): use it instead of `list.pop(0)` for a queue. **heapq** on a list: push and pop O(log n), finding the smallest O(1), building a heap from a list O(n).
- **Space:** a list of n items O(n); a dictionary O(u) for u keys, with some empty slots kept on purpose so that collisions stay rare.
- **Our numbers:** `in` on a list took 112.5 µs at 10,000 items and 12,679 µs at a million; on a dictionary 30 and 35 ns.

### Answers: practice

The six gaps of `task.py`, filled:

```python
# 1. count_requests_per_ip
    for line in lines:
        ip = parse_line(line).ip
        counts[ip] = counts.get(ip, 0) + 1

# 2. count_with_counter
    return Counter(parse_line(line).ip for line in lines)

# 3. tokens_per_ip
    for line in lines:
        request = parse_line(line)
        tokens = request.prompt_tokens + request.answer_tokens
        totals[request.ip] = totals.get(request.ip, 0) + tokens

# 4. top_k_by_sorting
    return sorted(counts.items(), key=lambda pair: (-pair[1], pair[0]))[:k]

# 5. top_k_with_heap
    return heapq.nsmallest(k, counts.items(), key=lambda pair: (-pair[1], pair[0]))

# 6. find_pair_with_sum
    seen = {}
    for j, number in enumerate(numbers):
        partner = target - number
        if partner in seen:
            return (seen[partner], j)
        seen[number] = j
    return None
```

Remove the `pass` lines that stood in the gaps of 1 and 3, and the placeholder `return` lines of 2, 4 and 5. With these lines, `uv run pytest gym/018-drill-count-things-with-python` says `16 passed`.

Notes:

- In 1, `defaultdict(int)` with `counts[ip] += 1`, or `if ip in counts: ... else: ...`, are just as right; the tests only check the result.
- In 2, `Counter` takes any iterable; the expression in brackets is a **generator expression**: it makes the addresses one at a time, without building a list of a million of them first.
- In 5, `heapq.nlargest(k, counts.items(), key=lambda pair: pair[1])` finds the same counts, but orders equal counts by their first appearance, not by the address, so the tie test fails. That is the reason for the key with minus the count.
- In 6, checking for the partner *before* storing the current number is what keeps one 5 from pairing with itself for the target 10.
- Faster for the real log: cut each line once with `line.split(" ", 1)[0]` (or `line.partition(" ")[0]`) instead of `parse_line`, and compute requests and tokens in one pass. The whole job then takes about 0.43 s instead of 3.8 s.

---

<!-- nav:start -->
**Previous:** [017 · CTEs, subqueries and views](017-ctes-subqueries-and-views.md) · **Next:** [019 · Review: SQL basics](019-review-sql-basics.md) · [Phase 01: The shop's database](README.md) · [Roadmap](../../ROADMAP.md)

**Next milestone:** *Your first model predicts which orders will arrive late.* (The first model, end to end, in 4 iterations)
<!-- nav:end -->
