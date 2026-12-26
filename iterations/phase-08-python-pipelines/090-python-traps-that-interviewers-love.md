# 090 · Python traps that interviewers love

`DE` · `Scratch` · [Phase 08: The first pipeline](README.md) · 30 minutes

**Goal:** predict, run and explain four short Python programs that print something surprising: a list used as a default value, two names for one object, a copy that is not a copy, and a sort by two fields that comes out in the wrong order. For each one, draw the picture of names pointing to objects that explains it, find the bug it would cause in Orbit's pipeline, and fix that bug in five small functions with tests that catch every trap.

**You will learn:** that a name in Python is a label stuck on an object, and what follows from that; which objects can change (mutable) and which cannot (immutable); why a default value is computed once, when the function is defined, and the fix with `None`; the difference between identity (`is`, `id()`) and equality (`==`), and why `is` happens to work for small whole numbers and must still never compare numbers or texts; shallow and deep copies, and the two one-line ways to build many lists that are really one; what pandas 3 changed with copy-on-write, and what even its `.copy()` does not copy; sort keys, the stable sort, and the two ways to sort by two fields in two directions; what a deep copy cost on our server (about 15 times the time of a shallow one); and which of these traps a code checker catches for you, and which only a test catches.

**Words you need first:**

- **Python, list, dict, function:** Python is the programming language of this course. A **list** holds values in order, `[3, 1, 4]`; a **dict** (dictionary) holds keys with a value each, `{"o2": -5.0}`; a **function** is a named piece of code that takes values in (its **arguments**) and gives a value back.
- **In place, `id()`:** a function works **in place** when it changes the object it was given instead of building a new one, as `nums.sort()` does; **`id(x)`** is the number that names an object while it lives, so the same id means the same object ('Drill: tables in place').
- **Reference:** what a list slot holds: the address of an object in memory, not a copy of the object. A sorted copy of 100,000 order ids took 8 bytes per order because it holds references ('How fast is your code?').
- **Sort key:** what a sort compares. `sorted(pairs, key=lambda pair: (-pair[1], pair[0]))` sorts by the biggest count first, then by the name ('Drill: count things with Python'). A **lambda** is a small function written in one line.
- **pandas:** the Python library for tables; its table is a **DataFrame** and one column a **Series** ('Look before you model'). The project uses pandas 3.
- **Pipeline:** a program that fetches data, checks it and stores it, every night. This phase builds Orbit's first one, starting in 'A small pipeline: read, check, write'.

> **From Olu, engineer on call:** Last night we re-ran the orders pipeline for two missed days in one go, with a small helper a colleague had added to collect the rejected rows. The second day's list of rejects also held every reject of the first day, so it looked as if the shop had twice as many broken orders as it had. Nobody changed the rules, and the code did exactly what it says. Please find out how a program can "remember" rows from one run to the next, and teach me the other Python traps of this kind before one of them reaches the nightly job.

## How to use this page

Everything for this iteration is on this one page. Work from top to bottom, and do not look at the answers before you have answered.

