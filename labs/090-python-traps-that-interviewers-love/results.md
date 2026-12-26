# Results: Python traps that interviewers love

Runs of the four programs on this server (Python 3.12.16, the usual CPython; pandas 3.1.2; ruff 0.17.8), on 2026-12-26. No database, no graphics card, no network. All the rows in the programs are made up.

```bash
uv run python labs/090-python-traps-that-interviewers-love/trap1_default_list.py
uv run python labs/090-python-traps-that-interviewers-love/trap2_two_names.py
uv run python labs/090-python-traps-that-interviewers-love/trap3_copy.py
uv run python labs/090-python-traps-that-interviewers-love/trap4_sort_two_fields.py
```

Every line of output below is the same on every run, except two kinds: the clock times of trap 1, part 3 (they change; what matters is that the two are equal), and the times of trap 3, part 6.

**Times of trap 3, part 6** (copy.copy of each of 10,000 order dicts against copy.deepcopy of the whole batch; each script run prints the median of 7 timings). Seven runs of the script: copy.copy 2.3 to 2.5 ms (median 2.4 ms), copy.deepcopy 35.1 to 37.5 ms (median 35.5 ms); the ratio printed by each run was 15.0, 14.6, 15.4, 15.5, 15.4, 14.0 and 15.1 (median **15.1**). Peak memory of new Python objects, measured with tracemalloc, was the same in every run: **1.92 MB** for the shallow copies and **4.19 MB** for the deep copy. Other people share the server, so the times move a little; the ratio is the number to keep.

