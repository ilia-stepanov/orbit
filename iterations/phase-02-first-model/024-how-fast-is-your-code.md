# 024 · How fast is your code?

`ML` · `Scratch` · [Phase 02: One model, end to end](README.md) · 30 minutes

**Goal:** stop guessing how fast code is, and measure it. Write one search, "which customers ordered more than once?", in two ways, time both on 1,000, 10,000 and 100,000 orders, and read from the times how they grow: one gets about ten times slower for ten times the orders, the other about a hundred times. Build the small tools that do the measuring (a timer with a warm-up and a median, and an estimator of the growth from two or more sizes), test them against Python's `timeit` and NumPy, measure memory and the worst case of a hash table, and learn to say all of it in the short form interviewers expect.

**You will learn:** how to time code so that the number means something (a precise clock, a warm-up, repeats, the median or the best, many calls per timing, the garbage collector switched off) and how big the noise on a shared server really is; how to read the exponent of the growth from two sizes, as a formula said out loud, and from many sizes, as the slope of a line on a log-log chart; why a measured exponent is never exactly 1 or 2; how to predict the time for a size you have not run; what space complexity is and how to measure it; the difference between the average and the worst case, shown with a set whose keys all collide; and the four-part answer to "what is the time and space complexity of your solution?".

**Words you need first:**

- **Terminal:** the text window where you type commands. All commands on this page run in the project folder, `~/orbit`.
- **Python, list, loop, function, set:** from 'Drill: count things with Python'. A **list** holds values in order; a **for loop** does the same steps for each of them; a **function** is a named piece of code that takes inputs and gives back a result; a **set** is a collection without repeats that answers "is this value in it?" quickly.
- **Big O notation:** also from 'Drill: count things with Python'. It says how the work of a solution grows with the size n of its input: O(1) constant, O(n) linear (twice the input, twice the work), O(n²) quadratic (twice the input, four times the work). **Time complexity** is that growth for the steps, **space complexity** for the memory.
- **Hash table (hash map):** the table inside Python's dictionaries and sets. A **hash function** turns each key into a big whole number, its **hash**, which says in which **slot** of the table the key lives; two keys that land on the same slot are a **collision** ('Drill: count things with Python').
- **Median:** the middle value of several measurements after sorting them, so that one slow run does not count much ('Serve the model as an API').
- **pytest:** the tool that runs tests, small functions that check that code gives the right answers.

> **From Priya, head of the shop:** We want to thank shoppers who come back with a small coupon. The shop has 99,441 orders from 96,096 different people, so a few thousand people ordered more than once. Our analyst's script found them in a sample of 1,000 orders in a blink, but on all the orders it ran for minutes until someone stopped it, and next year we expect ten times as many orders. Tell me which way to write it, how long it will take at a million orders, and how sure you are, with a measured reason and not a feeling.

## How to use this page

Everything for this iteration is on this one page. Work from top to bottom, and do not look at the answers before you have answered.