| Step | What you do | Time |
|---|---|---|
| [Quiz before](#quiz-before) | Answer 10 questions about earlier iterations, then check them | 5 min |
| [Theory](#theory) | Predict what four short programs print, then read why | 5 min |
| [Practice](#practice) | Run the four programs, fix five functions with the traps in them | 10 min |
| [Quiz after](#quiz-after) | Answer 10 questions about what you did, then check them | 5 min |
| [Interview questions](#interview-questions) | Answer two out loud, then compare with the model answers | 5 min |
| [Finish](#finish) | Write down your scores and what you measured, and save your work | 2 min |
| [Answers](#answers) | All the answers, at the end of the page | |

## Quiz before

All 10 questions come back to what earlier iterations taught about objects, copies and order: changing things in place and checking it with `id()` ('Drill: tables in place'), how the phase's pipeline keeps its rejected rows ('A small pipeline: read, check, write', whose code this page's traps would break), views in NumPy, references in a sorted copy, sort keys and ties in two drills, and two older ideas from SQL: NULL and the tie-breaker. Each one is marked *review* with the iteration it comes from. Write your answer on the **Your answer** line under each question, or run `uv run python scripts/quiz.py 090` to answer by clicking. Answer all 10 first, and only then check them in [Answers: quiz before](#answers-quiz-before) at the end of this page.

A few words used below: a **list** is Python's changeable sequence, `[3, 1, 4]`; **`id(x)`** is the number that names an object while it lives; **in place** means changing the object you were given instead of building a new one.

**1.** *(review: 'Drill: tables in place')* A turn of a grid (a list of rows, each row a list) ends with `grid[r] = grid[r][::-1]` for every row r. Before and after, `id(grid)` is the same number. Did the turn work in place?

- A. Yes: the same id for the grid proves that nothing new was built
- B. No: `id()` changes every time a list is read
- C. No: the outer list is the same object, but each `grid[r][::-1]` is a new list put in place of the old row, so the rows must be checked too
- D. Yes, because a slice `[::-1]` never makes a new list

**Your answer:**

**2.** *(review: 'Drill: tables in place')* Which pair is right about the two lines `nums += [7]` and `nums = nums + [7]`?

- A. Both build a new list
- B. Both change the list in place
- C. The first builds a new list; the second changes the list in place
- D. The first changes the list in place; the second builds a new list and puts the name `nums` on it

**Your answer:**

**3.** *(review: 'Search by meaning in NumPy')* `m` is a NumPy array (NumPy's table of numbers, kept in one block of memory). After `first_two = m[:2]` and `first_two[0, 0] = 100`, what is `m[0, 0]`?

- A. 100: slicing with `:` gives a view, a second name for the same memory, so writing into it changes `m`
- B. The old value: slicing always copies
- C. An error: a slice cannot be written to
- D. 100 in `first_two` and 0 in `m`, because NumPy fills copies with zeros

**Your answer:**

**4.** *(review: 'How fast is your code?')* Each order id is a text of 32 characters, a Python object of 73 bytes. Yet the sorted copy of 100,000 ids took only about 8 bytes per order (plus room for the sort's work). Why?

- A. Python compresses the texts while it sorts
- B. The sorted list holds a reference (the address of each id in memory) per order, not a copy of the id
- C. The sort keeps only the first character of each id
- D. tracemalloc does not count lists

**Your answer:**

**5.** *(review: 'Drill: count things with Python')* Two addresses have the same count. In which order does `Counter.most_common(10)` give them?

- A. In the order in which they were first seen, not by any rule of yours; if the order matters, say your rule and sort by (minus the count, the address)
- B. Alphabetically
- C. At random, different on every run
- D. It raises an error on ties

**Your answer:**

**6.** *(review: 'Drill: two numbers that add up')* What does `sorted(range(len(numbers)), key=numbers.__getitem__)` return?

- A. The numbers, sorted
- B. The positions 0, 1, 2, ... in their original order
- C. The numbers, each paired with its position
- D. The positions, sorted by the number at each position: compare position p by `numbers[p]`

**Your answer:**

**7.** *(review: 'A small pipeline: read, check, write')* The orders pipeline writes the good rows cleaned (no spaces, the status in small letters, prices with two decimals). How does it write a **rejected** row into `orders_rejected.csv`?

- A. Cleaned the same way, so that both files look alike
- B. With its values exactly as they came, plus the file it came from, its line number and its reasons, so that a person can see what arrived
- C. With the broken values replaced by NULL
- D. It does not write rejected rows; it only counts them in the log

**Your answer:**

**8.** *(review: 'A small pipeline: read, check, write')* A row of the drop has a negative price **and** no purchase time. What does `validate_row()` (the function that checks one row against the rules) return for it?

- A. A list with both reasons: every rule that fails adds its reason, so a row can have several (joined with `;` in the rejected file)
- B. Only the first reason it finds, because it stops at the first broken rule
- C. An empty list, because two problems cancel out
- D. It raises an exception, which stops the whole run

**Your answer:**

**9.** *(review: 'NULL: the value that is not there')* In PostgreSQL, what does `NULL = NULL` give, and what compares two values treating NULL as an ordinary value?

- A. True; `=` is enough
- B. False; use `<>`
- C. Unknown (NULL), which a filter drops; `IS DISTINCT FROM` (and `IS NOT DISTINCT FROM`) treat NULL as an ordinary value
- D. An error; NULL cannot be compared

**Your answer:**

**10.** *(review: 'Duplicates and upserts')* To keep the newest version of each order, you sort its rows and keep the first. What must be true of the last column you sort by?

- A. It must be a date
- B. It must be unique: if two rows tie on every sort column, the database may return either one, and the answer can change from run to run
- C. It must be sorted descending
- D. Nothing: the database always keeps the row it read first

**Your answer:**

**Done?** Check yourself in [Answers: quiz before](#answers-quiz-before), then come back and read the theory.

## Theory

Four programs that surprise almost everyone the first time, the one picture that explains all of them (names pointing to objects), the rules behind each, and the bug each would cause in Orbit's pipeline. Every new word is explained the first time it appears. The outputs below come from the four programs in [`labs/090-python-traps-that-interviewers-love/`](../../labs/090-python-traps-that-interviewers-love/), run on our server with Python 3.12.16 and pandas 3.1.2; all of them are collected in [`results.md`](../../labs/090-python-traps-that-interviewers-love/results.md). The rows in them are made up.

### 1. Predict first: four short programs

Interviewers show a few lines and ask "what does this print?". Your first guess is the point: write it down before reading on, on the **Your prediction** lines (or on paper). Step 1 of the practice asks you to compare.

**Program 1, a list as a default value.** A **default value** is the value an argument gets when the caller leaves it out: `def f(x=0)` means "x is 0 unless the caller gives another value". `run_day()` checks the rows of one day and collects the rejected ones with `reject()`. The pipeline runs it for day 1, then for day 2, in the same program.

```python
def reject(order_id, reason, rejected=[]):
    rejected.append((order_id, reason))
    return rejected


# day 1 has one bad row, o2 (negative price); day 2 has one bad row, o5 (missing date)
day_1_rejects = run_day(DAY_1)
day_2_rejects = run_day(DAY_2)
print(day_2_rejects)
print(day_1_rejects)
```

**Your prediction:**

**Program 2, two names.** `raw` holds the prices as they arrived; the pipeline wants to keep them as they are, for its log of rejected rows.

```python
raw = [10.0, -5.0, 7.0]
clean = raw
clean[1] = 0.0
print(raw)

a = [1]
b = a
a += [2]
a = a + [3]
print(b)

print(int("257") is int("257"), int("256") is int("256"))
```

**Your prediction:**

**Program 3, a copy.** `batch.copy()` makes a copy of a list. Rows are (order id, price).

```python
batch = [["o1", 10.0], ["o2", -5.0]]
shallow = batch.copy()
shallow[1][1] = 0.0
shallow.append(["o3", 7.0])
print(batch)

by_rule = dict.fromkeys(["negative price", "missing date"], [])
by_rule["negative price"].append("o2")
print(by_rule)
```

**Your prediction:**

**Program 4, a sort by two fields.** The nightly report wants rides by city A to Z, and inside each city the most expensive ride first.

```python
RIDES = [  # ride, city, fare
    ("r1", "Santos", 18.0),
    ("r2", "Campinas", 30.0),
    ("r3", "Santos", 42.5),
    ("r4", "Campinas", 12.0),
    ("r5", "Osasco", 30.0),
    ("r6", "Santos", 9.5),
    ("r7", "Campinas", 55.0),
    ("r8", "Osasco", 21.0),
]
rides = list(RIDES)
rides.sort(key=lambda r: r[1])  # first by city
rides.sort(key=lambda r: r[2], reverse=True)  # then by fare, highest first
print([r[0] for r in rides])
```

**Your prediction:**

(The lab scripts use dicts for the rides, `{"ride": "r1", "city": "Santos", "fare": 18.0}`; the idea is the same.)

### 2. The one picture: names are labels, objects are boxes

Everything on this page follows from one fact. In Python, an **object** is a value living in memory: a number, a text, a list. A **name** (a variable) is not a box that holds a value; it is a **label** stuck on an object. The line `raw = [10.0, -5.0, 7.0]` builds a list object and sticks the label `raw` on it. The line `clean = raw` copies nothing: it sticks a second label on the same object.

```
raw   ──┐
        ├──►  list object  [10.0, -5.0, 7.0]
clean ──┘
```

A list does the same inside: each slot holds a **reference** (the address of an object), not the object itself. A list of lists is a list of arrows to other lists.

Two kinds of objects:

- **Mutable** objects can be changed after they are made: lists, dicts, sets, and most objects of libraries (a pandas table). `clean[1] = 0.0` changes the list object, and every label on it sees the change.
- **Immutable** objects can never change: whole numbers (int), decimals (float), texts (str), tuples (a **tuple** is a sequence that cannot change, `(1, 2)`), `None`, `True`, `False`. "Changing" one always makes a new object and moves the label. After `x = 5; y = x; x += 1`, `x` is 6 and `y` is still 5: `+=` built the new number 6 and moved the label `x`; 5 itself never changed.

Two consequences that interviewers ask about:

- **A tuple can hold a list, and the list can still change.** The tuple's slot always points to the same list; the list itself grows. Our run: `t = ([1],)`, then `t[0].append(2)` gives `([1, 2],)`. Worse, `t[0] += [3]` raises `TypeError: 'tuple' object does not support item assignment` **and** changes the list: `+=` first extends the list in place, then tries to store it back into the tuple's slot, which the tuple refuses. After the error, `t` is `([1, 2, 3],)`.
- **Only immutable objects can be dict keys** (more exactly, objects with a **hash**, a number computed from the value that must never change while the object lives). `{(1, "a"): 1}` works; `{([1],): "x"}` raised `TypeError: unhashable type: 'list'`. A list could change after it was filed under its hash, and the dict would look for it in the wrong place.

**How Python passes arguments.** When you call `drop_negative(arrived)`, the function's argument `prices` becomes one more label on the caller's list. No copy is made, and the function cannot move the caller's label either. This is sometimes called **call by sharing** (or "pass by object reference"): neither "by value" (a copy) nor "by reference" in the C++ sense (the function could re-point the caller's variable). A function that changes a mutable argument changes it for the caller; a function that assigns a new object to its argument changes nothing outside.

### 3. Trap 1: a default value is made once

**What we got** for program 1:

```
day 1 rejects, right after day 1: [('o2', 'negative price')]
day 2 rejects:                    [('o2', 'negative price'), ('o5', 'missing date')]
day 1 rejects, printed again now: [('o2', 'negative price'), ('o5', 'missing date')]
reject.__defaults__: ([('o2', 'negative price'), ('o5', 'missing date')],)
day 1 list is day 2 list: True
```

**Why.** Python's reference manual: "Default parameter values are evaluated from left to right when the function definition is executed. This means that the expression is evaluated once, when the function is defined, and that the same "pre-computed" value is used for each call." The `def` line runs once, when Python reads the file. At that moment `[]` builds one empty list, and Python keeps it inside the function, in `reject.__defaults__` (the tuple in which a function keeps its default values). Every call that leaves `rejected` out gets **that same list**, and `append` changes it in place. So the list keeps growing for as long as the program runs.

```
reject.__defaults__[0] ──┐
day_1_rejects          ──┼──►  ONE list object: [('o2', 'negative price'), ('o5', 'missing date')]
day_2_rejects          ──┘
```

(`reject.__defaults__[0]` is the first slot of that tuple.) Day 1's result is not a finished list of day 1: it is a label on the shared list, so printing it after day 2 shows both rows.

**This is Olu's bug.** A backfill (running the pipeline for several past days, one after another, in one program) or a test that calls the pipeline twice is exactly "two calls in one process" (a **process** is one running program; what it defines lives until it ends). The nightly job started fresh every night, so the list was new every night and the bug stayed hidden, until the first backfill.

**The same trap with time.** `def run_started(at=datetime.now())` computes the time once, when the `def` line runs. Our run called it twice, one second apart, and got `12:23:17.771290` both times. A pipeline whose "run date" defaults to `date.today()` writes the date of the day the process started into every later run of a long-lived process, such as a scheduler that imports the code once and runs it every night (the phase 'Pipelines on a schedule').

**The fix: default `None`, and build the object inside.**

```python
def reject(order_id, reason, rejected=None):
    if rejected is None:  # the caller gave no list: make a new one, for this call only
        rejected = []
    rejected.append((order_id, reason))
    return rejected
```

`None` is immutable and there is only one of it, so sharing it does no harm. Our run of the fixed version: day 1 `[('o2', 'negative price')]`, day 2 `[('o5', 'missing date')]`, and `__defaults__` stays `(None,)`.

**A second trap inside the fix.** Do not write `rejected = rejected or []`. `or` returns its right side when the left side is "falsy" (counts as false: `None`, `0`, `""`, and also an **empty list**). A caller who passes their own empty list, to collect rejects in it, gets a new list instead, and their list stays empty. Test for `None` with `is None` (part 5 says why `is`).

**When a shared default is wanted.** Sometimes on purpose, as a cache (a store of results already computed) that lives as long as the program. Write it so that a reader sees it: `functools.lru_cache` (Python's ready-made cache for a function) or a module-level dict with a clear name. For classes (a **class** is a recipe for objects of one kind), Python's **dataclasses** (classes that write their own setup code from a list of fields) refuse the trap outright: a field `rejected: list = []` raised `ValueError: mutable default <class 'list'> for field rejected is not allowed: use default_factory`. `field(default_factory=list)` calls `list()` anew for each object. The pipeline of 'A small pipeline: read, check, write' already does it right: its `RunResult` declares `reasons: Counter = field(default_factory=Counter)`, and `run()` makes its lists `good` and `rejected` and its `Counter` (a dict made for counting, 'Drill: count things with Python') inside the function, new for every run.

**A code checker sees it.** **ruff**, the code checker of this project, flags this trap with its rule B006 ("Do not use mutable data structures for parameter defaults") and the time version with B008 (a function call in a default). The lab scripts keep both lines on purpose, with a `# noqa` comment (it tells ruff "this breaks the rule on purpose"); step 4 of the practice shows ruff finding them.

### 4. Trap 2: two names for one object

**What we got** for program 2:

```
clean: [10.0, 0.0, 7.0]
raw:   [10.0, 0.0, 7.0]
raw is clean: True
after a += [2]:    a = [1, 2]  b = [1, 2]
after a = a + [3]: a = [1, 2, 3]  b = [1, 2]
```

**Why.** `clean = raw` sticks a second label on the one list (the picture of part 2), so "fixing" a price through `clean` changes what `raw` shows. Two names for one object are called **aliases**, and the effect is **aliasing**.

`+=` and `= ... +` differ for a list:

```
b = a          a ──┐
                   ├──► [1]
               b ──┘

a += [2]       a ──┐
(in place)         ├──► [1, 2]          the same object, extended
               b ──┘

a = a + [3]    a ──► [1, 2, 3]          a new object; the label a moved
               b ──► [1, 2]             b still on the old one
```

For a list, `a += [2]` calls the list's own in-place extend ('Drill: tables in place' listed it among Python's in-place habits); `a + [3]` builds a new list. For an immutable object (a number, a text, a tuple), `+=` cannot change the object, so it builds a new one, like `+`.

**Through a function.** `drop_negative(prices)` removes the negative prices from the list it gets. Called as `drop_negative(arrived)` with `arrived = [10.0, -5.0, 7.0, -1.0]`, it returned 2, and the caller's `arrived` was now `[10.0, 7.0]`: the argument was one more label on the caller's list.

**The Orbit bug.** The pipeline reads the raw rows, "cleans" them, writes the good rows, and writes the raw rejected rows to a log so that a person can see what arrived. If the clean list is an alias of the raw one, the log shows the fixed value 0.0 where the shop sent −5.0: the evidence was changed before it was saved. The same with a shared settings dict: `job_settings = DEFAULT_SETTINGS`, then `job_settings["skip_rules"].append(...)` changes the defaults of every later job in the process.

**The habit that prevents it.** A function either changes its input in place and says so (and returns `None`, as `list.sort()` does), or it returns a new object and leaves its input alone (as `sorted()` does). Pipeline steps should do the second: a step that never changes its input can be re-run, tested and reasoned about. The phase's pipeline follows it: its `transform()` builds a new dictionary, `out = {column: row[column].strip() for column in COLUMNS}`, and never writes into the row it was given, so the raw values are still there for the rejected file, which keeps every value "exactly as it came". 'Test the pipeline' checks it, and 'Idempotency: safe to run twice' builds on it.

### 5. Identity and equality: `is` against `==`

Two different questions:

- **Equality**, `a == b`: do the two values count as equal? Two separate lists `[1, 2]` and `[1, 2]` are equal.
- **Identity**, `a is b`: are `a` and `b` labels on **the same object**? It compares `id(a)` and `id(b)`, nothing else.

**What we got** for the last line of program 2, and a few more:

```
 256: first == second True   first is second True
 257: first == second True   first is second False
  -5: first == second True   first is second True
  -6: first == second True   first is second False
texts: city == built True  city is built False
missing is None: True (there is only one None in a program)
```

`int("257")` builds a number while the program runs, as reading a file does. Two such numbers are equal (`==` is True) but separate objects (`is` is False). Then why is `int("256") is int("256")` True? **CPython** (the usual Python, the one we run) keeps one ready-made object for each small whole number and hands it out instead of building a new one. Its documentation for our version, 3.12: "The current implementation keeps an array of integer objects for all integers between -5 and 256". Our run agrees: −5 and 256 are shared, −6 and 257 are not. And the documentation of the newest Python, 3.15, says "between -5 and 1024": **the range changed between versions**. That is the whole lesson: `is` on numbers depends on a detail of one version of one Python, so code that compares numbers with `is` works in a test with small numbers and breaks later on big ones.

Texts behave the same way: `"Recife"` and a text glued together while the program runs, `"Rec" + "ife"` from a variable, were equal but not the same object. Python sometimes stores two equal texts typed in the code once (it **interns** them), and even `x = 1000` followed by `x is 1000` printed `True` in our run, with Python's own warning `SyntaxWarning: "is" with 'int' literal. Did you mean "=="?`. Results that change with how the value was made are the worst kind: they pass the test and fail on the real data.

**The rule:**

- Use `==` to compare values: numbers, texts, lists, dates, everything.
- Use `is` only to ask "is this that very object?": above all `x is None` (there is only one `None` in a program, so `is None` is exact and fast), and `True`/`False` when you mean those exact objects.
- Use `id()` or `is` when you want to know whether two names share one object: the tests of 'Drill: tables in place' and of this page's practice do that.

**NaN, a cousin of this trap.** **NaN** ("not a number") is the decimal value for a missing or impossible result; pandas uses it for missing numbers. NaN is not equal to anything, not even to itself: our run printed `nan == nan False`, so a pipeline check `if price == float("nan")` never fires. Use `math.isnan(x)` or pandas' `isna()`. And `nan in [nan]` printed True while `float("nan") in [nan]` printed False: Python's `in` asks "the same object?" **before** "an equal value?" (its reference manual: `x in y` is "equivalent to `any(x is e or x == e for e in y)`"). SQL's NULL has the same flavor: `NULL = NULL` is not true, and SQL has `IS NOT DISTINCT FROM` for "the same, NULL included" ('NULL: the value that is not there').

### 6. Trap 3: a copy that is not a copy

**What we got** for program 3 (with one more line for a deep copy, `deep = copy.deepcopy(batch)`, then `deep[0][1] = 999.0`):

```
batch:   [['o1', 10.0], ['o2', 0.0]]
shallow: [['o1', 10.0], ['o2', 0.0], ['o3', 7.0]]
deep:    [['o1', 999.0], ['o2', -5.0]]
shallow is batch: False  shallow[0] is batch[0]: True
deep[0] is batch[0]: False
dict.fromkeys(rules, []): {'negative price': ['o2'], 'missing date': ['o2']}
```

**Why.** A **shallow copy** builds a new outer container and fills it with the **same references** as the original: a new list of arrows that point to the same inner lists. `list.copy()`, `list(x)`, `x[:]`, `dict.copy()`, `dict(x)` and `copy.copy(x)` (from Python's module `copy`) are all shallow. Python's documentation: "A shallow copy constructs a new compound object and then (to the extent possible) inserts references into it to the objects found in the original."

```
batch   ──► [ slot 0, slot 1 ]                   the outer list of batch
                │       │
                ▼       ▼
          ['o1', 10.0]  ['o2', 0.0]                ONE of each row list, shared
                ▲       ▲
                │       │
shallow ──► [ slot 0, slot 1, slot 2 ]           a new outer list ...
                                │
                                ▼
                          ['o3', 7.0]              ... and the row only the copy has

deep    ──► [ slot 0, slot 1 ]                   a new outer list
                │       │
                ▼       ▼
         ['o1', 999.0]  ['o2', -5.0]               and new row lists of its own
```

So: changing a price **inside** a row of the shallow copy changes the row that `batch` points to as well (`['o2', 0.0]`); adding a row to the shallow copy changes only the copy's own outer list (`batch` has no `o3`). A **deep copy**, `copy.deepcopy(x)`, copies the outer container **and**, recursively, every changeable object inside it: the documentation says it "constructs a new compound object and then, recursively, inserts copies into it of the objects found in the original". It keeps a **memo** (a dict of the objects already copied), so an object that appears twice is copied once and the copy keeps the same shape.

**A dict of lists** behaves the same. `snapshot = rejects.copy()` was meant as "the rejects before day 2". Then day 2 appended `o5` to the existing list of `missing date` and added a new key `late`. Our run: `snapshot` showed `o5` (the list is shared) but not `late` (the outer dict is its own); `copy.deepcopy(rejects)` showed neither.

**Two ways to build many lists that are really one:**

- `[[0] * 3] * 3`: the outer `* 3` repeats the **reference** to one inner list. `grid[0][0] = 9` printed `[[9, 0, 0], [9, 0, 0], [9, 0, 0]]`. The fix, `[[0] * 3 for _ in range(3)]`, runs `[0] * 3` anew for each row and printed `[[9, 0, 0], [0, 0, 0], [0, 0, 0]]`. (`[0] * 3` itself is fine: it repeats a reference to the number 0, which nobody can change.)
- `dict.fromkeys(rules, [])`: every key gets the same list, so appending `o2` under one rule showed it under both. The fix is a **dict comprehension**, `{rule: [] for rule in rules}`, which runs `[]` once per key. ruff flags the first with its rule RUF024.

**What deepcopy shares anyway.** Immutable objects need no copy, because nobody can change them. Our run: in a deep copy of an order, the list of items was new (`is` False) but the order id text and the total were the same objects (`is` True). That is safe and saves memory.

**What a deep copy costs.** Copying everything means visiting every object. We copied 10,000 made-up orders, each a dict with an id, a price and a list of three items, both ways (practice, step 1; seven runs of the script, each giving the median of 7 timings):

| Way | Time (median) | Peak memory of new objects |
|---|---|---|
| `[copy.copy(o) for o in orders]` (new dicts, same item lists) | 2.4 ms | 1.92 MB |
| `copy.deepcopy(orders)` (new dicts and new lists) | 35.5 ms | 4.19 MB |

The deep copy took about **15 times** as long (the seven runs gave ratios from 14.0 to 15.5, median 15.1) and about twice the memory. (**tracemalloc**, Python's own tool that counts the memory its objects take, measured the peak.) So do not deep-copy everything "to be safe" in a pipeline that handles millions of rows: copy what you are going to change, or better, build new objects instead of changing old ones (part 4's habit).

**The Orbit bugs.** A step copies the incoming batch with `list(batch)` and adds flags to each order's list of flags: the raw batch saved for audits now has the flags too. A dict of rejects per rule built with `dict.fromkeys` puts every reject under every rule, so the count per rule is the total count, for every rule.

### 7. pandas 3: copy-on-write

pandas (the table library) has its own version of this trap, and **pandas 3 changed it**. Its migration guide: "Copy-on-Write is the default and only mode in pandas 3.0." **Copy-on-write** means: a table or column taken from another one shares the memory until one of them is changed; the change then copies the data first, so the other one never sees it. In the guide's words, "any DataFrame or Series derived from another in any way always behaves as a copy." Our run on pandas 3.1.2, a table of three orders with the prices 10.0, −5.0, 7.0:

| What the code did | The original table's prices afterwards | Why |
|---|---|---|
| a) `alias = df`, then `alias.loc[1, "price"] = 0.0` | `[10.0, 0.0, 7.0]`: changed | an alias is one object with two labels; copy-on-write does not help here |
| b) `prices = df["price"]`, then `prices.iloc[1] = 0.0` | `[10.0, -5.0, 7.0]` (the column alone changed) | the column taken out behaves as a copy |
| c) `df["price"][1] = 0.0` | `[10.0, -5.0, 7.0]`, with the warning `ChainedAssignmentError` | **chained assignment** (setting a value through two steps of indexing) "will never work": the first step makes a new object, the second changes only that. Write `df.loc[1, "price"] = 0.0` |
| d) `good = df[df["price"] > 0]`, then `good["price"] = good["price"] * 2` | `[10.0, -5.0, 7.0]`, no warning | the filtered table behaves as a copy; older pandas warned here ("SettingWithCopyWarning") |
| e) `copied = tagged.copy()` on a table whose cells hold Python lists, then `copied.loc[0, "tags"].append("late")` | original tags `[['gift', 'late'], ['fragile']]`: changed | `.copy()` copies the table's data, and for a cell that data is a reference to a Python list |
| f) `copy.deepcopy(tagged)`, the same change | changed as well | pandas answers `deepcopy` with its own `.copy(deep=True)` |
| g) `tagged.assign(tags=tagged["tags"].map(list))`, the same change | not changed | `list(x)` built a new list for every cell |

pandas' documentation of `.copy()` says it plainly: "When `deep=True`, data is copied but actual Python objects will not be copied recursively, only the reference to the object." So copy-on-write removed most of the old "did I change the original?" surprises (b, c, d), kept the plain alias (a), and does nothing for Python lists or dicts stored inside cells (e, f). A pipeline that reads nested data (JSON, a text format for nested data, with a list of items per order, as in 'Get data from an API') and keeps it as lists in cells has the shallow-copy trap of part 6 inside pandas.

### 8. Trap 4: a sort by two fields

**What we got** for program 4:

```
result:
   r7  Campinas   55.0
   r3  Santos     42.5
   r2  Campinas   30.0
   r5  Osasco     30.0
   r8  Osasco     21.0
   r1  Santos     18.0
   r4  Campinas   12.0
   r6  Santos      9.5
```

The rides are sorted by fare only. **Why:** each sort puts the whole list in its own order; a second sort does not "keep" the first one. The **last** sort decides. The first sort survives only where the second one cannot decide: r2 (Campinas) and r5 (Osasco) both cost 30.0, and they stayed in city order. That leftover is no accident: it is stability.

**A stable sort** keeps items with equal keys in the order they had before. Python's documentation: "Sorts are guaranteed to be stable", for `list.sort()` and `sorted()` alike. Sorted by city only, our rides came out as r2, r4, r7 (Campinas), r5, r8 (Osasco), r1, r3, r6 (Santos): inside each city, the same order as in the input list. A **sort key** is what the sort compares; the field that decides first is the **primary key** of the sort (here the city), the one that decides only between equals the **secondary key** (the fare).

**Fix 1: one sort with a tuple key.** `sorted(rides, key=lambda r: (r["city"], -r["fare"]))`. Tuples are compared item by item: the city first; only for the same city, minus the fare. Sorting puts small values first, and minus the fare makes the highest fare the smallest value ('Drill: count things with Python' used the same idea with minus the count). Result: r7, r2, r4 (Campinas), r5, r8 (Osasco), r3, r1, r6 (Santos). This is the usual answer.

**Fix 2: several sorts, least important first.** Sort by the secondary key first, then by the primary key: `rides = sorted(rides, key=fare, reverse=True)`, then `rides.sort(key=city)`. The second sort puts the cities in order, and stability keeps the fare order inside each city. Same result. The rule to remember: **sort in the reverse order of importance**, the most important key **last**. Program 4 did it the wrong way round.

**When fix 2 is the natural way: a descending text.** "Cities Z to A, and inside a city the cheapest first" needs the city descending, and a text cannot take a minus sign: our run of the key `(-city, fare)` raised `TypeError: bad operand type for unary -: 'str'`. Two sorts work: first by fare (ascending), then by city with `reverse=True` (which sorts descending). The documentation promises that "the reverse parameter still maintains sort stability". Our result: r6, r1, r3 (Santos, 9.5, 18.0, 42.5), r8, r5 (Osasco), r4, r2, r7 (Campinas). (When the other field is a number, one sort also works: `key=(city, -fare), reverse=True` reverses both, giving city Z to A and fare low to high.)

**Two more traps of real data.**

- **Numbers that arrived as text** sort letter by letter. A CSV file (a text file of rows with commas between the values) read without types gives prices as texts: `sorted(["9.5", "18.0", "100.0", "42.5"])` gave `['100.0', '18.0', '42.5', '9.5']`, because "1" comes before "4" and "9". `key=float` gave `['9.5', '18.0', '42.5', '100.0']`. Convert types when you read, and check them ('Test the pipeline').
- **A missing value** cannot be compared: `sorted([18.0, None, 9.5])` raised `TypeError: '<' not supported between instances of 'NoneType' and 'float'`. Decide where missing values go and say it in the key: `key=lambda f: (f is None, f if f is not None else 0.0)` puts them last (False sorts before True), and gave `[9.5, 18.0, None]`. pandas has `na_position="last"` for the same choice.

**pandas.** `table.sort_values(["city", "fare"], ascending=[True, False])` takes one direction per column and gave r7, r2, r4, r5, r8, r3, r1, r6, the same as fix 1. But its sort on **one** column uses `kind="quicksort"` by default, and its documentation says "`mergesort` and `stable` are the only stable algorithms". Our run, rides in pickup zones 1, 2, 3, 1, 2, 3, 1, 2: `sort_values("zone")` gave r1, r4, r7, r2, **r8, r5**, r3, r6 (r8 jumped ahead of r5, both in zone 2), while `kind="stable"` kept r5 before r8. If the order of ties matters, or you sort a table in several passes, ask for `kind="stable"`.

**The Orbit bug.** The nightly report "rides per city, most expensive first" was built with two sorts in the wrong order and came out sorted by fare, with the cities mixed. A count of rides per city would still be right, so nobody noticed until someone read the list.

### 9. Keeping the traps out of the pipeline

| Trap | Who catches it |
|---|---|
| A mutable default, a call in a default, `dict.fromkeys(keys, [])` | ruff: B006, B008, RUF024 |
| An alias or a shallow copy that changes an input | only a test: call the step, then check that its input is unchanged (compare with a `copy.deepcopy` taken before, and check ids) |
| A default that collects across calls | a test that calls the function **twice** and checks the second result |
| `is` used for numbers or texts | Python warns for a typed number (`SyntaxWarning`); a value read from a file needs a test with big numbers |
| A sort by two fields in the wrong order | a test with ties on the first field and a hand-written expected order |

And three habits: functions that return new objects instead of changing their inputs; defaults that are `None` or immutable; sorts with one tuple key, or several sorts written least important first with a comment that says so. The practice's tests do exactly what the table says.

### Key terms

| Term | Meaning |
|---|---|
| **Object** | A value living in memory: a number, a text, a list, a table |
| **Name (variable)** | A label stuck on an object; `a = b` sticks a second label on the same object and copies nothing |
| **Reference** | What a name or a slot of a list holds: the address of an object, not the object |
| **Mutable object** | An object that can be changed after it is made: list, dict, set, a pandas table |
| **Immutable object** | An object that can never change: int, float, str, tuple, None; "changing" one makes a new object |
| **Alias** | A second name for the same object; changing the object through one name shows through the other |
| **Default argument** | The value an argument gets when the caller leaves it out; Python computes it once, when the `def` line runs |
| **Call by sharing** | How Python passes arguments: the function's argument is one more label on the caller's object, not a copy |
| **Identity** | Which object a name points to; `a is b` asks "the same object?", `id(a)` names the object |
| **Equality** | Whether two values count as equal; `a == b` |
| **Shallow copy** | A new outer container holding the same references as the original: `list.copy()`, `dict.copy()`, `copy.copy()` |
| **Deep copy** | A new container and new copies of every changeable object inside it, all the way down: `copy.deepcopy()` |
| **Copy-on-write** | pandas 3's rule: a table or column taken from another shares memory until one is changed, then copies, so it behaves as a copy |
| **Chained assignment** | Setting a value through two steps of indexing, `df["price"][1] = 0.0`; never works in pandas 3 |
| **Sort key** | What a sort compares, given as a function: `key=lambda r: r["fare"]` |
| **Tuple key** | A sort key of several values, compared item by item, so later items decide only between equal earlier ones |
| **Stable sort** | A sort that keeps items with equal keys in the order they had before; Python's sorts are always stable |
| **NaN** | "Not a number", the decimal value for a missing or impossible result; not equal to anything, even itself |

### Common mistakes

- `def f(rows, rejected=[])`, or `run_date=date.today()` as a default. Use `None` and build the value inside the function.
- `rejected = rejected or []`: replaces an empty list the caller gave on purpose. Test `is None`.
- Believing `b = a` copies `a`. It sticks a second label on the same object.
- A pipeline step that changes the rows it was given (`rows.remove(...)`, `row["price"] = 0`). Return new rows, leave the input alone.
- `list(batch)` or `batch.copy()` on a list of dicts or lists, then changing an inner object: the original changes too.
- `[[0] * n] * m` for a grid, `dict.fromkeys(keys, [])` for buckets: one inner list behind every row or key.
- `copy.deepcopy` on millions of rows "to be safe": 15 times the time of a shallow copy in our run.
- `if count is 1000`, `if status is "late"`: compares objects, not values. It may pass a test with small numbers and fail on real data. Use `==`; keep `is` for `None`.
- `if price == float("nan")`: never true. Use `math.isnan()` or pandas' `isna()`.
- In pandas 3, `df["price"][mask] = 0` (chained assignment): changes nothing. Use `df.loc[mask, "price"] = 0`.
- Trusting `df.copy()` or `copy.deepcopy(df)` to copy Python lists stored in cells.
- `rows.sort(key=primary)` then `rows.sort(key=secondary)`: the last sort wins. One tuple key, or sort least important first.
- Sorting numbers that are still texts (`"100" < "9"`), or a column with `None` in it.
- Relying on the order of ties in pandas' `sort_values` on one column: its default sort is not stable.

### Read more

- Python documentation, [*Function definitions*](https://docs.python.org/3/reference/compound_stmts.html#function-definitions): "the expression is evaluated once, when the function is defined", with the `None` fix.
- Python documentation, [*Programming FAQ*](https://docs.python.org/3/faq/programming.html#why-are-default-values-shared-between-objects): "Why are default values shared between objects?", and "When can I rely on identity tests with the is operator?".
- Python documentation, [*copy: shallow and deep copy operations*](https://docs.python.org/3/library/copy.html): the two definitions quoted in part 6, and the memo.
- Python documentation, [*Sorting techniques*](https://docs.python.org/3/howto/sorting.html): key functions, stability, and sorting by several keys with several passes.
- Python documentation, [*Comparisons*](https://docs.python.org/3/reference/expressions.html#comparisons): `is`, `==`, and the rule of `in`.
- pandas documentation, [*Migration guide for the new string data type and Copy-on-Write*](https://pandas.pydata.org/docs/user_guide/migration.html): copy-on-write in pandas 3 and why chained assignment never works.
- Ned Batchelder, [*Facts and myths about Python names and values*](https://nedbatchelder.com/text/names.html): the picture of labels and objects, drawn slowly.
- ruff, [*mutable-argument-default (B006)*](https://docs.astral.sh/ruff/rules/mutable-argument-default/): the rule that catches trap 1.

## Practice

Everything runs in one **terminal** (the text window where you type commands), in the project folder: `cd ~/orbit`. No database, no graphics card and no network are needed, and nothing is written outside the files you edit.

This is a **Scratch** iteration that opens something up instead of building it, so it adds nothing to `src/scratch/` (the project's library of ideas built by hand). The four programs of the theory are in [`labs/090-python-traps-that-interviewers-love/`](../../labs/090-python-traps-that-interviewers-love/), each with comments that explain every line; your task, five small functions with the traps in them, is in [`gym/090-python-traps-that-interviewers-love/`](../../gym/090-python-traps-that-interviewers-love/) (the folder of tasks to solve, explained in [`gym/README.md`](../../gym/README.md)). The solution is in [Answers: practice](#answers-practice); try for the full time before you look.

### 1. Run the four programs and check your predictions (3 min)

```bash
uv run python labs/090-python-traps-that-interviewers-love/trap1_default_list.py
uv run python labs/090-python-traps-that-interviewers-love/trap2_two_names.py
uv run python labs/090-python-traps-that-interviewers-love/trap3_copy.py
uv run python labs/090-python-traps-that-interviewers-love/trap4_sort_two_fields.py
```

Each script prints its parts with a title (`=== Part 1: ... ===`). Put your four predictions of theory part 1 next to what they printed, and count how many lines you got right. For every miss, find the picture of the theory that explains it and say it out loud in one sentence ("`clean = raw` is a second label on the same list, so..."). Everything but two kinds of numbers must be the same as on this page: the clock times of trap 1, part 3 (only their equality matters), and the times of trap 3, part 6, which move a little on a shared server. Our full output is in [`results.md`](../../labs/090-python-traps-that-interviewers-love/results.md).

### 2. Fill the five gaps (5 min)

Open [`gym/090-python-traps-that-interviewers-love/task.py`](../../gym/090-python-traps-that-interviewers-love/task.py). Its top explains every word. Each function holds a trap, or a sort key to write, and a comment marked `# YOUR CODE` says what to do:

1. **`reject()`**: the signature already has `rejected=None`. Make a new list when it is `None`, with `is None` (not `or []`), append the pair, return the list (theory part 3).
2. **`empty_buckets()`**: one new empty list per rule, with a dict comprehension (`{key: value for key in keys}`, which runs `value` anew for each key) instead of `dict.fromkeys` (part 6).
3. **`flag_bad_prices()`**: replace `result = batch` (an alias: a second name for the same list, part 4) with a copy that shares no inner list with the batch, a deep copy (part 6).
4. **`sort_rides()`**: city A to Z, the highest fare first, with one tuple key (a key of several values, compared item by item; part 8).
5. **`sort_sellers()`**: state Z to A, the smallest revenue first, with two stable sorts (a stable sort keeps equal items in their earlier order), the least important field first (part 8).

Then run the tests (**pytest** is the tool that runs tests and reports which ones fail):

```bash
uv run pytest gym/090-python-traps-that-interviewers-love
```

Before you write anything, all 9 tests fail. They call `reject()` twice and check that the second result holds only its own pair; give it an empty list of their own and check that this very list is filled; append to one bucket and check that the others stay empty; run `flag_bad_prices()` twice on the same batch and compare the batch with a deep copy taken before (and the ids of its dicts and lists); and compare both sorts with a slow, clearly right version (a comparison written out rule by rule) on hand-made rows with ties and on 300 random lists, also checking that the input list was not sorted in place. When you see `9 passed`, compare your lines with [Answers: practice](#answers-practice).

### 3. Your functions on a tiny night of the pipeline (1 min)

```bash
uv run python gym/090-python-traps-that-interviewers-love/task.py
```

What we got with the solution:

```
first night:  [('o2', 'negative price')]
second night: [('o5', 'missing date')] (must not hold o2)
a list I gave: [('o7', 'late')]
buckets: {'negative price': ['o2'], 'missing date': []} (missing date must stay empty)
flagged: [[], ['late', 'negative price']]
raw batch after: [[], ['late']] unchanged: True
rides: ['r4', 'r2', 'r3', 'r1'] (must be r4 r2 r3 r1)
sellers: ['s4', 's2', 's3', 's1'] (must be s4 s2 s3 s1)
```

Before you fill the gaps, the same command shows each trap at work: the raw batch gets the flag `negative price` too, and `unchanged` prints `False`.

### 4. Let the code checker find the traps it can see (1 min)

```bash
uv run ruff check --ignore-noqa --output-format concise labs/090-python-traps-that-interviewers-love
```

**ruff** is the project's code checker (`uv run ruff check .` is part of the checks of every change). The lab scripts keep their traps on purpose, each line marked with a `# noqa` comment that tells ruff so; `--ignore-noqa` makes ruff report them anyway, and `--output-format concise` prints one line per finding. What it printed (the folder name and the line numbers left out here):

```
trap1_default_list.py: B006 Do not use mutable data structures for parameter defaults
trap1_default_list.py: B008 Do not perform function call `datetime.now` in parameter defaults; ...
trap2_two_names.py: PLR0124 Name compared with itself, consider replacing `nan == nan`
trap2_two_names.py: PLW0177 Comparing against a NaN value; use `math.isnan` instead
trap3_copy.py: RUF024 Do not pass mutable objects as values to `dict.fromkeys`
Found 5 errors.
```

Notice what it does **not** report: `clean = raw`, the shallow `batch.copy()`, `[[0] * 3] * 3` and the sort in the wrong order. Those look like ordinary code to a checker; only the tests of step 2 catch them.

### What you built

- Five functions with the traps fixed, written by you, and tests that catch each trap (calling twice, checking the input after, comparing with a slow reference): [`gym/090-python-traps-that-interviewers-love/`](../../gym/090-python-traps-that-interviewers-love/)
- Four commented programs that show the traps, with their outputs and the cost of a deep copy: [`labs/090-python-traps-that-interviewers-love/`](../../labs/090-python-traps-that-interviewers-love/), results in [`results.md`](../../labs/090-python-traps-that-interviewers-love/results.md)
- An answer for Olu: `reject()` collected the rejects in a list given as its default value. Python builds that list once, when the function is defined, and every call without a list adds to it, so the second day of the backfill saw the first day's rejects. The fix is a default of `None` and a new list per call, a test that calls the step twice, and ruff's rule B006, which flags the pattern. The three other traps (aliases, shallow copies, sorts by two fields in the wrong order) are not visible to ruff; the tests of the phase must check that every step leaves its input unchanged and sorts ties as written.

## Quiz after

Ten questions about what you did and saw. A few words used in them: a **default value** is the value an argument gets when the caller leaves it out; a **name** is a label stuck on an object; **mutable** objects (lists, dicts) can be changed, **immutable** ones (numbers, texts, tuples) cannot; a **shallow copy** is a new outer container holding the same inner objects; a **stable sort** keeps items with equal keys in their earlier order. Answer all 10, then check them in [Answers: quiz after](#answers-quiz-after).

**1.** `reject(order_id, reason, rejected=[])` appends to `rejected` and returns it. `run_day()` calls it without a list. Day 1 has one bad row, o2; day 2 has one bad row, o5. Both days run in the same program. What does day 2 return?

- A. `[('o5', 'missing date')]`
- B. `[]`
- C. `[('o2', 'negative price')]`
- D. `[('o2', 'negative price'), ('o5', 'missing date')]`

**Your answer:**

**2.** When does Python compute the default value `[]` of `def reject(order_id, reason, rejected=[])`?

- A. At every call that leaves `rejected` out
- B. Once, when the `def` line runs, and the same object is used for every call
- C. At the first call only, and again after an error
- D. Never: `[]` means "no default"

**Your answer:**

**3.** Inside `reject(order_id, reason, rejected=None)`, a colleague writes `rejected = rejected or []`. What goes wrong?

- A. A caller who passes their own empty list gets a new list instead, because an empty list counts as false for `or`; their list stays empty. `if rejected is None:` keeps it
- B. Nothing: `or []` and `is None` are the same
- C. `or` raises an error when `rejected` is None
- D. The new list is shared between calls, as with `rejected=[]`

**Your answer:**

**4.** After `raw = [10.0, -5.0, 7.0]`, `clean = raw` and `clean[1] = 0.0`, what does `print(raw)` show?

- A. `[10.0, -5.0, 7.0]`: `clean` is a copy
- B. An error: two names cannot share a list
- C. `[10.0, 0.0, 7.0]`: `raw` and `clean` are two labels on one list
- D. `None`

**Your answer:**

**5.** `a = [1]`, `b = a`, `a += [2]`, `a = a + [3]`. What is `b` now?

- A. `[1]`
- B. `[1, 2, 3]`
- C. `[1, 2]`
- D. `[1, 3]`

**Your answer:**

**6.** On our Python 3.12, `int("257") is int("257")` printed False, while `int("257") == int("257")` and `int("256") is int("256")` printed True. Why?

- A. `is` asks "the same object?"; CPython keeps one ready-made object only for the whole numbers −5 to 256 (in 3.12; Python 3.15 says up to 1024), so each 257 is a new object. Compare numbers with `==`
- B. 257 is too large for Python to compare
- C. `is` compares the values, but rounds numbers above 256
- D. `int()` gives a text, not a number, above 256

**Your answer:**

**7.** `batch = [["o1", 10.0], ["o2", -5.0]]`, `shallow = batch.copy()`, then `shallow[1][1] = 0.0` and `shallow.append(["o3", 7.0])`. What is `batch` now?

- A. `[['o1', 10.0], ['o2', 0.0]]`: the inner rows are shared, the outer list is not
- B. `[['o1', 10.0], ['o2', -5.0]]`: `copy()` copied everything
- C. `[['o1', 10.0], ['o2', 0.0], ['o3', 7.0]]`: the copy is an alias
- D. `[['o1', 10.0], ['o2', -5.0], ['o3', 7.0]]`

**Your answer:**

**8.** `by_rule = dict.fromkeys(["negative price", "missing date"], [])`, then `by_rule["negative price"].append("o2")`. What is `by_rule`?

- A. `{'negative price': ['o2'], 'missing date': []}`
- B. `{'negative price': ['o2'], 'missing date': ['o2']}`: every key got the same list; build `{rule: [] for rule in rules}` instead
- C. An error: `fromkeys` does not accept lists
- D. `{'negative price': 'o2', 'missing date': None}`

**Your answer:**

**9.** The rides were sorted with `rides.sort(key=city)` and then `rides.sort(key=fare, reverse=True)`, to get "city A to Z, the highest fare first in each city". What came out?

- A. The right order: the first sort decides
- B. The rides sorted by fare only; the city decided only between rides with the same fare (r2 Campinas before r5 Osasco, both 30.0)
- C. An error: a list cannot be sorted twice
- D. A random order, because the second sort is not stable

**Your answer:**

**10.** Sellers must be sorted by state Z to A, and inside a state by revenue, smallest first. The key `(-state, revenue)` raised a TypeError. Which code works?

- A. `sorted(sellers, key=lambda s: s["state"], reverse=True)` alone
- B. `sorted(sellers, key=lambda s: (s["state"], s["revenue"]))`
- C. Sort by state with `reverse=True`, then sort that result by revenue
- D. Sort by revenue first, then sort that result by state with `reverse=True`; the second sort is stable, so the revenue order stays inside each state

**Your answer:**

**Done?** Check yourself in [Answers: quiz after](#answers-quiz-after).

## Interview questions

After this iteration you can answer these. Pick two, say your answer out loud in under 2 minutes, then compare with the [model answers](#answers-interview-questions) at the end of this page.

A few words appear in almost every question:

- **Mutable / immutable:** an object that can be changed after it is made (list, dict, set) / one that cannot (int, float, str, tuple, None).
- **Reference:** what a Python name or a list slot holds: the address of an object, not the object.
- **Default argument:** the value an argument gets when the caller leaves it out.
- **Shallow / deep copy:** a new outer container with the same inner objects / with new copies of every inner object.

### Python

**1. What is wrong with using a list as a default argument?**

*Think of when the `def` line runs, of where Python keeps the list, of a function called twice, and of the fix with None (and the trap inside the fix).*

**2. What is the difference between `is` and `==`? When should you use `is`?**

*Think of identity and equality, of the small whole numbers that Python keeps ready, of None, and of NaN.*

**3. What is the difference between a shallow copy and a deep copy? When do you use each?**

*Think of a list of lists, of `[[0] * 3] * 3`, of what a deep copy costs, and of what pandas 3's copy-on-write and `.copy()` do and do not copy.*

**4. Sort a list of records by two fields, one ascending and one descending. What if the descending field is text?**

*Think of a tuple key, of minus a number, of stability, and of sorting several times in the reverse order of importance.*

**5. Does Python pass arguments by value or by reference?**

*Think of labels on objects: what a function can change about the caller's object, and what it cannot change about the caller's name.*

**6. Why can a tuple be a dictionary key, and a list cannot?**

*Think of the hash, of what would happen if a key changed after it was stored, and of a tuple that holds a list.*

### From the question banks

The folder [questions/](../../questions/) holds three lists of interview questions, with an estimate of how often each one is asked: **AI** (AI engineering), **DE** (data engineering) and **ML** (machine learning engineering). These are the ones this page answers:

| Bank | Question (in our words) | Where the answer is |
|---|---|---|
| DE 159 | How do you sort records by several keys, some ascending and some descending? | Theory part 8 (tuple key, several stable sorts, a descending text, pandas `ascending=[...]` and `kind="stable"`); interview question 4; practice gaps 4 and 5 |
| DE 162 | What is the trap of a mutable default argument, and what is a deep copy? | Theory parts 3 and 6; interview questions 1 and 3; practice gaps 1 and 3 |
| ML 461 | Explain mutable default arguments, references and copying in Python | Theory parts 2 to 7; interview questions 1, 3 and 5 |

## Finish

1. Add a row for this iteration to the [progress table](../README.md#progress), with your two quiz scores and the date, for example:

```
| 090 | [Python traps that interviewers love](phase-08-python-pipelines/090-python-traps-that-interviewers-love.md) | Scratch | 7/10 | 9/10 | 2027-03-20 |
```

2. Add what you measured to the [scoreboard](../../docs/scoreboard.md), with your own numbers from step 1 of the practice (trap 3, part 6; put the next free number in the first column):

```
| N | 090 · Python traps that interviewers love | Copy 10,000 made-up orders (dict with a list of 3 items each): copy.deepcopy of the batch, median of 7 runs | 35.5 ms, peak 4.19 MB | copy.copy of each order: 2.4 ms, peak 1.92 MB; deepcopy about 15 times slower | `uv run python labs/090-python-traps-that-interviewers-love/trap3_copy.py` |
```

3. Update the counts in the README (how many iterations you have finished, how ready you are for each interview, how far the next milestone is):

```bash
uv run python scripts/build_roadmap.py
```

4. Save a snapshot of your work in git (the project's history) and upload it. Your filled-in `task.py` goes in too: it is your solution.

```bash
git status
git add -A
git commit -m "Iteration 090: Python traps that interviewers love"
git push
```

## Answers

Open each part only after you have answered its questions.

### Answers: quiz before

**1. C.** Taught in 'Drill: tables in place', theory part 2. `grid[r] = grid[r][::-1]` keeps the outer list (so `id(grid)` stays) but puts a brand-new reversed list into every slot: n new rows, O(n²) extra memory in all. The tests of that drill compare the ids of the grid **and** of every row. This page uses the same check: the same id means the same object.
*Why not the others:* A: the outer id alone does not see new rows. B: `id()` of a living object never changes. D: a slice always builds a new list.

**2. D.** Taught in 'Drill: tables in place', theory part 2 (the table of Python's in-place habits). For a list, `+=` extends the same object; `nums + [7]` builds a new list, and `=` then moves the label `nums` to it. Another name on the old list would see the first change and not the second; this page's trap 2 is built on exactly that.
*Why not the others:* A and B: the two lines differ. C: the other way round.

**3. A.** Taught in 'Search by meaning in NumPy', theory part 4. Slicing with `:` gives a **view**, a second name for the same block of memory, so writing into `first_two` writes into `m`. Fancy indexing with a list of positions gives a copy. It is the NumPy version of this page's aliases.
*Why not the others:* B: basic slicing does not copy in NumPy. C: views can be written to; that is the trap. D: NumPy fills nothing with zeros.

**4. B.** Taught in 'How fast is your code?', theory part on memory. A list slot holds a reference, 8 bytes on our server, pointing to the id object that already exists; sorting moves references, never the texts. This page builds on it: names and list slots are arrows to objects.
*Why not the others:* A: nothing is compressed. C: the whole id is compared. D: tracemalloc counts every Python object, lists included.

**5. A.** Taught in 'Drill: count things with Python'. `most_common` uses `heapq.nlargest` with the count as key and orders equal counts by first appearance, so the order of ties is not your rule. Say the rule and sort by (minus the count, the address): the same tuple key with a minus that this page uses for "fare highest first".
*Why not the others:* B: no alphabetical order unless you ask for it. C: the order is fixed by the input, not random. D: ties are allowed.

**6. D.** Taught in 'Drill: two numbers that add up'. The list being sorted is the positions; `key=numbers.__getitem__` says "compare position p by `numbers[p]`". The result is the positions in the order of their numbers, so you can sort and still report the original positions. A key decides what is compared; the items stay what they are.
*Why not the others:* A: the items are positions, not numbers. B: they are sorted by their numbers. C: nothing is paired.

**7. B.** Taught in 'A small pipeline: read, check, write', theory part 7. A rejected row keeps its values exactly as they came, plus `source_file`, `line` and `reasons`: the evidence for a person who wants to know what arrived. That is why `transform()` builds a **new** dictionary (`out = {column: row[column].strip() ...}`) instead of changing the row it gets, and why this page's trap 2 matters: a "cleaned" alias of the raw row would change the evidence.
*Why not the others:* A: cleaning would hide what arrived. C: nothing is replaced. D: the rejected rows go to their own file, the dead-letter queue of the pipeline.

**8. A.** Taught in 'A small pipeline: read, check, write', theory part 4. Every rule that fails adds its reason, so this row gets both `negative:price` and `missing:order_purchase_timestamp`, joined with `;` in the rejected file. `validate_row()` builds a new list of reasons at every call, never one kept from call to call: exactly what this page's trap 1 is about.
*Why not the others:* B: it does not stop at the first rule; one look at all reasons saves a second round of fixes. C: problems never cancel. D: no row rule raises; a broken row is an expected event, and only whole-file problems stop the run.

**9. C.** Taught in 'NULL: the value that is not there'. `NULL = NULL` is unknown (two blank boxes are not known to hold the same thing), and a filter keeps only "true". `IS DISTINCT FROM` treats NULL as an ordinary value. Python's NaN behaves alike: `nan == nan` is False, which this page shows.
*Why not the others:* A: `=` gives unknown, not true. B: `<>` gives unknown as well. D: comparing with NULL is allowed; it gives NULL.

**10. B.** Taught in 'Duplicates and upserts', theory part on time ties. If two rows tie on every sort column, either can come first, and the kept row can change from run to run. A unique last column (a version number, then an id) fixes the order. This page's sorts need the same care: Python keeps ties in input order (stable), pandas' default one-column sort does not.
*Why not the others:* A: a date can tie. C: the direction does not break ties. D: the database promises no order for ties.

### Answers: quiz after

**1. D.** The default list is built once, when the `def` line runs, and kept in `reject.__defaults__`. Day 1 appended o2 to it; day 2 appended o5 to the **same** list, so day 2 returned both. Even day 1's result, printed again, showed both: it is a label on the same list.
*Why not the others:* A: that is the fixed version's answer. B: day 2 had a bad row. C: day 2 added o5.

**2. B.** Python's reference manual: default values are evaluated "once, when the function is defined, and ... the same "pre-computed" value is used for each call". That is why a mutable default collects across calls, and why `datetime.now()` as a default froze the time in our run.
*Why not the others:* A: that is what people expect, and the trap. C: there is no first-call rule. D: `[]` is a real default, an empty list.

**3. A.** `or` returns its right side when the left side counts as false, and an empty list counts as false. A caller who passes `mine = []` to collect rejects would get a new list back, and `mine` would stay empty. `if rejected is None: rejected = []` replaces only a missing list. The practice's test catches `or []`.
*Why not the others:* B: they differ exactly for an empty list. C: `None or []` gives `[]` without an error. D: `or []` builds a new list at each call; it is not shared.

**4. C.** `clean = raw` sticks a second label on the same list, so a change through `clean` is a change of the one list. `raw is clean` printed True. A real copy would be `raw.copy()` (enough here: the prices are immutable numbers).
*Why not the others:* A: no copy was made. B: any number of names can share an object. D: nothing returned None.

**5. C.** `a += [2]` extended the list that both `a` and `b` label, so `b` became `[1, 2]`. `a = a + [3]` built a new list and moved only the label `a`, so `b` stayed `[1, 2]`. Our run printed exactly that.
*Why not the others:* A: misses the in-place `+=`. B: `b` never saw the new list. D: mixes the two steps.

**6. A.** `is` compares identity. CPython keeps one shared object for each whole number from −5 to 256 (its 3.12 documentation; the 3.15 documentation says up to 1024), so two 256s are one object and two 257s built at run time are two. The range depends on the version, which is why `is` must never compare numbers.
*Why not the others:* B: Python compares numbers of any size. C: `is` never compares values. D: `int()` returns a number.

**7. A.** `batch.copy()` is shallow: a new outer list holding the same two row lists. Changing a price inside a row changed the row both lists point to; appending changed only the copy's outer list. Our run printed `[['o1', 10.0], ['o2', 0.0]]`. `copy.deepcopy(batch)` would have left `batch` untouched.
*Why not the others:* B: that would need a deep copy. C: the outer list is new, so the append does not show. D: the price change does show.

**8. B.** `dict.fromkeys(keys, value)` puts the same value object behind every key, here one list. Our run printed `{'negative price': ['o2'], 'missing date': ['o2']}`. A dict comprehension runs `[]` once per key; ruff's rule RUF024 flags the trap.
*Why not the others:* A: that is the comprehension's result. C: any object is accepted as the value. D: `append` added to a list; no value became a text.

**9. B.** The last sort decides the order. Stability kept the earlier city order only among rides with equal fares: r2 (Campinas) before r5 (Osasco), both 30.0. Fix: one tuple key `(city, -fare)`, or sort by fare first and by city last.
*Why not the others:* A: the second sort replaced the first. C: a list can be sorted any number of times. D: Python's sorts are always stable.

**10. D.** Sort by the less important field first (revenue, ascending), then by the more important one (state, `reverse=True`). The second sort keeps equal states in the revenue order, because Python's sort is stable, also with `reverse=True`. The same pattern on the rides of the lab (city Z to A, fare low to high) gave r6, r1, r3 (Santos 9.5, 18.0, 42.5) first.
*Why not the others:* A: leaves the revenue order inside each state to chance (the input order). B: sorts states A to Z. C: the wrong order of the two sorts: revenue would decide, and states would be mixed.

### Answers: interview questions

#### 1. What is wrong with using a list as a default argument?

- **The rule:** default values are evaluated once, when the `def` statement runs (at import time for a module), and stored on the function object (`f.__defaults__`). Every call that omits the argument receives the same object. With an immutable default (None, 0, a string, a tuple) this is harmless; with a mutable one (list, dict, set, a custom object) any in-place change (`append`, `update`, `[k] = v`) persists into later calls.
- **Symptom:** state leaks across calls. In our lab, a reject collector called for two days in one process returned `[o2, o5]` for day 2, and day 1's result, being the same list, changed after the fact. In production this shows up in backfills, in tests that call a function twice, in long-running workers and schedulers, never in a fresh nightly process, which is why it survives code review. The same mechanism freezes `def f(run_date=date.today())` or `datetime.now()` at import time.
- **Fix:** `def reject(order_id, reason, rejected=None): if rejected is None: rejected = []`. Not `rejected = rejected or []`, which replaces a caller's empty list. For dataclasses, `field(default_factory=list)` (a plain `= []` raises `ValueError`). For Pydantic models and similar libraries, check their documentation, or use a factory too.
- **Intentional use:** a cache that should live for the process; prefer `functools.lru_cache` or an explicit module-level dict so it is visible.
- **Catching it:** ruff's B006 (mutable default) and B008 (call in default); a unit test that calls the function twice and checks the second result.

#### 2. What is the difference between `is` and `==`? When should you use `is`?

- `==` tests equality, through the type's `__eq__`: `[1, 2] == [1, 2]` is True. `is` tests identity, whether both names refer to the same object (same `id()`); it cannot be overridden.
- Use `is` for singletons: `x is None`, `x is not None`, sentinel objects you created (`MISSING = object()`), and identity checks in tests (did the function return the same list, did it copy).
- Never for numbers, strings or other values. CPython caches small ints (−5 to 256 in 3.12; the 3.15 documentation says up to 1024) and interns some strings, and the compiler may merge equal constants in one code object, so `is` can appear to work in a test and fail on data read at run time: on our 3.12, `int("256") is int("256")` was True and `int("257") is int("257")` False. Python emits `SyntaxWarning: "is" with 'int' literal` for the literal form.
- NaN: `nan == nan` is False by IEEE 754 (the standard for decimal numbers on computers); use `math.isnan` / `pd.isna`. Containers check identity first (`x in y` is `any(x is e or x == e for e in y)`), so the same NaN object is found in a list while an equal-looking new NaN is not.

#### 3. What is the difference between a shallow copy and a deep copy? When do you use each?

- **Shallow** (`copy.copy`, `list.copy()`, `list(x)`, `x[:]`, `dict.copy()`, `{**d}`): a new container whose slots reference the same elements. Changes to the container (append, new key) are independent; changes inside a shared mutable element show in both. **Deep** (`copy.deepcopy`): recursively copies mutable elements, with a memo so shared or cyclic structures keep their shape; immutable elements are shared (safe). Custom classes can control both with `__copy__` / `__deepcopy__`.
- **Classic traps:** `[[0] * n] * m` (m references to one row), `dict.fromkeys(keys, [])` (one list for all keys), copying a list of dicts and then editing a dict.
- **When:** shallow when elements are immutable or you only change the container; deep when you will change nested mutable data and the original must stay intact (snapshots, test fixtures, audit copies). Deep copies cost: 10,000 order dicts with a 3-item list took 35.5 ms deep against 2.4 ms shallow on our server (about 15 times), and about twice the peak memory. In pipelines, prefer building new objects (pure transformations) over copying and mutating.
- **pandas 3:** copy-on-write is the only mode: any DataFrame or Series derived from another behaves as a copy, chained assignment (`df["a"][i] = v`) never works (it warns `ChainedAssignmentError`; use `.loc`), and `df.copy(deep=False)` is safe and lazy. But plain assignment `b = df` is still an alias, and `df.copy()` and even `copy.deepcopy(df)` do not copy Python objects stored in object cells (lists, dicts): mutating such a list in the copy changed the original in our run. Rebuild those cells (`.map(list)`, or `copy.deepcopy` per cell) if you must mutate them.

#### 4. Sort a list of records by two fields, one ascending and one descending. What if the descending field is text?

```python
# city ascending, fare descending: one sort with a tuple key (minus works for numbers)
rides_sorted = sorted(rides, key=lambda r: (r["city"], -r["fare"]))

# state descending (text: no minus), revenue ascending: two stable sorts, least important first
sellers_sorted = sorted(sellers, key=lambda s: s["revenue"])
sellers_sorted.sort(key=lambda s: s["state"], reverse=True)  # reverse keeps the sort stable
```

- Python's sort (Timsort; since Python 3.11 with the Powersort merge policy) is guaranteed stable, also with `reverse=True`, which is why multi-pass sorting works: sort by the keys in reverse order of importance. The classic bug is the opposite order (primary first, secondary last): the result is sorted by the secondary key only.
- Alternatives: negate only numbers (and dates via their timestamp); for one descending text field with an ascending number, `key=(text, -number), reverse=True`; `functools.cmp_to_key` with a comparator for complex rules (slower); `operator.itemgetter("city", "fare")` for all-ascending tuple keys.
- Data issues: numbers stored as text sort lexically (`"100" < "9"`), so convert first; `None` cannot be compared with numbers, so put it in the key: `(x is None, x or 0)`; define a final unique tie-breaker if the output must be fully determined (an id).
- pandas: `df.sort_values(["city", "fare"], ascending=[True, False])`; a single-column `sort_values` defaults to `kind="quicksort"`, which is not stable (in our run two rides of the same zone swapped), so pass `kind="stable"` when tie order matters. SQL: `ORDER BY city ASC, fare DESC, ride_id`.
- Complexity: O(n log n) time per sort; two passes are still O(n log n); the key is computed once per item.

#### 5. Does Python pass arguments by value or by reference?

- Neither, in the classic sense: **call by sharing** (pass by object reference). The parameter becomes a new name bound to the caller's object. No copy is made (so not by value), and rebinding the parameter (`prices = []`) does not affect the caller's variable (so not by reference as in C++ `int&`).
- Consequences: a function can mutate a mutable argument and the caller sees it (our `drop_negative(arrived)` emptied the caller's list of its negative prices); it cannot change an immutable argument at all, only rebind its local name. `x += 1` inside a function never changes the caller's int; `lst += [1]` does change the caller's list (in-place extend).
- Good practice: document mutation; either mutate in place and return None (like `list.sort`) or return a new object and leave inputs alone (like `sorted`). Data pipeline steps should be the second kind, which makes them testable and safe to re-run. Copy defensively at boundaries when you must keep the original.

#### 6. Why can a tuple be a dictionary key, and a list cannot?

- A dict stores each key in a slot chosen from its **hash**; lookups recompute the hash and compare with `==`. That only works if the key's hash and equality never change while it is in the dict. Immutable built-ins (int, str, tuple of hashables, frozenset) are hashable; mutable ones (list, dict, set) set `__hash__` to None, so `{[1]: "x"}` raises `TypeError: unhashable type: 'list'`.
- A tuple is hashable only if all its items are: `{(1, "a"): 1}` works, `{([1],): "x"}` raised the same TypeError, because the list inside could change.
- If a list could be a key and later changed, the dict would look for it under the new hash in the wrong slot: the entry would be lost though still stored.
- Fixes: use `tuple(lst)` or `frozenset(s)` as the key. For your own classes, objects hash by identity by default; a dataclass with `frozen=True` (and `eq=True`) gets a value-based hash.

### Answers: practice

The five gaps of `gym/090-python-traps-that-interviewers-love/task.py`:

```python
def reject(order_id, reason, rejected=None):
    """Add the pair (order_id, reason) to a list of rejected orders and return that list."""
    if rejected is None:  # no list given: a new one, made now, for this call only
        rejected = []
    rejected.append((order_id, reason))
    return rejected


def empty_buckets(rules):
    """Return a dict with one empty list per rule, every list a separate object."""
    return {rule: [] for rule in rules}  # [] runs once per rule: a new list each time


def flag_bad_prices(batch):
    """Return a copy of the batch in which every order with a negative price gets a flag."""
    result = copy.deepcopy(batch)  # new list, new dicts, new flags lists: nothing shared
    for order in result:  # (ready) flag the orders of the copy
        if order["price"] < 0:
            order["flags"].append("negative price")
    return result


def sort_rides(rides):
    """Rides by city A to Z, and inside a city by fare, highest first."""
    return sorted(rides, key=lambda r: (r["city"], -r["fare"]))


def sort_sellers(sellers):
    """Sellers by state Z to A, and inside a state by revenue, smallest first."""
    result = sorted(sellers, key=lambda s: s["revenue"])  # the less important field first
    result.sort(key=lambda s: s["state"], reverse=True)  # the more important field last
    return result
```

Things to notice:

- **Gap 1:** `is None` and not `or []`: the test `test_reject_fills_the_list_the_caller_gives_even_an_empty_one` passes an empty list of its own and checks that this very object is filled and returned (`returned is mine`).
- **Gap 3:** `[dict(o) for o in batch]` would make new dicts that still share each `flags` list, and the raw batch would get the flags (the test checks `new["flags"] is not old["flags"]`). A lighter correct answer copies only what changes: `[{**o, "flags": list(o["flags"])} for o in batch]` (`{**o, ...}` builds a new dict with the same keys and one replaced value). It is faster than `deepcopy` for big batches, and it is the part 4 habit: build new objects for what you change.
- **Gap 4:** `sorted()` returns a new list; `rides.sort(...)` would sort the caller's list in place, which the test forbids (the input must stay as it came).
- **Gap 5:** because revenue is a number, one sort also works here: `sorted(sellers, key=lambda s: (s["state"], -s["revenue"]), reverse=True)` reverses both parts of the key, giving state Z to A and revenue low to high, and stays stable. The two-sort way also works when both fields are texts.
- **Why the tests are built this way:** each test does what part 9 of the theory says only a test can do: call twice, check the input after the call against a deep copy taken before, check ids, and compare a sort with a slow comparison written out rule by rule on lists with many ties.

<!-- nav:start -->
**Previous:** [089 · pandas, Polars and DuckDB](089-pandas-polars-and-duckdb.md) · **Next:** [091 · Generators, decorators and context managers](091-generators-decorators-and-context-managers.md) · [Phase 08: The first pipeline](README.md) · [Roadmap](../../ROADMAP.md)

**Next milestone:** *Your pipeline runs by itself every night.* (Run it every night: cron, in 2 iterations)
<!-- nav:end -->
