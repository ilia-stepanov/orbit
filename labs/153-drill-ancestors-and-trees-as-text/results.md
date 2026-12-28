# Results: Drill: ancestors and trees as text

Every number on the page of 'Drill: ancestors and trees as text' comes from this command, run on the course server (DGX-1, 2 × Intel Xeon E5-2698 v4, Python 3.12.16, scikit-learn 1.10.0) on 2026-12-27:

```bash
uv run python labs/153-drill-ancestors-and-trees-as-text/measure_trees.py
```

It needs no graphics card and no database, changes nothing, and took about 12 seconds. Other programs shared the server, so every time is a median of 5 runs inside the script (part 6 is one run in a second process). We ran the script four times: the counts, sizes and errors were the same every time; the times moved by up to about a third (the recursive writer on the search tree: 28.3 to 41.7 ms; the iterative one: 37.5 to 38.4 ms), and every comparison of a fast way with a slow one kept its order.

The run quoted on the page:

```
Python 3.12.16
1. A chain of 100,000 nodes (each node only a right child), recursion limit 1000
   recursive serialize:       RecursionError (maximum recursion depth exceeded...)
   recursive lca:             RecursionError (maximum recursion depth exceeded...)
   recursive nested dicts:    RecursionError (maximum recursion depth exceeded...)
   json.dumps of those dicts: RecursionError (maximum recursion depth exceeded while encoding ...)
   json.loads of that JSON:   RecursionError (maximum recursion depth exceeded while decoding ...)
   iterative serialize      21.46 ms  -> 788,891 characters, 100,001 markers
   iterative deserialize   111.10 ms  -> same tree: True
   lca with parent pointers (deepest node and node 50,000)     6.07 ms -> 50,000
   (medians of 5 runs)
2. A search tree of 100,000 values inserted in random order: height 37
   recursive serialize      28.26 ms
   iterative serialize      38.24 ms  (same text: True)
   iterative deserialize   141.55 ms  -> same tree: True
   (medians of 5 runs)
3. Lowest common ancestor on that tree, time per question (median of 5 runs)
   walk down by order (O(h))          0.39 µs   (10,000 questions)
   parent pointers and a set (O(h))     2.38 µs   (10,000 questions)
   one-pass recursion (O(n))         14.04 ms   (100 questions)
   the three agree: True
4. The same search tree of 100,000 values as text (characters)
   preorder with markers         888,764
   level order (LeetCode)        888,736
   preorder without markers      688,762
   nested JSON, no spaces      2,588,767
   markers in the preorder: 100,001 (nodes + 1)
5. The array form (children of place i at 2i + 1 and 2i + 2) of a chain of 30 nodes
   the deepest node sits at place 1,073,741,822: 1,073,741,823 places for 30 nodes
6. A second process with sys.setrecursionlimit(250_000), recursive serialize on the chain
   it worked: 28.90 ms (one run), 788,891 characters (same length as part 1: True)
7. scikit-learn's DecisionTreeClassifier: how the fitted tree is stored
   {'max_depth': 6}: 63 nodes, 32 leaves with children -1; numbered in preorder: True
   {'max_leaf_nodes': 30}: 59 nodes, 30 leaves with children -1; numbered in preorder: False
8. The made-up category tree: 97 categories, 71 leaves, 2,485 pairs of leaves
   nearest common category is the root 'all'           1,976 pairs
   nearest common category is a department               399 pairs
   nearest common category is a group                    100 pairs
   nearest common category is a group inside a group      10 pairs
```

What to read in it:

- **Part 1:** every recursive function stops on a tree 100,000 levels deep, and so does Python's `json` module, both writing and reading nested objects that deep. The versions with a stack of our own, or with parent pointers, work.
- **Part 2:** on a bushy tree (37 levels) recursion is fine, and about as fast as the stack.
- **Part 3:** the walk down a search tree answers in under half a microsecond, about 36,000 times faster than the one-pass recursion, which may visit every node.
- **Part 4:** preorder and level order hold the same tokens (100,001 markers, the trailing ones cut in level order), so they have almost the same size; nested JSON is almost three times bigger; preorder without markers is enough only for a search tree.
- **Part 5:** the array form doubles its places with every level: unusable for a deep, thin tree.
- **Part 6:** on Python 3.12 a raised limit let the recursion through; the Python documentation still warns that "a too-high limit can lead to a crash".
- **Part 7:** scikit-learn stores a tree grown depth first in preorder, with -1 as the child of a leaf (a null marker); a tree grown best first (`max_leaf_nodes`) is not numbered in preorder.
- **Part 8:** in the made-up category tree, most pairs of real categories meet only at the root.
