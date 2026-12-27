# 125 · Drill: an LRU cache

`Platform` · `Drill` · [Phase 11: Ship the first model](README.md) · 30 minutes

**Goal:** write the most asked coding question of machine learning engineering interviews, "implement an LRU cache with get and put in constant time", from a dict and a doubly linked list with two dummy end nodes, filling the three lines that people get wrong (take a node out, put it in front, throw out the oldest). Then write the same cache in a few lines with Python's `OrderedDict`, use the ready one in `functools.lru_cache` and its traps, and answer the follow-up questions the way interviewers ask them: entries that expire after a time, several threads at once, and a cache that throws out the least *frequently* used entry instead, still in constant time. Every number on this page is measured on this server, among them how many requests of a made-up stream about the shop's orders a cache answers from memory, and how often eight threads break a cache that has no lock.

**You will learn:** what a cache, a hit, a miss and a hit rate are, with the formula of the average time read out loud and worked with the late-delivery model (1.82 ms per prediction, 0.3 µs per hit); why neither a dict nor a list alone gives constant time, and how the two together do; the doubly linked list, its sentinel nodes, and the three helpers, drawn step by step; the trace of ten requests through a cache of three; the same cache with `OrderedDict.move_to_end` and `popitem(last=False)`; `functools.lru_cache`: `maxsize`, `typed`, `cache_info()`, and the traps of methods, lists as arguments and answers that callers change; time to live with a clock you can control in tests, and lazy against active expiry; why `get` needs the lock too, measured (the list broke in 89 of 100 runs without one); LFU in constant time with frequency buckets, and the two streams on which LRU and LFU each lose; the linked-list questions that come with it (reverse a list, find a cycle); and how fast each version is, measured.

**Words you need first:**