| Step | What you do | Time |
|---|---|---|
| [Quiz before](#quiz-before) | Answer 10 questions about earlier iterations, then check them | 5 min |
| [Theory](#theory) | Read the ideas behind this iteration | 5 min |
| [Practice](#practice) | Fill four gaps, time your own code, run the full measurement | 10 min |
| [Quiz after](#quiz-after) | Answer 10 questions about what you did, then check them | 5 min |
| [Interview questions](#interview-questions) | Answer two out loud, then compare with the model answers | 5 min |
| [Finish](#finish) | Write down your scores and what you measured, and save your work | 2 min |
| [Answers](#answers) | All the answers, at the end of the page | |

## Quiz before

All 10 questions come back to what earlier iterations taught. Four come from 'Drill: count things with Python', which said in words how running time grows; this page measures it. Two come from 'Indexes and query plans' and one from 'Keys and normal forms', where the database did the same kind of work faster or slower; one from 'The first prediction', which tested our code against a well-known library, as this page does too. Two come from further back: percentiles and exponential backoff. Each one is marked *review* with the iteration it comes from. Write your answer on the **Your answer** line under each question, or run `uv run python scripts/quiz.py 024` to answer by clicking. Answer all 10 first, and only then check them in [Answers: quiz before](#answers-quiz-before) at the end of this page.

A few words used below: **big O notation** says how the work of a solution grows with the size n of its input (O(n): twice the input, about twice the work); a **dictionary** is Python's table of key -> value pairs; a **query** is a question to the database, written in SQL.

**1.** *(review: 'Drill: count things with Python')* A solution reads a log file of n lines twice: once to count the requests, once to add up the tokens. Each pass does one step per line, 2n steps in all. What is its time complexity in big O notation?

- A. O(2n), because the 2 shows that it reads twice
- B. O(n²), because there are two loops
- C. O(n + 2)
- D. O(n): big O keeps only the part that grows fastest and drops constant factors such as the 2

**Your answer:**

**2.** *(review: 'Drill: count things with Python')* A program keeps a queue of waiting requests in a Python list, adds new ones with `append` at the end, and takes the oldest with `queue.pop(0)`, from the front. With a hundred thousand waiting requests it gets slow. Why?

- A. `append` is O(n), because the list must be copied every time
- B. Lists cannot hold more than 65,536 items
- C. `pop(0)` is O(n): every item after the first moves one place to the front; `collections.deque` (a double-ended queue) takes from either end in O(1)
- D. `pop(0)` sorts the list first

**Your answer:**

**3.** *(review: 'Drill: count things with Python')* The top ten addresses of the log were found in O(n + u log k) time. What do u and k stand for?

- A. u is the number of users who are logged in, k a constant of the computer
- B. u is the size of the file in bytes, k the number of kilobytes
- C. u is the number of different addresses (u for "unique"), k the number of results wanted (ten): every size gets its own name
- D. u and k are both other names for n

**Your answer:**

**4.** *(review: 'Drill: count things with Python')* The whole job on the log took 427 ms for 1,000,000 lines, and 4,191 ms for 10,000,000 lines. What does that say?

- A. The job is O(n²): ten times the lines took about a hundred times as long
- B. The job is linear, O(n): ten times the lines took 9.8 times as long
- C. The job is O(1): its time does not depend on the lines
- D. Nothing: two sizes can never say anything about growth

**Your answer:**

**5.** *(review: 'Indexes and query plans')* The lab printed, for the same query, the time (31.3 ms) and also the rows read and the pages touched (8,647). Why look at the rows and pages, and not only at the time?

- A. The rows and pages are the same in every run, while the time moves with whatever else the server is doing: they are facts, the time is one measurement on one machine at one moment
- B. The time is not shown by EXPLAIN ANALYZE
- C. Pages are what the database bills for
- D. The time is always wrong by a factor of two

**Your answer:**

**6.** *(review: 'Indexes and query plans')* With a B-tree index, PostgreSQL found one zip code among a million rows of `geolocation` by reading 3 pages of the index. About how many more levels would the tree need for a thousand times more rows, a billion?

- A. A thousand times more levels
- B. Twice as many pages per level, the same number of levels
- C. The search would have to read the whole table
- D. Only one or two more levels: each page points to hundreds of pages below it, so the depth grows with the logarithm of the rows, O(log n)

**Your answer:**

**7.** *(review: 'Keys and normal forms')* To join the split tables back on all their columns, including those with NULL, the check used `IS NOT DISTINCT FROM` (equal, or both NULL) instead of `=` on every column. PostgreSQL ran for over two minutes before it was stopped, while the whole check, with `IS NOT DISTINCT FROM` on one column and `=` on the others, took seconds. Why?

- A. PostgreSQL can use its fast hash join only with `=`; with `IS NOT DISTINCT FROM` everywhere it chose a nested loop, which compares every row with every row
- B. `IS NOT DISTINCT FROM` reads the tables from disk
- C. NULL values take longer to compare than text
- D. The join created duplicate rows that filled the memory

**Your answer:**

**8.** *(review: 'The first prediction')* One test of the first prediction checks that our baseline "every order arrives on time" gives exactly the same answers as scikit-learn's `DummyClassifier(strategy="most_frequent")` (the machine learning library's ready-made baseline). Why test our code against a library?

- A. Because the test runs faster with a library
- B. A well-known library that does the same job is a trusted reference: if both agree on the same input, our version is probably right; if not, one of them is wrong and we find out now
- C. Because scikit-learn will replace our code in the product
- D. Because the library also measures the speed of our code

**Your answer:**

**9.** *(review: 'Serve the model as an API')* Ten users waited, on average, 8.7 seconds for an answer; the slowest waited 17.3 seconds. Why are servers judged by percentiles such as the p95 (the value that 95 out of 100 requests stay under) and not by the average?

- A. Because the average hides the users in the slow tail, who are the ones that complain and leave; the p95 shows them
- B. Because the average cannot be computed for more than ten requests
- C. Because percentiles are always smaller than the average
- D. Because the average counts the tokens, not the seconds

**Your answer:**

**10.** *(review: 'A client that survives errors')* The client waits before retry n a random time below `min(cap, base × 2^(n−1))`, with base 0.5 s and cap 8 s. (2^(n−1) is 2 multiplied by itself n − 1 times.) If a client allowed six retries, what would the upper limit of the wait before the sixth be?

- A. 3 s
- B. 4 s
- C. 8 s
- D. 16 s

**Your answer:**

**Done?** Check yourself in [Answers: quiz before](#answers-quiz-before), then come back and read the theory.

## Theory

How to time a piece of code so that the number can be trusted, how to read from a few timings the shape of the growth, how to measure memory, what the worst case of a hash table looks like, and how to say all of it in an interview. Every new word is explained the first time it appears.

### 1. Where we start: "it grows like n" is a claim, a measurement checks it

'Drill: count things with Python' taught big O notation and already timed a few things: counting with a dictionary against sorting, two sum with two loops against a dictionary (22.5, 94.5 and 390 ms for 1,000, 2,000 and 4,000 numbers), a missing key in a list against a dictionary, and memory with `tracemalloc`. Those numbers are not repeated here. This page is about the measuring itself: how to get timings that mean something, how to turn them into an exponent, and how to say the result in one breath.

**Why measure at all, if big O already says how the work grows?** Three reasons:

- **Big O is a claim about steps, not seconds.** It hides constant factors and anything that does not grow fastest. Two O(n) solutions can differ ten times in speed; an O(n log n) one can beat an O(n) one on the sizes you have.
- **Code hides loops.** `x in some_list` is a loop; `sorted()` is O(n log n); string `+` in a loop can copy the whole string each time. Reading the code, you can miss one; the clock does not.
- **Predicting needs numbers.** Priya does not ask "what is the big O?", she asks "how long at a million orders?". For that you need the time at a size you can run, and the exponent.

The search of this page is a classic: **find the values that appear more than once in a list**. In Orbit's words: the shop gives every order the id of the person who placed it (`customer_unique_id`, 'Meet the data: load the shop into Postgres'), so a customer who came back appears twice. The practice makes up ids like those of the shop, with the same share of returning customers (3.4%: 99,441 orders from 96,096 people), always the same ones, because the random numbers start from a fixed **seed** (the start value of a random number generator).

### 2. One search, written two ways (and a third)

**Two loops.** Compare every order with every later order:

```python
for i in range(n):  # every position i ...
    for j in range(i + 1, n):  # ... against every later position j
        if ids[i] == ids[j]:
            repeated.add(ids[i])
```

How many comparisons? The first order is compared with n − 1 others, the second with n − 2, and so on down to 0. The sum 0 + 1 + ... + (n − 1) is **n × (n − 1) / 2**: read "n times n minus one, divided by two". For n = 1,000: 1,000 × 999 / 2 = 499,500 comparisons. For 10,000: 49,995,000. For 100,000: 4,999,950,000, about five billion. Ten times the orders, a hundred times the comparisons: time **O(n²)**. It needs no memory besides the answer: **O(1) extra space**.

**A set.** Walk through the orders once, and remember every id met so far in a set `seen`:

```python
for customer in ids:
    if customer in seen:  # met before: this customer came back
        repeated.add(customer)
    else:
        seen.add(customer)  # first time: remember it
```

Each order costs one lookup in the set and at most one insert, both O(1) on average (the hash of the id says which slot to look at). n orders: time **O(n)** on average. The set may hold every id: **O(n) extra space**. This is the trade you met with two sum: memory for time.

**Sorting** is the third way, between the two: sort a copy of the list, so equal ids sit next to each other, and compare each id with its neighbour. Time **O(n log n)** for the sort (log n here is log base 2, how many times you can halve n until 1 is left: about 17 for 100,000), plus O(n) for the walk; **O(n) extra space** for the sorted copy (sorting the list in place with `ids.sort()` would need no copy, but changes the caller's list, which a function should not do without saying so).

All three give the same answer. The tests check it against `collections.Counter`, which counts every value. Here is what they took on our server (practice step 3; each number is a median, explained in part 3; the two loops on 100,000 orders ran once per run of the script, in three runs; ms is a millisecond, a thousandth of a second, µs a microsecond, a millionth, and s a second):

| Orders | Repeated ids | Two loops | Sorting | A set |
|---|---|---|---|---|
| 1,000 | 34 | 19.1 ms | 186 µs | 49.0 µs |
| 10,000 | 334 | 2,778 ms | 2.8 ms | 837 µs |
| 100,000 | 3,352 | 322 s | 37.1 ms | 10.1 ms |

From 1,000 to 100,000 orders, a hundred times more, the set got 206 times slower and the two loops 16,800 times. Exactly linear would be 100 times, exactly quadratic 10,000 times; part 4 explains why both came out a little higher, and why that still reads as linear and quadratic. At 100,000 orders the set answered in 10.1 ms, the two loops in 322 s: that is Priya's analyst's script, stopped after a few minutes.

### 3. How to time code so that the number means something

A timing is a measurement, and every measurement has noise. Six rules, each with what we saw on this server (practice step 3, part 3 of the script):

**1. Use the right clock.** `time.perf_counter()` is Python's most precise stopwatch: on this server it counts in nanoseconds (billionths of a second), it only moves forward, and nobody can set it back. `time.time()` is the clock on the wall: it can jump when the computer corrects its time, so it is the wrong tool for short timings.

**2. Warm up first.** The first call pays one-time costs: memory that Python asks from the system for the first time, data that is not yet in the processor's **caches** (small, very fast memory near the processor for data used recently), and, in Python 3.11 and later, the **interpreter** (the program that runs Python code) adapting itself to a function after it has run it a few times. The first call on a fresh list of 10,000 ids took 1.1 ms (median of 11 fresh lists); the calls right after it 837 µs. So run once without timing, the **warm-up**, as in 'Setup and first LLM call'.

**3. Repeat, and keep every time, and repeat whole runs too.** One timing is one sample of the noise. We timed the same call, the set search on 10,000 orders, 31 times one by one, in three runs of the script. Inside a run, most timings were within a few percent of each other, and one or two slow calls were up to 21% above the best; the median ignored them (849, 837 and 884 µs in the three runs). Between runs, the median itself moved: over the seven runs of the script we made for this page, the median of that same call in part 1 went from 837 µs to 998 µs, and the two loops on 100,000 orders took 306, 322 and 347 seconds in three runs. The median protects against a single slow call; it cannot protect against a slow moment that lasts the whole run (another program busy for minutes, the processor running at another speed, the data landing elsewhere in memory). So repeat the whole measurement at different moments, and give the median with the range.

**4. Report the median, and say so (or the best, and say so).** The **median** is the middle value after sorting: of 3, 9 and 4 ms it is 4 ms. One disturbed run does not move it. Python's documentation for `timeit` (Python's own module for timing small pieces of code) recommends the **best** (the minimum) instead: "the lowest value gives a lower bound for how fast your machine can run the given code snippet; higher values … are typically … caused by other processes interfering". Both are honest if you say which one you give. This course gives medians, because a shared server is the normal case, and the median is closer to what a user will see. Never give the **mean** (the average) of a few timings alone: one disturbed run pulls it up.

**5. Make each timing long enough.** Reading the clock costs time too: 45 ns on this server. For a call of a few hundred nanoseconds (ns, billionths of a second) that is a large share. The set search on one single order, timed alone 31 times, gave a median of 330 ns (worst 472 ns); put 1,000,000 calls into one timing and divide, and one call took 214 ns. Timed alone, the short call looked 54% slower than it is. So put many calls into one timing: the **number** of calls per timing, while the **repeats** are how many such timings you take. `timeit`'s rule, called **autorange**, tries 1, 2, 5, 10, 20, 50, ... calls until one timing lasts at least 0.2 seconds. For the set search on 10,000 orders (about 0.9 ms per call) it chose 500 calls per timing.

**6. Time only the thing.** Make the input before the clock starts (making 100,000 made-up ids takes longer than searching them); do not print inside the timed part; never time while `tracemalloc` (Python's tool that counts the memory of its objects) is on, because it slows every new object down. And switch the **garbage collector** off while timing: it is the part of Python that now and then stops the program to free objects that point at each other, and a pause of it in one repeat and not in another adds noise. `timeit` does this by default, and so does our timer.

**Our timer against `timeit`.** `time_call()` in `src/scratch/complexity/measure.py` does all six things. On the set search on 10,000 orders, with 500 calls per timing and 7 timings, ours gave best 843 µs, median 858 µs, worst 890 µs; `timeit.repeat` right after it gave 855 µs, 860 µs and 996 µs: two tools, the same story, within the noise. The test of the finished version gives both the same fake clock and checks that they measure exactly the same times.

### 4. Reading the growth: the exponent, from two sizes and from many

Suppose the time grows like a power of n: **t = c × n^k**. Read it "t equals c times n to the power k". t is the time, n the size, c a constant factor (how fast one step is on this machine) and k the **exponent**, the number we want: k = 1 is linear, k = 2 quadratic. If two sizes n₁ and n₂ took t₁ and t₂, then dividing one by the other removes c:

```
t₂ / t₁ = (n₂ / n₁)^k        so        k = log(t₂ / t₁) / log(n₂ / n₁)
```

Read it out loud: "**k is the log of how many times longer, divided by the log of how many times bigger.**" log is the logarithm: log(x) asks "to which power must I raise the base to get x?". Any base works, as long as both logs use the same one; with base 10, log(10) = 1, log(100) = 2, log(1,000) = 3.

**Worked example, the two loops.** 1,000 orders took 19.1 ms, 10,000 took 2,778 ms. How many times longer: 2,778 ÷ 19.1 = 145. How many times bigger: 10. So k = log(145) / log(10) = 2.16 / 1 = **2.16**. Say it: "ten times the orders made it 145 times slower, which is ten to the power 2.16: quadratic".

**The same for the set.** 49.0 µs to 837 µs: 17.1 times longer for 10 times bigger, k = log(17.1) / log(10) = **1.23**: linear.

**Shortcuts worth knowing by heart.** For ten times the size: about 10 times the time means k ≈ 1, 32 times k ≈ 1.5, 100 times k ≈ 2, 1,000 times k ≈ 3. For twice the size: 2 times, 2.8 times, 4 times, 8 times. A time that does not move is k ≈ 0, O(1); and a time that grows by a fixed amount per doubling (one more level of a B-tree, 'Indexes and query plans') is O(log n), slower than any power.

**The log-log chart.** Draw the timings on a chart whose two axes are logarithms, so that 1,000, 10,000 and 100,000 are equally far apart, and so are 1 ms, 10 ms and 100 ms. Taking the log of t = c × n^k gives log t = k × log n + log c: a **straight line** whose **slope** (how much it rises for one step to the right) is k. Linear code is a line with slope 1, quadratic code a line twice as steep. On such a chart, a constant factor c moves the line up or down; it never changes the slope. That is big O's "drop the constant factors", drawn.

**More than two sizes: the best straight line.** With three or more sizes, the points are not exactly on one line, so we take the line that comes closest to all of them: the one with the smallest sum of squared vertical distances (**least squares**). Its slope is

```
k = Σ (x − x̄)(y − ȳ) / Σ (x − x̄)²
```

Read it: "k is the sum, over all points, of (x minus the mean of x) times (y minus the mean of y), divided by the sum of (x minus the mean of x) squared". Here x = log n and y = log t for each size; x̄ ("x bar") is the mean (average) of the x values, ȳ the mean of the y values; Σ (the Greek letter sigma) means "add up over all points". Worked example with two made-up, round points, to see that it gives what the first formula gives: sizes 1,000 and 10,000 with times 0.02 s and 2 s. With base-10 logs, x = 3 and 4, so x̄ = 3.5; y = log 0.02 = −1.70 and log 2 = 0.30, so ȳ = −0.70. Top: (3 − 3.5)(−1.70 + 0.70) + (4 − 3.5)(0.30 + 0.70) = 0.5 + 0.5 = 1.0. Bottom: (−0.5)² + 0.5² = 0.5. k = 1.0 / 0.5 = 2. With two points, the line goes through both, and k is the same as from the first formula. `numpy.polyfit(log_n, log_t, 1)` (NumPy's ready-made fit of a straight line) draws the same line; the test checks that ours agrees with it to the last digit.

**Measured exponents are never exactly 1 or 2.** Ours (practice step 3):

| Way | 1,000 → 10,000 | 10,000 → 100,000 | Best line through all three |
|---|---|---|---|
| Two loops | ×145, k = 2.16 | ×116, k = 2.06 | k = 2.11 |
| Sorting | ×15.1, k = 1.18 | ×13.3, k = 1.12 | k = 1.15 |
| A set | ×17.1, k = 1.23 | ×12.1, k = 1.08 | k = 1.16 |

Three reasons why the numbers are off:

- **Fixed costs make small inputs look slow.** Calling a function, making two empty sets and returning the answer cost the same for 1 order as for a million. For one order the set search took 218 ns per order; from 10 to 1,000 orders, 63 ns to 49 ns per order (practice step 3, part 4).
- **Caches make big inputs slower per step.** The same search took 86 ns per order at 10,000 orders and 103 ns at 100,000. The set of 100,000 ids no longer fits into the processor's fast caches, so more lookups wait for the slower main memory, as in 'Drill: count things with Python'. The two loops suffer too: they read the whole list again and again, and the list of 1,000 ids (80 kB with its texts) most likely stays in the fastest caches, while the list of 10,000 ids (800 kB) does not. That step raised their exponent to 2.16 between those two sizes; from 10,000 to 100,000 it was 2.06.
- **Noise.** Every timing moves a little; the exponent from two sizes moves with both.

So round to the nearest simple shape (`read_exponent()` in the finished version does it: "about n^1: linear") and **check with a third size**. And do not mistake O(n log n) for O(n^1.1): from 10,000 to 100,000, log n grows only from 13.3 to 16.6, so n log n grows 12.5 times for 10 times the size, which looks like k ≈ 1.1. The sorting row cannot be told apart from a slightly slow linear one by timing alone; you know it is n log n from the code.

**Predicting.** With k and one measured time, the time at another size is t₂ = t₁ × (n₂ / n₁)^k. From 1,000 and 10,000 orders the script predicted 404 s for the two loops on 100,000 orders; they took 322 s (median of three runs), so the prediction was 25% too high: the exponent between the two small sizes (2.16) was most likely raised by the caches, and between 10,000 and 100,000 it was 2.06. For a million orders, the line through all three sizes predicts about 43,000 s (12 hours) for the two loops and 154 ms for the set. That is the answer for Priya: the set, a fraction of a second at a million orders, while the two loops would need about 12 hours. "How sure?" A prediction ten times beyond the largest measured size is a good guess for the shape, not a promise for the seconds: the caches and the memory of the computer change as the data grows. Measure the largest size you can, and say how far you extrapolated.

### 5. Space complexity, measured

**Space complexity** says how the memory a solution needs grows with n. Say which memory you mean:

- **Extra space** (also called **auxiliary space**): what the solution needs *besides* its input. The input is there anyway.
- **Total space**: the input plus the extra space.

Interviewers almost always mean the extra space, and many say so ("O(1) extra space"). The **peak** is the most memory used at any one moment during the run, which is what decides whether a program fits into the computer's memory. `peak_memory()` in the finished version measures it with `tracemalloc`.

Measured on lists in which no id repeats, so that the set `seen` has to hold every id (practice step 3, part 5; kB is a kilobyte, 1,024 bytes):

| Orders | Two loops | Sorting | A set | The list itself |
|---|---|---|---|---|
| 1,000 | 0.5 kB | 11.8 kB | 40.5 kB | 79.9 kB |
| 10,000 | 0.5 kB | 117.2 kB | 640.5 kB | 796.1 kB |
| 100,000 | (not run: minutes) | 1,171.8 kB | 6,144.5 kB | 7,911.1 kB |

How to read it:

- **Two loops: O(1).** Half a kilobyte at 1,000 orders and at 10,000: a few loop counters, whatever the size.
- **Sorting: O(n).** About 12 bytes per order: the sorted copy holds 8 bytes per order (a **reference**, the address of the id in memory, not a copy of the id), and Python's sort needs room for up to half the list again (4 bytes per order) while it merges sorted pieces.
- **A set: O(n).** About 41 to 66 bytes per order. Each slot of the set's table takes 16 bytes (the hash and a reference), the set keeps empty slots on purpose so that collisions stay rare, and it grows by jumps, so its bytes per order go up and down with n; the growth is still linear.
- **The input itself** is bigger than any of them: each id is a text object of 73 bytes (32 characters, one byte each, plus 41 bytes of Python's bookkeeping), plus 8 bytes for its reference in the list. The set stores references to those same text objects, never copies.

So the full answer for the set: **O(n) time on average, O(n) extra space**. The two loops: **O(n²) time, O(1) extra space**. If memory were the limit (a list too big to copy), sorting in place, `ids.sort()`, would give O(n log n) time and O(1) extra space (Python's sort may still need up to n / 2 references while merging, so strictly O(n) in the worst case; worth saying if asked).

### 6. Average case and worst case: a set whose keys all collide

"A set lookup is O(1)" is true **on average**. The **average case** is the cost on usual inputs; the **worst case** the cost on the most unlucky input of that size; the **best case** on the luckiest (the two loops have no best case: they always make all n × (n − 1) / 2 comparisons).

**How a set finds a key.** The hash says which slot to try first. If another key sits there, Python tries other slots, in an order computed from the hash, until it finds the key or an empty slot (this is called **open addressing**). With a good hash function, keys spread over the table and the first or second slot is the right one. But if many keys have the **same hash**, they all start at the same slot and follow the same order of slots: each new such key must walk past all the ones before it. Putting n such keys into a set costs 0 + 1 + ... + (n − 1) = n × (n − 1) / 2 steps: the two loops again, hidden inside the set.

**Real keys that all collide.** Python computes the hash of a whole number as its remainder after dividing by the prime P = 2⁶¹ − 1 = 2,305,843,009,213,693,951 (on a 64-bit computer; Python's documentation, "Hashing of numeric types"). So 0, P, 2P, 3P, ... all have the hash 0. (A smaller oddity from the same rules: `hash(-1)` is −2, the same as `hash(-2)`, because −1 is reserved inside Python to signal an error.) We put n such numbers into a set, and n ordinary numbers 0, 1, 2, ... for comparison (practice step 3, part 6: in each run, the median of 5 timings for building and of 7 for a lookup; here the median of three runs):

| Keys | Ordinary: build the set | Colliding: build the set | Look up a missing key, ordinary | Colliding |
|---|---|---|---|---|
| 1,000 | 29.1 µs | 9.4 ms | 38 ns | 19.8 µs |
| 2,000 | 63.1 µs | 35.6 ms | 40 ns | 34.5 µs |
| 4,000 | 115.9 µs | 148.7 ms | 39 ns | 79.9 µs |
| 8,000 | 260.8 µs | 606.9 ms | 40 ns | 146.9 µs |

The ordinary set grew about twice per doubling (k = 1.04); the colliding one about four times (k = 2.01): O(n) against O(n²) for building it, and O(1) against O(n) for one lookup. At 8,000 keys a single lookup of a missing key took 146.9 µs instead of 40 ns.

**Why it matters outside a quiz.** A web server that puts the fields of a request into a dictionary can be attacked with keys made to collide: a small request makes the server work for seconds. This **hash flooding** attack was shown on many languages' web frameworks in 2011, and it is why Python mixes a random value, chosen at each start, into the hash of text and bytes (**hash randomization**): an attacker cannot know which texts will collide. Whole numbers are not randomized, as the table shows, so code that accepts many numeric keys from strangers should limit how many it accepts.

**How to say it:** "O(1) average, O(n) worst case per lookup when keys collide; so the whole pass is O(n) average and O(n²) worst case. Python randomizes the hash of strings, so the worst case needs a bad hash function or an attacker." Sorting has no such trap: Python's sort is O(n log n) in the worst case too.

### 7. Saying it in the form interviewers expect

"What is the time and space complexity of your solution?" comes after almost every coding task. A good answer has four parts and takes 15 seconds:

1. **Name the sizes.** "n is the number of orders." (If there are several, name each: n lines, u different addresses, k results.)
2. **Time, with the reason in a few words.** "Time O(n) on average: one pass, and a set lookup and insert per order are O(1) on average."
3. **Space, extra.** "Extra space O(n) for the set `seen`; the answer is at most n / 2 ids."
4. **The worst case and the trade-off.** "Worst case O(n²) if all ids had the same hash. If memory were tight, sorting in place gives O(n log n) time and O(1) extra space; two loops give O(1) space but O(n²) time."

Then, if you measured, one sentence with numbers: "On 100,000 orders it took 10.1 ms, 10 times the orders made it 12.1 times slower, so linear; the two loops took 322 s."

**How to find the complexity of code you read**, in four steps:

- **Loops one after another add; loops one inside another multiply.** Two passes over n: 2n, O(n). A loop over n with a loop over n inside: n², O(n²).
- **Look inside each line for a hidden loop.** `x in list`, `list.index`, `list.pop(0)`, `sorted()`, `s1 + s2` on long strings, `copy()`, slicing `a[i:]`: each costs O(n) or more (the table of everyday operations is in 'Drill: count things with Python').
- **Halving gives a log.** A loop that halves what is left each time (a binary search, going down a B-tree) runs about log₂ n times.
- **Recursion (a function that calls itself): count the calls and the work per call.** A function that calls itself twice on half the input and does O(n) work besides (merge sort, which sorts each half and then merges them) is O(n log n); one that calls itself twice on n − 1 is O(2ⁿ), doubling with every extra item, like the waits of exponential backoff without a cap.

| Shape | Read it | 10× the input means | Example from the course |
|---|---|---|---|
| O(1) | constant | the same time | a set or dictionary lookup, on average |
| O(log n) | logarithmic | a step or two more | a B-tree index lookup ('Indexes and query plans') |
| O(n) | linear | 10× | the set search, counting with a dictionary |
| O(n log n) | n log n | a little more than 10× | sorting |
| O(n²) | quadratic | 100× | the two loops; a nested loop join ('Keys and normal forms') |
| O(2ⁿ) | exponential | astronomically more | trying every subset of n items |

### Key terms

| Term | Meaning |
|---|---|
| **Time complexity** | How the number of steps of a solution grows with the size of its input, written in big O |
| **Space complexity** | How the memory a solution needs grows with the size of its input |
| **Extra space (auxiliary space)** | The memory a solution needs besides its input; what "O(1) space" usually means |
| **Peak memory** | The most memory used at one moment during a run; it decides whether the program fits |
| **Big O notation** | O(...): the growth of work or memory with n, keeping only the fastest-growing part, without constant factors |
| **Constant, linear, quadratic time** | O(1), O(n), O(n²): 10 times the input means the same time, 10 times, 100 times |
| **Exponent (of growth)** | k in t = c × n^k; k = log(t₂/t₁) / log(n₂/n₁) from two sizes |
| **Log-log chart** | A chart with logarithms on both axes, where t = c × n^k is a straight line with slope k |
| **Least squares** | The straight line with the smallest sum of squared vertical distances to the points; its slope estimates k |
| **Extrapolation** | Predicting beyond the largest size measured; good for the shape, uncertain for the seconds |
| **perf_counter** | Python's most precise clock for timing: it only moves forward and cannot be set back |
| **Warm-up** | An untimed first run that pays one-time costs, so that the timed runs are alike |
| **Repeats / number** | How many timings you take / how many calls go into one timing |
| **Autorange** | timeit's rule: 1, 2, 5, 10, 20, 50, ... calls per timing until one lasts at least 0.2 s |
| **timeit** | Python's module for timing small pieces of code; it switches the garbage collector off while timing |
| **Garbage collector** | The part of Python that now and then pauses to free objects that point at each other |
| **Noise (of a timing)** | The part of a measured time that comes from other programs and the machine, not from the code |
| **Hash map / hash table** | A table that computes from each key the slot where it lives; O(1) lookups on average |
| **Collision** | Two keys whose hashes send them to the same slot |
| **Open addressing** | Python's way to handle collisions: try other slots, in an order computed from the hash |
| **Average case / worst case / best case** | The cost on usual inputs / on the most unlucky input / on the luckiest input of a size |
| **Hash flooding** | An attack that sends keys made to collide, turning O(1) lookups into O(n) |
| **Hash randomization** | Mixing a random value, chosen at each start, into the hash of text, so collisions cannot be planned |

### Common mistakes

- Timing once. A single run on a shared server can be slower by half or more; take several and give the median (or the best), and say which.
- Timing the first call. It pays one-time costs; warm up first.
- Timing something very short alone. Put many calls into one timing (autorange) and divide.
- Putting the making of the input, a `print`, or `tracemalloc` inside the timed part.
- Using `time.time()` for short timings: it is the wall clock and can jump.
- Reading k = 1.17 as "something strange between linear and quadratic". Measured exponents are never exact: caches, fixed costs and noise move them. Round to the nearest shape and check with a third size.
- Comparing two sizes that are too close (1,000 and 1,200): the noise is then bigger than the growth. Use sizes that differ ten times.
- Predicting a size a hundred times beyond the largest measured one and calling it a promise.
- Saying "O(n) space" without saying whether you count the input. Say "extra space".
- Saying a set or dictionary is "always O(1)". It is O(1) on average and O(n) in the worst case, when keys collide.
- Forgetting the answer in the space: a function that returns a list of all duplicates needs room for it, up to n / 2 values here.
- Calling an O(n log n) solution "linear" because its measured exponent was 1.1. Say "n log n, because of the sort": the code tells you the shape, the clock only checks it.

### Read more

- Python documentation, [*timeit: Measure execution time of small code snippets*](https://docs.python.org/3/library/timeit.html): repeat, autorange, the garbage collector, and the note on why the minimum is the number to look at.
- Python documentation, [*Hashing of numeric types*](https://docs.python.org/3/library/stdtypes.html#hashing-of-numeric-types): why `hash(2**61 - 1)` is 0 on a 64-bit computer.
- Python documentation, [*object.\_\_hash\_\_*](https://docs.python.org/3/reference/datamodel.html#object.__hash__): hash randomization of text and bytes, and the setting `PYTHONHASHSEED`.
- NumPy documentation, [*numpy.polyfit*](https://numpy.org/doc/stable/reference/generated/numpy.polyfit.html): the least-squares line our test compares with.
- Python wiki, [*TimeComplexity*](https://wiki.python.org/moin/TimeComplexity): the average and worst case of every operation on lists, dictionaries and sets.
- The paper of this phase, Pedro Domingos, *A Few Useful Things to Know About Machine Learning* (2012): its section "Intuition fails in high dimensions" is another case where growth, not the first numbers, decides.

## Practice

Everything runs in one **terminal** (the text window where you type commands), in the project folder: `cd ~/orbit`. No database and no graphics card are needed: the customer ids are made up by the scripts, always the same ones.

This is a **Scratch** iteration: you write the key lines yourself. Your task is in [`gym/024-how-fast-is-your-code/`](../../gym/024-how-fast-is-your-code/) (the folder of tasks to solve, explained in [`gym/README.md`](../../gym/README.md)), and the finished version is in [`src/scratch/complexity/`](../../src/scratch/complexity/) (`src/scratch/` is the project's library of ideas built by hand).

### 1. Fill the four gaps (5 min)

Open [`gym/024-how-fast-is-your-code/task.py`](../../gym/024-how-fast-is-your-code/task.py). Its top explains every word. `make_ids()` (made-up customer ids, one per order) and `repeats_two_loops()` (the slow search) are ready. Four places are marked `# YOUR CODE`:

1. **`repeats_with_set(ids)`**: the fast search of theory part 2. Make an empty **set** `seen` (a collection without repeats that answers "is this in it?" quickly); go through the ids once; an id already in `seen` goes into `repeated`, a new one into `seen`. About 6 lines.
2. **`median_seconds(func, items, repeats, clock)`**: a timer with a **warm-up** (one untimed call first) and a **median** (the middle value of the timings). `clock` is a function that gives the time now; by default `time.perf_counter`, Python's most precise stopwatch, and in the tests a fake clock, so the test knows exactly which times you should see. About 5 lines.
3. **`exponent_from_two(n1, t1, n2, t2)`**: the formula of theory part 4, k = log(t₂ / t₁) / log(n₂ / n₁), with `math.log`. One line.
4. **`slope_on_log_log(sizes, times)`**: the slope of the best straight line through the points (log n, log t), with the formula of theory part 4. About 6 lines.

Then run the tests (**pytest** is the tool that runs tests and reports which ones fail):

```bash
uv run pytest gym/024-how-fast-is-your-code
```

Before you write anything: `9 failed, 2 passed` (the two that pass are the lists where "no repeats" happens to be right). One test gives your `repeats_with_set` 200,000 ids and fails if it takes a second or more: the two loops would take about 20 minutes there. Another compares your slope with `numpy.polyfit`, NumPy's ready-made line fit (NumPy is the Python library for fast math on tables of numbers). When you see `11 passed`, compare your lines with [Answers: practice](#answers-practice).

### 2. Time your own code (2 min)

```bash
uv run python gym/024-how-fast-is-your-code/task.py
```

It times your two searches with your `median_seconds`, reads the growth with your two exponent functions, and predicts the two loops on 100,000 orders. It took about 13 seconds on our server, most of it the two loops on 10,000 orders. What we got with the solution:

```
Which customers ordered more than once? (median of the timed calls)
    1,000 orders   a set     0.050 ms   two loops      19.5 ms
   10,000 orders   a set     0.855 ms   two loops    2869.5 ms
  100,000 orders   a set    10.436 ms
two loops: k from 1,000 to 10,000 = 2.17; best line through all sizes k = 2.17
a set: k from 1,000 to 10,000 = 1.23; best line through all sizes k = 1.16
two loops, predicted for 100,000 orders: 422 s
```

Read it: the set's time grew about 17 times from 1,000 to 10,000 orders and 12 times from 10,000 to 100,000 (k = 1.23, and 1.16 through all three sizes): linear, with the caches of theory part 4 making it a little steeper. The two loops grew about 147 times (k = 2.17): quadratic. Your numbers will differ a little; the exponents should land near 1 and 2.

### 3. The full measurement (2 min)

[`time_search.py`](../../labs/024-how-fast-is-your-code/time_search.py) uses the finished code of `src/scratch/complexity/`, so it works before you fill your gaps. Open it while it runs: its top lists the six parts and explains every word. It takes about a minute and a half:

```bash
uv run python labs/024-how-fast-is-your-code/time_search.py
```

With `--big` it also runs the two loops on 100,000 orders, once, which takes about four more minutes; without it, it prints their predicted time instead. What it printed on our server in one run without `--big` (the tables of the theory give the medians of three such runs; with `--big`, the empty cell of the two loops holds their measured time instead, 306, 322 and 347 seconds in our three runs):

```
1. Which customers ordered more than once? (median time of one call)
      orders  repeats       two loops       sorting         a set
       1,000       34         19.1 ms      185.5 µs       48.9 µs
      10,000      334      2,819.7 ms        2.9 ms      881.5 µs
     100,000    3,352         (--big)       37.9 ms       10.5 ms

2. Reading the growth
   two loops  1,000 -> 10,000: x147.7, k = 2.17
              best line through 2 sizes: k = 2.17, about n^2: quadratic (10x the items, about 100x the time)
              predicted for 100,000 orders: 416 s (run --big to check)
              predicted for 1,000,000 orders: 61,516 s (0.7 days)
   sorting    1,000 -> 10,000: x15.6, k = 1.19; 10,000 -> 100,000: x13.1, k = 1.12
              best line through 3 sizes: k = 1.15, about n^1: linear (10x the items, about 10x the time)
   a set      1,000 -> 10,000: x18.0, k = 1.26; 10,000 -> 100,000: x11.9, k = 1.07
              best line through 3 sizes: k = 1.17, about n^1: linear (10x the items, about 10x the time)
              predicted for 1,000,000 orders: 164.1 ms

3. Timing correctly: the set search on 10,000 orders
   31 single calls:        best 846.4 µs, median 848.5 µs, worst 856.5 µs (worst / best = 1.0)
   first call on a fresh list: median 1.1 ms; the calls after it: median 845.3 µs (11 lists)
   one order: reading the clock costs 46 ns; the call timed alone 31 times: best 322 ns, median 330 ns, worst 472 ns; 1,000,000 calls per timing: median 214 ns
   our time_call, 500 calls per timing, 7 timings: best 851.1 µs, median 857.5 µs, worst 897.8 µs
   timeit.repeat, the same:                  best 860.8 µs, median 871.7 µs, worst 996.2 µs

4. Small and large inputs: the set search (median of 7 timings of many calls)
         1 orders      0.2 µs     218 ns per order
        10 orders      0.6 µs      64 ns per order
       100 orders      5.5 µs      55 ns per order
     1,000 orders     54.9 µs      55 ns per order
    10,000 orders    917.5 µs      92 ns per order
   100,000 orders     11.8 ms     118 ns per order
   k from 1 to 10: 0.47
   k from 10 to 100: 0.93
   k from 100 to 1,000: 1.00
   k from 1,000 to 10,000: 1.22
   k from 10,000 to 100,000: 1.11

5. Memory: the peak of extra memory during one call (no id repeats)
      orders       two loops       sorting         a set   the list itself
       1,000          0.5 kB       11.8 kB       40.5 kB           79.9 kB
      10,000          0.5 kB      117.2 kB      640.5 kB          796.1 kB
     100,000       (skipped)    1,171.8 kB    6,144.5 kB        7,911.1 kB

6. The worst case: keys that all collide
   hash(0) = 0, hash(2,305,843,009,213,693,951) = 0, hash(2 x that) = 0
      keys   ordinary: build   colliding: build   missing key, ordinary   colliding
     1,000           29.4 µs             9.8 ms                   41 ns     20.9 µs
     2,000           63.7 µs            37.3 ms                   40 ns     34.9 µs
     4,000          119.0 µs           156.9 ms                   41 ns     84.8 µs
     8,000          268.5 µs           638.0 ms                   41 ns    153.2 µs
   building, ordinary: k = 1.05, about n^1: linear (10x the items, about 10x the time)
   building, colliding: k = 2.01, about n^2: quadratic (10x the items, about 100x the time)
```

What to look at:

- **Part 1 and 2:** the three ways on three sizes, and the exponent from each pair of sizes and from all three. Compare the predicted time of the two loops on 100,000 orders (from 1,000 and 10,000) with the time `--big` measured.
- **Part 3:** the noise. The same call timed 31 times in one run varies little; compare its median with the one in part 1, and with your second run of the script, which may differ more. The first call on a fresh list is slower than the calls after it. A call on one single order timed alone looks slower than the same call timed a million times and divided. `timeit` and our timer agree within the noise.
- **Part 4:** the time per order is not constant: high for one order (the fixed cost of a call), flat in the middle, higher again at 100,000 (the caches).
- **Part 5:** the two loops need half a kilobyte at both sizes measured, O(1); sorting and the set grow with n, O(n).
- **Part 6:** with keys that all have the hash 0, building the set grows about four times per doubling, and one lookup takes thousands of times longer.

We ran the script three times with `--big` and three more times without it. The two loops on 100,000 orders took 306, 322 and 347 seconds; the other numbers of the theory are the medians of the three runs without `--big`, and they moved by up to about 20% from run to run (theory part 3 says why).

### 4. The tests of the finished version (1 min)

```bash
uv run pytest tests/test_scratch_complexity.py
```

[`tests/test_scratch_complexity.py`](../../tests/test_scratch_complexity.py) checks the finished code against the references: our fitted slope must equal **`numpy.polyfit`** on noisy made-up timings; with the same fake clock, our `time_call()` must measure exactly what **`timeit.Timer.repeat`** measures, and our `auto_number()` must choose the same number of calls as **`timeit`'s autorange**; `peak_memory()` must see a temporary buffer of a million bytes; and the three searches must agree with **`collections.Counter`**. No test depends on the speed of the server. On ours: `26 passed` in under a second.

### What you built

- The fast search, a timer with a warm-up and a median, and the exponent from two sizes and from many, written by you: [`gym/024-how-fast-is-your-code/task.py`](../../gym/024-how-fast-is-your-code/task.py)
- The finished tools in the library of ideas built by hand: `time_call()`, `auto_number()`, `exponent_from_two()`, `fit_power_law()`, `read_exponent()` and `peak_memory()` in [`src/scratch/complexity/measure.py`](../../src/scratch/complexity/measure.py), and the three searches in [`src/scratch/complexity/repeats.py`](../../src/scratch/complexity/repeats.py)
- Tests against NumPy, `timeit`, `tracemalloc` and `Counter`: [`tests/test_scratch_complexity.py`](../../tests/test_scratch_complexity.py)
- A script that measures time, noise, growth, memory and the worst case: [`labs/024-how-fast-is-your-code/time_search.py`](../../labs/024-how-fast-is-your-code/time_search.py)
- An answer for Priya: use the set. On 100,000 orders it took 10.1 ms against 322 s for the two loops; ten times the orders made it about 12.1 times slower, so a million orders will take a fraction of a second (154 ms predicted), where the two loops would need about 12 hours. Extra memory: O(n), about 6 MB per 100,000 orders. In SQL the same question is one `GROUP BY customer_unique_id HAVING count(*) > 1`, which PostgreSQL often answers with a hash table too.

## Quiz after

These questions are about what you built and saw. Write your answer on the **Your answer** line under each question. Answer all 10 first, and only then check them in [Answers: quiz after](#answers-quiz-after) at the end of this page.

Reminder: **big O** says how the work grows with the size n of the input; the **exponent** k is the power in "time = c × n^k" (1 linear, 2 quadratic); the **median** is the middle value of several timings after sorting them; a **set** is Python's hash table of keys.

**1.** The two loops compare every order with every later one. How many comparisons do they make for 10,000 orders?

- A. 10,000
- B. 100,000
- C. 20,000,000
- D. 49,995,000

**Your answer:**

**2.** The two loops took 19.1 ms for 1,000 orders and 2,778 ms for 10,000. What is the exponent k, and how do you say it?

- A. k = 10: ten times the orders, ten times the exponent
- B. k = 1: the time grew, so it is linear
- C. k = log(145) / log(10) = 2.16: ten times the orders made it 145 times slower, about ten squared, so quadratic
- D. k = 145 / 10 = 14.5

**Your answer:**

**3.** Inside one run, the median of 31 timings of the set search on 10,000 orders ignored the one or two slow calls. But over seven runs of the whole script, the median itself moved from 837 µs to 998 µs; the two loops on 100,000 orders took 306, 322 and 347 seconds in three runs. What do you do about it?

- A. Nothing: the first run is the true one, the others were disturbed
- B. Repeat the whole measurement at different moments and give the median with the range: the noise between runs (what else the server does, the processor's speed, where data lands in memory) can be bigger than the noise inside one run
- C. Give the fastest time ever seen, and only that
- D. Switch the garbage collector on, so that the runs agree

**Your answer:**

**4.** Python's documentation for `timeit` recommends the best (minimum) of the timings, while this course gives the median. Which is right?

- A. Only the mean (average), because it uses every timing
- B. Both are honest if you say which one you give: the best is a lower bound of what the machine can do, the median is closer to what a user sees on a shared server
- C. Only the minimum; the median is always wrong
- D. Only the worst, because users remember the slowest

**Your answer:**

**5.** The set search's exponent came out 1.23 from 1,000 to 10,000 orders, and 1.08 from 10,000 to 100,000, not exactly 1. How do you read that?

- A. The set search is O(n^1.2), a new class between linear and quadratic
- B. The measurement is broken and must be repeated until it shows 1.00
- C. It is linear: measured exponents are moved by caches (the set of 100,000 ids no longer fits into the processor's fast memory), fixed costs and noise, so you round to the nearest shape and check with a third size
- D. It is quadratic, because it is bigger than 1

**Your answer:**

**6.** On lists with no repeated id, the peak extra memory of the two loops was about half a kilobyte at 1,000 and at 10,000 orders; the set needed 640.5 kB at 10,000 and 6,144.5 kB at 100,000. What are their space complexities?

- A. Both O(n), because both read the whole list
- B. Two loops O(1) extra space, the set O(n) extra space
- C. Two loops O(n²), because they make n² comparisons
- D. The set O(1), because a set lookup is O(1)

**Your answer:**

**7.** Building a set of 8,000 ordinary whole numbers took 260.8 µs; of 8,000 numbers that are all multiples of 2⁶¹ − 1, 606.9 ms. Why?

- A. Python's hash of a whole number is its remainder after dividing by 2⁶¹ − 1, so all these numbers have the hash 0: they all start at the same slot, and each new one walks past all the ones before it, O(n²) in total
- B. Big numbers take longer to compare
- C. The set ran out of memory and used the disk
- D. Python randomizes the hash of numbers at each start, and this start was unlucky

**Your answer:**

**8.** From the timings at 1,000 and 10,000 orders, the two loops were predicted to take 404 s on 100,000 orders. How sure can you be of such a prediction?

- A. Completely: a prediction from a formula is exact
- B. Not at all: you can never predict beyond what you measured
- C. It is exact only if the server is idle
- D. Good for the shape and roughly for the time, ten times beyond the largest measured size; the farther you extrapolate, the more caches and memory can change the seconds, so measure the largest size you can and say how far you went

**Your answer:**

**9.** An interviewer asks: "What is the time and space complexity of your solution?" (the set search). Which answer has everything that is expected?

- A. "n is the number of orders. Time O(n) on average, one pass with O(1) set lookups; extra space O(n) for the set; worst case O(n²) if all ids collided; sorting in place would trade it for O(n log n) time and O(1) extra space."
- B. "It is fast: under 12 milliseconds."
- C. "O(1), because sets are O(1)."
- D. "O(n²), to be safe."

**Your answer:**

**10.** From 10,000 to 100,000 orders, sorting got 13.3 times slower: an exponent of 1.12, very close to the set's. Why do we still say "O(n log n)" for it, and not "linear"?

- A. Because sorting is always slower than a set
- B. Because the exponent of sorting is exactly 1.5
- C. Because O(n log n) and O(n) are the same thing
- D. Because the shape comes from the code (it sorts, and sorting is O(n log n)); at these sizes log n grows only from 13.3 to 16.6, so n log n grows 12.5 times for 10 times the size, which a timing cannot tell apart from a slightly slow linear search

**Your answer:**

**Done?** Check yourself in [Answers: quiz after](#answers-quiz-after).

## Interview questions

After this iteration you can answer these. Pick two, say your answer out loud in under 2 minutes, then compare with the [model answers](#answers-interview-questions) at the end of this page.

A few words appear in almost every question:

- **Big O, time and space complexity:** how the steps (time) or the memory (space) of a solution grow with the size n of its input: O(1) constant, O(n) linear, O(n log n) sorting, O(n²) every pair.
- **Hash map (hash table):** the table inside Python's dictionaries and sets; a **hash function** turns a key into a number that says where the key lives, so a lookup is O(1) on average.
- **Median:** the middle value of several timings after sorting them.

### Coding round (machine learning, data and AI engineering)

**1. What is the time and space complexity of your solution? (Asked after "find the duplicates in a list".)**

*Four parts: name n, time with a reason, extra space, the worst case and the trade-off. Then one sentence with numbers if you measured.*

**2. How do you measure how fast a piece of Python code is?**

*The clock, the warm-up, repeats, the median or the best, many calls per timing, what not to put inside the timed part. Name the tool.*

**3. Your script works on 1,000 rows and never finishes on 100,000. How do you find out why, and how long will it take on a million?**

*Time it on two sizes ten times apart, read the exponent, look in the code for the loop inside a loop. Then predict, and say how sure you are.*

**4. When is a hash map lookup not O(1)?**

*Think of keys with the same hash, of what Python does then, and of an attacker who chooses the keys.*

**5. Can you find the duplicates with O(1) extra space? What does it cost?**

*Two loops, or sorting in place. Compare their time, and what sorting in place does to the caller's list.*

**6. Big O says your solution is O(n), but on 10 times the data it got 13 times slower. Is big O wrong?**

*Big O counts steps, not nanoseconds. Think of caches, fixed costs and noise, and of what a third size would show.*

### From the question banks

The folder [questions/](../../questions/) holds three lists of interview questions, with an estimate of how often each one is asked: **AI** (AI engineering), **DE** (data engineering) and **ML** (machine learning engineering). The number is the question's number in its list. This iteration prepares you for the question below. Ask yourself it. The last column says where on this page the answer is.

| Bank | Question | Where the answer is |
|---|---|---|
| ML 65 | Estimate the time and space complexity of your solution | [Interview questions 1, 5 and 6](#answers-interview-questions), [Theory, parts 2, 5, 6 and 7](#7-saying-it-in-the-form-interviewers-expect), [Practice, step 3](#3-the-full-measurement-2-min) |

## Finish

1. Add a row for this iteration to the [progress table](../README.md#progress), with your two quiz scores and the date, for example:

```
| 024 | [How fast is your code?](phase-02-first-model/024-how-fast-is-your-code.md) | Scratch | 6/10 | 9/10 | 2027-01-19 |
```

2. Add what you measured to the [scoreboard](../../docs/scoreboard.md), with your own numbers from step 3 of the practice (put the next free number in the first column):

```
| N | 024 · How fast is your code? | Customers who ordered more than once, 100,000 made-up orders, one pass with a set (scratch.complexity.repeats) | 10.1 ms, k = 1.16 (linear) | two loops: 322 s, k = 2.11 (quadratic) | `uv run python labs/024-how-fast-is-your-code/time_search.py --big` |
```

3. Update the counts in the README (how many iterations you have finished, how ready you are for each interview, how far the next milestone is):

```bash
uv run python scripts/build_roadmap.py
```

4. Save a snapshot of your work in git (the project's history) and upload it. Your filled-in `task.py` goes in too: it is your solution.

```bash
git status
git add -A
git commit -m "Iteration 024: how fast is your code?"
git push
```

## Answers

Open each part only after you have answered its questions.

### Answers: quiz before

**1. D.** Taught in 'Drill: count things with Python', theory part 4: big O keeps only the part that grows fastest and drops constant factors. 2n steps grow exactly like n: twice the lines, twice the time. This page adds the measurement: an exponent of 1 on the log-log scale says "linear" whatever the constant factor is, because a factor of 2 moves the line up but does not change its slope.
*Why not the others:* A: O(2n) is not wrong, but nobody writes it, because it means the same as O(n). B: two loops one *after* the other add up (n + n); only loops one *inside* the other multiply (n × n). C: the 2 multiplies n; it is not added to it.

**2. C.** Taught in 'Drill: count things with Python', theory part 4 and interview answer 6: a list is one block of memory, so removing the item at the front moves every other item one place: O(n) for each `pop(0)`. With a hundred thousand waiting requests, each removal moves a hundred thousand references. `collections.deque` is built for queues: adding or taking at either end is O(1).
*Why not the others:* A: `append` is O(1) amortized (on average; now and then the list moves to a bigger block). B: a list can hold millions of items. D: `pop` never sorts.

**3. C.** Taught in 'Drill: count things with Python', theory part 4: "Name every size." n is the number of lines, u the number of different addresses, k the number of results. Counting is O(n), the heap of ten is O(u log k). Saying "O(n)" without saying what n is, is one of the mistakes this page warns about again.
*Why not the others:* A: nothing in the log says who is logged in; k is the ten results asked for. B: the size in bytes is a third possible size, but the solution does not depend on it. D: u was 155,155 and k was 10, while n was 1,000,000.

**4. B.** Taught in 'Drill: count things with Python', theory part 7: 4,191 ÷ 427 = 9.8: ten times the lines, about ten times the time, the sign of linear growth. This page turns that sentence into a number, the exponent: log(9.8) ÷ log(10) = 0.99.
*Why not the others:* A: O(n²) would give about a hundred times, 42 seconds. C: the time grew almost tenfold. D: two sizes are enough to estimate the growth; a third one checks it, as this page does.

**5. A.** Taught in 'Indexes and query plans', theory part 3: "Use the counts, not only the time." The rows and pages are facts that come out the same in every run; the time moved from 27 to 39 ms between single runs because other programs share the server. This page meets the same problem in Python: one search timed 31 times gave a spread of times, and a count of steps (n × (n − 1) ÷ 2 comparisons) does not move at all.
*Why not the others:* B: EXPLAIN ANALYZE prints the execution time. C: PostgreSQL bills nothing; pages matter because each one is work, and from a disk a trip. D: the time was right; it only varies from run to run.

**6. D.** Taught in 'Indexes and query plans', theory part 5: one page of a B-tree points to hundreds of pages below it, so each level multiplies the rows it can reach by hundreds. A thousand times more rows adds one or two levels. That is O(log n): the depth grows with the logarithm of the rows, the slowest growth after O(1) in this page's table.
*Why not the others:* A: that would be linear growth, O(n), the opposite of what a tree is for. B: pages have a fixed size (8 kB); the tree gets deeper, not wider pages. C: the index works the same at any size; the planner reads the whole table only when a query asks for a large share of it.

**7. A.** Taught in 'Keys and normal forms', theory part 7: a **hash join** builds a hash table of one side and finds each partner in one lookup, but it can only look up values that are equal (`=`). With `IS NOT DISTINCT FROM` on every column, PostgreSQL fell back to a **nested loop**: every row of one side compared with every row of the other, O(n × m) instead of O(n + m). It is the two loops of this page against the set, inside a database.
*Why not the others:* B: all the data was in memory in both cases. C: comparing NULL is as fast as comparing a number. D: the join did not get that far; it was comparing rows.

**8. B.** Taught in 'The first prediction', practice step 5: the test feeds the same orders to our baseline and to `DummyClassifier`, and they must agree. A well-known library is a reference that thousands of people use and check. This page does the same for its timing tools: our timer must measure exactly what Python's `timeit` measures, and our fitted slope must equal NumPy's `polyfit`.
*Why not the others:* A: the test is about being right, not fast. C: the product keeps our own small loader; the library is the yardstick. D: `DummyClassifier` measures nothing about speed.

**9. A.** Taught in 'Serve the model as an API', theory part 6: latencies have a long tail, a few requests that wait much longer than most, and the average mixes them into one number that looks fine. The p95 says what 95 out of 100 users stay under. This page uses the same idea for timings: it gives the median, and shows the best and the worst next to it.
*Why not the others:* B: an average can be computed for any number of values. C: in a long tail the p95 is usually *bigger* than the average. D: the average of the waits is in seconds.

**10. C.** Taught in 'A client that survives errors', theory part 3: for n = 6, base × 2^(n−1) = 0.5 × 2⁵ = 0.5 × 32 = 16 s, and min(8, 16) = 8 s: the cap. Doubling is **exponential** growth, much faster than any power of n on this page: without the cap the limit before the eleventh retry would be 0.5 × 2¹⁰ = 512 s.
*Why not the others:* A: 3 s = 0.5 × 6 would be a wait that grows by the same step each time, linear growth, not doubling. B: 4 s is the limit before the fourth retry, 0.5 × 2³. D: 16 s is what the formula gives before the cap is applied.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress).

Now go back up and read the [theory](#theory).

### Answers: quiz after

**1. D.** n × (n − 1) / 2 = 10,000 × 9,999 / 2 = 49,995,000. The first order is compared with 9,999 others, the second with 9,998, down to 0; adding them up gives that formula. Ten times the orders (from 499,500 comparisons for 1,000) means about a hundred times the comparisons: O(n²).
*Why not the others:* A: that is one step per order, the set search. B: ten steps per order. C: 20 million would be n × 2,000; the real count is n × (n − 1) / 2.

**2. C.** k = log(t₂ / t₁) / log(n₂ / n₁): "the log of how many times longer, divided by the log of how many times bigger". 2,778 ÷ 19.1 = 145, and log(145) / log(10) = 2.16. An exponent near 2 is quadratic, as the n × (n − 1) / 2 comparisons say. It is a little above 2 because at 10,000 orders the list read again and again fits less well into the processor's caches.
*Why not the others:* A: 10 is how many times bigger the input is, not the exponent. B: growing is not enough for linear; linear means about 10 times for 10 times the size, and this grew 145 times. D: dividing the ratios instead of their logs gives a meaningless number.

**3. B.** The calls of one run happen within a second or two, under the same conditions; runs minutes apart do not: another program may be busy, the processor may run at another speed, the data may land elsewhere in memory. So one run, however many repeats it has, shows only part of the noise. Repeat the whole thing and report the median with the range, for example "322 s (306 to 347 s, three runs)".
*Why not the others:* A: nothing makes the first run more true than the others. C: the fastest time is a fair lower bound, but alone it hides that a user may wait 347 s. D: the garbage collector is switched *off* while timing, by timeit and by our timer, so that its pauses do not add noise; switching it on adds noise.

**4. B.** The best is the time when nothing disturbed the run: a lower bound of what the machine can do, and the number `timeit`'s documentation recommends. The median is the middle timing: it ignores single disturbed runs, but includes the usual load of a shared server, so it is closer to what a user sees. Say which one you give. This course gives medians, as in every iteration so far.
*Why not the others:* A: the mean of a few timings is pulled up by one disturbed run. C: the median is a sound summary, just a different one. D: the worst says mostly what another program did at that moment.

**5. C.** Big O counts steps, and the set search does one lookup per order at every size. But a step costs more when the set no longer fits into the processor's caches: 86 ns per order at 10,000 orders, 103 ns at 100,000. Fixed costs per call and noise move measured exponents too. So round: 1.1 or 1.2 is "linear", and a third size (or the code) confirms it.
*Why not the others:* A: there is no such step count in the code: one lookup per order. B: no repeat will give exactly 1.00; the measurement is fine. D: quadratic would be about 100 times for 10 times the size, not 13 to 16.

**6. B.** The two loops keep only a few counters, whatever the size: O(1) extra space (besides the answer, which was empty here). The set `seen` holds a reference to every id: about 63 to 66 bytes per order at these sizes, so ten times the orders take about ten times the memory: O(n) extra space. That is the trade of the set: memory for time.
*Why not the others:* A: reading the input is not storing it; space counts what the solution keeps. C: comparisons are time, not memory. D: the O(1) is the time of one lookup; the set itself grows with every new id.

**7. A.** Python's documentation ("Hashing of numeric types") says the hash of a whole number is its remainder after dividing by the prime 2⁶¹ − 1 on a 64-bit computer, so 0, 2⁶¹ − 1, 2 × (2⁶¹ − 1), ... all have the hash 0. A set finds a key by starting at the slot its hash names and trying other slots in an order computed from the hash; with the same hash, every key follows the same path, so the k-th key walks past k − 1 others. Building the set: n × (n − 1) / 2 steps, O(n²), about four times per doubling in our table.
*Why not the others:* B: comparing two whole numbers of this size is about as fast as comparing small ones; the problem is how many comparisons. C: 8,000 numbers take a few hundred kilobytes. D: Python randomizes the hash of text and bytes, not of numbers; that is why these collide on every run.

**8. D.** A prediction assumes the time keeps growing like n^k. Ten times beyond the largest size, it was 25% too high here: predicted 404 s, measured 322 s, because the exponent from the two small sizes (2.16) was a little too steep. Right shape, rough seconds. But the farther you go, the more can change: the data may stop fitting into a cache or into memory, and then each step costs more. So give the prediction with the measured sizes and how far beyond them you went.
*Why not the others:* A: the exponent itself is a measurement with noise. B: predicting is the point of the exponent; it just has an error. C: an idle server reduces noise, but does not make extrapolation exact.

**9. A.** It names n, gives the time with its reason, the extra space with what takes it, the worst case and when it happens, and the alternative with its trade-off. That is the four-part answer of theory part 7. If you measured, add one sentence with numbers.
*Why not the others:* B: a time without the size and the growth says nothing about the next size. C: O(1) is one lookup; the search does n of them, and the set takes O(n) memory. D: O(n²) is the worst case, not the usual one; and "to be safe" shows you did not work it out.

**10. D.** From 10,000 to 100,000, n log n grows 100,000 × 16.6 / (10,000 × 13.3) = 12.5 times: an exponent of 1.1, the same as a slightly slow linear search. Timing cannot tell them apart at these sizes; the code can: it calls `sorted()`, and comparison sorting is O(n log n).
*Why not the others:* A: sorting was slower here, but that is not why we call it n log n; a slow linear method is still linear. B: no measurement here gave 1.5. C: n log n grows faster than n; at huge n the difference becomes large.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress) next to your quiz-before score.

Next: the [interview questions](#interview-questions).

### Answers: interview questions

Read these only after you have answered out loud. The words in **bold** are the proper technical terms: use them in a real interview. The plain explanation next to each one is for you, so you understand what you are saying.

#### 1. What is the time and space complexity of your solution? (Asked after "find the duplicates in a list".)

- **The code** (one pass with a set):

```python
def find_duplicates(items):
    seen, repeated = set(), set()
    for item in items:
        if item in seen:
            repeated.add(item)
        else:
            seen.add(item)
    return repeated
```

- **The answer, in four parts:** "Let n be the number of items. **Time O(n) on average**: one pass, and a set lookup and insert are O(1) on average. **Extra space O(n)** for `seen`, plus the answer, at most n / 2 items. **Worst case O(n²)**, if all items had the same hash, because each lookup would walk through all the colliding keys; Python randomizes the hash of strings, so that needs a bad hash function or an attacker. **Trade-offs:** sorting in place gives O(n log n) time and O(1) extra space but changes the input; two loops give O(1) space and O(n²) time."
- **Numbers, if you measured:** "On 100,000 made-up orders: 10.1 ms with the set, 322 s with two loops. Ten times the orders made the set about 12.1 times slower, linear, and the two loops about 116 times slower, quadratic."
- **If the input does not fit into memory:** split it by the hash of the item into files that do, so that equal items land in the same file, and find the duplicates of each file on its own ('Drill: count things with Python' shows this for counting).

#### 2. How do you measure how fast a piece of Python code is?

- **The tool:** `timeit` (`python -m timeit` on the command line, or `timeit.repeat` in code), or the same steps by hand with `time.perf_counter()`, the precise clock that only moves forward. Never `time.time()`, the wall clock, which can jump.
- **The steps:** build the input first, outside the timing; **warm up** with one untimed call (first calls pay one-time costs: on our server, 1.1 ms for the first call against 837 µs after it); time **many calls per timing** so each timing lasts at least about 0.2 s (`timeit`'s autorange); take **several timings** (5 to 7); switch the **garbage collector** off during the timing (`timeit` does it).
- **The summary:** the **minimum** (what the machine can do, `timeit`'s advice) or the **median** (what a user sees on a shared machine); say which. Never the mean of a few.
- **The noise is real, and the median does not remove all of it:** the median of 31 timings of the same 0.9 ms call ignored the one or two slow calls of a run, but over seven runs the median itself moved from 837 µs to 998 µs. A call of a few hundred nanoseconds timed alone looked 54% slower than with many calls per timing, because reading the clock costs 45 ns.
- **For a whole program:** a profiler first (`python -m cProfile`, a tool that counts how long each function took) to find where the time goes, then `timeit` on that part. And for growth: time two sizes ten times apart.

#### 3. Your script works on 1,000 rows and never finishes on 100,000. How do you find out why, and how long will it take on a million?

- **Measure two sizes ten times apart:** 1,000 and 10,000. The exponent is k = log(t₂ / t₁) / log(10). Our two loops: 19.1 ms and 2,778 ms, 145 times longer, k = 2.16: quadratic. A third size checks it.
- **Find the loop inside the loop:** an explicit inner `for`, or a hidden one: `x in some_list`, `list.index`, `list.pop(0)`, `df[df.id == x]` inside a loop over rows, a SQL query sent once per row. Replace it with a hash map (a set or dictionary), a sort, or one join.
- **Predict:** t = t₁ × (n / n₁)^k. Our two loops: predicted 404 s for 100,000 orders, measured 322 s (25% less); a million would take about 12 hours. The set: 154 ms predicted for a million.
- **Say how sure:** good for the shape; the seconds can change when the data stops fitting into a cache or into memory. Measure the largest size you can before promising anything.

#### 4. When is a hash map lookup not O(1)?

- **When keys collide.** A hash map puts each key at the slot its hash names. Keys with the same hash land on the same slot; Python then tries other slots in an order computed from the hash (**open addressing**; Java's HashMap keeps a list per slot, **chaining**). If many keys share a hash, a lookup walks through all of them: **O(n) worst case**, and building the map O(n²).
- **A real example in Python:** the hash of a whole number is its remainder after dividing by 2⁶¹ − 1, so the multiples of 2⁶¹ − 1 all have the hash 0. On our server, building a set of 8,000 of them took 606.9 ms against 260.8 µs for 8,000 ordinary numbers, and one lookup of a missing key 146.9 µs against 40 ns.
- **The attack:** **hash flooding** sends many keys made to collide (for example, the fields of a web request) so that a small request costs seconds. Python answers by **randomizing the hash of strings and bytes** at each start (`PYTHONHASHSEED`); Java turns long chains into balanced trees, O(log n) per lookup.
- **Other costs besides collisions:** growing the table now and then copies all keys (one slow insert, **amortized O(1)**); computing the hash of a long key is O(length of the key); and a full table in a slow part of memory (no cache) makes each O(1) step slower.

#### 5. Can you find the duplicates with O(1) extra space? What does it cost?

- **Two loops:** O(1) extra space, O(n²) time: our 322 s for 100,000 orders, and about 12 hours for a million.
- **Sort in place, then compare neighbours:** `items.sort()` and one pass, O(n log n) time. Extra space O(1) as most interviewers count it; strictly, Python's sort may need up to n / 2 references while merging, and a heapsort would be truly O(1) extra. The cost: **the caller's list is changed** (its order is lost), so say so, or ask whether that is allowed.
- **For numbers in a known small range** (for example, values from 1 to n in a list of n + 1), there are O(n)-time, O(1)-space tricks: mark seen values by flipping the sign at their position, or treat the list as a linked list and find its cycle (Floyd's "tortoise and hare"). These are puzzle answers; name them only when the range is given.
- **In practice:** the set, O(n) time and O(n) space, unless memory really is the limit: on our server about 6 MB per 100,000 orders.

#### 6. Big O says your solution is O(n), but on 10 times the data it got 13 times slower. Is big O wrong?

- **No: big O counts steps, not nanoseconds.** It says the steps grow ten times; it says nothing about the cost of each step, which can change with the size.
- **Caches:** a set of 10,000 ids fits into the processor's fast caches, a set of 100,000 less so; more lookups wait for main memory. Our set search: 86 ns per order at 10,000 orders, 103 ns at 100,000; k = 1.08.
- **Fixed costs** make the small size look slow (and the exponent look smaller); **noise** moves every timing; **n log n** looks like k ≈ 1.1 at these sizes.
- **What to do:** round the exponent to the nearest shape, check with a third size, and look at the code. If a third size gave about 100 times for 10 times the data, then there is a hidden quadratic step, and big O of the code was worked out wrong.

### Answers: practice

The four gaps of `gym/024-how-fast-is-your-code/task.py`. Your lines may look different and still be right: the tests decide.

**Gap 1**, in `repeats_with_set()`, before `return repeated`:

```python
seen = set()  # every id met so far
for customer in ids:
    if customer in seen:  # met before: this customer came back
        repeated.add(customer)
    else:
        seen.add(customer)  # first time: remember it
```

Each id costs one lookup and at most one insert, O(1) each on average: O(n) for the pass. (Shorter, with the same cost: `counts = Counter(ids)` and `{c for c, k in counts.items() if k > 1}`; one line slower, `{c for c in ids if ids.count(c) > 1}`, hides a loop inside `count` and is O(n²).)

**Gap 2**, in `median_seconds()`, between `times = []` and the `return`:

```python
func(items)  # the warm-up: not timed
for _ in range(repeats):
    start = clock()
    func(items)
    times.append(clock() - start)
```

The test gives a fake clock: the warm-up "takes" 9 s, the timed calls 1, 2, 100, 3 and 4 s. Your function must not count the 9, and the median of the other five is 3: the 100 does not move it.

**Gap 3**, in `exponent_from_two()`:

```python
return math.log(t2 / t1) / math.log(n2 / n1)
```

From t₂ / t₁ = (n₂ / n₁)^k, take the log of both sides: log(t₂ / t₁) = k × log(n₂ / n₁), and divide.

**Gap 4**, in `slope_on_log_log()`:

```python
xs = [math.log(n) for n in sizes]
ys = [math.log(t) for t in times]
mean_x = sum(xs) / len(xs)
mean_y = sum(ys) / len(ys)
top = sum((x - mean_x) * (y - mean_y) for x, y in zip(xs, ys))
bottom = sum((x - mean_x) ** 2 for x in xs)
return top / bottom
```

The same formula is in the finished version, `fit_power_law()` in [`src/scratch/complexity/measure.py`](../../src/scratch/complexity/measure.py), which also returns the constant factor c, so that it can predict.

---

<!-- nav:start -->
**Previous:** [023 · From a business goal to an ML task](023-from-a-business-goal-to-an-ml-task.md) · **Next:** [025 · Drill: two numbers that add up](025-drill-two-numbers-that-add-up.md) · [Phase 02: One model, end to end](README.md) · [Roadmap](../../ROADMAP.md)

**Next milestone:** *The assistant answers from the handbook and shows where it found the answer.* (The whole RAG pipeline, in 8 iterations)
<!-- nav:end -->
