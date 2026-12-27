# 139 · Drill: intervals and stacks in Python

`DE` · `Drill` · [Phase 12: Tables built for questions](README.md) · 30 minutes

**Goal:** write, against the clock, the two families of coding tasks that data engineers meet most often after counting: stretches of time that overlap (bookings, sessions, shifts, deliveries) and brackets that must close in the right order. Merge overlapping intervals, insert one more, count how many are open at the same moment, and find the common parts of two lists; then check brackets with a stack and find, for every day, how long until a bigger day with a stack whose values only go down. Say the complexity of each one out loud, and check it on this server: the most orders on the way at the same moment among the shop's 96,476 delivered orders, the stretches when nothing was on the way, and the days the shop waited for a better day.

**You will learn:** the first question of every interval task, closed or half-open, and what it changes; merging intervals by sorting and one sweep, and why the sort decides the cost; inserting into a sorted list in O(n) without sorting again; the sweep line with +1 and −1 events, and why the order of a start and an end at the same moment is the half-open rule written as a sort; the meeting-rooms problem three ways; two pointers over two sorted lists of intervals, and which pointer moves; the cousins interviewers ask in the same breath: sessions in Python, holes in a sequence, rotating a text, merging sorted lists; what a stack is and why brackets need one (a counter is not enough); why brackets inside quoted text break the simple check, and what to do with a reply that was cut off; the monotonic stack, and why a `while` inside a `for` can still be O(n); average case against worst case, measured.

**Words you need first:**

