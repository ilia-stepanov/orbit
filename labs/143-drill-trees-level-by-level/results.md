# Results: Drill: trees level by level

Every number on the page of 'Drill: trees level by level' comes from this command, run on the course server (DGX-1, 2 × Intel Xeon E5-2698 v4, Python 3.12.16) on 2026-12-27:

```bash
uv run python labs/143-drill-trees-level-by-level/time_trees.py
```

It needs no database, no graphics card and no internet (the category tree is read from `sql/017-ctes-subqueries-and-views/category_tree.sql` as text), and took about 27 seconds. Pure Python on one thread. Other programs shared the server, so every time is a median of 3 runs inside the script.

The run quoted on the page:

```
1. The recursion limit (Python 3.12.16)
   sys.getrecursionlimit() = 1,000
   deepest chain the recursive max_depth handles: 996 nodes
   recursion on a chain of 100,000: RecursionError (maximum recursion depth exceeded)
   with a queue (breadth-first):      depth 100,000 in     17.6 ms
   with a stack (depth-first):        depth 100,000 in     21.4 ms
   with a queue, chain of 1,000,000:  depth 1,000,000 in    179.2 ms
   recursion, limit raised to n + 1,000, n = 100,000: depth 100,000 in 29.2 ms
   recursion, limit raised to n + 1,000, n = 1,000,000: depth 1,000,000 in 307.1 ms
2. A full tree of 2^20 - 1 = 1,048,575 nodes (20 levels)
   level order:                 95.1 ms, 20 levels, the last has 524,288
   right side view:             95.5 ms, [1, 3, 7, 15] ... 1,048,575
   max depth, recursion:       197.8 ms, depth 20
   max depth, queue:            71.6 ms, depth 20
   max depth, stack:           211.8 ms, depth 20
   most nodes waiting at once: queue 524,288, stack 20
   memory of the walk (tracemalloc peak): queue 4.33 MB, stack 0.0008 MB
3. A random tree of 1,000,000 nodes (seed 143)
   height (levels):         52  (210.4 ms with a queue)
   right side view:         52 values, 234.9 ms
   diameter (edges):        94  (448.3 ms, recursion 52 calls deep at most)
   vertical order, sort (col, row, value):   2459.2 ms, 47 columns
   vertical order, breadth-first, no sort:    910.8 ms, 47 columns
   same values per column: True; columns whose ORDER differs between the rules: 43
4. The made-up category tree of 'CTEs, subqueries and views': 97 categories
   nodes per level: [1, 6, 23, 62, 5]
   longest path between two categories: 7 edges
   from small_appliances up to the root: appliances > kitchen > home > all
```

Three runs of the whole script on the same day: every count (996, 524,288, 20, 52, 94, 47, 43, the category tree) was the same each time; the times moved by up to 8% (for example the sorted vertical order 2,449 to 2,517 ms, the breadth-first one 911 to 955 ms, the queue on the chain of 1,000,000 nodes 179 to 194 ms).

What the numbers say:

- **Part 1:** at the default limit of 1,000 waiting calls, the recursive max depth handles a chain of 996 nodes (997 nested calls, counting the call for the empty child at the bottom, plus the 3 functions that called it). The queue and the stack have no such limit: 100,000 levels in about 18 to 22 ms, 1,000,000 in about 180 ms. With the limit raised in a separate process, Python 3.12 ran the recursion on 1,000,000 levels without a crash; the documentation of `sys.setrecursionlimit` still warns that "a too-high limit can lead to a crash", so the iterative version is the answer to give.
- **Part 2:** on a full tree, breadth-first holds the whole last level in its queue (524,288 references, 4.33 MB at the peak), depth-first holds one branch on its stack (20 nodes, under 1 KB). Memory O(w) against O(h).
- **Part 3:** a random tree of a million nodes is 52 levels high (a full tree of the same size would be 20); its longest path has 94 edges. Sorting a million (column, row, value) triples made vertical order 2.7 times slower than the breadth-first order without a sort, and the two rules ordered the values differently in 43 of the 47 columns: say which rule you use.
- **Part 4:** the walk in Python finds the same 1, 6, 23, 62 and 5 categories per level as the rounds of the recursive query in 'CTEs, subqueries and views'.