**ruff** (the project's code checker, with its default rules in version 0.17.8) flags four of the traps on its own: B006 (a mutable default value, `rejected=[]`), B008 (a function call in a default, `at=datetime.now()`), RUF024 (`dict.fromkeys(rules, [])`) and, for the NaN lines, PLR0124 and PLW0177. The programs keep those lines on purpose, each marked with a `# noqa` comment that names the rule. To see them, run `uv run ruff check --ignore-noqa --output-format concise labs/090-python-traps-that-interviewers-love` (it reports 5 findings). ruff does not see the aliases, the shallow copies, `[[0] * 3] * 3` or the sort in the wrong order: only tests catch those.

## trap1_default_list.py

```
=== Part 1: the default list, two days in one process ===
day 1 rejects, right after day 1: [('o2', 'negative price')]
day 2 rejects:                    [('o2', 'negative price'), ('o5', 'missing date')]
day 1 rejects, printed again now: [('o2', 'negative price'), ('o5', 'missing date')]

=== Part 2: one list, kept inside the function ===
reject.__defaults__: ([('o2', 'negative price'), ('o5', 'missing date')],)
day 1 list is day 2 list: True
same id(): True

=== Part 3: a default time is computed once ===
first run started:  12:27:56.236558
second run started: 12:27:56.236558
the same time: True

=== Part 4: the fix, default None ===
day 1 rejects: [('o2', 'negative price')]
day 2 rejects: [('o5', 'missing date')]
reject_fixed.__defaults__: (None,)
two calls without a list give two lists: True
```

## trap2_two_names.py

```
=== Part 1: clean = raw ===
clean: [10.0, 0.0, 7.0]
raw:   [10.0, 0.0, 7.0]
raw is clean: True

=== Part 2: a function changes the list it gets ===
removed: 2 | the caller's list now: [10.0, 7.0]

=== Part 3: += and = ... + ===
after a += [2]:    a = [1, 2]  b = [1, 2]
after a = a + [3]: a = [1, 2, 3]  b = [1, 2]
numbers: x = 6  y = 5

=== Part 4: a list inside a tuple ===
after t[0].append(2): ([1, 2],)
t[0] += [3] raised TypeError: 'tuple' object does not support item assignment
and yet t is now: ([1, 2, 3],)

=== Part 5: is against == ===
 256: first == second True   first is second True
 257: first == second True   first is second False
  -5: first == second True   first is second True
  -6: first == second True   first is second False
texts: city == built True  city is built False
missing is None: True (there is only one None in a program)
NaN: nan == nan False  math.isnan(nan) True
NaN: nan in [nan] True  a new NaN in [nan] False
```

## trap3_copy.py

```
=== Part 1: a list of lists ===
batch:   [['o1', 10.0], ['o2', 0.0]]
shallow: [['o1', 10.0], ['o2', 0.0], ['o3', 7.0]]
deep:    [['o1', 999.0], ['o2', -5.0]]
shallow is batch: False  shallow[0] is batch[0]: True
deep[0] is batch[0]: False

=== Part 2: a dict of lists ===
rejects:  {'negative price': ['o2'], 'missing date': ['o5'], 'late': ['o9']}
snapshot: {'negative price': ['o2'], 'missing date': ['o5']}
frozen:   {'negative price': ['o2'], 'missing date': []}

=== Part 3: [[0] * 3] * 3 and dict.fromkeys ===
[[0] * 3] * 3 after grid[0][0] = 9: [[9, 0, 0], [9, 0, 0], [9, 0, 0]]
comprehension after grid[0][0] = 9:  [[9, 0, 0], [0, 0, 0], [0, 0, 0]]
dict.fromkeys(rules, []): {'negative price': ['o2'], 'missing date': ['o2']}
{rule: [] for rule in rules}: {'negative price': ['o2'], 'missing date': []}

=== Part 4: deepcopy shares the immutable objects ===
twin['items'] is order['items']: False (a list: copied)
twin['order_id'] is order['order_id']: True (a text)
twin['total'] is order['total']: True (a number)

=== Part 5: pandas 3.1.2 ===
a) alias = df, alias changed -> df prices: [10.0, 0.0, 7.0]
b) column taken out and changed -> df prices: [10.0, -5.0, 7.0] | the column: [10.0, 0.0, 7.0]
c) df['price'][1] = 0.0 -> df prices: [10.0, -5.0, 7.0] | warning: ChainedAssignmentError
d) filtered rows changed -> df prices: [10.0, -5.0, 7.0] | good prices: [20.0, 14.0]
e) .copy(), then a list in the copy changed -> original tags: [['gift', 'late'], ['fragile']]
f) copy.deepcopy(df), the same change -> original tags:   [['gift', 'late'], ['fragile']]
g) new lists built with .map(list), the same change -> original: [['gift'], ['fragile']]

=== Part 6: copy.copy against copy.deepcopy, 10,000 made-up orders ===
copy.copy of each order:     2.4 ms   peak  1.92 MB
copy.deepcopy of all:       35.4 ms   peak  4.19 MB
deepcopy took 15.0 times as long (medians of 7 runs)
```

## trap4_sort_two_fields.py

```
=== Part 1: sort by city, then by fare (highest first) ===
result:
   r7  Campinas   55.0
   r3  Santos     42.5
   r2  Campinas   30.0
   r5  Osasco     30.0
   r8  Osasco     21.0
   r1  Santos     18.0
   r4  Campinas   12.0
   r6  Santos      9.5

=== Part 2: a stable sort keeps the order of equal keys ===
sorted by city only (look at the order of the ride ids inside each city):
   r2  Campinas   30.0
   r4  Campinas   12.0
   r7  Campinas   55.0
   r5  Osasco     30.0
   r8  Osasco     21.0
   r1  Santos     18.0
   r3  Santos     42.5
   r6  Santos      9.5

=== Part 3: fix 1, one sort with the key (city, -fare) ===
result:
   r7  Campinas   55.0
   r2  Campinas   30.0
   r4  Campinas   12.0
   r5  Osasco     30.0
   r8  Osasco     21.0
   r3  Santos     42.5
   r1  Santos     18.0
   r6  Santos      9.5

=== Part 4: fix 2, sort by fare (highest first), THEN by city ===
result:
   r7  Campinas   55.0
   r2  Campinas   30.0
   r4  Campinas   12.0
   r5  Osasco     30.0
   r8  Osasco     21.0
   r3  Santos     42.5
   r1  Santos     18.0
   r6  Santos      9.5

City Z to A, and inside each city the cheapest first (a text cannot take a minus sign):
   key (-city, fare) raised TypeError: bad operand type for unary -: 'str'
two sorts, the second with reverse=True:
   r6  Santos      9.5
   r1  Santos     18.0
   r3  Santos     42.5
   r8  Osasco     21.0
   r5  Osasco     30.0
   r4  Campinas   12.0
   r2  Campinas   30.0
   r7  Campinas   55.0

=== Part 5: numbers as text, and a missing value ===
sorted as text:    ['100.0', '18.0', '42.5', '9.5']
sorted by float(): ['9.5', '18.0', '42.5', '100.0']
sorted with a None raised TypeError: '<' not supported between instances of 'NoneType' and 'float'
missing last: [9.5, 18.0, None]

=== Part 6: pandas 3.1.2 ===
sort_values(['city', 'fare'], ascending=[True, False]) -> ['r7', 'r2', 'r4', 'r5', 'r8', 'r3', 'r1', 'r6']
the rides in table order, with their zone: [('r1', 1), ('r2', 2), ('r3', 3), ('r4', 1), ('r5', 2), ('r6', 3), ('r7', 1), ('r8', 2)]
sort_values('zone')                -> ['r1', 'r4', 'r7', 'r2', 'r8', 'r5', 'r3', 'r6']
sort_values('zone', kind='stable') -> ['r1', 'r4', 'r7', 'r2', 'r5', 'r8', 'r3', 'r6']
```

