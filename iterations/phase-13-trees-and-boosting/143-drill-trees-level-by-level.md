# 143 · Drill: trees level by level

`ML` · `Drill` · [Phase 13: Trees, forests and boosting](README.md) · 30 minutes

**Goal:** write, against the clock, the tree tasks that coding rounds ask most often, on trees of the other kind: the tree of computer science, a way to store data, and not the decision tree of 'A decision tree: the best question'. Read a binary tree level by level with a queue, then reuse the same loop for what you see from the right side of the tree and for the nodes that fall into the same column; walk it depth first in the three classic orders, with recursion and with a stack; measure the longest path between two nodes. Say the time and the memory of each one out loud, and check them on this server: where Python's recursion breaks (a one-line tree of 996 nodes), what a queue and a stack hold on a tree of a million nodes, and the shop's made-up category tree walked in Python.

**You will learn:** what a binary tree, a node, the root, a leaf, a level and the depth are, and how interviewers write a tree as a list with `None`; breadth-first traversal with a queue (`collections.deque`) and the trick that separates the levels (read the length of the queue once); the right side view, and why it is not "follow the right links"; vertical order, with its two rules for nodes in the same row and column, and which rule the bank's question names; depth-first traversal in preorder, inorder and postorder, with recursion and with a stack, and why inorder sorts a binary search tree; the recipe for any recursive tree function (an empty tree first, trust the calls on the children, combine); Python's recursion limit, measured, and the iterative versions that have none; the diameter, the longest path between two nodes, in one walk instead of two loops; time O(n) for every walk, and memory O(width) for breadth-first against O(height) for depth-first, measured; trees that are not binary: a hierarchy of categories, and classes that inherit from classes.

**Words you need first:**