- **Terminal:** the text window where you type commands. All commands on this page run in the project folder, `~/orbit`.
- **Dict, hash map, hashable:** a Python **dict** stores pairs of a key and a value and finds the value of a key in about the same time for ten keys or ten million, because a **hash function** turns the key into the number of the slot where it sits ('Drill: count things with Python'). A key must be **hashable**: it must never change, so numbers, texts and tuples can be keys, lists cannot.
- **Big O, O(1):** how the work grows with the size n of the input. **O(1)**, constant time, does not grow at all; **O(n)** grows like n. A dict lookup is O(1) on average and O(n) in the worst case, when many keys share one hash ('How fast is your code?').
- **Object, name, alias:** in Python every value is an object; a name is a label stuck on it, and two names can point at one object (an **alias**), so a change through one name shows through the other ('Python traps that interviewers love').
- **Decorator, `with`:** a decorator is a function that wraps another one (`@timed` above a `def`); `with something:` runs set-up code before a block and clean-up code after it, even when the block fails ('Generators, decorators and context managers').
- **Thread, GIL:** a **thread** is a line of work inside a program; several threads share the same memory. In our Python (3.12), the **GIL** (global interpreter lock) lets only one thread run Python code at any moment, and switches between them often ('A client that survives errors').
- **pytest:** the tool that runs tests, small functions that check that code gives the right answers. `uv run pytest FOLDER` runs the tests of one folder (`uv` runs Python with the project's packages).

> **From Kenji, head of the machine learning platform:** The late-delivery model will soon answer as a service, and the same order is asked about again and again: the customer's tracking page refreshes, a support agent opens the order, the app asks once more. Every request runs the model, and later reads the database too. Please give the service a small memory of recent answers that forgets the ones nobody asked for in a while, and make sure it cannot hand out an answer that is too old, or break when two requests arrive at the same moment. It is also the coding question I ask every candidate, so I want to see it done properly.

## How to use this page

Everything for this iteration is on this one page. Work from top to bottom, and do not look at the answers before you have answered.

| Step | What you do | Time |
|---|---|---|
| [Quiz before](#quiz-before) | Answer 10 questions about earlier iterations, then check them | 5 min |
| [Theory](#theory) | Read the ideas behind this iteration | 5 min |
| [Practice](#practice) | Fill three gaps against the clock, replay Kenji's requests, run the measurements | 10 min |
| [Quiz after](#quiz-after) | Answer 10 questions about what you did, then check them | 5 min |
| [Interview questions](#interview-questions) | Answer two out loud, then compare with the model answers | 5 min |
| [Finish](#finish) | Write down your scores and what you measured, and save your work | 2 min |
| [Answers](#answers) | All the answers, at the end of the page | |

## Quiz before

All 10 questions come back to what earlier iterations taught. Two come from the drills of the dict and of speed ('Drill: count things with Python', 'How fast is your code?'), two from 'Python traps that interviewers love' and two from 'Generators, decorators and context managers', which this page uses for `functools.lru_cache` and `with lock:`. One comes from 'Drill: binary search without mistakes' (the sentence that stays true), one from 'Get data from an API' (tests that control time), and two from further back: the GIL and the lost update of two writers. Each one is marked *review* with the iteration it comes from. Write your answer on the **Your answer** line under each question, or run `uv run python scripts/quiz.py 125` to answer by clicking. Answer all 10 first, and only then check them in [Answers: quiz before](#answers-quiz-before) at the end of this page.

A few words used below: a **dict** is Python's table of key and value pairs; **O(1)** means the work does not grow with the size of the input, **O(n)** that it grows like the size n; a **thread** is a line of work inside a program.

**1.** *(review: 'Drill: count things with Python')* Asking whether a missing address is in a **list** took 112.5 µs with 10,000 items and 12,679 µs with 1,000,000; asking a **dict** took 30 ns and 35 ns. Why does the dict barely notice the hundred times more items?

- A. The hash function turns the key into the number of its slot, so the dict goes straight to one or two places to compare, while the list must compare with every item
- B. The dict keeps its keys sorted and uses binary search
- C. The dict stores fewer items, because it drops repeats
- D. The dict was faster only because it was measured second, with a warm memory

**Your answer:**

**2.** *(review: 'How fast is your code?')* "A set lookup is O(1)" is true on average. When does a lookup take O(n), and how much slower was it in that page's run?

- A. Never: hashing always takes the same time
- B. When the set is more than two-thirds full: about twice as slow
- C. When the keys are texts instead of numbers: about ten times as slow
- D. When many keys have the same hash (0, P, 2P, ... with P = 2⁶¹ − 1), so each lookup walks past all of them: 146.9 µs instead of 40 ns at 8,000 keys

**Your answer:**

**3.** *(review: 'Python traps that interviewers love')* The cache of this page writes `if node is None:`. Why is `is` right there, while `if count is 257:` would be a bug (`is` asks "the same object?", `==` asks "equal values?")?

- A. `is` is faster, and speed matters more for `None`
- B. Both are fine: `is` and `==` always give the same answer
- C. `None` cannot be compared with `==` at all
- D. There is only one `None` object in a program, so "the same object?" is exact; numbers made while the program runs are separate objects even when equal (`int("257") is int("257")` printed False on Python 3.12), so numbers must be compared with `==`

**Your answer:**

**4.** *(review: 'Python traps that interviewers love')* A default value such as `seen=[]` is made once, when the `def` line runs. That page said a value that lives as long as the program is sometimes wanted on purpose. As what, and how should it be written?

- A. As a counter of calls; written as a global variable named `x`
- B. As a cache (a store of results already computed); written so that a reader sees it, with `functools.lru_cache` or a module-level dict with a clear name
- C. Never: a shared value is always a bug
- D. As a log; written as a default argument, because that is the shortest way

**Your answer:**

**5.** *(review: 'Generators, decorators and context managers')* What does Python do with these lines?

```python
@timed
def total_fares(rows): ...
```

- A. It calls `timed` at every call of `total_fares`, and `total_fares` is never wrapped
- B. It runs `total_fares` once, right away, and times it
- C. When the `def` runs, it does `total_fares = timed(total_fares)`: the name now points at the wrapper that `timed` returned, and the wrapper runs at every call
- D. It adds a comment for the reader and changes nothing

**Your answer:**

**6.** *(review: 'Generators, decorators and context managers')* `with manager:` calls `manager.__enter__()` before the block. When does it call `manager.__exit__(exc_type, exc, tb)`?

- A. Only when the block ended without an error
- B. Only when the block raised an error
- C. When the block ends, whether it ended well (the three arguments are `None`) or raised (they describe the error)
- D. When the program ends

**Your answer:**

**7.** *(review: 'A client that survives errors')* Four equal pieces of pure calculation took 2.1 s one after another, 5.4 s in four threads and 0.7 s in four processes. Why were the threads slower?

- A. Threads always run on a slower core of the processor
- B. Four threads use four times the memory
- C. The threads waited for the network
- D. The GIL lets only one thread run Python code at any moment, so they took turns and also spent time passing the GIL between them; each process has its own Python and its own GIL

**Your answer:**

**8.** *(review: 'Transactions and isolation')* Four connections each sold 100 units of one product by reading the stock in Python and writing back the stock minus one. 278 to 297 of the 400 sales were lost. What happened?

- A. The database dropped the slowest connections
- B. Two connections read the same stock, both computed one less, and both wrote it: the second write wiped out the first (a lost update)
- C. The units were sold twice
- D. The connections used different products by mistake

**Your answer:**

**9.** *(review: 'Drill: binary search without mistakes')* What is a loop invariant?

- A. A sentence about the variables that is true before the loop, stays true after every round, and, when the loop stops, gives the answer
- B. A variable that never changes inside the loop
- C. The number of rounds the loop will make
- D. A test that runs the loop on random inputs

**Your answer:**

**10.** *(review: 'Get data from an API')* The tests of the orders client gave it a `sleep` that only writes the wait down, instead of really waiting, and its 31 tests ran in under a second. What did that buy?

- A. The retries and the waits of `Retry-After` are checked without waiting for real: the tests are fast and give the same result on every run
- B. The client sends fewer requests in production
- C. The waits are skipped in production too
- D. Nothing: it only hides the waits from the log

**Your answer:**

**Done?** Check yourself in [Answers: quiz before](#answers-quiz-before), then come back and read the theory.

## Theory

What a cache is and why the service needs one, the classic task and its questions, the dict and the doubly linked list, `OrderedDict` and `functools.lru_cache`, the three follow-ups (time to live, threads, LFU), the linked-list questions that come with it, and the measurements. Every new word is explained the first time it appears. Every number comes from [`time_caches.py`](../../labs/125-drill-an-lru-cache/time_caches.py) (practice step 4), run on this server; times are the medians of five runs of the script, listed in [`results.md`](../../labs/125-drill-an-lru-cache/results.md).

### 1. A cache, a hit, a miss, and why the service needs one

A **cache** is a small, fast memory of answers already computed, so that asking the same question again is cheap. A sticky note on the fridge with the five phone numbers you dial most is a cache of your phone book: most calls need no search, and when the note is full, the number you have not called for longest gets crossed out. A cache stores pairs: the **key** is what is asked (an order id), the **value** the answer (the chance that this order is late). A request whose answer is in the cache is a **hit**; one whose answer is not is a **miss**, and it must be computed and is then stored. When the cache is full, storing a new answer means throwing an old one out: an **eviction**. The rule that picks which one is the **eviction policy**.

Kenji's service is the one of 'A prediction service': a program that waits for requests and answers with the late-delivery model's prediction. On this server, the model takes **1.82 ms** for one order (`predict_proba` of the pipeline of 'The first model end to end', median of five runs of 200), while a hit in the cache of this page takes **0.29 µs**, about 6,000 times less. And a real request costs more than the model: reading the order's features from the database comes on top.

**The hit rate** says how much the cache helps:

> hit rate = hits ÷ requests

Read it as "the hit rate is the number of hits divided by the number of requests". In Kenji's ten requests of practice step 3, five were hits: 5 ÷ 10 = **0.5**. The average time of one request then follows:

> average time = h × t_hit + (1 − h) × t_miss

Read it as "the average time is the hit rate h times the time of a hit, plus the share of misses, one minus h, times the time of a miss". On the made-up stream of part 11 a cache of 1,000 orders got h = 0.547. With t_hit = 0.29 µs and t_miss = 1,818 µs (the model): 0.547 × 0.29 + 0.453 × 1,818 = 0.16 + 823.6 ≈ **824 µs**, against 1,818 µs with no cache: 2.2 times faster. With 10,000 orders in the cache, h = 0.792 and the average falls to about **378 µs**. The lesson of the formula: the misses dominate. Making a hit faster changes almost nothing; raising the hit rate changes everything.

**What a cache costs.** Memory, and the risk of a **stale** answer, one that was right when stored and is wrong now. A prediction made by last week's model, or with an order's old promised date, is stale. Parts 6 and 7 are about that.

### 2. The task, and the questions to ask first

The usual form, word for word as interviewers say it: *"Design a data structure for a least recently used cache. `get(key)` returns the value or −1; `put(key, value)` inserts or updates; when the number of keys exceeds the capacity, evict the least recently used key. Both must run in O(1) average time."* **LRU** means **least recently used**: the entry whose last use is the oldest goes first. The **capacity** is the most entries the cache may hold.

The routine of 'Drill: two numbers that add up' holds: restate, clarify, examples, plan, code, test. The **clarifying questions** (whose answers change the code):

| Question | Why it matters | The usual answer |
|---|---|---|
| Does `put` of a key that is already there count as a use? | It decides whether an update moves the key to the front | Yes: update the value and make it the newest |
| Does `get` count as a use? | It is the whole point of LRU | Yes |
| What does `get` return on a miss? | −1 is ambiguous if −1 can be a value | −1 in the puzzle; this page: a `default`, `None` unless given |
| Can the capacity be 0? | A cache of 0 can store nothing | "At least 1"; raise a `ValueError` otherwise |
| Several threads? | Needs a lock (part 8) | "Not at first", then it is the follow-up |
| May I use `OrderedDict`? | It does the hard part for you (part 5) | "Write it by hand first, then tell me the short way" |

State what counts as a **use** before writing: here both `get` and `put` do, and `key in cache` (a look without using) does not.

### 3. Why a dict alone, or a list alone, is not enough

Two jobs must both be O(1): **find** the entry of a key, and **know the order of use**, so that the oldest can be found and any entry can be moved to the newest place.

- **A dict finds in O(1)**, but which key is the least recently used? Searching all keys for the oldest time stamp is O(n) per eviction.
- **A list keeps an order**: keys from the oldest to the newest. The oldest is at position 0. But a use must move a key from the middle to the end, and `list.remove(key)` walks the list to find it: O(n). Removing position 0 is O(n) too, because every other item shifts one place left. The slow, clearly right reference in the tests, `SlowLRU`, is exactly this.

**Together they do both.** The dict maps each key to the **node** that holds its entry, and the nodes form a **linked list** in the order of use. Once the dict has handed us the node, taking it out of the list and putting it at the front changes a few arrows and walks nothing. That is the whole idea of the drill: a **hash map plus a doubly linked list**.

(Python's own dict remembers the order in which keys were inserted, guaranteed since Python 3.7, so `d[k] = d.pop(k)` moves a key to the end and `next(iter(d))` gives the oldest. Many people pass the interview with it; say that it relies on the dict's insertion order and that the linked list is what the dict does not show you. The documentation of `OrderedDict` notes that this works and that `OrderedDict` was designed for frequent reordering.)

### 4. The doubly linked list and its two sentinels

A **linked list** is a chain of **nodes**: each node holds its data and an arrow (a reference, a name for another object) to the next node. Picture a treasure hunt: each note says where the next note is. In a **doubly linked list** every node also has an arrow back to the node before it, `prev`, beside `next`. The back arrow is what makes removal O(1): to take a node out you must change the arrow of the node *before* it, and with `prev` you reach that node in one step instead of walking from the start.

Every node of the cache holds four things: `key`, `value`, `prev`, `next`. It holds its **key** for one reason: when the oldest node is evicted, we have the node, and we must also delete its entry from the dict, which needs the key.

**Sentinels.** Two dummy nodes, `head` at the newest end and `tail` at the oldest end, are made once and never leave. They hold no data. An empty cache is `head <-> tail`; a cache with three entries is

```
head <-> [o4] <-> [o1] <-> [o3] <-> tail
          newest                oldest
```

Because every real node always has a node before it and a node after it, no line needs "if this is the first node" or "if the list is empty". The same trick is called a **dummy node** in many linked-list puzzles.

**The three helpers, which are your three gaps.**

1. **`_unlink(node)`**, take a node out. Before: `A <-> node <-> B`. Make A point forward to B, and B point back to A: `node.prev.next = node.next`, then `node.next.prev = node.prev`. After: `A <-> B`. The node's own arrows still point at A and B, which is harmless: `_push_front` overwrites them.
2. **`_push_front(node)`**, make a node the newest. Before: `head <-> F` (F is the old first node, or `tail` when the cache is empty). Set the node's own arrows first (`node.prev = head`, `node.next = head.next`), then turn F's back arrow to the node (`head.next.prev = node`), and last `head.next = node`. **Order matters:** if `head.next = node` comes first, F can no longer be reached through `head.next`, and the next line makes the node point at itself. A planted bug of that kind is caught by the tests.
3. **`_evict_oldest()`**, throw out the least recently used. The oldest is `tail.prev`. It must leave **both** places: unlink it from the list and delete `map[oldest.key]` from the dict. A node left in the dict but not in the list (or the other way round) is the classic bug of this drill: the dict then holds more keys than the capacity, or `get` finds a node that the list no longer has.

Each helper changes two or four arrows: O(1), whatever the size of the cache.

**get and put on top of them** (ready in the file):

- `get(key)`: look the node up in the dict; on a miss return the default; on a hit, `_unlink` and `_push_front` (a use), and return its value.
- `put(key, value)`: if the key is there, change its value, `_unlink` and `_push_front`. Otherwise, if the cache is full, `_evict_oldest()` first; then make a node, put it into the dict and `_push_front` it.

**An invariant** (a sentence that is true before and after every operation, as in 'Drill: binary search without mistakes') checks the whole structure: *the list, read from head to tail, holds exactly the nodes of the dict, every forward arrow has the matching back arrow, and there are never more entries than the capacity*. The file's `check_links()` tests it after every operation of 3,000 random ones.

**Ten requests through a cache of three.** Kenji's stream of practice step 3, `o1 o2 o1 o3 o1 o4 o2 o1 o4 o4`, printed:

```
  o1: 0.05   cache, newest first: ['o1']
  o2: 0.06   cache, newest first: ['o2', 'o1']
  o1: 0.05   cache, newest first: ['o1', 'o2']
  o3: 0.07   cache, newest first: ['o3', 'o1', 'o2']
  o1: 0.05   cache, newest first: ['o1', 'o3', 'o2']
  o4: 0.08   cache, newest first: ['o4', 'o1', 'o3']
  o2: 0.06   cache, newest first: ['o2', 'o4', 'o1']
  o1: 0.05   cache, newest first: ['o1', 'o2', 'o4']
  o4: 0.08   cache, newest first: ['o4', 'o1', 'o2']
  o4: 0.08   cache, newest first: ['o4', 'o1', 'o2']
10 requests, 5 hits, 5 misses, 2 evictions; the model ran 5 times
```

When o4 arrives at the sixth request the cache is full, and o2 is the oldest (last used at request 2): it goes. At the seventh, o2 is asked again and pushes out o3. Five hits saved five runs of the model.

### 5. The short way: `OrderedDict`, and the ready one: `functools.lru_cache`

**`collections.OrderedDict`** is a dict that remembers the order of its keys and can reorder them in O(1); inside, it keeps a doubly linked list like ours, written in C (the fast language Python itself is written in). Two methods give an LRU cache:

- `move_to_end(key)` moves a key to the end (the default, `last=True`); here the end is the newest place.
- `popitem(last=False)` removes and returns the **first** pair, the oldest; `popitem()` with the default `last=True` would remove the newest, a classic slip.

```python
from collections import OrderedDict


class OrderedDictLRU:
    def __init__(self, capacity):
        self.capacity, self.data = capacity, OrderedDict()

    def get(self, key, default=None):
        if key not in self.data:
            return default
        self.data.move_to_end(key)  # a use: now the newest
        return self.data[key]

    def put(self, key, value):
        if key in self.data:
            self.data.move_to_end(key)
        self.data[key] = value  # a new key goes to the end
        if len(self.data) > self.capacity:
            self.data.popitem(last=False)  # evict the oldest
```

In the interview, write the linked list when asked for it, and say that in production you would use this, or the next one.

**`functools.lru_cache`** is Python's ready LRU cache for a function, used as a decorator. It is a **memoizing** wrapper (memoize: remember the result of a call, so that the same arguments return it without running the function):

```python
import functools


@functools.lru_cache(maxsize=1000)
def late_chance(order_id): ...  # the slow work: read the features, run the model
```

What to know, from Python's documentation (3.12):

- **`maxsize`** is the capacity, **128 by default**; `maxsize=None` turns eviction off, and the cache grows without end. `functools.cache` is the same as `lru_cache(maxsize=None)`, smaller and faster because it never evicts.
- **The key is made of the arguments**, so they must be hashable. `typed=True` keeps `f(3)` and `f(3.0)` apart. `f(a=1, b=2)` and `f(b=2, a=1)` may be two entries.
- **`cache_info()`** returns `CacheInfo(hits, misses, maxsize, currsize)`; on the stream of part 11 with `maxsize=10000` it said `CacheInfo(hits=237474, misses=62526, maxsize=10000, currsize=10000)`, exactly the hits of our hand-made LRU, because the policy is the same. **`cache_clear()`** empties it.
- **Threads:** the documentation says the cache "is threadsafe" in the sense that its structure "will remain coherent during concurrent updates", and that the function may be called more than once for one key if another thread asks before the first call has finished.

**The traps**, each one run in the lab (part 6 of its output):

1. **A cached method keeps its objects alive.** On a method, `self` is part of the key, so the cache holds a reference to every object it has seen. After `del order`, the object was still alive (`True` in our run): it stays until it ages out of the cache. The cache is also **one for the whole class**: two orders filled one `CacheInfo(... currsize=2)`. ruff, the project's code checker, flags it with its rule B019. Python's FAQ ("How do I cache method calls?") suggests `functools.cached_property` for a method without arguments (it stores the result on the object itself) or a cache that the object owns.
2. **A list as argument fails:** `TypeError: unhashable type: 'list'`. Pass a tuple.
3. **An answer the caller changes, changes the cache.** The cache returns the *same* object every time (an alias, 'Python traps that interviewers love'). One caller set `features("o1")["distance_km"] = 0.0`, and the next caller got `{'distance_km': 0.0}`. Return something that cannot change (a tuple, a frozen dataclass), or a copy.
4. **Do not cache what must not repeat:** a function with side effects (sends an email), or one whose answer changes with time (`time()`, a "current" price), or with randomness. The documentation says this too.

### 6. Where the cache sits in Orbit's service

Three design points that interviewers like as much as the code:

- **The key must name everything the answer depends on.** For a prediction that is the order id **and the model version**: when 'Which model is the real one? A registry' puts a new version into use, keys with the old version stop matching, and old answers age out instead of being served. If a feature of the order can change (a new promised date), its version or a time to live (part 7) belongs in the key too.
- **One cache per process.** A cache in the memory of the program lives in one process. A service that runs four worker processes has four separate caches, each with its own hits and its own copy of the popular orders. A shared store fixes that; the course moves the gateway's cache to Redis in 'From our own store to Redis'. The plan's chain "Caching and fast storage" starts with this drill.
- **Cache the expensive part.** Here the model call and, later, the database read. Caching a cheap step only adds memory.

### 7. Follow-up 1: entries that expire (time to live)

*"Now make entries expire after 60 seconds."* The **time to live** (**TTL**) is how long an entry stays valid after it was written. Each entry stores its value and the moment it expires, `expires_at = now + ttl`. A `get` that finds an entry with `now >= expires_at` deletes it and answers as a miss. An entry written at 0 with a TTL of 60 is valid at 59.999 s and gone at 60.0 s: the rule is "valid while now < expires_at", and the tests check both sides of the line.

**Which clock.** `time.monotonic()` is a clock that never goes back, unlike the wall clock (`time.time()`), which jumps when the computer corrects its time; an expiry measured with a clock that jumps back can last far longer than it should.

**A clock you can control.** The cache takes the clock as a setting, `TTLCache(capacity, ttl, clock=time.monotonic)`. The tests pass a fake clock, an object whose time moves only when the test says `clock.now += 60`. No test sleeps, the line at exactly 60 seconds can be tested, and the result is the same on every run: the same idea as the `sleep` that only writes the wait down in 'Get data from an API'. Passing a dependency in instead of reaching for it inside is called **dependency injection**.

**Decisions to say out loud:**

- **Does a read extend the life?** Here no: only a write starts a new TTL, so an answer is never older than 60 s. (A "sliding" expiry that restarts on every read suits sessions that should stay open while used, as in Redis's "navigation session" pattern.)
- **Lazy or active expiry.** Ours is **lazy**: an expired entry is removed when someone asks for it, or when it reaches the old end and is evicted. An entry nobody asks for again keeps its place, so `purge_expired()` walks everything (O(n)) and can be run now and then. Redis's documentation describes doing both: a key "is passively expired when a client tries to access it", and "periodically, Redis tests a few keys at random amongst the set of keys with an expiration".
- **Per-entry TTL:** `put(key, value, ttl=5)` overrides the default, for answers that go stale faster.

The `OrderedDict` recipe `TimeBoundedLRU` in Python's documentation is the same idea in twenty lines.

### 8. Follow-up 2: several threads at once

*"Is your cache thread-safe?"* No: ours breaks. The GIL makes each single step of Python safe, but `_unlink` and `_push_front` are several steps, and Python may switch threads between any two of them (by default it asks the running thread to let go every 5 ms, the **switch interval**, `sys.getswitchinterval()`). Two threads that move nodes at the same moment can leave arrows that disagree, or both evict the same oldest node, and the second `del self.map[key]` raises a `KeyError`. It is the lost update of 'Transactions and isolation', inside one program: two threads read the same arrows and both write.

**Measured** (practice step 4, part 5): eight threads, 20,000 requests each, on one cache of 50 entries, 20 runs, repeated in five runs of the script. **Without a lock, the list was broken after 89 of 100 runs**, and about seven threads in ten (564 of 800) stopped with a `KeyError` or an `AttributeError` (an arrow that pointed at `None`). With a lock: broken after 0 of 100, and no thread crashed.

**The cure: a lock.** A **lock** (`threading.Lock()`) is an object that only one thread can hold; `with self.lock:` takes it before the block and gives it back after, even when the block raises, because the `with` statement calls `__exit__` either way. `ThreadSafeLRU` puts every `get` and every `put` inside `with self.lock:`. **`get` needs the lock too**: a hit moves a node, so a "read" writes arrows. Forgetting this is the most common wrong answer.

**What the lock costs.** Alone, it made one request 945 ns instead of 576 ns. With eight threads fighting for it, the 3.2 million requests of a run took about 25.6 s, about **8 µs per request**: the threads wait for each other and the lock and the GIL are handed back and forth. Ways to wait less:

- **Hold the lock briefly.** Compute a missing value *outside* the lock (`get_or_compute`): a slow model call must not block every other request. The price: two threads that miss the same key at the same moment may both compute it; `functools.lru_cache` behaves the same way. Many identical misses at once (a popular entry that has expired) is called a **cache stampede**; a lock per key, or letting one request compute while the others wait for its result, prevents it.
- **Split the cache** into, say, 16 parts by the hash of the key, each with its own lock (**sharding**), so that threads using different keys do not wait for each other.
- **Processes instead of threads**: each process has its own cache, and no lock is needed inside one.

(The "free-threaded" build of Python 3.13 and later can run without the GIL; there, unlocked code breaks even more easily. Our project's Python is 3.12.)

### 9. Follow-up 3: LFU in constant time

*"Now evict the least **frequently** used key."* **LFU** (least frequently used) counts the uses of each key and evicts the key with the fewest; among keys with the same, smallest count, the least recently used one goes (the usual rule of the puzzle). Searching for the smallest count would be O(n). The O(1) trick is **frequency buckets**:

- `values[key]`: the value; `freq[key]`: how many times the key was used.
- `buckets[f]`: an `OrderedDict` of the keys used exactly f times, the oldest use first.
- `min_freq`: the smallest count that has a key. Its bucket's first key is the victim.

A use of a key with count f moves it from `buckets[f]` to the end of `buckets[f + 1]`. If `buckets[f]` is now empty and f was `min_freq`, then `min_freq` becomes f + 1 (it cannot jump further, because the key itself is now at f + 1). A brand-new key gets count 1, so `min_freq` becomes 1. Every step is a dict or `OrderedDict` operation: O(1).

Worked on the example of the tests, capacity 2: `put(1)`, `put(2)` (both count 1), `get(1)` (1 has count 2, `min_freq` 1), `put(3)`: full, the victim is the first key of bucket 1, which is 2. Then `get(3)` (count 2); `put(4)`: buckets 2 holds 1 and 3, and 1's last use is older, so 1 goes.

**LRU or LFU? It depends on the stream**, and the lab measured both ways (capacity 1,000, part 4 of its output):

| Stream | LRU | LFU |
|---|---|---|
| Steady: the same orders stay popular | 0.547 | **0.625** |
| Right after a nightly job reads all 50,000 orders once (a **scan**), next 2,000 requests | 0.469 | **0.626** |
| A day on which other orders become popular, day 2 | **0.544** | 0.364 |

The scan pushes every popular order out of the LRU cache (each scanned order becomes "the newest"), while LFU keeps the orders with high counts. But when popularity moves, LFU's old favorites keep their high counts and stay in the cache unused: its hit rate fell from 0.613 to 0.364, while LRU noticed nothing. Real caches mix the two ideas (counts that fade with time, or a small "probation" area for new keys).

### 10. Linked lists beyond the cache

The bank questions on **linked lists** ask the basics and two or three classic puzzles.

**List or linked list.** A Python list keeps its items side by side in memory: reading position i is O(1), and inserting or removing at the front is O(n), because everything after it moves. A linked list is the opposite: reaching position i walks i arrows (O(n)), but inserting or removing next to a node you already hold is O(1), and nothing moves. Linked lists also spread over memory, so walking them is slower than reading a list. Use one when you hold the nodes and must insert or remove in the middle often: an LRU cache, a queue built by hand, the free memory of an operating system.

**Reverse a list in place**, the most asked one. Walk once and turn each arrow around, keeping three names:

```python
def reverse(head):
    previous = None
    current = head
    while current is not None:
        following = current.next  # remember the rest before the arrow changes
        current.next = previous  # turn this node's arrow around
        previous = current  # step forward
        current = following
    return previous  # the old last node is the new first
```

O(n) time, O(1) extra memory. On `1 -> 2 -> 3 -> 4` it returns `4 -> 3 -> 2 -> 1`; on an empty list, `None`.

**Find a cycle (Floyd's "tortoise and hare").** A list whose last node points back into the middle never ends. Two pointers start at the head; the slow one moves one node per step, the fast one two. If there is a cycle, the fast one laps the slow one and they meet; if not, the fast one reaches the end. O(n) time, O(1) memory, instead of a set of every node seen (O(n) memory).

```python
def has_cycle(head):
    slow = fast = head
    while fast is not None and fast.next is not None:
        slow = slow.next
        fast = fast.next.next
        if slow is fast:  # `is`: the same node, not an equal value
            return True
    return False
```

The same two speeds find the **middle** in one walk: when the fast pointer reaches the end, the slow one is in the middle (on four nodes, the second of the two middles). And **merging two sorted lists** uses the dummy head of part 4 to avoid a special case for the first node.

### 11. What the measurements say

**The stream.** 300,000 made-up requests about 50,000 orders (seed 125), in which the order of popularity rank r is asked with a chance proportional to 1 ÷ r: order 1 twice as often as order 2 and ten times as often as order 10. This shape is a **Zipf distribution**, after the linguist George Kingsley Zipf, who saw it in how often words are used; it is a common model for how often items are requested. Here the most asked order got 26,622 requests, the top 1,000 orders (2%) got 65.8% of all requests, and 15,653 orders were never asked. It is made up: Orbit's real request log does not exist yet.

**Hit rate against capacity** (part 3 of the output):

| Capacity | Share of the orders | LRU | LFU | FIFO |
|---|---|---|---|---|
| 100 | 0.2% | 0.315 | 0.434 | 0.273 |
| 1,000 | 2% | 0.547 | 0.625 | 0.505 |
| 5,000 | 10% | 0.717 | 0.756 | 0.680 |
| 10,000 | 20% | 0.792 | 0.811 | 0.760 |

(**FIFO**, first in, first out, evicts the entry stored first and ignores uses.) A cache of 2% of the orders answers more than half the requests: that is what a skewed stream gives. The stream asks about 34,347 different orders, and each must miss once, so even a cache with no limit could not beat 1 − 34,347 ÷ 300,000 = **0.886**. On a steady stream LFU wins; FIFO loses to LRU because it throws out popular orders that happen to be old.

**Time of one request** ("look in the cache; on a miss, store the answer"), capacity 1,000, the medians of five runs of the script:

| Cache | One request |
|---|---|
| plain dict, no limit (grows without end) | 125 ns |
| `functools.lru_cache(1000)` | 128 ns |
| `OrderedDict` LRU | 295 ns |
| hand-made LRU | 576 ns |
| LFU with frequency buckets | 830 ns |
| hand-made LRU behind a lock | 945 ns |

All six are O(1); the differences are the constant. `lru_cache` is written in C and almost as fast as a bare dict; `OrderedDict`'s linked list is in C too; our hand-made list runs every arrow change as Python code. Against the 1.82 ms of the model, every one of them is negligible: the hit rate, not the speed of the cache, decides how much the service gains.

### Key terms

| Term | Meaning |
|---|---|
| **Cache** | A small, fast memory of answers already computed, so that asking again is cheap |
| **Hit, miss** | A hit: the answer was in the cache; a miss: it was not, and was computed and stored |
| **Hit rate** | Hits divided by requests; it decides how much a cache saves, through average time = h × t_hit + (1 − h) × t_miss |
| **Eviction policy** | The rule that picks which entry to throw out when the cache is full: LRU, LFU, FIFO |
| **LRU (least recently used)** | Evicts the entry whose last use is the oldest |
| **LFU (least frequently used)** | Evicts the entry used the fewest times; ties go to the least recently used |
| **Doubly linked list** | A chain of nodes in which every node points to the next one and back to the one before, so a node can be removed in O(1) once you hold it |
| **Sentinel node** | A dummy node at an end of a linked list that holds no data, so that no operation needs a special case for the first, the last or an empty list |
| **Time to live (TTL)** | How long an entry stays valid after it was written; afterwards it is treated as a miss |
| **Lazy expiry** | Removing an expired entry only when it is asked for (or evicted), instead of with a background sweep |
| **Lock** | An object only one thread can hold at a time (`threading.Lock`); code inside `with lock:` never runs in two threads at once |
| **Cache stampede** | Many requests that miss the same key at the same moment and all compute it |
| **Frequency bucket** | In an O(1) LFU, the group of keys used exactly f times, kept in order of last use |
| **Memoize** | Remember the result of a function for its arguments, so the same call returns it without running again (`functools.lru_cache`) |
| **Dependency injection** | Passing a dependency, such as the clock, into an object instead of reaching for it inside, so that tests can pass a fake one |

### Common mistakes

- Using a list for the order of use: `list.remove(key)` and `list.pop(0)` are O(n), so the cache is not O(1).
- A singly linked list: without `prev`, removing a node needs a walk from the head to find the node before it.
- Evicting from the list and forgetting the dict (or the other way round); not storing the key in the node, so the dict entry of the evicted node cannot be found.
- In `_push_front`, setting `head.next = node` before reading the old first node: the node then points at itself.
- Forgetting that `put` of an existing key is a use, or that it must not evict anything.
- `popitem()` instead of `popitem(last=False)`: the newest entry is evicted.
- A lock around `put` only: `get` moves nodes and needs it too.
- Computing a slow value while holding the lock, so that every request waits for one model call.
- `@lru_cache` on a method (objects kept alive, one cache for the class), a list as argument, or a returned dict that callers change.
- A cache key without the model version: after a new model is released, the old model's answers keep coming.
- Testing expiry with `time.sleep`: slow, and it cannot hit the line at exactly 60 seconds.

### Read more

- Python documentation, [*functools.lru_cache*](https://docs.python.org/3.12/library/functools.html#functools.lru_cache): `maxsize`, `typed`, `cache_info()`, the thread-safety note and when not to cache.
- Python documentation, [*OrderedDict*](https://docs.python.org/3.12/library/collections.html#collections.OrderedDict) and its recipes (`TimeBoundedLRU`): `move_to_end`, `popitem(last=False)`.
- Python FAQ, [*How do I cache method calls?*](https://docs.python.org/3/faq/programming.html#how-do-i-cache-method-calls): `cached_property` against `lru_cache` on methods.
- Redis documentation, [*EXPIRE*](https://redis.io/docs/latest/commands/expire/): how a real store expires keys, lazily and with a periodic random sample.
- Wikipedia, [*Cache replacement policies*](https://en.wikipedia.org/wiki/Cache_replacement_policies): LRU, LFU, FIFO and the mixed policies real caches use.
- Wikipedia, [*Doubly linked list*](https://en.wikipedia.org/wiki/Doubly_linked_list) and [*Cycle detection*](https://en.wikipedia.org/wiki/Cycle_detection): sentinel nodes, and Floyd's tortoise and hare.

## Practice

Everything runs in one **terminal** (the text window where you type commands), in the project folder: `cd ~/orbit`. No graphics card and no database are needed.

This is a **drill**: you write the key lines yourself, against the clock. The task is [`gym/125-drill-an-lru-cache/task.py`](../../gym/125-drill-an-lru-cache/task.py) (`gym/` holds the tasks you solve yourself, explained in [`gym/README.md`](../../gym/README.md)), and its tests are in [`test_task.py`](../../gym/125-drill-an-lru-cache/test_task.py) next to it. The file holds the whole cache of part 4 with three gaps marked `# YOUR CODE`, all in `LRUCache`: `_unlink()`, `_push_front()` and `_evict_oldest()`. The rest is ready: `get()` and `put()`, which use your three helpers, the `OrderedDict` version, `TTLCache`, `ThreadSafeLRU` and `LFUCache`. The solution is in [Answers: practice](#answers-practice), never in `gym/`.

### 1. Read the file, and draw the list (2 min)

Open the task file and read its top: what it does and the words it uses (a **node** is one box of the list, a **sentinel** a dummy node at each end). Then read `LRUCache.__init__`, `get()` and `put()`. On paper, draw `head <-> tail`, then the list after `put("a")`, `put("b")` and `get("a")`. Each of your helpers is two to four lines that change arrows; say for each one which arrows change before you write it.

### 2. Three gaps, against the clock (5 min)

Start a timer for 5 minutes. Fill the gaps in this order, and run the tests after each one (**pytest** is the tool that runs tests and reports which ones fail):

```bash
uv run pytest gym/125-drill-an-lru-cache -k lru
```

1. `_unlink(node)` (1 min): two lines, "A points forward to B, B points back to A".
2. `_push_front(node)` (2 min): four lines; the node's own arrows first, `head.next = node` last.
3. `_evict_oldest()` (2 min): the oldest is `self.tail.prev`; unlink it, delete its key from the dict, count the eviction, return the key.

Before you write anything, `uv run pytest gym/125-drill-an-lru-cache` says `10 failed, 6 passed`: the six that pass test the ready parts that do not use your helpers (`OrderedDictLRU`, `TTLCache`, `LFUCache`). With your three helpers right: `16 passed` in under a second. The groups, which you can run alone with `-k` (for example `-k ttl`):

- **lru** (7 tests): the classic example of the interview question; the order after every step; an update of a key that is there; capacity 1 and capacity 0; the counts of hits, misses and evictions; 3,000 random operations against `SlowLRU` (a list-based LRU, slow but clearly right), with `check_links()` after each; and 150,000 operations on a cache of 50,000 in under 3 seconds, which a helper that walks the list cannot pass.
- **ordered** (2), **ttl** (3), **lfu** (2): the ready caches, against the same slow references, with a fake clock for the TTL.
- **thread** (2): eight threads on one `ThreadSafeLRU`; it is ready, but it uses your helpers, so it passes only when they are right.

The tests were checked against six planted bugs, one at a time: the evicted key left in the dict, no count of evictions, `head.next` set first in `_push_front`, one arrow missing in `_unlink`, pushing to the back instead of the front, and evicting the newest. Each one makes at least one test fail.

### 3. Kenji's requests (1 min)

Run the whole file:

```bash
uv run python gym/125-drill-an-lru-cache/task.py
```

It replays the ten requests of theory part 4 through a cache of three (`predict()` stands in for the model and counts its calls), then shows an entry expiring at exactly 60 seconds on a fake clock and an LFU keeping its most used order:

```
10 requests, 5 hits, 5 misses, 2 evictions; the model ran 5 times
TTL 60 s: at 59.9 s o1 is 0.12; at 60.0 s o1 is None
LFU: o1 0.12, o2 None, o3 0.07
```

Check one line of the trace against your drawing: after the sixth request, why is o2 gone and not o3?

### 4. The measurements (2 min)

[`time_caches.py`](../../labs/125-drill-an-lru-cache/time_caches.py) holds the complete caches (the model answer included) and measures them: the made-up stream, the time of one request, the hit rates, the changing streams, the threads, the traps of `lru_cache`, and one prediction of the late-delivery model against one hit. Open it while it runs: its top lists the parts and explains every word. About 45 seconds:

```bash
uv run python labs/125-drill-an-lru-cache/time_caches.py
```

What it printed on our server in one run (timings move a little from run to run; the page quotes the medians of five runs, listed in [`results.md`](../../labs/125-drill-an-lru-cache/results.md)):

```
1. The made-up stream: 300,000 requests about 50,000 orders, chance ~ 1 / rank (seed 125)
   the most asked order: 26,622 requests; the top 1,000 orders (2%) get 65.8% of all requests; 15,653 orders are never asked
2. One request (get; on a miss, put), capacity 1,000, median of 5 runs of 300,000
   plain dict, no limit             131 ns
   OrderedDict LRU                  313 ns
   hand-made LRU                    640 ns
   hand-made LRU + lock            1094 ns
   LFU (frequency buckets)          918 ns
   functools.lru_cache(1000)        143 ns
3. Hit rate on the skewed stream (300,000 requests, 50,000 orders)
   capacity   share of orders   LRU      LFU      FIFO     lru_cache (hits / misses)
        100             0.2%   0.315    0.434    0.273    0.315 (94,484 / 205,516)
        500             1.0%   0.476    0.567    0.432    0.476 (142,750 / 157,250)
      1,000             2.0%   0.547    0.625    0.505    0.547 (164,172 / 135,828)
      5,000            10.0%   0.717    0.756    0.680    0.717 (215,103 / 84,897)
     10,000            20.0%   0.792    0.811    0.760    0.792 (237,474 / 62,526)
   cache_info() at the end: CacheInfo(hits=237474, misses=62526, maxsize=10000, currsize=10000)
   the stream asks about 34,347 distinct orders; even an endless cache misses each of them once: best possible hit rate 0.886
4. Streams that change (capacity 1,000)
   after a scan of all 50,000 orders, LRU: hit rate 0.469 in the next 2,000 requests, 0.545 in the 18,000 after them
   after a scan of all 50,000 orders, LFU: hit rate 0.626 in the next 2,000 requests, 0.629 in the 18,000 after them
   new popular orders on day 2, LRU: hit rate day 1 0.543, day 2 0.544
   new popular orders on day 2, LFU: hit rate day 1 0.613, day 2 0.364
5. Eight threads, 20,000 requests each, on one hand-made LRU (capacity 50), 20 runs
   Python 3.12.16, thread switch interval 0.005 s
   without a lock: list broken after 18 of 20 runs; 122 of 160 threads crashed AttributeError, KeyError; 1.5 s
   with a lock   : list broken after 0 of 20 runs; 0 of 160 threads crashed; 23.3 s
6. The traps of functools.lru_cache
   cached method: after `del order`, the object is still alive: True
   one cache for all objects of the class: CacheInfo(hits=0, misses=2, maxsize=128, currsize=2)
   a list as argument: TypeError: unhashable type: 'list'
   a tuple works: total((10, 20)) = 30
   a returned dict changed by one caller: the next caller gets {'distance_km': 0.0}
   defaults: {'maxsize': 128, 'typed': False} (maxsize 128, typed False)
7. One prediction of the late-delivery model, against one cache hit
   model.predict_proba on one order: 1,881 µs (median of 5 x 200)
   hand-made LRU, one hit:           294 ns (median of 5 x 100,000)
   a hit is about 6,389 times faster than the model alone
```

What to look at:

- **Part 3:** `lru_cache` gets exactly the hits of the hand-made LRU (164,172 at 1,000): the same policy, written in C.
- **Part 4:** the scan hurts LRU, the change of popular orders hurts LFU (theory part 9).
- **Part 5:** without a lock, the list breaks in almost every run; with one, never, but the run takes about 25 s instead of under 2 (the threads that crash stop early, and the locked ones wait for each other).
- **Part 7:** one prediction against one hit. Part 7 needs the model file `models/delivery/first_model.joblib` written by 'The first model end to end'; without it, that part says "skipped".

### What you built

- Your three helpers in [`gym/125-drill-an-lru-cache/task.py`](../../gym/125-drill-an-lru-cache/task.py), which turn a dict and a doubly linked list into an LRU cache with O(1) `get` and `put`, and 16 tests to come back to: [`test_task.py`](../../gym/125-drill-an-lru-cache/test_task.py).
- The follow-ups, ready to read and to say out loud: `OrderedDictLRU`, `TTLCache` with an injectable clock, `ThreadSafeLRU` with `get_or_compute`, and `LFUCache` with frequency buckets.
- The measurements: [`labs/125-drill-an-lru-cache/time_caches.py`](../../labs/125-drill-an-lru-cache/time_caches.py) and [`results.md`](../../labs/125-drill-an-lru-cache/results.md).
- An answer for Kenji: an in-process LRU of a few thousand predictions answers more than half the requests of a skewed stream; the key is the order id plus the model version; a TTL bounds how old an answer can be; a lock on every `get` and `put` keeps it whole under threads, with the model call outside the lock.

**For the product:** nothing new yet. The cache goes into the service when 'A prediction service' and later pages need it, and the chain "Caching and fast storage" continues with 'Caching: exact, then by meaning'.

## Quiz after

These questions are about what you built and saw. Write your answer on the **Your answer** line under each question. Answer all 10 first, and only then check them in [Answers: quiz after](#answers-quiz-after) at the end of this page.

Reminder: a **cache** keeps recent answers; a **hit** finds the answer there, a **miss** does not; **LRU** evicts the least recently used entry, **LFU** the least frequently used; a **node** is one box of a linked list, with arrows `prev` and `next`; a **sentinel** is a dummy node at an end; **TTL** (time to live) is how long an entry stays valid; a **lock** lets only one thread at a time into a block.

**1.** Why does the O(1) LRU cache need both a dict and a doubly linked list?

- A. The dict stores the values and the list stores a copy, in case one is lost
- B. A dict alone would be O(1) for everything; the list only makes printing easier
- C. The dict finds the node of a key in O(1), and the list keeps the order of use, in which a node you hold can be taken out and put in front in O(1); a dict alone cannot find the oldest cheaply, and a list alone needs O(n) to find and remove a key
- D. Python requires a list to be stored next to every dict

**Your answer:**

**2.** What do the two sentinel nodes `head` and `tail` buy?

- A. They hold the newest and the oldest entry, so those two are faster to read
- B. Every real node always has a node before and after it, so `_unlink` and `_push_front` need no special case for the first node, the last node or an empty cache
- C. They stop other threads from changing the list
- D. They make the cache use less memory

**Your answer:**

**3.** Why does every node store its own key, beside the value?

- A. To print the cache
- B. To sort the list by key
- C. When the oldest node (`tail.prev`) is evicted, its entry must also be deleted from the dict, and that needs the key
- D. To check that two nodes with the same value are different

**Your answer:**

**4.** A cache of capacity 2: `put("a")`, `put("b")`, `get("a")`, `put("c")`. Which key is evicted?

- A. "a", because it was stored first
- B. "b": `get("a")` made "a" the most recent, so "b" is the least recently used
- C. "c", because the cache is full
- D. None: the capacity grows to 3

**Your answer:**

**5.** You put `@functools.lru_cache(maxsize=128)` on a method `late_chance(self, hour)` of a class `Order`. What did the lab show?

- A. `self` is part of the key, so the cache keeps every object it has seen alive (after `del order`, the object was still alive) and is one cache shared by all objects of the class; ruff flags it as B019
- B. Each object gets its own cache, which is freed with the object
- C. It raises a `TypeError`, because methods cannot be cached
- D. It caches only the first object and ignores the others

**Your answer:**

**6.** The TTL tests use a fake clock that the test moves by hand (`clock.now += 60`) instead of `time.sleep(60)`. Why?

- A. A fake clock makes entries live longer in production
- B. `time.sleep` is not allowed inside pytest
- C. The real clock cannot measure seconds
- D. No test waits, the line at exactly 60 s can be tested (valid at 59.999, gone at 60.0), and the result is the same on every run; the cache takes the clock as a setting (dependency injection), with `time.monotonic` by default

**Your answer:**

**7.** A colleague puts a lock around `put()` only, because "`get()` only reads". What is wrong?

- A. Nothing: reads never need a lock
- B. A lock around `put()` makes `get()` slower
- C. A hit in `get()` moves the node to the front, so it changes arrows as much as `put()` does; two threads doing that at once can break the list (without a lock it broke in 89 of 100 runs, with `KeyError` and `AttributeError` crashes)
- D. `get()` needs a different lock from `put()`

**Your answer:**

**8.** What did the lab show about LRU and LFU on streams that change (capacity 1,000)?

- A. After a nightly scan of all orders, LFU kept its hit rate (0.626 against LRU's 0.469 in the next 2,000 requests); when other orders became popular, LFU fell from 0.613 to 0.364 while LRU stayed at 0.544: which one wins depends on the stream
- B. LFU wins on every stream
- C. LRU wins on every stream
- D. Both gave the same hit rate everywhere

**Your answer:**

**9.** A cache of 1,000 orders has a hit rate of 0.547; a hit takes 0.29 µs and a miss (the model) 1,818 µs. What is the average time of a request, from average time = h × t_hit + (1 − h) × t_miss?

- A. About 0.29 µs, because most requests are hits
- B. About 824 µs: 0.547 × 0.29 + 0.453 × 1,818 = 0.16 + 823.6; the misses dominate, so raising the hit rate matters far more than a faster hit
- C. About 909 µs, half of the miss time
- D. About 1,818 µs: a cache cannot change the average

**Your answer:**

**10.** One request took 128 ns with `functools.lru_cache`, 295 ns with the `OrderedDict` LRU and 576 ns with the hand-made LRU. What explains it?

- A. The hand-made LRU is O(n), the others O(1)
- B. `lru_cache` uses a smaller capacity
- C. The hand-made LRU was measured while the server was busy
- D. All three are O(1); `lru_cache` and `OrderedDict`'s linked list are written in C, while the hand-made list runs every arrow change as Python code; next to the 1.82 ms of the model all three are negligible

**Your answer:**

**Done?** Check yourself in [Answers: quiz after](#answers-quiz-after).

## Interview questions

After this iteration you can answer these. Pick two, say your answer out loud in under 2 minutes, then compare with the [model answers](#answers-interview-questions) at the end of this page. In a coding round, also write the code: the model answer of practice is the code.

A few words appear in almost every question:

- **Cache, hit, miss:** a memory of recent answers; found there, or not.
- **LRU, LFU:** evict the least recently used entry, or the least frequently used one.
- **Doubly linked list:** nodes with an arrow to the next node and one back to the node before.
- **O(1):** the work does not grow with the number of entries.

### Coding round (machine learning, AI and data engineering)

**1. Implement an LRU cache with get and put in constant time.**

*A dict from key to node plus a doubly linked list with two sentinels; three helpers; say what counts as a use; the tests.*

**2. Now make the entries expire after a time to live.**

*Store the expiry time; a get past it is a miss; which clock; inject it for tests; lazy and active expiry.*

**3. Make it safe for several threads.**

*One lock around get and put (get writes too); compute outside the lock; the stampede; sharding.*

**4. Implement an LFU cache in O(1).**

*Frequency buckets of keys in order of use, and the smallest frequency.*

**5. Reverse a linked list. How do you find out whether a linked list has a cycle?**

*Three names and one walk; two pointers at two speeds.*

### System design follow-up

**6. You add a cache to a model's prediction service. What is the key, and what can go wrong?**

*The order id and the model version; stale answers and TTL; one cache per process; memory; misses that come all at once.*

**7. LRU, LFU or FIFO: how do you choose?**

*By the stream: measure the hit rate on a replay of real requests.*

### From the question banks

The folder [questions/](../../questions/) holds three lists of interview questions, with an estimate of how often each one is asked: **AI** (AI engineering), **DE** (data engineering) and **ML** (machine learning engineering).

| Bank | Question | Where the answer is |
|---|---|---|
| DE 167 · AI 419 · ML 24 | Implement an LRU cache; then add a time to live and make it thread-safe | Theory parts 2 to 8; interview questions 1 to 3; [Answers: practice](#answers-practice) |
| ML 25 | Implement an LFU cache | Theory part 9; interview question 4 |
| AI 442 | Linked lists: how they work, and the classic tasks on them | Theory parts 4 and 10; interview question 5 |

## Finish

1. Add a row for this iteration to the [progress table](../README.md#progress), with your two quiz scores and the date, for example:

```
| 125 | [Drill: an LRU cache](phase-11-ship-the-first-model/125-drill-an-lru-cache.md) | Drill | 7/10 | 9/10 | 2027-05-03 |
```

2. Add what you measured to the [scoreboard](../../docs/scoreboard.md), with your own numbers from step 4 of the practice (put the next free number in the first column):

```
| N | 125 · Drill: an LRU cache | Made-up skewed stream (300,000 requests, 50,000 orders, chance ~ 1/rank): LRU of 1,000 orders | hit rate 0.547 (LFU 0.625, FIFO 0.505); one request 576 ns hand-made, 128 ns lru_cache | no cache: every request runs the model, 1.82 ms | `uv run python labs/125-drill-an-lru-cache/time_caches.py` |
| N+1 | 125 · Drill: an LRU cache | Eight threads on one hand-made LRU, 20 runs x 5 | with a lock: broken 0 of 100 runs | without a lock: broken 89 of 100 runs | `uv run python labs/125-drill-an-lru-cache/time_caches.py` |
```

3. Update the counts in the README (how many iterations you have finished, how ready you are for each interview, how far the next milestone is):

```bash
uv run python scripts/build_roadmap.py
```

4. Save a snapshot of your work in git (the project's history) and upload it. `git add -A` also takes your three helpers in the task file; to keep the gaps for your next attempt, copy your lines into your notes and undo the change first with `git checkout gym/125-drill-an-lru-cache/task.py`:

```bash
git status
git add -A
git commit -m "Iteration 125: drill, an LRU cache"
git push
```

## Answers

Open each part only after you have answered its questions.

### Answers: quiz before

**1. A.** Taught in 'Drill: count things with Python', theory part 2: the dict is a hash map, a cloakroom where the attendant computes the hook number from your name and goes straight there. A list has no such rule and compares the address with every item, so a hundred times the items took a hundred times the time. This page's cache leans on it: the dict hands over the node of a key in one step.
*Why not the others:* B: a dict keeps no sorted order and does no binary search. C: both held the same number of distinct addresses. D: the times were medians of several runs; the shape (flat against a hundredfold) is the point.

**2. D.** Taught in 'How fast is your code?', theory part 6: Python hashes whole numbers by their remainder after dividing by P = 2⁶¹ − 1, so 0, P, 2P, ... all have the hash 0 and follow the same order of slots; each lookup walks past all of them. At 8,000 keys a lookup of a missing key took 146.9 µs instead of 40 ns. The O(1) of this page's cache is "O(1) on average" for the same reason.
*Why not the others:* A: hashing is fast, but colliding keys make the search after it long. B: the table grows at about two-thirds full, which keeps lookups fast. C: texts hash well and are randomized at each start; the trap was numbers.

**3. D.** Taught in 'Python traps that interviewers love', theory part 5: use `is` only to ask "is this that very object?", above all `x is None`; CPython shares ready-made objects only for small whole numbers (−5 to 256 in 3.12), so `is` on numbers depends on a detail of one version. The lab of this page uses the same idea on purpose: a private marker `MISSING = object()` and `cache.get(key, MISSING) is MISSING`, so that a stored `None` is not mistaken for a miss.
*Why not the others:* A: the reason is correctness, not speed. B: `int("257") is int("257")` was False while `==` was True. C: `x == None` works (it is only less exact, because a class can redefine `==`).

**4. B.** Taught in 'Python traps that interviewers love', theory part 3: "Sometimes on purpose, as a cache (a store of results already computed) that lives as long as the program. Write it so that a reader sees it: `functools.lru_cache` (Python's ready-made cache for a function) or a module-level dict with a clear name." This page opens that cache up.
*Why not the others:* A: a counter in a global named `x` is the hidden kind of shared state the page warned about. C: the page named the deliberate case. D: a default argument is exactly the trap, hidden from the reader.

**5. C.** Taught in 'Generators, decorators and context managers', theory part 6: `@timed` above a `def` is a short way to write `total_fares = timed(total_fares)`, done once when the `def` runs; from then on the name points at the wrapper, which runs at every call. `@functools.lru_cache(maxsize=1000)` works the same way, with one more layer for the setting.
*Why not the others:* A: the wrapping happens once, at the `def`; the wrapper is what runs at every call. B: decorating does not call the function. D: a decorator replaces the function with what it returns.

**6. C.** Taught in 'Generators, decorators and context managers', theory part 8: `__exit__` is called when the block ends, whether it ended well (all three arguments `None`) or raised (they describe the error). That is why `with self.lock:` in this page's `ThreadSafeLRU` always gives the lock back, even if a `get` fails.
*Why not the others:* A and B: it runs in both cases; that is its purpose. D: it runs at the end of the block, not of the program.

**7. D.** Taught in 'A client that survives errors', theory part 6: in CPython 3.12 the GIL lets one thread run Python code at a time; threads take turns for calculation and lose time handing the GIL over, while four processes, each with its own GIL, ran on four cores. This page adds the other side: the GIL switches threads often, between any two steps, so a cache whose operations take several steps still needs a lock.
*Why not the others:* A: threads run on the same cores as everything else. B: threads share memory; that is why they need locks. C: the work was pure calculation, with no network.

**8. B.** Taught in 'Transactions and isolation', theory parts 2 and 5: the lost update: both read 10, both write 9. The four cures were one command that reads and writes, a lock while reading, a stricter isolation level with retries, and a version number. Inside one program, two threads that read the same arrows of a linked list and both write make the same mistake, and a lock is the cure.
*Why not the others:* A: no connection was dropped; the writes overwrote each other. C: the opposite: sales vanished from the stock count. D: all four used the same product, which is what made them collide.

**9. A.** Taught in 'Drill: binary search without mistakes', theory part 2: an invariant is a sentence about the variables that is true before the loop, stays true after every round, and gives the answer when the loop stops. This page's cache has one too: the list holds exactly the nodes of the dict, every arrow has its matching back arrow, and the size never passes the capacity; `check_links()` tests it after every operation.
*Why not the others:* B: a constant is not an invariant; the invariant is about variables that change. C: the number of rounds is what the invariant helps to bound, not the invariant. D: a random test checks the code; the invariant is the reasoning behind it.

**10. A.** Taught in 'Get data from an API', the tests of the client: a fake network and a `sleep` that only writes the wait down let the tests check that a 429 waits at least `Retry-After`, with no real waiting: 31 tests in under a second, the same every run. This page's `TTLCache` takes its clock as a setting for the same reason.
*Why not the others:* B: tests do not change what the client sends in production. C: in production the real `sleep` is used. D: the fake is there so that the waits can be checked, not hidden.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress).

Now go back up and read the [theory](#theory).

### Answers: quiz after

**1. C.** Theory part 3: two jobs must be O(1), finding an entry and keeping the order of use. The dict does the first; the doubly linked list does the second, because the node handed over by the dict can be unlinked and pushed to the front by changing a few arrows. `SlowLRU` in the tests, a list of keys, needs `list.remove`, an O(n) walk.
*Why not the others:* A: the dict holds the nodes and the nodes hold the values; there is no copy. B: a dict cannot say which key is the least recently used without searching all of them. D: there is no such rule.

**2. B.** Theory part 4: with `head` and `tail` always present, `node.prev` and `node.next` always exist, so the same two lines unlink the first node, the last node or a middle one, and pushing into an empty cache is the same as pushing into a full one. Without them, each helper needs "if this is the first node" branches, where most bugs of this question live.
*Why not the others:* A: sentinels hold no data. C: only a lock does that (theory part 8). D: they add two nodes.

**3. C.** Theory part 4: `_evict_oldest()` gets the node from `self.tail.prev`, not from the dict; to delete its dict entry, `del self.map[oldest.key]`, the node must know its key. A cache that forgets this keeps the evicted keys in the dict, and the dict grows past the capacity.
*Why not the others:* A: printing is for tests. B: the list is in the order of use, never sorted by key. D: nodes are told apart by identity; the key is for the dict.

**4. B.** Theory parts 2 and 4: after the two puts the order, newest first, is b, a; `get("a")` is a use and makes it a, b; `put("c")` finds the cache full and evicts the oldest, b. The first step of `test_lru_classic_example` checks exactly this.
*Why not the others:* A: that would be FIFO, which ignores uses. C: the new key is never the one evicted. D: the capacity is fixed.

**5. A.** Theory part 5, trap 1, and part 6 of the lab's output: the cache's keys include `self`, so it holds a reference to every object; the lab's `del order` left the object alive (`True`), and two orders shared one cache (`currsize=2`). Python's FAQ suggests `cached_property` for methods without arguments, or a cache the object owns.
*Why not the others:* B: the cache belongs to the function, which belongs to the class. C: it works, which is why the trap is easy to fall into. D: every object's calls are cached, which is the problem.

**6. D.** Theory part 7: the cache asks `self.clock()` for the time, and the test hands it a clock it moves by hand. The line at exactly 60 seconds is tested on both sides without waiting, and nothing depends on how busy the server is. In production the default, `time.monotonic`, is used.
*Why not the others:* A: the fake clock exists only in tests. B: pytest allows sleeping; it is slow and imprecise. C: the real clock measures fine; it cannot be moved.

**7. C.** Theory part 8: `get` on a hit calls `_unlink` and `_push_front`, several steps between which Python may switch threads. Two threads doing it at once leave arrows that disagree, or evict one node twice. The lab broke the list in 89 of 100 runs without a lock and in none with one around both methods.
*Why not the others:* A: this "read" writes. B: the point is correctness; a lock that is not held costs little. D: one lock must protect the one list; two locks would let a get and a put change it at the same time.

**8. A.** Theory part 9: the scan makes every scanned order "the newest", so LRU loses its popular orders, while LFU keeps the ones with high counts. When popularity moves, LFU's old favorites keep their high counts and their places. Choose by replaying a real stream.
*Why not the others:* B and C: each lost one of the two changing streams. D: they differed on every stream measured, by up to 0.25.

**9. B.** Theory part 1: 0.547 × 0.29 µs = 0.16 µs for the hits, 0.453 × 1,818 µs = 823.6 µs for the misses, about 824 µs in all, 2.2 times faster than no cache. With 10,000 orders cached (h = 0.792), about 378 µs. The misses decide the average.
*Why not the others:* A: 45% of the requests still run the model. C: the formula weights each time by its share, and the share of misses is 0.453, not one half. D: every hit saves almost a whole model call.

**10. D.** Theory part 11: every version does a fixed number of steps per request, so all are O(1); the constant differs. `functools.lru_cache` is implemented in C (128 ns, close to a bare dict at 125 ns), `OrderedDict` keeps its linked list in C (295 ns), and our list changes its arrows in Python (576 ns). The model takes 1.82 ms, thousands of times more.
*Why not the others:* A: the test of 150,000 operations on a cache of 50,000 would fail for an O(n) helper. B: all three had capacity 1,000. C: the numbers are medians of five runs, and the order was the same in each.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress) next to your quiz-before score.

Next: the [interview questions](#interview-questions).

### Answers: interview questions

Read these only after you have answered out loud. The words in **bold** are the proper technical terms: use them in a real interview. The plain explanation next to each one is for you, so you understand what you are saying.

#### 1. Implement an LRU cache with get and put in constant time.

- **Clarify:** does `put` of an existing key count as a use (yes) and evict nothing; what `get` returns on a miss (−1 or a default); capacity at least 1; one thread for now.
- **Structure:** a **hash map** from key to node, and a **doubly linked list** of nodes in order of use, with **sentinel** `head` (newest) and `tail` (oldest). Each node holds `key, value, prev, next`; the key is there so that eviction can delete the dict entry.
- **Helpers:** `_unlink(node)`: `node.prev.next = node.next; node.next.prev = node.prev`. `_push_front(node)`: `node.prev = head; node.next = head.next; head.next.prev = node; head.next = node`. `_evict()`: `lru = tail.prev; _unlink(lru); del map[lru.key]`.
- **get:** miss → default; hit → unlink, push front, return value. **put:** existing → update, unlink, push front; else if full → evict; new node into map and front.
- **Complexity:** O(1) average per operation (dict lookups are O(1) average, O(n) with adversarial collisions), O(capacity) memory.
- **Invariant and tests:** the list holds exactly the dict's nodes with consistent back arrows and size ≤ capacity; the classic sequence; update of an existing key; capacity 1; random operations against a list-based reference; a large-n timing test.
- **Then say:** in Python, `OrderedDict` with `move_to_end` and `popitem(last=False)`, or `functools.lru_cache` for a function (`cache_info()` for the hit rate).

#### 2. Now make the entries expire after a time to live.

- **Store** `(value, expires_at)` with `expires_at = clock() + ttl`; a `get` with `clock() >= expires_at` deletes the entry and returns a miss. Per-entry TTL as an optional argument.
- **Clock:** `time.monotonic()` (never goes back), **injected** as a constructor argument so that tests move a fake clock: exact boundary tests, no sleeping.
- **Semantics to state:** a write restarts the TTL; a read does not (absolute expiry) unless sliding expiry is wanted.
- **Expiry strategy:** **lazy** (on access, O(1)) plus eviction by LRU; optionally **active** cleanup: a periodic sweep (O(n)), random sampling as Redis does, or a **min-heap** (a structure that always gives the smallest item in O(log n)) of expiry times when exact cleanup matters.
- **Pitfall:** expired entries still take room until touched or evicted; count only live entries if size matters.

#### 3. Make it safe for several threads.

- **Why it breaks:** each operation is several steps; the interpreter can switch threads between them (switch interval 5 ms in CPython 3.12), so two threads relinking nodes corrupt the list or double-evict (`KeyError`). Measured: broken in 89 of 100 runs without a lock.
- **Fix:** one `threading.Lock` around **both** `get` and `put` (a hit **mutates** the order). Use `with lock:` so it is released on exceptions.
- **Keep the critical section small:** compute misses outside the lock (`get_or_compute`); accept duplicate computation, or prevent a **cache stampede** with a per-key lock or a "single flight" (one caller computes, others wait for its result).
- **Contention:** measured about 8 µs per request with eight threads against 0.95 µs for one; reduce with **lock striping/sharding** (N sub-caches by hash, each with its own lock), or use processes, each with its own cache.
- **Note:** `functools.lru_cache` keeps its structure coherent under threads but may call the function twice for one key; the free-threaded build (3.13+) removes the GIL, so explicit locking matters more there.

#### 4. Implement an LFU cache in O(1).

- **State:** `values`, `freq` (key → count), `buckets` (count → `OrderedDict` of keys in order of last use), `min_freq`.
- **Touch(key):** remove from `buckets[f]`; if that bucket is empty, delete it and, if `f == min_freq`, set `min_freq = f + 1`; add to the end of `buckets[f + 1]`.
- **get:** miss → default; hit → touch, return. **put:** existing → update, touch; else if full → `buckets[min_freq].popitem(last=False)` and delete it everywhere; insert with count 1, `min_freq = 1`.
- **Tie rule:** least recently used among the least frequent. **Complexity:** O(1) per operation.
- **Trade-off:** LFU resists scans (0.626 against 0.469 right after one) but keeps stale favorites when popularity shifts (0.364 against 0.544); real systems **age** the counts or combine recency and frequency.

#### 5. Reverse a linked list. How do you find out whether a linked list has a cycle?

- **Reverse:** `previous = None`; while `current`: `following = current.next; current.next = previous; previous = current; current = following`; return `previous`. O(n) time, O(1) space. Recursive version is O(n) stack, which fails on long lists in Python (recursion limit about 1,000).
- **Cycle:** Floyd's **tortoise and hare**: slow moves 1, fast moves 2; they meet if and only if there is a cycle. O(n) time, O(1) space. To find where the cycle starts: after they meet, move one pointer to the head and step both by 1; they meet at the start of the cycle.
- **Related:** the middle with the same two speeds; merge two sorted lists with a **dummy head**; remove the k-th node from the end with two pointers k apart.
- **List against array:** linked list O(1) insert/delete at a known node, O(n) access by position, poor memory locality; array (Python list) O(1) access, O(n) insert/delete at the front.

#### 6. You add a cache to a model's prediction service. What is the key, and what can go wrong?

- **Key:** the entity id plus the **model version** (and the feature version, or a TTL, if inputs change). Without the version, a release keeps serving the old model's answers.
- **Staleness:** a TTL bounds the age of an answer; invalidate on events (the order changed) where possible.
- **Where:** in-process (fastest, one per worker, lower hit rate, memory multiplied by the number of workers) or a shared store such as Redis (one copy, a network round trip).
- **Sizing:** replay a real request log and plot hit rate against capacity; here 2% of the orders gave 0.547 and the ceiling was 0.886.
- **Failure modes:** stampede after an expiry or a restart (cold cache), memory growth with `maxsize=None`, caching errors by mistake, mutable cached values, and per-user data leaking through a key that is too coarse.
- **Measure:** hit rate (`cache_info()`), latency at p50 and p99 with and without the cache, memory.

#### 7. LRU, LFU or FIFO: how do you choose?

- **LRU:** good default for recency-driven traffic; adapts to change; hurt by **scans** (one pass over many keys flushes it).
- **LFU:** best when popularity is stable (0.625 against 0.547 here); scan-resistant; slow to adapt when popularity shifts, so counts need aging.
- **FIFO:** simplest, no work on a hit (useful under heavy concurrency), usually a lower hit rate (0.505 here).
- **Decide by measurement:** replay a real request log through each policy at the planned capacity and compare hit rates; also weigh the cost per operation and memory.

### Answers: practice

The three helpers of `LRUCache` in [`task.py`](../../gym/125-drill-an-lru-cache/task.py), in place of the `# YOUR CODE` comments (the docstrings stay as they are):

```python
def _unlink(self, node: Node) -> None:
    node.prev.next = node.next  # the node before now skips over `node`
    node.next.prev = node.prev  # the node after now points back past it


def _push_front(self, node: Node) -> None:
    node.prev = self.head  # the node's own arrows first
    node.next = self.head.next  # the old first node (or tail, if empty)
    self.head.next.prev = node  # the old first node points back to it
    self.head.next = node  # last: head points to it


def _evict_oldest(self):
    oldest = self.tail.prev  # the least recently used node
    self._unlink(oldest)  # out of the list ...
    del self.map[oldest.key]  # ... and out of the dict: this is why nodes keep their key
    self.evictions += 1
    return oldest.key
```

With these lines, `uv run pytest gym/125-drill-an-lru-cache` says `16 passed`.

Notes:

- **Why `_push_front` reads `self.head.next` before changing it:** the second and third lines need the old first node; once `self.head.next = node` runs, that node can be reached only through `node.next`. Written in this order, the four lines work for an empty cache too, where the old first node is `tail`.
- **What `_unlink` leaves behind:** the removed node still points at its old neighbors. Nothing reads those arrows: the node is either pushed to the front at once (its arrows are overwritten) or thrown away. Setting them to `None` is fine and can help find bugs.
- **`get` and `put` never test for an empty list or for the first node**: the sentinels make every case the same, which is why the three helpers fit in ten lines.
- **The ready parts** are the follow-ups of theory parts 5, 7, 8 and 9: read `OrderedDictLRU`, `TTLCache`, `ThreadSafeLRU.get_or_compute` and `LFUCache._touch` until you can write each from memory. The lab script holds the same model answer in full.

---

<!-- nav:start -->
**Previous:** [124 · Threads, processes and async](124-threads-processes-and-async.md) · **Next:** [126 · Code review: find the bugs](126-code-review-find-the-bugs.md) · [Phase 11: Ship the first model](README.md) · [Roadmap](../../ROADMAP.md)

**Next milestone:** *The assistant asks your own model about a delivery.* (The agent asks a model, in 38 iterations)
<!-- nav:end -->