- **List, tuple, sorting:** a Python **list** holds values in order, `[3, 1, 2]`; a **tuple** is a fixed group of values, `(8, 10)`, and tuples are compared item by item, the first item first. `sorted(values)` returns a new sorted list; `values.sort()` sorts the list itself ('Python traps that interviewers love').
- **Big O:** how the work grows with the size n of the input: O(n) twice the input, twice the time; O(n²) twice the input, four times the time; O(n log n) is the cost of sorting by comparing ('How fast is your code?'). **Extra space** is the memory a solution needs besides its input.
- **Exponent k:** from two timings, k = log(t₂ ÷ t₁) ÷ log(n₂ ÷ n₁): about 1 means linear, about 2 quadratic ('How fast is your code?').
- **Two pointers:** two positions that walk through lists, each only forward ('Drill: two numbers that add up', 'Drill: two pointers on text').
- **Interval, overlap:** a stretch with a start and an end; two intervals overlap when they share a moment. 'Sessions, streaks and overlaps' did this in SQL; this page does it in Python.
- **Brute force, edge case:** **brute force** tries every possibility, slow but clearly right; an **edge case** is an unusual input at the border of what the code expects, such as an empty list ('Drill: two numbers that add up').
- **pytest:** the tool that runs tests, small functions that check that code gives the right answers. `uv run pytest FOLDER` runs the tests of one folder (`uv` is the tool that runs Python with the project's packages).

> **From Leo, head of customer support:** My team plans its shifts in a spreadsheet, and last Sunday nobody answered the chat from 06:00 to 08:00, although the sheet looked full. I need a small tool that merges the shifts to show the holes, says how many desks we need at the busiest moment, and finds the hours when two agents are both free for training. And one more thing: the assistant's replies to my agents sometimes arrive cut off, with brackets that never close, and I want to catch those before a customer sees them.

## How to use this page

Everything for this iteration is on this one page. Work from top to bottom, and do not look at the answers before you have answered.

| Step | What you do | Time |
|---|---|---|
| [Quiz before](#quiz-before) | Answer 10 questions about earlier iterations, then check them | 5 min |
| [Theory](#theory) | Read the ideas behind this iteration | 5 min |
| [Practice](#practice) | Fill five gaps against the clock, run Leo's cases and the timings | 10 min |
| [Quiz after](#quiz-after) | Answer 10 questions about what you did, then check them | 5 min |
| [Interview questions](#interview-questions) | Answer two out loud, then compare with the model answers | 5 min |
| [Finish](#finish) | Write down your scores and what you measured, and save your work | 2 min |
| [Answers](#answers) | All the answers, at the end of the page | |

## Quiz before

All 10 questions come back to what earlier iterations taught. Two come from 'Sessions, streaks and overlaps', which solved the same interval questions in SQL, and one from 'Drill: model five businesses' (half-open stays); four from the drills and pages whose tools this one uses ('Drill: two numbers that add up', 'Drill: two pointers on text', 'Python traps that interviewers love', 'Drill: binary search without mistakes'); and three from further back: the merge of sorted files, the window "within ten minutes", and replies cut off by the model server. Each one is marked *review* with the iteration it comes from. Write your answer on the **Your answer** line under each question, or run `uv run python scripts/quiz.py 139` to answer by clicking. Answer all 10 first, and only then check them in [Answers: quiz before](#answers-quiz-before) at the end of this page.

A few words used below: an **interval** is a stretch of time with a start and an end; a **session** is one visit of one visitor, a run of clicks without a long silence; a **sorted** list has values that never go down from left to right.

**1.** *(review: 'Sessions, streaks and overlaps')* The event sweep found at most 68 sessions open at the same moment, on a shop that had 4,743 different visitors on one Monday in May. Why so few?

- A. The sweep has a bug: it counts each session only at its end
- B. A session there lasts from its first click to its last (the median 1 minute 34 seconds, and a quarter of them 0 seconds), so few overlap; which definition of "online" you use decides the answer, and must be said before the number
- C. Most visitors came from abroad and were filtered out
- D. The table holds only one visitor in a hundred

**Your answer:**

**2.** *(review: 'Sessions, streaks and overlaps')* To find the largest number of sessions open at the same moment, the slow way counted, for every session start, the sessions open at that moment. Why is it enough to look only at the starts?

- A. Because sessions never end
- B. Because SQL cannot compare an end with a start
- C. Because the starts are sorted and the ends are not
- D. The number of open sessions only grows at a start (at an end it falls), so the peak is always reached at some start

**Your answer:**

**3.** *(review: 'Drill: two pointers on text')* The abbreviation checker walks one pointer through the word and one through the abbreviation (such as `i18n` for `internationalization`). When it has used up one of the two texts, when does it answer True?

- A. Only if both texts ended together: the word pointer at the length of the word and the abbreviation pointer at the length of the abbreviation
- B. Whenever every letter it compared matched
- C. When the word pointer is past the end of the word
- D. When the abbreviation is shorter than the word

**Your answer:**

**4.** *(review: 'Files bigger than memory')* The external sort merged its 77 sorted runs (sorted pieces of the month of rides, each in its own file) with `heapq.merge`, which takes the smallest of the front rows again and again. What does `heapq.merge` assume about its inputs?

- A. Nothing: it sorts each input first
- B. That all inputs have the same length
- C. That each input is already sorted; if one is not, the output is not sorted either, and no error tells you
- D. That the inputs hold whole numbers only

**Your answer:**

**5.** *(review: 'Time, dates and missing days')* "Did the visitor pay within ten minutes of the click?" used the window `(click, click + 10 minutes]` (round bracket: the end is not included; square bracket: it is). For a click at 12:00:00, which payments count?

- A. Every payment from 12:00:00 to 12:10:00, both ends included
- B. Every payment from 12:00:00 up to 12:10:00, the end not included
- C. Only payments at 12:10:00 exactly
- D. A payment at 12:10:00 counts; a payment at 12:00:00, the same second as the click, does not

**Your answer:**

**6.** *(review: 'Python traps that interviewers love')* Prices came from a CSV file (a text file of rows with commas between the values) as texts, and `sorted(["9.5", "18.0", "100.0", "42.5"])` ran. What came out?

- A. `['9.5', '18.0', '42.5', '100.0']`, sorted by value
- B. A `TypeError`, because texts cannot be sorted
- C. `['100.0', '18.0', '42.5', '9.5']`: texts are compared character by character, and "1" comes before "4" and "9"; `key=float` sorts them by value
- D. The same order as the input, because the sort is stable

**Your answer:**

**7.** *(review: 'Drill: binary search without mistakes')* `bisect.insort(values, x)` puts x into a sorted list at its place, so that the list stays sorted. What does it cost on a list of n values?

- A. O(log n) in all, because it uses binary search
- B. O(n): finding the place is O(log n), but inserting moves every value after it one step
- C. O(1), because lists are fast at both ends
- D. O(n log n), because it sorts the list again

**Your answer:**

**8.** *(review: 'Drill: two numbers that add up')* The routine of a coding round has six steps. Which step comes right after "clarify" (asking the questions whose answers change the code)?

- A. Code, while talking
- B. Say the brute force and its complexity
- C. Write two or three small examples with their answers, including the odd ones (the edge cases)
- D. Test the code on the examples

**Your answer:**

**9.** *(review: 'Structured output')* With constrained decoding (the server allows only tokens that keep the answer valid JSON, the text format of objects in braces with quoted names), what can still give a broken JSON answer?

- A. The answer can be cut off at `max_tokens` (the longest answer allowed), in the middle of the JSON, with `finish_reason: "length"`; always check that field
- B. Nothing: constrained decoding guarantees a complete answer
- C. Only a model that was trained without JSON
- D. A temperature above zero

**Your answer:**

**10.** *(review: 'Drill: model five businesses')* Stays on a rental marketplace are stored as half-open intervals `[check_in, check_out)` (the start belongs to the stay, the end does not). What goes wrong if the warehouse looks for double bookings with the closed condition `a.check_in <= b.check_out AND b.check_in <= a.check_out`?

- A. Nothing: both conditions give the same pairs
- B. Every changeover day (one guest leaves on 5 May, the next arrives on 5 May) is flagged as a double booking
- C. Real double bookings are missed
- D. The query fails, because dates cannot be compared with `<=`

**Your answer:**

**Done?** Check yourself in [Answers: quiz before](#answers-quiz-before), then come back and read the theory.

## Theory

Interval tasks first (the first question to ask, merging, inserting, counting what is open at once, common parts), then the cousins that come in the same round, then stacks. The routine of a coding round (restate, clarify, examples and edge cases, plan out loud, code, test) is the one from 'Drill: two numbers that add up'. Every new word is explained the first time it appears. All the times come from [`time_intervals_and_stacks.py`](../../labs/139-drill-intervals-and-stacks-in-python/time_intervals_and_stacks.py), collected in [`results.md`](../../labs/139-drill-intervals-and-stacks-in-python/results.md).

### 1. Intervals, and the first question: closed or half-open?

An **interval** is a stretch with a start and an end: a shift from 08:00 to 14:00, a stay from 3 to 5 May, an order from the moment it was bought to the moment it was delivered. In Python an interval is a tuple, `(start, end)`, with start ≤ end. The ends can be numbers, dates, or times written as texts like `"08:00"`: such texts have a fixed width and leading zeros, so they sort in time order, and every function on this page works on them unchanged.

Before any code, ask the question that changes the answer: **does the end belong to the interval?**

- A **closed interval**, written **[start, end]**, contains both ends. Two closed intervals that touch, [1, 3] and [3, 5], share the point 3: they overlap. They overlap when `a.start <= b.end and b.start <= a.end`, read "each one starts before or when the other one ends". 'Sessions, streaks and overlaps' treated sessions this way: a session is open at its first click and at its last.
- A **half-open interval**, written **[start, end)**, contains its start but not its end. A meeting from 9:00 to 10:00 and one from 10:00 to 11:00 do not overlap: one room is enough. They overlap when `a.start < b.end and b.start < a.end`, with strict signs. 'Drill: model five businesses' stored stays this way, so that a guest who leaves on 5 May and a guest who arrives on 5 May are not a double booking.

Picture a ruler: a closed interval colors both marks at its ends; a half-open one colors its first mark and stops right before the last one.

**What this page decides, and says out loud** (in an interview, say it before coding):

| Task | Rule | Why |
|---|---|---|
| merge, insert, intersect | closed: touching intervals merge, `[1, 3]` and `[3, 5]` become `[1, 5]`; `[1, 3]` and `[3, 4]` share the point 3 | the usual statement of these puzzles (LeetCode, the best-known site of interview puzzles, counts `[1, 4]` and `[4, 5]` as overlapping in *Merge Intervals*), and it gives no hole of zero length between two shifts |
| meeting rooms, orders on the way | half-open: a meeting that ends at 10 frees the room for one that starts at 10 | a room or a desk is free again at the moment the last person leaves |

Neither rule is "right"; the wrong one is the one you did not say. Leo's shifts are a good test: Bruno works until 19:00 and Carla starts at 19:00. For "was the chat covered?", touching shifts leave no hole (closed: merge them). For "how many desks?", Bruno's desk is free for Carla (half-open: one desk is enough at 19:00).

**Two more questions to ask:** are the intervals sorted already (then a sort can be skipped), and can an interval be empty (start = end: a closed interval of one point, a half-open interval of nothing)?

### 2. Merging overlapping intervals: sort, then one sweep

**The task** (LeetCode 56, *Merge Intervals*): replace every group of intervals that overlap by one interval that covers them all. `[(1, 3), (2, 6), (8, 10), (15, 18)]` becomes `[(1, 6), (8, 10), (15, 18)]`.

**The brute force** compares every pair, merges the pairs that overlap, and repeats until nothing changes: O(n²) comparisons per round, and several rounds. Say it, then improve it.

**The idea: sort by start.** After sorting, an interval can only overlap the group that is being built right now, never an older group: every older group ended before the current group started, and every later interval starts even later. So one walk from left to right, a **sweep**, is enough:

```python
def merge_intervals(intervals):
    merged = []
    for start, end in sorted(intervals):  # tuples sort by start first
        if merged and start <= merged[-1][1]:  # overlaps or touches the last group
            merged[-1] = (merged[-1][0], max(merged[-1][1], end))  # stretch the group
        else:
            merged.append((start, end))  # starts after everything so far ended
    return merged
```

`merged[-1]` is the last item of the list, the group being built. Two details decide whether it is right:

- **`<=`, not `<`:** this is the closed rule of part 1. With `<`, `(1, 3)` and `(3, 5)` would stay apart.
- **`max(...)`, not `end`:** a long interval can swallow short ones. In `[(1, 10), (2, 3), (5, 6)]`, the group (1, 10) meets (2, 3); setting its end to 3 would lose the 10, and (5, 6) would then start a new group: `[(1, 3), (5, 6)]` instead of `[(1, 10)]`. 'Sessions, streaks and overlaps' met the same trap in SQL and used the latest end of all earlier rows, the "reach".

**Worked example, `[(8, 10), (1, 3), (2, 6), (15, 18), (6, 7)]`.** Sorted: (1, 3), (2, 6), (6, 7), (8, 10), (15, 18). Start with (1, 3). (2, 6): 2 ≤ 3, stretch to (1, 6). (6, 7): 6 ≤ 6, it touches, stretch to (1, 7). (8, 10): 8 > 7, a new group. (15, 18): 15 > 10, a new group. Answer: `[(1, 7), (8, 10), (15, 18)]`.

**Complexity, said out loud:** "Sorting is O(n log n), the sweep is O(n), so O(n log n) in all; the answer takes O(n) memory, and `sorted()` makes a sorted copy, also O(n). If the input arrives sorted, the sweep alone is O(n)." Use `sorted(intervals)`, not `intervals.sort()`: the caller's list should not change behind their back (a trap of 'Python traps that interviewers love'; the test checks it).

**How much of the time is the sort?** On 1,000,000 random intervals, `sorted()` alone took **731.6 ms** and the whole merge **1,492.6 ms**: the sort was about half (49% to 61% in three runs). The rest is the Python loop, which touches each interval once. And sorted input is cheap: Python's sort "can take advantage of any ordering already present in a dataset" (its documentation), so merging the shop's 96,476 orders, which the query returned sorted by purchase time, took only **28.7 ms**: 0.3 µs per interval (µs, a microsecond, is a millionth of a second), against 1.5 µs per interval for the million random ones.

**Insert one interval** (LeetCode 57, *Insert Interval*): the list is sorted and has no overlaps (what merge returns), and one new interval comes in. Sorting again would cost O(n log n). Three phases in one pass cost O(n):

1. Copy the intervals that end **before** the new one starts (`end < new_start`: strict, because a touching one must merge).
2. Melt into the new interval every interval that starts **at or before** its end: the new start becomes the smaller start, the new end the larger end.
3. Copy the rest.

Worked: `[(1, 2), (3, 5), (6, 7), (8, 10), (12, 16)]` with (4, 8): phase 1 copies (1, 2); phase 2 melts (3, 5), (6, 7) and (8, 10) into (3, 10) (8 ≤ 8: touching counts); phase 3 copies (12, 16). Answer `[(1, 2), (3, 10), (12, 16)]`. A binary search (`bisect`, from 'Drill: binary search without mistakes') finds phase 1's end in O(log n), but building the new list still costs O(n), so it does not change the answer. Leo adds Fabio from 05:00 to 09:00 to Sunday's merged cover `[("00:00", "06:00"), ("08:00", "23:00")]`, and the hole is gone: `[("00:00", "23:00")]`.

**The holes.** Once intervals are merged, the holes are the stretches from one group's end to the next group's start. Leo's Sunday (made-up shifts: Davi 00:00 to 06:00, Ana 08:00 to 14:00, Eva 12:30 to 15:00, Bruno 13:00 to 19:00, Carla 19:00 to 23:00) merges into 00:00 to 06:00 and 08:00 to 23:00, so nobody covered the chat from **06:00 to 08:00** and from **23:00 to 24:00**. That is his missing Sunday morning.

**On the shop's real orders.** Each delivered order is an interval from purchase to delivery (96,476 orders, read from the database in a read-only transaction). Merged, they form only **3 stretches** with at least one order on the way, separated by two holes: from 15 December 2016, 13:35, to 23 December 2016, 23:16 (8 days and 10 hours), and from 28 December 2016 to 5 January 2017 (7 days and 20 hours), in the shop's first months. From 5 January 2017 on, some order was always on its way.

### 3. How many at the same moment: the sweep line

**The task** (LeetCode 253, *Meeting Rooms II*): given meetings, how many rooms are needed? That is the largest number of meetings going on at the same moment. Leo's version: how many desks at the busiest moment.

**The sweep line.** Picture a vertical line moving from left to right over a time axis, stopping at every start and every end: at a start one more interval is open, at an end one fewer. 'Sessions, streaks and overlaps' used the same idea with a door counter in SQL. In Python:

1. Turn each interval into two **events**: `(start, +1)` and `(end, -1)`.
2. Sort the events by time.
3. Walk through them, adding up the changes in a running count; the largest value the count reaches is the answer.

```python
def min_rooms(meetings):
    events = []
    for start, end in meetings:
        events.append((start, +1))
        events.append((end, -1))
    events.sort()  # by time; at the same time (t, -1) comes before (t, +1)
    busy = rooms = 0
    for _, change in events:
        busy += change
        rooms = max(rooms, busy)
    return rooms
```

**The tie at the same moment is the half-open rule.** Tuples compare item by item, so `(10, -1)` sorts before `(10, +1)`: at 10:00 the meeting that ends is counted out before the one that starts is counted in, and `[(9, 10), (10, 11)]` needs **1** room. For closed intervals, where touching means overlapping, the starts must come first at a tie: 'Sessions, streaks and overlaps' sorted with `ORDER BY t, change DESC`, and its Python check uses a 0 for starts and a 1 for ends. Say which one you chose, and why.

**Worked example, `[(0, 30), (5, 10), (15, 20)]`.** Events sorted: (0, +1) → 1, (5, +1) → 2, (10, −1) → 1, (15, +1) → 2, (20, −1) → 1, (30, −1) → 0. The largest count is **2**. Leo's Sunday needs **3** desks: from 13:00 to 14:00, Ana, Eva and Bruno are all on shift.

**Two other ways, same cost.** (a) Sort the starts and the ends as two separate lists, and walk with two pointers: at each step take the earlier of the next start and the next end (an end first at a tie, for half-open). (b) Sort the meetings by start and keep a **min-heap** (a structure that keeps its smallest item on top, Python's `heapq`) of the end times of the rooms in use: before each meeting, if the earliest end is at or before its start, that room is free again (pop it); then push its end. The heap's largest size is the answer (it never shrinks, because at most one room is freed per meeting and one is taken). All three are O(n log n) time (the sort; each heap step is O(log n)) and O(n) memory.

**The brute force** counts, for every start, the intervals open at that moment (the peak is always reached at a start, because the count only grows there): n starts times n intervals, O(n²).

**On the shop's real orders:** the most orders on the way at the same moment, bought and not yet delivered (half-open: an order delivered at 10:00 is no longer on the way at 10:00), was **4,571**, first reached on **4 December 2017 at 17:51:29**, ten days after Black Friday (24 November 2017, the shop's best day, part 7). The same sweep written in SQL (a running `sum()` over the +1 and −1 changes, ordered by time and then by the change, so that −1 comes first) gave the same 4,571 at the same second. The Python sweep over all 96,476 orders took **134.2 ms**. On the first orders, the brute force against the sweep:

| Orders | Brute force, O(n²) | Sweep, O(n log n) |
|---|---|---|
| 1,000 | 81.3 ms | 0.92 ms |
| 2,000 | 245.9 ms | 1.49 ms |
| 4,000 | 1,009.4 ms | 3.09 ms |

Four times the orders made the brute force 12.4 times slower: k = log(12.4) ÷ log(4) = **1.82** (2.08 and 1.93 in two more runs): quadratic. The sweep grew about as fast as the orders. At 96,476 orders the brute force would compare about 9.3 billion pairs; we did not wait for it.

### 4. The common parts of two lists: two pointers

**The task** (LeetCode 986, *Interval List Intersections*): two lists of closed intervals, each sorted and without overlaps inside the list; return the stretches covered by both. Leo's version: Ana is free for training from 09:00 to 11:00 and from 15:00 to 17:00, Bruno from 10:00 to 12:00 and from 16:30 to 18:00; when are both free?

**The rule for one pair.** The common part of two intervals runs from the **later start** to the **earlier end**: `start = max(a.start, b.start)`, `end = min(a.end, b.end)`. If start ≤ end, they share that stretch (with closed intervals, a single shared point counts: (5, 5)); otherwise they share nothing.

**Which pointer moves.** Keep one pointer i in list a and one pointer j in list b. After comparing a[i] and b[j], move the pointer of the interval that **ends first**. Why it is safe: say a[i] ends first. Every later interval of b starts after b[j] ends (no overlaps inside b), and b[j] ends at or after a[i]'s end, so no later interval of b can meet a[i]. a[i] is finished. b[j] may still meet the next interval of a, so it stays.

**Worked example, Leo's agents.** (09:00, 11:00) against (10:00, 12:00): from max = 10:00 to min = 11:00, keep it; Ana's interval ends first, move i. (15:00, 17:00) against (10:00, 12:00): from 15:00 to 12:00 is empty; Bruno's ends first, move j. (15:00, 17:00) against (16:30, 18:00): from 16:30 to 17:00, keep it. Answer: **10:00 to 11:00 and 16:30 to 17:00**.

**Complexity:** each step moves one pointer forward, so at most m + n steps: **O(m + n)** time, O(1) extra space besides the answer. No sort: the lists arrive sorted. The same walk merges two sorted lists (part 5) and joins two sorted tables (the sort-merge join of 'pandas, Polars and DuckDB').

**A cousin: free time of a whole team** (LeetCode 759, *Employee Free Time*): merge everyone's busy intervals (part 2), and the holes between the groups are the times when everyone is free.

### 5. The cousins: sessions, holes in a sequence, rotations, sorted lists

Interviewers who ask for intervals often ask one of these next. Each is a few lines; the file has them ready, with tests.

**Sessions in Python.** A **session** is one visit: a run of moments of one person with no silence longer than a chosen gap (30 minutes is the usual choice, 'Sessions, streaks and overlaps'). It is merge with each moment as a tiny interval: sort the moments; if a moment comes at most `gap` after the end of the current session, stretch the session; otherwise start a new one. One customer's chat messages at minutes 600, 605, 650, 652, 720 and 721 of the day, with a gap of 30, make three sessions: (600, 605), (650, 652), (720, 721). O(n log n) with the sort, O(n) if the moments arrive sorted, and a stream of moments can be cut into sessions one at a time, as a generator, with memory for one session.

**Holes in a sequence.** Ticket numbers 1001, 1002, 1003, 1007, 1008, 1012: which are missing from 1001 to 1012? Walk with `expected`, the smallest number not seen yet: a number bigger than `expected` means everything from `expected` up to that number minus one is missing; then `expected` becomes the number plus one (with `max`, so that a repeated number does not move it back). At the end, anything from `expected` up to the last allowed number is missing too. Answer: 1004 to 1006 and 1009 to 1011. O(n) for sorted input. On the shop's real orders, with each date turned into a whole number of days (`date.toordinal()`), the days from 4 September 2016 to 17 October 2018 are 774, of which **634 have an order and 140 have none, in 16 runs**; the longest run is 61 days, from 23 October to 22 December 2016. 'Time, dates and missing days' found the same 140 empty days with a date spine in SQL.

**Rotating a text.** Turning `"abcdef"` two places to the right gives `"efabcd"`: the last k characters move to the front. In Python, `text[n - k:] + text[:n - k]` with `k %= n` (the remainder after dividing by the length n), so that k = 8 on six letters is the same as k = 2, and a negative k turns left. O(n) time and memory: Python texts cannot change, so a new one is built. For a list that must be turned **in place** (with O(1) extra memory), reverse the whole list, then reverse the first k items and the rest separately. **Is b a rotation of a?** Every rotation of a is a piece of a + a: `"waterbottlewaterbottle"` contains `"erbottlewat"`. So check that the lengths are equal (without that check, `"aaa"` would pass as a rotation of `"aa"`, because `"aaaa"` contains it) and that b is in a + a. O(n) memory for a + a; Python's `in` on texts is fast in practice, and since Python 3.10 it "sometimes" switches to the Two-Way algorithm "to avoid quadratic behavior on long strings" (its release notes).

**Merging sorted lists.** Two sorted lists become one with two pointers: take the smaller front value, move that pointer, and at the end add what is left of the other list. At a tie, take from the first list, so that equal values keep their order (a **stable** merge). O(m + n). For k lists, `heapq.merge(*lists)` keeps the k front values in a heap: O(N log k) for N values in all, which is what the external sort of 'Files bigger than memory' used for its 77 runs. Its documentation "assumes that each of the input streams is already sorted": merge does not sort.

### 6. Stacks: brackets that close in the right order

A **stack** is a pile: you put things on top (**push**) and take them from the top (**pop**). The last thing put on is the first to come off, which is called **last in, first out** (LIFO). Think of a pile of plates. A Python list is a stack: `append(x)` pushes and `pop()` (with no position) takes the last item, both **amortized O(1)** (on average one step each, as 'Drill: count things with Python' explained). The Python tutorial says the same: "the last element added is the first element retrieved ('last-in, first-out')". Do not use `pop(0)`: it moves every other item, O(n).

**The task** (LeetCode 20, *Valid Parentheses*): is every bracket `(`, `[`, `{` closed by its partner, in the right order? Brackets nest like boxes in boxes: the box opened last must be closed first. A stack holds exactly that: the openers still waiting, the newest on top.

```python
PAIRS = {")": "(", "]": "[", "}": "{"}  # each closer and the opener it must close
OPENERS = set(PAIRS.values())


def is_balanced(text):
    stack = []
    for ch in text:
        if ch in OPENERS:
            stack.append(ch)
        elif ch in PAIRS:
            top = stack.pop() if stack else None  # the newest opener, or None
            if top != PAIRS[ch]:
                return False
    return not stack  # nothing may be left waiting
```

**Three ways to fail, three checks:** a closer with nothing open (`"}"`: the stack is empty, and popping an empty list would raise an `IndexError`, Python's error for a position that does not exist, so check first); a closer that is not the partner of the newest opener (`"(]"`, and `"([)]"`, where the partners exist but the order is wrong); an opener never closed (`"(("`: the stack is not empty at the end).

**Worked example, `"f(a[1], {b})"`.** `(` push → `(`; `[` push → `( [`; `]` pops `[`, its partner; `{` push → `( {`; `}` pops `{`; `)` pops `(`. The stack is empty: **balanced**. `"([)]"`: push `(`, push `[`; then `)` pops `[`, which is not its partner: **False** at once.

**Why a counter is not enough.** For one kind of bracket, a counter works: +1 for `(`, −1 for `)`, never below zero, zero at the end. With three kinds, `"([)]"` has two openers and two closers of matching kinds, never goes below zero, and ends at zero, yet it is wrong: only a stack remembers **which** bracket is waiting.

**Complexity:** O(n) time, each character pushed and popped at most once; O(n) memory in the worst case (a text of only openers).

**The brute force** deletes every `()`, `[]` and `{}` until nothing changes: balanced if nothing is left. Each pass is O(n), and a deeply nested text loses only its innermost pair or two per pass, so the number of passes grows with n: O(n²). Measured on nested texts like `([{([{...}])}])`:

| Characters | Delete pairs, O(n²) | Stack, O(n) |
|---|---|---|
| 4,000 | 9.17 ms | 0.33 ms |
| 8,000 | 35.90 ms | 0.47 ms |
| 16,000 | 152.54 ms | 0.95 ms |

Four times the text made the delete-pairs check 16.6 times slower: k = log(16.6) ÷ log(4) = **2.03**. The stack checked a text of 1,000,006 characters in **69.3 ms**.

**Brackets inside quoted text.** The assistant's reply `{"note": "we are sorry :)", "refund": true}` is perfectly good JSON (the text format of objects with braces and quoted texts, 'Structured output'), but `is_balanced` says False: it sees the `)` inside the quoted text and finds `{` on top. For JSON, a check must skip everything between quotes, and know that `\"` inside quotes is a quote character, not the end of the text. `missing_closers()` in the practice file does this, and returns what a reply still owes: `{"order_id": "OR-12345", "items": [1, 2` owes `]}`, the closers of the open brackets, newest first; a reply cut inside quoted text owes a `"` first; a wrong closer returns None (broken, not only cut). This is what Leo asked for: a cut-off reply is caught by its owed closers. Two warnings. To check that a text **is** valid JSON, use `json.loads`, which knows the whole grammar. And do not "repair" a cut reply by adding the owed closers: `{"a": 1,` plus `}` is still broken, and 'Structured output' warned never to fix JSON with clever string changes that could change its meaning. Check `finish_reason`, and ask again.

### 7. The monotonic stack: how long until something bigger?

**The task** (LeetCode 739, *Daily Temperatures*, also called "next greater element"): for each day, how many days until a strictly bigger value? 0 if none comes. Daily sales `[120, 90, 95, 130, 80, 85, 140]` give `[3, 1, 1, 3, 1, 1, 0]`: after the day of 120, the first bigger day (130) comes 3 days later.

**The brute force:** for each day, walk right to the first bigger day. On a list that only goes down, nobody ever finds a bigger day, and every walk goes to the end: n × (n − 1) ÷ 2 steps, O(n²).

**The idea: a stack of days still waiting.** Walk through the days once. Keep on a stack the positions of the days that have not yet seen a bigger day. Their values go **down** from bottom to top (a day bigger than the one below it would have popped that smaller day when it arrived), so the stack is a **monotonic stack** (its values only go one way). When a new day comes, every waiting day on top that is smaller has found its answer: pop it and write the distance. Then push the new day.

```python
def days_until_bigger(values):
    answer = [0] * len(values)
    stack = []  # positions waiting for a bigger value; their values go down
    for i, value in enumerate(values):
        while stack and values[stack[-1]] < value:
            j = stack.pop()
            answer[j] = i - j  # day j waited i - j days
        stack.append(i)
    return answer
```

**Worked example.** Day 0 (120): push → [0]. Day 1 (90): not bigger than 120, push → [0, 1]. Day 2 (95): bigger than 90: pop 1, answer[1] = 1; not bigger than 120; push → [0, 2]. Day 3 (130): pop 2 (answer[2] = 1), pop 0 (answer[0] = 3); push → [3]. Day 4 (80): push → [3, 4]. Day 5 (85): pop 4 (answer[4] = 1); push → [3, 5]. Day 6 (140): pop 5 (answer[5] = 1), pop 3 (answer[3] = 3); push → [6]. Day 6 is left on the stack: never beaten, 0.

**Why a `while` inside a `for` is still O(n).** Count the work per position, not per loop: each position is pushed once and popped at most once, so all the pops of the whole run add up to at most n. That is **amortized** analysis (the cost of the expensive steps, spread over all steps). O(n) time, O(n) memory.

**Measured, worst case and usual case:**

| Values | Two loops | Stack |
|---|---|---|
| 1,000 only going down | 15.24 ms | 0.08 ms |
| 4,000 only going down | 239.48 ms (k = 1.99) | 0.48 ms |
| 1,000 random, 0 to 999 | 0.62 ms | 0.21 ms |
| 4,000 random, 0 to 999 | 2.05 ms (k = 0.87) | 0.66 ms |

On random values the two loops look linear: a bigger day usually comes after a few steps. Only the list that goes down shows their O(n²). That is the difference between the **average case** and the **worst case** of 'How fast is your code?': test the worst case, and say both. The stack did a million random values in **169.3 ms**.

**On the shop's real days.** The revenue of each day (the payments of the orders bought that day), on a date spine of 774 calendar days with 0 for the days without orders: the best day was **24 November 2017** (Black Friday) with **179,200.03 BRL** (Brazilian reais), never beaten. The longest wait: **27 November 2017** (56,966.28 BRL) waited **161 days** for a bigger day, 7 May 2018 (62,568.25 BRL). 19 days were never beaten by any later day.

**A relative: the min-stack** (LeetCode 155, *Min Stack*): a stack that also says its smallest value in O(1). Push pairs (value, the smallest value so far) instead of values; the top pair always holds the current minimum.

### Key terms

| Term | Meaning |
|---|---|
| **Interval** | A stretch with a start and an end, such as a shift from 08:00 to 14:00, written as a tuple `(start, end)` |
| **Closed interval** | `[start, end]`: both ends belong to it; two closed intervals that touch share a point and overlap |
| **Half-open interval** | `[start, end)`: the start belongs to it, the end does not; back-to-back intervals do not overlap |
| **Merge intervals** | Replacing every group of overlapping intervals by one that covers them all: sort by start, then one sweep, O(n log n) |
| **Insert interval** | Adding one interval to a sorted list without overlaps, melting the ones it meets: O(n), no new sort |
| **Sweep line** | Walking once through events sorted by time (a start +1, an end −1), keeping a running count of what is open |
| **Meeting rooms** | The largest number of intervals open at the same moment: how many rooms, desks or servers are needed |
| **Interval intersection** | The stretches covered by both of two sorted lists, found with two pointers in O(m + n) |
| **Two pointers** | Two positions that walk through lists, each only forward; here, the one whose interval ends first moves |
| **Sessionization** | Cutting a stream of moments into visits: a new one starts after more than a chosen silence |
| **Missing ranges** | The runs of numbers absent from a sorted sequence between two bounds |
| **Rotation (of a text)** | Moving the last k characters to the front; b is a rotation of a when they have the same length and b is in a + a |
| **Stack** | A pile with last in, first out: push on top, pop from the top; a Python list with `append` and `pop()` |
| **Balanced brackets** | Every opener closed by its partner, the one opened last closed first; checked with a stack in O(n) |
| **Monotonic stack** | A stack whose values only go one way from bottom to top; finds the next bigger value for every position in O(n) |
| **Amortized cost** | The cost of the rare expensive steps spread over all steps: each item pushed once and popped at most once gives O(n) in all |
| **Average case, worst case** | The cost on usual inputs against the cost on the worst input of a size; two loops are near linear on random values, quadratic on values that only go down |

### Common mistakes

- Coding before saying whether the ends belong to the interval; then `[1, 3]` and `[3, 5]` come out merged or not by accident.
- Merging without sorting first, or sorting by end instead of start.
- Setting the end of the group to the new interval's end instead of `max(...)`: a long interval loses its end to a short one inside it.
- Sorting the caller's list in place with `intervals.sort()` when the function should only return an answer.
- Sorting again to insert one interval into a sorted list: O(n log n) where three phases cost O(n).
- In the sweep, putting the starts before the ends at a tie for half-open meetings (back-to-back meetings then need two rooms), or the other way round for closed intervals.
- Counting overlaps with two loops over all pairs, O(n²), and calling it fine because it works on the example.
- In the intersection, moving both pointers, or the one that ends later: common parts are lost.
- Popping from an empty stack: a closer with nothing open raises `IndexError` instead of returning False.
- Checking brackets with a counter when there are several kinds: `"([)]"` passes.
- Forgetting the final check `return not stack`: `"(("` passes.
- Checking JSON brackets without skipping quoted text, or "repairing" a cut reply by adding the owed closers.
- Calling the monotonic stack O(n²) because of the `while` inside the `for`; or testing the two loops only on random values, where their worst case never shows.

### Read more

- Python documentation, [*Sorting Techniques*](https://docs.python.org/3/howto/sorting.html): sorting by keys and tuples, stability, and why sorted input sorts fast.
- Python documentation, [*Data Structures*](https://docs.python.org/3/tutorial/datastructures.html), section "Using Lists as Stacks".
- Python documentation, [*heapq*](https://docs.python.org/3/library/heapq.html): the heap for meeting rooms, and `heapq.merge` for many sorted lists.
- Wikipedia, [*Stack (abstract data type)*](https://en.wikipedia.org/wiki/Stack_(abstract_data_type)) and [*Sweep line algorithm*](https://en.wikipedia.org/wiki/Sweep_line_algorithm).
- PostgreSQL documentation, [*Range Types*](https://www.postgresql.org/docs/current/rangetypes.html): intervals as one value, with inclusive `[` and exclusive `)` bounds, and the `&&` operator for "overlaps".
- On LeetCode (search by name): *Merge Intervals* (56), *Insert Interval* (57), *Meeting Rooms II* (253), *Interval List Intersections* (986), *Employee Free Time* (759), *Valid Parentheses* (20), *Daily Temperatures* (739), *Next Greater Element I* (496), *Min Stack* (155), *Rotate String* (796), *Missing Ranges* (163).

## Practice

Everything runs in one **terminal** (the text window where you type commands), in the project folder: `cd ~/orbit`. No graphics card is needed, and the star schema of this phase is not needed either. The timing script in step 4 reads the shop's database `orbit` in a **read-only transaction** (the database refuses any change in it), so it changes nothing; without the database it skips the parts with real orders.

This is a drill: you write the key lines yourself, against the clock. The task is the file [`gym/139-drill-intervals-and-stacks-in-python/task.py`](../../gym/139-drill-intervals-and-stacks-in-python/task.py), with five gaps marked `# YOUR CODE`, and its tests are in [`test_task.py`](../../gym/139-drill-intervals-and-stacks-in-python/test_task.py) next to it. The ready parts of the file: `insert_interval` and `uncovered` (built on your merge), the cousins of theory part 5 (`sessionize`, `missing_ranges`, `rotate`, `is_rotation`, `merge_sorted`), `missing_closers` for replies cut off in the middle, and `main()` with Leo's made-up Sunday. The solution is in [Answers: practice](#answers-practice); try for the full time before you look.

### 1. Say the rules first (1 min)

Before you type, say out loud, as in an interview: "merge and intersect treat intervals as closed, so touching ones merge; rooms treat them as half-open, so back-to-back meetings share a room; the lists for intersect are sorted and have no overlaps inside; the brackets are `()`, `[]` and `{}`, and other characters are ignored." Then name the complexity you are aiming for: O(n log n) for merge and rooms, O(m + n) for intersect, O(n) for the two stacks.

### 2. Three interval gaps, against the clock (5 min)

Set a timer for five minutes. The gaps, each with its hint in the file:

1. `merge_intervals(intervals)`: sort, then one sweep (about 5 lines, theory part 2).
2. `min_rooms(meetings)`: +1 and −1 events, sorted, and a running count (about 9 lines, theory part 3).
3. `intersect(a, b)`: two pointers; the later start, the earlier end, and move the one that ends first (about 10 lines, theory part 4).

Run the tests of one gap at a time (`-k merge` runs only the tests whose name contains "merge"):

```bash
uv run pytest gym/139-drill-intervals-and-stacks-in-python -k merge
uv run pytest gym/139-drill-intervals-and-stacks-in-python -k rooms
uv run pytest gym/139-drill-intervals-and-stacks-in-python -k intersect
```

Besides hand-made cases with messages that name the edge you missed (touching intervals, a long interval that swallows short ones, back-to-back meetings), each gap is compared with a slow version on 3,000 random lists: merge and intersect against a version that marks every covered point on a grid of half steps, rooms against a count at every moment. Your merge is also compared with the product's `merge_intervals` from 'Sessions, streaks and overlaps' (in `src/orbit/data/sessions.py`).

### 3. Two stack gaps (3 min)

4. `is_balanced(text)`: push the openers; a closer must find its partner on top (about 8 lines, theory part 6).
5. `days_until_bigger(values)`: the monotonic stack (about 6 lines, theory part 7).

```bash
uv run pytest gym/139-drill-intervals-and-stacks-in-python
```

Before you write anything: `11 failed, 4 passed` (the four that pass test the ready code: `insert_interval`, the cousins, `missing_closers`, and a check that merge does not change its input, which an empty answer passes too). When all your lines are right: `15 passed`. `is_balanced` is compared with the slow delete-pairs check on 5,000 random texts, and `days_until_bigger` with two loops on 3,000 random lists.

### 4. Leo's Sunday, and the timings (1 min)

Run the whole file:

```bash
uv run python gym/139-drill-intervals-and-stacks-in-python/task.py
```

With your lines filled in:

```
Leo's Sunday: Davi 00:00-06:00, Ana 08:00-14:00, Eva 12:30-15:00, Bruno 13:00-19:00, Carla 19:00-23:00
  covered (merged):  [('00:00', '06:00'), ('08:00', '23:00')]
  nobody on chat:    [('06:00', '08:00'), ('23:00', '24:00')]
  desks needed:      3
  with Fabio 05:00-09:00 inserted: [('00:00', '23:00')]
  Ana and Bruno both free for training: [('10:00', '11:00'), ('16:30', '17:00')]
cousins
  one customer's chat messages (minute of the day) into sessions, gap 30: [(600, 605), (650, 652), (720, 721)]
  ticket numbers missing from 1001 to 1012: [(1004, 1006), (1009, 1011)]
  rotate('abcdef', 2) = 'efabcd'; is_rotation('waterbottle', 'erbottlewat') = True
  merge_sorted([1, 4, 9], [2, 3, 10]) = [1, 2, 3, 4, 9, 10]
the assistant's replies
  {"order_id": "OR-12345", "items": [1, 2]}      balanced: True  owes: ''
  {"order_id": "OR-12345", "items": [1, 2        balanced: False owes: ']}'
  {"note": "we are sorry :)", "refund": true}    balanced: False owes: ''
  Refund (if paid] soon                          balanced: False owes: None
days until a bigger day, for [120, 90, 95, 130, 80, 85, 140]: [3, 1, 1, 3, 1, 1, 0]
```

Read the replies as Leo would: the first is complete; the second was cut off and owes `]}` (catch it, ask again); the third is good JSON that the simple bracket check gets wrong because of the `)` inside quoted text; the fourth has a wrong closer, so it is broken, not only cut.

Now the timings. [`time_intervals_and_stacks.py`](../../labs/139-drill-intervals-and-stacks-in-python/time_intervals_and_stacks.py) has its own finished functions, so it works before you fill your gaps. Every time is a **median** (the middle value after sorting) of several runs, because other programs share this server. It takes about 45 seconds:

```bash
uv run python labs/139-drill-intervals-and-stacks-in-python/time_intervals_and_stacks.py
```

Ours (the full output is in [`results.md`](../../labs/139-drill-intervals-and-stacks-in-python/results.md)):

```
1. Orders on the way: 96,476 delivered orders, from purchase to delivery
   most on the way at once (Python sweep): 4,571, first at 2017-12-04 17:51:29
   the same sweep in SQL:                  4,571, first at 2017-12-04 17:51:29
   merged into 3 stretch(es) with at least one order on the way;
     nothing on the way from 2016-12-15 13:35:55 to 2016-12-23 23:16:47 (8 days, 9:40:52)
     nothing on the way from 2016-12-28 15:54:44 to 2017-01-05 11:56:06 (7 days, 20:01:22)
   sweep of all orders     134.17 ms; merge of all orders      28.67 ms
   sweep against the slow way (every start against every order), median of 3 runs:
     n = 1,000: slow      81.30 ms   sweep     923.93 µs   peak 456
     n = 2,000: slow     245.90 ms   sweep       1.49 ms   peak 837
     n = 4,000: slow    1009.43 ms   sweep       3.09 ms   peak 996
   exponent from 1,000 to 4,000: slow k = 1.82, sweep k = 0.87
2. merge_intervals on 1,000,000 random intervals (median of 5 runs)
   sorted() alone                  731.55 ms
   merge_intervals (sort + sweep)    1492.55 ms  -> 366,198 intervals
   the sort is 49% of the time
3. Balanced brackets, nested texts like '([{([{...}])}])' (median of 5 runs)
   n = 4,000: delete pairs       9.17 ms   stack     328.66 µs
   n = 8,000: delete pairs      35.90 ms   stack     471.35 µs
   n = 16,000: delete pairs     152.54 ms   stack     950.82 µs
   exponent from 4,000 to 16,000: delete pairs k = 2.03, stack k = 0.77
   stack on 1,000,006 characters:      69.30 ms (balanced: True)
4. Days until a bigger value (median of 3 runs)
   only going down (worst case of two loops):
     n = 1,000: two loops      15.24 ms   stack      75.72 µs
     n = 2,000: two loops      63.34 ms   stack     160.85 µs
     n = 4,000: two loops     239.48 ms   stack     480.34 µs
     exponent from 1,000 to 4,000: two loops k = 1.99, stack k = 1.33
   random values 0 to 999:
     n = 1,000: two loops     617.73 µs   stack     206.95 µs
     n = 2,000: two loops     974.09 µs   stack     335.98 µs
     n = 4,000: two loops       2.05 ms   stack     663.75 µs
     exponent from 1,000 to 4,000: two loops k = 0.87, stack k = 0.84
   stack on 1,000,000 random values:     169.31 ms
5. The shop's days: revenue per day on a spine of 774 calendar days
   the best day: 2017-11-24, 179,200.03 BRL, never beaten (wait 0)
   the longest wait: 2017-11-27 (56,966.28 BRL) waited 161 days for a bigger one, 2018-05-07 (62,568.25 BRL)
   days never beaten later (wait 0): 19
   from 2016-09-04 to 2018-10-17: 774 days, 634 with orders, 140 without, in 16 runs
     no order from 2016-10-23 to 2016-12-22 (61 days)
     no order from 2016-09-16 to 2016-10-01 (16 days)
     no order from 2016-12-24 to 2017-01-04 (12 days)
```

We ran it three times: the counts were the same every time, the times moved by up to about half for the shortest calls, and every comparison kept its order. Yours will differ. What to look at:

- **Part 1:** the sweep and the SQL agree to the second; the brute force grows with the square (k between 1.8 and 2.1 in three runs). The exponents of the fast ways, measured on times of a few milliseconds, move a lot between runs (0.87 to 1.28 for the sweep): fixed costs and noise weigh more than the work at that size, as 'How fast is your code?' warned.
- **Part 2:** the sort is about half of a merge.
- **Part 3:** the slow bracket check is quadratic (k = 2.03); the stack handles a million characters in a fraction of a second.
- **Part 4:** the two loops are quadratic only on the list that goes down.
- **Part 5:** real questions on real days, answered by the same two functions.

### What you built

- `merge_intervals`, `min_rooms` and `intersect`, with `insert_interval` and `uncovered` on top: [`gym/139-drill-intervals-and-stacks-in-python/task.py`](../../gym/139-drill-intervals-and-stacks-in-python/task.py)
- `is_balanced` and `days_until_bigger`, two stacks, and `missing_closers` for cut-off replies
- Tests against slow, clearly right versions and against the product's merge: [`test_task.py`](../../gym/139-drill-intervals-and-stacks-in-python/test_task.py)
- The timings on the shop's real orders and days: [`labs/139-drill-intervals-and-stacks-in-python/time_intervals_and_stacks.py`](../../labs/139-drill-intervals-and-stacks-in-python/time_intervals_and_stacks.py)
- An answer for Leo: on his Sunday nobody covered the chat from 06:00 to 08:00 and from 23:00 to 24:00; three desks are needed (13:00 to 14:00); Ana and Bruno are both free from 10:00 to 11:00 and from 16:30 to 17:00; and a cut-off reply is caught by the closers it still owes.

## Quiz after

These questions are about what you built and saw. Write your answer on the **Your answer** line under each question. Answer all 10 first, and only then check them in [Answers: quiz after](#answers-quiz-after) at the end of this page.

Reminder: an **interval** is a stretch `(start, end)`; **closed** means both ends belong to it, **half-open** means the end does not; a **sweep** walks once through items sorted by time; a **stack** is a pile, last in, first out.

**1.** What does `merge_intervals([(1, 3), (3, 5), (6, 8)])` return, with the page's closed intervals?

- A. `[(1, 8)]`
- B. `[(1, 3), (3, 5), (6, 8)]`
- C. `[(1, 5), (6, 8)]`
- D. `[(1, 5)]`

**Your answer:**

**2.** What is the time complexity of `merge_intervals` on n intervals in any order, and why?

- A. O(n): one sweep
- B. O(n log n): the sort costs O(n log n) and the sweep after it O(n); on 1,000,000 random intervals the sort was about half of the time
- C. O(n²): every interval is compared with every other
- D. O(log n), like binary search

**Your answer:**

**3.** A candidate's merge stretches the group with `merged[-1] = (merged[-1][0], end)` instead of `max(merged[-1][1], end)`. What does it return for `[(1, 10), (2, 3), (5, 6)]`?

- A. `[(1, 10)]`, the right answer
- B. `[(1, 6)]`
- C. `[(1, 3), (5, 6)]`: the long interval lost its end to (2, 3), so (5, 6) started a new group
- D. An error

**Your answer:**

**4.** Why does `min_rooms([(9, 10), (10, 11)])` return 1 and not 2?

- A. Because the second meeting is shorter
- B. The events are tuples: `(10, -1)` sorts before `(10, +1)`, so at 10:00 the room is freed before it is taken again, which is the half-open rule
- C. Because the meetings are given in time order
- D. Because the function counts only the starts

**Your answer:**

**5.** The sweep found at most 4,571 orders on the way at the same moment, on 4 December 2017 at 17:51:29. How did the page make sure of that number?

- A. It trusted the Python sweep, which cannot be wrong
- B. It compared it with Black Friday's revenue
- C. It ran the brute force on all 96,476 orders
- D. The same sweep written in SQL (the language of databases), in the database, gave 4,571 at the same second; and on the first 1,000, 2,000 and 4,000 orders the brute force and the sweep gave the same peaks

**Your answer:**

**6.** On the first orders, the brute force peak took 81.3 ms for 1,000 orders and 1,009.4 ms for 4,000. What does that say?

- A. Four times the orders, 12.4 times the time: k = log(12.4) ÷ log(4) = 1.82, close to 2, quadratic; at 96,476 orders it would compare billions of pairs
- B. It is linear: the time grew with the orders
- C. It is O(n log n), like the sweep
- D. Nothing: the server was busy

**Your answer:**

**7.** In `intersect(a, b)`, a[i] = (15, 17) and b[j] = (10, 12). What happens?

- A. (15, 12) is added
- B. Both pointers move
- C. Nothing is added (the later start, 15, is after the earlier end, 12), and j moves, because b[j] ends first and no later interval of a can meet it
- D. i moves, because a[i] starts later

**Your answer:**

**8.** Why does `is_balanced("([)]")` return False, although each opener has a closer of its kind?

- A. Because the text has an even number of characters
- B. Because `[` is not allowed after `(`
- C. Because the stack is empty at the end
- D. When `)` arrives, the newest opener on top of the stack is `[`, not `(`: the box opened last must be closed first, and a counter of brackets would miss this

**Your answer:**

**9.** `days_until_bigger` has a `while` loop inside its `for` loop. Why is it still O(n)?

- A. Each position is pushed once and popped at most once, so all the pops of the whole run add up to at most n (amortized O(n))
- B. Because the `while` loop runs at most once per day
- C. Because Python optimizes nested loops
- D. It is not: it is O(n²), the same as two loops

**Your answer:**

**10.** For the reply `{"note": "we are sorry :)", "refund": true}`, `is_balanced` said False and `missing_closers` said `''`. Which is right, and what follows?

- A. `is_balanced`: the reply has an unmatched `)`
- B. The reply is complete and valid: the `)` sits inside quoted text, which a JSON check must skip; to check JSON fully use `json.loads`, and never repair a cut reply by adding closers
- C. Neither: the reply is cut off
- D. Both are right, because they check different brackets

**Your answer:**

**Done?** Check yourself in [Answers: quiz after](#answers-quiz-after).

## Interview questions

After this iteration you can answer these. Pick two, say your answer out loud in under 2 minutes, then compare with the [model answers](#answers-interview-questions) at the end of this page. In a coding round, also write the code: the model answers have it.

A few words appear in almost every question:

- **Interval:** a stretch with a start and an end; **closed** if both ends belong to it, **half-open** if the end does not.
- **Sweep:** one walk through items sorted by time, keeping a running state.
- **Two pointers:** two positions, one per list, each moving only forward.
- **Stack:** a pile, last in, first out; a Python list with `append` and `pop()`.
- **Complexity:** how time and memory grow with the size n of the input, in big O.

### Coding round (data engineering, AI and machine learning)

**1. Merge all overlapping intervals in a list. What is the complexity?**

*Ask whether touching intervals merge. Sort by start, sweep, keep the max end. Say O(n log n) and where it comes from.*

**2. Insert a new interval into a sorted list of non-overlapping intervals.**

*No new sort: three phases in one pass. Which comparisons are strict?*

**3. Given meeting times, what is the minimum number of rooms needed?**

*Events +1 and −1, or a heap of end times. What happens at a tie?*

**4. Find the intersection of two sorted lists of intervals.**

*Later start, earlier end; which pointer moves, and why that is safe.*

**5. Check whether the brackets in a text are balanced.**

*A stack; the three ways to fail; why a counter fails with several kinds; brackets inside quotes.*

**6. For each day, how many days until a warmer day (or a bigger value)?**

*Brute force first, then the monotonic stack; why it is O(n).*

**7. Sessionize a list of events in Python: a new session after 30 minutes of silence.**

*The merge pattern on moments; sort per user; streaming.*

**8. Find the gaps in a sequence of numbers (or of dates).**

*One walk with the next expected number; repeats; the tail.*

**9. Rotate a string by k places, and check whether one string is a rotation of another.**

*k modulo n; a + a.*

**10. Merge two sorted lists. And k sorted lists?**

*Two pointers, stable at ties; a heap for k lists.*

### From the question banks

The folder [questions/](../../questions/) holds three lists of interview questions, with an estimate of how often each one is asked: **AI** (AI engineering), **DE** (data engineering) and **ML** (machine learning engineering). The number is the question's number in its list. This iteration prepares you for the questions below. Ask yourself each one. The last column says where on this page the answer is.

| Bank | Question | Where the answer is |
|---|---|---|
| DE 149 · ML 4 | Merge overlapping intervals; insert an interval into a sorted list | [Interview questions 1 and 2](#answers-interview-questions), [Theory, parts 1 and 2](#2-merging-overlapping-intervals-sort-then-one-sweep), [Practice, step 2](#2-three-interval-gaps-against-the-clock-5-min) |
| ML 45 | The minimum number of meeting rooms | [Interview question 3](#answers-interview-questions), [Theory, part 3](#3-how-many-at-the-same-moment-the-sweep-line), [Practice, step 2](#2-three-interval-gaps-against-the-clock-5-min) |
| ML 59 | The intersection of two lists of intervals | [Interview question 4](#answers-interview-questions), [Theory, part 4](#4-the-common-parts-of-two-lists-two-pointers), [Practice, step 2](#2-three-interval-gaps-against-the-clock-5-min) |
| AI 415 | Intervals, sorting, and merging sorted lists | [Interview questions 1 and 10](#answers-interview-questions), [Theory, parts 2 and 5](#5-the-cousins-sessions-holes-in-a-sequence-rotations-sorted-lists) |
| DE 158 | Check brackets with a stack | [Interview question 5](#answers-interview-questions), [Theory, part 6](#6-stacks-brackets-that-close-in-the-right-order), [Practice, step 3](#3-two-stack-gaps-3-min) |
| DE 166 | Sessionize events in Python | [Interview question 7](#answers-interview-questions), [Theory, part 5](#5-the-cousins-sessions-holes-in-a-sequence-rotations-sorted-lists) |
| DE 168 | Rotate a string; check whether one string is a rotation of another | [Interview question 9](#answers-interview-questions), [Theory, part 5](#5-the-cousins-sessions-holes-in-a-sequence-rotations-sorted-lists) |
| DE 169 | Find the gaps in a sequence | [Interview question 8](#answers-interview-questions), [Theory, part 5](#5-the-cousins-sessions-holes-in-a-sequence-rotations-sorted-lists) |

## Finish

1. Add a row for this iteration to the [progress table](../README.md#progress), with your two quiz scores and the date, for example:

```
| 139 | [Drill: intervals and stacks in Python](phase-12-data-modeling/139-drill-intervals-and-stacks-in-python.md) | Drill | 7/10 | 9/10 | 2027-06-12 |
```

2. Add what you measured to the [scoreboard](../../docs/scoreboard.md), with your own numbers from step 4 of the practice (put the next free number in the first column):

```
| N | 139 · Drill: intervals and stacks in Python | Most orders on the way at once among 96,476 delivered orders: sweep line in Python | 134 ms, peak 4,571 (the SQL sweep agrees) | brute force on 4,000 orders: 1,009 ms, k ≈ 2 | `uv run python labs/139-drill-intervals-and-stacks-in-python/time_intervals_and_stacks.py` |
| N+1 | 139 · Drill: intervals and stacks in Python | Balanced brackets in a nested text of 16,000 characters: stack | 0.95 ms | delete pairs until nothing changes: 152.5 ms, k ≈ 2 | `uv run python labs/139-drill-intervals-and-stacks-in-python/time_intervals_and_stacks.py` |
```

3. Update the counts in the README (how many iterations you have finished, how ready you are for each interview, how far the next milestone is):

```bash
uv run python scripts/build_roadmap.py
```

4. Save a snapshot of your work in git (the project's history) and upload it:

```bash
git status
git add -A
git commit -m "Iteration 139: drill, intervals and stacks in Python"
git push
```

## Answers

Open each part only after you have answered its questions.

### Answers: quiz before

**1. B.** Taught in 'Sessions, streaks and overlaps', theory part 5: the median session lasted 1 minute 34 seconds and a quarter of them 0 seconds, because a session there runs from its first click to its last; so few overlap, and the peak was 68 at 21:17:59 on 20 July 2018. A real tool would count a visitor as "online" for a while after the last click, and get a much higher number: say the definition before the number. This page's orders "on the way" are a definition too: from purchase to delivery, half-open.
*Why not the others:* A: the sweep counts every session from its start to its end, and the self-join agreed. C: nothing was filtered by country. D: the table holds all the made-up visits.

**2. D.** Taught in 'Sessions, streaks and overlaps', theory part 5: "The peak always falls on the start of some session (the number of open sessions only grows at a start)." So counting the open sessions at every start finds the peak, in n × n comparisons. This page's brute force for the orders on the way uses the same fact.
*Why not the others:* A: sessions end at their last click. B: SQL compares times freely. C: the slow way does not rely on any order.

**3. A.** Taught in 'Drill: two pointers on text', theory part 4: "At the end, the abbreviation fits only if both texts ended together: `i == len(word)` and `j == len(abbr)`." A jump past the end leaves the word pointer too big; an abbreviation that stops early leaves it too small. This page's intersection stops as soon as one list is used up, for a similar reason: nothing in the other list can meet an interval that does not exist.
*Why not the others:* B: `i18` matches every letter it compares and still does not fit. C: past the end means the numbers jumped too far: False. D: length alone says nothing.

**4. C.** Taught in 'Files bigger than memory', theory part 6: the smallest of the 77 front rows is the smallest row of all only because each run is sorted. Python's documentation of `heapq.merge` says it "assumes that each of the input streams is already sorted (smallest to largest)". Give it an unsorted input and the output comes out unsorted, without an error. This page's `merge_sorted` makes the same assumption.
*Why not the others:* A: it never sorts; that is why it needs little memory. B: the runs had different lengths (the last had 88,947 rows). D: it compares any values, such as texts of times.

**5. D.** Taught in 'Time, dates and missing days', theory part 4: the round bracket at the click means "later than the click", the square bracket at the end means "at most ten minutes later". A payment at 12:10:00 counts; one at the same second as the click does not. This page's first question is the same: which ends belong to the interval.
*Why not the others:* A: that would be `[click, click + 10 minutes]`. B: that would be `[click, click + 10 minutes)`, the usual half-open form, but not this window. C: the window covers the whole ten minutes.

**6. C.** Taught in 'Python traps that interviewers love', theory part 8: texts are compared character by character, so "100.0" comes before "18.0" ("0" before "8") and both before "42.5" and "9.5". `key=float` gave `['9.5', '18.0', '42.5', '100.0']`. Times written `"08:00"` are safe for this page's functions only because they all have the same width with leading zeros; `"8:00"` would sort after `"10:00"`.
*Why not the others:* A: that is what `key=float` gives. B: texts can be sorted; it is numbers mixed with texts that fail. D: stability decides only between equal keys.

**7. B.** Taught in 'Drill: binary search without mistakes', theory part 3: "`bisect.insort(a, x)` inserts x at its place, keeping the list sorted (the search is O(log n), but the insert moves the values after it: O(n))." This page's `insert_interval` is O(n) for the same reason: building the new list costs O(n), however fast the place is found.
*Why not the others:* A: the search is O(log n), the insert is not. C: a list is fast only at its end. D: it does not sort again.

**8. C.** Taught in 'Drill: two numbers that add up', theory part 1: restate, clarify, **examples and edge cases**, plan out loud (the brute force and the better idea), code, test. For intervals the examples to write are touching intervals, a long one that swallows short ones, and an empty list.
*Why not the others:* A: coding is step 5. B: the brute force is part of step 4, the plan. D: testing is step 6.

**9. A.** Taught in 'Structured output', theory part 2: constrained decoding "cannot stop the answer from being cut off. If the answer hits `max_tokens`, it ends in the middle of the JSON, with `finish_reason: "length"`. Always check that field." Leo's cut-off replies are exactly this; this page's `missing_closers` shows what such a reply still owes.
*Why not the others:* B: the grammar keeps every token valid, but it cannot make the answer longer than `max_tokens`. C: the training does not matter when the server enforces the grammar. D: temperature changes which allowed token is picked, not whether the JSON is valid.

**10. B.** Taught in 'Drill: model five businesses', theory part 5 c and its common mistakes: half-open stays overlap when `a.check_in < b.check_out and b.check_in < a.check_out`. With `<=`, the stays [3 May, 5 May) and [5 May, 7 May) look like an overlap (5 May ≤ 5 May), so every normal changeover day is flagged. This page's meeting rooms follow the same rule: back-to-back meetings share a room.
*Why not the others:* A: the two conditions differ exactly on touching stays. C: `<=` finds more pairs, not fewer. D: dates compare with `<=` without trouble.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress).

Now go back up and read the [theory](#theory).

### Answers: quiz after

**1. C.** Sorted: (1, 3), (3, 5), (6, 8). (3, 5) starts at 3, the end of the group (1, 3): with closed intervals touching counts (`3 <= 3`), so the group becomes (1, 5). (6, 8) starts at 6 > 5: a new group. Answer `[(1, 5), (6, 8)]` (theory parts 1 and 2).
*Why not the others:* A: 5 and 6 do not touch; there is a gap between them. B: that would be the half-open rule (`<`). D: (6, 8) is not covered by anything else.

**2. B.** The sort costs O(n log n); after it, one sweep touches each interval once, O(n). O(n log n) + O(n) is O(n log n). Measured on 1,000,000 random intervals: the sort 731.6 ms of 1,492.6 ms (theory part 2). On input that arrives sorted, the sort is cheap and the merge is O(n) in practice: 28.7 ms for the 96,476 orders.
*Why not the others:* A: only if the input is already sorted. C: that is the brute force, which compares pairs. D: every interval must be read at least once, so nothing can be faster than O(n).

**3. C.** Group (1, 10). (2, 3): 2 ≤ 10, so the wrong code sets the end to 3: group (1, 3). (5, 6): 5 > 3, a new group. Answer `[(1, 3), (5, 6)]`, while (1, 10) covers everything (theory part 2). `max` keeps the end of the longest interval so far.
*Why not the others:* A: that is what `max` gives. B: the code never combines 1 with 6. D: nothing fails; it is silently wrong, which is why the test has this case.

**4. B.** The events are `(9, +1), (10, -1), (10, +1), (11, -1)` after sorting: tuples compare the time first, then the change, and −1 < +1. The count goes 1, 0, 1, 0: never above 1. At 10:00 the room is freed before the next meeting takes it: the half-open rule, written as a sort (theory part 3).
*Why not the others:* A: lengths do not matter. C: the function sorts the events itself; the order of the input does not matter. D: it counts starts and ends.

**5. D.** The same sweep in SQL, a running `sum()` of +1 and −1 ordered by time with −1 first, gave 4,571 at 17:51:29 on 4 December 2017, and the brute force and the sweep agreed on the first 1,000, 2,000 and 4,000 orders (peaks 456, 837 and 996) (theory part 3, practice step 4). Two methods, one answer.
*Why not the others:* A: every program can be wrong; that is why it was checked. B: revenue does not count open orders. C: the brute force on all orders would compare about 9.3 billion pairs.

**6. A.** 1,009.4 ÷ 81.3 = 12.4 times the time for 4 times the orders; log(12.4) ÷ log(4) = 1.82. Two more runs gave 2.08 and 1.93: quadratic, the n × n comparisons of the brute force. The sweep grew about as fast as the orders (theory part 3).
*Why not the others:* B: linear would be about 4 times the time. C: O(n log n) grows only a little faster than linear. D: each time is a median of 3 runs, and three runs of the whole script agreed on the shape.

**7. C.** The common part would run from max(15, 10) = 15 to min(17, 12) = 12, and 15 > 12: empty, nothing added. b[j] ends first (12 < 17): every later interval of a starts after a[i] starts, so after 12, and none of them can meet b[j]. So j moves; a[i] stays and may meet the next interval of b, such as (16:30, 18:00) in Leo's case (theory part 4).
*Why not the others:* A: an interval whose start is after its end is empty. B: moving both could skip a[i]'s common part with the next b. D: the rule is about which ends first, not which starts later.

**8. D.** Push `(`, push `[`; then `)` pops `[`, which is not its partner: False at once (theory part 6). Brackets nest like boxes: the box opened last must be closed first. A counter would see two openers, two closers, never below zero, and say True.
*Why not the others:* A: `"(()"` has an odd length and `"([)]"` an even one; length is not the rule. B: `"([])"` is balanced. C: the function returns False before the end; the stack still holds `(`.

**9. A.** Count per position: each index is pushed once, and once popped it never comes back, so the `while` loop pops at most n times over the whole run, however the pops are spread. n pushes + at most n pops = O(n): amortized analysis (theory part 7). Measured: 169.3 ms for a million values; on 4,000 values that go down, 0.48 ms against 239.5 ms for two loops.
*Why not the others:* B: one day can pop many days (day 3 popped two). C: Python does not change the complexity of loops. D: the two loops are O(n²) on a list that goes down; the stack is not.

**10. B.** The `)` is inside the quoted text `"we are sorry :)"`, which is data, not structure. `missing_closers` skips quoted text and owes nothing; `is_balanced` does not know about quotes and sees a `)` with `{` on top. For JSON, `json.loads` is the full check; `missing_closers` tells whether and where a reply was cut, and the fix for a cut reply is to ask again, not to paste closers onto it (theory part 6).
*Why not the others:* A: the `)` is part of a text value. C: every bracket and quote is closed. D: both look at the same three kinds of bracket; they differ on quotes.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress) next to your quiz-before score.

Next: the [interview questions](#interview-questions).

### Answers: interview questions

Read these only after you have answered out loud. The words in **bold** are the proper technical terms: use them in a real interview. The plain explanation next to each one is for you, so you understand what you are saying.

#### 1. Merge all overlapping intervals in a list. What is the complexity?

- **Clarify:** do touching intervals, (1, 3) and (3, 5), merge (**closed** intervals) or not (**half-open**)? Is the input sorted? May I return a new list? Can the list be empty?
- **Brute force:** compare every pair and merge until nothing changes: O(n²) per round.
- **Plan:** sort by start; then an interval can only overlap the group being built, so one **sweep** is enough. Keep the **max** end, because a long interval can swallow short ones.

```python
def merge_intervals(intervals):
    merged = []
    for start, end in sorted(intervals):  # by start
        if merged and start <= merged[-1][1]:  # overlaps or touches (closed)
            merged[-1] = (merged[-1][0], max(merged[-1][1], end))
        else:
            merged.append((start, end))
    return merged
```

- **Test out loud:** `[]` → `[]`; `[(1, 3), (2, 6), (8, 10), (15, 18)]` → `[(1, 6), (8, 10), (15, 18)]`; `[(1, 10), (2, 3), (5, 6)]` → `[(1, 10)]` (the max); `[(1, 3), (3, 5)]` → `[(1, 5)]` (closed).
- **Complexity:** O(n log n) time for the sort, plus O(n) for the sweep; O(n) memory for the sorted copy and the answer. If the input is already sorted, O(n). Measured: on 1,000,000 random intervals the sort was about half of 1.5 s; the 96,476 orders, already sorted, merged in 28.7 ms.
- **Where it shows up:** busy periods of a site, booked time of a room, coverage of support shifts (the holes between the groups), deduplicating time ranges before a load.

#### 2. Insert a new interval into a sorted list of non-overlapping intervals.

- **Clarify:** sorted by start, no overlaps or touching inside the list; closed intervals.
- **Plan:** no new sort (that would be O(n log n)): three phases in one pass, O(n).

```python
def insert_interval(intervals, new):
    start, end = new
    out, i, n = [], 0, len(intervals)
    while i < n and intervals[i][1] < start:  # ends before it (strict: touching merges)
        out.append(intervals[i])
        i += 1
    while i < n and intervals[i][0] <= end:  # overlaps or touches: melt it in
        start, end = min(start, intervals[i][0]), max(end, intervals[i][1])
        i += 1
    out.append((start, end))
    out.extend(intervals[i:])  # everything after
    return out
```

- **Walk through:** `[(1, 2), (3, 5), (6, 7), (8, 10), (12, 16)]` with (4, 8) → `[(1, 2), (3, 10), (12, 16)]`.
- **Complexity:** O(n) time and O(n) for the new list. Binary search (`bisect`) finds the first phase's end in O(log n), but copying stays O(n); say so if asked "can you do better?".

#### 3. Given meeting times, what is the minimum number of rooms needed?

- **Clarify:** half-open meetings? (A meeting ending at 10 frees the room for one starting at 10.) Is start < end always?
- **Plan:** the answer is the most meetings at the same moment. **Sweep line:** an event (start, +1) and (end, −1) per meeting, sorted; the largest running sum is the answer. At a tie, (t, −1) sorts before (t, +1): the room is freed first, the half-open rule.

```python
def min_rooms(meetings):
    events = [(s, +1) for s, _ in meetings] + [(e, -1) for _, e in meetings]
    events.sort()  # ties: -1 before +1
    busy = rooms = 0
    for _, change in events:
        busy += change
        rooms = max(rooms, busy)
    return rooms
```

- **The heap version** (often expected): sort by start; a **min-heap** (Python's `heapq`, which keeps the smallest item on top) of the end times of the rooms in use; for each meeting, if the earliest end ≤ its start, pop it (that room is free again); push its end; the answer is the largest heap size.
- **Test:** `[(0, 30), (5, 10), (15, 20)]` → 2; `[(9, 10), (10, 11)]` → 1; three identical meetings → 3.
- **Complexity:** O(n log n) time (the sort; heap steps are O(log n)), O(n) memory. The brute force (count the open meetings at every start) is O(n²): on the shop's orders it took 1,009 ms for 4,000 orders against 3.1 ms for the sweep, and its exponent was about 2.
- **Real use:** desks for support shifts, servers for jobs that run at the same time, the most orders on the way at once (4,571 on 4 December 2017, the same in Python and SQL).

#### 4. Find the intersection of two sorted lists of intervals.

- **Clarify:** closed intervals (a single shared point counts); each list sorted, no overlaps inside a list.
- **Plan:** **two pointers**. The common part of a[i] and b[j] runs from the later start to the earlier end; keep it if start ≤ end. Then move the pointer of the interval that **ends first**: no later interval of the other list can meet it, because those start after the current one ends.

```python
def intersect(a, b):
    i = j = 0
    out = []
    while i < len(a) and j < len(b):
        start, end = max(a[i][0], b[j][0]), min(a[i][1], b[j][1])
        if start <= end:
            out.append((start, end))
        if a[i][1] < b[j][1]:
            i += 1
        else:
            j += 1
    return out
```

- **Test:** a = `[(0, 2), (5, 10), (13, 23), (24, 25)]`, b = `[(1, 5), (8, 12), (15, 24), (25, 26)]` → `[(1, 2), (5, 5), (8, 10), (15, 23), (24, 24), (25, 25)]`; one empty list → `[]`; one long interval against several short ones.
- **Complexity:** O(m + n) time, O(1) extra besides the answer. Follow-up: free time of a whole team = merge everyone's busy intervals, then take the holes.

#### 5. Check whether the brackets in a text are balanced.

- **Clarify:** which brackets? Are other characters ignored? Can brackets appear inside quoted text (then they must be skipped)?
- **Plan:** a **stack** of openers waiting for their closer. Three failures: a closer with nothing open, a closer that does not match the newest opener, openers left at the end.

```python
PAIRS = {")": "(", "]": "[", "}": "{"}


def is_balanced(text):
    stack = []
    for ch in text:
        if ch in "([{":
            stack.append(ch)
        elif ch in PAIRS:
            top = stack.pop() if stack else None
            if top != PAIRS[ch]:
                return False
    return not stack
```

- **Why not a counter:** with one kind of bracket a counter works (never below zero, zero at the end); with several kinds `"([)]"` passes a counter and is wrong.
- **Complexity:** O(n) time, O(n) memory at worst. The brute force (delete `()`, `[]`, `{}` until nothing changes) is O(n²): 152.5 ms against 0.95 ms on a nested text of 16,000 characters, exponent 2.03.
- **Follow-ups:** brackets inside JSON strings (skip quoted text, mind `\"`); what a cut-off reply still owes (the stack's contents, reversed); the smallest number of brackets to remove to make a text valid (keep the positions of unmatched brackets on the stack).

#### 6. For each day, how many days until a warmer day (or a bigger value)?

- **Brute force:** for each day, walk right to the first bigger day: O(n²) on a list that only goes down (239.5 ms for 4,000 values; on random values it looks linear, 2.05 ms, because a bigger day comes soon: say both).
- **Plan:** a **monotonic stack** of the positions still waiting, their values going down. A new day answers every smaller day on top.

```python
def days_until_bigger(values):
    answer = [0] * len(values)
    stack = []
    for i, value in enumerate(values):
        while stack and values[stack[-1]] < value:
            j = stack.pop()
            answer[j] = i - j
        stack.append(i)
    return answer
```

- **Why O(n):** each position is pushed once and popped at most once: at most 2n steps, **amortized** O(n). Memory O(n).
- **Test:** `[120, 90, 95, 130, 80, 85, 140]` → `[3, 1, 1, 3, 1, 1, 0]`; equal values are not bigger: `[5, 5, 5]` → `[0, 0, 0]`.
- **Real use:** days until revenue beat a given day (after 27 November 2017 the shop waited 161 days), the next higher price, the next taller building to the right.

#### 7. Sessionize a list of events in Python: a new session after 30 minutes of silence.

- **Clarify:** per user? Is the gap "more than 30 minutes" or "at least"? Are the events sorted? Do they fit in memory?
- **Plan:** group by user; sort each user's moments; walk with the current session: a moment at most 30 minutes after the session's last moment stretches it, otherwise it starts a new session. It is merge intervals with each moment stretched by the gap.

```python
from datetime import timedelta


def sessionize(moments, gap=timedelta(minutes=30)):
    sessions = []
    for moment in sorted(moments):
        if sessions and moment - sessions[-1][1] <= gap:
            sessions[-1] = (sessions[-1][0], moment)
        else:
            sessions.append((moment, moment))
    return sessions
```

- **Complexity:** O(n log n) with the sort, O(n) on sorted input; for a stream sorted by user and time, a generator can hand out each session as soon as it closes, with memory for one session.
- **In SQL** (the same rule): `lag()` to get the gap, a flag where the gap is more than 30 minutes, and a running `sum()` of the flags as the session number ('Sessions, streaks and overlaps').

#### 8. Find the gaps in a sequence of numbers (or of dates).

- **Clarify:** sorted? Repeats? Which bounds (first and last expected number)? Return single numbers or runs?
- **Plan:** one walk with `expected`, the smallest number not seen yet.

```python
def missing_ranges(numbers, lo, hi):
    gaps, expected = [], lo
    for x in numbers:
        if x > expected:
            gaps.append((expected, x - 1))
        expected = max(expected, x + 1)  # max: repeats do not move it back
    if expected <= hi:
        gaps.append((expected, hi))  # the missing tail
    return gaps
```

- **Test:** `[1001, 1002, 1003, 1007, 1008, 1012]` from 1001 to 1012 → `[(1004, 1006), (1009, 1011)]`; `[]` → the whole range.
- **Complexity:** O(n) on sorted input (O(n log n) with a sort). For dates, turn each date into a number of days (`date.toordinal()`): the shop had 140 days without an order in 16 runs between its first and last order, the longest 61 days at the end of 2016. For exactly one missing number in 1 to n, the sum formula finds it in O(1) memory: the numbers 1 to n add up to n × (n + 1) ÷ 2 (read "n times n plus one, halved"), so the missing one is that total minus the sum of the list. Worked: 1 to 5 add up to 5 × 6 ÷ 2 = 15; the list 1, 2, 4, 5 adds up to 12; 15 − 12 = 3 is missing.

#### 9. Rotate a string by k places, and check whether one string is a rotation of another.

- **Rotate right by k:** `k %= n`, then `text[n - k:] + text[:n - k]`; `"abcdef"`, 2 → `"efabcd"`; k = 8 is the same as 2; O(n) time and memory (texts cannot change in Python). For a list in place, with O(1) extra memory: reverse all, then reverse the first k and the rest.
- **Is b a rotation of a?** `len(a) == len(b) and b in a + a`: every rotation of a appears in a + a, and the length check stops a piece that is not a whole rotation: `"ab"` is in `"abcabc"` but is not a rotation of `"abc"`. O(n) memory; the search is fast in practice, and since Python 3.10 it avoids quadratic behavior on long texts.

#### 10. Merge two sorted lists. And k sorted lists?

- **Two lists:** two pointers; take the smaller front value; at a tie take from the first list (stable); then add the rest of the list that is left. O(m + n) time.

```python
def merge_sorted(a, b):
    i = j = 0
    out = []
    while i < len(a) and j < len(b):
        if b[j] < a[i]:
            out.append(b[j])
            j += 1
        else:
            out.append(a[i])
            i += 1
    return out + a[i:] + b[j:]
```

- **k lists:** a heap of the k front values (`heapq.merge(*lists)`): O(N log k) for N values in all, memory O(k) plus the output; it assumes every input is sorted. Merging pairs again and again in rounds costs the same, O(N log k); merging one by one into a growing list costs O(N k).
- **Where it shows up:** the merge step of merge sort, the external sort of a file bigger than memory ('Files bigger than memory'), merging sorted logs from several servers, the sort-merge join.

### Answers: practice

Gap 1, `merge_intervals` (after the hint, before `return merged`):

```python
    for start, end in sorted(intervals):
        if merged and start <= merged[-1][1]:  # overlaps or touches the last merged interval
            merged[-1] = (merged[-1][0], max(merged[-1][1], end))  # stretch it (max: swallow)
        else:
            merged.append((start, end))  # starts after everything so far ended: a new one
```

Gap 2, `min_rooms` (in place of `return 0`):

```python
    events = []
    for start, end in meetings:
        events.append((start, +1))  # a meeting starts: one more room in use
        events.append((end, -1))  # a meeting ends: one room free again
    events.sort()  # by time; at the same time (t, -1) sorts before (t, +1): free a room first
    busy = rooms = 0
    for _, change in events:
        busy += change  # rooms in use right after this event
        rooms = max(rooms, busy)  # the most ever in use at once
    return rooms
```

Gap 3, `intersect` (after `out = []`, before `return out`):

```python
    i = j = 0  # i walks through a, j through b
    while i < len(a) and j < len(b):
        start = max(a[i][0], b[j][0])  # the later start
        end = min(a[i][1], b[j][1])  # the earlier end
        if start <= end:  # closed intervals: a single shared point counts
            out.append((start, end))
        if a[i][1] < b[j][1]:  # a[i] ends first: nothing later in b can meet it
            i += 1
        else:
            j += 1
```

Gap 4, `is_balanced` (in place of `return False`):

```python
    stack = []  # the openers that wait for their closer; the newest is on top (the end)
    for ch in text:
        if ch in OPENERS:
            stack.append(ch)  # wait for its partner
        elif ch in PAIRS:
            top = stack.pop() if stack else None  # the newest opener, or None if nothing is open
            if top != PAIRS[ch]:
                return False  # a closer with nothing open, or not the newest opener's partner
    return not stack  # balanced only if no opener is still waiting
```

Gap 5, `days_until_bigger` (after `answer = [0] * len(values)`, before `return answer`):

```python
    stack = []  # positions still waiting for a bigger value; their values go DOWN
    for i, value in enumerate(values):
        while stack and values[stack[-1]] < value:  # the top has found its first bigger value
            j = stack.pop()
            answer[j] = i - j
        stack.append(i)  # i waits for its own bigger value
```

With these lines, `uv run pytest gym/139-drill-intervals-and-stacks-in-python` says `15 passed`.

Notes:

- In gap 1, `sorted(intervals)` sorts by start and, for equal starts, by end; sorting by start alone (`key=lambda x: x[0]`) works too. `intervals.sort()` would also give the right answer, but changes the caller's list: one test checks that it stays as it was.
- In gap 2, writing the events as `(start, 1)` and `(end, 0)` would also put the ends first at a tie; `(start, 0)` and `(end, 1)` would put the starts first and make back-to-back meetings need two rooms, which the test `[(9, 10), (10, 11)] -> 1` catches.
- In gap 3, moving `j` when the ends are equal is fine, and so is moving both; moving the pointer of the interval that ends **later** loses common parts, which the test with one long interval against two short ones catches.
- In gap 4, `if not stack or stack.pop() != PAIRS[ch]` works too (`or` stops before `pop()` when the stack is empty); written as an `if` directly inside the `elif`, the project's code checker (ruff, rule SIM102) asks to combine the two, so the solution writes `top = ...` first.
- In gap 5, `<` must be strict: with `<=`, equal values would answer each other, and `[5, 5, 5]` would give `[1, 1, 0]` instead of `[0, 0, 0]`.

---

<!-- nav:start -->
**Previous:** [138 · Kimball, Inmon and Data Vault](138-kimball-inmon-and-data-vault.md) · **Next:** [140 · Review: the data modeling round](140-review-the-data-modeling-round.md) · [Phase 12: Tables built for questions](README.md) · [Roadmap](../../ROADMAP.md)

**Next milestone:** *The assistant asks your own model about a delivery.* (The agent asks a model, in 24 iterations)
<!-- nav:end -->