- **Big O:** how the work grows with the size n of the input: O(n) twice the input, twice the time; O(n log n) the cost of sorting; O(n²) every pair ('How fast is your code?'). **Extra memory** is what a solution needs besides its input and its answer.
- **Stack:** a pile with last in, first out: a Python list, `append()` on top and `pop()` from the top, both O(1) ('Drill: intervals and stacks in Python').
- **Recursion, call stack:** a function that calls itself; the calls that wait for the calls they made pile up on the **call stack**, and Python stops at about 1,000 of them with a `RecursionError` ('Drill: did you mean? Edit distance').
- **Node, reference:** an object that holds data and arrows (references) to other objects, like the nodes of the linked list in 'Drill: an LRU cache'.
- **The made-up category tree:** the table `category_tree` of 'CTEs, subqueries and views': 97 categories, each with its parent; the 71 leaves are the shop's real categories, the 26 above them are invented. 'Many-to-many and hierarchies' stored it three ways.
- **pytest:** the tool that runs tests, small functions that check that code gives the right answers. `uv run pytest FOLDER` runs the tests of one folder (`uv` is the tool that runs Python with the project's packages).

> **From Maya, head of data:** Priya's team wants the app's category menu drawn from our category tree: departments, then groups, then the categories inside them, one level per row; on a narrow phone only the last item of each row fits; and when a shopper taps "home", search needs every category under it, at any depth. I do not want one database query per tap, so please write these walks in Python over the tree's parent-child pairs, and make them safe on deep trees and on bad data. The same tree questions come up in every coding interview we run for data and machine learning jobs, so make them solid.

## How to use this page

Everything for this iteration is on this one page. Work from top to bottom, and do not look at the answers before you have answered.

| Step | What you do | Time |
|---|---|---|
| [Quiz before](#quiz-before) | Answer 10 questions about earlier iterations, then check them | 5 min |
| [Theory](#theory) | Read the ideas behind this iteration | 5 min |
| [Practice](#practice) | Fill five gaps against the clock, run the trees and the timings | 10 min |
| [Quiz after](#quiz-after) | Answer 10 questions about what you did, then check them | 5 min |
| [Interview questions](#interview-questions) | Answer two out loud, then compare with the model answers | 5 min |
| [Finish](#finish) | Write down your scores and what you measured, and save your work | 2 min |
| [Answers](#answers) | All the answers, at the end of the page | |

## Quiz before

All 10 questions come back to what earlier iterations taught. Most are about the tools this drill uses: nodes and their arrows ('Drill: an LRU cache'), the recursion limit ('Drill: did you mean? Edit distance'), the stack ('Drill: intervals and stacks in Python'), the category tree and how to store and walk it ('Many-to-many and hierarchies', twice, and 'CTEs, subqueries and views'), the cost of recursion and of halving ('How fast is your code?', 'Drill: binary search without mistakes'); and two go further back, to references in lists ('Python traps that interviewers love') and the deque ('Files bigger than memory'). Each one is marked *review* with the iteration it comes from. Write your answer on the **Your answer** line under each question, or run `uv run python scripts/quiz.py 143` to answer by clicking. Answer all 10 first, and only then check them in [Answers: quiz before](#answers-quiz-before) at the end of this page.

A few words used below: a **node** is an object that holds data and arrows (references) to other nodes; a **stack** is a pile, last in, first out; a **recursive** function calls itself.

**1.** *(review: 'Drill: an LRU cache')* `_push_front(node)` makes a node the newest of the doubly linked list (a chain of nodes, each with an arrow `next` to the one after it and `prev` to the one before). It sets the node's own arrows, then `head.next.prev = node`, and `head.next = node` last. Why must `head.next = node` come last?

- A. Because Python runs assignments from the bottom up
- B. Because `head` is a sentinel and cannot change
- C. It does not matter: the four lines can come in any order
- D. If `head.next = node` came first, the old first node could no longer be reached through `head.next`, and the next line would make the node point at itself

**Your answer:**

**2.** *(review: 'Drill: did you mean? Edit distance')* The edit distance with a memo (a recursive function that remembers its answers) worked for two words of 450 letters and raised a `RecursionError` at 500, while the table filled by loops computed 2,000 letters. What set the limit?

- A. The memo ran out of memory at 250,000 cells
- B. Python allows at most 500 letters in a word
- C. The table and the memo use different rules, so the memo fails on long words
- D. Every call waits for the calls it made; the chain of waiting calls grows with the lengths of both words, and Python stops at 1,000 waiting calls by default (`sys.getrecursionlimit()`); loops have no such chain

**Your answer:**

**3.** *(review: 'Drill: intervals and stacks in Python')* `missing_closers()` reads a reply that was cut off, `{"order_id": "OR-12345", "items": [1, 2`, keeps the open brackets on a stack (a pile: the last one put on is the first to come off) and says the reply still owes `]}`. Why `]}` and not `}]`?

- A. Because square brackets always close before curly ones
- B. Because the stack sorts the brackets
- C. The newest opener, `[`, is on top of the stack and must be closed first: the closers are the stack's contents read from the top down
- D. Because `}` closes the whole reply and must come last in any JSON

**Your answer:**

**4.** *(review: 'Many-to-many and hierarchies')* A hierarchy (things inside things, such as categories inside groups inside departments) changes often and is read rarely. Which way of storing it did that page advise?

- A. A parent-child table (one row per item with the name of its parent), walked by a recursive query when needed: a change is one row
- B. A closure table (every ancestor and descendant pair), because it is the fastest to change
- C. Flattened levels (one column per level), because a move rewrites nothing
- D. No table at all: hierarchies belong in a text file

**Your answer:**

**5.** *(review: 'CTEs, subqueries and views')* A recursive CTE (`WITH RECURSIVE`: a start query, then a step that repeats) walked the category tree from the root. Which rows does each repetition of the step work on?

- A. All the rows of the table, every time
- B. All the rows found so far, from the start
- C. Only the start row, again and again
- D. Only the rows found by the round before, until a round finds nothing new

**Your answer:**

**6.** *(review: 'How fast is your code?')* That page's rule for recursion is "count the calls and the work per call". Merge sort calls itself twice, each time on half the input, and does O(n) other work (merging the two sorted halves). How does it grow?

- A. O(n log n)
- B. O(2ⁿ): two calls per call
- C. O(n²)
- D. O(log n)

**Your answer:**

**7.** *(review: 'Drill: binary search without mistakes')* Binary search halves the part of a sorted list that can still hold the answer at every round. About how many rounds does it need, at most, on a million values?

- A. About 10
- B. About 20
- C. About 1,000
- D. About 500,000

**Your answer:**

**8.** *(review: 'Python traps that interviewers love')* A loop builds rows like this: `rows, row = [], []`, then three times: `row.append(x)`, `rows.append(row)`, `row.clear()`. What is `rows` at the end?

- A. Three lists of one value each, one per turn
- B. `[]`, because `clear()` also empties `rows`
- C. `[[], [], []]`: three references to one and the same list, which `clear()` emptied each time
- D. An error, because a list cannot hold itself

**Your answer:**

**9.** *(review: 'Many-to-many and hierarchies')* In the made-up category tree, `auto` sits 2 steps below the root (directly in a department, with no group), most categories 3 steps below, and the five inside `appliances` 4 steps below. What did that page call such a hierarchy?

- A. Balanced, because every category has a parent
- B. Both unbalanced (leaves at different depths) and ragged (a level is skipped in some branches)
- C. A closure table
- D. Fixed-depth, because the deepest level is 4

**Your answer:**

**10.** *(review: 'Files bigger than memory')* `MovingAverage(24)` keeps the last 24 hourly counts in `deque(maxlen=24)` (a deque, from `collections`, is a list that is fast to change at both ends). What happens when the 25th count is appended?

- A. The deque drops its oldest count from the other end by itself, in O(1), and keeps 24
- B. It raises an error: the deque is full
- C. It keeps 25 counts until someone calls `pop()`
- D. It drops the newest count

**Your answer:**

**Done?** Check yourself in [Answers: quiz before](#answers-quiz-before), then come back and read the theory.

## Theory

First the words of a tree, then the level-by-level walk and the three questions it answers, then the depth-first walks, recursion and its limit, the diameter, what each walk costs, and trees that are not binary. The routine of a coding round (restate, clarify, examples and edge cases, plan out loud, code, test) is the one from 'Drill: two numbers that add up'. Every new word is explained the first time it appears. All the times come from [`time_trees.py`](../../labs/143-drill-trees-level-by-level/time_trees.py), collected in [`results.md`](../../labs/143-drill-trees-level-by-level/results.md).

### 1. Two kinds of tree, and the words of this one

This phase has two kinds of tree, and they share only the name and the shape. 'A decision tree: the best question' builds a model, a chain of yes-or-no questions about an order. **This page is about the other kind: a tree as a way to store data**, a favorite of coding rounds. Both look like a family tree drawn upside down, with one item at the top and branches going down.

The words, with the tree `[3, 9, 20, None, None, 15, 7]` drawn below:

```
        3          level 0 (depth 0): the root
       / \
      9   20       level 1
         /  \
        15   7     level 2
```

- A **node** is one item: a value and arrows to the nodes below it. 3, 9, 20, 15 and 7 are nodes.
- The **root** is the top node, 3. It is the only node with nothing above it.
- A node's **children** are the nodes directly below it; it is their **parent**. 20 has two children, 15 and 7.
- A **leaf** is a node with no children: 9, 15 and 7.
- An **edge** is one arrow from a parent to a child. A tree of n nodes has n − 1 edges: every node except the root has exactly one arrow coming in.
- A **level** is all the nodes at the same distance from the root. The **depth** of a node is that distance in edges: the root is at depth 0, 15 at depth 2.
- The **maximum depth** of a tree (also its **height**) is, in the interview puzzles, the number of levels, which is the number of nodes on the longest way from the root down to a leaf: 3 here. Some books count edges instead (2 here); say which one you mean.
- A **subtree** is a node with everything below it: the subtree of 20 is 20, 15 and 7.
- A **binary tree** is a tree in which every node has at most two children, called **left** and **right**. The order matters: a lone left child is not the same tree as a lone right child.

In Python a node is a small class (a **class** is a recipe for objects of one kind):

```python
class TreeNode:
    def __init__(self, val, left=None, right=None):
        self.val = val  # the value
        self.left = left  # the left child, or None
        self.right = right  # the right child, or None
```

**How interviewers write a tree.** LeetCode (the best-known site of interview puzzles) writes a tree as one list read level by level, from left to right, with `None` for a missing child: `[3, 9, 20, None, None, 15, 7]` is the root 3; its children 9 and 20; the children of 9 (`None, None`: it has none); the children of 20 (15 and 7). The children of a missing node are not written. The practice file has `build_tree(values)` ready, which turns such a list into nodes with a queue (part 2), so that it can build trees of any depth.

**Two shapes to keep in mind.** A **full tree** (precisely, a perfect binary tree) has every level full: 1, 2, 4, 8, ... nodes, so 20 levels hold 2²⁰ − 1 = 1,048,575 nodes, and its height is about log₂ n (read "the logarithm to base 2 of n": the power of 2 that gives n; log₂ 1,048,576 = 20). A **degenerate tree**, or **chain**, has one child per node: one long line, as high as it has nodes. Most trees lie between the two. A random tree of a million nodes, built by the lab by hanging each new node on a free spot chosen at random, was **52** levels high.

### 2. Level by level: breadth-first with a queue

**Breadth-first traversal** (BFS, from "breadth-first search") visits the nodes level by level, nearest to the root first: 3, then 9 and 20, then 15 and 7. Picture a building evacuated floor by floor from the top, every room of a floor before the floor below.

The tool is a **queue**: first in, first out, like the line at a shop's checkout. New items join at the back; the next one served comes from the front. In Python, a queue is `collections.deque` (a **double-ended queue**): `append(x)` at the back, `popleft()` from the front, both O(1). Its documentation says deques give "approximately the same O(1) performance in either direction", while lists "incur O(n) memory movement costs for pop(0)": `list.pop(0)` moves every other item one place, so a queue built on a list is O(n²) over a whole walk.

**The idea:** put the root in the queue. Then again and again: take the node at the front, visit it, and put its children at the back. Children always join behind everything already waiting, so all the nodes of one level come out before any node of the next level.

**The trick that separates the levels.** The task usually asks for one list per level (LeetCode 102, *Binary Tree Level Order Traversal*): `[[3], [9, 20], [15, 7]]`. At the moment a new level starts, the queue holds exactly the nodes of that level and nothing else. So read its length once, and pop exactly that many:

```python
from collections import deque


def level_order(root):
    levels = []
    if root is None:
        return levels  # an empty tree has no levels
    queue = deque([root])  # the root alone is level 0
    while queue:
        level = []
        for _ in range(len(queue)):  # len(queue) is read ONCE: the nodes of this level
            node = queue.popleft()
            level.append(node.val)
            if node.left:
                queue.append(node.left)  # the next level waits behind this one
            if node.right:
                queue.append(node.right)
        levels.append(level)
    return levels
```

`range(len(queue))` is computed once, when the `for` loop starts. The children added during the loop make the queue longer, but they are not counted in this round: they wait for the next turn of the `while`.

**Worked example, `[3, 9, 20, None, None, 15, 7]`.** Queue [3]: one node, level [3], queue becomes [9, 20]. Two nodes: pop 9 (no children), pop 20 (add 15 and 7); level [9, 20], queue [15, 7]. Two nodes, both leaves: level [15, 7], queue empty. Answer `[[3], [9, 20], [15, 7]]`.

**Complexity, said out loud:** "Every node enters the queue once and leaves it once: O(n) time. The queue holds at most one level and a part of the next: O(w) extra memory, where w is the width, the size of the widest level." On a full tree the last level holds about half of all nodes: the lab's full tree of 1,048,575 nodes had **524,288** nodes waiting in the queue at once, **4.33 MB** of references (8 bytes each). On a chain, w = 1. Level order on the full tree took **95.1 ms**.

**The same loop answers many questions** by changing what is kept per level: the average of each level (LeetCode 637), the largest value of each level (515), the levels from left to right and then from right to left in turn (**zigzag**, 103: reverse every second level list), and the **minimum depth** (111, the number of levels down to the nearest leaf: stop at the first leaf you pop, which a depth-first walk cannot do, because it must look at every branch). Parts 3 and 4 are the two that the bank asks.

### 3. What you see from the right

**The task** (LeetCode 199, *Binary Tree Right Side View*, this iteration's question): stand to the right of the tree and look at it; list the values you see from top to bottom. On every level you see exactly one node: the last one, the one furthest to the right. So the answer is the last value of every level of part 2.

```python
def right_side_view(root):
    view = []
    if root is None:
        return view
    queue = deque([root])
    while queue:
        size = len(queue)
        for i in range(size):
            node = queue.popleft()
            if i == size - 1:  # the last node of this level is the one you see
                view.append(node.val)
            if node.left:
                queue.append(node.left)
            if node.right:
                queue.append(node.right)
    return view
```

**The trap: it is not "follow the right links".** Take `[1, 2, 3, 4]`:

```
      1
     / \
    2   3
   /
  4
```

Following right links gives 1, 3, and stops. But from the right you also see 4: it is a **left** child, and yet nothing stands to its right on level 2. The answer is `[1, 3, 4]`. A candidate who walks down `root.right` passes the example `[1, 2, 3, None, 5, None, 4]` (answer `[1, 3, 4]`, where 4 is the right child of 3) and fails this one. Say this case before coding: it shows you understood the question.

**Worked example, `[1, 2, 3, None, 5, None, 4]`.** Levels [1], [2, 3], [5, 4]; the last of each: `[1, 3, 4]`. On the lab's full tree, the view is `[1, 3, 7, 15, ...]`, the last node of each level, 2ᵏ⁺¹ − 1 at level k (values numbered 1, 2, 3, ... in level order); on the random tree of a million nodes, 52 values, one per level (**234.9 ms**).

**The depth-first version.** Walk the tree depth first (part 5) but visit the **right** child before the left one, and carry the depth; the first node you meet at a new depth is the one seen from the right:

```python
def right_side_view_dfs(root):
    view = []

    def walk(node, depth):
        if node is None:
            return
        if depth == len(view):  # the first node met at this depth
            view.append(node.val)
        walk(node.right, depth + 1)  # right first
        walk(node.left, depth + 1)

    walk(root, 0)
    return view
```

**Complexity:** both versions are O(n) time. The queue needs O(w) memory, the recursion O(h), where h is the height (part 8 compares them). The left side view is the same with "first of each level" instead of "last".

### 4. Columns: vertical order

**The task** (ML 14 in the bank, LeetCode 314, *Binary Tree Vertical Order Traversal*, and its cousin LeetCode 987, *Vertical Order Traversal of a Binary Tree*): list the values column by column, from the leftmost column to the rightmost, each column from top to bottom. Picture rain falling straight down on the tree: each column of rain wets the nodes in one vertical line.

**Columns and rows.** The root is in **column 0**; a left child is one column to the left of its parent (column − 1), a right child one to the right (column + 1). The **row** is the depth: the root in row 0, its children in row 1. In `[3, 9, 20, None, None, 15, 7]`: 3 is in column 0; 9 in column −1; 20 in column +1; 15, the left child of 20, in column 0 again; 7 in column +2. Answer `[[9], [3, 15], [20], [7]]`.

**The question to ask first: two nodes in the same row and the same column.** It happens: in `[1, 2, 3, 4, 6, 5, 7]`, 6 (the right child of 2) and 5 (the left child of 3) are both in row 2, column 0. Two rules exist, and they give different answers:

| Rule | Same row and column | `[1, 2, 3, 4, 6, 5, 7]` | Cost |
|---|---|---|---|
| LeetCode 314 (the bank's name) | left to right, the order of a breadth-first walk | `[[4], [2], [1, 6, 5], [3], [7]]` | O(n): no sort |
| LeetCode 987 (this page's drill) | smaller value first | `[[4], [2], [1, 5, 6], [3], [7]]` | O(n log n): a sort |

**This page's drill uses the second rule**: sort every node by (column, row, value). Both rules agree that a column goes top to bottom, so in both a node in row 0 comes before a node in row 2 of the same column. Neither rule is "right"; the wrong one is the one you did not ask about. On the lab's random tree of a million nodes, the two rules put the values of **43 of its 47 columns** in a different order.

**The code for the drill's rule.** A breadth-first walk where every item of the queue also carries its row and column; record (column, row, value) for every node; sort (tuples compare item by item: the column first, then the row, then the value); cut into one list per column:

```python
def vertical_order(root):
    if root is None:
        return []
    columns = []
    found = []  # (column, row, value) for every node
    queue = deque([(root, 0, 0)])  # (node, row, column)
    while queue:
        node, row, col = queue.popleft()
        found.append((col, row, node.val))
        if node.left:
            queue.append((node.left, row + 1, col - 1))
        if node.right:
            queue.append((node.right, row + 1, col + 1))
    last_col = None
    for col, _, val in sorted(found):
        if col != last_col:  # a new column starts
            columns.append([])
            last_col = col
        columns[-1].append(val)
    return columns
```

**The code for the bank's rule, without a sort.** A breadth-first walk meets the nodes top to bottom, and left to right inside a row, so appending each value to the list of its column already gives 314's order. Keep the lists in a `defaultdict(list)` (a dictionary that starts a missing key with an empty list, 'Drill: count things with Python') and remember the smallest and the largest column, so that the columns can be read in order without sorting them:

```python
from collections import defaultdict


def vertical_order_bfs(root):
    if root is None:
        return []
    by_col, queue = defaultdict(list), deque([(root, 0)])
    low = high = 0
    while queue:
        node, col = queue.popleft()
        by_col[col].append(node.val)
        low, high = min(low, col), max(high, col)
        if node.left:
            queue.append((node.left, col - 1))
        if node.right:
            queue.append((node.right, col + 1))
    return [by_col[col] for col in range(low, high + 1)]
```

A depth-first walk does **not** give 314's order without a sort: it can reach a deep node of a column before a shallow one. That is why the queue is the tool here.

**Complexity and the measurement:** 987's rule is O(n log n) time (the sort) and O(n) memory; 314's is O(n) time and O(n) memory. On the random tree of a million nodes: **2,459.2 ms** with the sort, **910.8 ms** without, 2.7 times faster. Sorting a million triples of Python objects is most of the cost.

### 5. Depth first: preorder, inorder, postorder

**Depth-first traversal** (DFS, from "depth-first search") goes down one branch to the bottom before it tries the next one, like exploring a maze by always taking the first turn and walking back when you hit a dead end. On a binary tree it has three classic orders. They differ only in **when the node itself is visited**, compared with its two subtrees:

| Order | Visit | `[3, 9, 20, None, None, 15, 7]` | Use it for |
|---|---|---|---|
| **Preorder** | node, left subtree, right subtree | 3, 9, 20, 15, 7 | copying a tree, writing it down (a parent comes before its children) |
| **Inorder** | left subtree, node, right subtree | 9, 3, 15, 20, 7 | a binary search tree comes out sorted |
| **Postorder** | left subtree, right subtree, node | 9, 15, 7, 20, 3 | computing from the children up: sizes, heights, deleting a folder after its contents |

**With recursion**, each order is three lines; only the place of the node changes:

```python
def inorder(root):
    if root is None:
        return []  # an empty tree: nothing to visit
    return [*inorder(root.left), root.val, *inorder(root.right)]
```

(`[*a, x, *b]` builds one list from the items of a, then x, then the items of b.)

**With a stack**, no recursion. A stack replaces the call stack that recursion uses behind the scenes:

- **Preorder:** push the root; again and again, pop a node, visit it, push its **right** child and then its **left** child. The left one was pushed last, so it comes off first, as in the recursive version.
- **Inorder** (this drill's gap 4, LeetCode 94): go as far left as you can, pushing every node you pass; they wait for their left subtree. When you cannot go further left, pop a node: its left side is done, so visit it, and continue with its right child.

```python
def inorder_iterative(root):
    out, stack, node = [], [], root
    while node or stack:
        while node:  # down to the left, remembering the way back
            stack.append(node)
            node = node.left
        node = stack.pop()  # its left subtree is done
        out.append(node.val)
        node = node.right  # now its right subtree
    return out
```

- **Postorder:** run the preorder with the sides swapped (node, right, left) and reverse the result, which gives left, right, node. This needs the whole answer in memory before reversing; a version with one stack and a "last visited" pointer avoids that, and is harder to get right in an interview.

**Worked example, inorder with a stack, on `[4, 2, 6, 1, 3, 5, 7]`.** Push 4, 2, 1 (going left). Pop 1, visit; 1 has no right child. Pop 2, visit; go right to 3: push 3. Pop 3, visit. Pop 4, visit; go right to 6: push 6, 5. Pop 5, visit. Pop 6, visit; go right: push 7. Pop 7, visit. Answer 1, 2, 3, 4, 5, 6, 7: sorted.

**Why sorted?** That tree is a **binary search tree** (BST): every value in the left subtree of a node is smaller than the node, every value in the right subtree is larger. Inorder visits the smaller side, then the node, then the larger side, at every node: so it visits the values in increasing order. The tests check it on a search tree of 500 random values. Two interview questions follow from it. *Is this tree a binary search tree?* (LeetCode 98): walk inorder and check that every value is larger than the one before. The trap: checking only that each node is larger than its left child and smaller than its right child is not enough (in `[5, 4, 6, None, None, 3, 7]` every parent and child pair looks right, but 3 sits in the right subtree of 5). *The k-th smallest value?* (230): stop the inorder walk at the k-th visit.

**Complexity:** every order, recursive or with a stack, is O(n) time (each node pushed and popped once) and O(h) extra memory: the stack holds at most one path from the root down, plus, in preorder, the right children waiting along it. Morris traversal is a known follow-up that walks inorder with O(1) extra memory, by turning missing right arrows into temporary arrows back up and removing them again; name it if asked, and say that it changes the tree while it runs.

### 6. Recursion: the recipe, and the limit

**AI 413 in the bank is "trees and recursion"**, and the two go together because a tree is made of smaller trees: the subtree of every child is a tree. So most tree questions have a three-step recursive answer:

1. **The empty tree first** (the **base case**): what is the answer for `None`? For the maximum depth, 0.
2. **Trust the calls on the children**: assume `max_depth(root.left)` and `max_depth(root.right)` already return the right answers for the two subtrees. Do not trace them in your head.
3. **Combine**: the answer for this node from the two answers and the node itself. The depth of a tree is one level for the node plus the deeper subtree.

```python
def max_depth(root):
    if root is None:
        return 0  # step 1: an empty tree has no levels
    return 1 + max(max_depth(root.left), max_depth(root.right))  # steps 2 and 3
```

Worked: for `[3, 9, 20, None, None, 15, 7]`, the leaves 9, 15 and 7 have depth 1 + max(0, 0) = 1; 20 has 1 + max(1, 1) = 2; the root 3 has 1 + max(1, 2) = **3**. The same recipe gives the number of nodes (1 + left + right), the sum of the values, whether two trees are the same, whether a tree is the mirror of itself, and the diameter of part 7.

**Two ways to send an answer back.** A recursive function can **return** its answer (as `max_depth` does), or fill a variable from the outside (as the depth-first right side view fills `view`). For the second, an inner function changes a number of the outer function only with `nonlocal` (a keyword that says "this name belongs to the enclosing function"); without it, `best = ...` inside the inner function makes a new local name. Lists can be changed without `nonlocal`, because `view.append(...)` changes the list and does not rebind the name. Never pass the list as a default argument, `def walk(node, out=[])`: the default is made once, when `def` runs, and the second call would return the values of the first tree too ('Python traps that interviewers love').

**The limit, measured.** Every call that has not returned yet waits on the **call stack**, and the deepest chain of waiting calls is the height of the tree. Python stops it at `sys.getrecursionlimit()`, **1,000** by default, with `RecursionError: maximum recursion depth exceeded`. The lab found the deepest chain that the recursive `max_depth` could handle: **996 nodes**. That is 997 nested calls (the last one for the missing child below the bottom node), plus the 3 functions that called it: 1,000. On a chain of **100,000** nodes it raised `RecursionError`, while the loop with a queue answered in **17.6 ms** and the loop with a stack in **21.4 ms**; the queue did a chain of 1,000,000 nodes in **179.2 ms**.

**"Then raise the limit."** `sys.setrecursionlimit(n)` raises it. In a separate Python process (so that a crash could not end the lab), with the limit raised to n + 1,000, the recursion ran on 100,000 levels in **29.2 ms** and on 1,000,000 levels in **307.1 ms**, without a crash, on this server's Python 3.12. Since Python 3.12, its release notes say, the limit "now applies only to Python code", and built-in functions are "protected by a different mechanism that prevents recursion from causing a virtual machine crash". Python's documentation still warns: "a too-high limit can lead to a crash". So in an interview, give the recursive answer first, because it is short and clear; then say that a degenerate tree of 100,000 nodes breaks it, and offer the version with a queue or a stack. On a balanced tree the recursion is never deep: the random tree of a million nodes needed at most 52 waiting calls.

### 7. The diameter: the longest path between two nodes

**The task** (ML 16 in the bank, LeetCode 543, *Diameter of Binary Tree*): the **diameter** is the length of the longest **path** between any two nodes, counted in **edges** (arrows). A path goes up from one node and down to another, never using an edge twice. In `[1, 2, 3, 4, 5]` the longest path is 4 → 2 → 1 → 3 (or 5 → 2 → 1 → 3): **3 edges**, 4 nodes. Ask which one is counted; LeetCode counts edges.

**The idea.** Every path has one highest node, where it bends: it comes up from one side and goes down the other. The longest path that bends at a node goes as deep as possible on the left and as deep as possible on the right: it has height(left) + height(right) edges, where height(t) is the number of nodes on the longest way down from t (0 for an empty tree). Read it: "the edges of the best path through this node are the nodes of the deepest way down on the left plus the nodes of the deepest way down on the right", because each of those nodes adds one edge to the path. The diameter is the largest of these over all nodes.

**The trap: the longest path does not have to pass through the root.** Tree E of the practice, `[1, 2, None, 3, 4, 5, None, None, 6, 7, None, None, 8]`:

```
            1
           /
          2
        /   \
       3     4
      /       \
     5         6
    /           \
   7             8
```

At the root, height(left) + height(right) = 4 + 0 = **4**. At node 2, 3 + 3 = **6**: the path 7 → 5 → 3 → 2 → 4 → 6 → 8 never touches the root. The answer is 6. Code that computes only the root's sum returns 4.

**One walk, in postorder.** Compute each height once, from the children up, and update the best sum on the way:

```python
def diameter(root):
    best = 0

    def height(node):
        nonlocal best  # best belongs to diameter()
        if node is None:
            return 0
        left = height(node.left)
        right = height(node.right)
        best = max(best, left + right)  # the longest path that bends here
        return 1 + max(left, right)  # what this node tells its parent

    height(root)
    return best
```

The function returns one thing (the height, which the parent needs) and records another (the best path, which nobody above can build from the height alone). This "return one value, keep track of a second one" pattern also solves *Binary Tree Maximum Path Sum* (LeetCode 124), with sums of values in place of heights and negative sums dropped.

**Worked example, `[1, 2, 3, 4, 5]`.** Leaves 4, 5, 3: height 1, best stays 0. Node 2: left 1, right 1, best = 2, height 2. Root 1: left 2, right 1, best = max(2, 3) = **3**, height 3.

**Complexity:** O(n) time, each node visited once; O(h) memory for the recursion. The slow way calls a separate `height()` for every node: O(n²) on a chain, because each call walks the whole subtree again. The tests compare `diameter` with a brute force that walks breadth-first from every node of the tree and keeps the largest distance, O(n²). The random tree of a million nodes, 52 levels high, has a diameter of **94** edges (**448.3 ms**).

### 8. Breadth-first or depth-first: what each costs, measured

Both walks visit every node once: **O(n) time**. They differ in memory and in what they find first.

| | Breadth-first (queue) | Depth-first (recursion or stack) |
|---|---|---|
| Extra memory | O(w), the widest level | O(h), the height |
| Full tree of 1,048,575 nodes | **524,288** nodes waiting at once, **4.33 MB** | **20** nodes waiting, about **800 bytes** |
| Chain of 100,000 nodes | 1 node waiting | 100,000 (recursion: `RecursionError`) |
| Finds first | the nodes nearest the root | the bottom of one branch |
| Best for | levels, the right side view, the nearest leaf, the shortest number of steps, vertical order in BFS order | the three orders, heights, diameter, paths from the root, anything computed from the children up |

The numbers come from walking the full tree and counting the most nodes in the queue (or on the stack) at once, and from `tracemalloc` (Python's own counter of the memory its objects take). A full tree is the worst case for a queue, a chain the worst case for recursion. Ask which shape to expect: "is the tree balanced?" is a fair clarifying question.

**Speed on the full tree.** Maximum depth took **71.6 ms** with the queue, **197.8 ms** with recursion (a function call per node, and two per leaf for the missing children) and **211.8 ms** with a stack of (node, depth) pairs (a new tuple per node). The queue was fastest here because it does the least work per node; the order of the others can change with how the code is written. Say O(n) for all three, and choose by memory and by what the question asks.

### 9. Trees that are not binary: a hierarchy, and inheritance

**DE 180 in the bank is "tree traversal (inheritance)"**: walk a tree of things that sit inside, or inherit from, other things. Priya's category menu is one: the made-up category tree of 'CTEs, subqueries and views', 97 categories, each node with any number of children. Data usually arrives as a **parent-child table**: rows of (child, parent), with `None` for the root. The practice file reads the 97 pairs from [`category_tree.sql`](../../sql/017-ctes-subqueries-and-views/category_tree.sql) as text, so no database is needed.

**Step 1, turn the pairs around.** A walk **down** needs, for every node, its children; the rows give, for every node, its parent. One pass builds the map `{parent: [children]}` with a `defaultdict(list)`: O(n).

**Step 2, walk.** The same three walks work, with `for kid in children[name]` in place of `left` and `right`:

- **Level by level** (the queue of part 2): the menu drawn one level per row. In Python the walk found **1, 6, 23, 62 and 5** categories per level: the same numbers as the rounds of the recursive CTE of 'CTEs, subqueries and views'. That is no accident: a recursive CTE works in rounds, and each round finds the rows linked to the rows of the round before, which are the next level. It walks the tree breadth first by its rounds. (The order of the rows it returns is not guaranteed: PostgreSQL's documentation says the visiting order is "implementation-dependent", and gives `SEARCH BREADTH FIRST BY ... SET ...` and `SEARCH DEPTH FIRST BY ...` to add an ordering column.)
- **Everything under one node** (depth-first with a stack, from the node down): "home" has **30** categories below it, at any depth. This is what search needs when a shopper taps "home".
- **The way up to the root** (follow the parent links, no map needed): `small_appliances` → appliances → kitchen → home → all. O(depth).

**Loops in bad data.** A real parent-child table can contain a mistake such as a → b → a. A walk that never remembers what it visited goes round forever. Keep a set of the nodes seen (O(1) per check) and skip, or raise an error on, a node you meet twice. 'CTEs, subqueries and views' did the same in SQL with the `CYCLE` clause. The tests plant such a loop.

**The diameter of an n-ary tree** (a tree whose nodes may have any number of children) is the same idea as part 7: at each node, add the two largest heights among its children. The longest path between two categories has **7 edges**: from one of the five categories inside `appliances` (4 levels below the root) up to `all` and down to a category 3 levels below in another department.

**Inheritance.** In Python, a class can **inherit** from another one: `class GiftOrder(Order)` gets everything `Order` has and adds its own. The classes form a tree with `object` at the root. Each class knows its way up: `GiftOrder.__mro__` (the **method resolution order**, the list of classes Python searches for a name, nearest first) and its way down: `Order.__subclasses__()`, the classes that inherit from it directly. With four small made-up classes, a walk down from `Order` with the level loop printed `[['Order'], ['GiftOrder', 'PreOrder'], ['WrappedGiftOrder']]`, and `WrappedGiftOrder.__mro__` gave `WrappedGiftOrder, GiftOrder, Order, object`, the way up. A class may inherit from several classes, and then the shape is no longer a tree (two ways up can meet again); Python then orders the way up by a fixed rule (called C3), and a walk must remember what it has seen, as with bad data.

### Key terms

| Term | Meaning |
|---|---|
| **Binary tree** | A tree in which every node has at most two children, left and right |
| **Node, root, leaf** | One item of a tree (a value and arrows to its children) / the top node / a node with no children |
| **Edge** | One arrow from a parent to a child; a tree of n nodes has n − 1 edges |
| **Level, depth** | The nodes at the same distance from the root / that distance in edges (the root is at depth 0) |
| **Maximum depth (height)** | The number of levels, the nodes on the longest way from the root to a leaf (some books count edges) |
| **Level-order notation** | A tree written as one list read level by level, `None` for a missing child: `[3, 9, 20, None, None, 15, 7]` |
| **Queue, deque** | First in, first out; `collections.deque` with `append` at the back and `popleft` from the front, both O(1) |
| **Breadth-first traversal (level order)** | Visiting the nodes level by level, nearest first, with a queue; one list per level by reading the queue's length once |
| **Right side view** | The last node of every level: what you see when you look at the tree from the right |
| **Vertical order** | The values column by column (root column 0, left −1, right +1), each column top to bottom; ties in a row and column by breadth-first order or by value |
| **Depth-first traversal** | Going down one branch to the bottom before the next one, with recursion or a stack |
| **Preorder, inorder, postorder** | Node before its subtrees / between left and right / after both |
| **Binary search tree** | A binary tree in which every value on the left of a node is smaller and every value on the right is larger; inorder gives it sorted |
| **Base case** | The answer of a recursive function that needs no further call, for a tree usually the empty tree |
| **Diameter** | The number of edges on the longest path between any two nodes; it need not pass through the root |
| **Degenerate tree (chain)** | A tree with one child per node: as high as it has nodes, the worst case for recursion |
| **Parent-child pairs, children map** | A tree stored as (child, parent) rows, turned into {parent: [children]} for a walk down |
| **Method resolution order** | The list of classes Python searches for a name, from a class up to `object`: the way up its inheritance tree |

### Common mistakes

- Treating this tree like the decision tree of 'A decision tree: the best question', or the other way round: one stores data, the other is a model.
- Using `list.pop(0)` as a queue: O(n) per pop, O(n²) for a walk. Use `collections.deque` and `popleft()`.
- Reading `len(queue)` inside the loop condition (a `while` that checks the length again and again) instead of once per level: the levels run together.
- Forgetting the empty tree: `level_order(None)` must return `[]`, not fail on `None.val`.
- Answering the right side view by following right links: `[1, 2, 3, 4]` must give `[1, 3, 4]`.
- Not asking how vertical order breaks ties in the same row and column; or using a depth-first walk with 314's rule, which puts a deep node before a shallow one.
- Pushing the left child before the right one in an iterative preorder: the right subtree comes out first.
- Checking a binary search tree only against each node's own children.
- Counting nodes instead of edges for the diameter, or computing it only at the root.
- Calling `height()` separately for every node: O(n²) on a chain.
- Writing recursion for a tree that may be a long chain, and not saying that it breaks at about 1,000 levels in Python; or "fixing" it by raising the limit without a word about the risk.
- `def walk(node, out=[])`: the default list is shared by every call.
- Assigning to an outer number inside an inner function without `nonlocal`: an `UnboundLocalError`, or a silent new local name.
- Walking a parent-child table without a set of seen nodes: bad data with a loop never ends.

### Read more

- Python documentation, [*collections.deque*](https://docs.python.org/3/library/collections.html#collections.deque): the queue, and why a list is slow at the front.
- Python documentation, [*sys.setrecursionlimit*](https://docs.python.org/3/library/sys.html#sys.setrecursionlimit), and [*What's New in Python 3.12*](https://docs.python.org/3/whatsnew/3.12.html) on the recursion limit.
- PostgreSQL documentation, [*WITH Queries*](https://www.postgresql.org/docs/current/queries-with.html): recursive queries, and the `SEARCH BREADTH FIRST` and `SEARCH DEPTH FIRST` clauses.
- Wikipedia, [*Tree traversal*](https://en.wikipedia.org/wiki/Tree_traversal), [*Breadth-first search*](https://en.wikipedia.org/wiki/Breadth-first_search) and [*Binary tree*](https://en.wikipedia.org/wiki/Binary_tree).
- On LeetCode (search by name): *Binary Tree Level Order Traversal* (102), *Binary Tree Right Side View* (199), *Binary Tree Vertical Order Traversal* (314), *Vertical Order Traversal of a Binary Tree* (987), *Diameter of Binary Tree* (543), *Maximum Depth of Binary Tree* (104), *Minimum Depth of Binary Tree* (111), *Binary Tree Zigzag Level Order Traversal* (103), *Binary Tree Inorder Traversal* (94), *Validate Binary Search Tree* (98), *Binary Tree Maximum Path Sum* (124), *N-ary Tree Level Order Traversal* (429).

## Practice

Everything runs in one **terminal** (the text window where you type commands), in the project folder: `cd ~/orbit`. No graphics card, no database and no internet are needed: the category tree is read from its SQL file as text.

This is a drill: you write the key lines yourself, against the clock. The task is the file [`gym/143-drill-trees-level-by-level/task.py`](../../gym/143-drill-trees-level-by-level/task.py), with five gaps marked `# YOUR CODE`, and its tests are in [`test_task.py`](../../gym/143-drill-trees-level-by-level/test_task.py) next to it. The ready parts of the file: `TreeNode` (one node: a value and two arrows), `build_tree` (a tree from the level-order list with `None`), `chain` (a one-line tree), `max_depth` and the three recursive orders, the iterative preorder and postorder, and the category tree (`read_category_tree`, `children_map`, `category_levels`, `descendants`, `ancestors`). The solution is in [Answers: practice](#answers-practice); try for the full time before you look.

### 1. Say the rules first (1 min)

Before you type, say out loud, as in an interview: "an empty tree gives an empty answer; the levels go from left to right; the right side view is the last node of each level, which can be a left child; vertical order sorts by column, then row, then value, the rule of LeetCode 987; the diameter counts edges and may bend below the root." Then name the cost you aim for: O(n) time for every walk; memory O(w) with a queue (w, the widest level) and O(h) with a stack or recursion (h, the height); O(n log n) for vertical order because of the sort.

### 2. Three breadth-first gaps, against the clock (5 min)

A **breadth-first** walk visits the nodes level by level with a **queue** (first in, first out: `collections.deque`, `append()` at the back, `popleft()` from the front). Set a timer for five minutes. The gaps, each with its hint in the file:

1. `level_order(root)`: the queue and the level loop, with `len(queue)` read once per level (about 10 lines, theory part 2).
2. `right_side_view(root)`: the same loop, keeping the last node of each level (about 10 lines, theory part 3).
3. `vertical_order(root)`: the queue carries (node, row, column); sort (column, row, value) and cut by column (about 14 lines, theory part 4).

Run the tests of one gap at a time (`-k level` runs only the tests whose name contains "level"):

```bash
uv run pytest gym/143-drill-trees-level-by-level -k level
uv run pytest gym/143-drill-trees-level-by-level -k right
uv run pytest gym/143-drill-trees-level-by-level -k vertical
```

Besides hand-made cases with messages that name the edge you missed (a left child seen from the right, two nodes in one row and column), each gap is compared with a slow version on 2,000 random trees of up to 30 nodes: level order and the right side view against a depth-first walk that files each value under its depth, vertical order against a recursive walk that collects and sorts. Level order must also handle a chain of 100,000 nodes.

### 3. Two depth-first gaps (3 min)

A **depth-first** walk goes down one branch before the next, with a **stack** (last in, first out: a list with `append()` and `pop()`) or with recursion.

4. `inorder_iterative(root)`: go left pushing, pop and visit, go right (about 9 lines, theory part 5).
5. `diameter(root)`: the inner `height(node)` returns its height and updates `best` with left + right (about 5 lines, theory part 7).

```bash
uv run pytest gym/143-drill-trees-level-by-level
```

Before you write anything: `12 failed, 6 passed` (the six that pass test the ready code: `build_tree`, `chain`, the other traversals, the recursion limit and the category tree). When all your lines are right: `18 passed`. `inorder_iterative` is compared with the recursive `inorder` on 2,000 random trees, must sort a binary search tree of 500 values and must survive a chain of 100,000 nodes; `diameter` is compared with a brute force that measures the distance between every pair of nodes, on 1,000 random trees.

### 4. The trees, and the timings (1 min)

Run the whole file:

```bash
uv run python gym/143-drill-trees-level-by-level/task.py
```

With your lines filled in:

```
tree A: [3, 9, 20, None, None, 15, 7]
  level order:      [[3], [9, 20], [15, 7]]
  right side view:  [3, 20, 7]
  vertical order:   [[9], [3, 15], [20], [7]]
  preorder [3, 9, 20, 15, 7], inorder [9, 3, 15, 20, 7], postorder [9, 15, 7, 20, 3]
  max depth: 3; diameter (edges): 3
tree B: [1, 2, 3, None, 5, None, 4]
  level order:      [[1], [2, 3], [5, 4]]
  right side view:  [1, 3, 4]
  vertical order:   [[2], [1, 5], [3], [4]]
  preorder [1, 2, 5, 3, 4], inorder [2, 5, 1, 3, 4], postorder [5, 2, 4, 3, 1]
  max depth: 3; diameter (edges): 4
tree C: [1, 2, 3, 4]
  level order:      [[1], [2, 3], [4]]
  right side view:  [1, 3, 4]
  vertical order:   [[4], [2], [1], [3]]
  preorder [1, 2, 4, 3], inorder [4, 2, 1, 3], postorder [4, 2, 3, 1]
  max depth: 3; diameter (edges): 3
tree D: [1, 2, 3, 4, 6, 5, 7]
  level order:      [[1], [2, 3], [4, 6, 5, 7]]
  right side view:  [1, 3, 7]
  vertical order:   [[4], [2], [1, 5, 6], [3], [7]]
  preorder [1, 2, 4, 6, 3, 5, 7], inorder [4, 2, 6, 1, 5, 3, 7], postorder [4, 6, 2, 5, 7, 3, 1]
  max depth: 3; diameter (edges): 4
tree E: [1, 2, None, 3, 4, 5, None, None, 6, 7, None, None, 8]
  level order:      [[1], [2], [3, 4], [5, 6], [7, 8]]
  right side view:  [1, 2, 4, 6, 8]
  vertical order:   [[7], [5], [3], [2], [1, 4], [6], [8]]
  preorder [1, 2, 3, 5, 7, 4, 6, 8], inorder [7, 5, 3, 2, 4, 6, 8, 1], postorder [7, 5, 3, 8, 6, 4, 2, 1]
  max depth: 5; diameter (edges): 6
a chain of 100,000 nodes, each the left child of the one above
  max_depth (recursion):  RecursionError: maximum recursion depth exceeded
  max_depth_iterative:    100,000
  inorder_iterative: first values [100000, 99999, 99998] (the bottom first)
the category tree of 'CTEs, subqueries and views': 97 categories
  nodes per level: [1, 6, 23, 62, 5]
  level 1 (the departments): ['business', 'family', 'home', 'leisure', 'style', 'tech']
  the last name of every level: ['all', 'tech', 'phones', 'telephony', 'small_appliances_home_oven_and_coffee']
  under 'home': 30 categories, first ['building', 'construction_tools_construction', 'construction_tools_lights', 'construction_tools_safety']
  from 'small_appliances' up to the root: ['appliances', 'kitchen', 'home', 'all']
```

What to look at: tree C's view `[1, 3, 4]` (a left child seen from the right); tree D's column `[1, 5, 6]` (the tie 6 and 5, ordered by value); tree E's diameter 6 (bending at 2, not at the root, where the sum is 4); the chain, where the recursion breaks and the loops do not. For Maya and Priya's team: "the last name of every level" is what the narrow phone shows (the children are sorted by name, so here it is the last name in alphabetical order), and the 30 categories under "home" are what search needs.

Now the timings. [`time_trees.py`](../../labs/143-drill-trees-level-by-level/time_trees.py) has its own finished functions, so it works before you fill your gaps. Every time is a **median** (the middle value after sorting) of 3 runs, because other programs share this server. It takes about 30 seconds:

```bash
uv run python labs/143-drill-trees-level-by-level/time_trees.py
```

Ours (the full output is in [`results.md`](../../labs/143-drill-trees-level-by-level/results.md)):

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

We ran it three times: every count was the same each time, and the times moved by up to 8%. Yours will differ. What to look at:

- **Part 1:** the recursion breaks a little below 1,000 levels, the loops do not care; raising the limit worked on this Python, although the documentation warns against it.
- **Part 2:** the queue holds half the tree at its widest moment, the stack one path: memory O(w) against O(h).
- **Part 3:** a random tree is 52 levels high where a full one would be 20, and the sort makes vertical order 2.7 times slower; the two tie rules disagree in most columns.
- **Part 4:** the Python walk and the recursive CTE of 'CTEs, subqueries and views' find the same levels.

### What you built

- `level_order`, `right_side_view` and `vertical_order`, three breadth-first walks with a queue: [`gym/143-drill-trees-level-by-level/task.py`](../../gym/143-drill-trees-level-by-level/task.py)
- `inorder_iterative` with a stack, and `diameter` in one postorder walk
- Tests against slow, clearly right versions on thousands of random trees, and on a chain of 100,000 nodes: [`test_task.py`](../../gym/143-drill-trees-level-by-level/test_task.py)
- The timings and the recursion limit, measured: [`labs/143-drill-trees-level-by-level/time_trees.py`](../../labs/143-drill-trees-level-by-level/time_trees.py)
- An answer for Maya and Priya's team: the category menu level by level (1, 6, 23, 62 and 5 categories), the last item of each row, the 30 categories under "home" for search, and the way up from any category, all in Python, with no query per tap.

## Quiz after

These questions are about what you built and saw. Write your answer on the **Your answer** line under each question. Answer all 10 first, and only then check them in [Answers: quiz after](#answers-quiz-after) at the end of this page.

Reminder: a **binary tree** has at most two children per node; trees are written as a list read level by level, `None` for a missing child; a **queue** is first in, first out (`collections.deque`), a **stack** last in, first out; **breadth-first** walks level by level, **depth-first** one branch to the bottom first.

**1.** What does `level_order(build_tree([3, 9, 20, None, None, 15, 7]))` return?

- A. `[3, 9, 20, 15, 7]`
- B. `[[3], [9, 20], [7, 15]]`
- C. `[[3], [9, 20], [15, 7]]`
- D. `[[3], [20, 9], [15, 7]]`

**Your answer:**

**2.** In `level_order`, why does the inner loop read `for _ in range(len(queue))`, although children are appended to the queue inside that loop?

- A. Because Python forbids changing a deque inside a loop
- B. To visit every node twice
- C. `range(len(queue))` is computed once, when the loop starts: it pops exactly the nodes of this level, and the children appended meanwhile wait for the next turn
- D. To sort the nodes of each level

**Your answer:**

**3.** What does `right_side_view(build_tree([1, 2, 3, 4]))` return, and why?

- A. `[1, 3, 4]`: on level 2, the 4 is the last node, although it is a left child, because nothing stands to its right
- B. `[1, 3]`: the right links end at 3
- C. `[1, 2, 4]`: the left side
- D. `[4, 3, 1]`: from the bottom up

**Your answer:**

**4.** In `[1, 2, 3, 4, 6, 5, 7]`, the 6 and the 5 are both in row 2, column 0. What does this page's `vertical_order` give for column 0, and what would the bank's rule, LeetCode 314, give?

- A. Both rules give `[1, 6, 5]`
- B. This page `[6, 5, 1]`, 314 `[1, 5, 6]`
- C. Both rules give `[5, 6, 1]`
- D. This page `[1, 5, 6]` (same row and column: by value); 314 `[1, 6, 5]` (breadth-first order, left to right). Ask which one the interviewer wants: on the lab's random tree the two orders differed in 43 of 47 columns

**Your answer:**

**5.** What is the diameter (edges on the longest path between two nodes) of tree E, `[1, 2, None, 3, 4, 5, None, None, 6, 7, None, None, 8]`?

- A. 3
- B. 4
- C. 6
- D. 7

**Your answer:**

**6.** Why does `diameter` take O(n) time and not O(n²)?

- A. Because the tree is balanced
- B. Each node's height is computed once, in postorder, and returned to its parent, which combines its two children's heights; the slow way calls a separate `height()` at every node and walks each subtree again
- C. Because `nonlocal` makes the recursion faster
- D. It is O(n²): every pair of nodes is measured

**Your answer:**

**7.** On a chain (a tree with one child per node) of 100,000 nodes, the recursive `max_depth` raised `RecursionError`, while `max_depth_iterative` answered. What did the lab measure, and what follows for an interview?

- A. Recursion is always slower, so never use it
- B. The queue failed too, at 1,000,000 nodes
- C. Raising the limit crashed Python at 100,000
- D. Python stops at 1,000 waiting calls by default, and the recursion handled a chain of 996 nodes; the queue did 100,000 levels in 17.6 ms. Give the recursion, say it breaks on deep trees, and offer the queue or a stack

**Your answer:**

**8.** On the full tree of 1,048,575 nodes, the most nodes waiting at once were 524,288 in the queue and 20 on the stack. Why?

- A. The queue keeps every node it ever saw
- B. Breadth-first holds a whole level, and the last level of a full tree has about half the nodes: memory O(w); depth-first holds one path from the root down: memory O(h), and h = 20
- C. The stack skips half the nodes
- D. Because deques use more memory than lists

**Your answer:**

**9.** The tree `[4, 2, 6, 1, 3, 5, 7]` is a binary search tree (every value on the left of a node is smaller than the node, every value on its right larger). What does `inorder_iterative(build_tree([4, 2, 6, 1, 3, 5, 7]))` return?

- A. `[4, 2, 6, 1, 3, 5, 7]`, the level order
- B. `[1, 2, 3, 4, 5, 6, 7]`: inorder visits the left subtree, the node, then the right subtree, and in a binary search tree that is increasing order
- C. `[4, 2, 1, 3, 6, 5, 7]`, the preorder
- D. `[1, 3, 2, 5, 7, 6, 4]`, the postorder

**Your answer:**

**10.** The category tree, walked level by level in Python, gave 1, 6, 23, 62 and 5 categories per level. Why are these the same numbers as the rounds of the recursive CTE of 'CTEs, subqueries and views'?

- A. Each round of the recursive query finds the rows linked to the rows of the round before, which is the next level: the rounds are a breadth-first walk
- B. Because the Python code sends that SQL query to the database
- C. By chance: the tree is small
- D. Because both sort the categories by name

**Your answer:**

**Done?** Check yourself in [Answers: quiz after](#answers-quiz-after).

## Interview questions

After this iteration you can answer these. Pick two, say your answer out loud in under 2 minutes, then compare with the [model answers](#answers-interview-questions) at the end of this page. In a coding round, also write the code: the model answers have it, with the time and the memory of each.

A few words appear in almost every question:

- **Binary tree:** every node has at most two children, left and right; the **root** is the top node, a **leaf** has no children.
- **Breadth-first:** level by level, with a **queue** (first in, first out: `collections.deque`).
- **Depth-first:** one branch to the bottom first, with recursion or a **stack** (last in, first out: a list).
- **w and h:** the width (the size of the widest level) and the height (the number of levels) of the tree.
- **Preorder, inorder, postorder:** the three depth-first orders: each node visited before its two subtrees, between them (left, node, right), or after them.
- **Binary search tree:** a binary tree in which every value on the left of a node is smaller than the node and every value on its right is larger.

### Coding round (machine learning, AI and data engineering)

**1. Return the values you see when you look at a binary tree from the right.**

*The last node of each level. Which case breaks "follow the right links"? Breadth-first and depth-first versions, and their memory.*

**2. Return the level order traversal of a binary tree, one list per level.**

*A deque, and the length of the queue read once per level. Then: zigzag, averages, the nearest leaf.*

**3. Return the vertical order traversal of a binary tree.**

*Columns −1 and +1; which rule for two nodes in the same row and column? With a sort and without one.*

**4. Find the diameter of a binary tree.**

*Edges or nodes? The path need not pass through the root. One postorder walk: return the height, keep the best.*

**5. Find the maximum depth of a binary tree, recursively and without recursion. When does the recursive one fail?**

*The three-step recipe; Python's limit of 1,000; the queue.*

**6. Write preorder, inorder and postorder without recursion.**

*Push right before left; go left pushing; reverse a swapped preorder.*

**7. Is this binary tree a binary search tree?**

*Inorder must increase; the trap of checking only the children.*

**8. Given (child, parent) pairs of a hierarchy, list everything under one node, the way up to the root, and the levels.**

*Turn the pairs into a map of children; the three walks; loops in bad data; class inheritance.*

**9. Breadth-first or depth-first: how do you choose?**

*What the question asks first, then memory O(w) against O(h), and the shape of the tree.*

### From the question banks

The folder [questions/](../../questions/) holds three lists of interview questions, with an estimate of how often each one is asked: **AI** (AI engineering), **DE** (data engineering) and **ML** (machine learning engineering). The number is the question's number in its list. This iteration prepares you for the questions below. Ask yourself each one. The last column says where on this page the answer is.

| Bank | Question | Where the answer is |
|---|---|---|
| ML 13 | Return the right side view of a binary tree; read a tree level by level | [Interview questions 1 and 2](#answers-interview-questions), [Theory, parts 2 and 3](#3-what-you-see-from-the-right), [Practice, step 2](#2-three-breadth-first-gaps-against-the-clock-5-min) |
| ML 14 | Vertical order traversal of a binary tree | [Interview question 3](#answers-interview-questions), [Theory, part 4](#4-columns-vertical-order), [Practice, step 2](#2-three-breadth-first-gaps-against-the-clock-5-min) |
| ML 16 | The diameter of a binary tree | [Interview question 4](#answers-interview-questions), [Theory, part 7](#7-the-diameter-the-longest-path-between-two-nodes), [Practice, step 3](#3-two-depth-first-gaps-3-min) |
| AI 413 | Trees and recursion in a coding round | [Interview questions 5, 6, 7 and 9](#answers-interview-questions), [Theory, parts 5, 6 and 8](#6-recursion-the-recipe-and-the-limit) |
| DE 180 | Walk a tree of things that inherit from each other (a hierarchy) | [Interview question 8](#answers-interview-questions), [Theory, part 9](#9-trees-that-are-not-binary-a-hierarchy-and-inheritance) |

## Finish

1. Add a row for this iteration to the [progress table](../README.md#progress), with your two quiz scores and the date, for example:

```
| 143 | [Drill: trees level by level](phase-13-trees-and-boosting/143-drill-trees-level-by-level.md) | Drill | 7/10 | 9/10 | 2027-06-20 |
```

2. Add what you measured to the [scoreboard](../../docs/scoreboard.md), with your own numbers from step 4 of the practice (put the next free number in the first column):

```
| N | 143 · Drill: trees level by level | Maximum depth of a chain of 100,000 nodes: a loop with a queue | 17.6 ms | recursion: RecursionError (it handled 996 levels at the default limit of 1,000) | `uv run python labs/143-drill-trees-level-by-level/time_trees.py` |
| N+1 | 143 · Drill: trees level by level | Vertical order of a random tree of 1,000,000 nodes, breadth-first order without a sort | 910.8 ms | sort by (column, row, value): 2,459.2 ms | `uv run python labs/143-drill-trees-level-by-level/time_trees.py` |
```

3. Update the counts in the README (how many iterations you have finished, how ready you are for each interview, how far the next milestone is):

```bash
uv run python scripts/build_roadmap.py
```

4. Save a snapshot of your work in git (the project's history) and upload it:

```bash
git status
git add -A
git commit -m "Iteration 143: drill, trees level by level"
git push
```

## Answers

Open each part only after you have answered its questions.

### Answers: quiz before

**1. D.** Taught in 'Drill: an LRU cache', theory part 4: "Order matters: if `head.next = node` comes first, F can no longer be reached through `head.next`, and the next line makes the node point at itself." An arrow is the only way to reach a node; overwrite it too early and the node behind it is lost. This page's tree nodes are the same kind of object, with arrows `left` and `right` instead of `prev` and `next`.
*Why not the others:* A: Python runs lines from top to bottom. B: `head` never leaves, but its arrow `head.next` changes at every push. C: the planted bug of that page, with the lines in another order, is caught by the tests.

**2. D.** Taught in 'Drill: did you mean? Edit distance', theory part 4: "every call waits for the calls it made, and the waiting calls pile up on the call stack... Python stops at 1,000 waiting calls by default (`sys.getrecursionlimit()`) with a `RecursionError`." The deepest chain was about as long as the two words together, so 500 + 500 crossed the line. This page meets the same limit on a tree 1,000 levels deep.
*Why not the others:* A: the memo of 450 letters already held about 200,000 cells without trouble; the error is about depth, not size. B: Python has no limit on the length of a text of that kind. C: both compute the same rule and the same numbers.

**3. C.** Taught in 'Drill: intervals and stacks in Python', theory part 6: the stack holds the openers still waiting, the newest on top, and a cut-off reply owes "the closers of the open brackets, newest first". `[` was opened after `{`, so it must be closed first: `]` then `}`. This page's depth-first walks use the same stack: the node pushed last comes out first.
*Why not the others:* A: the order depends on what was opened last, not on the kind of bracket: `[{` owes `}]`. B: a stack never sorts. D: `}` comes last here only because `{` was opened first.

**4. A.** Taught in 'Many-to-many and hierarchies', theory parts 8 and 9, in its table of choices: "a tree that changes often, read rarely | parent-child table and a recursive walk". A move of `appliances` changed **1** row in the parent-child table, against 18 deleted and 12 inserted in the closure table. This page's category walks start from the same parent-child pairs.
*Why not the others:* B: the closure table is the fastest to **read** and the slowest to change. C: flattened levels changed meaning when a branch moved. D: the tree lives in the database (and here its SQL file).

**5. D.** Taught in 'CTEs, subqueries and views', theory part 4: a recursive CTE is "a start query, then a step repeated on the rows of the last round until it finds nothing new". It found 1, 6, 23, 62 and 5 rows in its rounds, and the fifth round found nothing. This page's level-by-level walk finds the same numbers.
*Why not the others:* A: the step joins only the newest rows; with all rows it would find the same children again and again. B: that would repeat earlier rounds. C: then it would find only the departments, forever.

**6. A.** Taught in 'How fast is your code?', theory part 7: "A function that calls itself twice on half the input and does O(n) work besides (merge sort...) is O(n log n)". The halving gives log₂ n levels of calls, and each level of calls does O(n) work in all. A walk of a tree also does a fixed amount of work per node: O(n).
*Why not the others:* B: O(2ⁿ) is for two calls on n − 1, an input only one item smaller. C: O(n²) is every pair. D: O(log n) does a fixed amount of work per halving, without the O(n) merge.

**7. B.** Taught in 'Drill: binary search without mistakes', theory part 1: rounds = ⌈log₂(n + 1)⌉, and "a million values need 20 rounds (2²⁰ = 1,048,576)". The same 20 is the height of this page's full tree of 1,048,575 nodes: halving and branching in two are the same arithmetic.
*Why not the others:* A: 2¹⁰ = 1,024, enough only for about a thousand values. C and D: those are scans of large parts of the list, what binary search avoids.

**8. C.** Taught in 'Python traps that interviewers love', theory part 2: a list slot holds a **reference** (the address of an object), not a copy. `rows.append(row)` stores the address of the one list `row`, three times; `row.clear()` empties that one list. At the end all three slots point at the same empty list. In this page's `level_order`, `level = []` is made anew at the start of every level for exactly this reason.
*Why not the others:* A: that needs a new list per turn (`row = []`, or `rows.append(row.copy())`). B: `clear()` changes `row`, not `rows`, which still holds three references. D: nothing holds itself here, and Python would allow it anyway.

**9. B.** Taught in 'Many-to-many and hierarchies', theory part 9: "An **unbalanced** hierarchy has leaves at different depths... a **ragged** one skips a level in some branches... Our tree is both." This page's walks do not mind: a queue or a stack follows whatever children each node has, at any depth.
*Why not the others:* A: having a parent is what makes it a tree, not what makes it balanced. C: a closure table is a way to store a tree. D: a fixed-depth hierarchy has every leaf on the same level.

**10. A.** Taught in 'Files bigger than memory', theory part 4: a deque "with `maxlen=24` forgets its oldest value by itself when a new one comes in", in O(1), because a deque is fast at both ends. This page uses a deque without `maxlen` as its queue: `append()` at the back and `popleft()` from the front, both O(1).
*Why not the others:* B: a deque with `maxlen` never raises when full. C: it never grows past `maxlen`. D: it drops from the opposite end to the one you append to.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress).

Now go back up and read the [theory](#theory).

### Answers: quiz after

**1. C.** The queue gives level 0 `[3]`, then level 1 `[9, 20]` (left before right), then level 2: 9 has no children, 20 has 15 (left) and 7 (right), so `[15, 7]` (theory part 2).
*Why not the others:* A: that is one flat list, without the levels the task asks for. B: 15 is the left child, so it comes before 7. D: within a level the order is left to right.

**2. C.** In Python, `range(len(queue))` is evaluated once, when the `for` starts. At that moment the queue holds exactly one level, so the loop pops exactly those nodes; the children it appends make the queue longer but are not counted until the next turn of the `while` (theory part 2).
*Why not the others:* A: appending to a deque while a `for` loop over a `range` runs is fine; only iterating over the deque itself while changing it is not. B: each node is popped once. D: nothing is sorted; the order is the order of arrival.

**3. A.** Levels [1], [2, 3], [4]; the last of each is 1, 3, 4. From the right you see the 4: it is a left child, but the only node of its level (theory part 3).
*Why not the others:* B: that is the bug of following `root.right` only. C: that would be the left side view. D: the view is listed from top to bottom.

**4. D.** This page's rule (LeetCode 987) sorts by (column, row, value): 1 (row 0), then 5 and 6 (row 2) by value. The bank's name is LeetCode 314, which keeps the breadth-first order: 6 is met first (it hangs on 2, which comes before 3 on level 1), so `[1, 6, 5]` (theory part 4). The lab: 43 of 47 columns differ between the rules on a random tree of a million nodes.
*Why not the others:* A: 987 orders ties by value. B and C: in both rules a column goes from top to bottom, so 1, in row 0, comes first.

**5. C.** At node 2: height of the left subtree (3, 5, 7) is 3, of the right subtree (4, 6, 8) is 3, so a path of 3 + 3 = 6 edges bends there: 7 → 5 → 3 → 2 → 4 → 6 → 8. It never touches the root (theory part 7).
*Why not the others:* A: 3 is the longest way down from node 2 alone. B: 4 is the sum at the root (4 + 0), the answer of code that looks only at the root. D: 7 is the number of **nodes** on the path, not edges.

**6. B.** `height(node)` calls itself on the two children, uses their two answers for the path that bends at the node, and returns one number to its parent: one visit per node, O(n). Calling a fresh `height()` for each node instead walks every subtree again, O(n²) on a chain (theory part 7).
*Why not the others:* A: it is O(n) for any shape; only the memory, O(h), depends on the shape. C: `nonlocal` only lets the inner function change `best`. D: the brute force in the tests measures every pair; the drill's version does not.

**7. D.** The lab: the default limit is 1,000, the deepest chain the recursion handled was 996 nodes (997 nested calls plus the 3 callers), and the queue did 100,000 levels in 17.6 ms (1,000,000 in 179.2 ms). Raising the limit worked on this Python 3.12, but its documentation warns that "a too-high limit can lead to a crash" (theory part 6).
*Why not the others:* A: on balanced trees the recursion is fine and is the clearest answer. B: the queue handled 1,000,000 levels. C: with the raised limit, the recursion ran 100,000 levels in 29.2 ms and 1,000,000 in 307.1 ms without a crash.

**8. B.** The queue holds the level being read and part of the next one; the last level of a full tree holds 524,288 of its 1,048,575 nodes (4.33 MB of references at the peak). A depth-first walk holds one path from the root down, about 20 nodes (about 800 bytes) (theory part 8).
*Why not the others:* A: a node leaves the queue when it is popped. C: the stack visits all the nodes too, one branch at a time. D: the difference is the number of nodes waiting, not the container.

**9. B.** Inorder visits left subtree, node, right subtree. In a binary search tree everything on the left of a node is smaller and everything on the right larger, so the visits come in increasing order (theory part 5, the worked example).
*Why not the others:* A: the list as written is the level order. C: that is the preorder (node first). D: that is the postorder (node last).

**10. A.** A recursive CTE works in rounds, and each round finds the rows linked to the rows of the round before: the children of the last level, which are the next level. Its rounds are a breadth-first walk, so they give the same numbers as the queue (theory part 9).
*Why not the others:* B: the Python walk reads the pairs from the SQL file as text and needs no database. C: both follow the same tree, level by level, so they must agree. D: sorting changes the order inside a level, not how many categories it has.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress) next to your quiz-before score.

Next: the [interview questions](#interview-questions).

### Answers: interview questions

Read these only after you have answered out loud. The words in **bold** are the proper technical terms: use them in a real interview. The plain explanation next to each one is for you, so you understand what you are saying. n is the number of nodes, w the width (the widest level), h the height (the number of levels).

#### 1. Return the values you see when you look at a binary tree from the right.

- **Clarify:** top to bottom? An empty tree gives `[]`? Then say the trap before coding: "it is the **last node of each level**, which can be a left child: `[1, 2, 3, 4]` gives `[1, 3, 4]`, while following right links gives `[1, 3]`."
- **Plan:** a **breadth-first** walk with a queue; per level, keep the last node popped.

```python
from collections import deque


def right_side_view(root):
    view = []
    queue = deque([root] if root else [])
    while queue:
        size = len(queue)  # the nodes of this level
        for i in range(size):
            node = queue.popleft()
            if i == size - 1:
                view.append(node.val)  # the last of the level
            if node.left:
                queue.append(node.left)
            if node.right:
                queue.append(node.right)
    return view
```

- **Alternative:** depth-first, right child first, carrying the depth; the first node at each new depth is the one seen (theory part 3).
- **Test out loud:** `None` → `[]`; `[1, 2, 3, None, 5, None, 4]` → `[1, 3, 4]`; `[1, 2, 3, 4]` → `[1, 3, 4]`; a chain to the left → every value.
- **Complexity:** **O(n) time** both ways. **Memory O(w)** for the queue (up to about n/2 on a full tree: 524,288 nodes waiting on our full tree of a million), **O(h)** for the depth-first version, which breaks on a chain deeper than about 1,000 in Python unless written with a stack.

#### 2. Return the level order traversal of a binary tree, one list per level.

- **Plan:** a queue (`collections.deque`: `popleft()` is O(1); `list.pop(0)` is O(n)). At the start of each level the queue holds exactly that level: read its length once and pop that many, appending children at the back.

```python
from collections import deque


def level_order(root):
    levels = []
    queue = deque([root] if root else [])
    while queue:
        level = []
        for _ in range(len(queue)):  # computed once per level
            node = queue.popleft()
            level.append(node.val)
            if node.left:
                queue.append(node.left)
            if node.right:
                queue.append(node.right)
        levels.append(level)
    return levels
```

- **Test:** `[]` → `[]`; `[3, 9, 20, None, None, 15, 7]` → `[[3], [9, 20], [15, 7]]`; a chain of 100,000 nodes works (no recursion).
- **Complexity:** **O(n) time**, **O(w) memory** (plus the answer). Measured: 95.1 ms on a full tree of 1,048,575 nodes.
- **Follow-ups, same loop:** **zigzag** (reverse every second level), average or maximum per level, the **minimum depth** (return the level of the first leaf popped: breadth-first can stop early), the levels from the bottom up (reverse the list), an **n-ary tree** (loop over the children list).

#### 3. Return the vertical order traversal of a binary tree.

- **Clarify:** columns: the root 0, left child −1, right child +1. Each column top to bottom. **Two nodes in the same row and column:** left to right as met breadth-first (LeetCode 314, *Binary Tree Vertical Order Traversal*), or smaller value first (LeetCode 987)? `[1, 2, 3, 4, 6, 5, 7]` gives column 0 as `[1, 6, 5]` or `[1, 5, 6]`.
- **314, no sort:** breadth-first with (node, column); append each value to its column's list; track the smallest and largest column.

```python
from collections import defaultdict, deque


def vertical_order_314(root):
    if root is None:
        return []
    by_col, queue, low, high = defaultdict(list), deque([(root, 0)]), 0, 0
    while queue:
        node, col = queue.popleft()
        by_col[col].append(node.val)
        low, high = min(low, col), max(high, col)
        if node.left:
            queue.append((node.left, col - 1))
        if node.right:
            queue.append((node.right, col + 1))
    return [by_col[c] for c in range(low, high + 1)]
```

- **987, with a sort:** collect (column, row, value) for every node, sort, group by column (the drill's version, theory part 4).
- **Why not depth-first for 314:** it can reach a deep node of a column before a shallow one; the queue gives top-to-bottom order for free.
- **Complexity:** 314: **O(n) time, O(n) memory**. 987: **O(n log n) time** (the sort), O(n) memory; sorting only inside each column brings it to O(n log k) for columns of up to k nodes, which matters little. Measured on a million nodes: 910.8 ms without the sort, 2,459.2 ms with it.

#### 4. Find the diameter of a binary tree.

- **Clarify:** counted in **edges** or nodes (LeetCode 543: edges)? Empty tree → 0; one node → 0.
- **Key fact:** every path bends at its highest node, and the longest path bending at a node has height(left) + height(right) edges. It need **not pass through the root**: in `[1, 2, None, 3, 4, 5, None, None, 6, 7, None, None, 8]` it bends at 2 (6 edges), while the root gives 4.
- **Plan:** one **postorder** walk: return the height to the parent, keep the best sum in an outer variable.

```python
def diameter(root):
    best = 0

    def height(node):
        nonlocal best
        if node is None:
            return 0
        left, right = height(node.left), height(node.right)
        best = max(best, left + right)
        return 1 + max(left, right)

    height(root)
    return best
```

- **Complexity:** **O(n) time** (each node once), **O(h) memory** for the recursion. The naive version (a separate height call per node) is O(n²) on a chain. For a deep tree, the same postorder with an explicit stack, keeping each node's height in a dictionary.
- **Relatives:** *maximum path sum* (LeetCode 124: the same pattern with values, dropping negative branches); the diameter of a tree given as a list of edges (any number of children): breadth-first from any node to the farthest node, then breadth-first again from that one; the second walk's longest distance is the diameter (this works for trees, not for graphs with cycles).

#### 5. Find the maximum depth of a binary tree, recursively and without recursion. When does the recursive one fail?

- **Recursive, the three-step recipe:** empty tree → 0; trust the calls on the children; combine: `1 + max(left, right)`.

```python
def max_depth(root):
    if root is None:
        return 0
    return 1 + max(max_depth(root.left), max_depth(root.right))
```

- **Without recursion:** count the levels of a breadth-first walk, or carry (node, depth) pairs on a stack and keep the largest depth.
- **When it fails:** Python stops at `sys.getrecursionlimit()` = 1,000 waiting calls. Measured: the recursion handled a chain of 996 nodes and raised `RecursionError` on 100,000; the queue did 100,000 levels in 17.6 ms and 1,000,000 in 179.2 ms. `sys.setrecursionlimit` can raise the limit (on Python 3.12 the recursion then ran 1,000,000 levels in 307.1 ms), but the documentation warns that "a too-high limit can lead to a crash": prefer the loop for trees that can be deep.
- **Complexity:** **O(n) time** all ways; **O(h) memory** for recursion or a stack, **O(w)** for the queue.

#### 6. Write preorder, inorder and postorder without recursion.

```python
def preorder(root):
    out, stack = [], [root] if root else []
    while stack:
        node = stack.pop()
        out.append(node.val)
        if node.right:
            stack.append(node.right)  # pushed first, comes out after the left
        if node.left:
            stack.append(node.left)
    return out


def inorder(root):
    out, stack, node = [], [], root
    while node or stack:
        while node:
            stack.append(node)
            node = node.left
        node = stack.pop()
        out.append(node.val)
        node = node.right
    return out


def postorder(root):
    out, stack = [], [root] if root else []
    while stack:
        node = stack.pop()
        out.append(node.val)  # node, right, left ...
        if node.left:
            stack.append(node.left)
        if node.right:
            stack.append(node.right)
    return out[::-1]  # ... reversed: left, right, node
```

- **Which order for what:** preorder to copy or write down a tree (a parent before its children); inorder to read a binary search tree in sorted order; postorder to compute from the children up (sizes, heights, the diameter) or to delete.
- **Complexity:** **O(n) time** each; **O(h) memory** for the stack in preorder and inorder (plus the answer); the reversed postorder keeps the whole list until the end. **Morris traversal** does inorder in O(1) extra memory by threading temporary arrows, and changes the tree while it runs.

#### 7. Is this binary tree a binary search tree?

- **Definition:** every value in the left subtree of a node is smaller than the node, every value in the right subtree larger (ask about equal values).
- **The trap:** checking each node only against its own two children. `[5, 4, 6, None, None, 3, 7]` passes that check, but 3 is in the right subtree of 5.
- **Plan A, inorder:** walk inorder (with the stack of question 6) and check that every value is larger than the one before.
- **Plan B, bounds:** recursion that carries the allowed range: `valid(node, low, high)`: the node's value must lie strictly between low and high; the left child gets (low, node.val), the right child (node.val, high).

```python
def is_bst(root):
    previous = None
    stack, node = [], root
    while node or stack:
        while node:
            stack.append(node)
            node = node.left
        node = stack.pop()
        if previous is not None and node.val <= previous:
            return False  # inorder must strictly increase
        previous = node.val
        node = node.right
    return True
```

- **Complexity:** **O(n) time**, **O(h) memory**; it can stop at the first value out of order.

#### 8. Given (child, parent) pairs of a hierarchy, list everything under one node, the way up to the root, and the levels.

- **Clarify:** one root? Can the data contain a loop (a → b → a) or a parent that does not exist? Do the children have an order?
- **Plan:** one pass builds `children = defaultdict(list)` from the pairs, O(n). Then:
  - **everything under X:** depth-first with a stack (or breadth-first) from X: O(size of X's subtree);
  - **the way up:** follow the parent links from the node: O(depth), no map needed;
  - **the levels:** breadth-first from the root, with the level loop: O(n), memory O(w).
- **Loops:** keep a `seen` set; skip or raise on a node met twice. Without it a bad row makes the walk endless. In SQL the same walk is a recursive CTE with `CYCLE` ('CTEs, subqueries and views'), and its rounds are the levels.
- **Ours:** the made-up category tree of 97 categories has 1, 6, 23, 62 and 5 per level, 30 categories under "home", the way up `small_appliances` → appliances → kitchen → home → all, and a longest path of 7 edges.
- **Inheritance:** classes form the same tree: `cls.__mro__` is the way up (the order in which Python looks for a name), `cls.__subclasses__()` the children for a walk down. With several parents (multiple inheritance) the shape is no longer a tree: remember what you have seen.

#### 9. Breadth-first or depth-first: how do you choose?

- **By the question first:** levels, the nearest leaf, what is seen from one side, the fewest steps from the root, vertical order in breadth-first order → **breadth-first**. The three orders, heights, the diameter, paths from the root, anything computed from the children up → **depth-first**.
- **Then by memory:** both are **O(n) time**. Breadth-first needs **O(w)**: half the nodes on a full tree (524,288 of 1,048,575 in our run, 4.33 MB). Depth-first needs **O(h)**: 20 nodes on the same tree, but the whole tree on a chain, and recursion in Python breaks at about 1,000 levels. Ask whether the tree is balanced.
- **Say the trade in one line:** "a queue is wide, a stack is deep; I pick by what the question finds first, and write the depth-first walk with an explicit stack if the tree can be a long chain."

### Answers: practice

Gap 1, `level_order` (after the hint, before `return levels`):

```python
    queue = deque([root])  # the root alone is level 0
    while queue:
        level = []
        for _ in range(len(queue)):  # len(queue) is read once: the nodes of this level
            node = queue.popleft()
            level.append(node.val)
            if node.left:
                queue.append(node.left)
            if node.right:
                queue.append(node.right)
        levels.append(level)
```

Gap 2, `right_side_view` (after the hint, before `return view`):

```python
    queue = deque([root])
    while queue:
        size = len(queue)
        for i in range(size):
            node = queue.popleft()
            if i == size - 1:  # the last node of this level: the one seen from the right
                view.append(node.val)
            if node.left:
                queue.append(node.left)
            if node.right:
                queue.append(node.right)
```

Gap 3, `vertical_order` (after the hint, before `return columns`):

```python
    found = []  # (column, row, value) for every node
    queue = deque([(root, 0, 0)])  # (node, row, column): the root is in row 0, column 0
    while queue:
        node, row, col = queue.popleft()
        found.append((col, row, node.val))
        if node.left:
            queue.append((node.left, row + 1, col - 1))
        if node.right:
            queue.append((node.right, row + 1, col + 1))
    last_col = None
    for col, _, val in sorted(found):
        if col != last_col:  # a new column starts
            columns.append([])
            last_col = col
        columns[-1].append(val)
```

Gap 4, `inorder_iterative` (after the hint, before `return out`):

```python
    stack = []  # the nodes passed on the way down, waiting for their left side to finish
    node = root
    while node or stack:
        while node:  # go down to the left, remembering the way back
            stack.append(node)
            node = node.left
        node = stack.pop()  # its left subtree is done
        out.append(node.val)
        node = node.right  # now the right subtree
```

Gap 5, inside `height` (in place of `return 0`):

```python
        if node is None:
            return 0
        left = height(node.left)
        right = height(node.right)
        best = max(best, left + right)  # the longest path that bends at this node
        return 1 + max(left, right)
```

With these lines, `uv run pytest gym/143-drill-trees-level-by-level` says `18 passed`.

Notes:

- In gaps 1 to 3, `if node.left:` works because a `TreeNode` is always true; `if node.left is not None:` says the same more explicitly. A `list` with `pop(0)` instead of a deque gives the same answers and passes the tests, but is O(n) per pop: say so if you use it.
- In gap 2, `view.append(level[-1])` after building the whole level, as in gap 1, works too; it keeps a level's values in memory that the view does not need.
- In gap 3, a dictionary of columns sorted at the end works as well, as long as each column is ordered by (row, value). Sorting by column and row only, without the value, fails the test with the tie 6 and 5.
- In gap 4, pushing the right child instead of going right (`node = node.right`) visits nodes in the wrong order; the comparison with the recursive `inorder` catches it.
- In gap 5, returning `max(left, right)` without the `1 +` makes every height 0; adding 1 to `left + right` counts nodes instead of edges. The hand-made cases `[1, 2]` → 1 and `[1, 2, 3, 4, 5]` → 3 catch both.

---

<!-- nav:start -->
**Previous:** [142 · Grow the tree, then stop it](142-grow-the-tree-then-stop-it.md) · **Next:** [144 · A forest of random trees](144-a-forest-of-random-trees.md) · [Phase 13: Trees, forests and boosting](README.md) · [Roadmap](../../ROADMAP.md)

**Next milestone:** *The assistant asks your own model about a delivery.* (The agent asks a model, in 20 iterations)
<!-- nav:end -->
